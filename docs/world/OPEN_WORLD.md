# Open world and dungeon entrances

Owns the fixed continent, the Astral Realm, and how every biome connects to its procedural dungeons. Architecture is
build spec §7.9. Per-placement state is `ENTRANCE_TRACKER.csv` (204 rows, generated).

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
`require(game.ServerStorage.WorldBuilder).run()` in the command bar (about 80 seconds), then save. A later Rojo build
replaces the built map. In Play: `/go <place>`, `/fast`, `/walk`.

**How the land should be made (tested 2026-12-23; the switch awaits the owner's go-ahead):**

- **Terrain alone fails.** Past roughly 1,000 studs Roblox simplifies it into smooth blobs, at the highest quality level
  too, and adding ledges in the generator did not fix it. It is also grainy and smooth-shaded, against `ART_DIRECTION`
  ("Flat shading is not optional", "No built-in Roblox materials"), so it cannot match the Blender chunk kits.
- **Flat-shaded mesh wins.** The same heights as 1,024-stud mesh tiles, one flat colour per face, stayed crisp to the
  furthest ridge from the same viewpoint. Whole continent: 188 tiles with land, 8,192 triangles each at 16-stud
  cells (cap 10,000), 1.54 million in all.
- **Terrain stays underneath as the floor and the water.** Mesh collision is poor on big tiles (Precise: 2,954 of 4,004
  walkable points over 1 stud out at 1,024 studs; 38 of 326 at 256; 0 of 98 at 128). Terrain written to the
  mesh faces, after removing a constant offset of about 2 studs, stays within about half a stud across 5,680 walkable
  points. The tiles are therefore non-solid.
- **Terrain Editor:** last touch-ups only. A rebuild erases hand edits.
- Dungeon entrances, landmarks and hero cliffs are Blender meshes set into this land. Roads, towns and entrance
  approaches keep the surveyed height (`Freedom` grid) so authored pieces have a known floor.

Not measured: frame rate or memory of the mesh land, streaming, SLIM (needs a place saved to Roblox), phones, or walking
on the hidden floor in Play. The unshaped terrain-only map ran at 60 fps over a 2,400-stud road walk on this PC, with
about 615 MB of client terrain memory in Studio.

## Remaining scope, in order

The owner chose on 2026-12-23 to do open-world work **before** the January 31, 2027 alpha. That does not decide whether
the alpha enters dungeons this way or by roll-then-enter.

1. Continent land as mesh tiles over hidden terrain (above); owner walks EW1 for the entrance feel.
2. STAIR prototype, then RIDE, WATER and FOLD.
3. Resolve the 14 MOVE sites and re-screen each site with its own family's footprint.
4. The rest of the world foundation: towns, landmarks, roaming enemies, boss space, materials,
   and phone frame-time tests before adding motion. The study's open-ground samples are the combat greybox sites; start
   with Frostveil and Azure Coast, which have the least room.
5. Astral Realm scene, fracture event and Astral Reach.

## Updating the tracker

Edit `assets/source/world/entrances/progress.json` (key `DUNGEON_ID@SITE`), then run `python tools/build_entrances.py`.
Never edit the CSV or the generated Luau by hand.
