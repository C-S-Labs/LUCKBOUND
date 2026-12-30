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
local defaultFriction = 0
local defaultFrictionWeight = 0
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
local dodgeView: CFrame? = nil
-- The facing actually on the body: follows `facing` instantly for camera
-- turns, smoothly for everything else (see step).
local bodyFacing = Vector3.new(0, 0, -1)
-- Set when a roll starts: the body turns to its direction at once.
local snapFacing = false
-- Attack turns (LocomotionCore.easeTurn): when an attack last held the facing, and the turn out of
-- it: when it began, its length and where it is heading.
local attackFacedAt = -math.huge
local exitTurnFrom: number? = nil
local exitTurnSeconds = 0
local exitTurnTo = Vector3.zero
local lockTarget: Vector3? = nil
-- Our shift lock, toggled with Left Ctrl.
local shoulderCamera = false
-- The fighting stance (SHOULDER view) holds until this time.
local fightUntil = 0
-- Standing still and turned far from the camera: stepping round to it.
local steppingRound = false
-- Dev overrides (/moveprofile, /stamina): nil = normal behaviour.
local forcedProfile: string? = nil
-- The combat layer's ear (docs/COMBAT_FOUNDATION.md section 6): told when a
-- jump, roll, air dash or sprint ACTUALLY begins. nil = nobody is listening.
local actionListener: ((string) -> ())? = nil

local function notifyAction(action: string)
	local listener = actionListener
	if listener then
		listener(action)
	end
end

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
	notifyAction("JUMP")
end

--- In the SHOULDER view's fighting stance, facing the camera? Sprinting turns
--- back to face the run, as it does under a lock-on.
local function fightFacing(now: number): boolean
	return now < fightUntil and not state.Sprinting and CameraController.view() == "SHOULDER"
end

--- Is facing held by something other than the movement (the shoulder
--- camera, a lock-on or the fighting stance)? Then a roll keeps facing and
--- goes the way pressed; otherwise the character turns to roll the way it is
--- going.
local function facingHeld(): boolean
	return shoulderCamera or lockTarget ~= nil or fightFacing(os.clock())
end

local function cameraDirection(): Vector3?
	local camera = Workspace.CurrentCamera
	if not camera or (camera.CameraType == Enum.CameraType.Scriptable and not lockTarget) then
		return nil
	end
	local look = camera.CFrame.LookVector
	local flat = Vector3.new(look.X, 0, look.Z)
	return if flat.Magnitude > 1e-3 then flat.Unit else nil
end

local function flatView(): CFrame?
	local look = cameraDirection()
	return if look then CFrame.lookAt(Vector3.zero, look) else nil
end

-- MoveDirection already includes the player's camera turn. For an automatic
-- target camera, read changes of input in the frame where the dodge began.
local function steerDodge(held: Vector3, dt: number)
	local view, previous = flatView(), dodgeView
	if lockTarget and previous and view then
		held = previous:VectorToWorldSpace(view:VectorToObjectSpace(held))
	else
		dodgeView = view
	end
	local x, z =
		LocomotionCore.steerDodge(rollDirection.X, rollDirection.Z, held.X, held.Z, dt, tuning)
	rollDirection = Vector3.new(x, 0, z)
	if not facingHeld() then
		if held.Magnitude > 0 then
			facing = rollDirection
		elseif view and previous then
			facing = view:VectorToWorldSpace(previous:VectorToObjectSpace(facing))
		end
		-- Ground rolls snap only on launch. Steering is always applied above.
		if state.RollKind == "AIRDASH" then
			snapFacing = true
		end
	end
end

local function bendRollVelocity(root: BasePart, previous: Vector3, speed: number)
	local floor = groundSensor and groundSensor.SensedPart
	local surface = if floor then floor:GetVelocityAtPosition(root.Position) else Vector3.zero
	local velocity = root.AssemblyLinearVelocity
	local relative = velocity - surface
	local x, z = LocomotionCore.redirectDodge(
		relative.X,
		relative.Z,
		previous.X,
		previous.Z,
		rollDirection.X,
		rollDirection.Z,
		speed
	)
	-- Keep platform motion and gravity. The ground controller still owns
	-- traction, acceleration, contact response and recovery.
	root.AssemblyLinearVelocity = Vector3.new(x + surface.X, velocity.Y, z + surface.Z)
end

