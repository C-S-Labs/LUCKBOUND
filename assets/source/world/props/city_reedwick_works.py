"""Reedwick's shared works: the ring of standing water, the gate and its bridge, the Heron (a lantern tower), the market rafts, the boardwalks
between the clusters of houses, and the lamps and reeds along them. The houses are city_reedwick_houses.py.

A black-water marsh. What is abnormal here is water that keeps still on edge: it stands in dark sheets between heavy posts and reflects, and
nobody hurries past it. Everything else is what serious people build round such a thing: peat-dark timber, rough stone, iron, shingle, and
light kept low, under floors and at the foot of walls, because light from above shows too much in the water. Two things are larger than that:
the pool over the green, which chains hold down, and the wave that came at the village and stopped beside the street. yards() joins the houses.

Every position comes from continent/reedwick.json, continent/places.json (roads) and the land itself. Pieces face +Z: outwards on the
ring, towards the road for lamps, towards the arrival place for the landmark and the market. Local y = 0 is the ground a piece stands on.
"""
import heapq, json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1] / "continent")]
import numpy as np
import build_land, fittings, water
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from sculpt_tools import mix
from town_wayhaven import lathe, shade

C = TOWNS["reedwick"]
PALE, WALLS, ROOFS, FOOT, STONE, METAL, ACCENT, DEEP, WOOD, LIGHT = (C[k] for k in ("PALE", "WALLS", "ROOFS", "FOOT", "STONE", "METAL", "ACCENT", "DEEP", "WOOD", "LIGHT"))
IRON = shade(FOOT, 1.25)
WATER = (0x0D1614, 0x15211E, 0x1F302C, 0x2E4540, 0x8CA197)  # black water, from the deepest to its lip
SKY = (0x3F5553, 0x5E7371)  # what little sky it gives back, from the horizon up
LEAF = (0x46532F, 0x59603A, 0x37452B)  # reed, sedge, moss
OPEN = 34  # the middle of the village stays open this far round
FRONT = {"shop": 26}  # studs kept free before a counter; 17 before any other door, as steps down a slope are long
LONG = 40.0  # one piece of the ring
rng = np.random.default_rng(73)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def face(d):
    """Yaw that points a model's +Z along this direction on the ground."""
    return math.degrees(math.atan2(d[0], d[1]))


# ---------------------------------------------------------------- shapes
def curve(points, n):
    """n + 1 stations on a smooth line through the given ones; any number of columns."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(points) - 1, n + 1):
        i = min(int(t), len(points) - 2)
        f, (a, b, c, d) = t - i, p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


def tube(s, path, radii, color, sides=7, side=(1, 0, 0), flat=1.0, closed=False):
    """A round bar along a line that bends in one plane; side is that plane's normal. flat widens it along side. color may depend on
    (station, side)."""
    path, n, pts = np.array(path, float), len(path), []
    side = np.array(side, float)
    for i, p in enumerate(path):
        a, b = (path[i - 1], path[(i + 1) % n]) if closed else (path[max(i - 1, 0)], path[min(i + 1, n - 1)])
        t = (b - a) / np.linalg.norm(b - a)
        e = np.cross(side, t)
        e /= np.linalg.norm(e)
        pts += [p + (e * math.cos(q) + side * flat * math.sin(q)) * max(radii[i], 0.02) for q in (2 * math.pi * (k + 0.5) / sides for k in range(sides))]
    faces, cols, pick = [], [], color if callable(color) else lambda i, k: color
    for i in range(n if closed else n - 1):
        for k in range(sides):
            a, b, up = i * sides + k, i * sides + (k + 1) % sides, sides if i < n - 1 else sides - n * sides
            faces.append((a, b, b + up, a + up))
            cols.append(pick(i, k))
    if not closed:
        faces += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
        cols += [pick(0, 0), pick(n - 2, 0)]
    return s.poly(pts, faces, cols)


def tip(s, shape, at, yaw=0, pitch=0, roll=0, scale=1.0):
    """Adds a shape turned any way: pitch 90 lays what pointed up along +Z."""
    n = len(s.verts)
    s.verts += [tuple(p) for p in Shape._set([tuple(np.array(v) * scale) for v in shape.verts], at, yaw, pitch, roll)]
    s.faces += [tuple(n + i for i in f) for f in shape.faces]
    s.colors += shape.colors
    return s


def leaf_pad(r, colors=LEAF, notch=0.7, thick=0.28, sides=9, rim=0.0, start=0.0, under=False):
    """A lily leaf lying flat, y = 0 its underside, with the cut that every lily leaf has. The underside is left out where nobody sees it."""
    s, a = Shape(), [start + notch / 2 + (2 * math.pi - notch) * k / sides for k in range(sides + 1)]
    ring = [(math.sin(t) * r * (1 + 0.05 * (-1) ** k), math.cos(t) * r * (1 + 0.05 * (-1) ** k)) for k, t in enumerate(a)]
    pts = [(0, thick * 0.8, 0), (0, 0, 0)] + [(x, thick + rim, z) for x, z in ring] + [(x * 0.9, 0, z * 0.9) for x, z in ring]
    m, faces, cols = sides + 1, [], []
    for k in range(sides):
        t, u = 2 + k, 2 + m + k
        faces += [(0, t, t + 1), (u, u + 1, t + 1, t)] + ([(1, u + 1, u)] if under else [])
        cols += [colors[k % 2], shade(colors[2], 1.15)] + ([shade(colors[2], 0.8)] if under else [])
    if under:
        faces += [(0, 1, 2 + m, 2), (1, 0, 2 + sides, 2 + m + sides)]
        cols += [colors[2]] * 2
    return s.poly(pts, faces, cols)


def reed(s, x, z, high, lean, color, w=0.32):
    """One blade in two bends."""
    d = np.array(lean, float)
    p = [np.array((x, 0, z)), np.array((x, high * 0.55, z)) + (d[0] * 0.3, 0, d[1] * 0.3), np.array((x, high, z)) + (d[0], 0, d[1])]
    t = math.atan2(d[1], d[0]) + math.pi / 2
    e = np.array((math.cos(t), 0, math.sin(t))) * w
    f = np.array((-e[2], 0, e[0])) * 0.5
    s.poly([p[0] - e, p[0] + e, p[0] + f, p[1] - e * 0.8, p[1] + e * 0.8, p[1] + f, p[2]],
           [(0, 1, 4, 3)[::-1], (1, 2, 5, 4)[::-1], (2, 0, 3, 5)[::-1], (3, 4, 6)[::-1], (4, 5, 6)[::-1], (5, 3, 6)[::-1]], [color, shade(color, 0.86), shade(color, 1.1)] * 2)
    return s


# ---------------------------------------------------------------- timber, iron, shingle
def log(s, a, b, r0, r1, color=WOOD, sides=8, bow=0.0, cuts=3):
    """A trimmed trunk from a to b, thinner at b, that sags sideways by bow. Each length has its own weathering."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.8 else (1, 0, 0))
    side /= np.linalg.norm(side)
    lean = np.cross(d, side)
    u = np.linspace(0, 1, cuts + 1)
    streak = [tone(color, 0.1) for _ in range(sides)]
    return tube(s, [a + (b - a) * t + lean * bow * math.sin(math.pi * t) for t in u], [r0 + (r1 - r0) * t for t in u], lambda i, k: shade(streak[k], 0.92 + 0.05 * i), sides, side=side)


def band(s, a, b, at, r, wide=0.55, color=None, sides=8):
    """An iron strap round a trunk, `at` of the way from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    p = a + (b - a) * at
    return log(s, p - d * wide / 2, p + d * wide / 2, r, r, IRON if color is None else color, sides, cuts=1)


def rope(s, at, r, turns=3, color=0x6B5C40, flat=1.0):
    """Lashing: a few turns of rope round something upright, flat times as deep as wide."""
    for k in range(turns):
        n = 8
        tube(s, [(at[0] + math.sin(a) * r, at[1] + 0.5 * k + 0.12 * math.sin(a), at[2] + math.cos(a) * r * flat) for a in (2 * math.pi * j / n for j in range(n))], [0.27] * n, tone(color, 0.08), 3, side=(0, 1, 0), closed=True)
    return s


def chain(s, a, b, size=0.5, sag=0.0):
    """Iron links, each turned a quarter from the last."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / (size * 2.1)))
    at = lambda t: a + (b - a) * t - np.array((0, sag * 4 * t * (1 - t), 0))  # noqa: E731
    for k in range(n):
        p, q = at((k - 0.12) / n), at((k + 1.12) / n)
        d = (q - p) / np.linalg.norm(q - p)
        e = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.8 else (1, 0, 0))
        e /= np.linalg.norm(e)
        f = np.cross(d, e)
        e, f = (e, f) if k % 2 else (f, e)
        s.hull([c + e * i * size * 0.42 + f * j * size * 0.13 for c in (p, q) for i in (-1, 1) for j in (-1, 1)], shade(IRON, 1.0 if k % 2 else 1.25))
    return s


def shingles(s, a, b, c, d, rows, cols, color, lift=0.17, moss=0.12):
    """Overlapping split shingles on a roof slope: a to b is the eave, d to c the ridge, counter-clockwise from outside."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    n = np.cross(b - a, d - a)
    n /= np.linalg.norm(n)
    at = lambda u, t: (a + (b - a) * u) * (1 - t) + (d + (c - d) * u) * t  # noqa: E731
    for i in range(rows):
        many = max(2, round(cols * (np.linalg.norm(b - a) * (1 - i / rows) + np.linalg.norm(c - d) * i / rows) / np.linalg.norm(b - a)))
        edges = np.clip((np.arange(many + 1) + (0.5 if i % 2 else 0) * (np.arange(many + 1) % many > 0) + rng.uniform(-0.12, 0.12, many + 1)) / many, 0, 1)
        edges[0], edges[-1] = 0, 1
        for u, w in zip(edges, edges[1:]):
            if w - u < 0.02:
                continue
            g, low, up = 0.012, (i - rng.uniform(0.05, 0.22)) / rows, min((i + 1.15) / rows, 1)
            h = lift * rng.uniform(0.8, 1.5)
            q = [at(u + g, low) + n * h, at(w - g, low) + n * h, at(w - g, up) + n * 0.03, at(u + g, up) + n * 0.03, at(u + g, low) - n * 0.05, at(w - g, low) - n * 0.05]
            k = tone(LEAF[2] if rng.uniform() < moss else color, 0.13)
            s.poly(q, [(0, 1, 2, 3), (4, 5, 1, 0)], [k, shade(k, 0.6)])
    return s


def gable_roof(s, wide, deep, eave, ridge, rows, cols, color, z=0.0):
    """Shingled both ways from a ridge along X, on a dark underlay, with a ridge log."""
    w, d = wide / 2, deep / 2
    s.hull([(x, y, z + q) for x in (-w + 0.15, w - 0.15) for y, q in ((eave, -d + 0.1), (eave, d - 0.1), (eave - 0.35, -d + 0.3), (eave - 0.35, d - 0.3), (ridge - 0.12, 0))], shade(WOOD, 0.7))
    shingles(s, (-w, eave, z + d), (w, eave, z + d), (w, ridge, z), (-w, ridge, z), rows, cols, color)
    shingles(s, (w, eave, z - d), (-w, eave, z - d), (-w, ridge, z), (w, ridge, z), rows, cols, color)
    return s.beam((-w - 0.4, ridge + 0.12, z), (w + 0.4, ridge + 0.12, z), 0.6, shade(WOOD, 0.9), 6)


def skiff(s, at, bright=1.0):
    """A narrow tarred boat, ten studs long. at takes (across, along, up) to a point."""
    n = 8
    half = lambda u: 1.75 * math.sin(math.pi * (0.1 + 0.8 * u)) ** 0.7 * (1 - 0.25 * u)  # noqa: E731
    rise = lambda u: 0.9 * max(0, u - 0.7) ** 1.2 * 2.2  # noqa: E731
    for k in range(n):
        a, b = k / n, (k + 1) / n
        for side in (-1, 1):
            for (x0, z0), (x1, z1), c in (((0.0, -0.35), (0.62, -0.2), 0.6), ((0.62, -0.2), (0.94, 0.55), 0.74), ((0.94, 0.55), (1.06, 1.25), 0.9)):
                s.hull([at(side * (half(u) * x - t * 0.7), -5 + 10 * u, z + rise(u) + t) for u in (a + 0.004, b - 0.004) for x, z in ((x0, z0), (x1, z1)) for t in (0, 0.17)], tone(shade(WOOD, c * bright), 0.09))
    for u in (0.3, 0.62):
        s.hull([at(x, -5 + 10 * u + y, z) for x in (-half(u) * 0.95, half(u) * 0.95) for y in (-0.45, 0.45) for z in (0.65, 0.85)], WALLS[1])
    for side in (-1, 1):
        rail = [np.array(at(side * half(u) * 1.08, -5 + 10 * u, 1.3 + rise(u))) for u in np.linspace(0.02, 0.98, 7)]
        for p, q in zip(rail, rail[1:]):
            s.beam(p, q, 0.3, WALLS[3], 4)
        s.beam(at(side * 0.5, -3.6, 0.98), at(side * 0.6, 3.4, 1.12), 0.2, WALLS[1], 5)  # its oars are shipped
    return s


# ---------------------------------------------------------------- standing water
def board(spread=0.1):
    """One old plank: every one weathered differently, none of them bright."""
    return tone(mix(WOOD, WALLS[3], rng.uniform(0, 0.5) ** 1.5), spread)


def reflected(x, y, low, high, k):
    """What a point of an upright sheet shows: the dark marsh up to a ragged skyline, a dim sky over it, and posts and reeds standing in both."""
    line = 0.5 + 0.07 * math.sin(0.21 * x + 2 * k) + 0.05 * math.sin(0.63 * x + k) + 0.03 * math.sin(1.7 * x)
    v = (y - low) / (high - low)
    if v < line:
        return tone(mix(WATER[0], WATER[2], v / line), 0.03)
    return tone(mix(SKY[0], SKY[1], (v - line) / (1 - line)), 0.012)


def swell(x, y, k=0.0):
    return 0.09 * math.sin(0.55 * x + 0.35 * y + k) + 0.06 * math.sin(0.9 * y - 0.3 * x + 2 * k)


def sheet(s, x, low, top, nx, ny, thick=0.8, at=None, phase=0.0, foot=None):
    """Water standing between x[0] and x[1], from low up to top(x), with a thin lip. at bends it: (x, y, z) to a point. foot(x) gives it a lower
    edge that is not level. The inner corners wander, so that what it reflects is broken as on still water, not as on tiles."""
    at, foot = at or (lambda a, b, c: (a, b, c)), foot or (lambda a: low)
    cols, rows, pts, flat = np.linspace(*x, nx + 1), [*np.linspace(0, 0.975, ny), 1.0], [], []
    dx, dy = (x[1] - x[0]) / nx, 0.975 / max(ny - 1, 1)
    go = rng.uniform(-0.3, 0.3, (ny + 1, nx + 1, 2))
    for q in (1, -1):
        for j, v in enumerate(rows):
            for i, a in enumerate(cols):
                a = a + (go[j, i, 0] * dx if 0 < i < nx else 0)
                w = v + (go[j, i, 1] * dy if 0 < j < ny - 1 else 0)
                y = foot(a) + (top(a) - foot(a)) * w
                flat.append((a, y))
                pts.append(at(a, y, swell(a, y, phase) * (1 - 0.6 * v) + q * thick / 2 * (1.12 if v > 0.9 else 1)))
    m, n, faces, c = nx + 1, (nx + 1) * (ny + 1), [], []
    for j in range(ny):
        for i in range(nx):
            a, b = j * m + i, (j + 1) * m + i
            for f in ([(a, a + 1, b + 1), (a, b + 1, b)] if (i + j) % 2 else [(a, a + 1, b), (a + 1, b + 1, b)]):
                px, py = np.mean([flat[q] for q in f], axis=0)
                faces += [f, tuple(n + q for q in f[::-1])]
                c += [WATER[4] if j == ny - 1 else reflected(px + 7 * phase, py, foot(px), top(px), phase)] * 2
        for a, b in ((j * m, (j + 1) * m), ((j + 1) * m + nx, j * m + nx)):
            faces.append((a, b, n + b, n + a))
            c.append(WATER[2])
    for i in range(nx):
        a, b = ny * m + i, i
        faces += [(a, a + 1, n + a + 1, n + a), (b + 1, b, n + b, n + b + 1)]
        c += [WATER[4], WATER[3] if foot(0) != low else WATER[1]]
    return s.poly(pts, faces, c)


# ---------------------------------------------------------------- lanterns
def lantern():
    """Hangs from y = 0; open below, where the light is."""
    s = Shape().beam((0, 0, 0), (0, -1.6, 0), 0.18, IRON, 4)
    lathe(s, (0, 0, 0), [(1.9, -2.8), (0.8, -1.7), (0.3, -1.1)], IRON, 7)
    for k in range(4):
        a = math.pi * k / 2
        s.beam((math.sin(a) * 1.4, -2.8, math.cos(a) * 1.4), (math.sin(a) * 1.15, -5.8, math.cos(a) * 1.15), 0.2, IRON, 3)
    return lathe(s, (0, 0, 0), [(0.3, -6.5), (1.2, -6.2), (1.3, -5.8)], IRON, 7)


def lantern_light():
    return lathe(Shape(), (0, 0, 0), [(0.8, -5.75), (0.95, -4.6), (0.75, -2.9)], lambda i, k: shade(WARM, (1.1, 0.9)[i]), 8)


# ---------------------------------------------------------------- the ring of water
def bank():
    """A stone trough that the water stands in, with a deep footing for the slopes."""
    s, h = Shape(), LONG / 2
    for y0, y1, q in ((-20, -6.4, 9.4), (-6.4, -0.6, 8.4)):
        s.hull([(x, y, z * e) for x in (-h, h) for y, e in ((y0, q + 0.5), (y1, q)) for z in (-1, 1)], shade(FOOT, 1.0 if q > 9 else 1.22))
    for side in (-1, 1):
        for row, (y0, y1, q) in enumerate(((-5.6, -3.2, 8.5), (-3.1, -0.7, 8.3))):  # uneven stones, seen where the hill falls away
            cuts = [-h, *(np.linspace(-h, h, 3 + row)[1:-1] + rng.uniform(-3, 3, 1 + row)), h]
            for a, b in zip(cuts, cuts[1:]):
                o, c = rng.uniform(0.35, 0.9), tone(STONE, 0.14)
                w = b - a  # pillowed: broad at the back, its face drawn in on every side by its own amount
                s.hull([(x, y, side * q) for x in (a + 0.1, b - 0.1) for y in (y0, y1)] + [(a + 0.1 + w * u, y0 + (y1 - y0) * v_, side * (q + o * z)) for u, v_, z in
                       ((0.07, 0.3, 0.75), (0.05, 0.78, 0.7), (0.93, 0.25, 0.75), (0.92, 0.75, 0.7))], c)
        cuts = np.linspace(-h, h, 5) + np.array([0, *rng.uniform(-2, 2, 3), 0])
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):  # the coping, worn and settled, each stone its own height
            t, o = 2.7 + rng.uniform(-0.25, 0.45), rng.uniform(-0.2, 0.35)
            s.hull([(x, y, side * z) for x in (a + 0.06, b - 0.06) for y, z in ((-0.7, 8.1), (-0.7, 5.6), (t * 0.6, 8.8 + o), (t + 0.2, 8.0), (t, 6.0))], tone((STONE, WALLS[2], STONE)[k % 3], 0.12))
    return s.box((h - 0.7, 0.9, 0), (1.3, 3.2, 13.4), FOOT)


def pier(s, x=-LONG / 2):
    s.hull([(x + a, y, z) for y, w, q in ((-20, 2.3, 10.2), (-1, 1.9, 9.2)) for a in (-w, w) for z in (-q, q)], shade(FOOT, 1.1))
    s.hull([(x + a, y, z) for y, w, q in ((-1, 1.8, 8.9), (4.2, 1.5, 8.4)) for a in (-w, w) for z in (-q, q)], shade(STONE, 0.86))
    return s.hull([(x + a, y, z) for y, w, q in ((4.2, 1.9, 8.8), (4.9, 1.9, 9.0), (5.4, 1.4, 8.2)) for a in (-w, w) for z in (-q, q)], tone(STONE))


HOOK = {}  # where each post holds its lantern


def mast(s, x, foot, high, r, arm, lean=(0.0, 0.0)):
    """A great dark post, strapped, with a straight arm towards +Z. Returns where the arm holds a lantern."""
    a, b = np.array((x, foot, 0.0)), np.array((x + lean[0], foot + high, lean[1]))
    log(s, a, b, r, r * 0.72, WOOD, 9, bow=0.25, cuts=4)
    for t in (0.1, 0.42, 0.8):
        band(s, a, b, t, r * (1.06 - 0.26 * t), 0.7)
    top = a + (b - a) * 0.93
    end = top + (0, 0, arm)
    s.beam(top - (0, 0, 1.6), end, 0.85, tone(WOOD), 4)
    s.beam(a + (b - a) * 0.72, top + (0, -0.2, arm * 0.68), 0.6, tone(WOOD), 4)
    s.box(end + (0, 0, -0.5), (1.05, 1.05, 0.4), IRON)
    return tuple(end + (0, -0.35, -1.0))


def ring_post():
    """The ring's tall post, stayed to its pier on both sides."""
    s, x = pier(bank()), -LONG / 2
    HOOK["RW_RING_POST"] = mast(s, x, 4.6, 24.5, 1.5, 6.4, (0.5, -0.7))
    for z in (-1, 1):
        log(s, (x, 5, z * 7.4), (x + 0.3, 19, z * 0.9 - 0.4), 0.62, 0.5, WOOD, 6, cuts=2)
        s.box((x, 5.6, z * 7.3), (2.2, 1.0, 1.7), IRON)
    return s


