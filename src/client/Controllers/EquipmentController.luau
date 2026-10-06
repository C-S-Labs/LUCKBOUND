--!strict
-- EQUIPMENT, CLIENT SIDE: what the local player holds, as the server says.
--
-- The server owns equipment (EquipmentSystem). It publishes the held
-- weapon's definition id and the equipment revision as Player attributes; this
-- controller READS them (so a late join, a respawn and a swap all land the
-- same way), resolves the authored definition and stance from content, and
-- hands the stance to CharacterAnimator. It never decides what is held.
--
-- It carries no combat and no movement: the stance is presentation, and
-- CombatController consumes `current()` for the moveset. Where the weapon
-- came from is invisible here, by design (docs/COMBAT_FOUNDATION.md §8).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig)
local Weapons = require(Root.Content.Weapons)
local Stances = require(Root.Content.Animations.Stances)
local CharacterAnimator = require(script.Parent.CharacterAnimator)

local EquipmentController = {}

local player = Players.LocalPlayer

type Current = {
	WeaponId: string?,
	Revision: number,
	Definition: any?,
	Stance: any?,
	Moveset: any?,
}

local state: Current =
	{ WeaponId = nil, Revision = 0, Definition = nil, Stance = nil, Moveset = nil }
local listeners: { (Current, Current) -> () } = {}

local function read(): Current
	local cfg = GameConfig.Combat
	local id = player:GetAttribute(cfg.EquippedWeaponAttribute)
	local revision = player:GetAttribute(cfg.EquipmentRevisionAttribute)
	local definition = if type(id) == "string" then Weapons[id] else nil
	return {
		WeaponId = if definition then id else nil,
		Revision = if type(revision) == "number" then revision else 0,
		Definition = definition,
		Stance = if definition then Stances[definition.StanceId] else nil,
		Moveset = if definition then definition.Moveset else nil,
	}
end

local function apply()
	local previous = state
	local nextState = read()
	if nextState.WeaponId == previous.WeaponId and nextState.Revision == previous.Revision then
		return
	end
	state = nextState
	if nextState.WeaponId ~= previous.WeaponId or nextState.Revision ~= previous.Revision then
		if nextState.Stance == nil then
			-- Unarmed: an Unequip clip (if the old stance has one), then the baseline.
			CharacterAnimator.playEquipmentAction("Unequip")
			CharacterAnimator.setStance(nil)
		else
			CharacterAnimator.setStance(nextState.Stance)
			CharacterAnimator.playEquipmentAction("Equip")
		end
	end
	for _, fn in listeners do
		local ok, err = pcall(fn, nextState, previous)
		if not ok then
			warn(`[EquipmentController] listener failed: {err}`)
		end
	end
end

--- The held weapon as the server last said: { WeaponId, Revision, Definition,
--- Stance, Moveset }; WeaponId is nil when unarmed. Treat as read-only.
function EquipmentController.current(): Current
	return state
end

--- fn(newCurrent, previousCurrent) on every change (equip, swap, unequip).
function EquipmentController.onChanged(fn: (Current, Current) -> ()): ()
	table.insert(listeners, fn)
end

function EquipmentController.init(): ()
	local cfg = GameConfig.Combat
	player:GetAttributeChangedSignal(cfg.EquippedWeaponAttribute):Connect(apply)
	player:GetAttributeChangedSignal(cfg.EquipmentRevisionAttribute):Connect(apply)
	apply()
end

return EquipmentController
