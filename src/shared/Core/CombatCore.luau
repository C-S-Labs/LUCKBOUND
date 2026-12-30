--!strict
-- THE ATTACK LIFECYCLE: one pure state machine every weapon shares.
--
--   IDLE -> request -> STARTUP -> ACTIVE -> RECOVERY -> IDLE (or the next attack)
--
-- This file knows NOTHING about weapon classes, Roblox instances, animation
-- or the network. A weapon's identity is data (docs/COMBAT_FOUNDATION.md):
-- each Attack carries its own Timeline, Combo, Cancels and Delivery, and this
-- core simply runs them. The same core runs on the client (to predict the
-- animation, the movement lock and the stamina spend) and on the server (the
-- authority for hits and damage), each on its own clock.
--
-- TIME. Nothing here waits. The phase is DERIVED from `now - StartedAt` and
-- the attack's Timeline, so a long frame never skips or double-fires a
-- boundary: `step` walks every boundary it crossed, in order.
--
-- STAMINA. `ctx.TrySpend(cost)` is called exactly once per attack, at the
-- moment the attack really starts (a buffered follow-up pays when it
-- starts, not when it was pressed). The client passes the locomotion
-- stamina; the server passes a function that always succeeds.
--
-- EFFECTS. The core returns an ordered list of facts and never touches the
-- world: AttackStarted, ActiveOpened, ActiveClosed, AttackEnded,
-- BufferDropped. Adapters (CombatController, CombatSystem) execute them.

local Result = require(script.Parent.Result)

local CombatCore = {}

--- A fresh state. `revision` is the equipment revision it belongs to: a
--- request made against another revision is stale and refused.
function CombatCore.newState(revision: number): any
	return {
		Revision = revision,
		Sequence = 0,
		AttackId = nil,
		StartedAt = 0,
		RequestId = nil,
		Input = nil,
		Aim = nil,
		ActiveOpened = false,
		ActiveClosed = false,
		Buffered = nil,
	}
end

function CombatCore.totalSeconds(attack: any): number
	local t = attack.Timeline
	return t.StartupSeconds + t.ActiveSeconds + t.RecoverySeconds
end

--- STARTUP | ACTIVE | RECOVERY | DONE for an attack `elapsed` seconds in.
function CombatCore.phaseAt(attack: any, elapsed: number): string
	local t = attack.Timeline
	if elapsed < t.StartupSeconds then
		return "STARTUP"
	end
	if elapsed < t.StartupSeconds + t.ActiveSeconds then
		return "ACTIVE"
	end
	if elapsed < t.StartupSeconds + t.ActiveSeconds + t.RecoverySeconds then
		return "RECOVERY"
	end
	return "DONE"
end

function CombatCore.isBusy(state: any): boolean
	return state.AttackId ~= nil
end

--- The attack running right now, or nil.
function CombatCore.currentAttack(state: any, moveset: any): any?
	if state.AttackId == nil then
		return nil
	end
	return moveset.Attacks[state.AttackId]
end

--- STARTUP | ACTIVE | RECOVERY, or "IDLE" when nothing is running.
function CombatCore.phase(state: any, moveset: any, now: number): string
	local attack = CombatCore.currentAttack(state, moveset)
	if not attack then
		return "IDLE"
	end
	if attack.Timeline.LandingWaitSeconds and not state.ActiveOpened then
		return "STARTUP"
	end
	local phase = CombatCore.phaseAt(attack, now - state.StartedAt)
	return if phase == "DONE" then "RECOVERY" else phase
end

--- The attack an input starts from rest in `mode`. AIR_RUN (a running jump, §7.10) falls back to AIR for an
--- input it does not define; AIR falls back to GROUND only when the moveset has no AIR table at all.
local function entryFor(moveset: any, mode: string, input: string): string?
	local entries = moveset.Entry
	if mode == "AIR_RUN" and entries.AIR_RUN and entries.AIR_RUN[input] then
		return entries.AIR_RUN[input]
	end
	local table_ = if (mode == "AIR" or mode == "AIR_RUN") and entries.AIR
		then entries.AIR
		else entries.GROUND
	return if table_ then table_[input] else nil
