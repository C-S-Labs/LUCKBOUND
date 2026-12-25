# LUCKBOUND — Modular Map System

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


How a biome map gets built from authored pieces. Addendum §A4.

## Owner requirement — safety boundaries (2026-09-30)

All playable chunks require invisible player-collision boundaries along exposed island,
platform and path/bridge sides, accompanying their parent chunk at every yaw/elevation.
Boundary height: **64 studs above its supporting walking surface** for the initial pass;
verify against movement exploits in Studio. They must never close a socket, door, bridge
approach or traversable connection, including connections not lying exactly at nominal
tile bounds. Use actual authored mouth profiles when checking clearance. Backdrops are
excluded; enclosed rooms use their existing solid walls. Keep collision fixed and any
future animated visual identification in separate noncollidable props.

Camera queries must explicitly exclude boundary geometry: collidable parts cannot rely
on CanQuery=false. Apply this requirement to ES, Emberfall, Astral Reach and the upcoming
Sky Citadel refinement; future map specs inherit it. ES boundaries now use the generic
§7.7 Boundary schema and runtime placement; custom camera queries exclude the tagged colliders.
Fully transparent colliders still require a default/free camera Studio check. Existing SC/VV
assets have no authored boundary data yet and retain their previous loading behavior.

---

## The idea

**Procedural composition, not procedural terrain.** Variety comes from
arranging a bounded library of hand-authored, pre-validated pieces — not from
generating unbounded landscape.

> **This is one of two routes, not the only one.** A world may instead declare
> a `PrebuiltMap` and ship one whole authored scene — see build spec §2.2 and
> `assets/rbxm/maps/README.md`. A kit buys variety and charges modularity for
> it: every piece has to join to every other piece, so gaps, heights and rims
> must all match. Art that was *composed* rather than assembled cannot supply
> that without being re-authored. Ethereal Scape was that case until
> 2026-09-26, when it was rebuilt as a kit. **No world uses the prebuilt route
> today**, though it is still supported. Everything below describes the kit route.

The addendum rejects noise-generated terrain for good reasons: unreachable or
buried bosses, voxel micro-gaps that let players skip combat, and wildly
variable mobile performance. A chunk library has none of those failure modes,
because every piece was validated once by a human and never changes.

It is the same combinatorial philosophy as Master Spec §14
(`BASE × ELEMENT × RARITY × MUTATION × WORLD`), applied to level layout.

---

## Status

**Cliff Passage continuous rock surfaces (2026-09-29):** owner-directed reconstruction supersedes modular structure and selective refinement. Each exposed wall is one welded irregular surface: 41 broad polygons, eight staggered interior vertices and two unequal broad depth changes. No extruded modules, rectangular patches or seam-cover slabs. Exact original seam samples and ridgeline preserved; terrain, path, props, transforms, sockets and collision unchanged, with 7,911 unrelated-object hashes matching. Ten views inspected: both passage directions, player stations, overhead, both overview sides and close range. Source saved; owner Blender and eventual Studio/export/walk checks pending. Keep `VerdantValley_Cliff_Continuous_Input.blend` until validation.

**Cliff Passage selective refinement (2026-09-29):** softened three of eight secondary formations at unequal strengths, preserving strongest masses and all topology. Only 312 of 3,765 vertices moved inward (maximum 1.670/1.269 studs); materials, terrain, transforms, collision and 7,911 other objects unchanged. Four paired player-height views reviewed. Source saved; owner Blender and later Studio/export review pending. Keep `VerdantValley_Cliff_Selective_Input.blend` until validation.

**Cliff Passage major rock structure (2026-09-29):** supersedes the shallow face-detail pass below. Four uneven structural formations plus a broad recessed bay per wall; buttresses meet the base, with tilted plates and short shelves. New forward changes capped at three studs; recesses avoid the existing earth bank. Five eye-height stations per wall, entrance/exit and both overview sides inspected; 14 final saved-source renders match the candidate. All 7,911 other objects, materials, transforms, path, corrected upper silhouette and collision unchanged. Nearest formation stays 25.58 studs from route center and outside the path material. Source saved; owner Blender and eventual Studio/export/walk checks pending. Retain `VerdantValley_Cliff_Structure_Input.blend`.

