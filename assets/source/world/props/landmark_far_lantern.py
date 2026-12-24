"""Far Lantern, Azure Coast: a banded lighthouse whose head is one enormous hand lantern, ring handle and all.

The lens (FL_LENS) turns about the tower's axis round a light that stays still (FL_LIGHT_GLOW). The keeper's house, a flag, a
lookout and fishing boats in the bays below keep it company. Port and the smaller loose parts come from town_tideharbor.py; they
are given this set's own names. Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import town_tideharbor as town  # noqa: E402
from prop_tools import Set, ground, turn  # noqa: E402
from town_tideharbor import PARTS, Port, add  # noqa: E402

X, Z, TOP = -3648, 4192, 110  # middle of the headland; TOP is the height of the gallery floor
WHITE, WHITE2, WHITE3, CORAL, CORAL2, CORAL3 = 0xCFC4A8, 0xC5B99C, 0xD6CCB4, 0xBE6148, 0xB05640, 0xC76D52
TEAL, TEAL2, TEAL3, BRASS, BRASS2, BRASS3 = 0x2A8C96, 0x237782, 0x3FA6AC, 0xD49C44, 0xBC8538, 0x9A6A2E
FLAME, FLAME2, FLAME3, GLASS, GLASS2, BULL = 0xFFD36B, 0xFFB84A, 0xFFE39A, 0xD2C58E, 0xB3BE98, 0xF0C25E
STONES, SHELL, STONE_DARK, WOOD, WOOD2, WOOD3, ROPE, DARK = town.STONES, town.SHELL, town.STONE_DARK, town.WOOD, town.WOOD_PALE, town.WOOD_DARK, town.ROPE, town.DARK
SIDES = 24


def out(angle, r, y=0.0):
    a = math.radians(angle)
    return np.array((math.sin(a) * r, y, math.cos(a) * r))


def width(y):
    return 21.5 - 8.5 * (y / TOP) ** 0.8


def tower():
    """The stripes climb: each is a band of faces that rises one full stripe pair per turn."""
    s, n, pitch, foot = Port(), SIDES, 52.0, 12.0
    verts, faces, cols, index, r = [], [], [], {}, np.random.default_rng(5)

    def point(k, y):
        y = max(foot, min(TOP, y))
        key = (k % n, round(y, 3))
        if key not in index:
            index[key] = len(verts)
            a = 2 * math.pi * key[0] / n
            verts.append((math.cos(a) * width(y), y, math.sin(a) * width(y)))
        return index[key]
    step = pitch / 8
    for band in range(-10, 30):
        for k in range(n):
            y0, y1 = band * step + pitch * k / n, band * step + pitch * (k + 1) / n
            quad = []
            for i in (point(k, y0), point(k, y0 + step), point(k + 1, y1 + step), point(k + 1, y1)):
                if i not in quad:
                    quad.append(i)
            if len(quad) > 2:
                tone = ((CORAL, CORAL2, CORAL3) if band % 8 < 4 else (WHITE, WHITE2, WHITE3))[int(r.integers(3))]
                for j in range(1, len(quad) - 1):
                    faces.append((quad[0], quad[j], quad[j + 1]))
                    cols.append(tone)
    for y, flip in ((foot, False), (TOP, True)):
        rim = [point(k, y) for k in range(n)]
        faces.append(tuple(reversed(rim)) if flip else tuple(rim))
        cols.append(WHITE2)
    super(Port, s).poly(verts, faces, cols)
    # Stones showing through the limewash, in short broken courses
    for _ in range(20):
        a, y = r.uniform(0, 360), r.uniform(16, 100)
        if abs((a + 60) % 360) < 25 and y < 34:
            continue
        for row in range(int(r.integers(2, 5))):
            for j in range(int(r.integers(2, 5))):
                b = a + (j + 0.5 * (row % 2)) * 7
                with s.at(yaw=b):
                    s.box((0, y + row * 1.5, width(y + row * 1.5) - 0.42), (2.0, 1.35, 1.0), (STONES[0], STONES[1], STONES[2], SHELL)[int(r.integers(4))])
    # Footing: a terrace of rough blocks, a battered drum, a brass-bound string course
    s.lathe([(30, -5), (29.4, 4.6), (25.2, 4.9), (24, 12), (25.5, 12.4), (25.5, 14.2), (15, 14.5)], (STONE_DARK, STONES[0], STONES[1], BRASS2, BRASS, BRASS2), SIDES)
    for y, h, rad, m in ((-0.8, 2, 30.2, 34), (1.3, 1.8, 29.9, 36), (3.2, 1.5, 29.6, 34), (5, 2.2, 25.3, 30), (7.3, 2.1, 24.9, 28), (9.5, 2, 24.5, 26)):
        for k in range(m):
            with s.at(yaw=360 * (k + 0.5 * (int(y * 2) % 2)) / m + r.uniform(-0.8, 0.8)):
                s.box((0, y + h / 2, rad - 0.7), (2 * math.pi * rad / m - 0.2, h - 0.14, 1.5 + r.uniform(0, 0.5)), STONES[int(r.integers(4))])
    # Door at the head of a curved stair, windows that climb with the stripe
    a = 238
    with s.at(yaw=a):
        with s.at(0, 4.9, 25.6):
            s.box((0, 5.6, -1.4), (11, 13, 4), STONES[1]).box((0, 12.4, -1), (13, 1.6, 5.6), BRASS2).box((0, 13.6, -1), (11, 1, 4.6), TEAL2)
            s.arch(7, 7.6, 3, 1.3, 1.1, SHELL, fill=DARK, n=6)
            s.door("TEAL", BRASS3, step=STONES[2])
        with s.at(0, 1, 31):
            s.box((0, 0, 0.4), (11, 8.2, 6), STONES[0]).box((0, 4.1, 0.4), (11.6, 0.5, 6.6), STONES[2])
        for e in (-1, 1):
            town.bracket_lamp(s, e * 4.6, 13.2, 26, 2.2)
    for k in range(9):
        b = a - 11 - 7.6 * k
        with s.at(yaw=b):
            top = 4.4 - 0.52 * (k + 1)
            s.box((0, top / 2 - 2, 31.6), (4.6, top + 4, 5.4), STONES[k % 4]).box((0, top + 0.1, 31.8), (4.4, 0.45, 5.9), STONES[(k + 2) % 4])
            if k % 2 == 0:
                s.lathe([(0.5, 0), (0.35, 0.6), (0.35, 4.2), (0.6, 4.4), (0.2, 5)], BRASS3, 8, (0, top, 33.9))
        if k % 2 == 0 and k < 8:
            s.rope(out(b, 33.9, top + 3.9), out(b - 15.2, 33.9, top + 2.86), 0.5, 0.36, 4)
    for k in range(6):
        b, y = a + 52 + 60 * k, 33 + 14.2 * k
        with s.at(yaw=b), s.at(0, y, width(y) - 0.15):
            s.box((0, 0, -0.5), (6.2, 8.4, 1.5), STONES[1]).window(3.2, 5.4, SHELL, k % 2 == 0, TEAL if k < 2 else None)
            s.hull([(e * x, h, z) for e in (-1, 1) for x, h, z in ((3.4, 4.2, 1.2), (3.4, 4.2, -1), (0.4, 5.9, 0.9), (0.4, 5.9, -1))], BRASS2)
    return s


def lantern():
    """Gallery, eight brass ribs, the vented cap and the carrying ring. The lens and light are hung inside."""
    s = Port()
    s.lathe([(width(TOP - 9) + 0.2, TOP - 9), (15.5, TOP - 7), (24, TOP - 1), (25.6, TOP - 0.8), (25.6, TOP + 1.4), (20, TOP + 1.6), (19.6, TOP + 5.5), (17, TOP + 7), (9, TOP + 7.2)], (BRASS3, WHITE2, BRASS2, BRASS, WHITE2, TEAL2, BRASS2, WHITE2), SIDES)
    for k in range(SIDES):  # corbels, deck boards, balusters
        with s.at(yaw=360 * k / SIDES):
            s.hull([(e, TOP + y, z) for e in (-0.6, 0.6) for y, z in ((-1, 24.2), (-1.8, 24.2), (-6.4, 15.4), (-3.6, 15.4))], (CORAL, CORAL2)[k % 2])
            s.hull([(e * z * 0.124, TOP + y, z) for e in (-1, 1) for z in (19.7, 25.2) for y in (1.3, 1.9)], town.DECK[k % 3])
            s.lathe([(0.4, 1.6), (0.5, 2.6), (0.24, 3.4), (0.32, 7.6)], BRASS3 if k % 3 else BRASS2, 6, (0, TOP, 24.6))
            if k % 3 == 0:
                s.lathe([(0.7, 7.4), (0.7, 8.2), (0.2, 9)], BRASS, 8, (0, TOP, 24.6))
            s.box((0, TOP + 3.8, 19.7), (4.6, 2.6, 0.7), (TEAL, TEAL2, TEAL3)[k % 3])
    s.ring((0, TOP + 7.7, 0), 24.6, 0.75, BRASS2, SIDES).ring((0, TOP + 4.6, 0), 24.6, 0.4, BRASS3, SIDES)
    for k in range(8):  # ribs with their clasps
        with s.at(yaw=45 * k):
            path = [(18.8, 5), (21.6, 10), (22.8, 18), (22.8, 31), (21.6, 39), (18.6, 45)]
            for (q, y), (v, w) in zip(path, path[1:]):
                s.hull([(e * 1.0, TOP + h + (0.15 if h == y else -0.15), z + g) for h, z in ((y, q), (w, v)) for g in (-0.9, 0.9) for e in (-1, 1)], BRASS if k % 2 else BRASS2)
            for y, q in ((10, 21.6), (24.5, 22.9), (39, 21.6)):
                s.box((0, TOP + y, q + 0.1), (3, 1.7, 2.6), BRASS3).lathe([(0.45, -0.3), (0.45, 0.3), (0.1, 0.5)], BRASS, 6, (0, TOP + y + 0.8, q + 0.7))
    for y, q in ((10, 21.4), (24.5, 22.7), (39, 21.4)):
        s.ring((0, TOP + y, 0), q, 0.8, BRASS3, SIDES)
    cap = ((17, 44), (27, 42), (28, 43), (28, 44.5), (24, 49), (16, 55), (11.5, 57), (9.5, 57.4), (9.5, 62.6), (11.5, 63), (16, 63.5), (16, 66), (13, 68.6), (9, 71), (3, 73))
    s.lathe([(q, TOP + y) for q, y in cap], (WHITE2, BRASS2, BRASS, TEAL, TEAL2, TEAL, BRASS3, DARK, BRASS3, BRASS2, BRASS, TEAL3, TEAL, TEAL3), SIDES)
    for k in range(12):  # seams of the cap, bars of the vent
        with s.at(yaw=30 * k):
            for (q, y), (v, w) in zip(cap[3:6], cap[4:7]):
                s.beam((0, TOP + y + 0.1, q), (0, TOP + w + 0.1, v), 0.8, BRASS3)
            s.beam((0, TOP + 57, 11), (0, TOP + 63.2, 11), 0.9, BRASS2)
            s.beam((0, TOP + 66, 15.8), (0, TOP + 71, 9), 0.6, BRASS3)
    n, c = 28, TOP + 88  # ring handle, wrapped where a hand would take it
    s.ring((0, c, 0), 14.5, 3.4, BRASS, n, "z", wide=3.4).ring((0, c, 0), 14.5, 4.3, BRASS3, 9, "z", (62, 118), wide=4.3)
    for k in range(6):
        t = math.radians(65 + 10 * k)
        s.ring((math.cos(t) * 14.5, c + math.sin(t) * 14.5, 0), 2.35, 0.6, ROPE, 10, "x", wide=0.8)
    s.box((0, TOP + 73, 0), (8, 4, 6.4), BRASS3).lathe([(2.2, 0), (2.2, 9)], BRASS2, 12, (0, TOP + 69.6, 0))
    for e in (-1, 1):
        s.box((e * 3.4, TOP + 75, 0), (1.4, 5, 5), BRASS2)
    # Works: a pedestal, the turntable's bearing, the oil tank
    s.lathe([(9, 7), (6, 8), (5, 9.4), (6.5, 9.8)], (BRASS3, TEAL2, BRASS2), 16, (0, TOP, 0))
    s.loose("FL_LIGHT_GLOW", (0, TOP + 10, 0)).loose("FL_LENS", (0, TOP + 9, 0)).loose("FL_VENT_GLOW", (0, TOP + 60, 0))
    # Gulls, each on its own circle and height, nose along it
    for k, (q, y, a) in enumerate(((44, -22, 25), (50, 6, 95), (56, 30, 150), (62, -10, 200), (68, 50, 255), (74, 18, 310), (80, 66, 350))):
        x, z = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
        s.loose("TH_GULL", (x, TOP + y, z), math.degrees(math.atan2(x, z)), 1.5)
    return s


def lens():
    """Eight-sided cage of glass louvres and bull's-eyes that turns about the axis through its origin."""
    s, high = Port(), 33.0
    s.lathe([(15.4, 0), (15.8, 0.4), (15.8, 1.4), (12.6, 1.6), (12.4, 0)], (BRASS3, BRASS, BRASS2, BRASS3), SIDES)
    for y, q in ((11.4, 15.3), (21.6, 15.3), (high, 14.2)):
        s.ring((0, y, 0), q - 0.3, 0.9, BRASS2, 8)
    apothem = 14.3 * math.cos(math.pi / 8)
    for k in range(8):
        with s.at(yaw=45 * k):
            s.beam((14.6 * math.sin(math.pi / 8), 1.2, 14.6 * math.cos(math.pi / 8)), (14.6 * math.sin(math.pi / 8), high, 14.6 * math.cos(math.pi / 8)), 1.0, BRASS)
            for y0, y1, m in ((1.8, 10.8, 4), (22.2, high - 0.6, 5)):  # louvres, tilted toward the middle
                for j in range(m):
                    y, up = y0 + (j + 0.5) * (y1 - y0) / m, 1 if y0 > 20 else -1
                    s.hull([(e * 5.1, y + g, apothem + h) for e in (-1, 1) for g, h in ((-0.55, 0.5 * up), (0.55, -0.5 * up), (0.1, 1.25))], (GLASS, GLASS2)[(j + k) % 2])
            c = (0, 16.5, apothem + 0.1)
            if k % 2:  # bull's-eye, stepped like a real one
                for q, z, tone in ((4.5, 0.5, GLASS2), (3.5, 0.95, GLASS), (2.4, 1.5, BULL)):
                    s.hull([(c[0] + math.cos(t) * v, c[1] + math.sin(t) * v, c[2] + h) for t in np.arange(14) * math.pi / 7 for v, h in ((q, -0.3), (q * 0.86, z))], tone)
            else:
                for j in range(4):
                    s.box((0, 12.9 + j * 2.4, c[2] + 0.1), (10.2, 0.9, 1), (GLASS2, GLASS)[j % 2])
    s.lathe([(14.8, high), (15, high + 0.8), (8, high + 2.4), (2, high + 3)], (BRASS2, BRASS3, BRASS2), 16)
    return s


