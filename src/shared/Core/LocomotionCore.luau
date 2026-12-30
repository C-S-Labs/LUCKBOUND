--!strict
-- MOVEMENT RULES: one state machine for everything a player does to get
-- around -- walk, sprint, jump, roll, backstep -- plus the hook a weapon move
-- uses to hold movement still. No Roblox in here.
--
-- SCOPE, AND IT IS DELIBERATELY NARROW. A player has movement; an item has
-- combat (docs/PLAYER_ABILITIES.md §0). Damage, reach and hitboxes belong to
-- the ITEM that grants them. What this file owns is the contract a weapon
-- move talks to: the mode it can read, the roll's invulnerable window it can
-- ask about, and `lock` / `unlock` to root or slow the player for a swing
-- (docs/PLAYER_ABILITIES.md §6).
--
-- THE MODES. `mode()` derives exactly one of them from the state:
--   LOCKED  a weapon move holds movement (its lock decides what is allowed)
--   ROLL    a roll or backstep is in flight, recovery included
--   GROUND  on the floor (walking or sprinting -- sprint is a flag, not a mode)
--   AIR     off the floor
-- The mode is never stored, so it can never disagree with the timers.
--
-- PROFILES. The hub and an expedition run the same rules at different
-- weights (GameConfig.Locomotion.Profiles). `tuning()` flattens the shared
-- numbers and one profile into the table every other function takes, and is
-- the single place a Fate Tree upgrade will scale them.
--
-- WHY A PURE CORE FOR SOMETHING THE CLIENT OWNS ANYWAY. Roblox movement is
-- client-authoritative by construction. The server guards outcomes where
-- they happen. What this core buys is that stamina, the jump and roll rules
-- and the lock are testable, which a physics callback is not.

local LocomotionCore = {}

--- THE TUNING FOR ONE PROFILE. Shared numbers, then the profile's, then the
--- speeds resolved to studs/s against Scale.WalkSpeed.
---
--- `upgrades` is RESERVED (docs/RESERVED.md): the Fate Tree's movement and
--- stamina nodes, as { [field] = multiplier }. Applied last, to any number.
function LocomotionCore.tuning(config: any, profileId: string, upgrades: any?): any
	local shared = config.Locomotion
	local profile = shared.Profiles[profileId] or shared.Profiles.HUB
	local t = {}
	for key, value in shared do
		if key ~= "Profiles" then
			t[key] = value
		end
	end
	for key, value in profile do
		t[key] = value
	end
	t.ProfileId = if shared.Profiles[profileId] then profileId else "HUB"
	t.WalkSpeed = config.Scale.WalkSpeed * profile.SpeedScale
	t.SprintSpeed = t.WalkSpeed * profile.SprintMultiplier
	if upgrades then
		for key, multiplier in upgrades do
			if type(t[key]) == "number" and type(multiplier) == "number" then
				t[key] *= multiplier
			end
		end
	end
	return t
end

--- A fresh movement state. `now` seeds the timers so that a state created
--- mid-session does not think it has been airborne since the epoch.
function LocomotionCore.newState(t: any, now: number): any
	return {
		Stamina = t.StaminaMax,
		Sprinting = false,
		-- Stamina does not refill before this time.
		RegenBlockedUntil = 0,
		-- The jump is a budget of one per landing: without the flag, a jump
		-- inside the coyote window could be spent twice before the character
		-- has physically left the floor.
		JumpSpent = false,
		JumpBufferedUntil = 0,
		Grounded = true,
		LastGroundedAt = now,
		-- The current roll. RollKind is "ROLL" or "BACKSTEP" (nil = none);
		-- RollEndsAt is the end of the movement, RollRecoverUntil the end of
		-- the recovery after it.
		RollKind = nil,
		RollStartedAt = 0,
		RollEndsAt = 0,
		RollRecoverUntil = 0,
		RollExitSpeed = t.WalkSpeed,
		-- Air dashes spent since leaving the floor (refilled on landing).
		AirDashesUsed = 0,
		-- A hard landing slows movement until this time (see `land`).
		LandRecoverUntil = 0,
		-- nil, or the active weapon lock (see `lock`).
		Lock = nil,
	}
