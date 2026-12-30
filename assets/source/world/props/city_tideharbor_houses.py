"""Tideharbor's houses: homes, shops, workshops, stores, two inns, the shrine and the guard houses, one for every lot of the plan.

A storm harbour. Ground floors are thick granite that leans in as it climbs, with small deep openings; above them stand storeys of lapped,
tarred planking on heavy beam ends; roofs are slate, green copper or the planking of old hulls, patched and weighed down with stones. The sea
once stood over this town and people stopped it. It still shows: a stain on every wall at one height, a slab of sea that stands knee-deep on
a terrace with nothing round it, the wave that hangs over the tavern as it hung the moment it was halted, another behind the shrine's altar.

One shell of separate walls (floor, back, two sides, lintel) serves every building that can be entered, scaled to its lot. Homes that stay
shut are one closed mesh. A lot that is wider than its building gets a working yard beside it, never a bigger door, and behind every house a
terrace is held up over the lower ground, where its people keep what they live by. Storeys and roofs all share one outline, so few meshes make rows in which no neighbours match.

A lot's middle is x = 0, z = 0; +Z faces the street; y = 0 is the floor. The floor stands just over the highest ground under the house and
the footing goes far below it. Where the street lies lower, steps run down to it, straight or along the front, and on into the ground.
Places come from continent/tideharbor.json (tools/build_world_plan.py) and are never written here.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from sculpt_tools import curve, mix, stone, tube
import fittings as fit
import build_land  # noqa: E402
from city_wayhaven_trades import cut_box, disc, plate, slab
from town_wayhaven import lathe, shade

P = TOWNS["tideharbor"]
PALE, FOOT, STONE, METAL, DEEP, WOOD = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD"))
GRANITE, BLUE, LIME, DARK = P["WALLS"]
SLATE, SEA, COPPER, TAR = P["ROOFS"]
RED, OCHRE = P["ACCENT"]
IRON = shade(FOOT, 1.25)
GRASS = mix(COPPER, LIME, 0.45)
WIDE, DEEP_LOT = 28, 22  # what the shell is drawn for
W, ZF, ZB = 13.4, 10.2, -10.8  # outer faces of the walls: half width, front, back
MID, LONG = (ZF + ZB) / 2, (ZF - ZB) / 2
T = 16.7  # top of the ground floor
LIP = 10.9  # front edge of the floor slab, where steps begin
DOOR, HEAD = 4.6, 12.7  # half the doorway, and its height
SIDE_X = 8.5  # middle of the wall beside a door, and of its window
RISE, RUN = 0.65, 1.0
SIZES = dict(home=0.875, shop=0.875, guard=0.9, craft=1.0, store=1.0, inn=1.1, faith=1.0)  # so that a doorway is 8 to 10 wide, whatever the lot
TIDE = 8.2  # how high the water once stood in every house
BATTER = 0.06  # how far a closed ground floor leans in, as a part of its width
rng = np.random.default_rng(17)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- small builders
def quad(s, pts, color, ref):
    """One face that looks away from ref, whichever way its corners were given."""
    p = np.array(pts, float)
    n = sum((np.cross(a - p[0], b - p[0]) for a, b in zip(p[1:], p[2:])), np.zeros(3))
    return s.poly(p, [tuple(range(len(p)))] if n @ (p.mean(0) - np.array(ref, float)) > 0 else [tuple(range(len(p)))[::-1]], color)


def skin(s, rows, color, ref):
    """A surface over rows of points that share their corners, so that it can be shaded round. ref is a point it looks away from, or a function
    of a face's middle that gives one."""
    pts, wide = [p for r in rows for p in r], len(rows[0])
    faces, tones = [], []
    for i in range(len(rows) - 1):
        for j in range(wide - 1):
            f = (i * wide + j, i * wide + j + 1, (i + 1) * wide + j + 1, (i + 1) * wide + j)
            q = np.array([pts[k] for k in f], float)
            m = q.mean(0)
            away = m - np.array(ref(m) if callable(ref) else ref, float)
            faces.append(f if np.cross(q[2] - q[0], q[3] - q[1]) @ away > 0 else f[::-1])
            tones.append(color(i, j) if callable(color) else color)
    return s.poly(pts, faces, tones)


def face_box(s, x, y, z, color, bevel=0.0):
    """A dressed block on a wall that faces +Z: z is (wall, front). Its back is left out, and its under side where it is thin."""
    b = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0])]
    f = [(x[0] + bevel, y[0] + bevel, z[1]), (x[1] - bevel, y[0] + bevel, z[1]), (x[1] - bevel, y[1] - bevel, z[1]), (x[0] + bevel, y[1] - bevel, z[1])]
    keep = 5 if z[1] - z[0] > 0.8 else 4
    return s.poly(b + f, [(4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 1, 5, 4)][:keep], [color, shade(color, 0.93), shade(color, 1.06), shade(color, 0.93), shade(color, 0.8)][:keep])


def lump(s, x, y, z, color, worn=0.24):
    """A rough stone in a wall that faces +Z: every corner of its face is worn back by a different amount."""
    b = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0])]
    e = rng.uniform(0.5, 1.7, (4, 2)) * worn
    f = [(p[0] + a * q[0], p[1] + c * q[1], z[1] + d) for p, (a, c), q, d in zip(b, ((1, 1), (-1, 1), (-1, -1), (1, -1)), e, rng.uniform(-0.08, 0.08, 4))]
    return s.poly(b + f, [(4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 1, 5, 4)], [color, shade(color, 0.9), shade(color, 1.08), shade(color, 0.9), shade(color, 0.76)])


def stained(color, y):
    """The old sea darkened the walls up to one line and left salt on it."""
    return mix(color, shade(SEA, 0.8), 0.42 if y < 2.6 else 0.26 if y < TIDE - 1 else 0) if not TIDE - 1 <= y < TIDE + 0.6 else mix(color, PALE, 0.3)


def free(x, y0, y1, holes):
    """What is left of the span x between y0 and y1 beside the holes (x0, x1, y0, y1) in a wall."""
    spans = [x]
    for a, b, c, d in holes:
        if c < y1 - 0.15 and d > y0 + 0.15:
            spans = [q for l, r in spans for q in ((l, min(r, a)), (max(l, b), r)) if q[1] - q[0] > 0.35]
    return spans


def courses(s, x, y, color, holes=(), high=2.1, long=4.4, out=0.45, stain=True):
    """Granite laid in uneven courses round the holes of a wall that faces +Z. The lower stones stand out furthest."""
    at = y[0]
    while at < y[1] - 0.5:
        top = min(at + high * rng.uniform(0.75, 1.25), y[1])
        top = y[1] if y[1] - top < high * 0.5 else top
        for l, r in free(x, at, top, holes):
            n = max(1, round((r - l) / (long * rng.uniform(0.8, 1.25))))
            cuts = np.linspace(l, r, n + 1)
            cuts[1:-1] += rng.uniform(-0.28, 0.28, n - 1) * (r - l) / n
            for a, b in zip(cuts, cuts[1:]):
                c = tone(mix(color, (BLUE, LIME, DARK)[int(rng.integers(3))], rng.uniform(0, 0.35)), 0.07)
                lump(s, (a + 0.05, b - 0.05), (at + 0.05, top - 0.05), (0, out * rng.uniform(0.6, 1.25) * (1.5 - at / T)), stained(c, at) if stain else c)
        at = top
    return s


def boards(s, x, y, color, holes=(), high=1.35, out=0.36, long=11, slope=lambda y: 0):
    """Lapped planks on a wall that faces +Z, butted at odd places; here and there one has been replaced. slope(y) narrows the wall as it rises."""
    n = max(1, round((y[1] - y[0]) / high))
    for k in range(n):
        lo, hi = y[0] + (y[1] - y[0]) * k / n, y[0] + (y[1] - y[0]) * (k + 1) / n
        cut = slope(lo)
        for l, r in free((x[0] + cut, x[1] - cut), lo, hi, holes):
            m = max(1, round((r - l) / long + rng.uniform(-0.3, 0.3)))
            cuts = np.linspace(l, r, m + 1)
            cuts[1:-1] += rng.uniform(-0.25, 0.25, m - 1) * long
            for a, b in zip(cuts, cuts[1:]):
                c = tone(mix(color, WOOD, rng.choice((0, 0.15, 0.7), p=(0.62, 0.3, 0.08))), 0.1)
                d = out * rng.uniform(0.85, 1.15)
                s.poly([(a + 0.04, lo, d), (b - 0.04, lo, d), (b - 0.04, hi + 0.1, 0.06), (a + 0.04, hi + 0.1, 0.06), (a + 0.04, lo, 0), (b - 0.04, lo, 0)], [(0, 1, 2, 3), (4, 5, 1, 0)], [c, shade(c, 0.6)])
    return s


def upright(s, x, y0, top, color, wide=1.5, holes=()):
    """Standing boards under the line top(x), as in a gable that faces +Z."""
    n = max(1, round((x[1] - x[0]) / wide))
    for k in range(n):
        l, r = x[0] + (x[1] - x[0]) * k / n, x[0] + (x[1] - x[0]) * (k + 1) / n
        if any(a < (l + r) / 2 < b for a, b, c, d in holes):
            l2 = max(d for a, b, c, d in holes if a < (l + r) / 2 < b)
        else:
            l2 = y0
        d, c = (0.34 if k % 2 else 0.16) * rng.uniform(0.9, 1.1), tone(mix(color, WOOD, rng.choice((0, 0.2, 0.7), p=(0.6, 0.3, 0.1))), 0.1)
        if min(top(l), top(r)) > l2 + 0.3:
            pts = [(l + 0.03, l2, d), (r - 0.03, l2, d), (r - 0.03, top(r), d), (l + 0.03, top(l), d)]
            s.poly(pts + [(a, b, 0) for a, b, _ in pts], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7)][:3 if k % 2 else 1], c)
    return s


def slates(s, a, b, c, d, rows, cols, color, patch=None, lift=0.4):
    """Lapped slates on a slope with the corners a, b (eaves, left and right), c, d (ridge, right and left), seen from outside. Some have
    slipped, and patch is what a few were mended with."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    n = np.cross(b - a, d - a)
    n /= np.linalg.norm(n)

    def at(u, v, up):
        return (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v + n * up
    for i in range(rows):
        cuts = (np.arange(cols + 1 + i % 2) - 0.5 * (i % 2)) / cols
        cuts[1:-1] += rng.uniform(-0.12, 0.12, len(cuts) - 2) / cols
        cuts = np.clip(cuts, 0, 1)
        for l, r in zip(cuts, cuts[1:]):
            slip = rng.uniform(0, 0.16) + (0.35 if rng.random() < 0.05 else 0)
            v0, v1 = max((i - slip) / rows, -0.02), min((i + 1.12) / rows, 1)
            u, w = l + 0.03 / cols, r - 0.03 / cols
            q = tone(patch if patch and rng.random() < 0.05 else mix(color, DARK, rng.uniform(0, 0.3)), 0.09)
            h = lift * rng.uniform(0.85, 1.2)
            s.poly([at(u, v0, h), at(w, v0, h), at(w, v1, 0.07), at(u, v1, 0.07), at(u, v0, 0), at(w, v0, 0)], [(0, 1, 2, 3), (4, 5, 1, 0)], [q, shade(q, 0.62)])
    return s


def sheets(s, a, b, c, d, n, color):
    """Copper on the same kind of slope: long sheets, their joints folded up, the green run down unevenly."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    up = np.cross(b - a, d - a)
    up /= np.linalg.norm(up)
    for k in range(n):
        p, q, r, t = a + (b - a) * k / n, a + (b - a) * (k + 1) / n, d + (c - d) * (k + 1) / n, d + (c - d) * k / n
        m = rng.uniform(0.3, 0.7)
        e = [p + (t - p) * m, q + (r - q) * m]
        pts = [v + up * 0.12 for v in (p, q, e[1], e[0], r, t)]
        s.poly(pts, [(0, 1, 2, 3), (3, 2, 4, 5)], [tone(mix(color, TAR, 0.35), 0.07), tone(color, 0.07)])
        side = (q - p) / np.linalg.norm(q - p) * 0.16
        s.poly([p - side, p + side, p + up * 0.5, t - side, t + side, t + up * 0.5], [(0, 2, 5, 3), (2, 1, 4, 5), (0, 1, 2)], shade(color, 0.85))
    return s


def window(s, x, y, wide, high, z=0.0, pane=DEEP, frame=GRANITE, out=0.75, bars=1):
    """A small deep window in a wall that faces +Z: two jambs, a lintel far too heavy for it, a worn sill. y is its lower edge. Without a pane
    here, its light is in a glow mesh."""
    h = wide / 2
    for q in (-1, 1):
        lump(s, sorted((x + q * h, x + q * (h + 0.85))), (y, y + high), (z, z + out * 0.9), tone(shade(frame, 0.95)), 0.14)
    lump(s, (x - h - 1.25, x + h + 1.2), (y + high + 0.04, y + high + 1.35), (z, z + out * 1.25), tone(frame), 0.2)
    lump(s, (x - h - 1.0, x + h + 1.0), (y - 0.75, y - 0.04), (z, z + out * 1.6), tone(shade(frame, 0.92)), 0.14)
    if pane:
        s.poly([(x - h, y, z + 0.1), (x + h, y, z + 0.1), (x + h, y + high, z + 0.1), (x - h, y + high, z + 0.1)], [(0, 1, 2, 3)], pane)
    for a, b, c, d in [(x - 0.12, x + 0.12, y, y + high)] + [(x - h, x + h, y + high * k / (bars + 1) - 0.1, y + high * k / (bars + 1) + 0.1) for k in range(1, bars + 1)]:
        s.poly([(a, c, z + 0.3), (b, c, z + 0.3), (b, d, z + 0.3), (a, d, z + 0.3)], [(0, 1, 2, 3)], IRON)
    return s


def hole(x, y, wide, high):
    """What a window takes out of the wall round it."""
    return x - wide / 2 - 0.9, x + wide / 2 + 0.9, y - 0.8, y + high + 1.4


def shutter(s, x, y, wide, high, color, z=0.1):
    """One board shutter, thrown back against the wall."""
    for k in range(3):
        face_box(s, (x + wide * k / 3 + 0.03, x + wide * (k + 1) / 3 - 0.03), (y, y + high), (z, z + 0.22 + 0.06 * (k % 2)), tone(color, 0.09))
    for q in (0.2, 0.75):
        face_box(s, (x + 0.05, x + wide - 0.05), (y + high * q, y + high * q + 0.35), (z + 0.2, z + 0.42), IRON)
    return s


def chain(s, a, b, sag=0.0, size=0.5, color=IRON):
    """Links from a to b, each across the last."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / (size * 1.9)))
    at = [a + (b - a) * t - np.array((0, sag * 4 * t * (1 - t), 0)) for t in np.linspace(0, 1, n + 1)]
    for k, (p, q) in enumerate(zip(at, at[1:])):
        way = (q - p) / np.linalg.norm(q - p)
        side = np.cross(way, (0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, way)
        side, up = (side, up) if k % 2 else (up, -side)
        s.hull([m + side * u * size * 0.42 + up * v * size * 0.15 for m, g in ((p - way * size * 0.2, 1), (q + way * size * 0.2, 1)) for u in (-1, 1) for v in (-1, 1)], tone(color, 0.1))
    return s


def rope(s, points, thick=0.3, color=LIME, sides=5, steps=3):
    return s.add(tube(curve(points, steps), thick / 2, color, sides))


def cask(s, at, r, h, color=WOOD, sides=12):
    """A cask on its end, bulged, with iron hoops."""
    rings = [(0.82, 0), (0.93, 0.16), (0.99, 0.3), (1.0, 0.5), (0.99, 0.7), (0.93, 0.84), (0.82, 1)]
    return lathe(s, at, [(r * a, h * b) for a, b in rings], lambda i, k: IRON if i in (1, 4) else shade(color, (0.9, 1, 1.08)[k % 3]), sides)


def tuft(s, at, r, color=GRASS, blades=6):
    """Sea grass, bent one way by the wind."""
    for k in range(blades):
        a = 2 * math.pi * k / blades + rng.uniform(-0.3, 0.3)
        q, h = np.array((math.sin(a), 0, math.cos(a))), r * rng.uniform(1.3, 2.2)
        p, side = np.array(at) + q * r * 0.3, np.cross(q, (0, 1, 0)) * r * 0.17
        s.poly([p - side, p + side, p - q * r * 0.2, p + q * r * 0.8 + (r * 0.5, h, 0)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)][:3], tone(color, 0.14))
    return s


def pier(s, x, z, y0, y1, n, taper=0.12, color=GRANITE):
    """A battered corner of great stones, each a little out of line. x and z are its limits at the foot."""
    cx, cz, w, d = sum(x) / 2, sum(z) / 2, (x[1] - x[0]) / 2, (z[1] - z[0]) / 2
    cuts = np.linspace(y0, y1, n + 1)
    cuts[1:-1] += rng.uniform(-0.18, 0.18, n - 1) * (y1 - y0) / n
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        q = 1 - taper * k / n
        e = rng.uniform(-0.12, 0.12, 2)
        c = stained(tone(mix(color, (BLUE, LIME, DARK)[k % 3], rng.uniform(0, 0.3)), 0.06), a)
        u, v = w * q, d * q
        s.hull([(cx + e[0] + x, y, cz + e[1] + z) for x, z in ((u, v - 0.3), (u - 0.3, v), (0.3 - u, v), (-u, v - 0.3), (-u, 0.3 - v), (0.3 - u, -v), (u - 0.3, -v), (u, 0.3 - v)) for y in (a + 0.06, b - 0.06)], c)
    return s


def leaned(s, by=BATTER, high=T):
    """The whole shape leans in towards its middle as it climbs."""
    out = []
    for x, y, z in s.verts:
        k = 1 - by * min(max(y / high, 0), 1)
        out.append((x * k, y, MID + (z - MID) * k))
    s.verts = out
    return s


def around(make):
    """The two sides and the back of a house from make(width, name), each drawn facing +Z on z = 0."""
    s = Shape()
    s.add(make(2 * LONG - 0.4, "right"), (W, 0, MID), 90)
    s.add(make(2 * LONG - 0.4, "left"), (-W, 0, MID), -90)
    return s.add(make(2 * W - 0.4, "back"), (0, 0, ZB), 180)


def lantern(s, at, high=2.3, wide=0.95):
    """An iron cage for a lamp whose foot is at `at`."""
    x, y, z = at
    for a in (-1, 1):
        for b in (-1, 1):
            s.beam((x + a * wide, y, z + b * wide), (x + a * wide * 0.7, y + high, z + b * wide * 0.7), 0.18, IRON)
    slab(s, (x - wide - 0.1, x + wide + 0.1), (y - 0.25, y), (z - wide - 0.1, z + wide + 0.1), IRON)
    return s.cylinder((x, y + high, z), wide * 1.15, 0.7, IRON, 6, 0.2)


def hang(s, x, z, y1, y0, wide=0.95, high=2.3):
    """A lantern on a chain from a ceiling at y1. y0 is the foot of its lamp."""
    lantern(s, (x, y0, z), high, wide)
    return chain(s, (x, y1, z), (x, y0 + high + 0.6, z), 0, 0.5)


# ---------------------------------------------------------------- walls
def foot(s, w=13.7, front=LIP, back=-11.2, down=-21, hidden=False):
    """Dark courses from the floor deep into the hill, with the lines that old tides left, and buttresses at the corners."""
    s.hull([(x * (w - 0.5), y, z) for x in (-1, 1) for z in (front - 0.5, back + 0.5) for y in (down, -0.9)], shade(DARK, 0.66))
    s.hull([(x * w, y, z) for x in (-1, 1) for z in (front, back) for y in (-1.0, -0.05)], shade(STONE, 1.05))
    for wide, at, yaw in ((2 * w, (0, 0, front - 0.5), 0), (2 * w, (0, 0, back + 0.5), 180), (front - back, (w - 0.5, 0, (front + back) / 2), 90), (front - back, (0.5 - w, 0, (front + back) / 2), -90)):
        if hidden and yaw == 180:
            continue  # a terrace stands against it
        one, h = Shape(), wide / 2 - 0.55
        courses(one, (-h, h), (-5.6, -1.1), shade(STONE, 0.82), high=2.3, long=9, out=0.3, stain=False)
        s.add(one, at, yaw)
    for x in (-1, 1):
        for z in (front - 1.2, back + 1.2)[:1 if hidden else 2]:
            o = 1 if z > 0 else -1
            for (a, qa), (b, qb), c in (((down, 2.5), (-7.6, 1.95), 0.6), ((-7.5, 1.9), (-3.8, 1.55), 0.72), ((-3.7, 1.5), (-1.1, 1.3), 0.82)):
                s.hull([(x * (w - 1.7 + u), y, z + v * o) for y, q in ((a, qa), (b, qb)) for u in (-0.4, q) for v in (-0.8, q - 0.5)], tone(shade(STONE, c)))
    return s


def base():
    """Footing and floor of the shell: great worn flags."""
    s = foot(Shape())
    slab(s, (-12.4, 12.4), (-0.6, -0.12), (ZB + 1, LIP - 0.3), shade(DARK, 0.6))
    zs = np.linspace(ZB + 1, LIP - 0.35, 4)
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        xs = np.linspace(-12.3, 12.3, 4 + i % 2)
        xs[1:-1] += rng.uniform(-0.7, 0.7, len(xs) - 2)
        for l, r in zip(xs, xs[1:]):
            s.hull([(x, y, z) for x, z in ((l + 0.06, a + 0.06), (r - 0.06, a + 0.06), (r - 0.06, b - 0.06), (l + 0.06, b - 0.06)) for y in (-0.4, rng.uniform(0, 0.06))], tone(mix(STONE, LIME, rng.uniform(0, 0.5)), 0.07))
    return s


def inner(one, h, holes=()):
    """What the inside of an outer wall shows: limewash gone grey, boards to waist height, the line the water left."""
    boards(one, (-h, h), (0.15, 3.9), TAR, holes, 1.9, 0.25, 16)
    face_box(one, (-h, h), (3.95, 4.35), (0, 0.45), WOOD, 0.08)
    for l, r in free((-h, h), TIDE, TIDE + 0.3, holes):
        face_box(one, (l, r), (TIDE, TIDE + 0.28), (0, 0.12), PALE)
    for l, r in free((-h, h), 12.6, 13.2, ()):
        face_box(one, (l, r), (12.6, 13.4), (0, 0.6), WOOD, 0.1)
    return one


def side():
    """A side wall of the shell, round its own middle with its outer face to +X. Turned about, it is the other side."""
    s, h = Shape(), LONG - 2.5
    slab(s, (-0.5, 0.5), (0.03, T - 0.03), (-LONG + 0.05, LONG - 0.05), mix(shade(LIME, 0.95), GRANITE, 0.5))
    holes = [hole(-1.5, 6.2, 2.6, 3.2)]
    one = courses(Shape(), (-h, h), (0.1, T - 0.2), GRANITE, holes, 3.6, 9)
    window(one, -1.5, 6.2, 2.6, 3.2)
    s.add(one, (0.5, 0, 0), 90)
    one = inner(Shape(), h, [hole(1.5, 6.2, 2.6, 3.2)])
    s.add(window(one, 1.5, 6.2, 2.6, 3.2, frame=LIME, out=0.5), (-0.5, 0, 0), -90)
    for z in (-1, 1):
        pier(s, (-0.85, 1.05), sorted((z * (LONG - 2.6), z * (LONG + 0.65))), 0.05, T - 0.06, 5)
    return s


def back():
    s, h = Shape(), 12.2
    slab(s, (-h, h), (0.03, T - 0.03), (ZB, ZB + 0.9), mix(shade(LIME, 0.95), GRANITE, 0.5))
    s.add(inner(Shape(), h), (0, 0, ZB + 0.9))
    holes = [hole(x, 6.6, 2.2, 2.8) for x in (-5, 4.4)]
    one = courses(Shape(), (-h + 0.4, h - 0.4), (0.1, T - 0.2), GRANITE, holes, 3.2, 8)
    for x in (-5, 4.4):
        window(one, x, 6.6, 2.2, 2.8)
    return s.add(one, (0, 0, ZB), 180)


def lintel():
    """Over the open front: one ship's timber, strapped, with stone on it. It and the walls are apart, so the way in stays open."""
    s, h = Shape(), 12.2
    slab(s, (-h, h), (HEAD + 0.6, T - 0.03), (ZF - 0.95, ZF - 0.05), mix(LIME, GRANITE, 0.5))
    cut_box(s, (-h + 0.02, h - 0.02), (HEAD - 0.35, HEAD + 1.0), (ZF - 1.35, ZF + 0.6), WOOD, 0.22)
    for q in (0, 180):
        s.add(courses(Shape(), (-h, h), (HEAD + 1.05, T - 0.15), GRANITE, high=1.7 if q == 0 else 3, long=4.6 if q == 0 else 9, out=0.3), (0, 0, ZF - 0.05 if q == 0 else ZF - 0.95), q)
    for x in (-9.5, -3.4, 3, 9.2):
        slab(s, (x - 0.35, x + 0.35), (HEAD - 0.45, HEAD + 1.12), (ZF - 1.45, ZF + 0.72), IRON)
        for y in (HEAD - 0.05, HEAD + 0.6):
            s.cylinder((x, y, ZF + 0.7), 0.17, 0.16, METAL, 5, 0.1, pitch=90)
    return s


