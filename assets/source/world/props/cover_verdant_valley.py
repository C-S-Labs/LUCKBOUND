"""Verdant Valley's trees, rocks and grass: broad oaks, tall beeches, hawthorn in blossom, foxgloves. Shapes and scatter: cover_tools.py.

town_wayhaven.py borrows mass() and limb() from here for its street trees and climbers, so nothing runs on import."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Shape, blob, boulder, frond, mix, patch, shade, solid, spread, tube  # noqa: E402

BARK, BARK_LOW, LEAF, LEAF_TOP, LEAF_LOW = 0x7A5B42, 0x5F4634, 0x5B8A3C, 0x79A648, 0x3F6A33
OAK, BEECH, THORN, OLD = (LEAF, LEAF_TOP, LEAF_LOW), (0x6E9A40, 0x8DB850, 0x4C7836), (0x7F9C50, 0x97B45E, 0x5C7E40), (0x527F3A, 0x6F9C44, 0x395F2F)


# ---------------------------------------------------------------- shapes
def way(a):
    """Level direction at an angle in radians."""
    return np.array((math.cos(a), 0, math.sin(a)))


def mass(s, at, size, tones, clumps, seed, small=(0.36, 0.52), flat=-0.6):
    """Leaves in layers: a dark heart with clumps crowded over it, paler towards the light."""
    base, top, low = tones
    at, size, r = np.array(at, float), np.array(size, float), np.random.default_rng(seed)
    blob(s, at, size * 0.84, low, mix(low, base, 0.5), mix(low, 0x20301C, 0.25), 15, seed, flat)
    for k, d in enumerate(d for d in spread(int(clumps * 1.45), seed + 1) if d[1] > -0.42):
        q, up = r.uniform(*small), min(1, max(0, d[1] * 0.75 + 0.35))
        blob(s, at + d * size * (0.37, 0.36, 0.37), size * q * (1, 0.86, 1), mix(low, base, 0.35 + 0.65 * up), mix(base, top, 0.25 + 0.75 * up), low, 11, seed * 7 + k, -0.7)
    return s


def limb(s, path, radii, color, dark, sides=8, seed=0, ridge=0.13):
    """Trunk or bough with ridged bark: every other corner stands out, and the furrows are darker."""
    v, f = len(s.verts), len(s.faces)
    tube(s, path, radii, color, sides, dark, seed)
    r = np.random.default_rng(seed + 3)
    for i, p in enumerate(path):
        for k in range(sides):
            q = v + i * sides + k
            s.verts[q] = tuple(np.array(p) + (np.array(s.verts[q]) - p) * ((1 + ridge if k % 2 else 1 - ridge) + r.uniform(-0.05, 0.05)))
    shade(s, f, color, None, dark, seed)
    for k in range(1, (len(path) - 1) * sides, 2):
        s.colors[f + k] = mix(s.colors[f + k], dark, 0.45)
    return s


def stub(s, at, out, r, color):
    """Broken bough with a pale end."""
    at, out = np.array(at, float), np.array(out, float)
    tube(s, [at, at + out], [r, r * 0.8], color, 6, BARK_LOW)
    return tube(s, [at + out * 0.98, at + out * 1.05], [r * 0.62, r * 0.5], 0xB08E66, 6)


def spray(s, at, out, height, wide, color):
    """One blade of four faces, arched over: its back stands above the line from root to tip."""
    at, out = np.array(at, float), np.array(out, float)
    side = np.array((-out[2], 0, out[0])) / max(float(np.hypot(out[0], out[2])), 1e-6) * wide / 2
    root = at - out * 0.16
    return solid(s, [root - side, root + side, at + out * 0.36 + (0, height * 0.8, 0), at + out + (0, height, 0)], [(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)], color)


def clump(s, blades, radius, height, reach, wide, colors, seed, at=(0, 0, 0), dig=0.35):
    """Soft tuft: short outer blades lean far out, inner ones stand taller. colors run from the middle to the rim."""
    r = np.random.default_rng(seed)
    for k in range(blades):
        t = (k + 0.5) / blades
        a, d = k * 2.39996 + r.uniform(-0.35, 0.35), radius * math.sqrt(t) * r.uniform(0.8, 1.1)
        h, lean = height * (1 - 0.38 * t) * r.uniform(0.8, 1.12), reach * (0.3 + 0.7 * t) * r.uniform(0.75, 1.15)
        c = colors[int(np.clip(t * len(colors) + r.uniform(-0.4, 0.4), 0, len(colors) - 1))]
        spray(s, np.array(at) + way(a) * d - (0, dig, 0), way(a + r.uniform(-0.5, 0.5)) * lean, h + dig, wide * r.uniform(0.8, 1.2), c)
    return s


def stalk(s, x, z, top, color, w=0.08, dig=0.3):
    return solid(s, [(x - w, -dig, z - w * 0.6), (x + w, -dig, z - w * 0.6), (x, -dig, z + w), top], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], color)


def bloom(s, x, z, height, lean, size, petal, heart, stem, sides=5):
    """Flower on a stalk, tipped the way it leans: a ring of petals and a raised heart."""
    top, tip = np.array((x + lean[0], height, z + lean[1])), np.array((lean[0], 0.55, lean[1]))
    tip /= np.linalg.norm(tip)
    stalk(s, x, z, top, stem)
    u = np.cross(tip, (0, 0, 1))
    u /= np.linalg.norm(u)
    v = np.cross(u, tip)

    def disc(q, r, n):
        return [top + tip * q + (u * math.cos(a) + v * math.sin(a)) * r for a in np.arange(n) * 2 * math.pi / n]
    faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)] + [(sides + 1, 1 + (k + 1) % sides, 1 + k) for k in range(sides)]
    solid(s, [top - tip * size * 0.35, *disc(size * 0.12, size, sides), top + tip * size * 0.3], faces, petal)
    for k in range(0, sides, 2):
        s.colors[-1 - k] = mix(petal, stem, 0.14)
    return solid(s, [*disc(size * 0.16, size * 0.45, 3), top + tip * size * 0.62], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], heart)


# ---------------------------------------------------------------- trees
def oak():
    """Short thick bole, wide roots, five boughs and an uneven crown."""
    s, c = Shape(), Shape()
    limb(s, [(0, -7, 0), (0.1, 0, 0), (0.4, 4, 0.1), (0.9, 11, 0.5), (1.3, 19, 0.7), (1.6, 29, 0.8)], [3.8, 2.9, 2.2, 2.0, 1.4, 0.7], BARK, BARK_LOW, 10, 1)
    for k, a in enumerate((0.3, 1.7, 2.9, 4.1, 5.3)):
        limb(s, [way(a) * r + (0, y, 0) for r, y in ((1.4, 3.6), (3.0, 1.2), (5.2, -0.6), (7.0, -3))], [0.9, 1.0, 0.7, 0.4], BARK, BARK_LOW, 5, 10 + k, 0.05)
    for k, (path, r) in enumerate((([(0.9, 10, 0.5), (-4, 15, 2), (-7, 21, 3.4), (-10, 26, 4.5)], (1.3, 1.0, 0.75, 0.4)), ([(1.2, 13, 0.6), (6, 18, -2), (9, 22, -3), (12, 27, -4)], (1.2, 0.95, 0.7, 0.4)),
                                   ([(1.2, 16, 0.6), (2, 20, 5), (3, 25, 10)], (0.95, 0.7, 0.4)), ([(1.2, 17, 0.6), (-1, 21, -5), (-2, 26, -10)], (0.95, 0.7, 0.4)), ([(-4, 15, 2), (-8, 17.5, 0.5), (-12, 22.5, -1)], (0.6, 0.45, 0.25)))):
        limb(s, path, r, BARK, BARK_LOW, 6, 20 + k, 0.08)
    stub(s, (1.6, 8, -1.4), (1.3, 1.2, -2.0), 0.6, BARK)
    for k, (at, size, n) in enumerate((((1, 34, 0), (25, 20, 24), 16), ((-10, 28.5, 5), (19, 13, 17), 11), ((12, 29, -4), (19, 13, 18), 11), ((3, 27.5, 12), (17, 12, 14), 9), ((-3, 28.5, -11), (17, 13, 14), 9))):
        mass(c, at, size, OAK, n, 10 + k)
    return s, c


def beech():
    """Tall clean trunks under high oval crowns, two to a clump."""
    s, c, bark, low = Shape(), Shape(), 0x9A8F7C, 0x7F7565
    limb(s, [(0, -7, 0), (0, 0, 0), (0.1, 3, -0.1), (0.6, 18, -0.4), (1.2, 30, -0.6), (1.6, 40, -0.8)], [3.0, 2.3, 1.75, 1.35, 1.0, 0.6], bark, low, 9, 1, 0.06)
    limb(s, [(8, -8, 6), (8, 0, 6), (8.1, 2.6, 6.1), (8.6, 15, 6.6), (8.9, 27, 7)], [2.2, 1.7, 1.3, 1.0, 0.6], bark, low, 8, 2, 0.06)
    for k, (a, x, z) in enumerate(((0.4, 0, 0), (2.4, 0, 0), (4.3, 0, 0), (1.2, 8, 6), (5.0, 8, 6))):
        limb(s, [way(a) * r + (x, y, z) for r, y in ((1.0, 2.8), (2.4, 0.8), (4.4, -1.6))], [0.7, 0.75, 0.35], bark, low, 5, 5 + k, 0.04)
    for k, path in enumerate(([(0.4, 14, -0.3), (-3, 20, 1), (-5, 27, 2.5)], [(0.7, 19, -0.4), (4, 25, -3), (6, 31, -4)], [(1, 25, -0.5), (-3, 31, -3), (-4.5, 36, -4)], [(8.6, 14, 6.6), (11.5, 19, 9), (12.5, 24, 10)])):
        limb(s, path, [0.7, 0.5, 0.25], bark, low, 5, 30 + k, 0.04)
    for y, a in ((9, 0.6), (13.5, 3.6), (6.5, 4.4)):  # old branch scars, dark eyes in the smooth bark
        p, q, w = np.array((0.35 + y * 0.012, y, -0.2)), way(a), way(a + math.pi / 2)
        s.hull([p + q * (1.25 + 0.3 * u) + w * 0.62 * math.cos(t) + (0, 0.36 * math.sin(t), 0) for u in (0, 1) for t in np.arange(6) * math.pi / 3], 0x5E564A)
    for k, (at, size, n) in enumerate((((0.5, 29, -0.5), (19, 17, 18), 12), ((-4.5, 37, 4), (13, 15, 12), 8), ((3.8, 42, -2), (16, 18, 15), 11), ((1.2, 53, 0), (10, 15, 10), 7))):
        mass(c, at, size, BEECH, n, 30 + k, (0.38, 0.54), -0.75)
    for k, (at, size, n) in enumerate((((8.8, 24, 7), (13, 14, 13), 8), ((9.6, 33, 6), (10, 13, 10), 7))):
        mass(c, at, size, (0x659240, 0x86B24E, 0x4C7836), n, 35 + k, (0.38, 0.54), -0.75)
    return s, c


def hawthorn():
    """Small, crooked, pale with blossom on top."""
    s, c, dark = Shape(), Shape(), 0x4A372A
    limb(s, [(0, -5, 0), (0.2, 0, 0.1), (0.4, 1.4, 0.2), (-1.4, 6, 0.6), (-0.4, 9, 0.3), (0.8, 11.5, 0), (2.4, 15.5, -0.6)], [2.0, 1.5, 1.15, 0.95, 0.85, 0.75, 0.35], BARK_LOW, dark, 8, 1, 0.16)
    for k, (path, r) in enumerate((([(-1.2, 6.2, 0.5), (-3.8, 9, 1.4), (-5.5, 11.6, 2), (-7, 14, 2.4)], (0.7, 0.55, 0.42, 0.2)), ([(0.6, 11, 0), (3.6, 12, -1.6), (5.6, 13.6, -3)], (0.6, 0.45, 0.2)), ([(-0.4, 9, 0.3), (-0.2, 12, 2.6), (0.6, 15, 4)], (0.6, 0.45, 0.2)))):
        limb(s, path, r, BARK_LOW, dark, 6, 4 + k, 0.1)
    for k, a in enumerate((0.8, 2.7, 4.6)):
        limb(s, [way(a) * r + (0, y, 0) for r, y in ((0.8, 1.6), (2.0, 0.3), (3.4, -1.6))], [0.5, 0.5, 0.25], BARK_LOW, dark, 5, 8 + k, 0.05)
    for k, (at, size, n) in enumerate((((2, 17.5, 0), (13.5, 9, 13), 11), ((-6, 15.2, 2.5), (9.5, 7, 9), 8), ((5.8, 14.4, -3), (8, 6, 8), 6), ((0.6, 16.2, 5), (8, 6, 7), 5))):
        mass(c, at, size, THORN, n, 50 + k)
    r, v = np.random.default_rng(5), np.array(c.verts)
    for k in r.choice(np.nonzero(v[:, 1] > 15.5)[0], 72, replace=False):  # blossom in small round sprays on the sunny side
        blob(c, v[k], r.uniform(1.3, 2.5, 3) * (1, 0.75, 1), 0xCDB9A8, 0xD8C8B4, 0x9FA07C, 7, int(k))
    return s, c


def old_oak():
    """Ancient, buttressed, with broken boughs; twice the size of the rest."""
    s, c, bark = Shape(), Shape(), 0x6E523D
    limb(s, [(0, 2.4, 0), (0.4, 7, 0), (1, 12, 0), (1.8, 18, 0.5), (2.5, 25, 1), (2.8, 36, 1), (3, 47, 1)], [5.2, 4.5, 4.0, 3.6, 3.1, 2.1, 1.1], bark, BARK_LOW, 12, 1)
    for k in range(6):
        limb(s, [way(k * 1.0472 + 0.5) * r + (0, y, 0) for r, y in ((14, -5), (10, -0.4), (6.6, 2), (4, 6), (2.4, 11))], [0.6, 1.2, 1.8, 1.7, 1.0], bark, BARK_LOW, 6, 40 + k, 0.1)
    for k, (path, r) in enumerate((([(1.5, 16, 0), (-6, 22, 3), (-13, 29, 6), (-21, 36, 9)], (2.3, 1.8, 1.4, 0.7)), ([(2, 20, 0), (9, 26, -3), (16, 32, -6), (22, 38, -9)], (2.3, 1.7, 1.3, 0.7)),
                                   ([(2.4, 23, 1), (4, 29, 9), (6, 37, 17)], (1.7, 1.2, 0.6)), ([(2.4, 24, 1), (0, 31, -8), (-3, 39, -16)], (1.7, 1.2, 0.6)), ([(-13, 29, 6), (-17, 30, 0), (-23, 35, -3)], (0.9, 0.7, 0.35)), ([(9, 26, -3), (13, 28, 3), (17, 34, 6)], (0.9, 0.7, 0.35)))):
        limb(s, path, r, bark, BARK_LOW, 7, 60 + k, 0.1)
    stub(s, (3.4, 13, 2.4), (2.6, 1.6, 2.8), 1.1, bark)
    stub(s, (-0.6, 21, -2.4), (-1.6, 1.4, -2.6), 0.8, bark)
    for k, (at, size, n) in enumerate((((3, 55, 1), (37, 24, 35), 17), ((-20, 42, 9), (29, 17, 25), 12), ((21, 43, -9), (29, 17, 25), 12), ((6, 42, 19), (27, 16, 21), 10), ((-3, 44, -18), (27, 16, 21), 10))):
        mass(c, at, size, OLD, n, 90 + k, (0.34, 0.5))
    return s, c


# ---------------------------------------------------------------- plants and rocks
def bush():
    s = Shape()
    for k, (at, size, n) in enumerate((((0, 1.7, 0), (7.4, 5.2, 6.6), 9), ((4, 1.0, 2), (5, 3.6, 4.6), 6))):
        mass(s, at, size, (0x5E8F3E, 0x86B04E, 0x44702F), n, 70 + k, (0.4, 0.56))
    return s


def fern():
    """Bracken: two rings of arching fronds."""
    s = Shape()
    for k in range(12):
        frond(s, (0, -0.2, 0), 30 * k + 9 * (k % 3), 3.7 + 0.6 * (k % 2), 1.05, 2.3, 0.9 + 0.3 * (k % 3), (0x6C9A48, 0x7BA64C)[k % 2], 0x4C7836, 2, 0.16)
    for k in range(6):
        frond(s, (0, 0, 0), 60 * k + 20, 2.4, 0.85, 2.9, 0.1, 0x86B04E, 0x5E8F3E, 2, 0.16)
    return s


def foxglove():
    """Three flower spikes over a low clump. The bells hang round the stalk, small at the tip."""
    s = Shape()
    for k in range(6):
        frond(s, (0, -0.2, 0), 25 + 60 * k + 14 * (k % 3), 3.2, 1.35, 1.4, 0.6, (0x6C9A48, 0x5E8F3E)[k % 2], 0x4C7836, 1)
    for x, z, h, c in ((0.2, 0.1, 6.4, 0x9A5A8A), (-1.3, 0.8, 4.9, 0xAB7199), (1.1, -1.0, 4.2, 0x8C4E80)):
        tube(s, [(x, -0.5, z), (x * 1.1, h * 0.6, z), (x * 1.15, h, z)], [0.16, 0.13, 0], 0x5E8F3E, 3)
        for k in range(9):
            w, q, e = 0.44 * (1 - 0.066 * k), way(h + k * 2.2), way(h + k * 2.2 + math.pi / 2)
            p = np.array((x * 1.12, h * (0.4 + 0.058 * k), z)) + q * 0.1
            s.hull([p, p + q * w * 1.2 - (0, w * 1.6, 0) + e * w * 0.75, p + q * w * 1.2 - (0, w * 1.6, 0) - e * w * 0.75, p + q * w * 2.1 - (0, w * 0.9, 0)], mix(c, 0xDBA6C2, 0.12 * (k % 3)))
    return s


def rocks(stone, dark, moss):
    """Limestone, split along its beds, with moss where the rain sits and chips fallen beside it."""
    big, low, flat = Shape(), Shape(), Shape()
    boulder(big, (0, 2.2, 0), (13, 10, 10), stone, moss, dark, 28, 4)
    boulder(big, (3.2, 1.0, 3.4), (8, 6.4, 6), mix(stone, dark, 0.3), moss, dark, 18, 7, 3.4, 30)
    boulder(big, (-5.6, 0.3, 2.4), (4.6, 3.6, 4), stone, None, dark, 14, 8)
    boulder(big, (6.8, 0.1, -2.4), (3, 2.4, 2.6), mix(stone, dark, 0.4), None, dark, 12, 9)
    boulder(low, (0, 1.2, 0), (9, 6.6, 10.4), stone, mix(stone, moss, 0.35), dark, 24, 9, 2.8)
    boulder(low, (2.8, 0.5, -3.6), (4.6, 3.6, 4), mix(stone, dark, 0.35), None, dark, 14, 3)
    boulder(low, (-3.4, 0.1, 3.4), (2.8, 2, 2.4), stone, None, dark, 12, 5)
    boulder(flat, (0, 0.4, 0), (15, 4, 9), mix(stone, dark, 0.3), None, dark, 20, 14, 4.5, 20)
    boulder(flat, (0.9, 2.5, -0.3), (11.6, 2.6, 7.2), stone, moss, dark, 20, 15, 5, 14)
    boulder(flat, (-4.6, 3.6, -0.6), (4.4, 1.6, 3.8), mix(stone, moss, 0.2), moss, dark, 14, 16, 4, 40)
    boulder(flat, (6.6, 0.1, 3.2), (3.2, 2, 2.6), stone, None, dark, 12, 17)
    return big, low, flat


def verge(seed, radius, count, blades, height, flowers=(), **kw):
    """A cover_tools patch with soft clumps in place of its spikes."""
    s, r = patch(seed, radius, blades, height, tufts=0, **kw), np.random.default_rng(seed + 400)
    knots = [way(a) * radius * 0.55 for a in r.uniform(0, 6.3, 3)] + [np.zeros(3)]
    for k in range(count):
        d = way(r.uniform(0, 6.3)) * radius * math.sqrt(r.uniform(0.01, 1))
        x, _, z = knots[k % 4] + d * 0.4 if r.uniform() < 0.75 else d
        clump(s, int(r.integers(9, 14)), r.uniform(0.9, 1.5), height * r.uniform(0.6, 1), height * 0.42, 0.55, blades, seed * 31 + k, (x, 0, z), 1.8)
        if flowers and k % 2 == 0:
            bloom(s, x + 0.5, z, height * r.uniform(0.75, 1), r.uniform(-0.4, 0.4, 2), 0.34, *flowers[k // 2 % len(flowers)], blades[-1])
    return s


# ---------------------------------------------------------------- grass for the game to spread round each player
def grasses(kit, g, lit, lush, hay):
    """Tones stay within a step of the turf: they should thicken it, not speckle it."""
    deep, mild, pale, straw = mix(g, lush, 0.75), mix(g, lush, 0.35), mix(g, lit, 0.7), mix(g, hay, 0.75)
    kit.blades("GRASS", clump(Shape(), 22, 1.6, 2.5, 1.35, 0.66, (pale, g, mild, deep), 1))
    kit.blades("GRASS_LOW", clump(Shape(), 22, 2.2, 1.5, 0.95, 0.7, (g, pale, mild), 2))
    s = clump(Shape(), 14, 1.3, 2.6, 1.35, 0.56, (straw, g, mild), 3)  # tall grass gone to seed
    for k in range(4):
        q, h = way(1.4 + k * 1.7), 3.4 - 0.3 * k
        spray(s, q * 0.4 - (0, 0.3, 0), q * 0.9, h, 0.17, straw)
        p, e = q * 1.25 + (0, h - 0.35, 0), way(1.4 + k * 1.7 + math.pi / 2) * 0.17
        solid(s, [p - q * 0.28 - (0, 0.5, 0), p + e, p - e, p + q * 0.35 + (0, 0.55, 0)], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], mix(hay, 0xA08850, 0.35))
    kit.blades("GRASS_SEED", s)
    s = clump(Shape(), 9, 1.5, 1.6, 0.95, 0.72, (mild, g, deep), 4)  # ox-eye daisies
    for k, (x, z, h) in enumerate(((0.3, 0.2, 2.0), (-1.2, 0.7, 1.6), (1.1, -1.0, 1.75))):
        bloom(s, x, z, h, (0.3 - 0.28 * k, 0.24 - 0.1 * k), 0.34, 0xDCD6C2, 0xD9AE45, mild)
    kit.blades("DAISY", s)
    s = Shape()  # clover: broad leaves close to the ground and three round heads
    for k in range(11):
        q = way(k * 2.4)
        spray(s, q * 2.2 * math.sqrt((k + 0.5) / 11) - (0, 0.25, 0), q * 0.62, 0.95 + 0.25 * (k % 3), 0.95, (deep, mild, mix(deep, lush, 0.5))[k % 3])
    for k, (x, z) in enumerate(((0.5, 0.6), (-1.1, -0.2), (0.7, -1.3))):
        y = 1.15 + 0.2 * k
        stalk(s, x, z, (x, y, z), mild)
        ring = [way(t) * 0.27 + (x, y, z) for t in np.arange(5) * 1.2566]
        solid(s, [(x, y - 0.12, z), *ring, (x, y + 0.36, z)], [f for i in range(5) for f in ((0, 1 + i, 1 + (i + 1) % 5), (6, 1 + (i + 1) % 5, 1 + i))], (0xC48FAE, 0xB87FA2)[k % 2])
    kit.blades("CLOVER", s)


def meshes(kit):
    stone, dark, land = kit.stone, kit.dark, kit.land
    g = land.PALETTE[0]
    trees = [kit.tree("OAK", *oak(), room=17, foot=3, size=(0.75, 1.25)), kit.tree("BEECH", *beech(), room=13, foot=6, steep=0.6, size=(0.75, 1.2)),
             kit.tree("HAWTHORN", *hawthorn(), room=9, weight=0.5, foot=1.5, size=(0.75, 1.3))]
    plants = [kit.plant("BUSH", bush(), room=4, foot=3), kit.plant("FERN", fern(), room=3.5, foot=2, weight=0.8, size=(0.7, 1.2)), kit.plant("FOXGLOVE", foxglove(), weight=0.6, size=(0.7, 1.15))]
    big, low, flat = rocks(stone, dark, 0x7E9A55)
    stones = [kit.rock("BOULDER", big, foot=5), kit.rock("STONE", low), kit.rock("SLAB", flat, room=8, foot=7, steep=0.6, weight=0.7)]
    old = kit.tree("OLD_OAK", *old_oak(), room=30, foot=8, size=(0.95, 1.1), steep=0.35)
    # Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
    blade = (mix(g, land.SUNLIT, 0.6), g, mix(g, land.LUSH, 0.4), mix(g, land.LUSH, 0.8))
    yellow, cream, mauve = (0xD8BE5A, 0xC79A3C), (0xDCD6C2, 0xD9AE45), (0xA878A8, 0xC9A0BE)
    carpet = [kit.carpet("MEADOW", verge(3, 12, 14, blade, 2.5, (yellow, yellow, cream), shrubs=((0x5E8F3E, 0x86B04E), (0x6E9A40, 0x93B656), (0x52803A, 0x7AA24A)))),
              kit.carpet("GRASS_STONES", verge(8, 12, 11, blade, 2.1, stones=(stone, dark, mix(stone, dark, 0.5)), shrubs=((0x6E9A40, 0x93B656),)), weight=0.8),
              kit.carpet("GRASS", verge(12, 6.5, 6, blade, 2.8, (mauve,), shrubs=((0x5E8F3E, 0x86B04E),)), room=4.5, foot=4, steep=0.45)]
    grasses(kit, g, land.SUNLIT, land.LUSH, land.HAY)
    return trees, stones, plants, [old], carpet


def main():
    kit = Cover("Verdant Valley", "OW_VV")
    *things, carpet = meshes(kit)
    kit.grow(*things, (640, 260, 220, 6), carpet, (620, 240, 360))
    kit.finish()


if __name__ == "__main__":
    main()
