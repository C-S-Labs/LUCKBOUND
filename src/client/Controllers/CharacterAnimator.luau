--!strict
-- HOW THE PLAYER'S BODY MOVES: clips, blending and the procedural layer.
--
-- LocomotionController decides where the character goes; this file makes
-- the body read naturally while it does. It is presentation only and never
-- changes a speed or a position. Every rule is in AnimationCore; the clips
-- are Content/Animations/Player.luau.
--
-- WHAT PLAYS. Ground movement is a blend, not a switch: idle, walk and run
-- tracks all play and are weighted by speed (and, once all four directional
-- clips of a gait exist, by direction). Air, landings, rolls and the jump's
-- take-off sit on top. Each slot with no clip falls back to the stock Roblox
-- asset from the character's Animate script, bent by the procedural layer:
--   * STRAFE: legs turn toward the movement, the upper body counter-turns,
--     and moving backward runs the forward clip in reverse;
--   * LEAN into acceleration and turns; BANK into curves;
--   * HEAD turns toward the lock-on target or where the camera looks;
--   * LANDING dip, soft or hard;
--   * ROLL tumble, forward / backward / left / right RELATIVE TO FACING.
-- The procedural layer bends the joints on this client only; clips replicate
-- to every player. Filling the slots is what makes the polish visible to
-- everyone. TWO KINDS OF JOINT: older rigs have Motor6Ds, bent through C0;
-- rigs with Roblox's Avatar Joint Upgrade have AnimationConstraints, whose C0
-- is read-only, so the same bend is layered onto Transform after the Animator
-- has written it.
--   * LOOK (the SHOULDER camera view): head and chest follow the camera while
--     the legs keep going where the player runs.
--
-- The roll's look -- faint afterimages and a small camera widen -- lives
-- here too, toned down on the owner's first walk (2026-09-28).

