"""Wayhaven's two castle wards: the inner wall with its gate and ramp, the ten ward buildings, the training yard, the royal
gardens, the light lifts, and the water and stairs of the chasm.

The outer wall (city_wayhaven.py) is grey, blocky and made to be shot at. This is the next layer in, so it is ivory and gold: a
tall arcade holds up the inner ward, the wall above it is all windows, and its crest hangs clear on a line of light. Ward
buildings share a few shells of wall; the roof, the sign over the door and what stands inside tell them apart.

Walls and buildings face +Z. Local Y = 0 is the ground of the ward they stand on. Where things stand comes from
continent/castle_hill.py and continent/wayhaven.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground
import castle_hill as hill
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, SLAB, STONE, VIOLET, crystal, face, hoop, horn, rose, stair, tone
from town_wayhaven import lathe, shade, star

IVORY, TEAL, ROSE_RED, MOSS, WARM = 0xF3EDE0, 0x3E8C97, 0xA8567E, 0x4F7D63, 0xE8792E
GRAIN, CLOTH, STEEL, SOIL = 0xD9B65C, 0x8E7FD6, 0x9AA3BF, 0x4A3F5E
RISE = hill.INNER_Y - hill.OUTER_Y  # what the inner wall holds up
WAY_IN = 138  # the inner gate's angle
BAY = 7.5  # degrees of inner wall in one bay
DOWN = -RISE - 8  # foot of everything on the inner wall
rng = np.random.default_rng(21)


# ---------------------------------------------------------------- shapes used throughout
def curve(radius, turn=0.0):
    """Points on a curved wall: x along it from the middle, y up, q outwards from its middle line."""
    def at(x, y, q):
        a = math.radians(turn) + x / radius
        return (math.sin(a) * (radius + q), y, math.cos(a) * (radius + q) - radius)
    return at


def slab(s, at, x, y, q, color, lean=(0, 0)):
    """A block on such a wall; lean moves its upper edges outwards."""
    return s.hull([at(a, h, b + (lean[i] if k else 0)) for a in x for k, h in enumerate(y) for i, b in enumerate(q)], color)


def flat(x, y, q):
    return (x, y, q)


def lancet(s, at, x, half, low, spring, tip, q, color):
    """A tall pointed panel."""
    return s.hull([at(x + a, h, b) for a, h in ((-half, low), (half, low), (half, spring), (-half, spring), (0, tip)) for b in q], color)


def frame(s, at, x, half, low, spring, tip, wide, q, color, sill=GOLD):
    """The border of a lancet, open in the middle."""
    k = wide * (1 + (tip - spring) / (2 * half) * 0.6)
    for side in (-1, 1):
        slab(s, at, sorted((x + side * half, x + side * (half + wide))), (low, spring), q, color)
        s.hull([at(x + side * a, h, b) for a, h in ((half, spring), (half + wide, spring), (0, tip), (0, tip + k)) for b in q], color)
    return slab(s, at, (x - half - wide * 1.5, x + half + wide * 1.5), (low - wide, low), (q[0], q[1] + (0.35 if q[1] > q[0] else -0.35)), sill)


def quad(s, pts, outward, color):
    a, b, c = (np.array(p, float) for p in pts[:3])
    s.poly(pts, [(0, 1, 2, 3) if np.cross(b - a, c - a) @ np.array(outward, float) > 0 else (3, 2, 1, 0)], color)


def shell(s, rings, color, z=0.0, cut=6.0):
    """Closed solid of rectangles from bottom to top: (half width, half depth, y). color(band) or one colour. Long sides are
    split about every `cut` studs, so a roof shows its plates."""
    pick = color if callable(color) else lambda i: color
    for i, ((w0, d0, y0), (w1, d1, y1)) in enumerate(zip(rings, rings[1:])):
        for nx, nz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = max(1, round(2 * (d0 if nx else w0) / cut)) if cut else 1
            up = (w0 + d0 - w1 - d1) * 0.5
            for k in range(n):
                t = (2 * k / n - 1, 2 * (k + 1) / n - 1)
                pts = [((nx * w, y, z + e * d) if nx else (e * w, y, z + nz * d)) for w, d, y, ends in ((w0, d0, y0, t), (w1, d1, y1, t[::-1])) for e in ends]
                quad(s, pts, (nx * abs(y1 - y0), up, nz * abs(y1 - y0)), pick(i))
    for (w, d, y), up in ((rings[0], -1), (rings[-1], 1)):
        quad(s, [(-w, y, z - d), (w, y, z - d), (w, y, z + d), (-w, y, z + d)], (0, up, 0), pick(0 if up < 0 else len(rings) - 2))
    return s


def tube(s, points, color, sides=6):
    """A bent stem: (x, y, z, radius) from foot to tip."""
    for k, (a, b) in enumerate(zip(points, points[1:])):
        ring = [2 * math.pi * i / sides for i in range(sides)]
        s.hull([(p[0] + math.cos(t) * p[3], p[1], p[2] + math.sin(t) * p[3]) for p in (a, b) for t in ring], color if isinstance(color, int) else color[k % len(color)])
    return s


def prism(s, outline, y, color, grow=(0, 0)):
    """A convex plan drawn up from y[0] to y[1], pushed out by grow at each end."""
    mid = np.mean(outline, 0)
    pts = []
    for h, g in zip(y, grow):
        for p in outline:
            d = np.array(p) - mid
            q = np.array(p) + d / np.hypot(*d) * g
            pts.append((q[0], h, q[1]))
    return s.hull(pts, color)


# ---------------------------------------------------------------- the inner wall
def bay(s, light, turn, lit):
    """One bay: the arcade that holds up the ward, the windowed wall over it, and the crest that hangs above on light."""
    at, half = curve(hill.INNER_R, turn), math.radians(BAY / 2) * hill.INNER_R
    for a, b in ((-half, 0), (0, half)):
        slab(s, at, (a, b), (DOWN, -31), (-3, 8.2), DARK, (0, -0.9))
        slab(s, at, (a, b), (-31, -29.8), (-3, 6.9), GOLD)
        slab(s, at, (a, b), (DOWN, -1.6), (-5.4, 4.6), shade(STONE, 0.9))
        slab(s, at, (a, b), (-3.4, -1.9), (4, 6.6), GOLD, (0, 0.8))
        slab(s, at, (a, b), (-1.9, 1.3), (-6.7, 7.6), IVORY, (0.3, 0.9))
        slab(s, at, (a, b), (1.3, 28.6), (-4.4, 3), shade(IVORY, 0.93))
        slab(s, at, (a, b), (1.3, 4), (-5.3, 3.9), shade(STONE, 1.06), (0.3, -0.3))
        slab(s, at, (a, b), (27.2, 28.7), (-5.2, 3.9), GOLD)
        slab(s, at, (a, b), (31.2, 34.6), (-5, 3.6), IVORY, (-0.8, 1.4))
        slab(s, at, (a, b), (34.6, 35.5), (-6.2, 5.4), GOLD)
    slab(light, at, (-half, half), (29.2, 30.7), (-2.6, 1.4), LIGHT)
    # The arcade: big pale blocks round one tall arch.
    y = -29.6
    for row, tall in enumerate((5.6, 5.2, 5.0, 4.8, 5.2)):
        for side in (-1, 1):
            edge = 5.6 if row < 3 else 4.4 - (row - 3) * 3.4
            cut = [edge, 7.6] if row < 3 else [edge, (edge + 7.6) / 2 + rng.uniform(-0.4, 0.4), 7.6]
            for a, b in zip(cut, cut[1:]):
                slab(s, at, sorted((side * (a + 0.1), side * (b - 0.1))), (y + 0.12, y + tall - 0.12), (4.4, 5.2 + rng.uniform(0, 0.35)), tone(shade(STONE, 1.1), 0.05))
        y += tall
    frame(s, at, 0, 4.4, -28.6, -14.5, -6.6, 1.1, (4.4, 6.6), IVORY)
    lancet(s, at, 0, 4.4, -28.6, -14.5, -6.6, (4.4, 4.9), shade(INDIGO, 0.8))
    if lit:  # light runs down the arch in five strands, longest in the middle
        for k in range(-2, 3):
            top = -9.4 - abs(k) * 2.6
            light.hull([at(k * 1.65 + a, h, b) for a, h in ((-0.42, top), (0.42, top), (0, top + 1.6), (0, -26.4 + abs(k) * 3.4)) for b in (4.8, 5.4)], LIGHT)
    else:
        for k in (-1, 1):
            slab(s, at, (k * 2.3 - 0.35, k * 2.3 + 0.35), (-28, -13), (4.8, 5.5), VIOLET)
        rosette = star(3.7, (GOLD, IVORY), 8, 0.36, 0.7, flat=False)
        a = math.radians(turn)
        s.add(rosette, at(0, -16, 4.8), yaw=math.degrees(a))
    # Windows above: three together outside, the same three as blind panels towards the ward.
    for x, w, spring, tip in ((0, 1.55, 18.5, 23.4), (-4.3, 1.15, 14.5, 18.2), (4.3, 1.15, 14.5, 18.2)):
        frame(s, at, x, w, 6.2, spring, tip, 0.5, (2.9, 3.8), GOLD if x == 0 else shade(GOLD, 0.92))
        frame(s, at, x, w, 6.2, spring, tip, 0.5, (-4.3, -5.0), GOLD if x == 0 else IVORY)
        lancet(light if lit else s, at, x, w, 6.2, spring, tip, (2.8, 3.35), LIGHT if lit else INDIGO)
        lancet(light if lit else s, at, x, w, 6.2, spring, tip, (-4.2, -4.7), LIGHT if lit else VIOLET)
    for low, high in ((4.4, 11), (11.3, 18.4), (18.7, 26.6)):
        for side in (-1, 1):
            for q in ((2.9, 3.25 + rng.uniform(0, 0.2)), (-4.65 - rng.uniform(0, 0.2), -4.3)):
                x = (6.3, 7.9) if low < 18 else (2.9, 7.9)
                slab(s, at, sorted((side * x[0], side * x[1])), (low, high), q, tone(IVORY, 0.035))
    for x, top, w in ((-half / 2, 45, 4.3), (half / 2, 45, 4.3)):  # the crest: a crown of pointed leaves
        for k, (grow, q, c) in enumerate(((1, (2.6, 4.3), IVORY), (0.66, (2.2, 4.8), INDIGO))):
            s.hull([at(x + a * w * grow, 35.5 + (h - 35.5) * (0.98 if k else 1) + (0.6 if k else 0) - (3 if k and h > 40 else 0), b + (h - 35.5) * 0.14)
                    for a, h in ((-0.86, 35.3), (0.86, 35.3), (-1, 38.4), (1, 38.4), (-0.5, 42), (0.5, 42), (0, top)) for b in q], c)
    # The pier at the bay's left edge, shared with its neighbour.
    for x, w, q in ((-1.75, 0.65, 7.1), (0, 0.95, 7.9), (1.75, 0.65, 7.1)):
        slab(s, at, (x - half - w, x - half + w), (-31, -3.2), (4, q), tone(IVORY, 0.02), (0, -0.7))
    slab(s, at, (-half - 2.9, -half + 2.9), (DOWN, -30), (3, 8.45), shade(DARK, 1.12), (0, -0.3))
    slab(s, at, (-half - 2.9, -half + 2.9), (-30, -28.6), (3, 8.3), GOLD)
    slab(s, at, (-half - 2.65, -half + 2.65), (-4.4, 1.7), (3, 7.2), IVORY, (0, 1.3))
    slab(s, at, (-half - 1.5, -half + 1.5), (1.7, 28.9), (-5.7, 4.7), IVORY, (0.3, -0.5))
    slab(s, at, (-half - 1.9, -half + 1.9), (20.6, 22), (-6.1, 5), GOLD)
    spike = [(31, 5.4, 10.6), (36, 6.7, 3.4), (43, 7.4, 2.6), (49, 6.2, 1.8), (54, 3.8, 0.5)]
    horn(s, -half / math.radians(BAY / 2) / hill.INNER_R, spike, 2.7, IVORY, radius=hill.INNER_R, turn=BAY) if turn == 0 else \
        horn(s, (turn - BAY / 2) / BAY, spike, 2.7, IVORY, radius=hill.INNER_R, turn=2 * BAY)


def inner_wall(bays):
    s, light = Shape(), Shape()
    for k in range(bays):
        bay(s, light, (k - (bays - 1) / 2) * BAY, k == 0 and bays > 1)
    return s, light


def inner_tower():
    """Springs out of the wall high up, so nothing blocks the ramp that passes under it. Its upper half hangs over a crystal."""
    s = Shape()
    rings = [(0.6, -23), (4.6, -15), (7.6, -6), (9.4, 0.4), (9.4, 1.9), (7.9, 3.4), (7.3, 14), (7.1, 26), (7.2, 34), (8.6, 37), (8.6, 38.4), (7, 39.6), (6.4, 50), (8.8, 57), (9.2, 58.6), (8.4, 60), (3, 61)]
    band = {0: DARK, 1: DARK, 3: GOLD, 9: GOLD, 13: GOLD, 14: IVORY, 15: INDIGO}
    lathe(s, (0, 0, 0), rings, lambda i, k: band.get(i, tone(IVORY if (k + i) % 3 else shade(STONE, 1.12), 0.03)), 12)
    for k in range(6):
        one = Shape()
        horn(one, 0, [(-14, 6.4, 2.6), (0, 10.6, 3), (12, 8.7, 1.8), (36, 8.2, 1.4)], 2.2, IVORY, tip=IVORY, radius=0, turn=0)
        horn(one, 0, [(56, 8.8, 2), (64, 11.4, 2), (72, 11.8, 1.6), (80, 9.4, 0.4)], 2.2, IVORY, radius=0, turn=0)
        s.add(one, yaw=60 * k + 30)
    return s


def tower_light():
    s = Shape()
    for k in range(6):
        one = Shape()
        lancet(one, flat, 0, 1.05, 9, 26, 31, (5.6, 7.75), LIGHT)
        s.add(one, yaw=60 * k)
    return s.add(crystal(4, 16), (0, 68, 0))


def tower_top():
    """The hanging half, y = 0 at its lowest point."""
    s = Shape()
    rings = [(0.1, 0), (3.6, 3), (6.6, 7), (7.6, 10), (7.6, 11.6), (6.2, 12.6), (5.6, 22), (6.6, 25), (6.6, 26), (4.8, 29), (3.4, 36), (2.1, 45), (0.9, 56), (0.05, 68)]
    band = {0: DARK, 1: DARK, 2: IVORY, 3: GOLD, 7: GOLD, 11: GOLD, 12: GOLD}
    lathe(s, (0, 0, 0), rings, lambda i, k: band.get(i, tone(IVORY, 0.03) if i < 7 else shade(INDIGO if (k + i) % 2 else VIOLET, 1.05)), 12)
    for k in range(4):
        one = Shape()
        horn(one, 0, [(8, 7.6, 2.4), (13, 10, 2.2), (20, 10.4, 1.4), (27, 8.6, 0.4)], 1.8, GOLD, radius=0, turn=0)
        s.add(one, yaw=90 * k + 45)
    return s


# ---------------------------------------------------------------- the inner gate and its ramp
RAMP_R, RAMP_FROM, RAMP_TO, RAMP_PARTS = 163, 88, 131, 8
RAMP_TURN, RAMP_LIFT, TOP = (RAMP_TO - RAMP_FROM) / RAMP_PARTS, RISE / RAMP_PARTS, 0.3


def pylon():
    """One arm of the gate, for the +X side: it leans out, then sweeps in over the way. The same model turned round is the
    other arm. The two never meet; the compass hangs between them."""
    s = Shape()

    def ring(y, x, w, d, near=1.0):
        return [(x - w, y, -d), (x - w, y, d), (x + w * 0.35, y, -d), (x + w * 0.35, y, d), (x + w, y, -d * 0.55 * near), (x + w, y, d * 0.55 * near)]
    s.hull(ring(DOWN, 0.4, 8.6, 9.6) + ring(-3, 0.4, 8, 9), shade(STONE, 0.92))
    s.hull(ring(-3, 0.4, 8.5, 9.5) + ring(-1.6, 0.4, 8.5, 9.5), GOLD)
    s.hull(ring(-1.6, 0.4, 8, 9) + ring(4, 0.4, 7.4, 8.4), DARK)
    s.hull(ring(4, 0.4, 7.7, 8.7) + ring(5.4, 0.4, 7.7, 8.7), GOLD)
    path = [(5.4, 0.4, 6.8, 7.4), (15, 1.2, 6.0, 6.4), (26, 1.8, 5.4, 5.6), (37, 1.4, 4.9, 4.9), (47, -0.6, 4.2, 4.1), (56, -4.2, 3.3, 3.2), (64, -8.8, 2.2, 2.1), (72, -13.6, 0.4, 0.4)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        s.hull(ring(*a) + ring(*b), GOLD if k == len(path) - 2 else tone(IVORY, 0.03))
        if 0 < k < len(path) - 2:
            y, x, w, d = a
            s.hull(ring(y - 0.7, x, w + 0.5, d + 0.5) + ring(y + 0.7, x, w + 0.5, d + 0.5), GOLD if k % 2 else VIOLET)
    for z in (-1, 1):  # raised blades up both faces, and a lower horn towards the wall
        for x, wide, high in ((-3.6, 1.5, 34), (1.6, 1.3, 26)):
            s.hull([(x + a, y, z * d) for a, y, d in ((-wide, 5.4, 8), (wide, 5.4, 8), (-wide * 0.8, high - 9, 6.4), (wide * 0.8, high - 9, 6.4), (0.6, high, 5.4), (0, 5.4, 6), (0, high - 9, 4))], INDIGO if x < 0 else VIOLET)
    for a, b in zip([(4, 8.2, 2, 4.6), (30, 9.6, 1.8, 3.6), (42, 11, 1.4, 2.6)], [(30, 9.6, 1.8, 3.6), (42, 11, 1.4, 2.6), (54, 10.4, 0.3, 0.3)]):
        s.hull(ring(*a) + ring(*b), IVORY if a[0] < 42 else GOLD)
    return s


GATE_ARM, RING_Y, RING_R = 23.2, 13, 20.5


def gate_light():
    """The barrier drawn up into the ring, and a line of runes on each arm."""
    s = Shape()
    for k in range(-5, 6):
        x = k * 2.7
        top = RING_Y + math.sqrt((RING_R - 1.6) ** 2 - x * x)
        low = top - 4.6 - (2.6 if k % 2 else 0)
        s.hull([(x + a, y, z) for a, y, z in ((-0.7, top, 11), (0.7, top, 11), (0, top, 11.5), (0, top, 10.5), (0, low, 11), (-0.8, low + 2.6, 11), (0.8, low + 2.6, 11))], LIGHT)
    for side in (-1, 1):
        for z in (-1, 1):
            for y, x, d in ((18, 3.9, 6.1), (24, 4, 5.75), (30.5, 4.1, 5.4)):
                c = side * (GATE_ARM - x + 3.8 * 0.5)
                s.hull([(c + a, y + h, z * (d + e)) for a, h in ((-0.9, 0), (0.9, 0), (0, 2.2), (0, -2.2)) for e in (-0.9, 0.35)], LIGHT)
    return s


def keystone():
    """The compass of Fate, the same from both sides."""
    s = Shape()
    for yaw in (0, 180):
        s.add(rose(8), (0, 0, 0), yaw)
    for k in range(5):
        one, a = Shape(), (k - 2) * 26
        one.hull([(x, y, z) for x, y, z in ((-1.8, 9.2, -1), (1.8, 9.2, -1), (-1.8, 9.2, 1), (1.8, 9.2, 1), (0, 17 - abs(k - 2) * 1.6, 0))], IVORY if k % 2 else GOLD)
        t = math.radians(a)
        s.verts += [(x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t), z) for x, y, z in one.verts]
        s.faces += [tuple(len(s.verts) - len(one.verts) + i for i in f) for f in one.faces]
        s.colors += one.colors
    s.add(hoop(10.2, 1.2, 0, flat=False))
    return s.hull([(x, y, z) for x, y, z in ((-2, -10.6, 0), (2, -10.6, 0), (0, -10.6, 1.2), (0, -10.6, -1.2), (0, -17.5, 0))], GOLD)


def on_ring(radius, off):
    """A point beside the gate, in its own axes: radius from the inner ward's middle, off in degrees from the gate."""
    a = math.radians(off)
    return (math.sin(a) * radius, math.cos(a) * radius - hill.INNER_R)


