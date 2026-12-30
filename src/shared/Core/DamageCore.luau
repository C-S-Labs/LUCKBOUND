--!strict
-- THE DAMAGE BOUNDARY: one event shape, one resolver, one duplicate rule.
--
-- Weapons build a DamageEvent and hand it to a target's `receive`; targets
-- (the test dummy now, enemies and bosses later) never learn what weapon
-- or class made it, and weapons never learn what the target is. Everything
-- that could one day change a hit -- Fate, a weapon's rolled attributes --
-- passes through ONE place: the `modifiers` list in `amount`. Today it is
-- empty and the arithmetic is the identity.
--
-- DUPLICATES. A ledger belongs to one attack instance (or one projectile)
-- and remembers every target it has already hurt: one committed hit per
-- target per attack, however many ticks the swing overlaps it, whatever
-- part of the target was touched. A ledger is never reset by a frame or a
-- marker -- only the end of the attack discards it.

local DamageCore = {}

--- A fresh, empty ledger.
function DamageCore.newLedger(): any
	return { Hit = {} }
end

--- Has this attack already hurt `targetId`?
function DamageCore.alreadyHit(ledger: any, targetId: string): boolean
	return ledger.Hit[targetId] == true
end

--- Records a committed hit. Returns false if the target was already hit.
function DamageCore.recordHit(ledger: any, targetId: string): boolean
	if ledger.Hit[targetId] then
		return false
	end
	ledger.Hit[targetId] = true
	return true
end

--- THE ONE PLACE damage arithmetic lives: base x attack multiplier, then each
--- modifier { Mul = number?, Add = number? } in order. Never below zero.
function DamageCore.amount(base: number, attackMultiplier: number, modifiers: { any }?): number
	local value = base * attackMultiplier
	if modifiers then
		for _, modifier in modifiers do
			value = value * (modifier.Mul or 1) + (modifier.Add or 0)
		end
	end
	return math.max(value, 0)
end

--- Builds the event a hit hands to a target. `hit` = { Position, Direction }
--- as { X, Y, Z } tables; `modifiers` is the server-built context list.
function DamageCore.buildEvent(source: any, attack: any, hit: any, modifiers: { any }?): any
	return {
		SourceId = source.SourceId,
		AttackInstanceId = source.AttackInstanceId,
		WeaponId = source.WeaponId,
		AttackId = attack.Id,
		DeliveryKind = attack.Delivery.Kind,
		Amount = DamageCore.amount(source.DamageBase, attack.Damage, modifiers),
		DamageType = source.DamageType,
		HitPosition = hit.Position,
		Direction = hit.Direction,
		Impact = attack.Impact or { StaggerWeight = 0 },
		-- Built server-side only. Empty today; the seam Fate plugs into.
		ModifierContext = {},
	}
end

--- Applies an event to a simple health state { Health, MaxHealth,
--- Invulnerable? }. Returns (newState, receipt). The receipt is exactly what
--- every receiver reports: { Outcome, AppliedAmount, HealthRemaining, Killed }.
--- A dead or invulnerable target ignores the hit and applies no stagger.
function DamageCore.applyToHealth(state: any, event: any): (any, any)
	if state.Health <= 0 or state.Invulnerable == true then
		return state,
			{
				Outcome = "IGNORED",
				AppliedAmount = 0,
				HealthRemaining = state.Health,
				Killed = false,
			}
	end
	local applied = math.min(event.Amount, state.Health)
	local updated = table.clone(state)
	updated.Health = state.Health - applied
	local killed = updated.Health <= 0
	return updated,
		{
			Outcome = if killed then "KILLED" else "HIT",
			AppliedAmount = applied,
			HealthRemaining = updated.Health,
			Killed = killed,
		}
end

return DamageCore