def piles(s, x, foot=4.6, tall=(22, 17.5, 13)):
    """Three driven piles, cut at their own heights and lashed together."""
    for high, z, lean, r in zip(tall, (0, 2.0, -2.0), (0.2, 0.7, -0.8), (1.2, 1.05, 0.98)):
        log(s, (x, foot, z), (x + 0.2 * lean, foot + high, z * 0.8 + lean), r, r * 0.8, (WOOD, WALLS[3], WOOD)[int(z)], 7, bow=0.2, cuts=2)
    for t in (0.3, 0.72):
        rope(s, (x, foot + tall[2] * t, 0), 1.75, 2, flat=1.9)
    return s


def ring_piles():
    return piles(pier(bank()), -LONG / 2)


def ring_end():
    """Closes a run where a road comes through: the tallest post of the ring, with an old pile beside it."""
    s = pier(Shape(), 0)
    HOOK["RW_RING_END"] = mast(s, 0, 4.6, 30, 1.8, 7.4, (0, -1.0))
    for z in (-1, 1):
        log(s, (0, 5, z * 7.4), (0, 22, z * 1.0 - 0.5), 0.7, 0.55, WOOD, 6, cuts=2)
        s.box((0, 5.6, z * 7.3), (2.4, 1.0, 1.8), IRON)
    chain(s, (0.4, 20, 0.9), (0.6, 6.4, 6.2), 0.55, 1.2)
    return s


def trough_water(s):
    """The black surface the sheets rise from, in both halves of the trough."""
    h = LONG / 2
    xs = np.linspace(-h + 1, h - 1, 5)
    for side in (-1, 1):
        for k, (a, b) in enumerate(zip(xs, xs[1:])):
            y = [2.0 + 0.06 * ((i + (side > 0)) % 2) for i in (k, k + 1)]
            f = [(a, y[0], 0), (b, y[1], 0), (b, y[1] - 0.08, side * 6.6), (a, y[0] - 0.08, side * 6.6)]
            s.poly(f, [(0, 1, 2), (0, 2, 3)] if side < 0 else [(2, 1, 0), (3, 2, 0)], [tone(WATER[1], 0.06), tone(WATER[0], 0.06)])
        for k in range(4):
            reed(s, side * (9 + 0.8 * k), side * (4.6 + 0.5 * (k % 2)), rng.uniform(4.5, 8), rng.uniform(-0.9, 0.9, 2), LEAF[k % 3], 0.24)
            s.verts[-7:] = [(x, y + 1.6, z) for x, y, z in s.verts[-7:]]
    return s


EDGE = LONG / 2 - 0.4  # half the width of a sheet: its sides are inside the posts


def sheet_tall():
    s = trough_water(Shape())
    sheet(s, (-EDGE, EDGE), 1.6, lambda x: 20.8 + 0.7 * (abs(x) / EDGE) ** 16, 12, 6, 0.9)
    return s


def sheet_low():
    s = trough_water(Shape())
    sheet(s, (-EDGE, EDGE), 1.6, lambda x: 12.4 + 0.6 * (abs(x) / EDGE) ** 16, 12, 4, 0.9, phase=1.6)
    return s


def sheet_split():
    """Two sheets that do not quite meet. The gap between them stays open, and nobody has built anything to keep it so."""
    s = trough_water(Shape())
    sheet(s, (-EDGE, -1.5), 1.6, lambda x: 21.8 + 0.6 * (abs(x) / EDGE) ** 16, 6, 6, 0.9)
    return sheet(s, (1.5, EDGE), 1.6, lambda x: 17.4 + 0.6 * (abs(x) / EDGE) ** 16, 6, 5, 0.9, phase=2.1)


def ring_light():
    """Light under the foot of the sheet, on both sides: a thin line, as from under a door."""
    s = Shape()
    for side in (-1, 1):
        for x in (-8.4, 8.4):
            s.poly([(side * (x + a), y, side * z) for a, y, z in ((-7, 2.15, 0.8), (7, 2.15, 0.8), (7, 2.15, 1.25), (-7, 2.15, 1.25), (-6.6, 2.42, 0.98), (6.6, 2.42, 0.98))],
                   [(3, 2, 5, 4), (1, 0, 4, 5), (0, 3, 4), (2, 1, 5)], LIGHT)
    return s


# ---------------------------------------------------------------- the Heron: a lantern tower on six legs, and the long boom that gave it its name
FOOTING, HEAD = 19.0, 60.0  # where its legs leave the roof of the room and where they carry the lantern house


def leg(k, y):
    """The middle of leg k at this height."""
    a, r = math.radians(60 * k + 30), 10.6 - 5.0 * (y - FOOTING) / (HEAD - FOOTING)
    return np.array((math.sin(a) * r, y, math.cos(a) * r))


def boom(z):
    """The boom's middle at this depth."""
    return np.array((0, 78.6 + 0.5 * z, z))


def tower():
    s = Shape()
    for k in range(6):
        log(s, leg(k, 17.2), leg(k, HEAD), 1.05, 0.72, WOOD, 8, bow=0.35, cuts=5)
        for y in (33, 47):
            band(s, leg(k, y - 1), leg(k, y + 1), 0.5, 1.12 - 0.006 * y, 1.1)
        for y in (33, 47, 58.6):
            s.beam(leg(k, y), leg(k + 1, y), 0.95 if y < 50 else 1.2, tone(WOOD), 4)
        for y0, y1 in ((47, 58.6), (33, 47)) if k % 2 else ((47, 58.6),):
            s.beam(leg(k, y0 + 0.6), leg(k + 1, y1 - 0.6), 0.6, tone(WALLS[3]), 4)
            s.beam(leg(k + 1, y0 + 0.6) * (0.93, 1, 0.93), leg(k, y1 - 0.6) * (0.93, 1, 0.93), 0.6, tone(WALLS[3]), 4)
    for k in range(6):  # the floor of the lantern house, on joists that run past it
        a = math.radians(60 * k)
        d = np.array((math.sin(a), 0, math.cos(a)))
        s.beam(d * 1 + (0, 59.7, 0), d * 8.6 + (0, 59.7, 0), 0.8, shade(WOOD, 0.85), 4)
    lathe(s, (0, 0, 0), [(0.1, 60.1), (7.8, 60.1), (7.8, 60.8), (0.1, 60.8)], lambda i, k: tone(WOOD, 0.12), 12)
    corner = lambda k, r, y: np.array((math.sin(math.radians(60 * k + 30)) * r, y, math.cos(math.radians(60 * k + 30)) * r))  # noqa: E731
    for k in range(6):
        s.beam(corner(k, 5.4, 60.6), corner(k, 5.2, 71), 1.0, tone(WOOD), 6)
        a, b = corner(k, 5.35, 0), corner(k + 1, 5.35, 0)
        for y, w in ((61.7, 1.9), (69.8, 1.3)):
            s.beam(a + (0, y, 0), b + (0, y, 0), w, tone(WALLS[3]), 4)
        for t in (0.2, 0.36, 0.5, 0.64, 0.8):  # louvres: the light only shows between them
            p = a + (b - a) * t
            s.beam(p + (0, 62.4, 0), p + (0, 69.4, 0), 0.42, IRON, 4)
        q = [corner(k, 8.6, 69.6), corner(k + 1, 8.6, 69.6), corner(k + 1, 0.9, 80.4), corner(k, 0.9, 80.4)]
        shingles(s, *q, 6, 6, ROOFS[k % 2 * 3])
        s.poly([q[1] - (0, 0.1, 0), q[0] - (0, 0.1, 0), np.array((0, 70.4, 0))], [(0, 1, 2)], shade(WOOD, 0.6))
        s.beam(q[0], q[3], 0.55, shade(WOOD, 0.9), 5)
    log(s, (0, 70.5, 0), (0, 90.5, 0), 1.0, 0.7, WOOD, 8, cuts=3)
    lathe(s, (0, 0, 0), [(1.0, 90.2), (0.95, 91), (0.1, 92.4)], IRON, 8)
    for x in (-1, 1):  # the boom is two timbers with the mast between them
        log(s, boom(-17) + (x * 1.15, 0, 0), boom(8) + (x * 1.1, 0, 0), 0.72, 0.66, WOOD, 7, cuts=3)
        s.beam(boom(7) + (x * 1.05, 0, 0), boom(23.5) + (x * 0.2, 0, 0), 0.95, tone(WOOD), 5)
    for z in (-16, -9, 0, 7.5, 15, 22.6):
        w = 2.2 if z < 8 else 2.2 - 0.09 * (z - 7)
        s.box(boom(z), (2 * w, 1.75, 0.9), IRON, pitch=-26.6)
    for z in (-15, 14, 22):
        chain(s, (0, 90, 0.2 if z > 0 else -0.2), boom(z) + (0, 0.8, 0), 0.6)
    # its counterweight: a boulder in an iron cradle
    w = boom(-16)
    for x in (-1.3, 1.3):
        chain(s, w + (x, -0.7, 0), w + (x, -5.2, 0), 0.6)
    s.rock(w - (0, 8.6, 0), (6.2, 7.4, 5.8), tone(STONE), 5, 26)
    for y in (-6.6, -10.4):
        lathe(s, w, [(3.0, y - 0.35), (3.1, y), (3.0, y + 0.35)], IRON, 10)
    for x, z in ((-3, 0), (3, 0), (0, 2.9), (0, -2.9)):
        s.beam(w + (x, -5.2, z), w + (x * 0.9, -11.6, z * 0.9), 0.4, IRON, 4)
    s.beam(w + (-3.1, -5.2, 0), w + (3.1, -5.2, 0), 0.6, IRON, 4)
    return chain(s, boom(21.3) - (0, 0.6, 0), boom(21.3) - (0, 4.4, 0), 0.8)


def tower_core():
    """What burns in the lantern house."""
    return lathe(Shape(), (0, 0, 0), [(0.1, 62), (3.4, 62.2), (3.9, 64), (3.9, 67.5), (3.2, 69), (0.1, 69.2)], lambda i, k: shade(WARM, 1.1 if i in (2, 3) else 0.85), 12)


def tower_seams():
    """Thin light where two sheets of the tower's water lean together."""
    s = Shape()
    for k in range(6):
        top = (44, 36, 41, 52, 39, 48)[k]
        path = [leg(k, y) * (1.13, 1, 1.13) for y in np.linspace(21.4, top, 7)]
        tube(s, path, (0.16, 0.13, 0.1, 0.13, 0.09, 0.06, 0.02), LIGHT, 4, side=np.cross(path[-1] - path[0], (0, 1, 0)) / np.linalg.norm(np.cross(path[-1] - path[0], (0, 1, 0))))
    return s


def tower_water():
    """Black water that stands between the tower's legs, higher on one side than the other, as if it had been called and had not finished."""
    s = Shape()
    for k in range(6):
        high = (46, 34, 41, 55, 38, 50)[k]

        def at(x, y, z, k=k):
            a, b = leg(k, y), leg(k + 1, y)
            out = a + b - (0, 2 * y, 0)
            return a + (b - a) * (0.5 + 0.44 * x / 5) + out / np.linalg.norm(out) * z
        sheet(s, (-5, 5), 20.4, lambda x, h=high: h + 0.05 * x * x, 5, 8, 0.6, at, phase=k)
    for i, (r0, r1) in enumerate(((0.02, 9), (9, 14.2))):  # the pool on the roof that it rises from
        for k in range(16):
            a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            s.poly([(math.sin(t) * r, 21.1 + 0.05 * ((k + i) % 2 if t == a else (k + 1 + i) % 2), math.cos(t) * r) for t, r in ((a, r0), (a, r1), (b, r1), (b, r0))], [(0, 1, 2, 3)], [tone(WATER[i], 0.06)])
    return room_water(s)  # it is fed from the room below


APO, INNER = 14.4, 12.7  # the room under it: eight sides, this far from the middle outside and inside


def side_block(s, y0, y1, z0, z1, color, w=1.0, x=(-1, 1), batter=0.0):
    """A block that fills one of the eight sides between two depths; x is in halves of the side. batter sets its foot further out."""
    t = math.tan(math.radians(22.5)) * w
    return s.hull([(a * (z + e) * t, y, z + e) for a in x for y, k in ((y0, batter), (y1, 0)) for z, e in ((z0, 0), (z1, k))], color)


def courses(s, y0, y1, z):
    """Two rows of rough stone at the foot of a side, thicker below."""
    for row, (a, b, e) in enumerate(((y0, (y0 + y1) / 2 - 0.05, 0.9), ((y0 + y1) / 2 + 0.05, y1, 0.45))):
        cuts = [-1, *(np.linspace(-1, 1, 4 + row)[1:-1] + rng.uniform(-0.1, 0.1, 2 + row)), 1]
        for u, w in zip(cuts, cuts[1:]):
            side_block(s, a, b, z - 0.8, z + e * rng.uniform(0.75, 1.15), tone(STONE, 0.14), 0.96, (u + 0.015, w - 0.015), 0.25)


def room_floor():
    s = Shape()
    lathe(s, (0, 0, 0), [(16.6, -13), (16, -1), (17.4, -0.6), (17.4, 0.1), (16.4, 0.45)], lambda i, k: tone((FOOT, STONE, STONE, WALLS[2])[i], 0.1), 16)
    for n, (a, b, count) in enumerate(((0.02, 4.4, 8), (4.4, 8.6, 12), (8.6, 12.5, 16))):
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.02, 0.98)]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.08, b - 0.08) for y in (0.2, 0.62)], tone((WALLS[2], STONE, STONE)[n], 0.13))
    return s


def room_wall():
    """Peat-dark boards over a stone foot, between heavy beams."""
    s = Shape()
    side_block(s, 0.3, 17.4, INNER + 0.3, APO - 0.4, shade(WOOD, 0.7))
    courses(s, 0.4, 4.4, APO)
    for y0, y1, z in ((4.45, 5.3, APO + 0.55), (15.8, 17.2, APO + 0.6)):
        side_block(s, y0, y1, APO - 0.6, z, tone(WOOD))
    cuts = np.linspace(-1, 1, 10)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):  # upright boards, each its own width and shade
        side_block(s, 5.3, 15.8, APO - 0.6, APO + rng.uniform(-0.12, 0.22), tone(mix(WOOD, WALLS[0], (0.55, 0.35, 0.7, 0.45, 0.6)[k % 5]), 0.08), 0.94, (a + 0.012, b - 0.012))
    for k in range(6):
        side_block(s, 0.8, 16.4, INNER, INNER + 0.5, tone(mix(WOOD, WALLS[0], 0.6), 0.09), 0.95, (-1 + k / 3 + 0.02, -1 + (k + 1) / 3 - 0.02))
    side_block(s, 5, 5.7, INNER - 0.25, INNER + 0.3, WOOD, 0.94)
    return s


def room_pane_wall():
    """A side with a tall opening that only water closes."""
    s = Shape()
    side_block(s, 0.3, 3, INNER, APO, shade(WALLS[1], 0.86))
    side_block(s, 14.4, 17.4, INNER, APO, shade(WALLS[1], 0.7))
    courses(s, 0.4, 2.7, APO)
    for y0, y1, z in ((2.7, 3.5, APO + 0.75), (13.8, 15.2, APO + 0.7), (15.9, 17.2, APO + 0.6)):  # sill, lintel, plate
        side_block(s, y0, y1, INNER - 0.2, z, tone(WOOD))
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x in (4.6, 5.8) for y in (3, 14.4) for z in (INNER + 0.05, APO - 0.05)], tone(WOOD))
        for y in (5.4, 12):  # iron clasps that hold the sheet's edge
            s.hull([(side * x, y + a, z) for x, a in ((4.7, 0.5), (4.7, -0.5), (3.9, 0.2), (3.9, -0.2)) for z in (INNER + 0.3, APO + 0.25)], IRON)
    return s


def room_pane():
    return sheet(Shape(), (-4.7, 4.7), 3.1, lambda x: 14.2, 6, 6, 0.6, lambda x, y, z: (x, y, z * 0.6 + 13.55), phase=2)


def room_post():
    """Corner timber: it rakes in from a stone foot like a buttress and carries the roof."""
    s = Shape()
    a, b = (0, -7, 19.4), (0, 18.4, 16.2)
    log(s, a, b, 1.35, 1.05, WOOD, 9, cuts=4)
    for t in (0.36, 0.62, 0.92):
        band(s, a, b, t, 1.42 - 0.3 * t, 0.8, sides=9)
    s.hull([(x, y, z) for y, w, z0, z1 in ((-7, 1.9, 16, 21.6), (1.7, 1.6, 16, 20.2), (2.2, 1.2, 16.4, 19.6)) for x in (-w, w) for z in (z0, z1)], tone(STONE))
    return s.hull([(x, y, z) for x in (-0.95, 0.95) for y in (0.2, 17.2) for z in (INNER / math.cos(math.radians(22.5)) - 0.5, 16)], shade(WOOD, 0.8))


def room_lintel():
    s = Shape()
    side_block(s, 13.2, 17.4, INNER, APO, shade(WALLS[1], 0.8))
    side_block(s, 12.8, 14.6, INNER - 0.2, APO + 0.9, tone(WOOD), 1.02)
    side_block(s, 15.9, 17.2, APO - 0.6, APO + 0.6, tone(WOOD))
    for x in (-3.6, 3.6):
        s.box((x, 13.7, APO + 0.95), (0.9, 1.5, 0.35), IRON)
    return s


def room_roof():
    """A skirt of old shingles round the pool that the tower stands in."""
    t = math.pi / 8
    s = lathe(Shape(), (0, 0, 0), [(3, 16.95), (13.2, 17), (20.4, 17.3), (20.6, 17.7), (15.6, 22.3), (14.4, 22.4), (14.2, 20.6), (2, 20.5)], lambda i, k: shade(WOOD, 0.75 if i < 3 else 0.6) if i != 4 else tone(STONE), 8)
    turned = math.atan2(s.verts[0][0], s.verts[0][2])
    for k in range(8):
        a, b = turned + 2 * t * k, turned + 2 * t * (k + 1)
        p = lambda q, r, y: (math.sin(q) * r, y, math.cos(q) * r)  # noqa: E731
        shingles(s, p(a, 21.0, 17.7), p(b, 21.0, 17.7), p(b, 15.5, 22.5), p(a, 15.5, 22.5), 5, 9, ROOFS[(0, 3, 0, 2)[k % 4]], 0.24, 0.2)
        s.beam(p(a, 21.1, 17.9), p(a, 15.4, 22.7), 0.7, shade(WOOD, 0.9), 5)
        s.beam(p(a, 15.2, 22.5), p(b, 15.2, 22.5), 1.1, tone(WOOD), 4)
    for k in range(8):  # rafters under the overhang and across the ceiling
        a = turned + t * (2 * k + 1)
        d = np.array((math.sin(a), 0, math.cos(a)))
        s.beam(d * 4 + (0, 17.02, 0), d * 12.6 + (0, 17.02, 0), 0.7, shade(WOOD, 0.9), 4)
        s.beam(d * 14 + (0, 17.0, 0), d * 20 + (0, 17.2, 0), 0.7, shade(WOOD, 0.9), 4)
    return s


