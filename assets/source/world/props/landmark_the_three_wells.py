"""The Three Wells, Sunscar: three great jars tipped over their wells on sandstone pillars, two still pouring.

Jars, falling water, pools, foam, cloth, fire and palm crowns are their own meshes. Cloth, lantern, hearth and date palm are
town_saffron_wells.py's. Wells and the traveller's shade are levelled into the ground (seat="plot"); pillars, palms and the
half-buried jars meet the slope by themselves. Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import town_saffron_wells as market  # noqa: E402
from prop_tools import Set, Shape, ground, turn  # noqa: E402
from town_saffron_wells import Host, Work, course, drape, foot, jar, lantern, tile, tube, turned, wedge, wrap  # noqa: E402

X, Z, MOUTH = 3840, 3456, 16.5  # middle of the hollow on the mesa; the trail comes in from the east
SAND, SAND2, SAND3, ROCK, PALE = 0xD9A25E, 0xC98F5C, 0xB4763F, 0xA8683E, 0xDDB87A
CLAY, CLAY2, CLAY3, TEAL, TEAL2, CREAM, GOLD = 0xC4623C, 0xB4573A, 0x8A4129, 0x3A8C84, 0x2F7571, 0xDFC592, 0xE8B048
WATER, WATER2, WATER3, FOAM, WOOD, WOOD2 = 0x4AAAB3, 0x3A93A3, 0x6BBDC2, 0xA3D0CC, 0x7A5232, 0x93683F
GREEN = (0x7F9A52, 0x6A8546, 0x97AC63)

JAR = ((0.30, -1.0), (0.54, -0.93), (0.77, -0.72), (0.92, -0.45), (0.99, -0.2), (1.0, 0.0), (0.97, 0.2), (0.88, 0.42), (0.73, 0.61), (0.56, 0.76), (0.45, 0.86),
       (0.42, 0.98), (0.47, 1.07), (0.60, 1.10), (0.62, 1.15), (0.59, 1.20), (0.46, 1.20), (0.36, 1.05), (0.34, 0.7))
SHELL = ((0.30, -1.0), (0.54, -0.93), (0.77, -0.72), (0.92, -0.45), (0.99, -0.2), (1.0, 0.0), (0.97, 0.2), (0.93, 0.30), (0.84, 0.30), (0.88, 0.1), (0.86, -0.2), (0.6, -0.6))


def great_jar(size, broken=False, sides=20):
    """Two-handled jar, base down, middle at the origin, hollow at the neck; or its lower half with a snapped rim."""
    s, skin = Work(), SHELL if broken else JAR
    pts = [[math.cos(a) * r * size, y * size * 1.25, math.sin(a) * r * size] for r, y in skin for a in np.arange(sides) * 2 * math.pi / sides]
    if broken:
        for k in range(sides):
            up = size * 0.36 * (0.25 + abs(math.sin(k * 1.7)) * (1.2 if k % 5 else 0.3))
            for i in (7, 8):
                pts[i * sides + k][1] += up
    inside = 8 if broken else 16

    def paint(i, k):
        if i >= inside:
            return CLAY3
        if not broken and i in (12, 13, 14, 15):
            return TEAL
        return {0: CLAY3, 4: TEAL2, 6: CREAM, 9: TEAL}.get(i, CLAY if (i + k // 3) % 2 else CLAY2)
    n, faces, tones = len(skin), [list(range(sides))], [CLAY3]
    for i in range(n - 1):
        for k in range(sides):
            faces.append([i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k])
            tones.append(paint(i, k))
    s.solid(pts, faces + [[(n - 1) * sides + k for k in range(sides)]], tones + [0x4B2F2A])

    def on(a, y, out=1.0):
        r = np.interp(y, [q[1] for q in skin[:11]], [q[0] for q in skin[:11]]) if not broken else np.interp(y, [q[1] for q in skin[:7]], [q[0] for q in skin[:7]])
        return np.array((math.cos(a) * r * size * out, y * size * 1.25, math.sin(a) * r * size * out))
    for k in range(10):  # raised lozenges low on the body, a zigzag round the widest part
        a, b = 2 * math.pi * (k + 0.25) / 10, 0.16
        s.hull([on(a, -0.66, 1.0), on(a + b, -0.46), on(a - b, -0.46), on(a, -0.26, 1.0), on(a, -0.46, 1.055), on(a, -0.46, 0.9)], GOLD)
        for e in (-1, 1):
            p, q = a, a + e * math.pi / 10
            s.hull([on(t, y + h, o) for t, y in ((p, -0.1), (q, 0.08)) for h in (-0.035, 0.035) for o in (0.97, 1.03)], CREAM)
    if not broken:
        for d in (-1, 1):
            tube(s, [(d * size * q, size * 1.25 * y, 0) for q, y in ((0.80, 0.48), (1.02, 0.6), (1.13, 0.76), (1.05, 0.93), (0.8, 1.0), (0.42, 0.98))], [size * w for w in (0.12, 0.1, 0.09, 0.09, 0.09, 0.1)], TEAL2, 7)
            for y in (0.62, 0.9):
                s.lathe([(size * 0.12, -size * 0.04), (size * 0.12, size * 0.04)], GOLD, 7, (d * size * (1.03 if y < 0.8 else 1.07), size * 1.25 * y, 0))
    return s


def lying(s, tilt=-103):
    s.verts = [tuple(p) for p in Shape._set(s.verts, (0, 0, 0), 0, 0, tilt)]
    return s


def pillar(height, seed, broken=False):
    """Wind-worn drums, cut blocks and tiled bands under a carved cradle; the jar fits into it, mouth towards +X. The well
    stands at X = 34."""
    s, r, y, k = Host(), np.random.default_rng(seed), -8.0, 0
    top = height - 13
    tones = (SAND, SAND2, SAND3, PALE, SAND2)
    while y < top:
        tall = min(r.uniform(9, 15), top - y) if top - y > 7 else top - y
        w = 14.5 - 5.2 * max(0, y / top) ** 0.8
        kind = "blocks" if k % 2 == 0 else "band" if k % 4 == 3 and tall > 6 else "drum"
        if kind == "blocks":
            rows = max(1, round(tall / 6))
            for j in range(rows):
                h = tall / rows
                course(s, w * 0.55, w * (1.02 - 0.02 * j), y + j * h, h - 0.22, 10 if w > 11 else 8, tones, seed * 40 + k * 4 + j, 0.014, 0.5 * (j % 2), 0.45)
            s.lathe([(w * 0.95, y + 0.1), (w * 0.95, y + tall)], ROCK, 14)
        elif kind == "band":
            rows = [(w * 1.05, 0), (w * 1.05, 1.1), (w * 0.95, 1.3), (w * 0.95, tall - 1.3), (w * 1.05, tall - 1.1), (w * 1.05, tall)]
            turned(s, [(a, y + b) for a, b in rows], lambda i, j: (TEAL if j % 2 else TEAL2) if i in (1, 2, 3) else CREAM, 18)
            for j in range(12):
                with s.at(0, y + tall / 2, 0, j * 30), s.at(0, 0, w * 0.93):
                    tile(s, 0, 0, 0, min(2.1, tall * 0.27), GOLD if j % 2 else CREAM, 0.7)
        else:  # soft stone, scoured into ledges
            m, rows, up = 5, [], 0.0
            for i in range(m + 1):
                rows.append((w * (0.9 if i in (0, m) else r.uniform(0.9, 1.06)), y + tall * min(1, up)))
                up += r.uniform(0.7, 1.3) / m
            rows[-1] = (w * 0.92, y + tall)
            rows = [q for i, q in enumerate(rows) if i in (0, m) or q[1] < y + tall - 0.4]
            turned(s, rows, lambda i, j: tones[(i + k + (j // 4 == i % 4)) % 4], 14)
        y, k = y + tall, k + 1
    # Capital: a flared ring on carved brackets, then the horns that hold the jar
    s.lathe([(9.2, top - 0.5), (10.6, top + 1.2), (12.5, top + 2.2), (16.4, top + 5), (17.2, top + 5.4), (17.2, top + 7.4), (16.4, top + 8), (12, top + 8)],
            (SAND2, SAND, SAND2, CREAM, SAND, PALE, PALE), 18)
    for j in range(12):
        a = math.pi * j / 6
        c, q = math.cos(a), math.sin(a)
        s.beam((9.4 * c, top - 1.6, 9.4 * q), (15.4 * c, top + 4.2, 15.4 * q), 1.9, SAND3 if j % 2 else ROCK)
        with s.at(0, top + 6.4, 0, 30 * j + 15), s.at(0, 0, 16.85):
            tile(s, 0, 0, 0, 0.85, TEAL, 0.4)
    for d in (-1, 1):
        for i, (x0, x1, y0, y1, z0, z1) in enumerate(((-9, 11, 7, 12, 9, 17), (-7.4, 9, 12, 17, 11.5, 18), (-5, 6.4, 17, 21.5, 14.4, 19))):
            s.hull([(x + (0.8 if u and x < 0 else -0.8 if u else 0), top + v, d * z) for x in (x0, x1) for u, v in enumerate((y0, y1)) for z in (z0, z1 + 0.4 * u)], (SAND3, SAND2, SAND)[i])
        s.hull([(x, top + v, d * z) for x, v, z in ((-4, 21.4, 15.4), (5, 21.4, 15.4), (-4, 21.4, 19), (5, 21.4, 19), (0.5, 26.5, 18.6))], ROCK)
    for i in range(9):
        a = i * 0.72 + 0.2
        s.rock((math.cos(a) * 15.6, -0.8, math.sin(a) * 15.6), (8 * r.uniform(0.6, 1.1), 5 + 3 * (i % 3), 7 * r.uniform(0.6, 1.1)), (SAND2, ROCK, SAND3)[i % 3], seed + 30 + i, 16)
    return s.hang("TW_GREAT_JAR_BROKEN" if broken else "TW_GREAT_JAR", (3.5, height + 9, 0))


def pour(height):
    """Water from the jar's mouth to the well: one rope in long streaks with thinner strands winding round it."""
    s = Work()
    x0, y0 = 3.5 + 1.2 * MOUTH * 1.25 * 0.974 - 5, height + 9 - 1.2 * MOUTH * 1.25 * 0.225
    way = np.array([(x0, y0 - 0.6), (x0 + 5.5, y0 - 2.6), (x0 + 8.8, y0 - 9), (32.8, y0 - 24), (33.6, y0 * 0.52), (34, y0 * 0.24), (34, 4.6)])
    t = np.concatenate([[0, 0.6, 1, 1.5, 2, 2.6, 3], np.linspace(3.4, 6, 8)])
    path = np.stack([np.interp(t, range(7), way[:, 0]), np.interp(t, range(7), way[:, 1])], 1)
    thick = np.interp(t, range(7), (4.0, 4.1, 3.6, 2.9, 2.5, 2.8, 4.0))
    r, sides = np.random.default_rng(int(height)), 9
    tone = (WATER, WATER2, WATER3, WATER2, WATER, FOAM, WATER2, WATER, WATER3)
    tube(s, [(x, y, 0.25 * math.sin(k * 1.3)) for k, (x, y) in enumerate(path)], thick * r.uniform(0.92, 1.08, len(t)), [tone[k] for _ in range(len(t) - 1) for k in range(sides)] + [WATER] * 2, sides)
    for j in range(5):
        spin, a, n = r.uniform(0.14, 0.3) * (-1) ** j, j * 1.26, len(t)
        first = 3 + j % 3
        line = [(path[k][0] + math.cos(a + spin * k) * thick[k] * 1.02, path[k][1], math.sin(a + spin * k) * thick[k] * 1.02) for k in range(first, n)]
        tube(s, line, [0.1] + [0.75 + 0.3 * math.sin(k + j) for k in range(first + 1, n)], (FOAM, WATER3)[j % 2], 4)
    return s


