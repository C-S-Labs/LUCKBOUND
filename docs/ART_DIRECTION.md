# LUCKBOUND — Art Direction Brief

> Emberfall consolidation note (2026-10-08): Emberfall accepted grassland/scenery and settlement/castle structural references are consolidated without visual changes. Current design/source authority is assets/source/worlds/emberfall/PRODUCTION_HANDOFF.md. Castle B is the architectural baseline; A is its catastrophe derivative; both are whole oversized finale chunks. AreaII production remains HOLD.

How to describe the look so it becomes code, and where authored art plugs in.

Detached ES miniboss arena now uses a 114 × 114 clear combat floor, 60.9-stud ceiling,
side colonnades connected to roof capitals and six shallow celestial ceiling murals in
coffer bays. Gold halos/rays and crystal-eye motifs on indigo match the shrine language;
new detail remains above or outside the fighting space.

Latest ES connector finish: 2-stud lower-corner chamfers form matching socket profiles,
retaining the flat common bottom and flush seam. Safety walls are now 64 studs high,
with actual mouth crossings removed; this supersedes earlier 32-stud authoring values.

ES animation assets: mounted light surfaces, portal effects, suspended chandelier and
tree crowns are separate props with local pivots; retain exact rest positions. Safety
walls are separate collision-only groups following walkable boundaries with socket mouths
open. Future boundary visuals animate separately; do not move collision with them.

ES connecting mouths use full-width, full-depth vertical socket faces beneath their
decks so paired chunks meet flush. Keels taper inward toward their island, with flat
facets and a restrained 0.22-stud single-segment bevel away from socket seam planes.
Do not smooth underside normals globally or round the shared joining face.

Ethereal shrine room review (2026-09-30): faceted ivory/gold architecture with restrained
window tracery, clear central fighting floor and a recessed vault alcove. Portal surfaces,
light crystals and vault door remain separate animation props; opaque vestibule backing
hides sky. Preserve owner-authored scene edits. Blender portal emission animation is a
preview, requiring Roblox controller hookup; no automatic save/export. See ETHEREAL_SCAPE.

---

## The approach

**You describe, it gets built procedurally, meshes come later.**

Every visual lives in data:

| File | Holds |
|---|---|
| `src/shared/Content/Hub/Crossroads.luau` | Theme palette, lighting, the Fate Engine and four districts, islands |
| `GameConfig.HubLayout` | Named position anchors and hub dimensions |
| `GameConfig.Portal` | Every PortalRig tunable |
| `src/shared/Core/UITheme.luau` | Fonts, colours, radii for every screen |
| each world's `Environment` | Per-biome ambient, fog, brightness, clock |

`HubBuilder` reads that data and generates geometry. **It contains no art
direction at all.** If changing how something looks requires editing
`HubBuilder`, the schema is missing a field — that is the bug, not the look.

### The mesh seam

Every swappable piece exposes an optional `MeshId`. While `nil`, the builder
generates primitives. Set it and the builder uses the mesh at the same position,
scale and pivot:

```lua
FateEngine = {
	-- ...
	MeshId = "rbxassetid://1234567890",  -- ← one line, nothing else changes
}
```

Authored art replaces blockout **one piece at a time**, no flag day. A test
enforces that the seam exists on every swappable piece.

`HubBuilder` also skips generation entirely if `Workspace` already contains a
`Crossroads` — hand-authored geometry always wins over blockout.

> Mesh uploading is covered in `ADDENDUM_ASSET_PIPELINE.md`. It was out of scope
> when this was written; three world kits and the hub have been uploaded since.
> The open-world continent has **not**: the owner's rule there is "build it,
> don't upload" (`world/OPEN_WORLD.md`).

---

## What exists now

The Crossroads, laid out on the Biome Blueprint §2 compass. The authored hub (v2) is live: each district is a mesh
prefab, and the blockout below is only the fallback. It was brightened on 2026-09-24. Positions are
`GameConfig.HubLayout.Anchors`.

| Zone | Position | What's there |
|---|---|---|
| Centre | (0,0,0) | The Fate Engine. Rolling and expedition entry both happen here |
| North (−Z) | (0,0,−200) | Hall of Legends, shown as Hall of Champions |
| East (+X) | (200,0,0) | Discovery Archive |
| South (+Z) | (0,0,200) | The Shop. Its Id is still `EXPEDITION_GATE`; the old gate is gone (build spec §7.8) |
| West (−X) | (−200,0,0) | Training Grounds |

The fifth blueprint zone, the Global Observatory, was cut on 2026-09-17.

**Sky traffic (2026-10-05).** The flying boats and ship docking are gone, replaced by the sky creatures: ten
designs plus the whale, flown by class profile (`Core/FlightCore.luau`, `Controllers/SkyTraffic.luau`, data in
`Content/Hub/SkyCreatures.luau`, tuning in `GameConfig.HubLayout.V2.SkyLife`). The design, the rules and every
decision are in `docs/design/SKY_ECOSYSTEM_CONTRACT.md`. The earlier docking design (galleon/carrier berths on
backdrop islands) is recorded only in git history.

