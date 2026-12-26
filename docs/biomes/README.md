# Biome design schemas

**One file per biome.** Each says what that world *is* — how it looks, what
lives in it, what kinds of place it is made of, and how its pieces connect.

This folder exists because the construction rules and the design of a world
were tangled together and the design lost. A single authoring document tried to
be both the engine contract and the description of Verdant Valley, and every
biome-specific number in it — piece size, how many pieces, which pieces —
arrived at the modeller as a universal law. The result was a kit built to the
document rather than to the world.

So the split is:

| Document | Owns | Changes when |
|---|---|---|
| `../CHUNK_AUTHORING.md` | What makes a chunk work in the engine at all: scale, origin, independence, one file per piece | Almost never — it is an engine contract |
| `<WORLD>.md` here | What this world is made of: its piece size, its connection types, the kinds of place in it, how many pieces | Whenever the world's design does |

**If a rule only applies to one world, it belongs here, not there.**

---

## What a biome schema covers

Six sections. A world is ready to be built when all six are filled in.

1. **Identity** — rarity, roll weight, one paragraph on what the place is. *(The weight is for the live game's player roll. How Fate
   weighs its dungeons in the open world is not decided.)*
2. **Palette, light and ambience** — the colours, lighting values and the
   world's mood, all as data in its `Environment` (see *Ambience* below).
3. **The kinds of place** — the list of piece types the world is made of, what
   each is for, and **what each can support** (the scenario compatibility that
   decides what can happen there). Together these are what decide variety: the
   pieces × what they can host, not the piece count alone.
4. **How pieces connect** — the world's connection types, which pieces offer
   which, and what that makes happen. Decided **before** modelling.
5. **Inhabitants** — enemies per piece type, the boss, and where each appears.
6. **Piece size and count** — how big a piece is in this world, and how many
   the kit wants.

**And one delivery rule for every biome:** ambient scenery (floating crystals,
books, birds, lanterns, embers — anything that drifts, flies, glows or exists
only for mood) is **never merged into the pieces**. It ships as a separate prop
library plus per-piece placements, so it can animate and scale with graphics.
[`CHUNK_AUTHORING.md`](../CHUNK_AUTHORING.md) convention 6 has the how.

A world is *varied* when §3 and §4 multiply well. Build spec §7.3 has the
generation pipeline; the short version is that a chunk declares what it can
support and the generator decides per run what actually happens there. The first
11-piece Verdant Valley kit measured 50 distinct rooms.

None of that is construction detail. It is the design the construction serves.

### Ambience — a world's mood is data

Added 2026-09-23. Every block is optional in a world's `Environment`; the
client's `AmbienceController` draws what is declared, `AmbienceCore.validate`
refuses a half-declared block at boot, and `Types.Environment` is the full
schema.

| Block | What it does |
|---|---|
| `ClockTime`, `Brightness`, `Ambient…`, `ColorShiftTop/Bottom`, `ExposureCompensation` | the light itself — sun height, how warm lit faces go, how cool shadows go |
| `Atmosphere` | the sky's gradient and haze. **Owns the haze:** Roblox ignores `FogStart`/`FogEnd` while one exists |
| `Sky` | sun and moon size, star count |
| `Bloom`, `SunRays`, `Grade` | post-effects: glow, god rays, colour grade |
| `CloudSea` | layers of drifting cloud below the map, wrapped round the camera so they never run out. Each cloud is a cluster — a flat, lobed, shaded base with squashed lit billows and `Tufts` heaped on top — of one of three kinds (`Mix`: `Cumulus`, `Stratus`, `Wisp`), each turned its own way and tone-jittered. **Avoid flat ovals:** a bank is a row of lumpy puffs, a cumulus base is no wider than its billows, and a test refuses any piece whose footprint exceeds three times its height — from above, anything flatter reads as a fried egg. Use `Wisp` only in worlds seen from the side, never ones looked down on. **Keep clouds opaque** (`Transparency` ≈ 0): see-through clouds show every inner shape and read as bubbles; the Atmosphere's haze supplies the softness. `Material` picks the finish from `AmbienceCore.CLOUD_MATERIALS`. **`CloudCeiling` is required with it:** studs below the walk plane no cloud may rise above — set it below the kit's deepest keel so clouds never touch the map |
| `Motes` | faint particles on the air around the camera |

