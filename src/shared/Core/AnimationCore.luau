--!strict
-- HOW THE BODY READS: the maths behind the character's animation, with no
-- Roblox in it. CharacterAnimator measures the character and applies what
-- this decides; every number comes from GameConfig.CharacterAnimation.
--
-- Presentation only. Nothing here changes where a character goes or how
-- fast -- that is LocomotionCore's. This file decides which clips play, how
-- strongly, how fast, and how the procedural layer bends the body: legs
-- toward a strafe, a lean into speed and turns, the head toward what the
-- player is looking at, a dip on landing, a tumble for a roll without a clip.
--
-- ANGLES. A move angle is measured from the character's facing: 0 is
-- straight ahead, +pi/2 is to the right, +-pi is straight back. Rotations
-- returned for the body are the Roblox convention: a positive yaw turns
-- left, a positive pitch tips the front up, a positive bank tips the top to
-- the left.

local AnimationCore = {}

local TAU = 2 * math.pi

local function clamp(x: number, lo: number, hi: number): number
	return math.max(lo, math.min(hi, x))
end

--- Wraps an angle into (-pi, pi].
function AnimationCore.wrap(angle: number): number
	local a = (angle + math.pi) % TAU
	if a <= 0 then
		a += TAU
	end
	return a - math.pi
end

--- Frame-rate independent smoothing: the fraction of the gap to close this
--- frame so that most of it is closed in `seconds`, whatever the frame time.
function AnimationCore.smoothAlpha(dt: number, seconds: number): number
	if seconds <= 0 then
		return 1
	end
	return 1 - math.exp(-dt / seconds)
end

--- Fade selection for an attack clip. `presentation` may carry the optional
--- per-attack FadeInSeconds / FadeOutSeconds / ChainFadeInSeconds (they win over
--- the global tunables). Returns (fadeIn, fadeOut, previousFadeOut): the new
--- clip's fade-in, its own eventual fade-out, and how long the PREVIOUS attack
--- clip takes to leave. A chained start crossfades: the previous clip leaves
--- over the same time the new one arrives; an entry start keeps the plain fade.
function AnimationCore.combatFades(
	presentation: any,
	chained: boolean,
	config: any,
	onTheRun: boolean?
): (number, number, number)
	local tune = config.CharacterAnimation
	local p = if type(presentation) == "table" then presentation else {}
	local fadeOut = p.FadeOutSeconds or tune.CombatFadeOutSeconds
	if chained then
		local fadeIn = p.ChainFadeInSeconds or tune.CombatChainFadeInSeconds
		return fadeIn, fadeOut, fadeIn
	end
	local entryIn = p.FadeInSeconds or tune.CombatFadeInSeconds
	if onTheRun then
		entryIn = math.max(entryIn, tune.CombatCarryInFadeSeconds)
	end
	return entryIn, fadeOut, tune.CombatFadeOutSeconds
end

--- Use a combo clip's extra recovery frames for the return to the carry.
--- This leaves the swing at full weight through the handoff, including
--- late inputs when the source animation outlasts the gameplay timeline.
function AnimationCore.combatFadeAt(
	duration: number,
	clip: number,
	fadeOut: number,
	combo: any?,
	tune: any
): number
	local normal = math.max(0, duration - tune.CombatFadeOutSeconds)
	if not combo then
		return normal
	end
	return math.min(duration, math.max(normal, combo.TransitionAt, clip - fadeOut))
end

--- Blend the wrist onto the floor only around the authored impact. The
--- active window and the return to the next attack remain on the combat clock.
function AnimationCore.contactWeight(contact: any, elapsed: number): number
	if not contact or elapsed <= contact.From or elapsed >= contact.Until then
		return 0
	end
	local u = if elapsed < contact.At
		then (elapsed - contact.From) / (contact.At - contact.From)
		elseif elapsed > contact.Through then (contact.Until - elapsed)
			/ (contact.Until - contact.Through)
		else 1
	return u * u * (3 - 2 * u)
end

