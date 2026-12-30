# Open world and dungeon entrances

Owns the fixed continent, the Astral Realm, and how every biome connects to its procedural dungeons. Architecture is
build spec §7.12. Biome order, town size, defences and spacing: `WORLD_FRAMEWORK.md`. Per-placement state is `ENTRANCE_TRACKER.csv` (204 rows, generated).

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
- **Dungeon breaches:** the questions at the end of the next section.
- **How the alpha enters dungeons**: by walking in, or by roll-then-enter as the live game does now. Until that is answered the live game is
  untouched: everything here runs in its own place.
- **Where players start**: the Crossroads, or Wayhaven.
- **Runs**: whether the expedition timer still ends one, and whether a second party joins a dungeon in use or gets its own.
- V2 failed on the survey's ground and fits since `grounds.py`. Keep V2, or use V3 as the test place does?

- **Bigger snow and volcano lands, and ways up.** The owner finds both small beside the plains and sees no way to a peak (2026-12-24, an opinion, not
  an order). Emberfall is about as large as Verdant Valley; its volcano is a small part of it. Only Stormreach's citadel trail climbs a mountain.
- 32 rotation courts and 16 boss and anomaly reserves are still in `continent/places.json`, though event spots were dropped. Planting and
  roadside keep clear of them. Drop them, or keep them as open ground for roaming enemies?

**Needed, not written:** spec amendments for live entrances (selection, who owns a run, and changes to §3.5, §7.1, §7.2 and §7.8: a one-frame passage
needs both copies on one server, while §7.2 sends each party to its own), for the continent in the live place (spawn, travel, towns) and for
the NPC system. Use §7.13 or later: §7.9 to §7.11 are claimed on the unmerged combat branch.

## Dungeon breaches (owner direction, 2026-12-24)

The owner answered "what is the roll for" with a new model. **Dungeons are events in the world**, not doors that are always there.

**Decided by the owner**

1. Fate rolls the dungeon **before** it appears. The dungeon is then placed in the world.
2. The event has a **start**: a cause, and an effect on the map, either new structures or damage to the land.
3. It is open for a **set time**. Players enter the dungeon breach, which is already determined.
4. A clear visual sign and a chain of effects go with its appearance.
5. It **ends**, and the world restores itself. Fate does it, perhaps looking like a weapon dissolving when it is put away.
6. "Fate now determines a player's encounters through the world." How this ties to stats is for later.
7. **Only Fate rolls. Players do not** (2026-12-24). The owner doubts a player rolling system belongs in the game at all and may make fate an
   influence on something else. The live game keeps its roll until this replaces it; do not remove or extend it meanwhile.

**Unchanged:** the continent is fixed; breaches are temporary layers on it. One dungeon per spot at a time. No rings, climbs or runs. The Astral
Realm fracture and Sky Citadel's ascent stay. Rules already answered in `EVENTS.md` §5 and §6 still hold: open to everyone, a failed run does not
close it, a run in progress is not cut off, difficulty is fixed.

**Proposals, not decided**

- *Timeline:* sign (about 1 to 2 min, the layout generates meanwhile), break (about 15 s), open (about 12 min), last-minute warning, closed to
  newcomers, then mend once the last party is out or its own timer ends.
- *Sites:* the 57 levelled land spots. Each has about 130 by 150 clear studs. The 14 spots with no list can host any dungeon of their biome.
- *Never empty:* one common breach open somewhere in each biome at most times; rarer ones come on top. Crossing the continent takes about 11 minutes
  on foot, so a rare one stays open longer or is announced earlier.
- *Effects:* one set per biome (sign, damage, structure, mend), plus one detail from the dungeon. Every catalogue row already has its clue in
  `connections.csv` (`approach`, `shared_view`). Effects are pieces laid over the land, never edits to it, and never touch a town or road.
- *Entrance:* the structure that rises can carry the walk-through passage, which may spare cutting mouths into the land. Needs a test.
- *Mend:* the look of `WeaponDissolveController` (combat branch): a front sweeps from the edge to the breach, embers rise, the land shows behind it.
  It must be rebuilt for large pieces and measured on a phone.
- *Name:* **breach**. "Rift" already means three things (`EVENTS.md`).

**Open, owner decides:** what a player's fate influences instead of a roll, and what then happens to the Fate Engine and the roll screens; one shared run or one per party; whether
Sky Citadel's gate and the Astral fracture also open only by event; whether breaches replace the harder event dungeons of `EVENTS.md` §5; and how stats
connect, since D-8 says no player state ever changes the odds.

Needs combat to be worth playing and a spec amendment (§7.13 or later) before the live game. Nothing is built.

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