**Built, tested, and — since 2026-09-16 — actually walkable.**

| Piece | State |
|---|---|
| `Content/AssetManifest.luau` | ✅ logical name → asset id |
| `Content/Chunks/VerdantValley` | ✅ 30 pieces, uploaded |
| `Content/Chunks/SkyCitadel` | ✅ 36 pieces, uploaded — [`biomes/SKY_CITADEL.md`](biomes/SKY_CITADEL.md) |
| `Content/Chunks/EtherealScape` | ✅ 41 pieces, uploaded — [`biomes/ETHEREAL_SCAPE.md`](biomes/ETHEREAL_SCAPE.md) |
| Emberfall, Astral Reach | ❌ no kit in the game (18% of honest rolls in the live game) |
| The other open-world biomes | ❌ Hollowfen, Azure Coast, Sunscar and Frostveil have no kit and no schema |
| `Util/PrebuiltLoader.luau` | ✅ the other route: one authored scene, cloned. Unused today |
| `Util/ChunkCore.luau` | ✅ seeded assembly, pure and headless |
| `Util/ChunkLoader.luau` | ✅ Layout → Instances, with a mesh/blockout seam |
| `Util/Schema.validateChunks` | ✅ boot-time validation |
| `Systems/ExpeditionSystem` | ✅ builds a map on entry — build spec §7.1 |
| Actual meshes | ✅ all three kits uploaded |

All three kits resolve to real mesh ids. The blockout seam has not gone
anywhere: `assetId()` returns `nil` for anything still `PLACEHOLDER` and the
loader falls back to primitives, which is what let **layouts be assembled,
validated, tested AND walked before a single mesh existed.**

### The blockout is informative, not pretty

When a chunk's mesh is still `PLACEHOLDER`, `ChunkLoader` draws a coloured
floor with a rim, a billboard naming the piece (`ES_WAYSTONE_RING · COMBAT ·
#3`), and a neon post at every socket coloured by its `Kind`.

That is deliberate. **A generated map has to be verifiable by eye.** Two posts
of the same colour meeting is a join the grammar allowed; if the Waystone Ring
is not the piece before the temple, you can see that from the ground rather
than inferring it from a test name.

---

## How a piece is defined

```lua
{
    Id       = "VV_RIDGE_OVERLOOK",
    WorldId  = "VERDANT_VALLEY",
    Role     = "COMBAT",
    AssetKey = "VV_CHUNK_RIDGE_OVERLOOK",  -- into AssetManifest
    SizeX = 256, SizeY = 47.20, SizeZ = 256,
    GroundOffsetY = 4,               -- walk plane, measured up from the box floor
    Sockets = {
        socket("west", "PATH", -128, 0, 270),
        socket("east", "WIDE",  128, 0,  90),   -- an arena approach
    },
    Supports = { Combat = true, Traversal = true, Ambush = true, Shrine = true, MiniBoss = true },
    Weight = 25,
    MaxPerLayout = 1,
    EnemyTags = { "ELDER_TREANT" },
}
```

**Roles:** `ENTRY`, `PATH`, `COMBAT`, `SIDE` (optional branch), `BOSS`, and
`CAP` (a one-socket ending, placed on whatever the layout leaves open — build
spec §7.4). A world needs at least one `ENTRY`, at least one `BOSS` and at
least one connective piece; everything else is free.

**A role is a routing concept, not a design one.** It tells the assembler where
a piece may be placed and nothing else. A ruin and a mushroom glen can both be
`COMBAT` and be nothing alike — the variety of a world lives in how many
different *kinds of place* it has, not in how many roles. What those are, per
world, is in [`biomes/`](biomes/).

**Sockets** are connection points. `Facing` is degrees on a quarter-turn grid:
`0 = -Z (north)`, `90 = +X`, `180 = +Z`, `270 = -X`. Offsets are local to the
piece, before rotation.

