"""Rimeford's works: the Hearth hall, the frozen wave that is its wall, the tusk gate, the stopped waterfall over the middle, and the
still flames, seats and hanging snow along its road. Its houses are a set of their own (city_rimeford_houses.py).

Time has frozen here. A wave that would have broken over the town stands as its wall, bound with dark ribs. An explosion of ice hangs over
the hall that caused it, and the gate's falling ice never landed. So nothing cold in this set has an anim, on purpose: what moves in
Rimeford is warm, and that is the hall's hearth and the one spark of it that burns under the stopped fall, where people gather.

Positions come from continent/rimeford.json. Wall pieces face +Z outwards and gates and hall stand at local Y = 0. The wall is one wave on
steep land, so its pieces are made at a few slopes and each place takes the nearest.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
from prop_tools import ROOT, Set, Shape, ground, turn
from build_land import paving  # noqa: E402
from town_wayhaven import lathe, shade

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
C = TOWNS["rimeford"]
PALE, WALLS, ROOFS, FOOT, STONE = C["PALE"], C["WALLS"], C["ROOFS"], C["FOOT"], C["STONE"]
METAL, ACCENT, DEEP, WOOD, LIGHT = C["METAL"], C["ACCENT"], C["DEEP"], C["WOOD"], C["LIGHT"]
SLATE, SEA, FROST = ROOFS[0], ROOFS[2], 0xA9C6DA  # dark rib, deep ice, the ice between that and PALE
EMBER = 0x8E3512  # the red heart of the fire
FOOT_DEEP = 32  # how far a wall piece reaches below its own zero
SLOPES = (0, 0.22, 0.5, 0.82, 1.12)  # rise per stud along a wall piece
WALL_LONG = 28
CLEAR_FRONT, CLEAR_DOOR, CLEAR_SIDE = 26, 14, 4  # room kept before a counter, before any other front, and beside a lot
OPEN = 34  # the middle stays open this far round
rng = np.random.default_rng(88)


# ---------------------------------------------------------------- shaping
def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return sum(round((a >> n & 255) * (1 - t) + (b >> n & 255) * t) << n for n in (16, 8, 0))


def face(d):
    """Yaw that points a model's +Z along this direction on the ground."""
    return math.degrees(math.atan2(d[0], d[1]))


def round_at(deg, r, y):
    a = math.radians(deg)
    return np.array([math.sin(a) * r, y, math.cos(a) * r])


def loft(s, rings, color):
    """A closed skin through rings of points, each with as many as the last, or a single point at an end. color: one, or f(ring, side)."""
    pick = color if callable(color) else lambda i, k: color
    pts, faces, cols, start = [], [], [], []
    for r in rings:
        start.append(len(pts))
        pts += [np.array(p, float) for p in r]
    n = max(len(r) for r in rings)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for k in range(n):
            j, c = (k + 1) % n, pick(i, k)
            if len(a) == 1:
                faces.append((start[i], start[i + 1] + j, start[i + 1] + k))
                cols.append(c)
            elif len(b) == 1:
                faces.append((start[i] + k, start[i] + j, start[i + 1]))
                cols.append(c)
            else:
                faces += [(start[i] + k, start[i] + j, start[i + 1] + j), (start[i] + k, start[i + 1] + j, start[i + 1] + k)]
                cols += [c, c]
    for i in (0, len(rings) - 1):
        if len(rings[i]) > 1:
            pts.append(sum(np.array(p, float) for p in rings[i]) / n)
            for k in range(n):
                a, b = start[i] + k, start[i] + (k + 1) % n
                faces.append((b, a, len(pts) - 1) if i == 0 else (a, b, len(pts) - 1))
                cols.append(pick(min(i, len(rings) - 2), k))
    size = sum(np.dot(pts[a], np.cross(pts[b], pts[c])) for a, b, c in faces)
    return s.poly(pts, faces if size > 0 else [f[::-1] for f in faces], cols)


def limb(s, path, sizes, color, sides=6, flat=1.0, ref=(0, 0, 1)):
    """A rib, tusk or blade along a path, thick as sizes says; 0 is a point. flat squeezes it along ref."""
    path, rings = [np.array(p, float) for p in path], []
    for i, (p, r) in enumerate(zip(path, sizes)):
        if r <= 0:
            rings.append([p])
            continue
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        u = np.cross(t, ref)
        u /= np.linalg.norm(u)
        v = np.cross(u, t)
        rings.append([p + u * math.cos(a) * r + v * math.sin(a) * r * flat for a in (2 * math.pi * (k + 0.5) / sides for k in range(sides))])
    return loft(s, rings, color)


def shard(s, a, b, r, color, sides=4, seed=0):
    """A splinter of ice from a to b: pointed at both ends, thickest a third of the way."""
    a, b = np.array(a, float), np.array(b, float)
    ref = (0.31, 0.2, 0.93) if abs((b - a)[1]) > 0.5 * np.linalg.norm(b - a) else (0.1, 0.97, 0.2)
    return limb(s, [a, a + (b - a) * 0.34, b], [0, r, 0], lambda i, k: shade(color, (1.0, 0.84, 1.07, 0.92)[(k + seed) % 4]), sides, 1.0, ref)


def ice(low=SEA, high=PALE, count=5):
    """Colours a limb from deep ice at its root to frost at its tip, a little different on every facet."""
    return lambda i, k: shade(mix(low, high, (i + 0.35) / count), (1.05, 0.9, 1.0, 0.84, 0.96, 1.09)[(k + i) % 6])


def tusk(count, root=0.55):
    """Dark at the root, ivory frost past it."""
    def pick(i, k):
        c = mix(DEEP, SLATE, i / count) if i < count * root else PALE
        return shade(c, (1.06, 0.9, 1.0, 0.86, 0.95, 1.08)[k % 6])
    return pick


def band(s, at, r, high, color=METAL, sides=8, yaw=0):
    return lathe(s, at, [(r * 0.95, -high / 2), (r * 1.06, -high / 4), (r * 1.06, high / 4), (r * 0.95, high / 2)], color, sides, yaw)


def closed(s, profile, color, sides, start=0.0):
    """A ring with a hole through it: profile (radius, y) goes once round its cross-section, upwards on the outside."""
    m, pts, faces, cols = len(profile), [], [], []
    for k in range(sides):
        pts += [round_at(start + 360 * (k + 0.5) / sides, r, y) for r, y in profile]
    for k in range(sides):
        for i in range(m):
            a, b, j = k * m, (k + 1) % sides * m, (i + 1) % m
            faces.append((a + i, b + i, b + j, a + j))
            cols.append(color(i, k) if callable(color) else color)
    return s.poly(pts, faces, cols)


def still_flame(high=1.0):
    """A flame that stopped: separate hooked tongues, all bent by one gust that never ended. Stands on y = 0."""
    s = Shape()
    for k, (deg, r, tall, w) in enumerate(((0, 0, 4.6, 1.0), (30, 0.8, 3.0, 0.72), (150, 0.8, 3.5, 0.75), (265, 0.8, 2.4, 0.7))):
        p = round_at(deg, r, 0)
        path = [p, p * 1.2 + (0.05, tall * 0.36, 0), p * 0.8 + (0.95, tall, 0.25)]
        limb(s, [np.array(q) * high for q in path], [w * 0.6 * high, w * high, 0], lambda i, j, k=k: shade(LIGHT, (1.0, 0.8, 0.9, 0.7)[(j + k) % 4]), 4)
    return s


# ---------------------------------------------------------------- the wall: one wave, stopped
WAVE = [(-4.6, -FOOT_DEEP), (-4.3, 0.6), (-3.1, 8.5), (-2.1, 17), (-0.2, 23.5), (3.2, 28), (7.4, 30), (11.2, 28.6), (13.4, 25.2), (8.4, 25.8), (4.9, 18.5),
        (4.0, 9.5), (6.4, 1.6), (7.4, -FOOT_DEEP)]  # (outwards, up), up the inside and down the outside
FACES = [FOOT, STONE, SEA, mix(SEA, FROST, 0.45), FROST, PALE, PALE, PALE, FROST, mix(SEA, FROST, 0.3), SEA, mix(SEA, DEEP, 0.45), FOOT, FOOT]


