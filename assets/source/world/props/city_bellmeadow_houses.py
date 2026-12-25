"""Bellmeadow's thirty lots: eighteen homes, five shops, three workshops, three stores and the inn.

Sound holds things up here. Every roof is a bell that hangs a little above its walls: over a cottage from a brass bell on a crook,
over a hall between the two prongs of a tuning fork. Green light in the gap is the hum that carries it. Four cottage shapes: ROUND,
TWIN (two drums), TALL (two storeys, the upper one wider) and LONG, which can be entered. Shops, workshops, stores, the inn and LONG
homes stand in one hall shell of separate walls, drawn 36 wide and scaled, so that a way in always lies between meshes.

Hall axes: y = 0 is the floor, the front line is z = FRONT, +Z the street. Where all stand comes from continent/bellmeadow.json. The
terrace under each lot reaches deep, because some lots fall 14 studs from side to side. The town's works: city_bellmeadow_works.py.

Small stories, all told by sound: a hammer that strikes the founder's bell by itself, another at the mason's block, a watering can that
tends a garden alone, a cat asleep in a bell that fell down, and the inn's washing hung out as a tune.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
from prop_tools import ROOT, Set, Shape, ground, turn
from town_wayhaven import lathe, shade

T = TOWNS["bellmeadow"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (T[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
CREAM, MINT, LILAC, BLUSH = T["WALLS"]
GREEN, BLUE, TEAL, VIOLET = T["ROOFS"]
CORAL, CORAL2 = T["ACCENT"]
BRASS2, LEAF, SOIL, STRAW = shade(METAL, 0.78), 0x5F9E62, 0x6A5A3C, 0xD9BC74
# The hall shell, in its own studs.
HIGH, INNER, BACK, FRONT, GAP, RISE = 20.2, 14.8, -11.9, 9.0, 1.9, 11.6
YARD = 13.9  # half the depth of the terrace under a hall that is 36 wide
DOOR = 5.2  # half the way in between two bays
SHOP, HOME, CRAFT, STORE, INN = 0.8, 0.78, 0.92, 0.86, 1.1  # how large the hall is for each
rng = np.random.default_rng(47)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- builders
def bands(s, loops, color, closed=True, flip=False):
    """Skin through loops of equal length. color: one, or a function of (band, side)."""
    n = len(loops[0])
    pick = color if callable(color) else lambda i, k: color
    faces, cols = [], []
    for i in range(len(loops) - 1):
        for k in range(n if closed else n - 1):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n)[::-1 if flip else 1])
            cols.append(pick(i, k))
    return s.poly([p for loop in loops for p in loop], faces, cols)


def loft(s, loops, color, top=None, bottom=None):
    """Closed solid through loops from bottom to top, each running from +Z towards +X. Its ends are fans in their own colour."""
    n, m = len(loops[0]), len(loops)
    pick = color if callable(color) else lambda i, k: color
    pts, faces, cols = [p for loop in loops for p in loop], [], []
    for i in range(m - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
            cols.append(pick(i, k))
    for i, c in ((0, bottom), (m - 1, top)):
        if c is False:  # an end that lies in the ground
            continue
        pts.append(tuple(np.mean(np.array(loops[i], float), 0)))
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, len(pts) - 1) if i else (b, a, len(pts) - 1))
            cols.append(c if isinstance(c, int) else pick(m - 2 if i else 0, k) if c is None else c(k))
    return s.poly(pts, faces, cols)


def rounded(hw, hd, r, m=2, cuts=(2, 1), at=(0, 0)):
    """Outline of a rectangle with round corners, as (x, z) from the front towards +X. cuts are extra points on long and short sides."""
    r, out = min(r, hw - 0.01, hd - 0.01), []
    for q, (cx, cz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        for k in range(m + 1):
            a = math.pi / 2 * (q + k / m)
            out.append((cx * (hw - r) + math.sin(a) * r, cz * (hd - r) + math.cos(a) * r))
        a, n = np.array(out[-1]), cuts[1 - q % 2]
        b = np.array(((hw, -hd + r), (-hw + r, -hd), (-hw, hd - r), (hw - r, hd))[q])
        out += [tuple(a + (b - a) * (k + 1) / (n + 1)) for k in range(n)]
    return [(x + at[0], z + at[1]) for x, z in out]


def ring(outline, y):
    return [(x, y, z) for x, z in outline]


def sweep(s, points, sizes, color, sides=4, look=(0, 0, 1), closed=False):
    """A bent rod. sizes are half widths along the path (one, or one per point), or (across, along look). closed joins its ends."""
    p, look, m = np.array(points, float), np.array(look, float), len(points)
    sizes = sizes if isinstance(sizes, list) else [sizes] * m
    loops, k_ = [], 1.2 if sides < 6 else 1.04
    for k in range(m):
        t = p[(k + 1) % m] - p[k - 1] if closed else p[min(k + 1, m - 1)] - p[max(k - 1, 0)]
        u = np.cross(t, look)
        u /= np.linalg.norm(u)
        v = np.cross(u, t)
        v /= np.linalg.norm(v)
        a, b = sizes[k] if isinstance(sizes[k], tuple) else (sizes[k], sizes[k])
        loops.append([tuple(p[k] + u * math.cos(w) * a * k_ + v * math.sin(w) * b * k_) for w in 2 * math.pi * (np.arange(sides) + 0.5) / sides])
    one = Shape()
    bands(one, [*loops, loops[0]], color) if closed else loft(one, loops, color)
    v, mid = np.array(one.verts), p.mean(0)
    q = [np.dot(v[f_[0]] - (mid if not closed else p[n // sides]), np.cross(v[f_[1]] - v[f_[0]], v[f_[2]] - v[f_[0]])) for n, f_ in enumerate(one.faces)]
    if sum(q) < 0:
        one.faces = [f_[::-1] for f_ in one.faces]
    return s.add(one)


def tilt(shape, pitch=0, roll=0, at=(0, 0, 0)):
    """The same shape leaning, turned about its origin."""
    shape.verts = [tuple(p) for p in Shape._set(shape.verts, at, 0, pitch, roll)]
    return shape


def pillows(s, outline, y0, y1, long, color, out=0.35, spread=0.08):
    """Dressed stones with worn edges along a closed outline, bending with it. No two are alike in length, tone or how far they stand."""
    p = np.array([*outline, outline[0]], float)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = max(6, round(far[-1] / long))
    cuts = (np.arange(n) + rng.uniform(-0.17, 0.17, n)) * far[-1] / n + rng.uniform(0, long)

    def spot_(d, q):
        d %= far[-1]
        x, z = np.interp(d, far, p[:, 0]), np.interp(d, far, p[:, 1])
        a, b = [np.array([np.interp((d + e) % far[-1], far, p[:, k]) for k in (0, 1)]) for e in (-0.3, 0.3)]
        side = b - a
        side /= np.hypot(*side) or 1
        return x - side[1] * q, z + side[0] * q
    turn_ = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:])) < 0 else -1
    for a, b in zip(cuts, [*cuts[1:], cuts[0] + far[-1]]):
        q, e, c = out * rng.uniform(0.6, 1.1) * turn_, min(0.28, (y1 - y0) * 0.2), tone(color, spread)
        low, top = y0 + 0.06, y1 - 0.06
        back = [(*spot_(d, 0), y) for y in (low, top) for d in (a + 0.07, (a + b) / 2, b - 0.07)]
        front = [(*spot_(d, q), y) for y in (low + e, top - e) for d in (a + 0.07 + e, (a + b) / 2, b - 0.07 - e)]
        faces = [(6, 7, 10, 9), (7, 8, 11, 10), (9, 10, 4, 3), (10, 11, 5, 4), (0, 6, 9, 3), (8, 2, 5, 11)]
        s.poly([(x, y, z) for x, z, y in back + front], faces, [shade(c, 1.03), c, shade(c, 1.12), shade(c, 1.1), shade(c, 0.95), shade(c, 0.95)])
    return s


def tuft(s, at, high=1.3, blades=6, color=None):
    """Grass: bent blades seen from both sides."""
    x, y, z = at
    for k in range(blades):
        a, h, r = 2 * math.pi * k / blades + rng.uniform(-0.4, 0.4), high * rng.uniform(0.65, 1.1), rng.uniform(0.35, 0.7) * high * 0.6
        d, w = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a))) * 0.13 * high ** 0.5
        o = np.array((x, y, z)) + d * 0.12
        m, e = o + d * r * 0.4 + (0, h * 0.62, 0), o + d * r + (0, h, 0)
        s.poly([o - w - (0, 0.3, 0), o + w - (0, 0.3, 0), m + w * 0.8, m - w * 0.8, e], [(0, 1, 2, 3), (3, 2, 4), (3, 2, 1, 0), (4, 2, 3)], tone(color or LEAF, 0.12))
    return s


def flag(s, x, z, r, y=0.06, color=None):
    """A loose flat stone set into the earth."""
    n, turned = int(rng.integers(5, 8)), rng.uniform(0, 6)
    edge = [(x + math.sin(turned + 2 * math.pi * k / n) * r * q, z + math.cos(turned + 2 * math.pi * k / n) * r * q * 0.8) for k, q in enumerate(rng.uniform(0.78, 1.08, n))]
    c = tone(color or (STONE, PALE, shade(STONE, 1.12))[int(rng.integers(3))], 0.07)
    bands(s, [[(a, y - 0.7, b) for a, b in edge[::-1]], [(a, y - 0.08, b) for a, b in edge[::-1]], [(x + (a - x) * 0.86, y, z + (b - z) * 0.86) for a, b in edge[::-1]]], shade(c, 0.85), flip=True)
    return s.poly([(x + (a - x) * 0.86, y, z + (b - z) * 0.86) for a, b in edge], [tuple(range(n))], c)


def ivy(s, points, leaves=9):
    """A climber: a thin stem and leaves that turn this way and that. points run up a wall, each with the way out of it."""
    sweep(s, [p for p, _ in points], 0.1, shade(LEAF, 0.7), 3, points[0][1])
    for k in range(leaves):
        q = (k + 0.6) / leaves * (len(points) - 1)
        i, e = int(q), q % 1
        o, out = np.array(points[i][0]) * (1 - e) + np.array(points[i + 1][0]) * e, np.array(points[i][1], float)
        side = np.cross(out, (0, 1, 0)) * (1 if k % 2 else -1)
        w = rng.uniform(0.7, 1.15)
        tip = o + side * w + np.array((0, rng.uniform(-0.5, 0.3), 0)) + out * 0.35
        a, b = o + side * w * 0.45 + (0, 0.45 * w, 0) + out * 0.3, o + side * w * 0.45 - (0, 0.45 * w, 0) + out * 0.3
        s.poly([o, a, tip, b], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], tone(LEAF if k % 3 else GREEN, 0.12))
    return s


def slab(s, x, y, z, color):
    return s.hull([(a, b, c) for a in x for b in y for c in z], color)


def frame(s, inner, outer, z0, z1, color, closed=True):
    """A raised edge facing +Z between two outlines that run anticlockwise as seen from the front."""
    return bands(s, [[(x, y, z0) for x, y in outer], [(x, y, z1) for x, y in outer], [(x, y, z1) for x, y in inner], [(x, y, z0) for x, y in inner]], color, closed)


def circle(r, n=12, at=(0, 0)):
    return [(at[0] + math.cos(2 * math.pi * (k + 0.5) / n) * r, at[1] + math.sin(2 * math.pi * (k + 0.5) / n) * r) for k in range(n)]


def arch(half, spring, rise, n=7):
    """From the right foot over the top to the left foot."""
    return [(half, 0)] + [(math.cos(math.pi * k / n) * half, spring + math.sin(math.pi * k / n) * rise) for k in range(n + 1)] + [(-half, 0)]


def face(s, outline, z, color):
    return s.poly([(x, y, z) for x, y in outline], [tuple(range(len(outline)))], color)


def flower(s, at, c, high=1.0):
    """A bellflower the size of a hand, on its stalk."""
    x, y, z = at
    s.hull([(x - 0.12, y, z), (x + 0.12, y, z), (x, y, z + 0.15), (x, y + high, z)], LEAF)
    return s.cylinder((x, y + high * 0.8, z), 0.14, 0.7, c, 4, top=0.5)


def eye(s, g, at, r, yaw=0, box=False, sill=True, n=14):
    """A round window: pale ring, brass cross and a lit pane in g. box hangs flowers under it. +Z is out, z = 0 the wall."""
    one, lit = Shape(), Shape()
    frame(one, circle(r, n), circle(r + 0.65, n), -0.7, 0.5, lambda i, k: tone(PALE, 0.04) if k % 3 else shade(PALE, 0.9))
    face(lit, circle(r + 0.02, n), 0.12, WARM)
    for x, y in ((0.17, r), (r, 0.17)):
        face(one, [(x, -y), (x, y), (-x, y), (-x, -y)], 0.3 + 0.02 * (x > y), BRASS2)
    if box:
        for q in (-1, 1):  # two staves of wood on brass brackets
            one.hull([(q * x, -r - y, z) for x in (0.03, r * 1.04) for y, z in ((0.1, 0.2), (0.1, 1.7), (1.2, 0.2), (1.1, 1.1))], tone(WOOD, 0.08))
            one.hull([(q * r * 0.6 + a, y - r, z) for a in (-0.12, 0.12) for y, z in ((-1.1, 0), (-1.1, 1.0), (-2.0, 0))], BRASS2)
        for k, c in enumerate((CORAL2, PALE, VIOLET, CORAL2)):
            x = (k - 1.5) * r * 0.5
            one.rock((x, -r + 0.1, 0.95), (r * 0.7, 1.0, 1.2), tone(LEAF, 0.12), k, 8)
            one.cylinder((x, -r + 0.3 + 0.2 * (k % 2), 1.25), 0.12, 0.65, c, 5, top=0.46)
    elif sill:
        one.hull([(x, y, z) for x, y, z in ((-r * 0.7, -r - 0.4, 0), (r * 0.7, -r - 0.4, 0), (-r * 0.7, -r - 0.4, 1), (r * 0.7, -r - 0.4, 1), (0, -r - 1.2, 0))], METAL)
    p = tuple(at)
    s.add(one, p, yaw)
    if g is not None:
        g.add(lit, p, yaw)
    return s


BELL = [(1.0, 0), (0.82, 0.16), (0.71, 0.45), (0.56, 0.78), (0.14, 1.0)]
HAT = [(1.0, 0), (0.74, 0.11), (0.52, 0.34), (0.35, 0.66), (0.12, 1.0)]


def bell_roof(line, at_q, high, color, scallop=0.45):
    """A bell in lapped courses of round-ended petals, a few of them cracked or mended. line is its profile as (width, height); at_q(q)
    gives the outline at a width, its points in fours. Its rim is y = 0 and brass; under it is a pale ceiling."""
    s, dark = Shape(), shade(color, 0.88)
    n = len(at_q(1.0))
    drop = (0, 0.72, 1, 0.72)

    def wave(q, y, dip, first=0):
        return [(x, y - dip * drop[(k + first) % 4], z) for k, (x, z) in enumerate(at_q(q))]
    loops = [ring(at_q(0.8), 0.35), wave(0.97, -0.1, scallop), wave(1.02, 0.1, scallop), wave(1.0, 0.6, scallop * 0.5)]
    at = np.linspace(0, 1, 7)
    span = np.linspace(0, 1, len(line))
    q, up = np.interp(at, span, [a for a, _ in line]), np.interp(at, span, [b for _, b in line]) * high
    for i in range(6):
        loops.append(wave(q[i] + 0.03, up[i] + (0.62 if i == 0 else -0.02), 0 if i == 0 else 0.55 - 0.05 * i, 2 * (i % 2)))
        loops.append(ring(at_q(q[i + 1]), up[i + 1]))
    lift = rng.uniform(0.93, 1.06, (len(loops), n // 4 + 1))
    odd = rng.random((len(loops), n // 4 + 1))

    def paint(i, k):
        if i < 3:
            return (shade(PALE, 0.8), METAL, METAL if k % 8 < 4 else BRASS2)[i]
        if i % 2:
            return shade(color, 0.6)  # the shadow under a course
        c = (i - 4) // 2
        j = ((k + 2 * (c % 2)) % n) // 4
        if odd[i, j] < 0.035:
            return shade(color, 0.6)
        return shade(METAL if odd[i, j] > 0.985 else (color, dark)[(j + c) % 2], lift[i, j] * (0.93 + 0.02 * c))
    return loft(s, loops, paint, METAL, lambda k: shade(PALE, 0.94 if k % 8 < 4 else 0.86))


def round_at(r, n=32):
    return lambda q: [(math.sin(2 * math.pi * (k + 0.5) / n) * r * q, math.cos(2 * math.pi * (k + 0.5) / n) * r * q) for k in range(n)]


def hall_at(q):
    return rounded(4 + 12.5 * q, 13 * q, 9.5 * q, 5, (5, 3), (0, -0.7))


def crown(s, y, r=1.5):
    """The brass collar a roof is lifted by."""
    return lathe(s, (0, y, 0), [(r, -0.3), (r * 1.15, 0.2), (r * 0.5, 0.7), (r * 0.7, 1.5), (r * 0.2, 2)], lambda i, k: (METAL, BRASS2, METAL, BRASS2)[i], 12)


def waves(g, y, z=0.0, reach=(3.4, 4.5, 5.6), spread=38):
    """Sound seen from the front: fine arcs that leave a bell on both sides."""
    for side in (0, 180):
        for k, r in enumerate(reach):
            a = np.radians(np.linspace(-spread + 5 * k, spread - 5 * k, 8) + side)
            sweep(g, [(math.cos(q) * r, y + math.sin(q) * r, z) for q in a], [0.03, *[0.11] * 6, 0.03], LIGHT, 3)
    return g


def hum(g, outline, y0, y1):
    """The sound a roof rides on: two fine lines that swing round the gap between wall and roof."""
    n, mid, swing = len(outline), (y0 + y1) / 2, (y1 - y0) * 0.36
    for turned in (0, math.pi):
        sweep(g, [(x, mid + swing * math.sin(2 * math.pi * k * 8 / n + turned), z) for k, (x, z) in enumerate(outline)], 0.1, LIGHT, 3, (0, 1, 0), True)
    return g


# ---------------------------------------------------------------- ground
def terrace(hw, hd, r, turf):
    """Round-cornered ground for a house: a deep foot, two courses of worn stones, a kerb that wanders, and turf with stepping stones
    in it or, under a hall, a floor of flags. Nothing here stands more than a hand higher than the floor."""
    s = Shape()

    def edge(inset, m=3):
        return rounded(hw - inset, hd - inset, max(1, r - inset * 0.6), m, (3, 2))
    loft(s, [ring(edge(0.1), -26), ring(edge(0.3), -8.2), ring(edge(0.7), -8), ring(edge(0.8), -0.2), ring(edge(1.2), -0.05)],
         lambda i, k: tone(FOOT if i < 2 else shade(FOOT, 0.85) if i == 2 else SOIL, 0.1), 0x7FA868 if turf else shade(STONE, 0.7), False)
    pillows(s, edge(0.6), -8.1, -4.5, 6.2, shade(STONE, 0.84), 0.45)
    pillows(s, edge(0.68), -4.5, -1.3, 5.2, STONE, 0.42)
    pillows(s, edge(0.62), -1.35, 0.06, 3.9, PALE, 0.55, 0.05)
    bands(s, [ring(edge(0.62), 0.0), ring(edge(1.5), 0.0)], lambda i, k: tone(PALE, 0.05))
    if turf:
        for x, z, q in ((-6.4, 10.2, 0.9), (-4.2, 9.2, 1.3), (-1.9, 10.4, 1.3), (0.3, 9.3, 1.2), (2.3, 10.5, 1.2), (4.3, 9.4, 1.2), (6.6, 10.1, 0.8), (-12.0, 2.0, 0.9), (12.0, 0.2, 0.9), (-11.9, -2.4, 0.7), (11.8, 3.2, 0.7)):
            flag(s, x, z, q)
        return s
    nx, nz = 9, 7
    for i in range(nx):  # flags in rows, each a little different
        for j in range(nz):
            x0, x1 = [-(hw - 1.7) + 2 * (hw - 1.7) * (i + e + 0.3 * (j % 2) * (0 < i + e < nx)) / nx for e in (0, 1)]
            z0, z1 = [-(hd - 1.7) + 2 * (hd - 1.7) * (j + e) / nz for e in (0, 1)]
            c = tone((STONE, CREAM, PALE)[int(rng.integers(3))], 0.06)
            s.poly([(x0 + 0.09, 0.06, z0 + 0.09), (x0 + 0.09, 0.06, z1 - 0.09), (x1 - 0.09, 0.06, z1 - 0.09), (x1 - 0.09, 0.06, z0 + 0.09)], [(0, 1, 2, 3)], c)
    return s


def steps(wide, count, rise, run, bow):
    """A flight whose treads swell outwards, down from y = 0 and z = 0. It simply runs on into the ground."""
    s, w = Shape(), wide / 2
    for k in range(count):
        z, y = run * (k + 1), -rise * (k + 1)
        line = [(x * w, z + bow * (1 - x * x)) for x in np.linspace(-1, 1, 7)] + [(w, -0.6 + k * 0.01), (-w, -0.6 + k * 0.01)]
        lip = [(x * 1.0, q + (0.22 if q > 0 else 0)) for x, q in line]
        c = tone((STONE, PALE)[k % 2], 0.04)
        bands(s, [ring(line[:7], y - rise - 0.4), ring(line[:7], y - 0.4)], shade(c, 0.86), False)
        bands(s, [ring(line[:7], y - 0.4), ring(lip[:7], y)], METAL if k % 2 else shade(PALE, 0.95), False)
        face_ = [(x, y, q) for x, q in lip]
        s.poly(face_, [tuple(range(len(face_)))], c)
    for side in (-1, 1):  # cheeks
        a, b = side * (w - 0.1), side * (w + 0.8)
        s.hull([(x, y, z) for x in (a, b) for y, z in ((0.25, 0.1), (-7, 0.1), (-rise * count + 0.2, run * count + 0.4), (-rise * count - 6, run * count + 0.4))], shade(STONE, 0.94))
    return s


# ---------------------------------------------------------------- what the roofs hang from
def crook():
    """A brass stem that rises at a back corner of a lot and bends over the house: its tip is right over the origin, 30 up."""
    s, foot = Shape(), np.array((-10.9, -9.1))
    path = [(1, -8), (1.0, 6), (1.0, 17), (0.97, 24.5), (0.82, 30), (0.55, 33), (0.27, 33.2), (0.06, 31.4), (0, 30)]
    pts = [(foot[0] * q, y, foot[1] * q) for q, y in path]
    sweep(s, pts, [0.85, 0.7, 0.6, 0.55, 0.5, 0.44, 0.38, 0.32, 0.26], lambda i, k: METAL if i % 2 else shade(METAL, 0.9), 8, (0.64, 0, -0.77))
    lathe(s, (foot[0], 0, foot[1]), [(1.7, -3.6), (1.7, 0.2), (1.1, 1.4)], lambda i, k: (DEEP, METAL)[i], 12)
    lathe(s, (foot[0], 14, foot[1]), [(0.7, 0), (1.1, 0.35), (1.1, 0.7), (0.7, 1.05)], DEEP, 10)
    ivy(s, [((foot[0] * 0.99 + math.sin(q * 1.7) * 0.9, 2 + q * 2.1, foot[1] * 0.99 + math.cos(q * 1.7) * 0.9), (math.sin(q * 1.7), 0, math.cos(q * 1.7))) for q in range(8)], 12)
    sweep(s, [(foot[0] * q, y, foot[1] * q) for q, y in ((0.98, 21), (0.76, 23.4), (0.66, 26.4), (0.76, 28.2))], [0.35, 0.32, 0.26, 0.12], LEAF, 3, (0.64, 0, -0.77))  # a leaf of the stem
    return s


def tine():
    """One prong of a tuning fork, 40 high, out of a socket in the ground. Two of them hold a hall's roof between them."""
    s = Shape()
    line = [(0, -4), (0, 7), (0.1, 20), (0.3, 31), (0.15, 38), (0, 40)]
    sweep(s, [(x, y, 0) for x, y in line], [(0.42, 1.3), (0.42, 1.2), (0.4, 1.05), (0.42, 1.0), (0.44, 1.15), (0.3, 0.7)], lambda i, k: shade(METAL, (1, 0.93, 1.04, 0.97, 1.08)[i] * (1 if k % 2 else 0.95)), 8)
    slab(s, (-0.62, 0.62), (-1, 1.6), (-1.9, 1.9), DEEP)
    for y in (18.4, 19.4, 20.4):  # its note, cut in rings
        slab(s, (-0.5, 0.72), (y, y + 0.34), (-1.34, 1.34), BRASS2)
    slab(s, (-0.45, 0.85), (26.3, 27.4), (-1.6, 1.6), DEEP)
    return lathe(s, (0, 40, 0), [(0.4, -0.4), (0.85, 0.2), (0.85, 0.8), (0.2, 1.5)], PALE, 10)


