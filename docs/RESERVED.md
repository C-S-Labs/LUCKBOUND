# Reserved and unconsumed declarations

**The problem this solves.** Several fields, remotes and options are declared,
typed and schema-validated while nothing reads them. Most are deliberate — the
project declares a shape before the system that consumes it, so content authored
today does not need re-authoring later. But a reader could not tell a
*reserved* field from a *forgotten* one without trawling the worklog, and that
ambiguity has already cost real time: `IncludeSide` sat unread for six days,
and `ScenarioCore` was written, tested and left unwired.

**The rule.** Anything declared but unread appears here. A declaration that is
unread *and absent from this table* is a defect, not a decision — that is the
whole point of the register.

Declarations carry a `RESERVED:` comment at the site, pointing here.

Status meanings:

| | |
|---|---|
| **CONSUMED** | Something reads it. Listed only where it was previously reserved. |
| **RESERVED** | Deliberate. The consumer is named and scheduled. |
| **OBSOLETE** | Superseded. Slated for removal, with the replacement named. |
| **ORPHANED** | No consumer, no plan. **A defect.** |

---

## World definition — `Core/Types.WorldDefinition`

| Field | Status | Consumer |
|---|---|---|
| `BossId` | RESERVED | Boss spawning. Blocked by build spec §7 (combat excluded). |
| `LootTableId` | RESERVED | Loot awards for worlds without a `Loot` block. Superseded for any world that adopts §7.5's `Loot` (Sky Citadel): it will become OBSOLETE once every world has one. |
| `DiscoveryTableId` | RESERVED | The Discovery Book. `DEVELOPMENT_PLAN.md` Phase 2 — the first playtest's objective. |
| `MusicId` | RESERVED | Per-world music. `DEVELOPMENT_PLAN.md` lists sound as a playtest blocker. |
| `SkyId` | RESERVED | A per-world **skybox**. Distinct from an event's `Sky` table, which is a temporary overlay `SkyController` already reads — one is the world, the other is weather over it. |
| `Modifiers` | RESERVED | World modifiers. Blocked by §7. Validated today so a malformed list cannot ship. |
| `ModifierOverrides` | RESERVED | Same. Verdant Valley's `NIGHT` entry is the reference shape every other world follows. |

## Chunk definition — `Core/Types.ChunkDefinition`

| Field | Status | Consumer |
|---|---|---|
| `Supports` | **CONSUMED** | `ScenarioCore.compatible` and `Schema.validateChunks`. Reserved from 2026-09-22, live since the scenario layer was wired in. |
| `GroundOffsetY` | **CONSUMED** | `ChunkLoader.build`. |
| `EnemyTags` | RESERVED | Enemy population. Blocked by §7. Declared per piece so a kit authored now does not need revisiting. |
| `Tags` | **AUTHORING ONLY** | Deliberately unread by any System. Free-text notes that make a kit legible to a human — `"gate-to-boss"`, `"roofed"`, `"rare"`. Reading them from code would turn authoring notes into behaviour, which is what `Supports` exists to prevent. |

## Remotes — `Core/Net`, build spec §4

| Remote | Status | Consumer |
|---|---|---|
| `Profile_Updated` | RESERVED | Partial profile pushes. `Profile_Loaded` carries the full snapshot today; this becomes worthwhile when a profile grows past one cheap send. |
| `UI_Acknowledge` | RESERVED | Client→server screen acknowledgement, for tutorial and first-join flows. |

Both sit in §4's **main** table rather than its Reserved list, which reads as
"live". They are reserved; §4 has been annotated to say so.

## Generation options

| Option | Status | Consumer |
|---|---|---|
| `AssembleOptions.IncludeSide` | **CONSUMED** | `ChunkCore.assemble`, and passed from `GameConfig.Expedition.IncludeSide` by `ExpeditionSystem`. Was declared-and-unread from 2026-09-16 to 2026-09-22, then implemented but still not passed from config until 2026-09-23. |

---

## Loot, fixtures and vault keys — build spec §7.5

