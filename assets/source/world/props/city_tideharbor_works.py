"""Tideharbor's works: the sea wall and the tide it holds back, the parted tide over the road, the lighthouse and the breaker that struck it,
the wreck in the air with her quay and gangway, the harbour square with the tide clock, the tide stair, and what stands along the streets.
The houses are another set.

The town's own force is tides that stay where they are put. The sea is four hundred studs below, but one great storm tide came up here
and never left. It stands behind the wall, it stands against the lighthouse in the moment it broke over it, and it holds up the ship it
wrecked. The harbour has worked round it ever since, in granite, tarred timber, iron and green copper. So water here is dark, smooth and
heavy, with foam only where it was torn, and everything built looks as if it expects the storm to finish.

Where things stand comes from continent/tideharbor.json, and the roads from places.json. What has no place of its own there (lamps,
pools, the square, the stair, the yard) finds free ground by itself, so the script still works when the plan is rerun.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
from prop_tools import ROOT, Set, Shape, ground
from build_land import paving  # noqa: E402
from sculpt_tools import curve, mix, stone
from town_wayhaven import lathe, shade

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
P = TOWNS["tideharbor"]
PALE, WALLS, ROOFS, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "WALLS", "ROOFS", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
OXBLOOD = P["ACCENT"][0]
SLATE, TEAL, COPPER, TAR = ROOFS
IRON, FRESH, CANVAS = shade(FOOT, 1.35), mix(WOOD, PALE, 0.42), mix(PALE, WOOD, 0.32)  # FRESH is new timber among the tarred
WEED = 0x3F4A36
FOAM = mix(PALE, WALLS[1], 0.35)
SEA = (shade(DEEP, 0.62), shade(DEEP, 0.82), DEEP, mix(DEEP, TEAL, 0.55), mix(TEAL, COPPER, 0.35), mix(COPPER, FOAM, 0.35))  # from the foot to just under the foam
WIDE = 28.6  # a piece of sea wall: a little more than its place, so that no wedge of light shows on the outside of the curve
rng = np.random.default_rng(61)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def sea(k):
    """Water, 0 at the foot of a wave to 1 under its foam."""
    k = min(max(k, 0.0), 0.999) * (len(SEA) - 1)
    return tone(mix(SEA[int(k)], SEA[int(k) + 1], k % 1), 0.03)


def granite():
    """One block of the harbour's stone: mostly grey, some bluish, some brown."""
    return tone((WALLS[0], WALLS[0], STONE, WALLS[1], STONE, WALLS[2])[rng.integers(6)], 0.08)


def tarred():
    return tone((TAR, shade(WOOD, 0.72), shade(WOOD, 0.85))[rng.integers(3)], 0.08)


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


def courses(s, x, y, z, high, count, color=None, rise=0.5, skip=None):
    """Blocks on a wall that faces +Z at z, or -Z when rise is negative: worn at the edges, and no two stand out alike."""
    n = max(1, round((y[1] - y[0]) / high))
    tall = (y[1] - y[0]) / n
    for row in range(n):
        cuts = [0, *(np.linspace(0, 1, count + 1)[1:-1] + (0.25 if row % 2 else -0.25) / count + rng.uniform(-0.07, 0.07, count - 1) / count), 1]
        for a, b in zip(cuts, cuts[1:]):
            l, r = x[0] + (x[1] - x[0]) * a + 0.08, x[0] + (x[1] - x[0]) * b - 0.08
            low, top, q, c = y[0] + row * tall + 0.08, y[0] + (row + 1) * tall - 0.08, z + rise * rng.uniform(0.45, 1.1), granite() if color is None else tone(color, 0.07)
            if skip and skip((l + r) / 2, (low + top) / 2):
                continue
            e = rng.uniform(0.2, 0.42, 4)
            back = [(l, low, z), (r, low, z), (r, top, z), (l, top, z)]
            front = [(l + e[0], low + e[1], q), (r - e[2], low + e[1], q), (r - e[2], top - e[3], q), (l + e[0], top - e[3], q)]
            faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            s.poly(back + front, faces if rise > 0 else [f[::-1] for f in faces], [c, shade(c, 0.8), shade(c, 0.9), shade(c, 1.08), shade(c, 0.9)])
    return s


def round_courses(s, radius, y, high, count, out=0.5, span=(0, 360), skip=None, deep=0.5, color=None):
    """Blocks round a tower. radius takes a height; span is the part of the circle in degrees; skip(angle, y) leaves a block out."""
    n = max(1, round((y[1] - y[0]) / high))
    tall, whole = (y[1] - y[0]) / n, span[1] - span[0] >= 360
    for row in range(n):
        step = (span[1] - span[0]) / count
        edges = [span[0] + step * k + (step * (0.5 * (row % 2) + rng.uniform(-0.12, 0.12)) if whole or 0 < k < count else 0) for k in range(count + 1)]
        if whole:
            edges[-1] = edges[0] + 360
        low, top = y[0] + row * tall + 0.08, y[0] + (row + 1) * tall - 0.08
        for a, b in zip(edges, edges[1:]):
            if skip and skip((a + b) / 2, (low + top) / 2):
                continue
            r, q, c = radius((low + top) / 2), out * rng.uniform(0.2, 1), granite() if color is None else tone(color, 0.06)
            g, e = 6 / r, 14 / r

            def at(t, h, d):
                return (math.sin(math.radians(t)) * (radius(h) + d), h, math.cos(math.radians(t)) * (radius(h) + d))
            pts = [at(t, h, -deep) for t, h in ((a + g * 0.1, low), (b - g * 0.1, low), (b - g * 0.1, top), (a + g * 0.1, top))]
            pts += [at(t, h, q) for t, h in ((a + e * 0.12, low + 0.25), (b - e * 0.12, low + 0.25), (b - e * 0.12, top - 0.25), (a + e * 0.12, top - 0.25))]
            s.poly(pts, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [c, shade(c, 0.8), shade(c, 0.9), shade(c, 1.08), shade(c, 0.9)])
    return s


def beam(s, a, b, wide, color=None, deep=None):
    """A squared timber between two points, a little thinner at its end."""
    return limb(s, [a, b], (wide * 0.72, wide * 0.66), lambda i, k: shade(tarred() if color is None else color, 1 - 0.08 * (k % 2)), 4, (deep or wide) / wide)


def ring(s, r, thick, at=(0, 0, 0), flat=True, color=IRON, sides=20):
    """An iron hoop, level or standing to face +Z."""
    pts = [np.array(at, float) + ((math.sin(a) * r, 0, math.cos(a) * r) if flat else (math.sin(a) * r, math.cos(a) * r, 0)) for a in np.linspace(0, 2 * math.pi, sides + 1)]
    return limb(s, pts, (thick,) * (sides + 1), color, 5)


def strap(s, a0, a1, r, y, high, color=IRON, step=10):
    """An iron band round part of a tower, bolted at each end."""
    n = max(1, round((a1 - a0) / step))
    for k in range(n):
        arc(s, a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n, r - 0.4, r + 0.3, y - high / 2, y + high / 2, tone(color, 0.06))
    for a in (a0 + 2, a1 - 2):
        t = math.radians(a)
        s.box((math.sin(t) * (r + 0.4), y, math.cos(t) * (r + 0.4)), (1.1, high * 1.5, 1.1), IRON, yaw=a)
    return s


def tuft(s, x, y, z, high, r):
    """Coarse shore grass, three or four blades."""
    for _ in range(int(r.integers(3, 5))):
        a, h = r.uniform(0, 6.28), high * r.uniform(0.6, 1.1)
        w = np.array((math.cos(a), 0, math.sin(a))) * 0.16
        tip = np.array((x, y + h, z)) + np.array((math.sin(a), 0, -math.cos(a))) * h * r.uniform(0.2, 0.6)
        b = np.array((x + r.uniform(-0.5, 0.5), y - 0.3, z + r.uniform(-0.5, 0.5)))
        s.poly([b - w, b + w, b + (w[2] * 1.4, 0, -w[0] * 1.4), tip], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], shade(WEED, r.uniform(0.75, 1.3)))
    return s


def lantern(s, at, size=1.0):
    """An iron cage with a copper cap; its light is a separate mesh at the same point."""
    x, y, z = at
    for a in range(4):
        t = math.pi / 2 * a + math.pi / 4
        s.beam((x + math.sin(t) * 1.1 * size, y - 1.6 * size, z + math.cos(t) * 1.1 * size), (x + math.sin(t) * 0.95 * size, y + 1.5 * size, z + math.cos(t) * 0.95 * size), 0.22 * size, IRON, 3)
    lathe(s, (x, y, z), [(1.0 * size, -1.9 * size), (1.25 * size, -1.6 * size), (0.9 * size, -1.45 * size)], IRON, 8)
    return lathe(s, (x, y, z), [(0.9 * size, 1.4 * size), (1.6 * size, 1.5 * size), (0.9 * size, 2.3 * size), (0.2 * size, 2.7 * size)], COPPER, 8)


# ---------------------------------------------------------------- the sea wall: y = 0 is the wall walk, +Z faces the sea
def sea_wall(kind):
    s, h = Shape(), WIDE / 2
    block(s, (-h, h), (-48, -21), (-8.4, 9), FOOT, (1.6, -1.6))
    block(s, (-h, h), (-21, -1.3), (-6.4, 6.4), shade(STONE, 0.62), (1.2, -1.2))
    mouth = (lambda x, y: abs(x - 1.6) < 4.4 and -19 < y < -8.6) if kind == "B" else None
    for k, (y0, y1) in enumerate(((-20.8, -16), (-16, -11.4), (-11.4, -7.2), (-7.2, -3.4), (-3.4, -1.4))):  # each row on the wall's lean
        courses(s, (-11, h - 0.15), (y0, y1), -6.3 + 0.061 * (y0 + 21), 9, (3, 4, 4, 5, 4)[k], rise=-0.75, skip=mouth)
    block(s, (-h, h), (-1.3, 0), (-4.6, 3.6), tone(shade(WALLS[1], 0.9), 0.03))  # the walk
    for zs, y0, y1, n in (((-6.9, -4.6), -1.5, 0.96, 5), ((3.6, 5.6), -1.3, 3.0, 4)):  # coping inside, breast wall outside, stone by stone
        cuts = [-10.9, *(np.linspace(-10.9, h, n + 1)[1:-1] + rng.uniform(-0.7, 0.7, n - 1)), h]
        for a, b in zip(cuts, cuts[1:]):
            top = y1 - rng.uniform(0, 0.12)
            s.hull([(x, y, z) for x, y, z, in ((a + 0.06, y0, zs[0]), (b - 0.06, y0, zs[0]), (a + 0.06, y0, zs[1]), (b - 0.06, y0, zs[1]), (a + 0.06, top - 0.4, zs[0]), (b - 0.06, top - 0.4, zs[0]),
                                               (a + 0.4, top, zs[0] + 0.35), (b - 0.4, top, zs[0] + 0.35), (a + 0.06, top - 0.1, zs[1]), (b - 0.06, top - 0.1, zs[1]))], granite())
    if kind == "A":  # stepped buttresses against the weight behind
        for x in (-4.6, 6.0):
            for y0, y1, z, w in ((-40, -19, -13.4, 2.5), (-19, -12, -11.6, 2.2), (-12, -6.6, -9.6, 1.95)):
                block(s, (x - w, x + w), (y0, y1), (z, -5.4), granite(), (0.5, 0))
                block(s, (x - w - 0.2, x + w + 0.2), (y1, y1 + 0.7), (z + 0.2, -5.4), shade(granite(), 0.9), (1.4, 0))
            s.hull([(x + a, y, z) for a in (-1.7, 1.7) for y, z in ((-6, -8.4), (-6, -5.4), (-3.4, -5.9))], shade(STONE, 0.9))
        for x in (0.6, 11.4):
            s.cylinder((x, -5.4, -6.2), 1.1, 0.9, IRON, 8, pitch=-90).box((x, -5.4, -7.2), (0.7, 0.7, 0.5), shade(IRON, 1.3), roll=45)
    else:  # an old culvert, barred and stained, which has not run since the tide stopped
        s.box((1.6, -13.9, -6.1), (8.4, 10.6, 1.4), 0x0B1115)
        for k in range(9):
            a0, a1 = (math.radians(-90 + 20 * (k + e)) for e in (0.03, 0.97))
            s.hull([(1.6 + math.sin(t) * r, -13.6 + math.cos(t) * r, z) for t in (a0, a1) for r in (4.0, 5.9) for z in (-7.6 - 0.3 * (k % 2), -6)], granite())
        for x in (-2.4, 5.6):
            block(s, (x - 1.1, x + 1.1), (-19.2, -13.7), (-7.6, -6), granite())
        for k in range(5):
            s.beam((-1.0 + 1.3 * k, -19, -7.1), (-1.0 + 1.3 * k, -9.9, -7.1), 0.42, IRON, 4)
        s.box((1.6, -14.5, -7.2), (7.4, 0.6, 0.6), IRON)
        for x, w in ((-0.4, 1.1), (2.2, 1.7), (4.0, 0.8)):  # stains
            s.hull([(x + a, y, z) for a, y in ((-w, -19), (w, -19), (w * 0.5, -31), (-w * 0.4, -29)) for z in (-7.5, -6)], shade(FOOT, 1.15))
    # The pier at the joint: taller than either neighbour, so a step in the wall ends against it.
    block(s, (-16.8, -10.6), (-48, -19), (-9.4, 9.6), FOOT, (1.4, -1.6))
    y = -19.0
    for k, tall in enumerate((5.2, 4.8, 4.4, 4.0, 3.4, 2.8)):
        w, inn = 3.05 - 0.08 * k, 8.1 - 0.16 * k
        s.hull([(-13.7 + sx * (w - (0.35 if e else 0)), y + (0.06 if e < 1 else tall - 0.06) , sz * (inn - (0.2 if e else 0)) + 0.1) for sx in (-1, 1) for sz in (-1, 1) for e in (0, 1)], granite())
        y += tall
    s.hull([(-13.7 + sx * 3.2, y, sz * 7.7) for sx in (-1, 1) for sz in (-1, 1)] + [(-13.7 + sx * 3.0, y + 0.9, sz * 7.4) for sx in (-1, 1) for sz in (-1, 1)] + [(-13.7, y + 2.6, sz * 5.8) for sz in (-1, 1)], SLATE)
    ring(s, 1.3, 0.28, (-13.7, -6.4, -8.4), flat=False, sides=9)
    return s.box((-13.7, -5, -8.2), (0.8, 0.8, 0.9), IRON)