One walk-through passage (about 130 by 150 studs) tested against the ground as built (`continent/grounds.py`). It is a filter, not a fit test:
trees, buildings and the other passage types are not in it.

| Result | Sites | Meaning |
|---|---|---|
| FITS | 43 | every land site not named below |
| TURN | 14 | V4 · E1 E6 · F0 F3 F4 F5 F6 · S6 · M0 · D1 D6 · C3 · H1. Fits, a quarter turn from the surveyed facing |
| SHAPE | 0 | Would need support or a cut |
| MOVE | 0 | Before the ground was levelled for entrances, 14 failed all three ways |

E4 also serves the Astral fracture, which needs its own test.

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

Isolated in its own Studio place; the live game does not load it. In Play: `/go <place>`, `/fast`, `/walk`, `/plan off`, `/looks`, `/tall own` (your avatar
as it comes; `/tall` puts you back at 5 studs, the height the towns are sized for).

### Rebuild it from a fresh checkout

**Agents: follow this in order, from the repository root.** The models are not in git: their scripts are, and they come out the same each time.
Change nothing to run it. Nothing is uploaded to Roblox at any step.

**Needs**

| What | Notes |
|---|---|
| Blender through `python tools/run_blender.py` | Last built with 5.3.1. The launcher expects Blender's Steam folder on `C:` and a writable `E:` drive (`TOOLCHAIN_ACCESS.md` §3.1). Exit code 78 means that check failed: report it, do not go round it |
| Python 3 with `numpy` and `Pillow` | `python -m pip install numpy Pillow` |
| Rojo 7.7.0 | `rokit install` |
| About 1 GB of disk, 8 GB of free memory, Roblox Studio | Studio needs most of that memory, so do not export models while it builds |

**Steps**

| # | Run | Takes | Look for |
|---|---|---|---|
| 1 | `python tools/export_world.py land props flow cover` | 10 to 15 minutes | Every line ends in `ok`. A failed set names its log in `build/export_world/` |
| 2 | `python tools/export_world.py check` | 2 minutes | It **always ends with "stopped at check"** while it has findings to list. That is a report, not a failed export |
| 3 | `python tools/build_world.py` | 1 minute | Packs everything and lays out the towns again. `git status` stays clean |
| 4 | `rojo build world-review.project.json -o build/world-review.rbxl` | seconds | Fails if step 3 was skipped. Close that place in Studio first |
| 5 | Open the file in Studio. In **Edit** mode, in the command bar: `print(require(game.ServerStorage.WorldBuilder).run())` | about 5 minutes | Studio looks frozen now and then; leave it. It prints how many props and triangles it built |
| 6 | Save, then Play | 20 seconds to fill in | `/go wayhaven` |

- **After a change to one set:** run that script (`python tools/run_blender.py -b --factory-startup --python assets/source/world/props/<set>.py`), then steps 3 to 6.
- **After a change to the land:** all of step 1. After a change to a town's layout in `tools/build_world_plan.py`: run that file, then that town's
  `city_*` sets, then steps 3 to 6. If `git status` shows a changed `continent/*.json` after step 3, do the same.
- A Rojo build always replaces the built map, so step 5 follows every step 4.
- Never run `props/town_plan.py` for this: it moves every building of today's towns.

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
  player eight unfinished `EditableMesh`es at once, so bake each one (`CreateDataModelContentAsync`), then destroy it. Weaker computers
  allow fewer, and a refused shape must **wait, not give up**: `WorldMesh.editable` does (2026-12-30; a partner saw only white boxes). **Uploaded meshes
  should not need any of this**: `WorldModels` and the packed shapes go if the meshes are uploaded.
- **Read the ground from `continent/grounds.py`, never from `ground.npz`.** The survey file stays as it was. `grounds.py` adds the
  framework's changes (Frostveil's mountains moved back, level ground for an entrance at every land spot), and the land, the biomes and
  `build_entrances.py` all read the result.
- **The ground under Wayhaven** is smoothed by `Survey.even_city` in `build_land.py`: fully within 42 studs of a building, fading over 50.
- **Wayhaven's streets** get one level each from `continent/street_level.py`, after the hill is cut and before the houses' floors are.
- **Wayhaven's castle hill** is cut by `continent/castle_hill.py`, after everything else but the streets and the houses' floors. After a change there, rebuild only its four
  tiles: `build_land.py -- --tiles 7,8 8,8 7,9 8,9` (half a minute), then `town_wayhaven.py`, `cover_verdant_valley.py` and `build_world.py`.
- **The outlines** of the proposed towns come from `tools/build_world_plan.py` and show at the start of play. `/plan off` brings back
  today's towns and the trees inside the new limits.