def beside_door():
    """The wall on either side of a doorway, with its window. Straight across, so it serves both sides."""
    s, h = Shape(), SIDE_X - DOOR
    slab(s, (-h, h), (0.03, HEAD - 0.38), (ZF - 0.95, ZF - 0.05), mix(LIME, GRANITE, 0.5))
    one = Shape()
    pier(one, (-h, -h + 1.5), (-0.6, 0.85), 0.05, HEAD - 0.4, 5, 0.04)
    pier(one, (h - 1.5, h), (-0.6, 0.85), 0.05, HEAD - 0.4, 5, 0.04)
    courses(one, (-h + 1.5, h - 1.5), (0.1, HEAD - 0.45), GRANITE, [hole(0, 5.4, 2.6, 3.6)], 1.9, 3)
    window(one, 0, 5.4, 2.6, 3.6, pane=mix(WARM, WOOD, 0.3))
    s.add(one, (0, 0, ZF - 0.05))
    one = inner(Shape(), h, [hole(0, 5.4, 2.6, 3.6)])
    return s.add(window(one, 0, 5.4, 2.6, 3.6, frame=LIME, out=0.5, pane=mix(WARM, WOOD, 0.45)), (0, 0, ZF - 0.95), 180)


def planks(one, x, y, color, n, z=(0, 0.3)):
    for k in range(n):
        face_box(one, (x[0] + (x[1] - x[0]) * k / n + 0.04, x[0] + (x[1] - x[0]) * (k + 1) / n - 0.04), y, (z[0], z[1] + 0.07 * (k % 2)), tone(color, 0.08), 0.06)
    return one


def straps(one, x, ys, z):
    """Forged hinges with a rivet at each board."""
    for y in ys:
        face_box(one, x, (y, y + 0.55), z, IRON, 0.07)
        for k in range(3):
            a = x[0] + (x[1] - x[0]) * (k + 0.5) / 3
            face_box(one, (a - 0.15, a + 0.15), (y + 0.13, y + 0.42), (z[1], z[1] + 0.12), METAL, 0.05)
    return one


def door():
    """One of two leaves, hung on its edge at x = 0. Only doors that open are red."""
    s, wide, top = Shape(), 4.4, 9.7
    slab(s, (0.05, wide), (0.12, top), (-0.14, 0.14), shade(RED, 0.75))
    for f in (0, 180):
        one = planks(Shape(), (-2.1, 2.1), (0.2, top - 0.1), RED, 3, (0, 0.09))
        straps(one, (-2.0, 1.5) if f == 0 else (-1.5, 2.0), (1.4, 4.6, 7.8), (0.08, 0.26))
        lathe(one, (1.6 if f == 0 else -1.6, 4.1, 0.26), [(0.12, -0.24), (0.3, 0), (0.12, 0.24)], METAL, 7)
        s.add(one, (wide / 2, 0, 0.14 if f == 0 else -0.14), f)
    return s


def over_door():
    """The light over an open doorway: it brings the way in down to a man's height without narrowing it."""
    s = Shape()
    cut_box(s, (-DOOR + 0.02, DOOR - 0.02), (9.95, 10.65), (ZF - 0.95, ZF + 0.1), WOOD, 0.12)
    slab(s, (-DOOR + 0.02, DOOR - 0.02), (10.6, HEAD - 0.4), (ZF - 0.6, ZF - 0.45), mix(WARM, WOOD, 0.35))
    for x in (-DOOR + 0.25, -1.5, 1.5, DOOR - 0.25):
        slab(s, (x - 0.2, x + 0.2), (10.62, HEAD - 0.38), (ZF - 0.8, ZF - 0.15), shade(WOOD, 0.9))
    for x in (-3, 0, 3):
        slab(s, (x - 0.12, x + 0.12), (10.3, HEAD - 0.4), (ZF - 0.12, ZF + 0.02), IRON)
    return s


# ---------------------------------------------------------------- homes that stay shut
def low(kind):
    """A closed ground floor, its door deep in the wall. Its lit window and lamp stand where low_glow() has their lights."""
    s = Shape()
    body = {"granite": GRANITE, "lime": LIME, "tarred": TAR}[kind]
    s.hull([(x, y, z) for x in (-W, W) for y in (-0.6, T) for z in (ZB, ZF - 1.7)], shade(body, 0.92))
    for x in (-1, 1):
        slab(s, sorted((x * DOOR, x * (W - 0.02))), (-0.06, T - 0.02), (ZF - 1.75, ZF), shade(body, 0.95))
    slab(s, (-DOOR - 0.05, DOOR + 0.05), (HEAD - 2, T - 0.02), (ZF - 1.75, ZF), shade(body, 0.95))
    slab(s, (-DOOR, DOOR), (-0.3, 0.1), (ZF - 1.8, LIP - 0.4), shade(STONE, 0.9))
    lump(s, (-3.4, 3.2), (-0.1, 0.2), (ZF - 0.6, LIP + 0.35), tone(shade(STONE, 1.1)), 0.2)  # the worn step
    top, leaf = HEAD - 2, {"granite": shade(SEA, 0.95), "lime": WOOD, "tarred": mix(COPPER, TAR, 0.25)}[kind]
    one = Shape()  # a porch as wide as two doors: the door itself is a man's size, beside it a slit of glass over a bench, over both a light
    face_box(one, (-DOOR, DOOR), (0.1, top), (0, 0.12), FOOT)
    planks(one, (-3.8, 1.4), (0.3, 9.1), leaf, 4, (0.1, 0.36))
    straps(one, (-3.7, 0.6), (1.5, 4.4, 7.4), (0.4, 0.6))
    lathe(one, (0.8, 4.1, 0.75), [(0.16, -0.25), (0.34, 0), (0.16, 0.25)], METAL, 7)
    planks(one, (2.2, 4.2), (0.3, 3.9), shade(leaf, 0.8), 2, (0.1, 0.3))
    face_box(one, (2.2, 4.2), (4.3, 8.6), (0.1, 0.16), DEEP)
    for y in (5.7, 7.1):
        face_box(one, (2.2, 4.2), (y, y + 0.18), (0.14, 0.34), IRON)
    for a, b in ((-3.7, -1.2), (-1.0, 1.4), (1.6, 4.1)):
        face_box(one, (a, b), (9.75, top - 0.35), (0.1, 0.16), DEEP)
    for x in (-4.2, 1.8, 4.4):
        face_box(one, (x - 0.38, x + 0.38), (0.1, top), (0.1, 0.8), WOOD, 0.1)
    for y0, y1, z in ((9.1, 9.7, 0.9), (top - 0.4, top, 0.85), (3.9, 4.3, 0.7)):
        face_box(one, (-DOOR if y0 > 5 else 2.1, DOOR), (y0, y1), (0.1, z), WOOD, 0.1)
    slab(one, (2.0, 4.3), (1.35, 1.65), (0.3, 1.5), tone(WOOD))
    for x in (2.3, 4.0):
        slab(one, (x - 0.15, x + 0.15), (0.1, 1.35), (0.4, 1.3), shade(WOOD, 0.8))
    s.add(one, (0, 0, ZF - 1.7))
    f = Shape()  # the street front
    gaps = [(-DOOR - 1.5, DOOR + 1.5, 0, HEAD + 0.6)] + [hole(x * SIDE_X, 5, 2.6, 3.8) for x in (-1, 1)]
    if kind == "granite":
        courses(f, (-W + 2.2, W - 2.2), (0.1, T - 1.7), GRANITE, gaps, 2.3, 4.2)
    elif kind == "lime":  # rendered once; the stone shows again below, and wherever the weather got in
        courses(f, (-W + 2.2, W - 2.2), (0.1, 3.4), GRANITE, gaps, 1.7, 3.2)
        for x, y in ((-11, 13.4), (-7.6, 11), (2.5, 14), (6.6, 13.3), (10.6, 11.2), (9.4, 14.6)):
            lump(f, (x - 1.4, x + 1.2), (y - 0.6, y + 0.6), (0, 0.26), tone(GRANITE, 0.1), 0.3)
        for x, w, y in ((-6.6, 0.5, 11.2), (6.5, 0.35, 12), (10.9, 0.5, 9.6)):  # rust and wet running down
            face_box(f, (x - w, x + w), (4, y), (0, 0.11), stained(shade(LIME, 0.8), 0))
    else:
        courses(f, (-W + 2.2, W - 2.2), (0.1, 4), GRANITE, gaps, 1.9, 3.6)
        boards(f, (-W + 2.2, W - 2.2), (4.1, T - 0.9), TAR, gaps)
    for x in (-1, 1):
        window(f, x * SIDE_X, 5, 2.6, 3.8, pane=DEEP if x < 0 else None, bars=2)
        if kind == "tarred":  # an arch of cut stone carries the door instead of posts
            for k in range(3):
                a, b = math.radians(8 + 28 * k), math.radians(8 + 28 * (k + 1) - 2)
                pts = [(x * math.sin(t) * r, 5.9 + math.cos(t) * r * 1.12) for t in (a, b) for r in (5.0 if k < 2 else 4.75, 6.9)]
                plate(f, pts, (-0.6, rng.uniform(0.75, 1.0)), stained(tone(GRANITE), 9 + 3 * (k < 1)))
            for y0, y1 in ((0.1, 3.4), (3.5, 6.6)):
                lump(f, sorted((x * DOOR, x * (DOOR + 1.9))), (y0, y1), (-0.5, 0.95), stained(tone(GRANITE), y0), 0.2)
        else:
            for k, (y0, y1) in enumerate(((0.1, 4), (4.1, 7.4), (7.5, top))):
                lump(f, sorted((x * DOOR, x * (DOOR + (1.9 if k % 2 else 1.3)))), (y0, y1), (-0.5, 0.95), stained(tone(GRANITE), y0), 0.2)
    if kind == "tarred":
        plate(f, [(-0.85, 11), (0.85, 11), (1.15, 14), (-1.15, 14)], (-0.6, 1.25), tone(GRANITE))
    else:
        lump(f, (-DOOR - 2.2, DOOR + 2.1), (top + 0.05, top + 2.1), (-0.5, 1.35), tone(GRANITE), 0.3)
    if kind == "lime":  # a pent roof over the step, hung on two chains
        slab(f, (-6.2, 6.2), (13.3, 13.7), (0, 0.4), WOOD)
        slates(f, (-6.4, 12.2, 3.4), (6.4, 12.2, 3.4), (6.2, 14.1, 0.1), (-6.2, 14.1, 0.1), 3, 6, SLATE, COPPER, 0.3)
        f.hull([(x, y, z) for x in (-6.3, 6.3) for y, z in ((12.05, 3.4), (11.8, 3.3), (13.6, 0), (14.05, 0.05))], shade(WOOD, 0.8))
        for x in (-5.6, 5.6):
            chain(f, (x, 16, 0.2), (x, 12.4, 3.2), 0, 0.5)
    face_box(f, (-W + 0.4, W - 0.4), (T - 0.85, T - 0.1), (0, 0.7), WOOD, 0.1)
    for x in (-9.6, 9.6):  # iron that ties the front to the beams behind it
        f.box((x, 13.6, 0.85), (0.5, 3.0, 0.3), IRON, roll=38).box((x, 13.6, 0.95), (0.5, 3.0, 0.3), IRON, roll=-38)
        f.cylinder((x, 13.6, 1.0), 0.5, 0.35, METAL, 6, 0.3, pitch=90)
    if kind != "lime":  # a course that throws the rain clear of the door and the windows
        for a, b in ((-W + 2.4, -7.6), (-7.5, -2.6), (-2.5, 2.4), (2.5, 7.4), (7.5, W - 2.4)):
            lump(f, (a, b), (14.9, 15.75), (0, 1.15), tone(shade(GRANITE, 1.08)), 0.16)
    f.beam((-6.2, 10.6, 0.2), (-6.2, 11.3, 1.9), 0.3, IRON)
    lantern(f, (-6.2, 8.4, 1.7), 1.8, 0.6)
    s.add(f, (0, 0, ZF))
    for x in (-1, 1):
        for z in (-1, 1):
            pier(s, sorted((x * (W - 2.3), x * (W + 0.35))), sorted((MID + z * (LONG - 2.3), MID + z * (LONG + 0.45))), 0.05, T - 0.9, 5, 0.03)

    def quiet(w, name):
        one, h = Shape(), w / 2 - 2
        at = [(-0.6, 5.4, 2.2, 3)] if name != "back" else [(-6, 5.6, 2, 2.6), (4.6, 5.6, 2, 2.6)]
        cuts = [hole(*q) for q in at]
        if kind == "tarred":
            courses(one, (-h, h), (0.1, 4), GRANITE, high=2, long=7)
            boards(one, (-h, h), (4.1, T - 0.6), TAR, cuts, 2.1, 0.4, 24)
        elif kind == "lime":
            courses(one, (-h, h), (0.1, 3.4), GRANITE, high=1.7, long=7)
            for k in range(5):
                x, y = rng.uniform(-h + 2, h - 2), rng.uniform(10.5, 14.8)
                lump(one, (x - 1.4, x + 1.2), (y - 0.6, y + 0.6), (0, 0.26), tone(GRANITE, 0.1), 0.3)
        else:
            courses(one, (-h, h), (0.1, T - 0.6), GRANITE, cuts, 3.8, 9)
        for q in at:
            window(one, *q)
        return one
    s.add(around(quiet))
    return foot(leaned(s), hidden=True)


def pane(s, x, y, wide, high, z, color=WARM):
    h = wide / 2
    return s.poly([(x - h, y, z), (x + h, y, z), (x + h, y + high, z), (x - h, y + high, z)], [(0, 1, 2, 3)], color)


def low_glow():
    """One lit window and the lamp by the door: somebody is in, and the other rooms are dark."""
    s = pane(Shape(), SIDE_X, 5, 2.6, 3.8, ZF + 0.14)
    lathe(s, (-6.2, 8.45, ZF + 1.7), [(0.18, 0.1), (0.36, 0.5), (0.05, 1.5)], WARM, 6)
    return leaned(s)


# ---------------------------------------------------------------- upper floors: y = 0 is the top of the ground floor
UPS = {"A": 9.0, "B": 11.6, "C": 9.4}
SMALL = 0.76  # the roof on a set-back floor
UP_LIGHT = {"A": (8, 2.5, 2.8, 3.6), "B": (-7.9, 2.6, 2.8, 4.2)}


def joists(s, front=ZF + 0.35, count=8, y=(-0.95, -0.05)):
    """Beam ends under a floor that stands out over the stone."""
    for x in np.linspace(-W + 1, W - 1, count):
        cut_box(s, (x - 0.42, x + 0.42), y, (front - 2.2, front + rng.uniform(0.15, 0.5)), tone(WOOD, 0.1), 0.12)
    return s


def upper(kind):
    h, s = UPS[kind], Shape()
    if kind == "C":
        return in_the_sea(s, h)
    s.hull([(x, y, z) for x in (-W + 0.1, W - 0.1) for y in (0, h) for z in (ZB + 0.1, ZF - 0.1)], TAR)
    joists(s)
    f = Shape()
    if kind == "A":  # planked, with a loading door and its hoist
        cuts = [(-3.2, 3.2, 0, 7.6), hole(-8, 2.5, 2.8, 3.6), (6.1, 11.9, 1.6, 7.6)]
        boards(f, (-W + 0.6, W - 0.6), (0.1, h - 0.5), TAR, cuts)
        for x in (-8, 8):
            window(f, x, 2.5, 2.8, 3.6, pane=DEEP if x < 0 else None, frame=WOOD, out=0.55, bars=2)
        shutter(f, 9.9, 2.4, 1.9, 3.8, COPPER, 0.05)
        shutter(f, 4.6, 2.4, 1.5, 3.8, COPPER, 0.05)
        planks(f, (-2.4, 2.4), (0.6, 6.8), mix(TAR, WOOD, 0.5), 4, (0, 0.25))
        straps(f, (-2.3, 2.3), (1.4, 5.3), (0.2, 0.42))
        for x in (-2.8, 2.8):
            face_box(f, (x - 0.4, x + 0.4), (0.1, 7.4), (0, 0.65), WOOD, 0.1)
        face_box(f, (-3.6, 3.6), (6.9, 7.8), (0, 0.8), WOOD, 0.1)
        f.beam((0, 8.4, -0.5), (0, 8.7, 2.9), 0.8, WOOD)
        f.beam((0, 7.2, 0.4), (0, 8.4, 2.1), 0.4, WOOD)
        lathe(f, (0, 7.6, 2.5), [(0.5, -0.25), (0.5, 0.25)], IRON, 8)
        rope(f, [(0.1, 7.6, 2.5), (0.15, 5, 2.5), (0.1, 3.4, 2.5)], 0.22)
        f.add(tube(curve([(0.1, 3.4, 2.5), (0.1, 2.9, 2.5), (0.5, 2.5, 2.5), (0.9, 2.9, 2.5)], 3), 0.13, IRON, 5))
    else:  # stone behind an open gallery of ship's timber
        cuts = [(-2.9, 2.9, 0, 7.6)] + [hole(x, 2.6, 2.8, 4.2) for x in (-7.9, 7.9)]
        courses(f, (-W + 0.6, W - 0.6), (0.1, 8.6), BLUE, cuts, 2.2, 4.4, 0.32, False)
        for x in (-7.9, 7.9):
            window(f, x, 2.6, 2.8, 4.2, pane=DEEP if x > 0 else None, bars=2)
        face_box(f, (-2.1, 2.1), (0.7, 7), (0, 0.15), FOOT)
        planks(f, (-1.9, 1.9), (0.8, 6.8), WOOD, 3, (0.1, 0.35))
        for x in (-2.5, 2.5):
            lump(f, (x - 0.5, x + 0.5), (0.6, 7), (0, 0.7), tone(GRANITE), 0.1)
        lump(f, (-3.3, 3.3), (7.05, 8.3), (0, 0.9), tone(GRANITE), 0.2)
        cut_box(f, (-W + 0.2, W - 0.2), (0.05, 0.65), (0.1, 2.7), WOOD, 0.12)
        for x in (-12.4, -4.6, 4.4, 12.4):
            cut_box(f, (x - 0.45, x + 0.45), (0.6, 8.6), (1.7, 2.6), tone(WOOD, 0.08), 0.14)
            for q in (-1, 1):
                if abs(x + q * 2) < W:
                    f.beam((x, 6.6, 2.15), (x + q * 1.9, 8.6, 2.15), 0.5, WOOD)
        cut_box(f, (-W, W), (8.6, 9.7), (1.5, 2.75), WOOD, 0.16)
        boards(f, (-W + 0.2, W - 0.2), (9.7, h - 0.1), TAR, (), 1.0)
        for a, b in ((-12.2, -4.8), (-4.4, 4.2), (4.6, 12.2)):
            for y in (2.0, 3.4):
                f.beam((a, y, 2.15), (b, y - 0.08, 2.15), 0.36, WOOD)
        net = [[(x, 3.6 - (y * 2.9 + 0.7 * math.sin((x - 5) * 0.8)) * 0.9, 2.5 + 0.35 * math.sin(x * 1.9 + y)) for x in np.linspace(5, 11.8, 7)] for y in np.linspace(0, 1, 4)]
        for row in net:  # a net hung out over the rail to dry
            f.add(tube(row, 0.07, LIME, 3))
        for col in zip(*net):
            f.add(tube(col, 0.07, LIME, 3))
        for x in (5.6, 7.9, 10.4):
            lathe(f, (x, 3.5, 2.75), [(0.2, -0.3), (0.42, 0), (0.2, 0.3)], mix(COPPER, DEEP, 0.4), 7)
        slab(f, (-W + 0.1, W - 0.1), (9.75, h - 0.05), (0, 2.5), TAR)
    s.add(f, (0, 0, ZF - 0.1))
    for x in (-1, 1):
        for z in (ZF - 0.7, ZB + 0.7):
            cut_box(s, sorted((x * (W - 0.9), x * (W + 0.35))), (0.02, h - 0.05), (z - 0.75, z + 0.75), tone(WOOD, 0.06), 0.15)

    def plain(w, name):
        cuts = [hole(x, 2.8, 2.2, 3) for x in ((-5.6, 5) if name == "back" else (0.8,))]
        one = Shape()
        if kind == "A" or name != "back":
            boards(one, (-w / 2 + 1, w / 2 - 1), (0.1, h - 0.3), TAR, cuts, 1.9, 0.4, 20)
        else:
            courses(one, (-w / 2 + 1, w / 2 - 1), (0.1, h - 0.3), BLUE, cuts, 3.2, 8, 0.3, False)
        for a, b, c, _ in cuts:
            window(one, (a + b) / 2, 2.8, 2.2, 3, frame=WOOD, out=0.5)
        return one
    return s.add(around(plain))