--- Moves the combat-suppression factor (0..1) toward 1 while an attack track
--- plays and toward 0 otherwise, linearly over `inSeconds` / `outSeconds`.
function AnimationCore.suppressStep(
	factor: number,
	active: boolean,
	dt: number,
	inSeconds: number,
	outSeconds: number
): number
	if active then
		if inSeconds <= 0 then
			return 1
		end
		return math.min(1, factor + dt / inSeconds)
	end
	if outSeconds <= 0 then
		return 0
	end
	return math.max(0, factor - dt / outSeconds)
end

--- Multiplier for one procedural component at suppression `factor`: 1 with no
--- attack, `residual` (0 = removed, 1 = untouched) at full suppression.
function AnimationCore.suppressScale(factor: number, residual: number): number
	return 1 - math.clamp(factor, 0, 1) * (1 - residual)
end

--- Whether an attack may START now. An attack already running is never asked.
function AnimationCore.canStartAttack(grounded: boolean, allowAirborne: boolean): boolean
	return grounded or allowAirborne
end

--- A velocity split along the character's facing: (forward, right), in the
--- velocity's units. Facing is a flat direction (x, z), not necessarily unit.
function AnimationCore.localVelocity(
	facingX: number,
	facingZ: number,
	vx: number,
	vz: number
): (number, number)
	local length = math.sqrt(facingX * facingX + facingZ * facingZ)
	if length < 1e-6 then
		return 0, 0
	end
	local fx, fz = facingX / length, facingZ / length
	-- Right of a flat facing (fx, fz) is (-fz, fx).
	local forward = vx * fx + vz * fz
	local right = vx * -fz + vz * fx
	return forward, right
end

--- The move angle (see the header) of a local velocity.
function AnimationCore.moveAngle(forward: number, right: number): number
	if math.abs(forward) < 1e-6 and math.abs(right) < 1e-6 then
		return 0
	end
	return math.atan2(right, forward)
end

--- Four-way blend weights for directional clips, summing to 1:
--- { Forward, Backward, Left, Right }. A diagonal splits between its two
--- neighbours; a pure direction is all one clip.
function AnimationCore.directionalWeights(angle: number): { [string]: number }
	local c, s = math.cos(angle), math.sin(angle)
	local w = {
		Forward = math.max(0, c),
		Backward = math.max(0, -c),
		Right = math.max(0, s),
		Left = math.max(0, -s),
	}
	local total = w.Forward + w.Backward + w.Right + w.Left
	if total <= 1e-6 then
		return { Forward = 1, Backward = 0, Left = 0, Right = 0 }
	end
	for k, v in w do
		w[k] = v / total
	end
	return w
end

--- THE PROCEDURAL STRAFE, for when there are no directional clips. The
--- forward clip plays, the legs turn toward the movement, and moving mostly
--- backward plays the clip in reverse with the legs turned from behind.
--- Returns (reverse, legYaw) where legYaw is the Roblox yaw to apply to the
--- lower body (positive = left), clamped to MaxLegYawDegrees.
function AnimationCore.procedural(angle: number, config: any): (boolean, number)
	local tuning = config.CharacterAnimation
	local maxYaw = math.rad(tuning.MaxLegYawDegrees)
	local reverse = math.cos(angle) < tuning.BackwardBelowCos
	local legAngle = if reverse then AnimationCore.wrap(angle - math.pi) else angle
	-- A move to the right (positive angle) turns the legs right: negative yaw.
	return reverse, clamp(-legAngle, -maxYaw, maxYaw)
end

--- GAIT: how much of the run clip (vs the walk clip) at this speed, 0..1.
function AnimationCore.runBlend(speed: number, config: any): number
	local tuning = config.CharacterAnimation
	local span = tuning.RunFull - tuning.RunFrom
	if span <= 0 then
		return if speed >= tuning.RunFrom then 1 else 0
	end
	return clamp((speed - tuning.RunFrom) / span, 0, 1)
end

--- The playback rate that makes a clip authored at `clipSpeed` match
--- `speed`, clamped so it never reads as sped-up footage.
function AnimationCore.playbackRate(speed: number, clipSpeed: number, config: any): number
	local tuning = config.CharacterAnimation
	if clipSpeed <= 0 then
		return 1
	end
	return clamp(speed / clipSpeed, tuning.MinPlaybackRate, tuning.MaxPlaybackRate)