local KeyframeSequenceProvider = game:GetService("KeyframeSequenceProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local AnimationCore = require(Root.Core.AnimationCore)
local GameConfig = require(Root.Core.GameConfig)
local PlayerAnimations = require(Root.Content.Animations.Player)
local CameraController = require(script.Parent.CameraController)
-- Measured foot speed of each generated gait clip (tools/gen_player_anims.py).
local GroundSpeeds = require(Root.Content.Animations.GroundSpeeds)
-- Where each gait loop's left foot strikes the ground (fraction of its cycle), for choosing a stop's foot.
local GaitContacts = require(Root.Content.Animations.GaitContacts)
local AttackFootwork = require(script.Parent.AttackFootwork)

local CharacterAnimator = {}

-- Built-in client sounds: the same files Roblox's default character sounds
-- use, so they exist in every place with no upload.
local SOUND_RUNNING = "rbxasset://sounds/action_footsteps_plastic.mp3"
local SOUND_JUMP = "rbxasset://sounds/action_jump.mp3"
local SOUND_LAND = "rbxasset://sounds/action_jump_land.mp3"

-- Weights below this count as off (a track at exactly 0 can misreport).
local MIN_WEIGHT = 1e-3

-- The roll's name for its field-of-view kick.
local ROLL_KICK = "ROLL"

type Joint = Motor6D | AnimationConstraint

type Layer = { Track: AnimationTrack, Weight: number }

type Rig = {
	Character: Model,
	Humanoid: Humanoid,
	Root: BasePart,
	Animator: Animator,
	-- Looping ground/air layers, by key; missing keys have no asset.
	Layers: { [string]: Layer },
	-- One-shot clips, by slot name.
	OneShots: { [string]: AnimationTrack },
	-- Whether each gait has all four directional clips.
	DirectionalWalk: boolean,
	DirectionalRun: boolean,
	Footwork: AttackFootwork.Rig?,
	RootJoint: Joint?,
	RollRoot: AnimationConstraint?,
	RootC0: CFrame,
	Waist: Joint?,
	CarryWaist: AnimationConstraint?,
	WaistC0: CFrame,
	Neck: Joint?,
	NeckC0: CFrame,
	Running: Sound?,
	Jump: Sound?,
	Land: Sound?,
}

local rig: Rig? = nil
local generatedIds: () -> { [string]: string }

-- WEAPON STANCE (docs/COMBAT_FOUNDATION.md section 7). The equipped weapon's
-- StanceSet (nil = unarmed) plays as UPPER-BODY loops at Action priority over
-- the shared locomotion, weighted by the same gait weights; an attack plays at
-- Action3 over it and fades back INTO it. Persists across bind() (respawn).
local stance: any = nil
local stanceLayers: { [string]: Layer } = {}
local combatTrack: AnimationTrack? = nil
local combatFadeAt = 0
local combatStartedAt = 0
local combatClipSeconds = 0
local combatTimed = false
local landingAt: number? = nil
local combatContact: any = nil
-- Fade times of the live attack, and the smoothed 0..1 factor that scales the
-- procedural layer down while it plays (0 = no attack = no change).
local combatInSeconds = 0
local combatOutSeconds = 0
local combatSuppress = 0
local footworkWeight = 0
local combatReadyUntil = 0
-- How far the ready carry is raised at rest (AnimationCore.carryReadiness).
local carryReady = 0
-- One-shot tracks loaded for the current rig, by action id.
local actionTracks: { [string]: AnimationTrack } = {}

-- DEV: slot overrides set live with /animslot, so a freshly uploaded clip
-- can be tried in Play without editing Content/Animations/Player.luau.
-- Cleared on rejoin; the content file is what ships.
local overrides: { [string]: string } = {}

-- Smoothed procedural state.
local legYaw = 0
local leanPitch = 0
local leanBank = 0
local headYaw = 0
local headPitch = 0
local chestYaw = 0
-- The camera's own turning, for leaning into it.
local lastLookYaw: number? = nil
local lookYawRate = 0
local lastForwardSpeed = 0
local lastFacingYaw: number? = nil
local turnTwist = 0
local headSteady = 0 -- how much of the head the steadying holds, 0..1
local attackSeenAt = -math.huge -- the last frame an attack clip was running
local landKind = "NONE"
local landedAt = -math.huge

-- Only a sustained release plays a settling pose. Keep the same foot phase when
-- changing direction or switching between walking, running and sprinting.
local stopTracks: { AnimationTrack } = {}
local stopForward, stopRight = 1, 0
local neutralSeconds: number? = nil
local stridePhase = 0
local TRANSITION_SLOTS = {
	"WalkStopLeft",
	"WalkStopRight",
	"WalkBackwardStopLeft",
	"WalkBackwardStopRight",
	"WalkLeftStopLeft",
	"WalkLeftStopRight",
	"WalkRightStopLeft",
	"WalkRightStopRight",
}

-- The current roll: "ROLL" / "BACKSTEP" / "AIRDASH", its direction relative
-- to facing, and whether a clip is playing it (then the procedural layer stands down).
local rollKind: string? = nil
local rollRelative = "FORWARD"
local rollHasClip = false
-- Orient the launch clip's tumble or lean along the changing path.
local rollYaw = 0
local rollLaunchYaw: number? = nil
local rollTravel = Vector3.zero
local rollStartedAt = 0
local rollDuration = 1

-- The AnimationConstraints bent this frame: the Animator's own pose, and what
-- we left on the joint (see freshPose).
local written: { [AnimationConstraint]: { Base: CFrame, Result: CFrame } } = {}

-- === setup ===========================================================

--- Rotates a joint's C0 by `rotation` in its PARENT part's space, with an
--- optional offset, so R15 and R6 (whose C0s carry different built-in
--- rotations) bend the same way.
local function bend(base: CFrame, rotation: CFrame, offset: Vector3?): CFrame
	return CFrame.new(base.Position + (offset or Vector3.zero)) * rotation * base.Rotation
end

local function findJoint(character: Model, predicate: (Joint) -> boolean): Joint?
	local old: Joint? = nil
	for _, d in character:GetDescendants() do
		if d:IsA("AnimationConstraint") and predicate(d) then
			return d
		elseif old == nil and d:IsA("Motor6D") and predicate(d) then
			old = d
		end
	end
	return old
end

--- Puts a joint at `bent` (what its C0 should be), given its resting C0. A
--- constraint's C0 is read-only, so its bend is layered onto this frame's pose.
local function pose(joint: Joint, rest: CFrame, bent: CFrame)
	if joint:IsA("Motor6D") then
		joint.C0 = bent
	elseif rig and not rig.Animator.EvaluationThrottled then
		local constraint = joint :: AnimationConstraint
		constraint.Transform = rest:Inverse() * bent * constraint.Transform
	end
end

local function constraintsOf(r: Rig): { AnimationConstraint }
	local list = {}
	for _, joint in { r.RootJoint, r.Waist, r.Neck } :: { any } do
		if joint:IsA("AnimationConstraint") then
			table.insert(list, joint)
		end
	end
	return list
end

--- Before anything is layered on. If no clip moved a joint this frame, its
--- Transform still holds our own last result, and layering onto that would
--- wind the joint up: the pose underneath it is put back first.
local function freshPose(r: Rig)
	for _, joint in constraintsOf(r) do
		local last = written[joint]
		if last and joint.Transform == last.Result then
			joint.Transform = last.Base
		end
		written[joint] = { Base = joint.Transform, Result = joint.Transform }
	end
end

--- Once everything is layered on. Read back: the engine may store it rounded.
local function notePose(r: Rig)
	for _, joint in constraintsOf(r) do
		local last = written[joint]
		if last then
			last.Result = joint.Transform
		end
	end
end

local function makeSound(parent: Instance, id: string, volume: number, looped: boolean): Sound
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = volume
	sound.Looped = looped
	sound.RollOffMaxDistance = 80
	sound.Parent = parent
	return sound
end

local function loadTrack(
	animator: Animator,
	id: string,
	priority: Enum.AnimationPriority,
	looped: boolean
): AnimationTrack?
	local asset = Instance.new("Animation")
	asset.AnimationId = id
	local ok, track = pcall(function()
		return animator:LoadAnimation(asset)
	end)
	if not ok or not track then
		warn(`[CharacterAnimator] could not load {id}: {track}`)
		return nil
	end
	track.Priority = priority
	track.Looped = looped
	return track
end

--- The stock asset id in the character's Animate script for a folder
--- (idle, walk, run, jump, fall), or nil.
local function stockId(animate: Instance?, folder: string): string?
	local holder = animate and animate:FindFirstChild(folder)
	local asset = holder and holder:FindFirstChildOfClass("Animation")
	if asset and asset.AnimationId ~= "" then
		return asset.AnimationId
	end
	return nil
end

-- GENERATED CLIPS (tools/gen_player_anims.py), synced by Rojo into
-- ReplicatedStorage.LuckboundAnimations as KeyframeSequences. In Studio each
-- is registered for a temporary id so it plays with no upload, in any slot
-- the content file leaves "". Outside Studio registration is refused and
-- the slot falls back as before -- a clip ships by being saved to Roblox
-- and pasted into Content/Animations/Player.luau.
local generated: { [string]: string }? = nil

generatedIds = function(): { [string]: string }
	if generated then
		return generated
	end
	local found: { [string]: string } = {}
	generated = found
	local folder = ReplicatedStorage:FindFirstChild("LuckboundAnimations")
	if not folder or not RunService:IsStudio() then
		return found
	end
	for _, sequence in folder:GetChildren() do
		if
			sequence:IsA("KeyframeSequence")
			and (
				table.find(AnimationCore.SLOTS, sequence.Name)
				or string.sub(sequence.Name, 1, 7) == "STANCE_"
			)
		then
			local ok, id = pcall(function()
				return KeyframeSequenceProvider:RegisterKeyframeSequence(sequence)
			end)
			if ok and type(id) == "string" then
				found[sequence.Name] = id
			else
				warn(`[CharacterAnimator] could not register generated clip {sequence.Name}: {id}`)
			end
		end
	end
	return found
end

local function stopStanceLayers(fade: number)
	for _, l in stanceLayers do
		local track = l.Track
		track:Stop(fade)
		-- Destroyed once the fade is done, so repeated swaps do not pile
		-- dead tracks onto the Animator.
		task.delay(fade + 0.1, function()
			track:Destroy()
		end)
	end
	stanceLayers = {}
end

--- Loads and starts the current stance loops on `r` animator.
--- Equip/Unequip are one-shots (playEquipmentAction), not layers.
local function buildStanceLayers(r: Rig)
	stanceLayers = {}
	local current = stance
	if not current or not current.Slots then
		return
	end
	local previews = generatedIds()
	for slotName, clip in current.Slots do
		if slotName ~= "Equip" and slotName ~= "Unequip" then
			local id = AnimationCore.clipId(clip, previews)
			if id then
				local track = loadTrack(r.Animator, id, Enum.AnimationPriority.Action, true)
				if track then
					track:Play(GameConfig.CharacterAnimation.StanceFadeSeconds, MIN_WEIGHT, 1)
					stanceLayers[slotName] = { Track = track, Weight = MIN_WEIGHT }
				end
			end
		end
	end
end

local function stopCombat(fade: number)
	if combatTrack then
		combatTrack:Stop(fade)
		combatTrack = nil
		combatOutSeconds = fade
	end
	combatFadeAt = 0
	landingAt, combatContact = nil, nil
end

--- Starts every loop again where it was. Roblox sends somebody who joins only
--- 20 of a character's running clips, and more than that run here all the time:
--- the standing pose was left out, so everybody already there stood stiff for
--- the newcomer (found 2026-12-30). A clip started after they joined is sent.
local function replayLoops()
	local r = rig
	if not r then
		return
	end
	for _, set in { r.Layers, stanceLayers } do
		for _, l in set do
			local track = l.Track
			local at, speed = track.TimePosition, track.Speed
			track:Stop(0)
			track:Play(0, math.max(l.Weight, MIN_WEIGHT), speed)
			track.TimePosition = at
		end
	end
end

-- More than once: a slow computer takes a while to receive the game.
Players.PlayerAdded:Connect(function()
	for _, seconds in GameConfig.CharacterAnimation.NewcomerReplaySeconds do
		task.delay(seconds, replayLoops)
	end
end)

--- Called by LocomotionController once it has taken the character over.
function CharacterAnimator.bind(character: Model, hum: Humanoid, root: BasePart): ()
	CharacterAnimator.unbind()

	local animator = hum:FindFirstChildOfClass("Animator")
	if not animator then
		animator = Instance.new("Animator")
		animator.Parent = hum
	end
	assert(animator, "player Animator missing")

	-- The stock Animate script keys off the Humanoid state machine, which
	-- is off; its assets are still the fallback for every empty slot.
	local animate = character:FindFirstChild("Animate")
	if animate and animate:IsA("LocalScript") then
		animate.Enabled = false
	end
	for _, track in animator:GetPlayingAnimationTracks() do
		track:Stop(0)
	end

	local layers: { [string]: Layer } = {}
	local function layer(key: string, id: string?, priority: Enum.AnimationPriority)
		if not id then
			return
		end
		local track = loadTrack(animator, id, priority, true)
		if track then
			track:Play(0, MIN_WEIGHT, 1)
			layers[key] = { Track = track, Weight = MIN_WEIGHT }
		end
	end

	-- The shipped set; generated clips fill its empty slots (Studio only);
	-- live /animslot overrides go on top.
	local set = table.clone(PlayerAnimations)
	for name, id in generatedIds() do
		if not AnimationCore.slot(set, name) then
			set[name] = id
		end
	end
	for name, id in overrides do
		set[name] = id
	end
	-- The equipped stance may replace whole baseline slots (a heavier run).
	if stance and stance.SlotOverrides then
		for name in stance.SlotOverrides do
			local id = AnimationCore.resolveBaseSlot(set, stance, name, generatedIds())
			if id then
				set[name] = id
			end
		end
	end
	local directionalWalk = AnimationCore.hasDirectionalSet(set, "Walk")
	local directionalRun = AnimationCore.hasDirectionalSet(set, "Run")

	layer(
		"Idle",
		AnimationCore.slot(set, "Idle") or stockId(animate, "idle"),
		Enum.AnimationPriority.Idle
	)
	if directionalWalk then
		for _, d in AnimationCore.DIRECTIONS do
			layer(
				"Walk" .. d,
				AnimationCore.slot(set, "Walk" .. d),
				Enum.AnimationPriority.Movement
			)
		end
	else
		layer(
			"Walk",
			AnimationCore.slot(set, "WalkForward") or stockId(animate, "walk"),
			Enum.AnimationPriority.Movement
		)
	end
	if directionalRun then
		for _, d in AnimationCore.DIRECTIONS do
			layer("Run" .. d, AnimationCore.slot(set, "Run" .. d), Enum.AnimationPriority.Movement)
			if d ~= "Forward" then
				local slot = "Sprint" .. d
				layer(slot, AnimationCore.slot(set, slot), Enum.AnimationPriority.Movement)
			end
		end
	else
		layer(
			"Run",
			AnimationCore.slot(set, "RunForward") or stockId(animate, "run"),
			Enum.AnimationPriority.Movement
		)
	end
	layer("Sprint", AnimationCore.slot(set, "Sprint"), Enum.AnimationPriority.Movement)
	layer(
		"Rise",
		AnimationCore.slot(set, "Rise") or stockId(animate, "jump"),
		Enum.AnimationPriority.Movement
	)
	layer(
		"Fall",
		AnimationCore.slot(set, "Fall") or stockId(animate, "fall"),
		Enum.AnimationPriority.Movement
	)

	local oneShots: { [string]: AnimationTrack } = {}
	for _, name in
		{
			"JumpStart",
			"LandSoft",
			"LandHard",
			"RollForward",
			"RollBackward",
			"RollLeft",
			"RollRight",
			"Backstep",
			-- The air dash, per direction relative to facing (owner 2026-10-10: these were never loaded, so only
			-- the procedural lean played).
			"AirDashForward",
			"AirDashBackward",
			"AirDashLeft",
			"AirDashRight",
			"TurnLeft",
			"TurnRight",
		}
	do
		local id = AnimationCore.slot(set, name)
		if id then
			-- PRIORITY LADDER (room for weapons, PLAYER_ABILITIES.md §6.1):
			-- Idle < Movement (locomotion) < Action (a weapon's grip, later;
			-- landings and the take-off now) < Action2 (rolls, backstep, air
			-- dash: whole-body moves that override a grip) < Action3/4
			-- (weapon attacks, later).
			local wholeBody = string.sub(name, 1, 4) == "Roll"
				or name == "Backstep"
				or string.sub(name, 1, 7) == "AirDash"
			local priority = if wholeBody
				then Enum.AnimationPriority.Action2
				else Enum.AnimationPriority.Action
			local track = loadTrack(animator, id, priority, false)
			if track then
				oneShots[name] = track
			end
		end
	end
	-- Transitions play at the gait's own priority (the gait loops are weighted down under them), so a weapon
	-- stance's upper-body carry still sits on top.
	for _, name in TRANSITION_SLOTS do
		local id = AnimationCore.slot(set, name)
		if id then
			local track = loadTrack(animator, id, Enum.AnimationPriority.Movement, false)
			if track then
				oneShots[name] = track
			end
		end
	end

	-- The joints the procedural layer bends. R15: LowerTorso.Root, Waist,
	-- Neck. R6: RootJoint and Neck (no waist, so no counter-turn).
	local rootJoint = findJoint(character, function(m)
		return m.Part0 == root
	end)
	local lower = character:FindFirstChild("LowerTorso")
	local rollRoot = lower and lower:FindFirstChild("Root")
	local upper = character:FindFirstChild("UpperTorso")
	local carryWaist = upper and upper:FindFirstChild("Waist")
	local waist = findJoint(character, function(m)
		return m.Name == "Waist"
	end)
	local neck = findJoint(character, function(m)
		return m.Name == "Neck"
	end)

	local tune = GameConfig.CharacterAnimation
	rig = {
		Character = character,
		Humanoid = hum,
		Root = root,
		Animator = animator,
		Layers = layers,
		OneShots = oneShots,
		DirectionalWalk = directionalWalk,
		DirectionalRun = directionalRun,
		Footwork = AttackFootwork.bind(
			character,
			ReplicatedStorage:FindFirstChild("LuckboundAnimations"),
			layers,
			GaitContacts,
			overrides
		),
		RootJoint = rootJoint,
		RollRoot = if rollRoot and rollRoot:IsA("AnimationConstraint") then rollRoot else nil,
		RootC0 = if rootJoint then rootJoint.C0 else CFrame.identity,
		Waist = waist,
		CarryWaist = if carryWaist and carryWaist:IsA("AnimationConstraint")
			then carryWaist
			else nil,
		WaistC0 = if waist then waist.C0 else CFrame.identity,
		Neck = neck,
		NeckC0 = if neck then neck.C0 else CFrame.identity,
		Running = if tune.Sounds
			then makeSound(root, SOUND_RUNNING, tune.RunningVolume, true)
			else nil,
		Jump = if tune.Sounds then makeSound(root, SOUND_JUMP, tune.JumpVolume, false) else nil,
		Land = if tune.Sounds then makeSound(root, SOUND_LAND, tune.LandVolume, false) else nil,
	}

	actionTracks = {}
	combatTrack = nil
	combatFadeAt = 0
	combatSuppress = 0
	footworkWeight = 0
	buildStanceLayers(rig :: Rig)

	legYaw, leanPitch, leanBank, headYaw, headPitch, chestYaw = 0, 0, 0, 0, 0, 0
	lastForwardSpeed = 0
	lastFacingYaw = nil
	lastLookYaw, lookYawRate = nil, 0
	landKind, landedAt = "NONE", -math.huge
	rollKind = nil
	rollYaw = 0
	table.clear(stopTracks)
	neutralSeconds, stridePhase = nil, 0
	stopForward, stopRight = 1, 0
end

--- Puts every joint back and stops everything (death, respawn).
function CharacterAnimator.unbind(): ()
	local r = rig
	if not r then
		return
	end
	if r.RootJoint then
		pose(r.RootJoint, r.RootC0, r.RootC0)
	end
	if r.Waist then
		pose(r.Waist, r.WaistC0, r.WaistC0)
	end
	if r.Neck then
		pose(r.Neck, r.NeckC0, r.NeckC0)
	end
	-- Constraints fall back to the Animator's own pose by being left alone.
	table.clear(written)
	for _, l in r.Layers do
		l.Track:Stop(0)
	end
	for _, track in stopTracks do
		track:Stop(0)
	end
	table.clear(stopTracks)
	stopStanceLayers(0)
	stopCombat(0)
	for _, track in actionTracks do
		track:Stop(0)
	end
	actionTracks = {}
	if r.Running then
		r.Running:Stop()
	end
	CameraController.kick(ROLL_KICK, 0)
	rig = nil
end

-- === events ==========================================================

-- The roll's clip, while it plays, so it can be blended out at the end.
local rollTrack: AnimationTrack? = nil

local function playOneShot(name: string, duration: number?): boolean
	local r = rig
	local track = r and r.OneShots[name]
	if not track then
		return false
	end
	if
		string.sub(name, 1, 4) == "Roll"
		or name == "Backstep"
		or string.sub(name, 1, 7) == "AirDash"
	then
		rollTrack = track
	end
	local fade = if name == "Backstep"
		then GameConfig.Locomotion.BackstepFadeInSeconds
		else GameConfig.CharacterAnimation.AirFadeSeconds
	track:Play(fade, 1, 1)
	-- Fit the clip to the move's own length, whatever it was authored at.
	if duration and duration > 0 and track.Length > 0 then
		track:AdjustSpeed(track.Length / duration)
	end
	return true
end

function CharacterAnimator.onJump(): ()
	playOneShot("JumpStart")
	local r = rig
	if r and r.Jump then
		r.Jump:Play()
	end
end

--- A landing at `fallSpeed` studs/s downward.
function CharacterAnimator.onLand(fallSpeed: number, now: number): ()
	local kind = AnimationCore.landing(fallSpeed, GameConfig)
	if kind == "NONE" then
		return
	end
	-- A jump strike already absorbs the landing. A normal landing started
	-- underneath it would surface halfway through as the strike fades.
	local absorbed = combatTrack ~= nil
		or combatSuppress > 0
		or playOneShot(if kind == "HARD" then "LandHard" else "LandSoft")
	landKind, landedAt = if absorbed then "NONE" else kind, now
	local r = rig
	if r and r.Land then
		r.Land.Volume = GameConfig.CharacterAnimation.LandVolume
			* (if kind == "HARD" then 1 else 0.6)
		r.Land:Play()
	end
end

--- Title-cases a direction for a slot name: "FORWARD" -> "Forward".
local function slotDirection(relative: string): string
	return string.sub(relative, 1, 1) .. string.lower(string.sub(relative, 2))
end

local burstWind: (BasePart, Vector3) -> ()
local puffDust: (BasePart, Vector3, number) -> ()

--- A roll, backstep or air dash starting. `kind` is "ROLL" / "BACKSTEP" /
--- "AIRDASH"; `relative` its direction against facing; `worldDirection`
--- the way it actually goes, for the wind.
function CharacterAnimator.onRoll(
	kind: string,
	relative: string,
	now: number,
	duration: number,
	worldDirection: Vector3
): ()
	rollKind, rollRelative = kind, relative
	rollYaw, rollTravel = 0, worldDirection
	rollLaunchYaw = nil
	rollStartedAt, rollDuration = now, math.max(duration, 1e-3)
	local slot = if kind == "BACKSTEP"
		then "Backstep"
		elseif kind == "AIRDASH" then "AirDash" .. slotDirection(relative)
		else "Roll" .. slotDirection(relative)
	-- A roll blends into the next stride as soon as travel ends. Only the
	-- neutral backstep still lands and settles in place during recovery.
	local playSeconds = if kind == "BACKSTEP"
		then duration + GameConfig.Locomotion.RollRecoverySeconds
		else duration + GameConfig.Locomotion.RollExitBlendSeconds
	rollHasClip = playOneShot(slot, playSeconds)

	local r = rig
	if r and GameConfig.Locomotion.RollWind then
		burstWind(r.Root, worldDirection)
	end
	if r and kind ~= "AIRDASH" then
		local tune = GameConfig.Locomotion
		local root = r.Root
		puffDust(root, worldDirection, tune.RollDustPushCount)
		if kind == "ROLL" then
			task.delay(duration * tune.RollDustLandProgress, function()
				-- Only if this same roll is still the one playing.
				if rig == r and root.Parent and rollStartedAt == now then
					puffDust(root, rollTravel, tune.RollDustLandCount)
				end
			end)
		end
	end

	CameraController.kick(ROLL_KICK, AnimationCore.dodgeFovKick(kind, 0, GameConfig.Locomotion))
end

-- === the roll's look =================================================

-- A pale, faintly blue white: air, not light. Kept apart from gold, which
-- the game uses for things to press.
local WIND_COLOR = Color3.fromRGB(226, 238, 255)

local function windPart(size: Vector3, cf: CFrame, transparency: number): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.ForceField
	part.Color = WIND_COLOR
	part.Transparency = transparency
	part.Size = size
	part.CFrame = cf
	return part
end

--- A DISCRETE BURST OF WIND where the move starts: short streaks of air
--- left behind along the way it goes, stretching out and fading within
--- RollWindSeconds. Owner, 2026-09-28: instead of afterimages; no ground ring.
burstWind = function(root: BasePart, worldDirection: Vector3)
	local tune = GameConfig.Locomotion
	local seconds = tune.RollWindSeconds
	local flat = Vector3.new(worldDirection.X, 0, worldDirection.Z)
	local dir = if flat.Magnitude > 1e-3
		then flat.Unit
		else Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z).Unit
	local right = dir:Cross(Vector3.yAxis)
	local centre = root.Position

	local folder = Instance.new("Folder")
	folder.Name = "LuckboundRollWind"
	local fade = TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

	-- Streaks spread across the body's width and height, staggered front to
	-- back so they read as a gust rather than a row of sticks.
	local count = tune.RollWindStreaks
	local length = tune.RollWindStreakLengthStuds
	local thick = tune.RollWindStreakThickness
	for i = 1, count do
		local f = (i - 1) / math.max(count - 1, 1) -- 0..1 across
		local across = (f - 0.5) * 2.4
		local height = -1.6 + ((i * 0.618) % 1) * 3.0
		local back = 0.8 + ((i * 0.382) % 1) * 1.6
		local at = centre + Vector3.new(0, height, 0) + right * across - dir * back
		local streak = windPart(
			Vector3.new(thick, thick, length * 0.35),
			CFrame.lookAt(at, at + dir),
			tune.RollWindTransparency
		)
		streak.Parent = folder
		local tail = at - dir * length * 0.6
		TweenService:Create(streak, fade, {
			Size = Vector3.new(thick * 0.3, thick * 0.3, length),
			CFrame = CFrame.lookAt(tail, tail + dir),
			Transparency = 1,
		}):Play()
	end

	folder.Parent = Workspace
	task.delay(seconds + 0.1, function()
		folder:Destroy()
	end)