BACK = curve([(11.4, -21, 0), (10.6, -10, 0), (10.4, 0, 0), (10.0, 7, 0), (8.4, 12.4, 0), (5.0, 15.6, 0), (0.8, 16.0, 0), (-3.2, 13.6, 0)], 2)
FRONT = curve([(5.5, -21, 0), (5.7, -10, 0), (5.7, 0, 0), (5.5, 5.4, 0), (4.6, 9.4, 0), (2.4, 12.2, 0), (-0.4, 13.2, 0), (-3.0, 12.9, 0)], 2)


def crest(seed):
    """The tide that stands behind the wall, dark and heavy, its lip just over the walk. Its ends keep one height, so two pieces meet."""
    s, r, outer, inner, m = Shape(), np.random.default_rng(seed), [], [], 15
    h, n = WIDE / 2 + 0.1, len(BACK)
    ease = np.sin(np.linspace(0, math.pi, m)) ** 0.7
    u = np.linspace(0, 1, m)
    lift = ease * (1.5 * np.sin(u * 7 + seed) + 1.0 * np.sin(u * 13 + 2 * seed))
    swell = ease * (0.9 * np.sin(u * 9 + 1.7 * seed) + 0.5 * np.sin(u * 17 + seed))
    tongue = ease * r.uniform(-0.6, 2.2, m)
    for i in range(m):
        x = -h + 2 * h * u[i]
        for rows, side in ((outer, BACK), (inner, FRONT)):
            row = []
            for j, (z, y, _) in enumerate(side):
                k, tip = max(0.0, (y - 3) / 12), max(0, j - n + 4) / 3
                row.append((x, y + lift[i] * k - tongue[i] * tip ** 2 * 1.2, z + swell[i] * (1 - tip) * (1 if side is BACK else 0.35 * k) - tongue[i] * tip * 0.9))
            rows.append(row)
    torn = r.uniform(0, 2.2, m)

    def color(i, j, which):
        if which == "edge" or j >= n - 2 - (torn[i] > 1.1) - (which == "outer" and torn[i] > 1.8):
            return tone(FOAM, 0.05)
        return sea(0.08 + 0.72 * (j / n) ** 1.3 + 0.05 * math.sin(i * 1.3 + j) + (0.14 if which == "inner" and j > 8 else 0))
    return loft(s, outer, inner, color)


def crest_light(seed):
    """One fine line of light wandering through the standing water: where the force holds it."""
    s, r = Shape(), np.random.default_rng(seed)
    a, b = r.uniform(0, 6, 2)
    limb(s, curve([(-11 + 3.2 * k, 5.6 + 2.1 * math.sin(k * 1.1 + a), 5.1 - 0.12 * abs(2.1 * math.sin(k * 1.1 + a))) for k in range(8)], 2), [0.05] + [0.13] * 13 + [0.04], LIGHT, 3)
    return s


def bastion():
    """Closes a run of the wall: a squat drum on a spread foot, with a storm lantern under a copper cap."""
    s = Shape()
    def r(y):
        return 9.0 - 0.055 * (y + 20)
    lathe(s, (0, 0, 0), [(11.4, -48), (10.4, -20), (8.6, -19.4), (7.4, 3.6)], lambda i, k: FOOT if i < 2 else shade(STONE, 0.6), 20)
    round_courses(s, r, (-19.6, 2.6), 3.7, 11, 0.5, deep=0.9)
    for k in range(12):  # corbels and the head they carry
        t = 30 * k
        o = np.array((math.sin(math.radians(t)), 0, math.cos(math.radians(t))))
        s.box(o * 8.6 + (0, 3.4, 0), (1.7, 1.9, 2.6), granite(), yaw=t)
    lathe(s, (0, 0, 0), [(8.2, 4.0), (10.2, 4.4), (10.4, 5.2), (9.9, 6.2), (8, 6.3)], lambda i, k: granite(), 16)
    for k in range(6):
        t = math.radians(60 * k + 30)
        o = np.array((math.sin(t), 0, math.cos(t)))
        beam(s, o * 4.6 + (0, 6, 0), o * 4.0 + (0, 15.4, 0), 0.8, IRON)
    ring(s, 4.3, 0.35, (0, 11, 0), sides=12)
    lathe(s, (0, 0, 0), [(4.2, 15.2), (5.9, 15.4), (5.7, 16.2), (3.2, 18.6), (1.3, 20.2), (0.7, 21), (0.1, 23.6)], lambda i, k: tone(COPPER, 0.08), 14)
    return s


def parted():
    """Half of the tide that stands open over the road. It rises behind the end of the wall and leans along +X, about to fall."""
    s, r = Shape(), np.random.default_rng(5)
    line = curve([(-2, -42, 16), (-2, -20, 15), (-1.6, -6, 14), (-0.4, 8, 12.6), (2.4, 20, 10.6), (7.4, 29, 8.4), (14, 34, 5.8), (20.6, 34.4, 3.4), (25.6, 31, 1.2)], 3)
    broad = curve([(14, 0, 0), (13.4, 0, 0), (13, 0, 0), (12.4, 0, 0), (11.8, 0, 0), (10.8, 0, 0), (9.6, 0, 0), (8.2, 0, 0), (6.4, 0, 0)], 3)
    n, across = len(line), np.linspace(-1, 1, 11)
    tongue = r.uniform(-1.0, 3.2, 11)
    outer, inner = [], []
    for k, (x, y, thick) in enumerate(line):
        d = line[min(k + 1, n - 1)][:2] - line[max(k - 1, 0)][:2]
        d = d / np.linalg.norm(d)
        out, tip = np.array((-d[1], d[0])), max(0, k - n + 6) / 5
        for rows, sign in ((outer, 1), (inner, -1)):
            row = []
            for j, v in enumerate(across):
                bulge = math.sqrt(max(0, 1 - 0.86 * v * v)) * thick / 2 + 0.55 * math.sin(k * 0.55 + v * 4) * (1 - tip)
                p = np.array((x, y)) + out * sign * max(bulge, 0.12) + d * tongue[j] * tip
                row.append((p[0], p[1], v * broad[k][0] + 0.6 * math.sin(k * 0.8)))
            rows.append(row)

    def color(i, j, which):
        if i > n - 4 - (j % 3 == 0) * 2 or which == "edge" and i > 12:
            return tone(FOAM, 0.05)
        return sea(0.05 + 0.75 * (i / n) ** 1.2 + (0.12 if which == "inner" else 0) + 0.05 * math.sin(i * 0.9 + j * 1.7))
    return loft(s, outer, inner, color)


# ---------------------------------------------------------------- the lighthouse: y = 0 is its floor, the door faces +Z
OUT_R, IN_R = 16.4, 13.4
HEAD, GALLERY, LAMP = 19.6, 77, 84  # where the shaft starts, the gallery's floor, and the middle of the lamp


def shaft_radius(y):
    return 15.0 - 5.2 * min(1.0, max(0.0, (y - HEAD) / (GALLERY - 5 - HEAD)))


def scar(a, y):
    """Where the breaker tore the stone away: true inside the wound, which has a stepped, broken edge."""
    d = (a - 26 + 180) % 360 - 180
    return ((d + 7 * math.sin(y * 0.9)) / 40) ** 2 + ((y - 49) / 15.5) ** 2 < 1


def arc(s, a0, a1, r0, r1, y0, y1, color, slope=0.0):
    """A block of a round wall between two angles in degrees; slope moves its outer top edge."""
    return s.hull([(math.sin(math.radians(a)) * (r + (slope if (y == y1 and r == r1) else 0)), y, math.cos(math.radians(a)) * (r + (slope if (y == y1 and r == r1) else 0))) for a in (a0, a1) for r in (r0, r1) for y in (y0, y1)], color)


def light_floor(drop, steps):
    """The footing, floor and steps. drop is how far the footing goes down."""
    s = Shape()
    lathe(s, (0, 0, 0), [(18.2, -drop), (17.6, -4.4), (17.9, -4), (17.8, -1.2), (17.0, -0.6), (17.0, 0)], lambda i, k: FOOT if i == 0 else granite(), 24)
    for n, (a, b, count) in enumerate(((0.3, 4, 6), (4, 8.6, 12), (8.6, 13.2, 18))):  # a floor laid in rings
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.02, 0.98)]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.08, b - 0.08) for y in (-0.2, 0.12)], granite() if n else SLATE)
    for a in (90, 150, 210, 270):  # raking buttresses between the windows
        t = math.radians(a)
        o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        for q, y0, y1, half in ((23.4, -drop, 0.6, 3.0), (21.6, 0.6, 6, 2.6), (19.6, 6, 11.4, 2.3)):
            s.hull([o * d + w * e * half + (0, y, 0) for e in (-1, 1) for d, y in ((15.9, y0), (q, y0), (15.9, y1), (q - 0.7, y1))], granite())
            s.hull([o * d + w * e * (half + 0.2) + (0, y, 0) for e in (-1, 1) for d, y in ((15.9, y1), (q - 0.5, y1), (15.9, y1 + 1.6), (q - 1.9, y1 + 0.5))], shade(granite(), 0.85))
    for k in range(steps):
        y = -1.0 * (k + 1)
        s.box((0, (y - drop) / 2, 16.2 + 2 * (k + 0.5) + 0.4), (15 + 2.4 * k, y + drop, 2.02), granite())
    return s


def light_wall():
    """A sixth of the round room, with one deep window. Its middle faces +Z."""
    s = Shape()
    for a0, a1, y0, y1 in ((-30, -18, 0, 17), (-18, -5.6, 0, 17), (5.6, 18, 0, 17), (18, 30, 0, 17), (-5.6, 5.6, 0, 6.2), (-5.6, 5.6, 12.2, 17)):
        arc(s, a0, a1, IN_R, OUT_R - 0.7, y0, y1, shade(STONE, 0.8))
    slot = lambda a, y: abs(a) < 8 and 5.4 < y < 13.4  # noqa: E731
    round_courses(s, lambda y: OUT_R - 0.4, (0.1, 17), 3.4, 5, 0.55, (-30, 30), slot, 0.35)
    for side in (-1, 1):
        s.box((side * 2.0, 9.2, 15.6), (1.1, 6.2, 2.6), granite())
    s.box((0, 12.9, 15.7), (6.4, 1.5, 2.9), granite()).box((0, 5.7, 15.8), (5.8, 1.1, 3.2), granite())
    for x in (-0.5, 0.5):
        s.beam((x, 6.2, 16.5), (x, 12.2, 16.5), 0.24, IRON, 4)
    for a in (-24, -12, 0, 12, 24):  # boarding inside, dark to the height of a chair back
        arc(s, a - 5.7, a + 5.7, IN_R - 0.35, IN_R + 0.1, 0.1, 3.4, tarred())
    arc(s, -30, 0, IN_R - 0.55, IN_R + 0.1, 3.4, 3.9, WOOD)
    arc(s, 0, 30, IN_R - 0.55, IN_R + 0.1, 3.4, 3.9, WOOD)
    t = math.radians(-30)
    return s.box((math.sin(t) * (IN_R - 0.2), 10.4, math.cos(t) * (IN_R - 0.2)), (1.3, 13.2, 1.3), tarred(), yaw=-30)


def light_jamb():
    """Beside the door: the piece between the first wall and the opening."""
    s = Shape()
    arc(s, -5.2, 5.2, IN_R, OUT_R - 0.5, 0, 17, shade(STONE, 0.8))
    y = 0.1
    for k, tall in enumerate((3.6, 2.8, 3.4, 3.1)):
        w = 5.1 if k % 2 else 4.4
        arc(s, -w, w, OUT_R - 0.7, OUT_R + 0.55 + 0.15 * (k % 2), y, y + tall - 0.1, granite())
        y += tall
    return s


def light_lintel():
    s = Shape()
    for a in (-20, -10, 0, 10):
        arc(s, a, a + 10, IN_R, OUT_R - 0.6, 13, 17, shade(STONE, 0.8))
    s.hull([(x, y, z) for x in (-7.6, 7.6) for y, z in ((13.0, 14.6), (13.0, 17.9), (16.0, 14.6), (16.0, 17.5))], tone(WALLS[0]))  # one great stone, cracked and pinned
    s.box((-2.2, 14.5, 17.8), (0.9, 3.6, 0.5), IRON).box((1.4, 14.2, 17.85), (3.2, 0.7, 0.5), IRON, roll=14)
    s.hull([(x, y, z) for x in (-8.4, 8.4) for y, z in ((18.9, 15), (18.2, 15), (16.9, 21.4), (16.4, 21.4))], COPPER)
    for k in range(6):
        x = -7 + 2.8 * k
        s.hull([(x + e, y, z) for e in (-0.14, 0.14) for y, z in ((19.3, 15), (18.8, 15), (17.2, 21.5), (16.8, 21.5))], shade(COPPER, 0.8))
    for x in (-7.2, 7.2):
        beam(s, (x, 13.6, 17), (x, 16.6, 20.8), 0.7, IRON)
    return s


def light_door():
    """The storm door, standing open against the wall. Hinged at x = 0; it runs along +X and faces +Z."""
    s = Shape()
    for k in range(5):
        s.box((0.9 + 1.75 * k, 6.35, 0), (1.68, 12.5, 0.6), tone(OXBLOOD, 0.09))
    for y in (2.4, 10.2):
        s.box((4.3, y, 0.42), (8.6, 0.9, 0.3), IRON).box((4.3, y, -0.42), (8.4, 1.3, 0.4), tarred())
    beam(s, (0.8, 2.8, -0.45), (7.8, 9.8, -0.45), 1.1)
    return ring(s, 0.7, 0.16, (7.4, 6.2, 0.7), flat=False, sides=9)


