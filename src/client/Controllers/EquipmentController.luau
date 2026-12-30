--!strict
-- EQUIPMENT, CLIENT SIDE: what the local player holds, as the server says.
--
-- The server owns equipment (EquipmentSystem). It publishes the held
-- weapon's definition id, the active grip id and the equipment revision as
-- Player attributes (the revision last); this controller READS them (so a late
-- join, a respawn, a swap and a grip change all land the same way), resolves
-- the authored definition and the ACTIVE GRIP's stance and moveset from
-- content, and hands the stance to CharacterAnimator. It never decides what is
-- held or how.
--
-- The grip key only ASKS (Equipment_RequestGrip carries the explicit target
-- grip); the answer is the replicated attributes. No client prediction.
--
-- It carries no combat and no movement: the stance is presentation, and
-- CombatController consumes `current()` for the moveset. Where the weapon
-- came from is invisible here, by design (docs/COMBAT_FOUNDATION.md §8).

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local EquipmentCore = require(Root.Core.EquipmentCore)
local GameConfig = require(Root.Core.GameConfig)
local Net = require(Root.Core.Net)
local InputNames = require(Root.Util.InputNames)
local Weapons = require(Root.Content.Weapons)
local Stances = require(Root.Content.Animations.Stances)
local CharacterAnimator = require(script.Parent.CharacterAnimator)

local EquipmentController = {}

local player = Players.LocalPlayer

type Current = {
	WeaponId: string?,
	Revision: number,
	Definition: any?,
	GripId: string?,
	SupportedGrips: { string },
	Stance: any?,
	Moveset: any?,
	Grip: any?,
	-- §7.10: the weapon rides its holster; the character uses the unarmed animation set.
	Sheathed: boolean,
}

local EMPTY_GRIPS: { string } = {}

local state: Current = {
	WeaponId = nil,
	Revision = 0,
	Definition = nil,
	GripId = nil,
	SupportedGrips = EMPTY_GRIPS,
	Stance = nil,
	Moveset = nil,
	Grip = nil,
	Sheathed = false,
}
local listeners: { (Current, Current) -> () } = {}
local busyProbe: (() -> boolean)? = nil
local drawReadyAt = 0

local function read(): Current
	local cfg = GameConfig.Combat
	local id = player:GetAttribute(cfg.EquippedWeaponAttribute)
	local gripAttribute = player:GetAttribute(cfg.EquippedWeaponGripAttribute)
	local revision = player:GetAttribute(cfg.EquipmentRevisionAttribute)
	local definition = if type(id) == "string" then Weapons[id] else nil
	-- An unknown or missing grip falls back to the weapon's default grip.
	local data = if definition
		then (EquipmentCore.gripData(
			definition,
			if type(gripAttribute) == "string" then gripAttribute else nil
		) or EquipmentCore.gripData(definition, nil))
		else nil
	return {
		WeaponId = if definition then id else nil,
		Revision = if type(revision) == "number" then revision else 0,
		Definition = definition,
		GripId = if data then data.GripId else nil,
		SupportedGrips = if definition
			then EquipmentCore.supportedGrips(definition)
			else EMPTY_GRIPS,
		Stance = if data then Stances[data.StanceId] else nil,
		Moveset = if data then data.Moveset else nil,
		Grip = if data then data.Grip else nil,
		Sheathed = definition ~= nil
			and player:GetAttribute(cfg.EquipmentSheathedAttribute) == true,
	}
end