---

## Socket `Kind` is the whole design — and it is PER-WORLD

Two sockets may join **only if their `Kind` matches.** That one rule is what
stops a 4-stud footpath opening onto a cliff face — and it does more work than
it looks like.

*The example is the first, eight-piece Verdant Valley kit. The current kit has six `WIDE` gate pieces.*

Verdant Valley's arena accepts only `WIDE`. The Grove was the only piece that
*offered* a `WIDE` exit. The assembler therefore:

- **never spends the Grove mid-path** (a `WIDE` exit is reserved for the arena)
- **always ends the path on the Grove** before the boss

Which produces Biome Blueprint §3.2's intended gating — the arena is never
reached down a footpath — **without the generator hard-coding it.** It falls
out of the socket rules. A real assembled layout (the path runs SOUTH here
because the delivered entry piece opens south):

```
VV_ENTRY            (   0,     0)  [ENTRY]
VV_PATH_STRAIGHT    (   0,   256)  [PATH]
VV_MEADOW_A         (   0,   512)  [COMBAT]
VV_STREAM_CROSSING  (   0,   768)  [COMBAT]
VV_MUSHROOM_GLEN    (   0,  1024)  [COMBAT]
VV_RIDGE_OVERLOOK   (-256,  1024)  [COMBAT]   ← an arena approach, one of three
VV_BOSS_CLEARING    (-512,  1024)  [BOSS]
```

**Design your socket Kinds deliberately.** They are the level-design grammar,
not a technical detail.

> **This cuts both ways, and the early Verdant Valley kit hit the other
> edge.** *(Fixed: six gate pieces offer `WIDE` now.)* A Kind offered by exactly one piece produces a gate; a Kind offered by
> exactly one piece *also* produces the same map every seed. With 8 pieces the
> Grove gating the boss was the intent. With 12 it is the single largest limit
> on variety, because the arena approach can never be anything else. The fix is
> content — give the arena Kind to two or three pieces that each deserve to be
> the last thing before a boss. The gate survives; the sameness does not.

### Three worlds, three vocabularies, one rule

Kinds are **not a global enum.** Each world invents its own, and the existing
sets do not overlap:

| World | Connective | Arena-only |
|---|---|---|
| Verdant Valley | `PATH` | `WIDE` |
| Sky Citadel | `SKYWAY` (40 studs) | `ASCENT` (72 studs) |
| Ethereal Scape | `SPAN` | `COMMUNION` |

**Sky Citadel is the second kit (2026-09-22)**, and the third time the
reserved-Kind rule has produced gating on its own: only its two gate-courts
offer `ASCENT`, so one of them precedes the Crown Spire arena on every seed
(asserted over 200). It is also the first kit with turns both ways and an
intersection — see *Exits and side pockets* below. Its pieces are the first in the project generated by a script and
exported as real FBXs — see `SKY_CITADEL.md` for what that surfaced about the
loader (the mesh is stretched to `SizeX/Y/Z`, so every piece is pinned to an
exact 256³ box).

*History.* Before that, only one kit existed. A second was written for Ethereal Scape, against
this checklist rather than against Verdant Valley, and **the same emergent
property fell out of it**: the Waystone Ring was the only piece offering a
`RITE` exit, the Sky Temple accepted nothing else, so the waystones gated the
temple on every seed. Nobody wrote that rule — it was the reserved-Kind rule
doing its job for a second time.

That kit was retired on 2026-09-17 when the art it was written for turned out
to be a composed traverse rather than eight interchangeable pieces, and the
world became prebuilt instead. **The evidence for the grammar still stands:**
it was written blind against a second world's design and produced correct
gating, which is what was being tested. What it did not survive was contact
with art that was never modular — and that is a fact about the art, not about
the grammar.

**2026-09-26:** Ethereal Scape was rebuilt as a new kit, 41 pieces today, with its
own gates to the Sanctum (`COMMUNION`). It is the third live kit and the first on
the §7.7 generation blueprint.

---

