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
-- GRIPS. A weapon may carry an alternate grip (one hand <-> two hands) with
-- its own stance and moveset. The grip is server-authoritative equipment
-- state: the client asks (Equipment_RequestGrip) and this file decides, bumps
-- the revision (so combat retires the old attack exactly like a swap) and
-- moves the SAME Motor6D to the new grip frame.
--
-- WHAT REPLICATES. Three Player attributes -- the weapon's definition id (nil =
-- unarmed), the active grip id, and the equipment REVISION (always last, so a
-- client that reacts to the revision already sees the grip) -- so a late joiner or a new character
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
local Net = require(Root.Core.Net)
local Result = require(Root.Core.Result)
local Weapons = require(Root.Content.Weapons)
local Stances = require(Root.Content.Animations.Stances)

local EquipmentSystem = {}

type Entry = {
	State: any,
	Character: Model?,
	Model: Model?,
	-- /griptune overrides, by "<weapon>/<grip>": session-only, never content.
	GripTune: { [string]: any },
	LastGripRequestAt: number,
}

local entries: { [number]: Entry } = {}
local listeners: { (Player, any, any, string) -> () } = {}
local busyProbe: ((Player) -> boolean)? = nil

local function entryFor(player: Player): Entry
	local entry = entries[player.UserId]
	if not entry then
		entry = {
			State = EquipmentCore.newState(),
			Character = nil,
			Model = nil,
			GripTune = {},
			LastGripRequestAt = -math.huge,
		}
		entries[player.UserId] = entry
	end
	return entry :: Entry
end

local function publish(player: Player, state: any)
	local cfg = GameConfig.Combat
	local weapon = state.Weapon
	player:SetAttribute(cfg.EquippedWeaponAttribute, if weapon then weapon.DefinitionId else nil)
	player:SetAttribute(cfg.EquippedWeaponGripAttribute, if weapon then weapon.GripId else nil)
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

local function tuneKey(weapon: any): string
	return `{weapon.DefinitionId}/{weapon.GripId}`
end

--- The grip in force: a /griptune override for this weapon and grip, else content.
local function effectiveGrip(entry: Entry, weapon: any): any
	return entry.GripTune[tuneKey(weapon)] or weapon.Grip
end

--- Grip semantics (docs/COMBAT_FOUNDATION.md section 2). The weapon root part W
--- satisfies  W = A * R * T(-g)  with A = hand * RightGripAttachment, R = the
--- weapon frame's rotation relative to the attachment frame (Grip.Rotation, in
--- degrees) and g = Grip.Offset, the WEAPON-LOCAL point that sits in the fist.
--- The Motor6D puts Part1 at Part0 * C0 * C1:Inverse(), so C0 is the
--- attachment (set once at build) and C1 = T(g) * R:Inverse() (set here).
local function applyGrip(joint: Motor6D, grip: any)
	joint.C1 = CFrame.new(grip.Offset.X, grip.Offset.Y, grip.Offset.Z)
		* degrees(grip.Rotation):Inverse()
end

--- Builds the placeholder/fixture model as data-driven parts welded to its
--- root. A missing hand fails the equip rather than leaving a floating weapon.
local function buildModel(character: Model, definition: any, grip: any): (Model?, string?)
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

	-- The grip: hand -> root (see applyGrip for the frames).
	local attachment = hand:FindFirstChild("RightGripAttachment")
	local joint = Instance.new("Motor6D")
	joint.Name = "LuckboundGrip"
	joint.Part0 = hand
	joint.Part1 = rootPart
	joint.C0 = if attachment and attachment:IsA("Attachment")
		then attachment.CFrame
		else CFrame.identity
	applyGrip(joint, grip)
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
		local built, err = buildModel(character, resolved.value.Definition, resolved.value.Grip)
		if not built then
			return Result.err(err or "could not build the weapon")
		end
		newModel = built
	end

	destroyModel(entry)
	entry.Model = newModel
	entry.Character = character
	entry.GripTune = {}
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
	entry.GripTune = {}
	entry.State = EquipmentCore.unequip(entry.State)
	publish(player, entry.State)
	local snapshot = snapshotOf(entry)
	fire(player, snapshot, previous, "UNEQUIPPED")
	return Result.ok(snapshot)
end

