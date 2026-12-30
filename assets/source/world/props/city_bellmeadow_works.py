"""Bellmeadow's common ground: the bell tower, the paved court at the middle, two cisterns, resonators on their frames, lamps, field walls.
The houses are city_bellmeadow_houses.py.

A hill town that one note tore apart. The greatest bell ever cast burst over its square, and its shell hangs where it broke: plates of
green metal between eight fangs, over the stumps of the claws that bore it. Its tower was a tuning fork, two prongs of bronze that stand
taller than anything in the town; the wall between them came off and never fell, because the bell inside, which has no clapper and no
ringer, still sounds. The same is done by hand elsewhere: a dark bell slung low between horns, and under it a slab that hangs in the air and
does not move. Lines of light, thin as wire, show where the sound is.

Positions come from continent/bellmeadow.json. Models face +Z; y = 0 is the ground a piece stands on, or the point it hangs from. In parts of
a circle an angle of 0 is +Z and 90 is +X, as a yaw turns.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import build_land  # noqa: E402
import fittings as ft
from build_land import paving  # noqa: E402
from palettes import TOWNS, WARM
from cover_tools import blob, tuft
from sculpt_tools import curve, mix, stone, tine, tube
from town_wayhaven import lathe, shade

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
C = TOWNS["bellmeadow"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (C[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
(GREEN_LEAD, LEAD, _, SLATE), (OXBLOOD, RUST) = C["ROOFS"], C["ACCENT"]
STONE, WALLS = 0x595E69, (0x7A747B, 0x566468, 0x6F655C, 0x4B4F5B)  # scorched stone: ash, sea-dark, bone, near black
BRONZE, VERDIGRIS, IRON = 0x6E5430, 0x4F8573, 0x2C3036
PRONG, BRIGHT, PLATE = 0x96703A, 0xDDB868, 0x31353F  # forks, fangs and horns, their worn edges, and black plate
MOSS, GRASS, GRASS2, HEATHER, SOIL, WATER = 0x4C6148, 0x5A9474, 0x7C9A66, 0x75657F, 0x4A3F33, 0x2F4A50
COURT = 31.0  # the flat middle
LANDING, TREAD, DROP = 9.0, 2.4, 1.1  # the ring round it for seats and frames, then each step down
HALL = 13.0  # half the width the tower was drawn for
RISE = 19.4  # the terrace over the tower's room
FRONT, SHOP_FRONT, SIDE = 14, 26, 4  # what stays clear before a door, before a counter and beside a house
VAULT, SPRING, CROWN, EYE = 28.6, 17.5, 24.0, 7.4  # the fallen hall's dome: its radius, where it began, its rise, the opening at its top
COPING, YARD = 0x7A623C, 0.86  # what tops a yard wall, and how much darker than a house such a wall is
EARTH = 0x5A4A38  # what an old wall takes on from the ground
LAMP = 6.2  # how high the light of a street lamp stands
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
        return mix(BRONZE, VERDIGRIS, 0.12 + 0.62 * streak[k] * min(1, 0.35 + y) + 0.35 * (y < 0.1) + worn[i, k]) if y < 0.93 else tone(BRIGHT, 0.08)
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
    """A claw that grips the tower and rises past its terrace; the origin is the tower's middle."""
    s = Shape().add(tine([on(0, 17.6, -7), on(0, 17.0, 0), on(0, 15.6, 9), on(0, 15.5, 17), on(0, 16.8, 24), on(0, 19.2, 31)], [2.5, 2.3, 1.9, 1.6, 1.2, 0.06], PRONG, BRIGHT, 6, steps=4, worn=0.22))
    for y, r, w in ((3.2, 16.5, 2.5), (12.6, 15.4, 2.1)):  # and what binds it to the wall
        s.hull([(x * w, y + h, z) for x in (-1, 1) for h, z in ((0, 13.4), (0, r + w * 0.75), (1.1, r + w * 0.6), (1.1, 13.4))], tone(PLATE))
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
    """One of the fork's two prongs: a blade of bronze out of a broken collar of wall. The bell's beam goes through both. The origin is the
    tower's middle, and the prong is on +Z."""
    s = masonry((-27, 27), (11.4, 15.1), (RISE - 0.35, RISE + 8.5), seed, 0.5, (9, 9), 2.4, 0.0)
    s.add(masonry((-21, 19), (11.6, 14.9), (RISE + 8.5, RISE + 13), seed + 1, 0.7, (6, 9), 2.2))
    rows = ((RISE - 0.3, 13.2, 1.9, 5.7), (30, 13.5, 1.9, 5.0), (43, 13.8, 1.8, 4.5), (high + 4.6, 14.0, 1.8, 4.2), (66, 14.6, 1.6, 3.7), (76, 15.7, 1.3, 2.9), (86, 17.4, 0.9, 1.8), (95, 19.8, 0.12, 0.2))
    cut = ((0, 1.35), (0.62, 0.8), (1, 0.05), (0.7, -0.75), (-0.7, -0.75), (-1, 0.05), (-0.62, 0.8))
    pts = [(u * w, y, r + v * d) for y, r, d, w in rows for u, v in cut]
    n, m = len(cut), len(rows)
    look = (1.12, 0.9, 0.72, 0.6, 0.74, 0.96, 1.2)
    faces = [(i * n + k, i * n + (k + 1) % n, i * n + n + (k + 1) % n, i * n + n + k) for i in range(m - 1) for k in range(n)]
    pick = np.random.default_rng(seed)
    s.poly(pts, faces, [shade(BRIGHT if i > m - 3 else mix(PRONG, VERDIGRIS, 0.5 * pick.random() ** 2 * (i < 4)), look[k]) for i in range(m - 1) for k in range(n)])
    for y, r, d, w in ((31.5, 13.55, 2.2, 5.3), (44.5, 13.85, 2.1, 4.8), (62.5, 14.35, 1.95, 4.2)):  # the bands it was forged in
        s.hull([(u * w, y + h, r + v * d) for u, v in cut for h in (0, 1.1)], tone(PLATE))
        s.hull([(u * (w + 0.12), y + h, r + v * (d + 0.12)) for u, v in cut for h in (0.42, 0.68)], BRIGHT)
    return s


BEAM = 54.3


def bell_frame():
    """The two beams across the piers, and the irons the great bell hangs from."""
    s = Shape()
    for z in (-1.5, 1.5):
        a, b = (-16.2, BEAM, z), (16.4, BEAM, z)
        timber(s, a, b, 1.9, 2.8, PLATE, 0.35, 3)
        for t in (0.08, 0.36, 0.64, 0.92):
            strap(s, a, b, t, 1.95, 3.0, 0.8)
    for x in (-10.5, 10.5):  # what they rest on, wedged level
        s.box((x * 1.24, BEAM - 1.9, 0), (4.0, 0.9, 6.4), shade(PLATE, 0.8))
        for z in (-1.5, 1.5):
            s.hull([(x + d, h, z + e) for d in (-0.6, 0.6) for h, e in ((BEAM - 1.5, -1.3), (BEAM - 1.5, 1.3), (BEAM - 1.1, 1.3))], shade(PLATE, 1.2))
    timber(s, (-4.6, BEAM + 2.3, 0), (4.6, BEAM + 2.3, 0), 3.0, 1.9, shade(PLATE, 0.85), seed=2)  # the headstock
    for x in (-3.2, 0, 3.2):
        for z in (-1, 1):
            s.beam((x, BEAM + 3.2, z * 1.9), (x * 0.6, BEAM - 4.2, z * 1.0), 0.42, PRONG, 6)
        s.box((x, BEAM + 3.35, 0), (0.7, 0.35, 4.6), PRONG)
    s.box((0, BEAM - 4.2, 0), (5.2, 0.6, 2.8), PRONG)
    return s


def hung_tower():
    """The top of the tower, as it came apart: pieces of wall, the ring beam and the roof, each a little off its place."""
    s = Shape()
    for k, (a, wide, y, high, out, pitch, roll) in enumerate(((0, 40, 58.2, 6.6, 1.0, -5, 4), (46, 34, 57.4, 7.2, 0.3, 3, -3), (133, 38, 58.4, 5.8, 0.9, -4, -5), (180, 36, 57.2, 7.0, 0.4, 4, 3),
                                                              (227, 34, 58.8, 5.8, 1.3, -6, -2), (313, 38, 57.2, 6.6, 0.2, 2, 4))):
        one = masonry((-wide / 2, wide / 2), (10.4, 13.2), (0, high), 60 + k, 0.34, high=1.95)
        one.verts = [(x, h, z - 11.8) for x, h, z in one.verts]
        s.add(tilt(one, on(a, 11.8 + out, y), a, pitch, roll))
    for k, (a, y, wide, high, pitch, roll) in enumerate(((20, 28, 24, 4.6, -8, 7), (158, 37, 26, 5.2, 6, -9), (205, 30, 20, 4.6, -5, 12), (338, 41, 22, 5, 7, -8), (14, 47.6, 20, 4.4, -4, -6))):
        one = masonry((-wide / 2, wide / 2), (12.2, 14.4), (0, high), 80 + k, 0.4, high=1.9)
        one.verts = [(x, h, z - 13.3) for x, h, z in one.verts]
        s.add(tilt(one, on(a, 14.2 + 0.6 * (k % 3), y), a, pitch, roll))
    pick = np.random.default_rng(5)
    for k in range(34):  # single stones, thick near the breaks
        a, y = pick.choice((42, 138, 222, 318)) + pick.normal(0, 12), pick.uniform(24, 58)
        w = pick.uniform(0.8, 1.9)
        s.box(on(a, pick.uniform(12.4, 16.6), y), (w * 1.5, w, w * 1.1), aged(), pick.uniform(0, 90), pick.uniform(-25, 25), pick.uniform(-25, 25), 0.88)
    return s


def petal(s, a, form, thick, color, rough=0.0, seed=0, n=3):
    """A piece of a cast bell between two angles: form is (radius, height) from its lip up. Its edges are where it tore."""
    pick, rows = np.random.default_rng(seed), []
    for i, (r, y) in enumerate(form):
        e = [pick.uniform(-1, 1) * rough * (0 < i < len(form) - 1) for _ in (0, 1)]
        rows.append([(a[0] + e[0] + (a[1] + e[1] - a[0] - e[0]) * k / n, r, y - (pick.uniform(0, rough * 0.25) if i == 0 else 0)) for k in range(n + 1)])
    pts = [on(t, r - d, y) for d in (0, thick) for row in rows for t, r, y in row]
    m, half = n + 1, len(form) * (n + 1)
    faces, cols = [], []
    for i in range(len(form) - 1):
        for k in range(n):
            p = i * m + k
            faces += [(p, p + 1, p + m + 1, p + m), (half + p + 1, half + p, half + p + m, half + p + m + 1)]
            cols += [color(i, k), shade(BRONZE, 0.5)]
        p, q = i * m, i * m + n
        faces += [(half + p, p, p + m, half + p + m), (q, half + q, half + q + m, q + m)]
        cols += [BRIGHT if i % 2 else PRONG] * 2
    for k in range(n):
        q = (len(form) - 1) * m + k
        faces += [(k + 1, k, half + k, half + k + 1), (q, q + 1, half + q + 1, half + q)]
        cols += [BRIGHT, shade(PRONG, 0.8)]
    return s.poly(pts, faces, cols)


