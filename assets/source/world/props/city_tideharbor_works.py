"""Tideharbor's works: the sea wall and the wave it holds back, the parted wave over the road, the lighthouse, the ship moored in the
air with its quay and gangway, the harbour square with the tide clock, the tide stair, and what stands along the streets. The houses are
another set.

The town's own force is tides that stay where they are put. The sea is four hundred studs below, but one great tide came up here and
never left: it stands against the wall with its crest curled over it, climbs the lighthouse, carries a ship, and lies in steps down the
hill. So water here is a solid shape, dark at the foot and torn into foam claws at the lip, and everything built is shell, sail or bone-white
stone.

Where things stand comes from continent/tideharbor.json, and the roads from places.json. What has no place of its own there (lamps,
pools, the square, the stair, the crane) finds free ground by itself, so the script still works when the plan is rerun.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
from prop_tools import ROOT, Set, Shape, ground
from city_wayhaven import hoop
from town_wayhaven import lathe, shade, star

P = TOWNS["tideharbor"]
PALE, WALLS, ROOFS, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "WALLS", "ROOFS", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
CORAL, AMBER = P["ACCENT"]
TERRA, SLATE, TEAL = ROOFS[:3]
FOAM, AQUA, BLUSH = 0xEDF2E8, 0x74BDBF, 0xE58F7C
SEA = (0x1D3A55, DEEP, 0x26607C, 0x2F7E93, 0x4B9FAC, AQUA)  # from the foot of a wave to just under its foam
WIDE = 28.6  # a piece of sea wall: a little more than its place, so that no wedge of light shows on the outside of the curve
rng = np.random.default_rng(61)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def sea(k):
    """Water, 0 at the foot of a wave to 1 under its foam."""
    return tone(SEA[min(len(SEA) - 1, max(0, int(k * len(SEA))))], 0.045)


# ---------------------------------------------------------------- solids
def close(s, pts, faces, colors):
    """Adds a closed solid, dropping faces with no area and turning all of them outwards."""
    p, keep, cols = [np.array(q, float) for q in pts], [], []
    for f, c in zip(faces, colors):
        a, b, d = (p[i] for i in f)
        if np.linalg.norm(np.cross(b - a, d - a)) > 1e-4:
            keep.append(f)
            cols.append(c)
    middle = sum(p) / len(p)
    if sum(np.dot(p[a] - middle, np.cross(p[b] - middle, p[d] - middle)) for a, b, d in keep) < 0:
        keep = [f[::-1] for f in keep]
    return s.poly(p, keep, cols)


def loft(s, outer, inner, color):
    """A bent sheet with thickness. outer and inner are stations of matching rows of points; color takes (station, row, which)."""
    m, n = len(outer), len(outer[0])
    pts = [p for row in outer for p in row] + [p for row in inner for p in row]
    faces, cols = [], []

    def quad(a, b, c, d, col):
        faces.extend(((a, b, c), (a, c, d)))
        cols.extend((col, col))

    def at(i, j, k):
        return k * m * n + i * n + j
    for i in range(m - 1):
        for j in range(n - 1):
            quad(at(i, j, 0), at(i + 1, j, 0), at(i + 1, j + 1, 0), at(i, j + 1, 0), color(i, j, "outer"))
            quad(at(i, j, 1), at(i, j + 1, 1), at(i + 1, j + 1, 1), at(i + 1, j, 1), color(i, j, "inner"))
        quad(at(i, 0, 0), at(i, 0, 1), at(i + 1, 0, 1), at(i + 1, 0, 0), color(i, 0, "edge"))
        quad(at(i, n - 1, 0), at(i + 1, n - 1, 0), at(i + 1, n - 1, 1), at(i, n - 1, 1), color(i, n - 2, "edge"))
    for j in range(n - 1):
        quad(at(0, j, 0), at(0, j + 1, 0), at(0, j + 1, 1), at(0, j, 1), color(0, j, "end"))
        quad(at(m - 1, j, 0), at(m - 1, j, 1), at(m - 1, j + 1, 1), at(m - 1, j + 1, 0), color(m - 2, j, "end"))
    return close(s, pts, faces, cols)


def tube(s, rings, color):
    """A solid through closed rings of matching points. color takes (ring, side)."""
    m, n = len(rings), len(rings[0])
    pts, faces, cols = [p for r in rings for p in r], [], []
    for i in range(m - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
            cols += [color(i, k)] * 2
    for i, turn_ in ((0, True), (m - 1, False)):
        pts.append(np.mean([np.array(p, float) for p in rings[i]], 0))
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((b, a, len(pts) - 1) if turn_ else (a, b, len(pts) - 1))
            cols.append(color(min(i, m - 2), k))
    return close(s, pts, faces, cols)


def limb(s, points, radii, color, sides=4, flat=1.0):
    """A bent, tapering rod: masts, claws, coral, spines. color is one value or takes (piece, side). flat squeezes it sideways."""
    p = [np.array(q, float) for q in points]
    rings, side = [], None
    for k, q in enumerate(p):
        way = p[min(k + 1, len(p) - 1)] - p[max(k - 1, 0)]
        way /= np.linalg.norm(way)
        ref = side if side is not None else np.cross(way, (0, 0, 1) if abs(way[2]) < 0.8 else (1, 0, 0))
        side = ref - way * np.dot(ref, way)
        side /= np.linalg.norm(side)
        up = np.cross(way, side)
        rings.append([q + (side * math.cos(t) + up * math.sin(t) * flat) * max(radii[k], 0.03) for t in (2 * math.pi * (i + 0.5) / sides for i in range(sides))])
    return tube(s, rings, color if callable(color) else lambda i, k: shade(color, 1 - 0.07 * (k % 2)))


def block(s, x, y, z, color, slope=(0, 0)):
    """A box by its limits; slope moves its two top edges along Z."""
    return s.hull([(a, h, b + (slope[i] if k else 0)) for a in x for k, h in enumerate(y) for i, b in enumerate(z)], color)


def courses(s, x, y, z, high, count, color, spread=0.07, rise=0.4):
    """Blocks on a wall that faces +Z at z, or -Z when rise is negative. No two stand out alike."""
    n = max(1, round((y[1] - y[0]) / high))
    tall = (y[1] - y[0]) / n
    for row in range(n):
        cuts = [0, *(np.linspace(0, 1, count + 1)[1:-1] + (0.25 if row % 2 else -0.25) / count + rng.uniform(-0.05, 0.05, count - 1) / count), 1]
        for a, b in zip(cuts, cuts[1:]):
            l, r = x[0] + (x[1] - x[0]) * a + 0.1, x[0] + (x[1] - x[0]) * b - 0.1
            low, top, q, c, e = y[0] + row * tall + 0.1, y[0] + (row + 1) * tall - 0.1, z + rise * rng.uniform(0.35, 1), tone(color, spread), 0.16
            back = [(l, low, z), (r, low, z), (r, top, z), (l, top, z)]
            front = [(l + e, low + e, q), (r - e, low + e, q), (r - e, top - e, q), (l + e, top - e, q)]
            faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            s.poly(back + front, faces if rise > 0 else [f[::-1] for f in faces], [c, shade(c, 0.88), shade(c, 0.95), shade(c, 1.05), shade(c, 0.95)])
    return s


def claw(s, at, way, long, thick, hook=0.55, color=FOAM):
    """One finger of foam: out along `way`, then hooked down. This is what makes a wave read as a wave from far off."""
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    down = np.array((0, -1, 0))
    points = [at - way * long * 0.25, at + way * long * 0.45, at + way * long * 0.8 + down * long * hook * 0.4, at + way * long * 0.86 + down * long * hook]
    return limb(s, points, (thick, thick * 0.8, thick * 0.45, 0.04), lambda i, k: tone(color, 0.03), 3)


def drops(s, points, size=0.6):
    """Spray that stopped in the air."""
    for x, y, z in points:
        r = size * rng.uniform(0.6, 1.3)
        s.hull([(x + r, y, z), (x - r, y, z), (x, y + r * 1.4, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)], tone(FOAM if rng.random() < 0.6 else AQUA, 0.04))
    return s


def coral(s, at, high, color, seed=0, arms=4):
    """A branching growth of coral."""
    r, at = np.random.default_rng(seed), np.array(at, float)
    for k in range(arms):
        a = 2 * math.pi * (k + r.uniform(-0.25, 0.25)) / arms
        way = np.array((math.sin(a), 0, math.cos(a)))
        h, lean = high * r.uniform(0.65, 1), high * r.uniform(0.28, 0.5)
        elbow, tip = at + way * lean * 0.55 + (0, h * 0.45, 0), at + way * lean + (0, h, 0)
        limb(s, [at - (0, 0.8, 0), elbow, tip], (high * 0.085, high * 0.07, high * 0.045), lambda i, j: shade(color, 0.82 + 0.16 * i + 0.05 * (j % 2)), 4)
        for side in (-1, 1):
            b = a + side * 1.1
            limb(s, [elbow, elbow + np.array((math.sin(b) * h * 0.2, h * 0.16, math.cos(b) * h * 0.2)), elbow + np.array((math.sin(b) * h * 0.24, h * 0.36, math.cos(b) * h * 0.24))],
                 (high * 0.055, high * 0.05, high * 0.035), lambda i, j: shade(color, 0.98 + 0.12 * i), 3)
    return s


# ---------------------------------------------------------------- the sea wall: y = 0 is the wall walk, +Z faces the sea
def sea_wall(kind):
    s, h = Shape(), WIDE / 2
    block(s, (-h, h), (-48, -21), (-8.2, 9), FOOT, (1.4, -1.6))
    block(s, (-h, h), (-21, -19.6), (-7.2, 7.8), PALE, (0.3, -0.3))
    block(s, (-h, h), (-19.6, -1.3), (-6.2, 6.4), shade(STONE, 0.92), (1.0, -1.2))
    for row, (y0, y1) in enumerate(((-19.4, -14.6), (-14.4, -10), (-9.8, -5.8))):  # inside face, its lean followed row by row
        courses(s, (-10.4, h - 0.2), (y0, y1), -5.95 + 0.055 * (y0 + 19.6), 6, 4 - row % 2, PALE, 0.06, -0.5)
    courses(s, (-10.4, h - 0.2), (-19.2, -10.4), 5.75, 4.4, 3, PALE, 0.07, 0.75)
    block(s, (-h, h), (-5.6, -4.8), (-6.0, 5), METAL)
    block(s, (-h, h), (-1.3, 0), (-4.6, 3.6), tone(WALLS[0], 0.03))  # the walk
    block(s, (-h, h), (-1.9, 1), (-6.5, -4.6), PALE, (-0.2, 0))
    block(s, (-h, h), (-1.3, 3.0), (3.6, 5.2), PALE)
    if kind == "A":  # two fins cut like sails lean against the inner face
        for x, c in ((-4.4, CORAL), (5.6, TERRA)):
            s.hull([(x + a, y, z) for a in (-0.9, 0.9) for y, z in ((-34, -11.6), (-20, -10.8), (-34, -5), (-3.4, -5), (-9, -7.6))], PALE)
            s.hull([(x + a, y, z) for a in (-1.15, 1.15) for y, z in ((-18.6, -9.4), (-9.6, -7.2), (-6.6, -6.2), (-18.6, -6.2))], c)
    else:  # a great round shell, with water that ran out of it once and stayed
        s.cylinder((1.6, -11.6, -7.4), 4.6, 2.2, PALE, 10, pitch=90)
        s.cylinder((1.6, -11.6, -7.7), 3.5, 2.2, DEEP, 10, pitch=90)
        s.add(star(3.3, (METAL, shade(METAL, 0.8)), 8, 0.4, 0.5, flat=False), (1.6, -11.6, -7.7), 180)
        rows = [((1.6, -12.6, -7.4), 1.3), ((1.6, -13.4, -9.6), 1.5), ((1.6, -17, -10.8), 1.7), ((1.6, -22, -11), 2.1), ((1.6, -30, -10.8), 2.9)]
        limb(s, [p for p, _ in rows], [r for _, r in rows], lambda i, k: sea(0.95 - 0.2 * i), 5, 0.6)
    # The pier at the joint: taller than either neighbour, so a step in the wall ends against it.
    block(s, (-16.6, -10.8), (-48, -19), (-9, 9.6), FOOT, (1.2, -1.6))
    block(s, (-16.2, -11.2), (-19, 5.4), (-7.4, 7.6), tone(PALE, 0.02), (0.8, -1.4))
    block(s, (-16.6, -10.8), (5.4, 6.8), (-7.2, 6.8), METAL, (0.4, -0.4))
    limb(s, [(-13.7, 6.6, 1), (-13.7, 10.5, 2.2), (-13.7, 15, 1.4), (-13.7, 19.5, -2.6)], (3.2, 2.6, 1.7, 0.1), lambda i, k: (PALE, tone(PALE), CORAL)[i] if k % 2 else (STONE, PALE, CORAL)[i], 6, 0.62)
    return s


CREST = (((9.0, -9.5), (8.9, -3), (8.8, 3), (7.6, 8.4), (4.0, 12.6), (-0.8, 14.0), (-5.0, 12.8), (-8.4, 9.6)),
         ((5.5, -9.5), (5.4, -3), (5.35, 3.2), (4.0, 7.4), (1.6, 9.9), (-1.8, 10.9), (-5.0, 10.5), (-8.2, 9.2)))


def crest(seed):
    """The tide that stands against the wall, its lip curled over the walk. Its ends keep one height, so two pieces meet."""
    s, r, outer, inner, m = Shape(), np.random.default_rng(seed), [], [], 11
    h = WIDE / 2 + 0.1
    lift = [0.0] + list(r.uniform(-1.4, 2.6, m - 2)) + [0.0]
    lift = [lift[0], *[(lift[i - 1] + 2 * lift[i] + lift[i + 1]) / 4 for i in range(1, m - 1)], lift[-1]]
    drip = [0.0] + list(r.uniform(-5.5, 1.5, m - 2)) + [0.0]
    for i in range(m):
        x = -h + 2 * h * i / (m - 1)
        for rows, side in ((outer, CREST[0]), (inner, CREST[1])):
            row = []
            for j, (z, y) in enumerate(side):
                k = max(0.0, (y - 3) / 11)
                swell = 0.9 * math.sin(i * 2.3 + seed) if side is CREST[0] and 0 < j < 5 and 0 < i < m - 1 else 0
                row.append((x + 0.25 * lift[i] * (j == 7), y + lift[i] * k + (drip[i] if j == 0 else 0), z + swell - (0.55 * lift[i] if j > 4 else 0)))
            rows.append(row)

    def color(i, j, which):
        if which == "inner":
            return sea((0.25, 0.3, 0.45, 0.62, 0.75, 0.88, 0.97)[j]) if j < 6 else tone(FOAM, 0.03)
        if which == "edge" or which == "outer" and j >= 5:
            return tone(FOAM, 0.03)
        return sea((0.2 + 0.15 * (i % 2), 0.4 + 0.15 * (i % 2), 0.55 + 0.2 * (i % 3 == 0), 0.7 + 0.2 * (i % 3 == 0), 0.95)[min(j, 4)])
    loft(s, outer, inner, color)
    for i in range(1, m - 1):  # claws at the lip, long and short
        p, long = np.array(outer[i][7]), (4.6 if i % 2 else 3.0) * r.uniform(0.85, 1.2)
        claw(s, p + (0, 0.1, 0.3), (r.uniform(-0.35, 0.35), 0.05, -1), long, 1.0 if i % 2 else 0.7)
    for i in (2, 5, 8):  # a second row, thrown up off the back
        claw(s, np.array(outer[i][4]) + (0, -0.4, 0.2), (r.uniform(-0.3, 0.3), 1.1, 0.1), 3.4 * r.uniform(0.8, 1.2), 0.9, -0.1)
    return drops(s, [(r.uniform(-12, 12), r.uniform(15, 20), r.uniform(-8, 3)) for _ in range(1)], 0.8)


def wall_light():
    """A line of light on the parapet, under the curl. It is seen from the town and lights the walk."""
    return block(Shape(), (-10.4, 13.6), (1.5, 2.1), (3.35, 3.7), LIGHT)


def bastion():
    """Closes a run of the wall. A shell turned upright; a lamp stands on it."""
    s = Shape()
    rings = [(9.6, -48), (8.8, -20), (9.2, -19.4), (9.2, -18), (7.6, -17), (7.0, -4), (7.4, 1), (8.8, 5), (8.8, 6.6), (7.4, 6.8)]
    lathe(s, (0, 0, 0), rings, lambda i, k: (FOOT, METAL, METAL, METAL)[i] if i < 4 else METAL if i == 7 else tone(PALE, 0.05) if (k + i) % 3 else tone(WALLS[0], 0.05), 12)
    turns = 11
    for k in range(turns * 2):  # shell ribs wind up it
        a, t = 2 * math.pi * k / 11, k / (turns * 2)
        q = 7.2 + 0.4 * math.sin(math.pi * t)
        s.hull([(math.sin(b) * (q + d), -16.6 + 21 * u + e, math.cos(b) * (q + d)) for b, u in ((a, t), (a + 2 * math.pi / 11, t + 1 / (turns * 2))) for d, e in ((-0.4, -0.9), (-0.4, 0.9), (0.75, 0))], CORAL if k % 4 == 0 else tone(TERRA, 0.05))
    for k in range(7):
        a = 2 * math.pi * (k + 0.5) / 7
        o = np.array((math.sin(a), 0, math.cos(a)))
        limb(s, [o * 7.6 + (0, 4, 0), o * 9.9 + (0, 8, 0), o * 9.6 + (0, 12, 0), o * 7.2 + (0, 15.4, 0)], (1.5, 1.3, 0.8, 0.08), lambda i, j: (PALE, tone(PALE), CORAL)[i], 5)
    return s


def parted():
    """Half of the wave that stands open over the road. It rises out of the end of the wall and leans along +X."""
    s, r = Shape(), np.random.default_rng(5)
    line = [(-3, -36, 10, 9.5), (-3.4, -18, 9.6, 8.4), (-2.6, -4, 9, 7.6), (0, 8, 8.4, 7.2), (4, 18, 7.6, 6.8), (10.5, 26.4, 6.4, 6.2), (18.5, 30.6, 5, 5.4), (26.5, 30, 3.4, 4.2), (32.4, 25.4, 2, 2.9), (35, 19.6, 0.7, 1.3)]
    line = [(x, y, t * 1.35, w * 1.3) for x, y, t, w in line]
    pts = np.array([(x, y) for x, y, *_ in line], float)
    outer, inner = [], []
    for k, (x, y, thick, wide) in enumerate(line):
        d = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
        d /= np.linalg.norm(d)
        n = np.array((-d[1], d[0]))  # out of the back of the wave
        wave = 0.5 * math.sin(k * 1.9)
        outer.append([(x + n[0] * t, y + n[1] * t, z) for t, z in ((-0.1 * thick, -wide), (0.34 * thick + wave, -wide * 0.55), (0.5 * thick, 0), (0.34 * thick - wave, wide * 0.55), (-0.1 * thick, wide))])
        inner.append([(x + n[0] * t, y + n[1] * t, z) for t, z in ((-0.2 * thick - 0.1, -wide * 0.98), (-0.42 * thick, -wide * 0.5), (-0.5 * thick, 0), (-0.42 * thick, wide * 0.5), (-0.2 * thick - 0.1, wide * 0.98))])

    def color(i, j, which):
        if i > 6 and which != "inner":
            return tone(FOAM, 0.03)
        if which == "edge":
            return tone(FOAM, 0.04) if i > 3 else sea(0.85)
        return sea(i / 9 + (0.28 if which == "inner" else 0) + (0.14 if (i + j) % 3 == 0 else 0))
    loft(s, outer, inner, color)
    for k in range(3, 9):  # foam torn off both edges and the back
        for side in (0, 4):
            claw(s, outer[k][side], (0.8, 0.35, (side - 2) * 0.45), 4.8 + 0.4 * k, 1.25, 0.5)
        if k > 4:
            claw(s, np.array(outer[k][2]) - (0, 0.4, 0), (-0.35, 1, r.uniform(-0.5, 0.5)), 4.4, 1.2, -0.1)
    for z in (-1, 0, 1):
        claw(s, np.array(outer[9][2]) + (0, 0.6, z), (0.35, -1, z * 0.5), 4.6, 0.9, 0.2)
    for k in range(9):  # and off its foot, against the wall's end
        a = math.pi * (0.55 + 0.9 * k / 8)
        claw(s, (-3 + math.sin(a) * -8, -13 + (k % 3), math.cos(a) * 8.4), (math.sin(a) * -1, 1.4, math.cos(a)), 5, 1.4, 0.3)
    return drops(s, [(r.uniform(4, 36), r.uniform(33, 41), r.uniform(-6, 6)) for _ in range(9)], 0.8)


# ---------------------------------------------------------------- the lighthouse: y = 0 is its floor, the door faces +Z
OUT_R, IN_R = 16.4, 13.4
HEAD, CUP, LAMP = 19.6, 69, 86  # where the shell starts and ends above the room, and the middle of the lamp


def arc(s, a0, a1, r0, r1, y0, y1, color, slope=0.0):
    """A block of a round wall between two angles in degrees; slope moves its outer top edge."""
    return s.hull([(math.sin(math.radians(a)) * (r + (slope if (y == y1 and r == r1) else 0)), y, math.cos(math.radians(a)) * (r + (slope if (y == y1 and r == r1) else 0))) for a in (a0, a1) for r in (r0, r1) for y in (y0, y1)], color)


def light_floor(drop, steps):
    """The footing, floor and steps. drop is how far the footing goes down."""
    s = Shape()
    lathe(s, (0, 0, 0), [(17.6, -drop), (17.2, -4), (17.8, -3.2), (17.8, -1.6), (17.0, -1.2), (17.0, 0)], lambda i, k: FOOT if i == 0 else METAL if i == 2 else tone(PALE, 0.04), 24)
    for n, (a, b, count) in enumerate(((0.3, 4, 6), (4, 8.6, 12), (8.6, 13.2, 18))):  # a floor laid in rings
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.12, b - 0.12) for y in (-0.2, 0.12)], tone((METAL, SLATE, WALLS[1])[n] if (k + n) % 3 else (METAL, TEAL, PALE)[n], 0.06))
    for k in range(steps):
        y = -1.0 * (k + 1)
        s.box((0, (y - drop) / 2, 16.2 + 2 * (k + 0.5) + 0.4), (14 + 2 * k, y + drop, 2.02), tone(PALE, 0.04))
    return s


def light_wall():
    """A sixth of the round room, with a porthole. Its middle faces +Z."""
    s = Shape()
    for a0, a1 in ((-30, -15), (-15, 0), (0, 15), (15, 30)):
        arc(s, a0, a1, IN_R, OUT_R - 0.6, 0, 17, tone(PALE, 0.02))
        for y0, y1 in ((0.2, 3.6), (3.8, 6), (12.4, 14.2)):
            arc(s, a0 + 0.5, a1 - 0.5, OUT_R - 0.7, OUT_R - 0.2 + rng.uniform(0, 0.3), y0, y1, tone(WALLS[0] if y0 < 3 else PALE, 0.06))
        arc(s, a0, a1, IN_R - 0.3, IN_R + 0.1, 0.1, 2.6, tone(SLATE, 0.05))  # panelling inside
        arc(s, a0, a1, IN_R - 0.45, IN_R + 0.1, 2.6, 3.1, METAL)
        arc(s, a0, a1, OUT_R - 0.7, OUT_R + 0.35, 14.4, 15.5, CORAL)
    for z, face in ((OUT_R - 1.0, 1), (IN_R + 0.35, -1)):  # porthole rims on both faces
        for k in range(9):
            t = [2 * math.pi * (k + e) / 9 for e in (0, 1)]
            s.hull([(math.sin(q) * r, 9 + math.cos(q) * r, z + d) for q in t for r in (2.6, 3.5) for d in (0, 1.5 * face)], METAL if k % 3 == 0 else tone(PALE, 0.03))
    for a in (-30,):  # one buttress a piece, cut like a sail
        b = math.radians(a)
        o, w = np.array((math.sin(b), 0, math.cos(b))), np.array((math.cos(b), 0, -math.sin(b))) * 0.8
        s.hull([o * q + (0, y, 0) + w * e for e in (-1, 1) for q, y in ((OUT_R - 1, 0.1), (17.7, 0.1), (17.6, 9), (OUT_R + 0.9, 15), (OUT_R - 1, 17))], tone(PALE, 0.02))
    return s


def light_jamb():
    """Beside the door: the piece between the first wall and the opening."""
    s = Shape()
    arc(s, -5.2, 5.2, IN_R, OUT_R - 0.5, 0, 17, tone(PALE, 0.02))
    arc(s, -4.2, 4.2, OUT_R - 0.7, OUT_R + 0.5, 0.1, 13.6, tone(CORAL, 0.03), -0.2)
    arc(s, -4.7, 4.7, OUT_R - 0.7, OUT_R + 0.8, 13.6, 14.6, METAL)
    return s


def light_lintel():
    s = Shape()
    for a in (-20, -10, 0, 10):
        arc(s, a, a + 10, IN_R, OUT_R - 0.6, 13, 17, tone(PALE, 0.03))
    for side in (-1, 1):  # a pointed hood of shell
        s.hull([(side * x, y, z) for x, y in ((0, 13.4), (5.4, 12.6), (6.6, 14.4), (0, 17.6)) for z in (15.2, 18)], tone(CORAL, 0.03))
        s.hull([(side * x, y, z) for x, y in ((0, 17.8), (6.7, 14.5), (7.6, 14.9), (0, 19.2)) for z in (15.2, 18.7)], METAL)
    return s


def shaft_radius(y):
    t = min(1.0, max(0.0, (y - HEAD) / (CUP - HEAD)))
    return 15.0 - 8.8 * t ** 0.8


def light_shaft():
    """The tower itself: one great sea shell, banded in coral, winding up to the cup that holds the lamp."""
    s, sides, rows = Shape(), 18, 7
    total = 5.6

    def rise(p):  # whorls get closer as they go up
        t = min(1.0, max(0.0, p / total))
        return HEAD + (CUP - HEAD) * (1.32 * t - 0.32 * t * t)
    lathe(s, (0, 0, 0), [(16.9, 17.0), (17.7, 17.8), (17.7, 19.2), (15.6, 20.6)], lambda i, k: (PALE, METAL, tone(TERRA))[i], 24)  # the ceiling of the room
    pts, faces, cols = [], [], []
    bulge = (0.86, 0.99, 1.1, 1.13, 1.09, 1.02, 0.93)
    for i in range(-rows, int(total * rows) + 2):
        for k in range(sides + 1):
            p = i / rows + k / sides
            a, y = 2 * math.pi * k / sides, rise(p)
            r = shaft_radius(y) * (bulge[i % rows] if 0 < p < total else 0.9)
            pts.append((math.sin(a) * r, y, math.cos(a) * r))
    for i in range(len(pts) // (sides + 1) - 1):
        kind = i % rows  # rows start a whole whorl early, so the count still fits
        for k in range(sides):
            a = i * (sides + 1) + k
            c = (METAL, CORAL, TERRA, PALE, PALE, WALLS[0], STONE)[kind]
            c = tone(c, 0.05)
            faces += [(a, a + 1, a + sides + 2), (a, a + sides + 2, a + sides + 1)]
            cols += [c, c]
    close(s, pts, faces, cols)
    for q in range(23):  # spines on the shoulder of each whorl
        p = 0.35 + q * 0.232
        y, a = rise(p), 2 * math.pi * (p - 2.5 / rows)
        r, long = shaft_radius(y) * 1.1, 5.2 - 0.12 * q
        o = np.array((math.sin(a), 0, math.cos(a)))
        limb(s, [o * (r - 0.8) + (0, y - 0.4, 0), o * (r + long * 0.5) + (0, y + long * 0.25, 0), o * (r + long * 0.72) + (0, y + long * 0.95, 0)], (1.25, 0.85, 0.06), lambda i, k: tone(PALE, 0.03) if i == 0 else CORAL, 5)
    lathe(s, (0, 0, 0), [(6.4, CUP - 4), (7.0, CUP - 2), (10.4, CUP + 1.4), (10.8, CUP + 2.4), (9.6, CUP + 2.5), (6, CUP + 0.9)], lambda i, k: (METAL, tone(PALE), METAL, PALE, SEA[3])[i], 16)
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        o = np.array((math.sin(a), 0, math.cos(a)))
        limb(s, [o * 8.6 + (0, CUP - 2, 0), o * 12.6 + (0, CUP + 1.6, 0), o * 13.8 + (0, CUP + 6, 0), o * 12.8 + (0, CUP + 9.6, 0)], (1.5, 1.2, 0.8, 0.08), lambda i, j: (PALE, tone(PALE), CORAL)[i], 5)
    return s


def light_tide():
    """The tide that climbed the tower: a ribbon round the shell, then one standing curl with the lamp in its eye."""
    s, m = Shape(), 34
    outer, inner = [], []
    for i in range(m):
        t = i / (m - 1)
        a = math.radians(165 + 560 * t)
        y = 1.5 + 25 * min(t / 0.29, 1) + max(0, t - 0.29) / 0.71 * (CUP - 27)
        r = max(shaft_radius(max(y, HEAD)) * 1.09, OUT_R + 0.9 if y < 22 else 0) + 0.5
        half = 3.4 - 1.3 * t + 0.5 * math.sin(i * 1.7)
        o = np.array((math.sin(a), 0, math.cos(a)))
        outer.append([o * (r + d) + (0, y + e, 0) for e, d in ((-half, 0.5), (-half * 0.4, 2.0), (half * 0.5, 2.3), (half * 1.1, 1.3))])
        inner.append([o * (r + d) + (0, y + e, 0) for e, d in ((-half, 0.0), (-half * 0.4, -0.4), (half * 0.5, -0.4), (half * 1.1, 0.5))])
    loft(s, outer, inner, lambda i, j, w: tone(FOAM, 0.03) if j == 2 and w != "inner" else sea(0.2 + 0.5 * i / m + 0.14 * j + 0.1 * (i % 3 == 0)))
    for i in range(2, m - 1, 2):  # foam along its upper edge, blown back
        claw(s, np.array(outer[i][3]) - (0, 0.5, 0), np.array(outer[i][3]) - np.array(outer[i + 1][3]) + (0, 2.6, 0), 3.4, 0.9, 0.1)
    for k in range(7):  # where it left the ground
        a = math.radians(118 + 15 * k)
        o = np.array((math.sin(a), 0, math.cos(a)))
        claw(s, o * 18 + (0, 0.4 + (k % 2), 0), o * 0.8 + (0, 1.2, 0), 5.4, 1.3, 0.5)
    # The curl. Angles run from straight below the lamp, round by +X, over the top and in under itself.
    table = [(-24, 13.5, 8.8, 5.0), (4, 16.0, 9.4, 7.4), (34, 18.8, 10.0, 8.8), (62, 21.4, 10.2, 9.4), (90, 23.0, 9.8, 9.2), (118, 23.4, 9.0, 8.4), (146, 22.6, 8.0, 7.4), (172, 21.4, 7.0, 6.4), (198, 20.0, 6.0, 5.4),
             (224, 18.2, 5.0, 4.5), (250, 16.4, 4.1, 3.6), (276, 14.4, 3.2, 2.7), (302, 12.6, 2.4, 1.9), (326, 11.2, 1.5, 1.0)]
    outer, inner = [], []
    for k, (deg, r, half, thick) in enumerate(table):
        a, flick = math.radians(deg), 0.7 * (k % 2)
        way = np.array((math.sin(a), -math.cos(a), 0))
        eye = np.array((0, LAMP, 0))
        outer.append([eye + way * (r + d) + (0, 0, z) for z, d in ((-half, -thick * 0.45), (-half * 0.6, -0.4 + flick), (0, 0), (half * 0.6, -0.4 - flick + 0.7), (half, -thick * 0.45))])
        inner.append([eye + way * (r - thick * d) + (0, 0, z) for z, d in ((-half, 0.55), (-half * 0.6, 0.85), (0, 1), (half * 0.6, 0.85), (half, 0.55))])

    def color(i, j, which):
        if i > 10 or which == "edge" and i > 1:
            return tone(FOAM, 0.03)
        return sea((0.62 if which == "inner" else 0.3) + 0.045 * i + (0.16 if (i + j) % 3 == 0 else 0))
    loft(s, outer, inner, color)
    for k in range(3, 13):
        a = math.radians(table[k][0])
        along = np.array((math.cos(a), math.sin(a), 0))
        for side in (0, 4):
            claw(s, outer[k][side], along * 1.0 + (0, 0, (side - 2) * 0.35), 6.6 - 0.2 * k, 1.6 - 0.06 * k, 0.35)
        if k % 2:  # spray thrown off its back
            claw(s, np.array(outer[k][2]) - np.array((math.sin(a), -math.cos(a), 0)) * 0.5, np.array((math.sin(a), -math.cos(a), 0)) - along * 0.8, 6, 1.5, 0)
    for z in (-0.7, 0.7):
        claw(s, np.mean(outer[13], 0), np.array((0.9, 0.2, z)), 3.6, 0.8, 0.3)
    r = np.random.default_rng(8)
    return drops(s, [(-r.uniform(8, 26), LAMP + r.uniform(8, 17), r.uniform(-7, 7)) for _ in range(8)], 0.8)


def light_lamp():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, -8), (3.6, -4.4), (5.6, 0), (3.6, 4.4), (0.1, 8)], lambda i, k: shade(WARM, (1.0, 1.14, 0.9)[k % 3]), 8)
    return s


def light_ring():
    """The lens frame that turns round the lamp."""
    s = hoop(7.6, 0.8, 8, METAL, sides=20)
    for k in range(4):
        a = math.pi / 2 * k
        o = np.array((math.sin(a), 0, math.cos(a)))
        limb(s, [o * 6.9, o * 6.2 + (0, 3.4, 0), o * 3.6 + (0, 6.6, 0)], (0.55, 0.5, 0.1), METAL)
        limb(s, [o * 6.9, o * 6.2 - (0, 3.4, 0), o * 3.6 - (0, 6.6, 0)], (0.55, 0.5, 0.1), METAL)
    return s


def light_windows():
    """Portholes of the room and slits in the shell, all of the lamp's own colour."""
    s = Shape()
    for a in range(60, 301, 60):
        one = Shape().cylinder((0, 9, IN_R - 0.65), 2.75, OUT_R - IN_R + 0.55, WARM, 9, pitch=90)
        s.add(one, yaw=a)
    return s