**Rescaled twice.** The hub went to 10× its original size on 2026-09-16, then to half of that on 2026-09-21
(`WORLD_SCALE = 0.5`). Instance counts in older notes predate both; the current one prints at boot.

Scale is set in two places and they must move together: `GameConfig.HubLayout`
(dimensions) and `GameConfig.Scale.WalkSpeed` (traversal). Changing one without
the other breaks the 20-second budget, and a test will say so.

### The PortalRig

Expedition entrance/exit meshes use `RiftRig` (build spec §7.8). Their source coordinates are studs:
import at **Scale Unit: Stud / Scale: 1.0**, with `RiftHalo` heights of 15 and 21 studs respectively.
Their generator welds and triangulates closed shells before calculating outward normals, and verifies the
FBX round-trip dimensions and topology. Ground scar sheets face upward; motion and light remain in code.
The owner verified Blender geometry and Studio proportions and delivered both prefabs on 2026-09-30.
`GameConfig.Rift` records each asymmetric Scar's registration offset so the tear seats at the requested origin;
scale remains 1. Gameplay motion and deck seating still need TESTING Test C2c. The shop stays in the south
district; prototype expedition-gate geometry/behavior is removed from fallback builds.

One shared component, instanced per use and reskinned by rarity colour only —
never duplicated per biome. It is the Fate Engine's rig today, at
`GameConfig.Portal.FateEngineScale`. The Expedition Gate that also used it is gone,
and expedition doors use `RiftRig` instead (above).

Carries the **2.5-second spin-up**, which Blueprint §1.3 calls the single most
important UX beat. The reveal banner can never appear before it completes;
enforced by test.

---

## What to describe

Plain prose is fine — no numbers or hex codes needed.

### 1. Hub lighting (tuned 2026-09-24; kept for the questions)

It was a deep dusk that was hard to see. Now it is a readable purple dusk: `ClockTime 5.7`, brightness 3.1, fog
700→4400. The values live in `Crossroads.Theme`.

- Should it be **readable** (raise ambient) or stay **moody** (add local lights instead)?
- Is the mood *sacred*, *abandoned*, *humming with machinery*?
- Is the Crossroads **old** — ruins someone else built — or **actively running**?

### 2. The reveal moment ⭐⭐ (the whole game, per §25)

Now: screen dims to 60%, world names flash past, scramble into symbols as they
accelerate, then a card fades in with rarity, world name and flavour. Total wait
is `RollBuildupSeconds` + the rarity's own reveal duration — 3.7 s for a Common,
6.7 s for a Mythic.

- Build-up **tense** (slow, quiet, dread) or **exciting** (fast, building)?
- When should the player *suspect* it's rare — early (colour shifts) or only at the last frame?
- On a Mythic: does the world stop? Screen shake? Sound cut out?
- Is the result a **prize** (celebratory) or a **destination** (ominous)?

### 3. The Fate Engine

The fallback rig is a PortalRig — segmented gold outer ring, neon inner ring,
ForceField plane, 8 rune plates, floating crystal shards.

- **Machine** (gears, pistons) or **artifact** (stone, runes) or both?
- What does it do **at rest**? What happens **when you roll**?
- How does a Common roll differ visually from a Mythic?

### 4. Placeholder text

Flavour lines, result-card copy, zone labels. All in data — world `Flavor`
fields and `FateRoll.luau` strings.

### 5. Biomes

Verdant Valley, Ethereal Scape and Sky Citadel have live kits. Emberfall and Astral Reach are designed and have wired
lighting, but no kit in the game. Hollowfen, Azure Coast, Sunscar and Frostveil have land and towns in the open-world
place only: **no schema and no dungeon kit**. Each world's look is in [`biomes/`](biomes/README.md).

**Sky Citadel now has its section: [`biomes/SKY_CITADEL.md`](biomes/SKY_CITADEL.md)**
(2026-09-22) — a white futurist castle on floating islands, its palette, its
props, and a chunk kit that is now 36 pieces. What follows is kept for the record: the
Biome Blueprint never drafted it
(§7.4 lists it as a reserved slot), its lighting values were invented, and it
needed a real section before worlds became enterable. It has one now.

---

## The house style — low poly, one palette

**World-specific revision, owner-directed 2026-09-30:** Ethereal Scape now uses the
Ascendant as its finish reference: smooth ivory/gold forms, rounded architectural
edges and sweeping filigree, with deliberately faceted crystals. This supersedes
the flat-only world treatment below for ES; it does not change the hub. Geometry
remains economical, with extra segments where silhouettes or edge highlights benefit.
Keep socket rims and walking surfaces exact. Island undersides and gold terrain skirts
remain faceted; soften selected edges instead of interpolating every terrain normal.
Add restrained trim to rounded floors, columns and structures, leaving paths clear.
The throne uses curved geometry with flat facet shading, fitted arm supports and a seated cushion, with a
symmetrical faceted crystal eye. Bridge junctions must use fitted deck/support ends,
not suspended filler wedges. Ground path decals terminate at the complete bridge cap
boundary, never cover its planks. Floor trim crossing paths, decks or solids is removed;
glass receives no intersecting shaft trim. Sky Citadel needs a separate matching pass against
the Winged Sentinel after ES review; VV and other maps remain unchanged.

