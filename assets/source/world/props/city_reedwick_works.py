"""Reedwick's shared works: the ring of standing water, the lily bridge at its gate, the Heron lantern, the floating market green, the
boardwalks between the clusters of houses, and the lamps, reeds and lilies along them. The houses are city_reedwick_houses.py.

What is abnormal here is water that keeps still on edge. It stands in sheets round the village, lilies grow on its upright face, and
rings spread on it as if rain fell sideways. People light it from below: a lamp here is a bowl of light at the foot of a tall reed, and
a leaf overhead catches what rises. Everything tall is thin and ends in the bent neck of a heron.

Every position comes from continent/reedwick.json, continent/places.json (roads) and the land itself. Pieces face +Z: outwards on the
ring, towards the road for lamps, towards the arrival place for the landmark and the market. Local y = 0 is the ground a piece stands on.
"""
import heapq, json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from town_wayhaven import lathe, shade

C = TOWNS["reedwick"]
PALE, WALLS, ROOFS, FOOT, STONE, METAL, ACCENT, DEEP, WOOD, LIGHT = (C[k] for k in ("PALE", "WALLS", "ROOFS", "FOOT", "STONE", "METAL", "ACCENT", "DEEP", "WOOD", "LIGHT"))
WATER = (DEEP, 0x24565A, 0x2F7374, 0x4A9790, 0x9CCDBD)  # still water from its foot to its lip; the last is the bright edge
LEAF = (0x4E7A3C, 0x5E8B45, 0x3F6B45)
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


def plume(s, a, b, wide, out, color, thick=0.35):
    """A long feather from root to point, broadest a little before the middle, with a raised quill side."""
    a, b, out = (np.array(v, float) for v in (a, b, out))
    side = np.cross(b - a, out)
    side /= np.linalg.norm(side)
    out = out / np.linalg.norm(out) * thick
    m = a + (b - a) * 0.42 + out * 0.9
    return s.hull([a - side * wide * 0.28, a + side * wide * 0.28, m - side * wide / 2, m + side * wide / 2, m + out, a + out, b], color)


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


def bloom(r, color=ACCENT):
    """Open petals, each two bright faces, round a yellow heart."""
    s, n = Shape(), 8
    for k in range(n):
        a, h = 2 * math.pi * k / n, 0.62 if k % 2 else 0.4
        d, e = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        c = tone(color[k % 2], 0.05)
        s.poly([(0, 0.05 * r, 0), d * r * 0.5 + e * r * 0.32 + (0, r * h * 0.6, 0), d * r * 0.5 - e * r * 0.32 + (0, r * h * 0.6, 0), d * r + (0, r * h, 0), d * r * 0.5 + (0, r * h * 0.22, 0)],
               [(0, 1, 4), (0, 4, 2), (4, 1, 3), (4, 3, 2), (0, 2, 3, 1)][:4] + [(0, 2, 3), (0, 3, 1)], [c, shade(c, 0.9), shade(c, 1.1), c, shade(c, 0.8), shade(c, 0.8)])
    return s.cylinder((0, 0.1 * r, 0), 0.2 * r, 0.42 * r, 0xD9B23F, 4, top=0)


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


# ---------------------------------------------------------------- standing water
def tint(v):
    """Colour of upright water this far up it."""
    k = 0 if v < 0.14 else 1 if v < 0.4 else 2 if v < 0.72 else 3
    return tone(WATER[k], 0.05)


def swell(x, y, k=0.0):
    return 0.3 * math.sin(0.55 * x + 0.35 * y + k) + 0.22 * math.sin(0.9 * y - 0.3 * x + 2 * k)


def sheet(s, x, low, top, nx, ny, thick=0.8, at=None, phase=0.0, foot=None):
    """Water standing between x[0] and x[1], from low up to top(x), with a bright lip. at bends it: (x, y, z) to a point. foot(x) gives it a
    lower edge that is not level."""
    at, foot = at or (lambda a, b, c: (a, b, c)), foot or (lambda a: low)
    cols, rows, pts = np.linspace(*x, nx + 1), [*np.linspace(0, 0.94, ny), 1.0], []
    for q in (1, -1):
        for v in rows:
            for a in cols:
                y = foot(a) + (top(a) - foot(a)) * v
                pts.append(at(a, y, swell(a, y, phase) * (1 - 0.6 * v) + q * thick / 2 * (1.35 if v == 1 or 0.9 < v < 1 else 1)))
    m, n, faces, c = nx + 1, (nx + 1) * (ny + 1), [], []
    for j in range(ny):
        for i in range(nx):
            a, b = j * m + i, (j + 1) * m + i
            color = WATER[4] if j == ny - 1 else None
            front = [(a, a + 1, b + 1), (a, b + 1, b)] if (i + j) % 2 else [(a, a + 1, b), (a + 1, b + 1, b)]
            for f in front:
                faces += [f, tuple(n + k for k in f[::-1])]
                c += [color or tint((j + 0.5) / ny)] * 2
        for a, b in ((j * m, (j + 1) * m), ((j + 1) * m + nx, j * m + nx)):
            faces.append((a, b, n + b, n + a))
            c.append(WATER[3])
    for i in range(nx):
        a, b = ny * m + i, i
        faces += [(a, a + 1, n + a + 1, n + a), (b + 1, b, n + b, n + b + 1)]
        c += [WATER[4], WATER[4] if foot(0) != low else WATER[1]]
    return s.poly(pts, faces, c)


def moon(s, wide, low, high, hole, thick=0.8, n=18, z=0.0):
    """Standing water with a round window in it: hole is (x, y, radius)."""
    hx, hy, hr = hole
    half, faces, c, pts = wide / 2, [], [], []
    fractions = (0, 0.12, 0.55, 1)
    around = [2 * math.pi * k / n for k in range(n)]
    for x, y in ((-half, low), (half, low), (-half, high), (half, high)):  # one spoke runs exactly into each corner
        a = math.atan2(x - hx, y - hy) % (2 * math.pi)
        around[min(range(n), key=lambda k: abs((around[k] - a + math.pi) % (2 * math.pi) - math.pi))] = a
    for q in (1, -1):
        for f in fractions:
            for k in range(n):
                a = around[k]
                d = np.array((math.sin(a), math.cos(a)))
                far = min((half - hx * np.sign(d[0])) / abs(d[0]) if abs(d[0]) > 1e-6 else 1e9, ((high - hy) if d[1] > 0 else (hy - low)) / abs(d[1]) if abs(d[1]) > 1e-6 else 1e9)
                p = np.array((hx, hy)) + d * (hr + (far - hr) * f)
                pts.append((p[0], p[1], z + swell(*p) * (0.3 + 0.7 * f) + q * thick / 2 * (1.5 if f < 0.05 else 1)))
    m = n * len(fractions)
    for j in range(len(fractions) - 1):
        for k in range(n):
            a, b = j * n + k, j * n + (k + 1) % n
            y = (pts[a][1] + pts[b + n][1]) / 2
            color = WATER[4] if j == 0 else tint((y - low) / (high - low))
            for f in ((a, a + n, b + n), (a, b + n, b)):
                faces += [f, tuple(m + i for i in f[::-1])]
                c += [color, color]
    for k in range(n):
        a, b, o = k, (k + 1) % n, (len(fractions) - 1) * n
        faces += [(b, m + b, m + a, a), (o + a, m + o + a, m + o + b, o + b)]
        c += [WATER[4], WATER[4]]
    return s.poly(pts, faces, c)


def ripple(s, x, y, r, z=0.45, at=None, sides=10, faces=(1,), wide=0.32):
    """A ring spreading on the upright face."""
    at = at or (lambda a, b, c: (a, b, c))
    for q in faces:
        pts, quads = [], []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            for e, up in ((-wide, -0.5), (0, 0.42), (wide, -0.5)):
                px, py = x + math.sin(a) * (r + e), y + math.cos(a) * (r + e)
                pts.append(at(px, py, q * (z + up) + swell(px, py) * 0.7))
        for k in range(sides):
            a, b = 3 * k, 3 * ((k + 1) % sides)
            quads += [(a, a + 1, b + 1, b)[::q], (a + 1, a + 2, b + 2, b + 1)[::q]]
        s.poly(pts, quads, [WATER[4], WATER[3]] * sides)
    return s


def climbing(s, x, y, r, q=1, z=0.75, flower=False, at=None):
    """A lily leaf that lies on an upright face."""
    p = (at or (lambda a, b, c: (a, b, c)))(x, y, q * z)
    turned = math.degrees(math.atan2(p[0], p[2])) if at else (0 if q > 0 else 180)
    tip(s, leaf_pad(r, start=rng.uniform(0, 6)), p, yaw=turned, pitch=90)
    if flower:
        o = np.array(turn((0, 0, 0.3), turned))
        tip(s, bloom(r * 0.62), np.array(p) + o, yaw=turned, pitch=90)
    return s


# ---------------------------------------------------------------- lanterns
def lantern():
    """Hangs from y = 0; open below, where the light is."""
    s = Shape().beam((0, 0, 0), (0, -1.6, 0), 0.18, FOOT, 3)
    lathe(s, (0, 0, 0), [(1.95, -2.8), (0.3, -1.2)], lambda i, k: (METAL, ROOFS[2], shade(ROOFS[2], 1.15))[k % 3], 6)
    for k in range(3):
        a = 2 * math.pi * k / 3
        s.hull([(math.sin(a) * 1.6 + 0.12, -2.7, math.cos(a) * 1.6), (math.sin(a) * 1.6 - 0.12, -2.7, math.cos(a) * 1.6), (math.sin(a) * 1.3, -2.7, math.cos(a) * 1.3), (math.sin(a) * 0.9, -5.9, math.cos(a) * 0.9)], METAL)
    return s.hull([(math.sin(a) * 1.0, -5.6, math.cos(a) * 1.0) for a in (0, 1.26, 2.51, 3.77, 5.03)] + [(0, -7.4, 0)], METAL)


def lantern_light():
    return lathe(Shape(), (0, 0, 0), [(0.62, -5.35), (1.15, -4.3), (0.8, -2.9)], lambda i, k: shade(WARM, (1.1, 0.9)[i]), 6)


def neck_post(s, high, reach, k=1.0, color=PALE, sides=7):
    """A tall thin post that bends like a heron's neck towards +Z and holds its beak out at reach. Returns where a lantern hangs."""
    path = curve([(0, 0, 0), (0, high * 0.4, -0.25 * reach), (0, high * 0.72, 0.12 * reach), (0, high * 0.88, -0.1 * reach), (0, high * 0.985, 0.12 * reach), (0, high, 0.42 * reach)], 9)
    r = curve([(1.5,), (0.98,), (0.92,), (0.66,), (0.62,), (0.76,)], 9)[:, 0] * k
    tube(s, path, r, lambda i, n: METAL if i in (2, 6) else tone(shade(color, 0.92 + 0.012 * i), 0.025), sides)
    e = path[-1]
    s.hull([e + (a * 0.72 * k, b * k, c * k) for a, b, c in ((-1, 0.4, -0.6), (1, 0.4, -0.6), (-1, -0.6, -0.4), (1, -0.6, -0.4), (0, 1.0, -0.2), (-0.8, 0.1, 1.6), (0.8, 0.1, 1.6), (0, -0.5, 1.7))], color)
    beak = np.array((0, high - 1.3 * k, reach))
    s.hull([e + (a * k, b * k, 1.3 * k) for a, b in ((-0.5, 0.3), (0.5, 0.3), (0, 0.6), (0, -0.45))] + [beak], METAL)
    for n, (y, z) in enumerate(((1.5, -3.6), (0.2, -4.4))):
        plume(s, e + (0, 0.5 * k, -0.4 * k), e + (0, y * k, z * k), 0.9 * k, (1, 0, 0), ROOFS[(2, 0)[n]], 0.25)
    return tuple(beak + (0, 0.1, -0.5))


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
                o, c, e = rng.uniform(0.35, 0.9), tone(STONE, 0.12), 0.2
                w = b - a  # pillowed: broad at the back, its face drawn in on every side by its own amount
                s.hull([(x, y, side * q) for x in (a + 0.1, b - 0.1) for y in (y0, y1)] + [(a + 0.1 + w * u, y0 + (y1 - y0) * v_, side * (q + o * z)) for u, v_, z in
                       ((0.07, 0.3, 0.7), (0.05, 0.75, 0.75), (0.93, 0.25, 0.75), (0.92, 0.72, 0.65), (rng.uniform(0.3, 0.7), 0.5, 1.1))], c)
        cuts = np.linspace(-h, h, 4) + np.array([0, *rng.uniform(-2.6, 2.6, 2), 0])
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):  # the lip, a little uneven, like the edge of a leaf
            t = 2.6 + 0.5 * ((k * 2) % 3) / 2
            s.hull([(x, y, side * z) for x in (a + 0.06, b - 0.06) for y, z in ((-0.7, 8.1), (-0.7, 5.6), (t * 0.6, 8.9), (t + 0.3, 8.2), (t, 6.0))], tone(PALE if k % 2 else WALLS[0], 0.05))
    return s.box((h - 0.7, 0.9, 0), (1.3, 3.2, 13.4), FOOT)