end

--- LEAN: (pitch, bank) in radians for the whole body. Leans forward into
--- acceleration (and a little more while sprinting), back when braking, and
--- banks into a turn in proportion to how fast it is going.
---
--- `forwardAcceleration` is along the facing, studs/s^2. `yawRate` is the
--- facing's turn rate, rad/s, positive = turning left. `speedFraction` is
--- speed over the profile's run speed, 0..1+.
function AnimationCore.lean(
	forwardAcceleration: number,
	yawRate: number,
	speedFraction: number,
	sprinting: boolean,
	config: any
): (number, number)
	local tuning = config.CharacterAnimation
	local maxLean = tuning.MaxLeanDegrees
	local leanDegrees = clamp(forwardAcceleration * tuning.LeanPerAcceleration, -maxLean, maxLean)
	if sprinting then
		leanDegrees += tuning.SprintLeanDegrees
	end
	-- Leaning forward tips the front DOWN: a negative pitch.
	local pitch = -math.rad(clamp(leanDegrees, -maxLean, maxLean + tuning.SprintLeanDegrees))
	local bankDegrees = clamp(
		yawRate * tuning.BankPerTurnRate * clamp(speedFraction, 0, 1),
		-tuning.MaxBankDegrees,
		tuning.MaxBankDegrees
	)
	return pitch, math.rad(bankDegrees)
end

--- HEAD LOOK: (yaw, pitch) in radians for the neck, from a direction given
--- in the torso's own space (x right, y up, -z forward). Clamped, and zero
--- for anything behind the head, so the head never snaps round.
function AnimationCore.headLook(x: number, y: number, z: number, config: any): (number, number)
	local tuning = config.CharacterAnimation
	-- Looking behind: the head holds over the nearer shoulder (clamped below) and only centres when the look is
	-- almost straight back, where left and right are ambiguous.
	if z >= tuning.HeadLookBehindCentre then
		return 0, 0
	end
	local yaw = math.atan2(-x, -z)
	local horizontal = math.sqrt(x * x + z * z)
	local pitch = math.atan2(y, horizontal)
	local maxYaw = math.rad(tuning.MaxHeadYawDegrees)
	local maxPitch = math.rad(tuning.MaxHeadPitchDegrees)
	return clamp(yaw, -maxYaw, maxYaw), clamp(pitch, -maxPitch, maxPitch)
end

--- LOOKING WHERE THE CAMERA LOOKS while the legs run their own way.
---
--- `relative` is the camera's yaw measured from the body's facing (radians,
--- positive = left). Returns the yaw wanted of the chest and of the head on
--- top of it. The head covers whatever the chest (`chestNow`, as it stands
--- this frame) has not reached yet, so it leads and the chest follows.
---
--- Past ReleaseFromDegrees both fade toward straight and are fully straight
--- by ReleaseToDegrees, so looking right behind never wrings the neck and
--- crossing 180 degrees changes nothing.
function AnimationCore.lookTwist(
	relative: number,
	chestNow: number,
	tuning: any
): (number, number, number)
	local angle = AnimationCore.wrap(relative)
	local from, to = math.rad(tuning.ReleaseFromDegrees), math.rad(tuning.ReleaseToDegrees)
	local fade = clamp((math.abs(angle) - from) / math.max(to - from, 1e-3), 0, 1)
	local weight = 1 - fade * fade * (3 - 2 * fade)
	local maxChest = math.rad(tuning.MaxChestYawDegrees)
	local maxHead = math.rad(tuning.MaxHeadYawDegrees)
	local chest = clamp(angle * tuning.ChestShare, -maxChest, maxChest) * weight
	local head = clamp(angle * weight - chestNow, -maxHead, maxHead)
	return chest, head * weight, weight
end