def light_shaft():
    """The tower itself: battered granite, with a wound two storeys high that was never closed, only banded and splinted."""
    s = Shape()
    lathe(s, (0, 0, 0), [(16.9, 17.0), (17.5, 17.6), (17.5, 18.8), (15.4, 20.2)], lambda i, k: granite(), 24)  # the ceiling of the room
    lathe(s, (0, 0, 0), [(shaft_radius(y) - 1.9, y) for y in (19, 32, 45, 58, 73)], shade(FOOT, 0.9), 20)
    round_courses(s, shaft_radius, (HEAD + 0.4, GALLERY - 5), 3.7, 13, 0.5, skip=scar, deep=2.0)
    r = np.random.default_rng(12)
    for _ in range(12):  # broken ends of stone in the edge of the wound
        t = r.uniform(0, 2 * math.pi)
        a, y = math.radians(26 + 37 * math.cos(t)), 49 + 14.5 * math.sin(t)
        q = shaft_radius(y) - 0.7
        s.rock((math.sin(a) * q, y, math.cos(a) * q), (3.6, 2.8, 2.6), granite(), int(r.integers(99)), 10)
    for y, a0, a1 in ((41, -30, 84), (50, -34, 88), (59, -26, 78)):
        strap(s, a0, a1, shaft_radius(y) + 0.75, y, 1.3)
    for a in (2, 50):  # splints
        t = math.radians(a)
        o = np.array((math.sin(t), 0, math.cos(t)))
        beam(s, o * (shaft_radius(33) + 1.5) + (0, 33, 0), o * (shaft_radius(66) + 1.5) + (0, 66, 0), 1.7)
    for a, y in ((-62, 30), (72, 27), (-48, 56), (-20, 68)):  # deep little windows on the stair
        t, q = math.radians(a), shaft_radius(y)
        o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        for e, h, wide, high in ((0, 2.6, 4.2, 1.1), (0, -2.5, 3.8, 0.9), (-1.35, 0, 0.9, 4.4), (1.35, 0, 0.9, 4.4)):
            s.box(o * (q + 0.3) + w * e + (0, y + h, 0), (wide, high, 1.6), granite(), yaw=a)
    # Corbels, gallery and its rail.
    for k in range(16):
        a = 22.5 * k
        t = math.radians(a)
        o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t))) * 0.75
        s.hull([o * q + w * e + (0, y, 0) for e in (-1, 1) for q, y in ((9, GALLERY - 6.4), (10.2, GALLERY - 6), (12.6, GALLERY - 2.6), (12.6, GALLERY - 1.6), (9, GALLERY - 1.6))], granite())
        beam(s, o * 12.9 + (0, GALLERY - 0.4, 0), o * 13.1 + (0, GALLERY + 3.6, 0), 0.34, IRON)
    lathe(s, (0, 0, 0), [(9, GALLERY - 2), (13.2, GALLERY - 1.7), (13.6, GALLERY - 1.2), (13.5, GALLERY - 0.3), (6, GALLERY)], lambda i, k: granite(), 24)
    for y in (1.9, 3.5):
        ring(s, 13.05, 0.16, (0, GALLERY + y, 0), sides=16)
    # The lantern room: iron, glass long gone, and a copper roof.
    lathe(s, (0, 0, 0), [(6.8, GALLERY - 0.4), (6.6, GALLERY + 2), (6.9, GALLERY + 2.3), (5.8, GALLERY + 2.6)], lambda i, k: tone(STONE), 16)
    for k in range(8):
        t = math.radians(45 * k + 22.5)
        o = np.array((math.sin(t), 0, math.cos(t)))
        beam(s, o * 6.1 + (0, GALLERY + 2, 0), o * 6.1 + (0, GALLERY + 13, 0), 0.62, IRON)
    ring(s, 6.1, 0.24, (0, GALLERY + 7.4, 0), sides=16)
    lathe(s, (0, 0, 0), [(6, GALLERY + 12.4), (8.4, GALLERY + 12.6), (8.6, GALLERY + 13.4), (7.2, GALLERY + 15.6), (5.0, GALLERY + 17.8), (2.6, GALLERY + 19.4), (1.3, GALLERY + 20), (1.2, GALLERY + 21.2), (0.2, GALLERY + 22), (0.12, GALLERY + 24.6)],
          lambda i, k: tone(COPPER, 0.09) if i > 1 else shade(COPPER, 0.7), 16)
    return s


def light_tide():
    """The breaker that struck the tower, still standing against its seaward side and hanging over the lantern; and the water that fills
    the wound it made."""
    s, r = Shape(), np.random.default_rng(8)
    path = curve([(-23.5, -14, 8), (-23.0, 6, 8), (-21.6, 24, 7.4), (-20.4, 44, 6.8), (-20.2, 62, 6.6), (-20.8, 80, 6.4), (-19.4, 94, 6.0), (-13.6, 104, 5.4), (-4.6, 108, 4.4), (4, 106.6, 2.8), (9.6, 101.4, 0.8)], 3)
    half = curve([(17, 0, 0), (16.6, 0, 0), (15, 0, 0), (13.6, 0, 0), (13.6, 0, 0), (15.4, 0, 0), (17.6, 0, 0), (18.4, 0, 0), (17.4, 0, 0), (15.4, 0, 0), (12.6, 0, 0)], 3)
    n, across = len(path), np.linspace(-1, 1, 15)
    tongue, side = r.uniform(-1.4, 4.6, 15), r.uniform(-1.3, 1.6, (n, 2))
    outer, inner = [], []
    for k, (z, y, thick) in enumerate(path):
        d = path[min(k + 1, n - 1)][:2] - path[max(k - 1, 0)][:2]
        d = d / np.linalg.norm(d)
        out, tip = np.array((-d[1], d[0])), max(0, k - n + 7) / 6
        hug = 8.5 * (1 - 0.75 * max(0, (y - 78) / 30))  # its edges wrap forward round the stone
        for rows, sign in ((outer, 1), (inner, -1)):
            row = []
            for j, v in enumerate(across):
                body = math.sqrt(max(0, 1 - 0.9 * v * v)) * thick / 2 + 0.5 * math.sin(k * 0.5 + v * 5) * (1 - tip)
                p = np.array((z, y)) + out * sign * max(body, 0.12) + d * tongue[j] * tip
                row.append((v * half[k][0] + (side[k][0 if v < 0 else 1] * (1 if v > 0 else -1) if abs(v) == 1 else 0), p[1] - 1.5 * tip * v * v, p[0] + hug * v * v * (1 - 0.5 * tip)))
            rows.append(row)

    def color(i, j, which):
        if i > n - 5 - (j * 7 % 3) or which == "edge" and i > 12 or (j in (0, 13) and i > 14 and (i * 5 + j) % 3 == 0):
            return tone(FOAM, 0.05)
        return sea(0.06 + 0.72 * (i / n) ** 1.3 + (0.1 if which == "inner" else 0) + 0.05 * math.sin(i * 0.8 + j * 1.3))
    loft(s, outer, inner, color)
    # The wound: water standing where the stone was.
    outer, inner = [], []
    for y in np.linspace(32.5, 65.5, 12):
        q = shaft_radius(y)
        rows = [], []
        for a in np.linspace(-20, 72, 13):
            t, b = math.radians(a), 0.4 * math.sin(a * 0.11 + y * 0.35)
            rows[0].append((math.sin(t) * (q - 0.45 + b), y, math.cos(t) * (q - 0.45 + b)))
            rows[1].append((math.sin(t) * (q - 1.9), y, math.cos(t) * (q - 1.9)))
        outer.append(rows[0])
        inner.append(rows[1])
    return loft(s, outer, inner, lambda i, j, w: sea(0.34 + 0.12 * math.sin(i * 1.1 + j * 0.8) + 0.02 * i))


def light_thread():
    """Fine lines of light where the force holds: across the wound, and up the back of the breaker."""
    s = Shape()
    for a0, a1, y0, y1, w in ((-40, 96, 38, 62, 3.2), (-52, 80, 60, 45, -2.6)):
        pts = []
        for u in np.linspace(0, 1, 26):
            y, a = y0 + (y1 - y0) * u + w * math.sin(u * 9), math.radians(a0 + (a1 - a0) * u)
            q = shaft_radius(y) + 2.5 + 0.7 * math.sin(u * 14)
            pts.append((math.sin(a) * q, y, math.cos(a) * q))
        limb(s, pts, [0.03] + [0.17] * 24 + [0.03], LIGHT, 4)
    return s


def light_lamp():
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.6, -3.6), (2.2, -2.8), (3.1, -1.1), (3.1, 1.1), (2.2, 2.8), (0.6, 3.6)], lambda i, k: shade(WARM, (1.0, 1.1)[k % 2]), 12)


def light_lens():
    """The iron frame that turns round the lamp."""
    s = Shape()
    for y in (-3.4, 3.4):
        ring(s, 4.3, 0.26, (0, y, 0), color=METAL, sides=16)
    for k in range(6):
        t = math.pi / 3 * k
        s.beam((math.sin(t) * 4.3, -3.4, math.cos(t) * 4.3), (math.sin(t) * 4.3, 3.4, math.cos(t) * 4.3), 0.36, METAL, 4)
    for t in (0, math.pi):  # two shutters, so the light sweeps
        o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        s.hull([o * (q + 4.2 - 0.12 * abs(e)) + w * e + (0, y, 0) for e in (-2.4, 0, 2.4) for y in (-3, 3) for q in (0, 0.3)], IRON)
    return s


def light_windows():
    """The room's windows and those on the stair, lit from inside."""
    s = Shape()
    for a in range(60, 301, 60):
        s.add(Shape().box((0, 9.2, 14.4), (3.0, 6, 2.6), WARM), yaw=a)
    for a, y in ((-62, 30), (72, 27), (-48, 56), (-20, 68)):
        s.add(Shape().box((0, y, shaft_radius(y) + 0.25), (1.8, 4.1, 0.9), WARM), yaw=a)
    return s


def light_room():
    """What the keeper needs: a desk with the log, shelves, spare parts for the lamp, a stool, a coat on its peg, and the standing water that
    comes up through the floor, bound in iron. The chair is pushed back; nobody is there."""
    s = Shape()
    lathe(s, (0, 0, -8), [(4.0, 0), (3.9, 1.7), (3.5, 2.1), (3.0, 2.1), (2.8, 1.4)], lambda i, k: SEA[2] if i == 3 else granite(), 14)
    rows = curve([(2.4, 1.2, 0), (1.75, 3.4, 0), (1.5, 7, 0), (1.55, 11, 0), (1.9, 14.6, 0), (2.7, 16.9, 0)], 2)
    tube(s, [[(math.sin(a) * r * (1 + 0.05 * math.sin(3 * a + y)), y, -8 + math.cos(a) * r) for a in np.arange(12) * math.pi / 6] for r, y, _ in rows], lambda i, k: sea(0.3 + 0.04 * i + 0.08 * math.sin(k + i)))
    for y in (4.4, 9.2, 13.6):
        ring(s, 2.0, 0.24, (0, y, -8), sides=12)
    for t in (0.9, 3.0, 5.1):
        s.beam((math.sin(t) * 2.1, 2, -8 + math.cos(t) * 2.1), (math.sin(t) * 2.1, 16.9, -8 + math.cos(t) * 2.1), 0.42, IRON, 4)
    # The desk.
    for k in range(3):
        s.box((-9.9 + 1.4 * k, 3.05, -0.6), (1.36, 0.45, 9), tone(WOOD, 0.1))
    for z in (-4.4, 3.2):
        for x in (-10.2, -7):
            beam(s, (x, 0.1, z), (x, 2.9, z), 0.6)
    s.box((-8.4, 3.45, -1.2), (2.3, 0.3, 3.2), shade(OXBLOOD, 0.7), yaw=12).box((-8.4, 3.66, -1.2), (2.0, 0.2, 2.9), PALE, yaw=12)
    s.cylinder((-9.6, 3.3, 2.4), 0.5, 1.3, METAL, 8, 0.35).cylinder((-7.4, 3.3, 1.7), 0.4, 0.8, granite(), 8)
    for x, z in ((-5.4, -2.4), (-4.0, -2.2), (-5.2, -1.0), (-3.8, -0.8)):
        beam(s, (x, 0.1, z), (x, 2.0, z), 0.35)
    s.box((-4.6, 2.15, -1.6), (2.0, 0.35, 2.0), WOOD, yaw=-8).box((-3.7, 3.4, -1.4), (0.3, 2.4, 1.9), WOOD, yaw=-8)
    # Shelves: ledgers, tins of oil, coiled line.
    for y in (0.6, 4.2, 7.8):
        s.box((10.2, y, -0.6), (2.6, 0.4, 9), WOOD)
        for k in range(7):
            z, c = -4.4 + k * 1.25, (OXBLOOD, SLATE, WALLS[2], TEAL, TAR)[(k * 3 + int(y)) % 5]
            if (k + int(y)) % 4 == 0:
                s.cylinder((10.2, y + 0.2, z), 0.55, 1.5, METAL if k % 2 else IRON, 8)
            else:
                s.box((10.3, y + 1.15, z), (1.6, 1.9 - 0.2 * (k % 3), 0.8), tone(shade(c, 0.9), 0.06), pitch=(k % 3 - 1) * 5)
    for z in (-5.3, 4.1):
        s.box((10.2, 5, z), (2.8, 10, 0.4), tarred())
    for j in range(3):  # line coiled by the door, and an oil keg
        lathe(s, (-6.6, 0.12 + j * 0.7, 7.6), [(1.7, 0), (2.1 - 0.15 * j, 0.35), (1.7, 0.7)], tone(CANVAS, 0.06), 12)
    lathe(s, (7.0, 0.12, 7.2), [(1.2, 0), (1.55, 1), (1.6, 1.7), (1.2, 2.9)], lambda i, k: tarred(), 12)
    # A coat and a hat's empty peg.
    s.box((-10.4, 8.6, 6.2), (0.4, 0.5, 3.4), WOOD, yaw=-59)
    limb(s, [(-10.0, 8.6, 5.6), (-9.9, 6.6, 5.6), (-9.8, 3.6, 5.6)], (0.4, 1.0, 1.25), TAR, 7, 0.45)
    return s


# ---------------------------------------------------------------- the ship: y = 0 is the middle of her deck; bow is +1 or -1 along X
LONG, BEAM, KEEL = 50, 13, 15.5
RUN_FROM = -6.2  # where the gangway starts, from the middle of the wall
SECTION = np.array([(1.0, 0, 1.0), (1.06, 0.16, 0.8), (1.02, 0.34, 0.6), (0.86, 0.55, 0.4), (0.56, 0.78, 0.2), (0.05, 1.0, 0)])  # half width, depth, how far it follows the stem
STRAKES, STATIONS = 10, 27
HOLES = (((13, 20), (2, 6), 1), ((6, 10), (4, 7), -1), ((19, 22), (3, 5), -1), ((4, 6), (2, 4), 1))  # stations, strakes and side of what is torn out of her


def hull_at(t):
    """Half width, deck height and depth of the hull at t, -1 (stern) to 1 (bow)."""
    wide = BEAM * (1 - max(0, t + 0.05) ** 2.4 * 0.97) * (1 - 0.3 * max(0, -t - 0.25) ** 1.4)
    return wide, 9.5 * max(0, abs(t) - 0.52) ** 1.35 * (1.5 if t > 0 else 1.3), KEEL * (1 - 0.72 * max(0, t) ** 2.6 - 0.42 * max(0, -t) ** 2.4)


def skin(bow, i, j, side, out=0.0):
    """A point on the hull: station i, strake line j, side +1 or -1, moved out by so many studs."""
    t, u = -1 + 2 * i / (STATIONS - 1), np.linspace(0, 1, 6)
    w, top, deep = hull_at(t)
    z, d, k = (float(np.interp(j / STRAKES, u, SECTION[:, c])) for c in range(3))
    return np.array((bow * (LONG * t + 7 * max(0, t) ** 3 * k), top - deep * d - out * 0.35 * d, side * (max(w * z, 0.6) + out)))


