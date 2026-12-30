"""Bellmeadow's thirty lots: eighteen homes, five shops, three workshops, three stores and the inn.

A town that rang itself apart and was put back by the same note. Its roofs are bells: flared, cast in dark metal, cracked. Bronze tuning
forks crown them, organ pipes stand where a chimney would, and fins of metal hold the corners. Sound holds weight up here, and nobody remarks
on it: the upper storey of a tower house stands clear of the lower one, and a slab hangs in the air under each great bell. Four homes: LOW
(broad, under a long bell), GABLE (its end to the street, a lower wing), TALL (the parted tower) and LONG, which can be entered. Shops,
workshops, stores, the inn and LONG homes stand in one hall shell of separate walls, drawn 36 wide and scaled, so that a way in always lies
between meshes.

Hall axes: y = 0 is the floor, the front line is z = FRONT, +Z the street. Where all stand comes from continent/bellmeadow.json. The
terrace under each lot reaches deep, because some lots fall 14 studs from side to side. The town's works: city_bellmeadow_works.py.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import fittings as ft
from palettes import TOWNS, WARM
from prop_tools import ROOT, Set, Shape, ground, turn
from sculpt_tools import mix, tine
from town_wayhaven import lathe, shade

T = TOWNS["bellmeadow"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (T[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
CREAM, MINT, LILAC, BLUSH = T["WALLS"]
GREEN, BLUE, TEAL, VIOLET = 0x3F7264, 0x343B49, 0x27504F, 0x7D5630  # cast metal: green with age, black, sea-dark, raw bronze
CORAL, CORAL2 = T["ACCENT"]
BRASS2, LEAF, SOIL, STRAW, TURF = shade(METAL, 0.78), 0x52644A, 0x4E4534, 0x978761, 0x68774F
BRONZE, IRON, LEAD, HEATHER = 0x3E4B40, 0x2C3036, 0x3B4354, 0x716B86
BASE, DRESSED = 0x3F444C, mix(CREAM, STONE, 0.3)  # what goes into the ground, and what a mason has worked
PRONG, BRIGHT, PLATE = 0x96703A, 0xDDB868, 0x31353F  # forks and pipes, their worn edges, and the plates that armour a wall
GABLE_END = 0x2A2D34  # the dark behind the pipes that close a roof's end


def _family(body, stone, dressed, green=TEAL):
    """The colours that one neighbourhood builds with, under the names the builders use."""
    return dict(CREAM=body, MINT=shade(body, 0.92), LILAC=shade(body, 0.96), BLUSH=shade(body, 1.05), STONE=stone, BASE=mix(stone, 0x23262E, 0.62), DRESSED=dressed, TEAL=green)


BONE_, ASH_, SLATE_ = mix(PALE, 0x9A8E7C, 0.3), 0x8C8894, 0x6C7C7E
FAMILIES = {  # bone in the west of the square, sea-dark slate in the north, ash in the east and south
    "HONEY": _family(BONE_, mix(STONE, BONE_, 0.5), shade(BONE_, 1.1)),
    "SAGE": _family(SLATE_, mix(STONE, SLATE_, 0.4), mix(SLATE_, PALE, 0.35), BLUE),
    "LIME": _family(ASH_, mix(STONE, ASH_, 0.5), mix(ASH_, PALE, 0.4)),
}
FAMILY_ROOFS = dict(HONEY=("GREEN", "BLUE", "TEAL"), SAGE=("VIOLET", "BLUE"), LIME=("GREEN", "VIOLET", "TEAL"))  # a green roof never on green stone


def build_in(name):
    """From here on the builders draw in this neighbourhood's stone."""
    globals().update(FAMILIES[name])


# The hall shell, in its own studs.
HIGH, INNER, BACK, FRONT, GAP, RISE = 20.2, 14.8, -11.9, 9.0, 2.6, 13.6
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


def pillows(s, outline, y0, y1, long, color, out=0.35, spread=0.08, skip=None):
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
        if skip and any(skip(*spot_(d, 0)) for d in np.linspace(a, b, 5)):
            continue  # a door stands here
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
    c = tone(color or (STONE, shade(CREAM, 0.9), shade(STONE, 1.08))[int(rng.integers(3))], 0.07)
    bands(s, [[(a, y - 0.7, b) for a, b in edge[::-1]], [(a, y - 0.08, b) for a, b in edge[::-1]], [(x + (a - x) * 0.86, y, z + (b - z) * 0.86) for a, b in edge[::-1]]], shade(c, 0.85), flip=True)
    return s.poly([(x + (a - x) * 0.86, y, z + (b - z) * 0.86) for a, b in edge], [tuple(range(n))], c)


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


def lancet(r, grow=0.0):
    """The outline of a narrow pointed window, about 2 r high, its middle at y = 0."""
    w = r * 0.6 + grow
    return [(x, y - r * 0.95) for x, y in arch(w, r * 1.05, w * 1.5, 2)]


def lean(k, batter):
    """How far out a battered wall stands at the share k of its height: most of it goes in the lowest third."""
    return batter * max(0.0, 1 - k) ** 1.7


def eye(s, g, at, r, yaw=0, box=False, sill=True, lit=True):
    """A small window deep in thick stone: splayed cheeks, a heavy sill, a lattice of iron. box gives it shutters that stand open. g takes
    its light; a room where nobody sits has none (lit False), and with g None the pane is made elsewhere."""
    one, w, low = Shape(), r * 0.6, -r * 0.95
    frame(one, lancet(r), lancet(r, 0.8), -0.3, 1.0, lambda i, k: tone(PRONG if i == 1 else PLATE, 0.1), False)
    slab(one, (-0.08, 0.08), (low, r * 0.85), (0.3, 0.46), IRON)
    for y in (low + r * 0.55, low + r * 1.1):
        slab(one, (-w, w), (y - 0.08, y + 0.08), (0.27, 0.5), IRON)
    if sill:
        one.hull([(x, low + y, z) for x in (-w - 1.15, w + 1.15) for y, z in ((-0.7, -0.1), (-0.7, 0.8), (0, -0.1), (-0.15, 1.35))], tone(PLATE, 0.05))
    if box:
        for q in (-1, 1):
            a = w + 0.9 if q > 0 else -w - 0.9 - w * 1.15
            slab(one, (a, a + w * 1.15), (low + 0.1, r * 0.72), (0.02, 0.3), tone(PLATE, 0.08))
            for y in (low + r * 0.35, low + r * 1.3):
                slab(one, (a - 0.05 * q, a + w * 1.15 - 0.05 * q), (y, y + 0.26), (0.26, 0.42), IRON)
    if g is not None:
        pane = Shape()
        face(pane, lancet(r), 0.17, WARM if lit else shade(DEEP, 0.75))
        (g if lit else one).add(pane, *((at, yaw) if lit else ()))
    return s.add(one, at, yaw)


# ---------------------------------------------------------------- masonry, slates and iron
def pier(s, at, hw, hd, y0, y1, courses, color, batter=0.0):
    """A square pillar of big stones, each course a little out of line with the next."""
    loops, look = [], []
    for k in range(courses):
        a, b = (y0 + (y1 - y0) * (k + e) / courses for e in (0, 1))
        grow = batter * (1 - k / max(1, courses - 1)) + rng.uniform(-0.07, 0.07)
        for y in (a + 0.07 * (k > 0), b - 0.07):
            loops.append(ring(rounded(hw + grow, hd + grow, 0.22, 1, (0, 0), at), y))
        look += [tone(color, 0.09), shade(color, 0.62)]
    return loft(s, loops, lambda i, k: look[i], shade(color, 1.05), False)


