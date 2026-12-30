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

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local AnimationCore = require(Root.Core.AnimationCore)
local CombatCore = require(Root.Core.CombatCore)
local GameConfig = require(Root.Core.GameConfig)
local Net = require(Root.Core.Net)
local InputNames = require(Root.Util.InputNames)
local CharacterAnimator = require(script.Parent.CharacterAnimator)

local CombatController = {}

local player = Players.LocalPlayer

local Locomotion: any = nil
local Equipment: any = nil

local state: any = CombatCore.newState(0)
local requestCounter = 0
-- The running attack's recovery was walked out of: movement and the clip are already back, the combo is still open.
local walkedOut = false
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

--- Where an attack is aimed. FLAT (CombatCore.resolveAim): the lock-on
--- target; else, in shoulder camera (shift lock), the camera's flat look (so
--- strafing with A still swings where the camera faces); else the held move
--- direction; else the way the body faces. A "FREE" aim (a cast) uses the
--- camera, or the lock-on target in 3D.
local function aimFor(attack: any): Vector3
	local _, humanoid, root = character()
	local look = if root then root.CFrame.LookVector else Vector3.new(0, 0, -1)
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
		local flat = Vector3.new(look.X, 0, look.Z)
		return if flat.Magnitude > 1e-3 then flat.Unit else Vector3.new(0, 0, -1)
	end
	local camera = Workspace.CurrentCamera
	local cameraLook = if camera then camera.CFrame.LookVector else nil
	local move = if humanoid then humanoid.MoveDirection else nil
	local aim = CombatCore.resolveAim({
		RootPosition = if root then { X = root.Position.X, Z = root.Position.Z } else nil,
		TargetPosition = if target then { X = target.X, Z = target.Z } else nil,
		ShoulderCamera = Locomotion.shoulderCameraActive(),
		CameraLook = if cameraLook then { X = cameraLook.X, Z = cameraLook.Z } else nil,
		Held = if move then { X = move.X, Z = move.Z } else nil,
		RootLook = { X = look.X, Z = look.Z },
	})
	return Vector3.new(aim.X, 0, aim.Z)
end

-- === the movement lock =======================================================

--- The lock for an attack that just started: its authored movement policy,
--- length = its Timeline, Allow* from the cancel windows RIGHT NOW (all closed
--- at the start unless a window opens at 0). Returns whether the attack began
--- on the run and carries that speed in (never a chained hit), and whether it
--- was fast enough toward the aim for the running clip.
local function lockFor(
	attack: any,
	aim: Vector3,
	startedAt: number,
	chained: boolean
): (boolean, boolean)
	local m = attack.Movement or {}
	local permissions = CombatCore.permissions(state, moveset(), startedAt)
	local spec: any = {
		DurationSeconds = CombatCore.totalSeconds(attack)
			+ (attack.Timeline.LandingWaitSeconds or 0),
		WindUpSeconds = attack.Timeline.StartupSeconds, -- the body turns to the aim within it
		SpeedMultiplier = m.SpeedMultiplier or 0,
		AllowRoll = permissions.AllowRoll,
		AllowAirDash = permissions.AllowAirDash,
		AllowJump = permissions.AllowJump,
		AllowSprint = permissions.AllowSprint,
		Source = attack.Id,
	}
	-- The facing and the step both come from the aim (CombatCore.movementFace).
	for key, value in CombatCore.movementFace(m, { X = aim.X, Z = aim.Z }) do
		spec[key] = value
	end
	-- A free-facing jump keeps the takeoff pace and lets input steer.
	-- Fixed-facing attacks keep the whole horizontal velocity (§7.10).
	local _, _, root = character()
	if m.KeepMomentum and root then
		local v = root.AssemblyLinearVelocity
		local speed = Vector3.new(v.X, 0, v.Z).Magnitude
		if m.Face == false then
			spec.AirMoveSpeed = speed
		else
			spec.CarrySpeed = speed
			spec.CarryX, spec.CarryZ = v.X, v.Z
		end
	end
	local onTheRun, lunge = false, false
	-- An approach can select running footwork without moving the root through a swing.
	local runningClip = attack.Presentation and attack.Presentation.OnTheRun
	if (m.CarryIn or runningClip) and not chained and root and Locomotion.get().Grounded then
		local v = root.AssemblyLinearVelocity
		local speed = Vector3.new(v.X, 0, v.Z).Magnitude
		if m.CarryIn then
			spec.GlideSpeed = speed
			spec.GlideX, spec.GlideZ = v.X, v.Z
		end
		onTheRun = speed > GameConfig.Locomotion.GlideMinSpeed
		lunge = v.X * aim.X + v.Z * aim.Z >= GameConfig.Locomotion.LungeMinSpeed
	end
	Locomotion.lock(spec)
	return onTheRun, lunge