def wall(slope, look):
    """28 studs of the wave. Ribs of dark wood-like horn hold it at the left end, over the joint, and in the middle."""
    r = np.random.default_rng(int(400 + slope * 100 + look * 7))
    s, half = Shape(), WALL_LONG / 2
    xs = [-half, -8, -2.4, 3.2, 8.8, half]
    lift = [0, *(r.uniform(-1.6, 3.6, 4) + np.array((0, 3.2, 2.2, 0)) * look), 0]
    rings = []
    for j, x in enumerate(xs):
        k = 0.95 if j == 0 else 1.0  # the left end goes inside its neighbour's right end
        ring = []
        for q, y in WAVE:
            up = max(0.0, (y - 9) / 20)
            ring.append((x + (r.uniform(-0.9, 0.9) if 0 < j < 5 and y > 2 else 0), y * (k if y > 9 else 1) + lift[j] * up, q * k + (r.uniform(-0.5, 0.5) if 0 < j < 5 and y > 2 else 0) + lift[j] * 0.35 * up))
        rings.append(ring)
    tint = r.uniform(0.9, 1.1, (5, len(WAVE)))
    loft(s, rings, lambda i, k: shade(FACES[k], tint[i][k]))
    for x in np.linspace(-9.4, 12, 6):  # the foam's claws, reaching out and down
        q, y, big = 12.6 + r.uniform(-0.5, 0.8), 26.6 + r.uniform(-0.6, 1.4), r.uniform(0.9, 1.7)
        limb(s, [(x, y + 1.2, q - 2.4), (x + 0.3, y + 1.3 * big, q + 1.6 * big), (x + 0.7, y - 1.9 * big, q + 3.0 * big)], [1.1 * big, 0.8 * big, 0], lambda i, k: shade(PALE, (1, 0.88, 0.95)[k]), 3, ref=(1, 0, 0))
    for x in (-6.8, 6.9):  # ice that dripped from the lip before it stopped
        shard(s, (x, 26.4, 9.2), (x + 0.4, 17 + r.uniform(-3, 3), 8.8), 0.8, FROST)
    for x, tall in ((-13.1, 1.0), (0.4 + r.uniform(-1.5, 1.5), 0.86)):
        limb(s, [(x, -14, 9), (x, 12, 6.4), (x, 24 * tall, 10.2), (x + 0.6, 32 * tall, 16.4), (x + 1.2, 42 * tall, 18.2)], [2.3, 1.9, 1.6, 1.15, 0], tusk(4, 0.7), 5, ref=(1, 0, 0))
        limb(s, [(x, -14, -5.6), (x, 8, -4.4), (x, 23, -1.8), (x, 31, 2.6)], [1.9, 1.7, 1.3, 0.5], lambda i, k: tone(SLATE if k % 2 else DEEP, 0.05), 4, ref=(1, 0, 0))
        s.box((x, 6.4, 7.0), (4.9, 1.5, 4.4), METAL, pitch=-6)
        s.box((x, 6.4, -4.6), (4.2, 1.5, 3.2), METAL, pitch=6)
    for k in range(4):  # broken slabs of the wave's foot, on the town's side and before it
        x = -8.6 + 5.8 * k + r.uniform(-0.7, 0.7)
        if abs(x - 0.4) > 2.6:
            shard(s, (x, -4, -5.0), (x + r.uniform(-1, 1), 5 + r.uniform(0, 5), -5.4), 1.7, (FROST, STONE)[k % 2], 4, k)
        if k != 1:
            shard(s, (x + 2.2, -5, 8.4), (x + 2.8, 4.5 + r.uniform(0, 6), 11), 2.1, (STONE, FROST)[k % 2], 4, k)
    s.verts = [(x, y + slope * x, z) for x, y, z in s.verts]
    return s


def fang():
    """Stands at every few joints: two great tusks and a cluster of ice, on a dark root, with a bowl between for a still flame."""
    s = Shape()
    lathe(s, (0, 0, 1), [(9.4, -FOOT_DEEP), (8.8, 1), (7.8, 3), (6.6, 22), (7.4, 25), (6.4, 26.6)], lambda i, k: tone((FOOT, METAL, DEEP, SLATE, METAL)[i], 0.07), 7)
    for side in (-1, 1):
        limb(s, [(side * 5.4, 2, 5), (side * 8.6, 18, 6.6), (side * 9.8, 34, 6.2), (side * 7.2, 50, 8), (side * 2.2, 64 + side * 5, 13.5)], [3.2, 3.1, 2.6, 1.8, 0], tusk(4, 0.5), 6)
        for y, r in ((14, 3.4), (26, 3.1)):
            band(s, (side * (7.8 + (y - 14) * 0.12), y, 6.3), r, 1.6, sides=6)
    for k, (deg, lean, tall, r) in enumerate(((40, 3, 30, 2.6), (100, 5, 21, 2.4), (170, 3, 34, 3.0), (225, 6, 24, 2.3), (300, 4, 27, 2.6))):
        a, b = round_at(deg, 7.4, -6), round_at(deg, 7.4 + lean, tall)
        shard(s, a + (0, 0, 1), b + (0, 0, 1), r, (SEA, FROST, PALE)[k % 3], 5, k)
    return s


def wave_end():
    """The wave where the road passes through it on the far side: it rears up at the road's edge and hangs there. +X is towards the road."""
    s = Shape()
    path = [(-4, -46), (-2, 2), (-3.4, 18), (-2.6, 34), (2.4, 48), (11, 57), (20, 57), (27, 50), (27.5, 40)]
    wide, thick = [9.5, 9, 8.6, 8.2, 7.8, 7.0, 5.8, 3.6, 0], [9.6, 8.6, 7.4, 7.0, 6.6, 5.8, 4.4, 2.6, 0]
    rings = []
    for i, ((x, y), w, d) in enumerate(zip(path, wide, thick)):
        if not w:
            rings.append([(x, y, 0)])
            continue
        t = np.array(path[i + 1], float) - path[max(i - 1, 0)]
        n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        rings.append([(x + n[0] * math.cos(a) * d, y + n[1] * math.cos(a) * d, math.sin(a) * w * (1 + 0.12 * math.cos(3 * a + i))) for a in (2 * math.pi * k / 9 for k in range(9))])
    loft(s, rings, lambda i, k: tone(FOOT, 0.06) if i == 0 else shade(mix(SEA, PALE, i / 6 + (0.2 if k in (0, 1, 8) else -0.12)), rng.uniform(0.9, 1.08)))
    for i, (x, y) in ((3, (-7, 38)), (4, (-2, 53)), (5, (9, 62.5)), (6, (21, 61))):  # foam torn off its back, all one way
        for z in (-0.62, 0, 0.62):
            d = np.array([3 + i * 0.5, 8 - i * 1.6])
            limb(s, [(x - d[0] * 0.3, y - 3, z * wide[i]), (x + d[0] * 0.3, y + d[1] * 0.5, z * wide[i] * 1.15), (x + d[0] * 1.4, y + d[1] * (0.7 if z else 1.1), z * wide[i] * 1.4)], [2.1, 1.6, 0], lambda j, k: shade(PALE, (1, 0.88, 0.95)[k]), 3)
    for z in (-3.4, -1.1, 1.1, 3.4):  # claws of foam under the lip
        limb(s, [(24.5, 52, z), (27.4, 45.5, z * 1.5), (26.4 - abs(z) * 0.6, 37.5 + abs(z) * 1.2, z * 1.9)], [1.5, 1.2, 0], lambda j, k: shade(PALE, (1, 0.88, 0.95)[k]), 3, ref=(1, 0, 0))
    for z in (-1, 1):
        limb(s, [(-2, -20, z * 9.6), (-1, 4, z * 9.4), (-3.4, 20, z * 7.6), (-1, 36, z * 7), (8, 50, z * 8.6), (15, 53, z * 11)], [2.4, 2.3, 2.0, 1.7, 1.2, 0], tusk(5, 0.7), 6)
        band(s, (-1.4, 8, z * 9), 2.7, 1.6, sides=6)
    for k in range(9):  # broken ice heaped round its foot
        a = round_at(k * 40 + 10, 8.6, -8)
        if a[0] < 6:
            shard(s, a, a * 1.32 + (0, 17 + 5 * (k % 3), 0), 2.6, (SEA, FROST, PALE)[k % 3], 5, k)
    return s


# ---------------------------------------------------------------- the gate
def gate_side():
    """The gate's right side; turned half round it is the left. Its front tusk is the long one, so the two sides cross over the road."""
    s = Shape()
    for (x0, x1, z, y0, y1, c) in ((22, 40, 13, -22, 2, FOOT), (22.6, 39.4, 12, 2, 4.2, STONE), (23.4, 38.6, 11, 4.2, 15, DEEP), (23, 39, 11.5, 15, 16.8, METAL), (24.2, 37.6, 9.6, 16.8, 26, SLATE)):
        s.hull([(x, y, q * z * (0.95 if y == y1 else 1)) for x in (x0, x1) for y in (y0, y1) for q in (-1, 1)], tone(c, 0.04))
    for x, tall in ((25.4, 24), (31, 31), (36.4, 26)):  # ribs up both faces of the root
        for q in (-1, 1):
            limb(s, [(x, -4, q * 13), (x, 9, q * 12.6), (x, tall * 0.8, q * 10.6), (x, tall + 5, q * 13)], [1.7, 1.6, 1.3, 0], tusk(3, 0.6), 5)
    for q, far in ((1, 1.0), (-1, 0.72)):
        path = [(29, 14, q * 5), (33, 27, q * 5.6), (34, 42, q * 6), (29.5, 57, q * 6), (19, 69, q * 5.4), (6 if far == 1 else 10, 76 if far == 1 else 73, q * 4.4), (-9 if far == 1 else 4, 77 if far == 1 else 74, q * 3)]
        limb(s, path, [5.2, 5.2, 4.7, 4.0, 3.1, 2.0, 0], lambda i, k: shade(mix(FROST, PALE, 0.4 + i * 0.2), (1.02, 0.9, 1.0, 0.82, 0.93, 1.05, 0.97)[k]), 7)
        for i in (0.35, 1.0, 1.75):
            a, b = np.array(path[int(i)], float), np.array(path[int(i) + 1], float)
            p, d = a + (b - a) * (i % 1), (b - a) / np.linalg.norm(b - a)
            limb(s, [p - d * 1.1, p - d * 0.6, p + d * 0.6, p + d * 1.1], [5.1, 5.9, 5.9, 5.1], METAL if i != 1.0 else ACCENT[0], 7)
    for k in range(7):
        a = np.array([31, 0, 0]) + round_at(k * 51 + 20, 1, 0) * (8.5, 1, 11.5)
        if a[0] > 24:
            shard(s, a + (0, -8, 0), a + (1.5 if k % 2 else -0.6, 15 + 6 * (k % 3), round_at(k * 51 + 20, 3, 0)[2]), 2.6, (FROST, SEA, PALE)[k % 3], 5, k)
    return s