def hung_roof():
    """The tower's crown, cast like a bell and burst like one: petals that stand apart, two of them gone, and the horns that held it."""
    s, pick = Shape(), np.random.default_rng(9)
    form = [(11.8, 0), (11.2, 1.0), (10.3, 3.2), (9.2, 6.4), (8.6, 9.6), (7.4, 12.8), (5.0, 15.0), (2.4, 15.8)]
    for k in range(8):
        a = 45 * k + 22.5
        if k == 6:
            continue
        one, w = Shape(), pick.uniform(0, 1, 8)
        petal(one, (a - 20.5, a + 20.5), form if k != 3 else form[3:], 0.55, lambda i, j: tone(mix(BRONZE, VERDIGRIS, 0.25 + 0.6 * w[(i + j) % 8] ** 2), 0.05), 3.0, k)  # noqa: B023
        away = pick.uniform(0.0, 0.5) if k not in (3, 5, 7) else 1.2
        s.add(tilt(one, on(a, away, pick.uniform(-0.5, 0.5) + (2.2 if k == 3 else 0)), 0, pick.uniform(-3, 3), pick.uniform(-3, 3)))
    for k in range(4):
        a = 90 * k + 45
        s.add(tine([on(a, 6.8, 12.6), on(a, 5.6, 16.4), on(a, 5.2, 20.0), on(a, 6.6, 25.0)], [0.7, 0.75, 0.6, 0.04], PRONG, BRIGHT, 5, worn=0.3))
    lathe(s, (0, 15.4, 0), [(1.6, -0.5), (6.2, -0.5), (6.5, 0.2), (6.0, 1.0), (2.0, 1.2), (1.6, -0.5)], lambda i, k: PLATE if i != 1 else BRIGHT, 16)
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
def shell(a, t, out=0.0):
    """A point of the dome: angle round it, angle up it, and how far outside its inner face."""
    r, y = VAULT * math.cos(math.radians(t)) + 3.4 * max(0.0, 1 - t / 24) ** 2, CROWN * math.sin(math.radians(t))  # its lip flares
    n = np.array((r / VAULT ** 2, y / CROWN ** 2))
    n /= np.linalg.norm(n)
    return np.array(on(a, r + n[0] * out, SPRING + y + n[1] * out))


def vault_stone(s, a, t, thick, color, moved=(0, 0, 0), roll=0.0, c=0.3):
    """One block cut for the dome, its outer edges worn; moved is how far it had come when it stopped."""
    one, e, f = Shape(), math.degrees(c / (VAULT * math.cos(math.radians(sum(t) / 2)))), math.degrees(c / VAULT)
    pts = [shell(x, y, 0) for x in a for y in t] + [shell(x, y, thick - c) for x in a for y in t]
    pts += [shell(x + (e if x == a[0] else -e), y + (f if y == t[0] else -f), thick) for x in a for y in t]
    mid = np.mean(pts, 0)
    one.hull([p - mid for p in pts], color)
    for i, face_ in enumerate(one.faces):  # what looks down and in lies in its own shadow
        p = np.mean([one.verts[j] for j in face_], 0)
        if np.dot(p, mid - np.array((0, SPRING - 6, 0))) < 0:
            one.colors[i] = shade(color, 0.5)
    v = Shape._set(one.verts, (0, 0, 0), 0, roll * 0.7, roll)
    one.verts = [tuple(p + mid + np.array(moved)) for p in v]
    return s.add(one)


def fang(s, a, t0, t1, away=(0, 0, 0), roll=0.0, tips=(False, False)):
    """A piece of one of the shell's eight fangs, from t0 up to t1. An end that is a tip runs out to a point; any other was broken."""
    one, cut = Shape(), ((0, 3.3), (0.75, 2.2), (1, 0.4), (0.7, -0.9), (-0.7, -0.9), (-1, 0.4), (-0.75, 2.2))
    ts = np.linspace(t0, t1, max(3, round((t1 - t0) / 9) + 1))
    n, m, pts = len(cut), len(ts), []
    for i, t in enumerate(ts):
        k = 0.06 if (i == 0 and tips[0]) or (i == m - 1 and tips[1]) else 1.0
        for u, v in cut:
            half = math.degrees(1.75 * k / (VAULT * math.cos(math.radians(t))))
            pts.append(shell(a + u * half, t + (0 if k < 1 else (i in (0, m - 1)) * 1.6 * u), 0.9 + (v - 0.9) * k))
    look = (1.1, 0.88, 0.7, 0.52, 0.7, 0.92, 1.16)
    mid = np.mean(pts, 0)
    faces = [(i * n + k, i * n + (k + 1) % n, i * n + n + (k + 1) % n, i * n + n + k) for i in range(m - 1) for k in range(n)]
    cols = [shade(BRIGHT if (i == 0 and tips[0]) else mix(PRONG, VERDIGRIS, 0.35 * ((i * 5 + int(a)) % 3 == 0)), look[k]) for i in range(m - 1) for k in range(n)]
    one.poly([p - mid for p in pts], [*faces, tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))], [*cols, BRIGHT, BRIGHT])
    v = Shape._set(one.verts, (0, 0, 0), 0, roll * 0.7, roll)
    one.verts = [tuple(p + mid + np.array(away)) for p in v]
    return s.add(one)


def vault(torn):
    """The great bell that burst over the square, and never came down. Eight fangs and the plates between them, a hand apart, and on the side
    `torn` flung wide. Two meshes: the fangs, and what lay between. y = 0 is the square."""
    ribs, web, pick = Shape(), Shape(), np.random.default_rng(61)
    top = math.degrees(math.acos(EYE / VAULT))
    wound = lambda a: max(0.0, 1 - abs((a - torn + 180) % 360 - 180) / 62)  # noqa: E731
    for k in range(8):
        a, w = 45 * k + 22.5, wound(45 * k + 22.5)
        if w < 0.3:
            fang(ribs, a, -5, top - 1, tips=(True, False))
            continue
        for t0, t1, out, down in ((-3, 16, 1.0, 1.0), (22, 40, 0.55, 0.5), (45, top - 1, 0.0, 0.0)):
            away = np.array(on(a, 1)) * w * 8 * out + (0, -w * 4 * down, 0)
            fang(ribs, a, t0, t1, away, w * out * pick.uniform(18, 34) * pick.choice((-1, 1)), (t0 < 0, False))
    rows = np.linspace(1, top - 3, 8)
    streak = pick.uniform(0, 1, 40)
    for i, (t0, t1) in enumerate(zip(rows, rows[1:])):
        r = VAULT * math.cos(math.radians((t0 + t1) / 2))
        rib = math.degrees(2.1 / r)
        for k in range(8):
            a0, a1 = 45 * k + 22.5 + rib, 45 * k + 67.5 - rib
            n = max(1, round(math.radians(a1 - a0) * r / 6.2))
            for j in range(n):
                p, q = a0 + (a1 - a0) * j / n, a0 + (a1 - a0) * (j + 1) / n
                w, e = wound((p + q) / 2), math.degrees(0.12 / r)
                if pick.random() < 0.05 + 0.6 * w + 0.12 * (i == 0):
                    continue
                away = np.array(on((p + q) / 2, 1)) * (w * pick.uniform(2, 11) + pick.uniform(-0.3, 0.5)) + (0, pick.uniform(-0.3, 0.3) - w * pick.uniform(0, 6), 0)
                green = 0.2 + 0.7 * streak[int((p + q) / 2 % 360 / 9)] ** 1.5
                c = tone(BRIGHT, 0.08) if i == 0 else tone(mix(BRONZE, VERDIGRIS, green), 0.08)
                vault_stone(web, (p + e, q - e), (t0 + 0.25, t1 - 0.25), 1.5 if i == 0 else pick.uniform(0.7, 1.0), c, away, w * pick.uniform(-40, 40) + pick.uniform(-2, 2), 0.18)
    # the ring at the crown, in bronze, and the chains that the bell hangs by
    y = SPRING + CROWN * math.sin(math.radians(top))
    lathe(ribs, (0, y, 0), [(EYE - 1.2, -0.7), (EYE + 1.0, -0.7), (EYE + 1.3, 0.2), (EYE + 0.9, 1.5), (EYE - 0.8, 1.7), (EYE - 1.3, 0.8), (EYE - 1.2, -0.7)], lambda i, k: mix(BRONZE, VERDIGRIS, pick.uniform(0.1, 0.7)), 24)
    for k in range(4):
        chain(ribs, on(90 * k + 45, EYE - 0.4, y - 0.4), on(90 * k + 45, 1.6, y - 4.4), 0.62)
    return ribs, web, y - 6.2


def vault_foot(high, seed):
    """What is left of a claw that bore the great bell: a stump of bronze out of a block of black stone, leaning in. Cover for one or two."""
    s, pick = Shape(), np.random.default_rng(seed)
    s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for y, w in ((-3, 3.2), (1.0, 3.1), (1.5, 2.7))], WALLS[3])
    s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for y, w in ((1.5, 2.45), (2.5, 2.3), (2.9, 2.0))], PLATE)
    whole = high > 6
    path = [(0, 2.4, 0.3), (0, 0.45 * high, 0.7), (0, 0.8 * high, 0.1), (0, 1.12 * high, -1.4), (0, 1.35 * high, -3.0)][: 5 if whole else 3]
    s.add(tine(path, [1.95, 1.8, 1.45, 0.9, 0.05][: len(path)], mix(PRONG, VERDIGRIS, 0.12), BRIGHT, 7, worn=0.25 if whole else 0.12))
    y = 0.42 * high
    lathe(s, (0, y, 0.68), [(1.7, 0), (2.15, 0), (2.15, 0.7), (1.7, 0.7)], PLATE, 7)
    for k in range(3):  # splinters of it, that know where they belong
        if not whole:
            s.add(tilt(Shape().hull([(0, 1.4, 0), (0.6, -0.4, 0.2), (-0.5, -0.5, 0.3), (0.1, -0.7, -0.5)], PRONG), (pick.uniform(-0.8, 0.8), 1.15 * high + 1.5 * k, -0.4 - 0.7 * k), 100 * k, 12, -15))
    return s


