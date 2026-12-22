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

--- The id of a definition's DEFAULT grip (top-level Grip/StanceId/Moveset).
--- A definition that does not name one is a one-hand weapon.
function EquipmentCore.defaultGripId(definition: any): string
	return definition.GripId or "ONE"
end

--- Every grip a definition supports, the default first, then the alternates
--- in name order. A weapon without AltGrips has exactly one (no toggle).
function EquipmentCore.supportedGrips(definition: any): { string }
	local out = { EquipmentCore.defaultGripId(definition) }
	if type(definition.AltGrips) == "table" then
		local alts = {}
		for id in definition.AltGrips do
			table.insert(alts, id)
		end
		table.sort(alts)
		for _, id in alts do
			table.insert(out, id)
		end
	end
	return out
end

--- What a grip carries: { GripId, StanceId, Moveset, Grip }, or nil when the
--- definition has no such grip. nil or the default id gives the top-level
--- fields; an alternate gives its own StanceId and Moveset, and its own Grip
--- when it has one (else it inherits the default's).
function EquipmentCore.gripData(definition: any, gripId: string?): any?
	local default = EquipmentCore.defaultGripId(definition)
	if gripId == nil or gripId == default then
		return {
			GripId = default,
			StanceId = definition.StanceId,
			Moveset = definition.Moveset,
			Grip = definition.Grip,
		}
	end
	local alt = if type(definition.AltGrips) == "table" then definition.AltGrips[gripId] else nil
	if alt == nil then
		return nil
	end
	return {
		GripId = gripId,
		StanceId = alt.StanceId,
		Moveset = alt.Moveset,
		Grip = alt.Grip or definition.Grip,
	}
end

--- Builds the ResolvedWeapon for a definition id at `revision`, in grip
--- `gripId` (nil = the definition's default grip).
function EquipmentCore.resolveWeapon(
	definitionId: string,
	definitions: { [string]: any },
	stances: { [string]: any },
	revision: number,
	gripId: string?
): any
	local definition = definitions[definitionId]
	if definition == nil then
		return Result.err(`unknown weapon {tostring(definitionId)}`)
	end
	local data = EquipmentCore.gripData(definition, gripId)
	if data == nil then
		return Result.err(`weapon {definitionId} has no grip {tostring(gripId)}`)
	end
	local stance = stances[data.StanceId]
	if stance == nil then
		return Result.err(`weapon {definitionId} names unknown stance {tostring(data.StanceId)}`)
	end
	return Result.ok({
		DefinitionId = definitionId,
		Definition = definition,
		GripId = data.GripId,
		SupportedGrips = EquipmentCore.supportedGrips(definition),
		Grip = data.Grip,
		Stance = stance,
		Moveset = data.Moveset,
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

--- May this character switch to `gripId` now? `ctx` = { Alive, Attacking,
--- AllowSwapDuringAttack }. Selecting the grip already held is allowed (and
--- changes nothing: the caller must not bump the revision for it).
function EquipmentCore.canSetGrip(state: any, gripId: string, ctx: any): any
	local weapon = state.Weapon
	if weapon == nil then
		return Result.err("unarmed")
	end
	if type(gripId) ~= "string" or table.find(weapon.SupportedGrips, gripId) == nil then
		return Result.err(`{weapon.DefinitionId} does not support grip {tostring(gripId)}`)
	end
	if not ctx.Alive then
		return Result.err("not alive")
	end
	if gripId == weapon.GripId then
		return Result.ok(true)
	end
	if ctx.Attacking and not ctx.AllowSwapDuringAttack then
		return Result.err("busy attacking")
	end
	return Result.ok(true)
end

--- The state after a grip change: the same weapon re-resolved in the new grip
--- (it carries the new revision, so every grip change advances it).
function EquipmentCore.setGrip(_state: any, resolved: any): any
	return { Weapon = resolved, Revision = resolved.Revision }
end

--- "Grip = { Offset = {...}, Rotation = {...} }" as paste-ready weapon-file text.
function EquipmentCore.formatGrip(grip: any): string
	local function num(n: number): string
		local r = math.round(n * 1000) / 1000
		if r == 0 then
			r = 0
		end
		return tostring(r)
	end
	local function vec(v: any): string
		return `\{ X = {num(v.X)}, Y = {num(v.Y)}, Z = {num(v.Z)} }`
	end
	return `Grip = \{ Offset = {vec(grip.Offset)}, Rotation = {vec(grip.Rotation)} },`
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