def in_the_sea(s, h):
    """A smaller stone room, set back. The terrace all round it still holds the water that came over it, knee-deep and more, with nothing at its
    edge; people walk to their door on boards laid over it."""
    deck(s)
    hw, hd, mid = 9.4, 7.6, MID * SMALL
    s.hull([(x * (hw - 0.6 * (y > 2)), y, mid + z * (hd - 0.6 * (y > 2))) for x in (-1, 1) for z in (-1, 1) for y in (0.9, h)], shade(GRANITE, 0.9))
    for k, (w, at) in enumerate(((hw, (0, 0, mid + hd - 0.35)), (hd, (hw - 0.35, 0, mid)), (hw, (0, 0, mid - hd + 0.35)), (hd, (0.35 - hw, 0, mid)))):
        one = Shape()
        cuts = [(-2.9, 2.9, 0, 8.8), hole(-6, 4.6, 1.8, 2.4), hole(6, 4.6, 1.8, 2.4)] if k == 0 else [hole(0, 4.6, 2.2, 2.6)]
        courses(one, (-w + 1, w - 1), (3.0, h - 0.4), GRANITE, cuts, 1.9, 3.8, 0.36, False)
        if k == 0:
            face_box(one, (-2.1, 2.1), (3.6, 8), (0, 0.2), FOOT)
            planks(one, (-1.8, 1.8), (3.7, 7.6), WOOD, 3, (0.1, 0.4))
            for x in (-1, 1):
                lump(one, sorted((x * 1.95, x * 2.8)), (3.2, 7.9), (0, 0.8), tone(GRANITE), 0.12)
                window(one, x * 6, 4.6, 1.8, 2.4, pane=DEEP if x < 0 else mix(WARM, WOOD, 0.3))
            lump(one, (-3.4, 3.4), (7.95, 9.1), (0, 1.05), tone(GRANITE), 0.2)
        else:
            window(one, 0, 4.6, 2.2, 2.6)
        s.add(one, at, 90 * k)
    for x in (-1, 1):
        for z in (-1, 1):
            pier(s, sorted((x * (hw - 1.5), x * (hw + 0.2))), sorted((mid + z * (hd - 1.5), mid + z * (hd + 0.2))), 0.95, h - 0.1, 4, 0.05)
    for k in range(3):  # the boards to the door, on posts that stand in the water
        s.hull([(x, y + 0.03 * k, z) for x in (-1.9 + 1.28 * k, -0.72 + 1.28 * k) for y in (3.75, 4.02) for z in (6.4, 10.5 + 0.3 * (k % 2))], tone(WOOD, 0.12))
    for z in (7.4, 9.7):
        for x in (-1.7, 1.7):
            s.beam((x, 0.9, z), (x, 3.9 if x > 0 else 6.9, z), 0.42, WOOD, 5)
    s.beam((-1.7, 6.6, 9.8), (-1.7, 6.5, 6.6), 0.26, WOOD)
    return s


def sea_slab():
    """The water on that terrace: dark, upright at its edge, foam only along its lip."""
    s, line = Shape(), []
    x1, z0, z1 = 13.2, -10.6, 10.1
    for (a, b), (c, d), n in (((-x1, z1), (x1, z1), 18), ((x1, z1), (x1, z0), 10), ((x1, z0), (-x1, z0), 9), ((-x1, z0), (-x1, z1), 10)):
        line += [(a + (c - a) * k / n, b + (d - b) * k / n) for k in range(n)]
    rows, n = [], len(line)
    for k, (x, z) in enumerate(line):
        a = 2 * math.pi * k / n
        up, belly = 0.32 * math.sin(5 * a) + 0.22 * math.sin(13 * a + 1), 0.22 + 0.16 * math.sin(9 * a)
        rows.append([(x * (1 + q / 13), y + up * min(1, (y - 0.9) / 2), z * (1 + q / 10.5)) for q, y in ((0, 0.98), (belly, 1.7), (belly + 0.12, 2.6), (belly - 0.1, 3.15), (-0.55, 3.4), (-3.6, 3.12))])
    rows.append(rows[0])
    tones = (shade(DEEP, 0.85), DEEP, mix(DEEP, SEA, 0.5))
    skin(s, rows, lambda i, j: tones[j] if j < 3 else mix(PALE, SEA, 0.35 + 0.2 * (i % 2)) if j == 3 else mix(SEA, DEEP, 0.4), lambda m: (m[0] * 0.6, -3, m[2] * 0.6))
    s.poly([r[-1] for r in rows[:-1]], [tuple(range(n))], mix(SEA, DEEP, 0.5))
    return s


def up_glow(kind):
    x, y, wide, high = UP_LIGHT[kind]
    return pane(Shape(), x, y, wide, high, ZF + 0.02)


# ---------------------------------------------------------------- roofs: y = 0 is the top of the walls
EAVE, BACK_EAVE = 11.2, -11.6


def deck(s, wide=13.7, front=LIP, back=-11.3, lamp=True):
    """What every roof stands on: a floor of thick boards on beams whose ends show under the eaves. Its underside is the ceiling of an open room."""
    slab(s, (-wide, wide), (0.02, 0.9), (back, front), shade(WOOD, 0.85))
    for w, at, yaw in ((wide, (0, 0, front), 0), (wide, (0, 0, back), 180), ((front - back) / 2, (wide, 0, (front + back) / 2), 90), ((front - back) / 2, (-wide, 0, (front + back) / 2), -90)):
        s.add(face_box(Shape(), (-w, w), (0.1, 0.95), (-0.1, 0.25), TAR, 0.08), at, yaw)
    for x in np.linspace(-wide + 2.5, wide - 2.5, 6):
        slab(s, (x - 0.42, x + 0.42), (-0.6, 0.1), (back + 1.7, front - 1.9), tone(WOOD, 0.08))
    return hang(s, 0, 1, 0, -4.1) if lamp else s


def chimney(s, x, z, y0, y1, wide=2.6, pots=2):
    """Granite, stepped in once, with clay pots gone black."""
    m = y0 + (y1 - y0) * 0.55
    cut_box(s, (x - wide / 2, x + wide / 2), (y0, m), (z - wide * 0.4, z + wide * 0.4), tone(shade(GRANITE, 0.9)), 0.2)
    cut_box(s, (x - wide * 0.4, x + wide * 0.4), (m, y1), (z - wide * 0.32, z + wide * 0.32), tone(shade(BLUE, 0.92)), 0.2)
    cut_box(s, (x - wide * 0.55, x + wide * 0.55), (y1 - 0.05, y1 + 0.55), (z - wide * 0.46, z + wide * 0.46), tone(shade(DARK, 0.9)), 0.15)
    for k in range(pots):
        lathe(s, (x + (k - (pots - 1) / 2) * 1.15, y1 + 0.5, z), [(0.5, 0), (0.42, 1.2 + 0.4 * (k % 2)), (0.52, 1.5 + 0.4 * (k % 2))], mix(OCHRE, TAR, 0.6), 8)
    return s


def dormer(s, x, z0, y, wide=3.4, high=3.2, deep=5, lit=False, roof=SLATE):
    """A window in a slope, under its own small gable. z0 is its front."""
    h = wide / 2
    s.hull([(x + a, b, c) for a, b in ((-h, y), (h, y), (h, y + high), (-h, y + high), (0, y + high + h * 0.95)) for c in (z0, z0 - deep)], TAR)
    one = Shape()
    window(one, 0, 0.8, wide - 1.5, high - 1.3, 0, pane=mix(WARM, WOOD, 0.25) if lit else DEEP, frame=WOOD, out=0.4)
    s.add(one, (x, y, z0))
    for q in (-1, 1):
        a, b = (x + q * (h + 0.6), y + high - 0.45), (x, y + high + h * 0.95 + 0.25)
        s.hull([(p[0], p[1] + d, c) for p in (a, b) for d in (0, 0.35) for c in (z0 + 0.7, z0 - deep)], tone(roof))
    return s


def roof_gable(high=13.5):
    """Steep slate, its ridge along the street and sagging a little, a chimney at one end and a lit dormer."""
    s, r = deck(Shape()), -0.8
    for a, b in ((-13.4, 0), (0, 13.4)):
        s.hull([(x, y, z) for x in (a, b) for y, z in ((0.9, EAVE - 0.4), (0.9, BACK_EAVE + 0.4), (high - (0.9 if x == 0 else 0), r))], TAR)
    lo, sag = 0.75, high - 0.9
    slates(s, (-13.9, lo, EAVE), (0, lo, EAVE), (0, sag, r), (-13.9, high, r), 8, 5, SLATE, COPPER)
    slates(s, (0, lo, EAVE), (13.9, lo, EAVE), (13.9, high, r), (0, sag, r), 8, 5, SLATE, COPPER)
    slates(s, (13.9, lo, BACK_EAVE), (0, lo, BACK_EAVE), (0, sag, r), (13.9, high, r), 6, 4, SLATE, TAR, 0.45)
    slates(s, (0, lo, BACK_EAVE), (-13.9, lo, BACK_EAVE), (-13.9, high, r), (0, sag, r), 6, 4, SLATE, TAR, 0.45)
    for a, b in ((-14, 0), (0, 14)):
        s.beam((a, high + 0.1 - 0.9 * (a == 0), r), (b, high + 0.1 - 0.9 * (b == 0), r), 0.85, shade(COPPER, 0.8), 6)
    for x in (-1, 1):
        s.add(upright(Shape(), (-10.4, 9.6), 1, lambda q, x=x: 0.7 + (high - 0.9) * (1 - abs(q * -x - r) / (11.4 + x * q * 0.02)), TAR, 1.7), (x * 13.4, 0, 0), 90 * x)
    dormer(s, -5.6, 8.2, 3.0, lit=True, deep=6)
    dormer(s, 4.6, 8.2, 3.0, deep=6)
    return chimney(s, 9.8, -2.4, 9, 18)


def roof_street(high=15):
    """The gable turned to the street: tarred boards, a loft door and a beam to hoist by."""
    s = deck(Shape())
    s.hull([(x, y, z) for x, y in ((-13.3, 0.9), (13.3, 0.9), (0, high - 0.2)) for z in (BACK_EAVE + 0.8, 9.6)], TAR)
    for q in (-1, 1):
        a, b = (q * 14.0, 0.7), (0, high)
        ends = (11.4, BACK_EAVE)[::q]
        slates(s, (*a, ends[0]), (*a, ends[1]), (*b, ends[1]), (*b, ends[0]), 8, 7, mix(SLATE, TAR, 0.35), LIME)
        s.hull([(p[0], p[1] + d, z) for p in ((q * 13.9, 0.45), (0, high - 0.3)) for d in (0, 1.1) for z in (10.7, 11.6)], tone(WOOD))
    s.beam((0, high + 0.15, 11.6), (0, high + 0.15, BACK_EAVE), 0.8, shade(COPPER, 0.8), 6)
    one = upright(Shape(), (-12.4, 12.4), 1, lambda x: high - 0.5 - abs(x) * (high - 0.9) / 13.6, TAR, 1.45, [(-2.2, 2.2, 1, 8.6)])
    planks(one, (-1.9, 1.9), (1.6, 7.4), mix(SEA, TAR, 0.3), 3, (0, 0.25))
    straps(one, (-1.8, 1.8), (2.4, 5.8), (0.2, 0.42))
    for x in (-2.3, 2.3):
        face_box(one, (x - 0.4, x + 0.4), (1, 7.8), (0, 0.65), WOOD, 0.1)
    face_box(one, (-3, 3), (7.6, 8.5), (0, 0.8), WOOD, 0.1)
    for x in (-6.6, 6.2):
        window(one, x, 2.2, 2, 2.6, pane=DEEP if x < 0 else mix(WARM, WOOD, 0.25), frame=WOOD, out=0.6)
    one.beam((0, 10.4, -0.4), (0, 10.7, 3.6), 0.9, WOOD)
    one.beam((0, 8.6, 0.4), (0, 10.3, 2.6), 0.42, WOOD)
    chain(one, (0, 10.4, 3.1), (0, 5.2, 3.1), 0, 0.6)
    s.add(one, (0, 0, 9.6))
    s.add(upright(Shape(), (-12.4, 12.4), 1, lambda x: high - 0.5 - abs(x) * (high - 0.9) / 13.6, TAR, 2.2), (0, 0, BACK_EAVE + 0.8), 180)
    return chimney(s, 6.4, -6, 6, 17.4)


def roof_copper(high=8.6):
    """A steep skirt of copper gone green, with a flat lead top where somebody keeps watch."""
    s, i = deck(Shape()), 3.4
    a = [(x * 13.9, 0.8, z) for x, z in ((-1, EAVE), (1, EAVE), (1, BACK_EAVE), (-1, BACK_EAVE))]
    b = [(x * (13.9 - i), high, z) for x, z in ((-1, EAVE - i), (1, EAVE - i), (1, BACK_EAVE + i), (-1, BACK_EAVE + i))]
    s.hull([*a, *b], shade(COPPER, 0.7))
    for k in range(4):
        sheets(s, a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k], (11, 8, 7, 8)[k], COPPER)
        s.beam(a[k], b[k], 0.6, shade(COPPER, 0.8), 5)
    slab(s, (-10.9, 10.9), (high - 0.1, high + 0.5), (BACK_EAVE + i - 0.5, EAVE - i + 0.5), shade(DARK, 0.8))
    for x in (-10.4, -5.2, 0, 5.2, 10.4):
        s.beam((x, high + 0.4, 7.7), (x + rng.uniform(-0.12, 0.12), high + 3.3, 7.7), 0.34, IRON, 5)
    for y in (1.8, 3.2):
        s.beam((-10.6, high + y, 7.7), (10.6, high + y, 7.7), 0.22, IRON)
    dormer(s, -6, 10.4, 1.6, 3.6, 3.4, 4, roof=COPPER)
    dormer(s, 6, 10.4, 1.6, 3.6, 3.4, 4, lit=True, roof=COPPER)
    chimney(s, -7.4, -4.4, high, 16.4)
    cut_box(s, (1.6, 5.4), (high + 0.4, high + 1.9), (-3.6, 0), WOOD, 0.15)  # the hatch, and what the watcher sits on
    cask(s, (-1.4, high + 0.5, 3.8), 0.9, 1.9, sides=9)
    return s


ARCH = [(11.3, 0.6), (11.5, 3.6), (10.6, 7), (8.6, 10.2), (5.4, 13), (0.9, 15.2)]


def roof_hull():
    """Planked like a hull and by the same hands: strakes lapped over bent ribs, a keel for its ridge. Stones on ropes keep it down in a gale."""
    s = deck(Shape())
    pts = [(q * z, y) for q in (-1, 1) for z, y in ARCH]
    s.hull([(x, y - 0.15, z * 0.97) for x in (-12.9, 12.9) for z, y in pts], TAR)
    for q in (-1, 1):
        for (z0, y0), (z1, y1) in zip(ARCH, ARCH[1:]):
            for k in range(2):
                a = np.array((z0 + (z1 - z0) * k / 2, y0 + (y1 - y0) * k / 2))
                b = np.array((z0 + (z1 - z0) * (k + 1.1) / 2, y0 + (y1 - y0) * (k + 1.1) / 2))
                n = np.array((b[1] - a[1], a[0] - b[0])) / np.linalg.norm(b - a)
                cuts = [-14, rng.uniform(-6, -2), rng.uniform(3, 8), 14] if q > 0 else [-14, rng.uniform(-3, 3), 14]
                for l, r in zip(cuts, cuts[1:]):
                    c = tone(mix(TAR, (WOOD, SEA)[int(rng.integers(2))], rng.choice((0.1, 0.3, 0.75), p=(0.5, 0.35, 0.15))), 0.09)
                    lo, hi, un = a + n * 0.42, b + n * 0.1, a + n * 0.02
                    quad(s, [(l + 0.03, lo[1], q * lo[0]), (r - 0.03, lo[1], q * lo[0]), (r - 0.03, hi[1], q * hi[0]), (l + 0.03, hi[1], q * hi[0])], c, (0, 2, 0))
                    quad(s, [(l + 0.03, lo[1], q * lo[0]), (r - 0.03, lo[1], q * lo[0]), (r - 0.03, un[1], q * un[0]), (l + 0.03, un[1], q * un[0])], shade(c, 0.6), (0, 30, 0))
    cut_box(s, (-14.4, 14.4), (14.9, 16.1), (-0.7, 0.7), WOOD, 0.2)
    for x in (-13.9, 13.9):  # the end ribs
        for q in (-1, 1):
            for (z0, y0), (z1, y1) in zip(ARCH, ARCH[1:]):
                s.beam((x, y0 + 0.2, q * (z0 + 0.1)), (x, y1 + 0.2, q * (z1 + 0.1)), 0.75, WOOD)
    for x in (-1, 1):
        def top(q):
            return float(np.interp(-abs(q), [-z for z, _ in ARCH], [y for _, y in ARCH])) - 0.3
        one = upright(Shape(), (-10.8, 10.8), 1, top, mix(TAR, SEA, 0.3), 1.6, [(-2, 2, 1, 6.8)])
        window(one, 0, 2, 2.2, 3.4, frame=WOOD, out=0.6, bars=2)
        s.add(one, (x * 12.9, 0, 0), 90 * x)
    for x in (-10, -3.6, 3.4, 9.6):
        line = [(x + 0.1 * k, y + 0.55, z * 1.03 + 0.1) for k, (z, y) in enumerate([(0.2, 16), *ARCH[::-1][1:]])]
        s.add(tube(line, 0.15, LIME, 4))
        s.add(tube([line[-1], (x + 0.6, -1.2, 12)], 0.13, LIME, 4))
        stone(s, (x + 0.6, -2.6, 12), (1.6, 1.6, 1.3), GRANITE, rng, 6)
    return s


def roof_tower():
    """A lean-to of slate with a boarded lookout rising through it. Someone up there keeps a light for a boat."""
    s, top = deck(Shape()), 15.4
    s.hull([(x, y, z) for x in (-13.3, 13.3) for y, z in ((0.9, EAVE - 0.4), (0.9, BACK_EAVE + 0.4), (7.6, -4))], TAR)
    slates(s, (-13.9, 0.75, EAVE), (13.9, 0.75, EAVE), (13.9, 7.8, -4), (-13.9, 7.8, -4), 7, 9, SLATE, COPPER)
    slates(s, (13.9, 0.75, BACK_EAVE), (-13.9, 0.75, BACK_EAVE), (-13.9, 7.8, -4), (13.9, 7.8, -4), 4, 8, SLATE, TAR)
    for x in (-1, 1):
        s.add(upright(Shape(), (-10.4, 10.2), 1, lambda q, x=x: 0.8 + 6.4 * min((10.9 + x * q) / 15.2, (11.2 - x * q) / 7.4, 1), TAR, 2), (x * 13.3, 0, 0), 90 * x)
    x0, x1, z0, z1 = 0.6, 10.8, -8.6, 1.4
    s.hull([(x, y, z) for x in (x0, x1) for y in (1, top) for z in (z0, z1)], TAR)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for k in range(4):
        one = boards(Shape(), (-4.6, 4.6), (2, top - 0.2), mix(TAR, SEA, 0.25), [hole(0, 9.6, 5, 3.4)], 1.5)
        window(one, 0, 9.6, 5, 3.4, pane=mix(WARM, WOOD, 0.2) if k == 0 else DEEP, frame=WOOD, out=0.5, bars=2)
        face_box(one, (-5.1, -4.3), (1.8, top - 0.1), (0, 0.6), WOOD, 0.1)
        face_box(one, (4.3, 5.1), (1.8, top - 0.1), (0, 0.6), WOOD, 0.1)
        s.add(one, (cx + (0, 5.1, 0, -5.1)[k], 0, cz + (5, 0, -5, 0)[k]), 90 * k)
    e = [(cx + a * 6.2, top, cz + b * 6.1) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    s.hull([(x, y, z) for x, _, z in e for y in (top - 0.3, top + 0.05)] + [(cx, top + 5.6, cz)], shade(COPPER, 0.7))
    for k in range(4):
        tip = (cx, top + 5.8, cz)
        sheets(s, e[k], e[(k + 1) % 4], np.array(tip) * 0.94 + np.array(e[(k + 1) % 4]) * 0.06, np.array(tip) * 0.94 + np.array(e[k]) * 0.06, 4, COPPER)
        s.beam(e[k], tip, 0.45, shade(COPPER, 0.8), 4)
    s.beam((cx, top + 5.2, cz), (cx, top + 9, cz), 0.3, IRON, 5)
    s.hull([(cx + a, top + 7.8 + b, cz + c) for a, b in ((-0.4, 0), (2.2, 0.5), (2.2, -0.5)) for c in (-0.08, 0.08)], METAL)  # a plain vane
    return chimney(s, -9.2, -3.6, 5.6, 13.6)


def roof_pent():
    """One long slope with its back to the sea, under a net weighed down with stones."""
    s, high = deck(Shape()), 13
    s.hull([(x, y, z) for x in (-13.3, 13.3) for y, z in ((0.9, EAVE - 0.4), (0.9, BACK_EAVE + 0.5), (high - 0.3, -8.6), (6.6, BACK_EAVE + 0.5))], TAR)
    slates(s, (-13.9, 0.7, EAVE), (13.9, 0.7, EAVE), (13.9, high, -8.8), (-13.9, high, -8.8), 9, 8, mix(SLATE, SEA, 0.35), TAR, 0.42)
    slates(s, (13.9, 6.3, BACK_EAVE + 0.2), (-13.9, 6.3, BACK_EAVE + 0.2), (-13.9, high, -8.8), (13.9, high, -8.8), 3, 8, SLATE, TAR)
    s.beam((-14, high + 0.15, -8.8), (14, high + 0.15, -8.8), 0.8, shade(COPPER, 0.8), 6)
    s.add(boards(Shape(), (-13.2, 13.2), (1, 6.4), TAR, (), 1.7), (0, 0, BACK_EAVE + 0.5), 180)
    for x in (-1, 1):
        s.add(upright(Shape(), (-10.6, 10.6), 1, lambda q, x=x: min(0.7 + (10.9 + x * q) * 0.61, 6.8 + (11 - x * q) * 2.2) - 0.1, TAR, 1.9), (x * 13.3, 0, 0), 90 * x)

    def on(x, z):
        return x, 0.7 + (EAVE - z) * (high - 0.7) / 20 + 0.62, z
    for k in range(6):  # the net
        x = -12.5 + 5 * k
        s.add(tube([on(x, 11.1), on(x + 0.3, 1), on(x, -8.6)], 0.14, LIME, 4))
        s.add(tube([on(x, 11.1), (x, -0.9, 11.9)], 0.13, LIME, 4))
        stone(s, (x, -2.2, 11.9), (1.5, 1.5, 1.2), GRANITE, rng, 6)
    for z in (7.4, 2.4, -2.6, -6.6):
        s.add(tube([on(-13.6, z), on(-4, z + 0.3), on(4, z - 0.2), on(13.6, z)], 0.12, LIME, 4))
    return chimney(s, 8, -4.6, 8, 17.6, 3)


# ---------------------------------------------------------------- the held sea, steps and the ground at the door
def loft(s, rows, color):
    """A solid through closed rings of points, with its ends shut. color(i, k) or one value."""
    n, pts = len(rows[0]), [p for r in rows for p in r]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rows) - 1) for k in range(n)]
    tones = [color(i, k) if callable(color) else color for i in range(len(rows) - 1) for k in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range(len(pts) - n, len(pts)))]
    tones += [tones[0], tones[-1]]
    p = np.array(pts, float) - np.mean(pts, 0)
    if sum(np.dot(p[f[0]], np.cross(p[f[k]], p[f[k + 1]])) for f in faces for k in range(1, len(f) - 1)) < 0:
        faces = [f[::-1] for f in faces]
    return s.poly(pts, faces, tones)