The owner waived ES triangle budgeting for the edited scene (the chandelier's
explicit under-10k requirement remains). Reversible ES_ARCH_SOFTEN bevel and
ES_ARCH_NORMALS modifiers must be evaluated when exporting, preserving vertex
colours and authored split normals. Recompute final bounds/offsets from evaluated
meshes and verify Studio rendering/physics before replacing the current exports.

**Owner-directed, 2026-09-17.** Every authored asset in the hub is **low poly
and flat shaded**, and every asset draws from the one palette below. The hub has
to read as a single place built by a single hand, not a gallery of pieces that
happen to stand near each other.

This is a *style*, not a budget. A mesh can be cheap and still be wrong here:

**Chunk mesh budgets (owner-directed, 2026-09-30):** each exported mesh stays under 10,000 triangles;
an assembled chunk or temple may exceed that total by using aligned component meshes. Keep a
mostly low-to-mid poly look, leaning low poly. Spend geometry on silhouettes, readable architecture
and useful detail. Splitting a mesh does not justify smoothing the whole world or adding surface noise.

**ES Studio repair, 2026-09-30:** terrain tiers share their actual rim vertices and form closed,
outward-facing shells. Thin roofs and animal surfaces must also be closed; floor inlays alone
may be single-sided. Check renders with backface culling enabled. Bridge slopes start outside
the complete rim, doors face the player's approach, and small foliage exports separately with
collision disabled. Spend extra detail on fluted columns and the ruler's throne, rather than
more scattered objects. Prayer kites are removed at the owner's request.

| | Low poly | Merely optimised |
|---|---|---|
| Shading | **flat** — every facet visibly its own plane | smooth, normals interpolated |
| Curves | resolved into a countable number of flat faces | approximated finely enough to look round |
| Surface | one flat colour per material | textures, veining, roughness variation |
| A cylinder | 12–16 sides you can count | 64 sides you cannot |

**Flat shading is not optional.** A low-poly mesh with smooth shading does not
read as stylised — it reads as a high-poly mesh that went wrong. Shade Flat in
Blender, and let the facets catch the light.

**No textures anywhere in the hub.** No image maps, no roughness, normal or
metallic maps, no `SurfaceAppearance`. Colour comes from flat material colour
only. This is partly style and partly mechanics: a `SurfaceAppearance`
**overrides a part's `Color`**, and rarity reskinning works by setting `Color`.
A textured portal ring is a dead portal ring.

Ethereal Scape v2 is already built this way, so the hub matching it is what
makes the game look like one game.

**Cliff Passage continuous rock surfaces (2026-09-29):** owner-directed reconstruction supersedes modular structure and selective refinement. Each exposed wall is one welded irregular surface: 41 broad polygons, eight staggered interior vertices and two unequal broad depth changes. No extruded modules, rectangular patches or seam-cover slabs. Exact original seam samples and ridgeline preserved; terrain, path, props, transforms, sockets and collision unchanged, with 7,911 unrelated-object hashes matching. Ten views inspected: both passage directions, player stations, overhead, both overview sides and close range. Source saved; owner Blender and eventual Studio/export/walk checks pending. Keep `VerdantValley_Cliff_Continuous_Input.blend` until validation.

**Cliff Passage selective refinement (2026-09-29):** softened three of eight secondary formations at unequal strengths, preserving strongest masses and all topology. Only 312 of 3,765 vertices moved inward (maximum 1.670/1.269 studs); materials, terrain, transforms, collision and 7,911 other objects unchanged. Four paired player-height views reviewed. Source saved; owner Blender and later Studio/export review pending. Keep `VerdantValley_Cliff_Selective_Input.blend` until validation.

**Cliff Passage major rock structure (2026-09-29):** supersedes the shallow face-detail pass below. Four uneven structural formations plus a broad recessed bay per wall; buttresses meet the base, with tilted plates and short shelves. New forward changes capped at three studs; recesses avoid the existing earth bank. Five eye-height stations per wall, entrance/exit and both overview sides inspected; 14 final saved-source renders match the candidate. All 7,911 other objects, materials, transforms, path, corrected upper silhouette and collision unchanged. Nearest formation stays 25.58 studs from route center and outside the path material. Source saved; owner Blender and eventual Studio/export/walk checks pending. Retain `VerdantValley_Cliff_Structure_Input.blend`.

**Cliff Passage exposed-face detail (2026-09-29):** only cliff_01/02 shaped with four broad asymmetric folds each and a shallow uneven ledge. Maximum projections under two studs; terrain, ridgeline, path, props, collision and 7,911 other objects unchanged. Overview and both passage views inspected. Owner Blender and eventual Studio/export/walk checks pending. Keep `VerdantValley_Cliff_Detail_Input.blend`. Eight pre-existing cliff_02 boundary edges preserved.

**Cliff Passage material finish (2026-09-29):** terrain geometry is locked per
owner. Crossroads Copse, Windward Ridge Gate and Ancient Oak establish the shell
convention: a thin earth lip above a faceted rock rim and underside. Corrected
grass/earth spill on lower shell faces; upper grass stays green. Contrasting
GrassLight blocks on the top now use the existing Grass material, preserving
flat-shaded geometry and palette. Latest owner scene saved; visual review complete,
owner Blender and eventual Studio/export checks pending. The owner-marked remaining
upper outer-edge brown patch also uses Grass (five triangles); lower earth lip retained.