end

local DUST_COLOR = Color3.fromRGB(214, 206, 190)

--- A SOFT PUFF OF DUST at the feet, kicked back against the way the move
--- goes. Finds the floor below the body; over a drop there is no floor to
--- kick up, so there is no dust.
puffDust = function(root: BasePart, worldDirection: Vector3, count: number)
	if count <= 0 then
		return
	end
	local tune = GameConfig.Locomotion
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { root.Parent :: Instance }
	local hit =
		Workspace:Raycast(root.Position, Vector3.new(0, -tune.RollDustFloorReachStuds, 0), params)
	if not hit then
		return
	end
	local flat = Vector3.new(worldDirection.X, 0, worldDirection.Z)
	local dir = if flat.Magnitude > 1e-3 then flat.Unit else root.CFrame.LookVector

	local holder =
		windPart(Vector3.new(1.6, 0.1, 1.2), CFrame.lookAt(hit.Position, hit.Position + dir), 1)
	holder.Name = "LuckboundRollDust"
	local dust = Instance.new("ParticleEmitter")
	dust.Enabled = false
	dust.Texture = "rbxasset://textures/particles/smoke_main.dds"
	dust.Color = ColorSequence.new(DUST_COLOR)
	dust.LightInfluence = 1
	dust.EmissionDirection = Enum.NormalId.Back
	dust.Speed = NumberRange.new(tune.RollDustSpeed * 0.5, tune.RollDustSpeed)
	dust.SpreadAngle = Vector2.new(35, 35)
	dust.Drag = 5
	dust.Acceleration = Vector3.new(0, 2, 0)
	dust.Rotation = NumberRange.new(0, 360)
	dust.RotSpeed = NumberRange.new(-60, 60)
	dust.Lifetime = NumberRange.new(tune.RollDustSeconds * 0.7, tune.RollDustSeconds)
	dust.Size = NumberSequence.new(tune.RollDustSizeStuds * 0.4, tune.RollDustSizeStuds)
	dust.Transparency = NumberSequence.new(tune.RollDustTransparency, 1)
	dust.Parent = holder
	holder.Parent = Workspace
	dust:Emit(count)
	task.delay(tune.RollDustSeconds + 0.1, function()
		holder:Destroy()
	end)