def wave():
    """A breaking sea, stopped. Its foot has long since run away; the rest was never told to fall. z = 0 is the middle of what it hangs over."""
    s, rows = Shape(), []
    spine = np.array(curve([(-11.6, 1.5), (-13.4, 8), (-12.6, 15), (-7.5, 21), (0.5, 22.6), (6.6, 19.8), (8.6, 15.4)], 3))
    way = np.gradient(spine, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side, m = np.column_stack([-way[:, 1], way[:, 0]]), len(spine)
    fat = np.interp(np.linspace(0, 1, m), (0, 0.15, 0.45, 0.8, 1), (0.25, 1.5, 1.9, 1.1, 0.2))
    for i, x in enumerate(np.linspace(-15.4, 15.4, 23)):
        end = 1 - 0.62 * abs(x / 15.4) ** 5
        lag = 0.9 * math.sin(i * 1.1) + 0.5 * math.sin(i * 2.3)
        t = np.linspace(0, 1, m)
        mid = spine + np.column_stack([lag * 0.5 * t, (0.8 * math.sin(i * 0.8) + 0.4 * math.sin(i * 2.1)) * np.sin(t * math.pi)])
        mid[0, 1] += 1.6 * math.sin(i * 1.7)  # the torn lower edge
        mid[-1] += (0.9 * math.sin(i * 2.9), 1.1 * math.sin(i * 1.9 + 1))
        a, b = mid + side * (fat * end)[:, None], mid - side * (fat * end)[:, None]
        rows.append([(x * (1 - 0.03 * math.sin(k)), q[1], q[0]) for k, q in enumerate([*a, *b[::-1]])])

    def water(i, k):
        j = min(k, 2 * m - 1 - k)  # along the spine, from foot to lip
        if j >= m - 3:
            return tone(mix(PALE, SEA, 0.25), 0.08)
        return tone(mix(DEEP, SEA, 0.25 + 0.6 * j / m + 0.15 * (i % 2)), 0.07)
    loft(s, rows, water)
    r = np.random.default_rng(5)
    for _ in range(26):  # what had already let go
        x, q = r.uniform(-14, 14), r.uniform(0.2, 0.7)
        s.rock((x, 15.4 - r.uniform(0.4, 4.4), 8.6 + r.uniform(-0.8, 2.6)), (q, q * 1.5, q), mix(PALE, SEA, r.uniform(0.2, 0.7)), int(r.integers(999)), 8)
    return s


STEPS_LONG = 12


def worn_box(s, x, y, z, color, c=0.12):
    """A box whose upper edges are worn off: enough for what lies about."""
    return s.hull([(a, b, d) for a in x for b in (y[0], y[1] - c) for d in z] + [(a, y[1], d) for a in (x[0] + c, x[1] - c) for d in (z[0] + c, z[1] - c)], color)


def steps(count=STEPS_LONG, wide=21.6):
    """A broad flight of worn granite down from an open floor. It runs on into the ground, so one mesh suits every height."""
    s = Shape()
    for k in range(count):
        y, z = -0.1 - RISE * (k + 1), RUN * (k + 1)
        cuts = np.linspace(-wide / 2, wide / 2, 3 + k % 2)
        cuts[1:-1] += rng.uniform(-1.6, 1.6, len(cuts) - 2)
        for a, b in zip(cuts, cuts[1:]):
            d = rng.uniform(-0.05, 0.05)
            s.hull([(x, h, q) for x in (a + 0.03, b - 0.03) for h, q in ((y - 3, z + d), (y - 0.12, z + d), (y, z + d - 0.13), (y, z - RUN - 0.2))], tone(mix(STONE, LIME, rng.uniform(0, 0.4)), 0.07))
    for x in (-1, 1):
        cheek(s, x * (wide / 2 + 0.75), 1.5, count, 0.9)
    return s


def cheek(s, x, wide, count, high, way=1):
    """The side of a flight: square stones that go down with it, two steps to a stone, the first one taller and capped."""
    for k in range(count // 2):
        top = high - 0.1 - RISE * 2 * k
        worn_box(s, (x - wide / 2, x + wide / 2), (top - 5, top), (2 * k + 0.04, 2 * k + 1.96), stained(tone(mix(GRANITE, BLUE, 0.3 * (k % 3))), 5), 0.12)
    worn_box(s, (x - wide * 0.62, x + wide * 0.62), (high - 0.15, high + 0.35), (-0.15, 2.15), tone(shade(GRANITE, 1.08)), 0.12)
    return s


def flight():
    """Steps along +X from x = 0, y = 0, between square stones that go down with them; whatever is not needed lies in the ground."""
    s = Shape()
    for k in range(STEPS_LONG):
        y, z = -RISE * (k + 1), RUN * k
        s.hull([(x, h, q) for x in (-4.35, 4.35) for h, q in ((y, z - 0.3), (y, z + RUN - 0.12), (y - 0.12, z + RUN + 0.03), (y - 1.6, z + RUN + 0.03))], tone(mix(STONE, LIME, rng.uniform(0, 0.4)), 0.09))
    for x in (-4.92, 4.92):
        cheek(s, x, 1.15, STEPS_LONG, 0.7)
    return Shape().add(s, yaw=90)


# ---------------------------------------------------------------- how a building sits on its lot, and the terraces that go with it
CENTRE = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))["centre"][0]
YARD_SIZE = (12.0, 11.6)  # half width and depth of the terrace behind a house
SIDE_WIDE = dict(SMITH=10, CARPENTER=10, STORE=8, STABLES=8, GRANARY=8, INN=9.2, TAVERN=9.2)
SIDE_LONG = 22
G = -0.6  # the top of a terrace, just under the floor it belongs to


def seat(row):
    """How far a building stands from the middle of its lot: its front on the street, and in a wide lot away from the town's middle, so that
    the yard beside it is the first thing seen."""
    k = SIZES[row["kind"]]
    if row["kind"] == "faith":
        return 0.0, 0.0
    x = turn((1, 0, 0), row["yaw"])
    near = 1 if x[0] * (CENTRE[0] - row["at"][0]) + x[2] * (CENTRE[1] - row["at"][1]) > 0 else -1
    spare = row["wide"] / 2 - 13.9 * k
    return (-near * spare if spare > 2.5 else 0.0), row["deep"] / 2 - 0.6 - LIP * k


def beside(lot):
    """Where the yard next to a building starts: x and z of the middle of its street side, seen from the building."""
    dx, dz = lot.shift
    wide = SIDE_WIDE[{"Inn": "INN", "Tavern": "TAVERN", "Smith": "SMITH", "Carpenter": "CARPENTER", "Stables": "STABLES", "Granary": "GRANARY"}.get(lot.row["name"], "STORE")]
    return (1 if dx < 0 else -1) * (lot.row["wide"] / 2 - wide / 2) - dx, lot.row["deep"] / 2 - 2.2 - dz


def off_way(x, z):
    """How far a point lies outside the roads."""
    build_land.paving(x, z)
    return float(np.ravel(build_land._survey[0].road(np.array([float(x)]), np.array([float(z)]))[0])[0])


def terrace(s, half, deep, walls="lrb", gate=None, way=None):
    """Ground held up by granite: z = 0 is its near edge and it runs back to -deep; its top is at G. walls names the sides with a breast wall,
    gate is the span in the far wall left open, way the x of steps down from the near edge."""
    s.hull([(x * (half - 0.45), y, z) for x in (-1, 1) for y in (-13, G - 0.35) for z in (0.4, 0.45 - deep)], shade(DARK, 0.66))
    n, m = max(2, round(half / 2.8)), max(2, round(deep / 3.8))
    zs = np.linspace(0.38, 0.5 - deep, m + 1)
    for k, (a, b) in enumerate(zip(zs, zs[1:])):
        xs = np.linspace(0.5 - half, half - 0.5, n + k % 2)
        for l, r in zip(xs, xs[1:]):
            s.hull([(x, y, z) for x in (l + 0.05, r - 0.05) for z in (a - 0.05, b + 0.05) for y in (G - 0.4, G - rng.uniform(0, 0.05))], tone(mix(STONE, LIME, rng.uniform(0, 0.4)), 0.08))
    for name, wide, at, yaw in (("l", deep, (0.45 - half, 0, -deep / 2 + 0.2), -90), ("r", deep, (half - 0.45, 0, -deep / 2 + 0.2), 90), ("b", 2 * half, (0, 0, 0.45 - deep), 180), ("f", 2 * half, (0, 0, 0.4), 0)):
        one, h = Shape(), wide / 2 - 0.3
        courses(one, (-h, h), (-7.4, G - 0.02), shade(STONE, 0.86), high=3.2, long=7.5, out=0.4, stain=False)
        if name in walls:
            for l, r in free((-h - 0.2, h + 0.2), 0, 2, [(-gate[1], -gate[0], -1, 3)] if gate and name == "b" else ()):
                slab(one, (l + 0.1, r - 0.1), (G - 0.1, 1.7), (-0.75, 0.05), shade(STONE, 0.84))
                courses(one, (l, r), (G, 1.72), GRANITE, high=2.6, long=4.2, out=0.24, stain=False)
                cuts = np.linspace(l, r, max(1, round((r - l) / 3.6)) + 1)
                for a, b in zip(cuts, cuts[1:]):
                    worn_box(one, (a + 0.03, b - 0.03), (1.72, 2.2), (-1.0, 0.36), tone(shade(GRANITE, 1.05), 0.08), 0.12)
        s.add(one, at, yaw)
    if way is not None:
        for k in range(8):
            y = G - RISE * (k + 1)
            worn_box(s, (way - 2.1, way + 2.1), (y - 2.5, y), (0.3 + k, 1.45 + k), tone(STONE, 0.08), 0.08)
    return s


