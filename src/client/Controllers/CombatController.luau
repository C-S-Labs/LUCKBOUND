--!strict
-- COMBAT, CLIENT SIDE: input, prediction and presentation of the local
-- player's attacks. docs/COMBAT_FOUNDATION.md is the contract.
--
--   press -> CombatCore.request (the SAME core the server runs) on this clock
--         -> at once: the attack animation, the movement lock, the stamina
--            spend (all predicted, nothing waits for the network)
--         -> Combat_RequestAttack carries INTENT only (an input and an aim)
--   The server is authoritative for hits and damage; it answers Rejected
--   (this fades the prediction) and, on a hit, Combat_HitConfirmed.
--
-- THE MOVEMENT SEAM. This file never writes a speed or a velocity. It asks
-- LocomotionController to `lock` movement for the attack's length with the
-- attack's authored policy (SpeedMultiplier, facing, step), drives the lock
-- Allow* flags from the attack's cancel windows each frame, and listens for a
-- roll / jump / sprint that ACTUALLY begins so it can retire the attack
-- before movement computes its speed. Commitment is data: an attack with no
-- cancel windows simply keeps every flag closed.
--
-- ONE animator: CharacterAnimator plays the action over the stance.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local CombatCore = require(Root.Core.CombatCore)
local GameConfig = require(Root.Core.GameConfig)
local Net = require(Root.Core.Net)
local CharacterAnimator = require(script.Parent.CharacterAnimator)

local CombatController = {}

local player = Players.LocalPlayer

local Locomotion: any = nil
local Equipment: any = nil

local state: any = CombatCore.newState(0)
local requestCounter = 0
local connection: RBXScriptConnection? = nil
local hitListeners: { (any) -> () } = {}
-- Cosmetic projectiles, by server projectile id.
local visuals: { [string]: any } = {}

local function now(): number
	return os.clock()
end

local function moveset(): any?
	local current = Equipment and Equipment.current()
	return if current then current.Moveset else nil
end

local function character(): (Model?, Humanoid?, BasePart?)
	local c = player.Character
	local h = c and c:FindFirstChildOfClass("Humanoid")
	local r = c and c:FindFirstChild("HumanoidRootPart")
	if h and h.Health > 0 and r and r:IsA("BasePart") then
		return c, h, r
	end
	return nil, nil, nil
end

-- === aim =====================================================================

--- Where an attack is aimed: toward the lock-on target; else the held move
--- direction; else the way the body faces. A "FREE" aim (a cast) uses the
--- camera, or the lock-on target in 3D.
local function aimFor(attack: any): Vector3
	local _, humanoid, root = character()
	local look = if root then root.CFrame.LookVector else Vector3.new(0, 0, -1)
	local flatLook = Vector3.new(look.X, 0, look.Z)
	flatLook = if flatLook.Magnitude > 1e-3 then flatLook.Unit else Vector3.new(0, 0, -1)
	local target = Locomotion.lockTargetPosition()
	if attack.Aim == "FREE" then
		if target and root then
			local d = target - root.Position
			if d.Magnitude > 1e-3 then
				return d.Unit
			end
		end
		local camera = Workspace.CurrentCamera
		if camera then
			return camera.CFrame.LookVector
		end
		return flatLook
	end
	if target and root then
		local d = Vector3.new(target.X - root.Position.X, 0, target.Z - root.Position.Z)
		if d.Magnitude > 1e-3 then
			return d.Unit
		end
	end
	if humanoid then
		local held = Vector3.new(humanoid.MoveDirection.X, 0, humanoid.MoveDirection.Z)
		if held.Magnitude > 0.1 then
			return held.Unit
		end
	end
	return flatLook
end

-- === the movement lock =======================================================

--- The lock for an attack that just started: its authored movement policy,
--- length = its Timeline, Allow* from the cancel windows RIGHT NOW (all closed
--- at the start unless a window opens at 0).
local function lockFor(attack: any, aim: Vector3, startedAt: number)
	local m = attack.Movement or {}
	local permissions = CombatCore.permissions(state, moveset(), startedAt)
	local spec: any = {
		DurationSeconds = CombatCore.totalSeconds(attack),
		SpeedMultiplier = m.SpeedMultiplier or 0,
		AllowRoll = permissions.AllowRoll,
		AllowAirDash = permissions.AllowAirDash,
		AllowJump = permissions.AllowJump,
		AllowSprint = permissions.AllowSprint,
		Source = attack.Id,
	}
	if m.Face then
		spec.FaceX, spec.FaceZ = aim.X, aim.Z
		if m.StepSpeed and m.StepSeconds then
			spec.StepSpeed, spec.StepSeconds, spec.StepStartAt =
				m.StepSpeed, m.StepSeconds, m.StepStartAt or 0
		end
	end
	Locomotion.lock(spec)