def room_goods():
    """The keeper's work: a bench with a lantern open on it, shelves of oil, seats, the well that feeds the tower, and the lanterns of those who
    went out and are not back."""
    s = Shape()
    lathe(s, (0, 0.5, -7.2), [(3.7, 0), (3.4, 2.0), (3.8, 2.3), (3.8, 2.9), (3.1, 2.9), (3.0, 2.2)], lambda i, k: tone(STONE if i < 4 else FOOT, 0.12), 16)
    for k in range(4):
        a = 2 * math.pi * (k + 0.5) / 4
        s.beam((math.sin(a) * 3.5, 3.2, -7.2 + math.cos(a) * 3.5), (math.sin(a) * 3.5, 16.9, -7.2 + math.cos(a) * 3.5), 0.5, IRON, 6)
    for y in (7.5, 12.5):
        tube(s, [(math.sin(q) * 3.5, y, -7.2 + math.cos(q) * 3.5) for q in (2 * math.pi * k / 14 for k in range(14))], [0.22] * 14, IRON, 4, side=(0, 1, 0), closed=True)
    b = Shape()  # bench, against the left wall
    b.box((0, 3.3, 0), (8.4, 0.5, 3), WOOD).box((0, 2.9, 0), (8, 0.4, 2.6), shade(WOOD, 0.8))
    for x in (-3.6, 3.6):
        b.box((x, 1.7, 0), (0.7, 2.4, 2.4), shade(WOOD, 0.7), top=0.8)
    b.box((0, 4.5, -1.2), (8.4, 2, 0.4), shade(WOOD, 0.9)).box((-2.6, 3.65, 0.2), (1.6, 0.2, 1.2), PALE, yaw=12)
    lathe(b, (-0.7, 3.55, 0.3), [(0.42, 0), (0.45, 0.9), (0.3, 1.0), (0.12, 1.5)], METAL, 9)
    tip(b, lantern(), (2.2, 6.2, 0.4), pitch=180, scale=0.42)
    b.beam((0.4, 3.7, 0.8), (1.4, 3.7, -0.1), 0.18, METAL)
    s.add(b, (-9.9, 0.5, 1.2), 78)
    j = Shape()  # jars on two shelves, against the right wall
    for y in (3.2, 6.4, 9.6):
        j.box((0, y, 0), (7.8, 0.4, 1.8), WOOD)
        for k in range(5 if y < 9 else 0):
            h = rng.uniform(1.2, 2.2)
            lathe(j, (-3 + 1.5 * k, y + 0.2, 0.1), [(0.4, 0), (0.6, 0.3 * h), (0.5, 0.8 * h), (0.25, h)], tone((ROOFS[2], WALLS[3], ROOFS[0], STONE, WOOD)[(k + int(y)) % 5], 0.12), 10)
    for x in (-3.9, 3.9):
        j.box((x, 5, 0), (0.4, 9.6, 1.9), shade(WOOD, 0.75))
    s.add(j, (10.6, 0.5, 0.6), -90)
    for x in (-7.6, 7.6):  # seats by the door
        s.box((x, 1.9, 8.2), (3.8, 0.5, 2), WOOD, yaw=45 if x < 0 else -45).box((x, 1.1, 8.2), (2.8, 1.3, 1.3), shade(WOOD, 0.7), yaw=45 if x < 0 else -45)
    for k in range(9):  # unlit, each on its own nail
        a = math.pi + (k - 4) * 0.42
        if abs(k - 4) > 0:
            s.add(lantern(), (math.sin(a) * 9.6, 16.7, math.cos(a) * 9.6), yaw=40 * k, scale=0.42)
    return s


def room_water(s):
    """It climbs out of the well by itself."""
    return lathe(s, (0, 0, -7.2), [(3.0, 2.8), (3.02, 2.95), (2.3, 3.15), (1.9, 4.6), (1.75, 8), (1.9, 12), (2.3, 16.9)], lambda i, k: tone(WATER[(0, 1, 2, 2, 1, 1)[i]], 0.09), 12)


def room_light():
    """Light under the rim of the well and behind the plate of the walls."""
    s = Shape()
    for y, r, z, n, w, c in ((3.62, 2.75, -7.2, 14, 0.14, LIGHT), (16.2, 12.0, 0, 16, 0.2, WARM)):
        tube(s, [(math.sin(a) * r, y, z + math.cos(a) * r) for a in (2 * math.pi * k / n for k in range(n))], [w] * n, c, 4, side=(0, 1, 0), closed=True)
    return s


# ---------------------------------------------------------------- the gate and its bridge
def gate_post():
    """Faces +Z, over the road. A drum of old stone, and two great timbers with room for the beam between them."""
    s = lathe(Shape(), (0, 0, 0), [(6.4, -20), (5.8, -1), (5.9, 0.6)], lambda i, k: tone((FOOT, STONE)[i], 0.1), 16)
    for row in range(4):  # battered courses, joints broken
        y, r = 0.6 + 1.75 * row, 5.9 - 0.42 * row
        n = 10 - row
        for k in range(n):
            t = [2 * math.pi * (k + e + 0.5 * (row % 2)) / n for e in (0.015, 0.985)]
            o = rng.uniform(-0.12, 0.28)
            s.hull([(math.sin(a) * q, h, math.cos(a) * q) for a in t for q, h in ((r + o, y), (r + o + 0.12, y + 0.9), (r + o - 0.35, y + 1.7), (r - 2.2, y), (r - 2.2, y + 1.7))], tone(STONE, 0.15))
    s.cylinder((0, 6.2, 0), 3.4, 1.1, LEAF[2], 12, top=3.0)
    for x in (-1, 1):
        a, b = np.array((x * 2.4, 4, -0.3)), np.array((x * 2.05, 36 - x, 0.2))
        log(s, a, b, 1.35, 1.0, WOOD, 10, bow=0.3, cuts=5)
        for t in (0.16, 0.45, 0.72, 0.94):
            band(s, a, b, t, 1.46 - 0.34 * t, 0.9, sides=10)
        log(s, (x * 4.3, 6.4, -2.6), (x * 2.2, 21, -0.6), 0.75, 0.6, WOOD, 7, cuts=2)
    for y in (12, 24, 34.4):  # keys between the pair
        s.box((0, y, 0), (3.4, 0.9, 1.1), tone(WALLS[3]))
    for x in (-1, 1):
        chain(s, (x * 1.2, 33.5, 1.4), (x * 3.4, 7.4, 3.2), 0.7, 1.4)
    return s


def gate_beam():
    """Lies between the timbers of both gate posts, y = 0 its underside, and holds the raised water on iron hooks."""
    s = Shape()
    for x0, x1 in ((-29.5, -0.1), (0.1, 29.5)):
        s.hull([(x, y, z) for x in (x0, x1) for y, w in ((0, 0.75), (0.3, 0.9), (1.9, 0.9), (2.3, 0.7)) for z in (-w, w)], tone(WOOD))
    s.box((0, 1.1, 0), (5.6, 2.7, 2.1), IRON)
    for x in (-16.5, -11, -5.5, 5.5, 11, 16.5):
        s.box((x, 1.1, 0), (0.8, 2.6, 2.05), IRON)
        s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((0, -0.7), (0, 0.7), (-1.5, -0.55), (-1.5, 0.55))], IRON)
    return s


def gate_water():
    """The way shut: a black sheet held up over the road. It would fall to the bridge if the village had cause."""
    return sheet(Shape(), (-18.4, 18.4), 21.4, lambda x: 29.8, 14, 5, 2.4, foot=lambda x: 21.6 + 0.12 * math.sin(x * 1.7))


def bridge_row():
    """One step of the bridge: heavy black planks, wide enough for a cart, that lie on nothing."""
    s = Shape()
    cuts = [[-14.6, -5.2, 4.4, 14.5], [-14.4, -8.6, 2.0, 9.4, 14.6]]
    for z, row in zip((-1.05, 1.05), cuts):
        for a, b in zip(row, row[1:]):
            e = rng.uniform(0, 0.12)
            s.hull([(x, y, z + q) for x in (a + 0.07, b - 0.07) for y, w in ((-0.95, 0.9), (-0.12, 0.98), (0.02, 0.85)) for q in (-w + e, w - e)], board())
    for x in (-11.8, 0.4, 11.8):  # straps let into the planks
        s.box((x, -0.42, 0), (0.7, 0.92, 4.2), IRON)
    return s


def bridge_light():
    """A thin line of light under both edges."""
    s = Shape()
    for z in (-1, 1):
        s.hull([(a, y, z * b) for a, y, b in ((-13.6, -1.0, 1.5), (13.6, -1.0, 1.5), (-13.6, -1.0, 1.72), (13.6, -1.0, 1.72), (-13.4, -1.16, 1.6), (13.4, -1.16, 1.6))], LIGHT)
    return s


# ---------------------------------------------------------------- the market green
POOL_UP, POOL_R, BELLY = 30.0, 17.0, 4.8  # how high the pool hangs over the green, its rough radius, how far it bellies down


def pool_edge(a):
    return POOL_R + 1.7 * math.sin(2 * a + 0.4) + 0.9 * math.sin(3 * a) + 0.5 * math.sin(5 * a + 1)


def hung_pool():
    """A pool that hangs level over the middle of the village, black and heavy from below. It pulls upwards: chains hold it down."""
    s, n = Shape(), 32
    ways = [2 * math.pi * k / n for k in range(n)]
    rings = ((0.0, -BELLY), (0.2, -BELLY * 0.97), (0.42, -BELLY * 0.86), (0.64, -BELLY * 0.64), (0.82, -BELLY * 0.38), (0.95, -0.7), (1.0, 0.1), (0.95, 0.5), (0.5, 0.42), (0.0, 0.42))
    pts = [(math.sin(a) * pool_edge(a) * max(q, 0.004), y + (0.22 * math.sin(a * 5 + 7 * q) if 0.1 < q < 0.9 else 0), math.cos(a) * pool_edge(a) * max(q, 0.004)) for q, y in rings for a in ways]
    faces, c = [], []
    shades = (WATER[3], mix(WATER[2], WATER[3], 0.5), WATER[2], WATER[1], WATER[2], SKY[0], WATER[4], SKY[1], SKY[0])
    for j in range(len(rings) - 1):
        for k in range(n):
            a, b = j * n + k, j * n + (k + 1) % n
            faces.append((a + n, b + n, b, a)[::-1])
            c.append(tone(shades[j], 0.05))
    return s.poly(pts, faces, c)


def anchor():
    """A block of the old quay with an iron eye: one end of a chain that keeps the pool from leaving. +Z faces the pool."""
    s = Shape()
    s.hull([(x * w, y, z * w) for y, w in ((-5, 2.5), (1.6, 2.3), (2.5, 1.8)) for x in (-1, 1) for z in (-1, 1)], tone(STONE, 0.05))
    s.hull([(x * 1.7, y, z * w) for y, w in ((2.4, 1.6), (3.5, 1.2), (3.8, 0.8)) for x in (-1, 1) for z in (-1, 1)], tone(shade(STONE, 0.85), 0.05))
    for x in (-1.15, 1.15):
        s.hull([(x + a, y, z) for a in (-0.28, 0.28) for y, z in ((0, -2.5), (0, 2.5), (2.7, -2.0), (2.7, 2.0), (4.0, -0.9), (4.0, 0.9))], IRON)
    return tube(s, [(0, 4.5 + math.sin(a) * 0.95, 0.1 + math.cos(a) * 0.95) for a in (2 * math.pi * k / 10 for k in range(10))], [0.3] * 10, shade(IRON, 1.3), 6, side=(1, 0, 0), closed=True)


def spring_light():
    """Light in the pit under the grate."""
    return lathe(Shape(), (0, 0, 0), [(2.7, -0.6), (2.6, 0.16), (0.3, 0.2)], lambda i, k: shade(LIGHT, 0.85 + 0.1 * (k % 2)), 12)


def pad_kerb():
    """A low stone rim round one of the market's pools."""
    s, n = Shape(), 14
    for k in range(n):
        t = [2 * math.pi * (k + e) / n for e in (0.02, 0.98)]
        h, o = 0.85 + rng.uniform(-0.12, 0.22), rng.uniform(-0.15, 0.2)
        s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a in t for r, y in ((11.1, -3), (12.9, -3), (11.2, h), (12.2 + o, h + 0.06), (12.6 + o, h - 0.35))], tone(STONE, 0.14))
    return s


def pad_water():
    s = Shape()
    for i, (r0, r1) in enumerate(((0.02, 6), (6, 11.3))):
        for k in range(14):
            t = [2 * math.pi * (k + e) / 14 for e in (0, 1)]
            s.poly([(math.sin(a) * r, 0.42 + 0.05 * ((k + (a == t[1]) + (r == r1 and i == 0)) % 2), math.cos(a) * r) for a, r in ((t[0], r0), (t[0], r1), (t[1], r1), (t[1], r0))], [(0, 1, 2, 3)], [tone(WATER[(i + k) % 2], 0.05)])
    return s


def pad():
    """A raft of old planks that floats a hand's breadth above its pool, and the chains that keep it from rising further."""
    s, n = pad_kerb(), 12
    for k in range(n):
        x0, x1 = -10.3 + 20.6 * k / n, -10.3 + 20.6 * (k + 1) / n
        z = math.sqrt(10.6 ** 2 - max(abs(x0), abs(x1)) ** 2) if max(abs(x0), abs(x1)) < 10.2 else 2.6
        z0, z1 = -z - rng.uniform(-0.3, 0.1), z + rng.uniform(-0.3, 0.1)
        cut = rng.uniform(-0.4, 0.4) * z
        for a, b in ((z0, cut - 0.05), (cut + 0.05, z1)):
            s.hull([(x, y, q) for x, e in ((x0 + 0.07, 0.1), (x1 - 0.07, -0.1)) for y, f in ((1.15, 0), (1.85, 0), (1.95, 1)) for q in (a, b) for x in (x + e * f,)], board())
    for z in (-5.4, 5.4):
        s.beam((-8.4, 1.0, z), (8.4, 1.0, z), 0.7, shade(WOOD, 0.75), 4)
    for k in range(4):
        a = math.pi * (0.25 + 0.5 * k)
        d = np.array((math.sin(a), 0, math.cos(a)))
        chain(s, d * 9.6 + (0, 1.5, 0), d * 11.9 + (0, 1.0, 0), 0.55)
        s.box(d * 12.0 + (0, 1.0, 0), (0.9, 0.5, 0.9), IRON, yaw=math.degrees(a))
    return s


def pad_light():
    s, n = Shape(), 20
    return tube(s, [(math.sin(2 * math.pi * k / n) * 9.1, 0.86, math.cos(2 * math.pi * k / n) * 9.1) for k in range(n)], [0.16] * n, LIGHT, 4, side=(0, 1, 0), closed=True)


def barrel(s, at, k=1.0):
    at = np.array(at, float)
    lathe(s, at, [(1.0 * k, 0), (1.25 * k, 0.9 * k), (1.28 * k, 1.6 * k), (1.02 * k, 2.6 * k), (0.9 * k, 2.5 * k)], lambda i, j: board(), 12)
    for y, r in ((0.5, 1.2), (2.05, 1.23)):
        lathe(s, at, [(r * k, y * k), (r * k + 0.07, (y + 0.05) * k), (r * k + 0.05, (y + 0.28) * k)], IRON, 12)
    return s


def stall():
    """A market stall of old boards. Its roof is apart."""
    s = Shape()
    for x in (-6, 6):
        log(s, (x, 0, 3.4), (x * 0.97, 9.8, 3.2), 0.45, 0.38, WOOD, 7, cuts=2)
        log(s, (x, 0, -4.2), (x * 0.97, 9.8, -4), 0.45, 0.38, WOOD, 7, cuts=2)
        s.beam((x * 0.97, 9.5, -4.8), (x * 0.97, 9.5, 4.6), 0.7, tone(WOOD), 4)
        s.beam((x * 0.98, 6.8, 3.2), (x * 0.7, 9.4, 3.2), 0.45, tone(WOOD), 4)
    for z in (3.2, -4):
        s.beam((-6.8, 9.9, z), (6.8, 9.9, z), 0.7, tone(WOOD), 4)
    for k in range(9):  # back wall, a board missing
        if k != 6:
            s.box((-5.1 + 1.26 * k, 3.7 + 0.1 * (k % 3), -4.1), (1.16, 7.2 + 0.2 * (k % 3), 0.3), board(0.12))
    s.beam((-5.8, 6.2, -3.8), (5.8, 6.2, -3.8), 0.5, shade(WOOD, 0.8), 4)
    for k in range(8):  # counter: upright boards under two planks
        s.box((-5.0 + 1.43 * k, 1.5, 4.3), (1.34, 3.0, 0.3), board())
    for z in (3.55, 4.55):
        s.box((0, 3.2, z), (12.4, 0.42, 0.95), tone(WOOD))
    for x in (-5.8, 5.8):
        s.box((x, 1.5, 3.8), (0.4, 3, 1.2), shade(WOOD, 0.75))
    s.hull([(x, y, z) for x in (-1.5, 1.6) for y, z in ((3.44, 3.2), (3.5, 3.2), (3.44, 5.12), (3.5, 5.18))], ACCENT[1]).hull([(x * e, y, z) for y, e, z in ((3.44, 1, 5.08), (3.44, 1, 5.18), (1.7, 0.94, 5.02), (1.8, 0.94, 5.14)) for x in (-1.5, 1.6)], ACCENT[1])
    barrel(s, (-4.4, 0, -2.4))
    barrel(s, (-1.9, 0, -2.7), 0.82)
    for x, y, z, a in ((3.6, 0, -2.6, 8), (3.9, 1.72, -2.7, -11)):
        s.box((x, y + 0.85, z), (2.4, 1.6, 1.9), board(), yaw=a)
        for q in (-0.8, 0.8):
            s.add(Shape().box((q, y + 0.85, 0), (0.28, 1.7, 2.02), shade(WOOD, 0.8)), (x, 0, z), a)
    for k in range(3):  # traps hung from the beam
        lathe(s, (-3.4 + 1.5 * k, 6.7, -2.9), [(0.25, 0), (0.55, 0.5), (0.5, 1.7), (0.2, 2.4)], lambda i, j: WALLS[1] if j % 2 else shade(WOOD, 1.1), 8)
        s.beam((-3.4 + 1.5 * k, 9, -2.9), (-3.4 + 1.5 * k, 9.9, -2.9), 0.12, IRON, 3)
    return s


def stall_roof():
    return gable_roof(Shape(), 15.4, 12.0, 9.9, 14.2, 5, 9, ROOFS[3], -0.4)


def basket():
    """Cut peat in a wicker basket."""
    s = lathe(Shape(), (0, 0, 0), [(0.7, 0), (1.0, 0.6), (1.1, 1.1), (0.95, 1.1), (0.8, 0.8)], lambda i, k: tone(mix(WOOD, WALLS[1], 0.45), 0.1), 10)
    for k, (x, y, z) in enumerate(((-0.35, 1.0, 0.1), (0.38, 1.0, -0.2), (0.05, 1.42, 0.12))):
        s.box((x, y, z), (0.6, 0.42, 1.1), tone(FOOT, 0.15), yaw=35 * k - 20)
    return s