**Cliff Passage final color/mesh correction (2026-09-29):** owner clarified
that both upper shoulders and all four end connections must match green grass.
Each cliff mesh is again fully faced, rock colored and closed; buried caps sit
below terrain to avoid overlap. This supersedes the incomplete cliff shell and
brown shoulder/end interpretation recorded below. Owner review remains pending.

**Cliff Passage dirt banks (2026-09-29):** the exposed transition from grass
to passage now uses the existing `VV_Earth` palette material, including bank ends.
Shared-surface repairs retain the broad angular crest and add no disguising rocks
or dressing. The owner-adjusted scene is the reference for later review.

**Cliff Passage ridge revision (2026-09-29):** its two long grass/rock edges now
use broad, piecewise-planar profiles: two rises with a shallow dip, rather than
frequent alternating triangular teeth. Flat shading and existing palette remain;
the rebuilt exposed-face join has no descending grass wedges. This is a local
silhouette correction in `VerdantValley_Cleanup.blend`, with owner review pending.

**Cliff Passage annotated-zone finish (2026-09-30):** red local-Y ±21 stays free
of new objects. Yellow strips to ±40 carry eight unequal pockets of existing
small ground-cover assets, all nonsolid; no tree/log/large-rock obstacle there.
Six linked Deep Clearing/Warden's Clearing tree assemblies and supporting rocks
now compose upper shelves and rear slopes, retaining broad negative space and
the nineteen appropriate prior additions. Owner removed the earlier oak-derived
tree copies; none remain. No new tree/prop variants were modelled. The sole
owner-permitted exception is one reusable low-poly `VV_Vine` asset (no existing
hanging asset was available), instanced three times on one wall and twice with
shorter lengths on the other. Full foliage/prop bounds protect red; terrain,
cliffs, ridgelines and all 7,916 existing objects are unchanged. Saved-source
views reviewed; owner Blender and eventual Studio/export checks pending.

### Natural things grow in patches, never in geometry — universal rule

**Owner-directed, 2026-09-27**, after Ethereal Scape's Three-Trees fork put ten
identical mushrooms in a perfect circle: *"Right now they plainly just form a
circle ring … this looks unnatural."* It applies to **every world and every
kit**:

- Mushrooms, flowers, grass tufts, rocks, crystals and anything else meant to
  look *grown* are placed as **clumped patches** — a few uneven clumps, each a
  big parent with smaller offspring — with **size, shape and colour mixed**.
- **Never** a neat ring, grid or row of identical copies, unless the piece's
  design *deliberately* calls for one (a fairy ring, a tended crop row, a
  ceremonial circle of stones). A deliberate one is still made ragged: uneven
  radius and spacing, a gap, a stray outside the line.
- Built things (colonnades, waystone circles, balustrades) may be regular —
  that regularity is what makes them read as built.

Ethereal Scape's `mushroom_patch()` (`es_features.py`) is the reference
implementation; port it when another world needs the same.

### No built-in Roblox materials

> **Under review, not changed (2026-12-25).** The owner asked for the detail of a scene with real leaf, stone and earth surfaces. One sample in the isolated
> open-world place uses Roblox's own materials (`props/city_wayhaven_garden.py`, and `/looks`). Until the owner decides, the rule below holds everywhere else.

**Owner-directed, 2026-09-18.** Every surface in the hub is `SmoothPlastic`.
Not `Marble`, not `Slate`, not `Basalt`, not `Metal`, not `Glass`.

Roblox's material textures are photographic grain, and grain fights flat-shaded
low-poly geometry — it adds surface noise to a style whose whole premise is that
facets and colour carry the read. The palette is meant to do the work on its
own.

It is also cheaper. `Glass` in particular is expensive on the phones the §6
checklist budgets for, and six floating crystals were using it.

**The exceptions are light, not surface:** `Neon` for emissive parts and
`ForceField` where a shimmer is wanted. Those are shaders, not textures.

Enforced by test for the Fate Engine's paint table.

> **If a future model is authored expecting real materials**, this is the
> decision to revisit — the point is consistency across the hub, not a hatred
> of `Marble`. Revisit it deliberately and change it here, rather than letting
> one asset drift.

### Colour is applied in code, not baked in

Authored meshes arrive **grey** — Roblox imports untextured geometry with no
colour, and untextured is exactly what this style asks for. That is not a
failure to fix in Blender; it is the pipeline working.

Colour is two per-part Roblox properties, `Color` and `Material`, neither of
which needs UVs. They are set from a **paint table in content**, keyed by part
name with longest-prefix matching (see `Crossroads.FateEngine.PrefabStyles`
for the Engine and `Crossroads.Shell.Styles` for the hub itself, 184 keys
across 225 parts). So recolouring an authored piece is a data edit and a
rejoin — never a re-export.

**Longest prefix wins, and the trailing underscore is the tool for it.**
`Plinth_SideBand` can be gold while `Plinth` stays marble, because the longer
key matches first. The same trick is what keeps a district's dressing separate
from its platform: `District_Shop` is the deck, and `District_Shop_` is the
catch-all for everything mounted on it. Without that second key a part the
table forgot would silently inherit the deck's entry — including its
collision.

