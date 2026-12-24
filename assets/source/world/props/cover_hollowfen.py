"""Hollowfen's trees, rocks and sedge: drowned trunks, stilt-rooted mangroves, hanging moss, reeds. Shapes and scatter: cover_tools.py.

The moss on each tree is a mesh of its own beside trunk and leaves, so it can swing by itself. Mist lies on MOSS_STONE, fireflies
gather at BOG_MYRTLE and at the giant stump's toadstools. Nothing runs on import."""
import dataclasses, math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Item, Shape, blob, boulder, frond, mix, shade, solid, wall  # noqa: E402
from cover_verdant_valley import clump, limb, spray, stalk, stub, verge, way  # noqa: E402

BARK, BARK_LOW, LEAF, LEAF_TOP, LEAF_LOW, MOSS, MOSS2 = 0x5E5648, 0x413D36, 0x477652, 0x6A965C, 0x355A45, 0x86A062, 0x748E58
SILVER, SILVER_LOW, SHELF, HEAD = 0x7C7768, 0x57544A, 0xA9794C, 0x634531


def beard(s, at, length, width, seed, strands=4):
    """Moss hanging in soft uneven strands: each swells below its hold and thins to a rounded end."""
    r, at = np.random.default_rng(seed), np.array(at, float)
    for k in range(strands):
        a = seed * 1.3 + k * 2.4
        x, d, w = at + way(a) * width * (0.15 + 0.33 * k ** 0.5) * (1, 0, 0.7), length * r.uniform(0.5, 1.0) if k else length, width * r.uniform(0.3, 0.42)
        pts, faces, n = [], [], 4
        for t, q in ((-0.06, 0.5), (0.18, 1.0), (0.45, 0.72), (0.74, 0.62), (1, 0.14)):
            c = x - (0, d * t, 0) + way(a + 1) * 0.35 * math.sin(t * 5 + k)
            pts += [c + way(a + i * math.pi / 2) * w * q * (1 if i % 2 else 0.6) for i in range(n)]
        for i in range(4):
            faces += [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for j in range(n)]
        solid(s, pts, [(0, 1, 2, 3), (16, 17, 18, 19), *faces], mix(MOSS, MOSS2, r.uniform()))


def canopy(s, at, size, tones, seed, parts=5):
    """Level spray: one flat dark mass with lighter ones lapped over it, clumpy at the rim."""
    base, top, low = tones
    at, size, r = np.array(at, float), np.array(size, float), np.random.default_rng(seed)
    blob(s, at, size * (0.92, 0.8, 0.92), low, mix(low, base, 0.6), low, 20, seed, -0.4)
    for k in range(parts):
        d, q = way(k * 2 * math.pi / parts + seed), r.uniform(0.46, 0.6)
        blob(s, at + d * size * 0.31 + (0, size[1] * r.uniform(0.02, 0.2), 0), size * q * (1, 1.25, 1), base, mix(base, top, r.uniform(0.5, 1)), low, 15, seed * 9 + k, -0.45)
    blob(s, at + (0, size[1] * 0.3, 0), size * (0.5, 0.75, 0.5), mix(base, top, 0.5), top, base, 15, seed + 5, -0.5)


def roots(s, count, spreadout, high, thick, seed):
    """Bowed stilts, forked at the foot."""
    for k in range(count):
        a, d = k * 2 * math.pi / count + 0.35 * ((k * 3) % 4 - 1.5) * 0.5 + seed, spreadout * (0.85 + 0.12 * ((k * 5) % 3))
        u, v = way(a), way(a + 0.5)
        limb(s, [u * d - (0, 5, 0), u * d * 0.86 + (0, 0.6, 0), u * d * 0.6 + (0, high * 0.6, 0), u * d * 0.28 + (0, high * 0.9, 0), u * 0.8 + (0, high + 0.5, 0)], [thick * 0.6, thick * 0.8, thick, thick * 1.05, thick * 0.9], BARK, BARK_LOW, 6, k)
        if k % 2:
            limb(s, [v * d * 1.02 - (0, 4, 0), v * d * 0.88 + (0, 0.4, 0), u * d * 0.66 + (0, high * 0.5, 0)], [thick * 0.45, thick * 0.55, thick * 0.6], BARK, BARK_LOW, 5, k + 9)


