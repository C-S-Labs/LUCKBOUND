--!strict
-- HOW THE CAMERA REACTS: to sprinting, steps, landings, hits, being hurt, a
-- fight nearby, standing still, and a new place. Picked by the owner on the
-- camera taste test (2026-12-29). Numbers in GameConfig.Camera.Feel, rules in
-- FeelCore.
--
-- IT NEVER TOUCHES THE CAMERA. CameraController asks once a frame and applies
-- the answer, and only in the SHOULDER view: today's game does not change.
--
-- NOTHING MAY HIDE A FIGHT CUE: a fight stops the rising shot and the drift.
-- "Reduce motion" stops all of it but the red edges; "Screen shake" off stops
-- the shaking.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)
local FeelCore = require(Root.Core.FeelCore)
local GameConfig = require(Root.Core.GameConfig)

local CameraController = require(script.Parent.CameraController)
local SettingsController = require(script.Parent.SettingsController)
local StateController = require(script.Parent.StateController)
local ScreenEdges = require(script.Parent.Parent.UI.ScreenEdges)

local FeelController = {}

local FEEL = GameConfig.Camera.Feel
local FOREVER = math.huge

local player = Players.LocalPlayer
local movement: any = nil
local lockedPoint: () -> Vector3? = function()
	return nil
end

-- The choices the owner has not settled: which option each one is on.
local chosen: { [string]: string } = {}
for name, entry in FEEL.Choices do
	chosen[name] = entry.Default
end

local answer: CameraController.Feel = {
	Side = 0,
	Up = 0,
	Roll = 0,
	Fov = 0,
	FrameUp = 0,
	FrameBack = 0,
	FramePitch = 0,
	TrailSeconds = 0,
}

local redEdges: any = nil
local active = false
local phase, running = 0, 0
local sprint, fight = 0, 0
local dip, dipSpeed = 0, 0
local shaking, jolt, red = 0, 0, 0
local stillFor, drifting = 0, 0
local risingFor = FOREVER
local enemyNear = false
local nextLookRound = 0

local places: { FeelCore.Place } = {}
local seen: { [string]: boolean } = {}

local function numbers(choice: string): any
	return FeelCore.option(FEEL, choice, chosen[choice])
end

local function motionReduced(): boolean
	return StateController.setting("ReduceMotion") == true
end

local function reset()
	running, sprint, fight = 0, 0, 0
	dip, dipSpeed = 0, 0
	shaking, jolt, red = 0, 0, 0
	stillFor, drifting = 0, 0
	risingFor = FOREVER
	for key in answer :: any do
		(answer :: any)[key] = 0
	end
	if redEdges then
		redEdges.set(0)
	end
end

--- Is anything lockable close? It takes more distance to end than to begin, so
--- standing at the edge does not swing the camera in and out.
local function lookForEnemies(at: Vector3)
	local reach = if enemyNear then FEEL.Fight.LeaveStuds else FEEL.Fight.NearStuds
	enemyNear = false
	for _, tagged in CollectionService:GetTagged(Constants.NAMES.LOCK_ON_TAG) do
		if tagged:IsA("PVInstance") and tagged:IsDescendantOf(Workspace) then
			if (tagged:GetPivot().Position - at).Magnitude <= reach then
				enemyNear = true
				return
			end
		end
	end
end

local function lookForPlaces(at: Vector3)
	local look = CameraController.flatLook()
	if not look or #places == 0 then
		return
	end
	local found = FeelCore.arrival(places, seen, at.X, at.Z, look.X, look.Z, FEEL.NewPlace)
	if found then
		seen[found] = true
		FeelController.arrive()
	end
end