--- LEANING INTO A TURN: how far ahead of the camera the head and chest look
--- while it is turning, in radians, from its turn rate (rad/s, positive =
--- left). Running forward, the body catches the camera up within a frame or
--- two, so without this the look would never show on the move.
function AnimationCore.turnLead(yawRate: number, tuning: any): number
	local most = math.rad(tuning.MaxTurnLeadDegrees)
	return clamp(yawRate * tuning.TurnLeadSeconds, -most, most)
end

--- CARRY SYNC: a weapon carry clip rides on a gait clip of a different length. Returns the carry's playback rate
--- (so both cover their cycle in the same time) and, when the carry has drifted more than `tolerance` seconds
--- from the gait's phase (+ `offset`, a fraction of the cycle), the TimePosition to snap it to (else nil).
function AnimationCore.carrySync(
	gaitTime: number,
	gaitLength: number,
	gaitSpeed: number,
	carryTime: number,
	carryLength: number,
	offset: number,
	tolerance: number
): (number?, number?)
	if gaitLength <= 0 or carryLength <= 0 then
		return nil, nil
	end
	local rate = gaitSpeed * carryLength / gaitLength
	local phase = (gaitTime / gaitLength + offset) % 1
	local want = phase * carryLength
	local drift = math.abs(carryTime - want)
	drift = math.min(drift, carryLength - drift)
	return rate, if drift > tolerance then want else nil
end

--- LANDING: "NONE", "SOFT" or "HARD", from the downward speed at impact.
--- The hard threshold is the movement rule's (Locomotion.HardLandingSpeed),
--- so the body's reaction and the slowdown never disagree.
function AnimationCore.landing(fallSpeed: number, config: any): string
	if fallSpeed >= config.Locomotion.HardLandingSpeed then
		return "HARD"
	elseif fallSpeed >= config.CharacterAnimation.SoftLandingSpeed then
		return "SOFT"
	end
	return "NONE"
end

--- The landing dip (studs down) `elapsed` seconds after a landing of `kind`:
--- down fast, back up smoothly, zero once LandingDipSeconds has passed.
function AnimationCore.landingDip(kind: string, elapsed: number, config: any): number
	local tuning = config.CharacterAnimation
	local depth = if kind == "HARD"
		then tuning.HardLandingDipStuds
		elseif kind == "SOFT" then tuning.SoftLandingDipStuds
		else 0
	local duration = tuning.LandingDipSeconds
	if depth <= 0 or elapsed < 0 or elapsed >= duration then
		return 0
	end
	local t = elapsed / duration
	-- Peak at 20% of the way through: an impact, then a recovery.
	local shape = if t < 0.2 then t / 0.2 else 1 - (t - 0.2) / 0.8
	return depth * math.sin(shape * math.pi / 2)
end

--- Camera offset in degrees. Match the ground roll's push-off and settle
--- with zero slope at both ends so pressing Q never jumps the lens.
function AnimationCore.dodgeFovKick(kind: string, progress: number, tune: any): number
	local p = math.clamp(progress, 0, 1)
	if kind == "AIRDASH" then
		return tune.AirDashFovKickDegrees * (1 - p)
	elseif kind == "BACKSTEP" then
		return tune.BackstepFovKickDegrees * math.sin(math.pi * p) ^ 2
	end
	local peak = tune.RollRiseUntil
	local u = if p < peak then p / peak else (1 - p) / (1 - peak)
	return tune.RollFovKickDegrees * u * u * (3 - 2 * u)
end

--- ROLL DIRECTION, relative to facing: "FORWARD", "BACKWARD", "LEFT" or
--- "RIGHT", whichever the roll's direction is closest to.
function AnimationCore.rollDirection(forward: number, right: number): string
	if math.abs(forward) >= math.abs(right) then
		return if forward >= 0 then "FORWARD" else "BACKWARD"
	end
	return if right >= 0 then "RIGHT" else "LEFT"
end

--- Yaw from the playing dodge clip to current travel. At launch use the
--- nearest direction. Once steering, retain the launch clip and its phase.
function AnimationCore.rollYaw(forward: number, right: number, playing: string?): number
	local angle = AnimationCore.moveAngle(forward, right)
	local snapped = ({
		FORWARD = 0,
		RIGHT = math.pi / 2,
		BACKWARD = math.pi,
		LEFT = -math.pi / 2,
	})[playing or AnimationCore.rollDirection(forward, right)]
	-- A roll to the right of its clip's direction turns the body right.
	return -AnimationCore.wrap(angle - snapped)