local function beginRoll(kind: string)
	dodgeView = flatView()
	if kind == "AIRDASH" then
		airDashWasMoving = true
	end
	local now = os.clock()
	local relative = "BACKWARD"
	local duration = tuning.BackstepDurationSeconds
	if kind == "ROLL" or kind == "AIRDASH" then
		if shoulderCamera and not lockTarget then
			facing = cameraDirection() or facing
		end
		local held = moveDirection()
		rollDirection = if held.Magnitude > 0 then held.Unit else facing
		if not facingHeld() then
			facing = rollDirection
			snapFacing = true
		end
		local forward, right =
			AnimationCore.localVelocity(facing.X, facing.Z, rollDirection.X, rollDirection.Z)
		relative = AnimationCore.rollDirection(forward, right)
		duration = if kind == "AIRDASH"
			then tuning.AirDashDurationSeconds
			else tuning.RollDurationSeconds
	else
		-- A backstep keeps facing forward and hops away from it.
		rollDirection = -facing
	end
	CharacterAnimator.onRoll(kind, relative, now, duration, rollDirection)
	notifyAction(kind)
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
	fightUntil, steppingRound = 0, false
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
	found.AutoRotate = false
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
	defaultFriction, defaultFrictionWeight = ground.Friction, ground.FrictionWeight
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
	dodgeView = nil
	attackFacedAt, exitTurnFrom = -math.huge, nil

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

local function applyFacing(root: BasePart, cm: ControllerManager)
	cm.FacingDirection = bodyFacing
	-- Avoid a visible dead band at low mouse speeds. Never translate the root.
	local look = root.CFrame.LookVector
	if (Vector3.new(look.X, 0, look.Z) - bodyFacing).Magnitude > 1e-5 then
		root.CFrame = CFrame.lookAt(Vector3.zero, bodyFacing) + root.Position
		root.AssemblyAngularVelocity = Vector3.zero
	end
end