end

local function activeLock(state: any, now: number): any
	local lock = state.Lock
	if lock and now < lock.Until then
		return lock
	end
	return nil
end

--- The one movement mode this state is in right now. See the header.
function LocomotionCore.mode(state: any, now: number): string
	if activeLock(state, now) then
		return "LOCKED"
	end
	if state.RollKind and now < state.RollRecoverUntil then
		return "ROLL"
	end
	return if state.Grounded then "GROUND" else "AIR"
end

--- Combat reads mode() through the recovery. A directional roll releases
--- travel at the end of the tumble, so the next stride can start immediately.
function LocomotionCore.motionMode(state: any, now: number): string
	local mode = LocomotionCore.mode(state, now)
	if mode == "ROLL" and state.RollKind == "ROLL" and now >= state.RollEndsAt then
		return if state.Grounded then "GROUND" else "AIR"
	end
	return mode
end

--- Target lock changes where the body faces. Only a movement lock, dodge or hard landing
--- owns ground response instead of the player.
function LocomotionCore.freeGround(state: any, now: number): boolean
	return LocomotionCore.motionMode(state, now) == "GROUND"
		and now >= (state.LandRecoverUntil or 0)
end

--- A speed-only restriction still lets the player control the ground direction.
--- This affects controller response only. All action permissions stay locked.
function LocomotionCore.canSteerSlow(state: any, now: number): boolean
	local lock = activeLock(state, now)
	return lock ~= nil
		and state.Grounded
		and now >= (state.LandRecoverUntil or 0)
		and lock.SpeedMultiplier > 0
		and not lock.FaceX
		and not lock.StepSpeed
		and not lock.CarrySpeed
		and not lock.GlideSpeed
end

--- Is the player inside a roll's invulnerable window? RESERVED
--- (docs/RESERVED.md): the combat layer asks this when it resolves a hit.
--- Nothing here acts on it.
function LocomotionCore.isInvulnerable(state: any, now: number, t: any): boolean
	if not state.RollKind or state.RollKind == "AIRDASH" then
		-- The air dash is movement only: no invulnerable window.
		return false
	end
	local into = now - state.RollStartedAt
	if state.RollKind == "BACKSTEP" then
		return into >= t.BackstepInvulnerableFrom and into < t.BackstepInvulnerableTo
	end
	return into >= t.RollInvulnerableFrom and into < t.RollInvulnerableTo
end

--- Spend stamina. Any action may START on any stamina above zero; the cost
--- may take the bar to zero, which buys the longer exhausted breather.
local function spend(updated: any, cost: number, now: number, t: any)
	if cost <= 0 then
		return
	end
	updated.Stamina = math.max(0, updated.Stamina - cost)
	local delay = if updated.Stamina <= 0
		then t.StaminaExhaustedDelaySeconds
		else t.StaminaRegenDelaySeconds
	updated.RegenBlockedUntil = math.max(updated.RegenBlockedUntil, now + delay)
end

local function hasStaminaFor(state: any, cost: number): boolean
	return cost <= 0 or state.Stamina > 0
end

--- Can a sprint START right now? Stricter than "is sprinting": a sprint
--- already running continues to the floor, but a new one needs headroom, so
--- sprint does not become a stutter at low stamina.
function LocomotionCore.canStartSprint(state: any, now: number, t: any): boolean
	local lock = activeLock(state, now)
	if lock and not lock.AllowSprint then
		return false
	end
	if now < state.RegenBlockedUntil and state.Stamina <= 0 then
		return false
	end
	return state.Stamina > t.StaminaSprintFloor
end