end

--- Follow a changing direction at an animation rate. A fast reversal leaves
--- the travel vector untouched and never sends the pose the long way around.
function AnimationCore.followRollYaw(current: number, target: number, dt: number, tune: any): number
	local delta = AnimationCore.wrap(target - current)
	local step = math.rad(tune.RollPoseTurnDegreesPerSecond) * dt
	local alpha = AnimationCore.smoothAlpha(dt, tune.RollPoseSmoothSeconds)
	return AnimationCore.wrap(current + clamp(delta * alpha, -step, step))
end

--- The camera already turns the body. Bank the tumble toward sideways
--- steering, keeping the initial diagonal and a continuous axis at 180°.
function AnimationCore.rollBank(launch: number, desired: number, tune: any): number
	return launch + math.rad(tune.RollPoseBankDegrees) * math.sin(desired - launch)
end

--- Follow an already bounded joint angle. Small movements keep their detail
--- while rapid cuts cannot jump from one side of the body to the other.
function AnimationCore.followCombatYaw(
	previous: number?,
	target: number,
	dt: number,
	tune: any
): number
	if previous == nil then
		return target
	end
	local step = math.rad(tune.CombatYawDegreesPerSecond) * dt
	local alpha = AnimationCore.smoothAlpha(dt, tune.CombatYawFollowSeconds)
	return previous + clamp((target - previous) * alpha, -step, step)
end

--- Round off the start of a joint limit to avoid a sudden stop at its end.
function AnimationCore.limitYaw(yaw: number, degrees: number, easeDegrees: number): number
	local limit = math.rad(degrees)
	local width = math.rad(math.min(degrees, easeDegrees))
	local a = math.abs(yaw)
	if a <= limit - width then
		return yaw
	elseif a >= limit + width then
		return math.sign(yaw) * limit
	end
	local remaining = limit + width - a
	return math.sign(yaw) * (limit - remaining * remaining / (4 * width))
end

--- THE PROCEDURAL ROLL, for a direction with no clip: (pitch, bank, dip)
--- for the body at `progress` 0..1 through the roll. Forward tumbles the
--- front down through a full turn, backward the other way, and the sides
--- roll over the shoulder toward the side pressed.
function AnimationCore.tumble(
	direction: string,
	progress: number,
	config: any
): (number, number, number)
	local p = clamp(progress, 0, 1)
	-- Ease in and out, so the body gathers, turns, and lands upright.
	local eased = p * p * (3 - 2 * p)
	local turn = eased * TAU
	local dip = math.sin(p * math.pi) * config.Locomotion.RollTumbleDropStuds
	if direction == "FORWARD" then
		return -turn, 0, dip
	elseif direction == "BACKWARD" then
		return turn, 0, dip
	elseif direction == "LEFT" then
		return 0, turn, dip
	end
	return 0, -turn, dip
end

--- TURN IN PLACE: how strongly to step the feet (0..1) when standing still
--- and turning at `yawRate` rad/s.
function AnimationCore.turnInPlace(speed: number, yawRate: number, config: any): number
	local tuning = config.CharacterAnimation
	if speed >= tuning.IdleSpeed or math.abs(yawRate) < tuning.TurnInPlaceRate then
		return 0
	end
	return tuning.TurnInPlaceWeight
end

--- Cycles per second for a crossfade. Weight, distance and duration are sums over
--- the visible loops. At full weight one loop covers speed / measured stride.
function AnimationCore.strideFrequency(
	speed: number,
	weight: number,
	distance: number,
	seconds: number,
	config: any
): number?
	if distance <= 0 or seconds <= 0 or weight <= 0 then
		return nil
	end
	return AnimationCore.playbackRate(speed, distance / seconds, config) * weight / seconds
end