def shelf(s, at, a, w):
    """Bracket fungus: a dark lip under a paler top."""
    c = np.array(at, float) + way(a) * w * 0.35
    s.cylinder(c, w * 0.8, 0.26, mix(SHELF, 0x5A4632, 0.5), 8, w)
    s.cylinder(c + (0, 0.24, 0), w, 0.32, SHELF, 8, w * 0.72)


def mossed(kit, item, name, beards):
    """Gives a tree its hanging moss: one mesh, swinging about the height it hangs from."""
    s = Shape()
    for k, (x, y, z, long) in enumerate(beards):
        beard(s, (x, y, z), long, 2.5, k + 1, 3 + k % 2)
    high = float(np.mean([b[1] for b in beards]))
    return dataclasses.replace(item, meshes=item.meshes + (kit._part(name + "_MOSS", s, False, anim="Foliage", pivot=(0, high, 0)),))


def trees(kit):
    # Fen cypress: a fluted, swollen foot with knees round it, a straight bole, level sprays hung with moss.
    trunk, crown = Shape(), Shape()
    limb(trunk, [(0, -6, 0), (0, -0.4, 0), (0, 2.4, 0), (0.2, 5.6, 0), (0.4, 9.5, 0), (-0.4, 19, 0.3), (-0.8, 29, 0.5), (0, 40, 0.2), (0.4, 50, 0)], [6.2, 5.0, 3.7, 2.5, 1.9, 1.6, 1.3, 0.95, 0.4], BARK, BARK_LOW, 12, 3, 0.17)
    for k in range(6):  # knees
        d = way(k * 1.1 + 0.4) * (6.4 + 1.5 * (k * 2 % 3))
        limb(trunk, [d - (0, 3, 0), d + (0, 0.5, 0), d * 0.98 + (0, 1.5 + 0.7 * (k % 3), 0)], [1.0, 0.75, 0.26], BARK, BARK_LOW, 6, k + 20)
    for a, b, c in (((-0.7, 24, 0.4), (-4, 27, 2), (-8, 28.6, 3.4)), ((-0.6, 31, 0.5), (4, 34, -1.6), (8, 35.4, -3.4)), ((0, 40, 0.2), (-3, 42.5, -1.4), (-5.5, 43.6, -2.4))):
        limb(trunk, [a, b, c], [0.95, 0.65, 0.3], BARK, BARK_LOW, 6, int(b[1]))
    stub(trunk, (0.6, 15, 0.2), (2.2, 1.0, 0.8), 0.6, BARK)
    stub(trunk, (-0.6, 21, 0.4), (-0.8, 0.8, -1.8), 0.5, BARK)
    for y, a in ((5.8, 2.2), (7.6, 2.7), (9.6, 2.3)):
        shelf(trunk, np.array((0.35, y, 0)) + way(a) * 1.7, a, 1.35 - 0.05 * y)
    for k, (at, size) in enumerate((((-7, 29, 3), (17, 6, 13)), ((7, 36, -3), (18, 6.5, 14)), ((0, 46, 0), (18, 12, 17)))):
        canopy(crown, at, size, (LEAF, LEAF_TOP, LEAF_LOW), 10 + k, 5)
    cypress = mossed(kit, kit.tree("FEN_CYPRESS", trunk, crown, room=11, foot=3, size=(0.65, 1.25)), "FEN_CYPRESS", [
        (-11.5, 29.0, 4, 11), (-5, 28.8, 6.5, 8), (-9, 28.8, -0.5, 9), (11, 36.0, -4, 13), (5, 36.0, -7, 10), (9.5, 36, 0.6, 8), (-5, 44.6, 2, 11), (4.6, 44.4, 4.6, 8)])

    # Stilt tree: stands clear of the mud on bowed roots.
    trunk, crown = Shape(), Shape()
    roots(trunk, 6, 9.5, 11, 0.85, 0.2)
    limb(trunk, [(0, 9, 0), (0.6, 13, 0.3), (1, 17, 0.4), (0.2, 22, 0.2), (-1, 27, 0)], [2.2, 1.7, 1.45, 1.15, 0.7], BARK, BARK_LOW, 10, 5, 0.15)
    for a, b in (((0.9, 17.5, 0.4), (7.4, 25.6, 3.6)), ((0.4, 20, 0.2), (-8, 26, -3.6))):
        limb(trunk, [a, (np.array(a) + b) / 2 - (0, 0.9, 0), b], [0.95, 0.7, 0.35], BARK, BARK_LOW, 6, int(b[0]) + 30)
    stub(trunk, (0.9, 15.4, 0.3), (0.4, 0.9, -2.2), 0.55, BARK)
    for k, (at, size) in enumerate((((-1, 31, 0), (24, 11, 22)), ((8, 26, 4), (15, 7, 13)), ((-9, 26.5, -4), (15, 7, 13)))):
        canopy(crown, at, size, (0x517D55, 0x74A163, LEAF_LOW), 30 + k, 5 if k == 0 else 4)
    stilt = mossed(kit, kit.tree("STILT_TREE", trunk, crown, room=12, foot=7, steep=0.45, size=(0.7, 1.25)), "STILT_TREE", [
        (10, 26, 6, 9), (12, 26, 2, 6), (-11, 26.4, -6, 11), (-13, 26.4, -2, 7), (-3, 28.6, 9, 9), (3, 28.6, -8.5, 7)])

    # Drowned trunk: snapped off, silver-grey, shelf fungus up one side.
    dead = Shape()
    limb(dead, [(0, -6, 0), (0, -0.2, 0), (0, 1.8, 0), (0.4, 5, 0.2), (0.8, 10, 0.4), (1.8, 17.5, 0.2), (3, 25, 0)], [4.4, 3.7, 2.7, 2.1, 1.8, 1.55, 1.35], SILVER, SILVER_LOW, 10, 7, 0.16)
    for k, (a, h) in enumerate(((0.3, 6.5), (1.9, 3.4), (3.4, 5.0), (5.0, 2.4))):  # splintered top
        d = way(a) * 0.72
        limb(dead, [np.array((2.9, 24, 0)) + d, np.array((3.0, 25.6, 0)) + d, np.array((3.1, 25 + h, 0)) + d * 1.2], [0.75, 0.6, 0.08], SILVER, SILVER_LOW, 5, k)
    limb(dead, [(1.4, 15, 0.2), (-2.2, 17.4, 1.7), (-5, 20, 3), (-5.6, 23.4, 3.1), (-6.2, 26.4, 3)], [1.0, 0.8, 0.6, 0.38, 0.06], SILVER, SILVER_LOW, 7, 2)
    limb(dead, [(-4.4, 19.5, 2.7), (-7.4, 21, 4.4), (-9, 23.2, 4.8)], [0.45, 0.3, 0.05], SILVER, SILVER_LOW, 5, 3)
    stub(dead, (1.2, 12.6, 0.3), (2.6, 0.9, -1.2), 0.62, SILVER)
    for k in range(5):
        d = way(k * 1.26 + 0.2)
        limb(dead, [d * 2 + (0, 1.6, 0), d * 4.6 + (0, 0.3, 0), d * (6.4 + k % 2) - (0, 2, 0)], [1.1, 0.75, 0.3], SILVER, SILVER_LOW, 6, k + 12)
    for y, a in ((4.6, 0.9), (6.5, 0.6), (8.4, 1.3), (10.4, 0.8), (13.5, 0.5)):
        shelf(dead, np.array((0.55 + 0.04 * y, y, 0.3)) + way(a) * 1.5, a, 1.75 - 0.07 * y)
    blob(dead, (-1.2, 1.6, 1.6), (3.6, 2.4, 3), 0x5F7F4A, 0x6F8F58, 0x47603C, 14, 4, -0.6)
    return cypress, stilt, kit.tree("DROWNED_TRUNK", dead, room=8, weight=0.7, foot=3, size=(0.7, 1.4))


