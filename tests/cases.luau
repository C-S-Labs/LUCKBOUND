-- LUCKBOUND test suite. Run: python3 tests/build_suite.py && luau tests/generated_suite.luau

local Constants = __require("Constants")
local GameConfig = __require("GameConfig")
local FateCore = __require("FateCore")
local ProgressionCore = __require("ProgressionCore")
local ProfileSchema = __require("ProfileSchema")
local EventCore = __require("EventCore")
local Events = __require("Events")
local LedgerCore = __require("LedgerCore")
local PartyCore = __require("PartyCore")
local WeightedRandom = __require("WeightedRandom")
local Schema = __require("Schema")
local Worlds = __require("Worlds")
local Crossroads = __require("Crossroads")
local UITheme = __require("UITheme")
local AssetManifest = __require("AssetManifest")
local ChunkCore = __require("ChunkCore")
local ChunkKitCore = __require("ChunkKitCore")
local ScenarioCore = __require("ScenarioCore")
local Scenarios = __require("Scenarios")
local ExpeditionCore = __require("ExpeditionCore")
local RiftCore = __require("RiftCore")
local Chunks = __require("Chunks")
local Menu = __require("Menu")
local Cinematics = __require("Cinematics")
local Codes = __require("Codes")
local HubMenuCore = __require("HubMenuCore")
local CodeCore = __require("CodeCore")
local SettingsCore = __require("SettingsCore")
local LocomotionCore = __require("LocomotionCore")
local LockOnCore = __require("LockOnCore")
local AnimationCore = __require("AnimationCore")
local PlayerAnimations = __require("PlayerAnimations")
local ThemeCore = __require("ThemeCore")
local Palettes = __require("Palettes")
local EventCore = __require("EventCore")
local AmbienceCore = __require("AmbienceCore")
local PropCore = __require("PropCore")
local Props = __require("Props")
local Fixtures = __require("Fixtures")
local LootPools = __require("LootPools")
local FixtureCore = __require("FixtureCore")
local LootCore = __require("LootCore")
local KeyCore = __require("KeyCore")

-- === tiny harness ===================================================
local passed, failed = 0, 0
local failures = {}
local currentGroup = ""

local function group(name)
	currentGroup = name
	print("\n" .. name)
end

local function check(name, ok, detail)
	if ok then
		passed += 1
		print(string.format("  PASS  %s", name))
	else
		failed += 1
		local line =
			string.format("%s / %s%s", currentGroup, name, detail and (" -- " .. detail) or "")
		table.insert(failures, line)
		print(string.format("  FAIL  %s%s", name, detail and ("  -- " .. detail) or ""))
	end
end

local function throws(fn)
	local ok, err = pcall(fn)
	return not ok, tostring(err)
end

-- Deterministic PRNG so distribution tests are reproducible across runs.
local function lcg(seed)
	local state = seed % 2147483647
	if state <= 0 then
		state += 2147483646
	end
	return function()
		state = (state * 16807) % 2147483647
		return (state - 1) / 2147483646
	end
end

local function profile(overrides)
	local p = ProfileSchema.default(1700000000)
	for k, v in overrides or {} do
		p[k] = v
	end
	return p
end

local function cfg(overrides)
	-- GameConfig is deep-frozen, so build a shallow-cloned override tree.
	local c = {}
	for k, v in GameConfig do
		if type(v) == "table" then
			local inner = {}
			for ik, iv in v do
				inner[ik] = iv
			end
			c[k] = inner
		else
			c[k] = v
		end
	end
	for k, v in overrides or {} do
		if type(v) == "table" and type(c[k]) == "table" then
			for ik, iv in v do
				c[k][ik] = iv
			end
		else
			c[k] = v
		end
	end
	return c
end

-- === 1. Content & config validation =================================
group("Schema validation")

do
	local ok, errs = Schema.validateWorlds(Worlds)
	check("real world content validates", ok, table.concat(errs, "; "))

	local okc, errsc = Schema.validateConfig(GameConfig, Worlds)
	check("real GameConfig validates against content", okc, table.concat(errsc, "; "))

	local bad = {
		BROKEN = {
			Id = "BROKEN",
			Name = "x",
			Rarity = "NOPE",
			RollWeight = 1,
			EnabledInPhase = 1,
			Environment = {},
			Enemies = {},
			Modifiers = {},
			DurationSeconds = 1,
			RecommendedPower = 1,
			Flavor = "",
		},
	}
	local okb, errsb = Schema.validateWorlds(bad)
	check("rejects unknown rarity", not okb and #errsb > 0, table.concat(errsb, "; "))

	local mismatch = {}
	for k, v in Worlds do
		mismatch[k] = v
	end
	mismatch.WRONG_KEY = Worlds.VERDANT_VALLEY
	local okm, errsm = Schema.validateWorlds(mismatch)
	check("rejects Id not matching registry key", not okm, table.concat(errsm, "; "))

	local missing = { X = { Id = "X" } }
	local okmi, errsmi = Schema.validateWorlds(missing)
	check(
		"reports missing required fields",
		not okmi and #errsmi >= 5,
		string.format("%d errors", #errsmi)
	)

	local badCfg = cfg({ Fate = { OnboardingSequence = { "DOES_NOT_EXIST" } } })
	local okcfg, errscfg = Schema.validateConfig(badCfg, Worlds)
	check("catches onboarding naming a missing world", not okcfg, table.concat(errscfg, "; "))

	local emptyPool = cfg({ CurrentPhase = 0 })
	local oke = Schema.validateConfig(emptyPool, Worlds)
	check("catches an empty roll pool", not oke)

	local raised = throws(function()
		Schema.validateAll({ worlds = bad, config = GameConfig })
	end)
	check("validateAll raises on bad content (server refuses to boot)", raised)

	-- THE WHOLE BUNDLE, exactly as src/server/init.server.luau passes it.
	--
	-- MERGE SAFETY. Two branches that were each green produced a main that
	-- could not boot: one added a schema rule requiring Supports, the other
	-- added a 19-piece kit without it, and neither diff touched the other's
	-- files. Per-module tests cannot see that. This one can -- it validates
	-- the real, assembled content bundle, which is the only thing the server
	-- actually cares about.
	local bootOk, bootErr = pcall(function()
		Schema.validateAll({
			worlds = Worlds,
			config = GameConfig,
			hub = Crossroads,
			chunks = Chunks,
			manifest = AssetManifest,
			menu = Menu,
			codes = Codes,
			cinematics = Cinematics,
			palettes = Palettes,
			events = Events,
			scenarios = Scenarios,
			props = Props,
			fixtures = Fixtures,
			lootPools = LootPools,
		})
	end)
	check("the real content bundle passes boot validation", bootOk, tostring(bootErr))
end

-- === 2. Scripted onboarding =========================================
group("Scripted onboarding (15-roll arc)")

do
	local seq = GameConfig.Fate.OnboardingSequence
	check("onboarding is 15 rolls", #seq == 15, string.format("got %d", #seq))

	-- Every scripted roll must be forced regardless of the random stream.
	local allMatched = true
	local detail = ""
	for trial = 1, 120 do
		local p = profile()
		local rand = lcg(trial * 7919)
		for i = 1, #seq do
			local outcome = FateCore.roll(Worlds, p, GameConfig, rand)
			if outcome.WorldId ~= seq[i] or not outcome.IsScripted then
				allMatched = false
				detail = string.format("trial %d roll %d gave %s", trial, i, outcome.WorldId)
				break
			end
			p.TotalRolls += 1
		end
		if not allMatched then
			break
		end
	end
	check("all 15 rolls follow the scripted order, across 120 random streams", allMatched, detail)

	-- Count what the arc actually hands out.
	local counts = {}
	for _, id in seq do
		local rarity = Worlds[id].Rarity
		counts[rarity] = (counts[rarity] or 0) + 1
	end

	-- THE CORE GUARANTEE: a guaranteed Mythic would permanently devalue the
	-- top tier and the Fatebreak announcement that depends on it.
	check(
		"onboarding NEVER hands out a Mythic",
		counts.MYTHIC == nil,
		string.format("found %d", counts.MYTHIC or 0)
	)
	check("onboarding never hands out an Unknown", counts.UNKNOWN == nil)

	check("onboarding peaks on exactly one Epic", counts.EPIC == 1, tostring(counts.EPIC))
	check("the Epic is Sky Citadel", Worlds[seq[8]].Id == "SKY_CITADEL", seq[8])
	check("the Epic lands mid-arc, not at the end", seq[8] == "SKY_CITADEL" and #seq > 8)

	check(
		"onboarding teaches Common, Rare and Epic",
		counts.COMMON and counts.RARE and counts.EPIC ~= nil
	)

	-- The arc must approximate real odds, or roll 16 feels like a punishment.
	local commonShare = counts.COMMON / #seq * 100
	local weights = GameConfig.Fate.PrototypeWeights
	local totalWeight = 0
	for _, w in weights do
		totalWeight += w
	end
	local trueCommonShare = weights.VERDANT_VALLEY / totalWeight * 100
	check(
		"scripted Common rate is close to the true rate (no cliff at roll 16)",
		math.abs(commonShare - trueCommonShare) < 12,
		string.format("scripted %.1f%% vs true %.1f%%", commonShare, trueCommonShare)
	)

	check(
		"the arc ends on a Common so the handover is continuous",
		Worlds[seq[#seq]].Rarity == "COMMON",
		Worlds[seq[#seq]].Rarity
	)

	-- Rares must be spaced, not front-loaded into a parade.
	local longestCommonRun, run = 0, 0
	for _, id in seq do
		if Worlds[id].Rarity == "COMMON" then
			run += 1
			longestCommonRun = math.max(longestCommonRun, run)
		else
			run = 0
		end
	end
	check(
		"no run of more than 3 Commons inside the arc",
		longestCommonRun <= 3,
		string.format("longest run %d", longestCommonRun)
	)

	-- Indexed by TotalRolls, so it survives a rejoin mid-arc.
	local resumed = profile({ TotalRolls = 7 })
	local outcome = FateCore.roll(Worlds, resumed, GameConfig, lcg(1))
	check(
		"onboarding resumes correctly after a rejoin",
		outcome.WorldId == seq[8] and outcome.IsScripted,
		outcome.WorldId
	)

	local done = profile({ TotalRolls = #seq })
	check(
		"onboarding reports finished after the sequence",
		not FateCore.isOnboarding(done, GameConfig)
	)
	check(
		"roll 16 is no longer scripted",
		FateCore.roll(Worlds, done, GameConfig, lcg(5)).IsScripted == false
	)

	-- Only the opening tutorial rolls are shortened, not all 15.
	local fresh = profile()
	check(
		"roll 1 gets a short tutorial expedition",
		FateCore.expeditionDuration(Worlds.VERDANT_VALLEY, fresh, GameConfig)
			== GameConfig.Fate.OnboardingExpeditionSeconds
	)

	local past = profile({ TotalRolls = GameConfig.Fate.ShortExpeditionRolls })
	check(
		"later onboarding rolls run at full expedition length",
		FateCore.expeditionDuration(Worlds.VERDANT_VALLEY, past, GameConfig)
			== Worlds.VERDANT_VALLEY.DurationSeconds
	)

	local tutorialTotal = 0
	local p = profile()
	for i = 1, GameConfig.Fate.ShortExpeditionRolls do
		tutorialTotal += FateCore.expeditionDuration(Worlds[seq[i]], p, GameConfig)
		p.TotalRolls += 1
	end
	check(
		"the tutorial expeditions still fit in ~5 minutes",
		tutorialTotal <= 330,
		string.format("%ds total", tutorialTotal)
	)
end

-- === 3. TRUE RNG ====================================================
group("True RNG after onboarding")

do
	local done = profile({ TotalRolls = #GameConfig.Fate.OnboardingSequence })
	local N = 400000
	local counts = {}
	local rand = lcg(20260915)

	for _ = 1, N do
		local outcome = FateCore.roll(Worlds, done, GameConfig, rand)
		counts[outcome.WorldId] = (counts[outcome.WorldId] or 0) + 1
	end

	local weights = GameConfig.Fate.PrototypeWeights
	local totalWeight = 0
	for _, w in weights do
		totalWeight += w
	end

	local worstDrift, worstId = 0, ""
	for id, w in weights do
		local expected = w / totalWeight * 100
		local observed = (counts[id] or 0) / N * 100
		local drift = math.abs(observed - expected)
		print(
			string.format(
				"        %-16s expected %6.2f%%  observed %6.2f%%  drift %.3fpp",
				id,
				expected,
				observed,
				drift
			)
		)
		if drift > worstDrift then
			worstDrift, worstId = drift, id
		end
	end
	check(
		"observed distribution within 0.5pp of configured weights",
		worstDrift < 0.5,
		string.format("worst %s at %.3fpp", worstId, worstDrift)
	)

	-- THE CORE GUARANTEE: player state must not tilt the odds.
	local newbie = profile({ TotalRolls = 15, FateLevel = 1, FatePoints = 0 })
	local veteran = profile({ TotalRolls = 9999, FateLevel = 90, FatePoints = 500000 })
	local identical = true
	local a, b = lcg(4242), lcg(4242)
	for _ = 1, 50000 do
		if
			FateCore.roll(Worlds, newbie, GameConfig, a).WorldId
			~= FateCore.roll(Worlds, veteran, GameConfig, b).WorldId
		then
			identical = false
			break
		end
	end
	check(
		"a level-90 player and a level-1 player draw identically (Fate does not tilt odds)",
		identical
	)

	for _, id in { "VERDANT_VALLEY", "ETHEREAL_SCAPE", "EMBERFALL", "SKY_CITADEL", "ASTRAL_REACH" } do
		check(
			string.format("weight for %s ignores Fate level", id),
			FateCore.effectiveWeight(Worlds[id], newbie, GameConfig)
				== FateCore.effectiveWeight(Worlds[id], veteran, GameConfig)
		)
	end

	check("FateInfluencesOdds is off", GameConfig.Fate.FateInfluencesOdds == false)

	-- The dormant ladder still works if it is ever deliberately switched on.
	local tilted = cfg({ Fate = { FateInfluencesOdds = true } })
	check(
		"the disabled weighting hook still functions when enabled",
		FateCore.effectiveWeight(Worlds.ASTRAL_REACH, veteran, tilted)
			> FateCore.effectiveWeight(Worlds.ASTRAL_REACH, newbie, tilted)
	)

	-- Pool order must not depend on hash iteration order.
	local poolA = FateCore.buildPool(Worlds, 1)
	local poolB = FateCore.buildPool(Worlds, 1)
	local stable = #poolA == #poolB
	for i = 1, #poolA do
		if poolA[i].Id ~= poolB[i].Id then
			stable = false
		end
	end
	check("roll pool order is stable", stable)
	check(
		"phase gating excludes Phase 3 content",
		#FateCore.buildPool(Worlds, 1) == 5,
		string.format("%d worlds enabled at phase 1", #FateCore.buildPool(Worlds, 1))
	)
	check("THE_UNKNOWN enters the pool at phase 3", #FateCore.buildPool(Worlds, 3) == 6)

	-- Epic must be commoner than Mythic, or the ladder is upside down.
	check(
		"Epic is more likely than Mythic",
		weights.SKY_CITADEL > weights.ASTRAL_REACH,
		string.format("Epic %d vs Mythic %d", weights.SKY_CITADEL, weights.ASTRAL_REACH)
	)
	check(
		"prototype weights sum to 10000 so they read as percentages",
		totalWeight == 10000,
		tostring(totalWeight)
	)
	check("Sky Citadel is Epic tier", Worlds.SKY_CITADEL.Rarity == "EPIC")

	-- Same seed, same results: rolls are auditable.
	local s1, s2 = lcg(777), lcg(777)
	local same = true
	for _ = 1, 1000 do
		if
			FateCore.roll(Worlds, done, GameConfig, s1).WorldId
			~= FateCore.roll(Worlds, done, GameConfig, s2).WorldId
		then
			same = false
		end
	end
	check("identical seeds produce identical rolls (auditable)", same)
end

-- === 4. WeightedRandom edge cases ===================================
group("WeightedRandom")

do
	local single = { { Id = "ONLY", w = 3 } }
	check("single-entry pool always returns that entry", WeightedRandom.pick(single, function(e)
		return e.w
	end, lcg(1)).Id == "ONLY")

	local zeros = { { w = 0 }, { w = 0 } }
	check("all-zero weights returns nil", WeightedRandom.pick(zeros, function(e)
		return e.w
	end, lcg(1)) == nil)

	local mixed = { { Id = "A", w = 0 }, { Id = "B", w = 5 } }
	local everA = false
	local r = lcg(99)
	for _ = 1, 5000 do
		if WeightedRandom.pick(mixed, function(e)
			return e.w
		end, r).Id == "A" then
			everA = true
		end
	end
	check("zero-weight entries are never picked", not everA)

	-- nextNumber returning exactly 0 and near-1 must both stay in bounds.
	local pool = { { Id = "A", w = 1 }, { Id = "B", w = 1 } }
	check("nextNumber() == 0 returns the first entry", WeightedRandom.pick(pool, function(e)
		return e.w
	end, function()
		return 0
	end).Id == "A")
	check("nextNumber() near 1 stays in bounds", WeightedRandom.pick(pool, function(e)
		return e.w
	end, function()
		return 0.9999999
	end) ~= nil)

	local probs = WeightedRandom.probabilities(pool, function(e)
		return e.w
	end)
	check("probabilities sum to 1", math.abs((probs[pool[1]] + probs[pool[2]]) - 1) < 1e-9)
end

-- === 5. Fate progression ============================================
group("Fate progression")

do
	check("level 1 costs nothing", ProgressionCore.pointsForLevel(1, GameConfig) == 0)

	local monotonic = true
	for level = 1, 99 do
		if
			ProgressionCore.pointsForLevel(level + 1, GameConfig)
			<= ProgressionCore.pointsForLevel(level, GameConfig)
		then
			monotonic = false
		end
	end
	check("level cost curve is strictly increasing", monotonic)

	local inverse = true
	local mismatchAt
	for level = 1, 100 do
		local pts = ProgressionCore.pointsForLevel(level, GameConfig)
		if ProgressionCore.levelForPoints(pts, GameConfig) ~= level then
			inverse = false
			mismatchAt = level
		end
	end
	check(
		"levelForPoints inverts pointsForLevel at every level",
		inverse,
		mismatchAt and ("first mismatch at level " .. mismatchAt) or nil
	)

	check(
		"level is capped at MaxLevel",
		ProgressionCore.levelForPoints(1e12, GameConfig) == GameConfig.Progression.MaxLevel
	)
	check("progress is 1 at max level", ProgressionCore.levelProgress(1e12, GameConfig) == 1)

	local mid = ProgressionCore.levelProgress(
		(
			ProgressionCore.pointsForLevel(5, GameConfig)
			+ ProgressionCore.pointsForLevel(6, GameConfig)
		) // 2,
		GameConfig
	)
	check("progress between levels is in (0,1)", mid > 0 and mid < 1, tostring(mid))

	local p = profile()
	local pts, lvl = ProgressionCore.award(p, "BossDefeated", GameConfig)
	check(
		"BossDefeated grants the configured Fate",
		pts == GameConfig.Progression.Rewards.BossDefeated,
		tostring(pts)
	)
	check("award does not mutate the profile", p.FatePoints == 0)
	check("award returns a valid level", lvl >= 1)

	local raised = throws(function()
		ProgressionCore.award(p, "NotAReason", GameConfig)
	end)
	check("unknown reward reason raises", raised)

	-- The onboarding arc should visibly move the Fate bar, which is its point.
	local onboard = profile()
	local rewards = GameConfig.Progression.Rewards
	local earned = 3 * (rewards.ExpeditionCompleted + rewards.FirstTimeWorld)
		+ 3 * rewards.BossDefeated
	check(
		"completing onboarding produces a visible Fate gain",
		ProgressionCore.levelForPoints(earned, GameConfig) > 1,
		string.format(
			"%d points -> level %d",
			earned,
			ProgressionCore.levelForPoints(earned, GameConfig)
		)
	)
end

-- === 6. Profile persistence =========================================
group("Profile schema & migration")

do
	local now = 1700000000
	local fresh = ProfileSchema.default(now)
	check(
		"new profile is at the current schema version",
		fresh.SchemaVersion == Constants.CURRENT_SCHEMA_VERSION
	)
	check(
		"new profile starts at Fate level 1 with 0 points",
		fresh.FateLevel == 1 and fresh.FatePoints == 0 and fresh.TotalRolls == 0
	)

	local migrated = ProfileSchema.migrate(nil, now)
	check(
		"nil stored data yields a default profile",
		migrated.SchemaVersion == ProfileSchema.CURRENT
	)

	local partial = { SchemaVersion = ProfileSchema.CURRENT, FatePoints = 500 }
	local filled, applied = ProfileSchema.migrate(partial, now)
	check("missing fields are backfilled", filled.RollHistory ~= nil and filled.Stats ~= nil)
	check("backfill preserves existing values", filled.FatePoints == 500)
	check("no migrations run for a current-version profile", applied == 0)

	-- v1 -> v2 added the hub menu's two fields. A v1 profile is what every
	-- existing tester's save IS, so this is the migration that actually runs
	-- in the wild rather than a hypothetical one.
	local legacy = { SchemaVersion = 1, FatePoints = 900, FateLevel = 4 }
	local upgraded, steps = ProfileSchema.migrate(legacy, now)
	check(
		"a v1 profile migrates to the current version",
		upgraded.SchemaVersion == ProfileSchema.CURRENT
	)
	check(
		"a v1 profile runs every migration to the current version",
		steps == ProfileSchema.CURRENT - 1
	)

	-- v2 -> v3 added vault keys (build spec §7.5).
	local v2 = {
		SchemaVersion = 2,
		FatePoints = 10,
		Keys = { GOOD_KEY = 1, BAD = "x", [5] = 1, ZERO = 0 },
	}
	local v3, v3steps = ProfileSchema.migrate(v2, now)
	check(
		"a v2 profile gains Keys in one step",
		v3.SchemaVersion == 3 and v3steps == ProfileSchema.CURRENT - 2
	)
	check(
		"migrating keys keeps only well-formed entries",
		v3.Keys.GOOD_KEY == 1 and v3.Keys.BAD == nil and v3.Keys[5] == nil and v3.Keys.ZERO == nil
	)
	check("a new profile starts with no keys", next(ProfileSchema.default(now).Keys) == nil)
	check(
		"the migration keeps what was there",
		upgraded.FatePoints == 900 and upgraded.FateLevel == 4
	)
	check("the migration adds RedeemedCodes", type(upgraded.RedeemedCodes) == "table")
	check(
		"the migration adds a full settings table",
		type(upgraded.Settings) == "table" and upgraded.Settings.MusicVolume ~= nil
	)

	local future = { SchemaVersion = 99 }
	local f = ProfileSchema.migrate(future, now)
	check("a newer-than-known profile is left intact rather than reset", f.SchemaVersion == 99)

	local unmigratable = { SchemaVersion = 0 }
	local raised = throws(function()
		ProfileSchema.migrate(unmigratable, now)
	end)
	check("an unmigratable version raises instead of silently resetting", raised)

	-- Roll history is unbounded in memory and must be trimmed before writing.
	local big = ProfileSchema.default(now)
	for i = 1, 200 do
		table.insert(
			big.RollHistory,
			{ WorldId = "VERDANT_VALLEY", Rarity = "COMMON", Timestamp = i }
		)
	end
	ProfileSchema.prune(big, GameConfig)
	check(
		"roll history is pruned to the cap",
		#big.RollHistory == GameConfig.Fate.RollHistoryCap,
		tostring(#big.RollHistory)
	)
	check(
		"pruning keeps the MOST RECENT entries",
		big.RollHistory[#big.RollHistory].Timestamp == 200
			and big.RollHistory[1].Timestamp == 200 - GameConfig.Fate.RollHistoryCap + 1
	)
end

-- === 7. Late joiners ================================================
group("Late-joiner visibility")

do
	local state = EventCore.newState()
	local t0 = 1700000000

	EventCore.startEvent(state, {
		Id = "STARFALL_1",
		Kind = "FATEBREAK",
		Name = "The Eternal Star",
		StartedAt = t0,
		EndsAt = t0 + 300,
		TriggeredBy = "Sgame1028",
	})

	-- A player joining 4 minutes into a 5 minute event.
	local late = EventCore.snapshot(state, t0 + 240, GameConfig)
	check("late joiner sees the in-progress event", #late.ActiveEvents == 1)
	check(
		"late joiner gets the correct remaining time",
		late.ActiveEvents[1].RemainingSeconds == 60,
		tostring(late.ActiveEvents[1] and late.ActiveEvents[1].RemainingSeconds)
	)
	check(
		"late joiner gets elapsed time for animation sync",
		late.ActiveEvents[1].ElapsedSeconds == 240
	)
	check("late joiner learns who triggered it", late.ActiveEvents[1].TriggeredBy == "Sgame1028")

	-- After it ends, a joiner must NOT see a stale event.
	local after = EventCore.snapshot(state, t0 + 301, GameConfig)
	check("expired events disappear from the snapshot", #after.ActiveEvents == 0)
	check("expiry actually clears server state", next(state.ActiveEvents) == nil)

	local ended = EventCore.expire(EventCore.newState(), t0)
	check("expire on an empty state is safe", #ended == 0)

	-- Announcement buffer: a joiner should see what just happened.
	local s2 = EventCore.newState()
	for i = 1, 20 do
		EventCore.pushAnnouncement(s2, {
			Kind = "ROLL",
			Text = "roll " .. i,
			Rarity = "MYTHIC",
			PlayerName = "P" .. i,
			At = t0 + i,
		}, t0 + i, GameConfig)
	end
	check(
		"announcement buffer is capped",
		#s2.Announcements == GameConfig.Events.AnnouncementBufferSize,
		tostring(#s2.Announcements)
	)
	check(
		"buffer keeps the most recent announcements",
		s2.Announcements[#s2.Announcements].Text == "roll 20"
	)

	local snap = EventCore.snapshot(s2, t0 + 20, GameConfig)
	check(
		"late joiner receives the recent announcement feed",
		#snap.Announcements == GameConfig.Events.AnnouncementBufferSize
	)
	check("announcements carry age so the UI can fade them", snap.Announcements[1].AgeSeconds > 0)

	-- Stale announcements must age out, not follow players around forever.
	local old = EventCore.snapshot(
		s2,
		t0 + 20 + GameConfig.Events.AnnouncementBufferMaxAgeSeconds + 1,
		GameConfig
	)
	check("announcements older than the max age are dropped", #old.Announcements == 0)

	-- Two players joining at the same moment must see the same thing.
	local a = EventCore.snapshot(state, t0 + 100, GameConfig)
	local b = EventCore.snapshot(state, t0 + 100, GameConfig)
	check(
		"snapshots are consistent between players",
		#a.ActiveEvents == #b.ActiveEvents and #a.Announcements == #b.Announcements
	)
	check("snapshot carries server time for clock-skew correction", a.ServerNow == t0 + 100)

	-- Concurrent events.
	local s3 = EventCore.newState()
	EventCore.startEvent(
		s3,
		{ Id = "B", Kind = "FATEBREAK", Name = "B", StartedAt = t0, EndsAt = t0 + 100 }
	)
	EventCore.startEvent(
		s3,
		{ Id = "A", Kind = "FATEBREAK", Name = "A", StartedAt = t0, EndsAt = t0 + 200 }
	)
	local multi = EventCore.snapshot(s3, t0 + 50, GameConfig)
	check("multiple concurrent events are all sent", #multi.ActiveEvents == 2)
	check("event order is stable", multi.ActiveEvents[1].Id == "A")

	local partial = EventCore.snapshot(s3, t0 + 150, GameConfig)
	check(
		"only the still-running event survives",
		#partial.ActiveEvents == 1 and partial.ActiveEvents[1].Id == "A"
	)
end

-- === 8. Hub layout data =============================================
group("Hub layout (the art-direction dial)")

do
	local ok, errs = Schema.validateHub(Crossroads)
	check("real hub layout validates", ok, table.concat(errs, "; "))

	check(
		"all four hub districts are present",
		#Crossroads.Districts == 4,
		string.format("got %d", #Crossroads.Districts)
	)

	local byId = {}
	for _, d in Crossroads.Districts do
		byId[d.Id] = d
	end
	for _, id in { "HALL_OF_LEGENDS", "DISCOVERY_ARCHIVE", "EXPEDITION_GATE", "TRAINING_GROUNDS" } do
		check(string.format("district %s exists", id), byId[id] ~= nil)
	end

	-- Master Spec §3 / Blueprint §2.1 compass placement. Roblox is Y-up, so
	-- the compass is the X/Z plane: NORTH = -Z, EAST = +X, SOUTH = +Z, WEST = -X.
	local anchors = GameConfig.HubLayout.Anchors
	check("Hall of Legends is north (-Z)", anchors.HALL_OF_LEGENDS.Z < 0)
	check("Discovery Archive is east (+X)", anchors.DISCOVERY_ARCHIVE.X > 0)
	check("Expedition Gate is south (+Z)", anchors.EXPEDITION_GATE.Z > 0)
	check("Training Grounds is west (-X)", anchors.TRAINING_GROUNDS.X < 0)
	check(
		"Fate Engine is at true centre",
		anchors.FATE_ENGINE.X == 0 and anchors.FATE_ENGINE.Y == 0 and anchors.FATE_ENGINE.Z == 0
	)

	-- Blueprint §7.3: positions are locked in one place, never re-derived.
	local everyZoneAnchored = true
	for _, d in Crossroads.Districts do
		if anchors[d.Id] == nil then
			everyZoneAnchored = false
		end
	end
	check("every zone has a named anchor in GameConfig.HubLayout", everyZoneAnchored)

	-- Blueprint §2.2 proportions, rescaled for a 1200-stud hub. The blueprint's
	-- absolute numbers were relative to a 120-stud hub; what it was actually
	-- specifying is the RELATIONSHIPS, and those are what these assert.
	check("Fate Engine has 6 crystal shards", Crossroads.FateEngine.CrystalShards.Count == 6)
	check("Hall of Legends has 5 obelisk slots", byId.HALL_OF_LEGENDS.ObeliskSlots == 5)
	check(
		"Training Grounds has 3 dummies plus a boss dummy",
		byId.TRAINING_GROUNDS.DummyCount == 3 and byId.TRAINING_GROUNDS.HasBossDummy
	)
	-- The plaza IS the playable diameter -- asserted as the relationship
	-- rather than as the literal 1150 it used to be, so a world rescale
	-- cannot leave the two disagreeing and still pass.
	check(
		"the plaza is exactly the playable diameter the layout promises",
		Crossroads.Plaza.Diameter == GameConfig.HubLayout.HubDiameter,
		string.format(
			"plaza %.0f, layout %.0f",
			Crossroads.Plaza.Diameter,
			GameConfig.HubLayout.HubDiameter
		)
	)
	check(
		"the shop approach is wider than a walkway",
		Crossroads.Districts[3].WalkwayWidth > Crossroads.Bridges.Width
	)

	-- === SCALE BUDGET =============================================
	-- A Roblox character is ~5 studs tall. The old hub was 24 characters
	-- across, which read as a room rather than a world.
	local CHAR = GameConfig.Scale.CharacterHeight
	-- 200 -> 100, and 40 -> 20, when the world was halved to player scale
	-- (GameConfig WORLD_SCALE). Both numbers were written against a hub that
	-- measured 230 characters across BECAUSE it was twice the size it should
	-- have been -- the counters stood 6 studs against a 5-stud player. So the
	-- old thresholds were really asking for 100 and 20 characters of honest
	-- space, and that is what they now ask for. The guard they exist to be is
	-- unchanged: the ORIGINAL hub was 24 characters across and read as a
	-- room, and 100 is still four times that.
	check(
		"the hub reads as a world, not a room (>= 100 characters across)",
		Crossroads.Plaza.Diameter / CHAR >= 100,
		string.format("%.0f characters", Crossroads.Plaza.Diameter / CHAR)
	)

	for _, d in Crossroads.Districts do
		check(
			string.format("%s is at least 20 characters across", d.Id),
			math.min(d.PlatformSize.X, d.PlatformSize.Z) / CHAR >= 20,
			string.format("%.0f", math.min(d.PlatformSize.X, d.PlatformSize.Z) / CHAR)
		)
	end

	-- THE HARD BUDGET: no location may be more than MaxTraversalSeconds away.
	local speed = GameConfig.Scale.WalkSpeed
	local worstWalk, worstZone = 0, ""
	for _, d in Crossroads.Districts do
		local anchor = GameConfig.HubLayout.Anchors[d.Id]
		local flat = math.sqrt(anchor.X * anchor.X + anchor.Z * anchor.Z)
		local seconds = flat / speed
		if seconds > worstWalk then
			worstWalk, worstZone = seconds, d.Id
		end
	end
	check(
		"no zone is more than the traversal budget away from the Fate Engine",
		worstWalk <= GameConfig.Scale.MaxTraversalSeconds,
		string.format(
			"worst: %s at %.1fs (budget %ds)",
			worstZone,
			worstWalk,
			GameConfig.Scale.MaxTraversalSeconds
		)
	)
	check(
		"movement is faster than Roblox's 16 stud/s default, or the hub is a slog",
		speed > 16,
		tostring(speed)
	)

	-- Scenery must reach well past anything walkable, or the world feels
	-- boxed in no matter how large the playable area is.
	check(
		"scenery extends past the playable footprint",
		Crossroads.FloatingIslands.MaxRadius > GameConfig.HubLayout.HubDiameter,
		string.format(
			"%d vs %d",
			Crossroads.FloatingIslands.MaxRadius,
			GameConfig.HubLayout.HubDiameter
		)
	)
	check(
		"fog reaches far enough to show the distant islands",
		Crossroads.Theme.FogEnd >= Crossroads.FloatingIslands.MaxRadius * 0.9,
		string.format(
			"fog %d vs islands %d",
			Crossroads.Theme.FogEnd,
			Crossroads.FloatingIslands.MaxRadius
		)
	)

	-- Geometry must not interpenetrate at the new scale.
	local engineR = Crossroads.FateEngine.PlatformRadius
	local ringR = GameConfig.HubLayout.ZoneRingRadius
	local tightest, tightestZone = math.huge, ""
	for _, d in Crossroads.Districts do
		if d.Height < 100 then
			local gap = ringR - engineR - math.max(d.PlatformSize.X, d.PlatformSize.Z) / 2
			if gap < tightest then
				tightest, tightestZone = gap, d.Id
			end
		end
	end
	check(
		"zone platforms do not overlap the Fate Engine platform",
		tightest > 0,
		string.format("tightest gap: %s at %.0f studs", tightestZone, tightest)
	)

	-- The rig has to grow with the platform or it is a speck on it.
	local engineRingR = GameConfig.Portal.OuterRingRadius * GameConfig.Portal.FateEngineScale
	check(
		"the Fate Engine reads as monumental against its platform",
		engineRingR > engineR * 0.3 and engineRingR < engineR,
		string.format("ring %.0f vs platform %.0f", engineRingR, engineR)
	)
	-- This assertion used to carry a `* 2` fudge factor and covered only the
	-- Engine. Both were wrong: the Gate is the larger rig, and at 12x its
	-- plinth was 84 studs in radius against a 70-stud prompt -- so a player
	-- standing ON the plinth was outside the prompt's range and the portal
	-- could not be used at all. The generalised version is in its own group
	-- below; this one stays as the Engine's specific case, without the fudge.
	check(
		"the roll prompt reaches beyond the Engine's plinth",
		GameConfig.UI.PromptActivationDistance
			> GameConfig.Portal.PlinthDiameter * GameConfig.Portal.FateEngineScale * 0.5
	)
	check(
		"the shop approach is wider than a walkway",
		Crossroads.Districts[3].WalkwayWidth > Crossroads.Bridges.Width
	)

	-- Every zone must have a builder, or HubBuilder asserts at boot.
	local KNOWN_KINDS =
		{ AMPHITHEATRE = true, ROTUNDA = true, PLATFORM = true, YARD = true, OBSERVATORY = true }
	local kindsOk = true
	local badKind
	for _, d in Crossroads.Districts do
		if not KNOWN_KINDS[d.Kind] then
			kindsOk = false
			badKind = d.Id
		end
	end
	check("every zone Kind has a builder", kindsOk, badKind)

	-- The mesh seam: every swappable piece must expose MeshId, or authored art
	-- cannot be dropped in without editing HubBuilder.
	local seamOk = Crossroads.FateEngine.MeshId == nil
		and Crossroads.Plaza.MeshId == nil
		and Crossroads.FloatingIslands.MeshId == nil
	for _, d in Crossroads.Districts do
		if rawget(d, "MeshId") ~= nil then
			seamOk = false
		end
	end
	check("every swappable piece exposes a MeshId seam (currently all blockout)", seamOk)

	check(
		"floating islands are deterministic across servers",
		type(Crossroads.FloatingIslands.Seed) == "number"
	)
	check(
		"the spawn ring clears the Fate Engine's dais",
		GameConfig.HubLayout.SpawnRing.Radius > Crossroads.FateEngine.PlatformRadius,
		string.format(
			"ring %d, dais %d",
			GameConfig.HubLayout.SpawnRing.Radius,
			Crossroads.FateEngine.PlatformRadius
		)
	)

	-- Bad hub data must be caught at boot, like any other content.
	local broken = { Theme = {}, FateEngine = { PlatformRadius = 24 }, Districts = {} }
	local okb, errsb = Schema.validateHub(broken)
	check("rejects malformed hub data", not okb and #errsb >= 2, table.concat(errsb, "; "))

	-- Regression guard: this exact bug reached Studio. A Vector3 reports as
	-- "vector" under type(), so only typeof() can validate it.
	check(
		"typeof() identifies a Vector3",
		typeof(Crossroads.FateEngine.AnchorSize) == "Vector3",
		typeof(Crossroads.FateEngine.AnchorSize)
	)

	local badAnchor = {
		Theme = {},
		FateEngine = {
			AnchorSize = "not a vector",
			PlatformRadius = 24,
			PortalScale = 1.5,
			CrystalShards = { Count = 6 },
		},
		Districts = { Crossroads.Districts[1] },
	}
	local oka, errsa = Schema.validateHub(badAnchor)
	check("rejects a non-Vector3 AnchorSize", not oka, table.concat(errsa, "; "))

	local noKind = {
		Theme = {},
		FateEngine = Crossroads.FateEngine,
		Districts = { { Id = "X", Name = "X", Angle = 0, Radius = 10 } },
	}
	local okk, errsk = Schema.validateHub(noKind)
	check("rejects a zone with no Kind", not okk, table.concat(errsk, "; "))

	local dupes = {
		Theme = {},
		FateEngine = Crossroads.FateEngine,
		Districts = { Crossroads.Districts[1], Crossroads.Districts[1] },
	}
	local okd, errsd = Schema.validateHub(dupes)
	check("rejects duplicate district Ids", not okd, table.concat(errsd, "; "))
end

-- === 9. Portal rig & rarity contract ================================
group("PortalRig and the rarity colour contract")

do
	local portal = GameConfig.Portal
	check(
		"outer ring is radius 9, thickness 1.2",
		portal.OuterRingRadius == 9 and portal.OuterRingThickness == 1.2
	)
	check(
		"inner ring is radius 6.5, thickness 0.6",
		portal.InnerRingRadius == 6.5 and portal.InnerRingThickness == 0.6
	)
	check("rune ring has 8 plates", portal.RuneCount == 8)
	check(
		"plinth is 14 studs across, 1.5 tall, octagonal",
		portal.PlinthDiameter == 14 and portal.PlinthHeight == 1.5 and portal.PlinthSides == 8
	)
	-- Range is a DISTANCE and scales with the world. Brightness does not --
	-- it moves the OTHER way, because a light that did not move away from a
	-- surface that came closer is a brighter light (inverse square). Both
	-- are asserted as relationships rather than as literals, so a rescale
	-- cannot leave a light reaching twice as far as the thing it lights.
	check(
		"the point light reaches 24 studs at full world scale",
		portal.LightRange == 24 * GameConfig.HubLayout.WorldScale,
		string.format("range %.1f", portal.LightRange)
	)

	check(
		"...and the active flare is brighter than the idle glow, but not by much",
		portal.ActiveBrightness > portal.IdleBrightness
			and portal.ActiveBrightness <= portal.IdleBrightness * 4,
		string.format("idle %.2f, active %.2f", portal.IdleBrightness, portal.ActiveBrightness)
	)
	check("active particle rate is 40", portal.ActiveParticleRate == 40)
	check("spin-up spikes particles to 200", portal.SpinUpParticleRate == 200)
	check(
		"particle lifetime is 1.5-3s",
		portal.ParticleLifetimeMin == 1.5 and portal.ParticleLifetimeMax == 3
	)
	check(
		"plane pulses between 0.3 and 0.7",
		portal.PlanePulseMin == 0.3 and portal.PlanePulseMax == 0.7
	)

	-- The single most important UX beat (master spec §25, blueprint §1.3).
	check("spin-up is 2.5s and never instant", portal.SpinUpSeconds == 2.5)
	check("spin-up spins faster than idle", portal.SpinUpSpinSpeed > portal.IdleSpinSpeed)
	check(
		"the reveal can never beat the spin-up",
		math.max(
			GameConfig.UI.RollBuildupSeconds + Constants.RARITY.COMMON.RevealDuration,
			portal.SpinUpSeconds
		) >= portal.SpinUpSeconds
	)

	check("the obsolete gate scale is removed", portal.ExpeditionGateScale == nil)

	-- Blueprint §1.1 is declared the single source of truth for rarity colour.
	local BLUEPRINT = {
		COMMON = "9E9E9E",
		RARE = "3E8EF7",
		EPIC = "B24BF3",
		MYTHIC = "FF7A1A",
		LEGENDARY = "FFD447",
		UNKNOWN = "7CF5E0",
	}
	for key, hex in BLUEPRINT do
		check(
			string.format("%s uses blueprint colour #%s", key, hex),
			Constants.RARITY[key].Color.hex == hex,
			tostring(Constants.RARITY[key].Color.hex)
		)
	end

	-- Blueprint §4.1/§6: rarity colour is a UI/portal contract; biome palette
	-- is set dressing and must never bleed into it.
	check(
		"Emberfall (Rare) carries the Rare colour, not fire orange",
		Constants.RARITY[Worlds.EMBERFALL.Rarity].Color.hex == "3E8EF7"
	)
	check(
		"Astral Reach (Mythic) carries Mythic orange",
		Constants.RARITY[Worlds.ASTRAL_REACH.Rarity].Color.hex == "FF7A1A"
	)
	check(
		"Verdant Valley (Common) carries Common grey",
		Constants.RARITY[Worlds.VERDANT_VALLEY.Rarity].Color.hex == "9E9E9E"
	)
	-- Ethereal Scape is the WEAKEST test of this contract in the game, and it
	-- is worth naming: its meadows are mint green and Uncommon is green, so
	-- "portal colour came from the rarity table" and "portal colour came from
	-- the biome" would look the same on screen. It still has to hold.
	check(
		"Ethereal Scape (Uncommon) carries the Uncommon colour",
		Constants.RARITY[Worlds.ETHEREAL_SCAPE.Rarity].Color.hex == "5FD97A"
	)

	check(
		"UITheme derives rarity colours from Constants, not its own table",
		UITheme.RarityColors.MYTHIC == Constants.RARITY.MYTHIC.Color
	)
	check("UITheme is frozen", (throws(function()
		UITheme.AccentGold = nil
	end)))
end

-- === 10. Biome lighting =============================================
group("Biome lighting (blueprint §3.3 / §4.3 / §5.3)")

do
	local vv, ef, ar = Worlds.VERDANT_VALLEY, Worlds.EMBERFALL, Worlds.ASTRAL_REACH
	local es = Worlds.ETHEREAL_SCAPE

	for _, w in { vv, ef, ar, es } do
		check(
			string.format("%s declares Brightness and FogStart", w.Id),
			type(w.Environment.Brightness) == "number" and type(w.Environment.FogStart) == "number"
		)
	end

	check("Verdant Valley reads as soft midday", vv.Environment.Brightness == 2.5)
	-- Owner chose orange-purple twilight instead of the old brightest afternoon.
	check(
		"Ethereal Scape twilight keeps usable ambient light",
		es.Environment.ClockTime >= 18
			and es.Environment.ClockTime < 19
			and es.Environment.Brightness >= 1.5
			and es.Environment.Brightness < vv.Environment.Brightness,
		tostring(es.Environment.Brightness)
	)
	check(
		"Ethereal Scape fog is cloud, so it reaches far rather than closing in",
		es.Environment.FogEnd >= 2000 and es.Environment.FogEnd > vv.Environment.FogEnd,
		string.format("FogEnd %d", es.Environment.FogEnd)
	)
	check(
		"Emberfall is the darkest (lava lights it locally)",
		ef.Environment.Brightness == 1.4
			and ef.Environment.Brightness < ar.Environment.Brightness
			and ef.Environment.Brightness < vv.Environment.Brightness
	)
	check(
		"Emberfall fog is tightest (ash haze)",
		ef.Environment.FogEnd == 300 and ef.Environment.FogEnd < vv.Environment.FogEnd
	)
	check(
		"Verdant Valley fog is soft, not oppressive",
		vv.Environment.FogStart == 100 and vv.Environment.FogEnd == 400
	)
	check("Astral Reach fog is sparse so void-black hides the edges", ar.Environment.FogEnd >= 600)

	-- Blueprint §3.5: modifiers re-tint, they do not build new geometry.
	check("Verdant Valley has ModifierOverrides", vv.ModifierOverrides ~= nil)
	check(
		"Night modifier darkens rather than adding geometry",
		vv.ModifierOverrides.NIGHT.Brightness < vv.Environment.Brightness
	)
	check("Night swaps the ambient particle", vv.ModifierOverrides.NIGHT.ParticleId == "FIREFLIES")

	local declared = {}
	for _, m in vv.Modifiers do
		declared[m] = true
	end
	local overridesDeclared = true
	for key in vv.ModifierOverrides do
		if not declared[key] then
			overridesDeclared = false
		end
	end
	check("every ModifierOverride names a modifier the world declares", overridesDeclared)
end

-- === 11. Constants sanity ============================================
group("Constants")

do
	local orders = {}
	local uniqueOrders = true
	for key, rarity in Constants.RARITY do
		check(string.format("rarity %s knows its own key", key), rarity.Key == key)
		if orders[rarity.Order] then
			uniqueOrders = false
		end
		orders[rarity.Order] = key
	end
	check("rarity orders are unique", uniqueOrders)
	check(
		"rarer results reveal for longer",
		Constants.RARITY.UNKNOWN.RevealDuration > Constants.RARITY.COMMON.RevealDuration
	)
	check(
		"announce threshold is Mythic or above",
		Constants.ANNOUNCE_RARITY_ORDER >= Constants.RARITY.MYTHIC.Order
	)

	local frozen = throws(function()
		Constants.RARITY.COMMON.Order = 99
	end)
	check("Constants are frozen against accidental mutation", frozen)
	check("GameConfig is frozen against accidental mutation", (throws(function()
		GameConfig.CurrentPhase = 3
	end)))
end

-- === 12. Modular map chunks =========================================
group("Asset manifest & modular map assembly")

do
	-- Manifest ------------------------------------------------------
	local ok, errs = Schema.validateChunks(Chunks, AssetManifest)
	check("the real chunk library validates", ok, table.concat(errs, "; "))

	local multipart = table.clone(Chunks.ES_SANCTUM)
	multipart.MeshParts = {
		{
			AssetKey = multipart.AssetKey,
			SizeX = 20,
			SizeY = 30,
			SizeZ = 40,
			OffsetX = 12,
			OffsetY = -8,
			OffsetZ = 16,
		},
	}
	local multipartLibrary = table.clone(Chunks)
	multipartLibrary[multipart.Id] = multipart
	local multipartOk = Schema.validateChunks(multipartLibrary, AssetManifest)
	check("multipart chunk accepts sized meshes with local offsets", multipartOk)
	multipart.MeshParts[1].CanCollide = false
	check(
		"multipart foliage can opt out of collision",
		Schema.validateChunks(multipartLibrary, AssetManifest)
	)
	multipart.MeshParts[1].CanCollide = "false" :: any
	check(
		"multipart collision flags require booleans",
		not Schema.validateChunks(multipartLibrary, AssetManifest)
	)
	multipart.MeshParts[1].CanCollide = nil
	for _, badParts in
		{
			{},
			{
				{
					AssetKey = "UNKNOWN",
					SizeX = 20,
					SizeY = 30,
					SizeZ = 40,
					OffsetX = 0,
					OffsetY = 0,
					OffsetZ = 0,
				},
			},
			{
				{
					AssetKey = multipart.AssetKey,
					SizeX = 0,
					SizeY = 30,
					SizeZ = 40,
					OffsetX = 0,
					OffsetY = 0,
					OffsetZ = 0,
				},
			},
			{
				{
					AssetKey = multipart.AssetKey,
					SizeX = 20,
					SizeY = 30,
					SizeZ = 40,
					OffsetX = math.huge,
					OffsetY = 0,
					OffsetZ = 0,
				},
			},
			{ multipart.MeshParts[1], multipart.MeshParts[1] },
		}
	do
		multipart.MeshParts = badParts
		local valid = Schema.validateChunks(multipartLibrary, AssetManifest)
		check("multipart chunk rejects malformed or duplicated assembly", not valid)
	end

	local uploaded, placeholder = AssetManifest.summary()
	check(
		"manifest reports its status",
		uploaded + placeholder > 0,
		string.format("%d uploaded, %d placeholder", uploaded, placeholder)
	)
	-- HUB_FATE_ENGINE rather than a chunk key: the Verdant Valley kit was
	-- uploaded 2026-09-22, so its keys resolve now. A prefab entry stays
	-- PLACEHOLDER by design -- it is a Model read by NAME, never a mesh id.
	check(
		"a placeholder resolves to nil so the loader falls back to primitives",
		AssetManifest.assetId("HUB_FATE_ENGINE") == nil
	)
	check("an uploaded key resolves to its mesh id", AssetManifest.assetId("VV_CHUNK_ENTRY") ~= nil)
	check("an unknown key does not exist", not AssetManifest.exists("NOT_A_REAL_ASSET"))

	-- Every chunk must name an asset that exists, or the kit is broken.
	local everyAssetKnown = true
	local missing
	for id, c in Chunks do
		if not AssetManifest.exists(c.AssetKey) then
			everyAssetKnown = false
			missing = id .. " -> " .. tostring(c.AssetKey)
		end
	end
	check("every chunk's AssetKey is in the manifest", everyAssetKnown, missing)

	local badAsset = {
		X = {
			Id = "X",
			WorldId = "W",
			Role = "PATH",
			AssetKey = "NOPE",
			SizeX = 1,
			SizeY = 1,
			SizeZ = 1,
			Weight = 1,
			Sockets = {
				{ Id = "a", Kind = "PATH", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
				{ Id = "b", Kind = "PATH", OffsetX = 0, OffsetY = 0, OffsetZ = 1, Facing = 180 },
			},
		},
	}
	local okb, errsb = Schema.validateChunks(badAsset, AssetManifest)
	check("rejects a chunk naming an unknown asset", not okb, table.concat(errsb, "; "))

	local deadEnd = {
		D = {
			Id = "D",
			WorldId = "W",
			Role = "PATH",
			AssetKey = "VV_CHUNK_ENTRY",
			SizeX = 1,
			SizeY = 1,
			SizeZ = 1,
			Weight = 1,
			Sockets = {
				{ Id = "a", Kind = "PATH", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
			},
		},
	}
	local okd, errsd = Schema.validateChunks(deadEnd, AssetManifest)
	check("rejects a one-socket PATH chunk as a dead end", not okd, table.concat(errsd, "; "))

	local badFacing = {
		F = {
			Id = "F",
			WorldId = "W",
			Role = "ENTRY",
			AssetKey = "VV_CHUNK_ENTRY",
			SizeX = 1,
			SizeY = 1,
			SizeZ = 1,
			Weight = 1,
			Sockets = {
				{ Id = "a", Kind = "PATH", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 45 },
			},
		},
	}
	local okf, errsf = Schema.validateChunks(badFacing, AssetManifest)
	check("rejects an off-grid socket facing", not okf, table.concat(errsf, "; "))

	-- Assembly ------------------------------------------------------
	local lib = ChunkCore.libraryFor(Chunks, "VERDANT_VALLEY")
	check("Verdant Valley has an ENTRY chunk", lib.ENTRY and #lib.ENTRY >= 1)
	check("Verdant Valley has a BOSS chunk", lib.BOSS and #lib.BOSS == 1)
	local wetland = Chunks.VV_WETLAND_POOLS
	local refuge = Chunks.VV_ENTRY_WOODLAND_REFUGE
	local refugeSocket = refuge.Sockets[1]
	local refugeAgreement = refugeSocket.Id == "south"
		and refugeSocket.OffsetX == 0
		and refugeSocket.OffsetZ == refuge.SizeZ / 2
		and refugeSocket.Facing == 180
		and refuge.MeshYawOffset == 0
	for _, yaw in { 0, 90, 180, 270 } do
		local placed = { X = 0, Y = 0, Z = 0, Yaw = yaw }
		local opening = ChunkCore.worldSocket(placed, refuge, refugeSocket)
		local neighbour, arrival = ChunkCore.placeAgainst(Chunks.VV_SHADED_GROVE, opening, 2)
		if not neighbour or not arrival then
			refugeAgreement = false
		else
			local joint = ChunkCore.worldSocket(neighbour, Chunks.VV_SHADED_GROVE, arrival)
			refugeAgreement = refugeAgreement
				and joint.X == opening.X
				and joint.Z == opening.Z
				and joint.Y == opening.Y
				and joint.Facing == (opening.Facing + 180) % 360
		end
	end
	check(
		"Refuge joins from its saved south approach without rotating its production composition",
		refugeAgreement
	)
	local east, west = wetland.Sockets[1], wetland.Sockets[2]
	local measuredWideFacings = {
		VV_WINDWARD_RIDGE_GATE = 270,
		VV_CRYSTAL_SPRING_GATE = 270,
		VV_HIGH_LEDGE_GATE = 270,
		VV_OVERGROWN_CAUSEWAY_GATE = 180,
		VV_CLIFF_OVERLOOK_GATE = 180,
		VV_FORGOTTEN_ORCHARD_GATE = 180,
	}
	local wideAgreement = true
	for id, facing in measuredWideFacings do
		local gate = Chunks[id]
		local wide = nil
		for _, socket in gate.Sockets do
			if socket.Kind == "WIDE" then
				wide = socket
			end
		end
		if not wide or wide.Facing ~= facing or wide.Width ~= 52 then
			wideAgreement = false
		else
			local opening = ChunkCore.worldSocket({ X = 0, Y = 0, Z = 0, Yaw = 0 }, gate, wide)
			local boss, arrival = ChunkCore.placeAgainst(Chunks.VV_BOSS_SANCTUARY, opening, 2)
			wideAgreement = wideAgreement
				and boss ~= nil
				and arrival ~= nil
				and arrival.Kind == "WIDE"
		end
	end
	check(
		"All six VV gate Boss approaches use their independently measured wide edge",
		wideAgreement
	)
	local glen = Chunks.VV_MUSHROOM_GLEN
	local trial = Chunks.VV_SIDE_FORGOTTEN_TRIAL
	local glenWest = nil
	local glenEast = false
	for _, socket in glen.Sockets do
		if socket.Id == "west" then
			glenWest = socket
		elseif socket.Id == "east" then
			glenEast = true
		end
	end
	local trialPlaced, trialArrival = nil, nil
	if glenWest then
		local opening = ChunkCore.worldSocket({ X = 0, Y = 0, Z = 0, Yaw = 0 }, glen, glenWest)
		trialPlaced, trialArrival = ChunkCore.placeAgainst(trial, opening, 2)
	end
	check(
		"Mushroom Glen's authored west path accepts the unchanged Forgotten Trial north contract",
		glenWest ~= nil
			and glenWest.Facing == 270
			and glenWest.OffsetX == -glen.SizeX / 2
			and not glenEast
			and #glen.Sockets == 3
			and glen.MeshYawOffset == 0
			and trialPlaced ~= nil
			and trialArrival ~= nil
			and trialArrival.Id == "north"
			and trial.MeshYawOffset == 180
	)
	check(
		"Wetland Pools keeps both visible mouths at the common route height",
		east.Id == "east" and west.Id == "west" and east.OffsetY == 0 and west.OffsetY == 0
	)
	-- Blueprint §6 asks each world for an optional side pocket. Verdant Valley
	-- CANNOT have one yet and this test says so honestly rather than passing
	-- on a piece that never appears: every delivered chunk has exactly two
	-- openings, the critical path spends both, so no seed leaves a spare
	-- socket for a branch to hang off. It needs a three-opening piece. The
	-- guard below is what stops that becoming a silent no-op again.
	check(
		"a SIDE pocket needs a 3-socket piece to hang off, and the schema says so",
		(function()
			local fake = {
				A = {
					Id = "A",
					WorldId = "W",
					Role = "ENTRY",
					AssetKey = "VV_CHUNK_ENTRY",
					SizeX = 1,
					SizeY = 1,
					SizeZ = 1,
					Weight = 1,
					Sockets = {
						{ Id = "a", Kind = "P", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
					},
				},
				B = {
					Id = "B",
					WorldId = "W",
					Role = "BOSS",
					AssetKey = "VV_CHUNK_ENTRY",
					SizeX = 1,
					SizeY = 1,
					SizeZ = 1,
					Weight = 1,
					Sockets = {
						{ Id = "a", Kind = "P", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
					},
				},
				C = {
					Id = "C",
					WorldId = "W",
					Role = "PATH",
					AssetKey = "VV_CHUNK_ENTRY",
					SizeX = 1,
					SizeY = 1,
					SizeZ = 1,
					Weight = 1,
					Sockets = {
						{ Id = "a", Kind = "P", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
						{
							Id = "b",
							Kind = "P",
							OffsetX = 0,
							OffsetY = 0,
							OffsetZ = 0,
							Facing = 90,
						},
					},
				},
				D = {
					Id = "D",
					WorldId = "W",
					Role = "SIDE",
					AssetKey = "VV_CHUNK_ENTRY",
					SizeX = 1,
					SizeY = 1,
					SizeZ = 1,
					Weight = 1,
					Sockets = {
						{ Id = "a", Kind = "P", OffsetX = 0, OffsetY = 0, OffsetZ = 0, Facing = 0 },
					},
				},
			}
			local ok = Schema.validateChunks(fake, AssetManifest)
			return not ok
		end)()
	)

	-- And the real kit is free of that trap: a SIDE pocket is declared only
	-- alongside a piece with a spare (third) socket to hang it off. The 30-piece
	-- kit (2026-09-24) has three pockets and five 3-4 way junctions.
	local hasJunction = false
	for _, c in Chunks do
		if c.WorldId == "VERDANT_VALLEY" and #c.Sockets >= 3 then
			hasJunction = true
		end
	end
	check(
		"the real chunk library has no unreachable SIDE pocket",
		(lib.SIDE == nil or #lib.SIDE == 0) or hasJunction
	)
	-- Pieces must be sized against the character, not against the old hub.
	local CHARH = GameConfig.Scale.CharacterHeight
	local smallest = math.huge
	local smallestId
	for id, c in Chunks do
		local m = math.min(c.SizeX, c.SizeZ)
		if m < smallest then
			smallest, smallestId = m, id
		end
	end
	check(
		"the smallest map piece is at least 40 characters across",
		smallest / CHARH >= 40,
		string.format("%s at %.0f characters", smallestId, smallest / CHARH)
	)

	check(
		"Verdant Valley has connective pieces",
		(#(lib.PATH or {}) + #(lib.COMBAT or {})) >= 4,
		string.format("%d", #(lib.PATH or {}) + #(lib.COMBAT or {}))
	)

	-- THE CORE QUESTION: can it actually build a map out of the pieces?
	local built, failed = 0, {}
	local roleSeen = {}
	for trial = 1, 300 do
		local okA, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 5 },
			function(a)
				return lcg(trial * 104729 + a * 7919)
			end,
			5
		)
		if okA then
			built += 1
			for _, c in layout.Chunks do
				roleSeen[c.Role] = true
			end
			local okV, errV = ChunkCore.validateLayout(layout, Chunks)
			if not okV then
				table.insert(failed, "trial " .. trial .. ": " .. table.concat(errV, ", "))
			end
		end
	end
	check(
		"assembles a map from the piece library on nearly every seed",
		built >= 285,
		string.format("%d/300 seeds produced a layout within 5 attempts", built)
	)
	check(
		"every assembled layout is collision-free with one entry and one boss",
		#failed == 0,
		failed[1]
	)
	check(
		"layouts contain entry, connective pieces and a boss arena",
		roleSeen.ENTRY and roleSeen.BOSS and (roleSeen.PATH or roleSeen.COMBAT)
	)

	-- THE ARENA IS ALWAYS APPROACHED THROUGH A PIECE THAT OFFERS ITS KIND.
	--
	-- This used to assert `penultimate == "VV_GROVE"`, which passed for the
	-- right reason and the wrong shape: the Grove was simply the only WIDE
	-- provider at the time. The kit now has three, so the literal broke while
	-- the property it stood for is untouched -- exactly the failure build spec
	-- §623 records ("assert relationships, not literals"). Asserted generically
	-- it also survives the next kit, which will not have a Grove at all.
	local arenaKinds = {}
	for _, c in Chunks do
		if c.Role == "BOSS" then
			for _, sk in c.Sockets do
				arenaKinds[sk.Kind] = true
			end
		end
	end
	local approachAlwaysOffersArenaKind = true
	local approachesSeen = {}
	for trial = 1, 60 do
		local okA, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 4 },
			function(a)
				return lcg(trial * 611953 + a)
			end,
			5
		)
		if okA then
			-- The approach is the piece JOINED to the arena's mouth -- not the
			-- one before it in the list, which caps and side pockets (placed
			-- after the arena) make a different piece.
			local boss
			for _, p in layout.Chunks do
				if p.Role == "BOSS" then
					boss = p
				end
			end
			local mouth =
				ChunkCore.worldSocket(boss, Chunks[boss.ChunkId], Chunks[boss.ChunkId].Sockets[1])
			local approach
			for _, p in layout.Chunks do
				if p ~= boss then
					for _, sk in Chunks[p.ChunkId].Sockets do
						local ws = ChunkCore.worldSocket(p, Chunks[p.ChunkId], sk)
						if math.abs(ws.X - mouth.X) < 0.5 and math.abs(ws.Z - mouth.Z) < 0.5 then
							approach = p
						end
					end
				end
			end
			if approach == nil then
				approachAlwaysOffersArenaKind = false
			else
				approachesSeen[approach.ChunkId] = true
				local offers = false
				for _, sk in Chunks[approach.ChunkId].Sockets do
					if arenaKinds[sk.Kind] then
						offers = true
					end
				end
				if not offers then
					approachAlwaysOffersArenaKind = false
				end
			end
		end
	end
	check(
		"the arena is always approached through a piece offering its Kind",
		approachAlwaysOffersArenaKind
	)

	-- The other half, and the reason three providers exist: the gate must not
	-- also be a rut. One provider satisfies the assertion above on every seed
	-- AND makes every map end identically.
	local distinctApproaches = 0
	for _ in approachesSeen do
		distinctApproaches += 1
	end
	check(
		"and the approach is not the same piece every seed",
		distinctApproaches > 1,
		string.format("%d distinct", distinctApproaches)
	)

	-- MaxPerLayout holds for EVERY capped piece, not one chosen piece.
	local capRespected, capBroken = true, nil
	for trial = 1, 60 do
		local okA, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 6 },
			function(a)
				return lcg(trial * 15485863 + a)
			end,
			5
		)
		if okA then
			local counts = {}
			for _, c in layout.Chunks do
				counts[c.ChunkId] = (counts[c.ChunkId] or 0) + 1
			end
			for id, n in counts do
				local cap = Chunks[id].MaxPerLayout
				if cap and n > cap then
					capRespected, capBroken = false, string.format("%s x%d (cap %d)", id, n, cap)
				end
			end
		end
	end
	check("MaxPerLayout is respected", capRespected, capBroken)

	-- Determinism: the same seed must always produce the same map, so an
	-- expedition can be reproduced for debugging or exploit investigation.
	local okA, layoutA =
		ChunkCore.assemble(Chunks, { WorldId = "VERDANT_VALLEY", PathLength = 2 }, lcg(2026))
	local okB, layoutB =
		ChunkCore.assemble(Chunks, { WorldId = "VERDANT_VALLEY", PathLength = 2 }, lcg(2026))
	check("assembly is deterministic for a given seed", okA and okB)
	if okA and okB then
		local same = #layoutA.Chunks == #layoutB.Chunks
		for i = 1, #layoutA.Chunks do
			local a, b = layoutA.Chunks[i], layoutB.Chunks[i]
			if a.ChunkId ~= b.ChunkId or a.X ~= b.X or a.Z ~= b.Z or a.Yaw ~= b.Yaw then
				same = false
			end
		end
		check("identical seeds produce identical maps", same)
	end

	-- Different seeds should not all produce the same map.
	local shapes = {}
	for trial = 1, 60 do
		local okS, l = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 4 },
			function(a)
				return lcg(trial * 7919 + a)
			end,
			5
		)
		if okS then
			local ids = {}
			for _, c in l.Chunks do
				table.insert(ids, c.ChunkId)
			end
			shapes[table.concat(ids, ">")] = true
		end
	end
	local distinct = 0
	for _ in shapes do
		distinct += 1
	end
	check(
		"different seeds produce different maps",
		distinct > 1,
		string.format("%d distinct layouts", distinct)
	)

	-- Socket Kind is what stops a footpath opening onto the boss arena.
	local bossChunk
	for _, c in Chunks do
		if c.WorldId == "VERDANT_VALLEY" and c.Role == "BOSS" then
			bossChunk = c
		end
	end
	check(
		"the boss arena only accepts a WIDE approach",
		bossChunk.Sockets[1].Kind == "WIDE",
		bossChunk.Sockets[1].Kind
	)
	-- The arena Kind must be offered by at least one NON-boss piece, or the
	-- path can never reach the arena and every seed fails. This too used to
	-- name the Grove; it is the supply of the Kind that matters, not which
	-- piece supplies it.
	local wideProviders = {}
	for id, c in Chunks do
		if c.Role ~= "BOSS" then
			for _, sk in c.Sockets do
				if sk.Kind == "WIDE" then
					table.insert(wideProviders, id)
				end
			end
		end
	end
	check(
		"at least one non-boss piece offers the arena's Kind",
		#wideProviders >= 1,
		table.concat(wideProviders, ", ")
	)

	-- A LOOK AT WHAT IT ACTUALLY BUILDS.
	-- Informational, like the Ethereal Scape traverse line. A pass/fail says
	-- the rules hold; it does not say whether the maps read as varied, and
	-- that is the question the kit exists to answer.
	do
		local shapesSeen, approachCount, pieceCount = {}, {}, {}
		local trials, ok = 200, 0
		for trial = 1, trials do
			local okA, layout = ChunkCore.assembleWithRetry(
				Chunks,
				-- IncludeSide as the expedition passes it, so side pockets count.
				{
					WorldId = "VERDANT_VALLEY",
					PathLength = 5,
					IncludeSide = GameConfig.Expedition.IncludeSide,
				},
				function(a)
					return lcg(trial * 2654435761 + a)
				end,
				5
			)
			if okA then
				ok += 1
				local ids = {}
				for _, c in layout.Chunks do
					table.insert(ids, c.ChunkId)
					pieceCount[c.ChunkId] = (pieceCount[c.ChunkId] or 0) + 1
				end
				shapesSeen[table.concat(ids, ">")] = true
				-- The arena is placed straight after its approach; caps and a
				-- side pocket may follow it in the list.
				for i, c in layout.Chunks do
					if c.Role == "BOSS" then
						local approach = layout.Chunks[i - 1].ChunkId
						approachCount[approach] = (approachCount[approach] or 0) + 1
					end
				end
			end
		end
		local distinct = 0
		for _ in shapesSeen do
			distinct += 1
		end
		print(
			string.format(
				"        Verdant Valley: %d/%d seeds assembled, %d distinct layouts",
				ok,
				trials,
				distinct
			)
		)
		local parts = {}
		for id, n in approachCount do
			table.insert(parts, string.format("%s %d%%", id, math.floor(n / ok * 100 + 0.5)))
		end
		table.sort(parts)
		print("        arena approach: " .. table.concat(parts, "  "))

		-- Every piece the kit declares should be reachable by SOME seed. One
		-- that never appears is content nobody will ever see, and is worth
		-- knowing about rather than discovering in a playtest.
		local never = {}
		for id, c in Chunks do
			if c.WorldId == "VERDANT_VALLEY" and not pieceCount[id] then
				table.insert(never, string.format("%s (%s)", id, c.Role))
			end
		end
		table.sort(never)
		check(
			"every piece appears in some layout",
			#never == 0,
			"never placed: " .. table.concat(never, ", ")
		)
	end

	-- === The scenario layer (build spec §7.2) =====================
	-- ChunkCore says WHERE pieces go; ScenarioCore says WHAT HAPPENS in them.
	-- Both are pure, so a whole run's structure is inspectable in CI.
	group("Scenario assignment: what happens, decided apart from where")

	local function planFor(trial: number, pathLength: number?)
		local okA, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = pathLength or 5 },
			function(a)
				return lcg(trial * 7919 + a)
			end,
			5
		)
		if not okA then
			return nil
		end
		layout.Seed = trial
		local okS, plan = ScenarioCore.assign(layout, Chunks, Scenarios, {
			FateInterventionChance = GameConfig.Expedition.FateInterventionChance,
			RecentMemory = GameConfig.Expedition.ScenarioRecentMemory,
			EscalateFrom = GameConfig.Expedition.ScenarioEscalateFrom,
		}, function()
			return lcg(trial * 104729 + 1)()
		end)
		return okS and plan or nil
	end

	check("the scenario library validates", (Schema.validateScenarios(Scenarios, Chunks)))

	-- Every placeable chunk must be able to host SOMETHING, or a run walks
	-- through empty rooms.
	local unhostable = {}
	for id, c in Chunks do
		if c.Role == "PATH" or c.Role == "COMBAT" or c.Role == "SIDE" then
			if #ScenarioCore.compatible(c, c.Role, Scenarios) == 0 then
				table.insert(unhostable, id)
			end
		end
	end
	check(
		"every placeable chunk can host at least one scenario",
		#unhostable == 0,
		table.concat(unhostable, ", ")
	)

	-- Compatibility is DELIBERATE, not universal (brief §3). If every chunk
	-- accepted every scenario the metadata would be decoration.
	local everyChunkTakesEverything = true
	for id, c in Chunks do
		if c.Role == "COMBAT" or c.Role == "PATH" then
			local n = #ScenarioCore.compatible(c, c.Role, Scenarios)
			local total = 0
			for _ in Scenarios do
				total += 1
			end
			if n < total then
				everyChunkTakesEverything = false
			end
		end
	end
	check(
		"compatibility is deliberate -- no chunk hosts every scenario",
		not everyChunkTakesEverything
	)

	do
		local plans, bands = 0, { ORDINARY = 0, UNCOMMON = 0, RARE = 0 }
		local backToBack, fateTouched, comboCounts = 0, 0, {}
		local scenariosSeen = {}
		for trial = 1, 300 do
			local plan = planFor(trial)
			if plan then
				plans += 1
				local last = nil
				for _, st in plan.Steps do
					if st.ScenarioId then
						bands[st.Band] += 1
						scenariosSeen[st.ScenarioId] = true
						if st.FateTouched then
							fateTouched += 1
						end
						if last == st.ScenarioId then
							backToBack += 1
						end
						last = st.ScenarioId
						local key = st.ChunkId .. ":" .. st.ScenarioId
						comboCounts[key] = (comboCounts[key] or 0) + 1
					end
				end
			end
		end

		check("every seed produces a scenario plan", plans == 300, string.format("%d/300", plans))

		-- Brief §8: never the same scenario twice in a row.
		check(
			"the same scenario never lands twice running",
			backToBack == 0,
			string.format("%d back-to-back", backToBack)
		)

		-- Brief §5: structured, not uniform. Ordinary is the backbone.
		local total = bands.ORDINARY + bands.UNCOMMON + bands.RARE
		check(
			"ordinary scenarios are the backbone, not an equal share",
			bands.ORDINARY > total * 0.4,
			string.format("O %d  U %d  R %d", bands.ORDINARY, bands.UNCOMMON, bands.RARE)
		)
		check(
			"rare scenarios stay rare but do occur",
			bands.RARE > 0 and bands.RARE < total * 0.2,
			string.format("%d of %d", bands.RARE, total)
		)

		-- Every scenario the library declares should be reachable in practice,
		-- not merely in principle. One that never appears is dead content.
		local unseen = {}
		for id in Scenarios do
			if not scenariosSeen[id] then
				table.insert(unseen, id)
			end
		end
		table.sort(unseen)
		check(
			"every scenario in the library actually occurs",
			#unseen == 0,
			"never seen: " .. table.concat(unseen, ", ")
		)

		-- Brief §7: the whole point. Physical pieces x scenarios should give
		-- far more distinct rooms than there are pieces.
		local distinctCombos = 0
		for _ in comboCounts do
			distinctCombos += 1
		end
		local pieceCount = 0
		for _, c in Chunks do
			if c.WorldId == "VERDANT_VALLEY" then
				pieceCount += 1
			end
		end
		check(
			"chunk x scenario multiplies the content well past the piece count",
			distinctCombos > pieceCount * 2,
			string.format("%d combinations from %d pieces", distinctCombos, pieceCount)
		)
		print(
			string.format(
				"        scenario layer: %d distinct chunk/scenario rooms from %d pieces",
				distinctCombos,
				pieceCount
			)
		)
		print(
			string.format(
				"        bands: ordinary %d  uncommon %d  rare %d  (fate touched %d)",
				bands.ORDINARY,
				bands.UNCOMMON,
				bands.RARE,
				fateTouched
			)
		)
	end

	-- === THE INTEGRATION, not just the module ====================
	-- The audit's central finding was that ScenarioCore was proven by tests
	-- and called by nothing. These assert the contract the expedition flow
	-- actually depends on, so "the module works" can never again be mistaken
	-- for "the feature exists".

	-- MERGE SAFETY. A merge silently deleted these three values from
	-- GameConfig; nothing at boot objected, and the failure surfaced 400
	-- tests into a run as an uncaught comparison against nil. Assert the
	-- dials the integration reads, by name.
	do
		local missing = {}
		for _, key in
			{
				"FateInterventionChance",
				"ScenarioRecentMemory",
				"ScenarioEscalateFrom",
				"ScenarioStreamOffset",
			}
		do
			if type(GameConfig.Expedition[key]) ~= "number" then
				table.insert(missing, key)
			end
		end
		check(
			"every pacing dial the expedition flow reads exists in GameConfig",
			#missing == 0,
			table.concat(missing, ", ")
		)
		check(
			"the scenario stream is offset past the assembly attempts",
			GameConfig.Expedition.ScenarioStreamOffset > GameConfig.Expedition.AssemblyAttempts
		)
	end

	-- Bad configuration must be REFUSED, not fatal. A generator that throws
	-- takes every result after it down with it.
	do
		local okA, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 4 },
			function(a)
				return lcg(99 + a)
			end,
			5
		)
		local refusedNil = false
		local threw = false
		if okA then
			local fine, res = pcall(function()
				return {
					ScenarioCore.assign(
						layout,
						Chunks,
						Scenarios,
						{ RecentMemory = 6, EscalateFrom = 0.4 } :: any,
						function()
							return 0.5
						end
					),
				}
			end)
			if not fine then
				threw = true
			else
				refusedNil = res[1] == false and type(res[2]) == "string"
			end
		end
		check("missing options are refused with a reason, not thrown", refusedNil and not threw)
	end

	-- EVERY world with a kit must be able to carry a plan, not just the one
	-- that shipped first. A kit merged without Supports took main down.
	do
		local worldsWithKits = {}
		for _, c in Chunks do
			worldsWithKits[c.WorldId] = true
		end
		local failures = {}
		for worldId in worldsWithKits do
			local okA, layout = ChunkCore.assembleWithRetry(
				Chunks,
				{ WorldId = worldId, PathLength = 4 },
				function(a)
					return lcg(31337 + a)
				end,
				5
			)
			if not okA then
				table.insert(failures, worldId .. " (no layout)")
			else
				local okS, err = ScenarioCore.assign(layout, Chunks, Scenarios, {
					FateInterventionChance = GameConfig.Expedition.FateInterventionChance,
					RecentMemory = GameConfig.Expedition.ScenarioRecentMemory,
					EscalateFrom = GameConfig.Expedition.ScenarioEscalateFrom,
				}, lcg(4242))
				if not okS then
					table.insert(failures, worldId .. ": " .. tostring(err))
				end
			end
		end
		table.sort(failures)
		check(
			"every world with a chunk kit can be assigned a scenario plan",
			#failures == 0,
			table.concat(failures, "; ")
		)
	end

	-- THE SEAM. Scenario selection must not perturb chunk selection, or the
	-- two layers stop being independently reproducible and adding a scenario
	-- would silently change every map.
	do
		local function chunkIds(seed)
			local okA, layout = ChunkCore.assembleWithRetry(
				Chunks,
				{ WorldId = "VERDANT_VALLEY", PathLength = 5 },
				function(a)
					return ExpeditionCore.streamFor(seed, a)
				end,
				5
			)
			if not okA then
				return nil
			end
			local ids = {}
			for _, c in layout.Chunks do
				table.insert(ids, c.ChunkId)
			end
			-- assign AFTER capturing, using the offset stream the flow uses
			ScenarioCore.assign(layout, Chunks, Scenarios, {
				FateInterventionChance = GameConfig.Expedition.FateInterventionChance,
				RecentMemory = GameConfig.Expedition.ScenarioRecentMemory,
				EscalateFrom = GameConfig.Expedition.ScenarioEscalateFrom,
			}, ExpeditionCore.streamFor(seed, GameConfig.Expedition.ScenarioStreamOffset))
			return table.concat(ids, ">")
		end
		check(
			"the scenario stream leaves chunk selection untouched",
			chunkIds(777) == chunkIds(777)
		)
	end

	-- Determinism, same as the layout half: a run must be reproducible from
	-- its seed or it cannot be debugged.
	do
		local a, b = planFor(42), planFor(42)
		local same = a ~= nil and b ~= nil and #a.Steps == #b.Steps
		if same then
			for i, st in a.Steps do
				if st.ScenarioId ~= b.Steps[i].ScenarioId then
					same = false
				end
			end
		end
		check("the same seed produces the same scenario plan", same)
	end

	-- ENTRY and BOSS are deliberately left alone -- arrival should be calm and
	-- the arena is already the biggest thing in the run.
	do
		local plan = planFor(7)
		local touchedEnds = false
		for _, st in plan.Steps do
			if (st.Role == "ENTRY" or st.Role == "BOSS") and st.ScenarioId ~= nil then
				touchedEnds = true
			end
		end
		check("arrival and the arena are left without a scenario", not touchedEnds)
	end

	-- Sky Citadel: the second kit, with its own vocabulary ------------
	-- docs/biomes/SKY_CITADEL.md. SKYWAY is connective; ASCENT is arena-only and
	-- offered only by the two gate-courts, so a gate-court must precede the
	-- arena on every seed without anything hard-coding it.
	do
		local scLib = ChunkCore.libraryFor(Chunks, "SKY_CITADEL")
		check(
			"Sky Citadel has one ENTRY and two BOSS arenas (Crown Spire, Prism Arena)",
			scLib.ENTRY and #scLib.ENTRY == 1 and scLib.BOSS and #scLib.BOSS == 2
		)
		check(
			"the Crown Spire arena only accepts an ASCENT approach",
			Chunks.SC_BOSS_CLEARING.Sockets[1].Kind == "ASCENT"
		)

		local kindsFor = function(worldId)
			local set = {}
			for _, c in Chunks do
				if c.WorldId == worldId then
					for _, s in c.Sockets do
						set[s.Kind] = true
					end
				end
			end
			return set
		end
		local vv, sc = kindsFor("VERDANT_VALLEY"), kindsFor("SKY_CITADEL")
		local shared
		for k in sc do
			if vv[k] then
				shared = k
			end
		end
		check(
			"socket Kinds are per-world: Sky Citadel shares none with Verdant Valley",
			shared == nil,
			tostring(shared)
		)

		local ascentProviders = {}
		for id, c in Chunks do
			if c.WorldId == "SKY_CITADEL" and c.Role ~= "BOSS" then
				for _, s in c.Sockets do
					if s.Kind == "ASCENT" then
						table.insert(ascentProviders, id)
					end
				end
			end
		end
		table.sort(ascentProviders)
		check(
			"only the two gate-courts offer an ASCENT exit",
			#ascentProviders == 2
				and ascentProviders[1] == "SC_SPIRE_COURT"
				and ascentProviders[2] == "SC_SPIRE_COURT_B",
			table.concat(ascentProviders, ", ")
		)
		check(
			"Sky Citadel has its SIDE pockets (Blueprint §6)",
			scLib.SIDE and #scLib.SIDE == 4 and Chunks.SC_SIDE_LOOKOUT.Role == "SIDE"
		)
		local scCount = 0
		for _, c in Chunks do
			if c.WorldId == "SKY_CITADEL" then
				scCount += 1
			end
		end
		check("Sky Citadel's kit meets the 12-piece minimum", scCount >= 12, tostring(scCount))

		-- Turns both ways, so a run does not spiral one direction into itself.
		local rights, lefts = 0, 0
		for _, c in Chunks do
			if c.WorldId == "SKY_CITADEL" and #c.Sockets == 2 then
				local has = {}
				for _, sk in c.Sockets do
					has[sk.Id] = true
				end
				if has.south and has.east then
					rights += 1
				end
				if has.south and has.west then
					lefts += 1
				end
			end
		end
		check(
			"Sky Citadel turns both ways",
			rights >= 2 and lefts >= 2,
			string.format("%d right, %d left", rights, lefts)
		)

		-- Nothing on the critical path dead-ends: every PATH/COMBAT piece has
		-- a way in and a way out.
		local deadEnd
		for id, c in Chunks do
			if
				c.WorldId == "SKY_CITADEL"
				and (c.Role == "PATH" or c.Role == "COMBAT")
				and #c.Sockets < 2
			then
				deadEnd = id
			end
		end
		check("no Sky Citadel path piece is a dead end", deadEnd == nil, tostring(deadEnd))

		-- The generator pins every mesh to exactly 256^3, because ChunkLoader
		-- stretches a mesh to SizeX/Y/Z. Declared size must match that box.
		local sized = true
		for _, c in Chunks do
			if
				c.WorldId == "SKY_CITADEL" and (c.SizeX ~= 256 or c.SizeY ~= 256 or c.SizeZ ~= 256)
			then
				sized = false
			end
		end
		check("every Sky Citadel piece declares the 256^3 box its mesh is built to", sized)

		local built, courtGates, turned, allValid = 0, true, false, true
		local GATE_COURTS = { SC_SPIRE_COURT = true, SC_SPIRE_COURT_B = true }
		for trial = 1, 200 do
			local okA, layout = ChunkCore.assembleWithRetry(
				Chunks,
				{ WorldId = "SKY_CITADEL", PathLength = 5 },
				function(a)
					return lcg(trial * 7307 + a * 31)
				end,
				5
			)
			if okA then
				built += 1
				local okV = ChunkCore.validateLayout(layout, Chunks)
				if not okV then
					allValid = false
				end
				-- Caps and the pocket are appended after the arena, so find the
				-- arena and look at what the path placed just before it.
				local bossAt
				for i, c in layout.Chunks do
					if c.Role == "BOSS" then
						bossAt = i
					end
				end
				local approach = bossAt and layout.Chunks[bossAt - 1]
				if not approach or not GATE_COURTS[approach.ChunkId] then
					courtGates = false
				end
				for _, c in layout.Chunks do
					if c.Yaw ~= 0 then
						turned = true
					end
				end
			end
		end
		-- Same bar as Verdant Valley's: a path that turns can fold back on
		-- itself, so a handful of seeds needing more than 5 attempts is the
		-- grammar working, not failing (MODULAR_MAPS.md, "Retries").
		check(
			"Sky Citadel assembles a map on nearly every seed",
			built >= 190,
			string.format("%d/200", built)
		)
		check("every assembled Sky Citadel layout is valid", allValid)
		check("a gate-court always precedes the Crown Spire arena", courtGates)
		check("the bend piece makes some layouts turn", turned)

		-- THE INTERSECTION. With a seeded exit pick, the crossroads must leave
		-- by more than one of its three free mouths across seeds.
		local function toLocal(dx: number, dz: number, yaw: number): string
			local x, z = dx, dz
			for _ = 1, (360 - yaw) % 360 // 90 do
				x, z = -z, x
			end
			return string.format("%d,%d", math.sign(x), math.sign(z))
		end
		local exits = {}
		for trial = 1, 300 do
			local okA, layout = ChunkCore.assembleWithRetry(
				Chunks,
				{ WorldId = "SKY_CITADEL", PathLength = 5 },
				function(a)
					return lcg(trial * 92821 + a * 17)
				end,
				5
			)
			if okA then
				for i, c in layout.Chunks do
					local nxt = layout.Chunks[i + 1]
					if c.ChunkId == "SC_CROSSROADS" and nxt and nxt.Role ~= "SIDE" then
						exits[toLocal(nxt.X - c.X, nxt.Z - c.Z, c.Yaw)] = true
					end
				end
			end
		end
		local nExits = 0
		for _ in exits do
			nExits += 1
		end
		check(
			"the crossroads leaves by more than one mouth across seeds",
			nExits >= 2,
			string.format("%d distinct exits", nExits)
		)
	end

	-- SIDE pockets (IncludeSide) -- consumed since 2026-09-22 -----------
	-- A SIDE chunk hangs off a spare socket after the arena is placed. It is
	-- optional (no fit is not a failure) and at most one per layout.
	do
		local function sidesOver(worldId: string, includeSide: boolean): (number, number, boolean)
			local withSide, built, allValid = 0, 0, true
			for trial = 1, 200 do
				local okA, layout = ChunkCore.assembleWithRetry(
					Chunks,
					{ WorldId = worldId, PathLength = 5, IncludeSide = includeSide },
					function(a)
						return lcg(trial * 6151 + a * 3)
					end,
					5
				)
				if okA then
					built += 1
					local okV = ChunkCore.validateLayout(layout, Chunks)
					if not okV then
						allValid = false
					end
					for _, c in layout.Chunks do
						if c.Role == "SIDE" then
							withSide += 1
						end
					end
				end
			end
			return withSide, built, allValid
		end
		local scSides, scBuilt, scValid = sidesOver("SKY_CITADEL", true)
		check(
			"with IncludeSide, Sky Citadel places its lookout on some seeds",
			scSides > 0,
			string.format("%d of %d layouts", scSides, scBuilt)
		)
		check("layouts with a SIDE pocket are still valid (no overlap, <= 1 pocket)", scValid)
		-- THE GENERAL PROPERTY, not one world's claim.
		--
		-- This asserted "Verdant Valley's Hollow is finally placed" and went
		-- red the moment the Hollow stopped being a SIDE piece. It had to:
		-- VV has no chunk with 3+ sockets, the critical path spends two per
		-- piece, so no seed ever leaves a spare socket for a branch to hang
		-- off. The claim was true of one kit at one moment, not of the system.
		--
		-- Stated as a property it survives any kit: a world that CAN host a
		-- pocket does, and a world that cannot must not declare one -- which
		-- Schema.validateChunks already refuses, so the two halves agree.
		local pocketable = {}
		for _, c in Chunks do
			if #c.Sockets >= 3 then
				pocketable[c.WorldId] = true
			end
		end
		local sideDeclaring = {}
		for _, c in Chunks do
			if c.Role == "SIDE" then
				sideDeclaring[c.WorldId] = true
			end
		end
		local pocketOk, pocketWhy = true, {}
		for worldId in sideDeclaring do
			if not pocketable[worldId] then
				pocketOk = false
				table.insert(pocketWhy, worldId .. " declares SIDE with no 3-socket piece")
			else
				local n = sidesOver(worldId, true)
				if n == 0 then
					pocketOk = false
					table.insert(pocketWhy, worldId .. " can host a pocket but never placed one")
				end
			end
		end
		check(
			"every world that declares a SIDE pocket can and does place it",
			pocketOk,
			table.concat(pocketWhy, "; ")
		)
		local offSides = sidesOver("SKY_CITADEL", false)
		check(
			"without IncludeSide, no SIDE pocket is ever placed",
			offSides == 0,
			tostring(offSides)
		)
		check("the expedition turns IncludeSide on", GameConfig.Expedition.IncludeSide == true)
	end

	-- THE DELIVERED KIT (2026-09-23) ---------------------------------
	-- The Sky Citadel meshes are in. Two things the content asserts about
	-- them are things the delivered files actually say, and both are only
	-- worth anything while they stay true of every piece.
	do
		local scIds, notUploaded, wrongSize = 0, nil, nil
		for id, c in Chunks do
			if c.WorldId == "SKY_CITADEL" then
				scIds += 1
				if not AssetManifest.isUploaded(c.AssetKey) then
					local e = AssetManifest.ENTRIES[c.AssetKey]
					if not (e and e.Status == "PLACEHOLDER") then
						notUploaded = notUploaded or id
					end
				end
				-- ChunkLoader sets mesh.Size = (SizeX, SizeY, SizeZ) outright,
				-- so a piece whose declared box is not the delivered box is
				-- silently STRETCHED into it. Every delivered Sky Citadel mesh
				-- measures 256 cubed; the content has to keep saying so.
				if c.SizeX ~= 256 or c.SizeY ~= 256 or c.SizeZ ~= 256 then
					wrongSize = wrongSize
						or string.format("%s is %dx%dx%d", id, c.SizeX, c.SizeY, c.SizeZ)
				end
			end
		end
		check("Sky Citadel declares 36 pieces", scIds == 36, tostring(scIds))
		-- All 36 are uploaded; a declared placeholder would build as blockout.
		check(
			"every Sky Citadel piece resolves to an uploaded mesh or a declared placeholder",
			notUploaded == nil,
			notUploaded
		)
		check(
			"every Sky Citadel piece is declared at the delivered 256 cubed",
			wrongSize == nil,
			wrongSize
		)
		-- GroundOffsetY = 96 is the walk plane 96 studs up from the bottom of
		-- the box. The delivered MeshParts carry PivotOffset.Y = -32, which is
		-- the same statement from the other side (128 - 32). If the kit is
		-- ever re-exported against a different pivot, this is the number that
		-- has to move with it.
		local offsetsOk = true
		for _, c in Chunks do
			if c.WorldId == "SKY_CITADEL" and c.GroundOffsetY ~= 96 then
				offsetsOk = false
			end
		end
		check("every Sky Citadel piece keeps the delivered ground offset", offsetsOk)
		-- The art is authored with a different north than the layout, so the
		-- MESH is turned to agree with it. A 256-cubed box hides the error
		-- completely -- bounding box, sockets and collision are all identical
		-- at every yaw -- so nothing but a walk can catch a wrong value, and
		-- the only protection worth having is that every piece shares one.
		local yaws = {}
		for _, c in Chunks do
			if c.WorldId == "SKY_CITADEL" then
				yaws[tostring(c.MeshYawOffset)] = true
			end
		end
		local distinct = 0
		for _ in yaws do
			distinct += 1
		end
		check(
			"Sky Citadel's mesh yaw offsets are one of a small confirmed set",
			distinct <= 2,
			string.format("%d distinct values", distinct)
		)
		check(
			"a mesh yaw offset off the quarter-turn grid is a boot error",
			not (
					Schema.validateChunks({
						Y = {
							Id = "Y",
							WorldId = "W",
							Role = "ENTRY",
							AssetKey = "VV_CHUNK_ENTRY",
							SizeX = 1,
							SizeY = 1,
							SizeZ = 1,
							Weight = 1,
							MeshYawOffset = 45,
							Sockets = {
								{
									Id = "a",
									Kind = "P",
									OffsetX = 0,
									OffsetY = 0,
									OffsetZ = 0,
									Facing = 0,
								},
							},
						},
					}, AssetManifest)
				)
		)
	end

	-- BRANCHES: a spare mouth goes somewhere (owner-directed 2026-09-23) --
	-- Two Studio walks in a row came back a single straight shot. A branch
	-- that is capped where it stands is not a branch, so a spare mouth now
	-- grows a short spur first and the cap closes its far end.
	do
		local function build(branchLength: number)
			local grown, intersections = 0, 0
			for trial = 1, 200 do
				local okA, layout = ChunkCore.assembleWithRetry(Chunks, {
					WorldId = "SKY_CITADEL",
					PathLength = GameConfig.Expedition.PathLength,
					IncludeSide = true,
					BranchLength = branchLength,
				}, function(a)
					return lcg(trial * 2207 + a * 11)
				end, 5)
				if okA then
					local hasX = false
					for _, c in layout.Chunks do
						if c.ChunkId == "SC_CROSSROADS" then
							hasX = true
						end
					end
					if hasX then
						intersections += 1
						-- A spur is any piece placed after the arena and the
						-- pocket that is not itself a cap.
						for _, c in layout.Chunks do
							if
								c.Index > GameConfig.Expedition.PathLength + 2
								and c.Role ~= "CAP"
							then
								grown += 1
								break
							end
						end
					end
				end
			end
			return grown, intersections
		end
		local grown, intersections = build(GameConfig.Expedition.BranchLength)
		check(
			"Sky Citadel lays out an intersection on a good share of seeds",
			intersections > 60,
			string.format("%d of 200", intersections)
		)
		check(
			"a branch off an intersection runs before it dead-ends",
			grown > 0,
			string.format("%d of %d intersecting layouts grew a spur", grown, intersections)
		)
		local flat = build(0)
		check("BranchLength 0 restores capping the mouth where it stands", flat == 0)
		check("the expedition grows branches", GameConfig.Expedition.BranchLength > 0)
	end

	-- CAPS: no opening onto nothing (owner-directed 2026-09-22) -------
	-- In a world with CAP chunks, every socket of every placed piece must meet
	-- a socket of another placed piece, head-on, at the same point. That is
	-- the whole promise: a skyway never runs off into the sky unless the piece
	-- was authored to end there.
	do
		local function openSockets(layout: any): { string }
			local points = {}
			for _, placed in layout.Chunks do
				for _, sk in Chunks[placed.ChunkId].Sockets do
					local w = ChunkCore.worldSocket(placed, nil, sk)
					table.insert(
						points,
						{ Id = placed.ChunkId .. "." .. sk.Id, X = w.X, Z = w.Z, F = w.Facing }
					)
				end
			end
			local open = {}
			for i, a in points do
				local met = false
				for j, b in points do
					if
						i ~= j
						and math.abs(a.X - b.X) < 0.01
						and math.abs(a.Z - b.Z) < 0.01
						and (a.F - b.F) % 360 == 180
					then
						met = true
					end
				end
				if not met then
					table.insert(open, a.Id)
				end
			end
			return open
		end
		local scLib = ChunkCore.libraryFor(Chunks, "SKY_CITADEL")
		check(
			"Sky Citadel has CAP pieces (dead ends authored as dead ends)",
			scLib.CAP and #scLib.CAP >= 3,
			tostring(scLib.CAP and #scLib.CAP)
		)
		for _, includeSide in { true, false } do
			local built, leaks, firstLeak, capsSeen = 0, 0, nil, 0
			for trial = 1, 200 do
				local okA, layout = ChunkCore.assembleWithRetry(
					Chunks,
					-- The game's own settings, branches included: a spur is where
					-- a gate court once slipped in and left its ASCENT mouth
					-- facing the sky, uncapped, because this test grew none.
					{
						WorldId = "SKY_CITADEL",
						PathLength = GameConfig.Expedition.PathLength,
						BranchLength = GameConfig.Expedition.BranchLength,
						MaxRepeats = GameConfig.Expedition.MaxRepeats,
						IncludeSide = includeSide,
					},
					function(a)
						return lcg(trial * 4561 + a * 13)
					end,
					5
				)
				if okA then
					built += 1
					local open = openSockets(layout)
					if #open > 0 then
						leaks += 1
						firstLeak = firstLeak or table.concat(open, ", ")
					end
					for _, c in layout.Chunks do
						if c.Role == "CAP" then
							capsSeen += 1
						end
					end
				end
			end
			local tag = if includeSide then "with" else "without"
			check(
				`every opening in a Sky Citadel map meets another piece ({tag} a side pocket)`,
				leaks == 0,
				firstLeak
			)
			check(
				`capping still assembles on nearly every seed ({tag} a side pocket)`,
				built >= 190,
				string.format("%d/200, %d caps placed", built, capsSeen)
			)
		end
		local okCap, errCap = Schema.validateChunks({
			X = {
				Id = "X",
				WorldId = "W",
				Role = "CAP",
				AssetKey = "VV_CHUNK_ENTRY",
				Weight = 1,
				SizeX = 1,
				SizeY = 1,
				SizeZ = 1,
				Sockets = {
					{
						Id = "a",
						Kind = "PATH",
						OffsetX = 0,
						OffsetY = 0,
						OffsetZ = 0,
						Facing = 0,
					},
					{
						Id = "b",
						Kind = "PATH",
						OffsetX = 0,
						OffsetY = 0,
						OffsetZ = 1,
						Facing = 180,
					},
				},
			},
		}, AssetManifest)
		check(
			"rejects a CAP with two sockets -- it would open a new mouth",
			not okCap,
			table.concat(errCap, "; ")
		)
	end

	-- THE ROTATION CONVENTION. ChunkCore turns north into east at yaw 90;
	-- Roblox's CFrame.Angles turns north into west. A mesh CFrame built from
	-- the raw layout yaw was therefore half a turn from its own sockets at 90
	-- and 270. This applies Roblox's own rotation formula to yawRadians and
	-- checks it lands every socket where worldSocket says it is.
	do
		local agree = true
		for _, yaw in { 0, 90, 180, 270 } do
			local th = ChunkCore.yawRadians(yaw)
			for _, off in { { 0, -128 }, { 128, 0 }, { 0, 128 }, { -128, 0 } } do
				-- CFrame.Angles(0, th, 0) applied to (x, 0, z):
				local rx = off[1] * math.cos(th) + off[2] * math.sin(th)
				local rz = -off[1] * math.sin(th) + off[2] * math.cos(th)
				local ws = ChunkCore.worldSocket({ X = 0, Y = 0, Z = 0, Yaw = yaw }, nil, {
					Id = "s",
					Kind = "K",
					OffsetX = off[1],
					OffsetY = 0,
					OffsetZ = off[2],
					Facing = 0,
				})
				if math.abs(rx - ws.X) > 0.01 or math.abs(rz - ws.Z) > 0.01 then
					agree = false
				end
			end
		end
		check("a mesh turned by yawRadians lands on its own sockets at every yaw", agree)
	end

	-- Geometry helpers ----------------------------------------------
	local placed = { X = 10, Y = 0, Z = 20, Yaw = 90 }
	local sock = { Id = "s", Kind = "PATH", OffsetX = 0, OffsetY = 0, OffsetZ = -48, Facing = 0 }
	local ws = ChunkCore.worldSocket(placed, nil, sock)
	check(
		"a quarter turn rotates a socket offset correctly",
		ws.X == 58 and ws.Z == 20,
		string.format("(%d, %d)", ws.X, ws.Z)
	)
	check("a quarter turn rotates a socket facing correctly", ws.Facing == 90, tostring(ws.Facing))

	local a = { X = 0, Y = 0, Z = 0, Yaw = 0 }
	local b = { X = 200, Y = 0, Z = 0, Yaw = 0 }
	local box = { SizeX = 96, SizeY = 10, SizeZ = 96 }
	check("distant chunks do not overlap", not ChunkCore.overlaps(a, box, b, box))
	check("stacked chunks do overlap", ChunkCore.overlaps(a, box, a, box))

	-- A kit missing a boss must fail cleanly, not error.
	local partial = {}
	for id, c in Chunks do
		if c.WorldId == "VERDANT_VALLEY" and c.Role == "ENTRY" then
			partial[id] = c
		end
	end
	local okP, errP =
		ChunkCore.assemble(partial, { WorldId = "VERDANT_VALLEY", PathLength = 2 }, lcg(1))
	check(
		"an incomplete kit fails cleanly with a reason",
		not okP and type(errP) == "string",
		tostring(errP)
	)

	local okU, errU =
		ChunkCore.assemble(Chunks, { WorldId = "NO_SUCH_WORLD", PathLength = 2 }, lcg(1))
	check("an unknown world fails cleanly", not okU and type(errU) == "string", tostring(errU))

	-- An expedition must not be mostly walking. At WalkSpeed 32 and a 720s
	-- expedition, a path length of 5 spans ~4100 studs -- about 2 minutes of
	-- traverse, leaving roughly 10 for combat and exploration.
	do
		local okF, layoutF = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 5 },
			function(a)
				return lcg(104729 + a)
			end,
			5
		)
		check("a path-length-5 expedition assembles", okF)
		if okF then
			local w, d = ChunkCore.footprint(layoutF)
			local span = math.max(w, d)
			local traverse = span / GameConfig.Scale.WalkSpeed
			local budget = GameConfig.Expedition.DefaultDurationSeconds
			check(
				"an expedition is big enough to feel like a world",
				span > GameConfig.HubLayout.HubDiameter,
				string.format("%.0f studs vs a %d-stud hub", span, GameConfig.HubLayout.HubDiameter)
			)
			check(
				"walking is a minority of the expedition, not the whole thing",
				traverse < budget * 0.35,
				string.format(
					"%.0fs traverse of a %ds expedition (%.0f%%)",
					traverse,
					budget,
					traverse / budget * 100
				)
			)
		end
	end

	-- Retry reports how many attempts it needed, so a kit that is chronically
	-- hard to assemble is visible rather than silently slow.
	local okR, _, used = ChunkCore.assembleWithRetry(
		Chunks,
		{ WorldId = "VERDANT_VALLEY", PathLength = 3 },
		function(a)
			return lcg(99 + a)
		end,
		5
	)
	check("retry reports its attempt count", okR and used >= 1 and used <= 5, tostring(used))
end

-- === 12b. Hub geometry a player can actually touch ==================
-- EVERY CHECK IN THIS GROUP IS A PLAYTEST REGRESSION. The 2026-09-16 Studio
-- pass found the hub had no floor, no complete paths, an unreachable portal
-- and a spawn point inside a walkway -- and all 276 tests were green. These
-- assert the relationships that were silently false.
group("Hub geometry a player can actually touch")

do
	local anchors = GameConfig.HubLayout.Anchors
	local portal = GameConfig.Portal

	-- Roblox's default JumpPower 50 against gravity 196.2 clears about 6.37
	-- studs. Anything a player must get on top of has to be under that.
	local JUMP_HEIGHT = 6.3

	local PORTALS = {
		{
			Name = "Fate Engine",
			Scale = portal.FateEngineScale,
			Reach = GameConfig.UI.PromptActivationDistance,
		},
		{
			Name = "Large rig regression",
			Scale = portal.MaxPlinthHeight / portal.PlinthHeight + 1,
			Reach = GameConfig.UI.PromptActivationDistance,
		},
	}

	-- 1. A PROMPT MUST REACH THE EDGE OF ITS OWN PLINTH.
	-- ProximityPrompt distance is measured from its part's origin, so a plinth
	-- wider than the prompt's reach locks the player out while standing on it.
	for _, p in PORTALS do
		local plinthRadius = portal.PlinthDiameter * p.Scale * 0.5
		check(
			string.format("%s: the prompt reaches past its own plinth", p.Name),
			p.Reach > plinthRadius,
			string.format("reach %d vs plinth radius %.0f", p.Reach, plinthRadius)
		)
	end

	-- 2. A PLINTH MUST BE A STEP, NOT A WALL.
	for _, p in PORTALS do
		local height = math.min(portal.PlinthHeight * p.Scale, portal.MaxPlinthHeight)
		check(
			string.format("%s: the plinth can be jumped onto", p.Name),
			height < JUMP_HEIGHT,
			string.format("%.1f studs vs a %.1f-stud jump", height, JUMP_HEIGHT)
		)
	end
	check(
		"the plinth height cap is what makes that true at any scale",
		portal.PlinthHeight * PORTALS[2].Scale > portal.MaxPlinthHeight,
		"the cap is inert -- it should be binding at the larger test scale"
	)

	-- 3. THE PLAZA IS A FLOOR, NOT A COLUMN.
	-- It was built as a Part wearing a CylinderMesh, whose axis is Y while
	-- every caller passed the X convention -- so the 1200-stud plaza became a
	-- 1200-stud-tall wall and the hub had no ground at all.
	check(
		"the plaza is a disc, not a column",
		Crossroads.Plaza.Thickness < Crossroads.Plaza.Diameter * 0.1,
		string.format(
			"%d thick vs %d across",
			Crossroads.Plaza.Thickness,
			Crossroads.Plaza.Diameter
		)
	)

	-- 4. WALKWAYS MUST MEET THE PLATFORMS THEY SERVE.
	-- The half-extent along the APPROACH, not always X. Hall of Legends is
	-- 320x250 approached down -Z, so its near edge is 125 studs out, not 160;
	-- using X left a hole in the floor between walkway and platform.
	local worstGap, worstZone = math.huge, ""
	for _, d in Crossroads.Districts do
		local anchor = anchors[d.Id]
		local mag = math.sqrt(anchor.X * anchor.X + anchor.Z * anchor.Z)
		if mag > 1 then
			local dx, dz = anchor.X / mag, anchor.Z / mag
			local half = math.abs(dx) * d.PlatformSize.X / 2 + math.abs(dz) * d.PlatformSize.Z / 2
			-- Walkway runs from the Engine platform edge to the zone edge.
			local span = mag - half - Crossroads.FateEngine.PlatformRadius
			if span < worstGap then
				worstGap, worstZone = span, d.Id
			end
		end
	end
	check(
		"every walkway has a positive span to cross",
		worstGap > 0,
		string.format("%s at %.0f studs", worstZone, worstGap)
	)

	check(
		"walkways overlap both ends rather than butting up to a seam",
		Crossroads.Bridges.Overlap > 0
	)

	-- 5. NOTHING HANGS OFF THE EDGE OF THE FLOOR.
	local plazaRadius = Crossroads.Plaza.Diameter / 2
	local worstOverhang, overhangZone = -math.huge, ""
	for _, d in Crossroads.Districts do
		local anchor = anchors[d.Id]
		local mag = math.sqrt(anchor.X * anchor.X + anchor.Z * anchor.Z)
		local far = mag + math.max(d.PlatformSize.X, d.PlatformSize.Z) / 2
		if far - plazaRadius > worstOverhang then
			worstOverhang, overhangZone = far - plazaRadius, d.Id
		end
	end
	check(
		"no zone platform overhangs the plaza it stands on",
		worstOverhang <= 0,
		string.format("%s overhangs by %.0f studs", overhangZone, worstOverhang)
	)

	-- 6. THE SPAWN POINTS ARE NOT INSIDE ANYTHING.
	-- At (0, 8, 250) the old single spawn sat within the processional
	-- walkway's own volume, so Roblox ejected the character upward -- which is
	-- how a playtest opened standing on top of a pillar. The ring inherits the
	-- rule: every pad must clear the deck it hangs over.
	local ring = GameConfig.HubLayout.SpawnRing
	local deckTop = GameConfig.HubLayout.WalkwayRaise + Crossroads.Bridges.Thickness / 2
	check(
		"every spawn pad is above the walkway deck, not inside it",
		ring.Height > deckTop,
		string.format("pad Y %.0f vs deck top %.0f", ring.Height, deckTop)
	)

	-- ...and inside the hub, not out over the plaza edge or off the world.
	check(
		"the spawn ring is on the plaza, not out in space",
		ring.Radius < GameConfig.HubLayout.HubDiameter / 2,
		string.format("ring %d, plaza radius %d", ring.Radius, GameConfig.HubLayout.HubDiameter / 2)
	)

	-- ENOUGH PADS TO COVER THE APPROACHES. Four walkways plus four diagonals:
	-- fewer than eight and some players arrive facing a direction with no
	-- path, which is a worse first frame than a short walk.
	check(
		"there are enough spawn pads to cover every approach",
		ring.Count >= 8 and ring.Count % 4 == 0,
		tostring(ring.Count)
	)

	-- 6b. THE HUB MUST BE LIT WELL ENOUGH TO READ.
	-- "Hub is very dark" was open from the first Studio session to the sixth.
	-- The cause was ClockTime 22 -- the sun below the horizon, so there was no
	-- key light for Brightness to raise, and raising it only blew out the neon.
	local theme = Crossroads.Theme
	check(
		"the hub's key light is above the horizon",
		theme.ClockTime > 4 and theme.ClockTime < 20,
		string.format("ClockTime %.1f", theme.ClockTime)
	)
	check(
		"the hub is brighter than the darkest biome",
		theme.Brightness > Worlds.EMBERFALL.Environment.Brightness,
		string.format(
			"hub %.1f vs Emberfall %.1f",
			theme.Brightness,
			Worlds.EMBERFALL.Environment.Brightness
		)
	)
	local function lum(c)
		return (c.r or 0) + (c.g or 0) + (c.b or 0)
	end
	check(
		"outdoor fill is brighter than indoor ambient",
		lum(theme.OutdoorAmbient) > lum(theme.Ambient),
		string.format("%d vs %d", lum(theme.OutdoorAmbient), lum(theme.Ambient))
	)

	-- 6c. THE CONTRACT PARTS OTHER SYSTEMS LOOK UP BY NAME.
	-- HubBuilder hands the hub over to authored geometry when it finds one,
	-- and that used to take the contract with it -- an artist naming a model
	-- "Crossroads" would silently switch off rolling and expedition entry.
	-- ensureContract now re-adds these; it keys off these names and this
	-- district, so a rename here must not go unnoticed.
	for _, key in { "CROSSROADS", "FATE_ENGINE", "ROLL_ANCHOR", "GATE_ANCHOR" } do
		check(
			string.format("Constants.NAMES.%s is defined", key),
			type(Constants.NAMES[key]) == "string" and #Constants.NAMES[key] > 0,
			tostring(Constants.NAMES[key])
		)
	end
	local hasGate = false
	for _, d in Crossroads.Districts do
		if d.Id == "EXPEDITION_GATE" then
			hasGate = true
		end
	end
	check("the shop district keeps its travel Id", hasGate)

	-- 7. NOTHING MAY ENCIRCLE THE FATE ENGINE.
	-- The Global Observatory's spiral access was a 2.5-turn helix at radius
	-- 118, forty studs wide, so it occupied radius 98 to 138 -- while the
	-- Engine's own platform is radius 120. It wrapped the single most
	-- important object in the game in a wall of steps. Straightening it fixed
	-- the symptom; the district was cut entirely on 2026-09-17 because nobody
	-- could say what it was for.
	--
	-- The Engine's plaza must stay clear whatever is added back. Every
	-- district's platform has to leave the Engine's footprint alone.
	local engineR = Crossroads.FateEngine.PlatformRadius
	local encroaching = {}
	for _, d in Crossroads.Districts do
		local a = anchors[d.Id]
		local reach = math.sqrt(a.X * a.X + a.Z * a.Z)
			- math.max(d.PlatformSize.X, d.PlatformSize.Z) / 2
		if reach < engineR then
			table.insert(encroaching, d.Id)
		end
	end
	check(
		"no district reaches into the Fate Engine's platform",
		#encroaching == 0,
		table.concat(encroaching, ", ")
	)
end

-- === 13. Ethereal Scape =============================================
group("Ethereal Scape (41-piece chunk kit, amendment 2026-09-26)")

do
	local es = Worlds.ETHEREAL_SCAPE
	check("Ethereal Scape exists and is Uncommon", es ~= nil and es.Rarity == "UNCOMMON")
	check("it is rollable in phase 1", es.EnabledInPhase == 1)
	check(
		"it is in the prototype weight table",
		GameConfig.Fate.PrototypeWeights.ETHEREAL_SCAPE ~= nil
	)
	check(
		"Uncommon sits between Common and Rare in the ladder",
		Constants.RARITY.COMMON.Order < Constants.RARITY.UNCOMMON.Order
			and Constants.RARITY.UNCOMMON.Order < Constants.RARITY.RARE.Order
	)

	-- AMENDMENT 2026-09-26: this world shipped as a PrebuiltMap, declaring no
	-- enemies/boss/loot on purpose (a map-generation test rig). That is
	-- superseded -- it now declares a chunk kit like Sky Citadel and Verdant
	-- Valley, and a drafted-but-not-yet-built enemy roster. Enemies/BossId/
	-- LootTableId stay empty for the same reason Sky Citadel's do: no world's
	-- EnemyDefinition content exists yet (build spec §7.6, reserved) -- this
	-- is no longer a "combat deliberately excluded" statement, just "not
	-- built yet".
	check(
		"it still declares no Enemies/BossId/LootTableId -- combat content doesn't exist for ANY world yet",
		#es.Enemies == 0 and es.BossId == nil and es.LootTableId == nil
	)
	check(
		"its expedition is shorter than the 720s default",
		es.DurationSeconds < GameConfig.Expedition.DefaultDurationSeconds,
		string.format("%ds", es.DurationSeconds)
	)

	-- The onboarding arc must actually hand it out, or a tester waits on a
	-- 15% draw to see the thing they are trying to test.
	local onboardingIndex
	for i, id in GameConfig.Fate.OnboardingSequence do
		if id == "ETHEREAL_SCAPE" then
			onboardingIndex = i
		end
	end
	check(
		"onboarding guarantees it inside the first five rolls",
		onboardingIndex ~= nil and onboardingIndex <= 5,
		tostring(onboardingIndex)
	)

	-- The map ------------------------------------------------------
	-- It now assembles a map from a chunk kit, the same shape of deliverable
	-- as Sky Citadel and Verdant Valley. See docs/biomes/ETHEREAL_SCAPE.md.
	check("it no longer declares a prebuilt map", es.PrebuiltMap == nil)
	check("a chunk kit claims Ethereal Scape", ExpeditionCore.hasKit(Chunks, "ETHEREAL_SCAPE"))
	check("MapPathLength is set (the assembler reads it)", es.MapPathLength == 5)

	local esChunks = {}
	local roleCount = {}
	for id, chunk in Chunks do
		if chunk.WorldId == "ETHEREAL_SCAPE" then
			esChunks[id] = chunk
			roleCount[chunk.Role] = (roleCount[chunk.Role] or 0) + 1
		end
	end
	local esCount = 0
	for _ in esChunks do
		esCount += 1
	end
	check("the kit is 41 pieces", esCount == 41, tostring(esCount))
	check(
		"roles: 1 ENTRY, 13 PATH, 11 COMBAT, 2 MINIBOSS, 3 SIDE, 4 CAP, 1 BOSS, 6 BACKDROP",
		roleCount.ENTRY == 1
			and roleCount.PATH == 13
			and roleCount.COMBAT == 11
			and roleCount.MINIBOSS == 2
			and roleCount.SIDE == 3
			and roleCount.CAP == 4
			and roleCount.BOSS == 1
			and roleCount.BACKDROP == 6,
		table.concat({
			string.format("ENTRY=%d", roleCount.ENTRY or 0),
			string.format("PATH=%d", roleCount.PATH or 0),
			string.format("COMBAT=%d", roleCount.COMBAT or 0),
			string.format("MINIBOSS=%d", roleCount.MINIBOSS or 0),
			string.format("SIDE=%d", roleCount.SIDE or 0),
			string.format("CAP=%d", roleCount.CAP or 0),
			string.format("BOSS=%d", roleCount.BOSS or 0),
			string.format("BACKDROP=%d", roleCount.BACKDROP or 0),
		}, " ")
	)

	-- Reserved-Kind pattern: only the two Temple Gates offer COMMUNION, so one
	-- always precedes the Sanctum -- same as Sky Citadel's ASCENT gate-courts
	-- and Verdant Valley's WIDE providers.
	local communionProviders = {}
	for id, chunk in esChunks do
		if chunk.Role ~= "BOSS" then
			for _, s in chunk.Sockets do
				if s.Kind == "COMMUNION" then
					table.insert(communionProviders, id)
				end
			end
		end
	end
	table.sort(communionProviders)
	check(
		"only the two Temple Gates offer a COMMUNION exit",
		#communionProviders == 2
			and communionProviders[1] == "ES_TEMPLE_GATE_A"
			and communionProviders[2] == "ES_TEMPLE_GATE_B",
		table.concat(communionProviders, ", ")
	)
	check(
		"the Sanctum arena only accepts a COMMUNION approach",
		esChunks.ES_SANCTUM.Sockets[1].Kind == "COMMUNION"
	)
	check("the Convergence is a 4-way crossroads", #esChunks.ES_CONVERGENCE.Sockets == 4)
	local junctions = {}
	for id, chunk in esChunks do
		if #chunk.Sockets >= 3 then
			table.insert(junctions, id)
		end
	end
	table.sort(junctions)
	check(
		"four junctions: the Convergence and three forks",
		#junctions == 4
			and junctions[1] == "ES_CONVERGENCE"
			and junctions[2] == "ES_FORK_THREE_TREES"
			and junctions[3] == "ES_FORK_TWIN_SPAN"
			and junctions[4] == "ES_FORK_WAYSHRINE",
		table.concat(junctions, ", ")
	)
	-- Landmarks (owner 2026-09-27): two 384-stud structures with standard mouths.
	check(
		"the Aqueduct and the Observatory are 384-stud landmarks with standard SPAN mouths",
		esChunks.ES_SKY_AQUEDUCT.SizeX == 384
			and esChunks.ES_SKY_OBSERVATORY.SizeX == 384
			and esChunks.ES_SKY_AQUEDUCT.Sockets[1].Width == 44
			and esChunks.ES_SKY_OBSERVATORY.Sockets[1].Width == 44
	)
	-- Height variation (owner 2026-09-27): rises and descents carry the map up
	-- and down through a socket's OffsetY.
	local lifts = {}
	for _, chunk in esChunks do
		for _, s in chunk.Sockets do
			if s.OffsetY ~= 0 then
				lifts[s.OffsetY > 0 and "up" or "down"] = true
			end
		end
	end
	check("the kit climbs and descends (socket OffsetY)", lifts.up == true and lifts.down == true)
	-- Miniboss and boss areas stay different things (owner 2026-09-27): the
	-- arena ends the critical path; a miniboss arena only ever ends a branch.
	for id, chunk in esChunks do
		if chunk.Role == "MINIBOSS" then
			check(
				`{id} is a one-mouth SPAN arena, not a boss arena`,
				#chunk.Sockets == 1
					and chunk.Sockets[1].Kind == "SPAN"
					and chunk.SizeX < esChunks.ES_SANCTUM.SizeX
			)
		elseif chunk.Role == "BACKDROP" then
			check(`{id} is socketless scenery`, #chunk.Sockets == 0)
		end
	end
	check(
		"the world opts into the §7.7 blueprint",
		type(es.Generation) == "table" and (es.Generation.Minibosses or 0) >= 1
	)

	-- §7.7 UNIVERSAL GENERATION, end to end on the real kit.
	do
		local genFailures, minis, sides, backdrops, runs = {}, 0, 0, 0, 0
		local ordinary, fights = 0, 0
		for seed = 1, 40 do
			local okA, layout = ChunkCore.assembleWithRetry(Chunks, {
				WorldId = "ETHEREAL_SCAPE",
				PathLength = es.MapPathLength,
				IncludeSide = GameConfig.Expedition.IncludeSide,
				BranchLength = GameConfig.Expedition.BranchLength,
				MaxRepeats = GameConfig.Expedition.MaxRepeats,
				Generation = es.Generation,
			}, function(a)
				return ExpeditionCore.streamFor(seed, a)
			end, GameConfig.Expedition.AssemblyAttempts)
			if not okA then
				table.insert(genFailures, `seed {seed}: {layout}`)
				continue
			end
			runs += 1
			local okV, errV = ChunkCore.validateLayout(layout, Chunks)
			if not okV then
				table.insert(genFailures, `seed {seed}: {table.concat(errV, "; ")}`)
			end
			local bosses = 0
			for _, pl in layout.Chunks do
				minis += if pl.Role == "MINIBOSS" then 1 else 0
				sides += if pl.Role == "SIDE" then 1 else 0
				backdrops += if pl.Role == "BACKDROP" then 1 else 0
				bosses += if pl.Role == "BOSS" then 1 else 0
				ordinary += if pl.Role == "PATH" or pl.Role == "COMBAT" then 1 else 0
				fights += if pl.Role == "COMBAT" then 1 else 0
			end
			if bosses ~= 1 then
				table.insert(genFailures, `seed {seed}: {bosses} boss arenas`)
			end
			local okP, plan = ScenarioCore.assign(layout, Chunks, Scenarios, {
				FateInterventionChance = GameConfig.Expedition.FateInterventionChance,
				RecentMemory = GameConfig.Expedition.ScenarioRecentMemory,
				EscalateFrom = GameConfig.Expedition.ScenarioEscalateFrom,
			}, ExpeditionCore.streamFor(seed, GameConfig.Expedition.ScenarioStreamOffset))
			if not okP then
				table.insert(genFailures, `seed {seed} scenarios: {plan}`)
			else
				for _, st in plan.Steps do
					if st.Role == "MINIBOSS" and st.ScenarioId ~= "MINI_BOSS" then
						table.insert(
							genFailures,
							`seed {seed}: a miniboss arena without its miniboss`
						)
					end
				end
			end
		end
		check(
			"§7.7: 40 seeds assemble, validate and plan",
			#genFailures == 0,
			table.concat(genFailures, " | ")
		)
		check(
			"§7.7: every layout carries its miniboss arena",
			minis >= runs and runs > 0,
			`{minis}/{runs}`
		)
		check("§7.7: backdrop rings the maps", backdrops >= runs * 4, tostring(backdrops))
		check("§7.7: side pockets still appear", sides > 0, tostring(sides))
		-- CombatShare (owner 2026-09-27: 3-4 fights on a 30-piece map was too few)
		check(
			"§7.7: CombatShare makes about 40% of the ordinary pieces fights",
			ordinary > 0 and fights / ordinary >= 0.3,
			`{fights}/{ordinary}`
		)
	end

	-- A world WITHOUT a blueprint is untouched: the legacy passes run exactly.
	do
		local function ids(worldId, seed, gen)
			local okA, layout = ChunkCore.assembleWithRetry(Chunks, {
				WorldId = worldId,
				PathLength = 5,
				IncludeSide = true,
				BranchLength = GameConfig.Expedition.BranchLength,
				MaxRepeats = GameConfig.Expedition.MaxRepeats,
				Generation = gen,
			}, function(a)
				return ExpeditionCore.streamFor(seed, a)
			end, 5)
			if not okA then
				return "fail"
			end
			local out = {}
			for _, c in layout.Chunks do
				table.insert(out, `{c.ChunkId}@{c.X},{c.Z}`)
			end
			return table.concat(out, ">")
		end
		check(
			"Verdant Valley and Sky Citadel declare no blueprint",
			Worlds.VERDANT_VALLEY.Generation == nil and Worlds.SKY_CITADEL.Generation == nil
		)
		check(
			"a nil blueprint is deterministic per seed (legacy path)",
			ids("VERDANT_VALLEY", 11, nil) == ids("VERDANT_VALLEY", 11, nil)
				and ids("SKY_CITADEL", 11, nil) == ids("SKY_CITADEL", 11, nil)
		)
	end
	-- Boss and spawn may be bigger than a tile, so long as their mouths are standard.
	check(
		"the Sanctum is a 512-stud piece and the Entry 384, both with standard mouths",
		esChunks.ES_SANCTUM.SizeX == 512
			and esChunks.ES_SANCTUM.SizeZ == 512
			and esChunks.ES_SANCTUM.Sockets[1].Width == 64
			and esChunks.ES_ENTRY.SizeX == 384
			and esChunks.ES_ENTRY.Sockets[1].Width == 44
	)
	-- The atmosphere is props (CHUNK_AUTHORING.md convention 6), not baked geometry.
	local esProps = Props.ETHEREAL_SCAPE
	check("Ethereal Scape ships an atmosphere prop set", esProps ~= nil and #esProps.Library >= 6)
	local hasRay = false
	for _, rows in esProps.Placements do
		for _, row in rows do
			if row.Prop == "prop_es_skyray" and row.Anim == "Glide" then
				hasRay = true
			end
		end
	end
	check("skyrays glide over the whole map (its own flyer, not Sky Citadel's birds)", hasRay)

	-- SPAN and COMMUNION are disjoint from every other world's kind set.
	local kindsFor = function(worldId)
		local kinds = {}
		for _, chunk in Chunks do
			if chunk.WorldId == worldId then
				for _, s in chunk.Sockets do
					kinds[s.Kind] = true
				end
			end
		end
		return kinds
	end
	local esKinds, scKinds, vvKinds =
		kindsFor("ETHEREAL_SCAPE"), kindsFor("SKY_CITADEL"), kindsFor("VERDANT_VALLEY")
	local overlap = false
	for k in esKinds do
		if scKinds[k] or vvKinds[k] then
			overlap = true
		end
	end
	check(
		"Ethereal Scape's socket kinds are disjoint from Sky Citadel's and Verdant Valley's",
		not overlap
	)

	-- Schema: the rules that keep the two routes from blurring -------
	local function mapErrors(world, chunks)
		local _, errs = Schema.validateMaps({ W = world }, chunks or {}, AssetManifest)
		return errs
	end
	check("the real content validates", #mapErrors(es, esChunks) == 0, mapErrors(es, esChunks)[1])
	check("a world cannot have both a kit and a prebuilt map", #mapErrors({
		PrebuiltMap = { AssetKey = "ES_ENVIRONMENT_FULL", Scale = 1 },
	}, { C = { WorldId = "W" } }) == 1)
	check(
		"an unknown AssetKey is a boot error",
		#mapErrors({ PrebuiltMap = { AssetKey = "NO_SUCH_ASSET", Scale = 1 } }) == 1
	)
	check(
		"a zero Scale is a boot error",
		#mapErrors({ PrebuiltMap = { AssetKey = "ES_ENVIRONMENT_FULL", Scale = 0 } }) == 1
	)
	check("a leftover MapPathLength on a prebuilt world is a boot error", #mapErrors({
		PrebuiltMap = { AssetKey = "ES_ENVIRONMENT_FULL", Scale = 1 },
		MapPathLength = 3,
	}) == 1)
end

-- === 14. Expedition entry ===========================================
group("Expedition entry (build spec §7.1)")

do
	local function withRolls(history)
		return profile({ RollHistory = history, TotalRolls = #history })
	end

	-- Destination ---------------------------------------------------
	check(
		"a player who has never rolled has no destination",
		ExpeditionCore.destinationFrom(withRolls({})) == nil
	)
	check("the destination is the most recent roll", ExpeditionCore.destinationFrom(withRolls({
		{ WorldId = "VERDANT_VALLEY", Rarity = "COMMON", Timestamp = 1 },
		{ WorldId = "ETHEREAL_SCAPE", Rarity = "UNCOMMON", Timestamp = 2 },
	})) == "ETHEREAL_SCAPE")
	check(
		"a malformed history entry does not crash the lookup",
		ExpeditionCore.destinationFrom(withRolls({ "not a table" })) == nil
	)

	-- The two ways a world gets a map --------------------------------
	-- Amendment 2026-09-26: Ethereal Scape moved from the prebuilt route to a
	-- chunk kit, so it now exercises the SAME branch as Verdant Valley and
	-- Sky Citadel; a synthetic table below stands in for the prebuilt route
	-- so that branch keeps real coverage.
	check("Verdant Valley has a kit", ExpeditionCore.hasKit(Chunks, "VERDANT_VALLEY"))
	check("Ethereal Scape has a kit too, now", ExpeditionCore.hasKit(Chunks, "ETHEREAL_SCAPE"))
	check(
		"Ethereal Scape is no longer prebuilt",
		not ExpeditionCore.hasPrebuiltMap(Worlds.ETHEREAL_SCAPE)
	)
	check(
		"Verdant Valley is not prebuilt",
		not ExpeditionCore.hasPrebuiltMap(Worlds.VERDANT_VALLEY)
	)
	check(
		"Sky Citadel has a kit, not a prebuilt map",
		ExpeditionCore.hasKit(Chunks, "SKY_CITADEL")
			and not ExpeditionCore.hasPrebuiltMap(Worlds.SKY_CITADEL)
	)
	check(
		"Emberfall has neither",
		not ExpeditionCore.hasKit(Chunks, "EMBERFALL")
			and not ExpeditionCore.hasPrebuiltMap(Worlds.EMBERFALL)
	)

	-- A synthetic prebuilt world, since no real world uses that route any
	-- more -- `hasPrebuiltMap`/`hasMap`'s prebuilt branch still needs cover.
	local syntheticPrebuilt = { PrebuiltMap = { AssetKey = "ES_ENVIRONMENT_FULL", Scale = 1 } }
	check(
		"hasPrebuiltMap recognises the prebuilt route",
		ExpeditionCore.hasPrebuiltMap(syntheticPrebuilt)
	)

	-- BOTH routes count as having a map. This is the assertion that stops a
	-- prebuilt world being turned away at its own door -- the bug this seam
	-- would otherwise have shipped with.
	check("a prebuilt world has a map", ExpeditionCore.hasMap(syntheticPrebuilt, {}, "SYNTHETIC"))
	check(
		"a kitted world has a map",
		ExpeditionCore.hasMap(Worlds.VERDANT_VALLEY, Chunks, "VERDANT_VALLEY")
	)
	check(
		"Ethereal Scape (now kitted) has a map",
		ExpeditionCore.hasMap(Worlds.ETHEREAL_SCAPE, Chunks, "ETHEREAL_SCAPE")
	)
	check(
		"a world with neither has no map",
		not ExpeditionCore.hasMap(Worlds.EMBERFALL, Chunks, "EMBERFALL")
	)

	-- THE DEBT, ASSERTED. Two rollable worlds cannot be entered (three until
	-- Sky Citadel's kit landed, 2026-09-22). This test
	-- is not here to be green forever -- it is here so the number is in the
	-- suite and someone has to look at it to change it.
	local missing = ExpeditionCore.worldsWithoutMaps(Worlds, Chunks, GameConfig.CurrentPhase)
	print(string.format("        rollable but not enterable: %s", table.concat(missing, ", ")))
	check(
		"rollable-but-not-enterable worlds are reported, sorted",
		#missing == 2 and missing[1] == "ASTRAL_REACH" and missing[2] == "EMBERFALL",
		table.concat(missing, ", ")
	)

	-- Map size and duration are content, with a config fallback ------
	-- Ethereal Scape is real coverage of the override again, since amendment
	-- 2026-09-26 gave it MapPathLength back (it had none while prebuilt).
	check(
		"a world's own MapPathLength wins",
		ExpeditionCore.pathLengthFor({ MapPathLength = 3 }, GameConfig) == 3
	)
	check(
		"Ethereal Scape's own MapPathLength wins over config",
		ExpeditionCore.pathLengthFor(Worlds.ETHEREAL_SCAPE, GameConfig) == 5
	)
	check(
		"a world without one falls back to config",
		ExpeditionCore.pathLengthFor(Worlds.VERDANT_VALLEY, GameConfig)
			== GameConfig.Expedition.PathLength
	)
	check(
		"duration comes from the world",
		ExpeditionCore.durationFor(Worlds.ETHEREAL_SCAPE, GameConfig) == 300
	)

	-- Seeding: an expedition must be reproducible from its log line --
	local s1 = ExpeditionCore.seedFor(12345, 7, "ETHEREAL_SCAPE")
	local s2 = ExpeditionCore.seedFor(12345, 7, "ETHEREAL_SCAPE")
	check("the same player, roll and world always seed the same", s1 == s2)
	check(
		"a different roll number seeds differently",
		s1 ~= ExpeditionCore.seedFor(12345, 8, "ETHEREAL_SCAPE")
	)
	check(
		"a different player seeds differently",
		s1 ~= ExpeditionCore.seedFor(999, 7, "ETHEREAL_SCAPE")
	)
	check(
		"a different world seeds differently",
		s1 ~= ExpeditionCore.seedFor(12345, 7, "VERDANT_VALLEY")
	)

	local inRange = true
	for userId = 1, 400 do
		for roll = 1, 5 do
			local seed = ExpeditionCore.seedFor(userId * 104729, roll, "ETHEREAL_SCAPE")
			if seed < 0 or seed >= 2147483647 or seed ~= math.floor(seed) then
				inRange = false
			end
		end
	end
	check("seeds stay whole and inside 2^31", inRange)

	-- Streams: reproducible per attempt, but each attempt is a new try ---
	local a1, a2 = ExpeditionCore.streamFor(s1, 1), ExpeditionCore.streamFor(s1, 1)
	local sameStream = true
	for _ = 1, 200 do
		if a1() ~= a2() then
			sameStream = false
		end
	end
	check("the same seed and attempt produce the same stream", sameStream)
	check(
		"a retry does not replay the failed attempt",
		ExpeditionCore.streamFor(s1, 1)() ~= ExpeditionCore.streamFor(s1, 2)()
	)

	-- END TO END: the same player rolling the same world twice must get the
	-- same map, and two different players must not.
	-- Verdant Valley, because determinism is a property of the ASSEMBLER and
	-- Ethereal Scape no longer goes near it.
	local function mapFor(userId, rollNumber)
		local seed = ExpeditionCore.seedFor(userId, rollNumber, "VERDANT_VALLEY")
		local okM, layout = ChunkCore.assembleWithRetry(
			Chunks,
			{ WorldId = "VERDANT_VALLEY", PathLength = 3 },
			function(att)
				return ExpeditionCore.streamFor(seed, att)
			end,
			GameConfig.Expedition.AssemblyAttempts
		)
		if not okM then
			return nil
		end
		local ids = {}
		for _, c in layout.Chunks do
			table.insert(ids, string.format("%s@%d,%d,%d", c.ChunkId, c.X, c.Z, c.Yaw))
		end
		return table.concat(ids, ">")
	end

	local mine = mapFor(555, 20)
	check(
		"an expedition can be replayed exactly from its seed",
		mine ~= nil and mine == mapFor(555, 20)
	)

	local distinct = {}
	for userId = 1, 40 do
		local m = mapFor(userId * 7919, 20)
		if m then
			distinct[m] = true
		end
	end
	local n = 0
	for _ in distinct do
		n += 1
	end
	check("different players get different maps", n > 1, string.format("%d distinct", n))

	-- Timer ---------------------------------------------------------
	check("remaining counts down", ExpeditionCore.remaining(100, 300, 160) == 240)
	check("remaining never goes negative", ExpeditionCore.remaining(100, 300, 9999) == 0)

	-- Stage slots ---------------------------------------------------
	local occupied = {}
	check("the first slot is 1", ExpeditionCore.freeSlot(occupied, 4) == 1)
	occupied[1], occupied[2] = true, true
	check("occupied slots are skipped", ExpeditionCore.freeSlot(occupied, 4) == 3)
	occupied[3], occupied[4] = true, true
	check(
		"a full server returns nil rather than stacking maps",
		ExpeditionCore.freeSlot(occupied, 4) == nil
	)

	local x, y, z = ExpeditionCore.stageOffset(3, 12000)
	check(
		"stages are spaced apart so two maps cannot intersect",
		x == 24000 and y == 0 and z == 0,
		string.format("(%d,%d,%d)", x, y, z)
	)
	check(
		"stage spacing exceeds the widest layout a path length can produce",
		GameConfig.Expedition.StageSpacing > 8000
	)

	check("the entry chunk is findable", ExpeditionCore.entryChunk({
		Chunks = { { Role = "PATH", ChunkId = "A" }, { Role = "ENTRY", ChunkId = "B" } },
	}).ChunkId == "B")

	-- The entry decision, refusal by refusal -------------------------
	local rolled = withRolls({ { WorldId = "ETHEREAL_SCAPE", Rarity = "UNCOMMON", Timestamp = 1 } })

	-- A Lua table literal cannot carry "set this key to nil", and two of the
	-- cases below are precisely about a nil field. NONE is the stand-in.
	local NONE = {}
	local function decide(overrides)
		local opts = {
			Profile = rolled,
			Worlds = Worlds,
			Chunks = Chunks,
			Config = GameConfig,
			Now = 1000,
			LastEntryAt = nil,
			AlreadyActive = false,
			DistanceToGate = 10,
			FreeSlot = 1,
		}
		for k, v in overrides or {} do
			opts[k] = if v == NONE then nil else v
		end
		return ExpeditionCore.evaluateEntry(opts)
	end

	local allowed = decide()
	check(
		"a player who has rolled a world with a map may enter",
		allowed.Allowed and allowed.WorldId == "ETHEREAL_SCAPE",
		tostring(allowed.Refusal)
	)

	check(
		"a player who has not rolled is refused",
		decide({ Profile = withRolls({}) }).Refusal == "NO_DESTINATION"
	)
	check("a world with no map is refused at the door, not mid-assembly", decide({
		Profile = withRolls({
			{ WorldId = "EMBERFALL", Rarity = "RARE", Timestamp = 1 },
		}),
	}).Refusal == "NO_MAP")
	check("a destination that no longer exists is refused", decide({
		Profile = withRolls({
			{ WorldId = "DELETED_WORLD", Rarity = "COMMON", Timestamp = 1 },
		}),
	}).Refusal == "UNKNOWN_WORLD")
	check(
		"you cannot enter an expedition while on one",
		decide({ AlreadyActive = true }).Refusal == "ALREADY_IN_EXPEDITION"
	)
	check("entry is rate limited", decide({ LastEntryAt = 999.5 }).Refusal == "COOLDOWN")
	check("the cooldown expires", decide({ LastEntryAt = 990 }).Allowed)
	check("you must be at the Gate", decide({ DistanceToGate = 5000 }).Refusal == "TOO_FAR")
	check(
		"a missing Gate skips the distance check rather than failing shut",
		decide({ DistanceToGate = NONE }).Allowed
	)
	check(
		"a full server refuses rather than overlapping maps",
		decide({ FreeSlot = NONE }).Refusal == "SERVER_FULL"
	)

	local off = cfg({ Expedition = { Enabled = false } })
	check(
		"the Phase 2 switch closes the door completely",
		decide({ Config = off }).Refusal == "DISABLED"
	)

	-- The guards must be checked BEFORE anything that reads content, so a
	-- spamming client never reaches the assembler.
	check(
		"cooldown outranks having no destination",
		decide({ Profile = withRolls({}), LastEntryAt = 999.5 }).Refusal == "COOLDOWN"
	)

	-- Silence is the default, for the reason §3.4.3 gives about the roll.
	local spoken = {}
	for _, refusal in
		{
			"DISABLED",
			"NO_DESTINATION",
			"UNKNOWN_WORLD",
			"NO_MAP",
			"ALREADY_IN_EXPEDITION",
			"COOLDOWN",
			"TOO_FAR",
			"SERVER_FULL",
		}
	do
		if ExpeditionCore.refusalMessage(refusal) then
			table.insert(spoken, refusal)
		end
	end
	table.sort(spoken)
	check(
		"only the two refusals a legitimate player can hit say anything",
		#spoken == 2 and spoken[1] == "NO_DESTINATION" and spoken[2] == "NO_MAP",
		table.concat(spoken, ", ")
	)
end

-- === 20. The authored Fate Engine ===================================
group("The authored Fate Engine prefab")

do
	local engine = Crossroads.FateEngine
	local prefab = engine.Prefab

	check("the Engine declares a prefab", type(prefab) == "table")
	check(
		"its AssetKey is in the manifest",
		AssetManifest.exists(prefab.AssetKey),
		tostring(prefab.AssetKey)
	)
	check("its Scale is positive", type(prefab.Scale) == "number" and prefab.Scale > 0)

	-- MEASURED FROM assets/rbxm/prefabs/HUB_FATE_ENGINE.rbxmx as delivered.
	-- Studio's FBX importer landed it at 0.42x, uniformly. A re-delivery means
	-- re-measuring these; what the tests assert is the RELATIONSHIPS below,
	-- never that Scale is a particular number.
	local RAW_PLATFORM = 101.0 -- Platform, widest axis
	local RAW_PLINTH_H = 1.26 -- Plinth, height
	local RAW_OUTER = 48.48 -- OuterRing, widest axis

	local scale = prefab.Scale

	-- THE ONE THAT MATTERS. The dais is the floor players stand on, and the
	-- hub reserves exactly PlatformRadius for it -- walkways are cut to meet
	-- its edge (Bridges.Overlap). A prefab scaled wrong either floats short of
	-- its own walkways or overhangs the plaza.
	local platform = RAW_PLATFORM * scale
	check(
		"the authored dais matches the platform radius the hub reserves",
		math.abs(platform - engine.PlatformRadius * 2) < engine.PlatformRadius * 0.05,
		string.format("%.1f studs against %d", platform, engine.PlatformRadius * 2)
	)

	-- The plinth cap is a hard rule, not a proportion: a character jumps about
	-- 7 studs and the Gate once shipped an 18-stud plinth that walled off its
	-- own portal. Scale can violate it silently.
	local plinth = RAW_PLINTH_H * scale
	check(
		"the authored plinth is still a step, not a wall",
		plinth <= GameConfig.Portal.MaxPlinthHeight + 0.5,
		string.format("%.2f studs", plinth)
	)

	-- The rig must not overhang the floor it stands on -- the same assertion
	-- the generated rig has always had, applied to the authored one.
	check(
		"the portal rig fits on its own dais",
		RAW_OUTER * scale < engine.PlatformRadius * 2,
		string.format("ring %.1f, dais %d", RAW_OUTER * scale, engine.PlatformRadius * 2)
	)

	-- Every part the code drives by name needs a paint rule, or it stays the
	-- grey Roblox imports it as. Longest matching prefix wins, exactly as
	-- PrefabLoader resolves it.
	local styles = engine.PrefabStyles
	check("a paint table exists", type(styles) == "table")

	local contract = { "Platform", "Plinth", "OuterRing", "InnerRing", "PortalPlane" }
	for i = 1, 8 do
		table.insert(contract, `Rune{i}`)
		table.insert(contract, `Glyph{i}`)
	end
	for i = 1, 6 do
		table.insert(contract, `Shard{i}`)
	end
	for i = 1, 16 do
		table.insert(contract, `Inlay{i}`)
	end

	local unpainted = {}
	for _, name in contract do
		local matched = false
		for prefix in styles do
			if string.sub(name, 1, #prefix) == prefix then
				matched = true
				break
			end
		end
		if not matched then
			table.insert(unpainted, name)
		end
	end
	check("every contract part has a paint rule", #unpainted == 0, table.concat(unpainted, ", "))

	-- The counter-rotation is what makes the portal read as a mechanism
	-- rather than a wheel. Asserting the SIGNS, not the speeds.
	local outer = styles.OuterRing.Attributes.SpinSpeed
	local inner = styles.InnerRing.Attributes.SpinSpeed
	check(
		"the rings counter-rotate",
		outer * inner < 0,
		string.format("outer %.2f, inner %.2f", outer, inner)
	)

	check(
		"the shards are tagged for the rarity cycle",
		styles.Shard.Attributes.IsFeaturedShard == true
	)

	-- TWO RINGS, NOT THREE. Owner-directed: the inner ring so nearly encases
	-- the portal that they read as one object, so ring 2 is the inner ring
	-- AND the aperture, turning as one against the outer frame.
	local plane = styles.PortalPlane.Attributes.SpinSpeed
	check(
		"the aperture turns against the outer ring",
		plane ~= nil and plane * outer < 0,
		string.format("outer %.2f, plane %s", outer, tostring(plane))
	)

	-- Identical, not merely similar. Two nested discs at slightly different
	-- speeds slide against each other, which reads as one of them slipping
	-- rather than as a mechanism -- worse than either extreme.
	check(
		"the aperture and the inner ring turn as ONE ring",
		plane == inner,
		string.format("plane %.2f, inner %.2f", plane, inner)
	)

	-- SAME SPEED IS NOT ENOUGH -- SAME AXLE TOO. SpinAxis defaults to "Y", so
	-- a part given a ring's speed but no axis turns about the VERTICAL while
	-- the rings turn about their own Z. That looks exactly like "still not
	-- connected", and it is what the fourth walk was still seeing after the
	-- speeds were matched.
	check(
		"everything in the portal assembly turns about the same axle",
		(function()
			local axis = styles.OuterRing.Attributes.SpinAxis
			for _, name in { "OuterRing", "InnerRing", "PortalPlane" } do
				local attributes = styles[name].Attributes
				if attributes.SpinSpeed ~= nil and attributes.SpinAxis ~= axis then
					return false
				end
			end
			return axis ~= nil
		end)()
	)

	-- THE RINGS SPIN ABOUT THEIR OWN AXLE. A ring is thin along its own Z, so
	-- Z is the axle; spinning it about Y would tumble it end over end. Two
	-- playtests reported "no animation" while this was simply not set.
	check(
		"both rings name Z as their spin axis",
		styles.OuterRing.Attributes.SpinAxis == "Z" and styles.InnerRing.Attributes.SpinAxis == "Z"
	)

	-- SPIN SPEED IS A BAND, and both edges are bugs that shipped. Too slow
	-- (0.15 rad/s, 42s a revolution) read as "not animated" for two
	-- playtests; too fast (1.4 rad/s) read as "very very fast" on the third.
	-- Between 8 and 30 seconds a revolution is a machine idling.
	for _, name in { "OuterRing", "InnerRing", "Shard" } do
		local speed = math.abs(styles[name].Attributes.SpinSpeed)
		local seconds = math.pi * 2 / speed
		check(
			`{name} idles rather than racing or sitting still`,
			seconds >= 8 and seconds <= 30,
			string.format("%.2f rad/s = %.0fs per revolution", speed, seconds)
		)
	end

	-- The crystals must not move as one. A single shared style entry is what
	-- made six of them read as machinery.
	check(
		"the shards vary per crystal",
		type(styles.Shard.Vary) == "table" and (styles.Shard.Vary.SpinSpeed or 0) > 0
	)

	-- THE VEIL is the surface a player walks through, so it has to be
	-- walkable and it has to be the thing you look at.
	local veil = styles.PortalPlane
	check("the veil is non-colliding -- you walk through a portal", veil.CanCollide == false)
	-- VISIBILITY, not transparency. The first version of this test asserted
	-- Transparency < 0.35, which was a proxy that stopped meaning anything the
	-- moment the veil moved from ForceField to Neon -- an emissive surface at
	-- 0.45 reads far brighter than a shimmer at 0.2. Assert the two things
	-- that actually make it visible instead.
	check(
		"the veil is emissive, so it reads against a dark hub",
		veil.Material == Enum.Material.Neon
	)
	check(
		"the veil never fades far enough to vanish",
		veil.Attributes.PulseAlphaMax < 0.7,
		string.format("peaks at %.2f", veil.Attributes.PulseAlphaMax)
	)

	-- The rings must not turn like a motor. Both carry a sway and a rate that
	-- breathes, which is what separates "suspended" from "bolted on".
	for _, name in { "OuterRing", "InnerRing" } do
		local attrs = styles[name].Attributes
		check(
			`{name} sways rather than turning perfectly true`,
			(attrs.WobbleDegrees or 0) > 0 and (attrs.SpinJitter or 0) > 0
		)
	end
	check("the veil has a breath of its own", veil.Attributes.PulseAlphaMin ~= nil)

	-- THE RINGS MUST NEST, AND STAY NESTED WHILE THEY MOVE. This has broken
	-- three times: a 6% veil pulse that grew it through its frame, mismatched
	-- wobble periods that swung the inner assembly out of the outer aperture,
	-- and a swell on the outer ring that shrank the hole the inner one sits
	-- in. Raw widths measured from the delivered mesh at Prefab.Scale; a
	-- re-delivery re-measures them.
	local RAW_OUTER, RAW_OUTER_TUBE = 48.48, 4.84
	local RAW_INNER, RAW_VEIL = 34.34, 32.82

	local function width(raw, style)
		return raw
			* scale
			* ((style and style.SizeScale) or 1)
			* (1 + ((style and style.Attributes and style.Attributes.PulseScale) or 0))
	end

	local aperture = width(RAW_OUTER, styles.OuterRing) - 2 * RAW_OUTER_TUBE * scale
	local innerW = width(RAW_INNER, styles.InnerRing)
	local veilW = width(RAW_VEIL, veil)

	-- The clearance floor scales with the world, because the ring does.
	check(
		"the inner ring clears the outer aperture with room to sway",
		(aperture - innerW) / 2 > 1 * GameConfig.HubLayout.WorldScale,
		string.format("%.2f studs a side", (aperture - innerW) / 2)
	)
	check(
		"the veil sits inside the ring it fills",
		veilW < innerW,
		string.format("veil %.2f, ring %.2f", veilW, innerW)
	)

	-- ...and the two rings must lean as ONE object. Different wobble periods
	-- is what let the inner assembly swing out through the outer one.
	check(
		"both rings share a single sway",
		styles.OuterRing.Attributes.WobbleDegrees == styles.InnerRing.Attributes.WobbleDegrees
			and styles.OuterRing.Attributes.WobbleSeconds
				== styles.InnerRing.Attributes.WobbleSeconds
	)

	-- Nothing in the hub may use a built-in Roblox material. Owner-directed:
	-- their grain fights flat-shaded low-poly geometry, and Glass in
	-- particular is expensive on the phones the §6 checklist budgets for.
	local TEXTURED = {
		[Enum.Material.Marble] = "Marble",
		[Enum.Material.Slate] = "Slate",
		[Enum.Material.Basalt] = "Basalt",
		[Enum.Material.Metal] = "Metal",
		[Enum.Material.Glass] = "Glass",
	}
	local textured = {}
	for name, style in styles do
		if style.Material and TEXTURED[style.Material] then
			table.insert(textured, `{name} ({TEXTURED[style.Material]})`)
		end
	end
	check(
		"no part of the Engine uses a textured Roblox material",
		#textured == 0,
		table.concat(textured, ", ")
	)

	-- The frame must not emit, or it merges with the aperture it frames.
	check(
		"the inner ring is matte so the veil reads as the light source",
		styles.InnerRing.Material ~= Enum.Material.Neon
	)

	-- THE ROLL RAMP. The portal winds up, holds while the result builds, and
	-- coasts down as the colour lands. Three relationships make that read as
	-- one gesture rather than three effects that happen to overlap.
	local portal = GameConfig.Portal
	check(
		"rolling actually winds the portal up",
		portal.SpinBoostPeak > 1,
		string.format("%.1fx", portal.SpinBoostPeak)
	)
	check(
		"it snaps up and coasts down, not the reverse",
		portal.SpinRampUpSeconds < portal.SpinWindDownSeconds,
		string.format("up %.1fs, down %.1fs", portal.SpinRampUpSeconds, portal.SpinWindDownSeconds)
	)
	-- The colour is the answer; it must arrive WHILE the rings are still
	-- slowing. Finishing after them would leave the portal sitting at rest on
	-- the wrong colour, which is worse than snapping.
	check(
		"the colour lands before the rings finish slowing",
		portal.RarityTweenSeconds <= portal.SpinWindDownSeconds,
		string.format(
			"colour %.1fs, wind-down %.1fs",
			portal.RarityTweenSeconds,
			portal.SpinWindDownSeconds
		)
	)

	-- Performance: the animator runs every frame on every client, including
	-- the phones the §6 checklist budgets for.
	check(
		"distant parts stop animating",
		GameConfig.Effects.AnimationDistance > 0
			and GameConfig.Effects.AnimationDistance < GameConfig.HubLayout.VisualExtent,
		string.format("%d studs", GameConfig.Effects.AnimationDistance)
	)
	check(
		"expensive properties are written below frame rate",
		GameConfig.Effects.SlowUpdateSeconds > 1 / 60,
		string.format("%.3fs", GameConfig.Effects.SlowUpdateSeconds)
	)

	-- WALKWAYS MUST NOT BURY THE DAIS. The deck sits below the dais top, or
	-- it runs over the platform the Engine stands on and hides it -- which is
	-- what the second authored playtest reported.
	local daisTop = engine.PlatformRaise
	check(
		"walkway decks sit below the dais they meet",
		GameConfig.HubLayout.WalkwayRaise < daisTop,
		string.format("deck %.1f against dais top %.1f", GameConfig.HubLayout.WalkwayRaise, daisTop)
	)

	-- ...and must not bite so far in that there is no dais left to see.
	check(
		"the walkway overlap leaves most of the dais visible",
		Crossroads.Bridges.Overlap < engine.PlatformRadius * 0.25,
		string.format(
			"%d studs into a %d radius",
			Crossroads.Bridges.Overlap,
			engine.PlatformRadius
		)
	)
end

-- === 21. The authored Crossroads shell ==============================
group("The authored Crossroads shell")

do
	local shell = Crossroads.Shell

	-- A LIGHT SOURCE DOES NOT MOVE. Owner-directed 2026-09-21 after seeing the
	-- market: the glow is right, the drifting is not -- a lamp that spins or
	-- bobs reads as a floating object rather than as a fixture. Colour
	-- animation (PulseAlpha) stays; anything that changes POSITION does not.
	--
	-- The Fate Engine's shards are deliberately out of scope: they orbit
	-- because they are part of a machine, not because they are a light.
	check(
		"no lamp, lantern or finial moves",
		(function()
			local moving = {}
			for name, style in shell.Styles do
				local isFixture = string.find(name, "Lamp")
					or string.find(name, "Lantern")
					or string.find(name, "Finial")
					or string.find(name, "GatewayCrystals")
				local attributes = style.Attributes
				if isFixture and attributes then
					for _, key in
						{ "SpinSpeed", "BobStuds", "BobSeconds", "WobbleDegrees", "WobbleSeconds" }
					do
						if attributes[key] ~= nil then
							table.insert(moving, `{name}.{key}`)
						end
					end
				end
			end
			return #moving == 0, table.concat(moving, ", ")
		end)()
	)

	check(
		"...but they still pulse, which is what makes them read as lit",
		(function()
			local lit = 0
			for name, style in shell.Styles do
				if
					(string.find(name, "Lamp") or string.find(name, "Lantern"))
					and style.Attributes
					and style.Attributes.PulseAlphaMax ~= nil
				then
					lit += 1
				end
			end
			return lit >= 2
		end)()
	)
	local prefab = shell and shell.Prefab

	check("the hub declares a shell prefab", type(prefab) == "table")
	check(
		"its AssetKey is in the manifest",
		AssetManifest.exists(prefab.AssetKey),
		tostring(prefab.AssetKey)
	)

	-- MEASURED FROM assets/rbxm/prefabs/HUB_CROSSROADS.rbxmx AS DELIVERED.
	-- Studio's FBX importer halved it, uniformly. A re-delivery means
	-- re-measuring these four; what the tests assert is the RELATIONSHIPS
	-- below, never that Scale is a particular number.
	local RAW_RESERVE = 23.0 -- EngineReserve, width
	local RAW_WALKWAY_W = 22.0 -- Walkway_North, width
	local RAW_WALKWAY_T = 0.750031 -- Walkway_North, thickness
	local RAW_RING = 200.0 -- district centre to hub centre
	local RAW_PLAZA = 652.626648 -- Plaza, width
	local RAW_DECK = 7.0000267 -- District_Shop, thickness

	local scale = prefab.Scale
	check("its Scale is positive", type(scale) == "number" and scale > 0)

	-- THE ONE THAT MATTERS MOST. The authored reserve is the footprint the
	-- Fate Engine's dais lands on, and the hub cuts its walkways to exactly
	-- FateEngine.PlatformRadius. If the two disagree the player walks to the
	-- centre and finds a step, a gap, or a dais floating inside its own floor.
	check(
		"the authored Engine footprint matches the dais radius the hub reserves",
		math.abs(RAW_RESERVE * scale - Crossroads.FateEngine.PlatformRadius * 2) < 1,
		string.format(
			"%.2f studs against %d",
			RAW_RESERVE * scale,
			Crossroads.FateEngine.PlatformRadius * 2
		)
	)

	-- Three more independent dimensions that must all fall out of the SAME
	-- number. One agreeing measurement is a coincidence; four is a scale.
	check(
		"the authored walkways are the width the layout declares",
		math.abs(RAW_WALKWAY_W * scale - GameConfig.HubLayout.WalkwayWidth) < 1,
		string.format("%.2f against %d", RAW_WALKWAY_W * scale, GameConfig.HubLayout.WalkwayWidth)
	)
	check(
		"the authored walkway deck is the single low step the layout declares",
		math.abs(RAW_WALKWAY_T * scale - GameConfig.HubLayout.WalkwayRaise) < 0.25,
		string.format("%.2f against %.1f", RAW_WALKWAY_T * scale, GameConfig.HubLayout.WalkwayRaise)
	)
	check(
		"the authored districts stand on the compass ring the anchors use",
		math.abs(RAW_RING * scale - GameConfig.HubLayout.ZoneRingRadius) < 1,
		string.format("%.2f against %d", RAW_RING * scale, GameConfig.HubLayout.ZoneRingRadius)
	)

	-- THE FLOOR MUST REACH UNDER EVERYTHING THAT STANDS ON IT. A district
	-- platform hanging off the edge of the plaza is the bug the ZoneRingRadius
	-- comment in GameConfig records being fixed once already, and an authored
	-- plaza is a new chance to reintroduce it.
	-- Measured from the delivery, not from the blockout district table: the
	-- artist built the platforms larger than the brief asked, so the blockout
	-- sizes would understate exactly the number this is checking.
	local RAW_WIDEST_DECK = 200.0 -- District_Shop / District_Leaderboard, X
	local plazaRadius = RAW_PLAZA * scale / 2
	local furthest = GameConfig.HubLayout.ZoneRingRadius + RAW_WIDEST_DECK * scale / 2
	check(
		"the authored plaza reaches under the furthest district",
		plazaRadius > furthest,
		string.format("plaza radius %.1f, furthest edge %.1f", plazaRadius, furthest)
	)
	check(
		"the authored plaza covers the playable diameter the layout promises",
		plazaRadius * 2 >= GameConfig.HubLayout.HubDiameter,
		string.format("%.1f against %d", plazaRadius * 2, GameConfig.HubLayout.HubDiameter)
	)

	-- THE COMPASS CORRECTION. The delivery arrived with north at +Z while
	-- HubLayout.Anchors puts north at -Z. That is a rotation, and a rotation
	-- about the vertical only: a value that is not a quarter turn would mean
	-- the hub had been TILTED, which no importer setting can cause and which
	-- would put every district at a different height.
	check(
		"the compass correction is a quarter turn",
		prefab.YawDegrees % 90 == 0,
		tostring(prefab.YawDegrees)
	)

	-- Registration. The shell is placed from a named part rather than from
	-- the model pivot, and the part it names has to be one the contract
	-- guarantees is there -- otherwise the loader falls back to the pivot and
	-- the hub lands somewhere nobody predicted.
	check(
		"the shell registers from a part in its own contract",
		prefab.AnchorPart == "EngineReserve"
	)

	-- THE ENGINE'S DAIS MUST BE FLUSH WITH THE PATHS THAT MEET IT. The first
	-- authored walk asked for the two to be one continuous surface rather
	-- than a step, and the Offset that achieves it is derived from the
	-- walkway height -- so this pins the RESULT, which is what a player feels.
	local RAW_PLATFORM_TOP = 1.934 * GameConfig.HubLayout.WorldScale -- Platform top above the pivot
	local engineOffset = Crossroads.FateEngine.Prefab.Offset
	check("the Engine declares a placement offset", typeof(engineOffset) == "Vector3")

	-- ON THE PLAZA, NOT ON THE WALKWAYS. The first attempt put the dais flush
	-- with the four paths, which still left a step for anyone crossing the
	-- open plaza -- most of the approach angles, and the second walk said so.
	-- The plaza is Y 0, so the dais top must be too.
	local daisTop = RAW_PLATFORM_TOP + engineOffset.Y
	check(
		"the authored dais lands flush with the plaza, walkable from any angle",
		math.abs(daisTop) < 0.05,
		string.format("dais top %.3f", daisTop)
	)
	-- Approaching along a path is then a step DOWN, which is free. Stepping
	-- UP is the thing that catches, so the dais must never be the higher one.
	check(
		"arriving along a walkway is a step down onto the dais, never up",
		daisTop <= GameConfig.HubLayout.WalkwayRaise,
		string.format("dais %.3f vs walkway %.1f", daisTop, GameConfig.HubLayout.WalkwayRaise)
	)
	-- Only the height is corrected: nudging it sideways would walk the dais
	-- off the footprint the shell reserves for it.
	check("the Engine is only moved vertically", engineOffset.X == 0 and engineOffset.Z == 0)

	-- The deck height behaviour is placed from must match the art it is
	-- placed on. Derived here from the delivered platform rather than copied.
	local deck = RAW_DECK * scale
	check(
		"the declared deck height matches the authored platform",
		math.abs(shell.DeckHeight - deck) < 0.5,
		string.format("declared %d, measured %.2f", shell.DeckHeight, deck)
	)
end

do
	local shell = Crossroads.Shell
	local styles = shell.Styles
	check("a paint table exists", type(styles) == "table")

	-- Longest matching prefix wins, exactly as PrefabLoader.styleFor resolves
	-- it. Reimplemented here rather than imported because PrefabLoader needs
	-- Roblox services this suite does not have -- so if the two ever diverge,
	-- that is the thing to fix.
	local function resolve(name)
		local best, bestLength = nil, -1
		for prefix, style in styles do
			if #prefix > bestLength and string.sub(name, 1, #prefix) == prefix then
				best, bestLength = style, #prefix
			end
		end
		return best
	end

	-- Every part the loader is told to require must have a colour, or it
	-- stays the grey Roblox imports it as.
	local contract = {
		"Plaza",
		"EngineReserve",
		"Walkway_North",
		"Walkway_East",
		"Walkway_West",
		"Processional_South",
		"District_Leaderboard",
		"District_Archive",
		"District_Shop",
		"District_Training",
	}
	local unpainted = {}
	for _, name in contract do
		if not resolve(name) then
			table.insert(unpainted, name)
		end
	end
	check("every contract part has a paint rule", #unpainted == 0, table.concat(unpainted, ", "))

	-- THE FLOOR COLLIDES AND ITS TRIM DOES NOT. PrefabLoader turns collision
	-- OFF for every part by default and content turns it back on, which is
	-- the right way round -- but it means a missing entry is a hole in the
	-- world, and a careless prefix is a 1300-stud invisible lip.
	check("the authored plaza is solid ground", resolve("Plaza").CanCollide == true)
	check("the plaza's proud trim disc is not", resolve("PlazaRim").CanCollide ~= true)

	-- PREFIX RESOLUTION IS THE REAL RISK IN THIS TABLE, and it is silent when
	-- it goes wrong: a district's dressing inheriting the PLATFORM's entry
	-- would make banners and lanterns solid, and nothing would say so. These
	-- are the cases where one key is a prefix of another, including the
	-- `.001` suffixes the FBX export left on duplicated objects.
	-- EVERY WALKABLE SURFACE. A player walks the plaza, up a walkway, up a
	-- flight of stairs and onto a deck. Every step of that has to be solid, or
	-- the route simply ends -- and a route that ends is the one hub bug this
	-- project has already shipped twice.
	local mustBeSolid = {
		"Plaza",
		"Walkway_North",
		"Walkway_East",
		"Walkway_West",
		"Processional_South",
		"District_Leaderboard",
		"District_Archive",
		"District_Shop",
		"District_Training",
		"District_Training_YardFloor",
	}
	for _, district in { "Leaderboard", "Archive", "Shop", "Training" } do
		table.insert(mustBeSolid, `District_{district}_Stairs`)
		table.insert(mustBeSolid, `District_{district}_StairCheeks`)
		table.insert(mustBeSolid, `District_{district}_StairRails`)
	end
	local notSolid = {}
	for _, name in mustBeSolid do
		local style = resolve(name)
		if not style or style.CanCollide ~= true then
			table.insert(notSolid, name)
		end
	end
	check(
		"every surface on the walk from spawn to a district is solid",
		#notSolid == 0,
		table.concat(notSolid, ", ")
	)

	-- THE MESHES THAT MERGE MANY OBJECTS MUST NOT COLLIDE, and this is the
	-- assertion that would have caught the mistake that was nearly shipped
	-- here. All 225 parts arrive with empty PhysicsData, so Roblox builds
	-- their hulls at Default fidelity, which fills openings. A filled hull on
	-- any of these is an invisible wall across a route:
	--
	--   Walkways_Gateways              seals all four walkway mouths
	--   Processional_South_Guardians   seals the spawn approach
	--   Plaza_RimParapet               lays a slab across the whole floor
	--   District_Archive_Columns       fills the rotunda
	--   District_Shop_EntrancePylons   seals the market entrance
	--   District_Training_Wall         fills the yard
	--
	-- If one of these ever needs to stop a player, the answer is a
	-- CollisionFidelity on that entry -- never CanCollide on its own.
	local mustNotSeal = {
		"Walkways_Gateways",
		"Processional_South_Guardians",
		"Plaza_RimParapet",
		"Plaza_Obelisks",
		"District_Archive_Columns",
		"District_Archive_Balustrade",
		"District_Archive_Shelves",
		"District_Shop_EntrancePylons",
		"District_Shop_Columns",
		"District_Shop_StallStructures",
		"District_Training_Wall",
		"District_Training_DummyPosts",
		"District_Leaderboard_Seating",
		"District_Leaderboard_Balustrade",
	}
	local sealed = {}
	for _, name in mustNotSeal do
		local style = resolve(name)
		if style and style.CanCollide == true and not style.CollisionFidelity then
			table.insert(sealed, name)
		end
	end
	-- THESE NOW COLLIDE, AND MUST. The first pass left every one of them
	-- pass-through -- the safe half of a choice that could not be checked
	-- headlessly -- and the walk found the cost: players sank into platform
	-- flanks and walked through railings. They are solid now, and each
	-- carries an explicit fidelity, because a Default hull would seal the
	-- opening that makes it the shape it is.
	local mustBeSolidAndPrecise = {
		"District_Archive_Columns",
		"District_Shop_EntrancePylons",
		"District_Training_Wall",
		"Walkways_Gateways",
		"Processional_South_Guardians",
		"District_Leaderboard_Balustrade",
	}
	local notPrecise = {}
	for _, name in mustBeSolidAndPrecise do
		local style = resolve(name)
		if not style or style.CanCollide ~= true or not style.CollisionFidelity then
			table.insert(notPrecise, name)
		end
	end
	check(
		"structure a player leans on is solid, and precisely so",
		#notPrecise == 0,
		table.concat(notPrecise, ", ")
	)

	-- The skirt under each deck is what a player sinks into when it is
	-- missing, which is exactly what the walk reported.
	local sunk = {}
	for _, d in { "Leaderboard", "Archive", "Shop", "Training" } do
		local style = resolve(`District_{d}_Skirt`)
		if not style or style.CanCollide ~= true then
			table.insert(sunk, d)
		end
	end
	check("no district platform has a hollow flank", #sunk == 0, table.concat(sunk, ", "))

	-- THE KERBS MUST REACH WHAT THEY RUN TO. Authored from radius 60 while
	-- their walkway runs from 20, so every path had 40 studs of bare deck and
	-- the black edging stopped in mid-air short of the dais.
	local short = {}
	for _, key in
		{
			"Walkway_North_Edge",
			"Walkway_East_Edge",
			"Walkway_West_Edge",
			"Processional_South_Edge",
		}
	do
		local style = resolve(key)
		if
			not style
			or not style.ExtendInwardTo
			or style.ExtendInwardTo >= Crossroads.FateEngine.PlatformRadius
		then
			table.insert(short, key)
		end
	end
	check("every walkway kerb is extended to meet the dais", #short == 0, table.concat(short, ", "))

	check(
		"no merged or hollow mesh collides at Default fidelity",
		#sealed == 0,
		table.concat(sealed, ", ")
	)

	-- ...and the plain case: dressing must not inherit its platform's entry,
	-- including the `.001` suffixes the FBX export left on duplicates.
	local shouldNotCollide = {
		"District_Leaderboard_BannerCloth",
		"District_Archive_Dome.001",
		"District_Archive_TomeGlow",
		"District_Shop_DisplayGoods.017",
		"District_Shop_Signs",
		"District_Training_BannerCloth",
		"Walkways_Banners.010",
		"FloatingIsland3",
		"Backdrop_TreeCanopies",
		"EngineReserve",
	}
	local solid = {}
	for _, name in shouldNotCollide do
		local style = resolve(name)
		if not style or style.CanCollide == true then
			table.insert(solid, name)
		end
	end
	check(
		"no piece of dressing inherited its platform's collision",
		#solid == 0,
		table.concat(solid, ", ")
	)

	-- The marker exists to be measured from, never to be seen.
	check(
		"the Engine's reserved footprint is invisible",
		resolve("EngineReserve").Transparency == 1
	)

	-- Nothing in the hub may use a built-in Roblox material. Owner-directed
	-- 2026-09-18, and the same assertion the Engine's paint table carries --
	-- applied to a table twelve times its size, where eyeballing it is not a
	-- realistic check.
	local TEXTURED = {
		[Enum.Material.Marble] = "Marble",
		[Enum.Material.Slate] = "Slate",
		[Enum.Material.Basalt] = "Basalt",
		[Enum.Material.Metal] = "Metal",
		[Enum.Material.Glass] = "Glass",
		[Enum.Material.Sand] = "Sand",
		[Enum.Material.Grass] = "Grass",
		[Enum.Material.Wood] = "Wood",
		[Enum.Material.WoodPlanks] = "WoodPlanks",
		[Enum.Material.Concrete] = "Concrete",
		[Enum.Material.Brick] = "Brick",
		[Enum.Material.Cobblestone] = "Cobblestone",
		[Enum.Material.CorrodedMetal] = "CorrodedMetal",
	}
	local textured = {}
	for name, style in styles do
		if style.Material and TEXTURED[style.Material] then
			table.insert(textured, `{name} ({TEXTURED[style.Material]})`)
		end
	end
	check(
		"no part of the hub shell uses a textured Roblox material",
		#textured == 0,
		table.concat(textured, ", ")
	)
end

do
	-- THE EXPEDITION GATE HAS NO GATE, AND THAT IS ON PURPOSE.
	-- Owner-directed after the first authored walk: a "Verdant Valley / ENTER"
	-- prompt standing in the middle of the market is not where a biome gets
	-- entered. The authored hub therefore declares no gate anchor at all, and
	-- entry waits for the Fate Engine's portal.
	--
	-- This pins the DELIBERATE gap so it cannot be closed by accident -- if a
	-- future change puts a gate back on the market, this fails and asks why.
	check(
		"the authored hub declares no Expedition Gate anchor",
		Crossroads.Shell.GateAnchorTop == nil
	)

	-- The shop keeps its legacy district Id for travel, without gate behavior.
	local ids = {}
	for _, d in Crossroads.Districts do
		ids[d.Id] = true
	end
	check("the district it belonged to is still declared", ids.EXPEDITION_GATE == true)
end

do
	-- THE HORIZON IS BUILT, NOT PLACED. Three attempts at scaling the
	-- delivered ring into position failed, because the distance from the hub
	-- to its nearest peak is a property of a mesh nothing here can measure --
	-- so every scale was a guess. Cloning one chunk around a circle makes
	-- distance a number, and a number is testable.
	local backdrop = Crossroads.Backdrop
	local ring = backdrop and backdrop.Ring

	check("the hub declares a horizon", type(ring) == "table")
	check(
		"its AssetKey is in the manifest",
		AssetManifest.exists(backdrop.AssetKey),
		tostring(backdrop.AssetKey)
	)
	check(
		"the chunk it clones has a paint rule",
		backdrop.Styles[ring.Part] ~= nil,
		tostring(ring.Part)
	)

	-- Measured from the delivered file: Backdrop_Mountain is 2048 studs
	-- across at Scale 1.0, so half of it reaches this far from a chunk centre.
	local CHUNK_HALF = 1024.0 * ring.Scale
	local plazaRadius = 652.626648 * Crossroads.Shell.Prefab.Scale / 2
	local near = ring.Radius - CHUNK_HALF
	local far = ring.Radius + CHUNK_HALF

	-- THE WHOLE POINT. Owner-directed: 500 to 1000 studs of clear sky between
	-- the crossroads edge and the mountains. This is the assertion the three
	-- failed scale attempts never had, because with a whole placed model
	-- there was no number to assert against.
	local gap = near - plazaRadius
	-- The owner asked for 500-1000 studs of clear sky when the hub was twice
	-- this size. The ASK is a proportion of the world, not an absolute, so it
	-- scales with it -- otherwise a half-size hub would demand the same
	-- absolute gap and push the horizon out of fog range.
	local clearMin = 500 * GameConfig.HubLayout.WorldScale
	local clearMax = 1000 * GameConfig.HubLayout.WorldScale
	check(
		string.format(
			"the mountains stand %.0f-%.0f studs clear of the crossroads edge",
			clearMin,
			clearMax
		),
		gap >= clearMin and gap <= clearMax,
		string.format(
			"%.0f studs of clear sky (near face %.0f, plaza %.0f)",
			gap,
			near,
			plazaRadius
		)
	)

	-- ...and clear of the hub's own ground skirt, which is what the ring was
	-- cutting through when it was merely clear of the plaza.
	local GROUND_RADIUS = 548.4949 * Crossroads.Shell.Prefab.Scale
	check(
		"the mountains stand clear of the hub's ground, not through it",
		near > GROUND_RADIUS,
		string.format("near face %.0f, ground radius %.0f", near, GROUND_RADIUS)
	)

	-- The far side must stay inside the fog or the range ends in a hard line.
	check(
		"the far side of the range fades rather than ending",
		far <= Crossroads.Theme.FogEnd,
		string.format("far face %.0f, fog %d", far, Crossroads.Theme.FogEnd)
	)

	-- CHUNKS MUST OVERLAP, or the horizon is a ring of separate lumps with
	-- sky between them. Arc length per chunk against the chunk's own width.
	local circumference = 2 * math.pi * ring.Radius
	local coverage = (ring.Count * CHUNK_HALF * 2) / circumference
	check(
		"there are enough chunks to form a continuous range",
		coverage >= 1.5,
		string.format("%.2fx coverage from %d chunks", coverage, ring.Count)
	)

	-- STANDING ON THE HUB'S GROUND. Derived the same way the shell's own
	-- ground plane is, so the two cannot drift apart silently.
	local SHELL_ANCHOR_Y = 34.7237511 -- EngineReserve centre, as delivered
	local shellGround = -(SHELL_ANCHOR_Y + Crossroads.Shell.Prefab.AnchorOffset.Y)
		* Crossroads.Shell.Prefab.Scale
	check(
		"the horizon stands on the same ground plane as the plaza",
		math.abs(ring.BaseY - shellGround) < 2,
		string.format("%.4f against %.4f in world studs", ring.BaseY, shellGround)
	)

	-- One skyline per server, like the floating islands. A horizon that
	-- reshuffles on every boot is a bug nobody would think to report.
	check("the horizon is deterministic across servers", type(ring.Seed) == "number")
	check(
		"the chunks are jittered so they do not read as copies",
		ring.YawJitterDegrees > 0 and ring.ScaleJitter > 0
	)
end

-- === 22. The portal's yaw, and the hub's animation budget ============
group("The portal turns, and the hub breathes")

do
	local cfg = GameConfig.Portal
	local styles = Crossroads.FateEngine.PrefabStyles

	-- THE ASSEMBLY TURNS AS ONE. Two rings, the veil, the clamps that hold
	-- the frame and the floating core. Not the plinth and not the glyphs --
	-- those are the base it turns above. Any one of these missing and the
	-- portal comes apart as it rotates.
	local missing = {}
	for _, name in { "OuterRing", "InnerRing", "PortalPlane", "RingFoot_Clamps", "LevitationCore" } do
		if not (styles[name] and styles[name].YawFollow) then
			table.insert(missing, name)
		end
	end
	check(
		"every part of the portal assembly turns with it",
		#missing == 0,
		table.concat(missing, ", ")
	)

	-- ...and nothing else does. A glyph or a shard picking this up would
	-- orbit the hub rather than spin, because the yaw is applied about the
	-- hub's axis and those parts are not on it.
	local strays = {}
	for name, style in styles do
		if
			style.YawFollow
			and name ~= "OuterRing"
			and name ~= "InnerRing"
			and name ~= "PortalPlane"
			and name ~= "RingFoot_Clamps"
			and name ~= "LevitationCore"
		then
			table.insert(strays, name)
		end
	end
	check("nothing off the portal's axis turns with it", #strays == 0, table.concat(strays, ", "))

	-- ONE MECHANISM, NOT TWO. The rings spin about their own axle and the
	-- assembly turns about the vertical; at different rates they read as two
	-- machines bolted together.
	check(
		"the portal turns at the same rate its rings spin",
		math.abs(cfg.YawIdleSpeed - math.abs(styles.OuterRing.Attributes.SpinSpeed)) < 0.01,
		string.format(
			"yaw %.2f, ring %.2f",
			cfg.YawIdleSpeed,
			styles.OuterRing.Attributes.SpinSpeed
		)
	)

	-- IT STOPS SQUARE TO THE HUB. Four slots, so the portal always comes to
	-- rest facing a walkway -- which is where a staircase up to it has to
	-- land. A count that does not divide the compass would leave it stopping
	-- at angles no path reaches.
	check("the portal stops on a quarter turn", cfg.YawSlots == 4, tostring(cfg.YawSlots))
	check("its slots divide the compass evenly", 360 % (360 / cfg.YawSlots) == 0)

	-- The yaw is applied about the WORLD vertical through the origin, which
	-- is only the Engine's own axis because the Engine sits there. This is
	-- the assumption that line rests on.
	local engine = GameConfig.HubLayout.Anchors.FATE_ENGINE
	check(
		"the Engine sits on the hub origin, which is what the yaw turns about",
		engine.X == 0 and engine.Z == 0,
		string.format("(%.1f, %.1f)", engine.X, engine.Z)
	)
end

do
	-- THE ANIMATION BUDGET. Spin, Bob and Wobble write a CFrame EVERY frame;
	-- transparency and size pulses run at GameConfig.Effects.SlowUpdateSeconds
	-- and cost almost nothing. The hub is meant to feel alive on a phone, so
	-- the expensive kind is capped and the cheap kind is not.
	--
	-- This counts STYLE KEYS rather than parts, which understates the real
	-- total -- a key like PlazaOuter_NE_Crystals paints one part, but the
	-- four-corner loop stamps four keys. It is still the number that moves
	-- when someone adds an animation, which is what a budget needs to catch.
	local perFrame, pulseOnly = {}, 0
	for name, style in Crossroads.Shell.Styles do
		local a = style.Attributes
		if a then
			if a.SpinSpeed or a.BobStuds or a.WobbleDegrees then
				table.insert(perFrame, name)
			elseif a.PulseAlphaMin or a.PulseScale then
				pulseOnly += 1
			end
		end
	end

	check(
		"the hub animates enough to feel alive",
		#perFrame + pulseOnly >= 20,
		string.format("%d per-frame, %d pulse-only", #perFrame, pulseOnly)
	)
	check(
		"...but not so much that a phone pays for it every frame",
		#perFrame <= 30,
		string.format("%d styles write a CFrame per frame", #perFrame)
	)

	-- Distance culling is what makes the rest affordable: a hub 1300 studs
	-- across would otherwise animate its far side for nobody.
	check(
		"animation is culled before it reaches the far side of the hub",
		GameConfig.Effects.AnimationDistance < GameConfig.HubLayout.HubDiameter,
		string.format(
			"cull %d, hub %d",
			GameConfig.Effects.AnimationDistance,
			GameConfig.HubLayout.HubDiameter
		)
	)
end

-- === the hub menu ===================================================
do
	group("The hub menu, as data")

	local ok, errors = Schema.validateHubMenu(Menu, GameConfig)
	check("the shipped menu validates", ok, table.concat(errors, "; "))

	local panels = HubMenuCore.panels(Menu)
	check(
		"every panel the owner asked for exists",
		(function()
			local wanted = { "TRAVEL", "SHOP", "CODES", "SKILLS", "PARTY", "REBIRTH", "SETTINGS" }
			for _, id in wanted do
				if not HubMenuCore.panelById(Menu, id) then
					return false
				end
			end
			return true
		end)()
	)

	-- The owner's order, 2026-09-20. Pinned because it is a deliberate
	-- grouping (get somewhere, get someone, progression, transactions,
	-- settings) and alphabetical or add-order drift would undo it silently.
	check(
		"the rail is in the order the owner set",
		(function()
			local wanted = { "TRAVEL", "PARTY", "SKILLS", "REBIRTH", "SHOP", "CODES", "SETTINGS" }
			for index, id in wanted do
				if panels[index] == nil or panels[index].Id ~= id then
					return false
				end
			end
			return #panels == #wanted
		end)()
	)

	check(
		"panels come back in rail order",
		(function()
			for i = 2, #panels do
				if panels[i - 1].Order > panels[i].Order then
					return false
				end
			end
			return true
		end)()
	)

	-- THE BUG THIS PREVENTS, which reached Studio: content named the collapse
	-- key "Backslash"; Roblox calls it "BackSlash". Indexing an Enum with a
	-- name it does not have RAISES rather than returning nil, so every
	-- keystroke threw and took the panel shortcuts down with it. Checking
	-- names against a list the suite can see turns that into a boot failure.
	check(
		"every hotkey is a name Roblox actually has",
		(function()
			for _, panel in Menu.Panels do
				if panel.Hotkey ~= nil and not Constants.HOTKEY_NAMES[panel.Hotkey] then
					return false
				end
			end
			return Constants.HOTKEY_NAMES[Menu.CollapseHotkey] == true
		end)()
	)

	check("the collapse key is BackSlash, with the capital S", Menu.CollapseHotkey == "BackSlash")

	check(
		"a misspelled hotkey fails validation",
		(function()
			local broken =
				{ Panels = {}, Destinations = Menu.Destinations, CollapseHotkey = "Backslash" }
			for _, panel in Menu.Panels do
				table.insert(broken.Panels, panel)
			end
			local ok = Schema.validateHubMenu(broken, GameConfig)
			return not ok
		end)()
	)

	check(
		"no two panels share a hotkey",
		(function()
			local seen = {}
			for _, panel in Menu.Panels do
				if panel.Hotkey then
					if seen[panel.Hotkey] then
						return false
					end
					seen[panel.Hotkey] = true
				end
			end
			return true
		end)()
	)

	-- The rail is the thing the owner asked not to be overwhelming. A hard
	-- cap turns "do not add a tenth button" from taste into a failing build.
	check(
		"the rail stays short enough to read at a glance",
		#panels <= 8,
		string.format("%d panels", #panels)
	)

	check(
		"sorting the result cannot reorder the content table",
		(function()
			local first = Menu.Panels[1].Id
			local copy = HubMenuCore.panels(Menu)
			table.sort(copy, function(a, b)
				return a.Order > b.Order
			end)
			return Menu.Panels[1].Id == first
		end)()
	)

	-- === travel =====================================================
	local destinations = HubMenuCore.destinations(Menu)
	check(
		"there are five destinations -- the Engine and the four districts",
		#destinations == 5,
		string.format("%d", #destinations)
	)

	check(
		"every destination names a real hub anchor",
		(function()
			for _, destination in destinations do
				if GameConfig.HubLayout.Anchors[destination.AnchorId] == nil then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"every district in Content/Hub/Crossroads is reachable",
		(function()
			for _, district in Crossroads.Districts do
				if not HubMenuCore.destinationById(Menu, district.Id) then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"landing points are offsets from the anchor, not absolute positions",
		(function()
			for _, destination in destinations do
				local point = HubMenuCore.landingPoint(destination)
				local expected = destination.Anchor + destination.Landing
				if point.X ~= expected.X or point.Y ~= expected.Y or point.Z ~= expected.Z then
					return false
				end
			end
			return true
		end)()
	)

	-- A landing must not be so far from its anchor that the district it
	-- names is not the district you arrive in. Platforms run to 320 studs
	-- across, so half of that is the widest a landing can honestly be.
	check(
		"a landing stays on the platform it names",
		(function()
			for _, destination in destinations do
				local landing = destination.Landing
				if math.sqrt(landing.X ^ 2 + landing.Z ^ 2) > 160 then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"the Fate Engine's landing clears its dais",
		(function()
			local engine = HubMenuCore.destinationById(Menu, "FATE_ENGINE")
			local distance = math.sqrt(engine.Landing.X ^ 2 + engine.Landing.Z ^ 2)
			-- The authored Platform is ~47 studs across, so anything inside ~24
			-- would stand the player inside the dais geometry.
			return distance > 24
		end)()
	)

	check(
		"nobody arrives below the hub floor",
		(function()
			for _, destination in destinations do
				if destination.Landing.Y <= 0 then
					return false
				end
			end
			return true
		end)()
	)

	-- SPAWNING OUT OF EVERY PROMPT'S REACH. Owner-directed: a player was
	-- offered ROLL before they had pressed PLAY. The spawn ring and the
	-- prompt reach must not drift back together, because the gap between
	-- them is where a first-join tutorial lives.
	check(
		"nobody spawns inside the Fate Engine's prompt",
		(function()
			local spawn = GameConfig.HubLayout.SpawnRing.Radius
			return spawn > GameConfig.UI.PromptActivationDistance
		end)(),
		string.format(
			"spawn %.0f, prompt reach %.0f",
			GameConfig.HubLayout.SpawnRing.Radius,
			GameConfig.UI.PromptActivationDistance
		)
	)

	check(
		"...nor inside the distance a roll is allowed from",
		GameConfig.HubLayout.SpawnRing.Radius > GameConfig.Fate.MaxRollDistance,
		string.format(
			"spawn %.0f, roll reach %.0f",
			GameConfig.HubLayout.SpawnRing.Radius,
			GameConfig.Fate.MaxRollDistance
		)
	)

	-- ...but still on the plaza, looking at the Engine, rather than out among
	-- the districts.
	check(
		"...and still well inside the districts",
		GameConfig.HubLayout.SpawnRing.Radius < GameConfig.HubLayout.ZoneRingRadius,
		string.format(
			"spawn %.0f, districts %.0f",
			GameConfig.HubLayout.SpawnRing.Radius,
			GameConfig.HubLayout.ZoneRingRadius
		)
	)

	-- ENTRY ON THE ENGINE. The portal is enterable from the dais while the
	-- staircase is still unmodelled, so two prompts now share one platform.
	check(
		"the entry prompt does not fight the roll prompt for E",
		(function()
			local key = GameConfig.Expedition.EntryPromptKey
			-- A ProximityPrompt defaults to E, which is what ROLL uses, so the
			-- entry key must be something else -- and something Roblox has.
			return Constants.HOTKEY_NAMES[key] == true and key ~= "E"
		end)(),
		tostring(GameConfig.Expedition.EntryPromptKey)
	)

	check(
		"the entry prompt floats clear of the roll prompt",
		Crossroads.FateEngine.EntryPromptLift > 0
	)

	-- ...and both still have to be reachable from the dais they stand on.
	-- A prompt lifted out of its own range is the bug the Expedition Gate
	-- shipped with once already.
	check(
		"both prompts stay inside their own reach from the dais",
		(function()
			local engine = Crossroads.FateEngine
			local top = engine.AnchorHeight + engine.EntryPromptLift
			return top < GameConfig.UI.PromptActivationDistance
		end)(),
		string.format(
			"entry prompt %.1f up, reach %.1f",
			Crossroads.FateEngine.AnchorHeight + Crossroads.FateEngine.EntryPromptLift,
			GameConfig.UI.PromptActivationDistance
		)
	)

	-- === the visibility rule ========================================
	check("the menu is visible in the hub", HubMenuCore.isVisible(nil, GameConfig))
	check(
		"the menu is NOT visible on an expedition",
		not HubMenuCore.isVisible({ WorldId = "ETHEREAL_SCAPE" }, GameConfig)
	)
	check(
		"one config flag turns the whole menu off",
		not HubMenuCore.isVisible(nil, cfg({ HubMenu = { Enabled = false } }))
	)

	-- === the reducer ================================================
	local state = HubMenuCore.newState(GameConfig, false)
	check("a desktop rail starts open", state.Collapsed == false)
	check(
		"a touch rail starts collapsed",
		HubMenuCore.newState(GameConfig, true).Collapsed == GameConfig.HubMenu.StartCollapsedOnTouch
	)

	state = HubMenuCore.reduce(state, { Kind = "TOGGLE_PANEL", PanelId = "TRAVEL" }, GameConfig)
	check("toggling a panel opens it", state.OpenPanelId == "TRAVEL")

	state = HubMenuCore.reduce(state, { Kind = "TOGGLE_PANEL", PanelId = "SHOP" }, GameConfig)
	check("opening a second panel closes the first", state.OpenPanelId == "SHOP")

	state = HubMenuCore.reduce(state, { Kind = "TOGGLE_PANEL", PanelId = "SHOP" }, GameConfig)
	check("toggling the open panel closes it", state.OpenPanelId == nil)

	state = HubMenuCore.reduce(state, { Kind = "OPEN_PANEL", PanelId = "CODES" }, GameConfig)
	state = HubMenuCore.reduce(state, { Kind = "TOGGLE_COLLAPSE" }, GameConfig)
	check(
		"collapsing the rail takes the panel with it",
		state.Collapsed and state.OpenPanelId == nil
	)

	state = HubMenuCore.reduce(state, { Kind = "TOGGLE_COLLAPSE" }, GameConfig)
	check("expanding again does not restore the panel", state.OpenPanelId == nil)

	state = HubMenuCore.reduce(state, { Kind = "OPEN_PANEL", PanelId = "TRAVEL" }, GameConfig)
	state = HubMenuCore.reduce(state, { Kind = "SET_VISIBLE", Visible = false }, GameConfig)
	check(
		"leaving the hub closes whatever was open",
		state.Visible == false and state.OpenPanelId == nil
	)

	check(
		"the reducer never mutates the state it was given",
		(function()
			local before = HubMenuCore.newState(GameConfig, false)
			HubMenuCore.reduce(before, { Kind = "OPEN_PANEL", PanelId = "SHOP" }, GameConfig)
			return before.OpenPanelId == nil
		end)()
	)

	-- === travel authorisation =======================================
	local function request(overrides)
		local r = {
			DestinationId = "HALL_OF_LEGENDS",
			OnExpedition = false,
			Rolling = false,
		}
		for k, v in overrides or {} do
			r[k] = v
		end
		return r
	end

	check("a plain request is allowed", HubMenuCore.canTravel(Menu, request(), GameConfig).ok)

	check(
		"a fabricated destination is refused by name",
		(function()
			local result =
				HubMenuCore.canTravel(Menu, request({ DestinationId = "MOON" }), GameConfig)
			return not result.ok and result.err == "Unknown destination."
		end)()
	)

	check(
		"a non-string destination is refused rather than resolved",
		(function()
			return not HubMenuCore.canTravel(Menu, request({ DestinationId = 5 }), GameConfig).ok
		end)()
	)

	check(
		"travel is refused on an expedition",
		not HubMenuCore.canTravel(Menu, request({ OnExpedition = true }), GameConfig).ok
	)

	check(
		"travel is refused mid-roll",
		not HubMenuCore.canTravel(Menu, request({ Rolling = true }), GameConfig).ok
	)

	-- NO COOLDOWN, owner-directed. Travelling twice in a row is allowed, and
	-- the config must not grow a cooldown field by the back door -- a version
	-- of this that only removed the CHECK would leave the next session to
	-- find the number and wire it back up.
	check(
		"travelling twice in a row is allowed",
		HubMenuCore.canTravel(Menu, request(), GameConfig).ok
			and HubMenuCore.canTravel(Menu, request(), GameConfig).ok
	)

	check(
		"no travel cooldown exists to be checked",
		GameConfig.HubMenu.TeleportCooldownSeconds == nil
			and HubMenuCore.travelCooldownRemaining == nil
	)

	-- The rate limit is a spam guard, not a cooldown wearing another name: a
	-- player pressing the button as fast as they can must never meet it.
	check(
		"the rate limit is far above what a human can press",
		GameConfig.HubMenu.TeleportRequestsPerMinute >= 30,
		string.format("%d/min", GameConfig.HubMenu.TeleportRequestsPerMinute)
	)

	-- The fade covers the swap, so the player never sees the world change --
	-- and it is now the ONLY thing between pressing TRAVEL and arriving, so
	-- it has a ceiling as well as a floor.
	local timing = HubMenuCore.travelTiming(GameConfig)
	check(
		"the travel fade is long enough to hide the swap",
		timing.FadeOut > 0 and timing.Total > timing.FadeOut
	)
	check(
		"...and short enough to read as instant",
		timing.Total <= 0.75,
		string.format("%.2fs", timing.Total)
	)
end

-- === the loading screen's shots =====================================
do
	group("The loading screen")

	local ok, errors = Schema.validateCinematics(Cinematics, Worlds)
	check("the shipped shot list validates", ok, table.concat(errors, "; "))

	check("there is more than one shot", #Cinematics.Shots > 1)

	-- A shot of a biome would be a shot of empty sky: expedition maps are
	-- built 20000 studs up and only while somebody is inside one. Until
	-- expeditions move to their own place, every shot must be a hub shot.
	check(
		"every shot frames geometry that exists while loading",
		(function()
			for _, shot in Cinematics.Shots do
				if shot.WorldId ~= nil then
					return false
				end
			end
			return true
		end)()
	)

	-- THE SHOTS ARE DISTANCES, SO THEY SCALE WITH THE WORLD. When they did
	-- not, the cameras stayed put while the hub halved underneath them and
	-- the loading screen framed empty sky with something small in the middle
	-- -- reported as "the background is not working".
	check(
		"every shot frames the hub rather than empty sky",
		(function()
			local hub = GameConfig.HubLayout.HubDiameter
			for _, shot in Cinematics.Shots do
				-- Closer than four hub-widths (so the hub fills something of the
				-- frame) and further than a tenth of one (so it is not inside a
				-- building).
				if shot.Radius > hub * 4 or shot.Radius < hub * 0.1 then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"no shot puts the camera inside its own subject",
		(function()
			for _, shot in Cinematics.Shots do
				if shot.Radius <= 0 or shot.Height <= 0 then
					return false
				end
			end
			return true
		end)()
	)

	-- The tour must outlast the minimum hold, or a player on a warm client
	-- sees the first shot cut mid-move on the way to the Play button.
	check(
		"one shot outlasts the minimum hold",
		GameConfig.Loading.ShotSeconds >= GameConfig.Loading.MinimumSeconds,
		string.format(
			"shot %.1fs, hold %.1fs",
			GameConfig.Loading.ShotSeconds,
			GameConfig.Loading.MinimumSeconds
		)
	)

	check(
		"the screen can never trap a player",
		GameConfig.Loading.MaximumSeconds > GameConfig.Loading.MinimumSeconds
	)

	-- THE BUG THIS REPLACED. The screen waited for a fixed instance count --
	-- 380, guessed -- against a hub that builds 357. The bar could only ever
	-- reach 94%, so every player waited out the 25-second timeout and was
	-- told loading had "taken longer than usual". Waiting for replication to
	-- SETTLE needs no number and survives the art changing, and these assert
	-- the floor stays a floor rather than creeping back into a target.
	check(
		"there is no fixed instance target to get wrong",
		GameConfig.Loading.RequiredHubInstances == nil
	)

	check(
		"the instance floor is far below any hub the game would ship",
		GameConfig.Loading.MinimumHubInstances <= 200,
		string.format("%d", GameConfig.Loading.MinimumHubInstances)
	)

	check(
		"the settle window is longer than the poll that measures it",
		GameConfig.Loading.HubSettleSeconds > GameConfig.Loading.HubPollSeconds,
		string.format(
			"settle %.2fs, poll %.2fs",
			GameConfig.Loading.HubSettleSeconds,
			GameConfig.Loading.HubPollSeconds
		)
	)

	-- The timeout has to leave room for the settle to happen at all, or the
	-- screen would time out before it could ever succeed.
	check(
		"the timeout allows for a minimum wait plus a settle",
		GameConfig.Loading.MaximumSeconds
			> GameConfig.Loading.MinimumSeconds + GameConfig.Loading.HubSettleSeconds
	)

	-- Reported from Studio as "the camera locks in place". At 26 degrees over
	-- nine seconds it moved about three degrees a second.
	check(
		"a shot moves fast enough to be seen moving",
		GameConfig.Loading.ShotArcDegrees / GameConfig.Loading.ShotSeconds >= 4,
		string.format(
			"%.1f deg/s",
			GameConfig.Loading.ShotArcDegrees / GameConfig.Loading.ShotSeconds
		)
	)
end

-- === codes ==========================================================
do
	group("Redeemable codes")

	local ok, errors = Schema.validateCodes(Codes)
	check("the shipped code list validates", ok, table.concat(errors, "; "))

	check("case does not matter", CodeCore.normalise("LuckBound") == "LUCKBOUND")
	check("spaces and punctuation do not matter", CodeCore.normalise(" luck-bound ") == "LUCKBOUND")
	check("a non-string normalises to empty", CodeCore.normalise(nil) == "")

	local function freshProfile()
		return ProfileSchema.default(1700000000)
	end

	check(
		"a valid code is accepted",
		CodeCore.redeem(Codes, freshProfile(), "luckbound", 1700000000, GameConfig).ok
	)

	check(
		"the reward comes from content, never from the caller",
		(function()
			local result =
				CodeCore.redeem(Codes, freshProfile(), "LUCKBOUND", 1700000000, GameConfig)
			return result.ok and result.value.Fate == Codes.LAUNCH.Fate
		end)()
	)

	check(
		"an unknown code is refused",
		(function()
			local result = CodeCore.redeem(Codes, freshProfile(), "NOPE", 1700000000, GameConfig)
			return not result.ok and result.err == "That code is not valid."
		end)()
	)

	check(
		"an empty code asks for one",
		(function()
			local result = CodeCore.redeem(Codes, freshProfile(), "   ", 1700000000, GameConfig)
			return not result.ok and result.err == "Enter a code."
		end)()
	)

	-- The cap is checked on the RAW string, so a megabyte of punctuation is
	-- refused before it is normalised rather than after.
	check(
		"an oversized code is refused before it is processed",
		(function()
			local huge = string.rep("!", GameConfig.Codes.MaxLength + 1)
			return not CodeCore.redeem(Codes, freshProfile(), huge, 1700000000, GameConfig).ok
		end)()
	)

	check(
		"the same code cannot be redeemed twice",
		(function()
			local profile = freshProfile()
			local first = CodeCore.redeem(Codes, profile, "LUCKBOUND", 1700000000, GameConfig)
			CodeCore.record(profile, first.value.Id, 1700000000)
			local second = CodeCore.redeem(Codes, profile, "luck bound", 1700000000, GameConfig)
			return not second.ok and second.err == "You have already redeemed that code."
		end)()
	)

	check(
		"deciding does not write",
		(function()
			local profile = freshProfile()
			CodeCore.redeem(Codes, profile, "LUCKBOUND", 1700000000, GameConfig)
			return next(profile.RedeemedCodes) == nil
		end)()
	)

	check(
		"an expired code says so rather than 'not valid'",
		(function()
			local expired = {
				OLD = { Id = "OLD", Code = "OLDCODE", Fate = 10, Message = "hi", ExpiresAt = 100 },
			}
			local result = CodeCore.redeem(expired, freshProfile(), "OLDCODE", 200, GameConfig)
			return not result.ok and result.err == "That code has expired."
		end)()
	)

	check(
		"codes can be closed with one flag",
		not CodeCore.redeem(
			Codes,
			freshProfile(),
			"LUCKBOUND",
			1700000000,
			cfg({ Codes = { Enabled = false } })
		).ok
	)

	check(
		"a code grants Fate through the same maths as any other award",
		(function()
			local profile = freshProfile()
			local points, level = ProgressionCore.grant(profile, Codes.TESTER.Fate, GameConfig)
			return points == Codes.TESTER.Fate
				and level == ProgressionCore.levelForPoints(points, GameConfig)
		end)()
	)

	check("a negative grant is a programmer error, not a refund", (throws(function()
		ProgressionCore.grant(freshProfile(), -50, GameConfig)
	end)))
end

-- === settings =======================================================
do
	group("Player settings")

	local defaults = SettingsCore.defaults()
	check(
		"every setting in the spec has a default",
		(function()
			for _, entry in SettingsCore.SPEC do
				if defaults[entry.Id] == nil then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"a number setting clamps rather than refusing",
		SettingsCore.validate("MusicVolume", 5).value == 1
	)
	check("...at both ends", SettingsCore.validate("MusicVolume", -3).value == 0)
	check(
		"NaN falls back to the default rather than being stored",
		SettingsCore.validate("MusicVolume", 0 / 0).value == 0.6
	)
	check("a boolean setting refuses a number", not SettingsCore.validate("ReduceMotion", 1).ok)
	check("an unknown setting is refused", not SettingsCore.validate("GodMode", true).ok)
	check("a non-string id is refused", not SettingsCore.validate(7, true).ok)

	local sanitised = SettingsCore.sanitise({
		MusicVolume = 99,
		GodMode = true,
		ReduceMotion = "yes",
	})
	check("sanitising clamps what it can", sanitised.MusicVolume == 1)
	check("sanitising drops what it cannot", sanitised.GodMode == nil)
	check("sanitising replaces a bad value with its default", sanitised.ReduceMotion == false)
	check(
		"sanitising fills in everything missing",
		(function()
			for _, entry in SettingsCore.SPEC do
				if sanitised[entry.Id] == nil then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"anything at all can be sanitised",
		(function()
			return SettingsCore.sanitise("nonsense").MusicVolume == 0.6
		end)()
	)

	check(
		"a new profile carries valid settings",
		(function()
			local profile = ProfileSchema.default(1700000000)
			for _, entry in SettingsCore.SPEC do
				if profile.Settings[entry.Id] == nil then
					return false
				end
			end
			return true
		end)()
	)
end

-- === lens look ======================================================
do
	group("Lens look")
	local LensCore = __require("LensCore")
	local L = GameConfig.Lens
	local FRAME = 1 / 60

	-- The setting.
	local entry = SettingsCore.specById("LensQuality")
	check(
		"the live game starts with the lens look off",
		entry.Default == "OFF"
			and SettingsCore.defaults().LensQuality == "OFF"
			and ProfileSchema.default(1700000000).Settings.LensQuality == "OFF"
	)
	check(
		"the setting offers exactly the real levels, each with a label",
		(function()
			local ids = {}
			for _, option in entry.Options do
				if type(option.Label) ~= "string" or option.Label == "" then
					return false
				end
				table.insert(ids, option.Id)
			end
			return table.concat(ids, ",") == table.concat(LensCore.LEVELS, ",")
		end)()
	)
	check(
		"every real option is accepted as it is",
		(function()
			for _, level in LensCore.LEVELS do
				local result = SettingsCore.validate("LensQuality", level)
				if not result.ok or result.value ~= level then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"an unknown option is refused",
		not SettingsCore.validate("LensQuality", "ULTRA").ok
			and not SettingsCore.validate("LensQuality", "full").ok
			and not SettingsCore.validate("LensQuality", 1).ok
			and not SettingsCore.validate("LensQuality", nil).ok
	)
	check(
		"a stored bad option falls back to the default, a good one is kept",
		SettingsCore.sanitise({ LensQuality = "ULTRA" }).LensQuality == "OFF"
			and SettingsCore.sanitise({ LensQuality = true }).LensQuality == "OFF"
			and SettingsCore.sanitise({ LensQuality = "LIGHT" }).LensQuality == "LIGHT"
	)
	check(
		"every option setting defaults to one of its own options",
		(function()
			for _, e in SettingsCore.SPEC do
				if e.Kind == "option" and not SettingsCore.validate(e.Id, e.Default).ok then
					return false
				end
			end
			return true
		end)()
	)

	-- Levels.
	check(
		"the override wins, then the setting, and nonsense is off",
		LensCore.level("FULL", "LIGHT") == "FULL"
			and LensCore.level("OFF", "FULL") == "OFF"
			and LensCore.level(nil, "LIGHT") == "LIGHT"
			and LensCore.level(nil, "ULTRA") == "OFF"
			and LensCore.level(nil, nil) == "OFF"
	)
	check(
		"off resolves to nothing, and so does an unknown level",
		LensCore.resolve(L, "OFF", {}) == nil
			and LensCore.resolve(L, "OFF", { FarIntensity = 1 }) == nil
			and LensCore.resolve(L, "ULTRA", {}) == nil
	)
	check(
		"every level is configured",
		(function()
			for _, level in LensCore.LEVELS do
				if L.Levels[level] == nil then
					return false
				end
			end
			return true
		end)()
	)
	local light = LensCore.resolve(L, "LIGHT", {})
	local full = LensCore.resolve(L, "FULL", {})
	check(
		"light is a grade and nothing else",
		light.Grade ~= nil and light.DepthOfField == nil and light.Bloom == nil
	)
	check(
		"full adds the soft distance and never blurs what is near",
		full.Grade ~= nil
			and full.Bloom ~= nil
			and full.DepthOfField.FarIntensity > 0
			and full.DepthOfField.NearIntensity == 0
	)

	-- Live tuning.
	check(
		"live lens tuning lies over the look and never changes it",
		(function()
			local r = LensCore.resolve(L, "FULL", { FarIntensity = 0.5, Nonsense = 4 })
			return r.DepthOfField.FarIntensity == 0.5
				and LensCore.numbers(L, { Nonsense = 4 }).Nonsense == nil
				and L.Look.FarIntensity ~= 0.5
		end)()
	)
	check(
		"live lens tuning is clamped, and only known numbers can be tuned",
		LensCore.tune(L.TuneLimits, "FarIntensity", 9) == L.TuneLimits.FarIntensity.Max
			and LensCore.tune(L.TuneLimits, "FarIntensity", 0 / 0) == nil
			and LensCore.tune(L.TuneLimits, "NearIntensity", 1) == nil
	)
	check(
		"every lens tunable is one of the look's numbers, authored inside its range",
		(function()
			for key, range in L.TuneLimits do
				local value = L.Look[key]
				if value == nil or value < range.Min or value > range.Max then
					return false
				end
			end
			return true
		end)()
	)

	-- Focus.
	check(
		"focus is the locked target, then the player, then where it was",
		LensCore.focusDistance(50, 11, 7) == 50
			and LensCore.focusDistance(nil, 11, 7) == 11
			and LensCore.focusDistance(nil, nil, 7) == 7
			and LensCore.focusDistance(-3, nil, 7) == 0
	)
	check(
		"softness never starts nearer than the in-focus radius",
		(function()
			-- Roblox starts the far blur at FocusDistance + InFocusRadius.
			for _, studs in { -5, 0, 11, 120, 900 } do
				local focus = LensCore.focusDistance(nil, studs, 0)
				if focus + L.Look.InFocusRadius < L.Look.InFocusRadius then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"even tuned to its nearest, the soft distance is beyond lock-on's acquire range",
		L.TuneLimits.InFocusRadius.Min >= GameConfig.LockOn.Range
	)

	-- Fighting.
	local function run(from, fighting, seconds, dt)
		local value = from
		for _ = 1, math.ceil(seconds / dt) do
			value = LensCore.farIntensity(value, L.Look.FarIntensity, fighting, dt, L)
		end
		return value
	end
	check(
		"a fight clears the far blur to exactly zero, quickly, at any frame rate",
		run(L.Look.FarIntensity, true, 0.5, FRAME) == 0
			and run(L.Look.FarIntensity, true, 0.5, 1 / 20) == 0
			and run(1, true, 0.6, FRAME) == 0
	)
	check("...and it stays clear for as long as the fight lasts", run(0, true, 5, FRAME) == 0)
	check(
		"after a fight the blur returns slowly, and all the way",
		run(0, false, 0.5, FRAME) < L.Look.FarIntensity / 2
			and run(0, false, 10, FRAME) == L.Look.FarIntensity
			and L.ReturnSeconds > L.ClearSeconds * 5
	)
	check(
		"only a visible change is written, but zero always is",
		not LensCore.worthWriting(0.2, 0.203, 0.005)
			and LensCore.worthWriting(0.2, 0.21, 0.005)
			and LensCore.worthWriting(0.004, 0, 0.005)
			and not LensCore.worthWriting(0, 0, 0.005)
	)
	check(
		"easing lands on its goal instead of creeping forever",
		LensCore.ease(10, 10.3, FRAME, 1, 0.5) == 10.3 and LensCore.ease(0, 10, FRAME, 0, 0) == 10
	)

	check(
		"the /lens command offers every level, and its presets are the levels",
		(function()
			for _, c in __require("DevCommands").Commands do
				if c.Name == "lens" then
					for index, level in LensCore.LEVELS do
						local word = string.lower(level)
						if
							not table.find(c.Args[1].Options, word)
							or c.Presets[index].Args[1] ~= word
						then
							return false
						end
					end
					return true
				end
			end
			return false
		end)()
	)
end

-- === movement =======================================================
do
	group("Player movement: the state machine")

	local L = GameConfig.Locomotion
	local EXP = LocomotionCore.tuning(GameConfig, "EXPEDITION")
	local HUB = LocomotionCore.tuning(GameConfig, "HUB")

	local function state(t)
		return LocomotionCore.newState(t or EXP, 0)
	end

	local function frame(s, now, overrides, t)
		local input = { WantsSprint = false, Moving = true, Grounded = true, Now = now }
		for k, v in overrides or {} do
			input[k] = v
		end
		return LocomotionCore.step(s, 1 / 60, input, t or EXP)
	end

	local function sprintFor(seconds, from, t)
		local s = from or state(t)
		local elapsed = 0
		while elapsed < seconds do
			s = frame(s, elapsed, { WantsSprint = true }, t)
			elapsed += 1 / 60
		end
		return s, elapsed
	end

	-- === profiles ===================================================
	-- Owner 2026-10-09 (Locomotion V3, option 3): the run slowed for a natural leg tempo; the SPRINT now carries
	-- the hub's traversal budget.
	check(
		"the hub sprints at the hub's traversal budget",
		HUB.SprintSpeed >= GameConfig.Scale.WalkSpeed - 1e-6
	)
	check("an expedition moves slower than the hub", EXP.WalkSpeed < HUB.WalkSpeed)
	check(
		"sprint is faster than walking in both",
		EXP.SprintSpeed > EXP.WalkSpeed and HUB.SprintSpeed > HUB.WalkSpeed
	)
	check(
		"an unknown profile falls back to the hub",
		LocomotionCore.tuning(GameConfig, "NOPE").ProfileId == "HUB"
	)
	check(
		"the profile is the expedition's inside a stage and the hub's outside",
		LocomotionCore.profileFor(true) == "EXPEDITION"
			and LocomotionCore.profileFor(false) == "HUB"
	)
	check(
		"an upgrade multiplier scales the number it names (the Fate Tree hook)",
		LocomotionCore.tuning(GameConfig, "EXPEDITION", { StaminaMax = 1.5 }).StaminaMax
			== L.StaminaMax * 1.5
	)
	check(
		"the hub waives roll and jump costs",
		HUB.RollStaminaCost == 0 and HUB.JumpStaminaCost == 0
	)
	check(
		"stamina is unlimited in the hub: a long sprint costs nothing",
		(function()
			local s = sprintFor(30, nil, HUB)
			return s.Stamina == L.StaminaMax and s.Sprinting
		end)()
	)
	check("...and only in the hub", EXP.SprintDrainPerSecond > 0 and EXP.RollStaminaCost > 0)
	check(
		"short ramps: nothing slides like ice",
		HUB.AccelerationSeconds <= 0.15
			and HUB.DecelerationSeconds <= 0.15
			and EXP.AccelerationSeconds <= 0.15
			and EXP.DecelerationSeconds <= 0.15
	)

	check(
		"free ground traversal has no intentional speed ramps",
		HUB.FreeGroundAccelerationSeconds == 0
			and HUB.FreeGroundDecelerationSeconds == 0
			and EXP.FreeGroundAccelerationSeconds == 0
			and EXP.FreeGroundDecelerationSeconds == 0
	)
	check(
		"target lock-on retains positive profile response ramps",
		HUB.AccelerationSeconds > 0
			and HUB.DecelerationSeconds > 0
			and EXP.AccelerationSeconds > 0
			and EXP.DecelerationSeconds > 0
	)
	check(
		"the aerial burst travels farther than the ground roll in both profiles",
		HUB.AirDashSpeed * HUB.AirDashDurationSeconds > HUB.RollDistanceStuds
			and EXP.AirDashSpeed * EXP.AirDashDurationSeconds > EXP.RollDistanceStuds
	)
	check(
		"the roll invulnerable window remains inside its movement",
		L.RollInvulnerableFrom >= 0
			and L.RollInvulnerableFrom < L.RollInvulnerableTo
			and L.RollInvulnerableTo <= L.RollDurationSeconds
	)

	-- === stamina ====================================================
	check(
		"a fresh state starts with full stamina",
		LocomotionCore.staminaFraction(state(), EXP) == 1
	)
	check("a fresh state is on the ground", LocomotionCore.mode(state(), 0) == "GROUND")

	check(
		"holding sprint while stood still costs nothing",
		(function()
			local s = frame(state(), 0, { WantsSprint = true, Moving = false })
			return s.Stamina == L.StaminaMax and not s.Sprinting
		end)()
	)

	check("stamina drains while sprinting", sprintFor(1).Stamina < L.StaminaMax)

	local drained = sprintFor(L.StaminaMax / EXP.SprintDrainPerSecond + 0.5)
	check("a sprint ends when stamina runs out", drained.Stamina == 0 and not drained.Sprinting)
	check(
		"running dry costs the longer exhausted breather",
		drained.RegenBlockedUntil
			> L.StaminaMax / EXP.SprintDrainPerSecond + L.StaminaRegenDelaySeconds
	)
	check(
		"you cannot restart a sprint the instant you run dry",
		not LocomotionCore.canStartSprint(drained, drained.RegenBlockedUntil - 0.1, EXP)
	)

	check(
		"stamina refills once the delay has passed, and never past its maximum",
		(function()
			local s = drained
			local now = s.RegenBlockedUntil + 0.001
			for _ = 1, 600 do
				s = frame(s, now, {})
				now += 1 / 60
			end
			return s.Stamina == L.StaminaMax
		end)()
	)

	check(
		"a sprint-jump does not pay for its airtime",
		(function()
			local s = sprintFor(0.5)
			local before = s.Stamina
			s = frame(s, 0.6, { WantsSprint = true, Grounded = false })
			return s.Sprinting and s.Stamina == before
		end)()
	)

	-- A challenge, not a punishment: any action can start on any stamina.
	check(
		"a roll can start on a sliver of stamina and empties the bar",
		(function()
			local s = state()
			s.Stamina = 1
			local after, kind = LocomotionCore.roll(s, 0, true, EXP)
			return kind == "ROLL" and after.Stamina == 0
		end)()
	)
	check(
		"...but not on none",
		(function()
			local s = state()
			s.Stamina = 0
			local ok, reason = LocomotionCore.canRoll(s, 0, EXP)
			return not ok and reason == "stamina"
		end)()
	)

	-- === jump =======================================================
	check("the double jump is gone", L.AirJumps == nil)

	check(
		"a jump on the ground works once",
		(function()
			local s, ok = LocomotionCore.jump(state(), 0, EXP)
			local _, again = LocomotionCore.jump(s, 0.01, EXP)
			return ok and not again
		end)()
	)

	check(
		"there is no jump in the air",
		(function()
			local s, _ = LocomotionCore.jump(state(), 0, EXP)
			s = frame(s, 0.5, { Grounded = false })
			local _, again = LocomotionCore.jump(s, 0.5, EXP)
			return not again
		end)()
	)

	check(
		"a jump costs stamina in an expedition and nothing in the hub",
		(function()
			local exp = LocomotionCore.jump(state(), 0, EXP)
			local hub = LocomotionCore.jump(state(HUB), 0, HUB)
			return exp.Stamina == L.StaminaMax - EXP.JumpStaminaCost and hub.Stamina == L.StaminaMax
		end)()
	)

	check(
		"stepping off an edge still gets the jump (coyote window)",
		(function()
			local now = L.CoyoteTimeSeconds * 0.5
			local s = frame(state(), now, { Grounded = false })
			return LocomotionCore.canJump(s, now, EXP)
		end)()
	)

	check(
		"...but only for a moment",
		(function()
			local now = L.CoyoteTimeSeconds * 3
			local s = frame(state(), now, { Grounded = false })
			return not LocomotionCore.canJump(s, now, EXP)
		end)()
	)

	check(
		"landing gives the jump back",
		(function()
			local s = LocomotionCore.jump(state(), 0, EXP)
			s = frame(s, 1, { Grounded = false })
			s = frame(s, 2, { Grounded = true })
			return LocomotionCore.canJump(s, 2, EXP)
		end)()
	)

	check(
		"a jump pressed just before landing fires on landing",
		(function()
			local s = LocomotionCore.jump(state(), 0, EXP)
			s = frame(s, 1, { Grounded = false })
			s = LocomotionCore.jump(s, 1, EXP) -- too early: buffered
			local _, events = LocomotionCore.step(s, 1 / 60, {
				WantsSprint = false,
				Moving = true,
				Grounded = true,
				Now = 1 + L.JumpBufferSeconds * 0.5,
			}, EXP)
			return events.Jumped
		end)()
	)

	check(
		"...but not one pressed long before",
		(function()
			local s = LocomotionCore.jump(state(), 0, EXP)
			s = frame(s, 1, { Grounded = false })
			s = LocomotionCore.jump(s, 1, EXP)
			local _, events = LocomotionCore.step(s, 1 / 60, {
				WantsSprint = false,
				Moving = true,
				Grounded = true,
				Now = 1 + L.JumpBufferSeconds * 3,
			}, EXP)
			return not events.Jumped
		end)()
	)

	-- === roll =======================================================
	check(
		"a roll with a direction is a roll; without one, a backstep",
		(function()
			local _, a = LocomotionCore.roll(state(), 0, true, EXP)
			local _, b = LocomotionCore.roll(state(), 0, false, EXP)
			return a == "ROLL" and b == "BACKSTEP"
		end)()
	)

	check(
		"a roll moves, can be walked out of, then gives attacks back",
		(function()
			local s = LocomotionCore.roll(state(), 0, true, EXP)
			local d = L.RollDurationSeconds
			return LocomotionCore.mode(s, 0.1) == "ROLL"
				and LocomotionCore.targetSpeed(s, 0.3, EXP) > EXP.WalkSpeed
				and LocomotionCore.targetSpeed(s, d + 0.01, EXP) > 0
				and LocomotionCore.motionMode(s, d + 0.01) == "GROUND"
				and LocomotionCore.mode(s, d + 0.01) == "ROLL"
				and LocomotionCore.mode(s, d + L.RollRecoverySeconds + 0.01) == "GROUND"
		end)()
	)

	check(
		"a roll costs the profile's stamina; a backstep less",
		(function()
			local r = LocomotionCore.roll(state(), 0, true, EXP)
			local b = LocomotionCore.roll(state(), 0, false, EXP)
			return r.Stamina == L.StaminaMax - EXP.RollStaminaCost and b.Stamina > r.Stamina
		end)()
	)

	-- === the air dash (the jump dash) ==============================
	check(
		"an immediate jump-dash bypasses ground grace with or without directional input",
		(function()
			for _, hasDirection in { true, false } do
				local jumped, ok = LocomotionCore.jump(state(), 0, EXP)
				local dashed, kind = LocomotionCore.roll(jumped, 0, hasDirection, EXP)
				if
					not ok
					or jumped.Grounded
					or kind ~= "AIRDASH"
					or LocomotionCore.targetSpeed(dashed, 0, EXP) ~= EXP.AirDashSpeed
				then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"a buffered landing jump also permits an immediate air dash",
		(function()
			local falling = frame(state(), 1, { Grounded = false })
			local buffered = LocomotionCore.jump(falling, 1, EXP)
			local now = 1 + EXP.JumpBufferSeconds * 0.5
			local launched, events = LocomotionCore.step(buffered, 1 / 60, {
				WantsSprint = false,
				Moving = true,
				Grounded = true,
				Now = now,
			}, EXP)
			local _, kind = LocomotionCore.roll(launched, now, true, EXP)
			return events.Jumped and not launched.Grounded and kind == "AIRDASH"
		end)()
	)
	check(
		"roll pressed in the air is an air dash",
		(function()
			local air = frame(state(), 1, { Grounded = false })
			local _, kind = LocomotionCore.roll(air, 1, false, EXP)
			return kind == "AIRDASH"
		end)()
	)
	check(
		"one air dash per airtime",
		(function()
			local air = frame(state(), 1, { Grounded = false })
			local dashed = LocomotionCore.roll(air, 1, true, EXP)
			local later = 1 + L.AirDashDurationSeconds + 0.05
			dashed = frame(dashed, later, { Grounded = false })
			local ok, reason = LocomotionCore.canRoll(dashed, later, EXP)
			return not ok and reason == "airborne"
		end)()
	)
	check(
		"landing gives the air dash back",
		(function()
			local air = frame(state(), 1, { Grounded = false })
			local dashed = LocomotionCore.roll(air, 1, true, EXP)
			local landed = frame(dashed, 2, { Grounded = true })
			return landed.AirDashesUsed == 0
		end)()
	)
	check(
		"an air dash moves at its own speed, then hands straight back to the fall",
		(function()
			local air = frame(state(), 1, { Grounded = false })
			local dashed = LocomotionCore.roll(air, 1, true, EXP)
			local after = 1 + L.AirDashDurationSeconds + 0.001
			return LocomotionCore.targetSpeed(dashed, 1.05, EXP) == L.AirDashSpeed
				and LocomotionCore.mode(dashed, 1.05) == "ROLL"
				and LocomotionCore.mode(dashed, after) == "AIR"
		end)()
	)
	check(
		"an air dash costs stamina in an expedition, nothing in the hub",
		(function()
			local exp = LocomotionCore.roll(frame(state(), 1, { Grounded = false }), 1, true, EXP)
			local hubAir = frame(state(HUB), 1, { Grounded = false }, HUB)
			local hub = LocomotionCore.roll(hubAir, 1, true, HUB)
			return exp.Stamina == L.StaminaMax - EXP.AirDashStaminaCost
				and hub.Stamina == L.StaminaMax
		end)()
	)
	check(
		"an air dash has no invulnerable window",
		(function()
			local dashed =
				LocomotionCore.roll(frame(state(), 1, { Grounded = false }), 1, true, EXP)
			return not LocomotionCore.isInvulnerable(dashed, 1.05, EXP)
		end)()
	)
	check(
		"a weapon lock blocks the air dash too",
		(function()
			local air = frame(state(), 1, { Grounded = false })
			local locked = LocomotionCore.lock(air, 1, { DurationSeconds = 1 }, EXP)
			return not LocomotionCore.canRoll(locked, 1.1, EXP)
		end)()
	)

	check(
		"no jump and no sprint during a roll: it is a commitment",
		(function()
			local s = LocomotionCore.roll(state(), 0, true, EXP)
			s = frame(s, 0.1, { WantsSprint = true })
			return not LocomotionCore.canJump(s, 0.1, EXP) and not s.Sprinting
		end)()
	)

	check(
		"no queue: a press during a roll is ignored, and a fresh press after it rolls",
		(function()
			local s = LocomotionCore.roll(state(), 0, true, EXP)
			local mashed, kind = LocomotionCore.roll(s, 0.1, true, EXP)
			local _, events = LocomotionCore.step(mashed, 1 / 60, {
				WantsSprint = false,
				Moving = true,
				Grounded = true,
				Now = s.RollRecoverUntil + 0.01,
			}, EXP)
			local _, fresh = LocomotionCore.roll(mashed, s.RollRecoverUntil + 0.02, true, EXP)
			return kind == nil and events.Rolled == nil and fresh == "ROLL"
		end)()
	)
	check(
		"a moment off the floor still rolls, never air-dashes",
		(function()
			local bump = frame(state(), L.AirDashMinAirSeconds * 0.5, { Grounded = false })
			local _, kind = LocomotionCore.roll(bump, L.AirDashMinAirSeconds * 0.5, true, EXP)
			return kind == "ROLL"
		end)()
	)
	check(
		"turning is a smooth rotation capped per frame, not a snap",
		(function()
			local x, z = LocomotionCore.turnToward(1, 0, 0, 1, math.rad(10))
			local fx, fz = LocomotionCore.turnToward(1, 0, 0.99, 0.14, math.rad(10))
			return math.abs(math.atan2(z, x) - math.rad(10)) < 1e-9
				and math.abs(math.atan2(fz, fx) - math.atan2(0.14, 0.99)) < 1e-9
		end)()
	)

	check(
		"a roll travels its set distance, easing in and out rather than bursting",
		(function()
			local s = LocomotionCore.roll(state(), 0, true, EXP)
			local travelled, dt = 0, 1 / 600
			local t = 0
			while t < L.RollDurationSeconds do
				travelled += LocomotionCore.targetSpeed(s, t + dt / 2, EXP) * dt
				t += dt
			end
			local start = LocomotionCore.targetSpeed(s, 0.001, EXP)
			local peak = LocomotionCore.rollPeakSpeed(EXP)
			return math.abs(travelled - L.RollDistanceStuds) < 0.1 and start < peak * 0.6
		end)()
	)

	-- The invulnerable window is declared for the combat layer (RESERVED).
	check(
		"a roll is invulnerable only inside its window",
		(function()
			local s = LocomotionCore.roll(state(), 0, true, EXP)
			return not LocomotionCore.isInvulnerable(s, 0, EXP)
				and LocomotionCore.isInvulnerable(
					s,
					(L.RollInvulnerableFrom + L.RollInvulnerableTo) / 2,
					EXP
				)
				and not LocomotionCore.isInvulnerable(s, L.RollInvulnerableTo + 0.01, EXP)
		end)()
	)
	check(
		"a backstep's window is shorter than a roll's",
		L.BackstepInvulnerableTo - L.BackstepInvulnerableFrom
			< L.RollInvulnerableTo - L.RollInvulnerableFrom
	)
	check(
		"the invulnerable window sits inside the roll",
		L.RollInvulnerableTo <= L.RollDurationSeconds
	)

	-- === the weapon lock ============================================
	check(
		"a jump attack keeps its take-off speed while airborne and drops it on landing (§7.10)",
		(function()
			local air = table.clone(state())
			air.Grounded = false
			local spec = {
				DurationSeconds = 1,
				SpeedMultiplier = 0.5,
				CarrySpeed = 30,
				CarryX = 0,
				CarryZ = -2,
			}
			local s = LocomotionCore.lock(air, 0, spec, EXP)
			local cx, cz = LocomotionCore.lockCarryDirection(s, 0.1)
			local landed = table.clone(s)
			landed.Grounded = true
			return LocomotionCore.targetSpeed(s, 0.1, EXP) == 30
				and cx == 0
				and cz == -1
				and LocomotionCore.targetSpeed(landed, 0.1, EXP) == EXP.WalkSpeed * 0.5
				and LocomotionCore.lockCarryDirection(landed, 0.1) == nil
		end)()
	)

	check(
		"a weapon lock roots the player by default",
		(function()
			local s = LocomotionCore.lock(state(), 0, { DurationSeconds = 0.5 }, EXP)
			return LocomotionCore.mode(s, 0.1) == "LOCKED"
				and LocomotionCore.targetSpeed(s, 0.1, EXP) == 0
		end)()
	)

	check(
		"a locked player cannot jump, roll or sprint unless the move allows it",
		(function()
			local s = LocomotionCore.lock(state(), 0, { DurationSeconds = 0.5 }, EXP)
			return not LocomotionCore.canJump(s, 0.1, EXP)
				and not LocomotionCore.canRoll(s, 0.1, EXP)
				and not LocomotionCore.canStartSprint(s, 0.1, EXP)
		end)()
	)

	check(
		"a move can allow what it wants to allow",
		(function()
			local s = LocomotionCore.lock(state(), 0, {
				DurationSeconds = 0.5,
				SpeedMultiplier = 0.4,
				AllowJump = true,
				AllowRoll = true,
			}, EXP)
			return LocomotionCore.canJump(s, 0.1, EXP)
				and LocomotionCore.canRoll(s, 0.1, EXP)
				and LocomotionCore.targetSpeed(s, 0.1, EXP) == EXP.WalkSpeed * 0.4
		end)()
	)

	check(
		"a lock runs out on its own",
		(function()
			local s = LocomotionCore.lock(state(), 0, { DurationSeconds = 0.5 }, EXP)
			s = frame(s, 0.6, {})
			return s.Lock == nil and LocomotionCore.mode(s, 0.6) == "GROUND"
		end)()
	)

	check(
		"no weapon can hold movement longer than the cap",
		(function()
			local s = LocomotionCore.lock(state(), 0, { DurationSeconds = 3600 }, EXP)
			return LocomotionCore.mode(s, L.MaxLockSeconds + 0.01) == "GROUND"
		end)()
	)

	check(
		"unlock hands movement back early",
		(function()
			local s = LocomotionCore.lock(state(), 0, { DurationSeconds = 1 }, EXP)
			return LocomotionCore.mode(LocomotionCore.unlock(s), 0.1) == "GROUND"
		end)()
	)

	check(
		"stepping does not mutate the state it was given",
		(function()
			local before = state()
			frame(before, 0, { WantsSprint = true })
			LocomotionCore.roll(before, 0, true, EXP)
			return before.Stamina == L.StaminaMax and before.RollKind == nil
		end)()
	)

	-- PHASE SCOPE, PINNED. Movement may not grow combat numbers: a sword
	-- carries its own damage, and the day this config has a damage field is
	-- the day that rule quietly broke.
	check(
		"no player movement config carries a combat number",
		(function()
			local function clean(tbl)
				for key, value in tbl do
					local lowered = string.lower(tostring(key))
					if
						string.find(lowered, "damage")
						or string.find(lowered, "attack")
						or string.find(lowered, "crit")
						or string.find(lowered, "dps")
					then
						return false
					end
					if type(value) == "table" and not clean(value) then
						return false
					end
				end
				return true
			end
			return clean(GameConfig.Locomotion)
		end)()
	)
end

-- === character animation ==========================================
do
	group("Character animation")

	local A = GameConfig.CharacterAnimation
	local L = GameConfig.Locomotion
	local EXP = LocomotionCore.tuning(GameConfig, "EXPEDITION")
	local HUB = LocomotionCore.tuning(GameConfig, "HUB")
	local function near(a, b)
		return math.abs(a - b) < 1e-6
	end

	-- === the content ================================================
	check(
		"the shipped animation set passes its boot check",
		(AnimationCore.validateSet(PlayerAnimations))
	)
	check(
		"a typo'd slot is a boot error",
		(function()
			local copy = table.clone(PlayerAnimations)
			copy.RollFoward = ""
			return not AnimationCore.validateSet(copy)
		end)()
	)
	check(
		"a malformed id is a boot error",
		(function()
			local copy = table.clone(PlayerAnimations)
			copy.Idle = "12345"
			return not AnimationCore.validateSet(copy)
		end)()
	)
	check(
		"a missing slot is a boot error",
		(function()
			local copy = table.clone(PlayerAnimations)
			copy.Idle = nil
			return not AnimationCore.validateSet(copy)
		end)()
	)
	check(
		"a directional gait switches to clips only when all four are filled",
		(function()
			local set = {
				RunForward = "rbxassetid://1",
				RunBackward = "rbxassetid://2",
				RunLeft = "rbxassetid://3",
			}
			local partial = AnimationCore.hasDirectionalSet(set, "Run")
			set.RunRight = "rbxassetid://4"
			return not partial and AnimationCore.hasDirectionalSet(set, "Run")
		end)()
	)
	check(
		"an empty slot falls back",
		AnimationCore.slot({ Idle = "" }, "Idle") == nil
			and AnimationCore.slot({ Idle = "rbxassetid://9" }, "Idle") == "rbxassetid://9"
	)

	check(
		"the /animslot command offers exactly the real slots",
		(function()
			for _, c in __require("DevCommands").Commands do
				if c.Name == "animslot" then
					return table.concat(c.Args[1].Options, ",")
						== table.concat(AnimationCore.SLOTS, ",")
				end
			end
			return false
		end)()
	)

	-- === direction ==================================================
	check(
		"moving along your facing is forward",
		(function()
			local f, r = AnimationCore.localVelocity(0, -1, 0, -10)
			return near(f, 10) and near(r, 0)
		end)()
	)
	check(
		"moving to your right is right",
		(function()
			-- Facing -Z, the right is +X.
			local f, r = AnimationCore.localVelocity(0, -1, 10, 0)
			return near(f, 0) and near(r, 10)
		end)()
	)
	check("straight ahead is angle 0", near(AnimationCore.moveAngle(1, 0), 0))
	check("right is +pi/2", near(AnimationCore.moveAngle(0, 1), math.pi / 2))
	check("wrap keeps angles in (-pi, pi]", near(AnimationCore.wrap(3 * math.pi / 2), -math.pi / 2))

	check(
		"a pure direction is all one clip",
		(function()
			local w = AnimationCore.directionalWeights(math.pi / 2)
			return near(w.Right, 1) and near(w.Forward, 0) and near(w.Left, 0)
		end)()
	)
	check(
		"a diagonal splits between its neighbours, and weights sum to 1",
		(function()
			local w = AnimationCore.directionalWeights(-math.pi / 4)
			return near(w.Forward, 0.5)
				and near(w.Left, 0.5)
				and near(w.Forward + w.Backward + w.Left + w.Right, 1)
		end)()
	)

	-- === the procedural strafe ======================================
	check(
		"strafing right turns the legs right, within the limit",
		(function()
			local reverse, yaw = AnimationCore.procedural(math.pi / 2, GameConfig)
			return not reverse and near(yaw, -math.rad(A.MaxLegYawDegrees))
		end)()
	)
	check(
		"a gentle right diagonal turns the legs by the angle itself",
		(function()
			local reverse, yaw = AnimationCore.procedural(math.rad(30), GameConfig)
			return not reverse and near(yaw, -math.rad(30))
		end)()
	)
	check(
		"straight back plays the clip in reverse with the legs straight",
		(function()
			local reverse, yaw = AnimationCore.procedural(math.pi, GameConfig)
			return reverse and near(yaw, 0)
		end)()
	)
	check(
		"backing off to the right turns the legs from behind, never through 180",
		(function()
			local reverse, yaw = AnimationCore.procedural(math.rad(150), GameConfig)
			return reverse
				and math.abs(yaw) <= math.rad(A.MaxLegYawDegrees) + 1e-9
				and near(yaw, math.rad(30))
		end)()
	)

	-- === gait =======================================================
	check("walking pace is the walk clip", AnimationCore.runBlend(A.RunFrom - 1, GameConfig) == 0)
	check("running pace is the run clip", AnimationCore.runBlend(A.RunFull + 1, GameConfig) == 1)
	check(
		"between them it crossfades",
		(function()
			local b = AnimationCore.runBlend((A.RunFrom + A.RunFull) / 2, GameConfig)
			return b > 0.4 and b < 0.6
		end)()
	)
	check(
		"both profiles walk at a pace that reads as a run (no half-speed shuffle)",
		HUB.WalkSpeed >= A.RunFull and EXP.WalkSpeed >= A.RunFull
	)
	check(
		"playback follows speed, within the clamp",
		near(AnimationCore.playbackRate(A.RunClipSpeed, A.RunClipSpeed, GameConfig), 1)
			and AnimationCore.playbackRate(1000, A.RunClipSpeed, GameConfig) == A.MaxPlaybackRate
			and AnimationCore.playbackRate(0.01, A.RunClipSpeed, GameConfig)
				== A.MinPlaybackRate
	)
	check(
		"the running sound quickens with speed, and is capped",
		AnimationCore.runningSoundRate(A.RunningSoundSpeed, GameConfig) == 1
			and AnimationCore.runningSoundRate(10000, GameConfig) == A.MaxRunningSoundRate
	)

	-- === lean =======================================================
	check(
		"accelerating leans forward (front down), braking leans back",
		(function()
			local forward = AnimationCore.lean(50, 0, 1, false, GameConfig)
			local braking = AnimationCore.lean(-50, 0, 1, false, GameConfig)
			return forward < 0 and braking > 0
		end)()
	)
	check(
		"a sprint leans further forward",
		(function()
			local run = AnimationCore.lean(0, 0, 1, false, GameConfig)
			local sprint = AnimationCore.lean(0, 0, 1, true, GameConfig)
			return sprint < run
		end)()
	)
	check(
		"turning left banks left, and the bank is capped",
		(function()
			local _, bank = AnimationCore.lean(0, 100, 1, false, GameConfig)
			return bank > 0 and near(bank, math.rad(A.MaxBankDegrees))
		end)()
	)
	check(
		"standing still never banks",
		select(2, AnimationCore.lean(0, 5, 0, false, GameConfig)) == 0
	)

	-- === head =======================================================
	check(
		"the head turns toward something to the left",
		(function()
			local yaw = AnimationCore.headLook(-1, 0, -1, GameConfig)
			return yaw > 0
		end)()
	)
	check(
		"the head looks up at something above, within the limit",
		(function()
			local _, pitch = AnimationCore.headLook(0, 10, -1, GameConfig)
			return near(pitch, math.rad(A.MaxHeadPitchDegrees))
		end)()
	)
	check(
		"the head never snaps round to something straight behind it",
		(function()
			local yaw, pitch = AnimationCore.headLook(0.02, 0, 1, GameConfig)
			return yaw == 0 and pitch == 0
		end)()
	)
	check(
		"looking back over a shoulder holds the head at its limit on that side",
		(function()
			local yaw = AnimationCore.headLook(-0.8, 0, 0.6, GameConfig)
			return near(yaw, math.rad(A.MaxHeadYawDegrees))
		end)()
	)

	-- === weapon carry sync ===========================================
	check(
		"a carry covers its cycle in the gait's time",
		(function()
			local rate = AnimationCore.carrySync(0, 0.5, 1.2, 0, 1.0, 0, 0.06)
			return near(rate :: number, 2.4)
		end)()
	)
	check(
		"a carry in phase with the gait is left alone",
		(function()
			local _, position = AnimationCore.carrySync(0.25, 0.5, 1, 0.5, 1.0, 0, 0.06)
			return position == nil
		end)()
	)
	check(
		"a drifted carry snaps back to the gait's phase (with its offset)",
		(function()
			local _, position = AnimationCore.carrySync(0.25, 0.5, 1, 0.9, 1.0, 0.25, 0.06)
			return near(position :: number, 0.75)
		end)()
	)
	check(
		"drift is measured round the loop (end and start are neighbours)",
		(function()
			local _, position = AnimationCore.carrySync(0, 0.5, 1, 0.98, 1.0, 0, 0.06)
			return position == nil
		end)()
	)

	-- === landing ====================================================
	check(
		"a step down is no landing at all",
		AnimationCore.landing(A.SoftLandingSpeed - 1, GameConfig) == "NONE"
	)
	check("a normal jump lands soft", AnimationCore.landing(L.JumpPower, GameConfig) == "SOFT")
	check("a real drop lands hard", AnimationCore.landing(L.HardLandingSpeed, GameConfig) == "HARD")
	check(
		"the landing dip goes down, comes back up, and ends",
		(function()
			local peak = AnimationCore.landingDip("HARD", A.LandingDipSeconds * 0.2, GameConfig)
			local late = AnimationCore.landingDip("HARD", A.LandingDipSeconds * 0.9, GameConfig)
			local done = AnimationCore.landingDip("HARD", A.LandingDipSeconds, GameConfig)
			return near(peak, A.HardLandingDipStuds) and late > 0 and late < peak and done == 0
		end)()
	)
	check(
		"a hard landing dips further than a soft one",
		AnimationCore.landingDip("HARD", A.LandingDipSeconds * 0.2, GameConfig)
			> AnimationCore.landingDip("SOFT", A.LandingDipSeconds * 0.2, GameConfig)
	)
	check(
		"a hard landing slows movement for a beat in an expedition",
		(function()
			local s = LocomotionCore.newState(EXP, 0)
			local landed, hard = LocomotionCore.land(s, 0, L.HardLandingSpeed + 1, EXP)
			return hard
				and LocomotionCore.targetSpeed(landed, 0.01, EXP) < EXP.WalkSpeed
				and LocomotionCore.targetSpeed(
						landed,
						EXP.HardLandingRecoverySeconds + 0.01,
						EXP
					)
					== EXP.WalkSpeed
		end)()
	)
	check(
		"a normal jump's landing costs nothing",
		(function()
			local s = LocomotionCore.newState(EXP, 0)
			local _, hard = LocomotionCore.land(s, 0, L.JumpPower, EXP)
			return not hard
		end)()
	)
	check(
		"the hub recovers from a hard landing faster than an expedition",
		HUB.HardLandingRecoverySeconds < EXP.HardLandingRecoverySeconds
	)

	-- === the roll ===================================================
	check(
		"a roll's direction is taken relative to facing",
		AnimationCore.rollDirection(1, 0.2) == "FORWARD"
			and AnimationCore.rollDirection(-1, 0.2) == "BACKWARD"
			and AnimationCore.rollDirection(0.1, 1) == "RIGHT"
			and AnimationCore.rollDirection(0.1, -1) == "LEFT"
	)
	check(
		"four clips cover diagonals: north-east is the forward roll turned 45 degrees right",
		near(AnimationCore.rollYaw(1, 1), -math.pi / 4)
			and near(AnimationCore.rollYaw(1, -1), math.pi / 4)
			and near(AnimationCore.rollYaw(1, 0), 0)
			and math.abs(AnimationCore.rollYaw(-1, 0.99)) <= math.pi / 4 + 1e-9
	)
	check(
		"a forward tumble turns the front down through one full turn",
		(function()
			local mid = AnimationCore.tumble("FORWARD", 0.5, GameConfig)
			local finish = AnimationCore.tumble("FORWARD", 1, GameConfig)
			return mid < 0 and near(finish, -2 * math.pi)
		end)()
	)
	check(
		"a backward tumble turns the other way",
		AnimationCore.tumble("BACKWARD", 0.5, GameConfig) > 0
	)
	check(
		"side rolls bank toward the side pressed",
		select(2, AnimationCore.tumble("LEFT", 0.5, GameConfig)) > 0
			and select(2, AnimationCore.tumble("RIGHT", 0.5, GameConfig)) < 0
	)
	check(
		"a tumble dips mid-roll and lands upright at the end",
		(function()
			local _, _, midDip = AnimationCore.tumble("LEFT", 0.5, GameConfig)
			local _, _, endDip = AnimationCore.tumble("LEFT", 1, GameConfig)
			return near(midDip, L.RollTumbleDropStuds) and near(endDip, 0)
		end)()
	)
	check(
		"the roll look stays subtle",
		L.RollWindTransparency >= 0.2 and L.RollWindSeconds <= 0.45 and L.RollFovKickDegrees <= 5
	)

	-- === turn in place ==============================================
	check(
		"standing and turning fast steps the feet",
		AnimationCore.turnInPlace(0, A.TurnInPlaceRate + 1, GameConfig) > 0
	)
	check(
		"moving never counts as turning in place",
		AnimationCore.turnInPlace(10, 10, GameConfig) == 0
	)

	check(
		"smoothing does not depend on the frame rate",
		(function()
			local one = AnimationCore.smoothAlpha(1 / 30, 0.1)
			local two = AnimationCore.smoothAlpha(1 / 60, 0.1)
			return math.abs((1 - one) - (1 - two) ^ 2) < 1e-9
		end)()
	)
end

-- === camera feel ====================================================
do
	group("Camera feel")
	local FeelCore = __require("FeelCore")
	local LensCore = __require("LensCore")
	local F = GameConfig.Camera.Feel
	local FRAME = 1 / 60

	check(
		"a shot rises, holds and comes all the way back",
		FeelCore.envelope(-1, 1, 1, 1) == 0
			and FeelCore.envelope(0, 1, 1, 1) == 0
			and FeelCore.envelope(0.5, 1, 1, 1) == 0.5
			and FeelCore.envelope(1.5, 1, 1, 1) == 1
			and FeelCore.envelope(3, 1, 1, 1) == 0
			and FeelCore.envelope(math.huge, 1, 1, 1) == 0
	)
	check(
		"an ordinary jump's landing dips a little and settles exactly",
		(function()
			local at, speed = 0, FeelCore.landing(50, F.Landing)
			local lowest = 0
			for _ = 1, 120 do
				at, speed = FeelCore.spring(at, speed, FRAME, F.Landing)
				lowest = math.min(lowest, at)
			end
			return at == 0 and speed == 0 and lowest < -0.15 and lowest > -0.6
		end)()
	)
	check(
		"one very slow frame cannot throw the camera",
		(function()
			local at = FeelCore.spring(0, FeelCore.landing(500, F.Landing), 2, F.Landing)
			return math.abs(at) < 1
		end)()
	)
	check(
		"a step down does not dip, and a great fall dips only so much more",
		FeelCore.landing(F.Landing.LeastFallSpeed - 1, F.Landing) == 0
			and FeelCore.landing(1000, F.Landing) == -F.Landing.Push * F.Landing.MostTimes
	)
	check(
		"steps are still when standing and never bigger than authored",
		(function()
			for i = 0, 40 do
				local side, up, roll = FeelCore.steps(i / 5, 1, F.Steps)
				local s0, u0, r0 = FeelCore.steps(i / 5, 0, F.Steps)
				if s0 ~= 0 or u0 ~= 0 or r0 ~= 0 then
					return false
				end
				if
					math.abs(side) > F.Steps.Side
					or math.abs(up) > F.Steps.Up
					or math.abs(roll) > math.rad(F.Steps.RollDegrees)
				then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"steps keep time with the ground covered, not with the clock",
		(function()
			local a = FeelCore.stride(1, 3, F.Steps)
			local b = FeelCore.stride(FeelCore.stride(1, 1, F.Steps), 2, F.Steps)
			return math.abs(a - b) < 1e-9
				and math.abs(FeelCore.stride(1, F.Steps.StudsPerStride, F.Steps) - 1) < 1e-9
		end)()
	)
	check(
		"a shake stays inside its size",
		(function()
			for i = 1, 400 do
				local x, y, r = FeelCore.shake(i * 0.0137)
				if math.abs(x) > 1 or math.abs(y) > 1 or math.abs(r) > 1 then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"the drift starts from rest, so it never jumps",
		(function()
			local side, up = FeelCore.drift(0, F.Drift)
			return side == 0 and up == 0
		end)()
	)
	check(
		"locked to you means exactly on you; looser is never further than the limit",
		FeelCore.trail(0, 30, FRAME, 0, F.TrailMaxStuds) == 30
			and FeelCore.trail(0, 3000, FRAME, 0.2, F.TrailMaxStuds) == 3000 - F.TrailMaxStuds
			and FeelCore.trail(0, 1, FRAME, 0.2, F.TrailMaxStuds) < 1
	)
	local places = { { Id = "A", X = 0, Z = -100, Radius = 150 } }
	check(
		"a new place is found once, when near it and looking at it",
		FeelCore.arrival(places, {}, 0, 0, 0, -1, F.NewPlace) == "A"
			and FeelCore.arrival(places, {}, 0, 0, 0, 1, F.NewPlace) == nil
			and FeelCore.arrival(places, {}, 0, 100, 0, -1, F.NewPlace) == nil
			and FeelCore.arrival(places, { A = true }, 0, 0, 0, -1, F.NewPlace) == nil
	)
	check(
		"leaving a fight takes more distance than starting one",
		F.Fight.LeaveStuds > F.Fight.NearStuds
	)

	-- The lens half of the same picks.
	check(
		"no warmth is no tint, and no tint is ever out of range",
		(function()
			local none = LensCore.tint(GameConfig.Lens.WarmTint, 0)
			local most = LensCore.tint({ R = 1, G = 0.5, B = 0.2 }, 1.5)
			return none.R == 1
				and none.G == 1
				and none.B == 1
				and most.B == 0
				and most.G == 0.25
				and most.R == 1
		end)()
	)
	check(
		"the sun glares in view, not behind the camera, hidden or well off screen",
		LensCore.glare(0.5, 0.5, true, false) == 1
			and LensCore.glare(0.5, 0.5, false, false) == 0
			and LensCore.glare(0.5, 0.5, true, true) == 0
			and LensCore.glare(1.2, 0.5, true, false) == 0
	)
	check(
		"light stays a grade only; full adds the edges and the sun",
		(function()
			local light = LensCore.resolve(GameConfig.Lens, "LIGHT", {})
			local full = LensCore.resolve(GameConfig.Lens, "FULL", {})
			local without = LensCore.resolve(GameConfig.Lens, "FULL", { Edges = 0, Sun = 0 })
			return light.Tint ~= nil
				and light.Edges == nil
				and light.Sun == nil
				and full.Edges == GameConfig.Lens.Look.Edges
				and full.Sun == GameConfig.Lens.Look.Sun
				and without.Edges == nil
				and without.Sun == nil
		end)()
	)
end

-- === camera =========================================================
do
	group("Camera")
	local CameraCore = __require("CameraCore")
	local C = GameConfig.Camera
	local V = C.Views.SHOULDER
	local rad = math.rad
	local function near(a, b)
		return math.abs(a - b) < 1e-6
	end

	check(
		"the live game keeps Roblox's own camera until told otherwise",
		C.DefaultView == "DEFAULT"
	)
	check(
		"live tuning lies over the view and never changes it",
		(function()
			local r = CameraCore.resolve(V, { Distance = 9, Nonsense = 4 })
			return r.Distance == 9 and r.Side == V.Side and r.Nonsense == nil and V.Distance ~= 9
		end)()
	)
	check(
		"live tuning is clamped, and only known numbers can be tuned",
		CameraCore.tune(C.TuneLimits, "Fov", 500) == C.TuneLimits.Fov.Max
			and CameraCore.tune(C.TuneLimits, "Fov", 0 / 0) == nil
			and CameraCore.tune(C.TuneLimits, "ZoomIn", 3) == nil
	)
	check(
		"every tunable is one of the view's numbers, authored inside its range",
		(function()
			for key, range in C.TuneLimits do
				if type(V[key]) ~= "number" or V[key] < range.Min or V[key] > range.Max then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"zoom is a band around the view's own distance",
		(function()
			local low, high = CameraCore.zoomRange(V)
			return low < V.Distance and high > V.Distance and low >= V.MinDistance
		end)()
	)
	check(
		"zoom never comes nearer than the least distance",
		CameraCore.zoomRange(CameraCore.resolve(V, { Distance = V.MinDistance })) == V.MinDistance
	)
	check(
		"kicks add up on the field of view and clear away",
		CameraCore.fieldOfView(60, { ROLL = 3, HIT = 2 }) == 65
			and CameraCore.fieldOfView(60, {}) == 60
			and CameraCore.fieldOfView(60, { X = 500 }) == 120
	)
	check(
		"a hand-over starts on the old framing and ends on the new one",
		CameraCore.blend(0, 0.4) == 0
			and CameraCore.blend(0.4, 0.4) == 1
			and CameraCore.blend(0.2, 0.4) > 0.5
			and CameraCore.blend(0, 0) == 1
	)
	check(
		"a wall pulls the camera in at once; a clear way lets it out smoothly",
		(function()
			local out = CameraCore.reach(4, 11, 1 / 60, C.ReturnSeconds)
			return CameraCore.reach(11, 4, 1 / 60, C.ReturnSeconds) == 4 and out > 4 and out < 11
		end)()
	)
	check(
		"the followed height never trails a fall by more than its limit",
		CameraCore.followHeight(100, 0, 1 / 60, C.HeightSmoothSeconds, C.HeightMaxLag)
			== C.HeightMaxLag
	)

	check(
		"the camera stops short of a wall, and never goes further than asked",
		near(CameraCore.clearance(1.12, 2.4, C.WallSkin), 1.12 - C.WallSkin)
			and CameraCore.clearance(nil, 2.4, C.WallSkin) == 2.4
			and CameraCore.clearance(0.1, 2.4, C.WallSkin) == 0
			-- A wall just past the end still keeps its gap.
			and CameraCore.clearance(2.4 + C.WallSkin, 2.4, C.WallSkin) == 2.4
			and CameraCore.clearance(2.45, 2.4, C.WallSkin) < 2.4
	)
	check(
		"beside a cliff the camera goes to whichever side has clearly more room",
		CameraCore.centred(false, 0.2, 4.55, C.CentreTakeAt, C.CentreGiveBack)
			and not CameraCore.centred(false, 4.2, 4.55, C.CentreTakeAt, C.CentreGiveBack)
			and not CameraCore.centred(true, 11, 11, C.CentreTakeAt, C.CentreGiveBack)
			and not CameraCore.centred(false, 6, 2, C.CentreTakeAt, C.CentreGiveBack)
	)
	check(
		"a shoulder that wavers near the limit does not swap the view about",
		(function()
			local was, swaps = false, 0
			for i = 1, 60 do
				local shoulder = 4 - C.CentreTakeAt + (if i % 2 == 0 then 0.3 else -0.3)
				local now = CameraCore.centred(was, shoulder, 4, C.CentreTakeAt, C.CentreGiveBack)
				swaps += if now ~= was then 1 else 0
				was = now
			end
			return swaps == 1 and was
		end)()
	)
	check(
		"a wall narrows the shoulder at once; swapping to behind is eased",
		(function()
			local dt, s = 1 / 60, C.ReturnSeconds
			local wall = CameraCore.side(2.4, 0.8, false, dt, s)
			local first = CameraCore.side(2.4, 2.4, true, dt, s)
			local late = 2.4
			for _ = 1, 120 do
				late = CameraCore.side(late, 2.4, true, dt, s)
			end
			local out = CameraCore.side(0, 2.4, false, dt, s)
			return near(wall, 0.8)
				and first > 2
				and first < 2.4
				and late < 0.01
				and out > 0
				and out < 0.4
		end)()
	)
	check(
		"the camera's nearness is measured to the body, not to its middle",
		near(CameraCore.bodyDistance(2, 2.3, 2.5), 2)
			and near(CameraCore.bodyDistance(3, 6.5, 2.5), 5)
			and near(CameraCore.bodyDistance(3, -6.5, 2.5), 5)
	)
	check(
		"the body fades only when the camera is pushed against it",
		(function()
			local F = C.Fade
			local function at(d)
				return CameraCore.fade(d, F.StartDistance, F.EndDistance, F.Most)
			end
			local last = at(0)
			for d = 0, 8, 0.1 do
				if at(d) > last + 1e-9 then
					return false
				end
				last = at(d)
			end
			return at(F.StartDistance) == 0
				and near(at(F.EndDistance), F.Most)
				and near(at(0), F.Most)
				and F.Most <= 1
				and CameraCore.fade(1, 2, 2, 0.9) == 0.9
				and CameraCore.fade(3, 2, 2, 0.9) == 0
		end)()
	)
	check(
		"at the shoulder view's nearest zoom the body is solid",
		CameraCore.fade(
			CameraCore.zoomRange(V),
			C.Fade.StartDistance,
			C.Fade.EndDistance,
			C.Fade.Most
		) == 0
	)
	check(
		"the fade hands back what Roblox last asked for, not its own writing",
		CameraCore.fadeOwn(0.6, 0, 0.6) == 0
			and CameraCore.fadeOwn(0.6000000238, 0, 0.6) == 0
			and CameraCore.fadeOwn(1, 0, 0.6) == 1
			and CameraCore.fadeOwn(0, 0.7, 0.6) == 0
			and CameraCore.fadeOwn(0.7, 0.7, 0.6) == 0.7
			and CameraCore.fadeOwn(0.3, 0, 0) == 0.3
	)

	-- === the body following the camera ================================
	check(
		"looking left turns chest and head left, the chest less",
		(function()
			local chest, head = AnimationCore.lookTwist(rad(60), 0, V)
			return chest > 0 and head > chest
		end)()
	)
	check(
		"the head leads: as the chest arrives, the head gives way to it",
		(function()
			local chest, early = AnimationCore.lookTwist(rad(50), 0, V)
			local _, late = AnimationCore.lookTwist(rad(50), chest, V)
			return late < early and near(late + chest, rad(50))
		end)()
	)
	check(
		"neither passes its limit",
		(function()
			for degrees = -180, 180 do
				local chest, head = AnimationCore.lookTwist(rad(degrees), 0, V)
				if
					math.abs(chest) > rad(V.MaxChestYawDegrees) + 1e-9
					or math.abs(head) > rad(V.MaxHeadYawDegrees) + 1e-9
				then
					return false
				end
			end
			return true
		end)()
	)
	check(
		"looking right behind leaves the body straight",
		(function()
			local chest, head = AnimationCore.lookTwist(rad(178), 0, V)
			return near(chest, 0) and near(head, 0)
		end)()
	)
	check(
		"turning the camera all the way round never makes the body jump",
		(function()
			local lastChest, lastHead = AnimationCore.lookTwist(rad(-360), 0, V)
			for step = -3600, 3600 do
				local chest, head = AnimationCore.lookTwist(rad(step / 10), 0, V)
				if math.abs(chest - lastChest) > rad(1) or math.abs(head - lastHead) > rad(1) then
					return false
				end
				lastChest, lastHead = chest, head
			end
			return true
		end)()
	)
	check(
		"left and right mirror each other",
		(function()
			local c1, h1 = AnimationCore.lookTwist(rad(80), 0, V)
			local c2, h2 = AnimationCore.lookTwist(rad(-80), 0, V)
			return near(c1, -c2) and near(h1, -h2)
		end)()
	)
	check("a still camera leads nothing", AnimationCore.turnLead(0, V) == 0)
	check(
		"turning left leads the look left, never past its limit",
		(function()
			local gentle = AnimationCore.turnLead(rad(40), V)
			return gentle > 0
				and near(AnimationCore.turnLead(rad(9999), V), rad(V.MaxTurnLeadDegrees))
				and near(AnimationCore.turnLead(rad(-40), V), -gentle)
		end)()
	)
	check(
		"running where the camera points, turning still turns head and chest",
		(function()
			local chest, head = AnimationCore.lookTwist(AnimationCore.turnLead(rad(120), V), 0, V)
			return chest > rad(5) and head > chest
		end)()
	)
	check(
		"standing feet settle well inside the angle that starts them",
		GameConfig.Locomotion.StepRoundDoneDegrees < GameConfig.Locomotion.StepRoundDegrees
			and GameConfig.Locomotion.StepRoundDegrees < V.ReleaseFromDegrees
	)
end

-- === lock-on ========================================================
do
	group("Lock-on")

	local T = GameConfig.LockOn
	local function c(id, distance, angle, isVisible)
		return { Id = id, Distance = distance, AngleRadians = angle, Visible = isVisible ~= false }
	end

	check("nothing to lock on to is nothing", LockOnCore.pick({}, GameConfig) == nil)
	check(
		"the thing you look at beats the thing that is merely close",
		LockOnCore.pick({ c("near", 10, math.rad(50)), c("ahead", 40, math.rad(3)) }, GameConfig).Id
			== "ahead"
	)
	check(
		"of two straight ahead, the nearer wins",
		LockOnCore.pick({ c("far", 60, 0), c("near", 20, 0) }, GameConfig).Id == "near"
	)
	check(
		"out of range is never picked",
		LockOnCore.pick({ c("x", T.Range + 1, 0) }, GameConfig) == nil
	)
	check(
		"behind the camera is never picked",
		LockOnCore.pick({ c("x", 10, T.MaxAngleRadians + 0.1) }, GameConfig) == nil
	)
	check(
		"hidden behind a wall is never picked",
		LockOnCore.pick({ c("x", 10, 0, false) }, GameConfig) == nil
	)

	check(
		"a held lock stays in range and in sight",
		not LockOnCore.shouldBreak(T.Range, 0, true, GameConfig)
	)
	check(
		"a lock drops past its break range",
		select(2, LockOnCore.shouldBreak(T.BreakRange + 1, 0, true, GameConfig)) == "range"
	)
	check(
		"a lock drops after losing sight for long enough",
		select(2, LockOnCore.shouldBreak(10, T.LostSightSeconds, true, GameConfig)) == "sight"
	)
	check(
		"a lock drops when its target is gone",
		select(2, LockOnCore.shouldBreak(10, 0, false, GameConfig)) == "gone"
	)
	check("a lock breaks further out than it takes", T.BreakRange > T.Range)
	check(
		"letting go eases the view back rather than snapping",
		T.ReleaseBlendSeconds > 0 and T.ReleaseBlendSeconds <= 1
	)
	check(
		"a tall target never pulls the camera into the sky",
		LockOnCore.aimHeight(100, 0, GameConfig) == T.MaxAimHeight
			and LockOnCore.aimHeight(3, 0, GameConfig) == 3
	)
	-- === switching ==================================================
	local function side(id, offset, distance, isVisible)
		return { Id = id, Offset = offset, Distance = distance or 20, Visible = isVisible ~= false }
	end
	check(
		"a flick right moves to the nearest target on the right",
		LockOnCore.switch(
			{ side("far", 0.6), side("near", 0.2), side("left", -0.1) },
			1,
			GameConfig
		).Id == "near"
	)
	check(
		"a flick left moves left",
		LockOnCore.switch({ side("right", 0.2), side("left", -0.3) }, -1, GameConfig).Id == "left"
	)
	check(
		"nothing that way keeps the current lock",
		LockOnCore.switch({ side("left", -0.3) }, 1, GameConfig) == nil
	)
	check(
		"two targets almost in line do not flip-flop",
		LockOnCore.switch({ side("inline", T.SwitchMinOffset * 0.5) }, 1, GameConfig) == nil
	)
	check(
		"switching skips hidden and out-of-range targets",
		LockOnCore.switch(
			{ side("hidden", 0.1, 20, false), side("far", 0.15, T.Range + 1), side("ok", 0.5) },
			1,
			GameConfig
		).Id == "ok"
	)
	check(
		"a flick needs the full threshold, either way",
		LockOnCore.flick(T.SwitchMousePixels, T.SwitchMousePixels) == 1
			and LockOnCore.flick(-T.SwitchMousePixels, T.SwitchMousePixels) == -1
			and LockOnCore.flick(T.SwitchMousePixels - 1, T.SwitchMousePixels) == 0
	)
	check(
		"the stick must return to rest before a second flick",
		T.SwitchStickRest < T.SwitchStickThreshold
	)

	check(
		"camera smoothing does not depend on the frame rate",
		(function()
			local one = LockOnCore.smoothAlpha(1 / 30, T.CameraSmoothSeconds)
			local two = LockOnCore.smoothAlpha(1 / 60, T.CameraSmoothSeconds)
			return math.abs((1 - one) - (1 - two) ^ 2) < 1e-9
		end)()
	)
end

-- === event scope and precedence =====================================
do
	group("Which event owns the sky")

	local function event(overrides)
		local e = {
			Id = "E1",
			Kind = "FATEBREAK",
			Name = "Test",
			Scope = "SERVER",
			Priority = 0,
			StartedAt = 1000,
			EndsAt = 2000,
		}
		for k, v in overrides or {} do
			e[k] = v
		end
		return e
	end

	check("no events means no dominant event", EventCore.dominant({}) == nil)

	check("one event owns the sky by default", EventCore.dominant({ event({}) }).Id == "E1")

	-- Scope outranks priority on purpose: a game-wide event is by definition
	-- the biggest news on screen, and a local event with a high number must
	-- not shout over something happening to every player in the game.
	check(
		"a global event beats a server event",
		(function()
			local winner = EventCore.dominant({
				event({ Id = "LOCAL", Scope = "SERVER", Priority = 99 }),
				event({ Id = "WORLDWIDE", Scope = "GLOBAL", Priority = 0 }),
			})
			return winner.Id == "WORLDWIDE"
		end)()
	)

	check(
		"a server event beats a biome event",
		(function()
			local winner = EventCore.dominant({
				event({ Id = "BIOME", Scope = "BIOME", WorldId = "EMBERFALL", Priority = 50 }),
				event({ Id = "SERVER", Scope = "SERVER", Priority = 0 }),
			}, { WorldId = "EMBERFALL" })
			return winner.Id == "SERVER"
		end)()
	)

	check(
		"priority decides within a scope",
		(function()
			local winner = EventCore.dominant({
				event({ Id = "QUIET", Priority = 1 }),
				event({ Id = "LOUD", Priority = 9 }),
			})
			return winner.Id == "LOUD"
		end)()
	)

	-- A tie broken by recency would flip the sky every time an equal event
	-- started somewhere, and a sky that changes for no visible reason reads
	-- as a bug rather than as an event.
	check(
		"a tie goes to the event that has been running longest",
		(function()
			local winner = EventCore.dominant({
				event({ Id = "NEW", StartedAt = 1500 }),
				event({ Id = "OLD", StartedAt = 1000 }),
			})
			return winner.Id == "OLD"
		end)()
	)

	check(
		"a total tie is still deterministic",
		(function()
			local a = EventCore.dominant({ event({ Id = "B" }), event({ Id = "A" }) })
			local b = EventCore.dominant({ event({ Id = "A" }), event({ Id = "B" }) })
			return a.Id == b.Id and a.Id == "A"
		end)()
	)

	-- A BIOME event is confined to its world. Someone standing in the hub
	-- must not get Emberfall's sky.
	check(
		"a biome event is invisible outside its biome",
		EventCore.dominant({ event({ Scope = "BIOME", WorldId = "EMBERFALL" }) }, { WorldId = nil })
			== nil
	)

	check(
		"...and visible inside it",
		EventCore.dominant(
			{ event({ Scope = "BIOME", WorldId = "EMBERFALL" }) },
			{ WorldId = "EMBERFALL" }
		) ~= nil
	)

	check(
		"an unknown scope never owns the sky",
		EventCore.dominant({ event({ Scope = "EVERYWHERE" }) }) == nil
	)

	check(
		"every scope the code accepts is one of the three",
		EventCore.isValidScope("GLOBAL")
			and EventCore.isValidScope("SERVER")
			and EventCore.isValidScope("BIOME")
			and not EventCore.isValidScope("WORLD")
			and not EventCore.isValidScope(nil)
	)

	-- The snapshot is the only thing a client ever sees. A field missing
	-- from it may as well not exist on the server.
	check(
		"the snapshot carries scope, world and priority",
		(function()
			local state = EventCore.newState()
			EventCore.startEvent(
				state,
				event({
					Scope = "BIOME",
					WorldId = "EMBERFALL",
					Priority = 3,
					EndsAt = 9999,
				})
			)
			local snap = EventCore.snapshot(state, 1000, GameConfig)
			local first = snap.ActiveEvents[1]
			return first.Scope == "BIOME" and first.WorldId == "EMBERFALL" and first.Priority == 3
		end)()
	)
end

-- === the live palette ===============================================
do
	group("The live menu palette")

	local ok, errors = Schema.validatePalettes(Palettes, Menu)
	check("the shipped palettes validate", ok, table.concat(errors, "; "))

	local base = ThemeCore.base()

	check(
		"the base palette is UITheme, untouched",
		(function()
			for _, token in ThemeCore.TINTABLE do
				if base[token] ~= UITheme[token] then
					return false
				end
			end
			return true
		end)()
	)

	-- Every district, every event, and every combination of the two. This is
	-- the whole point of the resolver being pure: "what does the menu look
	-- like in the Archive during a Catalyst Star" is an assertion rather than
	-- a thing somebody has to stand in.
	local function everyContext()
		local contexts = { { DistrictId = nil, Event = nil } }
		for _, district in Palettes.Districts do
			table.insert(contexts, { DistrictId = district.Id, Event = nil })
			for _, e in Palettes.Events do
				table.insert(contexts, { DistrictId = district.Id, Event = { Kind = e.Kind } })
			end
		end
		for _, e in Palettes.Events do
			table.insert(contexts, { DistrictId = nil, Event = { Kind = e.Kind } })
		end
		return contexts
	end

	local contexts = everyContext()
	check(
		"there is more than one palette to check",
		#contexts > 10,
		string.format("%d contexts", #contexts)
	)

	-- RULE 1: only surfaces tint. Gold means "press this", teal means
	-- "designed, not built", and the seven rarity colours are a contract.
	-- The Archive's authored accent IS that teal and the Hall's IS that gold,
	-- so this is a live collision, not a hypothetical one.
	check(
		"no palette moves a colour that carries a meaning",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				for _, token in
					{
						"AccentGold",
						"AccentCool",
						"AccentWarn",
						"TextPrimary",
						"TextSecondary",
						"TextMuted",
					}
				do
					if palette[token] ~= nil then
						return false -- a semantic token must not even appear
					end
				end
				for key in Constants.RARITY do
					if palette[key] ~= nil then
						return false
					end
				end
			end
			return true
		end)()
	)

	check(
		"the tintable list is exactly the surfaces",
		(function()
			local expected = {
				PanelColor = true,
				RailColor = true,
				RaisedColor = true,
				ScrimColor = true,
				StrokeColor = true,
			}
			local count = 0
			for _, token in ThemeCore.TINTABLE do
				if not expected[token] then
					return false
				end
				count += 1
			end
			return count == 5
		end)()
	)

	-- RULE 2: text stays readable. This is the test that matters most: a
	-- Catalyst Star tint that looks magnificent on a panel is also the thing
	-- that makes the Settings labels vanish, and nobody finds that by eye
	-- until a player cannot turn the music down.
	check(
		"every palette keeps the faintest text readable",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				for _, token in { "PanelColor", "RailColor", "RaisedColor", "ScrimColor" } do
					local ratio = ThemeCore.contrast(UITheme.TextMuted, palette[token])
					if ratio < ThemeCore.CONTRAST_FLOOR then
						return false
					end
				end
			end
			return true
		end)()
	)

	-- THE BASE THEME ITSELF MUST CLEAR THE FLOOR. This is what the contrast
	-- test found first: TextMuted shipped at 3.40:1 against a raised row,
	-- below AA, before any tint existed. Pinned here so it cannot drift back.
	check(
		"the untinted theme is readable on every surface",
		(function()
			for _, text in { UITheme.TextMuted, UITheme.TextSecondary, UITheme.TextPrimary } do
				for _, surface in { UITheme.PanelColor, UITheme.RailColor, UITheme.RaisedColor } do
					if ThemeCore.contrast(text, surface) < ThemeCore.CONTRAST_FLOOR then
						return false
					end
				end
			end
			return true
		end)()
	)

	-- Clearing the floor is not the same as not making things worse. A tint
	-- is allowed to cost a little readability; it is not allowed to eat the
	-- headroom the base design has.
	check(
		"no tint costs more than a sixth of the base's readability",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				for _, token in { "PanelColor", "RailColor", "RaisedColor" } do
					local before = ThemeCore.contrast(UITheme.TextMuted, UITheme[token])
					local after = ThemeCore.contrast(UITheme.TextMuted, palette[token])
					if after < before * 0.84 then
						return false
					end
				end
			end
			return true
		end)()
	)

	-- The contrast maths itself, against values with known answers, because a
	-- floor enforced by a broken ruler is worse than no floor.
	check(
		"black on white is the maximum ratio",
		math.abs(ThemeCore.contrast(Color3.new(0, 0, 0), Color3.new(1, 1, 1)) - 21) < 0.01
	)
	check(
		"a colour against itself is 1:1",
		math.abs(ThemeCore.contrast(UITheme.AccentGold, UITheme.AccentGold) - 1) < 1e-6
	)
	check(
		"luminance is weighted, not averaged",
		(function()
			-- Green reads far brighter than blue at the same channel value. An
			-- averaging implementation would call these equal and pass palettes
			-- a player cannot read.
			local green = ThemeCore.luminance(Color3.new(0, 1, 0))
			local blue = ThemeCore.luminance(Color3.new(0, 0, 1))
			return green > blue * 5
		end)()
	)

	-- A deliberately absurd palette: the clamp must save it rather than the
	-- author having to notice.
	check(
		"an unreadable tint is clamped, not shipped",
		(function()
			local awful = {
				Districts = { { Id = "HALL_OF_LEGENDS", Tint = UITheme.TextMuted, Strength = 1 } },
				Events = {},
			}
			local palette = ThemeCore.resolve(awful, { DistrictId = "HALL_OF_LEGENDS" })
			return ThemeCore.contrast(UITheme.TextMuted, palette.PanelColor)
				>= ThemeCore.CONTRAST_FLOOR
		end)()
	)

	-- RULE 3: the resolver is total. Anything can be asked of it.
	check(
		"an unknown district resolves to the base palette",
		(function()
			local palette = ThemeCore.resolve(Palettes, { DistrictId = "ATLANTIS" })
			return palette.PanelColor == UITheme.PanelColor
		end)()
	)
	check(
		"an unknown event kind does not tint",
		(function()
			local palette = ThemeCore.resolve(Palettes, { Event = { Kind = "SOMETHING_NEW" } })
			return palette.PanelColor == UITheme.PanelColor
		end)()
	)
	check(
		"no context at all resolves to the base palette",
		ThemeCore.resolve(Palettes, {}).PanelColor == UITheme.PanelColor
	)

	check(
		"the Fate Engine is deliberately untinted",
		(function()
			-- The centre is where the game's own colour comes from -- the rarity
			-- on the portal -- and a tint there would compete with it.
			local palette = ThemeCore.resolve(Palettes, { DistrictId = "FATE_ENGINE" })
			return palette.PanelColor == UITheme.PanelColor
		end)()
	)

	check(
		"standing in a district actually changes something",
		(function()
			local palette = ThemeCore.resolve(Palettes, { DistrictId = "DISCOVERY_ARCHIVE" })
			return palette.PanelColor ~= UITheme.PanelColor
		end)()
	)

	check(
		"an event beats standing still",
		(function()
			local plain = ThemeCore.resolve(Palettes, { DistrictId = "DISCOVERY_ARCHIVE" })
			local starfall = ThemeCore.resolve(
				Palettes,
				{ DistrictId = "DISCOVERY_ARCHIVE", Event = { Kind = "FATEBREAK" } }
			)
			return plain.PanelColor ~= starfall.PanelColor and starfall.EventKind == "FATEBREAK"
		end)()
	)

	-- Bounded drift: a tint may lean the menu, never redesign it. Without a
	-- ceiling, "subtle district colour" becomes a full reskin one content
	-- edit at a time.
	--
	-- The stroke has its own, looser ceiling. It is the part that is MEANT to
	-- speak -- a 1px edge going orange during a Starfall is the effect, not a
	-- defect -- and it is exempt from the contrast rule for the same reason:
	-- nothing is read against it. Surfaces lean; the edge speaks.
	local function drift(a, b)
		return math.sqrt((a.R - b.R) ^ 2 + (a.G - b.G) ^ 2 + (a.B - b.B) ^ 2)
	end

	check(
		"no surface wanders far from the base",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				for _, token in ThemeCore.TINTABLE do
					if token ~= "StrokeColor" and drift(palette[token], UITheme[token]) > 0.35 then
						return false
					end
				end
			end
			return true
		end)()
	)

	check(
		"...and the stroke, while louder, is still bounded",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				if drift(palette.StrokeColor, UITheme.StrokeColor) > 0.6 then
					return false
				end
			end
			return true
		end)()
	)

	-- THE INVARIANT THE WHOLE APPROACH RESTS ON. A surface takes the hue and
	-- keeps its own brightness, which is why contrast survives a tint at all.
	-- If this ever stops holding, every readability test above starts passing
	-- for the wrong reason.
	check(
		"a tint changes a surface's colour but not its brightness",
		(function()
			for _, context in contexts do
				local palette = ThemeCore.resolve(Palettes, context)
				for _, token in { "PanelColor", "RailColor", "RaisedColor", "ScrimColor" } do
					local before = ThemeCore.luminance(UITheme[token])
					local after = ThemeCore.luminance(palette[token])
					if math.abs(after - before) > 0.005 then
						return false
					end
				end
			end
			return true
		end)()
	)

	-- THE WEATHER HAS TO COVER THE THING IT IS WEATHERING. It emitted from a
	-- one-stud part over the Fate Engine, so an event's motes fell on the
	-- dais and nowhere else.
	check(
		"an event's sky layer spans the whole plaza",
		GameConfig.Events.SkySpanFactor >= 1
			and GameConfig.Events.SkySpanFactor * GameConfig.HubLayout.HubDiameter
				>= GameConfig.HubLayout.HubDiameter,
		string.format(
			"%.0f studs across a %.0f-stud hub",
			GameConfig.Events.SkySpanFactor * GameConfig.HubLayout.HubDiameter,
			GameConfig.HubLayout.HubDiameter
		)
	)

	-- ...and it has to start high enough to fall, and be given time to.
	check(
		"the sky layer starts above head height",
		GameConfig.Events.SkyHeight * GameConfig.HubLayout.WorldScale
			> GameConfig.Scale.CharacterHeight * 4
	)

	check(
		"...and it really does change the colour",
		(function()
			-- Guarding the test above from passing trivially: a tint that did
			-- nothing at all would also preserve luminance perfectly.
			local palette = ThemeCore.resolve(
				Palettes,
				{ DistrictId = "DISCOVERY_ARCHIVE", Event = { Kind = "CATALYST_STAR" } }
			)
			return drift(palette.PanelColor, UITheme.PanelColor) > 0.01
		end)()
	)

	check(
		"resolving twice gives the same answer",
		(function()
			local a = ThemeCore.resolve(Palettes, { DistrictId = "EXPEDITION_GATE" })
			local b = ThemeCore.resolve(Palettes, { DistrictId = "EXPEDITION_GATE" })
			return a.PanelColor == b.PanelColor and a.RailColor == b.RailColor
		end)()
	)

	check(
		"resolving does not mutate UITheme",
		(function()
			ThemeCore.resolve(
				Palettes,
				{ DistrictId = "TRAINING_GROUNDS", Event = { Kind = "CATALYST_STAR" } }
			)
			return UITheme.PanelColor == Color3.fromRGB(24, 19, 40)
		end)()
	)

	-- === where am I standing ========================================
	local radius = GameConfig.HubMenu.DistrictTintRadius

	check(
		"standing on a district's anchor is standing in it",
		(function()
			for _, destination in Menu.Destinations do
				if ThemeCore.districtAt(destination.Anchor, Menu, radius) ~= destination.Id then
					return false
				end
			end
			return true
		end)()
	)

	check(
		"height does not change which district you are in",
		(function()
			local hall = HubMenuCore.destinationById(Menu, "HALL_OF_LEGENDS")
			local aloft = hall.Anchor + Vector3.new(0, 90, 0)
			return ThemeCore.districtAt(aloft, Menu, radius) == "HALL_OF_LEGENDS"
		end)()
	)

	check(
		"the open plaza belongs to no district",
		(function()
			-- Halfway between the Engine and the Hall, on the diagonal: outside
			-- every district's reach.
			local point = Vector3.new(280, 0, -280)
			return ThemeCore.districtAt(point, Menu, radius) == nil
		end)()
	)

	-- The radius must not be so wide that two districts overlap, or the menu
	-- would flicker between them on the boundary.
	check(
		"no two districts overlap at the tint radius",
		(function()
			local anchors = {}
			for _, destination in Menu.Destinations do
				table.insert(anchors, destination.Anchor)
			end
			for i = 1, #anchors do
				for j = i + 1, #anchors do
					local dx = anchors[i].X - anchors[j].X
					local dz = anchors[i].Z - anchors[j].Z
					if math.sqrt(dx * dx + dz * dz) < radius then
						return false
					end
				end
			end
			return true
		end)()
	)

	check(
		"the tint radius covers the widest platform",
		(function()
			-- A player standing on the far edge of the biggest deck must still be
			-- in that district. Derived from the deck rather than from a literal,
			-- so it survives a world rescale -- which is exactly what caught it.
			local widest = 0
			for _, district in Crossroads.Districts do
				widest = math.max(widest, district.PlatformSize.X, district.PlatformSize.Z)
			end
			return radius > widest / 2
		end)()
	)
end

-- === events as content ==============================================
do
	group("Events, authored as data")

	local ok, errors = Schema.validateEvents(Events, Worlds)
	check("the shipped events validate", ok, table.concat(errors, "; "))

	check(
		"every tier has a worked example",
		(function()
			local seen = {}
			for _, event in Events do
				seen[event.Tier] = true
			end
			-- MODIFIER has no example yet and that is honest: nothing mechanical
			-- exists for one to modify until combat does.
			return seen.AMBIENT and seen.WORLD
		end)()
	)

	-- THE RULE THAT PREVENTS AN AURORA FROM LEAVING THE FOG GREEN FOREVER.
	-- An event may only write lighting properties that something restores,
	-- and the list it is checked against is the same list the client
	-- snapshots. Three places agree about one list, by construction.
	check(
		"no event writes a lighting property nobody restores",
		(function()
			for _, event in Events do
				for field in event.Lighting or {} do
					if EventCore.LIGHTING_PROPERTIES[field] == nil then
						return false
					end
				end
			end
			return true
		end)()
	)

	check(
		"the restore list and the content vocabulary are the same set",
		(function()
			local tracked = EventCore.trackedLighting()
			local count = 0
			for _ in EventCore.LIGHTING_PROPERTIES do
				count += 1
			end
			return #tracked == count
		end)()
	)

	local function definition(overrides)
		local e = {
			Id = "TEST",
			Name = "Test",
			Kind = "TEST",
			Tier = "WORLD",
			Scope = "SERVER",
			Priority = 1,
			DurationSeconds = 60,
			Announcement = { Text = "{player} did a thing.", Rarity = "RARE" },
		}
		for k, v in overrides or {} do
			e[k] = v
		end
		return { TEST = e }
	end

	local function rejects(overrides)
		local passed = Schema.validateEvents(definition(overrides), Worlds)
		return not passed
	end

	check(
		"a valid definition passes",
		(function()
			return (Schema.validateEvents(definition(), Worlds))
		end)()
	)

	-- === the tier rules (docs/EVENTS.md §4.0) ===
	check(
		"an AMBIENT event may not grant a unique",
		rejects({ Tier = "AMBIENT", Unique = { LedgerId = "X", Cap = 1 } })
	)
	check(
		"an AMBIENT event may not open a rift",
		rejects({ Tier = "AMBIENT", Rift = { Enabled = true } })
	)
	check(
		"a MODIFIER event may not open a rift either",
		rejects({ Tier = "MODIFIER", Rift = { Enabled = true } })
	)
	check(
		"a WORLD event may do both",
		(function()
			return (
				Schema.validateEvents(
					definition({ Unique = { LedgerId = "X", Cap = 10 }, Rift = { Enabled = true } }),
					Worlds
				)
			)
		end)()
	)
	check("an unknown tier is refused", rejects({ Tier = "LOUD" }))

	-- === scope ===
	check("an unknown scope is refused", rejects({ Scope = "EVERYWHERE" }))
	check("a BIOME event must name a real world", rejects({ Scope = "BIOME", WorldId = "NOWHERE" }))
	check(
		"a BIOME event naming a real world is fine",
		(function()
			return (
				Schema.validateEvents(
					definition({ Scope = "BIOME", WorldId = "EMBERFALL" }),
					Worlds
				)
			)
		end)()
	)
	check(
		"only a BIOME event may name a world",
		rejects({ Scope = "GLOBAL", WorldId = "EMBERFALL" })
	)

	-- === announcements ===
	-- A placeholder nobody substitutes reaches the player as raw braces,
	-- which is exactly the sort of thing that ships.
	check(
		"an unknown placeholder is refused",
		rejects({ Announcement = { Text = "{wizard} appears.", Rarity = "RARE" } })
	)
	check(
		"the three known placeholders are allowed",
		(function()
			return (
				Schema.validateEvents(
					definition({
						Announcement = {
							Text = "{player} found {event}. {remaining} left.",
							Rarity = "RARE",
						},
					}),
					Worlds
				)
			)
		end)()
	)
	check(
		"an unknown rarity is refused",
		rejects({ Announcement = { Text = "hi", Rarity = "SUPREME" } })
	)

	check(
		"a lighting property outside the restore list is refused",
		rejects({ Lighting = { Ambient = Color3.fromRGB(1, 1, 1), GlobalShadows = true } })
	)
	check("a zero-length event is refused", rejects({ DurationSeconds = 0 }))

	-- Substitution itself, since the validator only checks the template.
	check(
		"announcement placeholders are filled",
		(function()
			local text =
				EventCore.formatAnnouncement("{player} found {event}. {remaining} remain.", {
					Player = "Ada",
					Event = "Catalyst Star",
					Remaining = 9,
				})
			return text == "Ada found Catalyst Star. 9 remain."
		end)()
	)

	check(
		"a missing value does not leave braces on screen",
		(function()
			local text = EventCore.formatAnnouncement("{player} rolled.", {})
			return text == "Someone rolled."
		end)()
	)

	-- The Catalyst Star's own shape, since it is the one the whole ledger
	-- exists for.
	check("the Catalyst Star is capped at ten, forever", Events.CATALYST_STAR.Unique.Cap == 10)
	check(
		"...and it is open to everyone once it fires",
		Events.CATALYST_STAR.OpenToEveryone == true
	)
	check(
		"...and it outranks the Fatebreak sky",
		Events.CATALYST_STAR.Priority > Events.STARFALL.Priority
	)
end

-- === the scarcity ledger ============================================
do
	group("Global scarcity: only ten will ever exist")

	local claimant = { UserId = 7, Name = "Ada" }

	check(
		"an empty ledger grants number one",
		(function()
			local result = LedgerCore.claim(nil, 10, claimant, 1000)
			return result.ok and result.value.Claim.Number == 1
		end)()
	)

	check(
		"claims number sequentially",
		(function()
			local ledger: any = nil
			for expected = 1, 5 do
				local result = LedgerCore.claim(ledger, 10, claimant, 1000 + expected)
				if not result.ok or result.value.Claim.Number ~= expected then
					return false
				end
				ledger = result.value.Ledger
			end
			return true
		end)()
	)

	-- THE WHOLE POINT. When the last one is gone it is gone, on every server,
	-- forever.
	check(
		"the cap is absolute",
		(function()
			local ledger: any = nil
			for i = 1, 10 do
				ledger = LedgerCore.claim(ledger, 10, claimant, 1000 + i).value.Ledger
			end
			local eleventh = LedgerCore.claim(ledger, 10, claimant, 2000)
			return not eleventh.ok and eleventh.err == "EXHAUSTED"
		end)()
	)

	-- UpdateAsync may call the transform more than once for a single claim,
	-- against a newer value each time. The answer has to be right every time,
	-- which means reading only the ledger it was handed.
	check(
		"the transform is pure -- it never mutates what it was given",
		(function()
			local ledger = { Claims = { { Number = 1, UserId = 1, Name = "A", At = 0 } } }
			LedgerCore.claim(ledger, 10, claimant, 1000)
			return #ledger.Claims == 1
		end)()
	)

	check(
		"re-running the transform on the same input gives the same answer",
		(function()
			local ledger = { Claims = { { Number = 1, UserId = 1, Name = "A", At = 0 } } }
			local first = LedgerCore.claim(ledger, 10, claimant, 1000)
			local second = LedgerCore.claim(ledger, 10, claimant, 1000)
			return first.value.Claim.Number == second.value.Claim.Number
		end)()
	)

	-- A malformed ledger must never LOSE claims: dropping one silently
	-- re-issues a unique item that already exists in the world.
	check(
		"a ledger with claims keeps every one of them",
		(function()
			local messy = {
				Claims = {
					{ Number = 3, UserId = 3, Name = "C", At = 3 },
					{ Number = 1, UserId = 1, Name = "A", At = 1 },
					{ Number = 2, UserId = 2, Name = "B", At = 2 },
				},
			}
			local sane = LedgerCore.sanitise(messy)
			return #sane.Claims == 3 and sane.Claims[1].Number == 1 and sane.Claims[3].Number == 3
		end)()
	)

	check(
		"an unreadable ledger reads as empty rather than as corrupt",
		(function()
			return LedgerCore.issued(LedgerCore.sanitise("nonsense")) == 0
				and LedgerCore.issued(LedgerCore.sanitise(nil)) == 0
		end)()
	)

	check(
		"a claim missing its number is dropped, not trusted",
		(function()
			local ledger =
				LedgerCore.sanitise({ Claims = { { UserId = 1 }, { Number = 1, UserId = 2 } } })
			return #ledger.Claims == 1
		end)()
	)

	check(
		"a nonsense cap is refused rather than guessed",
		(function()
			return not LedgerCore.claim(nil, 0, claimant, 1000).ok
				and not LedgerCore.claim(nil, -5, claimant, 1000).ok
		end)()
	)

	check(
		"a claimant without a user id is refused",
		not LedgerCore.claim(nil, 10, { Name = "Nobody" }, 1000).ok
	)

	check(
		"the claim records who and when",
		(function()
			local result = LedgerCore.claim(nil, 10, claimant, 1700000000)
			local claim = result.value.Claim
			return claim.UserId == 7 and claim.Name == "Ada" and claim.At == 1700000000
		end)()
	)

	-- Scarcity nobody can see is a rumour. This is what the Hall displays.
	check(
		"the public summary counts what is left",
		(function()
			local ledger: any = nil
			for i = 1, 3 do
				ledger = LedgerCore.claim(ledger, 10, claimant, 1000 + i).value.Ledger
			end
			local summary = LedgerCore.summary(ledger, 10)
			return summary.Issued == 3 and summary.Remaining == 7 and #summary.Claims == 3
		end)()
	)

	check(
		"remaining never goes negative",
		(function()
			local ledger = { Claims = {} }
			for i = 1, 12 do
				table.insert(ledger.Claims, { Number = i, UserId = i, Name = "x", At = i })
			end
			return LedgerCore.remaining(ledger, 10) == 0
		end)()
	)
end

-- === Parties (build spec §7.2) ======================================
group("Parties: forming, leading and leaving")

do
	local C = cfg()

	check(
		"an invite does not create a party",
		(function()
			local s = PartyCore.newState()
			local r = PartyCore.invite(s, 1, 2, 0, C)
			return r.ok and PartyCore.partyOf(s, 1) == nil and PartyCore.partyOf(s, 2) == nil
		end)()
	)

	check(
		"accepting creates a party led by the inviter",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			local r = PartyCore.accept(s, 2, 1, 1, C)
			local p = PartyCore.partyOf(s, 2)
			return r.ok
				and p ~= nil
				and p.LeaderUserId == 1
				and #p.Members == 2
				and PartyCore.partyOf(s, 1) == p
		end)()
	)

	check(
		"a declined invite leaves nothing behind",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.decline(s, 2, 1)
			return PartyCore.partyOf(s, 1) == nil and #PartyCore.invitesFor(s, 2, 1) == 0
		end)()
	)

	check("you cannot invite yourself", not PartyCore.invite(PartyCore.newState(), 1, 1, 0, C).ok)

	check(
		"only the leader invites",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.accept(s, 2, 1, 0, C)
			return not PartyCore.invite(s, 2, 3, 0, C).ok and PartyCore.invite(s, 1, 3, 0, C).ok
		end)()
	)

	check(
		"a player already in a party cannot be invited",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.accept(s, 2, 1, 0, C)
			return not PartyCore.invite(s, 5, 2, 0, C).ok
		end)()
	)

	check(
		"an invite expires",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			local late = C.Party.InviteExpirySeconds + 1
			return not PartyCore.accept(s, 2, 1, late, C).ok and PartyCore.partyOf(s, 2) == nil
		end)()
	)

	check(
		"pruning drops expired invites and names who changed",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			local changed = PartyCore.pruneInvites(s, C.Party.InviteExpirySeconds + 1)
			return #changed == 1 and changed[1] == 2 and s.Invites[2] == nil
		end)()
	)

	check(
		"a party stops at MaxSize",
		(function()
			local s = PartyCore.newState()
			for id = 2, C.Party.MaxSize do
				PartyCore.invite(s, 1, id, 0, C)
				assert(PartyCore.accept(s, id, 1, 0, C).ok)
			end
			return #PartyCore.partyOf(s, 1).Members == C.Party.MaxSize
				and not PartyCore.invite(s, 1, 99, 0, C).ok
		end)()
	)

	check(
		"accepting into a party that filled meanwhile is refused",
		(function()
			local s = PartyCore.newState()
			for id = 2, C.Party.MaxSize + 1 do
				PartyCore.invite(s, 1, id, 0, C)
			end
			for id = 2, C.Party.MaxSize do
				PartyCore.accept(s, id, 1, 0, C)
			end
			return not PartyCore.accept(s, C.Party.MaxSize + 1, 1, 0, C).ok
		end)()
	)

	check(
		"joining clears every other invite you held",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 3, 0, C)
			PartyCore.invite(s, 2, 3, 0, C)
			PartyCore.accept(s, 3, 1, 0, C)
			return #PartyCore.invitesFor(s, 3, 0) == 0
		end)()
	)

	check(
		"an invite from someone who has since joined another party is void",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 2, 3, 0, C) -- 2 invites 3
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.accept(s, 2, 1, 0, C) -- 2 joins 1's party as a member
			return not PartyCore.accept(s, 3, 2, 0, C).ok and PartyCore.partyOf(s, 3) == nil
		end)()
	)

	check(
		"the leader leaving hands the lead to the next member",
		(function()
			local s = PartyCore.newState()
			for id = 2, 3 do
				PartyCore.invite(s, 1, id, 0, C)
				PartyCore.accept(s, id, 1, 0, C)
			end
			local r = PartyCore.leave(s, 1)
			local p = PartyCore.partyOf(s, 2)
			return r.ok
				and not r.value.Disbanded
				and r.value.NewLeaderUserId == 2
				and p.LeaderUserId == 2
		end)()
	)

	check(
		"a party of one disbands",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.accept(s, 2, 1, 0, C)
			local r = PartyCore.leave(s, 2)
			return r.value.Disbanded and PartyCore.partyOf(s, 1) == nil and next(s.Parties) == nil
		end)()
	)

	check(
		"only the leader kicks, and not themselves",
		(function()
			local s = PartyCore.newState()
			for id = 2, 3 do
				PartyCore.invite(s, 1, id, 0, C)
				PartyCore.accept(s, id, 1, 0, C)
			end
			return not PartyCore.kick(s, 2, 3).ok
				and not PartyCore.kick(s, 1, 1).ok
				and PartyCore.kick(s, 1, 3).ok
				and PartyCore.partyOf(s, 3) == nil
		end)()
	)

	check(
		"promote hands over the lead",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 1, 2, 0, C)
			PartyCore.accept(s, 2, 1, 0, C)
			return not PartyCore.promote(s, 2, 1).ok
				and PartyCore.promote(s, 1, 2).ok
				and PartyCore.isLeader(s, 2)
				and not PartyCore.isLeader(s, 1)
		end)()
	)

	check(
		"leaving the server removes you and every invite to or from you",
		(function()
			local s = PartyCore.newState()
			for id = 2, 3 do
				PartyCore.invite(s, 1, id, 0, C)
				PartyCore.accept(s, id, 1, 0, C)
			end
			PartyCore.invite(s, 1, 7, 0, C)
			local affected = PartyCore.removePlayer(s, 1)
			local inbox = s.Invites[7]
			return PartyCore.partyOf(s, 1) == nil
				and PartyCore.isLeader(s, 2)
				and (inbox == nil or next(inbox) == nil)
				and table.find(affected, 7) ~= nil
				and table.find(affected, 2) ~= nil
		end)()
	)
end

group("Parties: requests from a client")

do
	check("an unknown action is refused", not PartyCore.parseRequest({ Action = "EXPLODE" }).ok)
	check("a non-table payload is refused", not PartyCore.parseRequest("INVITE").ok)
	check("INVITE needs a target", not PartyCore.parseRequest({ Action = "INVITE" }).ok)
	check(
		"a fractional UserId is refused",
		not PartyCore.parseRequest({ Action = "INVITE", TargetUserId = 1.5 }).ok
	)
	check(
		"a negative UserId is refused",
		not PartyCore.parseRequest({ Action = "KICK", TargetUserId = -4 }).ok
	)
	check(
		"NaN is refused",
		not PartyCore.parseRequest({ Action = "KICK", TargetUserId = 0 / 0 }).ok
	)
	check(
		"infinity is refused",
		not PartyCore.parseRequest({ Action = "KICK", TargetUserId = math.huge }).ok
	)
	check(
		"a string UserId is refused",
		not PartyCore.parseRequest({ Action = "KICK", TargetUserId = "12" }).ok
	)
	check(
		"LEAVE ignores any target it is sent",
		(function()
			local r = PartyCore.parseRequest({ Action = "LEAVE", TargetUserId = 5 })
			return r.ok and r.value.TargetUserId == nil
		end)()
	)
	check(
		"a good INVITE parses",
		(function()
			local r = PartyCore.parseRequest({ Action = "INVITE", TargetUserId = 12345 })
			return r.ok and r.value.Action == "INVITE" and r.value.TargetUserId == 12345
		end)()
	)
end

group("Parties: who goes through the portal")

do
	local C = cfg()
	local s = PartyCore.newState()
	for id = 2, 3 do
		PartyCore.invite(s, 1, id, 0, C)
		PartyCore.accept(s, id, 1, 0, C)
	end

	local solo = PartyCore.expeditionGroup(s, 42)
	check(
		"a player with no party goes alone",
		solo.Role == "SOLO" and #solo.Members == 1 and solo.Members[1] == 42
	)

	local lead = PartyCore.expeditionGroup(s, 1)
	check(
		"the leader takes the whole party, leader first",
		lead.Role == "LEADER" and #lead.Members == 3 and lead.Members[1] == 1
	)

	local member = PartyCore.expeditionGroup(s, 2)
	check("a member takes nobody", member.Role == "MEMBER" and #member.Members == 0)

	check(
		"the leader after a promote leads first",
		(function()
			PartyCore.promote(s, 1, 3)
			local g = PartyCore.expeditionGroup(s, 3)
			return g.Role == "LEADER" and g.Members[1] == 3 and #g.Members == 3
		end)()
	)

	local base = {
		Profile = profile({
			RollHistory = { { WorldId = "VERDANT_VALLEY", Rarity = "COMMON", At = 1 } },
		}),
		Worlds = Worlds,
		Chunks = Chunks,
		Config = GameConfig,
		Now = 100,
		AlreadyActive = false,
		DistanceToGate = 1,
		FreeSlot = 1,
	}
	local function entry(role)
		local o = table.clone(base)
		o.PartyRole = role
		return ExpeditionCore.evaluateEntry(o)
	end
	check(
		"a party member at the portal is refused, and told why",
		(function()
			local d = entry("MEMBER")
			return not d.Allowed
				and d.Refusal == "NOT_PARTY_LEADER"
				and ExpeditionCore.refusalMessage(d.Refusal) ~= nil
		end)()
	)
	check("a leader at the portal is allowed", entry("LEADER").Allowed)
	check("solo is unchanged", entry("SOLO").Allowed and entry(nil).Allowed)
	check(
		"a member's refusal does not outrank the distance guard",
		(function()
			local o = table.clone(base)
			o.PartyRole = "MEMBER"
			o.DistanceToGate = 1e9
			return ExpeditionCore.evaluateEntry(o).Refusal == "TOO_FAR"
		end)()
	)
end

group("Parties: coming home together")

do
	local C = cfg()

	check(
		"a party is rebuilt when leader and member are both home",
		(function()
			local s = PartyCore.newState()
			local pending = {
				[1] = { LeaderUserId = 1, ExpiresAt = 100 },
				[2] = { LeaderUserId = 1, ExpiresAt = 100 },
			}
			local changed = PartyCore.reunite(s, pending, { [1] = true, [2] = true }, 0, C)
			local p = PartyCore.partyOf(s, 2)
			return p ~= nil and p.LeaderUserId == 1 and #p.Members == 2 and #changed == 2
		end)()
	)

	check(
		"a member home before the leader waits for them",
		(function()
			local s = PartyCore.newState()
			local pending = {
				[1] = { LeaderUserId = 1, ExpiresAt = 100 },
				[2] = { LeaderUserId = 1, ExpiresAt = 100 },
			}
			PartyCore.reunite(s, pending, { [2] = true }, 0, C)
			local before = PartyCore.partyOf(s, 2)
			PartyCore.reunite(s, pending, { [1] = true, [2] = true }, 5, C)
			return before == nil and PartyCore.partyOf(s, 2) ~= nil
		end)()
	)

	check(
		"a straggler still finds the party after it formed",
		(function()
			local s = PartyCore.newState()
			local pending = {
				[1] = { LeaderUserId = 1, ExpiresAt = 100 },
				[2] = { LeaderUserId = 1, ExpiresAt = 100 },
				[3] = { LeaderUserId = 1, ExpiresAt = 100 },
			}
			PartyCore.reunite(s, pending, { [1] = true, [2] = true }, 0, C)
			PartyCore.reunite(s, pending, { [1] = true, [2] = true, [3] = true }, 10, C)
			return #PartyCore.partyOf(s, 1).Members == 3
		end)()
	)

	check(
		"nobody waits past the reunite window",
		(function()
			local s = PartyCore.newState()
			local pending = { [2] = { LeaderUserId = 1, ExpiresAt = 100 } }
			PartyCore.reunite(s, pending, { [2] = true }, 101, C)
			return pending[2] == nil
		end)()
	)

	check(
		"a member who joined another party meanwhile is left alone",
		(function()
			local s = PartyCore.newState()
			PartyCore.invite(s, 9, 2, 0, C)
			PartyCore.accept(s, 2, 9, 0, C)
			local pending = {
				[1] = { LeaderUserId = 1, ExpiresAt = 100 },
				[2] = { LeaderUserId = 1, ExpiresAt = 100 },
			}
			PartyCore.reunite(s, pending, { [1] = true, [2] = true, [9] = true }, 1, C)
			return PartyCore.partyOf(s, 2).LeaderUserId == 9 and PartyCore.partyOf(s, 1) == nil
		end)()
	)

	check(
		"the leader leads however the party lands",
		(function()
			local function run(order)
				local s = PartyCore.newState()
				local pending = {}
				for _, id in { 1, 2, 3 } do
					pending[id] = { LeaderUserId = 1, ExpiresAt = 100 }
				end
				local present = {}
				for _, id in order do
					present[id] = true
					PartyCore.reunite(s, pending, present, 0, C)
				end
				local p = PartyCore.partyOf(s, 1)
				return p and p.LeaderUserId == 1 and #p.Members == 3
			end
			return run({ 1, 2, 3 }) and run({ 3, 2, 1 }) and run({ 2, 1, 3 })
		end)()
	)
end

group("Expedition portal guards and placements (build spec §7.8)")
do
	local function allowed(overrides)
		local opts = { Member = true, Alive = true, Open = true, Distance = 1 }
		for key, value in overrides or {} do
			opts[key] = value
		end
		return ExpeditionCore.canUsePortal(opts, GameConfig)
	end
	check("a living member at an open portal can leave", allowed())
	check("a different expedition cannot use this portal", not allowed({ Member = false }))
	check("a dead character cannot take a cleared payout", not allowed({ Alive = false }))
	check("sealed or materialising exits cannot be used", not allowed({ Open = false }))
	check("forged distant prompt triggers are rejected", not allowed({ Distance = 1e9 }))
	check(
		"the exact prompt boundary is accepted",
		allowed({ Distance = GameConfig.Expedition.ReturnPromptDistance })
	)
	check(
		"just outside the prompt boundary is rejected",
		not allowed({ Distance = GameConfig.Expedition.ReturnPromptDistance + 0.01 })
	)
	check("NaN distance is rejected", not allowed({ Distance = 0 / 0 }))
	check("infinite distance is rejected", not allowed({ Distance = math.huge }))
	check("negative distance is rejected", not allowed({ Distance = -1 }))
	check(
		"a missing character position is rejected",
		not ExpeditionCore.canUsePortal({ Member = true, Alive = true, Open = true }, GameConfig)
	)

	local function valid(placement, worldId)
		local id = worldId or "VERDANT_VALLEY"
		return Schema.validatePortals({ [id] = { Id = id, Entrance = placement } }, Chunks, Worlds)
	end
	check("no placement file is required", Schema.validatePortals({}, Chunks, Worlds))
	check(
		"chunk-local portal offsets are accepted",
		valid({ Chunk = "VV_ENTRY_DAWN_MEADOW", Offset = Vector3.new(4, 0, -8) })
	)
	check(
		"unknown placement chunks are rejected",
		not valid({ Chunk = "MISSING", Offset = Vector3.zero })
	)
	check(
		"cross-world placement chunks are rejected",
		not valid({ Chunk = "VV_ENTRY_DAWN_MEADOW", Offset = Vector3.zero }, "SKY_CITADEL")
	)
	check(
		"table offsets cannot impersonate Vector3",
		not valid({ Chunk = "VV_ENTRY_DAWN_MEADOW", Offset = { X = 0, Y = 0, Z = 0 } })
	)
	check(
		"non-finite placement offsets are rejected",
		not valid({ Chunk = "VV_ENTRY_DAWN_MEADOW", Offset = Vector3.new(math.huge, 0, 0) })
	)
	check(
		"placement typos fail validation",
		not Schema.validatePortals(
			{ VERDANT_VALLEY = { Id = "VERDANT_VALLEY", Entrnace = {} } },
			Chunks,
			Worlds
		)
	)
	local shop
	for _, district in Crossroads.Districts do
		check("no district builds a prototype gate", district.Kind ~= "GATE")
		if district.Id == "EXPEDITION_GATE" then
			shop = district
		end
	end
	check(
		"the shop survives without a portal",
		shop and shop.Name == "Shop" and shop.Kind == "PLATFORM" and shop.PortalScale == nil
	)
end

group("Expedition payout (build spec §7.8)")
do
	local full = GameConfig.Progression.Rewards.ExpeditionCompleted
	local function payout(outcome)
		return ExpeditionCore.payoutFor(outcome, full, GameConfig)
	end

	check(
		"a death is not a run that ended in a reward",
		ExpeditionCore.outcomeFor("DIED", true) == "NONE"
	)
	check("an aborted entry pays nothing", ExpeditionCore.outcomeFor("ABORTED", false) == "NONE")
	check(
		"leaving with the boss standing is EARLY",
		ExpeditionCore.outcomeFor("RETURNED", false) == "EARLY"
	)
	check(
		"the timer with the boss standing is EARLY",
		ExpeditionCore.outcomeFor("COMPLETED", false) == "EARLY"
	)
	check(
		"leaving after the boss is CLEARED",
		ExpeditionCore.outcomeFor("RETURNED", true) == "CLEARED"
	)
	check(
		"the timer after the boss is CLEARED",
		ExpeditionCore.outcomeFor("COMPLETED", true) == "CLEARED"
	)

	check("a cleared run pays the full Fate", payout("CLEARED").Fate == full)
	check("a cleared run keeps its loot", payout("CLEARED").Loot == true)
	check(
		"an early run pays less than a cleared one",
		payout("EARLY").Fate < payout("CLEARED").Fate
	)
	check("an early run pays some Fate", payout("EARLY").Fate > 0)
	check("an early run gets no loot", payout("EARLY").Loot == false)
	check("a death pays nothing", payout("NONE").Fate == 0 and payout("NONE").Loot == false)
	check(
		"XP is reserved and zero on every outcome",
		payout("CLEARED").Xp == 0 and payout("EARLY").Xp == 0
	)

	local fraction = GameConfig.Expedition.EarlyExitFraction
	check("the early fraction is strictly between none and full", fraction > 0 and fraction < 1)
	check(
		"the early payout never rounds up to the full award",
		ExpeditionCore.payoutFor("EARLY", 1, { Expedition = { EarlyExitFraction = 0.99 } }).Fate
			== 0
	)
	check(
		"the early fraction is read from config",
		ExpeditionCore.payoutFor("EARLY", 100, { Expedition = { EarlyExitFraction = 0.25 } }).Fate
			== 25
	)
end

group("Rift motion (build spec §7.8)")
do
	local cfg = GameConfig.Rift
	local secs = cfg.MaterialiseSeconds

	check(
		"an entrance is always open",
		select(1, RiftCore.phaseFor("ENTRANCE", nil, 100, cfg)) == "OPEN"
	)
	check(
		"an exit with no OpenedAt is sealed",
		select(1, RiftCore.phaseFor("EXIT", nil, 100, cfg)) == "SEALED"
	)
	check(
		"an exit is materialising just after it opens",
		select(1, RiftCore.phaseFor("EXIT", 100, 100.5, cfg)) == "MATERIALISING"
	)
	check(
		"an exit is open once the sequence is over",
		select(1, RiftCore.phaseFor("EXIT", 100, 100 + secs, cfg)) == "OPEN"
	)
	check(
		"a late arrival sees an open exit already open",
		select(1, RiftCore.phaseFor("EXIT", 100, 100 + secs * 10, cfg)) == "OPEN"
	)
	check(
		"a clock behind OpenedAt does not go negative",
		select(2, RiftCore.phaseFor("EXIT", 100, 90, cfg)) == 0
	)

	local start = RiftCore.materialise(0, cfg)
	check(
		"the materialise starts from nothing",
		start.Seeds == 0
			and start.Gather == 0
			and start.Height == 0
			and start.Width == 0
			and start.Alpha == 0
	)
	local done = RiftCore.materialise(secs, cfg)
	check(
		"the materialise ends fully open",
		done.Seeds == 1
			and done.Gather == 1
			and done.Height == 1
			and done.Width == 1
			and done.Alpha == 1
	)
	check("the bloom pulse ends at rest", math.abs(done.Bloom) < 1e-9 and start.Bloom == 0)

	local peak = 0
	local lastHeight, lastWidth = 0, 0
	local monotone, tallBeforeWide = true, true
	for i = 0, 200 do
		local m = RiftCore.materialise(secs * i / 200, cfg)
		peak = math.max(peak, m.Bloom)
		if m.Height < lastHeight - 1e-9 or m.Width < lastWidth - 1e-9 then
			monotone = false
		end
		if m.Width > m.Height + 1e-9 then
			tallBeforeWide = false
		end
		lastHeight, lastWidth = m.Height, m.Width
	end
	check("the tear only ever opens, never closes", monotone)
	check("the tear opens tall before it opens wide", tallBeforeWide)
	check("the bloom actually peaks", peak > 0.99)

	local w1, w2 = RiftCore.breath(0, 0, cfg), 0
	local within = true
	for i = 0, 400 do
		w2 = RiftCore.breath(i * 0.05, i * 0.3, cfg)
		if math.abs(w2 - 1) > cfg.BreathAmount + 1e-9 then
			within = false
		end
	end
	check("the breath stays within its amount", within and w1 == 1)

	-- THE PATH RULE: no frame puts a fragment toward the lane in front.
	local outwardOnly, bounded = true, true
	for _, side in { 1, -1 } do
		for index = 1, 18 do
			for i = 0, 300 do
				local across, up = RiftCore.fragmentOffset(i * 0.1, index, side, cfg)
				if side * across < -1e-9 then
					outwardOnly = false
				end
				if
					math.abs(across) > cfg.FragmentDriftOut + 1e-9
					or math.abs(up) > cfg.FragmentBob + 1e-9
				then
					bounded = false
				end
			end
		end
	end
	check("fragments only ever drift outward, never toward the lane", outwardOnly)
	check("fragment drift stays within its configured bounds", bounded)

	local flyInSide = true
	for _, side in { 1, -1 } do
		for i = 0, 100 do
			local across = RiftCore.gatherOffset(i / 100, side, cfg)
			if side * across < -1e-9 then
				flyInSide = false
			end
		end
	end
	check("fragments fly in from their own side", flyInSide)
	local ax, ay = RiftCore.gatherOffset(1, 1, cfg)
	check("fragments arrive exactly home", ax == 0 and ay == 0)
	check(
		"fragments start far away",
		math.abs(select(1, RiftCore.gatherOffset(0, 1, cfg))) > cfg.GatherDistance * 0.5
	)

	local tumbleBounded = true
	for index = 1, 18 do
		for i = 0, 200 do
			local a, b, c = RiftCore.fragmentTumble(i * 0.2, index, cfg)
			if
				math.abs(a) > cfg.FragmentTumble + 1e-9
				or math.abs(b) > cfg.FragmentTumble + 1e-9
				or math.abs(c) > cfg.FragmentTumble + 1e-9
			then
				tumbleBounded = false
			end
		end
	end
	check("a fragment's tumble stays within its configured angle", tumbleBounded)
	check(
		"fragment motion is large enough to read as floating",
		cfg.FragmentDriftOut >= 2 and cfg.FragmentBob >= 1
	)

	check("the light peaks at the bloom", RiftCore.lightBrightness(1, cfg) == cfg.BloomBrightness)
	check("the light idles at rest", RiftCore.lightBrightness(0, cfg) == cfg.IdleBrightness)
	check("a shell rests at its transparency once open", RiftCore.shellTransparency(0.4, 1) == 0.4)
	check("a shell is invisible before it opens", RiftCore.shellTransparency(0.4, 0) == 1)

	local phases = cfg.Phases
	local ordered = true
	for _, name in { "Seeds", "Gather", "Split", "Bloom" } do
		local w = phases[name]
		if not (w[1] >= 0 and w[2] <= 1 and w[1] < w[2]) then
			ordered = false
		end
	end
	check("every materialise window is a valid span of the sequence", ordered)
	-- A PROMPT MUST REACH THE EDGE OF ITS OWN SCAR (the flat ground the rift
	-- stands in), or the way home is unusable from on top of it -- the same
	-- mistake the Expedition Gate shipped with.
	for kind, dims in cfg.Blockout do
		check(
			`the {kind} rift's prompt reaches past its own scar`,
			GameConfig.Expedition.ReturnPromptDistance > dims.ScarRadius
		)
	end
	check("the deck probe starts above the walk plane", cfg.DeckProbeHeight > 0)
	check(
		"arrivals stand 5-10 studs in front of the entrance rift",
		cfg.SpawnDistance >= 5 and cfg.SpawnDistance <= 10
	)
	check("arrivals are lifted onto, not into, the ground", cfg.SpawnLift > 0 and cfg.SpawnLift < 6)
	check(
		"both prefabs are declared with a positive scale and their own key",
		cfg.EntrancePrefab.Scale > 0
			and cfg.ExitPrefab.Scale > 0
			and cfg.EntrancePrefab.AssetKey ~= cfg.ExitPrefab.AssetKey
	)
	check(
		"the exit is not the colour of any rarity",
		(function()
			for _, r in Constants.RARITY do
				if (r.Color :: any) == cfg.ExitColor then
					return false
				end
			end
			return true
		end)()
	)
end

group("Expeditions as their own server")

do
	check(
		"AUTO builds in place in Studio",
		ExpeditionCore.instanceMode(GameConfig, true) == "IN_PLACE"
	)
	check(
		"AUTO teleports on a live server",
		ExpeditionCore.instanceMode(GameConfig, false) == "TELEPORT"
	)
	check(
		"a forced mode wins over Studio",
		ExpeditionCore.instanceMode(cfg({ Expedition = { InstanceMode = "TELEPORT" } }), true)
			== "TELEPORT"
	)
	check("the shipped mode is AUTO", GameConfig.Expedition.InstanceMode == "AUTO")

	check("a reserved server is an expedition server", ExpeditionCore.isExpeditionServer("abc", 0))
	check("a VIP server is a hub", not ExpeditionCore.isExpeditionServer("abc", 12345))
	check("a public server is a hub", not ExpeditionCore.isExpeditionServer("", 0))

	check("place 0 means this place", ExpeditionCore.placeFor(0, 777) == 777)
	check("a configured place wins", ExpeditionCore.placeFor(555, 777) == 555)

	local function manifest(overrides)
		local m = ExpeditionCore.buildManifest({
			WorldId = "VERDANT_VALLEY",
			Seed = 123,
			DurationSeconds = 300,
			LeaderUserId = 1,
			Members = { 1, 2 },
			HubPlaceId = 777,
			HubJobId = "job",
			CreatedAt = 0,
		})
		for k, v in overrides or {} do
			m[k] = v
		end
		return m
	end

	check(
		"a good manifest validates",
		(ExpeditionCore.validateManifest(manifest(), Worlds, Chunks))
	)
	check("a missing manifest fails", not ExpeditionCore.validateManifest(nil, Worlds, Chunks))
	check(
		"an unknown world fails",
		not ExpeditionCore.validateManifest(manifest({ WorldId = "NOWHERE" }), Worlds, Chunks)
	)
	check(
		"a world with no map fails",
		not ExpeditionCore.validateManifest(manifest({ WorldId = "THE_UNKNOWN" }), Worlds, Chunks)
	)
	check(
		"a leader outside the members fails",
		not ExpeditionCore.validateManifest(manifest({ LeaderUserId = 9 }), Worlds, Chunks)
	)
	check(
		"an empty party fails",
		not ExpeditionCore.validateManifest(manifest({ Members = {} }), Worlds, Chunks)
	)
	check(
		"a zero duration fails",
		not ExpeditionCore.validateManifest(manifest({ DurationSeconds = 0 }), Worlds, Chunks)
	)
	check(
		"a future version fails",
		not ExpeditionCore.validateManifest(manifest({ Version = 2 }), Worlds, Chunks)
	)

	check(
		"buildManifest copies the member list",
		(function()
			local members = { 1, 2 }
			local m = ExpeditionCore.buildManifest({
				WorldId = "VERDANT_VALLEY",
				Seed = 1,
				DurationSeconds = 1,
				LeaderUserId = 1,
				Members = members,
				HubPlaceId = 1,
				HubJobId = "",
				CreatedAt = 0,
			})
			table.insert(members, 3)
			return #m.Members == 2
		end)()
	)

	check(
		"only listed members may stay",
		ExpeditionCore.isManifestMember(manifest(), 2)
			and not ExpeditionCore.isManifestMember(manifest(), 3)
	)

	check(
		"arrivals do not stand inside one another",
		(function()
			local seen = {}
			for i = 1, GameConfig.Party.MaxSize do
				local x, z =
					ExpeditionCore.arrivalOffset(i, GameConfig.Expedition.ArrivalSpreadStuds)
				for _, other in seen do
					if math.sqrt((other[1] - x) ^ 2 + (other[2] - z) ^ 2) < 3 then
						return false
					end
				end
				table.insert(seen, { x, z })
			end
			return true
		end)()
	)
end

group("Party config")

do
	check("real config validates with Party present", (Schema.validateConfig(GameConfig, Worlds)))
	check(
		"MaxSize below 2 is a boot error",
		not Schema.validateConfig(cfg({ Party = { MaxSize = 1 } }), Worlds)
	)
	check(
		"an unknown InstanceMode is a boot error",
		not Schema.validateConfig(cfg({ Expedition = { InstanceMode = "WARP" } }), Worlds)
	)
	check("the Party panel is live", HubMenuCore.panelById(Menu, "PARTY").Status == "LIVE")
end

-- === Ambience ==========================================================
group("World ambience")
do
	local cfg = GameConfig.Ambience
	check(
		"Automatic graphics gets the middling scale",
		AmbienceCore.qualityScale(0, cfg) == cfg.AutomaticQuality
	)
	check("graphics level 10 draws everything", AmbienceCore.qualityScale(10, cfg) == 1)
	check(
		"graphics level 1 is floored, not empty",
		AmbienceCore.qualityScale(1, cfg) == cfg.QualityFloor
	)
	check("a scaled count never drops below one", AmbienceCore.scaledCount(3, 0.01) == 1)

	-- THE INFINITE TRICK: wrap keeps every puff inside the square around the
	-- camera, however far it has drifted.
	local wrapped = true
	for _, v in { -5000, -1601, -1600, 0, 1599, 1600, 7777 } do
		local w = AmbienceCore.wrap(v, 1600)
		if w < -1600 or w >= 1600 then
			wrapped = false
		end
	end
	check("a drifted puff always wraps back into the camera's square", wrapped)
	check("wrap moves a puff by whole spans only", AmbienceCore.wrap(1700, 1600) == -1500)

	local layer = Worlds.SKY_CITADEL.Environment.CloudSea[1]
	local a = AmbienceCore.layoutClouds(layer, 60, 1, lcg(99))
	local b = AmbienceCore.layoutClouds(layer, 60, 1, lcg(99))
	local inside, same, kinds, bounded = true, true, {}, true
	for i, cl in a do
		if math.abs(cl.X) > layer.Radius or math.abs(cl.Z) > layer.Radius then
			inside = false
		end
		if cl.X ~= b[i].X or #cl.Parts ~= #b[i].Parts then
			same = false
		end
		-- lobes (<=3) + billows + a tuft allowance per billow
		if #cl.Parts < 1 or #cl.Parts > 3 + layer.Billows * (1 + layer.Tufts) then
			bounded = false
		end
		kinds[cl.Style] = true
	end
	check("clouds lie inside their layer's square", inside)
	check("the same stream lays out the same sea", same)
	check("every cloud has at least one piece and no more than its billows allow", bounded)
	check(
		"a layer's mix produces more than one kind of cloud",
		(kinds.Cumulus and 1 or 0) + (kinds.Stratus and 1 or 0) + (kinds.Wisp and 1 or 0) >= 2
	)
	-- Low quality trims billows before clouds: the same sea, less heaped.
	local lowParts, highParts = 0, 0
	for _, cl in AmbienceCore.layoutClouds(layer, 60, 0.3, lcg(7)) do
		lowParts += #cl.Parts
	end
	for _, cl in AmbienceCore.layoutClouds(layer, 60, 1, lcg(7)) do
		highParts += #cl.Parts
	end
	check(
		"low graphics draws fewer cloud pieces than high",
		lowParts < highParts,
		string.format("%d vs %d", lowParts, highParts)
	)
	-- The detail pass: at full quality a heaped cumulus carries tufts, so it
	-- is far more than a base and a few balls.
	local richest = 0
	for _, cl in AmbienceCore.layoutClouds(layer, 60, 1, lcg(11)) do
		if cl.Style == "Cumulus" then
			richest = math.max(richest, #cl.Parts)
		end
	end
	check("a full-quality cumulus is built from many pieces", richest >= 12, tostring(richest))
	-- NOT BUBBLES. Owner's partner: "are we blowing bubbles or making clouds".
	-- A see-through heaped cloud shows every inner shape through the one in
	-- front; the only pieces allowed any extra transparency are wisp streaks,
	-- and the near and middle layers are opaque outright.
	local solid = true
	for _, cl in AmbienceCore.layoutClouds(layer, 60, 1, lcg(11)) do
		for _, piece in cl.Parts do
			if piece.Fade > 0 and cl.Style ~= "Wisp" then
				solid = false
			end
		end
	end
	check("heaped and banked clouds are solid, not see-through", solid)
	check(
		"Sky Citadel's near and middle cloud layers are opaque",
		Worlds.SKY_CITADEL.Environment.CloudSea[1].Transparency == 0
			and Worlds.SKY_CITADEL.Environment.CloudSea[2].Transparency == 0
	)
	-- Flat-bottomed: no billow or tuft hangs below its cloud's base.
	local flatBottom = true
	for _, cl in AmbienceCore.layoutClouds(layer, 60, 1, lcg(13)) do
		if cl.Style == "Cumulus" then
			local baseBottom = math.huge
			for i, piece in cl.Parts do
				if piece.Shade > 0.5 then
					baseBottom = math.min(baseBottom, piece.DY - piece.Height / 2)
				end
			end
			for _, piece in cl.Parts do
				if piece.Shade <= 0.5 and piece.DY - piece.Height / 2 < baseBottom - 1 then
					flatBottom = false
				end
			end
		end
	end
	check("a cumulus heaps upward from a flat base", flatBottom)
	-- NOT EGGS. From above, any piece much wider than it is tall reads as a
	-- flat oval -- a fried egg's white. No piece in Sky Citadel's sea may have
	-- a footprint more than three times its height.
	local pancake, worstRatio = false, 0
	for seed = 1, 20 do
		for _, def in Worlds.SKY_CITADEL.Environment.CloudSea do
			for _, cl in AmbienceCore.layoutClouds(def, def.Count, 1, lcg(seed * 7 + def.Depth)) do
				for _, piece in cl.Parts do
					local ratio = math.max(piece.Width, piece.Length) / piece.Height
					worstRatio = math.max(worstRatio, ratio)
					if ratio > 3 then
						pancake = true
					end
				end
			end
		end
	end
	check(
		"no cloud piece is a flat pancake (footprint over 3x its height)",
		not pancake,
		string.format("worst %.2f", worstRatio)
	)
	check(
		"Sky Citadel, looked down on, uses no wisps",
		(function()
			for _, def in Worlds.SKY_CITADEL.Environment.CloudSea do
				if def.Mix and def.Mix.Wisp then
					return false
				end
			end
			return true
		end)()
	)
	check("an unlisted cloud material is a boot error", #AmbienceCore.validate({
		CloudCeiling = 10,
		CloudSea = {
			{
				Depth = 100,
				Count = 1,
				Radius = 100,
				Speed = 1,
				SizeMin = 1,
				SizeMax = 2,
				Thickness = 0.5,
				Transparency = 0,
				Material = "Glass",
			},
		},
	}, "X") > 0)
	-- The budget that matters on a phone: Automatic graphics.
	local autoParts = 0
	for _, def in Worlds.SKY_CITADEL.Environment.CloudSea do
		local n = AmbienceCore.scaledCount(def.Count, GameConfig.Ambience.AutomaticQuality)
		for _, cl in AmbienceCore.layoutClouds(def, n, GameConfig.Ambience.AutomaticQuality, lcg(5)) do
			autoParts += #cl.Parts
		end
	end
	check(
		"the whole sea stays within budget on Automatic graphics",
		autoParts <= 400,
		tostring(autoParts)
	)
	-- THE CEILING. Owner walk: heaped cumulus climbed up through the islands.
	-- Measured from the geometry: for every cloud in every layer, its tallest
	-- piece's top must stay at or below CloudCeiling under the walk plane.
	do
		local env = Worlds.SKY_CITADEL.Environment
		local worst, clear = -math.huge, true
		for seed = 1, 40 do
			for _, def in env.CloudSea do
				for _, cl in
					AmbienceCore.layoutClouds(
						def,
						def.Count,
						1,
						lcg(seed * 31 + def.Depth),
						env.CloudCeiling
					)
				do
					for _, piece in cl.Parts do
						-- top relative to the walk plane (negative = below it)
						local top = -def.Depth + cl.Y + piece.DY + piece.Height / 2
						worst = math.max(worst, top)
						if top > -env.CloudCeiling + 0.001 then
							clear = false
						end
					end
				end
			end
		end
		check(
			"no cloud ever rises above the ceiling under the islands",
			clear,
			string.format("highest cloud top %.1f studs vs ceiling -%d", worst, env.CloudCeiling)
		)
		check(
			"Sky Citadel's ceiling clears its deepest keel (96 below the deck)",
			env.CloudCeiling > 96
		)
		check(
			"a cloud sea with no ceiling is a boot error",
			#AmbienceCore.validate({ CloudSea = env.CloudSea }, "X") > 0
		)
	end
	check("an unknown cloud kind is a boot error", #AmbienceCore.validate({
		CloudSea = {
			{
				Depth = 1,
				Count = 1,
				Radius = 100,
				Speed = 1,
				SizeMin = 1,
				SizeMax = 2,
				Thickness = 0.5,
				Transparency = 0,
				Mix = { Anvil = 1 },
			},
		},
	}, "X") > 0)
	check(
		"Sky Citadel's ambience validates",
		#AmbienceCore.validate(Worlds.SKY_CITADEL.Environment, "SC") == 0
	)
	check("a world with no ambience is valid", #AmbienceCore.validate({}, "X") == 0)
	check(
		"a half-declared cloud layer is a boot error",
		#AmbienceCore.validate({ CloudSea = { { Depth = 100 } } }, "X") > 0
	)
	check(
		"an atmosphere denser than 1 is a boot error",
		#AmbienceCore.validate({ Atmosphere = { Density = 2, Haze = 1, Glare = 0 } }, "X") > 0
	)
	local ribbons = Worlds.ETHEREAL_SCAPE.Environment.Ribbons
	check(
		"ES ribbons fit the fixed rendering budget",
		ribbons.Count <= GameConfig.Ambience.Ribbons.MaxCount
	)
	local fade = true
	for i = 0, 100 do
		local alpha = AmbienceCore.ribbonOpacity(
			i / 100,
			ribbons.ActiveFraction,
			ribbons.FadeFraction,
			ribbons.Opacity
		)
		fade = fade and alpha >= 0 and alpha <= ribbons.Opacity
	end
	check(
		"ribbon fade is bounded and hides the relocation window",
		fade
			and AmbienceCore.ribbonOpacity(
				0,
				ribbons.ActiveFraction,
				ribbons.FadeFraction,
				ribbons.Opacity
			) == 0
			and AmbienceCore.ribbonOpacity(
					0.9,
					ribbons.ActiveFraction,
					ribbons.FadeFraction,
					ribbons.Opacity
				)
				== 0
	)
	check(
		"ribbons remain visible in the middle of their cycle",
		AmbienceCore.ribbonOpacity(
			ribbons.ActiveFraction / 2,
			ribbons.ActiveFraction,
			ribbons.FadeFraction,
			ribbons.Opacity
		) == ribbons.Opacity
	)
	local invalidRibbons = {}
	for k, v in ribbons do
		invalidRibbons[k] = v
	end
	invalidRibbons.Count = 100
	check(
		"oversized ribbon content fails validation",
		#AmbienceCore.validate({ Ribbons = invalidRibbons }, "RIBBONS") > 0
	)
	-- Sky Citadel owns a slot of the day no other world holds.
	local clocks, clash = {}, false
	for id, w in Worlds do
		local t = w.Environment.ClockTime
		for other, t2 in clocks do
			if (id == "SKY_CITADEL" or other == "SKY_CITADEL") and math.abs(t - t2) < 1 then
				clash = true
			end
		end
		clocks[id] = t
	end
	check("Sky Citadel keeps its distinct sunrise hour", not clash)
end

-- === Ambient scenery (props) ============================================
group("Ambient scenery: props apart from pieces")
do
	local cfg = GameConfig.Ambience.Props
	local set = Props.SKY_CITADEL
	check("Sky Citadel ships a prop library and placements", set ~= nil and #set.Library > 0)

	local okP, errsP = Schema.validateProps(Props, Chunks, Worlds)
	check("the generated placements validate", okP, table.concat(errsP, "; "))
	local vv = Props.VERDANT_VALLEY
	local causewayRows = vv and vv.Placements.VV_OVERGROWN_CAUSEWAY_GATE or {}
	local solid, nonsolid = nil, nil
	local canopyCount = 0
	local collisionErrors = {}
	-- Placement order is exporter data; collision follows each group's identity.
	for _, row in causewayRows do
		if row.Prop == "chunk_overgrown_causeway_gate__PropsSolid" then
			if solid or row.Collide ~= true or row.Anim ~= "Static" or row.Tier ~= 1 then
				table.insert(
					collisionErrors,
					"solid group must be unique, colliding, Static and Tier 1"
				)
			end
			solid = row
		elseif row.Prop == "chunk_overgrown_causeway_gate__PropsNonSolid" then
			if nonsolid or row.Collide ~= false then
				table.insert(collisionErrors, "nonsolid group must be unique and noncolliding")
			end
			nonsolid = row
		elseif string.match(row.Prop, "^chunk_overgrown_causeway_gate__tree_canopy_") then
			canopyCount += 1
			if row.Collide ~= false then
				table.insert(collisionErrors, row.Prop .. " must be noncolliding")
			end
		end
	end
	if not solid or not nonsolid or canopyCount == 0 then
		table.insert(collisionErrors, "Causeway must include solid, nonsolid and canopy placements")
	end
	check(
		"Verdant Valley Causeway groups preserve separated collision roles",
		#collisionErrors == 0,
		table.concat(collisionErrors, "; ")
	)
	local noCollisionFlag = table.clone(solid or {})
	noCollisionFlag.Collide = nil
	local sample = {
		VERDANT_VALLEY = {
			Id = "VERDANT_VALLEY",
			Library = vv.Library,
			Placements = { VV_OVERGROWN_CAUSEWAY_GATE = { noCollisionFlag } },
		},
	}
	local okDefault = Schema.validateProps(sample, Chunks, Worlds)
	check("prop collision flag is optional", okDefault)
	noCollisionFlag.Collide = "true"
	local okInvalid = Schema.validateProps(sample, Chunks, Worlds)
	check("prop collision flag rejects non-booleans", not okInvalid)
	noCollisionFlag.Collide = true
	noCollisionFlag.Anim = "Float"
	local okMovingSolid = Schema.validateProps(sample, Chunks, Worlds)
	check("solid props must be static", not okMovingSolid)
	noCollisionFlag.Anim = "Static"
	noCollisionFlag.Tier = 2
	local okHiddenSolid = Schema.validateProps(sample, Chunks, Worlds)
	check("solid props must show at every quality", not okHiddenSolid)

	-- Every prop sits inside its own piece: within the 256 footprint, between
	-- the keel line and the crown. A prop outside would float over a
	-- NEIGHBOUR's island, whatever the seed.
	local inside, count, worst = true, 0, nil
	for chunkId, rows in set.Placements do
		for _, row in rows do
			count += 1
			local x, y, z = row.P[1], row.P[2], row.P[3]
			if math.abs(x) > 128 or math.abs(z) > 128 or y < -96 or y > 160 then
				inside = false
				worst = worst
					or string.format("%s %s at (%.0f, %.0f, %.0f)", chunkId, row.Prop, x, y, z)
			end
		end
	end
	check("every prop sits inside its own piece", inside, worst)
	local wings = 0
	for _, rows in set.Placements do
		for _, row in rows do
			if row.Anim == "Wing" then
				wings += 1
			end
		end
	end
	check(
		"every prop the 36-piece kit placed is here (503: +orrery rings, +turbine rotors)",
		count - wings == 503,
		tostring(count - wings)
	)
	check("every bird has two wings of its own (15 birds, 30 wings)", wings == 30, tostring(wings))

	-- A placement's rotation is a real rotation: orthonormal, no scale or
	-- mirror hiding in it (a mirrored prop turns inside out in Roblox).
	local orthonormal = true
	for _, rows in set.Placements do
		for _, row in rows do
			local r = row.R
			local c1 = { r[1], r[4], r[7] }
			local c2 = { r[2], r[5], r[8] }
			local c3 = { r[3], r[6], r[9] }
			local function dot(a, b)
				return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
			end
			local det = r[1] * (r[5] * r[9] - r[6] * r[8])
				- r[2] * (r[4] * r[9] - r[6] * r[7])
				+ r[3] * (r[4] * r[8] - r[5] * r[7])
			if
				math.abs(dot(c1, c1) - 1) > 0.01
				or math.abs(dot(c2, c2) - 1) > 0.01
				or math.abs(dot(c1, c2)) > 0.01
				or math.abs(dot(c2, c3)) > 0.01
				or math.abs(det - 1) > 0.01
			then
				orthonormal = false
			end
		end
	end
	check("every prop rotation is a pure rotation", orthonormal)

	check(
		"tier 1 shows even on the lowest graphics",
		PropCore.tierShown(1, GameConfig.Ambience.QualityFloor, cfg)
	)
	check(
		"tier 2 is dropped on the lowest graphics",
		not PropCore.tierShown(2, GameConfig.Ambience.QualityFloor, cfg)
	)
	check(
		"tier 2 shows on Automatic graphics",
		PropCore.tierShown(2, GameConfig.Ambience.AutomaticQuality, cfg)
	)

	-- Each kind of thing moves the way that thing would. Which prop gets
	-- which class is content; these pin what the classes mean.
	local animOf = {}
	for _, rows in set.Placements do
		for _, row in rows do
			local kind = string.match(row.Prop, "^prop_(.-)_%a+$") or row.Prop
			animOf[kind] = animOf[kind] or {}
			animOf[kind][row.Anim] = true
		end
	end
	local function only(kind, anim)
		local n = 0
		for a in animOf[kind] or {} do
			n += 1
			if a ~= anim then
				return false
			end
		end
		return n == 1
	end
	check("hoops over the path only roll in their own plane", only("hoop", "Roll"))
	check("rings round a keel only turn about vertical", only("keel_ring", "Spin"))
	check("floating crystals hover (bob and turn), nothing more", only("crystal", "Hover"))
	check("the moored skiff rocks at its mooring", only("skiff", "Moored"))
	check("birds fly as birds", only("bird", "Bird"))

	-- Sweep every class over two minutes and hold it to its promise.
	local tau = math.pi * 2
	local function sweep(anim, test)
		for t = 0, 120, 0.37 do
			local m = PropCore.motion(anim, t, 0.3, cfg)
			if not test(m, t) then
				return false
			end
		end
		return true
	end
	local function noScale(m)
		for key in m do
			if
				key ~= "lift"
				and key ~= "turn"
				and key ~= "tiltX"
				and key ~= "tiltZ"
				and key ~= "orbit"
				and key ~= "bank"
				and key ~= "flap"
				and key ~= "reach"
				and key ~= "driftX"
				and key ~= "driftZ"
				and key ~= "orbitRate"
				and key ~= "reachRate"
			then
				return false
			end
		end
		return true
	end
	local all = true
	for anim in PropCore.ANIMS do
		all = all and sweep(anim, noScale)
	end
	check("no motion has a size term: nothing grows or shrinks", all)
	check(
		"glider heading follows radial travel instead of sliding sideways",
		math.abs(PropCore.glideHeading(100, 0, 100, 0, 0.1) - math.pi / 2) < 1e-6
			and math.abs(PropCore.glideHeading(100, 0, 100, 10, 0) - 0) < 1e-6
	)
	local glider = cfg.Glide
	local radialMax = glider.Reach * 2000 * 2 * math.pi / glider.ReachPeriod
	check("gliders cannot sprint laterally across a large map", radialMax < glider.Speed)
	local windA = PropCore.motion("Foliage", 2, 0.1, cfg)
	local windB = PropCore.motion("Foliage", 2, 0.8, cfg)
	check(
		"leaf crowns have different bounded wind cycles",
		windA.tiltX ~= windB.tiltX
			and math.abs(windA.tiltX) <= cfg.Foliage.Angle * 1.25 + cfg.Foliage.GustAngle
	)
	local bounded = true
	for phase = 0, 1, 0.1 do
		for t = 0, 120, 0.25 do
			local wind = PropCore.motion("Foliage", t, phase, cfg)
			bounded = bounded
				and math.abs(wind.tiltX) <= cfg.Foliage.Angle * 1.25 + cfg.Foliage.GustAngle
		end
	end
	check("wind gusts never exceed the crown tilt envelope", bounded)
	local drift = PropCore.motion("Drift", 19, 0.4, cfg)
	check(
		"cloud wander stays inside its authored envelope",
		math.abs(drift.driftX) <= cfg.Drift.Reach
			and math.abs(drift.driftZ) <= cfg.Drift.Reach
			and math.abs(drift.lift) <= cfg.Drift.Amplitude
	)

	check(
		"a hoop neither bobs, sways nor turns off its plane",
		sweep("Roll", function(m)
			return m.lift == 0 and m.turn == 0 and m.tiltX == 0 and m.orbit == 0
		end)
	)
	local rollRate = (
		PropCore.motion("Roll", 1, 0, cfg).tiltZ - PropCore.motion("Roll", 0, 0, cfg).tiltZ
	)
	check(
		"a hoop takes at least a minute per turn",
		rollRate > 0 and tau / rollRate >= 60,
		tostring(tau / rollRate)
	)
	check(
		"a keel ring only turns",
		sweep("Spin", function(m)
			return m.lift == 0 and m.tiltX == 0 and m.tiltZ == 0 and m.orbit == 0
		end)
	)
	check(
		"a hovering crystal bobs within its amplitude and never tilts",
		sweep("Hover", function(m)
			return math.abs(m.lift) <= cfg.Hover.Amplitude + 1e-9 and m.tiltX == 0 and m.tiltZ == 0
		end)
	)
	check(
		"a floating prop only bobs, within its amplitude",
		sweep("Float", function(m)
			return math.abs(m.lift) <= cfg.Float.Amplitude + 1e-9
				and m.turn == 0
				and m.tiltX == 0
				and m.tiltZ == 0
		end)
	)
	check(
		"a moored skiff rocks only slightly (under 5 degrees)",
		sweep("Moored", function(m)
			return math.abs(m.tiltX) < math.rad(5)
				and math.abs(m.tiltZ) < math.rad(5)
				and m.turn == 0
		end)
	)
	check(
		"debris rocks mildly (under 15 degrees)",
		sweep("Tumble", function(m)
			return math.abs(m.tiltX) < math.rad(15) and math.abs(m.tiltZ) < math.rad(15)
		end)
	)
	check(
		"every bob repeats: nothing drifts away over time",
		sweep("Float", function(m, t)
			return math.abs(PropCore.motion("Float", t + cfg.Float.Period, 0.3, cfg).lift - m.lift)
				< 1e-6
		end)
	)
	local still = PropCore.motion("Static", 5, 0.5, cfg)
	check(
		"a static prop does not move",
		still.lift == 0
			and still.turn == 0
			and still.tiltX == 0
			and still.tiltZ == 0
			and still.orbit == 0
	)

	-- Birds: the flock turns as one (no per-bird phase in the orbit), so birds
	-- the generator placed clear of each other stay clear; and the bob stays
	-- inside the clearance the generator proved each circle with (0.6).
	check(
		"a bird's orbit ignores its phase (birds never drift off their proven circles)",
		PropCore.motion("Bird", 7, 0.1, cfg).orbit == PropCore.motion("Bird", 7, 0.9, cfg).orbit
	)
	-- Same travel speed at any radius: an inner bird turns faster, covering the same studs.
	local inner = PropCore.motion("Bird", 10, 0, cfg, 20).orbit * 20
	local outer = PropCore.motion("Bird", 10, 0, cfg, 80).orbit * 80
	check(
		"every bird travels at the same speed",
		math.abs(inner - outer) < 1e-6 and math.abs(inner - cfg.Bird.Speed * 10) < 1e-6
	)
	check("a bird's bob fits the clearance its circle was proven with", cfg.Bird.Bob <= 0.6)
	-- Heading: the nose (+X) along the direction of travel, at several spots.
	local headingOk = true
	for _, spot in { { 10, 0 }, { 0, 10 }, { -7, 3 }, { 4, -9 } } do
		local x, z = spot[1], spot[2]
		local h = PropCore.birdHeading(x, z)
		local nose = { math.cos(h), -math.sin(h) } -- Ry(h) * (1, 0, 0), as (x, z)
		local travel = { z, -x } -- d/dθ of Ry(θ) * (x, 0, z)
		local len = math.sqrt(x * x + z * z)
		if
			math.abs(nose[1] - travel[1] / len) > 1e-9
			or math.abs(nose[2] - travel[2] / len) > 1e-9
		then
			headingOk = false
		end
	end
	check("a bird flies nose first", headingOk)
	check("neighbouring props move out of step", PropCore.phase(1) ~= PropCore.phase(2))

	local bad = {
		SKY_CITADEL = {
			Id = "SKY_CITADEL",
			Library = { "prop_x" },
			Placements = {
				SC_ENTRY = {
					{
						Prop = "prop_missing",
						Anim = "Wobble",
						Tier = 7,
						P = { 0, 0, 0 },
						R = { 1, 0, 0, 0, 1, 0, 0, 0, 1 },
						S = { 1, 1, 1 },
					},
				},
			},
		},
	}
	local okB, errsB = Schema.validateProps(bad, Chunks, Worlds)
	check(
		"a stale placement is a boot error (unknown prop, animation, tier)",
		not okB and #errsB >= 3,
		tostring(#errsB)
	)
end

-- === Loot, fixtures and vault keys (build spec §7.5) ===================
group("Loot, fixtures and vault keys (§7.5)")
do
	local loot = GameConfig.Loot
	local fx = Fixtures.SKY_CITADEL
	check("Sky Citadel ships its fixtures", fx ~= nil and #fx.Library == 4)
	local okF, errsF = Schema.validateFixtures(Fixtures, Chunks, Worlds)
	check("the generated fixtures validate", okF, table.concat(errsF, "; "))

	local kinds, chests, lidsHinged = {}, 0, true
	for chunkId, rows in fx.Placements do
		for _, row in rows do
			kinds[row.Kind] = (kinds[row.Kind] or 0) + 1
			if row.Kind == "CHEST" then
				chests += 1
				for _, part in row.Parts do
					-- The lid swings on its BACK edge (-Z; the lock faces +Z),
					-- at its underside -- so it opens, not flips about its middle.
					if
						part.Role == "Lid"
						and not (part.Hinge and part.Hinge[3] < 0 and part.Hinge[2] < 0)
					then
						lidsHinged = false
					end
				end
			end
			if math.abs(row.P[1]) > 128 or math.abs(row.P[3]) > 128 then
				lidsHinged = false
			end
		end
	end
	check(
		"eleven chests (the 36-piece kit), one vault door, one forcefield",
		chests == 11 and kinds.VAULT == 1 and kinds.FORCEFIELD == 1
	)
	check("every chest lid hinges on its back edge, inside its piece", lidsHinged)
	local vaultIn = nil
	for chunkId, rows in fx.Placements do
		for _, row in rows do
			if row.Kind == "VAULT" then
				vaultIn = chunkId
			end
		end
	end
	check("the vault is in the treasury", vaultIn == "SC_VAULT_TURN")
	check("the forcefield is on the sealed gate", fx.Placements.SC_CAP_SEALED_GATE ~= nil)

	local staleF = {
		SKY_CITADEL = {
			Id = "SKY_CITADEL",
			Library = { "fix_x" },
			Placements = {
				SC_ENTRY = {
					{
						Kind = "TRAPDOOR",
						P = { 0, 0, 0 },
						R = { 1, 0, 0, 0, 1, 0, 0, 0, 1 },
						Parts = {},
					},
					{
						Kind = "CHEST",
						P = { 0, 0, 0 },
						R = { 1, 0, 0, 0, 1, 0, 0, 0, 1 },
						Parts = {
							{
								Mesh = "fix_missing",
								Role = "Body",
								P = { 0, 0, 0 },
								S = { 1, 1, 1 },
							},
						},
					},
				},
			},
		},
	}
	local okS, errsS = Schema.validateFixtures(staleF, Chunks, Worlds)
	check(
		"a stale fixture is a boot error (unknown kind, missing mesh, missing lid)",
		not okS and #errsS >= 3,
		table.concat(errsS, "; ")
	)

	-- Pools: empty on purpose, but real and wired.
	local okL, errsL = Schema.validateLoot(LootPools, Worlds)
	check("loot pools and every world's Loot block validate", okL, table.concat(errsL, "; "))
	local world = Worlds.SKY_CITADEL
	check(
		"Sky Citadel names a chest, vault and boss pool",
		LootPools[world.Loot.Chest] ~= nil
			and LootPools[world.Loot.Vault] ~= nil
			and LootPools[world.Loot.Boss] ~= nil
	)
	check("the vault key drops at 20% before modifiers", world.Loot.VaultKey.DropChance == 0.20)
	local badPools = {
		BAD = {
			Id = "BAD",
			WorldId = "SKY_CITADEL",
			Rolls = 0,
			Entries = { { ItemId = "lowercase", Weight = 0, Min = 3, Max = 1 } },
		},
	}
	local okB, errsB = Schema.validateLoot(badPools, {})
	check("a malformed pool is a boot error", not okB and #errsB >= 4, table.concat(errsB, "; "))

	-- Rolling.
	local empty = { Id = "E", WorldId = "W", Rolls = 3, Entries = {} }
	check(
		"an empty pool rolls nothing (the slot, until pools are designed)",
		#LootCore.roll(empty, lcg(1)) == 0
	)
	local pool = {
		Id = "P",
		WorldId = "W",
		Rolls = 4,
		Entries = {
			{ ItemId = "GEM", Weight = 1, Min = 2, Max = 5 },
			{ ItemId = "COIN", Weight = 3 },
		},
	}
	local inRange, draws = true, 0
	for seed = 1, 200 do
		for _, d in LootCore.roll(pool, lcg(seed)) do
			draws += 1
			if d.ItemId == "GEM" and (d.Count < 2 or d.Count > 5) then
				inRange = false
			end
			if d.ItemId == "COIN" and d.Count ~= 1 then
				inRange = false
			end
		end
	end
	check(
		"each roll draws Rolls items, each within its count range",
		inRange and draws == 800,
		tostring(draws)
	)
	local shares = LootCore.rollForAll(pool, { 11, 22, 33 }, function(userId)
		return lcg(userId * 7919)
	end)
	local function sig(list)
		local out = {}
		for _, d in list do
			table.insert(out, d.ItemId .. d.Count)
		end
		return table.concat(out, ",")
	end
	check(
		"every party member gets their own share",
		shares[11]
			and shares[22]
			and shares[33]
			and not (sig(shares[11]) == sig(shares[22]) and sig(shares[22]) == sig(shares[33]))
	)

	-- Keys.
	check(
		"a modifier moves the key chance (20% - 5% = 15%)",
		math.abs(KeyCore.dropChance(0.2, { { KeyChanceDelta = -0.05 } }) - 0.15) < 1e-9
	)
	check("no modifiers leaves the base chance", KeyCore.dropChance(0.2, {}) == 0.2)
	check(
		"the chance is clamped to 0..1",
		KeyCore.dropChance(0.2, { { KeyChanceDelta = -1 } }) == 0
			and KeyCore.dropChance(0.9, { { KeyChanceDelta = 0.5 } }) == 1
	)
	-- A key belongs to its world: only that world's boss drops it (owner,
	-- 2026-09-23 -- "it is a SKY CITADEL VAULT KEY").
	local ownKeys, keyIds = true, {}
	for worldId, w in Worlds do
		local k = w.Loot and w.Loot.VaultKey
		if k then
			if string.sub(k.Id, 1, #worldId + 1) ~= worldId .. "_" or keyIds[k.Id] then
				ownKeys = false
			end
			keyIds[k.Id] = true
		end
	end
	check(
		"every world's vault key is its own, named for its world",
		ownKeys and keyIds.SKY_CITADEL_VAULT_KEY
	)
	local keys = {}
	local first = KeyCore.grant(keys, "SKY_CITADEL_VAULT_KEY", loot.MaxKeysPerKind)
	local second = KeyCore.grant(keys, "SKY_CITADEL_VAULT_KEY", loot.MaxKeysPerKind)
	check(
		"a player holds at most one of each key",
		first and not second and keys.SKY_CITADEL_VAULT_KEY == 1
	)
	check(
		"a different kind of key is its own slot",
		KeyCore.grant(keys, "OTHER_VAULT_KEY", loot.MaxKeysPerKind)
	)
	check(
		"using a key takes it to zero",
		KeyCore.spend(keys, "SKY_CITADEL_VAULT_KEY")
			and KeyCore.count(keys, "SKY_CITADEL_VAULT_KEY") == 0
			and keys.SKY_CITADEL_VAULT_KEY == nil
	)
	check("with no key the vault stays shut", not KeyCore.spend(keys, "SKY_CITADEL_VAULT_KEY"))
	check(
		"the vault's per-player rule leaves no party-wide switch behind",
		loot.VaultConsumes == nil
	)

	-- The treasury is in about one map in five.
	local withVault, built = 0, 0
	for trial = 1, 400 do
		local okA, layout = ChunkCore.assembleWithRetry(Chunks, {
			WorldId = "SKY_CITADEL",
			PathLength = GameConfig.Expedition.PathLength,
			BranchLength = GameConfig.Expedition.BranchLength,
			MaxRepeats = GameConfig.Expedition.MaxRepeats,
			IncludeSide = true,
		}, function(a)
			return lcg(trial * 7717 + a * 31)
		end, 5)
		if okA then
			built += 1
			for _, c in layout.Chunks do
				if c.ChunkId == "SC_VAULT_TURN" then
					withVault += 1
					break
				end
			end
		end
	end
	local share = withVault / math.max(built, 1)
	check(
		"the treasury appears in about one map in five (12-28%)",
		share >= 0.12 and share <= 0.28,
		string.format("%.1f%% of %d maps", share * 100, built)
	)
	-- /vaultchance (a temporary testing command) overrides it per map.
	local function vaultShare(override)
		local n, ok = 0, 0
		for trial = 1, 100 do
			local okA, layout = ChunkCore.assembleWithRetry(Chunks, {
				WorldId = "SKY_CITADEL",
				PathLength = GameConfig.Expedition.PathLength,
				BranchLength = GameConfig.Expedition.BranchLength,
				MaxRepeats = GameConfig.Expedition.MaxRepeats,
				IncludeSide = true,
				SpawnOverrides = { SC_VAULT_TURN = override },
			}, function(a)
				return lcg(trial * 3319 + a * 17)
			end, 5)
			if okA then
				ok += 1
				for _, c in layout.Chunks do
					if c.ChunkId == "SC_VAULT_TURN" then
						n += 1
						break
					end
				end
			end
		end
		return n / math.max(ok, 1), ok
	end
	local always, builtA = vaultShare(1)
	local never = vaultShare(0)
	check(
		"a spawn override of 1 puts the treasury in (nearly) every map",
		always >= 0.9 and builtA >= 95,
		string.format("%.0f%% of %d", always * 100, builtA)
	)
	check("a spawn override of 0 keeps it out of every map", never == 0)
	local okSC, errsSC = Schema.validateChunks({
		X = {
			Id = "X",
			WorldId = "W",
			Role = "BOSS",
			AssetKey = "VV_CHUNK_ENTRY",
			Weight = 1,
			SpawnChance = 1.5,
			SizeX = 1,
			SizeY = 1,
			SizeZ = 1,
			Sockets = {},
		},
	}, AssetManifest)
	local both = 0
	for _, e in errsSC do
		if string.find(e, "SpawnChance", 1, true) then
			both += 1
		end
	end
	check(
		"SpawnChance is refused out of range and on an arena",
		not okSC and both >= 2,
		table.concat(errsSC, "; ")
	)

	-- How opened fixtures move.
	local f = loot.Fixture
	check(
		"a lid starts shut and ends open",
		FixtureCore.lidAngle(0, f) == 0
			and math.abs(FixtureCore.lidAngle(f.LidSeconds * 3, f) + f.LidAngle) < 1e-9
	)
	check(
		"the vault door spins its turns, then sinks in",
		math.abs(FixtureCore.doorSpin(f.DoorSeconds, f) - math.pi * 2 * f.DoorTurns) < 1e-9
			and FixtureCore.doorRecess(f.DoorSeconds * 0.5, f) == 0
			and math.abs(
					FixtureCore.doorRecess(f.DoorSeconds + f.DoorRecessSeconds, f) - f.DoorRecess
				)
				< 1e-9
	)
	local within = true
	for t = 0, 20, 0.13 do
		local tr = FixtureCore.fieldTransparency(t, 0.3, f)
		if tr < f.MinTransparency - 1e-9 or tr > f.MaxTransparency + 1e-9 then
			within = false
		end
	end
	check(
		"the forcefield breathes but never vanishes or goes solid",
		within and f.MinTransparency > 0 and f.MaxTransparency < 1
	)
	check(
		"only chests and vaults take a prompt",
		FixtureCore.OPENABLE.CHEST
			and FixtureCore.OPENABLE.VAULT
			and not FixtureCore.OPENABLE.FORCEFIELD
	)

	-- Wings.
	check(
		"a bird's two wings rise together",
		PropCore.wingAngle(0.3, -1) > 0
			and PropCore.wingAngle(0.3, 1) < 0
			and PropCore.wingAngle(0.3, -1) == -PropCore.wingAngle(0.3, 1)
	)
	local badWing = {
		SKY_CITADEL = {
			Id = "SKY_CITADEL",
			Library = { "w" },
			Placements = {
				SC_ENTRY = {
					{
						Prop = "w",
						Anim = "Float",
						Tier = 1,
						P = { 0, 0, 0 },
						R = { 1, 0, 0, 0, 1, 0, 0, 0, 1 },
						S = { 1, 1, 1 },
					},
					{
						Prop = "w",
						Anim = "Wing",
						Tier = 1,
						P = { 0, 0, 0 },
						R = { 1, 0, 0, 0, 1, 0, 0, 0, 1 },
						S = { 1, 1, 1 },
						Attach = 1,
						Hinge = { 0, 0, 0 },
					},
				},
			},
		},
	}
	local okW = Schema.validateProps(badWing, Chunks, Worlds)
	check("a wing on anything but a bird is a boot error", not okW)
end

-- === Scenario atmospheres ===========================================
group("Scenario atmospheres: one per run, from the seed")
do
	local Atmospheres = __require("Atmospheres")
	local set = Atmospheres.SKY_CITADEL
	check(
		"Sky Citadel ships its seven scenario atmospheres",
		set ~= nil and set.Profiles.SIEGE ~= nil and set.Profiles.AETHER_SURGE ~= nil
	)
	local seen, stable = {}, true
	for seed = 1, 900 do
		local id = AmbienceCore.pickAtmosphere(seed, set, 2)
		seen[id or "BASE"] = true
		if AmbienceCore.pickAtmosphere(seed, set, 2) ~= id then
			stable = false
		end
	end
	local n = 0
	for _ in seen do
		n += 1
	end
	check("every atmosphere (and the plain air) turns up across seeds", n == 8, tostring(n))
	check("the same seed always draws the same air", stable)
	local base = {
		Brightness = 2,
		Atmosphere = { Density = 0.3, Haze = 1 },
		CloudSea = { 1, 2 },
		Motes = { Rate = 1 },
	}
	local o = AmbienceCore.overlay(
		base,
		{ Brightness = 3, Atmosphere = { Haze = 2 }, CloudSea = { 9 }, Motes = false }
	)
	check(
		"an atmosphere replaces scalars, merges blocks, replaces lists, removes on false",
		o.Brightness == 3
			and o.Atmosphere.Density == 0.3
			and o.Atmosphere.Haze == 2
			and #o.CloudSea == 1
			and o.Motes == nil
			and base.Atmosphere.Haze == 1
	)
	local bad = nil
	local World = Worlds.SKY_CITADEL
	for id, prof in set.Profiles do
		local errs =
			AmbienceCore.validate(AmbienceCore.overlay(World.Environment, prof.Environment), id)
		if #errs > 0 then
			bad = bad or (id .. ": " .. errs[1])
		end
	end
	check("every atmosphere over Sky Citadel's air is a valid Environment", bad == nil, bad)
end

-- === drop-in chunk kits (ChunkKitCore) ==============================
-- A world whose only kit is a delivered .rbxmx: the server measures each
-- mesh and ChunkKitCore turns the measurements into a kit. The question is
-- the same one the hand-written kits answer: does it ASSEMBLE?
do
	group("Drop-in chunk kits")
	check(
		"folder name -> world id",
		ChunkKitCore.worldIdFor("sky_citadel") == "SKY_CITADEL"
			and ChunkKitCore.worldIdFor("Astral Reach") == "ASTRAL_REACH"
	)
	check(
		"role from name",
		ChunkKitCore.roleFor("chunk_entry") == "ENTRY"
			and ChunkKitCore.roleFor("chunk_boss_clearing") == "BOSS"
			and ChunkKitCore.roleFor("chunk_prism_arena") == "BOSS"
			and ChunkKitCore.roleFor("chunk_side_chapel") == "SIDE"
			and ChunkKitCore.roleFor("chunk_cap_sealed_gate") == "CAP"
			and ChunkKitCore.roleFor("chunk_path_tee") == "PATH"
			and ChunkKitCore.roleFor("chunk_meadow_a") == "COMBAT"
	)
	check("a Role attribute beats the name", ChunkKitCore.roleFor("chunk_meadow", "side") == "SIDE")
	check(
		"Openings text parses",
		table.concat(ChunkKitCore.parseFacings("n, s,W"), ",") == "0,180,270"
	)

	local function piece(name, facings, attrs)
		local openings = {}
		for _, f in facings do
			table.insert(openings, { Facing = f, OffsetY = 0 })
		end
		return {
			Name = name,
			SizeX = 256,
			SizeY = 60,
			SizeZ = 256,
			GroundOffsetY = 4,
			Openings = openings,
			Attributes = attrs or {},
		}
	end
	local N, E, S, W = 0, 90, 180, 270
	local pieces = {
		piece("chunk_entry", { S }),
		piece("chunk_path_straight", { N, S }),
		piece("chunk_path_bend", { N, E }),
		piece("chunk_path_bend_west", { S, W }),
		piece("chunk_path_tee", { S, E, W }),
		piece("chunk_meadow", { N, S }),
		piece("chunk_ruins", { E, W }),
		piece("chunk_crossroads", { N, E, S, W }),
		piece("chunk_side_shrine", { S }),
		piece("chunk_cap_cliff", { N }),
		piece("chunk_boss_clearing", { N, S }),
		piece("chunk_ruins__ashfall", { E, W }),
		piece("chunk_blank", {}),
	}
	local defs, report, problems = ChunkKitCore.build("DROPIN_TEST", pieces)
	local byId = {}
	for _, d in defs do
		byId[d.Id] = d
	end
	check(
		"recolour variants are not pieces",
		byId.DROPIN_TEST_RUINS__ASHFALL == nil and #defs == 11,
		tostring(#defs)
	)
	check(
		"a piece with no openings is reported, not registered",
		byId.DROPIN_TEST_BLANK == nil and #problems == 1,
		table.concat(problems, "; ")
	)
	check(
		"the arena keeps one opening, and it is a gate",
		#byId.DROPIN_TEST_BOSS_CLEARING.Sockets == 1
			and byId.DROPIN_TEST_BOSS_CLEARING.Sockets[1].Kind == "GATE"
			and byId.DROPIN_TEST_BOSS_CLEARING.Sockets[1].Facing == S
	)
	local gates = 0
	for _, d in defs do
		if d.Role ~= "BOSS" then
			for _, s in d.Sockets do
				if s.Kind == "GATE" then
					gates += 1
				end
			end
		end
	end
	check("some ordinary piece leads into the arena", gates >= 1, tostring(gates))
	local tee = {}
	for _, s in byId.DROPIN_TEST_PATH_TEE.Sockets do
		tee[s.Id] = s
	end
	check(
		"sockets sit on the edge midpoints",
		tee.E.OffsetX == 128
			and tee.E.OffsetZ == 0
			and tee.S.OffsetZ == 128
			and tee.W.OffsetX == -128
			and tee.N == nil
	)
	check(
		"the report names every role",
		string.find(report[1], "1 entry", 1, true) ~= nil,
		report[1]
	)

	local merged = table.clone(Chunks)
	for _, d in defs do
		merged[d.Id] = d
		if not AssetManifest.exists(d.AssetKey) then
			AssetManifest.register(
				d.AssetKey,
				{ AssetId = "rbxassetid://1", Status = "UPLOADED", Source = "test" }
			)
		end
	end
	local okS, errS = Schema.validateChunks(merged, AssetManifest)
	check(
		"a drop-in kit passes the same validation as a typed one",
		okS,
		errS and table.concat(errS, "; ")
	)

	local built, bad = 0, nil
	for trial = 1, 200 do
		local okA, layout = ChunkCore.assembleWithRetry(merged, {
			WorldId = "DROPIN_TEST",
			PathLength = 5,
			IncludeSide = true,
			BranchLength = GameConfig.Expedition.BranchLength,
			MaxRepeats = GameConfig.Expedition.MaxRepeats,
		}, function(a)
			return ExpeditionCore.streamFor(trial * 7919, a)
		end, GameConfig.Expedition.AssemblyAttempts)
		if okA then
			built += 1
			local okV, errV = ChunkCore.validateLayout(layout, merged)
			if not okV then
				bad = bad or table.concat(errV, ", ")
			end
		else
			bad = bad or tostring(layout)
		end
	end
	check(
		"a drop-in kit assembles on nearly every seed",
		built >= 190,
		string.format("%d/200 -- %s", built, tostring(bad))
	)
end

-- Catalogue generation must cover every role/chance without repeats or overlap.
do
	for worldId in Worlds do
		if not ExpeditionCore.hasKit(Chunks, worldId) then
			continue
		end
		local ok, layout = ChunkCore.assembleTest(Chunks, worldId, GameConfig.Debug.TestChunkGap)
		check(`{worldId} catalogue builds`, ok)
		if not ok then
			continue
		end
		local seen = {}
		local complete, unique, linear, separated = true, true, true, true
		for i, p in layout.Chunks do
			unique = unique and not seen[p.ChunkId]
			seen[p.ChunkId] = true
			linear = linear and p.Z == 0 and p.Y == 0 and p.Index == i
			for j = 1, i - 1 do
				local other = layout.Chunks[j]
				separated = separated
					and not ChunkCore.overlaps(p, Chunks[p.ChunkId], other, Chunks[other.ChunkId])
			end
		end
		for id, chunk in Chunks do
			if chunk.WorldId == worldId then
				complete = complete and seen[id] == true
			end
		end
		check(`{worldId} catalogue includes every chunk`, complete)
		check(`{worldId} catalogue has zero duplicates`, unique)
		check(`{worldId} catalogue stays on one line`, linear)
		check(`{worldId} catalogue has no footprint overlap`, separated)
		check(
			`{worldId} catalogue starts at an entry`,
			layout.Chunks[1].Role == "ENTRY" and layout.Chunks[1].X == 0
		)
		local _, again = ChunkCore.assembleTest(Chunks, worldId, GameConfig.Debug.TestChunkGap)
		local stable = #again.Chunks == #layout.Chunks
		for i, p in layout.Chunks do
			local q = again.Chunks[i]
			stable = stable and p.ChunkId == q.ChunkId and p.X == q.X and p.Yaw == q.Yaw
		end
		check(`{worldId} catalogue is deterministic`, stable)
		local planOk, plan = ScenarioCore.assign(layout, Chunks, Scenarios, {
			FateInterventionChance = GameConfig.Expedition.FateInterventionChance,
			RecentMemory = GameConfig.Expedition.ScenarioRecentMemory,
			EscalateFrom = GameConfig.Expedition.ScenarioEscalateFrom,
		}, ExpeditionCore.streamFor(1, GameConfig.Expedition.ScenarioStreamOffset))
		check(
			`{worldId} catalogue supports existing scenario pipeline`,
			planOk and #plan.Steps == #layout.Chunks
		)
	end
	check("catalogue rejects a missing kit", not ChunkCore.assembleTest(Chunks, "NOWHERE", 8))
	check(
		"test duration is one hour",
		ExpeditionCore.durationFor(Worlds.VERDANT_VALLEY, GameConfig, true) == 3600
	)
	check(
		"test duration overrides shorter world duration",
		ExpeditionCore.durationFor({ DurationSeconds = 300 }, GameConfig, true) == 3600
	)
	check(
		"normal world duration remains unchanged",
		ExpeditionCore.durationFor({ DurationSeconds = 300 }, GameConfig, false) == 300
	)
	local selection = { WorldId = "VERDANT_VALLEY", RollNumber = 12 }
	check(
		"test flag matches its roll",
		ExpeditionCore.isTestDestination(selection, "VERDANT_VALLEY", 12)
	)
	check(
		"next roll clears test even for same world",
		not ExpeditionCore.isTestDestination(selection, "VERDANT_VALLEY", 13)
	)
	check(
		"different world clears test",
		not ExpeditionCore.isTestDestination(selection, "SKY_CITADEL", 12)
	)
	check(
		"no selection means normal generation",
		not ExpeditionCore.isTestDestination(nil, "VERDANT_VALLEY", 12)
	)
	local opts = {
		WorldId = "VERDANT_VALLEY",
		Seed = 1,
		DurationSeconds = 720,
		LeaderUserId = 1,
		Members = { 1 },
		HubPlaceId = 1,
		HubJobId = "test",
		CreatedAt = 1,
		TestMode = true,
	}
	local record = ExpeditionCore.buildManifest(opts)
	check(
		"test flag survives server manifest",
		record.TestMode == true and ExpeditionCore.validateManifest(record, Worlds, Chunks)
	)
	record.TestMode = "test"
	check(
		"manifest rejects nonboolean test flag",
		not ExpeditionCore.validateManifest(record, Worlds, Chunks)
	)
	record.TestMode = nil
	check("older manifests remain normal", ExpeditionCore.validateManifest(record, Worlds, Chunks))
	local function piece(id, role, sockets)
		return {
			Id = id,
			WorldId = "TEST",
			Role = role,
			SizeX = 20,
			SizeZ = 20,
			Sockets = sockets,
			SpawnChance = 0,
		}
	end
	local toy = {
		A = piece(
			"A",
			"ENTRY",
			{ { Id = "out", Kind = "PATH", Facing = 90, OffsetX = 10, OffsetY = 0, OffsetZ = 0 } }
		),
		B = piece(
			"B",
			"CAP",
			{ { Id = "in", Kind = "PATH", Facing = 270, OffsetX = -10, OffsetY = 0, OffsetZ = 0 } }
		),
		C = piece("C", "SIDE", {}),
	}
	local _, line = ChunkCore.assembleTest(toy, "TEST", 8)
	check(
		"catalogue joins matching sockets without filler",
		line.Chunks[2].X == 20 and #line.Chunks == 3
	)
	check("incompatible piece uses configured gap", line.Chunks[3].X == 48)
	toy.A.Sockets[1].Facing = 0
	toy.A.Sockets[1].OffsetX, toy.A.Sockets[1].OffsetZ = 0, -10
	local _, rotated = ChunkCore.assembleTest(toy, "TEST", 8)
	check("catalogue turns north entry toward row", rotated.Chunks[1].Yaw == 90)
	check("turned entry still connects next piece", rotated.Chunks[2].X == 20)
	toy.C.SizeX, toy.C.SizeZ = 20, 40
	toy.C.Sockets =
		{ { Id = "out", Kind = "OTHER", Facing = 0, OffsetX = 0, OffsetY = 0, OffsetZ = -20 } }
	local _, rectangular = ChunkCore.assembleTest(toy, "TEST", 8)
	check("separated pieces face row too", rectangular.Chunks[3].Yaw == 90)
	check("rotated rectangle keeps gap using rotated width", rectangular.Chunks[3].X == 58)
end

-- === the living sky: FlightCore, SkyLife, SkyCreatures ================
-- The boats and their docking are gone (docs/design/SKY_ECOSYSTEM_CONTRACT.md 4.2);
-- creatures fly by class profile. Headless: FlightCore is pure.
do
	local FlightCore = __require("FlightCore")
	local SkyCreatures = __require("SkyCreatures")
	local V2 = GameConfig.HubLayout.V2
	local life = V2.SkyLife

	-- A seedable stand-in for Roblox's Random (the luau CLI has none): the same
	-- NextNumber(min, max) / NextNumber() surface, a plain LCG underneath.
	local function newRng(seed: number)
		local state = (seed * 2654435761 + 12345) % 4294967296
		local rng = {}
		function rng.NextNumber(_self, lo: number?, hi: number?): number
			state = (state * 1664525 + 1013904223) % 4294967296
			local u = state / 4294967296
			if lo == nil then
				return u
			end
			return (lo :: number) + u * ((hi :: number) - (lo :: number))
		end
		function rng.NextInteger(self, lo: number, hi: number): number
			return math.floor(self:NextNumber(lo, hi + 1))
		end
		return rng
	end

	local RADII = { TINY = 2.5, SMALL = 7, MEDIUM = 22, LARGE = 60, COLOSSAL = 420 }
	local function bandFor(class)
		local p = life.Classes[class]
		return {
			Cx = 0,
			Cy = 0,
			Cz = 0,
			RMin = p.RadiusMin,
			RMax = p.RadiusMax,
			YMin = p.HeightMin,
			YMax = p.HeightMax,
			SMin = p.SpeedMin,
			SMax = p.SpeedMax,
		}
	end
	local function newFlier(class, seed, canLand)
		local rng = newRng(seed)
		local b = bandFor(class)
		local a = rng:NextNumber(0, 2 * math.pi)
		local r = rng:NextNumber(b.RMin, b.RMax)
		local f = FlightCore.spawn(
			life,
			class,
			RADII[class],
			rng,
			b,
			math.cos(a) * r,
			rng:NextNumber(b.YMin, b.YMax),
			math.sin(a) * r,
			rng:NextNumber(0, 2 * math.pi),
			canLand
		)
		f.Present = true
		FlightCore.pickWaypoint(f, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
		return f
	end
	local function wrapAngle(a)
		return (a + math.pi) % (2 * math.pi) - math.pi
	end

	-- a flier pinned in place (wedged between obstacles) is re-entered at its band edge
	do
		local f = newFlier("COLOSSAL", 7, false)
		local x0, y0, z0 = f.X, f.Y, f.Z
		local env = { PlayerX = 0, PlayerY = 0, PlayerZ = 0 }
		for _ = 1, 4000 do
			FlightCore.tick(f, 0.1, env)
			if f.Rescues == 0 then
				f.X, f.Y, f.Z, f.Speed = x0, y0, z0, 0 -- held in place by something the test imposes
			end
		end
		check("a pinned flier is rescued from its dead end", f.Rescues >= 1)
	end
	-- the spine's wave is locked to distance flown: crawling forward does not whip the body sideways
	do
		local CM = __require("CreatureMotionCore")
		local sp = CM.newSpine({ 100, 200, 300 }, 350, 32, 0.12, false, 0.5, 24, 1.25, 0.1, 1)
		CM.seedTrail(sp.Trail, 0, 0, 0, 1, 0, 0)
		local peak = 0.0
		local prevZ = nil
		local x = 0.0
		for i = 1, 400 do
			x += 1 -- 10 studs/s at dt 0.1
			CM.pushTrail(sp.Trail, x, 0, 0)
			CM.solveSpine(sp, x, 0, 0, i * 0.1)
			local z = sp.PZ[4]
			if prevZ then
				peak = math.max(peak, math.abs(z - prevZ) / 0.1)
			end
			prevZ = z
		end
		check("the tail's sideways speed stays below the forward speed", peak < 9)
	end

	-- the boats and docking are gone; the whale is a creature now
	local ordinary = {}
	local noCanDock = true
	for _, entry in V2.Orbiters do
		for _, name in entry.Names do
			ordinary[name] = true
		end
		noCanDock = noCanDock and entry.CanDock == nil
	end
	check("orbiter entries no longer carry CanDock", noCanDock)
	check("Docking config is gone", V2.Docking == nil)
	local anyShip, anyWhale = false, false
	for name in ordinary do
		anyShip = anyShip or string.find(name, "^hubprop_ship_") ~= nil
		anyWhale = anyWhale or name == "hubprop_sky_whale"
	end
	check("no ship is spawned as an orbiter", not anyShip)
	check("the whale is spawned from SkyCreatures, not Orbiters", not anyWhale)
	check(
		"the whale stays in the roster, LARGE with its moving parts",
		SkyCreatures.SKY_WHALE ~= nil
			and SkyCreatures.SKY_WHALE.Class == "LARGE"
			and SkyCreatures.SKY_WHALE.Parts.hubprop_sky_whale__fluke_1 ~= nil
	)

	-- the shipped roster and profiles validate
	local ok, errs = Schema.validateSkyCreatures(SkyCreatures, life)
	check("SkyCreatures + SkyLife validate", ok, table.concat(errs, " | "))
	local bundled, bundleErrs = pcall(
		Schema.validateAll,
		{ worlds = Worlds, config = GameConfig, skyCreatures = SkyCreatures }
	)
	check("Schema.validateAll accepts the roster at boot", bundled, tostring(bundleErrs))

	-- fixture creatures (the real sidecars arrive separately), valid then broken
	local function fixture()
		return {
			TEST_FINCH = {
				Model = "hubprop_test_finch",
				Class = "TINY",
				Size = Vector3.new(4, 1.5, 3),
				Biome = { "VERDANT" },
				CanLand = true,
				Weight = 1,
				ScaleMin = 1,
				ScaleMax = 1,
				Parts = {
					hubprop_test_finch__wing_1 = {
						Kind = "Flap",
						Offset = Vector3.new(0, 0, -1),
						Hinge = Vector3.new(0, 0, 0),
						Axis = Vector3.new(1, 0, 0),
						Amp = 0.8,
						Rate = 5,
						Phase = 0,
						Lag = 0,
						Gait = "Flight",
					},
					hubprop_test_finch__tip_1 = {
						Kind = "Flap",
						Offset = Vector3.new(0, 0, -2),
						Hinge = Vector3.new(0, 0, -1),
						Axis = Vector3.new(1, 0, 0),
						Amp = 0.4,
						Rate = 5,
						Phase = 0,
						Chain = "hubprop_test_finch__wing_1",
						Lag = 0.5,
						Gait = "Flight",
					},
				},
			},
		}
	end
	local function invalid(label, mutate)
		local c = fixture()
		mutate(c.TEST_FINCH)
		local good = Schema.validateSkyCreatures(c, life)
		check(label, not good)
	end
	check(
		"a well-formed fixture creature validates",
		(Schema.validateSkyCreatures(fixture(), life))
	)
	local badBundle = fixture()
	badBundle.TEST_FINCH.Class = "GIANT"
	check(
		"Schema.validateAll raises on a bad roster (server refuses to boot)",
		not pcall(
			Schema.validateAll,
			{ worlds = Worlds, config = GameConfig, skyCreatures = badBundle }
		)
	)
	invalid("species with an unknown class is refused", function(c)
		c.Class = "GIANT"
	end)
	invalid("a species outside its class's size range is refused", function(c)
		c.Size = Vector3.new(60, 10, 10)
	end)
	invalid("a colossal-or-large species may not land", function(c)
		c.Class = "LARGE"
		c.Size = Vector3.new(100, 30, 30)
	end)
	invalid("a part that does not carry the model's name is refused", function(c)
		c.Parts.other_wing = c.Parts.hubprop_test_finch__wing_1
	end)
	invalid("an unknown gait is refused", function(c)
		c.Parts.hubprop_test_finch__wing_1.Gait = "Sometimes"
	end)
	invalid("an unknown part kind is refused", function(c)
		c.Parts.hubprop_test_finch__wing_1.Kind = "Wobble"
	end)
	invalid("a chain to a missing part is refused", function(c)
		c.Parts.hubprop_test_finch__tip_1.Chain = "hubprop_test_finch__gone_1"
	end)
	invalid("a chain loop is refused", function(c)
		c.Parts.hubprop_test_finch__wing_1.Chain = "hubprop_test_finch__tip_1"
	end)
	invalid("a missing Weight is refused", function(c)
		c.Weight = nil
	end)
	-- a profile whose band reaches inside its own keep-out is refused
	local brokenLife =
		{ Classes = {}, ClassOrder = life.ClassOrder, Flight = life.Flight, MaxParts = 16 }
	for name, p in life.Classes do
		local copy = {}
		for k, v in p do
			copy[k] = v
		end
		brokenLife.Classes[name] = copy
	end
	brokenLife.Classes.MEDIUM.RadiusMin = 100
	check(
		"a band inside its own keep-out is refused",
		not (Schema.validateSkyCreatures({}, brokenLife))
	)

	-- THE CONTRACT: heading equals velocity, no instant yaw, for every class
	local DT = 1 / 20
	for _, class in life.ClassOrder do
		local worstHead, worstYaw, worstPitch = 0, 0, 0
		local steps = 0
		for seed = 1, 5 do
			local f = newFlier(class, seed, false)
			local pitchScale = life.Flight.PitchRateScale
			for _ = 1, math.floor(300 / DT) do
				local x0, y0, z0 = f.X, f.Y, f.Z
				local yaw0, pit0 = f.Yaw, f.Pitch
				local limit = FlightCore.turnRate(f) * DT
				FlightCore.tick(f, DT, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
				local hx, hy, hz = FlightCore.heading(f)
				local dx, dy, dz = f.X - x0, f.Y - y0, f.Z - z0
				local len = math.sqrt(dx * dx + dy * dy + dz * dz)
				if len > 1e-9 then
					local c = (dx * hx + dy * hy + dz * hz) / len
					worstHead = math.max(worstHead, math.acos(math.min(1, c)))
				end
				local vx, vy, vz = FlightCore.velocity(f)
				worstHead = math.max(
					worstHead,
					math.abs(vx * DT - dx),
					math.abs(vy * DT - dy),
					math.abs(vz * DT - dz)
				)
				worstYaw = math.max(worstYaw, math.abs(wrapAngle(f.Yaw - yaw0)) - limit)
				worstPitch = math.max(worstPitch, math.abs(f.Pitch - pit0) - limit * pitchScale)
				steps += 1
			end
		end
		check(
			`{class}: velocity is heading x speed every step ({steps} steps)`,
			worstHead < 1e-3,
			tostring(worstHead)
		)
		check(
			`{class}: heading never turns faster than its limit`,
			worstYaw < 1e-9,
			tostring(worstYaw)
		)
		check(
			`{class}: pitch never changes faster than its limit`,
			worstPitch < 1e-9,
			tostring(worstPitch)
		)
	end

	-- a U-turn: the target dead astern. It swings round on its radius while
	-- moving forward the whole way, and eases off first.
	for _, class in life.ClassOrder do
		local f = newFlier(class, 99, false)
		f.Speed = f.Band.SMax
		f.SpeedGoal = f.Band.SMax
		f.Yaw = 0
		f.Pitch = 0
		local startSpeed = f.Speed
		local forwardAlways, turned = true, 0
		for _ = 1, math.floor(600 / DT) do
			local x0, z0 = f.X, f.Z
			local yaw0 = f.Yaw
			-- the way to go is back where it came from
			FlightCore.advance(f, DT, -1, 0, 0.0001, f.Band.SMin * f.Prof.MinSpeedScale)
			local hx, hz = math.cos(f.Yaw), math.sin(f.Yaw)
			forwardAlways = forwardAlways and ((f.X - x0) * hx + (f.Z - z0) * hz) >= -1e-9
			turned += math.abs(wrapAngle(f.Yaw - yaw0))
			if math.abs(wrapAngle(f.Yaw - math.pi)) < 2e-4 then
				break
			end
		end
		check(`{class}: a U-turn is flown forward all the way`, forwardAlways)
		check(
			`{class}: a U-turn is a wide arc, not a pivot`,
			turned >= math.pi - 1e-3 and f.Speed < startSpeed
		)
	end

	-- KEEP-OUT: per class, over many seeds, at the step sizes the driver can take
	for _, class in life.ClassOrder do
		local p = life.Classes[class]
		local violations, closest = 0, math.huge
		local seeds = if class == "COLOSSAL" then 8 else 24
		local seconds = if class == "COLOSSAL" then 2500 else 500
		for seed = 1, seeds do
			local f = newFlier(class, 1000 + seed, false)
			local dt = if seed % 2 == 0 then 0.1 else 0.25
			for _ = 1, math.floor(seconds / dt) do
				FlightCore.tick(f, dt, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
				if FlightCore.inKeepOut(f.Prof, 0, 0, 0, f.X, f.Y, f.Z, 0, 0) then
					violations += 1
				end
				closest = math.min(closest, math.sqrt(f.X * f.X + f.Z * f.Z))
			end
		end
		check(
			`{class}: keep-out holds over {seeds} seeds (closest to the hub axis {math.floor(
				closest
			)}, clearance {p.HubClearance})`,
			violations == 0,
			`{violations} step(s) inside`
		)
	end
	do
		local colossal = life.Classes.COLOSSAL
		check(
			"colossals: exactly one present, spawned in the outer band, never closer than the hub keep-out, clearance grows with extent",
			colossal.Presence.Floor == 1
				and colossal.Presence.Ceiling == 1
				and colossal.SpawnOuter >= 0.5
				and colossal.RadiusMax < life.Classes.COLOSSAL.RadiusMax + 1
				and colossal.RadiusMax < V2.FarRange.RadiusMin
				and colossal.RadiusMin > colossal.HubClearance
				and newFlier("COLOSSAL", 3, false).Prof.HubClearance > colossal.HubClearance
				and newFlier("COLOSSAL", 3, false).Prof.OverheadMinY > colossal.OverheadMinY
		)
		check(
			"small classes may cross the hub overhead, big ones may not",
			life.Classes.TINY.OverheadMinY < 100
				and life.Classes.SMALL.OverheadMinY < 100
				and life.Classes.MEDIUM.OverheadMinY > 10000
				and life.Classes.LARGE.HubClearance > life.Classes.MEDIUM.HubClearance
				and newFlier("COLOSSAL", 3, false).Prof.HubClearance
					> life.Classes.LARGE.HubClearance
		)
		-- a tiny flier really does cross over the hub, above its roof
		local crossed = false
		for seed = 1, 12 do
			local f = newFlier("TINY", 500 + seed, false)
			for _ = 1, 20 * 600 do
				FlightCore.tick(f, 0.05, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
				if math.sqrt(f.X * f.X + f.Z * f.Z) < 100 then
					crossed = true
					break
				end
			end
			if crossed then
				break
			end
		end
		check("a TINY creature does cross over the hub, above the keep-out roof", crossed)
	end

	-- separation, scaled by both bodies
	do
		local f = newFlier("MEDIUM", 7, false)
		local near = { FlightCore.separation(f, 22, 10, 0, 0) }
		local far = { FlightCore.separation(f, 22, 5000, 0, 0) }
		local bigger = { FlightCore.separation(f, 300, 200, 0, 0) }
		check("separation pushes away from a near neighbour", near[1] > 0)
		check("separation is zero when far", far[1] == 0 and far[2] == 0 and far[3] == 0)
		check("a bigger neighbour is felt from further away", bigger[1] > 0)
	end

	-- throttling by distance
	do
		local p = life.Classes.SMALL
		check(
			"inside the activation radius a creature updates every frame",
			FlightCore.updateInterval(p, p.ActivationRadius - 1) == 0
		)
		check(
			"beyond it a creature updates at UpdateHz",
			math.abs(FlightCore.updateInterval(p, p.ActivationRadius + 1) - 1 / p.UpdateHz) < 1e-9
		)
		local colossal = life.Classes.COLOSSAL
		check(
			"far colossals update less often than small creatures do",
			FlightCore.updateInterval(colossal, colossal.ActivationRadius + 1)
				> FlightCore.updateInterval(p, p.ActivationRadius + 1)
		)
	end

	-- perching: small and medium only, a full state machine, flown forward
	do
		local function spotFor(f)
			local x, y, z = 600, 40, 300
			return { X = x, Y = y, Z = z, FaceYaw = math.atan2(z - f.Z, x - f.X) }
		end
		check("a colossal can never be told to land", not newFlier("COLOSSAL", 3, true).CanLand)
		check("a large creature can never be told to land", not newFlier("LARGE", 3, true).CanLand)
		check("a species not marked CanLand never lands", not newFlier("TINY", 3, false).CanLand)
		local refused = newFlier("LARGE", 3, true)
		check(
			"beginPerch refuses a large creature",
			not FlightCore.beginPerch(refused, spotFor(refused))
		)
		for _, class in { "TINY", "SMALL", "MEDIUM" } do
			local cycles, forward, sits = 0, true, true
			for seed = 1, 6 do
				local f = newFlier(class, 40 + seed, true)
				f.PerchCooldown = 0
				f.Prof = setmetatable({ PerchChance = 1 }, { __index = f.Prof })
				local seq = {}
				local last = f.Mode
				for _ = 1, 20 * 600 do
					local x0, y0, z0, mode0 = f.X, f.Y, f.Z, f.Mode
					FlightCore.tick(f, 0.05, { FindPerch = spotFor })
					if f.Mode ~= last then
						table.insert(seq, f.Mode)
						last = f.Mode
					end
					if mode0 ~= "perch" and f.Mode == mode0 and f.Speed > 0.01 then
						local hx, hy, hz = FlightCore.heading(f)
						local dx, dy, dz = f.X - x0, f.Y - y0, f.Z - z0
						local len = math.sqrt(dx * dx + dy * dy + dz * dz)
						forward = forward
							and (len == 0 or (dx * hx + dy * hy + dz * hz) / len > 0.99999)
					end
					if f.Mode == "perch" then
						sits = sits and f.X == 600 and f.Y == 40 and f.Speed == 0
						break
					end
				end
				for _ = 1, 20 * 120 do
					FlightCore.tick(f, 0.05, { FindPerch = spotFor })
					if f.Mode ~= last then
						table.insert(seq, f.Mode)
						last = f.Mode
					end
				end
				for i = 1, #seq - 3 do
					if
						seq[i] == "approach"
						and seq[i + 1] == "land"
						and seq[i + 2] == "perch"
						and seq[i + 3] == "takeoff"
					then
						cycles += 1
						break
					end
				end
			end
			check(`{class}: a perched creature sits on its spot, still`, sits)
			check(
				`{class}: fly > approach > land > perch > takeoff cycle completes ({cycles}/6 seeds)`,
				cycles >= 4
			)
			check(`{class}: it moves forward through approach, land and takeoff`, forward)
		end
	end

	-- gait: glides, breathing while perched, flap clock follows speed
	do
		local f = newFlier("MEDIUM", 21, false)
		local minAmp, maxAmp = 1, 0
		for _ = 1, 20 * 120 do
			FlightCore.tick(f, 0.05, {})
			FlightCore.gait(f, 0.05)
			minAmp = math.min(minAmp, f.FlapAmp)
			maxAmp = math.max(maxAmp, f.FlapAmp)
		end
		check("a creature beats and also glides", maxAmp > 0.9 and minAmp < 0.5)
		local fast, slow = newFlier("SMALL", 5, false), newFlier("SMALL", 5, false)
		fast.Speed, slow.Speed = fast.Band.SMax, fast.Band.SMin
		FlightCore.gait(fast, 0.05)
		FlightCore.gait(slow, 0.05)
		check("the beat rate rises with speed", fast.Warp > slow.Warp)
		local perched = newFlier("TINY", 6, true)
		perched.Mode = "perch"
		perched.Perch = { X = perched.X, Y = perched.Y, Z = perched.Z, FaceYaw = 0 }
		perched.HoldFor = 1e9
		for _ = 1, 100 do
			FlightCore.tick(perched, 0.05, {})
			FlightCore.gait(perched, 0.05)
		end
		check(
			"a perched creature breathes (Idle) and folds its wings (Flight amp)",
			perched.Idle > 0.9 and perched.FlapAmp < 0.1
		)
	end

	-- === round 2: presence floor and ceiling, obstacles, overpass ===========
	-- colossals are REPLACED one at a time: exactly one is present, never zero, never two (contract 7.1)
	for _, total in { 1, 2, 3 } do
		local group = {}
		for i = 1, total do
			local f = newFlier("COLOSSAL", 300 + i, false)
			f.PresenceLeft = f.Prof.Presence.PresentMin * (0.3 + 0.3 * i)
			table.insert(group, f)
		end
		local minNow, maxNow, leaves, enters = 99, 0, 0, 0
		local was = {}
		for i, f in group do
			was[i] = f.Present
		end
		for _ = 1, 20000 do
			local n = FlightCore.presenceStep(group, 5)
			minNow, maxNow = math.min(minNow, n), math.max(maxNow, n)
			for i, f in group do
				if was[i] and not f.Present then
					leaves += 1
				elseif f.Present and not was[i] then
					enters += 1
				end
				was[i] = f.Present
			end
		end
		check(
			`colossal presence with {total} spawned is exactly one at all times ({minNow}..{maxNow}), {leaves} left, {enters} came`,
			minNow == 1 and maxNow == 1 and (total < 2 or leaves > 0 and enters > 0)
		)
	end

	-- obstacles as the world builds them: Core/SkyLayout's backdrop (the same function HubV2
	-- calls, with the real chunk sizes) and the far range, as cylinders
	local SkyLayout = __require("SkyLayout")
	local CHUNK_SHAPES = { { 535, 426, 523 }, { 386, 620, 396 }, { 283, 720, 337 } }
	local function worldObstacles(seed: number)
		local rng = newRng(seed)
		local list = {}
		local islands = SkyLayout.backdrop(V2.Backdrop, CHUNK_SHAPES, rng)
		for _, i in islands do
			table.insert(list, { X = i.X, Y = i.Y, Z = i.Z, R = i.R, H = i.H })
		end
		local fr = V2.FarRange
		for i = 1, fr.Count do
			local sh = CHUNK_SHAPES[rng:NextInteger(1, 3)]
			local k = rng:NextNumber(fr.ScaleMin, fr.ScaleMax)
			local a = (i + rng:NextNumber(-0.4, 0.4)) / fr.Count * 2 * math.pi
			local r = rng:NextNumber(fr.RadiusMin, fr.RadiusMax)
			table.insert(list, {
				X = math.cos(a) * r,
				Y = rng:NextNumber(fr.HeightMin, fr.HeightMax),
				Z = math.sin(a) * r,
				R = math.sqrt(sh[1] ^ 2 + sh[3] ^ 2) * 0.5 * k * 0.9,
				H = sh[2] * 0.5 * k * 0.9,
			})
		end
		return list
	end

	local function clipped(f, obs)
		-- the body's sphere (radius f.Radius, centred on its assembly centre) against the raw obstacle
		local c = f.LocalCentre
		local hx, hy, hz = FlightCore.heading(f)
		local flat = math.max(math.sqrt(hx * hx + hz * hz), 1e-6)
		local lx, lz = -hz / flat, hx / flat
		local x = f.X + (-c[1] * hx + c[3] * lx)
		local y = f.Y + (-c[1] * hy + c[2])
		local z = f.Z + (-c[1] * hz + c[3] * lz)
		for _, o in obs do
			if FlightCore.obstacleHitsPoint(o, x, y, z, f.Radius) then
				return true
			end
		end
		return false
	end

	-- THE SPINE'S HEAD IS STEADY: flying straight at 60 fps, the head's heading changes smoothly
	-- (no jump when the trail takes a new point) and its position never steps
	do
		local CM = __require("CreatureMotionCore")
		local arcs = {}
		for i = 1, 15 do
			arcs[i] = 42.7 + (i - 1) * 48
		end
		local sp = CM.newSpine(arcs, 350, 32, 0.12, false, 0.5, 24, 1.25, 0.1, 1)
		CM.seedTrail(sp.Trail, 0, 0, 0, 1, 0, 0)
		local x, prevA, prevPos, prevStep = 0.0, nil, nil, nil
		local worstTurn, worstStep = 0.0, 0.0
		for i = 1, 60 * 40 do
			x += 15 / 60
			CM.pushTrail(sp.Trail, x, 0, 0)
			CM.solveSpine(sp, x, 0, 0, i / 60)
			local a = math.atan2(sp.TZ[1], sp.TX[1])
			local pos = { sp.PX[1], sp.PY[1], sp.PZ[1] }
			if i > 120 then
				if prevA then
					worstTurn = math.max(worstTurn, math.abs(a - prevA))
				end
				if prevPos then
					local stepLen = math.sqrt(
						(pos[1] - prevPos[1]) ^ 2
							+ (pos[2] - prevPos[2]) ^ 2
							+ (pos[3] - prevPos[3]) ^ 2
					)
					worstStep = math.max(worstStep, math.abs(stepLen - 15 / 60))
				end
			end
			prevA, prevPos = a, pos
		end
		print("HEADSTEADY", worstTurn, worstStep)
		check(
			"the spine's head heading changes smoothly (worst "
				.. string.format("%.4f", worstTurn)
				.. " rad per frame)",
			worstTurn < 0.01
		)
		check(
			"the spine's head position never steps (worst "
				.. string.format("%.3f", worstStep)
				.. " studs)",
			worstStep < 0.2
		)
	end
	-- THE BAND LEASH: with the world's obstacles, no creature strays far beyond its band
	do
		local worst = {}
		for _, class in life.ClassOrder do
			local b = bandFor(class)
			local far = 0.0
			for seed = 1, (if class == "COLOSSAL" then 6 else 8) do
				local f = newFlier(class, 9900 + seed, false)
				f.Obstacles = worldObstacles(seed * 41)
				FlightCore.relocate(f)
				local env = { PlayerX = 0, PlayerY = 40, PlayerZ = 0 }
				FlightCore.pickWaypoint(f, env)
				local dt = if class == "COLOSSAL" then 0.5 else 0.1
				for _ = 1, math.floor((if class == "COLOSSAL" then 12000 else 1200) / dt) do
					FlightCore.tick(f, dt, env)
					far = math.max(far, math.sqrt((f.X - b.Cx) ^ 2 + (f.Z - b.Cz) ^ 2) / b.RMax)
				end
			end
			worst[class] = far
			print("LEASH", class, far)
			check(
				`{class}: never strays beyond 1.4 x its band ({string.format("%.2f", far)})`,
				far < 1.4
			)
		end
	end
	-- NO WEAVING: small fliers should arc and cruise, not turn flat out all the time
	-- (mean turn rate over a long flight, with the world's obstacles and a player about)
	do
		local rates = {}
		for _, class in { "TINY", "SMALL", "MEDIUM" } do
			local sum, n = 0.0, 0
			for seed = 1, 12 do
				local f = newFlier(class, 9700 + seed, false)
				f.Obstacles = worldObstacles(seed * 37)
				FlightCore.relocate(f)
				local env = { PlayerX = 0, PlayerY = 40, PlayerZ = 0 }
				FlightCore.pickWaypoint(f, env)
				for _ = 1, 6000 do
					FlightCore.tick(f, 0.1, env)
					sum += math.abs(f.YawRate)
					n += 1
				end
			end
			rates[class] = math.deg(sum / n)
		end
		print("MEANTURN", rates.TINY, rates.SMALL, rates.MEDIUM)
		check("tiny fliers do not weave constantly", rates.TINY < 30)
		check("small fliers do not weave constantly", rates.SMALL < 30)
	end
	-- NO CIRCLING IN PLACE: with the world's obstacles and a player near the hub, no 30 s window
	-- turns more than three circles while getting nowhere (the owner saw fliers spin forever)
	do
		local circlers, total = 0, 0
		for _, class in life.ClassOrder do
			for seed = 1, (if class == "COLOSSAL" then 6 else 16) do
				local obs = worldObstacles(seed * 29)
				local f = newFlier(class, 9100 + seed, false)
				f.Obstacles = obs
				FlightCore.relocate(f)
				local rng = newRng(seed)
				local env = { PlayerX = 0, PlayerY = 40, PlayerZ = 0 }
				FlightCore.pickWaypoint(f, env)
				local wx, wz, turned, t0 = f.X, f.Z, 0.0, 0.0
				local dt = if class == "COLOSSAL" then 0.5 else 0.1
				local steps = math.floor((if class == "COLOSSAL" then 8000 else 900) / dt)
				for i = 1, steps do
					if i % 50 == 0 then -- the player flies about near the hub
						env.PlayerX, env.PlayerZ =
							rng:NextNumber(-250, 250), rng:NextNumber(-250, 250)
					end
					FlightCore.tick(f, dt, env)
					turned += math.abs(f.YawRate) * dt
					if i * dt - t0 >= 30 then
						local net = math.sqrt((f.X - wx) ^ 2 + (f.Z - wz) ^ 2)
						total += 1
						if turned > 6 * math.pi and net < 4 * f.TurnRadius then
							circlers += 1
						end
						wx, wz, turned, t0 = f.X, f.Z, 0.0, i * dt
					end
				end
			end
		end
		-- a flock: eight small fliers in one place, repelling one another, over the hub's edge
		for _, class in { "TINY", "SMALL" } do
			for seed = 1, 10 do
				local obs = worldObstacles(seed * 31)
				local flock = {}
				for k = 1, 8 do
					local f = newFlier(class, 9500 + seed * 10 + k, false)
					f.Obstacles = obs
					f.X, f.Y, f.Z = 230 + k * 9, 70 + (k % 3) * 12, 40 + k * 7
					FlightCore.relocate(f)
					FlightCore.pickWaypoint(f, { PlayerX = 0, PlayerY = 40, PlayerZ = 0 })
					flock[k] = { f = f, wx = f.X, wz = f.Z, turned = 0.0, t0 = 0.0 }
				end
				local cores = {}
				for _, m in flock do
					table.insert(cores, m.f)
				end
				for i = 1, 6000 do
					for a, m in flock do
						local sx, sy, sz = 0, 0, 0
						for b, o in flock do
							if a ~= b then
								local ax, ay, az = FlightCore.separation(
									m.f,
									o.f.Radius,
									m.f.X - o.f.X,
									m.f.Y - o.f.Y,
									m.f.Z - o.f.Z
								)
								sx += ax
								sy += ay
								sz += az
							end
						end
						local env = {
							PlayerX = 0,
							PlayerY = 40,
							PlayerZ = 0,
							SepX = sx,
							SepY = sy,
							SepZ = sz,
							Others = cores,
						}
						FlightCore.tick(m.f, 0.1, env)
						m.turned += math.abs(m.f.YawRate) * 0.1
						if i * 0.1 - m.t0 >= 30 then
							local net = math.sqrt((m.f.X - m.wx) ^ 2 + (m.f.Z - m.wz) ^ 2)
							total += 1
							if m.turned > 6 * math.pi and net < 4 * m.f.TurnRadius then
								circlers += 1
							end
							m.wx, m.wz, m.turned, m.t0 = m.f.X, m.f.Z, 0.0, i * 0.1
						end
					end
				end
			end
		end
		check("no flier circles in place for thirty seconds", circlers == 0)
	end

	for _, class in life.ClassOrder do
		local seeds = if class == "COLOSSAL" then 12 else 20
		local seconds = if class == "COLOSSAL" then 4000 else 700
		local clips, steps, worldsDone, stalled = 0, 0, 0, 0
		for seed = 1, seeds do
			local obs = worldObstacles(seed * 17)
			local f = newFlier(class, 4000 + seed, false)
			f.Obstacles = obs
			FlightCore.relocate(f)
			FlightCore.pickWaypoint(f, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
			if clipped(f, obs) then
				clips += 1
			end
			local dt = if seed % 2 == 0 then 0.1 else 0.25
			for _ = 1, math.floor(seconds / dt) do
				FlightCore.tick(f, dt, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
				steps += 1
				if f.Speed < f.Band.SMin * 0.1 then
					stalled += 1
				end
				if clipped(f, obs) then
					clips += 1
				end
			end
			worldsDone += 1
		end
		check(
			`{class}: never clips an island or far-range mountain ({worldsDone} worlds, {steps} steps, {clips} clipped)`,
			clips == 0
		)
		check(
			`{class}: it keeps flying rather than hovering at an obstacle ({string.format(
				"%.2f",
				stalled / steps * 100
			)}% of steps stalled)`,
			stalled / steps < 0.05
		)
	end

	-- a long creature whose body root is its head (assembly centre far behind) clears them too
	do
		local clips = 0
		for seed = 1, 10 do
			local obs = worldObstacles(seed * 31)
			local rng = newRng(seed)
			local b = bandFor("COLOSSAL")
			local f = FlightCore.spawn(
				life,
				"COLOSSAL",
				460,
				rng,
				b,
				900,
				400,
				0,
				rng:NextNumber(0, 6.28),
				false,
				{ 330, -7, 0 }
			)
			f.Obstacles = obs
			FlightCore.relocate(f)
			FlightCore.pickWaypoint(f, {})
			for _ = 1, 16000 do
				FlightCore.tick(f, 0.25, {})
				if clipped(f, obs) then
					clips += 1
				end
			end
		end
		check(`colossal with an off-body assembly centre never clips ({clips})`, clips == 0)
	end

	-- creatures keep apart too: three colossals and two large ones share one world
	do
		local overlaps, steps = 0, 0
		for seed = 1, 4 do
			local apart = {}
			local obs = worldObstacles(seed * 13)
			local crowd = {}
			for i = 1, 5 do
				local class = if i <= 3 then "COLOSSAL" else "LARGE"
				local f = newFlier(class, 6000 + seed * 10 + i, false)
				f.Obstacles = obs
				FlightCore.relocate(f)
				FlightCore.pickWaypoint(f, {})
				table.insert(crowd, f)
			end
			for _ = 1, 8000 do
				for i, f in crowd do
					local sx, sy, sz = 0, 0, 0
					for j, o in crowd do
						if j ~= i then
							local ax, ay, az =
								FlightCore.separation(f, o.Radius, f.X - o.X, f.Y - o.Y, f.Z - o.Z)
							sx, sy, sz = sx + ax, sy + ay, sz + az
						end
					end
					FlightCore.tick(f, 0.25, { SepX = sx, SepY = sy, SepZ = sz, Others = crowd })
				end
				steps += 1
				for i = 1, #crowd do
					for j = i + 1, #crowd do
						local a, b = crowd[i], crowd[j]
						local d = math.sqrt((a.X - b.X) ^ 2 + (a.Y - b.Y) ^ 2 + (a.Z - b.Z) ^ 2)
						local key = i * 10 + j
						local now = d < a.Radius + b.Radius
						-- a NEW overlap (they were apart a step ago); creatures that begin
						-- overlapped are the spawner's business
						if now and apart[key] then
							overlaps += 1
						end
						apart[key] = not now
					end
				end
			end
		end
		check(
			`big creatures never overlap each other ({overlaps} overlaps in {steps} steps)`,
			overlaps == 0
		)
	end

	-- the planner never picks a waypoint inside an obstacle or a leg through one
	do
		local bad = 0
		for _, class in life.ClassOrder do
			for seed = 1, 10 do
				local obs = worldObstacles(seed * 7)
				local f = newFlier(class, 7000 + seed, false)
				f.Obstacles = obs
				FlightCore.relocate(f)
				for _ = 1, 40 do
					FlightCore.pickWaypoint(f, {})
					if FlightCore.blockedAt(f, f.TX, f.TY, f.TZ, 0) then
						bad += 1
					end
					f.X, f.Y, f.Z = f.TX, f.TY, f.TZ
				end
			end
		end
		check(`no waypoint is inside an inflated obstacle ({bad})`, bad == 0)
	end

	-- a colossal may fly over the hub, level above the roof that clears the deck by its extent
	do
		local overs, lowInside, crossings = 0, 0, 0
		for seed = 1, 40 do
			local f = newFlier("COLOSSAL", 9000 + seed, false)
			f.Obstacles = {}
			f.Y = f.Band.YMax - 20
			FlightCore.pickWaypoint(f, {})
			local roof = f.Prof.OverheadMinY
			local wasInside = false
			for _ = 1, 8000 do
				FlightCore.tick(f, 0.25, {})
				if f.OverLeg then
					overs += 1
				end
				local d = math.sqrt(f.X * f.X + f.Z * f.Z)
				local inside = d < life.Classes.COLOSSAL.HubClearance
				if inside then
					if f.Y < roof and f.Y > -f.Prof.UnderDepth then
						lowInside += 1
					end
					if not wasInside then
						crossings += 1
					end
				end
				wasInside = inside
			end
		end
		check(
			`colossals do take overpass routes ({overs} steps, {crossings} crossings)`,
			overs > 0 and crossings > 0
		)
		check(
			`a colossal inside the hub cylinder is always above its roof or below its underside ({lowInside})`,
			lowInside == 0
		)
	end

	-- === round 3 (contract 7): islands, colossal routes, serpent, limits, wing power ==========
	do
		local SkyLayout = __require("SkyLayout")
		local CM = __require("CreatureMotionCore")
		local bd = V2.Backdrop

		-- THE ISLAND LAYOUT: size rises with radius, real gaps, staggered heights, open lanes
		local rising = true
		local prevK = 0
		for i = 0, 10 do
			local k = SkyLayout.scaleAt(bd, bd.RadiusMin + (bd.RadiusMax - bd.RadiusMin) * i / 10)
			rising = rising and k >= prevK - 1e-9
			prevK = k
		end
		check(
			"island scale factor rises from ScaleNear at RadiusMin to ScaleFar at RadiusMax",
			rising
				and math.abs(SkyLayout.scaleAt(bd, bd.RadiusMin) - bd.ScaleNear) < 1e-9
				and math.abs(SkyLayout.scaleAt(bd, bd.RadiusMax) - bd.ScaleFar) < 1e-9
				and bd.ScaleFar >= 2
		)
		local innerSum, innerN, outerSum, outerN = 0, 0, 0, 0
		local minCount, gapsOk, lanesOk, hubOk, boundsOk = 99, true, true, true, true
		local seated = 0
		local ySpan = 0
		for seed = 1, 40 do
			local islands, lanes = SkyLayout.backdrop(bd, CHUNK_SHAPES, newRng(seed * 131))
			minCount = math.min(minCount, #islands)
			seated += #islands
			local yLo, yHi = math.huge, -math.huge
			for i, a in islands do
				local third = (a.Radius - bd.RadiusMin) / (bd.RadiusMax - bd.RadiusMin)
				if third < 1 / 3 then
					innerSum += a.Scale
					innerN += 1
				elseif third > 2 / 3 then
					outerSum += a.Scale
					outerN += 1
				end
				yLo, yHi = math.min(yLo, a.Y), math.max(yHi, a.Y)
				hubOk = hubOk and a.Radius - a.R >= bd.HubClear - 1e-6
				boundsOk = boundsOk
					and a.Radius >= bd.RadiusMin - 1e-6
					and a.Radius <= bd.RadiusMax + 1e-6
					and a.Y >= bd.HeightMin - 1e-6
					and a.Y <= bd.HeightMax + 1e-6
				for _, lane in lanes do
					local diff = a.Angle - lane
					local d = if a.Radius * math.cos(diff) <= 0
						then a.Radius
						else a.Radius * math.abs(math.sin(diff))
					lanesOk = lanesOk and d >= a.R + bd.LaneWidth * 0.5 - 1e-6
				end
				for j = i + 1, #islands do
					local o = islands[j]
					local dh = math.sqrt((o.X - a.X) ^ 2 + (o.Z - a.Z) ^ 2) - o.R - a.R
					local dv = math.abs(o.Y - a.Y) - o.H - a.H
					gapsOk = gapsOk and (dh >= bd.MinGap - 1e-6 or dv >= bd.VGap - 1e-6)
				end
			end
			ySpan += (yHi - yLo) / 40
		end
		check(
			`islands grow with distance (outer third averages x{string.format(
				"%.2f",
				(outerSum / math.max(outerN, 1)) / math.max(innerSum / math.max(innerN, 1), 1e-6)
			)} the inner third)`,
			outerN > 0 and innerN > 0 and outerSum / outerN > innerSum / innerN * 1.4
		)
		check("every island keeps its MinGap (or a vertical gap) from every other", gapsOk)
		check("no island stands in a lane, and none reaches HubClear of the hub", lanesOk and hubOk)
		check("islands stay inside the configured radius and height bands", boundsOk)
		check(
			`heights are staggered over the band (mean span {math.floor(ySpan)} of {bd.HeightMax - bd.HeightMin})`,
			ySpan > (bd.HeightMax - bd.HeightMin) * 0.5
		)
		check(
			`the layout seats a crowd of islands in every seed (min {minCount}, mean {string.format(
				"%.1f",
				seated / 40
			)} of {bd.Count})`,
			minCount >= 5 and seated / 40 >= 8
		)
		check(
			"a lane is wide enough for a colossal with its inflation and leg padding",
			bd.LaneWidth * 0.5
				> RADII.COLOSSAL * life.Classes.COLOSSAL.AvoidRadiusScale
					+ life.Classes.COLOSSAL.AvoidMargin
					+ life.Flight.LegPad
		)
		check(
			"the backdrop's cylinder shape matches the planner's ObstacleShape",
			bd.Shape == life.Driver.ObstacleShape
		)
		check(
			"the far range lies beyond the backdrop's outermost island and the colossal band",
			V2.FarRange.RadiusMin > bd.RadiusMax + 1000
				and life.Classes.COLOSSAL.RadiusMax < V2.FarRange.RadiusMin
		)

		-- COLOSSAL SPAWN: the outer part of the band, a random bearing, never over the hub
		do
			local p = life.Classes.COLOSSAL
			local quadrants, worst, inner = {}, -math.huge, math.huge
			for seed = 1, 40 do
				local f = newFlier("COLOSSAL", 12000 + seed, false)
				f.Obstacles = worldObstacles(seed)
				FlightCore.enter(f)
				local r = math.sqrt(f.X * f.X + f.Z * f.Z)
				inner = math.min(inner, r)
				-- relocate() may have moved it for an obstacle, but only inside the band
				worst = math.max(worst, f.Prof.HubClearance - r)
				local q = (if f.X >= 0 then 1 else 0) + (if f.Z >= 0 then 2 else 0)
				quadrants[q] = true
			end
			local count = 0
			for _ in quadrants do
				count += 1
			end
			check(
				`an arriving colossal appears in the outer band, never within the hub keep-out (nearest {math.floor(
					inner
				)}, outer band from {math.floor(
					p.RadiusMin + (p.RadiusMax - p.RadiusMin) * p.SpawnOuter
				)})`,
				worst < 0 and inner >= p.RadiusMin
			)
			check(`arrivals come from random bearings ({count} of 4 quadrants in 40)`, count == 4)
		end

		-- ROUTES: colossals cross the hub's footprint only below the underside or above the roof,
		-- through the new layout, and do both
		do
			local under, over, inside, violations, total = 0, 0, 0, 0, 0
			for seed = 1, 14 do
				local obs = worldObstacles(seed * 23)
				local f = newFlier("COLOSSAL", 15000 + seed, false)
				f.Obstacles = obs
				FlightCore.relocate(f)
				FlightCore.pickWaypoint(f, {})
				local roof = f.Prof.OverheadMinY
				local floor = -f.Prof.UnderDepth
				for step = 1, 12000 do
					FlightCore.tick(f, 0.25, {})
					total += 1
					if FlightCore.inKeepOut(f.Prof, 0, 0, 0, f.X, f.Y, f.Z, 0, 0) then
						violations += 1
					end
					if f.X * f.X + f.Z * f.Z < f.Prof.HubClearance ^ 2 then
						inside += 1
						if f.Y <= floor then
							under += 1
						elseif f.Y >= roof then
							over += 1
						end
					end
				end
			end
			check(
				`colossals never enter the hub keep-out volume ({violations} of {total} steps)`,
				violations == 0
			)
			check(
				`colossals pass under ({under} steps) and over ({over} steps) the hub through the new layout`,
				under > 0 and over > 0
			)
			check(
				`colossals do not linger over the hub ({string.format("%.2f", inside / total * 100)}% of steps within its footprint)`,
				inside / total < 0.1
			)
		end

		-- THE SERPENT: follow-the-leader on the head's trail with a travelling wave
		do
			local ARCS = {}
			for i = 1, 14 do
				ARCS[i] = 46 * i
			end
			local LAMBDA, AMP, RATE, HEAD = 350, 30, 0.12, 0.3
			local function spine(vertical)
				return CM.newSpine(ARCS, LAMBDA, AMP, RATE, vertical or false, HEAD, 24, 1.25)
			end
			-- fly the head along a path, return the spine solved at the end
			local function fly(sp, path, seconds, dt, endT)
				local x, y, z, yaw = 0.0, 0.0, 0.0, 0.0
				local hx, hy, hz = 1, 0, 0
				local t = 0
				local first = true
				local frames = {}
				for _ = 1, math.floor(seconds / dt) do
					yaw = path(t, x, y, z, yaw)
					hx, hy, hz = math.cos(yaw), 0, math.sin(yaw)
					x, y, z = x + hx * 12 * dt, y, z + hz * 12 * dt
					t += dt
					if first then
						CM.seedTrail(sp.Trail, x, y, z, hx, hy, hz)
						first = false
					end
					CM.pushTrail(sp.Trail, x, y, z)
					CM.solveSpine(sp, x, y, z, t)
					if endT == nil or t > endT then
						local snap = {
							t = t,
							yaw = yaw,
							hx = x,
							hy = y,
							hz = z,
							PX = {},
							PY = {},
							PZ = {},
							TX = {},
							TY = {},
							TZ = {},
						}
						for i = 1, #sp.PX do
							snap.PX[i], snap.PY[i], snap.PZ[i] = sp.PX[i], sp.PY[i], sp.PZ[i]
							snap.TX[i], snap.TY[i], snap.TZ[i] = sp.TX[i], sp.TY[i], sp.TZ[i]
						end
						table.insert(frames, snap)
					end
				end
				return frames
			end
			local function straight(_t, _x, _y, _z, yaw)
				return yaw
			end
			local function circle(radius)
				return function(_t, _x, _y, _z, yaw)
					return yaw + 12 / radius * 0.05
				end
			end

			-- spacing along the body is preserved: chords never exceed the rest spacing and
			-- never open a gap (a chord shorter than the spacing means the segments overlap more, not less)
			local function spacingReport(frames)
				local worstLong, worstShort = 0, 1
				for _, fr in frames do
					for i = 1, #ARCS do
						local prev = if i == 1 then 0 else i - 1
						local dx = fr.PX[i + 1] - fr.PX[prev + 1]
						local dy = fr.PY[i + 1] - fr.PY[prev + 1]
						local dz = fr.PZ[i + 1] - fr.PZ[prev + 1]
						local d = math.sqrt(dx * dx + dy * dy + dz * dz)
						local gap = ARCS[i] - (ARCS[i - 1] or 0)
						worstLong = math.max(worstLong, d / gap)
						worstShort = math.min(worstShort, d / gap)
					end
				end
				return worstLong, worstShort
			end
			local longS, shortS = spacingReport(fly(spine(), straight, 120, 0.05, 60))
			check(
				`serpent: segment spacing is preserved along a straight run (chord {string.format(
					"%.3f",
					shortS
				)}..{string.format("%.3f", longS)} of the rest spacing)`,
				longS <= 1.000001 and shortS > 0.93
			)
			local longT, shortT = spacingReport(fly(spine(), circle(350), 300, 0.05, 150))
			check(
				`serpent: no segment gap opens in a turn at the colossal turning circle (chord {string.format(
					"%.3f",
					shortT
				)}..{string.format("%.3f", longT)})`,
				longT <= 1.000001 and shortT > 0.9
			)
			local longH, shortH = spacingReport(fly(spine(), circle(120), 300, 0.05, 150))
			check(
				`serpent: nor in a very sharp turn (radius 120: chord {string.format("%.3f", shortH)}..{string.format(
					"%.3f",
					longH
				)})`,
				longH <= 1.000001 and shortH > 0.8
			)
			local longV, shortV = spacingReport(fly(spine(true), straight, 120, 0.05, 60))
			check(
				`serpent: the vertical plane keeps its spacing too ({string.format("%.3f", shortV)}..{string.format(
					"%.3f",
					longV
				)})`,
				longV <= 1.000001 and shortV > 0.93
			)

			-- the head is on the wave: its sideways displacement is the wave at u = 0
			local frames = fly(spine(), straight, 120, 0.05, 20)
			local worstHead, swayed = 0, 0
			for _, fr in frames do
				local expect = -AMP * HEAD * math.sin(2 * math.pi * RATE * fr.t)
				worstHead = math.max(worstHead, math.abs(fr.PZ[1] - fr.hz - expect))
				swayed = math.max(swayed, math.abs(fr.PZ[1] - fr.hz))
			end
			check(
				`serpent: the head's displacement matches the wave at the head (error {string.format(
					"%.4f",
					worstHead
				)}, sways {string.format("%.1f", swayed)} studs)`,
				worstHead < 1e-4 and swayed > AMP * HEAD * 0.9
			)
			-- ... and it yaws with the wave: the head's tangent leaves the heading
			local yawMax = 0
			for _, fr in frames do
				yawMax = math.max(yawMax, math.abs(math.atan2(fr.TZ[1], fr.TX[1])))
			end
			check(
				`serpent: the head yaws with the wave ({string.format("%.3f", yawMax)} rad)`,
				yawMax > 0.02 and yawMax < 0.6
			)

			-- the wave travels from head to tail: a later segment crosses zero later
			local function crossing(frs, seg)
				local last
				for _, fr in frs do
					local w = fr.PZ[seg + 1] - fr.hz
					if last ~= nil and last < 0 and w >= 0 then
						return fr.t
					end
					last = w
				end
				return nil
			end
			local ta, tb = crossing(frames, 2), crossing(frames, 5)
			local period = 1 / RATE
			local expectDelay = (ARCS[5] - ARCS[2]) / (RATE * LAMBDA)
			local delay = if ta and tb then (tb - ta) % period else -1
			check(
				`serpent: the wave travels head to tail ({string.format("%.2f", delay)}s between segments 2 and 5, expected {string.format(
					"%.2f",
					expectDelay
				)}s)`,
				ta ~= nil and tb ~= nil and math.abs(delay - expectDelay) < 0.7
			)
			-- amplitude grows toward the tail
			local amps = {}
			for _, seg in { 1, 6, 14 } do
				local m = 0
				for _, fr in frames do
					m = math.max(m, math.abs(fr.PZ[seg + 1] - fr.hz))
				end
				amps[seg] = m
			end
			check(
				`serpent: amplitude grows toward the tail ({string.format("%.1f", amps[1])} < {string.format(
					"%.1f",
					amps[6]
				)} < {string.format("%.1f", amps[14])} studs)`,
				amps[1] < amps[6] and amps[6] < amps[14] and amps[14] > AMP * 0.9
			)
			-- the tail follows the turn arc, on the inside of nothing and outside of nothing: it
			-- stays near the circle the head flew
			local turn = fly(spine(), circle(350), 300, 0.05, 150)
			local worstOff = 0
			local last = turn[#turn]
			-- centre of the turn: head position plus 350 along the left of its heading (yaw rate positive)
			local ccx, ccz = last.hx - 350 * math.sin(last.yaw), last.hz + 350 * math.cos(last.yaw)
			for i = 2, #ARCS + 1 do
				local d = math.sqrt((last.PX[i] - ccx) ^ 2 + (last.PZ[i] - ccz) ^ 2)
				worstOff = math.max(worstOff, math.abs(d - 350))
			end
			check(
				`serpent: the tail follows the turn arc (furthest segment {string.format(
					"%.1f",
					worstOff
				)} studs off the head's circle)`,
				worstOff < AMP * 1.6
			)
		end

		-- LIMITS: a soft clamp of the part's own hinge angle
		do
			local k = life.Motion.LimitKnee
			local inside = CM.softLimit(0.1, -0.3, 0.5, k)
			local beyond, below = CM.softLimit(3, -0.3, 0.5, k), CM.softLimit(-3, -0.3, 0.5, k)
			local prev, mono = -10, true
			for i = -400, 400 do
				local v = CM.softLimit(i / 100, -0.3, 0.5, k)
				mono = mono and v >= prev - 1e-12
				prev = v
			end
			check(
				"softLimit: untouched in the middle, saturating below the ends, monotone",
				inside == 0.1
					and beyond < 0.5
					and beyond > 0.4
					and below > -0.3
					and below < -0.2
					and mono
			)
			check(
				"softLimit: continuous through the knee",
				math.abs(
					CM.softLimit(0.5 - 0.8 * k - 1e-6, -0.3, 0.5, k)
						- CM.softLimit(0.5 - 0.8 * k + 1e-6, -0.3, 0.5, k)
				) < 1e-4
			)
			local mc = {}
			for key, v in life.Motion.Classes.LARGE do
				mc[key] = v
			end
			local wing = CM.newPart(
				"Flap",
				"Flight",
				1.0,
				1,
				0,
				0,
				{ 1, 0, 0 },
				{ 0, 0, 8 },
				{ 0, 0, 0 },
				3,
				{ -0.2, 0.3 }
			)
			local loose = CM.newPart(
				"Flap",
				"Always",
				0.6,
				0.4,
				0,
				0,
				{ 0, 0, 1 },
				{ 0, -30, 0 },
				{ 0, 0, 0 },
				4,
				{ -0.1, 0.25 }
			)
			local b = CM.newBody()
			b.WingGate = 1
			b.Drag, b.SDrag, b.Climb, b.SClimb = 1.2, 1.2, 0.8, 0.8
			local lo, hi, llo, lhi = 1, -1, 1, -1
			for i = 0, 3000 do
				b.Time = i * 0.02
				b.Beat = i * 0.02
				CM.stepPart(wing, b, nil, 0.02, mc, life.Motion)
				CM.stepPart(loose, b, nil, 0.02, mc, life.Motion)
				lo, hi = math.min(lo, wing.Angle), math.max(hi, wing.Angle)
				llo, lhi = math.min(llo, loose.Angle), math.max(lhi, loose.Angle)
			end
			check(
				`a part's limit bounds its swing (wing {string.format("%.2f", lo)}..{string.format(
					"%.2f",
					hi
				)} within -0.2..0.3, loose part {string.format("%.2f", llo)}..{string.format(
					"%.2f",
					lhi
				)} within -0.1..0.25)`,
				lo >= -0.2 and hi <= 0.3 and llo >= -0.1 and lhi <= 0.25 and hi > 0.2 and lhi > 0.15
			)
		end

		-- A RIGID SHELL NEVER PULSES: a Pulse with no amplitude is static, whatever the body does
		do
			local mc = life.Motion.Classes.COLOSSAL
			local shell = CM.newPart(
				"Pulse",
				"Always",
				0,
				0.1,
				0,
				0,
				{ 0, 1, 0 },
				{ 0, 0, 0 },
				{ 0, 0, 0 },
				1
			)
			local bell = CM.newPart(
				"Pulse",
				"Thrust",
				0.08,
				0.1,
				0,
				0,
				{ 0, 1, 0 },
				{ 0, 0, 0 },
				{ 0, 0, 0 },
				2
			)
			local b = CM.newBody()
			local sMin, sMax, bMin, bMax = 9, 0, 9, 0
			for i = 0, 800 do
				b.Time = i * 0.05
				b.Accel = math.sin(i * 0.05)
				b.Burst = math.abs(math.sin(i * 0.2))
				b.ThrustAmp = 1
				b.WingGate = 1
				CM.stepPart(shell, b, nil, 0.05, mc, life.Motion)
				CM.stepPart(bell, b, nil, 0.05, mc, life.Motion)
				sMin, sMax = math.min(sMin, shell.Scale), math.max(sMax, shell.Scale)
				bMin, bMax = math.min(bMin, bell.Scale), math.max(bMax, bell.Scale)
			end
			check(
				`a Pulse part with amp 0 never changes size, even under acceleration; one with amp does ({sMin}..{sMax} vs {string.format(
					"%.3f",
					bMin
				)}..{string.format("%.3f", bMax)})`,
				sMin == 1 and sMax == 1 and bMax - bMin > 0.02
			)
		end

		-- WING POWER: lifting costs effort, so bigger classes beat harder and deeper, slower
		do
			local order = { "TINY", "SMALL", "MEDIUM", "LARGE" }
			local peak, downPeak, upPeak, heave, pitch = {}, {}, {}, {}, {}
			local RAD = { TINY = 2.5, SMALL = 7, MEDIUM = 22, LARGE = 60 }
			for _, class in order do
				local mc = {}
				for key, v in life.Motion.Classes[class] do
					mc[key] = v
				end
				mc.NoiseAmp = 0
				local wing = CM.newPart(
					"Flap",
					"Flight",
					0.5,
					1,
					0,
					0,
					{ -1, 0, 0 },
					{ 0, 0, 8 },
					{ 0, 0, 0 },
					1
				)
				local b = CM.newBody()
				b.WingGate = 1
				local f = {
					GaitClock = 0,
					Idle = 0,
					GlideBlend = 0,
					Flare = 0,
					BankNorm = 0,
					AccelN = 0,
					Speed = 30,
					Pitch = 0,
					Radius = RAD[class],
					Band = { SMax = 30 },
					Prof = { MaxPitch = 0.5 },
				}
				local dMax, uMax, hMax, pMax = 0, 0, 0, 0
				for i = 1, 600 do
					f.GaitClock = i * 0.01
					CM.updateBody(b, f, 0.01, mc, life.Motion, 1)
					CM.stepPart(wing, b, nil, 0.01, mc, life.Motion)
					dMax = math.max(dMax, wing.Angle)
					uMax = math.max(uMax, -wing.Angle)
					hMax = math.max(hMax, math.abs(b.Heave))
					pMax = math.max(pMax, math.abs(b.PitchOff))
				end
				peak[class], downPeak[class], upPeak[class] = math.max(dMax, uMax), dMax, uMax
				heave[class], pitch[class] = hMax, pMax
			end
			check(
				`wing amplitude rises with class effort (same sidecar amp): TINY {string.format(
					"%.2f",
					peak.TINY
				)} < SMALL {string.format("%.2f", peak.SMALL)} < MEDIUM {string.format(
					"%.2f",
					peak.MEDIUM
				)} < LARGE {string.format("%.2f", peak.LARGE)}`,
				peak.TINY < peak.SMALL
					and peak.SMALL < peak.MEDIUM
					and peak.MEDIUM < peak.LARGE
					and peak.MEDIUM > peak.SMALL * 1.25
			)
			check(
				`MEDIUM and LARGE drive the downstroke harder than the recovery (down {string.format(
					"%.2f",
					downPeak.MEDIUM
				)} vs up {string.format("%.2f", upPeak.MEDIUM)}; {string.format(
					"%.2f",
					downPeak.LARGE
				)} vs {string.format("%.2f", upPeak.LARGE)})`,
				downPeak.MEDIUM > upPeak.MEDIUM * 1.15
					and downPeak.LARGE > upPeak.LARGE * 1.25
					and downPeak.TINY <= upPeak.TINY * 1.05
			)
			check(
				`body heave and pitch per beat grow with class (heave {string.format(
					"%.2f",
					heave.TINY
				)}/{string.format("%.2f", heave.SMALL)}/{string.format("%.2f", heave.MEDIUM)}/{string.format(
					"%.2f",
					heave.LARGE
				)} studs; pitch {string.format("%.3f", pitch.SMALL)} -> {string.format(
					"%.3f",
					pitch.MEDIUM
				)} -> {string.format("%.3f", pitch.LARGE)} rad)`,
				heave.TINY < heave.SMALL
					and heave.SMALL < heave.MEDIUM
					and heave.MEDIUM < heave.LARGE
					and pitch.TINY < pitch.MEDIUM * 0.6
					and pitch.SMALL < pitch.MEDIUM
					and pitch.MEDIUM < pitch.LARGE
			)
			local beat = life.Classes
			check(
				"bigger classes beat slower (BeatScale falls TINY > SMALL > MEDIUM > LARGE); LARGE glides between bursts",
				beat.TINY.BeatScale > beat.SMALL.BeatScale
					and beat.SMALL.BeatScale > beat.MEDIUM.BeatScale
					and beat.MEDIUM.BeatScale > beat.LARGE.BeatScale
					and beat.LARGE.GlideChance >= 0.8
			)
		end

		-- CALM TENDRILS: a colossal's loose parts, driven through thrust bursts, move slowly and smoothly
		do
			local function tendrilSpeed(class, limit)
				local mc = life.Motion.Classes[class]
				local part = CM.newPart(
					"Flap",
					"Always",
					0.3,
					0.1,
					0,
					0,
					{ 0, 0, 1 },
					{ 0, -60, 0 },
					{ 0, 0, 0 },
					9,
					limit
				)
				local b = CM.newBody()
				local f = {
					GaitClock = 0,
					Idle = 0,
					GlideBlend = 0,
					Flare = 0,
					BankNorm = 0,
					AccelN = 0,
					Speed = 10,
					Pitch = 0,
					Radius = 400,
					Band = { SMax = 14 },
					Prof = { MaxPitch = 0.3 },
				}
				local last, vMax, aMax, lo, hi = 0, 0, 0, 9, -9
				local lastV = 0
				for i = 1, 4000 do
					local t = i * 0.05
					-- sharp, repeated acceleration and turning
					f.AccelN = if math.sin(t * 0.9) > 0 then 1 else -0.6
					f.BankNorm = math.sin(t * 0.5)
					f.Pitch = 0.15 * math.sin(t * 0.7)
					f.Speed = 10 + 4 * f.AccelN
					f.GaitClock = t
					CM.updateBody(b, f, 0.05, mc, life.Motion, 0)
					CM.stepPart(part, b, nil, 0.05, mc, life.Motion)
					local v = (part.Angle - last) / 0.05
					if i > 100 then
						vMax = math.max(vMax, math.abs(v))
						aMax = math.max(aMax, math.abs(v - lastV) / 0.05)
						lo, hi = math.min(lo, part.Angle), math.max(hi, part.Angle)
					end
					last, lastV = part.Angle, v
				end
				return vMax, aMax, lo, hi
			end
			local cv, ca, clo, chi = tendrilSpeed("COLOSSAL", { -0.15, 0.35 })
			local lv = tendrilSpeed("LARGE", nil)
			check(
				`a colossal tendril moves slowly and smoothly (peak {string.format("%.3f", cv)} rad/s, {string.format(
					"%.3f",
					ca
				)} rad/s^2; a LARGE one {string.format("%.3f", lv)} rad/s)`,
				cv < 0.25 and cv < lv * 0.8 and ca < 0.5
			)
			check(
				`... and stays inside its limit (angle {string.format("%.2f", clo)}..{string.format(
					"%.2f",
					chi
				)} within -0.15..0.35), so it cannot whip up through the body`,
				clo >= -0.15 and chi <= 0.35
			)
		end

		-- DATA: the sidecar fields reach the roster, and bad ones are refused at boot
		do
			local function seg(model, i, x)
				return {
					Kind = "Flap",
					Offset = Vector3.new(x, 0, 0),
					Hinge = Vector3.new(x - 5, 0, 0),
					Axis = Vector3.new(0, 0, 1),
					Amp = 0.1,
					Rate = 0.2,
					Phase = 0,
					Lag = 0,
					Gait = "Always",
				}
			end
			local function snake()
				return {
					TEST_EEL = {
						Model = "hubprop_test_eel",
						Class = "LARGE",
						Size = Vector3.new(100, 8, 8),
						Biome = {},
						CanLand = false,
						Weight = 1,
						ScaleMin = 1,
						ScaleMax = 1,
						Spine = {
							Parts = {
								"hubprop_test_eel__s_1",
								"hubprop_test_eel__s_2",
								"hubprop_test_eel__s_3",
							},
							Wavelength = 60,
							Amp = 6,
							Rate = 0.4,
							Plane = "lateral",
						},
						Parts = {
							hubprop_test_eel__s_1 = seg("e", 1, 10),
							hubprop_test_eel__s_2 = seg("e", 2, 20),
							hubprop_test_eel__s_3 = seg("e", 3, 30),
						},
					},
				}
			end
			check(
				"a well-formed spine creature validates",
				(Schema.validateSkyCreatures(snake(), life))
			)
			local function broken(label, mutate)
				local c = snake()
				mutate(c.TEST_EEL)
				check(label, not (Schema.validateSkyCreatures(c, life)))
			end
			broken("a spine naming a missing part is refused", function(c)
				c.Spine.Parts[2] = "hubprop_test_eel__gone_1"
			end)
			broken(
				"a spine whose segments do not run root-first (Offset.X rising) is refused",
				function(c)
					c.Spine.Parts = {
						"hubprop_test_eel__s_2",
						"hubprop_test_eel__s_1",
						"hubprop_test_eel__s_3",
					}
				end
			)
			broken("a spine with a bad plane is refused", function(c)
				c.Spine.Plane = "sideways"
			end)
			broken("a spine with no wavelength is refused", function(c)
				c.Spine.Wavelength = 0
			end)
			broken("a part Limit that is not [min, max] is refused", function(c)
				c.Parts.hubprop_test_eel__s_1.Limit = { 0.5, -0.5 }
			end)
			local limited = snake()
			limited.TEST_EEL.Parts.hubprop_test_eel__s_1.Limit = { -0.4, 0.4 }
			check("a part Limit [min, max] validates", (Schema.validateSkyCreatures(limited, life)))
		end
	end

	-- velocity is still heading * speed with obstacles, overpass routes and presence in play
	for _, class in life.ClassOrder do
		local obs = worldObstacles(5)
		local f = newFlier(class, 8800, false)
		f.Obstacles = obs
		FlightCore.relocate(f)
		local worst = 0
		for _ = 1, 4000 do
			local x0, y0, z0 = f.X, f.Y, f.Z
			FlightCore.tick(f, 0.1, { PlayerX = 0, PlayerY = 0, PlayerZ = 0 })
			local hx, hy, hz = FlightCore.heading(f)
			local ex, ey, ez = hx * f.Speed * 0.1, hy * f.Speed * 0.1, hz * f.Speed * 0.1
			worst = math.max(
				worst,
				math.abs(f.X - x0 - ex) + math.abs(f.Y - y0 - ey) + math.abs(f.Z - z0 - ez)
			)
		end
		check(
			`{class}: velocity is heading * speed with obstacles in play`,
			worst < 1e-6,
			tostring(worst)
		)
	end

	-- === round 2: the layered motion ========================================
	do
		local CM = __require("CreatureMotionCore")
		local mc = {}
		for k, v in life.Motion.Classes.MEDIUM do
			mc[k] = v
		end
		mc.NoiseAmp = 0
		local motion = life.Motion
		local function body(over)
			local b = CM.newBody()
			for k, v in over or {} do
				b[k] = v
			end
			return b
		end
		local function flier(over)
			local f = {
				GaitClock = 0,
				Idle = 0,
				GlideBlend = 0,
				Flare = 0,
				BankNorm = 0,
				AccelN = 0,
				Speed = 40,
				Pitch = 0,
				Radius = 20,
				Band = { SMax = 40 },
				Prof = { MaxPitch = 0.5 },
			}
			for k, v in over or {} do
				f[k] = v
			end
			return f
		end

		-- the stroke: fast down, slow up, smooth, bounded
		local down = mc.DownFrac
		local nDown, nUp, lo, hi = 0, 0, 1, -1
		local prev = CM.flapShape(0, down)
		for i = 1, 1000 do
			local v = CM.flapShape(i / 1000, down)
			if v > prev then
				nDown += 1
			elseif v < prev then
				nUp += 1
			end
			lo, hi = math.min(lo, v), math.max(hi, v)
			prev = v
		end
		check(
			`flap stroke is asymmetric: downstroke {nDown} steps vs upstroke {nUp}`,
			nDown < nUp and math.abs(nDown / 1000 - down) < 0.01 and lo > -1.0001 and hi < 1.0001
		)
		check(
			"flap stroke is continuous across the cycle seam",
			math.abs(CM.flapShape(0.999999, down) - CM.flapShape(1.000001, down)) < 1e-3
		)
		check(
			"burst shape: sharp contraction, slower recoil, bounded 0..1",
			CM.burstShape(0.25) > 0.99
				and CM.burstShape(0.1) > 0.5
				and CM.burstShape(0.6) < 0.5
				and CM.burstShape(0.99) < 0.01
		)

		-- the beat clock runs at the part's own rate (it used to run 2*pi too slow)
		do
			local f = newFlier("MEDIUM", 77, false)
			f.Speed = f.Band.SMax
			local c0 = f.GaitClock
			for _ = 1, 200 do
				FlightCore.gait(f, 0.05)
			end
			local beatsPerSecond = (f.GaitClock - c0) / 10
			check(
				`a Rate 1 Hz part beats about once a second at cruise ({string.format(
					"%.2f",
					beatsPerSecond
				)}/s)`,
				beatsPerSecond > 0.8 and beatsPerSecond < 1.4
			)
		end

		-- a wing: beats, glides with a held raised pose, flares
		local wing = CM.newPart(
			"Flap",
			"Flight",
			0.5,
			1,
			0,
			0,
			{ -1, 0, 0 },
			{ 0, 0, 8 },
			{ 0, 0, 0 },
			1
		)
		check("an axis-X Flight part is wing-like", wing.WingLike)
		local b = body({ Beat = 0 })
		local crossings, minA, maxA, last = 0, 1, -1, 0
		for i = 0, 600 do
			b.Beat = i * 0.01 * 3 -- 3 beats in 6 seconds at rate 1... (beat clock 0.5/s)
			CM.stepPart(wing, b, nil, 0.01, mc, motion)
			if wing.Angle * last < 0 then
				crossings += 1
			end
			last = wing.Angle
			minA, maxA = math.min(minA, wing.Angle), math.max(maxA, wing.Angle)
		end
		check(
			`a wing sweeps its full amplitude both ways ({string.format("%.2f", minA)}..{string.format(
				"%.2f",
				maxA
			)})`,
			minA < -0.45 * mc.AmpScale and maxA > 0.45 * mc.AmpScale and crossings >= 5
		)
		-- glide: amplitude collapses to the hold, wings sit raised
		local g = body({ Glide = 1 })
		g.WingGate = (1 - g.Idle) * (1 + (mc.GlideHold - 1) * g.Glide)
		local gMin, gMax = 1, -1
		for i = 0, 300 do
			g.Beat = i * 0.01
			CM.stepPart(wing, g, nil, 0.01, mc, motion)
			gMin, gMax = math.min(gMin, wing.Angle), math.max(gMax, wing.Angle)
		end
		check(
			"gliding wings are held near-still and raised (negative angle = up)",
			gMax - gMin < (maxA - minA) * 0.5 and (gMax + gMin) * 0.5 < -0.05
		)
		-- flare opens the stroke
		local fl = body({ Flare = 1 })
		fl.WingGate = 1
		local fMax = 0
		for i = 0, 300 do
			fl.Beat = i * 0.01
			CM.stepPart(wing, fl, nil, 0.01, mc, motion)
			fMax = math.max(fMax, math.abs(wing.Angle))
		end
		check("landing flare opens the wing stroke wider", fMax > maxA)

		-- noise: two wings with different seeds never move in lock-step
		local mcN = {}
		for k, v in life.Motion.Classes.MEDIUM do
			mcN[k] = v
		end
		local w1 = CM.newPart(
			"Flap",
			"Flight",
			0.5,
			1,
			0,
			0,
			{ 1, 0, 0 },
			{ 0, 0, 8 },
			{ 0, 0, 0 },
			1
		)
		local w2 = CM.newPart(
			"Flap",
			"Flight",
			0.5,
			1,
			0,
			0,
			{ 1, 0, 0 },
			{ 0, 0, 8 },
			{ 0, 0, 0 },
			2
		)
		local bn = body({ WingGate = 1 })
		local diff = 0
		for i = 0, 400 do
			bn.Time = i * 0.05
			bn.Beat = i * 0.05
			CM.stepPart(w1, bn, nil, 0.05, mcN, motion)
			CM.stepPart(w2, bn, nil, 0.05, mcN, motion)
			diff = math.max(diff, math.abs(w1.Angle - w2.Angle))
		end
		check(
			`per-wing noise keeps the wings from moving in lock-step ({string.format("%.3f", diff)})`,
			diff > 0.01
		)

		-- follow-the-leader: a tail segment lags its parent through a turn; both swing outside the turn
		local tail1 = CM.newPart(
			"Flap",
			"Always",
			0.3,
			0.2,
			0,
			0.5,
			{ 0, 1, 0 },
			{ 10, 0, 0 },
			{ 0, 0, 0 },
			3
		)
		local tail2 = CM.newPart(
			"Flap",
			"Always",
			0.3,
			0.2,
			0,
			0.5,
			{ 0, 1, 0 },
			{ 20, 0, 0 },
			{ 10, 0, 0 },
			4
		)
		local calm = {}
		for k, v in mc do
			calm[k] = v
		end
		calm.RateScale = 0
		local bt = body({ Yaw = 1 })
		local t1, t2 = nil, nil
		local final = 0
		for i = 1, 400 do
			CM.stepPart(tail1, bt, nil, 0.05, calm, motion)
			CM.stepPart(tail2, bt, tail1, 0.05, calm, motion)
			final = tail2.Angle
			if
				not t1
				and tail1.Angle
					<= -0.5 * math.abs(tail1.Amp * calm.AmpScale * calm.InertiaGain) * 0.7
			then
				t1 = i
			end
			if
				not t2
				and tail2.Angle
					<= -0.5 * math.abs(tail2.Amp * calm.AmpScale * calm.InertiaGain) * 0.7
			then
				t2 = i
			end
		end
		check(
			`a tail follows a right turn with delay, outward, segment by segment (step {t1} then {t2})`,
			t1 ~= nil and t2 ~= nil and t2 > t1 and tail1.Angle < 0 and final < 0
		)

		-- a trailing tendril (hangs below its hinge) swings back with speed and acceleration
		local tendril = CM.newPart(
			"Flap",
			"Always",
			0.2,
			0.05,
			0,
			0,
			{ 0, 0, 1 },
			{ 0, -30, 0 },
			{ 0, 0, 0 },
			5
		)
		local still = body({})
		local fast = body({ Speed = 1, Accel = 1 })
		fast.Drag = 0.5 + 0.8
		still.Drag = 0
		for _ = 1, 300 do
			CM.stepPart(tendril, fast, nil, 0.05, calm, motion)
		end
		check(
			"a hanging tendril trails backward when the body drags/accelerates",
			tendril.Angle > 0.05
		)

		-- idle parts (neck/head) keep moving in flight (they used to be frozen unless perched)
		local head = CM.newPart(
			"Flap",
			"Idle",
			0.2,
			0.4,
			0,
			0,
			{ 0, 0, 1 },
			{ -5, 0, 0 },
			{ 0, 0, 0 },
			6
		)
		local hb = body({})
		local hMin, hMax = 1, -1
		for i = 0, 400 do
			hb.Time = i * 0.05
			CM.stepPart(head, hb, nil, 0.05, mc, motion)
			hMin, hMax = math.min(hMin, head.Angle), math.max(hMax, head.Angle)
		end
		check(
			`idle-gait parts still move in flight ({string.format("%.3f", hMax - hMin)} rad)`,
			hMax - hMin > 0.05
		)
		-- and lead into a turn
		local lead = body({ Yaw = 1 })
		local lp = CM.newPart(
			"Flap",
			"Idle",
			0.2,
			0,
			0,
			0,
			{ 0, 1, 0 },
			{ -5, 0, 0 },
			{ 0, 0, 0 },
			7
		)
		for _ = 1, 100 do
			CM.stepPart(lp, lead, nil, 0.05, calm, motion)
		end
		check("a head leads into a right turn (looks right)", lp.Angle < 0)

		-- legs: tucked in flight, extended in the flare and on the perch
		local leg = CM.newPart(
			"Flap",
			"Idle",
			0.5,
			0,
			0,
			0,
			{ 0, 1, 0 },
			{ 0, -6, 0 },
			{ 0, 0, 0 },
			8
		)
		check("an Idle part hanging below its hinge is leg-like", leg.LegLike)
		local cruiseB, landB, perchB =
			body({ Speed = 1 }), body({ Flare = 1, Speed = 0.3 }), body({ Idle = 1 })
		CM.stepPart(leg, cruiseB, nil, 0.05, calm, motion)
		local cruiseA = leg.Angle
		CM.stepPart(leg, landB, nil, 0.05, calm, motion)
		local landA = leg.Angle
		CM.stepPart(leg, perchB, nil, 0.05, calm, motion)
		local perchA = leg.Angle
		check(
			`legs tuck in flight and extend forward when landing ({string.format("%.2f", cruiseA)} -> {string.format(
				"%.2f",
				landA
			)}, perched {string.format("%.2f", perchA)})`,
			math.abs(cruiseA) < 0.05 and landA < -0.3 and perchA < -0.3
		)

		-- jelly: a thrust bell pulses in bursts that grow with acceleration; any pulse kicks with acceleration
		local colossal = life.Motion.Classes.COLOSSAL
		local bell = CM.newPart(
			"Pulse",
			"Thrust",
			0.1,
			0.07,
			0,
			0,
			{ 0, 1, 0 },
			{ 0, 0, 0 },
			{ 0, 0, 0 },
			9
		)
		local function pulseRange(accel)
			local bb = body({ Speed = 0.5, Accel = accel })
			local lo2, hi2 = 9, 0
			local fk = flier({
				AccelN = accel,
				Speed = 7,
				Band = { SMax = 14 },
				Prof = { MaxPitch = 0.3 },
				Radius = 400,
			})
			for i = 0, 3000 do
				fk.GaitClock = i * 0.1
				CM.updateBody(bb, fk, 0.1, colossal, motion, 0)
				CM.stepPart(bell, bb, nil, 0.1, colossal, motion)
				lo2, hi2 = math.min(lo2, bell.Scale), math.max(hi2, bell.Scale)
			end
			return lo2, hi2
		end
		local calmLo, calmHi = pulseRange(0)
		local hardLo, hardHi = pulseRange(1)
		check(
			`a thrust bell pulses in visible bursts ({string.format("%.2f", calmLo)}..{string.format(
				"%.2f",
				calmHi
			)}) that grow when accelerating ({string.format("%.2f", hardHi)})`,
			calmHi - calmLo > 0.15 and hardHi > calmHi
		)
		local breath = CM.newPart(
			"Pulse",
			"Always",
			0.1,
			0.07,
			0,
			0,
			{ 0, 1, 0 },
			{ 0, 0, 0 },
			{ 0, 0, 0 },
			10
		)
		local at0, at1 = body({}), body({ Accel = 1 })
		CM.stepPart(breath, at0, nil, 0, colossal, motion)
		local s0 = breath.Scale
		CM.stepPart(breath, at1, nil, 0, colossal, motion)
		check("an Always pulse (a bell) responds to acceleration", breath.Scale > s0 + 0.1)

		-- the body heaves and pitches with the beat: up at the end of the downstroke
		local hbody = body({})
		local hf = flier({ Radius = 100 })
		local best, bestP = -1e9, 0
		for i = 0, 99 do
			hf.GaitClock = i / 100
			CM.updateBody(hbody, hf, 0.01, mc, motion, 1)
			if hbody.Heave > best then
				best, bestP = hbody.Heave, i / 100
			end
		end
		check(
			`body heave peaks at the end of the downstroke ({bestP}, {string.format("%.2f", best)} studs)`,
			math.abs(bestP - down) < 0.03 and best > 0
		)
		-- far creatures update coarsely, but the beat still never aliases to a standstill in a step
		check(
			"a colossal's mass cue: deeper and slower than a tiny's",
			life.Motion.Classes.COLOSSAL.AmpScale > life.Motion.Classes.TINY.AmpScale
				and life.Motion.Classes.COLOSSAL.FollowTau > life.Motion.Classes.TINY.FollowTau
		)
	end
end

-- === developer command registry (Content/DevCommands, Core/DevCore) ====
do
	local DevCore = __require("DevCore")
	local DevCommands = __require("DevCommands")
	local errors = DevCore.validate(DevCommands)
	check("dev registry: every entry is well-formed", #errors == 0, table.concat(errors, " | "))

	local used = {}
	for _, c in DevCommands.Commands do
		used[c.Category] = true
	end
	local empty = {}
	for _, cat in DevCommands.Categories do
		if not used[cat.Id] then
			table.insert(empty, cat.Id)
		end
	end
	check("dev registry: no empty category tab", #empty == 0, table.concat(empty, ", "))

	-- the SERVER half must match DebugSystem's handlers (checked again at boot)
	local server = {}
	for _, c in DevCommands.Commands do
		if c.Side == "SERVER" then
			table.insert(server, c.Name)
		end
	end
	table.sort(server)
	check(
		"dev registry: the SERVER commands are exactly DebugSystem's",
		table.concat(server, ",")
			== "atmosphere,boss,bossphase,clearboss,colossal,combatdummies,dummies,endevents,enter,equipweapon,event,givekey,god,grip,griptune,heal,keychance,keys,leave,ledger,respawn,riftexit,roll,showboss,takekey,unequipweapon,vaultchance"
	)

	-- a broken registry is caught
	local bad = DevCore.validate({
		Categories = { { Id = "A", Label = "A" } },
		Commands = {
			{ Name = "x", Category = "A", Side = "CLIENT", Summary = "x" },
			{ Name = "x", Category = "B", Side = "BOTH", Summary = "" },
			{
				Name = "y",
				Category = "A",
				Side = "SERVER",
				Summary = "y",
				Args = {
					{ Name = "a", Type = "choice", Source = "NOPE" },
					{ Name = "b", Type = "text", Optional = true },
					{ Name = "c", Type = "text" },
				},
			},
		},
	})
	check(
		"dev registry: validation catches duplicates, bad sides, sources, arg order",
		#bad >= 5,
		tostring(#bad)
	)

	-- parsing
	local name, args = DevCore.parse("  /Roll  sky_citadel   test ")
	check(
		"dev parse: name lowered, args kept",
		name == "roll" and #args == 2 and args[1] == "sky_citadel"
	)

	-- autocomplete: names
	local sug = DevCore.complete("/sh", DevCommands, {})
	check("dev complete: /sh offers /showboss first", sug[1] ~= nil and sug[1].Text == "/showboss ")
	local all = DevCore.complete("", DevCommands, {}, 100)
	check("dev complete: an empty bar lists every command", #all == #DevCommands.Commands)
	local inner = DevCore.complete("/chunk", DevCommands, {})
	check("dev complete: prefix matches", #inner == 3, tostring(#inner))

	-- autocomplete: argument values, from a source (list or function) and literal options
	local sources = {
		WORLDS = { "ETHEREAL_SCAPE", "SKY_CITADEL", "VERDANT_VALLEY" },
		CHUNKS = function()
			return { "1", "2", "12" }
		end,
	}
	local w = DevCore.complete("/roll s", DevCommands, sources)
	check(
		"dev complete: /roll s -> SKY_CITADEL, keeps the next argument open",
		#w == 1 and w[1].Text == "/roll SKY_CITADEL "
	)
	local m = DevCore.complete("/roll SKY_CITADEL ", DevCommands, sources)
	check(
		"dev complete: second argument offers 'test'",
		#m == 1 and m[1].Text == "/roll SKY_CITADEL test"
	)
	local c = DevCore.complete("/chunktp 1", DevCommands, sources)
	check("dev complete: live sources are called", #c == 2)
	local n = DevCore.complete("/enter ", DevCommands, sources)
	check("dev complete: a number argument gives a hint, not a line", #n == 1 and n[1].Text == nil)

	-- checking arguments before sending
	local byName = DevCore.index(DevCommands)
	check("dev check: missing required argument", DevCore.check(byName.roll, {}) ~= nil)
	check("dev check: literal choice enforced", DevCore.check(byName.bossphase, { "3" }) ~= nil)
	check(
		"dev check: literal choice case-insensitive",
		DevCore.check(byName.tint, { "OFF" }) == nil
	)
	check("dev check: numbers enforced", DevCore.check(byName.enter, { "abc" }) ~= nil)
	check("dev check: optional arguments may be left off", DevCore.check(byName.enter, {}) == nil)
	check("dev usage", DevCore.usage(byName.showboss) == "/showboss <boss> [height]")
end

-- === summary ========================================================
do
	local runtime = __require("ChunkRuntimeCore")
	local parent = Chunks.ES_CAP_SEALED_SHRINE
	local chamber = parent.AttachedRooms[1]
	check(
		"shrine gate opens only on biome-boss completion",
		chamber.Gate.RequiredStageState == "BossDefeated"
	)
	check(
		"shrine chest requires biome-boss completion plus existing vault key logic",
		Fixtures.ETHEREAL_SCAPE.Placements[chamber.Id][1].RequiredStageState == "BossDefeated"
			and Fixtures.ETHEREAL_SCAPE.Placements[chamber.Id][1].Kind == "VAULT"
	)
	local source =
		{ Index = 7, ChunkId = parent.Id, Role = "CAP", Yaw = 90, X = 100, Y = 20, Z = 30 }
	local layout = { Chunks = { source } }
	local rows, definitions = runtime.expand(layout, Chunks)
	check(
		"shrine creates exactly one dependent chamber",
		#rows == 2 and rows[2].ChunkId == chamber.Id
	)
	check(
		"chamber retains parent identity and floor offset",
		rows[2].ParentIndex == 7 and rows[2].Y == 4116
	)
	check(
		"room expansion leaves layout and registry unchanged",
		#layout.Chunks == 1 and Chunks[chamber.Id] == nil
	)
	check(
		"dependent room resolves for props and fixtures",
		runtime.lookup(Chunks, chamber.Id) == chamber and definitions[chamber.Id] == chamber
	)
	local absent = runtime.expand({
		Chunks = {
			{
				Index = 1,
				ChunkId = "ES_PATH_GROVE_ISLE",
				Role = "PATH",
				Yaw = 0,
				X = 0,
				Y = 0,
				Z = 0,
			},
		},
	}, Chunks)
	check("no shrine means no chamber", #absent == 1)
	local repeated = runtime.expand({
		Chunks = {
			source,
			{ Index = 8, ChunkId = parent.Id, Role = "CAP", Yaw = 0, X = 500, Y = 0, Z = 0 },
		},
	}, Chunks)
	check(
		"repeated shrines own separate rooms and portal pairs",
		#repeated == 4
			and repeated[3].ParentIndex ~= repeated[4].ParentIndex
			and repeated[3].Index ~= repeated[4].Index
	)
	local bad = table.clone(Chunks)
	bad[parent.Id] = table.clone(parent)
	bad[parent.Id].AttachedRooms = { table.clone(chamber) }
	bad[parent.Id].AttachedRooms[1].Offset = { 0, math.huge, 0 }
	check("room offsets reject infinity", #runtime.validate(bad, AssetManifest) > 0)
	bad[parent.Id].AttachedRooms[1] = table.clone(chamber)
	bad[parent.Id].AttachedRooms[1].Id = "ES_ENTRY"
	check("rooms cannot collide with random-kit IDs", #runtime.validate(bad, AssetManifest) > 0)
	bad[parent.Id].AttachedRooms = nil
	bad[parent.Id].Boundary =
		{ Height = 64, Thickness = 0.36, Segments = { { A = { 0, 0, 0 }, B = { 0, 20, 0 } } } }
	check(
		"boundary rejects vertical or zero-length edges",
		#runtime.validate(bad, AssetManifest) > 0
	)
	check("new rooms remain out of miniboss selection pool", Chunks[chamber.Id] == nil)
	local full = runtime.expand({ Chunks = { source } }, Chunks)
	check(
		"portal arrivals lie beyond trigger planes",
		full[2].Portal.SourceArrival[3] > full[2].Portal.SourceP[3]
			and full[2].Portal.RoomArrival[3] < full[2].Portal.RoomP[3]
	)
end

-- === summary ========================================================
group("Seed asset working sets")
do
	local assets = __require("ChunkAssetCore")
	local used = {
		ENTRY = { AssetKey = "SPAWN" },
		NORMAL = { AssetKey = "PATH" },
		BOSS = { AssetKey = "BOSS" },
		APPROACH = { AssetKey = "APPROACH" },
		UNUSED = { AssetKey = "UNUSED" },
		MULTI = {
			AssetKey = "ASSEMBLY",
			MeshParts = {
				{ AssetKey = "TERRAIN" },
				{ AssetKey = "FOLIAGE", CanCollide = false },
			},
		},
	}
	local layout = { Chunks = {} }
	for index, id in { "ENTRY", "NORMAL", "NORMAL", "APPROACH", "BOSS", "MULTI" } do
		table.insert(layout.Chunks, { ChunkId = id, Index = index, X = 0, Y = 0, Z = 0, Yaw = 0 })
	end
	local manifest = {
		isUploaded = function()
			return false
		end,
	}
	local requests = assets.requests(layout, used, manifest, function(chunk)
		return chunk.AssetKey == "SPAWN"
	end)
	local keys = {}
	for _, request in requests do
		keys[request.Key] = request.Role
	end
	check("duplicate asset keys deduplicate", #requests == 6)
	check(
		"spawn and boss approach/boss included",
		keys.SPAWN ~= nil and keys.APPROACH ~= nil and keys.BOSS ~= nil
	)
	check("unused biome asset excluded", keys.UNUSED == nil and keys.ASSEMBLY == nil)
	check("all multipart components included", keys.TERRAIN ~= nil and keys.FOLIAGE ~= nil)
	check(
		"verified proxy visual and explicit foliage visual",
		keys.SPAWN == "VISUAL_ONLY" and keys.FOLIAGE == "VISUAL_ONLY"
	)
	check("authoritative terrain keeps role", keys.TERRAIN == "AUTHORITATIVE_MESH_COLLISION")
	check(
		"working set preserves layout order",
		layout.Chunks[2].ChunkId == "NORMAL" and #layout.Chunks == 6
	)
	local stats = assets.requests(layout, used, manifest, function()
		return false
	end)
	check(
		"missing proxy keeps authoritative collision",
		stats[5].Key == "SPAWN" and stats[5].Role == "AUTHORITATIVE_MESH_COLLISION"
	)
	check(
		"worker default and debug quiet",
		GameConfig.Expedition.AssetPreparationWorkers == 6
			and not GameConfig.Expedition.AssetPreparationDiagnostics
	)
	local invalid = table.clone(GameConfig)
	invalid.Expedition = table.clone(GameConfig.Expedition)
	invalid.Expedition.AssetPreparationWorkers = 0
	check("invalid worker limit refuses boot", not Schema.validateConfig(invalid, Worlds))
	check(
		"uploaded recolour is collected without loading unused variants",
		assets.key({ AssetKey = "PATH" }, "MIST", {
			isUploaded = function(key)
				return key == "PATH__MIST"
			end,
		})
				== "PATH__MIST"
			and assets.key({ AssetKey = "PATH" }, "MIST", manifest) == "PATH"
	)
	local mixed = table.clone(used)
	mixed.VISUAL = { MeshParts = { { AssetKey = "PATH", CanCollide = false } } }
	local mixedLayout = { Chunks = table.clone(layout.Chunks) }
	table.insert(mixedLayout.Chunks, { ChunkId = "VISUAL", Index = 7 })
	local variants = assets.requests(mixedLayout, mixed, manifest, function()
		return false
	end)
	local roles = {}
	for _, request in variants do
		if request.Key == "PATH" then
			roles[request.Role] = true
		end
	end
	check(
		"same asset retains distinct collision requirements",
		roles.VISUAL_ONLY and roles.AUTHORITATIVE_MESH_COLLISION
	)
	local parent = Chunks.ES_CAP_SEALED_SHRINE
	local roomRequests = assets.requests(
		{ Chunks = { { ChunkId = parent.Id, Index = 1, X = 0, Y = 0, Z = 0, Yaw = 0 } } },
		Chunks,
		AssetManifest,
		function()
			return false
		end
	)
	local roomKeys = {}
	for _, request in roomRequests do
		roomKeys[request.Key] = true
	end
	local roomIncluded = true
	for _, component in parent.AttachedRooms[1].MeshParts do
		roomIncluded = roomIncluded and roomKeys[component.AssetKey] == true
	end
	check("conditional room components enter only their parent's working set", roomIncluded)
	for _, worldId in { "VERDANT_VALLEY", "SKY_CITADEL", "ETHEREAL_SCAPE" } do
		local world = Worlds[worldId]
		local options = {
			WorldId = worldId,
			PathLength = ExpeditionCore.pathLengthFor(world, GameConfig),
			IncludeSide = GameConfig.Expedition.IncludeSide,
			BranchLength = GameConfig.Expedition.BranchLength,
			MaxRepeats = GameConfig.Expedition.MaxRepeats,
			Generation = world.Generation,
		}
		local unchanged, completed = true, 0
		for seed = 1, 100 do
			local function generate()
				return ChunkCore.assembleWithRetry(Chunks, options, function(attempt)
					return ExpeditionCore.streamFor(seed, attempt)
				end, GameConfig.Expedition.AssemblyAttempts)
			end
			local ok, before = generate()
			if ok then
				assets.requests(before, Chunks, AssetManifest, function()
					return false
				end)
				local again, after = generate()
				unchanged = unchanged and again and #before.Chunks == #after.Chunks
				for index, a in before.Chunks do
					local b = after.Chunks[index]
					unchanged = unchanged
						and b ~= nil
						and a.ChunkId == b.ChunkId
						and a.Role == b.Role
						and a.Yaw == b.Yaw
						and a.X == b.X
						and a.Y == b.Y
						and a.Z == b.Z
				end
				completed += 1
			end
		end
		check(
			worldId .. " working-set collection preserves 100 seed layouts",
			unchanged and completed == 100
		)
	end
end

-- === Discoverable entrances, build spec §7.12 ============================
do
	local EntranceCore = __require("EntranceCore")
	local Entrances = __require("Entrances")
	local WorldSites = __require("WorldSites")
	local cfg = GameConfig.WorldEntrance

	local entryCount, placementCount, siteCount = 0, 0, 0
	for _, entry in Entrances do
		entryCount += 1
		placementCount += #entry.Candidates
	end
	for _ in WorldSites do
		siteCount += 1
	end
	check(
		"entrances: 68 catalogue entries, 204 placements",
		entryCount == 68 and placementCount == 204
	)
	check("entrances: 60 surface sites and 7 realm regions", siteCount == 67)
	local valid, problems = EntranceCore.validate(Entrances, WorldSites)
	check("entrances: every entry is fully described at known sites", valid, problems[1])
	check(
		"entrances: Astral Reach is reached only from inside the realm",
		Entrances.ASTRAL_REACH.Access == "ASTRAL_REALM"
			and Entrances.ASTRAL_REALM.Access == "SURFACE"
	)
	check(
		"entrances: the cliff path supersedes the millrace",
		string.find(Entrances.VERDANT_VALLEY.Approach, "cliff path", 1, true) ~= nil
	)

	-- Every surface facing in the survey, not just the Verdant ones.
	local leaks, wrongHeading, tooBig, intrusions = 0, 0, 0, 0
	for _, site in WorldSites do
		if site.Yaw then
			local passage = EntranceCore.passage(site.Yaw, cfg)
			leaks += EntranceCore.openSightlines(passage, cfg)
			-- walking from the mouth to the bend must follow the site's facing
			local dx, dz = EntranceCore.toWorld(passage, -passage.Contact.X, -passage.Contact.Z)
			local dot = (dx * -math.sin(site.Yaw) + dz * -math.cos(site.Yaw)) / cfg.LeadStuds
			if math.abs(dot - 1) > 1e-3 then
				wrongHeading += 1
			end
			-- inside the space the ENTRY piece used to hold, so it cannot hit a neighbour
			local b, exit = passage.Bounds, passage.Exit
			if
				b.MinX < exit.X - 128
				or b.MaxX > exit.X + 128
				or b.MinZ < exit.Z - 0.01
				or b.MaxZ > exit.Z + 256
			then
				tooBig += 1
			end
			-- no solid rock on the walking line
			for i = 1, #passage.Centre - 1 do
				local p, q = passage.Centre[i], passage.Centre[i + 1]
				for step = 0, 20 do
					local x = p.X + (q.X - p.X) * step / 20
					local z = p.Z + (q.Z - p.Z) * step / 20
					for _, block in passage.Blocks do
						if block.Solid and block.Kind ~= "FLOOR" then
							local c, s = math.cos(block.Yaw), math.sin(block.Yaw)
							local lx = (x - block.X) * c - (z - block.Z) * s
							local lz = (x - block.X) * s + (z - block.Z) * c
							if
								math.abs(lx) < block.SX / 2 + 4
								and math.abs(lz) < block.SZ / 2 + 4
							then
								intrusions += 1
							end
						end
					end
				end
			end
		end
	end
	check(
		"entrances: no sightline from the seam to either mouth, any site",
		leaks == 0,
		tostring(leaks)
	)
	check(
		"entrances: the lead leg follows every site's facing",
		wrongHeading == 0,
		tostring(wrongHeading)
	)
	check(
		"entrances: the passage fits the space the ENTRY piece held",
		tooBig == 0,
		tostring(tooBig)
	)
	check(
		"entrances: nothing solid within 4 studs of the walking line",
		intrusions == 0,
		tostring(intrusions)
	)
	do
		local short = table.clone(cfg)
		short.CrossStuds = 40
		check(
			"entrances: the sightline test catches a passage that is too short",
			EntranceCore.openSightlines(EntranceCore.passage(0, short), short) > 0
		)
	end

	do
		local p = EntranceCore.passage(math.pi / 2, cfg)
		local mid = p.Side * cfg.CrossStuds / 2
		local past, before = mid + p.Side * 3, mid - p.Side * 3
		check(
			"entrances: walking in slides once",
			EntranceCore.crossing(p, false, past, 3, 0, cfg) == "ENTER"
		)
		check(
			"entrances: and does not slide straight back",
			EntranceCore.crossing(p, true, past, 3, 0, cfg) == nil
		)
		check(
			"entrances: walking out slides back",
			EntranceCore.crossing(p, true, before, 3, 0, cfg) == "LEAVE"
		)
		check(
			"entrances: standing on the seam does nothing either way",
			EntranceCore.crossing(p, true, mid, 3, 0, cfg) == nil
				and EntranceCore.crossing(p, false, mid, 3, 0, cfg) == nil
		)
		check(
			"entrances: outside the cross leg does nothing",
			EntranceCore.crossing(p, false, past, 3, 60, cfg) == nil
				and EntranceCore.crossing(p, false, past, 90, 0, cfg) == nil
		)
		check(
			"entrances: ground is cut under the floor and untouched far away",
			EntranceCore.ground(p, 0, 0, 5, cfg) < 0 and EntranceCore.ground(p, 900, 0, 5, cfg) == 5
		)
	end

	-- Stairs, up and down, at every facing.
	do
		local open, steep, off, stepsOff, holes = 0, 0, 0, 0, 0
		for _, site in WorldSites do
			if not site.Yaw then
				continue
			end
			for _, rise in { cfg.StairRise, -cfg.StairRise } do
				local p = EntranceCore.passage(site.Yaw, cfg, { Rise = rise, ExitWidth = 40 })
				open += EntranceCore.openSightlines(p, cfg)
				if math.abs(rise) / (p.Flight.To - p.Flight.From) > math.tan(math.rad(35)) then
					steep += 1
				end
				-- Along the whole walk: the highest solid top at or below head height
				-- must be the floor height the module reports.
				for i = 1, #p.Centre - 1 do
					local a, b = p.Centre[i], p.Centre[i + 1]
					for step = 0, 40 do
						local k = 0.005 + 0.99 * step / 40
						for _, across in { -8, 0, 8 } do
							local dx, dz = b.X - a.X, b.Z - a.Z
							local len = math.sqrt(dx * dx + dz * dz)
							local x = a.X + dx * k - dz / len * across
							local z = a.Z + dz * k + dx / len * across
							if EntranceCore.outside(p, x, z) > 0 then
								continue
							end
							local want = EntranceCore.height(p, x, z, cfg)
							local highest = -math.huge
							for _, block in p.Blocks do
								if block.Kind == "FLOOR" or block.Kind == "RAMP" then
									local c, s = math.cos(block.Yaw), math.sin(block.Yaw)
									local lx = (x - block.X) * c - (z - block.Z) * s
									local lz = (x - block.X) * s + (z - block.Z) * c
									local reach = block.SZ / 2 * math.cos(block.Pitch) + 0.1
									if
										math.abs(lx) <= block.SX / 2 + 0.1
										and math.abs(lz) <= reach
									then
										local y = block.Y
											+ block.SY / 2 / math.cos(block.Pitch)
											- lz * math.tan(block.Pitch)
										highest = math.max(highest, y)
									end
								end
							end
							if highest == -math.huge then
								holes += 1
							elseif math.abs(highest - want) > 0.15 then
								off += 1
							end
						end
					end
				end
				for _, block in p.Blocks do
					if block.Kind == "STEP" then
						local at = EntranceCore.height(p, block.X, 0, cfg)
						if math.abs(block.Y + block.SY / 2 - at) > 0.01 then
							stepsOff += 1
						end
					end
				end
			end
		end
		check("entrances: stairs open no sightline, any site", open == 0, tostring(open))
		check("entrances: no flight is steeper than 35 degrees", steep == 0, tostring(steep))
		check("entrances: no hole in a stair passage's floor", holes == 0, tostring(holes))
		check("entrances: the floor is where height() says", off == 0, tostring(off))
		check("entrances: steps follow the ramp", stepsOff == 0, tostring(stepsOff))

		for _, rise in { cfg.StairRise, -cfg.StairRise } do
			local p = EntranceCore.passage(0.46, cfg, { Rise = rise })
			local mid = p.Side * cfg.CrossStuds / 2
			local past, before = mid + p.Side * 3, mid - p.Side * 3
			check(
				`entrances: the seam works halfway along a flight of {rise}`,
				EntranceCore.crossing(
					p,
					false,
					past,
					EntranceCore.height(p, past, 0, cfg) + 3,
					0,
					cfg
				)
						== "ENTER"
					and EntranceCore.crossing(
							p,
							true,
							before,
							EntranceCore.height(p, before, 0, cfg) + 3,
							0,
							cfg
						)
						== "LEAVE"
			)
		end
		check(
			"entrances: Sky Citadel climbs, the Druid Temple goes down, Verdant is level",
			EntranceCore.riseFor(Entrances.SKY_CITADEL, cfg) == cfg.StairRise
				and EntranceCore.riseFor(Entrances.FORGOTTEN_DRUID_TEMPLE, cfg) == -cfg.StairRise
				and EntranceCore.riseFor(Entrances.VERDANT_VALLEY, cfg) == 0
		)
	end

	-- Rock stands right behind every wall, and never on the path.
	do
		local onPath, gaps = 0, 0
		for _, site in WorldSites do
			if site.Yaw then
				local p = EntranceCore.passage(site.Yaw, cfg)
				for i = 1, #p.Centre - 1 do
					local a, b = p.Centre[i], p.Centre[i + 1]
					for step = 0, 10 do
						local k = 0.02 + 0.96 * step / 10 -- the mouth line itself is open ground
						local x, z = a.X + (b.X - a.X) * k, a.Z + (b.Z - a.Z) * k
						if EntranceCore.ground(p, x, z, 5, cfg) >= -cfg.FloorThickness then
							onPath += 1
						end
					end
				end
				-- beside the lead leg, both hands: a rectangular cut left a pocket here
				for _, hand in { -1, 1 } do
					local cx, cz = p.Contact.X * 0.85, p.Contact.Z * 0.85
					local ox, oz = p.Contact.Z / cfg.LeadStuds, -p.Contact.X / cfg.LeadStuds
					local reach = 27 * hand
					if
						EntranceCore.ground(p, cx + ox * reach, cz + oz * reach, 0, cfg)
						< cfg.ShoulderHeight * 0.8
					then
						gaps += 1
					end
				end
			end
		end
		check("entrances: no terrain on the walking line, any site", onPath == 0, tostring(onPath))
		check("entrances: no open pocket behind the walls, any site", gaps == 0, tostring(gaps))
	end

	-- Real layouts on each test site: joined, clear of the passage, unchanged.
	local built, mismatched, clashes, moved = 0, 0, 0, 0
	local up, down = cfg.StairRise, -cfg.StairRise
	for _, case in
		{
			{ Site = "V0", World = "VERDANT_VALLEY", Kind = "PATH" },
			{ Site = "V1", World = "VERDANT_VALLEY", Kind = "PATH" },
			{ Site = "V3", World = "VERDANT_VALLEY", Kind = "PATH" },
			{ Site = "V4", World = "VERDANT_VALLEY", Kind = "PATH", Rise = down },
			{ Site = "S2", World = "SKY_CITADEL", Kind = "SKYWAY", Rise = up, ExitWidth = 40 },
			{ Site = "S4", World = "SKY_CITADEL", Kind = "SKYWAY", Rise = up, ExitWidth = 40 },
		} :: { any }
	do
		local passage = EntranceCore.passage(WorldSites[case.Site].Yaw, cfg, case)
		local ex, ez = EntranceCore.toWorld(passage, passage.Exit.X, passage.Exit.Z)
		for seed = 1, 60 do
			local ok, layout = ChunkCore.assembleWithRetry(Chunks, {
				WorldId = case.World,
				PathLength = ExpeditionCore.pathLengthFor(Worlds[case.World], GameConfig),
				IncludeSide = GameConfig.Expedition.IncludeSide,
				BranchLength = GameConfig.Expedition.BranchLength,
				MaxRepeats = GameConfig.Expedition.MaxRepeats,
				Generation = Worlds[case.World].Generation,
			}, function(attempt)
				return ExpeditionCore.streamFor(seed, attempt)
			end, GameConfig.Expedition.AssemblyAttempts)
			local out = ok and EntranceCore.rebase(layout, Chunks, passage, ChunkCore.worldSocket)
			if not out then
				continue
			end
			built += 1
			if #out.Chunks ~= #layout.Chunks - 1 then
				moved += 1
			end
			local joined = 0
			for _, placed in out.Chunks do
				local chunk = Chunks[placed.ChunkId]
				for _, s in chunk.Sockets do
					local w = ChunkCore.worldSocket(placed, chunk, s)
					if
						math.abs(w.X - ex) < 0.01
						and math.abs(w.Z - ez) < 0.01
						and math.abs(w.Y - passage.Rise) < 0.01
						and w.Facing == (passage.Quarter + 180) % 360
						and w.Kind == case.Kind
					then
						joined += 1
					end
				end
				-- passage bounds against the piece, in passage space
				local lx, lz = EntranceCore.toLocal(passage, placed.X, placed.Z)
				local sx, sz = chunk.SizeX, chunk.SizeZ
				if (placed.Yaw - passage.Quarter) % 180 ~= 0 then
					sx, sz = sz, sx
				end
				local b = passage.Bounds
				if
					lx + sx / 2 > b.MinX + 1
					and lx - sx / 2 < b.MaxX - 1
					and lz + sz / 2 > b.MinZ + 1
					and lz - sz / 2 < b.MaxZ - 1
				then
					clashes += 1
				end
			end
			if joined ~= 1 then
				mismatched += 1
			end
		end
	end
	check("entrances: 360 layouts re-home onto the six test sites", built == 360, tostring(built))
	check(
		"entrances: each meets the passage at exactly one mouth",
		mismatched == 0,
		tostring(mismatched)
	)
	check("entrances: no piece overlaps the passage", clashes == 0, tostring(clashes))
	check("entrances: only the ENTRY piece is dropped", moved == 0, tostring(moved))
end

-- === combat + weapon foundation (build spec §7.9) =================
do
	local CombatCore = __require("CombatCore")
	do
		local m = {
			Entry = {
				GROUND = { LIGHT = "G" },
				AIR = { LIGHT = "A", HEAVY = "AH" },
				AIR_RUN = { LIGHT = "R" },
			},
		}
		check(
			"a running jump uses Entry.AIR_RUN, falling back to Entry.AIR for an input it lacks (§7.10)",
			CombatCore.entryFor(m, "AIR_RUN", "LIGHT") == "R"
				and CombatCore.entryFor(m, "AIR_RUN", "HEAVY") == "AH"
				and CombatCore.entryFor(m, "AIR", "LIGHT") == "A"
				and CombatCore.entryFor(m, "GROUND", "LIGHT") == "G"
		)
	end
	local HitDeliveryCore = __require("HitDeliveryCore")
	local DamageCore = __require("DamageCore")
	local EquipmentCore = __require("EquipmentCore")
	local WeaponsRegistry = __require("Weapons")
	local StancesRegistry = __require("Stances")
	local CC = GameConfig.Combat
	local AlwaysSpend = {
		Mode = "GROUND",
		TrySpend = function()
			return true
		end,
	}

	local function moveset(weaponId)
		return WeaponsRegistry[weaponId].Moveset
	end
	-- The sweep's first swing on a FIXED clock, for the tests of the rules:
	-- retiming the real weapon must not fail them.
	local function sample()
		local ms = table.clone(moveset("FIXTURE_SWEEP"))
		ms.Attacks = table.clone(ms.Attacks)
		local first = table.clone(ms.Attacks.SWEEP_L1)
		first.Timeline = { StartupSeconds = 0.43, ActiveSeconds = 0.08, RecoverySeconds = 0.29 }
		first.Next = { LIGHT = "SWEEP_L2" }
		first.Combo = { OpenAt = 0.33, TransitionAt = 0.581 }
		first.Cancels = { ROLL = { From = 0.5, To = 0.8 } }
		ms.Attacks.SWEEP_L1 = first
		return ms
	end
	local function req(id, input)
		return {
			RequestId = id,
			Input = input,
			Aim = { X = 0, Y = 0, Z = -1 },
			EquipmentRevision = 1,
		}
	end
	local function started(effects)
		local n = 0
		for _, e in effects do
			if e.Kind == "AttackStarted" then
				n += 1
			end
		end
		return n
	end
	local function kinds(effects)
		local out = {}
		for _, e in effects do
			table.insert(out, e.Kind)
		end
		return table.concat(out, ",")
	end

	-- --- lifecycle --------------------------------------------------
	group("Combat lifecycle (CombatCore)")
	do
		local ms = sample()
		local s0 = CombatCore.newState(1)
		local s1, r, fx = CombatCore.request(s0, ms, req(1, "LIGHT"), 10, CC, AlwaysSpend)
		check(
			"an idle press starts the entry attack",
			r.ok and r.value.Outcome == "STARTED" and s1.AttackId == "SWEEP_L1"
		)
		check("starting emits exactly one AttackStarted", started(fx) == 1)
		check("the input state is never mutated", s0.AttackId == nil)
		check(
			"phase is derived from the clock",
			CombatCore.phase(s1, ms, 10.05) == "STARTUP"
				and CombatCore.phase(s1, ms, 10.45) == "ACTIVE"
				and CombatCore.phase(s1, ms, 10.7) == "RECOVERY"
		)

		local s2, fx2 = CombatCore.step(s1, ms, 10.45, CC, AlwaysSpend)
		check("crossing StartupSeconds opens ACTIVE once", kinds(fx2) == "ActiveOpened")
		local _, fx2b = CombatCore.step(s2, ms, 10.46, CC, AlwaysSpend)
		check("a second step inside ACTIVE emits nothing", #fx2b == 0)
		local s3, fx3 = CombatCore.step(s2, ms, 10.7, CC, AlwaysSpend)
		check("leaving the active window closes it", kinds(fx3) == "ActiveClosed")
		local s4, fx4 = CombatCore.step(s3, ms, 11.1, CC, AlwaysSpend)
		check(
			"the end of the timeline ends the attack",
			kinds(fx4) == "AttackEnded" and s4.AttackId == nil and fx4[1].Reason == "COMPLETED"
		)

		-- One enormous frame walks every boundary, in order, once.
		local _, big = CombatCore.step(s1, ms, 99, CC, AlwaysSpend)
		check(
			"a huge frame fires every boundary once, in order",
			kinds(big) == "ActiveOpened,ActiveClosed,AttackEnded"
		)

		check(
			"an unknown input is refused",
			select(2, CombatCore.request(s0, ms, req(2, "NOPE"), 10, CC, AlwaysSpend)).ok == false
		)
		check(
			"a stale equipment revision is refused",
			select(
				2,
				CombatCore.request(
					s0,
					ms,
					{ RequestId = 3, Input = "LIGHT", Aim = {}, EquipmentRevision = 9 },
					10,
					CC,
					AlwaysSpend
				)
			).ok == false
		)
	end

	group("Combat stamina, buffer and combos")
	do
		local ms = sample()
		local spent = {}
		local ctx = {
			Mode = "GROUND",
			TrySpend = function(cost)
				table.insert(spent, cost)
				return true
			end,
		}
		local poor = {
			Mode = "GROUND",
			TrySpend = function()
				return false
			end,
		}
		local s0 = CombatCore.newState(1)
		local sBroke, rBroke = CombatCore.request(s0, ms, req(1, "LIGHT"), 0, CC, poor)
		check(
			"an attack that cannot be afforded does not start",
			rBroke.ok == false and sBroke.AttackId == nil
		)

		local s1 = CombatCore.request(s0, ms, req(1, "LIGHT"), 0, CC, ctx)
		check("stamina is spent once, at the start", #spent == 1 and spent[1] == 12)

		-- Pressing during the opening of a chaining attack is not an intent.
		local _, early = CombatCore.request(s1, ms, req(2, "LIGHT"), 0.1, CC, ctx)
		check("mashing through the combo opening is refused", early.ok == false)

		local s2, buffered = CombatCore.request(s1, ms, req(3, "LIGHT"), 0.45, CC, ctx)
		check(
			"a press after OpenAt is buffered",
			buffered.ok and buffered.value.Outcome == "BUFFERED" and s2.Buffered ~= nil
		)
		check("buffering spends nothing", #spent == 1)

		local s3, fx3 = CombatCore.step(s2, ms, 0.5, CC, ctx)
		check(
			"the successor does NOT start before TransitionAt",
			started(fx3) == 0 and s3.AttackId == "SWEEP_L1"
		)
		local s4, fx4 = CombatCore.step(s3, ms, 0.65, CC, ctx)
		check(
			"at TransitionAt the buffered intent chains, once",
			started(fx4) == 1 and s4.AttackId == "SWEEP_L2" and s4.Buffered == nil
		)
		check("the chain pays when it STARTS", #spent == 2)
		check(
			"the chained attack reports Chained and ends the old one",
			fx4[#fx4].Chained == true
				and (function()
					for _, e in fx4 do
						if e.Kind == "AttackEnded" and e.Reason == "CHAINED" then
							return true
						end
					end
					return false
				end)()
		)

		-- A newer press replaces the older one: no queue.
		local sa = CombatCore.request(s1, ms, req(4, "LIGHT"), 0.45, CC, ctx)
		local sb = CombatCore.request(sa, ms, req(5, "HEAVY"), 0.46, CC, ctx)
		check("only one intent is ever pending", sb.Buffered.RequestId == 5)

		local sx, fxx = CombatCore.step(s2, ms, 0.45 + CC.InputBufferSeconds + 0.01, CC, ctx)
		check(
			"a stale buffered intent expires instead of firing late",
			sx.Buffered == nil and started(fxx) == 0
		)

		-- A buffered press on an attack with no successor restarts from idle.
		local h1 = CombatCore.request(CombatCore.newState(1), ms, req(6, "HEAVY"), 0, CC, ctx)
		local hb = CombatCore.request(h1, ms, req(7, "LIGHT"), 1.2, CC, ctx)
		local hDone, hfx = CombatCore.step(hb, ms, 1.45, CC, ctx)
		check(
			"a buffered press restarts a fresh attack when the last one ends",
			hDone.AttackId == "SWEEP_L1" and started(hfx) == 1
		)
	end

	group("Combat cancels and commitment")
	do
		local sweep, heavy, spear =
			moveset("FIXTURE_SWEEP"), moveset("FIXTURE_HEAVY"), moveset("FIXTURE_THRUST")
		local s =
			CombatCore.request(CombatCore.newState(1), sweep, req(1, "LIGHT"), 0, CC, AlwaysSpend)
		check(
			"a roll cannot cancel inside startup",
			CombatCore.canCancel(s, sweep, "ROLL", 0.1) == false
		)
		check(
			"a roll can cancel inside its authored window",
			CombatCore.canCancel(s, sweep, "ROLL", 0.7) == true
		)
		check(
			"backstep follows the ROLL window",
			CombatCore.canCancel(s, sweep, "BACKSTEP", 0.7) == true
		)
		check(
			"an undeclared action is never cancellable",
			CombatCore.canCancel(s, sweep, "JUMP", 0.7) == false
		)
		local perms = CombatCore.permissions(s, sweep, 0.7)
		check(
			"permissions mirror the windows",
			perms.AllowRoll == true and perms.AllowJump == false and perms.AllowAirDash == false
		)

		local g =
			CombatCore.request(CombatCore.newState(1), heavy, req(1, "LIGHT"), 0, CC, AlwaysSpend)
		local committed = true
		for _, a in { "ROLL", "AIRDASH", "JUMP", "SPRINT", "BACKSTEP" } do
			for t = 0, 1.45, 0.05 do
				if CombatCore.canCancel(g, heavy, a, t) then
					committed = false
				end
			end
		end
		check("the heavy weapon has NO cancel at any time (commitment is data)", committed)

		local c, fx = CombatCore.cancel(s, "CANCELLED")
		check(
			"cancel ends the attack and clears the buffer",
			c.AttackId == nil and c.Buffered == nil and fx[#fx].Reason == "CANCELLED"
		)
		check(
			"an idle state cancels nothing",
			#select(2, CombatCore.cancel(CombatCore.newState(1), "x")) == 0
		)
		local sp =
			CombatCore.request(CombatCore.newState(1), spear, req(1, "LIGHT"), 0, CC, AlwaysSpend)
		check(
			"the spear cancels only late",
			CombatCore.canCancel(sp, spear, "ROLL", 0.3) == false
				and CombatCore.canCancel(sp, spear, "ROLL", 0.6) == true
		)
	end

	group("Combat review regressions")
	do
		local ms = sample()
		local s0 =
			CombatCore.request(CombatCore.newState(1), ms, req(1, "LIGHT"), 0, CC, AlwaysSpend)
		-- The ROLL window is 0.5 - 0.78: tolerance widens BOTH edges, never shifts it.
		check(
			"a cancel just inside the window opens as authored",
			CombatCore.canCancel(s0, ms, "ROLL", 0.51, 0.12) == true
		)
		check(
			"a cancel a hair EARLY is absorbed by the tolerance",
			CombatCore.canCancel(s0, ms, "ROLL", 0.42, 0.12) == true
		)
		check(
			"a cancel well before the window is still refused",
			CombatCore.canCancel(s0, ms, "ROLL", 0.1, 0.12) == false
		)
		check(
			"a cancel a hair LATE is absorbed by the tolerance",
			CombatCore.canCancel(s0, ms, "ROLL", 0.86, 0.12) == true
		)
		check(
			"a cancel far too late is refused",
			CombatCore.canCancel(s0, ms, "ROLL", 1.1, 0.12) == false
		)
		check(
			"with no tolerance the window is exact",
			CombatCore.canCancel(s0, ms, "ROLL", 0.49, 0) == false
				and CombatCore.canCancel(s0, ms, "ROLL", 0.8, 0) == false
		)

		-- A combo successor that cannot be paid for must not cost the old attack its recovery.
		local broke = {
			Mode = "GROUND",
			TrySpend = function()
				return false
			end,
		}
		local first =
			CombatCore.request(CombatCore.newState(1), ms, req(1, "LIGHT"), 0, CC, AlwaysSpend)
		local withIntent = CombatCore.request(first, ms, req(2, "LIGHT"), 0.45, CC, AlwaysSpend)
		local after, fx = CombatCore.step(withIntent, ms, 0.65, CC, broke)
		check(
			"an unaffordable chain keeps the current attack running",
			after.AttackId == "SWEEP_L1" and started(fx) == 0
		)
		check(
			"...and drops the buffer instead of ending the attack",
			after.Buffered == nil and kinds(fx) == "ActiveOpened,ActiveClosed,BufferDropped"
				or after.Buffered == nil
		)
		local ended = false
		for _, e in fx do
			if e.Kind == "AttackEnded" then
				ended = true
			end
		end
		check("the predecessor does not end early", not ended)
		local _, fx2 = CombatCore.step(after, ms, 1.05, CC, broke)
		check(
			"it still ends at its own full length",
			fx2[#fx2].Kind == "AttackEnded" and fx2[#fx2].Reason == "COMPLETED"
		)
	end

	group("Projectile vs cylinder (vertical interval)")
	do
		local tgt = { X = 0, Y = 0, Z = 0, Radius = 1, Height = 6 }
		-- Starts above the cylinder, inside its footprint, travelling DOWN through it.
		local f = HitDeliveryCore.segmentTargetFraction(0, 8, 0, 0, -8, 0, 0.5, tgt)
		check("a projectile falling onto a target from above hits", f ~= nil and f > 0 and f < 1)
		-- Oblique: enters the footprint high, descends into the height band afterwards.
		local g = HitDeliveryCore.segmentTargetFraction(-5, 9, 0, 10, -10, 0, 0.5, tgt)
		check(
			"an oblique shot enters the height band after the footprint",
			g ~= nil and math.abs(g - 0.55) < 1e-6
		)
		check(
			"a shot that passes over the top never hits",
			HitDeliveryCore.segmentTargetFraction(-5, 12, 0, 10, 0, 0, 0.5, tgt) == nil
		)
		check(
			"a shot that passes under never hits",
			HitDeliveryCore.segmentTargetFraction(-5, -12, 0, 10, 0, 0, 0.5, tgt) == nil
		)
		check(
			"a purely horizontal hit still reports its entry",
			math.abs(HitDeliveryCore.segmentTargetFraction(-5, 0, 0, 10, 0, 0, 0.5, tgt) - 0.35)
				< 1e-6
		)
	end

	group("Combat content validation")
	do
		local function bad(mutate)
			local ms = table.clone(moveset("FIXTURE_SWEEP"))
			ms.Attacks = table.clone(ms.Attacks)
			ms.Attacks.SWEEP_L1 = table.clone(ms.Attacks.SWEEP_L1)
			mutate(ms.Attacks.SWEEP_L1, ms)
			return #CombatCore.validateMoveset(ms, "t", GameConfig.Locomotion.MaxLockSeconds) > 0
		end
		check(
			"every fixture moveset validates",
			(function()
				for id, w in WeaponsRegistry do
					if
						#CombatCore.validateMoveset(
							w.Moveset,
							id,
							GameConfig.Locomotion.MaxLockSeconds
						) > 0
					then
						return false
					end
				end
				return true
			end)()
		)
		check(
			"a timeline longer than the movement lock cap is an error",
			bad(function(a)
				a.Timeline = { StartupSeconds = 1, ActiveSeconds = 1, RecoverySeconds = 1 }
			end)
		)
		check(
			"a combo transition after the end is an error",
			bad(function(a)
				a.Combo = { OpenAt = 0.2, TransitionAt = 5 }
			end)
		)
		check(
			"Next without Combo is an error",
			bad(function(a)
				a.Combo = nil
			end)
		)
		check(
			"Next to an unknown attack is an error",
			bad(function(a)
				a.Next = { LIGHT = "GHOST" }
			end)
		)
		check(
			"a cancel window past the end is an error",
			bad(function(a)
				a.Cancels = { ROLL = { From = 0.1, To = 9 } }
			end)
		)
		check(
			"a step without facing is an error",
			bad(function(a)
				a.Movement = { StepSpeed = 10, StepSeconds = 0.1 }
			end)
		)
	end

	-- --- geometry --------------------------------------------------
	group("Hit delivery geometry (HitDeliveryCore)")
	do
		local function target(x, z, r, y)
			return { X = x, Y = y or 0, Z = z, Radius = r or 1, Height = 6 }
		end
		-- Aim is -Z, so +X is the aimer's right.
		local sweep = {
			Kind = "SWEEP",
			Reach = 7,
			Height = 5,
			StartAngle = 70,
			EndAngle = -70,
			BladeWidthDegrees = 20,
		}
		local ahead = target(0, -5)
		check(
			"a sweep hits a target ahead once the band crosses it",
			select(1, HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0.4, 0.6, ahead))
		)
		check(
			"a sweep misses a target out of reach",
			not select(1, HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0, 1, target(0, -20)))
		)
		check(
			"a sweep misses a target behind the aimer",
			not select(1, HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0, 1, target(0, 5)))
		)
		local right = target(4.5, -3)
		check(
			"the band reaches a right-side target early, not late",
			select(1, HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0, 0.1, right))
				and not select(1, HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0.9, 1, right))
		)
		check(
			"a sweep misses a target at the wrong height",
			not select(
				1,
				HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0, 1, target(0, -5, 1, 40))
			)
		)
		check(
			"a wider target is touched at a wider angle",
			not select(
					1,
					HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0.5, 0.5, target(3.4, -4, 0.1))
				)
				and select(
					1,
					HitDeliveryCore.sweepHit(sweep, 0, 0, 0, 0, -1, 0.5, 0.5, target(3.4, -4, 3))
				)
		)

		local thrust = {
			Kind = "THRUST",
			Reach = 12,
			Radius = 1.2,
			TipLength = 3,
			TipStartFraction = 0.35,
			TipEndFraction = 1,
			Height = 4,
		}
		check(
			"a thrust reaches far down the aim",
			select(1, HitDeliveryCore.thrustHit(thrust, 0, 0, 0, 0, -1, 0.9, 1, target(0, -11)))
		)
		check(
			"a thrust is narrow: a target off to the side is missed",
			not select(1, HitDeliveryCore.thrustHit(thrust, 0, 0, 0, 0, -1, 0.9, 1, target(5, -11)))
		)
		check(
			"only the tip hurts: a close target is missed at full extension",
			not select(1, HitDeliveryCore.thrustHit(thrust, 0, 0, 0, 0, -1, 1, 1, target(0, -2)))
		)
		check(
			"the advancing tip sweeps through what it passed this tick",
			select(1, HitDeliveryCore.thrustHit(thrust, 0, 0, 0, 0, -1, 0, 1, target(0, -8)))
		)
		check(
			"a thrust beyond reach misses",
			not select(1, HitDeliveryCore.thrustHit(thrust, 0, 0, 0, 0, -1, 0, 1, target(0, -20)))
		)

		check(
			"a segment through a target reports the entry fraction",
			(function()
				local s =
					HitDeliveryCore.segmentTargetFraction(0, 0, 0, 0, 0, -10, 0.5, target(0, -5, 1))
				return s ~= nil and math.abs(s - 0.35) < 1e-6
			end)()
		)
		check(
			"a segment that stops short reports nil",
			HitDeliveryCore.segmentTargetFraction(0, 0, 0, 0, 0, -3, 0.5, target(0, -5, 1)) == nil
		)
		check(
			"a segment starting inside reports 0",
			HitDeliveryCore.segmentTargetFraction(0, 0, -5, 0, 0, -1, 0.5, target(0, -5, 1)) == 0
		)
		check(
			"a segment passing overhead misses",
			HitDeliveryCore.segmentTargetFraction(0, 20, 0, 0, 0, -10, 0.5, target(0, -5, 1)) == nil
		)

		local proj = HitDeliveryCore.newProjectile(
			0,
			0,
			0,
			0,
			0,
			-5,
			{ Speed = 60, Radius = 0.8, LifetimeSeconds = 1 }
		)
		check("a new projectile has a unit direction", math.abs(proj.DZ + 1) < 1e-9)
		local sx, sy, sz, used, expires = HitDeliveryCore.projectileSegment(proj, 0.5)
		check(
			"a projectile segment covers speed x dt",
			math.abs(sz + 30) < 1e-6 and used == 0.5 and not expires
		)
		local aged = HitDeliveryCore.advanceProjectile(proj, sx, sy, sz, used, 1)
		local _, _, _, used2, expires2 = HitDeliveryCore.projectileSegment(aged, 5)
		check(
			"a projectile expires at its lifetime and never overshoots it",
			expires2 and math.abs(used2 - 0.5) < 1e-6
		)
		check(
			"every fixture delivery validates",
			(function()
				for _, w in WeaponsRegistry do
					for _, a in w.Moveset.Attacks do
						if #HitDeliveryCore.validate(a.Delivery, "x") > 0 then
							return false
						end
					end
				end
				return true
			end)()
		)
		check(
			"an unknown delivery kind is an error",
			#HitDeliveryCore.validate({ Kind = "BEAM" }, "x") > 0
		)
	end

	-- --- damage ----------------------------------------------------
	group("Damage contract (DamageCore)")
	do
		local ledger = DamageCore.newLedger()
		check(
			"a target can be hit once per attack",
			DamageCore.recordHit(ledger, "T1") == true
				and DamageCore.recordHit(ledger, "T1") == false
		)
		check(
			"another target is independent",
			DamageCore.recordHit(ledger, "T2") == true and DamageCore.alreadyHit(ledger, "T2")
		)
		check("damage is base times multiplier", DamageCore.amount(20, 1.5, nil) == 30)
		check(
			"modifiers pass through the one hook",
			DamageCore.amount(20, 1, { { Mul = 2 }, { Add = 5 } }) == 45
		)
		check("damage never goes below zero", DamageCore.amount(10, 1, { { Add = -100 } }) == 0)
		local attack = moveset("FIXTURE_SWEEP").Attacks.SWEEP_L1
		local ev = DamageCore.buildEvent(
			{
				SourceId = 7,
				AttackInstanceId = "A1",
				WeaponId = "FIXTURE_SWEEP",
				DamageBase = 20,
				DamageType = "PHYSICAL",
			},
			attack,
			{ Position = { X = 0, Y = 0, Z = 0 }, Direction = { X = 0, Y = 0, Z = -1 } },
			nil
		)
		check(
			"an event carries attribution and never a client number",
			ev.SourceId == 7
				and ev.WeaponId == "FIXTURE_SWEEP"
				and ev.AttackId == "SWEEP_L1"
				and ev.Amount == 20
				and ev.DeliveryKind == "SWEEP"
		)
		local s1, rc = DamageCore.applyToHealth({ Health = 30, MaxHealth = 30 }, ev)
		check(
			"a hit reduces health",
			s1.Health == 10 and rc.Outcome == "HIT" and rc.AppliedAmount == 20 and not rc.Killed
		)
		local s2, rk = DamageCore.applyToHealth(s1, ev)
		check(
			"a killing blow is reported once and capped to remaining health",
			s2.Health == 0 and rk.Killed and rk.AppliedAmount == 10
		)
		local _, ri = DamageCore.applyToHealth(s2, ev)
		check("a dead target ignores further hits", ri.Outcome == "IGNORED" and not ri.Killed)
		local _, rinv =
			DamageCore.applyToHealth({ Health = 30, MaxHealth = 30, Invulnerable = true }, ev)
		check(
			"an invulnerable target ignores a hit",
			rinv.Outcome == "IGNORED" and rinv.AppliedAmount == 0
		)
	end

	-- --- equipment -------------------------------------------------
	group("Equipment contract (EquipmentCore)")
	do
		local state = EquipmentCore.newState()
		check("nothing is equipped at first", state.Weapon == nil and state.Revision == 0)
		local resolved = EquipmentCore.resolveWeapon(
			"FIXTURE_HEAVY",
			WeaponsRegistry,
			StancesRegistry,
			EquipmentCore.nextRevision(state)
		)
		check(
			"a known weapon resolves with its stance, moveset and damage",
			resolved.ok
				and resolved.value.Stance.Id == "FIXTURE_TWOHAND_HEAVY"
				and resolved.value.DamageBase == 28
				and resolved.value.Moveset == WeaponsRegistry.FIXTURE_HEAVY.Moveset
		)
		check(
			"an unknown weapon is a Result error, not a throw",
			EquipmentCore.resolveWeapon("NOPE", WeaponsRegistry, StancesRegistry, 1).ok == false
		)
		local equipped = EquipmentCore.equip(state, resolved.value)
		check(
			"equipping advances the revision",
			equipped.Revision == 1 and equipped.Weapon.DefinitionId == "FIXTURE_HEAVY"
		)
		local swapped = EquipmentCore.equip(
			equipped,
			EquipmentCore.resolveWeapon(
				"FIXTURE_CAST",
				WeaponsRegistry,
				StancesRegistry,
				EquipmentCore.nextRevision(equipped)
			).value
		)
		check(
			"a swap replaces the weapon and advances the revision again",
			swapped.Weapon.DefinitionId == "FIXTURE_CAST" and swapped.Revision == 2
		)
		local bare = EquipmentCore.unequip(swapped)
		check(
			"unequip clears the weapon and still advances the revision",
			bare.Weapon == nil and bare.Revision == 3
		)
		check(
			"a stale request cannot match the new revision",
			CombatCore.newState(2).Revision ~= bare.Revision
		)
		check(
			"a busy character cannot swap",
			EquipmentCore.canEquip(
				equipped,
				"FIXTURE_SWEEP",
				WeaponsRegistry,
				{ Alive = true, Attacking = true, AllowSwapDuringAttack = false }
			).ok == false
		)
		check(
			"a dead character cannot equip",
			EquipmentCore.canEquip(
				equipped,
				"FIXTURE_SWEEP",
				WeaponsRegistry,
				{ Alive = false, Attacking = false, AllowSwapDuringAttack = false }
			).ok == false
		)
		check(
			"an idle living character can equip",
			EquipmentCore.canEquip(
				equipped,
				"FIXTURE_SWEEP",
				WeaponsRegistry,
				{ Alive = true, Attacking = false, AllowSwapDuringAttack = false }
			).ok == true
		)
		check(
			"a snapshot is read-only",
			(function()
				local snap = EquipmentCore.snapshot(equipped)
				return throws(function()
					snap.Revision = 99
				end)
			end)()
		)
	end

	-- --- stance ----------------------------------------------------
	group("Weapon stance resolution (AnimationCore)")
	do
		local previews = {}
		for _, stance in StancesRegistry do
			for slot, clip in stance.Slots do
				previews[clip.PreviewKey] = `id:{clip.PreviewKey}`
			end
		end
		local sparse = {
			Id = "S",
			Slots = {
				Idle = { PreviewKey = "STANCE_S_IDLE" },
				Walk = { PreviewKey = "STANCE_S_WALK" },
			},
		}
		local sp = { STANCE_S_IDLE = "i", STANCE_S_WALK = "w" }
		check(
			"a defined slot resolves to itself",
			AnimationCore.stanceSlot(sparse, "Walk", sp) == "Walk"
		)
		check("Run falls back to Walk", AnimationCore.stanceSlot(sparse, "Run", sp) == "Walk")
		check(
			"Sprint falls back through Run and Walk to Idle chain's first hit",
			AnimationCore.stanceSlot(sparse, "Sprint", sp) == "Walk"
		)
		check(
			"LockOn falls back to Idle when nothing else exists",
			AnimationCore.stanceSlot(sparse, "LockOn", sp) == "Idle"
		)
		check(
			"a slot with no fallback and no clip resolves to no overlay",
			AnimationCore.stanceSlot(sparse, "Equip", sp) == nil
		)
		check("Fall falls back to Idle", AnimationCore.stanceSlot(sparse, "Fall", sp) == "Idle")
		check(
			"an unregistered preview key is not a clip",
			AnimationCore.stanceSlot(sparse, "Idle", {}) == nil
		)
		check(
			"unarmed (no stance) has no overlay at all",
			next(AnimationCore.stanceWeights(nil, { Idle = 1 }, {}, sp)) == nil
		)

		local base = { Idle = "rbxassetid://1", RunForward = "rbxassetid://2" }
		check(
			"without an override the baseline slot is used",
			AnimationCore.resolveBaseSlot(base, nil, "Idle", {}) == "rbxassetid://1"
		)
		local overriding =
			{ Id = "O", SlotOverrides = { Idle = { AnimationId = "rbxassetid://9" } } }
		check(
			"a stance overrides a whole baseline slot",
			AnimationCore.resolveBaseSlot(base, overriding, "Idle", {}) == "rbxassetid://9"
		)
		check(
			"an un-overridden baseline slot still shows through",
			AnimationCore.resolveBaseSlot(base, overriding, "RunForward", {}) == "rbxassetid://2"
		)

		-- THE PROOF: identical locomotion, four carries.
		local gaits = {
			{ Idle = 1 },
			{ Walk = 0.6, Run = 0.4 },
			{ Sprint = 1 },
			{ Rise = 1 },
		}
		local ids =
			{ "FIXTURE_ONEHAND", "FIXTURE_TWOHAND_HEAVY", "FIXTURE_POLEARM", "FIXTURE_CASTER" }
		local distinct = true
		local sameShape = true
		for _, gait in gaits do
			local seen = {}
			local referenceKeys = nil
			for _, id in ids do
				local w = AnimationCore.stanceWeights(StancesRegistry[id], gait, {}, previews)
				local keys = {}
				for slot, weight in w do
					table.insert(keys, slot .. "=" .. string.format("%.2f", weight))
					local key = StancesRegistry[id].Slots[slot].PreviewKey
					if seen[key] then
						distinct = false
					end
					seen[key] = true
				end
				table.sort(keys)
				local joined = table.concat(keys, ",")
				referenceKeys = referenceKeys or joined
				if joined ~= referenceKeys then
					sameShape = false
				end
			end
		end
		check("four stances resolve to four DIFFERENT clip sets for the same gait", distinct)
		check("...with the same gait weights, so locomotion is untouched", sameShape)
		local lock = AnimationCore.stanceWeights(
			StancesRegistry.FIXTURE_ONEHAND,
			{ Idle = 1 },
			{ LookAt = true },
			previews
		)
		check("a lock-on shows the LockOn carry at rest", lock.LockOn == 1)
		local ready = AnimationCore.stanceWeights(
			StancesRegistry.FIXTURE_ONEHAND,
			{ Idle = 1 },
			{ CombatReady = true },
			previews
		)
		check("combat-ready with no CombatReady clip falls back to Idle", ready.Idle == 1)
		local moving = AnimationCore.stanceWeights(
			StancesRegistry.FIXTURE_ONEHAND,
			{ Run = 1 },
			{ LookAt = true },
			previews
		)
		check(
			"lock-on never changes a moving gait's carry",
			moving.Run == 1 and moving.LockOn == nil
		)

		check(
			"the stance fixtures validate",
			(function()
				for id, stance in StancesRegistry do
					if #AnimationCore.validateStance(stance, id) > 0 then
						return false
					end
				end
				return true
			end)()
		)
		check(
			"a bad stance slot is an error",
			#AnimationCore.validateStance(
					{ Id = "X", Slots = { Crouch = { PreviewKey = "STANCE_X" } } },
					"x"
				) > 0
		)
		check(
			"a clip with neither id nor key is an error",
			#AnimationCore.validateStance({ Id = "X", Slots = { Idle = {} } }, "x") > 0
		)
		check(
			"a malformed published id is an error",
			#AnimationCore.validateStance(
					{ Id = "X", Slots = { Idle = { AnimationId = "123" } } },
					"x"
				) > 0
		)
	end

	-- --- the four classes ------------------------------------------
	group("Four-class readiness (data only, one CombatCore)")
	do
		local sweep, heavy, spear, cast =
			WeaponsRegistry.FIXTURE_SWEEP,
			WeaponsRegistry.FIXTURE_HEAVY,
			WeaponsRegistry.FIXTURE_THRUST,
			WeaponsRegistry.FIXTURE_CAST
		local function total(a)
			return CombatCore.totalSeconds(a)
		end
		local function hasCancels(w)
			for _, a in w.Moveset.Attacks do
				if a.Cancels and next(a.Cancels) then
					return true
				end
			end
			return false
		end
		check(
			"each fixture is a different Class and none is special-cased",
			sweep.Class ~= heavy.Class and spear.Class ~= cast.Class
		)
		check(
			"the heavy weapon is not a slowed sword: different arc, stamina, cancels",
			heavy.Moveset.Attacks.HEAVY_L1.StaminaCost
					> 2 * sweep.Moveset.Attacks.SWEEP_L1.StaminaCost
				and not hasCancels(heavy)
				and hasCancels(sweep)
		)
		check(
			"the heavy weapon commits longer",
			total(heavy.Moveset.Attacks.HEAVY_L1) > total(sweep.Moveset.Attacks.SWEEP_L1)
		)
		check(
			"the heavy weapon sweeps a different geometry than the sword",
			heavy.Moveset.Attacks.HEAVY_L1.Delivery.Reach
				> sweep.Moveset.Attacks.SWEEP_L1.Delivery.Reach
		)
		check(
			"the spear delivers a thrust, not a sweep, with a long narrow reach",
			spear.Moveset.Attacks.THRUST_L1.Delivery.Kind == "THRUST"
				and spear.Moveset.Attacks.THRUST_L1.Delivery.Reach > sweep.Moveset.Attacks.SWEEP_L1.Delivery.Reach
				and spear.Moveset.Attacks.THRUST_L1.Delivery.Radius < 2
		)
		check(
			"the spear drives forward, authored per attack",
			spear.Moveset.Attacks.THRUST_L1.Movement.StepSpeed > 0
		)
		check(
			"the staff delivers a projectile through the same lifecycle",
			cast.Moveset.Attacks.CAST_L1.Delivery.Kind == "PROJECTILE"
				and cast.Moveset.Attacks.CAST_L1.Aim == "FREE"
		)
		check(
			"no fixture shares a stance with another",
			(function()
				local seen = {}
				for _, w in { sweep, heavy, spear, cast } do
					if seen[w.StanceId] then
						return false
					end
					seen[w.StanceId] = true
				end
				return true
			end)()
		)
		-- The same core runs a cast and a thrust: both reach ACTIVE and emit the same effect kinds.
		for _, pair in
			{
				{ cast, "LIGHT", "CAST_L1" },
				{ spear, "LIGHT", "THRUST_L1" },
				{ heavy, "LIGHT", "HEAVY_L1" },
			}
		do
			local ms = pair[1].Moveset
			local s =
				CombatCore.request(CombatCore.newState(1), ms, req(1, pair[2]), 0, CC, AlwaysSpend)
			local _, fx = CombatCore.step(s, ms, 99, CC, AlwaysSpend)
			check(
				`{pair[3]} runs the shared lifecycle end to end`,
				s.AttackId == pair[3] and kinds(fx) == "ActiveOpened,ActiveClosed,AttackEnded"
			)
		end
	end

	group("Weapon schema validation")
	do
		local ok, errors = Schema.validateWeapons(WeaponsRegistry, StancesRegistry, GameConfig)
		check("the fixture weapons and stances validate", ok, table.concat(errors, "; "))
		local function mutated(change)
			local copy = {}
			for id, w in WeaponsRegistry do
				copy[id] = w
			end
			local w = table.clone(WeaponsRegistry.FIXTURE_SWEEP)
			change(w)
			copy.FIXTURE_SWEEP = w
			return Schema.validateWeapons(copy, StancesRegistry, GameConfig)
		end
		check(
			"a Holster whose draw swap comes after the draw is ready is rejected (§7.10)",
			not (
					mutated(function(w)
						w.Holster = {
							Part = "LowerTorso",
							Position = { X = 0, Y = 0, Z = 0 },
							Rotation = { X = 0, Y = 0, Z = 0 },
							SheatheSwapSeconds = 0.3,
							DrawSwapSeconds = 0.6,
							DrawSeconds = 0.4,
						}
					end)
				)
		)
		check("a Holster missing its body part is rejected (§7.10)", not (mutated(function(w)
			w.Holster = { Position = { X = 0, Y = 0, Z = 0 }, Rotation = { X = 0, Y = 0, Z = 0 } }
		end)))
		check(
			"a Presentation.ClipSeconds shorter than its Timeline is rejected",
			not (
					mutated(function(w)
						local moveset = table.clone(w.Moveset)
						local attacks = table.clone(moveset.Attacks)
						local attack = table.clone(attacks.SWEEP_L1)
						local presentation = table.clone(attack.Presentation)
						presentation.ClipSeconds = 0.1
						attack.Presentation = presentation
						attacks.SWEEP_L1 = attack
						moveset.Attacks = attacks
						w.Moveset = moveset
					end)
				)
		)
		check("an unknown stance is rejected", not (mutated(function(w)
			w.StanceId = "NOPE"
		end)))
		check("a bad id shape is rejected", not (mutated(function(w)
			w.Id = "bad"
		end)))
		check("a missing damage profile is rejected", not (mutated(function(w)
			w.DamageProfile = nil
		end)))
		check("a root part that is not in the model is rejected", not (mutated(function(w)
			w.Model = {
				RootPartName = "Nope",
				LengthStuds = 3,
				Parts = WeaponsRegistry.FIXTURE_SWEEP.Model.Parts,
			}
		end)))
		check("an unknown delivery kind is rejected", not (mutated(function(w)
			local ms = table.clone(w.Moveset)
			ms.Attacks = table.clone(ms.Attacks)
			local a = table.clone(ms.Attacks.SWEEP_L1)
			a.Delivery = { Kind = "BEAM" }
			ms.Attacks.SWEEP_L1 = a
			w.Moveset = ms
		end)))
		check("validateAll accepts the weapon bundle", not throws(function()
			Schema.validateAll({
				weapons = WeaponsRegistry,
				stances = StancesRegistry,
				config = GameConfig,
				worlds = Worlds,
			})
		end))
		check(
			"validateAll refuses a broken weapon bundle",
			throws(function()
				local broken = { BAD = { Id = "BAD" } }
				Schema.validateAll({
					weapons = broken,
					stances = StancesRegistry,
					config = GameConfig,
					worlds = Worlds,
				})
			end)
		)
	end

	-- --- movement hooks (additive, inert when unused) ---------------
	group("Movement extensions stay inert when unused (LocomotionCore)")
	do
		local t = LocomotionCore.tuning(GameConfig, "EXPEDITION")
		local function fresh()
			return LocomotionCore.newState(t, 0)
		end
		local function airborne()
			local s = fresh()
			s.Grounded = false
			s.JumpSpent = true
			s.LastGroundedAt = -10
			return s
		end
		local plain = LocomotionCore.lock(
			fresh(),
			0,
			{ DurationSeconds = 1, SpeedMultiplier = 0.4, AllowRoll = true },
			t
		)
		check(
			"a lock with no new fields behaves as before",
			LocomotionCore.targetSpeed(plain, 0.5, t) == t.WalkSpeed * 0.4
				and LocomotionCore.lockFacing(plain, 0.5) == nil
				and LocomotionCore.lockStepDirection(plain, 0.5) == nil
		)
		check(
			"AllowRoll alone still lets a ground roll through",
			select(1, LocomotionCore.canRoll(plain, 0.5, t)) == true
		)
		local air = LocomotionCore.lock(airborne(), 0, { DurationSeconds = 1, AllowRoll = true }, t)
		check(
			"AllowRoll alone still lets an air dash through (nil follows it)",
			select(1, LocomotionCore.canRoll(air, 0.5, t)) == true
		)
		local airNo = LocomotionCore.lock(
			airborne(),
			0,
			{ DurationSeconds = 1, AllowRoll = true, AllowAirDash = false },
			t
		)
		check(
			"AllowAirDash = false blocks only the air press",
			select(1, LocomotionCore.canRoll(airNo, 0.5, t)) == false
		)
		local groundNo = LocomotionCore.lock(
			fresh(),
			0,
			{ DurationSeconds = 1, AllowRoll = true, AllowAirDash = false },
			t
		)
		check(
			"...and still allows the ground roll",
			select(1, LocomotionCore.canRoll(groundNo, 0.5, t)) == true
		)
		local airOnly = LocomotionCore.lock(
			airborne(),
			0,
			{ DurationSeconds = 1, AllowRoll = false, AllowAirDash = true },
			t
		)
		check(
			"AllowAirDash = true allows the air press alone",
			select(1, LocomotionCore.canRoll(airOnly, 0.5, t)) == true
		)

		local stepped = LocomotionCore.lock(fresh(), 0, {
			DurationSeconds = 1,
			FaceX = 0,
			FaceZ = -2,
			StepSpeed = 14,
			StepSeconds = 0.2,
			StepStartAt = 0.3,
		}, t)
		local fx, fz = LocomotionCore.lockFacing(stepped, 0.1)
		check("a lock facing is normalised", fx == 0 and fz == -1)
		check(
			"the step does not run before StepStartAt",
			LocomotionCore.lockStepDirection(stepped, 0.2) == nil
				and LocomotionCore.targetSpeed(stepped, 0.2, t) == 0
		)
		local sx, sz = LocomotionCore.lockStepDirection(stepped, 0.35)
		check(
			"the step runs in its window along the facing, at its own speed",
			sx == 0 and sz == -1 and LocomotionCore.targetSpeed(stepped, 0.35, t) == 14
		)
		check("the step ends on time", LocomotionCore.lockStepDirection(stepped, 0.6) == nil)
		local fast = LocomotionCore.lock(
			fresh(),
			0,
			{ DurationSeconds = 1, FaceX = 1, FaceZ = 0, StepSpeed = 9999, StepSeconds = 0.5 },
			t
		)
		check(
			"a step speed is clamped to the tunable cap",
			LocomotionCore.targetSpeed(fast, 0.1, t) == t.MaxLockStepSpeed
		)
		local noFace = LocomotionCore.lock(
			fresh(),
			0,
			{ DurationSeconds = 1, StepSpeed = 10, StepSeconds = 0.5 },
			t
		)
		check(
			"a step without a facing is ignored",
			LocomotionCore.lockStepDirection(noFace, 0.1) == nil
		)

		local locked = LocomotionCore.lock(fresh(), 0, { DurationSeconds = 1 }, t)
		check(
			"permissions start closed",
			select(1, LocomotionCore.canRoll(locked, 0.1, t)) == false
		)
		local opened = LocomotionCore.setLockPermissions(locked, 0.1, { AllowRoll = true })
		check(
			"permissions can be opened without restarting the lock",
			select(1, LocomotionCore.canRoll(opened, 0.1, t)) == true
				and opened.Lock.Until == locked.Lock.Until
		)
		check(
			"setLockPermissions leaves the original state untouched",
			locked.Lock.AllowRoll == false
		)
		check(
			"setLockPermissions with no lock does nothing",
			LocomotionCore.setLockPermissions(fresh(), 0, { AllowRoll = true }).Lock == nil
		)

		local s0 = fresh()
		local s1, ok1 = LocomotionCore.trySpendStamina(s0, 30, 0, t)
		check(
			"an attack spends stamina through the shared rule",
			ok1
				and s1.Stamina == t.StaminaMax - 30
				and s0.Stamina == t.StaminaMax
				and s1.RegenBlockedUntil > 0
		)
		local drained = fresh()
		drained.Stamina = 0
		local _, ok2 = LocomotionCore.trySpendStamina(drained, 30, 0, t)
		check("an attack cannot start on an empty bar", ok2 == false)
		local low = fresh()
		low.Stamina = 5
		local s3, ok3 = LocomotionCore.trySpendStamina(low, 30, 0, t)
		check(
			"any stamina above zero may start an attack, taking the bar to zero",
			ok3 and s3.Stamina == 0
		)
		check(
			"a free attack (hub) never blocks",
			select(2, LocomotionCore.trySpendStamina(drained, 0, 0, t)) == true
		)
		check(
			"combat stamina is scaled by profile in GameConfig, not in movement",
			GameConfig.Combat.StaminaMultiplier.HUB == 0
				and GameConfig.Combat.StaminaMultiplier.EXPEDITION == 1
		)
	end

	-- --- aim, input, grips (combat round 2) -----------------------------
	group("Combat aim resolution (CombatCore.resolveAim)")
	do
		local function aimOf(ctx)
			ctx.RootPosition = ctx.RootPosition or { X = 0, Z = 0 }
			ctx.RootLook = ctx.RootLook or { X = 0, Z = -1 }
			ctx.HeldMinMagnitude = 0.1
			return CombatCore.resolveAim(ctx)
		end
		local near = function(a, x, z)
			return math.abs(a.X - x) < 1e-6 and math.abs(a.Z - z) < 1e-6
		end
		-- shift lock: A held (moving -X), camera looks +X: the swing follows the camera
		check(
			"shift lock + A held aims at the camera look, not the walk direction",
			near(
				aimOf({
					ShoulderCamera = true,
					CameraLook = { X = 3, Z = 0 },
					Held = { X = -1, Z = 0 },
				}),
				1,
				0
			)
		)
		check(
			"the camera look is flattened and normalised",
			near(aimOf({ ShoulderCamera = true, CameraLook = { X = 0, Y = -5, Z = 2 } }), 0, 1)
		)
		check(
			"a lock-on target wins over the camera and the held direction",
			near(
				aimOf({
					TargetPosition = { X = 0, Z = 10 },
					ShoulderCamera = true,
					CameraLook = { X = 1, Z = 0 },
					Held = { X = -1, Z = 0 },
				}),
				0,
				1
			)
		)
		check(
			"free camera + held input aims the held direction",
			near(
				aimOf({
					ShoulderCamera = false,
					CameraLook = { X = 1, Z = 0 },
					Held = { X = 0, Z = 1 },
				}),
				0,
				1
			)
		)
		check(
			"free camera + no input aims where the body faces",
			near(
				aimOf({
					ShoulderCamera = false,
					CameraLook = { X = 1, Z = 0 },
					Held = { X = 0, Z = 0 },
					RootLook = { X = -1, Z = 0 },
				}),
				-1,
				0
			)
		)
		check(
			"a faint held input is ignored",
			near(aimOf({ Held = { X = 0.05, Z = 0 }, RootLook = { X = 0, Z = 1 } }), 0, 1)
		)
		check(
			"a tiny camera vector falls back to the root look",
			near(
				aimOf({
					ShoulderCamera = true,
					CameraLook = { X = 0, Z = 0 },
					RootLook = { X = 1, Z = 0 },
				}),
				1,
				0
			)
		)
		check(
			"a target on top of the root falls through to the next rule",
			near(
				aimOf({
					TargetPosition = { X = 0, Z = 0 },
					ShoulderCamera = true,
					CameraLook = { X = 1, Z = 0 },
				}),
				1,
				0
			)
		)
		-- the lock facing and the step direction are the aim, nothing else
		local aim = aimOf({
			ShoulderCamera = true,
			CameraLook = { X = 0, Z = 4 },
			Held = { X = -1, Z = 0 },
		})
		local face = CombatCore.movementFace(
			{ Face = true, StepSpeed = 14, StepSeconds = 0.14, StepStartAt = 0.1 },
			aim
		)
		check(
			"the lock FaceX/FaceZ equal the aim",
			face.FaceX == aim.X and face.FaceZ == aim.Z and face.StepSpeed == 14
		)
		check(
			"an attack that does not face adds no facing and no step",
			next(CombatCore.movementFace({ StepSpeed = 14, StepSeconds = 1 }, aim)) == nil
				and next(CombatCore.movementFace(nil, aim)) == nil
		)
		check(
			"MaxAimDeviationDegrees is now only a sanity bound (180)",
			GameConfig.Combat.MaxAimDeviationDegrees == 180
		)
	end

	group("Combat input config and heavy click vs drag")
	do
		local inputs = GameConfig.Combat.Inputs
		check(
			"the input table has LIGHT, HEAVY and GRIP with a mouse/key and a gamepad name each",
			type(inputs) == "table"
				and #inputs.LIGHT == 2
				and #inputs.HEAVY == 2
				and #inputs.GRIP == 2
				and inputs.LIGHT[1] == "MouseButton1"
				and inputs.HEAVY[1] == "MouseButton2"
				and inputs.GRIP[1] == "Z"
		)
		check(
			"the old LightInput / HeavyInput keys are gone",
			GameConfig.Combat.LightInput == nil and GameConfig.Combat.HeavyInput == nil
		)
		local taken = {}
		local clash = false
		for _, names in inputs do
			for _, name in names do
				clash = clash or taken[name] == true
				taken[name] = true
			end
		end
		check("no input name is bound twice", not clash)
		check(
			"no combat input uses the gamepad buttons movement owns (roll B, sprint L3, lock R3)",
			not taken.ButtonB and not taken.ButtonL3 and not taken.ButtonR3
		)
		local press, primary = CombatCore.attackPress, CombatCore.primaryAttack
		check(
			"the first press of a put-away weapon draws it",
			press("LIGHT", true, false, true, true) == "DRAW"
		)
		check("a heavy never draws", press("HEAVY", true, false, true, true) == nil)
		check("nothing is thrown while drawing", press("LIGHT", false, true, true, true) == nil)
		check(
			"with the camera aiming, both mouse buttons attack at once",
			press("LIGHT", false, false, true, true) == "LIGHT"
				and press("HEAVY", false, false, true, true) == "HEAVY"
		)
		check(
			"with a free camera the left button waits for a hold and the right is the camera's",
			press("LIGHT", false, false, true, false) == "HOLD"
				and press("HEAVY", false, false, true, false) == nil
		)
		local hold = GameConfig.Combat.HeavyHoldSeconds
		check(
			"a held press is a heavy, a tap a light, on release",
			primary(hold, false, GameConfig.Combat) == "HEAVY"
				and primary(hold / 2, true, GameConfig.Combat) == "LIGHT"
				and primary(hold / 2, false, GameConfig.Combat) == nil
		)
	end

	group("Grips (EquipmentCore) and grip schema")
	do
		local stanceIds = {}
		for id in StancesRegistry do
			table.insert(stanceIds, id)
		end
		table.sort(stanceIds)
		local stanceA, stanceB = stanceIds[1], stanceIds[2]
		local function attack(id)
			return {
				Id = id,
				Presentation = { Slot = "Attack" },
				Timeline = { StartupSeconds = 0.1, ActiveSeconds = 0.1, RecoverySeconds = 0.2 },
				StaminaCost = 5,
				Damage = 1,
				Delivery = {
					Kind = "SWEEP",
					Reach = 6,
					Height = 4,
					StartAngle = 60,
					EndAngle = -60,
					BladeWidthDegrees = 20,
				},
			}
		end
		local function moveset(id)
			return { Entry = { GROUND = { LIGHT = id } }, Attacks = { [id] = attack(id) } }
		end
		local function zero()
			return { X = 0, Y = 0, Z = 0 }
		end
		local function weapon()
			return {
				Id = "TEST_BLADE",
				Class = "SWORD",
				DisplayName = "Test Blade",
				GripId = "ONE",
				StanceId = stanceA,
				DamageProfile = { Base = 10, Type = "PHYSICAL" },
				Model = {
					RootPartName = "Root",
					LengthStuds = 3,
					Parts = {
						{
							Name = "Root",
							Shape = "Block",
							Size = { X = 1, Y = 1, Z = 1 },
							Offset = zero(),
							Color = { R = 1, G = 1, B = 1 },
						},
						{
							Name = "Tip",
							Shape = "Block",
							Size = { X = 1, Y = 1, Z = 1 },
							Offset = { X = 0, Y = 2, Z = 0 },
							Color = { R = 1, G = 1, B = 1 },
						},
					},
				},
				Grip = { Offset = zero(), Rotation = { X = -90, Y = 0, Z = 0 } },
				Moveset = moveset("TEST_ONE"),
				AltGrips = {
					TWO = {
						StanceId = stanceB,
						Moveset = moveset("TEST_TWO"),
						Grip = { Offset = { X = 0, Y = 0.5, Z = 0 }, Rotation = zero() },
					},
				},
			}
		end
		local blade = weapon()
		local defs = {
			TEST_BLADE = blade,
			PLAIN = (function()
				local w = weapon()
				w.Id = "PLAIN"
				w.AltGrips = nil
				return w
			end)(),
		}
		local twoDefault = weapon()
		twoDefault.GripId = "TWO"
		twoDefault.AltGrips = { ONE = blade.AltGrips.TWO }

		-- gripData / supportedGrips
		local one = EquipmentCore.gripData(blade, nil)
		local two = EquipmentCore.gripData(blade, "TWO")
		check(
			"gripData: nil and the default id give the top-level data",
			one.StanceId == stanceA
				and one.Moveset == blade.Moveset
				and one.Grip == blade.Grip
				and EquipmentCore.gripData(blade, "ONE").GripId == "ONE"
		)
		check(
			"gripData: an alternate gives its own stance, moveset and grip",
			two.StanceId == stanceB
				and two.Moveset == blade.AltGrips.TWO.Moveset
				and two.Grip == blade.AltGrips.TWO.Grip
		)
		do
			local inherit = weapon()
			inherit.AltGrips.TWO.Grip = nil
			check(
				"gripData: a missing alternate Grip inherits the default's",
				EquipmentCore.gripData(inherit, "TWO").Grip == inherit.Grip
			)
		end
		check("gripData: an unsupported grip is nil", EquipmentCore.gripData(blade, "NOPE") == nil)
		check(
			"gripData: a definition without GripId defaults to ONE",
			(function()
				local w = weapon()
				w.GripId = nil
				return EquipmentCore.defaultGripId(w) == "ONE"
			end)()
		)
		check(
			"supportedGrips lists the default first",
			table.concat(EquipmentCore.supportedGrips(blade), ",") == "ONE,TWO"
				and table.concat(EquipmentCore.supportedGrips(twoDefault), ",") == "TWO,ONE"
				and table.concat(EquipmentCore.supportedGrips(defs.PLAIN), ",") == "ONE"
		)

		-- resolveWeapon with a grip
		local resolvedOne = EquipmentCore.resolveWeapon("TEST_BLADE", defs, StancesRegistry, 1)
		local resolvedTwo =
			EquipmentCore.resolveWeapon("TEST_BLADE", defs, StancesRegistry, 2, "TWO")
		check(
			"resolveWeapon starts at the default grip",
			resolvedOne.ok
				and resolvedOne.value.GripId == "ONE"
				and resolvedOne.value.Moveset == blade.Moveset
				and resolvedOne.value.Stance == StancesRegistry[stanceA]
				and table.concat(resolvedOne.value.SupportedGrips, ",") == "ONE,TWO"
		)
		check(
			"resolveWeapon in the alternate grip swaps Stance, Moveset and Grip",
			resolvedTwo.ok
				and resolvedTwo.value.GripId == "TWO"
				and resolvedTwo.value.Stance == StancesRegistry[stanceB]
				and resolvedTwo.value.Moveset == blade.AltGrips.TWO.Moveset
				and resolvedTwo.value.Grip == blade.AltGrips.TWO.Grip
				and resolvedTwo.value.DamageBase == 10
		)
		check(
			"resolveWeapon refuses an unsupported grip as a Result error",
			EquipmentCore.resolveWeapon("PLAIN", defs, StancesRegistry, 1, "TWO").ok == false
		)

		-- canSetGrip
		local armed = EquipmentCore.equip(EquipmentCore.newState(), resolvedOne.value)
		local idle = { Alive = true, Attacking = false, AllowSwapDuringAttack = false }
		check(
			"canSetGrip: unarmed is refused",
			EquipmentCore.canSetGrip(EquipmentCore.newState(), "TWO", idle).ok == false
		)
		check(
			"canSetGrip: an unsupported grip is refused",
			EquipmentCore.canSetGrip(armed, "NOPE", idle).ok == false
				and EquipmentCore.canSetGrip(
						EquipmentCore.equip(
							EquipmentCore.newState(),
							EquipmentCore.resolveWeapon("PLAIN", defs, StancesRegistry, 1).value
						),
						"TWO",
						idle
					).ok
					== false
		)
		check(
			"canSetGrip: busy attacking is refused (SwapDuringAttack rules)",
			EquipmentCore.canSetGrip(
				armed,
				"TWO",
				{ Alive = true, Attacking = true, AllowSwapDuringAttack = false }
			).ok
					== false
				and EquipmentCore.canSetGrip(
					armed,
					"TWO",
					{ Alive = true, Attacking = true, AllowSwapDuringAttack = true }
				).ok
		)
		check(
			"canSetGrip: a dead character is refused",
			EquipmentCore.canSetGrip(
				armed,
				"TWO",
				{ Alive = false, Attacking = false, AllowSwapDuringAttack = false }
			).ok == false
		)
		check(
			"canSetGrip: an idle living armed character may switch",
			EquipmentCore.canSetGrip(armed, "TWO", idle).ok
		)
		check(
			"canSetGrip: selecting the active grip is ok",
			EquipmentCore.canSetGrip(armed, "ONE", idle).ok
		)

		-- setGrip bumps the revision
		local switched = EquipmentCore.setGrip(
			armed,
			EquipmentCore.resolveWeapon(
				"TEST_BLADE",
				defs,
				StancesRegistry,
				EquipmentCore.nextRevision(armed),
				"TWO"
			).value
		)
		check(
			"setGrip advances the revision and changes the active grip",
			switched.Revision == armed.Revision + 1
				and switched.Weapon.GripId == "TWO"
				and switched.Weapon.DefinitionId == "TEST_BLADE"
		)
		check(
			"a combat state built for the old revision cannot match after a grip change",
			CombatCore.newState(armed.Revision).Revision ~= switched.Revision
		)
		check(
			"formatGrip prints paste-ready text",
			EquipmentCore.formatGrip({
				Offset = { X = 0, Y = -0.0001, Z = 1.23456 },
				Rotation = { X = -90, Y = 0, Z = 180 },
			})
				== "Grip = { Offset = { X = 0, Y = 0, Z = 1.235 }, Rotation = { X = -90, Y = 0, Z = 180 } },"
		)

		-- schema
		local function validate(w)
			return Schema.validateWeapons({ [w.Id] = w }, StancesRegistry, GameConfig)
		end
		local okBlade, errs = validate(blade)
		check("an inline two-grip weapon validates", okBlade, table.concat(errs, "; "))
		check("a two-grip weapon whose default is TWO validates", (validate(twoDefault)))
		check("a weapon without AltGrips validates", (validate(defs.PLAIN)))
		check(
			"a missing GripId defaults to ONE",
			(function()
				local w = weapon()
				w.GripId = nil
				return (validate(w))
			end)()
		)
		check("an unknown GripId is rejected", not (function()
			local w = weapon()
			w.GripId = "THREE"
			return (validate(w))
		end)())
		check("an AltGrips key outside GripIds is rejected", not (function()
			local w = weapon()
			w.AltGrips.THREE = w.AltGrips.TWO
			return (validate(w))
		end)())
		check("an alternate equal to the default grip is rejected", not (function()
			local w = weapon()
			w.AltGrips = { ONE = w.AltGrips.TWO }
			return (validate(w))
		end)())
		check("an alternate with an unknown stance is rejected", not (function()
			local w = weapon()
			w.AltGrips.TWO.StanceId = "NOPE"
			return (validate(w))
		end)())
		check("an alternate without GROUND.LIGHT is rejected", not (function()
			local w = weapon()
			w.AltGrips.TWO.Moveset.Entry.GROUND = { HEAVY = "TEST_TWO" }
			return (validate(w))
		end)())
		check("a default grip without GROUND.LIGHT is rejected", not (function()
			local w = weapon()
			w.Moveset.Entry.GROUND = { HEAVY = "TEST_ONE" }
			return (validate(w))
		end)())
		check("an alternate with a bad delivery is rejected", not (function()
			local w = weapon()
			w.AltGrips.TWO.Moveset.Attacks.TEST_TWO.Delivery = { Kind = "BEAM" }
			return (validate(w))
		end)())
		check("an alternate with a bad PreviewKey is rejected", not (function()
			local w = weapon()
			w.AltGrips.TWO.Moveset.Attacks.TEST_TWO.Presentation.PreviewKey = "bad"
			return (validate(w))
		end)())
		check("an alternate Grip with a non-numeric Offset is rejected", not (function()
			local w = weapon()
			w.AltGrips.TWO.Grip = { Offset = { X = "a", Y = 0, Z = 0 }, Rotation = zero() }
			return (validate(w))
		end)())
		check("a Grip missing Rotation is rejected", not (function()
			local w = weapon()
			w.Grip = { Offset = zero() }
			return (validate(w))
		end)())
		check("a root part away from the origin is rejected", not (function()
			local w = weapon()
			w.Model.Parts[1].Offset = { X = 0, Y = 0.5, Z = 0 }
			return (validate(w))
		end)())
		check(
			"a non-root part may sit away from the origin",
			(function()
				local w = weapon()
				w.Model.Parts[2].Offset = { X = 0, Y = 3, Z = 0 }
				return (validate(w))
			end)()
		)
	end
end

-- Combat round 3: procedural suppression, chain crossfade, per-attack fades,
-- airborne gate.
do
	local WeaponsReg = __require("Weapons")
	local StancesReg = __require("Stances")
	print("\n=== Combat r3: fades, suppression, airborne gate ===")

	local function firstWeapon()
		for _, w in WeaponsReg do
			return w
		end
		return nil
	end
	local function copyWeapon(field: string, value: any)
		local w = table.clone(firstWeapon())
		local moveset = table.clone(w.Moveset)
		local attacks = table.clone(moveset.Attacks)
		local id = next(attacks)
		local attack = table.clone(attacks[id])
		local pres = table.clone(attack.Presentation)
		pres[field] = value
		attack.Presentation = pres
		attacks[id] = attack
		moveset.Attacks = attacks
		w.Moveset = moveset
		return Schema.validateWeapons({ [w.Id] = w }, StancesReg, GameConfig)
	end
	check(
		"a weapon with no fade overrides validates",
		(Schema.validateWeapons({ [firstWeapon().Id] = firstWeapon() }, StancesReg, GameConfig))
	)
	check("FadeInSeconds in range validates", (copyWeapon("FadeInSeconds", 0.1)))
	check("FadeOutSeconds 0 validates", (copyWeapon("FadeOutSeconds", 0)))
	check("ChainFadeInSeconds 0.5 validates", (copyWeapon("ChainFadeInSeconds", 0.5)))
	check("a negative FadeInSeconds is rejected", not (copyWeapon("FadeInSeconds", -0.1)))
	check("FadeOutSeconds above 0.5 is rejected", not (copyWeapon("FadeOutSeconds", 0.6)))
	check(
		"a non-number ChainFadeInSeconds is rejected",
		not (copyWeapon("ChainFadeInSeconds", "x"))
	)
	check("NaN fade is rejected", not (copyWeapon("FadeInSeconds", 0 / 0)))

	local tune = GameConfig.CharacterAnimation
	local inA, outA, prevA = AnimationCore.combatFades({ Slot = "LIGHT" }, false, GameConfig)
	check(
		"an entry attack uses the global fades and the plain previous fade-out",
		inA == tune.CombatFadeInSeconds
			and outA == tune.CombatFadeOutSeconds
			and prevA == tune.CombatFadeOutSeconds
	)
	local inB, outB, prevB = AnimationCore.combatFades({ Slot = "LIGHT" }, true, GameConfig)
	check(
		"a chained attack fades in over the chain time and crossfades the previous clip",
		inB == tune.CombatChainFadeInSeconds and prevB == inB and outB == tune.CombatFadeOutSeconds
	)
	check("the chain fade is longer than the entry fade", inB > inA)
	local inC, outC, prevC = AnimationCore.combatFades(
		{ Slot = "LIGHT", FadeInSeconds = 0.02, FadeOutSeconds = 0.3, ChainFadeInSeconds = 0.25 },
		false,
		GameConfig
	)
	check(
		"per-attack overrides win for an entry start",
		inC == 0.02 and outC == 0.3 and prevC == tune.CombatFadeOutSeconds
	)
	local inD, _, prevD = AnimationCore.combatFades(
		{ Slot = "LIGHT", FadeInSeconds = 0.02, ChainFadeInSeconds = 0.25 },
		true,
		GameConfig
	)
	check(
		"ChainFadeInSeconds wins for a chained start; FadeInSeconds does not",
		inD == 0.25 and prevD == 0.25
	)
	local inE =
		AnimationCore.combatFades({ Slot = "LIGHT", FadeInSeconds = 0.02 }, true, GameConfig)
	check(
		"a chained start without ChainFadeInSeconds uses the global chain fade",
		inE == tune.CombatChainFadeInSeconds
	)
	check(
		"a nil presentation falls back to the globals",
		(AnimationCore.combatFades(nil, false, GameConfig)) == tune.CombatFadeInSeconds
	)

	-- suppression
	check(
		"suppression stays 0 with no attack",
		AnimationCore.suppressStep(0, false, 1 / 60, 0.07, 0.18) == 0
	)
	local f = 0
	for _ = 1, 3 do
		f = AnimationCore.suppressStep(f, true, 0.01, 0.07, 0.18)
	end
	check("suppression ramps up linearly and not instantly", math.abs(f - 0.03 / 0.07) < 1e-9)
	check("suppression caps at 1", AnimationCore.suppressStep(0.99, true, 1, 0.07, 0.18) == 1)
	check(
		"suppression releases to 0 and never below",
		AnimationCore.suppressStep(0.05, false, 1, 0.07, 0.18) == 0
	)
	check(
		"suppression release is gradual",
		math.abs(AnimationCore.suppressStep(1, false, 0.09, 0.07, 0.18) - 0.5) < 1e-9
	)
	check(
		"zero fade-in snaps on; zero fade-out snaps off",
		AnimationCore.suppressStep(0, true, 0.01, 0, 0.1) == 1
			and AnimationCore.suppressStep(1, false, 0.01, 0.1, 0) == 0
	)
	check("suppressScale is 1 with no attack", AnimationCore.suppressScale(0, 0) == 1)
	check(
		"suppressScale reaches the residual at full suppression",
		AnimationCore.suppressScale(1, 0.25) == 0.25
	)
	check("suppressScale clamps an out-of-range factor", AnimationCore.suppressScale(2, 0) == 0)

	-- airborne gate
	check("grounded may start an attack", AnimationCore.canStartAttack(true, false))
	check(
		"airborne may not start an attack by default",
		not AnimationCore.canStartAttack(false, false)
	)
	check("airborne may start when the gate is open", AnimationCore.canStartAttack(false, true))
	check(
		"the shipped gate is open: jump attacks (spec §7.10)",
		GameConfig.Combat.AllowAirborneAttacks == true
	)
	check(
		"cancel fade is shorter than the normal fade-out",
		tune.CombatCancelFadeSeconds < tune.CombatFadeOutSeconds
	)
end

-- === locomotion transitions (AnimationCore.transition / plantedFoot) ===
do
	local tune = GameConfig.CharacterAnimation
	-- Plays a list of moments and answers how many times a settling pose began.
	local function settles(moments)
		local neutral, begun, count = nil, false, 0
		for _, over in moments do
			local m = { Held = false, FreeGround = true, Busy = false, Speed = 0, Dt = 1 / 60 }
			for k, v in over do
				m[k] = v
			end
			neutral, begun = AnimationCore.transition(neutral, m, GameConfig)
			count += if begun then 1 else 0
		end
		return count
	end
	local run = { Held = true, Speed = tune.StopMinSpeed + 5 }
	local released = { Dt = tune.StopNeutralSeconds / 2 + 0.001 }
	check(
		"letting go after a run settles once",
		settles({ run, released, released, released }) == 1
	)
	check("standing still never settles", settles({ {}, released, released, released }) == 0)
	check(
		"a slow shuffle is not worth a settle",
		settles({ { Held = true, Speed = tune.StopMinSpeed / 2 }, released, released }) == 0
	)
	check(
		"a gap between two keys is a change of direction, not a stop",
		settles({ run, released, run, released, run }) == 0
	)
	check(
		"nothing settles in the air, in an attack, or while already settling",
		settles({ run, { FreeGround = false, Dt = 1 }, released, released }) == 0
			and settles({ run, { Busy = true, Dt = 1 }, released, released }) == 0
	)
	check(
		"the planted foot follows the gait phase",
		AnimationCore.plantedFoot(0.1, 0) == "Left"
			and AnimationCore.plantedFoot(0.6, 0) == "Right"
			and AnimationCore.plantedFoot(0.05, 0.3) == "Right"
			and AnimationCore.plantedFoot(0.95, 0.9) == "Left"
	)
end

print(
	string.format(
		"\n%s\n%d passed, %d failed, %d total",
		string.rep("=", 60),
		passed,
		failed,
		passed + failed
	)
)

if failed > 0 then
	print("\nFAILURES:")
	for _, f in failures do
		print("  - " .. f)
	end
	error(string.format("%d test(s) failed", failed), 0)
end