LANDING = [on_ring(136.5, -7.1), on_ring(173, -7.1), (-12, 29), (12, 29), on_ring(173, 7.1), on_ring(136.5, 7.1)]


def landing():
    s = Shape()
    prism(s, LANDING, (DOWN, -30.6), DARK, (1.4, 0.8))
    prism(s, LANDING, (-30.6, -29.4), GOLD, (0.9, 0.9))
    prism(s, LANDING, (-29.4, -5), shade(STONE, 1.02), (0.1, -0.6))
    prism(s, LANDING, (-5, -1.7), IVORY, (-0.4, 1.1))
    prism(s, LANDING, (-1.7, -0.5), GOLD, (1.5, 1.5))
    prism(s, LANDING, (-0.5, TOP - 0.12), DARK, (1.1, 1.1))
    for i in range(4):  # paving in bands across the way in
        z = (-9 + i * 9.6, -9 + (i + 1) * 9.6)
        wide = 17.4 if i < 3 else 13.4
        for k in range(4):
            x = (-wide + k * wide / 2, -wide + (k + 1) * wide / 2)
            s.hull([(a, y, b) for a in (x[0] + 0.12, x[1] - 0.12) for b in (z[0] + 0.12, z[1] - 0.12) for y in (-0.4, TOP)], tone(IVORY if (i + k) % 2 else shade(STONE, 1.08), 0.04))
    at = lambda x, y, q: (x, y, 29 + q)  # noqa: E731  the face over the outer ward
    frame(s, at, 0, 6, -28, -16, -7.4, 1.3, (-1, 1.5), IVORY)
    lancet(s, at, 0, 6, -28, -16, -7.4, (-1.4, 0.4), INDIGO)
    s.add(star(5, (GOLD, IVORY), 8, 0.36, 0.8, flat=False), (0, -17, 29.3))
    for (x, z), yaw in zip(LANDING[1:5], (-45, -12, 12, 45)):
        one = Shape()
        horn(one, 0, [(DOWN, 1.8, 4), (-28, 1.8, 4), (-8, 0.6, 3), (-1.7, 2.4, 3)], 6, IVORY, tip=IVORY, radius=0, turn=0)
        s.add(one, (x, 0, z), yaw)
    return s


def breast(s, a, b, low, high=3.7):
    """A breast wall between two points (x, z), with leaning blades of indigo in its face."""
    a, b = np.array(a, float), np.array(b, float)
    run, one = float(np.hypot(*(b - a))), Shape()
    one.box((0, high / 2 - 0.6, 0), (run + 0.4, high + 1.2, 1.5), IVORY)
    one.box((0, high + 0.35, 0), (run + 0.9, 0.7, 2.3), GOLD)
    n = max(1, round(run / 4.2))
    for k in range(n):
        x = (k + 0.5) * run / n - run / 2
        for z in (-1, 1):
            one.hull([(x + e, y, z * d) for e, y in ((-1.2, 0.5), (0.9, 0.5), (1.4, high - 0.5), (-0.7, high - 0.5)) for d in (0.6, 0.95)], INDIGO if k % 2 else VIOLET)
    m = (a + b) / 2
    return s.add(one, (m[0], low, m[1]), math.degrees(math.atan2(-(b - a)[1], (b - a)[0])))


def landing_edge():
    s = Shape()
    line = [on_ring(171.8, -6.7), (-11.8, 28.2), (11.8, 28.2), on_ring(171.8, 6.7), on_ring(155.6, 6.6)]
    for a, b in zip(line, line[1:]):
        breast(s, a, b, TOP)
    for (x, z) in line[:4]:
        lathe(s, (x, TOP, z), [(1.7, -0.7), (1.7, 5), (2.2, 5.6), (2.2, 6.2), (1, 7), (0.05, 11)], lambda i, k: (IVORY, GOLD, GOLD, INDIGO, INDIGO)[i], 8)
    return s


def ramp_part():
    """An eighth of the ramp. All are alike: each goes far enough down to reach below the ward's ground from the highest place."""
    s, at, half = Shape(), curve(RAMP_R), math.radians(RAMP_TURN / 2) * RAMP_R
    h = lambda x: RAMP_LIFT * x / (2 * half)  # noqa: E731

    def run(x, q, y0, y1, color):
        s.hull([at(a, y, b) for a in x for b in q for y in ((y0 if y0 < -20 else y0 + h(a)), y1 + h(a))], color)
    for x in ((-half - 0.03, 0), (0, half + 0.03)):
        run(x, (-9.4, 8.6), DOWN, -0.3, shade(STONE, 0.96))
        for k in range(3):
            q = (-9 + k * 5.6, -9 + (k + 1) * 5.6)
            run((x[0] + 0.1, x[1] - 0.1), (q[0] + 0.1, q[1] - 0.1), -0.9, 0, tone(IVORY if (k + (x[0] < -1)) % 2 else shade(STONE, 1.1), 0.03))
        run(x, (7.9, 9.7), -2.6, -1.2, GOLD)
    run((-half + 1.8, half - 1.8), (8, 9), -9.4, -3.4, INDIGO)
    run((-half + 1.8, half - 1.8), (8, 9.3), -10.4, -9.4, GOLD)
    for x in (-half, 0):
        w = 1.2 if x else 0.7
        run((x - w, x + w), (8, 10.2 if x else 9.4), DOWN, -2.7, IVORY)
    return s


def ramp_edge():
    """Its outer edge: high enough to stop a fall, low enough to see over."""
    s, at, half = Shape(), curve(RAMP_R), math.radians(RAMP_TURN / 2) * RAMP_R
    h = lambda x: RAMP_LIFT * x / (2 * half)  # noqa: E731

    def run(x, q, y, color):
        s.hull([at(a, v + h(a), b) for a in x for b in q for v in y], color)
    for x in ((-half, 0), (0, half)):
        run(x, (7.9, 9.3), (-0.8, 3.4), tone(IVORY, 0.02))
        run(x, (7.5, 9.8), (3.4, 4.1), GOLD)
        m = sum(x) / 2
        for q in ((7.6, 8.2), (9, 9.6)):
            s.hull([at(m + a, v + h(m + a), b) for a, v in ((-2.4, 1), (1.6, 1), (2.6, 2.9), (-1.4, 2.9)) for b in q], INDIGO if x[0] else VIOLET)
    one = [(-half - 0.9, 0), (-half + 0.9, 0)]
    s.hull([at(x, y + h(-half), q) for x, _ in one for y, qs in ((-0.8, (7.3, 10)), (5, (7.3, 10)), (6, (8, 10.6))) for q in qs], IVORY)
    s.hull([at(x, y + h(-half), q) for x, y, q in ((-half - 0.9, 6, 8), (-half + 0.9, 6, 8), (-half - 0.9, 6, 10.6), (-half + 0.9, 6, 10.6), (-half, 10, 10.8))], GOLD)
    return s


def ramp_light():
    s, at, half = Shape(), curve(RAMP_R), math.radians(RAMP_TURN / 2) * RAMP_R
    for a, b in ((-half + 1.1, 0), (0, half - 1.1)):
        s.hull([at(x, y + RAMP_LIFT * x / (2 * half), q) for x in (a, b) for y in (0.15, 0.55) for q in (7.6, 8)], LIGHT)
    return s


# ---------------------------------------------------------------- shells of the ward buildings
FRONT, BACK, HIGH, THICK, FLOOR, JAMB = 13.0, -10.0, 18.0, 2.4, 0.9, 16.4
EAVE = 1.2  # how far a roof passes its end walls: little, for the rows stand on a curve and lean together in front


def panel(long, royal, windows):
    """A straight wall, its outer face at z = 0 looking +Z, its room behind. Returns the wall and the light in its windows."""
    s, light, e = Shape(), Shape(), long / 2
    body, trim = (shade(IVORY, 0.95), VIOLET) if royal else (shade(STONE, 0.94), DARK)
    s.box((0, HIGH / 2 - 1, -THICK / 2), (long, HIGH + 2, THICK), body)
    s.hull([(x, y, z) for x in (-e, e) for y, z in ((-2, 1.2), (2.4, 0.9), (-2, -1), (2.4, -1))], shade(STONE, 0.9) if royal else DARK)
    s.box((0, 2.75, -0.1), (long, 0.7, 2.3), GOLD)
    s.box((0, 15.9, -0.3), (long, 1.3, 2.36), IVORY).box((0, 17.35, -0.3), (long, 1.5, 2.6), GOLD if royal else IVORY)
    s.box((0, 3, -THICK - 0.15), (long - 0.5, 4.6, 0.5), trim).box((0, 5.6, -THICK - 0.2), (long - 0.4, 0.6, 0.9), GOLD if royal else IVORY)
    s.box((0, 16.6, -THICK - 0.2), (long - 0.6, 1.4, 0.8), IVORY)
    for x in windows:
        for q, sign in ((0.0, 1), (-THICK, -1)):
            frame(s, flat, x, 1.7, 5.6 if sign > 0 else 7, 10.6, 14, 0.6, (q, q + sign * 0.7), GOLD if royal else IVORY)
            lancet(light, flat, x, 1.7, 5.6 if sign > 0 else 7, 10.6, 14, (q - sign * 0.2, q + sign * 0.3), LIGHT)
    n = max(2, round(long / 5.2))
    for k in range(1, n):  # inside, slim pilasters break up the wall between the windows
        x = -e + long * k / n
        if all(abs(x - w) > 3 for w in windows):
            s.box((x, 10.6, -THICK - 0.2), (1.1, 10.4, 0.7), IVORY if not royal else shade(STONE, 1.12))
            s.hull([(x + a, y, -THICK - b) for a, y in ((-1, 15), (1, 15), (0, 12.4)) for b in (0, 0.85)], GOLD)
    if royal:  # smooth inlaid panels between the windows
        cuts = sorted([-e + 0.8, e - 0.8, *(w + k * 3.2 for w in windows for k in (-1, 1))])
        for a, b in zip(cuts[::2], cuts[1::2]):
            if b - a > 1.6:
                s.hull([(x, y, z) for x, y in ((a, 4.4), (b, 4.4), (b, 13.4), (a, 13.4), ((a + b) / 2, 14.8)) for z in (-0.1, 0.32)], tone(VIOLET, 0.05))
                s.hull([((a + b) / 2 + x, y, z) for x, y in ((-0.7, 9), (0.7, 9), (0, 11.4), (0, 6.6)) for z in (0.2, 0.65)], GOLD)
    else:  # coursed blocks
        for row in range(4):
            y, n = 3.2 + row * 3, max(2, round(long / 5.4))
            cuts = [-e, *(np.linspace(-e, e, n + 1)[1:-1] + (1.1 if row % 2 else -1.1) + rng.uniform(-0.3, 0.3, n - 1)), e]
            for a, b in zip(cuts, cuts[1:]):
                if all(b < w - 2.4 or a > w + 2.4 for w in windows):
                    s.box(((a + b) / 2, y + 1.5, 0.1), (b - a - 0.24, 2.76, 0.4 + rng.uniform(0, 0.45)), tone(STONE, 0.09))
    return s, light


