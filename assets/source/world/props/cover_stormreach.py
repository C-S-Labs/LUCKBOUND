"""Stormreach's trees and rocks: pines combed over by one wind, heather, split slate. Shapes and scatter: cover_tools.py.

Local +X is down the wind in every mesh that has a yaw.
"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from cover_tools import Cover, Shape, blob, boulder, mix, patch, shade, solid, tube, tuft  # noqa: E402

BARK, BARK_LOW, NEEDLE, NEEDLE_TOP, NEEDLE_LOW = 0x6B5A4E, 0x4C413C, 0x4A6B52, 0x64855E, 0x35523F
HEART = 0xBFA277  # torn heartwood
kit = Cover("Stormreach", "OW_SR")
WIND = (math.degrees(math.atan2(-kit.land.WIND[1], kit.land.WIND[0])), 11)  # every tree leans the way the land was combed, give or take


def stem(s, path, radii, flutes=6, seed=0, base=BARK, low=BARK_LOW, deep=0.8, twist=0.25):
    """Trunk with bark in ridges: every second corner is drawn in, and the whole turns a little on its way up."""
    r, path = np.random.default_rng(seed), [np.array(p, float) for p in path]
    n, rings, u = flutes * 2, [], np.array((1.0, 0, 0))
    for i, (p, q) in enumerate(zip(path, radii)):
        a = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        a /= np.linalg.norm(a)
        u = u - a * (u @ a)
        u /= np.linalg.norm(u)
        v = np.cross(a, u)
        rings.append([p + (u * math.cos(t) + v * math.sin(t)) * q * (deep if k % 2 else r.uniform(0.94, 1.08)) for k in range(n) for t in (2 * math.pi * k / n + twist * i,)])
    faces, tones = [], []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
            tones += [base if (k + i) % 4 == 0 else mix(base, low, (0.35, 0.75, 0.2, 0.55)[(k * 3 + i) % 4])] * 2
    m = (len(rings) - 1) * n
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(m, m + n))]
    return solid(s, [p for g in rings for p in g], faces, tones + [low, HEART])


def roots(s, at, radius, count, reach, seed):
    r = np.random.default_rng(seed)
    for k in range(count):
        a, q = 2 * math.pi * (k + r.uniform(-0.25, 0.25)) / count, reach * r.uniform(0.75, 1.2)
        u = np.array((math.cos(a), 0, math.sin(a)))
        p = np.array(at, float)
        tube(s, [p + u * radius * 0.35 + (0, 3.6, 0), p + u * radius * 0.95 + (0, 1.3, 0), p + u * q * 0.65 + (0, 0.3, 0), p + u * q + (0, -1.6, 0)], [radius * 0.3, radius * 0.42, radius * 0.27, radius * 0.1], mix(BARK, BARK_LOW, r.uniform(0.1, 0.5)), 5, BARK_LOW, seed + k)


def snag(s, a, b, r):
    """Branch snapped off short, its pale end torn to a point."""
    a, b = np.array(a, float), np.array(b, float)
    tube(s, [a, a + (b - a) * 0.6, b], [r, r * 0.8, r * 0.66], BARK, 5, BARK_LOW)
    tube(s, [b - (b - a) * 0.1, b + (b - a) * 0.28 + (0, r, 0)], [r * 0.5, 0], HEART, 4)


def pad(s, at, size, sprays, seed, tones=(NEEDLE, NEEDLE_TOP, NEEDLE_LOW), comb=1.1):
    """Shelf of needles streaming down the wind: a flat core under two layers of pointed sprays."""
    r, at, size = np.random.default_rng(seed), np.array(at, float), np.array(size, float)
    blob(s, at, size * (0.72, 0.62, 0.72), tones[0], tones[1], tones[2], 15, seed, -0.5)
    for k in range(sprays):
        upper = k % 3 == 0
        a, q = 2 * math.pi * k * 0.381966 + r.uniform(-0.2, 0.2), (0.3 if upper else 0.62) * r.uniform(0.8, 1.15)
        out = np.array((math.cos(a), 0, math.sin(a)))
        way = out * 0.8 + (comb, 0, 0)
        way /= np.linalg.norm(way)
        side, long = np.array((-way[2], 0, way[0])), size[0] * r.uniform(0.26, 0.4)
        wide, c = long * r.uniform(0.34, 0.46), at + out * size * q * 0.5 + (0, size[1] * (0.26 if upper else r.uniform(-0.2, 0.08)), 0)
        rise, start = long * (r.uniform(0.05, 0.22) if upper else r.uniform(-0.2, 0.06)), len(s.faces)
        s.hull([c - way * long * 0.4, c + side * wide * 0.5 - (0, 0.35, 0), c - side * wide * 0.5 - (0, 0.35, 0), c + (0, wide * 0.34, 0), c + way * long * 0.18 - (0, wide * 0.24, 0),
                c + way * long * 0.36 + side * wide * 0.3 + (0, rise * 0.4 - 0.2, 0), c + way * long * 0.75 + (0, rise, 0)], 0)
        shade(s, start, mix(tones[0], tones[1], r.uniform(0, 0.4)), tones[1], tones[2], seed + k, 0.5)


# Flag pine: trunk bowed downwind, its living boughs all on the lee side, dead snags to windward.
flag, leaves = Shape(), Shape()
stem(flag, [(-0.2, -4, 0), (0, 1, 0), (0.7, 6, 0.2), (2.6, 13, 0), (5, 19.6, 0.5), (8, 26, 0.6), (12, 31.6, 0.4), (16, 36, 0)], [2.7, 1.9, 1.6, 1.45, 1.25, 1.0, 0.75, 0.4], 6, 1)
roots(flag, (0, 0, 0), 2, 6, 5, 2)
for a, b, c, r in (((3.2, 15, 0), (9, 18.4, 3), (16, 20.6, 4.4), 0.8), ((4.6, 18.5, 0.4), (9, 21.4, -4), (15, 23.6, -6), 0.7), ((7.4, 25, 0.6), (12, 27.6, 3), (19, 28.8, 4.4), 0.62), ((9.4, 28, 0.5), (14, 30, -3), (20, 32, -4), 0.55)):
    tube(flag, [a, b, c], [r, r * 0.7, r * 0.3], BARK, 6, BARK_LOW)
for a, b, r in (((0.6, 9, 0.2), (-2.8, 11.4, -1), 0.55), ((3.4, 16, -0.4), (0.4, 19.4, -2.2), 0.45), ((6, 22, 0.6), (3.4, 25.4, 1.6), 0.4), ((0.4, 6, 0.6), (1.6, 7.6, 3.2), 0.4)):
    snag(flag, a, b, r)
for k, (at, size, n) in enumerate([((17, 21, 5), (17, 5, 11), 17), ((16, 24, -6), (15, 5, 10), 15), ((20, 29.4, 4.6), (18, 5.4, 11), 17), ((21, 33, -4), (18, 5.4, 11), 17), ((21, 37.6, 0.6), (21, 6, 12), 21), ((11, 28.6, 0), (9, 3.6, 7), 9)]):
    pad(leaves, at, size, n, 10 + k)
flag = kit.tree("FLAG_PINE", flag, leaves, room=13, foot=2, size=(0.6, 1.25), yaw=WIND)

# Upright pines on tall bare boles, tops torn sideways: two to a clump.
pole, leaves = Shape(), Shape()
stem(pole, [(0, -4, 0), (0, 1, 0), (0.3, 8, 0), (1, 22, 0), (2.4, 34, 0), (4.4, 45, 0)], [2.5, 1.7, 1.45, 1.15, 0.85, 0.4], 5, 3)
stem(pole, [(-7, -4, 7), (-7, 1, 7), (-6.4, 9, 7.2), (-5.2, 18, 7.4), (-2.4, 32, 7)], [2, 1.35, 1.1, 0.85, 0.35], 5, 4)
roots(pole, (0, 0, 0), 1.8, 5, 4.4, 5)
roots(pole, (-7, 0, 7), 1.4, 5, 3.6, 6)
for a, b, c, r in (((1.2, 24, 0), (6, 27, -3), (10, 28.6, -3.4), 0.6), ((1.8, 30, 0), (6, 32.6, 3), (10, 34, 3.6), 0.55), ((2.8, 37, 0), (6, 39.6, -2), (10, 41, -2.4), 0.45), ((-5, 19.4, 7.4), (-1, 22.4, 9), (3, 23.6, 9.6), 0.45), ((-3.6, 26, 7.1), (0, 28.4, 5.4), (3, 29.4, 5), 0.4)):
    tube(pole, [a, b, c], [r, r * 0.7, r * 0.3], BARK, 5, BARK_LOW)
for a, b, r in (((0.7, 16, 0), (-2.6, 18.4, 1.6), 0.5), ((0.5, 11, 0), (2, 12.6, -2.4), 0.4), ((-6, 12, 7.2), (-8.6, 13.8, 8), 0.36), ((1, 21, 0), (-1.6, 23.6, -1.4), 0.36)):
    snag(pole, a, b, r)
for k, (at, size, n) in enumerate([((9.6, 29, -3.6), (13, 4.6, 9), 13), ((9.4, 34.6, 3.8), (13, 4.6, 9), 13), ((10, 41.4, -2.2), (13, 4.6, 9), 13), ((9, 46.6, 0.4), (15, 6, 9), 16), ((2.6, 24.2, 9.6), (10, 4, 7.4), 10), ((2.6, 30, 5), (10, 4, 7), 10), ((1, 34, 7), (12, 4.6, 7.4), 12)]):
    pad(leaves, at, size, n, 20 + k, (0x456750, NEEDLE_TOP, NEEDLE_LOW), 0.9)
pole = kit.tree("CLIFF_PINE", pole, leaves, room=13, foot=6, steep=0.6, size=(0.65, 1.2), yaw=WIND)

# Juniper: hugs the ground and points downwind.
low, leaves = Shape(), Shape()
stem(low, [(-0.4, -3, 0), (0, 0.6, 0), (1.4, 2.8, 0.2), (4.4, 5, 0.6), (8, 6.4, 0.4), (11.6, 7, 0)], [1.7, 1.3, 1.1, 0.85, 0.6, 0.3], 5, 7, twist=0.5)
roots(low, (0, -0.6, 0), 1.3, 5, 3.4, 8)
for a, b, c in (((2, 3.4, 0.2), (4, 5, 3), (7, 5.6, 4)), ((4.6, 5, 0.6), (7, 6.4, -2.4), (10, 7, -3.2))):
    tube(low, [a, b, c], [0.6, 0.45, 0.2], BARK, 5, BARK_LOW)
snag(low, (0.6, 2, 0.4), (-1.8, 4.4, -0.8), 0.45)
for k, (at, size, n) in enumerate([((5.4, 6.4, 3.4), (10, 4, 7), 12), ((9.4, 7.4, -2.8), (11, 4, 7), 12), ((13, 8, 0.8), (12, 4.4, 7), 13), ((7, 8.6, 0.4), (10, 3.6, 7), 10)]):
    pad(leaves, at, size, n, 31 + k, (0x56785A, 0x74915F, NEEDLE_LOW), 1.3)
low = kit.tree("JUNIPER", low, leaves, room=9, weight=0.55, foot=1.5, steep=1.0, size=(0.7, 1.3), yaw=WIND)


# ---------------------------------------------------------------- low growth
def bent(s, x, z, tall, reach, width, color, spin=0.0, dig=0.4):
    """Blade of grass bowed by the wind: three-sided, with a knee. spin turns its reach away from downwind."""
    c, q = math.cos(spin), math.sin(spin)
    pts = [(x + c * f * reach - q * w * width, y, z + q * f * reach + c * w * width) for f, y, k in ((-0.06, -dig, 1), (0.36, tall * 0.68, 0.8)) for w, f in ((-k, f), (k, f), (0, f + 0.5 * width * k / max(reach, 0.1)))]
    pts.append((x + c * reach, tall, z + q * reach))
    return solid(s, pts, [(0, 1, 2), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0), (3, 6, 4), (4, 6, 5), (5, 6, 3)], color)


def clump(s, seed, bents, blades, tall, radius, colors, reach=0.55, width=0.17):
    """Full, leaning tussock: a few bowed blades over many short straight ones."""
    r = np.random.default_rng(seed)
    for k in range(bents):
        a, d = r.uniform(0, 6.3), radius * math.sqrt(r.uniform(0.02, 1)) * 0.6
        h = tall * r.uniform(0.75, 1.1)
        bent(s, math.cos(a) * d, math.sin(a) * d, h, h * reach * r.uniform(0.8, 1.25), width, colors[k % len(colors)], r.normal() * 0.55)
    for k in range(blades):
        a, d = 2 * math.pi * k * 0.381966 + r.uniform(-0.3, 0.3), radius * math.sqrt((k + 0.5) / blades)
        tuft(s, (math.cos(a) * d, 0, math.sin(a) * d), tall * r.uniform(0.4, 0.72), 0.1, 1, colors[(k + 1) % len(colors):], seed * 40 + k, width * 1.5, (0.4, 0), 0.4, 0.25)
    return s


G, G2 = kit.land.PALETTE[:2]
STRAW, SEDGE = kit.land.STRAW, (mix(G, 0x8F9163, 0.5), mix(G2, 0x5F6F42, 0.5), mix(G, 0x9A9A68, 0.6), mix(G2, G, 0.5))
kit.blades("BENT_GRASS", clump(Shape(), 1, 5, 10, 3.2, 2.3, SEDGE, 0.62, 0.15))
kit.blades("SHORT_TURF", clump(Shape(), 2, 0, 22, 2.3, 2.9, SEDGE[1:] + SEDGE[:1], width=0.13))
sedge = clump(Shape(), 3, 6, 5, 2.4, 2.2, (mix(STRAW, G, 0.4), mix(STRAW, 0xA09A6A, 0.4), G2), 0.8)
kit.blades("STRAW", sedge)



def sprig(s, at, tall, wide, bloom, seed, lean=0.4):
    """One stem of heather: green below, in flower above. Eight faces."""
    r = np.random.default_rng(seed)
    x, y, z = at
    ring_ = [(x + lean * tall * 0.5 + math.cos(a) * wide / 2 * r.uniform(0.8, 1.15), y + tall * r.uniform(0.42, 0.6), z + math.sin(a) * wide / 2 * r.uniform(0.8, 1.15)) for a in np.arange(4) * math.pi / 2 + r.uniform(0, 1.5)]
    green = mix(0x5E6B45, 0x4E5A3E, r.uniform())
    return solid(s, [(x, y - 0.35, z), *ring_, (x + lean * tall, y + tall, z)], [f for k in range(4) for f in ((0, 1 + k, 1 + (k + 1) % 4), (5, 1 + (k + 1) % 4, 1 + k))], [green, mix(bloom, green, r.uniform(0, 0.3))] * 4)


BLOOM = (0x7F6680, 0x8A7188, 0x735C72)
s, r = Shape(), np.random.default_rng(4)  # heather: stems packed into a low cushion
for k in range(11):
    a, d = 2 * math.pi * k * 0.381966, 1.75 * math.sqrt((k + 0.4) / 11)
    sprig(s, (math.cos(a) * d * 1.15, 0, math.sin(a) * d), (1.9 - 0.42 * d) * r.uniform(0.9, 1.25), 1.05, BLOOM[k % 3], 60 + k)
kit.blades("HEATHER", s)

s = clump(Shape(), 6, 2, 11, 2.0, 2, SEDGE, 0.5, 0.15)  # moor rush: brown seed heads part way up thin stalks
for k in range(2):
    x, z, h = (-0.9, 0.8)[k], (0.4, -0.7)[k], (3.0, 2.6)[k]
    tuft(s, (x, 0, z), h, 0.05, 1, (SEDGE[1],), 80 + k, 0.1, (0.3, 0), 0.4, 0.1)
    sprig(s, (x + 0.24 * h, h * 0.64, z + 0.02), 0.62, 0.3, 0x7A6242, 85 + k, 0.5)
kit.blades("RUSH", s)

s = Shape()  # slate chips lying down the wind, grass between
for k, (x, z, w, d, t) in enumerate(((0, 0, 1.9, 1.3, 20), (1.7, 0.9, 1.2, 0.9, -15), (-1.5, 0.8, 1.1, 0.8, 50), (0.5, -1.4, 0.9, 0.7, 5))):
    s.box((x, 0.05, z), (w, 0.55, d), (kit.dark, mix(kit.stone, kit.dark, 0.5), kit.stone)[k % 3], yaw=t, roll=11, top=0.78)
for k in range(9):
    a = k * 2.4
    tuft(s, (math.cos(a) * 1.7, 0, math.sin(a) * 1.5), 1.5, 0.1, 1, SEDGE[k % 3:], 90 + k, 0.24, (0.4, 0), 0.4, 0.25)
kit.blades("SLATE_CHIPS", s)

heath = Shape()  # a bank of heather
for k, (at, size) in enumerate([((0, 0.8, 0), (6.4, 3.4, 5.4)), ((3.4, 0.5, 1.8), (4.8, 2.7, 4.4)), ((-2.6, 0.4, 2.2), (4, 2.3, 3.6)), ((2.2, 0.4, -2.4), (4.2, 2.4, 3.4))]):
    blob(heath, (at[0], at[1] - 0.5, at[2]), size, 0x5E6B45, 0x667049, 0x4E5A3E, 13, 61 + k, -0.4)
    q = np.random.default_rng(70 + k)
    for j in range(11):
        a, d = 2 * math.pi * j * 0.381966, math.sqrt((j + 0.4) / 11) * 0.5
        sprig(heath, (at[0] + math.cos(a) * d * size[0], at[1] - 0.5 + size[1] * 0.5 * math.sqrt(max(0, 1 - 4 * d * d)) - 0.3, at[2] + math.sin(a) * d * size[2]), q.uniform(1.1, 1.8), 1.15, BLOOM[j % 3], 100 * k + j)
heath = kit.plant("HEATHER", heath, room=4, foot=2.5)
grass = kit.plant("TUSSOCK", clump(Shape(), 7, 9, 20, 4.2, 2.6, (0x9A9B66, 0x848F56, 0xA8A56F), 0.55, 0.22), yaw=WIND)

# ---------------------------------------------------------------- rocks: slate that splits in leaves, lichen on the weather side
STONE, DARK, LICHEN = kit.stone, kit.dark, 0x7F8A6A


def chips(s, seed, count, near, far):
    """Broken pieces lying round a rock."""
    r = np.random.default_rng(seed)
    for k in range(count):
        a, d, w = r.uniform(0, 6.3), r.uniform(near, far), r.uniform(1, 2.4)
        s.box((math.cos(a) * d, -0.05, math.sin(a) * d), (w, w * 0.6, w * 0.75), mix(STONE, DARK, r.uniform()), yaw=r.uniform(0, 180), pitch=r.uniform(-20, 20), roll=r.uniform(-20, 20), top=0.75)


def leaf(s, at, size, yaw, lean, seed, lichen=False):
    """One leaf of slate: a thick plate with a broken outline, tipped down the wind."""
    r, n, start = np.random.default_rng(seed), 9, len(s.faces)
    rim = [(math.cos(a) * q, math.sin(a) * q) for a, q in zip(np.arange(n) * 2 * math.pi / n + r.uniform(-0.15, 0.15, n), r.uniform(0.78, 1.05, n))]
    pts = [(x * size[0] / 2 * k, y * size[1] / 2, z * size[2] / 2 * k) for y, k in ((-1, 0.93), (0.55, 1), (1, 0.88)) for x, z in rim]
    s.hull(s._set(pts, at, yaw, 0, lean), 0)
    return shade(s, start, STONE, LICHEN if lichen else mix(STONE, 0x7D8493, 0.6), DARK, seed, 0.75)


big, slab, blade = Shape(), Shape(), Shape()
boulder(big, (0, 2.4, 0), (13, 12, 11), STONE, LICHEN, DARK, 42, 4, 3.4)
boulder(big, (-2.6, 4.6, -1.2), (8.4, 7.6, 7.6), mix(STONE, DARK, 0.25), LICHEN, DARK, 26, 14, 4, 25)
boulder(big, (4.6, 0.8, 4), (6.4, 5, 5.4), mix(STONE, DARK, 0.4), LICHEN, DARK, 24, 5, 3.4, 30)
boulder(big, (-5.6, 0.4, 2.6), (4, 3, 3.6), STONE, None, DARK, 18, 6, 3.2, 10)
chips(big, 7, 6, 7, 9)
for k, (at, size, yaw, lean, moss) in enumerate([((-0.6, 0.2, 0), (19, 2.4, 11), 4, 12, False), ((0.6, 2.4, 0.4), (16.4, 1.9, 9.4), -8, 12, False), ((1.8, 4.2, -0.4), (12.4, 1.7, 7.4), 10, 13, True), ((3.2, 5.6, 0.2), (7.4, 1.2, 5), -14, 14, True)]):
    leaf(slab, at, size, yaw, lean, 11 + k, moss)
chips(slab, 12, 6, 7.5, 10)
for k, (at, size, yaw, lean) in enumerate([((-2.2, 3.4, -0.6), (12, 2.4, 7), 82, 62), ((0.4, 4.4, 0.2), (15, 2.6, 8), 88, 66), ((3, 3.2, 0.9), (11.4, 2.2, 7.4), 94, 60), ((5.4, 1.8, -0.4), (8, 1.8, 6), 80, 52)]):  # leaves on edge, like a dropped book
    leaf(blade, at, size, yaw - 90, lean, 19 + k, k % 2 == 1)
boulder(blade, (7.6, 0.8, -3), (5.4, 4.4, 5), mix(STONE, DARK, 0.4), LICHEN, DARK, 22, 20, 3.6, 35)
chips(blade, 21, 6, 7, 9)
rocks = [kit.rock("BOULDER", big, foot=5), kit.rock("SLAB", slab, room=9, foot=8, steep=0.6), kit.rock("PAIR", blade, room=8, foot=8, steep=0.6, weight=0.7)]

# Rare: a great pine split by lightning, torn heartwood showing, one bough still green.
split, leaves, CHAR, CHAR_LOW = Shape(), Shape(), 0x4A4140, 0x37312F
stem(split, [(0, -4, 0), (0, 1, 0), (0.2, 5, 0), (0.6, 10, 0)], [4.7, 3.7, 3.3, 3.0], 8, 51, CHAR, CHAR_LOW)
stem(split, [(1.4, 7.6, 0.4), (3, 14, 0.8), (5, 22, 1), (9, 31, 1.6), (13, 38, 2), (15, 43, 1.4)], [2.2, 1.95, 1.7, 1.25, 0.85, 0.3], 6, 52, CHAR, CHAR_LOW)
stem(split, [(-1.2, 7.6, -0.4), (-3, 13.4, -0.8), (-5, 19, -1), (-6.6, 25.4, -0.4)], [2.2, 1.9, 1.5, 0.8], 6, 53, CHAR, CHAR_LOW)
roots(split, (0, 0, 0), 3.7, 7, 9, 54)
for k, (path, rad) in enumerate([([(0.1, 6.6, 0), (-0.4, 13, 0.3), (-3.6, 21, 0), (-6.8, 29, 0.2)], [2.4, 1.5, 0.9, 0]), ([(0.6, 7.6, 0), (2.6, 16, 0), (5.2, 25, 1.4), (7, 31, 0.4)], [2.0, 1.4, 1.0, 0]), ([(0.3, 8, 0.9), (0.6, 13, 1.4), (0.2, 17.4, 0.6)], [1.1, 0.7, 0]), ([(-0.4, 8, -1), (0.4, 12.6, -1.2), (1.4, 15.4, -0.4)], [1.0, 0.6, 0])]):
    tube(split, path, rad, (HEART, 0xAF9168)[k % 2], 6, 0x8F7450, k)
for a, b, r in (((6.6, 25, 1), (3, 31, 4), 0.7), ((4.2, 19, 1), (8.4, 22, 5), 0.8), ((-4.4, 17, -1), (-8.4, 19.6, -3.4), 0.7), ((11, 34.6, 1.8), (10.6, 39, -1.4), 0.45), ((-2.4, 11, -1), (-5.4, 11.8, 2.4), 0.5)):
    snag(split, a, b, r)
stem(split, [(-10, -0.6, 8), (-3, 1.2, 10.6), (4, 1.4, 12.6), (11, 0.8, 14)], [0.7, 1.3, 1.1, 0.5], 5, 55, CHAR, CHAR_LOW)  # the half that fell
snag(split, (-1, 1.6, 11), (0.6, 4.8, 9.4), 0.5)
snag(split, (5, 1.4, 12.8), (7, 3.6, 15.6), 0.45)
tube(split, [(11.6, 33, 1.8), (16, 35, -1), (20, 36, -2)], [0.6, 0.4, 0.2], CHAR, 5, CHAR_LOW)
for k, (at, size, n) in enumerate([((20, 36.6, -2), (12, 4, 8), 12), ((17, 43, 1), (11, 4, 7), 11)]):
    pad(leaves, at, size, n, 90 + k)
split = kit.tree("LIGHTNING_PINE", split, leaves, room=18, foot=4, size=(0.9, 1.25), steep=0.45, yaw=WIND)

# Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
BLADE, WORN = (0x8E9160, mix(G, 0x5C6A42, 0.6), 0x808455), (mix(G, 0x5F6A48, 0.5), mix(G, 0x8A8468, 0.5))
carpet = [kit.carpet("MOOR_GRASS", patch(3, 12, BLADE, 2.6, WORN[:1], (DARK,), (), (0.45, 0), 17, width=0.6,
                             shrubs=((0x6F557C, 0x85708E), (0x5F6E48, 0x74814F), (0x66744C, 0x7F8759), (0x6A5A70, 0x7C6A86))), yaw=WIND),
          kit.carpet("SCREE", patch(8, 12, BLADE, 1.9, WORN[1:], (STONE, DARK, STONE, DARK, DARK, STONE, DARK), (), (0.45, 0), 9, width=0.6, shrubs=((0x5F6E48, 0x74814F),)), yaw=WIND),
          kit.carpet("GRASS", patch(12, 6.5, BLADE, 2.9, (), (DARK,), (0x8A6A94, 0x7A5C86), (0.45, 0), 9, width=0.55), room=4.5, foot=4, steep=0.45, yaw=WIND)]

kit.grow([flag, pole, low], rocks, [heath, grass], [split], (690, 300, 200, 6), carpet, (330, 220, 350))
kit.finish()