--- CAN THE PLAYER ROLL RIGHT NOW? Returns (ok, reason). The reason is for
--- tests and the dev panel, never shown to a player.
function LocomotionCore.canRoll(state: any, now: number, t: any): (boolean, string?)
	local lock = activeLock(state, now)
	local onFloor = LocomotionCore.onFloor(state, now, t)
	if lock then
		-- A lock may allow a ground roll but not an air dash (or the reverse):
		-- AllowAirDash, when present, governs the air press; nil follows AllowRoll.
		local allowed = lock.AllowRoll
		if not onFloor and lock.AllowAirDash ~= nil then
			allowed = lock.AllowAirDash
		end
		if not allowed then
			return false, "locked"
		end
	end
	if state.RollKind and now < state.RollRecoverUntil then
		return false, "rolling"
	end
	if not onFloor then
		-- In the air the roll button is the AIR DASH, once per airtime.
		if (state.AirDashesUsed or 0) >= t.AirDashes then
			return false, "airborne"
		end
		if not hasStaminaFor(state, t.AirDashStaminaCost) then
			return false, "stamina"
		end
		return true, nil
	end
	if not hasStaminaFor(state, t.RollStaminaCost) then
		return false, "stamina"
	end
	return true, nil
end

local function startRoll(state: any, now: number, kind: string, t: any): any
	local updated = table.clone(state)
	local duration, cost, recovery
	if kind == "AIRDASH" then
		-- No recovery: the dash hands straight back to the fall.
		duration, cost, recovery = t.AirDashDurationSeconds, t.AirDashStaminaCost, 0
		updated.AirDashesUsed = (state.AirDashesUsed or 0) + 1
	elseif kind == "BACKSTEP" then
		duration = t.BackstepDurationSeconds
		cost = t.RollStaminaCost * t.BackstepStaminaFraction
		recovery = t.RollRecoverySeconds
	else
		duration, cost, recovery = t.RollDurationSeconds, t.RollStaminaCost, t.RollRecoverySeconds
	end
	spend(updated, cost, now, t)
	updated.RollKind = kind
	updated.RollStartedAt = now
	updated.RollEndsAt = now + duration
	updated.RollRecoverUntil = now + duration + recovery
	-- Shape one continuous path at launch. Actual input still owns the
	-- first post-roll frame, even if Shift changed during travel.
	updated.RollExitSpeed = if state.Sprinting
			and LocomotionCore.canStartSprint(updated, now, t)
		then t.SprintSpeed
		else t.WalkSpeed
	updated.Sprinting = false
	return updated
end

--- PRESS ROLL. On the ground: a roll the held way (`hasDirection`) or a
--- backstep (none). In the air: an AIR DASH, once per airtime, the held way
--- or forward. Returns the new state and the kind started ("ROLL",
--- "BACKSTEP", "AIRDASH"), or nil. No repeat press is buffered.
function LocomotionCore.roll(state: any, now: number, hasDirection: boolean, t: any): (any, string?)
	local airborne = not LocomotionCore.onFloor(state, now, t)
	local kind = if airborne then "AIRDASH" elseif hasDirection then "ROLL" else "BACKSTEP"
	-- NO QUEUE (owner, 2026-09-28): a press that cannot roll now -- during a
	-- roll, its recovery, a lock -- is ignored, not remembered. The next roll
	-- needs a fresh press after this one has fully finished.
	if not LocomotionCore.canRoll(state, now, t) then
		return state, nil
	end
	return startRoll(state, now, kind, t), kind
end

--- On the floor for rolling purposes: grounded, or off it for no longer than
--- AirDashMinAirSeconds (a bump mid-roll, the lip of a step). Such a moment
--- is not "in the air", so the press is a roll, never an air dash.
function LocomotionCore.onFloor(state: any, now: number, t: any): boolean
	-- An accepted jump is intentional airtime immediately, even before the
	-- floor sensor clears. Grace applies only to walking off a lip/bump.
	return state.Grounded
		or (not state.JumpSpent and now - state.LastGroundedAt <= t.AirDashMinAirSeconds)
end

--- WHAT DOES PRESSING JUMP DO RIGHT NOW? true if it jumps.
---
--- The coyote window: for a moment after walking off an edge the press is
--- still a jump, so stepping off a walkway and jumping is not silently lost.
function LocomotionCore.canJump(state: any, now: number, t: any): boolean
	local lock = activeLock(state, now)
	if lock and not lock.AllowJump then
		return false
	end
	if state.RollKind and now < state.RollRecoverUntil then
		return false
	end
	if state.JumpSpent then
		return false
	end
	if not (state.Grounded or now - state.LastGroundedAt <= t.CoyoteTimeSeconds) then
		return false
	end
	return hasStaminaFor(state, t.JumpStaminaCost)