def post(s, x, z, royal):
    """A corner of a building: round, banded, with a cap that lifts to a point."""
    rings = [(1.95, -2), (1.95, 2.55), (1.65, 3.5), (1.5, 14.6), (1.9, 16), (1.9, 17.9), (1.2, 18.3)]
    return lathe(s, (x, 0, z), rings, lambda i, k: (DARK, GOLD, IVORY if royal else shade(STONE, 1.1), IVORY, GOLD, GOLD)[i], 10)


def walls(wide, royal):
    """Back and both sides of a building; its front stays open for two jambs and the way in between them."""
    s, light, long = Shape(), Shape(), FRONT - THICK - BACK
    for yaw, at, size, windows in ((180, (0, 0, BACK), wide - 2 * THICK, [k * 9.6 for k in ((-2, -1, 1, 2) if wide > 50 else (-1.5, 1.5))]),
                                   (90, (wide / 2, 0, BACK + long / 2), long, (-4.6, 4.6)), (-90, (-wide / 2, 0, BACK + long / 2), long, (-4.6, 4.6))):
        a, b = panel(size, royal, windows)
        s.add(a, at, yaw)
        light.add(b, at, yaw)
    for side in (-1, 1):
        post(s, side * (wide / 2 - 1.1), BACK + 1.1, royal)
    # What the roof hangs on: a band of light all round, and lamps over the room.
    for x, z, w, d in ((0, BACK + 1.2, wide - 3, 0.8), (0, FRONT - 1.2, wide - 3, 0.8), (wide / 2 - 1.2, 1.5, 0.8, 20), (1.2 - wide / 2, 1.5, 0.8, 20)):
        light.box((x, HIGH + 0.75, z), (w, 0.8, d), LIGHT)
    for side in (-1, 1):
        light.add(crystal(0.8, 3.2), (side * wide * 0.24, 14.4, 3))
        for x in (JAMB / 2, ):
            _, b = panel(JAMB, royal, (0,))
            light.add(b, (side * (wide / 2 - x), 0, FRONT))
    return s, light


def jamb(royal):
    """The wall beside a doorway, the same from left and right."""
    s, _ = panel(JAMB - 1.2, royal, (0,))
    for side in (-1, 1):
        post(s, side * (JAMB / 2 - 1.5), -THICK / 2 + 0.1, royal)
    return s


def door_wide(wide):
    return wide - 2 * JAMB


# ---------------------------------------------------------------- roofs. Each says what the building is for.
def cover(wide, trim=IVORY):
    """Ceiling, eaves and the beam over the doorway. The rest of the roof goes on top, from y = 22."""
    s, w, d, z, door = Shape(), wide / 2, (FRONT - BACK) / 2, (FRONT + BACK) / 2, door_wide(wide)
    shell(s, [(w - 0.6, d - 0.6, HIGH + 1.5), (w + 0.6, d + 0.6, HIGH + 2), (w + EAVE - 0.3, d + 2.8, HIGH + 3), (w + EAVE, d + 3.2, HIGH + 3.1), (w + EAVE, d + 3.2, HIGH + 4)],
          lambda i: (trim, trim, DARK, GOLD)[i], z, 0)
    shell(s, [(w - 3, d - 3, HIGH + 1.2), (w - 3, d - 3, HIGH + 1.6)], shade(INDIGO, 0.85), z, 0)
    for k in range(-2, 3):
        s.box((k * wide / 5.6, HIGH + 0.75, z), (1.3, 1.1, 2 * d - 5.4), trim)
    s.box((0, HIGH - 1.4, FRONT - THICK / 2), (door + 0.2, 6, THICK - 0.5), trim)
    s.box((0, HIGH - 4.1, FRONT - THICK / 2), (door + 0.1, 0.8, THICK + 0.3), GOLD)
    for side in (-1, 1):  # brackets into the posts
        s.hull([(side * a, y, FRONT - THICK / 2 + b) for a, y in ((door / 2, HIGH - 4.4), (door / 2 - 2.6, HIGH - 4.4), (door / 2, HIGH - 5.8)) for b in (-0.6, 0.6)], GOLD)
    return s


def sweep(s, wide, steps, colors, cut=5.2):
    """A roof in plates: (in from the ends, in from the front, y) for each course, from the eaves up."""
    w, d = wide / 2 + EAVE - 0.6, (FRONT - BACK) / 2 + 2.6
    return shell(s, [(w - a, d - b, y) for a, b, y in steps], lambda i: tone(colors[i % len(colors)], 0.06), (FRONT + BACK) / 2, cut)


def corner_horns(s, wide, color=GOLD, high=7, reach=1.0):
    for a, b, yaw in ((1, 1, 45), (1, -1, 135), (-1, -1, 225), (-1, 1, 315)):
        one = Shape()
        horn(one, 0, [(-0.6, 0.4, 4), (high * 0.3, 1.6 * reach, 2.4), (high * 0.7, 2.4 * reach, 1.4), (high, 1.8 * reach, 0.3)], 2.2, color, radius=0, turn=0)
        s.add(one, (a * (wide / 2 + EAVE - 0.6), HIGH + 3.6, (FRONT + BACK) / 2 + b * 14.1), yaw)


def crest(s, r=4.6, y=24.4, color=INDIGO):
    """The plate over the door that carries a building's sign. Returns where the sign goes."""
    z = FRONT + 3.7
    s.hull([(a, h, z + b) for a, h in ((-r * 0.7, y - r), (r * 0.7, y - r), (-r, y + r * 0.3), (r, y + r * 0.3), (0, y + r * 1.25), (0, y - r * 1.4)) for b in (-1.2, 0)], color)
    s.hull([(a * 1.18, y + (h - y) * 1.18, z + b) for a, h in ((-r * 0.7, y - r), (r * 0.7, y - r), (-r, y + r * 0.3), (r, y + r * 0.3), (0, y + r * 1.25), (0, y - r * 1.4)) for b in (-1.6, -0.6)], GOLD)
    s.box((0, y - r * 0.2, z - 2.6), (r, r * 1.4, 3.6), IVORY)
    return np.array((0, y, z))


def fin(s, x, z, y, long, high, color, tip=GOLD, wide=1.3, lean=0.5):
    """A blade that stands along a ridge, swept back."""
    s.hull([(x + a, y + h, z + b) for a in (-wide / 2, wide / 2) for h, b in ((0, long / 2), (0, -long / 2), (high * 0.7, -long * 0.2 - lean * high * 0.4), (high * 0.7, long * 0.1 - lean * high * 0.4))], color)
    s.hull([(x + a, y + h, z + b) for a in (-wide / 2, wide / 2) for h, b in ((high * 0.7, -long * 0.2 - lean * high * 0.4), (high * 0.7, long * 0.1 - lean * high * 0.4))] + [(x, y + high, z - lean * high)], tip)


def sword(s, at, size, color=STEEL, down=False):
    """Stands in the XY plane, its hilt at the bottom."""
    k, f = size / 10, -1 if down else 1
    p = lambda x, y, z: (at[0] + x * k, at[1] + y * k * f, at[2] + z * k)  # noqa: E731
    s.hull([p(x, y, z) for x, y, z in ((-0.55, 2.4, 0), (0.55, 2.4, 0), (0, 2.4, 0.22), (0, 2.4, -0.22), (-0.5, 8.6, 0), (0.5, 8.6, 0), (0, 8.6, 0.2), (0, 8.6, -0.2), (0, 10, 0))], color)
    s.hull([p(x, y, z) for x, y in ((-1.7, 2.7), (1.7, 2.7), (-1.2, 2), (1.2, 2)) for z in (-0.3, 0.3)], GOLD)
    s.hull([p(x, y, z) for x in (-0.25, 0.25) for y in (0.5, 2) for z in (-0.25, 0.25)], INDIGO)
    return s.hull([p(x, y, z) for x, y, z in ((-0.5, 0.3, 0), (0.5, 0.3, 0), (0, 0.75, 0), (0, -0.2, 0), (0, 0.3, 0.4), (0, 0.3, -0.4))], GOLD)


def shield(s, at, r, color=INDIGO):
    for grow, z, c in ((1, (0, 0.18), GOLD), (0.84, (0.05, 0.32), color)):
        s.hull([(at[0] + x * r * grow, at[1] + y * r * grow, at[2] + q * r) for x, y in ((-0.8, 0.8), (0.8, 0.8), (0, 1), (-0.8, -0.1), (0.8, -0.1), (0, -1.2)) for q in z], c)
    return s.add(star(r * 0.5, (GOLD, IVORY), 4, 0.34, r * 0.12, flat=False), (at[0], at[1] + r * 0.12, at[2] + r * 0.3))


def barracks_roof():
    """A long helmet: low plates and a row of five blades along its ridge."""
    s = cover(52)
    sweep(s, 52, [(-0.6, -0.6, 22), (0.6, 2.4, 23.4), (1.4, 5.4, 26.2), (2.8, 9, 30), (4.6, 12, 32.6)], (INDIGO, shade(INDIGO, 1.12)))
    s.box((0, 33, 1.5), (47, 1.2, 4), GOLD)
    for k in range(5):
        fin(s, (k - 2) * 9.6, 3, 33.4, 9, 10.5 - abs(k - 2) * 1.8, IVORY, wide=1.7)
    corner_horns(s, 52, reach=0)
    p = crest(s)
    for side in (-1, 1):  # crossed spears behind a shield
        s.beam(p + (side * 5.4, -5.6, 0.5), p + (-side * 5.4, 6.4, 0.5), 0.6, IVORY)
        s.hull([p + (-side * 5.4 + a, 6.4 + b, c) for a, b, c in ((-0.9, 0, 0.5), (0.9, 0, 0.5), (0, 0.6, 0.1), (0, 0.6, 1), (-side * 1.6, 3.6, 0.5))], GOLD)
        shield(s, (side * 17, 25.6, 16.4), 2.6, VIOLET)
        s.box((side * 17, 25.4, 15.4), (1.4, 2.4, 2.6), IVORY)
    shield(s, p + (0, 0.2, 0.9), 3.4)
    return s


