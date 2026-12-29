# LUCKBOUND — Chunk authoring conventions

## Emberfall frozen production contracts — 2026-10-08

[Production handoff](../assets/source/worlds/emberfall/PRODUCTION_HANDOFF.md) owns source authority.
AreaI:256×256 sources, centre-ground origins,24-stud socket mouths, HOLLOW/CREST profiles,
canonical8-stud samples/shared corner datums and40-stud source-authored transitions.
No neighbour-dependent geometry/collision changes or repair collars;0.01-stud numerical/dressing tolerance only.
Final Batch1/2 cooking uses69–70 terrain colliders/source:16 PreciseConvexDecomposition
interior tiles and53–54 Hull seam prisms. Merge only collinear intervals; curved merges
were rejected by actual Studio cooking. Preserve source offsets and mesh-local importYaw180.
Safety barriers belong only on exposed assembly edges, never internal seams or entrances.
Foundation proofs are evidence; final batch contracts/counts supersede older142–144-part proofs.
AreaII is an accepted continuous blockout, not a kit. Each entire Castle A/B is one oversized
logical finale unit; ordinary256-square/arena caps do not apply. Urban cuts/street profiles
are proposals in the approved [AreaII plan](biomes/EMBERFALL_AREA_II_PRODUCTION_PLAN.md).
No schema/runtime amendment or production implementation is enacted by consolidation.


**What this is:** the things that have to be true for a piece to work in the
game at all. It is an engine contract and it applies to every world.

**What it is not:** a description of any particular world. Piece size, how many
pieces, what kinds of place they are, and which openings connect to which all
belong to the world being built, and live in its schema in
[`docs/biomes/`](biomes/). **Ask for that document before modelling.**

**Everything not in one of those two places is yours.** Density, scatter,
silhouette, materials, how the ground rolls, what a piece is *of* — none of it
is constrained and none of it should be inferred from here. If something below
reads like a target to hit, it is not: these are the only universal
constraints, and a piece that satisfies them is correct however it looks.

---

## The eight conventions

**Universal boundary/room extension (2026-09-30, build spec §7.7):** every newly authored playable
chunk supplies walk-plane `Boundary` segments following exposed floor, walkway and bridge edges.
Keep sockets and traversable approaches open; use 64-stud height for this pass. Collision travels
with the parent, stays fixed/transparent, and is camera-excluded. Animated border identification is
separate prop geometry. Detached `AttachedRooms` are conditional dependencies, not ordinary random-kit
entries. Their reciprocal portals, animated gates and lights are separately exported props. ES import
and saved-model paths: `assets/source/worlds/ethereal_scape/IMPORT_STEPS.md`.

### 1. One metre is one stud

A Roblox character is about 5 studs tall, so a 5-metre reference object in the
scene is a person. Build against that.

The piece's footprint is set by the world, not here. It will be one number, the
same for every piece in that world.

### 2. The origin goes at the centre of the tile, on the ground

Middle of the footprint in both horizontal axes, at ground level vertically —
the point a person would stand on at the centre of the piece.

This is the one that matters most, because the game positions and **rotates**
each piece about its origin. Pieces are turned in quarter-steps depending on how
the map came out, so an origin anywhere but the centre swings the piece out of
place by a different amount each time it is rotated. A corner origin cannot be
corrected for after the fact.

Have the whole piece sitting at the world origin when you export, with
transforms applied.

### 3. Connections need level ground at the opening

Pieces join edge to edge, so wherever a piece is meant to connect, **the ground
should arrive at that opening level, and at the same height on every piece in
the kit** — otherwise the two sides meet at a step or leave a gap.

That applies *only at the openings*. The rest of the perimeter is free: cliff it
off, wall it, run it into dense trees, let it roll. A piece does not have to be
connectable on all four sides, and the sides that are not connectable are
unconstrained.

Two rules of thumb that make a kit hold together:

- Openings of the same type should be **similar in width and identical in
  ground height**, because any two of them may end up joined.