end

--- PRESS JUMP. Returns the new state and whether it jumped. A press that
--- cannot jump yet (still falling, still rolling) is buffered briefly, so a
--- jump pressed a moment before landing is not eaten.
function LocomotionCore.jump(state: any, now: number, t: any): (any, boolean)
	if LocomotionCore.canJump(state, now, t) then
		local updated = table.clone(state)
		updated.JumpSpent = true
		updated.Grounded = false
		updated.JumpBufferedUntil = 0
		spend(updated, t.JumpStaminaCost, now, t)
		return updated, true
	end
	local updated = table.clone(state)
	updated.JumpBufferedUntil = now + t.JumpBufferSeconds
	return updated, false
end

--- Advances the model one frame. Pure: returns a NEW state plus what fired
--- this frame, so the controller can act on a buffered press:
---   events = { Jumped: boolean, Rolled: string? }
---
--- `input` = { WantsSprint, Moving, Grounded, HasDirection, Now }
function LocomotionCore.step(state: any, dt: number, input: any, t: any): (any, any)
	local now = input.Now
	local events = { Jumped = false, Rolled = nil :: string? }

	local updated = table.clone(state)
	updated.Grounded = input.Grounded

	-- === GROUND ===
	-- Landing refills the jump. While airborne, LastGroundedAt keeps the
	-- moment the character left the floor, which the coyote window measures from.
	if input.Grounded then
		updated.JumpSpent = false
		updated.AirDashesUsed = 0
		updated.LastGroundedAt = now
	end

	-- === LOCK and ROLL expiry ===
	updated.Lock = activeLock(updated, now)
	if updated.RollKind and now >= updated.RollRecoverUntil then
		updated.RollKind = nil
	end

	-- === BUFFERED JUMP ===
	if
		not events.Rolled
		and updated.JumpBufferedUntil > 0
		and now <= updated.JumpBufferedUntil
		and LocomotionCore.canJump(updated, now, t)
	then
		updated.JumpSpent = true
		updated.Grounded = false
		updated.JumpBufferedUntil = 0
		spend(updated, t.JumpStaminaCost, now, t)
		events.Jumped = true
	end

	-- === SPRINT ===
	-- You must be MOVING to burn stamina, and you cannot sprint mid-roll.
	local lock = updated.Lock
	local rolling = LocomotionCore.motionMode(updated, now) == "ROLL"
	local wantsSprint = input.WantsSprint
		and input.Moving
		and not rolling
		and not (lock and not lock.AllowSprint)
	local sprinting = false
	if wantsSprint then
		if state.Sprinting then
			sprinting = updated.Stamina > 0
		else
			sprinting = LocomotionCore.canStartSprint(updated, now, t)
		end
	end

	if sprinting then
		-- Only on the ground: a sprint-jump keeps its speed without paying
		-- for the airtime.
		if updated.Grounded then
			updated.Stamina = math.max(0, updated.Stamina - t.SprintDrainPerSecond * dt)
			updated.RegenBlockedUntil =
				math.max(updated.RegenBlockedUntil, now + t.StaminaRegenDelaySeconds)
			if updated.Stamina <= 0 then
				sprinting = false
				updated.RegenBlockedUntil = now + t.StaminaExhaustedDelaySeconds
			end
		end
	elseif now >= updated.RegenBlockedUntil then
		updated.Stamina = math.min(t.StaminaMax, updated.Stamina + t.StaminaRegenPerSecond * dt)
	end

	updated.Sprinting = sprinting
	return updated, events
end