def lamp_light():
    s = Shape()
    return s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for y, w in ((0.05, 0.36), (0.5, 0.46), (1.3, 0.3), (1.65, 0.04))], WARM)


def roof_slates(s, x, back, front, rows, cols, seed=1):
    """A lean-to's lapped slates between two points (z, y), over boards."""
    pick = np.random.default_rng(seed)
    (z0, y0), (z1, y1) = front, back
    for i in range(rows):
        t0, t1 = i / rows, min(1, (i + 1.15) / rows)
        cuts = np.linspace(x[0], x[1], cols + 1) + np.array([0, *pick.uniform(-0.3, 0.3, cols - 1), 0]) + (0.35 * (i % 2) if i else 0)
        for a, b in zip(cuts, cuts[1:]):
            h, c = pick.uniform(0.16, 0.3), tone((LEAD, SLATE, LEAD)[pick.integers(3)], 0.09)
            s.hull([(q, y, z) for q in (a + 0.04, b - 0.04) for z, y in ((z0 + (z1 - z0) * t0, y0 + (y1 - y0) * t0 + h), (z0 + (z1 - z0) * t0, y0 + (y1 - y0) * t0), (z0 + (z1 - z0) * t1, y0 + (y1 - y0) * t1 + 0.03))], c)
    s.hull([(q, y + e, z) for q in x for z, y in (front, back) for e in (-0.28, -0.04)], shade(WOOD, 0.75))


def shed():
    """A lean-to on two stone posts: cut wood on one side, a bench and its tools on the other."""
    s, pick = Shape(), np.random.default_rng(70)
    for x in (-5.6, 5.6):
        warm = mix(COPING, STONE, 0.45)
        for y0, y1, a, b, c in ((-2.5, 1.1, 1.3, 1.2, shade(warm, 0.72)), (1.15, 3.6, 0.92, 0.88, shade(warm, 0.86)), (3.65, 6.3, 0.9, 0.84, shade(warm, 0.92)), (6.35, 7.4, 0.85, 1.2, warm)):
            s.hull([(x + e * w, y, 5.6 + f * w) for e in (-1, 1) for f in (-1, 1) for y, w in ((y0, a), (y1, b))], tone(c, 0.05))
        timber(s, (x, 7.9, 0.2), (x, 7.5, 6.4), 0.7, 0.8, shade(WOOD, 0.85), seed=3)
        timber(s, (x * 0.99, 5.2, 5.6), (x * 0.62, 7.6, 5.6), 0.55, 0.55, shade(WOOD, 0.8), seed=4)
    timber(s, (-6.6, 7.9, 5.6), (6.6, 7.9, 5.6), 0.9, 0.9, WOOD, 0.1, 5)
    for x in (-3.4, 0, 3.4):  # rafters, seen from under the eaves
        s.beam((x, 7.95, 0.3), (x, 6.6, 6.6), 0.4, shade(WOOD, 0.8), 4)
    for x in (1.4, 2.5, 3.6, 4.7):  # what the bench is for, hung on a board behind it
        s.beam((x, 4.0, 0.75), (x + 0.1, 5.9, 0.75), 0.16, shade(WOOD, 1.2), 5)
        s.box((x, 4.0, 0.8), (0.75, 0.5, 0.2), IRON)
    s.box((3.0, 5.0, 0.5), (4.8, 2.9, 0.25), shade(WOOD, 0.75))
    for x in (-5.6, 0.75, 5.6):  # posts along the wall, and the plate the rafters lie on
        s.beam((x, -2.0, 0.35), (x, 8.0, 0.35), 0.6, shade(WOOD, 0.7), 4)
    s.beam((-6.4, 8.05, 0.35), (6.4, 8.05, 0.35), 0.7, shade(WOOD, 0.9), 4)
    roof_slates(s, (-7.0, 7.0), (0.0, 10.4), (6.9, 8.4), 4, 7)
    for j in range(5):
        for i in range(6 - j % 2):
            s.cylinder((-5.0 + 0.95 * i + 0.47 * (j % 2), 0.45 + 0.8 * j, 0.6), 0.46, 3.0 + pick.uniform(-0.2, 0.4), tone(shade(WOOD, 1.15), 0.16), 7, pitch=90)
    ft.workbench(s, (3.2, 0.0, 1.9), 4.6, color=shade(WOOD, 1.25))
    lathe(s, (1.0, 0, 4.4), [(0.8, 0), (1.0, 0.8), (1.0, 1.8), (0.82, 2.6), (0.7, 2.55), (0.7, 2.2), (0.02, 2.2)], lambda i, k: DEEP if i > 4 else tone(WOOD, 0.1), 12)
    for y in (0.5, 1.95):
        lathe(s, (1.0, 0, 4.4), [(0.9, y - 0.02), (1.05, y), (1.05, y + 0.22), (0.9, y + 0.24)], IRON, 12)
    return s


def stock():
    """Slabs cut to mend the vault, stacked and leaning, and one that will not lie down: it hangs over the pile, level and still."""
    s, pick = Shape(), np.random.default_rng(71)
    y = -0.8
    for k, (w, h, d) in enumerate(((7.6, 1.9, 4.2), (6.9, 1.2, 3.8), (7.1, 1.1, 3.6))):
        stone(s, (-1.6 + pick.uniform(-0.4, 0.4), y, 2.6), (w, h, d), aged(3 + k), pick, 14, pick.uniform(-5, 5), 0.25)
        y += h
        for x in (-2, 2):
            s.box((x - 1.6, y + 0.12, 2.6), (0.4, 0.24, 3.4), shade(WOOD, 0.9))
        y += 0.22
    s.add(tilt(held(3.1, 1.3, 44, WALLS[0], 9, 1.25), (-1.4, y + 2.6, 2.6), 12))
    for k, x in enumerate((3.6, 4.5, 5.3)):  # leaning against the wall
        s.add(tilt(Shape().box((0, 2.9, 0), (3.4 - 0.4 * k, 6.4 - 0.8 * k, 0.55), aged(4)), (x, -0.4, 1.0 + 0.8 * k), 6 * k - 6, -11))
    return s


def oven():
    """The yard's bread oven: a battered drum of stone with a deep mouth, its flue and its table."""
    s = Shape()
    lathe(s, (0, 0, 3.6), [(4.3, -3), (4.0, 0.5), (3.7, 2.6), (3.75, 2.9), (3.4, 4.6), (2.5, 6.2), (1.3, 7.1), (1.05, 10.8), (1.35, 11.0), (1.35, 11.5), (0.8, 11.6), (0.7, 10.0), (0.02, 10.0)], lambda i, k: DEEP if i > 9 else tone(shade(mix(COPING, STONE, 0.35 if i > 2 else 0.6), 0.78 if i > 2 else 0.6), 0.06), 14)
    for q in (-1, 1):  # the mouth: two jambs, an arch of cut stones and a sloping hood that throws the smoke back
        s.hull([(q * x, y, z) for x in (1.3, 2.5) for y, z in ((1.2, 5.0), (1.2, 7.8), (3.0, 5.0), (3.0, 7.7))], tone(shade(COPING, 0.72), 0.05))
    cuts = np.linspace(0, math.pi, 8)
    for a, b in zip(cuts, cuts[1:]):
        s.hull([(math.cos(w) * r, 3.0 + math.sin(w) * r * 0.95, z) for w in (a + 0.02, b - 0.02) for r in (1.3, 2.5) for z in (5.0, 7.75)], tone(shade(COPING, 0.8), 0.09))
    s.hull([(x, y, z) for x, y, z in ((-2.7, 5.35, 4.6), (2.7, 5.35, 4.6), (-2.7, 5.35, 8.2), (2.7, 5.35, 8.2), (-2.7, 5.75, 8.2), (2.7, 5.75, 8.2), (-1.6, 7.0, 4.6), (1.6, 7.0, 4.6))], tone(shade(mix(COPING, STONE, 0.6), 0.8), 0.05))
    s.hull([(x, y, z) for x in (-3.0, 3.0) for y, z in ((-2, 5), (-2, 9.0), (1.0, 8.9), (1.25, 8.7), (1.25, 5))], tone(STONE, 0.05))
    s.poly([(-1.35, 1.27, 7.45), (1.35, 1.27, 7.45), *[(math.cos(w) * 1.35, 3.0 + math.sin(w) * 1.3, 7.45) for w in cuts]], [tuple(range(10))], 0x1D1C1C)
    for x in (-1.9, 0.4, 1.7):
        ft.loaf(s, (x, 1.26, 8.2), 20 * x, 0x9C6B3A)
    s.beam((3.4, -0.2, 8.4), (3.0, 8.4, 6.0), 0.2, WOOD, 5)
    return s.box((3.35, 0.7, 8.25), (0.9, 1.5, 0.16), IRON, pitch=-16)


def well():
    """A well under a stone too heavy for any roof: it hangs over the shaft, and the rope goes up into it."""
    s, r = Shape(), 2.9
    lathe(s, (0, 0, 4.2), [(r + 0.5, -3), (r + 0.35, 0.3), (r + 0.1, 2.2), (r - 0.9, 2.2), (r - 0.95, 0.4), (0.02, 0.35)], lambda i, k: DEEP if i > 3 else aged(1 + i), 16)
    cuts = np.linspace(0, 360, 10)
    for p, q in zip(cuts, cuts[1:]):
        for y0, y1, e in ((0.1, 1.3, 0.42), (1.3, 2.75, 0.34)):
            one = Shape()
            ashlar(one, (p + (12 if e > 0.4 else 0), q + (12 if e > 0.4 else 0)), (r - 1.0 if e < 0.4 else r - 0.2, r + e), (y0, y1), aged(y0 + 1), 0.2, e < 0.4)
            s.add(one, (0, 0, 4.2))
    stone(s, (0, 8.0, 4.2), (7.6, 1.7, 5.4), shade(mix(COPING, STONE, 0.5), 0.88), np.random.default_rng(47), 13, 8, 0.4)
    chain(s, (0, 8.2, 4.2), (0, 3.4, 4.2), 0.26)
    lathe(s, (0, 2.5, 4.2), [(0.55, 0), (0.7, 1.0), (0.6, 1.0), (0.5, 0.3), (0.02, 0.3)], lambda i, k: tone(WOOD, 0.08) if i < 2 else DEEP, 10)
    return s.hull([(x, y, z) for x in (-5.6, -3.4) for z in (1.6, 6.2) for y in (-1.5, 1.5)], aged(2)).hull([(x, 1.52, z) for x in (-5.2, -3.8) for z in (2.0, 5.8)] + [(-4.5, 1.3, 4)], DEEP)