def ship_hull(bow):
    """A wreck half mended: tarred strakes, copper sheathing gone in patches, holes with the ribs showing, and new pale planks."""
    s, n = Shape(), STATIONS
    rings = [[tuple(skin(bow, i, j, 1)) for j in range(STRAKES + 1)] + [tuple(skin(bow, i, j, -1)) for j in range(STRAKES, -1, -1)] for i in range(n)]
    seams = rng.uniform(0.72, 1.12, (n, STRAKES * 2 + 2))

    def color(i, k):
        if k == 2 * STRAKES + 1:
            return tone(mix(WOOD, STONE, 0.45), 0.07)  # the deck, bleached
        side, j = (1, k) if k <= STRAKES else (-1, 2 * STRAKES - k)
        if any(a <= i < b and c <= j < d and side == e for (a, b), (c, d), e in HOLES):
            return 0x0A0F13
        if j > 5:
            return tone(COPPER, 0.1) if seams[i, k] > 0.84 else shade(TAR, 0.8)
        return shade(TAR if j % 3 else WOOD, 0.86 * seams[i - i % 3, k])
    tube(s, rings, color)
    for (a, b), (c, d), side in HOLES:
        for i in np.arange(a, b + 0.1, 0.8):  # ribs
            limb(s, [skin(bow, i, j, side, -0.1) for j in np.linspace(c, d, 5)], (0.5,) * 5, WOOD, 4)
        for q, j in enumerate(range(c, d, 2)):  # new planks, not yet all the way across
            i0, i1 = a - 0.6, a + (b - a) * (0.75 - 0.3 * (q % 2))
            s.hull([skin(bow, i, j + e, side, o) for i in (i0, i1) for e in (0.08, 0.9) for o in (0.02, 0.45)], tone(FRESH, 0.05))
    for side in (-1, 1):  # wale, and iron riders over the worst of her
        for i in range(n - 2):
            s.hull([skin(bow, i + a, 1.5 + e, side, o) for a in (0, 1) for e, o in ((-0.5, 0.05), (0.5, 0.05), (0, 0.75))], shade(WOOD, 0.8))
        for i in (11.6, 21.2):
            limb(s, [skin(bow, i, j, side, 0.5) for j in np.linspace(0.4, 8.5, 8)], (0.6,) * 8, IRON, 4, 0.6)
    limb(s, [skin(bow, i, STRAKES, 1) * (1, 1, 0) - (0, 0.7, 0) for i in range(0, n, 2)], (0.9,) * 14, tarred(), 4)
    # Raised decks fore and aft, reached by a few steps.
    for a, b, high in ((0.5, 0.9, 5), (-0.98, -0.56, 6)):
        cuts = np.linspace(a, b, 7)
        for t0, t1 in zip(cuts, cuts[1:]):
            q = [(bow * LONG * t, y, side * hull_at(t)[0] * 0.93) for t in (t0, t1) for side in (-1, 1) for y in (-1, high)]
            s.hull(q, tarred())
            s.hull([(x, high + e, z * 1.05) for x, y, z in q if y > 0 for e in (0.02, 0.5)], tone(mix(WOOD, STONE, 0.45), 0.08))
        edge = a if a > 0 else b
        for k in range(high):  # beside the foremast, or straight up to the wheel
            x, y = bow * (LONG * edge + (-1 if a > 0 else 1) * (0.7 + 1.6 * (high - 1 - k))), (high + 0.5) * (k + 1) / (high + 1)
            s.box((x, y / 2 - 0.5, 5.4 if a > 0 else 0), (1.66, y + 1, 6 if a > 0 else 8), tone(WOOD, 0.1))
    # Stem, and a bowsprit that snapped.
    limb(s, [(bow * 49, -4, 0), (bow * 55, 3, 0), (bow * 58, 11, 0)], (1.5, 1.4, 0.9), tarred(), 5)
    limb(s, [(bow * 46, 7, 0), (bow * 60, 13, 0), (bow * 71, 17.4, 0)], (1.6, 1.35, 1.1), WOOD, 9)
    for y, z, q in ((0.5, 0.3, 4), (-0.4, -0.4, 2.6), (0.1, -0.7, 3)):
        limb(s, [(bow * 70.4, 17.2 + y, z), (bow * (70.4 + q), 17.4 + y + q * 0.4, z)], (0.5, 0.05), FRESH, 3)
    # The stern gallery: four lit panes under a heavy rail.
    s.hull([(bow * x, y, z * e) for e in (-1, 1) for x, y, z in ((-48.4, 0, 8), (-50.8, 0, 7.6), (-48.4, 13.6, 9.2), (-53.4, 13.6, 9.2))], tarred())
    for z in (-7.4, -3.7, 0, 3.7, 7.4):
        s.hull([(bow * x, y, z + e) for e in (-0.45, 0.45) for x, y in ((-50.8, 3), (-51.6, 3), (-53, 12), (-54, 12))], WOOD)
    for y, x in ((3.6, -51.2), (11.6, -53)):
        s.box((bow * x, y, 0), (1.8, 0.8, 17), WOOD)
    s.box((bow * -51.4, 14.2, 0), (5.4, 1, 20), tarred())
    beam(s, (bow * -51.6, 14, 6.6), (bow * -53.2, 22, 6.8), 0.8)
    lantern(s, (bow * -53.4, 24.4, 6.8), 1.2)
    s.cylinder((bow * -38, 6.5, 0), 0.6, 3.2, WOOD, 8)  # the wheel, lashed
    wheel = ring(Shape(), 2.0, 0.24, (0, 0, 0), flat=False, color=WOOD, sides=12)
    for k in range(4):
        t = math.pi / 4 * k
        wheel.beam((math.sin(t) * -2.7, math.cos(t) * -2.7, 0), (math.sin(t) * 2.7, math.cos(t) * 2.7, 0), 0.24, WOOD, 4)
    s.add(wheel, (bow * -37.2, 10.2, 0), 90)
    # A deck where work stopped at noon: planks, a trestle with one clamped to it, a keg of nails, a hatch.
    for k, (x, z, w) in enumerate(((12, 8.4, 1.6), (12.4, 6.9, 1.4), (11.6, 7.7, 1.5))):
        s.box((bow * x, 0.4 + 0.55 * (k == 2), z), (15, 0.5, w), tone(FRESH, 0.06), yaw=2 * k)
    for x in (-19.5, -13.5):
        for e in (-1, 1):
            beam(s, (bow * x, 0, -8 + e * 1.3), (bow * x, 2.8, -8 + e * 0.3), 0.4)
    s.box((bow * -16.6, 3.05, -8), (11, 0.45, 1.5), tone(FRESH, 0.05)).box((bow * -13.5, 3.5, -8), (0.5, 0.9, 1.9), IRON)
    lathe(s, (bow * -21.6, 0, -6.4), [(0.9, 0), (1.15, 0.9), (0.95, 1.9)], lambda i, k: tarred(), 10)
    s.box((bow * 3, 0.35, 2), (7.4, 0.7, 7.4), WOOD)
    for k in range(5):
        s.box((bow * (0.2 + 1.4 * k), 0.75, 2), (0.5, 0.35, 6.6), IRON)
    return s


def ship_rail(bow, side, gap=None):
    """One bulwark. gap leaves the place where the gangway comes aboard. Raised decks take it up with them."""
    s, cuts = Shape(), [-0.98, -0.77, -0.56, -0.44, -0.33, -0.22, -0.11, 0, 0.11, 0.22, 0.36, 0.5, 0.64, 0.78, 0.9]
    for k, (t0, t1) in enumerate(zip(cuts, cuts[1:])):
        if gap and t0 * LONG < gap and t1 * LONG > -gap:
            continue
        base = 6.4 if t1 <= -0.56 else 5.4 if t0 >= 0.5 else 0
        w = [hull_at(t)[0] * (0.96 if base else 1.0) for t in (t0, t1)]
        tops = [max(base, hull_at(t)[1]) for t in (t0, t1)]
        x, new = [bow * LONG * t for t in (t0, t1)], (k * 5 + (side > 0)) % 7 == 0
        for y0, y1, c in ((None, 1.5, None), (1.62, 3.1, FRESH if new else None)):
            s.hull([(x[i], (min(tops) - 1 if h == 0 and y0 is None else tops[i] + (y0 if h == 0 else y1)), side * (w[i] - d)) for i in (0, 1) for h in (0, 1) for d in (0.15, 0.75)], tarred() if c is None else tone(c))
        s.hull([(x[i], tops[i] + 3.12 + h, side * (w[i] - d)) for i in (0, 1) for h in (0, 0.55) for d in (-0.3, 1.2)], tone(WOOD, 0.1))
        for i in (0, 1):
            s.box((x[i], tops[i] + 1.4, side * (w[i] - 1.0)), (0.8, 3.4, 0.7), tarred())
    return s


MASTS = ((-10, 31, 1.75), (19, 54, 1.45))  # place along the deck, height, thickness; the first one snapped


def ship_rig(bow):
    s = Shape()
    for (x, high, r), whole in zip(MASTS, (False, True)):
        limb(s, [(bow * x, -1, 0), (bow * (x - 0.5), high * 0.5, 0), (bow * (x - 1), high, 0)], (r, r * 0.92, r * (0.55 if whole else 0.85)), lambda i, k: tone(WOOD, 0.08), 10)
        for y in (0.08, 0.36, 0.7):
            lathe(s, (bow * (x - y), high * y, 0), [(r * 0.9, -0.7), (r * 1.18, -0.6), (r * 1.18, 0.6), (r * 0.9, 0.7)], IRON, 10)
        for z in (-1, 1):  # shrouds
            top = high * (0.72 if whole else 0.9)
            for e in (-7, 4):
                s.beam((bow * (x - 0.8), top, 0), (bow * (x + e), 3, z * 12.0), 0.24, shade(CANVAS, 0.6), 3)
    x, high, r = MASTS[0]
    for k in range(6):  # the splintered head, and the topmast hanging in its own rigging
        t = math.pi / 3 * k
        limb(s, [(bow * (x - 1) + math.sin(t), high - 0.6, math.cos(t)), (bow * (x - 1) + math.sin(t) * 1.3, high + 2.6 + 2.2 * (k % 3), math.cos(t) * 1.3)], (0.7, 0.05), FRESH, 3)
    a, b = np.array((bow * (x + 3.5), high + 4, 3.4)), np.array((bow * (x - 19), 11.5, -5.5))
    limb(s, [a, b], (1.05, 0.7), lambda i, k: tone(WOOD, 0.08), 8)
    for u in (0.12, 0.45):
        s.beam(a + (b - a) * u, (bow * (x - 1), high - 1.5, 0), 0.22, shade(CANVAS, 0.6), 3)
    x, high, r = MASTS[1]
    limb(s, [(bow * (x + 4.6), high * 0.7, -14.5), (bow * (x + 1.4), high * 0.73, 0), (bow * (x - 1.8), high * 0.76, 14.5)], (0.55, 0.85, 0.55), WOOD, 7)  # the fore yard, braced round
    return s.beam((bow * x, high * 0.95, 0), (bow * 58, 13, 0), 0.24, shade(CANVAS, 0.6), 3).beam((bow * (x - 1), high * 0.95, 0), (bow * -9, 29, 0), 0.24, shade(CANVAS, 0.6), 3)


def ship_sails(bow):
    """What is left of the foresail: plain storm canvas on the braced yard, patched once and torn along the foot."""
    s, r, outer, inner = Shape(), np.random.default_rng(4), [], []
    rows, cols, (x, high, _) = 10, 15, MASTS[1]
    rag = r.uniform(-1, 7, cols)
    for i in range(rows):
        u, row = i / (rows - 1), []
        for j in range(cols):
            v = -1 + 2 * j / (cols - 1)
            drop = u * (23 - rag[j] * u ** 2 - 5 * (v > 0.55))
            row.append(np.array((bow * (x + 1.4 - 3.2 * v + 4.4 * math.sin(math.pi * u * 0.7) * (1 - 0.6 * v * v) + 1.0), high * (0.73 + 0.03 * v) - 0.8 - drop, 13.6 * v * (1 - 0.1 * u))))
        outer.append(row)
        inner.append([p - (bow * 0.3, 0, 0) for p in row])
    loft(s, outer, inner, lambda i, j, w: tone(mix(CANVAS, WALLS[2], 0.8), 0.04) if 3 <= i < 6 and 4 <= j < 7 else tone(CANVAS, 0.05 if j % 4 else 0.02) if j % 4 else shade(CANVAS, 0.88))
    return s


def ship_tide(low):
    """The swell that lifted her and stayed: one dark column of sea standing on the hill, spread under her keel. low is its foot."""
    s, n, outer, inner = Shape(), 19, [], []
    for i in range(n):
        t = -0.8 + 1.5 * i / (n - 1)
        w, top, deep = hull_at(abs(t) * 0.9)
        end = math.sin(math.pi * i / (n - 1)) ** 0.5
        wob = 0.8 * math.sin(i * 1.7)
        high = -deep * (0.92 - 0.46 * end) + wob * 0.5
        far = [(w * 0.95 + 3.4 * end + 0.5, high + 0.6), (w * 0.95 + 5 * end + 0.4, high - 2.6), (w * 0.82 + 5 * end, -deep * 0.86 - 1.5), (w * 0.6 + 3.4 * end, -deep - 2.4 * end), (w * 0.3 + 2, -deep - 1 - 5.4 * end), (0, -deep - 1 - 6.6 * end)]
        near = [(w * 0.9, high - 0.4), (w * 0.86, high - 2.6), (w * 0.66, -deep * 0.82), (w * 0.4, -deep * 0.92), (w * 0.2, -deep * 0.97), (0, -deep + 0.2)]
        x = LONG * t
        outer.append([(x, y, z) for z, y in far] + [(x, y, -z) for z, y in far[-2::-1]])
        inner.append([(x, y, z) for z, y in near] + [(x, y, -z) for z, y in near[-2::-1]])
    loft(s, outer, inner, lambda i, j, w: tone(FOAM, 0.05) if w == "edge" else sea(0.6 - 0.09 * min(j, 9 - j) + 0.05 * math.sin(i + j)))
    top, rings = -KEEL - 1.6, []
    for u in np.linspace(0, 1, 17):
        waist = 1 - math.sin(math.pi * u ** 0.8) * 0.56
        wide, broad, twist = (27 - 7 * u) * waist + 2, (9.5 + 6 * u) * waist + 3.2, 1.1 * u
        ring_ = []
        for a in np.arange(26) * 2 * math.pi / 26:
            q = 1 + 0.07 * math.sin(5 * a + 7 * u) + 0.03 * math.sin(11 * a - 9 * u)
            x, z = math.sin(a) * wide * q, math.cos(a) * broad * q
            b = twist * 0.35
            ring_.append((x * math.cos(b) + z * math.sin(b) + 3 * math.sin(2.6 * u), top + (low - top) * u, z * math.cos(b) - x * math.sin(b)))
        rings.append(ring_)
    return tube(s, rings, lambda i, k: sea(0.5 - 0.022 * i + 0.09 * math.sin(k * 1.21 + i * 0.45)))