def light():
    """The great flame, standing on its origin."""
    s = Port()
    s.lathe([(6, 0), (9.8, 4), (11, 11), (10.4, 19), (7.4, 26), (2.8, 31)], (FLAME2, FLAME, FLAME3, FLAME, FLAME2), 14, twist=0.12)
    return s


def vents():
    s = Port()
    for k in range(12):
        with s.at(yaw=30 * k + 15):
            s.box((0, 0, 9.9), (3, 4.2, 0.9), FLAME2)
    return s


def cottage():
    """The old keeper's house: whitewash, a teal roof held down by nets and stones, a coral door."""
    s, w, d = Port(), 34, 20
    s.base(w, d)
    s.box((0, 6.6, 0), (w, 11.4, d), WHITE, top=0.985).quoins(w, 10.4, d, 1.7)
    s.roof(w, d, 11.4, (TEAL, TEAL2, 0x317F88, TEAL3), WHITE2, SHELL, over=1.8, ends=1.6, courses=6, size=3, y=12.2)
    slope = 11.4 / (d / 2)
    for e in (-1, 1):  # net over the tiles, weighted along the eave
        s.net(lambda u, v: ((u - 0.5) * 33, 24.6 - slope * v * 11.6 - 0.15 * math.sin(u * 19), e * (0.2 + v * 11.6)), 9, 4, 0.2)  # noqa: B023
        for k in range(8):
            x = -14.4 + 4.1 * k
            s.beam((x, 11.2, e * 12), (x, 9.7, e * 12.3), 0.18, ROPE, 3).rock((x, 9.1, e * 12.3), (1.5, 1.3, 1.3), STONES[k % 4], 60 + k, 10)
    s.chimney(-13, -2, 15, 29, 4.2, 2).chimney(13.4, 3, 15, 28, 3.6)
    with s.at(-3, 1.8, d / 2):
        s.door("CORAL", SHELL, step=STONES[0])
    town.bracket_lamp(s, 1.6, 8.4, d / 2, 1.8)
    for k, (x, back) in enumerate(((10, 0), (-11.6, 0), (9, 1), (-9, 1), (0, 1))):
        with s.at(yaw=180 * back), s.at(x, 7, d / 2):
            s.window(4.2, 4.2, SHELL, k in (0, 3), TEAL)
            if not back:
                with s.at(0, -3.5):
                    s.flowers(5.4, (CORAL, BRASS, 0xC48A93), 21 + k)
    for a in (90, 270):
        with s.at(yaw=a), s.at(0, 7, w / 2):
            s.window(3.6, 4, SHELL, a == 90, TEAL)
    for x, a in ((0, 0), (0, 180)):
        with s.at(0, 0, d / 2 * (1 if not a else -1), a):
            s.worn(((-15, 9.6), (5, 3.2), (4.4, 10.2)), STONES[:2], 9 + a)
    with s.at(-9.6 + 14.8, 0, d / 2 + 2.4):  # bench under the window
        s.add(town.bench(), s.frame[0], 0)
    s.barrel((15.4, -0.1, d / 2 + 2.6), 1.5, 3.9, WOOD2, DARK).coil(-7.6, -0.1, d / 2 + 2.8, 1.4)
    return s.loose("TH_GULL_PERCHED", (4, 25.1, 0), 40)