def mirror():
    """The Looking Water: a sheet in a plain frame, with a seat before it. People come to see the house it shows, which was never built."""
    s = Shape()
    for x in (-5.4, 5.4):
        log(s, (x, -0.1, 0), (x * 0.985, 17, 0), 0.95, 0.75, WOOD, 9, bow=0.12, cuts=4)
        for t in (0.09, 0.5, 0.86):
            band(s, (x, 0, 0), (x * 0.985, 17, 0), t, 1.02 - 0.2 * t, 0.6, sides=9)
        for z in (-1, 1):
            log(s, (x, 0, z * 3.4), (x, 7.5, z * 0.5), 0.45, 0.36, WOOD, 6, cuts=1)
    s.hull([(x, y, z) for x in (-7.2, 7.2) for y, w in ((15.2, 0.8), (15.5, 0.95), (16.6, 0.95), (16.9, 0.7)) for z in (-w, w)], tone(WOOD))
    s.hull([(x, y, z) for x in (-4.6, 4.6) for y, w in ((0, 1.5), (1.4, 1.2), (1.7, 0.9)) for z in (-w, w)], tone(STONE))
    for x in (-2.6, 2.6):
        s.hull([(x + a, y, 5.2 + z) for a in (-0.4, 0.4) for y, z in ((0, -0.9), (0, 0.9), (1.7, -0.7), (1.7, 0.7))], tone(STONE))
    return s.box((0, 1.95, 5.2), (7.6, 0.5, 2.2), tone(WOOD))


def mirror_water():
    """It shows the marsh behind you as it is, but for one thin house on legs with a window lit."""
    s, dark = sheet(Shape(), (-4.7, 4.7), 1.6, lambda x: 15.3, 6, 7, 0.5, phase=3), shade(WATER[0], 0.75)
    for pts, c, z in (([(-1.9, 7.4), (0.9, 7.4), (1.0, 11.6), (-1.8, 11.5)], dark, 0.6), ([(-2.3, 11.3), (1.4, 11.4), (0.1, 14.2), (-0.7, 14.2)], shade(dark, 0.8), 0.64), ([(0.5, 12.6), (1.0, 12.6), (1.0, 14.5), (0.5, 14.5)], dark, 0.6),
                      ([(1.0, 7.4), (2.8, 7.4), (2.8, 9.0), (1.0, 9.9)], shade(dark, 0.9), 0.62), *(([(x, 4.6), (x + 0.22, 4.6), (x + 0.26, 7.5), (x + 0.04, 7.5)], dark, 0.6) for x in (-1.8, -0.6, 0.6, 2.4)),
                      ([(-1.0, 9.6), (-0.4, 9.6), (-0.4, 10.8), (-1.0, 10.8)], WARM, 0.7)):
        s.poly([(x, y, z) for x, y in pts], [tuple(range(len(pts)))], c)
    return s


# ---------------------------------------------------------------- what people have left standing about
def held_frame():
    """Four posts chained round a wall of water that took a boat and will not give it back."""
    s = Shape()
    for x in (-1, 1):
        for z in (-1, 1):
            a, b = (x * 5.6, 0, z * 1.9), (x * 5.3, 17.5 + x * z, z * 1.5)
            log(s, a, b, 0.72, 0.55, WOOD, 8, cuts=3)
            for t in (0.12, 0.7):
                band(s, a, b, t, 0.78 - 0.16 * t, 0.6)
        for y in (3.2, 15.6):
            s.beam((x * 5.5, y, -2.3), (x * 5.5, y, 2.3), 0.7, tone(WOOD), 4)
    s.beam((-6.4, 16.6, 0), (6.4, 16.6, 0), 1.0, tone(WOOD), 4)
    s.hull([(x, y, z) for x in (-5, 5) for y, w in ((0, 1.7), (1.2, 1.4), (1.5, 1.0)) for z in (-w, w)], tone(STONE))
    for x in (-1, 1):  # people have tried to pull it free
        chain(s, (x * 5.2, 14.6, 1.6), (x * 1.4 + 0.5, 8.6, 5.4), 0.5, 0.7)
    return s


def held_boat():
    """Driven through the sheet to its middle, bow down on the near side."""
    s, a = Shape(), math.radians(-13)
    k = 1.4
    return skiff(s, lambda x, y, z: (k * x + 0.12 * y, 7.6 + k * (z * math.cos(a) + y * math.sin(a)), k * (y * math.cos(a) - z * math.sin(a)) + 1.2), 1.35)


def held_water():
    s = sheet(Shape(), (-5.0, 5.0), 1.4, lambda x: 15.4 + 0.02 * x * x, 6, 7, 1.0, phase=5)
    for z in (-1, 1):  # the surface is drawn up round the hull, as round a stone in a stream
        ring = [(math.sin(t) * 2.8 + 0.1 * z, 8.2 + math.cos(t) * 1.9 - 0.2 * z, z * 0.66) for t in (2 * math.pi * k / 18 for k in range(18))]
        tube(s, ring, [0.2] * 18, SKY[1], 5, side=(0, 0, 1), closed=True)
    return s