def ship_shores(bow, posts):
    """What the yard put under her, not trusting the water: raking timbers on stone feet, braced in pairs. posts are (x, z, ground)."""
    s = Shape()
    heads = []
    for k, (x, z, y) in enumerate(posts):
        side = 1 if z > 0 else -1
        head = skin(bow, (bow * x * 0.86 / LONG + 1) / 2 * (STATIONS - 1), 5.4, side, 0.8)
        foot = np.array((x, y + 1.6, z))
        heads.append((foot, head))
        limb(s, [foot, head], (1.35, 1.1), lambda i, q: shade(tarred(), 1 - 0.08 * (q % 2)), 6)
        s.box(foot - (0, 2.4, 0), (5.4, 5.6, 5.4), granite(), top=0.8)
        for u in (0.05, 0.5, 0.95):
            p = foot + (head - foot) * u
            s.box(p, (2.7, 0.9, 2.7), IRON)
        s.box(head + (0, 0.5, 0), (7, 0.9, 2.4), tarred(), roll=0)
    for (f0, h0), (f1, h1) in zip(heads[::1], heads[1:]):
        if f0[2] * f1[2] > 0:
            for u, v in ((0.25, 0.7), (0.7, 0.25)):
                beam(s, f0 + (h0 - f0) * u, f1 + (h1 - f1) * v, 0.8)
    return s


def ship_scaffold(bow):
    """Staging slung along the torn sides, with what was put down there: a mallet, a bucket, a lamp left burning. A plank waits on its tackle."""
    s = Shape()
    for side, i0, i1, j in ((1, 11.5, 21.5, 7.2), (-1, 4.8, 11.2, 7.6), (1, 2.6, 7.2, 5)):
        rows = []
        for i in np.linspace(i0, i1, 5):
            top, low = skin(bow, i, 0, side, 0.6) + (0, 3.2, 0), skin(bow, i, j, side, 0.4)
            out = np.array((low[0], low[1], side * (hull_at(-1 + 2 * i / (STATIONS - 1))[0] * 1.06 + 5.2)))
            rows.append((low, out))
            s.beam(top, out, 0.22, shade(CANVAS, 0.7), 3)
            beam(s, low - (0, 0, side * 1.0), out + (0, 0, side * 0.8), 0.6)
            beam(s, out, out + (0, 3.4, 0), 0.4)
        for (l0, o0), (l1, o1) in zip(rows, rows[1:]):
            for u in (0.42, 0.7, 0.96):
                a, b = l0 + (o0 - l0) * u + (0, 0.65, 0), l1 + (o1 - l1) * u + (0, 0.65, 0)
                s.hull([p + (e * bow, y, z) for p, e in ((a, -0.4), (b, 0.4)) for y in (0, 0.35) for z in (-0.75, 0.75)], tone(FRESH if u == 0.7 else WOOD, 0.1))
            beam(s, o0 + (0, 3.2, 0), o1 + (0, 3.2, 0), 0.32)
    at = skin(bow, 16, 7.2, 1, 0.4)
    q = np.array((at[0], at[1] + 1.05, hull_at(0.23)[0] * 1.06 + 4))
    lathe(s, q, [(0.6, 0), (0.85, 1.3), (0.7, 1.3), (0.6, 0.9)], IRON, 9)
    s.cylinder(q + (3, 0.4, 0.2), 0.55, 1.5, WOOD, 7, pitch=90).beam(q + (3, 0.5, 0.8), q + (5.4, 0.3, 0.2), 0.3, WOOD, 4)
    lantern(s, q + (-7, 1.9, 0), 0.9)
    tackle = np.array((bow * 30, 22, 15.5))  # the waiting plank
    beam(s, (bow * 27, 5, 6), tackle + (0, 0.6, 0.6), 1.0)
    beam(s, (bow * 27, 12, 3), tackle - (0, 2, 3), 0.5)
    for x in (-5, 5):
        s.beam(tackle, (tackle[0] + x, 6, 15.5), 0.18, shade(CANVAS, 0.7), 3)
    s.box((tackle[0], 5.6, 15.5), (17, 1.5, 0.5), tone(FRESH, 0.04), roll=3)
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
                cols += [tone(IRON, 0.08)] * 2
        close(s, pts, faces, cols)
    return s


def ship_light(bow):
    """The stern gallery's panes, the stern lantern and the one on the staging."""
    s = Shape()
    for z in (-5.55, -1.85, 1.85, 5.55):
        s.hull([(bow * x, y, z + e) for e in (-1.45, 1.45) for x, y in ((-50.6, 4), (-51.5, 4), (-52, 11.2), (-52.9, 11.2))], WARM)
    at = skin(bow, 16, 7.2, 1, 0.4)
    for p, r in (((bow * -53.4, 24.2, 6.8), 1.0), ((at[0] - 7, at[1] + 2.8, hull_at(0.23)[0] * 1.06 + 4), 0.75)):
        lathe(s, p, [(0.1, -r * 1.3), (r, -r * 0.4), (r, r * 0.5), (0.1, r * 1.3)], WARM, 8)
    return s


def quay(sx, foot, down, flight):
    """The high dock behind the wall, with its stair. Shares the wall's own axes: +Z is the sea, y = 0 the wall walk. sx is the way the
    stair goes down; foot the ground at the stair's foot, down how deep the footing goes, flight the number of steps."""
    s, top = Shape(), 0.9
    block(s, (-10, 10), (down, top - 17), (-24.4, -7), FOOT, (0.8, 0))
    block(s, (-9.4, 9.4), (top - 17, top - 0.9), (-23.4, -6.7), shade(STONE, 0.65), (0.4, 0))
    courses(s, (-9.4, 9.4), (top - 17, top - 1.0), -23.3, 3.6, 4, rise=-0.8)
    for x in (-1, 1):
        for y0 in range(4):
            for z0, z1 in ((-23.6, -18), (-17.8, -12.4), (-12.2, -7.2)):
                y = top - 17 + 4 * y0
                s.hull([(x * (9.2 + o), y + a, z) for a in (0.08, 3.92) for z, o in ((z0, 0), (z1, 0), (z0 + 0.3, 0.7), (z1 - 0.3, 0.7))], granite())
    for k in range(7):  # the deck: old planks, some replaced
        block(s, (-10.3 + k * 2.94 + 0.05, -7.36 + k * 2.94 - 0.05), (top - 0.8, top - 0.04 * (k % 2)), (-24.4 - 0.4 * (k % 3), -6.6), tone(FRESH if k == 4 else mix(WOOD, STONE, 0.35), 0.08))
    for k in range(flight):  # the stair, 11 wide
        x, y = sx * (10.2 + 2 * (k + 0.5)), top - (k + 1) * (top - foot) / (flight + 1)
        s.box((x, (y + down) / 2, -17.4), (2.02, y - down, 11), granite())
    end = 10.2 + 2 * flight
    for z in (-23.8, -11.2):  # breast walls, coped with slabs
        parts = 6
        for k in range(parts):
            a, b = k / parts, (k + 1) / parts
            line = [(sx * (10.2 + (end - 10.2) * u), top + (foot - top) * u + 2.9) for u in (a, b)]
            s.hull([(x, y, z + d) for x, h in line for y in (down, h) for d in (-0.7, 0.7)], granite())
            s.hull([(x, h + e, z + d) for x, h in line for e in (0, 0.7) for d in (-1.0, 1.0)], shade(granite(), 1.08))
        s.box((sx * (end + 0.9), foot + 0.6, z), (3, 8.4, 3), granite(), top=0.86).box((sx * (end + 0.9), foot + 5.2, z), (3.2, 0.9, 3.2), SLATE, top=0.8)
    for x, z in ((-8.6, -22.4), (8.6, -22.4), (-sx * 8.8, -9)):  # bollards
        lathe(s, (x, top, z), [(1.15, -0.2), (0.9, 0.4), (0.85, 1.9), (1.35, 2.4), (1.3, 3), (0.5, 3.3)], IRON, 10)
    chain(s, (-8.6, top + 2.1, -22.4), (0, top + 1.0, -22.4), 0.55)
    chain(s, (0, top + 1.0, -22.4), (8.6, top + 2.1, -22.4), 0.55)
    x = -sx * 7.4
    s.box((x, top + 1.5, -14), (3, 3, 3), tarred(), yaw=14).box((x, top + 1.5, -14), (3.2, 0.5, 3.2), IRON, yaw=14)
    lathe(s, (x + sx * 0.4, top, -17.6), [(1.2, 0), (1.55, 1.2), (1.55, 2), (1.2, 3.2)], lambda i, k: tarred(), 12)
    for k in range(3):
        lathe(s, (x, top + 0.45 * k, -10.8), [(1.0, 0), (1.5 - 0.1 * k, 0.22), (1.0, 0.45)], CANVAS, 12)
    return s


def gangway(run, rise, count):
    """Slats that climb from the quay over the wall to the deck. Local z = 0 is its foot, on the quay's floor."""
    s, deep = Shape(), run / count
    for k in range(count):
        s.box((0, rise * (k + 1) / count - 0.4, deep * (k + 0.5)), (8, 0.8, deep + 0.04), tone(FRESH if k in (5, 6, 12) else mix(WOOD, STONE, 0.3), 0.08))
    for side in (-1, 1):
        s.hull([(side * x, y + h, z) for x in (3.5, 4.4) for y, z in ((0.0, 0.3), (rise, run)) for h in (-2.2, -0.7)], tarred())
        posts = [(side * 4.5, rise * u + 0.4, run * u) for u in np.linspace(0.04, 0.96, 6)]
        for x, y, z in posts:
            beam(s, (x, y - 1.6, z), (x, y + 3.7, z), 0.5)
        for (x0, y0, z0), (x1, y1, z1) in zip(posts, posts[1:]):
            for h in (3.4, 1.8):
                limb(s, [(x0, y0 + h, z0), ((x0 + x1) / 2, (y0 + y1) / 2 + h - 0.45, (z0 + z1) / 2), (x1, y1 + h, z1)], (0.17, 0.17, 0.17), shade(CANVAS, 0.8), 4)
    return s


# ---------------------------------------------------------------- the square and its clock
SQUARE = 23


def square(down, openings):
    """A round terrace of worn setts. openings are (angle, half width) in degrees where its breast wall stays open; angle 0 faces +Z, the road."""
    s = Shape()
    lathe(s, (0, 0, 0), [(SQUARE + 1.6, -down), (SQUARE + 0.8, -2.6), (SQUARE + 1.3, -2.2), (SQUARE + 1.2, -0.7), (SQUARE, -0.15)], lambda i, k: FOOT if i == 0 else granite(), 36)
    for n, (a, b, count) in enumerate(((0.2, 8, 10), (8, 11.6, 18), (11.6, 15.2, 24), (15.2, 19, 30), (19, SQUARE - 0.1, 36))):
        for k in range(count):
            t = [2 * math.pi * (k + e + 0.5 * (n % 2)) / count for e in (0.015, 0.985)]
            top = -rng.uniform(0, 0.09)
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.07, b - 0.07) for y in (-0.4, top)], granite())
    for k in range(24):
        a = 15 * k
        if any(abs((a + 7.5 - g + 180) % 360 - 180) < half + 7.5 for g, half in openings):
            continue
        arc(s, a, a + 15, SQUARE - 1.5, SQUARE + 0.3, -0.1, 2.5, granite(), -0.15)
        arc(s, a + 0.3, a + 14.7, SQUARE - 1.9, SQUARE + 0.8, 2.5, 3.3 + rng.uniform(-0.1, 0.1), shade(granite(), 1.05))
    return s


def clock():
    """Two standing granites with a bronze ring wedged between them, and in the ring a sheet of the held tide. Its level is the hour of the
    sea far below: the only water in the town that still moves with the moon. It reads from both sides."""
    s = Shape()
    lathe(s, (0, 0, 0), [(8.8, -0.3), (8.8, 0.9), (8.4, 1.5), (7.6, 1.7), (7.2, 1.5), (7.0, 1.0)], lambda i, k: SEA[2] if i == 4 else granite(), 24)
    r = np.random.default_rng(17)
    for side in (-1, 1):
        rings = []
        for u in np.linspace(0, 1, 9):
            wide, thick = 3.6 - 1.0 * u + 0.25 * r.uniform(-1, 1), 3.3 - 1.0 * u
            x, y = side * (11.6 + 0.8 * math.sin(3 * u) - 0.6 * u), -1 + (36 if side > 0 else 33) * u
            row = []
            for a in np.arange(14) * 2 * math.pi / 14:
                ca, sa = math.cos(a), math.sin(a)
                k = r.uniform(0.95, 1.04)
                row.append((x + math.copysign(abs(ca) ** 0.55, ca) * wide * k, y + (1.6 * ca * -side if u == 1 else 0) + (0 if 0 < u < 1 else 0), math.copysign(abs(sa) ** 0.55, sa) * thick * k))
            rings.append(row)
        tube(s, rings, lambda i, k: tone(WALLS[1] if i < 2 else STONE, 0.05))
        for y in (15.5, 30.5):  # iron that ties the ring to the stones
            s.hull([(x * side, y + e, z) for x, h in ((8.2, 0.7), (14.9, 0.9)) for e in (-h, h) for z in (-0.35, 0.35)], IRON)
            s.box((side * 11.4, y, 0), (1.6, 2.2, 7.4), IRON)
    pts = [(math.sin(a) * 8.6, 23 + math.cos(a) * 8.6, 0) for a in np.linspace(0, 2 * math.pi, 37)]
    limb(s, pts, (0.95,) * 37, lambda i, k: tone(METAL if i % 9 else COPPER, 0.05), 8)
    n, o, b = 19, [], []
    for i in range(n):  # the sea inside the ring
        x = -8.2 + 16.4 * i / (n - 1)
        rim = math.sqrt(max(0, 8.25 ** 2 - x * x))
        top = min(0.55 * math.sin(i * 0.8) + 0.3 - 1.2, rim)
        ys = [-rim + max(top + rim, 0.1) * v for v in (0, 0.35, 0.7, 0.92, 1)]
        bulge = [0.2, 0.7, 0.8, 0.7, 0.45]
        o.append([(x, 23 + y, q * (0.35 + 0.65 * rim / 8.25)) for y, q in zip(ys, bulge)])
        b.append([(x, 23 + y, -q * (0.35 + 0.65 * rim / 8.25)) for y, q in zip(ys, bulge)])
    return loft(s, o, b, lambda i, j, w: tone(FOAM, 0.05) if j == 3 else sea(0.2 + 0.14 * j + 0.04 * math.sin(i)))