- An opening may end up with **nothing attached to it** — the map does not use
  every one. So an opening reads better as somewhere the ground continues out of
  sight than as a clean doorway onto an edge.

**If a kit has a piece with more openings than a route can spend** — an
intersection, typically — most maps will leave one of them over, and the engine
closes it for you. A **cap** is a piece whose whole job is to be the end of
something: one opening, and a reason for the path to stop (a viewpoint, a
collapse, a locked gate). It is somewhere a player walks into and looks around,
not a wall, so give it something to find. Author two or three so a map with
several loose ends does not end the same way twice. They are placed
automatically wherever a route runs out; see build spec §7.4.

Which openings are which *type* is a per-world decision. It is in the world's
schema, and it is decided before modelling because it is what puts the openings
where they go.

### 4. A piece stands alone

The piece next to any given piece changes from run to run, so nothing should
cross a piece's boundary or depend on what is beside it. No tree overhanging the
edge, no bridge cut to one specific gap, nothing that only reads because of what
happened to be next to it in the authoring scene.

### 5. Every piece is its own object, named for what it is

Each chunk reaches Roblox as an independent assembly: one mesh, or multiple aligned meshes.
**Owner-directed, 2026-09-30:** the 10,000-triangle ceiling applies to each exported mesh,
not to the total chunk. A large building may be split into as many meshes as needed.
Keep the art mostly low poly; extra capacity is permission for useful detail, not a density target.

A multipart chunk declares `MeshParts` in its content entry: a complete list of `AssetKey`,
`SizeX/SizeY/SizeZ`, and `OffsetX/OffsetY/OffsetZ` for each mesh. Offsets are measured in
the **imported mesh axes**, relative to the full chunk's bounding-box centre. Each mesh is sized
to its own bounds, then translated by its offset. The loader rotates the entire assembly about
the chunk centre and probes sockets against all of its meshes. A missing mesh falls back to the
whole chunk's blockout, so a partial building never loads as a complete chunk.

`CanCollide = false` may be set on a component containing only small mushrooms, blossoms or
grass. Omitted means solid. Non-collidable components also opt out of queries/touches so they
cannot block combat rays or socket probes. Separate foliage before export; never disable a
whole building or chunk to compensate for a blocked route.

You may export them **one FBX per piece, or all of them in one FBX** as
separate objects. Roblox's 3D Importer turns a multi-object FBX into one Model
with a MeshPart per object, and centres each mesh on its own bounds, which is
the convention the loader uses. One file is less work; either is correct.
**Do not join separate chunks into one object.** Meshes belonging to one chunk may be split;
preserve their authored alignment and metadata. The chunk's declared footprint, ground offset,
sockets, role and generation identity still describe the complete assembly.

**Names matter.** The object name becomes the part name and is how a piece is
matched to its content entry. Name for what the piece is — `chunk_meadow`,
`chunk_ruins`, `chunk_waterfall` — never a number.

### 6. Structure and ambient scenery are separate — every kit, every biome

**Adopted 2026-09-23, owner-directed. Applies to every kit from now on**, so no
biome has to be re-exported to get animated or scalable scenery later.

A piece is two different kinds of thing, and they are delivered differently:

| | Structure | Ambient scenery |
|---|---|---|
| **What** | everything walked on, collided with, or that makes the place what it is: decks, floors, walls, bridges, stairs, keels, cliffs, landmarks, trees, rocks, buildings | everything that floats, drifts, flies, spins, glows or is there only for mood, never blocking the player: floating crystals and shards, floating books, rings, birds and drones, lanterns, falling leaves, embers |
| **Delivered as** | part of the piece's mesh (convention 5) | **not** merged into the piece; one copy of each *kind*, plus a list of where it goes |
| **Drawn by** | the server, with collision | each player's device; noncolliding by default, animated, and thinned out on low graphics |

**How to deliver ambient scenery:**

