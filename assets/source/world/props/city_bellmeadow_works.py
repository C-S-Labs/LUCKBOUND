"""Bellmeadow's common ground: the bell tower, the paved court at the middle, two cisterns, resonators on their frames, lamps, field walls.
The houses are city_bellmeadow_houses.py.

A hill town under old bronze. The upper half of its tower came apart long ago and never fell: the sound of the great bell, which has no
clapper and no ringer, holds every stone where it broke off. The same is done by hand elsewhere: a dark bell hung low on an oak frame, and
under it a slab of stone, or of turf, that hangs in the air and does not move. Lines of light, thin as wire, show where the sound is.

Positions come from continent/bellmeadow.json. Models face +Z; y = 0 is the ground a piece stands on, or the point it hangs from. In parts of
a circle an angle of 0 is +Z and 90 is +X, as a yaw turns.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from build_land import paving  # noqa: E402
from palettes import TOWNS, WARM
from cover_tools import blob, tuft
from sculpt_tools import curve, mix, stone, tube
from town_wayhaven import lathe, shade

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
C = TOWNS["bellmeadow"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (C[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
WALLS, (GREEN_LEAD, LEAD, _, SLATE), (OXBLOOD, RUST) = C["WALLS"], C["ROOFS"], C["ACCENT"]
BRONZE, VERDIGRIS, IRON = mix(METAL, 0x2A2A24, 0.5), mix(GREEN_LEAD, 0x7FA08E, 0.35), 0x303031
MOSS, GRASS, GRASS2, HEATHER, SOIL, WATER = 0x4C6148, 0x5A9474, 0x7C9A66, 0x75657F, 0x4A3F33, 0x2F4A50
COURT = 31.0  # the flat middle
LANDING, TREAD, DROP = 9.0, 2.4, 1.1  # the ring round it for seats and frames, then each step down
HALL = 13.0  # half the width the tower was drawn for
RISE = 19.4  # the terrace over the tower's room
FRONT, SHOP_FRONT, SIDE = 14, 26, 4  # what stays clear before a door, before a counter and beside a house
rng = np.random.default_rng(27)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def on(a, r, y=0.0):
    t = math.radians(a)
    return (math.sin(t) * r, y, math.cos(t) * r)


def aged(y=9.0):
    """One stone's colour: near the ground they are dark and green."""
    base = (WALLS[0], STONE, WALLS[1], WALLS[3], WALLS[2], STONE, WALLS[3])[rng.integers(7)]
    return mix(tone(mix(base, STONE, 0.45), 0.06), MOSS, max(0.0, 0.5 - 0.12 * y) * rng.uniform(0.4, 1.1))


# ---------------------------------------------------------------- small builders
def sector(s, a, r, y, color, lean=(0, 0)):
    """A block of a ring: from angle to angle, inner to outer, low to high. lean moves its top out."""
    return s.hull([on(t, q + (lean[i] if k else 0), h) for t in a for i, q in enumerate(r) for k, h in enumerate(y)], color)


def ashlar(s, a, r, y, color, c=0.22, both=False, lean=0.0):
    """A worn block in a curved wall: its outer edges are rounded off, and its inner ones too if both sides are seen."""
    e, pts = math.degrees(c / r[1]), []
    for q, edge in ((r[0] + (c if both else 0), 0), (r[1] - c, 0), (r[1], 1)) + (((r[0], 1),) if both else ()):
        for t, side in zip(a, (1, -1)):
            for k, h in enumerate(y):
                pts.append(on(t + side * e * edge, q + lean * k, h + (c * edge if k == 0 else -c * edge)))
    return s.hull(pts, color)


def flag(s, a, r, y, color, c=0.2):
    """A paving stone of a ring, its upper edges worn round."""
    e = math.degrees(c / max(r[0], 2))
    pts = [on(t, q, h) for t in a for q in r for h in (y[0], y[1] - c)]
    return s.hull(pts + [on(t + side * e, q + d * c, y[1]) for t, side in zip(a, (1, -1)) for q, d in zip(r, (1, -1))], color)


def timber(s, a, b, wide, deep, color=WOOD, bow=0.0, seed=0):
    """A squared oak beam with its edges cut, never quite straight."""
    a, b = np.array(a, float), np.array(b, float)
    r = np.random.default_rng(seed + int(np.abs(a).sum() * 7))
    u = (b - a) / np.linalg.norm(b - a)
    side = np.cross(u, (0, 1, 0) if abs(u[1]) < 0.9 else (0, 0, 1))
    side /= np.linalg.norm(side)
    up, pts, c = np.cross(side, u), [], 0.22 * min(wide, deep)
    stops = (0, 0.5, 1) if bow or np.linalg.norm(b - a) > 6 else (0, 1)
    for t in stops:
        m, k = a + (b - a) * t + up * bow * (1 - (2 * t - 1) ** 2), 1 - 0.05 * t * r.uniform(0, 2)
        w, d = wide / 2 * k, deep / 2 * k
        pts += [m + side * x + up * y for x, y in ((-w + c, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c), (-w, -d + c))]
    n = len(stops)
    faces = [(j * 8 + k, j * 8 + (k + 1) % 8, j * 8 + 8 + (k + 1) % 8, j * 8 + 8 + k) for j in range(n - 1) for k in range(8)]
    faces += [tuple(range(7, -1, -1)), tuple((n - 1) * 8 + k for k in range(8))]
    if np.dot(np.cross(np.array(pts[1]) - pts[0], np.array(pts[8]) - pts[0]), np.array(pts[0]) - a) < 0:
        faces = [f[::-1] for f in faces]
    shades = [shade(color, r.uniform(0.86, 1.1) * (0.9 if k in (0, 1, 2) else 1.0)) for k in range(8)]
    return s.poly(pts, faces, shades * (n - 1) + [shade(color, 1.2)] * 2)


def strap(s, a, b, at, wide, deep, long=0.5, color=IRON):
    """An iron band round a beam from a to b, at a share of its length, with a rivet on each face."""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    m = a + (b - a) * at
    return timber(s, m - u * long / 2, m + u * long / 2, wide + 0.2, deep + 0.2, color)


def chain(s, a, b, size=0.32):
    """Links from a to b, every other one turned."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, round(np.linalg.norm(b - a) / size / 1.5))
    for k in range(n):
        p, q = a + (b - a) * (k - 0.1) / n, a + (b - a) * (k + 1.1) / n
        timber(s, p, q, size * (1.0 if k % 2 else 0.4), size * (0.4 if k % 2 else 1.0), IRON)
    return s


def tilt(shape, at=(0, 0, 0), yaw=0, pitch=0, roll=0):
    shape.verts = [tuple(p) for p in Shape._set(shape.verts, at, yaw, pitch, roll)]
    return shape


def by_slope(s, start, top, side, under):
    """Colours what was added since `start` by which way each face looks."""
    for i in range(start, len(s.faces)):
        a, b, c = (np.array(s.verts[j]) for j in s.faces[i][:3])
        n = np.cross(b - a, c - a)
        up = n[1] / max(np.linalg.norm(n), 1e-9)
        s.colors[i] = tone(top if up > 0.6 else side if up > -0.35 else under, 0.06)
    return s


def held(r, thick, seed, top=STONE, sides=11, long=1.0):
    """A slab that was torn out of its bed: flat above, broken below. Its top is y = 0."""
    s, pick = Shape(), np.random.default_rng(seed)
    a = np.arange(sides) * 2 * math.pi / sides + pick.uniform(-0.2, 0.2, sides)
    rim = np.column_stack([np.cos(a) * long, np.sin(a)]) * r * pick.uniform(0.84, 1.05, (sides, 1))
    pts = [(x * k, y, z * k) for k, y in ((0.95, 0), (1, -0.25), (0.97, -0.45 * thick)) for x, z in rim]
    pts += [(x * k, -thick * pick.uniform(0.65, 1.0), z * k) for x, z in rim[::2] for k in (0.72,)]
    pts += [(pick.uniform(-0.3, 0.3) * r, -thick * pick.uniform(1.05, 1.35), pick.uniform(-0.3, 0.3) * r) for _ in range(3)]
    s.hull(pts, top)
    return by_slope(s, 0, top, WALLS[3], shade(FOOT, 1.25))


def resonator(r, h, n=20, seed=1, runes=True):
    """An old bell with nothing inside it, hanging from the origin. Green where the rain runs, brown where it does not."""
    s, pick = Shape(), np.random.default_rng(seed)
    out = [(0.02, 0.0), (0.3, 0.0), (0.44, -0.03), (0.53, -0.09), (0.575, -0.17), (0.61, -0.18), (0.61, -0.215), (0.592, -0.225), (0.6, -0.33), (0.612, -0.36), (0.64, -0.5), (0.68, -0.62),
           (0.735, -0.63), (0.74, -0.67), (0.712, -0.685), (0.78, -0.79), (0.88, -0.89), (0.985, -0.945), (1.0, -0.99), (0.95, -1.0)]
    if n < 13:
        out = [out[i] for i in (0, 2, 4, 6, 9, 13, 15, 17, 19)]
    ins = [(0.84, -0.94), (0.68, -0.68), (0.56, -0.3), (0.3, -0.12), (0.02, -0.1)] if n > 12 else [(0.72, -0.75), (0.02, -0.2)]
    form = (out + ins)[::-1]
    streak, worn = pick.uniform(0, 1, n) ** 1.6, pick.uniform(-0.12, 0.12, (len(form), n))

    def paint(i, k):
        if i < len(ins):
            return shade(BRONZE, 0.42 + 0.1 * i + 0.05 * (k % 2))
        y = -form[i][1]
        return mix(BRONZE, VERDIGRIS, 0.12 + 0.62 * streak[k] * min(1, 0.35 + y) + 0.4 * (y > 0.93) + 0.35 * (y < 0.1) + worn[i, k])
    lathe(s, (0, 0, 0), [(a * r, b * h) for a, b in form], paint, n)
    if runes:
        count = n + 6
        for k in range(count):  # letters nobody reads now
            tall = h * (0.045, 0.03, 0.045, 0.038)[pick.integers(4)]
            a = 360 * (k + 0.5) / count
            s.box(on(a, r * 0.6, -0.275 * h + (h * 0.008 if tall < h * 0.04 else 0)), (r * 0.07 * pick.uniform(0.6, 1.4), tall * 1.5, r * 0.09), shade(BRONZE, 0.7), yaw=a)
    for a in (0, 90):  # crown loops
        o = np.array(on(a, 1))
        tube_ = tube([o * r * e + (0, h * q, 0) for e, q in ((-0.26, -0.02), (-0.27, 0.06), (-0.12, 0.12), (0.12, 0.12), (0.27, 0.06), (0.26, -0.02))], r * 0.055, shade(BRONZE, 0.85), 6)
        s.add(tube_)
    return s


def wire(r, high=0.0, thick=0.09, waves=5, sides=48):
    """Sound, seen: a ring as thin as wire."""
    s, path = Shape(), []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        path.append((a, r + high * 0.4 * math.sin(a * waves * 2 + 1), high * math.sin(a * waves)))
    pts, faces = [], []
    for k, (a, q, y) in enumerate(path):
        pts += [(math.sin(a) * (q + e), y + h, math.cos(a) * (q + e)) for e, h in ((thick, 0), (0, thick), (-thick, 0), (0, -thick))]
        b = (k + 1) % sides
        faces += [(k * 4 + (j + 1) % 4, k * 4 + j, b * 4 + j, b * 4 + (j + 1) % 4) for j in range(4)]
    return s.poly(pts, faces, LIGHT)


def grass(s, at, high=1.5, wide=1.4, count=9, seed=0, bloom=False):
    """A tuft, and now and then heather in it."""
    tuft(s, at, high, wide, count, (GRASS, GRASS2, MOSS, GRASS), seed, 0.42)
    if bloom:
        r = np.random.default_rng(seed)
        for _ in range(7):
            a, d, y = r.uniform(0, 6.3), wide * r.uniform(0.1, 0.7), high * r.uniform(0.55, 0.95)
            p, w = np.array(at) + (math.cos(a) * d, y, math.sin(a) * d), 0.13
            s.hull([p + q for q in ((-w, 0, -w), (w, 0, -w), (0, 0, w), (0, 0.55, 0))], mix(HEATHER, PALE, r.uniform(0, 0.3)))
    return s


# ---------------------------------------------------------------- the bell tower
def batter(y):
    """How far out the tower's wall stands at a height."""
    return float(np.interp(y, (-1, 0, 3, 17.2, 60), (15.9, 15.6, 14.9, 13.9, 12.8)))