def pier(s, x=-LONG / 2):
    s.hull([(x + a, y, z) for y, w, q in ((-20, 2.3, 10.2), (-1, 1.9, 9.2)) for a in (-w, w) for z in (-q, q)], shade(FOOT, 1.1))
    s.hull([(x + a, y, z) for y, w, q in ((-1, 1.8, 8.9), (4.2, 1.5, 8.4)) for a in (-w, w) for z in (-q, q)], STONE)
    return s.hull([(x + a, y, z) for y, w, q in ((4.2, 1.9, 8.9), (4.9, 1.9, 9.2), (5.6, 1.2, 3)) for a in (-w, w) for z in (-q, q)], PALE)


HOOK = {}  # where each post holds its lantern


def ring_heron():
    s = pier(bank())
    one = Shape()
    x, y, z = neck_post(one, 25.5, 8.6, 1.35)
    s.add(one, (-LONG / 2, 4, 0))
    HOOK["RW_RING_HERON"] = (x - LONG / 2, y + 4, z)
    return s


def rushes(s, x, foot=4.6, tall=(25, 21, 17.5)):
    """A sheaf of stone reeds for a post."""
    for k, (high, z, lean) in enumerate(zip(tall, (0, 1.0, -1.0), (0, 1.1, -1.6))):
        path = [np.array(p) for p in ((x, foot, z * 0.6), (x, foot + high * 0.5, z), (x, foot + high * 0.8, z + lean))]
        tube(s, path, (0.95, 0.75, 0.5), PALE if k == 0 else WALLS[k], 5)
        lathe(s, path[-1], [(0.6, -0.3), (1.05, 0.6), (0.98, 3.2), (0.05, 5.8)], lambda i, j: (METAL, 0x5A3E2C, METAL)[i], 6)
    return s.box((x, foot + tall[2] * 0.42, 0), (2.5, 0.8, 3.4), METAL)


def ring_reeds():
    return rushes(pier(bank()), -LONG / 2)


def ring_end():
    """Closes a run where a road comes through: the tallest necks of the ring."""
    s = pier(Shape(), 0)
    one = Shape()
    HOOK["RW_RING_END"] = tuple(np.array(neck_post(one, 31, 9.5, 1.6)) + (0, 4, 0))
    s.add(one, (0, 4, 0))
    return rushes(s, 0, 4.6, (0.6 * 25, 12, 10))


def trough_water(s):
    """The surface the sheets rise from, in both halves of the trough."""
    h = LONG / 2
    xs = np.linspace(-h + 1, h - 1, 5)
    for side in (-1, 1):
        for k, (a, b) in enumerate(zip(xs, xs[1:])):
            y = [2.0 + 0.1 * ((i + (side > 0)) % 2) for i in (k, k + 1)]
            f = [(a, y[0], 0), (b, y[1], 0), (b, y[1] - 0.08, side * 6.6), (a, y[0] - 0.08, side * 6.6)]
            s.poly(f, [(0, 1, 2), (0, 2, 3)] if side < 0 else [(2, 1, 0), (3, 2, 0)], [tone(WATER[2], 0.06), tone(WATER[1], 0.06)])
        s.add(leaf_pad(1.9, start=side, sides=6), (-8 * side, 2.05, side * 4.2))
    return s.add(bloom(1.05), (-8, 2.3, 4.2))


EDGE = LONG / 2 - 0.4  # half the width of a sheet: its sides are inside the posts


def sheet_tall():
    s = trough_water(Shape())
    top = lambda x: 21.5 - 4.2 * (1 - abs(x) / EDGE) ** 1.6 + 0.4 * math.sin(x)  # noqa: E731
    sheet(s, (-EDGE, EDGE), 1.6, top, 9, 5, 0.9)
    for x, y, r, q in ((-5.6, 10.4, 2.2, 1), (-5.6, 10.4, 3.8, 1), (6, 8.2, 2.4, -1)):
        ripple(s, x, y, r, faces=(q,))
    for x, y, r, q, f in ((7.6, 11.6, 1.8, 1, True), (10.4, 9.2, 1.3, 1, False), (-8.1, 12.2, 1.8, -1, False), (-10.6, 9.6, 1.2, -1, False)):
        climbing(s, x, y, r, q, flower=f)
    return s


def sheet_low():
    s = trough_water(Shape())
    sheet(s, (-EDGE, EDGE), 1.6, lambda x: 11.5 + 2.6 * math.sin(x * 0.2 + 0.5) + abs(x) * 0.1, 9, 3, 0.9, phase=1.6)
    for x, y, r, q in ((5.5, 8.4, 2.4, 1), (-5, 5.6, 2, -1)):
        ripple(s, x, y, r, faces=(q,))
    for x, y, r, q, f in ((-3.8, 7.4, 1.7, 1, True), (-6.6, 6.2, 1.1, 1, False), (3.4, 7.4, 1.6, -1, False)):
        climbing(s, x, y, r, q, flower=f)
    return s


def sheet_moon():
    """The water leaves a round window open; a bright lip runs round it."""
    s = trough_water(Shape())
    moon(s, EDGE * 2, 1.6, 22.5, (0, 13, 5.8), 0.9)
    ripple(s, 0, 13, 7.6, sides=18)
    for x, y, r, q, f in ((-11, 6.4, 1.8, 1, True), (11.4, 18, 1.5, 1, False), (11, 6.6, 1.7, -1, False)):
        climbing(s, x, y, r, q, flower=f)
    return s


def ring_light():
    """Light under the foot of the sheet, on both sides."""
    s = Shape()
    for side in (-1, 1):
        for x in (-7.4, 7.4):
            s.poly([(side * (x + a), y, side * z) for a, y, z in ((-6.4, 2.15, 0.75), (6.4, 2.15, 0.75), (6.4, 2.15, 1.8), (-6.4, 2.15, 1.8), (-5.6, 2.8, 1.2), (5.6, 2.8, 1.2))],
                   [(3, 2, 5, 4), (1, 0, 4, 5), (0, 3, 4), (2, 1, 5)], LIGHT)
    return s


# ---------------------------------------------------------------- the heron, large for the landmark and small for the gate
BODY = curve([(0, 48.5, -17), (0, 52.5, -10), (0, 57, -3), (0, 60, 3.5), (0, 63.5, 8)], 12)
BODY_R = curve([(0.4,), (3.0,), (5.4,), (5.2,), (3.4,)], 12)[:, 0]


def heron(s, whole, fine=1.0):
    """Neck, head, folded wings and legs. whole=False leaves the breast open as a cage for the light inside."""
    path = curve([(0, 61.5, 6), (0, 66, 11), (0, 71.5, 11.6), (0, 76, 7.2), (0, 80.5, 3), (0, 85, 3), (0, 88.4, 6.4)], round(21 * fine))
    r = curve([(3.7,), (3.0,), (2.4,), (2.05,), (1.85,), (1.75,), (1.8,)], round(21 * fine))[:, 0]
    pts, radii = [], []
    for i, (p, q) in enumerate(zip(path, r)):  # each length of the neck flares over the next, like rows of feathers
        pts += [p] if i == 0 else [p - (path[i] - path[i - 1]) * 0.1, p]
        radii += [q] if i == 0 else [q * 1.17, q * 0.9]
    tube(s, pts, radii, lambda i, k: tone(PALE if (i // 2) % 3 else WALLS[0], 0.04), round(15 * fine))
    head = path[-1]
    s.hull([head + v for v in ((-1.9, 0.3, -2), (1.9, 0.3, -2), (-1.7, -1.5, -1), (1.7, -1.5, -1), (-1.3, 2, -0.6), (1.3, 2, -0.6), (-1.1, 0.7, 4), (1.1, 0.7, 4), (-0.9, -1.4, 3.6), (0.9, -1.4, 3.6))], PALE)
    s.hull([head + v for v in ((-0.95, 0.8, 3.4), (0.95, 0.8, 3.4), (-0.95, -0.2, 3.4), (0.95, -0.2, 3.4), (0, 1.2, 3.4), (0, -2.9, 15.8))], METAL)
    s.hull([head + v for v in ((-0.8, -0.45, 3.4), (0.8, -0.45, 3.4), (0, -1.3, 3.4), (0, -3.4, 14.2))], shade(METAL, 0.72))
    for k, (y, z, x) in enumerate(((4.6, -9, 0), (2.4, -12.5, 0.7), (2.4, -12.5, -0.7), (0.2, -10, 0))):  # crest
        plume(s, head + (x * 0.6, 1.4 - k * 0.25, 0.4), head + (x * 2.4, y, z), 1.5, (1, 0.2, 0), (ROOFS[2], ROOFS[3], ROOFS[3], ROOFS[0])[k], 0.5)
    for side in (-1, 1):
        s.hull([head + (side * x, y, z) for x, y, z in ((1.2, 0.9, -1), (1.2, 0.5, 2.8), (2.15, 0.7, 0.8), (1.2, 1.5, 0.6))], ROOFS[2])  # the dark stripe over the eye
        for k in range(4):  # beard of thin feathers where the neck meets the breast
            plume(s, (side * (0.5 + k * 0.7), 66.5 - k, 12.8 - k * 0.7), (side * (0.7 + k), 55.5 + k * 1.2, 13 - k * 1.3), 1.0, (side, 0, 1.4), tone(PALE), 0.3)
        # Folded wing: rows of plumes from the shoulder back over the tail, the lowest row longest.
        for row, (many, long, wide, c) in enumerate(((7, 17, 3.0, ROOFS[0]), (6, 12.5, 3.0, ROOFS[2]), (5, 8, 2.8, ROOFS[1]))):
            count = round(many * fine)
            for k in range(count):
                t = k / (count - 1)
                i = 6.4 + 4.4 * (1 - t) - row * 0.2
                j = int(i)
                c0, q = BODY[j] + (BODY[j + 1] - BODY[j]) * (i - j), BODY_R[j] + (BODY_R[j + 1] - BODY_R[j]) * (i - j)
                a = math.radians(14 + 92 * t - row * 9)
                out = np.array((side * math.sin(a), math.cos(a), 0.0))
                root = c0 + out * (q + 0.25 + 0.4 * row)
                end = root + np.array((side * (0.5 - 1.8 * t), -0.52 - 0.12 * t, -1)) * (long * (1 - 0.18 * abs(t - 0.5)), long, long) * np.array((0.18, 1, 1))
                plume(s, root, end, wide / fine, out, tone(c if k % 2 else shade(c, 1.16), 0.05), 0.55)
        for x0, knee in ((1.7, 1.0),):  # legs, thin, with the knee bent back
            tube(s, curve([(side * x0, 57, 0), (side * 2.3, 42, 1.4), (side * 2.3, 36, -0.8), (side * 2.6, 19, 0.2)], 8), np.array([1.3, 1.0, 0.85, 0.85, 1.2, 0.8, 0.72, 0.75, 1.0]) * knee, METAL, 6)
    if whole:
        return tube(s, BODY[::2], BODY_R[::2], lambda i, k: tone(WALLS[2] if i < 3 else PALE, 0.05), 12)
    for i in (3, 5, 7, 9, 11):  # ribs of the cage
        n = 14
        t = BODY[i + 1] - BODY[i - 1]
        t /= np.linalg.norm(t)
        e = np.cross((1, 0, 0), t)
        ring = [BODY[i] + (np.array((1, 0, 0)) * math.sin(a) + e * math.cos(a)) * (BODY_R[i] + 0.12) for a in (2 * math.pi * k / n for k in range(n))]
        tube(s, ring, [0.42] * n, PALE if i % 4 == 3 else METAL, 4, side=t, closed=True)
    for side in (-1, 0, 1):
        a = math.radians(180 + side * 38)
        line = [BODY[i] + (math.sin(a) * (BODY_R[i] + 0.2), math.cos(a) * (BODY_R[i] + 0.2), 0) for i in range(1, 13)]
        tube(s, line, [0.34] * 12, METAL, 4)
    return s


def heron_core():
    """The lantern itself: the bird's body, and its eyes."""
    s = tube(Shape(), BODY, BODY_R * 0.86, lambda i, k: shade(WARM, 1.1 if (i + k) % 2 else 0.95), 14)
    for side in (-1, 1):
        s.hull([(side * x, 88.4 + y, 6.4 + z) for x, y, z in ((1.5, 0.1, 1.2), (1.5, 0.1, 2.4), (1.5, 0.7, 1.8), (1.5, -0.4, 1.8), (2.1, 0.1, 1.8))], LIGHT)
    return s


def heron_column():
    """The upright water it stands in: seven sheets round the legs, each of its own height, turning a little as they rise."""
    s, n = Shape(), 7
    for k in range(n):
        a0, high = 2 * math.pi * (k + 0.5) / n, (35, 28, 38, 31, 40, 29, 34)[k]

        def at(x, y, z, a0=a0):
            v = (y - 19) / 34
            a, r = a0 + x / 10 + 0.35 * v, 10.6 - 2.6 * math.sin(math.pi * min(v, 1) * 0.8) + z
            return math.sin(a) * r, y, math.cos(a) * r
        sheet(s, (-3.9, 3.9), 18.6, lambda x, h=high: 18.6 + h - 0.16 * x * x, 4, 6, 0.8, at, phase=k)
        ripple(s, 0.3, 27 + 3 * (k % 3), 2.1, 0.42, at)
        climbing(s, (-1.4, 1.6, 0.4)[k % 3], 36 + 2.5 * (k % 2), 1.5, 1, 0.8, k % 2 == 0, at)
        climbing(s, (1.8, -1.6, -2)[k % 3], 23 + (k % 3), 1.1, 1, 0.8, False, at)
    for i, (r0, r1) in enumerate(((0.02, 9.2), (9.2, 13), (13, 16.6))):  # the pool on the roof that it rises from
        for k in range(16):
            a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            s.poly([(math.sin(t) * r, 19.3 + 0.12 * ((k + i) % 2 if t == a else (k + 1 + i) % 2), math.cos(t) * r) for t, r in ((a, r0), (a, r1), (b, r1), (b, r0))], [(0, 1, 2, 3)], [tone(WATER[3 - (i + 1) // 2], 0.06)])
    for k in range(5):
        a = 1.1 + 1.27 * k
        s.add(leaf_pad(1.5 + 0.3 * (k % 2), start=k), (math.sin(a) * 14, 19.4, math.cos(a) * 14))
    return room_water(s)  # it is fed from the room below


APO, INNER = 14.4, 12.7  # the room under it: eight sides, this far from the middle outside and inside


def side_block(s, y0, y1, z0, z1, color, w=1.0, x=(-1, 1)):
    """A block that fills one of the eight sides between two depths; x is in halves of the side."""
    t = math.tan(math.radians(22.5)) * w
    return s.hull([(a * z * t, y, z) for a in x for y in (y0, y1) for z in (z0, z1)], color)


def room_floor():
    s = Shape()
    lathe(s, (0, 0, 0), [(16.6, -13), (16, -1), (17.4, -0.6), (17.4, 0.1), (16.4, 0.45)], lambda i, k: (FOOT, STONE, PALE, PALE)[i], 16)
    for n, (a, b, count) in enumerate(((0.02, 4.4, 8), (4.4, 8.6, 12), (8.6, 12.5, 16))):
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.02, 0.98)]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.08, b - 0.08) for y in (0.2, 0.62)], tone((LEAF[2], WALLS[0], STONE)[n], 0.08))
    return s


def room_wall():
    s = Shape()
    side_block(s, 0.3, 17.4, INNER + 0.3, APO - 0.4, shade(WALLS[1], 0.8))
    for y0, y1, z, c in ((0.4, 2.2, APO + 0.5, STONE), (2.2, 2.9, APO + 0.25, METAL), (10.6, 11.2, APO + 0.2, METAL), (16, 17.2, APO + 0.5, PALE)):
        side_block(s, y0, y1, APO - 0.6, z, c)
    for k in range(6):  # upright staves, each its own shade, like a sheaf of cut reeds
        a, b = -1 + k / 3 + 0.02, -1 + (k + 1) / 3 - 0.02
        for y0, y1 in ((2.95, 10.5), (11.25, 15.9)):
            side_block(s, y0, y1, APO - 0.6, APO + rng.uniform(-0.15, 0.2), tone(WALLS[(k + (y0 > 5)) % 2 * 1], 0.09), 0.94, (a, b))
        side_block(s, 0.8, 16.4, INNER, INNER + 0.5, tone(WALLS[(k + 1) % 4], 0.05), 0.95, (a, b))
    side_block(s, 5, 5.6, INNER - 0.25, INNER + 0.3, METAL, 0.94)
    return s


def room_pane_wall():
    """A side with a tall window that only water closes."""
    s = Shape()
    side_block(s, 0.3, 3, INNER, APO, shade(WALLS[1], 0.86))
    side_block(s, 14.4, 17.4, INNER, APO, shade(WALLS[1], 0.86))
    for y0, y1, z, c in ((0.4, 2.2, APO + 0.5, STONE), (2.6, 3.3, APO + 0.6, PALE), (14, 14.8, APO + 0.5, PALE), (16, 17.2, APO + 0.5, PALE)):
        side_block(s, y0, y1, INNER - 0.2 if c == PALE else INNER + 0.4, z, c)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x in (4.6, 5.8) for y in (3, 14.4) for z in (INNER + 0.05, APO - 0.05)], WALLS[0])
        for y in (5.4, 12):  # clasps that hold the sheet's edge
            s.hull([(side * x, y + a, z) for x, a in ((4.7, 0.7), (4.7, -0.7), (3.7, 0)) for z in (INNER + 0.3, APO + 0.25)], METAL)
    return s


