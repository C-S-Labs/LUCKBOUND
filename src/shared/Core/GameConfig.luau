--!strict
-- EVERY tunable number in LUCKBOUND lives here. Build spec §6.
-- Rule: if a designer might want to change it, it belongs in this file.
-- A magic number inside a System is a spec violation.

local Freeze = require(script.Parent.Freeze)
local deepFreeze = Freeze.deep

-- === THE WORLD SCALE ===
-- Owner-directed 2026-09-21, after measuring the hub against a player.
--
-- The authored Crossroads shipped at Prefab.Scale 2.0, and at that scale the
-- shop counters stood 6.00 studs and the railings 6.70 against a character
-- that is about 5 studs tall. You could not see over either. Three
-- independent human-scale props agreed the set dressing was twice the size it
-- should be -- the delivery was measured against the BRIEF rather than
-- against a person, and the brief's stud assumption was off.
--
-- So the whole world is halved, through this one number. Every distance below
-- that positions something on or around the authored shell is derived from it,
-- and so are the two prefab scales in Content/Hub/Crossroads. The test suite
-- pins the coupling from the other end: the authored mesh's own measurements,
-- times the prefab scale, must equal the layout numbers here. Change this
-- alone and four tests fail by name.
--
-- 1.0 restores the world exactly as it shipped before this change.
local WORLD_SCALE = 0.5