def boat():
    """Skiff turned over on trestles, with pots, floats and a coil beside it."""
    s = Port()
    s.clinker(24, 9, 4.6, (WHITE, CORAL, CORAL2, WHITE2), WOOD2, strakes=6, rows=11, thick=0.45, lap=0.15, rail=WOOD, flip=True, at=(0, 3.2, 0))
    for x in (-6, 6):
        s.box((x, 2.7, 0), (1, 1, 9.4), WOOD3)
        for e in (-1, 1):
            s.beam((x - 1.4, -1.2, e * 3.9), (x, 2.8, e * 3.6), 0.7, WOOD).beam((x + 1.4, -1.2, e * 3.9), (x, 2.8, e * 3.6), 0.7, WOOD).box((x, 1, e * 3.8), (2, 0.4, 0.5), WOOD3)
    s.add(town.pots(), (3.4, 0, -10.4), 0)
    return s.crate((-7, -0.1, -8.6), 3, WOOD2, WOOD, 20, ROPE)


def lamp_post():
    """Trail light: the great lantern in small, hung at eye level."""
    s = Port()
    for k in range(5):
        a = k * 1.26
        s.rock((math.cos(a) * 1.3, 0.1, math.sin(a) * 1.3), (1.9, 1.7, 1.7), STONES[k % 4], k, 12)
    s.hull([(x, y, z) for x, y, h in ((0, -2, 0.62), (-0.15, 13.4, 0.42)) for z in (-h, h) for x in (x - h, x + h)], WOOD3)
    s.beam((-1.2, 12.4, 0), (4.9, 12.7, 0), 0.75, WOOD3).beam((0, 9, 0), (3, 12.4, 0), 0.55, WOOD).box((0, 13.6, 0), (1.5, 0.4, 1.5), WOOD)
    for y in (10.8, 12):
        s.lathe([(0.62, y - 0.2), (0.78, y), (0.62, y + 0.2)], ROPE, 8)
    s.ring((3.8, 12.2, 0), 0.4, 0.18, DARK, 8, "z")
    return s.loose("TH_LANTERN", (3.8, 12, 0), scale=1.5)