def chain(s, a, b, links=4):
    """Slack iron links from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    for k in range(links):
        p, q = a + (b - a) * k / links, a + (b - a) * (k + 1.25) / links
        s.beam(p, q, 0.34 if k % 2 else 0.2, IRON if k % 2 else shade(IRON, 1.25), 4)
    return s


def slates(s, a, b, c, d, rows, cols, color, thick=0.24, first=0):
    """Lapped slates over the plane a, b (its eave, left to right from outside), c, d. A few have slipped, a few were replaced in lead."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    out = np.cross(b - a, (c + d) / 2 - (a + b) / 2)
    out /= np.linalg.norm(out)

    def at(u, v):
        return (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v
    for i in range(rows):
        v0, v1 = i / rows, min(1, (i + 1.12) / rows)
        cuts = [0, *((np.arange(1, cols) + 0.5 * ((i + first) % 2) - 0.25 + rng.uniform(-0.13, 0.13, cols - 1)) / cols), 1]
        for u0, u1 in zip(cuts, cuts[1:]):
            lift, odd = thick * rng.uniform(0.75, 1.2), rng.random()
            slip = 0.35 / rows if odd < 0.03 and i else 0
            k = shade(LEAD, 1.18) if odd > 0.97 else tone(shade(color, 0.95 + 0.1 * i / rows), 0.09)
            p = [at(u0, v0 - slip) + out * lift, at(u1, v0 - slip) + out * lift, at(u1, v1) + out * 0.02, at(u0, v1) + out * 0.02, at(u0, v0 - slip) - out * 0.04, at(u1, v0 - slip) - out * 0.04]
            s.poly(p, [(0, 1, 2, 3), (4, 5, 1, 0)], [k, shade(k, 0.6)])
    return s


BELL = ((1.0, 0.0), (0.985, 0.05), (0.9, 0.12), (0.79, 0.24), (0.715, 0.4), (0.665, 0.58), (0.6, 0.74), (0.47, 0.88), (0.26, 0.97), (0.0, 1.0))  # half width, height


def fork(s, at, high, gap, r, yaw=0.0, color=None):
    """A tuning fork on its stem, y = 0 where its two prongs part. It stands across Z."""
    c, one = PRONG if color is None else color, Shape()
    one.add(tine([(0, -0.18 * high, 0), (0, -0.05 * high, 0), (0, 0.06 * high, 0)], [r * 1.1, r * 1.3, r * 1.5], c, c, 6, steps=2, worn=0))
    for q in (-1, 1):
        one.add(tine([(0, 0, 0), (0, 0.07 * high, q * gap * 0.75), (0, 0.24 * high, q * gap), (0, 0.65 * high, q * gap * 0.96), (0, high, q * gap * 1.25)], [r * 1.3, r * 1.25, r * 1.1, r, r * 0.1], c, BRIGHT, 5, worn=0.3))
    return s.add(one, at, yaw)


def pipes(s, x, z, y0, y1, along="z", r=0.72):
    """Three organ pipes in a row, the middle one tallest, each cut slantwise at its mouth and girt where it was cast."""
    for d, h in ((-1.55, 0.8), (0, 1.0), (1.55, 0.62)):
        px, pz, top = (x, z + d, y0 + (y1 - y0) * h) if along == "z" else (x + d, z, y0 + (y1 - y0) * h)
        c = tone(PRONG if d else mix(PRONG, GREEN, 0.4), 0.06)
        cut = [(px + math.cos(a) * r, top + math.sin(a) * r * 0.9, pz + math.sin(a) * r) for a in np.arange(7) * 2 * math.pi / 7]
        s.hull([(px + math.cos(a) * r, y0, pz + math.sin(a) * r) for a in np.arange(7) * 2 * math.pi / 7] + cut, c)
        s.poly([(px + (a - px) * 0.7, b + 0.04, pz + (e - pz) * 0.7) for a, b, e in cut[::-1]], [tuple(range(7))], shade(DEEP, 0.4))
        for y in (y0 + 1.0, top - 1.5):
            s.cylinder((px, y, pz), r * 1.22, 0.4, BRIGHT if y > y0 + 1.1 else shade(PRONG, 0.8), 7)
    return s


def echo(s, at, yaw, r=1.7):
    """Where a note struck a wall: a stud of metal and the waves that ran from it, each wider than the last. at is on its face, which looks
    along yaw."""
    one = Shape()
    one.hull([(x, y, z) for x, y, z in ((0, -r * 0.2, 0), (0, r * 0.2, 0), (-r * 0.2, 0, 0), (r * 0.2, 0, 0), (0, 0, 0.5))], BRIGHT)
    for n, q in enumerate((0.55, 0.95, 1.35, 1.75)):
        wide = 34 + 5 * n
        for e in (90, -90):  # up and down from it, so that it reads as a sound and not as a letter
            a = [math.radians(e - wide + 2 * wide * k / 5) for k in range(6)]
            for b, c in zip(a, a[1:]):
                one.poly([(math.cos(t) * r * q * 0.8, math.sin(t) * r * q * 0.8 + d, 0.26) for t, d in ((b, -0.11), (b, 0.11), (c, 0.11), (c, -0.11))], [(0, 1, 2, 3) if math.sin(b) > 0 else (3, 2, 1, 0)], tone(PRONG, 0.08))
    return s.add(one, at, yaw)


def roof(hw, hd, rise, ridge, color, wall=None, cols=(11, 9), rows=7, beams=True):
    """A roof cast as a bell; its rim is y = 0 and hw by hd. With an end colour, wall, it is one long bell whose ends are closed by organ
    pipes; without, it narrows on all sides to a crown of half length ridge, and is cracked. Below its lip is a boarded ceiling."""
    s, gable, high = Shape(), wall is not None, [0.45 + rise * b for _, b in BELL]
    streak = rng.uniform(0, 1, 40) ** 2

    def cast(i, k):  # green where the rain runs, bright at the lip where the note leaves
        return tone(BRIGHT if i == 0 else mix(color, GREEN if color != GREEN else BRONZE, 0.55 * streak[k % 40] * (1 - 0.07 * i)), 0.06)
    cut = lambda a: 0.32 - 0.2 * max(0, a - 0.79) / 0.21  # noqa: E731  # how far its corners are cut: little at the lip, or the walls would look out
    r = 0 if gable else cut(1) * min(hw, hd)  # a cracked bell has its corners cut, and so has the ceiling under it
    rim = [(-hw, hd), (hw, hd), (hw, -hd), (-hw, -hd)] if gable else [(r - hw, hd), (hw - r, hd), (hw, hd - r), (hw, r - hd), (hw - r, -hd), (r - hw, -hd), (-hw, r - hd), (-hw, hd - r)]
    bands(s, [[(x * 0.96, -0.3, z * 0.96) for x, z in rim], [(x * 0.99, 0.5, z * 0.99) for x, z in rim]], shade(PLATE, 0.8))
    for k in range(8):  # boards overhead
        x0, x1 = (hw * 0.955 * (-1 + 2 * (k + e) / 8) for e in (0, 1))
        z, w = (0.955 * (hd - max(0, abs(x) / 0.955 - hw + r)) for x in (x0, x1))
        s.poly([(x0, -0.25, z), (x0, -0.25, -z), (x1, -0.25, -w), (x1, -0.25, w)], [(0, 1, 2, 3)], tone(shade(WOOD, 0.95), 0.08))
    if beams:
        for q in (-0.55, -0.18, 0.18, 0.55):
            slab(s, (q * hw - 0.45, q * hw + 0.45), (-1.05, -0.22), (-hd * 0.74, hd * 0.62), shade(WOOD, 0.8))
    if gable:
        half = [(hd * a, y) for (a, _), y in zip(BELL, high)]
        line_ = half + [(-z, y) for z, y in half[-2::-1]]
        n, m = max(4, round(cols[0] * 0.6)), len(half) - 1
        for k in range(n):
            x0, x1 = (-hw + 2 * hw * (k + e) / n for e in (0, 1))
            bands(s, [[(x, y, z) for z, y in line_] for x in (x0, x1)], lambda _, i: cast(min(i, 2 * m - 1 - i), k * 3 + (i > m)), False, True)  # noqa: B023
        for k in range(0, n + 1, 1 if n < 5 else 2):  # the hoops it was cast in
            x = -hw + 2 * hw * k / n
            x = max(-hw + 0.3, min(hw - 0.3, x))
            sweep(s, [(x, y + 0.02, z) for z, y in line_], [(0.24, 0.34)] * len(line_), tone(PRONG if k in (0, n) else shade(color, 0.7), 0.05), 4, (1, 0, 0))
        for q in (-1, 1):
            x0, x1, z = *sorted((q * (hw - 0.8), q * hw * 0.98)), hd * 0.98  # the ledge before the pipes
            s.poly([(x0, 0.3, z), (x1, 0.3, z), (x1, 0.3, -z), (x0, 0.3, -z)], [(0, 1, 2, 3)], shade(PLATE, 0.8))
            x = q * (hw - 0.75)
            for (z0, y0), (z1, y1) in zip(half, half[1:]):
                s.poly([(x, y0, -z0), (x, y0, z0), (x, y1, z1), (x, y1, -z1)], [(3, 2, 1, 0) if q > 0 else (0, 1, 2, 3)], wall)
            r = hd * 0.092
            for j in range(-3, 4):  # pipes, each as long as the bell lets it be
                z = j * r * 2.12
                top = float(np.interp(-(abs(z) + r), [-a for a, _ in half], [y for _, y in half])) - 0.7
                pts = [(x + q * (0.55 * math.sin(a)), z + math.cos(a) * r) for a in np.linspace(0, math.pi, 4)]
                s.hull([(a, h + (0.5 if h > 1 else 0) * (1 if a == pts[1][0] else 0), b) for a, b in pts for h in (0.6, top)], tone((PRONG, shade(PRONG, 0.82))[j % 2], 0.07))
                y = 0.6 + (top - 0.6) * (0.2 + 0.07 * abs(j))
                s.hull([(x + q * d, y + h, z + e * r * 0.5) for e in (-1, 1) for d, h in ((0.3, 0), (0.62, 0), (0.62, 0.32), (0.3, 0.7))], shade(DEEP, 0.45))
        for q in (-1, 1):
            fork(s, (q * (hw - 1.7), high[-1] + 0.35, 0), rise * 0.5, hd * 0.11, hd * 0.035)
        return s
    size = lambda a: (ridge + (hw - ridge) * a, max(0.4, hd * a))  # noqa: E731
    loops = [ring(rounded(*size(a), cut(a) * min(size(a)), 1, (2, 1)), y) for (a, _), y in zip(BELL[:-1], high)]
    loft(s, loops, cast, shade(color, 0.8), False)
    for i in range(0, len(loops[0]), 5 if len(loops[0]) % 5 == 0 else 7):  # fins on its shoulders
        sweep(s, [loop[i] for loop in loops], [(0.3, 0.42)] * len(loops), tone(PRONG, 0.05), 4, (loops[0][i][2], 0, -loops[0][i][0]))
    for i, out in ((1, 0.12), (4, 0.1)):  # two girdles
        a = BELL[i][0]
        edge = [ring(rounded(size(a)[0] + e, size(a)[1] + e, cut(a) * min(size(a)), 1, (2, 1)), high[i] + h) for e, h in ((-0.2, -0.3), (out + 0.2, -0.2), (out + 0.2, 0.3), (-0.4, 0.45))]
        bands(s, edge, lambda b, k: tone(BRIGHT if b == 2 else PRONG, 0.06))
    x, zig = size(1.0)[0] * 0.34, (0, 0.9, -0.5, 1.0, -0.1, 0.6, 0.3)
    for i in range(6):  # the crack it was silenced by
        w0, w1 = (0.62 * (1 - e / 6) ** 0.7 for e in (i, i + 1))
        (z0, y0), (z1, y1) = ((size(BELL[e][0])[1] + 0.09, high[e]) for e in (i, i + 1))
        s.poly([(x + zig[i] - w0, y0, z0), (x + zig[i] + w0, y0, z0), (x + zig[i + 1] + w1, y1, z1), (x + zig[i + 1] - w1, y1, z1)], [(0, 1, 2, 3)], shade(DEEP, 0.4))
    for q in (-1, 1) if ridge > 2 else (0,):
        fork(s, (q * (ridge + 0.4), high[-2] + 0.6, 0), rise * (0.45 if q else 0.62), hd * (0.1 if q else 0.15), hd * (0.032 if q else 0.05), 0 if q else 90)
    return s


def line(g, outline, y):
    """The note a loose weight rests on: one hair of light."""
    return sweep(g, ring(outline, y), 0.07, LIGHT, 3, (0, 1, 0), True)


def belfry():
    """Four horns astride a hall's ridge, y = 0, that close over a yoke. The bell hangs low between them, from y = 6."""
    s = Shape()
    for x in (-1, 1):
        for z in (-1, 1):
            s.add(tine([(x * 3.5, -4.2, z * 3.1), (x * 4.1, 0.5, z * 3.3), (x * 3.9, 4.4, z * 2.7), (x * 2.7, 7.6, z * 1.3), (x * 1.9, 11.4, z * 0.9)], [0.62, 0.66, 0.6, 0.5, 0.05], PRONG, BRIGHT, 5))
        slab(s, (x * 3.3 - 0.42, x * 3.3 + 0.42), (6.1, 6.9), (-2.2, 2.2), PLATE)
        slab(s, (x * 3.5 - 0.5, x * 3.5 + 0.5), (-0.6, 0.2), (-3.5, 3.5), PLATE)
    slab(s, (-3.8, 3.8), (6.0, 7.0), (-0.55, 0.55), shade(PLATE, 0.85))
    for x in (-2.2, 2.2):
        slab(s, (x - 0.25, x + 0.25), (5.9, 7.08), (-0.66, 0.66), BRIGHT)
    return s


# ---------------------------------------------------------------- ground
def terrace(hw, hd, r, turf):
    """Ground for a house: a deep foot, three courses of worn stones that lean in, a low kerb, and a floor of flags. Nothing here stands more
    than a hand higher than the floor."""
    s = Shape()

    def edge(inset, m=2):
        return rounded(hw - inset, hd - inset, max(1, r - inset * 0.6), m, (3, 2))
    loft(s, [ring(edge(0.1), -26), ring(edge(0.3), -8.2), ring(edge(0.7), -8), ring(edge(0.8), -0.2), ring(edge(1.2), -0.05)],
         lambda i, k: tone(FOOT if i < 2 else shade(FOOT, 0.85) if i == 2 else SOIL, 0.1), shade(BASE, 0.62), False)
    pillows(s, edge(0.5), -8.1, -4.5, 6.2, shade(BASE, 0.75), 0.45)
    pillows(s, edge(0.64), -4.5, -1.3, 5.2, shade(BASE, 0.88), 0.42)
    pillows(s, edge(0.62), -1.35, 0.06, 4.6, shade(BASE, 1.2), 0.5, 0.1)
    bands(s, [ring(edge(0.62), 0.0), ring(edge(1.5), 0.0)], lambda i, k: tone(shade(BASE, 1.2), 0.07))
    nx, nz = (7, 6) if turf else (9, 7)
    for i in range(nx):  # flags in rows, each a little different; round a home some are missing and earth shows
        for j in range(nz):
            if turf and rng.random() < 0.12:
                continue
            x0, x1 = [-(hw - 1.7) + 2 * (hw - 1.7) * (i + e + 0.3 * (j % 2) * (0 < i + e < nx)) / nx for e in (0, 1)]
            z0, z1 = [-(hd - 1.7) + 2 * (hd - 1.7) * (j + e) / nz for e in (0, 1)]
            c = tone((BASE, shade(CREAM, 0.86), shade(STONE, 0.92))[int(rng.integers(3))], 0.06)
            s.poly([(x0 + 0.07, 0.06, z0 + 0.07), (x0 + 0.07, 0.06, z1 - 0.07), (x1 - 0.07, 0.06, z1 - 0.07), (x1 - 0.07, 0.06, z0 + 0.07)], [(0, 1, 2, 3)], c)
    return s


def steps(wide, count, rise, run, bow):
    """A flight whose treads swell outwards, down from y = 0 and z = 0. It simply runs on into the ground."""
    s, w = Shape(), wide / 2
    for k in range(count):
        z, y = run * (k + 1), -rise * (k + 1)
        line = [(x * w, z + bow * (1 - x * x)) for x in np.linspace(-1, 1, 7)] + [(w, -0.6 + k * 0.01), (-w, -0.6 + k * 0.01)]
        lip = [(x * 1.0, q + (0.22 if q > 0 else 0)) for x, q in line]
        c = tone(shade(CREAM, 0.86), 0.07)
        bands(s, [ring(line[:7], y - rise - 0.4), ring(line[:7], y - 0.4)], shade(c, 0.86), False)
        bands(s, [ring(line[:7], y - 0.4), ring(lip[:7], y)], shade(c, 0.94), False)
        face_ = [(x, y, q) for x, q in lip]
        s.poly(face_, [tuple(range(len(face_)))], c)
    for side in (-1, 1):  # cheeks: blocks that step down with the treads, so that none stands up out of the street as a wedge
        a, b = side * (w - 0.1), side * (w + 1.4)
        for k in range(0, count, 2):
            z0, z1, y = run * k + 0.06, run * min(k + 2, count) - 0.06, -rise * (k + 1) + 0.12
            s.hull([(x + (0.12 * side * q), h, z) for x, q in ((a, 0), (b, -1)) for z in (z0, z1) for h in (y - 6.5 if k else -7, y)], tone(shade(BASE, 1.05), 0.07))
    return s


# ---------------------------------------------------------------- what the roofs hang from
def brass_bell():
    """A great resonator of green bronze, worn bright at the lip. Hangs from its loop at the origin, 4.4 high."""
    s = Shape()
    rings = [(1.5, -2.6), (1.75, -3.9), (2.2, -4.4), (2.42, -4.3), (2.36, -3.95), (2.02, -3.3), (1.76, -2.5), (1.8, -2.36), (1.74, -2.2), (1.6, -1.5), (1.62, -1.36), (1.5, -1.0), (1.05, -0.68), (0.3, -0.55)]
    lathe(s, (0, 0, 0), rings, lambda i, k: DEEP if i < 2 else shade(METAL, 0.8) if i < 4 else tone(BRONZE, 0.05) if i not in (6, 7, 9) else shade(BRONZE, 0.8), 20)
    for a in (0, 90):
        s.add(Shape().hull([(x, y, z) for x, y in ((-0.6, -0.65), (0.6, -0.65), (-0.35, 0), (0.35, 0)) for z in (-0.16, 0.16)], IRON), yaw=a)
    return lathe(s, (0, -5.0, 0), [(0.2, 0), (0.5, 0.3), (0.45, 0.7), (0.12, 2.6)], IRON, 8)


# ---------------------------------------------------------------- closed cottages. Their middle is the origin, the door faces +Z
def bare(s, at, yaw, stones=6):
    """The mark a wall bears where the great note struck it; at is on its face, which looks along yaw."""
    return echo(s, at, yaw, 1.25 + 0.1 * stones)


def house(s, at, hw, hd, high, color, y0=0.02, batter=1.35, belt=8.6, corbels=True, door=None):
    """Thick walls that spread towards the ground: big dark stones at the foot, render in quiet patches, a belt course, dressed corners,
    and corbels that carry the eaves. door is the x of a door in the front, where the foot stays clear."""
    rows, cuts = 6, (5, 4)
    grow = lambda y: lean((y - y0) / (high - y0), batter)  # noqa: E731
    loops = []
    for k in range(rows + 1):
        y = y0 + (high - y0) * k / rows
        loops.append(ring(rounded(hw + grow(y), hd + grow(y), 0.4, 1, cuts, at), y))
    stain = rng.uniform(0.78, 1.0, len(loops[0]))  # damp that has crept up from the foot, further in some places
    loft(s, loops, lambda i, k: tone(shade(color, stain[k] + (1 - stain[k]) * min(1, i / 4)), 0.045), shade(WOOD, 0.8))
    for a, b, long, c, out in ((0, 1.7, 4.3, shade(BASE, 0.82), 0.55), (1.7, 3.0, 3.5, BASE, 0.42)) if batter > 0.5 else ():
        q = grow(y0 + a) - 0.12
        pillows(s, rounded(hw + q, hd + q, 0.5, 1, (1, 1), at), y0 + a, y0 + b, long, c, out, skip=None if door is None else lambda x, z: z > at[1] and abs(x - door) < 3.6)
    if belt:
        q = grow(belt)
        edge = lambda e, y: ring(rounded(hw + q + e, hd + q + e, 0.4, 1, (2, 2), at), y)  # noqa: E731
        bands(s, [edge(-0.1, belt - 0.25), edge(0.36, belt), edge(0.36, belt + 0.35), edge(-0.1, belt + 0.6)], lambda i, k: tone((PLATE, PRONG, BRIGHT)[i], 0.07))
    top = high - 0.15
    for cx in (-1, 1):  # a fin of metal up each corner
        for cz in (-1, 1):
            at_ = lambda y, u, v: (at[0] + cx * (hw + grow(y) + u), y, at[1] + cz * (hd + grow(y) + v))  # noqa: E731, B023
            s.hull([at_(y0, 0.95, 0.95), at_(y0, 0.4, -2.3), at_(y0, -2.3, 0.4), at_(top, 0.5, 0.5), at_(top, 0.25, -1.1), at_(top, -1.1, 0.25), at_(top, -0.6, -0.6), at_(y0, -0.6, -0.6)], tone(PLATE, 0.05))
            s.hull([at_(y, u, v) for y, e in ((y0 + 0.3, 1.02), (top, 0.55)) for u, v in ((e, e), (e - 0.3, e - 0.02), (e - 0.02, e - 0.3))], PRONG)
    if corbels:
        for half, deep, yaws in ((hw, hd, (0, 180)), (hd, hw, (90, -90))):
            n = max(3, round(half * 2 / 3.0))
            for yaw in yaws:
                for k in range(n):
                    x = -half + 0.9 + (half * 2 - 1.8) * k / (n - 1)
                    s.add(Shape().hull([(x + e, y, deep + z) for e in (-0.36, 0.36) for y, z in ((high - 0.9, -0.1), (high - 0.7, 0.8), (high - 0.1, 1.0), (high - 0.1, -0.1))] + [(0, high - 2.7, deep + 0.75)], tone(PRONG if k % 2 else PLATE, 0.08)), (at[0], 0, at[1]), yaw)
    return grow


def prop(s, at, yaw, high, out=2.6, wide=1.15):
    """A fin that braces a wall: dark metal under a worn edge; at is the foot of the wall's face, which looks along yaw."""
    one = Shape()
    edge = ((0.02, out), (0.3, out * 0.72), (0.66, out * 0.42), (1.0, 0.0))
    for (a, p), (b, q) in zip(edge, edge[1:]):
        one.hull([(x * w, y * high, z) for x in (-1, 1) for y, z, w in ((a, -0.5, wide), (a, p, wide * 0.4), (b, q, wide * 0.36), (b, -0.5, wide * 0.9))], tone(PLATE, 0.09))
        one.hull([(x * wide * 0.2, y * high, z) for x in (-1, 1) for y, z in ((a, p - 0.2), (a, p + 0.22), (b, q + 0.22), (b, q - 0.2))], PRONG)
    return s.add(one, at, yaw)


def wing_wall(s, x0, x1, z, high=5.0, gate=False):
    """What closes a house's side to its neighbour's: a leaning piece of yard wall under broad copings, from the house to the lot's edge."""
    a, b = sorted((x0, x1))
    s.hull([(x, y, z + q * d) for x in (a, b) for q in (-1, 1) for y, d in ((0.02, 1.35), (high, 0.85))], tone(BASE, 0.05))
    n = max(1, round((b - a) / 2.3))
    for k in range(n):
        u, v = a + (b - a) * k / n + 0.05, a + (b - a) * (k + 1) / n - 0.05
        up = rng.uniform(-0.12, 0.2)
        s.hull([(x, y + up, z + q * d) for x in (u, v) for q in (-1, 1) for y, d in ((high - 0.15, 1.25), (high + 0.3, 1.25), (high + 0.95, 0.16))], tone(PLATE if k % 2 else mix(PRONG, PLATE, 0.25), 0.06))
        for q in (-1, 1):  # two or three faces of stone that stand out of it
            y = rng.uniform(0.8, high - 1.7)
            d = 1.35 - 0.5 * y / high
            s.hull([(x, y + e, z + q * (d + w)) for x in (u + 0.2, v - 0.2) for e, w in ((0, -0.2), (0, 0.16), (1.2, 0.02), (1.2, -0.3))], tone(shade(BASE, 1.25), 0.08))
    return s


def pots(s, x, y, z):
    """The top of a flue: a dark cap, and pipes for the draught to sing in."""
    s.hull([(x + a * w, y + b, z + c * d) for a in (-1, 1) for c in (-1, 1) for b, w, d in ((0, 1.3, 2.3), (0.45, 1.4, 2.4), (0.9, 1.0, 2.0))], tone(PLATE, 0.05))
    return pipes(s, x, z, y + 0.8, y + 6.5, r=0.6)


def mirrored(pair):
    """The same house for the other hand."""
    for one in pair:
        one.verts = [(-x, y, z) for x, y, z in one.verts]
        one.faces = [f_[::-1] for f_ in one.faces]
    return pair


def chimney(s, x, z, high, reach, color=STONE):
    """A stack that stands against a wall which lies reach away towards the house, with a hearth's bulk at its foot."""
    q = -1 if x > 0 else 1
    for (y0, o0, d0), (y1, o1, d1) in zip(((0.02, 1.5, 3.1), (4.2, 1.35, 2.9), (7.6, 1.2, 2.2)), ((4.15, 1.35, 2.9), (7.55, 1.2, 2.2), (10.2, 1.0, 1.25))):
        s.hull([(x + a, y, z + b) for y, out, d in ((y0, o0, d0), (y1, o1, d1)) for a in (-q * out, q * reach) for b in (-d, d)], tone(color, 0.09))
    s.hull([(x + a, y, z + b) for a in (-1.25, 1.25) for b, y in ((-2.6, 9.9), (2.6, 9.9), (-2.4, 11.0), (2.4, 11.0))], PLATE)
    return pipes(s, x, z, 10.5, high + 2.5, r=0.86)


def way_in(s, g, z, x=0.0, deep=2.4, door=CORAL):
    """A closed door as tall as a man needs, deep in a pointed frame of plates between two horns. z is the wall's face."""
    one, lit, out = Shape(), Shape(), 1.8
    inner, outer = arch(2.6, 5.6, 3.2, 2), arch(4.2, 5.4, 5.4, 2)
    frame(one, inner, outer, -deep, out, lambda i, k: tone((PLATE, PRONG, shade(PLATE, 0.7))[i], 0.08), False)
    for q in (-1, 1):  # the horns that hold it
        one.add(tine([(q * 4.7, 0, out * 0.5), (q * 5.0, 3.0, out * 0.6), (q * 4.5, 6.4, out * 0.6), (q * 3.3, 9.4, out * 0.7), (q * 2.2, 13.2, out * 1.1)], [0.75, 0.7, 0.55, 0.42, 0.04], PRONG, BRIGHT, 5))
    for k in range(4):  # plates
        a, b = -2.58 + 1.29 * k, -2.58 + 1.29 * (k + 1) - 0.07
        top = [5.6 + 3.2 * (1 - abs(v) / 2.6) for v in (a, min(b, 2.6))]
        one.poly([(a, 0.1, 0.16), (b, 0.1, 0.16), (b, top[1], 0.16), (a, top[0], 0.16)], [(0, 1, 2, 3)], tone(door, 0.1))
    for y in (1.4, 5.3):  # chevrons across both leaves
        for q in (-1, 1):
            one.hull([(q * u, y + v + e, w) for u, v in ((0.05, 0.9), (2.55, 0)) for e, w in ((0, 0.1), (0.5, 0.1), (0.05, 0.36), (0.45, 0.36))], PRONG)
    lathe(one, (1.75, 3.3, 0.42), [(0.34, 0), (0.38, 0.1), (0.34, 0.2)], IRON, 7)
    one.hull([(u, y, v) for u in (-2.9, 2.9) for y, v in ((0.02, 0), (0.42, 0), (0.42, out + 0.6), (0.02, out + 0.9))], shade(BASE, 1.25))
    one.beam((3.7, 9.4, out - 0.9), (3.7, 9.1, out + 0.55), 0.12, IRON, 4)
    for y in (7.5, 9.0):
        one.box((3.7, y, out + 0.55), (0.95, 0.2, 0.95), IRON)
    lit.box((3.7, 8.25, out + 0.55), (0.55, 1.2, 0.55), WARM)
    s.add(one, (x, 0, z))
    g.add(lit, (x, 0, z))
    return s


def low_home(color=CREAM, door=None):
    """Broad and low, with a great chimney at one end and small windows under the eaves."""
    s, g, (hw, hd, high), (x, _) = Shape(), Shape(), LOW, LOW_AT
    grow = house(s, LOW_AT, hw, hd, high, color, door=-1.6)
    way_in(s, g, hd + grow(0), -1.6, 1.5, shade(WOOD, 1.05) if door is None else door)
    front, left, right = lambda y: hd + grow(y) - 0.1, lambda y: x - hw - grow(y) + 0.1, lambda y: x + hw + grow(y) - 0.1
    eye(s, g, (6.2, 5.6, front(5)), 1.6, 0, True)
    eye(s, g, (-8.4, 5.6, front(5)), 1.3, lit=False)
    for u, on_ in ((7.0, True), (-8.3, False)):
        eye(s, g, (u, 11.0, front(11)), 1.05, lit=on_)
    for u, on_ in ((-4.4, True), (4.0, False)):
        eye(s, g, (left(5), 5.6, u), 1.5, -90, lit=on_)
    eye(s, g, (left(11), 11.0, 0), 1.05, -90, lit=False)
    prop(s, (left(0.5) - 0.1, 0, -0.2), -90, 8.0)
    for u, on_ in ((-5.8, False), (4.4, True)):
        eye(s, g, (u, 5.6, -front(5)), 1.5, 180, True, lit=on_)
    eye(s, g, (-0.8, 11.0, -front(11)), 1.05, 180, lit=False)
    prop(s, (-0.8, 0, -front(0.5)), 180, 8.0, 1.6)
    eye(s, g, (right(5), 5.6, 4.6), 1.4, 90, lit=False)
    chimney(s, x + hw + 1.9, -2, 25.5, 2.3, BASE)
    bare(s, (3.4, 12.0, front(12) - 0.1), 0, 4)
    bare(s, (left(11), 11.2, -5.4), -90, 4)
    wing_wall(s, left(2) + 0.6, -13.9, 3.6)
    wing_wall(s, right(2) - 0.6, 13.9, 3.6)
    return s, g


PART = 2.7  # how far a tower house has come apart
TRANSOM = 11.0  # over a hall's door the arch is closed down to here
LOW_AT, LOW, TALL = (-1.0, 0.0), (9.8, 8.4, 14.0), (6.7, 14.7, 7.7)  # where LOW's middle lies and its half sizes and height; TALL's lower half width and height, upper half width
GABLE_AT, GABLE = (-5.2, -2.2), (6.6, 7.0, 14.2)


def gable_home(color=BLUSH, door=CORAL):
    """A tall end to the street and a lower wing set back beside it, whose own roof is part of it. A wall closes the yard before the wing."""
    s, g, (hw, hd, high), (x, z) = Shape(), Shape(), GABLE, GABLE_AT
    house(s, (7.0, -2.6), 5.0, 4.6, 9.2, MINT, batter=1.0, belt=0)
    grow = house(s, GABLE_AT, hw, hd, high, color, door=x)
    front, left, back = lambda y: z + hd + grow(y) - 0.1, lambda y: x - hw - grow(y) + 0.1, lambda y: z - hd - grow(y) + 0.1
    way_in(s, g, z + hd + grow(0), x, 1.5, door)
    wing = roof(6.0, 5.8, 5.2, 0, TEAL, GABLE_END, (7, 6), 4, False)
    s.add(wing, (7.1, 9.5, -2.6))
    eye(s, g, (x, 12.6, front(12.6)), 1.15)
    eye(s, g, (5.6, 5.2, 2.35), 1.5, 0, True)
    eye(s, g, (10.2, 5.2, 2.35), 1.1, lit=False)
    eye(s, g, (12.2, 5.2, -2.6), 1.4, 90, lit=False)
    for u, on_ in ((-5.6, True), (1.6, False)):
        eye(s, g, (left(5), 5.6, u), 1.5, -90, lit=on_)
    prop(s, (left(0.5) - 0.1, 0, -2.0), -90, 9.0, 2.0)
    eye(s, g, (x, 5.6, back(5)), 1.5, 180, True)
    eye(s, g, (x, 12.0, back(12)), 1.05, 180, lit=False)
    pier(s, (x, -6.4), 1.15, 1.05, high - 1, 29.0, 8, BASE, 0.15)
    pots(s, x, 29.0, -6.4)
    bare(s, (left(10), 11.4, 0.6), -90)
    bare(s, (x + 3.6, 11.8, back(11.8)), 180, 4)
    # the yard before the wing
    wing_wall(s, 3.6, 12.2, 11.0, 3.6)
    s.hull([(13.4 + q * w, y, 10.9 + e * w) for q in (-1, 1) for e in (-1, 1) for y, w in ((0.02, 1.25), (5.4, 0.95))], tone(BASE, 0.06))
    s.hull([(13.4 + q * w, y, 10.9 + e * w) for q in (-1, 1) for e in (-1, 1) for y, w in ((5.4, 1.2), (5.8, 1.2), (8.4, 0.05))], tone(PRONG, 0.06))
    one = Shape()
    wing_wall(one, -9.2, 7.0, 0, 3.6)
    s.add(one, (13.4, 0, 1.4), 90)
    return s, g


def tall_home(color=LILAC, door=None):
    """A tower house that has parted: the upper storey stands more than two studs clear of the lower one. Four slack chains and a few
    stones hang in the gap; the stones belong to the wall and have not come down."""
    s, g, (hw, high, up) = Shape(), Shape(), TALL
    grow = house(s, (0, 0), hw, hw, high, color, batter=1.5, corbels=False, door=0)
    front = lambda y: hw + grow(y) - 0.1  # noqa: E731
    way_in(s, g, hw + grow(0), 0, 1.5, shade(TEAL, 0.72) if door is None else door)
    for x, z, a in ((-1, -1, -90), (1, -1, 90), (-1, 1, -90), (1, 1, 90)):
        prop(s, (x * front(0.5), 0, z * (hw - 1.4)), a, 10.5, 2.4)
    y = high + PART
    pick = np.random.default_rng(12)
    loft(s, [ring(rounded(up + q, up + q, 0.5, 1, (3, 3)), h) for q, h in ((-1.6, y - 0.4), (0.35, y + 0.4), (0.45, y + 1.1), (0, y + 1.3))], lambda i, k: tone(shade(BASE, 0.8) if i == 0 else BASE, 0.12), None, DEEP)
    for k in range(9):  # torn stones under the upper storey, and the broken top of the lower one
        a, d = 40 * k + pick.uniform(-12, 12), pick.uniform(4.2, 6.4)
        p = (math.sin(math.radians(a)) * d, math.cos(math.radians(a)) * d)
        s.rock((p[0], y - 0.5, p[1]), (2.4, 1.6, 2.2), tone(BASE, 0.1), k, 9)
        s.rock((p[0] * 0.97, high + 0.1, p[1] * 0.97), (2.3, 1.1, 2.1), tone(DRESSED, 0.1), k + 20, 9)
        if k % 3 == 0:
            s.rock((p[0] * 1.12, high + PART / 2 + 0.2, p[1] * 1.12), (1.0, 0.7, 0.9), tone(BASE, 0.1), k + 40, 8)
    house(s, (0, 0), up, up, y + 8.1, shade(color, 1.05), y + 1.25, 0.05, 0)
    for a in (0, 90, -90, 180):
        t = math.radians(a)
        for d in (-3.0, 3.0) if a in (0, 180) else (0,):
            eye(s, g, (math.sin(t) * (up + 0.1) + d * math.cos(t), y + 4.6, math.cos(t) * (up + 0.1) - d * math.sin(t)), 1.35, a, d == 0, lit=(a + d) % 7 != 3)
    for a in (90, -90, 180):
        t = math.radians(a)
        eye(s, g, (math.sin(t) * front(5.4), 5.6, math.cos(t) * front(5.4)), 1.4, a, lit=a == 90)
        eye(s, g, (math.sin(t) * front(11.4), 11.6, math.cos(t) * front(11.4)), 1.0, a, lit=False)
    for x in (-1, 1):
        for z in (-1, 1):
            chain(s, (x * (hw - 1.2), high - 0.4, z * (hw + 0.1)), (x * (hw - 0.9), y + 0.6, z * (hw + 0.6)))
    bare(s, (4.6, y + 4.0, -up - 0.02), 180, 4)
    for q in (-1, 1):
        wing_wall(s, q * (front(2) - 0.4), q * 13.9, 2.4)
    return s, g


def yard_store():
    """What stands by a door: split logs between two posts under a slated board, and the block they are split on. About 6 by 3."""
    s = Shape()
    for x in (-2.5, 1.5):
        s.box((x, 2.0, 0), (0.4, 4.0, 0.5), shade(WOOD, 0.8))
    for j in range(4):
        for i in range(4 - j % 2):
            x = -1.85 + 0.92 * i + 0.46 * (j % 2)
            s.cylinder((x, 0.5 + 0.8 * j, -0.95), 0.46, 1.9 + rng.uniform(-0.2, 0.3), tone(shade(WOOD, 1.1), 0.14), 6, pitch=90, yaw=0)
    slates(s, (-3.1, 3.9, 1.5), (2.1, 3.9, 1.5), (2.1, 4.9, -1.2), (-3.1, 4.9, -1.2), 2, 4, BLUE)
    s.poly([(-3.1, 3.86, 1.5), (2.1, 3.86, 1.5), (2.1, 4.84, -1.2), (-3.1, 4.84, -1.2)], [(3, 2, 1, 0)], shade(WOOD, 0.7))
    s.cylinder((3.0, 0.03, 0.4), 0.85, 1.5, shade(WOOD, 0.95), 9, top=0.8)
    s.beam((3.0, 1.55, 0.4), (3.9, 3.6, 0.7), 0.2, WOOD, 4)
    s.hull([(2.95 + x, y, 0.4 + z) for x, y in ((-0.35, 1.4), (0.35, 1.5), (-0.2, 2.0), (0.35, 2.1)) for z in (-0.12, 0.12)], IRON)
    return s


# ---------------------------------------------------------------- the hall: thick straight walls
def swell(half, bow, n):
    return [(-half + 2 * half * k / n, bow) for k in range(n + 1)]


def wall(half, bow, color, high=HIGH, thick=1.05, cornice=True, n=6, foot=0.9, belt=None):
    """A wall that faces +Z, its inner face at z = 0. It spreads at the foot; belt is the height of a course that stands out of it."""
    s, line = Shape(), swell(half, bow, n)

    def at(out, y, inside=0.0):
        return [(x, y, z + thick + out) for x, z in line] + [(half, y, -inside), (-half, y, -inside)]
    top = high - (1.6 if cornice else 0)
    loops, look = [at(foot, 0.02, 0.2), at(foot * 0.72, 3.0, 0.2), at(foot * 0.5, 3.15)], [shade(BASE, 0.82), BASE]
    ys = [3.15 + (top - 3.15) * k for k in (0.36, 0.7, 1)]
    for y in ys:
        loops.append(at(foot * 0.5 * (1 - (y - 3.15) / (top - 3.15)) ** 1.5, y))
        look.append(color)
    if cornice:
        loops += [at(0.6, high, 0.25)]
        look += [PLATE]
    inside = [shade(WOOD, 0.85), shade(WOOD, 0.65), *[shade(PALE, 0.88)] * 3, shade(WOOD, 0.8)]
    loft(s, loops, lambda i, k: tone(look[i] if k < n else inside[i] if k == n + 1 else shade(PALE, 0.85), 0.055))
    if belt:
        q = foot * 0.5 * (1 - (belt - 3.15) / (top - 3.15)) ** 1.5
        rows = [[(x, belt + h, z + thick + q + e) for x, z in line] for h, e in ((-0.25, -0.1), (0, 0.36), (0.35, 0.36), (0.6, -0.1))]
        bands(s, rows, lambda i, k: tone((PLATE, PRONG, BRIGHT)[i], 0.07), False)
    for k in range(round(half / 1.6)):  # stones that show at the foot
        x, y = rng.uniform(-half + 1.4, half - 1.4), rng.choice((0.3, 1.5))
        s.hull([(x + e, y + h, bow + thick + foot * (1 - 0.09 * (y + h)) + w) for e in (-1.2, 1.2) for h, w in ((0, -0.2), (0, 0.2), (1.1, 0.18), (1.1, -0.2))], tone(shade(BASE, 0.9), 0.12))
    return s


def transom():
    """What fills the arch over a pair of doors: a dark lattice in stone, so that the leaves are no taller than they need be."""
    s, w = Shape(), DOOR - 0.06
    slab(s, (-w, w), (TRANSOM, TRANSOM + 1.3), (-0.55, 1.5), tone(BASE, 0.05))
    slab(s, (-w, w), (TRANSOM + 1.3, 15.62), (-0.25, 0.25), shade(DEEP, 0.75))
    for x in (-3.4, -1.7, 0, 1.7, 3.4):
        slab(s, (x - 0.14, x + 0.14), (TRANSOM + 1.3, 15.6), (-0.4, 0.45), IRON)
    slab(s, (-w, w), (13.6, 13.9), (-0.42, 0.47), IRON)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y in ((w, TRANSOM - 2.2), (w, TRANSOM + 0.02), (w - 1.7, TRANSOM + 0.02), (w - 1.2, TRANSOM - 0.7)) for z in (-0.4, 1.3)], tone(PLATE, 0.05))
    return s