1. **Author each kind once**, as its own object named `prop_<what>` —
   `prop_crystal_a`, `prop_crystal_b`, `prop_book`, `prop_bird`. A variant is a
   new name. A crystal used 200 times across the kit is still **one** object.
2. **Collect one copy of each** into a collection named `PropLibrary` and
   export that collection as **one FBX**, objects kept separate. Import it with
   the 3D Importer (one Model, one MeshPart per prop), then save it as one
   `.rbxmx` with the export plugin in the place.
3. **Where they go is data, not geometry.** For each piece, a list of props:
   name, position, rotation and scale **relative to the piece's origin**, an
   animation class and a detail tier. A generated kit's script writes this list
   for you. For a hand-placed kit, place props as linked duplicates, and a
   Blender script reads them out of the scene.
4. **Animation class** per placement, one of `PropCore.ANIMS`. Pick the one
   that is true to the object (owner, 2026-09-23: "the animations have to make
   sense for what they are"):

   | Class | Motion | Use for |
   |---|---|---|
   | `Static` | none | anything that should just hang there |
   | `Float` | slow bob only | beacons, a drifting stone |
   | `Hover` | gentle bob plus a slow turn about vertical | crystals, pylons, books |
   | `Spin` | slow turn about vertical, nothing else | rings round a keel or a tower |
   | `Roll` | very slow turn **in its own plane**, no bob or sway | rings a path passes through |
   | `Strike`, `Grind`, `Slam` | stands, then moves hard on one shared beat: a wheel by one notch, the same about vertical, a hammer falling | great works; must clear everything round them |
   | `Moored` | small bob, slight rock along the keel | boats at a dock |
   | `Tumble` | bob, mild rock, slow turn | debris, rubble |
   | `Bird` | the piece's flock circles its centre, nose first, banked | birds |
   | `Wing` | flaps about its hinge, riding on its bird | a bird's wings (see below) |

   | `Sway` | gentle rocking about the mesh centre | separate tree canopies, banners |

   **Studio wind tuning:** select `ReplicatedStorage.Luckbound.Content.Props.VerdantValley`
   and expand Properties → Attributes. `SwayEnabled` toggles motion; `SwayStrength`
   multiplies the default angle (1 = about 1.7°); `SwaySpeed` multiplies speed
   (1 = five-second primary cycle; 2 = twice as fast). Strength 0 restores the
   authored pose; speed must be positive. Attributes are read live on the Client
   during Play. Play edits are temporary: copy preferred values to Edit mode and
   `src/shared/Content/Props/VerdantValley.meta.json` for persistent Rojo defaults.
   Other worlds can expose the same Attributes on their Props ModuleScript;
   missing overrides use `GameConfig.Ambience.Props.Sway`. Only Sway rows move;
   the existing camera-distance limit still applies.

   Rules every class keeps (tested): **nothing ever changes size**; bob and
   spin are about true vertical whatever the prop's tilt; rock and roll are
   about the prop's own axes. A `Bird` circles the vertical axis through its
   piece's centre at its own radius and height, and the whole flock turns as
   one. So **the generator must prove each bird's full circle clear**, as Sky
   Citadel's `clear_bird_orbits` does. A spot that is merely clear at rest is
   not enough. **Detail tier** 1–3: 1 shows on every device, 3 is dense extra
   shown only on high graphics (`GameConfig.Ambience.Props.TierMinQuality`).
5. **Where it lands in the repo.** Placements are
   `src/shared/Content/Props/<World>.luau` (`Id` = the world, `Library`,
   `Placements`), validated at boot by `Schema.validateProps`. The library
   `.rbxmx` goes in `assets/rbxm/props/` and Rojo mounts it as
   `ReplicatedStorage.LuckboundProps`; `PropController` clones by name, so a
   renamed MeshPart is a missing prop (it warns, naming it).

**A generated kit does all of this from its script.** Sky Citadel's
`build_sky_citadel_kit.py` builds each prop inside `as_prop(...)`, dedupes
shapes into a library (22 kinds from 168 placements), and writes exactly two
FBXs, `sky_citadel_structure.fbx` (36 pieces) and `sky_citadel_props.fbx` (one
of each prop), plus `Content/Props/SkyCitadel.luau`. Its `main()` refuses to
finish unless both files re-import with the right object counts and sizes.

**Placement maths (for the next kit).** Placements are written in the layout
frame (Blender x, y, z → game x, z, −y). The importer turns every mesh by the
piece's measured `MeshYawOffset`, so `PropController` applies that same turn
last, on the prop's own rotation. Keep `MeshYawOffset` accurate and props land
where they were authored.

**Why:**
- it's the only way scenery can move
- detail can scale with each player's graphics
- each kind of prop is uploaded once instead of baked into every piece's mesh
- floating clutter stops inflating each piece's collision

**Verdant Valley Causeway (2026-09-30):** the saved production library separates
its solid group, nonsolid group and individual canopies. Only the solid group
uses convention 8 and server-owned collision; nonsolid scenery and canopies stay
client ambience. Terrain uses its dedicated CollisionTemplate. All 30 chunks now
follow this separation. A fresh integrated Studio walk remains required; the
2026-09-27 unsaved pilot is historical.

**Keep the size pins.** With the scenery removed, the structure mesh must still
fill the piece's declared box exactly (for Sky Citadel, 256³: tiny pins at the
bottom corners, the landmark reaching the top). `ChunkLoader` sets every mesh to
its declared size, so a piece that shrank would be stretched.