local GameConfig = {
	ChunkRuntime = {
		PortalCooldownSeconds = 2,
		TriggerSlackStuds = 1.5,
		GateOpenSeconds = 1.4,
		StreamTimeoutSeconds = 3,
	},
	-- Gates content by phase. Worlds with EnabledInPhase > CurrentPhase are
	-- excluded from the roll pool without being deleted. Bump to 2 / 3 to
	-- light up Phase 2 and 3 content.
	CurrentPhase = 1,

	Fate = {
		-- === TRUE RNG ===
		-- The roll is never weighted by player state. Fate is a progression and
		-- score stat; it does not buy better odds. After the scripted onboarding
		-- below, every roll is an honest draw over the enabled pool.
		--
		-- The weighting hook still exists in FateCore but is OFF. Flipping this
		-- to true re-enables the Master Spec §4 "influence your rolls" ladder.
		-- Do not flip it without an explicit design decision.
		FateInfluencesOdds = false,
		WeightBonusPerLevel = 0.04, -- inert while FateInfluencesOdds = false
		WeightBonusCap = 2.0, -- inert while FateInfluencesOdds = false

		-- === SCRIPTED ONBOARDING ===
		-- Rolls 1..#OnboardingSequence are forced, in order. Roll #(n+1) onward
		-- is pure chance, forever.
		--
		-- Two rules shape this sequence:
		--
		-- 1. IT NEVER HANDS OUT A MYTHIC. A guaranteed top tier devalues the
		--    top tier permanently, and the Fatebreak announcement (§12) depends
		--    on Mythic meaning something. The arc peaks on Epic at roll 8;
		--    Astral Reach must be earned from honest odds.
		--
		-- 2. IT APPROXIMATES THE REAL ODDS. Counted out, this is 9 Common,
		--    1 Uncommon, 4 Rare, 1 Epic -- 60/7/27/7 against true RNG's
		--    60/15/15/7/3. A front-loaded parade of rares followed by a wall of
		--    Commons would make roll 16 feel like a punishment. Ending on a
		--    Common means the handover is continuous: the player has already
		--    felt what normal is.
		--
		-- The valleys are the point. Rares land at 3, 6, 11 and 14 with Commons
		-- between them, so each one reads as a lift rather than an entitlement.
		--
		-- Slot 5 is Ethereal Scape (Uncommon), added when that world was. It
		-- does three things at once: it teaches the second rung of the ladder,
		-- it guarantees every player SEES the map-generation test biome inside
		-- the first minute instead of waiting on a 15% draw, and it drops the
		-- scripted Common share from 66.7% to 60.0% -- which is exactly the
		-- true rate, so the handover at roll 16 is now seamless rather than
		-- merely close. The arc still peaks on Epic at roll 8 and still never
		-- hands out a Mythic; D-9 is extended, not reversed.
		OnboardingSequence = {
			"VERDANT_VALLEY", -- 1  Common -- tutorial
			"VERDANT_VALLEY", -- 2  Common -- establish the baseline
			"EMBERFALL", -- 3  Rare   -- first lift
			"VERDANT_VALLEY", -- 4  Common -- back to normal, so 5 reads as a lift
			"ETHEREAL_SCAPE", -- 5  UNCOMMON -- the small lift; teaches tier 2
			"EMBERFALL", -- 6  Rare   -- rare is real, not a fluke
			"VERDANT_VALLEY", -- 7  Common
			"SKY_CITADEL", -- 8  EPIC   -- the peak of the arc
			"VERDANT_VALLEY", -- 9  Common
			"VERDANT_VALLEY", -- 10 Common
			"EMBERFALL", -- 11 Rare
			"VERDANT_VALLEY", -- 12 Common
			"VERDANT_VALLEY", -- 13 Common
			"EMBERFALL", -- 14 Rare   -- last lift before the handover
			"VERDANT_VALLEY", -- 15 Common -- end on baseline, so roll 16 is continuous
		},

		-- Only the first few rolls are a genuine tutorial, so only those get
		-- short expeditions. The rest of the onboarding arc runs at full length
		-- -- 15 short expeditions would be a different game.
		ShortExpeditionRolls = 3,
		OnboardingExpeditionSeconds = 100,

		RollCooldownSeconds = 3.0, -- D-3
		MaxRollDistance = 140 * WORLD_SCALE, -- studs from RollAnchor; scaled with the plinth
		RollHistoryCap = 50, -- D-6

		-- Phase 1 pool weights, keyed by world Id. Used only while CurrentPhase
		-- is 1. Set to nil to use each world's canonical full-game RollWeight.
		-- Sums to 10000, so these read directly as percentages:
		-- Common 60%, Uncommon 15%, Rare 15%, Epic 7%, Mythic 3%.
		--
		-- Adding a fifth world forced a renormalisation -- the set has to keep
		-- summing to 10000 or the numbers stop reading as percentages. The
		-- 5 points came off Verdant Valley (70 -> 60) and Emberfall (20 -> 15)
		-- rather than off the top tiers, because Epic and Mythic rates are the
		-- ones a player forms an opinion about and they are unchanged.
		PrototypeWeights = {
			VERDANT_VALLEY = 6000,
			ETHEREAL_SCAPE = 1500,
			EMBERFALL = 1500,
			SKY_CITADEL = 700,
			ASTRAL_REACH = 300,
		},
	},

	Progression = {
		-- Fate points required to reach level n is BaseCost * n ^ Exponent.
		BaseCost = 100,
		Exponent = 1.35,
		MaxLevel = 100,

		Rewards = {
			ExpeditionCompleted = 25,
			BossDefeated = 60,
			DiscoveryFound = 15,
			FirstTimeWorld = 40,
		},
	},

	Expedition = {
		-- THE PHASE 2 SWITCH. Build spec §7 excludes expedition entry from
		-- Phase 1; this flag is the amendment that opens it (spec §7.1), and
		-- turning it off returns the game to Phase 1 behaviour exactly -- the
		-- Gate's prompt disappears and Expedition_RequestEnter is dropped.
		Enabled = true,
		-- Server-owned templates; disable to retain the synchronous asset fallback.
		AssetPreparationEnabled = true,
		AssetPreparationWorkers = 6,
		AssetPreparationDiagnostics = false,
		-- Presentation may arrive after playable geometry; sampling remains legacy.
		DeferredAtmosphere = true,
		AtmosphereRayBudget = 128,
		AtmosphereCacheEntries = 128,

		-- D-7: PDF §6 says 12 minutes. Flagged as likely too long for a
		-- proof-of-concept tester; revisit before Phase 2 playtests. A world
		-- may override it (WorldDefinition.DurationSeconds) and Ethereal Scape
		-- does, at 300.
		DefaultDurationSeconds = 720,
		ReturnGraceSeconds = 10,

		-- Build spec §7.8. What a run pays when the boss was NOT cleared, as a
		-- fraction of the full Fate award. Placeholder for playtest tuning.
		EarlyExitFraction = 0.5,

		-- Generated maps are built high above the hub rather than beside it.
		-- The hub's scenery reaches HubLayout.VisualExtent (4000 studs) in the
		-- X/Z plane, so anything at ground level would be visible from the
		-- Crossroads; 20000 studs up is out of every sightline and out of fog
		-- range in both directions.
		StageOrigin = Vector3.new(0, 20000, 0),
		-- Concurrent expeditions are spaced along +X. Wider than any layout
		-- can span (a path-length-8 map is ~6000 studs) with room to spare.
		StageSpacing = 12000,
		MaxConcurrent = 12,

		-- Default map size. A world overrides it with MapPathLength.
		PathLength = 8,
		-- How far a branch off a spare mouth runs before it dead-ends in a
		-- cap. Owner-directed 2026-09-23: an intersection whose side mouths
		-- are capped where they stand is not an intersection. 0 restores that.
		BranchLength = 2,
		-- How ChunkLoader finds which way a delivered mesh faces: a ray just
		-- inside each socket's mouth (Inset studs), cast from Height above the
		-- walk plane, must land within Tolerance of it. Visual only -- the
		-- layout and its randomness are decided before this runs.
		-- Tolerance 6: the kit reference puts the SKYWAY deck at 0..3.2, so 3
		-- sat on the edge of rejecting a correct turn.
		-- Inset 2: a bridge reaches the tile edge; an island deck usually stops
		-- short of it, so probing right at the edge is what separates them.
		SocketProbe = { Inset = 2, Height = 20, Tolerance = 6, EdgeMargin = 8 },
		-- No piece more than this many times per map (caps excepted), and never
		-- twice in a row. Owner-directed 2026-09-23: repeats read as messy.
		MaxRepeats = 2,

		-- === Scenario layer (build spec §7.3) ====================
		-- RESTORED 2026-09-23. This block was silently deleted by merge
		-- f9dec00 -- a conflict hunk resolved in favour of the other side --
		-- and nothing noticed, because ScenarioCore had no runtime caller and
		-- only the test suite read these. Schema.validateConfig now requires
		-- all three, so losing them again is a BOOT error rather than a
		-- crash 400 tests into a run.
		-- What HAPPENS in a chunk, decided separately from which chunk it is.
		-- Every number here is a pacing dial, which is exactly why none of
		-- them live in ScenarioCore.
		--
		-- How often Fate overrides ordinary weighting and picks from the rare
		-- band regardless of pacing. The brief asks for "uncommon enough to
		-- feel special"; at 6% a five-room run sees one about a quarter of the
		-- time, which is rare enough to be worth mentioning and common enough
		-- that players learn it exists. Set 0 to switch Fate intervention off.
		FateInterventionChance = 0.06,
		-- How many recent (chunk, scenario) PAIRS to remember when damping
		-- repeats. Pairs, not chunk ids: a place reappearing is fine when
		-- something different happens in it.
		ScenarioRecentMemory = 6,
		-- Fraction of the path after which the rare band unlocks and uncommon
		-- is favoured. Below it a run stays legible; above it, it escalates.
		ScenarioEscalateFrom = 0.4,
		-- The scenario layer draws from its own stream, offset well past the
		-- assembly attempts, so adding or removing a scenario can never shift
		-- which CHUNKS a seed picks. Keep it larger than AssemblyAttempts.
		ScenarioStreamOffset = 1000,
		-- Hang one SIDE pocket off a spare socket when a kit has one (Biome
		-- Blueprint §6). Off returns maps to exactly the critical path.
		IncludeSide = true,
		-- A layout can legitimately fail when the path folds back on itself;
		-- that is seed-dependent, so try a few before rejecting. 5 attempts
		-- succeeds ~98% of the time -- see docs/MODULAR_MAPS.md.
		-- 12 since §7.7 (2026-09-27): a blueprint map is bigger and collides more often.
		-- Only a FAILED attempt consumes another, so a seed that already built is unchanged.
		AssemblyAttempts = 12,

		-- ENTRY LIVES ON THE FATE ENGINE. Owner-directed 2026-09-21: the
		-- staircase up to the portal is not modelled yet, but the teleport
		-- and the biome scripts need testing now -- so the portal is
		-- enterable from the dais and the stairs become art rather than a
		-- blocker.
		--
		-- This is the direction STATUS already records ("the Engine portal is
		-- to become the way into biomes"), arriving early and without the
		-- "keep this biome?" step, which still needs a spec amendment.
		EntryAtEngine = true,
		-- A different key from ROLL: both prompts stand on the same dais and
		-- every ProximityPrompt defaults to E. Checked against
		-- Constants.HOTKEY_NAMES like every other key in content.
		EntryPromptKey = "F",

		EntryCooldownSeconds = 2.0,
		-- Studs from the Expedition Gate's portal plane. Generous, because the
		-- Gate platform is 290x240 and the prompt is the real affordance --
		-- this check exists to stop remote-spam from spawn, not to be precise.
		MaxEntryDistance = 260 * WORLD_SCALE,

		-- Blockout geometry for a chunk whose mesh is still PLACEHOLDER.
		FloorThickness = 8,
		RimHeight = 10,
		RimThickness = 6,
		SocketMarkerHeight = 26,
		SpawnHeight = 10, -- above a chunk floor, when placing the character

		TimerSyncSeconds = 5,
		-- How far away a rift's prompt (entrance and exit) can be used from.
		-- Must exceed the rift's scar radius (Rift.Blockout.*.ScarRadius) or
		-- the way home is unusable from on top of it -- the same mistake the
		-- Expedition Gate shipped with. Asserted by test.
		ReturnPromptDistance = 40,

		-- === EXPEDITIONS AS THEIR OWN SERVER ================================
		-- Owner-directed 2026-09-22 (build spec §7.2): entering the centre
		-- portal starts a NEW Roblox server for the expedition, and a party
		-- leader entering brings the whole party into that same server.
		--
		-- "AUTO" teleports on a live server and builds in place in Studio,
		-- where TeleportService cannot run -- so a Studio test still walks
		-- the whole loop, parties included, just without the hop.
		-- "TELEPORT" and "IN_PLACE" force one or the other.
		InstanceMode = "AUTO",
		-- The place the expedition server runs. 0 means THIS place: a
		-- reserved server of the hub's own place, which boots, sees it is a
		-- reserved server, and becomes an expedition host instead of a hub.
		-- One place file, one Rojo project, nothing extra to publish. Set a
		-- real place id here only if expeditions ever move to a place of
		-- their own in the same universe.
		InstancePlaceId = 0,
		-- The place players are sent back to. 0 means the place this server
		-- is running, which is right while hub and expedition share one.
		HubPlaceId = 0,
		-- How long the expedition's manifest lives in MemoryStore. Only has
		-- to outlast the teleport; generous so a slow hop never strands a
		-- party on a server that cannot find out what it is for.
		ManifestTtlSeconds = 900,
		-- How long a freshly booted expedition server keeps asking for its
		-- manifest before giving up and sending everyone home.
		ManifestWaitSeconds = 20,
		ManifestPollSeconds = 1,
		TeleportAttempts = 3,
		TeleportRetrySeconds = 1.5,
		-- Party members arrive a few studs apart rather than inside one
		-- another. Radius of the ring they are placed on.
		ArrivalSpreadStuds = 6,
	},

	-- === PARTIES =========================================================
	-- Owner-directed 2026-09-22. The roll stays personal; a party travels on
	-- its LEADER's roll, so everyone enters the same world, seed and map.
	Party = {
		Enabled = true,
		MaxSize = 4,
		-- An unanswered invite lapses rather than sitting in someone's list
		-- forever. Long enough to finish a roll reveal and answer.
		InviteExpirySeconds = 60,
		-- Spam guard on Party_Request, same fixed-window limiter as travel.
		RequestsPerMinute = 40,
		-- After an expedition, members come home in one teleport and the
		-- party is rebuilt when they land. A member who has not arrived
		-- within this long is no longer waited for.
		ReuniteWindowSeconds = 120,
	},

	-- === WORLD SCALE ===
	-- A Roblox character is about 5 studs tall and walks 16 studs/second by
	-- default. Those two numbers decide everything here.
	--
	-- THE BUDGET. Traversal must stay under ~20 seconds to any hub location.
	-- Measured centre-to-centre:
	--
	--   hub Ø    zone r    @16      @32      @40
	--     120        42    2.6s     1.3s     1.1s   (the old hub -- 24 chars across)
	--    1200       420   26.2s    13.1s    10.5s   <- chosen
	--    2000       700   43.8s    21.9s    17.5s
	--    4000      1400   87.5s    43.8s    35.0s   (unwalkable at any sane speed)
	--
	-- So the PLAYABLE footprint is 1200 studs and movement is doubled to 32.
	-- The world still READS as 4000+ studs across, because the floating
	-- islands and skybox extend far past anything you can walk to. Big world,
	-- short walks -- they are separate numbers and must not be conflated.
	--
	-- Centre-to-centre overstates the real walk: from the edge of the Fate
	-- Engine platform to the edge of a zone is about 140 studs, roughly 4.4s.
	Scale = {
		CharacterHeight = 5, -- reference only; Roblox R15 is ~5 studs
		-- 32 -> 24. The doubling existed because the world was twice player
		-- scale: a 1150-stud hub needed a 2x walk to stay inside the budget,
		-- and at WORLD_SCALE that compensation comes off with it.
		--
		-- Not all the way to Roblox's 16, and the reason is Ethereal Scape:
		-- the biomes are authored at PLAY scale and were always correct, so
		-- they were sized against this number rather than against the
		-- oversized hub. Dropping to 16 would turn a 95-second traverse into
		-- 142 and make an authored map read as a hike. 24 keeps the hub brisk
		-- (8.3s centre to district, well inside the 20s budget) and leaves
		-- the biomes as they were designed.
		WalkSpeed = 24,
		MaxTraversalSeconds = 20, -- hard budget, asserted by test
	},

	-- Hub geometry. Biome Blueprint §2.1 and §7.3: named anchors live here and
	-- are never re-derived per script, so the axis mapping is confirmed once in
	-- Studio and locked. Roblox is Y-up, so "compass" is the X/Z plane:
	--   NORTH = -Z, SOUTH = +Z, EAST = +X, WEST = -X, UP = +Y.
	-- Visual detail (materials, palette, props) lives in Content/Hub/Crossroads.
	-- Client-side hub animation. These exist because the hub animator runs
	-- every frame on every player's machine, including the low-end phones the
	-- §6 checklist budgets for, and the first authored playtest already
	-- reported it "slightly choppy" in Studio on a desktop.
	Effects = {
		-- Beyond this, a part stops animating entirely. The hub is 1150 studs
		-- across and scenery reaches 4000, so most of what is tagged is off
		-- screen or a speck for most of the session.
		AnimationDistance = 700 * WORLD_SCALE,
		-- How often the distance check itself runs. Doing it per part per
		-- frame would cost more than the animation it is protecting.
		CullIntervalSeconds = 0.5,
		-- Size and Transparency are far more expensive to write than CFrame --
		-- a Size change on a MeshPart re-scales the mesh. 20 Hz is
		-- indistinguishable from 60 for a slow breath and a third of the work.
		SlowUpdateSeconds = 0.05,
	},

	HubLayout = {
		-- Read by Content/Hub/Crossroads so the authored mesh and the numbers
		-- that position things on it can never disagree about the scale.
		WorldScale = WORLD_SCALE,

		-- 1200 was one playtest ago. The owner's verdict on walking it was
		-- "much better, could be slightly smaller, perhaps just a tad" -- so
		-- 50 studs came off the diameter rather than a wholesale re-tune.
		HubDiameter = 1150 * WORLD_SCALE, -- playable extent
		VisualExtent = 4000 * WORLD_SCALE, -- how far scenery reaches; not walkable
		PlazaRingWidth = 200 * WORLD_SCALE,
		WalkwayWidth = 44 * WORLD_SCALE,
		-- 6 -> 1.5. The authored dais is only ~2 studs proud of the hub floor
		-- (its 4.21 raw thickness at Prefab.Scale), so walkways raised 6 ran
		-- OVER the top of it and buried the platform the Engine stands on --
		-- reported from the second authored playtest. The deck now sits just
		-- under the dais lip and the player steps up onto it.
		WalkwayRaise = 1.5 * WORLD_SCALE, -- studs above the lower plaza ring

		ProcessionalWidth = 72 * WORLD_SCALE, -- the shop approach is wider
		-- 400, not 420: the plaza lost 25 studs of radius and a zone platform
		-- must not hang off the edge of the floor it stands on. Furthest
		-- platform edge is now 400 + 160 = 560 against a 575-stud plaza.
		ZoneRingRadius = 400 * WORLD_SCALE, -- centre of hub → centre of a compass zone

		-- THE CROSSROADS v2 (2026-09-23). Used when HUB_CROSSROADS_V2 is in the
		-- place; the old authored shell and the blockout remain the fallback.
		-- Positions come from Content/Hub/CrossroadsV2 (its districts sit at
		-- 218, not ZoneRingRadius, which still describes the old shell).
		V2 = {
			Enabled = true,
			DeckHeight = 0.5, -- a district's floor above the plaza
			SignLift = 34, -- a district's name, above its deck
			-- Labels in the new hub; the zone ids stay as they are.
			Names = {
				HALL_OF_LEGENDS = "Hall of Champions",
				DISCOVERY_ARCHIVE = "Archives",
				EXPEDITION_GATE = "Shop",
				TRAINING_GROUNDS = "Training Grounds",
			},
			-- The islands round the hub (Core/SkyLayout places them). Their size
			-- GROWS with distance (the creatures are huge): the scale factor rises from
			-- ScaleNear at RadiusMin to ScaleFar at RadiusMax along ScaleCurve, +/-
			-- ScaleJitter. They are SPREAD OUT: MinGap between two islands' bounding
			-- cylinders (waived when they are VGap apart vertically), heights are staggered
			-- over HeightMin..HeightMax, and LaneCount diameters of corridors LaneWidth wide are
			-- kept free of islands so a colossal can reach the hub, pass under it and over it.
			Backdrop = {
				Count = 16, -- islands attempted; crowded seeds seat fewer (about 9 of 16)
				RadiusMin = 1800,
				RadiusMax = 3000,
				HeightMin = -700,
				HeightMax = 60,
				ScaleNear = 1,
				ScaleFar = 2.2,
				ScaleCurve = 1.2,
				ScaleJitter = 0.12,
				MinGap = 350,
				VGap = 250,
				HubClear = 1400, -- an island's near edge stays this far from the hub axis (room for a colossal to circle the hub inside it)
				LaneCount = 2, -- diameters: 2 means four radial corridors, each opposite another
				LaneWidth = 1450,
				Tries = 80,
				Shrink = 0.92, -- every ShrinkEvery failed tries the island is drawn smaller
				ShrinkEvery = 15,
				Shape = 0.9, -- bounding cylinder = this fraction of the box (as SkyLife.Driver.ObstacleShape)
			},
			-- THE SKY BEYOND (HUB_SKY). The cloud sea is the cloud props' own
			-- puffs as wide banks, in two drifting layers; the far range is the
			-- backdrop chunks again, huge and darkened, so the islands have a
			-- horizon behind them.
			CloudSea = {
				{
					Count = 30,
					Y = -340,
					RadiusMax = 2100,
					ScaleMin = 1.3,
					ScaleMax = 2.4,
					Drift = 0.004,
				},
				{
					Count = 12,
					Y = -250,
					RadiusMax = 1600,
					ScaleMin = 0.9,
					ScaleMax = 1.6,
					Drift = -0.006,
					Detail = 2,
				},
			},
			FarRange = {
				Count = 14,
				RadiusMin = 5200,
				RadiusMax = 6400,
				HeightMin = -520,
				HeightMax = -120,
				ScaleMin = 2.8,
				ScaleMax = 3.8,
				Tint = Color3.fromRGB(116, 104, 150),
			},
			Moon = {
				Azimuth = 40,
				Elevation = 26,
				Distance = 4200,
				Scale = 6.5,
				Color = Color3.fromRGB(240, 230, 252),
			},
			Planet = { Azimuth = 205, Elevation = 32, Distance = 4700, Scale = 5 },
			Ring = {
				Height = 430,
				Spin = 0.04,
				BeamFrom = 60,
				GlyphA = Color3.fromRGB(124, 245, 224),
				GlyphB = Color3.fromRGB(182, 131, 255),
			},
			-- THE LIVING SKY (docs/design/SKY_ECOSYSTEM_CONTRACT.md 4.2, 4.3).
			-- Creatures (Content/Hub/SkyCreatures) are spawned per CLASS: the
			-- class profile below IS their behaviour; nothing is per-species.
			-- Every field is read by Core/FlightCore (the kinematics) or
			-- SkyTraffic / HubV2.buildSky; Util/Schema.validateSkyCreatures
			-- checks the shape at boot. Heights are relative to the hub deck;
			-- speeds are studs/second; angles radians.
			SkyLife = {
				-- extra prop libraries (files in assets/rbxm/props) searched for creature meshes
				CreatureLibraries = {
					"HUB_CREATURES_SMALL",
					"HUB_CREATURES_MID",
					"HUB_CREATURES_COLOSSAL",
					"HUB_CREATURES_COLOSSAL2",
				},
				HubRadius = 330, -- the hub's reach from its axis (districts + plaza); keep-outs below are this plus a margin
				MaxParts = 40, -- moving sub-meshes per creature (the contract allows a colossal 12)
				ClassOrder = { "TINY", "SMALL", "MEDIUM", "LARGE", "COLOSSAL" },
				-- Kinematics shared by every class (FlightCore.advance / tick).
				Flight = {
					TurnSpeedFloor = 0.3, -- lowest speed/cruise ratio used for turn rate (a near-stopped creature still turns)
					TurnSpeedCeil = 1.5,
					PitchRateScale = 0.5, -- pitch changes at this fraction of the yaw rate
					OppositeEpsilon = 0.05, -- "dead astern" window, rad
					BankSmoothing = 3, -- 1/s
					SlowAngle = 1.2, -- heading error (rad) at which the speed goal is fully eased down
					SpeedChangeMin = 5,
					SpeedChangeMax = 15,
					CounterChance = 0.3, -- chance a creature circulates the other way round the hub
					-- keep-out steering: margin = Margin + TurnScale x turn radius + Lead x speed
					KeepOutMargin = 20,
					KeepOutTurnScale = 0.9,
					KeepOutLead = 1.5,
					KeepOutRoofMargin = 10, -- extra height over a crossable roof
					KeepOutPush = 1.5, -- outward push at full depth
					KeepOutClimb = 1.5,
					KeepOutWeight = 6,
					KeepOutFloor = 0.4, -- fraction of the weight applied at the edge of the margin
					SeparationFalloff = 1,
					SeparationStrength = 2.5,
					-- waypoints
					WaypointPad = 15,
					WaypointTries = 24,
					AcrossChance = 0.15, -- straight across, over or through the hub
					AcrossSpread = 0.6,
					BackChance = 0.15, -- doubling back
					BackMin = 0.4,
					BackMax = 1.2,
					OnwardMin = 0.3,
					OnwardMax = 1.1,
					RetryAngleMin = 0.2,
					RetryAngleMax = 0.6,
					FallbackAngle = 0.5,
					ArriveTurnScale = 0.8, -- arrived = within max(ArriveMin, this x turn radius)
					StuckSeconds = 8,
					LeashStart = 0, -- beyond RMax x (1 + this) a creature is drawn back toward its band ...
					LeashRange = 0.15, -- ... at full strength this far (x RMax) beyond that
					LeashWeight = 12,
					CircleSeconds = 20, -- circling check window ...
					CircleTurns = 2.5, -- ... more turns than this ...
					CircleSpan = 4, -- ... without getting further than this x its turning circle (min CircleSpanMin) = circling
					CircleSpanMin = 15,
					ArriveRadiusScale = 1.5, -- a waypoint is reached within this x the real turning radius at the current speed
					RescueSeconds = 45, -- progress check window: a flier that gets almost nowhere is re-entered ...
					RescueSpeedFrac = 0.25, -- ... if it covered less than this fraction of its slowest cruise
					StuckTurnScale = 3, -- ... plus this x (turn radius / speed): the time to come round
					GuardMargin = 4, -- the hard stop keeps this much beyond the body's own sphere
					LegPad = 20, -- extra clearance a waypoint leg keeps from obstacles
					RelocateTries = 40, -- tries to find a clear start or arrival
					FallbackReach = 2, -- no clear waypoint: straight on this x the turn radius ...
					FallbackClimb = 0.3, -- ... climbing at this slope
					OverpassLead = 1.2, -- overpass entry sits this x the turn radius outside the keep-out edge
					OverpassPitchUse = 0.6, -- fraction of MaxPitch an overpass climb may use
					PassTries = 24, -- entry bearings tried for an over- or underpass
					PassSlack = 0.7, -- the climb or dive to the pass level may use only this fraction of the run (pitch lags)
					PassSpread = 0.1, -- rad: how far off straight across the hub the exit may be (it follows a lane)
				},
				-- Obstacle avoidance (FlightCore.obstacleSteer): look-ahead = turn radius x TurnScale
				-- + speed x Lead + SizeScale x the obstacle's radius, sampled at Samples points.
				Avoid = {
					TurnScale = 1.6,
					Lead = 6,
					SizeScale = 0.5,
					Samples = 8,
					Weight = 6,
					Floor = 0.5,
					HoldScale = 0.6, -- steer persists this x the turn time (turn radius / speed) after the obstacle leaves the look-ahead
					RiseScale = 0.3, -- and builds up in this fraction of that
					ActiveSteer = 0.5, -- a remaining steer above this still counts as threatened (eases speed)
					PocketRatio = 0.35, -- pushed both ways (net below this x the total): turn back
					VerticalBias = 0.5, -- go over/under when that exit is this x as short as the sideways one
				},
				-- The client driver (SkyTraffic).
				Driver = {
					ScanSeconds = 0.15, -- between one creature's look-ahead casts
					MaxCast = 1000, -- Roblox refuses a shapecast longer than 1024
					ScanReachSeconds = 3,
					ScanTurnScale = 1.5,
					ScanSphereScale = 0.7,
					ScanSphereMin = 2,
					ScanSphereMax = 200,
					AvoidBase = 0.5,
					AvoidGain = 2.5,
					AvoidClimb = 0.6,
					AvoidReplanUrgency = 0.4,
					ReplanAngle = 0.35, -- x pi, when a waypoint is behind an obstacle
					MaxDt = 0.1,
					SettleSeconds = 2, -- let HubEffects mark what the device hides
					AdoptSeconds = 0.5,
					HiddenY = -100000, -- where a creature that is away is parked
					ObstacleShape = 0.9, -- an island's bounding cylinder is this fraction of its box (meshes do not fill the corners)
				},
				-- Sub-part animation (the Kinds Flap, Spin, Flicker, Pulse; gaits).
				Gait = {
					SpeedGain = 0.6, -- beat rate rises with speed ...
					ClimbGain = 1, -- ... and with climb
					BeatMin = 0.4,
					BeatMax = 2.2,
					GlideAmpFloor = 0.08, -- wing amplitude while coasting
					AmpSmoothing = 2.5,
					IdleSmoothing = 2,
					FlickerDepth = 0.35,
					AccelSmoothing = 1.5,
					ApproachFlare = 0.4, -- flare level while on the final approach
					FlareSmoothing = 2.5,
				},
				-- Layered creature animation (Core/CreatureMotionCore), per class: mass appropriate.
				-- Stroke*: asymmetric wing beat (fast down, slow up). Noise*: per-part wobble.
				-- Inertia*: tails/tendrils trail behind turns, climbs and acceleration, each
				-- segment FollowTau seconds behind the one before it. Thrust*: jelly-like pulse bursts.
				Motion = {
					StrokeSign = 1, -- +1: a positive hinge angle swings a wing DOWN (flip if Studio shows the beat inverted)
					PitchRef = 0.15, -- rad/s of pitch change counted as a full climb signal
					LimitKnee = 0.25, -- soft clamp of a part's `limit` range: saturation begins this fraction of the range from each end
					-- Spine locomotion (serpents, eels; CreatureMotionCore.newSpine): HeadAmp = the head's share of the wave
					-- amplitude (it grows toward the tail); StepsPerWave = trail samples per wavelength; Margin = extra trail kept.
					Spine = {
						HeadAmp = 0.5,
						StepsPerWave = 24,
						Margin = 1.25,
						TimeShare = 0.25,
						TravelShare = 1,
					},
					DragSpeed = 0.5, -- steady backward trail of loose parts at cruise speed
					Classes = {
						TINY = {
							DownFrac = 0.4,
							InputTau = 0,
							BurstDrag = 0.6,
							InertiaMax = 1.5,
							LooseRate = 1,
							LooseAmp = 1,
							DownPower = 1,
							GlideHold = 0.2,
							GlideBias = 0.25,
							ClimbBias = 0.2,
							FlareAmp = 0.35,
							HeaveScale = 0.06,
							HeaveMax = 0.5,
							PitchBeat = 0.05,
							NoiseAmp = 0.12,
							NoiseHz = 1.7,
							AmpScale = 0.85,
							RateScale = 1,
							InertiaGain = 1.2,
							FollowTau = 0.12,
							LookGain = 1.5,
							IdleInFlight = 0.7,
							ThrustHz = 2.5,
							ThrustGain = 0,
							AccelKick = 0,
							LegExtend = 1,
							HoverDangle = 0.2,
						},
						SMALL = {
							DownFrac = 0.4,
							InputTau = 0,
							BurstDrag = 0.6,
							InertiaMax = 1.5,
							LooseRate = 1,
							LooseAmp = 1,
							DownPower = 1.08,
							GlideHold = 0.2,
							GlideBias = 0.3,
							ClimbBias = 0.2,
							FlareAmp = 0.35,
							HeaveScale = 0.08,
							HeaveMax = 1.5,
							PitchBeat = 0.07,
							NoiseAmp = 0.12,
							NoiseHz = 1.2,
							AmpScale = 1,
							RateScale = 1,
							InertiaGain = 1.2,
							FollowTau = 0.2,
							LookGain = 1.5,
							IdleInFlight = 0.7,
							ThrustHz = 1.5,
							ThrustGain = 0,
							AccelKick = 0,
							LegExtend = 1,
							HoverDangle = 0.2,
						},
						MEDIUM = {
							DownFrac = 0.36,
							InputTau = 0,
							BurstDrag = 0.6,
							InertiaMax = 1.5,
							LooseRate = 1,
							LooseAmp = 1,
							DownPower = 1.3,
							GlideHold = 0.25,
							GlideBias = 0.35,
							ClimbBias = 0.25,
							FlareAmp = 0.4,
							HeaveScale = 0.16,
							HeaveMax = 5,
							PitchBeat = 0.13,
							NoiseAmp = 0.1,
							NoiseHz = 0.7,
							AmpScale = 1.35,
							RateScale = 1,
							InertiaGain = 1.3,
							FollowTau = 0.4,
							LookGain = 1.5,
							IdleInFlight = 0.7,
							ThrustHz = 0.6,
							ThrustGain = 0,
							AccelKick = 0,
							LegExtend = 1,
							HoverDangle = 0.15,
						},
						LARGE = {
							DownFrac = 0.34,
							InputTau = 0,
							BurstDrag = 0.6,
							InertiaMax = 1.5,
							LooseRate = 1,
							LooseAmp = 1,
							DownPower = 1.4,
							GlideHold = 0.5,
							GlideBias = 0.4,
							ClimbBias = 0.25,
							FlareAmp = 0.4,
							HeaveScale = 0.2,
							HeaveMax = 16,
							PitchBeat = 0.15,
							NoiseAmp = 0.1,
							NoiseHz = 0.4,
							AmpScale = 1.5,
							RateScale = 1.5,
							InertiaGain = 1.4,
							FollowTau = 0.9,
							LookGain = 1.5,
							IdleInFlight = 0.7,
							ThrustHz = 0.3,
							ThrustGain = 2,
							AccelKick = 1.5,
							LegExtend = 1,
							HoverDangle = 0.1,
						},
						COLOSSAL = {
							DownFrac = 0.34,
							DownPower = 1,
							InputTau = 2,
							BurstDrag = 0.12,
							InertiaMax = 0.6,
							LooseRate = 0.5,
							LooseAmp = 0.3,
							GlideHold = 0.5,
							GlideBias = 0.3,
							ClimbBias = 0.2,
							FlareAmp = 0,
							HeaveScale = 0.01,
							HeaveMax = 12,
							PitchBeat = 0.02,
							NoiseAmp = 0.15,
							NoiseHz = 0.08,
							AmpScale = 2,
							RateScale = 2.2,
							InertiaGain = 0.8,
							FollowTau = 3,
							LookGain = 1.5,
							IdleInFlight = 1,
							ThrustHz = 0.12,
							ThrustGain = 5,
							AccelKick = 1.5,
							LegExtend = 1,
							HoverDangle = 0,
						},
					},
				},
				-- Landing (small and medium creatures that are CanLand only).
				Perch = {
					ApproachDistance = 60, -- from the perch, at least; grows with turn radius
					ApproachTurns = 2.5, -- x turn radius
					ApproachSlope = 0.35, -- glide slope, rad
					ArriveRadius = 12,
					ArriveTurnScale = 0.8,
					SnapDistance = 1.5,
					LandSpeedMin = 2.5,
					LandSpeedGain = 0.6,
					ApproachSpeedScale = 0.6,
					AlignMax = 0.9, -- rad between heading and the perch when the final glide begins
					AbortSeconds = 6,
					HoldMin = 8,
					HoldMax = 25,
					TakeoffSeconds = 2.5,
					TakeoffPitch = 0.45,
					PerchTurnRate = 1.5, -- rad/s: turning on the perch to face out
					InitialDelayMin = 10,
					InitialDelayMax = 40,
					RetryDelayMin = 20,
					RetryDelayMax = 40,
					CooldownMin = 25,
					CooldownMax = 70,
					RestLiftScale = 0.5, -- body centre sits this x the body height above the perch surface
					MinHubDistance = 600, -- never perch this near the hub axis
					CastHeight = 400, -- the downward ray starts this far above the island
					Inset = 0.6, -- fraction of an island's half-extent a perch may be chosen within
					Tries = 4,
					NormalMinY = 0.7, -- the surface must be this flat
				},
				-- THE CLASS PROFILES.
				-- Min/Max/Detail: how many are drawn per server and at what graphics level.
				-- Radius/Height: the orbit band. Speed/Accel: cruise limits and how fast speed changes.
				-- TurnRadius*: turning circle = scale x body radius, clamped. MinSpeedScale: how far it eases
				-- off before a tight turn. HubClearance/OverheadMinY: the keep-out cylinder about the hub axis
				-- and the height over the deck at which it may be crossed (huge = never).
				-- CloseApproach: chance per waypoint of a pass over the local player.
				-- UpdateHz/ActivationRadius: beyond that distance from the camera the creature updates at UpdateHz.
				-- Flap/Glide: seconds beating / coasting; GlideChance per beat cycle; BeatScale multiplies the beat rate.
				-- PerchChance: per waypoint arrival, for CanLand species only. Presence: comes and goes (colossals).
				Classes = {
					TINY = {
						Min = 6,
						Max = 10,
						Detail = 1,
						SizeMin = 3, -- longest body dimension a creature of this class may have, studs
						SizeMax = 6,
						RadiusMin = 40,
						RadiusMax = 520,
						HeightMin = 55,
						HeightMax = 150,
						SpeedMin = 14,
						SpeedMax = 26,
						Accel = 18,
						TurnRadiusScale = 2,
						TurnRadiusMin = 6,
						TurnRadiusMax = 40,
						MaxBank = 0.9,
						MaxPitch = 0.7,
						MinSpeedScale = 0.6,
						HubClearance = 330,
						OverheadMinY = 40,
						CloseApproach = 0.3,
						CloseRadius = 35,
						CloseHeightMin = 42,
						CloseHeightMax = 70,
						SeparationScale = 2,
						UpdateHz = 10,
						ActivationRadius = 250,
						AvoidRadiusScale = 1.5,
						AvoidMargin = 8,
						ArriveMin = 12,
						PerchChance = 0.35,
						BeatScale = 1.15,
						FlapMin = 1.5,
						FlapMax = 4,
						GlideMin = 0.3,
						GlideMax = 0.8,
						GlideChance = 0.15,
					},
					SMALL = {
						Min = 4,
						Max = 7,
						Detail = 1,
						SizeMin = 9, -- longest body dimension a creature of this class may have, studs
						SizeMax = 14,
						RadiusMin = 80,
						RadiusMax = 600,
						HeightMin = 80,
						HeightMax = 170,
						SpeedMin = 22,
						SpeedMax = 38,
						Accel = 20,
						TurnRadiusScale = 2.5,
						TurnRadiusMin = 10,
						TurnRadiusMax = 60,
						MaxBank = 0.8,
						MaxPitch = 0.65,
						MinSpeedScale = 0.6,
						HubClearance = 330,
						OverheadMinY = 60,
						CloseApproach = 0.2,
						CloseRadius = 50,
						CloseHeightMin = 62,
						CloseHeightMax = 100,
						SeparationScale = 2,
						UpdateHz = 10,
						ActivationRadius = 350,
						AvoidRadiusScale = 1.4,
						AvoidMargin = 12,
						ArriveMin = 20,
						PerchChance = 0.25,
						BeatScale = 1,
						FlapMin = 2,
						FlapMax = 6,
						GlideMin = 1.5,
						GlideMax = 4,
						GlideChance = 0.5,
					},
					MEDIUM = {
						Min = 3,
						Max = 5,
						Detail = 2,
						SizeMin = 24, -- longest body dimension a creature of this class may have, studs
						SizeMax = 36,
						RadiusMin = 430,
						RadiusMax = 900,
						HeightMin = -20,
						HeightMax = 200,
						SpeedMin = 30,
						SpeedMax = 48,
						Accel = 14,
						TurnRadiusScale = 3,
						TurnRadiusMin = 24,
						TurnRadiusMax = 140,
						MaxBank = 0.6,
						MaxPitch = 0.55,
						MinSpeedScale = 0.65,
						HubClearance = 410,
						OverheadMinY = 20000,
						CloseApproach = 0,
						CloseRadius = 0,
						CloseHeightMin = 0,
						CloseHeightMax = 0,
						SeparationScale = 2,
						UpdateHz = 10,
						ActivationRadius = 500,
						AvoidRadiusScale = 1.3,
						AvoidMargin = 30,
						ArriveMin = 40,
						PerchChance = 0.15,
						BeatScale = 0.85,
						FlapMin = 3,
						FlapMax = 8,
						GlideMin = 3,
						GlideMax = 8,
						GlideChance = 0.6,
					},
					LARGE = {
						Min = 2,
						Max = 4,
						Detail = 2,
						SizeMin = 80, -- longest body dimension a creature of this class may have, studs
						SizeMax = 135,
						RadiusMin = 640,
						RadiusMax = 1000,
						HeightMin = -120,
						HeightMax = 180,
						SpeedMin = 15,
						SpeedMax = 28,
						Accel = 5,
						TurnRadiusScale = 3,
						TurnRadiusMin = 100,
						TurnRadiusMax = 360,
						MaxBank = 0.35,
						MaxPitch = 0.4,
						MinSpeedScale = 0.7,
						HubClearance = 590,
						OverheadMinY = 20000,
						CloseApproach = 0,
						CloseRadius = 0,
						CloseHeightMin = 0,
						CloseHeightMax = 0,
						SeparationScale = 1.6,
						UpdateHz = 8,
						ActivationRadius = 600,
						AvoidRadiusScale = 1.15,
						AvoidMargin = 30,
						ArriveMin = 60,
						PerchChance = 0,
						BeatScale = 0.7,
						FlapMin = 6,
						FlapMax = 14,
						GlideMin = 6,
						GlideMax = 16,
						GlideChance = 0.9,
					},
					COLOSSAL = {
						Min = 2,
						Max = 2,
						Detail = 2,
						SizeMin = 520, -- longest body dimension a creature of this class may have, studs
						SizeMax = 920,
						RadiusMin = 900,
						RadiusMax = 3200,
						HeightMin = -1100,
						HeightMax = 900,
						SpeedMin = 12,
						SpeedMax = 20,
						Accel = 1.5,
						SpawnOuter = 0.7,
						UnderExtentScale = 1,
						UnderDepth = 300,
						UnderpassChance = 0.5,
						TurnRadiusScale = 1.2,
						TurnRadiusMin = 350,
						TurnRadiusMax = 900,
						MaxBank = 0.12,
						MaxPitch = 0.3,
						MinSpeedScale = 0.75,
						HubClearance = 330,
						OverheadMinY = 500,
						CloseApproach = 0,
						CloseRadius = 0,
						CloseHeightMin = 0,
						CloseHeightMax = 0,
						SeparationScale = 1.2,
						UpdateHz = 4,
						ActivationRadius = 2500,
						AvoidRadiusScale = 1.2,
						AvoidMargin = 120,
						HubClearanceExtentScale = 1,
						OverheadExtentScale = 0.8,
						OverpassChance = 0.2,
						ArriveMin = 150,
						PerchChance = 0,
						BeatScale = 1,
						FlapMin = 12,
						FlapMax = 30,
						GlideMin = 10,
						GlideMax = 30,
						GlideChance = 1,
						-- EXACTLY ONE colossal is here at a time (Floor == Ceiling == 1, contract 7.1); once
						-- it has been present PresentMin..Max seconds it is REPLACED by another species
						Presence = {
							Floor = 1,
							Ceiling = 1,
							PresentMin = 700,
							PresentMax = 1500,
							AbsentMin = 60,
							AbsentMax = 300,
						},
					},
					-- Everything in Orbiters that is not a creature: isles, clouds,
					-- crystals, lanterns. They fly the same kinematics at their own
					-- speeds, with no keep-out (their look-ahead steers them round
					-- the hub's meshes as before).
					PROP = {
						Accel = 2.5,
						TurnRadiusScale = 3,
						TurnRadiusMin = 12,
						TurnRadiusMax = 320,
						MaxBank = 0.3,
						MaxPitch = 0.5,
						MinSpeedScale = 1,
						HubClearance = 0,
						OverheadMinY = 0,
						CloseApproach = 0,
						CloseRadius = 0,
						CloseHeightMin = 0,
						CloseHeightMax = 0,
						SeparationScale = 1,
						UpdateHz = 15,
						ActivationRadius = 1500,
						AvoidRadiusScale = 1,
						AvoidMargin = 10,
						ArriveMin = 40,
						PerchChance = 0,
						BeatScale = 1,
						FlapMin = 5,
						FlapMax = 10,
						GlideMin = 1,
						GlideMax = 2,
						GlideChance = 0,
					},
				},
			},
			-- Ordinary props drawn at random per server. Detail: 1 on every
			-- device, 2 from medium graphics, 3 high only (extra copies step up
			-- one level). Speed is studs/second along the orbit. (Creatures are
			-- spawned from SkyCreatures + SkyLife.Classes instead.)
			Orbiters = {
				{
					Names = { "hubprop_isle_shrine", "hubprop_isle_grove", "hubprop_isle_ruin" },
					Min = 4,
					Max = 6,
					Detail = 1,
					RadiusMin = 380,
					RadiusMax = 700,
					HeightMin = -90,
					HeightMax = 60,
					SpeedMin = 2,
					SpeedMax = 4,
					Bob = 3,
					ScaleMin = 0.9,
					ScaleMax = 1.5,
				},
				{
					Names = { "hubprop_cloud_a", "hubprop_cloud_b" },
					Min = 8,
					Max = 12,
					Detail = 2,
					RadiusMin = 330,
					RadiusMax = 900,
					HeightMin = -160,
					HeightMax = 120,
					SpeedMin = 3,
					SpeedMax = 6,
					ScaleMin = 0.8,
					ScaleMax = 2.2,
				},
				{
					Names = { "hubprop_crystal_cluster", "hubprop_waystone", "hubprop_rune_ring" },
					Min = 4,
					Max = 7,
					Detail = 2,
					RadiusMin = 330,
					RadiusMax = 600,
					HeightMin = -60,
					HeightMax = 100,
					SpeedMin = 3,
					SpeedMax = 6,
					Bob = 2,
				},
				{
					Names = { "hubprop_sky_lantern" },
					Min = 10,
					Max = 18,
					Detail = 3,
					RadiusMin = 320,
					RadiusMax = 500,
					HeightMin = 10,
					HeightMax = 110,
					SpeedMin = 3,
					SpeedMax = 5,
					Bob = 1.5,
				},
			},
		},

		Anchors = {
			FATE_ENGINE = Vector3.new(0, 0, 0),
			HALL_OF_LEGENDS = Vector3.new(0, 0, -400 * WORLD_SCALE), -- north
			DISCOVERY_ARCHIVE = Vector3.new(400 * WORLD_SCALE, 0, 0), -- east
			EXPEDITION_GATE = Vector3.new(0, 0, 400 * WORLD_SCALE), -- south
			TRAINING_GROUNDS = Vector3.new(-400 * WORLD_SCALE, 0, 0), -- west
		},

		-- WHERE PLAYERS ARRIVE. A RING AROUND THE ENGINE, not a single pad.
		--
		-- Owner-directed after the first authored walk. One spawn 250 studs
		-- down the processional meant every player began with the same long
		-- walk to the only interactive thing in the game; arriving at the
		-- Engine's edge puts them in front of it immediately, which is what
		-- the Master Spec's "first frame must contain the thing the game is
		-- about" was always after.
		--
		-- Radius clears the dais rather than guessing: the authored Platform
		-- is 46.9 studs across, so 34 stands a player just off its rim with
		-- room for several to arrive at once without stacking. Count is 8 so
		-- the ring covers the four walkway mouths AND the four diagonals --
		-- half arrive on a path, half on the open plaza, both walkable.
		--
		-- Height is above the deck, never inside it. At (0, 8, 250) the spawn
		-- once sat within the walkway's own volume, so Roblox ejected the
		-- character upward -- which is how a playtest began on top of a
		-- pillar. The pads do not collide, so the player simply drops the
		-- last couple of studs.
		SpawnRing = {
			Count = 8,
			-- ARRIVE OUTSIDE EVERY PROMPT'S REACH. Owner-directed 2026-09-21:
			-- a player was being offered ROLL before they had pressed PLAY,
			-- which both spoils the loading screen and skips the moment where
			-- a tutorial would explain what rolling IS.
			--
			-- 34 stood them on the dais rim, inside the Engine's prompt. This
			-- is well outside PromptActivationDistance (35 at WorldScale) and
			-- outside MaxRollDistance (70), so nothing is offered until they
			-- choose to walk in -- which is the room a first-join tutorial
			-- needs. It is still short of the districts at 200, so the Engine
			-- is what they are looking at.
			--
			-- Asserted against the prompt reach by test rather than written
			-- as a bare number, because the two must not drift.
			-- 110 -> 105: five studs in, asked for after the fourth walk. Still
			-- outside PromptActivationDistance (17.5) and MaxRollDistance
			-- (35), which is what the tests pin.
			Radius = 105,
			Height = 6 * WORLD_SCALE,
		},
	},

	-- Discoverable dungeon entrances, build spec §7.12. Read by EntranceCore and
	-- the isolated entrance-review place; nothing in the live game uses it yet.
	-- continent/grounds.py and tools/build_entrances.py read the sizes from this
	-- file by name: rename one there too, and rebuild the land after changing one.
	WorldEntrance = {
		-- Passage shape, studs. Openness is tested: see openSightlines.
		LeadStuds = 64, -- mouth to first bend
		CrossStuds = 92, -- between the bends; the seam is at its middle
		ExitStuds = 84, -- second bend to the first generated piece
		FlareStuds = 28, -- where the exit leg starts to widen
		MouthWidth = 30,
		PathWidth = 22,
		ExitWidth = 48, -- a PATH socket's width
		TreadWidth = 10,
		EdgeWidth = 4,
		EdgeRise = 0.5,
		WallThickness = 8,
		WallHeight = 46,
		-- Stair entrances: how far the cross leg climbs or drops, and one step.
		StairRise = 24,
		StepRise = 1,
		OutcropStuds = 14,
		OutcropHeight = 58,
		FloorThickness = 2,
		-- The seam. The dead band stops a player standing on it from flickering.
		SeamDeadBand = 2,
		SeamReach = 34,
		-- Camera zoom limit inside the passage; sightlines are proven for it.
		CameraReach = 20,
		CameraEaseStuds = 40,
		-- Surface copy only: the rocky rise that hides the passage walls.
		ShoulderStuds = 72,
		ShoulderHeight = 44,
		-- Server: build the dungeon this far out, drop it this long after the
		-- last player leaves, and allow this much lag when checking a slide.
		PrepareStuds = 260,
		EmptySeconds = 12,
		SlideSlackStuds = 24,
		SettleSeconds = 0.5, -- how long an arrival may take to settle before it is judged
		-- Walk-plane drop that counts as having fallen out of a dungeon.
		FallStuds = 160,
	},

	-- THE EXPEDITION RIFTS (build spec §7.8): the entrance and the exit. The
	-- meshes are the shape; everything below is the motion and the light, so a
	-- designer tunes how a rift feels without touching a System.
	Rift = {
		-- The exit is always this colour; the entrance takes the biome's rarity.
		-- Crimson, not orange: Mythic is FF7A1A and must not read as the exit.
		ExitColor = Color3.fromRGB(226, 32, 64),
		-- assets/textures/rift_flow.png, uploaded to the group 2026-10-05. Empty
		-- means the beams draw as plain glowing ribbons.
		FlowTexture = "rbxassetid://125599526173332",
		FlowTextureSpeed = 0.6,

		-- Prefab keys and imported scale, recorded by the owner after the Studio
		-- import (assets/source/portals/README.md). With no prefab a blockout
		-- rift is drawn instead.
		-- Measured from Scar to the tear's ground origin in the saved prefabs.
		-- Scar is an asymmetric mesh: its bounding-box centre is not the origin.
		EntrancePrefab = {
			AssetKey = "EXPEDITION_ENTRANCE",
			Scale = 1.0,
			AnchorOffset = Vector3.new(0.0840454, -0.0540028, -0.9318314),
		},
		ExitPrefab = {
			AssetKey = "EXPEDITION_EXIT",
			Scale = 1.0,
			AnchorOffset = Vector3.new(-1.2360306, -0.0540009, 0.0560227),
		},
		-- Blockout dimensions (studs), matching the authored meshes.
		Blockout = {
			ENTRANCE = { Height = 15, Width = 6.4, Thickness = 1.1, ScarRadius = 6.5 },
			EXIT = { Height = 21, Width = 9, Thickness = 1.5, ScarRadius = 9.5 },
		},

		-- THE LOOP, once a rift is open.
		BreathSeconds = 3.4,
		BreathAmount = 0.06, -- width and thickness only; the tip stays on the deck
		-- Fragments drift OUTWARD from their home and back, never inward: the
		-- lane in front of the tear must stay empty (walk-through path).
		-- Big enough to READ as floating from across the arena: the first values
		-- (0.9 / 0.7 / 0.55) were under a stud and looked static (owner, 2026-10-05).
		FragmentDriftOut = 2.6,
		FragmentBob = 1.7,
		FragmentSpeed = 0.85, -- rad/s
		-- A gentle tumble of each rock about its own centre (radians, +/-), so
		-- the fragments turn in the light as well as drifting.
		FragmentTumble = 0.4,
		HaloTransparency = 0.72,
		MidTransparency = 0.45,
		CoreTransparency = 0.12,
		EdgeShimmer = 0.18, -- transparency swing on the crystal lips
		ScarGlowPulse = 0.25,

		-- THE EXIT MATERIALISES. Windows are fractions of MaterialiseSeconds.
		MaterialiseSeconds = 5.0,
		Phases = {
			Seeds = { 0.0, 0.3 }, -- cracks glow, motes gather
			Gather = { 0.1, 0.65 }, -- fragments fly in from the sides
			Split = { 0.35, 0.85 }, -- the tear opens from the middle
			Bloom = { 0.7, 1.0 }, -- one bright pulse, then it settles
		},
		GatherDistance = 34,
		BloomBurst = 24, -- particles emitted at the bloom
		-- Rifts stand on the walk surface found by a ray from this far above the
		-- map's walk plane, so a chunk whose floor rises or dips is still flush.
		DeckProbeHeight = 6,
		-- ARRIVAL. Players are placed on the ground this far in front of the
		-- entrance rift, facing it: no drop from above. SpawnLift is the
		-- character root's height above the ground it stands on; SpawnMaxStep
		-- is how far the ground there may differ from the rift's before that
		-- side is rejected as not the same floor.
		SpawnDistance = 8,
		SpawnLift = 3.5,
		SpawnMaxStep = 3,
		DeckProbeDepth = 60,
		PromptHoldSeconds = 0.4,

		LightRange = 40,
		IdleBrightness = 1.3,
		BloomBrightness = 4.5,
		MoteRate = 10,
		RibbonCount = 4,
		RibbonWidth = 0.7,
	},

	-- Shared PortalRig. Biome Blueprint §1.3.
	Portal = {
		OuterRingRadius = 9,
		OuterRingThickness = 1.2,
		InnerRingRadius = 6.5,
		InnerRingThickness = 0.6,
		RingSegments = 28, -- segmented ring; see docs/BLUEPRINT_RECONCILIATION.md
		RuneCount = 8,
		PlinthDiameter = 14,
		PlinthHeight = 1.5,
		PlinthSides = 8, -- octagonal

		-- A HARD CEILING ON THE STEP UP, in studs, regardless of scale.
		-- A Roblox character jumps about 7 studs; the Gate's uncapped plinth
		-- stood 18 and walled the portal off completely. Width still scales
		-- with the rig, so it stays monumental -- only the step is capped.
		MaxPlinthHeight = 3,

		IdleParticleRate = 8,
		ActiveParticleRate = 40,
		SpinUpParticleRate = 200,
		ParticleLifetimeMin = 1.5,
		ParticleLifetimeMax = 3,

		-- HOW HARD THE NEON IS DRIVEN. Roblox's Neon material emits at the
		-- part's full Color and bloom amplifies it, so a rarity colour applied
		-- raw blows out into a halo that swallows the mesh detail behind it --
		-- reported from the first authored playtest. Tinting the colour down
		-- before it reaches a Neon part keeps the hue and gives the geometry
		-- back. Transparency would not work here: Neon ignores it.
		NeonTint = 0.55,

		-- How long a rarity change takes to cross the rig. Snapping the whole
		-- portal to a new colour on one frame read as a texture swap rather
		-- than as the portal reacting -- reported from the fourth authored
		-- playtest. Long enough to see it travel, short enough not to lag the
		-- reveal it belongs to.
		RarityTweenSeconds = 1.6,

		-- THE ROLL RAMP. The rings wind up when you roll, hold while the
		-- result builds, then coast back down as the portal settles on the
		-- world you got. Before this the authored Engine had no reaction at
		-- all: HubEffects drives its rings off attributes and never read the
		-- State flag PortalRig sets, so the whole spin-up beat missed it.
		SpinBoostPeak = 5.5, -- multiplier on the idle rate at full wind-up
		SpinRampUpSeconds = 1.1, -- idle -> peak, as the roll begins
		SpinWindDownSeconds = 2.6,

		-- THE PORTAL TURNS TO FACE YOU, AND STOPS SOMEWHERE MEANINGFUL.
		--
		-- The rings spin about their own axle like a wheel. The portal ASSEMBLY
		-- -- both rings, the veil and the levitation core -- also turns about the
		-- vertical, so the aperture sweeps the hub instead of facing one way
		-- forever. Owner-directed after the third walk.
		--
		-- Matched to OuterRing's own SpinSpeed (0.22 rad/s) so the two read as
		-- one mechanism rather than two. It rides the same SpinBoost ramp the
		-- rings do, so a roll winds it up for free.
		YawIdleSpeed = 0.22,
		-- ...and where it is allowed to stop. Four slots, so the portal always
		-- comes to rest square to the hub -- facing a walkway, which is where a
		-- staircase up to it would have to land.
		YawSlots = 4, -- peak -> idle, as the result lands

		-- Halved with the world for the same inverse-square reason as the
		-- Engine's spotlight: a light that did not move away from a surface
		-- that came closer is a brighter light.
		IdleBrightness = 0.5,
		ActiveBrightness = 1.5,
		LightRange = 24 * WORLD_SCALE,

		PlanePulseMin = 0.3,
		PlanePulseMax = 0.7,
		PlanePulseSeconds = 2.4,

		-- The single most important UX beat in the game (master spec §25,
		-- blueprint §1.3). Never make it instant.
		SpinUpSeconds = 2.5,
		-- 0.15 was one revolution every 42 SECONDS. On the blockout's 28 visible
		-- segments that read as a slow hum; on an authored ring, which is
		-- near rotationally symmetric, it is invisible -- the first playtest
		-- of the authored Engine reported it as "static, non moving".
		-- 0.6 is a revolution every 10s: clearly turning, still not a fan.
		IdleSpinSpeed = 0.6, -- rad/s
		SpinUpSpinSpeed = 3.2,

		-- The blueprint's 1.5x/2.0x were relative to a 120-stud hub; the RATIO
		-- is what it was specifying, and that is preserved (the gate is still
		-- the larger).
		--
		-- Reduced from 9.0/12.0 after the first playtest: "structures now
		-- shifted to be a bit too large". The binding constraint is no longer
		-- taste, though -- it is reach. A plinth is PlinthDiameter * scale
		-- across, and the prompt on it only reaches
		-- UI.PromptActivationDistance, so any scale above 10 puts the edge of
		-- the plinth outside its own prompt's range. Asserted by test, for
		-- every portal in the hub rather than just the Engine.
		-- 6.0 -> 1.25 when the authored Engine was re-tuned to ~4.5x player
		-- height. The blockout is a STAND-IN for the authored rig, so it has
		-- to be the same size: 9 * 1.25 = an 11.25-stud ring radius, against
		-- the authored ring's 11.25. A place with no Rojo now looks
		-- proportionally like the real thing rather than like a different
		-- game -- and the platform the walkways meet is the same either way.
		FateEngineScale = 1.25 * WORLD_SCALE,
	},

	Events = {
		-- Late joiners receive the active event snapshot plus this many recent
		-- announcements, so someone joining a live server sees what just happened.
		AnnouncementBufferSize = 8,
		AnnouncementBufferMaxAgeSeconds = 300,
		FatebreakDurationSeconds = 300, -- STARFALL, Master Spec §12

		-- === THE SKY LAYER ===
		-- How far an event's weather reaches. It used to emit from a
		-- one-stud part over the Fate Engine, so the motes fell on the dais
		-- and nowhere else -- the fifth walk reported the effect as being
		-- "only over the Fate Engine".
		--
		-- A ParticleEmitter emits across its part, so the part has to be the
		-- size of the thing being weathered: the whole plaza, with a margin
		-- so the edges are not obviously a square.
		SkySpanFactor = 1.35, -- multiple of HubLayout.HubDiameter
		SkyHeight = 260, -- studs above the plaza, before WORLD_SCALE
		-- Rate in content is written per-event as a feel ("a Starfall is
		-- heavier than a Veil"). Spreading the same rate over the whole plaza
		-- instead of one dais would make every event a drizzle, so the area
		-- carries its own multiplier and the content numbers keep meaning
		-- what they meant.
		SkyRateScale = 8,
		CrossServerTopic = "LUCKBOUND_Fatebreak_v1",
	},

	-- === GLOBAL SCARCITY ===
	-- The ledger that makes "only N will ever exist" true across every server.
	-- Its numbers are separate from Save's because its failure rules are the
	-- opposite: a save that cannot reach a DataStore carries on without
	-- persistence, and a CLAIM that cannot reach one must be refused.
	Ledger = {
		Enabled = true,
		-- Fewer retries than a save, and shorter. A claim happens inside a
		-- roll the player is watching resolve; spending 30 seconds retrying
		-- would hold the reveal open. Three quick attempts, then refuse.
		MaxRetries = 3,
		RetryBackoffSeconds = 0.5,
		-- FAIL CLOSED. If the ledger cannot be reached, no unique is granted.
		-- Setting this true would hand out unique items that were never
		-- counted, which is unrecoverable -- there is no way to take one back
		-- once it has been announced to every server in the game.
		GrantWhenUnavailable = false,
	},

	Save = {
		AutosaveIntervalSeconds = 60,
		SessionLockTimeoutSeconds = 30,
		-- A teleport hands the profile from one server to another. The old
		-- server releases the lock just before the hop, but the new one can
		-- still ask first -- so a held lock is waited on for this long before
		-- the session is given up as non-persisting.
		LockWaitSeconds = 12,
		LockPollSeconds = 1.5,
		MaxRetries = 5,
		RetryBackoffSeconds = 2,
	},

	UI = {
		-- D-4: reveal pacing. The highest-leverage numbers in Phase 1.
		-- Per-rarity durations come from Constants.RARITY[..].RevealDuration;
		-- these shape the build-up around them.
		RollBuildupSeconds = 1.2,
		ResultCardHoldSeconds = 4.0,
		AnnouncementDurationSeconds = 6.0,
		PromptActivationDistance = 70 * WORLD_SCALE, -- reach scales with the world
	},

	-- === LEADERBOARD ==================================================
	-- Replaces Roblox's player list with one in the house style
	-- (client/UI/Leaderboard.luau). THE COLUMNS ARE DATA: adding a stat is
	-- one row here plus the server setting that Player attribute. No UI code
	-- changes. Source is "RANK" (position in the sorted list), "NAME"
	-- (display name), or the name of any Player attribute. Width is pixels;
	-- a Width of 0 means "take the space that is left" (use it once).
	Leaderboard = {
		Enabled = true,
		ToggleKey = "Tab", -- an Enum.KeyCode name
		StartOpen = true,
		-- The flavour name, explained by the count beside it ("4 players"),
		-- so a new player reads what the panel is without being told the lore.
		Title = "FATEBOUND",
		CountSingular = "player",
		CountPlural = "players",
		Width = 260,
		RowHeight = 34,
		MaxVisibleRows = 10,
		-- The attribute to sort by, highest first. nil sorts by display name,
		-- which is what "rank" means until a real stat exists.
		SortBy = "FateLevel" :: string?,
		Columns = {
			{ Header = "LVL", Source = "FateLevel", Width = 44 },
			{ Header = "PLAYER", Source = "NAME", Width = 0 },
		},
	},

	-- === STUDIO IDENT (C&S LABS) ======================================
	-- The initial-join ident (client/UI/CSIntro.luau). ONE image, the supplied
	-- logo, shown as two halves cropped at its vertical spine and slid together,
	-- so its geometry is the original pixels and is never redrawn. An empty id
	-- draws nothing (the prototype warns). Times are seconds from the start.
	StudioIntro = {
		-- Tried in order until one loads (the Output window reports each). A
		-- decal id is not an image id, so the thumbnail forms come first.
		LogoImageCandidates = {
			"rbxthumb://type=Asset&id=120441639651175&w=700&h=700",
			"rbxassetid://120441639651175",
			"rbxthumb://type=Asset&id=120441639651175&w=420&h=420",
		},
		LogoImagePx = 700, -- only used by HALVES mode; must match the loaded image -- the source image's width and height in pixels
		LogoSize = 320, -- px, the square canvas
		SeparationPx = 120, -- how far apart the pieces start
		StartRotationDegrees = 3,
		AppearAt = 0.5,
		AppearSeconds = 1.0,
		JoinAt = 1.0,
		JoinSeconds = 1.6,
		HoldSeconds = 3.0, -- completed logo + tagline, before fading
		FadeSeconds = 2.0, -- into the title screen
		SparkCount = 10,
		-- Line under the logo (the image already spells LABS).
		Tagline = "BUILDING WORLDS BEYOND THE ORDINARY",
		-- Plays on a fresh join only (never when passing through from a run).
		Enabled = true,
	},

	-- === CHAT =========================================================
	-- A chat window in the house style (client/UI/ChatPanel.luau). It sits on
	-- TextChatService, so Roblox's filtering and moderation still apply; only
	-- the default window and input bar are hidden. Bubble chat is untouched.
	Chat = {
		Enabled = true,
		FocusKey = "Slash", -- an Enum.KeyCode name
		ToggleKey = "Backquote", -- shows/hides the window
		Width = 460,
		Height = 280,
		MaxMessages = 60,
		-- Idle seconds before the panel dims to let the world through.
		FadeAfterSeconds = 8,
		FadedTransparency = 0.75,
		MaxLength = 200,
		-- The top-bar button that shows and hides the window.
		ToggleGlyph = "💬",
	},

	-- === THE HUB MENU =================================================
	-- The side rail, its panels, and the travel network. Behaviour only --
	-- every colour, radius, pad and tween length is a UITheme token, so a
	-- restyle never touches a number here and a retune never touches a colour.
	--
	-- THE MENU EXISTS ONLY IN THE CROSSROADS. Owner-directed: an expedition
	-- is meant to be the game, not a screen with the game behind it. The rule
	-- is enforced in one pure function (HubMenuCore.isVisible) so the client
	-- and the server agree on what "in the hub" means.
	HubMenu = {
		Enabled = true,

		-- Pixels the rail sits below the vertical centre, to clear the chat
		-- window in the top-left corner (GameConfig.Chat).
		RailOffsetY = 90,
		-- Opens the SIGIL Fate Engine menu from anywhere in the Crossroads.
		FateEngineHotkey = "G",

		-- Start collapsed on a phone. The rail plus an open panel is most of a
		-- portrait screen, and the owner's note was explicit: the HUB must not
		-- be overwhelming. On desktop the rail is a sliver of a wide screen, so
		-- it opens expanded and the arrow is there for anyone who disagrees.
		StartCollapsedOnTouch = true,
		StartCollapsedOnDesktop = false,

		-- Opening a second panel closes the first. Two panels open at once is
		-- the fastest way to turn a clean rail into screen noise.
		SinglePanel = true,

		-- The rail hides itself during a roll so the game's most important
		-- four seconds are not framed by a menu. It comes back when the result
		-- card does.
		HideDuringRoll = true,
		-- ...and this long after the reveal resolves, so the rail sliding back
		-- in does not race the card sliding out.
		RestoreDelaySeconds = 0.35,

		-- === TRAVEL ===
		-- THERE IS NO COOLDOWN. Owner-directed 2026-09-20: travel should be
		-- quick and effectively instantaneous. The only thing between pressing
		-- TRAVEL and arriving is the fade that hides the swap, and it is short
		-- enough to read as a cut rather than as a wait.
		--
		-- What remains is a rate limit, and it is not a cooldown wearing a
		-- different name: at 60 a minute a player pressing the button as fast
		-- as they can will never see it, while a script firing the remote in a
		-- loop will. It exists to stop remote spam, nothing else.
		TeleportFadeOutSeconds = 0.22,
		TeleportHoldSeconds = 0.06,
		TeleportFadeInSeconds = 0.28,
		-- Rule 5 -- the destination Id is the ONLY thing the client is allowed
		-- to choose, and it must name a district that exists in Content. A
		-- client that asks to travel while on an expedition is refused.
		TeleportRequestsPerMinute = 60,

		-- WHERE A TRAVELLER ACTUALLY LANDS. Content names a landing point per
		-- district; the server drops a ray from ProbeHeight above it and
		-- stands the player on whatever it hits, so an authored district whose
		-- deck is not at the height the content guessed still receives players
		-- correctly. If the ray hits nothing, the content point is used as-is
		-- and the server warns by name -- a silent fall through the world is
		-- the one outcome worth a log line.
		TeleportProbeHeight = 400,
		TeleportProbeDepth = 800,
		TeleportLandingClearance = 4,

		-- === THE LIVE TINT ===
		-- The menu leans toward the district you are standing in, and toward
		-- whatever event is happening to the sky. How far it leans is content
		-- (Content/Hub/Palettes); these are the mechanics.
		LiveTintEnabled = true,
		-- How close to a district's anchor counts as being IN it. The ring
		-- radius is 400 and the widest platform is 320, so 220 puts the
		-- boundary just outside the biggest deck: you are in a district when
		-- you are standing on it and for a few strides after, and on the open
		-- plaza you are in none of them.
		DistrictTintRadius = 220 * WORLD_SCALE,
		-- Checked on a timer, never per frame. Same reasoning as
		-- Effects.CullIntervalSeconds: a distance test that runs 60 times a
		-- second to answer a question that changes every thirty seconds is
		-- the kind of cost a phone pays for all session.
		DistrictPollSeconds = 0.5,
		-- Long. A tint that snaps reads as a glitch; one that takes most of a
		-- second reads as the room changing around you.
		TintTweenSeconds = 0.8,
	},

	-- === CODES ===
	Codes = {
		Enabled = true,
		MaxLength = 32,
		-- A code box is a brute-force surface. Six attempts a minute is
		-- generous for typing and useless for guessing.
		AttemptsPerMinute = 6,
	},

	-- === THE LOADING SCREEN ===
	-- Owner-directed 2026-09-18 (STATUS §4, "First-join intro screen"). Its
	-- purpose is as much technical as aesthetic: the hub is ~450 instances
	-- plus authored art, and the client currently spends that wait standing in
	-- a half-built world. This gives the wait a face and a Play button.
	Loading = {
		Enabled = true,

		-- Never flash. A player whose client is already warm still gets the
		-- title, the camera move and the music sting -- an intro that appears
		-- for 200ms reads as a bug, not as polish.
		MinimumSeconds = 3.5,
		-- ...and never trap. If replication stalls, the Play button lights up
		-- anyway rather than holding the player hostage to a count that may
		-- never complete.
		MaximumSeconds = 45, -- the v2 hub is several hundred meshes

		-- WHAT "LOADED" MEANS. Not a count -- a SETTLE.
		--
		-- This was `RequiredHubInstances = 380`, a guess at how many parts the
		-- hub has. The authored Crossroads builds 357, so the bar could only
		-- ever reach 94% and every player waited out the 25-second timeout and
		-- was told loading had "taken longer than usual". The number was wrong
		-- the day it was written and would have gone wrong again every time
		-- the hub changed.
		--
		-- Replication is now judged by its SHAPE instead: instances arrive,
		-- and then they stop arriving. When the descendant count has not moved
		-- for SettleSeconds, the hub is here -- however many parts it turns out
		-- to have. Nothing to retune when the art changes.
		MinimumHubInstances = 100, -- a sanity floor, not a target
		HubSettleSeconds = 1.0,
		HubPollSeconds = 0.2,
		PreloadBatchSize = 64,

		-- The camera tour behind the panel. One shot is a slow arc around a
		-- subject; the list of subjects is CONTENT (Content/Hub/Cinematics).
		ShotSeconds = 9.0,
		ShotCrossfadeSeconds = 1.2,
		-- Degrees of arc a single shot sweeps. 26 -> 52: at 26 over nine
		-- seconds the camera moved about three degrees a second, which the
		-- first Studio look reported as "locked in place". It should read as
		-- a drift, which means it has to be visible.
		ShotArcDegrees = 52,
		-- ...and a gentle push in over the shot, as a fraction of the radius.
		-- Parallax is what makes a slow move read as a move at all.
		ShotDollyFraction = 0.08,
		BlurSize = 18,
		-- Field of view, pulled in slightly from Roblox's 70 so the shots read
		-- as photographed rather than as gameplay.
		FieldOfView = 58,
	},

	-- === PLAYER MOVEMENT ===
	-- Movement only, and deliberately so. Owner-directed: combat, damage and
	-- every offensive stat belong to the ITEM that grants them (a sword model
	-- carries its own damage, effects, abilities and animations), never to the
	-- player. Nothing here may grow a damage number (a test pins it).
	--
	-- Every number the movement uses is here: the character runs on our own
	-- ControllerManager, not the default Humanoid physics, so nothing about how
	-- a player moves is Roblox's default (owner-directed 2026-09-28).
	--
	-- Client-applied, because Roblox movement is client-authoritative by
	-- construction. The server validates OUTCOMES (distance to the Fate
	-- Engine, expedition eligibility, and later hits) and never reads a
	-- client-supplied speed. See docs/PLAYER_ABILITIES.md.
	Locomotion = {
		-- === PROFILES ===
		-- The hub is for getting around; an expedition is for fighting. Same
		-- rules, different weight. Speeds are multipliers on Scale.WalkSpeed
		-- (the hub traversal budget owns that number and nothing forks it).
		-- The controller picks EXPEDITION while the character stands inside a
		-- loaded expedition stage, HUB otherwise.
		Profiles = {
			HUB = {
				-- Locomotion V3 (owner 2026-10-09, option 3): the run slowed so the legs keep a natural tempo
				-- (docs/design/locomotion/LOCOMOTION_V3.md); the sprint is the fast way across (13 -> 24, the
				-- old run, so the traversal budget below still holds sprinting). Was 24 / 38.6.
				SpeedScale = 0.542, -- 13 studs/s
				SprintMultiplier = 1.846, -- 13 -> 24
				-- Short on purpose: long ramps read as sliding on ice (owner's
				-- first Studio walk, 2026-09-28).
				AccelerationSeconds = 0.08,
				DecelerationSeconds = 0.05,
				-- Moving in the air steers at this fraction of ground control.
				AirControl = 0.8,
				-- Stamina is unlimited in the hub, and only there (owner,
				-- 2026-09-28): nothing costs anything.
				JumpStaminaCost = 0,
				RollStaminaCost = 0,
				SprintDrainPerSecond = 0,
				-- A hard landing slows you for this long (see HardLanding*).
				HardLandingRecoverySeconds = 0.12,
				AirDashStaminaCost = 0,
			},
			EXPEDITION = {
				-- The middle ground the owner asked for: heavier than the hub,
				-- lighter than a Souls game. Owner gait iteration: 15 walking,
				-- 23.85 sprinting, with cadence still matched to stride coverage.
				-- Locomotion V3 (owner 2026-10-09): run 10 / sprint 17 puts the capture gait at Elden Ring's tempo
				-- (run cycle ~0.68 s, sprint ~0.53 s). Was 15 / 23.85.
				SpeedScale = 0.417,
				SprintMultiplier = 1.7,
				-- Weight comes from costs and the ramps, not from sliding.
				AccelerationSeconds = 0.12,
				DecelerationSeconds = 0.08,
				AirControl = 0.45,
				JumpStaminaCost = 10,
				RollStaminaCost = 22,
				SprintDrainPerSecond = 14,
				HardLandingRecoverySeconds = 0.3,
				AirDashStaminaCost = 18,
			},
		},

		-- === STAMINA ===
		-- One bar for everything: sprint, jump, roll now; attacks and blocks
		-- when weapons land. A challenge, not a punishment: any action can be
		-- STARTED on any stamina above zero (the cost may take the bar to
		-- zero), and running dry only costs a short breather.
		StaminaMax = 100,
		StaminaRegenPerSecond = 30, -- empty to full in ~3.3s
		-- Refill waits this long after any spend...
		StaminaRegenDelaySeconds = 0.45,
		-- ...and this long after the bar hits zero (the "exhausted" breather).
		StaminaExhaustedDelaySeconds = 1.1,
		-- A NEW sprint needs this much; a running sprint continues to zero.
		StaminaSprintFloor = 5,

		-- === JUMP ===
		-- One jump. The double jump is gone (owner, 2026-09-28). Height is
		-- unchanged from the old ground jump, so every gap the kits were built
		-- around stays crossable.
		JumpPower = 50, -- launch speed, studs/s
		-- A grace window after leaving a ledge in which the jump still counts
		-- as a ground jump. Every platformer has this and nobody notices it
		-- until it is missing.
		CoyoteTimeSeconds = 0.12,
		-- A jump pressed this long before landing fires on landing.
		JumpBufferSeconds = 0.12,
		-- Coming down faster than this (studs/s) is a hard landing: the body
		-- absorbs it and movement slows to HardLandingSpeedMultiplier for the
		-- profile's HardLandingRecoverySeconds. A normal jump lands at ~50,
		-- so only real drops count.
		HardLandingSpeed = 72,
		HardLandingSpeedMultiplier = 0.35,

		-- === ROLL ===
		-- The Souls verb, adapted: a committed roll with a direction, or a
		-- quick backstep when no direction is held. The movement half only:
		-- the invulnerable window is DECLARED here and read by the combat
		-- layer when it opens (RESERVED, docs/RESERVED.md).
		-- Faster execution for the 2026-10-05 movement refinement, retaining
		-- the distance, recovery and declared invulnerable window.
		RollDurationSeconds = 0.52,
		-- How far a roll travels, in studs; its speed follows the roll's shape
		-- (LocomotionCore.rollSpeed) and is worked out from this.
		RollDistanceStuds = 20, -- owner, 2026-12-22: "a small amount" past 18
		RollLaunchFraction = 0.45, -- fraction of peak speed
		RollRiseUntil = 0.22, -- fractions of the travel time
		RollBrakeAt = 0.62,
		-- Time to bend a roll or air dash through a right angle. Zero gives an
		-- instant redirect. Releasing input keeps the current travel direction.
		DodgeQuarterTurnSeconds = 0.075,
		RollRecoverySeconds = 0.12, -- gates new actions, allows a stride out of a directional roll
		-- The body blends out of a roll clip into standing or running over
		-- this long, instead of dropping out of it (owner, 2026-09-28).
		RollExitBlendSeconds = 0.22,
		RollInvulnerableFrom = 0.05, -- seconds into the roll
		RollInvulnerableTo = 0.44,
		BackstepDurationSeconds = 0.32,
		BackstepFadeInSeconds = 0.04,
		BackstepSpeed = 26, -- ~8 studs
		BackstepInvulnerableFrom = 0.02,
		BackstepInvulnerableTo = 0.16,
		BackstepStaminaFraction = 0.6, -- of the profile's RollStaminaCost

		-- === AIR DASH (the jump dash) ===
		-- Roll pressed in the air: a short horizontal burst the held way (or
		-- forward), holding height for its length, once per airtime.
		-- Movement only -- no invulnerable window. Owner, 2026-09-28.
		AirDashes = 1,
		-- Off the floor for less than this is not "in the air": a roll press
		-- then waits for the feet instead of becoming an air dash.
		AirDashMinAirSeconds = 0.12,
		AirDashSpeed = 70, -- studs/s
		AirDashDurationSeconds = 0.32, -- 22.4 studs, farther than the 20-stud roll

		-- === ROLL LOOK ===
		-- A discrete burst of wind, not afterimages (owner, 2026-09-28): short
		-- streaks of air left behind where the move starts, gone in a moment.
		-- No ground ring (owner: too much). Used for the roll, backstep and
		-- air dash.
		RollWind = true,
		RollWindSeconds = 0.32,
		RollWindTransparency = 0.35, -- how solid a streak starts
		RollWindStreaks = 5,
		RollWindStreakLengthStuds = 7,
		RollWindStreakThickness = 0.12,
		-- Soft dust off the floor (owner, 2026-12-22): a puff where the feet
		-- push off and a smaller one where the body comes up. Ground moves
		-- only, never the air dash. Counts of 0 turn a puff off.
		RollDustPushCount = 9,
		RollDustLandCount = 6,
		RollDustLandProgress = 0.72, -- how far through the roll it comes up
		RollDustSeconds = 0.45,
		RollDustSizeStuds = 1.5,
		RollDustTransparency = 0.55,
		RollDustSpeed = 7, -- studs/s at the fastest, kicked back
		RollDustFloorReachStuds = 6, -- this far below the body's centre still counts as its floor
		-- The procedural roll while there is no clip for that direction: the
		-- body tumbles forward, backward or sideways, relative to facing,
		-- dipping this far at its lowest. Drawn locally; other players see
		-- the clip once one is filled in (Content/Animations/Player.luau).
		RollTumble = true,
		RollTumbleDropStuds = 0.9,
		-- The air dash's procedural lean toward its direction, in degrees.
		AirDashLeanDegrees = 28,
		-- A ground roll eases in with the push-off. Keep the air dash's
		-- immediate kick independent of the softer ground camera.
		RollFovKickDegrees = 1.25,
		AirDashFovKickDegrees = 3,
		BackstepFovKickDegrees = 1, -- ease in and out over the short hop

		-- === TURNING ===
		-- Turns that follow the CAMERA (shoulder camera) are instant: a lag
		-- there put the body, and rolls aimed from it, off where the player
		-- looked. Every other turn -- to a new movement direction, toward a
		-- lock-on target, back after a roll -- is a quick smooth rotation at
		-- this rate, so changing direction never snaps (owner, 2026-09-28).
		TurnDegreesPerSecond = 480,
		-- A bigger change of direction turns faster, up to this multiple for a
		-- full reversal, so turning back is a quick pivot, not a wide circle.
		ReversalTurnBoost = 1.5,
		-- Turning INTO a weapon move and out of one (owner 2026-12-22: a new direction in the middle of a combo
		-- snapped). The turn gathers, is fastest halfway and settles, and is over by LockTurnShare of the move's
		-- wind-up, so the strike always comes out straight. For LockExitWindowSeconds after a move hands movement
		-- back, a change of direction turns the same way, taking LockExitTurnSeconds for a full about-face.
		LockTurnShare = 0.9,
		LockTurnMaxSeconds = 0.36,
		LockExitTurnSeconds = 0.26,
		LockExitWindowSeconds = 0.4,

		-- === SHOULDER CAMERA (our shift lock) ===
		-- Left Ctrl toggles it: the mouse locks to the centre, the camera
		-- sits over the right shoulder, and the character faces where the
		-- camera looks. Not Shift, which is sprint.
		ShoulderCameraOffset = 1.75, -- studs right

		-- === WEAPON LOCK ===
		-- The longest any weapon move may hold movement, however long it asks
		-- for. A forgotten unlock still hands control back.
		MaxLockSeconds = 2.5,
		-- The fastest an authored attack step may drive the body (a spear
		-- thrust's drive, a sword's step); a larger ask is clamped.
		MaxLockStepSpeed = 40,
		-- An attack begun on the run (Movement.CarryIn, owner 2026-12-22: the first swing carries over from the run
		-- and the walk): it keeps this share of the speed and bleeds it off until its step, which it meets at
		-- GlideIntoStepShare of the step's own speed. Below GlideMinSpeed (studs/s) it counts as standing still.
		GlideMinSpeed = 2,
		GlideShare = 0.9,
		GlideIntoStepShare = 0.55,
		-- The faster he came in, the harder the lunge: its step runs at least at this share of the kept speed.
		-- GlideLungeMaxSpeed keeps a sprint from flying past what it aimed at.
		GlideLungeShare = 0.9,
		GlideLungeMaxSpeed = 11,
		-- At this speed toward the target and above, an attack with a running clip (Presentation.OnTheRun) plays it.
		LungeMinSpeed = 6,
		GlideSeconds = 0.4, -- for an attack with no step

		-- === CONTROLLER ===
		-- Ground input stays immediate even while strafing around a target. Actions
		-- and hard landings keep the authored response and original traction.
		FreeGroundAccelerationSeconds = 0,
		FreeGroundDecelerationSeconds = 0,
		FreeGroundFriction = 2,
		FreeGroundFrictionWeight = 10,
		-- How far below the hips the floor sensor looks; past this, airborne.
		GroundSearchDistance = 1.5,
		-- How often the controller re-checks HUB vs EXPEDITION.
		ProfileCheckSeconds = 0.5,
		-- Where a place resizes characters (Constants.NAMES.SIZING_ATTRIBUTE),
		-- the longest movement waits for one to reach its final size.
		SizedWaitSeconds = 20,

		-- === EXPLORING AND FIGHTING (the SHOULDER camera view) ===
		-- Exploring: the legs go where you run and only the head and chest
		-- follow the camera. A strike starts the fighting stance: the body
		-- faces the camera and strafes, until this long after the last one.
		FightStanceSeconds = 4,
		-- Standing still with the camera turned further than this from the
		-- body, the feet step round until they are within the second angle.
		StepRoundDegrees = 75,
		StepRoundDoneDegrees = 6,
		-- After a jump the floor sensor still sees the floor for a frame or
		-- two; the character counts as airborne for this long regardless.
		JumpGroundIgnoreSeconds = 0.15,
		-- Ground acceleration during a roll: near-instant, so it bursts.
		RollAccelerationSeconds = 0.03,
		-- A stage's footprint is grown by this many studs when deciding
		-- whether the character stands inside it.
		StageMarginStuds = 20,
	},

	-- === CHARACTER ANIMATION ===
	-- How the body reads while it moves: gait blending, directional legs,
	-- lean, head look, landings, footsteps. Presentation only -- nothing here
	-- changes where a character goes or how fast. Rules in AnimationCore; the
	-- clips themselves are Content/Animations/Player.luau.
	CharacterAnimation = {
		-- When, after somebody joins, the running loops start again so that
		-- the newcomer sees them.
		NewcomerReplaySeconds = { 5, 15, 40 },
		-- Below this horizontal speed (studs/s) the body stands.
		IdleSpeed = 0.9,
		-- Walk -> run crossfade band, in studs/s. Above RunFrom the run clip
		-- starts to take over; by RunFull it has. Set for the motion-capture gait (2026-10-09,
		-- docs/design/locomotion/LOCOMOTION_V3.md): its walk covers ~2.3 studs/s and its run ~4.8 at natural pace.
		RunFrom = 4,
		RunFull = 7,
		-- Speeds the clips were authored at, so playback follows the real
		-- speed without the feet sliding. Stock R15 values.
		WalkClipSpeed = 11,
		RunClipSpeed = 24,
		SprintClipSpeed = 30,
		-- Playback-rate clamp: past these a clip reads as sped-up footage. The capture gait needs ~x3.1 at the
		-- expedition run and sprint (LOCOMOTION_V3.md, "The speed constraint"); above the cap the feet slide.
		MinPlaybackRate = 0.55,
		MaxPlaybackRate = 3.5,
		-- One short blend on the actual ground track weights. Filtering the input
		-- direction separately made the feet keep pushing in the previous direction.
		FadeSeconds = 0.065,
		AirFadeSeconds = 0.1,
		-- Maximum phase error (seconds) between directional gait tracks before re-aligning.
		GaitPhaseToleranceSeconds = 0.025,
		-- A dodge can change direction faster than a tumbling body can turn.
		-- These control the pose only. The path uses DodgeQuarterTurnSeconds.
		RollPoseTurnDegreesPerSecond = 420,
		RollPoseSmoothSeconds = 0.065,
		RollPoseBankDegrees = 28,

		-- === WEAPON STANCE / COMBAT PRESENTATION (docs/COMBAT_FOUNDATION.md §7) ===
		-- A stance crossfades in and out of the baseline gait (equip, swap).
		StanceFadeSeconds = 0.2,
		-- An attack fades in OVER the carry and out INTO it: never a snap.
		CombatFadeInSeconds = 0.07,
		CombatFadeOutSeconds = 0.18,
		-- Walking out of a recovery (an attack's MOVE window): the clip lets go this slowly into the stride.
		CombatMoveOutFadeSeconds = 0.24,
		-- How quickly a mobile ground swing trades planted legs for real strides.
		CombatFootworkFadeSeconds = 0.045,
		-- Facing-relative chest rotation, then twist relative to the hips.
		CombatChestYawDegrees = 40,
		CombatWaistYawDegrees = 32,
		CombatYawEaseDegrees = 16,
		CombatNeckYawDegrees = 32,
		-- Soften rapid cut reversals without damping input or retiming the hands.
		CombatSwingYawScale = 0.85,
		CombatYawFollowSeconds = 0.024,
		CombatYawDegreesPerSecond = 560,
		-- A melee tip can reach nearby terrain, never the bottom of a cliff.
		ContactProbeHeight = 2.5,
		ContactProbeDepth = 3,
		ContactWristDegrees = 48,
		ContactTipClearance = 0.025,
		-- An attack begun on the run fades in this slowly, so the legs run on under the lifting sword.
		CombatCarryInFadeSeconds = 0.2,
		-- A CHAINED attack (momentum inheritance) fades in this long and the
		-- previous attack clip leaves over the same time: a crossfade, never a cut.
		CombatChainFadeInSeconds = 0.14,
		-- A cancelled attack (roll, air dash, jump, sprint) retires this fast so a
		-- half-rotated hip does not fight the incoming move's pose.
		CombatCancelFadeSeconds = 0.05,
		-- While an attack clip plays, the procedural layer (lean, strafe leg yaw,
		-- waist counter-yaw, head look) is scaled toward its residual, because the
		-- clip drives the whole body. The factor ramps up over at least
		-- CombatSuppressInSeconds (or the attack's own fade-in, if longer) and back
		-- down over at least CombatSuppressOutSeconds (or its fade-out).
		CombatSuppressInSeconds = 0.07,
		CombatSuppressOutSeconds = 0.18,
		-- Residual fraction at full suppression: 0 = component removed, 1 = untouched.
		CombatSuppressLean = 0,
		CombatSuppressLegYaw = 0,
		CombatSuppressWaist = 0,
		CombatSuppressHeadLook = 0,
		-- Equip / unequip one-shots.
		EquipmentFadeSeconds = 0.15,
		-- After an attack the body stays combat-ready (the CombatReady carry,
		-- where a stance has one) this long before settling to Idle.
		CombatReadySeconds = 2.5,
		-- A stance with RelaxedIdle: the arm lowers from the ready carry this slowly once the fight is over, and
		-- comes up this fast for a lock-on or an attack (seconds).
		CarryRelaxSeconds = 0.55,
		CarryReadySeconds = 0.14,
		-- A weapon carry's arm swing is locked to the gait clip's phase; it is re-snapped when it drifts further than
		-- this (seconds). CarryPhaseOffset (fraction of a cycle per carry slot) aligns the swing with the legs:
		-- 0 = the carry's phase 0 (sword arm forward) on the gait's phase 0.
		CarryPhaseToleranceSeconds = 0.06,
		-- (Measured from the gait's left-foot strike, Content/Animations/GaitContacts.luau.)
		CarryPhaseOffset = { Walk = 0, Run = 0, Sprint = 0, Strafe = 0 },
		-- The lateral clips turn the pelvis 64 degrees and shoulders 16.
		-- A masked carry replaces the waist track, so restore that difference.
		CarryStrafeCounterDegrees = 48,

		-- === PROCEDURAL FALLBACK (no directional clips yet) ===
		-- Strafing: the legs turn toward the movement (up to this far) while
		-- the upper body counter-turns to keep facing forward.
		MaxLegYawDegrees = 65,
		WaistCounterFraction = 0.85,
		LegYawSmoothSeconds = 0.1,
		-- Moving backward plays the forward clip in reverse once the move
		-- direction is this far behind (cosine of the angle, -1 = straight back).
		BackwardBelowCos = -0.25,

		-- === LEAN ===
		-- Into acceleration (pitch) and into turns (bank), in degrees.
		MaxLeanDegrees = 5,
		LeanPerAcceleration = 0.09, -- degrees per studs/s^2
		SprintLeanDegrees = 2, -- extra forward lean while sprinting (the clip carries the study's ~30 deg)
		MaxBankDegrees = 5,
		BankPerTurnRate = 1.3, -- degrees per rad/s, scaled by speed
		LeanSmoothSeconds = 0.12,
		-- During an attack, and just after it, the shoulders (and the weapon) lead a turn and the body banks into it.
		AttackTurnTwistPerRate = 0.7, -- degrees per rad/s
		AttackTurnTwistMaxDegrees = 18,
		AttackTurnBankShare = 0.3, -- of the twist
		AttackTurnTwistSmoothSeconds = 0.04,

		-- === HEAD LOOK ===
		-- The head turns toward the lock-on target, or where the camera looks.
		HeadLook = true,
		-- How firmly the head is held level against the chest's motion while standing and moving (1 = fully).
		HeadSteady = 1,
		-- Owner 2026-10-09: the head looks straight ahead; it turns only toward a lock-on target, not the camera.
		HeadLookCamera = false,
		-- How much of the procedural lean / bank the neck cancels (1 = the head stays level).
		HeadCounterLean = 1,
		MaxHeadYawDegrees = 70,
		MaxHeadPitchDegrees = 40,
		-- Look direction's backward component (head-local z, 1 = straight back) beyond which the head centres;
		-- short of it the head holds over the nearer shoulder.
		HeadLookBehindCentre = 0.95,
		HeadSmoothSeconds = 0.14,

		-- === LANDING ===
		-- Fall speed (studs/s) above which a landing is shown at all, and the
		-- dip the body takes (studs) for a soft and a hard one.
		SoftLandingSpeed = 22,
		SoftLandingDipStuds = 0.35,
		HardLandingDipStuds = 1.0,
		LandingDipSeconds = 0.28,

		-- === TURN IN PLACE ===
		-- Standing and turning faster than this (rad/s) steps the feet.
		TurnInPlaceRate = 2.2,
		TurnInPlaceWeight = 0.55,
		-- === LOCOMOTION TRANSITIONS (AnimationCore.transition) ===
		-- Wait only on the settling pose. Releasing input brakes immediately.
		StopMinSpeed = 2.5,
		StopNeutralSeconds = 0.075,
		StopPlaybackRate = 1.5,
		TransitionFadeInSeconds = 0.09,
		TransitionFadeOutSeconds = 0.08,

		-- === SOUNDS ===
		-- The Roblox client's built-in character sounds, played by us (the
		-- default sound script keys off the Humanoid state machine, which is
		-- off). The running loop's rate follows speed: at RunningSoundSpeed
		-- studs/s it plays at normal rate.
		Sounds = true,
		RunningSoundSpeed = 16,
		MaxRunningSoundRate = 2.2,
		RunningVolume = 0.35,
		JumpVolume = 0.4,
		LandVolume = 0.5,
	},

	-- === CAMERA ===
	-- CameraController owns the camera; the rules are in CameraCore.
	Camera = {
		-- "DEFAULT" (Roblox's camera) or "SHOULDER" (below). /camera switches.
		DefaultView = "DEFAULT",
		Views = {
			-- Over the right shoulder, close and low (owner's pick, 2026-12-29).
			SHOULDER = {
				Distance = 11.5, -- studs behind the shoulder
				Side = 2.4, -- studs right
				Height = 2.3, -- studs above the root
				Fov = 60,
				StartPitchDegrees = -6, -- the tilt it opens with; then the player's
				ZoomIn = 4, -- how much nearer and further the player may zoom
				ZoomOut = 4.5,
				MinDistance = 3,
				-- The body while exploring: the head follows the camera first,
				-- the chest takes a share of the angle, less and later. Turned
				-- further than ReleaseFrom behind, both ease back to straight,
				-- gone by ReleaseTo.
				MaxHeadYawDegrees = 55,
				MaxChestYawDegrees = 32,
				ChestShare = 0.45,
				ReleaseFromDegrees = 105,
				ReleaseToDegrees = 155,
				HeadSeconds = 0.1,
				ChestSeconds = 0.26,
				-- While the camera turns, the head and chest look this far
				-- ahead of it (seconds of turning, capped), then settle.
				TurnLeadSeconds = 0.2,
				MaxTurnLeadDegrees = 30,
				TurnRateSmoothSeconds = 0.08,
			},
		},
		-- What /camera may change live, and how far.
		TuneLimits = {
			Distance = { Min = 4, Max = 25 },
			Side = { Min = -5, Max = 5 },
			Height = { Min = 0, Max = 8 },
			Fov = { Min = 40, Max = 90 },
			MaxChestYawDegrees = { Min = 0, Max = 70 },
			MaxHeadYawDegrees = { Min = 0, Max = 80 },
			MaxTurnLeadDegrees = { Min = 0, Max = 60 },
		},
		-- The camera is treated as a ball this size when it meets a wall, so
		-- it stops before the picture cuts into one.
		CastRadius = 0.4,
		-- ...and it stops this far short, sideways and backwards. Resting right
		-- against a cliff, the look backwards began in contact and got nowhere
		-- (Studio test, 2026-12-29).
		WallSkin = 0.3,
		-- With a wall behind the shoulder, the camera stands straight behind
		-- the player if that gives this many studs more, and goes back to the
		-- shoulder once it is within CentreGiveBack of as good.
		CentreTakeAt = 1,
		CentreGiveBack = 0.25,
		-- Easing back out once the way is clear again. Coming in is instant.
		ReturnSeconds = 0.18,
		-- Small bumps in the ground are smoothed over this long; the camera
		-- never trails a jump or a fall by more than HeightMaxLag studs.
		HeightSmoothSeconds = 0.07,
		HeightMaxLag = 1.5,
		-- Frames the zoom is pinned to the view's distance when it opens.
		ZoomSettleFrames = 3,
		-- How often the list of things the camera passes through is rebuilt.
		FilterRefreshSeconds = 0.5,
		-- Pushed up against the player, the camera sees through them: their own
		-- body starts to fade at StartDistance studs and is as faint as it gets
		-- (Most, 1 = gone) by EndDistance. BodyHalfHeight is how far the body
		-- reaches above and below its middle.
		Fade = {
			StartDistance = 5,
			EndDistance = 2,
			Most = 0.9,
			BodyHalfHeight = 2.5,
		},
		-- Waiting this long for a body to follow is worth a warning.
		FollowWarnSeconds = 4,

		-- HOW THE SHOULDER VIEW REACTS (FeelController). The owner's picks on the
		-- camera taste test, 2026-12-29: a strong sprint, little of everything
		-- else, no lean, no freeze on a hit, no blur when turning.
		Feel = {
			-- "Sprint: medium."
			Sprint = {
				FovDegrees = 14,
				Back = 1, -- studs
				Down = 0.5,
				Seconds = 0.28,
				LeastSpeed = 8, -- studs/s; pushing at a wall is not sprinting
			},
			-- "Footsteps: a little."
			Steps = {
				Up = 0.09, -- studs
				Side = 0.05,
				RollDegrees = 0.25,
				StudsPerStride = 10, -- two steps
				FullSpeed = 15, -- studs/s
				Seconds = 0.15,
			},
			-- "Landing: a little." Push is studs/s for a landing at
			-- UsualFallSpeed, about an ordinary jump's.
			Landing = {
				Push = 9,
				UsualFallSpeed = 50,
				LeastFallSpeed = 22,
				MostTimes = 1.8,
				Stiffness = 170,
				Damping = 17,
			},
			-- "Getting hit: a little."
			Hurt = {
				RedStrength = 0.4,
				FadeSeconds = 0.4,
				Studs = 0.1,
				RollDegrees = 0.5,
				LeastDamage = 1,
			},
			-- "Standing still: gentle drift."
			Drift = {
				AfterSeconds = 2.5,
				StillSpeed = 0.5, -- studs/s
				Side = 0.5, -- studs
				Up = 0.25,
				SideSeconds = 9,
				UpSeconds = 6,
				InSeconds = 1.2,
				OutSeconds = 0.2,
			},
			-- "A new place: rises up high." It plays when the player is within a
			-- place's radius and looking at least this near to it.
			NewPlace = {
				Up = 16, -- studs
				Back = 20,
				DownDegrees = 6,
				RiseSeconds = 2.4,
				HoldSeconds = 2,
				FallSeconds = 1.6,
				FacingDegrees = 30,
			},
			-- The last three were "can't decide": the owner tried every option in
			-- the open world test and kept these (2026-12-30).
			-- In a fight the camera backs up a little. An enemy this near counts
			-- as one, until it is LeaveStuds away.
			Fight = {
				NearStuds = 32,
				LeaveStuds = 42,
				Seconds = 0.45,
				Back = 4, -- studs
				Up = 0.8,
				DownDegrees = 2,
			},
			-- The player's own hit landing: a little shake.
			Hit = { Studs = 0.1, RollDegrees = 0.5 },
			-- The camera follows a little loosely, never further behind than
			-- TrailMaxStuds.
			TrailSeconds = 0.05,
			TrailMaxStuds = 5,
			ShakeSeconds = 0.13, -- how fast a shake dies away
			-- Beside a wall, and while locked on, only this share of the steps,
			-- drift and shake is shown.
			RoomByWall = 0.4,
			LookRoundSeconds = 0.25, -- how often it looks for enemies and places
		},
	},

	-- === LENS LOOK (on trial) ===
	-- A crisp finish laid over the world's own lighting, never instead of it.
	-- The player picks a level (SettingsCore "LensQuality", default OFF).
	Lens = {
		-- What each level draws. OFF draws nothing.
		Levels = {
			OFF = {},
			LIGHT = { Grade = true },
			FULL = { Grade = true, DepthOfField = true, Bloom = true, Edges = true, Sun = true },
		},
		Look = {
			-- On top of the world's own grade, so both stay small.
			Contrast = 0.05,
			Saturation = 0.05,
			-- How far the picture turns to WarmTint: 0 not at all, 1 all the way.
			Warmth = 1,
			-- How dark the very edge of the screen gets.
			Edges = 0.3,
			-- Glare and spots of light when looking at the sun.
			Sun = 0.35,
			-- Only the far distance softens: nothing near, and nothing within
			-- InFocusRadius studs of what is in focus. Measured in Studio at top
			-- quality (2026-12-29): the radius sets how soft the far land gets
			-- (at 300 the blur is all but gone, at 100 it is a smear), while
			-- FarIntensity is nearly a switch: 0.25 and 0.35 look the same,
			-- below 0.25 much fainter.
			NearIntensity = 0,
			FarIntensity = 0.3,
			InFocusRadius = 200,
			-- Used only where the world has no bloom of its own.
			BloomIntensity = 0.15,
			BloomSize = 18,
			BloomThreshold = 1.2,
		},
		-- "Colour mood: warm gold" (owner, 2026-12-29). A tint can only take
		-- light away, so WarmBrightness gives some back. Any yellower turns blue
		-- sky green (Studio, 2026-12-29).
		WarmTint = { R = 1, G = 0.925, B = 0.84 },
		WarmBrightness = 0.04,
		-- Looking at the sun. Strength 1 is the most of each.
		Sun = {
			RaysIntensity = 0.12,
			RaysSpread = 0.6,
			-- Spots along the line from the sun through the middle of the
			-- picture: how far along (1 = the middle), size as a share of the
			-- picture's height, and how solid.
			Spots = {
				{ Along = 0.7, Size = 0.09, Solid = 0.3, Color = { R = 0.6, G = 0.85, B = 1 } },
				{ Along = 1.25, Size = 0.17, Solid = 0.2, Color = { R = 1, G = 0.78, B = 0.55 } },
				{ Along = 1.6, Size = 0.06, Solid = 0.32, Color = { R = 0.75, G = 1, B = 0.8 } },
				{ Along = 2.05, Size = 0.24, Solid = 0.13, Color = { R = 0.85, G = 0.75, B = 1 } },
			},
			CheckSeconds = 0.15, -- how often it asks whether the sun is hidden
			CheckStuds = 3000,
			FadeSeconds = 0.18,
			LeastHeight = 0.03, -- the sun's height, 0 to 1, below which it has set
		},
		-- What /lens may change live, and how far.
		TuneLimits = {
			Warmth = { Min = 0, Max = 1.5 },
			Edges = { Min = 0, Max = 1 },
			Sun = { Min = 0, Max = 1 },
			Contrast = { Min = -0.2, Max = 0.4 },
			Saturation = { Min = -0.5, Max = 0.5 },
			FarIntensity = { Min = 0, Max = 1 },
			InFocusRadius = { Min = 100, Max = 1000 },
			BloomIntensity = { Min = 0, Max = 1 },
		},
		-- Locked on or fighting, the far distance sharpens this fast, all the
		-- way; afterwards it softens again this slowly.
		ClearSeconds = 0.08,
		ReturnSeconds = 1.2,
		-- Moving the focus between the player and a locked target.
		FocusSeconds = 0.2,
		-- A change smaller than this is not worth writing to the effect.
		IntensityEpsilon = 0.005,
		FocusEpsilon = 0.5, -- studs
	},

	-- === LOCK-ON ===
	-- Optional: everything plays without it. A target is any model the game
	-- tags with Constants.NAMES.LOCK_ON_TAG (the spawner tags it; the enemy
	-- asset is never edited). Over-the-shoulder camera while locked.
	LockOn = {
		Range = 90, -- studs, to acquire
		BreakRange = 120, -- studs, past this the lock drops
		-- Candidates must sit within this angle of the camera's look.
		MaxAngleRadians = math.rad(60),
		-- Score = angle weight x angle + distance / Range; lowest wins, so the
		-- thing you look at beats the thing that is merely close.
		AngleWeight = 2,
		-- Out of sight this long and the lock drops.
		LostSightSeconds = 1.5,
		-- The camera: behind and over the right shoulder.
		CameraDistance = 11,
		ShoulderOffset = 2.4, -- studs right
		ShoulderHeight = 2.2, -- studs above the root
		CameraLift = 1.6,
		-- How far toward the target the camera looks (0 = at the player).
		LookBias = 0.55,
		-- A tall target is aimed at no higher than this above the player's
		-- root, so a boss never pulls the camera into the sky.
		MaxAimHeight = 9,
		-- Seconds for the camera to close most of the gap; smooth, not floaty.
		CameraSmoothSeconds = 0.08,
		-- The camera never sits closer to the player than this after a wall
		-- pulls it in.
		CameraMinDistance = 3,
		-- Letting go of a lock eases the view back to the normal (or
		-- shoulder) camera over this long instead of snapping (owner, 2026-09-28).
		ReleaseBlendSeconds = 0.4,

		-- === SWITCHING TARGETS ===
		-- While locked, flick the mouse or the right stick sideways (or tap
		-- Next on touch) to move the lock one target that way.
		SwitchMousePixels = 60, -- sideways mouse travel that counts as a flick
		SwitchMouseWindowSeconds = 0.25, -- ...if it happens within this long
		SwitchStickThreshold = 0.7, -- right-stick X past this is a flick
		SwitchStickRest = 0.3, -- and it must return inside this before the next
		SwitchCooldownSeconds = 0.3, -- between two switches
		-- A candidate must sit at least this far to the side (in the camera's
		-- unit-direction space) to count as "that way", so two enemies stood
		-- almost in line do not flip-flop.
		SwitchMinOffset = 0.02,
	},

	-- Player combat, weapons and equipment (build spec §7.9,
	-- docs/COMBAT_FOUNDATION.md). Shared thresholds only: every attack's own
	-- timing, reach and damage live in its weapon file under Content/Weapons.
	-- The standard body (owner 2026-10-13): every player spawns on the default blocky R15 body at these scales,
	-- keeping their accessories, clothing, face and colours (Util/AvatarStandard). The animation tooling is authored
	-- against exactly this body; change the scales and grips / reach / clipping must be re-checked.
	Avatar = {
		-- Coming back (server bootstrap; CharacterAutoLoads is off, so nothing else does it). A player this far below
		-- the floor of where they are has fallen off the map. Falling comes back sooner: there is nothing to watch.
		RespawnSeconds = 2.5,
		FallRespawnSeconds = 0.4,
		FallBelowFloorStuds = 300,
		FallCheckSeconds = 0.25,
		-- Checks in a row that must agree: just after a move between maps the server can still see the old position.
		FallConfirmChecks = 3,
		Standardize = true,
		ResetBodyParts = true,
		Scales = {
			HeightScale = 1,
			WidthScale = 1,
			DepthScale = 1,
			HeadScale = 1,
			BodyTypeScale = 0,
			ProportionScale = 0,
		},
	},
	Combat = {
		-- An attack costs its authored StaminaCost times this, by movement
		-- profile: stamina is unlimited in the hub (owner, 2026-09-28), so
		-- attacks are free there too.
		StaminaMultiplier = { HUB = 0, EXPEDITION = 1 },
		-- Attacks may START while airborne (§7.10 jump attacks: the moveset's Entry.AIR). A running
		-- attack is unaffected by leaving or reaching the ground.
		AllowAirborneAttacks = true,
		LandingRiseTolerance = 4, -- studs/s, tolerate small upward motion on a slope or step
		-- An airborne press is a RUNNING jump attack (Entry.AIR_RUN) when the body moves at least this fraction
		-- of the profile's walking (running) speed.
		RunningJumpSpeedFraction = 0.8,
		-- ONE pending attack intent is kept this long before it expires.
		InputBufferSeconds = 0.35,
		-- Input bindings: each action lists Enum.UserInputType / Enum.KeyCode
		-- names (a name resolves as a UserInputType first, then a KeyCode).
		-- Bound through ContextActionService with a Pass result, so the default
		-- camera and GUI buttons still see the input.
		Inputs = {
			LIGHT = { "MouseButton1", "ButtonR1" },
			HEAVY = { "MouseButton2", "ButtonR2" },
			GRIP = { "Z", "ButtonY" },
			-- Stow only (§7.10). A fresh primary press draws.
			SHEATHE = { "H", "DPadUp" },
		},
		-- Outside shoulder view M1 taps light on release, holding fires one
		-- normal heavy at this threshold. Right mouse is free for the camera.
		HeavyHoldSeconds = 0.2,
		-- A request's aim may differ this much from the character's facing
		-- (or its lock-on direction) before the server refuses it. 180 makes it
		-- only a sanity bound (finite, non-zero): the client aims by camera or
		-- target, which may be directly behind the body.
		MaxAimDeviationDegrees = 180,
		-- Grips: a weapon's default grip id and an optional alternate.
		GripIds = { "ONE", "TWO" },
		EquippedWeaponGripAttribute = "EquippedWeaponGrip",
		-- Per-player pause between accepted grip requests.
		GripSwitchCooldownSeconds = 0.4,
		-- Sheathing (§7.10): the Player attribute that replicates it, and the per-player pause between requests.
		EquipmentSheathedAttribute = "EquipmentSheathed",
		SheatheCooldownSeconds = 0.5,
		-- A DISSOLVE holster (§7.10, drawn by each client's WeaponDissolveController): the front that eats the weapon
		-- runs tip to pommel (pommel to tip when it re-forms) in DissolveSeconds, shedding embers that drift up and
		-- fade. A wider DissolveFrontStuds softens the front (the last stretch of each part thins out before it goes).
		DissolveSeconds = 0.6,
		DissolveFrontStuds = 0.6,
		DissolveEmbersPerSecond = 90,
		DissolveEmberSize = 0.14,
		DissolveEmberSeconds = 0.55,
		DissolveEmberRiseStuds = 1.6,
		DissolveEmberSpreadStuds = 0.5,
		-- The server accepts a cancel notice this much after its window
		-- closed on its own clock (the notice crosses the network).
		CancelToleranceSeconds = 0.12,
		-- The server's budget per player for attack requests AND cancel
		-- notices: a burst, refilled steadily.
		RequestBurst = 6,
		RequestRefillPerSecond = 5,
		-- Hard caps so no tick's work can grow without bound.
		MaxLiveAttacks = 48,
		MaxLiveProjectiles = 96,
		MaxTargetsPerQuery = 48,
		-- Hits are only tested against targets inside this reach beyond an
		-- attack's own reach (a cheap broad phase over registered targets).
		BroadPhaseSlackStuds = 6,
		-- A projectile spawned this far (studs) from the validated root at
		-- most; the server never takes a client muzzle position.
		MaxProjectileSpawnOffsetStuds = 8,
		-- Equipment / model.
		WeaponModelName = "LuckboundWeapon",
		EquippedWeaponAttribute = "EquippedWeaponId",
		EquipmentRevisionAttribute = "EquippedWeaponRevision",
		GripHandPartName = "RightHand",
		-- How a swap treats an attack in flight: refused unless this is true.
		SwapDuringAttack = false,
		-- Test targets for /combatdummies.
		Dummy = {
			Health = 400,
			Radius = 2.2,
			Height = 6,
			Count = 3,
			MaxCount = 8,
			ForwardStuds = 12,
			SpacingStuds = 9,
			RespawnSeconds = 3,
		},
	},

	Debug = {
		-- publish each sky creature's steering inputs as the `SkyDbg` attribute (turn off when done tuning)
		SkyDebug = false,
		-- === DEVELOPER COMMANDS -- NEVER SHIP EITHER OF THESE TRUE ===
		--
		-- Both are ON for the current testing phase, at the owner's request,
		-- and both are belt-and-braces gated at the point of use: DebugSystem
		-- additionally requires RunService:IsStudio() or the place creator, so
		-- flipping these on a live place still does not hand commands to a
		-- stranger. Turn them off before the place is public anyway -- defence
		-- in depth is not a reason to leave the front door open.
		AllowCommands = true,
		AllowForcedRolls = true,
		-- Space between catalogue pieces that cannot join on the observation line.
		TestChunkGap = 8,
		TestDurationSeconds = 3600,

		-- How fast /fly moves, in studs per second.
		FlySpeed = 120,
		-- The developer panel (UI/DevPanel): the key that opens it, how many
		-- output lines it keeps, and how many autocomplete rows it shows.
		PanelKey = "F4", -- an Enum.KeyCode name (a string: GameConfig loads headless)
		PanelLogLines = 120,
		-- The dev panel resizes from its corner grip, down to this floor.
		PanelMinWidth = 460,
		PanelMinHeight = 380,
		PanelSuggestions = 10,
		ChunkLabelHeight = 40, -- studs above a chunk's centre for its /chunks label
		-- Guard rails on /speed, so a typo does not launch the character into
		-- the skybox and require a rejoin.
		MinWalkSpeed = 1,
		MaxWalkSpeed = 500,

		-- /dummies: plain lock-on targets for testing lock-on and switching
		-- before any enemy spawns. An arc in front of the player.
		DummyDefaultCount = 3,
		DummyMaxCount = 6,
		DummyDistanceStuds = 30,
		DummySpacingStuds = 14,
		DummyHeightStuds = 8,
		-- Ground further below you than this is not yours: the open world's land is
		-- built on each player's side, so the server only finds what lies under it.
		-- The dummies then stand at your own feet's height.
		DummyMaxDropStuds = 60,

		LogEveryRoll = true,
	},

	-- A world's ambience (its Environment's Atmosphere, CloudSea, Motes and
	-- post-effects), drawn client-side by AmbienceController. The dials here are
	-- about the DEVICE, not the world: how much of the ambience to draw.
	Ambience = {
		-- Scale used when the player's graphics are on Automatic, which does not
		-- report what the engine chose. Middling, because the devices left on
		-- Automatic are mostly the phones this protects.
		AutomaticQuality = 0.6,
		-- The least a manual graphics level can scale ambience to. Level 1 still
		-- gets a thin sea rather than none: an empty void reads as a bug.
		QualityFloor = 0.3,
		-- How often cloud layers beyond the nearest are moved, per second. They
		-- are far away and slow, so full frame rate buys nothing visible.
		FarLayerHz = 20,
		-- Fixed rendering budget for distant ribbon scenery.
		Ribbons = { MaxCount = 8, UpdateHz = 10, Segments = 12 },

		-- AMBIENT SCENERY (CHUNK_AUTHORING.md convention 6): the props a kit
		-- ships apart from its pieces, placed and animated on each client.
		-- Scenario atmospheres (Content/Atmospheres): each run draws one from its
		-- seed, or keeps the world's own air. BaseWeight is the world's own share
		-- against 1 per profile (2 with seven profiles = 2 in 9 runs plain).
		-- /atmosphere forces one in Studio.
		-- Owner release gate: every world uses BASE until variant atmospheres reopen.
		Atmospheres = { Enabled = false, BaseWeight = 2 },
		Props = {
			-- On since Sky Citadel's structure-only meshes went live
			-- (2026-09-23). A world still on meshes with its props baked in
			-- must have no Content/Props file, or every crystal shows twice.
			Enabled = true,
			-- The quality scale a detail tier needs: tier 1 always, tier 2 on
			-- anything above low graphics, tier 3 only on high.
			TierMinQuality = { 0, 0.45, 0.8 },
			-- Props farther than this from the camera hold still. Nobody can
			-- see a crystal bob from a kilometre away, and moving it costs.
			AnimateRadius = 700,
			-- Motion per animation class (PropCore.ANIMS says which prop gets
			-- which). Periods in seconds, distances in studs, angles in
			-- radians. Deliberately small and slow: scenery, not spectacle.
			Float = { Amplitude = 0.8, Period = 8 },
			Hover = { Amplitude = 0.6, Period = 7, SpinPeriod = 40 },
			Spin = { Period = 90 },
			-- A hoop over the path only turns in its own plane, and slowly.
			Roll = { Period = 120 },
			Moored = { Amplitude = 0.35, Period = 6, Rock = 0.04 },
			Tumble = { Amplitude = 0.7, Period = 11, Rock = 0.15 },
			-- One lap of the flock. Bob must stay <= the generator's BIRD_BOB
			-- (0.6), the clearance every bird's circle was proven with.
			Bird = { Period = 36, Speed = 14, Bob = 0.5, Bank = 0.25 }, -- Speed: studs/s, same for every bird
			-- Map-wide gliders (skyrays). Reach: the fraction of the map's
			-- radius the circle breathes in and out by; Altitude: studs above
			-- the highest chunk floor, clear of every crown (Ethereal Scape's
			-- CROWN_TOP is 160); Spread: the flock's height band above that.
			Glide = {
				Period = 90,
				Speed = 16,
				Bob = 1.5,
				Bank = 0.2,
				Reach = 0.08,
				ReachPeriod = 180,
				Altitude = 172,
				Spread = 40,
			},
			-- A wingbeat: radians each way from the modelled pose, and seconds.
			Wing = { Amplitude = 0.45, Period = 0.7 },
			-- Banners rocking in the wind: radians each way about the centre.
			Sway = { Angle = 0.03, Period = 5, Enabled = true, Strength = 1, Speed = 1 },
			Foliage = { Angle = 0.065, Period = 3.6, GustAngle = 0.012, GustPeriod = 1.1 },
			Drift = { Amplitude = 3, Period = 38, Reach = 18 },
			Backdrop = { Amplitude = 3.5, Period = 24 },
			Pulse = { Period = 4, MinimumBrightness = 0.82 },
		},
	},
	-- Loot, fixtures and vault keys (build spec §7.5, owner-directed
	-- 2026-09-23). What drops is content (Content/LootPools); these are the
	-- rules around it.
	Loot = {
		-- Keys a player may hold of any one kind. Using one takes it to zero.
		MaxKeysPerKind = 1,
		-- Until bosses exist (still §7-excluded), "the boss is defeated" means
		-- a party member first stands in the arena. Turn off to make the key
		-- and the boss pool unreachable, as they will be until then.
		BossDefeatStandIn = true,
		-- Seconds between checks for someone standing in the arena, how much of
		-- the arena piece's width counts as "in it", and how far below its
		-- deck a player still counts (a jump off the edge does not).
		ArenaCheckSeconds = 0.5,
		ArenaRadiusFraction = 0.45,
		ArenaBelowStuds = 20,
		-- Prompts on chests and the vault.
		PromptDistance = 10,
		PromptHoldSeconds = 0.6,
		-- The server re-checks distance with this much slack for lag.
		PromptSlackStuds = 6,
		-- A locked vault says so at most this often per player.
		RefusalCooldownSeconds = 1,
		-- How opened and shimmering fixtures move (FixtureCore).
		Fixture = {
			LidAngle = 1.9, -- radians the lid swings back
			LidSeconds = 0.8,
			DoorTurns = 2, -- the vault's dial spins home twice
			DoorSeconds = 2.4,
			-- Studs it then slides back into the vault's dark tunnel (12 deep in
			-- the treasury): past its own 2.9 thickness, so it ends inside.
			DoorRecess = 6,
			DoorRecessSeconds = 1.5,
			PulsePeriod = 3.2, -- the forcefield's slow breath
			MinTransparency = 0.35,
			MaxTransparency = 0.7,
		},
	},
}

return deepFreeze(GameConfig)