--- A directional roll hands speed back at the end of travel. The neutral
--- backstep still settles in place. A weapon lock takes precedence.
function LocomotionCore.targetSpeed(state: any, now: number, t: any): number
	local lock = activeLock(state, now)
	if lock then
		if lock.GlideSpeed and state.Grounded then
			local _, _, glide = LocomotionCore.lockGlide(state, now)
			if glide then
				return glide
			end
		end
		if lock.StepSpeed and now >= lock.StepFrom and now < lock.StepUntil then
			return lock.StepSpeed
		end
		local base = t.WalkSpeed * lock.SpeedMultiplier
		if lock.AirMoveSpeed and not state.Grounded then
			return lock.AirMoveSpeed
		end
		-- A jump attack keeps its take-off speed until it lands (§7.10).
		if lock.CarrySpeed and not state.Grounded then
			return math.max(base, lock.CarrySpeed)
		end
		return base
	end
	if state.RollKind then
		if now < state.RollEndsAt then
			if state.RollKind == "AIRDASH" then
				return t.AirDashSpeed
			end
			if state.RollKind == "BACKSTEP" then
				return t.BackstepSpeed
			end
			local progress = (now - state.RollStartedAt) / (state.RollEndsAt - state.RollStartedAt)
			return LocomotionCore.rollSpeed(progress, t, state.RollExitSpeed)
		end
		if state.RollKind == "BACKSTEP" and now < state.RollRecoverUntil then
			return 0
		end
	end
	local speed = if state.Sprinting then t.SprintSpeed else t.WalkSpeed
	if now < (state.LandRecoverUntil or 0) then
		speed *= t.HardLandingSpeedMultiplier
	end
	return speed
end

--- A LANDING at `fallSpeed` studs/s downward. A hard one (past
--- HardLandingSpeed) slows movement for the profile's recovery time: a real
--- drop costs a beat, a normal jump costs nothing. Returns the new state and
--- whether it was hard.
function LocomotionCore.land(state: any, now: number, fallSpeed: number, t: any): (any, boolean)
	if fallSpeed < t.HardLandingSpeed or t.HardLandingRecoverySeconds <= 0 then
		return state, false
	end
	local updated = table.clone(state)
	updated.LandRecoverUntil = now + t.HardLandingRecoverySeconds
	return updated, true
end

--- Each smoothstep ramp averages its endpoints. Solve for peak speed so
--- walking and sprinting rolls cover the same distance in the same time.
function LocomotionCore.rollPeakSpeed(t: any, exitSpeed: number?): number
	local tail = (1 - t.RollBrakeAt) / 2
	local weight = 1 - t.RollRiseUntil * (1 - t.RollLaunchFraction) / 2 - tail
	return (t.RollDistanceStuds / t.RollDurationSeconds - (exitSpeed or t.WalkSpeed) * tail)
		/ weight
end

--- Gather, tumble, then come up at stride speed without braking to a stop.
function LocomotionCore.rollSpeed(progress: number, t: any, exitSpeed: number): number
	local p = math.clamp(progress, 0, 1)
	local peak = LocomotionCore.rollPeakSpeed(t, exitSpeed)
	local function smooth(u: number): number
		return u * u * (3 - 2 * u)
	end
	if p < t.RollRiseUntil then
		return peak
			* (t.RollLaunchFraction + (1 - t.RollLaunchFraction) * smooth(p / t.RollRiseUntil))
	elseif p <= t.RollBrakeAt then
		return peak
	end
	return peak + (exitSpeed - peak) * smooth((p - t.RollBrakeAt) / (1 - t.RollBrakeAt))
end

--- Is the roll still moving the character (as opposed to recovering)?
function LocomotionCore.rollMoving(state: any, now: number): boolean
	return state.RollKind ~= nil and now < state.RollEndsAt
end

--- Stamina as 0..1, for the bar.
function LocomotionCore.staminaFraction(state: any, t: any): number
	local max = t.StaminaMax
	if max <= 0 then
		return 1
	end
	return math.clamp(state.Stamina / max, 0, 1)
end