**Moving parts of a prop are their own meshes.** A bird's wings are built
inside `as_attached(p, "bird wing", hinge)` within the bird's `as_prop` block.
Each becomes a library mesh placed relative to its bird (`Attach` = the bird's
row, `Hinge` = the wing's root), and the `Wing` class flaps it about that root
while the bird flies. Use the same pattern for anything else that moves on
its prop.

### 7. Interactive things are fixtures — chests, doors, forcefields

**Adopted 2026-09-23, owner-directed (build spec §7.5).** Anything a player
opens, uses or that has shared state is a fixture:

| | Props (convention 6) | Fixtures |
|---|---|---|
| **Examples** | crystals, birds, tomes | chests, the vault door, a sealed gate's forcefield |
| **Drawn by** | each client; collision only when opted in | the **server**, with collision, replicated |
| **State** | none | a chest opens once per party; a vault opens per player, per key |
| **Content** | `Content/Props/<World>.luau` | `Content/Fixtures/<World>.luau` |

**How to deliver them:**
1. Build each inside `as_fixture(p, KIND, anchor)`, with one `fixture_part(p,
   Role, hinge?)` block per separately moving mesh. The kinds are in
   `FixtureCore.KINDS`:

   | Kind | Parts |
   |---|---|
   | `CHEST` | `Body` + `Lid` (the lid needs a hinge on its back edge) |
   | `VAULT` | `Door`, which spins about its own axis |
   | `FORCEFIELD` | `Field`, which breathes between translucent levels and always blocks |

2. The kit script dedupes fixture parts into the **same library** as the props,
   named `fix_*`, so the re-import is still two files.
3. Keep the lock or door face on the side the player approaches from, and keep
   the parts that stand still (the chest body, the field) solid: they collide.
   Moving parts do not.
4. A fixture's loot comes from the world's `Loot` block
   (`Content/Worlds/<World>.luau`), never from the kit.

### 8. Solid decoration

Prop placement rows may set `Collide = true` for static scenery players should
be blocked by, such as trees, rocks and ruins. The field is optional and defaults
to `false`; existing Sky Citadel and Ethereal Scape placements remain
noncolliding. `ChunkLoader` places solid rows under the replicated expedition
stage with collision; `PropController` skips them. Solid rows must be `Static`
and Tier 1. Keep floating and ambient objects noncolliding.

In Blender, keep each `prop_*` object in `PropLibrary` and set its custom
property `solid` to a boolean: `True` for chunk-attached solid scenery,
`False` or absent for ambient objects. The Verdant Valley exporter reads this
tag and writes `Collide = true` or `false` into generated placement rows.
Keep terrain as `chunk_*` and separated meshes as `prop_*`. Use the tag, not
the name, to express collision. Detached walkable surfaces may be solid prop
rows too; their source geometry must still meet the route at every socket.

Solid rows currently use the visible prop mesh for collision. Check its
collision decomposition in Studio at all quarter turns before relying on it
to bound a route; a later asset pass may use a separate collision shape.

---

## What a piece can support

Beyond the five conventions, tell us **what kinds of thing could happen in this
piece** — is there arena space for a mini-boss, real verticality for a
traversal challenge, an enclosed corner for a puzzle, somewhere a secret could
hide, a point of no return for an ambush?

You are not designing those encounters. You are saying what the geometry can
carry, and we record it as the piece's compatibility list. The generator picks
what actually happens in a room per run, so **the same piece is a different
room on different runs** — which is where most of the game's variety comes
from, and why a piece that can carry several things is worth more than a piece
that can carry one.

A sentence per piece is enough: *"open, with high ground at one end — good for
a fight or an ambush, no cover for a puzzle."*

---

## Export settings

**Multipart offset check (Ethereal Scape, 2026-09-30):** offsets must be expressed in
the uploaded mesh's native axes, before `MeshYawOffset` rotates the assembly. This ES
export lands in Studio as Blender `(-X, Z, Y)`; its 180-degree art correction restores
the authored orientation. Blender FBX reimport reports different axes, so that
round-trip alone cannot certify Roblox offsets. `tests/check_ethereal_offsets.py`
compares the generated foliage offsets with actual saved RBXMX mesh centres.

| Setting | Value |
|---|---|
| Limit to → Selected Objects | on — one piece per file |
| Forward / Up | `-Z Forward`, `Y Up` |
| **Apply Transform** | **on** |
| Apply Modifiers | on |
| Object Types | mesh only — no cameras, lights or reference rigs |

**Apply Transform matters more than it looks.** With it off, the axis conversion
rides along as a rotation on the object instead of being baked into the mesh
data, and whether that survives the import depends on the importer. This project
has already lost time to an FBX chain mangling transforms quietly.

**Triangle budget: 10,000 per piece.** Over that, Roblox splits the piece into
several meshes and it stops being one object we can place. Decimate rather than
let it split.

**Materials: a piece arrives as one mesh with one colour.** Several material
slots on a joined mesh do not survive as several colours. Either keep a piece to
one material, or expect to colour it on our side.

### Unit scale — this one has already bitten us

A batch once imported at **256,000 studs** instead of 256 — exactly 1000×, which
means the FBX was written in **millimetres** while everything downstream reads
metres.

Two places to set, and both have to agree:

1. **Blender → Scene Properties → Units.** Unit System `Metric`, Unit Scale
   `1.0`, Length `Metres`.
2. **FBX export → Transform.** Scale `1.00`, **Apply Scalings: `FBX All`**.

Then **verify rather than trust it:**

> Import one piece into Studio and read its size. **A piece must measure the
> footprint the world's schema says.** If it reads 1000× the export is in
> millimetres; if it reads 1/100 something applied a 0.01.

Roblox's 3D Importer has its own scale option. Leave it alone and get the file
right; two rescales fighting each other is worse than one.

---

## Lay the kit out so it can be seen

When several pieces are generated in one pass, **space them out on a grid so
every piece is visible at a glance** — a comfortable gap between them, laid out
in rows.

An earlier batch generated every piece stacked at the same spot. Nothing was
broken by it and the exports were fine, but it was impossible to tell what had
been built without hiding things one at a time — and a piece nobody can see is a
piece nobody checks.

**The catch:** the game reads each piece's position from the file, so **each
piece must sit at the world origin when it is exported.** The review layout and
the export position are different things. Either move a piece to the origin,
export it, and put it back, or keep the review offset on a parent that is not
part of the export.

---

## Before you send it — one hand pass

Automated generation is good at making a hundred things and bad at noticing that
four of them are wrong. **Look at each piece yourself**, for:

- **Floating objects.** Scatter sitting slightly above the ground, or hovering
  where the ground dips away under it.
- **Clipping.** Objects buried in each other. A rock partly in the ground is
  fine and often good; a tree through another tree is not.
- **Scale.** Put the 5-metre reference next to a tree, a rock and a bush in
  turn. This catches the case where the piece is right and the scatter inside it
  is 10× off.
- **The edges.** Place a copy of the piece beside itself, rotated a quarter
  turn, and look at where they meet. That is exactly what the game will do.
- **The origin.** Rotate the piece 90° in the viewport. It should spin in place.
  If it swings sideways, the origin is wrong.

The last two take about a minute per piece and catch the two failures that are
most expensive to find later.

---

## What happens on our side

The game builds each expedition by drawing pieces and chaining them together — a
different arrangement every run, from a seed. It places each piece by its
origin, rotates it in quarter-turns to face the piece before it, and joins them
at their openings. It never looks inside the file.

So the parts that have to be predictable are exactly the conventions above. Everything
else it places as-is.

For a new biome you do not need to write any code: name the pieces and drop
the file in. See `CHUNK_DROP_IN.md`.

---

## If something here fights the art

Say so rather than working around it. The conventions exist to make pieces
connect, and a convention that is making pieces worse is the wrong convention.

## Client scenery motion and shared cloud banks — 2026-10-01

Decorative BACKDROP chunks may declare `Motion = "Float"`; no playable role may use it.
PropController offsets the structure and attached props together and restores structure on leave.
Tuning lives in GameConfig.Ambience.Props.Backdrop. Foliage is hinge-based varied wind;
Drift is bounded lateral cloud wander plus bob. Both use independent placement phases.

Environment.CloudSea layers may declare Meshes (names in LuckboundProps), VerticalSpread
(studs of depth scatter), Wander (lateral amplitude) and WanderPeriod (seconds). Missing mesh
warns and uses the existing procedural fallback. Cloud tops are clamped beneath CloudCeiling.
`tools/sync_cloud_banks.py` copies only three named banks and their shared mesh data from
HUB_SKY into `assets/rbxm/props/CLOUD_BANKS.rbxmx`; never edits the owner's hub file.

### Optional upper-air ribbons

Environment.Ribbons is generic client scenery rendered by AtmosphereEffects, independent
of rolled scenario variants. Content owns Count, HeightMin/Max, Margin, LengthMin/Max,
WidthMin/Max, PeriodMin/Max, ActiveFraction, FadeFraction, Opacity, Drift, Ripple, Color,
Tip and Texture. Map server anchor bounds determine the footprint, including outside Margin.
GameConfig.Ambience.Ribbons caps instances, Beam segments and update frequency. Invisible
anchors have all physics/query flags off; connections/instances are disposed on leave.
AmbienceCore.ribbonOpacity supplies the tested smooth fade/hidden relocation window.

## Future collision / enemy marker pilot - proposal, 2026-10-01

The first asset-runtime migration is documented in
[GENERATION_MIGRATION.md](GENERATION_MIGRATION.md), including its exact owner
acceptance checklist and future authoring contracts. Keep visual/collision pairing
on the existing AssetKey/MeshParts/CollisionTemplate path, one metre per stud and
shared ground-centred pivot/scale. A future 5-8 chunk SC/ES pilot must preserve
walkable surfaces, openings, stairs, barriers and socket landings; no automatic
bounding-box hulls or biome-wide conversion is accepted. Multipart proxy support
requires explicit pilot validation before replacing precise component collision.

Future spawn markers describe eligible local locations; encounter rules select
what appears. They share the layout frame used by sockets/boundaries, independent
of visual art yaw and enemy asset preparation. No marker fields or enemy runtime
were declared/authored here. Existing boss/scripted logic remains separate.