### Collision is part of the paint table, and it is the dangerous part

An imported `MeshPart` arrives with **no baked `PhysicsData`**, so Roblox
generates its collision hull on load at `Default` fidelity. `Default` is
coarse, and coarse means **it fills small openings**.

That matters because a Blender export routinely merges many separate objects
into one mesh — a colonnade of eight columns, four archways, a pair of
flanking statues, a parapet that rings a plaza. Each of those is one
`MeshPart`, and a filled hull across it is an invisible wall exactly where
players walk.

So the rule is:

> **Collision and fidelity are decided together, never separately.** A single
> solid volume — a floor, a deck, a stair flight, a pillar, a rock — collides
> at `Default`, which is cheap and exactly right. A mesh with openings that
> matter — an arch, a colonnade, a balustrade, a ring wall — collides at
> `PreciseConvexDecomposition` or not at all. **`CanCollide` on its own, on a
> mesh with a hole in it, walls off a route.**

`PreciseConvexDecomposition` is a real runtime cost, computed at load and
cached per mesh asset, so it is spent deliberately rather than granted by
default. In the Crossroads it is on 30 parts of 225.

**And it is set in the asset file, never from a script.** `CollisionFidelity`
is plugin security, like `MeshId`: assigning it at runtime throws, and that
exception is fatal to whatever was building at the time — it cost an entire
hub at boot. Bake it into the `.rbxmx` as
`<token name="CollisionFidelity">3</token>`; content declares what it should
be and `PrefabLoader` warns when the file disagrees.

This is also why `CanCollide` defaults to **off** in `PrefabLoader` and
content turns it on: the failure mode of forgetting is a part you can walk
through, not a world you cannot walk in.

**Both halves of that rule cost a playtest to learn.** The first authored hub
shipped with collision on only the unambiguous solids and everything else
pass-through — safe against invisible walls, and it produced the opposite
complaint: players sank into the flanks of district platforms and walked
through railings. Neither half is optional.

Roblox's built-in materials give stone grain, glass and neon bloom for free.
Use them instead of authoring a surface.

### The hub palette — the thematic cycle

Straight from `Content/Hub/Crossroads.luau`, which is the source of truth. An
authored piece uses these and nothing else.

| Role | RGB | Reads as |
|---|---|---|
| Marble | `226, 221, 234` | pale lilac-white — the dais, the plinth, every floor |
| Marble trim / gold | `230, 178, 74` | the one warm accent; use sparingly or it stops being an accent |
| Plaza stone | `58, 52, 76` | deep dusk purple — the ground plane |
| Walkway stone | `78, 70, 98` | one step lighter than the plaza |
| Dark stone | `64, 58, 78` | the outer portal ring, heavy structural pieces |
| Rune slate | `88, 82, 104` | grey-violet, for carved detail |
| Mint neon | `124, 245, 224` | the rune inlays and `UNKNOWN` glow |
| Dimmed inlay | `68, 135, 123` | mint neon, knocked back for emissive surfaces — see below |
| Deep teal | `27, 75, 74` | the Discovery Archive's own hue, the only district with one |
| Sand | `107, 104, 98` | the Training yard floor |
| Marble in shadow | `196, 190, 208` | balustrades and railings against a pale deck |
| Torch light | `255, 176, 92` | warm flame |
| Engine spot | `255, 200, 120` | the key light over the Fate Engine |

**Dark values do not survive this lighting at scale.** The first authored walk
reported gateway arches, banners, training dummies, braziers and weapon racks
as *"uncolored"* — they were painted, in `Basalt` and `Slate`, and at
`ClockTime 4.5` those simply read as black against a night sky. The palette
did not change; those pieces moved one step up it, to `Slate` and
`MarbleDim`. **When something reads as unpainted here, suspect the value
before the paint table.**

All of these are named fields on `Crossroads.Theme` — `Marble`, `MarbleTrim`,
`Plaza`, `Walkway`, `Basalt`, `Slate`, `Inlay`, `Cosmic`, `DeepTeal`, `Sand`,
`MarbleDim`. They were literals scattered through the Engine's paint table
until the hub needed them a hundred more times; **use the name, never the
triple**, so a palette change is one edit.

**Why there are two mint greens.** `Neon` emits at full `Color` and bloom
amplifies it, so the palette's `124, 245, 224` bleeds a halo across everything
near it at any real size. Emissive surfaces get the knocked-back
`68, 135, 123`; the bright value is kept for small accents — a shrine crystal,
an oculus — where the bloom is the point.

Ambient is `72, 66, 96` under a `90, 70, 140` sky at `ClockTime 4.5` — a low,
raking pre-dawn light. **Author for that.** A piece that looks right under
Blender's default studio lighting will read washed-out and flat in the hub;
check it under a single low warm key with cool purple fill.

Anything that gets **recoloured by rarity** — portal rings, portal planes,
glyphs, the Engine's crystal shards — is exported **pure white and emissive**,
with no colour of its own. The game tints those at runtime, and a colour baked
in fights it.

---

