# LUCKBOUND — Prototype Build Specification

> Emberfall consolidation note (2026-10-08): Emberfall consolidation preserves main34f6c1e runtime, schemas and configuration, including §7.8 expedition rifts. Authored Burned Plains sources and opt-in review loaders are content evidence, not a new runtime registration or amendment. AreaII planning and whole-castle content exception are described in docs/biomes/EMBERFALL_AREA_II_PRODUCTION_PLAN.md; production implementation remains HOLD.
## Phase 1: Foundation · v0.1 · AI-Executable

**Status:** Canonical. **Phase 1 complete and verified in Studio; expedition entry opened by amendment §7.1.** Derived from `LUCKBOUND Master Game Design & Development Specification v0.1`; see `STATUS.md` for current state and `BLUEPRINT_RECONCILIATION.md` for how the Biome Blueprint was merged.
**Supersedes:** nothing. **Superseded by:** nothing.
**Rule of precedence:** where this document and the Master Design PDF disagree on an *implementation* detail, this document wins. Where they disagree on *intent*, the PDF wins and this document is wrong and must be amended.

---

## 0. What Phase 1 Is

> You can walk around a recognizable LUCKBOUND hub and press ROLL.

Nothing more. Phase 1 ships when a player can spawn in The Crossroads, walk to the Fate Engine, press ROLL, watch a reveal animation, and see a destination with its rarity. **No combat. No loot.** Those are Phase 2.

> Expedition entry *was* in that list and was opened by owner-directed amendment on 2026-09-16. **Combat and loot were not.** See §7.1 for exactly what moved and what did not.

The reason Phase 1 stops there: §25 of the Master Spec ("Design North Star") says the roll → anticipation → reveal moment is the thing the whole game rests on. If the roll does not feel good with nothing else attached to it, adding combat will not fix it. Phase 1 is a test of that, not scaffolding to rush through.

### Phase 1 Definition of Done

Ten of twelve are **met and verified in Studio** as of 2026-09-15. The two
persistence criteria require a published place — DataStores do not run on a
local file — and are the only Phase 1 items still unverified.

| # | Criterion | Verified by | |
|---|---|---|---|
| P1-1 | Place opens in Studio with zero errors in Output | Studio playtest | ✅ |
| P1-2 | Player spawns in Crossroads facing the Fate Engine | Studio playtest | ✅ |
| P1-3 | All hub districts are identifiable blockout geometry | Visual | ✅ |
| P1-4 | ROLL prompt appears near the Fate Engine (12 studs, `UI.PromptActivationDistance`) | Studio playtest | ✅ |
| P1-5 | Roll is server-authoritative; client cannot force a result | Exploit test (§3.4) | ✅ |
| P1-6 | Reveal animation runs ≥2.5s before result is shown | Timing | ✅ |
| P1-7 | Result shows world name, rarity name, rarity colour | Visual | ✅ |
| P1-8 | Fate points persist across rejoin | Rejoin test | ⏳ needs a published place |
| P1-9 | Profile save survives a Studio "Stop" mid-session | DataStore test | ⏳ needs a published place |
| P1-10 | Touch controls usable at 1280×720 and phone aspect | Device emulator | ✅ |
| P1-11 | `Fate_RequestRoll` spam (100/s) does not crash or over-roll | Exploit test | ✅ |
| P1-12 | No module named `*_Final`, `*_NEW`, `*_FIXED`, `*_v2` | `grep` in CI | ✅ |

---

## 1. Canonical Architecture

**The rule from §18: Systems are reusable. Content is data.**

Restated operationally, and this is the rule that prevents the `CombatSystem_Final2` outcome:

1. A **System** is a Luau module that contains *behaviour* and *no content*. `WorldSystem` knows how to start an expedition. It does not know that Emberfall is volcanic.
2. **Content** is a plain Luau table with no functions in it (except declared hook fields). Adding Emberfall must require editing exactly one file under `Content/Worlds/` and nothing else.
3. If implementing a content item requires changing a System, **the System's schema is wrong.** Stop and amend this spec instead of special-casing.

### 1.1 Repository → Roblox Explorer mapping

Rojo syncs the repo into the place. The left column is what you edit; the right is what exists at runtime.

```
src/shared/          →  ReplicatedStorage/Luckbound
  Core/                   Core/
    Types.luau              Types          (type definitions only, no runtime values)
    Constants.luau          Constants      (frozen; enums, rarity table, colours)
    GameConfig.luau         GameConfig     (frozen; every tunable number in the game)
    Net.luau                Net            (the ONLY place remotes are created/looked up)
    Result.luau             Result         (ok/err return convention)
  Content/                Content/
    Worlds/                   Worlds/
    Enemies/                  Enemies/
    Bosses/                   Bosses/
    Items/                    Items/
    Discoveries/              Discoveries/
    Events/                   Events/
  Util/                   Util/
    WeightedRandom.luau       WeightedRandom
    Schema.luau               Schema        (validates Content against Types at boot)
    ChunkCore.luau            ChunkCore     (pure: decides what goes where)
    ChunkLoader.luau          ChunkLoader   (Roblox: turns a Layout into Instances)
    PortalRig.luau            PortalRig

src/server/          →  ServerScriptService/LuckboundServer
  init.server.luau        (bootstrap: the ONLY Script; everything else is a ModuleScript)
  Systems/
    SaveSystem.luau
    ProgressionSystem.luau
    FateSystem.luau
    EventSystem.luau
    PartySystem.luau        (§7.2 -- parties; who goes through the portal)
    ExpeditionSystem.luau   (§7.1/§7.2 -- entry, generation, return, and the
                             expedition-server host. No combat)
    DebugSystem.luau        (developer commands; delete before launch)
    HubBuilder.luau
    -- Phase 2: CombatSystem, LootSystem, InventorySystem, DiscoverySystem

src/client/          →  StarterPlayer/StarterPlayerScripts/LuckboundClient
  init.client.luau        (bootstrap: the ONLY LocalScript)
  Controllers/
    ProximityController.luau
    StateController.luau    (single client-side mirror of server state)
    HubEffects.luau
    ExpeditionController.luau  (§7.1 -- lighting apply/revert, local countdown)
    DebugCommands.luau      (/fly /speed /tp; delete before launch)
  UI/
    FateRoll.luau
    GlobalAnnouncements.luau
    ExpeditionHud.luau      (§7.1 -- destination banner and timer)
    -- Phase 2: Inventory, DiscoveryBook
```

**Explorer objects NOT managed by Rojo** (built in Studio or by `HubBuilder`):

```
Workspace/
  Crossroads/            -- hub blockout
    FateEngine/            -- must contain a Part named "RollAnchor"
    HallOfLegends/
    DiscoveryArchive/
    ExpeditionGate/        -- must contain a Part named "GateAnchor"
    TrainingGrounds/
    SpawnLocation
  ExpeditionStage/       -- generated maps, one Model per live expedition (§7.1)
ServerStorage/
  WorldTemplates/        -- empty in Phase 1
```

### 1.2 Bootstrap order — fixed, not negotiable

`init.server.luau` must initialise in exactly this order. Systems declare dependencies but never require each other at module scope (circular requires are a hard error).

```
1.  Schema.validateAll()      -- fail fast on malformed content, before any player joins
2.  Net.buildRemotes()        -- creates ReplicatedStorage/Luckbound/Net/*
3.  SaveSystem.init()
4.  ProgressionSystem.init(SaveSystem)
5.  EventSystem.init()
0.  Server kind -> ReplicatedStorage.Luckbound:SetAttribute("ServerKind")  (§7.2)
6.  FateSystem.init(SaveSystem, ProgressionSystem, EventSystem)
6b. PartySystem.init()                                                   (§7.2)
6c. LootSystem.init(SaveSystem)                                          (§7.5)
7.  ExpeditionSystem.init(SaveSystem, ProgressionSystem, PartySystem, LootSystem)
8.  DebugSystem.init(FateSystem, ExpeditionSystem, EventSystem, LedgerSystem, LootSystem)   -- developer commands
9.  HubBuilder.build()        -- lighting always; geometry only if absent
10. ExpeditionSystem.bindGatePrompt()  -- attaches to geometry step 9 creates
    -- or, on an expedition server, ExpeditionSystem.startHost() (§7.2)
11. PlayerService binding     -- PlayerAdded/PlayerRemoving last, so no player can
                                 arrive before systems are ready
```

`DebugSystem` is deliberately **last of the systems**: nothing above it may
depend on it, so deleting the file before launch breaks nothing.

**Step 9 does two separable things, and that separation is load-bearing.**
`HubBuilder.build()` skips *generating geometry* when `Workspace.Crossroads`
already exists — authored art wins, as intended. But it always applies lighting
and always runs `ensureContract`, which guarantees the parts other systems look
up by name exist regardless of who built the hub:

| Part | Needed by |
|---|---|
| `Crossroads/FateEngine/RollAnchor` + `RollPrompt` | `FateSystem` — roll distance |
| `Crossroads/Zones/EXPEDITION_GATE/GateAnchor` + `EnterPrompt` | `ExpeditionSystem` — entry distance |
| `Crossroads/SpawnLocation` | players arriving |

Without that split, an artist modelling a hub and naming it `Crossroads` would
silently switch off rolling and expedition entry. `ensureContract` adds
anything missing and **warns loudly** naming what it had to add. Everything it
adds is invisible and non-colliding, so it changes behaviour and never looks.

`ExpeditionSystem` occupies the slot this spec originally reserved for
`WorldSystem`. It takes **no reference to `FateSystem`**: a player's pending
destination is simply their most recent `RollHistory` entry, read from the
profile. The two systems therefore share *data* rather than *pointers*, the
boot order stays a straight line with no back-reference, and a destination
survives a rejoin for free because `RollHistory` is already persisted.

If `Schema.validateAll()` fails, the server **must** `error()` and refuse to start. A prototype that boots with silently broken content is worse than one that does not boot.

---

## 2. Type & Data Schemas

These are the contracts. Every content file is validated against them at boot.

### 2.1 Rarity (Constants)

Rarity is an ordered enum. Never compare rarity by string.

| Key | Order | Display | Colour | Reveal duration |
|---|---|---|---|---|
| `COMMON` | 1 | Common | `#B8C4CE` | 2.5 s |
| `UNCOMMON` | 2 | Uncommon | `#5FD97A` | 2.8 s |
| `RARE` | 3 | Rare | `#4EA8F0` | 3.2 s |
| `EPIC` | 4 | Epic | `#A96FE8` | 3.8 s |
| `LEGENDARY` | 5 | Legendary | `#F2B23C` | 4.5 s |
| `MYTHIC` | 6 | Mythic | `#F0555B` | 5.5 s |
| `UNKNOWN` | 7 | ??? | `#FFFFFF` | 7.0 s |

Longer reveal for rarer results is the anticipation mechanic. It is a **tunable in `GameConfig`**, and it is the single highest-leverage number in Phase 1. Expect to change it after the first playtest.

### 2.2 WorldDefinition

```
WorldDefinition = {
  Id                 : string      -- UPPER_SNAKE, globally unique, never reused
  Name               : string      -- display
  Rarity             : RarityKey
  RollWeight         : number      -- basis points (see §3.1)
  EnabledInPhase     : number      -- 1 | 2 | 3 ; gates without deleting content
  Environment        : { SkyId, AmbientColor, FogColor, FogEnd, ClockTime }
  MusicId            : string?
  Enemies            : { string }  -- EnemyDefinition Ids
  BossId             : string?
  LootTableId        : string?
  DiscoveryTableId   : string?
  Modifiers          : { string }  -- allowed ModifierDefinition Ids
  DurationSeconds    : number
  MapPathLength      : number?     -- chunks between arrival and the arena; nil = config default
  PrebuiltMap        : { AssetKey : string, Scale : number }?   -- see below
  RecommendedPower   : number
  Flavor             : string      -- shown on the reveal card
}
```

**A world gets its map one of two ways, and declares which by data.**

| | Chunk kit | Prebuilt map |
|---|---|---|
| Declared by | chunks in `Content/Chunks/` naming the world | `PrebuiltMap` |
| Built by | `ChunkCore` + `Util/ChunkLoader` | `Util/PrebuiltLoader` |
| Every run | a different layout, from the expedition seed | identical |
| The art must be | modular: matching rims, gaps, heights | anything |

Declaring **both is a boot error** (`Schema.validateMaps`). Two routes to one
world's map is an ambiguity something downstream would have to resolve, and
resolving it is the second competing architecture AGENTS.md rule 1 exists to
prevent. Declaring **neither** is legal and means the world is rollable but not
enterable — printed as a boot warning, refused politely at the Gate.

`ExpeditionSystem` contains exactly one branch on this, and it reads
`ExpeditionCore.hasPrebuiltMap(world)` — never a world id. Adding an authored
world changes no System.