--- THE WEAPON HOOK. A weapon move locks movement for its own length:
---
---   spec = {
---     DurationSeconds,   -- how long; clamped to MaxLockSeconds
---     SpeedMultiplier?,  -- 0 roots the player, 1 leaves speed alone; default 0
---     AllowJump?, AllowRoll?, AllowSprint?,  -- what it can cancel into; default false
---     Source?,           -- who asked (a move id), for the dev panel
---   }
---
--- The clamp is the point: a weapon script that forgets to unlock, or asks
--- for an hour, still hands movement back. A new lock replaces the old one
--- rather than stacking: a combo is one move after another, never two at once.
function LocomotionCore.lock(state: any, now: number, spec: any, t: any): any
	local duration = math.clamp(spec.DurationSeconds or 0, 0, t.MaxLockSeconds)
	local updated = table.clone(state)
	updated.Lock = {
		Until = now + duration,
		SpeedMultiplier = math.clamp(spec.SpeedMultiplier or 0, 0, 1),
		AllowJump = spec.AllowJump == true,
		AllowRoll = spec.AllowRoll == true,
		-- nil follows AllowRoll; an explicit false stays false.
		AllowAirDash = spec.AllowAirDash,
		AllowSprint = spec.AllowSprint == true,
		Source = spec.Source,
	}
	local lockTable = updated.Lock
	if spec.AirMoveSpeed then
		lockTable.AirMoveSpeed = math.clamp(spec.AirMoveSpeed, t.WalkSpeed, t.SprintSpeed)
	end
	-- FACING (optional): the body faces (FaceX, FaceZ) for the lock's length.
	if spec.FaceX ~= nil and spec.FaceZ ~= nil then
		local length = math.sqrt(spec.FaceX * spec.FaceX + spec.FaceZ * spec.FaceZ)
		if length > 1e-6 then
			lockTable.FaceX = spec.FaceX / length
			lockTable.FaceZ = spec.FaceZ / length
			if spec.WindUpSeconds then
				lockTable.TurnFrom = now
				lockTable.TurnSeconds =
					math.min(spec.WindUpSeconds * t.LockTurnShare, t.LockTurnMaxSeconds)
			end
		end
	end
	-- CARRIED MOMENTUM (optional): airborne, the lock keeps this speed (capped like a step) along CarryX/Z when
	-- nothing is held.
	if (spec.CarrySpeed or 0) > 0 then
		lockTable.CarrySpeed = math.min(spec.CarrySpeed, t.MaxLockStepSpeed)
		local cx, cz = spec.CarryX or 0, spec.CarryZ or 0
		local length = math.sqrt(cx * cx + cz * cz)
		if length > 1e-6 then
			lockTable.CarryX, lockTable.CarryZ = cx / length, cz / length
		end
	end
	-- AUTHORED STEP (optional, needs a facing): drives the body along it from
	-- StepStartAt for StepSeconds, replacing the multiplier's speed while it runs.
	-- There is no default step: absent means none.
	if lockTable.FaceX ~= nil and (spec.StepSpeed or 0) > 0 and (spec.StepSeconds or 0) > 0 then
		local from = now + math.clamp(spec.StepStartAt or 0, 0, duration)
		lockTable.StepSpeed = math.min(spec.StepSpeed, t.MaxLockStepSpeed)
		lockTable.StepFrom = from
		lockTable.StepUntil = math.min(from + spec.StepSeconds, now + duration)
	end
	-- GROUND GLIDE (optional, needs a facing): a move begun on the run keeps that speed and bleeds it off into its
	-- step (or over GlideSeconds without one), turning from the old travel onto the facing. Speed going AGAINST the
	-- facing is dropped, so swinging behind you never slides you away from the target.
	if lockTable.FaceX ~= nil and (spec.GlideSpeed or 0) > t.GlideMinSpeed then
		local gx, gz = spec.GlideX or 0, spec.GlideZ or 0
		local length = math.sqrt(gx * gx + gz * gz)
		if length > 1e-6 then
			gx, gz = gx / length, gz / length
			local along = gx * lockTable.FaceX + gz * lockTable.FaceZ
			local kept = math.min(spec.GlideSpeed, t.MaxLockStepSpeed) * t.GlideShare
			lockTable.GlideSpeed = kept * math.clamp((1 + along) / 2, 0, 1)
			lockTable.GlideX, lockTable.GlideZ = gx, gz
			lockTable.GlideFrom = now
			lockTable.GlideUntil = lockTable.StepFrom
				or now + math.min(spec.GlideSeconds or t.GlideSeconds, duration)
			if lockTable.StepSpeed then
				local lunge =
					math.min(lockTable.GlideSpeed * t.GlideLungeShare, t.GlideLungeMaxSpeed)
				lockTable.StepSpeed = math.max(lockTable.StepSpeed, lunge)
			end
			lockTable.GlideEndSpeed =
				math.min(lockTable.GlideSpeed, (lockTable.StepSpeed or 0) * t.GlideIntoStepShare)
		end
	end
	return updated