end
CombatCore.entryFor = entryFor

local function begin(
	state: any,
	moveset: any,
	attackId: string,
	req: any,
	now: number,
	ctx: any,
	chained: boolean,
	effects: { any },
	paid: boolean?
): boolean
	local attack = moveset.Attacks[attackId]
	if not attack then
		return false
	end
	-- `paid`: a chained successor was admitted (and charged) BEFORE its
	-- predecessor ended, so a refused spend never costs the old attack its recovery.
	if not paid and not ctx.TrySpend(attack.StaminaCost) then
		return false
	end
	state.Sequence += 1
	state.AttackId = attackId
	state.StartedAt = now
	state.RequestId = req.RequestId
	state.Input = req.Input
	state.Aim = req.Aim
	state.ActiveOpened = false
	state.ActiveClosed = false
	table.insert(effects, {
		Kind = "AttackStarted",
		AttackId = attackId,
		Attack = attack,
		Sequence = state.Sequence,
		RequestId = req.RequestId,
		Input = req.Input,
		Aim = req.Aim,
		StartedAt = now,
		Chained = chained,
	})
	return true
end

--- Closes whatever is running: emits the pending ActiveClosed, then
--- AttackEnded with `reason`, and returns to idle. Keeps the buffer.
local function finish(state: any, reason: string, effects: { any })
	if state.AttackId == nil then
		return
	end
	if state.ActiveOpened and not state.ActiveClosed then
		table.insert(
			effects,
			{ Kind = "ActiveClosed", AttackId = state.AttackId, Sequence = state.Sequence }
		)
	end
	table.insert(effects, {
		Kind = "AttackEnded",
		AttackId = state.AttackId,
		Sequence = state.Sequence,
		RequestId = state.RequestId,
		Reason = reason,
	})
	state.AttackId = nil
	state.RequestId = nil
	state.Input = nil
	state.Aim = nil
	state.ActiveOpened = false
	state.ActiveClosed = false
end

--- PRESS ATTACK. `req` = { RequestId, Input, Aim, EquipmentRevision }.
--- `ctx` = { Mode = "GROUND"|"AIR", TrySpend = (cost) -> boolean }.
---
--- Returns (state, Result<{ Outcome = "STARTED" | "BUFFERED" }>, effects). The
--- input state is never mutated; a refused press leaves it untouched.
function CombatCore.request(
	state: any,
	moveset: any,
	req: any,
	now: number,
	cfg: any,
	ctx: any
): (any, any, { any })
	local effects = {}
	if req.EquipmentRevision ~= state.Revision then
		return state, Result.err("stale equipment"), effects
	end
	local updated = table.clone(state)

	if updated.AttackId == nil then
		local attackId = entryFor(moveset, ctx.Mode, req.Input)
		if attackId == nil then
			return state, Result.err("no attack for input"), effects
		end
		if not begin(updated, moveset, attackId, req, now, ctx, false, effects) then
			return state, Result.err("cannot afford"), effects
		end
		updated.Buffered = nil
		return updated, Result.ok({ Outcome = "STARTED" }), effects
	end

	local attack = moveset.Attacks[updated.AttackId]
	local elapsed = now - updated.StartedAt
	local successor = attack.Next and attack.Next[req.Input]
	-- Mashing through the opening of a combo attack is not an intent.
	if successor and attack.Combo and elapsed < attack.Combo.OpenAt then
		return state, Result.err("too early"), effects
	end
	updated.Buffered = {
		RequestId = req.RequestId,
		Input = req.Input,
		Aim = req.Aim,
		ExpiresAt = now + cfg.InputBufferSeconds,
		EquipmentRevision = req.EquipmentRevision,
	}
	return updated, Result.ok({ Outcome = "BUFFERED" }), effects
end