INNER = 12.2


def hall_floor():
    s = Shape()
    lathe(s, (0, 0, 0), [(15.8, -9), (16.3, -0.6), (16.2, -0.1), (15.2, 0.1), (12.7, 0.1)], lambda i, k: (tone(FOOT), aged(0), aged(1), STONE)[min(i, 3)], 32)
    for n, (a, b) in enumerate(((0.0, 3.6), (3.6, 7.4), (7.4, 10.4), (10.4, 13))):
        count = (1, 9, 14, 19)[n]
        if n == 0:
            s.cylinder((0, -0.3, 0), 3.5, 0.55, shade(STONE, 0.86), 16, 3.3)  # worn hollow by whoever stands under the rope
            continue
        cuts = np.linspace(0, 360, count + 1) + np.array([0, *rng.uniform(-4, 4, count - 1), 0])
        for p, q in zip(cuts, cuts[1:]):
            flag(s, (p + 0.3, q - 0.3), (a + 0.07, b - 0.07), (-0.4, 0.35 + rng.uniform(-0.03, 0.03)), tone((WALLS[3], STONE, WALLS[0])[rng.integers(3)], 0.07), 0.12)
    for a in range(-15, 16, 10):  # the sill, hollowed in the middle
        flag(s, (a - 4.8, a + 4.8), (13.05, 15.5), (-0.4, 0.36 - 0.06 * (abs(a) < 6)), tone(STONE), 0.15)
    return s


def hall_wall():
    """An eighth of the room's wall round a deep slit."""
    s, half, y = Shape(), 22.5, (0.2, 5.4, 11.6, 17.2)
    for lo, hi in zip(y, y[1:]):
        for a, b in ((-half, -4.6), (-4.6, 4.6), (4.6, half)):
            if (a, lo) != (-4.6, 5.4):
                sector(s, (a, b), (INNER, batter(lo) - 0.4), (lo, hi), shade(WALLS[3], 0.92), (0, batter(hi) - batter(lo)))
    for q in ((12.9, 13.15),):  # bars
        for a in (-1.6, 1.6):
            sector(s, (a - 0.35, a + 0.35), q, (5.3, 11.7), IRON)
        sector(s, (-4.8, 4.8), q, (8.3, 8.65), IRON)
    row, tall = 0.25, (2.9, 2.6, 2.45, 2.4, 2.3, 2.2, 2.0)
    for i, up in enumerate(tall):
        cuts = np.linspace(-half, half, 5) + np.array([0, *(rng.uniform(-1.3, 1.3, 3) + (2.6 if i % 2 else -2.6)), 0])
        opening = row + up > 5.6 and row < 11.2
        if opening:
            cuts = np.array([-half, -13.5 + rng.uniform(-2, 2), -4.9, 4.9, 13.5 + rng.uniform(-2, 2), half])
        for a, b in zip(cuts, cuts[1:]):
            if opening and a == -4.9:
                continue
            q = batter(row) - 0.7
            ashlar(s, (a, b), (q, q + 0.7 + rng.uniform(0.02, 0.34)), (row, row + up), aged(row), 0.2, lean=batter(row + up) - batter(row))
        row += up
    ashlar(s, (-9.2, 9.2), (13.2, 15.15), (4.55, 5.5), tone(WALLS[0]), 0.2)
    ashlar(s, (-10.4, 10.4), (13.0, 15.0), (11.4, 13.4), tone(WALLS[0]), 0.25)
    row = 0.3
    for i in range(5):  # the same work inside, with less care
        cuts = np.linspace(-half, half, 4) + np.array([0, *(rng.uniform(-1, 1, 2) + (3 if i % 2 else -3)), 0])
        for a, b in zip(cuts, cuts[1:]):
            if not (i in (1, 2, 3) and a < 4.6 and b > -4.6):
                sector(s, (a + 0.35, b - 0.35), (INNER - rng.uniform(0.1, 0.24), INNER + 0.1), (row + 0.08, row + 3.28), tone(shade(WALLS[3], 0.95), 0.045))
        row += 3.36
    return s


def slit_light():
    s = Shape()
    s.hull([on(a, r, h) for a in (-4.7, 4.7) for h in (5.3, 11.7) for r in (12.55, 12.7)], WARM)
    return s


def buttress():
    """Leans against the wall at a joint; the origin is the tower's middle."""
    s, row = Shape(), -7.0
    for i, up in enumerate((5, 2.6, 2.6, 2.5, 2.4, 2.3, 2.2)):
        out = float(np.interp(row, (-7, 0, 4, 14), (17.2, 16.7, 16.2, 14.9)))
        half = float(np.interp(row, (-7, 0, 14), (7.4, 6.6, 5.2)))
        ashlar(s, (-half, half), (12.9, out + rng.uniform(-0.12, 0.12)), (row, row + up), aged(max(row, 0)), 0.3)
        row += up
    s.hull([on(a, r, h) for a in (-5.4, 5.4) for r, h in ((13.5, 12.5), (15.2, 12.5), (13.5, 15.6))], tone(LEAD))
    return s


def lintel():
    """One great stone over the doorway, and the wall above it."""
    s, half = Shape(), 22.5
    for side in (-1, 1):
        ashlar(s, sorted((side * half, side * 14.2)), (INNER - 0.2, 15.0), (12.08, 13.0), tone(WALLS[3]), 0.2)  # corbels
    s.hull([on(a, r, h) for a in (-half - 1.5, half + 1.5) for r in (INNER - 0.1, 14.9) for h in (12.45, 14.9)] + [on(0, r, h) for r in (INNER - 0.3, 15.2) for h in (12.4, 15.3)], WALLS[0])
    for a, b in ((-half, -9), (-9, 6), (6, half)):
        sector(s, (a, b), (INNER, 13.7), (14.5, 17.2), shade(WALLS[3], 0.92))
        ashlar(s, (a, b), (13.5, 14.35 + rng.uniform(0, 0.2)), (14.9, 17.2), aged(), 0.2)
    return s.cylinder((0, 13.8, 15.0), 0.95, 0.5, shade(BRONZE, 1.1), 16, 0.8, pitch=90).cylinder((0, 13.8, 15.3), 0.5, 0.4, VERDIGRIS, 16, 0.3, pitch=90)


def door():
    """One leaf of oak on iron, hinged at the origin, X from 0 outwards."""
    s, w = Shape(), 4.4
    for k in range(4):
        z = 0.22 + 0.05 * (k % 2)
        s.hull([(x, y, q) for q in (-z, z) for x in (k * w / 4 + 0.03, (k + 1) * w / 4 - 0.03) for y in (0.1, 12.0 + 0.05 * (k % 3))], shade(OXBLOOD, (0.76, 0.88, 0.7, 0.82)[k]))
    for y in (1.7, 6.2, 10.6):
        s.box((w * 0.44, y, 0), (w * 0.9, 0.55, 0.74), IRON)
        s.cylinder((0, y - 0.5, 0), 0.34, 1.0, IRON, 8)
        for x in (0.8, 1.9, 3.0):
            s.box((x, y, 0), (0.24, 0.24, 0.92), shade(IRON, 1.5))
    for z in (-1, 1):
        s.add(tilt(tube([on(a, 0.55) for a in range(0, 361, 45)], 0.1, shade(BRONZE, 1.2), 5), (w * 0.84, 5.2, z * 0.42), pitch=90))
    return s


def terrace():
    """Ceiling of the room and floor of the terrace, on seven oak beams."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.5, 17.6), (INNER + 0.1, 17.55), (INNER + 0.1, 17.0), (14.5, 17.0), (15.0, 17.5), (15.3, 18.6), (15.1, 18.85), (14.9, 19.1), (0.5, 19.1)],
          lambda i, k: (shade(WOOD, 0.62 + 0.12 * (k % 3)), STONE, WALLS[3], tone(STONE), aged(), aged(), STONE, STONE)[min(i, 7)], 32)
    for k in range(-3, 4):
        x = k * 3.5
        z = math.sqrt(INNER ** 2 - x * x) + 0.3
        timber(s, (x, 17.0, -z), (x, 17.0, z), 1.15, 1.0, shade(WOOD, 0.95), seed=k + 9)
        for e in (-1, 1):
            s.hull([(x + d, h, e * (z - q)) for d in (-0.45, 0.45) for h, q in ((16.1, 0), (16.1, 2.0), (14.6, 0), (14.9, 0.7))], STONE)
    for n, (a, b) in enumerate(((1.1, 4.6), (4.6, 8.3), (8.3, 11.8), (11.8, 15.0))):
        count = (5, 11, 17, 24)[n]
        cuts = np.linspace(0, 360, count + 1) + np.array([0, *rng.uniform(-3, 3, count - 1), 0])
        for p, q in zip(cuts, cuts[1:]):
            flag(s, (p + 0.25, q - 0.25), (a + 0.07, b - 0.07), (18.9, RISE + rng.uniform(-0.05, 0.03)), tone((STONE, WALLS[3], WALLS[0])[rng.integers(3)], 0.07), 0.13)
    lathe(s, (0, 0, 0), [(0.45, 16.6), (1.2, 16.6), (1.2, 19.55), (0.95, 19.75), (0.45, 19.75), (0.45, 16.6)], lambda i, k: BRONZE if i < 4 else shade(DEEP, 0.6), 14)
    return s


def lantern(s, x, y, z, size=1.0):
    """An iron cage round a light, hanging from y; the light itself is a mesh of its own."""
    w = 0.55 * size
    s.cylinder((x, y - 0.75 * size, z), 0.85 * size, 0.55 * size, IRON, 8, 0.15 * size)
    s.box((x, y - 2.35 * size, z), (1.35 * size, 0.2 * size, 1.35 * size), IRON)
    for a in (-1, 1):
        for b in (-1, 1):
            s.beam((x + a * w, y - 0.7 * size, z + b * w), (x + a * w, y - 2.3 * size, z + b * w), 0.13 * size, IRON)
    return s


def flame(x, y, z, size=1.0):
    return Shape().cylinder((x, y - 2.2 * size, z), 0.36 * size, 1.35 * size, WARM, 8, 0.26 * size)


HALL_LAMPS = ((-7, 4.5), (7, 4.5), (-7, -4.5), (7, -4.5))


def masonry(a, r, y, seed, broken=0.0, taper=(0.0, 0.0), high=2.4, lean=0.0):
    """A piece of round wall seen from both sides, its ends uneven. broken is how many blocks are gone from its edges."""
    s, pick = Shape(), np.random.default_rng(seed)
    rows = max(1, round((y[1] - y[0]) / high))
    for i in range(rows):
        t, lo, hi = (i + 0.5) / rows, y[0] + (y[1] - y[0]) * i / rows, y[0] + (y[1] - y[0]) * (i + 1) / rows
        lose = [taper[k] * t + pick.uniform(0, 1.0) * broken * 11 * (0.4 + t) for k in (0, 1)]
        p, q = a[0] + lose[0], a[1] - lose[1]
        n = max(1, round(math.radians(q - p) * r[1] / 3.1))
        cuts = np.linspace(p, q, n + 1)
        if n > 1:
            cuts[1:-1] += (0.24 if i % 2 else -0.24) * (q - p) / n + pick.uniform(-0.08, 0.08, n - 1) * (q - p) / n
        for b, c in zip(cuts, cuts[1:]):
            if i in (0, rows - 1) and pick.random() < broken:
                continue
            out = pick.uniform(-0.2, 0.16)
            ashlar(s, (b, c), (r[0] + pick.uniform(-0.12, 0.1), r[1] + out - lean * lo), (lo, hi), aged(lo - y[0] + 3), 0.22, True)
    return s


def stub(a, high, seed):
    """What is left of the tower's wall round the terrace."""
    return masonry(a, (12.7, 14.9), (RISE - 0.35, RISE + high), seed, 0.28, high=1.9)