end

--- A move begun on the run: its flat direction (x, z) and speed right now, or
--- nil once the glide has handed over to the step (or there is none).
function LocomotionCore.lockGlide(state: any, now: number): (number?, number?, number?)
	local lock = activeLock(state, now)
	if not lock or not lock.GlideSpeed or not state.Grounded or now >= lock.GlideUntil then
		return nil, nil, nil
	end
	local u =
		math.clamp((now - lock.GlideFrom) / math.max(lock.GlideUntil - lock.GlideFrom, 1e-3), 0, 1)
	local x = lock.GlideX + (lock.FaceX - lock.GlideX) * u
	local z = lock.GlideZ + (lock.FaceZ - lock.GlideZ) * u
	local length = math.sqrt(x * x + z * z)
	if length < 1e-3 then
		x, z, length = lock.FaceX, lock.FaceZ, 1
	end
	local left = (1 - u) ^ 1.5
	return x / length,
		z / length,
		lock.GlideEndSpeed + (lock.GlideSpeed - lock.GlideEndSpeed) * left
end

--- The active lock's facing as a flat unit (x, z), or nil when it has none.
function LocomotionCore.lockFacing(state: any, now: number): (number?, number?)
	local lock = activeLock(state, now)
	if lock and lock.FaceX ~= nil then
		return lock.FaceX, lock.FaceZ
	end
	return nil, nil
end

--- The active lock's carried momentum while airborne: direction (x, z) and speed, or nil.
function LocomotionCore.lockCarryDirection(state: any, now: number): (number?, number?, number?)
	local lock = activeLock(state, now)
	if lock and lock.CarrySpeed and lock.CarryX ~= nil and not state.Grounded then
		return lock.CarryX, lock.CarryZ, lock.CarrySpeed
	end
	return nil, nil, nil
end

--- Is an authored step driving the body right now? Returns its flat
--- direction (x, z) or nil.
function LocomotionCore.lockStepDirection(state: any, now: number): (number?, number?)
	local lock = activeLock(state, now)
	if
		lock
		and lock.StepSpeed
		and lock.FaceX ~= nil
		and now >= lock.StepFrom
		and now < lock.StepUntil
	then
		return lock.FaceX, lock.FaceZ
	end
	return nil, nil
end

--- Changes WHAT the active lock allows without restarting it. `perms` may carry
--- AllowRoll / AllowAirDash / AllowJump / AllowSprint (booleans); absent fields
--- are left alone. The combat layer drives these from an attack's cancel windows.
function LocomotionCore.setLockPermissions(state: any, now: number, perms: any): any
	local lock = activeLock(state, now)
	if not lock then
		return state
	end
	local updatedLock = table.clone(lock)
	for _, key in { "AllowRoll", "AllowAirDash", "AllowJump", "AllowSprint" } do
		if perms[key] ~= nil then
			updatedLock[key] = perms[key] == true
		end
	end
	local updated = table.clone(state)
	updated.Lock = updatedLock
	return updated
end

--- Spend stamina for an action the caller has already priced (an attack).
--- Same admission rule as every other action: it may start on any stamina
--- above zero, and the cost may take the bar to zero. Returns (state, ok).
function LocomotionCore.trySpendStamina(
	state: any,
	cost: number,
	now: number,
	t: any
): (any, boolean)
	if not hasStaminaFor(state, cost) then
		return state, false
	end
	local updated = table.clone(state)
	spend(updated, cost, now, t)
	return updated, true
end