--- ADVANCE TO `now`. Walks every boundary crossed, in order, and consumes a
--- buffered intent exactly once (chaining at its attack's Combo.TransitionAt,
--- or starting fresh from idle). Returns (state, effects).
function CombatCore.step(state: any, moveset: any, now: number, _cfg: any, ctx: any): (any, { any })
	local effects: { any } = {}
	local updated = table.clone(state)
	local guard = 0
	while guard < 8 do
		guard += 1
		local buffered = updated.Buffered
		if
			buffered
			and (now > buffered.ExpiresAt or buffered.EquipmentRevision ~= updated.Revision)
		then
			table.insert(effects, { Kind = "BufferDropped", Reason = "expired" })
			updated.Buffered = nil
			buffered = nil
		end

		if updated.AttackId == nil then
			if buffered then
				local attackId = entryFor(moveset, ctx.Mode, buffered.Input)
				updated.Buffered = nil
				if
					attackId
					and begin(updated, moveset, attackId, buffered, now, ctx, false, effects)
				then
					continue
				end
				table.insert(effects, { Kind = "BufferDropped", Reason = "rejected" })
			end
			break
		end

		local attack = moveset.Attacks[updated.AttackId]
		local elapsed = now - updated.StartedAt
		local t = attack.Timeline
		-- Landing-gated attacks stay in wind-up until contact. Client and
		-- server supply their own floor observation. A long fall misses.
		if t.LandingWaitSeconds and not updated.ActiveOpened and elapsed >= t.StartupSeconds then
			if elapsed > t.StartupSeconds + t.LandingWaitSeconds then
				updated.Buffered = nil
				finish(updated, "NO_LANDING", effects)
				break
			elseif not ctx.Grounded then
				break
			end
			updated.StartedAt = now - t.StartupSeconds
			elapsed = t.StartupSeconds
		end
		if not updated.ActiveOpened and elapsed >= t.StartupSeconds then
			updated.ActiveOpened = true
			table.insert(effects, {
				Kind = "ActiveOpened",
				AttackId = updated.AttackId,
				Attack = attack,
				Sequence = updated.Sequence,
			})
		end
		if
			not updated.ActiveClosed
			and updated.ActiveOpened
			and elapsed >= t.StartupSeconds + t.ActiveSeconds
		then
			updated.ActiveClosed = true
			table.insert(
				effects,
				{ Kind = "ActiveClosed", AttackId = updated.AttackId, Sequence = updated.Sequence }
			)
		end

		-- A buffered combo intent starts its successor at TransitionAt.
		if buffered and attack.Next and attack.Combo then
			local nextId = attack.Next[buffered.Input]
			if nextId and elapsed >= attack.Combo.TransitionAt then
				updated.Buffered = nil
				local nextAttack = moveset.Attacks[nextId]
				-- Admit (and charge) the successor FIRST: if it cannot be paid for
				-- the current attack carries on through its own recovery.
				if nextAttack and ctx.TrySpend(nextAttack.StaminaCost) then
					finish(updated, "CHAINED", effects)
					begin(updated, moveset, nextId, buffered, now, ctx, true, effects, true)
				else
					table.insert(effects, { Kind = "BufferDropped", Reason = "rejected" })
				end
				continue
			end
		end

		if elapsed >= CombatCore.totalSeconds(attack) then
			finish(updated, "COMPLETED", effects)
			continue
		end
		break
	end
	return updated, effects
end

--- May the player cancel into `action` ("ROLL" | "BACKSTEP" | "AIRDASH" |
--- "JUMP" | "SPRINT") right now? Only inside the attack's authored window;
--- no window = a commitment. Nothing is ever cancellable for free.
function CombatCore.canCancel(
	state: any,
	moveset: any,
	action: string,
	now: number,
	tolerance: number?
): boolean
	local attack = CombatCore.currentAttack(state, moveset)
	if not attack or not attack.Cancels then
		return false
	end
	if attack.Timeline.LandingWaitSeconds and not state.ActiveOpened then
		return false
	end
	local key = if action == "BACKSTEP" then "ROLL" else action
	local window = attack.Cancels[key]
	if not window then
		return false
	end
	-- `tolerance` (the server passes one) widens BOTH edges by the same amount
	-- to absorb network jitter on a cancel notice; it never moves the window.
	local slack = tolerance or 0
	local elapsed = now - state.StartedAt
	return elapsed >= window.From - slack and elapsed < window.To + slack