def pier(seed, high):
    """One of the two sides that still stand. The bell's beam rests on them. The origin is the tower's middle, and the pier is on +Z."""
    s = masonry((-26, 26), (11.4, 15.1), (RISE - 0.35, high), seed, 0.42, (8, 8), 2.55, 0.0)
    s.add(masonry((-13, 13), (11.6, 14.7), (high, high + 2.4), seed + 1, 0.0))
    for h in (RISE + 11, RISE + 23):
        for k in range(-2, 3):  # iron cramps, put in when they still thought it would fall
            a = k * 7 + 1.5 * (-1) ** k
            s.box(on(a, 15.2, h), (0.35, 1.9, 0.3), IRON, yaw=a)
    return s


BEAM = 54.3


def bell_frame():
    """The two beams across the piers, and the irons the great bell hangs from."""
    s = Shape()
    for z in (-1.5, 1.5):
        a, b = (-16.2, BEAM, z), (16.4, BEAM, z)
        timber(s, a, b, 1.9, 2.8, WOOD, 0.35, 3)
        for t in (0.08, 0.36, 0.64, 0.92):
            strap(s, a, b, t, 1.95, 3.0, 0.8)
    for x in (-10.5, 10.5):  # what they rest on, wedged level
        s.box((x * 1.24, BEAM - 1.9, 0), (4.0, 0.9, 6.4), shade(WOOD, 0.8))
        for z in (-1.5, 1.5):
            s.hull([(x + d, h, z + e) for d in (-0.6, 0.6) for h, e in ((BEAM - 1.5, -1.3), (BEAM - 1.5, 1.3), (BEAM - 1.1, 1.3))], shade(WOOD, 1.2))
    timber(s, (-4.6, BEAM + 2.3, 0), (4.6, BEAM + 2.3, 0), 3.0, 1.9, shade(WOOD, 0.85), seed=2)  # the headstock
    for x in (-3.2, 0, 3.2):
        for z in (-1, 1):
            s.beam((x, BEAM + 3.2, z * 1.9), (x * 0.6, BEAM - 4.2, z * 1.0), 0.42, IRON, 6)
        s.box((x, BEAM + 3.35, 0), (0.7, 0.35, 4.6), IRON)
    s.box((0, BEAM - 4.2, 0), (5.2, 0.6, 2.8), IRON)
    return s


def hung_tower():
    """The top of the tower, as it came apart: pieces of wall, the ring beam and the roof, each a little off its place."""
    s = Shape()
    for k, (a, wide, y, high, out, pitch, roll) in enumerate(((8, 44, 58.2, 6.6, 1.0, -5, 4), (62, 38, 57.4, 7.2, 0.3, 3, -3), (128, 54, 58.4, 5.8, 0.9, -4, -5), (196, 40, 57.2, 7.0, 0.4, 4, 3),
                                                              (249, 34, 58.8, 5.8, 1.3, -6, -2), (305, 46, 57.2, 6.6, 0.2, 2, 4))):
        one = masonry((-wide / 2, wide / 2), (10.4, 13.2), (0, high), 60 + k, 0.34, high=1.95)
        one.verts = [(x, h, z - 11.8) for x, h, z in one.verts]
        s.add(tilt(one, on(a, 11.8 + out, y), a, pitch, roll))
    for k, (a, y, wide, high, pitch, roll) in enumerate(((20, 28, 24, 4.6, -8, 7), (158, 37, 26, 5.2, 6, -9), (205, 30, 20, 4.6, -5, 12), (338, 41, 22, 5, 7, -8), (14, 47.6, 20, 4.4, -4, -6))):
        one = masonry((-wide / 2, wide / 2), (12.2, 14.4), (0, high), 80 + k, 0.4, high=1.9)
        one.verts = [(x, h, z - 13.3) for x, h, z in one.verts]
        s.add(tilt(one, on(a, 14.2 + 0.6 * (k % 3), y), a, pitch, roll))
    pick = np.random.default_rng(5)
    for k in range(34):  # single stones, thick near the breaks
        a, y = pick.choice((62, 118, 240, 298)) + pick.normal(0, 12), pick.uniform(24, 58)
        w = pick.uniform(0.8, 1.9)
        s.box(on(a, pick.uniform(12.4, 16.6), y), (w * 1.5, w, w * 1.1), aged(), pick.uniform(0, 90), pick.uniform(-25, 25), pick.uniform(-25, 25), 0.88)
    return s


def hung_roof():
    """Lead over oak, with a hole on one side where its rafters show."""
    s, n = Shape(), 20
    rows = [(14.6, 0.0), (12.6, 1.15), (10.7, 2.5), (8.8, 4.1), (6.9, 6.0), (4.9, 8.2), (2.9, 10.3), (1.0, 12.0)]
    pick = np.random.default_rng(9)
    lathe(s, (0, 0, 0), [(0.05, 1.6), (12.2, -0.5), (12.4, 0.1), (0.05, 10.6)], lambda i, k: shade(WOOD, (0.55, 0.8, 0.5)[i]), n)
    for i, ((r0, y0), (r1, y1)) in enumerate(zip(rows, rows[1:])):
        count = max(6, n - 2 * i)
        for k in range(count):
            a = 360 * (k + 0.5 * (i % 2)) / count
            gone = 40 - 5 * i
            if i < 4 and abs((a - 330 + 180) % 360 - 180) < gone:
                continue
            w = 180 / count
            lift = pick.uniform(0, 0.12)
            c = mix(tone((LEAD, LEAD, SLATE, GREEN_LEAD)[pick.integers(4)], 0.08), VERDIGRIS, 0.35 * (pick.random() < 0.2))
            s.hull([on(a + e * w, r, y + d + lift) for e in (-1.02, 1.02) for r, y in ((r0 + 0.35, y0 - 0.2), (r1 - 0.2, y1)) for d in (0, 0.38)], c)
    for k in range(5):
        a = 303 + 13.5 * k
        timber(s, on(a, 14.2, 0.0), on(a, 5.6, 7.0), 0.6, 0.75, shade(WOOD, 0.9), seed=k)
    for k in range(10):  # feet of the rafters all round
        a = 36 * k + 6
        timber(s, on(a, 11.0, -0.3), on(a, 15.2, -0.7), 0.7, 0.8, shade(WOOD, 0.85), seed=k)
    s.beam((0, 11.6, 0), (0.1, 14.2, 0), 0.34, IRON, 6)
    return s


STEPS, TURN, START, STAIR_FOOT = 18, 6.15, 28.0, -0.2  # the ground dips a little where the stair begins


def stair(first, last):
    """Slabs that climb round the outside of the hall. Nothing carries them."""
    s, up, pick = Shape(), (RISE - STAIR_FOOT) / STEPS, np.random.default_rng(first)
    for k in range(first, last):
        a, y = START + TURN * k, STAIR_FOOT + up * (k + 1)
        out, start = 21.4 + pick.uniform(-0.3, 0.3), len(s.faces)
        c, e = 0.16, 0.6
        pts = [on(t, r, h) for t in (a, a + TURN - 0.1) for r in (16.45, out) for h in (y - 0.6, y - c)] + [on(t, r, y) for t in (a + e, a + TURN - 0.1 - e) for r in (16.6, out - 0.15)]
        pts += [on(a + TURN * pick.uniform(0.3, 0.7), r, y - pick.uniform(1.2, 2.0)) for r in (17.6, 20.0)]
        s.hull(pts, STONE)
        by_slope(s, start, (STONE, WALLS[3], WALLS[0])[k % 3], WALLS[3], shade(FOOT, 1.3))
        if k % 3 == 0:
            s.beam(on(a + TURN / 2, 20.9, y - 0.2), on(a + TURN / 2, 21.0, y + 3.4), 0.3, IRON, 6)
            if k + 3 < STEPS:  # a rope for the hand
                p, q = np.array(on(a + TURN / 2, 21.0, y + 3.2)), np.array(on(a + TURN * 3.5, 21.0, y + 3 * up + 3.2))
                mids = [p + (q - p) * t + np.array(on(a + TURN * 2, 0.9 * math.sin(math.pi * t), -0.7 * math.sin(math.pi * t))) for t in (0, 0.25, 0.5, 0.75, 1)]
                s.add(tube(mids, 0.12, 0x8A7A5C, 5))
    if last == STEPS:  # over the gap to the terrace
        a = START + TURN * (STEPS - 1)
        flag(s, (a - 3, a + TURN + 1), (15.0, 16.42), (RISE - 1.1, RISE - 0.03), tone(STONE), 0.1)
    return s


def held_disc():
    """The stone under the great bell, in five pieces that never drifted apart."""
    s = Shape()
    for k in range(5):
        a, start = 72 * k + 10, len(s.faces)
        y = (0, 0.5, -0.35, 0.2, 0.7)[k]
        pts = [on(t, r, y + h) for t in (a + 3, a + 36, a + 69) for r, h in ((1.0, 0), (7.4, 0), (7.7, -0.4), (7.4, -1.4), (1.2, -1.6))] + [on(a + 36, r, y - 2.6) for r in (3.4, 5.4)]
        s.hull(pts, STONE)
        by_slope(s, start, WALLS[0], STONE, shade(FOOT, 1.3))
    return s


