# LUCKBOUND — Master design

**The single design-level source of truth.** What the game is, how its parts
relate, and what is built versus planned.

> **Why this is markdown and not a PDF.** This replaces
> `LUCKBOUND_Master_Spec_v0.2.pdf`, a seven-page binary snapshot generated
> after Phase 1. It could not be diffed, could not be reviewed in a pull
> request, and drifted the moment anything shipped — a second source of truth
> competing with the living docs, which is exactly what AGENTS.md rule 1
> exists to prevent. The v0.1 PDF (`docs/design/`) stays: it is the
> owner's original vision and remains **authoritative on intent**. Where this
> document and v0.1 disagree about what the game is *for*, v0.1 wins.
> **One exception:** the owner's later decision that only Fate rolls, players do not (2026-12-24), is newer than v0.1 and holds.

| Layer | Document |
|---|---|
| **Intent** | `design/LUCKBOUND_MGD_Original_v0.1.pdf` — the original vision |
| **Design** | **this file** |
| **Architecture** | `PROTOTYPE_BUILD_SPEC.md` — canonical, schemas and remotes |
| **Order of work** | `DEVELOPMENT_PLAN.md` |
| **Current state** | `STATUS.md`, then `WORKLOG.md`'s top entry |
| **Open world** | `world/OPEN_WORLD.md` (how it is built, what is decided) and `world/WORLD_FRAMEWORK.md` (order, towns, defences) |

---

## 1. The game

> **Roll your fate. Enter the unknown. Become legendary.**

The game is between two shapes. `world/OPEN_WORLD.md` ("Live, agreed, undecided") is the authority on which is which.

| | |
|---|---|
| **Live today** | Players roll at the Crossroads for a world, then enter it |
| **Agreed direction** (owner, 2026-12-23 and 2026-12-24) | A walkable continent where **only Fate rolls**. Dungeons break into the land as timed events, **breaches**, and players walk in. Comes before the 31 January 2027 alpha |
| **Undecided** | What a player's fate influences instead of a roll, how the alpha enters dungeons, where players start, one shared run or one per party, and the rest of Q1 to Q8 there |

### The agreed loop (not built)

```
WALK THE CONTINENT → Fate rolls a dungeon → a sign, then the breach breaks into the land
   → walk in while it is open → a generated map → walk back out
   → the breach ends and the land mends
```

Each dungeon is still generated, so §4 below holds for both shapes. What a run pays, and whether a timer still ends it, are
not decided.

### The loop (live game today)

You stand at the Crossroads and roll. The roll gives you a world, weighted by
rarity — Common to Mythic. You enter it, explore a map you have never seen in
that exact arrangement, and get out before the timer. Then you roll again.

**The differentiating mechanic of the live game is the roll**, not the combat. The owner's own
verdict on the prototype was *"these rolls alone were fun"*, with no combat, no
loot and grey blockout. Everything else in it exists to give the roll somewhere to
lead. **That verdict was about players rolling.** Whether Fate's rolls hold the same pull is untested.

```
CROSSROADS → ROLL → react to what Fate gave you → ENTER
   → a generated map, seeded from the roll
   → find things, survive things, reach the arena
   → return before the timer → rewards → ROLL AGAIN
```

---

## 2. Fate

Fate is the identity of the game and it reaches further than a loot table.

**In the agreed direction, Fate is the one that rolls.** It decides which dungeon breaks open and where; "Fate now determines a
player's encounters through the world" (owner, 2026-12-24). Players do not roll. **Undecided:** what a player's own fate influences
instead, and what becomes of Fate levels, the Fate Engine and the roll screens (`world/OPEN_WORLD.md`, Q1 and Q2).

**The live roll is true RNG.** `FateInfluencesOdds` is false and the ladder that
would let a player's profile bend world odds is dormant behind it. A roll that
can be bought is not a roll. That no player state changes the odds (D-8) is settled for either shape — see `STATUS.md` §3.

Where Fate *does* reach:

| | |
|---|---|
| **Which world** | live today: the player's roll, weighted by rarity, true RNG. Agreed: which dungeon Fate opens as a breach |
| **What a room becomes** | Fate may override ordinary scenario weighting and pick from the rare band — build spec §7.3 |
| **World modifiers** | a world re-tinted and re-ruled (`NIGHT`, and per-world overrides) |
| **Live events** | server-wide, scoped and precedence-ordered — `EVENTS.md` |
| **Scarcity** | some things only ever exist ten times, ledger-backed |

The target feeling, from the *Procedural Biome Design Brief*:

> **"I know this place. I don't know what is going to happen here."**

---

## 3. Worlds

### The live game today

Five rollable worlds in Phase 1. Weights sum to 10000 so they read as
percentages.

