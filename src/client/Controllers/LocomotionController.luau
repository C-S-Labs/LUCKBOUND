--!strict
-- PLAYER MOVEMENT: walk, sprint, jump, roll and backstep, on our own
-- character controller rather than Roblox's default Humanoid physics.
--
-- OWNER-DIRECTED 2026-09-28: every piece of how a player moves is ours. The
-- Humanoid's state machine is switched off (EvaluateStateMachine = false)
-- and a ControllerManager drives the character: this file tells it the
-- direction, speed and facing every frame, switches between its ground and
-- air controllers, and launches jumps itself. How the BODY reads while it
-- moves -- clips, blending, lean, head look, the roll's look, sounds -- is
-- CharacterAnimator's; this file only moves the character.
--
-- Player abilities are movement. Everything offensive -- damage, reach,
-- hit effects -- belongs to the item that grants it, and this controller
-- must never grow a branch that knows about one. Weapons talk to movement
-- through `mode`, `lock` and `unlock` (docs/PLAYER_ABILITIES.md §6).
--
-- EVERY RULE IS IN LocomotionCore. This file reads input, measures the
-- world, and applies what the core decides. A stamina bug found here is a
-- test that was missing there.
--
-- ON TRUST: Roblox movement is client-authoritative by construction. What
-- the server guards is outcomes -- roll distance, expedition entry, travel,
-- and later hits -- and those are guarded where they happen.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)
local GameConfig = require(Root.Core.GameConfig)
local LocomotionCore = require(Root.Core.LocomotionCore)
local AnimationCore = require(Root.Core.AnimationCore)
local CameraController = require(script.Parent.CameraController)
local CharacterAnimator = require(script.Parent.CharacterAnimator)
local FeelController = require(script.Parent.FeelController)

local LocomotionController = {}

-- The controller's own turn speed: high enough never to lag the facing this
-- file writes to the root directly. Not a tunable -- "instant" is the design.
local TURN_INSTANT = 1000

local player = Players.LocalPlayer

local profileId = "HUB"
local tuning = LocomotionCore.tuning(GameConfig, profileId)
local state = LocomotionCore.newState(tuning, os.clock())
local nextProfileCheck = 0

local humanoid: Humanoid? = nil
local rootPart: BasePart? = nil
local manager: ControllerManager? = nil
local groundController: GroundController? = nil
local airController: AirController? = nil
local groundSensor: ControllerPartSensor? = nil
local groundIgnoreUntil = 0
-- An actual dash must start before its finish can hand momentum back once.
local airDashWasMoving = false

-- Every body part but the root. Only the root collides: the body is drawn
-- over it, so a roll clip turning the torso through the floor cannot push
-- the physics about (that push was the camera shake on the owner's walk,
-- 2026-09-28). Re-applied every frame, because the Humanoid sets some of
-- them back.
local bodyParts: { BasePart } = {}

-- For landings: whether the last frame was grounded, and the downward
-- speed while airborne.
local wasGrounded = true
local airFallSpeed = 0

local wantsSprint = false
local jumpHeld = false
local vitals: any = nil

-- Where the character faces: the move direction by default, the roll
-- direction during a roll, the lock-on target while one is held.
local facing = Vector3.new(0, 0, -1)
local rollDirection = Vector3.zero
-- The facing actually on the body: follows `facing` instantly for camera
-- turns, smoothly for everything else (see step).
local bodyFacing = Vector3.new(0, 0, -1)
-- Set when a roll starts: the body turns to its direction at once.
local snapFacing = false
local lockTarget: Vector3? = nil
-- Our shift lock, toggled with Left Ctrl.
local shoulderCamera = false
-- The fighting stance (SHOULDER view) holds until this time.
local fightUntil = 0
-- A strike's direction, fixed until this time however the camera turns.
local strikeFacing = Vector3.new(0, 0, -1)
local strikeUntil = 0
-- Standing still and turned far from the camera: stepping round to it.
local steppingRound = false
-- Dev overrides (/moveprofile, /stamina): nil = normal behaviour.
local forcedProfile: string? = nil

-- === input ===========================================================