def thread(high):
    """One line of light from a bell to the stone it holds."""
    s = Shape()
    for k, (x, z) in enumerate(((0, 0), (0.5, 0.3))):
        s.beam((x, 0, z), (x * 0.4, -high + 0.8 * k, z * 0.4), 0.11, LIGHT, 4)
    return s


def hall_seat():
    """An oak bench that follows the wall."""
    s = Shape()
    for a in (-13.5, 0, 13.5):
        flag(s, (a - 6.6, a + 6.6), (9.7, 11.7), (1.95, 2.45), tone(WOOD, 0.08), 0.12)
    for a in (-17, 0, 17):
        ashlar(s, (a - 2.4, a + 2.4), (10.0, 11.5), (0.3, 2.0), tone(STONE), 0.15)
    return s


def rack():
    """Hand bells wait here for the keeper: two oak shelves on stone brackets, facing +Z."""
    s = Shape()
    for y, w in ((3.6, 4.4), (6.9, 3.8)):
        timber(s, (-w / 2, y, 1.0), (w / 2, y, 1.0), 1.5, 0.35, WOOD, seed=int(y))
        for x in (-w * 0.34, w * 0.34):
            s.hull([(x + d, h, z) for d in (-0.2, 0.2) for h, z in ((y - 0.2, 0), (y - 0.2, 1.4), (y - 1.4, 0))], IRON)
    timber(s, (-2.0, 9.3, 0.3), (2.0, 9.3, 0.3), 0.4, 0.5, WOOD)
    for x in (-1.4, -0.4, 0.7, 1.5):
        s.beam((x, 9.2, 0.4), (x, 9.0, 0.95), 0.14, IRON, 4)
    return s


def hand_bell():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.02, 0.4), (0.4, 0.1), (0.5, 0.05), (0.46, 0.3), (0.34, 0.6), (0.24, 0.92), (0.02, 1.02)], lambda i, k: DEEP if i == 0 else mix(BRONZE, METAL, 0.4), 9)
    s.cylinder((0, 0.95, 0), 0.13, 0.75, WOOD, 6, 0.16)
    return s


def rope():
    """The bell rope, hanging from y = 0. It is worn where hands were, and nobody has pulled it for years; it moves all the same."""
    s = Shape()
    s.add(tube([(0, -y, 0) for y in (0, 4, 8, 9)], 0.2, 0x8A7A5C, 8))
    s.add(tube([(0, -y, 0) for y in (9, 9.2, 11.6, 11.8)], (0.24, 0.42, 0.42, 0.24), OXBLOOD, 10))
    return s.add(tube([(0, -11.8, 0), (0, -13.2, 0), (0.1, -13.8, 0)], (0.2, 0.2, 0.34), 0x7A6B50, 8))


def lectern():
    """The ringer's book, open at the last page, a stool and a pair of boots set side by side."""
    s = Shape()
    timber(s, (0, 0, 0), (0, 3.6, 0), 0.7, 0.7, WOOD)
    s.box((0, 0.25, 0), (2.0, 0.5, 1.8), shade(WOOD, 0.85), top=0.9)
    s.box((0, 3.9, 0.05), (2.6, 0.28, 1.9), WOOD, pitch=24)
    for x in (-1, 1):
        s.box((x * 0.56, 4.14, 0.08), (1.06, 0.16, 1.4), PALE, pitch=24, roll=x * 5)
    s.cylinder((2.7, 0, 0.7), 0.85, 1.7, WOOD, 10, 0.7).cylinder((2.7, 1.7, 0.7), 0.95, 0.28, shade(WOOD, 1.15), 12)
    for x in (-2.3, -1.6):
        s.box((x, 0.22, 0.95), (0.46, 0.44, 1.15), shade(WOOD, 0.55), top=0.85)
        s.cylinder((x, 0.3, 0.55), 0.28, 1.1, shade(WOOD, 0.6), 8, 0.32)
    return s


# ---------------------------------------------------------------- the court
def court(steps):
    """Worn paving with grass in the gaps, on a round of made ground. Where the land falls away its foot shows; STEPS there are another mesh."""
    s, sides, rim = Shape(), 48, COURT + 2
    outer = [rim + LANDING + TREAD * k for k in range(steps + 1)]
    form = [(outer[-1] - 1.0, -DROP * (steps + 1) - 8)]
    for k in range(steps, -1, -1):
        form += [(outer[k] - 0.4, -DROP * (k + 1) - 0.6), (outer[k] - 0.4, -DROP * (k + 1) - 0.12)]
    form += [(rim - 0.4, -DROP - 0.12), (rim - 0.4, -0.12), (24, -0.1), (12, -0.1), (0.02, -0.1)]
    n = len(form)
    lathe(s, (0, 0, 0), form, lambda i, k: tone(mix(MOSS, GRASS, rng.uniform(0.1, 0.7)), 0.05) if i % 2 == 0 or i > n - 5 else aged(0), sides)
    r, row = 5.4, 0
    while r < rim - 2.2:
        wide = min((3.1, 3.7, 2.8, 4.0, 3.3)[row % 5], rim - 1.0 - r)
        count = max(8, round(2 * math.pi * (r + wide / 2) / (3.6 + 0.5 * (row % 3))))
        cuts = np.linspace(0, 360, count + 1)[:-1] + rng.uniform(-90, 90) / count + rng.uniform(-45, 45, count) / count
        for p, q in zip(cuts, [*cuts[1:], cuts[0] + 360]):
            if rng.random() < 0.02 + 0.2 * (r / rim) ** 3:
                continue
            e = math.degrees(rng.uniform(0.1, 0.22) / r)
            flag(s, (p + e, q - e), (r + rng.uniform(0.06, 0.2), r + wide - rng.uniform(0.06, 0.2)), (-0.4, rng.uniform(0.02, 0.13)), tone((STONE, WALLS[3], WALLS[1], STONE, WALLS[0])[rng.integers(5)], 0.08), 0.13)
        r, row = r + wide, row + 1
    for k in range(5):  # one great stone in the middle, cracked by what it has heard
        a = np.cumsum((0, 58, 83, 66, 79, 74))
        flag(s, (a[k] + 1, a[k + 1] - 1), (0.12, 5.2), (-0.4, 0.14 + 0.03 * (k % 2)), tone(WALLS[3], 0.04), 0.1)
    return s


def court_steps(steps):
    """Thirty degrees of the kerb, the landing and the steps down: big blocks, hollowed by use. The origin is the court's middle."""
    s, rim = Shape(), COURT + 2
    lines = [(rim - 1.3, rim + 0.2, 0.12, 0)] + [(rim + LANDING + TREAD * (k - 1) + 0.05 if k else rim + LANDING - 2.6, rim + LANDING + TREAD * k + 0.15, -DROP * (k + 1), k + 1) for k in range(steps + 1)]
    for a, b, y, row in lines:
        count = 4 + row // 3
        cuts = np.linspace(-15, 15, count + 1) + np.array([0, *rng.uniform(-1.4, 1.4, count - 1), 0])
        for p, q in zip(cuts, cuts[1:]):
            flag(s, (p + 0.06, q - 0.06), (a, b + rng.uniform(-0.12, 0.1)), (y - 1.7, y + rng.uniform(-0.05, 0.05)), mix(tone((WALLS[0], STONE, WALLS[3])[rng.integers(3)], 0.07), MOSS, rng.uniform(0, 0.18)), 0.2)
    return s


def bed():
    """A herb bed bent to the court's landing, 17 degrees of it; the origin is the court's middle."""
    s, r = Shape(), COURT + 2 + 3.9
    for k in range(5):
        a = (-8 + 3.2 * k + 0.08, -8 + 3.2 * (k + 1) - 0.08)
        for q in (-2.3, 1.6):
            flag(s, a, (r + q, r + q + 0.8), (-0.5, 0.95 + rng.uniform(-0.12, 0.12)), aged(2), 0.2)
        sector(s, a, (r - 1.6, r + 1.7), (-0.4, 0.62), SOIL)
    for a in (-8.5, 8.5):
        flag(s, (a - 0.8, a + 0.8), (r - 2.3, r + 2.4), (-0.5, 1.0), aged(2), 0.2)
    for k in range(6):
        p = on(-6.4 + 2.6 * k, r + 0.5 * (-1) ** k, 0.75)
        if k % 3 == 1:
            blob(s, p, (2.6, 1.9, 2.4), MOSS, GRASS2, 0x35463A, 14, k)
        for j in range(3):
            q = on(-6.6 + 2.6 * k + rng.uniform(-1.2, 1.2), r + rng.uniform(-1.2, 1.3), 0.6)
            grass(s, q, rng.uniform(1.3, 2.4), 1.0, 7, 10 * k + j, j < 2)
    return s


def bench():
    """A long stone on two short ones; faces +Z."""
    s, r = Shape(), np.random.default_rng(3)
    stone(s, (0, 1.55, 0), (8.6, 0.85, 2.5), WALLS[0], r, 16, bulge=0.4)
    for x in (-2.9, 2.8):
        stone(s, (x, -1.2, 0), (1.7, 2.85, 1.9), STONE, r, 10, bulge=0.5)
    return s


def tube_frame():
    """Two oak posts and a lintel with one long bronze pipe between them, and a stone that hangs under its mouth. Faces +Z."""
    s, r = Shape(), np.random.default_rng(12)
    for x in (-1, 1):
        stone(s, (x * 2.7, -2.6, 0), (2.3, 3.2, 2.5), STONE, r, 10, bulge=0.5)
        timber(s, (x * 2.7, 0.3, 0), (x * 2.25, 11.9, 0), 1.05, 1.15, WOOD, seed=int(x + 3))
        strap(s, (x * 2.7, 0.3, 0), (x * 2.25, 11.9, 0), 0.08, 1.1, 1.2, 0.7)
        timber(s, (x * 2.35, 9.0, 0), (x * 0.9, 11.4, 0), 0.6, 0.6, shade(WOOD, 0.88), seed=4)
    timber(s, (-4.0, 12.3, 0), (4.0, 12.4, 0), 1.35, 1.25, WOOD, 0.12, 7)
    s.add(tilt(held(1.35, 1.3, 31, WALLS[3], 9), (0, 2.7, 0), 20))
    return s


def pipe():
    """A bronze pipe hung from y = 0, rung by nobody."""
    s, n = Shape(), 14
    pick = np.random.default_rng(4).uniform(0, 1, n)
    form = [(0.02, -6.6), (0.6, -7.2), (0.84, -7.55), (0.9, -7.4), (0.82, -7.0), (0.76, -5.0), (0.76, -1.6), (0.88, -1.5), (0.88, -1.15), (0.72, -1.05), (0.5, -0.8), (0.02, -0.75)]
    lathe(s, (0, 0, 0), form, lambda i, k: shade(DEEP, 0.7) if i < 2 else mix(BRONZE, VERDIGRIS, 0.15 + 0.6 * pick[k] ** 1.5 + 0.2 * (i in (3, 7))), n)
    return chain(s, (0, 0.1, 0), (0, -0.85, 0), 0.34)