def foam():
    """Boil where the water lands."""
    s, r = Work(), np.random.default_rng(8)
    for k in range(15):
        a, q = k * 2.4, 2.4 + 0.32 * k
        w = r.uniform(1.6, 3.2) * (1.25 - 0.05 * k)
        s.rock((math.cos(a) * q, 0.1, math.sin(a) * q), (w * 1.2, w * 0.85, w * 1.2), (FOAM, 0xB4D9D2, WATER3)[k % 3], 80 + k, 12)
    for q, n in ((7.2, 11), (9.2, 13)):  # broken rings going out
        for k in range(n):
            if k % 4 != 3:
                wedge(s, q - 0.28, q + 0.3, 2 * math.pi * k / n, 2 * math.pi * (k + 0.86) / n, -0.1, 0.3, FOAM)
    return s


def surface():
    s, r = Work(), np.random.default_rng(3)
    rows = [(10.9, -0.6), (10.9, 0.0), (8.6, 0.14), (6.4, 0.0), (4.2, 0.2), (0.1, 0.1)]
    return turned(s, rows, lambda k, j: (WATER, WATER2, WATER3)[r.integers(3)], 20)


def well(wet):
    s = Host()
    s.lathe([(17.4, -4), (16.9, 0.1), (15.6, 0.5)], ROCK, 22)
    course(s, 10.8, 16.9, -0.6, 1.5, 22, (SAND3, ROCK, SAND2), 6)  # worn step all round
    for row in range(3):
        course(s, 10.9, 15.0 - row * 0.3, 0.9 + row * 1.95, 1.9, 18, (SAND, SAND2, PALE, SAND3, SAND), 20 + row, 0.012, 0.5 * (row % 2), 0.3)
    for k in range(22):  # glazed rim, every stone its own
        a, b = 2 * math.pi * k / 22, 2 * math.pi * (k + 1) / 22
        wedge(s, 10.5, 15.5, a + 0.01, b - 0.01, 6.7, 7.9 + 0.12 * math.sin(k * 2.3), (TEAL, CREAM, TEAL2, CREAM)[k % 4], 0.3)
        if k % 2:
            with s.at(0, 4.0, 0, k * 360 / 22), s.at(0, 0, 14.75):
                tile(s, 0, 0, 0, 0.95, (TEAL, GOLD)[k // 2 % 2], 0.45)
    if wet:
        s.lathe([(11.2, -4), (11.2, 1.0)], TEAL2, 18)
        s.hang("TW_WELL_WATER", (0, 6.1, 0)).hang("TW_FOAM", (0, 6.2, 0))
        for e, (a, h) in enumerate(((2.2, 3.4), (2.5, 2.4), (4.4, 2.9))):
            jar(s, (math.cos(a) * 13, 7.9, math.sin(a) * 13), h, (CLAY, TEAL, CLAY2)[e], CREAM)
    else:  # drifted full of sand, with the shards of the jar that fed it
        s.lathe([(11.2, -4), (11.2, 3.0), (7, 4.4), (2, 5.2)], (SAND3, PALE, PALE), 16)
        s.rock((3, 3.6, -1), (15, 5, 13), SAND, 4, 22)
        s.rock((-4.5, 3.2, 3), (11, 4, 9), PALE, 5, 20)
        for k in range(9):  # curved pieces of the jar's shoulder, sunk at odd angles
            a, q, w = k * 0.83, (13.2, 5.5, 18)[k % 3], (3.4, 2.8, 2.2)[k % 3]
            piece = Work()
            tall = [w * h for h in ((0.25, 1.0, 1.25, 0.7, 0.2), (0.7, 1.3, 0.8, 0.95, 0.15), (0.2, 0.6, 1.2, 1.0, 0.45))[k % 3]]
            for j in range(4):
                u0, u1 = (j - 2) * 0.27, (j - 1) * 0.27
                for y0, y1, c in ((-1.0, 0.25, (CLAY, CLAY2)[k % 2]), (0.25, 0.45, (TEAL, CREAM)[k % 2]), (0.45, 1.0, (CLAY, CLAY2)[k % 2])):
                    piece.hull([(math.sin(u) * r_, (h if v == 1 else w * v if h > w * v else h), math.cos(u) * r_ - w * 1.5) for u, h in ((u0, tall[j]), (u1, tall[j + 1])) for v in (y0, y1) for r_ in (w * 1.5, w * 1.5 + 0.34)], c) if min(tall[j], tall[j + 1]) > w * y0 + 0.05 else None
            piece.verts = [tuple(p) for p in Shape._set(piece.verts, (math.cos(a) * q, (7.9, 4.6, 0.3)[k % 3], math.sin(a) * q), k * 77, (-38, 24, -52)[k % 3], (18, -26, 8)[k % 3])]
            s.add(piece)
    return s


def buried(seed, wide):
    """Jar half sunk in the sand, a path marker."""
    s = great_jar(wide, sides=16)
    s.verts = [tuple(p) for p in Shape._set(s.verts, (0, wide * 0.35, 0), seed * 50, 34 + seed * 9, 12)]
    r = np.random.default_rng(seed)
    for k in range(6):  # sand heaped round it, higher on the windward side
        a, q = k * 1.05 + 0.4, wide * r.uniform(0.75, 1.05)
        s.rock((math.cos(a) * q, -wide * 0.34, math.sin(a) * q), (wide * r.uniform(1.3, 2.0), wide * r.uniform(0.75, 1.15), wide * r.uniform(1.2, 1.8)), market.SANDS[k % 3], seed * 11 + k, 18)
    for k in range(4):
        a = k * 1.7 + 1
        s.rock((math.cos(a) * wide * 1.7, 0, math.sin(a) * wide * 1.7), (1.5, 1.0, 1.3), (SAND2, SAND3)[k % 2], seed * 31 + k, 11)
    return s


POSTS = ((-13, -9, 15), (13, -9, 17), (13, 9, 12), (-13, 9, 11))


def shade():
    """Caravan awning, rug and cups: somewhere to sit out of the sun."""
    s, r = Host(), np.random.default_rng(5)
    for x, z, h in POSTS:
        s.beam((x, -4, z), (x * 0.97, h + 0.5, z * 0.97), 0.8, WOOD, 7)
        for q in (0.3, 0.93):
            wrap(s, x * (1 - 0.03 * q), h * q, z * (1 - 0.03 * q), 0.62, 0.7)
        s.lathe([(0.3, 0), (0.7, 0.5), (0.3, 1.1), (0.06, 1.7)], GOLD, 7, (x * 0.97, h + 0.4, z * 0.97))
        s.beam((x * 0.97, h - 0.3, z * 0.97), (x * 1.42, -0.4, z * 1.5), 0.2, CREAM, 3)
        s.beam((x * 1.42, -1.2, z * 1.5), (x * 1.46, 1.0, z * 1.55), 0.45, WOOD2)
    foot(s, 25, 17.5, color=market.FOOT)
    for i in range(6):  # stone floor
        for j in range(4):
            s.box((-10.4 + 4.16 * i, 1.2, -6.5 + 4.33 * j), (4.0, 0.9 + r.uniform(-0.1, 0.14), 4.17), (SAND2, PALE, SAND)[r.integers(3)], top=0.96)
    for q, (w, d, c) in enumerate(((19, 11.6, CLAY2), (16.4, 9.4, CREAM), (15.2, 8.2, CLAY), (12, 5.4, TEAL))):
        s.box((0, 1.72 + 0.1 * q, 0), (w, 0.24, d), c)
    for k in range(5):
        s.hull([(-5 + 2.5 * k + a, 2.0, b) for a, b in ((-1, 0), (1, 0), (0, -2), (0, 2))] + [(-5 + 2.5 * k, 2.28, 0)], GOLD if k % 2 else CREAM)
    for e in (-1, 1):
        for k in range(9):
            s.box((e * 9.9, 1.72, -5.2 + 1.3 * k), (1.0, 0.14, 0.4), CREAM)
    for k, (x, z, c) in enumerate(((-6.4, -4.2, CLAY), (6.6, -4.2, GOLD), (-7.2, 3.6, GOLD), (6.8, 3.8, TEAL2))):
        s.hull([(x + e * a, 2.0 + y, z + f * b) for e in (-1, 1) for f in (-1, 1) for a, y, b in ((1.7, 0.1, 1.5), (2.0, 0.65, 1.75), (1.4, 1.25, 1.2))], c)
    s.lathe([(1.2, 1.9), (0.8, 2.4), (0.9, 2.9), (2.7, 3.1), (2.8, 3.4), (2.6, 3.4), (2.5, 3.25)], (WOOD, WOOD, WOOD, WOOD2, WOOD2, GOLD), 14)
    s.lathe([(0.3, 0), (0.75, 0.5), (0.7, 1.0), (0.3, 1.5), (0.36, 1.7), (0.1, 2.0)], GOLD, 9, (0.3, 3.3, 0.2))
    tube(s, [(0.9, 3.9, 0.2), (1.4, 4.4, 0.2), (1.7, 4.9, 0.2)], [0.17, 0.13, 0.1], GOLD, 5)
    for x, z, c in ((-1.5, -0.7, TEAL), (1.6, -1.1, CREAM), (-1.1, 1.3, CLAY)):
        s.lathe([(0.26, 0), (0.42, 0.55), (0.34, 0.55), (0.25, 0.3)], (c, c, CLAY3), 8, (x, 3.3, z))
    jar(s, (-10.4, 1.6, -6.4), 4.2, CLAY)
    jar(s, (-7.8, 1.6, -7), 2.8, TEAL)
    market.sack(s, (10.2, 1.6, -6.2), 2.6, market.STRAW, 20)
    lantern(s, 0, 12.6, 0, 1.0, 0.7)
    s.beam((-12.7, 12.7, 0), (12.7, 14.3, 0), 0.4, WOOD2, 6)
    return s.hang("TW_SHADE_CLOTH", (0, 13, -9))


def cloth():
    """Striped roof cloth; pivot at its high back edge."""
    a, b, c, d = ((x * 1.04, h - 13 + 0.35, z * 1.04 + 9) for x, z, h in POSTS)
    return drape(Work(), a, b, c, d, (TEAL, CREAM), 12, 6, 1.6, 0.12, scallop=1.6)


def oasis(seed):
    """Green tuft that lives on the spill: bent blades, a few flowers."""
    s, r = Work(), np.random.default_rng(seed)
    for k in range(34):
        a, q = r.uniform(0, 6.3), 2.6 * math.sqrt(r.uniform(0.01, 1))
        c, d, h = math.cos(a), math.sin(a), r.uniform(1.4, 3.4)
        x, z, w = c * q, d * q, 0.24
        s.solid([(x - d * w, -0.8, z + c * w), (x + d * w, -0.8, z - c * w), (x + c * w, -0.8, z + d * w), (x + c * h * 0.45, h, z + d * h * 0.45)], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], GREEN[k % 3])
    for k in range(5):
        a = k * 1.3
        s.beam((math.cos(a) * 1.4, -0.4, math.sin(a) * 1.4), (math.cos(a) * 2.0, 2.6, math.sin(a) * 2.0), 0.14, GREEN[1], 3)
        s.rock((math.cos(a) * 2.0, 2.7, math.sin(a) * 2.0), (0.8, 0.55, 0.8), (GOLD, CLAY)[k % 2], k, 9)
    return s


class Renamed:
    """The market's shared parts under this set's own prefix."""

    def __init__(self, kit):
        self.kit = kit

    def mesh(self, name, shape, *a, **k):
        return self.kit.mesh(name.replace("SW_", "TW_"), shape, *a, **k)

    def fit(self, host, mesh, *a):
        self.kit.fit(host, mesh.replace("SW_", "TW_"), *a)


def low(x, z, reach):
    """Lowest ground under a round footprint, and how much it falls there."""
    h = [ground(x + math.cos(b) * reach, z + math.sin(b) * reach) for b in np.arange(6) * math.pi / 3] + [ground(x, z)]
    return min(h), max(h) - min(h)


def main():
    kit = Set("landmark_the_three_wells")
    t = Renamed(kit)
    market.hearth_parts(t)
    t.mesh("SW_LANTERN_GLOW", market.lantern_glow(), solid=False, anim="Flicker", effect="Lamp", emit=(0, 0, 0))
    kit.mesh("TW_GREAT_JAR", lying(great_jar(MOUTH)))
    kit.mesh("TW_GREAT_JAR_BROKEN", lying(great_jar(MOUTH, True)))
    kit.mesh("TW_WELL_WATER", surface(), solid=False, effect="Water", emit=(0, 0, 0))
    kit.mesh("TW_FOAM", foam(), solid=False, anim="Float", effect="Mist", emit=(0, 0.5, 0))
    kit.mesh("TW_SHADE_CLOTH", cloth(), solid=False, anim="Sway")
    for name, h, seed in (("A", 152, 2), ("B", 108, 5), ("C", 78, 8)):
        market.host(t, f"TW_PILLAR_{name}", pillar(h, seed, broken=name == "C"), seat="free")
    for name, h in (("A", 152), ("B", 108)):
        kit.mesh(f"TW_WATER_{name}", pour(h), solid=False, effect="Fall", emit=(34, 6.4, 0))
    market.host(t, "TW_WELL_WET", well(True), seat="plot")
    market.host(t, "TW_WELL_DRY", well(False), seat="plot")
    market.host(t, "TW_SHADE", shade(), seat="plot")
    market.host(t, "TW_HEARTH", market.hearth(), seat="free")
    for name, h, seed in (("A", 40, 3), ("B", 29, 7)):
        trunk, crown = market.palm(h, seed)
        kit.mesh(f"TW_PALM_{name}_CROWN", crown, solid=False, anim="Foliage")
        kit.mesh(f"TW_PALM_{name}", trunk, seat="free")
        kit.fit(f"TW_PALM_{name}", f"TW_PALM_{name}_CROWN")
    kit.mesh("TW_JAR_A", buried(1, 5.4), seat="free")
    kit.mesh("TW_JAR_B", buried(3, 3.6), seat="free")
    kit.mesh("TW_OASIS", oasis(2), solid=False, anim="Foliage")
    kit.mesh("TW_SCRUB", market.scrub(4), solid=False, anim="Foliage")
    kit.mesh("TW_RUBBLE", market.rubble(3), seat="free")
    kit.mesh("TW_DRIFT", market.drift(1, 13, 5.5, 2.1), seat="free")
    # Pillars stand round the hollow and lean their jars inwards, so the middle stays clear.
    r = np.random.default_rng(1)
    for name, x, z in (("A", -72, -6), ("B", 2, 78), ("C", 6, -72)):
        yaw = math.degrees(math.atan2(z, -x))
        p = turn((34, 0, 0), yaw)
        wx, wz = X + x + p[0], Z + z + p[2]
        wy = kit.place("TW_WELL_DRY" if name == "C" else "TW_WELL_WET", wx, wz, yaw)[1]
        ring = [ground(X + x + math.cos(a) * 14, Z + z + math.sin(a) * 14) for a in np.arange(8) * math.pi / 4]
        print("PILLAR", name, "ground", [round(h - wy, 1) for h in ring])
        kit.place(f"TW_PILLAR_{name}", X + x, Z + z, yaw, y=wy)
        if name != "C":
            kit.place(f"TW_WATER_{name}", X + x, Z + z, yaw, y=wy)
        for k in range(9):  # what gathers round a well: green by water, scrub and sand by the dry one
            a = k * 0.7 + r.uniform(-0.2, 0.2)
            u, w = wx + math.cos(a) * 18.4, wz + math.sin(a) * 18.4
            if math.hypot(u - X - x, w - Z - z) > 17:
                kit.place("TW_RUBBLE" if k % 4 == 3 else "TW_SCRUB" if name == "C" else "TW_OASIS", u, w, r.uniform(0, 360), scale=round(r.uniform(0.8, 1.3), 2), sink=0.1)
        for k in range(3):  # sand against the pillar's outer side
            b = yaw + 180 + (k - 1) * 48
            q = turn((16.2, 0, 0), b)
            kit.place("TW_DRIFT", X + x + q[0], Z + z + q[2], b + 90, scale=round(r.uniform(1.1, 1.5), 2), sink=0.2)
    # Palms, shade and jars stand on the flattest ground near where they belong (measured on the land before any plot).
    for name, x, z, yaw, scale in (("A", -52, 46, 0, 1.1), ("B", -65, 63, 80, 1), ("A", -35, -56, 200, 1), ("B", -52, -75, 30, 1.1), ("A", 64, 68, 120, 0.9), ("B", 47, 86, 10, 1), ("A", 52, -62, 300, 0.95)):
        kit.place(f"TW_PALM_{name}", X + x, Z + z, yaw, y=low(X + x, Z + z, 2.4)[0], scale=scale, sink=0.2)
    rest = X + 48, Z + 12
    kit.place("TW_SHADE", *rest, 262)
    kit.place("TW_HEARTH", X + 22, Z + 17, 20, sink=0.1)
    for k, (x, z, yaw) in enumerate(((96, -30, 0), (102, 36, 140), (90, -60, 60), (126, 0, 200), (150, -24, 20), (174, -6, 90), (198, -48, 300), (96, 6, 30), (336, 6, 170))):
        size = (1, 1.3, 0.8)[k % 3]
        y, fall = low(X + x, Z + z, 6 * size)
        kit.place(f"TW_JAR_{'B' if k % 3 == 1 else 'A'}", X + x, Z + z, yaw, y=y + fall * 0.45, sink=1.0, scale=size)
    floor = ground(X, Z)
    kit.view("far", (X - 1453, ground(X - 1453, Z + 253) + 9, Z + 253), (X, floor + 20, Z))
    kit.view("near", (X + 150, ground(X + 150, Z - 2) + 8, Z - 2), (X, floor + 66, Z))
    kit.view("side", (X + 62, floor + 9, Z - 14), (X - 60, floor + 74, Z + 6))
    kit.view("close", (X - 14, floor + 17, Z - 24), (X - 38, floor + 5, Z - 3))
    kit.view("jar", (X - 6, floor + 120, Z + 30), (X - 66, floor + 160, Z - 6))
    kit.view("dry", (X + 34, floor + 15, Z - 20), (X + 8, floor + 5, Z - 44))
    kit.view("rest", (rest[0] - 30, ground(rest[0] - 30, rest[1] - 18) + 5.5, rest[1] - 18), (rest[0], ground(*rest) + 5, rest[1]))
    kit.view("trail", (X + 214, ground(X + 214, Z - 50) + 6, Z - 50), (X + 120, ground(X + 120, Z) + 6, Z))
    kit.view("foot", (X - 40, floor + 7, Z + 34), (X - 74, floor + 3, Z - 4))
    kit.view("below", (X - 150, ground(X - 150, Z + 40) + 8, Z + 40), (X - 60, floor + 20, Z))
    kit.free("TW_WATER_A", "TW_WATER_B")
    kit.finish()


if __name__ == "__main__":
    main()