- **Finished parts of a proposed town are sets named `city_*`**, shown with the outlines and hidden with them. What a set replaces is taken out of
  `build_world_plan.py` in the same change. `city_wayhaven.py` reads every position from `castle_hill.py`.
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
  lava, then the eight `cover_*` sets. **`python tools/export_world.py`** does all of it in order; name steps to run only those.
- Models stand on the exported land mesh, not on the formula behind it, so nothing floats over a facet.
- **Terrain Editor:** last touch-ups only. A rebuild erases hand edits.

### Ground redesign (look accepted 2026-12-28, still a separate place, not in the game)

**The agreed look (owner, 2026-12-28: "Yes, this is it").** All of Verdant Valley is built this way in `build/valley_oak.rbxl`. Where the older notes
below disagree, this list wins. The other biomes should follow it.

- **Every plant is a modeled shape** in its own colours. Flat pictures only stand in for trees far off, drawn from the same models.
- **Open ground first.** Groves with clear meadow between, a few lone trees, rare patches of flowers. A fuller version was turned down: "too much foilage
  and plants. now it looks like a fantasy world instead of an rpg". Amounts are the numbers at the top of `Growth.luau` (`GROVES` 0.13).
- **Natural colours.** Olive, brown and warm meadow green, dusty blossom, neutral haze and clouds. No teal or mint plants, no purple air.
- **Magic is rare.** About one oak in twenty carries light (`AWAKE` 0.05). Wayhaven and the hanging stones carry the rest.
- **Night.** Road lanterns light the ground from dusk to dawn (range 34, no shadows).
- **Grass stands in tight tufts with narrow feet.** Spread out and square-footed, single blades looked cut off and laid on the ground.
- **Land that stays from the old map** is blended in colour and takes the same grass paint (`coast.py`), so no hard triangles show on the coast.
- **Cost, owner's PC, 60 fps:** start view about 625,000 triangles and 362 draws; dock view 433,000 and 395. Not tried on a real phone.

The sources are in the git-ignored `build/valley_study/`. The rest of this section is the trial that led here.

Tried on one stretch of road west of Wayhaven. The owner asked for painted surfaces "just to see in game" and for new trees whose leaves move in the
wind. It is a separate place file, `build/ground-trial.rbxl` (git-ignored). Nothing in the game or the world build uses it yet.

| Layer | What it does | In the sample |
|---|---|---|
| Land | rounded shading and blended colours in place of flat triangles; darker in hollows, lighter on crests | about 8 times today's triangles near the player, today's land beyond |
| Fighting ground | broad level floors | grass kept under about 1 stud |
| Low banks | step the meadow down between floors, turf rolled over the edge, a stone here and there; they run out, so there is always a way up | 3.6 studs |
| Rock shelves | sculpted rock where a hill is steep, mostly every other layer, so no hill is a staircase | roughly 6 to 20 studs, five large shapes reused |
| Path | sunk 1 stud, edge wanders, turf hangs over it, wheel ruts, sunken paving in patches | surveyed road line kept |
| Growth | grass in clumps with calm turf left between, thick at edges and banks; flowers in drifts, ferns in tree shade | cut-out cards at first, now modeled |
| Trees and bushes | sculpted trunk with roots and real boughs, leaf sprays growing where the twigs end | 5 trees and 3 bushes, reused |
| Painted surfaces | grey tiling pictures (turf, earth, rock, bark) over the mesh's own colours | 1,024 pixels each |

- **Paint stays quiet.** The owner found the first version "too grainy": small marks of one size and strong contrast on every surface. Rule now: one
  large soft drift, then few, large, low-contrast marks in patches, no ink lines round leaves. Light and shade carry the detail.
- **Calm is not soft.** The owner's partner on the calm version: the dirt "looks playdouhghy", the bark "like wrinkly cardboard". Blurred clouds read
  as clay, and evenly spaced grooves read as corrugated card. Every surface needs crisp-edged pieces of uneven size with a lit and a shaded side: earth in
  slabs, cracks and half-buried stones; bark in long lapped scales split along the grain. Quiet ground stays between them.
- **Mood: not a storybook meadow.** The owner on the calm version: "the softness and overall mood ... almost storybook". So edges on rock, bark and leaves
  are firm, greens lean to emerald, stone to violet, and the light is low and warm with purple shade, as in the hub (`ART_DIRECTION.md`).
- **Signs of Fate in the land (proposed, shown in the trial):** trees that grow in a twist, and one place where the ground has let go: stones hanging in a
  column, the largest highest, bound by two slow, broken gold rings round a mint shard. Where they go: next section.
