--!strict
-- Boot-time content validation. Build spec T-107.
-- The server must refuse to start on malformed content: a prototype that boots
-- with silently broken data is worse than one that does not boot.

local Constants = require(script.Parent.Parent.Core.Constants)
local EventCore = require(script.Parent.Parent.Core.EventCore)
local AmbienceCore = require(script.Parent.Parent.Core.AmbienceCore)
local PropCore = require(script.Parent.Parent.Core.PropCore)
local FixtureCore = require(script.Parent.Parent.Core.FixtureCore)
local AnimationCore = require(script.Parent.Parent.Core.AnimationCore)
local ChunkRuntimeCore = require(script.Parent.Parent.Core.ChunkRuntimeCore)
local CombatCore = require(script.Parent.Parent.Core.CombatCore)
local HitDeliveryCore = require(script.Parent.Parent.Core.HitDeliveryCore)

local Schema = {}

type FieldSpec = { kind: string, optional: boolean? }

local function field(kind: string, optional: boolean?): FieldSpec
	return { kind = kind, optional = optional }
end

local WORLD_SPEC: { [string]: FieldSpec } = {
	Id = field("string"),
	Name = field("string"),
	Rarity = field("rarity"),
	RollWeight = field("number"),
	EnabledInPhase = field("number"),
	Environment = field("table"),
	MusicId = field("string", true),
	Enemies = field("table"),
	BossId = field("string", true),
	LootTableId = field("string", true),
	-- Build spec §7.5: which pool each source rolls, and the world's vault key.
	-- Supersedes LootTableId for a world that adopts it.
	Loot = field("table", true),
	DiscoveryTableId = field("string", true),
	Modifiers = field("table"),
	ModifierOverrides = field("table", true),
	DurationSeconds = field("number"),
	MapPathLength = field("number", true),
	-- Build spec §7.7: the universal generation blueprint. Opt-in per world.
	Generation = field("table", true),
	PrebuiltMap = field("table", true),
	RecommendedPower = field("number"),
	Flavor = field("string"),
}

local function validateOne(
	definition: any,
	spec: { [string]: FieldSpec },
	label: string,
	errors: { string }
): ()
	if type(definition) ~= "table" then
		table.insert(errors, `{label}: expected a table, got {type(definition)}`)
		return
	end

	for key, rule in spec do
		local value = definition[key]

		if value == nil then
			if not rule.optional then
				table.insert(errors, `{label}: missing required field '{key}'`)
			end
			continue
		end

		if rule.kind == "rarity" then
			if type(value) ~= "string" or Constants.RARITY[value] == nil then
				table.insert(
					errors,
					`{label}: field '{key}' is not a known rarity (got {tostring(value)})`
				)
			end
		elseif type(value) ~= rule.kind then
			table.insert(errors, `{label}: field '{key}' expected {rule.kind}, got {type(value)}`)
		end
	end

	for key in definition do
		if spec[key] == nil then
			table.insert(errors, `{label}: unexpected field '{key}' -- amend the spec or remove it`)
		end
	end
end

--- Validates the world registry. Returns ok, errors.
function Schema.validateWorlds(worlds: { [string]: any }): (boolean, { string })
	local errors = {}
	local count = 0

	for key, world in worlds do
		count += 1
		validateOne(world, WORLD_SPEC, `World '{key}'`, errors)

		if type(world) == "table" then
			if world.Id ~= key then
				table.insert(
					errors,
					`World '{key}': Id field is '{tostring(world.Id)}' -- must match its registry key`
				)
			end
			if type(world.RollWeight) == "number" and world.RollWeight < 0 then
				table.insert(errors, `World '{key}': RollWeight must not be negative`)
			end
			if type(world.EnabledInPhase) == "number" and world.EnabledInPhase < 1 then
				table.insert(errors, `World '{key}': EnabledInPhase must be >= 1`)
			end
			if type(world.MapPathLength) == "number" and world.MapPathLength < 1 then
				table.insert(errors, `World '{key}': MapPathLength must be >= 1`)
			end
			if type(world.Generation) == "table" then
				for _, k in { "BranchLength", "Minibosses", "MaxSides", "Backdrop" } do
					local v = world.Generation[k]
					if v ~= nil and (type(v) ~= "number" or v < 0 or v % 1 ~= 0) then
						table.insert(
							errors,
							`World '{key}': Generation.{k} must be a whole number >= 0`
						)
					end
				end
				local share = world.Generation.CombatShare
				if share ~= nil and (type(share) ~= "number" or share < 0 or share > 1) then
					table.insert(
						errors,
						`World '{key}': Generation.CombatShare must be a number in 0..1`
					)
				end
			end
			-- Ambience: optional per world, complete when present.
			for _, e in AmbienceCore.validate(world.Environment, `World '{key}'.Environment`) do
				table.insert(errors, e)
			end
		end
	end

	if count == 0 then
		table.insert(errors, "world registry is empty")
	end

	return #errors == 0, errors
end

--- Cross-checks config against content. Catches the class of bug where a
--- config references content that does not exist -- an onboarding sequence
--- naming a deleted world would otherwise fail at a player's first roll.
function Schema.validateConfig(config: any, worlds: { [string]: any }): (boolean, { string })
	local errors = {}

	for index, worldId in config.Fate.OnboardingSequence do
		if not worlds[worldId] then
			table.insert(
				errors,
				`GameConfig.Fate.OnboardingSequence[{index}] names unknown world '{worldId}'`
			)
		end
	end

	if config.Fate.PrototypeWeights then
		for worldId in config.Fate.PrototypeWeights do
			if not worlds[worldId] then
				table.insert(
					errors,
					`GameConfig.Fate.PrototypeWeights names unknown world '{worldId}'`
				)
			end
		end
	end

	local enabled = 0
	for _, world in worlds do
		if type(world) == "table" and (world.EnabledInPhase or 99) <= config.CurrentPhase then
			enabled += 1
		end
	end
	if enabled == 0 then
		table.insert(
			errors,
			`no world has EnabledInPhase <= CurrentPhase ({config.CurrentPhase}) -- roll pool would be empty`
		)
	end

	-- Asset preparation / optional presentation limits (build spec §7.7).
	for _, key in { "AssetPreparationWorkers", "AtmosphereRayBudget", "AtmosphereCacheEntries" } do
		local value = config.Expedition[key]
		if
			type(value) ~= "number"
			or value ~= value
			or value == math.huge
			or value <= 0
			or value % 1 ~= 0
		then
			table.insert(errors, `GameConfig.Expedition.{key} must be a positive finite integer`)
		end
	end
	for _, key in { "AssetPreparationEnabled", "AssetPreparationDiagnostics", "DeferredAtmosphere" } do
		if type(config.Expedition[key]) ~= "boolean" then
			table.insert(errors, `GameConfig.Expedition.{key} must be boolean`)
		end
	end

	-- Scenario-layer pacing dials (build spec §7.3), required, not optional.
	-- ScenarioCore cannot assign without them, and losing them silently is
	-- exactly what merge f9dec00 did -- the block vanished, nothing at boot
	-- objected because the module had no runtime caller, and the failure
	-- surfaced 400 tests into a run as an uncaught comparison against nil.
	-- A missing dial is a boot error now.
	for _, key in { "FateInterventionChance", "ScenarioRecentMemory", "ScenarioEscalateFrom" } do
		if type(config.Expedition[key]) ~= "number" then
			table.insert(
				errors,
				`GameConfig.Expedition.{key} must be a number -- the scenario layer cannot pace a run without it`
			)
		end
	end
	if type(config.Expedition.FateInterventionChance) == "number" then
		local c = config.Expedition.FateInterventionChance
		if c < 0 or c > 1 then
			table.insert(
				errors,
				`GameConfig.Expedition.FateInterventionChance must be a 0..1 probability, got {c}`
			)
		end
	end

	-- Expeditions as their own server, and parties (build spec §7.2).
	local mode = config.Expedition.InstanceMode
	if mode ~= "AUTO" and mode ~= "TELEPORT" and mode ~= "IN_PLACE" then
		table.insert(
			errors,
			`GameConfig.Expedition.InstanceMode must be AUTO, TELEPORT or IN_PLACE, got {tostring(
				mode
			)}`
		)
	end
	local party = config.Party
	if type(party) ~= "table" then
		table.insert(errors, "GameConfig.Party is missing")
	else
		-- A party of one is a player; two is the smallest party there is.
		if type(party.MaxSize) ~= "number" or party.MaxSize < 2 then
			table.insert(
				errors,
				`GameConfig.Party.MaxSize must be at least 2, got {tostring(party.MaxSize)}`
			)
		end
		if type(party.InviteExpirySeconds) ~= "number" or party.InviteExpirySeconds <= 0 then
			table.insert(errors, "GameConfig.Party.InviteExpirySeconds must be positive")
		end
	end

	return #errors == 0, errors
end