def hall_roof():
    """Steep and high, with the wardens' star on a mast of light over it and a turret at each end."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2, 2.6, 24.2), (3.6, 5.6, 28.6), (6, 8.6, 34.4), (9.4, 12.2, 40.6)], (shade(TEAL, 0.82), shade(TEAL, 0.94)))
    s.box((0, 41, 1.5), (30, 1.4, 3), GOLD)
    for side in (-1, 1):
        lathe(s, (side * 19.6, 0, 1.5), [(3.4, 20), (3.4, 31), (4.4, 32.4), (4.4, 33.4), (3.2, 36), (1.6, 42), (0.05, 50)], lambda i, k: (IVORY, IVORY, GOLD, TEAL, TEAL, GOLD)[i], 8)
        for z in (4.6, -1.6):
            lancet(s, flat, side * 19.6, 0.9, 25, 28.6, 30.4, (1.5 + (z - 1.5) - 0.3, 1.5 + (z - 1.5) + 0.3), GOLD)
    corner_horns(s, 46, reach=0)
    p = crest(s, 5, 24.6, shade(TEAL, 0.7))
    s.add(star(5.6, (GOLD, IVORY), 8, 0.4, 0.9, flat=False), p)
    s.add(star(2.7, (VIOLET, INDIGO), 4, 0.4, 0.8, 45, flat=False), p + (0, 0, 0.7))
    s.hull([(x, y, 1.5 + z) for x, y, z in ((-1.4, 41.6, 0), (1.4, 41.6, 0), (0, 41.6, 1.4), (0, 41.6, -1.4), (0, 51, 0))], IVORY)
    return s


def armoury_roof():
    """Overlapping plates like a gauntlet, and one great sword driven down through them."""
    s = cover(46)
    for k in range(5):
        x, wide = -18.4 + k * 9.2, 5.9
        rows = [(15.2, 22), (15.6, 24.4), (13, 29.4 + (k == 2) * 1.5), (7, 33.4 + (k == 2) * 2), (0, 34.6 + (k == 2) * 2)]
        rows = [(a, y + 0.25 * (k % 2)) for a, y in rows]  # every other plate rides over its neighbours
        for (a, y0), (b, y1) in zip(rows, rows[1:]):
            for side in (-1, 1):
                s.hull([(x + e * wide * (0.8 if e * (k - 2) > 0 else 1), y, 1.5 + side * q) for e in (-1, 1) for q, y in ((a, y0), (b, y1), (max(a - 1.6, 0), y0), (max(b - 1.6, 0), y1 - 1.5))], tone(STEEL if k % 2 else shade(INDIGO, 1.1), 0.05))
        s.hull([(x + 4.6 + e, y, 1.5 + z) for e in (-0.5, 0.5) for y, z in ((25, 15.6), (25, -15.6), (31, 12.6), (31, -12.6), (36, 5), (36, -5))], GOLD) if k < 4 else None
    corner_horns(s, 46, IVORY)
    sword(s, (0, 67, 1.5), 32, STEEL, down=True)
    p = crest(s)
    shield(s, p + (0, 0.3, 0.3), 4.6, VIOLET)
    for side in (-1, 1):
        sword(s, p + (side * 6.6, -5, -1.9), 12)
    return s


def smith_roof():
    """Two horns hold a chimney over the forge; its ember hangs between them."""
    s = cover(46)
    red = 0x6B3F63
    sweep(s, 46, [(-0.6, -0.6, 22), (3, 2.2, 23.6), (7, 5, 26.6), (12, 8, 31)], (shade(DARK, 0.9), red))
    s.box((0, 31.5, 0.5), (27, 1.2, 11), GOLD)
    lathe(s, (0, 0, -1), [(6.6, 30), (5.4, 35), (5, 40), (6.4, 43), (6.4, 44.4), (4, 45)], lambda i, k: (STONE, tone(STONE, 0.08), IVORY, GOLD, DARK)[i], 8)
    for side in (-1, 1):
        one = Shape()
        horn(one, 0, [(30, 9.6, 6), (40, 10.8, 5), (50, 10.2, 3.6), (58, 7.2, 2.2), (64, 3, 0.5)], 5, IVORY, radius=0, turn=0)
        s.add(one, (0, 0, -1), side * 90)
    corner_horns(s, 46, shade(WARM, 0.8))
    p = crest(s, 4.6, 24.4, 0x4E3A5C)
    s.hull([p + (x, y, z) for x, y in ((-4.2, 0.2), (3, 0.2), (3, -1.2), (1.6, -2), (-1.8, -1.6)) for z in (0.1, 1.5)], STEEL)  # anvil
    s.hull([p + (x, y, z) for x, y in ((-1.2, -1.6), (1.6, -1.6), (2.4, -3.8), (-2, -3.8)) for z in (0.1, 1.3)], STEEL)
    s.beam(p + (4.6, 1.2, 0.8), p + (-1.6, 4.9, 0.8), 0.8, GOLD)  # hammer
    s.beam(p + (-2.9, 2.9, 0.8), p + (-0.6, 6.8, 0.8), 2.4, IVORY)
    return s


def skiff_roof():
    """An upturned hull with two sails of plate, for the skiffs and mounts."""
    s = cover(56)
    for i, (y0, y1, a, b) in enumerate(((22, 25, 0, 1.6), (25, 29, 1.6, 5.2), (29, 32.5, 5.2, 11))):
        for k in range(6):
            x0, x1 = -30.4 + k * 60.8 / 6, -30.4 + (k + 1) * 60.8 / 6
            for side in (-1, 1):
                t = lambda x: 1 - 0.3 * (x / 31) ** 2  # noqa: E731  narrower towards bow and stern
                s.hull([(x, y, 1.5 + side * q * t(x)) for x in (x0, x1) for y, q in ((y0, 14 - a), (y1, 14 - b), (y0, 0), (y1, 0))], tone((MOSS, shade(MOSS, 1.12), shade(TEAL, 0.9))[i], 0.06))
    s.hull([(x, y, 1.5 + z) for x, y, z in ((-27, 32.4, 1), (27, 32.4, 1), (-27, 32.4, -1), (27, 32.4, -1), (-33, 36, 0), (33, 36, 0), (-20, 34, 0), (20, 34, 0))], GOLD)
    for x, high in ((-11, 17), (9, 21)):
        for k in range(3):
            y0, y1 = 33 + high * k / 3, 33 + high * (k + 1) / 3
            w0, w1 = 9 * (1 - k / 3.6), 9 * (1 - (k + 1) / 3.6)
            s.hull([(x + a, y, 1.5 + z) for y, w, o in ((y0, w0, k * k * 0.8), (y1, w1, (k + 1) ** 2 * 0.8)) for a, z in ((o, -0.4), (o, 0.4), (o + w, -0.3), (o + w, 0.3))], (IVORY, shade(IVORY, 0.92), GOLD)[k])
        s.beam((x - 0.4, 32, 1.5), (x + 7.4, 34 + high, 1.5), 1, GOLD, 6)
    p = crest(s, 4.6, 24.4, shade(TEAL, 0.7))
    for side in (-1, 1):  # a pair of wings
        for k in range(4):
            s.hull([p + (side * x, y, z) for x, y in ((0.4, -1.8 + k * 0.9), (0.4, -0.6 + k * 0.9), (5.4 + k * 1.1, 0.4 + k * 1.9), (4.2 + k * 1.1, -0.9 + k * 1.7)) for z in (0.1 + k * 0.16, 0.6 + k * 0.16)], IVORY if k % 2 else GOLD)
    s.add(crystal(1.2, 6), p + (0, 0, 0.8))
    return s


def store_roof():
    """Stepped like stacked chests, with loads hanging in a ring of gold over it."""
    s = cover(46)
    for k, (a, b, y0, y1) in enumerate(((0, 0, 22, 26.4), (7, 3.6, 26.4, 30.6), (14, 7, 30.6, 34.6))):
        w, d = 25 - a, 13.6 - b
        shell(s, [(w, d, y0), (w - 0.5, d - 0.5, y1 - 1), (w + 0.5, d + 0.5, y1 - 1), (w + 0.5, d + 0.5, y1)], lambda i, k=k: tone((VIOLET, INDIGO, VIOLET)[k], 0.05) if i == 0 else GOLD, 1.5, 0)
        for x in np.arange(-w + 4, w - 3, 6.2):
            for side in (-1, 1):
                s.box((x, (y0 + y1) / 2 - 0.4, 1.5 + side * d), (1.5, y1 - y0 - 1, 1), IVORY)
    s.add(hoop(9, 1.1, 8), (0, 41.5, 1.5))
    for x, y, z, r, yaw, c in ((-2.6, 41.4, 0, 5, 12, IVORY), (3, 42.4, 3, 4.4, 40, CLOTH), (0.6, 46.4, 1, 3.8, 65, STONE)):
        crate(s, (x, y - r / 2, z), r, yaw, c)
    p = crest(s)
    crate(s, p + (0, -3.2, 0.6), 5.6, 45, IVORY)
    return s


def granary_roof():
    """Three great jars of grain under pointed lids."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2.4, 3, 23.6), (4.4, 6.4, 26)], (shade(GRAIN, 0.72), GOLD))
    for x, k in ((-14, 0.88), (0, 1.12), (14, 0.88)):
        rings = [(5, 0), (6.6, 3), (6.8, 6.4), (5.4, 10), (5.4, 10.8), (7, 11.2), (7.2, 12), (4.4, 15), (1.8, 19), (0.05, 25)]
        lathe(s, (x, 25.4, 1.5), [(a * k, b * k) for a, b in rings], lambda i, j: (IVORY, tone(IVORY, 0.04) if j % 2 else tone(GRAIN, 0.05), IVORY, GOLD, DARK, GOLD, shade(ROSE_RED, 0.8), shade(ROSE_RED, 0.92), GOLD)[i], 10)
    corner_horns(s, 46)
    p = crest(s, 4.6, 24.4, shade(MOSS, 0.75))
    for x, high in ((-2.2, 4.4), (0, 6), (2.2, 4.4)):  # ears of corn
        s.beam(p + (x * 0.25, -5, 0.5), p + (x, high - 3, 0.7), 0.45, GOLD)
        for j in range(4):
            for side in (-1, 1):
                q = p + (x + side * 0.55, high - 3.4 + j * 1.25, 0.8)
                s.hull([q + np.array(v) for v in ((-0.4, 0, 0), (0.4, 0, 0), (0, 0.2, 0.5), (0, 0.2, -0.4), (side * 0.6, 1.5, 0))], GRAIN)
    return s


def royal_roof():
    """Two swept domes under a crown."""
    s = cover(52)
    sweep(s, 52, [(-0.6, -0.6, 22), (1.6, 2.2, 23.8), (3.4, 4.6, 26.6)], (INDIGO, VIOLET))
    for x, k in ((-14.5, 0.86), (14.5, 0.86), (0, 1.2)):
        rings = [(9, 0), (9.4, 1), (9.6, 4), (8.4, 7.4), (5.4, 10.6), (2.4, 13.6), (0.9, 18), (0.05, 24)]
        lathe(s, (x, 26, 1.5), [(a * k, b * k) for a, b in rings], lambda i, j: GOLD if i in (0, 5, 6) else shade((INDIGO, VIOLET)[(j + (x == 0)) % 2], 1 + 0.03 * i), 12)
    corner_horns(s, 52)
    p = crest(s, 5, 25)
    s.hull([p + (x, y, z) for x, y in ((-4, -2.6), (4, -2.6), (4.4, -0.8), (-4.4, -0.8)) for z in (0.1, 1.3)], GOLD)
    for k in range(-2, 3):
        s.hull([p + (k * 2 + x, y, z) for x, y in ((-1, -0.9), (1, -0.9), (k * 0.25, 4.8 - abs(k) * 0.4 - (k % 2) * 1.4)) for z in (0.2, 1.1)], GOLD if k % 2 else shade(GOLD, 1.08))
    s.add(crystal(0.9, 2.6), p + (0, -1.7, 1.6))
    return s