def mending():
    """A boat keel up on trestles, half its new planks on, and the tools laid down for the night."""
    s = skiff(Shape(), lambda x, y, z: (1.25 * y, 5.3 - 1.3 * z, 1.3 * x), 1.25)
    for x in (-2.8, 2.6):
        for z in (-1, 1):
            for e in (-0.7, 0.7):
                s.beam((x + e, 0, z * 2.3), (x + e * 0.3, 3.6, z * 1.2), 0.4, tone(WOOD), 4)
        s.beam((x, 3.5, -2.4), (x, 3.5, 2.4), 0.6, tone(WOOD), 4)
    for k in range(4):  # new timber, stacked with its ends uneven
        s.box((0.4 * (k % 2) - 0.4, 0.25 + 0.42 * (k // 2), 6.2 + 1.15 * (k % 2)), (8.4 - 0.9 * k, 0.32, 1.0), tone(WALLS[1], 0.12), yaw=3 * (k % 3) - 3)
    barrel(s, (6.6, 0, 3.4), 0.85)
    lathe(s, (5.4, 0, -4.6), [(0.9, 0.6), (1.25, 1.2), (1.2, 2.0), (1.3, 2.1), (1.0, 2.1), (0.9, 1.7)], IRON, 12)  # the tar pot, on three stones
    for k in range(3):
        s.rock((5.4 + math.sin(2.1 * k) * 1.1, 0.3, -4.6 + math.cos(2.1 * k) * 1.1), (1.1, 0.9, 1.0), STONE, k, 10)
    s.box((-6.0, 1.5, -3.6), (2.8, 0.35, 1.8), tone(WOOD), yaw=20)
    for x, z in ((-7.0, -4.0), (-5.0, -3.2)):
        s.box((x, 0.7, z), (0.4, 1.4, 1.4), shade(WOOD, 0.8), yaw=20)
    s.beam((-6.8, 1.8, -3.9), (-5.4, 1.8, -3.3), 0.2, WALLS[1], 5).box((-5.4, 1.85, -3.3), (0.4, 0.4, 0.9), IRON, yaw=20)
    return s


def nets():
    """Nets hung to dry between two leaning posts, mended in places with a lighter twine, and traps at the foot."""
    s = Shape()
    for side in (-1, 1):
        a, b = np.array((side * 9.6, -3, 0)), np.array((side * 10.2, 12.4, 0))
        log(s, a, b, 0.72, 0.5, WOOD, 8, bow=0.2, cuts=3)
        rope(s, (side * 10.05, 10.2, 0), 0.68, 3)
        log(s, (side * 9.8, -2, -3.4), (side * 10.0, 8, -0.4), 0.42, 0.34, WOOD, 6, cuts=1)
        for k in range(4):
            a = 1.5 * k + side
            s.rock((side * 9.8 + math.sin(a) * 1.3, 0, math.cos(a) * 1.3), (1.5, 1.1, 1.3), tone(STONE, 0.12), k, 10)
    s.beam((-10.8, 10.9, 0), (10.8, 10.9, 0), 0.5, tone(WOOD), 6)
    return s


def net_mesh():
    s = Shape()

    def at(u, v):  # u along the pole, v down
        x = -8.6 + 17.2 * u
        return np.array((x, 10.7 - v * (7.4 + 1.3 * math.sin(3.1 * u + 0.5) - 1.6 * math.sin(math.pi * u * 3) ** 2), 0.5 * math.sin(7 * u) * v + 0.35))
    n, m = 14, 5
    for i in range(n + 1):
        for j in range(m):
            for e in (0, 1):  # diagonals that cross
                i0, i1 = (i, i + 1) if e == 0 else (i + 1, i)
                if i1 > n or i0 > n:
                    continue
                s.beam(at(i0 / n, j / m), at(i1 / n, (j + 1) / m), 0.13, WALLS[1] if (i // 4 + j) % 5 == 0 else shade(WALLS[3], 0.75), 3)
    for i in range(n):  # weights along the foot
        p = at(i / n, 1)
        s.beam(p, at((i + 1) / n, 1), 0.22, shade(WOOD, 1.1), 3)
    for k, (x, z, a) in enumerate(((3.6, 2.6, 70), (6.0, 2.9, 110), (-6.2, 2.4, 80))):  # eel traps
        t = lathe(Shape(), (0, 0, 0), [(0.45, 0), (0.95, 0.8), (0.9, 2.6), (0.4, 4.0), (0.6, 4.3)], lambda i, j: WALLS[1] if j % 2 else shade(WOOD, 1.15), 10)
        tip(s, t, (x, 0.8, z), yaw=a, pitch=88)
    return s


def moored():
    """A boat tied up on the face of a standing sheet, bow to the sky, as calmly as at any quay. Local +Z is away from the water's face."""
    s = skiff(Shape(), lambda x, y, z: (x, y, z))
    s.beam((0, 5.2, 2.0), (0, 5.7, 2.5), 0.5, IRON, 6)
    line = curve([(0, 5.5, 2.4), (2.2, 4.2, 1.2), (3.6, 0, 0.6), (3.0, -6, 0.7), (3.4, -10.4, 1.6)], 12)
    for a, b in zip(line, line[1:]):
        s.beam(a, b, 0.24, 0x6B5C40, 4)
    for k in range(3):  # a coil of rope in the stern
        tube(s, [(math.sin(a) * (0.75 - 0.12 * k), -3.7 + math.cos(a) * (0.75 - 0.12 * k), 0.5 + 0.24 * k) for a in (2 * math.pi * j / 9 for j in range(9))], [0.15] * 9, 0x6B5C40, 4, side=(0, 0, 1), closed=True)
    return s


# ---------------------------------------------------------------- walks, lamps, planting
WALK, STEP, SIDE = 7.4, 1.15, 3.9  # length of one deck; the most one stands over the next; how near its middle may come to a house


def deck():
    """Four worn planks on two piles that stand a little proud of them."""
    s, n = Shape(), 4
    for k in range(n):
        z0, z1 = -WALK / 2 + WALK * k / n, -WALK / 2 + WALK * (k + 1) / n
        a, b = -3.0 - rng.uniform(0, 0.4), 3.0 + rng.uniform(0, 0.4)
        s.box(((a + b) / 2, -0.3 + 0.02 * (k % 2), (z0 + z1) / 2), (b - a, 0.6, z1 - z0 - 0.12), board())
    for x, top in ((-2.3, 1.5), (2.3, 1.1)):
        s.poly([(x * e + a, y + (0.35 * np.sign(a) if y > 0 else 0), b) for y, e, w in ((-14, 1.22, 0.42), (top, 1.46, 0.36)) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))],
               [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (5, 4, 7, 6)], [shade(WOOD, 0.8)] * 4 + [tone(WALLS[3])])
    return s


def deck_light():
    s = Shape()
    for x in (-3.15, 3.15):
        s.add(lathe(Shape(), (0, 0, 0), [(0.36, -1.5), (0.46, -1.0)], LIGHT, 6), (x, 0, 0))
    return s


def lamp():
    """The light sits low, in an iron basket on a stone, under a small shingled roof: whoever walks here is lit from below."""
    s = Shape().hull([(x, y, z) for y, w in ((-2, 1.9), (0.7, 1.7), (1.2, 1.3)) for x in (-w, w) for z in (-w * 0.85, w * 0.85)], tone(STONE, 0.1))
    lathe(s, (0, 0, 0), [(0.5, 1.2), (0.55, 1.6), (1.15, 2.1), (1.25, 2.5), (1.05, 2.5)], IRON, 8)
    for k in range(4):
        a = 2 * math.pi * (k + 0.5) / 4
        s.beam((math.sin(a) * 1.15, 2.3, math.cos(a) * 1.15), (math.sin(a) * 0.95, 4.7, math.cos(a) * 0.95), 0.16, IRON, 3)
    lathe(s, (0, 0, 0), [(1.05, 4.6), (0.95, 4.85)], IRON, 8)
    for x in (-1, 1):
        log(s, (x * 2.3, -2, -0.2), (x * 2.0, 9.4, 0.15 * x), 0.42, 0.32, WOOD, 6, cuts=1)
        s.beam((x * 2.05, 8.2, -1.6), (x * 2.05, 8.2, 1.6), 0.4, tone(WOOD), 4)
    s.beam((-2.5, 9.1, 0), (2.5, 9.1, 0), 0.45, tone(WOOD), 4)
    return gable_roof(s, 5.6, 4.3, 8.5, 10.5, 3, 4, ROOFS[3])


def lamp_light():
    return lathe(Shape(), (0, 0, 0), [(0.75, 2.5), (0.85, 3.2), (0.55, 4.0), (0.05, 4.6)], lambda i, k: shade(WARM, (0.9, 1.15, 1.0)[i]), 7)


def line_post():
    """Leans a little away from the road, against the weight of the line."""
    s = lathe(Shape(), (0, 0, 0), [(2.4, -6), (2.1, 0.4), (1.5, 1.3), (0.6, 1.6)], lambda i, k: tone((FOOT, STONE, STONE)[i], 0.1), 9)
    HOOK["RW_LINE_POST"] = mast(s, 0, 0, 26, 1.15, 5.6, (0, -1.4))
    return s


SPAN, HANG = 46.0, 3  # how far apart the posts of an overhead line stand


def sag(x):
    return -3.0 * (1 - (x / (SPAN / 2 - 4.6)) ** 2)


def line():
    """A tarred rope across the road, with three lanterns on it. y = 0 is where it is tied."""
    s, w = Shape(), SPAN / 2 - 4.6
    xs = np.linspace(-w, w, 11)
    tube(s, [(x, sag(x), 0) for x in xs], [0.2] * 11, shade(WOOD, 0.8), 5, side=(0, 0, 1))
    for x in np.linspace(-w, w, HANG + 2)[1:-1]:
        s.add(lantern(), (x, sag(x), 0), scale=0.7)
    return s


def line_light():
    s, w = Shape(), SPAN / 2 - 4.6
    for x in np.linspace(-w, w, HANG + 2)[1:-1]:
        s.add(lantern_light(), (x, sag(x), 0), scale=0.7)
    return s


def bench():
    s = Shape()
    for x in (-2.9, 2.9):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((-2.5, -1.1), (-2.5, 1.1), (1.7, -1), (1.7, 1.1))], tone(STONE))
        s.beam((x, 1.6, -0.9), (x, 4.6, -1.6), 0.5, tone(WOOD), 4)
    for k in range(2):
        s.box((0, 1.95, -0.6 + 1.15 * k), (7.6, 0.4, 1.05), tone(WOOD, 0.1))
    return s.box((0, 3.7, -1.72), (7.4, 1.1, 0.35), tone(WOOD, 0.1), pitch=-10)


def reeds():
    s, r = Shape(), np.random.default_rng(4)
    for k in range(13):
        a, q = r.uniform(0, 6.28), 3.4 * math.sqrt(r.uniform(0, 1))
        reed(s, math.cos(a) * q, math.sin(a) * q * 0.7, r.uniform(4, 12), r.uniform(-2.2, 2.2, 2), tone((*LEAF, WALLS[1])[k % 4], 0.1), r.uniform(0.22, 0.36))
    for x, z, h, w in ((-1.2, 0.6, 9.5, 0.8), (0.8, -0.5, 11.5, -0.6)):
        path = curve([(x, 0, z), (x + w * 0.2, h * 0.6, z), (x + w, h, z)], 2)
        tube(s, path, (0.14, 0.12, 0.1), LEAF[1], 3, side=(0, 0, 1))
        lathe(s, path[-1], [(0.1, -0.2), (0.32, 0.2), (0.3, 2.2), (0.04, 3.6)], shade(WOOD, 0.85), 6)
    s.verts = [(x, y - 1.2, z) for x, y, z in s.verts]
    return s


def peat_cut():
    """Where the village digs its fuel: a boarded pit full of black water, its face cut in steps, the bricks stacked to dry beside it."""
    s = Shape()
    for z0, z1 in ((-4.6, -4.1), (1.5, 2.0)):
        for a, b in ((-6.4, -0.1), (0.1, 6.4)):
            s.hull([(x, y, z) for x in (a, b) for y in (-2.5, 0.95 + rng.uniform(-0.15, 0.2)) for z in (z0, z1)], board(0.14))
    for x in (-6.5, 6.5):
        s.hull([(x + a, y, z) for a in (-0.25, 0.25) for y in (-2.5, 1.0) for z in (-4.6, 2.0)], board(0.14))
        for z in (-4.7, 2.1):
            s.box((x, 0.2, z), (0.6, 3.2 + rng.uniform(0, 0.6), 0.6), tone(shade(WOOD, 0.85)))
    s.box((0, -0.8, -1.3), (12.6, 2.6, 6.2), WATER[0])
    for k, (x, y) in enumerate(((5.2, 1.3), (3.9, 1.0), (2.7, 0.75))):  # the face that is being cut
        s.box((x, y / 2 - 0.4, -1.3 - 0.4 * k), (1.3, y + 0.8, 5.0 - 1.1 * k), tone(shade(FOOT, 1.25), 0.1))
    for m, x0 in enumerate((-5.6, 0.6)):  # two ricks of bricks, laid open so that the wind goes through
        for row in range(5):
            for k in range(4 - row // 2):
                s.box((x0 + 0.6 + 1.25 * (k + 0.25 * row), 0.2 + 0.5 * row, 3.6 + 0.12 * (row % 2)), (0.95, 0.46, 1.9), tone(mix(FOOT, WOOD, 0.45), 0.14), yaw=rng.uniform(-6, 6))
    s.box((-2.4, 1.05, -1.3), (1.5, 0.25, 7.4), board(), yaw=6)
    s.beam((1.2, 0.2, -2.6), (1.7, 4.6, -3.0), 0.2, tone(WALLS[1]), 5).box((1.2, 0.55, -2.6), (0.8, 1.3, 0.16), IRON)
    s.beam((1.3, 4.6, -3.0), (2.1, 4.65, -3.0), 0.2, tone(WALLS[1]), 4)
    return s


# ---------------------------------------------------------------- the village, for keeping out of everyone's way
# ---------------------------------------------------------------- the wave beside the street
WAVE = 46.0  # studs along the street
BACK = ((-9.0, 0), (-7.6, 3.4), (-6.0, 7.4), (-4.0, 11.6), (-1.4, 15.8), (1.8, 19.8), (5.2, 22.8), (8.4, 24.2), (11.0, 23.4), (12.8, 21.0), (13.6, 17.6))
FACE = ((12.5, 18.8), (10.9, 20.1), (8.7, 20.6), (6.5, 19.6), (4.7, 17.2), (3.5, 13.8), (2.9, 10.0), (3.0, 6.4), (3.7, 3.0), (5.0, 0))


def wave_high(x):
    """How much of the full wave stands at this point of its length: it was dying at both ends when it stopped."""
    return 0.36 + 0.64 * math.exp(-((x - 1.0) / 15.5) ** 4) + 0.03 * math.sin(x * 0.8)


def wave_at(p, x):
    k = wave_high(x)
    return p[0] * (0.35 + 0.65 * k), p[1] * k


def wave():
    """A breaker that came through the reeds one night and stopped. It is as tall as the houses, and its lip hangs over whoever walks here."""
    s, line, xs = Shape(), [*BACK, *FACE], np.linspace(-WAVE / 2, WAVE / 2, 40)
    m, n, b = len(line), len(xs), len(BACK)
    pts = []
    for i, x in enumerate(xs):
        for j, p in enumerate(line):
            z, y = wave_at(p, x)
            up = min(p[1] / 24, 1)
            rib = (0.42 if j >= b else 0.3) * math.sin(1.25 * x + 0.3 * j + 1.3 * math.sin(0.3 * x)) * math.sin(math.pi * min(0.15 + up, 0.9))
            tip_ = 0.9 * math.sin(2.1 * x + math.sin(x)) * (j in (b - 2, b - 1, b)) * wave_high(x)
            pts.append((x + 0.5 * math.sin(j * 0.7) * (0 < i < n - 1), y + tip_ * 0.7, z + rib + tip_ * 0.4))
    faces, c = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            a, q = i * m + j, (i + 1) * m + j
            faces += [(a, a + 1, q + 1), (a, q + 1, q)]
            up, streak = line[j][1] / 24, 0.5 + 0.5 * math.sin(2.5 * xs[i] + 0.35 * j)
            if j in (b - 2, b - 1):
                k = mix(SKY[1], WATER[4], 0.75 if j == b - 1 else 0.6 * streak)
            elif j == b - 3:
                k = mix(SKY[0], SKY[1], 0.4 + 0.6 * streak)
            elif j < b:
                k = mix(WATER[0], SKY[0], 0.75 * up + 0.25 * streak * up)
            else:
                k = mix(WATER[0], mix(WATER[3], SKY[1], up * 0.7), 0.15 + 0.7 * streak * (0.35 + 0.65 * up))
            c += [tone(k, 0.05), tone(k, 0.05)]
    for i in (0, n - 1):
        f = tuple(range(i * m, i * m + m))
        faces.append(f[::-1] if i == 0 else f)
        c.append(WATER[2])
    v = np.array(pts)
    flat = [(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)]
    if sum(np.dot(v[p], np.cross(v[q], v[r])) for p, q, r in flat) < 0:
        faces = [f[::-1] for f in faces]
    s.poly(pts, faces, c)
    for x in np.arange(-WAVE / 2 + 2, WAVE / 2 - 1, 0.8):  # the torn edge of the lip, hanging
        k, (z, y) = wave_high(x), wave_at(BACK[-1], x)
        if rng.uniform() < 0.45:
            continue
        w, long = 0.24, rng.uniform(0.3, 1.9) ** 1.4 * k
        s.poly([(x - w, y + 0.9, z), (x + w, y + 0.9, z + 0.1), (x, y + 0.7, z - 0.7), (x + rng.uniform(-0.3, 0.3), y - long, z - 0.1)], [(0, 1, 3)[::-1], (1, 2, 3)[::-1], (2, 0, 3)[::-1]], [WATER[4], SKY[1], SKY[0]])
    return s


def wave_frame():
    """What was built when it stopped: a kerb of quay stones round its foot, four props under the lip, and chains over its back. A boat, the
    beams of a house and a door are still in it."""
    s = Shape()
    for z, out, n in ((6.9, 1, 9), (-10.4, -1, 8)):
        cuts = np.linspace(-WAVE / 2 - 1, WAVE / 2 + 1, n + 1) + np.r_[0, rng.uniform(-0.7, 0.7, n - 1), 0]
        for a, b in zip(cuts, cuts[1:]):
            h, o = rng.uniform(2.0, 3.1), rng.uniform(-0.15, 0.25)
            s.hull([(x, y, z + q) for x, e in ((a + 0.06, 0.2), (b - 0.06, -0.2)) for y, w in ((-7, 1.7), (h - 0.4, 1.45)) for q in (-w, w)] + [(x, h, z + o * out + q) for x in (a + 0.4, b - 0.4) for q in (-1.0, 1.0)], tone(STONE, 0.13))
    for x in (-WAVE / 2 - 0.6, WAVE / 2 + 0.6):
        s.hull([(x + a * w, y, -1.8 + q * d) for y, w, d in ((-7, 1.6, 9.6), (3.4, 1.4, 9.3), (4.2, 1.0, 8.8)) for a in (-1, 1) for q in (-1, 1)], tone(shade(STONE, 0.88), 0.05))
    for x in (-9.0, -2.4, 5.0, 11.6):
        z, y = wave_at(FACE[2], x)
        foot, head = (x + rng.uniform(-0.6, 0.6), 1.0, 10.6), (x, y - 1.0, z)
        s.hull([(foot[0] + a * w, h, 10.7 + q * w) for h, w in ((-6, 1.8), (0.9, 1.6), (1.5, 1.2)) for a in (-1, 1) for q in (-1, 1)], tone(STONE, 0.08))
        log(s, foot, head, 1.05, 0.8, WOOD, 9, bow=0.3, cuts=4)
        for at in (0.08, 0.5, 0.9):
            band(s, foot, head, at, 1.08 - 0.2 * at, 0.7, sides=9)
        s.hull([(x + a, y - 1.3 + q, z + d) for a, q in ((-2.8, 0.5), (2.8, 0.5), (-2.8, 1.1), (2.8, 1.1), (-1.6, 0), (1.6, 0)) for d in (-0.75, 0.75)], tone(shade(WOOD, 0.9)))
        log(s, (x + 0.2, 1.4, 8.2), (x, y * 0.62, 10.0), 0.5, 0.42, WALLS[3], 6, cuts=1)
        over = [wave_at((6.0, 23.9), x), wave_at((-1.8, 16.6), x), wave_at((-6.8, 7.0), x)]
        line = [(x, q[1] + 0.4, q[0]) for q in over] + [(x, 2.4, -12.4)]
        for a, b in zip(line, line[1:]):
            chain(s, a, b, 0.85)
        s.hull([(x + a * w, h, -13.2 + q * w) for h, w in ((-6, 1.9), (1.4, 1.7), (2.3, 1.2)) for a in (-1, 1) for q in (-1, 1)], tone(STONE, 0.1))
    a = math.radians(24)  # the boat, half in: its bow looks down at the street
    skiff(s, lambda x, y, z: (-5.6 + 1.25 * x + 0.12 * y, 11.2 - 1.25 * (y * math.sin(a) - z * math.cos(a)), 6.0 + 1.25 * (y * math.cos(a) + z * math.sin(a))), 1.5)
    for p, q, r in (((1.0, 12.5, 2), (2.6, 16.0, 7.6), 0.55), ((2.8, 9.4, 2), (4.0, 10.6, 7.8), 0.5), ((8.6, 13.4, 2), (7.6, 12.2, 8.4), 0.55), ((9.4, 6.0, 2), (9.0, 8.0, 7.2), 0.45), ((-12.4, 5.2, 1.5), (-12.0, 7.0, 6.4), 0.45)):
        s.beam(p, q, r * 2, tone(WOOD, 0.1), 4)
    door = Shape()
    for k in range(4):
        door.box((-1.7 + 1.15 * k, 0, 0), (1.08, 8.0, 0.4), tone(ACCENT[1], 0.08))
    for y in (-2.6, 2.4):
        door.box((0, y, 0.25), (4.4, 0.5, 0.2), IRON)
    return tip(s, door, (8.4, 5.0, 4.3), yaw=14, pitch=-16, roll=24)


def wave_light():
    """A lamp that went in with the house. It is still burning."""
    return lathe(Shape(), (1.6, 6.3, 3.5), [(0.1, -1.2), (0.7, -0.8), (0.85, 0.2), (0.5, 1.1), (0.05, 1.4)], lambda i, k: shade(WARM, (0.9, 1.1, 1.1, 0.95)[i]), 9)


# ---------------------------------------------------------------- the yards between the houses. +Z is their front; feet go deep, for slopes
PANEL = 8.0


def post(s, x, z, high, w=0.55, lean=0.0):
    """A squared post cut to a slant, with an iron shoe."""
    s.hull([(x + a * w, y, z + b * w) for y in (-6, high) for a in (-1, 1) for b in (-1, 1)] + [(x + lean - w * 0.8, high + 0.7, z), (x + lean + w * 0.8, high + 0.55, z)], tone(shade(WOOD, 0.85)))
    return s.box((x, 0.5, z), (w * 2.25, 0.8, w * 2.25), IRON)


def fence():
    """Boards from broken boats, clinker laid and higher than a head, on driven posts. One plank is gone."""
    s, h = Shape(), PANEL / 2
    for x, high in ((-h, 6.6), (0, 5.8), (h, 6.9)):
        post(s, x, 0, high, 0.5)
    y = -0.8
    for k in range(6):
        d = rng.uniform(1.0, 1.25)
        for a, b in ((-h - 0.2, 0.1), (0.05, h + 0.2)):
            if k == 4 and a < -1:
                continue
            e = rng.uniform(-0.12, 0.12, 2)
            s.hull([(x, q + e[i], z) for i, x in enumerate((a, b)) for q, z in ((y, 0.62), (y, 0.88), (y + d + 0.25, 0.5), (y + d + 0.25, 0.68))], board(0.14))
        y += d
    s.beam((-h, 2.0, -0.55), (h, 1.7, -0.55), 0.55, tone(WOOD), 4).beam((-h, 5.0, -0.55), (h, 5.2, -0.55), 0.55, tone(WOOD), 4)
    tube(s, [(-2.6 + math.sin(a) * 0.8, 3.6 + math.cos(a) * 0.95, 1.02) for a in (2 * math.pi * k / 9 for k in range(9))], [0.2] * 9, 0x6B5C40, 5, side=(0, 0, 1), closed=True)
    return s


def tide():
    """A yard wall of standing water: a trough of quay stones, two posts, and nothing else that could hold it."""
    s, h = Shape(), PANEL / 2
    for k in range(3):
        a, b = -h + PANEL * k / 3, -h + PANEL * (k + 1) / 3
        s.hull([(x, y, z * w) for x in (a + 0.05, b - 0.05) for y, w in ((-6, 1.5), (1.1, 1.35), (1.5 + 0.12 * (k % 2), 1.0)) for z in (-1, 1)], tone(STONE, 0.12))
    for x, high in ((-h, 10.2), (h, 9.4)):
        log(s, (x, -6, 0), (x * 0.99, high, 0), 0.75, 0.6, WOOD, 8, cuts=3)
        band(s, (x, 0, 0), (x, high, 0), 0.24, 0.8, 0.6)
        band(s, (x, 0, 0), (x, high, 0), 0.86, 0.72, 0.5)
    return s


def tide_water():
    h = PANEL / 2 - 0.45
    return sheet(Shape(), (-h, h), 1.3, lambda x: 8.0 + 0.35 * (abs(x) / h) ** 6, 6, 6, 0.55, phase=4)


def trap(s, at, yaw=0, pitch=0, k=1.0):
    """A wicker eel trap, as long as an arm."""
    one = lathe(Shape(), (0, 0, 0), [(0.36, 0), (0.62, 0.45), (0.56, 1.7), (0.24, 2.6), (0.4, 2.9)], lambda i, j: tone(WALLS[1] if j % 2 else shade(WOOD, 1.3), 0.05), 9)
    return tip(s, one, at, yaw, pitch, scale=k)


def eel(s, x, y, z, long):
    """Split and hung to dry."""
    pts = [(x + 0.1 * math.sin(3 * t + x), y - long * t, z + 0.08 * math.sin(5 * t)) for t in (0, 0.35, 0.75, 1)]
    return tube(s, pts, [0.12, 0.22, 0.15, 0.03], tone(shade(FOOT, 1.7), 0.12), 4, side=(0, 0, 1), flat=1.6)


def rack():
    """Eels drying in two rows under a strip of roof, smoke-pot under them."""
    s = Shape()
    for x in (-4.6, 4.6):
        for z in (-1, 1):
            log(s, (x, -5, z * 1.9), (x * 0.98, 8.0, z * 0.5), 0.42, 0.34, WOOD, 6, cuts=2)
        s.beam((x, 5.6, -1.4), (x, 5.6, 1.4), 0.4, tone(WOOD), 4)
    for z, y in ((-0.95, 5.9), (0.95, 5.9), (0, 7.8)):
        s.beam((-5.3, y, z), (5.3, y, z), 0.32, tone(WALLS[3]), 5)
    for z in (-0.95, 0.95):
        for x in np.linspace(-3.9, 3.9, 8):
            if rng.uniform() < 0.86:
                eel(s, x + rng.uniform(-0.15, 0.15), 5.85, z, rng.uniform(2.2, 3.2))
    shingles(s, (-5.6, 7.3, 1.9), (5.6, 7.3, 1.9), (5.6, 8.9, 0), (-5.6, 8.9, 0), 2, 6, ROOFS[3])
    shingles(s, (5.6, 7.3, -1.9), (-5.6, 7.3, -1.9), (-5.6, 8.9, 0), (5.6, 8.9, 0), 2, 6, ROOFS[3])
    s.poly([(-5.6, 7.22, 1.9), (5.6, 7.22, 1.9), (5.6, 8.82, 0), (-5.6, 8.82, 0), (5.6, 7.22, -1.9), (-5.6, 7.22, -1.9)], [(3, 2, 1, 0), (2, 3, 5, 4), (0, 1, 2, 3), (4, 5, 3, 2)], shade(WOOD, 0.65))  # boards under them
    s.beam((-5.8, 8.95, 0), (5.8, 8.95, 0), 0.4, shade(WOOD, 0.9), 5)
    lathe(s, (0.6, 0, 0), [(1.0, -1), (1.15, 0.5), (0.95, 1.0), (0.7, 1.0), (0.6, 0.6)], lambda i, k: tone((FOOT, STONE, STONE, FOOT)[i], 0.08), 9)
    s.add(basket(), (-2.6, 0, 1.9), scale=0.8)
    return s


def shed():
    """A lean-to against a house: closed behind, open in front, with a bench where eel traps are woven."""
    s = Shape()
    for x in (-4.6, 4.6):
        post(s, x, 2.6, 7.0, 0.4)
        s.hull([(x + a, y, z) for a in (-0.2, 0.2) for y, z in ((-5, -2.8), (-5, 2.4), (9.3, -2.8), (6.9, 2.4))], tone(shade(WOOD, 0.8)))
    for k in range(7):
        s.box((-3.9 + 1.3 * k, 2.2, -2.8), (1.22, 14.4 + 0.2 * (k % 3), 0.3), board(0.14))
    s.beam((-5.2, 7.0, 2.6), (5.2, 7.0, 2.6), 0.6, tone(WOOD), 4)
    s.hull([(x, y, z) for x in (-5.2, 5.2) for y, z in ((6.95, 3.6), (7.2, 3.6), (9.75, -3.1), (10.0, -3.1))], shade(WOOD, 0.6))
    shingles(s, (-5.4, 7.25, 3.9), (5.4, 7.25, 3.9), (5.4, 10.1, -3.2), (-5.4, 10.1, -3.2), 4, 6, ROOFS[1], 0.22, 0.2)
    for z in (-2.1, -1.15):  # the bench
        s.box((-1.4, 2.4, z), (5.6, 0.24, 0.88), tone(WALLS[3], 0.1))
    for x in (-3.8, 1.0):
        s.box((x, 1.15, -1.6), (0.36, 2.3, 1.6), tone(shade(WOOD, 0.9)))
    s.box((0, -2.6, 0.2), (8.8, 5.2, 5.6), shade(FOOT, 1.15))  # beaten floor on a bed of stone
    trap(s, (-3.4, 3.1, -1.3), 80, 90, 0.9)
    trap(s, (-0.4, 2.55, -1.8), 0, 0, 0.75)
    for x in (-3.2, -1.9, 1.2):
        trap(s, (x, 4.6, -2.3), 0, 6, 0.8)
        s.beam((x, 6.9, -2.35), (x, 7.6, -2.5), 0.1, IRON, 3)
    barrel(s, (3.2, 0, -1.4), 0.95)
    s.box((-1.2, 1.2, 0.6), (1.3, 0.2, 1.1), tone(WALLS[3]), yaw=15).box((-1.2, 0.55, 0.6), (0.9, 1.1, 0.7), shade(WOOD, 0.8), yaw=15)
    for k in range(5):  # cut withies in the corner
        s.beam((3.3 + 0.22 * k, 0, 1.6 - 0.15 * k), (3.8 + 0.12 * k, 5.6 + 0.3 * (k % 3), 0.7 - 0.2 * k), 0.16, tone(WALLS[1], 0.1), 4)
    return s


def stook(s, x, z, r, high, lean=(0, 0)):
    """A sheaf of cut reed taller than a man, tied twice, its heads loose."""
    n, c = 9, WALLS[1]
    ring = [(r, -2.5), (r * 0.96, 0), (r * 0.62, high * 0.5), (r * 0.46, high * 0.7), (r * 0.62, high * 0.86), (r * 0.8, high)]
    pts = [(x + lean[0] * max(y, 0) / high + math.sin(a) * q * (1 + 0.1 * (k % 2)), y + (0.5 * math.sin(k * 2.3) if j == 5 else 0), z + lean[1] * max(y, 0) / high + math.cos(a) * q * (1 + 0.1 * (k % 2)))
           for j, (q, y) in enumerate(ring) for k, a in enumerate(2 * math.pi * i / n for i in range(n))]
    faces, cols, streak = [], [], [tone(c, 0.16) for _ in range(n)]
    for j in range(5):
        for k in range(n):
            a, b = j * n + k, j * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
            cols.append(shade(streak[k], (0.7, 0.92, 1.0, 1.04, 1.12)[j]))
    faces.append(tuple(range(5 * n, 6 * n)))
    cols.append(shade(c, 0.6))
    s.poly(pts, faces, cols)
    for t in (0.42, 0.72):
        q = r * (0.7 if t < 0.5 else 0.5)
        tube(s, [(x + lean[0] * t + math.sin(a) * q, high * t, z + lean[1] * t + math.cos(a) * q) for a in (2 * math.pi * i / 7 for i in range(7))], [0.17] * 7, shade(WOOD, 1.2), 3, side=(0, 1, 0), closed=True)
    return s


def stooks():
    """Reed cut for roofs: sheaves stood together round a pole, and a stack of trimmed bundles beside them."""
    s = Shape()
    log(s, (-1.8, -4, 0), (-1.8, 9.6, 0), 0.32, 0.24, WOOD, 6, cuts=2)
    for k, (r, h) in enumerate(((1.35, 7.4), (1.25, 6.7), (1.3, 7.1), (1.2, 6.4))):
        a = 0.6 + math.pi / 2 * k
        stook(s, -1.8 + math.sin(a) * 1.8, math.cos(a) * 1.8, r, h, (-math.sin(a) * 1.1, -math.cos(a) * 1.1))
    for y, zs in ((0.75, (-1.5, 0, 1.5)), (2.0, (-0.75, 0.75)), (3.25, (0.0,))):
        for z in zs:
            log(s, (1.2 + rng.uniform(-0.2, 0.2), y, z), (6.0 + rng.uniform(-0.3, 0.3), y, z), 0.74, 0.7, tone(WALLS[1], 0.08), 7, cuts=1)
            band(s, (1.2, y, z), (6, y, z), 0.5, 0.78, 0.3, shade(WOOD, 1.1), 7)
    for z in (-2.4, 2.4):
        s.beam((2.0, -3, z), (2.0, 3.0, z), 0.4, tone(WOOD), 4).beam((5.2, -3, z), (5.2, 2.7, z), 0.4, tone(WOOD), 4)
    return s


def hull_yard():
    """A boat turned over for the winter on two trestles, its bottom half tarred, the tar pot and the oars beside it."""
    s = skiff(Shape(), lambda x, y, z: (1.1 * y, 4.1 - 1.1 * z, 1.15 * x), 1.3)
    for x in (-2.8, 2.8):
        s.beam((x, 2.5, -2.5), (x, 2.5, 2.5), 0.5, tone(WOOD), 4)
        for z in (-2.1, 2.1):
            s.beam((x - 0.8, -3, z * 1.1), (x, 2.5, z), 0.36, tone(WOOD), 4).beam((x + 0.8, -3, z * 1.1), (x, 2.5, z), 0.36, tone(WOOD), 4)
    lathe(s, (5.6, 0, 1.0), [(0.7, -1.4), (0.95, 0.9), (0.9, 1.5), (1.0, 1.6), (0.75, 1.6), (0.7, 1.3)], IRON, 9)
    for z in (-3.0, -3.4):
        s.beam((-4.6, -0.6, z), (-3.4, 6.6, z + 0.6), 0.22, tone(WALLS[1]), 5)
        s.box((-3.35, 6.9, z + 0.63), (0.7, 2.0, 0.16), tone(WALLS[1]), roll=-9)
    s.beam((-5.2, 5.0, -2.4), (-2.6, 5.0, -2.4), 0.3, tone(WOOD), 4).beam((-5.2, -3, -2.3), (-5.2, 5.4, -2.3), 0.4, tone(WOOD), 4).beam((-2.6, -3, -2.3), (-2.6, 5.4, -2.3), 0.4, tone(WOOD), 4)
    return s


def between(a, b):
    """The nearest points of two houses' plots, on their sides and front corners but not their fronts."""
    def rim(q):
        w, d = q["wide"] / 2, q["deep"] / 2
        return np.array([q["at"] + turn((s * w, 0, z), q["yaw"])[[0, 2]] for s in (-1, 1) for z in np.linspace(-d, d - 2, 12)])
    p, q = rim(a), rim(b)
    far = np.hypot(*(p[:, None] - q[None]).transpose(2, 0, 1))
    i, j = np.unravel_index(np.argmin(far), far.shape)
    return p[i], q[j]


def yards(v, put, foots, count):
    """Joins the houses: a wall of boats' planks or of standing water between neighbours, open where people pass, and work standing
    against their sides."""
    def fits(p, yaw, w, d, slope, near=0.3, road=0.6):
        pts = np.array([p + turn((x, 0, z), yaw)[[0, 2]] for x in np.linspace(-w / 2, w / 2, 5) for z in np.linspace(-d / 2, d / 2, 3)])
        gap, door = clearance(v, pts)
        if gap.min() < near or door.any() or v.paved(pts).max() > -0.4 or np.hypot(*(pts - v.middle).T).min() < OPEN + 3:
            return None
        if any(np.hypot(*(pts - q).T).min() < r for q, r in v.used) or min(v.road(q) for q in pts) < road:
            return None
        h = [ground(*q) for q in pts]
        return min(h) if max(h) - min(h) < slope else None

    def add(mesh, p, yaw, y, r=0.0, scale=1.0):
        put(mesh, p, yaw, y, scale)
        count[mesh] = count.get(mesh, 0) + 1
        if r:
            v.take(p, r)
    walls, taken = [], []
    pairs = sorted(((np.hypot(*(p - q)), i, j) for i in range(len(v.lots)) for j in range(i) for p, q in [between(v.lots[i], v.lots[j])]), key=lambda e: e[0])
    turn_ = 0
    for far, i, j in pairs:
        if not 5.6 < far < 36:
            continue
        a, b = between(v.lots[i], v.lots[j])
        if any(lines_cross(a, b, *w) for w in walls):
            continue
        d = (b - a) / far
        n = max(1, round(far / PANEL))
        k = (far - 0.7) / n / PANEL
        if not 0.7 < k < 1.3:
            continue
        inward = min(v.hub_points, key=lambda h: np.hypot(*(h - (a + b) / 2))) - (a + b) / 2
        yaw = math.degrees(math.atan2(-d[1], d[0]))
        yaw += 180 if turn((0, 0, 1), yaw)[[0, 2]] @ inward < 0 else 0
        at = [a + d * (0.35 + (e + 0.5) * k * PANEL) for e in range(n)]
        level = [fits(p, yaw, k * PANEL * 0.9, 1.6, 4.2, 0.0) for p in at]
        if all(y is None for y in level):
            continue
        kind = "RW_TIDE" if turn_ % 5 in (1, 3) else "RW_FENCE"
        turn_ += 1
        for e, (p, y) in enumerate(zip(at, level)):
            if y is not None:
                add(kind, p, yaw, max(y, under(p, yaw, (-3, 3), (-0.5, 0.5), 3)[1] - 1.6), 0, round(k, 3))
                taken.append((p, 3.4 * k))
        walls.append((a, b))
    v.used += [(np.array(p), r) for p, r in taken]
    size = dict(RW_SHED=(10.4, 7.0, 9), RW_RACK=(11, 4, 8), RW_STOOKS=(9.5, 5.4, 12), RW_HULL=(11.5, 7, 5))
    order, turn_ = ["RW_SHED", "RW_STOOKS", "RW_RACK", "RW_SHED", "RW_HULL", "RW_STOOKS"], 0
    for q in sorted(v.lots, key=lambda q: np.hypot(*(q["at"] - v.middle))):
        sides = [(e * (q["wide"] / 2), z, 90 * e) for e in (-1, 1) for z in (0, -5, 5)] + [(x, -q["deep"] / 2, 180) for x in (0, 7, -7)]
        for side in (-1, 1, 0):
            for x, z, more in (s_ for s_ in sides if (0 if s_[2] == 180 else np.sign(s_[2])) == side):
                done = False
                for t in range(len(order)):
                    mesh = order[(turn_ + t) % len(order)]
                    w, d, most = size[mesh]
                    if count.get(mesh, 0) >= most:
                        continue
                    out = d / 2 + 0.45
                    off = (x + np.sign(x) * out, z) if more != 180 else (x, z - out)
                    p = q["at"] + turn((off[0], 0, off[1]), q["yaw"])[[0, 2]]
                    if v.paved(p[None])[0] < -24:
                        continue
                    y = fits(p, q["yaw"] + more, w, d, 2.4)
                    if y is not None:
                        top = under(p, q["yaw"] + more, (-w / 2, w / 2), (-d / 2, d / 2), 3)[1]
                        add(mesh, p, q["yaw"] + more, max(y + 0.1, top - 0.9), 0)
                        for e in (-w / 3, 0, w / 3):
                            v.take(p + turn((e, 0, 0), q["yaw"] + more)[[0, 2]], d / 2 + 0.4)
                        turn_ += t + 1
                        done = True
                        break
                if done:
                    break


def lines_cross(a, b, c, d):
    f = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])  # noqa: E731
    return f(a, b, c) * f(a, b, d) < 0 and f(c, d, a) * f(c, d, b) < 0


