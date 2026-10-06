--!strict
-- EQUIPMENT: which weapon each character holds, and its model.
--
-- THE ONE EQUIP PATH. `equipWeapon(player, definitionId)` is the whole
-- contract. A developer command, a future inventory slot, a loot reward and a
-- starting loadout all end here, and combat never learns which one it was
-- (docs/COMBAT_FOUNDATION.md §8). Nothing in this file knows how a weapon was
-- obtained or what it does when swung.
--
-- STATE is per player, server-owned, SESSION ONLY: nothing weapon-related is
-- saved (build spec §7.9). It survives a respawn on the same server (the model
-- is re-mounted); a rejoin or a teleport to another server starts unarmed.
--
-- WHAT REPLICATES. Two Player attributes -- the weapon's definition id (nil =
-- unarmed) and the equipment REVISION -- so a late joiner or a new character
-- reads current state and never depends on a broadcast it missed. The weapon
-- MODEL is a server-created child of the character, so everyone sees it.
-- Clients apply the stance from the attribute (EquipmentController).
--
-- SWAP CLEANUP. Every change bumps the revision and tells listeners, so
-- combat retires the old weapon's attack, buffer, hit ledgers and projectiles
-- in the same call; the old model and grip are destroyed; the new state is
-- committed last. Failure before commit keeps the old weapon.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local EquipmentCore = require(Root.Core.EquipmentCore)
local GameConfig = require(Root.Core.GameConfig)
local Result = require(Root.Core.Result)
local Weapons = require(Root.Content.Weapons)
local Stances = require(Root.Content.Animations.Stances)

local EquipmentSystem = {}

type Entry = {
	State: any,
	Character: Model?,
	Model: Model?,
}

local entries: { [number]: Entry } = {}
local listeners: { (Player, any, any, string) -> () } = {}
local busyProbe: ((Player) -> boolean)? = nil

local function entryFor(player: Player): Entry
	local entry = entries[player.UserId]
	if not entry then
		entry = { State = EquipmentCore.newState(), Character = nil, Model = nil }
		entries[player.UserId] = entry
	end
	return entry :: Entry
end

local function publish(player: Player, state: any)
	local cfg = GameConfig.Combat
	local weapon = state.Weapon
	player:SetAttribute(cfg.EquippedWeaponAttribute, if weapon then weapon.DefinitionId else nil)
	player:SetAttribute(cfg.EquipmentRevisionAttribute, state.Revision)
end

local function fire(player: Player, snapshot: any, previous: any, reason: string)
	for _, listener in listeners do
		local ok, err = pcall(listener, player, snapshot, previous, reason)
		if not ok then
			warn(`[EquipmentSystem] listener failed: {err}`)
		end
	end
end

local function color(c: any): Color3
	return Color3.new(c.R, c.G, c.B)
end

local function degrees(r: any): CFrame
	return CFrame.Angles(math.rad(r.X or 0), math.rad(r.Y or 0), math.rad(r.Z or 0))
end

--- Builds the placeholder/fixture model as data-driven parts welded to its
--- root. A missing hand fails the equip rather than leaving a floating weapon.
local function buildModel(character: Model, definition: any): (Model?, string?)
	local hand = character:FindFirstChild(GameConfig.Combat.GripHandPartName)
	if not hand or not hand:IsA("BasePart") then
		return nil, `character has no {GameConfig.Combat.GripHandPartName} (R15 required)`
	end
	local model = Instance.new("Model")
	model.Name = GameConfig.Combat.WeaponModelName
	model:SetAttribute("WeaponId", definition.Id)

	local rootPart: BasePart? = nil
	local built: { [string]: BasePart } = {}
	for _, spec in definition.Model.Parts do
		local p = Instance.new("Part")
		p.Name = spec.Name
		p.Shape = if spec.Shape == "Ball" then Enum.PartType.Ball else Enum.PartType.Block
		p.Size = Vector3.new(spec.Size.X, spec.Size.Y, spec.Size.Z)
		p.Color = color(spec.Color)
		if spec.Material then
			local ok, material = pcall(function()
				return (Enum.Material :: any)[spec.Material]
			end)
			if ok and material then
				p.Material = material
			end
		end
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.Massless = true
		p.Anchored = false
		p.Parent = model
		built[spec.Name] = p
		if spec.Name == definition.Model.RootPartName then
			rootPart = p
		end
	end
	if not rootPart then
		model:Destroy()
		return nil, "model has no root part"
	end
	model.PrimaryPart = rootPart

	for _, spec in definition.Model.Parts do
		local p = built[spec.Name]
		if p ~= rootPart then
			local weld = Instance.new("Weld")
			weld.Name = "ModelWeld"
			weld.Part0 = rootPart
			weld.Part1 = p
			weld.C0 = CFrame.new(spec.Offset.X, spec.Offset.Y, spec.Offset.Z)
			weld.Parent = p
		end
	end

	-- The grip: hand -> root. Part1 sits at Part0 * C0 * C1:Inverse(), so C0 is
	-- the hand's grip attachment and C1 the weapon-side grip frame (data).
	local attachment = hand:FindFirstChild("RightGripAttachment")
	local joint = Instance.new("Motor6D")
	joint.Name = "LuckboundGrip"
	joint.Part0 = hand
	joint.Part1 = rootPart
	joint.C0 = if attachment and attachment:IsA("Attachment")
		then attachment.CFrame
		else CFrame.identity
	local grip = definition.Grip
	joint.C1 = (CFrame.new(grip.Offset.X, grip.Offset.Y, grip.Offset.Z) * degrees(grip.Rotation)):Inverse()
	joint.Parent = rootPart

	model.Parent = character
	return model, nil
end