def guest_roof():
    """Three gables in a row, one for each guest, and a crescent moon."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2, 4, 25), (3, 9, 31), (4, 13, 35.4)], (shade(ROSE_RED, 0.86), ROSE_RED))
    s.box((0, 35.8, 1.5), (41, 1, 2), GOLD)
    for x in (-15.6, 0, 15.6):
        z = 15.4 if x else 10
        for side in (-1, 1):
            s.hull([(x + side * a, y, q) for a, y in ((0, 33.4), (0, 32), (5.4, 23.6), (5.4, 22.6)) for q in (z + 0.9, 0)], shade(ROSE_RED, 0.95 if side > 0 else 1.05))
        s.hull([(x + a, y, q) for a, y in ((-4.6, 22), (4.6, 22), (0, 31.4)) for q in (z, 2)], IVORY)
        lancet(s, flat, x, 1.3, 23.4, 26, 28.4, (z - 0.4, z + 0.3), INDIGO)
        s.hull([(x + a, y, z + 0.9 + b) for a, y in ((-0.7, 33), (0.7, 33), (0, 37.6)) for b in (-0.8, 0.4)], GOLD)
    p = crest(s, 4.4, 25, shade(ROSE_RED, 0.7))
    for k in range(7):  # the moon
        t = [math.radians(-120 + 40 * (k + j)) + math.pi for j in (0, 1)]
        w = [1.7 * math.sin(math.pi * (k + j) / 7) + 0.12 for j in (0, 1)]
        s.hull([p + (math.cos(a) * (3.4 - o * b * 1.0) + 0.6, math.sin(a) * (3.4 - o * b) + 0.2, z) for a, b in zip(t, w) for o in (0, 1.4) for z in (0.1, 1.1)], GOLD)
    s.add(star(1.5, (IVORY, GOLD), 4, 0.35, 0.7, flat=False), p + (1.2, 0.4, 0.1))
    return s


# ---------------------------------------------------------------- floors and what stands on them
def base(wide, dark=STONE, pale=IVORY):
    """Footing, step and floor. Everything fixed in the room is added to it."""
    s, w, d, z = Shape(), wide / 2, (FRONT - BACK) / 2, (FRONT + BACK) / 2
    shell(s, [(w + 0.9, d + 1.8, -9), (w + 0.9, d + 1.6, -0.6), (w + 0.7, d + 1.2, 0.2), (w + 0.7, d + 1.2, 0.5)], lambda i: DARK if i < 2 else GOLD, z, 0)
    s.box((0, 0.05, z), (wide - 0.6, 1.3, 2 * d - 0.6), shade(DARK, 0.9))
    door = door_wide(wide)
    s.box((0, -1.8, FRONT + 3), (door + 9, 4.5, 6.4), dark).box((0, -1.42, FRONT + 6.2), (door + 9.4, 3.9, 0.8), GOLD)  # the step before the door
    nx, nz = round(wide / 6), 4
    for i in range(nx):
        for k in range(nz):
            x = (-w + THICK + (wide - 2 * THICK) * i / nx, -w + THICK + (wide - 2 * THICK) * (i + 1) / nx)
            y = (BACK + THICK + (2 * d - THICK) * k / nz, BACK + THICK + (2 * d - THICK) * (k + 1) / nz)
            s.hull([(a, h, b) for a in (x[0] + 0.1, x[1] - 0.1) for b in (y[0] + 0.1, y[1] - 0.1) for h in (0.5, FLOOR)], tone(dark if i in (0, nx - 1) or k in (0, nz - 1) else pale if (i + k) % 2 else shade(pale, 0.88), 0.03))
    return s


def rug(s, x, z, w, d, color, edge=GOLD):
    s.box((x, FLOOR + 0.05, z), (w, 0.14, d), edge)
    return s.box((x, FLOOR + 0.1, z), (w - 1, 0.16, d - 1), color)


def crate(s, at, size, yaw=0, color=IVORY):
    """A strong-box: gold corners and a band of colour, not planks."""
    s.box((at[0], at[1] + size / 2, at[2]), (size * 0.92, size * 0.92, size * 0.92), color, yaw)
    for h in (0.09, 0.91):
        s.box((at[0], at[1] + size * h, at[2]), (size, size * 0.18, size), GOLD if h > 0.5 else DARK, yaw)
    return s.box((at[0], at[1] + size / 2, at[2]), (size * 0.98, size * 0.2, size * 0.98), INDIGO, yaw)


def jar(s, x, z, r, high, color, y=FLOOR):
    return lathe(s, (x, y, z), [(r * 0.7, 0), (r, high * 0.3), (r * 0.95, high * 0.65), (r * 0.6, high * 0.85), (r * 0.72, high * 0.9), (r * 0.66, high)], lambda i, k: (DARK, color, shade(color, 1.08), GOLD, GOLD)[i], 8)


def table(s, x, z, w, d, top=IVORY, high=3.0, yaw=0):
    one = Shape()
    one.box((0, high - 0.25, 0), (w, 0.5, d), top).box((0, high - 0.7, 0), (w - 0.8, 0.4, d - 0.8), GOLD)
    for side in (-1, 1):
        one.hull([(side * (w / 2 - a), y, b) for a, y in ((1, 0), (2.2, 0), (0.7, high - 0.8), (1.6, high - 0.8)) for b in (-d * 0.32, d * 0.32)], INDIGO)
    return s.add(one, (x, FLOOR, z), yaw)


def seat(s, x, z, r=1.1, color=VIOLET):
    return lathe(s, (x, FLOOR, z), [(r * 0.8, 0), (r * 0.4, 0.8), (r, 1.5), (r, 1.9), (r * 0.8, 2.1)], lambda i, k: (GOLD, GOLD, color, color)[i], 8)


def bed(s, x, z, w, long, cloth, yaw=0, grand=False):
    """Head at -Z. A grand one has a canopy that hangs on two horns."""
    one = Shape()
    one.hull([(a * (w / 2 + e), y, b * (long / 2 + e)) for a in (-1, 1) for b in (-1, 1) for y, e in ((0, -0.6), (1.4, 0.3))], IVORY)
    one.box((0, 1.65, 0), (w + 0.7, 0.5, long + 0.7), GOLD).box((0, 2.2, 0.2), (w, 0.9, long - 0.3), 0xF7F2EA)
    one.box((0, 2.45, long * 0.14), (w + 0.35, 0.7, long * 0.68), cloth).box((0, 2.6, long * -0.16), (w + 0.8, 0.55, long * 0.1), shade(cloth, 1.25))
    for k in ((-0.25, 0.25) if w > 5 else (0,)):
        one.box((k * w, 2.95, -long * 0.38), (w * (0.42 if w > 5 else 0.7), 0.8, 1.6), PALE)
    one.hull([(a, y, -long / 2 + b) for a, y in ((-w / 2, 0.8), (w / 2, 0.8), (-w / 2, 4.2), (w / 2, 4.2), (0, 6.4)) for b in (-0.9, -0.2)], INDIGO)
    if grand:
        for side in (-1, 1):
            tube(one, [(side * (w / 2 + 0.4), 0, -long / 2, 0.6), (side * (w / 2 + 1), 6, -long / 2, 0.45), (side * (w / 2 + 0.2), 10.6, -long / 2 + 1.6, 0.35), (side * w * 0.3, 12.4, -long / 2 + 5, 0.15)], GOLD)
        one.hull([(a, y, b) for a, y, b in ((-w / 2, 11, -long / 2 + 0.4), (w / 2, 11, -long / 2 + 0.4), (-w * 0.4, 11.6, 1), (w * 0.4, 11.6, 1), (0, 13, -long / 2 + 1), (0, 12.6, 0))], cloth)
    return s.add(one, (x, FLOOR, z), yaw)


def bunk(s, x, z):
    """Two beds, the upper on a slab that hangs between gold posts."""
    bed(s, x, z, 3.9, 7.4, INDIGO)
    s.box((x, FLOOR + 6.6, z), (4.4, 0.6, 7.8), IVORY).box((x, FLOOR + 7.2, z), (3.9, 0.7, 7.4), PALE)
    s.box((x, FLOOR + 7.5, z + 1), (4.1, 0.6, 5), VIOLET)
    for a in (-1, 1):
        for b in (-1, 1):
            s.beam((x + a * 2.3, FLOOR, z + b * 3.9), (x + a * 2.3, FLOOR + 9.6, z + b * 3.9), 0.5, GOLD)


def shelf(s, x, z, w, yaw=0, rows=(2.6, 5.8, 9), deep=2.2, load=None):
    """Boards on two swept uprights. load is a list of colours for books and boxes standing on it."""
    one = Shape()
    for side in (-1, 1):
        one.hull([(side * (w / 2 + a), y, b) for a in (-0.35, 0.35) for y, b in ((0, deep / 2), (0, -deep / 2), (rows[-1] + 1.6, -deep / 2), (rows[-1] + 0.6, deep * 0.2))], INDIGO)
    for y in rows:
        one.box((0, y, 0), (w, 0.4, deep), IVORY)
        x0 = -w / 2 + 0.8
        while load and x0 < w / 2 - 1.6:
            wide, high = rng.uniform(0.5, 1.3), rng.uniform(1.3, 2.3)
            if rng.random() < 0.85:
                one.box((x0 + wide / 2, y + 0.2 + high / 2, -0.2), (wide - 0.08, high, deep * 0.62), load[int(rng.integers(len(load)))])
            x0 += wide
    return s.add(one, (x, FLOOR, z), yaw)


def rack():
    """Stands against a wall, facing +Z: three arms for blades and one for a shield. What hangs there is shown by the game."""
    s = Shape()
    s.hull([(x, y, z) for x in (-4.6, 4.6) for y, z in ((0, -0.9), (0, 1.3), (0.9, -0.9), (0.9, 0.9))], DARK)
    s.hull([(x, y, z) for x, y in ((-4.2, 0.9), (4.2, 0.9), (4.6, 8), (-4.6, 8), (0, 10.4)) for z in (-0.9, -0.4)], INDIGO)
    s.box((0, 2.4, 0.1), (8.8, 0.5, 1.3), GOLD).box((0, 7, -0.05), (9, 0.5, 0.9), GOLD)
    s.box((0, 4.6, -0.95), (6.4, 5.4, 0.35), VIOLET).box((0, 7.8, -0.95), (8.9, 0.5, 0.5), GOLD)  # its back, for racks that stand free
    for side in (-1, 1):
        tube(s, [(side * 4.6, 0, 0, 0.55), (side * 5, 6, 0, 0.45), (side * 4.7, 10, 0.2, 0.3), (side * 3.8, 12, 0.5, 0.08)], IVORY)
    return s.add(star(1.3, (GOLD, IVORY), 4, 0.35, 0.3, flat=False), (0, 8.9, -0.4))


RACK_SLOTS = (("BLADE_1", -3.1, "WD_STAND_IN_BLADE"), ("BLADE_2", -1.2, "WD_STAND_IN_BLADE"), ("BLADE_3", 0.7, "WD_STAND_IN_BLADE"), ("SHIELD", 3, "WD_STAND_IN_SHIELD"))


def barracks_room():
    s = base(52)
    for x in (-20.4, -13.6, 13.6, 20.4):
        bunk(s, x, -3.4)
        s.box((x + 3.4 * (1 if x < 0 else -1), FLOOR + 0.9, -5.8), (2, 1.8, 2.6), VIOLET).box((x + 3.4 * (1 if x < 0 else -1), FLOOR + 1.9, -5.8), (2.2, 0.4, 2.8), GOLD)
    for x in (-17,):
        table(s, x, 5.6, 10, 3.2)
        for k in (-3.4, 0, 3.4):
            for z in (3, 8.2):
                seat(s, x + k, z, 0.9, INDIGO)
    rug(s, 0, 1, 11, 14, INDIGO)
    s.add(star(4, (GOLD, IVORY), 8, 0.36, 0.06), (0, FLOOR + 0.18, 1))
    return s


def hall_room():
    """The wardens meet round a table that shows the land."""
    s = base(46, shade(TEAL, 0.8))
    rug(s, 0, 1.4, 19, 17, shade(TEAL, 0.62))
    lathe(s, (0, FLOOR, 0.6), [(3, 0.2), (1.8, 1.2), (4.6, 2.5), (5, 2.8), (5, 3.3), (4.4, 3.35)], lambda i, k: (DARK, INDIGO, GOLD, GOLD, IVORY)[i], 12)
    s.add(star(4, (GOLD, VIOLET), 8, 0.4, 0.1), (0, FLOOR + 3.36, 0.6))
    for k in range(7):
        a = math.radians(-135 + 45 * k)
        seat(s, math.sin(a + math.pi) * 7.6, 0.6 + math.cos(a + math.pi) * 6.6, 1.1, TEAL)
    for side in (-1, 1):
        shelf(s, side * 19.2, 2, 13, -side * 90, load=(INDIGO, VIOLET, TEAL, GOLD, IVORY))
        lathe(s, (side * 14, FLOOR, -5.8), [(1.6, 0), (1.6, 1), (1, 1.4), (1.3, 4.6), (1.8, 6), (0.9, 7), (1, 8.4), (0.1, 9.4)], lambda i, k: (DARK, GOLD, STEEL, STEEL, GOLD, STEEL, STEEL)[i], 8)  # suits of the old wardens
    shield(s, (0, 9.4, -7.5), 4.4, shade(TEAL, 0.8))
    return s


def armoury_room():
    s = base(46, shade(STEEL, 0.9))
    for x in (-8, 8):  # armour on its stand
        lathe(s, (x, FLOOR, 1.5), [(2.4, 0), (2.4, 0.8), (0.5, 1.2), (0.5, 3), (1.3, 3.6), (2, 6), (0.7, 6.7), (1.15, 7.2), (1.2, 8.7), (0.3, 9.8)], lambda i, k: (DARK, GOLD, INDIGO, STEEL, STEEL, INDIGO, GOLD, STEEL, STEEL)[i], 8)
        s.box((x, FLOOR + 8, 2.6), (1.5, 0.35, 0.4), DARK).hull([(x + a, FLOOR + y, 1.5 + z) for a in (-0.2, 0.2) for y, z in ((8.6, 1.3), (8.8, -1.2), (11, 0.6), (11.4, -1.4), (9.6, -2.2))], VIOLET)
        for side in (-1, 1):
            s.hull([(x + side * a, FLOOR + y, 1.5 + z) for a, y in ((1.4, 6.4), (3, 6), (2.8, 5), (1.6, 5)) for z in (-0.9, 0.9)], GOLD)
    table(s, 0, -4.4, 9, 3, shade(STEEL, 1.1))
    return s


def smith_room():
    """Hearth at the back, with a hood that goes up into the chimney; anvils in reach of it."""
    s = base(46, shade(DARK, 1.2), STONE)
    s.hull([(x, FLOOR + y, z) for x, z in ((-6, -7.3), (6, -7.3), (5, -0.6), (-5, -0.6)) for y in (0, 2.6)], DARK)
    s.box((0, FLOOR + 2.9, -4.6), (11.6, 0.6, 5.8), GOLD)
    for side in (-1, 1):
        s.hull([(side * x, FLOOR + y, z) for x in (4.6, 6.2) for y, z in ((3.2, -7.3), (3.2, -2.6), (9, -7.3), (9, -3.4))], tone(STONE))
    s.hull([(x, FLOOR + y, z) for x, y, z in ((-7, 9, -7.3), (7, 9, -7.3), (-7, 9, -1.4), (7, 9, -1.4), (-3, 16.6, -5.6), (3, 16.6, -5.6), (-3, 16.6, -2), (3, 16.6, -2))], shade(STONE, 0.9))
    s.box((0, FLOOR + 9.2, -4.3), (14.6, 0.8, 6.4), GOLD)
    for x in (-7.6, 7.6):  # anvils
        s.hull([(x + a, FLOOR + y, 3 + b) for a, y in ((-1.3, 0), (1.3, 0), (0.9, 1.7), (-0.9, 1.7)) for b in (-0.9, 0.9)], DARK)
        s.hull([(x + a, FLOOR + y, 3 + b) for a, y in ((-3.1, 3), (2, 3), (2, 2.2), (0.9, 1.7), (-1, 1.7)) for b in (-0.85, 0.85)], STEEL)
    s.box((14.4, FLOOR + 1.1, 1), (3, 2.2, 8), IVORY).box((14.4, FLOOR + 2.05, 1), (2.2, 0.4, 7.2), LIGHT)  # quench trough
    table(s, -15.6, -4.6, 9, 3.4, shade(STONE, 1.1))
    for k in range(4):
        s.box((-18.4 + k * 1.9, FLOOR + 3.3, -4.6), (0.6, 0.5, 2.4), (STEEL, GOLD)[k % 2], yaw=20 * k)
    return s


def mounts_room():
    """Two stalls on the left; the skiff's cradle of rings on the right."""
    s = base(56, shade(MOSS, 0.9))
    for z in (-7.4 + 8.4,):
        s.hull([(x, FLOOR + y, z + b) for x, y in ((-25.4, 0), (-13, 0), (-13, 4), (-25.4, 6.6)) for b in (-0.35, 0.35)], IVORY)
        s.beam((-25.4, FLOOR + 6.9, z), (-12.8, FLOOR + 4.3, z), 0.9, GOLD)
    for z in (1, 9.6):
        lathe(s, (-13, FLOOR, z), [(0.8, 0), (0.6, 5), (1, 5.6), (0.1, 7.6)], lambda i, k: (IVORY, GOLD, INDIGO)[i], 8)
    for z in (-3.6, 5.6):
        s.hull([(x, FLOOR + y, z + b * k) for x, y, k in ((-25.4, 1, 0.8), (-23.4, 1, 0.8), (-25.4, 3.2, 1), (-22.6, 3.2, 1)) for b in (-2.6, 2.6)], INDIGO)
        s.hull([(-24 + a, FLOOR + y, z + b) for a, y, b in ((-1, 3.1, -2), (1, 3.1, -2), (-1, 3.1, 2), (1, 3.1, 2), (0, 4.2, 0))], GRAIN)
        rug(s, -18, z, 7, 6.4, GRAIN, shade(GRAIN, 0.85))
    for z in (-3.6, 6.4):
        s.hull([(14 + x, FLOOR + y, z + b) for x, y in ((-4.4, 0), (4.4, 0), (3, 1), (-3, 1)) for b in (-0.9, 0.9)], DARK)
        for side in (-1, 1):
            tube(s, [(14 + side * 3.4, FLOOR + 0.8, z, 0.6), (14 + side * 4.6, FLOOR + 3, z, 0.5), (14 + side * 4.2, FLOOR + 5.2, z, 0.12)], GOLD)
    shelf(s, 1, -6.2, 12, load=(MOSS, TEAL, IVORY, GOLD))
    return s


def store_room():
    s = base(46, shade(VIOLET, 0.8))
    for x, z, r, yaw, c in ((-17.6, -4.6, 5, 0, IVORY), (-17.4, 1.4, 4.4, 12, STONE), (-12, -5, 4, -8, CLOTH), (17.4, 7, 4.6, 6, IVORY), (17.6, 1.6, 4.2, -10, CLOTH), (12.8, -4.8, 4.2, 9, STONE), (17.8, -4.8, 5, 0, IVORY)):
        crate(s, (x, FLOOR, z), r, yaw, c)
    crate(s, (-17.2, FLOOR + 5.05, -4.4), 4, 20, CLOTH)
    crate(s, (17.8, FLOOR + 5.05, -4.6), 3.8, -14, STONE)
    for x, z in ((-13, 7.4), (-16.6, 7.6)):
        jar(s, x, z, 1.6, 4.4, (ROSE_RED, TEAL)[x > -14])
    shelf(s, 0, -6.2, 16, rows=(1.6, 5.6, 9.6), deep=2.6)
    return s


def granary_room():
    """Bins of grain inside, and a tall jar beside the building that feeds them."""
    s = base(46, shade(GRAIN, 0.8))
    for x in (-15, 15):
        for z in (-3.2, 5):
            prism(s, [(x + math.sin(a) * 3.7, z + math.cos(a) * 3.7) for a in np.arange(6) * math.pi / 3], (FLOOR, FLOOR + 4.2), IVORY, (-0.4, 0))
            prism(s, [(x + math.sin(a) * 3.7, z + math.cos(a) * 3.7) for a in np.arange(6) * math.pi / 3], (FLOOR + 3.6, FLOOR + 4.4), GOLD, (0.3, 0.3))
            lathe(s, (x, FLOOR + 4.3, z), [(3.1, 0), (2, 0.8), (0.1, 1.9)], GRAIN, 8)
    for x, z in ((-7.6, -5.8), (-4.4, -6), (-6, -3.4), (7.4, -5.8), (4.6, -5.4)):  # sacks
        lathe(s, (x, FLOOR, z), [(1.3, 0), (1.6, 1), (1.3, 2.4), (0.4, 2.9), (0.8, 3.5)], lambda i, k: (PALE, IVORY, GRAIN, GOLD)[i], 7)
    for side in (1, ):  # on the side away from the storehouse, which stands close
        x = side * 29.4
        rings = [(4, -8), (4.8, 1), (4.8, 2), (4.2, 3), (4.7, 12), (4.4, 22), (3.6, 27), (3.6, 28), (4.9, 28.6), (5.1, 29.4), (3, 32.6), (1.2, 37), (0.05, 43)]
        lathe(s, (x, 0, 2), rings, lambda i, k: {0: DARK, 1: GOLD, 6: GOLD, 7: DARK, 8: GOLD, 9: shade(ROSE_RED, 0.8), 10: ROSE_RED, 11: GOLD}.get(i, tone(IVORY if k % 2 else GRAIN, 0.05)), 10)
        tube(s, [(x - side * 2, 21, 2, 1.1), (x - side * 5, 19.5, 2, 1), (side * 21.4, 16.5, 2, 0.9)], GOLD)
    return s


def royal_room():
    s = base(52, shade(VIOLET, 0.9))
    rug(s, 1, 2.2, 20, 14, INDIGO)
    s.add(star(5, (GOLD, IVORY), 8, 0.36, 0.06), (1, FLOOR + 0.18, 2.6))
    bed(s, 0, -2.6, 7.6, 9, shade(ROSE_RED, 0.95), grand=True)
    for side in (-1, 1):
        lathe(s, (side * 6.6, FLOOR, -5.8), [(1.3, 0), (0.6, 1), (1.4, 2.4), (1.4, 2.8)], lambda i, k: (GOLD, IVORY, GOLD)[i], 8)
    s.hull([(x, FLOOR + y, z) for x, y in ((14, 0), (22.6, 0), (22.6, 9), (14, 9), (18.3, 11)) for z in (-7.2, -4.4)], IVORY)  # wardrobe
    for x in (16.1, 20.5):
        lancet(s, flat, x, 1.7, FLOOR + 1, FLOOR + 7, FLOOR + 8.8, (-4.6, -4.1), VIOLET)
    table(s, -19.4, 1, 8, 3.2, yaw=90)
    s.hull([(-23, FLOOR + y, z) for y, z in ((3, -1.6), (3, 3.6), (8, 3.6), (8, -1.6), (10.4, 1))] + [(-22.6, FLOOR + 6, 1)], SLAB)  # mirror
    seat(s, -16.2, 1, 1.3, ROSE_RED)
    for z, yaw in ((4.4, 0),):  # a couch by the window
        s.box((18.6, FLOOR + 1.1, z), (8, 1.6, 3), VIOLET).box((18.6, FLOOR + 0.35, z), (8.4, 0.6, 3.4), GOLD)
        s.hull([(18.6 + a, FLOOR + y, z + b) for a, y in ((-4, 1.9), (4, 1.9), (4.4, 4), (-4.4, 4.8)) for b in (-1.9, -1.1)], INDIGO)
    shelf(s, -16.6, -6.4, 9, load=(INDIGO, ROSE_RED, GOLD, TEAL))
    return s