class Village:
    def __init__(self):
        plan = ROOT / "assets/source/world/continent"
        self.plan = json.loads((plan / "reedwick.json").read_text(encoding="utf-8"))
        self.middle = np.array(self.plan["centre"][0], float)
        self.roads = []
        for r in json.loads((plan / "places.json").read_text(encoding="utf-8"))["roads"].values():
            p = np.array([(a[0] * 16, -a[1] * 16) for a in r["points"]], float)
            if np.hypot(*(p - self.middle).T).min() < 330:
                self.roads.append((p, r["width"] / 2))
        self.used = []
        survey = build_land.Survey()
        self.ways = next(w for n, w in survey.near_ways(self.middle[:1], self.middle[1:]) if n == "Reedwick")
        self.lots = [dict(q, at=np.array(q["at"]), clear=FRONT.get(q["kind"], 17)) for q in self.plan["lots"]]

    def road(self, p):
        """Studs from a point to the nearest road's edge."""
        out = 1e9
        for line, half in self.roads:
            a, d = line[:-1], np.diff(line, axis=0)
            t = np.clip(((p - a) * d).sum(1) / (d * d).sum(1), 0, 1)
            out = min(out, np.hypot(*(a + d * t[:, None] - p).T).min() - half)
        return out

    def paved(self, p):
        """How far inside the planked streets (city_reedwick_streets) each point is; below 0 is outside them."""
        return self.ways.inside(np.asarray(p, float)[..., 0], np.asarray(p, float)[..., 1])

    def lot(self, p, r):
        """Is there room for something this wide, as far as the houses go?"""
        for q in self.lots:
            x, _, z = turn((p[0] - q["at"][0], 0, p[1] - q["at"][1]), -q["yaw"])
            if abs(x) < q["wide"] / 2 + 4 + r and -q["deep"] / 2 - 4 - r < z < q["deep"] / 2 + q["clear"] + r:
                return False
        return True

    def free(self, p, r, road=1.0, middle=OPEN):
        return (self.road(p) > r + road and np.hypot(*(p - self.middle)) > middle + r and self.lot(p, r)
                and all(np.hypot(*(p - q)) > r + d for q, d in self.used))

    def take(self, p, r):
        self.used.append((np.array(p, float), r))

    def hubs(self):
        """The little squares that the houses look on to: where many of their fronts meet."""
        left, out = list(self.lots), []
        while len(left) > 2:
            best = (0, None, [])
            for x in np.arange(self.middle[0] - 230, self.middle[0] + 231, 6):
                for z in np.arange(self.middle[1] - 230, self.middle[1] + 231, 6):
                    got, score = [], 0
                    for q in left:
                        a = math.radians(q["yaw"])
                        dx, dz = x - q["at"][0], z - q["at"][1]
                        far, off = dx * math.sin(a) + dz * math.cos(a), abs(dx * math.cos(a) - dz * math.sin(a))
                        if 16 < far < 90 and off < 6 + 0.02 * far:
                            got.append(q)
                            score += 1 - 0.05 * off
                    if score > best[0]:
                        best = (score, np.array([x, z]), got)
            if best[0] < 2.2:
                break
            out.append(best[1])
            left = [q for q in left if not any(q is g for g in best[2])]
        return sorted(out, key=lambda h: math.atan2(*(h - self.middle)[::-1]))


def under(p, yaw, x, z, n=5):
    """Lowest and highest land under a rectangle turned by yaw; x and z are its limits."""
    got = []
    for a in np.linspace(*x, n):
        for b in np.linspace(*z, n):
            q = turn((a, 0, b), yaw)
            got.append(ground(p[0] + q[0], p[1] + q[2]))
    return min(got), max(got)


def runs(v):
    """The ring as unbroken runs of joints, each an even piece apart. Where a road comes through, a run ends beside it."""
    at = sorted((np.array(w["at"], float) for w in v.plan["waters"]), key=lambda p: math.atan2(*(p - v.middle)[::-1]))
    n = len(at)
    gaps = [k for k in range(n) if np.hypot(*(at[k] - at[k - 1])) > 60]  # a run starts at each of these
    out = []
    for g, start in enumerate(gaps):
        end = gaps[(g + 1) % len(gaps)]
        run = [at[(start + k) % n] for k in range((end - start - 1) % n + 1)]
        ends = []
        for here, there in ((run[0], at[start - 1]), (run[-1], at[end % n])):
            d = (there - here) / np.hypot(*(there - here))
            reach = 0
            while v.road(here + d * (reach + 1)) > 11.5 and reach < 60:  # the end post is 9 deep either way
                reach += 1
            ends.append(here + d * reach)
        line = [ends[0], *run, ends[1]]
        kept = [line[0]]
        for p in line[1:]:
            if np.hypot(*(p - kept[-1])) > 4:
                kept.append(p)
        line = np.array(kept)
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
        count = math.ceil(far[-1] / LONG)
        t = np.linspace(0, far[-1], count + 1)
        out.append(np.column_stack([np.interp(t, far, line[:, 0]), np.interp(t, far, line[:, 1])]))
    return out


def clearance(v, p):
    """Studs from points, any number of them, to the nearest house's plot; and whether each lies on a doorstep. A walk is ground that people
    use, so it may pass before a counter, but never within reach of a door's own steps."""
    p, out, door = np.asarray(p, float), 1e9, False
    for q in v.lots:
        a, d = math.radians(q["yaw"]), p - q["at"]
        x, z = d[..., 0] * math.cos(a) - d[..., 1] * math.sin(a), d[..., 0] * math.sin(a) + d[..., 1] * math.cos(a)
        w, h = q["wide"] / 2, q["deep"] / 2
        out = np.minimum(out, np.hypot(np.maximum(abs(x) - w, 0), np.maximum(abs(z) - h, 0)))
        door = door | ((abs(x) < 11) & (z > 0) & (z < h + 18))
    return out, door


def route(v, a, fixed, b=None):
    """Cheapest way from a little square to b, or without b to the nearest road, over 2-stud cells. It would rather keep off the houses."""
    size, n, lo = 2.0, 261, v.middle - 260
    if not hasattr(v, "grid"):
        g = lo + np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing="ij"), -1) * size
        near, door = clearance(v, g)
        road = np.full((n, n), 1e9)
        for line, half in v.roads:
            for p, q in zip(line, line[1:]):
                d = q - p
                t = np.clip(((g - p) @ d) / (d @ d), 0, 1)
                road = np.minimum(road, np.hypot(*np.moveaxis(p + t[..., None] * d - g, -1, 0)) - half)
        cost = 1 + 14 / np.maximum(near, 1) ** 1.3
        cost[door | (near < SIDE)] = np.inf
        cost[np.hypot(*np.moveaxis(g - v.middle, -1, 0)) < OPEN + 4] = np.inf
        for q, r in fixed:
            cost[np.hypot(*np.moveaxis(g - q, -1, 0)) < r + SIDE + 1] = np.inf
        cost[road < 0] = 1
        v.grid, v.on_road = cost, road < 0
    cost, on_road = v.grid, v.on_road

    def near(p):
        i, j = np.mgrid[:n, :n]
        far = np.hypot(lo[0] + i * size - p[0], lo[1] + j * size - p[1])
        far[np.isinf(cost)] = 1e9
        c = np.unravel_index(np.argmin(far), far.shape)
        return tuple(int(k) for k in c) if far[c] < 26 else None
    start, goal = near(a), None if b is None else near(b)
    if not start or (b is not None and not goal):
        return None
    heap, came, best = [(0, start)], {start: None}, {start: 0}
    while heap:
        far, c = heapq.heappop(heap)
        if far > best[c]:
            continue
        if c == goal or (goal is None and on_road[c]):
            path = []
            while c:
                path.append(lo + np.array(c) * size)
                c = came[c]
            return np.array(path[::-1])
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (c[0] + i, c[1] + j)
            if 0 <= q[0] < n and 0 <= q[1] < n and np.isfinite(cost[q]) and far + math.hypot(i, j) * cost[q] < best.get(q, 1e9):
                best[q], came[q] = far + math.hypot(i, j) * cost[q], c
                heapq.heappush(heap, (best[q], q))
    return None


def walks(v, hubs, fixed):
    """Decks as (point, yaw, height). Every little square is joined to the road, and to the next square where houses leave a way through;
    where a walk meets a road, or decks already laid, it stops."""
    out, laid = [], []
    ways = []
    for h in hubs:
        path, r = route(v, h, fixed), 24
        while path is None and r < 76:  # shut in by its houses: the walk ends at the nearest gap between them
            tries = [route(v, h + r * np.array([math.sin(a), math.cos(a)]), fixed) for a in np.arange(0, 6.28, 0.35)]
            path, r = min((p for p in tries if p is not None), key=len, default=None), r + 8
        ways.append(("road", path))
    starts = [h if p is None else p[0] for h, (_, p) in zip(hubs, ways)]
    for a, b in zip(starts, [*starts[1:], starts[0]]):
        path = route(v, a, fixed, b)
        if path is not None and np.hypot(*np.diff(path, axis=0).T).sum() < 260:
            ways.append(("square", path))
    print("WALKS", [(kind, None if p is None else len(p)) for kind, p in ways])
    for _, path in ways:
        if path is None:
            continue

        def ok(p):
            near, door = clearance(v, p)
            return v.road(p) < 0 or (near > SIDE and not door and all(np.hypot(*(p - q)) > r + SIDE + 1 for q, r in fixed))
        for _ in range(30):  # round its corners off, but never into a house's ground
            for k in range(1, len(path) - 1):
                m = (path[k - 1] + path[k + 1]) / 4 + path[k] / 2
                if ok(m):
                    path[k] = m
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
        at = lambda t: np.array([np.interp(t, far, path[:, 0]), np.interp(t, far, path[:, 1])])  # noqa: E731
        t, part, parts = 7.0, [], []  # the middle of a square is left for its houses' own steps
        while clearance(v, at(t))[0] < 6 and t < 30:
            t += 1
        while t < far[-1]:
            p, d = at(t), at(t + 2) - at(t - 2)
            yaw = face(d)
            if v.road(p) < 4.4 or v.paved(p) > 1.5 or any(np.hypot(*(p - q)) < 6.4 for q in laid):
                parts.append(part)
                part, t = [], t + 2
                continue
            slope = abs(ground(*at(t + 5)) - ground(*p)) / 5
            part.append([p, yaw, under(p, yaw, (-3.3, 3.3), (-3.6, 3.6), 3)[1] + 0.45])
            t += min(WALK + 0.1, max(3.0, 0.95 / max(slope, 0.01)))
        for part in [*parts, part]:
            if len(part) > 2:
                out.append(part)
                laid += [q[0] for q in part]
    for part in out:
        for _ in range(len(part)):  # a deck too far below the next is raised to within a step of it
            for k in range(1, len(part)):
                part[k][2] = max(part[k][2], part[k - 1][2] - STEP)
                part[-k - 1][2] = max(part[-k - 1][2], part[-k][2] - STEP)
        for k in range(1, len(part)):  # never quite level with the one before, or the two would flicker where they cross
            if abs(part[k][2] - part[k - 1][2]) < 0.12:
                part[k][2] = part[k - 1][2] + (0.14 if k % 2 else -0.14)
        for end, way in ((0, -1), (-1, 1)):  # where an end stands high, a few short steps go on down to the grass
            for _ in range(5):
                p, yaw, y = part[end]
                f = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))]) * way
                if y - ground(*(p + f * (WALK / 2 + 0.4))) <= 1.2:
                    break
                part.insert(0 if way < 0 else len(part), [p + f * 2.6, yaw, y - STEP])
    done = []
    for part in out:  # the same where two walks meet
        for b in part:
            for _ in range(4):
                same = [y for q, y in done if np.hypot(*(q - b[0])) < 8 and abs(y - b[2]) < 0.1]
                b[2] = same[0] - 0.12 if same else b[2]
        done += [(q[0], q[2]) for q in part]
    return out


def ford(v, lines):
    """The ring's water where it runs over a road, too shallow to wet a cart's axle. One mesh in the village's own axes."""
    s, base = Shape(), ground(*v.middle)
    for a, b in lines:
        d = b - a
        long = np.hypot(*d)
        d /= long
        n = np.array([-d[1], d[0]])
        nx, nz = max(4, round(long / 3.4)), 6
        pts = []
        for j in range(nz + 1):
            for i in range(nx + 1):
                w = 8.6 + 1.6 * math.sin(i * 0.9)
                p = a + d * long * i / nx + n * (-1 + 2 * j / nz) * w
                edge = j in (0, nz)
                pts.append((p[0] - v.middle[0], ground(*p) - base + (-0.25 if edge else 0.36 + 0.07 * ((i + j) % 2)), p[1] - v.middle[1]))
        faces, c = [], []
        for j in range(nz):
            for i in range(nx):
                q = j * (nx + 1) + i
                f = [(q, q + 1, q + nx + 2), (q, q + nx + 2, q + nx + 1)]
                up = np.cross(np.array(pts[f[0][1]]) - pts[f[0][0]], np.array(pts[f[0][2]]) - pts[f[0][0]])[1] > 0
                faces += f if up else [g[::-1] for g in f]
                c += [tone(WATER[1 if j in (0, nz - 1) or math.sin(i * 0.8 + j * 1.3) > 0.55 else 0], 0.07) for _ in range(2)]
        s.poly(pts, faces, c)
    return s