# ---------------------------------------------------------------- what the bells hold
def bell_gallows():
    """A resonator hung low on oak that could carry four of it. Sixteen studs clear between the feet; what it holds is another mesh."""
    s, r = Shape(), np.random.default_rng(8)
    s.add(tilt(resonator(4.6, 7.0, 20, 6), (0, 13.4, 0)))
    for x in (-1, 1):
        for z in (-1, 1):
            foot, head = (x * 9.6, 0.4, z * 3.4), (x * 7.4, 16.6, z * 0.75)
            for y, high, wide in ((-3.6, 5.0, 4.4), (-0.35, 1.9, 3.3)):
                s.box((x * 9.7, y, z * 3.5), (wide, high, wide * 0.94), aged(1 + y + high / 2), r.uniform(-3, 3), top=0.84)
            timber(s, foot, head, 1.45, 1.45, WOOD, 0.2, int(x + 3 * z + 9))
            strap(s, foot, head, 0.1, 1.5, 1.5, 0.8)
            strap(s, foot, head, 0.9, 1.4, 1.4, 0.7)
        timber(s, (x * 8.85, 5.6, -3.2), (x * 8.85, 5.6, 3.2), 0.9, 1.1, shade(WOOD, 0.9), seed=3)
        timber(s, (x * 8.0, 11.0, 0), (x * 4.4, 16.4, 0), 1.0, 1.0, shade(WOOD, 0.88), seed=5)
    a, b = (-10.8, 17.3, 0), (10.8, 17.5, 0)
    timber(s, a, b, 2.1, 2.3, WOOD, 0.3, 1)
    timber(s, (-9.2, 19.0, 0), (9.0, 19.1, 0), 1.5, 1.2, shade(WOOD, 0.86), 0.1, 2)
    for t in (0.16, 0.4, 0.6, 0.84):
        strap(s, a, b, t, 2.1, 2.5, 0.7)
    for x in (-1.5, 1.5):
        s.beam((x, 19.8, 0.95), (x * 0.4, 14.0, 0.35), 0.34, IRON, 6).beam((x, 19.8, -0.95), (x * 0.4, 14.0, -0.35), 0.34, IRON, 6)
        s.box((x, 19.8, 0), (0.6, 0.3, 2.5), IRON)
    for z in (-1.0, 1.0):  # lead over the end of the grain
        s.hull([(x, y, z * e) for x in (-10.0, 10.0) for y, e in ((19.75, 1.2), (20.25, 0.02), (19.55, 0.02), (19.6, 1.25))], tone(LEAD))
    return s


def held_stone():
    """The slab that hangs under a gallows: y = 0 is its top."""
    s = held(5.2, 1.9, 21, WALLS[0], 13)
    pick = np.random.default_rng(2)
    for k in range(5):  # crumbs that came off it and stayed
        a = 72 * k + pick.uniform(-20, 20)
        s.add(tilt(held(pick.uniform(0.35, 0.8), 0.7, k + 50, STONE, 6), on(a, pick.uniform(3.4, 5.6), -pick.uniform(2.6, 3.8)), a))
    return s


def held_turf():
    """A piece of hillside under a bell, with its grass, its heather and its hanging roots. y = 0 is its top."""
    s, start = Shape(), 0
    s.add(held(6.6, 2.4, 23, GRASS, 14, 1.1))
    by_slope(s, start, GRASS, SOIL, shade(SOIL, 0.75))
    pick = np.random.default_rng(6)
    for k in range(6):
        a, d = 60 * k + pick.uniform(-20, 20), pick.uniform(3.4, 5.3)
        stone(s, on(a, d, -0.5), (pick.uniform(1, 2.2), pick.uniform(0.7, 1.4), 1.3), STONE, pick, 8, a)
    for k in range(17):
        a, d = 137.5 * k, 1.4 + 5.0 * math.sqrt((k + 0.5) / 17)
        grass(s, on(a, d, -0.25), pick.uniform(0.9, 2.0) * (0.6 if d < 5 else 1), 1.5, 8, k, k % 2 == 0)
    for k in range(12):
        a, d, y = 30 * k + pick.uniform(-9, 9), pick.uniform(3.6, 6.2), -2.0
        low = y - pick.uniform(0.6, 1.7)
        s.add(tube(curve([on(a, d, y), on(a + 5, d + 0.3, (y + low) / 2), on(a - 6, d - 0.2, low)], 3), np.linspace(0.16, 0.03, 7), shade(SOIL, 0.9), 4))
    return s


def lamp():
    """An oak post that the wind has leaned on, an iron arm and a small dark bell. The lantern under the bell hangs from nothing: its light is at
    (0, 6.6, 3.5). Faces the road."""
    s, r = Shape(), np.random.default_rng(2)
    stone(s, (0, -2.8, 0), (2.4, 3.5, 2.3), STONE, r, 10, bulge=0.5)
    foot, head = (0, 0.2, 0), (0.35, 12.4, -0.5)
    timber(s, foot, head, 0.95, 0.95, WOOD, 0.1, 4)
    strap(s, foot, head, 0.09, 0.95, 0.95, 0.6)
    strap(s, foot, head, 0.86, 0.88, 0.88, 0.5)
    timber(s, (0.32, 11.4, -1.6), (0.3, 11.7, 4.2), 0.55, 0.7, shade(WOOD, 0.9), seed=8)
    timber(s, (0.22, 8.6, -0.2), (0.3, 11.4, 2.3), 0.45, 0.5, shade(WOOD, 0.85), seed=9)
    chain(s, (0.3, 11.4, 3.5), (0.05, 10.5, 3.5), 0.3)
    s.add(tilt(resonator(1.15, 1.6, 11, 3, False), (0, 10.4, 3.5)))
    return lantern(s, 0, 8.55, 3.5, 0.95)


# ---------------------------------------------------------------- field walls, cisterns, a bell that fell
def field_wall():
    """Twelve studs of dry stone, two courses deep, with a row of uprights on top."""
    s, r = Shape(), np.random.default_rng(14)
    for x in np.arange(-5.0, 5.1, 2.5):
        stone(s, (x + r.uniform(-0.2, 0.2), -2.6, 0), (2.9, 3.0, 2.4), mix(STONE, MOSS, 0.35), r, 7, bulge=0.5)
    y = 0.2
    for i, high in enumerate((0.9, 0.8, 0.7)):
        x = -6.0 - 0.6 * (i % 2)
        while x < 5.4:
            w = min(r.uniform(1.6, 2.9), 6.2 - x)
            stone(s, (x + w / 2, y + r.uniform(-0.05, 0.05), r.uniform(-0.1, 0.1)), (w * 1.05, high * 1.18, 1.95 - 0.2 * i), mix(aged(3), MOSS, 0.12), r, 6, bulge=0.5)
            x += w
        y += high
    for k in range(10):
        stone(s, (-5.5 + 1.2 * k, y - 0.1, r.uniform(-0.1, 0.1)), (1.0, r.uniform(0.75, 1.25), 1.5), aged(4), r, 6, r.uniform(-14, 14), 0.5)
    for k in range(6):
        grass(s, (-5.5 + 2.2 * k + r.uniform(-0.5, 0.5), -0.3, (1.3, -1.3)[k % 2]), r.uniform(1.0, 2.0), 1.3, 8, k + 70, k % 3 == 0)
    return s


def wall_stile():
    """A way over the wall: through-stones for steps and an oak post to hold. Walked along Z."""
    s, r = Shape(), np.random.default_rng(15)
    for z, y in ((3.2, 1.1), (1.9, 2.2), (0, 3.2), (-1.9, 2.2), (-3.2, 1.1)):
        stone(s, (0, -2.4, z), (4.8, y + 2.4, 1.75 if z else 2.4), (WALLS[3], STONE)[int(abs(z)) % 2], r, 10, bulge=0.4)
    for x in (-1, 1):
        timber(s, (x * 2.9, -2.4, 0.4 * x), (x * 3.0, 6.4, 0.4 * x), 0.8, 0.8, WOOD, seed=int(x + 2))
    return s


POOL = 9.6


def pool():
    """A cistern of heavy masonry on a bank: its foot reaches far down."""
    s, r = Shape(), POOL
    lathe(s, (0, 0, 0), [(r + 3.4, -15), (r + 2.2, -3.2), (r + 1.9, 0.6), (r + 0.1, 0.6), (r - 0.2, -0.8), (0.02, -1.8)], lambda i, k: (tone(FOOT), aged(0), STONE, mix(STONE, MOSS, 0.6), shade(WATER, 0.7))[min(i, 4)], 28)
    row = -11.4
    for i, up in enumerate((2.9, 2.8, 2.6, 2.4, 1.7)):
        out, count = float(np.interp(row, (-11.4, 0.8), (r + 3.35, r + 2.25))), 17
        cuts = np.linspace(0, 360, count + 1)[:-1] + (10 if i % 2 else 0) + rng.uniform(-3, 3, count)
        for p, q in zip(cuts, [*cuts[1:], cuts[0] + 360]):
            ashlar(s, (p, q), (r + 1.0, out + rng.uniform(-0.12, 0.2)), (row, row + up), aged(max(0, row + 6)), 0.28, lean=-0.2)
        row += up
    cuts = np.linspace(0, 360, 16)[:-1] + rng.uniform(-4, 4, 15)
    for p, q in zip(cuts, [*cuts[1:], cuts[0] + 360]):
        flag(s, (p + 0.4, q - 0.4), (r - 0.1, r + 2.6 + rng.uniform(-0.15, 0.2)), (0.4, 1.2 + rng.uniform(-0.08, 0.06)), mix(tone(WALLS[0]), MOSS, rng.uniform(0, 0.2)), 0.25)
    return s


def pool_water():
    """The ripples of a bell that never stops. They stand still."""
    s, rows, sides = Shape(), 21, 30
    form = [(POOL + 0.05 - (POOL + 0.03) * k / (rows - 1)) for k in range(rows)]
    high = [0.3 * math.cos(q * 2 * math.pi / 2.35) * min(1, (POOL - q) / 2) * (0.5 + 0.5 * (1 - q / POOL)) + 0.1 for q in form]
    lathe(s, (0, 0, 0), [(form[0], -0.5), *zip(form, high)], lambda i, k: shade(WATER, 0.95 + 0.05 * (k % 2)) if i == 0 else mix(WATER, 0x86A5A2, 0.42 * max(0, high[i - 1] * 3)), sides)
    return s


def held_rain():
    """Drops over the upper cistern that are not falling."""
    s, r = Shape(), np.random.default_rng(16)
    for k in range(70):
        a, d, y, w = r.uniform(0, 360), POOL * 0.92 * math.sqrt(r.uniform(0, 1)), r.uniform(1.4, 11), r.uniform(0.07, 0.15)
        p = np.array(on(a, d, y))
        s.hull([p + q for q in ((w, 0, 0), (-w, 0, 0), (0, 0, w), (0, 0, -w), (0, w * 3.2, 0), (0, -w * 1.2, 0))], 0x9DB8B5)
    return s