--- Validates the hub layout data. The hub is content like anything else, and
--- a malformed district would otherwise surface as a silently missing platform.
function Schema.validateHub(hub: any): (boolean, { string })
	local errors = {}

	if type(hub) ~= "table" then
		return false, { "hub layout is not a table" }
	end

	if type(hub.Theme) ~= "table" then
		table.insert(errors, "hub: missing Theme")
	end
	-- The Engine is the shared PortalRig at a scale; ring geometry lives in
	-- GameConfig.Portal, not here. Blueprint §1.3 / §2.2.
	if type(hub.FateEngine) ~= "table" then
		table.insert(errors, "hub: missing FateEngine")
	else
		local engine = hub.FateEngine
		-- typeof, not type: Luau reports Vector3 as the native "vector" type,
		-- so type() can never identify a Roblox datatype. typeof() is the only
		-- correct test for one.
		if typeof(engine.AnchorSize) ~= "Vector3" then
			table.insert(
				errors,
				`hub: FateEngine.AnchorSize must be a Vector3, got {typeof(engine.AnchorSize)}`
			)
		end
		if type(engine.PlatformRadius) ~= "number" or engine.PlatformRadius <= 0 then
			table.insert(errors, "hub: FateEngine.PlatformRadius must be positive")
		end
		if type(engine.PortalScale) ~= "number" or engine.PortalScale <= 0 then
			table.insert(errors, "hub: FateEngine.PortalScale must be positive")
		end
		if type(engine.CrystalShards) ~= "table" then
			table.insert(errors, "hub: FateEngine.CrystalShards must be a table")
		elseif type(engine.CrystalShards.Count) ~= "number" or engine.CrystalShards.Count < 1 then
			table.insert(errors, "hub: FateEngine.CrystalShards.Count must be >= 1")
		end
	end

	if type(hub.Districts) ~= "table" or #hub.Districts == 0 then
		table.insert(errors, "hub: Districts is empty")
	else
		local seen = {}
		for index, district in hub.Districts do
			local label = `hub: district #{index}`
			if type(district.Id) ~= "string" then
				table.insert(errors, `{label} is missing Id`)
			elseif seen[district.Id] then
				table.insert(errors, `{label} duplicates Id '{district.Id}'`)
			else
				seen[district.Id] = true
			end
			if type(district.Name) ~= "string" or district.Name == "" then
				table.insert(errors, `{label} needs a display Name`)
			end
			if type(district.Angle) ~= "number" or district.Angle < 0 or district.Angle >= 360 then
				table.insert(errors, `{label} Angle must be in [0, 360)`)
			end
			-- Radius 0 is legal: a district may sit at the hub's centre and be
			-- reached by something other than a radial walkway.
			if type(district.Radius) ~= "number" or district.Radius < 0 then
				table.insert(errors, `{label} Radius must not be negative`)
			end
			if type(district.Kind) ~= "string" then
				table.insert(errors, `{label} is missing Kind (HubBuilder dispatches on it)`)
			end
			if
				district.Pillars ~= nil
				and (type(district.Pillars) ~= "number" or district.Pillars < 0)
			then
				table.insert(errors, `{label} Pillars must be >= 0`)
			end
			-- A ROUND platform is drawn from PlatformRadius, so declaring the
			-- shape without the radius would silently build nothing.
			if district.PlatformShape == "ROUND" then
				if type(district.PlatformRadius) ~= "number" or district.PlatformRadius <= 0 then
					table.insert(errors, `{label} is ROUND but has no positive PlatformRadius`)
				end
			end
		end
	end

	return #errors == 0, errors
end

--- Validates the chunk library and cross-checks every AssetKey against the
--- manifest. A chunk naming a missing asset is the same class of bug as an
--- onboarding sequence naming a missing world -- catch it at boot.
function Schema.validateChunks(chunks: { [string]: any }, manifest: any): (boolean, { string })
	local errors = ChunkRuntimeCore.validate(chunks, manifest)
	local VALID_ROLES = {
		ENTRY = true,
		PATH = true,
		COMBAT = true,
		SIDE = true,
		BOSS = true,
		CAP = true,
		MINIBOSS = true,
		-- §7.7 surround scenery: no sockets, never walked, ringed round a layout.
		BACKDROP = true,
	}
	local QUARTER = { [0] = true, [90] = true, [180] = true, [270] = true }

	local perWorld: { [string]: { [string]: number } } = {}

	for key, chunk in chunks do
		local label = `Chunk '{key}'`
		if chunk.Motion ~= nil and (chunk.Motion ~= "Float" or chunk.Role ~= "BACKDROP") then
			table.insert(
				errors,
				`{label}: Motion Float is only valid on decorative BACKDROP chunks`
			)
		end

		if chunk.Id ~= key then
			table.insert(
				errors,
				`{label}: Id is '{tostring(chunk.Id)}' -- must match its registry key`
			)
		end
		if not VALID_ROLES[chunk.Role] then
			table.insert(errors, `{label}: unknown Role '{tostring(chunk.Role)}'`)
		end
		if type(chunk.WorldId) ~= "string" then
			table.insert(errors, `{label}: missing WorldId`)
		end
		if type(chunk.Weight) ~= "number" or chunk.Weight <= 0 then
			table.insert(errors, `{label}: Weight must be positive`)
		end
		if
			chunk.SpawnChance ~= nil
			and (
				type(chunk.SpawnChance) ~= "number"
				or chunk.SpawnChance <= 0
				or chunk.SpawnChance > 1
			)
		then
			table.insert(errors, `{label}: SpawnChance must be in (0, 1]`)
		end
		if
			chunk.SpawnChance ~= nil
			and (
				chunk.Role == "ENTRY"
				or chunk.Role == "BOSS"
				or chunk.Role == "CAP"
				or chunk.Role == "MINIBOSS"
			)
		then
			-- A map cannot go without its entry, its arena or its dead ends.
			table.insert(errors, `{label}: a {chunk.Role} chunk cannot have a SpawnChance`)
		end
		for _, dim in { "SizeX", "SizeY", "SizeZ" } do
			if type(chunk[dim]) ~= "number" or chunk[dim] <= 0 then
				table.insert(errors, `{label}: {dim} must be positive`)
			end
		end

		-- GroundOffsetY is optional -- absent means "the walk plane is the
		-- bounding-box centre", which is what every chunk meant before the
		-- field existed. Present, it must be INSIDE the piece: a walk plane
		-- outside its own bounding box would float the chunk off the layout
		-- plane by however wrong the number is, silently.
		if chunk.GroundOffsetY ~= nil then
			if type(chunk.GroundOffsetY) ~= "number" then
				table.insert(errors, `{label}: GroundOffsetY must be a number`)
			elseif
				type(chunk.SizeY) == "number"
				and (chunk.GroundOffsetY < 0 or chunk.GroundOffsetY > chunk.SizeY)
			then
				table.insert(
					errors,
					`{label}: GroundOffsetY {chunk.GroundOffsetY} is outside the piece (SizeY {chunk.SizeY})`
				)
			end
		end

		-- Off the quarter-turn grid the art meets the layout at an angle no
		-- socket can join, and every piece in the kit is wrong at once.
		if chunk.MeshYawOffset ~= nil and not QUARTER[chunk.MeshYawOffset] then
			table.insert(
				errors,
				`{label}: MeshYawOffset must be 0, 90, 180 or 270 (got {tostring(
					chunk.MeshYawOffset
				)})`
			)
		end
		if
			chunk.CollisionTemplate ~= nil
			and (type(chunk.CollisionTemplate) ~= "string" or chunk.CollisionTemplate == "")
		then
			table.insert(errors, `{label}: CollisionTemplate must be a nonempty model name`)
		end

		if not manifest.exists(chunk.AssetKey) then
			table.insert(
				errors,
				`{label}: AssetKey '{tostring(chunk.AssetKey)}' is not in the asset manifest`
			)
		end

		if chunk.MeshParts ~= nil then
			if type(chunk.MeshParts) ~= "table" or #chunk.MeshParts == 0 then
				table.insert(errors, `{label}: MeshParts must be a nonempty array`)
			else
				local seen = {}
				for index, part in chunk.MeshParts do
					local partLabel = `{label} MeshParts[{index}]`
					if type(part) ~= "table" then
						table.insert(errors, `{partLabel}: must be a table`)
						continue
					end
					if part.CanCollide ~= nil and type(part.CanCollide) ~= "boolean" then
						table.insert(errors, `{partLabel}: CanCollide must be a boolean`)
					end
					if type(part.AssetKey) ~= "string" or not manifest.exists(part.AssetKey) then
						table.insert(errors, `{partLabel}: AssetKey must exist in the manifest`)
					elseif seen[part.AssetKey] then
						table.insert(errors, `{partLabel}: duplicate AssetKey`)
					else
						seen[part.AssetKey] = true
					end
					for _, dim in { "SizeX", "SizeY", "SizeZ", "OffsetX", "OffsetY", "OffsetZ" } do
						local value = part[dim]
						if
							type(value) ~= "number"
							or value ~= value
							or math.abs(value) == math.huge
						then
							table.insert(errors, `{partLabel}: {dim} must be finite`)
						elseif string.sub(dim, 1, 4) == "Size" and value <= 0 then
							table.insert(errors, `{partLabel}: {dim} must be positive`)
						end
					end
				end
			end
		end

		-- Supports is the scenario-compatibility gate. A placeable chunk with
		-- none supports nothing, so the generator would have no room to fill
		-- and the piece would be walked through empty. ENTRY and BOSS are
		-- exempt: neither is ever assigned a scenario.
		if
			chunk.Role == "PATH"
			or chunk.Role == "COMBAT"
			or chunk.Role == "SIDE"
			or chunk.Role == "MINIBOSS"
		then
			if type(chunk.Supports) ~= "table" then
				table.insert(errors, `{label}: {chunk.Role} chunks need a Supports table`)
			else
				local any = false
				for _, v in chunk.Supports do
					if v then
						any = true
					end
				end
				if not any then
					table.insert(
						errors,
						`{label}: Supports declares nothing, so no scenario can be placed here`
					)
				end
			end
		end

		if chunk.Role == "BACKDROP" then
			if type(chunk.Sockets) ~= "table" or #chunk.Sockets ~= 0 then
				table.insert(errors, `{label}: BACKDROP chunks are scenery and take no sockets`)
			end
		elseif type(chunk.Sockets) ~= "table" or #chunk.Sockets == 0 then
			table.insert(errors, `{label}: has no sockets, so nothing can connect to it`)
		else
			local seen = {}
			for _, socket in chunk.Sockets do
				if seen[socket.Id] then
					table.insert(errors, `{label}: duplicate socket id '{socket.Id}'`)
				end
				seen[socket.Id] = true
				if not QUARTER[socket.Facing] then
					table.insert(
						errors,
						`{label}: socket '{socket.Id}' Facing must be 0, 90, 180 or 270 (got {tostring(
							socket.Facing
						)})`
					)
				end
			end

			-- Anything on the critical path needs a way in AND a way out.
			if (chunk.Role == "PATH" or chunk.Role == "COMBAT") and #chunk.Sockets < 2 then
				table.insert(
					errors,
					`{label}: {chunk.Role} chunks need at least 2 sockets, or the path dead-ends`
				)
			end
			-- A cap closes exactly one opening; a second socket would open a new one.
			if chunk.Role == "CAP" and #chunk.Sockets ~= 1 then
				table.insert(
					errors,
					`{label}: CAP chunks need exactly 1 socket, got {#chunk.Sockets}`
				)
			end
			-- A miniboss arena ends a branch (build spec §7.7): one way in, no way on.
			if chunk.Role == "MINIBOSS" and #chunk.Sockets ~= 1 then
				table.insert(
					errors,
					`{label}: MINIBOSS chunks need exactly 1 socket, got {#chunk.Sockets}`
				)
			end
		end

		if type(chunk.WorldId) == "string" then
			perWorld[chunk.WorldId] = perWorld[chunk.WorldId] or {}
			local counts = perWorld[chunk.WorldId]
			counts[chunk.Role] = (counts[chunk.Role] or 0) + 1
		end
	end

	-- A world with pieces must have a complete kit, or assembly always fails.
	for worldId, counts in perWorld do
		for _, role in { "ENTRY", "BOSS" } do
			if (counts[role] or 0) == 0 then
				table.insert(errors, `world '{worldId}' has chunks but no {role} chunk`)
			end
		end
		if (counts.PATH or 0) + (counts.COMBAT or 0) == 0 then
			table.insert(errors, `world '{worldId}' has no PATH or COMBAT chunks`)
		end

		-- A SIDE pocket hangs off a socket the critical path did not spend,
		-- and the path spends two per piece -- one to arrive, one to leave.
		-- So a kit whose pieces all have two sockets has no spare socket on
		-- any seed, and its SIDE pieces validate, pass every other test and
		-- are never once placed. That is exactly what happened to Verdant
		-- Valley's Fern Hollow. Refuse it at boot instead: a declared pocket
		-- that cannot be reached is a content bug, not a quiet no-op.
		if (counts.SIDE or 0) > 0 then
			local hasSpare = false
			for _, chunk in chunks do
				if
					chunk.WorldId == worldId
					and type(chunk.Sockets) == "table"
					and #chunk.Sockets >= 3
				then
					hasSpare = true
				end
			end
			if not hasSpare then
				table.insert(
					errors,
					`world '{worldId}' declares a SIDE chunk but no chunk has 3+ sockets, `
						.. `so the critical path spends every socket and the pocket can never attach`
				)
			end
		end
	end

	return #errors == 0, errors