def brass_bell():
    """Hangs from its loop at the origin, 4.4 high."""
    s = Shape()
    rings = [(1.7, -3.8), (2.3, -4.4), (2.42, -4.2), (2.0, -3.5), (1.65, -2.6), (1.55, -2.35), (1.4, -1.4), (1.0, -0.8), (0.3, -0.5)]
    lathe(s, (0, 0, 0), rings, lambda i, k: (DEEP, BRASS2, METAL, METAL, BRASS2, shade(METAL, 1.06), METAL, METAL)[i], 12)
    s.box((0, -0.3, 0), (0.5, 0.7, 0.5), BRASS2)
    return lathe(s, (0, -5.2, 0), [(0.2, 0), (0.55, 0.3), (0.5, 0.7), (0.12, 1.4)], CORAL, 7)


def chimes():
    """Five tubes on a crescent, for a door. Hangs from the origin."""
    s = Shape()
    s.cylinder((0, -0.8, 0), 0.07, 0.8, BRASS2, 3)
    s.hull([(x, y, z) for x, y in ((-1.3, -1.2), (1.3, -1.2), (0, -0.7), (-0.9, -1.35), (0.9, -1.35)) for z in (-0.2, 0.2)], WOOD)
    for k, long in enumerate((1.6, 2.3, 2.9, 2.1, 1.4)):
        s.cylinder((-1.0 + 0.5 * k, -1.35 - long, 0), 0.17, long, (METAL, PALE)[k % 2], 6)
    return s.cylinder((0, -4.9, 0), 0.05, 0.75, CORAL, 4, top=0.42)


