# World framework

**Status: PROPOSAL, 2026-12-24. Nothing here is approved or built.** The owner asked for the map to be settled before the towns are
polished, so that "the towns naturally fit in and the detail level is suitable for them". Once approved, this file owns biome order,
town size, defences and spacing. `OPEN_WORLD.md` keeps how things are built.

![Map](images/world_framework.jpg)

## What the owner has said

- Towns take too much of the space they are in, and some areas may need to be bigger.
- "Towns should excel their grandeur based on their biomes intended difficulty."
- Layouts should differ: there is a gate on every path today. A town may have protective walls, or none at all.
- The main kingdoms are the largest.
- Every shop must be open to view, every building needs a purpose, and nothing may clip or look out of place.

## What was measured

Sizes are studs. Walking is 16 studs a second, so 1,000 studs is about a minute.

| Land | Town | Town radius | Buildings | Share of walkable ground | Tallest piece | Land over 2.5 min from the town |
|---|---|---|---|---|---|---|
| Verdant Valley | Wayhaven | 366 | 69 | 3% | 137 | 24% |
| Ethereal Scape | Bellmeadow | 291 | 54 | 3% | 129 | 54% |
| Hollowfen | Reedwick | 361 | not in `plots.json` | 5% | 88 | 50% |
| Azure Coast | Tideharbor | 282 | 56 | 3% | 101 | 40% |
| Sunscar | Saffron Wells | 306 | 56 | 2% | 82 | 63% |
| Emberfall | Cinder Quay | 355 | 60 | 5% | 77 | 54% |
| Stormreach | Highwatch | 354 | 73 | 5% | 153 | 41% |
| Frostveil | Rimeford | 389 | 46 | **11%** | 134 | 13% |

- **The land is not full, it is lopsided.** Outside Frostveil a town covers 2 to 5% of the ground people can walk on. It feels like
  more because each town is one dense cluster and up to two thirds of its biome has no settlement within reach.
- **Only Frostveil is short of room.** 30% of it is walkable, against 46 to 83% elsewhere.
- **Grandeur does not follow difficulty.** Bellmeadow, in the second easiest land, has a taller landmark than Cinder Quay or Saffron Wells.
- **46 of 98 shops are hard to see into** from the game camera, mostly behind their own low awnings (`props/check_shops.py`).

## Proposal

### 1. One journey round a central kingdom

Verdant Valley borders all seven other lands, so Wayhaven becomes the central kingdom and difficulty runs once round it. Powers in bold
are `RecommendedPower` in the game's content already (Sky Citadel's stands for Stormreach); the others fill the gaps.

| Order | Land | Power |
|---|---|---|
| 1 | Verdant Valley | **1** |
| 2 | Ethereal Scape | **3** |
| 3 | Hollowfen | 5 |
| 4 | Azure Coast | 7 |
| 5 | Sunscar | 9 |
| 6 | Emberfall | **12** |
| 7 | Stormreach | **20** |
| 8 | Frostveil | 24 |

The loop closes with the hardest land beside the easiest two. Frostveil's mountains already form that border; its few passes need guards.

### 2. Town size, grandeur and defences

Grandeur grows by height, material, light and landmark more than by number of houses.

| Order | Town | Kind | Radius now → proposed | Landmark height | Layout | Defence |
|---|---|---|---|---|---|---|
| 1 | Wayhaven | **Kingdom** | 366 → 560 | 220 | Rings: palace on the rise, noble ring, market, trades by the wall | Full stone wall, three gatehouses |
| 2 | Bellmeadow | Village | 291 → 240 | 80 | Loose cottages round a green | None. No gates |
| 3 | Reedwick | Village | 361 → 280 | 90 | Boardwalk islands on stilts | Water. One drawbridge |
| 4 | Tideharbor | Town | 282 → 300 | 110 | Terraces stepping down to the harbour | Sea wall on the water side only |
| 5 | Saffron Wells | City | 306 → 380 | 140 | Old walled quarter, open caravan camp outside | Half wall round the old quarter, one great gate |
| 6 | Cinder Quay | City | 355 → 380 | 160 | One long working street from forge to quay | Basalt wall facing the volcano, to turn lava |
| 7 | Highwatch | Fortress | 354 → 400 | 200 | Tiers climbing to a keep | Cliffs, and one gate in the pass |
| 8 | Rimeford | Stronghold | 389 → 340 | 220 | Great halls close round one hearth | Timber palisade, one tusk gate |

### 3. Fill the empty land, do not shrink the full land

- **Six outposts** of five to eight buildings and one keeper, where a biome is emptiest: Ethereal Scape (-3456, -3456), Hollowfen (-5952, -288),
  Azure Coast (-3520, 4704), Sunscar (1696, 5184), Emberfall (4736, 1152), Stormreach (5472, -4800). Land over 2.5 minutes from a
  settlement drops to 0 to 22% in each. Positions are map X, Z and must still be checked against roads and entrances.
- **Frostveil gets more floor:** walkable ground from 30% to about 45%, by widening its valleys. No coastline or border moves.
- **Something every minute on a road:** a landmark, camp, shrine, view or dungeon entrance.

### 4. Detail in bands

| Band | From the town's edge | What belongs there |
|---|---|---|
| Core | inside | Everything detailed. Every building has a named use |
| Outskirts | 0 to 1 radius | Fields, sheds, workings and lone houses of that town's trade, thinning out |
| Road | along roads | Lamps, signs, rest stops, bridges |
| Wild | the rest | Nature first, with one strong shape to walk towards at any time |

### 5. Rules every town must pass

1. Each building has a use written in the town plan: shop, home, craft, guard, faith, storage or landmark. No use, no building.
2. Every shop shows at least 60% of its keeper and goods from the open ground in front of it (`check_shops.py`).
3. No lamp, wall, well or planter within 14 studs in front of a counter.
4. Shop floors stand clear of the ground, and awnings hang above the camera's line to the goods.
5. No gate unless it closes a wall, a cliff or water.
6. `check_world.py` finds nothing floating, buried or in a road.

### 6. A second kingdom (idea, owner undecided)

A kingdom gone dark on its own island off the north coast, where the journey ends: outer wall, inner city, giant palace, and a colder,
future-like style. There is room about 2,700 studs offshore. "The Void" and "Void Cathedral" are already in the dungeon list and could belong there.

Recommendation: reserve the place and show it on the horizon, and build it only after the main continent has been played. A king with
quests needs quests, dialogue and saved progress, none of which exist, and an enemy kingdom needs enemies and bosses, which the build
spec's §7 still excludes.

## Order of work once approved

1. Land pass: Frostveil's valleys, ground for Wayhaven's larger site, outpost sites.
2. Plain block-outs of every wall, gate, landmark and town outline at true size, for the owner to walk.
3. Then towns, one at a time, starting with Wayhaven, each passing section 5.