end

--- The lock permissions the movement layer should show RIGHT NOW, from the
--- attack's cancel windows. Drives LocomotionController.setLockPermissions.
function CombatCore.permissions(state: any, moveset: any, now: number): any
	return {
		AllowRoll = CombatCore.canCancel(state, moveset, "ROLL", now),
		AllowAirDash = CombatCore.canCancel(state, moveset, "AIRDASH", now),
		AllowJump = CombatCore.canCancel(state, moveset, "JUMP", now),
		AllowSprint = CombatCore.canCancel(state, moveset, "SPRINT", now),
	}
end

--- May the player walk out of the attack's recovery now (its MOVE window)? The attack itself lives on, so a press
--- still continues the combo: only the hold on movement and the clip end early.
function CombatCore.canMove(state: any, moveset: any, now: number): boolean
	return CombatCore.canCancel(state, moveset, "MOVE", now)
end

--- End the running attack now (cancelled by movement, swap, death, ...).
--- Returns (state, effects); also clears the buffer.
function CombatCore.cancel(state: any, reason: string): (any, { any })
	local effects: { any } = {}
	local updated = table.clone(state)
	finish(updated, reason, effects)
	updated.Buffered = nil
	return updated, effects
end

--- A new state for a new equipment revision (equip, unequip, swap).
function CombatCore.reset(revision: number): any
	return CombatCore.newState(revision)
end

local function flatUnit(v: any): (number?, number?)
	if type(v) ~= "table" then
		return nil, nil
	end
	local x, z = v.X, v.Z
	if type(x) ~= "number" or type(z) ~= "number" then
		return nil, nil
	end
	local m = math.sqrt(x * x + z * z)
	if m < 1e-3 or m ~= m or m == math.huge then
		return nil, nil
	end
	return x / m, z / m
end

--- Called once at active-open, using the server's view of the root. No client
--- steering samples and no extra sweep arc from spinning during the hit window.
function CombatCore.strikeFacing(attack: any, look: any): (number?, number?)
	local m = attack.Movement
	if not m or m.Face ~= false or attack.Aim == "FREE" or attack.Delivery.Kind == "PROJECTILE" then
		return nil, nil
	end
	return flatUnit(look)
end

--- Where a FLAT attack is aimed (client side, pure: plain {X, Z} tables).
--- `ctx` = { RootPosition, TargetPosition?, ShoulderCamera, CameraLook?,
--- Held?, RootLook, HeldMinMagnitude }. Order: the lock-on target; else the
--- shoulder camera's flat look (the camera is what the player steers); else
--- the held move direction (when stronger than HeldMinMagnitude); else the
--- way the body faces. Returns a flat UNIT { X, Z }.
function CombatCore.resolveAim(ctx: any): { X: number, Z: number }
	if ctx.TargetPosition ~= nil and ctx.RootPosition ~= nil then
		local x, z = flatUnit({
			X = ctx.TargetPosition.X - ctx.RootPosition.X,
			Z = ctx.TargetPosition.Z - ctx.RootPosition.Z,
		})
		if x and z then
			return { X = x, Z = z }
		end
	end
	if ctx.ShoulderCamera then
		local x, z = flatUnit(ctx.CameraLook)
		if x and z then
			return { X = x, Z = z }
		end
	end
	local held = ctx.Held
	if
		type(held) == "table"
		and math.sqrt(held.X * held.X + held.Z * held.Z) > (ctx.HeldMinMagnitude or 0.1)
	then
		local x, z = flatUnit(held)
		if x and z then
			return { X = x, Z = z }
		end
	end
	local x, z = flatUnit(ctx.RootLook)
	if x and z then
		return { X = x, Z = z }
	end
	return { X = 0, Z = -1 }
end