def bulrush(s, x, z, top, seed):
    """Stalk with a brown head and a dry spike."""
    stalk(s, x, z, top, 0x86985A, 0.13, 0.7)
    base = np.array((x, -0.7, z))
    d = (np.array(top) - base) / np.linalg.norm(np.array(top) - base)
    s.beam(np.array(top) - d * 2.3, np.array(top) - d * 0.55, 0.62, (HEAD, 0x73513A)[seed % 2], 6)


def plants(kit):
    def rocking(name, s, effect=None, **kw):  # kit.plant, but it moves in the wind
        more = {"effect": effect, "emit": (0, 3, 0)} if effect else {}
        return Item((kit._part(name, s, False, anim="Foliage", **more),), **{"room": 3, "foot": 1.5, "steep": 0.9, "size": (0.7, 1.35), **kw})
    s = clump(Shape(), 26, 2.1, 7.2, 1.9, 0.62, (0x92A562, 0x7C9654, 0x64814A, 0x7C9654), 5, dig=0.7)
    clump(s, 14, 2.7, 3.4, 2.1, 0.6, (0x7C9654, 0x5B7647), 6, dig=0.7)
    for k, (x, z, h) in enumerate(((0.6, 0.4, 7.9), (-0.9, 0.9, 6.7), (0.2, -1.2, 8.6), (1.5, -0.5, 6.1), (-1.4, -0.7, 7.3))):
        bulrush(s, x, z, (x * 1.5, h, z * 1.5), k)
    reeds = rocking("REEDS", s, foot=2, size=(0.75, 1.4))
    s, tones = Shape(), (0x4C7A4E, 0x7FA35A, 0x2F5540)
    for k in range(5):  # stems, then small leaf clumps crowded over a dark heart
        limb(s, [way(k * 1.3) * 0.4 - (0, 0.6, 0), way(k * 1.3) * 1.5 + (0, 1.0, 0)], [0.22, 0.12], BARK, BARK_LOW, 4, k)
    blob(s, (0, 1.0, 0), (6.4, 3.0, 5.4), tones[2], None, None, 14, 61, -0.5)
    blob(s, (3.6, 0.7, -1.8), (3.8, 2.4, 3.8), tones[2], None, None, 11, 62, -0.5)
    for k in range(9):
        d = way(k * 2.4) * (0.6 + 2.3 * math.sqrt(k / 9))
        blob(s, d + (0, 2.1 - 0.13 * k, 0), (2.9, 2.0, 2.7), mix(tones[0], tones[2], 0.12 * (k % 3)), mix(tones[1], tones[0], 0.2 * (k % 3)), tones[2], 11, 70 + k, -0.6)
    for k in range(4):
        d = way(k * 1.6 + 0.3)
        blob(s, np.array((3.7, 1.35 + 0.2 * (k % 2), -1.8)) + d * 1.1, (2.4, 1.7, 2.2), tones[0], tones[1], tones[2], 11, 90 + k, -0.6)
    for k in range(8):  # rusty catkins
        d = way(k * 2.4 + 0.5) * (0.5 + 0.35 * k ** 0.5 * 1.4)
        spray(s, d + (0, 2.2 - 0.12 * k, 0), way(k * 2.4) * 0.5, 1.4, 0.3, mix(0x9A7040, tones[1], 0.35))
    return reeds, rocking("BOG_MYRTLE", s, "Motes", room=4, foot=3)