def held_lintel():
    """The great stone over a yard's gate, as long as three men. Its piers stop a stud short of it and the chains that were to hold it are slack."""
    s, pick = Shape(), np.random.default_rng(52)
    cuts = (-8.2, -2.7, 3.1, 8.0)
    for a, b in zip(cuts, cuts[1:]):  # it cracked in three, and that changed nothing
        k = pick.uniform(-0.12, 0.12)
        s.hull([(x + e * q, y + k, z * (d - e_)) for x, e in ((a + 0.08, 1), (b - 0.08, -1)) for z in (-1, 1) for y, d, q, e_ in ((0, 1.5, 0.25, 0), (0.5, 1.9, 0, 0), (2.5, 1.8, 0, 0), (3.1, 1.3, 0.25, 0))], tone(WALLS[0], 0.08))
    for x in (-6.4, 6.4):
        s.hull([(x + e * 0.5, y, z) for e in (-1, 1) for y, z in ((-0.08, -1.6), (-0.08, 1.6), (0.5, -2.0), (0.5, 2.0), (2.5, -1.9), (2.5, 1.9), (3.2, -1.35), (3.2, 1.35))], IRON)
        chain(s, (x, 0.4, 2.0), (x * 0.98, -2.2, 1.7), 0.36)
    return s


def breach_stones():
    """Where a wall burst: its stones went up and have stayed there. y = 0 is the ground, +Z the way they went."""
    s, pick = Shape(), np.random.default_rng(53)
    for k in range(10):
        t = pick.uniform(0, 1)
        stone(s, (pick.uniform(-4.6, 4.6), 6.6 + 3.6 * t + pick.uniform(-0.6, 0.6), 0.5 + 6.0 * t), np.array((pick.uniform(1.3, 2.7), pick.uniform(0.9, 1.6), pick.uniform(1.1, 2.0))) * (1.2 - 0.4 * t), aged(8), pick, 7, pick.uniform(0, 180), 0.35)
    return s


def pillar(s, p, y0, y1, half, cap=True, dark=0.86):
    """A post in a wall, black stone under a cap of bronze that ends in a point; p is where it stands (x, z), y0 is below the ground."""
    x, z = p
    n = max(2, round((y1 - y0) / 3.4))
    for k in range(n):
        a, b = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n - 0.06
        w = [half * (1.18 - 0.18 * q / n) * rng.uniform(0.98, 1.03) for q in (k, k + 1)]
        s.hull([(x + e * q, y, z + f * q) for e in (-1, 1) for f in (-1, 1) for y, q in ((a, w[0]), (b, w[1]))], shade(aged(b - y1 + 6), dark))
    if cap:
        s.hull([(x + e * q, y1 + y, z + f * q) for e in (-1, 1) for f in (-1, 1) for y, q in ((0, half * 1.12), (0.3, half * 1.2), (0.7, half * 0.95))], PLATE)
        if half > 1.6:  # only a gate's posts carry a spike
            s.add(tine([(x, y1 + 0.5, z), (x, y1 + 2.0, z), (x, y1 + 5.4, z)], [half * 0.5, half * 0.42, 0.04], PRONG, BRIGHT, 5, worn=0.3))
        else:
            s.hull([(x + e * q, y1 + y, z + f * q) for e in (-1, 1) for f in (-1, 1) for y, q in ((0.7, half * 0.8), (1.15, half * 0.3))], tone(PRONG, 0.06))


def wall_run(s, line, land, high, base, wide=(1.75, 1.0), torn=False):
    """A leaning wall of big stones along a line of points (x, z), level by lengths and stepping with the hill, under broad copings. base is
    taken off every point. land gives the height of the ground. A torn wall has lost its copings, and each piece of it stands as high as it can."""
    for a, b in zip(line, line[1:]):
        a, b = np.array(a, float), np.array(b, float)
        far = np.linalg.norm(b - a)
        if far < 0.4:
            continue
        t, count = (b - a) / far, max(1, round(far / 7.6))
        n = np.array((-t[1], t[0]))
        slope = abs(land(*b) - land(*a)) / far
        if slope > 0.3:
            count = max(count, round(far / 4.0))
        if torn:
            count = max(count, round(far / 3.6))
        full = high
        for k in range(count):
            high = full * rng.choice((0.42, 0.62, 0.85, 1.0)) if torn else full
            p, q = a + (b - a) * k / count, a + (b - a) * (k + 1) / count
            spots = [land(*(p + (q - p) * u + n * w)) for u in (0, 0.5, 1) for w in (-1.6, 1.6)]
            low, top = min(spots) - 1.6, max(spots[2:4]) + high + rng.uniform(-0.25, 0.25)
            at = lambda u, y, w: tuple(np.array((p[0] + (q[0] - p[0]) * u + n[0] * w, y, p[1] + (q[1] - p[1]) * u + n[1] * w)) - base)  # noqa: E731, B023
            s.hull([at(u, y, e * w) for u in (0, 1) for e in (-1, 1) for y, w in ((low, wide[0]), (top, wide[1]))], shade(mix(aged(3), WALLS[3], 0.5), 0.66))
            long = np.linalg.norm(q - p)
            lean_ = lambda y: wide[0] + (wide[1] - wide[0]) * (y - low) / (top - low)  # noqa: E731, B023
            share = np.cumsum([0, *((0.42, 0.33, 0.25) if high > 4.4 else (0.58, 0.42) if high > 2.8 else (1.0,))])
            for e in (-1, 1):  # what shows of the stones, each side its own, the largest lowest
                line_ = share + np.array([0, *rng.uniform(-0.05, 0.05, len(share) - 2), 0])
                for row, (h0, h1) in enumerate(zip(line_, line_[1:])):
                    first = (0.0, 0.5, 0.25)[row] + rng.uniform(-0.12, 0.12)
                    m = max(1.4, long / (6.3 - 0.9 * row))
                    cuts = np.unique(np.clip([0.008, *((np.arange(0, math.ceil(m) + 1) + first) / m), 0.992], 0.008, 0.992))
                    for u0, u1 in zip(cuts, cuts[1:]):
                        if (u1 - u0) * long < 0.7:
                            continue
                        c, d, g = shade(mix(aged(row * 1.6 + 1), WALLS[3], 0.34 - 0.08 * row), YARD), rng.uniform(0.12, 0.42), 0.2 / long
                        y0, y1 = top - high - 0.5 + (high + 0.4) * h0 + 0.05, top - high - 0.5 + (high + 0.4) * h1 - 0.05
                        pts = [at(u0 + 0.05 / long, y0, e * (lean_(y0) - 0.1)), at(u1 - 0.05 / long, y0, e * (lean_(y0) - 0.1)), at(u1 - 0.05 / long, y1, e * (lean_(y1) - 0.1)), at(u0 + 0.05 / long, y1, e * (lean_(y1) - 0.1)),
                               at(u0 + g, y0 + 0.2, e * (lean_(y0) + d)), at(u1 - g, y0 + 0.2, e * (lean_(y0) + d)), at(u1 - g, y1 - 0.2, e * (lean_(y1) + d)), at(u0 + g, y1 - 0.2, e * (lean_(y1) + d))]
                        faces = [(4, 5, 6, 7), (3, 7, 6, 2), (0, 4, 7, 3), (5, 1, 2, 6)]
                        s.poly(pts, faces if e > 0 else [f_[::-1] for f_ in faces], [c, shade(c, 1.12), shade(c, 0.93), shade(c, 0.93)])
            if torn:  # the last stones, loose on its broken top
                for u in (0.3, 0.72)[: 1 + int(rng.random() < 0.5)]:
                    x, y, z = at(u, top - 0.15, 0)
                    s.rock((x, y + 0.3, z), (rng.uniform(1.5, 2.3), rng.uniform(0.8, 1.4), 1.8), shade(aged(4), 0.9), int(rng.integers(99)), 9)
                continue
            m = max(1, round(long / 3.9))
            for j in range(m):  # copings
                u0, u1, up = (j + 0.02) / m, (j + 0.98) / m, rng.uniform(-0.1, 0.16)
                s.hull([at(u, top + y_ + up, e * w) for u in (u0, u1) for e in (-1, 1) for y_, w in ((-0.2, wide[1] + 0.3), (0.2, wide[1] + 0.4), (0.95, 0.16))], tone(mix(COPING, PLATE, 0.75 * (j % 2)), 0.06))


def along(line, step):
    """Points along a line of (x, z), about `step` apart, each with the way it runs there."""
    for a, b in zip(line, line[1:]):
        a, b = np.array(a, float), np.array(b, float)
        far = np.linalg.norm(b - a)
        n = max(1, round(far / step))
        for k in range(n):
            yield a + (b - a) * k / n, a + (b - a) * (k + 1) / n, (b - a) / max(far, 1e-9)


def yard_wall(s, line, land, kind, high, base, clear):
    """One stretch of a yard's wall, in one of the four ways they are built up here. clear tells whether a point lies off the street."""
    o = np.array(base)
    if kind == "COURSED":
        wall_run(s, line, land, high, base)
    elif kind == "RAIL":  # a low stone foot, posts let into it, and two rails that a cart cannot break
        wall_run(s, line, land, 2.2, base, (1.6, 1.15))
        for p, q, t in along(line, 6.2):
            up = lambda w, h: (w[0] - o[0], land(*w) - o[1] + h, w[1] - o[2])  # noqa: E731
            s.beam(up(p, 1.0), up(p, high), 0.95, tone(PLATE, 0.08), 4)
            x, y, z = up(p, high)
            s.hull([(x + e * w, y + h, z + f * w) for e in (-1, 1) for f in (-1, 1) for h, w in ((0, 0.62), (0.3, 0.62), (2.2, 0.04))], tone(PRONG, 0.06))
            for h in (3.35, high - 0.55):
                s.beam(up(p, h), up(q, h), 0.6, tone(PRONG, 0.08), 4)
    elif kind == "TERRACE":  # broad and low, held up by buttresses, with a top to sit on
        wall_run(s, line, land, high, base, (2.3, 1.6))
        for p, q, t in along(line, 7.0):
            m, side = (p + q) / 2, np.array((-t[1], t[0]))
            for e in (-1, 1):
                if not clear(m + side * e * 4.2):
                    continue
                foot = land(*(m + side * e * 3.0)) - o[1]
                s.hull([(m[0] + t[0] * a + side[0] * e * d - o[0], y, m[1] + t[1] * a + side[1] * e * d - o[2]) for a in (-0.95, 0.95) for y, d in ((foot - 1.6, 1.2), (foot - 1.6, 4.0), (foot + 0.9, 3.7), (foot + high * 0.82, 1.9), (foot + high * 0.82, 1.2))], shade(aged(3), 0.84))
    else:  # burst long ago: cover for whoever kneels behind it
        wall_run(s, line, land, high, base, torn=True)
        for p, q, t in along(line, 6.0):
            side = np.array((-t[1], t[0])) * rng.choice((-1, 1))
            w = p + side * rng.uniform(2.9, 4.4)
            r = rng.uniform(1.2, 2.2)
            if not clear(w + side * 1.6):
                continue
            s.rock((w[0] - o[0], land(*w) - o[1] + 0.25 * r, w[1] - o[2]), (r * 1.4, r, r), shade(aged(2), 0.9), int(rng.integers(99)), 9)