- **The sun stays at about 15:18 or higher.** Lower, everything seen against it turns pale; Roblox adds that sheen itself and no material setting removed it.
- **The grass edge is cut exactly along the path line.** Sorting whole triangles into grass or path left large green teeth.
- **Shadows need `Lighting.LightingStyle = Realistic`.** The default, Soft, drew no tree shadows. Rojo did not carry the setting into the file, so it is
  set in Studio and saved.
- **How it works in Studio, with nothing uploaded:** `MeshPart.TextureContent` multiplies the mesh's own colours. Leaves and grass use a `SurfaceAppearance`
  with `AlphaMode.Transparency`, which ignores those colours, so their shading is painted in. Leaf normals must face the same way as the leaf, or
  Roblox draws it white when lit from behind.
- **Wind:** each tree has a bone per bough and four for flutter, each patch of grass has four and five more that single clumps follow. Every
  bone has its own speed, strength, delay and heading, so nothing sways in step; one client script moves them in gusts with lulls between.
  `Workspace` attribute `Wind` sets the strength.
- **Placing trees:** not on a ledge their roots would hang over, and not inside a rock face.
- **Cost on the owner's PC:** 60 frames a second, about 740,000 triangles in view plus 880,000 for shadows, 172 draw calls, wind 1.2 to 2.1 ms a frame.
  Not tried on a phone, and too heavy for one as it stands.
- **Before it could go live:** the pictures would have to be uploaded (owner's word needed), and `ART_DIRECTION.md`, "No built-in Roblox materials", would change.

### Where the floating stones go (Verdant Valley planned 2026-12-27, not built)

Owner: "I like the floating otherwordly bits, but we must strategically place them to avoid overplacement and underplacement at the same time." So
the places are chosen by what a player walking the roads can see, checked every 2 seconds in both directions against hills and trees.

| Size | In the valley | Job |
|---|---|---|
| Great one | 1, about 230 studs off the road | seen from the most roads; you must leave the road to reach it |
| Column | 5, about 50 to 185 studs off the road | breaks up the longest empty walks |
| Hint | 6, 340 studs or more off the road | a few small stones just lifting, never seen from a road: a find for whoever wanders |

**Rules for every biome:** never two in view at once from a road; at least 1,000 studs between columns, 1,500 round the great one; 700 studs from a
town's middle (Wayhaven's citadel already floats), 600 from a landmark or the citadel, 330 from any dungeon spot, so a stone never looks like a breach
or a doorway; not on steep ground or within 170 studs of another biome. Each biome needs its own form of it, not these stones recoloured.

**Result:** one is in view for 27% of walking time, never two, and the longest walk without one is 86 seconds at 24 studs a second. Without the last
four columns it would be 138 seconds.

| Piece | X, Z |
|---|---|
| Great one | 288, 792 |
| Columns 1 to 5 | -1616, 680; -608, -1224; -384, -2232; -2512, -328; -1448, 1856 |
| Hints | 176, -1952; 792, -1840; -2232, -888; -1616, -776; -1896, -216; 176, 176 |

Not counted: buildings that block the view, and players off the roads. The stones in the Studio trial stand at -1238, 882 only to be seen there; the plan
does not use that spot. Script: `build/ground_study/placing.py` (owner's PC only).

### Buildings on slopes

Owner, 2026-12-23: buildings need "a natural way of fitting into the terrain". `props/plots.py` measures the ground under each
building and writes `continent/plots.json`: footprint and level, half cut into the hill and half filled, nearer the road's
height beside a road. `build_land.py` then levels the ground 6 studs past the walls, banks it up slightly against them, slopes it
away at about 25 degrees and colours a worn collar round the base. Models show 0.5 to 2.5 studs of local footing, with steps,
stones and drifts to break the edge. In towns every large solid piece gets a plot; `mesh(seat="plot")` or `seat="free"`
overrides that. Order: export the town, run `plots.py`, rebuild the land, export the town again.

### Towns and shops

Owner, 2026-12-23: towns "should be much larger", every item detailed; shops "interactive and interchangeable"; the map "more
aggressive and action-minigame like" without giving up anything already decided. On 2026-12-28 they said why: **LUCKBOUND is "an extreme arcade style
pvp game"**, and towns must amount to that, "not a fantasy world of happiness". Leave open ground, cover, height and more than one line of attack; mark no
arenas or event rings.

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
3. Screen each site again with its own family's footprint: today's test is the walk-through one.
4. The rest of the world foundation: roaming enemies, boss space, and phone frame-time tests. The study's open-ground samples are the combat greybox sites; start
   with Frostveil and Azure Coast, which have the least room.
5. Astral Realm scene, fracture event and Astral Reach.

## Updating the tracker

Edit `assets/source/world/entrances/progress.json` (key `DUNGEON_ID@SITE`), then run `python tools/build_entrances.py`.
Never edit the CSV or the generated Luau by hand.