def spout(gap):
    """A cut stone channel that carries the upper cistern's water out over the lower one. The origin is the upper one's middle."""
    s = Shape()
    a, b = POOL - 0.4, POOL + 2.6 + gap
    s.hull([(x, y, z) for z, y0 in ((a, 0.2), (b, -0.15)) for x, y in ((-2.0, y0), (2.0, y0), (-1.7, y0 - 1.0), (1.7, y0 - 1.0))], STONE)
    for side in (-1, 1):
        s.hull([(side * x, y + h, z) for z, y in ((a, 0.2), (b + 0.3, -0.15)) for x, h in ((1.4, 0), (2.1, 0), (1.5, 1.3), (2.0, 1.3))], WALLS[0])
    return s


def fall(gap, drop):
    s = Shape()
    a, b = POOL - 0.2, POOL + 2.6 + gap
    path = [(a, 0.62), (b, 0.3), (b + 0.9, -0.5), (b + 1.5, -drop * 0.5 - 0.4), (b + 1.7, -drop - 0.3)]
    for k, ((z0, y0), (z1, y1)) in enumerate(zip(path, path[1:])):
        for j in range(3):
            x0, x1, c = -1.35 + 0.9 * j, -0.45 + 0.9 * j, mix(WATER, 0x9DB8B5, (0.2, 0.55, 0.35)[(j + k) % 3])
            lift = 0.12 * (j == 1)
            d = (0, 0.16) if k < 1 else (0.3, 0)
            s.hull([(x, y + lift + e * d[1], z + lift - e * d[0]) for x in (x0, x1) for z, y in ((z0, y0), (z1, y1)) for e in (0, 1)], c)
    return s


def fallen_bell():
    """The one that came down. It lies split and half sunk, and the grass leans away from it."""
    s, r = Shape(), 6.4
    s.add(tilt(resonator(r, 10.2, 24, 11), (-4.6, 5.0, 0), 0, 0, 74))
    split, last = Shape(), None
    for k in range(9):  # the split, from the lip up
        y = 1.0 - 0.085 * k
        q = float(np.interp(y, (0.3, 0.5, 0.62, 0.67, 0.79, 0.89, 0.945, 1.0), (0.6, 0.64, 0.69, 0.75, 0.785, 0.885, 0.99, 1.0))) * r
        a, w = 48 + (0, 3, -2, 2.5, -1, 4, 1, 5, 3)[k], 2.2 * (1 - k / 9) + 0.25
        here = [on(a + e, q + d, -10.2 * y) for e in (-w, w) for d in (-0.2, 0.07)]
        if last:
            split.hull(last + here, shade(DEEP, 0.5))
        last = here
    s.add(tilt(split, (-4.6, 5.0, 0), 0, 0, 74))
    pick = np.random.default_rng(18)
    for k in range(20):  # earth thrown up, long since grown over
        a = 18 * k + pick.uniform(-7, 7)
        stone(s, on(a, pick.uniform(6.8, 9.4), -1.0), (pick.uniform(2.4, 4.6), pick.uniform(1.3, 2.3), pick.uniform(2.0, 3.4)), mix(SOIL, GRASS, 0.75), pick, 9, a)
    for k in range(40):
        a, d = 137.5 * k, 7.2 + 5.6 * (k / 40)
        lean = np.array(on(a, 0.55))
        tuft(s, on(a, d, 0.1), pick.uniform(1.2, 2.2), 1.4, 7, (GRASS, GRASS2, MOSS), k + 300, 0.42, (lean[0], lean[2]))
    return s


def fallen_stones():
    """Pebbles round it, each a hand's breadth or more above the ground."""
    s, pick = Shape(), np.random.default_rng(19)
    for k in range(24):
        a, d = 137.5 * k, 8.4 + 4.0 * pick.uniform(0, 1)
        stone(s, on(a, d, 0.9 + 2.4 * pick.uniform(0, 1) ** 2), (pick.uniform(0.4, 1.3), pick.uniform(0.3, 0.7), pick.uniform(0.4, 1.0)), aged(5), pick, 7, a)
    return s


def mason_yard():
    """Stones cut to mend the tower with, a trestle, and one block on the work that needs no trestle. Faces +Z."""
    s, r = Shape(), np.random.default_rng(20)
    for k, (x, y, z) in enumerate(((-3.6, 0, -1.6), (-1.4, 0, -1.9), (0.9, 0, -1.7), (-2.6, 1.55, -1.7), (-0.3, 1.5, -1.8))):
        stone(s, (x, y - (0.9 if y == 0 else 0), z), (2.1, 1.6 + (0.9 if y == 0 else 0), 1.8), (WALLS[0], STONE, WALLS[3])[k % 3], r, 12, r.uniform(-7, 7), 0.32)
    for x in (2.6, 5.0):
        for z in (-1, 1):
            timber(s, (x, -0.3, z * 1.0 - 1.4), (x, 2.5, z * 0.25 - 1.4), 0.32, 0.32, WOOD, seed=2)
    timber(s, (2.0, 2.65, -1.4), (5.7, 2.65, -1.4), 1.5, 0.3, shade(WOOD, 1.1))
    for x, long in ((2.8, 1.0), (3.5, 1.3), (4.6, 0.9)):
        s.beam((x, 2.86, -1.4 - long / 2), (x + 0.1, 2.86, -1.4 + long / 2), 0.15, IRON, 6)
    s.add(tilt(held(1.9, 2.3, 41, WALLS[0], 8, 1.25), (0.6, 4.9, 1.9), 15, 4, -5))
    for k in range(16):  # the chips have not reached the ground either
        s.add(tilt(held(r.uniform(0.09, 0.24), 0.2, k + 200, WALLS[0], 5), (0.6 + r.uniform(1.4, 3.4), r.uniform(1.4, 4.6), 1.9 + r.uniform(-1.2, 1.4)), r.uniform(0, 90), 20))
    return s


def mason_tools():
    """A mallet and a chisel at the block, in nobody's hands."""
    s = Shape()
    s.beam((2.7, 4.2, 1.9), (4.4, 4.7, 2.0), 0.26, shade(IRON, 1.3), 6)
    s.cylinder((4.4, 4.7, 2.0), 0.24, 0.3, WOOD, 8, roll=-74)
    s.cylinder((5.35, 4.2, 2.02), 0.62, 1.25, shade(WOOD, 1.1), 12, 0.7)
    s.beam((5.4, 4.8, 2.0), (6.3, 4.95, 4.1), 0.24, WOOD, 6)
    return s


# ---------------------------------------------------------------- where things may stand
class Village:
    """The planned houses and the roads, for keeping everything here out of people's way."""

    def __init__(self):
        plan = ROOT / "assets/source/world/continent"
        self.plan = json.loads((plan / "bellmeadow.json").read_text(encoding="utf-8"))
        self.middle, self.tower = np.array(self.plan["centre"][0]), self.plan["landmark"][0]
        self.houses = self.plan["lots"] + [dict(self.tower, kind="landmark")]
        self.used, self.roads = [], []
        for r in json.loads((plan / "places.json").read_text(encoding="utf-8"))["roads"].values():
            p = np.array([(q[0] * 16, -q[1] * 16) for q in r["points"]])
            near = np.hypot(*(p - self.middle).T) < 300
            if near.sum() > 1:
                p = p[near]
                self.roads.append((p if np.hypot(*(p[0] - self.middle)) < np.hypot(*(p[-1] - self.middle)) else p[::-1], r["width"] / 2))

    def off_road(self, p):
        return min(np.hypot(*(way - p).T).min() - half for way, half in self.roads)

    def off_house(self, p):
        """Distance to the nearest ground that belongs to a house: its own and what must stay clear before and beside it."""
        best = 1e9
        for h in self.houses:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            clear = {"shop": SHOP_FRONT, "landmark": 24}.get(h["kind"], FRONT)
            side = h["wide"] / 2 + (9 if h["kind"] == "landmark" else SIDE)
            u, v = abs(x) - side, max(z - h["deep"] / 2 - clear, -h["deep"] / 2 - SIDE - z)
            best = min(best, math.hypot(max(u, 0), max(v, 0)) if u > 0 or v > 0 else max(u, v))
        return best

    def free(self, p, r, green=True):
        return self.off_road(p) > r + 0.6 and not (r >= 3 and self.off_road(p) > BESIDE and paving(*p) > -min(r, 14)) and self.off_house(p) > r and all(math.hypot(p[0] - q[0], p[1] - q[1]) > r + d + 1 for q, d in self.used) \
            and not (green and np.hypot(*(np.array(p) - self.middle)) < self.reach + r)

    def take(self, p, r):
        self.used.append((tuple(p), r))

    def beside(self, gap, start, stop, step, side):
        """Points beside every road, this far past its edge: the point, the yaw that faces the road, and the road's own yaw."""
        for way, half in self.roads:
            far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
            for d in np.arange(start, min(stop, far[-1] - 2), step):
                p, q = (np.array([np.interp(d + e, far, way[:, i]) for i in (0, 1)]) for e in (0, 2))
                t = (q - p) / np.hypot(*(q - p))
                n = np.array([-t[1], t[0]]) * side
                yield p + n * (half + gap), math.degrees(math.atan2(-n[0], -n[1])), p