## Exits, side pockets and caps — changed 2026-09-22, extended 2026-09-23

Two behaviours that were documented as debt are now built, because the Sky
Citadel kit needed them to make an intersection mean anything:

- **A seeded pick among valid exits.** `exitFor` used to return the *first*
  valid socket, so a piece with four openings left the same way on every seed.
  It now draws among them — only when there is a real choice, so a kit of
  two-socket pieces consumes exactly the random numbers it did before.
- **`IncludeSide` is consumed.** After the arena, one SIDE chunk is hung off a
  spare socket (one the path neither arrived nor left through), tried in
  seeded order until one fits without colliding. No fit is not a failure.
  `GameConfig.Expedition.IncludeSide` is the switch; the expedition passes it.
  Verdant Valley's Hollow — authored, validated and never placed until now —
  is placed off the Meadow's west socket.
- **Leftover openings are sealed** (build spec §7.4). Last of all — after the
  path, the arena and the pocket — every socket still open takes a `CAP`
  piece, so a map never ends at an opening onto nothing. There is no switch:
  in a world that declares caps this is **mandatory**, and a socket that can
  take no cap **fails the attempt**, so `assembleWithRetry` tries the next
  seed and the player gets a different map rather than a hole. A world with no
  `CAP` pieces is unaffected.

## Carrying this to another world — nothing here is Sky Citadel-specific

Every rule added during the Sky Citadel walks lives in `ChunkCore`,
`ChunkLoader` and `GameConfig.Expedition`, keyed by Role and socket Kind —
never by world:

- **Facing is measured, not typed.** `ChunkLoader` tries all four turns of a
  delivered mesh and keeps the one that puts deck under every declared socket,
  cached per `AssetKey`. Declare each socket's `Width` and it also tells a wide
  mouth from a narrow one. Weighted scoring picks the yaw; the warning checks
  socket-centre hits separately from width bonuses and edge penalties.
  `MeshYawOffset` is only the tie-break hint.
- **Branches, caps, variety.** Spare mouths grow a spur (`BranchLength`) and
  end in a `CAP`; no piece more than `MaxRepeats` times, never twice in a row;
  a new seed on every entry.

**Ambient scenery ships separately.** Floating, flying and glowing decoration
is never merged into a piece; it arrives as a prop library plus per-piece
placements (`CHUNK_AUTHORING.md` convention 6) so it can animate and scale with
graphics. `PropController` loads it, and all three live kits ship this way.

A new kit therefore needs only its content file: sockets with `Kind` and
`Width`, `GroundOffsetY`, and a few `CAP` pieces if any piece has a spare mouth.

## Assembly

```lua
local ok, layout, attempts = ChunkCore.assembleWithRetry(
    Chunks,
    { WorldId = "VERDANT_VALLEY", PathLength = 5 },  -- the live default is 8 (GameConfig)
    function(attempt) return seedStream(expeditionSeed, attempt) end,
    5
)
```

The result is plain numbers — `{ ChunkId, X, Y, Z, Yaw, Role, Index }` — with
no Roblox types, so a whole layout can be generated and checked in CI.
`Util/ChunkLoader.luau` is the other half: it turns those numbers into CFrames
and Instances and knows nothing about layout rules. **The seam between the two
is a list of numbers, and that seam is why the rules are testable at all.**

### Expedition size