def eye_both(s, g, x, y, r, z, box=False):
    """A window seen from the street and from the room."""
    eye(s, g, (x, y, z), r, 0, box)
    back = Shape()
    face(back, lancet(r, 0.4), 0.1, shade(STONE, 0.9))
    s.add(back, (x, y, 0), 180)
    if g is not None:
        pane = Shape()
        face(pane, lancet(r), 0.22, WARM)
        g.add(pane, (x, y, 0), 180)
    return s


def hall_side(color):
    """Its middle is the origin; one mesh serves both sides, turned round. The lit panes are in hall_glow()."""
    s = wall(10.3, 0.7, color, belt=12.4)
    eye_both(s, None, 0, 7.4, 2.0, 1.95)
    for x in (-7.4, 7.4):
        eye(s, None, (x, 15.2, 1.7), 1.3)
        one = Shape()
        face(one, lancet(1.3), 0.17, shade(DEEP, 0.75))
        s.add(one, (x, 15.2, 1.7))
    for x in (-10.1, 10.1):  # corner piers of big stones, leaning in
        q = np.sign(x)
        s.hull([(x + q * u, y, 0.65 + v) for y, e in ((0.03, 1.0), (HIGH - 0.2, 0.72)) for u, v in ((1.9 * e, 2.0 * e), (1.45, -1.3), (-1.45, -1.3), (-1.6 * e, 1.5 * e))], tone(PLATE, 0.05))
        s.hull([(x + q * (u + e_), y, 0.65 + v + f_) for y, u, v in ((0.3, 1.85, 1.95), (HIGH - 0.2, 1.33, 1.4)) for e_, f_ in ((0.14, 0.14), (-0.3, 0.05), (0.05, -0.3))], PRONG)
    for x in (-5.0, 5.0):  # buttresses between
        prop(s, (x, 0, 1.55), 0, 13.6, 2.1, 1.0)
    return bare(s, (0.4, 15.4, 1.62), 0, 5)