def guest_room():
    """Three beds, each with its own screen, chest and lamp stand."""
    s = base(46, shade(ROSE_RED, 0.9))
    for x, c in ((-15, TEAL), (0, VIOLET), (15, ROSE_RED)):
        bed(s, x, -2.8, 5, 8, c)
        rug(s, x, 4.6, 7, 5, shade(c, 0.85))
        s.box((x + 4.2, FLOOR + 1, -5.6), (2, 2, 2.6), IVORY).box((x + 4.2, FLOOR + 2.1, -5.6), (2.3, 0.3, 2.9), GOLD)
    for x in (-7.8, 7.6):
        for k in range(3):
            z = -6.4 + k * 2.8
            s.hull([(x + (0.5 if (k + j) % 2 else -0.5) + e, FLOOR + y, z + j * 2.7) for j in (0, 1) for e in (-0.12, 0.12) for y in (0.3, 7.6 - k * 0.8 - j * 0.8)], IVORY if k % 2 else shade(ROSE_RED, 1.25))
    table(s, -17.6, 7.6, 6, 2.6)
    table(s, 17.6, 7.6, 6, 2.6)
    return s


BUILDINGS = {  # JSON name: (mesh, width, royal, roof, room, (moved forward, moved to its left along the row),
    # racks (x, z, yaw), stand-ins on shelves). The small moves keep eaves off the outer wall and footings off the neighbours.
    "Barracks": ("BARRACKS", 52, False, barracks_roof, barracks_room, (3, 1.4), ((0, -6.6, 0), (22.4, 5, -90)), ()),
    "Wardens' hall": ("HALL", 46, True, hall_roof, hall_room, (3, -4.4), ((-15, 9.7, 180), ), ()),
    "Royal armoury": ("ARMOURY", 46, False, armoury_roof, armoury_room, (4, 0), ((-14, -6.6, 0), (14, -6.6, 0), (-19.4, 2.6, 90), (19.4, 2.6, -90)), ()),
    "Royal smith": ("SMITH", 46, False, smith_roof, smith_room, (4, -1), ((-19.4, 4, 90), (15.4, -6.6, 0)), ()),
    "Mounts and skiffs": ("MOUNTS", 56, False, skiff_roof, mounts_room, (3, 3), (), ()),
    "Storehouse": ("STORE", 46, False, store_roof, store_room, (3, -1.6), (), [(x, y) for y in (1.8, 5.8) for x in (-5.4, 0, 5.4)]),
    "Granary": ("GRANARY", 46, False, granary_roof, granary_room, (3.6, 2), (), ()),
    "Royal rooms": ("ROYAL", 52, True, royal_roof, royal_room, (3, 0), (), ()),
    "Guest rooms": ("GUEST", 46, True, guest_roof, guest_room, (0.3, 0.6), (), ()),
}


# ---------------------------------------------------------------- what moves, glows or can be swapped
def skiff():
    """Pointed at both ends, 15 long, with a fin; it hangs in the cradle."""
    s = Shape()
    rows = [(-8.4, 0.1, 2.2), (-5, 1.5, 0.7), (-1, 2.2, 0), (3.4, 1.8, 0.4), (7, 0.7, 1.4), (9, 0.05, 2.6)]
    for (z0, w0, y0), (z1, w1, y1) in zip(rows, rows[1:]):
        s.hull([(a * w, y, z) for z, w, low in ((z0, w0, y0), (z1, w1, y1)) for a, y in ((-0.5, low), (0.5, low), (-1, low * 0.5 + 1.8), (1, low * 0.5 + 1.8))], IVORY)
        s.hull([(a * (w + 0.25), y + low * 0.5, z) for z, w, low in ((z0, w0, y0), (z1, w1, y1)) for a in (-1, 1) for y in (1.7, 2.15)], GOLD)
    s.hull([(x, y, z) for x in (-0.2, 0.2) for y, z in ((2, -6.8), (2, -3.4), (7, -8.6), (6, -7))], INDIGO)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((1.6, 1.2, -2), (1.6, 1.2, 2), (5, 0.4, -3.4), (4.6, 0.4, -1.4), (1.6, 0.8, 0))], VIOLET)
    for z in (-1, 2):
        s.box((0, 2.5, z), (2.4, 0.5, 1.2), VIOLET)
    return s


def fire():
    """The forge's heart, also the ember over its chimney. Warm, so it reads as heat among all the blue."""
    s = Shape()
    for x, z, r, h in ((0, 0, 1.9, 5.4), (-2.3, 0.4, 1.2, 3.4), (2.2, 0.3, 1.3, 3.8), (0.7, 1.4, 1, 2.6), (-1, -1.1, 1, 2.8)):
        s.hull([(x + math.sin(a) * r, h * 0.3, z + math.cos(a) * r) for a in np.arange(5) * math.pi * 0.4] + [(x + 0.2, h, z), (x, 0, z)], (0xF2641E, 0xFF9A2E)[abs(x) > 2])
    return s


# ---------------------------------------------------------------- the shrine
def shrine_floor():
    s = Shape()
    plan = [(-20, -6), (-20, 6), (-13, 13), (13, 13), (20, 6), (20, -6), (13, -13), (-13, -13)]
    prism(s, plan, (-9, -0.4), DARK, (1.6, 1.2))
    for y, g, c in ((0.1, 2.2, IVORY), (1.0, 0.8, IVORY), (1.9, -0.4, shade(IVORY, 0.96))):  # three steps all round
        prism(s, plan, (y - 0.6, y + 0.1), GOLD, (g + 0.25, g + 0.25))
        prism(s, plan, (y - 0.5, y + 0.3), c, (g, g))
    for n, (a, b) in enumerate(((4.4, 8), (8, 11.4))):
        for k in range(12 + 4 * n):
            t = [2 * math.pi * (k + e) / (12 + 4 * n) for e in (0.03, 0.97)]
            s.hull([(math.sin(q) * r * 1.15, y, math.cos(q) * r) for q in t for r in (a + 0.15, b - 0.15) for y in (1.8, 2.3)], tone((VIOLET, shade(STONE, 1.05))[n], 0.06))
    return s


def shrine_arms():
    """Six swept arms that would hold a roof if it needed holding, and a screen of three tall leaves behind the altar."""
    s = Shape()
    for x, z, yaw, k in ((-16.6, 5.6, -70, 1), (16.6, 5.6, 70, 1), (-17.2, -4.6, -105, 1.1), (17.2, -4.6, 105, 1.1), (-9.4, -10.4, -150, 1.22), (9.4, -10.4, 150, 1.22)):
        one = Shape()
        horn(one, 0, [(1.6, 2, 4.2), (8 * k, 3, 3.6), (17 * k, 3, 3), (25 * k, 1, 2.4), (31 * k, -3, 1.6), (35 * k, -7.4, 0.4)], 4, IVORY, radius=0, turn=0)
        lathe(one, (0, 0, 0), [(2.9, 1.8), (2.9, 3.4), (2.3, 4)], lambda i, j: (GOLD, DARK)[i], 8)
        s.add(one, (x, 0, z), yaw)
    for x, high in ((-5.6, 17), (0, 23), (5.6, 17)):
        z = -10.6 + abs(x) * 0.1
        for grow, q, c in ((1, (-0.7, 0.3), GOLD), (0.82, (-0.9, 0.55), INDIGO if x == 0 else VIOLET)):
            s.hull([(x + a * 2.7 * grow, 2.2 + h * high * (grow if h > 0.1 else 1), z + b) for a, h in ((-0.8, 0), (0.8, 0), (-1, 0.5), (1, 0.5), (0, 1)) for b in q], c)
    s.add(star(2.4, (GOLD, IVORY), 8, 0.36, 0.5, flat=False), (0, 17, -10.1))
    return s


def shrine_roof():
    """A star of eight leaves with a needle, y = 0 at its underside. It hangs clear of the arms."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.5, -2.4), (7, 0), (11, 1.4), (11.4, 2.4), (8, 4.4), (5, 8.6), (3.4, 13), (4.2, 14.4), (4.2, 15.2), (2, 17), (0.9, 24), (0.05, 34)],
          lambda i, k: {0: GOLD, 1: DARK, 2: GOLD, 6: GOLD, 7: GOLD, 9: GOLD, 10: GOLD}.get(i, shade(INDIGO if (k + i) % 2 else VIOLET, 1.05)), 16)
    for k in range(8):
        one, long = Shape(), 1.0 if k % 2 else 1.22
        for (r0, w0, y0), (r1, w1, y1) in zip(*[[(9, 3.6, 1.4), (13 * long, 3, 1.2), (16.4 * long, 1.8, 2.8), (18.4 * long, 0.2, 5.6)][j:] for j in (0, 1)]):
            one.hull([(a * w, y + b, r) for r, w, y in ((r0, w0, y0), (r1, w1, y1)) for a in (-1, 1) for b in (0, 0.6)] + [(0, y0 + 1.5, r0), (0, y1 + (1.5 if w1 > 1 else 0.6), r1)], VIOLET if k % 2 else GOLD)
        s.add(one, yaw=45 * k)
    return s


def altar():
    """The wheel of Fate lies on it, for whoever comes to ask. Local y = 0 is the ward's ground."""
    s = Shape()
    prism(s, [(math.sin(a) * 4.6, math.cos(a) * 4.6) for a in np.arange(8) * math.pi / 4], (2, 3), DARK, (0.4, 0))
    prism(s, [(math.sin(a) * 3.2, math.cos(a) * 3.2) for a in np.arange(8) * math.pi / 4], (3, 5.4), IVORY, (0, -0.9))
    lathe(s, (0, 5.4, 0), [(2, 0), (4.4, 1), (4.8, 1.3), (4.8, 1.9), (4, 2)], lambda i, k: (INDIGO, GOLD, GOLD, GOLD)[i], 16)
    for k in range(12):
        t = [2 * math.pi * (k + e) / 12 for e in (0, 1)]
        s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (0.9, 4) for y in (7.2, 7.5)], (INDIGO, IVORY, VIOLET)[k % 3])
    return s.add(star(3, (GOLD, shade(GOLD, 0.8)), 4, 0.3, 0.3), (0, 7.5, 0))


# ---------------------------------------------------------------- yard, gardens, ways, lifts
YARD = (38.0, 24.0)


def yard():
    """Pale sand in a dark kerb, two rings marked to fight in, and open ends towards the gate and the smithies."""
    s, (w, d) = Shape(), YARD
    s.box((0, -1.35, 0), (2 * w, 3.1, 2 * d), shade(DARK, 1.1))
    for k in range(6):
        for j in range(4):
            s.hull([(x, y, z) for x in (-w + 1.4 + k * 12.53, -w + 1.2 + (k + 1) * 12.53) for z in (-d + 1.4 + j * 11.35, -d + 1.2 + (j + 1) * 11.35) for y in (0, 0.4)], tone(0xC9B79C, 0.035))
    for side in (-1, 1):
        for x in (-25, 0, 25):  # kerb with gaps a player walks through
            s.hull([(x + a, y, side * (d + b)) for a, y, b in ((-9.5, -1, 0.6), (9.5, -1, 0.6), (-9.5, 1.5, 0.2), (9.5, 1.5, 0.2), (-9.5, -1, -1.4), (9.5, -1, -1.4), (-9.5, 1.5, -0.9), (9.5, 1.5, -0.9))], IVORY)
            s.box((x, 1.65, side * (d - 0.35)), (19.6, 0.4, 1.5), GOLD)
    for x in (-13, 15):
        for k in range(20):
            t = [2 * math.pi * (k + e) / 20 for e in (0.1, 0.9)]
            s.hull([(x + math.sin(q) * r, y, 4 + math.cos(q) * r) for q in t for r in (9, 9.9) for y in (0.3, 0.52)], INDIGO if k % 5 else GOLD)
    return s


def dummy():
    """A sparring figure: plate on a post, with a crystal where its heart would be."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, -0.6), (1.7, 0.9), (0.5, 1.2), (0.45, 3), (1.3, 3.5), (1.6, 5.4), (0.5, 6.2), (0.5, 6.5), (0.95, 7), (0.9, 8), (0.1, 9)], lambda i, k: (DARK, GOLD, IVORY, INDIGO, STEEL, GOLD, IVORY, VIOLET, VIOLET, GOLD)[i], 8)
    for side in (-1, 1):
        s.hull([(side * a, y, z) for a, y in ((1, 5.6), (1, 4.8), (3.6, 5.3), (3.6, 4.7)) for z in (-0.35, 0.35)], IVORY)
        s.hull([(side * a, y, z) for a, y in ((3.2, 5.9), (3.2, 4.1), (4.6, 5)) for z in (-0.7, 0.7)], GOLD)
    return s.add(crystal(0.6, 1.8), (0, 4.6, 1.6))


def target():
    """Hangs in the air in its own ring, facing +Z."""
    s = Shape()
    for r, z, c in ((3, 0.3, IVORY), (2.2, 0.5, ROSE_RED), (1.4, 0.7, IVORY), (0.6, 0.95, GOLD)):
        s.cylinder((0, 0, 0), r, z, c, 14, pitch=90)
    s.cylinder((0, 0, -0.5), 2.6, 0.5, INDIGO, 14, pitch=90)
    s.add(hoop(3.7, 0.5, 4, flat=False, sides=24))
    return s.hull([(x, y, z) for x, y, z in ((-1, -4.6, 0), (1, -4.6, 0), (0, -4.6, 0.8), (0, -4.6, -0.8), (0, -7.4, 0))], LIGHT)


BED_R = 129


def planter():
    s, at = Shape(), curve(BED_R)
    for a, b in ((-13, -4.4), (-4.4, 4.4), (4.4, 13)):
        slab(s, at, (a, b), (-4, 1.7), (-4.4, 4.4), shade(STONE, 1.05), (-0.4, 0.4))
        slab(s, at, (a * 1.03, b * 1.03), (1.7, 2.3), (-5, 5), GOLD)
        slab(s, at, (a * 0.96, b * 0.96), (2, 2.6), (-4, 4), SOIL)
        s.hull([at(a + (b - a) * t, 2.5 + h, q) for t, h, q in ((0.1, 0, -3), (0.9, 0, -3), (0.1, 0, 3), (0.9, 0, 3), (0.4, 1.1, 0.4))], shade(SOIL, 1.15))
    for x in (-13, 13):
        for q in (-3.9, 3.9):
            p = at(x, 0, q)
            lathe(s, p, [(1.1, -3), (1.1, 3), (1.5, 3.4), (1.5, 3.9), (0.1, 6.6)], lambda i, k: (IVORY, GOLD, GOLD, INDIGO)[i], 8)
    for k, x in enumerate((-9.6, -3, 5.4, 10.4)):
        s.rock(at(x, 2.9, (2.6, -2.8, 2.7, -2.4)[k]), (2.4, 1.8, 2), tone(CLOTH), k + 3)
    return s


def tree():
    """A stem that winds round nothing. y = 0 is its foot."""
    s = Shape()
    for turn, tall in ((0, 15), (180, 12.4)):
        pts = []
        for k in range(8):
            t = k / 7
            a, r = math.radians(turn + 300 * t), 1.9 * math.sin(math.pi * min(t * 1.15, 1)) + 0.2
            pts.append((math.sin(a) * r, tall * t, math.cos(a) * r, 0.75 * (1 - 0.62 * t)))
        tube(s, pts, (shade(STONE, 0.95), IVORY), 6)
    return s


def tree_leaves():
    """Discs of leaf that hang round the stem in tiers, broad and thin. Origin at the stem's foot."""
    s = Shape()
    for y, r, n, lift, c in ((9.4, 5.6, 7, 0.9, 0x5C4FC0), (12.6, 4.4, 6, 1.4, 0x7F6BE0), (15.6, 3, 5, 1.8, 0xB28AF0)):
        for k in range(n):
            a = 2 * math.pi * (k + y) / n + rng.uniform(-0.12, 0.12)
            side, reach = np.array((math.cos(a), 0, -math.sin(a))), np.array((math.sin(a), 0, math.cos(a)))
            tips = [reach * r * q + side * r * w + np.array((0, y + h, 0)) for q, w, h in ((0.16, 0, 0.2), (0.5, 0.3, lift * 0.5), (0.5, -0.3, lift * 0.5), (0.84, 0.22, lift), (0.84, -0.22, lift), (1.12, 0, lift * 0.4), (0.6, 0, lift * 0.4 + 0.55))]
            s.hull(tips, tone(c, 0.08))
    return s