local function apply()
	local previous = state
	local nextState = read()
	if
		nextState.WeaponId == previous.WeaponId
		and nextState.Revision == previous.Revision
		and nextState.Sheathed == previous.Sheathed
	then
		return
	end
	state = nextState
	if nextState.Sheathed or nextState.WeaponId ~= previous.WeaponId then
		drawReadyAt = 0
	elseif previous.Sheathed and nextState.Definition and nextState.Definition.Holster then
		-- Match the server's draw window from the replicated change. Ignore
		-- early presses instead of predicting a hit the server will refuse.
		drawReadyAt = os.clock() + nextState.Definition.Holster.DrawSeconds
	end
	local wasShown = previous.Stance ~= nil and not previous.Sheathed
	if nextState.Stance == nil or nextState.Sheathed then
		-- Unarmed or sheathed: the stance's Unequip clip (sheathing it), then the unarmed baseline.
		if wasShown then
			CharacterAnimator.playEquipmentAction("Unequip")
		end
		CharacterAnimator.setStance(nil)
	else
		CharacterAnimator.setStance(nextState.Stance)
		-- A grip change on the same weapon crossfades the carry; a newly
		-- equipped or drawn weapon plays its Equip clip.
		if nextState.WeaponId ~= previous.WeaponId or not wasShown then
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
--- GripId, SupportedGrips, Stance, Moveset, Grip } (the last three are the
--- ACTIVE grip's); WeaponId is nil when unarmed. Treat as read-only.
function EquipmentController.current(): Current
	return state
end

--- fn(newCurrent, previousCurrent) on every change (equip, swap, unequip, grip).
function EquipmentController.onChanged(fn: (Current, Current) -> ()): ()
	table.insert(listeners, fn)
end

--- CombatController registers "is an attack running or pending?": a grip
--- request is not even sent mid-attack (the server refuses it anyway).
function EquipmentController.setBusyProbe(probe: () -> boolean): ()
	busyProbe = probe
end

--- Ask the server for the OTHER supported grip. Does nothing when unarmed,
--- when the weapon has no alternate grip, or while combat reports busy.
function EquipmentController.requestOtherGrip(): ()
	if state.WeaponId == nil or #state.SupportedGrips < 2 then
		return
	end
	if busyProbe ~= nil and busyProbe() then
		return
	end
	local target: string? = nil
	for _, id in state.SupportedGrips do
		if id ~= state.GripId then
			target = id
			break
		end
	end
	if target then
		Net.get("Equipment_RequestGrip"):FireServer({ Grip = target })
	end
end

--- Ask the server to sheathe (true) or draw (false) the held weapon (§7.10). Does nothing when unarmed, when the
--- weapon has no holster, or while combat reports busy. The answer is the replicated attribute.
function EquipmentController.requestSheathed(sheathed: boolean): ()
	if state.WeaponId == nil or state.Definition == nil or state.Definition.Holster == nil then
		return
	end
	if sheathed and busyProbe ~= nil and busyProbe() then
		return
	end
	Net.get("Equipment_RequestSheath"):FireServer({ Sheathed = sheathed })
end

function EquipmentController.isDrawing(): boolean
	return os.clock() < drawReadyAt
end

function EquipmentController.init(): ()
	local cfg = GameConfig.Combat
	player:GetAttributeChangedSignal(cfg.EquippedWeaponAttribute):Connect(apply)
	player:GetAttributeChangedSignal(cfg.EquipmentSheathedAttribute):Connect(apply)
	player:GetAttributeChangedSignal(cfg.EquipmentRevisionAttribute):Connect(apply)
	apply()

	ContextActionService:BindActionAtPriority(
		"LuckboundGrip",
		function(_, inputState)
			if inputState == Enum.UserInputState.Begin then
				EquipmentController.requestOtherGrip()
			end
			return Enum.ContextActionResult.Pass
		end,
		false,
		Enum.ContextActionPriority.Medium.Value,
		table.unpack(InputNames.resolve(cfg.Inputs.GRIP))
	)
	ContextActionService:BindActionAtPriority(
		"LuckboundSheathe",
		function(_, inputState)
			if inputState == Enum.UserInputState.Begin and not state.Sheathed then
				EquipmentController.requestSheathed(true)
			end
			return Enum.ContextActionResult.Pass
		end,
		false,
		Enum.ContextActionPriority.Medium.Value,
		table.unpack(InputNames.resolve(cfg.Inputs.SHEATHE))
	)
end

return EquipmentController