--- A real stop needs continuous neutral input after voluntary movement. The timer affects
--- only the settling clip. A change of direction never starts a braking pose.
--- nil = disarmed, 0 = moving, positive = time since release.
function AnimationCore.transition(neutral: number?, m: any, config: any): (number?, boolean)
	local tuning = config.CharacterAnimation
	if not m.FreeGround or m.Busy then
		return nil, false
	end
	if m.Held then
		if m.Speed >= tuning.StopMinSpeed then
			return 0, false
		end
		return nil, false
	end
	if neutral == nil then
		return nil, false
	end
	local elapsed = neutral + m.Dt
	if elapsed < tuning.StopNeutralSeconds then
		return elapsed, false
	end
	return nil, true
end

--- Which foot is PLANTED at `phase` (0..1) of a gait loop whose left foot strikes the ground at `leftContact`:
--- the left foot is down for the half cycle after its strike. A stop clip that begins on that foot is chosen.
function AnimationCore.plantedFoot(phase: number, leftContact: number): string
	local since = (phase - leftContact) % 1
	return if since < 0.5 then "Left" else "Right"
end

--- Keep the direction from just before release. The two clips share a
--- support foot and end pose, so diagonal stops can blend like the gait.
function AnimationCore.stopSlots(
	forward: number,
	right: number,
	phase: number
): (string, string, number)
	local foot = AnimationCore.plantedFoot(phase, 0)
	local along = if forward < 0 then "WalkBackwardStop" else "WalkStop"
	local across = if right < 0 then "WalkLeftStop" else "WalkRightStop"
	local total = math.abs(forward) + math.abs(right)
	return along .. foot, across .. foot, if total > 0 then math.abs(right) / total else 0
end

--- The running sound's playback rate at this speed: normal at
--- RunningSoundSpeed, faster with speed, capped.
function AnimationCore.runningSoundRate(speed: number, config: any): number
	local tuning = config.CharacterAnimation
	if tuning.RunningSoundSpeed <= 0 then
		return 1
	end
	return clamp(speed / tuning.RunningSoundSpeed, 0, tuning.MaxRunningSoundRate)
end

--- The slot names a directional gait needs, all or nothing.
AnimationCore.DIRECTIONS = { "Forward", "Backward", "Left", "Right" }

--- Is every directional slot of `gait` ("Walk" / "Run") filled?
function AnimationCore.hasDirectionalSet(set: { [string]: string }, gait: string): boolean
	for _, direction in AnimationCore.DIRECTIONS do
		local id = set[gait .. direction]
		if type(id) ~= "string" or id == "" then
			return false
		end
	end
	return true
end

--- The clip id for a slot, or nil when it is empty (fall back).
function AnimationCore.slot(set: { [string]: string }, name: string): string?
	local id = set[name]
	if type(id) == "string" and id ~= "" then
		return id
	end
	return nil
end

--- Boot-time check of the animation set (Schema.validateAll). Every known
--- slot must be present as a string, "" or an rbxassetid, and no unknown
--- slot may appear, so a typo cannot silently leave a clip unplayed.
AnimationCore.SLOTS = {
	"Idle",
	"WalkForward",
	"WalkBackward",
	"WalkLeft",
	"WalkRight",
	"RunForward",
	"RunBackward",
	"RunLeft",
	"RunRight",
	"Sprint",
	"SprintBackward",
	"SprintLeft",
	"SprintRight",
	"JumpStart",
	"Rise",
	"Fall",
	"LandSoft",
	"LandHard",
	"RollForward",
	"RollBackward",
	"RollLeft",
	"RollRight",
	"Backstep",
	"AirDashForward",
	"AirDashBackward",
	"AirDashLeft",
	"AirDashRight",
	"TurnLeft",
	"TurnRight",
	-- The last word names the support foot, including on lateral stops.
	"WalkStart",
	"WalkStopLeft",
	"WalkStopRight",
	"WalkBackwardStopLeft",
	"WalkBackwardStopRight",
	"WalkLeftStopLeft",
	"WalkLeftStopRight",
	"WalkRightStopLeft",
	"WalkRightStopRight",
	"RunStopLeft",
	"RunStopRight",
	"WalkPivot",
	"RunPivot",
}