end

-- === the frame =======================================================

-- The gait layer each carry slot keeps step with (directional rigs name it ...Forward).
local CARRY_GAIT = {
	Walk = { "WalkForward", "Walk" },
	Run = { "RunForward", "Run" },
	Sprint = { "Sprint", "Sprint" },
}

local function setWeight(key: string, target: number, alpha: number, rate: number?)
	local r = rig
	local l = r and r.Layers[key]
	if not l then
		return
	end
	l.Weight += (target - l.Weight) * alpha
	l.Track:AdjustWeight(math.max(l.Weight, MIN_WEIGHT), 0)
	if rate then
		l.Track:AdjustSpeed(rate)
	end
end

-- Keep overlapping gait loops on the same supporting foot. The distance covered
-- by a cycle is the weighted stride length of the visible tracks. Keep stock
-- fallbacks and tracks that haven't loaded yet out of the calculation.
local function syncGroundGaits(r: Rig, speed: number, dt: number)
	local distance, seconds, weight = 0, 0, 0
	for name in GaitContacts do
		local layer = r.Layers[name]
		if layer and layer.Weight > MIN_WEIGHT and layer.Track.Length > 0 then
			distance += layer.Weight * GroundSpeeds[name] * layer.Track.Length
			seconds += layer.Weight * layer.Track.Length
			weight += layer.Weight
		end
	end
	-- Clamp once on the blended stride. Independently clamping a slow walk would
	-- put its clock behind the feet and force a seek every few frames.
	local frequency = AnimationCore.strideFrequency(speed, weight, distance, seconds, GameConfig)
	if not frequency then
		return
	end
	stridePhase = (stridePhase + frequency * dt) % 1
	local tune = GameConfig.CharacterAnimation
	for name, contact in GaitContacts do
		local layer = r.Layers[name]
		if layer and layer.Weight > MIN_WEIGHT then
			local track = layer.Track
			local rate, position = AnimationCore.carrySync(
				stridePhase,
				1,
				frequency,
				track.TimePosition,
				track.Length,
				contact,
				tune.GaitPhaseToleranceSeconds
			)
			if rate then
				track:AdjustSpeed(rate)
			end
			if position and track.IsPlaying then
				track.TimePosition = position
			end
		end
	end
end