| World | Rarity | Phase 1 | Map | State |
|---|---|---|---|---|
| **Verdant Valley** | Common | 60% | chunk kit | 30 pieces, enterable |
| **Ethereal Scape** | Uncommon | 15% | chunk kit | 41 pieces, enterable |
| **Emberfall** | Rare | 15% | — | designed; art sources exist, no kit registered in the game |
| **Sky Citadel** | Epic | 7% | chunk kit | 36 pieces, enterable |
| **Astral Reach** | Mythic | 3% | — | designed in full, not built |

**18% of honest rolls land on a world with no map** (Emberfall 15%, Astral Reach 3%). `DEVELOPMENT_PLAN.md` §3 owns the
plan for it.

Each world's design lives in `biomes/<WORLD>.md`. Each world is *data* — adding
one is a file under `Content/Worlds/` and changes no System.

### The open world (decided, not in the live game)

- **One fixed continent, eight surface biomes.** Verdant Valley, Ethereal Scape, Hollowfen, Azure Coast, Sunscar,
  Emberfall, Stormreach and Frostveil, in order of difficulty. The order follows the dungeons' existing difficulty.
- **Wayhaven, in Verdant Valley, is the main kingdom** and the largest town: seven layers climbing from the plaza to a grand citadel.
  Cities are advanced and abnormal, never plain medieval, and castles can be entered (`ART_DIRECTION.md`).
- **Breaches:** a dungeon is an event. Fate rolls it, it breaks into the land at one of the spots that can hold it, stays
  open for a set time, and then the world restores itself. One per spot at a time (`world/OPEN_WORLD.md`).
  **Only Fate rolls; players do not.**
- **The Astral Realm** is its own biome, reached through a fracture on the surface. Astral Reach is an optional dungeon
  inside it. **Sky Citadel** is Stormreach's dungeon and keeps its mountain ascent. **Undecided:** whether the fracture and the
  citadel's gate are always there or open only by event.
- **Missing kits:** the catalogue lists 68 dungeons. Only Verdant Valley, Ethereal Scape and Sky Citadel have a kit in
  the game. Hollowfen, Azure Coast, Sunscar and Frostveil have no dungeon kit and no schema.
- **Not started:** breaches, an autonomous NPC system, roaming enemies and open-world bosses.
- **Open:** power levels for Hollowfen, Azure Coast, Sunscar and Frostveil; whether a breach is one shared
  run or one per party; a king who gives quests and more RPG direction; a dark kingdom on a second island.

### Two routes to a map

A world declares exactly one; declaring both is a boot error.

| | Chunk kit | Prebuilt map |
|---|---|---|
| Built by | `ChunkCore` + `ChunkLoader` | `PrebuiltLoader` |
| Every run | different layout from the seed | identical |
| Art must be | modular — matching rims, gaps, heights | anything at all |

Neither is better. A kit buys variety and charges modularity for it. **No world uses the prebuilt route today:**
Ethereal Scape did until it became a kit on 2026-09-26. The loader is still supported.
`MODULAR_MAPS.md` has the full argument.

---

## 4. Procedural generation

The core design bet, and the part the *Procedural Biome Design Brief* sharpened:

> **Author a small library of strong physical chunks, then create run-to-run
> variety by independently changing what happens inside them.**

Model count is not content count. Six layers, each reading only the one before:

```
RUN SEED
  → CHUNK SELECTION        ✅ ChunkCore
  → CONNECTION VALIDATION  ✅ ChunkCore
  → SCENARIO SELECTION     ✅ ScenarioCore      build spec §7.3, wired into
                                              ExpeditionSystem 2026-09-23
  → ENCOUNTER CONFIG       ⬜ needs combat
  → REWARD CONFIG          ⬜ needs items
  → FATE EVENTS            🟡 scenario-level only
```

**The seams are lists of plain numbers and ids**, so every layer above is
generated and asserted in CI without Roblox running.

### Chunks

A world's kit was first planned as 12–16 distinct kinds of place; the three live kits hold 30, 36 and 41 pieces.
Pieces join only at declared
sockets, and only where socket `Kind` matches — a per-world vocabulary that is
the level-design grammar rather than a technical detail. The Kind the arena
accepts is automatically reserved, so the approach to a boss is always
deliberate.

> **A Kind offered by exactly one piece is a gate AND a sameness.** Verdant
> Valley learned this: one `WIDE` provider meant the same room preceded the
> boss on every seed. Several providers keep the gate and lose the rut; the
> current kit has six.

### Scenarios

A chunk declares `Supports` — what can happen there. Compatibility is
deliberate, not universal. The generator intersects that with
`Content/Scenarios` and assigns one per room, with:

- **structured pacing** — ordinary is the backbone, rare unlocks later in a run
- **anti-repetition** — never the same scenario twice running, and recent
  *(chunk, scenario) pairs* damped, because a place reappearing is fine when
  something different happens in it