def gate_fall():
    """The ice that was coming down to shut the gate. It stopped 24 studs up, so the gate is always open."""
    s, r = Shape(), np.random.default_rng(6)
    for k in range(-7, 8):
        x, low = k * 2.75, 26 + abs(k) * 0.3 + (9 if k % 2 else 0) + r.uniform(-0.8, 1.6)
        top, w = 76 - (k / 7) ** 2 * 17 + r.uniform(-1, 1), (1.7, 2.3)[k % 2 == 0]  # its root follows the arch of the tusks
        limb(s, [(x * 1.04, top, 0.3), (x, top - 8, 0.4), (x, low + 17, 0), (x - 0.1, low, -0.3)], [w * 0.7, w, w * 0.75, 0], lambda i, j, k=k: shade((PALE, mix(SEA, FROST, 0.55), FROST)[(j + k) % 3], 1 - 0.08 * (j % 2)), 5)
    for k in range(16):  # splinters it threw off
        p = np.array([r.uniform(-17, 17), r.uniform(27, 52), r.uniform(3, 8) * (-1) ** k])
        shard(s, p, p + r.normal(size=3) * 1.8, r.uniform(0.35, 0.8), (PALE, FROST)[k % 2])
    return s


# ---------------------------------------------------------------- the Hearth hall, +Z to the front, y = 0 its floor
SIDES, OUT, IN = 10, 32.5, 29  # ten sides; flat distance to the outer and the inner face of the walls
CORNER = 1 / math.cos(math.pi / SIDES)
HALF = math.tan(math.pi / SIDES)
EAVE = 38


def panel(s, x, y, q, color, top=0.0):
    """A block of one of the hall's walls: x runs -1 to 1 from corner to corner, so blocks of two walls meet cleanly."""
    return s.hull([(a * b * HALF, h, b + (top if h == y[1] else 0)) for a in x for h in y for b in q], color)


def hall_floor(low):
    """The footing, with a terrace before the door, and a floor whose slabs warm from frost to ember towards the hearth."""
    s, R = Shape(), (OUT + 1.2) * CORNER
    under = low - 7
    corners = [round_at(36 * k + 18, 1, 0)[[0, 2]] for k in range(SIDES)]
    s.hull([(x * R * k, y, z * R * k) for x, z in corners for k, y in ((1.07, under), (1.0, -1.6))], FOOT)
    s.hull([(x * R * 1.015, y, z * R * 1.015) for x, z in corners for y in (-1.6, -0.45)], METAL)
    s.hull([(x * R, y, z * R) for x, z in corners for y in (-0.45, -0.12)], STONE)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((23, under, 39), (22, -1.7, 37.6), (23, under, 18), (22, -1.7, 18))], shade(FOOT, 1.12))
    s.hull([(x * 22.3, y, z) for x in (-1, 1) for y in (-1.7, -0.5) for z in (18, 37.9)], shade(METAL, 0.9))
    s.hull([(x * 21.8, y, z) for x in (-1, 1) for y in (-0.5, -0.1) for z in (18, 37.5)], SLATE)
    for i in range(3):  # terrace slabs
        for k in range(8):
            x0, z0 = -21.4 + k * 5.36, 32.9 + i * 1.5
            s.hull([(x, y, z) for x in (x0 + 0.1, x0 + 5.26) for y in (-0.2, 0) for z in (z0 + 0.08, z0 + 1.42)], tone(STONE if (i + k) % 3 else FROST, 0.07))
    rings = ((8.4, 12.6, 12, 0.0), (12.6, 17.6, 16, 0.3), (17.6, 23, 20, 0.65), (23, 28.9, 24, 1.0))
    for a, b, count, cold in rings:
        for k in range(count):
            t = [360 * (k + e) / count for e in (0.03, 0.97)]
            s.hull([round_at(d, r, y) for d in t for r in (a + 0.1, b - 0.1) for y in (-0.2, 0.0)], tone(mix(0x8A4B34, STONE if k % 4 else FROST, cold), 0.08))
    for k in range(SIDES):  # frozen surf round the footing, highest at the back
        for e in (-0.6, 0.0, 0.6):
            if k == 0:
                continue
            one = Shape()
            tall = rng.uniform(-3, 4.4)
            shard(one, (e * 9, max(under + 4, -16), OUT + 1.6), (e * 9 + 1.5, tall, OUT + 5.4), 2.7, (SEA, FROST, STONE)[(k + int(e * 5)) % 3], 5, k)
            s.add(one, yaw=36 * k)
    return s


def hall_steps(count, wide=26):
    s = Shape()
    for k in range(count):
        z = 37.7 + 2.0 * k
        s.box((0, -1.1 * (k + 1) - 6, z + 1.02), (wide + k * 1.6, 12, 2.0), tone(PALE if k % 2 else FROST, 0.05))
    return s


def hall_wall():
    s = Shape()
    panel(s, (-1, 1), (-1, EAVE), (IN + 0.6, OUT - 0.8), DEEP)
    panel(s, (-1, 1), (-0.9, 3.4), (IN, OUT + 0.9), FOOT, -0.5)
    panel(s, (-1, 1), (3.4, 4.5), (IN - 0.2, OUT + 0.5), METAL)
    y = 4.6
    for row, tall in enumerate((6.4, 6.0, 5.6, 5.2, 4.8, 4.4)):  # blocks of dark ice, inside and out, no two alike
        cuts = [-0.99, -0.6 + 0.16 * (row % 2), -0.24, 0.24, 0.6 - 0.16 * ((row + 1) % 2), 0.99]
        for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
            if n == 2 and row < 5:
                continue
            for q in ((OUT - 0.9, OUT + rng.uniform(-0.2, 0.45)), (IN - rng.uniform(0, 0.25), IN + 0.8)):
                panel(s, (a + 0.012, b - 0.012), (y + 0.1, y + tall - 0.1), q, tone(mix(SLATE, WALLS[row % 3], 0.3 + 0.12 * row), 0.09))
        y += tall
    for side in (-1, 1):  # the window's frame, drawn up to a point
        for q in ((OUT - 1, OUT + 1.1), (IN - 0.6, IN + 0.9)):
            s.hull([(side * x, h, z) for x, h in ((2.0, 8), (3.3, 8), (2.3, 26), (3.5, 26)) for z in q], PALE)
            s.hull([(side * x, h, z) for x, h in ((2.3, 26), (3.5, 26), (0, 32.6), (0, 35.6)) for z in q], PALE)
    for q in ((OUT - 1, OUT + 2.0), (IN - 1.2, IN + 0.9)):
        s.hull([(x, h, z) for x, h in ((-4, 7.9), (4, 7.9), (-3.2, 5.8), (3.2, 5.8)) for z in q], METAL)
    panel(s, (-1, 1), (EAVE - 1.6, EAVE + 0.4), (IN - 0.4, OUT + 0.9), METAL)
    return s


def hall_windows():
    """The hearth's light in nine tall windows: seen from both sides."""
    s = Shape()
    for k in range(1, SIDES):
        one = Shape()
        for q, w in ((OUT - 0.5, 0.75), (IN - 0.15, 0.75)):
            for i, (a, b) in enumerate(((8, 14), (14, 20), (20, 26))):
                one.hull([(x, h, z) for x in (-2.2, 2.2) for h in (a + 0.12, b - 0.12) for z in (q, q + w)], shade(WARM, (1.0, 0.86, 0.94)[(i + k) % 3]))
            one.hull([(x, h, z) for x, h in ((-2.2, 26), (2.2, 26), (0, 32.4)) for z in (q, q + w)], shade(WARM, 0.9))
        s.add(one, yaw=36 * k)
    return s


def hall_lintel():
    """Over the way in: a strapped beam hung with ice, and the mark of the hearth between two struts."""
    s = Shape()
    panel(s, (-1, 1), (24.5, EAVE + 0.4), (IN, OUT), DEEP)
    panel(s, (-1, 1), (23.2, 24.6), (IN - 0.5, OUT + 1.4), METAL)
    for k in range(5):
        a, b = -0.98 + k * 0.392, -0.98 + (k + 1) * 0.392
        panel(s, (a + 0.012, b - 0.012), (24.8, 30.5), (OUT - 0.4, OUT + 0.7), tone(SLATE, 0.1))
        panel(s, (a + 0.012, b - 0.012), (30.8, EAVE - 1.7), (OUT - 0.4, OUT + 0.5), tone(WALLS[0], 0.1))
    for k in range(15):  # icicles, no two alike
        x, long = -8.6 + 1.23 * k + rng.uniform(-0.3, 0.3), (0.9, 2.0, 1.2, 0.7, 2.7, 1.0)[k * 5 % 6] * (1.4 if abs(k - 7) > 4 else 1)
        limb(s, [(x, 23.6, OUT + 0.9), (x, 23.4 - long * 0.5, OUT + 0.95), (x + 0.1, 23.2 - long, OUT + 0.9)], [0.42, 0.26, 0], shade(FROST, rng.uniform(0.85, 1.05)), 5)
    for side in (-1, 1):  # two struts carry the mark
        limb(s, [(side * 8.8, 25.4, OUT + 1.2), (side * 7.6, 31, OUT + 1.7), (side * 4.6, 36.6, OUT + 1.4)], [1.1, 1.0, 0.8], WOOD, 6)
        band(s, (side * 8.0, 29, OUT + 1.6), 1.4, 0.8, sides=6)
    s.cylinder((0, 32, OUT + 0.4), 5.2, 1.4, METAL, 10, pitch=90)
    s.cylinder((0, 32, OUT + 1.6), 4.3, 0.7, DEEP, 10, pitch=90)
    for k, (x, h, w) in enumerate(((0, 6.2, 1.5), (-1.9, 3.8, 1.1), (1.9, 4.2, 1.1))):  # one flame
        s.hull([(x + a, 29.4 + b, z) for a, b in ((-w, 1.2), (w, 1.2), (0, 0), (-w * 0.7, h * 0.5), (w * 0.4, h * 0.6), (0.3, h)) for z in (OUT + 2.1, OUT + 2.8 - 0.2 * k)], ACCENT[k > 0])
    return s