def outline(field, xs, zs):
    """The lines along which a field on a grid is nought, each a chain of points."""
    links = []
    for i in range(len(zs) - 1):
        for j in range(len(xs) - 1):
            f = (field[i, j], field[i, j + 1], field[i + 1, j + 1], field[i + 1, j])
            if all(v > 0 for v in f) or all(v <= 0 for v in f):
                continue
            c, ends = ((xs[j], zs[i]), (xs[j + 1], zs[i]), (xs[j + 1], zs[i + 1]), (xs[j], zs[i + 1])), []
            for k in range(4):
                a, b = k, (k + 1) % 4
                if (f[a] > 0) != (f[b] > 0):
                    t = f[a] / (f[a] - f[b])
                    ends.append((round(c[a][0] + (c[b][0] - c[a][0]) * t, 3), round(c[a][1] + (c[b][1] - c[a][1]) * t, 3)))
            links += [(ends[n], ends[n + 1]) for n in range(0, len(ends) - 1, 2)]
    at, used, out = {}, set(), []
    for n, ab in enumerate(links):
        for p in ab:
            at.setdefault(p, []).append(n)
    for n in range(len(links)):
        if n in used:
            continue
        used.add(n)
        chain_ = list(links[n])
        for end in (-1, 0):
            while more := [k for k in at[chain_[end]] if k not in used]:
                used.add(more[0])
                a, b = links[more[0]]
                chain_.insert(len(chain_) if end else 0, b if a == chain_[end] else a)
        out.append(chain_)
    return out


def plain(line, off):
    """Fewer points, none of the old ones further than `off` from the new line."""
    p = np.array(line, float)
    if len(p) < 3:
        return p
    d = p[-1] - p[0]
    far = np.linalg.norm(d)
    away = np.abs(d[0] * (p[:, 1] - p[0, 1]) - d[1] * (p[:, 0] - p[0, 0])) / far if far > 1e-6 else np.hypot(*(p - p[0]).T)
    k = int(np.argmax(away))
    return np.vstack([plain(p[: k + 1], off)[:-1], plain(p[k:], off)]) if away[k] > off else p[[0, -1]]