def clock_hands():
    s = Shape()
    for z in (1.9, -1.9):
        for a, long, wide, c in ((0, 7.2, 0.42, METAL), (125, 5.0, 0.6, IRON)):
            t = math.radians(a)
            u, v = np.array((math.sin(t), math.cos(t), 0)), np.array((math.cos(t), -math.sin(t), 0))
            s.hull([u * q + v * w + (0, 0, z + d) for q, w in ((-2.0, 0.2), (-2.0, -0.2), (long * 0.8, wide), (long * 0.8, -wide), (long, 0)) for d in (-0.16, 0.16)], c)
        s.cylinder((0, 0, z - 0.3), 0.8, 0.6, IRON, 10, pitch=90)
    return s


def clock_light():
    """Twelve small marks on the ring, and one fine line that winds between the stones."""
    s = Shape()
    for k in range(12):
        a = math.pi / 6 * k
        for z in (0.95, -0.95):
            s.box((math.sin(a) * 8.6, 23 + math.cos(a) * 8.6, z), (0.34, 1.2 if k % 3 == 0 else 0.7, 0.22), LIGHT, roll=-math.degrees(a))
    pts = [(math.sin(u * 5.2) * (10.6 - 2 * u), 2 + 33 * u, math.cos(u * 5.2) * (5.4 - 1.5 * u)) for u in np.linspace(0, 1, 34)]
    return limb(s, pts, [0.03] + [0.13] * 32 + [0.03], LIGHT, 4)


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

    def flight(side, a, b, y, low):
        """One step of one flight: a dark core and three or four worn slabs."""
        block(s, sorted((side * 4.4, side * LANE)), (low - 7 - base, y - 0.6 - base), (a, b + 0.02), shade(STONE, 0.72))
        cuts = [4.3, *(4.3 + (LANE - 4.0) * (np.arange(1, 3) / 3) + rng.uniform(-0.7, 0.7, 2)), LANE + 0.3]
        for q, w in zip(cuts, cuts[1:]):
            lip = 0.25 + rng.uniform(0, 0.2)
            block(s, sorted((side * (q + 0.04), side * (w - 0.04))), (y - 0.6 - base, y - base), (a, b + lip), granite())
    for a, b, y, low in rows:
        for side in (-1, 1):
            flight(side, a - zero, b - zero, y, low)
            if b > 6:  # the kerb starts where the stair leaves the square
                block(s, sorted((side * (LANE - 1), side * (LANE + 0.6))), (y - 0.5 - base, y + rng.uniform(0.65, 0.95) - base), (max(a, 5) - zero, b - zero), granite())
        block(s, (-4.4, 4.4), (low - 7 - base, y - 1.2 - base), (a - zero, b - zero + 0.02), SEA[1])
    first, end = rows[0][0], rows[-1][1]

    def level(z):
        return next((y for a, b, y, _ in rows if a <= z < b), rows[-1][2])
    count = max(1, round((end - first) / 19))
    for k in range(count):
        a, b = first + (end - first) * k / count, first + (end - first) * (k + 1) / count
        block(s, (-4.35, 4.35), (level(a) - 1.3 - base, level(a) - 0.06 - base), (a - zero, a + 5 - zero), granite())  # a way across
        a += 5
        if b - a < 6:
            continue
        top, m, outer, inner = level(a) + 0.5 - base, 11, [], []
        for i in range(m):  # the pool, higher than its channel at the lower end, with a lip that never fell
            x = -4.15 + 8.3 * i / (m - 1)
            z0, z1, floor = a + 0.3 - zero, b - 2.2 + 1.2 * math.cos(x / 4.15 * math.pi / 2) - zero, level(b - 0.5) - 1.0 - base
            wob, tongue = 0.22 * math.sin(i * 1.3 + k), rng.uniform(0, 0.9)
            line = [(z0, top - 0.6), (z0 + 0.8, top - 0.05), ((z0 + z1) / 2, top + wob), (z1 - 3, top + 0.35 + wob), (z1 - 1.0, top + 0.5), (z1 - 0.1, top + 0.05), (z1 + 0.5, top - 0.9 - tongue)]
            under = [(z0 + 0.1, floor), (z0 + 0.8, floor), ((z0 + z1) / 2, floor), (z1 - 3, floor), (z1 - 1.8, floor), (z1 - 0.9, max(floor, top - 2.8)), (z1 + 0.1, max(floor + 0.2, top - 1.5 - tongue))]
            outer.append([(x, y, z) for z, y in line])
            inner.append([(x, y, z) for z, y in under])
        loft(s, outer, inner, lambda i, j, w: tone(FOAM, 0.05) if j == 5 and w != "inner" else sea(0.24 if w != "outer" else 0.3 + 0.09 * j + 0.05 * math.sin(i)))
    if last is not None:  # it ends in a basin of still water
        a, b, y, low = rows[-1]
        lathe(s, (0, last - base, b - zero + 1), [(4.1, low - 10 - last), (3.9, -1.6), (4.25, -1.3), (4.25, 0.6), (3.5, 0.75), (3.4, 0.1)], lambda i, k: FOOT if i == 0 else SEA[2] if i == 4 else granite(), 16)
        for side, z0, y, low in feet:
            flight(side, z0 - zero, z0 + 2 - zero, y, low)
        y = rows[-1][2]
        for side in (-1, 1):
            s.box((side * (LANE + 1.6), y + 0.4 - base, b - zero - 1), (3, 10, 3), granite(), top=0.86).box((side * (LANE + 1.6), y + 5.8 - base, b - zero - 1), (3.2, 0.9, 3.2), SLATE, top=0.8)
    return s


# ---------------------------------------------------------------- along the streets
def pool():
    """A piece of the sea left behind where it was cut off: a standing block of water in a stone kerb, with a yard frame round it."""
    s = Shape()
    for x0, x1, z0, z1 in ((-9.6, 9.6, 5.8, 7.8), (-9.6, 9.6, -7.8, -5.8), (7.6, 9.6, -5.8, 5.8), (-9.6, -7.6, -5.8, 5.8)):
        block(s, (x0, x1), (-9, -0.2), (z0, z1), FOOT)
        along = x1 - x0 > z1 - z0
        n = 4 if along else 3
        for k in range(n):
            a, b = (k + 0.02) / n, (k + 0.98) / n
            xs = (x0 + (x1 - x0) * a, x0 + (x1 - x0) * b) if along else (x0 - 0.2, x1 + 0.2)
            zs = (z0 - 0.2, z1 + 0.2) if along else (z0 + (z1 - z0) * a, z0 + (z1 - z0) * b)
            top = 1.7 + rng.uniform(-0.2, 0.2)
            s.hull([(x, y, z) for x in xs for z in zs for y in (-0.4, top - 0.35)] + [((xs[0] + xs[1]) / 2 + sx * ((xs[1] - xs[0]) / 2 - 0.35), top, (zs[0] + zs[1]) / 2 + sz * ((zs[1] - zs[0]) / 2 - 0.35)) for sx in (-1, 1) for sz in (-1, 1)], granite())
    for x in (-8.6, 8.6):
        for z in (-6.8, 6.8):
            beam(s, (x, 0.5, z), (x, 14.8, z), 1.1)
            s.box((x, 2.4, z), (1.9, 0.7, 1.9), IRON).box((x, 13.2, z), (1.9, 0.7, 1.9), IRON)
        beam(s, (x, 13.2, -7.8), (x, 13.2, 7.8), 0.9)
    for z in (-6.8, 6.8):
        beam(s, (-9.6, 14.2, z), (9.6, 14.2, z), 0.9)
        beam(s, (-8.6, 9.6, z + (0.7 if z > 0 else -0.7)), (-4.2, 14.2, z + (0.7 if z > 0 else -0.7)), 0.6)
        beam(s, (8.6, 9.6, z + (0.7 if z > 0 else -0.7)), (4.2, 14.2, z + (0.7 if z > 0 else -0.7)), 0.6)
    return s


def pool_water():
    s, rings = Shape(), []
    for y, k in ((0.2, 0.97), (0.6, 1.0), (3, 0.985), (6, 1.0), (8.6, 0.985), (10.4, 1.0), (11.2, 0.96), (11.5, 0.86)):
        row = []
        for a in np.arange(32) * 2 * math.pi / 32:
            c, q = math.cos(a), math.sin(a)
            w = 1 + 0.012 * math.sin(6 * a + y)
            row.append((math.copysign(abs(c) ** 0.32, c) * 7.3 * k * w, y + 0.25 * math.sin(3 * a + 1) * (y > 9), math.copysign(abs(q) ** 0.32, q) * 5.5 * k * w))
        rings.append(row)
    return tube(s, rings, lambda i, k: sea(0.12 + 0.1 * i + 0.05 * math.sin(k * 0.8 + i)))


def boat():
    """A dory afloat on top of a standing block of water, tied down to the street. The ladder is how her owner gets aboard."""
    s, outer, inner = Shape(), [], []
    for t in np.linspace(-1, 1, 11):
        w, up = 2.5 * (1 - abs(t) ** 2.4) + 0.12, 1.0 * t * t
        x = 6.6 * t
        half = [(w, 1.9 + up), (w * 0.88, 0.9 + up * 0.8), (w * 0.55, 0.0 + up * 0.7), (0, -0.4 + up * 0.7)]
        thin = [(w * 0.88, 1.9 + up), (w * 0.76, 1.0 + up * 0.8), (w * 0.45, 0.3 + up * 0.7), (0, 0.0 + up * 0.7)]
        outer.append([(x, y, z) for z, y in half] + [(x, y, -z) for z, y in half[-2::-1]])
        inner.append([(x, y, z) for z, y in thin] + [(x, y, -z) for z, y in thin[-2::-1]])
    loft(s, outer, inner, lambda i, j, w: tone(WOOD, 0.08) if w == "edge" or j in (0, 5) else shade(TAR, 0.9) if w == "outer" else tone(mix(WOOD, STONE, 0.4)))
    for x in (-2.4, 1.8):
        s.box((x, 1.35, 0), (1.2, 0.3, 4.2), WOOD)
    s.beam((-4.6, 1.9, 0.9), (3.8, 1.9, 1.7), 0.3, tone(FRESH), 5)
    limb(s, [(6.2, 2.5, 0), (8.6, -3, 0.6), (10.2, -9.6, 1.4)], (0.16, 0.16, 0.16), shade(CANVAS, 0.8), 4)  # her line, down to a ring in the kerb
    for z in (-0.8, 0.8):
        beam(s, (z, -11.6, 9.6), (z, 2.4, 6.3), 0.42)
    for k in range(9):
        u = (k + 0.7) / 9.4
        s.beam((-0.8, -11.6 + 14 * u, 9.6 - 3.3 * u), (0.8, -11.6 + 14 * u, 9.6 - 3.3 * u), 0.3, WOOD, 4)
    return s


def lamp():
    """A tarred post that has leaned a little with the wind, an iron arm and a caged light."""
    s = Shape()
    s.box((0, -1.6, 0), (3.0, 5.2, 3.0), granite(), top=0.86)
    beam(s, (0, 0.6, 0), (-0.5, 14.6, 0.2), 1.15)
    for y in (1.6, 11.4):
        s.box((-0.035 * y, y, 0), (1.9, 0.6, 1.9), IRON)
    s.box((-0.5, 14.9, 0.2), (1.9, 0.5, 1.9), COPPER, top=0.5)
    beam(s, (-0.6, 13.4, 0.1), (4.0, 13.6, 0.1), 0.5, IRON)
    beam(s, (-0.4, 10.8, 0.1), (2.6, 13.4, 0.1), 0.36, IRON)
    s.beam((3.4, 13.4, 0.1), (3.4, 12.2, 0.1), 0.2, IRON, 4)
    return lantern(s, (3.4, 10.0, 0.1), 0.95)


def lamp_light():
    return lathe(Shape(), (0, 0, 0), [(0.2, -1.2), (0.75, -0.6), (0.75, 0.5), (0.2, 1.1)], lambda i, k: shade(WARM, (1, 1.08)[k % 2]), 8)


def bench():
    s = Shape()
    for x in (-3.4, 3.4):
        s.box((x, 0.1, 0), (1.7, 3.4, 2.8), granite(), top=0.88)
    for z in (-0.95, 0.05, 1.05):
        s.box((0, 2.05, z), (9.4, 0.5, 0.94), tone(mix(WOOD, STONE, 0.25), 0.08))
    for x in (-2.6, 2.6):
        beam(s, (x, 1.8, -1.3), (x, 4.7, -2.0), 0.5)
    return s.box((0, 3.9, -1.75), (8.8, 1.1, 0.35), tone(WOOD), pitch=-12)


def nets():
    """Nets hung to dry between two posts, with corks, a stack of pots and a basket."""
    s = Shape()
    for x in (-7, 7):
        beam(s, (x, -4, 0), (x * 1.03, 10.6, 0), 0.95)
        beam(s, (x * 1.0, 0, -3), (x * 1.02, 7.6, -0.2), 0.55)
    beam(s, (-7.8, 9.6, 0), (7.8, 9.8, 0), 0.6)

    def at(u, v):
        return np.array((-6.4 + 12.8 * u, 9.5 - (7.6 + 1.2 * math.sin(3 * u)) * v, 0.5 + 2.6 * v * v + 0.5 * math.sin(9 * u) * v))
    for k in range(11):
        limb(s, [at(k / 10, v) for v in (0, 0.5, 1)], (0.09,) * 3, shade(CANVAS, 0.8), 3)
    for k in range(1, 8):
        limb(s, [at(u, k / 7) for u in (0, 0.33, 0.67, 1)], (0.09,) * 4, shade(CANVAS, 0.8), 3)
    for k in range(7):
        s.rock(at(0.05 + 0.15 * k, 1), (0.9, 0.8, 0.8), tone(WOOD, 0.2), k, 9)
    for x, y, z in ((-3.6, 0, 6.4), (0.4, 0, 6.8), (-1.6, 2.5, 6.6)):  # pots of withy and net
        for e in (-1.7, 1.7):
            for q in (-1.1, 1.1):
                s.beam((x + e, y - 0.3, z + q), (x + e, y + 2.3, z + q), 0.26, WOOD, 4)
        for h in (0.15, 1.2, 2.25):
            for q in (-1.1, 1.1):
                s.beam((x - 1.8, y + h, z + q), (x + 1.8, y + h, z + q), 0.2, WOOD, 3)
            for e in (-1.7, 1.7):
                s.beam((x + e, y + h, z - 1.2), (x + e, y + h, z + 1.2), 0.2, WOOD, 3)
        s.box((x, y + 1.2, z), (2.9, 1.7, 1.8), shade(FOOT, 0.9))
    return s