## Towns and cities — advanced and abnormal, never plain medieval

**Owner, 2026-12-24:** *"the city should be somewhat advanced, not medieval. this is a world about abnormality as the repo
describes."* This is the original vision's "stylized fantasy + cosmic mystery" applied to where people live.

**The idea (proposed, shown in Wayhaven's outline): Fate holds the city up.** A town should look as if it could not stand by ordinary means.

| Use | For |
|---|---|
| Floating pieces | towers, roofs, bridges and islands with a gap under them, held by a visible gold ring or crystal core |
| Light barriers | gates, wards and railings of light, beside or instead of iron and timber |
| Gold rings | the thing that lifts, turns or binds; slow motion, always a separate mesh |
| Crystal cores | power: at the heart of a keep, a lamp, a lift, a workshop |
| Runes | on what is powered or guarded, not as wallpaper |

**Wayhaven's building parts** (2026-12-28, `props/townhouse.py`; use these for any building there):

| Part | Built as | Not as |
|---|---|---|
| Walls | tall fitted panels with joints in line | laid stone blocks |
| Openings | one smooth frame that runs to a point, a brass line inside it | separate arch stones, a keystone |
| Windows | one clear pane, a forked brass stem, fins beside it | small panes in a grid, shutters |
| Doors | a smooth inlaid leaf with a round window; overlapping plates on storehouses | planks and iron straps |
| Lamps | a globe in the air, held by nothing, in brass claws or a crescent | lanterns on hooks |
| Corners, posts | slim pointed fins with brass cuffs | corner stones, timber posts |
| Tops | tower caps, attics and chimney rings that have lifted off and hang still; spear tips, a row of fins on the ridge | round knobs |
| Eaves, sills | tusks that sweep up; iron teeth | curls, flower boxes, bunting |

**Two schemes (owner, 2026-12-28).** Castle and upper city: pale stone, indigo roofs, gold, cold light; a house differs from its neighbour by shape. Outer
town: dusk and mauve walls, plum, mulberry and black slate roofs, bone, amber light. Never mix them.

**The two are one family (owner, 2026-12-28: red and black against blue and teal was "not similar enough to make sense").** The outer town's plum is the
castle's indigo one step round the colour wheel, darker, and both wear the same gold. There is no teal in either: `th.inner` and `th.outer` in
`props/townhouse.py` hold every set to its scheme, so draw in any of the city's colours and set `kit.grade`.

**Motion (owner, 2026-12-28): purposeful, with impact, never clipping.** Nothing bobs or spins to look busy. Wind on cloth and leaves, fire and water move.
Great works (wheels, clocks, the ghost hammer) stand still and strike together once per beat: `Strike`, `Grind`, `Slam`. A part whose foot is in stone does
not move. Run `props/check_motion.py` after adding any.

- **Do not** build a plain medieval town: timber frames, thatch, iron portcullises and bare stone keeps with nothing strange
  about them. A wall, a moat or a keep is fine as a *shape*. How it is held, lit and opened is what must be abnormal.
- **The style does not change.** It is still the flat-colour, flat-shaded low-poly house style above: no textures, one
  palette. "Advanced" is shape, light and motion, not surface detail.
- **Each biome says it differently.** The town takes its own biome's palette and trade. Wayhaven is the main kingdom, so
  it is the largest and grandest: a grand citadel, a moat and inner walls. Sizes and defences: `world/WORLD_FRAMEWORK.md` §2.
- **Castles are modelled with walkable interiors from the first mesh:** rooms, doors, stairs and floors. Walls, roofs, doors
  and furniture are separate pieces. Leave camera room: 16 studs to the ceiling, and 24 across where players fight or talk.
- **Leave room for people.** An autonomous NPC system comes later (not started). Doors open on free ground, streets connect,
  and rooms have a use.
- Anything that glows, turns, floats or opens is **its own mesh**, so it can be animated.

The towns built before this decision are plainer than this and are not rebuilt yet.

### Sized to the player (owner, 2026-12-25)

**Every player will stand 5 studs tall** (`GameConfig.Scale.CharacterHeight`), each with their own look. An avatar as it comes can be
8.5 studs, and no door fits both. Today only the world review place scales players; the live game does not yet.

Everything a player walks through, stands at or picks up is modelled for that height. The sizes and the shared pieces (anvil, bench,
barrel, bed, door, shelf and so on) are in `assets/source/world/props/fittings.py`; the table `SIZE` there wins over this one.

| Thing | Studs |
|---|---|
| Door | 4.6 wide, 8 high |
| Storey, floor to floor | 11 |
| Counter, workbench, table, seat | 2.9, 2.5, 2.2, 1.35 |
| Step | 0.62 up, 1.0 deep |
| Anvil on its stump | 2.3 |
| Sword | 3.4 |

- **Never scale a building to fill its lot.** A wider lot gets a yard or a lean-to, not a bigger door.
- **The bar is Wayhaven's smithy**, `props/city_wayhaven_smithy.py`: every room used, every tool a tool, nothing plain at arm's length.
- The "16 studs to the ceiling" above is for castles and halls. An ordinary room is one storey.
- Not resized yet: every other building in all eight towns.

---

## Current defaults

Read from `Content/Hub/Crossroads.luau` and `GameConfig` on 2026-12-24. The code wins if they differ.

| Thing | Value |
|---|---|
| Ambient / Outdoor | `rgb(104,96,132)` / `rgb(138,128,172)` |
| ColorShift_Top | `rgb(214,184,236)` |
| Fog | `rgb(96,80,128)`, 700 → 4400 |
| Brightness / ClockTime | 3.1 / 5.7 (brightness pass, 2026-09-24) |
| Marble / Gold accent | `rgb(226,221,234)` / `rgb(230,178,74)` |
| Hub diameter (playable) | 575 studs (1150 × `WORLD_SCALE` 0.5) |
| Visual extent (scenery) | 2000 studs |
| Zone ring radius | 200 studs |
| Zone platforms | 105–160 studs (four districts; the Observatory was cut) |
| WalkSpeed | 24 in the hub (Roblox default is 16) |
| Walkways | 22 studs wide, raised 0.75 (shop approach 36) |
| Portal spin-up | 2.5 s |
| Reveal total | Common 3.7 s → Mythic 6.7 s |

### Rarity colours — do not deviate

Biome Blueprint §1.1, single source of truth. **Rarity colour is a UI and portal
contract; biome palette is set dressing.** Emberfall's environment is fire-orange
but its portal ring is Rare blue. Enforced by test.

| Rarity | Hex | |
|---|---|---|
| Common | `#9E9E9E` | Verdant Valley |
| Uncommon | `#5FD97A` | ⚠️ not in the blueprint — needs sign-off |
| Rare | `#3E8EF7` | Emberfall |
| Epic | `#B24BF3` | Sky Citadel |
| Legendary | `#FFD447` | Hall of Legends |
| Mythic | `#FF7A1A` | Astral Reach |
| Unknown | `#7CF5E0` | Fatebreaks |

---

## How a description becomes code

Your prose becomes edits to `Crossroads.Theme`, the zone tables, `UITheme`, or
tween curves in `FateRoll.luau`. Then `rojo serve`, look at it, say what's wrong.
Most changes are numbers, so the loop is fast.

With the **Studio MCP** connected locally (see `TOOLCHAIN_ACCESS.md`), an agent
can also screenshot the result and iterate without you describing every tweak.

---

## Hub scale vs. the player — measured and APPLIED 2026-09-21

**Owner's test, and it is a good one:** *if the top of the torso and the
player's head can look over the shop counters, the map is properly sized.*

Measured out of `HUB_CROSSROADS.rbxmx`, at the shipped `Prefab.Scale = 2.0`:

| Prop | Raw | At Scale 2.0 | Should be, for a ~5-stud character |
|---|---|---|---|
| `District_Shop_Counters` | 3.00 | **6.00 studs** | ~3.0 (chest) |
| `District_*_Balustrade` (railings) | 3.35 | **6.70 studs** | ~3.2 (waist) |
| `District_Shop_Crates` | 14.40 | **28.80 studs** | a crate, not a house |

A Roblox R15 character is about **5 studs** tall, eyes at ~4.5. So the counter
tops sit a stud above the player's head and the railings are higher still —
which is exactly what the third Studio walk reported and what the screenshot
shows.

**Three independent human-scale props all say the same thing: the set dressing
is about twice the size it should be.** Monumental pieces (columns at 28–37
studs, the dome at 38) are fine — those are *meant* to dwarf you.

### What the number would be

`Content/Hub/Crossroads.luau` → `Shell.Prefab.Scale`, currently **2.0**.

At **1.0**, the counters become 3.0 studs (chest), the railings 3.35 (waist),
and the owner's test passes on both. That is the value the props point at, and
it is worth noting what it implies: the importer's "halved" delivery was
already right for the character, and the correction to 2.0 — measured against
the *brief* rather than against a person — doubled a world that did not need
doubling. The `assets/rbxm/prefabs/README.md` scale section is measured against
the brief and is internally consistent; it is the brief's stud assumption that
is off.

### It was applied on 2026-09-21

Owner-directed: *"shrink the ENTIRE map scale down to 1.0 instead of 2.0."*

It is one number — `GameConfig.HubLayout.WorldScale = 0.5` — and everything
that positions something on or around the authored shell derives from it,
including both prefab scales in `Content/Hub/Crossroads`. Setting it back to
1.0 restores the world exactly as it shipped.

**The test suite did the hard part.** It already pinned the couplings from the
mesh's own measurements (`RAW_RING × Prefab.Scale == ZoneRingRadius`, and three
more), so halving the shell alone failed four tests by name and each one said
which number had been left behind. Twelve failures in total, worked through
one at a time; none of them needed a judgement call about geometry, only about
thresholds — see below.

