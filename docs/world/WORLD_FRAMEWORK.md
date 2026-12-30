# World framework

**Status: direction approved by the owner, 2026-12-24** ("yes, base it on the current dungeon difficulty scope. remember we still need to
account for dungeons in each of the biomes"). The land is built, Wayhaven is modelled, and the other seven towns have first models for the owner to walk
(work in progress, not approved). Section 8 is still only an idea. This file owns biome order, town size, defences and spacing; `OPEN_WORLD.md` keeps how
things are built.

![Map](images/world_framework.jpg)

## What the owner has said

- Towns take too much of the space they are in, and some areas may need to be bigger.
- "Towns should excel their grandeur based on their biomes intended difficulty."
- Layouts should differ: there is a gate on every path today. A town may have protective walls, or none at all.
- The main kingdoms are the largest.
- **Cities are advanced and shaped by abnormality, not medieval.** The world is about abnormality.
- Wayhaven is the main kingdom: a grand citadel, a moat, inner walls round the castle. It must read as a kingdom: layers, a proper path, protection.
- Every shop must be open to view, every building needs a purpose, and nothing may clip or look out of place.

## What was measured

Sizes are studs. Walking is 24 studs a second (`GameConfig.Scale.WalkSpeed`), so 1,000 studs is about 42 seconds.

| Land | Town | Town radius | Buildings | Share of walkable ground | Tallest piece | Land over 2,400 studs (1 min 40 s) from the town |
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

### 1. One journey round a central kingdom, in the order of the dungeons

Verdant Valley borders all seven other lands, so Wayhaven is the central kingdom and difficulty runs once round it. The order comes from
the dungeons that already have a rarity and a `RecommendedPower`. A land's level is where its dungeons start, not a cap.

| Order | Land | Dungeons | Rarity | Power | Where that comes from |
|---|---|---|---|---|---|
| 1 | Verdant Valley | 10 | Common | 1 | Verdant Valley. Ancient Ruins (Uncommon) is its harder one |
| 2 | Ethereal Scape | 5 | Uncommon | 3 | Ethereal Scape |
| 3 | Hollowfen | 5 | Uncommon to Rare | about 7 | none rated: placed between its neighbours |
| 4 | Azure Coast | 6 | Rare | about 10 | Sunken Kingdom is Rare, as Emberfall is |
| 5 | Sunscar | 5 | Rare | about 11 | none rated: between two Rare lands |
| 6 | Emberfall | 11 | Rare | 12 | Emberfall and Inferno |
| 7 | Stormreach | 8 | Epic | 20 | Sky Citadel |
| 8 | Frostveil | 5 | Epic | about 24 | none rated: between Stormreach and the Astral Realm |
| 9 | Astral Realm, by a fracture at N0, E4 or S1 | 11 | Mythic | 30 | Astral Reach and The Void |

"About" marks a proposal. Those numbers are not in the game's content and need the owner's word before anyone writes them there.

The loop closes with the hardest land beside the easiest two. Frostveil's mountains already form that border; its few passes need guards.

### 2. Town size, grandeur and defences

Grandeur grows by height, material, light and landmark more than by number of houses.

| Order | Town | Kind | Radius now → proposed | Landmark height | Layout | Defence |
|---|---|---|---|---|---|---|
| 1 | Wayhaven | **Kingdom** | 366 → 400, and the castle hill | **340** | Seven layers climbing from the plaza to the throne (below) | Barrier of light, dark wall, chasm with a bridge fort, pale wall, white wall |
| 2 | Bellmeadow | Village | 291 → 240 | 95 | Bell-roofed houses loose round a green, under a burst bell | None. No gates |
| 3 | Reedwick | Village | 361 → 280 | 90 | Boardwalk islands on stilts | Water. One drawbridge |
| 4 | Tideharbor | Town | 282 → 300 | 110 | Terraces stepping down to the harbour | Sea wall on the water side only |
| 5 | Saffron Wells | City | 306 → 380 | 140 | Old walled quarter, open caravan camp outside | Half wall round the old quarter, one great gate |
| 6 | Cinder Quay | City | 355 → 380 | 160 | One long working street from forge to quay | Basalt wall facing the volcano, to turn lava |
| 7 | Highwatch | Fortress | 354 → 400 | 200 | Tiers climbing to a keep | Cliffs, and one gate in the pass |
| 8 | Rimeford | Stronghold | 389 → 340 | 220 | Great halls close round one hearth | Palisade of ice and timber, one tusk gate |

**The style: Fate-wrought, not medieval.** The original vision asks for "stylized fantasy + cosmic mystery" and people who bend reality through
Fate. So a town is built by people who live with the abnormal and use it: spires hang in pieces round a crystal core, gold rings float, walls
are light on a low base, bridges switch off, power runs overhead. Each town bends its own land's force, more strongly the harder the land:

| Town | What is abnormal, and what people do with it |
|---|---|
| Wayhaven | Fate itself. Stone that floats, light that is solid, a core that feeds the whole city |
| Bellmeadow | Sound, and what it broke. The greatest bell ever cast burst over the square and its shell still hangs there; tuning forks, horns and organ pipes everywhere; what the note holds does not fall |
| Reedwick | Still water that stands on edge as walls and windows; lanterns lit from below |
| Tideharbor | Tides that stay where they are put: docks at three heights, a ship moored in the air |
| Saffron Wells | Solid mirages and sun engines. Some buildings are only there at the right angle |
| Cinder Quay | Magma run through pipes and caged machines; basalt that grows where it is told |
| Highwatch | Lightning on tap. Pylons, hovering tiers, a keep that hums before each strike |
| Rimeford | Time that has frozen: flames, waves and falling snow held still, one warm hearth moving |

The table is a proposal. Flat colour and simple shapes stay as in `ART_DIRECTION.md`.

**Since 2026-12-28 layers 3 to 7 stand 24 studs higher, on a cliff** (`RAISE` in `castle_hill.py`). Under it runs the Scar, bare ground that stays bare, and one
causeway is the only way up. The castle itself (layers 5 to 8) was laid out anew the same day: "The castle", below.

**X, Y, Z (owner, 2026-12-28: "Let x be the main town/lowest level, y be the second highest level, and z be the highest level").** Town, upper city and
castle stand on one straight line. From the plaza an avenue 68 studs wide, with no house on it, runs to the causeway, through the upper gate and at
the castle's prow, so the way in is seen from the first step.

- **The lower wall goes round everything,** the castle too (`OUTLINE` in `castle_hill.py`; land, plan and streets all read it).
- **A ring road** (`RING_ROAD`) leaves the Scar at both ends and passes behind the castle, under its sheer back. Two rows of lower-town houses and the
  garrison stand along it. Two **field gates** lead out at the castle's sides, for whoever does not want to cross the square.
- **The fields at the castle's sides stay open:** an orchard, a hay meadow, few trees. Room for a fight with the castle over it.
- **The ground under wall and ring road is graded** (`WALL_GROUND`, `RING_GROUND`): a knoll behind the castle was too steep for either.
- **Houses stand in street fronts, never singly** (owner: placement and foundations looked "very random … the blacksmith is sitting alone in the very
  front"). Rows curve round the plaza, along the Scar and round the castle's back, joined house to house, with an alley about every 185 studs and
  corners where the lanes cross. Shops and the inn face the square; the smith and the other trades back onto them (`street()` in
  `tools/build_world_plan.py`).
- **A street is flat from side to side** (owner: "Ensure that the pathways and walkable areas in the towns are flattened"). It may only climb along its
  length. `continent/street_level.py` works out one level for every street, below every floor along it; `build_land.py` cuts the land to it and the paving
  is laid on it, right up to the walls and kerbs.
- **One stepped foundation carries up to four houses** (`base` and `block` in `wayhaven.json`, `foundations()` in `props/townhouse.py`). It steps where the
  street rises 3 studs. The land is cut to each floor (`terraces()` in `build_land.py`), so no house sinks into a slope and most doors are a step or
  two up. The plan is made on the uncut land: `build_land.py --uncut`, then the plan, then `build_land.py`.
- **Touched ground (decided: it stays, owner 2026-12-29):** inside the wall soil is dark like the stone, and grass turns from green in the town to slate and
  deep violet at the moat, with sharp dark blades in drifts, low violet turf and dusk-coloured trees. Nothing outside the wall changes. `touched()` and `touch()` in `castle_hill.py`;
  to drop the violet but keep the dark soil, take the first `col =` line out of `touch()` and set `TOUCHED = False` in `props/city_wayhaven_outside.py`.
- **The called stones** (owner: the stones outside the wall "should look intentional, almost as if … something … conjured something there"). One ring, one
  distance from the wall, all bent the same way, taller towards every gate. On some the head has not come down again and a light shows in the gap.

**The layered city (owner agreed 2026-12-24, walked it the same day: "Yes, keep it").** All of it is modelled
(`props/city_wayhaven*.py`). The owner on the outline before it: "just a town encompassed by a wall
with another wall into the castle. it has no layers. it doesnt read as a kingdom. it needs a proper path and protection for the castle." So the
castle moved to the empty hill southeast of the plaza, middle (-60, 1300), and the land is cut for it: `continent/castle_hill.py` holds every
level, radius and angle, and both the land and the outline read them from there.

![Layers](images/wayhaven_layers.jpg)

| Layer | Height | What it is | Its protection |
|---|---|---|---|
| 1 Lower city | 260 | Plaza, market, trades and homes in joined rows; more of them behind the castle | A barrier of light on a low wall round the whole city, a gate for each of 5 roads and two field gates |
| 2 Upper city | 286 to 324 | Guilds, nobles, council | A pale wall on a dark foot along the cliff, one gate |
| 3 Parade ground | 289 | Open on purpose | Nowhere to hide |
| 4 Bridge fort | 320 | Its own rock in the chasm, with a turn inside | Two bridges of light that can switch off |
| 5 First level | 336 | Armoury, barracks, wardens, mounts | The outer wall, low, on the castle rock over a chasm with water |
| 6 Second level | 380 | Smith, training yard | A 44-stud wall; its gate faces left, at the head of a ramp |
| 7 Third level | 424 | Fate shrine, royal and guest rooms, stores, gardens | Another 44 studs; its gate faces right. Behind, a sheer drop |
| 8 Court and citadel | 468 | An open court on top of the prow, then the great hall, throne and spire | One broad stair, then a bridge over a cut |

**The castle (owner, 2026-12-28: "the overall layout of the castle. Look at the capital in GOT … LOTR also does"; layout, not style).** All numbers are
in `castle_hill.py`; its walls, gates, prow and ramps are `props/city_wayhaven_tiers.py`.

- **Stacked, not nested.** Each level is held up by a wall and shows over the one before, so all of it can be seen from the plaza. The upper city's
  wall is a third lower than it was for the same reason.
- **The prow,** a blade of rock, splits the front. The way up runs the whole front once for every level and goes through the prow in a tunnel twice.
- **Whoever climbs is under someone else's wall all the way,** and the three gates face front, left and right.
- **Faster, riskier ways:** the alley (a steep stair without a rail behind the barracks, level 1 to 2; it skips both tunnels and the first ramp), the
  broken buttresses (eight jumps of 4.9 studs, level 2 to 3), the narrow stair on the court's far side, and gaps in every parapet to drop through.
- **The way in, walked by a real character in Studio at 24 studs a second:** plaza to throne 81 seconds by the main road, 50 of them from the castle's
  gate. From that gate by the alley, 33. From the head of the first ramp, 34 by road or 27 by the broken buttresses and the narrow stair. Going
  down, a leap from the court lands on the second level (88 studs) or the third (44); there is no fall damage yet, so a leap costs nothing.
- **Two light lifts** join the bare ground outside and the second level for people who come often. In the real game they should open only after a
  first visit on foot (proposal).
- **The chasm:** two stairs lead out of the water on its outer side. Its castle side cannot be climbed. Its outer bank can in places, and
  that lets someone into the upper city past the gate: the real mesh needs a sheer edge there.
- **Size:** about 1,130,000 square studs inside the lower wall. 223 buildings outside the castle, beds for 774 and work for 116, before the castle's own.
- **From research:** in a concentric castle the outer wall is lower than the inner, so it can be defended from it; Himeji's way in winds through gates
  that do not open straight on; Krak des Chevaliers has a turning entrance ramp.
- **Still open:** dungeon spot V2 is about 195 studs from the chasm and 60 or more from the new wall, nearer than the 250 aimed for, so V3 is the better one to use. The upper city's
  far side is thin because the hill is steep there.

**Castles can be entered (owner).** This is a modelling rule, not an extra: every castle, keep and landmark is built with its rooms, doors,
stairs and floors from the first mesh. Walls, roofs, doors and furniture are separate pieces, so a roof can fade and a room can change.
Rooms leave the camera space: at least 16 studs to the ceiling and 24 across in any room a player fights or talks in. The outlines
already have doorways and rooms to walk through.

### 3. Fill the empty land, do not shrink the full land

- **Six outposts** of seven buildings, two of them shops, on level ground where a biome is emptiest: Ethereal Scape (-4832, -4576), Hollowfen
  (-5088, -1152), Azure Coast (-3296, 4768), Sunscar (1728, 4064), Emberfall (6336, -256), Stormreach (5472, -4800). Land over 2,400
  studs from a settlement drops from 40 to 63% down to 0 to 15% in each. None is on a road yet: each needs a track.
- **Frostveil has more floor (built):** its northern mountains stand up to 650 studs further back and one round hill is lowered.
  Walkable ground went from 30% to 39%, short of the 45% first aimed for. No coastline or border moved.
- **Something every minute on a road:** a landmark, camp, shrine, view or dungeon entrance.

### 4. Dungeons in every biome

- **One spot, several possible dungeons (owner).** Each spot has a list of dungeons it can lead to. One at a time per spot.
- **Dungeons are events (owner, 2026-12-24).** Fate rolls one, it breaks into the land at a spot that can hold it, stays open for a set time,
  then the world mends. Rules, proposals and open questions: `OPEN_WORLD.md`, "Dungeon breaches".
- **The lists today:** 35 of the 57 land spots have 3 to 7 choices, 8 have one and 14 have none yet.
- **Every land spot has ground for any dungeon on its list (built).** `continent/grounds.py` levels a full passage footprint at all 57.
  Before, 14 failed the terrain screen; now none does. 43 face as surveyed and 14 are turned a quarter, so their last stretch of trail must bend. This is room for an entrance, not approval of a location.
- **At least three choices a spot (proposal).** Three spots are for The Unknown alone and one for the Astral Realm. Four Azure Coast spots (C0, C1, C2, C4) have only one, because four of its six dungeons are listed for
  the lake alone. All six already have a coastal way in, so the lists can widen: a change to `connections.csv` for the owner to approve.
- **Room round a mouth:** no town building within 24 studs of a passage, and spots lie about 250 studs or more outside a town.
- **Not built:** breaches (rolling, placing, effects, mend) and the lake entrances.

### 5. Room for people

The owner wants an autonomous NPC system later: people who live, work and move about on their own. It is **not started** and needs its own
spec amendment. Towns are planned for it now, because this is what is expensive to add afterwards.

| Towns provide | Rule |
|---|---|
| Homes and work | Every building has a use, workers and beds. A town has at least as many beds as jobs (`BEDS`, `WORKERS` in `build_world_plan.py`) |
| Ways in | Each door is at least 8 studs wide and 12 high, opens on free ground and can be reached from a road |
| Ways through | Streets keep 14 clear studs and lanes 8, with no dead end behind a counter |
| Places to be | Each town has a gathering place and at least one inn. Work, sleep, sit, talk and watch places are named attachments on the meshes, like the stock slots today |
| Interiors | Castles, inns, shrines and shops are modelled inside. Homes may keep a closed door that people come and go by |
| Finding the way | Roads, streets and doors are kept as data, so people can walk a graph and not search the whole world. The server has ground only near players today (`WorldFloor`); far-off people need none if only their place on the graph is kept |

Beds and jobs in the outlines: Wayhaven 506 and 133, Bellmeadow 74 and 16, Reedwick 86 and 27, Tideharbor 108 and 29, Saffron Wells 142 and
55, Cinder Quay 124 and 77, Highwatch 172 and 96, Rimeford 108 and 55. These are places, not a promise of that many people at once: how
many a phone can show is a test for the NPC work.

### 6. Detail in bands

| Band | From the town's edge | What belongs there |
|---|---|---|
| Core | inside | Everything detailed. Every building has a named use |
| Outskirts | 0 to 1 radius | Fields, sheds, workings and lone houses of that town's trade, thinning out |
| Road | along roads | Lamps, signs, rest stops, bridges |
| Wild | the rest | Nature first, with one strong shape to walk towards at any time |

### 7. Rules every town must pass

1. Each building has a use written in the town plan: shop, home, craft, guard, faith, storage, inn or landmark. No use, no building.
2. Every shop shows at least 60% of its keeper and goods from the open ground in front of it (`check_shops.py`).
3. No lamp, wall, well or planter within 14 studs in front of a counter.
4. Shop floors stand clear of the ground, and awnings hang above the camera's line to the goods.
5. No gate unless it closes a wall, a cliff or water.
6. `check_world.py` finds nothing floating, buried or in a road.

### 8. A second kingdom (idea, owner undecided)

A kingdom gone dark on its own island off the north coast, where the journey ends: outer wall, inner city, giant palace, and a colder
style that has gone further than Wayhaven, abnormality used without care. There is room about 2,700 studs offshore. "The Void" and "Void Cathedral" are already in the dungeon list and could belong there.

Recommendation: reserve the place and show it on the horizon, and build it only after the main continent has been played. A king with
quests needs quests, dialogue and saved progress, none of which exist, and an enemy kingdom needs enemies and bosses, which the build
spec's §7 still excludes.

### 9. A hostile city and a dead city (ideas, owner 2026-12-29: "lets just keep it in the notes")

Nothing is designed, placed or scheduled. Both would stand on the main island, joined to the land as it is, and are apart from the second kingdom in §8.

- **A hostile city:** a city that is an enemy, for players to raid and not to shop in.
- **The remnants of a city,** with a biome of its own: undead and otherworldly events have their home there.

The hard part is the land: each needs ground of its own beside the biomes there now, so the map outside the towns would change. That waits for the owner.

## Order of work

1. ~~Land pass~~ built: `continent/grounds.py`.
2. ~~Plain outlines at true size~~ built: `tools/build_world_plan.py`, shown in the review place. `/plan off` brings back today's towns.
3. The owner walks them and changes what is wrong. Wayhaven is approved; seven to go. First models of those seven were made ahead of the walk.
4. Then towns, one at a time, starting with Wayhaven, each passing section 7.