--- Every frame, from LocomotionController.
---
---   ctx = {
---     Now, Mode ("GROUND"/"AIR"/"ROLL"/"LOCKED"), Sprinting, Grounded,
---     RollMoving, RollDirection, LookAt: Vector3? (lock-on target; nil = camera), Held, FreeGround, SteerableLock,
---     Striking (an attack holds the facing: the body does not follow the camera),
---   }
function CharacterAnimator.update(ctx: any, dt: number): ()
	local r = rig
	if not r or not r.Root.Parent then
		return
	end
	local tune = GameConfig.CharacterAnimation
	local now = ctx.Now
	local root = r.Root

	-- === measure ===
	local velocity = root.AssemblyLinearVelocity
	local look = root.CFrame.LookVector
	local forwardSpeed, rightSpeed =
		AnimationCore.localVelocity(look.X, look.Z, velocity.X, velocity.Z)
	local speed = math.sqrt(forwardSpeed * forwardSpeed + rightSpeed * rightSpeed)
	local angle = AnimationCore.moveAngle(forwardSpeed, rightSpeed)

	local facingYaw = math.atan2(-look.X, -look.Z)
	local yawRate = if lastFacingYaw and dt > 0
		then AnimationCore.wrap(facingYaw - lastFacingYaw) / dt
		else 0
	lastFacingYaw = facingYaw
	local acceleration = if dt > 0 then (forwardSpeed - lastForwardSpeed) / dt else 0
	lastForwardSpeed = forwardSpeed

	-- An air dash is a roll in the rules but reads as airborne to the body.
	local airDash = rollKind == "AIRDASH" and ctx.RollMoving
	local rolling = ctx.Mode == "ROLL" and not airDash
	local airborne = ctx.Mode == "AIR" or airDash or (ctx.Mode == "LOCKED" and not ctx.Grounded)
	local blend = AnimationCore.smoothAlpha(dt, tune.FadeSeconds)
	local airBlend = AnimationCore.smoothAlpha(dt, tune.AirFadeSeconds)

	-- A neutral gap between opposite keys is not a stop. Never play the deep brake
	-- on a pivot, or let a settle clip compete with a jump, roll or attack.
	local held: Vector3 = ctx.Held or Vector3.zero
	local movingInput = held.Magnitude > 0
	local freeGround = ctx.FreeGround and combatTrack == nil
	local driveGait = freeGround or ctx.SteerableLock
	if freeGround and movingInput then
		stopForward, stopRight = AnimationCore.localVelocity(look.X, look.Z, held.X, held.Z)
	end
	for i = #stopTracks, 1, -1 do
		local track = stopTracks[i]
		if not track.IsPlaying or movingInput or not freeGround then
			if track.IsPlaying then
				track:Stop(tune.TransitionFadeOutSeconds)
			end
			table.remove(stopTracks, i)
		end
	end
	local shouldSettle: boolean
	neutralSeconds, shouldSettle = AnimationCore.transition(neutralSeconds, {
		Held = movingInput,
		FreeGround = freeGround,
		Busy = #stopTracks > 0,
		Speed = speed,
		Dt = dt,
	}, GameConfig)
	if shouldSettle then
		local along, across, side = AnimationCore.stopSlots(stopForward, stopRight, stridePhase)
		local fallback = r.OneShots["WalkStop" .. AnimationCore.plantedFoot(stridePhase, 0)]
		local first, second = r.OneShots[along] or fallback, r.OneShots[across] or fallback
		local function playStop(track: AnimationTrack?, weight: number)
			if track and weight > MIN_WEIGHT then
				track:Play(tune.TransitionFadeInSeconds, weight, tune.StopPlaybackRate)
				table.insert(stopTracks, track)
			end
		end
		if first == second then
			playStop(first, 1)
		else
			playStop(first, 1 - side)
			playStop(second, side)
		end
	end
	local transitionWeight = 0
	for _, track in stopTracks do
		transitionWeight += track.WeightCurrent
	end
	local gaitShare = math.max(0, 1 - transitionWeight)

	-- === ground blend ===
	local moving = math.clamp(speed / tune.IdleSpeed, 0, 1)
	local run = AnimationCore.runBlend(speed, GameConfig)
	local ground = (if airborne or rolling then 0 else 1) * gaitShare
	local sprinting = ctx.Sprinting and r.Layers.Sprint ~= nil

	-- Use intent for free-ground direction, avoiding one frame of stale velocity
	-- on a reversal. setWeight already smooths the resulting blend once.
	if driveGait and movingInput then
		local forward, right = AnimationCore.localVelocity(look.X, look.Z, held.X, held.Z)
		angle = AnimationCore.moveAngle(forward, right)
	end
	local direction = AnimationCore.directionalWeights(angle)

	local reverse, targetLegYaw = AnimationCore.procedural(angle, GameConfig)
	local walkRate = AnimationCore.playbackRate(speed, tune.WalkClipSpeed, GameConfig)
	local runRate = AnimationCore.playbackRate(speed, tune.RunClipSpeed, GameConfig)
	local sign = if reverse then -1 else 1

	-- Turning on the spot steps the feet with a little walk.
	-- Only the fallback walk has an in-place stepping layer. Reducing idle weight
	-- without a replacement let the bind pose through during stationary camera turns.
	local turning = if ground > 0 and not r.DirectionalWalk
		then AnimationCore.turnInPlace(speed, yawRate, GameConfig)
		else 0
	local walkWeight = ground * moving * (1 - run)
	local runWeight = ground * moving * run
	-- The forward slot keeps its original name. Each other direction can
	-- independently replace its run with a longer sprint stride.
	local sprintFraction = if sprinting then direction.Forward else 0

	setWeight("Idle", ground * (1 - moving) * (1 - turning), blend)
	if r.DirectionalWalk then
		for _, d in AnimationCore.DIRECTIONS do
			-- Each direction has its own measured foot speed.
			local clipSpeed = GroundSpeeds["Walk" .. d] or tune.WalkClipSpeed
			setWeight(
				"Walk" .. d,
				walkWeight * direction[d],
				blend,
				AnimationCore.playbackRate(speed, clipSpeed, GameConfig)
			)
		end
	else
		setWeight(
			"Walk",
			walkWeight + ground * turning,
			blend,
			if turning > 0 and moving < 1 then 0.8 else walkRate * sign
		)
	end
	if r.DirectionalRun then
		for _, d in AnimationCore.DIRECTIONS do
			local clipSpeed = GroundSpeeds["Run" .. d] or tune.RunClipSpeed
			local fast = if d == "Forward" then "Sprint" else "Sprint" .. d
			local useSprint = sprinting and r.Layers[fast] ~= nil
			local weight = runWeight * direction[d]
			setWeight(
				"Run" .. d,
				if useSprint then 0 else weight,
				blend,
				AnimationCore.playbackRate(speed, clipSpeed, GameConfig)
			)
			setWeight(
				fast,
				if useSprint then weight else 0,
				blend,
				AnimationCore.playbackRate(
					speed,
					GroundSpeeds[fast] or tune.SprintClipSpeed,
					GameConfig
				)
			)
		end
	else
		setWeight("Run", runWeight * (1 - sprintFraction), blend, runRate * sign)
		setWeight(
			"Sprint",
			runWeight * sprintFraction,
			blend,
			AnimationCore.playbackRate(
				speed,
				GroundSpeeds.Sprint or tune.SprintClipSpeed,
				GameConfig
			)
		)
	end
	if driveGait and movingInput and speed >= tune.IdleSpeed then
		syncGroundGaits(r, speed, dt)
	end

	-- === air ===
	local rising = airborne and velocity.Y > 0
	setWeight("Rise", if rising then 1 else 0, airBlend)
	setWeight("Fall", if airborne and not rising then 1 else 0, airBlend)

	-- === weapon stance: the SAME gait weights, an upper-body carry on top ===
	local carryYaw = 0
	local wristYaw = 0
	if next(stanceLayers) ~= nil then
		-- Keep the idle carry through the stop so the off hand stays on the hilt.
		local settling = (if airborne or rolling then 0 else 1) * transitionWeight
		-- Sideways and backward have a carry of their own, when the stance ships one.
		local ahead = if stanceLayers.Strafe then direction.Forward else 1
		local side = "Left"
		for _, d in { "Right", "Backward" } do
			if direction[d] > direction[side] then
				side = d
			end
		end
		local sideGait = (if run > 0.5 then "Run" else "Walk") .. side
		if sprinting and run > 0.5 and r.Layers["Sprint" .. side] then
			sideGait = "Sprint" .. side
		end
		local gait = {
			Idle = ground * (1 - moving) * (1 - turning) + settling,
			Walk = walkWeight * ahead + ground * turning,
			Run = runWeight * (ahead - sprintFraction),
			Strafe = (walkWeight + runWeight) * (1 - ahead),
			Sprint = ground * moving * run * sprintFraction,
			Rise = if rising then 1 else 0,
			Fall = if airborne and not rising then 1 else 0,
		}
		local flags = {
			LookAt = ctx.LookAt ~= nil and not ctx.Sprinting,
			CombatReady = now < combatReadyUntil,
		}
		-- Out of a fight a relaxed stance leaves the arm where it hangs, the weapon in the hand.
		carryReady = AnimationCore.carryReadiness(carryReady, stance, flags, dt, GameConfig)
		gait.Idle *= carryReady * carryReady * (3 - 2 * carryReady)
		local wanted = AnimationCore.stanceWeights(stance, gait, flags, generatedIds())
		local stanceAlpha = if airborne then airBlend else blend
		local carryWeight = 0
		for slotName, layer in stanceLayers do
			local target = wanted[slotName] or 0
			layer.Weight += (target - layer.Weight) * stanceAlpha
			carryWeight += layer.Weight
			layer.Track:AdjustWeight(math.max(layer.Weight, MIN_WEIGHT), 0)
			if slotName == "Walk" then
				layer.Track:AdjustSpeed(walkRate)
			elseif slotName == "Run" then
				layer.Track:AdjustSpeed(runRate)
			elseif slotName == "Sprint" then
				layer.Track:AdjustSpeed(
					AnimationCore.playbackRate(
						speed,
						GroundSpeeds.Sprint or tune.SprintClipSpeed,
						GameConfig
					)
				)
			end
			-- The carry's arm swing follows the legs: lock its phase to the gait clip it rides on.
			local sideCarry = slotName == "Strafe"
				or (
					not stanceLayers.Strafe
					and (slotName == "Walk" or slotName == "Run")
					and direction[side] > direction.Forward
				)
			local gaitKeys = if sideCarry then { sideGait, sideGait } else CARRY_GAIT[slotName]
			if gaitKeys and r then
				local gaitName = if r.Layers[gaitKeys[1]] then gaitKeys[1] else gaitKeys[2]
				local gaitLayer = r.Layers[gaitName]
				if gaitLayer then
					local g, c = gaitLayer.Track, layer.Track
					local rate, position = AnimationCore.carrySync(
						g.TimePosition,
						g.Length,
						g.Speed,
						c.TimePosition,
						c.Length,
						-- 0 = the carry's phase 0 (sword arm forward) on the gait's LEFT foot strike: the arm swings
						-- against the opposite leg whichever loop the gait is (owner: a "same arm" walk otherwise).
						(tune.CarryPhaseOffset[slotName] or 0)
							- (GaitContacts[gaitKeys[1]] or 0), -- by slot: both layer names play that clip
						tune.CarryPhaseToleranceSeconds
					)
					if rate then
						c:AdjustSpeed(rate)
					end
					if position then
						c.TimePosition = position
					end
				end
			end
		end
		-- The carry replaces the gait's authored waist counter-turn. Restore it
		-- from the actual leg blend, including reversals and diagonal movement.
		local lateral = 0
		for _, gaitName in { "Walk", "Run", "Sprint" } do
			local left, right = r.Layers[gaitName .. "Left"], r.Layers[gaitName .. "Right"]
			if left and right then
				lateral += right.Weight - left.Weight
			end
		end
		local sideWeight = lateral * math.min(carryWeight, 1)
		carryYaw = math.rad(tune.CarryStrafeCounterDegrees) * sideWeight
		if stance and stance.StrafeWristDegrees and stanceLayers.Strafe then
			wristYaw = math.rad(stance.StrafeWristDegrees) * sideWeight
		end
	end
	-- An attack hands back to the carry: fade it out while the carry is
	-- already weighted underneath, so there is no snap.
	local acting, hold = combatTrack, landingAt
	if acting and not hold and now >= combatFadeAt then
		stopCombat(combatOutSeconds)
	elseif acting and acting.Length > 0 and combatClipSeconds > 0 then
		-- Length may still be zero on the first play of a registered clip.
		-- Fit even that first swing to the same clock as its active window.
		local elapsed = now - combatStartedAt
		if hold and elapsed >= hold then
			if acting.Speed ~= 0 or not combatTimed then
				acting:AdjustSpeed(0)
				acting.TimePosition = acting.Length * hold / combatClipSeconds
				combatTimed = true
			end
		elseif not combatTimed then
			acting:AdjustSpeed(acting.Length / combatClipSeconds)
			acting.TimePosition = acting.Length * math.clamp(elapsed / combatClipSeconds, 0, 1)
			combatTimed = true
		end
	end
	-- The clip drives the whole body: the procedural layer yields to it while it
	-- plays and returns as it fades out (0 with no attack = unchanged).
	combatSuppress = AnimationCore.suppressStep(
		combatSuppress,
		combatTrack ~= nil,
		dt,
		math.max(tune.CombatSuppressInSeconds, combatInSeconds),
		math.max(tune.CombatSuppressOutSeconds, combatOutSeconds)
	)
	local leanScale = AnimationCore.suppressScale(combatSuppress, tune.CombatSuppressLean)
	local legYawScale = AnimationCore.suppressScale(combatSuppress, tune.CombatSuppressLegYaw)
	local waistScale = AnimationCore.suppressScale(combatSuppress, tune.CombatSuppressWaist)
	local headScale = AnimationCore.suppressScale(combatSuppress, tune.CombatSuppressHeadLook)

	-- === procedural: legs ===
	-- Only while the fallback strafe is in use and the feet are on the floor.
	local strafeLegs = not (if run > 0.5 then r.DirectionalRun else r.DirectionalWalk)
	local wantLegYaw = if strafeLegs and ground > 0 and moving > 0.5 then targetLegYaw else 0
	legYaw += (wantLegYaw - legYaw) * AnimationCore.smoothAlpha(dt, tune.LegYawSmoothSeconds)

	-- === procedural: lean ===
	local runSpeed = math.max(tune.RunClipSpeed, 1e-3)
	local wantPitch, wantBank = 0, 0
	if ground > 0 then
		wantPitch, wantBank =
			AnimationCore.lean(acceleration, yawRate, speed / runSpeed, ctx.Sprinting, GameConfig)
	end
	local leanAlpha = AnimationCore.smoothAlpha(dt, tune.LeanSmoothSeconds)
	leanPitch += (wantPitch - leanPitch) * leanAlpha
	leanBank += (wantBank - leanBank) * leanAlpha

	-- === procedural: turning through an attack ===
	-- The shoulders and the weapon lead, the hips follow; zero whenever the body is not turning, so a strike is straight.
	local wantTwist = 0
	if combatTrack then
		attackSeenAt = now
	end
	local settle = GameConfig.Locomotion.LockExitWindowSeconds
		+ GameConfig.Locomotion.LockExitTurnSeconds
	if now < attackSeenAt + settle then
		local most = math.rad(tune.AttackTurnTwistMaxDegrees)
		wantTwist = math.clamp(yawRate * math.rad(tune.AttackTurnTwistPerRate), -most, most)
	end
	turnTwist += (wantTwist - turnTwist) * AnimationCore.smoothAlpha(
		dt,
		tune.AttackTurnTwistSmoothSeconds
	)

	-- === procedural: landing dip ===
	local dip = AnimationCore.landingDip(landKind, now - landedAt, GameConfig)

	-- === procedural: roll ===
	local tumblePitch, tumbleBank, tumbleDip = 0, 0, 0
	local kind = rollKind
	local rollTail = now - rollStartedAt - rollDuration
	local easingRoll = kind == "ROLL"
		and not ctx.RollMoving
		and rollTail < GameConfig.Locomotion.RollRecoverySeconds
	if kind and ctx.RollMoving then
		rollTravel = ctx.RollDirection
		if kind ~= "BACKSTEP" then
			local forward, right =
				AnimationCore.localVelocity(look.X, look.Z, rollTravel.X, rollTravel.Z)
			local desired = AnimationCore.rollYaw(forward, right, rollRelative)
			if kind == "AIRDASH" then
				rollYaw = desired
			elseif ctx.FacingHeld then
				-- Never remap a tucked forward flip onto a reversed axis just
				-- because several direction keys were pressed in succession.
				local launch = rollLaunchYaw or desired
				local bank = AnimationCore.rollBank(launch, desired, tune)
				rollYaw = AnimationCore.followRollYaw(
					if rollLaunchYaw then rollYaw else launch,
					bank,
					dt,
					tune
				)
				rollLaunchYaw = launch
			else
				-- Free view already turns the whole body toward travel.
				rollYaw = 0
			end
		end
		local progress = math.clamp((now - rollStartedAt) / rollDuration, 0, 1)
		local arc = math.sin(progress * math.pi)
		if not rollHasClip and kind == "BACKSTEP" then
			-- A short hop back: the body leans away and dips.
			tumblePitch = 0.3 * arc
			tumbleDip = 0.4 * arc
		elseif not rollHasClip and kind == "AIRDASH" then
			-- A lean into the dash's direction, relative to facing.
			local lean = math.rad(GameConfig.Locomotion.AirDashLeanDegrees) * arc
			if rollRelative == "FORWARD" then
				tumblePitch = -lean
			elseif rollRelative == "BACKWARD" then
				tumblePitch = lean
			elseif rollRelative == "LEFT" then
				tumbleBank = lean
			else
				tumbleBank = -lean
			end
		elseif not rollHasClip and GameConfig.Locomotion.RollTumble then
			tumblePitch, tumbleBank, tumbleDip =
				AnimationCore.tumble(rollRelative, progress, GameConfig)
		end
	elseif kind and not rolling and not easingRoll then
		rollKind = nil
	end
	-- The move is over: blend the clip out rather than cutting it.
	local track = rollTrack
	if track and not (rollKind and ctx.RollMoving) and (not rolling or airborne) then
		rollTrack = nil
		if track.IsPlaying then
			track:Stop(GameConfig.Locomotion.RollExitBlendSeconds)
		end
	end
	-- Leave the standing pose alone as the roll settles into recovery.
	local rollYawNow = 0
	if kind == "AIRDASH" and ctx.RollMoving then
		rollYawNow = rollYaw
	elseif kind == "ROLL" and (rolling or easingRoll) then
		local recovery = math.max(GameConfig.Locomotion.RollRecoverySeconds, 1e-6)
		local u = math.clamp(rollTail / recovery, 0, 1)
		rollYawNow = rollYaw * (1 - u * u * (3 - 2 * u))
	end

	-- The camera eases back from its kick over the roll.
	if kind and ctx.RollMoving then
		local progress = math.clamp((now - rollStartedAt) / rollDuration, 0, 1)
		CameraController.kick(
			ROLL_KICK,
			AnimationCore.dodgeFovKick(kind, progress, GameConfig.Locomotion)
		)
	else
		CameraController.kick(ROLL_KICK, 0)
	end

	-- === the look: chest and head toward the camera or the target ===
	local camera = Workspace.CurrentCamera
	local twisting = CameraController.view() == "SHOULDER"
	local lookWorld = Vector3.zero
	if twisting then
		if ctx.LookAt then
			lookWorld = ctx.LookAt - root.Position
		elseif camera then
			lookWorld = camera.CFrame.LookVector
		end
	end
	local wantChest, wantHead, lookWeight = 0, 0, 0
	local flatLook = Vector3.new(lookWorld.X, 0, lookWorld.Z)
	if twisting and flatLook.Magnitude > 1e-3 then
		local view = CameraController.settings()
		local lookYaw = math.atan2(-flatLook.X, -flatLook.Z)
		-- A lock-on target is simply looked at; only a free camera is led.
		local cameraRate = if lastLookYaw
				and dt > 0
				and not ctx.LookAt
			then AnimationCore.wrap(lookYaw - lastLookYaw) / dt
			else 0
		lastLookYaw = lookYaw
		lookYawRate += (cameraRate - lookYawRate) * AnimationCore.smoothAlpha(
			dt,
			view.TurnRateSmoothSeconds
		)
		if not rolling and not ctx.Striking then
			wantChest, wantHead, lookWeight = AnimationCore.lookTwist(
				lookYaw - facingYaw + AnimationCore.turnLead(lookYawRate, view),
				chestYaw,
				view
			)
		end
	else
		lastLookYaw, lookYawRate = nil, 0
	end
	local chestSeconds = if twisting
		then CameraController.settings().ChestSeconds
		else tune.HeadSmoothSeconds
	chestYaw += (wantChest - chestYaw) * AnimationCore.smoothAlpha(dt, chestSeconds)

	-- === apply to the joints ===
	local throttled = r.Animator.EvaluationThrottled
	if not throttled then
		freshPose(r)
	end
	local rollRoot = r.RollRoot or r.RootJoint
	if rollRoot and math.abs(rollYawNow) > 1e-4 and not r.Animator.EvaluationThrottled then
		-- Rotate the animated axis and translation, keeping upright facing in
		-- the camera frame even on a reversal. Never restart a one-shot.
		local turn = CFrame.Angles(0, rollYawNow, 0)
		rollRoot.Transform = turn * rollRoot.Transform * turn:Inverse()
	end
	if r.RootJoint then
		pose(
			r.RootJoint,
			r.RootC0,
			bend(
				r.RootC0,
				CFrame.Angles(0, legYaw * legYawScale, 0)
					* CFrame.Angles(
						leanPitch * leanScale + tumblePitch,
						0,
						leanBank * leanScale + tumbleBank + turnTwist * tune.AttackTurnBankShare
					),
				Vector3.new(0, -(dip + tumbleDip), 0)
			)
		)
	end
	local carryCounter = carryYaw * waistScale
	local carryWaist = r.CarryWaist or r.Waist
	local waistTurn = carryCounter + (if r.Waist then turnTwist else 0)
	if carryWaist and math.abs(waistTurn) > 1e-4 and not r.Animator.EvaluationThrottled then
		carryWaist.Transform = CFrame.Angles(0, waistTurn, 0) * carryWaist.Transform
	end
	if r.Waist then
		pose(
			r.Waist,
			r.WaistC0,
			bend(
				r.WaistC0,
				CFrame.Angles(0, (chestYaw - legYaw * tune.WaistCounterFraction) * waistScale, 0)
			)
		)
	end

	-- Keep the shared ground phase under a moving attack. After touchdown
	-- ease the sampled feet back into the Animator's own moving tracks.
	local feet = r.Footwork
	if
		feet
		and driveGait
		and ctx.Grounded
		and (ctx.SteerableLock or footworkWeight > 0)
		and combatSuppress > 0
	then
		local target = if movingInput then moving else 0
		footworkWeight += (target - footworkWeight) * AnimationCore.smoothAlpha(
			dt,
			tune.CombatFootworkFadeSeconds
		)
		local amount = if combatTrack then footworkWeight else footworkWeight * combatSuppress
		if amount > MIN_WEIGHT and not r.Animator.EvaluationThrottled then
			AttackFootwork.apply(feet, stridePhase, amount, MIN_WEIGHT)
		end
	else
		footworkWeight = 0
	end
	if feet then
		if rolling or easingRoll or airDash or not (stance or combatSuppress > 0) then
			feet.ChestYaw, feet.WaistYaw = nil, nil
		elseif not r.Animator.EvaluationThrottled then
			AttackFootwork.limitTwist(feet, tune, dt, combatSuppress)
			if math.abs(wristYaw * waistScale) > 1e-4 then
				AttackFootwork.turnCarry(feet, wristYaw * waistScale)
			end
			if combatContact and ctx.Grounded and not landingAt then
				local weight = AnimationCore.contactWeight(combatContact, now - combatStartedAt)
				if weight > 0 then
					local model = r.Character:FindFirstChild(GameConfig.Combat.WeaponModelName)
					local handle = if model and model:IsA("Model") then model.PrimaryPart else nil
					local grip = handle and handle:FindFirstChild("LuckboundGrip")
					if grip and grip:IsA("Motor6D") then
						AttackFootwork.touchGround(
							feet,
							root,
							r.Humanoid.HipHeight,
							grip,
							combatContact.TipY,
							weight,
							tune
						)
					end
				end
			end
		end
	end

	-- === head look ===
	local neck = r.Neck
	local torso = neck and neck.Part0
	if neck and torso and tune.HeadLook then
		local lookAt: Vector3? = ctx.LookAt
		local head = neck.Part1
		local from = if head then head.Position else root.Position
		local dirWorld = if lookAt
			then lookAt - from
			elseif camera and tune.HeadLookCamera then camera.CFrame.LookVector
			else Vector3.zero
		local wantYaw, wantPitch2 = 0, 0
		if twisting then
			-- Yaw from the shared twist; pitch from how far up or down the look
			-- is, faded with it.
			local flat = Vector3.new(lookWorld.X, 0, lookWorld.Z).Magnitude
			local maxPitch = math.rad(tune.MaxHeadPitchDegrees)
			wantYaw = wantHead
			wantPitch2 = math.clamp(
				math.atan2(lookWorld.Y, math.max(flat, 1e-3)),
				-maxPitch,
				maxPitch
			) * lookWeight
		elseif dirWorld.Magnitude > 1e-3 and not rolling then
			-- Against the way the body faces: the steadying below takes the torso's own twist out.
			local d = root.CFrame:VectorToObjectSpace(dirWorld.Unit)
			wantYaw, wantPitch2 = AnimationCore.headLook(d.X, d.Y, d.Z, GameConfig)
		end
		local headAlpha = AnimationCore.smoothAlpha(
			dt,
			if twisting then CameraController.settings().HeadSeconds else tune.HeadSmoothSeconds
		)
		headYaw += (wantYaw - headYaw) * headAlpha
		headPitch += (wantPitch2 - headPitch) * headAlpha
		-- The procedural lean / bank tips the whole body at the root; the neck takes it back out so the head stays
		-- level (owner 2026-10-09: the head always looks straight ahead).
		local counter = if rolling then 0 else tune.HeadCounterLean
		local free = bend(
			r.NeckC0,
			CFrame.Angles(0, headYaw * headScale, 0)
				* CFrame.Angles(headPitch * headScale, 0, 0)
				* CFrame.Angles(
					-leanPitch * leanScale * counter,
					0,
					-leanBank * leanScale * counter
				)
		)
		-- STEADY: whatever the gait and the weapon carry do to the chest, the head stays level and looks where the body
		-- faces, or at the target (owner 2026-12-22). Solved against the pose on screen, so no clip has to agree with
		-- another. Attacks, rolls and the air keep their own head.
		local steadyWant = if rolling
				or airborne
				or #stopTracks > 0
			then 0
			else tune.HeadSteady * headScale
		headSteady += (steadyWant - headSteady) * headAlpha
		local aim = root.CFrame.Rotation
			* CFrame.Angles(0, chestYaw * waistScale + headYaw, 0)
			* CFrame.Angles(headPitch, 0, 0)
		local level = torso.CFrame.Rotation:Inverse()
			* aim
			* neck.C1.Rotation
			* neck.Transform.Rotation:Inverse()
		pose(
			neck,
			r.NeckC0,
			CFrame.new(free.Position) * free.Rotation:Lerp(level, math.clamp(headSteady, 0, 1))
		)
	end

	if not throttled then
		notePose(r)
	end

	-- === sounds ===
	local running = r.Running
	if running then
		local audible = ground > 0 and ctx.Grounded and speed > tune.IdleSpeed
		if audible then
			running.PlaybackSpeed = AnimationCore.runningSoundRate(speed, GameConfig)
			if not running.IsPlaying then
				running:Play()
			end
		elseif running.IsPlaying then
			running:Stop()
		end
	end