def lookout():
    """Telescope on a stone round at the cliff, with a bench facing the channel."""
    s, r = Port(), np.random.default_rng(8)
    s.lathe([(12, -4), (11.7, 1), (4, 1.2)], (STONE_DARK, STONES[1]), 20)
    s.add(town.paving(11.2, STONES[:3], STONE_DARK, 3, stone=3.8, gaps=0.2, flat=0.4), (0, 1.0, 0))
    for k in range(22):  # kerb
        with s.at(yaw=360 * k / 22 + r.uniform(-1, 1)):
            s.box((0, 0.3, 11.5), (3.1, 2.1, 1.7 + r.uniform(0, 0.5)), STONES[int(r.integers(4))])
    for k in range(11):  # low wall on the sea side (-Z)
        with s.at(yaw=180 - 70 + 14 * k + r.uniform(-1, 1)):
            for j in range(2):
                s.box((r.uniform(-0.3, 0.3) + j * 0.5, 2 + j * 1.5, 10.5), (2.5, 1.45, 1.8 - 0.2 * j), STONES[int(r.integers(4))])
            if k % 2 == 0:
                s.box((0, 4.4, 10.5), (2.9, 0.6, 2.1), SHELL)
    for k in range(3):
        p, q = out(k * 120, 2.2, 1.3), out(k * 120, 0.25, 5)
        s.beam(p, q, 0.5, WOOD3, 6)
    s.lathe([(0.5, 4.8), (0.7, 5.2), (0.3, 5.8)], BRASS3, 10).loose("FL_LOOKOUT_SCOPE", (0, 5.8, 0))
    s.add(town.bench(), (0, 1.3, 7.4), 180)
    with s.at(-5.6, 1.2, -5):  # brass chart on a stone
        s.box((0, 1.4, 0), (2.4, 2.8, 2), STONES[2]).box((0, 3, 0), (3, 0.35, 2.6), BRASS2, pitch=14)
    return s


