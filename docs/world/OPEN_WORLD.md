# Open world and dungeon entrances

Owns the fixed continent, the Astral Realm, and how every biome connects to its procedural dungeons. Architecture is
build spec §7.12. Biome order, town size, defences and spacing: `WORLD_FRAMEWORK.md` (a proposal, not approved). Per-placement state is `ENTRANCE_TRACKER.csv` (204 rows, generated).

**Source:** the owner's handoff of 2026-12-23, `Connections.zip` and `Luckbound-08.zip` (World Study 08). The parts the
game needs are in `assets/source/world/entrances/`. The Blender study itself (28 MB, not committed) stays in the
owner's `Luckbound-08.zip`. Where the two disagree, **`connections.csv` wins**: study 08 still carries the old Verdant
millrace text, which the cliff path supersedes.

## Settled by the owner

- **Whole scope:** eight surface biomes, the inland sea, towns and shops, roaming enemies, boss and future raid space,
  materials, and motion that scales to mobile. Verdant Valley is the first test case, not the deliverable.
- The continent is **fixed**. Discoverable entrances replace the roll-and-fade entry concept.
- The **Astral Realm** is its own explorable biome, reached through a surface fracture (N0, E4 or S1). **Astral Reach**
  is an optional dungeon reachable only from inside it. Never tie access to a boss kill.
- **Sky Citadel** keeps its mountain ascent, fortress redesign and Winged Sentinel.
- A marker is not an approval. Only `approved = yes` in the tracker is.

## Open, owner decides

- Whether the floating Crossroads becomes a separate preparation lobby. **No server split is approved.**
- Whether this work lands before or after the 31 January 2027 alpha, which is built on roll-then-enter. Until that is
  answered the live game is untouched: everything here runs in its own place.
- V2 is a poor Verdant site (below). V3 is the proposed replacement.

## How an entrance works

1. The trail narrows into a **passage**: mouth, first bend, cross leg, second bend, exit.
2. The same passage is built twice, on the continent and at the head of the dungeon.
3. Halfway along the cross leg, where both ends are hidden, the client slides the player from one copy to the other in
   one frame. Both copies face the same way, so sun, camera and speed do not change.
4. The dungeon is generated as the party approaches, and replaced after everyone has left. Walking back out works the
   same way in reverse, from the same surface site.

The passage replaces the kit's ENTRY piece, whose only mouth faces into the dungeon. Chunks turn only in quarter turns
and 29 of the 60 sites do not face one, so the first leg takes up the difference.

`EntranceCore.openSightlines` proves nothing outside is visible from the seam, for all 60 facings, with the camera
held to 20 studs inside the passage.

## Terrain screen, 57 land sites

One walk-through passage (about 130 by 150 studs) tested against the study's real ground. It is a filter, not a fit test:
trees, buildings and the other passage types are not in it.

| Result | Sites | Meaning |
|---|---|---|
| FITS | 17 | V3 V4 V6 · E0 · F1 F5 · S2 S4 S6 · M0 M5 · D6 · C2 C3 · H3 H4 · N0 |
| SHAPE | 18 | V0 V1 V5 · E1 E3 E6 · F3 F4 F6 · S1 · M2 · D1 D2 D4 · C0 C5 · H1 H2. Needs support or a cut |
| TURN | 8 | F0 F2 · S0 S3 · M1 · D5 · H5 H6. Fails as surveyed, works turned left or right |
| MOVE | 14 | V2 · E2 E4 E5 · S5 · M3 M4 M6 · D0 D3 · C1 C4 C6 · H0. Fails all three ways |

No land dungeon loses all three of its candidates. E4 also serves the Astral fracture, which needs its own test.

## Transition families

| Family | Entries | Prototype |
|---|---|---|
| WALK | 28 | **drafted**, Verdant cliff path |
| STAIR | 14 | geometry and tests only (`EntranceCore.passage` with `Rise`); not yet seen in Studio |
| RIDE | 8 | not started: lifts, gondolas, trams, punts. The seam sits inside the closed shaft |
| FOLD | 12 | not started: Astral openings and The Unknown. Needs a visual study, not just an occluder |
| WATER | 6 | not started: Azure Coast, by skiff, bell or swim. No swimming or boats exist yet |

The family is this project's reading of each written approach and may be changed in `tools/build_entrances.py`.

## Testing it

```
rojo build entrance-review.project.json -o entrance-review.rbxl
```

Open the file and press Play. Follow the trail into the rocks. The sign at each start goes to the next site
(V0, V1, V3). Checklist: `docs/TESTING.md`, Test EW1.

## The continent

