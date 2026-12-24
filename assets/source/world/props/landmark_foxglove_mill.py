"""Foxglove Mill, Verdant Valley: a tower mill capped with a giant foxglove bloom, on its own hill above the trail.

The sails are their own mesh with the hub as origin and turn about the wind shaft (local Z); the fantail turns about its own.
Windows, doors, lanterns and wall-foot stones come from town_wayhaven.py. Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, ground, turn  # noqa: E402
from cover_tools import frond  # noqa: E402
from cover_verdant_valley import clump  # noqa: E402
from town_wayhaven import IRON, TURF, House, crate, dress, lamp_parts, lantern, leaf, sack, shade, shutter, wall_foot, wheel  # noqa: E402

X, Z, FACING, SIZE, HUB, REACH = -1728, 1408, -37, 1.15, 101, 43  # the hill's middle; the sails look over the trail and the Wayhaven road
STONE, STONE2, PLASTER, PLASTER2, WOOD, DARK = 0x9A9384, 0x857E70, 0xDCCAA2, 0xD2BF95, 0x7A5232, 0x54382A
LINEN, LINEN2, BLOOM, BLOOM2, PALE, LEAF, LEAF2 = 0xE2D1AC, 0xD2BE95, 0xB9528F, 0xA2447F, 0xDBA6C2, 0x5F8F3E, 0x4C7A38
THATCH, THATCH2, GOLD, GLASS = 0xC9A24E, 0xB48D40, 0xE6B24A, 0x4E6076


def ring(r, y, n, start=0.0, wave=0.0, lift=0.0):
    """Circle of n points; wave and lift move every other point out and up."""
    out = []
    for k in range(n):
        a, o = 2 * math.pi * (k + start) / n, k % 2
        out.append((math.cos(a) * (r + wave * o), y + lift * o, math.sin(a) * (r + wave * o)))
    return out


def loft(s, rings, color):
    """Closed skin through rings of equal length. color is one value or color(gap, side)."""
    n, pts = len(rings[0]), [p for r in rings for p in r]
    pick = color if callable(color) else lambda i, k: color
    faces, cols = [], []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, a + n, b + n), (a, b + n, b)]
            cols += [pick(i, k)] * 2
    last = (len(rings) - 1) * n
    faces += [tuple(range(n)), tuple(reversed(range(last, last + n)))]
    cols += [pick(0, 0), pick(len(rings) - 2, 0)]
    p = np.array(pts)
    size = sum(np.dot(p[f[0]], np.cross(p[f[k]], p[f[k + 1]])) for f in faces for k in range(1, len(f) - 1))
    return s.poly(pts, faces if size > 0 else [f[::-1] for f in faces], cols)


def out(angle, r, y=0.0):
    """Point at a compass angle: 0 is the front (-Z), 90 is +X. Boxes there take yaw=-angle."""
    a = math.radians(angle)
    return math.sin(a) * r, y, -math.cos(a) * r


def wall(y):
    """Tower radius (to the flats) at a height."""
    return 25 - 9 * y / 92


def mill():
    s = House()
    k, rng = 1 / math.cos(math.pi / 12), np.random.default_rng(4)
    loft(s, [ring(r * k, y, 12, 0.5) for y, r in ((-4, 27.6), (3, 27.4), (3, 26.4), (22, wall(22) + 0.8), (22, wall(22)), (92, 16))],
         lambda i, j: shade(STONE2, 0.86) if i < 4 else (PLASTER if j % 2 else PLASTER2))
    s.entry("FM_DOOR", out(-30, 26.9, 1.2), 7, 8.4, 210, STONE, True)
    s.box(out(-30, wall(28) - 0.3, 28.6), (7.6, 8.8, 1.8), DARK, yaw=30)
    s.entry("FM_STAGE_DOOR", out(-30, wall(28) + 0.5, 24.2), 5, 7.6, 210, WOOD)
    # The stone foot, course by course, each flat of the tower by itself.
    for j in range(12):
        a, r = 30 * j, Shape()
        for row in range(11):
            y = -0.2 + row * 2.12
            if y > 21.4:
                break
            face, x = (28.1 if y < 2 else 26.4 - (y - 3) * 0.115), -(27 - y * 0.12) * 0.268 - rng.uniform(0, 1.6)
            edge = (27 - y * 0.12) * 0.268
            while x < edge - 0.6:
                x0, x1 = max(x, -edge), min(x + rng.uniform(3, 6.2), edge)
                x = x1 + 1e-3 if x1 == edge else x1
                mid = np.array(out(a, face - 0.1, y)) + turn(((x0 + x1) / 2, 0, 0), -a)
                near = turn(mid - np.array(out(-30, 26.9)), -30)
                if x1 - x0 > 0.7 and not (abs(near[0]) < 5 + (x1 - x0) / 2 and y < 14 and j == 11) and rng.uniform() < 0.93:
                    r.box(mid, (x1 - x0 - 0.18, 1.94, 1.3 + rng.uniform(0, 0.5)), shade(STONE, rng.choice([0.84, 0.92, 1.0, 1.07])), yaw=-a)
        s.foot.add(r)
    for a, y in ((95, 47), (150, 66), (215, 38), (275, 58), (20, 80), (60, 33), (-60, 84)):  # plaster gone from the brick
        q = np.array(out(a, wall(y) - 0.12, y - 1))
        s.bare(q, 180 - a, int(a) % 97)
    for y in (22.2, 52, 76):
        loft(s, [ring((wall(y) + o) * k, y + h, 12, 0.5) for o, h in ((-1, 0), (0.9, 0), (0.9, 1.8), (-1, 1.8))], WOOD)
        for j in range(12 if y > 23 else 0):  # iron straps where the ring beams meet
            s.box(out(30 * j + 15, (wall(y) + 0.9) * k - 0.2, y + 0.9), (1.6, 2.2, 0.9), IRON, yaw=-30 * j - 15)
    # Reefing stage: single boards, brackets, a railing with balusters and a rope.
    n, p = 48, s.porch
    for j in range(n):
        a, b = 360 * (j + 0.012) / n, 360 * (j + 0.988) / n
        end = 36 + rng.uniform(-0.25, 0.25)
        p.hull([out(c, r, y) for c in (a, b) for r in (21, end) for y in (23.2, 24.2)], shade(0x93663E, rng.uniform(0.88, 1.08)))
    for j in range(12):
        a = 30 * j + 15
        p.beam(out(a, 25.4, 11), out(a, 34, 23.2), 1.6, WOOD).beam(out(a, 22, 22.7), out(a, 35.6, 22.7), 1.1, DARK).box(out(a, 25.6, 11), (2.4, 2.4, 1.6), STONE, yaw=-a)
        p.beam(out(a, 35, 24), out(a, 35, 30), 1.1, DARK).box(out(a, 35, 30.2), (1.5, 0.5, 1.5), WOOD, yaw=-a)
        p.beam(out(a, 35, 29.2), out(a + 30, 35, 29.2), 0.8, WOOD).beam(out(a, 35, 25.4), out(a + 30, 35, 25.4), 0.5, WOOD)
        for e in range(1, 6):
            m = (np.array(out(a, 35)) * (6 - e) + np.array(out(a + 30, 35)) * e) / 6
            p.beam(m + (0, 25.4, 0), m + (0, 29.2, 0), 0.4, shade(WOOD, 1.2))
    for j in range(2):  # worn steps up to the door
        for d in (-1, 1):
            s.box(np.array(out(-30, 28.9 + j * 2.5, -0.5 - j * 0.62)) + turn((d * (3 + j * 0.4), 0, 0), 30), (6.0 + j * 0.8, 3.2, 3.2), shade(STONE, 1.06 - j * 0.05 + d * 0.03), yaw=30 + rng.uniform(-1.5, 1.5), top=0.96)
    for a, y, lit in ((30, 40, 1), (-30, 62, 1), (90, 62, 0), (150, 40, 1), (-120, 40, 0), (-90, 66, 1), (180, 62, 0), (30, 64, 0), (0, 40, 0), (-150, 60, 1)):
        s.box(out(a, wall(y) - 0.25, y), (5.4, 7.6, 1.4), DARK, yaw=-a)
        s.win(out(a, wall(y) + 0.4, y), 3.8, 5.8, 180 - a, bool(lit), "FM_SHUTTER", (1, 2), arch=1.3)
    for d in (-1, 1):
        s.light(np.array(out(-30, 26.0, 10.4)) + turn((d * 5.9, 0, 0), 30), 210)
    s.settle(("FOOT_STONES", *np.array(out(-55, 28))[[0, 2]], 235, 1.2), ("FOOT_WEEDS", *np.array(out(-4, 28))[[0, 2]], 184, 1.2), ("FOOT_STONES", *np.array(out(32, 28))[[0, 2]], 148, 1.4), ("FOOT_WEEDS", *np.array(out(62, 28))[[0, 2]], 118, 1.3),
             ("FOOT_WEEDS", *np.array(out(150, 28))[[0, 2]], 30, 1.3), ("FOOT_STONES", *np.array(out(178, 28))[[0, 2]], 2, 1.2), ("FOOT_WEEDS", *np.array(out(212, 28))[[0, 2]], -32, 1.2), ("FOOT_STONES", *np.array(out(240, 28))[[0, 2]], -60, 1.3), ("FOOT_WEEDS", *np.array(out(270, 28))[[0, 2]], -90, 1.1))
    # Wind shaft, and the frame of the fantail that keeps the cap to the wind.
    s.box((0, HUB, -25), (10, 10, 10), WOOD)
    for x in (-1, 1):
        for y in (-1, 1):
            s.box((x * 4.4, HUB + y * 4.4, -25.2), (1.7, 1.7, 10.6), DARK)
    s.cylinder((0, HUB, -31.4), 3.4, 1.4, IRON, 12, pitch=90).beam((0, HUB, -20), (0, HUB, 3.5 - REACH), 4, DARK, 12).cylinder((0, HUB, -35.6), 2.6, 0.8, IRON, 12, pitch=90)
    for d in (-1, 1):
        s.beam((d * 5, 100, 22), (d * 2.5, 103, 40), 1.4, WOOD).beam((d * 4, 94, 22), (d * 2.9, 102, 35), 0.9, DARK).box((d * 2.6, 103, 39.6), (1.1, 2.4, 2.4), IRON)
    s.beam((-3.4, 103, 39.5), (3.4, 103, 39.5), 1.2, IRON, 8)
    s.part("FM_SAILS", (0, HUB, -REACH)).part("FM_FANTAIL", (0, 103, 39.5), 90).part("FM_CAP", (0, 0, 0))
    return s


def fantail():
    s = Shape().cylinder((0, 0, -0.9), 1.3, 1.8, DARK, 10, pitch=90)
    for j in range(8):
        t = math.radians(45 * j + 12)
        u, v = np.array((math.cos(t), math.sin(t), 0)), np.array((-math.sin(t) * 0.86, math.cos(t) * 0.86, 0.5))
        s.beam(u, u * 10.6, 0.4, WOOD)
        s.hull([u * r + v * w + np.array((0, 0, d)) for r, w0 in ((3, 0.7), (10.5, 2.3)) for w in (-w0, w0) for d in (-0.16, 0.16)], (LINEN, PALE)[j % 2])
        s.beam(u * 10.3 - v * 2.3, u * 10.3 + v * 2.3, 0.4, WOOD)
    return s


def cap():
    s = Shape()
    # The bloom: a hanging foxglove bell, scalloped lip, calyx and curled stem.
    bell = [(15, 91, 0, 0), (24, 88, 0, 0), (34, 80, -4, 4), (35, 81.5, -4, 4), (28.5, 90, -1, 0), (26, 99, -0.9, 0), (24, 108, -0.8, 0), (18, 118, -0.5, 0), (9, 124, 0, 0)]
    loft(s, [ring(r, y, 24, 0.5, w, l) for r, y, w, l in bell], lambda i, j: PALE if i in (0, 1, 2) else (BLOOM if (j // 2 + (i > 5)) % 2 else BLOOM2))
    for j in range(6):
        a = 60 * j
        base, tip = np.array(out(a, 4, 126)), np.array(out(a, 26.5, 110))
        side = turn((5.2, 0, 0), -a)
        mid = np.array(out(a, 19, 121))
        s.hull([base, mid + side, mid - side, tip, mid + (0, 1.2, 0), base + (0, 2, 0)], LEAF if j % 2 else LEAF2)
    stem = [(0, 121, 0, 5), (0, 129, 1, 3.2), (0, 136, 4, 2.6), (0, 141, 9, 2.1), (0, 142, 15, 1.6), (0, 139, 20, 1.2), (0, 134.5, 21, 0.9), (0, 132, 18, 0.6)]
    for p, q in zip(stem, stem[1:]):
        s.hull([(c[0] + math.cos(t) * c[3], c[1] + math.sin(t) * c[3] * (abs(d[2]) > abs(d[1])), c[2] + math.sin(t) * c[3] * (abs(d[1]) >= abs(d[2])))
                for c, d in ((p, (0, q[1] - p[1], q[2] - p[2])), (q, (0, q[1] - p[1], q[2] - p[2]))) for t in np.arange(6) * math.pi / 3], LEAF)
    for j in range(28):  # freckles inside the lip, as a foxglove has
        a, q = 137.5 * j, 25.2 + 4.4 * ((j * 0.618) % 1)
        s.cylinder(out(a, q, 87.3 - (q - 24) * 0.75), 1.0 - (j % 3) * 0.2, 1.2, 0x8A3A6B, 7)
    for a, y in ((25, 137), (200, 128)):  # two small leaves on the stem
        frond(s, (0, y, 3 if y > 130 else 0), a, 9, 3.6, 3, 2, LEAF, LEAF2, 2, 0.2)
    return s


def store():
    """Grain store against the lee side, thatched. Its front faces -Z."""
    s, rng = House(), np.random.default_rng(6)
    s.base(35, 22.6, 2.6, seed=14)
    s.box((0, 9, 0), (34, 13.6, 21.6), PLASTER2)
    for x in (-16.4, -5.5, 5.5, 16.4):
        for z in (-10.9, 10.9):
            s.box((x, 9.4, z), (1.6, 13.4, 1), WOOD)
    for z in (-10.9, 10.9):
        s.box((0, 15.4, z), (35, 1.4, 1.2), WOOD).box((0, 3.3, z), (35, 1, 1.1), WOOD)
        for x, d in ((-14.6, 1), (14.6, -1)) if z > 0 else ():
            s.beam((x, 3.8, z), (x + d * 6, 14.8, z), 0.9, WOOD)
    s.hull([(x, y, z) for x in (-16.8, 16.8) for y, z in ((15, -10.8), (15, 10.8), (18, -10.8), (18, 10.8), (30.6, 0))], PLASTER)
    for side in (-1, 1):
        for z in (-4.6, 4.6):
            s.box((side * 16.85, 18.4, z), (0.9, 7, 1), WOOD)
        s.box((side * 16.85, 21.6, 0), (0.9, 1, 11), WOOD)
        s.win((side * 16.9, 18.4, 0), 3.4, 3.6, side * 90, side < 0)
    # Thatch in combed layers with a ragged eave, and a cut ridge held by hazel rods.
    for d in (-1, 1):
        for row in range(5):
            x = -19.4
            while x < 19.2:
                w = min(rng.uniform(2.2, 3.8), 19.6 - x)
                lo, hi = row / 5 * 19.4 - rng.uniform(0, 0.8), (row + 1.12) / 5 * 19.4
                o, tone = rng.uniform(0, 0.35), shade((THATCH, THATCH2)[row % 2], rng.uniform(0.9, 1.05))
                s.hull([(x + e * w, 13.4 + t * 0.766 + q * 0.643, d * (15.2 - t * 0.643 + q * 0.766)) for e in (0, 1) for t, q in ((lo, -0.6), (lo, 1.9 + o), (hi, 0.9 + o), (hi, -0.6))], tone)
                x += w
        for k in range(12):
            x = -18 + k * 3.3
            s.beam((x, 28.0, d * 4.9), (x + 1.65, 30.0, d * 3.2), 0.3, WOOD).beam((x + 1.65, 30.0, d * 3.2), (x + 3.3, 28.0, d * 4.9), 0.3, WOOD)
    for k in range(13):
        s.hull([(-20 + k * 3.08 + e, y, z) for e in (0, 3.0) for y, z in ((32.6 + k % 2 * 0.25, 0), (31.4, -1.8), (31.4, 1.8), (27.9 - k % 2 * 0.6, -4.8 - k % 2 * 0.4), (27.9 - k % 2 * 0.6, 4.8 + k % 2 * 0.4))], shade(THATCH, (0.98, 0.9)[k % 2]))
    s.entry("FM_STORE_DOOR", (0, 1, -10.9), 7, 9.6, 180, WOOD)
    s.box((0, 0, -13.4), (10, 2.2, 3.6), STONE, top=0.96)
    for x in (-10.6, 10.6):
        s.win((x, 9, -10.8), 4, 4.2, 180, x > 0, "FM_SHUTTER")
    s.light((5.6, 9.4, -11.2), 180)
    s.settle(("FOOT_WEEDS", 9.6, -11.4, 180), ("FOOT_STONES", -16.6, -11.6, 210), ("LOG_PILE", 17.6, 1, 90), ("FOOT_WEEDS", 17.6, 8, 90), ("FOOT_STONES", 12, 11.4, 0), ("FOOT_WEEDS", 2, 11.4, 0, 1.2), ("FOOT_STONES", -8, 11.4, 0)).butt(-10.6, 11.4, 0)
    return s


def sails():
    s = Shape()
    s.beam((0, 0, 3), (0, 0, -3.4), 7, DARK, 8).beam((0, 0, -3.4), (0, 0, -5.6), 4, GOLD, 8)
    for arm in range(4):
        t = math.radians(90 * arm + 24)
        u, v = np.array((math.sin(t), math.cos(t), 0)), np.array((math.cos(t), -math.sin(t), 0))

        def at(r, w, d=0.0):  # along the arm, across it (the blade leans back as it goes), and towards the wind
            return u * r + v * w + np.array((0, 0, -d + w * 0.16))
        s.hull([at(0, w, d) for w in (-1.3, 1.3) for d in (-1.2, 1.2)] + [at(67, w, d) for w in (-0.7, 0.7) for d in (-0.7, 0.7)], WOOD)
        for w in (-3.4, 6.5, 13):
            s.beam(at(9, w), at(66, w), 0.8, WOOD)
        for r in np.linspace(9, 66, 11):
            s.beam(at(r, -3.8), at(r, 13.4), 0.8, WOOD)
        for k in range(10):
            a, b = 9.6 + 5.7 * k, 14.7 + 5.7 * k
            if arm == 2 and k in (4, 5, 8):  # storm damage: bare lattice and a hanging rag
                if k == 5:
                    s.hull([at(a, w, d) for w, d in ((7, 0.6), (12, 0.6), (7, 1.1), (12, 1.1))] + [at(a + 3, 9, 3), at(a + 3, 10, 3)], LINEN2)
                continue
            shade = BLOOM if k == 9 else LINEN if (k + arm) % 2 else LINEN2
            for w0, w1 in ((1.2, 6.3), (6.7, 12.8)):
                s.hull([at(r, w, d) for r in (a, b) for w, d in ((w0, 0.6), (w1, 0.6), ((w0 + w1) / 2, 1.9), (w0, 0.9), (w1, 0.9))], shade)
    return s


def foxglove(height, bells, bloom, bloom2, seed):
    s, r = Shape(), np.random.default_rng(seed)
    lean = r.uniform(-1.5, 1.5, 2)

    def stalk(t):
        return np.array((lean[0] * t * t, height * t, lean[1] * t * t))
    for a, b in ((0, 0.5), (0.5, 1)):
        s.beam(stalk(a) - (0, 1 - a, 0), stalk(b), 0.9 - a * 0.5, LEAF, 5)
    for k in range(9):
        a, long, up = 40 * k + r.uniform(-9, 9), r.uniform(4.5, 7), r.uniform(1.6, 3.4)
        w = turn((1.25, 0, 0), -a)
        s.hull([np.array(out(a, 0.3, 0.2)), np.array(out(a, long * 0.55, up)) + w, np.array(out(a, long * 0.55, up)) - w, np.array(out(a, long * 0.5, up - 0.5)), out(a, long, up * 0.55)], LEAF if k % 2 else LEAF2)
    for k in range(bells):
        t = 0.3 + 0.66 * k / bells
        size, a = 1.5 * (1 - 0.72 * (t - 0.3) / 0.7), k * 137.5
        top, d = stalk(t), np.array(out(a, 1.0))
        tip = top + d * size * 1.7 + (0, -size * 1.5, 0)
        axis = (tip - top) / np.linalg.norm(tip - top)
        e = np.cross(axis, (0, 1, 0))
        e /= np.linalg.norm(e)
        f = np.cross(e, axis)
        rings = [[top + axis * q + (e * math.cos(c) + f * math.sin(c)) * w for c in np.arange(5) * 1.2566] for q, w in ((0.1, size * 0.28), (size * 1.1, size * 0.62), (size * 2.1, size * 0.95))]
        loft(s, rings, lambda i, j: (bloom if j % 2 else bloom2) if i else bloom2)
        s.colors[-1] = PALE  # the mouth
    return s


def boundary(length, seed):
    """Broken dry-stone wall along X, higher at one end."""
    s, r = Shape(), np.random.default_rng(seed)
    for row in range(4):
        x, end = -length / 2 + r.uniform(0, 1), length / 2 - row * r.uniform(2, 4.5)
        while x < end:
            w = r.uniform(2.6, 4.6)
            s.box((x + w / 2, row * 1.55 - 0.5 + r.uniform(-0.1, 0.1), r.uniform(-0.25, 0.25)), (w - 0.15, 1.7, 3.6 - row * 0.35), (STONE, STONE2, 0xA89F8A)[int(r.integers(3))], yaw=r.uniform(-4, 4), top=0.93)
            x += w
    s.box((-0.8, -3.4, 0), (length - 2.4, 5.6, 3), STONE2)  # footing, for sloping ground
    for k in range(4):
        s.rock((length / 2 - r.uniform(-3, 3), 0.4, r.uniform(-4, 4)), (2.8, 2, 2.4), STONE2, int(r.integers(999)), 14)
    for k in range(round(length / 5)):  # grass in its lee, moss on its back
        x = -length / 2 + 2 + k * 5 + r.uniform(-1, 1)
        clump(s, 8, 0.7, r.uniform(1.2, 2.2), 0.8, 0.55, TURF, seed * 9 + k, (x, 0.3, (1.9, -1.9)[k % 2]), 1.6)
        s.rock((x + 1.5, 1.4 + 1.2 * (k % 3), 0), (2.6, 1.3, 3.4 - 0.5 * (k % 3)), (0x7E9A55, 0x8A9A62)[k % 2], k, 12)
    return s


def settle(x, z, yaw, half):
    """Walk a wall towards the hilltop until it stands on fairly even ground. Returns x, z and its height."""
    best = None
    for step in range(12):
        t = step * 0.04
        cx, cz = x + (X - x) * t, z + (Z - z) * t
        run = turn((half, 0, 0), yaw)
        h = [ground(cx + run[0] * k, cz + run[2] * k) for k in (-1, 0, 1)]
        spread = max(h) - min(h)
        if best is None or spread < best[0] - 0.5:
            best = (spread, cx, cz, (max(h) + min(h)) / 2)
        if spread < 2.5:
            break
    return best[1:]


def gatepost():
    s, r = Shape(), np.random.default_rng(9)
    for k in range(7):
        w = 5.4 - k * 0.18
        s.box((0, -1.4 + k * 1.95, 0), (w, 1.86, w), (STONE, STONE2, 0xA89F8A)[k % 3], yaw=r.uniform(-3, 3), top=0.97)
    s.box((0, 12.6, 0), (5.6, 1.0, 5.6), STONE2, top=0.9).box((0, 13.4, 0), (3.6, 0.8, 3.6), STONE, top=0.7)
    s.beam((0, 13, 0), (0, 21.6, 0), 0.9, DARK, 6).cylinder((0, 21.4, 0), 0.7, 1.1, GOLD, 8, 0.05).beam((-0.8, 20.6, 0), (5.2, 20.6, 0), 0.6, DARK, 6).beam((0, 16.6, 0), (3.2, 20.4, 0), 0.5, DARK, 6)
    clump(s, 9, 0.9, 1.9, 0.9, 0.55, TURF, 3, (-2.6, 0, 1.6), 1.2)
    return clump(s, 8, 0.8, 1.6, 0.8, 0.55, TURF, 4, (2.4, 0, -2.0), 1.2)


def gate_lamp():
    """A foxglove bell on a ring, hung from its origin."""
    s = Shape().beam((0, 0.1, 0), (0, -0.9, 0), 0.2, IRON, 6)
    loft(s, [ring(r, y, 12, 0, w) for r, y, w in ((0.6, -0.7, 0), (1.5, -1.6, 0), (1.9, -3.2, 0), (2.1, -4.6, 0.1), (2.7, -5.6, 0.45), (2.3, -5.4, 0.3), (1.5, -3.2, 0), (0.6, -1.5, 0))], lambda i, j: PALE if i > 3 else (BLOOM if j % 2 else BLOOM2))
    for k in range(5):
        frond(s, (0, -0.7, 0), 72 * k, 2.3, 1.1, 0.3, 1.5, LEAF, LEAF2, 1)
    return s


def yard():
    """Millstones, sacks and a cart by the door."""
    s = Shape()
    for x, y, z, p, c in ((0, 0.4, 0, 0, STONE), (1, 2.0, 0.6, 0, 0xA89F8A), (-8.2, 4.4, 2, 74, STONE)):
        up, stone = Shape._set([(0, 1, 0)], (0, 0, 0), 0, p)[0], Shape()
        stone.cylinder((0, -0.8, 0), 4.85, 1.6, c, 18).cylinder((0, -0.62, 0), 5, 1.24, shade(c, 0.94), 18).cylinder((0, -0.95, 0), 1.1, 1.9, DARK, 10)
        for k in range(9):
            stone.box(turn((3.0, 0.8, 0.5), 40 * k), (3.2, 0.12, 0.3), shade(c, 0.76), yaw=40 * k)
        s.poly(Shape._set(stone.verts, (x, y, z), 0, p), stone.faces, stone.colors)
    for k, (x, z, y) in enumerate(((9, -2, -0.2), (12.6, -1, -0.2), (10.8, 1.8, -0.2), (10.8, -0.4, 2.3), (8.4, 1.2, -0.2))):
        sack(s, x, y, z, LINEN2 if k % 2 else LINEN, 1.35)
    crate(s, 14.4, -0.2, 3.4, 3, 2.8, 15)
    for k in range(5):
        s.box((24, 4.2, -0.9 + k * 1.45), (13, 0.7, 1.38), shade(WOOD, (1, 1.12, 0.93)[k % 3]))
    for z in (-1.5, 5.5):
        for y in (5.3, 6.7):
            s.box((24, y, z), (13, 1.1, 0.4), shade(0x9A6B42, 1 + (y > 6) * 0.08))
        for x in (18, 24, 30):
            s.box((x, 5.8, z + (0.35 if z > 0 else -0.35)), (0.6, 3.2, 0.4), DARK)
        s.beam((18, 4, z * 0.7 + 0.6), (11.4, 0.4, z * 0.7 + 0.6), 0.7, WOOD, 6)
    s.box((30.3, 5.9, 2), (0.5, 2.6, 6.6), 0x9A6B42).beam((25, 3.4, -3.4), (25, 3.4, 7.4), 0.7, DARK, 6)
    for k in range(12):
        s.rock((19.8 + k % 4 * 2.7, 5.4 + 0.9 * (k % 3 == 1), 0.2 + k // 4 * 1.8), (3.6, 2.6, 2.6), shade(THATCH, 0.88 + k % 5 * 0.04), k, 12)
    return s


def butterflies():
    """Five, scattered round their origin, wings half raised."""
    s = Shape()
    for k, (x, y, z, c) in enumerate(((2.6, 0.4, 0.6, 0xD98F45), (-1.8, 1.6, 2.2, 0x7E9CC0), (-2.4, -0.8, -1.6, 0xD9B45A), (1.0, 2.4, -2.4, 0xC98AAE), (0.2, -1.4, 2.8, 0xD98F45))):
        b, up = Shape().beam((-0.34, 0, 0), (0.34, 0.06, 0), 0.12, DARK, 5), 0.25 + 0.3 * (k % 3)
        for d in (-1, 1):
            b.hull([(q, h * up + e, d * w) for q, h, w in ((0.24, 0, 0.04), (-0.06, 0, 0.04), (0.5, 1, 0.8), (0.12, 1.1, 0.9)) for e in (-0.02, 0.03)], c)
            b.hull([(q, h * up + e, d * w) for q, h, w in ((0.0, 0, 0.04), (-0.26, 0, 0.04), (0.02, 0.8, 0.66), (-0.42, 0.8, 0.56)) for e in (-0.02, 0.03)], shade(c, 0.82))
        s.add(b, (x, y, z), 70 * k)
    return s


def meshes(kit):
    lamp_parts(kit)
    wall_foot(kit)
    kit.mesh("FM_DOOR", leaf(BLOOM2, IRON, 7, 8.4))
    kit.mesh("FM_STAGE_DOOR", leaf(BLOOM2, IRON, 5, 7.6))
    kit.mesh("FM_STORE_DOOR", leaf(0x8A5E3A, IRON, 7, 9.6))
    kit.mesh("FM_SHUTTER", shutter(BLOOM), solid=False)
    kit.mesh("FM_CAP", cap())
    kit.mesh("FM_SAILS", sails(), solid=False, anim="Roll")
    kit.mesh("FM_FANTAIL", fantail(), solid=False, anim="Roll")
    dress(kit, "FM_MILL", mill(), out(-30, 34, 9))
    dress(kit, "FM_STORE", store(), (8, 8, -15))
    for name, args in (("A", (21, 24, BLOOM, BLOOM2, 1)), ("B", (15, 18, 0xD98BB8, 0xC777A6, 2)), ("C", (17, 20, 0xDCC4CC, 0xC8A9B8, 3))):
        kit.mesh(f"FM_FOXGLOVE_{name}", foxglove(*args), solid=False, anim="Foliage")
    kit.mesh("FM_BUTTERFLIES", butterflies(), solid=False, anim="Hover", effect="Motes")
    kit.mesh("FM_WALL_A", boundary(26, 5), seat="free")
    kit.mesh("FM_WALL_B", boundary(17, 6), seat="free")
    kit.mesh("FM_GATEPOST", gatepost(), seat="free")
    kit.mesh("FM_GATE_LAMP", gate_lamp(), solid=False, anim="Sway")
    kit.mesh("FM_GATE_LAMP_GLOW", Shape().cylinder((0, -5.2, 0), 0.8, 2.6, 0xF2BF62, 8, 0.5), solid=False, anim="Sway", effect="Lamp", emit=(0, -4.2, 0))
    kit.mesh("FM_YARD", yard(), seat="plot")
    kit.mesh("FM_CART_WHEEL", wheel(3.4, 10))
    for z in (-3.0, 7.0):
        kit.fit("FM_YARD", "FM_CART_WHEEL", (25, 3.2, z))
    for part in ("FM_GATE_LAMP", "FM_GATE_LAMP_GLOW"):
        kit.fit("FM_GATEPOST", part, (4.6, 20.4, 0))


def main():
    kit = Set("landmark_foxglove_mill")
    meshes(kit)
    _, floor, _ = kit.place("FM_MILL", X, Z, FACING, scale=SIZE)
    x, _, z = turn(np.array(out(105, 40.5)) * SIZE, FACING)
    kit.place("FM_STORE", X + x, Z + z, FACING - 15, scale=SIZE)
    # The trail comes down the ridge from the north (X = -1728) and enters at the gate; the middle of the hill stays open.
    for d in (-1, 1):
        kit.place("FM_GATEPOST", X + d * 13, 1262, 0 if d < 0 else 180, sink=0.5)
    for name, x, z, yaw in (("A", 30, -152, 8), ("B", 58, -140, 32), ("A", -29, -152, 176), ("B", -54, -138, 146), ("A", -78, -116, 130), ("A", -16, -196, 92), ("B", -15, -236, 86),
                            ("A", 82, -118, 40), ("B", 14, -262, 84), ("A", 19, -300, 70), ("B", 101, -92, 58)):
        at_x, at_z, y = settle(X + x, Z + z, yaw, 12 if name == "A" else 8)
        kit.place(f"FM_WALL_{name}", at_x, at_z, yaw, y=y, sink=0.6)
    kit.place("FM_YARD", X - 62, Z - 34, 24, sink=0.2)
    r, spots = np.random.default_rng(12), []
    beds = [(20, -158, 7, 5), (-20, -158, 7, 5), (13, -215, 5, 3), (-13, -262, 5, 3), (18, -330, 6, 3), (-40, -128, 9, 5), (62, -124, 10, 5), (-92, -60, 12, 6), (100, -30, 12, 6),
            (-38, -14, 5, 3), (30, -38, 5, 3), (-78, 60, 14, 6), (50, 74, 14, 6), (96, 50, 9, 4), (-20, 96, 14, 4)]
    for x, z, spread, count in beds:
        for k in range(count):
            # The most level of a few spots, so no clump hangs off a bank.
            q = min((r.normal(size=2) * spread * 0.6 for _ in range(9)), key=lambda q: np.ptp([ground(X + x + q[0] + a, Z + z + q[1] + b) for a, b in ((-5, 0), (5, 0), (0, -5), (0, 5))]))
            if np.ptp([ground(X + x + q[0] + a, Z + z + q[1] + b) for a, b in ((-5, 0), (5, 0), (0, -5), (0, 5))]) > 2.4:
                continue
            spots.append((x + q[0], z + q[1]))
            kit.place(f"FM_FOXGLOVE_{'AABAC'[(k + int(abs(x))) % 5]}", X + x + q[0], Z + z + q[1], r.uniform(0, 360), sink=0.3, scale=round(r.uniform(0.7, 1.12), 2))
    for x, z in ((20, -150), (-22, -154), (-40, -124), (60, -120), (-90, -56), (98, -28)):
        kit.place("FM_BUTTERFLIES", X + x, Z + z, 50 * x, y=ground(X + x, Z + z) + 11)
    kit.view("far", (X + 1282, ground(X + 1282, Z - 684) + 9, Z - 684), (X, floor + 80, Z))
    kit.view("near", (X + 4, ground(X + 4, Z - 176) + 7, Z - 176), (X + 4, floor + 66, Z))
    kit.view("side", (X + 82, ground(X + 82, Z - 90) + 7, Z - 90), (X, floor + 74, Z))
    kit.view("close", (X - 24, floor + 7, Z - 78), (X - 10, floor + 26, Z))
    kit.free("FM_BUTTERFLIES")
    kit.finish()


if __name__ == "__main__":
    main()