def rocks(kit):
    stone, dark, moss, pale = kit.stone, kit.dark, 0x6F8F58, mix(kit.stone, 0x8A9488, 0.35)
    big, low = Shape(), Shape()
    boulder(big, (0, 2.0, 0), (13, 10, 12), stone, pale, dark, 26, 4, 2.6)
    boulder(big, (5.6, 0.7, 3.2), (6.4, 5, 5.4), mix(stone, dark, 0.3), stone, dark, 18, 21, 3, 25)
    boulder(big, (-5.4, 0.3, 4.4), (4.6, 3.2, 4), stone, pale, dark, 15, 22, 3, 60)
    for x, y, z, w in ((-0.6, 6.7, 0.2, 7.8), (1.6, 6.0, 2.6, 4.2), (5.8, 3.1, 3.2, 4.6), (-2.6, 6.0, -1.8, 4.2)):
        blob(big, (x, y, z), (w, w * 0.34, w * 0.84), mix(moss, LEAF, 0.4), moss, None, 16, int(w * 10), -0.5)
    clump(big, 9, 0.9, 2.6, 1.3, 0.5, (0x7C9654, 0x5F7F4A), 3, (-4.6, 0, -4.6))
    clump(big, 9, 0.9, 2.2, 1.2, 0.5, (0x7C9654, 0x5F7F4A), 4, (2.4, 0, 6.8))
    boulder(low, (0, 0.9, 0), (15, 5.5, 10), stone, pale, dark, 24, 11, 3.0, 20)
    boulder(low, (6.2, 0.4, -3.4), (5, 3.4, 4.4), mix(stone, dark, 0.3), stone, dark, 15, 12, 3, 70)
    for x, y, z, w in ((-1.6, 3.0, 0.2, 8.4), (3.2, 2.8, 1.2, 4.6), (-5.2, 1.8, -1.4, 4.4), (6.2, 1.8, -3.4, 3.2)):
        blob(low, (x, y, z), (w, w * 0.3, w * 0.8), mix(moss, LEAF, 0.4), moss, None, 16, int(w * 10) + 1, -0.5)
    for k in range(5):  # a fern in the crack
        frond(low, (3.6, 1.6, -3.4), k * 72 + 20, 3.4, 1.0, 1.5, 1.2, 0x5E8A55, 0x3F6B4A)
    misty = Item((kit._part("MOSS_STONE", low, True, effect="Mist", emit=(0, 2, 0)),), room=8, foot=7, steep=0.6, size=(0.6, 1.5))
    return [kit.rock("BOULDER", big, foot=5), misty]


