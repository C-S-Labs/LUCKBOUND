# LUCKBOUND

> Roll your fate. Enter the unknown. Become legendary.

A Roblox adventure game in which fate decides what you meet.

- **Live today:** players roll Fate at the Crossroads to get a world, then enter it and explore a map generated for that run.
- **Agreed direction (owner, 2026-12-24), not in the game yet:** one walkable continent. **Only Fate rolls; players do not.** Fate
  rolls a dungeon, it breaks into the land as a timed event, a **breach**, players walk in, and later the land mends.
- **Undecided:** what a player's fate influences instead of a roll, and seven more questions listed in
  [`docs/world/OPEN_WORLD.md`](docs/world/OPEN_WORLD.md).

**Phase 1 is complete and verified in Roblox Studio.** You can walk around the
Crossroads, press ROLL, and watch a destination resolve. The headless suite runs with `./tests/run.sh` and prints its own totals.

**Since then:** you can enter three worlds (Verdant Valley, Ethereal Scape, Sky Citadel), alone or as a party, on a map
generated for that run. Chests, keys and a boss-gated way home work with test loot.

**Next, by the owner's decisions:** player combat, in progress on its own branch, and an **open world** before the 31 January
2027 alpha. The open world is one fixed continent with eight biomes, where dungeons break open as breaches instead of being
reached by a roll. It is being built in its own Studio place and is not in the live game. See [`docs/world/OPEN_WORLD.md`](docs/world/OPEN_WORLD.md).

## Read these first

| Document | What it is |
|---|---|
| [`docs/STATUS.md`](docs/STATUS.md) | **Start here.** Current state, decisions locked in, open items, where to pick up |
| [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) | What to work on next, and why in that order |
| [`docs/world/OPEN_WORLD.md`](docs/world/OPEN_WORLD.md) | **The direction.** The continent, breaches, what is live, agreed and undecided |
| [`docs/world/WORLD_FRAMEWORK.md`](docs/world/WORLD_FRAMEWORK.md) | Biome order, town size, defences and spacing |
| [`docs/PROTOTYPE_BUILD_SPEC.md`](docs/PROTOTYPE_BUILD_SPEC.md) | **Canonical.** Architecture, data schemas, RemoteEvent contract, task list |
| [`docs/TESTING.md`](docs/TESTING.md) | Running the headless suite, and the Studio manual pass |
| [`docs/BLUEPRINT_RECONCILIATION.md`](docs/BLUEPRINT_RECONCILIATION.md) | How the Biome Blueprint merged; 4 items needing sign-off |
| [`docs/WORKLOG.md`](docs/WORKLOG.md) | Session history and handoff points — **read the top entry first** |
| [`docs/MODULAR_MAPS.md`](docs/MODULAR_MAPS.md) | The chunk system: how biome maps assemble from authored pieces |
| [`docs/CHUNK_AUTHORING.md`](docs/CHUNK_AUTHORING.md) | Modelling a chunk: the engine contract, universal to every world |
| [`docs/biomes/`](docs/biomes/) | One design schema per biome — what each world is made of |
| [`assets/README.md`](assets/README.md) | Blender → Roblox asset workflow, and **where every file goes** |
| [`docs/PARTNER_SETUP.md`](docs/PARTNER_SETUP.md) | Testing a world (e.g. Verdant Valley) on your own Studio place |
| [`docs/ART_DIRECTION.md`](docs/ART_DIRECTION.md) | How to describe the look so it becomes code |
| [`docs/TOOLCHAIN_ACCESS.md`](docs/TOOLCHAIN_ACCESS.md) | Rojo, Rokit, Studio MCP, Blender, assets |
| [`docs/ADDENDUM_ASSET_PIPELINE.md`](docs/ADDENDUM_ASSET_PIPELINE.md) | The original asset and map-generation notes. Largely adopted since |
| [`docs/MASTER_DESIGN.md`](docs/MASTER_DESIGN.md) | **The design source of truth** — what the game is, and what is built vs planned |
| [`docs/design/LUCKBOUND_MGD_Original_v0.1.pdf`](docs/design/LUCKBOUND_MGD_Original_v0.1.pdf) | The original vision. **Authoritative on intent** — kept unchanged |
| [`AGENTS.md`](AGENTS.md) | Rules every AI agent on this project must follow |

## Quick start

```bash
./tests/run.sh         # the headless suite, no Studio needed; prints its own count

rokit install          # rojo 7.7.0, stylua, selene
rojo plugin install    # Studio plugin
rojo serve             # then hit Connect in the Rojo plugin inside Studio
```

Enable **Game Settings → Security → Studio Access to API Services** before
playtesting, or DataStores fail silently.

## Two rules that shape everything

**Systems are reusable. Content is data.** Adding a world means adding one file
under `src/shared/Content/Worlds/` and changing no System. If that isn't true,
the schema is wrong — see `AGENTS.md`.

**The roll is true RNG.** *(The live game's player roll. In the agreed direction only Fate rolls; that no player state
changes the odds, decision D-8, stays locked.)* No player state — Fate level, points, playtime, spend —
changes the odds of any world. Fate is a score and unlock stat, never a thumb on
the scale. A scripted 15-roll onboarding shows every new player the ladder up to
Epic, never a Mythic; after that it is honest chance forever.
See build spec §3.3.

## What's built

- [x] Canonical build spec, toolchain guide, art brief, testing guide
- [x] Rojo project; `Core` (Types, Constants, GameConfig, Net, UITheme, Result)
- [x] Pure cores — `FateCore`, `ProgressionCore`, `ProfileSchema`, `EventCore`
- [x] `Util` — `WeightedRandom`, `Schema`, `PortalRig`
- [x] Systems — `Save` (session-locked), `Progression`, `Fate`, `Event`, `HubBuilder`
- [x] Client — `FateRoll`, `GlobalAnnouncements`, `State`/`Proximity`/`HubEffects` controllers
- [x] The Crossroads: the Fate Engine and four districts, authored meshes placed from data
- [x] 15-roll onboarding arc peaking on Epic; true RNG from roll 16 (the live player roll)
- [x] Modular map system — asset manifest, chunk kit, seeded assembler
- [x] Headless test suite + CI
- [x] Expedition entry, parties, and expeditions on their own server
- [x] Three enterable worlds: Verdant Valley (30 pieces), Ethereal Scape (41), Sky Citadel (36)
- [x] Chests, keys and rift doors, with test loot only
- [ ] Emberfall and Astral Reach: in the live roll pool (18% of rolls) with no map yet
- [ ] Open world — continent and first entrances drafted in their own Studio places; not in the live game
- [ ] Breaches — agreed, nothing built
- [ ] Dungeon kits for Hollowfen, Azure Coast, Sunscar and Frostveil — not started
- [ ] Player combat — on its own branch
- [ ] Enemies and bosses in play, items, real loot, Discovery Book — not started (enemy models exist)
- [ ] Autonomous NPCs, roaming enemies, open-world bosses — not started