def room_pane():
    s = Shape()
    sheet(s, (-4.7, 4.7), 3.1, lambda x: 14.2, 5, 6, 0.6, lambda x, y, z: (x, y, z * 0.6 + 13.55))
    ripple(s, -0.6, 9.4, 2.0, 0.3, lambda x, y, z: (x, y, z + 13.55))
    for x, y, r, f in ((1.9, 5.8, 1.2, True), (-2.6, 5.0, 0.8, False), (2.6, 11.8, 0.9, False)):
        tip(s, leaf_pad(r, start=x), (x, y, 14.0), pitch=90)
        if f:
            tip(s, bloom(0.8), (x, y, 14.3), pitch=90)
    return s


def room_post():
    """Corner stem: it leans out of the ground, holds the wall, and curls out over the roof's edge."""
    s = Shape()
    path = curve([(0, -7, 18.6), (0, 0, 17.6), (0, 7, 15.6), (0, 14, 16), (0, 19.5, 19.2), (0, 24, 21.2), (0, 27.5, 19.6)], 12)
    tube(s, path, curve([(2.3,), (1.9,), (1.2,), (1.35,), (0.95,), (0.75,), (0.12,)], 12)[:, 0], lambda i, k: METAL if i in (4, 8) else shade(PALE, 0.86 + 0.012 * i), 10)
    s.hull([(x, y, z) for x in (-0.95, 0.95) for y in (0.2, 17.2) for z in (INNER / math.cos(math.radians(22.5)) - 0.5, 16)], shade(WALLS[0], 0.8))
    return s


def room_lintel():
    s = Shape()
    side_block(s, 13.2, 17.4, INNER, APO, WALLS[1])
    side_block(s, 12.8, 13.8, INNER - 0.2, APO + 0.6, PALE)
    side_block(s, 16, 17.2, APO - 0.6, APO + 0.5, PALE)
    tip(s, leaf_pad(2.3, start=math.pi), (0, 15.4, APO), pitch=90)
    return tip(s, bloom(1.5), (0, 15.2, APO + 0.35), pitch=90)


def room_roof():
    """One great lily leaf, its rim turned up to hold the pool."""
    s = lathe(Shape(), (0, 0, 0), [(3, 16.95), (13.2, 17), (17.6, 17.6), (20.2, 19.6), (20.6, 21.2), (19.8, 21.3), (18.4, 19.7), (16.6, 18.9), (2, 18.8)],
              lambda i, k: (shade(LEAF[1], 1.2), shade(LEAF[0 if k % 2 else 1], 1.0), LEAF[2], ROOFS[3], METAL, LEAF[1], LEAF[0], LEAF[2])[i], 24, step=0.97)
    for k in range(12):  # veins under the overhang and across the ceiling
        a = 2 * math.pi * (k + 0.25) / 12
        d = np.array((math.sin(a), 0, math.cos(a)))
        s.beam(d * 4 + (0, 16.9, 0), d * 12.6 + (0, 16.95, 0), 0.5, PALE, 4)
        s.beam(d * 13.4 + (0, 17.05, 0), d * 19 + (0, 18.7, 0), 0.55, PALE, 4)
    return s


def room_goods():
    """The lantern keeper's work: a bench with a lantern open on it, a wall of oil jars, a seat, and the well that feeds the column."""
    s = Shape()
    lathe(s, (0, 0.5, -7.2), [(3.6, 0), (3.2, 1.6), (3.9, 2.3), (3.9, 2.9), (3.1, 2.9), (3.0, 2.2)], lambda i, k: (STONE, STONE, PALE, PALE, FOOT)[i], 18)
    for k in range(6):
        a = 2 * math.pi * k / 6
        tube(s, curve([(math.sin(a) * 3.5, 3.2, -7.2 + math.cos(a) * 3.5), (math.sin(a) * 2.5, 9, -7.2 + math.cos(a) * 2.5), (math.sin(a) * 3.8, 16.9, -7.2 + math.cos(a) * 3.8)], 4), (0.3, 0.24, 0.22, 0.24, 0.3), METAL, 4, side=(math.cos(a), 0, -math.sin(a)))
    b = Shape()  # bench, against the left wall
    b.box((0, 3.3, 0), (8.4, 0.5, 3), WOOD).box((0, 2.9, 0), (8, 0.4, 2.6), shade(WOOD, 0.8))
    for x in (-3.6, 3.6):
        b.box((x, 1.7, 0), (0.7, 2.4, 2.4), shade(WOOD, 0.7), top=0.8)
    b.box((0, 4.5, -1.2), (8.4, 2, 0.4), shade(WOOD, 0.9)).box((-2.6, 3.75, 0.2), (1.6, 0.35, 1.2), PALE).cylinder((-0.7, 3.55, 0.3), 0.4, 1.0, ACCENT[0], 6)
    tip(b, lantern(), (2.2, 6.2, 0.4), pitch=180, scale=0.42)
    b.beam((0.4, 3.7, 0.8), (1.4, 3.7, -0.1), 0.18, METAL)
    s.add(b, (-9.9, 0.5, 1.2), 78)
    j = Shape()  # jars on two shelves, against the right wall
    for y in (3.2, 6.4, 9.6):
        j.box((0, y, 0), (7.8, 0.4, 1.8), WOOD)
        for k in range(5 if y < 9 else 0):
            h = rng.uniform(1.2, 2.2)
            lathe(j, (-3 + 1.5 * k, y + 0.2, 0.1), [(0.4, 0), (0.6, 0.3 * h), (0.5, 0.8 * h), (0.25, h)], tone((ROOFS[2], ACCENT[0], WALLS[3], LEAF[1], METAL)[(k + int(y)) % 5], 0.08), 10)
    for x in (-3.9, 3.9):
        j.box((x, 5, 0), (0.4, 9.6, 1.9), shade(WOOD, 0.75))
    s.add(j, (10.6, 0.5, 0.6), -90)
    for x in (-7.6, 7.6):  # seats by the door
        s.box((x, 1.9, 8.2), (3.8, 0.5, 2), WOOD, yaw=45 if x < 0 else -45).box((x, 1.1, 8.2), (2.8, 1.3, 1.3), shade(WOOD, 0.7), yaw=45 if x < 0 else -45)
    return s


def room_water(s):
    return lathe(s, (0, 0, -7.2), [(3.0, 2.8), (3.05, 3.05), (1.9, 3.15), (1.25, 4.6), (1.0, 8), (1.2, 12), (2.2, 16.9)], lambda i, k: tone(WATER[(1, 2, 3, 2, 2, 3)[i]], 0.07), 9)


def room_light():
    """A ring under the ceiling, and light in the well."""
    s, n = Shape(), 18
    ring = [(math.sin(2 * math.pi * k / n) * 8.4, 15.9, math.cos(2 * math.pi * k / n) * 8.4) for k in range(n)]
    tube(s, ring, [0.3] * n, WARM, 3, side=(0, 1, 0), closed=True)
    ring = [(math.sin(2 * math.pi * k / 12) * 2.55, 3.6, -7.2 + math.cos(2 * math.pi * k / 12) * 2.55) for k in range(12)]
    return tube(s, ring, [0.22] * 12, LIGHT, 3, side=(0, 1, 0), closed=True)


# ---------------------------------------------------------------- the gate and its bridge
SMALL = 0.36  # the gate's herons against the landmark


def gate_heron():
    """Faces +Z, over the road. A drum of stone in the water, and a heron that stands on it."""
    s = lathe(Shape(), (0, 0, 0), [(6.2, -20), (5.6, -1), (5.9, 1.8), (6.4, 2.2), (6.4, 3), (5.1, 3.4), (4.4, 6.2), (4.9, 6.6), (4.9, 7.2), (3.4, 7.5)],
              lambda i, k: (FOOT, tone(STONE, 0.08), METAL, PALE, PALE, tone(STONE, 0.08), METAL, PALE, LEAF[0])[i], 18)
    one = heron(Shape(), True, 0.66)
    return s.add(one, (0, 0.5, 0), scale=SMALL)


def gate_water():
    """The way shut: a sheet of water held up between two beaks. It would fall to the bridge if the village had cause."""
    s = Shape()
    reach = 27 - 21.6 * SMALL
    sheet(s, (-reach, reach), 0, lambda x: 30.2 - 2.4 * (1 - (x / reach) ** 2), 12, 3, 0.8, foot=lambda x: 21.4 + 3.4 * (x / reach) ** 2 + (1.1 if round((x + reach) / (reach / 6)) % 2 else -0.4))
    for x, r in ((0, 1.6), (0, 2.9), (-10, 1.4), (9.4, 1.6)):
        ripple(s, x, 25.2 + abs(x) * 0.12, r)
    for x, q in ((-6, 1), (5.4, 1), (-5, -1), (6.6, -1)):
        climbing(s, x, 26.4, 1.4, q, flower=True)
    return s