function AnimationCore.validateSet(set: any): (boolean, { string })
	local errors = {}
	if type(set) ~= "table" then
		return false, { "animations: the player's animation set is not a table" }
	end
	local known = {}
	for _, name in AnimationCore.SLOTS do
		known[name] = true
		local id = set[name]
		if type(id) ~= "string" then
			table.insert(errors, `animations: slot '{name}' is missing (use "" for none)`)
		elseif id ~= "" and not string.match(id, "^rbxassetid://%d+$") then
			table.insert(errors, `animations: slot '{name}' is not an rbxassetid:// id: '{id}'`)
		end
	end
	for name in set do
		if not known[name] then
			table.insert(errors, `animations: unknown slot '{tostring(name)}'`)
		end
	end
	return #errors == 0, errors
end

-- === WEAPON STANCES (docs/COMBAT_FOUNDATION.md section 7) ====================
-- A stance is an upper-body overlay on the SHARED locomotion: its clips play
-- at Action priority over the baseline gait, weighted by the same gait weights,
-- so the legs keep running underneath. Every slot is optional; a missing one
-- falls back along the chain below and, at the end of it, to NO overlay (the
-- baseline shows through). Unarmed is simply no stance.

--- The stance slots CharacterAnimator reads. Declared slots outside this list
--- are a content error, so nothing is declared that nothing plays.
AnimationCore.STANCE_SLOTS = {
	"Idle",
	"Walk",
	"Run",
	"Sprint",
	"Strafe",
	"CombatReady",
	"LockOn",
	"Rise",
	"Fall",
	"Equip",
	"Unequip",
}

local STANCE_FALLBACK: { [string]: { string } } = {
	Idle = { "Idle" },
	Walk = { "Walk", "Idle" },
	Run = { "Run", "Walk", "Idle" },
	Sprint = { "Sprint", "Run", "Walk", "Idle" },
	-- Moving sideways or backward: those legs turn the hips differently, so the forward carry twists the body.
	Strafe = { "Strafe", "Run", "Walk", "Idle" },
	CombatReady = { "CombatReady", "Idle" },
	LockOn = { "LockOn", "CombatReady", "Idle" },
	Rise = { "Rise", "Idle" },
	Fall = { "Fall", "Idle" },
	Equip = { "Equip" },
	Unequip = { "Unequip" },
}

--- A clip { AnimationId?, PreviewKey? } to a playable id: a published id wins;
--- otherwise the Studio preview registered for its key (`previewIds`).
function AnimationCore.clipId(clip: any, previewIds: { [string]: string }?): string?
	if type(clip) ~= "table" then
		return nil
	end
	local id = clip.AnimationId
	if type(id) == "string" and id ~= "" then
		return id
	end
	local key = clip.PreviewKey
	if type(key) == "string" and previewIds and previewIds[key] then
		return previewIds[key]
	end
	return nil
end

--- Which stance slot actually provides `name` (following the fallback
--- chain), or nil for "no overlay". Pure, so every class's fallbacks are tested.
function AnimationCore.stanceSlot(
	stance: any,
	name: string,
	previewIds: { [string]: string }?
): string?
	if not stance or not stance.Slots then
		return nil
	end
	local chain = STANCE_FALLBACK[name]
	if not chain then
		return nil
	end
	for _, slotName in chain do
		if AnimationCore.clipId(stance.Slots[slotName], previewIds) then
			return slotName
		end
	end
	return nil
end

--- A BASELINE slot after the stance's whole-slot overrides: the stance's
--- clip when it overrides `name`, else the shipped baseline id.
function AnimationCore.resolveBaseSlot(
	baseline: { [string]: string },
	stance: any,
	name: string,
	previewIds: { [string]: string }?
): string?
	if stance and stance.SlotOverrides then
		local id = AnimationCore.clipId(stance.SlotOverrides[name], previewIds)
		if id then
			return id
		end
	end
	return AnimationCore.slot(baseline, name)
end