def green(v):
    """The arrival place: old flagstones laid in rings round a grate with light under it, and a black rill that runs from there to the Heron."""
    s, base = Shape(), ground(*v.middle)
    way = v.plan["landmark"][0]["at"] - v.middle
    start = math.atan2(way[0], way[1])

    def lay(points, up, color):
        h = [ground(v.middle[0] + x, v.middle[1] + z) - base for x, z in points]
        n = len(points)
        s.poly([(x, g + y, z) for y in (-0.4, up) for (x, z), g in zip(points, h)], [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], [color] + [shade(color, 0.9)] * n)
    at = lambda a, r: (math.sin(start + a) * r, math.cos(start + a) * r)  # noqa: E731
    cut = 0.07  # half the rill's width
    for ring, (r0, r1, n) in enumerate(((3.5, 7.6, 9), (7.8, 12.6, 14), (12.8, 17.4, 19), (17.6, 22.6, 24), (22.8, 27.4, 29), (27.6, 32.0, 34))):
        edge = np.linspace(0, 1, n + 1) + np.r_[0, rng.uniform(-0.18, 0.18, n - 1) / n, 0]  # no two flags alike
        for a, b in zip(edge, edge[1:]):
            a, b, near = (*(cut * 9 / r0 ** 0.6 / 3 + (2 * math.pi - 2 * cut * 9 / r0 ** 0.6 / 3) * q for q in (a, b)), rng.uniform(0.05, 0.14))
            lay([at(a + near / r0, r0), at(a + near / r1, r1), at((a + b) / 2, r1 + 0.05), at(b - near / r1, r1), at(b - near / r0, r0)], 0.16 + rng.uniform(0, 0.09), tone((STONE, STONE, WALLS[2], STONE, WALLS[0])[int(rng.integers(5))], 0.14))
    for r0, r1 in ((3.4, 11), (11, 21), (21, 32)):
        w = 0.8
        lay([at(-w / r0, r0), at(-w / r1, r1), at(0, r1 * 1.01), at(w / r1, r1), at(w / r0, r0)], 0.06, WATER[int(r0 > 11)])
    for k in range(30):  # kerb
        a, b = (0.045 + (2 * math.pi - 0.09) * (k + e) / 30 for e in (0.012, 0.988))
        lay([at(a, 32.3), at(a, 33.6), at(b, 33.6), at(b, 32.3)], 0.24 + rng.uniform(0, 0.08), tone(shade(STONE, 0.85), 0.12))
    y = ground(*v.middle) - base
    lathe(s, (0, y, 0), [(3.45, 0.1), (3.3, 0.42), (2.75, 0.42), (2.75, 0.1)], IRON, 16)
    for q in (-1.8, -0.9, 0, 0.9, 1.8):
        h = math.sqrt(2.8 ** 2 - q * q)
        s.box((q, y + 0.31, 0), (0.28, 0.16, 2 * h), IRON).box((0, y + 0.31, q), (2 * h, 0.14, 0.28), IRON)
    return s


# ---------------------------------------------------------------- where things meet the ground
class Ground:
    """Loose stones, tufts, flowers and banked soil, all in the village's own axes and laid on the real land."""

    def __init__(self, v):
        self.v, self.base, self.r = v, ground(*v.middle), np.random.default_rng(29)
        self.stones, self.green, self.count = Shape(), Shape(), {}

    def y(self, p):
        return ground(p[0], p[1]) - self.base

    def clear(self, p):
        """Not on a plot, a doorstep or the market's paving; the houses see to their own ground."""
        return self.v.lot(p, 0.6) and np.hypot(*(np.array(p) - self.v.middle)) > 34.5 and self.v.paved(p) < -0.9

    def stone(self, p, size):
        """Flat, uneven, set into the earth and lying as the ground lies."""
        if not self.clear(p):
            return
        n, turned, long = 5, self.r.uniform(0, 6.28), self.r.uniform(1.1, 1.7)
        ring = []
        for k in range(n):
            a, q = turned + 2 * math.pi * (k + self.r.uniform(-0.22, 0.22)) / n, size * self.r.uniform(0.82, 1.1)
            ring.append(np.array((math.sin(a) * q * long, math.cos(a) * q)) @ np.array(((math.cos(turned), -math.sin(turned)), (math.sin(turned), math.cos(turned)))))
        m = self.v.middle
        up, c = self.r.uniform(0.1, 0.2), tone((STONE, STONE, WALLS[0], WALLS[2])[int(self.r.integers(4))], 0.12)
        pts = [(p[0] + x * e - m[0], self.y(p + np.array((x, z)) * e) + h, p[1] + z * e - m[1]) for e, h in ((1, -0.12), (0.84, up)) for x, z in ring]
        self.stones.poly(pts, [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], [c] + [shade(c, 0.86)] * n)

    def tuft(self, p, high=1.6, blades=4):
        if not self.clear(p) or self.v.road(p) < 1.2:
            return
        x, y, z = p[0] - self.v.middle[0], self.y(p) - 0.15, p[1] - self.v.middle[1]
        for k in range(blades):
            a, h = self.r.uniform(0, 6.28), high * self.r.uniform(0.6, 1.15)
            d, e = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
            w, c = 0.17 * high ** 0.5, tone(LEAF[k % 3], 0.1)
            o = np.array((x, z)) + d * 0.3
            base = [(o[0] + q[0], y, o[1] + q[1]) for q in (e * w, -e * w)]
            self.green.poly([*base, (o[0] + d[0] * h * 0.55, y + h, o[1] + d[1] * h * 0.55)], [(0, 1, 2), (1, 0, 2)], [c, shade(c, 1.12)])  # a flat blade seen from both sides

    def flowers(self, p, color, n=4):
        """Seed heads of marsh grass: small and dull."""
        if not self.clear(p) or self.v.road(p) < 1.4:
            return
        for k in range(n):
            q = p + self.r.uniform(-0.9, 0.9, 2)
            x, y, z, h = q[0] - self.v.middle[0], self.y(q), q[1] - self.v.middle[1], self.r.uniform(0.5, 1.1)
            self.green.poly([(x - 0.07, y, z), (x + 0.07, y, z), (x, y, z + 0.1), (x, y + h, z)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], LEAF[2])
            ring = [(x + math.sin(a) * 0.13, y + h - 0.05, z + math.cos(a) * 0.13) for a in (2 * math.pi * j / 5 + k for j in range(5))]
            self.green.poly([*ring, (x, y + h - 0.12, z), (x, y + h + 0.75, z)], [(j, (j + 1) % 5, 6) for j in range(5)], [tone(color, 0.08), tone(color, 0.08), shade(color, 0.85), shade(color, 1.1), color])
        self.tuft(p, 1.2, 3)

    def bank(self, line, out, wide=3.4, high=1.5):
        """Soil and moss heaped against a wall. line runs along its foot, out is the way it slopes at each point."""
        m, rows = self.v.middle, []
        for p, d in zip(line, out):
            w = wide * self.r.uniform(0.7, 1.25)
            rows.append([p, p + d * w * 0.45, p + d * w])
        for a, b in zip(rows, rows[1:]):
            if min(self.v.road(q) for q in (*a, *b)) < 0.3 or not all(self.clear(q) for q in (a[2], b[2])):
                continue
            pts = [(q[0] - m[0], self.y(q) + h, q[1] - m[1]) for row in (a, b) for q, h in zip(row, (high, high * 0.62, -0.2))]
            c = [tone(k, 0.08) for k in (LEAF[2], LEAF[0], LEAF[2], shade(LEAF[2], 0.85))]
            f = [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)]
            up = np.cross(np.array(pts[1]) - pts[0], np.array(pts[4]) - pts[0])[1] > 0
            self.green.poly(pts, f if up else [g[::-1] for g in f], c)

    def round(self, p, r, tufts, stones=0, flowers=0, high=1.6):
        """Dresses the foot of something round."""
        for n, act in ((tufts, lambda q: self.tuft(q, high * self.r.uniform(0.7, 1.3))), (stones, lambda q: self.stone(q, self.r.uniform(0.5, 1.0))),
                       (flowers, lambda q: self.flowers(q, WALLS[1]))):
            for k in range(n):
                a, q = self.r.uniform(0, 6.28), r + self.r.uniform(0.2, 1.6)
                act(np.array(p) + np.array((math.sin(a), math.cos(a))) * q)