def bridge_row():
    """One step of the bridge: three long lily plates side by side, wide enough for a cart, with a pale rib down each."""
    s = Shape()
    for k in range(3):
        x = 9.9 * (k - 1)
        out = [(-4.8, -0.7), (-4.0, -2.1), (4.0, -2.1), (4.8, -0.7), (4.8, 0.7), (4.0, 2.1), (-4.0, 2.1), (-4.8, 0.7)]
        s.hull([(x + a * e, y, b * e) for a, b in out for y, e in ((-2.8, 0.8), (-0.35, 1), (-0.08, 0.95))], tone(LEAF[(k + 1) % 2], 0.04))
        s.hull([(x + a, y, c * (1 - abs(a) / 6)) for a in (-4.4, 0, 4.4) for c in (-0.2, 0.2) for y in (-0.3, 0.02)], PALE)
    return s


def bridge_light():
    """A line of light under the outer and inner lip of every plate."""
    s = Shape()
    for k in range(3):
        for z in (-1, 1):
            s.hull([(9.9 * (k - 1) + a, y, z * b) for a, y, b in ((-3.9, -0.6, 1.8), (3.9, -0.6, 1.8), (-3.9, -0.6, 2.22), (3.9, -0.6, 2.22), (-3.7, -1.0, 1.9), (3.7, -1.0, 1.9))], LIGHT)
    return s


# ---------------------------------------------------------------- the market green
def still_ring():
    """A ring of water that hangs over the middle of the village, with drops that never fall."""
    s, n = Shape(), 36
    ring = [(math.sin(a) * (12 + 0.5 * math.sin(3 * a)), 1.1 * math.sin(2 * a), math.cos(a) * (12 + 0.5 * math.sin(3 * a))) for a in (2 * math.pi * k / n for k in range(n))]
    tube(s, ring, [1.25 + 0.4 * math.sin(5 * 2 * math.pi * k / n) for k in range(n)], lambda i, k: tone(WATER[(2, 1, 1, 2, 3, 4, 4, 3, 3)[k]], 0.05), 9, side=(0, 1, 0), closed=True)
    for k in range(12):
        a, r = 2.4 * k, 5 + (k * 5) % 13
        h, w = -3.4 + (k * 7) % 6 * 1.3, 0.35 + 0.16 * (k % 3)
        lathe(s, (math.sin(a) * r, h, math.cos(a) * r), [(0.02, -w * 1.1), (w, 0), (w * 0.6, w * 1.3), (0.02, w * 3)], tone(WATER[3 + k % 2]), 5)
    return s


def spring_light():
    s = lathe(Shape(), (0, 0, 0), [(3, -0.6), (2.9, 0.2), (2.2, 0.34), (0.3, 0.42)], lambda i, k: shade(LIGHT, 0.9 + 0.2 * (k % 2)), 12)
    return s


def pad_kerb():
    """A low stone rim round one of the market's pools."""
    s = Shape()
    n = 14
    for k in range(n):
        t = [2 * math.pi * (k + e) / n for e in (0.02, 0.98)]
        s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a in t for r, y in ((11.1, -3), (12.9, -3), (11.2, 0.95), (12.5, 0.95))], tone(PALE if k % 2 else STONE, 0.06))
    return s


def pad_water():
    s = Shape()
    for i, (r0, r1) in enumerate(((0.02, 6), (6, 11.3))):
        for k in range(14):
            t = [2 * math.pi * (k + e) / 14 for e in (0, 1)]
            s.poly([(math.sin(a) * r, 0.42 + 0.08 * ((k + (a == t[1]) + (r == r1 and i == 0)) % 2), math.cos(a) * r) for a, r in ((t[0], r0), (t[0], r1), (t[1], r1), (t[1], r0))], [(0, 1, 2, 3)], [tone(WATER[1 + (i + k) % 2], 0.05)])
    return s


def pad():
    """A leaf as wide as a cottage, thick with turf, that floats clear of its pool; with the pool's rim."""
    s = lathe(pad_kerb(), (0, 0, 0), [(6, 0.95), (9.8, 1.2), (10.5, 1.75), (10.1, 1.95), (0.02, 1.9)], lambda i, k: (LEAF[2], shade(LEAF[2], 1.2), PALE if k % 3 == 0 else LEAF[1], tone(LEAF[k % 2], 0.05))[i], 14)
    for k in range(7):
        a = 2 * math.pi * k / 7
        d = np.array((math.sin(a), 0, math.cos(a)))
        s.hull([d * 1.2 + (0, 1.85, 0), d * 9.4 + np.array((d[2], 0, -d[0])) * 0.22 + (0, 1.9, 0), d * 9.4 - np.array((d[2], 0, -d[0])) * 0.22 + (0, 1.9, 0), d * 1.2 + (0, 2.05, 0), d * 9.4 + (0, 2.03, 0)], shade(LEAF[1], 1.3))
    return s


def pad_light():
    s, n = Shape(), 18
    return tube(s, [(math.sin(2 * math.pi * k / n) * 9.1, 0.86, math.cos(2 * math.pi * k / n) * 9.1) for k in range(n)], [0.26] * n, LIGHT, 3, side=(0, 1, 0), closed=True)


def stall():
    """Counter and two stems; its leaf roof is apart."""
    s = Shape()
    for k in range(8):  # the counter bends round the seller
        a, b = (math.radians(-46 + 11.5 * (k + e)) for e in (0.02, 0.98))
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 3) for t in (a, b) for r in (5.6, 7.2) for y in (0, 3)], tone(WALLS[k % 2], 0.06))
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 3) for t in (a, b) for r in (5.2, 7.6) for y in (3, 3.4)], WOOD)
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 3) for t in (a, b) for r in (7, 7.45) for y in (0.9, 1.4)], METAL)
    for side in (-1, 1):
        tube(s, curve([(side * 5.6, 0, -4), (side * 6.6, 5, -4), (side * 5, 10, -2.5), (side * 1.6, 12.6, -0.5)], 7), np.linspace(0.55, 0.3, 8), PALE, 6, side=(0, 0, 1))
        s.add(reedy(side), (side * 6.6, 0, -4.6))
    return s


def reedy(seed):
    s, r = Shape(), np.random.default_rng(seed + 5)
    for k in range(4):
        reed(s, *r.uniform(-0.6, 0.6, 2), r.uniform(4, 7), r.uniform(-1.4, 1.4, 2), LEAF[k % 3], 0.24)
    return s


def stall_roof():
    s = lathe(Shape(), (0, 0, 0), [(8.2, 9.4), (8.5, 9.8), (5, 11.6), (1.6, 12.9), (0.1, 13.4)], lambda i, k: (ACCENT[0], ACCENT[k % 2], (ROOFS[3], shade(ROOFS[3], 1.2))[k % 2], PALE)[i], 20, step=0.93)
    for k in range(7):
        a = 2 * math.pi * (k + 0.5) / 7
        s.add(Shape().hull([(0, 0, 0), (0.45, -0.7, 0), (-0.45, -0.7, 0), (0, -0.7, 0.35), (0, -1.9, 0)], METAL), (math.sin(a) * 7.8, 9.6, math.cos(a) * 7.8))
    return s


def basket():
    s = lathe(Shape(), (0, 0, 0), [(0.7, 0), (1.1, 1.05), (0.8, 0.8)], lambda i, k: WALLS[3] if k % 2 else METAL, 6)
    return s.add(bloom(0.85), (0, 0.8, 0))


def mirror():
    """A round of water stood on edge in a hoop, with a seat before it. People come here to look at what it still remembers."""
    s = Shape()
    n = 15
    tube(s, [(math.sin(a) * 6, 7.8 + math.cos(a) * 6, 0) for a in (2 * math.pi * k / n for k in range(n))], [0.62] * n, lambda i, k: METAL if i % 5 == 0 else tone(PALE, 0.04), 6, side=(0, 0, 1), closed=True)
    for side in (-1, 1):
        tube(s, curve([(side * 6.6, -3, 0), (side * 6.9, 6, 0), (side * 6.2, 14, 0), (side * 7.4, 18.5, 0), (side * 5, 20.4, 0)], 8), np.linspace(0.75, 0.2, 9), WALLS[0], 6, side=(0, 0, 1))
        s.hull([(side * x, y, z) for x, y, z in ((3, -3, -1.6), (3, -3, 1.6), (8, -3, -1.6), (8, -3, 1.6), (4, 1.6, -1.1), (4, 1.6, 1.1), (7.2, 1.6, -1.1), (7.2, 1.6, 1.1))], STONE)
    s.hull([(x, y, z) for x in (-4.4, 4.4) for y, z in ((-3, -1.3), (-3, 1.3), (1.9, -1.0), (1.9, 1.0))], tone(STONE))
    for x in (-2.6, 2.6):
        s.box((x, 0, 5.2), (0.7, 3.4, 1.6), STONE)
    return s.box((0, 1.95, 5.2), (7.6, 0.5, 2.2), WOOD)


def mirror_water():
    s = moon(Shape(), 7.9, 7.8 - 3.95, 7.8 + 3.95, (0, 7.8, 0.05), 0.5, 14)
    # its square outer edge drawn in to the hoop
    s.verts = [(x * k, 7.8 + (y - 7.8) * k, z) for x, y, z in s.verts for k in [5.7 / 3.95 * max(abs(x), abs(y - 7.8)) / max(math.hypot(x, y - 7.8), 1e-6)]]
    for r in (1.8, 3.6):
        ripple(s, 0, 7.8, r, 0.3, sides=12)
    climbing(s, -2.4, 4.8, 1.2, 1, 0.5, True)
    climbing(s, 2.9, 10.2, 0.9, 1, 0.5)
    return climbing(s, 2.2, 5.2, 1.2, -1, 0.5, True)


# ---------------------------------------------------------------- small stories, each with water behaving as it should not
def blob(s, at, size, color, sides=14, rings=8, pitch=0.0, yaw=0.0, roll=0.0, taper=0.0):
    """A round, sculpted lump: half sizes on each axis; taper draws its +Z end in. color may depend on a unit direction."""
    pts, faces, cols = [(0, -1, 0)], [], []
    for i in range(1, rings):
        b = -math.pi / 2 + math.pi * i / rings
        pts += [(math.cos(b) * math.sin(2 * math.pi * k / sides), math.sin(b), math.cos(b) * math.cos(2 * math.pi * k / sides)) for k in range(sides)]
    pts.append((0, 1, 0))
    top = len(pts) - 1
    for i in range(rings):
        for k in range(sides):
            a, b = 1 + (i - 1) * sides + k, 1 + (i - 1) * sides + (k + 1) % sides
            f = (0, b + sides, a + sides) if i == 0 else (a, b, top) if i == rings - 1 else (a, b, b + sides, a + sides)
            faces.append(f)
            m = np.mean([pts[j] for j in f], axis=0)
            cols.append(color(m) if callable(color) else tone(color, 0.03))
    shape = [(x * size[0] * (1 - taper * max(z, 0)), y * size[1] * (1 - taper * max(z, 0)), z * size[2]) for x, y, z in pts]
    return s.poly(Shape._set(shape, at, yaw, pitch, roll), faces, cols)


def thread():
    """A fine line of light that curls upward: where one hangs, something is being held or moved that nobody holds."""
    n = 23
    line = [(math.sin(a) * q, h, math.cos(a) * q) for a, q, h in ((6.0 * math.pi * k / n, 0.55 + 0.45 * math.sin(math.pi * k / n), 6.0 * k / n) for k in range(n + 1))]
    return tube(Shape(), line, [0.02 + 0.075 * math.sin(math.pi * k / n) for k in range(n + 1)], LIGHT, 3, side=(0, 1, 0))


def heron_thread():
    """Two such lines wind up the column of water, as wide as a tree."""
    s, n = Shape(), 70
    for start, turns, top in ((0.6, 2.4, 53), (3.6, 1.7, 45)):
        line = [(math.sin(a) * q, h, math.cos(a) * q) for a, q, h in ((start + 2 * math.pi * turns * u, 13.6 - 2.2 * math.sin(math.pi * u) - 1.6 * u, 20.5 + (top - 20.5) * u) for u in np.linspace(0, 1, n + 1))]
        tube(s, line, [0.03 + 0.17 * math.sin(math.pi * k / n) for k in range(n + 1)], LIGHT, 4, side=(0, 1, 0))
    return s