def hall_back():
    s = wall(15.9, 0.75, MINT, HIGH - 0.15, n=8, belt=12.4)
    for x in (-7.4, 7.4):
        eye(s, None, (x, 7.4, 2.0), 2.0, box=True)
        eye(s, None, (x, 15.4, 1.7), 1.3)
        one = Shape()
        face(one, lancet(1.3), 0.17, shade(DEEP, 0.75))
        s.add(one, (x, 15.4, 1.7))
    for x in (-12.6, 0, 12.6):
        prop(s, (x, 0, 1.6), 0, 14.4, 2.0, 1.1)
    bare(s, (3.6, 6.2, 1.95), 0)
    return bare(s, (-3.4, 15.5, 1.7), 0, 5)


def hall_head():
    """Over the front: a beam cased in metal, and a hood that flares like a bell's lip on four horns. It and the walls are apart."""
    s, w = Shape(), INNER - 0.05
    slab(s, (-w, w), (15.7, 17.5), (7.3, 9.25), PLATE)
    slab(s, (-w, w), (17.5, HIGH - 0.02), (7.5, 8.9), shade(PLATE, 1.2))
    for x in (-10.4, -3.5, 3.5, 10.4):
        slab(s, (x - 0.35, x + 0.35), (15.6, 17.6), (7.2, 9.36), PRONG)
    for q in (-1, 1):  # what the beam's ends rest on
        s.hull([(q * x, y, z) for x, y in ((w, 15.68), (w - 1.9, 15.68), (w, 13.0)) for z in (7.5, 9.0)], tone(PRONG, 0.05))
    n, line_ = 9, ((8.95, 19.75), (10.1, 18.5), (11.5, 17.75), (12.9, 17.25))  # a hood with the flare of a bell's lip
    for k in range(n):
        x0, x1 = (-w - 0.6 + (2 * w + 1.2) * (k + e) / n for e in (0, 1))
        for d, flip in ((0.12 * (k % 2), False), (-0.2, True)):
            bands(s, [[(x, y + d, z) for z, y in line_[::-1]] for x in (x0, x1)], lambda _, i: tone(BRIGHT if i == 0 and not flip else shade(LEAD, (1.1, 0.9)[k % 2]), 0.06), False, not flip)  # noqa: B023
    slab(s, (-w - 0.6, w + 0.6), (16.95, 17.4), (12.55, 12.95), PRONG)
    for x in (-13.6, -4.6, 4.6, 13.6):
        s.add(tine([(x, 15.2, 9.1), (x, 15.5, 10.6), (x, 16.6, 12.3), (x, 18.6, 13.4)], [0.42, 0.42, 0.34, 0.04], PRONG, BRIGHT, 5))
    return s