def scope():
    """Brass telescope pointing along -Z, swivel at the origin."""
    s = Port()
    tube = lambda a, b, r0, r1, c: s.hull([(math.cos(t) * q, a[1] + (math.sin(t) * q), a[2]) if i == 0 else (math.cos(t) * q, b[1] + math.sin(t) * q, b[2]) for t in np.arange(12) * math.pi / 6 for i, q in ((0, r0), (1, r1))], c)  # noqa: E731
    at = lambda z: (0, 0.9 - z * 0.3, z)  # noqa: E731
    for a, b, r0, r1, c in ((3.2, 1.4, 0.4, 0.45, BRASS3), (1.5, -1.2, 0.56, 0.62, BRASS), (-1.1, -1.5, 0.78, 0.78, BRASS3), (-1.4, -4.2, 0.72, 0.8, BRASS2), (-4.1, -4.9, 0.98, 1.05, BRASS), (3.5, 3.1, 0.6, 0.6, DARK)):
        tube(at(a), at(b), r0, r1, c)
    return s.box((0, 0.3, 0), (0.9, 1.1, 0.7), BRASS3)


def dry_wall():
    """Ten studs of field wall, bedded deep enough for uneven ground."""
    s, r = Port(), np.random.default_rng(12)
    for row, (h, deep, n) in enumerate(((3.4, 2.2, 5), (1.2, 1.9, 6), (1.1, 1.6, 5))):
        y = (-2.4, 1.0, 2.1)[row]
        cut = (np.arange(n + 1) + np.r_[0, r.uniform(-0.25, 0.25, n - 1), 0]) / n * 10 - 5
        for a, b in zip(cut, cut[1:]):
            s.box(((a + b) / 2, y + h / 2, r.uniform(-0.12, 0.12)), (b - a - 0.08, h, deep + r.uniform(-0.2, 0.3)), STONES[int(r.integers(4))], yaw=r.uniform(-3, 3), top=0.94)
    for k in range(9):  # coping, set on edge
        s.box((-4.5 + k * 1.12, 3.75 + r.uniform(-0.1, 0.2), 0), (0.75, 1.5, 1.7), STONES[int(r.integers(4))], roll=8 + r.uniform(-5, 5))
    town.weeds(s, ((-3, 1.4), (2.2, 1.3), (0.4, -1.4)), 3)
    return s