def carp():
    """A carp as long as a cart, halfway through the standing water: its head is out on one side and its tail on the other."""
    s = Shape()
    path = curve([(0.6, 8.6, -9.4), (-0.7, 8.1, -6), (-0.3, 7.7, -2), (0.3, 7.8, 2.4), (0.2, 8.5, 6.4), (0, 9.0, 8.6)], 17)
    r = curve([(0.5,), (1.35,), (2.35,), (2.6,), (1.95,), (0.9,)], 17)[:, 0]
    gold, pale = 0xC9702E, 0xE2D3B0

    def scale(i, k):  # side 0 is the belly line: pale below, rows of scales above
        up = -math.cos(2 * math.pi * (k + 1) / 16)
        return tone(pale, 0.03) if up < -0.55 else tone(ACCENT[0] if (i * 5 + k * 3) % 23 == 0 else shade(gold, 0.94 + 0.07 * ((i + k) % 2) + 0.1 * max(0, 0.4 - up)), 0.04)
    tube(s, path, r, scale, 16, flat=0.72)
    tail, nose = path[0], path[-1]
    for y, z in ((4.4, -4.2), (2.4, -5.0), (-1.8, -4.8), (-3.8, -3.6)):
        plume(s, tail + (0, 0, 0.8), tail + (0.4 * y / 4, y, z), 1.9, (1, 0, 0), tone(ACCENT[1], 0.08), 0.35)
    for k in range(6):  # fin along the back
        p = path[6 + k]
        plume(s, p + (0, r[6 + k] - 0.2, 0.4), p + (0, r[6 + k] + 2.3 - 0.25 * k, -1.7), 1.2, (1, 0, 0), tone(ACCENT[1], 0.08), 0.28)
    for side in (-1, 1):
        plume(s, path[13] + (side * 1.2, -0.8, 0), path[13] + (side * 4.2, -2.4, -2.6), 1.9, (0, 1, 0.3), ACCENT[1], 0.3)
        blob(s, nose + (side * 0.95, 0.55, -1.4), (0.3, 0.55, 0.55), PALE, 9, 5)
        blob(s, nose + (side * 1.16, 0.55, -1.35), (0.16, 0.3, 0.3), DEEP, 7, 4)
        tube(s, curve([nose + (side * 0.4, -0.5, 0), nose + (side * 1.2, -1.2, 0.8), nose + (side * 1.4, -2.4, 0.5)], 4), (0.14, 0.12, 0.09, 0.07, 0.03), pale, 4)
    lip = [nose + (math.sin(a) * 0.5, math.cos(a) * 0.6, 0.05) for a in (2 * math.pi * k / 10 for k in range(10))]
    tube(s, lip, [0.18] * 10, shade(pale, 0.86), 5, side=(0, 0, 1), closed=True)
    for z in (-0.65, 0.65):  # the water parts round it on both faces
        ring = [(math.sin(a) * 2.35, 7.75 + math.cos(a) * 3.1, z) for a in (2 * math.pi * k / 20 for k in range(20))]
        tube(s, ring, [0.3] * 20, WATER[4], 5, side=(0, 0, 1), closed=True)
    return s


def angler():
    """What has hooked it: a rod that leans out over an empty stool, with a hat above where a head would be."""
    s, n = Shape(), (-6.2, 6.6)
    x, z = n
    lathe(s, (x, 0, z), [(1.25, 1.9), (1.45, 2.1), (1.45, 2.4), (1.2, 2.55)], lambda i, k: tone(WOOD, 0.08), 12)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube(s, [(x + math.sin(a) * 1.4, -0.2, z + math.cos(a) * 1.4), (x + math.sin(a) * 0.8, 2, z + math.cos(a) * 0.8)], (0.24, 0.2), shade(WOOD, 0.8), 6, side=(math.cos(a), 0, -math.sin(a)))
    lathe(s, (x, 0, z), [(2.7, 7.6), (2.8, 7.75), (1.5, 8.1), (1.35, 8.9), (0.9, 9.5), (0.1, 9.6)], lambda i, k: (WALLS[1], shade(WALLS[1], 1.1 if k % 2 else 1), ACCENT[0], shade(WALLS[1], 1.05), WALLS[1])[i], 14)
    side = np.array((0.42, 0, 0.9))
    rod = curve([(x + 0.8, 3.3, z - 0.1), (x + 2.4, 7.2, z + 0.7), (x + 4.4, 11.4, z + 2.4), (x + 6.3, 11.9, z + 3.4)], 9)
    tube(s, rod, np.linspace(0.26, 0.07, 10), lambda i, k: METAL if i in (0, 3) else WOOD, 7, side=side / np.linalg.norm(side))
    blob(s, rod[1] + (0, -0.55, 0.2), (0.32, 0.6, 0.6), METAL, 10, 5)
    s.beam(rod[-1], (0.1, 9.0, 8.9), 0.08, PALE, 3)
    lathe(s, (x - 2.2, 0, z - 1.2), [(0.9, 0), (1.15, 1.7), (1.25, 1.8), (1.05, 1.8), (0.95, 1.3)], lambda i, k: (METAL, PALE, PALE, WATER[2])[i], 12)
    plume(s, (x - 2.2, 1.4, z - 1.2), (x - 2.6, 3.6, z - 0.8), 0.9, (1, 0, 0), ACCENT[1], 0.3)  # one small tail: the day's catch so far
    return s


def frog():
    """A frog the size of a cottage on a leaf that should not hold it, with the village's lantern on its tongue."""
    s, g, belly = Shape(), LEAF[1], 0xCDC98E

    def skin(m):
        return tone(belly, 0.04) if m[1] < -0.1 and m[2] > 0.25 else tone(shade(LEAF[2], 1.05) if m[1] > 0.55 and round(m[0] * 7) % 3 == 0 else g, 0.05)
    blob(s, (0, 3.5, -1.2), (4.1, 3.5, 4.6), skin, 18, 9, pitch=-24)
    blob(s, (0, 6.6, 1.5), (3.6, 2.2, 3.1), skin, 18, 8)
    tube(s, curve([(-3.3, 6.9, 2.5), (-2, 6.25, 4.15), (0, 6.0, 4.68), (2, 6.25, 4.15), (3.3, 6.9, 2.5)], 10), (0.08, *[0.17] * 9, 0.08), DEEP, 5, side=(0, 1, 0))
    for side in (-1, 1):
        blob(s, (side * 2.0, 8.5, 1.9), (1.2, 1.25, 1.2), g, 11, 6)
        blob(s, (side * 2.15, 8.7, 2.65), (0.85, 0.85, 0.62), 0xD9B23F, 10, 5)
        blob(s, (side * 2.2, 8.7, 3.12), (0.55, 0.26, 0.24), DEEP, 8, 4)
        s.hull([(side * x, y, z) for x, y, z in ((1.0, 9.4, 3.0), (3.2, 9.2, 2.6), (1.0, 9.05, 3.3), (3.2, 8.95, 3.0), (2.1, 9.8, 1.9))], shade(g, 0.86))  # heavy, bored lids
        blob(s, (side * 4.0, 2.2, -2.0), (1.7, 2.3, 3.5), skin, 12, 6, pitch=-14, yaw=side * 18)
        tube(s, curve([(side * 4.6, 1.4, -4.4), (side * 5.8, 0.9, -1.6), (side * 5.4, 0.45, 1.4)], 5), (1.0, 0.95, 0.85, 0.75, 0.7, 0.55), g, 9, side=(0, 1, 0))
        tube(s, curve([(side * 2.6, 4.6, 1.8), (side * 3.4, 2.6, 2.7), (side * 2.9, 0.4, 3.5)], 5), (1.2, 1.05, 0.9, 0.75, 0.65, 0.6), g, 10)
        for x, z in ((5.4, 1.4), (2.9, 3.5)):
            for k in (-1, 0, 1):
                a = k * 0.55 + side * 0.25
                end = (side * x + math.sin(a) * 2.0, 0.25, z + math.cos(a) * 2.0)
                tube(s, [(side * x, 0.4, z), end], (0.36, 0.2), g, 5, side=(0, 1, 0))
                blob(s, end, (0.42, 0.24, 0.42), shade(g, 1.15), 6, 3)
    tube(s, curve([(0, 6.0, 4.3), (0, 5.9, 6.6), (0, 7.2, 8.6), (0, 9.4, 9.6), (0, 10.4, 10.9), (0, 9.7, 11.9)], 13), np.linspace(0.62, 0.34, 14), ACCENT[1], 9, flat=1.35)
    tip(s, leaf_pad(3.4, sides=14, thick=0.3, rim=0.25, start=2.2), (0.1, 8.75, -0.6), pitch=-12, roll=6)  # its hat
    tip(s, bloom(2.5), (0.6, 9.2, -0.9), pitch=-14, roll=-8)
    for x, y, z, q in ((-1.8, 6.4, -4.2, 0.5), (1.2, 7.0, -3.2, 0.62), (2.6, 5.6, -3.6, 0.42), (-2.9, 5.2, -3.0, 0.4), (0.2, 5.5, -5.1, 0.55)):
        blob(s, (x, y - 0.45, z), (q, q * 0.7, q), shade(g, 1.22), 7, 3)
    return s


def washing():
    """A drying line between two bent posts, with pegs as long as an arm."""
    s = Shape()
    for side in (-1, 1):
        path = curve([(side * 10, -3, 0), (side * 10.4, 4, 0), (side * 9.6, 9, 0), (side * 9.0, 11.6, 0), (side * 10.6, 13.2, 0)], 9)
        tube(s, path, np.linspace(0.8, 0.22, 10), lambda i, k: METAL if i == 5 else tone(PALE, 0.04), 9, side=(0, 0, 1))
        for k in range(5):
            a = 1.25 * k
            blob(s, (side * 10 + math.sin(a) * 1.3, 0.1, math.cos(a) * 1.3), (0.8, 0.5, 0.65), STONE, 7, 4, yaw=50 * k)
    tube(s, [(x, washing_line(x), 0) for x in np.linspace(-9.1, 9.1, 13)], [0.13] * 13, 0xBBA36F, 5, side=(0, 0, 1))
    for x in (-7.4, -3.9, -1.6, 0.9, 3.4, 4.7, 6.3, 7.5):
        y, lean = washing_line(x), rng.uniform(-9, 9)
        for z in (-1, 1):
            tip(s, Shape().hull([(a, b, c * z) for a, b, c in ((-0.24, 1.0, 0.05), (0.24, 1.0, 0.05), (-0.26, 1.0, 0.36), (0.26, 1.0, 0.36), (-0.2, -1.25, 0.1), (0.2, -1.25, 0.1), (-0.2, -1.25, 0.36), (0.2, -1.25, 0.36))], tone(WALLS[1], 0.06)), (x, y, 0), roll=lean)
        s.box((x, y + 0.25, 0), (0.62, 0.2, 0.86), METAL)
    b = lathe(Shape(), (0, 0, 0), [(1.6, -0.6), (2.3, 1.5), (2.45, 1.7), (2.1, 1.7), (1.9, 1.0)], lambda i, k: (WALLS[3] if k % 2 else shade(WALLS[3], 1.15), METAL, METAL, FOOT)[i], 16)
    return s.add(b, (4.2, 0, 3.4))


def washing_line(x):
    return 11.4 - 0.9 * (1 - (x / 9.1) ** 2)


def washing_water():
    """What hangs on it is water: a shirt, a pair of trousers and two socks, and more of it folded in the basket."""
    s = Shape()
    y = lambda x: washing_line(x) - 0.5  # noqa: E731
    shirt = lambda dx: (lambda a, b, c: (a + dx, b, c))  # noqa: E731
    sheet(s, (-7.8, -3.5), 3.6, y, 5, 5, 0.42)
    for side, x in ((-1, -7.6), (1, -3.7)):
        s.hull([(x + side * a, y(x) - b, c) for a, b in ((-0.3, 0), (0.4, 0.1), (2.3, 3.2), (1.2, 4.0), (-0.3, 2.4)) for c in (-0.18, 0.2)], WATER[2])
        s.hull([(x + side * a, y(x) - b, c) for a, b in ((2.35, 3.1), (1.15, 4.05), (2.6, 3.4), (1.4, 4.4)) for c in (-0.24, 0.26)], WATER[4])
    for k in range(3):
        blob(s, (-5.65, 8.8 - 1.7 * k, 0.32), (0.24, 0.24, 0.12), WATER[4], 7, 4)
    sheet(s, (-1.9, 1.3), 7.2, y, 4, 2, 0.4)
    for x0, x1, low in ((-1.95, -0.5, 2.6), (-0.1, 1.35, 2.2)):
        sheet(s, (x0, x1), low, lambda a: 7.4, 2, 3, 0.4, shirt(0), phase=x0)
    for x, turned in ((3.4, 1), (4.7, 1), (6.9, -1)):
        s.hull([(x + a, y(x) - b, c) for a, b in ((-0.6, 0), (0.6, 0), (-0.6, 2.4), (0.55, 2.6)) for c in (-0.2, 0.2)], WATER[3])
        s.hull([(x + a * turned, y(x) - b, c) for a, b in ((-0.6, 2.2), (0.6, 2.2), (-0.6, 3.5), (1.6, 3.6), (1.7, 2.9)) for c in (-0.2, 0.2)], WATER[1])
    for k, (x, h, w) in enumerate(((-6.6, 2.7, 0.24), (-5.2, 1.7, 0.18), (-4.3, 2.9, 0.2), (-1.2, 1.5, 0.2), (0.7, 1.2, 0.22), (3.8, 5.6, 0.16), (5.2, 5.0, 0.2))):  # the drips hang where they fell
        lathe(s, (x, h, 0), [(0.02, -w * 1.1), (w, 0), (w * 0.6, w * 1.3), (0.02, w * 3)], WATER[3 + k % 2], 6)
    for k in range(4):  # folded
        s.hull([(4.2 + x * (1.55 - 0.1 * k), 1.3 + 0.5 * k + y_, 3.4 + z * (1.2 - 0.05 * k)) for x in (-1, 1) for z in (-1, 1) for y_ in (0, 0.42)] + [(4.2, 1.55 + 0.5 * k, 4.75 - 0.05 * k)], WATER[2 + k % 2])
    return s