--- The held direction in world space, flat. Zero when nothing is held.
---
--- Read from Humanoid.MoveDirection, which the platform's own input scripts
--- (keyboard, stick, thumbstick) already fill in, camera-relative, on every
--- device. That is input only -- what the character DOES with it is ours.
--- Not the PlayerModule: a place is not guaranteed to have one, and waiting
--- for it once blocked this whole controller (2026-09-28).
local function moveDirection(): Vector3
	local hum = humanoid
	if not hum then
		return Vector3.zero
	end
	local raw = hum.MoveDirection
	local flat = Vector3.new(raw.X, 0, raw.Z)
	if flat.Magnitude < 0.1 then
		return Vector3.zero
	end
	-- Keep analogue magnitude (a half-pushed stick walks slower), capped at 1.
	return flat.Unit * math.min(flat.Magnitude, 1)
end

-- === actions =========================================================

local function launchJump(now: number)
	local root = rootPart
	if not root or not manager then
		return
	end
	groundIgnoreUntil = now + GameConfig.Locomotion.JumpGroundIgnoreSeconds
	manager.ActiveController = airController
	local velocity = root.AssemblyLinearVelocity
	root.AssemblyLinearVelocity = Vector3.new(velocity.X, tuning.JumpPower, velocity.Z)
	CharacterAnimator.onJump()
end

--- In the fighting stance, facing the camera? Sprinting turns back to face
--- the run, as it does under a lock-on.
local function fightFacing(now: number): boolean
	return now < fightUntil and not state.Sprinting
end

--- Is facing held by something other than the movement (the shoulder
--- camera, a lock-on or the fighting stance)? Then a roll keeps facing and
--- goes the way pressed; otherwise the character turns to roll the way it is
--- going.
local function facingHeld(): boolean
	return shoulderCamera or lockTarget ~= nil or fightFacing(os.clock())
end

local function beginRoll(kind: string)
	if kind == "AIRDASH" then
		airDashWasMoving = true
	end
	local now = os.clock()
	strikeUntil = 0 -- a strike that allows a roll ends with it
	local relative = "BACKWARD"
	local yaw = 0
	local duration = tuning.BackstepDurationSeconds
	if kind == "ROLL" or kind == "AIRDASH" then
		local held = moveDirection()
		rollDirection = if held.Magnitude > 0 then held.Unit else facing
		if not facingHeld() then
			facing = rollDirection
			snapFacing = true
		end
		local forward, right =
			AnimationCore.localVelocity(facing.X, facing.Z, rollDirection.X, rollDirection.Z)
		relative = AnimationCore.rollDirection(forward, right)
		yaw = AnimationCore.rollYaw(forward, right)
		duration = if kind == "AIRDASH"
			then tuning.AirDashDurationSeconds
			else tuning.RollDurationSeconds
	else
		-- A backstep keeps facing forward and hops away from it.
		rollDirection = -facing
	end
	CharacterAnimator.onRoll(kind, relative, now, duration, rollDirection, yaw)
end

local function onJumpPressed()
	local now = os.clock()
	local updated, jumped = LocomotionCore.jump(state, now, tuning)
	state = updated
	if jumped then
		launchJump(now)
	end
end

local function onRollPressed()
	-- Space/touch jump may arrive before the next movement frame. Consume
	-- that edge first so an immediate Q is an air dash, not a ground roll.
	if humanoid and humanoid.Jump and not jumpHeld then
		jumpHeld = true
		onJumpPressed()
	end
	local now = os.clock()
	local updated, kind = LocomotionCore.roll(state, now, moveDirection().Magnitude > 0, tuning)
	state = updated
	if kind then
		beginRoll(kind)
	end
end

-- === the profile =====================================================

--- Inside a loaded expedition stage? Its bounding box, grown by a margin,
--- measured on the flat.
local function insideStage(position: Vector3): boolean
	local stages = Workspace:FindFirstChild(Constants.NAMES.EXPEDITION_STAGE)
	if not stages then
		return false
	end
	local margin = GameConfig.Locomotion.StageMarginStuds
	for _, stage in stages:GetChildren() do
		if stage:IsA("Model") and stage:GetAttribute("Seed") ~= nil then
			local box, size = stage:GetBoundingBox()
			local offset = box:PointToObjectSpace(position)
			if
				math.abs(offset.X) <= size.X / 2 + margin
				and math.abs(offset.Z) <= size.Z / 2 + margin
			then
				return true
			end
		end
	end
	return false
end