--- Releases the lock early (a move that ended or was cancelled).
function LocomotionCore.unlock(state: any): any
	if state.Lock == nil then
		return state
	end
	local updated = table.clone(state)
	updated.Lock = nil
	return updated
end

--- TURNING: rotates a flat direction (x, z) toward a target direction by at
--- most `maxRadians`, keeping it unit length. Returns the new (x, z).
function LocomotionCore.turnToward(
	x: number,
	z: number,
	targetX: number,
	targetZ: number,
	maxRadians: number
): (number, number)
	local current = math.atan2(z, x)
	local target = math.atan2(targetZ, targetX)
	local delta = (target - current + math.pi) % (2 * math.pi) - math.pi
	local angle = current + math.clamp(delta, -maxRadians, maxRadians)
	return math.cos(angle), math.sin(angle)
end

--- Steer toward the latest movement input, including camera-relative input.
--- Rotate the direction on the unit circle so an about-face never brakes to
--- zero. No stored target remains after the player lets go.
function LocomotionCore.steerDodge(
	x: number,
	z: number,
	heldX: number,
	heldZ: number,
	dt: number,
	t: any
): (number, number)
	if (heldX == 0 and heldZ == 0) or dt <= 0 then
		return x, z
	end
	local seconds = t.DodgeQuarterTurnSeconds
	local limit = if seconds <= 0 then math.pi else (math.pi / 2) * dt / seconds
	return LocomotionCore.turnToward(x, z, heldX, heldZ, limit)
end

--- At dodge speed, ground friction alone can't bend momentum through a
--- tight arc. Redirect only the component already travelling with the roll.
--- A collision can remove that component, and steering never adds speed.
function LocomotionCore.redirectDodge(
	vx: number,
	vz: number,
	oldX: number,
	oldZ: number,
	newX: number,
	newZ: number,
	speed: number
): (number, number)
	local along = math.min(vx * oldX + vz * oldZ, speed)
	if along <= 0 then
		return vx, vz
	end
	local x = vx + (newX - oldX) * along
	local z = vz + (newZ - oldZ) * along
	local before, after = vx * vx + vz * vz, x * x + z * z
	if after > before then
		local scale = math.sqrt(before / after)
		return x * scale, z * scale
	end
	return x, z
end

--- A turn with weight: gathers speed, is fastest halfway and settles on the target. `from` and `to` are how far
--- through the turn (0..1) this frame starts and ends; a target that moves on the way is still met at 1. Returns the
--- new (x, z).
function LocomotionCore.easeTurn(
	x: number,
	z: number,
	targetX: number,
	targetZ: number,
	from: number,
	to: number
): (number, number)
	local function remaining(u: number): number
		local c = math.clamp(u, 0, 1)
		return 1 - c * c * (3 - 2 * c)
	end
	local before = remaining(from)
	if before <= 1e-4 then
		return targetX, targetZ
	end
	local current = math.atan2(z, x)
	local target = math.atan2(targetZ, targetX)
	local gap = (target - current + math.pi) % (2 * math.pi) - math.pi
	local angle = target - gap * remaining(to) / before
	return math.cos(angle), math.sin(angle)
end

--- The active lock's turn onto its facing: when it began and how long it takes, or nil when it has none.
function LocomotionCore.lockTurn(state: any, now: number): (number?, number?)
	local lock = activeLock(state, now)
	if lock and lock.TurnSeconds then
		return lock.TurnFrom, lock.TurnSeconds
	end
	return nil, nil
end

--- How long the first turn after a weapon move takes: a full about-face LockExitTurnSeconds, a smaller one less.
function LocomotionCore.exitTurnSeconds(gapRadians: number, t: any): number
	return t.LockExitTurnSeconds * math.sqrt(math.clamp(math.abs(gapRadians) / math.pi, 0.1, 1))
end

--- Which profile applies: EXPEDITION inside a loaded stage, HUB otherwise.
--- Kept here so the rule is one line anyone can test.
function LocomotionCore.profileFor(insideStage: boolean): string
	return if insideStage then "EXPEDITION" else "HUB"
end

return LocomotionCore