`PrebuiltMap.AssetKey` names an `AssetManifest` entry, which names a `.rbxmx`
in `assets/rbxm/maps/` that Rojo syncs to `ServerStorage.LuckboundMaps`. Inside
it, two optional named parts are the whole contract with the modeller:
`EntryAnchor` (where the player arrives) and `ReturnAnchor` (where the way home
goes). Missing either, the loader derives it from the bounding box and warns —
so art can be walked before it is finished.

`PrebuiltMap.Scale` exists because authored scenes arrive at the scale their
author worked in. It is one number on the world, so correcting an oversized
scene costs a data edit rather than a re-export and re-upload of every mesh.

`MapPathLength` is **content, not config**, and the reason is a relationship
rather than a preference: a world with a short expedition needs a short map or
the whole expedition is the walk. A world running 300 seconds wants about 3
connective chunks; one that inherited the default 5 at that duration would be
40% traverse. The test suite asserts the relationship rather than either
number. It is meaningless on a prebuilt world, so setting both is also a boot
error.

`Flavor` is the "No records found." line for THE_UNKNOWN. It is part of the hook, not decoration.

### 2.3 ItemDefinition / DiscoveryDefinition / EnemyDefinition / BossDefinition

Full field lists are in `src/shared/Core/Types.luau` — that file is the machine-readable copy of this section, and it is authoritative over this table if they drift. Summary:

- **ItemDefinition:** `Id, Name, Rarity, Type (Weapon|Ability|Companion|Relic|Aura), Damage, AbilityId, PassiveId, Element, VisualId, WorldAffinity, DiscoveryText`
- **DiscoveryDefinition:** `Id, Name, Rarity, WorldAffinity, FlavorText, IsSoulbound, IsHidden, FatebreakEventId?, OddsDenominator`
- **EnemyDefinition:** `Id, Name, Health, Damage, WalkSpeed, AttackRange, TelegraphSeconds, AttackCooldown, ModelId, LootTableId`
- **BossDefinition:** `Id, Name, Health, Phases ({ HealthThreshold, AttackIds }), AttackIds, ModelId, LootTableId, FateReward`

`IsHidden = true` means the Discovery Book shows `???` until first discovery — the §10 community-research mechanic. It is a data flag, not a code path.

### 2.4 PlayerProfile — save schema v1

```
PlayerProfile = {
  SchemaVersion    : number   -- 1
  FatePoints       : number
  FateLevel        : number
  TotalRolls       : number
  RollHistory      : { { WorldId, Rarity, Timestamp } }  -- capped at 50
  Discoveries      : { [string]: { FirstFoundAt: number, Count: number } }
  Inventory        : { ItemInstance }        -- Phase 2
  EquippedSlots    : { [SlotName]: string }  -- Phase 2
  Stats            : { ExpeditionsCompleted, BossesDefeated, DeepestRarity }
  LastSeenAt       : number
  CreatedAt        : number
}
```

**Migration rule:** never rename or repurpose a field. To change meaning, add a new field, bump `SchemaVersion`, and add an entry to `SaveSystem.MIGRATIONS[n]`. A migration must be pure and idempotent.

---

## 3. The Fate Roll — full specification

This is the centre of Phase 1. Specified to the level where two different implementers produce the same behaviour.

### 3.1 Weights

`RollWeight` is in **basis points of the full game**, taken directly from Master Spec §4:

| World | Rarity | Weight (bp) | Full-game % |
|---|---|---|---|
| `VERDANT_VALLEY` | Common | 5000 | 50% |
| `ANCIENT_RUINS` | Uncommon | 2500 | 25% |
| `SUNKEN_KINGDOM` | Rare | 1200 | 12% |
| `INFERNO` | Rare | 700 | 7% |
| `SKY_CITADEL` | Epic | 400 | 4% |
| `ASTRAL_REALM` | Legendary | 150 | 1.5% |
| `THE_VOID` | Mythic | 45 | 0.45% |
| `THE_UNKNOWN` | Unknown | 5 | 0.05% |

**Only worlds with `EnabledInPhase <= GameConfig.CurrentPhase` enter the pool, and weights are renormalised over that pool.** This is why weights are absolute rather than percentages: Phase 3 can enable the full eight without retuning anything.

Phase 1 enables five — `VERDANT_VALLEY`, `ETHEREAL_SCAPE`, `EMBERFALL`, `SKY_CITADEL`, `ASTRAL_REACH` — with prototype weights summing to 10000 so they read directly as percentages:

| World | Rarity | Weight | % |
|---|---|---|---|
| `VERDANT_VALLEY` | Common | 6000 | 60% |
| `ETHEREAL_SCAPE` | Uncommon | 1500 | 15% |
| `EMBERFALL` | Rare | 1500 | 15% |
| `SKY_CITADEL` | Epic | 700 | 7% |
| `ASTRAL_REACH` | Mythic | 300 | 3% |

Adding the fifth world forced a renormalisation — the set must keep summing to
10000 or the numbers stop reading as percentages. The five points came off
Verdant Valley (70 → 60) and Emberfall (20 → 15), **not** off Epic or Mythic:
those are the two rates a player forms an opinion about, and they are
unchanged.

Sky Citadel is **data only**: the Biome Blueprint drafts no Sky Citadel (its §7.4 lists it as a reserved slot), so its enemies, boss and loot tables are empty and its Environment values are invented rather than blueprint-sanctioned. Phase 1 never enters a world, so this suffices today. **It needs a real biome before Phase 2 makes worlds enterable.**

> **Design decision requiring your sign-off (D-1):** at 5%, a tester doing 4 rolls has a 19% chance of ever seeing Astral Reach. If the point of the test is "does the rare roll make them react", 5% may be too rare to observe in a 10-minute session. Alternative: 65/25/10. I have gone with **75/20/5** as the default because a rare that is not rare does not produce the reaction either. Change `GameConfig.PrototypeWeights` to override.

### 3.2 First-roll rule

`TotalRolls == 0` always returns `VERDANT_VALLEY`, regardless of weights, and is flagged `IsTutorialRoll = true`. A new player's first experience must be the tutorial world. This does not increment any pity counter.

### 3.3 TRUE RNG — the roll is never weighted by the player

**Design decision, owner-directed, overrides Master Spec §4.**

The roll is an honest draw. No player state — Fate level, Fate points, total rolls, playtime, spend — changes the probability of any world. `FateCore.effectiveWeight` does not read the profile when `GameConfig.Fate.FateInfluencesOdds` is `false`, which is the default and the intent.

Fate remains the primary meta-progression stat. It is a **score and unlock currency**, not an odds modifier: it gates features, titles, Hall of Fate standing and Fatebreak eligibility. What it explicitly does not do is sell better luck.

> **Tension with the source document, recorded deliberately.** Master Spec §4 describes a ladder — "I can influence my world rolls" → "I can manipulate world modifiers" → "I can bend reality" — where Fate buys agency over RNG. True RNG removes the first two rungs. The endgame rungs (modifier control, Fatebreak Expeditions) can still be built as *content access* rather than *odds tilting*, and that is the recommended reading: Fate unlocks **which pools you may draw from**, never **how the draw resolves**. The weighting code is retained and disabled rather than deleted, so the decision is reversible with one boolean.

Two things this buys you, worth stating because they are the real argument for it:

1. **The roll is defensible.** Every roll is logged with its seed (§3.4.6), the draw is reproducible, and "the game is rigged against me" has a verifiable answer. An odds-tilting system has no such answer, and players will build spreadsheets.
2. **The rare result keeps meaning.** If Fate raises Mythic odds, a Mythic at high Fate is worth less than a Mythic at low Fate, and the Fatebreak announcement (§12) stops being a statement about luck.

### 3.3.1 Scripted onboarding — the first 15 rolls

True RNG creates one problem: a new player may never see what the game is capable of. The onboarding sequence solves that without touching the odds. `GameConfig.Fate.OnboardingSequence` forces rolls 1–15, in order; roll 16 onward is pure chance, forever.

| Roll | World | Rarity | | Roll | World | Rarity |
|---|---|---|---|---|---|---|
| 1 | Verdant Valley | Common | | 9 | Verdant Valley | Common |
| 2 | Verdant Valley | Common | | 10 | Verdant Valley | Common |
| 3 | Emberfall | **Rare** | | 11 | Emberfall | **Rare** |
| 4 | Verdant Valley | Common | | 12 | Verdant Valley | Common |
| 5 | **Ethereal Scape** | **Uncommon** | | 13 | Verdant Valley | Common |
| 6 | Emberfall | **Rare** | | 14 | Emberfall | **Rare** |
| 7 | Verdant Valley | Common | | 15 | Verdant Valley | Common |
| 8 | **Sky Citadel** | **EPIC** | | 16+ | *true RNG* | — |

Two rules shape it:

**1. It never hands out a Mythic.** A guaranteed top tier devalues the top tier permanently, and the Fatebreak announcement (§12) depends on Mythic meaning something. The arc peaks on Epic at roll 8. Astral Reach must be earned from honest odds. Enforced by test.

**2. It approximates the real odds.** Counted out: 9 Common, 1 Uncommon, 4 Rare, 1 Epic — 60/7/27/7 against true RNG's 60/15/15/7/3. A front-loaded parade of rares followed by a wall of Commons would make roll 16 feel like a punishment. Ending on a Common means the player has already felt what normal is, so the handover is continuous rather than a cliff. Enforced by test (drift < 12pp, and no run of more than 3 Commons).

**Slot 5 was changed from Common to Ethereal Scape (Uncommon)** when that world was added. It does three things at once: it teaches the second rung of the ladder, which the arc previously skipped; it guarantees every player sees the map-generation test biome inside the first minute rather than waiting on a 15% draw; and it drops the scripted Common share from 66.7% to **60.0%**, which is exactly the true rate — so the handover at roll 16 is now seamless rather than merely close. The arc still peaks on Epic at roll 8 and still never hands out a Mythic. **D-9 is extended, not reversed.**

The valleys are the point. Rares land at 3, 6, 11 and 14 with Commons between them, so each reads as a lift rather than an entitlement.

Other properties:

- **Indexed by `profile.TotalRolls`**, so it survives a rejoin mid-arc and cannot be farmed by disconnecting.
- Scripted rolls are flagged `IsScripted = true` and are **never announced server-wide** (§4.1) — otherwise every new player would fire banners.
- Only the first `ShortExpeditionRolls` (default 3) run short expeditions. Shortening all 15 would change what the game is, not just ease someone in.

**This resolves open question D-1.** The earlier worry was that at a 5% Astral Reach rate a tester in a short session would probably never see a rare roll. Guaranteeing an Epic during onboarding means every player learns the ladder exists — and learns there are tiers above what they have been shown.

> **Open design consequence, flagged.** With true RNG, a player at roll 200 faces exactly the same odds as at roll 16, so "stuck in Commons" is a permanent condition, not an early-game one. Fate cannot fix it by weighting — that is D-8. The lever consistent with true RNG is **Fate unlocking which pools you draw from**, never how the draw resolves (§3.3). Phase 3 work.

### 3.4 Server authority and anti-exploit

Non-negotiable, and the most common way a Roblox prototype gets ruined:

1. The client **sends no data** with `Fate_RequestRoll`. It is an empty signal. A roll request carrying a payload is discarded and logged.
2. The result is computed with a server-side `Random.new()` instance owned by `FateSystem`. Never `math.random`.
3. Rate limit: **1 roll per `GameConfig.Fate.RollCooldownSeconds`** (default 3.0) per player, enforced server-side with a timestamp in memory. Requests inside the window are dropped silently — no error to the client, which would just tell an exploiter where the boundary is.
4. The server validates the player is within `GameConfig.Fate.MaxRollDistance` (default 30 studs) of `Workspace.Crossroads.FateEngine.RollAnchor`. Distance checks are cheap and stop remote-spam from spawn.
5. The reveal animation is **client-side presentation of an already-decided result**. The client learns the answer at the start of the animation. This is correct and must not be "fixed": a client that learns the answer late can be made to reveal early, and a client that decides the answer is an exploit.
6. Every roll is logged server-side: `{userId, worldId, rarity, timestamp, seed}`. Without this you cannot answer "the RNG is rigged" accusations, which will arrive.

### 3.5 Roll sequence (canonical)

```
client: player enters RollAnchor radius
client: show "Press E / Tap to ROLL" prompt          (ProximityController)
client: input → Net.Fate_RequestRoll:FireServer()    (no arguments)
server: FateSystem.requestRoll(player)
          ├─ cooldown check          → drop
          ├─ distance check          → drop
          ├─ build enabled pool
          ├─ apply Fate weighting
          ├─ WeightedRandom.pick(pool, rng)
          ├─ ProgressionSystem.recordRoll(player, result)
          ├─ SaveSystem.markDirty(player)
          └─ Net.Fate_RollResult:FireClient(player, payload)
client: FateRoll UI plays reveal for Rarity.RevealDuration
client: reveal card → world name, rarity, flavor, colour
server: if result.Rarity >= MYTHIC → EventSystem.announce(...)  (all clients)
```