end

--- THE WEAPON STANCE (or nil = unarmed). Crossfades: the old carry fades
--- out while the new one fades in; the rig is not rebuilt. Any attack in
--- flight is retired.
function CharacterAnimator.setStance(newStance: any): ()
	local old = stance
	stance = newStance
	combatReadyUntil = 0
	carryReady = 0
	local r = rig
	-- A stance that overrides baseline slots (either side of the swap) needs
	-- the baseline tracks rebuilt: bind() does that (a visible re-seat, only
	-- for such stances). Every other swap is the smooth crossfade below.
	if r and ((old and old.SlotOverrides) or (newStance and newStance.SlotOverrides)) then
		CharacterAnimator.bind(r.Character, r.Humanoid, r.Root)
		return
	end
	stopStanceLayers(GameConfig.CharacterAnimation.StanceFadeSeconds)
	stopCombat(GameConfig.CharacterAnimation.CombatFadeOutSeconds)
	if r then
		buildStanceLayers(r)
	end
end

local function actionTrack(
	r: Rig,
	key: string,
	clip: any,
	priority: Enum.AnimationPriority
): AnimationTrack?
	-- Keyed by the RESOLVED clip and priority, never by an attack id alone: two
	-- weapons may both have a "LIGHT_1" with different clips.
	local id = AnimationCore.clipId(clip, generatedIds())
	if not id then
		return nil
	end
	local identity = `{key}|{id}|{priority.Name}`
	local cached = actionTracks[identity]
	if cached then
		return cached
	end
	local track = loadTrack(r.Animator, id, priority, false)
	if track then
		actionTracks[identity] = track
	end
	return track