def tea_table():
    """Tea for three with nobody there."""
    s = lathe(Shape(), (0, 0, 0), [(2.0, 0), (1.8, 0.3), (0.6, 0.8), (0.5, 2.6), (1.4, 3.1), (4.1, 3.2), (4.3, 3.4), (4.2, 3.6), (0.02, 3.62)],
              lambda i, k: (STONE, STONE, PALE, PALE, WOOD, METAL, METAL, tone((LEAF[0], LEAF[1])[k % 2], 0.04))[i], 20)
    for k, a in enumerate((0.5, 2.7, 4.5)):
        x, z = math.sin(a) * 6.4, math.cos(a) * 6.4
        lathe(s, (x, 0, z), [(0.9, 0), (0.6, 0.6), (0.6, 1.3), (1.5, 1.7), (1.6, 2.0), (1.2, 2.3)], lambda i, j: (STONE, PALE, METAL, ACCENT[0], ACCENT[1])[i], 12)
        if k == 2:
            continue  # the third cup is the one being filled, or being drunk: it is with the pot
        x, z = math.sin(a) * 2.9, math.cos(a) * 2.9
        cup(s, (x, 3.65, z), 1.0, 40 * k)
    lathe(s, (-2.6, 3.62, 0.3), [(1.2, 0), (1.35, 0.12), (1.1, 0.16)], PALE, 12)
    for k in range(4):
        blob(s, (-2.6 + math.sin(1.6 * k) * 0.6, 4.0 + (0.45 if k == 3 else 0), 0.3 + math.cos(1.6 * k) * 0.6), (0.42, 0.28, 0.42), WALLS[3], 8, 4)
    return s


def cup(s, at, k=1.0, yaw=0.0, roll=0.0):
    one = lathe(Shape(), (0, 0, 0), [(1.1, 0), (1.15, 0.12), (0.45, 0.16), (0.5, 0.4), (0.85, 0.9), (0.95, 1.5), (0.8, 1.5), (0.7, 1.15)], lambda i, j: (PALE, PALE, PALE, WALLS[0], ACCENT[0] if j % 4 == 0 else PALE, PALE, WATER[2])[i], 12)
    tube(one, curve([(0.8, 1.3, 0), (1.45, 1.2, 0), (1.35, 0.7, 0), (0.75, 0.6, 0)], 5), [0.1] * 6, PALE, 5, side=(0, 0, 1))
    return tip(s, one, at, yaw=yaw, roll=roll, scale=k)


def teapot():
    """Twice the size it should be, tipped by nobody."""
    p = Shape()
    blob(p, (0, 0, 0), (2.7, 2.35, 2.7), lambda m: tone(METAL if abs(m[1]) < 0.13 else ROOFS[2] if (math.atan2(m[0], m[2]) * 4 / math.pi) % 2 < 1 else shade(ROOFS[2], 1.18), 0.04), 20, 11)
    lathe(p, (0, 0, 0), [(1.45, 2.0), (1.55, 2.2), (1.2, 2.65), (0.5, 2.9), (0.25, 3.0)], lambda i, k: (METAL, PALE, PALE, METAL)[i], 16)
    p.add(bloom(0.95), (0, 2.95, 0))
    tube(p, curve([(2.2, -0.5, 0), (3.6, 0.1, 0), (3.9, 1.6, 0), (4.9, 2.4, 0)], 8), np.linspace(0.85, 0.34, 9), lambda i, k: METAL if i in (0, 7) else ROOFS[2], 10, side=(0, 0, 1))
    tube(p, curve([(-2.2, 1.2, 0), (-4.2, 1.9, 0), (-4.7, 0, 0), (-3.6, -1.3, 0), (-2.3, -1.1, 0)], 11), [0.36] * 12, METAL, 9, side=(0, 0, 1))
    lathe(p, (0, 0, 0), [(1.2, -2.6), (1.5, -2.5), (1.3, -2.0)], METAL, 14)
    s = tip(Shape(), p, (-2.2, 10.6, -0.4), roll=-34)
    return cup(s, (3.6, 6.2, -0.4), 1.25, roll=14)