def hall_door():
    """One leaf, its hinge at x = 0. Both stand open."""
    s = Shape()
    s.box((4.0, 10.6, 0), (7.8, 20.4, 0.9), DEEP)
    for k in range(4):
        s.box((1.2 + k * 1.88, 10.6, 0), (1.62, 19.8, 1.3), tone((ACCENT[0], ROOFS[3])[k % 2], 0.06))
    for y in (3.2, 10.6, 18):
        s.box((4.0, y, 0), (8.0, 1.3, 1.8), METAL)
    for z in (-1, 1):
        limb(s, [(6.4, 7, z * 0.8), (6.8, 9.4, z * 1.9), (6.4, 12.6, z * 1.9), (6.2, 14.6, z * 0.8)], [0.35, 0.55, 0.5, 0.3], PALE, 4)
    return s


def hall_rib():
    """One of ten: it springs from the ground, closes over the roof and opens again round the crown. Local +Z is outwards from the middle."""
    s = Shape()
    path = [(36.4, -17), (36, 1), (35.6, 14), (35.2, 28), (34, 41), (28.4, 56), (20.4, 70), (15.4, 84), (15.2, 97), (20.6, 110), (30.5, 122), (37, 135), (36.4, 150)]
    size = [3.4, 3.0, 2.7, 2.7, 2.9, 2.7, 2.4, 2.2, 2.1, 2.0, 1.7, 1.2, 0]
    limb(s, [(0, y, r) for r, y in path], size, lambda i, k: shade(mix(DEEP, SLATE, i / 7) if i < 8 else mix(SEA, PALE, (i - 7) / 3), (1.1, 0.88, 1.0, 0.82, 0.94, 1.12)[k]), 6, 0.9, ref=(1, 0, 0))
    for y, r, w in ((5, 35.9, 3.4), (EAVE + 1.6, 34.3, 3.6), (84, 15.4, 2.9)):
        s.box((0, y, r), (w * 2, 2.0, w * 1.9), METAL, pitch=0 if y < 40 else (8 if y < 60 else 0))
    for (r, y), (u, v), w in (((36.6, 20), (41.4, 27), 1.1), ((36.6, 32), (42.6, 41), 1.2), ((33.6, 48), (40.6, 58), 1.3), ((25.6, 63), (32.6, 75), 1.3)):  # thorns, all swept up
        limb(s, [(0, y - 1, r - 1.4), (0, (y + v) / 2 - 1.2, (r + u) / 2 + 0.8), (0, v, u)], [w * 1.2, w, 0], lambda i, k: shade(PALE if i else FROST, (1, 0.86, 0.94, 0.9)[k]), 4, ref=(1, 0, 0))
    return s


def hall_roof():
    """Three skirts of dark ice plates round an open eye. Under them it is hollow."""
    s = Shape()
    k0 = CORNER
    top = [(33.4, EAVE + 0.4), (34.2, EAVE + 2.2), (25.4, 51.5), (26.6, 53.4), (17.4, 65.5), (18.4, 67.6), (11.6, 79.5), (9.6, 79.5)]
    under = [(9.0, 77), (15, 63), (23.4, 49.5), (31.4, EAVE + 0.4)]
    names = (METAL, SLATE, METAL, SEA, METAL, SLATE, METAL, DEEP, WOOD, WOOD, shade(WOOD, 0.8), DEEP)
    closed(s, [(r * k0, y) for r, y in top + under], lambda i, k: tone(names[i], 0.08), SIDES)
    for (r0, y0), (r1, y1), c in ((top[1], top[2], (SLATE, WALLS[2])), (top[3], top[4], (SEA, mix(SEA, FROST, 0.4))), (top[5], top[6], (SLATE, ROOFS[1]))):
        n = np.array([y0 - y1, r1 - r0])
        n = -n / np.hypot(*n)  # out of the slope
        for k in range(SIDES):
            one = Shape()
            for row in range(2):
                a, b = (np.array([r0 + (r1 - r0) * t, y0 + (y1 - y0) * t]) for t in (0.04 + row * 0.47, 0.5 + row * 0.47))
                for e in range(3):
                    x0, x1 = -0.86 + e * 0.5747, -0.86 + (e + 1) * 0.5747
                    lift = 0.9 - 0.3 * row + rng.uniform(-0.12, 0.2)
                    pts = []
                    for p, h in ((a, lift + 0.5), (b, lift - 0.2)):
                        for x in (x0 + 0.02, x1 - 0.02):
                            for d in (0.02, h):
                                q = p + n * d
                                pts.append((x * p[0] * HALF, q[1], q[0]))
                    tip = a + (a - b) * 0.11 + n * 0.5  # each plate ends in a tooth
                    pts.append(((x0 + x1) / 2 * a[0] * HALF, tip[1], tip[0]))
                    one.hull(pts, tone(PALE if rng.random() < 0.16 else c[(k + e + row) % 2], 0.08))
            s.add(one, yaw=36 * k)
    return s


def swirl(deg, points, twist):
    """Points (radius, y) of a blade that is carried round as it goes out."""
    far = points[-1][0] or 1
    return [round_at(deg + twist * (r / far) ** 1.3, r, y) for r, y in points]


def blade(s, path, sizes, low, splinters, r):
    n = len(path) - 2

    def cold(i, k):  # deep almost to the point, so the crown stands out against a pale sky
        return shade(mix(low, PALE, (i / n) ** 1.7), (1.12, 0.72, 1.0, 0.62, 0.86, 1.2)[(k + i) % 6])
    limb(s, path, sizes, cold, 6, 0.62, ref=(0, 1, 0) if abs(path[-1][1] - path[0][1]) < 45 else (0.6, 0.1, 0.8))
    for k in range(splinters):
        i = 1 + k % (len(path) - 2)
        a, d = np.array(path[i]), np.array(path[i + 1]) - np.array(path[i])
        long = np.linalg.norm(d)
        side = np.cross(d / long, r.normal(size=3))
        shard(s, a + d * 0.1, a + d * r.uniform(0.7, 1.0) + side / np.linalg.norm(side) * long * r.uniform(0.32, 0.6), sizes[i] * 0.5, (FROST, PALE, SEA)[k % 3], 4, k)


def crown_low():
    """The explosion's skirt: ice thrown outwards and carried round by the storm, then stopped."""
    s, r = Shape(), np.random.default_rng(3)
    for k in range(10):
        far, up = r.uniform(0.82, 1.16), r.uniform(-4, 7)
        blade(s, swirl(36 * k, [(3, 86), (15, 89), (33 * far, 95 + up * 0.4), (54 * far, 105 + up), (74 * far, 116 + up * 2)], 38), [4, 7.6, 8.4, 5.6, 0], mix(SEA, DEEP, 0.45), 2, r)
    for k in range(10):
        blade(s, swirl(36 * k + 18, [(3, 88), (13, 100), (27, 116 + 5 * (k % 2)), (41, 136 + 9 * (k % 2)), (50 + 6 * (k % 3), 160 + 16 * (k % 2))], 40), [4, 7.6, 8.2, 5.4, 0], SEA, 2, r)
    return s


def crown_high(top):
    """Its heart: the spire, and six blades that were still climbing round it."""
    s, r = Shape(), np.random.default_rng(5)
    k = top / 220
    blade(s, [(0, 84 * k, 0), (1.5, 112 * k, 1), (-2.4, 146 * k, -1), (1.6, 182 * k, 1.4), (0, top, 0)], [7, 12.5, 11, 6.6, 0], mix(SEA, DEEP, 0.3), 6, r)
    for n in range(6):
        tall = (188, 166, 178, 158, 196, 170)[n] * k
        blade(s, swirl(60 * n + 9, [(3, 92), (9, 116), (15, 138), (19, tall - 14), (17, tall)], 46), [4.2, 7.4, 7.2, 4.8, 0], SEA, 2, r)
    return s


def crown_light():
    """Cold light in the crown's root, between the ribs."""
    s = Shape()
    for k in range(10):
        a, b = round_at(36 * k + 8, 5, 82), round_at(36 * k + 20, 12.6, 106)
        shard(s, a, b, 2.6, LIGHT, 4, k)
    return s.cylinder((0, 80.4, 0), 8.4, 3, shade(LIGHT, 0.8), 10, top=5)