--- The movement-lock fields an attack's authored Movement policy adds for an
--- aim { X, Z }: the facing (FaceX/FaceZ) and, only when it faces, the step.
--- The step runs along the facing, so it equals the aim by construction.
function CombatCore.movementFace(movement: any, aim: any): { [string]: number }
	local out: { [string]: number } = {}
	local m = movement or {}
	if m.Face then
		out.FaceX, out.FaceZ = aim.X, aim.Z
		if m.StepSpeed and m.StepSeconds then
			out.StepSpeed, out.StepSeconds, out.StepStartAt =
				m.StepSpeed, m.StepSeconds, m.StepStartAt or 0
		end
	end
	return out
end

--- Resolve a combat binding on press. Drawing consumes the entire press,
--- including a hold that outlasts the draw animation.
function CombatCore.attackPress(
	action: string,
	sheathed: boolean,
	drawing: boolean,
	mouse: boolean,
	shoulder: boolean
): string?
	if drawing then
		return nil
	elseif sheathed then
		return if action == "LIGHT" then "DRAW" else nil
	elseif mouse and not shoulder then
		return if action == "LIGHT" then "HOLD" else nil
	end
	return action
end

--- A primary tap commits on release. A hold commits at the threshold even if
--- release arrives before the next frame. The caller consumes either result once.
function CombatCore.primaryAttack(elapsed: number, released: boolean, cfg: any): string?
	if elapsed >= cfg.HeavyHoldSeconds then
		return "HEAVY"
	end
	return if released and elapsed >= 0 then "LIGHT" else nil
end

local function validWindow(w: any, total: number): boolean
	return type(w) == "table"
		and type(w.From) == "number"
		and type(w.To) == "number"
		and w.From >= 0
		and w.To > w.From
		and w.To <= total + 1e-6
end