`payload = { WorldId, Name, Rarity, Flavor, IsTutorialRoll, RollNumber }`.

---

## 4. Network Contract

**One file creates remotes: `Core/Net.luau`. A remote created anywhere else is a spec violation.**

Naming: `Domain_Action`. Domain is the owning system. Past tense = server→client fact. Imperative = client→server request.

### Live remotes — this is the complete list

Created by `Core/Net.luau` and nowhere else.

| Name | Class | Dir | Payload | Guard |
|---|---|---|---|---|
| `Fate_RequestRoll` | RemoteEvent | C→S | *(none)* | cooldown + distance |
| `Fate_RollResult` | RemoteEvent | S→C | `RollPayload` | — |
| `Profile_Loaded` | RemoteEvent | S→C | `ProfileSnapshot` | fires once on join |
| `Profile_Updated` | RemoteEvent | S→C | `PartialSnapshot` | **RESERVED** — declared, nothing fires it. `docs/RESERVED.md` |
| `Progression_FateChanged` | RemoteEvent | S→C | `{FatePoints, FateLevel, Delta, Reason}` | — |
| `Announce_Global` | RemoteEvent | S→C | `{Kind, Text, Rarity, PlayerName}` | server-only |
| `Event_StateSync` | RemoteEvent | S→C | live-event snapshot | fires on join (§4.1) |
| `UI_Acknowledge` | RemoteEvent | C→S | `{ScreenId}` | rate-limited 10/s. **RESERVED** — declared, nothing fires it. `docs/RESERVED.md` |
| `Expedition_RequestEnter` | RemoteEvent | C→S | *(none)* | cooldown + distance + one-at-a-time |
| `Expedition_Started` | RemoteEvent | S→C | `ExpeditionPayload` (optional `GenerationToken`, `Anchors`) | — |
| `Expedition_Atmosphere` | RemoteEvent | S→C | existing `{Environment, Atmosphere, FloorY}` override or `{AnchorsOnly=true, StageName, GenerationToken, Anchors}` | anchor updates require active client stage/token |
| `Expedition_Ended` | RemoteEvent | S→C | `ExpeditionEndPayload` | `Reason` gains `EXITED` and the payload gains `Outcome` (§7.8) |
| `Expedition_TimerSync` | RemoteEvent | S→C | `{RemainingSeconds, ServerNow}` | — |
| `Hub_RequestTravel` | RemoteEvent | C→S | `{DestinationId}` | known Id + hub-only + 60/min (spam guard; **no cooldown**) |
| `Hub_TravelResult` | RemoteEvent | S→C | `{Ok, DestinationId, Reason}` | — |
| `Code_Redeem` | RemoteEvent | C→S | `{Code}` | length cap + 6/min + one redemption per code |
| `Code_Result` | RemoteEvent | S→C | `{Ok, Message, Fate, CodeId}` | — |
| `Settings_Update` | RemoteEvent | C→S | `{Id, Value}` | `SettingsCore.validate`; unknown ids dropped silently |
| `Player_Ready` | RemoteEvent | C→S | *(none)* | once per join; a second is ignored |
| `Party_Request` | RemoteEvent | C→S | `{Action, TargetUserId?}` | `PartyCore.parseRequest` (known action, integer UserId) + target must be in this server + 40/min (§7.2) |
| `Party_Sync` | RemoteEvent | S→C | party snapshot, invites, players here, `Message?` | — |
| `Loot_Result` | RemoteEvent | S→C | `{Source, Drops, KeyGained?, KeySpent?, Message?}` | per player; opening is a server-side `ProximityPrompt` (§7.5) |
| `Debug_Command` | RemoteEvent | C→S | `{Name, Args}` | **Studio or place creator, + `Debug.AllowCommands`** |
| `Debug_Reply` | RemoteEvent | S→C | `{Ok, Text}` | — |
| `Combat_RequestAttack` | RemoteEvent | C→S | `{RequestId, Input = "LIGHT"\|"HEAVY", Aim = Vector3, Mode = "GROUND"\|"AIR"\|"AIR_RUN"}` (§7.9; AIR_RUN §7.10) | **Proposed §7.11 extension (not live):** release is exactly `{RequestId, Input = "RELEASE", ChargeAllowed = boolean}`, with RequestId identifying the held heavy; press shape remains unchanged. exact shape; finite non-zero aim (`Combat.MaxAimDeviationDegrees` is now 180: only a sanity bound); per-player token budget; equipped weapon + revision; legality decided by the server's own `CombatCore` on its own clock; **never carries damage, a target or a position** |
| `Combat_RequestDodge` | RemoteEvent | C→S | `{RequestId, Action = "ROLL"\|"BACKSTEP"\|"AIRDASH"\|"JUMP"\|"SPRINT"}` (§7.9) | a cancel NOTICE for the player's CURRENT attack (RequestId must match it); honoured only inside that attack's authored cancel window (+ `Combat.CancelToleranceSeconds`); ignored otherwise; same token budget |
| `Combat_StateChanged` | RemoteEvent | S→C | tagged by `Kind`: `Accepted {RequestId, AttackInstanceId, SourceId, WeaponId, AttackId, ServerNow}` / `Rejected {RequestId, Reason}` (owner only) / `Ended {AttackInstanceId, SourceId, Reason}` / `ProjectileLaunched {ProjectileId, SourceId, WeaponId, AttackId, Origin, Direction, Speed, Radius, LifetimeSeconds, ServerNow}` / `ProjectileEnded {ProjectileId, Reason, Position}` (§7.9) | **Proposed §7.11:** adds Charging/ChargeReleased facts for the same attack instance and server clock; not live. server only; presentation facts, never state a client needs to be correct |
| `Combat_HitConfirmed` | RemoteEvent | S→C | `{AttackInstanceId, TargetId, AppliedAmount, HitPosition, Direction, Impact, Killed}` (§7.9) | to the attacker only; committed damage only |
| `Equipment_RequestGrip` | RemoteEvent | C→S | `{Grip = "ONE"\|"TWO"}` (§7.9) | the explicit TARGET grip, never a toggle; exact shape (one field); a member of `Combat.GripIds` and of the equipped weapon's `SupportedGrips`; per-player `Combat.GripSwitchCooldownSeconds`; refused while attacking, unarmed or dead; silent on refusal (the replicated `EquippedWeaponGrip` / revision attributes are the answer) |
| `Equipment_RequestSheath` | RemoteEvent | C→S | `{ Sheathed: boolean }` | exact shape; a weapon equipped; not mid-attack; `Combat.SheatheCooldownSeconds` (§7.10) |

The two `Debug_*` remotes always **exist** but are **inert**: `DebugSystem`
connects no handler unless `GameConfig.Debug.AllowCommands` is true, and every
command additionally checks that the caller is in Studio or is the place's
creator. See `TESTING.md` §2.5 for the command list and the reasoning behind
which commands are server-side at all.

The four `Expedition_*` rows were **Reserved** in this table from the start,
which is exactly what reserving them was for: implementing expedition entry
promoted names the spec already owned instead of inventing new ones.

The five hub-menu rows were **added with the code that uses them**, in the same
change, which is the rule this table exists to enforce. Note what is *not*
there: the Shop, the Fate Tree, Party and Rebirth panels ship as designed
screens over placeholder data and own **no remote at all**. A panel gets a
remote when it gets an implementation, not when it gets a button — otherwise
the network contract fills up with names nothing sends.

`Player_Ready` is what makes the loading screen real rather than cosmetic.
`Players.CharacterAutoLoads` is **false**, so a joining player has no character
until they press PLAY — they cannot be standing in the hub, prompting the Fate
Engine, while the screen that is supposed to be hiding the hub is still up. The
server spawns them on the first `Player_Ready` and ignores any that follow, so
the remote cannot be used to respawn at will. After that the server alone brings a
player back: on death, or once they are `Avatar.FallBelowFloorStuds` below the floor
of the map they are on (bootstrap, `comeBack`). Either ends an expedition as DIED.

Travel deserves one note. `Hub_RequestTravel` carries a **destination Id and
nothing else**. The client never sends a position, and the server never reads
one from it: the Id is looked up in `Content/Hub/Menu`, the anchor comes from
`GameConfig.HubLayout.Anchors`, and the landing Y comes from a downward ray
cast by the server. An unknown Id is refused by name. That is the whole
attack surface (§5, rule 5).

### Reserved — declared now, implemented in Phase 2/3

Declaring these now stops an agent from inventing `CombatHit2` when it needs one.

`Combat_RequestAbility`, `Combat_EnemyStateChanged`, `Loot_Awarded`, `Discovery_Found`, `Discovery_BookSync`, `Inventory_RequestEquip`, `Inventory_Changed`, `Event_FatebreakStarted`, `Event_FatebreakEnded`.

### 4.1 Late joiners — the rule that is easy to get wrong

**Requirement: anything globally visible must be visible to a player who joins a server that is already running.**

`FireAllClients` only reaches people who are already connected. A Fatebreak broadcast at minute 2 does not exist for someone who joins at minute 3, even though the event is still running. So:

1. **Server state is the source of truth, not the broadcast.** `EventCore.State` holds active events and a recent-announcement buffer. Every broadcast is a *side effect* of mutating that state — never the other way round.
2. **Mutate state before broadcasting.** A player joining in the gap between the two still gets the event via their snapshot.
3. **Every join gets `Event_StateSync`** with the full picture: active events with `RemainingSeconds` and `ElapsedSeconds`, plus the last `AnnouncementBufferSize` announcements with `AgeSeconds`.

### 4.2 Event scope and precedence — added 2026-09-20

A live event carries **`Scope`**: `GLOBAL` (every server in the game), `SERVER`
(this one) or `BIOME` (everyone inside one world, named by `WorldId`). Scope is
a field rather than a flavour of `Kind` because reach and subject are
independent — the same aurora can be a one-server curiosity or a game-wide
announcement, and content must be able to say so without inventing a second
Kind. An event with no stated scope is a **SERVER** event: the narrowest honest
answer, so a missing field cannot announce itself to the whole game.

**There is one sky, so exactly one event owns it.** `EventCore.dominant` is the
only thing that decides, and it is pure, total and deterministic:

1. Scope rank: `GLOBAL` > `SERVER` > `BIOME`. Scope outranks priority, because
   something happening to every player in the game must not be shouted over by
   a local event with a big number on it.
2. `Priority`, within a scope.
3. The event that has been running **longest**. Not the newest: a tie broken by
   recency flips the sky whenever an equal event starts somewhere, and a sky
   that changes for no visible reason reads as a bug.
4. `Id`, so every client resolves the same winner.

Everything else contributes additive effects only. A `BIOME` event is invisible
to anyone outside that biome.

**Clients expire events themselves.** The snapshot carries `RemainingSeconds`,
not an end time, and the client counts it down locally. Cross-server messages
are lossy and servers die mid-event; without local expiry one dropped message
leaves a player's sky altered until they rejoin.
4. **Send remaining time, not absolute end time.** A client with a skewed clock still counts down correctly. `ServerNow` is included for anything that needs to reconcile.
5. **Announcements age out** (`AnnouncementBufferMaxAgeSeconds`, default 300 s) so a joiner sees what just happened, not a week of history.
6. **Cross-server** (Master Spec §12 — reality altered *everywhere*) runs over `MessagingService`. The payload carries the original `StartedAt`, so every server counts down to the same wall-clock end and a late joiner on *any* server sees the same clock.
7. **Sweep expired events on a timer** and re-sync, so nobody is left rendering a Starfall that ended.

If you fire a remote to "everyone" without touching `EventCore` state, you have just made something invisible to the next person through the door.

### Universal remote rules

1. Every `OnServerEvent` handler validates argument **count and type** before use. `FireServer` can be called with anything.
2. No `RemoteFunction` from client to server anywhere in this project. A yielding server call is a hang waiting to happen; use event pairs.
3. No remote carries an `Instance` from client to server except a `Player` — and the server ignores it and uses the implicit sender.
4. Server never trusts a client-sent number. Not position, not damage, not index.

---

## 5. Phase 1 Task List — AI-executable

Each task is independently assignable. `DoD` = Definition of Done. Dependencies are hard.

**All 18 tasks are complete.** Kept for reference and for the dependency graph.