# ---------------------------------------------------------------- closed cottages. Their middle is the origin, the door faces +Z
def drum(s, r, high, color, at=(0, 0), belly=0.5, n=24, foot=STONE):
    """A round wall with a little belly on it: two courses of stone at its foot, plaster in five rows of blocks, a pale cornice."""
    rows = 5
    y = [0.02, 2.2, 2.3, *(2.3 + (high - 3.9) * k / rows for k in range(1, rows + 1)), high - 1.0, high - 0.9, high]
    q = [r + 0.2, r + 0.2, r, *(r + belly * math.sin(math.pi * k / (rows + 0.6)) for k in range(1, rows + 1)), r + 0.7, r + 0.85, r + 0.8]
    look = [shade(foot, 0.8), METAL, *[color] * rows, shade(PALE, 0.9), PALE, PALE]
    lift = rng.uniform(0.955, 1.045, (len(look), n))
    lathe(s, (at[0], 0, at[1]), list(zip(q, y)), lambda i, k: shade(look[i], lift[i, (k + i % 2) // 2 % n if 1 < i < 7 else k]), n)
    around = [(at[0] + x, at[1] + z) for x, z in round_at(r + 0.1, 24)(1)]
    pillows(s, around, 0.02, 1.1, 2.9, foot, 0.5)
    pillows(s, around, 1.1, 2.1, 2.5, shade(foot, 1.08), 0.38)
    for k in range(round(r * 1.6)):  # brackets under the eave
        a = 2 * math.pi * (k + 0.5) / round(r * 1.6)
        one = Shape().hull([(x, high + b, z) for x in (-0.25, 0.25) for b, z in ((-0.95, r - 0.1), (-0.95, r + 0.6), (-2.1, r - 0.1), (-1.9, r + 0.25))], WOOD)
        s.add(one, (at[0], 0, at[1]), math.degrees(a))
    return s


def bare(s, r, y, yaw, at=(0, 0)):
    """Where plaster has come away and stones show."""
    for k, (x, up, w) in enumerate(((-1.2, 0, 1.7), (0.7, 0.1, 1.9), (-0.4, 1.05, 1.8), (1.4, 1.1, 1.3), (0.2, -0.95, 1.5), (0.6, 2.05, 1.1))):
        a = yaw + math.degrees(x / r)
        one = Shape().box((0, y + up, r), (w, 0.9, 0.7), tone(STONE, 0.1), top=0.9)
        s.add(one, (at[0], 0, at[1]), a)
    return s


def way_in(s, g, z, x=0.0, hood=GREEN, deep=2.4):
    """A closed door 8 wide and 12 high under a round arch, with a porch: a half bell on two stems. z is the door's plane."""
    one, lit = Shape(), Shape()
    inner, outer = arch(4, 8, 4, 11), arch(5.1, 8, 5.1, 11)
    one.hull([(a * 0.99, b * 0.99 + 0.02, q) for a, b in outer for q in (-deep, 0)], shade(PALE, 0.88))
    frame(one, inner, outer, -0.1, 0.7, lambda i, k: shade(PALE, 1.0 if k % 2 else 0.9), False)
    one.hull([(x * q, y, z) for x, y in ((0.4, 11.8), (0.7, 13.4)) for q in (-1, 1) for z in (0, 1.05)], METAL)  # keystone
    for k in range(4):  # planks
        a, b = -3.98 + 1.99 * k, -3.98 + 1.99 * (k + 1) - 0.12
        top = [8 + 4 * math.sqrt(max(0, 1 - (v / 4) ** 2)) for v in (a, b)]
        one.poly([(a, 0.1, 0.16), (b, 0.1, 0.16), (b, top[1], 0.16), (a, top[0], 0.16)], [(0, 1, 2, 3)], shade(CORAL, (1, 0.9, 1.05, 0.94)[k]))
    for y in (2.2, 6.3):
        face(one, [(3.8, y), (3.8, y + 0.55), (-3.8, y + 0.55), (-3.8, y)], 0.3, BRASS2)
        for x in (-3.3, -1.1, 1.1, 3.3):
            one.cylinder((x, y + 0.27, 0.3), 0.2, 0.26, METAL, 5, top=0.08, pitch=90)
    lathe(one, (2.6, 3.9, 0.55), [(0.55, 0), (0.4, 0.5), (0.1, 0.9)], METAL, 8)  # a bell to pull
    one.hull([(x, y, z) for x in (-2.4, 2.4) for y in (0.05, 0.16) for z in (1.0, 2.6)], CORAL2).hull([(x, y, z) for x in (-2.0, 2.0) for y in (0.16, 0.2) for z in (1.4, 2.2)], PALE)
    for q in (0, 0.75):  # boots left at the door
        one.hull([(3.4 + q + x, y, z) for x in (-0.25, 0.25) for y, z in ((0.05, 0.7), (0.05, 1.9), (0.45, 1.8), (0.6, 1.2), (1.4, 1.15), (1.4, 0.7))], WOOD)
    frame(one, circle(1.0, 12, (0, 8.9)), circle(1.5, 12, (0, 8.9)), 0.1, 0.5, METAL)
    face(lit, circle(1.05, 12, (0, 8.9)), 0.32, WARM)
    lathe(one, (0, 12.6, -1.1), [(4.5, 0.25), (5.7, -0.25), (5.8, 0.15), (3.9, 1.0), (1.6, 2.3)], lambda i, k: (shade(PALE, 0.8), METAL, hood, shade(hood, 1.1 if k % 2 else 1.02))[i], 20)
    for side in (-1, 1):
        sweep(one, [(side * 4.9, 0.02, 2.6), (side * 5.0, 7, 2.9), (side * 4.4, 12.7, 2.6)], [0.36, 0.26, 0.3], METAL, 7)
        lathe(one, (side * 4.9, 0, 2.6), [(0.85, 0.02), (0.8, 0.5), (0.45, 1.0)], lambda i, k: (DEEP, METAL)[i], 8)
    lathe(lit, (-3.6, 9.4, 3.2), [(0.1, -0.7), (0.55, 0.1), (0.1, 0.8)], WARM, 4)
    s.add(one, (x, 0, z))
    g.add(lit, (x, 0, z))
    return s


def trumpet(s, x, z, high, out=1.0):
    """A chimney like the horn of a brass band: it sings with the smoke."""
    sweep(s, [(x - 1.8 * out, 3, z), (x - 0.4 * out, 3.6, z), (x, 5.6, z), (x, high * 0.6, z), (x, high, z)], [0.5, 0.55, 0.55, 0.6, 0.7], lambda i, k: METAL if i % 2 else BRASS2, 8, (0, 0, 1))
    return lathe(s, (x, high, z), [(0.75, -0.6), (0.85, 0.4), (1.2, 1.4), (1.95, 2.3), (2.05, 2.5), (0.8, 1.4)], lambda i, k: (METAL, METAL, BRASS2, METAL, DEEP)[i], 14)


def round_home():
    """One broad drum."""
    s, g, r = Shape(), Shape(), 8.7
    drum(s, r, 13.6, CREAM)
    way_in(s, g, 9.35)
    for a, y, size, box in ((60, 7.4, 2.4, True), (-60, 7.4, 2.4, True), (180, 7.4, 2.2, False)):
        t = math.radians(a)
        eye(s, g, (math.sin(t) * (r + 0.5), y, math.cos(t) * (r + 0.5)), size, a, box)
    for a in (-105, 105, 145, -145):
        t = math.radians(a)
        q = r + 0.3
        sweep(s, [(math.sin(t) * q * k, y, math.cos(t) * q * k) for k, y in ((1.12, 0), (1.05, 4), (1.05, 9), (1.17, 13.2))], [(0.6, 0.8), 0.5, 0.45, (0.4, 0.6)], shade(PALE, 0.97), 7, (math.cos(t), 0, -math.sin(t)))
    trumpet(s, 11.5, -5.2, 16.5)
    bare(s, r + 0.4, 4.2, 32)
    bare(s, r + 0.4, 8.2, -128)
    for a0, tall_ in ((-34, 9.5), (128, 11)):
        up = [(math.radians(a0 + 5 * math.sin(k * 1.3) - 2 * k), 0.1 + tall_ * k / 6) for k in range(7)]
        ivy(s, [((math.sin(a) * (r + 0.6), y, math.cos(a) * (r + 0.6)), (math.sin(a), 0, math.cos(a))) for a, y in up], 14)
    hum(g, round_at(8.8, 24)(1), 13.75, 15.6)
    return s, g


TWIN_A, TWIN_B = (-5.2, -2.2, 7.2, 14.2), (7.9, -0.6, 4.6, 8.8)  # x, z, radius and wall height of its two drums


def twin_home():
    """A large and a small drum with a passage between them."""
    s, g = Shape(), Shape()
    for (x, z, r, high), c, n in ((TWIN_A, MINT, 24), (TWIN_B, shade(MINT, 1.07), 20)):
        drum(s, r, high, c, (x, z), 0.4, n)
        hum(g, [(a + x, b + z) for a, b in round_at(r - 0.1, 24)(1)], high + 0.15, high + 1.7)
    s.hull([(x, y, z) for x in (1.4, 4) for y, z in ((0, -3.6), (0, 1.4), (7, -3.6), (7, 1.4), (8.4, -1.1))], shade(MINT, 0.92))
    way_in(s, g, TWIN_A[1] + TWIN_A[2] + 0.62, TWIN_A[0], BLUE, 3)
    bare(s, TWIN_A[2] + 0.3, 5.5, -45, TWIN_A[:2])
    bare(s, TWIN_B[2] + 0.3, 4, 45, TWIN_B[:2])
    up = [(math.radians(-60 - 4 * math.sin(k * 1.4) + 2 * k), 0.1 + 11 * k / 6) for k in range(7)]
    ivy(s, [((TWIN_A[0] + math.sin(a) * (TWIN_A[2] + 0.5), y, TWIN_A[1] + math.cos(a) * (TWIN_A[2] + 0.5)), (math.sin(a), 0, math.cos(a))) for a, y in up], 16)
    x, z, r, _ = TWIN_B
    eye(s, g, (x, 5, z + r + 0.4), 2.2, 0, True)
    t = math.radians(100)
    eye(s, g, (x + math.sin(t) * (r + 0.3), 5, z + math.cos(t) * (r + 0.3)), 1.5, 100, n=12)
    for a, y, q in ((-80, 8, 2.1), (170, 8, 2.1)):
        t = math.radians(a)
        eye(s, g, (TWIN_A[0] + math.sin(t) * (TWIN_A[2] + 0.3), y, TWIN_A[1] + math.cos(t) * (TWIN_A[2] + 0.3)), q, a)
    little = Shape()
    waves(little, TWIN_B[3] + 11.6, z, (2.5, 3.4, 4.3))
    g.add(little, (x, 0, 0))
    return s, g


def tall_home():
    """Two storeys, the upper one opening like a flower."""
    s, g, n = Shape(), Shape(), 24
    lift = rng.uniform(0.95, 1.05, (18, n))
    rings = [(7.0, 0.02), (7.0, 2.2), (6.8, 2.3), (6.95, 5), (7.05, 7.8), (6.95, 10.4), (6.9, 12.6), (7.5, 13.7), (8.8, 14.6), (9.1, 14.8), (9.1, 15.3), (8.5, 15.5), (8.75, 17.2), (8.8, 19), (8.7, 20.6), (9.4, 21), (9.5, 21.8)]
    look = [shade(STONE, 0.8), METAL, LILAC, LILAC, LILAC, LILAC, PALE, PALE, METAL, METAL, BRASS2, *[shade(LILAC, 1.06)] * 3, shade(PALE, 0.9), PALE]
    lathe(s, (0, 0, 0), rings, lambda i, k: shade(look[i], lift[i, (k + i % 2) // 2] * (0.86 if i in (6, 7) and k % 2 else 1)), n)
    pillows(s, round_at(6.95, 24)(1), 0.02, 1.1, 2.7, STONE, 0.5)
    pillows(s, round_at(6.95, 24)(1), 1.1, 2.1, 2.4, shade(STONE, 1.08), 0.38)
    for k in range(12):  # brackets that carry the wider storey
        s.add(Shape().hull([(x, y, z) for x in (-0.3, 0.3) for y, z in ((12.0, 6.8), (14.7, 6.9), (14.7, 9.0), (14.1, 8.8))], WOOD), yaw=15 + 30 * k)
    bare(s, 7.05, 9.4, 40)
    bare(s, 8.75, 17.4, 35)
    up = [(math.radians(-40 + 5 * math.sin(k * 1.3)), 0.1 + 12 * k / 6) for k in range(7)]
    ivy(s, [((math.sin(a) * 7.3, y, math.cos(a) * 7.3), (math.sin(a), 0, math.cos(a))) for a, y in up], 16)
    way_in(s, g, 7.55, hood=VIOLET, deep=3)
    for a in (0, 80, -80, 180):
        t = math.radians(a)
        eye(s, g, (math.sin(t) * 8.85, 18.4, math.cos(t) * 8.85), 1.75, a, sill=a != 0)
    for a in (78, -78):
        t = math.radians(a)
        eye(s, g, (math.sin(t) * 7.0, 7.4, math.cos(t) * 7.0), 1.8, a, True)
    hum(g, round_at(8.9, 24)(1), 21.95, 23.8)
    waves(g, 38.9)
    return s, g


def garden():
    """A raised bed for the corner of a terrace, about 6 by 4, with croquet hoops along its front."""
    s = Shape()
    loops = [[(math.sin(a) * 3.3 * q, y, math.cos(a) * 2.1 * q - 0.5 * math.cos(a * 2)) for a in 2 * math.pi * (np.arange(10) + 0.5) / 10] for q, y in ((1.02, 0.02), (1, 0.9), (0.8, 0.8))]
    loft(s, loops, lambda i, k: tone(STONE if i == 0 else PALE, 0.06), SOIL, False)
    for k, (x, z, w, h) in enumerate(((-1.5, -0.4, 2.2, 2.6), (0.4, -0.7, 2.6, 3.4), (1.9, -0.1, 1.8, 2.0))):
        s.rock((x, 0.7 + h * 0.3, z), (w, h, w * 0.9), tone(LEAF if k % 2 else GREEN, 0.08), k + 3, 9)
    for k, (x, z) in enumerate(((-2.0, 0.6), (-0.7, 1.0), (0.7, 0.9), (2.0, 0.8))):
        flower(s, (x, 0.7, z), (CORAL2, PALE, VIOLET, CORAL2)[k], 1.1 + 0.4 * (k % 2))
    for x in (-1.4, 1.4):
        sweep(s, [(x + a * 1.3, y, 2.75) for a, y in ((-1.05, 0.02), (-0.7, 1.2), (0.7, 1.2), (1.05, 0.02))], [0.13] * 4, METAL, 3)
    return s


def bellflower():
    """A bellflower as tall as a house wall. Its cups hang open and nod."""
    s = Shape()
    s.cylinder((0, 0.02, 0), 1.6, 0.8, STONE, 7, top=1.35)
    for k, (yaw, out, high, c) in enumerate(((20, 3.0, 11, VIOLET), (195, 2.6, 8.6, CORAL2))):
        one = Shape()
        sweep(one, [(0.2, 0.6, 0), (0.1, high * 0.6, 0), (out * 0.45, high * 0.95, 0), (out * 0.9, high * 0.97, 0), (out, high * 0.86, 0)], [0.34, 0.28, 0.22, 0.18, 0.15], LEAF, 3)
        lathe(one, (out, high * 0.86 - 2.6, 0), [(0.7, 0.5), (1.5, -0.05), (0.9, 1.1), (0.2, 2.7)], lambda i, j, c=c: (METAL, shade(c, 1.15 if j % 2 else 1), c)[i], 7)  # noqa: B023
        one.hull([(0.2, high * 0.2, 0), (1.6, high * 0.4, 0.7), (1.6, high * 0.4, -0.7), (2.6, high * 0.52, 0), (1.5, high * 0.42, 0)], shade(LEAF, 0.85 + 0.1 * k))
        s.add(one, (0, 0, 0), yaw)
    return s


# ---------------------------------------------------------------- small stories: things at work with nobody holding them
def curl():
    """The magic itself: two hair-thin lines that wind round whatever is at work. Stands on the origin, 5 high."""
    g = Shape()
    for turned, r, y0 in ((0, 0.85, 0.0), (2.6, 1.15, 0.7)):
        at = np.linspace(0, 1, 26)
        sweep(g, [(math.sin(turned + q * 11) * r * (0.5 + 0.8 * q), y0 + 4.3 * q, math.cos(turned + q * 11) * r * (0.5 + 0.8 * q)) for q in at], [0.02 + 0.07 * math.sin(math.pi * q) for q in at], LIGHT, 3, (0, 1, 0.01))
    return g


def watering_can():
    """Twice its proper size, tipped over the flowers on its own. The end of its rain is the origin."""
    s, one = Shape(), Shape()
    lathe(one, (0, 0, 0), [(1.5, 0), (1.75, 0.15), (1.7, 0.5), (1.75, 1.6), (1.55, 2.6), (1.7, 2.75), (1.45, 2.8), (1.3, 2.2)], lambda i, k: (BRASS2, METAL, CORAL2, CORAL2, METAL, METAL, DEEP)[i], 18)
    sweep(one, [(1.4, 0.7, 0), (2.4, 1.2, 0), (3.1, 2.3, 0), (3.9, 3.0, 0)], [0.42, 0.34, 0.27, 0.24], METAL, 8, (0, 0, 1))
    sweep(one, [(-1.2, 2.6, 0), (-1.9, 3.7, 0), (-3.1, 3.2, 0), (-3.0, 1.6, 0), (-1.65, 0.8, 0)], [0.2, 0.24, 0.26, 0.24, 0.2], WOOD, 7, (0, 0, 1))
    rose = lathe(Shape(), (0, 0, 0), [(0.24, -0.1), (0.75, 0.6), (0.8, 0.75), (0.1, 0.85)], lambda i, k: (METAL, BRASS2, PALE)[i], 12)
    one.add(tilt(rose, roll=-48), (3.85, 2.95, 0))
    s.add(tilt(one, roll=-38), (-4.4, 6.0, 0))
    for k in range(11):  # rain, each drop a little further down
        x, z, y = rng.uniform(-0.8, 1.2), rng.uniform(-0.8, 0.8), 0.4 + 4.6 * k / 11
        s.hull([(x, y + 0.55, z), (x + 0.1, y, z), (x - 0.1, y, z), (x, y, z + 0.1), (x, y, z - 0.1), (x, y - 0.12, z)], shade(BLUE, 1.5))
    return s


def cat_in_bell():
    """A bell came down in some storm and the cat has had it ever since. The bell lies on its side, mouth to the front."""
    s, n = Shape(), 22
    line = [(2.35, 0.5), (2.5, 0.1), (2.95, 0), (3.1, 0.35), (2.75, 1.4), (2.3, 2.8), (2.1, 4.2), (1.5, 5.2), (0.4, 5.6)]
    bell = lathe(Shape(), (0, 0, 0), line, lambda i, k: (shade(DEEP, 1.2), BRASS2, METAL, METAL, tone(METAL, 0.05), BRASS2, tone(METAL, 0.05), METAL)[i], n)
    bell.add(lathe(Shape(), (0, 0, 0), [(0.3, 5.5), (0.75, 5.9), (0.7, 6.4), (0.2, 6.6)], BRASS2, 10))
    s.add(tilt(bell, pitch=-84), (0, 2.85, 2.6))
    s.rock((0, 0.2, 0.4), (7.4, 1.5, 7.0), SOIL, 4, 26)
    for x, z in ((-3.2, 1.6), (3.3, 0.9), (-2.9, -1.8), (2.7, -2.6)):
        tuft(s, (x, 0.35, z), 1.5)
    s.rock((0, 1.25, 2.9), (4.0, 0.9, 2.6), CORAL2, 7, 22)  # its cushion
    lathe(s, (0.15, 1.4, 3.0), [(1.3, 0), (1.5, 0.4), (1.25, 0.95), (0.5, 1.2)], lambda i, k: (STRAW, STRAW, STRAW if k % 7 else CORAL2)[i], 16)
    s.rock((-1.0, 2.35, 4.0), (1.9, 1.6, 1.5), shade(STRAW, 1.08), 9, 30)
    for x in (-1.55, -0.45):
        s.hull([(x + a, y, 4.0 + b) for a, y, b in ((-0.33, 2.75, 0), (0.33, 2.75, 0), (0, 2.75, -0.35), ((x + 1) * 0.25, 3.75, 0.02))], CORAL2)
    for x in (-1.32, -0.68):  # eyes shut
        s.box((x, 2.42, 4.68), (0.4, 0.09, 0.2), DEEP, roll=8 if x < -1 else -8)
    s.rock((-1.0, 2.05, 4.62), (0.75, 0.5, 0.5), PALE, 3, 14).box((-1.0, 2.2, 4.86), (0.2, 0.14, 0.12), CORAL)
    sweep(s, [(1.4, 1.75, 3.1), (1.7, 1.6, 4.0), (1.0, 1.55, 4.7), (0.6, 1.0, 5.1), (0.9, 0.6, 5.3)], [0.3, 0.3, 0.27, 0.24, 0.12], STRAW, 7, (0, 1, 0.2))
    return s


def washing_tune():
    """Five lines between two curled posts, 10 wide: the washing hangs on them as notes, and three birds have joined in."""
    s = Shape()

    def line(k, x):
        return 1.5 + 0.8 * k + 0.35 * math.sin(x * 0.62 + 0.4)
    for q in (-1, 1):
        sweep(s, [(q * 4.9, 0.03, 0), (q * 5.0, 2.5, 0), (q * 4.9, 5.0, 0), (q * 5.3, 5.9, 0), (q * 6.0, 5.8, 0), (q * 6.0, 5.2, 0), (q * 5.6, 5.1, 0)], [0.36, 0.28, 0.25, 0.23, 0.2, 0.18, 0.14], WOOD, 7, (0, 0, 1))
        lathe(s, (q * 4.9, 0, 0), [(0.8, 0.03), (0.75, 0.4), (0.4, 0.8)], STONE, 9)
    for k in range(5):
        sweep(s, [(x, line(k, x), 0) for x in np.linspace(-4.9, 4.9, 9)], 0.06, METAL, 3, (0, 0, 1))
    for x, k, c in ((-3.7, 1, CORAL2), (-2.2, 3, PALE), (0.9, 2, VIOLET), (3.6, 4, TEAL)):  # socks: a round toe for a head, the leg for a stem
        y = line(k, x)
        sweep(s, [(x + 0.35, y + 0.15, 0.2), (x + 0.35, y - 0.9, 0.22), (x + 0.1, y - 1.35, 0.24), (x - 0.5, y - 1.45, 0.24)], [(0.26, 0.12), (0.27, 0.13), (0.36, 0.15), (0.3, 0.13)], c, 8, (0, 0, 1))
        s.box((x + 0.35, y + 0.1, 0.2), (0.62, 0.3, 0.34), shade(c, 0.75))
    x, y = -0.7, line(4, -0.7)
    s.hull([(x + a, y + b, z) for a, b in ((-0.7, 0.1), (0.7, 0.1), (-0.65, -1.9), (0.75, -1.8)) for z in (0.12, 0.34)], BLUSH)
    for q in (-1, 1):
        s.hull([(x + q * a, y + b, z) for a, b in ((0.6, 0.1), (1.35, -0.7), (1.0, -1.0), (0.6, -0.5)) for z in (0.14, 0.32)], shade(BLUSH, 0.92))
    for x, k, c in ((2.3, 4, VIOLET), (-4.1, 4, CORAL2), (2.5, 1, DEEP)):
        y = line(k, x)
        s.rock((x, y + 0.42, 0), (0.95, 0.75, 0.7), c, 5, 18).rock((x + 0.38, y + 0.82, 0.02), (0.5, 0.48, 0.46), shade(c, 1.12), 6, 14)
        s.hull([(x + 0.55, y + 0.9, -0.08), (x + 0.55, y + 0.9, 0.1), (x + 0.55, y + 0.74, 0), (x + 0.92, y + 0.82, 0)], METAL)
        s.hull([(x - 0.35, y + 0.5, -0.15), (x - 0.35, y + 0.5, 0.15), (x - 1.0, y + 0.62, -0.2), (x - 1.0, y + 0.62, 0.2), (x - 0.4, y + 0.35, 0)], shade(c, 0.8))
    return s


def clump():
    """Where a terrace meets the meadow: banked earth, a few stones sunk in it, grass and low flowers."""
    s = Shape()
    s.rock((0, -0.7, 0), (5.2, 2.6, 3.6), 0x7FA868, 12, 20)
    for x, z, r in ((-1.9, 0.9, 0.8), (1.3, 1.5, 0.95), (2.4, 0.2, 0.6), (0.1, 2.1, 0.55)):
        s.rock((x, -0.1, z), (r * 2, r * 1.3, r * 1.6), tone(STONE, 0.1), int(r * 40), 11)
    for x, z, h in ((-1.4, 0.2, 1.9), (0.6, 0.5, 1.5), (2.0, 0.9, 1.2)):
        tuft(s, (x, 0.15, z), h, 5)
    for k, (x, z) in enumerate(((-0.3, 0.9), (0.2, 1.2), (1.5, 0.3), (1.1, 0.5))):
        flower(s, (x, 0.2, z), (VIOLET, PALE, CORAL2, CORAL2)[k], 0.8 + 0.12 * k)
    return s


# ---------------------------------------------------------------- the hall: walls that are flat inside and swell outside
def swell(half, bow, n):
    return [(-half + 2 * half * k / n, bow * (1 - (-1 + 2 * k / n) ** 2)) for k in range(n + 1)]


def wall(half, bow, color, high=HIGH, thick=1.05, cornice=True, n=6):
    """A wall that faces +Z, its inner face at z = 0."""
    s, line = Shape(), swell(half, bow, n)

    def at(out, y, inside=0.0):
        return [(x, y, z + thick + out) for x, z in line] + [(half, y, -inside), (-half, y, -inside)]
    top = high - (1.6 if cornice else 0)
    loops = [at(0.5, 0.02, 0.2), at(0.35, 2.6, 0.2), at(0, 2.7), *(at(0, 2.6 + (top - 2.6) * k) for k in (0.36, 0.7, 1))]
    look = [STONE, METAL, color, color, color]
    if cornice:
        loops += [at(0.6, high, 0.25)]
        look += [PALE]
    inside = [TEAL, METAL, *[BLUSH if cornice else CREAM] * 3, METAL]
    return loft(s, loops, lambda i, k: tone(look[i] if k < n else inside[i] if k == n + 1 else shade(PALE, 0.85), 0.055))


def eye_both(s, g, x, y, r, z, box=False, n=10):
    """A round window seen from the street and from the room."""
    eye(s, g, (x, y, z), r, 0, box, n=n)
    back = Shape()
    face(back, circle(r + 0.5, 10), 0.08, METAL)
    s.add(back, (x, y, 0), 180)
    if g is not None:
        pane = Shape()
        face(pane, circle(r, 10), 0.14, WARM)
        g.add(pane, (x, y, 0), 180)
    return s


def hall_side(color):
    """Its middle is the origin; one mesh serves both sides, turned round. The panes are in hall_glow()."""
    s = wall(10.3, 0.7, color)
    eye_both(s, None, 0, 10, 2.5, 1.8)
    for x in (-10.1, 10.1):  # round corners, opening upwards like horns
        lathe(s, (x, 0, 0.75), [(1.7, 0.03), (1.5, 2.5), (1.05, 2.8), (1.15, 15.5), (2.1, HIGH + 0.15)], lambda i, k: (DEEP, METAL, tone(PALE, 0.04), METAL)[i], 6)
    return s


def hall_back():
    s = wall(15.9, 0.75, MINT, HIGH - 0.15, n=8)
    for x in (-7.4, 7.4):
        eye(s, None, (x, 11, 1.72), 2.2, sill=False, n=8)
    sweep(s, [(0, 0.03, 1.9), (0, 8, 1.75), (0, 19.4, 1.8)], [(0.95, 0.7), (0.6, 0.45), (0.8, 0.4)], shade(PALE, 0.97), 4, (0, 0, 1))
    return s


def hall_head():
    """Over the front: a beam that rises in an arch over the middle, and an awning of long petals. It and the walls are apart."""
    s, n = Shape(), 8
    xs = np.array((-INNER + 0.05, -10, -5.6, -3.4, 0, 3.4, 5.6, 10, INNER - 0.05))
    low = [15.7 + 1.6 * max(0, math.cos(x / 5.6 * math.pi / 2)) if abs(x) < 5.6 else 15.7 for x in xs]
    loops = [[(x, y, 7.4) for x, y in zip(xs, low)], [(x, y, 9.3) for x, y in zip(xs, low)], [(x, y + 0.8, 9.35) for x, y in zip(xs, low)], [(x, y + 0.8, 8.9) for x, y in zip(xs, low)], [(x, HIGH - 0.02, 8.9) for x in xs], [(x, HIGH - 0.02, 7.4) for x in xs], [(x, y, 7.4) for x, y in zip(xs, low)]]
    bands(s, loops, lambda i, k: (shade(PALE, 0.8), METAL, METAL, tone(MINT if k % 2 else shade(MINT, 0.9), 0.04), PALE, BLUSH)[i], False)
    count = 9
    for k in range(count):  # the awning
        a, b = -14.4 + 28.8 * k / count + 0.05, -14.4 + 28.8 * (k + 1) / count - 0.05
        m, c = (a + b) / 2, (CORAL, PALE)[k % 2]
        top = [(a, 18.9, 9.0), (b, 18.9, 9.0), (a + 0.05, 18.0, 11.2), (b - 0.05, 18.0, 11.2), (a + 0.4, 16.5, 12.5), (b - 0.4, 16.5, 12.5), (m, 15.9, 12.6)]
        under = [(x, y - 0.18, z - 0.14) for x, y, z in top]
        s.poly(top + under, [(0, 2, 3, 1), (2, 4, 6, 5, 3), (7, 8, 10, 9), (9, 10, 12, 13, 11)], [c, shade(c, 1.07), shade(c, 0.8), shade(c, 0.8)])
    s.beam((-14.6, 18.15, 11.0), (14.6, 18.15, 11.0), 0.36, METAL, 4)
    for x in (-14.3, 14.3):
        s.beam((x, 15.6, 9.2), (x, 18.1, 11.1), 0.4, METAL, 4)
    return s


def hall_glow():
    """All light that every hall has: the hum under the roof, the panes, a lamp, and the sound of the bell over it."""
    g = Shape()
    hum(g, rounded(INNER + 0.3, 10.7, 6, 2, (0, 0), (0, -1.5)), HIGH + 0.15, HIGH + GAP + 0.2)
    for side in (-1, 1):
        for x, yaw in ((INNER + 1.95, 90), (INNER - 0.2, -90)):
            pane = Shape()
            face(pane, circle(2.5, 10), 0, WARM)
            g.add(pane, (side * x, 10, -1.5), yaw * side)
        pane = Shape()
        face(pane, circle(2.2, 10), 0, WARM)
        g.add(pane, (side * 7.4, 11, BACK - 1.88), 180)
    lathe(g, (0, 16.2, -2), [(0.1, -1.4), (1.0, 0), (0.1, 1.4)], WARM, 6)
    return waves(g, HIGH + GAP + RISE + 5, -0.7, (3.6, 5.4))


def hall_roof(color):
    s = bell_roof(BELL, hall_at, RISE, color, 0.5)
    one = crown(Shape(), RISE, 1.7)
    for x in (-3.8, 3.8):
        lathe(one, (x, RISE - 0.2, 0), [(1.1, -0.2), (0.1, 1.9)], METAL, 5)
    return s.add(one, (0, 0, -0.7))


def bay():
    """Closes a hall's front beside its door: a swelling wall with a great round window. Its middle is the origin."""
    s, g = wall((INNER - DOOR) / 2 - 0.08, 0.7, BLUSH, 15.6, 1.05, False, 5), Shape()
    eye_both(s, g, 0, 8.6, 2.9, 1.72, True)
    return s, g


def leaf():
    """Half of a door, hinge at x = 0, reaching to +X; alike on both faces."""
    s, w, h = Shape(), DOOR - 0.12, 15.5
    s.hull([(x, y, z) for x, y in ((0.05, 0.1), (w, 0.1), (0.05, 14), (w * 0.6, h - 0.2), (w, h)) for z in (-0.25, 0.25)], CORAL)
    for f in (0, 180):
        one = Shape()
        q = 1 if f == 0 else -1
        for k in range(2):
            a, b = sorted((q * (0.35 + 2.35 * k), q * (2.45 + 2.3 * k)))
            one.poly([(a, 0.8, 0.4), (b, 0.8, 0.4), (b, 13.6, 0.4), (a, 13.6, 0.4)], [(0, 1, 2, 3)], shade(CORAL2, 0.95 + 0.07 * k))
        for y in (2.4, 11.6):
            a, b = sorted((q * 0.1, q * 4))
            face(one, [(b, y), (b, y + 0.6), (a, y + 0.6), (a, y)], 0.54, BRASS2)
        one.cylinder((q * 4.2, 6.6, 0.25), 0.7, 0.45, METAL, 5, top=0.3)
        s.add(one, yaw=f)
    return s


# ---------------------------------------------------------------- furniture
def hearth(s, at, yaw=0):
    """Round-mouthed, with a flue that opens like a horn. Faces +Z, its back at z = 0."""
    one = Shape()
    frame(one, arch(1.9, 2.2, 1.9, 6), arch(3.6, 3.4, 3.4, 6), 0.05, 2.4, lambda i, k: tone(STONE, 0.09), False)
    face(one, arch(1.95, 2.2, 1.95, 6), 0.3, DEEP)
    one.hull([(x, y, z) for x in (-3.9, 3.9) for y in (0.03, 0.5) for z in (0.05, 3.6)], shade(STONE, 0.85))
    lathe(one, (0, 6.4, 1.1), [(1.7, 0), (0.9, 1.4), (0.9, 4.8), (1.9, 6.6)], lambda i, k: METAL if i % 2 else BRASS2, 8)
    return s.add(one, at, yaw)


def fire():
    """Flames for a hearth or a furnace; y = 0 is the grate."""
    s = Shape()
    for x, z, h in ((-0.9, 0.1, 1.7), (-0.2, 0.3, 2.7), (0.5, 0, 2.3), (1.0, 0.3, 1.4)):
        s.hull([(x + a * 0.45, b * h, z + c * 0.4) for a, b, c in ((-1, 0.28, 0), (1, 0.28, 0), (0, 0.28, 1), (0, 0.28, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


def bed(s, at, cover, yaw=0):
    """4 wide, 8 long, a shell-shaped head at -Z."""
    one = Shape()
    one.box((0, 1.1, 0.2), (4, 1.1, 8), WOOD).box((0, 1.85, 0.3), (3.7, 0.6, 7.5), PALE).box((0, 2.05, 1.5), (3.9, 0.7, 5.2), cover, top=0.94)
    one.box((0, 2.4, -2.5), (2.8, 0.6, 1.6), 0xF3F0E6, top=0.8)
    one.hull([(x, y, z) for x, y in [(2.2, 0.05), (-2.2, 0.05), *circle(2.3, 8, (0, 3.2))] for z in (-4.2, -3.8)], METAL)
    return s.add(one, at, yaw)


def table(s, at, r=2.3, stools=2, first=30):
    x, _, z = at
    lathe(s, at, [(1.3, 0.03), (0.5, 0.5), (0.4, 2.4), (r, 2.8), (r, 3.2)], lambda i, k: (DEEP, METAL, BRASS2, WOOD)[i], 10)
    for k in range(stools):
        a = math.radians(first + 360 * k / stools)
        lathe(s, (x + math.sin(a) * (r + 1.7), 0, z + math.cos(a) * (r + 1.7)), [(0.8, 0.03), (0.4, 0.5), (0.5, 1.6), (1.0, 1.8), (0.9, 2.2)], lambda i, j, k=k: (WOOD, WOOD, METAL, (CORAL2, TEAL)[k % 2])[i], 6)
    lathe(s, (x + 0.6, 3.2, z + 0.4), [(0.35, 0), (0.45, 0.7), (0.4, 0.75)], METAL, 6)
    return lathe(s, (x - 0.7, 3.2, z - 0.4), [(0.5, 0), (0.85, 0.3), (0.7, 0.35)], CORAL2, 7)


def room():
    """What a LONG home has inside, at a player's scale: room 23 wide, z from -9.2 to 5.6."""
    s = Shape()
    for k in range(12):  # boards from wall to wall
        x = -11.3 + 22.6 * k / 12
        for z0, z1 in ((-9.1, -2 - 2.5 * (k % 3)), (-1.92 - 2.5 * (k % 3), 5.4)):
            s.poly([(x + 0.04, 0.12, z0), (x + 0.04, 0.12, z1), (x + 1.84, 0.12, z1), (x + 1.84, 0.12, z0)], [(0, 1, 2, 3)], tone(shade(WOOD, 1.35), 0.09))
    lathe(s, (0, 0.13, -1.4), [(5, 0.02), (4.9, 0.12), (3.5, 0.14)], lambda i, k: (METAL, TEAL if i else METAL)[i], 14)
    face_ = [(math.sin(2 * math.pi * (k + 0.5) / 14) * 3.4, 0.33, math.cos(2 * math.pi * (k + 0.5) / 14) * 3.4 - 1.4) for k in range(14)]
    s.poly(face_, [tuple(range(14))], PALE)
    hearth(s, (0, 0, -9.1))
    bed(s, (-8.6, 0, -4.8), BLUE)
    s.box((-5, 1, -8), (2.4, 1.9, 2), WOOD).box((-5, 2.05, -8), (2.7, 0.3, 2.3), METAL)
    table(s, (7.4, 0, -2.2))
    s.box((8.4, 1.5, -8), (5.4, 3, 2), TEAL).box((8.4, 3.15, -7.95), (5.8, 0.35, 2.4), PALE).box((8.4, 7, -8.5), (5.4, 0.3, 1.2), WOOD)
    for k, c in enumerate((CORAL2, PALE, METAL, VIOLET)):
        lathe(s, (6.4 + 1.3 * k, 7.15 if k % 2 else 3.35, -8.4), [(0.35, 0), (0.5, 0.5), (0.25, 1), (0.35, 1.2)], c, 6)
    return s


# ---------------------------------------------------------------- shops
def counter():
    """A long, bowed counter with an apron of petals."""
    s, line = Shape(), [(x * 6.6, 1.2 + 1.2 * (1 - x * x)) for x in np.linspace(-1, 1, 7)]

    def at(q, y):
        return [(x * q, y, z + (q - 1) * 4) for x, z in line] + [(6.6 * q, y, -1.1), (-6.6 * q, y, -1.1)]
    loft(s, [at(1.0, 0.03), at(1, 0.5), at(0.96, 0.55), at(0.96, 3.1), at(1.05, 3.3), at(1.05, 3.8)], lambda i, k: (DEEP, DEEP, tone((TEAL, MINT)[k % 2], 0.05), METAL, WOOD)[i], shade(WOOD, 1.16), DEEP)
    for x, z in line[1:-1]:
        s.cylinder((x, 1.0, z - 0.25), 0.75, 1.5, CORAL2, 6, top=0.25)
    return s


def shelf():
    """Three boards under a round head. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    s.hull([(x, y, z) for x, y in arch(3.6, 9.2, 3, 6) for z in (0.05, 0.35)], TEAL)
    frame(s, arch(3.5, 9.2, 2.9, 6), arch(4.1, 9.2, 3.5, 6), 0.05, 2.3, WOOD, False)
    for y in (2.4, 5.4, 8.4):
        slab(s, (-3.5, 3.5), (y, y + 0.35), (0.3, 2.4), shade(PALE, 0.95))
        slab(s, (-3.5, 3.5), (y - 0.1, y + 0.2), (2.35, 2.6), METAL)
    slab(s, (-3.5, 3.5), (0.05, 2.4), (0.3, 1.9), WOOD)
    return s


def pedestal():
    """A bell turned over to stand on."""
    return lathe(Shape(), (0, 0, 0), [(1.8, 0.03), (1.7, 0.45), (0.75, 1.2), (1.2, 2.5), (1.75, 3.1), (1.75, 3.4)], lambda i, k: (DEEP, METAL, shade(METAL, 1.05), METAL, PALE)[i], 8)


def rack():
    """A stave on the wall with pegs for blades and shields, like music on its lines. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    s.hull([(x, y, z) for x, y in [(5.4, 3), (-5.4, 3), (5.7, 9), (-5.7, 9), (3.2, 11.6), (-3.2, 11.6)] for z in (0.05, 0.4)], DEEP)
    for k in range(4):
        y = 4 + 1.75 * k
        slab(s, (-5.6, 5.6), (y, y + 0.22), (0.35, 0.65), METAL)
    for x in (-3.7, 0, 3.7):
        for d in (-0.55, 0.55):
            s.box((x + d, 9.3, 0.9), (0.24, 0.4, 1.2), PALE)
    s.box((0, 1.4, 0.95), (11, 2.7, 1.8), WOOD).box((0, 2.85, 1.0), (11.4, 0.35, 2.1), PALE)
    return s


def good_sword():
    """Hangs point down from its guard at y = 5."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.55, 5, 0), (0.55, 5, 0), (0, 5, 0.18), (0, 5, -0.18), (-0.45, 1.2, 0), (0.45, 1.2, 0), (0, 0, 0))], 0xE6EBEA)
    s.box((0, 5.15, 0), (2.4, 0.4, 0.5), METAL)
    s.cylinder((0, 5.3, 0), 0.2, 1.3, CORAL, 4)
    return s.cylinder((0, 6.6, 0), 0.4, 0.45, METAL, 6, top=0.2)


def good_shield():
    """A round one that rings when struck. Faces +Z; y = 0 is its lowest point."""
    s, at = Shape(), (0, 1.9)
    s.hull([(x, y, z) for r, z in ((1.9, 0), (1.9, 0.25), (1.2, 0.6)) for x, y in circle(r, 9, at)], TEAL)
    face(s, circle(1.15, 9, at), 0.72, METAL)
    return s.cylinder((0, 1.9, 0.5), 0.7, 0.6, METAL, 6, top=0.25, pitch=90)


def good_flask():
    s = lathe(Shape(), (0, 0, 0), [(0.5, 0), (0.88, 0.5), (0.3, 1.4), (0.26, 1.9)], lambda i, k: (CORAL, CORAL2, PALE)[i], 5)
    return s.cylinder((0, 1.9, 0), 0.36, 0.35, VIOLET, 3)


def good_loaf():
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.95, 0, -0.45), (0.95, 0, -0.45), (-0.95, 0, 0.45), (0.95, 0, 0.45), (-0.7, 0.75, 0), (0.7, 0.75, 0), (-1.15, 0.35, 0), (1.15, 0.35, 0), (0, 0.9, 0))], 0xC58A4C)
    for x in (-0.45, 0.2):
        s.box((x, 0.72, 0), (0.2, 0.24, 0.66), 0xEBD49C, yaw=25)
    return s


def good_scroll():
    s = Shape()
    s.cylinder((-1.0, 0.42, 0), 0.4, 2, 0xEAD9AC, 6, roll=-90)
    s.cylinder((-1.25, 0.42, 0), 0.2, 2.5, METAL, 4, roll=-90)
    return s.cylinder((-0.2, 0.42, 0), 0.5, 0.4, CORAL, 5, roll=-90)


def sign_ring():
    """A brass hoop with a pale back that a sign's figure hangs in. It hangs by two arms from a hall's eave; z = 0 is its back."""
    s = Shape()
    face(s, circle(3.1, 12), 0.2, DEEP)
    face(s, circle(3.1, 12)[::-1], 0.0, DEEP)
    frame(s, circle(3.05, 12), circle(3.8, 12), -0.15, 0.9, lambda i, k: METAL if k % 2 else BRASS2)
    face(s, circle(2.4, 12), 0.4, shade(DEEP, 1.4))
    for x in (-1.6, 1.6):
        s.beam((x, 3.2, 0.1), (x * 0.9, 5.4, -1.6), 0.4, METAL, 4)
    return s


# ---------------------------------------------------------------- workshops, in hall studs, each with its trade's figure over the door
def figure(s, draw):
    one = Shape()
    draw(one)
    return s.add(one, (0, 20.6, 14.0))


def cask(s, at, r, h, c=WOOD):
    return lathe(s, at, [(0.8 * r, 0), (r, 0.3 * h), (r, 0.7 * h), (0.8 * r, h)], lambda i, k: METAL if i == 1 and k % 3 == 0 else tone(c, 0.07), 8)


def crate(s, at, w, c, yaw=0):
    h = w / 2
    s.box((at[0], at[1] + h, at[2]), (w, w, w), c, yaw)
    for y in (0.86,):
        s.box((at[0], at[1] + w * y, at[2]), (w + 0.24, w * 0.14, w + 0.24), shade(c, 0.78), yaw)
    return s


def smith():
    """The founder: a furnace with a horn for a flue, and a great bell fresh from its pit, hung between posts."""
    s = Shape()
    lathe(s, (-9, 0, -7), [(4.2, 0.03), (4.2, 0.9), (3.6, 1.2), (3.9, 5), (3, 7.6), (1.4, 9.2), (1.1, 14), (1.7, 16.2), (2.8, 17.4)], lambda i, k: (DEEP, METAL, tone(STONE, 0.09), tone(STONE, 0.09), tone(BLUSH, 0.08), METAL, BRASS2, METAL)[i], 12)
    one = Shape()
    frame(one, arch(1.7, 1.8, 1.7, 5), arch(2.6, 1.8, 2.6, 5), 2.9, 4.5, PALE, False)
    face(one, arch(1.75, 1.8, 1.75, 5), 4.0, DEEP)
    s.add(one, (-9, 1, -7), 25)
    lathe(s, (3, 0, -5), [(4.4, 0.03), (4.4, 0.8), (3.7, 1.0), (3.6, 0.5)], lambda i, k: (tone(STONE, 0.08), PALE, DEEP)[i], 14)  # pit
    lathe(s, (3, 0, -5), [(2.4, 3.1), (3.2, 2.6), (3.25, 3), (2.5, 4.6), (2.1, 7), (1.7, 8.6), (0.8, 9.4), (0.3, 9.6)], lambda i, k: (DEEP, METAL, shade(METAL, 1.05), shade(METAL, 1.1 if k % 2 else 0.98), BRASS2, METAL, METAL)[i], 12)
    for q in (-1, 1):
        sweep(s, [(3 + q * 5.4, 0.03, -5), (3 + q * 5.0, 7, -5), (3 + q * 3.6, 11.4, -5), (3, 12.4, -5)], [0.75, 0.6, 0.6, 0.6], WOOD, 4)
    s.beam((3, 9.5, -5), (3, 12.2, -5), 0.5, METAL, 6)
    s.cylinder((-3.4, 0.03, 1), 1.2, 2, WOOD, 8, top=1.0)  # anvil
    s.hull([(x - 3.4, y, z + 1) for x, y, z in ((-0.9, 2, -0.6), (0.9, 2, -0.6), (-0.9, 2, 0.6), (0.9, 2, 0.6), (-1.6, 3.6, -0.8), (1.4, 3.6, -0.8), (-1.6, 3.6, 0.8), (1.4, 3.6, 0.8), (2.8, 3.5, 0))], DEEP)
    s.box((10.5, 1.6, -10.2), (7, 3.1, 2.6), WOOD).box((10.5, 3.3, -10.1), (7.4, 0.4, 3), PALE)
    for k in range(3):  # small bells in a row, by note
        lathe(s, (8.2 + 2.2 * k, 3.5, -10), [(1.0 - 0.18 * k, 0), (0.7 - 0.12 * k, 0.8), (0.5 - 0.1 * k, 1.5 - 0.2 * k), (0.1, 1.8 - 0.25 * k)], METAL, 8)

    one = Shape()  # the hammer that knows its work: nobody holds it
    lathe(one, (0, -1.7, 0), [(0.75, 0), (1.05, 0.2), (1.05, 0.8), (0.75, 1.1), (0.75, 2.3), (1.05, 2.6), (1.05, 3.2), (0.75, 3.4)], lambda i, k: (PALE, DEEP, PALE, DEEP, PALE, DEEP, PALE)[i], 14)
    s.add(tilt(one, pitch=90), (3, 7.6, -0.6))
    sweep(s, [(3, 7.0, -0.6), (3.1, 9.5, -0.5), (3.2, 12, -0.2), (3.2, 13.4, 0.1)], [0.3, 0.26, 0.32, 0.4], WOOD, 8, (0, 0, 1))

    def bell(o):
        o.hull([(x, y, z) for x, y in ((-2.3, -1.6), (2.3, -1.6), (-1.6, -0.4), (1.6, -0.4), (-1.3, 1.1), (1.3, 1.1), (0.5, 2.1), (-0.5, 2.1)) for z in (0, 0.5)], METAL)
        o.cylinder((0, -1.9, 0.1), 0.6, 0.7, CORAL, 6, pitch=90)
        for x in (-0.9, 0.9):
            o.box((x, 0.2, 0.55), (0.24, 2.4, 0.3), BRASS2, roll=-8 * x)
    return figure(s, bell)


def carpenter():
    """Makes sound boxes: the belly of a bass as long as a cart, on trestles, and boards waiting their turn."""
    s = Shape()
    outline = [(2.6, 0), (2.9, 1.6), (2.2, 3.2), (1.5, 4.4), (1.9, 5.6), (2.0, 6.8), (1.2, 7.8)]
    body = [(x, z) for x, z in outline] + [(-x, z) for x, z in outline[::-1]]
    body = [(x, z) for x, z in body[::-1]]
    one = Shape()  # laid flat, its neck to the right
    loops = [[(z - 4, y, x) for x, z in body] for y in (3.4, 4.9)]
    bands(one, loops, lambda i, k: shade(CORAL2, 0.62 + 0.05 * (k % 2)))
    one.poly(loops[1], [tuple(range(len(body)))], 0xC98A4A)
    one.poly(loops[0], [tuple(range(len(body)))[::-1]], WOOD)
    for q in (-1, 1):
        one.box((0.6, 5.0, q * 0.9), (1.8, 0.14, 0.24), DEEP, yaw=q * 12)
    one.box((6.2, 4.7, 0), (6, 0.6, 0.8), WOOD).box((-1.6, 5.2, 0), (0.4, 0.7, 2), PALE)
    s.add(one, (-1.5, 0, -2.5))
    for x in (-4.6, 0.6, 4.6):
        for q in (-1, 1):
            s.beam((x, 3.4, -2.5), (x, 0.03, -2.5 + q * 2.2), 0.5, shade(WOOD, 0.8), 4)
    for k in range(6):
        s.hull([(x, y, z + 0.12 * k) for x in (-13.6 + k * 1.3, -12.5 + k * 1.3) for y, z in ((0.03, -9.4), (0.03, -9.8), (12 + k % 3, -11.2), (12 + k % 3, -11.5))], tone((WOOD, STRAW)[k % 2], 0.08))
    s.box((8.4, 1.6, -9.8), (9, 3.1, 3), shade(WOOD, 0.9)).box((8.4, 3.35, -9.7), (9.4, 0.45, 3.4), PALE)
    for k in range(4):  # forks to tune by, in their order
        x, h = 5.6 + 1.8 * k, 3 - 0.45 * k
        for d in (-0.35, 0.35):
            s.box((x + d, 4.6 + h / 2, -9.8), (0.24, h, 0.3), METAL)
        s.box((x, 4.4, -9.8), (0.94, 0.4, 0.3), METAL).box((x, 3.9, -9.8), (0.3, 0.7, 0.3), METAL)
    for k, (x, z) in enumerate(((10.5, -2), (12.2, -3.4), (11.6, 0.2))):
        s.cylinder((x, 0.03, z), 1.0, 2.2 + 1.2 * (k % 2), WOOD, 7)

    x, z = 10.5, -2  # a saw that plays itself: its handle on a stump, bent like a wave, and the bow drawn over its edge
    path = [(x + 0.9 * math.sin(q * 5.2), 2.6 + 7.4 * q, z) for q in np.linspace(0, 1, 11)]
    sweep(s, path, [(0.09, 1.0 - 0.5 * k / 10) for k in range(11)], PALE, 8, (0, 0, 1))
    frame(s, circle(0.42, 10, (x, 2.95)), circle(0.95, 10, (x, 2.95)), z - 0.35, z + 0.35, CORAL2)
    sweep(s, [(x - 3.4, 6.3, z + 1.3), (x - 1.5, 7.2, z + 1.5), (x + 1.5, 7.5, z + 1.5), (x + 3.6, 7.2, z + 1.3)], [0.13, 0.17, 0.18, 0.24], WOOD, 7, (0, 0, 1))
    s.beam((x - 3.3, 6.25, z + 1.2), (x + 3.4, 6.8, z + 1.2), 0.12, PALE, 4)
    s.box((x + 3.4, 6.95, z + 1.25), (0.6, 0.7, 0.34), DEEP)

    def saw(o):
        o.hull([(x, y, z) for x, y in ((-2.6, 0.2), (-2.6, 0.9), (1.2, -0.7), (1.2, 1.4)) for z in (0, 0.3)], PALE)
        for k in range(5):
            o.hull([(-2.3 + k * 0.7 + a, y - k * 0.17, z) for a, y in ((-0.3, 0.2), (0.4, 0.1), (0, -0.6)) for z in (0, 0.3)], PALE)
        frame(o, circle(0.6, 8, (1.9, 0.4)), circle(1.25, 8, (1.9, 0.4)), 0, 0.6, CORAL2)
    return figure(s, saw)


def mason():
    """Cuts stone with a note: a block hangs between two forks and comes apart along their hum."""
    s = Shape()
    lathe(s, (0, 0, -4), [(5, 0.03), (5, 0.7), (4.3, 0.9)], lambda i, k: (STONE, PALE)[i], 14)
    for q in (-1, 1):
        sweep(s, [(q * 1.2, 0.8, -4), (q * 3.6, 1.8, -4), (q * 4.1, 4.4, -4), (q * 4.0, 12, -4)], [0.55, 0.6, 0.55, 0.45], METAL, 4)
        lathe(s, (q * 4.0, 12, -4), [(0.4, -0.2), (0.8, 0.4), (0.2, 1.2)], PALE, 6)
    one = Shape()
    for i in range(2):
        for j in range(2):
            for k in range(2):
                gap = 0.2 + 0.55 * (j == 1 and i + k == 2)
                p = [(-1.05 - gap, 1.05 + gap)[n] for n in (i, j, k)]
                one.box(tuple(p), (2.0, 2.0, 2.0), tone((TEAL, BLUSH, VIOLET)[(i + 2 * j + k) % 3], 0.06), top=0.96)
    s.add(one, (0, 6.4, -4), 30)
    for x, z, w, c in ((-11.6, -9.4, 3.6, STONE), (-8.2, -9.8, 2.6, TEAL), (-11.8, -5.6, 2.6, shade(BLUSH, 0.85)), (-11.4, -9.3, 2.2, VIOLET)):
        y = 3.7 if w == 2.2 else 0.03
        s.box((x, y + w / 2, z), (w, w, w), tone(c, 0.05), 8 * w, top=0.94)
    lathe(s, (10, 0, -8.6), [(2.4, 0.03), (2.2, 2.4), (1.2, 2.6), (1.5, 5), (1.0, 7), (1.5, 9), (0.7, 10.4), (0.9, 11.2), (0.2, 12.2)], lambda i, k: (DEEP, METAL, METAL, METAL, METAL, BRASS2, METAL, METAL)[i], 9)
    s.hull([(10 + x, y, z - 8.6) for x, y, z in ((0.6, 2.5, -1.7), (2.1, 2.4, -1.4), (2.2, 8, -1.6), (0, 10, -1.8), (-1.9, 7, -1.7), (-2, 2.4, -1.4), (0, 3, -2.3))], shade(STONE, 0.9))
    for k, (x, z) in enumerate(((9, -2.6), (11, -1), (7.6, -4.2))):
        s.rock((x, 0.6, z), (1.8, 1.4, 1.6), tone(STONE), k, 9)

    def mallet(o):
        o.box((0, -0.6, 0.25), (0.6, 3.6, 0.5), WOOD, roll=20).box((-0.7, 1.2, 0.35), (3, 1.5, 0.7), PALE, roll=20)
        o.hull([(x, y, z) for x, y in ((0.9, -2.2), (1.5, -2.4), (2.2, 0.4), (1.6, 0.6)) for z in (0, 0.4)], METAL)
    return figure(s, mallet)


# ---------------------------------------------------------------- stores, in hall studs
def crates():
    """A stack for a corner, about 9 by 6. Origin at the middle of its foot."""
    s = Shape()
    crate(s, (-2.6, 0.03, -0.8), 3.6, WOOD, 4)
    crate(s, (1.5, 0.03, -1), 3.4, shade(WOOD, 1.15), -7)
    crate(s, (-0.9, 3.75, -1), 2.8, TEAL, 12)
    cask(s, (4.4, 0.03, 0.4), 1.4, 3.8)
    cask(s, (-3.6, 0.03, 2.4), 1.1, 2.7, shade(WOOD, 0.85))
    return sack(s, (0.8, 0.03, 2.1), 1.3)


def sack(s, at, r=1.2):
    return lathe(s, at, [(0.8 * r, 0), (1.1 * r, 0.5 * r), (0.95 * r, 1.4 * r), (0.35 * r, 1.9 * r), (0.55 * r, 2.3 * r)], lambda i, k: (STRAW, STRAW, shade(STRAW, 0.9), CORAL)[i], 7)


def stalls():
    """Three stalls along the back with round-topped partitions, troughs, hay, and a sign with a horseshoe."""
    s = Shape()
    for x in (-13.4, -4.6, 4.6, 13.4):
        s.hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((0.03, -11.6), (7, -11.6), (7.6, -9.6), (6.4, -5.6), (4.6, -3), (0.03, -2.6))], TEAL)
        lathe(s, (x, 0, -2.4), [(0.8, 0.03), (0.6, 0.6), (0.5, 5), (0.9, 5.4), (0.9, 6), (0.2, 6.8)], lambda i, k: (DEEP, PALE, METAL, METAL, METAL)[i], 6)
    for x in (-9, 0, 9):
        s.hull([(x + a, y, z) for a, z, y in ((-3.2, -11.6, 3), (3.2, -11.6, 3), (-3.2, -9, 3), (3.2, -9, 3), (-2.6, -11.6, 1), (2.6, -11.6, 1), (-2.6, -9.8, 1), (2.6, -9.8, 1))], WOOD)
        for k in range(3):
            s.rock((x - 1.9 + k * 1.8, 3.2, -10.3), (2.2, 1.6, 1.8), tone(STRAW, 0.08), k, 9)
        s.rock((x + 1.4, 0.4, -6), (3.4, 1.1, 2.8), tone(STRAW, 0.06), 9, 10)
    s.rock((-11, 1.4, 2.2), (4, 3.4, 3.4), STRAW, 21, 14)
    s.box((10.8, 1.0, 1.4), (2.2, 2, 5), STONE).box((10.8, 1.95, 1.4), (1.5, 0.2, 4.2), TEAL)

    def shoe(o):
        t = np.radians(np.linspace(-50, 230, 9))
        frame(o, [(math.cos(a) * 1.1, math.sin(a) * 1.25) for a in t], [(math.cos(a) * 2.1, math.sin(a) * 2.25) for a in t], 0, 0.6, PALE, False)
    return figure(s, shoe)


def silo():
    """The grain hangs in a bell turned over, and falls when the bell is rung. Two forks hold it."""
    s = Shape()
    lathe(s, (0, 0, -4), [(0.7, 5.2), (1.4, 5.4), (3.2, 7.2), (4.2, 10.4), (4.8, 13.4), (5.6, 14.6), (5.6, 15.2), (4.8, 15.0), (1, 14.2)], lambda i, k: (METAL, BRASS2, tone(METAL, 0.05), tone(METAL, 0.05), METAL, BRASS2, METAL, STRAW)[i], 11)
    lathe(s, (0, 0, -4), [(4, 0.03), (3.2, 0.9), (1.8, 2.0), (0.4, 3.0), (0.26, 5.3)], lambda i, k: tone(STRAW, 0.07), 10)
    for q in (-1, 1):
        sweep(s, [(q * 7.6, 0.03, -4), (q * 7.2, 6, -4), (q * 6.6, 12, -4), (q * 6.3, 17, -4)], [0.8, 0.6, 0.55, 0.45], PALE, 4)
        s.beam((q * 6.7, 12.6, -4), (q * 4.4, 12.9, -4), 0.6, METAL, 4)
    for x, z, r in ((-11.8, -9.6, 1.6), (-9, -10, 1.4), (-12, -6.4, 1.4), (11.8, -9.6, 1.6), (9, -9.8, 1.3), (12.1, 1.8, 1.4), (-12.2, 2, 1.5)):
        sack(s, (x, 0.03, z), r)

    def wheat(o):
        o.box((0, -0.8, 0.2), (0.3, 3.4, 0.3), LEAF)
        for k in range(3):
            for q in (-1, 1):
                o.hull([(q * x, y + 0.9 * k, z) for x, y in ((0.1, -0.4), (1.3, 0.8), (0.9, 0), (0.3, 0.6)) for z in (0, 0.4)], STRAW)
        o.hull([(x, y, z) for x, y in ((-0.4, 2), (0.4, 2), (0, 3)) for z in (0, 0.4)], STRAW)
    return figure(s, wheat)


# ---------------------------------------------------------------- the inn, at a player's scale inside a hall 1.1 times as large
LOFT, EDGE = 10.6, -4.6  # the gallery's floor and its front edge
INN_IN, INN_BACK = INNER * INN, BACK * INN


def inn_loft():
    """A gallery along the back with three beds, and the inn's sign: a cup under a round moon."""
    s, w = Shape(), INN_IN - 0.15
    slab(s, (-w, w), (LOFT - 0.9, LOFT - 0.05), (INN_BACK + 0.1, EDGE), shade(WOOD, 0.85))
    for k in range(8):
        x = -w + 2 * w * k / 8
        slab(s, (x + 0.05, x + 2 * w / 8 - 0.05), (LOFT - 0.3, LOFT), (INN_BACK + 0.15, EDGE + 0.1), tone(WOOD, 0.07))
    slab(s, (-w, w), (LOFT - 1.3, LOFT - 0.3), (EDGE - 0.4, EDGE + 0.35), METAL)
    for x in (-4.6, 4.6, 15.4):  # posts, clear of the way from the door
        sweep(s, [(x, 0.03, EDGE - 0.4), (x, 6, EDGE - 0.4), (x, LOFT - 1.2, EDGE - 0.4)], [0.55, 0.4, 0.7], PALE, 6)
    x0 = -w + 4.7
    slab(s, (x0, w), (LOFT + 3, LOFT + 3.4), (EDGE - 0.3, EDGE + 0.1), METAL)
    for k in range(10):
        x = x0 + 0.4 + (w - x0 - 0.8) * k / 9
        s.cylinder((x, LOFT, EDGE - 0.1), 0.42, 1.4, (PALE, CORAL2)[k % 2], 4, top=0.16).cylinder((x, LOFT + 1.4, EDGE - 0.1), 0.16, 1.7, PALE, 4)
    for k in range(3):  # along the wall, so that there is a way past them
        bed(s, (-6.4 + 9 * k, LOFT, INN_BACK + 2.6), (BLUE, TEAL, VIOLET)[k], -90)
    one = Shape()
    one.hull([(x, y, z) for x, y in ((-1.7, -2.3), (0.9, -2.3), (1.1, 0.6), (-1.9, 0.6)) for z in (0, 0.5)], METAL)
    one.hull([(x, y, z) for x, y in ((-2, 0.5), (1.2, 0.5), (0.8, 1.3), (-1.6, 1.3)) for z in (0, 0.65)], 0xF3F0E6)
    frame(one, circle(0.6, 8, (1.4, -0.9)), circle(1.05, 8, (1.4, -0.9)), 0, 0.45, METAL)
    one.hull([(x, y, z) for x, y in circle(0.7, 8, (1.6, 2.1)) for z in (0, 0.4)], PALE)
    return s.add(one, (0, 22.7, 15.4))


def inn_stair():
    """Ten steps along the left wall up to the gallery. Solid to the floor."""
    s, run = Shape(), 1.0
    for k in range(10):
        z, y = 5.4 - run * k, LOFT * (k + 1) / 10
        slab(s, (-INN_IN + 0.35, -INN_IN + 4.6), (0.03, y - (0.02 if k == 9 else 0)), (z - run + (0.02 if k < 9 else 0.12), z), tone((WOOD, shade(WOOD, 1.12))[k % 2], 0.04))
        slab(s, (-INN_IN + 0.3, -INN_IN + 4.75), (y - 0.3, y + 0.03), (z - 0.22, z + 0.12), METAL)
    return s


def inn_bar():
    """The bar and its casks under the gallery, and the hearth on the right wall."""
    s = Shape()
    one = Shape()
    line = [(x * 6, 1.0 + 0.8 * (1 - x * x)) for x in np.linspace(-1, 1, 7)]

    def at(q, y):
        return [(x * q, y, z) for x, z in line] + [(6 * q, y, -1), (-6 * q, y, -1)]
    loft(one, [at(1, 0.03), at(1, 3.2), at(1.06, 3.3), at(1.06, 3.9)], lambda i, k: ((TEAL, MINT)[k % 2], METAL, WOOD)[i], shade(WOOD, 1.15), DEEP)
    for x in (-3.4, 0.6, 3):
        lathe(one, (x, 3.9, 0.3), [(0.35, 0), (0.45, 0.8), (0.4, 0.85)], METAL, 6)
    s.add(one, (6.4, 0, -7.4))
    for k in range(4):
        x = 2 + 3.2 * k
        s.cylinder((x, 5.8, INN_BACK + 0.2), 1.4, 2.4, tone(WOOD), 9, pitch=90)
        s.box((x, 4.9, INN_BACK + 2.8), (0.3, 0.6, 0.6), METAL)
    s.box((6.8, 3.9, INN_BACK + 1.3), (13.4, 0.5, 2.4), PALE).box((6.8, 1.9, INN_BACK + 1.1), (13, 3.6, 1.8), WOOD)
    hearth(s, (INN_IN - 0.25, 0, 0.6), -90)
    for k in range(3):  # coats and a horn on the wall under the gallery's left end
        s.box((-9 + 2.4 * k, 5.4, INN_BACK + 0.5), (1.6, 3.4, 0.7), (BLUE, CORAL, VIOLET)[k], top=0.6)
    s.box((-6.6, 7.4, INN_BACK + 0.4), (7.4, 0.4, 0.6), METAL)
    return s.box((-6.6, 1.2, INN_BACK + 1.3), (7, 0.5, 2), WOOD).box((-6.6, 0.5, INN_BACK + 1.2), (5.6, 0.95, 1.2), DEEP)


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_bellmeadow_houses")
    kit.mesh("BH_TERRACE", terrace(14, 12, 4, True))
    kit.mesh("BH_TERRACE_HALL", terrace(18, YARD, 3, False))
    kit.mesh("BH_STEPS", steps(11, 7, 1.15, 1.75, 1.0))
    kit.mesh("BH_STEPS_WIDE", steps(26, 8, 1.1, 1.75, 1.6))
    kit.mesh("BH_CROOK", crook())
    kit.mesh("BH_TINE", tine())
    kit.mesh("BH_BELL", brass_bell(), solid=False, anim="Sway")
    kit.mesh("BH_CHIMES", chimes(), solid=False, anim="Sway")
    for name, make in dict(ROUND=round_home, TWIN=twin_home, TALL=tall_home).items():
        body, light = make()
        kit.mesh(f"BH_{name}", body)
        kit.mesh(f"BH_{name}_GLOW", light, solid=False, effect="Glow")
        kit.fit(f"BH_{name}", f"BH_{name}_GLOW")
    for name, c in ROUND_ROOFS.items():
        kit.mesh(f"BH_ROOF_{name}", crown(bell_roof(BELL, round_at(10.5), 9.6, c), 9.6, 1.2))
    for name, c in dict(BLUE=BLUE, TEAL=TEAL).items():
        kit.mesh(f"BH_HAT_{name}", crown(bell_roof(HAT, round_at(10.9), 11, c), 11, 1.1))
    kit.mesh("BH_GARDEN", garden(), solid=False)
    kit.mesh("BH_CLUMP", clump(), solid=False)
    kit.mesh("BH_CURL_GLOW", curl(), solid=False, anim="Pulse")
    kit.mesh("BH_CAN", watering_can(), solid=False, anim="Float")
    kit.mesh("BH_CAT", cat_in_bell())
    kit.mesh("BH_WASHING", washing_tune(), solid=False)
    kit.mesh("BH_BELLFLOWER", bellflower(), solid=False, anim="Foliage")

    for name, c in dict(CREAM=CREAM, LILAC=LILAC).items():
        kit.mesh(f"BH_HALL_SIDE_{name}", hall_side(c))
    kit.mesh("BH_HALL_BACK", hall_back())
    kit.mesh("BH_HALL_HEAD", hall_head())
    kit.mesh("BH_HALL_GLOW", hall_glow(), solid=False, effect="Glow")
    for name, c in HALL_ROOFS.items():
        kit.mesh(f"BH_HALL_ROOF_{name}", hall_roof(c))
    body, light = bay()
    kit.mesh("BH_BAY", body)
    kit.mesh("BH_BAY_GLOW", light, solid=False)
    kit.fit("BH_BAY", "BH_BAY_GLOW")
    kit.mesh("BH_DOOR", leaf())
    kit.mesh("BH_ROOM", room())
    kit.mesh("BH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")

    kit.mesh("BH_COUNTER", counter())
    kit.mesh("BH_SHELF", shelf())
    kit.mesh("BH_PEDESTAL", pedestal())
    kit.mesh("BH_RACK", rack())
    kit.mesh("BH_SIGN", sign_ring(), solid=False)
    for name, make in dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, LOAF=good_loaf, SCROLL=good_scroll).items():
        kit.mesh(f"BH_GOOD_{name}", make(), solid=False)
    for name, make in dict(SMITH=smith, CARPENTER=carpenter, MASON=mason, CRATES=crates, STALLS=stalls, SILO=silo).items():
        kit.mesh(f"BH_{name}", make())
    kit.mesh("BH_INN_LOFT", inn_loft())
    kit.mesh("BH_INN_STAIR", inn_stair())
    kit.mesh("BH_INN_BAR", inn_bar())
    kit.mesh("BH_INN_TABLE", table(Shape(), (0, 0, 0), 2.3, 3))

    for y in range(3):
        for x in range(3):
            kit.show("BH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.3 - 2.3, 2.77 + 3 * y, 1.35), (2.1, 2.5, 2))
    for x in range(3):
        kit.show("BH_RACK", f"HOOK_{x + 1}", (x * 3.7 - 3.7, 4.3, 1.0), (3.4, 7, 1.2), kind="wall")
    kit.show("BH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 4, 3))
    for x in range(4):
        kit.show("BH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0.3), (2.8, 3, 2.2))

    village(kit)
    kit.free(*kit.meshes)  # every floor is set from the ground under its lot, on a terrace that goes below it
    kit.finish()


ROUND_ROOFS = dict(GREEN=GREEN, BLUE=BLUE, VIOLET=VIOLET)
HALL_ROOFS = dict(GREEN=GREEN, BLUE=BLUE, TEAL=TEAL, VIOLET=VIOLET)


def lots():
    return json.loads((ROOT / "assets/source/world/continent/bellmeadow.json").read_text(encoding="utf-8"))["lots"]


def spot(r, x, z):
    p = turn((x, 0, z), r["yaw"])
    return r["at"][0] + p[0], r["at"][1] + p[2]


def floor_of(r):
    """Just over the highest ground under the lot and at its door, and no more than a step or so under a street that lies higher."""
    w, d = r["wide"] / 2, r["deep"] / 2
    return max(r["door"], r["high"], *(ground(*spot(r, x, z)) for x in np.linspace(-w, w, 13) for z in np.linspace(-d, d, 11)), ground(*spot(r, 0, d + 6)) - 1.4) + 0.25


def on(kit, r):
    """Put a mesh on a lot: x along its front, z towards the street, both from its middle."""
    def put(mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        return kit.place(mesh, *spot(r, x, z), r["yaw"] + yaw, y=r["floor"] + up, scale=round(scale, 4))
    return put


def ahead(put, by):
    """The same as put, but everything stands a little nearer the street."""
    return lambda mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0: put(mesh, x, up, z + by, yaw, scale)


def look(kit, name, r, eye_, to):
    """A review picture between two points of a lot."""
    pts = []
    for x, up, z in (eye_, to):
        a, b = spot(r, x, z)
        pts.append((a, r["floor"] + up, b))
    kit.view(name, *pts)


def stock(kit, mesh, skip=()):
    """Stand-ins on the host placed last. The game later puts real items in the same slots."""
    host = next(k for k in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[k]["mesh"]])
    p = kit.placements[host]
    kit.meshes[mesh]["stand_in"] = True
    for slot, spec in kit.meshes[p["mesh"]]["slots"].items():
        if slot not in skip:
            q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
            kit.place(mesh, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=p["scale"])
            kit.placements[-1].update(of=host, slot=slot)


def flight(kit, r, mesh, wide, d, scale=1.0, x=0.0):
    """Steps from a terrace's edge at d, only where the street lies lower than one step under the floor."""
    if max(r["floor"] - ground(*spot(r, x + e, d + q)) for e in (-wide / 2, 0, wide / 2) for q in (0.5, 3)) > 1.0:
        on(kit, r)(mesh, x, 0, d, scale=scale)


def hall(kit, r, k, roof, side, back=0.0):
    """The shell that every hall shares, k times its drawn size, moved back a little."""
    put = on(kit, r)
    under = min(r["wide"] / 36, r["deep"] / 2 / YARD) if r["kind"] != "home" else 1
    if r["kind"] == "home":
        put("BH_TERRACE", scale=r["wide"] / 28)
        flight(kit, r, "BH_STEPS", 9, 12 * r["wide"] / 28)
    else:
        put("BH_TERRACE_HALL", scale=under)
        flight(kit, r, "BH_STEPS_WIDE", 24 * under, YARD * under, under)
    put("BH_HALL_BACK", 0, 0, back + BACK * k, 180, k)
    for q in (-1, 1):
        put(f"BH_HALL_SIDE_{side}", q * INNER * k, 0, back - 1.5 * k, 90 * q, k)
        put("BH_TINE", q * 17.15 * k, 0, back - 6.6 * k, 0 if q > 0 else 180, k)
    put("BH_HALL_HEAD", 0, 0, back, scale=k)
    put("BH_HALL_GLOW", 0, 0, back, scale=k)
    put(f"BH_HALL_ROOF_{roof}", 0, (HIGH + GAP) * k, back, scale=k)
    put("BH_BELL", 0, (HIGH + GAP + RISE + 7.4) * k, back - 0.7 * k, scale=k)
    return put


def front(put, k, back=0.0, swing=78):
    """Two bays and an open pair of doors in a hall's front."""
    for q in (-1, 1):
        put("BH_BAY", q * (INNER + DOOR) / 2 * k, 0, back + 7.1 * k - 0.05, scale=k)
        put("BH_DOOR", q * (DOOR - 0.05) * k, 0, back + 7.0 * k, (180 + swing) if q > 0 else -swing + 0, k)


SHOPS = {  # what stands inside, in shop studs: (mesh, x, z, yaw, goods), then what lies on the counter
    "Weapons": ([("RACK", -5.9, -9.4, 0, "SWORD"), ("RACK", 5.9, -9.4, 0, "SWORD"), ("PEDESTAL", -9, -1, 0, "SHIELD"), ("PEDESTAL", 9, -1, 0, "SHIELD")], None, "SWORD"),
    "Armour": ([("RACK", 0, -9.4, 0, "SHIELD"), ("PEDESTAL", -9, -7, 0, "SHIELD"), ("PEDESTAL", 9, -7, 0, "SHIELD"), ("PEDESTAL", -9.2, -1.4, 0, "SHIELD"), ("PEDESTAL", 9.2, -1.4, 0, "SHIELD")], None, "SHIELD"),
    "Potions": ([("SHELF", -4.4, -9.4, 0, "FLASK"), ("SHELF", 4.4, -9.4, 0, "FLASK"), ("PEDESTAL", -9.2, -3, 0, "FLASK"), ("PEDESTAL", 9.2, -3, 0, "FLASK")], "FLASK", "FLASK"),
    "Food": ([("SHELF", -4.4, -9.4, 0, "LOAF"), ("SHELF", 4.4, -9.4, 0, "LOAF"), ("PEDESTAL", -9.2, -3, 0, "LOAF"), ("PEDESTAL", 9.2, -3, 0, "LOAF")], "LOAF", "LOAF"),
    "Maps": ([("SHELF", -4.4, -9.4, 0, "SCROLL"), ("SHELF", 4.4, -9.4, 0, "SCROLL"), ("PEDESTAL", -9.2, -3, 0, "SCROLL"), ("PEDESTAL", 9.2, -3, 0, "SCROLL")], "SCROLL", "SCROLL"),
}
SIGNS = dict(SWORD=(0.8, -3.0), SHIELD=(1.25, -2.4), FLASK=(1.75, -1.95), LOAF=(2.1, -0.9), SCROLL=(2.0, -0.9))  # size and drop of the figure


def shop(kit, r, roof, side):
    put, k = ahead(hall(kit, r, SHOP, roof, side, 0.6), 0.6), SHOP
    fittings, on_top, sign = SHOPS[r["name"]]
    size, drop = SIGNS[sign]
    put("BH_SIGN", 0, 21.0 * k, 13.1 * k, scale=0.85)
    put(f"BH_GOOD_{sign}", 0, 21.0 * k + drop, 13.1 * k + 0.9, scale=size)
    put("BH_COUNTER", 0, 0, 3.6)
    if on_top:
        stock(kit, f"BH_GOOD_{on_top}")
    for mesh, x, z, yaw, goods in fittings:
        put(f"BH_{mesh}", x, 0, z, yaw)
        stock(kit, f"BH_GOOD_{goods}")


def craft(kit, r, roof, side):
    put = hall(kit, r, CRAFT, roof, side, -1)
    put(f"BH_{r['name'].upper()}", 0, 0, -1, scale=CRAFT)
    put("BH_SIGN", 0, 20.6 * CRAFT, 13.1 * CRAFT - 1, scale=0.95)
    if r["name"] == "Carpenter":
        put("BH_CURL_GLOW", 13.6 * CRAFT, 4.6 * CRAFT, -0.8 * CRAFT - 1, scale=0.8)
    if r["name"] == "Smith":
        put("BH_CURL_GLOW", 3.1 * CRAFT, 9.0 * CRAFT, -0.5 * CRAFT - 1, scale=0.9)
        a = math.radians(25)
        put("BH_FIRE_GLOW", (-9 + math.sin(a) * 4.3) * CRAFT, 1.3, (-7 + math.cos(a) * 4.3) * CRAFT - 1, 25)


def store(kit, r, roof, side):
    put = hall(kit, r, STORE, roof, side)
    put("BH_SIGN", 0, 20.6 * STORE, 13.1 * STORE, scale=0.9)
    if r["name"] == "Stables":
        put("BH_STALLS", scale=STORE)
    elif r["name"] == "Granary":
        put("BH_SILO", scale=STORE)
    else:
        put("BH_CRATES", 0, 20.0 * STORE - 1.1, 13.1 * STORE + 0.7, scale=0.42)  # its own goods for a sign
        for x, z, yaw, size in ((-7.4, -6.2, 6, 1.1), (6.8, -6.6, 190, 1.15), (-8.4, 1.6, 95, 0.95), (8.6, 1.2, -80, 0.9)):
            put("BH_CRATES", x, 0, z, yaw, size)


def inn(kit, r, roof, side):
    put = ahead(hall(kit, r, INN, roof, side, 0.5), 0.5)
    front(put, INN)
    for mesh in ("LOFT", "STAIR", "BAR"):
        put(f"BH_INN_{mesh}")
    put("BH_SIGN", 0, 20.6 * INN, 13.1 * INN)
    for x, z, yaw in ((-5.6, -1.4, 0), (5.0, -0.6, 40)):
        put("BH_INN_TABLE", x, 0, z, yaw)
    put("BH_FIRE_GLOW", INN_IN - 1.6, 0.6, 0.6, -90)
    for x in (-1, 1):
        put("BH_CHIMES", x * 12.4, 16.4, 12.6)
    put("BH_GARDEN", 13, 0, 11.8, 0, 0.6)
    put("BH_WASHING", -13.0, 0, 13.4)


def cottage(kit, r, shape, n):
    """A closed home, its roof, what the roof hangs from, and a garden that differs from door to door."""
    put, size = on(kit, r), r["wide"] / 28
    put("BH_TERRACE", scale=size)
    flight(kit, r, "BH_STEPS", 9, 12 * size, x=-3.6 if shape == "TWIN" else 0.0)
    names, other = list(ROUND_ROOFS), -1 if n % 2 else 1
    a, b = names[n % 3], names[(n + 1 + n // 3 % 2) % 3]
    if shape == "ROUND":
        z = -1.6
        put("BH_ROUND", 0, 0, z)
        put(f"BH_ROOF_{a}", 0, 15.4, z)
        put("BH_CROOK", 0, 2.7, z)
        put("BH_BELL", 0, 32.7, z, scale=0.95)
        put("BH_CHIMES", 4.4, 12.4, z + 12.2)
    elif shape == "TWIN":
        for (x, z, q, high), c in ((TWIN_A, a), (TWIN_B, b)):
            put(f"BH_ROOF_{c}", x, high + 1.5, z, scale=(q + 1.7) / 10.5)
        put("BH_TWIN")
        put("BH_CROOK", TWIN_A[0], 2.6, TWIN_A[1], -100.6, 0.93)  # its foot behind the passage
        put("BH_BELL", TWIN_A[0], 30 * 0.93 + 2.6, TWIN_A[1], scale=0.78)
        put("BH_BELL", TWIN_B[0], TWIN_B[3] + 13.3, TWIN_B[1], scale=0.75)
        put("BH_CHIMES", TWIN_A[0] + 4.4, 12.4, TWIN_A[1] + TWIN_A[2] + 3.4)
    else:
        z = -1.0
        put("BH_TALL", 0, 0, z)
        put(f"BH_HAT_{('BLUE', 'TEAL')[n % 2]}", 0, 23.6, z)
        put("BH_BELL", 0, 41.4, z, scale=0.95)
        for q in (-1, 1):
            put("BH_TINE", q * 12.2, 0, z, 0 if q > 0 else 180, 1.02)
        put("BH_CHIMES", 4.4, 12.4, z + 10.4)
    if shape == "TWIN":
        put("BH_GARDEN", 8.0, 0, 8.7, 4, 0.9)
        put("BH_BELLFLOWER", 1.8, 0, 3.6, 90 * n)
    else:
        if (shape, n) == ("TALL", 1):
            put("BH_CAT", other * 9.2, 0, 6.6, other * 20, 0.85)
        else:
            put("BH_GARDEN", other * 9.3, 0, 7.7, other * 35, 0.85)
        if shape == "ROUND" and n % 3 == 0:
            put("BH_CAN", other * 8.4, 3.2, 8.2, 180 if other > 0 else 0, 0.85)
            put("BH_CURL_GLOW", other * 12.6, 9.8, 8.2, scale=0.75)
        put("BH_BELLFLOWER", -other * 10.4, 0, 7.2, 77 * n, 0.95)


def long_home(kit, r, roof, side):
    """A home that can be entered."""
    put, k = hall(kit, r, HOME, roof, side, -0.4), HOME
    front(put, k, -0.4)
    put("BH_ROOM", 0, 0, -0.4)
    put("BH_FIRE_GLOW", 0, 0.55, -8.1)
    put("BH_CHIMES", 4.6, 12.6, 9.0)
    put("BH_GARDEN", -8.0, 0, 9.3, -3, 0.72)
    put("BH_BELLFLOWER", 10.2, 0, 8.6, 40, 0.8)


def village(kit):
    found = lots()
    for r in found:
        r["floor"] = floor_of(r)
    homes = [r for r in found if r["kind"] == "home"]
    for r in sorted(homes, key=lambda r: r["high"] - r["low"])[:max(1, round(len(homes) / 6))]:
        r["shape"] = "LONG"  # the most level lots, so that the rooms are easy to walk into
    left = [r for r in homes if "shape" not in r]
    quota = dict.fromkeys(("ROUND", "TWIN", "TALL"), math.ceil(len(left) / 3))
    for r in left:  # unlike the two nearest homes
        near = [q.get("shape") for q in sorted(homes, key=lambda q: math.dist(q["at"], r["at"]))[1:4]]
        used = {s: sum(q.get("shape") == s for q in homes) for s in quota}
        r["shape"] = min((s for s in quota if used[s] < quota[s]), key=lambda s: (near.count(s), used[s] / quota[s]))
    roofs, count = list(HALL_ROOFS), dict.fromkeys(("ROUND", "TWIN", "TALL", "LONG"), 0)
    for n, r in enumerate([r for r in found if r["kind"] != "home"]):
        dict(shop=shop, craft=craft, store=store, inn=inn)[r["kind"]](kit, r, roofs[(n * 3 + 1) % 4], ("CREAM", "LILAC")[n % 2])
    for r in homes:
        n, count[r["shape"]] = count[r["shape"]], count[r["shape"]] + 1
        if r["shape"] == "LONG":
            long_home(kit, r, roofs[(n + 2) % 4], ("LILAC", "CREAM")[n % 2])
        else:
            cottage(kit, r, r["shape"], n)
    for n, r in enumerate(found):  # the meadow climbs up to every terrace
        w, d = r["wide"] / 2 + 0.3, r["deep"] / 2 + 0.3
        for k, (x, z, yaw) in enumerate(((-w, d * 0.62, -90), (w, d * 0.7, 90), ((-w, -d * 0.5, -90), (w, -d * 0.4, 90), (w * 0.3, -d, 180))[n % 3])):
            p = spot(r, x, z)
            if any(abs(e[0]) < q["wide"] / 2 + 2.4 and abs(e[2]) < q["deep"] / 2 + 2.4 for q in found if q is not r for e in [turn((p[0] - q["at"][0], 0, p[1] - q["at"][1]), -q["yaw"])]):
                continue  # a neighbour's ground
            kit.place("BH_CLUMP", *p, r["yaw"] + yaw + 9 * ((n + k) % 3 - 1), scale=(1.0, 1.15, 0.9)[(n + k) % 3])
    print("SHAPES", count, flush=True)
    views(kit, found)


def views(kit, found):
    """Pictures from where players walk, each at the lot of its kind with the clearest view."""
    def clear(r, x, z):
        return min(math.dist(spot(r, x, z), q["at"]) for q in found if q is not r)
    kinds = {}
    for r in found:
        kinds.setdefault((r["name"] if r["kind"] != "home" else r["shape"]).lower(), []).append(r)
    for name, some in kinds.items():
        d = some[0]["deep"] / 2
        if some[0]["kind"] == "shop":
            look(kit, f"shop_{name}", some[0], (4, 5, d + 16), (0, 11, 0))
        elif some[0]["kind"] in ("craft", "store"):
            look(kit, name, some[0], (-4, 5.5, d + 18), (0, 12, 0))
        elif some[0]["kind"] == "home":
            r = max(some, key=lambda r: clear(r, -11, d + 17))
            look(kit, f"home_{name}", r, (-11, 7, d + 17), (0, 15, 0))
            if name == "long":
                look(kit, "long_room", r, (2.5, 6.5, 7), (-2, 4, -8))
            else:
                r = max(some, key=lambda r: clear(r, 24, -30))
                look(kit, f"back_{name}", r, (24, 16, -30), (0, 12, 0))
        else:
            look(kit, "inn", some[0], (-14, 6, d + 24), (0, 18, 0))
            look(kit, "inn_room", some[0], (1, 7, 7), (-1, 6, -10))
            look(kit, "inn_up", some[0], (14.5, LOFT + 6, -6.2), (-8, LOFT + 1.5, -9))
    look(kit, "story_tune", kinds["inn"][0], (-17, 5.5, 27), (-13, 4, 12))
    look(kit, "story_hammer", kinds["smith"][0], (-3, 6, 12), (3, 7, -4))
    look(kit, "story_saw", kinds["carpenter"][0], (5, 6, 11), (9.5, 6, -3))
    look(kit, "story_can", kinds["round"][0], (13, 7, 24), (6, 6, 6))
    look(kit, "story_cat", kinds["tall"][1], (-10, 6, 21), (-8, 3, 6))
    p = kinds["potions"][0]
    look(kit, "over_counter", p, (2, 6, 8.5), (-1, 5, -9))
    s = max(found, key=lambda r: r["high"] - r["low"])
    look(kit, "steep", s, (max((-40, 40), key=lambda x: clear(s, x, 8)), 8, 8), (0, 4, 0))
    x, z = (float(np.mean([r["at"][k] for r in found if r["kind"] == "shop"])) for k in (0, 1))
    y = float(np.mean([r["floor"] for r in found]))
    kit.view("street", (x + 60, y + 24, z + 50), (x - 40, y + 5, z - 50))
    kit.view("air", (x + 210, y + 130, z + 130), (x - 10, y - 20, z - 60))


if __name__ == "__main__":
    main()