The machinery is live; these are the slots it leaves for decisions the owner
deferred on 2026-09-23 ("we will put off the loot decisions until the actual
loot pools are constructed").

| Declaration | Status | Consumer |
|---|---|---|
| `LootPool.Entries` (every pool in `Content/LootPools`) | RESERVED | Filled when the loot pools are designed. Rolled today (each member's share is empty); filling one is a content edit only. |
| What an `ItemId` **is**, and where a drop is stored | RESERVED | `LootSystem.grantDrops` is the single seam: today it logs any non-empty drop loudly rather than dropping it silently. Needs the inventory decision (§7 still excludes inventory apart from keys). |
| `KeyCore.dropChance(base, modifiers)`: the `modifiers` list and `KeyChanceDelta` | RESERVED | World modifiers (§7-excluded). `LootSystem` passes an empty list; a modifier with `KeyChanceDelta` moves the key chance, never the vault's `SpawnChance`. |
| `GameConfig.Loot.BossDefeatStandIn` | RESERVED (stand-in) | Replaced by a real boss-defeated event once bosses exist; until then, reaching the arena counts. |

## Movement hooks for weapons and upgrades

| Declaration | Status | Consumer |
|---|---|---|
| `LocomotionController.lock` / `unlock` | RESERVED | Weapon moves rooting or slowing the player for a swing (`PLAYER_ABILITIES.md` §6). The rules behind them, `LocomotionCore.lock`/`unlock`, are consumed by the tests. Blocked by build spec §7.6 (combat not opened). |
| `LocomotionController.strike` / `fighting` | RESERVED | Weapon moves aiming a swing: the body turns to the camera (or the lock-on target), the direction stays fixed for the move, and the fighting stance starts (`PLAYER_ABILITIES.md` §2.65). Direction only, no damage. Used today by the open world test place alone. Same block. |
| `LocomotionController.mode` | CONSUMED | `FeelController` reads GROUND for the camera's steps and drift. The weapon layer will read it to pick a move. |
| `FeelController.hit` | RESERVED | A weapon move telling the camera its hit landed (the shake). Used today by the open world test's practice swing alone. Blocked by build spec §7.6 (combat not opened). |
| `FeelController.setPlaces` | RESERVED | Naming the places where the camera rises on a first visit. Used today by the open world test alone; the live open world names its own when it lands. |
| `LocomotionCore.isInvulnerable` + `Roll/BackstepInvulnerableFrom/To` | RESERVED | Combat's hit resolution skipping a rolling player. Declared so the roll's feel is tuned with its window in mind; tested, but nothing is invulnerable yet. Same block. |
| `LocomotionCore.tuning(…, upgrades)` | RESERVED | Fate Tree stamina and movement nodes, as per-field multipliers (`PLAYER_ABILITIES.md` §2, §3). Tested; no caller passes it yet. |
| `LocomotionCore` lock `Source` | RESERVED | The dev panel showing which move holds movement. Stored, not yet displayed. |

## Expedition rifts — build spec §7.8

| Declaration | Status | Consumer |
|---|---|---|
| `ExpeditionCore.Payout.Xp` (always 0) | RESERVED | The Fate engine rework, when an XP system exists. `payoutFor` is the one place it is filled. |
| `GameConfig.Rift.FlowTexture` | **CONSUMED** | `RiftRig.attachEffects` sets it on every ribbon beam. Uploaded to the group 2026-10-05 (`rbxassetid://125599526173332`); it was an empty string until then. |
| `GameConfig.Rift.EntrancePrefab` / `ExitPrefab` `Scale` (1.0) | **CONSUMED** | Read by `RiftRig`. Both prefabs were delivered and measured on 2026-09-30 (build spec §7.8) and the scale stays 1.0. A blockout rift is drawn only if a prefab is missing. |

## The living sky — `Content/Hub/SkyCreatures`, `GameConfig.HubLayout.V2.SkyLife`

| Field | Status | Consumer |
|---|---|---|
| `SkyCreatures.<id>.Biome` | RESERVED | Biome-weighted spawning (a creature more likely when its biome is the hub's current accent). The roster carries it from the creature sidecars (`creatures_<group>.json`) so content is not re-authored later; `Schema.validateSkyCreatures` checks it is a list. Nothing reads it yet. |
| `Gait = "Thrust"` (a sub-part gait) | RESERVED | `CreatureMotionCore.stepPart` drives a Pulse part with it in thrust bursts tied to acceleration and speed; only the starweaver's bell and heart carry it, with `amp` 0, so they do not move (owner: no size changes on the jelly); kept so a future pulsing creature can use it. |

The boat flyers are fully removed (2026-10-05): docking config and code, the ship generators, their exported meshes, the imported
`HUB_ORBITERS` ship meshes and the ship `OrbiterParts` rows. Nothing about them remains outside git history.

## Discoverable entrances — build spec §7.12

| Declaration | Status | Consumer |
|---|---|---|
| `Content/Entrances` | RESERVED | The live entrance system. The owner decided on 2026-12-23 that entrances replace roll-then-enter; it still needs its own spec amendment, and how the alpha enters dungeons is open. Read today by the tests and `WorldBuilder` (`Name`, `Candidates`). |
| `Content/WorldSites` `Region`, `Road`, `ApproachStuds`, `Screen`, `Name` | RESERVED | Same. Position is read by `WorldBuilder` and the entrance-review place, `Yaw` by the entrance-review place. |
| `GameConfig.WorldEntrance` | RESERVED in the live game | Read by `EntranceCore`, its tests and the entrance-review place; `grounds.py` and `build_entrances.py` read the sizes by name. |