| ID | Task | Depends | DoD | |
|---|---|---|---|---|
| **T-101** | Repo scaffold: `rokit.toml`, `default.project.json`, `.gitignore`, folder tree | — | `rojo build` produces an `.rbxlx` that opens in Studio | ✅ |
| **T-102** | `Core/Types.luau` — all schemas from §2 as Luau types | T-101 | `luau-lsp` reports 0 errors | ✅ |
| **T-103** | `Core/Constants.luau` — rarity table, enums, frozen | T-102 | Table is deep-frozen; mutation throws | ✅ |
| **T-104** | `Core/GameConfig.luau` — every tunable in §3, §6 | T-102 | No magic number appears in any System | ✅ |
| **T-105** | `Core/Net.luau` — builds the 7 Phase-1 remotes | T-103 | All 7 exist under `ReplicatedStorage/Luckbound/Net` at runtime | ✅ |
| **T-106** | `Util/WeightedRandom.luau` + unit test | T-102 | 1e6-sample test: observed % within 0.5pp of expected | ✅ |
| **T-107** | `Util/Schema.luau` — validate Content against Types | T-102 | Malformed world fixture fails boot with a named field | ✅ |
| **T-108** | `Content/Worlds` — 3 prototype + 5 Phase-3 stubs | T-107 | All 8 validate; 3 enabled | ✅ |
| **T-109** | `SaveSystem` — ProfileStore-style session locking | T-104 | Rejoin test P1-8; Stop-mid-session test P1-9 | ✅ |
| **T-110** | `ProgressionSystem` — Fate points, level curve, roll history | T-109 | Fate increments persist | ✅ |
| **T-111** | `FateSystem` — §3 in full, incl. all §3.4 guards | T-106, T-110 | Exploit tests P1-5, P1-11 pass | ✅ |
| **T-112** | `HubBuilder` — Crossroads blockout, 5 districts + Fate Engine | T-101 | P1-2, P1-3, P1-4 | ✅ |
| **T-113** | `init.server.luau` — bootstrap in §1.2 order | T-105…T-111 | Boots clean, 0 Output errors | ✅ |
| **T-114** | `ProximityController` + `StateController` (client) | T-105 | Prompt shows/hides at radius | ✅ |
| **T-115** | `UI/FateRoll` — build-up, reveal, result card | T-114 | P1-6, P1-7, P1-10 | ✅ |
| **T-116** | `UI/GlobalAnnouncements` — banner for Mythic+ | T-114 | Fires on a forced Mythic roll | ✅ |
| **T-117** | `init.client.luau` — client bootstrap | T-114…T-116 | Boots clean | ✅ |
| **T-118** | CI: StyLua, Selene, forbidden-name grep (P1-12) | T-101 | Green on push | ✅ |

Two tasks grew beyond their original description: **T-112** was rebuilt against the Biome Blueprint (five zone builders dispatched by `Kind`, shared PortalRig, `GameConfig.HubLayout` anchors), and **T-115** gained the 2.5 s portal spin-up that must precede the result banner.

**Suggested parallelisation if you run multiple agents:** T-102→104 must be one agent, sequentially, first — everything downstream depends on those three files being coherent. After that, `{T-106,T-107,T-108}`, `{T-109,T-110}`, and `{T-112}` are independent. T-111 joins the first two. UI (T-114→117) needs only T-105.

---

## 6. Tunables Requiring Your Sign-Off

These are design decisions I made to keep the spec executable. Each is a one-line change. Flagged rather than buried:

| # | Decision | Default | Why |
|---|---|---|---|
| ~~D-1~~ | ~~Phase 1 roll weights~~ | 75 / 20 / 5 | **Resolved** by scripted onboarding (§3.3.1) |
| ~~D-2~~ | ~~First roll forced to tutorial~~ | — | **Superseded** by the 3-roll onboarding sequence |
| D-8 | Fate never affects odds | `FateInfluencesOdds = false` | Owner-directed. §3.3 records the tension with Master Spec §4 |
| D-9 | Onboarding length | 3 rolls / 100 s each | Fits ~5 min; shows the full rarity ladder once |
| D-3 | Roll cooldown | 3.0 s | Long enough to prevent spam, short enough not to annoy |
| D-4 | Reveal duration scales with rarity | 2.5 s → 7.0 s | The anticipation mechanic; highest-leverage number |
| ~~D-5~~ | ~~Fate weight bonus per level~~ | inert | **Disabled** by D-8; code retained, flag off |
| D-6 | Roll history cap | 50 entries | DataStore size safety |
| D-7 | Expedition duration | 720 s (12 min) | From PDF §6; likely too long for a PoC — revisit in Phase 2 |

D-7 is worth arguing about now. Twelve minutes is a long first expedition for a tester who does not yet know if they like the game. Phase 2 may want 4–5 minutes.

---

## 6.1 Bugs Found Building Phase 1

Recorded because each cost a debugging cycle and each is a class of mistake that will recur.

| Bug | Why the tests missed it |
|---|---|
| `Workspace.FilteringEnabled` is read-only; Rojo errored applying it | Never exercised — it is project-file config, not code |
| `type()` used to validate a `Vector3`; Luau reports `"vector"` | Harness shimmed `Vector3` as a table, so `type()` returned `"table"`. **152 tests passed against a build that could not boot.** |
| `DataStoreService:GetDataStore` raises on an unpublished place | Roblox-only path; the bootstrap died at step 3 of 9 |
| `MessagingService:SubscribeAsync` yields forever on an unpublished place | `pcall` catches errors but not hangs. Silent stall at step 5 of 9 — no error text at all |
| `PortalRig` rings rotated about the world origin, not the ring centre | Geometry, not asserted by any test |
| `deepFreeze` raised on a table reachable by two paths | Only triggered once `UITheme` reused `Constants` tables |
| **`CylinderMesh` gives a part *block* collision** — invisible corners stopped the player in open space | No test rendered geometry; only data was asserted |
| **`CylinderMesh`'s axis is Y, `PartType.Cylinder`'s is X** — every caller passed the X convention, so the 1150-stud plaza was built as a 1150-stud **wall** and the hub had no floor | A dimension triple is valid data whichever way round it means |
| Walkways used the platform's **X** half-extent regardless of approach axis, leaving 30–40 stud holes | The number was right for two zones out of four |
| The Observatory ramp used a literal 5-stud step depth; at the new radius steps were 26 studs apart | The literal was correct at the old 120-stud scale |
| The Gate's prompt sat on a plinth wider than its own activation distance | The reach test carried a `* 2` fudge and covered only the Engine |
| The Observatory's spiral ramp encircled the Fate Engine (radius 98–138 against a 120-stud platform) and blocked the approach to it | A gradient test existed; nothing asserted *where* the ramp was. The district was later cut — see `BLUEPRINT_RECONCILIATION.md` |
| A district got two platforms — a box from `buildPlatform` and a cylinder from its own builder, one buried in the other | Platform shape was implied by which builder ran, not declared in data |
| **`MeshPart.MeshId` is not assignable at runtime** — `HubBuilder.meshOrNil` set it inside a `pcall`, so every `MeshId` seam silently drew a primitive instead | No authored mesh had ever been supplied, so the fallback path was the only one ever exercised |
| **An authored `Crossroads` disabled the roll anchor, gate anchor, spawn and lighting** along with the generated geometry | `build()` returned early as one branch; nothing separated *geometry* from *contract* |

Four lessons worth keeping:

1. **A shim that is merely enough to pass is worse than no test.** Make shims behave like the real type.
2. **A yielding `init()` is invisible.** Hence the `[LUCKBOUND] boot N/11` progress logging — a stall now names its own step.
3. **A test that asserts a number proves nothing about the shape that number produces.** `Plaza.Diameter == 1150` was true the whole time the plaza was a wall. Assert *relationships* — thinner than it is wide, can be jumped onto, reaches past its own plinth — because those survive a rescale and a literal does not.
4. **A fudge factor in an assertion is a disabled assertion.** The prompt-reach check passed with `* 2` in it while the Gate was genuinely unusable. If a test needs slack to pass, find out why before adding the slack.

## 7. What Phase 1 Deliberately Excludes

### Amendment index — claim a number here, in the same change

| | Amendment | Opened |
|---|---|---|
| **§7.1** | Expedition entry | 2026-09-16 |
| **§7.2** | Parties, and expeditions as their own server | 2026-09-22 |
| **§7.3** | The scenario layer | 2026-09-22 |
| **§7.4** | Caps: sealing the sockets a layout leaves open | 2026-09-23 |
| **§7.5** | Loot, fixtures and vault keys | 2026-09-23 |
| **§7.6** | Enemy AI and combat — number reserved, nothing opened yet | 2026-09-26 |
| **§7.7** | Universal map generation: blueprints, filled junctions, miniboss arenas, backdrop | 2026-09-27 |
| **§7.8** | Expedition portals: entrance, boss-gated exit, outcome-based rewards | 2026-09-28 |
| **§7.9** | Player combat, weapons, stances and equipment foundation (no enemies, inventory or loot) | 2026-10-05 |
| **§7.10** | Jump attacks (airborne light / heavy) and sheathing the weapon | 2026-10-09 |
| **§7.11** | Charged heavy attacks — progressive hold/release | 2026-10-13 |

**Two branches once claimed §7.2 simultaneously**, each green on its own, and
the collision was caught by hand during a merge. An amendment number is
allocated by adding a row here in the same change that writes the amendment.

Listed so no agent "helpfully" adds them:

Combat of any kind *(player combat, weapons, stances and equipment only: see §7.9; enemy and boss combat stay excluded, §7.6)* · enemies · bosses · loot *(its machinery, chests, the vault and its key: see §7.5; what drops is still undecided)* · inventory *(except vault keys, §7.5)* · equipment · the Discovery Book · ~~expedition entry or exit~~ *(see §7.1)* · world modifiers · AFK/idle · trading · leaderboards · monetisation · Fatebreaks beyond the announcement banner · audio beyond a single roll SFX.

If a task seems to require one of these, the task is wrong. Raise it; do not implement it.

---

## 7.1 Amendment: expedition entry, opened 2026-09-16

**Owner-directed.** This is the one item lifted out of §7, and the amendment is
recorded here rather than made quietly, per AGENTS.md rule 8.

### What was opened, and what was not

| | |
|---|---|
| ✅ Entering a rolled world through the Expedition Gate | the whole point |
| ✅ Seeded map generation from the chunk library | the thing being tested |
| ✅ A per-player expedition timer and a way home | you cannot test a door you cannot come back through |
| ✅ Per-client biome lighting | §6 checklist item, and free once entry exists |
| ❌ Combat, enemies, bosses, loot, inventory, the Discovery Book | **still excluded** |

**The exclusions above are not softened.** An expedition today is: arrive, walk
a generated map, come back. Nothing fights you and nothing drops. If a task
seems to need combat, the task is still wrong.

### Why it was opened now

The modular map system (`docs/MODULAR_MAPS.md`) has been assembling layouts in
CI since 2026-09-16 and **not one of them had ever been stood in.** A layout
that validates as a list of numbers and a layout that reads as a place when you
walk it are different claims, and only the first was being tested. Ethereal
Scape — the first world with authored art behind it — made the second claim
worth checking before more kits were authored against untested assumptions.

### The switch

`GameConfig.Expedition.Enabled`. Set it to `false` and the game is Phase 1
exactly: the Gate's prompt disappears, `Expedition_RequestEnter` is dropped at
the door, and nothing else changes. The amendment is one boolean wide.

### What it added

| | |
|---|---|
| `Core/ExpeditionCore.luau` | pure: destination, seed, eligibility, timer. Testable |
| `Util/ChunkLoader.luau` | Layout → Instances. The Roblox half of the chunk system |
| `Systems/ExpeditionSystem.luau` | remotes, geometry, teleports, timer sweep |
| `Controllers/ExpeditionController` | lighting apply/revert, local countdown |
| `UI/ExpeditionHud` | destination banner, countdown, toasts |
| 4 remotes | promoted from Reserved, §4 |

### Anti-exploit, same standard as §3.4

1. `Expedition_RequestEnter` carries **no payload**. One carrying arguments is
   discarded and logged.
2. The Gate's `ProximityPrompt.Triggered` fires **on the server** with the
   triggering player, so the primary entry path carries no client data at all.
3. Rate limited to one entry per `EntryCooldownSeconds`, server-side.
4. Distance validated against the Gate's portal, `MaxEntryDistance`.
5. One expedition per player; stage slots are bounded by `MaxConcurrent`.
6. Every refusal is **silent** except the two a legitimate player can actually
   hit (no destination; the world has no map kit). Same reasoning as §3.4.3.
7. Every expedition is seeded from `(userId, rollNumber, worldId)` and the seed
   is logged, so any map can be rebuilt exactly. The §3.4.6 argument about
   rigged rolls applies equally to rigged maps.

### The gap this exposes

Three rollable worlds have no chunk kit — **Emberfall, Sky Citadel, Astral
Reach.** Rolling one and walking to the Gate now produces *"That world has no
map yet."* rather than a crash, and the list is printed as a warning on every
boot and asserted by test. That is the honest state, not a solved problem:
`ETHEREAL_SCAPE` and `VERDANT_VALLEY` are the only enterable worlds.

---

## 7.2 Amendment: parties, and expeditions as their own server — 2026-09-22

**Owner-directed.** Two items the development plan had parked under "not yet"
(`DEVELOPMENT_PLAN.md` §5: *Parties*, *Expeditions in their own place*) were
asked for directly, to be testable before the Sky Citadel lands. Recorded here
rather than made quietly, per AGENTS.md rule 8. **Combat, loot and enemies
remain excluded; nothing here touches them.**

### What was opened