def giant(kit):
    """Rare: the stump of a drowned giant, open on one side, big enough to shelter in, lit by toadstools."""
    s, caps = Shape(), Shape()
    wall(s, (14, 19, 21, 24, 26, 22, 19, 16, 18, 23, 24, 27, 28, 23, 20, 15, 13, 10, 9), 13.5, 9.2, 6.8, 1, 0x7C725E, 0xB59F72, BARK_LOW, 1.1, 70)
    for k in range(19):  # bark plates standing off the wall
        a = 0.75 + k * 0.268
        h, low = (13, 9, 17, 11, 15)[k % 5], (0, 1.5, 0, 4)[k % 4]
        u, v = way(a), way(a + math.pi / 2)
        out = lambda y: 13.2 - 4.0 * min(1, (y + 1) / 13)  # noqa: E731
        s.hull([u * (out(y) + e) + v * w + (0, y, 0) for y, w0 in ((low - 1, 1.35), (low + h * 0.6, 1.1), (low + h, 0.25)) for w in (-w0, w0) for e in (-0.8, 0.45)], mix(0x7C725E, BARK_LOW, 0.15 * (k % 4)))
    for k in range(8):
        a, d = k * 0.785 + 0.95, 21 * (0.85 + 0.12 * ((k * 5) % 3))
        if k == 7:
            continue
        limb(s, [way(a) * 7 + (0, 8, 0), way(a) * 11.5 + (0, 4.6, 0), way(a + 0.05) * d * 0.78 + (0, 1.8, 0), way(a + 0.12) * d + (0, -1, 0), way(a + 0.15) * (d + 2) - (0, 5, 0)], [2.3, 2.1, 1.6, 1.1, 0.6], 0x6E6554, BARK_LOW, 8, k, 0.15)
    for y, a, w in ((8, 3.5, 2.4), (10, 3.75, 3.2), (13.4, 3.6, 2.6), (14, 4.25, 2.8), (17, 4.1, 2.0), (12, 5.4, 2.4), (15, 5.6, 1.8)):
        shelf(s, way(a) * 8.6 + (0, y, 0), a, w)
    for k, (a, y, w) in enumerate(((2.2, 8.4, 4.4), (4.4, 7.6, 4.6), (5.2, 9.0, 3.8), (3.0, 4.2, 5), (0.9, 3.4, 4.4), (5.7, 4.0, 4.6))):
        blob(s, way(a) * (12.6 - 0.36 * y) + (0, y, 0), (w, w * 0.4, w), 0x5F7F4A, 0x6F8F58, 0x47603C, 15, k + 5, -0.6)
    for k, (x, z, g) in enumerate(((9.6, 5.8, 1.0), (10.6, 7.2, 0.7), (11.4, -6.2, 1.1), (3.0, -4.2, 0.9), (2.0, -5.0, 0.65), (3.6, 4.6, 0.8), (-3.4, 3.2, 1.0), (-4.4, 2.0, 0.7), (12.6, -5.2, 0.7))):
        y = 1 if math.hypot(x, z) < 7 else 0
        s.beam((x, y - 1.4, z), (x + 0.15, y + 1.5 * g, z), 0.42 * g, 0xBFB48E, 6)
        caps.cylinder((x + 0.15, y + 1.4 * g, z), 1.05 * g, 0.75 * g, 0xA9CB78, 8, 0.3 * g)
    item = kit.tree("GIANT_STUMP", s, room=22, foot=9, size=(0.9, 1.25), steep=0.3)
    return dataclasses.replace(item, meshes=item.meshes + (kit._part("GIANT_STUMP_CAPS_GLOW", caps, False, anim="Pulse", effect="Motes", emit=(3, 6, 0)),))