**WalkSpeed came down 32 → 24, not to 16.** The doubling existed to make an
oversized hub walkable. But the biomes were always authored at play scale, so
they were sized against 32 rather than against the oversized hub: dropping to
Roblox's 16 would turn Ethereal Scape's 95-second traverse into 142 and make
an authored map read as a hike. 24 keeps the plaza brisk (8.3s centre to
district, inside the 20s budget) and leaves the biomes as designed.

**Four test thresholds were re-derived, not relaxed.** Each had been written as
an absolute in a world that was twice the size it should be: "≥200 characters
across" became 100, "≥40 characters" became 20, the mountains' "500–1000 studs
of clear sky" became a proportion of the world, and the plaza-diameter test
stopped asserting the literal 1150 and started asserting that the plaza equals
whatever `HubDiameter` says. The guard each one exists to be is unchanged.

### Why it was not changed in the pass before

Because `Prefab.Scale` alone would break the hub. The authored districts scale
with the shell; the things placed *around* them do not — they come from
`GameConfig.HubLayout`:

- `ZoneRingRadius` (400) — where walkways run to
- `HubDiameter` (1150) — the plaza
- `SpawnRing` radius and height
- Travel landing offsets in `Content/Hub/Menu`
- Prompt reach (`UI.PromptActivationDistance`) and portal scales