def longboat(s, at, long=13.0, beam=4.6, deep=2.2, yaw=0, over=False, pitch=0, planks_=5, skip=(), low=True):
    """A clinker boat lying along X, its keel at y = 0; over turns it keel up. skip are (piece, strake) still missing from its near side; low is
    whether anyone can see up into it."""
    one, n = Shape(), 8
    ts = np.linspace(-1, 1, n + 1)
    half = lambda t, u: beam / 2 * (1 - abs(t) ** 2.6) ** 0.8 * math.sin(math.pi / 2 * (0.12 + 0.88 * u)) + 0.08  # noqa: E731
    rise = lambda t, u: deep * u ** 1.35 + 0.9 * abs(t) ** 3 * (0.35 + 0.65 * u)  # noqa: E731
    for i in range(n):
        for k in range(planks_):
            for q in (-1, 1):
                if q > 0 and (i, k) in skip:
                    continue
                c = tone(mix(TAR, WOOD, (0.25, 0.6, 0.45, 0.8, 0.3)[(k + i // 3) % 5]), 0.08)
                pts = []
                for t in (ts[i], ts[i + 1]):
                    for u, o in ((k / planks_, 0.14), ((k + 1.12) / planks_, 0.0)):
                        pts.append((t * long / 2, rise(t, min(u, 1)), q * (half(t, min(u, 1)) + o)))
                a, b, c2, d = pts
                quad(one, [a, c2, d, b], c, (0, deep * 1.2, 0))
                if not over or low:
                    quad(one, [(x, y, z - q * 0.12) for x, y, z in (a, c2, d, b)], shade(c, 0.7), (a[0], -4, q * 30))
    for q in (-1, 1):  # its rail
        for a, b in zip(ts, ts[1:]):
            one.beam((a * long / 2, rise(a, 1), q * half(a, 1)), (b * long / 2, rise(b, 1), q * half(b, 1)), 0.34, WOOD)
    for a, b in zip(ts, ts[1:]):
        one.beam((a * long / 2, rise(a, 0) - 0.08, 0), (b * long / 2, rise(b, 0) - 0.08, 0), 0.4, shade(WOOD, 0.8))
    for t in (-0.45, 0.05, 0.5):
        one.box((t * long / 2, deep * 0.72, 0), (0.9, 0.18, 2 * half(t, 0.6) - 0.1), tone(WOOD, 0.1))
    return fit.put(s, one, at, yaw, 180 if over else 0, pitch)


def coil(s, at, r=1.0, turns=3, color=LIME):
    for k in range(turns):
        q = r * (1 - 0.08 * k)
        lathe(s, (at[0], at[1] + 0.3 * k, at[2]), [(q * 0.55, 0.05), (q * 0.9, 0.0), (q, 0.16), (q * 0.86, 0.33), (q * 0.55, 0.3)], tone(color, 0.08), 10)
    return s


def pot(s, at, yaw=0):
    """A pot for crabs: a slatted floor, three bows, a skin of dark net."""
    one = Shape()
    slab(one, (-1.3, 1.3), (0.02, 0.2), (-0.8, 0.8), WOOD)
    arch = [(-0.8, 0.15), (-0.78, 0.9), (-0.4, 1.3), (0.4, 1.3), (0.78, 0.9), (0.8, 0.15)]
    one.hull([(x, y * 0.94, z * 0.92) for x in (-1.2, 1.2) for z, y in arch], shade(FOOT, 0.95))
    for x in (-1.25, 0, 1.25):
        for (z0, y0), (z1, y1) in zip(arch[::2], arch[1::2]):
            one.beam((x, y0, z0), (x, y1, z1), 0.15, LIME, 3)
    for z, y in arch[1:5]:
        one.beam((-1.3, y, z), (1.3, y, z), 0.11, WOOD, 3)
    return s.add(one, at, yaw)


def windlass(s, at, yaw=0, wide=2.6):
    """Two cheeks, a drum wound with rope, a toothed iron wheel with its pawl, and cranks for two men."""
    one = Shape()
    for x in (-wide / 2, wide / 2):
        one.hull([(x + a, y, z) for a in (-0.18, 0.18) for y, z in ((0, -1.1), (0, 1.1), (2.6, -0.35), (2.6, 0.35))], tone(WOOD, 0.06))
    slab(one, (-wide / 2 - 0.4, wide / 2 + 0.4), (0, 0.3), (-1.3, 1.3), shade(WOOD, 0.8))
    drum = lathe(Shape(), (0, 0, 0), [(0.42, -wide / 2), (0.42, -wide * 0.33), (0.72, -wide * 0.31), (0.68, 0), (0.72, wide * 0.31), (0.42, wide * 0.33), (0.42, wide / 2)], lambda i, k: (WOOD, WOOD, LIME, shade(LIME, 0.88), WOOD, WOOD)[i], 10)
    fit.put(one, drum, (0, 2.0, 0), roll=90)
    gear = lathe(Shape(), (0, 0, 0), [(0.98, -0.12), (0.98, 0.12)], IRON, 18, step=0.84)
    fit.put(one, gear, (wide / 2 + 0.38, 2.0, 0), roll=90)
    one.beam((wide / 2 + 0.38, 0.5, 1.15), (wide / 2 + 0.38, 1.6, 0.75), 0.2, METAL)
    for x in (-1, 1):
        a = x * (wide / 2 + 0.6)
        one.beam((x * wide / 2, 2.0, 0), (a, 2.0, 0), 0.22, IRON).beam((a, 2.0, 0), (a, 2.0 + 1.0 * x, 0.6), 0.2, IRON).beam((a - 0.1 * x, 2.0 + x, 0.6), (a + 0.8 * x, 2.0 + x, 0.6), 0.24, WOOD, 6)
    return s.add(one, at, yaw)


def great_anchor(s, at, high=6.0, yaw=0, pitch=0, roll=0, stock=True):
    """An anchor lying in its own plane X-Y with its crown at y = 0; high is its shank."""
    one, k = Shape(), high / 6
    one.hull([(x, y, z) for y, w in ((0, 0.42), (6, 0.26)) for x in (-w, w) for z in (-w * 0.8, w * 0.8)], tone(IRON, 0.05))
    for q in (-1, 1):
        arc_ = [(0, 0.1), (q * 1.1, 0.25), (q * 2.0, 0.95), (q * 2.55, 2.0)]
        for i, (a, b) in enumerate(zip(arc_, arc_[1:])):
            w0, w1 = 0.46 - 0.08 * i, 0.38 - 0.08 * i
            one.hull([(p[0] + e, p[1] + f, z) for p, w in ((a, w0), (b, w1)) for e, f in ((-w * 0.7, 0), (w * 0.7, 0), (0, -w), (0, w)) for z in (-w * 0.7, w * 0.7)], tone(shade(IRON, 0.95), 0.06))
        one.hull([(q * 1.6, 1.75, -0.75), (q * 1.6, 1.75, 0.75), (q * 2.5, 0.95, -0.75), (q * 2.5, 0.95, 0.75), (q * 2.95, 2.75, 0), (q * 2.6, 2.75, 0)], shade(IRON, 1.12))
    if stock:
        one.beam((0, 5.2, -2.2), (0, 5.2, 2.2), 0.5, WOOD, 6)
    ring_ = [(math.sin(a) * 0.6, 6.45 + math.cos(a) * 0.6, 0) for a in np.linspace(0, 2 * math.pi, 9)]
    one.add(tube(ring_, 0.14, IRON, 5))
    return fit.put(s, one, at, yaw, pitch, roll, k)


def lean_to(s, x, z, y0, y1, roof=SLATE):
    """A slate roof on posts: x and z are its limits, y0 its height at the far edge z[0], y1 at the near edge z[1]."""
    for a in x:
        q = a + (0.3 if a == x[0] else -0.3)
        worn_box(s, (q - 0.3, q + 0.3), (G, y0 - 0.15), (z[0] + 0.3, z[0] + 0.9), tone(WOOD, 0.08), 0.08)
        s.beam((q, y0 - 2.0, z[0] + 0.6), (q + (1.7 if a == x[0] else -1.7), y0 - 0.2, z[0] + 0.6), 0.34, WOOD)
        s.beam((q, y0 - 0.1, z[0] + 0.3), (q, y1 - 0.15, z[1] - 0.05), 0.42, WOOD)
    s.beam((x[0], y0 - 0.12, z[0] + 0.6), (x[1], y0 - 0.12, z[0] + 0.6), 0.5, WOOD)
    s.hull([(a, y, b) for a in x for y, b in ((y0 + 0.05, z[0]), (y0 + 0.25, z[0]), (y1 + 0.05, z[1]), (y1 + 0.25, z[1]))], shade(TAR, 0.9))
    return slates(s, (x[1] + 0.2, y0 + 0.2, z[0] - 0.25), (x[0] - 0.2, y0 + 0.2, z[0] - 0.25), (x[0] - 0.2, y1 + 0.3, z[1]), (x[1] + 0.2, y1 + 0.3, z[1]), 4, max(3, round((x[1] - x[0]) / 2)), roof, COPPER, 0.26)


def woodpile(s, x, z, rows=4, r=0.42, long=2.2):
    """Split logs stacked end out between two posts, facing +Z."""
    n = int((x[1] - x[0]) / (2.05 * r))
    for j in range(rows):
        for k in range(n - j % 2):
            q = r * rng.uniform(0.86, 1.02)
            a = x[0] + r * (2.05 * k + 1 + j % 2)
            s.cylinder((a, G + r + j * r * 1.78, z - long / 2 + rng.uniform(-0.12, 0.12)), q, long, (tone(BARKED, 0.12)), 6, yaw=0, pitch=90)
    for a in x:
        s.beam((a, G, z), (a, G + rows * r * 1.9 + 0.5, z), 0.34, WOOD)
    return s


BARKED = mix(WOOD, LIME, 0.35)


def yard_fish():
    """Split fish drying on two racks, and the smoke house they go to next."""
    s = terrace(Shape(), *YARD_SIZE, gate=(6.2, 10.6))
    for z in (-3.6, -7.4):
        for x in (-10.4, -2.4):
            for q in (-1, 1):
                s.beam((x, G, z + q * 1.2), (x, 5.2, z - q * 0.25), 0.34, tone(WOOD))
        for y, o in ((5.0, 0), (3.4, 0.5), (3.4, -0.5)):
            s.beam((-11, y, z + o), (-1.8, y, z + o), 0.24, tone(WOOD))
            for k in range(8):
                x, h = -10 + 1.02 * k + rng.uniform(-0.1, 0.1), rng.uniform(1.25, 1.6)
                c = tone(mix(PALE, METAL, 0.3), 0.12)
                s.hull([(x, y + 0.1, z + o - 0.12), (x, y + 0.1, z + o + 0.12), (x - 0.34, y - h * 0.6, z + o), (x + 0.34, y - h * 0.6, z + o), (x, y - h, z + o)], c)
    worn_box(s, (1.6, 6.0), (G, 6.4), (-5.4, -0.8), shade(TAR, 0.8), 0.1)
    one = boards(Shape(), (-2.2, 2.2), (G, 6.3), TAR, [(-1.1, 1.1, G, 4.9)], 1.2, 0.26)
    planks(one, (-1.0, 1.0), (G + 0.1, 4.7), WOOD, 3, (0, 0.2))
    straps(one, (-0.95, 0.8), (0.6, 3.4), (0.16, 0.34))
    s.add(one, (3.8, 0, -5.4), 180)
    s.add(boards(Shape(), (-2.2, 2.2), (G, 6.3), TAR, (), 1.6, 0.26, 6), (6.0, 0, -3.1), 90)
    slates(s, (6.7, 6.4, -6.3), (0.9, 6.4, -6.3), (0.9, 8.3, -0.7), (6.7, 8.3, -0.7), 4, 4, SLATE, COPPER, 0.26)
    s.hull([(x, y, z) for x in (1.0, 6.6) for y, z in ((6.2, -6.2), (6.5, -6.2), (8.1, -0.7), (6.2, -0.7))], TAR)
    lathe(s, (3.8, 7.0, -3), [(0.55, 0), (0.55, 2.2), (0.9, 2.3), (0.1, 3.0)], IRON, 8)
    cask(s, (9.6, G, -2.0), 1.05, 2.8, sides=10)
    return cask(s, (9.4, G, -4.6), 0.95, 2.4, mix(WOOD, TAR, 0.5), 10)


def yard_nets():
    """A shed for nets, floats and pots, open to the lane behind."""
    s = terrace(Shape(), *YARD_SIZE, gate=(-10.6, -6.4))
    lean_to(s, (-3.4, 11.2), (-6.6, -0.2), 6.4, 8.2)
    s.add(boards(Shape(), (-3.0, 3.0), (G, 7), TAR, (), 1.5, 0.26, 8), (11.0, 0, -3.4), -90)
    slab(s, (11.02, 11.2), (G, 6.6), (-6.4, -0.4), TAR)
    for k in range(5):  # nets over a pole, in folds
        x = -2.6 + 1.05 * k
        s.hull([(x + a, y, z) for a in (-0.42, 0.42) for y, z in ((5.2, -3.4), (5.2, -3.0), (1.0 + 0.4 * (k % 2), -4.1), (1.0 + 0.4 * (k % 2), -2.4))], tone(mix(LIME, TAR, 0.45), 0.1))
        lathe(s, (x, 0.8, -4.0), [(0.16, -0.25), (0.34, 0), (0.16, 0.25)], (RED, COPPER)[k % 2], 7)
    s.beam((-3.4, 5.2, -3.2), (3.4, 5.2, -3.2), 0.3, WOOD)
    for x, y, z, yaw in ((5.2, G, -2.2, 8), (8.2, G, -2.4, -6), (5.4, G, -4.4, 0), (8.4, G, -4.6, 12), (6.8, G + 1.4, -3.2, 4)):
        pot(s, (x, y, z), yaw)
    coil(s, (-5.6, G, -2.6), 1.2)
    coil(s, (-5.4, G, -5.6), 0.95, 2, mix(LIME, WOOD, 0.4))
    for k in range(4):  # oars against the wall
        s.beam((-9.6 + 0.8 * k, G, -2.0), (-9.4 + 0.8 * k, 8.4, 0.05), 0.24, tone(BARKED), 5)
        s.hull([(-9.4 + 0.8 * k + a, y, z) for a in (-0.27, 0.27) for y, z in ((6.4, -0.45), (6.4, -0.3), (9.4, 0.12), (9.4, 0.25))], tone(BARKED))
    return s


def yard_boat():
    """A boat turned over on trestles, and the pitch pot that will seal it."""
    s = terrace(Shape(), *YARD_SIZE, gate=(7.0, 11.0))
    for x in (-7.4, 0.6):
        for q in (-1, 1):
            s.beam((x, G, -5.6 + q * 2.0), (x, 1.9, -5.6 + q * 1.2), 0.4, WOOD)
        s.beam((x, 1.95, -8.2), (x, 1.95, -3.0), 0.5, WOOD)
    longboat(s, (-3.4, 5.0, -5.6), 14, 4.8, 2.4, over=True, low=False)
    lathe(s, (7.4, G, -5.0), [(1.1, 0), (0.95, 0.5), (0.7, 0.5)], shade(FOOT, 0.8), 9)
    for k in range(3):
        a = 2.1 * k
        s.beam((7.4 + 1.3 * math.sin(a), G, -5 + 1.3 * math.cos(a)), (7.4, 4.0, -5), 0.2, IRON)
    lathe(s, (7.4, 0.9, -5), [(0.4, 0), (0.85, 0.3), (0.9, 1.0), (0.8, 1.05), (0.7, 0.8)], lambda i, k: IRON if i < 3 else FOOT, 10)
    for k in range(5):
        s.box((-3 + 0.2 * (k % 2), G + 0.2 + 0.32 * k, -1.2 + 0.1 * (k % 3)), (11.5 - 0.7 * k, 0.26, 1.5), tone(BARKED, 0.1))
    fit.put(s, fit.hammer(Shape(), (0, 0, 0), kind=2), (0.4, G + 1.76, -1.1), 20)
    cask(s, (10.2, G, -1.6), 1.0, 2.7, sides=10)
    return s


def yard_wood():
    """Firewood under a slate cap, the block and the axe, and oilskins on a line."""
    s = terrace(Shape(), *YARD_SIZE, gate=(-2.2, 2.2))
    lean_to(s, (-11.2, -3.6), (-4.4, -0.3), 5.4, 6.8)
    woodpile(s, (-10.6, -4.2), -2.0, 4, 0.5)
    lathe(s, (-1.2, G, -4.6), [(1.15, 0), (0.95, 0.3), (0.95, 1.4), (0.88, 1.5)], lambda i, k: BARKED if i < 2 else mix(BARKED, PALE, 0.3), 9)
    fit.axe(s, (-1.0, G + 1.5, -4.6), 30, 0, 158, 2.6)
    for k in range(5):
        s.box((rng.uniform(-3, 1), G + 0.22, rng.uniform(-7.4, -6)), (1.7, 0.42, 0.5), tone(BARKED, 0.12), yaw=rng.uniform(0, 180))
    for x in (3.0, 11.0):
        s.beam((x, G, -7.6), (x, 6.6, -7.6), 0.42, WOOD).beam((x - 0.9, 6.2, -7.6), (x + 0.9, 6.2, -7.6), 0.3, WOOD)
    rope(s, [(3.0, 6.1, -7.6), (7, 5.6, -7.6), (11.0, 6.1, -7.6)], 0.14, sides=3)
    for k, c in enumerate((TAR, mix(OCHRE, TAR, 0.45), TAR)):  # coats with their sleeves held out
        x, y = 4.9 + 2.2 * k, 5.65
        s.hull([(x + a, b, z) for a, b in ((-0.45, y), (0.45, y), (-0.8, y - 3.0), (0.8, y - 3.1)) for z in (-7.75, -7.45)], tone(c))
        s.hull([(x + a, b, z) for a, b in ((-1.0, y - 0.1), (1.0, y - 0.1), (-0.95, y - 0.75), (0.95, y - 0.75)) for z in (-7.7, -7.5)], tone(shade(c, 0.9)))
    cask(s, (9.8, G, -1.8), 1.3, 3.2, sides=12)
    lathe(s, (9.8, G + 3.05, -1.8), [(1.05, 0), (0.05, 0.05)], mix(SEA, DEEP, 0.5), 12)
    return s


def yard_spars():
    """Where rigging is kept: spars on brackets, a windlass, an anchor against the wall with its chain beside it."""
    s = terrace(Shape(), *YARD_SIZE, gate=(-11.0, -7.0))
    for x in (-5.6, 1.4):
        s.beam((x, G, -1.0), (x, 5.8, -1.0), 0.5, WOOD)
        for y in (1.4, 3.4, 5.4):
            s.beam((x, y, -1.0), (x, y + 0.35, -3.2), 0.36, WOOD)
    for y, r, c in ((2.0, 0.42, BARKED), (4.0, 0.36, WOOD), (6.0, 0.34, BARKED)):
        s.add(tube([(-9.4, y + 0.2, -2.2), (-2, y + 0.22, -2.1), (6.4, y + 0.2, -2.2)], [r * 0.7, r, r * 0.6], c, 7))
    s.add(tube([(-7.6, 4.3, -1.8), (-6.4, 4.5, -1.9), (-1, 4.4, -1.9), (3.4, 4.5, -1.9), (4.6, 4.3, -1.8)], [0.1, 0.62, 0.55, 0.6, 0.1], mix(LIME, PALE, 0.3), 7))  # a sail, rolled
    windlass(s, (-2.0, G, -7.4), 0, 2.8)
    great_anchor(s, (8.4, G, -8.6), 7.6, 0, -12, 4)
    for k in range(6):
        a = k * 2.4
        s.add(tube([(4.4 + 0.12 * k * math.sin(a) + 0.5 * math.sin(q), G + 0.16 + 0.05 * k, -7.6 + 0.12 * k * math.cos(a) + 0.32 * math.cos(q)) for q in np.linspace(0, 2 * math.pi, 6)], 0.15, IRON, 3))
    worn_box(s, (8.6, 11.0), (G, 1.5), (-3.6, -1.2), tone(mix(WOOD, TAR, 0.4)))
    for z in (-3.2, -1.6):
        slab(s, (8.5, 11.1), (G, 1.42), (z - 0.18, z + 0.18), IRON)
    return s


def side_yard(name, **how):
    wide = SIDE_WIDE[name]
    return terrace(Shape(), wide / 2, SIDE_LONG, how.get("walls", "b"), None, 0.0), wide / 2


def side_smith():
    """An anchor as long as two men on the trestles, half its arm still to be welded; coal, chain and the big hammer beside it."""
    s, h = side_yard("SMITH")
    lean_to(s, (-h + 0.4, h - 0.6), (-21.2, -14.4), 8.0, 6.6)
    for z in (-3.6, -9.2):
        for q in (-1, 1):
            s.beam((q * 1.9, G, z), (q * 1.4, 1.7, z), 0.5, WOOD)
        worn_box(s, (-2.5, 2.5), (1.6, 2.2), (z - 0.4, z + 0.4), WOOD, 0.1)
    great_anchor(s, (0.2, 2.65, -11.0), 9.0, 0, 90, 0, stock=False)
    fit.anvil_on_stump(s, (-3.0, G, -5.8), 80, 1.1)
    fit.hammer(s, (-2.9, G + 2.34, -5.8), 100, kind=2, long=2.0)
    for k in range(4):  # chain hung in loops from a rail
        x = -3.3 + 1.7 * k
        chain(s, (x, 5.2, -15.4), (x + 1.2, 5.2, -15.4), 2.1 + 0.3 * (k % 2), 0.42)
    s.beam((-h + 0.6, 5.3, -15.4), (h - 0.8, 5.3, -15.4), 0.36, IRON)
    fit.heap(s, (1.6, G, -18.6), 5.4, 2.0, 3.6, shade(FOOT, 0.8), 36, 0.6)
    lathe(s, (3.4, G, -2.2), [(1.1, 0), (1.2, 1.9), (1.05, 1.9), (0.98, 1.6)], lambda i, k: IRON if i < 2 else DEEP, 12)
    return s


def side_carpenter():
    """The bows of a new boat standing in frame, and a log on the horses with the saw in it."""
    s, h = side_yard("CARPENTER")
    worn_box(s, (-0.4, 0.4), (0.3, 1.1), (-20.6, -8.8), WOOD, 0.1)
    for k, z in enumerate((-19.6, -17.4, -15.2, -13.0, -10.8)):
        w = (3.9, 3.8, 3.4, 2.6, 1.4)[k]
        for q in (-1, 1):
            line = [(0, 1.0), (q * w * 0.62, 1.7), (q * w * 0.97, 3.6), (q * w, 6.0), (q * w * 1.04, 7.8 + 0.3 * k)]
            for a, b in zip(line, line[1:]):
                s.beam((*a, z), (*b, z), 0.42, tone(BARKED, 0.06))
        worn_box(s, (-1.0, 1.0), (G, 0.4), (z - 0.4, z + 0.4), shade(WOOD, 0.8), 0.08)
    s.add(tube([(0, 0.8, -8.9), (0, 2.4, -8.0), (0, 5.4, -7.3), (0, 9.4, -7.0)], [0.42, 0.42, 0.4, 0.3], WOOD, 6))
    for q in (-1, 1):
        for y, ws in ((2.0, (2.6, 2.5, 2.2, 1.7, 1.0)), (3.0, (3.5, 3.4, 3.0, 2.3, 1.3))):
            for (za, a), (zb, b) in zip(zip((-19.8, -17.4, -15.2, -13.0, -10.8), ws), zip((-17.4, -15.2, -13.0, -10.8, -7.8), (*ws[1:], 0.35))):
                s.hull([(q * (w + d), y + e, z) for w, z in ((a, za), (b, zb)) for d in (0.2, 0.42) for e in (-0.45, 0.5)], tone(mix(WOOD, TAR, 0.4), 0.1))
    for z in (-1.6, -4.6):
        for q in (-1, 1):
            s.beam((q * 1.2 - 0.8, G, z), (q * -0.4 - 0.8, 1.9, z), 0.3, WOOD)
    s.cylinder((-0.8, 1.9, -6.0), 0.72, 6.2, BARKED, 9, pitch=90)
    s.hull([(-3.0, 1.9 + a, -3.1 + b) for a in (0, 0.55) for b in (-0.03, 0.03)] + [(1.6, 1.9 + a, -3.1 + b) for a in (0, 0.55) for b in (-0.03, 0.03)], shade(METAL, 1.0))
    for x in (-3.0, 1.6):
        s.beam((x, 1.7, -3.1), (x, 3.0, -3.1), 0.22, WOOD, 6)
    for k in range(6):
        s.box((3.6, G + 0.22 + 0.42 * (k // 2), -3.4), (0.36 + 0.7 * 1, 0.36, 5.8), tone(BARKED, 0.1), yaw=rng.uniform(-2, 2)) if k % 2 == 0 else s.box((2.4, G + 0.22 + 0.42 * (k // 2), -3.4), (1.0, 0.36, 5.6), tone(WOOD, 0.1))
    return s


def side_store():
    """Cargo as it was landed: chests under a net, casks lying on chocks, and the jib that swings them in."""
    s, h = side_yard("STORE")
    worn_box(s, (-3.4, -2.4), (G, 13.0), (-3.2, -2.2), WOOD, 0.12)
    s.beam((-2.9, 12.2, -2.7), (3.2, 12.8, -2.7), 0.7, WOOD).beam((-2.7, 8.6, -2.7), (1.4, 12.4, -2.7), 0.5, WOOD)
    for y in (2.6, 11.6):
        worn_box(s, (-3.6, -2.2), (y, y + 0.7), (-3.4, -2.0), IRON, 0.08)
    lathe(s, (2.6, 11.7, -2.7), [(0.2, -0.4), (0.6, -0.2), (0.6, 0.3), (0.2, 0.5)], IRON, 9)
    s.beam((2.6, 11.5, -2.7), (2.6, 5.4, -2.7), 0.2, LIME, 5)
    worn_box(s, (1.5, 3.7), (3.1, 5.0), (-3.7, -1.7), mix(WOOD, TAR, 0.4), 0.12)
    slab(s, (1.4, 3.8), (3.9, 4.15), (-3.8, -1.6), IRON)
    windlass(s, (-2.6, G, -5.6), 90, 2.0)
    for x, y, z, w in ((-1.9, G, -10.6, 3.0), (1.6, G, -10.8, 3.4), (-1.7, G, -14.0, 3.3), (1.7, G, -14.2, 3.0), (0, G + 3.0, -12.4, 2.9)):
        worn_box(s, (x - w / 2, x + w / 2), (y, y + w * 0.92), (z - w / 2, z + w / 2), tone(mix(WOOD, (TAR, LIME)[int(w * 10) % 2], 0.35), 0.1), 0.14)
        for q in (-1, 1):
            slab(s, (x + q * w * 0.36 - 0.14, x + q * w * 0.36 + 0.14), (y + 0.02, y + w * 0.93), (z - w / 2 - 0.08, z + w / 2 + 0.08), shade(WOOD, 0.7))
    for k, (x, y) in enumerate(((-1.9, 1.05), (0.6, 1.05), (-0.65, 3.1))):
        cask_ = cask(Shape(), (0, 0, 0), 1.2, 3.2, sides=10)
        fit.put(s, cask_, (x, G + y, -20.4), pitch=90)
    return s


def side_stables():
    """A trough cut from one stone, a rack of hay, and a flat cart with a wheel off."""
    s, h = side_yard("STABLES")
    for x, z in ((-1, -1.2), (1, -1.2)):
        slab(s, sorted((x * 1.0, x * 1.4)), (G, 1.9), (-6.6, -2.0), tone(GRANITE))
    for z in (-6.5, -2.4):
        slab(s, (-1.4, 1.4), (G, 1.86), (z, z + 0.4), tone(GRANITE))
    slab(s, (-1.0, 1.0), (0.9, 1.3), (-6.2, -2.3), mix(DEEP, SEA, 0.4))
    slab(s, (-3.0, 3.0), (2.2, 2.6), (-17.6, -9.4), WOOD)
    planks(s, (-3, 3), (2.6, 3.6), WOOD, 4, (-9.6, -9.4))
    for q in (-1, 1):
        s.beam((q * 2.4, 2.1, -9.6), (q * 1.6, 0.4, -4.6), 0.4, WOOD)
        fit.put(s, wheel_(), (q * 3.5 if q > 0 else -2.2, G + 1.9, -14.6 if q > 0 else -19.9), 90 if q > 0 else 12, 0 if q > 0 else -14)
    worn_box(s, (-3.0, -1.8), (G, 2.2), (-15.2, -14.0), shade(WOOD, 0.8), 0.1)
    for x, y, z in ((-1.3, 2.6, -15.6), (1.3, 2.6, -15.4), (0, 2.6, -12.4), (0.1, 4.2, -15.2)):
        worn_box(s, (x - 1.2, x + 1.2), (y, y + 1.6), (z - 1.4, z + 1.4), tone(mix(METAL, LIME, 0.45), 0.08), 0.3)
    return s


def wheel_(r=1.9):
    one = Shape().add(tube([(math.sin(a) * r, math.cos(a) * r, 0) for a in np.linspace(0, 2 * math.pi, 15)], 0.2, WOOD, 5))
    for k in range(6):
        a = k * math.pi / 3
        one.beam((0, 0, 0), (math.sin(a) * r, math.cos(a) * r, 0), 0.22, WOOD)
    return one.cylinder((0, 0, -0.4), 0.42, 0.8, IRON, 8, pitch=90)


def bag(s, at, yaw=0, k=1.0):
    """A full sack lying on its side, tied at one end."""
    one = Shape()
    rings = [(0.12, -1.35), (0.2, -1.05), (0.62, -0.75), (0.74, 0), (0.62, 0.7), (0.15, 0.85)]
    c = tone(LIME, 0.08)
    lathe(one, (0, 0, 0), rings, lambda i, j: shade(c, 0.94 + 0.06 * (j % 2)), 7)
    one.verts = [(x * 1.25, y, z * 0.8) for x, y, z in one.verts]
    return fit.put(s, one, (at[0], at[1] + 0.58 * k, at[2]), yaw, 90, 0, k)


def side_granary():
    """Sacks on a pallet and the beam scale they are weighed on."""
    s, h = side_yard("GRANARY")
    r = np.random.default_rng(4)
    for x in (-2.6, 0, 2.6):
        slab(s, (x - 0.3, x + 0.3), (G, 0.1), (-19.6, -11.4), WOOD)
    slab(s, (-3.4, 3.4), (0.12, 0.4), (-19.8, -11.2), tone(WOOD))
    for j, n in enumerate((4, 3, 2)):
        for k in range(n):
            for q in range(2 if j else 3):
                bag(s, ((q - (0.5 if j else 1)) * 2.0 + r.uniform(-0.15, 0.15), 0.4 + 1.2 * j, -18.4 + 1.95 * k + j), r.uniform(0, 180))
    worn_box(s, (-0.35, 0.35), (G, 7.4), (-5.4, -4.7), WOOD, 0.1)
    s.beam((-3.2, 7.0, -5.05), (3.2, 7.6, -5.05), 0.4, IRON, 6)
    for q in (-1, 1):
        y = 7.3 + 0.28 * q
        for a in range(3):
            s.beam((q * 3.0, y, -5.05), (q * 3.0 + 0.9 * math.sin(2.1 * a), y - 4.2, -5.05 + 0.9 * math.cos(2.1 * a)), 0.12, IRON, 3)
        lathe(s, (q * 3.0, y - 4.4, -5.05), [(0.8, 0), (1.15, 0.25), (1.0, 0.25)], METAL, 10)
    bag(s, (-3.0, 7.02 - 4.2, -5.05), 20, 0.7)
    s.box((3.0, 7.58 - 3.9, -5.05), (0.9, 0.9, 0.9), IRON, top=0.7)
    return s


def side_inn():
    """Half a boat set on end over a bench: the best seat in the town when the wind is up."""
    s, h = side_yard("INN")
    one, n = Shape(), 7
    ts = np.linspace(0, 1, n + 1)
    half = lambda t: 2.9 * (1 - t ** 2.6) ** 0.75 + 0.04  # noqa: E731
    for i in range(n):
        for k in range(5):
            for q in (-1, 1):
                a0, a1 = math.pi / 2 * k / 5, math.pi / 2 * (k + 1.1) / 5
                pts = [(q * half(t) * math.sin(min(a, math.pi / 2)) * o, G + 10.6 * t, -2.9 * (1 - 0.55 * t ** 2) * math.cos(min(a, math.pi / 2)) * o) for t in (ts[i], ts[i + 1]) for a, o in ((a0, 1.0), (a1, 1.05))]
                c = tone(mix(TAR, SEA, (0.15, 0.45)[k % 2]), 0.08)
                quad(one, [pts[0], pts[2], pts[3], pts[1]], c, (0, pts[0][1], 0))
                quad(one, [(x * 0.95, y, z * 0.95) for x, y, z in (pts[0], pts[2], pts[3], pts[1])], shade(WOOD, 0.8), (pts[0][0] * 9, pts[0][1], pts[0][2] * 9 - 3))
    for q in (-1, 1):
        for a, b in zip(ts, ts[1:]):
            one.beam((q * half(a) * 1.02, G + 10.6 * a, 0.05), (q * half(b) * 1.02, G + 10.6 * b, 0.05), 0.42, WOOD)
    for a, b in zip(ts, ts[1:]):
        one.beam((0, G + 10.6 * a, -3.0 * (1 - 0.55 * a * a)), (0, G + 10.6 * b, -3.0 * (1 - 0.55 * b * b) * (b < 1)), 0.5, shade(WOOD, 0.8))
    slab(one, (-2.5, 2.5), (0.6, 0.9), (-2.0, -0.2), tone(WOOD))
    for x in (-2, 2):
        slab(one, (x - 0.2, x + 0.2), (G, 0.6), (-1.8, -0.4), shade(WOOD, 0.8))
    s.add(one, (0, 0, -16.8))
    s.add(table(), (0.2, G, -8.0), 84, 0.78)
    lathe(s, (-3.2, G, -2.4), [(1.0, 0), (0.8, 1.6), (1.25, 2.1), (1.1, 2.2), (0.9, 1.9)], lambda i, k: IRON if i < 3 else FOOT, 10)
    return s


def side_tavern():
    """Casks racked on their sides, the tap over a tub, and a table made of one of them."""
    s, h = side_yard("TAVERN")
    for j, xs in enumerate(((-3.0, 0, 3.0), (-1.5, 1.5), (0,))):
        for x in xs:
            fit.put(s, cask(Shape(), (0, 0, 0), 1.45, 4.0, tone(mix(WOOD, TAR, 0.3 * (j % 2)), 0.08), 12), (x, G + 1.75 + 2.5 * j, -20.6), pitch=90)
    for x in (-4.2, 4.2):
        s.beam((x, G, -17.2), (x * 0.55, 4.8, -17.2), 0.42, WOOD)
    for z in (-19.6, -17.6):
        slab(s, (-4.4, 4.4), (G, 0), (z - 0.3, z + 0.3), WOOD)
    lathe(s, (0, G, -15.6), [(0.8, 0), (0.95, 1.0), (0.8, 1.0), (0.75, 0.7)], lambda i, k: WOOD if i < 2 else DEEP, 10)
    s.beam((0, 1.0, -16.6), (0, 0.9, -15.8), 0.2, METAL)
    for x, z in ((-1.8, -9.4), (1.9, -4.4)):
        cask(s, (x, G, z), 1.15, 2.5, sides=12)
        worn_box(s, (x - 1.5, x + 1.5), (1.92, 2.15), (z - 1.5, z + 1.5), tone(WOOD), 0.3)
        lathe(s, (x + 0.4, 2.15, z), [(0.22, 0), (0.25, 0.5), (0.18, 0.5)], IRON, 7)
        for a in (0.6, 2.7, 4.8):
            fit.stool(s, (x + 2.1 * math.sin(a), G, z + 2.1 * math.cos(a)), 40, WOOD)
    return s


YARDS = dict(A=yard_fish, B=yard_nets, C=yard_boat, D=yard_wood, E=yard_spars, SMITH=side_smith, CARPENTER=side_carpenter, STORE=side_store, STABLES=side_stables, GRANARY=side_granary, INN=side_inn, TAVERN=side_tavern)


# ---------------------------------------------------------------- shop fittings
def counter():
    """Stands across the front, waist high to a player: a slab of old deck on tarred boards, strapped at the corners."""
    s = Shape()
    slab(s, (-6.4, 6.4), (0.05, 3.1), (-1, 0.8), shade(TAR, 0.8))
    s.add(planks(Shape(), (-6.4, 6.4), (0.25, 2.95), mix(TAR, WOOD, 0.45), 8, (0, 0.22)), (0, 0, 0.8))
    for a, b, c in ((-7.1, 7.0, (-1.6, 0.1)), (-6.9, 7.2, (0.16, 1.9))):
        cut_box(s, (a, b), (3.05, 3.7), c, tone(WOOD, 0.08), 0.14)
    for x in (-6.5, 0, 6.5):
        cut_box(s, (x - 0.5, x + 0.5), (0.05, 3.04), (-1.1, 1.35), tone(WOOD, 0.06), 0.1)
    for x in (-4.6, 4.6):
        slab(s, (x - 0.3, x + 0.3), (3.0, 3.76), (-1.66, 1.98), IRON)
    return s


def awning():
    """One old sail stretched out over the counter, laced to a spar and patched where it tore."""
    s, rows = Shape(), []
    xs = np.linspace(-11.6, 11.6, 13)
    for y, z, sag in ((14.0, 0.3, 0), (13.5, 2.3, 0.25), (12.8, 4.3, 0.35), (11.9, 6.0, 0)):
        rows.append([(x, y - sag * (1 + math.sin(i * 1.05)), z + 0.12 * math.sin(i * 2)) for i, x in enumerate(xs)])
    cloth = mix(LIME, SEA, 0.35)
    skin(s, rows, lambda i, j: tone(WOOD if (i, j) in ((1, 3), (1, 8)) else cloth, 0.05), lambda q: (q[0], 0, -8))
    skin(s, [[(a, b - 0.12, d - 0.05) for a, b, d in r] for r in rows], shade(cloth, 0.7), lambda q: (q[0], 40, 20))
    s.beam((-12.4, 11.85, 6.1), (12.4, 11.85, 6.1), 0.5, WOOD, 6)
    for x in np.linspace(-11.2, 11.2, 8):
        s.add(tube([(x, 12.3, 5.7), (x + 0.1, 11.9, 6.45), (x, 11.5, 6.0)], 0.09, PALE, 4))
    for x in (-12, 12):
        s.beam((x, 9.2, 0.2), (x, 11.8, 6.0), 0.42, IRON, 5)
        chain(s, (x, 15.6, 0.2), (x, 12.1, 5.9), 0, 0.45)
    return s


def shelf():
    """Stands against a wall: three boards between two posts over a chest. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    planks(s, (-3.7, 3.7), (0.05, 11.2), TAR, 5, (0.05, 0.25))
    slab(s, (-3.7, 3.7), (0.05, 2.6), (0.3, 2.15), shade(WOOD, 0.85))
    planks(s, (-3.6, 3.6), (0.3, 2.4), WOOD, 4, (2.15, 2.32))
    for y in (2.6, 5.6, 8.6):
        cut_box(s, (-3.85, 3.85), (y, y + 0.35), (0.28, 2.5), tone(WOOD, 0.08), 0.08)
    for x in (-3.95, 3.95):
        cut_box(s, (x - 0.35, x + 0.35), (0.05, 11.7), (0.1, 2.2), tone(shade(WOOD, 0.8), 0.05), 0.12)
    for x in (-1.2, 1.2):
        slab(s, (x - 0.35, x + 0.35), (1.35, 1.65), (2.3, 2.55), IRON)
    return s


def pedestal():
    """A bollard of granite, its top worn by ropes."""
    s = lathe(Shape(), (0, 0, 0), [(1.75, 0.05), (1.6, 0.9), (1.35, 1.0), (1.25, 2.4), (1.5, 2.75), (1.75, 3.0), (1.65, 3.4)], lambda i, k: tone((shade(STONE, 0.8), IRON, STONE, STONE, GRANITE, GRANITE)[i], 0.05), 14)
    return s


def rack():
    """Boards on the wall with two iron rails, for blades, shields and coats. y = 0 is the floor, z = 0 its back."""
    s = planks(Shape(), (-5.6, 5.6), (3.05, 11.4), mix(TAR, WOOD, 0.3), 7, (0.05, 0.3))
    for y in (4.6, 9.2):
        s.beam((-5.7, y + 0.2, 0.8), (5.7, y + 0.2, 0.8), 0.36, IRON, 6)
        for x in (-5.2, -2, 2, 5.2):
            slab(s, (x - 0.2, x + 0.2), (y, y + 0.4), (0.3, 1.0), IRON)
    slab(s, (-5.7, 5.7), (0.05, 2.7), (0.07, 1.9), shade(WOOD, 0.8))
    planks(s, (-5.6, 5.6), (0.3, 2.5), WOOD, 6, (1.9, 2.06))
    cut_box(s, (-6, 6), (2.7, 3.05), (0.05, 2.3), tone(WOOD), 0.08)
    return s


def bin_():
    """A tipped fish crate that shows what lies in it to the street."""
    s = Shape()
    s.hull([(x, y, z) for x in (-2.6, 2.6) for y, z in ((0.05, -1.5), (0.05, 1.3), (1.7, 1.5), (3.5, -1.6))], mix(DARK, PALE, 0.4))
    for x in (-2.7, 2.45):
        s.hull([(x + a, y, z) for a in (0, 0.25) for y, z in ((0.05, -1.6), (0.05, 1.5), (2.4, 1.8), (4.2, -1.7))], WOOD)
    for y, z, h in ((0.5, 1.45, 0.6), (1.4, 1.6, 0.8)):
        s.hull([(x, y + a, z + b) for x in (-2.86, 2.86) for a in (0, h) for b in (0, 0.25)], tone(WOOD, 0.1))
    s.hull([(x, y, z) for x in (-2.86, 2.86) for y, z in ((3, -1.6), (4.2, -1.8), (4.2, -1.5), (3, -1.3))], IRON)
    return s


def sign():
    """A board of ship's planking on two brackets over the front. What the shop sells is fixed to it, large. y = 0 is its lower edge."""
    s = planks(Shape(), (-3.5, 3.5), (0.3, 6.3), mix(TAR, WOOD, 0.25), 5, (-0.1, 0.15))
    s.poly([(x, y, -0.1) for x, y in ((-3.5, 0.3), (-3.5, 6.3), (3.5, 6.3), (3.5, 0.3))], [(0, 1, 2, 3)], mix(TAR, WOOD, 0.15))  # its back
    for y in (0, 6.2):
        cut_box(s, (-3.9, 3.9), (y, y + 0.55), (-0.3, 0.5), tone(WOOD, 0.06), 0.12)
    for x in (-3.6, 3.6):
        cut_box(s, (x - 0.32, x + 0.32), (-0.3, 7.1), (-0.42, 0.64), tone(WOOD, 0.06), 0.1)
        s.beam((x, 0.2, -0.1), (x, 0.2, -3.4), 0.45, IRON, 5)
        s.beam((x, 5.2, -0.1), (x, 1.2, -3.4), 0.3, IRON, 5)
    return s


def sign_craft():
    """The same board with a hammer and a saw: work is done here."""
    s = sign()
    for parts, roll, at in (((([(-0.35, -2.8), (0.35, -2.8), (0.35, 1.7), (-0.35, 1.7)], (0, 0.35), WOOD), ([(-1.5, 1.2), (1.5, 1.2), (1.5, 2.5), (-1.0, 2.5), (-1.5, 2.0)], (-0.1, 0.55), shade(IRON, 1.5))), -38, (-0.2, 3.2, 0.3)),
                            ((([(-0.4, -1.3), (0.4, -1.3), (0.85, 2.7), (-0.65, 2.7)], (0, 0.2), GRANITE), ([(-0.65, -2.7), (0.65, -2.7), (0.55, -1.2), (-0.55, -1.2)], (-0.1, 0.35), WOOD)), 38, (0.2, 3.2, 0.9))):
        one = Shape()
        for pts, z, c in parts:
            plate(one, pts, z, c)
        one.verts = [tuple(v) for v in Shape._set(one.verts, (0, 0, 0), roll=roll)]
        s.add(one, at)
    return s


# ---------------------------------------------------------------- stand-ins for goods
def good_sword():
    """A cutlass, point down, its guard at y = 5."""
    s, steel = Shape(), mix(GRANITE, PALE, 0.7)
    for a, b in (((0, 5, 0.5), (0.1, 2.6, 0.55)), ((0.1, 2.6, 0.55), (-0.5, 0, 0.05))):
        s.hull([(p[0] + d * p[2], p[1], z) for p in (a, b) for d, z in ((-1, 0), (1, 0), (0.4, 0.14), (0.4, -0.14))], steel)
    slab(s, (-1.0, 1.0), (5, 5.35), (-0.28, 0.28), METAL)
    s.beam((0, 5.35, 0), (0, 6.7, 0), 0.42, WOOD, 6)
    return s.cylinder((0, 6.6, 0), 0.34, 0.35, METAL, 7)


def good_shield():
    """A round shield of planks with an iron rim and boss. y = 0 is its lowest point."""
    s = Shape()
    plate(s, disc(2.1, (0, 2.15), 16), (-0.12, 0.1), IRON)
    for k in range(5):
        a, b = -1.85 + 0.74 * k, -1.13 + 0.74 * k
        ha, hb = (math.sqrt(max(3.5 - q * q, 0.05)) for q in (a, b))
        plate(s, [(a, 2.15 - ha), (b, 2.15 - hb), (b, 2.15 + hb), (a, 2.15 + ha)], (0.08, 0.24 + 0.05 * (k % 2)), tone(WOOD, 0.1))
    return s.hull([(math.cos(t) * r, 2.15 + math.sin(t) * r, z) for t in np.linspace(0, 5.5, 8) for r, z in ((0.65, 0.25), (0.35, 0.62))], METAL)


def good_flask():
    return lathe(Shape(), (0, 0, 0), [(0.55, 0), (0.62, 0.15), (0.62, 1.1), (0.22, 1.5), (0.22, 1.95), (0.27, 2.0), (0.24, 2.2)], lambda i, k: (COPPER, COPPER, COPPER, COPPER, WOOD, WOOD)[i], 6)


def good_fish():
    """A cod on its side, nose to the left, propped up a little so that it reads from the street."""
    s, skin_ = Shape(), mix(DARK, PALE, 0.35)
    s.hull([(-1.25, 0.5, 0), (-0.5, 0.95, 0.08), (0.5, 0.78, 0.08), (0.95, 0.5, 0), (-0.5, 0.1, 0.08), (0.5, 0.22, 0.08), (-0.2, 0.55, 0.36), (-0.2, 0.55, -0.34)], skin_)
    s.hull([(0.8, 0.5, 0.08), (0.8, 0.5, -0.08), (1.45, 1.0, 0), (1.25, 0.5, 0), (1.45, 0.05, 0)], shade(skin_, 0.8))
    return s.hull([(-0.4, 0.88, 0.05), (0.4, 0.78, 0.05), (0.3, 1.15, 0), (-0.4, 0.88, -0.05)], shade(skin_, 0.75))


def good_scroll():
    """A chart half unrolled."""
    s, paper = Shape(), mix(PALE, WOOD, 0.15)
    s.hull([(x, y, z) for x in (-0.8, 0.8) for y, z in ((0.1, 0.1), (0.1, 0.2), (1.9, -0.2), (1.9, -0.3))], paper)
    for y, z in ((0.28, 0.2), (1.85, -0.25)):
        s.cylinder((-1.0, y, z), 0.24, 2, shade(paper, 0.85), 7, roll=-90)
    plate(s, [(-0.5, 0.7), (-0.1, 0.6), (0.4, 1.2), (0.3, 1.5), (-0.3, 1.3)], (0.05, 0.2), SEA)
    return s


def good_robe():
    """An oilskin coat on its hook. y = 0 is its hem."""
    s, c = Shape(), mix(OCHRE, TAR, 0.35)
    s.hull([(x, y, z) for x, y, z in ((-1.4, 0, 0.45), (1.4, 0, 0.45), (-1.4, 0, -0.3), (1.4, 0, -0.3), (-0.75, 3, 0.35), (0.75, 3, 0.35), (-0.95, 4.8, 0.2), (0.95, 4.8, 0.2), (-0.95, 4.8, -0.2), (0.95, 4.8, -0.2))], c)
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, y in ((0.75, 4.8), (0.75, 3.8), (1.9, 1.9), (1.35, 1.7)) for z in (-0.32, 0.32)], shade(c, 0.88))
    slab(s, (-0.92, 0.92), (2.7, 2.95), (-0.42, 0.46), FOOT)
    return s.hull([(x, y, z) for x, y in ((-0.6, 4.7), (0.6, 4.7), (0.45, 5.3), (-0.45, 5.3)) for z in (-0.3, 0.32)], shade(c, 0.78))


def good_float():
    """A ball of sea glass in a net, as the boats use. y = 0 is its foot."""
    s = lathe(Shape(), (0, 0.95, 0), [(math.sin(a) * 0.9, -math.cos(a) * 0.9) for a in np.linspace(0.3, 2.85, 5)], lambda i, k: mix(COPPER, PALE, 0.1 + 0.07 * i), 9)
    for k in range(3):
        a = math.pi * k / 3
        s.add(tube([(math.cos(a) * math.sin(t) * 0.95, 0.95 - math.cos(t) * 0.95, math.sin(a) * math.sin(t) * 0.95) for t in np.linspace(0, 5.6, 9)], 0.055, WOOD, 3))
    return s


def lamp():
    """The flame of a hanging lantern. y = 0 is the foot of its cage."""
    return lathe(Shape(), (0, 0, 0), [(0.2, 0.15), (0.55, 0.6), (0.5, 1.1), (0.06, 2.0)], lambda i, k: shade(WARM, (0.9, 1, 1.1)[i]), 8)


# ---------------------------------------------------------------- work, stores and rooms. Same origin as the shell
def smith():
    """A forge under a granite hood. The quench needs no trough: a block of sea stands on the floor where it was put."""
    s, x, z = Shape(), -7.6, -5.8
    s.add(courses(Shape(), (-3.8, 3.8), (0.1, 3), STONE, [(-1.6, 1.6, 0.9, 2.4)], 1.4, 2.6, 0.3, False), (x, 0, z + 3.2))
    slab(s, (x - 3.8, x + 3.8), (0.05, 3), (z - 3.6, z + 3.2), shade(STONE, 0.7))
    cut_box(s, (x - 4.1, x + 4.1), (3.02, 3.6), (z - 3.7, z + 3.7), tone(GRANITE), 0.2)
    for q in (-3.5, 3.5):
        pier(s, (x + q - 0.6, x + q + 0.6), (z - 3.4, z + 1.2), 3.6, 7.2, 3, 0.02)
    s.hull([(x + a * w, y, z + b) for a in (-1, 1) for w, y, b0, b1 in ((4.4, 7.2, -3.6, 2.2), (4.2, 8.2, -3.6, 2.0), (1.5, 13.6, -3.4, -0.8)) for b in (b0, b1)], shade(DARK, 0.9))
    cut_box(s, (x - 1.4, x + 1.4), (13.5, 16.6), (z - 3.3, z - 0.9), shade(STONE, 0.75), 0.15)
    fit.anvil_on_stump(s, (0.4, 0.05, -1.6), 12, 1.15)
    fit.hammer(s, (0.2, 2.42, -1.6), 25, kind=2, long=1.7)
    fit.tongs(s, (1.9, 0.1, -3.2), 60)
    fit.bellows(s, (x + 7.4, 0.05, z + 0.2), -90, 3.6, 2.0)
    fit.grindstone(s, (8.4, 0.05, 1.6), -70)
    for k, (a, b) in enumerate(((-9.4, 2.6), (-8.2, 3.4))):
        fit.ingots(s, (a, 0.05, b), 20 + 50 * k, shade(IRON, 1.3))
    cut_box(s, (6.7, 10.2), (0.05, 4.6), (-7.8, -4.4), DEEP, 0.4)
    cut_box(s, (6.9, 10.0), (4.55, 4.8), (-7.6, -4.6), mix(SEA, PALE, 0.35), 0.3)
    s.beam((8.2, 3.4, -5.6), (9.6, 7.6, -5.0), 0.3, shade(IRON, 1.3), 5)
    planks(s, (-2.6, 4.6), (4.6, 9.4), TAR, 5, (-9.7, -9.5))
    cut_box(s, (-2.8, 4.8), (3, 3.5), (-9.7, -7.4), WOOD, 0.12)
    for q in (-2.2, 4.2):
        cut_box(s, (q - 0.4, q + 0.4), (0.05, 3), (-9.4, -7.7), shade(WOOD, 0.85), 0.08)
    for k in range(4):  # hammers and tongs on their nails
        q = -1.7 + k * 1.8
        if k % 2:
            fit.tongs(s, (q, 6.6, -9.3), 0, 90, 90, 2.3)
        else:
            fit.hammer(s, (q, 6.8, -9.4), 0, 90, 90, k, 1.8)
    return s


def carpenter():
    """A boat builder: a hull half planked on its cradle, boards against the wall, a bench."""
    s = Shape()
    for x in (-5.5, 0.5):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((0.05, -4.6), (0.05, 1), (1.2, -4.6), (1.2, 1), (2.6, -4.8), (2.6, 1.2))], WOOD)
    xs = np.linspace(-9.5, 5, 9)

    def half(x):
        t = (x + 9.5) / 14.5
        return 2.9 * math.sin(math.pi * min(0.93, 0.18 + 0.82 * t)) ** 0.7, 1.4 + 2.4 * t ** 3
    for x in xs:  # ribs
        w, y = half(x)
        for q in (-1, 1):
            line = [(0, y), (0.75 * w, y + 0.7), (w, y + 2.4), (w * 1.06, y + 4)]
            for a, b in zip(line, line[1:]):
                s.beam((x, a[1], -1.8 + q * a[0]), (x, b[1], -1.8 + q * b[0]), 0.36, tone(mix(WOOD, PALE, 0.3), 0.06))
    for a, b in zip(xs, xs[1:]):
        (wa, ya), (wb, yb) = half(a), half(b)
        s.beam((a, ya, -1.8), (b, yb, -1.8), 0.7, WOOD)
        for q in (-1, 1):
            for lo, hi, m0, m1 in ((0.1, 0.8, 0.2, 0.8), (0.85, 1.6, 0.82, 0.95), (1.65, 2.35, 0.95, 1.04), (2.4, 3.1, 1.06, 1.1), (3.15, 3.9, 1.1, 1.12)):
                if q > 0 and hi > 1.7 and a > -3:
                    continue  # not planked yet, so the ribs show
                s.hull([(x, y + h, -1.8 + q * (w * m + d)) for x, w, y in ((a, wa, ya), (b, wb, yb)) for h, m in ((lo, m0), (hi, m1)) for d in (0.05, 0.3)], tone(mix(WOOD, TAR, rng.choice((0.1, 0.4))), 0.1))
    s.beam((5, 3.8, -1.8), (6.4, 9, -1.8), 0.8, WOOD)
    for k in range(5):
        s.hull([(x, y, z) for x in (-11.6 + k * 1.2, -10.6 + k * 1.2) for y, z in ((0.05, -8), (0.05, -8.4), (10 + k % 3, -9.4), (10 + k % 3, -9.8))], tone(mix(WOOD, PALE, 0.3 * (k % 2)), 0.1))
    cut_box(s, (3, 11.4), (2.7, 3.4), (-9.6, -6.4), WOOD, 0.12)
    for x in (3.8, 10.6):
        slab(s, (x - 0.5, x + 0.5), (0.05, 2.75), (-9.2, -6.8), shade(WOOD, 0.8))
    s.hull([(x, y, z) for x, y, z in ((4.6, 3.4, -8.4), (6.6, 3.4, -8.4), (4.6, 3.4, -7.8), (6.6, 3.4, -7.8), (4.9, 4.0, -8.3), (6.0, 4.0, -7.9))], shade(WOOD, 1.25))
    for x, z in ((9.4, 0.6), (11.2, 0.6), (9.4, 6), (11.2, 6)):  # sawhorse with a spar on it
        s.beam((x, 0.05, z), (10.3, 3, z), 0.4, WOOD)
    s.beam((10.3, 3.4, -0.6), (10.3, 3.3, 7.4), 0.95, mix(WOOD, PALE, 0.25), 8)
    return s


def crates():
    """Chests, casks and rope as they come off a ship. Round its own middle, about 9 by 8."""
    s = Shape()

    def chest(at, w, c, yaw):
        one = Shape()
        worn_box(one, (-w / 2, w / 2), (0.05, w * 0.85), (-w / 2, w / 2), tone(c, 0.1), 0.14)
        for f in range(4):
            side_ = Shape()
            for y in (0.29, 0.58):
                side_.poly([(-w / 2, w * y, 0.02), (w / 2, w * y, 0.02), (w / 2, w * y + 0.09, 0.02), (-w / 2, w * y + 0.09, 0.02)], [(0, 1, 2, 3)], shade(c, 0.6))
            for q in (-1, 1):
                face_box(side_, sorted((q * w * 0.36, q * w * 0.47)), (0.06, w * 0.86), (0, 0.17), shade(c, 0.8), 0.03)
            one.add(side_, (math.sin(math.radians(90 * f)) * w / 2, 0, math.cos(math.radians(90 * f)) * w / 2), 90 * f)
        s.add(one, at, yaw)
    chest((-2.4, 0, 0.6), 3.8, WOOD, 6)
    chest((2, 0, -1), 4.2, mix(WOOD, TAR, 0.5), -9)
    chest((-2, 3.25, 0.2), 2.8, mix(WOOD, PALE, 0.15), 22)
    for x, z, h in ((3.4, 3, 3.6), (-4, -3.2, 4), (2.4, -4.6, 3.8)):
        cask(s, (x, 0.05, z), 1.4, h)
    for k in range(3):  # a coil of rope
        s.add(tube([(2 + math.sin(a) * (1.4 - 0.1 * k), 3.75 + 0.35 * k, -1 + math.cos(a) * (1.4 - 0.1 * k)) for a in np.linspace(0, 6.1, 14)], 0.2, LIME, 5))
    return s


def stalls():
    """Three boxes with half doors, stone troughs, hay on the loft above."""
    s, hay = Shape(), mix(METAL, LIME, 0.35)
    for x in (-4.1, 4.1):
        slab(s, (x - 0.2, x + 0.2), (0.05, 5.8), (-9.6, 1), WOOD)
        cut_box(s, (x - 0.4, x + 0.4), (5.7, 6.4), (-9.7, 1.2), tone(WOOD), 0.1)
        cut_box(s, (x - 0.5, x + 0.5), (0.05, 8), (0.6, 1.6), tone(shade(WOOD, 0.85)), 0.14)
    for x in (-8.2, 0, 8.2):
        cut_box(s, (x - 2.6, x + 2.6), (0.06, 2.4), (-9.6, -7.6), tone(STONE), 0.2)
        slab(s, (x - 2.2, x + 2.2), (2.35, 2.5), (-9.3, -7.9), DEEP)
        s.hull([(x + a * 3, 0.05 + y, -4 + b * 2.4) for a, b in ((-1, -0.6), (-0.6, 1), (0.8, 1), (1, -0.8), (0, -1.1)) for y in (0, 0.3)], hay)
        for q in (-1, 1):
            planks(s, (x + q * 1.9 - 1.75, x + q * 1.9 + 1.75), (0.4, 4), mix(TAR, WOOD, 0.6), 3, (0.2, 0.45))
            for y in (0.9, 3.0):
                face_box(s, (x + q * 1.9 - 1.75, x + q * 1.9 + 1.75), (y, y + 0.45), (0.45, 0.7), IRON, 0.05)
    for x in (-9, -3, 4, 9.4):
        s.box((x, 9.6 + 0.1 * (x > 0), -8), (4.2, 2.5, 2.5), tone(hay, 0.08), yaw=x)
    cut_box(s, (-12, 12), (7.8, 8.3), (-9.7, -6.2), WOOD, 0.1)
    return s


def silo():
    """Two great strapped vats of grain with chutes, and sacks filled at their feet."""
    s, grain = Shape(), mix(METAL, LIME, 0.3)
    for x in (-6.2, 6.2):
        for q in (-1, 1):
            for z in (-6.8, -1.2):
                cut_box(s, (x + q * 3 - 0.5, x + q * 3 + 0.5), (0.05, 3.4), (z - 0.5, z + 0.5), tone(WOOD), 0.1)
        lathe(s, (x, 0, -4), [(1.4, 2.0), (4.2, 3.6), (4.45, 5.2), (4.5, 5.6), (4.5, 8.6), (4.45, 9.0), (4.1, 12.2)], lambda i, k: IRON if i in (2, 4) else tone(shade(WOOD, (0.9, 1.0, 1.1)[k % 3]), 0.05), 18)
        lathe(s, (x, 0, -4), [(4.1, 12.2), (3.8, 12.2), (3.7, 11.7), (0.3, 12.7)], grain, 14)
        s.beam((x, 3.2, -2.6), (x, 1.7, 0.4), 1.1, shade(WOOD, 0.8), 4)
        s.hull([(x + math.sin(a) * r, y, 1.2 + math.cos(a) * r) for a in np.linspace(0, 5.6, 9) for r, y in ((1.9, 0.06), (1.0, 0.8), (0.3, 1.3))], grain)
    for x, z, y in ((-1.6, -7, 0), (1.3, -7.4, 0), (0, -4.6, 0), (-0.3, -6.6, 1.7)):
        lathe(s, (x, y, z), [(1.0, 0.05), (1.4, 0.6), (1.25, 1.6), (0.45, 2.15), (0.65, 2.6)], lambda i, k: tone(mix(LIME, PALE, 0.4), 0.05), 10)
    return s


def table():
    """A long scrubbed table with two benches."""
    s = Shape()
    for k in range(3):
        worn_box(s, (-3.4, 3.4), (2.9, 3.3), (-1.4 + 0.95 * k, -0.5 + 0.95 * k), tone(mix(WOOD, PALE, 0.12), 0.08), 0.06)
    for x in (-2.5, 2.5):
        for z in (-1, 1):
            s.beam((x, 0.05, z * 1.3), (x, 2.95, z * 0.4), 0.5, WOOD)
        s.beam((x, 1.1, -1), (x, 1.1, 1), 0.35, WOOD)
    for z in (-3, 3):
        worn_box(s, (-3.2, 3.2), (1.5, 1.85), (z - 0.6, z + 0.6), tone(WOOD, 0.08), 0.06)
        for x in (-2.4, 2.4):
            slab(s, (x - 0.25, x + 0.25), (0.05, 1.5), (z - 0.5, z + 0.5), shade(WOOD, 0.85))
    for x, z in ((-1.8, 0.6), (1.5, -0.7), (0.2, 0.9)):
        lathe(s, (x, 3.3, z), [(0.32, 0), (0.36, 0.8), (0.28, 0.82), (0.26, 0.3)], IRON if x > 1 else tone(WOOD, 0.15), 8)
    return s


def room():
    """Two bunks in the back corners like berths in a ship, a sea chest between them, a table and a stool. For homes, the inn and the barracks."""
    s = Shape()
    for x in (-1, 1):
        for y in (1.3, 5.9):
            worn_box(s, sorted((x * 11.9, x * 7.2)), (y, y + 0.5), (-9.4, -0.6), tone(WOOD), 0.08)
            worn_box(s, sorted((x * 11.7, x * 7.5)), (y + 0.5, y + 1.05), (-9.2, -0.8), mix(LIME, PALE, 0.5), 0.2)
            worn_box(s, sorted((x * 11.75, x * 7.4)), (y + 0.6, y + 1.2), (-6.2, -0.75), (SEA if x > 0 else mix(RED, TAR, 0.35)) if y < 3 else shade(DARK, 0.9), 0.2)
            worn_box(s, sorted((x * 11.2, x * 8.1)), (y + 1.0, y + 1.6), (-8.9, -7.4), PALE, 0.22)
            face_box(s, sorted((x * 7.0, x * 7.35)), (y - 0.1, y + 1.0), (-9.4, -0.6), tone(WOOD), 0.05)
        for z in (-9.3, -0.7):
            for w in (7.2, 11.8):
                s.beam((x * w, 0.05, z), (x * w, 8.4, z), 0.5, shade(WOOD, 0.85))
        for y in (3, 4.6):
            s.beam((x * 7.2, y, -0.7), (x * 9.2, y, -0.7), 0.3, WOOD)
        s.beam((x * 9.2, 0.05, -0.7), (x * 9.2, 7, -0.7), 0.4, WOOD)
    worn_box(s, (-2.4, 2.4), (0.06, 1.7), (-9.5, -7.4), WOOD, 0.1)
    s.hull([(x, y, z) for x in (-2.5, 2.5) for y, z in ((1.7, -9.55), (1.7, -7.3), (2.4, -9.2), (2.5, -8.4), (2.4, -7.7))], shade(WOOD, 0.85))
    for x in (-1.6, 1.6):
        slab(s, (x - 0.25, x + 0.25), (0.05, 2.55), (-9.6, -7.25), IRON)
    worn_box(s, (8, 11.6), (2.8, 3.2), (3.8, 7.6), tone(mix(WOOD, PALE, 0.12)), 0.08)
    for x, z in ((8.5, 4.3), (11.1, 4.3), (8.5, 7.1), (11.1, 7.1)):
        s.beam((x, 0.05, z), (x, 2.85, z), 0.45, WOOD)
    lathe(s, (6.6, 0, 5.7), [(0.9, 0.05), (0.75, 1.5), (0.95, 1.6), (0.9, 1.9)], WOOD, 10)
    lathe(s, (9.4, 3.2, 5), [(0.8, 0), (1.0, 0.3), (0.85, 0.3), (0.6, 0.1)], PALE, 10)
    lathe(s, (10.7, 3.2, 6.5), [(0.45, 0), (0.6, 0.6), (0.3, 1.3), (0.38, 1.6)], shade(COPPER, 0.8), 9)
    for k in range(3):  # oilskins and a rope by the door
        s.beam((-12.1, 8 - 0.1 * k, 4 + 1.4 * k), (-11.4, 8.1, 4 + 1.4 * k), 0.25, IRON)
    s.add(good_robe(), (-11.6, 3.0, 5.4), 90, 0.9)
    return s


def fire():
    """Tongues of flame on a bed of coal, y = 0 at their foot."""
    s = Shape()
    for k, (x, z, h) in enumerate(((-1, 0, 1.7), (0, 0.2, 2.6), (1, 0, 2.0), (0.4, -0.5, 1.4), (-0.5, -0.4, 2.0))):
        s.hull([(x + a, y * h, z + b) for a, y, b in ((-0.5, 0, -0.3), (0.5, 0, -0.3), (0, 0, 0.45), (-0.4, 0.4, 0), (0.45, 0.35, 0), (0.1, 1, 0))], shade(0xA8420F if k % 2 else WARM, 1))
    return s


# ---------------------------------------------------------------- guard and shrine
def guard_top():
    """A lookout: a wall of granite to stand behind, a squat stone lamp house, a mast with one signal cone."""
    s = deck(Shape())
    for w, at, yaw in ((13.4, (0, 0, LIP - 0.6), 0), (13.4, (0, 0, -10.8), 180), (10.4, (13.2, 0, MID), 90), (10.4, (-13.2, 0, MID), -90)):
        one = Shape()
        slab(one, (-w, w), (0.9, 3.4), (-0.9, 0), shade(STONE, 0.85))
        courses(one, (-w, w), (0.9, 3.4), GRANITE, high=1.3, long=3.4, out=0.25, stain=False)
        n = max(2, round(w / 3))
        for k in range(n):
            a = -w + 2 * w * k / n
            lump(one, (a + 0.06, a + 2 * w / n - 0.06), (3.42, 4.0), (-1.2, 0.5), tone(GRANITE, 0.08), 0.18)
        s.add(one, at, yaw)
    lathe(s, (0, 0, -2.2), [(6.3, 0.9), (5.9, 2.6), (6.0, 2.7), (5.5, 5.2), (5.6, 5.3), (5.1, 8.2), (5.2, 8.3), (4.8, 11.2), (6.4, 12.0), (6.4, 12.7)], lambda i, k: tone((GRANITE, FOOT, BLUE, FOOT, GRANITE, FOOT, LIME, STONE, STONE)[i], 0.08), 16)
    one = Shape()
    face_box(one, (-1.8, 1.8), (0.9, 7.4), (4.6, 6.0), shade(WOOD, 0.7), 0.1)
    planks(one, (-1.5, 1.5), (1.0, 7), TAR, 3, (5.95, 6.15))
    lump(one, (-2.7, 2.7), (7.4, 8.7), (4.4, 6.6), tone(GRANITE), 0.2)
    s.add(one, (0, 0, -2.2))
    for k in range(8):  # the lamp house, glazed all round
        a = math.radians(22.5 + 45 * k)
        s.beam((math.sin(a) * 4.4, 12.6, -2.2 + math.cos(a) * 4.4), (math.sin(a) * 3.9, 18.4, -2.2 + math.cos(a) * 3.9), 0.45, IRON, 5)
    lathe(s, (0, 0, -2.2), [(5.4, 18.2), (5.5, 18.6), (3.4, 20.6), (1.0, 22.4), (0.7, 23.4), (0.05, 24.2)], lambda i, k: tone(mix(COPPER, TAR, 0.25), 0.08), 16)
    lathe(s, (0, 0, -2.2), [(1.8, 12.7), (1.5, 13.6), (1.9, 14.0)], lambda i, k: IRON, 10)
    s.beam((-9.4, 0.9, -7), (-9.2, 21, -7), 0.7, WOOD, 7)
    s.beam((-9.3, 17, -7), (-5.0, 18.2, -7), 0.4, WOOD, 6)
    rope(s, [(-5.1, 18.2, -7), (-5.1, 16.4, -7)], 0.2)
    s.cylinder((-5.1, 13.4, -7), 1.35, 3, TAR, 12, 0.08)
    for x in (4.5, 6.3):  # a ladder up to the lamp
        s.beam((x, 0.9, 1.4), (x, 12.6, 0.6), 0.3, WOOD)
    for k in range(9):
        s.beam((4.5, 2 + 1.2 * k, 1.33 - 0.08 * k), (6.3, 2 + 1.2 * k, 1.33 - 0.08 * k), 0.24, WOOD)
    return s


SHRINE = (16.2, 20.4)  # half size of its floor


def shrine_base():
    """A floor of great flags with a basin at the far end and benches that face it."""
    s, (w, d) = Shape(), SHRINE
    s.hull([(x * (w - 0.5), y, z * (d - 0.5)) for x in (-1, 1) for z in (-1, 1) for y in (-22, -0.7)], FOOT)
    for wide, at, yaw in ((w, (0, 0, d - 0.5), 0), (w, (0, 0, 0.5 - d), 180), (d, (w - 0.5, 0, 0), 90), (d, (0.5 - w, 0, 0), -90)):
        one = Shape()
        courses(one, (-wide + 0.5, wide - 0.5), (-5.6, -0.8), shade(STONE, 0.82), high=2.2, long=5.6, out=0.4, stain=False)
        courses(one, (-wide + 0.5, wide - 0.5), (-11, -5.7), shade(DARK, 0.62), high=2.7, long=9, out=0.3, stain=False)
        s.add(one, at, yaw)
    zs = np.linspace(-d, d, 9)
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        xs = np.linspace(-w, w, 6 + i % 2)
        xs[1:-1] += rng.uniform(-0.7, 0.7, len(xs) - 2)
        for l, r in zip(xs, xs[1:]):
            top = rng.uniform(-0.02, 0.05)
            cut_box(s, (l + 0.06, r - 0.06), (-0.75, top), (a + 0.06, b - 0.06), tone(mix(STONE, LIME, rng.uniform(0, 0.5)), 0.07), 0.1)
    lathe(s, (0, 0, -11.5), [(6.4, 0.02), (6.4, 1.1), (6.1, 1.4), (5.3, 1.4), (5.2, 0.9), (0.4, 0.9)], lambda i, k: tone((GRANITE, GRANITE, STONE, STONE, DEEP)[i], 0.06), 20)
    for x in (-1, 1):
        for z in (0.2, 5.4, 10.6):
            cut_box(s, sorted((x * 4.4, x * 11.2)), (1.6, 2.1), (z, z + 1.8), tone(WOOD), 0.12)
            cut_box(s, sorted((x * 4.5, x * 11.1)), (2.6, 4.2), (z + 1.7, z + 2.0), tone(WOOD), 0.08)
            for q in (5.2, 10.4):
                cut_box(s, sorted((x * q, x * (q + 0.7))), (0.03, 4.1), (z + 0.3, z + 1.75), shade(WOOD, 0.85), 0.08)
    for x in (-8.6, 8.6):  # what people bring: floats, a coil, a pair of boots, a lamp not lit since
        s.add(good_float(), (x, 0, -13.4), 0, 1.1)
        stone(s, (x + 1.8, 0, -14.6), (2.2, 1.2, 1.8), GRANITE, rng, 9)
        cask(s, (x * 1.18, 0.02, -8.8), 1.1, 2.4)
    return s


RIB = [(14.6, -0.2), (15.3, 6), (15.0, 13), (13.2, 21), (9.2, 28), (4.2, 32.4), (0.2, 34.2)]


def shrine_rib():
    """One rib of the hull, on a granite shoe. Each stands apart, so that people walk in between any two."""
    s, line = Shape(), curve(RIB, 3)
    rows = []
    for k, p in enumerate(line):
        way = np.array(line[min(k + 1, len(line) - 1)]) - np.array(line[max(k - 1, 0)])
        way /= np.linalg.norm(way)
        t = 1.35 - 0.6 * k / len(line)
        rows.append([(p[0] + way[1] * a * t, p[1] - way[0] * a * t, b) for a, b in ((-1, -0.75), (1, -0.75), (1, 0.75), (-1, 0.75))])
    loft(s, rows, lambda i, k: tone(mix(WOOD, TAR, 0.15 * (k % 2)), 0.08))
    cut_box(s, (12.7, 16.4), (0.02, 2.2), (-1.7, 1.7), tone(GRANITE), 0.3)
    for y in (3.2, 9.4):
        x = float(np.interp(y, [p[1] for p in RIB], [p[0] for p in RIB]))
        slab(s, (x - 1.5, x + 1.5), (y, y + 0.55), (-0.9, 0.9), IRON)
    return s


def shrine_roof():
    """The hull itself, keel to the sky: lapped strakes from rib to rib, weeds and barnacles still on it, a patch of light where one is missing."""
    s, line = Shape(), np.array(curve(RIB[2:], 4))
    zs = np.linspace(-18.6, 18.2, 6)
    for q in (-1, 1):
        for j, (a, b) in enumerate(zip(line, line[1:])):
            cuts = zs + (3.4 if j % 2 else 0)
            cuts = [-18.6, *[c for c in cuts if -17 < c < 17], 18.2]
            for z0, z1 in zip(cuts, cuts[1:]):
                if (j, q) == (6, 1) and z0 < 2 < z1:
                    continue
                c = tone(mix(TAR, WOOD if rng.random() < 0.25 else SEA, 0.3), 0.12)
                n = np.array((b[1] - a[1], a[0] - b[0])) / np.linalg.norm(b - a)
                n = n if n[0] + n[1] > 0 else -n
                pts = [(q * (p[0] + n[0] * u), p[1] + n[1] * u, z) for p, us in ((a, (0.95, 1.5)), (b, (0.7, 1.05))) for u in us for z in (z0 + 0.05, z1 - 0.05)]
                s.hull(pts, c)
                if rng.random() < 0.3:
                    m = (a + b) / 2 + n * 1.35
                    for _ in range(3):
                        s.rock((q * m[0], m[1] + rng.uniform(-0.3, 0.3), rng.uniform(z0 + 0.5, z1 - 0.5)), (0.8, 0.7, 0.8), mix(PALE, COPPER, rng.uniform(0, 0.8)), int(rng.integers(999)), 8)
    cut_box(s, (-0.8, 0.8), (34.4, 36.8), (-19.4, 19), tone(WOOD), 0.25)  # keel
    s.hull([(x, y, z) for x in (-0.55, 0.55) for y, z in ((36.6, -19.3), (41, -21.4), (41, -16.4), (36.6, -13.6))], shade(TAR, 0.9))  # the rudder, still hung
    loft(s, [[(x + a, y, z + b) for a, b in ((-0.7, -0.8), (0.7, -0.8), (0.7, 0.8), (-0.7, 0.8))] for x, y, z in curve([(0, 36.4, 18.4), (0, 35.4, 21.6), (0, 31, 23.4), (0, 26.4, 23.8)], 3)], tone(WOOD))  # and the stem
    for q in (-1, 1):  # the bow planks come round to it
        for j in range(5):
            y = 27 + 1.7 * j
            x = float(np.interp(y, [p[1] for p in RIB], [p[0] for p in RIB]))
            s.hull([(q * a, y + d, z) for a, z in ((x + 0.9, 18), (x * 0.62, 21), (0.7, 22.8 - 0.2 * j)) for d in (0, 1.6)] + [(q * a, y + d, z - 0.4) for a, z in ((x + 0.5, 18), (x * 0.56, 20.8), (0.5, 22.6 - 0.2 * j)) for d in (0, 1.6)], tone(mix(TAR, WOOD, 0.25), 0.1))
    s.add(upright(Shape(), (-14.6, 14.6), 0.1, lambda x: 1.2 + float(np.interp(abs(x), [p[0] for p in RIB[:1:-1]], [p[1] for p in RIB[:1:-1]])) if abs(x) > 0.2 else 35.4, mix(TAR, WOOD, 0.2), 1.6), (0, 0, -18.4), 180)
    s.add(upright(Shape(), (-14.6, 14.6), 0.1, lambda x: 1.2 + float(np.interp(abs(x), [p[0] for p in RIB[:1:-1]], [p[1] for p in RIB[:1:-1]])) if abs(x) > 0.2 else 35.4, mix(TAR, WOOD, 0.1), 1.8), (0, 0, -18.5), 0)
    return s


def lantern_hung():
    """A lantern on a long chain, for rooms whose ceiling has none. y = 0 is the foot of its flame."""
    return hang(Shape(), 0, 0, 6.5, 0)


# ---------------------------------------------------------------- the set
ROOFS = dict(GABLE=roof_gable, STREET=roof_street, COPPER=roof_copper, HULL=roof_hull, TOWER=roof_tower, PENT=roof_pent)
SHOPS = {  # the floor above it, its roof, and what stands inside: (mesh, x, z, yaw, goods); then goods on the counter, and what its sign shows
    "Weapons": (None, "HULL", [("RACK", -6.2, -9.7, 0, "SWORD"), ("RACK", 6.2, -9.7, 0, "SWORD"), ("PEDESTAL", -9.4, -1, 0, "SHIELD"), ("PEDESTAL", 9.4, -1, 0, "SHIELD")], None, "SWORD", 0.8),
    "Armour": ("C", "PENT", [("RACK", 0, -9.7, 0, "SHIELD"), ("PEDESTAL", -9.4, -7, 20, "SHIELD"), ("PEDESTAL", 9.4, -7, -20, "SHIELD"), ("PEDESTAL", -9.4, 0, 20, "ROBE"), ("PEDESTAL", 9.4, 0, -20, "ROBE")], None, "SHIELD", 1.25),
    "Potions": (None, "COPPER", [("SHELF", -8.1, -9.7, 0, "FLASK"), ("SHELF", 0, -9.7, 0, "FLASK"), ("PEDESTAL", 9.2, -6, 0, "FLOAT")], "FLASK", "FLASK", 2.2),
    "Food": (None, "GABLE", [("BIN", -9.4, -6.6, 35, "FISH"), ("BIN", 9.4, -6.6, -35, "FISH"), ("BIN", -9.8, 0, 35, "FISH"), ("BIN", 9.8, 0, -35, "FISH"), ("SHELF", 0, -9.7, 0, "FLASK")], "FISH", "FISH", 2.1),
    "Maps": ("C", "COPPER", [("SHELF", -8.1, -9.7, 0, "SCROLL"), ("SHELF", 8.1, -9.7, 0, "SCROLL"), ("PEDESTAL", 0, -7.6, 0, "SCROLL")], "SCROLL", "SCROLL", 2.3),
    "Trinkets": (None, "TOWER", [("SHELF", 0, -9.7, 0, "FLOAT"), ("PEDESTAL", -9.4, -7, 0, "FLOAT"), ("PEDESTAL", 9.4, -7, 0, "FLOAT"), ("PEDESTAL", -9.4, 0, 0, "FLOAT"), ("PEDESTAL", 9.4, 0, 0, "FLOAT")], None, "FLOAT", 2.3),
    "General goods": ("C", "GABLE", [("SHELF", -8.1, -9.7, 0, "FLOAT"), ("SHELF", 8.1, -9.7, 0, "FLASK"), ("BIN", -9.8, 0, 35, "SCROLL"), ("BIN", 9.8, 0, -35, "FISH"), ("CRATES", 0, -5.6, 180, None)], None, "FLASK", 2.2),
    "Clothes": (None, "PENT", [("RACK", -6.2, -9.7, 0, "ROBE"), ("RACK", 6.2, -9.7, 0, "ROBE"), ("PEDESTAL", -9.4, -1, 15, "ROBE"), ("PEDESTAL", 9.4, -1, -15, "ROBE")], None, "ROBE", 1.0),
}
TALL = dict(SWORD=6.9, SHIELD=4.3, FLASK=2.2, FISH=1.05, SCROLL=2.1, ROBE=5.3, FLOAT=1.9)  # to centre a sign


def meshes(kit):
    round_ = dict(smooth=42)
    for name, make in dict(BASE=base, BACK=back, SIDE=side, LINTEL=lintel, FRONT=beside_door, DOOR=door, OVER_DOOR=over_door).items():
        kit.mesh(f"TH_{name}", make())
    for kind in ("granite", "lime", "tarred"):
        kit.mesh(f"TH_LOW_{kind.upper()}", low(kind))
    kit.mesh("TH_LOW_GLOW", low_glow(), solid=False)
    for kind in "ABC":
        kit.mesh(f"TH_UP_{kind}", upper(kind))
    for kind in "AB":
        kit.mesh(f"TH_UP_{kind}_GLOW", up_glow(kind), solid=False)
    kit.mesh("TH_SEA", sea_slab(), solid=False, effect="Water", smooth=50)
    for name, make in ROOFS.items():
        kit.mesh(f"TH_ROOF_{name}", make(), solid=False)
    for name, make in dict(STEPS=steps, FLIGHT=flight, COUNTER=counter, SHELF=shelf, RACK=rack, BIN=bin_, SMITH=smith, CARPENTER=carpenter, CRATES=crates, STALLS=stalls, SILO=silo, TABLE=table, ROOM=room, GUARD_TOP=guard_top, SHRINE_BASE=shrine_base, SHRINE_RIB=shrine_rib).items():
        kit.mesh(f"TH_{name}", make(), **(round_ if name in ("CRATES", "SILO", "GUARD_TOP", "SHRINE_BASE") else {}))
    kit.mesh("TH_PEDESTAL", pedestal(), **round_)
    for name, make in dict(AWNING=awning, SIGN=sign, SIGN_CRAFT=sign_craft, SHRINE_ROOF=shrine_roof, LANTERN=lantern_hung).items():
        kit.mesh(f"TH_{name}", make(), solid=False)
    for name, make in YARDS.items():
        kit.mesh(f"TH_YARD_{name}", make())
    kit.mesh("TH_WAVE", wave(), solid=False, effect="Water", smooth=60)
    for name, make in dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, FISH=good_fish, SCROLL=good_scroll, ROBE=good_robe, FLOAT=good_float).items():
        kit.mesh(f"TH_GOOD_{name}", make(), solid=False, **(round_ if name in ("FLASK", "FLOAT") else {}))
    kit.mesh("TH_LAMP_GLOW", lamp(), solid=False, effect="Lamp")
    kit.mesh("TH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")

    for name in ("BACK", "LINTEL"):  # what goes wherever its host goes
        kit.fit("TH_BASE", f"TH_{name}")
    for kind in ("GRANITE", "LIME", "TARRED"):
        kit.fit(f"TH_LOW_{kind}", "TH_LOW_GLOW")
    for kind in "AB":
        kit.fit(f"TH_UP_{kind}", f"TH_UP_{kind}_GLOW")
    kit.fit("TH_UP_C", "TH_SEA")
    kit.fit("TH_LANTERN", "TH_LAMP_GLOW")
    for y in range(3):
        for x in range(3):
            kit.show("TH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.45 - 2.45, 2.97 + 3 * y, 1.3), (2.2, 2.5, 2))
    for x in range(3):
        kit.show("TH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 4, 1.15), (3.6, 7.5, 1.2), kind="wall")
    kit.show("TH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 4, 3))
    for x in range(4):
        kit.show("TH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.72, 0.2), (2.8, 3, 2.4))
    for y in range(2):
        for x in range(2):
            kit.show("TH_BIN", f"BIN_{y + 1}_{x + 1}", (x * 2.4 - 1.2, 2.05 + 1.05 * y, 0.75 - 1.45 * y), (2.3, 2, 1.8))


class Lot:
    """One place of the plan. put() takes points in the lot's own axes: x along the front, z towards the street, y over the floor."""

    def __init__(self, kit, row, n):
        self.kit, self.n, self.__dict__["row"] = kit, n, row
        self.k, self.shift, self.y = SIZES[row["kind"]], (0.0, 0.0), 0.0
        self.y = self.floor()
        self.shift = seat(row)

    def world(self, x, z):
        p = turn((x + self.shift[0], 0, z + self.shift[1]), self.row["yaw"])
        return self.row["at"][0] + p[0], self.row["at"][1] + p[2]

    def land(self, x, z):
        return ground(*self.world(x, z))

    def floor(self):
        w, d = self.row["wide"] / 2, self.row["deep"] / 2
        return max(self.land(x, z) for x in np.linspace(-w, w, 11) for z in np.linspace(-d, d + 1.5, 11)) + 0.3

    def put(self, mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        at = self.world(x, z)
        return self.kit.place(f"TH_{mesh}", *at, self.row["yaw"] + yaw, y=self.y + up, scale=round(scale, 4))

    def look(self, name, eye, to):
        pts = []
        for x, up, z in (eye, to):
            a, b = self.world(x, z)
            pts.append((a, self.y + up, b))
        self.kit.view(name, *pts)

    def stock(self, good, slots=None):
        """Set stand-ins out on the fitting placed last. The game later puts real items in the same slots."""
        kit = self.kit
        mesh = f"TH_GOOD_{good}"
        host = next(i for i in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[i]["mesh"]])
        p = kit.placements[host]
        kit.meshes[mesh]["stand_in"] = True
        for slot, spec in kit.meshes[p["mesh"]]["slots"].items():
            if slots and slot not in slots:
                continue
            q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
            grow = 1.4 if p["mesh"] == "TH_PEDESTAL" and good in ("SCROLL", "FLASK", "FISH", "FLOAT") else 1
            grow = {"SHIELD": 0.7, "ROBE": 0.78}.get(good, 1) if p["mesh"] == "TH_RACK" else grow  # three hang side by side
            kit.place(mesh, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=round(p["scale"] * grow, 4))
            kit.placements[-1].update(of=host, slot=slot)

    # ------------------------------------------------ what all buildings share
    def way_down(self):
        """Steps from a door, straight out: as many as the ground asks for show, the rest lie in it."""
        self.put("FLIGHT", 0, -0.05, LIP * self.k, -90)
        self.steps = next((i + 1 for i in range(STEPS_LONG) if self.land(0, LIP * self.k + RUN * (i + 0.5)) >= self.y - RISE * (i + 1) - 0.25), 99)

    def yard(self, kind, x=0.0, z=None):
        """What lies behind a house, or beside a building that is narrower than its lot, on a terrace of its own."""
        z = (ZB - 0.4) * self.k if z is None else z
        half, deep = YARD_SIZE if kind in "ABCDE" else (SIDE_WIDE[kind] / 2, SIDE_LONG)
        spots = [(x + u * half, z - v * deep) for u in (-0.9, -0.4, 0, 0.4, 0.9) for v in (0.05, 0.35, 0.65, 0.92)]
        if self.shift[0] == 0 and any(off_way(*self.world(*q)) < 1.5 for q in spots):
            return False  # a street runs there
        if sum(build_land.paving(*self.world(*q)) > 0.5 for q in spots) > 3:
            return False  # a lane does
        self.put(f"YARD_{kind}", x, max(0, max(self.land(*q) for q in spots) + 0.95 - self.y), z)
        return True

    def shell(self):
        self.put("BASE", scale=self.k)
        for x in (-1, 1):
            self.put("SIDE", x * 12.9 * self.k, 0, MID * self.k, 0 if x > 0 else 180, scale=self.k)

    def front(self):
        for x in (-1, 1):
            self.put("FRONT", x * SIDE_X * self.k, scale=self.k)
        self.put("OVER_DOOR", scale=self.k)
        for x in (-1, 1):
            self.put("DOOR", x * 5.2 * self.k, 0, 8.6 * self.k, 90 - 5 * x, scale=self.k)

    def top(self, up, roof):
        """Upper floor and roof, and the flame of the lantern that hangs from a boarded ceiling."""
        y, r = T, SMALL if up == "C" else 1
        if up:
            self.put(f"UP_{up}", 0, y * self.k, scale=self.k)
            y += UPS[up]
        self.put(roof, 0, y * self.k, scale=self.k * r)
        self.peak, self.boarded = y * self.k, up in (None, "C")

    def light(self):
        if self.boarded:
            self.put("LAMP_GLOW", 0, (T - 4.1) * self.k, self.k, scale=self.k)
        else:
            self.put("LANTERN", 0, (T - 6.6) * self.k, self.k, scale=self.k)


def shop(lot):
    up, roof, fittings, on_top, figure, size = SHOPS[lot.row["name"]]
    k = lot.k
    lot.shell()
    lot.put("STEPS", 0, 0, LIP * k)
    lot.top(up, f"ROOF_{roof}")
    lot.light()
    lot.put("AWNING", 0, 0, ZF * k, scale=k)
    lot.put("SIGN", 0, 18.0 * k, 13.0 * k, scale=k)
    lot.put(f"GOOD_{figure}", 0, (21.3 - TALL[figure] * size / 2) * k, 13.55 * k, scale=size * k)
    lot.put("COUNTER", 0, 0, 7.2 * k, scale=k)
    if on_top:
        lot.stock(on_top, ("COUNTER_1", "COUNTER_4"))
    for mesh, x, z, yaw, goods in fittings:
        lot.put(mesh, x * k, 0, z * k, yaw, scale=k * (0.8 if mesh == "CRATES" else 1))
        if goods:
            lot.stock(goods)


def craft(lot):
    k, name = lot.k, lot.row["name"]
    lot.shell()
    lot.put("STEPS", 0, 0, LIP * k)
    lot.put(name.upper(), scale=k)
    lot.put("SIGN_CRAFT", 0, 18.0 * k, 13.0 * k, scale=k)
    if name == "Smith":
        lot.put("FIRE_GLOW", -7.6 * k, 3.6 * k, -5.4 * k, scale=k)
    lot.yard(name.upper(), *beside(lot))
    lot.top(None, "ROOF_PENT" if name == "Smith" else "ROOF_HULL")
    lot.light()


def store(lot):
    k, name = lot.k, lot.row["name"]
    lot.shell()
    lot.put("STEPS", 0, 0, LIP * k)
    if name in ("Stables", "Granary"):
        lot.put({"Stables": "STALLS", "Granary": "SILO"}[name], scale=k)
    else:
        for x, z, yaw in ((-6.6, -5, 8), (6.4, -5, 186), (-7.6, 3, 100)):
            lot.put("CRATES", x * k, 0, z * k, yaw, scale=1.05)
    lot.yard({"Stables": "STABLES", "Granary": "GRANARY"}.get(name, "STORE"), *beside(lot))
    lot.top(None, {"Stables": "ROOF_STREET", "Granary": "ROOF_COPPER"}.get(name, ("ROOF_GABLE", "ROOF_PENT")[lot.n % 2]))
    lot.light()


def inn(lot):
    k, name = lot.k, lot.row["name"]
    lot.shell()
    lot.put("STEPS", 0, 0, LIP * k)
    if name == "Inn":  # quiet: a closed front, berths at the back, a desk
        lot.front()
        lot.top("B", "ROOF_GABLE")
        lot.put("ROOM", scale=k)
        lot.put("COUNTER", -9.8, 0, 3.2, 90, scale=0.8)
    else:  # loud: open to the street, tables, a long bar and casks. The wave that should have taken it still hangs over the roof
        lot.top(None, "ROOF_PENT")
        lot.put("WAVE", 0, T * k, scale=k)
        for x, z in ((-8.4, 4.2), (8.2, 5.2)):
            lot.put("TABLE", x, 0, z, x * 2, scale=0.8)
        lot.put("COUNTER", 0, 0, -4.6, scale=0.95)
        lot.stock("FLASK")
        for x in (-8.6, 0, 8.6):
            lot.put("SHELF", x, 0, -9.7, scale=0.95)
            lot.stock("FLASK", ("SHELF_1_1", "SHELF_1_3", "SHELF_2_2", "SHELF_3_1"))
    lot.yard("INN" if name == "Inn" else "TAVERN", *beside(lot))
    lot.light()


def guard(lot):
    lot.shell()
    lot.front()
    lot.way_down()
    if lot.row["name"] == "Barracks":
        lot.top(None, "GUARD_TOP")
        lot.put("ROOM", scale=lot.k)
    else:
        lot.top("B", "GUARD_TOP")
        lot.put("TABLE", 5, 0, -2, 20, scale=0.8)
        lot.put("RACK", -5.6, 0, -9.7 * lot.k, scale=0.85)
        lot.stock("SWORD")
        lot.put("RACK", 5.6, 0, -9.7 * lot.k, scale=0.85)
        lot.stock("SHIELD")
    lot.put("LAMP_GLOW", 0, lot.peak + 14 * lot.k, -2.2 * lot.k, scale=2.0 * lot.k)
    lot.light()


def shrine(lot):
    """The hull of the first ship that was lost, set over the place where the sea was first stopped. That wave is behind the basin."""
    lot.put("SHRINE_BASE")
    lot.put("STEPS", 0, 0, SHRINE[1] - 0.1)
    for z in (-14.6, -5.2, 4.2, 13.6):
        for yaw in (0, 180):
            lot.put("SHRINE_RIB", 0, 0, z, yaw)
    lot.put("SHRINE_ROOF")
    lot.put("WAVE", 0, 0.6, -10.2, scale=0.56)
    for x in (-1, 1):
        lot.put("LANTERN", x * 8, 13, 6, scale=1.4)


def home(lot, enter):
    """Which floor, wall and roof a home gets depends on its place in the row, so that neighbours differ in all three."""
    n = lot.n
    lot.way_down()
    if enter:
        lot.shell()
        lot.front()
        lot.put("ROOM", scale=lot.k)
    else:
        lot.put(f"LOW_{('GRANITE', 'TARRED', 'LIME')[n % 3]}", scale=lot.k)
    lot.top(("C", None, "A", None, "B", None, "A")[n % 7], f"ROOF_{list(ROOFS)[n * 5 % 6]}")
    if enter:
        lot.light()


def main():
    kit = Set("city_tideharbor_houses")
    meshes(kit)
    table = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))["lots"]
    lots, count = [], {}
    for r in table:
        n = count[r["kind"]] = count.get(r["kind"], -1) + 1
        lots.append(Lot(kit, r, n))
    homes = [t for t in lots if t.row["kind"] == "home"]
    enter = sorted(homes, key=lambda t: t.y - t.row["door"])[:round(len(homes) / 6)]  # those with the shortest way up
    for lot in lots:
        kind = lot.row["kind"]
        first = len(kit.placements)
        if kind == "home":
            home(lot, lot in enter)
        else:
            dict(shop=shop, craft=craft, store=store, inn=inn, guard=guard, faith=shrine)[kind](lot)
        if kind in ("home", "shop", "guard"):
            count["yard"] = count.get("yard", 0) + 1
            if kind != "shop" or lot.n in (0, 1, 4, 5):
                lot.yard("ABCDE"[(count["yard"] * 3 + (kind == "shop")) % 5])
        used = sum(kit.meshes[p["mesh"]]["triangles"] for p in kit.placements[first:])
        print("LOT", kind, lot.row["name"], [round(v) for v in lot.row["at"]], "floor", round(lot.y, 1), getattr(lot, "steps", ""), "enter" if lot in enter else "", used, flush=True)
    views(kit, lots, homes, enter)
    print("BIG", sorted(((m["triangles"], k) for k, m in kit.meshes.items()), reverse=True), flush=True)
    kit.free(*kit.meshes)  # floors are set from the ground under each lot, with footings that go below it
    kit.finish()


def views(kit, lots, homes, enter):
    by = {}
    for t in lots:
        by.setdefault(t.row["name"], t)
    for name in ("Weapons", "Potions", "Food", "Maps", "Trinkets", "Clothes", "Armour", "General goods"):
        by[name].look(f"shop_{name.lower().split()[0]}", (5, 5, 34), (0, 12, 0))
    by["Food"].look("over_counter", (2, 5.6, 13), (-1.5, 5, -8))
    for name in ("Smith", "Carpenter", "Stables", "Granary", "Storehouse"):
        by[name].look(name.lower(), (-5, 5, 34), (0, 11, 0))
    by["Inn"].look("inn", (-14, 5, 46), (0, 24, 0))
    by["Inn"].look("inn_room", (3, 6, 11), (-3, 5, -14))
    by["Tavern"].look("tavern", (14, 5, 50), (0, 26, 0))
    by["Tavern"].look("tavern_room", (4, 6, 17), (-2, 6, -14))
    by["Shrine"].look("shrine", (-24, 6, 37), (0, 19, 0))
    by["Shrine"].look("shrine_in", (3, 6, 17), (0, 9, -14))
    by["Guard house"].look("guard", (-14, 4, 40), (0, 20, 0))
    by["Barracks"].look("barracks", (14, 4, 40), (0, 16, 0))
    enter[0].look("home_room", (1, 6, 8.5), (-3, 4, -9))
    for k in range(0, len(homes), 5):
        homes[k].look(f"row_{k}", (-26, 10, 44), (24, 12, 0))
    steep = max(homes, key=lambda t: t.y - t.row["door"])
    steep.look("steep", (-22, -4, 36), (2, 4, 6))
    steep.look("behind", (30, 14, -44), (-10, 12, 0))
    c = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))["centre"][0]
    y = ground(*c)
    kit.view("street", (c[0] + 4, y + 7, c[1] + 40), (c[0] + 8, y + 16, c[1] - 90))
    kit.view("air_sea", (c[0] + 40, y + 170, c[1] - 420), (c[0] - 10, y - 20, c[1] - 80))
    kit.view("air_west", (c[0] - 330, y + 120, c[1] + 40), (c[0] - 120, y - 10, c[1] - 40))


if __name__ == "__main__":
    main()