def flagpole():
    s = Port()
    s.lathe([(1.9, -2.5), (1.7, 0.8), (0.9, 1)], (STONE_DARK, STONES[0]), 10).lathe([(0.55, 0.8), (0.42, 16), (0.25, 32)], WHITE, 10)
    s.lathe([(0.3, 31.8), (0.65, 32.3), (0.2, 33)], BRASS, 10).beam((-3, 22, 0), (3, 22, 0), 0.4, WHITE, 6)
    for e in (-1, 1):
        s.rope((e * 3, 22, 0), (0, 31.4, 0), 0, 0.16, 1).rope((e * 3, 22, 0), (e * 0.9, 2.4, 0), 0, 0.16, 1)
    return s.loose("FL_FLAG", (0.3, 28.6, 0))


PARTS.update(
    FL_LENS=(lens, dict(solid=False, anim="Spin")),
    FL_LIGHT_GLOW=(light, dict(solid=False, anim="Pulse", effect="Lamp", emit=(0, 15, 0))),
    FL_VENT_GLOW=(vents, dict(solid=False, anim="Pulse", effect="Glow", emit=(0, 0, 0))),
    FL_LOOKOUT_SCOPE=(scope, {}),
    FL_FLAG=(lambda: town.pennant(12, 6.4, (TEAL2, WHITE, CORAL), False), dict(solid=False, anim="Sway")),
)