def dress(v, pieces, foots, ends, spot, front):
    """Everything on the ground, once all that stands is known."""
    g = Ground(v)
    for m, yaw in pieces:  # the ring, inside and out
        for side in (-1, 1):
            xs = np.linspace(-LONG / 2, LONG / 2, 5)
            line = [np.array(m) + turn((x, 0, side * 9.0), yaw)[[0, 2]] for x in xs]
            way = turn((0, 0, side), yaw)[[0, 2]]
            g.bank(line, [way] * 5, 3.8, 1.7)
            for x in g.r.uniform(-LONG / 2, LONG / 2, 2):
                q = np.array(m) + turn((x, 0, side * g.r.uniform(10.4, 14)), yaw)[[0, 2]]
                if v.road(q) > 0:
                    g.tuft(q, g.r.uniform(1.4, 3.2))
            q = np.array(m) + turn((g.r.uniform(-18, 18), 0, side * 12.6), yaw)[[0, 2]]
            if v.road(q) > 0 and g.r.uniform() < 0.35:
                g.flowers(q, WALLS[1], 4)
                g.stone(q + g.r.uniform(-2, 2, 2), g.r.uniform(0.8, 1.7))
    ring = np.linspace(0.62, 2 * math.pi - 0.62, 26) + math.atan2(*front)  # the Heron's room, but for its door
    way = [np.array((math.sin(a), math.cos(a))) for a in ring]
    g.bank([spot + d * 16.9 for d in way], way, 3.6, 1.0)
    g.round(spot, 19.4, 26, 6, 12, 2.0)
    side = np.array((front[1], -front[0]))
    for k in range(34):  # stepping stones from its door to the green
        g.stone(spot + front * (19 + 1.05 * k) + side * g.r.normal(0, 1.6 + 0.05 * k), g.r.uniform(0.7, 1.5))
    for p, r, tufts, stones, _ in foots:
        g.round(p, r, tufts // 2, stones)
    for p, way in ends:  # where a walk comes down to the ground
        for k in range(9):
            g.stone(p + way * (4.4 + 0.9 * k) + np.array((way[1], -way[0])) * g.r.uniform(-3, 3), g.r.uniform(0.6, 1.25))
        for s_ in (-1, 1):
            g.tuft(p + way * 3.4 + np.array((way[1], -way[0])) * s_ * 4.4, 2.2)
    return g


# ---------------------------------------------------------------- the set
def main():
    kit, v = Set("city_reedwick_works"), Village()
    put = lambda mesh, p, yaw, y, scale=1.0: kit.place(mesh, p[0], p[1], yaw, y=y, scale=scale)  # noqa: E731
    count = {}

    kit.mesh("RW_LANTERN", lantern(), solid=False, anim="Sway")
    kit.mesh("RW_LANTERN_GLOW", lantern_light(), solid=False, anim="Sway", effect="Lamp")
    kit.mesh("RW_RING_GLOW", ring_light(), solid=False)
    for name, make in (("RW_RING_POST", ring_post), ("RW_RING_PILES", ring_piles), ("RW_RING_END", ring_end), ("RW_LINE_POST", line_post)):
        kit.mesh(name, make(), smooth=40)
        if name in ("RW_RING_POST", "RW_RING_PILES"):
            kit.fit(name, "RW_RING_GLOW")
        if name in HOOK:
            for part in ("RW_LANTERN", "RW_LANTERN_GLOW"):
                kit.fit(name, part, HOOK[name], scale=0.8 if name == "RW_LINE_POST" else 1.0)
    for name, make in (("RW_WATER_TALL", sheet_tall), ("RW_WATER_LOW", sheet_low), ("RW_WATER_SPLIT", sheet_split)):
        kit.mesh(name, make(), effect="Water", smooth=30)
        for side in (-1, 1):  # rings widen in the trough, and nothing has fallen there
            water.rings(kit, name, (side * 9.5, 2.12, side * 4.0), 0.2, 2.1, 2, 4.6)
        water.carried(kit, name)
    # Between the two split sheets the taller one runs down its own edge, without a sound and without growing less.
    water.fall(kit, "RW_SPILL", (-1.4, 21.6, 0), 90, 1.1, 0, 19.5, 0.95, piece="TONGUE", land=0)
    water.rings(kit, "RW_SPILL", (-0.5, 2.14, 0), 0.3, 2.4, 2, 1.7)
    water.mesh(kit, "RW_SPILL", smooth=70, effect="Fall")
    kit.fit("RW_WATER_SPLIT", "RW_SPILL")

    pieces, talls, foots = [], [], []
    # The ring. Its pieces run so that +Z is outwards; each stands level, on the highest ground under it.
    ends, k = [], 0
    for joints in runs(v):
        d = joints[1] - joints[0]
        if np.array([-d[1], d[0]]) @ (joints[0] - v.middle) < 0:
            joints = joints[::-1]
        ends += [joints[0], joints[-1]]
        for a, b in zip(joints, joints[1:]):
            d, m = b - a, (a + b) / 2
            yaw = math.degrees(math.atan2(-d[1], d[0]))
            _, top = under(m, yaw, (-LONG / 2, LONG / 2), (-8, 8))
            m = a + d / np.hypot(*d) * LONG / 2  # its post stands on the joint, whatever the spacing
            put("RW_RING_POST" if k % 2 == 0 else "RW_RING_PILES", m, yaw, top - 0.6)
            put(("RW_WATER_TALL", "RW_WATER_LOW", "RW_WATER_SPLIT", "RW_WATER_LOW")[k % 4], m, yaw, top - 0.6)
            v.take(m, 15)
            pieces.append((m, yaw))
            if k % 4 == 0:
                talls.append((m, yaw, top - 0.6))
            k += 1
        last = joints[-1]
        put("RW_RING_END", last, yaw, max(under(last, yaw, (-2, 2), (-8, 8))[1] - 0.6, top - 1.2))
        v.take(last, 10)
    count["ring"] = k

    # The roads through it, and the one with a gate.
    g = v.plan["gates"][0]
    gate = np.array(g["at"], float)
    ways = []
    for e in ends:
        other = min((q for q in ends if q is not e), key=lambda q: np.hypot(*(q - e)))
        if not any(other is w[0] for w in ways):
            ways.append((e, other))
    track, _ = min(v.roads, key=lambda r: np.hypot(*(r[0] - gate).T).min())
    i = int(np.clip(np.argmin(np.hypot(*(track - gate).T)), 2, len(track) - 3))
    d = track[i + 2] - track[i - 2]
    d = d / np.hypot(*d)
    d = d if d @ (track[i] - v.middle) > 0 else -d  # outwards
    a, b = min(ways, key=lambda w: np.hypot(*((w[0] + w[1]) / 2 - gate)))
    t = ((a - track[i]) @ d + (b - track[i]) @ d) / 2
    cross, side = track[i] + d * t, np.array([d[1], -d[0]])  # where the ring's line meets the middle of the road
    kit.mesh("RW_GATE_POST", gate_post(), smooth=37)
    kit.mesh("RW_GATE_BEAM", gate_beam())
    way = [cross + d * 17.5 + side * s_ * 27 for s_ in (-1, 1)]
    high = ground(*(cross + d * 17.5))
    for s_, p in zip((-1, 1), way):
        low, _ = under(p, 0, (-5, 5), (-5, 5), 3)
        put("RW_GATE_POST", p, face(-side * s_), max(low, high - 3))
        v.take(p, 8)
        foots.append((p, 5.9, 12, 3, 4))
    level = np.mean([max(under(p, 0, (-5, 5), (-5, 5), 3)[0], high - 3) for p in way])
    shallow, m, base = ford(v, ways), cross + d * 17.5 - v.middle, ground(*v.middle)
    shallow.add(gate_water(), (m[0], level + 0.4 - base, m[1]), face(d))
    put("RW_GATE_BEAM", cross + d * 17.5, face(d), level + 30.7)
    kit.mesh("RW_FORD", shallow, solid=False, effect="Water")
    put("RW_FORD", v.middle, 0, base)
    rows = []
    for n_, u in enumerate(np.arange(-13, 22, 4.4)):
        p = cross + d * u
        rows.append([p, under(p, face(d), (-13, 13), (-2.4, 2.4))[1] + 0.3])
    for _ in range(len(rows)):
        for n_ in range(1, len(rows)):
            rows[n_][1] = max(rows[n_][1], rows[n_ - 1][1] - STEP)
            rows[-n_ - 1][1] = max(rows[-n_ - 1][1], rows[-n_][1] - STEP)
    kit.mesh("RW_BRIDGE", bridge_row())
    kit.mesh("RW_BRIDGE_GLOW", bridge_light(), solid=False)
    kit.fit("RW_BRIDGE", "RW_BRIDGE_GLOW")
    for n_ in range(1, len(rows)):
        if abs(rows[n_][1] - rows[n_ - 1][1]) < 0.28:
            rows[n_][1] = rows[n_ - 1][1] - 0.3 * (1 if rows[n_ - 1][1] - 0.3 > under(rows[n_][0], face(d), (-13, 13), (-2, 2))[1] + 0.1 else -1)
    rows[-1][1] = min(rows[-1][1], under(rows[-1][0] + d * 2.4, face(d), (-13, 13), (-0.2, 0.2))[0] + 1.1)  # down to the road outside
    for n_, (p, y) in enumerate(rows):
        put("RW_BRIDGE", p + side * (1.6 if n_ % 2 else -1.6), face(d), y)

    # The Heron lantern.
    lm = v.plan["landmark"][0]
    spot, y = np.array(lm["at"], float), lm["high"] + 0.1
    kit.mesh("RW_HERON_FLOOR", room_floor())
    kit.mesh("RW_HERON_WALL", room_wall())
    kit.mesh("RW_HERON_WINDOW", room_pane_wall())
    kit.mesh("RW_HERON_PANE", room_pane(), effect="Water")
    kit.fit("RW_HERON_WINDOW", "RW_HERON_PANE")
    kit.mesh("RW_HERON_POST", room_post(), smooth=40)
    kit.mesh("RW_HERON_LINTEL", room_lintel())
    kit.mesh("RW_HERON_ROOF", room_roof())
    kit.mesh("RW_HERON_WATER", tower_water(), solid=False, effect="Water", smooth=30)
    kit.mesh("RW_HERON_TOWER", tower(), solid=False, smooth=40)
    kit.mesh("RW_HERON_SEAM_GLOW", tower_seams(), solid=False)
    kit.mesh("RW_HERON_CORE_GLOW", tower_core().add(room_light()), solid=False, effect="Lamp", emit=(0, 13, 0))  # the lamp is for the room; the lantern house shines by itself
    kit.mesh("RW_HERON_ROOM", room_goods())
    for mesh in ("FLOOR", "LINTEL", "ROOF", "WATER", "TOWER", "SEAM_GLOW", "CORE_GLOW", "ROOM"):
        put(f"RW_HERON_{mesh}", spot, lm["yaw"], y)
    for n_ in range(8):
        put("RW_HERON_POST", spot, lm["yaw"] + 45 * n_ + 22.5, y)
        if n_:
            put("RW_HERON_WINDOW" if n_ in (1, 3, 5, 7) else "RW_HERON_WALL", spot, lm["yaw"] + 45 * n_, y)
    p = turn(boom(21.3) - (0, 4.2, 0), lm["yaw"])
    for part in ("RW_LANTERN", "RW_LANTERN_GLOW"):
        kit.place(part, spot[0] + p[0], spot[1] + p[2], lm["yaw"], y=y + p[1], scale=1.9)
    v.take(spot, 22)
    front = turn((0, 0, 1), lm["yaw"])[[0, 2]]
    for far in (24, 32, 40):  # the way up to its door
        v.take(spot + front * far, 7)

    # The wave that stopped beside the street: the first piece of road with room for it, not too near the green.
    best = None
    for track, half in v.roads:
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(track, axis=0).T))]
        for t_ in np.arange(30, far[-1] - 30, 3):
            p = np.array([np.interp(t_, far, track[:, 0]), np.interp(t_, far, track[:, 1])])
            d = np.array([np.interp(t_ + 20, far, track[:, 0]) - np.interp(t_ - 20, far, track[:, 0]), np.interp(t_ + 20, far, track[:, 1]) - np.interp(t_ - 20, far, track[:, 1])])
            d /= max(np.hypot(*d), 1e-6)
            for s_ in (-1, 1):
                n_ = np.array([-d[1], d[0]]) * s_
                m = p + n_ * (half + 15.8)
                out = np.hypot(*(m - v.middle))
                if not 66 < out < 200:
                    continue
                yaw = face(-n_)
                pts = np.array([m + turn((x, 0, z), yaw)[[0, 2]] for x in np.linspace(-26, 26, 9) for z in np.linspace(-15.5, 13.6, 6)])
                gap, door = clearance(v, pts)
                low, high = under(m, yaw, (-24, 24), (-14, 12))
                if door.any() or gap.min() < 1.0 or v.paved(pts[np.arange(len(pts)) % 6 < 5]).max() > 3 or min(v.road(q) for q in pts) < 0.6 or any(np.hypot(*(pts - q).T).min() < r for q, r in v.used):
                    continue
                score = out + 9 * (high - low)
                if best is None or score < best[0]:
                    best = score, m, yaw, low, high
    print("WAVE", best, flush=True)
    wave_spots = []
    if best:
        _, m, yaw, low, high = best
        y = low * 0.35 + high * 0.65
        kit.mesh("RW_WAVE", wave(), solid=False, effect="Water", smooth=48)
        kit.mesh("RW_WAVE_FRAME", wave_frame(), smooth=32)
        kit.mesh("RW_WAVE_GLOW", wave_light(), solid=False, effect="Lamp")
        for x, wide_, phase in ((-3.4, 1.0, 0.1), (1.4, 1.5, 0.55), (8.2, 0.9, 0.8)):
            z_, y_ = wave_at(BACK[-1], x)
            q = m + turn((x, 0, z_ + 0.1), yaw)[[0, 2]]
            water.fall(kit, "RW_WAVE_FALL", (x, y_ - 0.2, z_ - 0.15), 0, 0.3, 0, y_ - 0.35 - (ground(*q) - y), wide_, piece="ROPE", land=1.1 * wide_, phase=phase)
            water.rings(kit, "RW_WAVE_FALL", (x, ground(*q) - y + 0.3, z_), 0.6, 2.0, 2, 2.4)
        water.mesh(kit, "RW_WAVE_FALL", smooth=70, effect="Fall")
        for mesh in ("RW_WAVE", "RW_WAVE_FRAME", "RW_WAVE_GLOW", "RW_WAVE_FALL"):
            put(mesh, m, yaw, y)
        wave_spots = [(m + turn((x, 0, z), yaw)[[0, 2]], 8.6) for x in (-18, -6, 6, 18) for z in (-7, 5)]
        v.used += wave_spots
        v.wave = m, yaw

    # The market green: rafts that float round the open middle, each with something on it.
    kit.mesh("RW_GREEN", green(v), solid=False)
    put("RW_GREEN", v.middle, 0, ground(*v.middle))
    kit.mesh("RW_SPRING_GLOW", spring_light(), solid=False, effect="Lamp")
    put("RW_SPRING_GLOW", v.middle, 0, ground(*v.middle))
    kit.mesh("RW_HUNG_POOL", hung_pool(), solid=False, effect="Water", smooth=60)
    put("RW_HUNG_POOL", v.middle, 0, ground(*v.middle) + POOL_UP)
    kit.mesh("RW_ANCHOR", anchor(), smooth=35)
    chains, free_ = Shape(), []
    for deg in range(0, 360, 4):  # where the chains come down: at the edge of the green, off the streets and the way to the Heron
        d = np.array([math.sin(math.radians(deg)), math.cos(math.radians(deg))])
        p = v.middle + d * 36.2
        corners = np.array([p + turn((x, 0, z), deg)[[0, 2]] for x in (-2.5, 2.5) for z in (-2.5, 2.5)])
        if v.road(p) > 3.4 and v.paved(corners).max() < 0.4 and all(np.hypot(*(p - q)) > r + 2.6 for q, r in v.used):
            free_.append(deg)
    picked = []
    for deg in sorted(free_, key=lambda e: min(abs((e - 90 * k + 180) % 360 - 180) for k in range(4))):
        if all(abs((deg - e + 180) % 360 - 180) > 38 for e in picked) and len(picked) < 5:
            picked.append(deg)
    for deg in picked:
        a = math.radians(deg)
        d = np.array([math.sin(a), math.cos(a)])
        p, r = v.middle + d * 36.2, pool_edge(a) * 0.97
        y = under(p, deg + 180, (-2.3, 2.3), (-2.3, 2.3), 3)[0]
        put("RW_ANCHOR", p, deg + 180, y)
        v.take(p, 2.8)
        chain(chains, (d[0] * r, POOL_UP - 0.4, d[1] * r), (d[0] * 35.7, y + 5.2 - ground(*v.middle), d[1] * 35.7), 1.15, 1.1)
        lathe(chains, (d[0] * r, POOL_UP - 0.4, d[1] * r), [(0.05, -1.3), (1.1, -0.6), (1.25, 0.4), (0.7, 1.1), (0.05, 1.3)], IRON, 9)
    count["anchors"] = picked
    kit.mesh("RW_POOL_CHAINS", chains, solid=False)
    put("RW_POOL_CHAINS", v.middle, 0, ground(*v.middle))
    for x, z, wide_, land in ((0, 0, 1.5, 1.7), (0.9, -0.7, 0.8, 0), (-0.8, 0.5, 0.7, 0)):  # it gives back a little, straight down into the grate
        water.fall(kit, "RW_POUR", (x, POOL_UP - BELLY + 0.1, z), 40 * wide_, 0.25, 0, POOL_UP - BELLY - 0.4, wide_, piece="ROPE", land=land, phase=wide_ % 1)
    water.rings(kit, "RW_POUR", (0, 0.45, 0), 2.6, 9.5, 3, 3.2)
    water.mesh(kit, "RW_POUR", smooth=70, effect="Fall")
    put("RW_POUR", v.middle, 0, ground(*v.middle))
    kit.mesh("RW_PAD_WATER", pad_water(), solid=False, effect="Water")
    kit.mesh("RW_PAD", pad())
    kit.mesh("RW_PAD_GLOW", pad_light(), solid=False)
    for part in ("RW_PAD_WATER", "RW_PAD_GLOW"):
        kit.fit("RW_PAD", part)
    kit.mesh("RW_STALL", stall())
    kit.mesh("RW_STALL_ROOF", stall_roof(), solid=False)
    kit.fit("RW_STALL", "RW_STALL_ROOF")
    kit.mesh("RW_GOOD_PEAT", basket(), solid=False)
    for n_ in range(4):
        kit.show("RW_STALL", f"COUNTER_{n_ + 1}", ((-4.7, -2.7, 2.8, 4.8)[n_], 3.44, 4.1), (1.8, 2.6, 1.9), "RW_GOOD_PEAT")
    kit.mesh("RW_MIRROR", mirror())
    kit.mesh("RW_MIRROR_WATER", mirror_water(), solid=False, effect="Water")
    kit.fit("RW_MIRROR", "RW_MIRROR_WATER")
    kit.mesh("RW_HELD_FRAME", held_frame(), smooth=40)
    kit.mesh("RW_HELD_WATER", held_water(), solid=False, effect="Water", smooth=30)
    kit.mesh("RW_HELD_BOAT", held_boat(), solid=False)
    for part in ("RW_HELD_WATER", "RW_HELD_BOAT"):
        kit.fit("RW_HELD_FRAME", part)
    kit.mesh("RW_MENDING", mending())
    kit.mesh("RW_NETS", nets(), smooth=40)
    kit.mesh("RW_NETS_MESH", net_mesh(), solid=False)
    kit.fit("RW_NETS", "RW_NETS_MESH")
    kit.mesh("RW_MOORED_BOAT", moored(), solid=False)
    onto = ("RW_STALL", "RW_MIRROR", "RW_MENDING", "RW_STALL", "RW_HELD_FRAME", "RW_STALL")
    fixed, made = [(spot, 20)] + [(spot + front * f, 6) for f in (24, 32, 40)] + wave_spots, 0
    for deg in range(0, 360, 2):
        a = math.radians(deg) + math.atan2(*(spot - v.middle)) + 0.42
        p = v.middle + np.array([math.sin(a), math.cos(a)]) * 50
        if v.free(p, 13.2, 0.5):
            y = under(p, 0, (-9, 9), (-9, 9))[1]
            put("RW_PAD", p, face(v.middle - p), y)
            what = onto[made % len(onto)]
            put(what, p, face(v.middle - p), y + 1.98)
            foots.append((p, 13, 11, 5, 4))
            v.take(p, 13.6)
            fixed.append((p, 13.2))
            made += 1
    count["pads"] = made

    # A boat on the ring, on its outer face beside the gate, for those who arrive.
    m, yaw, y_ = min(talls, key=lambda q: np.hypot(*(q[0] - gate)))
    p = m + turn((3, 0, 0.75), yaw)[[0, 2]]
    put("RW_MOORED_BOAT", p, yaw, y_ + 12.6)

    # Boardwalks.
    kit.mesh("RW_DECK", deck())
    kit.mesh("RW_DECK_GLOW", deck_light(), solid=False)
    hubs, n_ = v.hubs(), 0
    boards = walks(v, hubs, fixed)
    for part in boards:
        for p, yaw, y in part:
            put("RW_DECK", p, yaw, y)
            if n_ % 4 == 0:
                put("RW_DECK_GLOW", p, yaw, y)
            v.take(p, 3.9)
            n_ += 1
    count["decks"] = n_

    # The yards.
    for name, make in (("RW_FENCE", fence), ("RW_TIDE", tide), ("RW_RACK", rack), ("RW_SHED", shed), ("RW_STOOKS", stooks), ("RW_HULL", hull_yard)):
        kit.mesh(name, make(), smooth=None if name == "RW_FENCE" else 40)
    kit.mesh("RW_TIDE_WATER", tide_water(), effect="Water", smooth=30)
    kit.fit("RW_TIDE", "RW_TIDE_WATER")
    v.hub_points = hubs
    yards(v, put, foots, count)

    # Lamps, seats and lines along the roads and walks.
    kit.mesh("RW_LAMP", lamp(), smooth=40)
    kit.mesh("RW_LAMP_GLOW", lamp_light(), solid=False, effect="Lamp", emit=(0, 3.6, 0))
    kit.fit("RW_LAMP", "RW_LAMP_GLOW")
    kit.mesh("RW_BENCH", bench())
    kit.mesh("RW_LINE", line(), solid=False)
    kit.mesh("RW_LINE_GLOW", line_light(), solid=False)
    kit.fit("RW_LINE", "RW_LINE_GLOW")
    kit.mesh("RW_REEDS", reeds(), solid=False, anim="Foliage")
    kit.mesh("RW_PEAT_CUT", peat_cut())

    def stand(mesh, p, r, yaw, slope=1.6, road=1.0, y=0.0):
        low, high = under(p, yaw, (-r, r), (-r, r), 3)
        if high - low > slope or not v.free(p, r, road) or v.paved(p) > -min(r, 6.0) * 0.8:
            return False
        v.take(p, r)
        put(mesh, p, yaw, low + y)
        if mesh != "RW_REEDS":
            foots.append((p, {"RW_PEAT_CUT": 7.4, "RW_NETS": 6}.get(mesh, 1.6), 5, 2, int(mesh != "RW_BENCH")))
        count[mesh] = count.get(mesh, 0) + 1
        return True

    within = 262  # lamps and planting stop at the ring
    for track, half in v.roads:
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(track, axis=0).T))]
        at = lambda t: np.array([np.interp(t, far, track[:, 0]), np.interp(t, far, track[:, 1])])  # noqa: E731
        since = {-1: -99, 1: -99}
        last = None
        for t in np.arange(0, far[-1], 2):
            p = at(t)
            out = np.hypot(*(p - v.middle))
            if not 64 < out < within - 34:
                continue
            d = at(t + 3) - at(t - 3)
            d /= np.hypot(*d)
            n = np.array([-d[1], d[0]])
            if (last is None or abs(t - last) > 74) and out > 76:  # an overhead line needs both its posts
                pair = [p + n * s_ * SPAN / 2 for s_ in (-1, 1)]
                if all(v.free(q, 2.2, 0.6) for q in pair):
                    ys = [under(q, 0, (-2, 2), (-2, 2), 3)[0] for q in pair]
                    if abs(ys[0] - ys[1]) < 2:
                        for q, s_ in zip(pair, (-1, 1)):
                            put("RW_LINE_POST", q, face(-n * s_), ys[0] * 0.5 + ys[1] * 0.5 - 0.1)
                            v.take(q, 2.6)
                            foots.append((q, 2.2, 5, 2, 1))
                        put("RW_LINE", p, face(d), sum(ys) / 2 + HOOK["RW_LINE_POST"][1] - 0.2)
                        last, since[-1], since[1] = t, t, t
                        count["lines"] = count.get("lines", 0) + 1
                        continue
            for s_ in (-1, 1):
                if t - since[s_] > 56 and stand("RW_LAMP", p + n * s_ * (half + 4.4), 3.2, face(-n * s_)):
                    since[s_] = t
                elif 18 < t - since[s_] < 24 and count.get("RW_BENCH", 0) < 7:
                    stand("RW_BENCH", p + n * s_ * (half + 5), 4, face(-n * s_)) and since.__setitem__(s_, since[s_] + 7)
    for p, yaw in line_spots(v, 12):  # the nets hang where a road goes by
        if stand("RW_NETS", p, 9.5, yaw, 2.4, 1.5):
            break
    k = 0
    for part in boards:
        for n_, (p, yaw, y) in enumerate(part):
            k += 1
            if k % 6 == 2:
                for s_ in ((1, -1) if (k // 6) % 2 else (-1, 1)):
                    q = p + turn((s_ * 7.3, 0, 0), yaw)[[0, 2]]
                    if stand("RW_LAMP", q, 3.2, yaw - 90 * s_, 4.0, y=0.4):
                        break
    for h in hubs:  # a lamp in each little square, where there is room for one
        best = min((h + r * np.array([math.sin(a), math.cos(a)]) for r in (0, 5, 10, 15, 20, 26) for a in np.arange(0, 6.28, 0.6)), key=lambda q: (not v.free(q, 3.3), np.hypot(*(q - h))))
        stand("RW_LAMP", best, 3.2, face(v.middle - best), 3.0)

    # Reeds and peat cuttings: thick at the foot of the ring, thinner inwards, and never in a doorway.
    tries = np.random.default_rng(11)
    for _ in range(4000):
        a, r = tries.uniform(0, 2 * math.pi), 278 * math.sqrt(tries.uniform(0.04, 1))
        p = v.middle + np.array([math.cos(a), math.sin(a)]) * r
        near = abs(r - 246) < 34 or v.road(p) < 26 or np.hypot(*(p - spot)) < 40
        if not near and tries.uniform() < 0.75:
            continue
        yaw = tries.uniform(0, 360)
        beside = min(v.lots, key=lambda q: np.hypot(*(q["at"] - p)))  # it lies square to the house that digs here
        if count.get("RW_PEAT_CUT", 0) < 15 and np.hypot(*(beside["at"] - p)) < 52 and stand("RW_PEAT_CUT", p, 7.4, beside["yaw"] + 90 * (len(v.used) % 4), 2.0, 2, 0.3):
            continue
        if count.get("RW_REEDS", 0) < 10:
            stand("RW_REEDS", p, 3.4, yaw, 4, 2)
    ends_ = []
    for part in boards:
        for a, b in ((part[0], part[1]), (part[-1], part[-2])):
            way = a[0] - b[0]
            ends_.append((a[0], way / np.hypot(*way)))
    g = dress(v, pieces, foots, ends_, spot, front)
    kit.mesh("RW_GROUND", g.green.add(g.stones), solid=False)
    put("RW_GROUND", v.middle, 0, ground(*v.middle))
    print("WORKS", count, "hubs", [tuple(h) for h in hubs], flush=True)
    kit.free(*kit.meshes)  # every height here is worked out from the land under the piece

    views(kit, v, gate, d_out(v, cross), spot, front, hubs, boards)
    kit.finish()


def line_spots(v, off):
    """Points beside the roads and the way that faces the road, nearest the middle first."""
    out = []
    for track, half in v.roads:
        for a, b in zip(track, track[1:]):
            d = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            n = np.array([-d[1], d[0]])
            out += [(a + n * s_ * (half + off + e), face(-n * s_)) for s_ in (-1, 1) for e in (0, 6, 14, 24)]
    return sorted((q for q in out if 70 < np.hypot(*(q[0] - v.middle)) < 215), key=lambda q: np.hypot(*(q[0] - v.middle)))


def d_out(v, p):
    return (p - v.middle) / np.hypot(*(p - v.middle))


def views(kit, v, gate, out, spot, front, hubs, boards):
    m, up = v.middle, ground(*v.middle)

    def look(name, p, q, eye=5.5, to=8.0):
        kit.view(name, (p[0], ground(*p) + eye, p[1]), (q[0], ground(*q) + to, q[1]))
    side, across = np.array([front[1], -front[0]]), np.array([out[1], -out[0]])
    at = {p["mesh"]: np.array(p["at"])[[0, 2]] for p in kit.placements}
    look("gate", gate + out * 62 + across * 5, gate, 5.5, 17)
    look("arrive", gate - out * 60, m, 5.5, 18)
    look("heron", spot + front * 52 - side * 44, spot, 5.5, 42)
    look("room", spot + front * 15.5, spot - front * 8, 6.5, 8)

    def near(name, mesh, far, off, to):
        if mesh not in at:  # the green had no room for it
            return
        p = at[mesh]
        d = (m - p) / np.hypot(*(m - p))
        look(name, p + d * far + np.array([d[1], -d[0]]) * off, p, 7, to)
    near("held boat", "RW_HELD_FRAME", 21, 12, 10)
    near("looking water", "RW_MIRROR", 22, -7, 9)
    if hasattr(v, "wave"):
        m_, yaw = v.wave
        look("wave", m_ + turn((-30, 0, 30), yaw)[[0, 2]], m_, 5, 11)
        look("wave under", m_ + turn((-19, 0, 10.8), yaw)[[0, 2]], m_ + turn((8, 0, 7), yaw)[[0, 2]], 5, 10)
        look("wave back", m_ + turn((20, 0, -44), yaw)[[0, 2]], m_, 5, 10)
    for mesh in ("RW_FENCE", "RW_TIDE", "RW_SHED", "RW_STOOKS", "RW_HULL", "RW_RACK"):
        p = next((p for p in kit.placements if p["mesh"] == mesh), None)
        if p:
            q = np.array(p["at"])[[0, 2]]
            look(mesh[3:].lower(), q + turn((5, 0, 17), p["yaw"])[[0, 2]], q, 5, 5)
    look("pool", m + side * 30 + front * 8, m, 5, 17)
    look("market", m + side * 4 - front * 24, at["RW_STALL"], 6, 11)
    ring = np.array(v.plan["waters"][5]["at"])
    look("ring", ring - d_out(v, ring) * 34, ring + np.array([-1.0, 26.0]), 5.5, 11)
    part = max(boards, key=len)
    look("walk", part[1][0], part[8][0], 7, 3)
    if "extra" in str(kit.args.render):
        near("mending", "RW_MENDING", 19, 8, 4)
        near("stall", "RW_STALL", 19, 6, 7)
        look("nets", at["RW_NETS"] + turn((0.3, 0, 1), next(p["yaw"] for p in kit.placements if p["mesh"] == "RW_NETS"))[[0, 2]] * 21, at["RW_NETS"], 6, 6)
        look("moored", at["RW_MOORED_BOAT"] + d_out(v, at["RW_MOORED_BOAT"]) * 28, at["RW_MOORED_BOAT"], 6, 13)
        look("bridge", gate - out * 34 + across * 6, gate + out * 14, 7, 5)
        look("ringout", ring + d_out(v, ring) * 50, ring, 9, 9)
        look("lamp", at["RW_LAMP"] + d_out(v, at["RW_LAMP"]) * 11, at["RW_LAMP"], 5.5, 6)
        look("under pool", m - front * 20, m + front * 30, 6, 40)
        kit.view("above", (m[0] - 120, up + 120, m[1] + 170), (m[0], up, m[1] - 10))


if __name__ == "__main__":
    main()