def light_room():
    """What the keeper needs: a desk with the log, shelves of charts, spare lenses, a stool, and the pipe of standing water that feeds the lamp."""
    s = Shape()
    lathe(s, (0, 0, -8), [(4.0, 0), (4.0, 1.6), (3.6, 2.3), (3.0, 2.3), (2.8, 1.5)], lambda i, k: METAL if i == 2 else SEA[4] if i == 3 else tone(PALE, 0.04), 12)
    rings = [[(math.sin(a) * r, y, -8 + math.cos(a) * r) for a in (2 * math.pi * k / 6 + y * 0.22 for k in range(6))] for y, r in ((1.2, 2.5), (3, 1.7), (6, 1.3), (9.5, 1.2), (13, 1.4), (15.4, 2.0), (16.9, 3.0))]
    tube(s, rings, lambda i, k: sea(0.35 + 0.1 * i + 0.15 * (k % 2)))
    lathe(s, (0, 0, -8), [(3.4, 15.9), (3.8, 16.3), (3.8, 16.95)], METAL, 12)
    # The desk.
    s.box((-8.6, 3.0, -0.6), (4.2, 0.5, 9), WOOD).box((-8.6, 3.45, -0.6), (3.8, 0.1, 8.6), shade(WOOD, 1.25))
    for z in (-4.4, 3.2):
        s.hull([(-8.6 + x, y, z + d) for d in (-0.4, 0.4) for x, y in ((-1.8, 0.1), (1.2, 0.1), (-1.9, 2.75), (1.9, 2.75))], shade(WOOD, 0.8))
    s.box((-8.4, 3.75, -1.2), (2.2, 0.5, 3), DEEP, yaw=12).box((-8.4, 4.05, -1.2), (2.0, 0.16, 2.8), FOAM, yaw=12)
    s.cylinder((-9, 3.5, 2.4), 0.9, 1.2, METAL, 8, 0.5).add(star(1.1, (METAL, PALE), 4, 0.3, 0.2), (-9, 4.75, 2.4))
    s.cylinder((-5.2, 0.1, -0.6), 1.1, 2, SLATE, 8, 1.3).cylinder((-5.2, 2.1, -0.6), 1.4, 0.4, CORAL, 8)
    # Shelves on the other side, with charts and spare lenses.
    for y in (0.6, 4.2, 7.8):
        s.box((10.2, y, -0.6), (2.6, 0.4, 9), WOOD)
        for k in range(5):
            z = -4.2 + k * 1.8
            if (k + int(y)) % 3 == 0:
                s.cylinder((10.2, y + 0.2, z), 0.8, 1.7, AQUA, 6, 0.3)
            else:
                s.box((10.2, y + 1.1, z), (1.7, 1.8, 1.1), (CORAL, SLATE, PALE, TEAL)[k % 4], pitch=(k % 2) * 8)
    for z in (-5.3, 4.1):
        s.box((10.2, 5, z), (2.8, 10, 0.4), shade(WOOD, 0.8))
    for k, (x, z) in enumerate(((-6.6, 7.6), (6.9, 7.4))):  # a coil of rope and a tub of floats by the door
        for j in range(3):
            lathe(s, (x, 0.12 + j * 0.75, z), [(1.9 - 0.25 * j, 0), (2.2 - 0.25 * j, 0.35), (1.9 - 0.25 * j, 0.7)], tone(METAL if k else WALLS[0], 0.05), 9)
    s.box((8.0, 2.6, 7.0), (1.2, 1.2, 1.2), CORAL, yaw=30, pitch=20)
    return s