--- THE RESOLUTION. Given the gait weights the animator already computed
--- (`gait` = { Idle, Walk, Run, Sprint, Rise, Fall }, 0..1) and whether the
--- body is locked on / combat-ready, returns how strongly each stance slot
--- should play: { [slotName] = weight }. Empty for unarmed or when nothing
--- resolves. At rest a lock-on shows LockOn, combat-ready shows CombatReady
--- (each falling back to Idle); moving gaits keep the same gait weights as the
--- baseline, so the stance never changes how fast or where the body goes.
function AnimationCore.stanceWeights(
	stance: any,
	gait: { [string]: number },
	flags: any,
	previewIds: { [string]: string }?
): { [string]: number }
	local out: { [string]: number } = {}
	if not stance then
		return out
	end
	for key, weight in gait do
		if weight > 0 then
			local name = key
			if key == "Idle" then
				name = if flags.LookAt
					then "LockOn"
					elseif flags.CombatReady then "CombatReady"
					else "Idle"
			end
			local slotName = AnimationCore.stanceSlot(stance, name, previewIds)
			if slotName then
				out[slotName] = (out[slotName] or 0) + weight
			end
		end
	end
	return out
end

--- How far the ready carry is up at rest, 0 (the arm hangs, the weapon in the
--- hand) to 1. Only a RelaxedIdle stance ever lowers it: up fast for a fight
--- (an attack just made, a lock-on), down slowly afterwards.
function AnimationCore.carryReadiness(
	current: number,
	stance: any,
	flags: any,
	dt: number,
	config: any
): number
	if not stance or stance.RelaxedIdle ~= true then
		return 1
	end
	local tuning = config.CharacterAnimation
	local target = if flags.LookAt or flags.CombatReady then 1 else 0
	local seconds = if target > current then tuning.CarryReadySeconds else tuning.CarryRelaxSeconds
	local step = dt / math.max(seconds, 1e-3)
	return current + clamp(target - current, -step, step)
end

--- Boot-time check of one stance (Schema.validateWeapons).
function AnimationCore.validateStance(stance: any, label: string): { string }
	local errors: { string } = {}
	local function bad(message: string)
		table.insert(errors, `{label}: {message}`)
	end
	if type(stance) ~= "table" or type(stance.Id) ~= "string" then
		bad("a stance needs a string Id")
		return errors
	end
	local function checkClip(where: string, clip: any)
		if type(clip) ~= "table" then
			bad(`{where} must be a clip table`)
			return
		end
		local hasId = type(clip.AnimationId) == "string" and clip.AnimationId ~= ""
		local hasKey = type(clip.PreviewKey) == "string" and clip.PreviewKey ~= ""
		if not hasId and not hasKey then
			bad(`{where} needs an AnimationId or a PreviewKey`)
		end
		if hasId and not string.match(clip.AnimationId, "^rbxassetid://%d+$") then
			bad(`{where} AnimationId is not an rbxassetid:// id`)
		end
		if hasKey and not string.match(clip.PreviewKey, "^STANCE_[A-Z0-9_]+$") then
			bad(`{where} PreviewKey must look like STANCE_<NAME>`)
		end
	end
	if stance.RelaxedIdle ~= nil and type(stance.RelaxedIdle) ~= "boolean" then
		bad("RelaxedIdle must be true or false")
	end
	local turn = stance.StrafeWristDegrees
	if turn ~= nil and (type(turn) ~= "number" or not (math.abs(turn) <= 180)) then
		bad("StrafeWristDegrees must be an angle between -180 and 180")
	end
	if stance.Slots ~= nil then
		for name, clip in stance.Slots do
			if not table.find(AnimationCore.STANCE_SLOTS, name) then
				bad(`unknown stance slot '{tostring(name)}'`)
			else
				checkClip(`Slots.{name}`, clip)
			end
		end
	end
	if stance.SlotOverrides ~= nil then
		for name, clip in stance.SlotOverrides do
			if not table.find(AnimationCore.SLOTS, name) then
				bad(`unknown baseline slot '{tostring(name)}' in SlotOverrides`)
			else
				checkClip(`SlotOverrides.{name}`, clip)
			end
		end
	end
	return errors
end

return AnimationCore