| | |
|---|---|
| ✅ Parties of up to `Party.MaxSize` (4) | invite, accept/decline, leave, kick, promote — `PartyCore` |
| ✅ The Party panel is LIVE | `HubMenu`, `PartyController` |
| ✅ Entering the centre portal starts a **new Roblox server** | `TeleportService:ReserveServer` + `TeleportAsync` |
| ✅ A party leader entering brings the **whole party** into that server | same world, seed, map and timer — the leader's |
| ✅ Everyone comes home to the hub server they left, party intact | `ServerInstanceId` + MemoryStore reunite record |

### The rules

1. **The roll stays personal; the trip is the leader's.** The party enters the
   leader's last roll with the leader's seed — `seedFor(leader, leader's
   TotalRolls, world)` — so "same instance, same parameters" is literal. Each
   member's own roll history is untouched and waiting for them.
2. **Only the leader opens the portal.** A member at the portal is refused
   with a spoken message (`NOT_PARTY_LEADER`), checked *after* the distance
   guard so it reveals nothing to a spammer.
3. **Local data stays local.** Fate, level, history and settings follow each
   player through `SaveSystem`; nothing about a profile is in the manifest.
4. **A member who cannot go is told**, not silently left: already on an
   expedition, mid-teleport, no profile yet, or (in place) no character.

### How the instance works

- **One place.** The expedition server is a *reserved server of the hub's own
  place* (`Expedition.InstancePlaceId = 0`). It boots, sees
  `ExpeditionCore.isExpeditionServer(PrivateServerId, PrivateServerOwnerId)`
  — a private server with **no owner** — and runs `ExpeditionSystem.startHost`
  instead of binding the portal. A VIP server has an owner and stays a hub.
- **The manifest never passes through a client.** The hub writes
  `{WorldId, Seed, DurationSeconds, LeaderUserId, Members, HubPlaceId,
  HubJobId}` to MemoryStore (`LUCKBOUND_Expeditions_v1`) keyed by the reserved
  server's `PrivateServerId`, which that server can read about itself.
  TeleportData carries only a cosmetic `Kind` hint (skip the title card).
  Developer `/roll <WORLD_ID> test` adds optional boolean `TestMode` to this
  server-written manifest. Missing/false retains normal assembly; true selects
  the one-of-every-chunk catalogue described in `MODULAR_MAPS.md`. Validation rejects
  nonboolean values and a test world without a kit. The hub stores the pending
  selection against the leader's world and TotalRolls; a later roll cancels it,
  and a successful build/instance launch consumes it. No client payload or saved
  profile field is added; ordinary `/roll <WORLD_ID>` clears the pending selection.
  Test instances use `Debug.TestDurationSeconds` (3600 seconds) instead of the
  world's duration, in both in-place groups and the server-written manifest.
- **Only listed members may stay.** Anyone else reaching the server is sent
  home.
- **The save hand-off.** `SaveSystem.handOff` saves and releases the session
  lock just before the hop; `SaveSystem.load` now waits up to
  `Save.LockWaitSeconds` on a lock held elsewhere. Without both, every
  teleported player raced their own old server and usually lost, getting a
  session that silently did not persist.
- **Home.** On the timer, the whole group goes in **one** `TeleportAsync` to
  the hub `JobId` they left (falling back to any hub server). The expedition
  server writes a short-lived "you were in X's party" record per member
  (`LUCKBOUND_PartyReunite_v1`), and the hub rebuilds the party with
  `PartyCore.reunite` as they land.

### Studio

`TeleportService` cannot run in Studio, so `Expedition.InstanceMode = "AUTO"`
**builds in place** there — the §7.1 prototype path, now group-aware (one
stage, one timer, members placed on a small ring). The party and entry
decisions are identical to the live path; only the hop differs. Force either
path with `"TELEPORT"` / `"IN_PLACE"`.

### Anti-exploit

`Party_Request` carries an action name and at most one UserId. The UserId must
be an integer in range (`PartyCore.parseRequest`) **and** name a player in
this server before any rule runs. Rate limited to `Party.RequestsPerMinute`.
Every rule is server-side in `PartyCore`; the panel greys buttons only as a
courtesy.

### What it added

| | |
|---|---|
| `Core/PartyCore.luau` | pure party rules + reunite. Testable |
| `ExpeditionCore` | `instanceMode`, `isExpeditionServer`, `placeFor`, manifest build/validate, `arrivalOffset`, `NOT_PARTY_LEADER` |
| `Systems/PartySystem.luau` | remote, rate limit, names, reunite records |
| `Systems/ExpeditionSystem.luau` | groups, teleport launch, host mode |
| `SaveSystem` | `handOff`, lock wait on load |
| `Controllers/PartyController`, Party panel in `UI/HubMenu` | client |
| 2 remotes | `Party_Request`, `Party_Sync` (§4) |

### Known limits

- **The expedition server still builds the Crossroads** (`HubBuilder.build`)
  before its map. Harmless — the map is 20,000 studs above it — and it keeps
  every client controller that looks for the hub working unchanged. Skipping
  it is a performance win worth taking once it has been measured.
- **Parties live in one hub server's memory.** A rejoin into a *different*
  hub server loses the party (the reunite record covers only the trip home).
- **Nothing here has run on a live server yet.** `TESTING.md` Test P.

## 7.3 Amendment: the scenario layer, opened 2026-09-22

**Owner-directed**, from the *Procedural Biome Design Brief*. Recorded here
rather than made quietly, per AGENTS.md rule 8 — the same way §7.1 was.

### The idea

> A chunk is physical space. A **scenario** is the gameplay placed inside it.
> The same Ridge Overlook can be an ambush on one run, a shrine on another and
> a treasure room on a third.

Twelve pieces of geometry stop being twelve experiences. The player learns the
place and stays uncertain about what is in it — *"I know this place. I don't
know what is going to happen here."*

### The generation pipeline

```
RUN SEED
  → CHUNK SELECTION        ChunkCore       where pieces go
  → CONNECTION VALIDATION  ChunkCore       sockets, Kinds, collision
  → SCENARIO SELECTION     ScenarioCore    what happens in each room   ← §7.3
  → ENCOUNTER CONFIG       not built       what actually spawns
  → REWARD CONFIG          not built       what it drops
  → FATE EVENTS            partial         Fate may override the scenario
```

Each stage reads the one before and none reaches backwards. `ChunkCore` knows
nothing about scenarios; `ScenarioCore` knows nothing about geometry. **The
seam between them is a list of plain numbers and ids**, which is why both are
testable headlessly — the same argument §7.1 made for the layout half.

### What is opened, and what is NOT

| | |
|---|---|
| ✅ A scenario **library** as content (`Content/Scenarios`) | data, no behaviour |
| ✅ Chunk **compatibility metadata** (`Supports`) | data, no behaviour |
| ✅ Seeded scenario **selection** with pacing and anti-repetition | decides a label per room |
| ✅ **Fate intervention** overriding ordinary weighting | the brief's §6, and Luckbound's identity |
| ❌ **Encounter configuration** — spawning anything | needs combat, §7 |
| ❌ **Reward configuration** — loot, drops | needs the item system, §7 |
| ❌ Enemies, bosses, the Discovery Book | **still excluded** |

**The line is: this layer decides and records; it does not spawn.** A plan says
"room 3 is an Ambush". Nothing reads that yet. When combat exists, the thing
that reads it is new code against a stable data shape — which is the entire
reason to build the seam before the system that needs it.

That distinction is what keeps this inside §7 rather than widening it. If a
task seems to need the ❌ rows, the task is still wrong.

### Why now rather than with combat

The alternative was to build scenarios *into* the encounter system later. That
fails the prime directive twice: the chunk kit would have to be re-authored to
carry compatibility it was never asked for, and every new scenario would mean
touching a System. Declaring `Supports` while the kit is being authored costs
one table per piece; retrofitting it costs a re-delivery.

### The shape of a plan

```lua
{ WorldId = "VERDANT_VALLEY", Seed = 8123,
  Steps = {
    { Index = 0, ChunkId = "VV_ENTRY",       Role = "ENTRY",  ScenarioId = nil },
    { Index = 1, ChunkId = "VV_MEADOW_A",    Role = "COMBAT", ScenarioId = "NORMAL_COMBAT", Band = "ORDINARY" },
    { Index = 2, ChunkId = "VV_RUINS",       Role = "COMBAT", ScenarioId = "PUZZLE",        Band = "UNCOMMON" },
    { Index = 3, ChunkId = "VV_WATERFALL",   Role = "COMBAT", ScenarioId = "SECRET",        Band = "RARE", FateTouched = true },
    { Index = 4, ChunkId = "VV_BOSS_CLEARING", Role = "BOSS", ScenarioId = nil },
  } }
```

**ENTRY and BOSS are deliberately left without a scenario.** Arrival should be
calm enough to get your bearings, and the arena is already the largest thing in
the run. Giving either one would be the generator competing with pacing the
layout already has.

### The rules, and where they live

Every pacing dial is in `GameConfig.Expedition` — `FateInterventionChance`,
`ScenarioRecentMemory`, `ScenarioEscalateFrom` — because each is a number a
designer will want to turn, and rule 4 says those never live in a System.

Two rules are **hard**, not weighted, and the difference is load-bearing:

1. **A scenario never repeats back to back.** This was a weight once, and the
   fallback path quietly reinstated the repeat it had just excluded — 10
   back-to-back pairs in 300 runs. Anything that must always hold belongs in
   the candidate pool, not the weights.
2. **Compatibility is absolute.** A chunk hosts only what its `Supports`
   declares. Not every chunk supports everything, deliberately: a traversal
   challenge in a flat meadow is not a challenge.

### Measured

11 pieces × their supported scenarios → **50 distinct chunk/scenario rooms**,
against 174 distinct layouts from 200 seeds. Bands land at roughly 51% ordinary,
37% uncommon, 11% rare, with Fate touching ~4% of rooms.

---

## 7.4 Amendment: caps, opened 2026-09-23

**Owner-directed**: *"I don't want any paths to lead to 'nothing', unless that
specific chunk is a dead end, crumbling bridge, etc."*

Recorded here after the fact. The change shipped in PR #40 without an
amendment number, and the amendment index exists precisely so that a System
change is not made quietly — so the number is claimed here, describing what was
built rather than proposing something new. **Two branches implemented caps
independently on the same day**; this is the second one standing down to the
merged design, which is the same collision the §7.2 note warns about and the
second time it has happened.

### The problem the art found

A layout spends two sockets per piece — one to arrive, one to leave — so most
maps join up exactly. **A piece with more openings than the path uses does
not.** Sky Citadel's crossroads has four mouths: the path takes two and a SIDE
pocket may take a third, which leaves at least one skyway running out over open
air and stopping. In a biome of floating islands that reads as an unfinished
map rather than an edge of the world.

### What was opened, and what was not

| | |
|---|---|
| ✅ A new chunk **Role**, `CAP` | a one-socket piece authored as an ending |
| ✅ A **sealing pass** in `ChunkCore`, after the path, the arena and the pocket | every socket still open takes a cap |
| ✅ A cap is **a place**, not scenery — it declares `Supports` and hosts a scenario | a dead end you can walk into and find something in |
| ❌ Anything **inside** a cap beyond that label — encounters, loot | §7 still excludes all of it |
| ❌ Any change to how the **critical path** is chosen | sealing runs after every other decision |

### The rules

1. **A cap has exactly one socket.** A second would open a new mouth, and
   `Schema.validateChunks` refuses it.
2. **Sealing is not optional in a world that has caps.** If some open socket
   can take no cap — everything collides — **the attempt fails** and
   `assembleWithRetry` tries the next seed. So a capped world never ships a
   map with an opening onto nothing; it ships a different map instead.
3. **A world with no `CAP` pieces is unchanged.** Its unused mouths are not sealed.
   Verdant Valley's current 30-piece kit has three caps and therefore uses sealing.
4. **Caps are exempt from the general repeat limit**, but an explicit
   `MaxPerLayout` still applies when declared. Verdant Valley's Cave Mouth,
   Treasure Hollow and Warden's Clearing have no per-layout limit and equal
   weight, following the owner's corrected direction (2026-09-27). Multiple
   junctions and their spurs can leave several mouths.

### Why it is a System change and not content

The prime directive says adding content must not change a System, and this did.
That is the honest reading: **capping is not a piece, it is a rule about what
to do with leftovers** — every world with cap pieces gets it, every world
without is untouched. The alternative was a Sky-Citadel-shaped special case in
the assembler, which is what the directive actually forbids.

### Extended 2026-09-23: a branch goes somewhere first

**Owner-directed**, after two Studio walks came back a single straight shot:
*"when paths branch off, ensure that all paths are filled to either a dead end
or lead to the boss."*

A spare mouth took a cap **where it stood**, so an intersection was three ways
in and two walls you could see from the junction. A spare mouth now grows a
short spur of ordinary pieces first (`GameConfig.Expedition.BranchLength`), and
the cap pass closes whatever the spur leaves — so every branch either dead-ends
somewhere you had to walk to, or is the path to the arena.