# ---------------------------------------------------------------- the ship: y = 0 is the middle of her deck; bow is +1 or -1 along X
LONG, BEAM, KEEL = 50, 13, 15.5
RUN_FROM = -6.2  # where the gangway starts, from the middle of the wall


def hull_at(t):
    """Half width, deck height and depth of the hull at t, -1 (stern) to 1 (bow)."""
    wide = BEAM * (1 - max(0, t + 0.05) ** 2.4 * 0.97) * (1 - 0.3 * max(0, -t - 0.25) ** 1.4)
    return wide, 9.5 * max(0, abs(t) - 0.52) ** 1.35 * (1.5 if t > 0 else 1.3), KEEL * (1 - 0.72 * max(0, t) ** 2.6 - 0.42 * max(0, -t) ** 2.4)


def ship_hull(bow):
    s, n = Shape(), 21
    rings = []
    for i in range(n):
        t = -1 + 2 * i / (n - 1)
        w, top, deep = hull_at(t)
        x = bow * LONG * t
        lean = bow * 7 * max(0, t) ** 3
        half = [(w * 1.0, top, 1.0), (w * 1.06, top - deep * 0.16, 0.8), (w * 1.02, top - deep * 0.34, 0.6), (w * 0.86, top - deep * 0.55, 0.4), (w * 0.56, top - deep * 0.78, 0.2), (0.7, top - deep, 0)]
        rings.append([(x + lean * k, y, z) for z, y, k in half] + [(x + lean * k, y, -z) for z, y, k in half[::-1]])

    def color(i, k):
        k = k if k < 6 else 10 - k
        if k == 5:
            return FOOT if False else tone(WOOD)
        if k < 0:
            return tone(shade(WALLS[0], 0.96 + 0.05 * (i % 2)), 0.03)  # the deck
        return (CORAL, tone(PALE, 0.045), tone(PALE, 0.045), tone(SLATE, 0.05), tone(DEEP, 0.05))[k]
    tube(s, rings, color)
    for i in range(1, n - 1):  # a gold strake and ribs like a whale's
        t0, t1 = -1 + 2 * i / (n - 1), -1 + 2 * (i + 1) / (n - 1)
        for side in (-1, 1):
            q = []
            for t in (t0, t1):
                w, top, deep = hull_at(t)
                q += [(bow * (LONG * t + 7 * max(0, t) ** 3 * 0.8), top - deep * 0.16 + e, side * (w * 1.06 + d)) for e, d in ((-0.45, 0.02), (0.45, 0.02), (0, 0.6))]
            s.hull(q, METAL)
            if i % 2 == 0:
                w, top, deep = hull_at(t0)
                x = bow * (LONG * t0 + 7 * max(0, t0) ** 3 * 0.6)
                limb(s, [(x, top - deep * 0.18, side * (w * 1.05 + 0.2)), (x, top - deep * 0.36, side * (w * 1.02 + 0.5)), (x, top - deep * 0.58, side * (w * 0.84 + 0.6)), (x, top - deep * 0.82, side * (w * 0.5 + 0.5))], (0.75, 0.8, 0.75, 0.3), tone(PALE, 0.03), 4)
    # Raised decks fore and aft, reached by a few steps.
    for a, b, high in ((0.5, 0.9, 5), (-0.98, -0.56, 6)):
        cuts = np.linspace(a, b, 5)
        for t0, t1 in zip(cuts, cuts[1:]):
            q = [(bow * LONG * t, y, side * hull_at(t)[0] * 0.93) for t in (t0, t1) for side in (-1, 1) for y in (-1, high)]
            s.hull(q, tone(WALLS[0], 0.03))
            s.hull([(x, high + e, z * 1.05) for x, y, z in q if y > 0 for e in (0.02, 0.5)], tone(PALE, 0.02))
        edge = a if a > 0 else b
        for k in range(high):  # beside the foremast, or straight up to the wheel
            x, y = bow * (LONG * edge + (-1 if a > 0 else 1) * (0.7 + 1.6 * (high - 1 - k))), (high + 0.5) * (k + 1) / (high + 1)
            s.box((x, y / 2 - 0.5, 5.4 if a > 0 else 0), (1.66, y + 1, 6 if a > 0 else 8), tone(METAL if k == high - 1 else PALE, 0.03))
    # Bowsprit: a horn of the wave itself, bound in gold; and a stern swept up into a shell.
    w, top, _ = hull_at(1)
    limb(s, [(bow * 50, top - 4, 0), (bow * 62, top + 2, 0), (bow * 73, top + 9, 0), (bow * 78, top + 18, 0), (bow * 74, top + 24, 0), (bow * 69.5, top + 22, 0)], (2.6, 2.1, 1.7, 1.3, 0.9, 0.1), lambda i, k: METAL if i == 1 else tone(PALE, 0.03) if i < 4 else CORAL, 6)
    for k in range(7):
        a = math.radians(-54 + 18 * k)
        limb(s, [(-bow * 47, 5, math.sin(a) * 5), (-bow * 53, 11 + 5 * math.cos(a), math.sin(a) * 11), (-bow * (57 + 2 * math.cos(a)), 14 + 11 * math.cos(a), math.sin(a) * 18)], (2.2, 1.9, 0.5), lambda i, j: tone((CORAL, PALE)[k % 2], 0.04), 4)
    s.cylinder((-bow * 38, 6.5, 0), 0.8, 2.6, WOOD, 6).add(hoop(2.2, 0.35, 8, METAL, flat=False, sides=12), (-bow * 38, 10.4, 0), 90)  # the wheel
    for x, z, c in ((10.5, 8.2, WOOD), (18.4, -7.0, TERRA), (-16, -7.5, WOOD), (14, -7.6, SLATE)):
        s.box((bow * x, 1.5, z), (3, 3, 3), tone(c), yaw=x * 7).box((bow * x, 1.5, z), (3.2, 0.5, 3.2), METAL, yaw=x * 7)
    s.box((bow * 3, 0.35, 2), (7, 0.6, 7), DEEP).box((bow * 3, 0.75, 2), (6, 0.3, 6), METAL)  # hatch
    return s