--- Asked by CameraController every frame. `on` is false in any view this is
--- not for, and during a shot.
local function update(dt: number, on: boolean): CameraController.Feel
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not on or not root or not root:IsA("BasePart") then
		if active then
			active = false
			reset()
		end
		return answer
	end
	active = true

	-- Being hurt shows whatever the motion settings say.
	red = FeelCore.ease(red, 0, dt, FEEL.Hurt.FadeSeconds)
	redEdges.set(red * FEEL.Hurt.RedStrength)

	local still = motionReduced()
	local now = os.clock()
	local velocity = root.AssemblyLinearVelocity
	local speed = Vector3.new(velocity.X, 0, velocity.Z).Magnitude
	local state = movement.get()
	local grounded = movement.mode() == "GROUND"

	if now >= nextLookRound then
		nextLookRound = now + FEEL.LookRoundSeconds
		lookForEnemies(root.Position)
		if not enemyNear and not still then
			lookForPlaces(root.Position)
		end
	end
	local fighting = enemyNear or movement.fighting() or lockedPoint() ~= nil

	-- Sprinting: the view opens up and drops back.
	local sprinting = state.Sprinting and speed > FEEL.Sprint.LeastSpeed and not still
	sprint = FeelCore.ease(sprint, if sprinting then 1 else 0, dt, FEEL.Sprint.Seconds)

	-- Steps, by distance covered, so they keep time with the feet.
	phase = FeelCore.stride(phase, speed * dt, FEEL.Steps)
	local pace = if grounded and not still then math.min(speed / FEEL.Steps.FullSpeed, 1) else 0
	running = FeelCore.ease(running, pace, dt, FEEL.Steps.Seconds)
	local side, up, roll = FeelCore.steps(phase, running, FEEL.Steps)

	dip, dipSpeed = FeelCore.spring(dip, dipSpeed, dt, FEEL.Landing)
	up += dip

	-- Hits given and taken.
	local hits = numbers("Hits")
	shaking = FeelCore.ease(shaking, 0, dt, FEEL.ShakeSeconds)
	jolt = FeelCore.ease(jolt, 0, dt, FEEL.ShakeSeconds)
	if shaking > 0 or jolt > 0 then
		local x, y, r = FeelCore.shake(now)
		local studs = shaking * hits.Studs + jolt * FEEL.Hurt.Studs
		side += x * studs
		up += y * studs
		roll += r * math.rad(shaking * hits.RollDegrees + jolt * FEEL.Hurt.RollDegrees)
	end

	-- Standing still: a slow drift, gone the moment anything happens.
	local resting = grounded and speed < FEEL.Drift.StillSpeed and not fighting and not still
	stillFor = if resting then stillFor + dt else 0
	local settled = stillFor > FEEL.Drift.AfterSeconds
	drifting = FeelCore.ease(
		drifting,
		if settled then 1 else 0,
		dt,
		if settled then FEEL.Drift.InSeconds else FEEL.Drift.OutSeconds
	)
	if drifting > 0 then
		local x, y = FeelCore.drift(math.max(stillFor - FEEL.Drift.AfterSeconds, 0), FEEL.Drift)
		side += x * drifting
		up += y * drifting
	end

	-- A new place: the camera rises high, then comes back down.
	local rising = FEEL.NewPlace
	if fighting and risingFor < rising.RiseSeconds + rising.HoldSeconds then
		risingFor = rising.RiseSeconds + rising.HoldSeconds -- straight to coming down
	end
	risingFor += dt
	local height =
		FeelCore.envelope(risingFor, rising.RiseSeconds, rising.HoldSeconds, rising.FallSeconds)

	-- A fight nearby: the camera goes where the chosen framing says.
	local framing = numbers("Fights")
	fight = FeelCore.ease(fight, if fighting and not still then 1 else 0, dt, FEEL.Fight.Seconds)

	answer.Side, answer.Up, answer.Roll = side, up, roll
	answer.Fov = sprint * FEEL.Sprint.FovDegrees
	answer.FrameUp = height * rising.Up + fight * framing.Up - sprint * FEEL.Sprint.Down
	answer.FrameBack = height * rising.Back + fight * framing.Back + sprint * FEEL.Sprint.Back
	answer.FramePitch = -math.rad(height * rising.DownDegrees + fight * framing.DownDegrees)
	answer.TrailSeconds = if still then 0 else numbers("Weight").Seconds
	return answer
end

-- === what happens to the player ======================================

--- A landing at `fallSpeed` studs a second. From LocomotionController.
function FeelController.onLand(fallSpeed: number): ()
	if active and not motionReduced() then
		dipSpeed += FeelCore.landing(fallSpeed, FEEL.Landing)
	end
end

--- The player's own attack has landed. RESERVED (docs/RESERVED.md): only the
--- open world test's practice swing calls it until combat opens.
function FeelController.hit(): ()
	if active and SettingsController.screenShake() and not motionReduced() then
		shaking = 1
	end
end

--- The player has been hurt. Called by the health watch below, and by the open
--- world test's "get hit" key.
function FeelController.hurt(): ()
	if not active then
		return
	end
	red = 1
	if SettingsController.screenShake() and not motionReduced() then
		jolt = 1
	end
end

--- The rising shot. The player keeps moving and looking throughout.
function FeelController.arrive(): ()
	if active and not motionReduced() then
		risingFor = 0
	end
end

--- Where the rising shot plays, once each a visit. RESERVED (docs/RESERVED.md):
--- only the open world test names any places today.
function FeelController.setPlaces(list: { FeelCore.Place }): ()
	places = list
	table.clear(seen)
end

-- === the open choices ================================================

--- The option a choice is on now ("Weight", "Hits" or "Fights").
function FeelController.choice(name: string): any
	return numbers(name)
end

--- Puts a choice on an option, or on the next one along. nil = no such thing.
function FeelController.choose(name: string, id: string?): any?
	local want = id or FeelCore.nextOption(FEEL, name, chosen[name] or "")
	local option = want and FeelCore.option(FEEL, name, want)
	if not option then
		return nil
	end
	chosen[name] = option.Id
	return option
end

local function watchHealth(character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if not humanoid or not humanoid:IsA("Humanoid") then
		return
	end
	local last = humanoid.Health
	humanoid.HealthChanged:Connect(function(health)
		if last - health >= FEEL.Hurt.LeastDamage then
			FeelController.hurt()
		end
		last = health
	end)
end

--- `deps` = { Movement, Target: () -> Vector3? }. After movement and lock-on.
function FeelController.init(deps: any): ()
	movement = deps.Movement
	lockedPoint = deps.Target
	redEdges = ScreenEdges.new("LuckboundHurtEdges", Color3.fromRGB(150, 8, 14), 5)
	player.CharacterAdded:Connect(function(character)
		reset()
		watchHealth(character)
	end)
	if player.Character then
		task.spawn(watchHealth, player.Character)
	end
	CameraController.setFeel(update)
end

return FeelController
