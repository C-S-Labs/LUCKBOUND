"""Sunscar's trees, rocks and low growth: tall cactus, umbrella thorn, bleached snags, bedded stone, hoodoos, dry grass. Shapes and scatter: cover_tools.py."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Shape, blob, boulder, frond, mix, patch, shade, solid, tube, tuft  # noqa: E402

CACTUS, CACTUS_LOW, CACTUS_TOP, BLOOM = 0x748B5A, 0x4F6444, 0x8A9D68, 0xC98A86
BONE, BONE_LOW, BARK, BARK_LOW = 0xB3A07F, 0x8A775E, 0x7D5F48, 0x5C4536
ROCK, BAND, CREST, DARK, BRICK = 0xA8683E, 0xC98F5C, 0xD3A06B, 0x7E4C30, 0x98553A
kit = Cover("Sunscar", "OW_SS")


def ribbed(s, path, radii, ribs, seed=0):
    """Cactus limb: pleated all round, ridges paler than the folds, closed to a blunt tip."""
    path, pts, faces, colors, u = [np.array(p, float) for p in path], [], [], [], np.array((1.0, 0, 0))
    r, n = np.random.default_rng(seed), ribs * 2
    for i, (p, w) in enumerate(zip(path, radii)):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        u = u - t * np.dot(u, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        pts += [p + (u * math.cos(a) + v * math.sin(a)) * w * (0.8 if k % 2 else 1.06) for k, a in enumerate(np.arange(n) * 2 * math.pi / n)]
    for i in range(len(path) - 1):
        for k in range(n):
            j = (k + 1) % n
            faces.append((i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k))
            colors.append(mix(CACTUS_TOP if k % 2 else CACTUS, CACTUS_LOW, r.uniform(0, 0.28) + (0.35 if i == 0 else 0)))
    m = (len(path) - 1) * n
    return solid(s, pts, faces + [tuple(range(n)), tuple(range(m, m + n))], colors + [CACTUS_LOW, CACTUS_TOP])


def blooms(s, at, r, count, colors, seed=0, size=0.8):
    """Ring of buds and open flowers on a cactus tip."""
    for k in range(count):
        a = 2 * math.pi * k / count + seed
        x, z = at[0] + math.cos(a) * r, at[2] + math.sin(a) * r
        s.hull([(x + math.cos(b) * size * q, at[1] + y * size, z + math.sin(b) * size * q) for q, y, m in ((0.22, -0.3, 3), (0.55, 0.75, 5)) for b in np.arange(m) * 2 * math.pi / m] + [(x, at[1] + 0.95 * size, z)], colors[k % len(colors)])


def strata(s, seed, rows, colors, n=11, at=(0, 0), top=CREST):
    """Layered desert stone: rows of (y, height, half x, half z) that share one ragged outline, each with worn edges."""
    r = np.random.default_rng(seed)
    a = (np.arange(n) + r.uniform(-0.32, 0.32, n)) * 2 * math.pi / n
    base = r.uniform(0.76, 1.1, n)
    for i, (y, h, w, d) in enumerate(rows):
        q, start = base * r.uniform(0.88, 1.1, n), len(s.faces)
        c = colors[i % len(colors)]
        x, z = at[0] + r.uniform(-0.09, 0.09) * w, at[1] + r.uniform(-0.09, 0.09) * d
        t0, tip = r.uniform(0, 6.3), r.uniform(0.02, 0.07) * w  # no bed lies quite level
        lift = tip * np.cos(a - t0) + r.uniform(-0.06, 0.06, n) * h
        nick = np.where(r.uniform(size=n) < 0.3, r.uniform(0.74, 0.88, n), 1.0)  # corners that have dropped off
        pts = [(x + math.cos(t) * w * k * m * (j if v > 0.2 else 1), y + h * v + e * (v > 0), z + math.sin(t) * d * k * m * (j if v > 0.2 else 1))
               for v, m in ((0, 0.95), (0.3, 1.02), (0.78, 0.99), (1, 0.84)) for t, k, e, j in zip(a, q, lift, nick)]
        faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(3) for k in range(n)]
        mid = len(pts)
        pts.append((x, y + h * 1.05, z))
        solid(s, pts, faces + [tuple(range(n))] + [(3 * n + k, 3 * n + (k + 1) % n, mid) for k in range(n)], c)
        shade(s, start, c, mix(c, top, 0.45), mix(c, DARK, 0.5), seed + i, 0.8)
    return s


def chips(s, seed, spots, size, colors=(ROCK, BAND, DARK)):
    r = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots):
        w = size * r.uniform(0.6, 1.25)
        boulder(s, (x, w * 0.12, z), (w * 1.3, w * 0.9, w), colors[k % len(colors)], CREST, None, 11, seed + k, 3.0, r.uniform(0, 180))
    return s


# Saguaro: a pleated pillar with arms that turn up at different heights, flowers on every tip.
tall = Shape()
ribbed(tall, [(0, -6, 0), (0, 0.6, 0), (0.1, 5, 0), (0.4, 15, 0), (0.6, 26, 0.2), (0.6, 30.6, 0.2), (0.6, 32.6, 0.2), (0.6, 33.5, 0.2)], [1.9, 2.0, 2.3, 2.55, 2.35, 2.0, 1.3, 0.4], 10)
ribbed(tall, [(1.2, 12.6, 0), (4.4, 13.2, 0.2), (6.8, 14.8, 0.5), (7.8, 18, 0.6), (7.8, 23.6, 0.6), (7.8, 25.8, 0.6), (7.8, 26.7, 0.6)], [1.2, 1.4, 1.55, 1.65, 1.5, 1.05, 0.3], 7, 1)
ribbed(tall, [(-1.0, 16.6, 0), (-3.8, 17, -1.1), (-6.0, 18.4, -1.8), (-6.8, 21, -2), (-6.8, 26.4, -2), (-6.8, 28.6, -2), (-6.8, 29.5, -2)], [1.1, 1.3, 1.4, 1.5, 1.35, 0.95, 0.3], 7, 2)
ribbed(tall, [(0.4, 8.4, 1.4), (0.3, 8.8, 3.4), (0.3, 10.4, 4.6), (0.3, 13, 4.8), (0.3, 14.6, 4.8), (0.3, 15.3, 4.8)], [0.9, 1.05, 1.15, 1.1, 0.75, 0.2], 6, 3)
for at, r, n in (((0.6, 32.7, 0.2), 1.1, 6), ((7.8, 25.9, 0.6), 0.85, 5), ((-6.8, 28.7, -2), 0.75, 4), ((0.3, 14.7, 4.8), 0.5, 3)):
    blooms(tall, at, r, n, (BLOOM, 0xE0C08A, 0xB86A62), at[0], 0.85)
tall.cylinder((2.2, 20.4, 1.0), 0.62, 0.5, DARK, 7, 0.5, yaw=20, pitch=80)  # old nest hole
chips(tall, 5, ((2.8, 1.2), (-2.4, 1.9), (1.0, -2.9)), 1.7)
tall = kit.tree("SAGUARO", tall, room=9, foot=2, size=(0.55, 1.25))

# Umbrella thorn: forked trunk, limbs that fork again, under flat layered shelves of leaf.
thorn, leaves = Shape(), Shape()
tube(thorn, [(0, -6, 0), (0, 0.2, 0), (0.2, 2, 0.1), (0.9, 5, 0.2), (1.2, 8, 0)], [2.6, 2.1, 1.5, 1.35, 1.25], BARK, 8, BARK_LOW)
for k in range(5):  # roots
    a = k * 1.26 + 0.3
    tube(thorn, [(math.cos(a) * 0.9, 1.6, math.sin(a) * 0.9), (math.cos(a) * 2.3, 0.2, math.sin(a) * 2.3), (math.cos(a) * 3.8, -1.6, math.sin(a) * 3.8)], [0.8, 0.6, 0.3], BARK, 5, BARK_LOW, k)
for k, (x, y, z) in enumerate([(13, 26, 3), (-10.5, 26.4, 7), (-2, 27.6, -11), (5, 26, 12)]):
    mid = np.array((1 + x * 0.42, 15.5 + 0.8 * (k % 2), z * 0.42))
    tube(thorn, [(1.1, 6.6, 0), (1 + x * 0.16, 11, z * 0.2), mid, (1 + x * 0.72, 21, z * 0.72), (x, y, z)], [1.05, 0.85, 0.7, 0.5, 0.3], BARK, 6, BARK_LOW, k)
    for e in (-1, 1):  # twigs into the crown
        out = np.array((x, 0, z)) * 0.35 + np.array((-z, 0, x)) * 0.5 * e
        tube(thorn, [mid, mid + out * 0.6 + (0, 5.4, 0), mid + out + (0, 10.4, 0)], [0.55, 0.38, 0.2], BARK, 5, BARK_LOW, 9 + k)
tube(thorn, [(1.3, 9.4, 0.1), (3.4, 11, -2.2), (4.4, 11.4, -4.2)], [0.5, 0.3, 0], BONE, 4, BONE_LOW)  # snapped bough
for k, (x, y, z, w, h, d) in enumerate([(1, 28.2, 0, 24, 5.4, 21), (12, 26.6, 4, 17, 4.4, 14), (-10.5, 27, 7.4, 16, 4.4, 14), (-3, 28, -11, 18, 4.6, 13), (5.4, 26.4, 12, 15, 4, 12), (12, 27.4, -7, 14, 4, 12),
                                        (-13, 26.4, -3, 12, 3.6, 12), (-3.4, 30.6, -2, 15, 4, 13), (6.4, 30, 3, 14, 3.8, 12), (17, 25.6, -1, 8, 2.8, 8), (-6, 25.4, 13, 8, 2.8, 7)]):
    blob(leaves, (x, y, z), (w, h, d), 0x7F8F46, 0xA0A957, 0x586A38, 26 if w > 14 else 20, 20 + k, -0.3)
r = np.random.default_rng(6)
for k in range(16):  # loose sprays that break the rim
    a = k * 2.4
    q = r.uniform(15, 18.5)
    blob(leaves, (1 + math.cos(a) * q, 25.9 + r.uniform(-0.6, 0.8), math.sin(a) * q * 0.86), (r.uniform(3, 5), 1.7, r.uniform(3, 5)), 0x86964B, 0xA8AF5E, 0x5E7040, 9, 60 + k, -0.5)
thorn = kit.tree("UMBRELLA_THORN", thorn, leaves, room=15, foot=2, weight=0.8, size=(0.7, 1.25), steep=0.5)

# Bleached snag: sand-scoured and twisted, with grain, stubs and split ends.
snag = Shape()
tube(snag, [(0, -6, 0), (0, 0.2, 0), (-0.8, 3, 0.4), (-2.4, 9, 1), (-0.6, 13.6, 0.8), (1.4, 18, 0), (0.9, 22.6, -0.6), (0, 27, -1.6)], [2.9, 2.2, 1.65, 1.4, 1.15, 0.9, 0.5, 0], BONE, 8, BONE_LOW)
for k, (path, thick) in enumerate((([(-1.8, 8.0, 0.8), (-5, 11, 2.2), (-8, 13.4, 3), (-9.4, 17, 2.8), (-10, 21, 3.6)], [1.0, 0.8, 0.62, 0.42, 0]), ([(1.0, 16.4, 0), (4, 18.6, -1.4), (7, 20, -2.4), (9.6, 23, -2.6), (11, 26.4, -1.6)], [0.85, 0.7, 0.55, 0.36, 0]),
                                   ([(5.6, 19.4, -2), (8, 18.4, 0), (9.6, 18.8, 1.8)], [0.46, 0.32, 0]), ([(-8, 13.4, 3), (-10.4, 13.6, 5), (-12, 15.4, 6)], [0.5, 0.34, 0]), ([(-0.4, 14, 0.8), (-2.2, 17, 2.6), (-2.6, 20.4, 3.4)], [0.6, 0.4, 0]),
                                   ([(1.0, 22, -0.6), (2.8, 24.6, -2.2), (3.2, 27, -2.6)], [0.42, 0.28, 0]), ([(-1.6, 5.4, 0.6), (-1.2, 6.4, -1.8), (-0.4, 6.6, -3)], [0.7, 0.5, 0.36]), ([(-2.0, 10.4, 1), (0.2, 11.2, 3), (0.6, 11.0, 4)], [0.5, 0.4, 0.3]))):
    tube(snag, path, thick, BONE, 5 if k < 2 else 4, BONE_LOW, k)
for k in range(6):  # roots the wind has bared
    a = k * 1.05 + 0.4
    tube(snag, [(math.cos(a) * 1.0, 1.9, math.sin(a) * 1.0), (math.cos(a) * 2.8, 0.5 + 0.4 * (k % 2), math.sin(a) * 2.8), (math.cos(a + 0.2) * 4.8, -1.4, math.sin(a + 0.2) * 4.8)], [0.85, 0.55, 0.25], BONE_LOW if k % 3 == 0 else BONE, 5, BONE_LOW, 20 + k)
snag = kit.tree("BLEACHED_SNAG", snag, room=9, weight=0.6, foot=1.5, size=(0.65, 1.3))

barrel = Shape()
for k, (x, z, d) in enumerate([(0, 0, 4.6), (3.7, 1.2, 3.1), (1.0, -3.4, 2.4), (-2.6, 2.4, 1.8)]):
    ribbed(barrel, [(x, -0.6, z), (x, d * 0.12, z), (x, d * 0.45, z), (x, d * 0.8, z), (x, d * 0.98, z)], [d * 0.36, d * 0.45, d * 0.52, d * 0.38, d * 0.12], 9 if d > 3 else 7, 40 + k)
    if d > 2:
        blooms(barrel, (x, d * 0.93, z), d * 0.17, 5 if d > 3 else 3, (0xD9873C, 0xE0A94E), k, d * 0.17)
chips(barrel, 9, ((-2.6, -1.4), (3.4, -1.4)), 1.0)
barrel = kit.plant("BARREL_CACTUS", barrel, room=4, foot=2)
agave = Shape()
for k in range(19):  # three whorls, the inner ones upright
    ring = 0 if k < 8 else 1 if k < 14 else 2
    frond(agave, (0, -0.35 + 0.15 * ring, 0), k * 137.5, (4.9, 4.0, 2.7)[ring] * (1 + 0.08 * (k % 3)), 1.25, (1.5, 2.7, 3.3)[ring], (0.3, -0.7, -1.7)[ring], (0x7C9670, 0x8AA27A, 0x9BAF86)[ring], 0x5E7A58, 2, 0.2)
agave = kit.plant("AGAVE", agave, foot=1.5)

# Desert stone comes in beds: soft ones worn back, hard ones standing proud, broken pieces at the foot.
big, slab, stack = Shape(), Shape(), Shape()
strata(big, 4, ((-3, 6.2, 7.0, 5.9), (2.8, 1.5, 6.3, 5.4), (4.1, 4.2, 6.7, 5.4)), (ROCK, BRICK, BAND))
strata(big, 8, ((-2, 3.4, 3.0, 2.6), (1.2, 1.5, 3.2, 2.7)), (BRICK, BAND), 9, (6.4, 3.4))
chips(big, 12, ((-6.6, 3.2), (-5, 5.4), (2.0, 6.8), (7.4, -2.6)), 1.9)
strata(slab, 11, ((-2, 3.0, 8.7, 6.2), (0.8, 2.4, 8.3, 5.9)), (ROCK, BAND), 13)
strata(slab, 13, ((3.1, 1.1, 5.0, 3.6),), (CREST,), 10, (-1.4, 0.4))
chips(slab, 14, ((-7.4, 4.4), (6.4, 5.4), (8.4, -1.8)), 1.7)
strata(stack, 21, ((-3, 6.6, 5.7, 5.1), (3.2, 1.1, 4.8, 4.3)), (ROCK, BRICK))
strata(stack, 22, ((4.0, 3.4, 4.8, 4.1),), (BAND,), 10, (0.8, 0.3))
strata(stack, 23, ((7.3, 2.7, 4.3, 3.7),), (BAND,), 9, (0.3, -0.3))
chips(stack, 25, ((-5.2, 2.6), (4.6, 4.2), (1.0, -5.6)), 1.7)
rocks = [kit.rock("BOULDER", big, foot=5), kit.rock("SLAB", slab, room=9, foot=8, steep=0.6), kit.rock("STACK", stack, room=6, weight=0.6)]

# Rare: a hoodoo, soft layers worn thin under a hard cap.
hoodoo = Shape()
strata(hoodoo, 60, ((-8, 13, 10.2, 9.4), (4.4, 6.2, 8.2, 7.6), (10.2, 2.4, 8.8, 8.0), (12.2, 9.4, 6.2, 5.8), (21.2, 3.4, 6.7, 6.3), (24.2, 9.6, 4.7, 4.5), (33.4, 2.0, 5.2, 4.7), (35.0, 8.0, 3.7, 3.5)),
       (ROCK, BRICK, BAND, ROCK, BAND, BRICK, BAND, ROCK), 11)
strata(hoodoo, 70, ((41.6, 6.0, 9.6, 8.2), (46.8, 3.4, 6.8, 5.6)), (0x8C5636, BRICK), 12, (1.6, 0), BAND)
chips(hoodoo, 80, ((9.8, 3.4), (-8.6, 6.8), (2.4, 10.6), (-10.8, -2.8), (6.4, -9.0)), 3.4)
hoodoo = kit.rock("HOODOO", hoodoo, room=18, foot=8, size=(0.8, 1.35), steep=0.5)

# Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
G, G2 = kit.land.PALETTE[:2]
DRYG, SAND = (0xA88F55, 0x8F7A48, 0xBBA568), (mix(G, 0xB07A40, 0.5), mix(G, 0xDDB980, 0.35))


def litter(s, seed, sticks, stones, reach):
    """Wind-blown sticks lying on the ground, and a sprinkle of small stones."""
    r = np.random.default_rng(seed)
    for k in range(sticks):
        a, q, t, long = r.uniform(0, 6.3), reach * r.uniform(0.2, 0.9), r.uniform(0, 6.3), r.uniform(1.6, 3.0)
        x, z, c, d = math.cos(a) * q, math.sin(a) * q, math.cos(t) * long, math.sin(t) * long
        tube(s, [(x - c, 0.0, z - d), (x - 0.1 * d, 0.42, z + 0.1 * c), (x + c, 0.1 + 0.5 * (k % 2), z + d)], [0.2, 0.17, 0.05], BONE if k % 2 else BARK, 3, BONE_LOW, k)
    for k in range(stones):
        a, q, w = r.uniform(0, 6.3), reach * math.sqrt(r.uniform(0, 1)), r.uniform(0.5, 1.2)
        s.rock((math.cos(a) * q, w * 0.1, math.sin(a) * q), (w * 1.3, w * 0.8, w), (ROCK, BAND, BRICK)[k % 3], seed * 9 + k, 8)
    return s


def bushes(s, seed, spots):
    """Low salt-grey bushes: a heap of small leaf masses with twigs standing out of it."""
    r = np.random.default_rng(seed)
    for j, (x, z, w) in enumerate(spots):
        for k in range(5):
            a, q, d = k * 1.4 + j, w * (0.32 if k else 0), w * (0.62 if k else 0.8) * r.uniform(0.85, 1.15)
            blob(s, (x + math.cos(a) * q, d * 0.28, z + math.sin(a) * q), (d, d * 0.85, d), (0x857F52, 0x7A7A50)[(j + k) % 2], 0xA39C68, 0x646440, 12, seed + j * 7 + k)
        tuft(s, (x, w * 0.3, z), w * 0.55, w * 0.7, 6, (0x9A8450, 0x8A8456), seed + j, 0.12, (0.1, 0.05), 0.6, 0.6)
    return s


carpet = [kit.carpet("DRY_GRASS", bushes(litter(patch(3, 12, DRYG, 2.4, SAND[:1], (), (), tufts=20, shrubs=(), width=0.5), 1, 2, 5, 10), 5, ((-5, 3, 3.6), (4.6, -5, 2.8)))),
          kit.carpet("PEBBLES", bushes(litter(patch(8, 12, DRYG, 1.8, SAND, (ROCK, BAND, DARK), (), tufts=9, shrubs=(), width=0.5), 2, 2, 12, 10), 25, ((5.5, 4, 2.8),))),
          kit.carpet("SALTBUSH", bushes(litter(patch(12, 6.5, (0x8A9068, 0x737A56, 0xA08C58), 2.2, (), (ROCK,), (), tufts=13, shrubs=(), width=0.5), 3, 1, 3, 5), 45, ((-0.6, 0.4, 4.4), (2.8, -1.8, 2.8))), room=4.5, foot=4, steep=0.45)]

# Spread thickly round the player by the game.
STRAW = tuple(mix(G2, c, 0.6) for c in (0xB4964F, 0x9C8147, 0xC9A963))
SAGE = tuple(mix(G2, c, 0.72) for c in (0x8B9358, 0xA0A56B, 0x7A8350))


def tuftlet(count, height, wide, colors, seed, lean, fan=0.5, width=0.17):
    return tuft(Shape(), (0, 0, 0), height, wide, count, colors, seed, width, lean, 0.5, fan)


kit.blades("TUFT", tuftlet(22, 2.0, 2.6, STRAW, 1, (0.14, 0.1)))
low = tuftlet(12, 1.3, 2.4, STRAW, 2, (0.12, 0.08), 0.6)
kit.blades("LOW", tuft(low, (1.5, 0, 0.9), 1.0, 1.7, 10, SAGE, 3, 0.17, (0.1, 0.1), 0.5, 0.6))
plume = tuftlet(12, 2.3, 2.0, STRAW, 4, (0.2, 0.14), 0.42)
for k in range(4):  # seed heads that nod downwind
    a, h = k * 1.7, 2.7 + 0.25 * (k % 3)
    x, z = math.cos(a) * 0.4, math.sin(a) * 0.4
    tip = (x + math.cos(a) * 0.7 + h * 0.24, h, z + math.sin(a) * 0.7 + h * 0.16)
    solid(plume, [(x - 0.07, -0.4, z), (x + 0.07, -0.4, z - 0.06), (x, -0.4, z + 0.08), tip], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], STRAW[1])
    head = [(-0.16, -0.6, -0.1), (-0.05, -0.2, 0.06), (-0.03, -0.22, -0.08), (0.05, -0.17, 0), (0.28, 0.1, 0.14)]
    solid(plume, [tuple(p + q for p, q in zip(tip, h)) for h in head], [(0, 1, 2), (0, 3, 1), (0, 2, 3), (4, 2, 1), (4, 1, 3), (4, 3, 2)], mix(G2, 0xB9975A, 0.6))
kit.blades("PLUME", plume)
rosette = Shape()
for x, z, n, long, seed in ((0, 0, 9, 1.25, 0), (1.9, 1.0, 5, 0.8, 1)):
    for k in range(n):
        a, up = k * 2.4 + seed, 0.45 + 0.07 * k
        c, d, w = math.cos(a), math.sin(a), 0.42 * long
        solid(rosette, [(x + c * 0.1 - d * w * 0.4, -0.25, z + d * 0.1 + c * w * 0.4), (x + c * 0.1 + d * w * 0.4, -0.25, z + d * 0.1 - c * w * 0.4), (x + c * long * 0.6, up * long * 0.75 + 0.12, z + d * long * 0.6),
                        (x + c * long * (1.15 - 0.06 * k), up * long * 1.05, z + d * long * (1.15 - 0.06 * k))], [(0, 1, 3), (0, 2, 1), (1, 2, 3), (0, 3, 2)], SAGE[k % 3])
for x, z, w in ((-1.5, 1.1, 0.7), (0.9, -1.6, 0.5)):
    rosette.rock((x, 0.05, z), (w * 1.3, w * 0.8, w), mix(G2, ROCK, 0.6), int(w * 10), 8)
kit.blades("SUCCULENT", rosette)
stones = Shape()
for k, (x, z, w) in enumerate(((0, 0, 1.3), (1.5, 0.7, 0.8), (-1.2, 1.2, 0.65), (0.6, -1.7, 0.75), (-1.9, -0.7, 0.5), (2.3, -0.9, 0.45))):
    stones.rock((x, w * 0.1, z), (w * 1.3, w * 0.85, w), mix(G2, (ROCK, BAND, BRICK)[k % 3], 0.7), 90 + k, 8)
kit.blades("PEBBLES", stones)

kit.grow([tall, thorn, snag], rocks, [barrel, agave], [hoodoo], (230, 220, 200, 7), carpet, (600, 100, 650))
kit.finish()