def hung_debris():
    """What the explosion threw furthest: it hangs where it was when time stopped."""
    s, r = Shape(), np.random.default_rng(17)
    for k in range(32):
        p = round_at(r.uniform(0, 360), r.uniform(44, 82), r.uniform(74, 176))
        d = p * (1, 0, 1) / np.hypot(p[0], p[2]) * r.uniform(2, 7) + (0, r.uniform(-1, 5), 0)
        if k % 6 == 0:
            s.rock(p, np.array([1, 0.8, 1]) * r.uniform(5, 9), tone((SLATE, STONE)[k % 4 // 2], 0.1), k, 10)
        else:
            shard(s, p - d / 2, p + d * 1.3, r.uniform(1.4, 3.0), (PALE, FROST, SEA)[k % 3], 5, k)
    return s


def hall_inner():
    """Inside, fixed to the walls and roof: pilasters that run on as ribs, war cloths, and the smoke that froze on its way out."""
    s, r = Shape(), np.random.default_rng(23)
    for k in range(SIDES):
        one = Shape()
        limb(one, [(0, -0.05, 30.2), (0, 12, 29.4), (0, 28, 29.4), (0, 38, 28.8), (0, 49, 23.2), (0, 63, 14.6), (0, 76, 9)], [1.9, 1.5, 1.4, 1.5, 1.3, 1.1, 0.8], lambda i, j: tone(SLATE if j % 2 else DEEP, 0.05), 5, ref=(1, 0, 0))
        band(one, (0, 9, 29.6), 2.0, 1.2, sides=6)
        band(one, (0, 30, 29.3), 2.0, 1.2, sides=6)
        s.add(one, yaw=36 * k + 18)
        if k in (1, 2, 3, 7, 8, 9):
            for x in (-6.4, 6.4):
                cloth = Shape()
                for i, (a, b) in enumerate(((31, 24), (24, 17), (17, 11.5))):
                    z = (28.5, 28.0, 28.4, 27.9)[i:i + 2]
                    cloth.hull([(e * 1.7, y, q + d) for e in (-1, 1) for y, q in ((a, z[0]), (b, z[1])) for d in (0, 0.2)], (ACCENT[0], shade(ACCENT[0], 0.86), ROOFS[3])[i])
                cloth.hull([(e * 1.7, 11.5, 27.9 + d) for e in (-1, 1) for d in (0, 0.2)] + [(0, 8, 27.9 + d) for d in (0, 0.2)], METAL)
                cloth.box((0, 31.2, 28.5), (4.4, 0.6, 0.8), METAL)
                s.add(cloth, (0, 0, 0), yaw=36 * k + math.degrees(math.atan(x / 28.4)))
    for n in range(9):  # the frozen smoke
        a = round_at(n * 40, 5.4 * (n > 0), 78)
        low = 27 if n == 0 else 40 + 5.5 * (n * 5 % 7)
        limb(s, [a, a * (0.7, 1, 0.7) + (0.6, -9, 0), a * (0.42, 0, 0.42) + (-0.4, (78 + low) / 2 - 3, 0.5), (a[0] * 0.3, low, a[2] * 0.3)], [2.2, 2.0, 1.4, 0], lambda i, j, n=n: shade(mix(PALE, 0xD79A6A, (i - 1.2) * 0.5 if n == 0 else 0), (1, 0.87, 0.95, 0.9, 1.03)[(j + n) % 5]), 5)
    return s


def hearth():
    """The bowl of the only fire that burns, ringed by six tusks."""
    s = Shape()
    closed(s, [(5.6, 0), (8.3, 0), (8.0, 1.6), (7.3, 1.9), (7.6, 2.7), (6.0, 2.7), (5.7, 1.0)], lambda i, k: tone((FOOT, FOOT, STONE, METAL, METAL, EMBER, FOOT)[i], 0.07), 14)
    lathe(s, (0, 0, 0), [(6.0, 0.02), (5.9, 1.1), (2, 1.7)], lambda i, k: tone((FOOT, 0x4A2A22)[i], 0.12), 14)
    for k in range(6):
        a = 60 * k + 30
        limb(s, [round_at(a, 7.8, 0.4), round_at(a, 9.7, 3.4), round_at(a, 9.7, 6.6), round_at(a + 5, 8.2, 10.2)], [0.8, 0.8, 0.5, 0], tusk(3, 0.4), 5, ref=(0.3, 0.1, 0.95))
    for k in range(6):  # logs
        p = round_at(k * 60, 4.6, 1.3)
        s.beam(p, round_at(k * 60 + 160, 1.4, 3.4), 0.95, tone(WOOD, 0.12), 5)
    return s


def tongues(count, r, tall, seed, colors):
    """Living flame: curled tongues round a middle one, on y = 0."""
    s, g = Shape(), np.random.default_rng(seed)
    for k in range(count + 1):
        a, q = k * 360 / count + g.uniform(-9, 9), r * (0.62 if k % 2 else 0.95) * (k < count)
        h = tall * (1 if k == count else g.uniform(0.48, 0.78))
        w = r * (0.42 if k < count else 0.6)
        limb(s, [round_at(a, q * 0.7, 0), round_at(a + 8, q * 1.12, h * 0.26), round_at(a + 24, q * 0.8, h * 0.6), round_at(a + 52, q * 0.62 + 0.02, h)], [w * 0.6, w, w * 0.6, 0], lambda i, j, k=k: shade(colors[(k + j) % len(colors)], (1, 0.86, 0.94)[(i + j) % 3]), 5)
    return s


def arc_box(s, d0, d1, r0, r1, y0, y1, color):
    return s.hull([round_at(d, r, y) for d in (d0, d1) for r in (r0, r1) for y in (y0, y1)], color)


def table():
    """A sixth of a ring round the hearth, laid for a feast. Its middle is towards +Z; the origin is the hearth's."""
    s, r = Shape(), np.random.default_rng(9)
    for k in range(5):
        a, b = -28 + k * 11.2, -28 + (k + 1) * 11.2
        arc_box(s, a + 0.1, b - 0.1, 15.9, 19.3, 2.95, 3.4, tone(WOOD, 0.08))
        arc_box(s, a, b, 16.8, 18.4, 3.38, 3.5, ACCENT[0] if k % 2 else shade(ACCENT[0], 0.88))
    arc_box(s, -28.4, -26, 15.7, 19.5, 2.8, 3.52, METAL)
    arc_box(s, 26, 28.4, 15.7, 19.5, 2.8, 3.52, METAL)
    for d in (-23, 0, 23):
        limb(s, [round_at(d, 17.6, 0), round_at(d, 17.6, 1.6), round_at(d, 17.6, 3)], [1.5, 0.75, 1.3], tone(DEEP, 0.05), 6)
    for k in range(8):
        d, q = -24 + k * 6.8, 16.4 if k % 2 else 18.8
        p = round_at(d, q, 3.4)
        s.cylinder(p, 0.32, 0.8, (METAL, PALE, STONE)[k % 3], 5, top=0.4)
    for d in (-14, 10):
        p = round_at(d, 17.6, 3.5)
        lathe(s, p, [(0.7, 0), (1.35, 0.3), (1.2, 0.36)], METAL, 8)
        s.rock(p + (0, 0.7, 0), (1.7, 1.1, 1.3), (0x8A4B2C, 0xB98A4E)[d > 0], int(d) + 30, 9)
    return s


def curved_bench(r0, r1):
    s = Shape()
    for k in range(4):
        a, b = -26 + k * 13, -13 + k * 13
        arc_box(s, a + 0.15, b - 0.15, r0, r1, 1.55, 1.95, tone((WOOD, SLATE)[k % 2], 0.07))
    for d in (-21, 0, 21):
        arc_box(s, d - 1.6, d + 1.6, r0 + 0.25, r1 - 0.25, 0, 1.6, DEEP)
    return s


def throne():
    """The high seat, against the back wall: +Z is into the hall."""
    s = Shape()
    for k in range(3):
        s.hull([(x * (9.2 - k * 1.3), y, z) for x in (-1, 1) for y in (-0.05, 1.05 * (k + 1)) for z in (0, 6.2 - k * 1.5)] + [(x * (6.4 - k * 1.2), y, 7.4 - k * 1.5) for x in (-1, 1) for y in (-0.05, 1.05 * (k + 1))], tone((STONE, FROST, ROOFS[3])[k], 0.03))
    y = 3.15
    s.box((0, y + 1.1, 1.8), (4.6, 2.2, 2.8), DEEP).box((0, y + 2.35, 1.9), (4.2, 0.4, 2.7), ACCENT[0]).box((0, y + 6, 0.7), (4.6, 9, 0.9), SLATE, top=0.8)
    s.box((0, y + 5.6, 1.25), (3.2, 6.4, 0.35), ACCENT[0])
    for side in (-1, 1):
        s.box((side * 2.6, y + 2.9, 1.9), (0.8, 1.2, 3.2), METAL)
        limb(s, [(side * 2.4, y, 0.8), (side * 4.4, y + 6, 0.9), (side * 5.6, y + 12, 1.0), (side * 3.4, y + 17, 1.8), (side * 0.9, y + 20, 3.2)], [1.0, 1.15, 0.95, 0.6, 0], tusk(4, 0.3), 5)
        shard(s, (side * 1.4, y + 7, 0.6), (side * 2.6, y + 15.5, 0.4), 0.9, FROST, 5)
    return shard(s, (0, y + 8, 0.7), (0, y + 18, 0.6), 1.2, SEA, 5)


# ---------------------------------------------------------------- the middle of the town
def stopped_fall():
    """Water that fell out of nothing over the middle, struck the warmth under it, and stopped. Its lowest point hangs 26 studs up."""
    s, r = Shape(), np.random.default_rng(41)
    sides = 9
    rings = [[(0, 25.6, 0)]]
    for q, y in ((4.4, 28.4), (7.4, 32), (5.4, 38), (4.0, 44), (4.8, 51), (3.8, 57), (5.0, 62), (4.0, 66)):
        rings.append([round_at(40 * k + y * 1.6, q * r.uniform(0.72, 1.22), y + r.uniform(-1, 1)) for k in range(sides)])
    water = mix(SEA, LIGHT, 0.75)  # clearer and bluer than the hall's ice: this one was water
    loft(s, rings, lambda i, k: shade((water, mix(water, FROST, 0.35), SEA)[k % 3] if i < 7 else FROST, r.uniform(0.92, 1.08)))
    for k in range(9):  # the torn top
        a = round_at(40 * k, 3.0, 63)
        shard(s, a, a * (1.5, 1, 1.5) + (1.2, r.uniform(5, 13), 0.5), 1.5, (PALE, FROST)[k % 2], 4, k)
    for k in range(14):  # the splash: fins of water thrown up and out, each breaking into drops
        a, far = k * 360 / 14, (1.0, 0.76)[k % 2] * r.uniform(0.93, 1.08)
        path = [round_at(a, 2.4, 30), round_at(a, 9 * far, 30.6), round_at(a + 3, 16 * far, 35), round_at(a + 7, 21 * far, 43), round_at(a + 12, 22.5 * far, 52)]
        limb(s, path, [2.4, 3.6, 3.5, 2.1, 0], lambda i, j: shade(mix(water, PALE, (0, 0.05, 0.3, 1)[i]), (1.06, 0.84, 0.96, 0.9, 1.12)[j]), 5, 0.6, ref=(0, 1, 0.01))
        shard(s, path[2] + (0, 0.5, 0), round_at(a + 16, 24 * far, 40 + 4 * (k % 3)), 1.1, PALE, 4, k)
        for n in range(3):
            p = round_at(a + 14 + n * 5, (23 + n * 2.4) * far, 54 + n * 4.5 * far + r.uniform(-1.5, 1.5))
            s.hull([p + np.array(d) * (1.1 - 0.25 * n) for d in ((0.8, 0, 0), (-0.8, 0, 0), (0, 0, 0.8), (0, 0, -0.8), (0, 1.7, 0), (0, -0.9, 0))], (PALE, FROST)[n % 2])
    return s


def spark():
    """A piece of the hall's fire, under the stopped fall. y = 0 is its foot."""
    return tongues(7, 2.9, 9.4, 77, (WARM, EMBER, WARM))


def fire_ring(r=6.2, thick=0.7):
    """Binds the fire: hot metal, notched so that its turning shows."""
    s = Shape()
    closed(s, [(r - thick, -0.3), (r + thick * 0.4, -0.5), (r + thick, 0), (r + thick * 0.4, 0.5), (r - thick, 0.3)], lambda i, k: shade(METAL, (1, 0.84)[k % 2]), 20)
    for k in range(5):
        shard(s, round_at(72 * k, r - 1.4, 0), round_at(72 * k + 14, r + 2.6, 0.9), 0.75, (ACCENT[0], PALE)[k % 2], 4, k)
    return s


def lay(s, corners, top, color, down=0.8):
    """A thin stone whose corners follow the ground, this high over it."""
    return s.hull([(x, ground(x, z) + h, z) for x, z in corners for h in (top, -down)], color)


def ripples(middle):
    """The fall struck the ground too: its rings are still going out, in stone, warm in the middle and frosted at the edge."""
    s, base = Shape(), float(ground(*middle))
    for r, w, count, top, cs in ((5.4, 3.4, 10, 0.2, (mix(ACCENT[0], STONE, 0.6), STONE)), (10.8, 1.7, 16, 0.26, (STONE, WALLS[3])), (15.8, 2.6, 22, 0.2, (STONE, WALLS[3])), (21.6, 1.3, 32, 0.3, (WALLS[1], FROST)), (26.8, 2.5, 34, 0.18, (WALLS[2], STONE)), (32.4, 1.5, 44, 0.28, (PALE, FROST))):
        for k in range(count):
            t = [360 * (k + e) / count for e in (0.04, 0.96)]
            lay(s, [np.array(middle) + round_at(d, r + e, 0)[[0, 2]] for d in t for e in (-w / 2, w / 2)], top, tone(cs[k % 2], 0.07))
    s.verts = [(x - middle[0], y - base, z - middle[1]) for x, y, z in s.verts]
    return s


# ---------------------------------------------------------------- along the road
def lamp():
    """A rib bent over the road, holding a flame that does not flicker."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, -5), (1.8, 0.5), (1.5, 1.1), (1.1, 1.5)], lambda i, k: tone((FOOT, STONE, METAL)[i], 0.06), 6)
    limb(s, [(0, 0.8, -0.2), (0, 8, -1.2), (0, 13.8, 0), (0, 16, 3.4), (0, 14.4, 5.4)], [0.95, 0.8, 0.7, 0.5, 0], tusk(4, 0.6), 5, ref=(1, 0, 0))
    band(s, (0, 5.8, -1.1), 1.0, 0.9, sides=6)
    shard(s, (0.7, -2, 0.6), (1.6, 4.4, 1.2), 0.8, FROST, 4)
    shard(s, (-0.8, -2, 0.2), (-1.5, 3, 0.8), 0.7, SEA, 4)
    s.beam((0, 15.3, 3.5), (0, 13.9, 3.4), 0.22, METAL)
    for k in range(3):  # its cradle hangs from the hook
        limb(s, [round_at(120 * k, 0.2, 14.4), round_at(120 * k, 1.5, 11.6), round_at(120 * k, 0.2, 9.1)] + np.array([0, 0, 3.4]), [0.16, 0.26, 0.14], METAL, 3, ref=(0.3, 0.2, 0.9))
    return s


def brazier():
    """Waist high, for a flame twice the lamps'."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.6, -6), (2.5, 0.5), (1.4, 1.3), (1.1, 2.6), (2.9, 4.4), (3.1, 5.1), (2.5, 5.1), (1.4, 4.5)], lambda i, k: tone((FOOT, STONE, SLATE, DEEP, METAL, METAL, FOOT)[i], 0.06), 8)
    for k in range(4):
        limb(s, [round_at(90 * k + 45, 1.8, 0.4), round_at(90 * k + 45, 2.9, 3), round_at(90 * k + 45, 3.9, 6), round_at(90 * k + 50, 3.0, 9)], [0.6, 0.6, 0.45, 0], tusk(3, 0.4), 4, ref=(0.3, 0.1, 0.95))
    return s


def bench():
    """A slab on two tusks, with a red fur over it. Its back is to -Z."""
    s = Shape()
    s.box((0, 1.85, 0.1), (7.6, 0.55, 2.4), FROST).box((0, 1.5, 0.1), (7.2, 0.3, 2.0), SEA)
    s.box((-0.9, 2.2, 0.12), (3.4, 0.3, 2.7), ACCENT[0])
    for side in (-1, 1):
        s.box((side * 2.9, -1.4, 0.1), (1.2, 5.6, 1.9), DEEP)
        limb(s, [(side * 3.5, 0, -1.0), (side * 3.9, 2.4, -1.5), (side * 3.7, 4.6, -1.9), (side * 2.6, 6.2, -1.9)], [0.55, 0.55, 0.4, 0], tusk(3, 0.4), 4)
    for k, x in enumerate((-2.1, -0.7, 0.7, 2.1)):
        s.hull([(x + a, y, z) for a, y in ((-0.62, 2), (0.62, 2), (-0.55, 4.2 + 0.7 * (k % 2)), (0.5, 4.8 + 0.5 * (k % 2))) for z in (-1.7 - 0.1 * (y > 3), -1.25 - 0.3 * (y > 3))], tone((SLATE, STONE)[k % 2], 0.05))
    return s


def flag_post():
    """A war cloth caught in a gust that never finished: it stands out stiff from its pole."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.2, -6), (2.0, 0.6), (1.2, 1.6)], lambda i, k: tone((FOOT, STONE)[i], 0.06), 6)
    limb(s, [(0, 0.8, 0), (-0.5, 9, 0), (-0.2, 19, 0), (0.5, 27, 0), (2.4, 32.5, 0)], [1.0, 0.8, 0.65, 0.5, 0], tusk(4, 0.7), 5)
    band(s, (-0.3, 8, 0), 1.05, 1, sides=6)
    xs = [0.2, 2.6, 5.2, 7.8, 10.2]
    zs, tops, lows = [0, 1.3, -0.5, 1.5, 0.2], [26, 27.2, 26.4, 28, 27.4], [13, 14.6, 14.4, 17.2, 19.6]
    for i in range(4):
        for a, b, c in ((1.0, 0.86, METAL), (0.86, 0.3, ACCENT[i % 2] if i % 2 == 0 else shade(ACCENT[0], 0.86)), (0.3, 0.0, ROOFS[3])):
            pts = [(xs[j], lows[j] + (tops[j] - lows[j]) * t, zs[j] + d) for j in (i, i + 1) for t in (a, b) for d in (-0.12, 0.12)]
            s.hull(pts, c)
    s.hull([(x, y, z) for x, y, z in ((10.2, 27.4, 0.1), (10.2, 27.4, 0.3), (10.2, 19.6, 0.1), (10.2, 19.6, 0.3), (14.6, 26.4, -1.2), (13.4, 21.6, -0.9))], ROOFS[3])
    return s


def hung_snow(seed):
    """A flurry that stopped on its way down: flakes and a few splinters, none lower than 5 studs over y = 0."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(34):
        p, a, q = np.array([r.uniform(-15, 15), r.uniform(6, 34), r.uniform(-15, 15)]), r.uniform(0, 3.1), r.uniform(0.2, 0.42)
        u, v = np.array([math.cos(a), 0.3, math.sin(a)]) * q, np.array([-math.sin(a) * 0.4, 1, math.cos(a) * 0.4]) * q
        n = np.cross(u, v) / q * 0.25
        s.poly([p + u, p + v, p - u, p - v, p + n, p - n], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], PALE if k % 4 else FROST)
    for k in range(7):
        p = np.array([r.uniform(-13, 13), r.uniform(15, 36), r.uniform(-13, 13)])
        shard(s, p, p + (0.5, -r.uniform(2, 5), 0.3), r.uniform(0.3, 0.6), (PALE, FROST, SEA)[k % 3], 4, k)
    return s


# ---------------------------------------------------------------- where things may stand
class Town:
    """The planned lots, walls and roads, for keeping lamps and seats out of everyone's way."""

    def __init__(self):
        plan = ROOT / "assets/source/world/continent"
        self.plan = json.loads((plan / "rimeford.json").read_text(encoding="utf-8"))
        self.middle = np.array(self.plan["centre"][0], float)
        lines = [([(p[0] * 16, -p[1] * 16) for p in r["points"]], r["width"] / 2) for r in json.loads((plan / "places.json").read_text(encoding="utf-8"))["roads"].values()]
        self.main = min(lines, key=lambda r: min(np.hypot(p[0] - self.middle[0], p[1] - self.middle[1]) for p in r[0]))
        self.legs, self.used = [], []
        for t in json.loads((plan / "towns.json").read_text(encoding="utf-8")):
            if t["name"] == "Rimeford":
                lines += [(np.array(q["points"], float).reshape(-1, 2).tolist(), q["half"]) for q in t["streets"]]
        for pts, half in lines:
            for p, q in zip(pts, pts[1:]):
                if np.hypot(p[0] - self.middle[0], p[1] - self.middle[1]) < 520:
                    self.legs.append((*p, *q, half))
        self.legs = np.array(self.legs)

    def off_road(self, p):
        """Distance past the edge of the nearest road or street."""
        a, d = self.legs[:, :2], self.legs[:, 2:4] - self.legs[:, :2]
        t = np.clip(((np.array(p) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-6), 0, 1)
        return float((np.hypot(*(a + d * t[:, None] - p).T) - self.legs[:, 4]).min())

    def free(self, p, r):
        """Room round p for something this wide: off every road, lot and wall, and before nobody's door or counter."""
        if np.hypot(*(np.array(p) - self.middle)) < OPEN + r or self.off_road(p) < r + 0.8 or (r >= 3 and self.off_road(p) > BESIDE and paving(*p) > -min(r, 14)):
            return False
        for h in self.plan["lots"] + self.plan["landmark"]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            front = CLEAR_FRONT if h.get("kind") == "shop" else CLEAR_DOOR
            if abs(x) < h["wide"] / 2 + CLEAR_SIDE + r and -h["deep"] / 2 - CLEAR_SIDE - r < z < h["deep"] / 2 + front + r:
                return False
        blocks = [(w["at"], 12) for w in self.plan["walls"]] + [(g["at"], 46) for g in self.plan["gates"]]
        return all(np.hypot(p[0] - q[0], p[1] - q[1]) > d + r for q, d in blocks) and all(np.hypot(p[0] - q[0], p[1] - q[1]) > d + r + 2 for q, d in self.used)

    def along(self, step):
        """Points down the main road: place, direction, both every so many studs, nearest the middle first."""
        pts, out = np.array(self.main[0], float), []
        for p, q in zip(pts, pts[1:]):
            long = float(np.hypot(*(q - p)))
            out += [(p + (q - p) * t, (q - p) / long) for t in np.arange(0, 1, step / long)]
        return sorted((o for o in out if np.hypot(*(o[0] - self.middle)) < 420), key=lambda o: np.hypot(*(o[0] - self.middle)))


def outwards(item, middle):
    """The plan's yaw for a wall or gate, turned if need be so that +Z really leads away from the town."""
    a = math.radians(item["yaw"])
    d = np.array([math.sin(a), math.cos(a)])
    return item["yaw"] if d @ (np.array(item["at"]) - middle) > 0 else item["yaw"] + 180


def spot(at, yaw, x, z):
    """World point of a model's own (x, z)."""
    return np.array(at, float) + turn((x, 0, z), yaw)[[0, 2]]


# ---------------------------------------------------------------- the set
def main():
    kit, town = Set("city_rimeford_works"), Town()
    P, plan = town.middle, town.plan
    put = lambda mesh, at, yaw, y, **k: kit.place(mesh, at[0], at[1], yaw, y=y, **k)  # noqa: E731
    kit.mesh("FW_STILL_FLAME_GLOW", still_flame(), solid=False, effect="Lamp", emit=(0.2, 2.2, 0))

    # The wall. Every place takes the piece whose slope is nearest the land's, as low as it can stand without a gap under it.
    names = {}
    for n, slope in enumerate(SLOPES):
        for sign in ((1, -1) if slope else (1,)):
            for look in ((0, 1, 2) if not slope else (0,)):
                names[slope * sign, look] = f"FW_WALL_{'ABC'[look] if not slope else 'RISE' if sign > 0 else 'FALL'}{'' if not slope else f'_{n}'}"
    pieces = []
    for w in {tuple(w["at"]): w for w in plan["walls"]}.values():  # the plan closes its circle with the first piece again
        yaw = outwards(w, P)
        under = {(x, z): ground(*spot(w["at"], yaw, x, z)) for x in (-13, -6.5, 0, 6.5, 13) for z in (-4, 0, 4)}
        rise = (sum(under[13, z] for z in (-4, 0, 4)) - sum(under[-13, z] for z in (-4, 0, 4))) / 3 / 26
        slope = min({k for k, _ in names}, key=lambda k: abs(k - rise))
        y = max(under[x, 0] - slope * x for x in (-13, -6.5, 0, 6.5, 13))
        spare = min(h - slope * x for (x, z), h in under.items()) - (y - FOOT_DEEP)
        if spare < 6:
            print("SHORT FOOT", w["at"], round(spare, 1), flush=True)
        pieces.append(dict(at=np.array(w["at"]), yaw=yaw, y=y, slope=slope))
    used = {}
    for n, w in enumerate(pieces):
        w["mesh"] = names[w["slope"], (0, 1, 0, 2, 1)[n % 5] if not w["slope"] else 0]
        used[w["mesh"]] = 1
    for (slope, look), name in names.items():
        if name in used:
            kit.mesh(name, wall(slope, look))
    for w in pieces:
        put(w["mesh"], w["at"], w["yaw"], w["y"])

    # The great tusks, at every sixth joint and never beside an opening. The ends of the wall by a road are waves that rear up.
    kit.mesh("FW_FANG", fang())
    kit.fit("FW_FANG", "FW_STILL_FLAME_GLOW", (0, 26.2, 1), scale=2.6)
    kit.mesh("FW_WAVE_END", wave_end())

    def end(w, side):
        return spot(w["at"], w["yaw"], side * 13, 0), w["y"] + w["slope"] * side * 13
    count, ends = 0, []
    for w in pieces:
        for side in (-1, 1):
            e, y = end(w, side)
            other = [o for o in pieces if o is not w and np.hypot(*(o["at"] - w["at"])) < 30 and min(np.hypot(*(end(o, s)[0] - e)) for s in (-1, 1)) < 6]
            if not other:
                ends.append((w, side, e, y))
            elif side == -1:
                count += 1
                if count % 6 == 3:
                    o = other[0]
                    near = min((end(o, s) for s in (-1, 1)), key=lambda q: np.hypot(*(q[0] - e)))
                    put("FW_FANG", e, w["yaw"], max(y, near[1]) - 0.5)
    for w, side, e, y in ends:
        if any(np.hypot(*(e - g["at"])) < 60 for g in plan["gates"]):
            continue
        yaw = w["yaw"] + (0 if side > 0 else 180)
        p = spot(e, yaw, 3, 0)
        put("FW_WAVE_END", p, yaw, max(min(ground(*spot(p, yaw, x, 0)) for x in (-6, 0, 6)), y - 8))

    # The gate, always open.
    kit.mesh("FW_GATE_SIDE", gate_side())
    kit.mesh("FW_GATE_FALL", gate_fall(), solid=False)
    kit.fit("FW_GATE_SIDE", "FW_STILL_FLAME_GLOW", (26.4, 25.9, 0), scale=2.8)
    for g in plan["gates"]:
        yaw = outwards(g, P)
        base = max(ground(*spot(g["at"], yaw, x, 0)) for x in (-20, -10, 0, 10, 20))
        for t in (0, 180):
            put("FW_GATE_SIDE", g["at"], yaw + t, max(base, ground(*spot(g["at"], yaw + t, 24, 0))) - 0.4)
        put("FW_GATE_FALL", g["at"], yaw, base)

    # The Hearth hall.
    mark = plan["landmark"][0]
    H, yaw, floor = np.array(mark["at"]), mark["yaw"], mark["floor"] + 0.45
    low = mark["low"] - floor
    front = min(ground(*spot(H, yaw, x, z)) for x in (-12, 0, 12) for z in (39, 42, 45))
    kit.mesh("FW_HALL_FLOOR", hall_floor(low))
    kit.mesh("FW_HALL_STEPS", hall_steps(max(1, math.ceil((floor - front - 0.35) / 1.1))))
    kit.mesh("FW_HALL_WALL", hall_wall())
    kit.mesh("FW_HALL_LINTEL", hall_lintel())
    kit.mesh("FW_HALL_RIB", hall_rib())
    kit.mesh("FW_HALL_ROOF", hall_roof())
    kit.mesh("FW_HALL_DOOR", hall_door())
    kit.mesh("FW_HALL_WINDOW_GLOW", hall_windows(), solid=False)
    kit.mesh("FW_HALL_INNER", hall_inner(), solid=False)
    kit.mesh("FW_HALL_CROWN_LOW", crown_low(), solid=False)
    kit.mesh("FW_HALL_CROWN_HIGH", crown_high(mark["tall"]), solid=False)
    kit.mesh("FW_HALL_CROWN_GLOW", crown_light(), solid=False, effect="Glow")
    kit.mesh("FW_HALL_DEBRIS", hung_debris(), solid=False)
    kit.mesh("FW_HEARTH", hearth())
    kit.mesh("FW_HEARTH_FIRE_GLOW", tongues(9, 4.6, 12.5, 12, (WARM, WARM, EMBER)), solid=False, anim="Flicker", effect="Fire", emit=(0, 4, 0))
    kit.mesh("FW_HEARTH_HEART_GLOW", tongues(6, 2.6, 7.4, 13, (EMBER,)).add(tongues(5, 5.2, 3.4, 14, (EMBER,)), yaw=20), solid=False, anim="Pulse", effect="Embers", emit=(0, 7, 0))
    kit.mesh("FW_FIRE_RING", fire_ring(), solid=False, anim="Spin")
    kit.mesh("FW_TABLE", table())
    kit.mesh("FW_BENCH_INNER", curved_bench(13.3, 15.1))
    kit.mesh("FW_BENCH_OUTER", curved_bench(20.2, 22))
    kit.mesh("FW_THRONE", throne())
    for mesh in ("FLOOR", "STEPS", "LINTEL", "ROOF", "WINDOW_GLOW", "INNER", "CROWN_LOW", "CROWN_HIGH", "CROWN_GLOW", "DEBRIS"):
        put(f"FW_HALL_{mesh}", H, yaw, floor)
    for k in range(SIDES):
        put("FW_HALL_RIB", H, yaw + 36 * k + 18, floor)
        if k:
            put("FW_HALL_WALL", H, yaw + 36 * k, floor)
    for side in (-1, 1):
        put("FW_HALL_DOOR", spot(H, yaw, side * 8.3, 26.6), yaw + (140 if side < 0 else 40), floor)  # back along the next walls
    put("FW_HEARTH", H, yaw, floor)
    put("FW_HEARTH_FIRE_GLOW", H, yaw, floor + 1.4)
    put("FW_HEARTH_HEART_GLOW", H, yaw, floor + 1.3)
    put("FW_FIRE_RING", H, yaw, floor + 19, scale=1.2)
    for k in range(4):
        for mesh in ("FW_TABLE", "FW_BENCH_INNER", "FW_BENCH_OUTER"):
            put(mesh, H, yaw + 45 + 90 * k, floor)
    put("FW_THRONE", spot(H, yaw, 0, -28.4), yaw, floor)

    # The middle: the stopped fall, and the spark of the hearth under it.
    base = float(ground(*P))
    kit.mesh("FW_STOPPED_FALL", stopped_fall(), solid=False)
    kit.mesh("FW_SPARK_GLOW", spark(), solid=False, anim="Hover", effect="Fire", emit=(0, 3, 0))
    kit.mesh("FW_RIPPLES", ripples(P), solid=False)
    put("FW_STOPPED_FALL", P, 0, base + 2)
    put("FW_SPARK_GLOW", P, 0, base + 14)
    put("FW_FIRE_RING", P, 0, base + 16.4)
    put("FW_RIPPLES", P, 0, base)

    # Along the road and round the middle.
    kit.mesh("FW_LAMP", lamp())
    kit.fit("FW_LAMP", "FW_STILL_FLAME_GLOW", (0, 9.8, 3.4), scale=0.72)
    kit.mesh("FW_BRAZIER", brazier())
    kit.fit("FW_BRAZIER", "FW_STILL_FLAME_GLOW", (0, 4.7, 0), scale=1.7)
    kit.mesh("FW_BENCH", bench())
    kit.mesh("FW_FLAG", flag_post())
    kit.mesh("FW_SNOW", hung_snow(60), solid=False)
    for side in (-1, 1):  # two flames on the hall's own terrace
        put("FW_BRAZIER", spot(H, yaw, side * 17.6, 34.6), yaw, floor + 0.02)
    tally = {}

    def stand(mesh, p, r, yaw):
        """Only where there is room and the ground is near enough level, at the lowest ground under it."""
        if not town.free(p, r):
            return False
        under = [ground(p[0] + dx * r, p[1] + dz * r) for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        if max(under) - min(under) > 2.4:
            return False
        town.used.append((tuple(p), r))
        put(mesh, p, yaw, max(min(under), under[0] - 0.8))
        tally[mesh] = tally.get(mesh, 0) + 1
        return True
    about = lambda deg, r: P + round_at(deg, r, 0)[[0, 2]]  # noqa: E731
    apart = lambda taken, deg, least: all(abs((deg - o + 180) % 360 - 180) >= least for o in taken)  # noqa: E731
    seats, fires = [], []
    for r in (40, 44, 48):
        for deg in range(0, 360, 6):
            if apart(seats, deg, 17) and stand("FW_BENCH", about(deg, r), 4.4, deg + 180):
                seats.append(deg)
    for r in (39, 42, 45, 48, 52, 56, 60):
        for deg in range(0, 360, 6):
            if apart(fires, deg, 38) and stand("FW_BRAZIER", about(deg, r), 4.2, deg):
                fires.append(deg)
    lit, flown = [], []
    for p, d in town.along(5):
        for side in (-1, 1):
            n = np.array([-d[1], d[0]]) * side
            q = p + n * (town.main[1] + 3.4)
            if all(np.hypot(*(q - o)) > 58 for o in flown) and np.hypot(*(q - P)) > 60 and stand("FW_FLAG", q, 2.4, face(-n) + 90):
                flown.append(q)
            elif all(np.hypot(*(q - o)) > 46 for o in lit) and stand("FW_LAMP", q, 2.1, face(-n)):
                lit.append(q)
    for h in plan["lots"]:  # and one between every few houses away from the road
        for side in (-1, 1):
            q = spot(h["at"], h["yaw"], side * (h["wide"] / 2 + 6.6), h["deep"] / 2 + 1)
            if all(np.hypot(*(q - o)) > 66 for o in lit) and stand("FW_LAMP", q, 2.1, h["yaw"]):
                lit.append(q)
    snow = [(about(d, r), y) for d, r, y in ((20, 24, 3), (140, 26, 2), (255, 25, 4), (320, 64, 5))]
    snow += [(spot(H, yaw, x, z), y) for x, z, y in ((-34, 48, 8), (30, 50, 6))]
    for g in plan["gates"]:
        way = outwards(g, P)
        snow += [(spot(g["at"], way, x, z), 4) for x, z in ((-8, 30), (10, -30))]
    for n, (p, y) in enumerate(snow):
        put("FW_SNOW", p, 75 * n, ground(*p) + y)
    print("STANDING", tally, "wall", {m: sum(w["mesh"] == m for w in pieces) for m in used}, flush=True)
    kit.free(*kit.meshes)  # walls, gate and hall stand at heights worked out above, the rest at the lowest ground under them

    views(kit, town, H, yaw, floor)
    kit.finish()


def views(kit, town, H, yaw, floor):
    P, gate = town.middle, town.plan["gates"][0]
    at = np.array(gate["at"])
    eye = lambda p, up=5.5: (p[0], float(ground(*p)) + up, p[1])  # noqa: E731
    way = outwards(gate, P)
    gy = float(ground(*at))
    kit.view("gate", eye(spot(at, way, -4, 84)), (at[0], gy + 34, at[1]))
    kit.view("gate_in", eye(spot(at, way, -6, -64)), (at[0], gy + 32, at[1]))
    a = town.plan["walls"][8]
    q, w = np.array(a["at"]), outwards(a, P)
    kit.view("wall", eye(spot(q, w, 22, 52), 7), (q[0], a["high"] + 14, q[1]))
    kit.view("wall_in", eye(spot(q, w, -18, -44), 7), (q[0], a["high"] + 12, q[1]))
    b = max(town.plan["walls"], key=lambda o: o["high"] - o["low"])
    q, w = np.array(b["at"]), outwards(b, P)
    e = spot(q, w, 20, -150)
    kit.view("cliff", (e[0], b["high"] + 40, e[1]), (q[0], b["low"] + 10, q[1]))
    kit.view("hall", eye(spot(H, yaw, 118, 104), 8), (H[0], floor + 92, H[1]))
    f = spot(H, yaw, 2, 62)
    kit.view("hall_door", (f[0], floor + 5.5, f[1]), (H[0], floor + 17, H[1]))
    for name, x, z, up, look in (("inside", 5, 27, 15, 9), ("inside_seat", 0, -19, 9, 15), ("inside_table", 23.5, 3, 6, 5), ("inside_up", 12, 22, 5, 46)):
        f = spot(H, yaw, x, z)
        kit.view(name, (f[0], floor + up, f[1]), (H[0], floor + look, H[1]))
    kit.view("crown", (*(spot(H, yaw, -150, 120)[[0]]), floor + 110, spot(H, yaw, -150, 120)[1]), (H[0], floor + 112, H[1]))
    r = spot(P, 0, -70, 46)
    kit.view("middle", eye(r), (P[0], float(ground(*P)) + 26, P[1]))
    kit.view("middle_above", (P[0] + 40, float(ground(*P)) + 105, P[1] + 95), (P[0], float(ground(*P)) + 14, P[1] - 14))
    j = np.array([-468.0, -4342.0])
    kit.view("far_side", eye(np.array([-520.0, -4300.0]), 8), (j[0], float(ground(*j)) + 30, j[1]))
    kit.view("whole", (P[0] - 380, floor + 215, P[1] + 330), (P[0] - 40, floor - 10, P[1] - 30))
    kit.view("far", (at[0] - 230, gy + 12, at[1] + 60), (H[0], floor + 60, H[1]))


if __name__ == "__main__":
    main()