local function refreshProfile(now: number)
	local root = rootPart
	if now < nextProfileCheck or not root then
		return
	end
	nextProfileCheck = now + GameConfig.Locomotion.ProfileCheckSeconds
	local wanted = forcedProfile or LocomotionCore.profileFor(insideStage(root.Position))
	if wanted ~= profileId then
		profileId = wanted
		tuning = LocomotionCore.tuning(GameConfig, profileId)
		state.Stamina = math.min(state.Stamina, tuning.StaminaMax)
	end
end

-- === wiring ==========================================================

--- Where a place resizes its characters, waits for this one to reach its
--- final size: everything below measures the hips and the joints.
local function waitForSize(character: Model)
	if Workspace:GetAttribute(Constants.NAMES.SIZING_ATTRIBUTE) ~= true then
		return
	end
	local deadline = os.clock() + GameConfig.Locomotion.SizedWaitSeconds
	while character:GetAttribute(Constants.NAMES.SIZED_ATTRIBUTE) ~= true do
		if os.clock() > deadline then
			warn("[Locomotion] this character was never marked as sized; binding it as it is")
			return
		end
		task.wait()
	end
end

local function bindCharacter(character: Model)
	manager = nil
	airDashWasMoving = false
	jumpHeld = false
	groundIgnoreUntil = 0
	snapFacing = false
	fightUntil, strikeUntil, steppingRound = 0, 0, false
	local found = character:WaitForChild("Humanoid", 10)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not found or not found:IsA("Humanoid") or not root or not root:IsA("BasePart") then
		return
	end
	waitForSize(character)
	if player.Character ~= character then
		return -- replaced while it was being sized
	end
	humanoid = found
	rootPart = root

	-- The Humanoid's own movement stops here. It still owns health, the
	-- character's name plate and seats; it no longer decides how anyone
	-- moves. WalkSpeed is kept only as an outside multiplier (see step).
	found.EvaluateStateMachine = false
	found.WalkSpeed = GameConfig.Scale.WalkSpeed

	local sensor = Instance.new("ControllerPartSensor")
	sensor.Name = "LuckboundGroundSensor"
	sensor.SensorMode = Enum.SensorMode.Floor
	sensor.SearchDistance = found.HipHeight + GameConfig.Locomotion.GroundSearchDistance
	sensor.Parent = root

	local cm = Instance.new("ControllerManager")
	cm.Name = "LuckboundController"
	cm.RootPart = root
	cm.GroundSensor = sensor
	cm.BaseMoveSpeed = 0
	-- Turning is done by setting the root's facing directly (see step);
	-- the controller must not fight it with a slower turn of its own.
	cm.BaseTurnSpeed = TURN_INSTANT

	local ground = Instance.new("GroundController")
	ground.GroundOffset = found.HipHeight
	ground.Parent = cm

	local air = Instance.new("AirController")
	-- Keep the jump's own momentum; steering is added on top of it.
	air.MaintainLinearMomentum = true
	air.Parent = cm

	cm.ActiveController = ground
	cm.Parent = character

	-- Death is the Humanoid's, not ours: hand it back its state machine so
	-- the character falls and respawns the way Roblox expects.
	found.HealthChanged:Connect(function(health)
		if health <= 0 and humanoid == found then
			humanoid = nil
			CharacterAnimator.unbind()
			cm:Destroy()
			found.EvaluateStateMachine = true
			found:ChangeState(Enum.HumanoidStateType.Dead)
		end
	end)

	manager = cm
	groundController = ground
	airController = air
	groundSensor = sensor
	facing = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
	if facing.Magnitude < 1e-3 then
		facing = Vector3.new(0, 0, -1)
	end
	facing = facing.Unit
	bodyFacing = facing

	state = LocomotionCore.newState(tuning, os.clock())
	nextProfileCheck = 0
	wasGrounded, airFallSpeed = true, 0
	bodyParts = {}
	for _, part in character:GetDescendants() do
		if part:IsA("BasePart") and part ~= root then
			table.insert(bodyParts, part)
		end
	end
	character.DescendantAdded:Connect(function(part)
		if part:IsA("BasePart") and part ~= root then
			table.insert(bodyParts, part)
		end
	end)
	CharacterAnimator.bind(character, found, root)
end