Halve the shell without halving those and the walkways stop meeting the
districts, players spawn in the wrong place, and travel lands people off the
decks. It is a coordinated change to **every distance in the game**, several of
which are pinned by tests (traversal budget, zone width, prompt reach), and it
deserves to be made with somebody watching it in Studio rather than shipped
blind.

**It is a ~20-minute change when done together**, and the numbers above are the
evidence for it.


---

## Replacing the Crossroads later — the drop-in contract

**Owner-proposed and agreed 2026-09-21:** rebuild the Crossroads' structures
and level of detail properly *after* the testing phase, and drop the new
`.rbxmx` in when it is ready. Agreed, and the reasoning is worth keeping:

- **The current hub is good enough to test the SYSTEMS on**, which is what
  testing is for right now — travel, the menu, events, the sky, the ledger.
  None of those care what the buildings look like.
- **Every art change costs a re-walk.** Replacing the shell mid-test means
  re-verifying things that had already passed, for no gain to the thing being
  tested.
- **The interface between art and code is already narrow**, so a later swap is
  cheap. That is what makes deferring safe rather than merely convenient.

### What the new delivery has to keep

This is the whole contract. Anything else in the file can change freely.

| | |
|---|---|
| **The 10 contract part names** | `PrefabLoader` registers and paints by name. A renamed part is an unpainted, unplaced part |
| **`EngineReserve`** | The shell is registered from this named part, not from the model pivot — an FBX chain mangles pivots quietly |
| **The footprint it reserves** | The hub cuts its walkways to `FateEngine.PlatformRadius`; a reserve that disagrees leaves a step or a hole at the centre |
| **A quarter-turn compass** | North is `-Z` here. A delivery at `+Z` is fine — `Prefab.YawDegrees` corrects it — but it must be a multiple of 90 |
| **The collision bake** | 30 parts at `PreciseConvexDecomposition`. A fresh Studio export loses it and those parts seal their own openings. `assets/rbxm/prefabs/README.md` has the step |

### And the one thing to do differently

**Measure against a player, not against the brief.** The current shell arrived
measured to its brief, consistently — and the brief's stud assumption was
double, which is why the counters were 6 studs tall and everything had to be
halved. Put an R15 rig next to a counter, a railing and a doorway in Blender
before exporting. If the head clears the counter and the railing is at the
waist, the scale is right and `Prefab.Scale` can stay at 1.0.

### ES/SC cloud and wind review — 2026-10-01

Use current Crossroads authored cloud banks sparsely in both sky biomes, with markedly
varied depths under the islands. ES keeps pearl/lavender afternoon; SC keeps gold sunrise.
Crown wind varies gently by leaf group, with small gusts; decorative islands bob as complete
assemblies, preserving attachments. Skyrays face their travel tangent and radial movement
stays slower than forward flight. This is a Studio tuning pass, not final atmosphere acceptance.

### ES twilight revision — 2026-10-01

Owner supersedes the bright afternoon: BASE now uses18.35 orange-purple twilight,
brightness2 and exposure-0.18. Apricot horizon, violet decay/shadows and muted lavender
cloud undersides; ambient fill preserves readable combat/interiors. Prior afternoon notes
are historical. SC sunrise and Crossroads remain unchanged. Overhead accents are proposals
only: high violet wisps, a distant celestial halo or sparse constellation points.

### ES upper-air ribbons — 2026-10-01

Studio prototype implemented as client Beams through optional Environment.Ribbons.
Soft violet-to-rose smoke-textured veils at650–950studs,700–1500studs long,45–95wide;
map-wide sectors extend600studs beyond layout bounds. Each fades through its55–90s cycle,
then relocates invisibly; ends taper in transparency. Gentle lateral drift32studs/ripple14.
Count2–8 by graphics quality, capped8,12segments,10Hz update. No imported asset, collision
or particles. Current opacity0.16 remains a Studio tuning value. Review with twilight;
SC/Crossroads unchanged.

### ES readability tuning — 2026-10-01

Twilight18.35 retained. Lifted shadow fill/exposure(-0.06), density0.31/haze1.6, gentle
purple grade(246,232,255) and contrast0.075. Ribbons lowered420–620studs, width80–135,
length1000–2000, opacity0.30 to improve visibility; same2–8beam/10Hz budget. Studio retest
pending; supersedes previous visibility values, with no new assets or imports.