end

--- An attack or cast: `request` = { ActionId, Presentation = { PreviewKey?,
--- AnimationId? }, DurationSeconds }. It fades in over the carry, is fitted to
--- the attack own Timeline, and fades out INTO the carry. Returns whether a
--- clip played (no clip = the carry simply stays; timing is unaffected).
function CharacterAnimator.playCombatAction(request: any): boolean
	local r = rig
	if not r then
		return false
	end
	local tune = GameConfig.CharacterAnimation
	local now = os.clock()
	combatReadyUntil = now + request.DurationSeconds + tune.CombatReadySeconds
	-- Begun at a run, an attack that has running footwork plays that clip instead.
	local runClip = if request.Lunge
		then request.Presentation and request.Presentation.OnTheRun
		else nil
	local track = actionTrack(
		r,
		"ATK_" .. request.ActionId,
		runClip or request.Presentation,
		Enum.AnimationPriority.Action3
	)
	if not track then
		return false
	end
	local fadeIn, fadeOut, previousOut = AnimationCore.combatFades(
		request.Presentation,
		request.Chained == true,
		GameConfig,
		request.OnTheRun == true
	)
	if combatTrack and combatTrack ~= track then
		-- A late chain can have less clip left than the normal handoff.
		-- Match both weights until the outgoing track actually runs out.
		if request.Chained and combatTrack.Length > 0 and combatTrack.Speed > 0 then
			local remaining = (combatTrack.Length - combatTrack.TimePosition) / combatTrack.Speed
			fadeIn = math.clamp(remaining, 0, fadeIn)
			previousOut = fadeIn
		end
		combatTrack:Stop(previousOut)
	end
	if track.IsPlaying then
		track:Stop(0)
	end
	track:Play(fadeIn, 1, 1)
	combatInSeconds, combatOutSeconds = fadeIn, fadeOut
	-- The clip plays at its own pace when the attack names one (Presentation.ClipSeconds), else it is fitted to the
	-- Timeline. A Timeline shorter than the clip hands control back early; the clip then blends out into the carry.
	local clipSeconds = request.Presentation and request.Presentation.ClipSeconds
		or request.DurationSeconds
	combatStartedAt, combatClipSeconds = now, clipSeconds
	combatContact = request.Presentation and request.Presentation.GroundContact
	landingAt = request.LandingAt
	combatTimed = clipSeconds > 0 and track.Length > 0
	if combatTimed then
		track:AdjustSpeed(track.Length / clipSeconds)
	end
	combatTrack = track
	combatFadeAt = now
		+ AnimationCore.combatFadeAt(
			request.DurationSeconds,
			clipSeconds,
			fadeOut,
			request.Combo,
			tune
		)
	return true