def hold():
    """What a hanging roof hangs from: nothing but the note of a bronze tongue at each front corner. The chains beside them are slack."""
    s = Shape()
    for q in (-1, 1):
        x = q * (INNER + 1.75)
        s.box((x, HIGH + GAP + 0.1, 8.2), (1.3, 0.5, 1.3), IRON)
        lathe(s, (x, HIGH - 2.6, 8.2), [(0.25, 0), (0.72, 0.5), (0.78, 1.1), (0.42, 1.9), (0.26, 2.6), (0.26, 5.2)], lambda i, k: shade(METAL, (1.25, 1.2, 1.1, 0.95, 0.9)[i]), 8)
        for z in (3.6, -6.6):
            chain(s, (x, HIGH - 1.0, z), (x - q * 0.2, HIGH + GAP + 0.3, z), 3)
    return s


def hall_glow():
    """All light that every hall has: a pane on each side, two behind and a lamp."""
    g = Shape()
    for side in (-1, 1):
        for x, yaw in ((INNER + 2.12, 90), (INNER - 0.22, -90)):
            pane = Shape()
            face(pane, lancet(2.0), 0, WARM)
            g.add(pane, (side * x, 7.4, -1.5), yaw * side)
        pane = Shape()
        face(pane, lancet(2.0), 0, WARM)
        g.add(pane, (side * 7.4, 7.4, BACK - 2.17), 180)
    return g.box((0, 15.2, -2), (0.9, 1.5, 0.9), WARM)


def hall_roof(color, gabled):
    """Hipped or gabled, so that neighbours differ. It rests on nothing."""
    s = Shape().add(roof(16.4, 13, RISE, 6.4, color, GABLE_END if gabled else None, (12, 10)), (0, 0, -0.7))
    s.beam((0, -0.3, -2), (0, -5.1, -2), 0.16, IRON, 4)  # the lamp's chain
    for y in (-5.05, -6.95):
        s.box((0, y, -2), (1.3, 0.24, 1.3), IRON)
    return s


def bay():
    """Closes a hall's front beside its door: a thick wall with one deep window and a slit over it. Its middle is the origin."""
    half = (INNER - DOOR) / 2 - 0.08
    s, g = wall(half, 0.7, BLUSH, 15.6, 1.05, False, 5, belt=11.2), Shape()
    eye_both(s, g, 0, 6.4, 1.9, 2.0, True)
    return s, g


def leaf():
    """Half of a door, hinge at x = 0, reaching to +X; alike on both faces."""
    s, w, h = Shape(), DOOR - 0.12, TRANSOM - 0.1
    s.hull([(x, y, z) for x in (0.05, w) for y in (0.1, h) for z in (-0.25, 0.25)], shade(CORAL, 0.7))
    for f in (0, 180):
        one, q = Shape(), 1 if f == 0 else -1
        for k in range(4):
            a, b = sorted((q * (0.12 + 1.23 * k), q * (0.12 + 1.23 * (k + 1) - 0.08)))
            slab(one, (a, b), (0.25, h - 0.15), (0.2, 0.38), tone(CORAL, 0.09))
        for y in (1.6, 5.2, 8.8):
            a, b = q * 0.1, q * 4.3
            one.hull([(a, y, 0.3), (a, y + 0.6, 0.3), (a, y, 0.54), (a, y + 0.6, 0.54), (b, y + 0.3, 0.3), (b, y + 0.3, 0.5)], IRON)
            for x in (0.8, 2.0, 3.1):
                one.hull([(q * x + e, y + 0.3 + f_, 0.5) for e in (-0.14, 0.14) for f_ in (-0.14, 0.14)] + [(q * x, y + 0.3, 0.68)], shade(IRON, 1.35))
        lathe(one, (q * 4.2, 4.0, 0.62), [(0.4, 0), (0.45, 0.12), (0.4, 0.24)], IRON, 7)
        s.add(one, yaw=f)
    return s


# ---------------------------------------------------------------- furniture
def hearth(s, at, yaw=0):
    """A square mouth under one great stone, with a hood that narrows upwards. Faces +Z, its back at z = 0."""
    one = Shape()
    for q in (-1, 1):
        pier(one, (q * 2.9, 1.2), 0.85, 1.15, 0.4, 4.4, 3, STONE)
    face(one, [(2.2, 0.4), (2.2, 4.5), (-2.2, 4.5), (-2.2, 0.4)], 0.3, 0x1D1C1C)
    one.hull([(x, y, z) for x in (-4.1, 4.1) for y in (4.4, 5.5) for z in (0.05, 2.6)], tone(CREAM, 0.04))
    one.hull([(x, y, z) for x in (-3.9, 3.9) for y in (0.03, 0.5) for z in (0.05, 3.6)], shade(STONE, 0.85))
    one.hull([(q * x, y, z) for q in (-1, 1) for x, y, d in ((3.6, 5.5, 2.3), (1.5, 9.6, 1.6), (1.4, 13.0, 1.5)) for z in (0.05, d)], shade(PALE, 0.8))
    return s.add(one, at, yaw)