- **Fate intervention** — rare, and able to ignore the weighting entirely

Measured on the first 11-piece Verdant Valley kit (2026-09-22): **50 distinct chunk/scenario rooms.** Not measured again
for the current kits.

### What is not built

Enemy population, reward configuration and pathfinding validation. `EnemyTags`
are declared per piece and nothing reads them — the design recorded ahead of
the system that will.

---

## 5. Systems

**Prime directive: systems are reusable, content is data.** A System contains
behaviour and no content. Adding a world, enemy, item or scenario means editing
one file under `Content/` and changing no System. If content seems to need a
System change, the schema is wrong.

| Built | State |
|---|---|
| Player roll, Fate levels, onboarding arc | solid; live today. Players do not roll in the agreed direction; what stays of these is undecided (`world/OPEN_WORLD.md`, Q2) |
| Saves, migrations, the scarcity ledger | solid |
| The Crossroads hub, authored and walkable | solid |
| Player UI, travel, codes, settings | solid |
| Movement — sprint, jump, roll, backstep, air dash, lock-on | solid |
| Live events, scoped and precedence-ordered | solid |
| Expedition entry, seeded maps, a way home | walkable |
| Scenario selection | wired into the expedition flow |
| Parties, expeditions on their own server | built; unwalked (TESTING O/P) |
| Chunk kits: Verdant Valley (30), Ethereal Scape (41), Sky Citadel (36), with ambience and props | uploaded and enterable |
| Loot test fixtures: chests, keys, the Sky Citadel vault | built (build spec §7.5) |
| Rift arrival and exit, with a boss-gated way home | built (build spec §7.8) |
| The continent: land, eight towns, landmarks, bridges, planting | built in its own Studio place; not in the live game |
| Walk-through dungeon entrances | first draft, three Verdant sites, own Studio place (build spec §7.12) |
| Enemy art pipeline + all 16 Sky Citadel enemies (models, rigs, first actions) | built in Blender, not spawned in game (`ENEMY_FRAMEWORK.md`) |
| Boss preview in Studio + the Aether Lance's live lightning / charge switch | `/showboss`, `/bossphase` (debug) |

| Not built | Needed for |
|---|---|
| Combat: enemy AI, damage, bosses in play (the art exists) | launch, not the first playtest |
| Items, inventory, real loot | launch |
| Player combat | the next major system (owner, 2026-09-30); in progress on its own branch, not on `main` |
| Breaches (Fate's roll, placing, effects, mend), NPCs, roaming enemies, open-world bosses | the open world |
| Discoveries — findable things | **the first playtest** |
| Sound (beyond movement), tutorial | the first playtest |
| Fate Tree, Rebirth, shop, event rifts | launch. The Fate Tree's roll branch and event rifts wait on the owner (`world/OPEN_WORLD.md`, Q2 and Q8) |

---

## 6. Phases

**Phase 1 is complete.** Its deliberate exclusions are build spec §7, and they
hold except where an amendment records otherwise:

- **§7.1** opened expedition entry — arrive, walk a generated map, come back.
- **§7.2** opened parties, and expeditions as their own server.
- **§7.3** opened the scenario layer — decide and record what a room is; spawn
  nothing.
- **§7.13** records that Fate rolls the world and players do not. It opens nothing; the live roll stays until later
  amendments replace it.
- **Other amendments** (§7.4 onward, among them loot, map generation, rifts and the entrance prototype) are listed in
  that index.

Amendment numbers are claimed in the index at the head of §7, in the same
change. Two branches once claimed §7.2 simultaneously.

All were owner-directed and written down rather than done quietly. That is the
process: **an exclusion is lifted by an amendment in the spec, in the same
change that lifts it.**

### Next, in order

`DEVELOPMENT_PLAN.md` is authoritative. Owner decisions since it was written: player combat is the next major system
(2026-09-30), and open-world work comes before the alpha (2026-12-23). The original short version still describes the
playtest it aims at: close the loop
*without* combat — something to find in a world, maps for every rollable world,
sound, a tutorial — and playtest the roll, because that is the premise that has
never been stress-tested by anyone who did not build it. **That premise was the player's roll.** What the first playtest
should test once only Fate rolls has not been decided.

---

## 7. The rules that protect this

Full list in `AGENTS.md`. The three that have actually saved the project:

1. **Never create a second version of a module.** CI greps for `_v2`, `_final`,
   `_old` and fails the build.
2. **Assert relationships, not literals.** `Plaza.Diameter == 1150` was true
   the whole time the plaza was a wall. Four chunk tests named `VV_GROVE` and
   broke when the kit improved, while the properties they meant were untouched.
3. **Specify the seam, not the piece.** A brief that specified piece size, edge
   treatment and a 13-item checklist produced a kit built to the document
   rather than to the world. Art briefs state what must be true for the piece
   to work, and leave the rest to the artist.