Bounded deliberately: the frontier is snapshot **before** any spur grows, so a
spur's own leftovers are capped rather than grown again. Without that a kit
with spare sockets grows until it collides with itself and every seed fails. A
spur also never takes a socket Kind the arena accepts — that Kind is reserved
for the approach, and spending it on a branch would strand the boss.

The same walks showed the other half of the problem was **content, not the
assembler**: the crossroads is the only piece in the kit with a mouth to spare,
and at weight 14 and one per layout it appeared in about one run in six. Now
weight 30 and two per layout, which puts an intersection in roughly 6 runs in
10.

### Measured

Over 200 seeds with and against the side pocket: **every socket of every placed
piece meets another piece's socket head-on at the same point**, checked from
the finished geometry rather than from the assembler's own bookkeeping, and
assembly still succeeds on at least 190 of 200 seeds.

---

---

## 7.5 Amendment: loot, fixtures and vault keys, opened 2026-09-23

**Owner-directed**, after a Studio walk of Sky Citadel: chests that can be
opened, a forcefield that reads as a forcefield, and a vault door that spins
open for a key that drops from the boss. The owner answered the design
questions directly, and this amendment records the answers as the rules.

### What was opened, and what was not

| | |
|---|---|
| ✅ **Fixtures**: interactive, collidable things placed by the server (chests, a vault door, a forcefield). A chest's state is the party's; a vault's is each player's | `Content/Fixtures`, `LootSystem`, `FixtureController`, `CHUNK_AUTHORING.md` convention 7 |
| ✅ **Loot machinery**: pools, a roll per player, the network fact that reports it | `Content/LootPools`, `LootCore`, remote `Loot_Result` |
| ✅ **Vault keys**, the one thing a player carries: saved to the profile (schema v3, `Keys`) | `KeyCore`, `ProfileSchema` |
| ✅ **Chunk `SpawnChance`**: a piece in only some maps | `ChunkCore`: the treasury is in about one map in five |
| ✅ A **boss stand-in**: "the boss is defeated" = a party member first stands in the arena | `GameConfig.Loot.BossDefeatStandIn` |
| ❌ **What drops.** Every pool ships with empty `Entries` | the owner deferred the contents until the loot pools are designed |
| ❌ What an **ItemId** is (inventory item, currency) and where it is stored | `docs/RESERVED.md`; `LootSystem.grantDrops` is the one seam |
| ❌ Combat, enemies, a real **boss** | still excluded; the stand-in is replaced when bosses exist |
| ❌ **World modifiers** | still excluded; `KeyCore.dropChance` takes their list so they can plug in |

### The rules (owner, 2026-09-23)

1. **Chests and the boss: once per party, loot for each.** They open once for
   the party on that map. Every member present gets their **own** roll, so two
   players at one chest get different loot.
2. **The vault is per player.** Each player who uses **their own** key opens it
   for themselves. Only their key is spent, only they roll its loot, and the
   door opens only on their screen. A party member who keeps their key sees it
   shut and can open it with their key, or not.
3. **A world's key drops only from that world's boss**, from its own
   `Loot.VaultKey` (the Sky Citadel Vault Key, from the Sky Citadel boss), at
   its `DropChance` (20%). There is **one roll per party**; if it hits, every
   member present gets a key. Other worlds' vaults or locked rooms declare
   their own keys.