**Developer catalogue layout (2026-09-27).** `/roll <WORLD_ID> test` keeps the usual
forced-roll/entry flow but selects `ChunkCore.assembleTest` for one instance. It uses
every chunk definition for that world exactly once, independent of role, Weight,
SpawnChance, MaxPerLayout and normal path/branch/repeat settings. Pieces lie on +X,
at Y=Z=0, starting with an entry at the origin. Compatible sockets join where a quarter
turn preserves that line and avoids footprint overlap; otherwise the next piece is
placed beyond the previous footprint with `GameConfig.Debug.TestChunkGap` spacing.
Separated pieces (including the first entry) choose a quarter turn that maximizes
east/west sockets, preferring an east exit, so straight paths face along the row.
Rotated footprints determine spacing. The loader rotates the test entry's return
offset and marks test models `ModelStreamingMode.Persistent`, so the full catalogue
remains present in client Explorer beyond the player's streaming radius. Normal
maps retain their existing streaming mode. Catalogue persistence deliberately loads
the full kit for developer inspection; it is scoped to the disposable test stage.
No filler or automatic caps are added; open sockets and disconnected pieces are
intentional. Test instances run for `GameConfig.Debug.TestDurationSeconds` (3600,
60 minutes), including reserved servers; normal world durations are unchanged.
The existing loader, scenario and ambience pipeline still runs. Only
the first entry supplies arrival/return positions; all other entry variants remain
available for inspection. Normal assembly and its validation contract are unchanged.

At path length 5 a layout of 256-stud pieces spans about **1536 studs** end to end;
at today's default of 8, about **2300**. Players run at 15 studs a second there
and sprint at 23.85, so that is roughly 95 to 155 seconds of a 720-second
expedition without detours. The rest is combat and exploration.

It was 4096 studs until the kit went to a uniform 256 on 2026-09-22. **There is
slack in that, and `PathLength` is the knob that takes it up** — the traverse
test asserts a relationship, not a number, so a longer path is a content change
and nothing re-derives. Worth retuning once a real piece has been walked, not
before: how long 256 studs of authored forest takes to cross is not the same
question as how long it takes to walk across an empty blockout.

`PathLength` is the knob, and since 2026-09-16 it is **content**: a world sets
`MapPathLength` and falls back to `GameConfig.Expedition.PathLength` when it
does not.

A test asserts traverse stays under 35% of expedition duration **per world**,
so an expedition can never quietly become a corridor simulator. Note the shape
of that rule: it is a *relationship*, not a number, which is what lets a world
pick its own duration without anyone re-deriving a map size to match.

**The same relationship guards a prebuilt world**, where there is no
`PathLength` to turn — the knob is `PrebuiltMap.Scale`, and the tests assert
the scaled traverse fits inside the duration, that an island stays at least as
roomy as a hub district platform, and that a doorway is grand rather than
absurd. *(No world is prebuilt today; this is the history of the rule.)* Ethereal
Scape's first delivery was ~10× oversized: 10,278 studs and
642 seconds against a 300-second expedition. `Scale = 0.1` fixed the arithmetic
and read too small on the ground, so the modeller rebuilt the scene at play
scale — 2,277 studs, 71 seconds one way, `Scale = 1.0`.

That round trip is the argument for the second and third assertions. The first
one alone is satisfied by *any* sufficiently small scale, and "the walk fits"
is not the same claim as "this is a place".

**Retries are expected, not a smell.** A path can fold back and collide with
itself; that is seed-dependent. Measured with 5 attempts:

| Path length | Success |
|---|---|
| 3 | 300/300 |
| 4 | 299/300 |
| 5 | 293/300 |
| 8 | 295/300 |
| 10 | 283/300 |

Assembly is **deterministic**: the same seed always produces the same map, so an
expedition can be replayed for debugging or exploit investigation — which is
what addendum §A4 asks for with per-expedition seeding.

---

## The layer above: what happens in a room

**This document is about where pieces go. It is deliberately not about what
happens in them** — that is the scenario layer, `PROTOTYPE_BUILD_SPEC.md` §7.3,
and the separation is the point:

```
RUN SEED → CHUNK SELECTION → CONNECTION VALIDATION → SCENARIO SELECTION → …
              ChunkCore            ChunkCore              ScenarioCore
```

`ChunkCore` knows nothing about scenarios and `ScenarioCore` knows nothing
about geometry. A chunk declares `Supports` — what it *can* host — and the
generator intersects that with `Content/Scenarios`. So the same Ridge Overlook
is an ambush on one seed and a shrine on the next, and **the first 11-piece kit
produced 50 distinct chunk/scenario rooms** in the measurement below.

That is why the piece count in a kit matters less than it looks: model count is
not content count.

---