Isolated in its own Studio place; the live game does not load it. `tools/build_world.py` packs the survey, then
`rojo build world-review.project.json -o world-review.rbxl`. Open the file and, in Edit mode, run
`require(game.ServerStorage.WorldBuilder).run()` in the command bar (about 5 minutes), then save. A later Rojo build
replaces the built map. In Play: `/go <place>`, `/fast`, `/walk`.

### How the land is made

The owner chose mesh land on 2026-12-23: **"Build it, don't upload"**. Nothing below has been uploaded to Roblox.

| Piece | Source | Notes |
|---|---|---|
| Land | `assets/source/world/continent/build_land.py`, `land_tools.py`, one file per biome in `biomes/` | 188 tiles of 1,024 studs, flat shaded, one colour per face, each under 10,000 triangles |
| Towns, landmarks, bridges, docks, roadside | `assets/source/world/props/<set>.py`, shared builder `prop_tools.py` | stand on the finished land, found for them at build time |
| Trees, rocks, plants, grass clumps | `cover_<biome>.py`, shared scatter `cover_tools.py` | avoid roads, towns, landmarks, entrance sites and their paths |
| Unseen floor | `tools/studio/world/WorldFloor.luau`, from the same triangles kept in `ReplicatedStorage.WorldLand` | two unseen wedges under every land triangle within 128 studs of each player, laid as they move and reused. Run by `WorldGround.client.luau` for the player and `WorldReview.server.luau` for the server |
| Shapes on the player's side | `WorldModels.client.luau`, shared mesh code `WorldMesh.luau` | builds each model again in play from the packed shapes kept in `ReplicatedStorage`, nearest first: about 5 seconds for what is near, 20 for the rest |
| Sea and seabed | Roblox terrain, same script | water only |
| Motion, effects, grass | `WorldProps.client.luau`, `WorldGrass.client.luau` in the same folder | grass is spread round each player, never placed; `/props off` and `/grass off` switch them off |

- **Why not terrain alone:** past about 1,000 studs Roblox simplifies it into smooth blobs, and it cannot be flat shaded
  as `ART_DIRECTION` requires.
- **Mesh content saved in a place does not reliably draw in play** (2026-12-24). Edit mode shows everything, but a player got only
  the first few hundred shapes; the rest waited in `ContentProvider.RequestQueueSize` for ever and left shadows with no buildings.
  Streaming off, sending slowly and freeing memory did not help. Baking the same shapes on the player's side does. Studio allows a
  player eight unfinished `EditableMesh`es at once, so bake each one (`CreateDataModelContentAsync`), then destroy it. **Uploaded meshes
  should not need any of this**: `WorldModels` and the packed shapes go when the meshes are uploaded.
- **The floor is wedges, not meshes,** for the same reason: it was 30,000 unseen mesh patches. Anything that needs the ground should ask
  `WorldFloor.height(x, z)` rather than cast a ray: only the ground near players exists as parts.
- **Collision that fills in.** Studio closes long curved or tilted shapes. Railings are therefore not solid; `guard()` in
  `bridges.py` lists plain walls that the builder lays along each deck. Run `WorldBuilder.strays()` in Edit mode before `run()`
  to list solid models whose collision blocks open space. It overstates flat paving and rays that start inside a wall.
- **What must not move:** roads, towns, landmarks and entrance sites keep their surveyed height (`freedom()` in
  `tools/build_world.py`). Rimeford is the exception: its ground is up to 17 studs off the survey 70 studs out.
- **Walkable ground is kept gentle** (owner, 2026-12-23): where the survey is gentle, `shape()` irons out bumps under about
  200 studs and lowers small relief. Tall things (mesas, standing stones, walls) and steep country keep their shape.
- **Order matters.** After any land change: `plots.py`, land, then towns, landmarks, bridges, docks and roadside, then
  the eight `cover_*` sets. **`python tools/export_world.py`** does all of it in order (about ten minutes); name steps to run only
  those. The exports and the `.blend` files are not in git, so a fresh checkout starts with this command.
- Models stand on the exported land mesh, not on the formula behind it, so nothing floats over a facet.
- **Terrain Editor:** last touch-ups only. A rebuild erases hand edits.

### Buildings on slopes

Owner, 2026-12-23: buildings need "a natural way of fitting into the terrain". `props/plots.py` measures the ground under each
building and writes `continent/plots.json`: footprint and level, half cut into the hill and half filled, nearer the road's
height beside a road. `build_land.py` then levels the ground 6 studs past the walls, banks it up slightly against them, slopes it
away at about 25 degrees and colours a worn collar round the base. Models show 0.5 to 2.5 studs of local footing, with steps,
stones and drifts to break the edge. In towns every large solid piece gets a plot; `mesh(seat="plot")` or `seat="free"`
overrides that. Order: export the town, run `plots.py`, rebuild the land, export the town again.