local function step(dt: number)
	local hum = humanoid
	local root = rootPart
	local cm = manager
	if not hum or not root or not cm or not root.Parent then
		return
	end

	local now = os.clock()
	refreshProfile(now)
	for _, part in bodyParts do
		if part.CanCollide then
			part.CanCollide = false
		end
	end

	-- The platform's jump input (Space, A, the touch button) all land on
	-- Humanoid.Jump. Read it on the press edge, then clear it.
	local jumpInput = hum.Jump
	if jumpInput and not jumpHeld then
		onJumpPressed()
	end
	jumpHeld = jumpInput

	local sensed = groundSensor and groundSensor.SensedPart ~= nil
	local dashMoving = state.RollKind == "AIRDASH" and LocomotionCore.rollMoving(state, now)
	local grounded = (sensed == true) and now >= groundIgnoreUntil and not dashMoving
	-- A buffered jump can take off on this contact; retain its landing
	-- event/recovery while selecting the air controller for the new jump.
	local landed = grounded and not wasGrounded
	local held = moveDirection()
	local moving = held.Magnitude > 0

	local updated, events = LocomotionCore.step(state, dt, {
		WantsSprint = wantsSprint,
		Moving = moving,
		Grounded = grounded,
		Now = now,
	}, tuning)
	state = updated
	if events.Jumped then
		grounded = false
		launchJump(now)
	end
	if events.Rolled then
		beginRoll(events.Rolled)
	end

	local mode = LocomotionCore.mode(state, now)

	-- Outside multiplier: the loading screen holds a character at WalkSpeed
	-- 0, and the /speed dev command scales it. Neither needs to know this
	-- controller exists.
	local outside = hum.WalkSpeed / GameConfig.Scale.WalkSpeed
	local speed = LocomotionCore.targetSpeed(state, now, tuning) * outside

	-- === direction and facing ===
	local direction: Vector3
	if LocomotionCore.rollMoving(state, now) then
		direction = rollDirection
	elseif mode == "ROLL" then
		direction = Vector3.zero
	else
		direction = held
		if moving then
			-- Locked on and not sprinting: strafe, still facing the target.
			local target = lockTarget
			if not (target and not state.Sprinting) then
				facing = held.Unit
			end
		end
	end
	-- Shoulder camera (our shift lock): face where the camera looks.
	local camera = Workspace.CurrentCamera
	if shoulderCamera and not lockTarget and mode ~= "ROLL" and camera then
		local look = camera.CFrame.LookVector
		local flat = Vector3.new(look.X, 0, look.Z)
		if flat.Magnitude > 1e-3 then
			facing = flat.Unit
		end
	end
	-- The SHOULDER view's two ways of standing. Fighting: face the camera.
	-- Exploring on the spot with the camera turned far round: step the feet.
	-- Both turn smoothly below.
	if not shoulderCamera and not lockTarget and mode ~= "ROLL" then
		local look = CameraController.flatLook()
		if look and fightFacing(now) then
			facing = look
			steppingRound = false
		elseif look and CameraController.view() == "SHOULDER" and grounded and not moving then
			local gap = math.deg(math.acos(math.clamp(bodyFacing:Dot(look), -1, 1)))
			if gap > GameConfig.Locomotion.StepRoundDegrees then
				steppingRound = true
			elseif gap < GameConfig.Locomotion.StepRoundDoneDegrees then
				steppingRound = false
			end
			if steppingRound then
				facing = look
			end
		else
			steppingRound = false
		end
	end
	local target = lockTarget
	if target and mode ~= "ROLL" and not state.Sprinting then
		local toTarget = Vector3.new(target.X - root.Position.X, 0, target.Z - root.Position.Z)
		if toTarget.Magnitude > 1e-3 then
			facing = toTarget.Unit
		end
	end

	-- A strike's direction outranks everything: once it is thrown the camera
	-- may turn, but the blow goes where it was aimed.
	local striking = now < strikeUntil
	if striking then
		facing = strikeFacing
	end

	-- Input controls travel independently of the smooth visual turn below.
	cm.MovingDirection = direction
	-- === turning ===
	-- Camera-driven (shoulder camera) and a roll's start: instant. Anything
	-- else -- a new movement direction, a lock-on target, the return after a
	-- roll -- a quick smooth turn, so changing direction never snaps.
	local cameraDriven = shoulderCamera and not lockTarget and mode ~= "ROLL"
	if cameraDriven or snapFacing then
		bodyFacing = facing
		snapFacing = false
	else
		local tune = GameConfig.Locomotion
		local gap = math.acos(math.clamp(bodyFacing:Dot(facing), -1, 1)) / math.pi -- 0..1
		local rate = if striking then tune.StrikeTurnDegreesPerSecond else tune.TurnDegreesPerSecond
		local maxTurn = math.rad(rate) * (1 + gap * tune.ReversalTurnBoost) * dt
		local x, z =
			LocomotionCore.turnToward(bodyFacing.X, bodyFacing.Z, facing.X, facing.Z, maxTurn)
		bodyFacing = Vector3.new(x, 0, z)
	end

	cm.FacingDirection = bodyFacing
	cm.BaseMoveSpeed = speed

	-- The facing is written to the root directly, every frame: the
	-- controller's own torque lags, and a lag put rolls off-aim. Whatever
	-- spin the torque had built up is cleared.
	local position = root.Position
	local currentLook = root.CFrame.LookVector
	if Vector3.new(currentLook.X, 0, currentLook.Z).Unit:Dot(bodyFacing) < 0.99999 then
		root.CFrame = CFrame.lookAt(position, position + bodyFacing)
		root.AssemblyAngularVelocity = Vector3.zero
	end

	local ground = groundController
	local air = airController
	if ground then
		local rolling = LocomotionCore.rollMoving(state, now)
		local freeGround = mode == "GROUND"
			and lockTarget == nil
			and now >= (state.LandRecoverUntil or 0)
		ground.AccelerationTime = if rolling
			then GameConfig.Locomotion.RollAccelerationSeconds
			elseif freeGround then tuning.FreeGroundAccelerationSeconds
			else tuning.AccelerationSeconds
		ground.DecelerationTime = if freeGround
			then tuning.FreeGroundDecelerationSeconds
			else tuning.DecelerationSeconds
	end
	if air then
		air.MoveSpeedFactor = tuning.AirControl
	end
	cm.ActiveController = if grounded then ground else air

	-- The air dash drives the body directly: straight along its direction at
	-- full speed, holding height. The air controller's steering is too soft
	-- for a burst, and gravity would bend it into an arc.
	local airDashMoving = state.RollKind == "AIRDASH" and LocomotionCore.rollMoving(state, now)
	if airDashMoving then
		root.AssemblyLinearVelocity = rollDirection * speed
	elseif airDashWasMoving then
		-- The dash has expired: targetSpeed now includes ordinary movement
		-- and any active weapon restriction. Return horizontal momentum to
		-- the held input once; later air steering keeps its normal rules.
		local velocity = root.AssemblyLinearVelocity
		root.AssemblyLinearVelocity = held * speed + Vector3.new(0, velocity.Y, 0)
	end
	airDashWasMoving = airDashMoving

	-- === landings ===
	-- The downward speed is sampled every airborne frame, because on the
	-- landing frame itself the floor has already stopped the fall.
	local velocity = root.AssemblyLinearVelocity
	if landed then
		state = LocomotionCore.land(state, now, airFallSpeed, tuning)
		CharacterAnimator.onLand(airFallSpeed, now)
		FeelController.onLand(airFallSpeed)
		airFallSpeed = 0
	elseif not grounded then
		airFallSpeed = math.max(0, -velocity.Y)
	end
	wasGrounded = grounded

	CharacterAnimator.update({
		Now = now,
		Mode = mode,
		Sprinting = state.Sprinting,
		Grounded = grounded,
		RollMoving = LocomotionCore.rollMoving(state, now),
		LookAt = lockTarget,
		Striking = striking,
	}, dt)

	if vitals then
		vitals.setStamina(LocomotionCore.staminaFraction(state, tuning), now, dt)
		vitals.setHealth(if hum.MaxHealth > 0 then hum.Health / hum.MaxHealth else 1, now, dt)
	end