**The world owns the scene.** On entry every sky, atmosphere and post-effect
already in `Lighting` is set aside and the world's replace them — in the
finished game the expedition is its own server (build spec §7.2), so there is
nothing to preserve. The set-aside exists only so a Studio `/leave` hands the
hub back intact.

**Pick an hour nobody else has.** Each world holds its own time of day: Sky
Citadel 6.4 (sunrise), Verdant Valley 13, Emberfall 18, Ethereal Scape 18.35
(twilight, 2026-10-01), Astral Reach 0. A test only protects Sky Citadel's hour.
**Note:** Ethereal Scape and Emberfall are now 0.35 of an hour apart, which breaks
this rule. Emberfall has no kit yet, so it can still move.

**Open:** the open-world continent puts every biome under one sky. How a biome's
own hour and mood work there is not decided.

**Quality scales it.** Cloud and mote counts follow the player's graphics
setting (`GameConfig.Ambience`); level 1 still gets a thin sea, never none.

---

## Status

| World | Schema | Kit |
|---|---|---|
| **Verdant Valley** | ✅ `VERDANT_VALLEY.md` | 30 pieces, uploaded, enterable |
| **Ethereal Scape** | ✅ `ETHEREAL_SCAPE.md` | 41 pieces, uploaded, enterable |
| **Sky Citadel** | ✅ `SKY_CITADEL.md` — art direction and kit | 36 pieces, uploaded, enterable |
| **Emberfall** | ✅ `EMBERFALL.md`, and `EMBERFALL_AREA_II_PRODUCTION_PLAN.md` | 17 Area I sources and the castle blockouts accepted; **no kit in the game** |
| **Astral Reach** | ✅ `ASTRAL_REACH.md`: owner's design scheme locked 2026-09-29 (world + Astral Seraph + Celestial Dancer) | **not built** |
| **Hollowfen** | ❌ none | none |
| **Azure Coast** | ❌ none | none |
| **Sunscar** | ❌ none | none |
| **Frostveil** | ❌ none | none |

### How this fits the open world

The decided continent has eight surface biomes (`world/WORLD_FRAMEWORK.md`): Verdant Valley, Ethereal Scape, Hollowfen,
Azure Coast, Sunscar, Emberfall, **Stormreach** and Frostveil, with the **Astral Realm** beyond a fracture. A *biome* there
holds several possible *dungeons*. A schema in this folder describes one dungeon world and its kit. So:

- Sky Citadel is a dungeon in Stormreach. Astral Reach is a dungeon in the Astral Realm. Neither biome has a schema of its own.
- The land and towns of all eight biomes are modelled in the open-world place. That is not a dungeon kit.
- Live today, a player rolls one of these worlds. In the agreed direction Fate rolls a dungeon and it opens on the continent as a breach.
- **Open:** whether the four missing biomes get a biome schema, one schema per dungeon, or both. Their power levels are
  also undecided.

Emberfall and Astral Reach are designed but have no kit, and they are 18% of
honest rolls today. The four biomes with neither a schema nor a kit are the larger
debt for the open world.

**Amendment 2026-09-26:** Ethereal Scape moved from a `PrebuiltMap` (one
composed, hand-authored, no-combat scene) to a chunk kit (30 pieces then, 41
after the 2026-09-27 hybrid revamp) — the same shape of deliverable as Sky Citadel and Verdant Valley. See
`ETHEREAL_SCAPE.md`'s header for why, and `Content/Worlds/EtherealScape.luau`
for the data-side half of the change.

That design lived at `docs/SKY_CITADEL.md` for a day while a stub in this
folder simultaneously declared the world undesigned: two documents for one
world, in two places, disagreeing. Consolidated here 2026-09-23. A world's
schema lives in this folder and nowhere else.