### Towns and shops

Owner, 2026-12-23: towns "should be much larger", every item detailed; shops "interactive and interchangeable"; the map "more
aggressive and action-minigame like" without giving up anything already decided.

- `props/town_plan.py` plans streets and building lots round each town's hand-made middle and writes `continent/towns.json`.
  `build_land.py` carries those streets; `prop_tools.lots("<town>")` gives a town script its lots. Run it only on purpose: it
  moves every lot. Bellmeadow, Cinder Quay, Saffron Wells and Tideharbor were surveyed on ridges too narrow to grow, so
  `widen()` broadens their hilltops into cliff-edged shelves. Their middles and roads keep their surveyed height.
- A shop is an assembly of separate meshes. `prop_tools.show()` marks each spot where goods, a keeper or a customer goes, with a
  plain stand-in for the goods. The spots are `slots` in the set's `placements.json`. In Studio each is an Attachment tagged
  `DisplaySpot` and each stand-in is tagged `StandIn`; nothing in the game reads them yet.
- **No event spots.** "Action-minigame like" is about style only. Rings, climbs and runs were built in every biome and taken out
  again the same day (owner, 2026-12-23: climbs and runs "out of scope", no "sanctioned boss rings"). Enemies and bosses belong
  in the open country, not in marked arenas.
- `props/check_world.py` checks the finished map: floating, overhanging, swallowed and in-road pieces, plants inside buildings,
  and spikes in the land. `props/check_shops.py` lists shops a player cannot see into and what is in the way. It says nothing useful unless land and props come from the same build. A mesh meant to hang, fly or
  stand on something else is named in the set's `free()` call and left alone.

### Moving parts

Owner, 2026-12-23: parts must be separate so they can be animated "with colors, animations, effects". Anything that could
move, glow, burn, flow or change colour is its own mesh, attached to its host with `fit()`. Each set's `placements.json`
says, per mesh: `anim` (one of `PropCore.ANIMS`), `pivot`, `effect` (`EFFECTS` in `prop_tools.py`) and `emit` (where the
effect plays); and per placement `of`, the host it belongs to. Names ending `_GLOW` are lit and use Neon. Meshes marked
`blades` are grass clumps for the game to spread round each player; they are never placed on the map.

## Before entrances reach the live game

From Codex's static review of 2026-12-23, checked here against the code. None of it is built.

- **Who owns a dungeon run (owner decides).** The demo shares one dungeon per site for as long as anyone is near. The live game ties
  members, clock, boss and rewards to one party's group. Undecided: what a second party meets, whether a returning player rejoins, and
  what the last one out ends.
- **Rewards need one settlement per player.** Boss loot goes to whoever is a member at the kill, and completion pays anyone who
  leaves after `BossCleared`. That is safe while a group is fixed at entry; with walk-in entry a late arrival would be paid.
- **Stage space.** The demo places dungeons on the same origin and spacing as live runs. The two must never share a server until one
  allocator owns the slots.
- **Spawn and return points.** Rebasing removes the ENTRY piece, but `ChunkLoader` derives spawn and return from it. Walk-in runs
  must supply both from the passage, and carry entrance, site and scene identity.
- **Seam readiness.** The demo's `Ready` means the server has built the dungeon, not that this client has streamed its floor. Check the
  footing on the client before a crossing, both ways.
- **Mouths in the continent.** The demo carves Roblox terrain. Continent land is mesh, so each mouth must be cut in
  `build_land.py` (the floor follows it), and V0, V1 and V3 re-proved on the final ground.

## Remaining scope, in order

The owner chose on 2026-12-23 to do open-world work **before** the January 31, 2027 alpha. That does not decide whether
the alpha enters dungeons this way or by roll-then-enter.

1. Owner walks the continent and EW1; then the decision on uploading the meshes.
2. STAIR prototype, then RIDE, WATER and FOLD.
3. Resolve the 14 MOVE sites and re-screen each site with its own family's footprint.
4. The rest of the world foundation: roaming enemies, boss space, and phone frame-time tests. The study's open-ground samples are the combat greybox sites; start
   with Frostveil and Azure Coast, which have the least room.
5. Astral Realm scene, fracture event and Astral Reach.

## Updating the tracker

Edit `assets/source/world/entrances/progress.json` (key `DUNGEON_ID@SITE`), then run `python tools/build_entrances.py`.
Never edit the CSV or the generated Luau by hand.