class Yards:
    """Walls round the ground beside and behind the houses. They follow the streets' edges and run into the houses' own corners, so that
    neighbours share one yard. Every closed yard gets a way in from the street: a gate, and if it is large a breach at its other end."""
    GAP, REACH, WAY = 2.9, 15.0, 6.6  # from the paving; how far a yard goes from a house; half a gate's opening

    def __init__(self, v):
        self.v, lots_ = v, v.plan["lots"]
        at = np.array([h["at"] for h in lots_])
        self.xs, self.zs = (np.arange(math.floor(at[:, k].min() / 2) * 2 - 44, at[:, k].max() + 44, 2.0) for k in (0, 1))
        x, z = np.meshgrid(self.xs, self.zs)
        paving(*v.middle)
        self.paved = build_land._survey[0].paved(x.ravel(), z.ravel()).reshape(x.shape)
        self.house = np.min([self.off_lot(x, z, h) for h in lots_], 0)
        self.land = np.array([[ground(float(a), float(b)) if self.house[i, j] < 24 else 0.0 for j, a in enumerate(self.xs)] for i, b in enumerate(self.zs)])
        field = np.minimum(-self.paved - self.GAP, self.REACH - self.house)
        field = np.minimum(field, np.hypot(x - v.middle[0], z - v.middle[1]) - 64)
        for p, r in v.used:
            field = np.minimum(field, np.hypot(x - p[0], z - p[1]) - r - 1)
        self.field, self.lines, self.gates, self.breaches = field, [], [], []
        for line in outline(field, self.xs, self.zs):
            run, own = [], lambda p: min(float(self.off_lot(np.array(p[0]), np.array(p[1]), h)) for h in lots_)
            for p in [*line, None]:  # only what lies outside the houses' own ground
                if p is not None and own(p) > 0.4 and not self.before(p):
                    run.append(p)
                    continue
                far = np.hypot(*np.diff(np.array(run), axis=0).T).sum() if len(run) > 2 else 0
                if far > 60 or far > 11 and min(own(run[0]), own(run[-1])) < 2.6:  # no scrap that joins nothing
                    self.lines.append(plain(run, 1.3))
                run = []
        self.open()

    def before(self, p):
        """What lies before a house's front stays open."""
        for h in self.v.plan["lots"]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            if abs(x) < h["wide"] / 2 - 1 and h["deep"] / 2 < z < h["deep"] / 2 + (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5:
                return True
        return False

    @staticmethod
    def off_lot(x, z, h):
        a = math.radians(h["yaw"])
        dx, dz = x - h["at"][0], z - h["at"][1]
        u, w = np.abs(dx * math.cos(a) - dz * math.sin(a)) - h["wide"] / 2, np.abs(dx * math.sin(a) + dz * math.cos(a)) - h["deep"] / 2
        return np.hypot(np.maximum(u, 0), np.maximum(w, 0)) + np.minimum(np.maximum(u, w), 0)

    def look(self, grid, p):
        i, j = round((p[1] - self.zs[0]) / 2), round((p[0] - self.xs[0]) / 2)
        return grid[min(max(i, 0), len(self.zs) - 1), min(max(j, 0), len(self.xs) - 1)]

    def reached(self):
        """Every place one can walk to from the streets."""
        x, z = np.meshgrid(self.xs, self.zs)
        shut = self.house < 1.2
        for line in self.lines:
            for a, b in zip(line, line[1:]):
                d = b - a
                t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
                shut |= np.hypot(x - a[0] - d[0] * t, z - a[1] - d[1] * t) < 1.7
        been = (self.paved > 0) & ~shut
        while True:
            more = been.copy()
            for to, of in ((np.s_[1:], np.s_[:-1]), (np.s_[:-1], np.s_[1:]), (np.s_[:, 1:], np.s_[:, :-1]), (np.s_[:, :-1], np.s_[:, 1:])):
                more[to] |= been[of] & (self.land[to] - self.land[of] < 1.6)  # down any bank, up only what a person climbs
            more &= ~shut
            if (more == been).all():
                return been, shut
            been = more

    def cut(self, n, k, t):
        """Open wall n at the share t of its piece k."""
        line = self.lines.pop(n)
        a, b = line[k], line[k + 1]
        d = (b - a) / np.linalg.norm(b - a)
        p = a + (b - a) * t
        self.lines += [q for q in (np.vstack([line[: k + 1], p - d * self.WAY]), np.vstack([p + d * self.WAY, line[k + 1:]]))]
        return p, d

    def spots(self, need):
        """Where a way through would fit: a straight, level piece of wall."""
        for n, line in enumerate(self.lines):
            for k, (a, b) in enumerate(zip(line, line[1:])):
                far = np.linalg.norm(b - a)
                for t in np.arange(need / 2, far - need / 2 + 0.01, 2.0) / max(far, 1e-6):
                    p, d = a + (b - a) * t, (b - a) / far
                    m = np.array((-d[1], d[0]))
                    rise = np.ptp([ground(*(p + m * e + d * w)) for e in (-4, 0, 4) for w in (-4, 0, 4)])
                    yield n, k, t, p, m, rise

    def open(self):
        for _ in range(60):
            been, shut = self.reached()
            left = ~been & ~shut & (self.field > -2)
            best = None
            for need, steep in ((16.0, 2.6), (14.0, 4.5), (13.4, 7.0)):
                for n, k, t, p, m, rise in self.spots(need):
                    if rise > steep:
                        continue
                    for e in (-1, 1):
                        if self.look(left, p + m * e * 5) and self.look(been, p - m * e * 5):
                            score = rise * 2 + max(0, -self.look(self.paved, p - m * e * 5)) * 3 + abs(self.look(self.house, p) - 9) * 0.4
                            if best is None or score < best[0]:
                                best = (score, n, k, t, -m * e)
                if best:
                    break
            if not best:  # too short for a gate: the piece of wall that shuts the largest rest is left out
                rest = [(self.look(left, p_ + m_ * e * 5) and self.look(been, p_ - m_ * e * 5), far, n, k) for n, line in enumerate(self.lines) for k, (a, b) in enumerate(zip(line, line[1:]))
                        for far in [np.linalg.norm(b - a)] if far > 7 for p_, m_ in [((a + b) / 2, np.array((a[1] - b[1], b[0] - a[0])) / far)] for e in (-1, 1)]
                rest = [q[1:] for q in rest if q[0]]
                if not rest:
                    break
                _, n, k = min(rest, key=lambda q: abs(q[0] - 11))
                line = self.lines.pop(n)
                self.lines += [q for q in (line[: k + 1], line[k + 1:]) if len(q) > 1]
                continue
            _, n, k, t, out = best
            p, d = self.cut(n, k, t)
            self.gates.append((p, math.degrees(math.atan2(*out)), d))
        for _ in range(7):  # second ways: far from every gate, burst open
            best = None
            for n, k, t, p, m, rise in self.spots(14.5):
                near = min((np.linalg.norm(p - g[0]) for g in self.gates + self.breaches), default=99)
                if rise < 4 and near > 44 and (best is None or near - rise * 4 > best[0]):
                    best = (near - rise * 4, n, k, t, m * (1 if self.look(self.paved, p + m * 5) > self.look(self.paved, p - m * 5) else -1))
            if not best:
                break
            _, n, k, t, out = best
            p, d = self.cut(n, k, t)
            self.breaches.append((p, math.degrees(math.atan2(*out)), d))
        self.lines = [q for q in self.lines if np.hypot(*np.diff(q, axis=0).T).sum() > 1.5]
        been, shut = self.reached()
        print("WAYS", json.dumps([[*np.round(p, 1).tolist(), round(yaw, 1)] for p, yaw, _ in self.gates + self.breaches]), flush=True)
        print("YARDS walls", len(self.lines), "studs", round(sum(np.hypot(*np.diff(q, axis=0).T).sum() for q in self.lines)), "gates", len(self.gates), "breaches", len(self.breaches),
              "closed squares left", int((~been & ~shut & (self.field > 0)).sum()), flush=True)

    def build(self, kit):
        """The walls as a few meshes. The two sides of a gate never share one, so that nothing closes the way between them."""
        land = lambda x, z: ground(float(x), float(z))  # noqa: E731
        parts = []
        kinds, count = [], {}
        for line in self.lines:  # in stretches of at most 36 studs, each built unlike what stands near it
            far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
            n = max(1, math.ceil(far[-1] / 36))
            for k in range(n):
                lo, hi = far[-1] * k / n, far[-1] * (k + 1) / n
                part = np.array([[np.interp(d, far, line[:, e]) for e in (0, 1)] for d in (lo, *[d for d in far if lo + 1.5 < d < hi - 1.5], hi)])
                mid = np.array([np.interp((lo + hi) / 2, far, line[:, e]) for e in (0, 1)])
                steep = max(abs(land(*q) - land(*p)) / max(np.linalg.norm(q - p), 1e-6) for p, q in zip(part, part[1:]))
                fits = ("COURSED", "TERRACE") if steep > 0.3 else ("COURSED", "RAIL", "TERRACE", "BROKEN")
                if min((np.linalg.norm(p - q) for p in part for q in self.wanted), default=99) < 17 and min(np.linalg.norm((a + (b - a) * t_) - q) for a, b in zip(part, part[1:]) for t_ in (0, 0.25, 0.5, 0.75, 1) for q in self.wanted) < 11:
                    fits = ("COURSED", "RAIL") if steep <= 0.3 else ("COURSED",)  # something leans on it
                elif hi - lo < 9:
                    fits = ("COURSED", "TERRACE")
                close = lambda kind: sum(max(0, 60 - np.linalg.norm(mid - q)) * (1 + 9 * (j == len(parts) - 1 and k > 0)) for j, (w, q) in enumerate(kinds) if w == kind)  # noqa: E731, B023
                kind = min(fits, key=lambda w: (close(w), count.get(w, 0)))
                count[kind] = count.get(kind, 0) + hi - lo
                kinds.append((kind, mid))
                parts.append((part, kind, dict(COURSED=rng.uniform(4.5, 6.2), RAIL=rng.uniform(4.9, 5.5), TERRACE=rng.uniform(3.0, 3.8), BROKEN=rng.uniform(4.0, 5.2))[kind], k == n - 1))
        same = [a[1] == b[1] for a, b in zip(parts, parts[1:]) if np.allclose(a[0][-1], b[0][0])]
        print("KINDS longest", round(max(np.hypot(*np.diff(q[0], axis=0).T).sum() for q in parts)), "alike and joined", sum(same), "of", len(same), {k: round(v) for k, v in count.items()}, flush=True)
        doors, torn = [p for p, *_ in self.gates], [p for p, *_ in self.breaches]
        o, pieces_ = np.array((self.v.middle[0], 0.0, self.v.middle[1])), []
        for part, kind, high, last in parts:  # each drawn about the town's middle first, then shared out
            s = Shape()
            yard_wall(s, part, land, kind, high, o, lambda p: self.look(self.paved, p) < -0.8)
            for k, p in enumerate(part):
                h, gate = land(*p), min((np.linalg.norm(p - q) for q in doors), default=99) < self.WAY + 0.6
                burst = min((np.linalg.norm(p - q) for q in torn), default=99) < self.WAY + 0.6
                q = p - o[[0, 2]]
                if gate:
                    pillar(s, q, h - 2.5, max(land(*(p + e)) for e in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))) + 9.0, 1.75)
                elif burst:  # a ragged end and what fell from it
                    for j in range(6):
                        w = p + rng.uniform(-2.2, 2.2, 2)
                        stone(s, (w[0] - o[0], land(*w) - 0.5 + 0.5 * (j % 3), w[1] - o[2]), (rng.uniform(1.4, 2.6), rng.uniform(1.0, 1.8), rng.uniform(1.3, 2.2)), aged(4), rng, 8, rng.uniform(0, 180), 0.35)
                elif k == 0 or k == len(part) - 1 and last or 0 < k < len(part) - 1 and kind != "BROKEN" and np.dot(*[(w / np.linalg.norm(w)) for w in (p - part[k - 1], part[k + 1] - p)]) < 0.93:
                    pillar(s, q, h - 2.5, h + high + 1.1, 1.45)
            ends = {n for n, (p, *_rest) in enumerate(self.gates + self.breaches) if min(np.hypot(*(part - p).T)) < self.WAY + 0.6}
            pieces_.append(dict(shape=s, size=sum(len(f_) - 2 for f_ in s.faces), ends=ends, part=part))
        groups = []
        for one in sorted(pieces_, key=lambda q: -q["size"]):
            fit = [g for g in groups if g["size"] + one["size"] < 9300 and not one["ends"] & g["ends"] and np.ptp(np.vstack([*g["parts"], one["part"]]), axis=0).max() < 170]
            g = min(fit, key=lambda g: np.linalg.norm(g["mid"] - one["part"].mean(0)), default=None)
            if g is None:
                g = dict(parts=[], size=0, ends=set(), shape=Shape())
                groups.append(g)
            g["parts"].append(one["part"])
            g["shape"].add(one["shape"])
            g["size"], g["ends"], g["mid"] = g["size"] + one["size"], g["ends"] | one["ends"], np.vstack(g["parts"]).mean(0)
        for n, g in enumerate(groups):
            s, base = g["shape"], np.array((g["mid"][0], land(*g["mid"]), g["mid"][1]))
            s.verts = [tuple(np.array(p) + o - base) for p in s.verts]
            kit.mesh(f"BW_YARD_{n + 1:02}", s)
            kit.place(f"BW_YARD_{n + 1:02}", base[0], base[2], y=base[1])
        kit.mesh("BW_LINTEL", held_lintel(), solid=False)
        kit.mesh("BW_BREACH", breach_stones(), solid=False)
        held, ends = [], [q for line in self.lines for q in (line[0], line[-1])]
        for p, yaw, d in sorted(self.gates, key=lambda g: -self.look(self.paved, g[0])):  # by the streets first, and never two in one view
            if len(held) == 8 or min((np.linalg.norm(p - q) for q in held), default=99) < 75 or any(min(np.linalg.norm(p + d * e - q) for q in ends) > 1 for e in (-self.WAY, self.WAY)):
                continue  # and only where both its piers stand
            held.append(p)
            kit.place("BW_LINTEL", *p, yaw, y=max(land(*(p + d * e)) for e in (-6.6, -2, 0, 2, 6.6)) + 10.4 + 0.6)
        for p, yaw, d in self.breaches:
            kit.place("BW_BREACH", *p, yaw, y=land(*p))
        for line in self.lines:
            for a, b in zip(line, line[1:]):
                for t in np.arange(0, 1.001, 3 / max(3, np.linalg.norm(b - a))):
                    self.v.take(a + (b - a) * t, 1.7)

    def settle(self, most):
        """Where things stand against a yard's wall, looking into the yard and clear of its ways. Chosen before the walls are built, so
        that each has a plain one behind it."""
        put, self.things = [], []
        ways = [p for p, *_ in self.gates + self.breaches]
        order = [(n, k, t, p, m, rise) for n, k, t, p, m, rise in self.spots(13.0) if rise < 3.2]
        for _ in range(most):
            best = None
            for n, k, t, p, m, rise in order:
                for e in (-1, 1):
                    q = p + m * e * 6.2
                    if self.look(self.field, q) < 3.5 or self.look(self.house, q) < 6.2 or min((np.linalg.norm(q - w) for w in ways), default=99) < 14.5 or min((np.linalg.norm(q - w) for w in put), default=99) < 27:
                        continue
                    side = np.array((-m[1], m[0]))
                    if any(self.look(self.field, q + side * w) < 1.5 for w in (-6, 6)) or any(self.look(self.house, p + m * e * d + side * w) < 1.5 for d in (8, 12) for w in (-6, 0, 6)):
                        continue
                    score = rise + 0.05 * min(np.linalg.norm(q - np.array(h["at"])) for h in self.v.plan["lots"])
                    if best is None or score < best[0]:
                        best = (score, p + m * e * 1.9, q, math.degrees(math.atan2(*(m * e))))
            if not best:
                break
            _, p, q, yaw = best
            put.append(q)
            self.things.append((p, q, yaw))
        self.wanted = [p for p, *_ in self.things]

    def furnish(self, kit, kinds):
        """A shed, an oven, a well or a stack of stone in each of those places, in turn."""
        count = {}
        for n, (p, q, yaw) in enumerate(self.things):
            kind = kinds[n % len(kinds)]
            count[kind] = count.get(kind, 0) + 1
            kit.place(kind, *p, yaw, y=float(np.median([ground(*(p + (q - p) * e)) for e in (0, 0.5, 1, 1.5)])))
        print("YARD THINGS", count, flush=True)


def court():
    """Worn paving with grass in the gaps, on a round of made ground with a kerb. The streets' own paving begins where it ends."""
    s, sides, rim = Shape(), 48, COURT + 2
    form = [(rim - 0.6, -9), (rim - 0.4, -0.6), (rim - 0.4, -0.12), (24, -0.1), (12, -0.1), (0.02, -0.1)]
    n = len(form)
    lathe(s, (0, 0, 0), form, lambda i, k: tone(mix(MOSS, GRASS, rng.uniform(0.1, 0.5)), 0.05) if i > n - 5 else aged(0), sides)
    r, row = 5.4, 0
    while r < rim - 2.2:
        wide = min((3.1, 3.7, 2.8, 4.0, 3.3)[row % 5], rim - 1.3 - r)
        count = max(8, round(2 * math.pi * (r + wide / 2) / (3.6 + 0.5 * (row % 3))))
        cuts = np.linspace(0, 360, count + 1)[:-1] + rng.uniform(-90, 90) / count + rng.uniform(-45, 45, count) / count
        for p, q in zip(cuts, [*cuts[1:], cuts[0] + 360]):
            if rng.random() < 0.015:
                continue
            e = math.degrees(rng.uniform(0.1, 0.22) / r)
            flag(s, (p + e, q - e), (r + rng.uniform(0.06, 0.2), r + wide - rng.uniform(0.06, 0.2)), (-0.4, rng.uniform(0.02, 0.13)), tone((STONE, WALLS[3], WALLS[1], STONE, WALLS[0])[rng.integers(5)], 0.08), 0.13)
        r, row = r + wide, row + 1
    cuts = np.linspace(0, 360, 49) + np.array([0, *rng.uniform(-1.2, 1.2, 47), 0])
    for p, q in zip(cuts, cuts[1:]):  # the kerb
        flag(s, (p + 0.07, q - 0.07), (rim - 1.25, rim + rng.uniform(-0.06, 0.02)), (-1.7, 0.2 + rng.uniform(-0.05, 0.05)), mix(tone((WALLS[0], STONE, WALLS[3])[rng.integers(3)], 0.07), MOSS, rng.uniform(0, 0.15)), 0.2)
    for k in range(5):  # one great stone in the middle, cracked by what it has heard
        a = np.cumsum((0, 58, 83, 66, 79, 74))
        flag(s, (a[k] + 1, a[k + 1] - 1), (0.12, 5.2), (-0.4, 0.14 + 0.03 * (k % 2)), tone(WALLS[3], 0.04), 0.1)
    return s