end

--- The scenario library, and that the chunk kits can actually host it.
---
--- Two failure modes, both silent without this: a scenario whose Requires key
--- no chunk declares can never be placed, and a Band or Weight typo quietly
--- removes a scenario from the draw. Neither shows up as an error at runtime;
--- the run is simply less varied than the content says it is.
function Schema.validateScenarios(
	scenarios: { [string]: any },
	chunks: { [string]: any }?
): (boolean, { string })
	local errors = {}
	local BANDS = { ORDINARY = true, UNCOMMON = true, RARE = true }

	for key, s in scenarios do
		local label = `Scenario '{key}'`
		if s.Id ~= key then
			table.insert(errors, `{label}: Id is '{tostring(s.Id)}' -- must match its registry key`)
		end
		if not BANDS[s.Band] then
			table.insert(errors, `{label}: unknown Band '{tostring(s.Band)}'`)
		end
		if type(s.Weight) ~= "number" or s.Weight <= 0 then
			table.insert(errors, `{label}: Weight must be positive`)
		end
		if type(s.Requires) ~= "string" or s.Requires == "" then
			table.insert(errors, `{label}: Requires must name a Supports key`)
		end
	end

	-- Every scenario must be reachable by SOMETHING, or it is content nobody
	-- will ever see.
	if chunks then
		for key, s in scenarios do
			if type(s.Requires) == "string" then
				local reachable = false
				for _, chunk in chunks do
					if type(chunk.Supports) == "table" and chunk.Supports[s.Requires] then
						reachable = true
					end
				end
				if not reachable then
					table.insert(
						errors,
						`Scenario '{key}': no chunk in any world declares Supports.{s.Requires}, so it can never be placed`
					)
				end
			end
		end
	end

	return #errors == 0, errors
end

--- Cross-checks how each world gets its map.
---
--- A world builds its map EITHER by assembling a chunk kit OR by cloning one
--- authored scene. Declaring both is not a richer world, it is an ambiguity:
--- something downstream would have to pick, and picking is exactly the second
--- competing architecture AGENTS.md rule 1 exists to prevent. So it is a boot
--- error, not a warning.
function Schema.validateMaps(
	worlds: { [string]: any },
	chunks: { [string]: any },
	manifest: any
): (boolean, { string })
	local errors = {}

	local kitted: { [string]: boolean } = {}
	for _, chunk in chunks do
		if type(chunk.WorldId) == "string" then
			kitted[chunk.WorldId] = true
		end
	end

	for key, world in worlds do
		local prebuilt = type(world) == "table" and world.PrebuiltMap or nil
		if prebuilt == nil then
			continue
		end

		local label = `World '{key}' PrebuiltMap`

		if type(prebuilt) ~= "table" then
			table.insert(errors, `{label}: expected a table, got {type(prebuilt)}`)
			continue
		end

		if type(prebuilt.AssetKey) ~= "string" then
			table.insert(errors, `{label}: missing AssetKey`)
		elseif not manifest.exists(prebuilt.AssetKey) then
			table.insert(
				errors,
				`{label}: AssetKey '{prebuilt.AssetKey}' is not in the asset manifest`
			)
		end

		-- Scale is what makes an oversized authored scene walkable. A zero or
		-- negative one would collapse or invert the map, and Model:ScaleTo
		-- would not complain until a player was standing in it.
		if type(prebuilt.Scale) ~= "number" or prebuilt.Scale <= 0 then
			table.insert(errors, `{label}: Scale must be a positive number`)
		end

		if kitted[key] then
			table.insert(errors, `World '{key}' has BOTH a chunk kit and a PrebuiltMap -- pick one`)
		end

		-- MapPathLength only means something to the assembler. Left on a
		-- prebuilt world it reads as a live tuning knob that does nothing.
		if world.MapPathLength ~= nil then
			table.insert(
				errors,
				`World '{key}' is prebuilt, so MapPathLength does nothing -- remove it`
			)
		end
	end

	return #errors == 0, errors
end

--- The hub menu: panels and travel destinations. Two classes of bug are
--- worth failing a boot over -- a panel the rail cannot draw (no label, no
--- order) and a destination that names an anchor the hub does not have, which
--- would teleport a player to (0, 0, 0) and look like a physics bug rather
--- than like bad data.
function Schema.validateHubMenu(menu: any, config: any): (boolean, { string })
	local errors = {}

	if type(menu) ~= "table" then
		return false, { "hub menu: expected a table" }
	end

	local VALID_STATUS = { LIVE = true, PREVIEW = true }

	local seenPanel = {}
	local seenOrder = {}
	for index, panel in menu.Panels or {} do
		local label = `hub menu panel #{index}`
		for _, key in { "Id", "Label", "Glyph", "Summary" } do
			if type(panel[key]) ~= "string" then
				table.insert(errors, `{label}: '{key}' must be a string`)
			end
		end
		if type(panel.Order) ~= "number" then
			table.insert(errors, `{label}: 'Order' must be a number`)
		elseif seenOrder[panel.Order] then
			table.insert(errors, `{label}: duplicate Order {panel.Order}`)
		else
			seenOrder[panel.Order] = true
		end
		if panel.Hotkey ~= nil and not Constants.HOTKEY_NAMES[panel.Hotkey] then
			table.insert(
				errors,
				`{label}: Hotkey '{tostring(panel.Hotkey)}' is not in Constants.HOTKEY_NAMES`
			)
		end
		if not VALID_STATUS[panel.Status] then
			table.insert(
				errors,
				`{label}: Status must be LIVE or PREVIEW, got {tostring(panel.Status)}`
			)
		end
		if type(panel.Id) == "string" then
			if seenPanel[panel.Id] then
				table.insert(errors, `{label}: duplicate panel Id '{panel.Id}'`)
			end
			seenPanel[panel.Id] = true
		end
	end

	if next(seenPanel) == nil then
		table.insert(errors, "hub menu: no panels defined")
	end

	-- The name that started all this. Indexing Enum.KeyCode with a name it
	-- does not have raises, so a typo here is an error on every keystroke
	-- rather than a shortcut that quietly does nothing.
	if menu.CollapseHotkey ~= nil and not Constants.HOTKEY_NAMES[menu.CollapseHotkey] then
		table.insert(
			errors,
			`hub menu: CollapseHotkey '{tostring(menu.CollapseHotkey)}' is not in Constants.HOTKEY_NAMES`
		)
	end

	local anchors = config.HubLayout.Anchors
	local seenDestination = {}
	for index, destination in menu.Destinations or {} do
		local label = `hub menu destination #{index}`
		if type(destination.Id) ~= "string" then
			table.insert(errors, `{label}: 'Id' must be a string`)
		elseif seenDestination[destination.Id] then
			table.insert(errors, `{label}: duplicate destination Id '{destination.Id}'`)
		else
			seenDestination[destination.Id] = true
		end

		if type(destination.AnchorId) ~= "string" or anchors[destination.AnchorId] == nil then
			table.insert(
				errors,
				`{label}: AnchorId '{tostring(destination.AnchorId)}' is not in GameConfig.HubLayout.Anchors`
			)
		elseif typeof(destination.Anchor) ~= "Vector3" then
			table.insert(errors, `{label}: 'Anchor' must be a Vector3`)
		elseif destination.Anchor ~= anchors[destination.AnchorId] then
			-- The Anchor field is a convenience copy. If it ever drifts from
			-- the anchor it names, the menu and the hub disagree about where
			-- a district IS, and the menu wins -- silently.
			table.insert(errors, `{label}: 'Anchor' does not match Anchors.{destination.AnchorId}`)
		end

		if typeof(destination.Landing) ~= "Vector3" then
			table.insert(errors, `{label}: 'Landing' must be a Vector3`)
		end
		if type(destination.Facing) ~= "number" then
			table.insert(errors, `{label}: 'Facing' must be a number`)
		end
	end

	if next(seenDestination) == nil then
		table.insert(errors, "hub menu: no travel destinations defined")
	end

	return #errors == 0, errors
end

