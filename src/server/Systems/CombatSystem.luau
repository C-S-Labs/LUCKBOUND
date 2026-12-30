--!strict
-- COMBAT, SERVER SIDE: the authority for what an attack hits and what it
-- costs the target. docs/COMBAT_FOUNDATION.md is the contract.
--
--   client intent (Combat_RequestAttack: an input and an aim, NEVER a number)
--      -> validate shape, budget, equipped weapon, aim
--      -> CombatCore.request / step on THIS server's clock (the timeline is
--         data; no client marker or clock is trusted)
--      -> on ActiveOpened a hit delivery starts (SWEEP / THRUST test per tick,
--         PROJECTILE is spawned and owned here)
--      -> every candidate -> DamageCore (one hit per target per attack)
--         -> the target's `receive(event)` -> Combat_HitConfirmed to the attacker
--
-- WEAPONS KNOW NO TARGET TYPES and targets know no weapons: a target is
-- registered once with a receiver; a dummy, an enemy and a boss all look the
-- same from here. Nothing in this file branches on a weapon Class.
--
-- ONE HEARTBEAT, only while an attack or a projectile exists. Per-tick work is
-- bounded by GameConfig.Combat (live attacks, live projectiles, hits per query).
--
-- STAMINA. Movement V2 left stamina client-owned (PLAYER_ABILITIES.md §1);
-- the client spends it. The server bounds attack CADENCE by the authored
-- timeline instead: a modified client cannot attack faster than the moveset
-- allows. Recorded as a known limitation in docs/RESERVED.md.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local CombatCore = require(Root.Core.CombatCore)
local DamageCore = require(Root.Core.DamageCore)
local GameConfig = require(Root.Core.GameConfig)
local HitDeliveryCore = require(Root.Core.HitDeliveryCore)
local Net = require(Root.Core.Net)

local CombatSystem = {}

type Session = {
	Player: Player,
	Weapon: any?, -- ResolvedWeapon snapshot
	Revision: number,
	State: any, -- CombatCore state
	Mode: string,
	Tokens: number,
	TokensAt: number,
	Attack: any?, -- the live attack instance, if any
}

local sessions: { [number]: Session } = {}
local targets: { [string]: any } = {}
local targetCounter = 0
local attackCounter = 0
local projectileCounter = 0
local projectiles: { [string]: any } = {}
local liveAttacks = 0
local liveProjectiles = 0
local heartbeat: RBXScriptConnection? = nil
local listeners: { [string]: { (any) -> () } } = {}

local SPEND_FREE = function(_cost: number): boolean
	return true
end

-- === signals (the hooks for VFX / SFX / UI; they may fail harmlessly) ======

--- Subscribe to a combat fact: AttackStarted, AttackEnded, ProjectileLaunched,
--- ProjectileEnded, DamageApplied, TargetDied. Presentation only.
function CombatSystem.on(eventName: string, fn: (any) -> ()): ()
	listeners[eventName] = listeners[eventName] or {}
	table.insert(listeners[eventName], fn)
end

local function emit(eventName: string, payload: any)
	for _, fn in listeners[eventName] or {} do
		local ok, err = pcall(fn, payload)
		if not ok then
			warn(`[CombatSystem] {eventName} listener failed: {err}`)
		end
	end
end

-- === the target registry ====================================================

--- Registers a damageable target. `receiver.receive(event) -> receipt`
--- ({ Outcome, AppliedAmount, HealthRemaining, Killed }); `hurt` =
--- { Radius, Height, OffsetY? } is the vertical cylinder hits are tested
--- against, centred OffsetY above the model's pivot. Returns the TargetId.
function CombatSystem.registerTarget(model: Model, receiver: any, hurt: any): string
	targetCounter += 1
	local id = `T{targetCounter}`
	targets[id] = { Id = id, Model = model, Receiver = receiver, Hurt = hurt }
	model.Destroying:Once(function()
		targets[id] = nil
	end)
	return id
end