-- Apply the camera's new heading in the frame it renders, without advancing
-- movement twice. Rolls and locked facings still have their own rules.
local function followShoulder()
	local root, cm = rootPart, manager
	local camera = Workspace.CurrentCamera
	if
		not shoulderCamera
		or not camera
		or camera.CameraType == Enum.CameraType.Scriptable
		or lockTarget
		or not root
		or not root.Parent
		or not cm
		or not humanoid
	then
		return
	end
	-- CameraOffset is measured in the root's *previous* local axes by the default camera.
	-- Rotate that same offset into the rendered view, so the subject doesn't catch up a
	-- frame later when turning on the spot. Leave scripted cameras alone.
	local hum = humanoid
	if hum and camera.CameraType == Enum.CameraType.Custom and camera.CameraSubject == hum then
		local offset = hum.CameraOffset
		local correction = camera.CFrame.RightVector * offset.X
			- root.CFrame:VectorToWorldSpace(offset)
		camera.CFrame += correction
		camera.Focus += correction
	end
	local now = os.clock()
	local fixedDodge = LocomotionCore.mode(state, now) == "ROLL" and state.RollKind == "BACKSTEP"
	if fixedDodge or LocomotionCore.lockFacing(state, now) then
		return
	end
	local look = cameraDirection()
	if look then
		facing, bodyFacing = look, look
		applyFacing(root, cm)
	end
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

	local wasSprinting = state.Sprinting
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
	if state.Sprinting and not wasSprinting then
		notifyAction("SPRINT")
	end

	local mode = LocomotionCore.motionMode(state, now)

	-- Outside multiplier: the loading screen holds a character at WalkSpeed
	-- 0, and the /speed dev command scales it. Neither needs to know this
	-- controller exists.
	local outside = hum.WalkSpeed / GameConfig.Scale.WalkSpeed
	local speed = LocomotionCore.targetSpeed(state, now, tuning) * outside

	-- === direction and facing ===
	local direction: Vector3
	if LocomotionCore.rollMoving(state, now) then
		if state.RollKind ~= "BACKSTEP" then
			local previous = rollDirection
			steerDodge(held, math.min(dt, now - state.RollStartedAt))
			if state.RollKind == "ROLL" and (rollDirection - previous).Magnitude > 1e-5 then
				bendRollVelocity(root, previous, speed)
			end
		end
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
		-- An attack's authored step (a lock that carries one) drives the
		-- body along its own facing; absent, this does nothing.
		local stepX, stepZ = LocomotionCore.lockStepDirection(state, now)
		if stepX and stepZ then
			direction = Vector3.new(stepX, 0, stepZ)
		end
		-- An attack begun on the run keeps travelling, slowing into its step.
		local glideX, glideZ = LocomotionCore.lockGlide(state, now)
		if glideX and glideZ then
			direction = Vector3.new(glideX, 0, glideZ)
		end
		-- A jump attack's carried momentum keeps going when nothing is held (§7.10).
		local carryX, carryZ = LocomotionCore.lockCarryDirection(state, now)
		if carryX and carryZ and not moving then
			direction = Vector3.new(carryX, 0, carryZ)
		end
	end
	-- Shoulder camera (our shift lock): face where the camera looks.
	if
		shoulderCamera
		and not lockTarget
		and (
			mode ~= "ROLL"
			or state.RollKind ~= "BACKSTEP"
			or not LocomotionCore.rollMoving(state, now)
		)
	then
		facing = cameraDirection() or facing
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

	-- An attack's own facing outranks everything, for its length: once it is
	-- thrown the camera may turn, but the blow goes where it was aimed.
	local lockFaceX, lockFaceZ = LocomotionCore.lockFacing(state, now)
	if lockFaceX and lockFaceZ then
		facing = Vector3.new(lockFaceX, 0, lockFaceZ)
	end

	-- Input controls travel independently of the smooth visual turn below.
	cm.MovingDirection = direction
	-- === turning ===
	-- Camera-driven (shoulder camera) and a roll's start: instant. Anything
	-- else -- a new movement direction, a lock-on target, the return after a
	-- roll -- a quick smooth turn, so changing direction never snaps.
	local cameraDriven = shoulderCamera
		and not lockTarget
		and (mode ~= "ROLL" or state.RollKind ~= "BACKSTEP")
	local turnFrom, turnSeconds = LocomotionCore.lockTurn(state, now)
	if turnFrom then
		attackFacedAt, exitTurnFrom = now, nil
	elseif mode == "ROLL" or snapFacing or (cameraDriven and not lockFaceX) then
		attackFacedAt, exitTurnFrom = -math.huge, nil -- a roll out of an attack keeps its own instant turn
	else
		-- Just out of an attack: a new direction starts a turn of its own, and a second one restarts it.
		local gap = math.acos(math.clamp(bodyFacing:Dot(facing), -1, 1))
		local fresh = now - attackFacedAt < GameConfig.Locomotion.LockExitWindowSeconds
		local turned = exitTurnFrom ~= nil and exitTurnTo:Dot(facing) < 0.9
		if (exitTurnFrom == nil and fresh and gap > 0.2) or turned then
			exitTurnFrom = now - dt
			exitTurnSeconds = LocomotionCore.exitTurnSeconds(gap, GameConfig.Locomotion)
			exitTurnTo = facing
		end
		local from = exitTurnFrom
		if from and now - dt >= from + exitTurnSeconds then
			exitTurnFrom = nil
		end
		turnFrom, turnSeconds = exitTurnFrom, exitTurnSeconds
	end
	if turnFrom and turnSeconds then
		local x, z = LocomotionCore.easeTurn(
			bodyFacing.X,
			bodyFacing.Z,
			facing.X,
			facing.Z,
			(now - dt - turnFrom) / turnSeconds,
			(now - turnFrom) / turnSeconds
		)
		bodyFacing = Vector3.new(x, 0, z)
	elseif cameraDriven or snapFacing then
		bodyFacing = facing
		snapFacing = false
	elseif mode == "ROLL" and state.RollKind == "ROLL" and not facingHeld() then
		local heading = AnimationCore.followRollYaw(
			math.atan2(bodyFacing.Z, bodyFacing.X),
			math.atan2(facing.Z, facing.X),
			dt,
			GameConfig.CharacterAnimation
		)
		bodyFacing = Vector3.new(math.cos(heading), 0, math.sin(heading))
	else
		local tune = GameConfig.Locomotion
		local gap = math.acos(math.clamp(bodyFacing:Dot(facing), -1, 1)) / math.pi -- 0..1
		local maxTurn = math.rad(tune.TurnDegreesPerSecond)
			* (1 + gap * tune.ReversalTurnBoost)
			* dt
		local x, z =
			LocomotionCore.turnToward(bodyFacing.X, bodyFacing.Z, facing.X, facing.Z, maxTurn)
		bodyFacing = Vector3.new(x, 0, z)
	end

	applyFacing(root, cm)
	cm.BaseMoveSpeed = speed

	local ground = groundController
	local air = airController
	local freeGround = LocomotionCore.freeGround(state, now)
	local steerableLock = LocomotionCore.canSteerSlow(state, now)
	if ground then
		local rolling = LocomotionCore.rollMoving(state, now)
		-- Player-directed swings use the same response at reduced speed. A
		-- curving roll also needs traction, but keeps its own speed envelope.
		local direct = freeGround or steerableLock or state.RollKind == "ROLL"
		-- Let the ground controller brake and turn against the floor. Preserve contacts,
		-- slopes and moving platforms instead of overwriting horizontal velocity.
		ground.Friction = if direct then tuning.FreeGroundFriction else defaultFriction
		ground.FrictionWeight = if direct
			then tuning.FreeGroundFrictionWeight
			else defaultFrictionWeight
		ground.AccelerationTime = if direct
			then tuning.FreeGroundAccelerationSeconds
			elseif rolling then GameConfig.Locomotion.RollAccelerationSeconds
			else tuning.AccelerationSeconds
		ground.DecelerationTime = if direct
			then tuning.FreeGroundDecelerationSeconds
			else tuning.DecelerationSeconds
	end
	if air then
		air.MoveSpeedFactor = tuning.AirControl
	end
	cm.ActiveController = if grounded then ground else air

	-- The air dash takes the same curved heading at full speed and holds height.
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

	-- A jump attack's carried momentum (§7.10) holds its take-off velocity in the air, like the dash: the air
	-- controller would otherwise ease it toward AirControl x speed (owner 2026-10-09: the running stab "slows the
	-- character down midair tremendously"). Gravity keeps the vertical; landing hands back to the ground rules.
	local momentumX, momentumZ, momentumSpeed = LocomotionCore.lockCarryDirection(state, now)
	if momentumX and momentumZ and momentumSpeed and not grounded and not airDashMoving then
		local velocity = root.AssemblyLinearVelocity
		root.AssemblyLinearVelocity = Vector3.new(momentumX, 0, momentumZ) * momentumSpeed
			+ Vector3.new(0, velocity.Y, 0)
	elseif not grounded and state.Lock and state.Lock.AirMoveSpeed and not airDashMoving then
		-- Takeoff pace is a cap. Held input controls the horizontal path,
		-- including brakes and reversals. Gravity still owns the jump arc.
		root.AssemblyLinearVelocity = held * speed + Vector3.yAxis * root.AssemblyLinearVelocity.Y
	end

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
		RollDirection = rollDirection,
		FacingHeld = facingHeld(),
		LookAt = lockTarget,
		Striking = lockFaceX ~= nil,
		FreeGround = freeGround,
		SteerableLock = steerableLock,
		-- Use the intended ground direction immediately. Actual speed still drives the feet.
		Held = held,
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

	-- Apply the most recent input before the physics solve for this frame.
	RunService.PreSimulation:Connect(step)
	RunService:BindToRenderStep(
		"LuckboundShoulderFacing",
		Enum.RenderPriority.Camera.Value + 2,
		followShoulder
	)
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
--- LocomotionCore.lock for the spec. It also starts the fighting stance
--- (SHOULDER view), which outlasts the move by FightStanceSeconds.
function LocomotionController.lock(spec: any): ()
	state = LocomotionCore.lock(state, os.clock(), spec, tuning)
	fightUntil = state.Lock.Until + GameConfig.Locomotion.FightStanceSeconds
end

--- Releases a weapon lock early.
function LocomotionController.unlock(): ()
	state = LocomotionCore.unlock(state)
end

--- The current profile's walking (running) speed, studs/s.
function LocomotionController.walkSpeed(): number
	return tuning.WalkSpeed
end

--- In the fighting stance (facing the camera), or exploring?
function LocomotionController.fighting(): boolean
	return os.clock() < fightUntil
end

--- Changes what the active weapon lock allows (AllowRoll / AllowAirDash /
--- AllowJump / AllowSprint) without restarting it. Used by CombatController.
function LocomotionController.setLockPermissions(perms: any): ()
	state = LocomotionCore.setLockPermissions(state, os.clock(), perms)
end

--- Listen for a jump / roll / backstep / air dash / sprint that ACTUALLY
--- begins ("JUMP", "ROLL", "BACKSTEP", "AIRDASH", "SPRINT"). nil to stop.
function LocomotionController.setActionListener(listener: ((string) -> ())?): ()
	actionListener = listener
end

--- Spends stamina for an attack with the same rules as every other action.
--- `cost` is the attack's authored StaminaCost; the profile's combat
--- multiplier (free in the hub) is applied here. Returns whether it may start.
function LocomotionController.trySpendStamina(cost: number): boolean
	local multiplier = GameConfig.Combat.StaminaMultiplier[tuning.ProfileId] or 1
	local updated, ok = LocomotionCore.trySpendStamina(state, cost * multiplier, os.clock(), tuning)
	state = updated
	return ok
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

--- The lock-on target position held right now, or nil (combat aims at it).
function LocomotionController.lockTargetPosition(): Vector3?
	return lockTarget
end

--- Does the camera say where an attack goes right now: the shoulder camera
--- (shift lock), or the over-the-shoulder view? True only without a lock-on
--- target (a target overrides it). Read-only: combat aims by it.
function LocomotionController.shoulderCameraActive(): boolean
	return (shoulderCamera or CameraController.view() == "SHOULDER") and lockTarget == nil
end

--- Where the lock-on target is, or nil. Set every frame by LockOnController;
--- while set, the character strafes facing it.
function LocomotionController.setLockTarget(position: Vector3?): ()
	lockTarget = position
end

return LocomotionController