--- Redeemable codes. A code whose Id does not match its registry key is the
--- bug worth catching: redemption is RECORDED by Id, so a mismatch would let
--- the same code be redeemed twice under two names.
function Schema.validateCodes(codes: any): (boolean, { string })
	local errors = {}

	local seenText = {}
	for key, definition in codes do
		local label = `code '{key}'`
		if type(definition) ~= "table" then
			table.insert(errors, `{label}: expected a table`)
			continue
		end
		if definition.Id ~= key then
			table.insert(
				errors,
				`{label}: Id '{tostring(definition.Id)}' must match its registry key`
			)
		end
		if type(definition.Code) ~= "string" or definition.Code == "" then
			table.insert(errors, `{label}: 'Code' must be a non-empty string`)
		else
			local normalised = (string.upper(definition.Code):gsub("[^%w]", ""))
			if seenText[normalised] then
				table.insert(
					errors,
					`{label}: '{definition.Code}' collides with code '{seenText[normalised]}'`
				)
			end
			seenText[normalised] = key
		end
		if type(definition.Fate) ~= "number" or definition.Fate < 0 then
			table.insert(errors, `{label}: 'Fate' must be a non-negative number`)
		end
		if type(definition.Message) ~= "string" then
			table.insert(errors, `{label}: 'Message' must be a string`)
		end
		if definition.ExpiresAt ~= nil and type(definition.ExpiresAt) ~= "number" then
			table.insert(errors, `{label}: 'ExpiresAt' must be a number or nil`)
		end
	end

	return #errors == 0, errors
end

--- The loading screen's camera tour. A shot with a zero or negative radius
--- puts the camera inside its own subject, which renders as a grey screen --
--- indistinguishable, to a player, from the game failing to load at all.
function Schema.validateCinematics(
	cinematics: any,
	worlds: { [string]: any }
): (boolean, { string })
	local errors = {}

	local shots = if type(cinematics) == "table" then cinematics.Shots else nil
	if type(shots) ~= "table" or #shots == 0 then
		return false, { "cinematics: no shots defined" }
	end

	local seen = {}
	for index, shot in shots do
		local label = `cinematic shot #{index}`
		if type(shot.Id) ~= "string" then
			table.insert(errors, `{label}: 'Id' must be a string`)
		elseif seen[shot.Id] then
			table.insert(errors, `{label}: duplicate shot Id '{shot.Id}'`)
		else
			seen[shot.Id] = true
		end
		if type(shot.Caption) ~= "string" then
			table.insert(errors, `{label}: 'Caption' must be a string`)
		end
		if typeof(shot.Subject) ~= "Vector3" then
			table.insert(errors, `{label}: 'Subject' must be a Vector3`)
		end
		if typeof(shot.LookOffset) ~= "Vector3" then
			table.insert(errors, `{label}: 'LookOffset' must be a Vector3`)
		end
		if type(shot.Radius) ~= "number" or shot.Radius <= 0 then
			table.insert(errors, `{label}: 'Radius' must be greater than zero`)
		end
		if type(shot.Height) ~= "number" then
			table.insert(errors, `{label}: 'Height' must be a number`)
		end
		if shot.WorldId ~= nil and worlds[shot.WorldId] == nil then
			table.insert(errors, `{label}: WorldId '{tostring(shot.WorldId)}' is not a known world`)
		end
	end

	return #errors == 0, errors
end

--- The live palette layer. Two classes of bug are worth a failed boot: a
--- district tint naming a district that does not exist (which would simply
--- never appear, silently), and a strength outside 0..1 (which would push the
--- menu past the colour it was leaning toward and out the other side).
---
--- What is NOT checked here is contrast -- that is enforced at resolve time
--- by ThemeCore rather than refused at boot, because a too-strong tint should
--- degrade to a duller one rather than stop the server.
function Schema.validatePalettes(palettes: any, menu: any): (boolean, { string })
	local errors = {}

	if type(palettes) ~= "table" then
		return false, { "palettes: expected a table" }
	end

	local known = {}
	for _, destination in menu.Destinations do
		known[destination.Id] = true
	end

	local seenDistrict = {}
	for index, entry in palettes.Districts or {} do
		local label = `palette district #{index}`
		if type(entry.Id) ~= "string" then
			table.insert(errors, `{label}: 'Id' must be a string`)
		elseif not known[entry.Id] then
			table.insert(errors, `{label}: '{entry.Id}' is not a district the menu knows`)
		elseif seenDistrict[entry.Id] then
			table.insert(errors, `{label}: duplicate district '{entry.Id}'`)
		else
			seenDistrict[entry.Id] = true
		end

		if type(entry.Strength) ~= "number" or entry.Strength < 0 or entry.Strength > 1 then
			table.insert(errors, `{label}: 'Strength' must be between 0 and 1`)
		end
		if entry.Tint ~= nil and typeof(entry.Tint) ~= "Color3" then
			table.insert(errors, `{label}: 'Tint' must be a Color3 or nil`)
		end
		if entry.Tint == nil and entry.Strength ~= 0 then
			-- A strength with nothing to lean toward is a half-finished edit,
			-- and it reads as "this district is deliberately untinted" to
			-- everyone who comes after.
			table.insert(errors, `{label}: has a Strength but no Tint -- set Strength to 0`)
		end
	end

	local seenKind = {}
	for index, entry in palettes.Events or {} do
		local label = `palette event #{index}`
		if type(entry.Kind) ~= "string" then
			table.insert(errors, `{label}: 'Kind' must be a string`)
		elseif seenKind[entry.Kind] then
			table.insert(errors, `{label}: duplicate event kind '{entry.Kind}'`)
		else
			seenKind[entry.Kind] = true
		end
		if typeof(entry.Tint) ~= "Color3" then
			table.insert(errors, `{label}: 'Tint' must be a Color3`)
		end
		if type(entry.Strength) ~= "number" or entry.Strength < 0 or entry.Strength > 1 then
			table.insert(errors, `{label}: 'Strength' must be between 0 and 1`)
		end
	end

	return #errors == 0, errors
end

--- Live events. The rules here are the ones that turn docs/EVENTS.md's tier
--- system from an intention into something the boot refuses to violate.
---
--- The one worth the most: an event may only write lighting properties that
--- EventCore.LIGHTING_PROPERTIES names, because that list is also what the
--- client snapshots and restores. An event writing anything else would leave
--- it changed after the event ended -- an aurora that leaves the fog green
--- until the player rejoins.
function Schema.validateEvents(events: any, worlds: { [string]: any }): (boolean, { string })
	local errors = {}

	local TIERS = { AMBIENT = true, MODIFIER = true, WORLD = true }
	local count = 0

	for key, event in events do
		count += 1
		local label = `Event '{key}'`

		if type(event) ~= "table" then
			table.insert(errors, `{label}: expected a table`)
			continue
		end

		if event.Id ~= key then
			table.insert(errors, `{label}: Id '{tostring(event.Id)}' must match its registry key`)
		end
		for _, field in { "Name", "Kind" } do
			if type(event[field]) ~= "string" then
				table.insert(errors, `{label}: '{field}' must be a string`)
			end
		end

		if not TIERS[event.Tier] then
			table.insert(
				errors,
				`{label}: Tier must be AMBIENT, MODIFIER or WORLD (got {tostring(event.Tier)})`
			)
		end
		if not EventCore.isValidScope(event.Scope) then
			table.insert(
				errors,
				`{label}: Scope must be GLOBAL, SERVER or BIOME (got {tostring(event.Scope)})`
			)
		end
		if event.Scope == "BIOME" then
			if type(event.WorldId) ~= "string" or worlds[event.WorldId] == nil then
				table.insert(errors, `{label}: a BIOME event must name a world that exists`)
			end
		elseif event.WorldId ~= nil then
			table.insert(errors, `{label}: only a BIOME event may name a WorldId`)
		end

		if type(event.Priority) ~= "number" then
			table.insert(errors, `{label}: 'Priority' must be a number`)
		end
		if type(event.DurationSeconds) ~= "number" or event.DurationSeconds <= 0 then
			table.insert(errors, `{label}: 'DurationSeconds' must be greater than zero`)
		end

		-- === THE TIER RULES (docs/EVENTS.md §4.0) ===
		if event.Tier ~= "WORLD" then
			if event.Unique ~= nil then
				table.insert(errors, `{label}: only a WORLD event may grant a unique`)
			end
			if event.Rift ~= nil then
				table.insert(errors, `{label}: only a WORLD event may open a rift`)
			end
		end
		if event.Tier == "AMBIENT" and event.Modifiers ~= nil then
			table.insert(
				errors,
				`{label}: an AMBIENT event changes the sky and nothing else -- use MODIFIER`
			)
		end

		if event.Unique ~= nil then
			if type(event.Unique.LedgerId) ~= "string" then
				table.insert(errors, `{label}: Unique.LedgerId must be a string`)
			end
			if type(event.Unique.Cap) ~= "number" or event.Unique.Cap < 1 then
				table.insert(errors, `{label}: Unique.Cap must be at least 1`)
			end
		end

		if type(event.Announcement) ~= "table" then
			table.insert(errors, `{label}: 'Announcement' must be a table`)
		else
			if type(event.Announcement.Text) ~= "string" then
				table.insert(errors, `{label}: Announcement.Text must be a string`)
			else
				-- A placeholder nobody substitutes reaches the player as raw
				-- braces, which is the sort of thing that ships.
				for placeholder in string.gmatch(event.Announcement.Text, "{(%w+)}") do
					if
						placeholder ~= "player"
						and placeholder ~= "event"
						and placeholder ~= "remaining"
					then
						table.insert(
							errors,
							`{label}: Announcement.Text uses unknown placeholder '{placeholder}'`
						)
					end
				end
			end
			if
				event.Announcement.Rarity ~= nil
				and Constants.RARITY[event.Announcement.Rarity] == nil
			then
				table.insert(errors, `{label}: Announcement.Rarity is not a known rarity`)
			end
		end

		if event.Lighting ~= nil then
			if type(event.Lighting) ~= "table" then
				table.insert(errors, `{label}: 'Lighting' must be a table`)
			else
				for field in event.Lighting do
					if EventCore.LIGHTING_PROPERTIES[field] == nil then
						table.insert(
							errors,
							`{label}: Lighting.'{field}' is not a property anything restores -- `
								.. `add it to EventCore.LIGHTING_PROPERTIES or remove it`
						)
					end
				end
			end
		end

		if event.Sky ~= nil then
			if type(event.Sky) ~= "table" then
				table.insert(errors, `{label}: 'Sky' must be a table`)
			elseif event.Sky.Enabled and typeof(event.Sky.ParticleColor) ~= "Color3" then
				table.insert(errors, `{label}: Sky.ParticleColor must be a Color3`)
			end
		end
	end

	if count == 0 then
		table.insert(errors, "event registry is empty")
	end

	return #errors == 0, errors