def fern():
    """Curling fronds and bells, teal over violet."""
    s = Shape()
    for k in range(9):
        a, long = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2), rng.uniform(3, 4.4)
        out_, side = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        rows = [(0.1, 0, 0.16), (0.36, 0.5, 0.5), (0.72, 0.66, 0.42), (0.96, 0.5, 0.2), (0.9, 0.3, 0.04)]
        for (q0, y0, w0), (q1, y1, w1) in zip(rows, rows[1:]):
            s.hull([out_ * long * q + side * long * w * e * 0.42 + np.array((0, long * y + d, 0)) for q, y, w in ((q0, y0, w0), (q1, y1, w1)) for e in (-1, 1) for d in (0, 0.14)], tone((TEAL, 0x57AE9E, 0x4C63B8)[k % 3], 0.08))
    return s


def blooms():
    """Lanterns that float over a bed, tied to nothing."""
    s = Shape()
    for x, y, z, r in ((-6.4, 7.4, 0.6, 0.8), (-2.6, 5.4, -1.8, 0.55), (5.8, 8.2, -0.8, 0.75), (9.2, 5.8, 1.2, 0.55), (-10.4, 5.2, -0.6, 0.5), (2.4, 4.8, 2.2, 0.45)):
        s.add(crystal(r, r * 3), (x, y, z))
    return s


def lift_pad():
    """Round, about 15 across its top, two low steps up from any side. The game moves whoever stands on it. It has no wider foot: the one in the
    inner ward stands close beside the citadel's stair."""
    s = Shape()
    lathe(s, (0, 0, 0), [(6.8, -9), (7.8, -1.2), (7.8, 0.1), (7.7, 0.5), (7.35, 0.55), (7.25, 1), (7.1, 1.1), (6.4, 1.12), (0.1, 1.12)], lambda i, k: (DARK, tone(STONE, 0.04), GOLD, tone(IVORY, 0.03), GOLD, GOLD, IVORY, tone(IVORY, 0.02))[i], 24)
    s.add(star(4.8, (GOLD, VIOLET), 8, 0.4, 0.14), (0, 1.1, 0))
    for k in range(3):  # three arms lean over it, wide apart
        one = Shape()
        horn(one, 0, [(-3, 8, 1.5), (5, 8.9, 1.6), (11, 8.7, 1.4), (16, 6.6, 0.3)], 2.2, IVORY, radius=0, turn=0)
        s.add(one, yaw=120 * k + 60)
    return s


def lift_light():
    s = Shape()
    for k in range(24):
        t = [2 * math.pi * (k + e) / 24 for e in (0.12, 0.88)]
        s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (5.5, 6.05) for y in (0.8, 1.26)], LIGHT)
    for k in range(3):
        s.add(crystal(0.7, 3), (math.sin(math.radians(120 * k + 60)) * 5.8, 17, math.cos(math.radians(120 * k + 60)) * 5.8))
    return s


def way(kit, name, points, level, top):
    """A paved way along these points (x, z, half width), three slabs across. Its mesh is drawn round its own middle."""
    s, line = Shape(), [np.array(p, float) for p in points]
    mid = np.mean([p[:2] for p in line], 0)
    fine = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, round(np.hypot(*(b - a)[:2]) / 6.5))
        fine += [a + (b - a) * (k + 1) / n for k in range(n)]
    fine = np.array(fine)
    d = np.gradient(fine[:, :2], axis=0)
    d /= np.hypot(*d.T)[:, None]
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    for k in range(len(fine) - 1):
        cuts = (-1, -0.86, -0.3 + 0.12 * (k % 2), 0.3 + 0.12 * (k % 2), 0.86, 1)
        for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
            pts, edge = [], j in (0, 4)
            for i, e in ((k, 0.015 if not edge else 0), (k + 1, -0.015 if not edge else 0)):
                for u in (a + (0.01 if not edge else 0), b - (0.01 if not edge else 0)):
                    p = fine[i, :2] + d[i] * e * 6.5 + side[i] * u * fine[i, 2] - mid
                    pts += [(p[0], -0.8, p[1]), (p[0], top + (0.08 if edge else 0), p[1])]
            s.hull(pts, GOLD if edge and k % 6 == 0 else DARK if edge else tone(shade(STONE, 1.12) if (k + j) % 3 else IVORY, 0.04))
    kit.mesh(name, s)
    kit.place(name, *mid, 0, y=level)


# ---------------------------------------------------------------- the chasm
WATERS = (0x2B6CB4, 0x327BC2, 0x3D8BD0, 0x55A3DC)


def ripple(a, r):
    """Height of the water at an angle and radius. It repeats every 15 degrees, so pieces join."""
    t = math.radians(a) * 24
    return 0.2 * math.sin(t + r * 0.35) + 0.1 * math.sin(2 * t - r * 0.22)


def water(angles, radii, middle, keep=None):
    """A sheet of current, drawn round the castle. Its bright streaks lie along the way it runs."""
    s, r_ = Shape(), np.random.default_rng(8)
    c, m = np.zeros(2), hill.spot(np.zeros(2), 1, middle)
    base_ = m * 260
    yaw = math.radians(-face(m))

    def at(a, r):
        p = hill.spot(c, r, a) - base_
        return (p[0] * math.cos(yaw) + p[1] * math.sin(yaw), ripple(a, r), -p[0] * math.sin(yaw) + p[1] * math.cos(yaw))
    streak = {r: r_.uniform(0, 1) for r in radii}
    for a, b in zip(angles, angles[1:]):
        for r, q in zip(radii, radii[1:]):
            if keep and not keep(a, b, r, q):
                continue
            pts = [at(a, r), at(b, r), at(b, q), at(a, q)]
            col = [WATERS[min(3, int(streak[r] * 2.4 + r_.uniform(0, 1.6)))] for _ in range(2)]
            up = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[1] > 0
            s.poly(pts, [(0, 1, 2), (0, 2, 3)] if up else [(2, 1, 0), (3, 2, 0)], col)
    return s


def foam():
    """Streaks of white on the whole ring of water. It turns about the castle, so the current is seen to run."""
    s, r_ = Shape(), np.random.default_rng(4)
    for k in range(58):
        a, r, long, wide = 2 * math.pi * (k + r_.uniform(-0.3, 0.3)) / 58, r_.uniform(240, 272), r_.uniform(7, 20), r_.uniform(0.5, 1.2)
        pts = []
        for t, w in ((-0.5, 0), (-0.2, 1), (0.25, 0.7), (0.5, 0), (0.25, -0.5), (-0.2, -0.8)):
            q, b = r + w * wide, a + t * long / r
            pts.append((math.sin(b) * q, 0.0, math.cos(b) * q))
        s.poly(pts, [tuple(range(6))], 0xD8EEF8)
        s.poly([(x, -0.05, z) for x, _, z in pts], [tuple(range(5, -1, -1))], 0xD8EEF8)
    return s