end

-- === effects =================================================================

--- GROUND, AIR, or AIR_RUN (airborne at running pace: a running jump, §7.10).
local function attackMode(): string
	if Locomotion.get().Grounded then
		return "GROUND"
	end
	local _, _, root = character()
	if root then
		local v = root.AssemblyLinearVelocity
		if
			Vector3.new(v.X, 0, v.Z).Magnitude
			>= Locomotion.walkSpeed() * GameConfig.Combat.RunningJumpSpeedFraction
		then
			return "AIR_RUN"
		end
	end
	return "AIR"
end

local function ctx(): any
	local mode = attackMode()
	return { Mode = mode, TrySpend = Locomotion.trySpendStamina, Grounded = mode == "GROUND" }
end

--- Executes what CombatCore reported, in order. A started attack uses the
--- aim its PRESS resolved (a buffered follow-up keeps its own press's aim).
local function handle(effects: { any })
	for _, e in effects do
		if e.Kind == "AttackStarted" then
			-- A combo picked up on the move blends and travels like a fresh attack begun on the run.
			local chained = e.Chained == true and not walkedOut
			walkedOut = false
			local onTheRun, lunge = lockFor(e.Attack, e.Aim, e.StartedAt, chained)
			CharacterAnimator.playCombatAction({
				ActionId = e.AttackId,
				Presentation = e.Attack.Presentation,
				DurationSeconds = CombatCore.totalSeconds(e.Attack),
				LandingAt = if e.Attack.Timeline.LandingWaitSeconds
					then e.Attack.Timeline.StartupSeconds
					else nil,
				Chained = chained,
				Combo = e.Attack.Combo,
				OnTheRun = onTheRun,
				Lunge = lunge,
			})
		elseif e.Kind == "ActiveOpened" and e.Attack.Timeline.LandingWaitSeconds then
			CharacterAnimator.releaseLanding()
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

local primaryAt: number? = nil

local function press(input: string)
	local set = moveset()
	local current = Equipment.current()
	if not set or not current.WeaponId or current.Sheathed or Equipment.isDrawing() then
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
	-- Airborne starts are gated by AllowAirborneAttacks (on: jump attacks, §7.10);
	-- a running attack is never re-checked here (this gates presses only).
	if
		not AnimationCore.canStartAttack(
			Locomotion.get().Grounded,
			GameConfig.Combat.AllowAirborneAttacks
		)
	then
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
		else CombatCore.entryFor(set, c.Mode, input)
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

local function cancelPrimary()
	primaryAt = nil
end

local function resolvePrimary(released: boolean)
	local started = primaryAt
	if started then
		local t = now()
		local attack = CombatCore.primaryAttack(t - started, released, GameConfig.Combat)
		if attack then
			-- A held heavy is still an active input. If its threshold came
			-- early, wait for the actual opening while the button stays down.
			-- Releasing early still goes through the normal rejection rules.
			if attack == "HEAVY" and not released and state.AttackId then
				local set = moveset()
				local current = set and CombatCore.currentAttack(state, set)
				if
					current
					and current.Next
					and current.Next.HEAVY
					and current.Combo
					and t - state.StartedAt < current.Combo.OpenAt
				then
					return
				end
			end
			cancelPrimary()
			press(attack)
		end
	end
end

local function onAttack(action: string, input: InputObject, inputState: Enum.UserInputState)
	local primaryMouse = input.UserInputType == Enum.UserInputType.MouseButton1
	if inputState ~= Enum.UserInputState.Begin then
		if primaryMouse and inputState == Enum.UserInputState.End then
			resolvePrimary(true)
		elseif primaryMouse and inputState == Enum.UserInputState.Cancel then
			cancelPrimary()
		end
		return
	end
	if primaryMouse then
		cancelPrimary()
	end
	local current = Equipment.current()
	if
		not current.WeaponId
		or not character()
		or Locomotion.mode() == "ROLL"
		or UserInputService:GetFocusedTextBox()
	then
		return
	end
	local mouse = primaryMouse or input.UserInputType == Enum.UserInputType.MouseButton2
	local result = CombatCore.attackPress(
		action,
		current.Sheathed,
		Equipment.isDrawing(),
		mouse,
		Locomotion.shoulderCameraActive()
	)
	if result == "DRAW" then
		Equipment.requestSheathed(false)
	elseif result == "HOLD" then
		primaryAt = now()
	elseif result then
		cancelPrimary()
		press(result)
	end
end

--- Binds an action to every name in GameConfig.Combat.Inputs through
--- ContextActionService. The handler PASSES the input on, so the default
--- camera (right-mouse rotate) and GUI buttons still receive it.
local function bindAction(
	name: string,
	inputs: { string },
	handler: (InputObject, Enum.UserInputState) -> ()
)
	ContextActionService:BindActionAtPriority(name, function(_, inputState, input)
		handler(input, inputState)
		return Enum.ContextActionResult.Pass
	end, false, Enum.ContextActionPriority.Medium.Value, table.unpack(InputNames.resolve(inputs)))
end

-- === the frame ===============================================================

local function frame()
	resolvePrimary(false)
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
		local _, humanoid = character()
		if
			not walkedOut
			and state.Buffered == nil
			and (primaryAt == nil or not set.Attacks[state.AttackId].Next)
			and humanoid
			and humanoid.MoveDirection.Magnitude > 0
			and CombatCore.canMove(state, set, t)
		then
			walkedOut = true
			Locomotion.unlock()
			CharacterAnimator.stopCombatAction(
				GameConfig.CharacterAnimation.CombatMoveOutFadeSeconds
			)
		end
	end
end

--- Something the movement layer says has begun (JUMP, ROLL, BACKSTEP, AIRDASH,
--- SPRINT): if an attack is live and its window allows it, end the attack and
--- tell the server; otherwise leave it (movement refused or will refuse it).
local function onAction(action: string)
	if action == "ROLL" or action == "BACKSTEP" or action == "AIRDASH" then
		cancelPrimary()
	end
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
	CharacterAnimator.stopCombatAction(GameConfig.CharacterAnimation.CombatCancelFadeSeconds)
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
	cancelPrimary()
	if state.AttackId ~= nil then
		Locomotion.unlock()
		CharacterAnimator.stopCombatAction()
	end
	state = CombatCore.newState(revision)
end

--- Is an attack running or pending? (EquipmentController asks before a grip request.)
function CombatController.isBusy(): boolean
	return CombatCore.isBusy(state) or state.Buffered ~= nil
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

	local inputs = GameConfig.Combat.Inputs
	bindAction("LuckboundLight", inputs.LIGHT, function(input, inputState)
		onAttack("LIGHT", input, inputState)
	end)
	bindAction("LuckboundHeavy", inputs.HEAVY, function(input, inputState)
		onAttack("HEAVY", input, inputState)
	end)
	UserInputService.WindowFocusReleased:Connect(cancelPrimary)
	UserInputService.TextBoxFocused:Connect(cancelPrimary)
	Equipment.setBusyProbe(CombatController.isBusy)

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