end

--- Runs every check. Raises on failure -- called first in bootstrap.
--- CONTENT VALIDATION, driven by a registry rather than a parameter list.
---
--- Every entry names a content kind and a check that pulls what it needs out
--- of the bundle. Cross-checks (a chunk's AssetKey against the manifest, a
--- palette against the menu) read sibling kinds from the same table, so they
--- keep working without the caller having to know the dependency order.
---
--- WHY A REGISTRY. This was eleven positional parameters, which meant adding
--- a content kind edited five files: the content module, its validator, this
--- signature, the boot call, and the test harness. Content requiring system
--- code in four places is the prime directive failing quietly. Adding a kind
--- is now one entry here plus one line at the boot call.
---
--- `required` marks the kinds a server cannot start without. The rest are
--- optional so partial bundles -- which tests build constantly -- validate
--- only what they actually supply.
--- Validates every world's ambient-scenery placements (CHUNK_AUTHORING.md
--- convention 6). The file is generated, so the likeliest fault is a stale
--- one: a placement on a piece that was renamed, or a prop name the library
--- no longer has.
function Schema.validateProps(props: any, chunks: any, worlds: any): (boolean, { string })
	local errors = {}
	for worldId, set in props do
		local label = `Props '{worldId}'`
		if worlds[worldId] == nil then
			table.insert(errors, `{label}: no such world`)
		end
		local library = {}
		for _, name in set.Library or {} do
			library[name] = true
		end
		for chunkId, rows in set.Placements or {} do
			local chunk = ChunkRuntimeCore.lookup(chunks, chunkId)
			if chunk == nil then
				table.insert(errors, `{label}: placements for unknown chunk '{chunkId}'`)
			elseif chunk.WorldId ~= worldId then
				table.insert(errors, `{label}: chunk '{chunkId}' belongs to {chunk.WorldId}`)
			end
			for i, row in rows do
				local at = `{label}.{chunkId}[{i}]`
				if not library[row.Prop] then
					table.insert(errors, `{at}: prop '{tostring(row.Prop)}' is not in the library`)
				end
				if not PropCore.ANIMS[row.Anim] then
					table.insert(errors, `{at}: unknown animation '{tostring(row.Anim)}'`)
				end
				if type(row.Tier) ~= "number" or row.Tier < 1 or row.Tier > 3 then
					table.insert(errors, `{at}: Tier must be 1, 2 or 3`)
				end
				if row.Collide ~= nil and type(row.Collide) ~= "boolean" then
					table.insert(errors, `{at}: Collide must be a boolean`)
				end
				if row.Collide == true and (row.Anim ~= "Static" or row.Tier ~= 1) then
					table.insert(errors, `{at}: solid props must be Static and Tier 1`)
				end
				-- A wing rides on a bird placed before it, and nothing else rides.
				if row.Anim == "Wing" then
					local body = type(row.Attach) == "number" and rows[row.Attach]
					if not body or row.Attach >= i or body.Anim ~= "Bird" then
						table.insert(errors, `{at}: a Wing must Attach to an earlier Bird row`)
					end
					if type(row.Hinge) ~= "table" or #row.Hinge ~= 3 then
						table.insert(errors, `{at}: a Wing needs a Hinge of 3 numbers`)
					end
				elseif row.Attach ~= nil then
					table.insert(errors, `{at}: only a Wing may Attach`)
				end
				if
					type(row.P) ~= "table"
					or #row.P ~= 3
					or type(row.R) ~= "table"
					or #row.R ~= 9
					or type(row.S) ~= "table"
					or #row.S ~= 3
				then
					table.insert(errors, `{at}: P, R and S must hold 3, 9 and 3 numbers`)
				else
					for _, v in row.S do
						if v <= 0 then
							table.insert(errors, `{at}: every size must be positive`)
							break
						end
					end
				end
			end
		end
	end
	return #errors == 0, errors
end

--- Validates every world's fixtures (CHUNK_AUTHORING.md convention 7). Like
--- props the file is generated, so the likely fault is a stale one.
function Schema.validateFixtures(fixtures: any, chunks: any, worlds: any): (boolean, { string })
	local errors = {}
	local function vec(t: any, n: number): boolean
		if type(t) ~= "table" or #t ~= n then
			return false
		end
		for _, v in t do
			if type(v) ~= "number" then
				return false
			end
		end
		return true
	end
	for worldId, set in fixtures do
		local label = `Fixtures '{worldId}'`
		if worlds[worldId] == nil then
			table.insert(errors, `{label}: no such world`)
		end
		local library = {}
		for _, name in set.Library or {} do
			library[name] = true
		end
		for chunkId, rows in set.Placements or {} do
			local chunk = ChunkRuntimeCore.lookup(chunks, chunkId)
			if chunk == nil then
				table.insert(errors, `{label}: placements for unknown chunk '{chunkId}'`)
			elseif chunk.WorldId ~= worldId then
				table.insert(errors, `{label}: chunk '{chunkId}' belongs to {chunk.WorldId}`)
			end
			for i, row in rows do
				local at = `{label}.{chunkId}[{i}]`
				local roles = FixtureCore.KINDS[row.Kind]
				if row.RequiredStageState ~= nil and row.RequiredStageState ~= "BossDefeated" then
					table.insert(errors, at .. ": invalid RequiredStageState")
				end
				if not roles then
					table.insert(errors, `{at}: unknown fixture kind '{tostring(row.Kind)}'`)
					continue
				end
				if not vec(row.P, 3) or not vec(row.R, 9) then
					table.insert(errors, `{at}: P and R must hold 3 and 9 numbers`)
				end
				local seen = {}
				for _, part in row.Parts or {} do
					if not roles[part.Role] then
						table.insert(
							errors,
							`{at}: a {row.Kind} has no '{tostring(part.Role)}' part`
						)
					end
					seen[part.Role] = true
					if not library[part.Mesh] then
						table.insert(
							errors,
							`{at}: mesh '{tostring(part.Mesh)}' is not in the library`
						)
					end
					if not vec(part.P, 3) or not vec(part.S, 3) then
						table.insert(errors, `{at}: a part's P and S must hold 3 numbers each`)
					end
					if part.Hinge ~= nil and not vec(part.Hinge, 3) then
						table.insert(errors, `{at}: a Hinge must hold 3 numbers`)
					end
				end
				for role in roles do
					if not seen[role] then
						table.insert(errors, `{at}: a {row.Kind} needs its '{role}' part`)
					end
				end
				if row.Kind == "CHEST" then
					for _, part in row.Parts or {} do
						if part.Role == "Lid" and part.Hinge == nil then
							table.insert(errors, `{at}: a chest lid needs a Hinge`)
						end
					end
				end
			end
		end
	end
	return #errors == 0, errors
end

--- Validates loot pools and every world's Loot block (build spec §7.5).
--- Empty pools are valid -- the owner deferred their contents.
function Schema.validateLoot(pools: any, worlds: any): (boolean, { string })
	local errors = {}
	for key, pool in pools do
		local label = `Loot pool '{key}'`
		if pool.Id ~= key then
			table.insert(errors, `{label}: Id must match its registry key`)
		end
		if worlds[pool.WorldId] == nil then
			table.insert(errors, `{label}: unknown world '{tostring(pool.WorldId)}'`)
		end
		if type(pool.Rolls) ~= "number" or pool.Rolls < 1 or pool.Rolls % 1 ~= 0 then
			table.insert(errors, `{label}: Rolls must be a whole number, at least 1`)
		end
		if type(pool.Entries) ~= "table" then
			table.insert(errors, `{label}: Entries must be a list (it may be empty)`)
			continue
		end
		for i, e in pool.Entries do
			local at = `{label}.Entries[{i}]`
			if type(e.ItemId) ~= "string" or not string.match(e.ItemId, "^[A-Z][A-Z0-9_]*$") then
				table.insert(errors, `{at}: ItemId must be UPPER_SNAKE`)
			end
			if type(e.Weight) ~= "number" or e.Weight <= 0 then
				table.insert(errors, `{at}: Weight must be positive`)
			end
			local lo, hi = e.Min or 1, e.Max or e.Min or 1
			if type(lo) ~= "number" or type(hi) ~= "number" or lo < 1 or hi < lo then
				table.insert(errors, `{at}: need 1 <= Min <= Max`)
			end
		end
	end
	for worldId, world in worlds do
		local loot = world.Loot
		if loot == nil then
			continue
		end
		local label = `World '{worldId}'.Loot`
		for _, source in { "Chest", "Vault", "Boss" } do
			local id = loot[source]
			if id ~= nil then
				local pool = pools[id]
				if pool == nil then
					table.insert(errors, `{label}.{source}: no loot pool '{tostring(id)}'`)
				elseif pool.WorldId ~= worldId then
					table.insert(errors, `{label}.{source}: pool '{id}' belongs to {pool.WorldId}`)
				end
			end
		end
		local key = loot.VaultKey
		if key ~= nil then
			if type(key.Id) ~= "string" or not string.match(key.Id, "^[A-Z][A-Z0-9_]*$") then
				table.insert(errors, `{label}.VaultKey: Id must be UPPER_SNAKE`)
			end
			if type(key.Name) ~= "string" then
				table.insert(errors, `{label}.VaultKey: needs a Name`)
			end
			if type(key.DropChance) ~= "number" or key.DropChance < 0 or key.DropChance > 1 then
				table.insert(errors, `{label}.VaultKey: DropChance must be in [0, 1]`)
			end
			if loot.Vault == nil then
				table.insert(errors, `{label}: a VaultKey with no Vault pool opens onto nothing`)
			end
		end
	end
	return #errors == 0, errors
end