end

--- `deps` = { Vitals }. Called once PLAY is pressed.
function LocomotionController.init(deps: any): ()
	print("[Locomotion] init")
	vitals = deps and deps.Vitals

	-- A failure here would otherwise leave the character on Roblox's default
	-- movement with no sign anything went wrong: say so, loudly, either way.
	local function bindLoud(character: Model)
		local bound, err = pcall(bindCharacter, character)
		if not bound then
			warn(`[Locomotion] controller FAILED to bind; default movement is running: {err}`)
		elseif manager then
			print(`[Locomotion] controller bound (profile {profileId})`)
		else
			warn("[Locomotion] controller did not bind: no Humanoid or HumanoidRootPart")
		end
	end
	if player.Character then
		task.spawn(bindLoud, player.Character)
	end
	player.CharacterAdded:Connect(bindLoud)

	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.KeyCode == Enum.KeyCode.LeftShift or input.KeyCode == Enum.KeyCode.ButtonL3 then
			wantsSprint = true
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.KeyCode == Enum.KeyCode.LeftShift or input.KeyCode == Enum.KeyCode.ButtonL3 then
			wantsSprint = false
		end
	end)

	-- Bound through ContextActionService so a phone gets an on-screen button.
	ContextActionService:BindAction("LuckboundRoll", function(_, inputState)
		if inputState == Enum.UserInputState.Begin then
			onRollPressed()
		end
		return Enum.ContextActionResult.Pass
	end, true, Enum.KeyCode.Q, Enum.KeyCode.ButtonB)
	ContextActionService:SetTitle("LuckboundRoll", "Roll")

	-- Our shift lock. Left Ctrl, because Shift is sprint.
	ContextActionService:BindAction("LuckboundShoulderCamera", function(_, inputState)
		if inputState == Enum.UserInputState.Begin then
			shoulderCamera = not shoulderCamera
			CameraController.setShoulder(shoulderCamera)
		end
		return Enum.ContextActionResult.Pass
	end, false, Enum.KeyCode.LeftControl)

	RunService.Heartbeat:Connect(step)