local function destroyModel(entry: Entry)
	if entry.Model then
		entry.Model:Destroy()
		entry.Model = nil
	end
end

local function aliveCharacter(player: Player): (Model?, Humanoid?)
	local character = player.Character
	if not character then
		return nil, nil
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health > 0 then
		return character, humanoid
	end
	return nil, nil
end

local function snapshotOf(entry: Entry): any
	return EquipmentCore.snapshot(entry.State)
end

--- Is this equip allowed right now? (Result<true>)
function EquipmentSystem.canEquipWeapon(player: Player, definitionId: string): any
	local entry = entryFor(player)
	local character = aliveCharacter(player)
	return EquipmentCore.canEquip(entry.State, definitionId, Weapons, {
		-- No character yet is fine: the weapon mounts when it spawns.
		Alive = character ~= nil or player.Character == nil,
		Attacking = busyProbe ~= nil and busyProbe(player),
		AllowSwapDuringAttack = GameConfig.Combat.SwapDuringAttack,
	})
end

--- THE equip call. Returns Result<snapshot>. A swap cleans up the old
--- weapon first; a failure before commit keeps it.
function EquipmentSystem.equipWeapon(player: Player, definitionId: string): any
	local can = EquipmentSystem.canEquipWeapon(player, definitionId)
	if not can.ok then
		return can
	end
	local entry = entryFor(player)
	local resolved = EquipmentCore.resolveWeapon(
		definitionId,
		Weapons,
		Stances,
		EquipmentCore.nextRevision(entry.State)
	)
	if not resolved.ok then
		return resolved
	end
	local previous = snapshotOf(entry)

	-- Prepare the new model BEFORE touching the old weapon.
	local character = aliveCharacter(player)
	local newModel: Model? = nil
	if character then
		local built, err = buildModel(character, resolved.value.Definition)
		if not built then
			return Result.err(err or "could not build the weapon")
		end
		newModel = built
	end

	destroyModel(entry)
	entry.Model = newModel
	entry.Character = character
	entry.State = EquipmentCore.equip(entry.State, resolved.value)
	publish(player, entry.State)
	local snapshot = snapshotOf(entry)
	fire(player, snapshot, previous, "EQUIPPED")
	return Result.ok(snapshot)
end

--- Back to the unarmed baseline. Returns Result<snapshot>.
function EquipmentSystem.unequipWeapon(player: Player): any
	local entry = entryFor(player)
	if entry.State.Weapon == nil then
		return Result.ok(snapshotOf(entry))
	end
	if busyProbe ~= nil and busyProbe(player) and not GameConfig.Combat.SwapDuringAttack then
		return Result.err("busy attacking")
	end
	local previous = snapshotOf(entry)
	destroyModel(entry)
	entry.State = EquipmentCore.unequip(entry.State)
	publish(player, entry.State)
	local snapshot = snapshotOf(entry)
	fire(player, snapshot, previous, "UNEQUIPPED")
	return Result.ok(snapshot)
end

--- The current equipped snapshot { Weapon: ResolvedWeapon?, Revision }. Never
--- the live table. Always present (Weapon is nil when unarmed).
function EquipmentSystem.getEquippedWeapon(player: Player): any
	return snapshotOf(entryFor(player))
end

--- Subscribe to equipment changes: fn(player, snapshot, previousSnapshot,
--- reason) with reason EQUIPPED | UNEQUIPPED | CHARACTER_ADDED |
--- CHARACTER_REMOVED | PLAYER_REMOVED. CombatSystem retires attacks here.
function EquipmentSystem.onChanged(listener: (Player, any, any, string) -> ()): ()
	table.insert(listeners, listener)
end

--- CombatSystem tells equipment whether a player is mid-attack, so a swap
--- is refused (GameConfig.Combat.SwapDuringAttack) without equipment knowing
--- anything about combat.
function EquipmentSystem.setBusyProbe(probe: (Player) -> boolean): ()
	busyProbe = probe
end

local function onCharacter(player: Player, character: Model)
	local entry = entryFor(player)
	destroyModel(entry)
	entry.Character = character
	local humanoid = character:WaitForChild("Humanoid", 10)
	if entry.Character ~= character then
		return
	end
	-- A respawn keeps the selected weapon: mount it on the new body.
	local weapon = entry.State.Weapon
	if weapon then
		local model, err = buildModel(character, weapon.Definition)
		if model then
			entry.Model = model
		else
			warn(`[EquipmentSystem] could not mount {weapon.DefinitionId} on {player.Name}: {err}`)
		end
	end
	local previous = snapshotOf(entry)
	fire(player, previous, previous, "CHARACTER_ADDED")
	if humanoid and humanoid:IsA("Humanoid") then
		humanoid.Died:Connect(function()
			if entry.Character == character then
				destroyModel(entry)
				fire(player, snapshotOf(entry), snapshotOf(entry), "CHARACTER_REMOVED")
			end
		end)
	end
end

local function track(player: Player)
	entryFor(player)
	publish(player, entries[player.UserId].State)
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	player.CharacterRemoving:Connect(function(character)
		local entry = entries[player.UserId]
		if entry and entry.Character == character then
			destroyModel(entry)
			entry.Character = nil
			fire(player, snapshotOf(entry), snapshotOf(entry), "CHARACTER_REMOVED")
		end
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

function EquipmentSystem.init(): ()
	Players.PlayerAdded:Connect(track)
	Players.PlayerRemoving:Connect(function(player)
		local entry = entries[player.UserId]
		if entry then
			destroyModel(entry)
			fire(player, snapshotOf(entry), snapshotOf(entry), "PLAYER_REMOVED")
		end
		entries[player.UserId] = nil
	end)
	for _, player in Players:GetPlayers() do
		track(player)
	end
end

return EquipmentSystem