## Production materialization - 2026-10-01

`ChunkCore` still solves layout/connectivity/overlap without changes. After success,
`ChunkAssetCore` enumerates only this seed’s AssetKeys, including attached rooms.
A server-owned `AssetPreparation` cache prepares unique role-aware templates with
single-flight and six bounded workers. ChunkLoader places their clones and existing
authored collision. Only safe visual-only imports bypass AssetService; SC/ES
authoritative geometry retains Precise and existing art calibration. VV’s full
30-chunk yaw/collision catalogue passed the production comparison. Presentation
anchors are cached/deferred through the existing remote contract.

See [GENERATION_MIGRATION.md](GENERATION_MIGRATION.md) for evidence, reversibility,
manual gates and proposed 5-8 chunk designer collision/enemy-marker contracts.
No automatic proxy migration or enemy spawning was implemented. Keep rollback
assets until owner traversal and published-server validation pass.

## The geometry contract

**Multipart art (owner-directed, 2026-09-30).** A chunk may contain multiple meshes, each under
10,000 triangles, while remaining one generated room. Optional `ChunkDefinition.MeshParts` records
each mesh asset, dimensions and offset from the complete bounds centre in imported mesh axes.
`ChunkLoader` assembles the meshes, calibrates and rotates them together, and uses a whole-chunk
blockout if any required mesh is unavailable. Existing single-mesh chunks retain their loading path.
This changes the art delivery contract, not chunk selection, sockets or overlap rejection.
CI's `tests/check_chunk_loader.py` compares the existing loader path against the pre-multipart revision:
all 30 Verdant Valley, 36 Sky Citadel and 41 Ethereal Scape entries through their single-mesh path, at four yaws, in normal
and catalogue modes, with loaded/placeholder/failed/recoloured assets and repeated cached placements.
It also checks multipart offsets at all four yaws and atomic fallback after a component load failure.
Optional per-component `CanCollide` defaults to true; ES small foliage declares false and also
opts out of queries/touches. Structural geometry remains solid. The tests check both collision
defaults and this opt-out; no world-specific loader branch was added.
These are API contract checks using controlled raycast results; Studio still owns collision/physics checks.

**Cliff Passage seam topology cleanup (2026-09-29):** removed 173 unused wire
edges left by terrain face stitching. All surface faces, colors, complete cliff
meshes, transforms and collision remain unchanged. The current terrain has zero
loose edges and zero open boundaries; owner viewport review remains pending.

**Cliff Passage final color/mesh correction (2026-09-29):** owner clarified
that both upper shoulders and all four end connections must match green grass.
Each cliff mesh is again fully faced, rock colored and closed; buried caps sit
below terrain to avoid overlap. This supersedes the incomplete cliff shell and
brown shoulder/end interpretation recorded below. Owner review remains pending.

**Cliff Passage owner-adjusted join repair (2026-09-29):** the fresh live
reference is `VerdantValley_Cliff_Seam_Input.blend`. The current source stitches
the ridge cut boundaries, closes missing end faces and removes duplicate cliff
front/top faces where the terrain supplies the surface. Owner cliff transforms,
path faces, sockets and collision remain unchanged; exposed banks use `VV_Earth`.
Owner Blender review and Studio/export validation remain pending.

**Cliff Passage ridge source revision (2026-09-29):** only its two long local
X ±87 / |Y| 30–55 grass/rock strips were rebuilt as flat planar bands with two
broad rises and one shallow dip each. The existing cliff meshes share those
crest stations. Socket regions, all path faces and collision are unchanged;
affected ground-attached scenery was only reseated vertically. Current authoring
source is `VerdantValley_Cleanup.blend`; owner visual and Studio/export review
remain pending before replacement of the earlier one-chunk visual export.