def ship_rail(bow, side, gap=None):
    """One bulwark. gap leaves the place where the gangway comes aboard. Raised decks take it up with them."""
    s, cuts = Shape(), [-0.98, -0.77, -0.56, -0.44, -0.33, -0.22, -0.11, 0, 0.11, 0.22, 0.36, 0.5, 0.64, 0.78, 0.9]
    for t0, t1 in zip(cuts, cuts[1:]):
        if gap and t0 * LONG < gap and t1 * LONG > -gap:
            continue
        base = 6.4 if t1 <= -0.56 else 5.4 if t0 >= 0.5 else 0
        w = [hull_at(t)[0] * (0.96 if base else 1.0) for t in (t0, t1)]
        tops = [max(base, hull_at(t)[1]) for t in (t0, t1)]
        x = [bow * LONG * t for t in (t0, t1)]
        s.hull([(x[i], (min(tops) - 1 if k == 0 else tops[i] + 3.0), side * (w[i] - d)) for i in (0, 1) for k in (0, 1) for d in (0.1, 0.9)], tone(PALE, 0.04))
        s.hull([(x[i], tops[i] + 3.0 + k, side * (w[i] - d)) for i in (0, 1) for k in (0, 0.7) for d in (-0.4, 1.4)], CORAL)
        limb(s, [(x[1], tops[1] + 3.4, side * (w[1] - 0.5)), (x[1], tops[1] + 5, side * (w[1] + 0.3)), (x[1], tops[1] + 6.4, side * (w[1] - 0.4))], (0.7, 0.6, 0.08), METAL, 4)
    return s


MASTS = ((-10, 64, 1.7), (19, 52, 1.4))  # place along the deck, height, thickness


def ship_rig(bow):
    s = Shape()
    for x, high, r in MASTS:
        limb(s, [(bow * x, -1, 0), (bow * (x - 1), high * 0.35, 0), (bow * (x - 0.5), high * 0.7, 0), (bow * (x + 3), high, 0)], (r, r * 0.9, r * 0.65, 0.15), lambda i, k: tone(WOOD, 0.05) if i < 2 else PALE, 7)
        for y in (0.1, 0.36, 0.68):
            lathe(s, (bow * (x - 1 * min(y * 2, 1)), high * y, 0), [(r * 1.0, -0.6), (r * 1.35, -0.3), (r * 1.35, 0.3), (r * 1.0, 0.6)], METAL, 8)
        lathe(s, (bow * (x - 0.6), high * 0.62, 0), [(r * 0.8, -1.4), (r * 2.3, 0), (r * 2.5, 1.6), (r * 2.2, 1.6), (r * 1.6, 0.4)], lambda i, k: CORAL if i == 2 else tone(PALE), 9)
        for z in (-1, 1):  # shrouds
            s.beam((bow * (x - 0.8), high * 0.66, 0), (bow * (x - 7), 3, z * 12.0), 0.28, WOOD, 3).beam((bow * (x - 0.8), high * 0.66, 0), (bow * (x + 4), 3, z * 12.0), 0.28, WOOD, 3)
    return s