# ---------------------------------------------------------------- the set
def raise_tower(kit, v):
    t = v.tower
    k, y = t["wide"] / 2 / HALL, max(t["floor"], t["high"])
    kit.mesh("BW_HALL_FLOOR", hall_floor())
    kit.mesh("BW_HALL_WALL", hall_wall())
    kit.mesh("BW_HALL_SLIT_GLOW", slit_light(), solid=False, effect="Lamp")
    kit.mesh("BW_HALL_BUTTRESS", buttress())
    kit.mesh("BW_HALL_LINTEL", lintel())
    kit.mesh("BW_HALL_DOOR", door(), solid=False)
    top, lights = terrace(), Shape()
    for x, z in HALL_LAMPS:
        chain(top, (x, 16.1, z), (x, 14.4, z), 0.26)
        lantern(top, x, 14.9, z, 1.1)
        lights.add(flame(x, 14.9, z, 1.1))
    kit.mesh("BW_HALL_TERRACE", top)
    kit.mesh("BW_HALL_LAMP_GLOW", lights, solid=False, effect="Lamp")
    kit.mesh("BW_STUB_LOW", stub((-20, 20), 3.3, 21))
    kit.mesh("BW_STUB_HIGH", stub((-20, 20), 8.2, 25))
    kit.mesh("BW_PIER_LEFT", pier(33, BEAM - 4.75))
    kit.mesh("BW_PIER_RIGHT", pier(46, BEAM - 4.75))
    kit.mesh("BW_STAIR_LOW", stair(0, 9))
    kit.mesh("BW_STAIR_HIGH", stair(9, STEPS))
    kit.mesh("BW_BELL_FRAME", bell_frame(), solid=False)
    kit.mesh("BW_GREAT_BELL", resonator(8.8, 15.5, 32), solid=False, smooth=40)
    kit.mesh("BW_HUNG_TOWER", hung_tower(), solid=False)
    kit.mesh("BW_HUNG_ROOF", hung_roof(), solid=False)
    kit.mesh("BW_HELD_DISC", held_disc(), solid=False)
    kit.mesh("BW_WIRE_GLOW", wire(10.0, 0.3, 0.07, 5, 60), solid=False, anim="Spin")
    kit.mesh("BW_WIRE_WIDE_GLOW", wire(16.9, 0.55, 0.08, 4, 72), solid=False, anim="Spin")
    kit.mesh("BW_THREAD_GLOW", thread(17), solid=False, effect="Glow")
    kit.mesh("BW_HALL_SEAT", hall_seat())
    kit.mesh("BW_HALL_RACK", rack())
    kit.mesh("BW_HAND_BELL", hand_bell(), solid=False, smooth=50)
    for n, (x, h) in enumerate(((-1.2, 3.8), (1.2, 3.8), (0, 7.1))):
        kit.show("BW_HALL_RACK", f"SHELF_{n + 1}", (x, h, 1.0), (1.2, 2.2, 1.2), "BW_HAND_BELL")
    kit.mesh("BW_ROPE", rope(), solid=False, anim="Sway", smooth=60)
    kit.mesh("BW_LECTERN", lectern())

    def put(mesh, local=(0, 0, 0), yaw=0.0, scale=1.0):
        p = turn(np.array(local, float) * k, t["yaw"])
        kit.place(mesh, t["at"][0] + p[0], t["at"][1] + p[2], t["yaw"] + yaw, y=y + p[1], scale=round(k * scale, 4))
    for mesh in ("BW_HALL_FLOOR", "BW_HALL_LINTEL", "BW_HALL_TERRACE", "BW_HALL_LAMP_GLOW", "BW_STAIR_LOW", "BW_STAIR_HIGH", "BW_BELL_FRAME", "BW_HUNG_TOWER"):
        put(mesh)
    for n in range(1, 8):
        put("BW_HALL_WALL", yaw=45 * n)
        put("BW_HALL_SLIT_GLOW", yaw=45 * n)
        if n in (3, 4, 5):
            put("BW_HALL_SEAT", yaw=45 * n)
    for a in (-67.5, -112.5, -157.5, 157.5):
        put("BW_HALL_BUTTRESS", yaw=a)
    for a, mesh in ((-41, "LOW"), (0, "LOW"), (41, "LOW"), (222, "LOW"), (182, "HIGH")):  # open at 112 to 160, where the stair comes in
        put(f"BW_STUB_{mesh}", yaw=a)
    put("BW_PIER_LEFT", yaw=-90)
    put("BW_PIER_RIGHT", yaw=90)
    hinge = on(22.0, 14.5, 0.42)
    put("BW_HALL_DOOR", hinge, -98)
    put("BW_HALL_DOOR", (-hinge[0], hinge[1], hinge[2]), -82)
    for a in (67.5, -67.5):
        put("BW_HALL_RACK", on(a, 11.75, 0.35), a + 180)
    put("BW_LECTERN", on(-103, 8.6, 0.35), 77)
    put("BW_ROPE", (0, 16.8, 0))
    put("BW_GREAT_BELL", (0, BEAM - 5.6, 0))
    put("BW_THREAD_GLOW", (0, 46.5, 0))
    put("BW_HELD_DISC", (0, 29.0, 0))
    put("BW_HUNG_ROOF", (0, 66.2, 0))
    put("BW_WIRE_GLOW", (0, 35.0, 0))
    put("BW_WIRE_GLOW", (0, 43.0, 0), 36, 0.86)
    put("BW_WIRE_WIDE_GLOW", (0, 56.6, 0))
    v.take(t["at"], 23 * k)
    return y


def lay_court(kit, v):
    """The court, and what stands on its landing: bronze pipes, herbs and seats between the ways to the shops."""
    m = v.middle
    at = lambda a, r: m + np.array(on(a, r))[[0, 2]]  # noqa: E731
    high = max(ground(*at(a, r)) for a in range(0, 360, 15) for r in (0, 10, 20, 28, COURT + 2))
    steps = 0
    for steps in range(8):
        r = COURT + 2 + LANDING + TREAD * steps
        if min(ground(*at(a, r + 0.5)) for a in range(0, 360, 8)) > high + 0.12 - DROP * (steps + 1) - DROP:
            break
    v.reach = COURT + 2 + LANDING + TREAD * steps
    top = high + 0.12
    print("COURT top", round(top, 2), "steps", steps + 2, "reach", v.reach, flush=True)
    kit.mesh("BW_COURT", court(steps))
    kit.mesh("BW_COURT_STEPS", court_steps(steps))
    kit.mesh("BW_COURT_GLOW", wire(15.2, 0.0, 0.07, 1, 72), solid=False, effect="Glow")
    kit.mesh("BW_BED", bed())
    kit.mesh("BW_BENCH", bench())
    kit.mesh("BW_TUBE_FRAME", tube_frame())
    kit.mesh("BW_TUBE", pipe(), solid=False, anim="Sway", smooth=45)
    kit.fit("BW_TUBE_FRAME", "BW_TUBE", (0, 11.7, 0))
    kit.place("BW_COURT", *m, y=top)
    kit.place("BW_COURT_GLOW", *m, y=top + 0.2)
    for a in range(0, 360, 30):
        if min(ground(*at(a + e, r)) for e in (-13, 0, 13) for r in np.arange(COURT + 3, v.reach + 1, 3)) < top - 0.9:
            kit.place("BW_COURT_STEPS", *m, a, y=top)
    ways = [math.degrees(math.atan2(*(np.array(h["at"]) - m))) for h in v.houses if h["kind"] in ("shop", "inn", "landmark") and np.hypot(*(np.array(h["at"]) - m)) < 130]

    def clear(a, half):
        spots = [at(a + e * half, r) for e in (-1, 0, 1) for r in (COURT + 3, COURT + 10)]
        return all(v.off_road(p) > 1 and v.off_house(p) > 0 for p in spots) and all(abs((a - w + 180) % 360 - 180) > half + 5 for w in ways)
    # From one side of the roads round to the other, taking whatever comes next in turn and fits.
    a, n, count = 0.0, 0, {}
    kinds = (("BW_TUBE_FRAME", 6.2), ("BW_BED", 10.4), ("BW_BENCH", 7.4))
    while a < 360:
        for j in range(3):
            mesh, half = kinds[(n + j) % 3]
            if a + 2 * half < 360 and clear(a + half, half):
                break
        else:
            a += 1.5
            continue
        p = m if mesh == "BW_BED" else at(a + half, COURT + (7.4 if mesh == "BW_TUBE_FRAME" else 6.4))
        kit.place(mesh, *p, a + half + (0 if mesh == "BW_BED" else 180), y=top - DROP)
        count[mesh] = count.get(mesh, 0) + 1
        a, n = a + 2 * half, n + j + 1
    print("LANDING", count, flush=True)
    return top


