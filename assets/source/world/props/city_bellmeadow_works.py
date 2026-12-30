"""Bellmeadow's common ground: the bell tower, the village green, singing pools, hanging gardens, bell lamps, hedges and road lines.
The houses are city_bellmeadow_houses.py.

Sound holds this village up. The tower is a tuning fork as tall as eighty studs, struck once long ago and still humming: a great bell hangs
between its tines on nothing at all. A bell that rings with no hand carries whatever is hung under it, a lamp or a whole garden, and the
bright wavy rings show where the sound is. The green is a sound too: rings run out from its middle and step down to the shops.

Positions come from continent/bellmeadow.json. Models face +Z; y = 0 is the ground a piece stands on, or the point it hangs from. In parts of
a circle an angle of 0 is +Z and 90 is +X, as a yaw turns.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from cover_tools import blob
from landmark_hanging_bells import bell, loft, mix, tube
from town_wayhaven import lathe, shade

C = TOWNS["bellmeadow"]
PALE, FOOT, STONE, BRASS, DEEP, WOOD, LIGHT = (C[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
WALLS, (MINT, INDIGO, TEAL, VIOLET), (CORAL, CORAL2) = C["WALLS"], C["ROOFS"], C["ACCENT"]
BRASS2, LEAF, LEAF2, SOIL, WATER, FOAM = shade(BRASS, 0.74), 0x69AB88, 0x37705A, 0x5E4B3A, 0x3E8E9E, 0xA9CFCB
BLOOM = (CORAL2, VIOLET, INDIGO, 0xD9BFA8, 0x9A8CC8)
GREEN = 31.0  # the flat middle of the green
LANDING, TREAD, DROP = 9.0, 2.4, 1.1  # the ring round it for seats and flowers, then each step down
HALL = 13.0  # half the width the tower was drawn for
RISE = 19.4  # the terrace over the tower's room
FRONT, SHOP_FRONT, SIDE = 14, 26, 4  # what stays clear before a door, before a counter and beside a house
rng = np.random.default_rng(27)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def on(a, r, y=0.0):
    t = math.radians(a)
    return (math.sin(t) * r, y, math.cos(t) * r)


# ---------------------------------------------------------------- small builders
def sector(s, a, r, y, color, lean=(0, 0)):
    """A block of a ring: from angle to angle, inner to outer, low to high. lean moves its top out."""
    return s.hull([on(t, q + (lean[i] if k else 0), h) for t in a for i, q in enumerate(r) for k, h in enumerate(y)], color)


def smooth(points, n):
    """n places along an even curve through the points."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for u in np.linspace(0, len(points) - 1 - 1e-6, n):
        i, t = int(u) + 1, u % 1
        a, b, c, d = p[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def petal(s, a, line, thick, color, tip=None, at=(0, 0, 0)):
    """A curved petal at an angle round `at`. line is (out, up, half width) from its root to its end."""
    t = math.radians(a)
    o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
    for k, ((r0, y0, w0), (r1, y1, w1)) in enumerate(zip(line, line[1:])):
        d = np.array((r1 - r0, y1 - y0)) / math.hypot(r1 - r0, y1 - y0)
        n = (o * -d[1] + np.array((0, d[0], 0))) * thick / 2
        pts = []
        for r, y, q in ((r0, y0, w0), (r1, y1, w1)):
            c = np.array(at) + o * r + (0, y, 0)
            pts += [c + w * q - n * 0.6, c - w * q - n * 0.6, c + w * q * 0.5 + n, c - w * q * 0.5 + n]
        s.hull(pts, tip if tip and k == len(line) - 2 else shade(color, 1.06 - 0.06 * k))
    return s


def ball(s, at, r, color, sides=8):
    return lathe(s, at, [(0.02, -r), (r * 0.7, -r * 0.7), (r, 0), (r * 0.7, r * 0.7), (0.02, r)], color, sides)


def little(s, at, r, h, color=BRASS, sides=8, tongue=True):
    """A small bell that hangs from `at`; open below. With seven sides or fewer it is a plainer one, for the many."""
    if sides < 8:
        form = [(0.02, -0.45), (0.84, -0.97), (1.0, -1.0), (0.66, -0.64), (0.5, -0.18), (0.02, 0)]
        lathe(s, at, [(a * r, b * h) for a, b in form], lambda i, k: (DEEP, PALE)[i] if i < 2 else shade(color, 0.9 if (k + i) % 2 else 1.02), sides)
        return s.box((at[0], at[1] - h, at[2]), (r * 0.4,) * 3, BRASS2) if tongue else s
    form = [(0.02, -0.4), (0.62, -0.72), (0.88, -0.97), (1.0, -1.0), (0.97, -0.9), (0.72, -0.72), (0.58, -0.4), (0.46, -0.16), (0.2, -0.04), (0.02, 0)]
    lathe(s, at, [(a * r, b * h) for a, b in form], lambda i, k: (DEEP, DEEP, PALE, PALE)[i] if i < 4 else shade(color, 0.9 if (k + i) % 2 else 1.02), sides)
    if tongue:
        ball(s, (at[0], at[1] - h * 1.02, at[2]), r * 0.24, BRASS2, 5)
    return s


def wave(r, high, thick, waves=8, sides=48, color=LIGHT, flat=False):
    """A ring of sound: a band that ripples up and down, or in and out when it lies on the ground."""
    rings = []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        d = high * math.sin(a * waves)
        q, y = (r + d, 0) if flat else (r, d)
        rings.append([(math.sin(a) * (q + e), y + h, math.cos(a) * (q + e)) for e, h in ((thick, 0), (0, thick * 0.7), (-thick, 0), (0, -thick * 0.7))])
    return loft(Shape(), rings, lambda i, k: shade(color, (1, 0.92, 0.86, 0.95)[k]), closed=True)


def flower(s, at, r, color, lean=(0, 0), sides=5):
    """One nodding bellflower that hangs from `at`."""
    x, y, z = at
    lathe(s, (x + lean[0] * r, y, z + lean[1] * r), [(0.05 * r, -1.0 * r), (r, -1.7 * r), (0.62 * r, -1.0 * r), (0.5 * r, -0.4 * r), (0.12 * r, 0)],
          lambda i, k: DEEP if i == 0 else shade(color, (0.88, 1.02, 0.95)[(i + k) % 3]), sides)
    return s


def bud(s, at, r, color, down=False):
    """The smallest blossom: a five-sided cup, up or nodding."""
    x, y, z = at
    e = -1 if down else 1
    return s.hull([(x, y, z)] + [(x + math.sin(1.257 * k) * r, y + e * r * 1.3, z + math.cos(1.257 * k) * r) for k in range(5)], color)


def frill(s, at, a, long, wide, color):
    """The smallest leaf, for vines."""
    t = math.radians(a)
    o, w = np.array((math.sin(t), 0, math.cos(t))) * long, np.array((math.cos(t), 0, -math.sin(t))) * wide / 2
    at = np.array(at)
    return s.hull([at, at + o * 0.5 + w, at + o * 0.5 - w + (0, 0.12, 0), at + o + (0, -0.35 * long, 0)], color)


def posy(s, at, count, spread, low, high, colors, seed=0):
    """Upright blossoms scattered on top of leaves."""
    pick = np.random.default_rng(seed)
    for k in range(count):
        a, d = pick.uniform(0, 6.3), spread * math.sqrt(pick.uniform(0.05, 1))
        p = np.array(at) + (math.cos(a) * d, pick.uniform(low, high), math.sin(a) * d)
        bud(s, p, pick.uniform(0.42, 0.66), colors[k % len(colors)])
    return s


def leaf(s, at, a, long, wide, color=LEAF, rise=0.7):
    """A long leaf from the ground, arching over."""
    return petal(s, a, [(0, -0.4, wide * 0.3), (long * 0.5, long * rise, wide * 0.5), (long, long * rise * 0.85, 0.04)], 0.2, color, at=at)


# ---------------------------------------------------------------- the bell tower
def swell(y):
    """How far out the hall's wall stands at a height: a bell turned over, wide at foot and rim."""
    return float(np.interp(y, (0, 2, 6, 13, 17.2), (14.9, 14.3, 13.5, 13.5, 14.6)))


INNER = 12.2


def hall_floor():
    s = Shape()
    lathe(s, (0, 0, 0), [(14.6, -9), (15.8, -0.9), (16.3, -0.7), (16.3, -0.05), (15.4, 0.12), (12.7, 0.12)], lambda i, k: (tone(FOOT), BRASS2, tone(STONE, 0.07), PALE, PALE)[min(i, 4)], 32)
    for n, (a, b) in enumerate(((0, 3.4), (3.4, 6.4), (6.4, 9.4), (9.4, 13))):  # the room's floor: rings again
        count = (6, 12, 16, 24)[n]
        for k in range(count):
            t = [360 * (k + e) / count for e in (0.02, 0.98)]
            sector(s, t, (a + 0.08, b - 0.08), (-0.4, 0.35 + rng.uniform(-0.02, 0.03)), tone((TEAL, PALE, WALLS[1], PALE)[n], 0.06))
    for a in range(-18, 19, 9):  # the sill
        sector(s, (a - 4.4, a + 4.4), (13.05, 15.2), (-0.4, 0.36), tone(PALE, 0.03))
    return s


def hall_wall():
    """An eighth of the room's wall round a tall window. Pieces meet inside a rib."""
    s, half = Shape(), 22.5
    y = [0.2, 2, 6, 13, 17.2]
    for a, b in ((-half, -8), (8, half)):
        for lo, hi in zip(y, y[1:]):
            sector(s, (a, b), (INNER, swell(lo) - 0.35), (lo, hi), shade(WALLS[0], 0.93), (0, swell(hi) - swell(lo)))
    for lo, hi in ((0.2, 4.6), (12.6, 17.2)):
        sector(s, (-8, 8), (INNER, swell(lo) - 0.35), (lo, hi), shade(WALLS[0], 0.93), (0, swell(hi) - swell(lo)))
    for side in (-1, 1):  # the window's shoulders, so its head is round
        s.hull([on(side * a, r, h) for a, h in ((8.02, 9.6), (8.02, 12.7), (0.6, 12.7), (4.4, 11.9), (7, 10.8)) for r in (INNER + 0.1, 13.2)], shade(PALE, 0.95))
    rows = [0.4, 2.9, 5.6, 8.3, 11, 13.6]
    for i, (lo, hi) in enumerate(zip(rows, rows[1:])):  # blocks, broad below
        for side in (-1, 1):
            cuts = (9.6, 14 + (i % 2) * 3, 20.4)
            for a, b in zip(cuts, cuts[1:]):
                q = swell(lo) - 0.45
                sector(s, sorted((side * (a + 0.25), side * (b - 0.25))), (q, q + rng.uniform(0.35, 0.62)), (lo + 0.1, hi - 0.1), tone(WALLS[(0, 0, 1, 0, 2)[(i * 3 + int(a)) % 5]], 0.06), (swell(hi) - swell(lo),) * 2)
    for a in (-5, 0, 5):
        sector(s, (a - 2.3, a + 2.3), (swell(2) - 0.4, swell(2) + 0.1), (0.6, 3.6), tone(WALLS[1], 0.05), (-0.5, -0.5))
    sector(s, (-9.6, 9.6), (12.6, 15.0), (4.1, 4.8), PALE)  # sill, with flowers on it
    sector(s, (-8.6, 8.6), (14.0, 15.3), (4.7, 5.5), WOOD)
    for k in range(4):
        blob(s, on(-6.3 + k * 4.2, 14.7, 5.6), (2.0, 1.2 + 0.3 * (k % 2), 1.4), LEAF, 0x8CC7A0, LEAF2, 8, k)
        bud(s, on(-6.3 + k * 4.2, 15.2, 5.9), 0.55, BLOOM[k % 3])
    line = [(8.6, 4.8), (8.8, 9.6), (7.4, 11.4), (4.6, 12.6), (0, 13.4)]
    for side in (-1, 1):
        for (a0, y0), (a1, y1) in zip(line, line[1:]):
            s.hull([on(side * a, r, h) for a, h in ((a0, y0), (a1, y1), (a0 + 1.7 * (y0 < 12), y0 + 0.9 * (y0 > 9)), (a1 + 1.3 * (a1 > 0), y1 + 0.9)) for r in (12.9, 14.45)], PALE)
    for h in (7.4, 10.0):
        sector(s, (-8.1, 8.1), (13.0, 13.35), (h, h + 0.3), BRASS)
    sector(s, (-0.6, 0.6), (13.0, 13.4), (4.8, 13), BRASS)
    for side in (-1, 1):  # half a rib at each end
        for lo, hi in zip(y, y[1:]):
            sector(s, sorted((side * half, side * (half - 2.0))), (swell(lo) - 0.6, swell(lo) + 0.75), (lo - (lo < 1), hi), PALE if lo < 13 else BRASS, (swell(hi) - swell(lo),) * 2)
        sector(s, sorted((side * half, side * (half - 2.6))), (14.6, 16.0), (-0.5, 1.9), shade(STONE, 1.08), (-0.2, -0.6))
        sector(s, sorted((side * half, side * (half - 1.5))), (INNER - 0.5, INNER + 0.3), (0.3, 17.1), shade(WALLS[2], 0.96))
    sector(s, (-half, half), (INNER - 0.22, INNER + 0.2), (0.3, 1.5), INDIGO)
    sector(s, (-half, half), (INNER - 0.32, INNER + 0.2), (15.4, 16.3), BRASS2)
    return s


def pane():
    s = Shape()
    s.hull([on(a, r, h) for a, h in ((-8.2, 4.7), (8.2, 4.7), (8.2, 10), (-8.2, 10), (4.6, 12.4), (-4.6, 12.4), (0, 13)) for r in (12.75, 13.02)], WARM)
    return s


def lintel():
    """The head of the doorway, round like a bell's mouth, with the village's bell over it."""
    s, half = Shape(), 22.5
    cuts = np.linspace(-half, half, 9)
    curve = lambda a: 12.2 + 2.6 * math.sqrt(max(0, 1 - (a / half) ** 2))  # noqa: E731
    for a, b in zip(cuts, cuts[1:]):
        s.hull([on(t, r, h) for t in (a, b) for h, q in ((curve(t), 13.3), (17.2, 14.2)) for r in (INNER, q)], tone(WALLS[0], 0.05))
        s.hull([on(t, r, h) for t in (a, b) for h in (curve(t) - 0.35, curve(t) + 1.0) for r in (INNER - 0.4, 15.0)], PALE if int(a * 4) % 2 else shade(PALE, 0.92))
    s.cylinder(on(0, 14.6, 16.1), 1.9, 1.1, INDIGO, 14, pitch=90)
    s.cylinder(on(0, 14.6, 16.1), 1.5, 1.35, PALE, 14, pitch=90)
    little(s, on(0, 16.1, 17.1), 0.85, 1.7, BRASS, 8)
    return s


def door():
    """One leaf, hinged at the origin, X from 0 outwards."""
    s, w = Shape(), 4.5
    top = lambda x: 11.4 + 2.2 * math.sin(math.pi / 2 * min(1, x / w))  # noqa: E731
    for k in range(4):
        a, b, z = k * w / 4 + 0.04, (k + 1) * w / 4 - 0.04, 0.2 + 0.06 * (k % 2)
        s.hull([(x, y, q) for q in (-z, z) for x, y in ((a, 0.1), (b, 0.1), (a, top(a)), (b, top(b)))], shade(CORAL, (1, 0.9, 1.05, 0.95)[k]))
    for y in (1.6, 6.2, 10.4):
        s.box((w * 0.44, y, 0), (w * 0.86, 0.5, 0.72), BRASS2)
        s.cylinder((0, y - 0.5, 0), 0.36, 1.0, BRASS, 8)
    for z in (-1, 1):
        s.cylinder((w * 0.8, 5, z * 0.2), 0.5, 0.35, BRASS, 10, pitch=90 * z)
        s.cylinder((w * 0.5, 8.4, z * 0.18), 1.1, 0.24, PALE, 12, pitch=90 * z)
    return s


def terrace():
    """Ceiling of the room, floor of the terrace, and the stalk the fork grows from."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.02, 17.0), (12.4, 17.0), (14.4, 17.1), (15.3, 17.8), (15.7, 18.6), (15.7, 19.0), (15.2, 19.25), (0.02, 19.25)],
          lambda i, k: (INDIGO if k // 4 % 2 else shade(INDIGO, 1.1), PALE, tone(PALE, 0.03), BRASS, BRASS, PALE, STONE)[min(i, 6)], 32)
    for n, (a, b) in enumerate(((2.9, 6.6), (6.6, 10.6), (10.6, 14.9))):
        count = (10, 16, 24)[n]
        for k in range(count):
            sector(s, [360 * (k + e) / count for e in (0.025, 0.975)], (a + 0.1, b - 0.1), (19, 19.4 + rng.uniform(-0.03, 0.03)), tone((TEAL, PALE, WALLS[0])[n], 0.06))
    for k in range(8):  # beams of the ceiling, and the hoop the lamps hang round
        sector(s, (45 * k + 20.4, 45 * k + 24.6), (3, INNER + 0.2), (16.2, 17.1), PALE)
        sector(s, (45 * k + 0.2, 45 * k + 44.8), (5.6, 6.3), (15.2, 16.4), BRASS if k % 2 else BRASS2)
        little(s, on(45 * k, 5.95, 15.25), 0.62, 1.1, BRASS, 7, False)
    lathe(s, (0, 0, 0), [(3.0, 19.2), (3.2, 20.4), (2.5, 21.6), (2.0, 24.5), (2.1, 27), (3.0, 28.6), (3.4, 29.6), (2.6, 31.2)],
          lambda i, k: (BRASS, BRASS2, tone(PALE, 0.03), PALE, PALE, BRASS, BRASS2)[min(i, 6)], 14, step=0.9)
    for k in range(8):  # leaves round its foot
        petal(s, 45 * k, [(2.4, 19.2, 0.9), (3.5, 21.6, 1.15), (3.1, 24.4, 0.8), (4.0, 26.2, 0.06)], 0.3, MINT if k % 2 else LEAF)
    return s


def hall_lamps():
    s = Shape()
    for k in range(8):
        lathe(s, on(45 * k, 5.95, 14.1), [(0.02, -0.75), (0.42, -0.1), (0.3, 0.35), (0.02, 0.5)], WARM, 6)
    return s


def brim():
    """An eighth of the terrace's edge: petals that stand up as a breast wall, and longer ones that hang over the room."""
    s = Shape()
    sector(s, (-22.3, 22.3), (14.35, 15.25), (19.2, 20.2), shade(WALLS[0], 0.96))
    for k in range(3):
        a = -15 + 15 * k
        petal(s, a, [(14.75, 20.0, 1.8), (14.8, 21.4, 2.02), (15.25, 22.5, 1.8), (16.1, 23.1, 0.95)], 0.5, (PALE, WALLS[2], WALLS[1])[k])
        petal(s, a, [(15.1, 19.0, 2.0), (15.75, 17.6, 2.15), (15.7, 15.8, 1.9), (16.0, 14.6, 1.2), (16.35, 13.9, 0.2)], 0.42, INDIGO if k != 1 else VIOLET, shade(INDIGO, 1.25))
    for a in (-22.4, 22.4):
        s.box(on(a, 14.8, 20.9), (0.5, 3.0, 0.9), BRASS, yaw=a)
        ball(s, on(a, 14.8, 22.7), 0.55, BRASS, 6)
    for a in (-7.5, 7.5):
        petal(s, a, [(15.0, 18.9, 1.5), (15.5, 17.2, 1.5), (15.7, 15, 0.1)], 0.3, MINT)
    return s


STEPS, TURN, START, STAIR_FOOT = 18, 6.15, 28.0, -0.2  # the ground dips a little where the stair begins


def stair(first, last):
    """Steps that climb round the outside of the hall. Nothing carries them but the bell under each."""
    s, up = Shape(), (RISE - STAIR_FOOT) / STEPS
    for k in range(first, last):
        a, y = START + TURN * k, STAIR_FOOT + up * (k + 1)
        sector(s, (a, a + TURN - 0.12), (16.45, 21.3), (y - 0.75, y), tone(PALE, 0.04), (0, 0))
        sector(s, (a - 0.15, a + 0.9), (16.4, 21.4), (y - 0.5, y + 0.05), BRASS)
        s.hull([on(a + e * TURN, r, y + h) for e in (0.15, 0.85) for r, h in ((17.2, -0.7), (20.6, -0.7))] + [on(a + TURN / 2, 18.9, y - 1.4)], INDIGO)
        if k > 1:
            little(s, on(a + TURN / 2, 18.9, y - 1.3), 0.85, 1.3, BRASS, 6, False)
        if k % 2 == 0 and k < STEPS - 1:
            s.beam(on(a + TURN / 2, 21.1, y - 0.3), on(a + TURN / 2, 21.4, y + 3.3), 0.34, BRASS2, 5)
            ball(s, on(a + TURN / 2, 21.4, y + 3.6), 0.4, BRASS, 6)
        if k < STEPS - 2:
            s.beam(on(a + TURN / 2, 21.35, y + 3.1), on(a + TURN * 1.5, 21.35, y + up + 3.1), 0.36, PALE, 5)
    if last == STEPS:  # over the gap to the terrace
        a = START + TURN * (STEPS - 1)
        sector(s, (a - 2, a + TURN + 1), (15.0, 16.42), (RISE - 1, RISE - 0.03), BRASS2)
    return s


TINE = [(1.4, 28.8), (6, 29.6), (11, 33), (14.4, 40), (15.6, 50), (14.8, 60), (13.3, 69), (13.2, 74), (14.8, 78.4)]


def fork():
    """Two tines, bowed like a lyre. The flowering stem winds up one of them."""
    s, n = Shape(), 31
    for side in (-1, 1):
        path = [(side * x, y, 0) for x, y in smooth(TINE, n)]
        radii = [float(np.interp(i / (n - 1), (0, 0.15, 0.5, 0.86, 0.95, 1), (3.1, 3.0, 2.6, 1.9, 2.5, 1.3))) for i in range(n)]
        blocks = rng.uniform(0.95, 1.04, n)

        def paint(i, k):
            if i in (3, 10, 11, 20) or i >= n - 5:
                return BRASS if k % 2 else shade(BRASS, 0.88)
            return (TEAL if k in (1, 3, 6, 8) else shade(PALE, blocks[i // 2] * (1 if k % 3 else 0.94)))
        tube(s, path, [r * (1.14 if i in (4, 11, 21) else 1) for i, r in enumerate(radii)], paint, 10, 1.25)
        ball(s, (side * 15.1, 79.0, 0), 1.25, BRASS, 10)
        for i in (7, 16, 25):  # buds that ring by themselves, on short arms outside
            p = np.array(path[i])
            q = p + (side * 4.8, 1.6, 0)
            tube(s, smooth([p, (p + q) / 2 + (0, 1.2, 0), q, q + (side * 0.5, -0.9, 0)], 7), [0.5, 0.45, 0.4, 0.34, 0.3, 0.26, 0.22], BRASS2, 6)
            little(s, q + (side * 0.5, -0.8, 0), 1.25, 2.0, BRASS, 8)
    path = smooth(TINE, 48)
    vine = []
    for i, (x, y) in enumerate(path[3:35]):
        a = i * 0.52
        vine.append((x + math.cos(a) * 3.2, y + 0.3, math.sin(a) * 3.8))
    tube(s, vine, np.linspace(0.42, 0.14, len(vine)), LEAF2, 5)
    for i, p in enumerate(vine[1:]):
        a = i * 0.52
        out = math.degrees(math.atan2(math.cos(a), math.sin(a)))
        frill(s, p, out + 25 * (-1) ** i, 2.0, 1.5, LEAF if i % 2 else MINT)
        if i % 3 == 0:
            flower(s, (p[0] + math.cos(a) * 0.9, p[1] - 0.2, p[2] + math.sin(a) * 0.9), 0.75, BLOOM[i // 3 % 3])
    return s


def heart():
    """The lit tongue of the great bell."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.02, -19), (1.5, -17.6), (2.2, -16), (1.7, -14.2), (0.6, -12.4), (0.4, -8), (0.02, -5)], lambda i, k: shade(LIGHT, 0.86 + 0.07 * (k % 3)), 10)
    return s


def orbit():
    """Small bells that ride a wave round the fork."""
    s = Shape()
    for k in range(9):
        r = (1.9, 1.4, 1.15)[k % 3]
        little(s, on(40 * k, 20.5, -1.5 + 0.5 * (k % 2)), r, r * 1.35, (BRASS, shade(MINT, 1.1), shade(BRASS, 1.1))[k % 3], 7)
    return s


def hall_seat():
    """A bench that follows the wall."""
    s = Shape()
    for a in range(-18, 19, 9):
        sector(s, (a - 4.4, a + 4.4), (9.7, 11.7), (1.9, 2.3), tone(WOOD, 0.07))
        sector(s, (a - 4.1, a + 4.1), (9.85, 11.55), (2.25, 2.75), CORAL if a % 2 else CORAL2)
        petal(s, a, [(11.55, 2.2, 0.72), (11.75, 3.8, 0.8), (11.6, 5.0, 0.3)], 0.25, PALE)
    for a in (-18, 0, 18):
        lathe(s, on(a, 10.7, 0.3), [(0.8, 0), (0.6, 0.5), (0.45, 1.2), (0.7, 1.7)], BRASS2, 7)
    return s


def rack():
    """Hand bells wait here for the keeper: two shelves on a bell-shaped board, facing +Z."""
    s = Shape()
    outline = [(-1.9, 2.6), (1.9, 2.6), (2.1, 4), (1.5, 7.5), (1.1, 9.6), (0, 10.6), (-1.1, 9.6), (-1.5, 7.5), (-2.1, 4)]
    s.hull([(x, y, z) for x, y in outline for z in (0, 0.35)], INDIGO)
    s.hull([(x * 0.82, 6 + (y - 6) * 0.86, z) for x, y in outline for z in (0.3, 0.5)], shade(INDIGO, 1.15))
    for y, w in ((3.6, 4.4), (6.9, 3.6)):
        s.box((0, y, 1.0), (w, 0.35, 1.5), PALE).box((0, y - 0.3, 1.72), (w + 0.2, 0.5, 0.25), BRASS)
    ball(s, (0, 10.7, 0.3), 0.45, BRASS, 7)
    return s


def hand_bell():
    s = Shape()
    little(s, (0, 1.05, 0), 0.52, 0.95, BRASS, 7, False)
    s.cylinder((0, 0.95, 0), 0.13, 0.75, CORAL, 6, 0.18)
    return s


def tuner():
    """The stone everyone in the village tunes to."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.3, 0.2), (2.3, 0.9), (1.7, 1.2), (1.0, 2.2), (1.1, 2.9), (2.1, 3.6), (2.3, 3.9), (2.0, 3.95), (1.2, 3.6), (0.02, 3.5)],
          lambda i, k: (STONE, PALE, PALE, WALLS[1], PALE, BRASS, BRASS, TEAL, shade(TEAL, 1.2))[min(i, 8)], 14)
    return s


def tuner_fork():
    s = Shape()
    for side in (-1, 1):
        tube(s, smooth([(0, 0.6, 0), (side * 0.7, 1.0, 0), (side * 0.85, 2.2, 0), (side * 0.8, 4.4, 0)], 9), [0.24] * 9, BRASS, 6)
    ball(s.cylinder((0, -0.8, 0), 0.16, 1.5, BRASS2, 6), (0, -0.9, 0), 0.4, BRASS, 7)
    return s


# ---------------------------------------------------------------- the green
def green(steps):
    """A sound drawn on the ground: lawn and stone in rings, then a landing and steps out of the slope. Where the ground is
    level the lower rings stay buried."""
    s, sides = Shape(), 48
    rim = GREEN + 2
    outer = [rim + LANDING + TREAD * k for k in range(steps + 1)]
    form = [(outer[-1] - 0.6, -DROP * (steps + 1) - 8)]
    for k in range(steps, -1, -1):
        form += [(outer[k], -DROP * (k + 1) - 0.45), (outer[k], -DROP * (k + 1))]
    form += [(rim, -DROP), (rim, -0.45), (rim + 0.25, -0.4), (rim + 0.25, 0), (rim - 2.4, 0), (24, -0.02), (20.6, -0.02), (13, -0.04), (10, -0.04), (0.02, -0.04)]
    n = len(form)

    def paint(i, k):
        left = n - 2 - i
        if left < 5:
            return tone(PALE if left in (1, 3) else (0x5FA583, 0x57A07C, 0x68AC8A)[(k // 2 + i) % 3], 0.045)
        if left == 5:
            return tone(PALE, 0.03)
        return tone(shade(STONE, 0.85), 0.05) if i == 0 else tone(PALE if left < 10 else (WALLS[0] if i % 2 else STONE), 0.05)
    lathe(s, (0, 0, 0), form, paint, sides)
    for a, b, count, tones in ((GREEN - 1.4, GREEN + 2.1, 44, (PALE, WALLS[0], PALE)), (20.7, 23.9, 30, (WALLS[1], PALE)), (10.1, 12.9, 18, (PALE, WALLS[2]))):
        for k in range(count):
            sector(s, [360 * (k + e) / count for e in (0.02, 0.98)], (a + 0.06, b - 0.06), (-0.4, 0.1 + rng.uniform(-0.03, 0.05)), tone(tones[k % len(tones)], 0.05))
    for k in range(steps + 1):  # worn slabs on the steps
        r, count = outer[k], 17 + 2 * k
        inner = rim + 0.1 if k == 0 else outer[k - 1] + 0.1
        for j in range(count):
            sector(s, [360 * (j + 0.4 * (k % 2) + e) / count for e in (0.015, 0.985)], (inner if k else r - 2.4, r + 0.18), (-DROP * (k + 1) - 0.35, -DROP * (k + 1) + 0.07), tone((PALE, WALLS[0], shade(STONE, 1.12))[(j * 7 + k) % 3], 0.05))
    for k in range(8):  # the bellflower in the middle
        t = math.radians(45 * k)
        o, w = np.array((math.sin(t), 0, math.cos(t))), np.array((math.cos(t), 0, -math.sin(t)))
        for side, c in ((-1, INDIGO), (1, VIOLET)):
            s.hull([p + (0, h, 0) for p in (o * 0.8, o * 4.5 + w * side * 1.6, o * 8.2, o * 8.1 + w * side * 0.5) for h in (-0.3, 0.13)], c)
    s.cylinder((0, -0.3, 0), 1.5, 0.5, BRASS, 16)
    return s


def ripple():
    s = Shape()
    for r, waves, sides in ((8.9, 8, 32), (17, 12, 48), (27, 16, 64)):
        s.add(wave(r, 0.55, 0.26, waves, sides, flat=True), (0, 0.02, 0))
    return s


def bed():
    """A flower bed bent to the green's landing, 17 degrees of it; the origin is the green's middle."""
    s, r = Shape(), GREEN + 2 + 3.9
    for k in range(5):
        a = (-8 + 3.2 * k + 0.1, -8 + 3.2 * (k + 1) - 0.1)
        for q in (-2.2, 1.6):
            sector(s, a, (r + q, r + q + 0.6), (-0.5, 1.25), tone(PALE, 0.05), (0.1, -0.1))
        sector(s, a, (r - 1.7, r + 1.7), (-0.4, 0.95), SOIL)
    for a in (-8.6, 8.6):
        lathe(s, on(a, r, 0), [(2.2, -0.5), (2.2, 1.3), (1.5, 1.7), (0.6, 2.4), (0.02, 2.6)], lambda i, k: (PALE, BRASS, INDIGO, INDIGO)[min(i, 3)], 10)
    for k in range(6):
        a = -6 + 2.4 * k
        blob(s, on(a, r + (0.5 if k % 2 else -0.5), 1.3), (2.6, 1.9 + 0.5 * (k % 3), 2.6), LEAF, 0x8CC7A0, LEAF2, 11, k)
        posy(s, on(a, r, 2.0), 2, 1.0, 0.1, 0.5, (BLOOM[k % 5], 0xE9D9C2), k)
        if k % 2 == 0:
            top = on(a, r + 0.3, 5 + 0.7 * (k % 3))
            tube(s, smooth([on(a, r, 1.2), on(a + 0.5, r, 3.6), top, on(a + 1.5, r - 0.6, top[1] - 0.2)], 7), np.linspace(0.16, 0.08, 7), LEAF2, 4)
            flower(s, on(a + 1.5, r - 0.6, top[1] - 0.2), 0.8, BLOOM[k // 2 % 3])
    return s


def bench():
    """Two people wide, faces +Z."""
    s = Shape()
    for z in (-0.7, 0.1, 0.9):
        s.hull([(x * 4.4, y, z + d + 0.25 * (1 - abs(x))) for x in (-1, 0, 1) for y in (2.0, 2.35) for d in (-0.34, 0.34)], tone(WOOD, 0.1))
    for x in (-3.4, 3.4):
        lathe(s, (x, 0, 0.1), [(1.25, -1.2), (1.25, 0.3), (0.65, 1.2), (0.95, 2.02)], lambda i, k: (STONE, PALE, BRASS)[min(i, 2)], 8)
    for k in range(5):
        x, high = (k - 2) * 1.85, 5.0 - 0.32 * (k - 2) ** 2
        s.add(petal(Shape(), 180, [(0, 2.0, 0.6), (0.2, 3.4, 0.9), (0.6, high, 0.42)], 0.32, (TEAL, MINT)[k % 2], BRASS), (x, 0, -1.05))
    s.box((0, 2.75, -1.12), (8.4, 0.35, 0.4), BRASS2)
    return s


def chime_post():
    """A tall crook that leans in over the listener; its chimes hang at (0, 13.2, 4)."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, -3), (1.9, 0.5), (1.3, 0.9), (0.9, 2.0), (0.55, 2.3)], lambda i, k: (tone(STONE), PALE, PALE, BRASS)[min(i, 3)], 10)
    tube(s, smooth([(0, 1.6, 0), (0, 6, -0.9), (0, 11, -0.9), (0, 14.8, 0.8), (0, 15.6, 3.2), (0, 14.0, 4.8), (0, 13.0, 3.6), (0, 13.9, 2.9)], 18), np.linspace(0.62, 0.2, 18),
         lambda i, k: BRASS if i in (4, 9, 13) else (MINT if k % 3 else LEAF2), 6)
    for k in range(5):
        leaf(s, (0, 0.6, 0), 72 * k + 20, 2.6 + 0.4 * (k % 2), 1.3, LEAF if k % 2 else MINT, 0.9)
    flower(s, (0, 10.4, -1.7), 0.8, CORAL2)
    return s


def chimes():
    """Seven tubes under a hoop, hung from the origin."""
    s = Shape()
    ball(s, (0, 0, 0), 0.35, BRASS, 6)
    for k in range(3):
        s.beam((0, -0.1, 0), on(120 * k, 1.35, -1.2), 0.1, WOOD, 3)
    s.add(wave(1.45, 0, 0.24, 1, 12, BRASS), (0, -1.33, 0))
    for k in range(7):
        a, long = 360 / 7 * k, 3.0 + 0.62 * k
        s.beam(on(a, 1.45, -1.4), on(a, 1.45, -1.85), 0.08, WOOD, 3)
        s.cylinder(on(a, 1.45, -1.8 - long), 0.27, long, (PALE, shade(TEAL, 1.2), BRASS)[k % 3], 6)
    s.beam((0, -0.2, 0), (0, -4.4, 0), 0.08, WOOD, 3)
    ball(s, (0, -4.6, 0), 0.62, CORAL, 7)
    s.hull([(x, y, z) for x, y in ((0, -5.1), (0.8, -6.3), (-0.8, -6.3), (0, -7.6)) for z in (-0.07, 0.07)], INDIGO)
    return s


# ---------------------------------------------------------------- what the bells hold up
def garden(big):
    """A bowl of flowers, or one with a tree, under a bell that nothing holds. The origin is the bell's crown."""
    s = Shape()
    r, h, q, drop = (4.6, 5.6, 7.4, -17.5) if big else (3.4, 4.2, 5.0, -11.5)
    little(s, (0, 0, 0), r, h, BRASS, 12 if big else 10)
    for y, w in ((-0.62, 0.68),):  # a hoop on the bell
        lathe(s, (0, y * h, 0), [(w * r * 0.9, -0.22), (w * r + 0.16, -0.12), (w * r + 0.16, 0.12), (w * r * 0.9, 0.22)], PALE, 12 if big else 10)
    ball(s, (0, 0.25, 0), 0.5, CORAL, 6)
    for k in range(6 if big else 5):
        a = 360 / (6 if big else 5) * k
        tube(s, smooth([on(a, r * 0.94, -h * 0.97), on(a, (r + q) / 2 + 0.5, (drop - h) / 2), on(a, q * 0.97, drop + 0.4)], 5), [0.14] * 5, BRASS2, 3)
    depth = 4.6 if big else 3.4
    form = [(0.02, -depth - 0.9), (0.09, -depth), (0.45, -depth * 0.86), (0.78, -depth * 0.5), (0.95, -0.5), (1.07, 0), (1.07, 0.4), (0.9, 0.3), (0.02, 0.3)]
    lathe(s, (0, drop, 0), [(a * q, b) for a, b in form], lambda i, k: (BRASS, BRASS2, *((TEAL, INDIGO) if big else (INDIGO, VIOLET)), WALLS[1] if k % 2 else PALE, BRASS, BRASS, SOIL)[min(i, 7)] if i != 3 or k % 2 else PALE, 12)
    pick = np.random.default_rng(5 + big)
    count = 10 if big else 8
    for k in range(count):
        a, d = 360 / count * k, q * (0.72 if k % 2 else 0.6)
        blob(s, on(a, d, drop + 0.8), (3.0, 1.8 + 0.8 * pick.uniform(), 3.0), (LEAF, MINT)[k % 2], 0x8CC7A0, LEAF2, 10, k)
        posy(s, on(a, d, drop + 1.6), 2, 1.2, 0.1, 0.6, (BLOOM[k % 5], BLOOM[(k + 2) % 5]), k)
        if k % 2 == 0:  # what trails over the edge
            low = pick.uniform(3.0, 5.6) * (1.25 if big else 1)
            vine = smooth([on(a, q * 0.85, drop + 0.5), on(a, q * 1.12, drop + 0.5), on(a, q * 1.13, drop - low * 0.5), on(a + 5, q * 1.05, drop - low)], 7)
            tube(s, vine, np.linspace(0.18, 0.07, 7), LEAF2, 3)
            for i in range(2, 7):
                frill(s, vine[i], a + 80 * (-1) ** i, 1.2, 0.95, (LEAF, MINT)[i % 2])
            bud(s, vine[-1], 0.7, BLOOM[k // 2 % 3], True)
    if big:  # the tree fits inside the cords
        tube(s, smooth([(0, drop, 0), (0.5, drop + 2.6, 0.2), (-0.2, drop + 5.2, 0)], 6), np.linspace(0.8, 0.45, 6), WOOD, 6)
        for k, (x, y, z, w) in enumerate(((0, 7.0, 0, 5.4), (1.9, 5.7, 0.9, 3.8), (-1.9, 5.9, -0.4, 4.0), (0.1, 5.6, -1.9, 3.6), (-0.3, 5.5, 2.0, 3.4))):
            blob(s, (x, drop + y, z), (w, w * 0.8, w), (VIOLET, 0x9A8CC8, INDIGO)[k % 3], 0xB9AEDC, INDIGO, 13, k)
    else:
        for k in range(4):
            a = 90 * k + 30
            top = on(a, 1.6, drop + 4.4 + 0.5 * (k % 2))
            tube(s, smooth([on(a, 0.6, drop), on(a, 0.9, drop + 2.6), top, on(a, 2.6, top[1] - 0.4)], 6), np.linspace(0.18, 0.08, 6), LEAF2, 3)
            bud(s, on(a, 2.6, top[1] - 0.3), 1.05, (CORAL2, INDIGO)[k % 2], True)
    return s


def lamp():
    """A bluebell stem that offers its bell to the road. The bell hangs free below the ring at (0, 11.7, 3.4)."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.5, -3.5), (1.5, 0.35), (0.9, 0.9), (0.5, 1.7)], lambda i, k: (tone(STONE), PALE, BRASS)[min(i, 2)], 8)
    tube(s, smooth([(0, 1.2, 0), (0, 5, -0.7), (0, 9.4, -0.6), (0, 12.6, 0.9), (0, 13.1, 2.7), (0, 12.45, 3.4)], 11), np.linspace(0.5, 0.2, 11), lambda i, k: BRASS if i in (3, 7) else (MINT if k % 3 else LEAF2), 6)
    s.add(wave(0.95, 0, 0.22, 1, 8, BRASS), (0, 11.75, 3.4))  # the ring that hums
    s.beam((0, 12.5, 3.4), (0, 12.0, 2.5), 0.22, BRASS2, 5).beam((0, 12.5, 3.4), (0, 12.0, 4.3), 0.22, BRASS2, 5)
    for k in range(3):
        leaf(s, (0, 0.5, 0), 120 * k + 60, 2.1 + 0.5 * (k % 2), 1.1, LEAF if k % 2 else MINT, 1.0)
    return frill(s, (0, 7.4, -0.8), 180, 2.4, 1.2, LEAF)


def lamp_bell():
    return little(Shape(), (0, 0, 0), 1.6, 2.2, BRASS, 8, False)


def lamp_light():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.02, -3.0), (0.62, -2.2), (0.5, -1.5), (0.02, -0.9)], lambda i, k: shade(WARM, 0.94 + 0.08 * (k % 2)), 7)
    return s


# ---------------------------------------------------------------- hedges, stiles, lines over the road, water, wild flowers
def hedge():
    """Twelve studs of low hedge in three swells, in flower."""
    s, n = Shape(), 10
    rings = []
    for k in range(n):
        u = k / (n - 1)
        up = 2.3 + 0.8 * abs(math.sin(math.pi * 3 * u)) if 0 < k < n - 1 else 1.7
        w = 1.35 + 0.25 * abs(math.sin(math.pi * 3 * u)) if 0 < k < n - 1 else 0.8
        rings.append([(-6 + 12 * u, y, z) for y, z in ((-2.5, -w * 0.8), (0.4, -w), (up * 0.75, -w * 0.95), (up, -w * 0.4), (up, w * 0.4), (up * 0.75, w * 0.95), (0.4, w), (-2.5, w * 0.8))])
    loft(s, rings, lambda i, k: tone((LEAF2, MINT, LEAF, 0x8CC7A0, LEAF, MINT, LEAF2, LEAF2)[k], 0.08))
    pick = np.random.default_rng(8)
    for k in range(15):
        x, side = -5.4 + 10.8 * k / 14, (-1, 0, 1, 1, 0, -1)[k % 6]
        y = 2.3 + 0.8 * abs(math.sin(math.pi * 3 * (x + 6) / 12))
        p = (x, y - 0.15, pick.uniform(-0.3, 0.3)) if side == 0 else (x, y * pick.uniform(0.45, 0.72), side * 1.4)
        s.cylinder(p, 0.5, 0.35, BLOOM[k % 5], 5, 0, pitch=side * 80)
    return s


def stile():
    """Steps over the hedge, walked along Z, between two bell posts."""
    s = Shape()
    for side in (-1, 1):
        for k, y in enumerate((1.15, 2.3)):
            z = side * (3.3 - 1.25 * k)
            s.box((0, (y - 2.5) / 2, z), (4.6 - 0.3 * k, y + 2.5, 1.3), tone(STONE, 0.06), top=0.95)
            s.box((0, y + 0.06, z), (5.0 - 0.3 * k, 0.32, 1.5), PALE)
        lathe(s, (side * 3.0, 0, 0), [(0.9, -2.5), (0.9, 0.6), (0.55, 1.2), (0.45, 5.2), (0.85, 5.8), (0.6, 6.4), (0.02, 7.0)], lambda i, k: (STONE, PALE, PALE, BRASS, INDIGO, INDIGO)[min(i, 5)], 9)
    s.box((0, 0.35, 0), (4.4, 5.7, 1.4), tone(STONE, 0.05)).box((0, 3.32, 0), (4.8, 0.34, 1.7), PALE)
    return s


def stem():
    """A bellflower as tall as a house. It holds one end of a line over the road, at (0, 23, 0)."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.1, -5), (2.1, 0.6), (1.5, 1.1), (0.9, 3.0)], lambda i, k: (tone(STONE), PALE, BRASS)[min(i, 2)], 9)
    path = smooth([(0, 2, 0), (0, 8, -1.0), (0, 15, -1.0), (0, 21, 0), (0, 25.5, 0.6), (0, 27.4, 2.4), (0, 26.6, 4.2)], 16)
    tube(s, path, np.linspace(0.9, 0.3, 16), lambda i, k: BRASS if i in (4, 11) else (MINT if k % 3 else LEAF2), 7)
    ball(s, (0, 23, 0.2), 0.95, BRASS, 7)
    for k in range(5):
        leaf(s, (0, 0.8, 0), 72 * k + 15, 4.0 + 0.8 * (k % 2), 2.0, LEAF if k % 2 else MINT, 1.1)
    for y, a in ((9, 200), (15, 150)):
        petal(s, a, [(0.4, y, 0.2), (2.2, y + 1.9, 1.0), (4.4, y + 1.2, 0.06)], 0.22, LEAF)
    flower(s, (0, 26.7, 4.2), 1.9, CORAL2, sides=7)
    for k, (y, z, c) in enumerate(((21.4, -2.6, INDIGO), (24.4, -2.0, VIOLET))):
        tube(s, smooth([(0, y - 0.6, -0.4), (0, y + 0.9, -1.4), (0, y + 0.3, z)], 5), np.linspace(0.3, 0.16, 5), MINT, 4)
        flower(s, (0, y + 0.3, z), 1.2, c)
    return s


def line(long):
    """Bells and pennants on a slack line from end to end; the origin is its middle at the height of its ends."""
    s, n = Shape(), 16
    at = lambda u: np.array((u * long / 2, -4.6 * (1 - u * u), 0))  # noqa: E731
    tube(s, [at(u) for u in np.linspace(-1, 1, n)], [0.14] * n, WOOD, 3)
    for k, u in enumerate(np.linspace(-0.9, 0.9, 19)):
        p = at(u)
        if k % 3 == 0:
            r = 1.0 if k % 2 else 0.8
            little(s, p, r, r * 1.45, BRASS, 7, False)
        else:
            c = (CORAL, PALE, INDIGO, MINT)[k % 4]
            s.hull([p + (x, y, z) for x, y in ((-0.85, -0.05), (0.85, -0.05), (0.7, -1.2), (-0.7, -1.2), (0, -2.4)) for z in (-0.06, 0.06)], c)
    return s


POOL = 9.6


def pool():
    """A round basin on a bank: its foot reaches far down."""
    s = Shape()
    lathe(s, (0, 0, 0), [(POOL + 3.0, -14), (POOL + 2.5, -8.6), (POOL + 2.0, -5.2), (POOL + 1.5, -2.6), (POOL + 1.9, -2.3), (POOL + 1.7, -0.2), (POOL + 2.0, 0), (POOL + 2.0, 0.8), (POOL + 1.3, 1.1), (POOL + 0.1, 1.0), (POOL - 0.3, -0.6), (0.02, -1.6)],
          lambda i, k: (tone(FOOT, 0.07), tone(shade(STONE, 0.78), 0.1), tone(STONE, 0.1), PALE, tone((STONE, WALLS[1], WALLS[0])[(k * 5 + i) % 3], 0.09), PALE, tone(PALE, 0.04), PALE, tone(PALE, 0.05), TEAL, shade(TEAL, 0.8))[min(i, 10)], 30)
    for k in range(8):  # ribs that spread down the bank, and a bud on each
        a = 45 * k + 22.5
        petal(s, a, [(POOL + 1.6, -0.5, 0.75), (POOL + 2.3, -3.4, 0.6), (POOL + 2.9, -8, 0.7), (POOL + 3.8, -14, 1.0)], 0.9, PALE)
        s.cylinder(on(a, POOL + 1.4, 0.9), 0.95, 0.35, BRASS, 6)
        s.cylinder(on(a, POOL + 1.4, 1.24), 0.8, 1.1, INDIGO, 6, 0)
    return s


def pool_water():
    s = Shape()
    rings = ((0.02, 3), (3, 6.2), (6.2, POOL + 0.05))
    pts = [on(360 * k / 28, r, 0.0) for r in (3, 6.2, POOL + 0.05) for k in range(28)] + [(0, 0.0, 0)]
    faces = [(84, k, (k + 1) % 28) for k in range(28)]
    faces += [(i * 28 + k, i * 28 + 28 + k, i * 28 + 28 + (k + 1) % 28, i * 28 + (k + 1) % 28) for i in range(2) for k in range(28)]
    return s.poly(pts, faces, [shade((FOAM, WATER, shade(WATER, 0.9))[k // 28] if k // 28 else mix(WATER, FOAM, 0.4), 1 + 0.05 * (k % 3 - 1)) for k in range(len(rings) * 28)])


def spout(gap):
    """A brass lip that carries the upper pool's water out over the lower one. The origin is the upper pool's middle."""
    s = Shape()
    a, b = POOL - 0.4, POOL + 2.6 + gap
    s.hull([(x, y, z) for z, y0 in ((a, 0.2), (b, -0.15)) for x, y in ((-1.7, y0), (1.7, y0), (-1.2, y0 - 0.7), (1.2, y0 - 0.7))], BRASS2)
    for side in (-1, 1):
        s.hull([(side * x, y + h, z) for z, y in ((a, 0.2), (b + 0.3, -0.15)) for x, h in ((1.4, 0), (2.0, 0), (1.6, 1.15), (2.1, 1.05))], BRASS)
        ball(s, (side * 1.85, 1.0, b + 0.3), 0.5, CORAL, 7)
    return s


def fall(gap, drop):
    s = Shape()
    a, b = POOL - 0.2, POOL + 2.6 + gap
    path = [(a, 0.62), (b, 0.3), (b + 0.9, -0.5), (b + 1.5, -drop * 0.5 - 0.4), (b + 1.7, -drop - 0.3)]
    for k, ((z0, y0), (z1, y1)) in enumerate(zip(path, path[1:])):
        for j in range(3):
            x0, x1, c = -1.35 + 0.9 * j, -0.45 + 0.9 * j, (WATER, FOAM, shade(WATER, 1.12))[(j + k) % 3]
            lift = 0.12 * (j == 1)
            d = (0, 0.16) if k < 1 else (0.3, 0)
            s.hull([(x, y + lift + e * d[1], z + lift - e * d[0]) for x in (x0, x1) for z, y in ((z0, y0), (z1, y1)) for e in (0, 1)], c)
    for k in range(5):
        s.rock((-1.8 + 0.9 * k, -drop, b + 1.7 + 0.4 * (k % 2)), (1.2, 0.8, 1.2), FOAM, k, 9)
    return s


def blooms(kind):
    """A clump of wild bellflowers, taller than a player."""
    s, pick = Shape(), np.random.default_rng(40 + kind)
    for k in range(5):
        leaf(s, (pick.uniform(-0.8, 0.8), 0, pick.uniform(-0.8, 0.8)), 72 * k + pick.uniform(-12, 12), pick.uniform(2.2, 3.4), 1.1, (LEAF, MINT, LEAF2)[k % 3], 0.8)
    for k in range(5 if kind else 4):
        a, high = 360 / (5 if kind else 4) * k + pick.uniform(-15, 15), pick.uniform(4.6, 9.2)
        path = smooth([on(a, 0.4, -0.6), on(a, 0.8, high * 0.55), on(a, 1.6, high), on(a, 2.9, high + 0.1), on(a, 3.5, high - 0.8)], 8)
        tube(s, path, np.linspace(0.26, 0.1, 8), LEAF2, 3)
        c = ((INDIGO, VIOLET, 0x9A8CC8), (CORAL2, 0xE9D9C2, VIOLET))[kind][k % 3]
        flower(s, path[-1], pick.uniform(0.85, 1.25), c)
        for i, side in ((4, -1), (5, 1)):
            q = np.array(path[i]) + np.array(on(a + 90 * side, 0.7, 0.2))
            s.beam(path[i], q, 0.1, LEAF2, 3)
            bud(s, q, pick.uniform(0.6, 0.85), c, True)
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
        return self.off_road(p) > r + 0.6 and self.off_house(p) > r and all(math.hypot(p[0] - q[0], p[1] - q[1]) > r + d + 1 for q, d in self.used) \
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
    kit.mesh("BW_HALL_PANE_GLOW", pane(), solid=False, effect="Lamp")
    kit.mesh("BW_HALL_LINTEL", lintel())
    kit.mesh("BW_HALL_DOOR", door(), solid=False)
    kit.mesh("BW_HALL_TERRACE", terrace())
    kit.mesh("BW_HALL_LAMP_GLOW", hall_lamps(), solid=False, effect="Lamp")
    kit.mesh("BW_HALL_BRIM", brim())
    kit.mesh("BW_STAIR_LOW", stair(0, 9))
    kit.mesh("BW_STAIR_HIGH", stair(9, STEPS))
    kit.mesh("BW_FORK", fork(), solid=False)
    kit.mesh("BW_GREAT_BELL", bell(8.6, 15.5, 22, (BRASS, shade(BRASS, 0.93), BRASS2), PALE, TEAL), solid=False, anim="Sway")
    kit.mesh("BW_GREAT_HEART_GLOW", heart(), solid=False, anim="Sway", effect="Glow")
    kit.mesh("BW_SOUND_GLOW", wave(11.0, 0.9, 0.62, 8, 40), solid=False, anim="Spin")
    kit.mesh("BW_ORBIT", orbit(), solid=False, anim="Spin")
    kit.mesh("BW_ORBIT_GLOW", wave(20.5, 1.2, 0.55, 9, 63), solid=False, anim="Spin")
    kit.mesh("BW_HALL_SEAT", hall_seat())
    kit.mesh("BW_HALL_RACK", rack())
    kit.mesh("BW_HAND_BELL", hand_bell(), solid=False)
    for n, (x, h) in enumerate(((-1.2, 3.8), (1.2, 3.8), (0, 7.1))):
        kit.show("BW_HALL_RACK", f"SHELF_{n + 1}", (x, h, 1.0), (1.2, 2.2, 1.2), "BW_HAND_BELL")
    kit.mesh("BW_TUNER", tuner())
    kit.mesh("BW_TUNER_FORK", tuner_fork(), solid=False, anim="Hover")
    kit.fit("BW_TUNER", "BW_TUNER_FORK", (0, 5.6, 0))

    def put(mesh, local=(0, 0, 0), yaw=0.0, scale=1.0):
        p = turn(np.array(local, float) * k, t["yaw"])
        kit.place(mesh, t["at"][0] + p[0], t["at"][1] + p[2], t["yaw"] + yaw, y=y + p[1], scale=round(k * scale, 4))
    for mesh in ("BW_HALL_FLOOR", "BW_HALL_LINTEL", "BW_HALL_TERRACE", "BW_HALL_LAMP_GLOW", "BW_STAIR_LOW", "BW_STAIR_HIGH", "BW_FORK"):
        put(mesh)
    for n in range(8):
        if n:
            put("BW_HALL_WALL", yaw=45 * n)
            put("BW_HALL_PANE_GLOW", yaw=45 * n)
        if n != 3:  # the stair comes in here
            put("BW_HALL_BRIM", yaw=45 * n)
        if n in (3, 4, 5):
            put("BW_HALL_SEAT", yaw=45 * n)
    hinge = on(22.0, 14.4, 0.42)
    put("BW_HALL_DOOR", hinge, -98)
    put("BW_HALL_DOOR", (-hinge[0], hinge[1], hinge[2]), -82)
    for a in (67.5, -67.5):
        put("BW_HALL_RACK", on(a, 11.55, 0.35), a + 180)
    put("BW_TUNER", (0, 0.15, 0))
    put("BW_GREAT_BELL", (0, 67, 0))
    put("BW_GREAT_HEART_GLOW", (0, 67, 0))
    for h, size in ((46.6, 0.92), (59, 1.0), (70.5, 0.8)):
        put("BW_SOUND_GLOW", (0, h, 0), scale=size)
    put("BW_ORBIT", (0, 58, 0))
    put("BW_ORBIT_GLOW", (0, 58, 0))
    v.take(t["at"], 23 * k)
    return y


def lay_green(kit, v):
    """The green, and what stands on its landing: chimes, beds and benches between the ways to the shops."""
    m = v.middle
    high = max(ground(*(m + np.array(on(a, r))[[0, 2]])) for a in range(0, 360, 15) for r in (0, 10, 20, 28, GREEN + 2))
    steps = 0
    for steps in range(8):
        r = GREEN + 2 + LANDING + TREAD * steps
        if min(ground(*(m + np.array(on(a, r + 0.5))[[0, 2]])) for a in range(0, 360, 8)) > high + 0.12 - DROP * (steps + 1) - DROP:
            break
    v.reach = GREEN + 2 + LANDING + TREAD * steps
    print("GREEN top", round(high + 0.12, 2), "steps", steps + 2, "reach", v.reach, flush=True)
    top = high + 0.12
    kit.mesh("BW_GREEN", green(steps))
    kit.mesh("BW_GREEN_GLOW", ripple(), solid=False, effect="Glow")
    kit.mesh("BW_BED", bed())
    kit.mesh("BW_BENCH", bench())
    kit.mesh("BW_CHIME_POST", chime_post())
    kit.mesh("BW_CHIMES", chimes(), solid=False, anim="Sway")
    kit.fit("BW_CHIME_POST", "BW_CHIMES", (0, 13.0, 3.7))
    kit.place("BW_GREEN", *m, y=top)
    kit.place("BW_GREEN_GLOW", *m, y=top)
    ways = [math.degrees(math.atan2(*(np.array(h["at"]) - m))) for h in v.houses if h["kind"] in ("shop", "inn", "landmark") and np.hypot(*(np.array(h["at"]) - m)) < 130]

    def clear(a, half):
        spots = [m + np.array(on(a + e * half, r))[[0, 2]] for e in (-1, 0, 1) for r in (GREEN + 3, GREEN + 10)]
        return all(v.off_road(p) > 1 and v.off_house(p) > 0 for p in spots) and all(abs((a - w + 180) % 360 - 180) > half + 6 for w in ways)
    # From one side of the roads round to the other, taking whatever comes next in turn and fits.
    a, n, count = 0.0, 0, {}
    kinds = (("BW_CHIME_POST", 4.2), ("BW_BED", 11.6), ("BW_BENCH", 8.2))
    while a < 360:
        for j in range(3):
            mesh, half = kinds[(n + j) % 3]
            if a + 2 * half < 360 and clear(a + half, half):
                break
        else:
            a += 1.5
            continue
        at = m if mesh == "BW_BED" else m + np.array(on(a + half, GREEN + (7.6 if mesh == "BW_CHIME_POST" else 6.2)))[[0, 2]]
        kit.place(mesh, *at, a + half + (0 if mesh == "BW_BED" else 180), y=top - DROP + 0.07)
        count[mesh] = count.get(mesh, 0) + 1
        a, n = a + 2 * half, n + j + 1
    print("LANDING", count, flush=True)
    return top


def main():
    kit, v = Set("city_bellmeadow_works"), Village()
    m = v.middle
    high = lay_green(kit, v)
    floor = raise_tower(kit, v)
    level = lambda p, r: [ground(p[0] + math.cos(a) * r, p[1] + math.sin(a) * r) for a in np.arange(0, 6.2, 0.7)] + [ground(*p)]  # noqa: E731

    # The singing pools: on the nearest free slope, one above the other.
    kit.mesh("BW_POOL", pool())
    kit.mesh("BW_POOL_WATER", pool_water(), solid=False, effect="Water")
    kit.mesh("BW_BLOOMS_A", blooms(0), solid=False, anim="Foliage")
    kit.mesh("BW_BLOOMS_B", blooms(1), solid=False, anim="Foliage")
    kit.mesh("BW_GARDEN_SMALL", garden(False), solid=False, anim="Sway")
    kit.mesh("BW_GARDEN_LARGE", garden(True), solid=False, anim="Sway")
    kit.mesh("BW_HUM_GLOW", wave(2.6, 0.36, 0.28, 5, 20), solid=False, anim="Spin")
    kit.fit("BW_GARDEN_SMALL", "BW_HUM_GLOW", (0, -5.4, 0))
    kit.fit("BW_GARDEN_LARGE", "BW_HUM_GLOW", (0, -7.2, 0), scale=1.35)
    kit.fit("BW_POOL", "BW_POOL_WATER", (0, 0.5, 0))
    apart, pools = 2 * POOL + 5.5, []
    best = None
    for r in np.arange(v.reach + 14, 150, 4):
        for a in range(0, 360, 6):
            p = m + np.array(on(a, r))[[0, 2]]
            if not v.free(p, 13.5) or np.ptp(level(p, POOL + 2.5)) > 7:
                continue
            for b in range(0, 360, 20):
                d = np.array(on(b, 1))[[0, 2]]
                q = p + d * apart
                if v.free(q, 13.5) and np.ptp(level(q, POOL + 2.5)) < 7:
                    fall_ = max(level(p, POOL + 1.5)) - max(level(q, POOL + 1.5))
                    if 2.5 < fall_ < 7 and (best is None or r + abs(fall_ - 4.5) * 6 < best[0]):
                        best = (r + abs(fall_ - 4.5) * 6, p, q, b, fall_)
    if best:
        _, p, q, b, _ = best
        ya, yb = (max(level(w, POOL + 1.5)) + 0.3 for w in (p, q))
        kit.mesh("BW_SPOUT", spout(0), solid=False)
        kit.mesh("BW_FALL", fall(0, ya - yb), solid=False, effect="Fall")
        for w, y in ((p, ya), (q, yb)):
            kit.place("BW_POOL", *w, b, y=y)
            v.take(w, 13.5)
            pools.append((w, y))
        for mesh in ("BW_SPOUT", "BW_FALL"):
            kit.place(mesh, *p, b, y=ya)
        kit.place("BW_GARDEN_LARGE", *q, b, y=yb + 34)
        kit.place("BW_GARDEN_SMALL", *(p - (q - p) * 0.12), b + 40, y=ya + 27)
        side = np.array(on(b + 90, 1))[[0, 2]]
        for n, (w, e) in enumerate(((p, 1), (p, -1), (q, 1), (q, -1), ((p + q) / 2, 1), ((p + q) / 2, -1))):
            c = w + side * e * (15 if n < 4 else 11)
            if v.free(c, 1.5) and n < 4:
                kit.place(f"BW_BLOOMS_{'AB'[n % 2]}", *c, 70 * n, y=ground(*c) - 0.3)
    print("POOLS", [(np.round(w, 1).tolist(), round(y, 1)) for w, y in pools], flush=True)

    # Along both roads: lines overhead, lamps, hedges with stiles, benches.
    kit.mesh("BW_STEM", stem())
    span = 2 * (v.roads[0][1] + 4.5)
    kit.mesh("BW_LINE", line(span), solid=False, anim="Sway")
    kit.mesh("BW_LAMP", lamp())
    kit.mesh("BW_LAMP_BELL", lamp_bell(), solid=False, anim="Sway")
    kit.mesh("BW_LAMP_GLOW", lamp_light(), solid=False, effect="Lamp")
    kit.fit("BW_LAMP", "BW_LAMP_BELL", (0, 11.15, 3.4))
    kit.fit("BW_LAMP", "BW_LAMP_GLOW", (0, 11.15, 3.4))
    kit.mesh("BW_HEDGE", hedge())
    kit.mesh("BW_STILE", stile())
    for near in (98, 206):
        rows = zip(*(list(v.beside(4.5, near - 14, near + 15, 4, side)) for side in (-1, 1)))
        done = set()
        for (p, yaw, mid), (q, back, _) in sorted(rows, key=lambda w: abs(np.hypot(*(w[0][2] - m)) - near)):
            road = min(range(len(v.roads)), key=lambda i: np.hypot(*(v.roads[i][0] - mid).T).min())
            if road in done or abs(ground(*p) - ground(*q)) > 1.6 or not (v.free(p, 2.2) and v.free(q, 2.2)):
                continue
            done.add(road)
            top = max(ground(*p), ground(*q)) + 0.1
            for w, a in ((p, yaw), (q, back)):
                kit.place("BW_STEM", *w, a, y=top)
                v.take(w, 2.4)
            kit.place("BW_LINE", *((p + q) / 2), yaw + 90, y=top + 23)
    lamps = []

    def light(p, yaw, apart_):
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > apart_ for q in lamps) and v.free(p, 2.0):
            kit.place("BW_LAMP", *p, yaw, y=min(level(p, 1.4)) + 0.4)
            lamps.append(tuple(p))
            v.take(p, 2.0)
    for side in (-1, 1):
        for p, yaw, _ in v.beside(5.6, 62 + (side > 0) * 20, 232, 6, side):
            light(p, yaw, 50)
    for h in sorted(v.plan["lots"], key=lambda h: np.hypot(*(np.array(h["at"]) - m))):  # and by the doors of the houses off the roads
        for e in (1, -1):
            clear = (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5.4
            d = turn((e * (h["wide"] / 2 + 2), 0, h["deep"] / 2 + clear), h["yaw"])
            light((h["at"][0] + d[0], h["at"][1] + d[2]), h["yaw"] + 180, 72)
    for side in (-1, 1):
        n = 0
        for p, yaw, _ in v.beside(4.2, 60, 215, 12.6, side):
            along = np.array(on(yaw + 90, 1))[[0, 2]]
            y = [ground(*(p + along * e)) for e in (-5.8, 0, 5.8)]
            if max(y) - min(y) < 1.6 and all(v.free(p + along * e, 1.5) for e in (-5, 0, 5)):
                n += 1
                w = [p + along * e for e in (-4, 0, 4)]
                if n % 4 == 3:
                    kit.place("BW_STILE", *p, yaw, y=max(y) + 0.02)
                else:
                    kit.place("BW_HEDGE", *p, yaw, y=(max(y) + min(y)) / 2)
                for q in w:
                    v.take(q, 1.2)

    # Gardens in the air: round the green and the tower first, then over whatever ground is free among the houses.
    hung = []
    spots = [(a, r) for r in (v.reach + 7, 78, 108, 150, 196) for a in range(0, 360, 10)]
    for a, r in spots:
        p = m + np.array(on(a, r))[[0, 2]]
        if len(hung) < 6 and v.free(p, 6) and all(math.hypot(*(p - q)) > 52 for q in hung) and all(math.hypot(*(p - w)) > 24 for w, _ in pools):
            large = len(hung) % 3 == 1
            kit.place("BW_GARDEN_LARGE" if large else "BW_GARDEN_SMALL", *p, a * 3.7, y=max(level(p, 6)) + (35 if large else 26) + rng.uniform(0, 3))
            hung.append(p)
            v.take(p, 5.5)
            c = p + np.array(on(a * 7.0, 3.4))[[0, 2]]
            if len(hung) % 2:
                kit.place(f"BW_BLOOMS_{'AB'[len(hung) // 2 % 2]}", *c, a, y=ground(*c) - 0.3)
    for n, a in enumerate((150, 178, 206, 234)):  # wild flowers behind the tower and at the feet of its stair
        c = np.array(v.tower["at"]) + np.array(on(v.tower["yaw"] + (58, -62, -100, -34)[n], 20.5 if n else 24.5))[[0, 2]]
        if v.off_road(c) > 5.5:
            kit.place(f"BW_BLOOMS_{'AB'[n % 2]}", *c, a, y=ground(*c) - 0.3)
    seats = 0
    for h in v.plan["lots"]:  # a bench facing every third free front
        d = turn((-(h["wide"] / 2 - 4), 0, h["deep"] / 2 + (SHOP_FRONT if h["kind"] == "shop" else FRONT) + 5.6), h["yaw"])
        p = np.array((h["at"][0] + d[0], h["at"][1] + d[2]))
        y = level(p, 3)
        if seats < 6 and v.free(p, 4.8) and max(y) - min(y) < 1.4:
            kit.place("BW_BENCH", *p, h["yaw"] + 180, y=min(y) + 0.25)
            v.take(p, 4.8)
            seats += 1
    print("LAMPS", len(lamps), "GARDENS", len(hung), "SEATS", seats, flush=True)
    kit.free(*(k for k in kit.meshes if k not in ("BW_LAMP", "BW_BENCH", "BW_HEDGE")))  # heights are worked out above

    t, eye = np.array(v.tower["at"]), floor + 6
    way = (t - m) / np.hypot(*(t - m))
    side = np.array([-way[1], way[0]])
    see = lambda name, p, y, q, h: kit.view(name, (p[0], y, p[1]), (q[0], h, q[1]))  # noqa: E731
    see("tower", m - way * 36 + side * 6, eye + 2, t, floor + 34)
    see("above", m - way * 150 + side * 110, floor + 120, (m + t) / 2, floor + 6)
    see("door", t - way * 34 + side * 9, eye, t, floor + 9)
    see("room", t - way * 9.5 + side * 2, eye + 2, t + way * 12, floor + 6)
    see("terrace", t + way * 12.5 - side * 5, floor + RISE + 5.5, t - way * 8, floor + RISE + 22)
    see("green", m + way * 22 + side * 14, eye, m - way * 40 - side * 8, floor + 5)
    see("shops", m - way * 78 + side * 4, high - 1, m, high + 7)
    if pools:
        p, q = pools[0][0], pools[1][0]
        d = (q - p) / np.hypot(*(q - p))
        e = np.array([-d[1], d[0]])
        c = q + d * 16 + e * 40
        see("pools", c, pools[0][1] + 14, (p + q) / 2, pools[0][1] + 4)
    way_, half = v.roads[0]
    p, q = way_[len(way_) * 7 // 10], way_[len(way_) // 5]
    see("road", p, ground(*p) + 6, q, ground(*q) + 12)
    see("map", m + way * 10 + side * 1, floor + 420, m + way * 11, floor)
    kit.finish()


if __name__ == "__main__":
    main()