4. **The key drops in every map of its world, treasury or not.** It is kept for
   the vault met on a later run.
   *(Revised the same day: the first cut rolled the key only in maps that had a
   vault, and spent every holder's key when the party opened it.)*
5. **The vault itself is in about one map in five** (`SpawnChance = 0.2` on
   `SC_VAULT_TURN`). A piece that wins its seeded draw is then strongly
   preferred, so "one in five" means placed, not merely eligible. A test
   measures it at 20.2% over 400 maps.
6. **Keys are kept.** They are saved, carried home and brought back.
   **At most one of each kind** (`MaxKeysPerKind = 1`); a second find leaves
   you with one. Using it takes you to zero.
7. **Modifiers move the key chance, never the vault's.** A hypothetical
   "Shattered" modifier with `KeyChanceDelta = -0.05` turns 20% into 15%.

### Trust (AGENTS.md rule 5)

- **No request remote.** Opening is a `ProximityPrompt`, whose `Triggered` fires
  on the server with the player, the same as the Gate and the return portal.
- **The server re-checks every trigger:** the player is a member of that map's
  group, they are within `PromptDistance + PromptSlackStuds`, and the fixture is
  not already open.
- **Every roll** (loot, the key) is drawn on `LootSystem`'s own `Random`.
- **The client only animates.** For a chest it reads `Opened`/`OpenedAt`, which
  the server sets. For the vault it waits for its own `Loot_Result` naming the
  vault, which the server sends only after spending that player's key. Either
  way it moves the lid or door locally. Moving parts do not collide on the
  server, so a local pose can never open a path.

### Why fixtures are not props

Props (conventions 6 and 8) are noncolliding by default and drawn by each client.
Static Tier 1 scenery can opt into server-owned collision with `Collide = true`;
`ChunkLoader` places it under the expedition stage and clients do not clone it.
Props have no interactive state.
A chest must open once for the party, the vault must check a key, and a
forcefield must block, and all three are server facts. So fixtures get their
own content (`Content/Fixtures/<World>.luau`, generated by the kit script) and
their own system. They share the prop library file, so a re-import is still
two files.

---

## 7.6 Amendment: enemy AI and combat — number reserved, opened 2026-09-26

**Owner-directed.** `docs/ENEMY_AI.md` is the design and the mandatory build order (its §12); this amendment claims
the number its own step 0 calls for, so a second branch can never claim §7.6 for something else. Unlike §7.1–§7.5,
**this amendment does not open anything yet** — combat, enemies, bosses and their machinery stay excluded by §7's
list above until each later step of `ENEMY_AI.md` §12 lands with its own owner sign-off.

### What was opened, and what was not

| | |
|---|---|
| ✅ **The number.** §7.6 belongs to enemy AI and combat, and nothing else | this row |
| ✅ **Module names, locked**: `CombatCore`, `PerceptionCore`, `EnemyAICore`, `DifficultyCore`, `BossCore`, `TelemetryCore` (pure cores); `EnemyService`, `BossService` (the two Systems) | `ENEMY_AI.md` §3, no longer "proposals" |
| ❌ **Remotes.** None added to §4 yet — whether a player action (an attack, a dodge) needs a new client→server remote, and what it carries, is undecided | deferred to when `ENEMY_AI.md` §12 step 1 drafts the actual contracts |
| ❌ **`GameConfig` blocks.** No tick rates, caps or jitter ranges added yet | same as above |
| ❌ **Everything else in §7's exclusion list**: combat of any kind, enemies, bosses, loot's contents | unchanged; still excluded |

### Why split the claim from the opening

`ENEMY_AI.md` §12 step 0 bundles claiming the number with fixing remotes and `GameConfig` blocks, on the
assumption they'd all be decided together. The owner chose to reserve the number and lock the module names now —
both are cheap and final — while leaving remotes and config blocks for step 1, when the actual damage/status/move
schemas exist to design them against instead of guessing. Step 0 is not fully closed until those land and the
owner approves the amendment as a whole; this entry records the part that is.

## 7.7 Amendment: universal map generation, opened 2026-09-27

**Owner-directed**: *"intersections should always be filled. deadends should always end every path that doesnt lead
to the boss, or miniboss areas … All maps should honestly follow a universal procedural generation scheme and
blueprints of maps can follow a build spec to cater to this."* With the constraint: *"As long as no maps chunk kits
procedural generation are altered, and if they are, are fixed."* And: *"miniboss and boss areas should still be
different."*

### The scheme

One assembler (`ChunkCore.assemble`) serves every world. A world opts in by declaring a **generation blueprint**,
`WorldDefinition.Generation`:

| Field | Meaning |
|---|---|
| `BranchLength` | How many ordinary pieces a branch may grow before it must end |
| `Minibosses` | MINIBOSS arenas every layout must carry (the attempt fails, and retries, if it cannot) |
| `MaxSides` | SIDE pockets a layout may carry (legacy layouts: at most 1) |
| `Backdrop` | How many socketless BACKDROP pieces to ring round the finished map |

With a blueprint, after the critical path (ENTRY → `MapPathLength` pieces → BOSS, unchanged):

1. **Every junction is filled.** Breadth-first from *every* spare mouth of *every* placed piece -- not only the first,
   as the §7.4 spur did -- so no crossroads has an idle arm.
2. **Every branch ends.** A branch grows up to `BranchLength` pieces; each leaf then ends in a **MINIBOSS** arena
   (until the quota is met), a **SIDE** pocket (up to `MaxSides`), or a **CAP**. The §7.4 cap pass and its
   "no mouth left open" check still run last, so no layout ships a mouth onto nothing.
3. **Boss and miniboss areas stay distinct.** BOSS is still the only piece on the final socket of the critical path,
   reached through the reserved arena Kind. MINIBOSS is a separate role: one mouth, an ordinary connective Kind, only
   ever a branch terminus. Scenario assignment gives it `MINI_BOSS` by role (`ScenarioCore` fixed roles).
4. **Backdrop.** BACKDROP pieces (no sockets, never walked) fill free neighbour cells round every walkable piece,
   after the open-mouth check, so they can never take room a branch needed.

### Roles added

**Owner-directed runtime extension, 2026-09-30:** a chunk may declare `Boundary =
{ Height, Thickness, Segments = { { A = number[3], B = number[3] } } }` in its walk-plane
layout frame. The loader rotates/translates transparent collision boxes with the parent;
socket mouths stay open. Camera queries exclude tagged `LuckboundChunkBoundary` folders.
Absent data leaves legacy loading unchanged; every newly authored playable chunk must
include boundaries, and future animated identification is separate noncollidable art.

`AttachedRooms` is an optional array of detached MINIBOSS room definitions: `Id`,
`WorldId`, `Role`, `Offset`, mesh bounds/parts and sockets, plus `Portal` containing
`SourceP/SourceS/SourceArrival` (parent frame) and `RoomP/RoomS/RoomArrival` (room frame).
Rooms are not registered selection candidates and cannot nest. Each placed parent creates
its own room/index and reciprocal touch triggers; no parent means no room. Both are destroyed
with the expedition. Server transit validates membership, health, root position and cooldown,
requests destination streaming, rechecks state and clears momentum before moving the character.
Optional `Gate = { Mesh, P, S, TravelY, RequiredStageState = "BossDefeated" }` uses the imported
prop library and slides upward when that expedition's biome boss completes. Fixture rows may
also require this stage state. Biome boss completion opens the room even if no key drops;
only biome bosses roll vault keys, and existing per-player key consumption still gates the chest.
Miniboss completion grants neither this key nor this gate state. No enemy spawning is opened here.
All tunables live in `GameConfig.ChunkRuntime`; source positions are content. Schema validates
finite geometry, unique room IDs, assets, portal sizes and the gate state. ES is the first consumer.

| Role | Sockets | Supports | Placed by |
|---|---|---|---|
| `MINIBOSS` | exactly 1 | required (`MiniBoss`) | step 2, blueprint worlds only |
| `BACKDROP` | exactly 0 | none | step 4, blueprint worlds only |

### Existing worlds

A world **without** `Generation` runs the legacy passes byte-for-byte: Sky Citadel and Verdant Valley declare no
blueprint and their layouts per seed are unchanged (a test asserts it). Verdant Valley's placement script and chunk
file were not touched. Migrating a world is a content change -- add the blueprint and, if wanted, MINIBOSS/BACKDROP
pieces -- never an engine change. Ethereal Scape is the first world on the scheme (`Generation = { BranchLength = 2,
Minibosses = 1, MaxSides = 2, Backdrop = 18 }`).

### Heights

**Chunk mesh assembly extension, owner-directed 2026-09-30.** The art budget is under 10,000
triangles per exported mesh, not per chunk. `ChunkDefinition.MeshParts?` is a complete nonempty
array of `{ AssetKey, SizeX, SizeY, SizeZ, OffsetX, OffsetY, OffsetZ }`. Each asset must exist in the
manifest; dimensions must be positive finite numbers and offsets finite numbers. Asset keys are
unique within an assembly. Offsets are relative to the full chunk's bounds centre in imported mesh
axes. `AssetKey` remains the chunk's identity and calibration cache key. Absent `MeshParts`, the
single-mesh path is unchanged. Present, the loader creates all component meshes at their own sizes
and offsets, moves them as one Model and calibrates yaw against the entire assembly. A component
load failure destroys the partial assembly and uses the whole-chunk blockout. The declared chunk
bounds, walk plane, sockets and generation rules still apply to the union of the meshes.

**Collision extension, owner-directed Studio repair 2026-09-30:** each mesh record may also
declare `CanCollide: boolean`. Omitted means true, preserving existing worlds. False is for
small decorative foliage only; doors, buildings, terrain and bridges remain collidable.
The loader applies this content flag to the component, never to the whole chunk.

A socket's `OffsetY` has always been honoured by `placeAgainst`; kits may now author rises and descents (Ethereal
Scape's Skystairs ±24, ascents ±16) and the map climbs and falls with them. The authoring contract is unchanged: every
mouth is the kind's standard landing, level at its own socket height.

### Production asset preparation extension - owner-directed, 2026-10-01

Layout/socket/overlap/scenario rules above remain unchanged. ExpeditionSystem owns
one server-lifetime AssetPreparation cache in ServerStorage. Canonical identity is
AssetKey + collision role + asset ID; concurrent callers share one flight and
failed preparations may retry. The seed working set includes all selected roles
and attached-room components, never unused world or enemy assets. Six configurable
workers prepare unique missing templates; cached/local visuals resolve immediately.

ChunkLoader clones prepared meshes and existing verified collision templates.
Visual-only geometry uses local authored MeshParts or Box fallback; authoritative
SC/ES geometry retains PreciseConvexDecomposition and existing calibration. A
rejected/missing proxy keeps precise mesh collision. Whole-chunk blockout and
atomic multipart-failure behavior remain. GameConfig.Expedition contains the
worker limit, enable/diagnostic switches and deferred atmosphere/cache budgets.

Geometry/gameplay fixtures precede placement; optional chunk-local anchor discovery
may finish later through token-scoped Expedition_Atmosphere updates. The client
keeps existing moving effects; group teardown cancels stale work. No new remote.
A future enemy-marker seam is documented only: chunks own eligible layout-local
locations; encounter rules own selection/identity, independent of map assets and
default map-ready timing. No enemy implementation is opened by this extension.

See GENERATION_MIGRATION.md for targeted evidence, acceptance gates and the future
small designer collision pilot. Owner traversal and published-server validation
are required before accepting this migration; no broad collision conversion.

## 7.8 Amendment: expedition portals — entrance, boss-gated exit, outcome rewards, opened 2026-09-28

**Owner-directed.** Replaces the prototype Expedition Gate's role and the single "RETURN" portal with two doors, and
makes what a run pays depend on how it ended. Branch `agent/expedition-portal`.

### The rules (owner, 2026-09-28)

1. **Entrance portal** (today's `ReturnPortal`, renamed `EntrancePortal`) stands on the ENTRY chunk and is **always
   open**. A player may leave through it at any time.
2. **Exit portal** stands on the BOSS chunk where the boss stood. It is **closed until the boss is defeated**, then
   spawns gradually (spin-up, then open). Players may leave through it or stay until the timer ends.
3. **Both portals are flush**: part of the chunk, standing on the walk surface, never floating above it.
4. **Outcomes decide the payout** (`ExpeditionCore.payoutFor`, pure, server-decided):

   | Outcome | Loot | Fate / XP |
   |---|---|---|
   | Boss cleared, then any exit: exit portal, entrance portal, or timer | the boss roll (once per player, at defeat) | full |
   | Left through the entrance, boss **not** cleared | none | **reduced** (`GameConfig.Expedition.EarlyExitFraction`) |
   | Timer ran out, boss not cleared | none | reduced |
   | Died | none | none (unchanged) |

   Loot is rolled **at boss defeat**, for each player present (existing `LootSystem` boss roll, §7.5), not at exit,
   so staying or leaving cannot change it.
5. **Both doors are rifts, authored as Blender meshes** (owner, 2026-09-28: the first, mechanical ring portal was out
   of place in a floating biome). A rift is a tear in the air with jagged crystal lips and floating rock
   (`assets/source/portals/`, about 5.9k and 7.8k triangles). The mesh is the shape; **code is the motion and the light**:
   Beams carrying one uploaded flow texture, particles, a point light and tweening, so the animation is extensive
   and the triangle count is not. Entrance colour is the biome's rarity; the exit is always crimson. Nothing is
   collidable and the tear's tip touches the deck, so there is nothing to climb.
5a. **The exit materialises** where the boss fell instead of appearing whole: cracks and motes, fragments drawn in,
   the tear opens from the middle, then settles into a calm loop (about 5 seconds, `GameConfig`). Until the owner
   imports the FBXs to Studio, the `RiftRig` blockout is the fallback, so the game never has a missing portal.
6. The party ready toggle and the host-starts-run flow belong to the **Fate engine rework**, not this branch. This
   branch only leaves the payout seam (`payoutFor`) and the entry seam (`ExpeditionSystem.requestEnter`) it plugs into.
7. **The hub Expedition Gate behavior is removed; the shop stays** (owner confirmed 2026-09-30). The legacy
   `EXPEDITION_GATE` district Id remains for travel and authored shop mappings, named Shop with generic
   `Kind = "PLATFORM"` (a bare fallback deck) and optional `WalkwayWidth`. Its old gate rig, builder, prompt,
   anchor dimensions and portal scale are removed. Entry has been at the Fate Engine
   (`Expedition.EntryAtEngine`) since before this amendment; the `GateAnchor` *name* stays because `ExpeditionSystem`
   finds the entry prompt by it.

### Where a portal stands, without touching any chunk kit

Defaults are derived from geometry the loader already has: the entrance at the ENTRY chunk's centre, the exit at the
BOSS chunk's centre (`Centre` attribute, until `BossService` supplies the boss's real position). Each is then
**raycast down onto the chunk's walk surface** and the rift's scar is seated on the hit, so it is flush whatever the kit's
floor height. A world may override either spot with an optional content file `Content/Portals/<World>.luau`
(`{ Id = WORLD_ID, Entrance = { Chunk = CHUNK_ID, Offset = Vector3 }, Exit = { Chunk = CHUNK_ID, Offset = Vector3 } }`,
same pattern as `Content/Fixtures`). Offsets rotate with the chunk's layout yaw and are projected onto the deck.
The lowest-index matching chunk is used; if an optional target piece was not selected in this run, the role's
default centre is used. Prebuilt maps retain their authored return position. `Schema.validatePortals` checks
world/chunk ownership, placement names and finite Vector3 offsets before boot. **No existing chunk definition
changes.** A world with no file gets the defaults.

**Delivered prefabs (2026-09-30):** `assets/rbxm/prefabs/EXPEDITION_ENTRANCE.rbxmx` / `EXPEDITION_EXIT.rbxmx`,
33 / 45 named MeshParts, no SurfaceAppearance; import at Stud / 1.0, tear heights 15 / 21 studs. Both load via
Rojo's `LuckboundPrefabs`. Registration uses Scar plus each prefab's measured `GameConfig.Rift.*Prefab.AnchorOffset`
because the asymmetric scar's bounding-box centre is not the tear origin. Rifts stream atomically so their
parts and effect anchors are available together. The flow texture remains optional; empty draws plain ribbons.

**Portal authority:** prompt triggers are checked against a living character, server distance within
`Expedition.ReturnPromptDistance`, the active group's membership and exact stage, and the portal's open state.
The exit prompt remains disabled through materialisation. Boss stand-in debug and arena entry share one
once-per-run reward guard, so `/boss` cannot re-roll loot or reopen the exit after arena completion.

### What it adds

| | |
|---|---|
| `Core/ExpeditionCore.luau` | `payoutFor(outcome, cfg)`; `ExitState` (LOCKED / OPENING / OPEN) as pure data |
| `Util/RiftRig.luau` | builds a rift from the prefab (or a blockout fallback), drives its loop and the exit's materialise sequence |
| `Systems/ExpeditionSystem.luau` | build both portals, gate the exit on the boss event, route every leave through `finish(player, outcome)` |
| `Systems/LootSystem.luau` | tells `ExpeditionSystem` when the boss falls (the existing `bossDefeated` seam) |
| `Core/GameConfig.luau` | `Expedition`: `EarlyExitFraction`, `ExitOpenSeconds`, portal scales and prompt distances |
| remotes | **none.** Both portals are server-side `ProximityPrompt`s; every trigger is re-checked for group membership, distance and portal state (§7.1 standard) |

### Findings from reading the code (2026-09-28)

- **There is Fate but no XP.** `ProgressionSystem` awards `FatePoints` only. The payout carries an `Xp` field so the
  rework can fill it; it is unread today and gets a `docs/RESERVED.md` row. Until XP exists, "reduced Fate and XP"
  means reduced Fate.
- Today `RETURNED` and `COMPLETED` pay **the same full award**, so leaving at once pays as much as clearing the
  world. This amendment ends that.
- The boss is still the §7.5 **stand-in** (a party member first stands in the arena); the exit portal opens on that
  event and will open on the real boss's death when `BossService` exists (§7.6).

### Not opened

Combat, enemies, real bosses, what drops (pools still empty), world modifiers, the party ready toggle, and the
Fate engine's logic and UI: all unchanged and still excluded.

### Build order

1. Spec + index row (this section).
2. `ExpeditionCore.payoutFor` + `GameConfig` values + tests (pure, no Roblox).
3. The two rift meshes: Blender generator, `.blend` and FBX, budget check (done); owner imports to Studio and uploads the flow texture.
3b. Code: `RiftRig` loads the prefab with a blockout fallback, seats it flush, animates the loop and the exit's materialise sequence.
4. Entrance portal: rename, flush, always open, routes through the payout.
5. Exit portal: build closed, open on the boss event, gradual spawn, payout.
6. Remove the prototype gate behavior and gate-specific tests/tunables; keep the shop district and Engine `GateAnchor`.
7. Docs (`STATUS`, `WORKLOG`, `RESERVED`, `INDEX.md`, `TESTING.md` Studio pass), `stylua`, `gen_index.py`.

*Status 2026-10-05: steps 1-5 and 6 are done in code (the blockout hub's `GateRig`, its anchor and prompt, `ExpeditionGateScale`
and `GateAnchor*` config are removed; the `EXPEDITION_GATE` district id stays because Menu, Palettes and Cinematics key on
it). Step 3b waits on the owner's Studio import; step 7 continues.*



---

## 7.9 Amendment: player combat, weapons, stances and equipment foundation — opened 2026-10-05

**Owner-directed** (orchestrated task `combat-foundation`, after Movement V2 was accepted and frozen). Opens the
foundation four basic weapons are authored on; the contract is `docs/COMBAT_FOUNDATION.md`. §7.6 still owns enemy AI and
bosses and stays closed.

### What was opened

| | |
|---|---|
| ✅ **Pure cores** | `CombatCore` (attack lifecycle, combo, buffer, cancels), `HitDeliveryCore` (sweep / thrust / projectile geometry), `DamageCore` (one event, one ledger, one resolver), `EquipmentCore` (equip rules and the single effective-stat resolution point); stance resolution in `AnimationCore` |
| ✅ **Systems** | `EquipmentSystem` and `CombatSystem` (server), `EquipmentController` and `CombatController` (client). Boot: after `ExpeditionSystem`/`HubUISystem`, before `DebugSystem` |
| ✅ **Remotes** | `Combat_RequestAttack`, `Combat_RequestDodge`, `Combat_StateChanged`, `Combat_HitConfirmed` (the first, second and fourth were reserved in §4 from the beginning; `Combat_StateChanged` is an addition) and `Equipment_RequestGrip` (the grip toggle; an addition, §4 row in the same change) |
| ✅ **Content** | `Content/Weapons/*` (weapon definitions: model, grip, stance id, moveset of attacks), `Content/Animations/Stances/*`; validated at boot by `Schema.validateWeapons` |
| ✅ **Config** | `GameConfig.Combat`, the `CharacterAnimation` stance fades, `Locomotion.MaxLockStepSpeed`, and `Combat.StaminaMultiplier` (hub free) |
| ✅ **Dev tooling** | `/equipweapon`, `/unequipweapon`, `/combatdummies`, `/grip`, `/griptune` — equip goes through the same `EquipmentSystem.equipWeapon` a future inventory will use |
| ❌ **Not opened** | Enemies and bosses (§7.6), inventory and its UI, loot contents, persistence of anything weapon-related (nothing is saved), Fate modifiers, parry/block logic, `Inventory_RequestEquip`, the player as a damage target (`LocomotionCore.isInvulnerable` stays reserved) |

### Rules this amendment fixes

1. **Ownership.** Locomotion owns movement; the equipped weapon owns the stance (how the body carries itself); combat owns
   the attack. No weapon has its own movement and no generic module branches on a weapon `Class`.
2. **The server decides outcomes.** A request is intent; damage, targets, hits and projectiles are server-side. The
   server runs the same `CombatCore` timeline on its own clock, so a modified client cannot attack faster than the data allows.
3. **Stamina stays client-owned** (Movement V2's accepted contract); attacks spend it through `LocomotionCore.trySpendStamina`.
   Known limitation recorded in `docs/RESERVED.md`: a modified client can skip the cost.
4. **Movement is touched only through additive, inert-when-unused hooks** (`AllowAirDash`, a lock facing and authored step,
   `setLockPermissions`, an action listener, `trySpendStamina`, a lock-target accessor): see `PLAYER_ABILITIES.md` §6.
5. **Equipment is session-only.** It survives a respawn on the same server; a rejoin or teleport starts unarmed.

### Build order

Foundation (this amendment): spec and doc, pure cores and tests, content and schema, remotes and systems, client, fixtures,
docs. **Next (separate task):** author Sword, Greatsword, Spear and Staff as data on this foundation; then Enemy AI V1.

## 7.10 Amendment: jump attacks and sheathing the weapon — opened 2026-10-09

**Owner-directed**, on the §7.9 foundation (`docs/COMBAT_FOUNDATION.md`). Nothing about enemies (§7.6) is opened.

### What was opened

| | |
|---|---|
| ✅ **Jump attacks** | `GameConfig.Combat.AllowAirborneAttacks = true`. A moveset's `Entry.AIR = { LIGHT, HEAVY }` names the attack a press starts while airborne (one per grip). The attack runs on the same `CombatCore` timeline; the movement lock keeps gravity, and the attack's own `Movement.SpeedMultiplier` decides how much air drift it keeps. An attack still running at landing simply continues (its clip includes the landing). **Running jump** (owner, 2026-10-09): airborne at ≥ `Combat.RunningJumpSpeedFraction` of the profile's walking speed, the request's `Mode` is `AIR_RUN` and `Entry.AIR_RUN` names the attack (an input it lacks falls back to `Entry.AIR`). `Movement.KeepMomentum` keeps the take-off speed and direction until landing (the lock's `CarrySpeed`, capped by `MaxLockStepSpeed`). |
| ✅ **Sheathing** | `H` toggles the equipped weapon between drawn and sheathed (`GameConfig.Combat.Inputs.Sheathe`). Sheathed: the weapon model rides a holster on the body (`Weapon.Holster`: part, position, rotation, and when in the sheathe / draw clips the weapon changes hands), the character uses the unarmed animation set, and attacks are refused. An attack press while sheathed draws first, then attacks (client-side sequencing; the server refuses an attack while sheathed). |
| ✅ **Dissolve** (owner, 2026-10-13) | Weapons too long to sheathe (greatsword, spear) declare `Holster.Style = "DISSOLVE"` (no Part / Position / Rotation): H keeps the weapon in the hand and the server fades it out tip to pommel, finishing `SheatheSwapSeconds` into the Unequip clip; a draw re-forms it pommel to tip from `DrawSwapSeconds` (`Combat.DissolveSeconds`, `DissolveSweepFraction`). Same remote, same rules. |
| ✅ **Remote** | `Equipment_RequestSheath` (`{ Sheathed: boolean }`, §4 row in the same change). Server-validated: shape, a weapon equipped, not mid-attack, a cooldown. |
| ✅ **Content** | `Weapon.Holster` (optional; a weapon without one cannot be sheathed), stance slot `Unequip` (the sheathe clip; `Equip` is the draw), and AIR attack entries. |
| ❌ **Not opened** | Plunging attacks off ledges, air-to-air combat rules, enemies (§7.6), keybinding UI. **Keys X, C and V are reserved for ability slots** (owner) and must not be bound to anything else. |



## 7.11 Amendment: Charged heavy attacks — opened 2026-10-13

**Owner approved continuation, with progressive click-and-hold charging (2026-10-13). Runtime not yet implemented.**
Opens hold/release heavy attacks on the existing §7.9 combat foundation for every fixture weapon and supported grip,
including the sword. Adds generic lifecycle support; weapons remain content data. Enemies, defense and server-side
stamina migration remain outside this amendment. Reviewed stance/equip/unequip clips stay unchanged.

### Content and validation
A heavy may declare `Charge = { HoldAt, MinSeconds, MaxSeconds, Into = "HC", FullInto = "HC2"?, Curve = {...} }`.
All seconds use baked game time. `HoldAt` is a point in the normal heavy's Startup, strictly before Active.
`MinSeconds` and `MaxSeconds` measure extra time held AT THE CHAMBER, not total time since input press.
Thus normal startup cannot count as earned charge. Require finite values, `0 <= HoldAt < StartupSeconds`,
`0 < MinSeconds < MaxSeconds`, and an existing distinct `Into` attack in the same grip moveset.
The target cannot itself declare Charge (no recursive charging). Charge is opt-in per heavy; initial content
uses ground H1, while H2/jump heavies remain ordinary attacks unless explicitly authored later.

HC is a normal attack with its own Presentation/ClipSeconds, Timeline, StaminaCost, Damage, Delivery,
Movement and Impact. Its frame zero matches H1 at HoldAt, and its end matches the reviewed stance idle.
Charge is progressive, not a binary normal/strong switch: after MinSeconds, normalized charge q is
clamp((heldSeconds-MinSeconds)/(MaxSeconds-MinSeconds),0,1). Require MinSeconds < MaxSeconds.
Curve entries are `{ At, DamageMultiplier, StaggerMultiplier, StaminaMultiplier, KnockbackSpeed }`,
with ordered At endpoints 0 and 1. Multipliers apply ONCE to the charging source H1's Damage,
Impact.StaggerWeight and StaminaCost; HC/HC2 presentation/timeline/delivery remain their own. Their normal
Damage/StaminaCost fields describe the q=1 resolved budget for schema/debugging and are not multiplied again.
KnockbackSpeed is an absolute horizontal velocity delta in studs/second, not a second multiplier.
Curve is validated content data with ordered endpoints q=0 and q=1; linearly interpolate damage, poise/stance-break,
stamina and knockback multipliers at server-measured release q. All values finite/nonnegative, monotonically
increasing; no client multipliers. Damage rises modestly while poise/stance-break and stamina grow more strongly.
Use the existing Impact stagger seam until a separately approved poise system exists; this amendment does not
silently implement defense/poise. Knockback is a generic data-driven effect, with heavier-weapon values authored
in content. Suggested first-preview endpoints relative to H1: partial damage1.05/poise1.25/stamina1.5;
full damage1.2/poise2.0/stamina2.5. These are draft content balance values, adjusted at each owner's HC gate.
No stamina drain per held frame: substantially higher cost is incurred on the attack, scaled by release charge.
Optional FullInto selects a separately authored two-hit attack ONLY at full charge (q=1); partial uses one hit.
A weapon can instead keep one stronger full-charge hit when that reads better. Two-hit data carries separate
`HitWindows = { { From, To, DamageWeight, ImpactWeight }, ... }` in attack-local seconds,
inside `[StartupSeconds, StartupSeconds + ActiveSeconds]`, and per-hit damage/impact weights whose total
equals the resolved charged budget. Each weight family is nonnegative and sums to1; ImpactWeight allocates
both stagger and knockback. Server applies knockback only after committed damage to an eligible unanchored
target root, using horizontal validated strike direction and impulse mass * resolved velocity delta. Anchored
dummies keep the impact fact without moving. This generic commit-hit seam belongs in existing CombatSystem,
with Impact in DamageCore.buildEvent, not per-weapon scripts; no player-target/enemy-system scope is opened; independent
hit-window ledgers permit one target once PER HIT, never every sample. Both HC/HC2 start at the same chamber and
end on reviewed idle. Schema validates ordered/non-overlapping windows inside Timeline, target existence and
absence of recursive Charge. No default second hit is added to an ordinary single-hit entry.
Caster HC retains PROJECTILE delivery; no generic module branches on weapon Class.

### Input and network
Extend existing `Combat_RequestAttack`, not add a remote. Press retains its current exact shape.
Release is exactly `{ RequestId, Input = "RELEASE", ChargeAllowed = boolean }`; the RequestId is the original heavy press id,
not a new attack id. ChargeAllowed can only opt OUT of a charged outcome; true cannot override timing or legality. No client duration, stamina amount, damage, target or position. Server validates shape and token budget,
then matches the requesting player's current held heavy and equipped weapon revision. Stale, duplicate,
foreign or cancelled releases cannot affect another attack. A release is not buffered as a new attack.
An early release is remembered even if it arrives before the chamber; the normal heavy proceeds without a hold.

Server time starts from the admitted attack and chamber entry, never a client timestamp. Client prediction may
animate a hold, but replicated server facts reconcile it. Extend Combat_StateChanged with server-only
`Charging` and `ChargeReleased` facts identifying the existing attack instance, source/request id, current attack,
server time, resolved q, hit variant and normal/charged outcome. No per-frame remote traffic. Keep one attack instance across the switch;
no second acceptance or duplicate hit ledger for the same swing. Runtime payload types/table are updated with
implementation after approval.

### Pure lifecycle and cost
CombatCore adds CHARGING between Startup and Active. At HoldAt, if still held, freeze the normal attack clock:
no active hit window, projectile, combo transition, forward strike step or recovery advances during the hold.
Combat-owned locomotion lock stays valid throughout CHARGING instead of expiring at the old wall-clock end.
Strike StepStartAt follows the frozen attack clock. On resume/switch rebase remaining movement to the chosen
attack without repeating previously traveled startup steps; permissions remain data-driven.
Cancel windows use the frozen attack-local HoldAt; the heavy's existing Cancels and movement permissions apply.
Cancellation/equipment invalidation/death/reset clears held state, queued release and animation cue.

Release before MinSeconds resumes the NORMAL heavy exactly from HoldAt. Release at or after MinSeconds selects
Into with resolved charge q; at MaxSeconds release automatically, selecting FullInto when declared. Boundary comparisons are inclusive.
The charged attack starts at its own frame zero/chamber pose and its Timeline then advances normally.
Oversized frame steps resolve chamber/hold/release boundaries once, without skipping or opening Active twice.
Holding does not advance combo windows; HC has no implicit successor unless its data declares one.

The normal heavy cost is paid on admission as today. At the charged switch spend only the positive difference
`resolvedChargedCost(q) - H1.StaminaCost`, so TOTAL spend equals the release-charge cost, not H1 plus HC. Validate the whole curve stays >= H1 cost.
If extra spend is refused, resume the normal heavy; no partial extra charge or free HC. Cancelled normal spend
is not refunded, matching the existing attack contract. Hub stamina multiplier applies once consistently.
Server owns timing/selection/hits. §7.9's client-owned stamina limitation remains: this does not claim cheat-proof
stamina. Existing server TrySpend admits every cost; therefore client refusal must not silently disagree with server HC.
At release/automatic maximum, the client tries the extra spend for that release q once. If refused,
it sends RELEASE with ChargeAllowed=false and resumes normal; ordinary releases carry true only after payment.
Server independently measures q, so prediction may differ slightly under latency; the client adjusts the difference
once using the authoritative release fact, without paying twice. Lost refusal notice can still permit server HC
under the existing client-stamina limitation; this is explicit, not cheat-proof. Authority migration is a later task.
Server normal/charged facts win selection and reconcile cosmetics. Charging is an explicit exception to the old
COMBAT_FOUNDATION no-timing-reconciliation statement; ordinary attacks retain that contract. Implementation must
prevent repeat extra spending during prediction reconciliation.

### Free camera and presentation
Shoulder camera/lock-on/controller heavy begins on press; release ends charge. In free-camera CLICK mode,
a short stationary click keeps today's release-to-heavy behavior. A stationary hold exceeding
GameConfig.Combat.HeavyClickMaxSeconds admits the heavy then (no backdated server clock); release later is RELEASE.
Movement beyond HeavyClickMaxPixels before admission stays a camera drag and sends no attack. Once a stationary
hold has admitted an attack, later mouse movement does not silently cancel it; release/cancel rules apply.
All configurable thresholds live in GameConfig. No new keys, no binding X/C/V.

Pause the heavy clip exactly at HoldAt for this first implementation; a future tremble loop must preserve both
join poses and receive owner review. Charged clip starts on that same full-body pose, not an approximate guard.
Expose a generic cosmetic `Charge` cue hook on hold entry/exit (WeaponFX may reuse its charge support); it cannot
change damage. Cue clears on release/cancel/reset. Spear Charge 1 in SPEAR_FRAME_STUDY §4 supplies the chamber,
roughly .7-second visible hold and release motion reference; per-weapon thresholds are proposed with each HC
preview rather than invented as universal timings.

### Required checks and delivery gate
Pure tests cover release before chamber, below/at minimum, automatic maximum, duplicate/stale releases,
refused extra stamina, exact total spend, cancel/reset and a large frame step. Test q=0/intermediate/1, malformed curve endpoints and hit weights/windows, and each target hit once per authored HC2 window. Validate malformed Charge data and
missing/recursive targets; input tests cover short click, stationary hold and camera drag. Measure exact chamber
join and return pose, required joint/weapon/contact bars, and authored/baked seconds.

Owner approved this amended direction. Author greatsword -> spear -> staff, each as 2H lights -> 2H heavies -> 1H lights
-> 1H heavies -> jumps -> charged-heavy runtime/clips, with labelled actual inline images/GIFs and owner verdict
at every step. Add sword HC for both grips in the charged-heavy delivery, preserving its existing accepted attacks.
No push, PR, merge or publish without explicit owner permission.