def shard(tops, wide, r, seed):
    """A piece of the great bell where it struck: curved plate stood on its edge in the ground, green where the rain runs and bright where it
    tore. Cover for whoever is behind it. tops are the heights along its torn edge; its hollow side is -Z. y = 0 is the ground."""
    s, pick, n, thick = Shape(), np.random.default_rng(seed), len(tops) - 1, 0.95
    lean_ = [pick.uniform(-0.25, 0.25) for _ in tops]
    ribs = []
    for k, top in enumerate(tops):
        u = -wide + 2 * wide * k / n + lean_[k]
        rows = [(-3.0, 0.0), (0.3 * top + 0.4, 0.0), (0.3 * top + 0.6, 0.42), (0.3 * top + 1.3, 0.42), (0.3 * top + 1.5, 0.0), (0.66 * top + 0.6, -0.15), (top, -0.5)]
        ribs.append([(u, y, out) for y, out in rows])
    m = len(ribs[0])
    at = lambda u, y, q: (math.sin(u / r) * (r + q), y, math.cos(u / r) * (r + q) - r)  # noqa: E731
    pts = [at(u, y, q) for rib in ribs for u, y, q in rib] + [at(u, y, -thick) for rib in ribs for u, y, _ in rib]
    faces, cols, h = [], [], m * (n + 1)
    for k in range(n):
        green = pick.uniform(0.15, 1.0)
        for i in range(m - 1):
            a, b = k * m + i, (k + 1) * m + i
            faces += [(a, b, b + 1, a + 1), (h + b, h + a, h + a + 1, h + b + 1)]
            cols += [tone(BRIGHT if i == 2 else PRONG if i in (1, 3) else mix(BRONZE, VERDIGRIS, green * (1 - 0.08 * i)), 0.07), shade(BRONZE, pick.uniform(0.55, 0.72))]
        a, b = k * m + m - 1, (k + 1) * m + m - 1
        faces.append((a, b, h + b, h + a))
        cols.append(BRIGHT)
    for i in range(m - 1):
        a, b = i, n * m + i
        faces += [(h + a, a, a + 1, h + a + 1), (b, h + b, h + b + 1, b + 1)]
        cols += [BRIGHT] * 2
    s.poly(pts, faces, cols)
    tilt(s, (0, 0, 0), 0, 9, 4)
    for k in range(9):  # what it threw up
        x, w = pick.uniform(-1.05, 1.05) * wide, pick.uniform(1.0, 2.6)
        s.rock((x, 0.1, (math.cos(x / r) - 1) * r + pick.choice((-1, 1)) * pick.uniform(0.9, 2.4)), (w * 1.3, w, w), aged(4), k + seed * 10, 9)
    return s


SHARDS = (  # the torn edge, half the width and the bend of each piece
    ((4.5, 7.2, 6.1, 10.8, 9.2, 13.8, 8.6, 9.9, 5.2), 7.2, 20),
    ((5.0, 8.4, 12.6, 11.2, 17.6, 12.0, 6.4), 5.2, 24),
    ((3.2, 6.8, 5.0, 6.2, 4.6, 7.6, 5.4, 4.4, 2.6), 8.8, 22),
)


def bench():
    """A long stone on two short ones; faces +Z."""
    s, r = Shape(), np.random.default_rng(3)
    stone(s, (0, 1.55, 0), (8.6, 0.85, 2.5), WALLS[0], r, 16, bulge=0.4)
    for x in (-2.9, 2.8):
        stone(s, (x, -1.2, 0), (1.7, 2.85, 1.9), STONE, r, 10, bulge=0.5)
    return s


# ---------------------------------------------------------------- what the bells hold
def bell_gallows():
    """A resonator slung low between four horns that close over it. Sixteen studs clear between the feet; what it holds is another mesh."""
    s, r = Shape(), np.random.default_rng(8)
    s.add(tilt(resonator(4.6, 7.0, 20, 6), (0, 13.4, 0)))
    for x in (-1, 1):
        for z in (-1, 1):
            for y, high, wide in ((-3.6, 5.0, 4.2), (-0.35, 1.5, 3.2)):
                s.box((x * 9.9, y, z * 3.4), (wide, high, wide * 0.94), (WALLS[3], PLATE)[high < 2], r.uniform(-3, 3), top=0.84)
            s.add(tine([(x * 9.9, 0.2, z * 3.4), (x * 10.7, 4.5, z * 3.3), (x * 10.2, 9.5, z * 2.7), (x * 7.4, 14.8, z * 1.9), (x * 3.6, 18.6, z * 1.25), (x * 1.5, 24.0, z * 0.8)], [1.05, 1.1, 1.0, 0.85, 0.68, 0.04], PRONG, BRIGHT, 6, steps=4, worn=0.24))
        s.hull([(x * u, y, z) for z in (-2.7, 2.7) for u, y in ((9.75, 9.0), (10.75, 9.0), (10.6, 10.0), (9.6, 10.0))], PLATE)
        s.hull([(x * u, y, z) for z in (-1.5, 1.5) for u, y in ((3.0, 17.5), (5.2, 17.5), (4.6, 19.3), (2.6, 19.3))], PLATE)
    s.hull([(x, y, z) for x in (-4.6, 4.6) for y in (17.7, 19.0) for z in (-0.75, 0.75)], shade(PLATE, 1.2))
    for x in (-1.5, 1.5):
        for z in (-1, 1):
            s.beam((x, 19.2, 0.9 * z), (x * 0.4, 14.0, 0.35 * z), 0.34, IRON, 6)
        s.box((x, 19.2, 0), (0.7, 0.4, 2.3), BRIGHT)
    return s


def held_stone():
    """The slab that hangs under a gallows: y = 0 is its top."""
    s = held(5.2, 1.9, 21, WALLS[0], 13)
    pick = np.random.default_rng(2)
    for k in range(5):  # crumbs that came off it and stayed
        a = 72 * k + pick.uniform(-20, 20)
        s.add(tilt(held(pick.uniform(0.35, 0.8), 0.7, k + 50, STONE, 6), on(a, pick.uniform(3.4, 5.6), -pick.uniform(2.6, 3.8)), a))
    return s


def lamp():
    """A tuning fork as tall as two men on a block of black stone, with a light between its prongs that touches neither. The light is its own
    mesh, at (0, LAMP, 0)."""
    s = Shape()
    for y0, y1, a, b, c in ((-2.5, 0.8, 1.6, 1.5, WALLS[3]), (0.8, 1.7, 1.25, 0.9, PLATE)):
        s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for y, w in ((y0, a), (y1 - 0.15, b), (y1, b - 0.15))], c)
    s.add(tine([(0, 1.5, 0), (0, 3.0, 0), (0, 4.6, 0)], [0.55, 0.42, 0.62], PRONG, PRONG, 6, worn=0))
    for q in (-1, 1):
        s.add(tine([(0, 4.4, 0), (q * 0.95, 4.9, 0), (q * 1.25, 6.2, 0), (q * 1.15, 8.6, 0), (q * 1.55, 11.4, 0)], [0.55, 0.5, 0.42, 0.36, 0.03], PRONG, BRIGHT, 5, steps=3, worn=0.32))
    lathe(s, (0, 3.4, 0), [(0.4, 0), (0.75, 0.1), (0.75, 0.45), (0.4, 0.55)], PLATE, 7)
    return s


