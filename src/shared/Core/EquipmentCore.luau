--!strict
-- EQUIPMENT RULES: which weapon a character holds, and the ONE place a
-- weapon's effective numbers are resolved. Pure: no instances, no remotes.
--
-- WeaponDefinition is authored content (Content/Weapons). What combat and
-- stance ever see is the ResolvedWeapon this file builds from it. A future
-- OwnedWeaponInstance (a player's own persistent weapon: Uid, ItemId,
-- rolled attributes) resolves into the SAME shape, and so will Fate's
-- modifiers: they plug in at `resolveWeapon`, never into CombatCore.
--
-- Where the weapon CAME FROM is not this file's business, nor combat's.
-- A developer command, an inventory slot, a loot reward and a starting
-- loadout all end at the same server call (EquipmentSystem.equipWeapon).

local Result = require(script.Parent.Result)

local EquipmentCore = {}

--- No weapon held, revision 0. Every equip/unequip/swap bumps the revision;
--- anything asynchronous (a buffered request, a projectile, a hit callback)
--- checks it and refuses to act for a weapon that is no longer held.
function EquipmentCore.newState(): any
	return { Weapon = nil, Revision = 0 }
end

function EquipmentCore.nextRevision(state: any): number
	return state.Revision + 1
end

--- Builds the ResolvedWeapon for a definition id at `revision`.
function EquipmentCore.resolveWeapon(
	definitionId: string,
	definitions: { [string]: any },
	stances: { [string]: any },
	revision: number
): any
	local definition = definitions[definitionId]
	if definition == nil then
		return Result.err(`unknown weapon {tostring(definitionId)}`)
	end
	local stance = stances[definition.StanceId]
	if stance == nil then
		return Result.err(
			`weapon {definitionId} names unknown stance {tostring(definition.StanceId)}`
		)
	end
	return Result.ok({
		DefinitionId = definitionId,
		Definition = definition,
		Stance = stance,
		Moveset = definition.Moveset,
		-- THE effective-stat resolution point (docs/COMBAT_FOUNDATION.md §2):
		-- persistent attributes and Fate modifiers will adjust these here.
		DamageBase = definition.DamageProfile.Base,
		DamageType = definition.DamageProfile.Type,
		Revision = revision,
	})
end

--- May this character equip `definitionId` now? `ctx` = { Alive = boolean,
--- Attacking = boolean, AllowSwapDuringAttack = boolean }.
function EquipmentCore.canEquip(
	_state: any,
	definitionId: string,
	definitions: { [string]: any },
	ctx: any
): any
	if definitions[definitionId] == nil then
		return Result.err(`unknown weapon {tostring(definitionId)}`)
	end
	if not ctx.Alive then
		return Result.err("not alive")
	end
	if ctx.Attacking and not ctx.AllowSwapDuringAttack then
		return Result.err("busy attacking")
	end
	return Result.ok(true)
end

--- The state after equipping `resolved` (it carries the new revision).
function EquipmentCore.equip(_state: any, resolved: any): any
	return { Weapon = resolved, Revision = resolved.Revision }
end

--- The state after unequipping. The revision still advances.
function EquipmentCore.unequip(state: any): any
	return { Weapon = nil, Revision = state.Revision + 1 }
end

--- A read-only copy for callers: they never get the live table.
function EquipmentCore.snapshot(state: any): any
	return table.freeze({ Weapon = state.Weapon, Revision = state.Revision })
end

return EquipmentCore