def ship_sails(bow):
    """Sails cut like gull wings and filled from one side: banded, and battened in gold."""
    s = Shape()

    def sail(x, y, high, wide, colors, sweep):
        rows, cols_, outer, inner = 9, 7, [], []
        for i in range(rows):
            u = i / (rows - 1)
            reach = wide * (1 - u) ** 0.62 * (0.72 + 0.28 * math.sin(math.pi * min(1, u * 1.5)))
            a, b = [], []
            for j in range(cols_):
                v = j / (cols_ - 1)
                q = (bow * (x - 1.6 - v * reach + sweep * u * u), y + high * u - 3.5 * v * (1 - u) + 2.5 * v * v * (1 - u), 6.2 * math.sin(math.pi * v ** 0.8) * math.sin(math.pi * min(1, 0.18 + u * 0.8)) + 0.4)
                a.append(q)
                b.append((q[0], q[1], q[2] - 0.4))
            outer.append(a)
            inner.append(b)
        loft(s, outer, inner, lambda i, j, w: tone(colors[(i // 2) % len(colors)], 0.03) if j < 5 else shade(colors[0], 0.94))
        for i in range(0, rows - 1, 2):
            limb(s, [np.array(p) + (0, 0, 0.35) for p in outer[i][::2]], (0.42, 0.42, 0.36, 0.2), METAL, 4)
    sail(-10, 16.5, 43, 30, (FOAM, CORAL), 4)
    sail(19, 14, 33, 23, (FOAM, AMBER), 4)
    # The jib, from the foremast to the horn at the bow.
    outer, inner = [], []
    for i in range(7):
        u = i / 6
        low, high_ = np.array((bow * (24 + 42 * u), 14 + 2 * u, 0)), np.array((bow * (21.5 + 49 * u), 46 - 24 * u, 0))
        row = [low + (high_ - low) * v + (0, 0, 4 * math.sin(math.pi * v) * math.sin(math.pi * u)) for v in (0, 0.33, 0.67, 1)]
        outer.append(row)
        inner.append([p - (0, 0, 0.35) for p in row])
    loft(s, outer, inner, lambda i, j, w: tone((FOAM, BLUSH)[i % 2], 0.03))
    for x, high in ((-7, 64), (22, 52)):  # pennants
        s.hull([(bow * (x - a), high + y, z) for a, y in ((0, 0.4), (0, -3), (9, -2.6)) for z in (-0.15, 0.15)], CORAL)
    return s


def ship_tide(bow, legs):
    """The tide that lifted her and stayed: a trough of water round the keel, standing on twisted columns. legs are (x, z, lowest y)."""
    s, n, outer, inner = Shape(), 17, [], []
    for i in range(n):
        t = -0.94 + 1.86 * i / (n - 1)
        w, top, deep = hull_at(t)
        x, wob = bow * LONG * t, 0.8 * math.sin(i * 2.1)
        high = top - deep * 0.42 + wob
        row = [(w * 0.99 + 3.4, high + 2.2), (w * 1.0 + 4.6, high - 2.4), (w * 0.8 + 3.6, top - deep * 0.86), (w * 0.42 + 2, top - deep - 3.4), (0, top - deep - 5.0 - abs(wob))]
        near = [(w * 0.93, high + 0.6), (w * 0.88, high - 2.4), (w * 0.62, top - deep * 0.78), (w * 0.3, top - deep * 0.94), (0, top - deep + 0.2)]
        outer.append([(x, y, z) for z, y in row] + [(x, y, -z) for z, y in row[-2::-1]])
        inner.append([(x, y, z) for z, y in near] + [(x, y, -z) for z, y in near[-2::-1]])

    def color(i, j, which):
        k = min(j, 7 - j)
        return tone(FOAM, 0.03) if which == "edge" else sea((0.9, 0.7, 0.5, 0.35)[k] + (0.15 if (i + j) % 3 == 0 else 0))
    loft(s, outer, inner, color)
    for i in range(n - 1):
        for side in (0, 8):
            claw(s, np.array(outer[i][side]) - (0, 0.4, 0), (bow * -0.5, 1.0, (1 if side == 0 else -1) * 0.9), 4.6 if i % 2 else 3.2, 1.1, 0.6)
    for k, (x, z, low) in enumerate(legs):
        top = -KEEL - 1
        rings = []
        for i in range(10):
            u = i / 9
            r = 5.8 - 11 * u * (1 - u) * 1.35 + 0.8 * u
            a0 = 2.6 * u * (1 if k % 2 else -1)
            c = (x + 1.6 * math.sin(3 * u), top + (low - top) * u, z + 1.4 * math.sin(2.4 * u + k))
            rings.append([(c[0] + math.sin(a0 + 2 * math.pi * q / 7) * r * (1 if q % 2 else 0.8), c[1], c[2] + math.cos(a0 + 2 * math.pi * q / 7) * r * (1 if q % 2 else 0.8)) for q in range(7)])
        tube(s, rings, lambda i, q: sea(0.82 - 0.06 * i + 0.18 * (q % 2)))
        for q in range(7):
            a = 2 * math.pi * q / 7
            claw(s, (x + math.sin(a) * 5, low + 5.0, z + math.cos(a) * 5), (math.sin(a), 0.9, math.cos(a)), 5, 1.2, 0.8)
    return s


def chain(s, a, b, size=1.0):
    """Links from a to b, each turned a quarter from the last."""
    a, b = np.array(a, float), np.array(b, float)
    way, long = (b - a) / np.linalg.norm(b - a), float(np.linalg.norm(b - a))
    side = np.cross(way, (0, 1, 0))
    side /= np.linalg.norm(side)
    up, n = np.cross(side, way), max(2, round(long / (2.9 * size)))
    for k in range(n):
        c, q = a + (b - a) * (k + 0.5) / n, side if k % 2 else up
        half = long / n * 0.66
        ring = [c + way * u * half + q * v * size for u, v in ((-1, -0.35), (-1, 0.35), (-0.4, 0.95), (0.4, 0.95), (1, 0.35), (1, -0.35), (0.4, -0.95), (-0.4, -0.95))]
        pts = [p + d * 0.32 * size for p in ring for d in (q * 0 + np.cross(way, q), (c - p) / np.linalg.norm(c - p), -np.cross(way, q))]
        faces, cols = [], []
        for i in range(8):
            for e in range(3):
                p0, p1, p2, p3 = i * 3 + e, i * 3 + (e + 1) % 3, (i + 1) % 8 * 3 + (e + 1) % 3, (i + 1) % 8 * 3 + e
                faces += [(p0, p1, p2), (p0, p2, p3)]
                cols += [tone(METAL, 0.05)] * 2
        close(s, pts, faces, cols)
    return s


def ship_light(bow):
    """Lanterns at the stern and the mastheads, and a line of light where the tide meets the hull."""
    s = Shape()
    for x, y, r in ((-56, 30, 1.9), (-10, 45.6, 1.3), (19, 37.6, 1.1)):
        lathe(s, (bow * x, y, 0 if x < -20 else 2.2), [(0.1, -r * 1.5), (r, 0), (0.1, r * 1.5)], lambda i, k: shade(WARM, (1, 1.15)[k % 2]), 6)
    return s


def quay(sx, foot, down, flight):
    """The high dock behind the wall, with its stair. Shares the wall's own axes: +Z is the sea, y = 0 the wall walk. sx is the way the
    stair goes down; foot the ground at the stair's foot, down how deep the footing goes, flight the number of steps."""
    s, top = Shape(), 0.9
    block(s, (-10, 10), (down, top - 17), (-24.4, -7), FOOT, (0.8, 0))
    block(s, (-9.4, 9.4), (top - 17, top - 0.9), (-23.6, -6.7), shade(STONE, 0.95), (0.4, 0))
    courses(s, (-9.2, 9.2), (top - 16.8, top - 1.6), -23.4, 3.8, 3, PALE, 0.06, -0.6)
    block(s, (-10.2, 10.2), (top - 0.9, top - 0.05), (-24.2, -6.55), METAL)
    for k in range(5):  # planking
        block(s, (-10 + k * 4 + 0.08, -6 + k * 4 - 0.08), (top - 0.5, top), (-24, -6.6), tone(shade(WOOD, 1.35), 0.06))
    for k in range(flight):  # the stair, 11 wide
        x, y = sx * (10.2 + 2 * (k + 0.5)), top - (k + 1) * (top - foot) / (flight + 1)
        s.box((x, (y + down) / 2, -17.4), (2.02, y - down, 11), tone(PALE, 0.04))
    end = 10.2 + 2 * flight
    for z in (-23.8, -11.2):  # its walls sweep down like the edge of a sail
        parts = 6
        for k in range(parts):
            a, b = k / parts, (k + 1) / parts
            line = [(sx * (10.2 + (end - 10.2) * u), top + (foot - top) * u + 2.6 + 1.6 * math.sin(math.pi * u)) for u in (a, b)]
            s.hull([(x, y, z + d) for x, h in line for y in (down, h) for d in (-0.6, 0.6)], tone(STONE, 0.05))
            s.hull([(x, h + e, z + d) for x, h in line for e in (0, 0.8) for d in (-0.95, 0.95)], CORAL if k % 3 == 0 else PALE)
        limb(s, [(sx * (end + 0.5), foot - 2, z), (sx * (end + 1.8), foot + 5, z), (sx * (end + 0.4), foot + 9, z), (sx * (end - 2), foot + 10.4, z)], (1.6, 1.4, 0.9, 0.1), lambda i, k: (PALE, tone(PALE), CORAL)[i], 5)
    for x, z in ((-8.6, -22.6), (8.6, -22.6), (-sx * 8.8, -9)):  # bollards
        s.cylinder((x, top, z), 1.0, 2.4, SLATE, 8, 0.8).cylinder((x, top + 2.4, z), 1.4, 0.7, METAL, 8)
    for x0, x1 in ((-8.6, 0), (0, 8.6)):
        limb(s, [(x0, top + 2.2, -22.6), ((x0 + x1) / 2, top + 1.5, -22.6), (x1, top + 2.2, -22.6)], (0.3, 0.3, 0.3), WALLS[0], 4)
    s.cylinder((0, top, -22.6), 0.7, 2.6, METAL, 6)
    s.box((-sx * 7.4, top + 1.5, -14), (3, 3, 3), WOOD, yaw=14).box((-sx * 7.4, top + 1.5, -14), (3.2, 0.5, 3.2), METAL, yaw=14).box((-sx * 7.0, top + 3.9, -14.2), (2, 1.8, 2), TERRA, yaw=40)
    return s


def gangway(run, rise, count):
    """Slats that climb from the quay over the wall to the deck. Local z = 0 is its foot, on the quay's floor."""
    s, deep = Shape(), run / count
    for k in range(count):
        s.box((0, rise * (k + 1) / count - 0.4, deep * (k + 0.5)), (8, 0.8, deep + 0.04), tone(shade(WOOD, 1.3) if k % 4 else METAL, 0.05))
    for side in (-1, 1):
        s.hull([(side * x, y + h, z) for x in (3.6, 4.5) for y, z in ((0.0, 0.3), (rise, run)) for h in (-1.9, -0.7)], shade(PALE, 0.95))
        posts = [(side * 4.5, rise * u + 0.4, run * u) for u in np.linspace(0.04, 0.96, 5)]
        for x, y, z in posts:
            limb(s, [(x, y - 1.4, z), (x + side * 0.7, y + 2, z), (x, y + 4, z)], (0.45, 0.4, 0.12), PALE, 4)
        for (x0, y0, z0), (x1, y1, z1) in zip(posts, posts[1:]):
            limb(s, [(x0, y0 + 3.2, z0), ((x0 + x1) / 2, (y0 + y1) / 2 + 2.4, (z0 + z1) / 2), (x1, y1 + 3.2, z1)], (0.22, 0.22, 0.22), CORAL, 3)
    return s


# ---------------------------------------------------------------- the square and its clock
SQUARE = 23


def square(down, openings):
    """A round terrace paved in waves. openings are (angle, half width) in degrees where its breast wall stays open; angle 0 faces +Z, the road."""
    s = Shape()
    lathe(s, (0, 0, 0), [(SQUARE + 1.4, -down), (SQUARE + 0.6, -2.4), (SQUARE + 1.2, -1.6), (SQUARE + 1.2, -0.6), (SQUARE, -0.15)], lambda i, k: FOOT if i == 0 else METAL if i == 2 else tone(PALE, 0.04), 32)
    for n, (a, b, count) in enumerate(((0.2, 8, 12), (8, 12.6, 16), (12.6, 17.4, 24), (17.4, SQUARE - 0.2, 32))):
        for k in range(count):
            t = [2 * math.pi * (k + e + 0.5 * (n % 2)) / count for e in (0.02, 0.98)]
            wave = 0.9 * math.sin(6 * t[0]) if n in (1, 2) else 0
            c = ((SLATE, TEAL), (WALLS[1], AQUA), (PALE, WALLS[0]), (WALLS[0], WALLS[2]))[n][(k // 2 if n else k) % 2]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.12 + (wave if n == 2 else 0) * 0, b - 0.12) for y in (-0.4, 0.0)], tone(c, 0.05))
    for k in range(24):
        a = 15 * k
        if any(abs((a + 7.5 - g + 180) % 360 - 180) < half + 7.5 for g, half in openings):
            continue
        arc(s, a, a + 15, SQUARE - 1.6, SQUARE + 0.4, -0.1, 2.6, tone(PALE, 0.05))
        arc(s, a, a + 15, SQUARE - 2, SQUARE + 0.8, 2.6, 3.3, CORAL if k % 3 == 0 else WALLS[0])
        if k % 2 == 0:
            o, w = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))), 0.6
            c = np.array((o[2], 0, -o[0])) * w
            s.hull([o * q + (0, y, 0) + c * e for e in (-1, 1) for q, y in ((SQUARE - 0.4, 3.2), (SQUARE + 0.6, 3.2), (SQUARE + 2.0, 6.6), (SQUARE + 0.2, 5.2))], PALE)
    return s


def clock():
    """Sails round a gold dial half full of sea: the level is the time to the next tide. It reads from both sides."""
    s = Shape()
    lathe(s, (0, 0, 0), [(8.4, -0.3), (8.6, 0.6), (8.0, 1.6), (8.4, 2.2), (8.4, 2.8), (7.2, 2.8), (7.0, 1.9)], lambda i, k: METAL if i == 3 else SEA[4] if i == 5 else tone(PALE, 0.05), 20)
    for k in range(9):  # the pool leaps up to hold the dial
        a = 2 * math.pi * k / 9
        claw(s, (math.sin(a) * 5, 2.4, math.cos(a) * 4), (math.sin(a) * 0.4, 1.3, math.cos(a) * 0.5), 5.4 if k % 2 else 3.6, 1.2, 0.5, tone(AQUA) if k % 3 else FOAM)
    limb(s, [(0, 1, 0), (0.6, 6, 0), (-0.4, 11, 0), (0, 14.4, 0)], (3.6, 2.2, 1.8, 3.2), lambda i, k: sea(0.45 + 0.15 * i + 0.12 * (k % 2)), 7, 0.7)
    for side in (-1, 1):
        rows = []
        for u in np.linspace(0, 1, 9):
            x = 5.6 + 9.4 * math.sin(math.pi * u * 0.86) ** 0.8 - 1.5 * u
            wide = 5.4 * math.sin(math.pi * (0.16 + 0.8 * u)) + 0.25
            rows.append((side * x, 1.6 + 38 * u, wide, 0.9 - 0.6 * u))
        outer = [[(x + side * (v - 0.35) * w, y + 1.4 * v * u_, z) for v, z in ((0, 0.25), (0.5, d), (1, 0.25))] for (x, y, w, d), u_ in zip(rows, np.linspace(0, 3, 9))]
        inner = [[(p[0], p[1], -p[2]) for p in row] for row in outer]
        loft(s, outer, inner, lambda i, j, w: (tone(CORAL, 0.03) if i in (3, 5) else tone(FOAM, 0.03)) if j else METAL)
    s.add(hoop(9.4, 1.3, 12, METAL, flat=False, sides=30), (0, 23, 0))
    n, o, b = 15, [], []
    for i in range(n):  # the sea inside the dial
        x = -8.7 + 17.4 * i / (n - 1)
        low, top = -math.sqrt(max(0, 8.8 ** 2 - x * x)), min(1.6 * math.sin(i * 0.9) + 0.4, math.sqrt(max(0, 8.8 ** 2 - x * x)))
        ys = [low + (max(top, low + 0.1) - low) * v for v in (0, 0.45, 0.8, 1)]
        o.append([(x, 23 + y, 0.8) for y in ys])
        b.append([(x, 23 + y, -0.8) for y in ys])
    loft(s, o, b, lambda i, j, w: tone(FOAM, 0.03) if j == 2 else sea(0.25 + 0.3 * j + 0.1 * (i % 2)))
    s.add(star(4.6, (METAL, PALE), 8, 0.35, 0.5, flat=False), (0, 23, 0.9)).add(star(4.6, (METAL, PALE), 8, 0.35, 0.5, flat=False), (0, 23, -0.9), 180)
    return s


def clock_hands():
    s = Shape()
    for z in (1.9, -1.9):
        for a, long, wide, c in ((0, 8.2, 0.9, CORAL), (125, 5.6, 1.1, DEEP)):
            t = math.radians(a)
            u, v = np.array((math.sin(t), math.cos(t), 0)), np.array((math.cos(t), -math.sin(t), 0))
            s.hull([u * q + v * w + (0, 0, z + d) for q, w in ((-1.6, 0), (long * 0.7, wide), (long * 0.7, -wide), (long, 0)) for d in (-0.18, 0.18)], c)
        s.cylinder((0, 0, z - 0.4), 0.9, 0.8, METAL, 8, pitch=90)
    return s


def clock_light():
    """The moon that keeps the time, and twelve marks round the dial."""
    s = Shape()
    for k in range(12):
        a = math.pi / 6 * k
        for z in (1.0, -1.0):
            s.box((math.sin(a) * 9.4, 23 + math.cos(a) * 9.4, z), (0.9, 0.9, 0.5), LIGHT, roll=45)
    lathe(s, (0, 41.5, 0), [(0.1, -3), (2.4, -1.4), (3, 0), (2.4, 1.4), (0.1, 3)], lambda i, k: shade(WARM, (1, 1.15)[k % 2]), 8)
    return s


# ---------------------------------------------------------------- the tide stair
LANE = 12.5  # half its width
HEAD_IN = 18  # how far from the middle of the square it starts: far enough in that no gap opens beside it


def stair_plan(start, way, level, long):
    """Where each step of a stair down the hill falls. Returns rows of (from, to, level, lowest ground) along the way."""
    side, run = np.array((way[1], -way[0])), 2.0
    n = int(long // run)
    lands = [[ground(*(start + way * (run * (k + 0.5)) + side * q)) for q in (-LANE, -LANE / 2, 0, LANE / 2, LANE)] for k in range(n)]
    want = [max(max(row) for row in lands[k:]) + 0.25 for k in range(n)]
    rows, y = [], level
    for k in range(n):
        if y - want[k] >= 1.1:
            y -= 1.1
        rows.append([k * run, (k + 1) * run, y, min(lands[k])])
    out = [rows[0]]
    for r in rows[1:]:
        if r[2] == out[-1][2]:
            out[-1][1], out[-1][3] = r[1], min(out[-1][3], r[3])
        else:
            out.append(r)
    return out


def tide_stair(rows, zero, base, last=None, feet=()):
    """Two flights with the tide lying between them in steps of its own: each pool stands as high as the ground it came from. last is
    the level of the basin at the foot, for the piece that has one; feet are the steps that carry each flight on down to its own ground."""
    s = Shape()
    for a, b, y, low in rows:
        for side in (-1, 1):
            block(s, sorted((side * 4.4, side * LANE)), (low - 7 - base, y - 0.5 - base), (a - zero, b - zero + 0.02), tone(STONE, 0.05))
            block(s, sorted((side * 4.3, side * (LANE + 0.3))), (y - 0.5 - base, y - base), (a - zero, b - zero + 0.35), tone(PALE, 0.045))
            if b > 6:  # the kerb starts where the stair leaves the square
                block(s, sorted((side * (LANE - 1), side * (LANE + 0.5))), (y - 0.4 - base, y + 0.75 - base), (max(a, 5) - zero, b - zero), tone(WALLS[0], 0.04))
        block(s, (-4.4, 4.4), (low - 7 - base, y - 1.2 - base), (a - zero, b - zero + 0.02), SEA[3])
    first, end = rows[0][0], rows[-1][1]

    def level(z):
        return next((y for a, b, y, _ in rows if a <= z < b), rows[-1][2])
    count = max(1, round((end - first) / 19))
    for k in range(count):
        a, b = first + (end - first) * k / count, first + (end - first) * (k + 1) / count
        block(s, (-4.35, 4.35), (level(a) - 1.3 - base, level(a) - 0.06 - base), (a - zero, a + 5 - zero), tone(WALLS[1], 0.03))  # a way across
        a += 5
        if b - a < 6:
            continue
        top, m, outer, inner = level(a) + 0.5 - base, 7, [], []
        for i in range(m):  # the pool, wider than its channel is deep, with a lip that never fell
            x = -4.15 + 8.3 * i / (m - 1)
            bow = 1.8 * math.cos(x / 4.15 * math.pi / 2)
            wob = 0.35 * math.sin(i * 2.3 + k)
            z0, z1, floor = a + 0.3 - zero, b - 2.4 + bow - zero, level(b - 0.5) - 1.0 - base
            outer.append([(x, top - 0.6, z0), (x, top + wob * 0.4, z0 + 1.2), (x, top + wob, (z0 + z1) / 2), (x, top + 0.9 + wob, z1 - 2.6), (x, top + 1.3 + wob, z1 - 0.6), (x, top + 0.2, z1 + 0.6)])
            inner.append([(x, floor, z0 + 0.1), (x, floor, z0 + 1.2), (x, floor, (z0 + z1) / 2), (x, floor, z1 - 2.8), (x, min(top - 0.6, floor + 2), z1 - 1.8), (x, top - 0.5, z1 + 0.2)])
        loft(s, outer, inner, lambda i, j, w: tone(FOAM, 0.03) if j >= 4 and w != "inner" else sea(0.5 if w != "outer" else 0.72 + 0.1 * j + 0.1 * (i % 2)))
        for i in range(0, m, 2):
            claw(s, np.array(outer[i][5]) - (0, 0.2, 0.3), (0.12 * (i - 3), 0.1, 1), 2.9 if i % 4 else 2.2, 0.85, 0.7)
    if last is not None:  # it ends in a shell of still water
        a, b, y, low = rows[-1]
        lathe(s, (0, last - base, b - zero + 1), [(4.0, low - 10 - last), (3.8, -1.2), (4.25, -0.6), (4.25, 0.7), (3.4, 0.9), (3.3, 0.2)], lambda i, k: FOOT if i == 0 else METAL if i == 2 and k % 3 == 0 else SEA[5] if i == 4 else tone(PALE, 0.05), 16)
        for k in range(7):
            t = math.radians(-60 + 20 * k)
            claw(s, (math.sin(t) * 2.8, 0.2 + last - base, b - zero + 1 + math.cos(t) * 2.8), (math.sin(t) * 0.6, 1.2, math.cos(t) * 0.6), 3.0 if k % 2 else 2.0, 0.7, 0.5)
        for side, z0, y, low in feet:
            block(s, sorted((side * 4.4, side * LANE)), (low - 6 - base, y - base), (z0 - zero, z0 + 2.02 - zero), tone(PALE, 0.05))
        y = rows[-1][2]
        for side in (-1, 1):
            limb(s, [(side * (LANE + 0.6), y - 4 - base, b - zero - 1), (side * (LANE + 1.6), y + 5 - base, b - zero), (side * LANE, y + 10 - base, b - zero + 1), (side * (LANE - 3), y + 11.6 - base, b - zero + 1)], (1.8, 1.5, 1, 0.1), lambda i, k: (PALE, tone(PALE), CORAL)[i], 5)
    return s


# ---------------------------------------------------------------- along the streets
def pool():
    """A piece of the sea left behind: water heaped above its rim, in three curls round a growth of coral."""
    s, r = Shape(), np.random.default_rng(3)
    lathe(s, (0, 0, 0), [(9.8, -9), (9.6, -0.6), (10.4, 0.6), (10.4, 1.8), (8.8, 2.2), (8.4, 1.2)], lambda i, k: FOOT if i == 0 else METAL if i == 2 and k % 3 == 0 else tone(PALE, 0.06), 16)
    lathe(s, (0, 0, 0), [(8.8, 0.8), (8.5, 1.8), (6.6, 3.2), (3.2, 4.0), (0.1, 4.2)], lambda i, k: sea(0.35 + 0.17 * i + 0.1 * (k % 2)), 10)
    for c in range(3):
        outer, inner = [], []
        for i in range(8):
            u = i / 7
            a = 2 * math.pi * c / 3 + 1.9 * u
            q, y, half, thick = 7.4 - 4.4 * u, 2.4 + (10.5 + 2.2 * c) * math.sin(u * 1.75) ** 1.1, 2.7 * (1 - u) ** 0.7 + 0.2, 1.7 * (1 - u) + 0.2
            o, w = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
            outer.append([o * (q + d) + w * z + (0, y, 0) for z, d in ((-half, 0), (0, thick * 0.6), (half, 0))])
            inner.append([o * (q + d) + w * z + (0, y - 0.15, 0) for z, d in ((-half, -0.3), (0, -thick * 0.6), (half, -0.3))])
        loft(s, outer, inner, lambda i, j, w: tone(FOAM, 0.03) if i > 5 or (w == "edge" and i > 1) else sea(0.3 + 0.09 * i + 0.14 * j))
        for i in range(2, 8, 2):
            claw(s, outer[i][2], np.array(outer[i][1]) - np.array(outer[i - 1][1]) + (0, 0.4, 0), 2.8, 0.75, 0.6)
    coral(s, (0, 3.6, 0), 6.4, CORAL, 4, 4)
    coral(s, (5.4, 1.8, -5.6), 4.2, BLUSH, 5, 3)
    return drops(s, [(r.uniform(-5, 5), r.uniform(14, 18), r.uniform(-5, 5)) for _ in range(3)], 0.6)


def lamp():
    """A bone-white post that breaks like a wave, with the light hanging in its curl."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.0, -4), (1.9, 0.4), (2.2, 0.7), (2.2, 1.2), (1.1, 1.8)], lambda i, k: (FOOT, METAL, METAL, tone(PALE))[i], 7)
    limb(s, [(0, 1, 0), (-0.6, 6, 0), (-0.5, 10.5, 0), (0.9, 14, 0), (3.6, 15.6, 0), (6.6, 12.8, 0)], (0.95, 0.75, 0.75, 0.9, 0.8, 0.08), lambda i, k: tone(PALE, 0.03) if i < 4 else CORAL, 5)
    for k, (x, y) in enumerate(((0.2, 13), (2.6, 15.4))):
        claw(s, (x, y, 0), (-0.8, 0.9 + 0.2 * k, 0), 2.6, 0.6, 0.1, CORAL)
    lathe(s, (-0.6, 7, 0), [(0.8, -0.6), (1.3, 0), (0.8, 0.6)], METAL, 6)
    s.hull([(4 + x, y, z) for x, y, z in ((0, 12.6, 0), (1.3, 11.6, 0), (-1.3, 11.6, 0), (0, 11.6, 1.3), (0, 11.6, -1.3))], METAL)
    return s.beam((4, 12.4, 0), (4, 15.4, 0), 0.24, METAL, 3)


def lamp_light():
    return lathe(Shape(), (0, 0, 0), [(0.1, -1.6), (1.1, -0.5), (1.0, 0.6), (0.4, 1.2)], lambda i, k: shade(WARM, (1, 1.14)[k % 2]), 6)


def bench():
    s = Shape()
    for x in (-3.2, 3.2):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((-1.6, -1.2), (-1.6, 1.2), (1.5, 1.6), (1.5, -1.6))], PALE)
        limb(s, [(x, 1.2, -1.4), (x, 3, -2.2), (x, 4.8, -1.8)], (0.55, 0.45, 0.08), CORAL, 4)
    for z in (-1.0, 0.1, 1.2):
        s.box((0, 1.75, z), (8.6, 0.45, 0.95), tone(shade(WOOD, 1.25)))
    for y in (2.9, 3.9):
        s.box((0, y, -2.1), (8.2, 0.7, 0.35), tone(shade(WOOD, 1.25)))
    return s


def nets():
    """Nets hung to dry between two whale-rib posts, with floats, a pile and two baskets."""
    s = Shape()
    for x in (-7, 7):
        limb(s, [(x, -4, 0), (x * 1.06, 4, 0), (x * 0.98, 9, 0), (x * 0.76, 12, 0)], (0.9, 0.8, 0.6, 0.1), lambda i, k: tone(PALE, 0.04) if i < 2 else CORAL, 5)
    s.beam((-7, 9, 0), (7, 9, 0), 0.4, WOOD, 4)

    def at(u, v):
        return np.array((-6.4 + 12.8 * u, 9 - (7.4 + 1.2 * math.sin(3 * u)) * v, 2.6 * v * v + 0.5 * math.sin(9 * u) * v))
    for k in range(9):
        limb(s, [at(k / 8, v) for v in (0, 0.5, 1)], (0.11,) * 3, WALLS[0], 3)
    for k in range(1, 7):
        limb(s, [at(u, k / 6) for u in (0, 0.33, 0.67, 1)], (0.11,) * 4, WALLS[0], 3)
    for k in range(5):
        c = at(0.1 + 0.2 * k, 1)
        s.rock(c, (1.3, 1.3, 1.3), (CORAL, AMBER, PALE)[k % 3], k, 10)
    for x, z, c in ((-3.6, 5.6, METAL), (0.6, 6.4, WOOD)):
        lathe(s, (x, 0, z), [(1.2, -1), (1.7, 1.7), (2.0, 1.9), (1.7, 2.1), (0.1, 2.5)], lambda i, k, c=c: AQUA if i == 3 else tone(c, 0.05), 8)
    return s


def crane():
    """A harbour crane like a gaff and sail. Its load is a block of sea in a sling: a separate mesh, so it can swing."""
    s = Shape()
    lathe(s, (0, 0, 0), [(6.2, -10), (5.8, -0.4), (6.2, 0.4), (6.2, 1.4), (4.6, 1.8), (3.6, 4), (3.6, 5)], lambda i, k: (FOOT, PALE, METAL, PALE, tone(STONE), METAL)[i], 12)
    limb(s, [(-1, 4, 0), (-2.6, 14, 0), (-0.6, 24, 0), (6, 31, 0), (15, 33.4, 0), (18.4, 32, 0)], (2.4, 2.0, 1.7, 1.4, 1.0, 0.15), lambda i, k: METAL if i == 1 and k % 2 else tone(PALE, 0.03) if i < 4 else CORAL, 6)
    outer = [[(-2.4 - 9 * math.sin(math.pi * u) ** 0.8 * v + 17 * u * u * (1 - 0.35 * v), 8 + 24 * u - 2 * v, 2.4 * math.sin(math.pi * v) * math.sin(math.pi * u) + 0.2) for v in (0, 0.33, 0.67, 1)] for u in np.linspace(0, 1, 9)]
    loft(s, outer, [[(x, y, z - 0.4) for x, y, z in row] for row in outer], lambda i, j, w: tone((FOAM, CORAL)[i // 2 % 2], 0.03))
    s.beam((15, 33, 0), (15, 21, 0), 0.3, METAL, 3).cylinder((15, 31.4, -0.7), 1.5, 1.4, METAL, 8, pitch=90)
    s.box((-4.2, 6.2, 0), (4, 3, 4), SLATE).add(hoop(2, 0.4, 6, METAL, flat=False, sides=12), (-4.2, 6.4, 2.6))
    for k in range(3):
        coral(s, (4.6 * math.sin(2.1 * k + 1), 1.4, 4.6 * math.cos(2.1 * k + 1)), 2.6, (CORAL, BLUSH, AMBER)[k], k, 3)
    return s


def crane_load():
    """Hangs from y = 0."""
    s = Shape()
    rings = [[(math.sin(a) * r * (1.12 if k % 2 else 1), y, math.cos(a) * r * (1.12 if k % 2 else 1)) for k, a in enumerate(2 * math.pi * (q + 0.5) / 8 for q in range(8))] for y, r in ((-11, 1.6), (-9.6, 3.4), (-7, 3.9), (-5, 3.5), (-4, 2.4))]
    tube(s, rings, lambda i, k: sea(0.3 + 0.2 * i + 0.1 * (k % 2)))
    for k in range(5):
        a = 2 * math.pi * k / 5
        claw(s, (math.sin(a) * 2.4, -4.2, math.cos(a) * 2.4), (math.sin(a), 0.9, math.cos(a)), 2.4, 0.7, 0.7)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        x, z = math.sin(a), math.cos(a)
        limb(s, [(0, 0, 0), (x * 2.6, -3.4, z * 2.6), (x * 4.3, -7, z * 4.3), (x * 3.6, -10, z * 3.6), (0, -11.6, 0)], (0.2,) * 5, METAL, 3)
    return s


def growth():
    """Coral that came with the tide and kept growing in the air."""
    s = Shape()
    s.rock((0, 0, 0), (7, 4.4, 6), STONE, 4).rock((3.2, 0, 2.2), (4, 3, 4), WALLS[0], 6)
    coral(s, (-0.6, 1.4, 0), 9, CORAL, 1, 4)
    coral(s, (3.2, 1.0, 2.2), 5, BLUSH, 2, 4)
    coral(s, (-3.0, 0.6, 2.2), 3.8, AMBER, 3, 3)
    for k in range(4):  # a fan
        a = math.radians(-36 + 24 * k)
        s.hull([(1.8 + math.sin(a) * q + math.cos(a) * w, 0.8 + math.cos(a) * q, -2.4 + d) for q, w in ((0, 0.2), (0, -0.2), (5, 1), (5, -1), (5.8, 0)) for d in (-0.2, 0.2)], tone((TEAL, AQUA)[k % 2]))
    return s


def pennants(half):
    """Two masts and a line of small sails over the road; y = 0 is the road's level."""
    s = Shape()
    for side in (-1, 1):
        limb(s, [(side * half, -8, 0), (side * (half + 1.4), 10, 0), (side * (half + 0.6), 20, 0), (side * (half - 3), 27.4, 0)], (1.3, 1.1, 0.8, 0.1), lambda i, k: tone(PALE, 0.04) if i < 2 else CORAL, 6)
        lathe(s, (side * (half + 0.3), 0, 0), [(2.2, -8), (2.1, 0.8), (2.5, 1.2), (2.5, 1.8), (1.3, 2.2)], lambda i, k: (FOOT, METAL, METAL, PALE)[i], 8)
    line = [np.array((half * u, 24 - 4.6 * (1 - u * u), 0)) for u in np.linspace(-0.95, 0.95, 14)]
    limb(s, line, (0.18,) * len(line), WALLS[0], 3)
    for k, (a, b) in enumerate(zip(line, line[1:])):
        m = (a + b) / 2
        s.hull([(a[0] + 0.3, a[1], 0), (b[0] - 0.3, b[1], 0), (m[0] - 0.7, m[1] - 4.4, 0.9), (m[0], m[1] - 1.8, 1.3), (m[0], m[1] - 1.8, 1.0)], (CORAL, FOAM, TEAL, AMBER)[k % 4])
    return s


def tide_drop():
    """A drop of the sea that hangs where it was let go."""
    return lathe(Shape(), (0, 0, 0), [(0.1, -1.7), (1.2, -0.7), (1.45, 0.2), (0.9, 1.3), (0.1, 2.6)], lambda i, k: shade(LIGHT, (1, 0.86, 1.1)[k % 3]), 7)


# ---------------------------------------------------------------- where things go
def face(d):
    """Yaw that points a model's +Z along this direction on the ground."""
    return math.degrees(math.atan2(d[0], d[1]))


def axes(yaw):
    """A model's +X and +Z on the ground."""
    a = math.radians(yaw)
    return np.array((math.cos(a), -math.sin(a))), np.array((math.sin(a), math.cos(a)))


class Land:
    """What is taken: lots with the ground they keep in front, the wall, the landmark, the roads and what this set has put down."""

    def __init__(self, plan):
        self.centre = np.array(plan["centre"][0], float)
        self.rects = [(r, 4, {"shop": 26}.get(r["kind"], 14)) for r in plan["lots"]] + [(r, 9, 9) for r in plan["walls"]] + [(r, 6, 14) for r in plan["landmark"]]
        roads = json.loads((ROOT / "assets/source/world/continent/places.json").read_text(encoding="utf-8"))["roads"].values()
        self.lines = [(np.array([[p[0] * 16, -p[1] * 16] for p in r["points"] if p[3] == 0], float), r["width"] / 2) for r in roads]
        self.lines = [(p[np.hypot(*(p - self.centre).T) < 420], half) for p, half in self.lines if len(p) and (np.hypot(*(p - self.centre).T) < 420).sum() > 1]
        self.points = np.concatenate([np.column_stack([p, np.full(len(p), half)]) for p, half in self.lines])
        self.taken = []

    def off_road(self, at):
        return float((np.hypot(self.points[:, 0] - at[0], self.points[:, 1] - at[1]) - self.points[:, 2]).min())

    def free(self, at, r):
        if self.off_road(at) < r + 0.5 or any(math.hypot(at[0] - x, at[1] - z) < r + q for x, z, q in self.taken):
            return False
        for rect, side, front in self.rects:
            x, z = axes(rect["yaw"])
            d = np.array(at) - rect["at"]
            u, v = abs(float(d @ x)) - rect["wide"] / 2 - side, float(d @ z)
            v = max(v - rect["deep"] / 2 - front, -v - rect["deep"] / 2 - side)
            if math.hypot(max(u, 0), max(v, 0)) < r and (u < r and v < r):
                return False
        return True

    def take(self, at, r):
        self.taken.append((float(at[0]), float(at[1]), r))

    def near(self, at, r, reach=60, drop=3.0, step=3.0):
        """The nearest free and fairly level spot to a point, or nothing."""
        best = None
        n = int(reach // step)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                d = math.hypot(i, j) * step
                p = (at[0] + i * step, at[1] + j * step)
                if d <= reach and (best is None or d < best[0]) and self.free(p, r):
                    y = [ground(p[0] + math.cos(a) * r * 0.8, p[1] + math.sin(a) * r * 0.8) for a in np.arange(6) * math.pi / 3]
                    if max(y) - min(y) <= drop:
                        best = (d, p)
        return best and np.array(best[1])


def runs(walls, centre):
    """The wall's pieces in order, as unbroken runs, each piece with its outward yaw and the height of its walk."""
    for w in walls:
        w["at"] = np.array(w["at"], float)
        away = w["at"] - centre
        w["way"] = axes(w["yaw"])[1] * (1 if axes(w["yaw"])[1] @ away > 0 else -1)
        w["face"] = face(w["way"])
    left, out = sorted(walls, key=lambda w: math.atan2(*(w["at"] - centre))), []
    for w in left:
        home = next((run for run in out if min(np.hypot(*(w["at"] - q["at"])) for q in run) < 42), None)
        out.append([w]) if home is None else home.append(w)
    for run in out:
        x = axes(run[0]["face"])[0]
        run.sort(key=lambda w: float(w["at"] @ x))
        for i, w in enumerate(run):  # walks never step by more than a tall man: the lower of two neighbours is raised
            w["top"] = max(q["high"] + q["tall"] - 4.5 * abs(i - j) for j, q in enumerate(run)) + (0.17 if i % 2 else 0)
    return out


def main():
    kit = Set("city_tideharbor_works")
    plan = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))
    land = Land(plan)
    centre = land.centre
    note = {}

    def put(mesh, at, yaw, y=None, scale=1.0):
        return kit.place(mesh, float(at[0]), float(at[1]), yaw, y=y, scale=scale)

    kit.mesh("TW_LAMP", lamp())
    kit.mesh("TW_LAMP_GLOW", lamp_light(), solid=False, anim="Pulse", effect="Lamp")
    kit.fit("TW_LAMP", "TW_LAMP_GLOW", (4, 10.4, 0))

    # The sea wall, its standing crest, and where it ends.
    for kind in "AB":
        kit.mesh(f"TW_WALL_{kind}", sea_wall(kind))
        kit.mesh(f"TW_CREST_{kind}", crest(21 if kind == "A" else 34), solid=False, seat="free")
    kit.mesh("TW_WALL_LINE_GLOW", wall_light(), solid=False)
    for kind in "AB":
        kit.fit(f"TW_WALL_{kind}", "TW_WALL_LINE_GLOW")
    kit.mesh("TW_BASTION", bastion())
    kit.fit("TW_BASTION", "TW_LAMP_GLOW", (0, 11, 0), scale=2.4)
    kit.mesh("TW_PARTED_WAVE", parted(), solid=False, seat="free")
    mark = plan["landmark"][0]
    tower = np.array(mark["at"], float)
    wall_runs = runs(plan["walls"], centre)
    dock = min((w for run in wall_runs for w in run), key=lambda w: np.hypot(*(w["at"] - tower)))
    for run in wall_runs:
        for i, w in enumerate(run):
            kind = "AB"[i % 2]
            put(f"TW_WALL_{kind}", w["at"], w["face"], w["top"])
            if w is not dock:
                put(f"TW_CREST_{kind}", w["at"], w["face"], w["top"])
        for w, end in ((run[0], -1), (run[-1], 1)):
            x = axes(w["face"])[0] * end
            at = w["at"] + x * 19
            while land.off_road(at) < 11:
                at = at - x
            put("TW_BASTION", at, w["face"], w["top"] + 0.4)
            land.take(at, 11)
            if land.off_road(at) < 40:  # a run that ends at a road: the wave parts there
                put("TW_PARTED_WAVE", at, math.degrees(math.atan2(-x[1], x[0])), w["top"])

    # The lighthouse.
    floor, yaw = mark["high"] + 0.5, mark["yaw"]
    kit.mesh("TW_LIGHT_FLOOR", light_floor(floor - mark["low"] + 7, max(1, math.ceil((floor - mark["door"]) / 1.0 - 0.9))))
    kit.mesh("TW_LIGHT_WALL", light_wall())
    kit.mesh("TW_LIGHT_JAMB", light_jamb())
    kit.mesh("TW_LIGHT_LINTEL", light_lintel())
    kit.mesh("TW_LIGHT_SHELL", light_shaft())
    kit.mesh("TW_LIGHT_TIDE", light_tide(), solid=False)
    kit.mesh("TW_LIGHT_ROOM", light_room())
    kit.mesh("TW_LIGHT_LAMP_GLOW", light_lamp(), solid=False, anim="Hover", effect="Lamp")
    kit.mesh("TW_LIGHT_RING", light_ring(), solid=False, anim="Spin")
    kit.mesh("TW_LIGHT_WINDOW_GLOW", light_windows(), solid=False)
    for k in range(1, 6):
        kit.fit("TW_LIGHT_FLOOR", "TW_LIGHT_WALL", yaw=60 * k)
    for a in (-25, 25):
        kit.fit("TW_LIGHT_FLOOR", "TW_LIGHT_JAMB", yaw=a)
    for name in ("LINTEL", "SHELL", "TIDE", "ROOM", "WINDOW_GLOW"):
        kit.fit("TW_LIGHT_FLOOR", f"TW_LIGHT_{name}")
    for name in ("LAMP_GLOW", "RING"):
        kit.fit("TW_LIGHT_FLOOR", f"TW_LIGHT_{name}", (0, LAMP, 0))
    put("TW_LIGHT_FLOOR", tower, yaw, floor)
    note["lighthouse"] = (*tower, floor)

    # The ship, over the wall behind the lighthouse. Her bow points to the nearer road, where people arrive.
    side, way = axes(dock["face"])
    sx = 1 if land.off_road(dock["at"] + side * 40) < land.off_road(dock["at"] - side * 40) else -1
    reach, deck = 48.0, 18.9
    berth = dock["at"] + way * reach
    lowest = max(ground(*(berth + side * u + way * v)) for u in (-40, -20, 0, 20, 40) for v in (-10, 0, 10))
    deck = max(deck, lowest + KEEL + 14 - dock["top"])
    count = math.ceil((deck - 0.9) / 1.12)
    legs = []
    for u, v in ((-27, 2), (2, -2), (26, 1)):
        p = berth + side * u + way * v
        legs.append((u, v, min(ground(p[0] + a, p[1] + b) for a in (-5, 5) for b in (-5, 5)) - 4 - dock["top"] - deck))
    kit.mesh("TW_SHIP_HULL", ship_hull(sx), seat="free")
    kit.mesh("TW_SHIP_RAIL_NEAR", ship_rail(sx, -1, 5.4))
    kit.mesh("TW_SHIP_RAIL_FAR", ship_rail(sx, 1))
    kit.mesh("TW_SHIP_RIG", ship_rig(sx))
    kit.mesh("TW_SHIP_SAILS", ship_sails(sx), solid=False, anim="Sway", pivot=(0, 10, 0))
    kit.mesh("TW_SHIP_TIDE", ship_tide(sx, legs), solid=False)
    kit.mesh("TW_SHIP_LAMP_GLOW", ship_light(sx), solid=False, effect="Lamp", emit=(-sx * 56, 30, 0))
    chains = Shape()
    for x in (-33, 33):
        chain(chains, (x, -5.5, -hull_at(x * sx / LONG)[0] - 0.6), (x * 1.12, 2 - 8 - deck, 5.2 - reach), 1.6)
        chains.cylinder((x * 1.12, -6 - deck, 4.6 - reach), 2.2, 1.2, METAL, 8, pitch=90)
        spots = [(x * 1.3, v, ground(*(berth + side * x * 1.3 + way * v))) for v in (18, 24, 30, 36, 44)]
        u, v, y = max(spots, key=lambda q: q[2] - 0.25 * q[1])
        y -= dock["top"] + deck
        chain(chains, (x, -5.5, hull_at(x * sx / LONG)[0] + 0.6), (u, y + 6.5, v), 2.0)
        chains.rock((u, y + 0.5, v), (13, 12, 13), STONE, 3).cylinder((u, y + 4.6, v), 2.0, 2.4, METAL, 8)
    kit.mesh("TW_SHIP_CHAINS", chains, solid=False)
    for name in ("RAIL_NEAR", "RAIL_FAR", "RIG", "SAILS", "TIDE", "LAMP_GLOW", "CHAINS"):
        kit.fit("TW_SHIP_HULL", f"TW_SHIP_{name}")
    put("TW_SHIP_HULL", berth, dock["face"], dock["top"] + deck)
    note["deck"] = (*berth, dock["top"] + deck)
    flight, top = 3, dock["top"] + 0.9
    while flight < 40:  # as many steps as the ground at its foot asks for
        foot = min(ground(*(dock["at"] + side * sx * (11 + 2 * flight) - way * v)) for v in (12.5, 17.4, 22.3))
        if (top - foot) / (flight + 1) <= 1.18:
            break
        flight += 1
    lows = [ground(*(dock["at"] + side * sx * u - way * v)) for u in np.linspace(-10, 12 + 2 * flight, 9) for v in (7, 15, 24)]
    kit.mesh("TW_QUAY", quay(sx, foot - dock["top"], min(lows) - 6 - dock["top"], flight))
    kit.mesh("TW_GANGWAY", gangway(reach - hull_at(0)[0] - RUN_FROM + 0.8, deck - 0.9, count), seat="free")
    put("TW_QUAY", dock["at"], dock["face"], dock["top"])
    put("TW_GANGWAY", dock["at"] + way * RUN_FROM, dock["face"], top)
    for u in np.linspace(-6, 14 + 2 * flight, 6):
        land.take(dock["at"] + side * sx * u - way * 16, 11)
    note["quay"] = (*(dock["at"] - way * 14), top)
    note["quay stair foot"] = (*(dock["at"] + side * sx * (12 + 2 * flight) - way * 17.4), foot)

    # The harbour square: beside the open middle, on the side where the hill lets the tide stair run furthest.
    def reach_of(at, way_):
        k = SQUARE
        while k < 230 and all(land.free(at + way_ * k + np.array((way_[1], -way_[0])) * q, 3) for q in (-LANE, 0, LANE)):
            k += 3
        return k - SQUARE
    best = None
    for a in np.arange(0, 360, 5):
        for q in range(56, 84, 4):
            at = centre + q * np.array((math.sin(math.radians(a)), math.cos(math.radians(a))))
            if not land.free(at, SQUARE - 3):
                continue
            for b in range(-24, 25, 4):
                w = np.array((math.sin(math.radians(a + b)), math.cos(math.radians(a + b))))
                long = min(reach_of(at, w), 170)
                fall = ground(*at) - ground(*(at + w * (SQUARE + long)))
                score = long * 0.6 + min(max(fall, 0), long * 0.5) * 2 - abs(b) * 0.5 - q * 0.3
                if best is None or score > best[0]:
                    best = (score, at, w, long)
    _, plaza, down, long = best
    level = max(ground(*(plaza + SQUARE * q * np.array((math.cos(a), math.sin(a))))) for a in np.arange(16) * math.pi / 8 for q in (0.5, 1.02)) + 0.3
    under = min(ground(*(plaza + (SQUARE + 1) * np.array((math.cos(a), math.sin(a))))) for a in np.arange(24) * math.pi / 12)
    front = face(centre - plaza)
    gaps = [(0, 44), ((face(down) - front + 180) % 360 - 180, math.degrees(math.asin(LANE / SQUARE)) - 6)]
    kit.mesh("TW_SQUARE", square(level - under + 7, gaps))
    kit.mesh("TW_CLOCK", clock())
    kit.mesh("TW_CLOCK_HANDS", clock_hands(), solid=False, anim="Roll")
    kit.mesh("TW_CLOCK_GLOW", clock_light(), solid=False, effect="Glow", emit=(0, 41.5, 0))
    kit.mesh("TW_BENCH", bench())
    kit.mesh("TW_DROP_GLOW", tide_drop(), solid=False, anim="Hover", effect="Glow")
    kit.fit("TW_CLOCK", "TW_CLOCK_HANDS", (0, 23, 0))
    kit.fit("TW_CLOCK", "TW_CLOCK_GLOW")
    kit.fit("TW_SQUARE", "TW_CLOCK", (0, 0.02, 0))
    for a in (90, 128, -90, -128):
        t = math.radians(a)
        if all(abs((a - g + 180) % 360 - 180) > half + 14 for g, half in gaps):
            kit.fit("TW_SQUARE", "TW_BENCH", (math.sin(t) * 18.2, 0, math.cos(t) * 18.2), a + 180)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        kit.fit("TW_SQUARE", "TW_DROP_GLOW", (math.sin(t) * 12.5, 9.5 + 2.2 * (k % 2), math.cos(t) * 12.5), scale=1.0 + 0.3 * (k % 2))
    put("TW_SQUARE", plaza, front, level)
    land.take(plaza, SQUARE + 2)
    note["square"] = (*plaza, level)

    steps = stair_plan(plaza + down * HEAD_IN, down, level - 0.12, long + SQUARE - HEAD_IN - 12)
    third = max(1, math.ceil(len(steps) / 3))
    chunks = [steps[k:k + third] for k in range(0, len(steps), third)]
    for k, rows in enumerate(chunks):
        name, zero, base = f"TW_TIDE_STAIR_{k + 1}", rows[0][0], rows[0][2]
        end, across = plaza + down * (HEAD_IN + rows[-1][1]), np.array((down[1], -down[0]))
        basin, feet = rows[-1][2] - 0.5, []
        for side_ in (-1, 1):
            for j in range(12):  # each flight goes on until its lowest corner is one step from the ground
                under_ = [ground(*(end + down * (2 * j + e) + across * side_ * q)) for e in (0.2, 2.6) for q in (5, 8.5, 12)]
                y = rows[-1][2] - 1.1 * j
                if y - min(under_) < 1.1:
                    break
                feet.append((side_, rows[-1][1] + 2 * j, y - 1.1, min(under_)))
        kit.mesh(name, tide_stair(rows, zero, base, *((basin, feet) if k == len(chunks) - 1 else ())), seat="free")
        put(name, plaza + down * (HEAD_IN + zero), face(down), base)
        q = (rows[0][0] + rows[-1][1]) / 2
        p = plaza + down * (HEAD_IN + q) + np.array((down[1], -down[0])) * 8.5
        note[f"stair {k + 1}"] = (*p, next(y for a, b, y, _ in rows if a <= q <= b))
    for q in np.arange(0, long, 8):
        land.take(plaza + down * (SQUARE + q), LANE + 3)
    across = np.array((down[1], -down[0]))
    for q in np.arange(14, long, 44):
        for s_ in (-1, 1):
            p = plaza + down * (SQUARE + q) + across * s_ * (LANE + 3.4)
            put("TW_LAMP", p, face(-across * s_) - 90)

    # Across the road: the harbour's working yard.
    kit.mesh("TW_CRANE", crane())
    kit.mesh("TW_CRANE_LOAD", crane_load(), solid=False, anim="Sway", pivot=(0, 0, 0))
    kit.fit("TW_CRANE", "TW_CRANE_LOAD", (15, 21, 0))
    kit.mesh("TW_NETS", nets())
    kit.mesh("TW_CORAL", growth())
    kit.mesh("TW_POOL", pool())
    kit.fit("TW_POOL", "TW_DROP_GLOW", (0, 19.5, 0), scale=1.3)
    yard = centre - (plaza - centre)
    p = land.near(yard, 12, 70)
    if p is not None:
        put("TW_CRANE", p, face(centre - p) + 20)
        land.take(p, 19)
        note["crane"] = (*p, ground(*p))
    for goal, name, r in ((yard, "TW_NETS", 8.5), (yard, "TW_NETS", 8.5), (yard, "TW_CORAL", 5), (dock["at"] + side * sx * 40 - way * 34, "TW_CORAL", 5), (plaza + across * 34, "TW_CORAL", 5), (plaza - across * 34, "TW_CORAL", 5)):
        p = land.near(goal, r, 80)
        if p is not None:
            put(name, p, face(centre - p) + rng.uniform(-25, 25), scale=1.0 if name == "TW_NETS" else round(float(rng.uniform(0.8, 1.25)), 2))
            land.take(p, r + 3)

    # Lines of small sails over the road, and lamps, benches and coral along it.
    road, half = max(land.lines, key=lambda q: len(q[0]))
    walk = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(road, axis=0).T))])
    on = lambda d: np.array([np.interp(d, walk, road[:, k]) for k in (0, 1)])  # noqa: E731
    kit.mesh("TW_PENNANTS", pennants(half + 6), solid=False)
    hung = []
    for d in np.arange(20, walk[-1] - 20, 6):
        p, w = on(d), on(d + 2) - on(d - 2)
        w /= np.linalg.norm(w)
        n = np.array((w[1], -w[0]))
        if np.hypot(*(p - centre)) < 300 and np.hypot(*(p - centre)) > 40 and all(abs(d - q) > 60 for q in hung) and all(land.free(p + n * e * (half + 6), 2.6) for e in (-1, 1)):
            hung.append(d)
            put("TW_PENNANTS", p, face(w), ground(*p))
            for e in (-1, 1):
                land.take(p + n * e * (half + 6), 3)
    lit, seats = 0, 0
    for k, d in enumerate(np.arange(10, walk[-1] - 10, 7)):
        p, w = on(d), on(d + 2) - on(d - 2)
        w /= np.linalg.norm(w)
        n = np.array((w[1], -w[0]))
        if np.hypot(*(p - centre)) > 270:
            continue
        for e in (-1, 1):
            q = p + n * e * (half + 5)
            if land.free(q, 2.2) and all(np.hypot(q[0] - x, q[1] - z) > (46 if r == 2.21 else 0) for x, z, r in land.taken):
                put("TW_LAMP", q, face(-n * e) - 90)
                land.take(q, 2.21)
                lit += 1
            elif seats < 6 and k % 5 == 0 and land.free(p + n * e * (half + 7), 4.6):
                put("TW_BENCH", p + n * e * (half + 7), face(-n * e))
                land.take(p + n * e * (half + 7), 5)
                seats += 1
    # Lamps in the lanes: one before every second house, out of its own yard.
    homes = [r for r in plan["lots"] if r["kind"] != "shop"]
    for r in homes:
        x, z = axes(r["yaw"])
        for u in (0, 8, -8):
            p = np.array(r["at"]) + z * (r["deep"] / 2 + 17) + x * u
            if land.free(p, 2.2) and all(np.hypot(p[0] - a, p[1] - b) > (60 if q == 2.21 else 0) for a, b, q in land.taken):
                put("TW_LAMP", p, face(x) - 90)  # its arm along the lane, over nobody's yard
                land.take(p, 2.21)
                break
    # Pieces of the sea left standing on the terraces, well apart.
    pools = []
    for q, a in sorted((q, a) for q in range(70, 251, 12) for a in range(0, 360, 6)):
        p = centre + q * np.array((math.cos(math.radians(a)), math.sin(math.radians(a))))
        if len(pools) < 5 and all(np.hypot(*(p - o)) > 88 for o in pools) and land.free(p, 12):
            y = [ground(p[0] + math.cos(t) * 10, p[1] + math.sin(t) * 10) for t in np.arange(8) * math.pi / 4]
            if max(y) - min(y) < 5:
                put("TW_POOL", p, rng.uniform(0, 360), max(y) - 0.2, 1.0)
                land.take(p, 13)
                pools.append(p)
    for p in pools[::2]:
        q = land.near(p, 4.5, 40)
        if q is not None:
            put("TW_CORAL", q, rng.uniform(0, 360), scale=round(float(rng.uniform(0.7, 1.1)), 2))
            land.take(q, 6)
    kit.free("TW_PENNANTS", "TW_SQUARE", "TW_QUAY", "TW_WALL_A", "TW_WALL_B", "TW_BASTION", "TW_LIGHT_FLOOR", "TW_CLOCK", "TW_POOL")

    print("RISES", dict(quay=round((top - foot) / (flight + 1), 2), gangway=round((deck - 0.9) / count, 2), flight=flight, treads=count), flush=True)
    for k, v in note.items():
        print("NOTE", k, [round(float(q), 1) for q in v], flush=True)
    print("PLACES", dict(lamps=lit, pools=len(pools), lines=len(hung), benches=seats, stair=round(float(long)), chunks=len(chunks)), flush=True)

    def eye(at, y, to, high):
        return (float(at[0]), float(y), float(at[1])), (float(to[0]), float(high), float(to[1]))
    south = on(min(range(0, int(walk[-1]), 4), key=lambda d: abs(np.hypot(*(on(d) - centre)) - 60) + (100 if on(d)[1] < centre[1] else 0)))
    gate = min((on(d) for d in range(0, int(walk[-1]), 4)), key=lambda p: abs(np.hypot(*(p - centre)) - 400) + (900 if (p - centre) @ (tower - centre) < 0 else 0))
    kit.view("01_air", *eye(centre + (tower - centre) * -0.1 + side * sx * 190, 520, centre + (tower - centre) * 0.7, 405))
    kit.view("02_road_in", *eye(gate, ground(*gate) + 9, centre + (tower - centre) * 0.95, 425))
    kit.view("03_square", *eye(south, ground(*south) + 6, plaza + (centre - plaza) * 0.1, level + 16))
    kit.view("04_light", *eye(tower + axes(yaw)[1] * 84 + axes(yaw)[0] * 24, floor + 7, tower, floor + 50))
    kit.view("05_door", *eye(tower + axes(yaw)[1] * 33 + axes(yaw)[0] * 5, floor + 5, tower, floor + 9))
    kit.view("06_room", *eye(tower + axes(yaw)[1] * 12.4, floor + 6, tower - axes(yaw)[1] * 8, floor + 6))
    foot_at = dock["at"] + side * sx * (30 + 2 * flight) - way * 30
    kit.view("07_quay", *eye(foot_at, foot + 7, dock["at"] + way * 14, dock["top"] + 10))
    kit.view("08_ship_sea", *eye(berth + way * 96 + side * sx * 66, dock["top"] + 24, berth, dock["top"] + 22))
    deck_at = berth - side * sx * 36
    kit.view("09_deck", *eye(deck_at, dock["top"] + deck + 12, berth + side * sx * 30, dock["top"] + deck + 5))
    kit.view("10_stair_down", *eye(plaza + down * 12 + across * 9, level + 6.5, plaza + down * 90, level - 22))
    bottom = plaza + down * (SQUARE + long + 20) - across * 3
    kit.view("11_stair_up", *eye(bottom, ground(*bottom) + 11, plaza, level + 6))
    w = wall_runs[0][len(wall_runs[0]) // 2]
    kit.view("12_wall_in", *eye(w["at"] - w["way"] * 34 + axes(w["face"])[0] * 14, ground(*(w["at"] - w["way"] * 34)) + 8, w["at"], w["top"] + 2))
    kit.view("13_wall_out", *eye(w["at"] + w["way"] * 74 + axes(w["face"])[0] * 40, w["top"] + 16, w["at"], w["top"] - 4))
    q = pools[0] if pools else plaza
    kit.view("14_pool", *eye(q + (centre - q) / np.hypot(*(centre - q)) * 20 + across * 22, ground(*q) + 9, q, ground(*q) + 7))
    q = note.get("crane", note["square"])
    kit.view("15_yard", *eye(np.array(q[:2]) + (centre - q[:2]) * 0.6 + across * 26, q[2] + 8, q[:2], q[2] + 13))
    kit.view("16_north", *eye(centre - (tower - centre) * 0.15, ground(*centre) + 7, tower, floor + 34))
    kit.finish()


if __name__ == "__main__":
    main()