end

--- An airborne wind-up can last longer than the animation. Resume at the
--- strike frame when CombatCore opens the hit window and keep the full recovery.
function CharacterAnimator.releaseLanding()
	local track, hold = combatTrack, landingAt
	if not track or not hold then
		return
	end
	landingAt = nil
	local waited = os.clock() - combatStartedAt - hold
	combatStartedAt += waited
	combatFadeAt += waited
	combatReadyUntil += waited
	if track.Length > 0 and combatClipSeconds > 0 then
		track.TimePosition = track.Length * hold / combatClipSeconds
		track:AdjustSpeed(track.Length / combatClipSeconds)
		combatTimed = true
	end
end

--- Retires the attack clip now (cancelled by a roll, a swap, death), fading
--- into the carry over `fadeSeconds` (default CombatFadeOutSeconds).
function CharacterAnimator.stopCombatAction(fadeSeconds: number?): ()
	stopCombat(fadeSeconds or GameConfig.CharacterAnimation.CombatFadeOutSeconds)
end

--- The stance one-shot Equip / Unequip clip, if it has one. Returns whether
--- a clip played.
function CharacterAnimator.playEquipmentAction(slot: string): boolean
	local r = rig
	local current = stance
	if not r or not current or not current.Slots or not current.Slots[slot] then
		return false
	end
	-- A relaxed stance draws into the hand where it hangs, so there is no pose to reach; it puts away from there too,
	-- unless the arm is still up from a fight (then the clip lowers it).
	if current.RelaxedIdle and (slot == "Equip" or carryReady < 0.5) then
		return false
	end
	local track = actionTrack(
		r,
		`EQ_{current.Id}_{slot}`,
		current.Slots[slot],
		Enum.AnimationPriority.Action3
	)
	if not track then
		return false
	end
	if track.IsPlaying then
		track:Stop(0)
	end
	track:Play(GameConfig.CharacterAnimation.EquipmentFadeSeconds, 1, 1)
	return true
end

--- DEV: override one slot live ("" clears the override) and rebuild the
--- character's tracks. Returns (ok, message) for the dev command.
function CharacterAnimator.overrideSlot(name: string, id: string): (boolean, string)
	-- Typed by hand, a slot name's case should not matter.
	local found: string? = nil
	for _, slot in AnimationCore.SLOTS do
		if string.lower(slot) == string.lower(name) then
			found = slot
		end
	end
	if not found then
		return false, `unknown slot '{name}' (see /animslot with no arguments)`
	end
	name = found
	if id ~= "" then
		if string.match(id, "^%d+$") then
			id = "rbxassetid://" .. id
		end
		if not string.match(id, "^rbxassetid://%d+$") then
			return false, `'{id}' is not an animation id (a number, or rbxassetid://number)`
		end
		overrides[name] = id
	else
		overrides[name] = nil
	end
	local r = rig
	if r then
		CharacterAnimator.bind(r.Character, r.Humanoid, r.Root)
	end
	return true,
		if id == ""
			then `{name}: back to the shipped slot`
			else `{name} = {id} (live only; paste it into Content/Animations/Player.luau to keep it)`
end

--- DEV: every slot and where it currently comes from, for /animslot.
function CharacterAnimator.describeSlots(): { string }
	local lines = {}
	for _, name in AnimationCore.SLOTS do
		local source = if overrides[name]
			then `override {overrides[name]}`
			elseif AnimationCore.slot(PlayerAnimations, name) then `clip {PlayerAnimations[name]}`
			elseif generatedIds()[name] then "generated (Studio preview)"
			else "fallback"
		table.insert(lines, `{name}: {source}`)
	end
	return lines
end

return CharacterAnimator