def main():
    kit = Set("landmark_far_lantern")
    kit.names = {k: k.replace("TH_", "FL_") for k in PARTS} | {"TH_LANTERN": "FL_TRAIL_LANTERN", "TH_LANTERN_LIGHT_GLOW": "FL_TRAIL_LANTERN_LIGHT_GLOW"}
    add(kit, "FL_LANTERN", lantern())
    add(kit, "FL_TOWER", tower(), seat="plot", emit=(0, 60, 0))
    add(kit, "FL_COTTAGE", cottage(), seat="plot", emit=(4, 7, 13))
    add(kit, "FL_LOOKOUT", lookout(), seat="plot")
    for name, shape in (("BOAT", boat()), ("LAMP_POST", lamp_post()), ("FLAGPOLE", flagpole()), ("WASHING", town.drying_line()), ("DRY_WALL", dry_wall()),
                        ("RUBBLE", town.rubble()), ("DRIFT", town.drift())):
        add(kit, f"FL_{name}", shape)
    kit.mesh("FL_SMACK", town.smack(), anim="Moored")
    _, floor, _ = kit.place("FL_TOWER", X, Z)
    kit.place("FL_LANTERN", X, Z, 22, y=floor)
    cx, cz = X + 72, Z - 4
    kit.place("FL_COTTAGE", cx, cz, 270)
    kit.place("FL_BOAT", X - 24, Z + 62, 24)
    kit.place("FL_LOOKOUT", X + 40, Z + 78, 160, sink=0.7)
    kit.place("FL_FLAGPOLE", X + 48, Z + 34, 20)
    kit.place("FL_WASHING", X + 94, Z + 24, 70)
    for x, z, yaw in ((46, -30, 0), (57, -31.5, 8), (68, -33, 4), (79, -32, -8), (89, -28, -28), (96, -19.6, -58), (99, -9, -78), (99.6, 2, -92)):
        kit.place("FL_DRY_WALL", X + x, Z + z, yaw)
    for k, a in enumerate((20, 66, 105, 140, 192, 300, 335)):  # gathered at the foot of the tower and the house
        x, _, z = out(a, 31.2)
        kit.place(("FL_RUBBLE", "FL_DRIFT")[k % 2], X + x, Z + z, a, scale=1.3)
    for k, (u, w, side) in enumerate(((-14, -11.6, 180), (6, -11.6, 180), (18.6, 3, 90), (18.6, -8, 90), (-18.6, -4, 270), (-14.6, 11.6, 0))):
        p = turn((u, 0, w), 270)
        kit.place(("FL_RUBBLE", "FL_DRIFT")[k % 3 == 1], cx + p[0], cz + p[2], 270 + side)
    for k, (x, z, yaw) in enumerate(((-114, -330, 180), (-142, -262, 0), (-112, -194, 180), (-140, -128, 0), (-104, -84, 150), (-72, -40, 200), (-44, -70, 20))):
        kit.place("FL_LAMP_POST", X + x, Z + z, yaw, sink=0.2)
    for x, z, yaw in ((-905, 60, 35), (-985, -70, 160), (-960, 330, 80), (752, 690, 100)):  # afloat in the bays on either side
        assert ground(X + x, Z + z) < -8, (x, z)
        kit.place("FL_SMACK", X + x, Z + z, yaw, y=0)
    kit.view("far", (X + 1182, ground(X + 1182, Z - 835) + 9, Z - 835), (X, floor + 90, Z))
    kit.view("near", (X - 122, ground(X - 122, Z - 100) + 7, Z - 100), (X, floor + 78, Z))
    kit.view("side", (X - 66, ground(X - 66, Z + 104) + 8, Z + 104), (X + 6, floor + 90, Z))
    kit.view("close", (X - 52, floor + 7, Z - 42), (X, floor + 12, Z - 4))
    kit.view("head", (X - 62, floor + TOP + 20, Z - 40), (X, floor + TOP + 32, Z))
    kit.view("cottage", (X + 40, floor + 7, Z - 18), (cx, floor + 8, cz))
    kit.view("cottage_back", (X + 118, ground(X + 118, Z + 26) + 9, Z + 26), (cx, floor + 6, cz))
    kit.view("lookout", (X + 26, ground(X + 26, Z + 62) + 7, Z + 62), (X + 42, ground(X + 40, Z + 78) + 3, Z + 80))
    kit.view("boats", (X - 760, 36, Z + 90), (X - 950, 0, Z + 60))
    kit.view("trail", (X - 124, ground(X - 124, Z - 118) + 6, Z - 118), (X - 100, ground(X - 104, Z - 84) + 9, Z - 84))
    kit.free("FL_LANTERN", "FL_SMACK")
    kit.finish()


if __name__ == "__main__":
    main()