def spout():
    """A mouth in the castle rock, facing +Z, that lets the water of the wards out. y = 0 is the sill."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-4, -3.4, -5), (4, -3.4, -5), (-3.2, -2, 6), (3.2, -2, 6), (-4, -0.4, -5), (4, -0.4, -5), (-3.4, -0.4, 6.4), (3.4, -0.4, 6.4))], IVORY)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((2.6, -1, -5), (4.6, -1, -5), (2.6, -1, 6.6), (3.8, -1, 6.6), (2.6, 4, -5), (4.6, 4, -5), (2.6, 1.6, 6.6), (3.8, 1.6, 6.6))], shade(STONE, 1.05))
        s.hull([(side * x, y, z) for x, y, z in ((3.2, 1, 5), (4.8, 1, 5), (3.2, 1, 7), (4.8, 1, 7), (4.6, 5, 8.6))], GOLD)
    return s.hull([(x, y, z) for x, y, z in ((-4.8, 4, -6), (4.8, 4, -6), (-4.8, 4, 1.6), (4.8, 4, 1.6), (0, 7.4, 0.6), (0, 7.4, -6))], IVORY)


FALL = 39.5


def falling():
    """The sheet that drops from it into the chasm."""
    s = Shape()
    path = [(-4, 0.5), (5, 0.45), (7.6, -1), (9.4, -7), (10.8, -20), (11.6, -34), (12, -FALL)]
    for j in range(4):
        x = (-2.5 + j * 1.25, -2.5 + (j + 1) * 1.25)
        for k, ((z0, y0), (z1, y1)) in enumerate(zip(path, path[1:])):
            g0, g1 = 1 + 0.06 * k, 1 + 0.06 * (k + 1)
            bump = 0.35 * ((j + k) % 2)
            s.hull([(a * g, y - e * 0.5, z + bump - e * 0.4) for z, y, g in ((z0, y0, g0), (z1, y1, g1)) for a in x for e in (0, 1)], WATERS[1 + (j + k) % 3] if (j + 2 * k) % 5 else 0xD8EEF8)
    return s


def chasm_way(side):
    """The way up out of the water on one side: a stair along the bank, then a deck that reaches the land outside. Drawn in the
    stair's own axes: it rises towards -Z from y = 0 at the bed. Returns the mesh, its place, yaw, and the points walked."""
    H, at = hill.HILL, hill.spot
    start, end, deck = at(H, 267, side * (62 if side > 0 else 69)), at(H, 271, side * 84.5), at(H, 281, side * 86.1)
    out_, along = (deck - H) / np.hypot(*(deck - H)), None
    along = np.array([out_[1], -out_[0]])
    top = max(ground(*(deck + out_ * u + along * v)) for u in np.arange(0, 17.1, 1.5) for v in np.arange(-9, 9.1, 3)) + 0.3
    rise, run, mid = top - hill.BED, float(np.hypot(*(end - start))), (start + end) / 2
    yaw = face(start - end)
    s = stair(run, rise, 19)
    t = math.radians(-yaw)

    def local(p):
        d = p - mid
        return np.array([d[0] * math.cos(t) + d[1] * math.sin(t), -d[0] * math.sin(t) + d[1] * math.cos(t)])
    plan = [local(deck + out_ * u + along * v) for u, v in ((-17, -9.4), (-17, 9.4), (17, 9.4), (17, -9.4))]
    prism(s, plan, (-10, rise - 3.2), DARK, (1.2, 0.2))
    prism(s, plan, (rise - 3.2, rise - 2), GOLD, (1, 1))
    prism(s, plan, (rise - 2, rise + 0.08), IVORY, (0.7, 0.7))
    m = local(deck)
    s.add(star(7.4, (GOLD, VIOLET), 8, 0.38, 0.12), (m[0], rise + 0.08, m[1]))
    for k in range(1, 4):  # and down again to the land outside
        steps = [local(deck + out_ * u + along * v) for u, v in ((15, -7.6 - k * 0.3), (15, 7.6 + k * 0.3), (16.8 + k * 2.2, 7.6 + k * 0.3), (16.8 + k * 2.2, -7.6 - k * 0.3))]
        prism(s, steps, (rise - 9, rise - 1.1 * k), shade(STONE, 1.1 - 0.05 * k))
    far = 1 if (deck + along - H) @ (end - deck) < (deck - along - H) @ (end - deck) else -1  # the side away from the stair
    line = [local(deck + out_ * u + along * v) for u, v in ((-16.4, -far * 8.8), (-16.4, far * 8.8), (13, far * 8.8))]
    for a, b in zip(line, line[1:]):
        breast(s, a, b, rise)
    for a in line:
        lathe(s, (a[0], rise, a[1]), [(1.5, -1), (1.5, 5), (2, 5.6), (2, 6.2), (0.05, 10)], lambda i, k: (IVORY, GOLD, GOLD, INDIGO)[i], 8)
    walk = [(*start, hill.BED), (*end, top), (*deck, top), (*(deck + out_ * 21), None)]
    return s, mid, yaw, walk


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_wayhaven_wards")
    H, I, C, at = hill.HILL, hill.INNER, hill.CROWN, hill.spot
    O, U = hill.OUTER_Y, hill.INNER_Y
    plan = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))
    out = lambda a: at(np.zeros(2), 1, a)  # noqa: E731
    put = lambda mesh, p, yaw, y: kit.place(mesh, p[0], p[1], yaw, y=y)  # noqa: E731

    # The inner wall: from the gate's far side round to its near side, a bay of light and a bay of stone in each piece.
    for name, bays in (("WD_WALL", 2), ("WD_WALL_END", 1)):
        s, light = inner_wall(bays)
        kit.mesh(name, s)
        kit.mesh(f"{name}_GLOW", light, solid=False)
        kit.fit(name, f"{name}_GLOW")
    first = 150.0
    put("WD_WALL_END", at(I, hill.INNER_R, first + BAY / 2), face(out(first + BAY / 2)), U)
    for k in range(22):
        a = first + BAY + (k + 0.5) * 2 * BAY
        put("WD_WALL", at(I, hill.INNER_R, a), face(out(a)), U)
    kit.mesh("WD_TOWER", inner_tower())
    kit.mesh("WD_TOWER_GLOW", tower_light(), solid=False, effect="Glow", emit=(0, 68, 0))
    kit.mesh("WD_TOWER_TOP", tower_top(), solid=False, anim="Float")
    kit.fit("WD_TOWER", "WD_TOWER_GLOW")
    kit.fit("WD_TOWER", "WD_TOWER_TOP", (0, 75, 0))
    for t in plan["towers"]:
        if t["wall"] == "inner":
            put("WD_TOWER", t["at"], t["yaw"], U)

    # The gate, its landing, and the ramp up to it.
    g = next(row for row in plan["gates"] if row["wall"] == "inner")
    gate, yaw = np.array(g["at"]), g["yaw"]
    kit.mesh("WD_GATE_ARM", pylon())
    kit.mesh("WD_GATE_GLOW", gate_light(), solid=False, effect="Glow", emit=(0, 26, 11))
    kit.mesh("WD_GATE_RING", hoop(RING_R, 2, 12, flat=False, sides=44), solid=False, anim="Roll")
    kit.mesh("WD_GATE_KEYSTONE", keystone(), solid=False, anim="Float")
    kit.mesh("WD_LANDING", landing())
    kit.mesh("WD_LANDING_EDGE", landing_edge())
    kit.fit("WD_LANDING", "WD_LANDING_EDGE")
    kit.fit("WD_LANDING", "WD_GATE_ARM", (GATE_ARM, 0, 0))
    kit.fit("WD_LANDING", "WD_GATE_ARM", (-GATE_ARM, 0, 0), 180)
    kit.fit("WD_LANDING", "WD_GATE_GLOW")
    kit.fit("WD_LANDING", "WD_GATE_RING", (0, RING_Y, 11))
    kit.fit("WD_LANDING", "WD_GATE_KEYSTONE", (0, 54, 0))
    put("WD_LANDING", gate, yaw, U)
    kit.mesh("WD_RAMP", ramp_part())
    kit.mesh("WD_RAMP_EDGE", ramp_edge())
    kit.mesh("WD_RAMP_GLOW", ramp_light(), solid=False)
    kit.fit("WD_RAMP", "WD_RAMP_EDGE")
    kit.fit("WD_RAMP", "WD_RAMP_GLOW")
    for k in range(RAMP_PARTS):
        a = RAMP_FROM + (k + 0.5) * RAMP_TURN
        put("WD_RAMP", at(I, RAMP_R, a), face(out(a)), O + 0.2 + (k + 0.5) * RAMP_LIFT)

    # Ward buildings.
    kit.mesh("WD_STAND_IN_BLADE", sword(Shape(), (0, 0.2, 0), 6.4), solid=False)
    kit.mesh("WD_STAND_IN_SHIELD", shield(Shape(), (0, 1.8, 0), 1.45, VIOLET), solid=False)
    kit.mesh("WD_STAND_IN_CRATE", crate(Shape(), (0, 0, 0), 2.4, 0, CLOTH), solid=False)
    kit.mesh("WD_RACK", rack())
    for slot, x, thing in RACK_SLOTS:
        kit.show("WD_RACK", slot, (x, 2.7, 0.2) if thing.endswith("BLADE") else (x - 0.2, 3, 0.5), (1.7, 6.6, 1), thing, kind="weapon")
    for royal, name in ((False, "WD_JAMB"), (True, "WD_JAMB_ROYAL")):
        kit.mesh(name, jamb(royal))
    shells = {}
    for wide, royal in ((46, False), (46, True), (52, False), (52, True), (56, False)):
        name = f"WD_WALLS_{wide}{'_ROYAL' if royal else ''}"
        s, light = walls(wide, royal)
        kit.mesh(name, s)
        if f"WD_LIGHT_{wide}_GLOW" not in kit.meshes:
            kit.mesh(f"WD_LIGHT_{wide}_GLOW", light, solid=False, effect="Lamp", emit=(0, 13, 1))
        shells[wide, royal] = name
    kit.mesh("WD_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("WD_SKIFF", skiff(), solid=False, anim="Float")
    rows = {w["name"]: w for w in plan["wards"]}
    doors = {}
    for label, (name, wide, royal, roof, room, (forward, left), racks, loads) in BUILDINGS.items():
        host, kind = f"WD_{name}", "WD_JAMB_ROYAL" if royal else "WD_JAMB"
        kit.mesh(host, room())
        kit.mesh(f"{host}_ROOF", roof())
        kit.fit(host, shells[wide, royal])
        kit.fit(host, f"WD_LIGHT_{wide}_GLOW")
        for side in (-1, 1):
            kit.fit(host, kind, (side * (wide / 2 - JAMB / 2), 0, FRONT))
        kit.fit(host, f"{host}_ROOF")
        for x, z, turn in racks:
            kit.fit(host, "WD_RACK", (x, FLOOR, z), turn)
        for k, (x, y) in enumerate(loads):
            kit.show(host, f"SHELF_{k + 1}", (x, FLOOR + y, -6.2), (4.6, 3.4, 2.4), "WD_STAND_IN_CRATE", kind="stores")
        if name == "SMITH":
            kit.fit(host, "WD_FIRE_GLOW", (0, FLOOR + 3.2, -4.4))
            kit.fit(host, "WD_FIRE_GLOW", (0, 46, -1), scale=1.7)
        if name == "MOUNTS":
            kit.fit(host, "WD_SKIFF", (14, FLOOR + 3.6, 1.4))
        row = rows[label]
        a = math.radians(row["yaw"])
        ahead = np.array([math.sin(a), math.cos(a)])
        p = np.array(row["at"]) + ahead * forward + np.array([ahead[1], -ahead[0]]) * left
        put(host, p, row["yaw"], row["y"])
        doors[label] = (p, ahead)

    row = rows["Fate shrine"]
    kit.mesh("WD_SHRINE", shrine_floor())
    kit.mesh("WD_SHRINE_ARMS", shrine_arms())
    kit.mesh("WD_SHRINE_ROOF", shrine_roof(), solid=False, anim="Float")
    kit.mesh("WD_ALTAR", altar())
    kit.mesh("WD_SHRINE_CORE_GLOW", crystal(3, 13), solid=False, anim="Hover", effect="Motes")
    kit.mesh("WD_SHRINE_RING", hoop(6.4, 0.7, 8), solid=False, anim="Spin")
    kit.mesh("WD_SHRINE_WHEEL", hoop(8.2, 0.7, 12, flat=False), solid=False, anim="Roll")
    for part, y in (("WD_SHRINE_ARMS", 0), ("WD_SHRINE_ROOF", 38), ("WD_ALTAR", 0.2), ("WD_SHRINE_CORE_GLOW", 21), ("WD_SHRINE_RING", 21), ("WD_SHRINE_WHEEL", 21)):
        kit.fit("WD_SHRINE", part, (0, y, 0))
    put("WD_SHRINE", row["at"], row["yaw"], row["y"])

    # The training yard, open at both ends; targets stand on the town side so nobody shoots towards the ramp.
    p = at(H, 162, -8)
    kit.mesh("WD_YARD", yard())
    kit.mesh("WD_DUMMY", dummy())
    kit.mesh("WD_TARGET", target(), solid=False, anim="Float")
    for x in (-30, -15, 0, 15, 30):
        kit.fit("WD_YARD", "WD_TARGET", (x, 8, -20))
    for x in (-13, 15):
        kit.fit("WD_YARD", "WD_DUMMY", (x - 6, 0.4, 14), 180)
        kit.fit("WD_YARD", "WD_DUMMY", (x + 6, 0.4, 14), 180)
    for x in (-25, 25):
        kit.fit("WD_YARD", "WD_RACK", (x, 0.4, 21.4), 180)
    put("WD_YARD", p, face(H - p), O)

    # The royal gardens.
    kit.mesh("WD_BED", planter())
    kit.mesh("WD_TREE", tree())
    kit.mesh("WD_TREE_LEAVES", tree_leaves(), solid=False, anim="Foliage", pivot=(0, 8, 0))
    kit.mesh("WD_FERN", fern(), solid=False, anim="Foliage")
    kit.mesh("WD_BLOOMS_GLOW", blooms(), solid=False, anim="Float", effect="Motes")
    kit.fit("WD_TREE", "WD_TREE_LEAVES")
    kit.fit("WD_BED", "WD_BLOOMS_GLOW")
    on = curve(BED_R)
    for k, a in enumerate((28, 46, 64, 82, 100)):
        p, turn = at(I, BED_R, a), face(out(a))
        put("WD_BED", p, turn, U)
        t = math.radians(turn)

        def there(x, q):
            u, _, v = on(x, 0, q)
            return p + np.array([u * math.cos(t) + v * math.sin(t), -u * math.sin(t) + v * math.cos(t)])
        trees = ((0, 0, 1.15),) if k % 2 == 0 else ((-7.2, 0, 0.9), (7, 0.4, 1.02))
        for x, q, size in trees:
            u = there(x, q)
            kit.place("WD_TREE", u[0], u[1], 70 * k + x * 9, y=U + 2.6, scale=size)
        for x, q, size in (((-8.4, -0.4, 1), (8.2, 0.6, 0.9)) if k % 2 == 0 else ((0, 0, 1.1),)):
            u = there(x, q)
            kit.place("WD_FERN", u[0], u[1], 47 * k + x * 5, y=U + 2.7, scale=size)

    # Ways between all of it.
    def ring(middle, rows_):
        return [(*at(middle, r, a), w) for a, r, w in rows_]
    way(kit, "WD_WAY_GATE", ring(H, ((30, 205, 13), (30, 176, 13))), O, 0.22)
    way(kit, "WD_WAY_RAMP", ring(H, ((6, 162, 8), (18, 165, 8), (30, 169, 10), (44, 168, 10), (56, 164, 10))) + ring(I, ((76, 164, 9), (83, 163, 8.4), (88.2, 163, 8))), O, 0.34)
    way(kit, "WD_WAY_SMITHS", ring(H, [*((a, 163, 8) for a in (-22.4, -32, -44, -56, -68, -80)), (-92, 165.5, 7.6), (-104, 168, 6), (-114, 169.5, 4)]), O, 0.34)
    way(kit, "WD_WAY_GARDENS", ring(I, ((138, 137, 11), (137.6, 128, 10), (130, 122, 9), (120, 117, 8.6), (108, 114, 8.6), (92, 113.5, 8.6), (76, 113.5, 8.6), (60, 113.5, 8.6), (44, 113.5, 8.6), (32, 113.5, 8.4), (24, 118, 6), (17, 122, 5.6), (10, 125, 6), (0, 125, 6.4))), U, 0.34)
    way(kit, "WD_WAY_ROOMS", ring(I, ((-0.4, 125, 6.4), (-16, 125, 6.4), (-28, 115, 7), (-38, 103, 6.6), (-50, 99.5, 6), (-62, 100, 6), (-76, 101.5, 5.6), (-90, 103.4, 5), (-102, 107, 4), (-112, 109.4, 3))), U, 0.34)

    # The light lifts, where the outline had them.
    kit.mesh("WD_LIFT", lift_pad())
    kit.mesh("WD_LIFT_GLOW", lift_light(), solid=False, effect="Lamp", emit=(0, 6, 0))
    kit.mesh("WD_LIFT_RING", hoop(5.2, 0.6, 6), solid=False, anim="Spin")
    kit.fit("WD_LIFT", "WD_LIFT_GLOW")
    kit.fit("WD_LIFT", "WD_LIFT_RING", (0, 12.5, 0))
    low, high = at(H, 384, 28), at(I, 122, 17)
    put("WD_LIFT", low, face(out(28)), ground(*low))  # turned so the ways pass between its arms
    put("WD_LIFT", high, face(out(17)), U)

    # The chasm.
    radii = np.arange(228, 293, 8.0)
    kit.mesh("WD_WATER", water(np.arange(-7.5, 7.6, 2.5), radii, 0), solid=False, effect="Flow", emit=(0, 0.5, 0))
    wet = {}

    def level(a, r):
        return wet.setdefault((a, r), ground(*at(H, r, a)))

    def keep(a, b, r, q):
        near = [at(H, e, f) for e in (r, q) for f in (a, b)]
        if min(np.hypot(*(n - hill.FORT)) for n in near) > 108 and r >= 292:
            return False
        return r < 292 or min(level(x, y) for x in (a, b) for y in (r, q)) < hill.WATER + 1.5
    kit.mesh("WD_WATER_FORT", water(np.arange(7.5, 52.6, 2.5), np.arange(228, 397, 8.0), 30, keep), solid=False, effect="Flow", emit=(0, 0.5, 0))
    for a in range(60, 361, 15):
        put("WD_WATER", at(H, 260, a), face(out(a)), hill.WATER + 0.4)
    put("WD_WATER_FORT", at(H, 260, 30), face(out(30)), hill.WATER + 0.4)
    kit.mesh("WD_FOAM", foam(), solid=False, anim="Spin")
    put("WD_FOAM", H, 0, hill.WATER + 0.95)
    kit.mesh("WD_SPOUT", spout())
    kit.mesh("WD_FALL", falling(), solid=False, effect="Fall", emit=(0, -FALL + 1, 12))
    kit.fit("WD_SPOUT", "WD_FALL")
    for a in (-19, 71, -108, 161):
        put("WD_SPOUT", at(H, 228, a), face(out(a)), 292)
    walks = {}
    for side, name in ((-1, "WD_CHASM_STAIR_WEST"), (1, "WD_CHASM_STAIR_EAST")):
        s, p, turn, walks[name] = chasm_way(side)
        kit.mesh(name, s)
        put(name, p, turn, hill.BED)
    kit.free(*kit.meshes)  # all of it stands at the height castle_hill.py gives
    for name, walk in walks.items():
        print("WALK", name, [tuple(None if v is None else round(float(v), 1) for v in q) for q in walk])
    for label, (p, ahead) in doors.items():
        print("DOOR", label, [round(float(v), 1) for v in (*(p + ahead * (FRONT + 10)), *p)])

    eye = lambda p, y, to, h: ((p[0], y, p[1]), (to[0], h, to[1]))  # noqa: E731
    kit.view("ramp", *eye(at(H, 200, 93), O + 8, at(I, 150, 112), U + 4))
    kit.view("under", *eye(at(H, 196, 40), O + 7, at(I, 146, 62), U + 14))
    kit.view("gate", *eye(at(I, 166, 123), U + 4, gate + (3, 4), U + 22))
    kit.view("gate_in", *eye(at(I, 116, 126), U + 7, gate, U + 26))
    kit.view("smiths", *eye(at(H, 150, -28), O + 8, at(H, 196, -58), O + 17))
    kit.view("stores", *eye(at(H, 146, -72), O + 9, at(H, 196, -100), O + 17))
    kit.view("guards", *eye(at(H, 150, 44), O + 8, at(H, 196, 72), O + 17))
    for label, side in (("Barracks", 14), ("Royal smith", 9), ("Mounts and skiffs", -12), ("Royal rooms", 10), ("Royal armoury", -9), ("Storehouse", 8), ("Granary", 8), ("Guest rooms", -10), ("Wardens' hall", 12)):
        p, ahead = doors[label]
        across, y = np.array([ahead[1], -ahead[0]]), rows[label]["y"]
        eye_ = p + ahead * 9.6 + across * side * 0.45
        kit.view("in_" + label.split()[-1].strip("'").lower(), *eye(eye_, y + 7.5, p - ahead * 5 - across * side * 0.75, y + 4.5))
    p, ahead = np.array(rows["Fate shrine"]["at"]), out(-52)
    kit.view("shrine", *eye(p - ahead * 34 + hill.UP * 12, U + 7, p, U + 21))
    kit.view("gardens", *eye(at(I, 110, 24), U + 7, at(I, 128, 62), U + 8))
    kit.view("yard", *eye(at(H, 132, 10), O + 9, at(H, 172, -14), O + 5))
    kit.view("chasm", *eye(at(H, 250, 56), 266, at(H, 274, 84), 268))
    kit.view("chasm_west", *eye(at(H, 312, -80), 284, at(H, 270, -84), 268))
    kit.view("deck", *eye(at(H, 283, 88), 295, at(H, 268, 70), 258))
    kit.view("ledge", *eye(at(I, 124, 34), U + 8, at(I, 132, 8), U + 6))
    kit.view("gate_front", *eye(at(H, 262, 147), U + 34, gate, U + 14))
    kit.view("lift", *eye(low + (22, 18), 270, low, 268))
    kit.view("air", *eye(at(H, 250, 95), 480, at(H, 60, 100), 336))
    kit.view("air_west", *eye(at(H, 270, -75), 470, at(H, 100, -75), 330))
    kit.finish()


if __name__ == "__main__":
    main()