--- May this player switch to `gripId` now? (Result<true>)
function EquipmentSystem.canSetGrip(player: Player, gripId: string): any
	local entry = entryFor(player)
	local character = aliveCharacter(player)
	return EquipmentCore.canSetGrip(entry.State, gripId, {
		Alive = character ~= nil,
		Attacking = busyProbe ~= nil and busyProbe(player),
		AllowSwapDuringAttack = GameConfig.Combat.SwapDuringAttack,
	})
end

local function gripJoint(entry: Entry): Motor6D?
	local root = if entry.Model then entry.Model.PrimaryPart else nil
	local joint = if root then root:FindFirstChild("LuckboundGrip") else nil
	return if joint and joint:IsA("Motor6D") then joint else nil
end

--- THE grip call: switch the held weapon to `gripId` (a member of its
--- SupportedGrips). Every real change bumps the revision and tells listeners
--- (reason GRIP_CHANGED), so combat retires the old attack; the same grip is
--- an OK no-op. Returns Result<snapshot>.
function EquipmentSystem.setGrip(player: Player, gripId: string): any
	local can = EquipmentSystem.canSetGrip(player, gripId)
	if not can.ok then
		return can
	end
	local entry = entryFor(player)
	local weapon = entry.State.Weapon
	if weapon.GripId == gripId then
		return Result.ok(snapshotOf(entry))
	end
	local resolved = EquipmentCore.resolveWeapon(
		weapon.DefinitionId,
		Weapons,
		Stances,
		EquipmentCore.nextRevision(entry.State),
		gripId
	)
	if not resolved.ok then
		return resolved
	end
	local previous = snapshotOf(entry)
	local joint = gripJoint(entry)
	if joint then
		applyGrip(joint, effectiveGrip(entry, resolved.value))
	end
	entry.State = EquipmentCore.setGrip(entry.State, resolved.value)
	publish(player, entry.State)
	local snapshot = snapshotOf(entry)
	fire(player, snapshot, previous, "GRIP_CHANGED")
	return Result.ok(snapshot)
end

--- DEV (/griptune): override the active grip's Rotation (degrees) and/or Offset
--- for this player only, live; content tables are never touched. With neither,
--- reports the grip in force. Returns Result<{Grip, WeaponId, GripId}>.
function EquipmentSystem.tuneGrip(player: Player, rotation: any?, offset: any?): any
	local entry = entryFor(player)
	local weapon = entry.State.Weapon
	if weapon == nil then
		return Result.err("unarmed")
	end
	local current = effectiveGrip(entry, weapon)
	if rotation ~= nil or offset ~= nil then
		current = {
			Offset = offset or current.Offset,
			Rotation = rotation or current.Rotation,
		}
		entry.GripTune[tuneKey(weapon)] = current
		local joint = gripJoint(entry)
		if joint then
			applyGrip(joint, current)
		end
	end
	return Result.ok({ Grip = current, WeaponId = weapon.DefinitionId, GripId = weapon.GripId })
end

--- Equipment_RequestGrip { Grip = "ONE"|"TWO" }: exact shape, a known grip id,
--- a per-player cooldown; whether this weapon supports it and whether the
--- player may switch now are EquipmentCore's rules. Silent on refusal: the
--- client learns the result from the replicated attributes.
local function onRequestGrip(player: Player, payload: any)
	if type(payload) ~= "table" then
		return
	end
	local count = 0
	for _ in payload do
		count += 1
	end
	local gripId = payload.Grip
	if count ~= 1 or type(gripId) ~= "string" then
		return
	end
	if table.find(GameConfig.Combat.GripIds, gripId) == nil then
		return
	end
	local entry = entryFor(player)
	local now = os.clock()
	if now - entry.LastGripRequestAt < GameConfig.Combat.GripSwitchCooldownSeconds then
		return
	end
	entry.LastGripRequestAt = now
	EquipmentSystem.setGrip(player, gripId)
end

--- The current equipped snapshot { Weapon: ResolvedWeapon?, Revision }. Never
--- the live table. Always present (Weapon is nil when unarmed).
function EquipmentSystem.getEquippedWeapon(player: Player): any
	return snapshotOf(entryFor(player))
end

--- Subscribe to equipment changes: fn(player, snapshot, previousSnapshot,
--- reason) with reason EQUIPPED | UNEQUIPPED | GRIP_CHANGED | CHARACTER_ADDED |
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
		local model, err = buildModel(character, weapon.Definition, effectiveGrip(entry, weapon))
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
	Net.get("Equipment_RequestGrip").OnServerEvent:Connect(onRequestGrip)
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