**Current Verdant Valley collision architecture (2026-09-30):** all 30 chunks
use saved separated structure, solid/nonsolid props and dedicated walk collision.
`VV_COLLISION.rbxmx` contains 29 named child templates with 3,915 MeshParts,
including Cliff Passage (66) and Cutbank Ford (137). Stone Sentinels uses its
separate 118-part merged template: 4,033 active colliders in total. The original
202-part Stone template is rollback material, outside the active selection.
`CollisionTemplate` lookup disables visual terrain collision only when the named
model is found; cloned colliders rotate with each chunk's calibrated art frame.
ChunkLoader sets the clone's transparency and physics flags at runtime.

The prop library contains 823 meshes: 30 solid groups, 30 nonsolid groups,
746 canopies and 17 specials. The 39 colliding placements are server-owned
Static/Tier 1 props; nonsolid groups and canopies remain client ambience.
Saved per-chunk yaw and placement corrections are authoritative. Old exporter
or collision-generator defaults cannot reconstruct this production snapshot.

The 28-template generation reports, Stone pilot and first Cliff candidate below
in the import history describe earlier iterations. Current counts come from the
refreshed export ledger and saved templates. Run the read-only collision verifier;
serialized physical configuration without explicit fidelity tokens requires
Studio inspection and traversal after Rojo sync. Retain earlier assets until
those checks and CI establish safe replacement.

The layout rules above are about *data*. The rules below are about the *art*,
and they are the ones that are expensive to discover late.

**The full brief is [`CHUNK_AUTHORING.md`](CHUNK_AUTHORING.md)** — read it
before modelling. The three rules that everything else hangs off:

### 1. The origin is the middle-most point of the chunk

Centre in X, centre in Y, centre in Z. Not a corner, not the middle of a side,
not the Blender world origin.

`ChunkLoader` places a piece by putting its origin at the centre the assembler
chose, and `ChunkCore.overlaps` rejects collisions against centre ± half-size
boxes — so any other origin lands the art half a chunk from where the generator
believes it is. Worse, `Yaw` is derived from the socket pair, so **every piece
gets rotated 0/90/180/270 depending on the seed**, and rotation happens about
the origin. A centre origin spins the piece in place; a corner origin swings it
a whole chunk-width sideways, by a different amount for each yaw. It is not a
constant offset anything can correct for.

### 2. Every chunk is independent

Nothing crosses a boundary, nothing depends on a neighbour, every piece reads
alone and at four rotations. The piece next to it is a different piece next
seed. Art that cannot meet that is a map, not a kit — ship it as a
`PrebuiltMap` instead (`assets/rbxm/maps/README.md`).

### 3. Chunks do not join on any side — only at sockets, only by Kind

An edge with no socket is a wall to the generator; nothing is ever placed
against it. Two sockets join only when their `Kind` strings match exactly, and
each join consumes one socket from each side. Which means **every socket of the
same `Kind` must be physically interchangeable across the whole kit** — same
opening width, same ground height, same approach — because the seed decides
which two meet.

Author a socket on every side the art leaves genuinely open, and none on a side
it closes. The generator makes a seeded pick among valid exits, so extra sockets
do vary a run. The critical path uses two sockets per piece; a spare one grows a
branch, takes a side pocket, or is sealed with a `CAP` in a world that has them
(see *Exits, side pockets and caps* above).

### 4. Openings need level ground; the rest of the perimeter does not

Pieces butt together edge to edge, so **where a piece connects, the ground must
arrive at that opening level and at the same height on every piece in the kit**
— otherwise the join is a step or a gap.

That constraint applies at the openings and nowhere else. The rest of the
perimeter can cliff off, be walled, run into dense trees or roll however the
art wants, and a piece does not have to be connectable on all four sides.

**This was originally written as a kit-wide flat band along every edge, and
that was wrong.** Handed to a modeller it flattened the terrain to the
boundary on all four sides and produced a putting green — the rule was doing
far more work than the join needed. The join needs level ground at the
openings. Everything else was over-specification, and
`CHUNK_AUTHORING.md` is now scoped to what actually breaks.

---

## Authoring a kit — checklist