function CombatSystem.unregisterTarget(targetId: string): ()
	targets[targetId] = nil
end

local function targetShape(t: any): any
	local pivot = t.Model:GetPivot().Position
	return {
		X = pivot.X,
		Y = pivot.Y + (t.Hurt.OffsetY or 0),
		Z = pivot.Z,
		Radius = t.Hurt.Radius,
		Height = t.Hurt.Height,
	}
end

-- === sessions ===============================================================

local function sessionFor(player: Player): Session
	local s = sessions[player.UserId]
	if not s then
		s = {
			Player = player,
			Weapon = nil,
			Revision = 0,
			State = CombatCore.newState(0),
			Mode = "GROUND",
			Tokens = GameConfig.Combat.RequestBurst,
			TokensAt = os.clock(),
			Attack = nil,
		}
		sessions[player.UserId] = s
	end
	return s :: Session
end

local function takeToken(s: Session): boolean
	local cfg = GameConfig.Combat
	local now = os.clock()
	s.Tokens =
		math.min(cfg.RequestBurst, s.Tokens + (now - s.TokensAt) * cfg.RequestRefillPerSecond)
	s.TokensAt = now
	if s.Tokens < 1 then
		return false
	end
	s.Tokens -= 1
	return true
end

local function rootOf(player: Player): (BasePart?, Humanoid?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root, humanoid
	end
	return nil, nil
end

-- === the heartbeat ==========================================================

local stopIfIdle: () -> ()
local tick: (number) -> ()

local function ensureRunning()
	if not heartbeat then
		heartbeat = RunService.Heartbeat:Connect(function(dt)
			tick(dt)
		end)
	end
end

stopIfIdle = function()
	if heartbeat and liveAttacks <= 0 and liveProjectiles <= 0 then
		heartbeat:Disconnect()
		heartbeat = nil
	end
end

-- === hits ===================================================================

local function xyz(v: Vector3): any
	return { X = v.X, Y = v.Y, Z = v.Z }
end

--- Is something solid between `from` and `to` (the attacker and targets'
--- own bodies excluded)? Walls stop melee as they stop casts.
local function blocked(from: Vector3, to: Vector3, ignore: { Instance }): boolean
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.IgnoreWater = true
	return workspace:Raycast(from, to - from, params) ~= nil
end

local function ignoreList(s: Session): { Instance }
	local list: { Instance } = {}
	if s.Player.Character then
		table.insert(list, s.Player.Character)
	end
	for _, t in targets do
		if t.Model then
			table.insert(list, t.Model)
		end
	end
	return list
end

local function sendTo(player: Player, remote: string, payload: any)
	Net.get(remote):FireClient(player, payload)
end

local function broadcast(remote: string, payload: any)
	Net.get(remote):FireAllClients(payload)
end

--- Commits one hit: the ledger, the event, the receiver, the attacker's
--- confirmation. `attack` is the attack instance (it owns the ledger and the
--- snapshot of what was equipped when it started).
local function commitHit(
	attack: any,
	targetId: string,
	hitPosition: Vector3,
	direction: Vector3
): any?
	local target = targets[targetId]
	if not target then
		return nil
	end
	if not DamageCore.recordHit(attack.Ledger, targetId) then
		return nil
	end
	local event = DamageCore.buildEvent({
		SourceId = attack.SourceId,
		AttackInstanceId = attack.Id,
		WeaponId = attack.WeaponId,
		DamageBase = attack.DamageBase,
		DamageType = attack.DamageType,
	}, attack.Definition, { Position = xyz(hitPosition), Direction = xyz(direction) }, nil)
	local ok, receipt = pcall(function()
		return target.Receiver.receive(event)
	end)
	if not ok then
		warn(`[CombatSystem] a receiver failed: {receipt}`)
		return nil
	end
	if receipt.Outcome ~= "IGNORED" then
		sendTo(attack.Owner, "Combat_HitConfirmed", {
			AttackInstanceId = attack.Id,
			TargetId = targetId,
			AppliedAmount = receipt.AppliedAmount,
			HitPosition = hitPosition,
			Direction = direction,
			Impact = event.Impact,
			Killed = receipt.Killed,
		})
		emit("DamageApplied", { Event = event, Receipt = receipt, TargetId = targetId })
		if receipt.Killed then
			emit("TargetDied", { TargetId = targetId, SourceId = attack.SourceId })
		end
	end
	return receipt
end

-- === attacks ================================================================

local function aimFrom(s: Session, aim: Vector3, attackDef: any): Vector3
	if attackDef.Aim == "FREE" then
		return aim.Unit
	end
	local flat = Vector3.new(aim.X, 0, aim.Z)
	if flat.Magnitude < 1e-3 then
		local root = rootOf(s.Player)
		local look = if root then root.CFrame.LookVector else Vector3.new(0, 0, -1)
		flat = Vector3.new(look.X, 0, look.Z)
	end
	return flat.Unit
end

--- Where a delivery originates: the validated root plus its authored offset in
--- the aim frame (X right, Y up, Z back).
local function originFor(root: BasePart, aim: Vector3, offset: any?): Vector3
	if not offset then
		return root.Position
	end
	local flat = Vector3.new(aim.X, 0, aim.Z)
	flat = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.new(0, 0, -1)
	local frame = CFrame.lookAt(root.Position, root.Position + flat)
	return frame:PointToWorldSpace(Vector3.new(offset.X, offset.Y, offset.Z))
end

local function endAttack(s: Session, reason: string)
	local attack = s.Attack
	if not attack then
		return
	end
	s.Attack = nil
	liveAttacks -= 1
	broadcast("Combat_StateChanged", {
		Kind = "Ended",
		AttackInstanceId = attack.Id,
		SourceId = attack.SourceId,
		Reason = reason,
	})
	emit(
		"AttackEnded",
		{ AttackInstanceId = attack.Id, SourceId = attack.SourceId, Reason = reason }
	)
end

local function endProjectile(id: string, reason: string, position: Vector3?)
	local p = projectiles[id]
	if not p then
		return
	end
	projectiles[id] = nil
	liveProjectiles -= 1
	broadcast("Combat_StateChanged", {
		Kind = "ProjectileEnded",
		ProjectileId = id,
		Reason = reason,
		Position = position or Vector3.new(p.X, p.Y, p.Z),
	})
	emit("ProjectileEnded", { ProjectileId = id, Reason = reason })
end

local function launchProjectile(attack: any, root: BasePart)
	if liveProjectiles >= GameConfig.Combat.MaxLiveProjectiles then
		return
	end
	local delivery = attack.Definition.Delivery
	local origin = originFor(root, attack.Aim, delivery.OriginOffset)
	local p = HitDeliveryCore.newProjectile(
		origin.X,
		origin.Y,
		origin.Z,
		attack.Aim.X,
		attack.Aim.Y,
		attack.Aim.Z,
		delivery
	)
	projectileCounter += 1
	local id = `P{projectileCounter}`
	p.Id = id
	-- The projectile carries its own immutable snapshot, so it survives the
	-- end of the attack (and is retired explicitly on swap/death/leave).
	p.Attack = attack
	p.OwnerUserId = attack.SourceId
	projectiles[id] = p
	liveProjectiles += 1
	broadcast("Combat_StateChanged", {
		Kind = "ProjectileLaunched",
		ProjectileId = id,
		SourceId = attack.SourceId,
		WeaponId = attack.WeaponId,
		AttackId = attack.Definition.Id,
		Origin = origin,
		Direction = attack.Aim,
		Speed = p.Speed,
		Radius = p.Radius,
		LifetimeSeconds = p.Lifetime,
		ServerNow = workspace:GetServerTimeNow(),
	})
	emit("ProjectileLaunched", { ProjectileId = id, SourceId = attack.SourceId })
	ensureRunning()
end

local function deliverMelee(s: Session, attack: any, progressNow: number)
	local root = rootOf(s.Player)
	if not root then
		return
	end
	local def = attack.Definition
	local delivery = def.Delivery
	local origin = originFor(root, attack.Aim, delivery.OriginOffset)
	local fx, fz = attack.Aim.X, attack.Aim.Z
	local length = math.sqrt(fx * fx + fz * fz)
	if length < 1e-6 then
		return
	end
	fx, fz = fx / length, fz / length
	local prev = attack.LastProgress
	local reach = delivery.Reach + GameConfig.Combat.BroadPhaseSlackStuds
	local ignore = nil
	local hits = 0
	for id, t in targets do
		local shape = targetShape(t)
		local dx, dz = shape.X - origin.X, shape.Z - origin.Z
		if
			math.sqrt(dx * dx + dz * dz) <= reach + shape.Radius
			and not DamageCore.alreadyHit(attack.Ledger, id)
		then
			local hit, hx, hy, hz
			if delivery.Kind == "SWEEP" then
				hit, hx, hy, hz = HitDeliveryCore.sweepHit(
					delivery,
					origin.X,
					origin.Y,
					origin.Z,
					fx,
					fz,
					prev,
					progressNow,
					shape
				)
			else
				hit, hx, hy, hz = HitDeliveryCore.thrustHit(
					delivery,
					origin.X,
					origin.Y,
					origin.Z,
					fx,
					fz,
					prev,
					progressNow,
					shape
				)
			end
			if hit then
				local hitPos = Vector3.new(hx, hy, hz)
				ignore = ignore or ignoreList(s)
				if not blocked(origin, hitPos, ignore) then
					commitHit(attack, id, hitPos, Vector3.new(fx, 0, fz))
					hits += 1
					if hits >= GameConfig.Combat.MaxTargetsPerQuery then
						break
					end
				end
			end
		end
	end
	attack.LastProgress = progressNow
end

--- Handles the ordered effects CombatCore produced for one session.
local function handleEffects(s: Session, effects: { any }, now: number)
	for _, e in effects do
		if e.Kind == "AttackStarted" then
			-- A chained attack ends the previous instance first (CombatCore emitted
			-- its AttackEnded before this); a fresh start has none.
			if s.Attack then
				endAttack(s, "REPLACED")
			end
			local weapon = s.Weapon
			if not weapon or liveAttacks >= GameConfig.Combat.MaxLiveAttacks then
				local c = CombatCore.cancel(s.State, "REFUSED")
				s.State = c
			else
				attackCounter += 1
				local def = e.Attack
				s.Attack = {
					Id = `A{attackCounter}`,
					Owner = s.Player,
					SourceId = s.Player.UserId,
					WeaponId = weapon.DefinitionId,
					DamageBase = weapon.DamageBase,
					DamageType = weapon.DamageType,
					Definition = def,
					Aim = aimFrom(s, e.Aim, def),
					Ledger = DamageCore.newLedger(),
					StartedAt = now,
					LastProgress = 0,
					Delivering = false,
					Revision = s.Revision,
				}
				liveAttacks += 1
				broadcast("Combat_StateChanged", {
					Kind = "Accepted",
					RequestId = e.RequestId,
					AttackInstanceId = s.Attack.Id,
					SourceId = s.Player.UserId,
					WeaponId = weapon.DefinitionId,
					AttackId = def.Id,
					ServerNow = workspace:GetServerTimeNow(),
				})
				emit("AttackStarted", {
					AttackInstanceId = s.Attack.Id,
					SourceId = s.Player.UserId,
					AttackId = def.Id,
				})
				ensureRunning()
			end
		elseif e.Kind == "ActiveOpened" then
			local attack = s.Attack
			if attack then
				if e.Attack.Timeline.LandingWaitSeconds then
					attack.StartedAt = s.State.StartedAt
				end
				local kind = attack.Definition.Delivery.Kind
				if kind == "PROJECTILE" then
					local root = rootOf(s.Player)
					if root then
						launchProjectile(attack, root)
					end
				else
					local root = rootOf(s.Player)
					if root then
						local x, z =
							CombatCore.strikeFacing(attack.Definition, xyz(root.CFrame.LookVector))
						if x and z then
							attack.Aim = Vector3.new(x, 0, z)
						end
					end
					attack.Delivering = true
					attack.LastProgress = 0
				end
			end
		elseif e.Kind == "ActiveClosed" then
			local attack = s.Attack
			if attack then
				attack.CloseAfterTick = true
			end
		elseif e.Kind == "AttackEnded" then
			-- A completed active window delivers its final slice. An attack ended
			-- EARLY (cancelled, retired) delivers only what it had actually
			-- swept so far: never the part it did not perform.
			local attack = s.Attack
			if attack and attack.Delivering then
				local through = 1
				if not attack.CloseAfterTick and e.Reason ~= "COMPLETED" then
					through = HitDeliveryCore.progress(attack.Definition, now - attack.StartedAt)
				end
				deliverMelee(s, attack, through)
				attack.Delivering = false
			end
			endAttack(s, e.Reason)
		end
	end
end

-- A press can arrive before the character's jump replicates. The floor at
-- takeoff cannot count as a landing. Observe flight on the server first.
local function atLanding(s: Session, now: number): boolean
	local attack = s.Attack
	if not attack or s.State.ActiveOpened then
		return false
	end
	local tl = attack.Definition.Timeline
	if
		not tl.LandingWaitSeconds
		or (attack.SawAir and now - s.State.StartedAt < tl.StartupSeconds)
	then
		return false
	end
	local root, humanoid = rootOf(s.Player)
	if not root or not humanoid then
		return false
	end
	local rise, tolerance = root.AssemblyLinearVelocity.Y, GameConfig.Combat.LandingRiseTolerance
	if rise > tolerance then
		attack.SawAir = true
		return false
	end
	-- A fall that has stopped is a landing even where this server has no floor
	-- to find: the open world's ground is built on each player's computer.
	if rise < -tolerance then
		attack.Fell = true
	elseif attack.Fell then
		return true
	end
	if not attack.FloorParams then
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { root.Parent :: Instance }
		params.RespectCanCollide = true
		attack.FloorParams = params
	end
	local distance = humanoid.HipHeight + GameConfig.Locomotion.GroundSearchDistance
	local floor = workspace:Raycast(root.Position, -Vector3.yAxis * distance, attack.FloorParams)
	if not floor or floor.Normal.Y <= 0 then
		attack.SawAir = true
		return false
	end
	return attack.SawAir == true
end

local function stepSession(s: Session, now: number)
	local ctx = {
		Mode = s.Mode,
		TrySpend = SPEND_FREE,
		Grounded = atLanding(s, now),
	}
	local state, effects = CombatCore.step(
		s.State,
		s.Weapon and s.Weapon.Moveset or { Attacks = {}, Entry = {} },
		now,
		GameConfig.Combat,
		ctx
	)
	s.State = state
	handleEffects(s, effects, now)
	local attack = s.Attack
	if attack and attack.Delivering then
		local progress = HitDeliveryCore.progress(attack.Definition, now - state.StartedAt)
		deliverMelee(s, attack, progress)
		if attack.CloseAfterTick then
			attack.Delivering = false
		end
	end
end

local function stepProjectiles(dt: number)
	for id, p in projectiles do
		local owner = Players:GetPlayerByUserId(p.OwnerUserId)
		local session = sessions[p.OwnerUserId]
		if not owner or not session then
			endProjectile(id, "OWNER_LEFT", nil)
			continue
		end
		local sx, sy, sz, used, expires = HitDeliveryCore.projectileSegment(p, dt)
		local segLength = math.sqrt(sx * sx + sy * sy + sz * sz)
		local from = Vector3.new(p.X, p.Y, p.Z)
		-- The nearest target along the segment...
		local bestFraction, bestId = math.huge, nil
		for tid, t in targets do
			if not DamageCore.alreadyHit(p.Attack.Ledger, tid) then
				local f = HitDeliveryCore.segmentTargetFraction(
					p.X,
					p.Y,
					p.Z,
					sx,
					sy,
					sz,
					p.Radius,
					targetShape(t)
				)
				if f and f < bestFraction then
					bestFraction, bestId = f, tid
				end
			end
		end
		-- ...against the nearest wall: whichever is closer wins.
		local wallFraction = math.huge
		if segLength > 1e-6 then
			local ignore = ignoreList(session)
			local params = RaycastParams.new()
			params.FilterType = Enum.RaycastFilterType.Exclude
			params.FilterDescendantsInstances = ignore
			params.IgnoreWater = true
			local hit = workspace:Raycast(from, Vector3.new(sx, sy, sz), params)
			if hit then
				wallFraction = (hit.Position - from).Magnitude / segLength
			end
		end
		if bestId and bestFraction <= wallFraction then
			local hitPos = from + Vector3.new(sx, sy, sz) * bestFraction
			commitHit(p.Attack, bestId, hitPos, Vector3.new(p.DX, p.DY, p.DZ))
			if not p.Pierce then
				endProjectile(id, "HIT", hitPos)
				continue
			end
		end
		if wallFraction <= 1 then
			endProjectile(id, "BLOCKED", from + Vector3.new(sx, sy, sz) * wallFraction)
			continue
		end
		projectiles[id] = HitDeliveryCore.advanceProjectile(p, sx, sy, sz, used, 1)
		if expires then
			endProjectile(id, "EXPIRED", nil)
		end
	end
end

tick = function(dt: number)
	local now = os.clock()
	for _, s in sessions do
		if s.Attack or CombatCore.isBusy(s.State) or s.State.Buffered then
			stepSession(s, now)
		end
	end
	if liveProjectiles > 0 then
		stepProjectiles(dt)
	end
	stopIfIdle()
end

-- === retiring ===============================================================

--- Ends the player's attack, buffer and every projectile it owns. Used on
--- swap, unequip, death, respawn and leaving.
local function retire(s: Session, reason: string)
	local state = CombatCore.cancel(s.State, reason)
	s.State = state
	if s.Attack then
		endAttack(s, reason)
	end
	for id, p in projectiles do
		if p.OwnerUserId == s.Player.UserId then
			endProjectile(id, reason, nil)
		end
	end
	stopIfIdle()
end

-- === requests ===============================================================

local function isFinite(n: number): boolean
	return n == n and n > -math.huge and n < math.huge
end

local function validAim(aim: any): Vector3?
	if typeof(aim) ~= "Vector3" then
		return nil
	end
	if not (isFinite(aim.X) and isFinite(aim.Y) and isFinite(aim.Z)) then
		return nil
	end
	if aim.Magnitude < 0.01 then
		return nil
	end
	return aim.Unit
end

local equipment: any = nil -- the injected EquipmentSystem (init)

local function onRequestAttack(player: Player, payload: any)
	if type(payload) ~= "table" then
		return
	end
	local requestId, input, aim, mode =
		payload.RequestId, payload.Input, validAim(payload.Aim), payload.Mode
	if type(requestId) ~= "number" or requestId % 1 ~= 0 or requestId < 0 or requestId > 2 ^ 31 then
		return
	end
	if input ~= "LIGHT" and input ~= "HEAVY" then
		return
	end
	if mode ~= "GROUND" and mode ~= "AIR" and mode ~= "AIR_RUN" then
		return
	end
	local s = sessionFor(player)
	if not takeToken(s) then
		sendTo(
			player,
			"Combat_StateChanged",
			{ Kind = "Rejected", RequestId = requestId, Reason = "rate" }
		)
		return
	end
	local function reject(reason: string)
		sendTo(
			player,
			"Combat_StateChanged",
			{ Kind = "Rejected", RequestId = requestId, Reason = reason }
		)
	end
	if not aim then
		return reject("aim")
	end
	local root = rootOf(player)
	local weapon = s.Weapon
	if not root or not weapon then
		return reject(if weapon then "dead" else "unarmed")
	end
	if equipment ~= nil and equipment.isSheathed ~= nil and equipment.isSheathed(player) then
		return reject("sheathed") -- §7.10: the client draws first, then attacks
	end
	-- The aim may differ from the body's facing only so far (a lock-on target
	-- behind you is the extreme case); not at all from nothing.
	local look = root.CFrame.LookVector
	local flatAim = Vector3.new(aim.X, 0, aim.Z)
	local flatLook = Vector3.new(look.X, 0, look.Z)
	if flatAim.Magnitude > 0.05 and flatLook.Magnitude > 0.05 then
		local cosine = math.clamp(flatAim.Unit:Dot(flatLook.Unit), -1, 1)
		if math.deg(math.acos(cosine)) > GameConfig.Combat.MaxAimDeviationDegrees then
			return reject("aim")
		end
	end
	s.Mode = mode
	local now = os.clock()
	local req = {
		RequestId = requestId,
		Input = input,
		Aim = aim,
		EquipmentRevision = s.Revision,
	}
	local ctx = { Mode = mode, TrySpend = SPEND_FREE }
	local state, result, effects =
		CombatCore.request(s.State, weapon.Moveset, req, now, GameConfig.Combat, ctx)
	if not result.ok then
		return reject(result.err)
	end
	s.State = state
	handleEffects(s, effects, now)
	ensureRunning()