def main():
    kit, v = Set("city_bellmeadow_works"), Village()
    m = v.middle
    high = lay_court(kit, v)
    floor = raise_tower(kit, v)
    level = lambda p, r: [ground(p[0] + math.cos(a) * r, p[1] + math.sin(a) * r) for a in np.arange(0, 6.2, 0.7)] + [ground(*p)]  # noqa: E731
    skirts = []  # where grass and loose stones gather: the middle, how far out, how many tufts

    kit.mesh("BW_GALLOWS", bell_gallows(), smooth=35)
    kit.mesh("BW_HELD_STONE", held_stone(), solid=False)
    kit.mesh("BW_HELD_TURF", held_turf(), solid=False)
    hum = wire(5.3, 0.14, 0.055, 4, 40)
    for k in range(3):  # and three threads down into the stone
        hum.beam(on(120 * k, 1.6, 0.6), on(120 * k + 14, 2.6, -1.3), 0.08, LIGHT, 4)
    kit.mesh("BW_HUM_GLOW", hum, solid=False, anim="Spin")
    kit.fit("BW_GALLOWS", "BW_HUM_GLOW", (0, 5.9, 0))

    def gallows(p, yaw, turf):
        y = max(level(p, 9.5)) + 0.1
        kit.place("BW_GALLOWS", *p, yaw, y=y)
        kit.place("BW_HELD_TURF" if turf else "BW_HELD_STONE", *p, yaw, y=y + (4.6 if turf else 4.3))
        v.take(p, 10.5)
        skirts.append((p, 11.5, 12))

    # The cisterns: on the nearest free slope, one above the other.
    kit.mesh("BW_POOL", pool())
    kit.mesh("BW_POOL_WATER", pool_water(), solid=False, effect="Water", smooth=60)
    kit.mesh("BW_HELD_RAIN", held_rain(), solid=False)
    kit.fit("BW_POOL", "BW_POOL_WATER", (0, 0.4, 0))
    apart, pools, best = 2 * POOL + 5.5, [], None
    for r in np.arange(v.reach + 14, 150, 4):
        for a in range(0, 360, 6):
            p = m + np.array(on(a, r))[[0, 2]]
            if not v.free(p, 13.5) or np.ptp(level(p, POOL + 2.5)) > 7:
                continue
            for b in range(0, 360, 20):
                d = np.array(on(b, 1))[[0, 2]]
                e = np.array([d[1], -d[0]])
                q = p + d * apart
                if v.free(q, 13.5) and np.ptp(level(q, POOL + 2.5)) < 7 and all(v.free(q + e * s * 15, 3) for s in (-1, 1)):
                    fall_ = max(level(p, POOL + 1.5)) - max(level(q, POOL + 1.5))
                    if 2.5 < fall_ < 7 and (best is None or r + abs(fall_ - 4.5) * 6 < best[0]):
                        best = (r + abs(fall_ - 4.5) * 6, p, q, b)
    if best:
        _, p, q, b = best
        ya, yb = (max(level(w, POOL + 1.5)) + 0.3 for w in (p, q))
        kit.mesh("BW_SPOUT", spout(0))
        kit.mesh("BW_FALL", fall(0, ya - yb), solid=False, effect="Fall")
        for w, y in ((p, ya), (q, yb)):
            kit.place("BW_POOL", *w, b, y=y)
            v.take(w, 13.5)
            pools.append((w, y))
            skirts.append((w, POOL + 4.2, 14))
        for mesh in ("BW_SPOUT", "BW_FALL", "BW_HELD_RAIN"):
            kit.place(mesh, *p, b, y=ya)
        kit.place("BW_GALLOWS", *q, b, y=yb - 1.0, scale=1.5)
        kit.place("BW_HELD_STONE", *q, b + 50, y=yb + 5.2, scale=1.1)
    print("CISTERNS", [(np.round(w, 1).tolist(), round(y, 1)) for w, y in pools], flush=True)

    # A resonator beside each road where it enters, and by the court; then the fallen one and the mason's yard on quiet ground.
    done = []
    for near, side in ((196, 1), (112, -1)):
        for n, (way, half) in enumerate(v.roads):
            rows = [w for w in v.beside(13.5, near - 40, near + 41, 5, side if n else -side) if min(np.hypot(*(way - w[2]).T)) < 1.5 + 8]
            for p, yaw, mid in sorted(rows, key=lambda w: abs(np.hypot(*(w[2] - m)) - near)):
                if v.free(p, 12.6) and np.ptp(level(p, 9.5)) < 3.4:
                    gallows(p, yaw, len(done) % 2 == 0)
                    done.append(p)
                    break
    for r in (v.reach + 12, 80, 100):
        for a in range(150, 510, 8):
            p = m + np.array(on(a, r))[[0, 2]]
            if len(done) < 6 and v.free(p, 12.6) and np.ptp(level(p, 9.5)) < 3.4 and all(np.hypot(*(p - q)) > 60 for q in done):
                gallows(p, a + 180, len(done) % 2 == 0)
                done.append(p)

    def quiet(size, start, stop, flat, near=None, away=None):
        """The free, level spot closest to `near`, or to the court, and well clear of `away`."""
        o, found = m if near is None else np.array(near), None
        for r in np.arange(start, stop, 5):
            for a in range(0, 360, 8):
                p = o + np.array(on(a, r))[[0, 2]]
                if v.free(p, size) and (away is None or np.hypot(*(p - away)) > 110) and (d := np.ptp(level(p, size - 2))) < flat and (found is None or d < found[0]):
                    found = (d, p)
            if found:
                return found[1]
        return None
    fallen = next((p for p in (quiet(13, 90, 230, flat, away=v.tower["at"]) for flat in (3.0, 5.0)) if p is not None), None)
    kit.mesh("BW_FALLEN_BELL", fallen_bell(), smooth=35)
    kit.mesh("BW_FALLEN_STONES", fallen_stones(), solid=False)
    if fallen is not None:
        y = float(np.median(level(fallen, 8)))
        kit.place("BW_FALLEN_BELL", *fallen, 30, y=y)
        kit.place("BW_FALLEN_STONES", *fallen, 0, y=max(level(fallen, 11)))
        v.take(fallen, 13)
    yard = quiet(6.5, 24, 90, 1.5, v.tower["at"])
    kit.mesh("BW_MASON_YARD", mason_yard())
    kit.mesh("BW_MASON_TOOLS", mason_tools(), solid=False, anim="Float")
    kit.fit("BW_MASON_YARD", "BW_MASON_TOOLS")
    if yard is not None:
        d = m - yard
        kit.place("BW_MASON_YARD", *yard, math.degrees(math.atan2(*d)), y=max(level(yard, 5)))
        v.take(yard, 6.5)
        skirts.append((yard, 7, 8))
    print("GALLOWS", [np.round(p).tolist() for p in done], "FALLEN", fallen, "YARD", yard, flush=True)

    # Lamps on both roads and by the doors off them, field walls between, seats.
    kit.mesh("BW_LAMP", lamp())
    kit.mesh("BW_LAMP_GLOW", flame(0, 8.55, 3.5, 0.95), solid=False, effect="Lamp")
    kit.fit("BW_LAMP", "BW_LAMP_GLOW")
    kit.mesh("BW_WALL", field_wall())
    kit.mesh("BW_STILE", wall_stile())
    lamps = []

    def light(p, yaw, apart_):
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > apart_ for q in lamps) and v.free(p, 2.0):
            kit.place("BW_LAMP", *p, yaw, y=min(level(p, 1.4)) + 0.3)
            lamps.append(tuple(p))
            v.take(p, 2.0)
            skirts.append((np.array(p), 1.7, 3))
    for side in (-1, 1):
        for p, yaw, _ in v.beside(5.6, 62 + (side > 0) * 20, 232, 6, side):
            light(p, yaw, 54)
    for h in sorted(v.plan["lots"], key=lambda h: np.hypot(*(np.array(h["at"]) - m))):
        for e in (1, -1):
            clear = (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5.4
            d = turn((e * (h["wide"] / 2 + 2), 0, h["deep"] / 2 + clear), h["yaw"])
            light((h["at"][0] + d[0], h["at"][1] + d[2]), h["yaw"] + 180, 66)
    n = 0
    for side in (-1, 1):
        for p, yaw, _ in v.beside(4.4, 60, 236, 12.2, side):
            along = np.array(on(yaw + 90, 1))[[0, 2]]
            y = [ground(*(p + along * e)) for e in (-5.8, 0, 5.8)]
            if n < 14 and max(y) - min(y) < 1.6 and all(v.free(p + along * e, 1.6) for e in (-5, 0, 5)):
                n += 1
                kit.place("BW_STILE" if n % 4 == 3 else "BW_WALL", *p, yaw + (180 if n % 2 else 0), y=(max(y) + min(y)) / 2)
                for e in (-4, 0, 4):
                    v.take(p + along * e, 1.2)
    seats = 0
    for h in v.plan["lots"]:  # a seat facing some of the free fronts
        d = turn((-(h["wide"] / 2 - 4), 0, h["deep"] / 2 + (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5.6), h["yaw"])
        p = np.array((h["at"][0] + d[0], h["at"][1] + d[2]))
        y = level(p, 3)
        if seats < 5 and v.free(p, 4.8) and max(y) - min(y) < 1.4:
            kit.place("BW_BENCH", *p, h["yaw"] + 180, y=min(y) + 0.25)
            v.take(p, 4.8)
            skirts.append((p, 4.2, 5))
            seats += 1

    # Loose stones along the ways people walk, and grass at the foot of everything: each piece on the land itself, in one mesh.
    paths, pick, base = Shape(), np.random.default_rng(22), np.array([m[0], high, m[1]])

    def lay(p, size):
        if v.off_road(p) > 0.6 and v.off_house(p) > 0 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > d - 3 for q, d in v.used):
            y = ground(*p)
            tip = max(abs(ground(p[0] + e, p[1]) - y) + abs(ground(p[0], p[1] + e) - y) for e in (-1, 1))
            if tip < 0.9 and len(paths.faces) < 6000:
                stone(paths, np.array([p[0], y - 0.55, p[1]]) - base, (size * pick.uniform(0.9, 1.4), 0.72 + 0.12 * tip, size), (STONE, WALLS[3], WALLS[0])[pick.integers(3)], pick, 7, pick.uniform(0, 180), 0.75)
    ends = [np.array(h["at"]) + np.array(turn((0, 0, h["deep"] / 2 + 6), h["yaw"]))[[0, 2]] for h in v.plan["lots"] if h["kind"] in ("shop", "inn")]
    ends += [w for w, _ in pools[:1]] + [np.array(v.tower["at"])] + ([fallen] if fallen is not None else [])
    for e in ends:
        d = e - m
        long = float(np.hypot(*d))
        d, n = d / long, np.array([-d[1], d[0]]) / long
        bend = pick.uniform(-5, 5)
        for s in np.arange(v.reach + 1.5, min(long, 170), 2.9):
            u = (s - v.reach) / max(long - v.reach, 1)
            for side in (-1.3, 1.4):
                if pick.random() < 0.82:
                    lay(m + d * s + n * (bend * math.sin(math.pi * u) + side + pick.uniform(-0.6, 0.6)), pick.uniform(1.5, 2.4))
    for k in range(60):  # round the tower's foot
        lay(np.array(v.tower["at"]) + np.array(on(137.5 * k, 17.2 + 5 * pick.uniform(0, 1) ** 2))[[0, 2]], pick.uniform(1.2, 2.4))
    kit.mesh("BW_PATHS", paths, solid=False)
    kit.place("BW_PATHS", m[0], m[1], y=high)
    tufts = Shape()
    skirts.append((np.array(v.tower["at"]), 16.6, 26))
    for w, far, count in skirts:
        for k in range(count):
            p = w + np.array(on(360 * k / count + pick.uniform(-14, 14), far + pick.uniform(-0.2, 1.8)))[[0, 2]]
            if v.off_road(p) > 0.8 and v.off_house(p) > 0 and not (w is skirts[-1][0] and np.dot(p - w, m - w) / np.hypot(*(p - w)) / np.hypot(*(m - w)) > 0.9):
                grass(tufts, np.array([p[0], ground(*p) - 0.1, p[1]]) - base, pick.uniform(0.9, 2.3), 1.5, 7, int(pick.integers(9999)), pick.random() < 0.35)
    kit.mesh("BW_TUFTS", tufts, solid=False)
    kit.place("BW_TUFTS", m[0], m[1], y=high)
    print("LAMPS", len(lamps), "SEATS", seats, flush=True)
    kit.free(*(k for k in kit.meshes if k not in ("BW_LAMP", "BW_BENCH", "BW_WALL")))  # heights are worked out above

    t, eye = np.array(v.tower["at"]), floor + 6
    way = (t - m) / np.hypot(*(t - m))
    side = np.array([-way[1], way[0]])
    see = lambda name, p, y, q, h: kit.view(name, (p[0], y, p[1]), (q[0], h, q[1]))  # noqa: E731
    see("1_tower", m - way * 22 - side * 6, eye + 1, t, floor + 37)
    see("2_door", t - way * 37 + side * 10, eye, t, floor + 13)
    see("3_room", t - way * 10.5 + side * 3.5, floor + 6.4, t + way * 9 - side * 3, floor + 7.5)
    see("4_terrace", t + way * 9.0 - side * 6.5, floor + RISE + 5.5, t - way * 5, floor + RISE + 21)
    see("5_court", m - way * 80 + side * 10, high - 0.5, m, high + 6)
    if pools:
        p, q = pools[0][0], pools[1][0]
        d = (q - p) / np.hypot(*(q - p))
        e = np.array([-d[1], d[0]])
        c = q + d * 14 + e * 38
        see("6_cisterns", c, max(ground(*c) + 6, pools[1][1] + 7), (p + q) / 2 + d * 5, pools[1][1] + 9)
    turf = next(p["at"] for p in kit.placements if p["mesh"] == "BW_HELD_TURF")
    c = np.array([turf[0], turf[2]])
    a = math.radians(next(p["yaw"] for p in kit.placements if p["mesh"] == "BW_HELD_TURF"))
    c2 = c + np.array([math.sin(a + 0.35), math.cos(a + 0.35)]) * 27
    see("7_turf", c2, ground(*c2) + 6, c, turf[1] + 5)
    if fallen is not None:
        d = (m - fallen) / np.hypot(*(m - fallen))
        c = fallen + d * 21 + np.array([-d[1], d[0]]) * 10
        see("8_fallen", c, ground(*c) + 6, fallen, ground(*fallen) + 4)
    way_, half = v.roads[0]
    p, q = way_[len(way_) * 7 // 10], way_[len(way_) // 5]
    see("9_road", p, ground(*p) + 6, q, ground(*q) + 14)
    if yard is not None:
        d = (m - yard) / np.hypot(*(m - yard))
        c = yard + d * 15 + np.array([-d[1], d[0]]) * 4
        see("yard", c, ground(*c) + 6, yard, ground(*yard) + 4)
    see("above", m - way * 130 + side * 100, floor + 100, (m + t) / 2, floor + 10)
    kit.finish()


if __name__ == "__main__":
    main()