def shrub(s, x, z, w, tones, seed):
    """Low bush in the carpet: small clumps round a dark heart."""
    blob(s, (x, w * 0.16, z), (w, w * 0.55, w * 0.9), tones[1], None, None, 11, seed, -0.5)
    for k in range(5):
        blob(s, way(k * 1.257 + seed) * w * 0.3 + (x, w * (0.26 + 0.05 * (k % 3)), z), (w * 0.52, w * 0.4, w * 0.5), mix(*tones, 0.25 * (k % 3)), tones[0], tones[1], 9, seed * 5 + k, -0.6)
    return s


def carpets(kit):
    """Low cover for road edges, wood floors and open ground, in tones a little off the land's own."""
    g, g2 = kit.land.PALETTE[:2]
    blade, worn = (mix(g, 0x86904F, 0.55), mix(g, 0x2F5540, 0.4), mix(g, 0x7F8650, 0.8), g2), (mix(g, 0x33513F, 0.45), mix(g, 0x5A5440, 0.55))
    myrtle, rush = ((mix(g, 0x7A9A58, 0.6), 0x3B6249), (mix(g, 0x808A54, 0.6), 0x44644A)), Shape()
    for k in range(8):
        d = way(k * 2.4) * 4.6 * math.sqrt(k / 8)
        clump(rush, 11, 1.0, 3.9 - 0.35 * (k % 3), 1.5, 0.42, (mix(g, 0xA09A5C, 0.6), *blade[:2]), 60 + k, d, 1.8)
    for k in range(3):
        d = way(k * 2.1 + 1) * 2.4
        bulrush(rush, d[0], d[2], (d[0] * 1.2, 4.7 + 0.5 * k, d[2] * 1.2), k)
    sedge = verge(3, 12, 13, blade, 2.9, mats=worn[:1])
    peat = verge(8, 12, 9, blade, 2.2, mats=worn[1:], stones=(kit.stone, kit.dark, mix(kit.stone, kit.dark, 0.5)))
    shrub(shrub(sedge, -6.4, 3.0, 3.6, myrtle[0], 1), 6.0, -5.2, 2.8, myrtle[1], 2)
    shrub(peat, 5.4, 4.6, 3.2, myrtle[0], 3)
    return [kit.carpet("SEDGE", sedge), kit.carpet("PEAT_STONES", peat, weight=0.8),
            kit.carpet("RUSHES", rush, room=4.5, foot=4, steep=0.45)]