end

local function onRequestDodge(player: Player, payload: any)
	if type(payload) ~= "table" then
		return
	end
	local requestId, action = payload.RequestId, payload.Action
	if type(requestId) ~= "number" or type(action) ~= "string" then
		return
	end
	if
		action ~= "ROLL"
		and action ~= "BACKSTEP"
		and action ~= "AIRDASH"
		and action ~= "JUMP"
		and action ~= "SPRINT"
	then
		return
	end
	local s = sessionFor(player)
	if not takeToken(s) then
		return
	end
	local weapon = s.Weapon
	-- A notice only ever ends the CURRENT attack, and only when its own cancel
	-- window allows it: a delayed notice cannot touch a successor or a new body.
	if not weapon or s.State.RequestId ~= requestId then
		return
	end
	-- Jitter tolerance widens both edges of the window; it never shifts it.
	local now = os.clock()
	local tolerance = GameConfig.Combat.CancelToleranceSeconds
	if CombatCore.canCancel(s.State, weapon.Moveset, action, now, tolerance) then
		local state, effects = CombatCore.cancel(s.State, "CANCELLED")
		s.State = state
		handleEffects(s, effects, os.clock())
		stopIfIdle()
	end
end

-- === public =================================================================

--- Is this player mid-attack? (Equipment asks, so a swap is refused.)
function CombatSystem.isAttacking(player: Player): boolean
	local s = sessions[player.UserId]
	return s ~= nil and (s.Attack ~= nil or CombatCore.isBusy(s.State))
end

--- `equipmentSystem` is injected: equipment changes retire combat state here.
function CombatSystem.init(equipmentSystem: any): ()
	equipment = equipmentSystem
	equipmentSystem.setBusyProbe(CombatSystem.isAttacking)
	equipmentSystem.onChanged(
		function(player: Player, snapshot: any, _previous: any, reason: string)
			local s = sessionFor(player)
			retire(s, "RETIRED")
			s.Weapon = snapshot.Weapon
			s.Revision = snapshot.Revision
			s.State = CombatCore.newState(snapshot.Revision)
			if reason == "PLAYER_REMOVED" then
				sessions[player.UserId] = nil
			end
		end
	)
	Net.get("Combat_RequestAttack").OnServerEvent:Connect(onRequestAttack)
	Net.get("Combat_RequestDodge").OnServerEvent:Connect(onRequestDodge)
	Players.PlayerRemoving:Connect(function(player)
		local s = sessions[player.UserId]
		if s then
			retire(s, "PLAYER_REMOVED")
			sessions[player.UserId] = nil
		end
	end)
end

return CombatSystem