end

--- The current movement state, for anything that needs to draw it. Read-only
--- by convention: mutate it and the next frame overwrites you.
function LocomotionController.get(): any
	return state
end

--- The current movement mode: "GROUND", "AIR", "ROLL" or "LOCKED".
--- Read by FeelController; the weapon layer will read it too.
function LocomotionController.mode(): string
	return LocomotionCore.mode(state, os.clock())
end

--- THE WEAPON HOOK. A weapon move holds movement for its own length; see
--- LocomotionCore.lock for the spec. RESERVED (docs/RESERVED.md): no weapon
--- calls it yet.
function LocomotionController.lock(spec: any): ()
	state = LocomotionCore.lock(state, os.clock(), spec, tuning)
end

--- Releases a weapon lock early. RESERVED alongside `lock`.
function LocomotionController.unlock(): ()
	state = LocomotionCore.unlock(state)
	strikeUntil = 0
end

--- WHERE AN ATTACK GOES. Turns the whole body quickly to where the camera
--- points at this moment (or to the lock-on target, if one is held) and keeps
--- it on THAT direction for the move's length, however the camera turns, so an
--- opponent can read it. Holds movement with `spec`, exactly as `lock` does,
--- and starts the fighting stance. Returns the flat unit direction.
---
--- Direction only: no damage, no hitbox, no animation. Those are the weapon's,
--- and combat is not opened (build spec §7.6). RESERVED (docs/RESERVED.md).
function LocomotionController.strike(spec: any): Vector3
	local now = os.clock()
	local aim = CameraController.flatLook() or bodyFacing
	local root = rootPart
	local target = lockTarget
	if target and root then
		local toTarget = Vector3.new(target.X - root.Position.X, 0, target.Z - root.Position.Z)
		if toTarget.Magnitude > 1e-3 then
			aim = toTarget.Unit
		end
	end
	state = LocomotionCore.lock(state, now, spec, tuning)
	strikeFacing = aim
	strikeUntil = state.Lock.Until -- the clamped length, never the asked one
	fightUntil = strikeUntil + GameConfig.Locomotion.FightStanceSeconds
	return aim
end

--- In the fighting stance (facing the camera), or exploring?
function LocomotionController.fighting(): boolean
	return os.clock() < fightUntil
end

--- DEV: force a movement profile ("HUB" / "EXPEDITION"), or nil for the
--- normal inside-a-stage rule. For /moveprofile.
function LocomotionController.forceProfile(id: string?): ()
	forcedProfile = id
	nextProfileCheck = 0
end

--- DEV: set stamina to a fraction of the bar. For /stamina.
function LocomotionController.setStamina(fraction: number): ()
	state.Stamina = math.clamp(fraction, 0, 1) * tuning.StaminaMax
end

--- The active profile id, for the dev panel.
function LocomotionController.profile(): string
	return profileId
end

--- Where the lock-on target is, or nil. Set every frame by LockOnController;
--- while set, the character strafes facing it.
function LocomotionController.setLockTarget(position: Vector3?): ()
	lockTarget = position
end

return LocomotionController
