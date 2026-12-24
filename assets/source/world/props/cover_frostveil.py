"""Frostveil's trees, rocks and frozen grass: snow-loaded firs, bare larches, fallen giants. Shapes and scatter: cover_tools.py.

Snow is laid on as soft pads in the biome's own shadowed tones, never as pale flakes."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Shape, blob, boulder, mix, patch, shade, solid, tube  # noqa: E402

BARK, BARK_LOW, NEEDLE, NEEDLE_LOW, GREY, GREY_LOW = 0x5A4A46, 0x433A3C, 0x3F6A6C, 0x294A52, 0x82756F, 0x5E5557
SNOW, SNOW_LOW = 0xD0DBE6, 0xB4C4D5


def way(a):
    return np.array((math.cos(a), 0, math.sin(a)))


def lens(s, rim, up, down, color, under, seed=0):
    """Closed pad: a rim of points under one raised point and over one lowered one."""
    start, n, mid = len(s.faces), len(rim), sum(np.array(p, float) for p in rim) / len(rim)
    faces = [(k, (k + 1) % n, n) for k in range(n)] + [((k + 1) % n, k, n + 1) for k in range(n)]
    solid(s, [*rim, mid + (0, up, 0), mid - (0, down, 0)], faces, color)
    return shade(s, start, color, None, under, seed)


def bough(s, at, a, long, wide, fall, color, under, seed, snow=False):
    """One flat fir bough with three fingers, arching out and down; some carry a pad of snow."""
    out, side, at = way(a), way(a + math.pi / 2), np.array(at, float)

    def spot(t, w):
        return at + out * long * t + side * wide * w + (0, long * 0.16 * math.sin(math.pi * t) - fall * t * t - abs(w) * wide * 0.16, 0)
    lens(s, [spot(*p) for p in ((0, -0.07), (0.46, -0.4), (0.84, -0.5), (0.8, -0.2), (1.0, 0.0), (0.8, 0.2), (0.84, 0.5), (0.46, 0.4), (0, 0.07))], long * 0.075, long * 0.03, color, under, seed)
    if snow:
        lens(s, [spot(*p) + (0, long * 0.045, 0) for p in ((0.36, -0.2), (0.62, -0.3), (0.86, -0.13), (0.88, 0.12), (0.64, 0.3), (0.38, 0.2))], long * 0.085, long * 0.02, SNOW, SNOW_LOW, seed)


def fir(leaves, at, height, radius, tiers, boughs, seed, foot=0.14):
    """Whorls of drooping boughs round a dark core, frosted green below and heavier with snow towards the top."""
    r, x, z = np.random.default_rng(seed), at[0], at[1]
    for k in range(tiers):
        t = k / tiers
        y, long = height * (foot + (0.93 - foot) * t ** 0.94), radius * (1 - t) ** 0.8 * r.uniform(0.93, 1.05)
        n = max(4, round(boughs * (1 - 0.55 * t)))
        start = len(leaves.faces)  # core: a plain dark cone the boughs grow from
        ring, rise = [(x + math.cos(a) * long * 0.66, y - long * 0.2, z + math.sin(a) * long * 0.66) for a in np.arange(6) * math.pi / 3 + k], height * 0.93 / tiers * 2.1
        leaves.hull(ring + [(x, min(y + rise, height * 0.99), z)], 0)
        shade(leaves, start, mix(NEEDLE_LOW, NEEDLE, 0.3), None, NEEDLE_LOW, seed + k)
        for j in range(n):
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / n + r.uniform(-0.16, 0.16)
            q, snowy = long * r.uniform(0.86, 1.12), r.uniform() < 0.24 + 0.5 * t
            bough(leaves, (x, y + long * 0.12, z), a, q, q * min(1.0, 4.1 / n + 0.18), q * (0.42 - 0.12 * t), mix(NEEDLE, SNOW, 0.03 + 0.2 * t * t + r.uniform(0, 0.07)), NEEDLE_LOW, seed * 9 + k * 20 + j, snowy)
    top, start = height * 0.87, len(leaves.faces)
    leaves.hull([(x + math.cos(a) * radius * 0.12, top + 0.4 * (i % 2), z + math.sin(a) * radius * 0.12) for i, a in enumerate(np.arange(6) * math.pi / 3)] + [(x + 0.2, height, z)], 0)
    shade(leaves, start, mix(NEEDLE, SNOW, 0.5), None, NEEDLE_LOW, seed)


def limb(s, path, radii, color, dark, sides=8, seed=0, ridge=0.13):
    """Trunk or bough with ridged bark: every other corner stands out, and the furrows are darker."""
    v, f, r = len(s.verts), len(s.faces), np.random.default_rng(seed + 3)
    tube(s, path, radii, color, sides, dark, seed)
    for i, p in enumerate(path[:len(path) - (radii[-1] == 0)]):
        for k in range(sides):
            q = v + i * sides + k
            s.verts[q] = tuple(np.array(p) + (np.array(s.verts[q]) - p) * ((1 + ridge if k % 2 else 1 - ridge) + r.uniform(-0.05, 0.05)))
    shade(s, f, color, None, dark, seed)
    for k in range(1, (len(path) - 1) * sides, 2):
        s.colors[f + k] = mix(s.colors[f + k], dark, 0.45)
    return s


def roots(s, at, r0, n, color, dark, seed):
    r = np.random.default_rng(seed)
    for k in range(n):
        a, long = 2 * math.pi * k / n + r.uniform(-0.3, 0.3), r0 * r.uniform(1.9, 2.8)
        tube(s, [np.array(at) + way(a) * r0 * 0.4 + (0, r0 * 1.2, 0), np.array(at) + way(a) * long * 0.6 + (0, r0 * 0.25, 0), np.array(at) + way(a) * long - (0, 1.2, 0)], [r0 * 0.5, r0 * 0.36, r0 * 0.16], color, 5, dark, seed + k)


def pad(s, at, size, n, seed):
    """Snow lying thick on something: rounded above, shadowed at its lip."""
    return blob(s, at, size, SNOW_LOW, SNOW, mix(SNOW_LOW, 0x8FA6BC, 0.5), n, seed, -0.42)


def grass(blades, radius, height, reach, wide, colors, seed, s=None, at=(0, 0)):
    """Full, leaning clump: each blade is a slim solid of four faces, bowed over from the middle outwards."""
    s, r = s or Shape(), np.random.default_rng(seed)
    for k in range(blades):
        a, d = k * 2.39996 + r.uniform(-0.3, 0.3), radius * math.sqrt((k + 0.4) / blades)
        h, out = height * r.uniform(0.62, 1.08) * (1 - 0.3 * d / radius), way(a + r.uniform(-0.7, 0.7)) + (0.25, 0, 0.1)
        root, run = np.array((at[0], 0, at[1])) + way(a) * d, reach * r.uniform(0.6, 1.1)
        side = np.array((-out[2], 0, out[0])) * wide / 2
        solid(s, [root - side - out * 0.18 - (0, 0.8, 0), root + side - out * 0.18 - (0, 0.8, 0), root + out * run * 0.34 + (0, h * 0.72, 0), root + out * run + (0, h, 0)],
              [(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)], colors[k % len(colors)])
    return s


def meshes(kit):
    """Every mesh of the set, as (trees, rocks, plants, special, carpet)."""
    g, g2 = kit.land.PALETTE[:2]
    trunk, leaves = Shape(), Shape()
    limb(trunk, [(0, -8, 0), (0, 0.4, 0), (0.1, 5, 0.1), (0.2, 22, 0), (0, 40, 0)], [2.4, 1.9, 1.35, 1.0, 0.5], BARK, BARK_LOW, 8, 1)
    roots(trunk, (0, 0, 0), 1.7, 5, BARK, BARK_LOW, 5)
    for k, (y, a) in enumerate(((4.6, 0.6), (6.4, 2.5), (5.6, 4.4))):  # dead lower branches, snapped
        tube(trunk, [(0, y, 0), way(a) * 2.6 + (0, y + 0.3, 0), way(a) * 4.4 + (0, y - 0.5, 0)], [0.32, 0.22, 0.08], GREY_LOW, 5, BARK_LOW, k)
    fir(leaves, (0, 0), 62, 14, 11, 9, 3)
    tall = kit.tree("FIR", trunk, leaves, room=11, foot=2, size=(0.6, 1.25))

    trunk, leaves = Shape(), Shape()  # three young firs on one root mound: fills a wood cheaply
    for k, (x, z, h) in enumerate([(-5, 2, 34), (5.5, 4, 25), (2, -6, 40)]):
        limb(trunk, [(x, -9, z), (x, 0.4, z), (x, 9, z), (x, h * 0.6, z)], [1.4, 1.15, 0.8, 0.3], BARK, BARK_LOW, 6, k)
        fir(leaves, (x, z), h, h * 0.235, 6, 7, 30 + 9 * k, 0.1)
    trio = kit.tree("FIR_TRIO", trunk, leaves, room=13, foot=7, steep=0.5, weight=0.9, size=(0.7, 1.25))

    larch, r = Shape(), np.random.default_rng(17)  # bare larch, snow lying along its limbs
    trunk_ = [(0, -7, 0), (0, 0.6, 0), (0.9, 7, 0.2), (1.6, 14, 0), (0.9, 22, 0.6), (0.6, 29, 1), (1.6, 37, 0.8), (2.4, 43, 1)]
    limb(larch, trunk_, [2.2, 1.6, 1.25, 1.1, 0.9, 0.7, 0.4, 0], GREY, GREY_LOW, 8, 3)
    roots(larch, (0, 0, 0), 1.5, 5, GREY, GREY_LOW, 9)
    for k in range(13):
        y, a = 9 + k * 2.35, k * 2.4 + 0.4
        x0, z0 = (np.interp(y, [p[1] for p in trunk_], [p[c] for p in trunk_]) for c in (0, 2))
        d, up = (10.5 - 0.62 * k) * r.uniform(0.8, 1.1), 3.4 + 0.12 * k
        path = [np.array((x0, y, z0)), np.array((x0, y + up * 0.12, z0)) + way(a) * d * 0.35, np.array((x0, y + up * 0.5, z0)) + way(a + 0.12) * d * 0.72, np.array((x0, y + up, z0)) + way(a) * d]
        tube(larch, path, [0.52 - 0.02 * k, 0.4 - 0.016 * k, 0.24, 0], GREY, 5, GREY_LOW, k)
        for e, t in ((-1, 1), (1, 2)):
            tube(larch, [path[t], path[t] + way(a + e * 0.8) * d * 0.24 + (0, 0.9, 0), path[t] + way(a + e * 0.65) * d * 0.42 + (0, 2.2, 0)], [0.22, 0.14, 0], GREY, 4, GREY_LOW, k)
        if k % 2 == 0:
            m = (path[1] + path[2]) / 2
            lift, w = 0.42 - 0.012 * k, 0.36
            sd = way(a + math.pi / 2) * w
            lens(larch, [path[1] - way(a) * d * 0.08 + (0, lift, 0), path[1] - sd + (0, lift * 0.8, 0), m - sd + (0, lift * 0.8, 0), path[2] + (0, lift * 0.8, 0), m + sd + (0, lift * 0.8, 0), path[1] + sd + (0, lift * 0.8, 0)], 0.45, 0.25, SNOW, SNOW_LOW, k)
    larch = kit.tree("LARCH", larch, room=9, weight=0.35, foot=1.5, size=(0.65, 1.2))

    bush, r = Shape(), np.random.default_rng(6)  # creeping juniper under lumps of snow
    for k, (x, z, w) in enumerate(((0, 0, 4.6), (3.6, 2.0, 3.0))):
        for j in range(11 - 3 * k):
            a = j * 2.4 + k
            bough(bush, (x, 0.5 + 0.12 * j, z), a, w * r.uniform(0.75, 1.1), w * 0.62, w * 0.16, mix(NEEDLE, SNOW, r.uniform(0, 0.14)), NEEDLE_LOW, 60 + j)
        pad(bush, (x + 0.2, 2.0 - 0.5 * k, z), (w * 1.15, 1.7 - 0.4 * k, w), 20, 61 + k)
    bush = kit.plant("SNOW_BUSH", bush, room=4, foot=3)

    twigs, r = Shape(), np.random.default_rng(8)
    for k in range(15):
        a, h, lean = k * 2.4, r.uniform(3.2, 6.8), r.uniform(0.2, 0.55)
        c, foot = (0xA0483F, 0x7E3B3A, 0xB05A48)[k % 3], way(a) * r.uniform(0.2, 0.9)
        mid = foot + way(a) * h * lean * 0.45 + (0, h * 0.55, 0)
        tube(twigs, [foot - (0, 0.8, 0), mid, foot + way(a + 0.2) * h * lean + (0, h, 0)], [0.2, 0.15, 0], c, 4, 0x6A3436, k)
        if k % 2:
            tube(twigs, [mid, mid + way(a - 0.9) * h * 0.2 + (0, h * 0.34, 0)], [0.12, 0], c, 4, 0x6A3436, k)
    pad(twigs, (0, 0.1, 0), (3.4, 1.3, 3.0), 16, 66)
    twigs = kit.plant("RED_WILLOW", twigs, weight=0.6)

    stone, dark = kit.stone, kit.dark
    big, pair, flat = Shape(), Shape(), Shape()
    boulder(big, (0, 2.4, 0), (13, 11, 11), stone, mix(stone, SNOW, 0.25), dark, 40, 4)
    boulder(big, (5.4, 0.7, 3.8), (6, 4.6, 5), mix(stone, dark, 0.4), None, dark, 22, 14, 3.4, 30)
    pad(big, (-0.4, 8.3, -0.2), (9.8, 3.0, 8.4), 24, 71)
    boulder(pair, (0, 3.4, 0), (9, 13, 9), stone, mix(stone, SNOW, 0.25), dark, 34, 7, 4, 15)
    boulder(pair, (-6.4, 1.6, 2.4), (8, 7, 8), mix(stone, dark, 0.35), None, dark, 26, 8, 4, 40)
    boulder(pair, (4.8, 0.2, 4.4), (3.6, 2.8, 3.2), stone, None, dark, 16, 9, 3.4, 70)
    pad(pair, (-0.1, 9.7, 0), (7.0, 2.5, 6.6), 22, 72)
    pad(pair, (-6.4, 5.0, 2.4), (6.2, 1.9, 6.0), 20, 73)
    for k, (x, y, z, w) in enumerate(((0, 0.6, 0, 16), (1.2, 2.5, -0.4, 13), (-0.8, 4.0, 0.3, 10))):  # split along its beds
        boulder(flat, (x, y, z), (w, 3.0 - 0.3 * k, w * 0.64), (dark, stone, mix(stone, dark, 0.4))[k], None, dark, 26, 11 + k, 4.5, 25 + 6 * k)
    pad(flat, (-0.8, 5.0, 0.2), (8.4, 1.9, 5.6), 20, 74)
    rocks = [kit.rock("BOULDER", big, foot=5), kit.rock("PAIR", pair, room=8, foot=8, steep=0.6, weight=0.7), kit.rock("SLAB", flat, room=8, foot=7, steep=0.6)]

    # Rare: a giant fir blown over, its root plate in the air and snow lying along its back.
    log, r = Shape(), np.random.default_rng(31)
    spine = [(-17, 4.6, 0), (-12, 4.5, 0.3), (-6, 4.2, 0.6), (2, 3.8, 0.4), (10, 3.2, 0), (19, 2.5, -0.5), (27, 1.8, -1), (38, 0.6, -2)]
    limb(log, spine, [4.2, 3.6, 3.2, 2.9, 2.5, 2.1, 1.6, 0.7], BARK, BARK_LOW, 12, 5, 0.09)
    blob(log, (-17.6, 4.8, 0), (3.6, 10.5, 10.5), mix(BARK_LOW, 0x4A4238, 0.5), None, BARK_LOW, 26, 33)  # earth held in the roots
    for k in range(15):
        a, d = k * 0.419 + r.uniform(-0.1, 0.1), r.uniform(7.0, 12.5)
        y, z = math.sin(a), math.cos(a)
        tube(log, [(-16.4, 4.6 + y * 2, z * 2), (-18.6, 4.6 + y * d * 0.55, z * d * 0.55), (-19.3 - k % 3 * 0.7, 4.6 + y * d * 0.85, z * d * 0.85 + 0.6), (-19 - k % 3, 4.6 + y * d, z * d)], [1.2, 0.8, 0.4, 0], BARK, 5, BARK_LOW, k)
    for k in range(12):
        x, a = 0.5 + k * 2.7, (0.5, 1.7, 2.6, 1.1)[k % 4]
        y0, z0 = (np.interp(x, [p[0] for p in spine], [p[c] for p in spine]) for c in (1, 2))
        h = r.uniform(3, 8) * (1 - k * 0.04)
        d = np.array((0.35, math.sin(a), math.cos(a)))
        tube(log, [np.array((x, y0, z0)), np.array((x, y0, z0)) + d * h * 0.6, np.array((x, y0, z0)) + d * h + (0.6, -0.4, 0)], [0.6 - 0.03 * k, 0.4 - 0.02 * k, 0.1], BARK, 5, BARK_LOW, k)
    for k, (x, y, l, w) in enumerate([(-10, 7.7, 11, 4.6), (-2.5, 7.0, 9, 4.3), (6, 6.0, 11, 3.9), (15, 4.9, 10, 3.2), (24, 3.7, 10, 2.6)]):
        pad(log, (x, y, 0.4 - 0.05 * x), (l, 1.9, w), 22, 80 + k)
    log = kit.tree("FALLEN_FIR", log, room=19, foot=7, size=(0.8, 1.2), steep=0.3)

    # Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
    dead, drift = tuple(mix(c, g, 0.22) for c in (0x8C8066, 0x75694F, 0xA3967A)), (mix(g, g2, 0.7), mix(g2, 0x8FA6BC, 0.4))

    def cover(seed, radius, clumps, tall_, **kw):
        s, r = patch(seed, radius, dead, tall_, tufts=0, **kw), np.random.default_rng(seed + 300)
        for k in range(clumps):
            a, d = r.uniform(0, 6.3), radius * math.sqrt(r.uniform(0.02, 0.8))
            grass(9, r.uniform(0.8, 1.3), tall_ * r.uniform(0.7, 1.1), tall_ * 0.5, 0.26, dead[k % 3:] + dead[:k % 3], seed * 40 + k, s, (math.cos(a) * d, math.sin(a) * d))
        return s
    low = ((0x5C7472, 0xAFC0CC), (0x4F6A6A, 0xBCCAD8))
    carpet = [kit.carpet("DEAD_GRASS", cover(3, 12, 13, 2.5, mats=drift[:1], shrubs=low)),
              kit.carpet("DRIFT_STONES", cover(8, 12, 7, 2.0, mats=drift, stones=(stone, dark, stone), shrubs=low[:1]), weight=0.9),
              kit.carpet("SEDGE", cover(12, 6.5, 7, 3.0, stones=(dark,)), room=4.5, foot=4, steep=0.45)]

    # Clumps the game spreads round each player.
    pale = [mix(c, g2, q) for c, q in ((0xA3967A, 0.45), (0x8C8066, 0.4), (0xB4A98C, 0.5), (0x7D7259, 0.35))]
    kit.blades("STRAW", grass(22, 1.25, 2.1, 1.9, 0.34, pale, 1))
    kit.blades("SEDGE", grass(22, 1.0, 3.2, 2.0, 0.28, [mix(c, 0x7E9298, 0.45) for c in pale], 2))
    s = Shape()  # a hummock of snow with grass standing through it
    lens(s, [way(a) * q + (0, -0.12, 0) for a, q in zip(np.arange(9) * 0.698, (2.6, 2.2, 2.5, 2.9, 2.3, 2.0, 2.6, 2.8, 2.3))], 0.75, 0.3, mix(g, g2, 0.45), g2, 4)
    kit.blades("HUMMOCK", grass(18, 1.1, 1.8, 1.3, 0.3, pale, 5, s))
    kit.blades("HEATH", grass(22, 1.2, 1.3, 1.7, 0.42, [mix(c, g2, 0.38) for c in (0x4F6A6A, 0x5C7472, 0x7E5450, 0x46605F)], 6))
    s = Shape()  # pebbles, half sunk
    for k, (x, z, q) in enumerate(((0, 0, 1.5), (1.7, 0.7, 0.9), (-1.3, 1.1, 1.0), (0.5, -1.6, 0.75))):
        start, turned = len(s.faces), np.arange(6) * math.pi / 3 + k
        solid(s, [(x + math.cos(a) * q * 0.62, 0.06 * k - 0.2, z + math.sin(a) * q * 0.5) for a in turned] + [(x + 0.1 * q, q * 0.42, z), (x, -0.5, z)],
              [(i, (i + 1) % 6, 6) for i in range(6)] + [((i + 1) % 6, i, 7) for i in range(6)], stone)
        shade(s, start, mix((stone, dark)[k % 2], g2, 0.3), None, None, k)
    kit.blades("PEBBLES", grass(10, 0.7, 1.3, 1.1, 0.28, pale, 7, s, (0.6, 0.3)))
    return [tall, trio, larch], rocks, [bush, twigs], [log], carpet


def main():
    kit = Cover("Frostveil", "OW_FV")
    trees, rocks, plants, special, carpet = meshes(kit)
    kit.grow(trees, rocks, plants, special, (780, 310, 170, 6), carpet, (270, 200, 460))
    kit.finish()


if __name__ == "__main__":
    main()