def crane():
    """The yard's derrick: a stepped mast, a jib on its topping lift, and a windlass. What it lifts is a separate mesh, so it can swing."""
    s = Shape()
    lathe(s, (0, 0, 0), [(6.6, -10), (6.2, -0.4), (6.2, 1.2), (5.8, 1.5), (3, 1.6)], lambda i, k: FOOT if i == 0 else granite(), 16)
    limb(s, [(0, 1, 0), (-0.4, 16, 0), (-0.8, 33, 0)], (1.6, 1.4, 1.0), lambda i, k: tone(WOOD, 0.08), 9)
    for y in (2.4, 13, 24, 31.6):
        lathe(s, (-0.025 * y, y, 0), [(1.5, -0.6), (1.9, -0.5), (1.9, 0.5), (1.5, 0.6)], IRON, 9)
    limb(s, [(1.4, 5, 0), (9, 18, 0), (16.4, 29.4, 0)], (1.1, 1.2, 0.8), lambda i, k: tarred(), 8)
    s.beam((-0.8, 32.4, 0), (16.2, 29.2, 0), 0.36, IRON, 5)
    for a in (120, 180, 240):
        t = math.radians(a)
        s.beam((-0.8, 32, 0), (math.cos(t) * 13, 0.4, math.sin(t) * 13), 0.26, IRON, 4)
        s.box((math.cos(t) * 13, -0.6, math.sin(t) * 13), (3, 3.6, 3), granite(), top=0.8)
    s.cylinder((16, 28.6, -0.5), 1.2, 1.0, IRON, 12, pitch=90).beam((16, 28.4, 0), (16, 21, 0), 0.3, IRON, 4)
    for z in (-2.2, 2.2):  # the windlass
        beam(s, (-4.4, 1.4, z), (-3.4, 5.4, z), 0.8)
    s.cylinder((-3.8, 4.4, -2.4), 0.95, 4.8, WOOD, 10, pitch=90).cylinder((-3.8, 4.4, -1.4), 1.15, 2.8, CANVAS, 10, pitch=90)
    wheel = ring(Shape(), 1.9, 0.2, (0, 0, 0), flat=False, sides=12)
    for k in range(3):
        t = math.pi / 3 * k
        wheel.beam((math.sin(t) * -1.9, math.cos(t) * -1.9, 0), (math.sin(t) * 1.9, math.cos(t) * 1.9, 0), 0.24, IRON, 4)
    return s.add(wheel, (-3.8, 4.4, 3.0))