end

-- === effects =================================================================

local function ctx(): any
	local mode = if Locomotion.get().Grounded then "GROUND" else "AIR"
	return { Mode = mode, TrySpend = Locomotion.trySpendStamina }
end

--- Executes what CombatCore reported, in order. A started attack uses the
--- aim its PRESS resolved (a buffered follow-up keeps its own press's aim).
local function handle(effects: { any })
	for _, e in effects do
		if e.Kind == "AttackStarted" then
			lockFor(e.Attack, e.Aim, e.StartedAt)
			CharacterAnimator.playCombatAction({
				ActionId = e.AttackId,
				Presentation = e.Attack.Presentation,
				DurationSeconds = CombatCore.totalSeconds(e.Attack),
			})
		elseif e.Kind == "AttackEnded" then
			if e.Reason == "COMPLETED" then
				-- Normal end: movement is handed back; the animator is already
				-- fading the action into the carry on its own timer.
				Locomotion.unlock()
			elseif e.Reason ~= "CHAINED" then
				Locomotion.unlock()
				CharacterAnimator.stopCombatAction()
			end
		end
	end
end

local function sendAttack(input: string, aim: Vector3, mode: string)
	requestCounter += 1
	Net.get("Combat_RequestAttack"):FireServer({
		RequestId = requestCounter,
		Input = input,
		Aim = aim,
		Mode = mode,
	})
end

-- === input ===================================================================

local function press(input: string)
	local set = moveset()
	local current = Equipment.current()
	if not set or not current.WeaponId then
		return
	end
	local _, humanoid = character()
	if not humanoid then
		return
	end
	-- Rolling is a dodge, not a window to swing in.
	if Locomotion.mode() == "ROLL" then
		return
	end
	if state.Revision ~= current.Revision then
		state = CombatCore.newState(current.Revision)
	end
	local c = ctx()
	-- The attack THIS press would start (the running attack's successor, or the
	-- entry attack): its Aim kind decides how the aim is read.
	local running = CombatCore.currentAttack(state, set)
	local attackId = if running
			and running.Next
			and running.Next[input]
		then running.Next[input]
		else (if c.Mode == "AIR" and set.Entry.AIR
			then set.Entry.AIR[input]
			else set.Entry.GROUND[input])
	local target = if attackId then set.Attacks[attackId] else nil
	local aim = aimFor(target or { Aim = "FLAT" })
	local req = {
		RequestId = requestCounter + 1,
		Input = input,
		Aim = aim,
		EquipmentRevision = current.Revision,
	}
	local updated, result, effects =
		CombatCore.request(state, set, req, now(), GameConfig.Combat, c)
	if not result.ok then
		return
	end
	state = updated
	handle(effects)
	sendAttack(input, aim, c.Mode)
end

local function bindKey(name: string, input: string)
	local function matches(obj: InputObject): boolean
		local okType, userInput = pcall(function()
			return (Enum.UserInputType :: any)[name]
		end)
		if okType and userInput and obj.UserInputType == userInput then
			return true
		end
		local okKey, key = pcall(function()
			return (Enum.KeyCode :: any)[name]
		end)
		return okKey and key ~= nil and obj.KeyCode == key
	end
	UserInputService.InputBegan:Connect(function(obj, processed)
		if not processed and matches(obj) then
			press(input)
		end
	end)
end

-- === the frame ===============================================================

local function frame()
	local set = moveset()
	if not set then
		return
	end
	if state.AttackId == nil and state.Buffered == nil then
		return
	end
	local t = now()
	local updated, effects = CombatCore.step(state, set, t, GameConfig.Combat, ctx())
	state = updated
	handle(effects)
	if state.AttackId ~= nil then
		-- The cancel windows drive what the movement lock allows, this frame.
		Locomotion.setLockPermissions(CombatCore.permissions(state, set, t))
	end
end

--- Something the movement layer says has begun (JUMP, ROLL, BACKSTEP, AIRDASH,
--- SPRINT): if an attack is live and its window allows it, end the attack and
--- tell the server; otherwise leave it (movement refused or will refuse it).
local function onAction(action: string)
	local set = moveset()
	if not set or state.AttackId == nil then
		return
	end
	if not CombatCore.canCancel(state, set, action, now()) then
		return
	end
	-- The server matches the attack by the id of the press that started it.
	local attackRequest = state.RequestId
	local updated, effects = CombatCore.cancel(state, "CANCELLED")
	state = updated
	Locomotion.unlock()
	CharacterAnimator.stopCombatAction()
	handle(effects)
	Net.get("Combat_RequestDodge"):FireServer({ RequestId = attackRequest, Action = action })
end

-- === feedback ================================================================

--- fn({ TargetId, AppliedAmount, HitPosition, Direction, Impact, Killed })
--- for every committed hit the server confirms. Hook for hit VFX / SFX /
--- camera impulse / damage numbers; a failing hook never affects combat.
function CombatController.onHit(fn: (any) -> ()): ()
	table.insert(hitListeners, fn)
end

local function damageNumber(payload: any)
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one
	part.Position = payload.HitPosition + Vector3.new(0, 2, 0)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(120, 40)
	gui.AlwaysOnTop = true
	gui.Parent = part
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamBold
	label.TextScaled = true
	label.TextStrokeTransparency = 0.4
	label.Text = tostring(math.round(payload.AppliedAmount))
	label.TextColor3 = if payload.Killed
		then Color3.fromRGB(255, 120, 90)
		else Color3.fromRGB(255, 240, 200)
	label.Parent = gui
	part.Parent = Workspace
	TweenService
		:Create(part, TweenInfo.new(0.7), { Position = part.Position + Vector3.new(0, 3, 0) })
		:Play()
	TweenService
		:Create(label, TweenInfo.new(0.7), { TextTransparency = 1, TextStrokeTransparency = 1 })
		:Play()
	task.delay(0.8, function()
		part:Destroy()
	end)
end

-- Cosmetic mirror of a server projectile: it moves by its launch parameters
-- and is removed when the server says it ended. It decides nothing.
local function spawnVisual(p: any)
	local part = Instance.new("Part")
	part.Name = "LuckboundCast"
	part.Shape = Enum.PartType.Ball
	part.Size = Vector3.one * (p.Radius * 2)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Material = Enum.Material.Neon
	part.Color = Color3.fromRGB(120, 180, 255)
	part.Position = p.Origin
	part.Parent = Workspace
	visuals[p.ProjectileId] = {
		Part = part,
		Origin = p.Origin,
		Direction = p.Direction.Unit,
		Speed = p.Speed,
		StartedAt = os.clock(),
		Life = p.LifetimeSeconds,
	}
end

local function onStateChanged(payload: any)
	if type(payload) ~= "table" then
		return
	end
	if payload.Kind == "Rejected" then
		-- The server refused one press. Only the attack (or pending press) that
		-- carries THAT RequestId is touched: a delayed refusal can never cancel
		-- a still-valid predecessor, a successor, or an attack after a respawn.
		local id = payload.RequestId
		if state.Buffered ~= nil and state.Buffered.RequestId == id then
			local updated = table.clone(state)
			updated.Buffered = nil
			state = updated
		elseif state.AttackId ~= nil and state.RequestId == id then
			local updated = CombatCore.cancel(state, "REJECTED")
			state = updated
			Locomotion.unlock()
			CharacterAnimator.stopCombatAction()
		end
	elseif payload.Kind == "ProjectileLaunched" then
		spawnVisual(payload)
	elseif payload.Kind == "ProjectileEnded" then
		local v = visuals[payload.ProjectileId]
		if v then
			v.Part:Destroy()
			visuals[payload.ProjectileId] = nil
		end
	end
end

local function stepVisuals()
	local t = os.clock()
	for id, v in visuals do
		local age = t - v.StartedAt
		if age > v.Life + 0.5 then
			v.Part:Destroy()
			visuals[id] = nil
		else
			v.Part.Position = v.Origin + v.Direction * (v.Speed * math.min(age, v.Life))
		end
	end
end

-- === equipment and character changes ==========================================

local function reset(revision: number)
	if state.AttackId ~= nil then
		Locomotion.unlock()
		CharacterAnimator.stopCombatAction()
	end
	state = CombatCore.newState(revision)
end

--- `deps` = { Locomotion, Equipment }. Called once PLAY is pressed, after both.
function CombatController.init(deps: any): ()
	Locomotion = deps.Locomotion
	Equipment = deps.Equipment
	state = CombatCore.newState(Equipment.current().Revision)

	Locomotion.setActionListener(onAction)
	Equipment.onChanged(function(current: any)
		reset(current.Revision)
	end)
	player.CharacterAdded:Connect(function()
		reset(Equipment.current().Revision)
	end)

	bindKey(GameConfig.Combat.LightInput, "LIGHT")
	bindKey(GameConfig.Combat.HeavyInput, "HEAVY")

	Net.get("Combat_StateChanged").OnClientEvent:Connect(onStateChanged)
	Net.get("Combat_HitConfirmed").OnClientEvent:Connect(function(payload: any)
		if type(payload) ~= "table" then
			return
		end
		damageNumber(payload)
		for _, fn in hitListeners do
			local ok, err = pcall(fn, payload)
			if not ok then
				warn(`[CombatController] hit hook failed: {err}`)
			end
		end
	end)

	if connection then
		connection:Disconnect()
	end
	connection = RunService.Heartbeat:Connect(function()
		frame()
		stepVisuals()
	end)
end

return CombatController