--- Content check for one moveset. Returns a list of error strings.
--- `maxLockSeconds` is GameConfig.Locomotion.MaxLockSeconds: an attack
--- longer than the movement lock could not hold movement for its length.
function CombatCore.validateMoveset(moveset: any, label: string, maxLockSeconds: number): { string }
	local errors: { string } = {}
	local function bad(message: string)
		table.insert(errors, `{label}: {message}`)
	end
	if
		type(moveset) ~= "table"
		or type(moveset.Attacks) ~= "table"
		or type(moveset.Entry) ~= "table"
	then
		bad("Moveset needs Entry and Attacks")
		return errors
	end
	for _, mode in { "GROUND", "AIR", "AIR_RUN" } do
		local entries = moveset.Entry[mode]
		if entries ~= nil then
			for input, attackId in entries do
				if input ~= "LIGHT" and input ~= "HEAVY" then
					bad(`Entry.{mode} has unknown input {input}`)
				end
				if moveset.Attacks[attackId] == nil then
					bad(`Entry.{mode}.{input} names unknown attack {tostring(attackId)}`)
				end
			end
		end
	end
	if moveset.Entry.GROUND == nil then
		bad("Entry.GROUND is required")
	end
	for id, attack in moveset.Attacks do
		local where = `{label}.{id}`
		local function abad(message: string)
			table.insert(errors, `{where}: {message}`)
		end
		if attack.Id ~= id then
			abad("Id must equal its key")
		end
		local t = attack.Timeline
		if
			type(t) ~= "table"
			or type(t.StartupSeconds) ~= "number"
			or type(t.ActiveSeconds) ~= "number"
			or type(t.RecoverySeconds) ~= "number"
			or t.StartupSeconds < 0
			or t.ActiveSeconds <= 0
			or t.RecoverySeconds < 0
		then
			abad("Timeline needs StartupSeconds >= 0, ActiveSeconds > 0, RecoverySeconds >= 0")
			continue
		end
		local total = CombatCore.totalSeconds(attack)
		local waitSeconds = t.LandingWaitSeconds
		if waitSeconds ~= nil and (type(waitSeconds) ~= "number" or not (waitSeconds > 0)) then
			abad("LandingWaitSeconds must be positive")
			waitSeconds = nil
		end
		local maxDuration = total + (waitSeconds or 0)
		if maxDuration > maxLockSeconds then
			abad(`Timeline total {maxDuration}s exceeds the movement lock cap {maxLockSeconds}s`)
		end
		if type(attack.StaminaCost) ~= "number" or attack.StaminaCost < 0 then
			abad("StaminaCost must be a number >= 0")
		end
		if type(attack.Damage) ~= "number" or attack.Damage < 0 then
			abad("Damage (multiplier) must be a number >= 0")
		end
		if attack.Aim ~= nil and attack.Aim ~= "FLAT" and attack.Aim ~= "FREE" then
			abad("Aim must be FLAT or FREE")
		end
		if type(attack.Presentation) ~= "table" or type(attack.Presentation.Slot) ~= "string" then
			abad("Presentation.Slot is required")
		elseif attack.Presentation.GroundContact ~= nil then
			local c = attack.Presentation.GroundContact
			if
				type(c) ~= "table"
				or type(c.TipY) ~= "number"
				or not (c.TipY > 0 and c.TipY < math.huge)
				or type(c.From) ~= "number"
				or type(c.At) ~= "number"
				or type(c.Through) ~= "number"
				or type(c.Until) ~= "number"
				or not (0 <= c.From and c.From < c.At and c.At <= c.Through and c.Through < c.Until and c.Until <= total)
				or c.At < t.StartupSeconds
				or c.At > t.StartupSeconds + t.ActiveSeconds
			then
				abad(
					"GroundContact requires a positive TipY and ordered times with At inside the active window"
				)
			end
		end
		if attack.Next ~= nil then
			if attack.Combo == nil then
				abad("Next requires Combo { OpenAt, TransitionAt }")
			end
			for input, nextId in attack.Next do
				if input ~= "LIGHT" and input ~= "HEAVY" then
					abad(`Next has unknown input {input}`)
				end
				if moveset.Attacks[nextId] == nil then
					abad(`Next.{input} names unknown attack {tostring(nextId)}`)
				end
			end
		end
		if attack.Combo ~= nil then
			local c = attack.Combo
			if
				type(c.OpenAt) ~= "number"
				or type(c.TransitionAt) ~= "number"
				or c.OpenAt < 0
				or c.TransitionAt < c.OpenAt
				or c.TransitionAt > total + 1e-6
			then
				abad("Combo needs 0 <= OpenAt <= TransitionAt <= total")
			end
		end
		if attack.Cancels ~= nil then
			for action, window in attack.Cancels do
				if
					action ~= "ROLL"
					and action ~= "AIRDASH"
					and action ~= "JUMP"
					and action ~= "SPRINT"
					and action ~= "MOVE"
				then
					abad(`Cancels has unknown action {action}`)
				elseif not validWindow(window, total) then
					abad(`Cancels.{action} needs 0 <= From < To <= total`)
				end
			end
		end
		local m = attack.Movement
		if m ~= nil then
			if m.Face ~= nil and type(m.Face) ~= "boolean" then
				abad("Movement.Face must be a boolean")
			end
			if m.StepSpeed ~= nil and (type(m.StepSpeed) ~= "number" or m.StepSpeed < 0) then
				abad("Movement.StepSpeed must be >= 0")
			end
			if (m.StepSpeed or 0) > 0 and (m.StepSeconds or 0) <= 0 then
				abad("Movement.StepSpeed needs StepSeconds > 0")
			end
			if (m.StepSpeed or 0) > 0 and m.Face ~= true then
				abad("Movement.StepSpeed needs Face = true (a step goes where the attack faces)")
			end
			if m.KeepMomentum ~= nil and type(m.KeepMomentum) ~= "boolean" then
				abad("Movement.KeepMomentum must be a boolean")
			end
			if m.CarryIn ~= nil and type(m.CarryIn) ~= "boolean" then
				abad("Movement.CarryIn must be a boolean")
			end
			if m.CarryIn == true and m.Face ~= true then
				abad(
					"Movement.CarryIn needs Face = true (the speed bleeds off toward where the attack faces)"
				)
			end
		end
	end
	return errors
end

return CombatCore