1. **Pick one size for the kit.** Verdant Valley uses **256 × 256 for every
   piece**, with sockets at the edge midpoints — one number for the modeller to
   build against rather than a table of eight. Size it against the 5-stud
   character, not against a floorplan: 256 is about 51 character-heights, which
   reads as a clearing. Two earlier iterations came back at ~100 studs (too
   tight to read as a place) and ~1024 (so open that the scatter vanished into
   it), which is how 256 was arrived at. Differently-sized pieces are legal and
   the assembler handles them; one size is simply easier to author to.
2. **Decide your Kinds first.** At minimum one connective Kind and one the
   arena accepts. The arena Kind is automatically reserved. **Do this before
   any modelling** — it is what decides where each piece's openings go, and
   re-cutting openings on a finished kit is the expensive version of this
   conversation.
2b. **Aim for 12–16 pieces.** The variety of a run is the variety of the kit;
   8 starts to repeat itself. (The live kits hold 30, 36 and 41.) Extra pieces are variants of the existing roles —
   several meadows, several groves — weighted so one is common and another
   rare, not new roles.
3. **Two sockets minimum** on anything `PATH` or `COMBAT`, or the path
   dead-ends. Validation rejects this.
4. **At least one `ENTRY` and one `BOSS`** per world — that is all the schema
   requires. More of either is legal and gives a run two different arrivals or
   two different arenas. Verdant Valley has two entries and Sky Citadel two
   arenas.
5. **`MaxPerLayout`** on anything that should feel special.
6. **`SizeX/Y/Z` must be honest** — they drive collision rejection. Too small
   and pieces interpenetrate; too large and assembly fails needlessly.
7. **At least one `SIDE` pocket** — Biome Blueprint §6 checklist asks for one;
   it is a floor, not a ceiling. It needs a piece with 3+ sockets to hang off,
   and the schema refuses a kit that declares a pocket without one.
8. **`CAP` pieces if any piece has more openings than a path can spend** — an
   intersection strands a mouth on most seeds, and without a cap that mouth
   opens onto nothing. A cap has exactly one socket (the schema enforces it)
   and, like any other placeable piece, declares `Supports`: it is a dead end
   you can walk into, not a wall. Author more than one so a map with two loose
   ends does not end the same way twice.
9. **Author the geometry against [`CHUNK_AUTHORING.md`](CHUNK_AUTHORING.md)** —
   origin at the chunk's centre, one FBX per chunk, an opening at every socket.
10. Run `./tests/run.sh`. The kit is validated at boot too; a broken kit stops
   the server rather than shipping a broken expedition.

---

## Known limits, named rather than discovered later

- **Collision rejection is XZ-only.** `ChunkCore.overlaps` ignores Y entirely,
  so a path that climbs and folds back over itself is rejected as colliding
  even though it would clear in three dimensions. Sockets *do* carry `OffsetY`
  and the placement maths honours it: Ethereal Scape's kit climbs and descends
  with it, while Verdant Valley and Sky Citadel stay level. **A kit that folds
  back over itself still needs collision fixed first**, and the blockout loader
  joins chunks flat.
- **Pathfinding validation is still missing** (below). Two pieces can be
  non-overlapping and still not walkable between.

## What is deliberately not built yet

- **Enemy population** — `EnemyTags` are declared but unconsumed
- **Encounter and reward configuration** — a scenario plan says a room is an
  Ambush; nothing spawns it. Build spec §7.3 draws that line deliberately
- **Pathfinding validation** (addendum §A4 step 4) — a spawn→boss reachability
  pass before letting players in. Collision rejection is not the same thing:
  two pieces can be non-overlapping and still not walkable between.
- **Terrain** — addendum §A3 wants voxel terrain for macro landscape with
  MeshParts for designed objects. Chunks currently assume MeshParts only.

---

## Adding a new world's kit

1. Author pieces in `assets/source/worlds/<world_id>/`, one `.blend` per
   piece, to `CHUNK_AUTHORING.md`
2. Add manifest entries (`PLACEHOLDER` is fine)
3. Add `src/shared/Content/Chunks/<World>.luau` returning a list
4. Run the tests

No System changes at any point. That is the prime directive holding:
**systems are reusable, content is data.**