def tea_water():
    """The tea takes its time: on the way to the cup it goes once round for the pleasure of it."""
    mouth = np.array((-2.2, 10.6, -0.4)) + (4.9 * math.cos(math.radians(34)) + 2.4 * math.sin(math.radians(34)), 2.4 * math.cos(math.radians(34)) - 4.9 * math.sin(math.radians(34)), 0)
    line = [tuple(mouth), tuple(mouth + (0.9, -0.1, 0)), (4.7, 9.3, -0.4), (5.0, 8.4, 0.1), (4.2, 7.9, 0.3), (3.2, 8.5, 0.2), (3.1, 9.6, -0.2), (3.7, 10.0, -0.5), (4.1, 9.0, -0.8), (3.6, 7.4, -0.4)]
    s = tube(Shape(), curve(line, 26), [0.3 + 0.07 * math.sin(k * 1.1) for k in range(27)], lambda i, k: WATER[(3, 4, 2, 3)[(i // 2 + k // 3) % 4]], 8, side=(0, 0.35, 0.94))
    for x, y, z, w in ((5.6, 9.4, 0.3, 0.2), (5.5, 7.8, -0.9, 0.15), (2.5, 7.6, 0.4, 0.18), (4.6, 10.6, 0.2, 0.14)):
        lathe(s, (x, y, z), [(0.02, -w * 1.1), (w, 0), (w * 0.6, w * 1.3), (0.02, w * 3)], WATER[4], 6)
    return s


def punt():
    """A small boat rowing itself straight up a standing sheet, bow to the sky. Local +Z is away from the water's face, z = 0."""
    s, n = Shape(), 7
    half = lambda u: 1.75 * math.sin(math.pi * (0.1 + 0.8 * u)) ** 0.7 * (1 - 0.25 * u)  # noqa: E731
    for k in range(n):  # hull planks, station by station, from stern to bow
        a, b = k / n, (k + 1) / n
        for side in (-1, 1):
            for (x0, z0), (x1, z1), c in (((0.0, -0.35), (0.62, -0.2), 0.74), ((0.62, -0.2), (0.94, 0.55), 0.9), ((0.94, 0.55), (1.06, 1.25), 1.06)):
                pts = []
                for u in (a + 0.004, b - 0.004):
                    lift = 0.9 * max(0, u - 0.7) ** 1.2 * 2.2
                    for x, z in ((x0, z0), (x1, z1)):
                        for t_ in (0, 0.17):
                            pts.append((side * (half(u) * x - t_ * 0.7), -5 + 10 * u, z + lift + t_))
                s.hull(pts, tone(shade(WOOD, c), 0.05))
    for u in (0.3, 0.62):
        s.box((0, -5 + 10 * u, 0.75), (half(u) * 1.9, 0.9, 0.2), WALLS[1])
    for side in (-1, 1):
        rail = [(side * half(u) * 1.08, -5 + 10 * u, 1.3 + 0.9 * max(0, u - 0.7) ** 1.2 * 2.2) for u in np.linspace(0.02, 0.98, 9)]
        tube(s, rail, [0.16] * 9, METAL, 5)
        a, b = np.array((side * 0.9, -0.4, 2.1)), np.array((side * 5.0, -2.6, 0.5))  # oars, mid-stroke
        s.beam(a, b, 0.24, PALE, 6)
        d = (b - a) / np.linalg.norm(b - a)
        plume(s, b - d * 0.4, b + d * 2.6, 1.0, (0, 0.2, 1), ACCENT[0], 0.2)
        s.add(ripple(Shape(), side * 5.8, -3.1, 1.1, 0.1, sides=12))
        for k in range(3):  # its wake spreads down the wall
            line = [(side * (1.1 + 0.9 * k + 0.55 * v_), -4.6 - 1.25 * k - 0.9 * v_, 0.12) for v_ in (0, 1, 2, 3)]
            tube(s, line, (0.06, 0.2, 0.16, 0.04), WATER[4], 4)
    bow = (0, 5.3, 2.1)
    tube(s, curve([(0, 4.4, 1.6), (0, 6.2, 2.3), (0, 6.9, 3.6), (0, 6.3, 4.5)], 6), np.linspace(0.3, 0.1, 7), METAL, 6)
    return blob(s, (0, -2.6, 1.3), (0.9, 0.8, 0.55), ACCENT[1], 10, 5)  # a cushion, dented


# ---------------------------------------------------------------- walks, lamps, planting
WALK, STEP, SIDE = 7.4, 1.15, 3.9  # length of one deck; the most one stands over the next; how near its middle may come to a house


def deck():
    s, n = Shape(), 4
    for k in range(n):
        z0, z1 = -WALK / 2 + WALK * k / n, -WALK / 2 + WALK * (k + 1) / n
        a, b = -3.0 - rng.uniform(0, 0.4), 3.0 + rng.uniform(0, 0.4)
        s.box(((a + b) / 2, -0.3 + 0.02 * (k % 2), (z0 + z1) / 2), (b - a, 0.6, z1 - z0 - 0.12), tone((WOOD, WALLS[3])[k % 3 == 1], 0.09))
    for x in (-2.3, 2.3):
        s.poly([(x * e + a, y, b) for y, e, w in ((-14, 1.22, 0.42), (0.9, 1.46, 0.36)) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))] + [(x * 1.5, 1.7, 0)],
               [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (5, 4, 8), (6, 5, 8), (7, 6, 8), (4, 7, 8)], [shade(WALLS[0], 0.72)] * 4 + [PALE] * 4)
    return s


def deck_light():
    s = Shape()
    for x in (-3.15, 3.15):
        s.add(lathe(Shape(), (0, 0, 0), [(0.5, -1.5), (0.68, -0.8)], LIGHT, 5), (x, 0, 0))
    return s


def lamp():
    """Light sits in a round-bellied bowl at the foot. Two reeds bend over it and a leaf catches what rises."""
    s = lathe(Shape(), (0, 0, 0), [(2.0, -2), (1.8, 0.3), (0.72, 1.1), (1.6, 1.9), (1.95, 2.7), (1.1, 2.7)],
              lambda i, k: (FOOT, tone(STONE, 0.05), METAL, shade(METAL, 1.12 if k % 3 else 0.9), PALE)[i], 9)
    for side, high in ((-1, 14.8), (1, 12.6)):
        path = curve([(side * 1.7, -1, -0.8), (side * 2.1, 5, -1.7), (side * 1.2, high * 0.86, -1.8), (side * 0.3, high, 0.4)], 4)
        tube(s, path, np.linspace(0.5, 0.18, 5), PALE if side < 0 else WALLS[0], 5)
        for y, z in ((3.2 + side, 0.9 * side),):  # a leaf blade springing off each stem
            plume(s, (side * 2.0, y, -1.6), (side * 2.4, y + 3.6, -1.6 + 0.4 * z), 0.8, (0, 0.5, 1), LEAF[1 if side > 0 else 0], 0.2)
    lathe(s, (0, 0, 0), [(0.5, 12.0), (3.1, 11.2), (2.2, 12.5), (0.2, 13.5)], lambda i, k: (shade(WARM, 1.25), ROOFS[k // 2 % 2], shade(ROOFS[k // 2 % 2], 1.12))[i], 10, step=0.93)
    curl = curve([(0, 13.4, 0), (0.1, 14.6, 0.2), (0.7, 15.2, 0.3), (1.0, 14.7, 0.3), (0.7, 14.4, 0.3)], 5)
    return tube(s, curl, np.linspace(0.16, 0.06, 6), METAL, 3, side=(0, 0, 1))


def lamp_light():
    s = lathe(Shape(), (0, 0, 0), [(1.15, 2.6), (0.8, 3.8), (0.05, 5.4)], lambda i, k: shade(WARM, (0.95, 1.2)[i]), 7)
    return lathe(s, (0, 0, 0), [(1.5, 11.25), (0.4, 11.75)], WARM, 5)


def line_post():
    s = lathe(Shape(), (0, 0, 0), [(2.4, -6), (2.1, 0.4), (1.4, 1.2), (1.2, 3)], lambda i, k: (FOOT, STONE, PALE)[i], 7)
    one = Shape()
    HOOK["RW_LINE_POST"] = tuple(np.array(neck_post(one, 25, 5, 1.1)) + (0, 1, 0))
    return s.add(one, (0, 1, 0))


SPAN, HANG = 46.0, 3  # how far apart the posts of an overhead line stand


def sag(x):
    return -3.6 * (1 - (x / (SPAN / 2 - 4.6)) ** 2)


def line():
    """A thread of water drawn across the road, with lanterns and cloth hung on it. y = 0 is where it is tied."""
    s, w = Shape(), SPAN / 2 - 4.6
    xs = np.linspace(-w, w, 11)
    tube(s, [(x, sag(x), 0) for x in xs], [0.34 if k % 2 else 0.24 for k in range(11)], lambda i, k: WATER[3 + (i + k) % 2], 4, side=(0, 0, 1))
    for k, x in enumerate(np.linspace(-w, w, HANG + 2)[1:-1]):
        s.add(lantern(), (x, sag(x), 0), scale=0.62)
    for k, x in enumerate(np.linspace(-w, w, 13)[1:-1:2]):
        s.hull([(x + a, sag(x + a) - 0.15 + b, z) for a, b in ((-1.1, 0), (1.1, 0), (0.7, -2.6), (-0.1, -4.2)) for z in (-0.07, 0.07)], ACCENT[k % 2])
    return s


def line_light():
    s, w = Shape(), SPAN / 2 - 4.6
    for x in np.linspace(-w, w, HANG + 2)[1:-1]:
        s.add(lantern_light(), (x, sag(x), 0), scale=0.62)
    return s


def bench():
    s = Shape()
    for x in (-2.9, 2.9):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((-2.5, -1.1), (-2.5, 1.1), (1.7, -1), (1.7, 1.1))], STONE)
        tube(s, [(x, 1.6, -0.9), (x, 4.4, -1.4), (x, 5.8, -2.4)], (0.36, 0.28, 0.1), PALE, 4)
    for k in range(2):
        s.box((0, 1.95, -0.6 + 1.15 * k), (7.6, 0.4, 1.05), tone(WOOD, 0.08))
    return s.box((0, 3.7, -1.72), (7.4, 1.1, 0.35), tone(WOOD, 0.08), pitch=-10)


def reeds():
    s, r = Shape(), np.random.default_rng(4)
    for k in range(12):
        a, q = r.uniform(0, 6.28), 3.4 * math.sqrt(r.uniform(0, 1))
        reed(s, math.cos(a) * q, math.sin(a) * q * 0.7, r.uniform(4, 12), r.uniform(-2.6, 2.6, 2), tone((*LEAF, WALLS[1])[k % 4], 0.08), r.uniform(0.28, 0.44))
    for x, z, h, w in ((-1.2, 0.6, 9.5, 0.8), (0.8, -0.5, 11.5, -0.6)):
        path = curve([(x, 0, z), (x + w * 0.2, h * 0.6, z), (x + w, h, z)], 2)
        tube(s, path, (0.17, 0.15, 0.12), LEAF[1], 3, side=(0, 0, 1))
        lathe(s, path[-1], [(0.3, -0.2), (0.5, 0.4), (0.44, 2.4), (0.05, 3.9)], lambda i, j: (METAL, 0x5A3E2C, METAL)[i], 6)
    s.verts = [(x, y - 1.2, z) for x, y, z in s.verts]
    return s


def lily_bed():
    """A small dark pool, its rim of moss, with leaves on it and one that has begun to climb the air."""
    s = lathe(Shape(), (0, 0, 0), [(7.6, -2.5), (7.4, 0.2), (6.4, 0.75), (5.6, 0.42), (0.02, 0.44)], lambda i, k: (FOOT, tone(LEAF[2], 0.1), shade(FOOT, 1.2), tone(WATER[k % 2 + 1], 0.05))[i], 15, step=0.95)
    for x, z, r, f in ((-2.6, 1.2, 1.9, True), (1.9, 2.6, 1.5, False), (2.2, -1.8, 2.1, True), (-1.4, -2.9, 1.4, False), (0.1, 0.4, 1.0, False), (-4.1, -1.2, 1.0, True)):
        s.add(leaf_pad(r, start=x, rim=0.12), (x, 0.5, z))
        if f:
            s.add(bloom(1.0), (x * 0.9, 0.8, z * 0.8))
    for k in range(6):
        a = 0.4 + 0.27 * k
        reed(s, math.sin(a) * 5.9, math.cos(a) * 5.9, rng.uniform(4, 8), rng.uniform(-1.5, 1.5, 2), LEAF[k % 3])
    return s


# ---------------------------------------------------------------- the village, for keeping out of everyone's way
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
        self.lots = [dict(q, at=np.array(q["at"]), clear=FRONT.get(q["kind"], 17)) for q in self.plan["lots"]]

    def road(self, p):
        """Studs from a point to the nearest road's edge."""
        out = 1e9
        for line, half in self.roads:
            a, d = line[:-1], np.diff(line, axis=0)
            t = np.clip(((p - a) * d).sum(1) / (d * d).sum(1), 0, 1)
            out = min(out, np.hypot(*(a + d * t[:, None] - p).T).min() - half)
        return out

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
            if v.road(p) < 4.4 or any(np.hypot(*(p - q)) < 6.4 for q in laid):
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
                c += [WATER[4] if j in (0, nz - 1) and (i + j) % 4 == 0 else tone(WATER[2 if j in (0, nz - 1) or math.sin(i * 0.8 + j * 1.3) > 0.55 else 1], 0.05) for _ in range(2)]
        s.poly(pts, faces, c)
    return s


def green(v):
    """The arrival place: one great leaf laid in stone and turf, its veins running out from the light in the middle."""
    s, base = Shape(), ground(*v.middle)
    way = v.plan["landmark"][0]["at"] - v.middle
    start = math.atan2(way[0], way[1])

    def lay(points, up, color):
        h = [ground(v.middle[0] + x, v.middle[1] + z) - base for x, z in points]
        n = len(points)
        s.poly([(x, g + y, z) for y in (-0.4, up) for (x, z), g in zip(points, h)], [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], [color] + [shade(color, 0.9)] * n)
    at = lambda a, r: (math.sin(start + a) * r, math.cos(start + a) * r)  # noqa: E731
    cut = 0.16  # half the leaf's cut, which opens to the Heron
    n = 14
    for ring, (r0, r1, parts, c) in enumerate(((3.4, 9.5, 1, LEAF[2]), (9.8, 17.5, 1, WALLS[0]), (17.8, 25.4, 2, LEAF[0]), (25.7, 31.8, 2, STONE))):
        for k in range(n * parts):
            a, b = (cut + (2 * math.pi - 2 * cut) * (k + e) / (n * parts) for e in (0, 1))
            va, vb = (0.42 if k % parts == 0 else 0.1), (0.42 if (k + 1) % parts == 0 else 0.1)
            lay([at(a + va / r0, r0), at(a + va / r1, r1), at(b - vb / r1, r1), at(b - vb / r0, r0)], 0.17 + 0.02 * (ring % 2), tone(c, 0.09))
    for r0, r1 in ((3.4, 17), (17, 32)):
        lay([at(-cut + 0.1 / r0, r0), at(-cut + 0.1 / r1, r1), at(0, r1 * 1.01), at(cut - 0.1 / r1, r1), at(cut - 0.1 / r0, r0)], 0.1, WATER[1 if r0 > 9 else 2])
    for k in range(n + 1):
        a = cut + (2 * math.pi - 2 * cut) * k / n
        lay([at(a - 0.3 / 3.4, 3.4), at(a + 0.3 / 3.4, 3.4), at(a + 0.3 / 32, 32.2), at(a - 0.3 / 32, 32.2)], 0.3, PALE)
    for k in range(28):
        a, b = (cut + (2 * math.pi - 2 * cut) * (k + e) / 28 for e in (0.02, 0.98))
        lay([at(a, 32.4), at(a, 33.6), at(b, 33.6), at(b, 32.4)], 0.24, METAL if k % 6 == 0 else shade(PALE, 0.92))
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
        return self.v.lot(p, 0.6) and np.hypot(*(np.array(p) - self.v.middle)) > 34.5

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
        up, c = self.r.uniform(0.1, 0.2), tone((STONE, STONE, PALE, WALLS[2])[int(self.r.integers(4))], 0.09)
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
        if not self.clear(p) or self.v.road(p) < 1.4:
            return
        for k in range(n):
            q = p + self.r.uniform(-0.9, 0.9, 2)
            x, y, z, h = q[0] - self.v.middle[0], self.y(q), q[1] - self.v.middle[1], self.r.uniform(0.5, 1.1)
            self.green.poly([(x - 0.07, y, z), (x + 0.07, y, z), (x, y, z + 0.1), (x, y + h, z)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], LEAF[2])
            ring = [(x + math.sin(a) * 0.36, y + h + 0.12, z + math.cos(a) * 0.36) for a in (2 * math.pi * j / 5 + k for j in range(5))]
            self.green.poly([*ring, (x, y + h - 0.12, z), (x, y + h + 0.3, z)], [(j, (j + 1) % 5, 6) for j in range(5)], [tone(color, 0.08), tone(color, 0.08), shade(color, 0.85), shade(color, 1.1), color])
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
                       (flowers, lambda q: self.flowers(q, (ACCENT[0], ACCENT[1], 0xD9B23F, PALE)[int(self.r.integers(4))]))):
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
            if v.road(q) > 0 and g.r.uniform() < 0.6:
                g.flowers(q, (ACCENT[0], 0xD9B23F, PALE)[int(g.r.integers(3))], 4)
                g.stone(q + g.r.uniform(-2, 2, 2), g.r.uniform(0.8, 1.7))
    ring = np.linspace(0.62, 2 * math.pi - 0.62, 26) + math.atan2(*front)  # the Heron's room, but for its door
    way = [np.array((math.sin(a), math.cos(a))) for a in ring]
    g.bank([spot + d * 16.9 for d in way], way, 3.6, 1.0)
    g.round(spot, 19.4, 26, 6, 12, 2.0)
    side = np.array((front[1], -front[0]))
    for k in range(34):  # stepping stones from its door to the green
        g.stone(spot + front * (19 + 1.05 * k) + side * g.r.normal(0, 1.6 + 0.05 * k), g.r.uniform(0.7, 1.5))
    for p, r, tufts, stones, flowers in foots:
        g.round(p, r, tufts, stones, flowers)
    for p, way in ends:  # where a walk comes down to the ground
        for k in range(9):
            g.stone(p + way * (4.4 + 0.9 * k) + np.array((way[1], -way[0])) * g.r.uniform(-3, 3), g.r.uniform(0.6, 1.25))
        for s_ in (-1, 1):
            g.tuft(p + way * 3.4 + np.array((way[1], -way[0])) * s_ * 4.4, 2.2)
    for track, half in v.roads:  # the roads fray at their edges
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(track, axis=0).T))]
        t, burst = 0.0, 0
        while t < far[-1]:
            p = np.array([np.interp(t, far, track[:, 0]), np.interp(t, far, track[:, 1])])
            q = np.array([np.interp(t + 2, far, track[:, 0]), np.interp(t + 2, far, track[:, 1])])
            t += g.r.uniform(2, 4.8) if burst % 6 else g.r.uniform(6, 12)
            burst += 1
            if np.hypot(*(p - v.middle)) > 268 or np.hypot(*(q - p)) < 0.1:
                continue
            n = np.array((-(q - p)[1], (q - p)[0])) / np.hypot(*(q - p))
            for s_ in (-1, 1):
                off = half + g.r.normal(-2.2, 2.4)
                g.stone(p + n * s_ * off, g.r.uniform(0.45, 1.35))
                if g.r.uniform() < 0.28:
                    g.tuft(p + n * s_ * (half + g.r.uniform(1.2, 4)), g.r.uniform(1, 2.2))
                if g.r.uniform() < 0.09:
                    g.flowers(p + n * s_ * (half + g.r.uniform(1.6, 4.4)), (ACCENT[0], ACCENT[1], 0xD9B23F, PALE)[int(g.r.integers(4))])
    return g