def grasses(kit):
    """For the game to spread round each player. Tones stay near the fen floor's, so they thicken it."""
    g, tuft_, damp, dry = kit.land.PALETTE[0], kit.land.TUFT, kit.land.DAMP, kit.land.SEDGE
    lit, low, straw = mix(g, tuft_, 0.7), mix(g, damp, 0.6), mix(g, dry, 0.75)
    kit.blades("SEDGE", clump(Shape(), 22, 1.7, 2.8, 1.7, 0.6, (lit, g, straw, low), 1))
    kit.blades("SEDGE_LOW", clump(Shape(), 22, 2.4, 1.4, 1.15, 0.68, (g, lit, low), 2))
    s = clump(Shape(), 12, 1.4, 1.9, 1.3, 0.55, (straw, g, low), 3)  # cotton grass
    for k in range(4):
        d = way(k * 1.7 + 0.4)
        top = d * 1.1 + (0, 2.9 - 0.25 * k, 0)
        stalk(s, *(d * 0.45)[[0, 2]], top, straw, 0.06)
        solid(s, [top + (0, 0.24, 0), *(top + way(k + a) * 0.24 - (0, 0.06, 0) for a in (0, 2.1, 4.2)), top - (0, 0.5, 0)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], 0xABA886)
    kit.blades("COTTON", s)
    s = Shape()  # bog fern
    for k in range(7):
        frond(s, (0, -0.15, 0), k * 51 + 11 * (k % 3), 2.5 + 0.5 * (k % 3), 0.8, 1.35 + 0.35 * (k % 2), 0.9, (mix(g, 0x5E8A55, 0.6), lit, g)[k % 3], low, 2, 0.14)
    kit.blades("FERN", s)
    s = clump(Shape(), 11, 1.7, 1.5, 1.05, 0.7, (g, low, lit), 5)  # marsh loosestrife
    for k in range(4):
        d = way(k * 1.57 + 0.2) * (0.5 + 0.35 * (k % 2))
        h = 3.0 - 0.35 * k
        stalk(s, d[0], d[2], d * 1.5 + (0, h * 0.55, 0), low, 0.07)
        s.cylinder(d * 1.45 + (0, h * 0.5, 0), 0.2, h * 0.5, mix(0x8E6A98, g, 0.12 * (k % 2)), 4, 0)
    kit.blades("LOOSESTRIFE", s)


def meshes(kit):
    out = trees(kit), rocks(kit), plants(kit), [giant(kit)], carpets(kit)
    grasses(kit)
    return out


def main():
    kit = Cover("Hollowfen", "OW_HF")
    trees_, rocks_, plants_, rare, carpet = meshes(kit)
    kit.grow(list(trees_), rocks_, list(plants_), rare, (430, 130, 210, 5), carpet, (190, 210, 270))
    kit.finish()


if __name__ == "__main__":
    main()