def cut_water(s, at, size, yaw=0):
    """A sawn block of the held tide: straight sides, edges just softening."""
    x, y, z = (v / 2 for v in size)
    pts = [(sx * (x - (a != 0) * 0.35), sy * (y - (a != 1) * 0.35), sz * (z - (a != 2) * 0.35)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for a in (0, 1, 2)]
    one = Shape().hull(pts, 0)
    one.colors = [sea(0.58 if np.mean([one.verts[i][1] for i in f]) > y * 0.8 else 0.3 + 0.1 * (k % 2)) for k, f in enumerate(one.faces)]
    return s.add(one, at, yaw)


def crane_load():
    """A sawn block of water in iron slings. Hangs from y = 0."""
    s = cut_water(Shape(), (0, -10, 0), (6.4, 5.4, 5.4))
    for x in (-1.9, 1.9):
        for z in (-2.85, 2.85):
            s.box((x, -10, z), (0.6, 5.8, 0.3), IRON)
        s.box((x, -7.2, 0), (0.6, 0.3, 5.9), IRON).box((x, -12.8, 0), (0.6, 0.3, 5.9), IRON)
        for z in (-2.7, 2.7):
            s.beam((x, -7.2, z), (0, -0.6, 0), 0.24, IRON, 4)
    return ring(s, 0.8, 0.22, (0, -0.2, 0), flat=False, sides=9)


def tide_yard():
    """Where the held tide is quarried like stone: sawn blocks stacked on bearers, and one on the trestle with the saw left in it."""
    s = Shape()
    for z in (-3.4, 0, 3.4):
        beam(s, (-13.4, 0.3, z), (1.8, 0.3, z), 0.9)
    r = np.random.default_rng(9)
    for x, y, z in ((-10.4, 3.4, -1.9), (-3.2, 3.4, -1.7), (-10.2, 3.4, 3.2), (-3.0, 3.4, 3.4), (-7.0, 8.4, 0.6)):
        cut_water(s, (x, y, z), (6.6, 4.8, 4.7), r.uniform(-5, 5))
    for x in (6, 14.6):
        for z in (-2.4, 2.4):
            beam(s, (x - 0.8, -0.6, z * 1.3), (x, 3.4, z * 0.8), 0.7)
        beam(s, (x, 3.4, -3), (x, 3.4, 3), 0.9)
    cut_water(s, (10.2, 6.4, 0), (11.4, 5, 5))
    for z in (-4.4, 4.4):  # a two-man frame saw, half way down
        beam(s, (11.6, 5.4, z), (11.6, 12.2, z), 0.42, WOOD)
    beam(s, (11.6, 9.2, -4.4), (11.6, 9.2, 4.4), 0.4, WOOD)
    s.box((11.6, 6.6, 0), (0.12, 1.1, 8.6), shade(WALLS[1], 1.15)).beam((11.6, 11.8, -4.4), (11.6, 11.8, 4.4), 0.18, CANVAS, 4)
    s.box((11.6, 7.95, 0), (0.34, 2.05, 5.06), SEA[0])  # the kerf
    lathe(s, (2.6, 0, 6.6), [(1.2, -0.5), (1.5, 1.6), (1.3, 1.6), (1.2, 0.9)], IRON, 10)
    return s


def anchor():
    """An anchor far too big for any ship here, straining upwards on its chain: the tide it was dropped in still pulls."""
    s = Shape()
    s.rock((0, -0.6, 0), (9, 6, 8), granite(), 7, 18).rock((3.6, -0.8, 2.6), (5, 4, 4), granite(), 8).rock((-3.4, -0.8, -2.2), (5, 4, 5), granite(), 9)
    ring(s, 1.5, 0.45, (0, 3.2, 0), flat=False, sides=12)
    chain(s, (0, 4.2, 0), (1.2, 22, 0.6), 1.5)
    top, up = np.array((1.2, 23.4, 0.6)), 0
    ring(s, 1.9, 0.42, top, flat=False, sides=12)
    limb(s, [top + (0, 1.6, 0), top + (0.2, 9, 0), top + (0.5, 18.4, 0)], (0.95, 1.15, 1.5), lambda i, k: tone(IRON, 0.08), 8)
    beam(s, top + (0, 3.6, -6), top + (0.2, 3.6, 6), 1.1, WOOD)
    for side in (-1, 1):
        arm = curve([top + (0.5, 18.6, 0), top + (0.5 + side * 3.6, 18.0, 0), top + (0.5 + side * 6.8, 15.4, 0), top + (0.5 + side * 8.6, 11.4, 0)], 3)
        limb(s, arm, np.linspace(1.5, 0.7, len(arm)), lambda i, k: tone(IRON, 0.08), 7)
        s.hull([top + (0.5 + side * x, y, z) for x, y, z in ((6.0, 14.2, 0), (9.2, 9.6, 0), (8.6, 14.4, -2), (8.6, 14.4, 2), (8.8, 11, 0.6), (8.8, 11, -0.6))], tone(IRON))
    for k in range(3):  # weed that never dried
        limb(s, [top + (0.5 - 4 + 3 * k, 17.6, 0), top + (0.5 - 4.4 + 3 * k, 14.8 + k, 0.4)], (0.35, 0.05), WEED, 3)
    return s


def memorial():
    """The stone for those the tide took, names cut close together, with the boots their people still leave there, and a small light."""
    s = Shape()
    s.box((0, -2.2, 0), (13, 6, 6.4), granite(), top=0.94).box((0, 1.2, -0.4), (10.6, 0.9, 4.6), granite())
    rings = []
    for y, w, d in ((1.4, 4.4, 1.1), (6, 4.2, 1.0), (11, 4.0, 0.95), (13.6, 3.5, 0.85), (14.6, 2.2, 0.6)):
        rings.append([(math.copysign(abs(math.cos(a)) ** 0.35, math.cos(a)) * w * rng.uniform(0.98, 1.02), y, -0.6 + math.copysign(abs(math.sin(a)) ** 0.35, math.sin(a)) * d) for a in np.arange(16) * math.pi / 8 + 0.1])
    tube(s, rings, lambda i, k: tone(SLATE, 0.05))
    r = np.random.default_rng(2)
    for row in range(9):
        x = -3.1
        while x < 2.6:
            long = r.uniform(0.7, 1.7)
            s.box((x + long / 2, 12.2 - row * 0.95, 0.38), (long, 0.3, 0.14), shade(PALE, 0.8))
            x += long + 0.35
    for k in range(5):
        x, c = -4.0 + 2.0 * k, tone(TAR if k % 2 else shade(WOOD, 0.7), 0.1)
        for e in (-0.38, 0.38):
            s.box((x + e, 2.3, 1.3), (0.6, 1.4, 0.75), c, top=0.9, yaw=(k * 37) % 14 - 7).box((x + e, 1.85, 1.75), (0.6, 0.5, 1.0), c, yaw=(k * 37) % 14 - 7)
    return s


def rocks():
    """Sea-worn boulders the tide rolled up the hill, a bleached timber, and shore grass."""
    s, r = Shape(), np.random.default_rng(3)
    for x, z, w, h in ((0, 0, 7.4, 5), (4.6, 1.8, 4.8, 3.2), (-4.4, 1.2, 4.2, 2.4), (1.4, 4.4, 3, 1.6), (-1.8, -3.8, 3.8, 2.4)):
        stone(s, (x, -h * 0.42, z), (w, h * 1.3, w * 0.86), (WALLS[0], STONE, WALLS[1])[int(r.integers(3))], r, 11, r.uniform(0, 360), 0.85)
    limb(s, [(-6.4, 0.4, 4.4), (-1, 1.3, 5.2), (5.4, 0.6, 4.8)], (0.7, 0.8, 0.45), mix(WOOD, STONE, 0.6), 7)
    for _ in range(11):
        a, q = r.uniform(0, 6.28), r.uniform(3.6, 7)
        tuft(s, math.sin(a) * q, 0, math.cos(a) * q, 2.2, r)
    return s


def flags(base, points, seed, land, wide=6.0):
    """Flat stones trodden into the ground along a way, with grass in the gaps. points are on the ground; base is where the shape will stand."""
    s, r = Shape(), np.random.default_rng(seed)
    p = [np.array(q, float) for q in points]
    for a, b in zip(p, p[1:]):
        long, way = np.hypot(*(b - a)), (b - a) / np.hypot(*(b - a))
        side = np.array((way[1], -way[0]))
        for k in range(int(long / 2.7)):
            for lane in (-1, 0, 1):
                if r.random() < 0.22 + 0.12 * abs(lane):
                    continue
                q = a + way * (2.7 * k + r.uniform(-0.6, 0.6)) + side * (lane * wide / 3 + r.uniform(-0.5, 0.5))
                w = r.uniform(1.7, 3.1)
                if land.off_road(q) < 1.6 or land.built(q):
                    continue
                y = max(ground(*q), *(ground(*(q + np.array(e) * w * 0.4)) for e in ((1, 0), (-1, 0), (0, 1), (0, -1))))
                stone(s, (q[0] - base[0], y - base[1] - 0.42, q[1] - base[2]), (w, 0.62, w * r.uniform(0.7, 1)), (WALLS[0], STONE, WALLS[1], WALLS[2])[int(r.integers(4))], r, 7, r.uniform(0, 360))
            if r.random() < 0.5:
                q = a + way * (2.7 * k) + side * (wide * 0.62 * (1 if r.random() < 0.5 else -1) + r.uniform(-0.6, 0.6))
                if land.off_road(q) > 1.5 and not land.built(q):
                    tuft(s, q[0] - base[0], ground(*q) - base[1], q[1] - base[2], 1.6, r)
    return s


def span(half):
    """Two masts either side of the road and the storm chain between them, with one lantern at its middle; y = 0 is the road's level."""
    s = Shape()
    for side in (-1, 1):
        s.box((side * half, -2.4, 0), (5, 8.4, 5), granite(), top=0.84)
        beam(s, (side * half, 1, 0), (side * (half + 0.9), 25.4, 0), 1.7)
        for z in (-1, 1):
            beam(s, (side * half, 1.4, z * 2.0), (side * (half + 0.4), 11, z * 0.7), 0.8)
        s.box((side * (half + 0.4), 11, 0), (2.8, 0.9, 2.8), IRON).box((side * (half + 0.85), 24, 0), (2.7, 1.0, 2.7), IRON)
    line = [np.array((half * u, 23.6 - 4.4 * (1 - u * u), 0)) for u in np.linspace(-1, 1, 7)]
    for a, b in zip(line, line[1:]):
        chain(s, a, b, 1.15)
    return lantern(s.beam((0, 19.2, 0), (0, 18.2, 0), 0.3, IRON, 4), (0, 14.6, 0), 1.35)


def thread():
    """A fine curl of light, for water that is being held."""
    pts = [(math.sin(u * 8) * (9.8 - 2.6 * u), 1.6 + 13 * u, math.cos(u * 8) * (8.0 - 2.2 * u)) for u in np.linspace(0, 1, 40)]
    return limb(Shape(), pts, [0.03] + [0.12] * 38 + [0.03], LIGHT, 4)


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
        if self.off_road(at) < r + 0.5 or (r >= 3 and self.off_road(at) > BESIDE and paving(*at) > -min(r, 14)) or any(math.hypot(at[0] - x, at[1] - z) < r + q for x, z, q in self.taken):
            return False
        for rect, side, front in self.rects:
            x, z = axes(rect["yaw"])
            d = np.array(at) - rect["at"]
            u, v = abs(float(d @ x)) - rect["wide"] / 2 - side, float(d @ z)
            v = max(v - rect["deep"] / 2 - front, -v - rect["deep"] / 2 - side)
            if math.hypot(max(u, 0), max(v, 0)) < r and (u < r and v < r):
                return False
        return True

    def built(self, at):
        """Whether a point lies on somebody's plot, or under the wall."""
        for rect, *_ in self.rects:
            x, z = axes(rect["yaw"])
            d = np.array(at) - rect["at"]
            if abs(d @ x) < rect["wide"] / 2 + 1.5 and abs(d @ z) < rect["deep"] / 2 + 1.5:
                return True
        return False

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
    kit.fit("TW_LAMP", "TW_LAMP_GLOW", (3.4, 10.0, 0.1))

    # The sea wall, its standing crest, and where it ends.
    for kind in "AB":
        kit.mesh(f"TW_WALL_{kind}", sea_wall(kind))
        kit.mesh(f"TW_CREST_{kind}", crest(21 if kind == "A" else 34), solid=False, seat="free", smooth=50)
        kit.mesh(f"TW_CREST_{kind}_GLOW", crest_light(21 if kind == "A" else 34), solid=False)
        kit.fit(f"TW_CREST_{kind}", f"TW_CREST_{kind}_GLOW")
    kit.mesh("TW_BASTION", bastion())
    kit.fit("TW_BASTION", "TW_LAMP_GLOW", (0, 11, 0), scale=2.6)
    kit.mesh("TW_PARTED_WAVE", parted(), solid=False, seat="free", smooth=50)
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
    kit.mesh("TW_LIGHT_DOOR", light_door())
    kit.mesh("TW_LIGHT_SHAFT", light_shaft())
    kit.mesh("TW_LIGHT_TIDE", light_tide(), solid=False, smooth=50)
    kit.mesh("TW_LIGHT_THREAD_GLOW", light_thread(), solid=False)
    kit.mesh("TW_LIGHT_ROOM", light_room())
    kit.mesh("TW_LIGHT_LAMP_GLOW", light_lamp(), solid=False, effect="Lamp")
    kit.mesh("TW_LIGHT_LENS", light_lens(), solid=False, anim="Spin")
    kit.mesh("TW_LIGHT_WINDOW_GLOW", light_windows(), solid=False)
    for k in range(1, 6):
        kit.fit("TW_LIGHT_FLOOR", "TW_LIGHT_WALL", yaw=60 * k)
    for a in (-25, 25):
        kit.fit("TW_LIGHT_FLOOR", "TW_LIGHT_JAMB", yaw=a)
    for name in ("LINTEL", "SHAFT", "TIDE", "THREAD_GLOW", "ROOM", "WINDOW_GLOW"):
        kit.fit("TW_LIGHT_FLOOR", f"TW_LIGHT_{name}")
    kit.fit("TW_LIGHT_FLOOR", "TW_LIGHT_DOOR", (6.6, 0.15, 17.2), 35)
    for name in ("LAMP_GLOW", "LENS"):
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
    foot_of = lambda u, v, r=4: min(ground(*(berth + side * (u + a) + way * (v + b))) for a in (-r, 0, r) for b in (-r, 0, r)) - dock["top"] - deck  # noqa: E731
    kit.mesh("TW_SHIP_HULL", ship_hull(sx), seat="free")
    kit.mesh("TW_SHIP_RAIL_NEAR", ship_rail(sx, -1, 5.4))
    kit.mesh("TW_SHIP_RAIL_FAR", ship_rail(sx, 1))
    kit.mesh("TW_SHIP_RIG", ship_rig(sx))
    kit.mesh("TW_SHIP_SAILS", ship_sails(sx), solid=False, anim="Sway", pivot=(sx * 19, 40, 0), smooth=50)
    kit.mesh("TW_SHIP_TIDE", ship_tide(min(foot_of(u, v) for u in (-20, 0, 20) for v in (-9, 9)) - 4), solid=False, smooth=50)
    kit.mesh("TW_SHIP_SHORES", ship_shores(sx, [(u, v, foot_of(u, v, 3)) for v in (21, -21) for u in (-34, -15, 15, 34)]))
    kit.mesh("TW_SHIP_SCAFFOLD", ship_scaffold(sx), solid=False)
    kit.mesh("TW_SHIP_LAMP_GLOW", ship_light(sx), solid=False, effect="Lamp", emit=(-sx * 53.4, 24.2, 6.8))
    chains = Shape()
    for x in (-33, 33):
        chain(chains, (x, -5.5, -hull_at(x * sx / LONG)[0] - 0.6), (x * 1.12, 2 - 8 - deck, 5.2 - reach), 1.6)
        chains.cylinder((x * 1.12, -6 - deck, 4.6 - reach), 2.2, 1.2, IRON, 8, pitch=90)
        spots = [(x * 1.3, v, ground(*(berth + side * x * 1.3 + way * v))) for v in (18, 24, 30, 36, 44)]
        u, v, y = max(spots, key=lambda q: q[2] - 0.25 * q[1])
        y -= dock["top"] + deck
        chain(chains, (x, -5.5, hull_at(x * sx / LONG)[0] + 0.6), (u, y + 6.5, v), 2.0)
        chains.rock((u, y + 0.5, v), (13, 12, 13), STONE, 3, 20).cylinder((u, y + 4.6, v), 2.0, 2.4, IRON, 8)
    kit.mesh("TW_SHIP_CHAINS", chains, solid=False)
    for name in ("RAIL_NEAR", "RAIL_FAR", "RIG", "SAILS", "TIDE", "SHORES", "SCAFFOLD", "LAMP_GLOW", "CHAINS"):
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
    kit.mesh("TW_CLOCK", clock(), smooth=40)
    kit.mesh("TW_CLOCK_HANDS", clock_hands(), solid=False, anim="Roll")
    kit.mesh("TW_CLOCK_GLOW", clock_light(), solid=False, effect="Glow", emit=(0, 23, 0))
    kit.mesh("TW_BENCH", bench())
    kit.fit("TW_CLOCK", "TW_CLOCK_HANDS", (0, 23, 0))
    kit.fit("TW_CLOCK", "TW_CLOCK_GLOW")
    kit.fit("TW_SQUARE", "TW_CLOCK", (0, 0.02, 0))
    for a in (90, 128, -90, -128):
        t = math.radians(a)
        if all(abs((a - g + 180) % 360 - 180) > half + 14 for g, half in gaps):
            kit.fit("TW_SQUARE", "TW_BENCH", (math.sin(t) * 18.2, 0, math.cos(t) * 18.2), a + 180)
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
        kit.mesh(name, tide_stair(rows, zero, base, *((basin, feet) if k == len(chunks) - 1 else ())), seat="free", smooth=30)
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
    kit.fit("TW_CRANE", "TW_CRANE_LOAD", (16, 21, 0))
    kit.mesh("TW_NETS", nets())
    kit.mesh("TW_POOL", pool())
    kit.mesh("TW_POOL_WATER", pool_water(), solid=False, smooth=50)
    kit.mesh("TW_POOL_THREAD_GLOW", thread(), solid=False, anim="Spin")
    kit.mesh("TW_BOAT", boat(), solid=False, anim="Hover")
    kit.fit("TW_POOL", "TW_POOL_WATER")
    kit.fit("TW_POOL", "TW_POOL_THREAD_GLOW")
    kit.mesh("TW_TIDE_YARD", tide_yard())
    kit.mesh("TW_ANCHOR", anchor())
    kit.mesh("TW_MEMORIAL", memorial())
    kit.mesh("TW_ROCKS", rocks(), smooth=35)
    yard = centre - (plaza - centre)
    p = land.near(yard, 12, 70)
    if p is not None:
        put("TW_CRANE", p, face(centre - p) + 20)
        land.take(p, 19)
        note["crane"] = (*p, ground(*p))
    south_of, by_wall = plaza + across * 36, dock["at"] + side * sx * 40 - way * 34
    for goal, name, r in ((yard, "TW_TIDE_YARD", 13), (yard, "TW_NETS", 8.5), (by_wall, "TW_NETS", 8.5), (centre, "TW_ANCHOR", 8), (south_of, "TW_MEMORIAL", 7.5), (yard, "TW_ROCKS", 6), (by_wall, "TW_ROCKS", 6), (south_of, "TW_ROCKS", 6), (plaza - across * 34, "TW_ROCKS", 6)):
        p = next((p for p in (land.near(goal, r, 90), land.near(goal, r, 140, 5.0)) if p is not None), None)
        if p is not None:
            put(name, p, face(centre - p) + (rng.uniform(-25, 25) if name != "TW_MEMORIAL" else 0), scale=1.0 if name != "TW_ROCKS" else round(float(rng.uniform(0.8, 1.25)), 2))
            land.take(p, r + 3)
            note[name[3:].lower()] = (*p, ground(*p))

    # Storm chains over the road, and lamps and benches along it.
    road, half = max(land.lines, key=lambda q: len(q[0]))
    walk = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(road, axis=0).T))])
    on = lambda d: np.array([np.interp(d, walk, road[:, k]) for k in (0, 1)])  # noqa: E731
    kit.mesh("TW_STORM_CHAIN", span(half + 6), solid=False)
    kit.fit("TW_STORM_CHAIN", "TW_LAMP_GLOW", (0, 14.6, 0), scale=1.45)
    hung = []
    for d in np.arange(20, walk[-1] - 20, 6):
        p, w = on(d), on(d + 2) - on(d - 2)
        w /= np.linalg.norm(w)
        n = np.array((w[1], -w[0]))
        if np.hypot(*(p - centre)) < 300 and np.hypot(*(p - centre)) > 40 and all(abs(d - q) > 110 for q in hung) and all(land.free(p + n * e * (half + 6), 2.6) for e in (-1, 1)):
            hung.append(d)
            put("TW_STORM_CHAIN", p, face(w), ground(*p))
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
                turned = rng.uniform(0, 360)
                put("TW_POOL", p, turned, max(y) - 0.2, 1.0)
                if len(pools) == 0:
                    put("TW_BOAT", p, turned, max(y) - 0.2 + 11.9)
                land.take(p, 13)
                pools.append(p)
    for p in pools[::2]:
        q = land.near(p, 4.5, 40)
        if q is not None:
            put("TW_ROCKS", q, rng.uniform(0, 360), scale=round(float(rng.uniform(0.7, 1.1)), 2))
            land.take(q, 6)
    # Flat stones trodden into the ground, from the road to where people go.
    def on_road(p):
        return min((on(d) for d in range(0, int(walk[-1]), 3)), key=lambda q: np.hypot(*(q - p)))
    door = tower + axes(yaw)[1] * 27
    stair_foot = np.array(note["quay stair foot"][:2])
    for k, line in enumerate(([on_road(door), door], [stair_foot, (stair_foot + door) / 2, door], [on_road(plaza), plaza + (on_road(plaza) - plaza) * SQUARE / np.hypot(*(on_road(plaza) - plaza))])):
        base = (*line[0], ground(*line[0]))
        base = (base[0], base[2], base[1])
        shape = flags(base, line, 40 + k, land)
        if shape.faces:
            kit.mesh(f"TW_FLAGS_{k + 1}", shape, seat="free", smooth=40)
            put(f"TW_FLAGS_{k + 1}", line[0], 0, base[1])
    kit.free("TW_STORM_CHAIN", "TW_SQUARE", "TW_QUAY", "TW_WALL_A", "TW_WALL_B", "TW_BASTION", "TW_LIGHT_FLOOR", "TW_CLOCK", "TW_POOL", "TW_BOAT")

    print("RISES", dict(quay=round((top - foot) / (flight + 1), 2), gangway=round((deck - 0.9) / count, 2), flight=flight, treads=count), flush=True)
    for k, v in note.items():
        print("NOTE", k, [round(float(q), 1) for q in v], flush=True)
    print("PLACES", dict(lamps=lit, pools=len(pools), lines=len(hung), benches=seats, stair=round(float(long)), chunks=len(chunks)), flush=True)

    def eye(at, y, to, high):  # a player's eye, wherever it can be
        return (float(at[0]), float(y), float(at[1])), (float(to[0]), float(high), float(to[1]))
    south = on(min(range(0, int(walk[-1]), 4), key=lambda d: abs(np.hypot(*(on(d) - centre)) - 60) + (100 if on(d)[1] < centre[1] else 0)))
    gate = min((on(d) for d in range(0, int(walk[-1]), 4)), key=lambda p: abs(np.hypot(*(p - centre)) - 400) + (900 if (p - centre) @ (tower - centre) < 0 else 0))
    out = axes(yaw)[1]
    kit.view("01_road_in", *eye(gate, ground(*gate) + 7, centre + (tower - centre) * 0.95, 425))
    kit.view("02_square", *eye(south, ground(*south) + 6, plaza + (centre - plaza) * 0.1, level + 16))
    at = tower + out * 92 + axes(yaw)[0] * 30
    kit.view("03_light", *eye(at, ground(*at) + 6, tower, floor + 46))
    kit.view("04_door", *eye(tower + out * 40 + axes(yaw)[0] * 9, floor + 4, tower, floor + 10))
    kit.view("05_room", *eye(tower + out * 12.4, floor + 6, tower - out * 8, floor + 6))
    at = dock["at"] + side * sx * (30 + 2 * flight) - way * 30
    kit.view("06_quay", *eye(at, foot + 7, dock["at"] + way * 14, dock["top"] + 10))
    at = berth + way * 84 + side * sx * 50
    kit.view("07_ship_below", *eye(at, ground(*at) + 7, berth, dock["top"] + 12))
    kit.view("08_deck", *eye(berth - side * sx * 41, dock["top"] + deck + 11.5, berth + side * sx * 30, dock["top"] + deck + 5))
    bottom = plaza + down * (SQUARE + long + 20) - across * 3
    kit.view("09_stair_up", *eye(bottom, ground(*bottom) + 8, plaza, level + 6))
    w = wall_runs[0][len(wall_runs[0]) // 2]
    at = w["at"] - w["way"] * 34 + axes(w["face"])[0] * 14
    kit.view("10_wall", *eye(at, ground(*at) + 6, w["at"], w["top"] + 2))
    q = pools[0] if pools else plaza
    at = q + (centre - q) / np.hypot(*(centre - q)) * 20 + across * 22
    kit.view("11_pool", *eye(at, ground(*at) + 6, q, ground(*q) + 8))
    for k, (name, high) in enumerate((("tide_yard", 6), ("anchor", 18), ("memorial", 7), ("crane", 14))):
        q = note.get(name, note["square"])
        to = (centre - q[:2]) / np.hypot(*(centre - q[:2]))
        at = q[:2] + to * (24 if high < 10 else 40) + np.array((to[1], -to[0])) * 9
        kit.view(f"{12 + k}_{name}", *eye(at, ground(*at) + 6, q[:2], q[2] + high))
    end = min(((run, e) for run in wall_runs for e in (0, -1)), key=lambda q: land.off_road(q[0][q[1]]["at"]))
    q = end[0][end[1]]["at"]
    at = min((on(d) for d in range(0, int(walk[-1]), 4)), key=lambda p: abs(np.hypot(*(p - q)) - 70) + (900 if np.hypot(*(p - centre)) > np.hypot(*(q - centre)) else 0))
    kit.view("16_parted", *eye(at, ground(*at) + 6, on_road(q), ground(*q) + 16))
    kit.finish()


if __name__ == "__main__":
    main()