# ---------------------------------------------------------------- the set
def main():
    kit, v = Set("city_reedwick_works"), Village()
    put = lambda mesh, p, yaw, y, scale=1.0: kit.place(mesh, p[0], p[1], yaw, y=y, scale=scale)  # noqa: E731
    count = {}

    kit.mesh("RW_LANTERN", lantern(), solid=False, anim="Sway")
    kit.mesh("RW_LANTERN_GLOW", lantern_light(), solid=False, anim="Sway", effect="Lamp")
    kit.mesh("RW_RING_GLOW", ring_light(), solid=False)
    for name, make in (("RW_RING_HERON", ring_heron), ("RW_RING_REEDS", ring_reeds), ("RW_RING_END", ring_end), ("RW_LINE_POST", line_post)):
        kit.mesh(name, make())
        if name in ("RW_RING_HERON", "RW_RING_REEDS"):
            kit.fit(name, "RW_RING_GLOW")
        if name in HOOK:
            for part in ("RW_LANTERN", "RW_LANTERN_GLOW"):
                kit.fit(name, part, HOOK[name], scale=0.8 if name == "RW_LINE_POST" else 1.0)
    for name, make in (("RW_WATER_TALL", sheet_tall), ("RW_WATER_LOW", sheet_low), ("RW_WATER_MOON", sheet_moon)):
        kit.mesh(name, make(), effect="Water")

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
            put("RW_RING_HERON" if k % 2 == 0 else "RW_RING_REEDS", m, yaw, top - 0.6)
            put(("RW_WATER_TALL", "RW_WATER_LOW", "RW_WATER_MOON", "RW_WATER_LOW")[k % 4], m, yaw, top - 0.6)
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
    kit.mesh("RW_GATE_HERON", gate_heron())
    way = [cross + d * 17.5 + side * s_ * 27 for s_ in (-1, 1)]
    high = ground(*(cross + d * 17.5))
    for s_, p in zip((-1, 1), way):
        low, _ = under(p, 0, (-5, 5), (-5, 5), 3)
        put("RW_GATE_HERON", p, face(-side * s_), max(low, high - 3))
        v.take(p, 8)
        foots.append((p, 5.9, 12, 3, 4))
    level = np.mean([max(under(p, 0, (-5, 5), (-5, 5), 3)[0], high - 3) for p in way])
    water, m, base = ford(v, ways), cross + d * 17.5 - v.middle, ground(*v.middle)
    water.add(gate_water(), (m[0], level + 0.4 - base, m[1]), face(d))
    kit.mesh("RW_FORD", water, solid=False, effect="Water")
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
    kit.mesh("RW_HERON_POST", room_post())
    kit.mesh("RW_HERON_LINTEL", room_lintel())
    kit.mesh("RW_HERON_ROOF", room_roof())
    kit.mesh("RW_HERON_COLUMN", heron_column(), solid=False, effect="Water")
    kit.mesh("RW_HERON_BIRD", heron(Shape(), False), solid=False)
    kit.mesh("RW_HERON_CORE_GLOW", heron_core().add(room_light()), solid=False, effect="Lamp", emit=(0, 13, 0))  # the lamp is for the room; the body shines by itself
    kit.mesh("RW_HERON_ROOM", room_goods())
    for mesh in ("FLOOR", "LINTEL", "ROOF", "COLUMN", "BIRD", "CORE_GLOW", "ROOM"):
        put(f"RW_HERON_{mesh}", spot, lm["yaw"], y)
    for n_ in range(8):
        put("RW_HERON_POST", spot, lm["yaw"] + 45 * n_ + 22.5, y)
        if n_:
            put("RW_HERON_WINDOW" if n_ in (1, 3, 5, 7) else "RW_HERON_WALL", spot, lm["yaw"] + 45 * n_, y)
    p = turn((0, 85.2, 21.3), lm["yaw"])
    for part in ("RW_LANTERN", "RW_LANTERN_GLOW"):
        kit.place(part, spot[0] + p[0], spot[1] + p[2], lm["yaw"], y=y + p[1], scale=1.9)
    v.take(spot, 22)
    front = turn((0, 0, 1), lm["yaw"])[[0, 2]]
    for far in (24, 32, 40):  # the way up to its door
        v.take(spot + front * far, 7)

    # The market green: leaves that float round the open middle, a stall or a standing pool on each.
    kit.mesh("RW_GREEN", green(v), solid=False)
    put("RW_GREEN", v.middle, 0, ground(*v.middle))
    kit.mesh("RW_SPRING_GLOW", spring_light(), solid=False, effect="Lamp")
    put("RW_SPRING_GLOW", v.middle, 0, ground(*v.middle))
    kit.mesh("RW_STILL_RING", still_ring(), solid=False, anim="Spin", effect="Water")
    put("RW_STILL_RING", v.middle, 0, ground(*v.middle) + 27)
    kit.mesh("RW_PAD_WATER", pad_water(), solid=False, effect="Water")
    kit.mesh("RW_PAD", pad())
    kit.mesh("RW_PAD_GLOW", pad_light(), solid=False)
    for part in ("RW_PAD_WATER", "RW_PAD_GLOW"):
        kit.fit("RW_PAD", part)
    kit.mesh("RW_STALL", stall())
    kit.mesh("RW_STALL_ROOF", stall_roof(), solid=False)
    kit.fit("RW_STALL", "RW_STALL_ROOF")
    kit.mesh("RW_GOOD_BASKET", basket(), solid=False)
    for n_ in range(4):
        a = math.radians(-36 + 24 * n_)
        kit.show("RW_STALL", f"COUNTER_{n_ + 1}", (math.sin(a) * 6.4, 3.44, math.cos(a) * 6.4 - 3), (2.2, 2.6, 2.2), "RW_GOOD_BASKET", yaw=math.degrees(a))
    kit.mesh("RW_MIRROR", mirror())
    kit.mesh("RW_MIRROR_WATER", mirror_water(), solid=False, effect="Water")
    kit.fit("RW_MIRROR", "RW_MIRROR_WATER")
    kit.mesh("RW_THREAD_GLOW", thread(), solid=False, anim="Spin")
    kit.mesh("RW_CARP", carp(), solid=False)
    kit.mesh("RW_ANGLER", angler(), solid=False)
    kit.fit("RW_ANGLER", "RW_THREAD_GLOW", (-5.0, 3.4, 6.7), scale=0.6)
    kit.mesh("RW_FROG", frog())
    for part in ("RW_LANTERN", "RW_LANTERN_GLOW"):
        kit.fit("RW_FROG", part, (0, 9.6, 11.9), scale=0.8)
    kit.mesh("RW_TEA_TABLE", tea_table())
    kit.mesh("RW_TEAPOT", teapot(), solid=False)
    kit.mesh("RW_TEA_WATER", tea_water(), solid=False, effect="Flow")
    kit.fit("RW_TEA_TABLE", "RW_TEAPOT")
    kit.fit("RW_TEA_TABLE", "RW_TEA_WATER")
    kit.fit("RW_TEA_TABLE", "RW_THREAD_GLOW", (-5.6, 9.4, -0.4), scale=0.8)
    kit.mesh("RW_WASHING", washing())
    kit.mesh("RW_WASHING_WATER", washing_water(), solid=False, effect="Water")
    kit.fit("RW_WASHING", "RW_WASHING_WATER")
    kit.mesh("RW_PUNT", punt(), solid=False)
    kit.fit("RW_PUNT", "RW_THREAD_GLOW", (-2.9, -4.4, 1.6), scale=0.7)
    kit.fit("RW_PUNT", "RW_THREAD_GLOW", (2.9, -4.4, 1.6), scale=0.7)
    kit.mesh("RW_HERON_THREAD_GLOW", heron_thread(), solid=False, anim="Spin")
    put("RW_HERON_THREAD_GLOW", spot, lm["yaw"], y)
    onto = ("RW_STALL", "RW_MIRROR", "RW_TEA_TABLE", "RW_STALL", "RW_FROG", "RW_STALL")
    fixed, made = [(spot, 20)] + [(spot + front * f, 6) for f in (24, 32, 40)], 0
    for deg in range(0, 360, 2):
        a = math.radians(deg) + math.atan2(*(spot - v.middle)) + 0.42
        p = v.middle + np.array([math.sin(a), math.cos(a)]) * 50
        if v.free(p, 13.2, 0.5):
            y = under(p, 0, (-9, 9), (-9, 9))[1]
            put("RW_PAD", p, face(v.middle - p), y)
            what = onto[made % len(onto)]
            put(what, p, face(v.middle - p), y + 1.98)
            if what == "RW_MIRROR":
                put("RW_CARP", p, face(v.middle - p), y + 1.98)
                put("RW_ANGLER", p, face(v.middle - p), y + 1.98)
            foots.append((p, 13, 11, 5, 4))
            v.take(p, 13.6)
            fixed.append((p, 13.2))
            made += 1
    count["pads"] = made

    # Boats on the ring: one on the outer face beside the gate, for those who arrive, one on the inner face by the other road.
    way = min(ways, key=lambda w: -np.hypot(*((w[0] + w[1]) / 2 - gate)))
    for side_, near in ((1, gate), (-1, (way[0] + way[1]) / 2)):
        m, yaw, y_ = min(talls, key=lambda q: np.hypot(*(q[0] - near)))
        p = m + turn((0.5 * side_, 0, side_ * 0.75), yaw)[[0, 2]]
        put("RW_PUNT", p, yaw + (0 if side_ > 0 else 180), y_ + 13.4)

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

    # Lamps, seats and lines along the roads and walks.
    kit.mesh("RW_LAMP", lamp())
    kit.mesh("RW_LAMP_GLOW", lamp_light(), solid=False, effect="Lamp", emit=(0, 5, 0))
    kit.fit("RW_LAMP", "RW_LAMP_GLOW")
    kit.mesh("RW_BENCH", bench())
    kit.mesh("RW_LINE", line(), solid=False)
    kit.mesh("RW_LINE_GLOW", line_light(), solid=False)
    kit.fit("RW_LINE", "RW_LINE_GLOW")
    kit.mesh("RW_REEDS", reeds(), solid=False, anim="Foliage")
    kit.mesh("RW_LILY_BED", lily_bed(), solid=False)

    def stand(mesh, p, r, yaw, slope=1.6, road=1.0, y=0.0):
        low, high = under(p, yaw, (-r, r), (-r, r), 3)
        if high - low > slope or not v.free(p, r, road):
            return False
        v.take(p, r)
        put(mesh, p, yaw, low + y)
        if mesh != "RW_REEDS":
            foots.append((p, {"RW_LILY_BED": 7.2, "RW_WASHING": 6}.get(mesh, 1.6), 5, 2, int(mesh != "RW_BENCH")))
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
                if t - since[s_] > 32 and stand("RW_LAMP", p + n * s_ * (half + 4.4), 3.2, face(-n * s_)):
                    since[s_] = t
                elif 13 < t - since[s_] < 19 and count.get("RW_BENCH", 0) < 13:
                    stand("RW_BENCH", p + n * s_ * (half + 6.5), 4, face(-n * s_)) and since.__setitem__(s_, since[s_] + 4)
    for p, yaw in line_spots(v, 12):  # the washing hangs where a road goes by
        if stand("RW_WASHING", p, 9.5, yaw, 2.4, 1.5):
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

    # Reeds and lilies: thick at the foot of the ring, thinner inwards, and never in a doorway.
    tries = np.random.default_rng(11)
    for _ in range(4000):
        a, r = tries.uniform(0, 2 * math.pi), 278 * math.sqrt(tries.uniform(0.04, 1))
        p = v.middle + np.array([math.cos(a), math.sin(a)]) * r
        near = abs(r - 246) < 34 or v.road(p) < 26 or np.hypot(*(p - spot)) < 40
        if not near and tries.uniform() < 0.75:
            continue
        yaw = tries.uniform(0, 360)
        if count.get("RW_LILY_BED", 0) < 8 and stand("RW_LILY_BED", p, 7.6, yaw, 1.3, 2, 0.1):
            continue
        if count.get("RW_REEDS", 0) < 18:
            stand("RW_REEDS", p, 3.4, yaw, 4, 2)
    ends_ = []
    for part in boards:
        for a, b in ((part[0], part[1]), (part[-1], part[-2])):
            way = a[0] - b[0]
            ends_.append((a[0], way / np.hypot(*way)))
    g = dress(v, pieces, foots, ends_, spot, front)
    kit.mesh("RW_GROUND_STONES", g.stones, solid=False)
    kit.mesh("RW_GROUND_GREEN", part_of(g.green, 0), solid=False)
    kit.mesh("RW_GROUND_GREEN_B", part_of(g.green, 1), solid=False)
    for mesh in ("RW_GROUND_STONES", "RW_GROUND_GREEN", "RW_GROUND_GREEN_B"):
        put(mesh, v.middle, 0, ground(*v.middle))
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


def part_of(shape, half):
    """One of two halves of a big laid shape, west and east of the middle, so that neither mesh is too large."""
    s = Shape()
    index = {}
    for f, c in zip(shape.faces, shape.colors):
        if (np.mean([shape.verts[k][0] for k in f]) > 0) == bool(half):
            for k in f:
                if k not in index:
                    index[k] = len(s.verts)
                    s.verts.append(shape.verts[k])
            s.faces.append(tuple(index[k] for k in f))
            s.colors.append(c)
    return s


def d_out(v, p):
    return (p - v.middle) / np.hypot(*(p - v.middle))


def views(kit, v, gate, out, spot, front, hubs, boards):
    m, up = v.middle, ground(*v.middle)

    def look(name, p, q, eye=5.5, to=8.0):
        kit.view(name, (p[0], ground(*p) + eye, p[1]), (q[0], ground(*q) + to, q[1]))
    side = np.array([front[1], -front[0]])
    look("gate", gate + out * 58, gate, 9, 14)
    look("bridge", gate - out * 30 + np.array([out[1], -out[0]]) * 9, gate + out * 14, 12, 0)
    look("arrive", gate - out * 60, m, 6, 18)
    look("heron", spot + front * 40 - side * 58, spot, 6, 44)
    at = {p["mesh"]: np.array(p["at"]) for p in kit.placements}
    for name in ("RW_CARP", "RW_TEA_TABLE", "RW_FROG"):
        p = at[name][[0, 2]]
        d = (m - p) / np.hypot(*(m - p))
        look(name[3:].lower(), p + d * 19 + np.array([d[1], -d[0]]) * 9, p, 7, 9)
    boats = [p for p in kit.placements if p["mesh"] == "RW_PUNT"]
    for n, b in enumerate(boats):
        p, d = np.array(b["at"])[[0, 2]], turn((0.45, 0, 1), b["yaw"])[[0, 2]]
        look(f"punt{n}", p + d * 26, p, 6, 13)
    if "RW_WASHING" in at:
        b = next(p for p in kit.placements if p["mesh"] == "RW_WASHING")
        p, d = np.array(b["at"])[[0, 2]], turn((0.3, 0, 1), b["yaw"])[[0, 2]]
        look("washing", p + d * 19, p, 6, 6)
    look("room", spot + front * 17, spot - front * 8, 6.5, 6)
    look("green", m - front * 30 - side * 12, m + front * 60 + side * 6, 8, 16)
    look("stall", m + side * 22 - front * 8, m + side * 52 - front * 20, 6, 7)
    ring = np.array(v.plan["waters"][5]["at"])
    look("ring", ring - d_out(v, ring) * 38, ring + np.array([-1.0, 26.0]), 6, 10)
    far = np.array(v.plan["waters"][len(v.plan["waters"]) // 2]["at"])
    look("ringout", far + d_out(v, far) * 60 + side * 20, far, 9, 12)
    if boards:
        part = max(boards, key=len)
        look("walk", part[1][0], part[8][0], 7, 1)
        q = part[len(part) // 2][0]
        look("walks", q + front * 34, q, 24, 0)
    look("hub", hubs[4] - front * 26 + side * 8, hubs[4], 14, 0)
    kit.view("above", (m[0] - 250, up + 290, m[1] + 330), (m[0], up - 10, m[1] - 10))


if __name__ == "__main__":
    main()