# ---------------------------------------------------------------- field walls, cisterns, a bell that fell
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
    """The one that came down. It lies split and half sunk in the furrow it ploughed. A player can stand up inside its mouth."""
    s, r = Shape(), 6.4
    s.add(tilt(resonator(r, 10.2, 28, 11), (-4.6, 5.0, 0), 0, 0, 74))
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
    for k in range(26):  # earth and stone thrown up on both sides of its way, long since settled
        a = -62 + 124 * (k // 2) / 12 + (180 if k % 2 else 0) + pick.uniform(-4, 4)
        big = k % 5 == 0
        stone(s, on(a, pick.uniform(7.0, 9.6), -1.2), (pick.uniform(2.6, 4.6), pick.uniform(2.6, 3.8) if big else pick.uniform(1.5, 2.4), pick.uniform(2.2, 3.6)), aged(2) if big else mix(SOIL, STONE, pick.uniform(0.1, 0.45)), pick, 11, a, 0.35)
    return s


def fallen_stones():
    """The stones it struck out of the hill. They rose, and they are still there."""
    s, pick = Shape(), np.random.default_rng(19)
    for k in range(15):
        a, t = (12, 168, -20, -160, -90)[k % 5] + pick.uniform(-18, 18), pick.uniform(0, 1)  # never before its mouth
        size = pick.uniform(1.2, 3.0) * (1.15 - 0.5 * t)
        stone(s, on(a, 7.6 + 3.8 * t, 4.4 + 7.0 * t ** 0.8), (size * pick.uniform(0.9, 1.4), size * pick.uniform(0.5, 0.8), size), aged(5), pick, 10, pick.uniform(0, 180), 0.35)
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
    kit.mesh("BW_WIRE_WIDE_GLOW", wire(17.6, 0.55, 0.08, 4, 72), solid=False, anim="Spin")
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
    for a in (-60, -120, -157.5, 157.5):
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
    """The square, the stumps of the hall that stood on it, and over it the dome that never came down."""
    m = v.middle
    at = lambda a, r: m + np.array(on(a, r))[[0, 2]]  # noqa: E731
    top = max(ground(*at(a, r)) for a in range(0, 360, 15) for r in (0, 10, 20, 28, COURT + 2)) + 0.62  # the streets' paving lies up to 0.6 over the land
    v.reach = COURT + 2
    print("COURT top", round(top, 2), flush=True)
    kit.mesh("BW_COURT", court())
    kit.mesh("BW_COURT_GLOW", wire(15.2, 0.0, 0.07, 1, 72), solid=False, effect="Glow")
    kit.mesh("BW_BENCH", bench())
    kit.place("BW_COURT", *m, y=top)
    kit.place("BW_COURT_GLOW", *m, y=top + 0.2)
    ways = [math.degrees(math.atan2(*(np.array(h["at"]) - m))) for h in v.houses if h["kind"] in ("inn", "landmark")]
    middles = [way[np.argmin(np.abs(np.hypot(*(way - m).T) - 40))] for way, _ in v.roads]
    ways += [math.degrees(math.atan2(*(p - m))) for p in middles]
    torn = min(range(0, 360, 5), key=lambda a: min(-abs((a - w + 180) % 360 - 180) for w in ways[-2:]) + 0.3 * abs((a - math.degrees(math.atan2(*(np.array(v.tower["at"]) - m))) + 180) % 360 - 180))
    ribs, web, hook = vault(torn)
    kit.mesh("BW_VAULT_RIBS", ribs, solid=False)
    kit.mesh("BW_VAULT_WEB", web, solid=False)
    for mesh in ("BW_VAULT_RIBS", "BW_VAULT_WEB"):
        kit.place(mesh, *m, y=top)
    feet = 0
    for n, high in enumerate((8.6, 4.4, 11.0)):
        kit.mesh(f"BW_VAULT_FOOT_{n + 1}", vault_foot(high, 80 + n))
    for k in range(8):
        a = 45 * k + 22.5
        p = at(a, VAULT + 0.6)
        if min(abs((a - w + 180) % 360 - 180) * math.radians(VAULT) for w in ways) > 7.5:
            kit.place(f"BW_VAULT_FOOT_{(2, 1, 3, 1, 2, 3, 1, 2)[k]}", *p, a, y=top)
            feet += 1
    for a in range(0, 360, 15):  # seats at the edge, looking in
        if len([p for p in kit.placements if p["mesh"] == "BW_BENCH"]) < 4 and a % 45 == 0 and min(abs((a - w + 180) % 360 - 180) for w in ways) > 24:
            kit.place("BW_BENCH", *at(a, COURT - 2.2), a + 180, y=top - 0.05)
    print("VAULT torn", torn, "feet", feet, "bell hangs", round(hook, 1), flush=True)
    return top, hook


def look_round(kit, v, floor, high, pools, fallen):
    """Review pictures."""
    m, t, eye = v.middle, np.array(v.tower["at"]), floor + 6
    way = (t - m) / np.hypot(*(t - m))
    side = np.array([-way[1], way[0]])
    see = lambda name, p, y, q, h: kit.view(name, (p[0], y, p[1]), (q[0], h, q[1]))  # noqa: E731
    see("1_tower", m - way * 22 - side * 6, eye + 1, t, floor + 37)
    see("2_door", t - way * 37 + side * 10, eye, t, floor + 13)
    see("3_room", t - way * 10.5 + side * 3.5, floor + 6.4, t + way * 9 - side * 3, floor + 7.5)
    see("4_terrace", t + way * 9.0 - side * 6.5, floor + RISE + 5.5, t - way * 5, floor + RISE + 21)
    see("5_court", m - way * 80 + side * 10, high + 5, m, high + 16)
    if fallen is not None:
        d = (m - fallen) / np.hypot(*(m - fallen))
        c = fallen + d * 32 + np.array([-d[1], d[0]]) * 14
        see("8_fallen", c, ground(*c) + 6, fallen, ground(*fallen) + 4)
    see("above", m - way * 130 + side * 100, floor + 100, (m + t) / 2, floor + 10)


def main():
    kit, v = Set("city_bellmeadow_works"), Village()
    m = v.middle
    high, hook = lay_court(kit, v)
    floor = raise_tower(kit, v)
    kit.place("BW_GREAT_BELL", *m, 20, y=high + hook, scale=1.05)  # the hall's own bell, where it always hung
    level = lambda p, r: [ground(p[0] + math.cos(a) * r, p[1] + math.sin(a) * r) for a in np.arange(0, 6.2, 0.7)] + [ground(*p)]  # noqa: E731

    kit.mesh("BW_GALLOWS", bell_gallows(), smooth=35)
    kit.mesh("BW_HELD_STONE", held_stone(), solid=False)
    hum = wire(5.3, 0.14, 0.055, 4, 40)
    for k in range(3):  # and three threads down into the stone
        hum.beam(on(120 * k, 1.6, 0.6), on(120 * k + 14, 2.6, -1.3), 0.08, LIGHT, 4)
    kit.mesh("BW_HUM_GLOW", hum, solid=False, anim="Spin")
    kit.fit("BW_GALLOWS", "BW_HUM_GLOW", (0, 5.9, 0))

    def gallows(p, yaw):
        y = max(level(p, 9.5)) + 0.1
        kit.place("BW_GALLOWS", *p, yaw, y=y)
        kit.place("BW_HELD_STONE", *p, yaw, y=y + 4.3)
        v.take(p, 18.0)

    # The cisterns: on the nearest free slope, one above the other.
    kit.mesh("BW_POOL", pool())
    kit.mesh("BW_POOL_WATER", pool_water(), solid=False, effect="Water", smooth=60)
    kit.fit("BW_POOL", "BW_POOL_WATER", (0, 0.4, 0))
    apart, pools, best = 2 * POOL + 5.5, [], None
    for r in np.arange(v.reach + 23, 150, 4):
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
        for mesh in ("BW_SPOUT", "BW_FALL"):
            kit.place(mesh, *p, b, y=ya)
        kit.place("BW_GALLOWS", *q, b, y=yb - 1.0, scale=1.5)
        kit.place("BW_HELD_STONE", *q, b + 50, y=yb + 5.2, scale=1.1)
    print("CISTERNS", [(np.round(w, 1).tolist(), round(y, 1)) for w, y in pools], flush=True)

    # The bell that fell, on broken ground well away from the tower; then a resonator beside each road where it enters.
    def quiet(size, start, stop, flat, away):
        """The free, level spot closest to the court that is well clear of `away`."""
        found = None
        for r in np.arange(start, stop, 5):
            for a in range(0, 360, 8):
                p = m + np.array(on(a, r))[[0, 2]]
                if v.free(p, size) and np.hypot(*(p - away)) > 90 and (d := np.ptp(level(p, size - 2))) < flat and (found is None or d < found[0]):
                    found = (d, p)
            if found:
                return found[1]
        return None
    kit.mesh("BW_FALLEN_BELL", fallen_bell(), smooth=35)
    kit.mesh("BW_FALLEN_STONES", fallen_stones(), solid=False)
    fallen, size = next(((p, s) for s in (1.7, 1.45, 1.2, 1.0) for p in [quiet(11.5 * s, 70, 230, 6.0 * s, np.array(v.tower["at"]))] if p is not None), (None, 0))
    if fallen is not None:
        way_ = min((q for way, _ in v.roads for q in way), key=lambda q: np.hypot(*(q - fallen)))
        yaw = math.degrees(math.atan2(*(way_ - fallen))) - 60  # its mouth half towards the road
        y = float(np.median(level(fallen, 8 * size)))
        kit.place("BW_FALLEN_BELL", *fallen, yaw, y=y, scale=size)
        kit.place("BW_FALLEN_STONES", *fallen, yaw, y=y + 0.8, scale=size)
        v.take(fallen, 11.5 * size)
    done = []
    for near, side in ((196, 1), (112, -1)):
        for n, (way, half) in enumerate(v.roads):
            rows = [w for w in v.beside(13.5, near - 40, near + 41, 5, side if n else -side) if min(np.hypot(*(way - w[2]).T)) < 1.5 + 8]
            for p, yaw, mid in sorted(rows, key=lambda w: abs(np.hypot(*(w[2] - m)) - near)):
                if len(done) < 4 and v.free(p, 12.6) and np.ptp(level(p, 9.5)) < 3.4:
                    gallows(p, yaw)
                    done.append(p)
                    break
    print("GALLOWS", [np.round(p).tolist() for p in done], "FALLEN", fallen, size, flush=True)

    yards = Yards(v)
    yards.settle(14)
    yards.build(kit)
    for name, make in dict(SHED=shed, STOCK=stock, OVEN=oven, WELL=well).items():
        kit.mesh(f"BW_{name}", make())
    yards.furnish(kit, ("BW_SHED", "BW_STOCK", "BW_OVEN", "BW_WELL"))

    # Pieces of the great bell, where they fell on open grass: cover on ground that had none. None stands near a way, a door or a wall.
    for n, form in enumerate(SHARDS):
        kit.mesh(f"BW_SHARD_{n + 1}", shard(*form, 90 + n))
    cloud = []
    for p in kit.placements:
        a, w = math.radians(p["yaw"]), np.array([(c.co.x, c.co.z, -c.co.y) for c in kit.meshes[p["mesh"]]["object"].data.vertices[:]][::3]) * p["scale"]
        cloud.append(np.column_stack([w[:, 0] * math.cos(a) + w[:, 2] * math.sin(a) + p["at"][0], -w[:, 0] * math.sin(a) + w[:, 2] * math.cos(a) + p["at"][2]]))
    cloud, pick, shards = np.concatenate(cloud), np.random.default_rng(12), []
    spots_ = [m + np.array(on(a, r))[[0, 2]] for r in np.arange(48, 190, 6) for a in np.arange(0, 360, 300 / r)]
    for p in pick.permutation(np.array(spots_)):
        if len(shards) < 11 and v.free(p, 8) and np.ptp(level(p, 7)) < 3.2 and np.hypot(*(cloud - p).T).min() > 9.5 and all(np.hypot(*(p - q)) > 34 for q in shards):
            yaw = math.degrees(math.atan2(*(p - m))) + pick.uniform(-35, 35)  # its hollow side towards the square it came from
            kit.place(f"BW_SHARD_{len(shards) % 3 + 1}", *p, yaw, y=min(level(p, 5)) + 0.1)
            shards.append(p)
            v.take(p, 9)
    print("SHARDS", [np.round(p).tolist() for p in shards], flush=True)

    # A few heavy lamps where ways meet and by the doors off them.
    kit.mesh("BW_LAMP", lamp())
    kit.mesh("BW_LAMP_GLOW", lamp_light(), solid=False, effect="Lamp")
    kit.fit("BW_LAMP", "BW_LAMP_GLOW", (0, LAMP, 0))
    lamps = []

    def light(p, yaw, apart_):
        if len(lamps) < 13 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > apart_ for q in lamps) and v.free(p, 2.2):
            kit.place("BW_LAMP", *p, yaw, y=min(level(p, 1.6)) + 0.2)
            lamps.append(tuple(p))
            v.take(p, 2.2)
    for h in sorted(v.plan["lots"], key=lambda h: np.hypot(*(np.array(h["at"]) - m))):
        for e in (1, -1):
            clear = (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5.4
            d = turn((e * (h["wide"] / 2 + 2), 0, h["deep"] / 2 + clear), h["yaw"])
            light((h["at"][0] + d[0], h["at"][1] + d[2]), h["yaw"] + 180, 62)
    for side in (-1, 1):
        for p, yaw, _ in v.beside(4.6, 66 + (side > 0) * 30, 232, 6, side):
            light(p, yaw, 70)
    print("LAMPS", len(lamps), flush=True)
    kit.free(*(k for k in kit.meshes if k not in ("BW_LAMP", "BW_BENCH")))  # heights are worked out above
    look_round(kit, v, floor, high, pools, fallen)
    kit.finish()


if __name__ == "__main__":
    main()