def fire():
    """Flames for a hearth or a furnace; y = 0 is the grate."""
    s = Shape()
    for x, z, h in ((-0.9, 0.1, 1.7), (-0.2, 0.3, 2.7), (0.5, 0, 2.3), (1.0, 0.3, 1.4)):
        s.hull([(x + a * 0.45, b * h, z + c * 0.4) for a, b, c in ((-1, 0.28, 0), (1, 0.28, 0), (0, 0.28, 1), (0, 0.28, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


def bed(s, at, cover, yaw=0):
    """4 wide, 8 long, a plain board at -Z."""
    one = Shape()
    one.box((0, 1.1, 0.2), (4, 1.1, 8), WOOD).box((0, 1.85, 0.3), (3.7, 0.6, 7.5), PALE).box((0, 2.05, 1.5), (3.9, 0.7, 5.2), cover, top=0.94)
    one.box((0, 2.4, -2.5), (2.8, 0.6, 1.6), shade(PALE, 1.08), top=0.8)
    slab(one, (-2.2, 2.2), (0.05, 4.4), (-4.2, -3.8), shade(WOOD, 0.85))
    return s.add(one, at, yaw)


def table(s, at, r=2.3, stools=2, first=30):
    x, _, z = at
    lathe(s, at, [(1.3, 0.03), (0.6, 0.5), (0.5, 2.4), (r, 2.8), (r, 3.2)], lambda i, k: (shade(WOOD, 0.7), shade(WOOD, 0.8), shade(WOOD, 0.8), WOOD)[i], 12)
    for k in range(stools):
        a = math.radians(first + 360 * k / stools)
        lathe(s, (x + math.sin(a) * (r + 1.7), 0, z + math.cos(a) * (r + 1.7)), [(0.8, 0.03), (0.4, 0.5), (0.5, 1.6), (1.0, 1.8), (0.9, 2.2)], lambda i, j, k=k: tone(shade(WOOD, 0.95), 0.05), 7)
    lathe(s, (x + 0.6, 3.2, z + 0.4), [(0.35, 0), (0.45, 0.7), (0.4, 0.75)], METAL, 6)
    return lathe(s, (x - 0.7, 3.2, z - 0.4), [(0.5, 0), (0.85, 0.3), (0.7, 0.35)], CORAL2, 7)


def room():
    """What a LONG home has inside, at a player's scale: room 23 wide, z from -9.2 to 5.6."""
    s = Shape()
    s.poly([(-11.35, 0.08, -9.15), (-11.35, 0.08, 5.45), (11.35, 0.08, 5.45), (11.35, 0.08, -9.15)], [(0, 1, 2, 3)], shade(WOOD, 0.55))
    for k in range(12):  # boards from wall to wall
        x = -11.3 + 22.6 * k / 12
        for z0, z1 in ((-9.1, -2 - 2.5 * (k % 3)), (-1.92 - 2.5 * (k % 3), 5.4)):
            s.poly([(x + 0.04, 0.12, z0), (x + 0.04, 0.12, z1), (x + 1.84, 0.12, z1), (x + 1.84, 0.12, z0)], [(0, 1, 2, 3)], tone(shade(WOOD, 1.35), 0.09))
    lathe(s, (0, 0.13, -1.4), [(5, 0.02), (4.9, 0.12), (3.5, 0.14)], shade(CORAL2, 0.75), 14)
    face_ = [(math.sin(2 * math.pi * (k + 0.5) / 14) * 3.4, 0.33, math.cos(2 * math.pi * (k + 0.5) / 14) * 3.4 - 1.4) for k in range(14)]
    s.poly(face_, [tuple(range(14))], shade(STRAW, 0.85))
    hearth(s, (0, 0, -9.1))
    bed(s, (-8.6, 0, -4.8), BLUE)
    s.box((-5, 1, -8), (2.4, 1.9, 2), WOOD).box((-5, 2.05, -8), (2.7, 0.3, 2.3), IRON)
    table(s, (7.4, 0, -2.2))
    s.box((8.4, 1.5, -8), (5.4, 3, 2), shade(WOOD, 0.85)).box((8.4, 3.15, -7.95), (5.8, 0.35, 2.4), WOOD).box((8.4, 7, -8.5), (5.4, 0.3, 1.2), WOOD)
    for k, c in enumerate((shade(CORAL2, 0.8), STONE, BRASS2, VIOLET)):
        lathe(s, (6.4 + 1.3 * k, 7.15 if k % 2 else 3.35, -8.4), [(0.35, 0), (0.5, 0.5), (0.25, 1), (0.35, 1.2)], c, 6)
    return s


# ---------------------------------------------------------------- shops
def counter():
    """A long oak counter on a stone foot, strapped with iron."""
    s = Shape()
    slab(s, (-6.6, 6.6), (0.03, 0.75), (-1.1, 2.2), shade(STONE, 0.85))
    slab(s, (-6.3, 6.3), (0.75, 3.3), (-0.9, 1.7), shade(WOOD, 0.7))
    for k in range(8):
        x = -6.35 + 12.7 * k / 8
        slab(s, (x + 0.05, x + 1.53), (0.8, 3.25), (1.6, 1.92), tone(WOOD, 0.08))
    slab(s, (-6.95, 6.95), (3.3, 3.8), (-1.15, 2.4), shade(WOOD, 1.12))
    for x in (-5.0, 0, 5.0):
        slab(s, (x - 0.3, x + 0.3), (0.72, 3.42), (1.8, 2.05), IRON)
    return s


def shelf():
    """Three boards under a round head. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    s.hull([(x, y, z) for x, y in arch(3.6, 9.2, 3, 6) for z in (0.05, 0.35)], shade(WOOD, 0.6))
    frame(s, arch(3.5, 9.2, 2.9, 6), arch(4.1, 9.2, 3.5, 6), 0.05, 2.3, WOOD, False)
    for y in (2.4, 5.4, 8.4):
        slab(s, (-3.5, 3.5), (y, y + 0.35), (0.3, 2.4), shade(WOOD, 1.1))
        slab(s, (-3.5, 3.5), (y - 0.1, y + 0.2), (2.35, 2.6), shade(WOOD, 0.8))
    slab(s, (-3.5, 3.5), (0.05, 2.4), (0.3, 1.9), WOOD)
    return s


def pedestal():
    """A short square pillar of dressed stone."""
    s = Shape()
    pier(s, (0, 0), 1.0, 1.0, 0.03, 2.9, 2, STONE, 0.12)
    return s.box((0, 3.13, 0), (3.0, 0.54, 3.0), shade(CREAM, 0.95), top=0.96)


def rack():
    """A dark board on the wall with iron rails and pegs for blades and shields. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    s.hull([(x, y, z) for x, y in [(5.4, 3), (-5.4, 3), (5.7, 9), (-5.7, 9), (3.2, 11.6), (-3.2, 11.6)] for z in (0.05, 0.4)], shade(WOOD, 0.62))
    for k in range(4):
        y = 4 + 1.75 * k
        slab(s, (-5.6, 5.6), (y, y + 0.22), (0.35, 0.65), IRON)
    for x in (-3.7, 0, 3.7):
        for d in (-0.55, 0.55):
            s.box((x + d, 9.3, 0.9), (0.24, 0.4, 1.2), IRON)
    s.box((0, 1.4, 0.95), (11, 2.7, 1.8), WOOD).box((0, 2.85, 1.0), (11.4, 0.35, 2.1), shade(WOOD, 1.1))
    return s


def good_sword():
    """Hangs point down from its guard at y = 5."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.55, 5, 0), (0.55, 5, 0), (0, 5, 0.18), (0, 5, -0.18), (-0.45, 1.2, 0), (0.45, 1.2, 0), (0, 0, 0))], 0xA9AFB0)
    s.box((0, 5.15, 0), (2.4, 0.4, 0.5), METAL)
    s.cylinder((0, 5.3, 0), 0.2, 1.3, CORAL, 4)
    return s.cylinder((0, 6.6, 0), 0.4, 0.45, METAL, 6, top=0.2)


def good_shield():
    """A round one that rings when struck. Faces +Z; y = 0 is its lowest point."""
    s, at = Shape(), (0, 1.9)
    s.hull([(x, y, z) for r, z in ((1.9, 0), (1.9, 0.25), (1.2, 0.6)) for x, y in circle(r, 9, at)], shade(BLUE, 0.9))
    face(s, circle(1.15, 9, at), 0.72, METAL)
    return s.cylinder((0, 1.9, 0.5), 0.7, 0.6, METAL, 6, top=0.25, pitch=90)


def good_flask():
    s = lathe(Shape(), (0, 0, 0), [(0.5, 0), (0.88, 0.5), (0.3, 1.4), (0.26, 1.9)], lambda i, k: (shade(CORAL, 0.8), shade(CORAL2, 0.8), shade(STONE, 1.0))[i], 7)
    return s.cylinder((0, 1.9, 0), 0.36, 0.35, VIOLET, 3)


def good_loaf():
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.95, 0, -0.45), (0.95, 0, -0.45), (-0.95, 0, 0.45), (0.95, 0, 0.45), (-0.7, 0.75, 0), (0.7, 0.75, 0), (-1.15, 0.35, 0), (1.15, 0.35, 0), (0, 0.9, 0))], 0x9C6B3A)
    for x in (-0.45, 0.2):
        s.box((x, 0.72, 0), (0.2, 0.24, 0.66), 0xC9A96C, yaw=25)
    return s


def good_scroll():
    s = Shape()
    s.cylinder((-1.0, 0.42, 0), 0.4, 2, 0xC9BB92, 6, roll=-90)
    s.cylinder((-1.25, 0.42, 0), 0.2, 2.5, METAL, 4, roll=-90)
    return s.cylinder((-0.2, 0.42, 0), 0.5, 0.4, CORAL, 5, roll=-90)


def sign_board():
    """A dark oak board for a trade's figure. It stands on the pentice, stayed back to the wall; z = 0 is its back."""
    s = Shape()
    for k in range(3):
        slab(s, (-2.9, 2.9), (-2.95 + 1.97 * k, -1.03 + 1.97 * k), (0, 0.36), tone(shade(WOOD, 0.72), 0.06))
    for x in (-2.55, 2.55):
        slab(s, (x - 0.22, x + 0.22), (-3.3, 3.3), (-0.12, 0.5), IRON)
        s.beam((x, 2.4, -0.1), (x, 0.4, -3.2), 0.3, IRON, 4)
    return s


# ---------------------------------------------------------------- workshops, in hall studs, each with its trade's figure over the door
def figure(s, draw):
    one = Shape()
    draw(one)
    return s.add(one, (0, 20.6, 14.0))


def cask(s, at, r, h, c=WOOD):
    return lathe(s, at, [(0.8 * r, 0), (r, 0.3 * h), (r, 0.7 * h), (0.8 * r, h)], lambda i, k: tone(c, 0.07), 10)


def crate(s, at, w, c, yaw=0):
    """Boards in a frame: corner posts, a rim above and below, a brace across each side."""
    one, h, c2 = Shape(), w / 2, shade(c, 0.78)
    one.box((0, h, 0), (w * 0.94, w * 0.98, w * 0.94), c)
    for x in (-1, 1):
        for z in (-1, 1):
            one.box((x * h * 0.93, h, z * h * 0.93), (w * 0.13, w, w * 0.13), c2)
    for y in (0.07, 0.93):
        for q in (-1, 1):
            one.box((0, w * y, q * h * 0.95), (w * 0.76, w * 0.13, w * 0.1), c2).box((q * h * 0.95, w * y, 0), (w * 0.1, w * 0.13, w * 0.76), c2)
    for a in (0, 90, 180, 270):
        one.add(Shape().box((0, h, h * 0.95), (w * 1.02, w * 0.11, w * 0.07), c2, roll=45 if a % 180 else -45), yaw=a)
    return s.add(one, at, yaw)


def tool(s, make, at, yaw=0, k=1.0):
    """A piece from fittings.py at a player's size, inside a hall that is drawn larger than it stands."""
    one = Shape()
    make(one, (0, 0, 0))
    return ft.put(s, one, at, yaw, k=k / CRAFT)


def smith():
    """The founder: a furnace with its bellows, a great bell fresh from its pit, hung between posts, and the smith's own corner."""
    s = Shape()
    lathe(s, (-9, 0, -7), [(4.2, 0.03), (4.2, 0.9), (3.9, 1.2), (3.6, 5), (2.8, 7.6), (1.7, 9.2), (1.4, 14), (1.3, 17.2), (1.6, 17.8)], lambda i, k: tone(shade(BASE, (0.7, 0.8, 0.95, 0.95, 0.9, 0.8, 0.75, 0.65)[i]), 0.09), 14)
    for y, r in ((3.0, 3.86), (6.4, 3.3)):  # iron round its belly
        lathe(s, (-9, 0, -7), [(r - 0.2, y - 0.02), (r + 0.1, y), (r + 0.08, y + 0.5), (r - 0.3, y + 0.52)], IRON, 14)
    one = Shape()
    frame(one, arch(1.7, 1.8, 1.7, 5), arch(2.6, 1.8, 2.6, 5), 2.9, 4.5, lambda i, k: tone(DRESSED, 0.08), False)
    face(one, arch(1.75, 1.8, 1.75, 5), 4.0, 0x1D1C1C)
    s.add(one, (-9, 1, -7), 25)
    lathe(s, (3, 0, -5), [(4.4, 0.03), (4.4, 0.8), (3.7, 1.0), (3.6, 0.5)], lambda i, k: (tone(BASE, 0.08), BASE, DEEP)[i], 16)  # pit
    lathe(s, (3, 0, -5), [(2.4, 3.1), (3.2, 2.6), (3.25, 3), (2.5, 4.6), (2.1, 7), (1.7, 8.6), (0.8, 9.4), (0.3, 9.6)], lambda i, k: (DEEP, METAL, tone(BRONZE, 0.05), tone(BRONZE, 0.05), shade(BRONZE, 0.8), BRONZE, BRONZE)[i], 20)
    for q in (-1, 1):
        sweep(s, [(3 + q * 5.4, 0.03, -5), (3 + q * 5.0, 7, -5), (3 + q * 3.6, 11.4, -5), (3, 12.4, -5)], [0.75, 0.6, 0.6, 0.6], WOOD, 4)
    s.beam((3, 9.5, -5), (3, 12.2, -5), 0.5, IRON, 6)
    tool(s, lambda o, p: ft.anvil_on_stump(o, p), (-3.2, 0.03, 0.4), 20)
    tool(s, lambda o, p: ft.bellows(o, p, color=0x5A3A2C), (-12.6, 0.03, -2.0), 160, 0.8)
    tool(s, lambda o, p: ft.tool_board(o, p), (9.6, 0.6, -11.5))
    tool(s, lambda o, p: ft.workbench(o, p, color=shade(WOOD, 1.2)), (9.8, 0.03, -10.0))
    tool(s, lambda o, p: ft.bucket(o, p, color=WOOD, inside=DEEP), (-1.0, 0.03, 1.9))
    for k in range(3):  # small bells in a row, by note
        lathe(s, (11.4, 0.03, -5.4 + 2.6 * k), [(1.1 - 0.18 * k, 0), (0.8 - 0.12 * k, 0.9), (0.6 - 0.1 * k, 1.7 - 0.2 * k), (0.1, 2.0 - 0.25 * k)], BRONZE, 12)

    one = Shape()  # the hammer that strikes it: it hangs there between blows, and nobody holds it
    lathe(one, (0, -1.7, 0), [(0.75, 0), (1.05, 0.2), (1.05, 0.8), (0.75, 1.1), (0.75, 2.3), (1.05, 2.6), (1.05, 3.2), (0.75, 3.4)], lambda i, k: tone(shade(IRON, 1.45), 0.08), 16)
    s.add(tilt(one, pitch=90), (3, 7.6, -0.6))
    sweep(s, [(3, 7.0, -0.6), (3.1, 9.5, -0.5), (3.2, 12, -0.2), (3.2, 13.4, 0.1)], [0.3, 0.26, 0.32, 0.4], WOOD, 8, (0, 0, 1))

    def bell(o):
        o.hull([(x, y, z) for x, y in ((-2.3, -1.6), (2.3, -1.6), (-1.6, -0.4), (1.6, -0.4), (-1.3, 1.1), (1.3, 1.1), (0.5, 2.1), (-0.5, 2.1)) for z in (0, 0.5)], shade(METAL, 0.8))
        o.cylinder((0, -1.9, 0.1), 0.6, 0.7, IRON, 6, pitch=90)
        for x in (-0.9, 0.9):
            o.box((x, 0.2, 0.55), (0.24, 2.4, 0.3), BRASS2, roll=-8 * x)
    return figure(s, bell)


def carpenter():
    """Makes sound boxes: the belly of a bass as long as a cart, on trestles, and boards waiting their turn."""
    s = Shape()
    outline = [(2.6, 0), (2.9, 1.6), (2.2, 3.2), (1.5, 4.4), (1.9, 5.6), (2.0, 6.8), (1.2, 7.8)]
    body = [(x, z) for x, z in outline] + [(-x, z) for x, z in outline[::-1]]
    one = Shape()  # laid flat, its neck to the right
    loops = [[(z - 4, y, x) for x, z in body] for y in (3.4, 4.9)]
    bands(one, loops, lambda i, k: shade(WOOD, 0.85))
    one.poly(loops[1], [tuple(range(len(body)))], shade(WOOD, 1.35))
    one.poly(loops[0], [tuple(range(len(body)))[::-1]], WOOD)
    for q in (-1, 1):
        one.box((0.6, 5.0, q * 0.9), (1.8, 0.14, 0.24), DEEP, yaw=q * 12)
    one.box((6.2, 4.7, 0), (6, 0.6, 0.8), WOOD).box((-1.6, 5.2, 0), (0.4, 0.7, 2), DEEP)
    s.add(one, (-1.5, 0, -2.5))
    for x in (-4.6, 0.6, 4.6):
        for q in (-1, 1):
            s.beam((x, 3.4, -2.5), (x, 0.03, -2.5 + q * 2.2), 0.5, shade(WOOD, 0.8), 4)
    for k in range(6):
        s.hull([(x, y, z + 0.12 * k) for x in (-13.6 + k * 1.3, -12.5 + k * 1.3) for y, z in ((0.03, -9.4), (0.03, -9.8), (12 + k % 3, -11.2), (12 + k % 3, -11.5))], tone((WOOD, STRAW)[k % 2], 0.08))
    s.box((8.4, 1.6, -9.8), (9, 3.1, 3), shade(WOOD, 0.9)).box((8.4, 3.35, -9.7), (9.4, 0.45, 3.4), shade(WOOD, 1.15))
    for k in range(4):  # forks to tune by, in their order
        x, h = 5.6 + 1.8 * k, 3 - 0.45 * k
        for d in (-0.35, 0.35):
            s.box((x + d, 4.6 + h / 2, -9.8), (0.24, h, 0.3), METAL)
        s.box((x, 4.4, -9.8), (0.94, 0.4, 0.3), METAL).box((x, 3.9, -9.8), (0.3, 0.7, 0.3), METAL)
    for k, (x, z) in enumerate(((10.5, -2), (12.2, -3.4), (11.6, 0.2))):
        s.cylinder((x, 0.03, z), 1.0, 2.2 + 1.2 * (k % 2), WOOD, 7)

    def saw(o):
        o.hull([(x, y, z) for x, y in ((-2.6, 0.2), (-2.6, 0.9), (1.2, -0.7), (1.2, 1.4)) for z in (0, 0.3)], shade(STONE, 1.25))
        for k in range(5):
            o.hull([(-2.3 + k * 0.7 + a, y - k * 0.17, z) for a, y in ((-0.3, 0.2), (0.4, 0.1), (0, -0.6)) for z in (0, 0.3)], shade(STONE, 1.25))
        frame(o, circle(0.6, 8, (1.9, 0.4)), circle(1.25, 8, (1.9, 0.4)), 0, 0.6, METAL)
    return figure(s, saw)


def mason():
    """Cuts stone with a note: a block hangs between two forks and comes apart along their hum."""
    s = Shape()
    lathe(s, (0, 0, -4), [(5, 0.03), (5, 0.7), (4.3, 0.9)], tone(STONE, 0.06), 14)
    for q in (-1, 1):
        sweep(s, [(q * 1.2, 0.8, -4), (q * 3.6, 1.8, -4), (q * 4.1, 4.4, -4), (q * 4.0, 12, -4)], [0.55, 0.6, 0.55, 0.45], METAL, 4)
        lathe(s, (q * 4.0, 12, -4), [(0.5, -0.2), (0.55, 0.3), (0.3, 0.5)], METAL, 6)
    one = Shape()
    for i in range(2):
        for j in range(2):
            for k in range(2):
                gap = 0.2 + 0.55 * (j == 1 and i + k == 2)
                p = [(-1.05 - gap, 1.05 + gap)[n] for n in (i, j, k)]
                one.box(tuple(p), (2.0, 2.0, 2.0), tone(CREAM, 0.08), top=0.97)
    s.add(one, (0, 6.4, -4), 30)
    for x, z, w, c in ((-11.6, -9.4, 3.6, STONE), (-8.2, -9.8, 2.6, CREAM), (-11.8, -5.6, 2.6, shade(BLUSH, 0.85)), (-11.4, -9.3, 2.2, LILAC)):
        y = 3.7 if w == 2.2 else 0.03
        s.box((x, y + w / 2, z), (w, w, w), tone(c, 0.05), 8 * w, top=0.94)
    lathe(s, (10, 0, -8.6), [(2.4, 0.03), (2.2, 2.4), (1.2, 2.6), (1.5, 5), (1.0, 7), (1.5, 9), (0.7, 10.4), (0.9, 11.2), (0.2, 12.2)], tone(CREAM, 0.05), 12)
    s.hull([(10 + x, y, z - 8.6) for x, y, z in ((0.6, 2.5, -1.7), (2.1, 2.4, -1.4), (2.2, 8, -1.6), (0, 10, -1.8), (-1.9, 7, -1.7), (-2, 2.4, -1.4), (0, 3, -2.3))], shade(STONE, 0.9))
    for k, (x, z) in enumerate(((9, -2.6), (11, -1), (7.6, -4.2))):
        s.rock((x, 0.6, z), (1.8, 1.4, 1.6), tone(STONE), k, 9)

    def mallet(o):
        o.box((0, -0.6, 0.25), (0.6, 3.6, 0.5), WOOD, roll=20).box((-0.7, 1.2, 0.35), (3, 1.5, 0.7), STONE, roll=20)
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
    return lathe(s, at, [(0.8 * r, 0), (1.1 * r, 0.5 * r), (0.95 * r, 1.4 * r), (0.35 * r, 1.9 * r), (0.55 * r, 2.3 * r)], lambda i, k: (STRAW, STRAW, shade(STRAW, 0.9), shade(STRAW, 0.75))[i], 9)


def stalls():
    """Three stalls along the back with round-topped partitions, troughs and hay, and the horseshoe of its sign."""
    s = Shape()
    for x in (-13.4, -4.6, 4.6, 13.4):
        s.hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((0.03, -11.6), (7, -11.6), (7.6, -9.6), (6.4, -5.6), (4.6, -3), (0.03, -2.6))], tone(shade(WOOD, 0.85), 0.05))
        pier(s, (x, -2.4), 0.55, 0.55, 0.03, 7.4, 2, WOOD, 0.1)
    for x in (-9, 0, 9):
        s.hull([(x + a, y, z) for a, z, y in ((-3.2, -11.6, 3), (3.2, -11.6, 3), (-3.2, -9, 3), (3.2, -9, 3), (-2.6, -11.6, 1), (2.6, -11.6, 1), (-2.6, -9.8, 1), (2.6, -9.8, 1))], WOOD)
        for k in range(3):
            s.rock((x - 1.9 + k * 1.8, 3.2, -10.3), (2.2, 1.6, 1.8), tone(STRAW, 0.08), k, 9)
        s.rock((x + 1.4, 0.4, -6), (3.4, 1.1, 2.8), tone(STRAW, 0.06), 9, 10)
    s.rock((-11, 1.4, 2.2), (4, 3.4, 3.4), STRAW, 21, 14)
    s.box((10.8, 1.0, 1.4), (2.2, 2, 5), STONE).box((10.8, 1.95, 1.4), (1.5, 0.2, 4.2), DEEP)

    def shoe(o):
        t = np.radians(np.linspace(-50, 230, 9))
        frame(o, [(math.cos(a) * 1.1, math.sin(a) * 1.25) for a in t], [(math.cos(a) * 2.1, math.sin(a) * 2.25) for a in t], 0, 0.6, shade(STONE, 1.25), False)
    return figure(s, shoe)


def silo():
    """The grain hangs in a bell turned over, and falls when the bell is rung. Two posts hold it."""
    s = Shape()
    lathe(s, (0, 0, -4), [(0.7, 5.2), (1.4, 5.4), (3.2, 7.2), (4.2, 10.4), (4.8, 13.4), (5.6, 14.6), (5.6, 15.2), (4.8, 15.0), (1, 14.2)], lambda i, k: (METAL, METAL, tone(BRONZE, 0.05), tone(BRONZE, 0.05), BRONZE, METAL, shade(BRONZE, 0.8), STRAW)[i], 18)
    lathe(s, (0, 0, -4), [(4, 0.03), (3.2, 0.9), (1.8, 2.0), (0.4, 3.0), (0.26, 5.3)], lambda i, k: tone(STRAW, 0.07), 10)
    for q in (-1, 1):
        sweep(s, [(q * 7.6, 0.03, -4), (q * 7.2, 6, -4), (q * 6.6, 12, -4), (q * 6.3, 17, -4)], [0.8, 0.6, 0.55, 0.5], WOOD, 4)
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
    """A gallery along the back with three beds, and the inn's sign: a tankard."""
    s, w = Shape(), INN_IN - 0.15
    slab(s, (-w, w), (LOFT - 0.9, LOFT - 0.05), (INN_BACK + 0.1, EDGE), shade(WOOD, 0.85))
    for k in range(8):
        x = -w + 2 * w * k / 8
        slab(s, (x + 0.05, x + 2 * w / 8 - 0.05), (LOFT - 0.3, LOFT), (INN_BACK + 0.15, EDGE + 0.1), tone(WOOD, 0.07))
    slab(s, (-w, w), (LOFT - 1.3, LOFT - 0.3), (EDGE - 0.4, EDGE + 0.35), shade(WOOD, 0.75))
    for x in (-4.6, 4.6, 15.4):  # posts, clear of the way from the door
        sweep(s, [(x, 0.03, EDGE - 0.4), (x, 6, EDGE - 0.4), (x, LOFT - 1.2, EDGE - 0.4)], [0.55, 0.5, 0.6], shade(WOOD, 0.9), 4)
    x0 = -w + 4.7
    slab(s, (x0, w), (LOFT + 3, LOFT + 3.4), (EDGE - 0.3, EDGE + 0.1), WOOD)
    for k in range(10):
        x = x0 + 0.4 + (w - x0 - 0.8) * k / 9
        s.cylinder((x, LOFT, EDGE - 0.1), 0.2, 3.1, shade(WOOD, 0.85), 4)
    for k in range(3):  # along the wall, so that there is a way past them
        bed(s, (-6.4 + 9 * k, LOFT, INN_BACK + 2.6), (BLUE, TEAL, VIOLET)[k], -90)
    one = Shape()
    one.hull([(x, y, z) for x, y in ((-1.7, -2.3), (0.9, -2.3), (1.1, 0.6), (-1.9, 0.6)) for z in (0, 0.5)], METAL)
    one.hull([(x, y, z) for x, y in ((-2, 0.5), (1.2, 0.5), (0.8, 1.3), (-1.6, 1.3)) for z in (0, 0.65)], shade(PALE, 1.08))
    frame(one, circle(0.6, 8, (1.4, -0.9)), circle(1.05, 8, (1.4, -0.9)), 0, 0.45, METAL)
    return s.add(one, (0, 22.7, 15.4))


def inn_stair():
    """Ten steps along the left wall up to the gallery. Solid to the floor."""
    s, run = Shape(), 1.0
    for k in range(10):
        z, y = 5.4 - run * k, LOFT * (k + 1) / 10
        slab(s, (-INN_IN + 0.35, -INN_IN + 4.6), (0.03, y - (0.02 if k == 9 else 0)), (z - run + (0.02 if k < 9 else 0.12), z), tone((WOOD, shade(WOOD, 1.12))[k % 2], 0.04))
        slab(s, (-INN_IN + 0.3, -INN_IN + 4.75), (y - 0.3, y + 0.03), (z - 0.22, z + 0.12), shade(WOOD, 0.8))
    return s


def inn_bar():
    """The bar and its casks under the gallery, and the hearth on the right wall."""
    s = Shape()
    one = Shape()
    line = [(x * 6, 1.0 + 0.8 * (1 - x * x)) for x in np.linspace(-1, 1, 7)]

    def at(q, y):
        return [(x * q, y, z) for x, z in line] + [(6 * q, y, -1), (-6 * q, y, -1)]
    loft(one, [at(1, 0.03), at(1, 3.2), at(1.06, 3.3), at(1.06, 3.9)], lambda i, k: (tone(shade(WOOD, 0.8), 0.08), IRON, WOOD)[i], shade(WOOD, 1.15), DEEP)
    for x in (-3.4, 0.6, 3):
        lathe(one, (x, 3.9, 0.3), [(0.35, 0), (0.45, 0.8), (0.4, 0.85)], METAL, 6)
    s.add(one, (6.4, 0, -7.4))
    for k in range(4):
        x = 2 + 3.2 * k
        s.cylinder((x, 5.8, INN_BACK + 0.2), 1.4, 2.4, tone(WOOD), 9, pitch=90)
        s.box((x, 4.9, INN_BACK + 2.8), (0.3, 0.6, 0.6), METAL)
    s.box((6.8, 3.9, INN_BACK + 1.3), (13.4, 0.5, 2.4), shade(WOOD, 1.1)).box((6.8, 1.9, INN_BACK + 1.1), (13, 3.6, 1.8), WOOD)
    hearth(s, (INN_IN - 0.25, 0, 0.6), -90)
    for k in range(3):  # coats on the wall under the gallery's left end
        s.box((-9 + 2.4 * k, 5.4, INN_BACK + 0.5), (1.6, 3.4, 0.7), (BLUE, CORAL, VIOLET)[k], top=0.6)
    s.box((-6.6, 7.4, INN_BACK + 0.4), (7.4, 0.4, 0.6), WOOD)
    return s.box((-6.6, 1.2, INN_BACK + 1.3), (7, 0.5, 2), WOOD).box((-6.6, 0.5, INN_BACK + 1.2), (5.6, 0.95, 1.2), DEEP)


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_bellmeadow_houses")
    kit.mesh("BH_TERRACE", terrace(14, 12, 1.7, True))
    kit.mesh("BH_TERRACE_HALL", terrace(18, YARD, 1.5, False))
    kit.mesh("BH_STEPS", steps(11, 7, 1.15, 1.75, 1.0))
    kit.mesh("BH_STEPS_WIDE", steps(26, 8, 1.1, 1.75, 1.6))
    kit.mesh("BH_BELL", brass_bell(), solid=False, anim="Sway", smooth=50)
    kit.mesh("BH_BELFRY", belfry())
    found = plan()
    for name, make in dict(LOW=low_home, GABLE=gable_home, TALL=tall_home).items():
        for hand in ("LEFT", "RIGHT"):
            for n, kin in enumerate(sorted({r["family"] for r in found if r.get("shape") == name and HANDS[r["n"] % 2] == hand})):
                build_in(kin)
                door = {"LOW": (shade(WOOD, 1.05), CORAL), "GABLE": (CORAL, shade(WOOD, 1.05)), "TALL": (shade(GREEN, 0.9), CORAL)}[name][hand == "RIGHT"]
                body, light = make((CREAM, BLUSH)[hand == "RIGHT"], door)
                if hand == "RIGHT":
                    body, light = mirrored((body, light))
                kit.mesh(f"BH_{name}_{hand}_{kin}", body)
                if n == 0:
                    kit.mesh(f"BH_{name}_{hand}_GLOW", light, solid=False, effect="Glow")
                kit.fit(f"BH_{name}_{hand}_{kin}", f"BH_{name}_{hand}_GLOW")
    for name, c in dict(GREEN=GREEN, BLUE=BLUE).items():
        kit.mesh(f"BH_ROOF_LOW_{name}", roof(LOW[0] + 1.1, LOW[1] + 1.3, 9.6, 0, c, GABLE_END, (9, 8), beams=False))
        kit.mesh(f"BH_ROOF_TALL_{name}", roof(TALL[2] + 1.2, TALL[2] + 1.2, 10.5, 0.7, c, None, (6, 6), beams=False))
    for name, c in dict(BLUE=BLUE, VIOLET=VIOLET).items():
        kit.mesh(f"BH_ROOF_GABLE_{name}", roof(GABLE[1] + 1.2, GABLE[0] + 1.2, 10.4, 0, c, GABLE_END, (8, 7), beams=False))
    kit.mesh("BH_YARD_STORE", yard_store())

    for kin in FAMILIES:
        build_in(kin)
        kit.mesh(f"BH_HALL_SIDE_{kin}", hall_side(CREAM))
        kit.mesh(f"BH_HALL_BACK_{kin}", hall_back())
        if any(r["family"] == kin and (r["kind"] == "inn" or r.get("shape") == "LONG") for r in found):
            body, light = bay()
            kit.mesh(f"BH_BAY_{kin}", body)
            if "BH_BAY_GLOW" not in kit.meshes:
                kit.mesh("BH_BAY_GLOW", light, solid=False)
            kit.fit(f"BH_BAY_{kin}", "BH_BAY_GLOW")
    build_in("HONEY")
    kit.mesh("BH_HALL_HEAD", hall_head())
    kit.mesh("BH_HALL_GLOW", hall_glow(), solid=False, effect="Glow")
    kit.mesh("BH_HOLD", hold(), solid=False)
    for name, c in HALL_ROOFS.items():
        kit.mesh(f"BH_HALL_ROOF_{name}", hall_roof(c, name in ("TEAL", "VIOLET")))
    kit.mesh("BH_DOOR", leaf())
    kit.mesh("BH_TRANSOM", transom())
    kit.mesh("BH_ROOM", room())
    kit.mesh("BH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")

    kit.mesh("BH_COUNTER", counter())
    kit.mesh("BH_SHELF", shelf())
    kit.mesh("BH_PEDESTAL", pedestal())
    kit.mesh("BH_RACK", rack())
    kit.mesh("BH_SIGN", sign_board(), solid=False)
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

    village(kit, found)
    kit.free(*kit.meshes)  # every floor is set from the ground under its lot, on a terrace that goes below it
    kit.finish()


HUNG = ("Inn", "Mason", "Granary", "Smith")
HANDS = "LEFT", "RIGHT"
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
    put(f"BH_HALL_BACK_{side}", 0, 0, back + BACK * k, 180, k)
    for q in (-1, 1):
        put(f"BH_HALL_SIDE_{side}", q * INNER * k, 0, back - 1.5 * k, 90 * q, k)
    put("BH_HALL_HEAD", 0, 0, back, scale=k)
    put("BH_HALL_GLOW", 0, 0, back, scale=k)
    gap = GAP if r["name"] in HUNG else 0.3  # the great roofs hang; the others lie on their walls
    put(f"BH_HALL_ROOF_{roof}", 0, (HIGH + gap) * k, back, scale=k)
    if gap == GAP:
        put("BH_HOLD", 0, 0, back, scale=k)
    if r["name"] in ("Inn", "Mason", "Granary") or r.get("belfry"):
        put("BH_BELFRY", 0, (HIGH + gap + RISE + 0.5) * k, back - 0.7 * k, scale=k)
        put("BH_BELL", 0, (HIGH + gap + RISE + 6.6) * k, back - 0.7 * k, scale=k * 1.1)
    return put


def front(put, k, kin, back=0.0):
    """Two bays and, behind them, a pair of doors folded in against the wall so that the whole opening is clear."""
    put("BH_TRANSOM", 0, 0, back + 7.1 * k, scale=k)
    for q in (-1, 1):
        put(f"BH_BAY_{kin}", q * (INNER + DOOR) / 2 * k, 0, back + 7.1 * k - 0.05, scale=k)
        put("BH_DOOR", q * (DOOR + 0.6) * k, 0, back + 6.7 * k, 80 if q > 0 else 100, k)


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
    if r["name"] == "Smith":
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
    front(put, INN, side)
    for mesh in ("LOFT", "STAIR", "BAR"):
        put(f"BH_INN_{mesh}")
    put("BH_SIGN", 0, 20.6 * INN, 13.1 * INN)
    for x, z, yaw in ((-5.6, -1.4, 0), (5.0, -0.6, 40)):
        put("BH_INN_TABLE", x, 0, z, yaw)
    put("BH_FIRE_GLOW", INN_IN - 1.6, 0.6, 0.6, -90)
    put("BH_YARD_STORE", -14.6, 0, 12.2, 0, 1.05)


def cottage(kit, r, shape, n):
    """A closed home, its roof, and what stands in the yard."""
    put, size = on(kit, r), r["wide"] / 28
    put("BH_TERRACE", scale=size)
    flight(kit, r, "BH_STEPS", 9, 12 * size, x=(-5.2, 5.2)[n % 2] if shape == "GABLE" else 0.0)
    hand, side, kin = HANDS[n % 2], (1, -1)[n % 2], r["family"]
    if shape == "LOW":
        z = -1.4
        put(f"BH_LOW_{hand}_{kin}", 0, 0, z)
        put(f"BH_ROOF_LOW_{('GREEN', 'BLUE')[n % 2 or kin == 'SAGE']}", side * LOW_AT[0], LOW[2] + 0.2, z)
        put("BH_YARD_STORE", side * 8.6, 0, 9.6, 0, 0.72)
    elif shape == "GABLE":
        put(f"BH_GABLE_{hand}_{kin}")
        put(f"BH_ROOF_GABLE_{('VIOLET', 'BLUE')[n % 2]}", side * GABLE_AT[0], GABLE[2] + 0.2, GABLE_AT[1], 90)
        put("BH_YARD_STORE", side * 11.6, 0, 6.2, -90 * side, 0.85)
    else:
        z = -1.0
        put(f"BH_TALL_{hand}_{kin}", 0, 0, z)
        put(f"BH_ROOF_TALL_{('BLUE', 'GREEN')[n % 2 and kin != 'SAGE']}", 0, TALL[1] + PART + 8.1 + 0.2, z)
        put("BH_YARD_STORE", -side * 10.2, 0, 8.6, 0, 0.8)


def long_home(kit, r, roof, side):
    """A home that can be entered."""
    put, k = hall(kit, r, HOME, roof, side, -0.4), HOME
    front(put, k, side, -0.4)
    put("BH_ROOM", 0, 0, -0.4)
    put("BH_FIRE_GLOW", 0, 0.55, -8.1)
    put("BH_YARD_STORE", 10.0, 0, 9.0, 0, 0.75)


def plan():
    """The lots with their floor, their neighbourhood's stone and, for a home, its shape and its number among its kind."""
    found = lots()
    for r in found:
        r["floor"], (x, z) = floor_of(r), r["at"]
        r["family"] = "SAGE" if z < -2150 else "HONEY" if x < -4905 else "LIME"
    homes = [r for r in found if r["kind"] == "home"]
    for r in sorted(homes, key=lambda r: r["high"] - r["low"])[:max(1, round(len(homes) / 6))]:
        r["shape"] = "LONG"  # the most level lots, so that the rooms are easy to walk into
    left = [r for r in homes if "shape" not in r]
    quota = dict.fromkeys(("LOW", "GABLE", "TALL"), math.ceil(len(left) / 3))
    for r in left:  # unlike the two nearest homes
        near = [q.get("shape") for q in sorted(homes, key=lambda q: math.dist(q["at"], r["at"]))[1:4]]
        used = {s: sum(q.get("shape") == s for q in homes) for s in quota}
        r["shape"] = min((s for s in quota if used[s] < quota[s]), key=lambda s: (near.count(s), used[s] / quota[s]))
    count = {}
    for r in homes:
        r["n"] = count[r["shape"]] = count.get(r["shape"], -1) + 1
    return found


def village(kit, found):
    count = dict.fromkeys(FAMILIES, 0)

    def next_roof(kin):
        count[kin] += 1
        return FAMILY_ROOFS[kin][count[kin] % len(FAMILY_ROOFS[kin])]
    for r in found:
        kin = r["family"]
        if r["kind"] != "home":
            dict(shop=shop, craft=craft, store=store, inn=inn)[r["kind"]](kit, r, next_roof(kin), kin)
        elif r["shape"] == "LONG":
            r["belfry"] = r["n"] == 1
            long_home(kit, r, next_roof(kin), kin)
        else:
            cottage(kit, r, r["shape"], r["n"])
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
    look(kit, "yard_bell", kinds["gable"][0], (16, 5.5, 23), (5, 6, 5))
    look(kit, "parted", max(kinds["tall"], key=lambda r: clear(r, 17, 20)), (17, 5.5, 19), (0, 15, 0))
    look(kit, "hammer", kinds["smith"][0], (-3, 6, 12), (3, 7, -4))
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