function Schema.validatePortals(portals: any, chunks: any, worlds: any): (boolean, { string })
	local errors = {}
	for worldId, placements in portals do
		if worlds[worldId] == nil or type(placements) ~= "table" or placements.Id ~= worldId then
			table.insert(errors, `Portals '{worldId}': unknown world or mismatched Id`)
			continue
		end
		for kind, placement in placements do
			if kind == "Id" then
				continue
			end
			if kind ~= "Entrance" and kind ~= "Exit" then
				table.insert(errors, `Portals '{worldId}': unknown placement '{kind}'`)
				continue
			end
			local chunk = type(placement) == "table" and chunks[placement.Chunk]
			if not chunk or chunk.WorldId ~= worldId then
				table.insert(errors, `Portals '{worldId}'.{kind}: Chunk must belong to this world`)
			end
			local offset = type(placement) == "table" and placement.Offset
			if typeof(offset) ~= "Vector3" then
				table.insert(errors, `Portals '{worldId}'.{kind}: Offset must be Vector3`)
			elseif
				not (
					math.abs(offset.X) < math.huge
					and math.abs(offset.Y) < math.huge
					and math.abs(offset.Z) < math.huge
				)
			then
				table.insert(errors, `Portals '{worldId}'.{kind}: Offset must be finite`)
			end
		end
	end
	return #errors == 0, errors
end

-- The numeric fields every SkyLife class profile must carry (FlightCore and
-- SkyTraffic read each one).
local SKY_PROFILE_FIELDS = {
	"Accel",
	"TurnRadiusScale",
	"TurnRadiusMin",
	"TurnRadiusMax",
	"MaxBank",
	"MaxPitch",
	"MinSpeedScale",
	"HubClearance",
	"OverheadMinY",
	"CloseApproach",
	"CloseRadius",
	"CloseHeightMin",
	"CloseHeightMax",
	"SeparationScale",
	"UpdateHz",
	"ActivationRadius",
	"ArriveMin",
	"PerchChance",
	"BeatScale",
	"FlapMin",
	"FlapMax",
	"GlideMin",
	"GlideMax",
	"GlideChance",
}

-- Spawned classes (everything in SkyLife.ClassOrder) also carry how many are
-- drawn and the band they fly in; the ordinary-prop profile (PROP) takes its
-- band from the Orbiters entry instead.
local SKY_BAND_FIELDS = {
	"Min",
	"Max",
	"Detail",
	"RadiusMin",
	"RadiusMax",
	"HeightMin",
	"HeightMax",
	"SpeedMin",
	"SpeedMax",
}

-- Optional per-class planner numbers (FlightCore reads them when present).
local SKY_AVOID_FIELDS = {
	"AvoidRadiusScale",
	"AvoidMargin",
	"HubClearanceExtentScale",
	"OverheadExtentScale",
	"OverpassChance",
	"UnderpassChance",
	"UnderDepth",
	"UnderExtentScale",
	"SpawnOuter",
}

-- Every class's motion profile (Core/CreatureMotionCore) carries these.
local SKY_MOTION_FIELDS = {
	"DownFrac",
	"GlideHold",
	"GlideBias",
	"ClimbBias",
	"FlareAmp",
	"HeaveScale",
	"HeaveMax",
	"PitchBeat",
	"NoiseAmp",
	"NoiseHz",
	"AmpScale",
	"RateScale",
	"InertiaGain",
	"FollowTau",
	"LookGain",
	"IdleInFlight",
	"ThrustHz",
	"ThrustGain",
	"AccelKick",
	"LegExtend",
	"HoverDangle",
}

-- Optional motion numbers (the code defaults each when absent): wing power, calm loose parts.
local SKY_MOTION_OPTIONAL = {
	"DownPower",
	"LooseAmp",
	"LooseRate",
	"InertiaMax",
	"BurstDrag",
	"InputTau",
}

-- The sub-part kinds and gaits a creature part may name (Content/Hub/SkyCreatures).
local SKY_PART_KINDS = { Flap = true, Spin = true, Flicker = true, Pulse = true }
local SKY_PART_GAITS = { Always = true, Flight = true, Idle = true, Turn = true, Thrust = true }

local function finite(v: any): boolean
	return type(v) == "number" and v == v and v > -math.huge and v < math.huge
end

--- Validates the sky roster (Content/Hub/SkyCreatures) against the SkyLife
--- class profiles. A bad roster would otherwise surface as creatures that
--- never spawn or that fly through the hub, so the server refuses to start.
function Schema.validateSkyCreatures(creatures: any, skyLife: any): (boolean, { string })
	local errors = {}
	if type(creatures) ~= "table" then
		return false, { "SkyCreatures is not a table" }
	end
	if type(skyLife) ~= "table" or type(skyLife.Classes) ~= "table" then
		return false, { "SkyLife.Classes is missing" }
	end
	local classes = skyLife.Classes
	local order = skyLife.ClassOrder
	if type(order) ~= "table" or #order == 0 then
		return false, { "SkyLife.ClassOrder is missing" }
	end
	local pad = if type(skyLife.Flight) == "table" and finite(skyLife.Flight.WaypointPad)
		then skyLife.Flight.WaypointPad
		else 0

	-- the class profiles
	local profiles = {}
	for _, name in order do
		table.insert(profiles, name)
	end
	table.insert(profiles, "PROP")
	for _, name in profiles do
		local p = classes[name]
		local label = `SkyLife.Classes.{name}`
		if type(p) ~= "table" then
			table.insert(errors, `{label} is missing`)
			continue
		end
		local complete = true
		for _, key in SKY_PROFILE_FIELDS do
			if not finite(p[key]) then
				table.insert(errors, `{label}.{key} must be a number`)
				complete = false
			end
		end
		if name ~= "PROP" then
			for _, key in SKY_BAND_FIELDS do
				if not finite(p[key]) then
					table.insert(errors, `{label}.{key} must be a number`)
					complete = false
				end
			end
		end
		if not complete then
			continue
		end
		for _, pair in
			{
				{ "Min", "Max" },
				{ "RadiusMin", "RadiusMax" },
				{ "HeightMin", "HeightMax" },
				{ "SpeedMin", "SpeedMax" },
				{ "TurnRadiusMin", "TurnRadiusMax" },
				{ "FlapMin", "FlapMax" },
				{ "GlideMin", "GlideMax" },
				{ "CloseHeightMin", "CloseHeightMax" },
			}
		do
			if p[pair[1]] ~= nil and p[pair[2]] ~= nil and p[pair[1]] > p[pair[2]] then
				table.insert(errors, `{label}: {pair[1]} must not exceed {pair[2]}`)
			end
		end
		if name ~= "PROP" and p.SpeedMin <= 0 then
			table.insert(
				errors,
				`{label}: SpeedMin must be positive (a creature never stops flying)`
			)
		end
		if p.TurnRadiusMin <= 0 or p.Accel <= 0 or p.UpdateHz <= 0 then
			table.insert(errors, `{label}: TurnRadiusMin, Accel and UpdateHz must be positive`)
		end
		if p.MinSpeedScale <= 0 or p.MinSpeedScale > 1 then
			table.insert(errors, `{label}.MinSpeedScale must be in (0, 1]`)
		end
		if p.PerchChance < 0 or p.PerchChance > 1 or p.GlideChance < 0 or p.GlideChance > 1 then
			table.insert(errors, `{label}: PerchChance and GlideChance are probabilities`)
		end
		-- a keep-out the band can reach must be one the class can stay out of:
		-- either the band lies outside it, or entirely above its roof
		if p.HubClearance > 0 and name ~= "PROP" and p.Max > 0 then
			local clearsRoof = p.HeightMin >= p.OverheadMinY + pad
			local clearsSide = p.RadiusMin >= p.HubClearance + pad
			if not (clearsRoof or clearsSide) then
				table.insert(
					errors,
					`{label}: its band reaches inside its own keep-out (RadiusMin {p.RadiusMin} < HubClearance {p.HubClearance} and HeightMin {p.HeightMin} < OverheadMinY {p.OverheadMinY})`
				)
			end
		end
		if name == "COLOSSAL" or name == "LARGE" then
			if p.PerchChance ~= 0 then
				table.insert(errors, `{label}: big creatures never land (PerchChance must be 0)`)
			end
		end
		if p.Presence ~= nil then
			local pr = p.Presence
			if
				type(pr) ~= "table"
				or not (finite(pr.Floor) and finite(pr.Ceiling) and finite(pr.PresentMin) and finite(
					pr.PresentMax
				) and finite(pr.AbsentMin) and finite(pr.AbsentMax))
				or pr.PresentMin > pr.PresentMax
				or pr.AbsentMin > pr.AbsentMax
				or pr.Floor < 1
				or pr.Ceiling < pr.Floor
			then
				table.insert(errors, `{label}.Presence is malformed (Floor >= 1, Ceiling >= Floor)`)
			end
		end
		for _, key in SKY_AVOID_FIELDS do
			if p[key] ~= nil and not finite(p[key]) then
				table.insert(errors, `{label}.{key} must be a number`)
			end
		end
		if name ~= "PROP" and not finite(p.AvoidRadiusScale) then
			table.insert(errors, `{label}.AvoidRadiusScale must be a number (obstacle inflation)`)
		end
		local mc = if skyLife.Motion then skyLife.Motion.Classes else nil
		if name ~= "PROP" and (type(mc) ~= "table" or type(mc[name]) ~= "table") then
			table.insert(errors, `SkyLife.Motion.Classes.{name} is missing`)
		elseif name ~= "PROP" then
			for _, key in SKY_MOTION_FIELDS do
				if not finite(mc[name][key]) then
					table.insert(errors, `SkyLife.Motion.Classes.{name}.{key} must be a number`)
				end
			end
			for _, key in SKY_MOTION_OPTIONAL do
				if mc[name][key] ~= nil and not finite(mc[name][key]) then
					table.insert(errors, `SkyLife.Motion.Classes.{name}.{key} must be a number`)
				end
			end
			if
				finite(mc[name].DownFrac)
				and (mc[name].DownFrac <= 0.05 or mc[name].DownFrac >= 0.95)
			then
				table.insert(
					errors,
					`SkyLife.Motion.Classes.{name}.DownFrac must be in (0.05, 0.95)`
				)
			end
		end
	end

	-- the species
	for id, c in creatures do
		local label = `SkyCreatures.{id}`
		if type(id) ~= "string" or string.match(id, "^[A-Z][A-Z0-9_]*$") == nil then
			table.insert(errors, `{label}: Id must be UPPER_SNAKE`)
		end
		if type(c) ~= "table" then
			table.insert(errors, `{label} is not a table`)
			continue
		end
		if type(c.Model) ~= "string" or string.match(c.Model, "^hubprop_[%w_]+$") == nil then
			table.insert(errors, `{label}: Model must be a hubprop_<name> mesh`)
			continue
		end
		local profile = classes[c.Class]
		local inOrder = false
		for _, name in order do
			if name == c.Class then
				inOrder = true
			end
		end
		if not (profile and inOrder) then
			table.insert(
				errors,
				`{label}: Class '{tostring(c.Class)}' is not in SkyLife.ClassOrder`
			)
			continue
		end
		if typeof(c.Size) ~= "Vector3" then
			table.insert(errors, `{label}: Size must be a Vector3`)
		elseif finite(profile.SizeMin) and finite(profile.SizeMax) then
			local scaleMin = c.ScaleMin or 1
			local scaleMax = c.ScaleMax or 1
			local longest = math.max(c.Size.X, c.Size.Y, c.Size.Z)
			if longest * scaleMin < profile.SizeMin or longest * scaleMax > profile.SizeMax then
				table.insert(
					errors,
					`{label}: longest dimension {longest} x scale {scaleMin}-{scaleMax} is outside the {c.Class} range {profile.SizeMin}-{profile.SizeMax}`
				)
			end
		end
		if
			not finite(c.ScaleMin or 1)
			or not finite(c.ScaleMax or 1)
			or (c.ScaleMin or 1) <= 0
			or (c.ScaleMin or 1) > (c.ScaleMax or 1)
		then
			table.insert(errors, `{label}: ScaleMin/ScaleMax must be positive with Min <= Max`)
		end
		if not finite(c.Weight) or c.Weight <= 0 then
			table.insert(errors, `{label}: Weight must be positive`)
		end
		if type(c.CanLand) ~= "boolean" then
			table.insert(errors, `{label}: CanLand must be a boolean`)
		elseif c.CanLand and profile.PerchChance <= 0 then
			table.insert(
				errors,
				`{label}: {c.Class} creatures never land, so CanLand must be false`
			)
		end
		if c.Centre ~= nil and typeof(c.Centre) ~= "Vector3" then
			table.insert(errors, `{label}: Centre must be a Vector3`)
		end
		if type(c.Biome) ~= "table" then
			table.insert(errors, `{label}: Biome must be a list`)
		end
		if type(c.Parts) ~= "table" then
			table.insert(errors, `{label}: Parts must be a table`)
			continue
		end
		local count = 0
		for partName, part in c.Parts do
			count += 1
			local pl = `{label}.{partName}`
			if
				type(partName) ~= "string"
				or string.sub(partName, 1, #c.Model + 2) ~= c.Model .. "__"
			then
				table.insert(errors, `{pl}: part names must start with '{c.Model}__'`)
			end
			if type(part) ~= "table" then
				table.insert(errors, `{pl} is not a table`)
				continue
			end
			if not SKY_PART_KINDS[part.Kind] then
				table.insert(
					errors,
					`{pl}: Kind '{tostring(part.Kind)}' is not Flap/Spin/Flicker/Pulse`
				)
			end
			if not SKY_PART_GAITS[part.Gait] then
				table.insert(
					errors,
					`{pl}: Gait '{tostring(part.Gait)}' is not Always/Flight/Idle/Turn/Thrust`
				)
			end
			for _, key in { "Offset", "Hinge", "Axis" } do
				local v = part[key]
				if typeof(v) ~= "Vector3" then
					table.insert(errors, `{pl}: {key} must be a Vector3`)
				elseif not (finite(v.X) and finite(v.Y) and finite(v.Z)) then
					table.insert(errors, `{pl}: {key} is not finite`)
				end
			end
			for _, key in { "Amp", "Rate", "Phase", "Lag" } do
				if not finite(part[key]) then
					table.insert(errors, `{pl}: {key} must be a number`)
				end
			end
			if part.Limit ~= nil then
				local lim = part.Limit
				if
					type(lim) ~= "table"
					or not (finite(lim[1]) and finite(lim[2]))
					or lim[1] > lim[2]
				then
					table.insert(errors, `{pl}: Limit must be [min, max] radians with min <= max`)
				end
			end
			if part.Chain ~= nil then
				if type(part.Chain) ~= "string" or c.Parts[part.Chain] == nil then
					table.insert(
						errors,
						`{pl}: Chain '{tostring(part.Chain)}' is not a part of {id}`
					)
				elseif part.Chain == partName then
					table.insert(errors, `{pl}: a part cannot chain to itself`)
				end
			end
		end
		-- the spine (serpent / eel locomotion): ordered segments, a wave
		if c.Spine ~= nil then
			local sp = c.Spine
			local sl = `{label}.Spine`
			if type(sp) ~= "table" or type(sp.Parts) ~= "table" or #sp.Parts < 2 then
				table.insert(errors, `{sl} needs Parts: an ordered list of at least two segments`)
			else
				local prev = -math.huge
				for i, name in sp.Parts do
					local part = if type(name) == "string" then c.Parts[name] else nil
					if part == nil or typeof(part.Offset) ~= "Vector3" then
						table.insert(
							errors,
							`{sl}.Parts[{i}] '{tostring(name)}' is not a part of {id}`
						)
					elseif part.Offset.X <= prev then
						table.insert(
							errors,
							`{sl}.Parts[{i}]: segments must run root first, each further back (Offset.X rising)`
						)
					else
						prev = part.Offset.X
					end
				end
				for _, key in { "Wavelength", "Amp", "Rate" } do
					if not finite(sp[key]) or sp[key] <= 0 then
						table.insert(errors, `{sl}.{key} must be a positive number`)
					end
				end
				if sp.Plane ~= "lateral" and sp.Plane ~= "vertical" then
					table.insert(errors, `{sl}.Plane must be 'lateral' or 'vertical'`)
				end
			end
		end
		if skyLife.MaxParts and count > skyLife.MaxParts then
			table.insert(
				errors,
				`{label}: {count} parts exceeds SkyLife.MaxParts {skyLife.MaxParts}`
			)
		end
		-- no chain may loop back on itself
		for partName, part in c.Parts do
			local hops, at = 0, part
			while type(at) == "table" and at.Chain ~= nil and hops <= count do
				at = c.Parts[at.Chain]
				hops += 1
			end
			if hops > count then
				table.insert(errors, `{label}.{partName}: Chain loops`)
			end
		end
	end

	return #errors == 0, errors
end

--- Weapons and stances (build spec §7.9, docs/COMBAT_FOUNDATION.md): every
--- definition, its stance reference, its moveset (CombatCore) and every
--- attack's delivery (HitDeliveryCore) are checked before any player can arrive.
function Schema.validateWeapons(weapons: any, stances: any, config: any): (boolean, { string })
	local errors: { string } = {}
	local function bad(message: string)
		table.insert(errors, message)
	end
	if type(weapons) ~= "table" or type(stances) ~= "table" then
		return false, { "weapons: needs a weapons table and a stances table" }
	end
	local maxLock = config.Locomotion.MaxLockSeconds
	local maxSpawn = config.Combat.MaxProjectileSpawnOffsetStuds
	local gripIds: { string } = config.Combat.GripIds or { "ONE", "TWO" }

	local function vec3ok(v: any): boolean
		return type(v) == "table"
			and type(v.X) == "number"
			and type(v.Y) == "number"
			and type(v.Z) == "number"
			and v.X == v.X
			and v.Y == v.Y
			and v.Z == v.Z
			and math.abs(v.X) ~= math.huge
			and math.abs(v.Y) ~= math.huge
			and math.abs(v.Z) ~= math.huge
	end

	--- One grip's moveset: lifecycle (CombatCore), every delivery
	--- (HitDeliveryCore), preview keys, and a GROUND LIGHT entry.
	local function checkMoveset(moveset: any, where: string)
		for _, e in CombatCore.validateMoveset(moveset, where, maxLock) do
			bad(e)
		end
		if type(moveset) ~= "table" then
			return
		end
		local ground = if type(moveset.Entry) == "table" then moveset.Entry.GROUND else nil
		if type(ground) ~= "table" or ground.LIGHT == nil then
			bad(`{where}: Entry.GROUND.LIGHT is required (every grip can attack)`)
		end
		if type(moveset.Attacks) == "table" then
			for attackId, attack in moveset.Attacks do
				local label = `{where}.{tostring(attackId)}`
				for _, e in HitDeliveryCore.validate(attack.Delivery, `{label}.Delivery`) do
					bad(e)
				end
				local key = attack.Presentation and attack.Presentation.PreviewKey
				if
					key ~= nil
					and (type(key) ~= "string" or not string.match(key, "^STANCE_[A-Z0-9_]+$"))
				then
					bad(`{label}: Presentation.PreviewKey must look like STANCE_<NAME>`)
				end
				local run = attack.Presentation and attack.Presentation.OnTheRun
				if run ~= nil then
					local runKey = type(run) == "table" and (run.PreviewKey or run.AnimationId)
					if type(runKey) ~= "string" or runKey == "" then
						bad(`{label}: Presentation.OnTheRun needs a PreviewKey or an AnimationId`)
					end
					if not (attack.Movement and attack.Movement.CarryIn) then
						bad(`{label}: Presentation.OnTheRun needs Movement.CarryIn = true`)
					end
				end
				if type(attack.Presentation) == "table" then
					for _, field in { "FadeInSeconds", "FadeOutSeconds", "ChainFadeInSeconds" } do
						local v = attack.Presentation[field]
						if v ~= nil and (type(v) ~= "number" or not (v >= 0 and v <= 0.5)) then
							bad(`{label}: Presentation.{field} must be a number in [0, 0.5]`)
						end
					end
					local clip = attack.Presentation.ClipSeconds
					local tl = attack.Timeline
					if clip ~= nil and type(tl) == "table" then
						local total = (tl.StartupSeconds or 0)
							+ (tl.ActiveSeconds or 0)
							+ (tl.RecoverySeconds or 0)
						if type(clip) ~= "number" or not (clip >= total and clip <= total + 1) then
							bad(
								`{label}: Presentation.ClipSeconds must be a number from the Timeline total to 1 s more`
							)
						end
					end
				end
				local delivery = attack.Delivery
				if
					type(delivery) == "table"
					and delivery.Kind == "PROJECTILE"
					and type(delivery.OriginOffset) == "table"
				then
					local o = delivery.OriginOffset
					if math.sqrt(o.X * o.X + o.Y * o.Y + o.Z * o.Z) > maxSpawn then
						bad(
							`{label}: projectile OriginOffset is farther than Combat.MaxProjectileSpawnOffsetStuds`
						)
					end
				end
			end
		end
	end

	local function checkGrip(grip: any, where: string)
		if type(grip) ~= "table" or not vec3ok(grip.Offset) or not vec3ok(grip.Rotation) then
			bad(`{where}: Grip needs numeric Offset and Rotation tables (X, Y, Z)`)
		end
	end

	for id, stance in stances do
		for _, e in AnimationCore.validateStance(stance, `stance {tostring(id)}`) do
			bad(e)
		end
		if stance.Id ~= id then
			bad(`stance {tostring(id)}: Id must equal its key`)
		end
	end

	for id, weapon in weapons do
		local where = `weapon {tostring(id)}`
		if type(id) ~= "string" or not string.match(id, "^[A-Z][A-Z0-9_]*$") then
			bad(`{where}: Id must be UPPER_SNAKE`)
		end
		if weapon.Id ~= id then
			bad(`{where}: Id must equal its key`)
		end
		if type(weapon.Class) ~= "string" or weapon.Class == "" then
			bad(`{where}: Class (descriptive) is required`)
		end
		if type(weapon.DisplayName) ~= "string" or weapon.DisplayName == "" then
			bad(`{where}: DisplayName is required`)
		end
		if stances[weapon.StanceId] == nil then
			bad(`{where}: StanceId {tostring(weapon.StanceId)} is not a known stance`)
		end
		local damage = weapon.DamageProfile
		if
			type(damage) ~= "table"
			or type(damage.Base) ~= "number"
			or damage.Base <= 0
			or type(damage.Type) ~= "string"
		then
			bad(`{where}: DamageProfile needs Base > 0 and a Type`)
		end
		local model = weapon.Model
		if type(model) ~= "table" or type(model.Parts) ~= "table" or #model.Parts == 0 then
			bad(`{where}: Model.Parts must be a non-empty list`)
		else
			local hasRoot = false
			for _, p in model.Parts do
				-- The root part sits at the weapon-local origin: the grip
				-- (Grip.Offset) is a point in ITS axes, and every other part
				-- is welded at its Offset relative to it.
				if
					type(p) == "table"
					and p.Name == model.RootPartName
					and vec3ok(p.Offset)
					and (p.Offset.X ~= 0 or p.Offset.Y ~= 0 or p.Offset.Z ~= 0)
				then
					bad(`{where}: root part {p.Name} must have Offset (0,0,0)`)
				end
				if
					type(p.Name) ~= "string"
					or type(p.Shape) ~= "string"
					or type(p.Size) ~= "table"
					or type(p.Offset) ~= "table"
					or type(p.Color) ~= "table"
				then
					bad(`{where}: every model part needs Name, Shape, Size, Offset and Color`)
				elseif p.Name == model.RootPartName then
					hasRoot = true
				end
			end
			if not hasRoot then
				bad(
					`{where}: Model.RootPartName {tostring(model.RootPartName)} is not one of its parts`
				)
			end
			if type(model.LengthStuds) ~= "number" or model.LengthStuds <= 0 then
				bad(`{where}: Model.LengthStuds must be > 0`)
			end
		end
		-- Holster (§7.10, optional): a body part, a seat, and swap timings inside the draw.
		local holster = weapon.Holster
		if holster ~= nil then
			local dissolve = type(holster) == "table" and holster.Style == "DISSOLVE"
			if
				type(holster) ~= "table"
				or (holster.Style ~= nil and holster.Style ~= "SEAT" and not dissolve)
			then
				bad(`{where}: Holster.Style must be SEAT or DISSOLVE`)
			elseif
				not dissolve
				and (
					type(holster.Part) ~= "string"
					or not vec3ok(holster.Position)
					or not vec3ok(holster.Rotation)
				)
			then
				bad(`{where}: a SEAT Holster needs Part, Position and Rotation`)
			else
				local draw = holster.DrawSeconds
				local timingsOk = type(draw) == "number" and draw >= 0
				for _, key in { "SheatheSwapSeconds", "DrawSwapSeconds" } do
					local v = holster[key]
					if
						type(v) ~= "number"
						or v < 0
						or (key == "DrawSwapSeconds" and timingsOk and v > draw)
					then
						timingsOk = false
					end
				end
				if not timingsOk then
					bad(
						`{where}: Holster swap timings must be >= 0, and DrawSwapSeconds <= DrawSeconds`
					)
				end
			end
		end
		-- Grips. The top-level Grip/StanceId/Moveset are the DEFAULT grip's data;
		-- GripId names it (absent = "ONE"), AltGrips adds the others.
		local defaultGrip = weapon.GripId or "ONE"
		if table.find(gripIds, defaultGrip) == nil then
			bad(`{where}: GripId {tostring(defaultGrip)} is not one of Combat.GripIds`)
		end
		checkGrip(weapon.Grip, where)
		checkMoveset(weapon.Moveset, where)
		if weapon.AltGrips ~= nil then
			if type(weapon.AltGrips) ~= "table" then
				bad(`{where}: AltGrips must be a table keyed by grip id`)
			else
				for altId, alt in weapon.AltGrips do
					local altWhere = `{where}.AltGrips.{tostring(altId)}`
					if type(altId) ~= "string" or table.find(gripIds, altId) == nil then
						bad(`{altWhere}: not one of Combat.GripIds`)
					elseif altId == defaultGrip then
						bad(`{altWhere}: is the default grip; an alternate must differ`)
					end
					if type(alt) ~= "table" then
						bad(`{altWhere}: must be a table`)
					else
						if stances[alt.StanceId] == nil then
							bad(
								`{altWhere}: StanceId {tostring(alt.StanceId)} is not a known stance`
							)
						end
						if alt.Grip ~= nil then
							checkGrip(alt.Grip, altWhere)
						end
						checkMoveset(alt.Moveset, altWhere)
					end
				end
			end
		end
	end
	return #errors == 0, errors
end

local VALIDATORS: { { Kind: string, Required: boolean?, Run: (any) -> (boolean, { string }) } } = {
	{
		Kind = "worlds",
		Required = true,
		Run = function(c)
			return Schema.validateWorlds(c.worlds)
		end,
	},
	{
		Kind = "config",
		Required = true,
		Run = function(c)
			return Schema.validateConfig(c.config, c.worlds)
		end,
	},
	{
		Kind = "hub",
		Run = function(c)
			return Schema.validateHub(c.hub)
		end,
	},
	{
		-- The player's animation slots (Content/Animations/Player.luau).
		Kind = "animations",
		Run = function(c)
			return AnimationCore.validateSet(c.animations)
		end,
	},
	{
		Kind = "scenarios",
		Run = function(c)
			return Schema.validateScenarios(c.scenarios, c.chunks)
		end,
	},
	{
		Kind = "chunks",
		Run = function(c)
			if c.manifest == nil then
				return true, {}
			end
			return Schema.validateChunks(c.chunks, c.manifest)
		end,
	},
	{
		Kind = "chunks",
		Run = function(c)
			-- The other half of the chunk story: which ROUTE each world takes to
			-- a map. Separate entry because it reads worlds as well.
			if c.manifest == nil then
				return true, {}
			end
			return Schema.validateMaps(c.worlds, c.chunks, c.manifest)
		end,
	},
	{
		Kind = "menu",
		Run = function(c)
			return Schema.validateHubMenu(c.menu, c.config)
		end,
	},
	{
		Kind = "codes",
		Run = function(c)
			return Schema.validateCodes(c.codes)
		end,
	},
	{
		Kind = "cinematics",
		Run = function(c)
			return Schema.validateCinematics(c.cinematics)
		end,
	},
	{
		Kind = "palettes",
		Run = function(c)
			if c.menu == nil then
				return true, {}
			end
			return Schema.validatePalettes(c.palettes, c.menu)
		end,
	},
	{
		Kind = "events",
		Run = function(c)
			return Schema.validateEvents(c.events, c.worlds)
		end,
	},
	{
		Kind = "props",
		Run = function(c)
			return Schema.validateProps(c.props, c.chunks or {}, c.worlds)
		end,
	},
	{
		Kind = "fixtures",
		Run = function(c)
			return Schema.validateFixtures(c.fixtures, c.chunks or {}, c.worlds)
		end,
	},
	{
		Kind = "portals",
		Run = function(c)
			return Schema.validatePortals(c.portals, c.chunks or {}, c.worlds)
		end,
	},
	{
		-- The sky roster (Content/Hub/SkyCreatures) against the SkyLife class profiles.
		Kind = "skyCreatures",
		Run = function(c)
			if c.config == nil then
				return true, {}
			end
			return Schema.validateSkyCreatures(c.skyCreatures, c.config.HubLayout.V2.SkyLife)
		end,
	},
	{
		Kind = "lootPools",
		Run = function(c)
			return Schema.validateLoot(c.lootPools, c.worlds)
		end,
	},
	{
		Kind = "weapons",
		Run = function(c)
			return Schema.validateWeapons(c.weapons, c.stances or {}, c.config)
		end,
	},
}

--- Validates a bundle of content and RAISES on any error, because a server
--- that boots on malformed content is worse than one that refuses to.
--- Build spec §1.2 -- this is boot step 1.
function Schema.validateAll(content: { [string]: any }): ()
	local allErrors = {}

	for _, entry in VALIDATORS do
		local supplied = content[entry.Kind]
		if supplied == nil then
			if entry.Required then
				table.insert(
					allErrors,
					`content bundle is missing '{entry.Kind}', which is required to boot`
				)
			end
			continue
		end
		local _, errors = entry.Run(content)
		for _, e in errors do
			table.insert(allErrors, e)
		end
	end

	if #allErrors > 0 then
		error("LUCKBOUND content validation failed:\n  - " .. table.concat(allErrors, "\n  - "), 0)
	end
end

return Schema
