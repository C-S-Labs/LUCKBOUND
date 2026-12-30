"""Saffron Wells, what the city shares: the Sun dome, the half wall and its great gate, the three wells, the mirrors that pass light over the
roofs, shade sails, the caravan fires, and the lamps, palms and benches along the roads.

The land's force is heat: a mirage shows a thing twice, the second time upside down in the air above it. Here the mirage has set hard. So the wall has a
second row of battlements hanging point to point over the first, each well has its twin above it with the water rising between them, and the dome
hangs over its hall, split in two, round a captive sun. The other force is the sun itself: mirrors catch it and hand it on.

Positions come from continent/saffron_wells.json and places.json only. Walls and the gate are turned to face away from the middle here, whatever yaw the
plan gives them. Models face +Z; local Y = 0 is the ground or floor a piece stands on. Anything that moves, glows or hangs is its own mesh.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
from sculpt_tools import mix
from prop_tools import ROOT, Set, Shape, ground, turn
from build_land import paving  # noqa: E402
from city_wayhaven import hoop, lathe, shade, star
from city_wayhaven_walls import block
import city_saffron_wells_houses as homes  # its cases, casks and bales, and what joins two houses
import water

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
C = TOWNS["saffron_wells"]
FOOT, STONE, WOOD, LIGHT = (C[k] for k in ("FOOT", "STONE", "WOOD", "LIGHT"))
SAND, CLAY, HONEY, RUST = (mix(c, STONE, q) for c, q in zip(C["WALLS"], (0.42, 0.34, 0.5, 0.2)))  # mud brick, the same earths as the houses
PALE = mix(C["PALE"], STONE, 0.55)  # carved stone
GOLD, GILD = mix(C["METAL"], FOOT, 0.56), mix(C["METAL"], STONE, 0.3)  # old bronze; gilding, on the Sun dome only
DEEP = mix(WOOD, 0x000000, 0.6)  # what an opening shows
TEAL, SAFFRON, BRICK, BLUE = (mix(c, d, q) for c, d, q in zip(C["ROOFS"], (FOOT, STONE, WOOD, FOOT), (0.45, 0.5, 0.25, 0.5)))  # dyes and tile, faded by the sun
RED, EMBER = mix(C["ACCENT"][0], WOOD, 0.45), mix(C["ACCENT"][1], WOOD, 0.5)
WATER = 0x4E9A94
rng = np.random.default_rng(57)
HAZE = 0x9FC4BE  # what a mirage is made of, once it has set
T = math.tan(math.radians(22.5))  # half the side of an eight-sided room, for each stud from its middle
OUT = 1 / math.cos(math.radians(22.5))


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- the town's own shapes
def keel(half, spring, peak, n=6):
    """The right side of the town's arch, from its spring to its point."""
    return [(half * math.cos(u * math.pi / 2) ** 0.85 if u < 1 else 0.0, spring + (peak - spring) * (0.78 * math.sin(u * math.pi / 2) + 0.22 * u ** 2.5)) for u in np.linspace(0, 1, n + 1)]


def quad(s, pts, color, out):
    """One flat face, turned so that it looks along out."""
    p = np.array(pts, float)
    flip = np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(out, float) < 0
    return s.poly(pts, [(0, *range(len(pts) - 1, 0, -1)) if flip else tuple(range(len(pts)))], color)


def band(s, half, foot, spring, peak, wide, z, color, n=4, back=False):
    """An arch standing out from a wall, legs and all. z is its back and front. Its back is left open unless it can be seen."""
    a, b = keel(half, spring, peak, n), keel(half + wide, spring, peak + wide * 1.4, n)
    if spring > foot:
        a, b = [(half, foot), *a], [(half + wide, foot), *b]
    for side in (-1, 1):
        for p, q, u, v in zip(a, a[1:], b, b[1:]):
            line = np.array((q[1] - p[1], p[0] - q[0]))  # points away from the opening
            for pts, out in (([(*p, z[1]), (*q, z[1]), (*v, z[1]), (*u, z[1])], (0, 0, 1)), ([(*p, z[0]), (*q, z[0]), (*q, z[1]), (*p, z[1])], (-line[0] * side, -line[1], 0)),
                             ([(*u, z[0]), (*v, z[0]), (*v, z[1]), (*u, z[1])], (line[0] * side, line[1], 0)), ([(*p, z[0]), (*q, z[0]), (*v, z[0]), (*u, z[0])], (0, 0, -1)))[:4 if back else 3]:
                quad(s, [(side * x, y, d) for x, y, d in pts], color, out)
        quad(s, [(side * x, a[0][1], d) for x, d in ((a[0][0], z[0]), (b[0][0], z[0]), (b[0][0], z[1]), (a[0][0], z[1]))], color, (0, -1, 0))
    return s


def gem(r, colors=(GOLD, shade(GOLD, 0.8)), points=8, inner=0.5, thick=0.5):
    """A star in low relief, facing +Z: light and dark halves to every ray, open at the back."""
    ring = [(math.sin(math.pi * k / points) * q, math.cos(math.pi * k / points) * q, 0) for k in range(2 * points) for q in [r if k % 2 == 0 else r * inner]]
    n = 2 * points
    return Shape().poly([(0, 0, thick), *ring], [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)], [colors[k % 2] for k in range(n)])


def fill(s, half, foot, spring, peak, z, color, n=6):
    """The panel inside an arch."""
    pts = keel(half, spring, peak, n)
    return s.hull([(side * x, y, q) for side in (-1, 1) for x, y in [(half, foot), *pts] for q in z], color)


def over(s, half, spring, peak, top, edge, z, color, n=6):
    """The wall round an open arch, from its spring up to a level top."""
    a = keel(half, spring, peak, n)
    for side in (-1, 1):
        for k in range(n):
            s.hull([(side * x, y, q) for x, y in (a[k], a[k + 1], (a[k][0], top), (a[k + 1][0], top)) for q in z], tone(color, 0.03))
        block(s, sorted((side * half, side * edge)), (spring, top), z, color)
    return s


def steps(s, x, y, z, wide, tall, color, tip=GOLD, up=1, n=3):
    """A stepped battlement. up = -1 hangs it point down."""
    for k in range(n):
        w = wide * (1 - k / n) / 2
        a, b = y + up * tall * k / n, y + up * tall * (k + 1) / n
        block(s, (x - w, x + w), sorted((a, b)), (z[0] + 0.12 * k, z[1] - 0.12 * k), tip if k == n - 1 else shade(color, 1 + 0.07 * k))
    return s


def khatam(s, r, y, wide, high, colors):
    """Two squares laid across each other: the eight-pointed star of this town, lying flat as an open frame."""
    for q, color in enumerate(colors):
        for k in range(4):
            a = [math.radians(45 * q + 90 * (k + e)) for e in (0, 1)]
            s.hull([(math.sin(t) * d, y + h + 0.12 * q, math.cos(t) * d) for t in a for d in (r, r - wide * 1.4) for h in (0, high)], color)
    return s


def dish(r):
    """A mirror of beaten gold, facing +Z: eight panels leaning in to a bright middle, a tiled back and eight small points."""
    s = Shape()

    def at(q, k, z):
        a = math.radians(45 * k + 22.5)
        return math.sin(a) * q, math.cos(a) * q, z
    for k in range(8):
        m = math.radians(45 * k + 45)
        out = (math.sin(m), math.cos(m), 0)
        quad(s, [(0, 0, 0), at(r, k, 0.32 * r), at(r, k + 1, 0.32 * r)], shade(GILD, (1.05 if k in (0, 7, 1) else 0.92) - 0.05 * (k % 2)), (0, 0, 1))
        quad(s, [(0, 0, -0.12 * r), at(r, k, 0.14 * r), at(r, k + 1, 0.14 * r)], TEAL if k % 2 else BLUE, (0, 0, -1))
        quad(s, [at(r * 0.98, k, 0.4 * r), at(r * 0.98, k + 1, 0.4 * r), at(r * 1.1, k + 1, 0.4 * r), at(r * 1.1, k, 0.4 * r)], PALE, (0, 0, 1))
        quad(s, [at(r * 0.98, k, 0.3 * r), at(r * 0.98, k + 1, 0.3 * r), at(r * 0.98, k + 1, 0.4 * r), at(r * 0.98, k, 0.4 * r)], PALE, (-out[0], -out[1], 0))
        quad(s, [at(r * 1.1, k, 0.14 * r), at(r * 1.1, k + 1, 0.14 * r), at(r * 1.1, k + 1, 0.4 * r), at(r * 1.1, k, 0.4 * r)], PALE, out)
        quad(s, [at(r * 0.98, k, 0.14 * r), at(r * 0.98, k + 1, 0.14 * r), at(r * 1.1, k + 1, 0.14 * r), at(r * 1.1, k, 0.14 * r)], PALE, (0, 0, -1))
        a = math.radians(45 * k)
        s.hull([(math.sin(a + e) * r * 1.02, math.cos(a + e) * r * 1.02, 0.27 * r) for e in (-0.18, 0.18)] + [(math.sin(a) * r, math.cos(a) * r, z) for z in (0.16 * r, 0.38 * r)] + [(math.sin(a) * r * 1.42, math.cos(a) * r * 1.42, 0.3 * r)], GOLD)
    return s


def moved(shape, at=(0, 0, 0), yaw=0, pitch=0, roll=0):
    shape.verts = [tuple(p) for p in Shape._set(shape.verts, at, yaw, pitch, roll)]
    return shape


def sweep(s, path, color, tip=None, deep=1.0):
    """A blade in the X-Y plane through (x, y, width) points."""
    for k, ((x0, y0, w0), (x1, y1, w1)) in enumerate(zip(path, path[1:])):
        pts = []
        for i, w in ((k, w0), (k + 1, w1)):
            p, q = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            d = np.array((q[0] - p[0], q[1] - p[1])) / math.hypot(q[0] - p[0], q[1] - p[1])
            x, y = path[i][:2]
            pts += [(x - d[1] * w / 2 * e, y + d[0] * w / 2 * e, z * w / 2 * deep) for e in (-1, 1) for z in (-1, 1)]
        s.hull(pts, tip if tip and k == len(path) - 2 else color)
    return s


def drop(r, high, color=LIGHT):
    """A long eight-sided lamp or lens, its middle at the origin."""
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.02, -high * 0.42), (r * 0.8, -high * 0.12), (r, 0.04 * high), (r * 0.6, high * 0.3), (0.02, high * 0.58)], lambda i, k: shade(color, (1, 0.84)[(i + k) % 2]), 6)


# ---------------------------------------------------------------- the Sun dome
DECK = 29.1  # the terrace over the hall
RIM, SPLIT, LEAN = 52, 5.4, 7  # where the hanging dome starts, how far each half is moved out, and how far it leans
SUN_Y, LENS_Y, MIRROR = 78, 131, (34.8, 45)  # MIRROR: how far out and how high the eight mirrors sit


def dome_base(deep, drop_):
    """Plinth, floor and the steps before the door. deep is how far it goes down; drop_ is from the floor to the street."""
    s = Shape()
    rings = [(34.7, -deep), (34.9, -9), (34.9, -7.8), (34.2, -7.6), (34.2, -1.7), (34.8, -1.5), (34.8, -0.5), (34.3, 0)]
    lathe(s, (0, 0, 0), [(a * OUT, y) for a, y in rings], lambda i, k: (FOOT, GOLD, FOOT, shade(STONE, (1, 0.92)[k % 2]), PALE, PALE, PALE)[i], 8)
    for k in range(8):  # blind arches, seen where the hill falls away
        one = Shape()
        for x in (-9.6, 0, 9.6):
            part = band(Shape(), 2.7, -deep + 2, -13, -9.8, 0.8, (34.3, 35.9), shade(FOOT, 1.35), 2)
            one.add(part, (x, 0, 0))
        for x in (-10.5, -3.5, 3.5, 10.5):
            one.hull([(x + a, -4.6 + b, z) for a, b in ((-1.6, 0), (1.6, 0), (0, 1.6), (0, -1.6)) for z in (34, 34.5)], TEAL if abs(x) > 5 else GOLD)
        s.add(one, yaw=45 * k)
    for a, b, c in ((25.4, 26.4, TEAL), (9, 10.2, GOLD)):  # bands and a star set in the floor
        for k in range(8):
            t = [math.radians(45 * k - 22.5 + e) for e in (0.3, 44.7)]
            s.hull([(math.sin(q) * r * OUT, y, math.cos(q) * r * OUT) for q in t for r in (a, b) for y in (-0.2, 0.14)], c)
    for k in range(8):
        a, c = math.radians(45 * k), (SAFFRON, CLAY) if k % 2 else (TEAL, BLUE)
        for side in (-1, 1):
            b = a + side * math.radians(22.5)
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q, r in ((a, 11.4), (a, 24.6), (b, 15.6)) for y in (-0.2, 0.12)], c[side > 0])
    n = max(1, math.ceil(drop_ / 1.15))
    for k in range(n):
        top = -(k + 1) * drop_ / n + 0.02
        block(s, (-8.4, 8.4), (-drop_ - 6, top), (34.4, 34.9 + 2.4 * (k + 1)), tone(PALE, 0.03))
    for side in (-1, 1):
        block(s, sorted((side * 8.6, side * 10.4)), (-drop_ - 6, 1.6), (33.4, 34.6 + 2.4 * n), SAND)
        block(s, sorted((side * 8.4, side * 10.6)), (1.6, 2.5), (33.2, 34.9 + 2.4 * n), GOLD)
    return s


def side_block(s, z0, z1, y0, y1, color, inset=0.0):
    """Fills one side of the eight, mitred at the corners."""
    return s.hull([(e * (z * T - inset), y, z) for e in (-1, 1) for z in (z0, z1) for y in (y0, y1)], color)


def dome_wall():
    """One closed side of the hall. Layered arches outside and in, round a star window."""
    s = Shape()
    side_block(s, 27.5, 30.4, 0, 27, SAND)
    side_block(s, 30.3, 31.5, 0, 2.2, DEEP)
    side_block(s, 27, 27.6, 0, 1.6, DEEP)
    side_block(s, 30.3, 31.3, 24.2, 26.98, CLAY)
    side_block(s, 26.9, 27.6, 21.6, 26.95, BLUE)
    y = 2.4
    for row in range(4):  # uneven blocks beside the arch
        tall = 5.3
        for side in (-1, 1):
            block(s, sorted((side * (8.6 + 0.4 * (row % 2)), side * 12.2)), (y + 0.12, y + tall - 0.12), (30.2, 30.8 + rng.uniform(0, 0.35)), tone((SAND, HONEY, CLAY)[int(rng.integers(3))], 0.06))
        y += tall
    for out in (True, False):
        one = Shape()
        band(one, 7.2, 1.8, 12.6, 21, 1.3, (0, 1.6), PALE)
        band(one, 5.9, 1.8, 11.8, 19, 1.35, (0, 1.0), HONEY)
        if out:
            band(one, 4.6, 1.8, 11, 17, 1.35, (0, 0.55), CLAY)
        fill(one, 4.7 if out else 6, 1.8, 11 if out else 11.8, 17 if out else 19, (-0.3, 0.2), DEEP if out else BLUE, 4)
        one.add(gem(4.3, (PALE, HONEY), 8, 0.72, 0.4), (0, 10.4, 0.22))
        for x in (-2.7, 0, 2.7):
            block(one, (x - 0.75, x + 0.75), (1.8, 4.6), (0.1, 0.5), RUST)
        s.add(one, (0, 0, 30.3) if out else (0, 0, 27.6), 0 if out else 180)
    return s


def dome_jamb():
    """Beside the door, from floor to the spring of its arch. The same on both sides."""
    s = Shape()
    block(s, (-3.1, 3.1), (0, 15), (27.4, 31.2), SAND)
    block(s, (-3.15, 3.15), (0, 2), (27.1, 32.8), DEEP)
    for w, z, c in ((3.12, 32.3, PALE), (2.3, 33.1, TEAL), (1.5, 33.9, PALE)):
        block(s, (-w, w), (2, 15), (31, z), c)
    for y in (6, 11):
        s.hull([(a, y + b, z) for a, b in ((-0.9, 0), (0.9, 0), (0, 1.8), (0, -1.8)) for z in (33.7, 34.2)], GOLD)
    return s


def dome_lintel():
    """The great porch over the door: arch in arch, up to a stepped crest above the terrace."""
    s = Shape()
    over(s, 6.6, 15, 22.6, 26.98, 12.4, (27.4, 31.1), SAND)
    over(s, 8.6, 15, 26, 34, 12.8, (31, 32.7), CLAY)
    band(s, 6.6, 15, 15, 22.6, 1.1, (27, 34.2), PALE, 6, True)
    band(s, 7.7, 15, 15, 24.1, 1.0, (30.6, 33.5), GOLD, 6)
    band(s, 10.6, 15, 15, 29, 1.0, (32.5, 33.4), PALE)
    for side in (-1, 1):
        block(s, sorted((side * 11.7, side * 13)), (15, 35.2), (30.9, 33.9), PALE)
        s.add(gem(1.8), (side * 9.6, 30.6, 32.75))
    block(s, (-13.4, 13.4), (34, 35.6), (30.8, 34.1), GOLD)
    steps(s, 0, 35.6, (31.2, 33.6), 18, 8.4, CLAY, PALE, n=4)
    for side in (-1, 1):
        steps(s, side * 11.2, 35.6, (31.2, 33.6), 4, 4.5, SAND, PALE)
    s.add(gem(3.2, (GOLD, PALE), 8, 0.45, 0.8), (0, 38.4, 33.65))
    return s


def dome_door():
    """One leaf, hinged at x = 0 and hanging towards +X: a gold grille of rays."""
    s = Shape()
    for x in (0.5, 5.9):
        block(s, (x - 0.4, x + 0.4), (0.3, 14.6), (-0.4, 0.4), GOLD)
    for y in (0.7, 7, 14.2):
        block(s, (0.9, 5.5), (y - 0.4, y + 0.4), (-0.35, 0.35), GOLD)
    for k in range(5):
        a = math.radians(18 * k + 9)
        s.beam((0.8, 7.2, 0), (0.8 + min(4.8, 7 / max(math.tan(a), 0.2)) * 0.98, 7.2 + min(6.8, 4.8 * math.tan(a)), 0), 0.4, SAFFRON)
        s.beam((0.8, 6.8, 0), (0.8 + min(4.8, 6 / max(math.tan(a), 0.2)) * 0.98, 6.8 - min(5.8, 4.8 * math.tan(a)), 0), 0.4, TEAL)
    return s


def parapet(s, z=30.1):
    block(s, (-12.2, 12.2), (DECK, DECK + 2.6), (z, z + 1.3), PALE)
    for x in (-8, 0, 8):
        steps(s, x, DECK + 2.6, (z + 0.1, z + 1.2), 5.4, 3.6, SAND, PALE)


def deck(open_):
    """An eighth of the terrace. The open one leaves room for the stair to come up through it."""
    s, z1 = Shape(), 20.6 if open_ else 31.6
    side_block(s, 9.2, z1, 27.1, DECK, SAND)
    side_block(s, 11, min(z1, 26.4) - 0.8, 26.7, 27.3, BLUE, 1.2)
    side_block(s, 11.6, min(z1, 28) - 1.2, DECK - 0.2, DECK + 0.1, CLAY, 1.6)
    side_block(s, 9.2, 10, DECK - 0.05, DECK + 2.4, PALE)
    side_block(s, 9.1, 10.1, DECK + 2.4, DECK + 3, GOLD)
    if open_:
        side_block(s, 27.55, 31.6, 27.1, DECK, SAND)
        side_block(s, 19.9, 20.6, DECK - 0.05, DECK + 3, PALE)
        for z0, z1 in ((20.7, 27.3),):  # the rail across the top of the stairwell's low end
            s.hull([(-z * T + a, y, z) for z in (z0, z1) for a in (0.05, 0.8) for y in (27.1, DECK + 3)], PALE)
    else:
        for x, z in ((0, 21),):
            s.hull([(x + a, y, z + b) for a, b in ((-5, 0), (5, 0), (0, 5), (0, -5)) for y in (DECK, DECK + 0.2)], SAFFRON)
    parapet(s)
    return s


def flight():
    """Eight steps along one side of the hall and the landing at the corner after them. It is set into the wall and hangs free below."""
    s = Shape()
    for k in range(8):
        x, y = -8 + 2 * k, 1.2 * (k + 1)
        block(s, (x, x + 2.02), (y - 2.6, y), (21, 27.7), tone(PALE, 0.03))
        block(s, (x, x + 2.02), (y - 3.4, y - 2.6), (22.2, 26.4), DEEP)
    def corner(x, z):
        return x, z
    a = [(8, 21), (8, 27.7), (27.7 * T, 27.7), (21 * T, 21)]
    b = [turn((x, 0, z), 45)[[0, 2]] for x, z in ((-8, 21), (-8, 27.7))]
    s.hull([(x, y, z) for x, z in [*a, *b] for y in (7.4, 9.6)], SAND)
    for (x0, y0), (x1, y1) in zip([(-8, 1.2), (0, 6)], [(0, 6), (8, 10.4)]):
        s.hull([(x, y + h, z) for x, y in ((x0, y0), (x1, y1)) for h in (-0.4, 2.6) for z in (20.5, 21.1)], CLAY)
        s.hull([(x, y + h, z) for x, y in ((x0, y0), (x1, y1)) for h in (2.6, 3.3) for z in (20.3, 21.3)], GOLD)
    return s


def dome_column():
    """A palm of stone: two of its ribs reach half way to the columns beside it, so eight of them make a ring of arches."""
    s, r = Shape(), 18.5
    lathe(s, (0, 0, 0), [(2.3, 0), (2.3, 1), (1.7, 1.6), (1.35, 3), (1.2, 14.6), (1.9, 16.4), (1.9, 17.2)], lambda i, k: (DEEP, GOLD, PALE, (PALE, HONEY)[k % 2], GOLD, GOLD)[i], 8)
    for side in (-1, 1):
        one = Shape()
        for x, y, x1, y1 in [(a[0], a[1], b[0], b[1]) for a, b in zip(keel(6, 16.8, 24, 3), keel(6, 16.8, 24, 3)[1:])]:
            one.hull([(7.02 - x, y, z) for z in (-0.9, 0.9)] + [(7.02 - x1, y1, z) for z in (-0.9, 0.9)] + [(7.02 - q, 26.9, z) for q in (x, x1) for z in (-0.9, 0.9)], tone(SAND, 0.04))
            one.hull([(7.02 - q, h + d, z) for q, h in ((x, y), (x1, y1)) for d in (-0.5, 0.6) for z in (-1.3, 1.3)], CLAY)
        if side < 0:
            one = moved(one, yaw=180)
        s.add(one, yaw=side * 22.5)
    return s.box((0, 21.8, 0), (2.1, 10.2, 2.1), PALE)


def dome_buttress():
    """Stands at a corner of the hall, higher than the terrace, and holds a mirror up to the sun. z is measured from the dome's middle."""
    s = Shape()
    for x, y, z in (((-2.9, 2.9), (-0.4, 2.4), (32.6, 37.6)), ((-2.5, 2.5), (2.4, 15), (32.4, 37))):
        block(s, x, y, z, DEEP if y[1] < 3 else CLAY, (0.2, -0.5))
    block(s, (-2.7, 2.7), (15, 16.2), (32.3, 37), GOLD)
    block(s, (-2.1, 2.1), (16.2, 28), (32.4, 36.2), CLAY, (0.2, -0.4))
    band(s, 0.9, 4, 10, 12.6, 0.6, (36.4, 37.3), PALE, 3)
    band(s, 0.8, 18, 23, 25.4, 0.5, (35.6, 36.5), PALE, 3)
    block(s, (-2.4, 2.4), (28, 29.4), (31.8, 36.6), GOLD)
    block(s, (-1.5, 1.5), (29.4, 38), (33.2, 36), PALE, (0.4, -0.6))
    for side in (-1, 1):
        sweep(s, [(side * 0.6, 37, 1.6), (side * 3.4, 39.4, 1.4), (side * 5.2, 43, 1.1), (side * 5.4, 47, 0.6)], GOLD, PALE)
        s.verts[-8 * 3:] = [(x, y, z + 35.4) for x, y, z in s.verts[-8 * 3:]]
    away = math.degrees(math.atan2(SUN_Y - MIRROR[1], MIRROR[0]))
    return s.add(moved(dish(3.7), (0, MIRROR[1], MIRROR[0]), 180, -away))


SHELL = [(18.5, 52), (24, 56), (27.4, 63), (28.2, 71), (26.4, 81), (21.8, 91), (15.4, 100), (9, 108), (4, 115), (1, 121)]


def lean(x, y, z):
    a = math.radians(LEAN)
    return SPLIT + x * math.cos(a) + (y - RIM) * math.sin(a), RIM + (y - RIM) * math.cos(a) - x * math.sin(a), z


def dome_shell():
    """Half of the split dome, on the +X side: tiled outside, beaten gold inside, with a horn that curls back over the split."""
    s = Shape()
    cut = np.linspace(-80, 80, 9)

    def at(deg, r, y):
        a = math.radians(deg)
        return lean(math.cos(a) * r, y, math.sin(a) * r)
    for i, ((r0, y0), (r1, y1)) in enumerate(zip(SHELL, SHELL[1:])):
        for k, (a, b) in enumerate(zip(cut, cut[1:])):
            c = tone(GOLD if rng.random() < 0.14 else mix(GILD, GOLD, 0.1 + 0.35 * rng.random()), 0.05)  # the gilding is worn through in places
            m, inner = math.radians((a + b) / 2), [r - (1.4 if r > 3 else 0.4) for r in (r0, r1)]
            quad(s, [at(a, r0, y0), at(b, r0, y0), at(b, r1, y1), at(a, r1, y1)], c, (math.cos(m), 0.05, math.sin(m)))
            quad(s, [at(a, inner[0], y0), at(b, inner[0], y0), at(b, inner[1], y1), at(a, inner[1], y1)], shade(GOLD, 0.95 + 0.06 * (k % 2)), (-math.cos(m), -0.05, -math.sin(m)))
        for d in cut[2:-1:2]:
            s.hull([at(d + e, r + o, y) for r, y in ((r0, y0), (r1, y1)) for e in (-1.4 * 24 / max(r, 9), 1.4 * 24 / max(r, 9)) for o in (-0.2, 0.9)], shade(GOLD, 1.1))
        for d in (-1, 1):  # the broad gold edge along the split
            s.hull([at(d * e, r + o, y) for r, y in ((r0, y0), (r1, y1)) for e in (80, 90) for o in ((-2.2 if r > 4 else -0.5), 1.7)], GOLD if i % 2 else shade(GOLD, 0.88))
    for k, (a, b) in enumerate(zip(np.linspace(-90, 90, 11), np.linspace(-90, 90, 11)[1:])):  # the rim, and stepped points hanging from it
        s.hull([at(d, r, y) for d in (a, b) for r, y in ((16.4, 50.6), (19.8, 50.6), (16.4, 52.4), (20.4, 53))], GOLD)
        m = (a + b) / 2
        for w, y0, y1, c in ((5.4, 50.7, 48.8, GOLD), (3.2, 48.9, 47, shade(GOLD, 0.85))):
            s.hull([at(m + e * w * 1.6, r, y) for e in (-1, 1) for r in (17.4, 18.8) for y in (y0, y1)], c)
    path = [(13.2, 113, 4.4), (18.4, 119, 4.2), (20.6, 126, 3.6), (18.4, 133, 2.6), (13.6, 137.6, 1.6), (8.4, 140, 0.4)]
    sweep(s, path, GOLD, shade(GOLD, 1.2), 0.8)
    return s


def sun():
    """The captive sun: a many-sided ball with a crown of flames."""
    s = Shape()
    rings = [(10 * math.cos(a), 10 * math.sin(a)) for a in np.radians((-88, -58, -28, 0, 28, 58, 88))]
    lathe(s, (0, 0, 0), rings, lambda i, k: shade((LIGHT, WARM)[(i + k) % 2], (0.86, 1, 1.05, 1.05, 1, 0.9)[i]), 10)
    for k in range(10):
        a, far = 2 * math.pi * k / 10, 16 if k % 2 else 13.4
        s.hull([(math.sin(a + e) * 8.6, y, math.cos(a + e) * 8.6) for e, y in ((-0.24, 0), (0.24, 0), (0, 2.6), (0, -2.6))] + [(math.sin(a + 0.3) * far, 1.5 if k % 2 else -1.5, math.cos(a + 0.3) * far)], shade(LIGHT, 0.92 + 0.1 * (k % 2)))
    return s


def dome_light():
    """Beams from the eight mirrors to the sun, and the star windows of the hall."""
    s = Shape()
    for k in range(8):
        one, a = Shape(), math.radians(math.degrees(math.atan2(SUN_Y - MIRROR[1], MIRROR[0])))
        p = np.array((0, MIRROR[1], MIRROR[0])) + np.array((0, math.sin(a), -math.cos(a))) * 1.6
        one.hull([p + (x, 0, 0) for x in (-0.9, 0.9)] + [p + (0, y, 0) for y in (-0.9, 0.9)] + [(0, SUN_Y - 6, 7.4)], LIGHT)
        s.add(one, yaw=45 * k + 22.5)
        if k:
            for z, turned in ((30.95, 0), (26.95, 180)):
                one = gem(3, (LIGHT, shade(LIGHT, 0.82)), 8, 0.55, 0.35)
                s.add(moved(one, (0, 10.4, z), turned), yaw=45 * k)
    return s


def dial():
    """The sundial under the eye of the hall: three steps, a dish, and a needle that the sun above falls on."""
    s = Shape()
    for k, (r, c) in enumerate(((7.6, STONE), (6.2, PALE), (4.8, CLAY))):
        lathe(s, (0, 0, 0), [(r, k * 0.95 - 0.1), (r, k * 0.95 + 0.8), (r - 0.25, k * 0.95 + 0.96)], lambda i, n, c=c: c if i else shade(c, 0.9), 16, step=0.86)
    lathe(s, (0, 0, 0), [(1.6, 2.8), (1.2, 4), (3.4, 5.2), (3.8, 5.8), (3.2, 5.8), (0.1, 5.0)], lambda i, k: (GOLD, GOLD, GOLD, PALE, SAFFRON)[i], 12)
    return s.hull([(x, y, z) for x, y, z in ((-0.3, 5.2, -1.4), (0.3, 5.2, -1.4), (-0.3, 5.2, 1.6), (0.3, 5.2, 1.6), (0, 10.5, -1.6))], GOLD)


# ---------------------------------------------------------------- the half wall
WALL_FOOT, RISE = 27, 4.5  # how deep a wall piece goes, and the most one may stand above the next


def wall(half, post, big):
    """Battered stone with layered blind arches; stepped battlements along the outside of the walk. A stepped pier stands at its left end."""
    s = Shape()
    block(s, (-half, half), (-WALL_FOOT, -7), (-7.6, 7.6), FOOT, (0.5, -0.5))
    block(s, (-half, half), (-7, 1.6), (-6.9, 6.9), shade(FOOT, 1.2), (0.5, -0.5))
    block(s, (-half, half), (1.6, 2.6), (-6.5, 6.5), shade(CLAY, 0.8), (0.3, -0.3))
    block(s, (-half, half), (2.6, 21.6), (-4.9, 5), SAND, (0.5, -0.5))
    for x in ((0,) if big else (-half / 2, half / 2)):
        one, h = Shape(), 7.4 if big else 4.2
        top = 19.4 if big else 17.6
        band(one, h, 2.6, 10.5, top, 1.1, (4.8, 6.3), PALE, 3)
        band(one, h - 1.15, 2.6, 10, top - 1.7, 1.15, (4.8, 5.8), CLAY, 3)
        if big:
            band(one, h - 2.3, 2.6, 9.5, top - 3.4, 1.15, (4.8, 5.4), HONEY, 3)
        fill(one, h - (2.2 if big else 1.1), 2.6, 9.5, top - (3.4 if big else 1.7), (4, 5.05), DEEP, 3)
        one.add(gem(3.2 if big else 2.2), (0, 10, 5.12))
        s.add(one, (x, 0, 0))
        block(s, (x - h * 0.8, x + h * 0.8), (5, 15), (-5.4, -4.4), tone(CLAY), (0.2, 0))  # the town side
        s.add(moved(gem(3.4 if big else 2.6, (DEEP, shade(DEEP, 1.4)), thick=0.12), (x, 10, -5.25), 180))
    for y, tall in ((3, 5.6), (8.8, 5), (14, 4.6)):
        w = (half - 8.8) if big else 1.6
        for x in ((-half + 4.4, half - 1.4) if big else (0,)):
            a = (x - 1.5, x + 1.4) if big else (x - w + 0.6, x + w - 0.6)
            block(s, a, (y, y + tall - 0.25), (4.4, 5.3 + rng.uniform(0, 0.4)), tone((CLAY, HONEY, STONE)[int(rng.integers(3))], 0.07))
    block(s, (-half, half), (21.6, 24.2), (-5.6, 5.9), CLAY, (-0.3, 0.5))
    for k in range(7):  # beam ends of the floor of the walk
        x = -half + 3.4 + (2 * half - 5) * k / 6
        s.beam((x, 22.9, 5), (x, 22.9 + rng.uniform(-0.1, 0.1), 7.2 + rng.uniform(-0.3, 0.4)), 0.95, tone(WOOD, 0.1), 5)
    block(s, (-half, half), (24.2, 25), (-6.2, 6.7), PALE)
    block(s, (-half, half), (25, 26.6), (-6, -5.1), PALE)
    for k in range(3):
        steps(s, -half + 7.2 + k * 8.4, 25, (4.4, 6.4), 7.4, 6.6, (SAND, HONEY, SAND)[k], PALE)
    x = -post  # the pier that hides the joint
    for w, y0, y1, q, c in ((3.4, -WALL_FOOT, 3, 8.8, FOOT), (3, 3, 14, 7.6, CLAY), (2.7, 14, 15, 7.8, PALE), (2.5, 15, 27, 7, CLAY), (3, 27, 28.2, 7.6, PALE), (2.1, 28.2, 32.4, 5.6, CLAY), (1.3, 32.4, 35, 3.6, PALE)):
        block(s, (x - w, x + w), (y0, y1), (-q, q), c, (0.3, -0.3))
    s.hull([(x + a, 38 + b, z) for a, b, z in ((-1.5, 0, 0), (1.5, 0, 0), (0, 0, 1.5), (0, 0, -1.5), (0, 3.4, 0), (0, -3.1, 0))], GOLD)
    for y0, y1 in ((4, 13), (16, 26)):
        for z in (-1, 1):
            q = 7.72 if y0 < 5 else 7.15
            s.hull([(x + a, y, z * b) for a, y in ((-1.1, y0), (1.1, y0), (0, y1)) for b in (6, q)], shade(DEEP, 1.1))
    return s


def crown(half):
    """The wall's mirage: the same battlements upside down, points to points. y = 0 is the tips it hangs over."""
    s = Shape()
    for k in range(3):
        steps(s, -half + 7.2 + k * 8.4, 7.6, (-1, 1), 7.4, 6.6, HAZE, HAZE, -1)
    long = (-half + 3.4, half - 0.6)
    block(s, long, (7.6, 9.2), (-1.3, 1.3), shade(HAZE, 0.9))
    block(s, (long[0] - 0.3, long[1] + 0.3), (9.2, 9.9), (-1.6, 1.6), shade(HAZE, 1.1))
    for k in range(2):
        s.hull([(-half + 7.2 + k * 16.8 + a, 9.8 + b, z) for a, b in ((-1.6, 0), (1.6, 0), (0, 2.6)) for z in (-0.6, 0.6)], HAZE)
    return s


TURRET = 14  # how much of a turret stands above the wall's own height


def turret():
    """A tower of the half wall, tall enough to clear the mirage that runs into its sides. It carries the Sun dome in small: two half
    shells round a little sun."""
    s, up = Shape(), TURRET
    lathe(s, (0, 0, 0), [(11.6, -WALL_FOOT), (10.8, 1.8), (10.9, 2.8), (9.6, 3.2), (9, 28), (8.7, 28 + up), (10.8, 31.4 + up), (10.8, 33 + up), (9.8, 33.2 + up), (0.1, 33.4 + up)],
          lambda i, k: (FOOT, GOLD, GOLD, (SAND, CLAY)[k % 2], (HONEY, STONE)[k % 2], CLAY, PALE, PALE, STONE)[i], 8)
    for k in range(8):
        one = Shape()
        if k % 2 == 0:
            band(one, 2, 5, 17, 22.5, 1, (8.2, 9.9), PALE, 3)
            fill(one, 2.05, 5, 17, 22.5, (7.6, 9.05), DEEP, 3)
            one.add(gem(1.5), (0, 15, 9.1))
        else:
            one.add(gem(2.4, (DEEP, shade(DEEP, 1.4)), thick=0.12), (0, 20, 8.85))
        if k % 2 == 0:
            one.add(gem(2, (DEEP, shade(DEEP, 1.4)), thick=0.12), (0, 35, 8.4))
        steps(one, 0, 33 + up, (8.4, 9.7), 5.6, 4.6, HONEY if k % 2 else SAND, n=2)
        s.add(one, yaw=45 * k)
    for side in (0, 180):
        one, line = Shape(), [(4.8, 38), (6.9, 42), (5.8, 47.4), (2.4, 52), (0.7, 55)]

        def at(d, r, y, side=side):
            return 2 + math.cos(math.radians(d)) * r + (y - 38) * 0.1, y + up, math.sin(math.radians(d)) * r
        for (r0, y0), (r1, y1) in zip(line, line[1:]):
            for k, (a, b) in enumerate(zip((-85, -28, 28), (-28, 28, 85))):
                m = math.radians((a + b) / 2)
                quad(one, [at(a, r0, y0), at(b, r0, y0), at(b, r1, y1), at(a, r1, y1)], tone(SAND, 0.08), (math.cos(m), 0.1, math.sin(m)))
                quad(one, [at(a, r0 - 0.5, y0), at(b, r0 - 0.5, y0), at(b, r1 - 0.5, y1), at(a, r1 - 0.5, y1)], GOLD, (-math.cos(m), -0.1, -math.sin(m)))
            for d in (-1, 1):  # gold edges along the split
                a, b, c, e = ([at(d * q, r + o, y) for r, y in ((r0, y0), (r1, y1))] for q, o in ((78, 0.6), (92, 0.6), (92, -0.6), (78, -0.6)))
                for p, q, out in ((a, b, (0.2, 0, d)), (b, c, (-1, 0, 0)), (c, e, (0, 0, -d))):
                    quad(one, [p[0], q[0], q[1], p[1]], GOLD, out)
        sweep(one, [(5.2, 32.6 + up, 1.6), (7.2, 35 + up, 1.4), (6.6, 38.6 + up, 1.2)], GOLD)
        sweep(one, [(4.4, 54 + up, 1.2), (5, 57.4 + up, 0.8), (4.6, 60.4 + up, 0.3)], GOLD)
        s.add(one, yaw=side)
    return s


# ---------------------------------------------------------------- the great gate
GATE_HALF, GATE_SPRING, GATE_PEAK, GATE_TOP = 21.6, 37, 60, 66


def gate_pier(wide, deep):
    """A stepped tower beside the road, the same from both sides. Its own middle is x = 0."""
    s, w, d = Shape(), wide / 2, deep / 2
    levels = [(0, -20, 3, FOOT), (0.5, 3, 4.6, shade(CLAY, 0.8)), (0.6, 4.6, 24, SAND), (0.3, 24, 26, PALE), (1.4, 26, 46, HONEY), (1.0, 46, 47.8, PALE), (2.2, 47.8, 63, SAND), (1.7, 63, 65, PALE), (3.2, 65, 71, CLAY), (2.8, 71, 72.4, PALE), (4.4, 72.4, 77, HONEY), (5.6, 77, 80.4, PALE)]
    for k, (inset, y0, y1, c) in enumerate(levels):
        z = d - inset * 1.5
        block(s, (-w + inset, w - inset), (y0, y1), (-z, z), c, (0.35, -0.35) if y1 - y0 > 5 else (0, 0))
    for turned in (0, 180):
        one = Shape()
        for half, foot, spring, peak, z in ((4.9, 4.6, 14, 20.6, d - 0.9), (4.2, 27, 36, 42.4, d - 2.1), (3.4, 48.4, 55, 60, d - 3.3)):
            band(one, half, foot, spring, peak, 1.0, (z - 0.3, z + 1.1), PALE)
            band(one, half - 1.1, foot, spring - 0.5, peak - 1.7, 1.1, (z - 0.3, z + 0.6), CLAY)
            fill(one, half - 1.05, foot, spring - 0.5, peak - 1.7, (z - 1.6, z + 0.15), DEEP, 4)
        for k in range(5):  # coursed stones on both sides of the arch
            for side in (-1, 1):
                block(one, sorted((side * (w - 0.5), side * 6.1)), (5.2 + 3.7 * k, 8.6 + 3.7 * k), (d - 2, d - 0.75 + rng.uniform(0, 0.3)), tone((CLAY, HONEY, STONE)[int(rng.integers(3))], 0.06))
        s.add(one, yaw=turned)
    for side in (-1, 1):  # ribs up the faces beside the road, inside the footprint
        for z in (-6, 0, 6):
            block(s, sorted((side * (w - 1.1), side * (w - 0.15))), (6, 23), (z - 1.4, z + 1.4), CLAY)
        for z in (-1, 1):
            steps(s, side * (w - 2.6), 47.7, sorted((z * (d - 5), z * (d - 2.9))), 3.4, 4.6, SAND, PALE)
    s.hull([(a, 84 + b, z) for a, b, z in ((-2.4, 0, 0), (2.4, 0, 0), (0, 0, 2.4), (0, 0, -2.4), (0, 6, 0), (0, -4, 0))], GOLD)
    return s


def gate_arch(edge):
    """Bow over bow across the road."""
    s = Shape()
    over(s, GATE_HALF, GATE_SPRING, GATE_PEAK, GATE_TOP, edge, (-5, 5), SAND, 8)
    band(s, GATE_HALF, GATE_SPRING, GATE_SPRING, GATE_PEAK, 1.7, (-9, 9), PALE, 8, True)
    band(s, GATE_HALF + 1.7, GATE_SPRING, GATE_SPRING, GATE_PEAK + 2.2, 1.5, (-7.4, 7.4), CLAY, 8, True)
    for y0, y1, q, c in ((GATE_TOP, GATE_TOP + 1.6, 7, PALE), (GATE_TOP + 1.6, GATE_TOP + 4, 5.6, CLAY)):
        block(s, (-edge + 0.4, edge - 0.4), (y0, y1), (-q, q), c)
    for k in range(-3, 4):
        if k:
            for z in ((-5.4, -3.6), (3.6, 5.4)):
                steps(s, k * 6.6, GATE_TOP + 4, z, 6, 5, SAND, PALE)
    return s


def gate_rays():
    """What holds the light over the gate: a great ring of worn bronze, broken at the top where the heat went through it, and a small one in the bow."""
    s = Shape()
    for (r, w, z, y, a0, a1, n) in ((11.4, 2.6, 1.6, 0, -158, 146, 26), (4.4, 1.0, 0.7, -14.6, -180, 180, 16)):
        t = np.radians(np.linspace(a0, a1, n + 1))
        for k, (a, b) in enumerate(zip(t, t[1:])):
            a, b = math.pi - a, math.pi - b  # the gap is at the top
            c = tone(GOLD if k % 5 else shade(GOLD, 1.25), 0.07)
            s.hull([(math.sin(q) * e, math.cos(q) * e + y, d * z) for q in (a, b) for e, d in ((r, -0.7), (r, 0.7), (r + w * 0.5, -1), (r + w * 0.5, 1), (r + w, -0.6), (r + w, 0.6))], c)
    for a, long in ((math.radians(24), 5), (math.radians(-36), 3.4)):  # its torn ends
        s.hull([(math.sin(a) * e + math.cos(a) * d, math.cos(a) * e - math.sin(a) * d, z) for e, d, z in ((11.8, 0, 0.9), (13.8, 0, 0.9), (11.8, 0, -0.9), (13.8, 0, -0.9))] + [(math.sin(a * 0.45) * (13.4 + long * 0.3), math.cos(a * 0.45) * (13.4 + long * 0.3), 0)], GOLD)
    return s


def gate_light():
    """The disc inside the rays and the small one of its mirage."""
    s = Shape()
    for z in (0, 180):
        one = Shape()
        for k in range(8):
            t = [math.radians(-90 + 22.5 * (k + e)) for e in (0, 1)]
            one.hull([(math.sin(q) * 8.1, math.cos(q) * 8.1, y) for q in t for y in (0.01, 0.9)] + [(0, 0, 0.01), (0, 0, 1.7)], shade(LIGHT, 1 - 0.12 * (k % 2)))
        s.add(one, yaw=z)
    s.add(moved(drop(2.6, 7), (0, -14.6, 0)))
    return s


def banner():
    """Hangs from y = 0, long and red, with the sun on it."""
    s, w = Shape(), 2.7
    s.beam((-3.3, 0, 0), (3.3, 0, 0), 0.6, GOLD, 6)
    bend = (0, 0.5, 0.1, 0.6, 0.2)
    for k in range(4):
        a, b = -k * 4.6, -(k + 1) * 4.6
        for x0, x1, c in ((-w, w, shade(RED, 1 - 0.05 * k)),):
            s.hull([(x, y, z + d) for x in (x0, x1) for y, z in ((a, bend[k]), (b, bend[k + 1])) for d in (0, 0.25)], c)
    for k in (-1, 0, 1):
        s.hull([(k * 1.8 + x, y, 0.2 + d) for x, y in ((-0.88, -18.4), (0.88, -18.4), (0, -22.4 + abs(k) * 1.2)) for d in (0, 0.25)], shade(RED, 0.8))
    return s.add(gem(2.1, (GOLD, shade(GOLD, 1.2)), 8, 0.45, 0.4), (0, -7, 0.9))


# ---------------------------------------------------------------- the three wells
TWIN = 25  # how high over a well its mirage hangs
HUB = 31  # and how high the star that gathers their water
POOL = 4.3  # the water in a well, over its foot


def bowl(s, up=1):
    """The well's own shape, or with up = -1 the same upside down: two steps, a drum of small deep arches, a lip worn by buckets."""
    rings = [(8.6, 0), (8.6, 1.0), (8.4, 1.15), (7.5, 1.15), (7.5, 2.1), (7.3, 2.25), (6.3, 2.25), (6.1, 4.3), (6.6, 4.7), (6.75, 5.0), (6.6, 5.3), (5.3, 5.3), (5.1, 5.0), (5.0, 2.6)]
    colors = (STONE, PALE, PALE, CLAY, PALE, PALE, CLAY, GOLD, PALE, PALE, PALE, STONE, DEEP)
    pick = lambda i, k: tone(shade((colors if up > 0 else colors[::-1])[i], (1, 0.93)[k % 2]), 0.04)  # noqa: E731
    lathe(s, (0, 0, 0), rings if up > 0 else [(r, -y) for r, y in rings][::-1], pick, 24)
    for k in range(12):
        one, a = Shape(), 30 * k
        w, h0, h1 = 1.0, 2.5, 4.1
        pts = [(-w, h0), (w, h0), (w, h1 - 0.7), (w * 0.6, h1 - 0.2), (0, h1), (-w * 0.6, h1 - 0.2), (-w, h1 - 0.7)]
        one.poly([(x, up * y, 6.22 + 0.02 * (h1 - y)) for x, y in pts], [tuple(range(7))[::up]], DEEP)
        one.hull([(x, up * y, z) for x in (1.2, 1.9) for y, z in ((2.3, 6.2), (2.3, 6.95), (4.2, 6.1), (4.2, 6.6))], PALE)
        s.add(one, yaw=a)
    for k in range(6):  # iron rings that ropes have run through for a thousand years
        a = math.radians(60 * k + 15)
        s.hull([(math.sin(a + e) * r, up * y, math.cos(a + e) * r) for e, r, y in ((-0.06, 6.7, 5.0), (0.06, 6.7, 5.0), (0, 7.15, 4.8), (0, 7.0, 4.2), (0, 6.6, 4.3))], GOLD)
    return s


def well():
    s = Shape()
    lathe(s, (0, 0, 0), [(8.4, -7), (9.4, -1.2), (9.4, 0.02)], lambda i, k: FOOT if i == 0 else STONE, 24)
    return bowl(s)


def twin():
    """y = 0 is the lip of the first well's mirage; it hangs mouth down, and from the cup on its back the water leaps to the star."""
    s = bowl(Shape(), -1)
    s.verts = [(x, y + 5.3, z) for x, y, z in s.verts]
    lathe(s, (0, 0, 0), [(8.4, 5.3), (7.6, 6.2), (5.2, 6.9), (3.0, 7.7), (1.8, 9.0), (1.5, 10.2), (2.6, 11.4), (2.9, 12.0), (2.5, 12.0), (0.1, 11.2)], lambda i, k: tone((GOLD, SAND if k % 2 else HONEY, CLAY, SAND, GOLD, PALE, PALE, GOLD, DEEP)[i], 0.04), 18)
    for k in range(4):  # shackles for the chains
        a = math.radians(90 * k + 45)
        s.hull([(math.sin(a + e) * r, y, math.cos(a + e) * r) for e, r, y in ((-0.16, 7.2, 5.6), (0.16, 7.2, 5.6), (-0.1, 8.6, 6.4), (0.1, 8.6, 6.4), (0, 7.0, 7.2))], GOLD)
    return s


def rising():
    """Water that climbs from the well into its twin against its own weight: a twisted stem, wide where it leaves and where it arrives."""
    s, n, m = Shape(), 14, 26
    pts, faces, colors = [], [], []
    for j in range(m + 1):
        u = j / m
        r = 0.62 + 2.6 * max(0, 1 - u * 5) ** 2 + 2.4 * max(0, u * 5 - 4) ** 2
        for k in range(n):
            a = 2 * math.pi * k / n + 5.2 * u
            q = r * (1 + 0.24 * math.cos(3 * (a - 9.0 * u)))
            pts.append((math.sin(a) * q, POOL - 0.3 + 21.6 * u, math.cos(a) * q))
    for j in range(m):
        for k in range(n):
            faces.append((j * n + k, j * n + (k + 1) % n, j * n + n + (k + 1) % n, j * n + n + k))
            ridge = math.cos(3 * (2 * math.pi * (k + 0.5) / n + 5.2 * j / m - 9.0 * j / m))
            colors.append(water.LIGHT if ridge > 0.55 else water.MID if ridge > -0.3 else water.DEEP)
    return s.poly(pts, faces, colors)


def pool(r, waves=3, high=0.0):
    """A round of water, paler where it is stirred."""
    s, n = Shape(), 32
    radii = [r * q for q in (1, 0.86, 0.66, 0.4)]
    pts = [(math.sin(2 * math.pi * k / n) * q, high * (1 - (q / r) ** 2) + 0.07 * math.sin(waves * 2 * math.pi * k / n + 2.2 * i) * (i > 0), math.cos(2 * math.pi * k / n) * q) for i, q in enumerate(radii) for k in range(n)] + [(0, high, 0)]
    faces = [(i * n + k, i * n + (k + 1) % n, i * n + n + (k + 1) % n, i * n + n + k) for i in range(3) for k in range(n)] + [(3 * n + k, 3 * n + (k + 1) % n, 4 * n) for k in range(n)]
    return s.poly(pts, faces, [mix(c, water.LIGHT, 0.12 * ((k * 7 + i) % 3)) for i, c in enumerate((water.DEEP, water.DEEP, water.MID, water.LIGHT)) for k in range(n)])


def hub():
    """The star that hangs over the middle of the square: two squares of old bronze laid across each other, stone teeth below, held by chains
    from the three wells. It does not move; the water in it does."""
    s = khatam(Shape(), 15.4, -0.9, 2.2, 2.2, (GOLD, shade(GOLD, 0.8)))
    lathe(s, (0, 0, 0), [(8.8, -1.5), (9.6, -1.8), (10.4, -0.9), (10.4, 1.3), (9.6, 1.9), (8.9, 1.5), (8.8, -1.5)], lambda i, k: tone((PALE, STONE, SAND if k % 2 else HONEY, PALE, STONE, DEEP)[i], 0.05), 32)
    for k in range(16):
        a = math.radians(22.5 * k)
        big = k % 2 == 0
        s.hull([(math.sin(a + e) * r, y, math.cos(a + e) * r) for e, r, y in ((-0.1, 9.4, -1.5), (0.1, 9.4, -1.5), (-0.08, 10.3, -1.2), (0.08, 10.3, -1.2), (0, 9.7, -6.2 if big else -3.6))], tone(CLAY if big else STONE, 0.05))
    for k in range(8):
        a = math.radians(45 * k)
        s.hull([(math.sin(a + e) * r, y, math.cos(a + e) * r) for e, r, y in ((-0.09, 14.6, 0.2), (0.09, 14.6, 0.2), (0, 14.6, 2.1), (0, 14.6, -1.8), (0, 20.4, 0.2))], tone(GOLD, 0.06))
        s.beam((math.sin(a) * 10.0, 0.2, math.cos(a) * 10.0), (math.sin(a) * 15.0, 0.2, math.cos(a) * 15.0), 1.1, GOLD, 6)
    return s


def held_water():
    """The water the star holds, bulging under its own weight. It is seen from below."""
    s, n = Shape(), 32
    rows = [(8.95, 0.9), (8.95, -0.6), (8.2, -2.2), (6.4, -3.6), (3.8, -4.6), (0.05, -5.0)]
    pts = [(math.sin(2 * math.pi * k / n) * r, y + 0.16 * math.sin(6 * math.pi * k / n + 1.7 * i) * (0 < i < 5), math.cos(2 * math.pi * k / n) * r) for i, (r, y) in enumerate(rows) for k in range(n)]
    s.poly(pts, [(i * n + k, i * n + n + k, i * n + n + (k + 1) % n, i * n + (k + 1) % n) for i in range(5) for k in range(n)], [mix((water.DEEP, water.DEEP, water.MID, water.MID, water.LIGHT)[i], water.LIGHT, 0.14 * ((k * 5 + i) % 3)) for i in range(5) for k in range(n)])
    return s.add(pool(8.95, 5, 0.3), (0, 0.9, 0))


def moorings(ends):
    """The chains the star hangs by, from the shackles of the three twins. ends: where each leaves its twin, from the star's middle."""
    s = Shape()
    for ex, ey, ez in ends:
        far = math.hypot(ex, ez)
        a = np.array((ex / far * 16.6, 0.4, ez / far * 16.6))
        b = np.array((ex, ey, ez))
        n = 17
        at = [a + (b - a) * u - np.array((0, 3.0 * 4 * u * (1 - u), 0)) for u in np.linspace(0, 1, n + 1)]
        side = np.array((-ez / far, 0, ex / far))
        for k, (p, q) in enumerate(zip(at, at[1:])):
            d = q - p
            p, q = p - d * 0.14, q + d * 0.14
            w = side * 0.62 if k % 2 else np.cross(side, d / np.linalg.norm(d)) * 0.62
            v = np.cross(w, d / np.linalg.norm(d)) * 0.4
            for e in (-1, 1):  # two cheeks to a link, so light comes through
                s.hull([tuple(p + v * f) for f in (-0.5, 0.5)] + [tuple(q + v * f) for f in (-0.5, 0.5)] + [tuple(p + (q - p) * u + w * e + v * f) for u in (0.28, 0.72) for f in (-0.5, 0.5)] + [tuple(p + (q - p) * u + w * e * 0.45) for u in (0.3, 0.7)], tone(FOOT if k % 3 else mix(FOOT, GOLD, 0.4), 0.1))
    return s


def lay(s, corners, top, color, down=0.7):
    """A thin stone whose corners follow the ground."""
    return s.hull([(x, ground(x, z) + h, z) for x, z in corners for h in (top, -down)], color)


def square(P):
    """The star in the paving of the square: a ring of tiles, eight broad rays between them and the open middle."""
    s = Shape()

    def at(a, r):
        return P[0] + math.sin(a) * r, P[1] + math.cos(a) * r
    for r, w, count, pick in ((9, 2, 16, (STONE, CLAY)), (31.4, 2.2, 44, (PALE, STONE, SAND, CLAY))):
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            lay(s, [at(a, r + d) for a in t for d in (-w / 2, w / 2)], 0.16, tone(pick[k % len(pick)], 0.05))
    for k in range(8):
        a, far, wide = math.pi * k / 4, 29.4 if k % 2 == 0 else 25, 5.6 if k % 2 == 0 else 4.4
        cut = np.linspace(11, far, 5)
        for r0, r1 in zip(cut, cut[1:]):
            for side in (-1, 1):
                w0, w1 = (side * math.atan(wide * min(r - 9.5, far - r, 6) / 6 / r) for r in (r0, r1))
                pts = [at(a, r0), at(a, r1)] + ([at(a + w0, r0)] if abs(w0) > 0.004 else []) + ([at(a + w1, r1)] if abs(w1) > 0.004 else [])
                if len(pts) > 2:
                    lay(s, pts, 0.24, tone(((STONE, shade(STONE, 0.88)) if k % 2 == 0 else (CLAY, shade(CLAY, 0.88)))[side > 0], 0.05))
    return s


# ---------------------------------------------------------------- mirrors, sails, fires
PYLON = 58  # the middle of a street pylon's mirror


def pylon():
    s = Shape()
    lathe(s, (0, 0, 0), [(4.4, -9), (4.2, 0.6), (4.3, 1.4), (3.2, 1.6), (3.1, 3.6), (3.3, 4.2), (2.4, 4.4)], lambda i, k: (FOOT, GOLD, STONE, STONE, GOLD, GOLD)[i], 8)
    lathe(s, (0, 0, 0), [(2.3, 4.3), (2.0, 20), (1.7, 20.2), (1.5, 36), (1.25, 36.2), (1.0, 49)], lambda i, k: (((CLAY, SAND), (GOLD, GOLD), (SAND, PALE), (GOLD, GOLD), (PALE, SAND))[i])[k // 2 % 2], 16, step=0.86)
    for y, r in ((12, 2.7), (20, 2.7), (36, 2.2)):
        lathe(s, (0, y, 0), [(r * 0.7, -0.7), (r, -0.3), (r, 0.3), (r * 0.7, 0.7)], GOLD, 6)
    for turned in (0, 180):
        one = sweep(Shape(), [(0.4, 46, 1.7), (4, 48.6, 1.6), (6.6, 53, 1.4), (7.1, 58.4, 1.1), (5.6, 63.6, 0.4)], GOLD, PALE)
        s.add(one, yaw=turned)
    return s


def mast(high=25):
    """Holds one end of a street's sails: it bows back from the road (+Z) and carries a gold crescent across its top."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.7, -10), (1.7, 0.6), (1.3, 1), (1.1, 2.6), (0.6, 3)], lambda i, k: (FOOT, GOLD, TEAL, GOLD)[i], 6)
    path = [(0, 2.6, 0), (0, 9, -0.9), (0, 16, -1.2), (0, 22, -0.6), (0, high, 0.2)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        s.beam(a, b, 1.15 - 0.14 * k, WOOD if k % 2 else shade(WOOD, 1.2), 6)
    arc = [(x, high + 0.4 + 2.6 * (x / 8) ** 2) for x in np.linspace(-8, 8, 7)]
    for (x0, y0), (x1, y1) in zip(arc, arc[1:]):
        s.beam((x0, y0, 0.2), (x1, y1, 0.2), 0.62, GOLD, 5)
    for x in (-8, 8):
        s.hull([(x + a, high + 3 + b, 0.2 + z) for a, b, z in ((-0.6, 0, 0), (0.6, 0, 0), (0, 0, 0.6), (0, 0, -0.6), (0, 2.4, 0), (0, -1, 0))], PALE)
    return s


SPAN = 52


def sail(high=25):
    """Three long cloths across a street, each with its own sag. Runs along Z between two masts SPAN apart; y = 0 is the masts' foot."""
    s, n = Shape(), 9
    for x, w, sag, c in ((-5, 4.2, 4.6, (RED, shade(RED, 0.95))), (0, 4.6, 3.2, (SAND, shade(SAND, 0.95))), (5, 4.2, 5.4, (TEAL, shade(TEAL, 0.95)))):
        lift = high + 0.3 + 2.6 * (x / 8) ** 2
        for k in range(n):
            rows = []
            for e in (k, k + 1):
                u = e / n
                z, pinch = (u - 0.5) * (SPAN - 1), 0.42 + 0.58 * math.sin(math.pi * min(max(u, 0.06), 0.94)) ** 0.5
                y = lift - sag * 4 * u * (1 - u)
                rows.append([(x + a * w / 2 * pinch, y + 0.5 * abs(a), z) for a in (-1, 0, 1)])
            for a in (0, 1):
                pts = [rows[0][a], rows[0][a + 1], rows[1][a + 1], rows[1][a]]
                quad(s, pts, c[k % 2], (0, 1, 0))
                quad(s, pts, shade(c[k % 2], 0.86), (0, -1, 0))
    return s


def camp_deck(tiers=7):
    """A stepped star-round for a caravan's fire. On a slope more of its steps show on the low side."""
    s = Shape()
    rings = [(18.6, -14)]
    for k in range(tiers, -1, -1):
        rings += [(8.6 + 1.4 * k, -1.15 * k - (1.15 if k == tiers else 1.14)), (8.6 + 1.4 * k, -1.15 * k)]
    lathe(s, (0, 0, 0), rings, lambda i, k: FOOT if i == 0 else ((STONE, SAND)[(i // 2) % 2] if i % 2 else shade(PALE, (1, 0.94)[(i // 2) % 2])), 10)
    lathe(s, (0, 0, 0), [(3, -0.1), (3.2, 0.9), (2.4, 1.2), (2.9, 2.3), (2.5, 2.4), (0.1, 1.4)], lambda i, k: (DEEP, STONE, GOLD, PALE, FOOT)[i], 8)
    for k in range(6):  # cushions on low blocks
        a = math.radians(60 * k + 30)
        x, z = math.sin(a) * 6.6, math.cos(a) * 6.6
        s.box((x, 0.5, z), (3.4, 1.1, 2), (WOOD, CLAY, STONE)[k % 3], 60 * k + 30)
        s.box((x, 1.35, z), (3, 0.7, 1.8), (RED, SAFFRON, PALE)[k % 3], 60 * k + 30, top=0.86)
    return s


def camp_tent():
    """An eight-pointed sail over the fire, open in the middle where a small sun holds it up; four masts pull its long points down."""
    s = Shape()
    inner = [(math.sin(math.radians(22.5 * k)) * 3.4, 24.6, math.cos(math.radians(22.5 * k)) * 3.4) for k in range(16)]
    for k in range(8):
        a = math.radians(45 * k)
        far, y = (16.6, 14.4) if k % 2 == 0 else (13.4, 18.4)
        tip = (math.sin(a) * far, y, math.cos(a) * far)
        for side, c in ((-1, RED), (1, shade(RED, 0.88))):
            b = math.radians(45 * k + side * 22.5)
            low = (math.sin(b) * 9.4, 19.6, math.cos(b) * 9.4)
            mid = (math.sin(a) * 9, 20.6 if k % 2 == 0 else 21.4, math.cos(a) * 9)
            p, q = inner[2 * k % 16], inner[(2 * k + side) % 16]
            for tri, dark in (((p, q, low, mid), 1.0), ((mid, low, tip), 0.9)):
                s.hull([(x, h + d, z) for x, h, z in tri for d in (0, 0.2)], shade(c, dark))
        s.beam(tip, (math.sin(a) * (far + 1.4), y - 0.2, math.cos(a) * (far + 1.4)), 0.3, PALE)
        if k % 2 == 0:
            s.beam((math.sin(a) * (far + 0.9), -12, math.cos(a) * (far + 0.9)), (math.sin(a) * (far + 1.7), y + 2, math.cos(a) * (far + 1.7)), 0.8, WOOD, 6)
            s.hull([(math.sin(a) * (far + 1.7) + x, y + 2.6 + b, math.cos(a) * (far + 1.7) + z) for x, b, z in ((-0.7, 0, 0), (0.7, 0, 0), (0, 0, 0.7), (0, 0, -0.7), (0, 2, 0), (0, -1, 0))], GOLD)
    return s.add(hoop(3.5, 0.5, 0, sides=10), (0, 24.7, 0))


def fire():
    s = Shape()
    for k in range(7):
        a, r, y = 2.4 * k, 0.3 + 0.24 * k, 5.6 - 0.45 * k
        x, z = math.sin(a) * r, math.cos(a) * r
        s.hull([(x + b * 0.75, h, z + c * 0.75) for b, h, c in ((-1, 1.4, 0), (1, 1.4, 0), (0, 1.4, 1), (0, 1.4, -1), (0.7, 2.5, 0.3), (-0.6, 2.5, -0.5))] + [(x * 0.5, y + 1.4, z * 0.5)], shade((WARM, LIGHT, 0xA8380C)[k % 3], 1))
    return s


# ---------------------------------------------------------------- the caravan's camp: it travels armed, and it stands like a fort
def spoked(r, wide=0.7, spokes=8):
    """A cart wheel about its middle, its axle along X: iron tyre, felloes, turned hub with a spike."""
    s, n = Shape(), 16
    ring = lambda q, x: [(x, math.cos(2 * math.pi * k / n) * q, math.sin(2 * math.pi * k / n) * q) for k in range(n)]  # noqa: E731
    rows = [ring(r * 0.82, -wide / 2), ring(r, -wide / 2), ring(r, wide / 2), ring(r * 0.82, wide / 2)]
    s.poly([p for row in rows for p in row], [(j * n + k, j * n + (k + 1) % n, (j + 1) % 4 * n + (k + 1) % n, (j + 1) % 4 * n + k) for j in range(4) for k in range(n)], [(tone(WOOD, 0.1), FOOT, tone(WOOD, 0.1), shade(WOOD, 0.8))[j] for j in range(4) for k in range(n)])
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        s.beam((0, math.cos(a) * 0.3, math.sin(a) * 0.3), (0, math.cos(a) * r * 0.86, math.sin(a) * r * 0.86), 0.34, tone(shade(WOOD, 1.25), 0.1), 4)
    for q in (-1, 1):
        s.hull([(q * x, math.cos(a) * w, math.sin(a) * w) for x, w in ((0, 0.62), (wide * 0.8, 0.5), (wide * 1.1, 0.24)) for a in np.arange(6) * math.pi / 3] + [(q * wide * 2.1, 0, 0)], GOLD if q > 0 else FOOT)
    return s


def tarp(s, xs, zs, high, color, foot):
    """A hide drawn over a load and roped down: high(x, z) is the load under it."""
    pts = [(x, high(x, z), z) for z in zs for x in xs]
    m = len(xs)
    s.poly(pts, [(j * m + m + k, j * m + m + k + 1, j * m + k + 1, j * m + k) for j in range(len(zs) - 1) for k in range(m - 1)], [tone(color, 0.05) for _ in range((len(zs) - 1) * (m - 1))])
    for q in (0, m - 1):  # its sides hang down to the boards
        for j in range(len(zs) - 1):
            a, b = pts[j * m + q], pts[j * m + m + q]
            quad(s, [a, b, (b[0], foot, b[2]), (a[0], foot, a[2])], tone(shade(color, 0.86), 0.05), (1 if q else -1, 0.2, 0))
    for j, way in ((0, -1), (len(zs) - 1, 1)):
        quad(s, [pts[j * m + k] for k in range(m)] + [(xs[-1], foot, zs[j]), (xs[0], foot, zs[j])], shade(color, 0.8), (0, 0, way))
    for z in zs[1:-1:2]:
        line = [(xs[0] - 0.1, foot, z), *((x, high(x, z) + 0.1, z) for x in xs), (xs[-1] + 0.1, foot, z)]
        for a, b in zip(line, line[1:]):
            s.beam(a, b, 0.2, homes.HAY, 4)
    return s


def wagon():
    """A freight wagon of the desert road, 17 long, its wheels as tall as a man: plank walls to shoot from behind, shields on them, a load under
    hide. Drawn up side by side they are the camp's wall. Its foot is y = 0."""
    s = Shape()
    for x in (-3.9, 3.9):
        for z in (-5.2, 5.0):
            s.add(moved(spoked(2.6), (x, 2.55, z), yaw=0 if x > 0 else 180))
    for z in (-5.2, 5.0):
        s.beam((-4.4, 2.55, z), (4.4, 2.55, z), 0.7, FOOT, 8)
        block(s, (-2.6, 2.6), (2.4, 3.5), (z - 0.5, z + 0.5), WOOD)
    for x in (-2.0, 2.0):
        s.beam((x, 3.6, -8.6), (x, 3.6, 8.6), 0.8, WOOD, 6)
    for k in range(9):
        block(s, (-3.2, 3.2), (3.9, 4.25), (-8.5 + 1.9 * k, -6.66 + 1.9 * k), tone(shade(WOOD, 1.2), 0.1))
    for q in (-1, 1):
        for r in range(3):  # side planks, leaning out, the top one broken by loopholes
            for k in range(4):
                z0, z1 = -8.5 + 4.27 * k, -8.5 + 4.27 * (k + 1) - 0.08 - (1.0 if r == 2 else 0)
                y0, y1 = 4.3 + 1.15 * r, 5.38 + 1.15 * r
                s.hull([(q * (3.15 + 0.16 * (y - 4.3) + w), y, z) for y in (y0, y1) for z in (z0, z1) for w in (0, 0.26)], tone((WOOD, shade(WOOD, 1.25))[(r + k) % 2], 0.1))
        for z in np.linspace(-8.2, 8.2, 5):  # iron-shod stakes that hold them, sharpened
            s.hull([(q * (3.42 + 0.16 * (y - 4.0) + w), y, z + e) for y in (3.6, 8.0) for w in (0, 0.36) for e in (-0.26, 0.26)] + [(q * 4.5, 9.3, z)], FOOT)
        for z, c in ((-6.1, RED), (-1.9, TEAL), (2.3, BLUE), (6.4, RED)):  # shields hung ready
            one = Shape()
            lathe(one, (0, 0, 0), [(1.45, 0), (1.35, 0.22), (0.5, 0.42), (0.02, 0.75)], lambda i, k, c=c: (GOLD, tone(c, 0.06), GOLD)[i], 11)  # noqa: B023
            s.add(moved(one, (q * 3.95, 5.7, z), pitch=0, roll=-90 * q - 9 * q))
    for z in (-8.6, 8.6):
        block(s, (-3.3, 3.3), (4.2, 6.4), (z - 0.16, z + 0.16), tone(WOOD))
        for x in (-2.4, 0, 2.4):
            block(s, (x - 0.2, x + 0.2), (3.8, 6.8), (z - 0.26, z + 0.26), FOOT)
    bulge = lambda x, z: 6.6 + 3.0 * (1 - (abs(x) / 3.6) ** 2.6) * (0.82 + 0.18 * math.sin(z * 1.05 + 1)) * (1 - 0.35 * max(0, (z - 4) / 4))  # noqa: E731
    tarp(s, np.linspace(-3.3, 3.3, 7), np.linspace(-8.2, 5.6, 8), bulge, mix(homes.HAY, WOOD, 0.35), 6.2)
    for q in (-1, 1):  # the shafts, dropped to the ground, and the chain that joined them to the next
        s.beam((q * 1.3, 3.2, 8.4), (q * 0.9, 0.4, 14.2), 0.5, WOOD, 6)
    s.beam((-1.6, 0.5, 13.6), (1.6, 0.5, 13.6), 0.5, FOOT, 6)
    homes.chain(s, (0, 3.6, 8.7), (0, 0.2, 12.4), 0.7, FOOT)
    for x in (-3.3, 3.3):  # water slung under the bed
        homes.cask(s, (x * 0.35, 1.3, -1.6 + x * 0.3), 0.8, 2.1, WOOD)
    block(s, (-2.8, 2.8), (6.4, 6.8), (6.0, 7.8), shade(WOOD, 1.2))
    for k in range(3):  # spears in a rest behind the seat
        s.beam((-1.6 + 1.6 * k, 6.6, 7.9), (-2.0 + 1.9 * k, 12.6, 7.4), 0.2, WOOD, 5)
        s.hull([(-2.0 + 1.9 * k + a, 12.5 + b, 7.4 + c) for a, b, c in ((-0.26, 0.2, 0), (0.26, 0.2, 0), (0, 0.2, 0.09), (0, 0.2, -0.09), (0, 1.6, 0), (0, -0.2, 0))], homes.STEEL)
    return s


def lance():
    """A sun lance, the caravan's one great weapon: a dish that catches the day and five rings that narrow it to a needle. It points along +Z and is
    chained to the ground, for it kicks. y = 0 is the ground."""
    s = Shape()
    aim = math.radians(17)
    along, up = np.array((0, math.sin(aim), math.cos(aim))), np.array((0, math.cos(aim), -math.sin(aim)))
    mid = np.array((0, 7.4, 0))
    at = lambda x, y, z: tuple(mid + np.array((x, 0, 0)) + up * y + along * z)  # noqa: E731
    for x in (-3.8, 3.8):
        s.add(moved(spoked(3.5, 0.9, 10), (x, 3.45, 0), yaw=0 if x > 0 else 180))
        s.hull([(x * 0.72 + a, y, z) for a in (-0.4, 0.4) for y, z in ((2.6, -2.4), (2.6, 2.4), (7.0, -0.9), (7.0, 0.9), (8.2, 0))], tone(WOOD))
        for y0 in (3.2, 5.2):
            block(s, (x * 0.72 - 0.5, x * 0.72 + 0.5), (y0, y0 + 0.5), (-2.3 + (y0 - 2.6) * 0.33, 2.3 - (y0 - 2.6) * 0.33), FOOT)
        s.beam((x * 0.7, 3.4, -0.6), (x * 0.45, 0.5, -10.6), 0.95, WOOD, 6)  # the trail
        s.hull([(x * 0.45 + a, y, -10.6 + z) for a, y, z in ((-0.6, 0.9, 0), (0.6, 0.9, 0), (-0.5, -1.6, -0.7), (0.5, -1.6, -0.7), (0, 0.2, -1.5))], FOOT)
    s.beam((-4.6, 3.45, 0), (4.6, 3.45, 0), 0.9, FOOT, 8)
    s.beam((-2.0, 1.6, -7.0), (2.0, 1.6, -7.0), 0.6, WOOD, 6)
    s.beam((-3.3, 7.4, 0), (3.3, 7.4, 0), 0.8, GOLD, 8)
    for a in np.arange(4) * math.pi / 2 + math.pi / 4:  # four long rails, and what they hold
        s.beam(at(math.sin(a) * 2.9, math.cos(a) * 2.9, -4.2), at(math.sin(a) * 0.95, math.cos(a) * 0.95, 12.6), 0.42, FOOT, 5)
    for z, r, w in ((-3.4, 2.9, 0.9), (0, 2.4, 1.2), (4.0, 2.0, 0.8), (8.0, 1.5, 0.8), (12.2, 1.1, 1.3)):
        n = 16
        pts = [at(math.sin(2 * math.pi * k / n) * q, math.cos(2 * math.pi * k / n) * q, z + d) for q, d in ((r, -w / 2), (r + 0.5, -w / 2 + 0.12), (r + 0.5, w / 2 - 0.12), (r, w / 2)) for k in range(n)]
        s.poly(pts, [(j * n + k, j * n + (k + 1) % n, (j + 1) % 4 * n + (k + 1) % n, (j + 1) % 4 * n + k)[::-1] for j in range(4) for k in range(n)], [tone(GOLD if j else shade(GOLD, 0.8), 0.07) for j in range(4) for _ in range(n)])
        for k in range(8):
            a = math.pi * k / 4
            s.hull([at(math.sin(a + e) * q, math.cos(a + e) * q, z + d) for e, q, d in ((-0.1, r + 0.4, 0), (0.1, r + 0.4, 0), (0, r + 0.4, 0.3), (0, r + 0.4, -0.3), (0, r + 1.0, 0))], FOOT)
    for k in range(3):  # claws round the muzzle
        a = 2 * math.pi * k / 3
        s.hull([at(math.sin(a + e) * q, math.cos(a + e) * q, z) for e, q, z in ((-0.35, 1.5, 12.0), (0.35, 1.5, 12.0), (0, 1.9, 12.6), (-0.2, 1.7, 14.0), (0.2, 1.7, 14.0), (0, 0.7, 16.2))], shade(GOLD, 0.7))
    big = dish(5.4)
    s.add(moved(big, at(0, 0, -6.6), pitch=-math.degrees(aim)))
    for x in (-1, 1):  # chained to stakes at four corners
        for z in (-6.0, 5.4):
            homes.chain(s, (x * 3.2, 3.4, z * 0.35), (x * 7.0, 0.1, z), 0.62, FOOT)
            s.hull([(x * 7.0 + a, y, z + b) for a, b, y in ((-0.4, 0, 0.3), (0.4, 0, 0.3), (0, 0.4, 0.3), (0, -0.4, 0.3), (0, 0, -3), (x * 0.3, 0, 1.5))], FOOT)
    return s


def windbreak():
    """Hide on leaning poles against sand and arrows, 14 long, its foot buried. The camp is on +Z, the desert on -Z."""
    s = Shape()
    xs = np.linspace(-7, 7, 6)
    top = lambda x, k: 7.2 + (0.7 if k % 2 else -0.2)  # noqa: E731
    for k, x in enumerate(xs):
        s.beam((x, -5, 1.1), (x + 0.25 * (-1) ** k, top(x, k) + 1.5, -1.3), 0.5, tone(WOOD, 0.12), 6)
        s.hull([(x + 0.25 * (-1) ** k + a, top(x, k) + 1.4 + b, -1.3 + c) for a, b, c in ((-0.3, 0, 0), (0.3, 0, 0), (0, 0, 0.3), (0, 0, -0.3), (0, 1.5, -0.4))], FOOT)
        s.beam((x, top(x, k) - 0.4, -1.0), (x * 1.04, -0.4, -6.2), 0.16, homes.HAY, 4)
        s.beam((x * 1.04, 0.9, -6.5), (x * 1.04, -1.4, -5.9), 0.36, WOOD, 5)
        s.beam((x - 0.6, top(x, k) - 0.5, -0.95), (x + 0.6, top(x, k) - 0.2, -0.95), 0.4, homes.HAY, 5)  # lashing
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        c = (homes.CRIMSON, mix(homes.HAY, WOOD, 0.3), homes.CRIMSON, homes.BLUE, homes.CRIMSON)[k]
        us, vs = np.linspace(a, b, 4), np.linspace(0, 1, 4)
        grid = [[(u, -0.6 + (top(u, k + (i == 3)) - 0.2 + 0.6 - 0.5 * math.sin(math.pi * i / 3)) * v, 1.0 - 2.2 * v + 0.55 * math.sin(math.pi * i / 3) * math.sin(math.pi * v)) for i, u in enumerate(us)] for v in vs]
        homes.swept(s, grid[::-1], (c, shade(c, 0.94)), 0.1)
        if k in (1, 3):  # patched
            m = (a + b) / 2
            s.hull([(m + u, 3.4 + v, 0.72 - 0.3 * v + w) for u in (-0.7, 0.7) for v in (-0.7, 0.7) for w in (0, 0.14)], shade(c, 0.7))
    s.hull([(x, y, z) for x in (-7.4, 7.4) for y, z in ((-4, 0.6), (-4, -2.4), (0.9, 0.5), (-0.2, -2.2), (1.0, -0.2))], homes.HONEY)  # sand banked on its foot
    return s


def freight():
    """A stack waiting for its wagon: cases, bales, casks, roped under a net, higher than a player and good to fight round. 9 by 6."""
    s = Shape()
    block(s, (-4.6, 4.6), (-4, 0.25), (-3.0, 3.0), FOOT)
    for k in range(6):
        block(s, (-4.7 + 1.58 * k, -3.3 + 1.58 * k), (0.25, 0.5), (-3.1, 3.1), tone(WOOD, 0.12))
    for x, y, z, w, h, c, a in ((-3.0, 0.5, -1.0, 3.0, 2.5, homes.TIMBER, 3), (0.2, 0.5, -1.3, 2.9, 2.5, WOOD, -4), (3.1, 0.5, -1.2, 2.6, 2.1, homes.TIMBER, 5), (-1.6, 3.1, -1.2, 2.8, 2.2, WOOD, 8), (1.4, 3.1, -1.3, 2.5, 2.0, homes.TIMBER, -7), (-0.2, 5.4, -1.2, 2.3, 1.7, homes.TIMBER, 14), (3.0, 0.5, 1.6, 2.2, 1.8, WOOD, -10)):
        homes.box(s, x, y, z, w, h, w * 0.9, tone(c, 0.06), a)
    for x, y, z, c, a in ((-3.0, 0.5, 1.7, homes.CRIMSON, 0), (-3.0, 1.9, 1.5, homes.BLUE, 4), (-3.2, 3.1, -1.0, homes.CRIMSON, 80), (3.2, 2.7, -1.0, homes.HAY, 86)):
        homes.bale(s, x, y, z, 2.8, 1.45, 1.8, c, a)
    homes.cask(s, (0.2, 0.5, 1.7), 1.0, 2.8, WOOD)
    for a, b in (((-4.4, 0.5, 1.0), (-3.2, 4.7, -0.8)), ((4.4, 0.5, 0.6), (1.4, 5.3, 0.1)), ((-3.2, 4.7, -0.8), (-0.2, 7.2, -0.2)), ((-0.2, 7.2, -0.2), (1.4, 5.3, 0.1)), ((-0.2, 7.2, -0.2), (0.2, 3.1, 0.3)), ((0.2, 3.1, 0.3), (0.2, 0.5, 0.5))):
        s.beam(a, b, 0.2, homes.HAY, 5)
    for k in range(4):  # spare tent poles leaning on it
        s.beam((4.4 - 0.2 * k, 0.4, 2.6), (4.4 - 0.3 * k, 6.6 + 0.3 * k, -2.4), 0.2, tone(WOOD, 0.14), 5)
    return s


def stakes():
    """A trunk run through with sharpened poles, 10 long: nothing rides into this camp. Bound in iron, sunk a little."""
    s = Shape()
    s.beam((-5, 1.9, 0), (5, 1.9, 0), 0.95, tone(WOOD), 8)
    for x in (-4.7, 4.7):
        block(s, (x - 0.25, x + 0.25), (1.3, 2.5), (-0.6, 0.6), FOOT)
    for k in range(9):
        x, q = -4.0 + k, 1 if k % 2 else -1
        a, b = np.array((x, -0.8, -q * 2.6)), np.array((x + 0.3 * q, 4.9, q * 2.9))
        s.beam(tuple(a), tuple(b), 0.42, tone(shade(WOOD, 1.15), 0.12), 6)
        d = (b - a) / np.linalg.norm(b - a)
        s.hull([tuple(b + v) for v in ((-0.24, 0, 0), (0.24, 0, 0), (0, 0.2, -0.2 * q), (0, -0.2, 0.2 * q))] + [tuple(b + d * 1.5)], FOOT)
        s.beam((x - 0.35, 2.35, 0.3), (x + 0.35, 1.5, -0.3), 0.2, homes.HAY, 4)
    return s


def rope(s, a, b, sag=0.08, thick=0.24, n=8, color=None):
    a, b = np.array(a, float), np.array(b, float)
    low = np.linalg.norm(b - a) * sag
    line = [a + (b - a) * u - np.array((0, 4 * low * u * (1 - u), 0)) for u in np.linspace(0, 1, n + 1)]
    for p, q in zip(line, line[1:]):
        s.beam(tuple(p), tuple(q), thick, color or homes.HAY, 3)
    return line


def shade_cloth(s, a, b, wide, color, sag=1.6, n=5, bars=True):
    """A long cloth hung level across a way from a to b, sagging, on a pole at either end."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    side = np.array((d[2], 0, -d[0])) / math.hypot(d[0], d[2]) * wide / 2
    us = np.linspace(0, 1, n + 1)
    grid = [[tuple(a + d * u + side * v - np.array((0, 4 * sag * u * (1 - u) * (1 - 0.25 * v * v), 0))) for v in (-1, -0.33, 0.33, 1)] for u in us]
    for r0, r1 in zip(grid, grid[1:]):
        t = tone(color, 0.05)
        for k in range(3):
            pts = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            quad(s, pts, t, (0, 1, 0))
            quad(s, [(x, y - 0.12, z) for x, y, z in pts], shade(t, 0.8), (0, -1, 0))
        for k in (0, 3):  # its hem, thick enough to see
            p, q = r0[k], r1[k]
            s.beam(p, q, 0.22, shade(color, 0.7), 3)
    if bars:
        for p in (a, b):
            s.beam(tuple(p - side * 1.12), tuple(p + side * 1.12), 0.42, WOOD, 6)
    return s


def camp(kit, city, camps):
    """Closes the camp's back: between two tents a wagon, a stack of freight or a wall of hide, stakes outside, ropes over all of it."""
    lots_ = [h for h in city.plan["lots"] if np.hypot(*(np.array(h["at"]) - city.P)) > homes.OLD_QUARTER]
    corner = lambda h, x, z: np.array(homes.spot(h, x, z))  # noqa: E731
    count = {}

    def clear(p, r):
        """Off the roads, the paving and every plot."""
        if city.street(p) < r + 0.5 or paving(*p) > -r - 0.5 or any(np.hypot(*(p - q)) < d + r for q, d in city.used):
            return False
        for h in city.plan["lots"]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            if abs(x) < h["wide"] / 2 + r and abs(z) < h["deep"] / 2 + r or (0 < z - h["deep"] / 2 < (26 if h["kind"] == "shop" else 12) and abs(x) < h["wide"] / 2 + r):
                return False
        return all(np.hypot(p[0] - w["at"][0], p[1] - w["at"][1]) > 16 + r for w in city.plan["walls"])

    def level(p, yaw, half, deep):
        g = [ground(*(p + turn((x, 0, z), yaw)[[0, 2]])) for x in np.linspace(-half, half, 5) for z in (-deep, 0, deep)]
        return min(g), max(g)

    def stand(mesh, p, yaw, half, deep, most, r=None, up=0.5):
        """Put it there if the land lets it; long pieces take several circles of room."""
        spots = [p + turn((x, 0, 0), yaw)[[0, 2]] for x in np.linspace(-half + deep, half - deep, max(1, round(half / deep)))]
        if not all(clear(q, deep if r is None else r) for q in spots):
            return False
        low, high = level(p, yaw, half, deep)
        if high - low > most:
            return False
        put_y = low + (high - low) * up
        kit.place(mesh, p[0], p[1], yaw, y=put_y)
        for q in spots:
            city.take(q, deep)
        count[mesh] = count.get(mesh, 0) + 1
        return True

    def search(mesh, p, yaw, half, deep, most, reach, turns=(0,), up=0.5):
        for far in np.arange(0, reach, 2.0):
            for a in np.arange(0, 2 * math.pi, max(0.35, 2.4 / max(far, 2.4))):
                for q in turns:
                    if stand(mesh, np.array(p) + (math.sin(a) * far, math.cos(a) * far), yaw + q, half, deep, most, None, up):
                        return True
                if far == 0:
                    break
        return False
    middles = [np.array(c) for c in camps]
    for n, c in enumerate(middles):  # the lance looks out over the desert, away from the town
        if n in (1, 3):
            out = (c - city.P) / np.hypot(*(c - city.P))
            yaw = math.degrees(math.atan2(*out))
            search("SW_LANCE", c + out * 44, yaw, 7.5, 7.0, 3.6, 60, (0, 20, -20), 0.45)
    pairs = []
    for i, a in enumerate(lots_):
        for b in lots_:
            if a is not b and abs(math.remainder(a["yaw"] - b["yaw"], 360)) < 75:
                p, q = corner(a, a["wide"] / 2, -a["deep"] / 2 + 2), corner(b, -b["wide"] / 2, -b["deep"] / 2 + 2)
                if np.hypot(*(p - q)) < 62 and np.hypot(*(corner(a, a["wide"] / 2, 0) - corner(b, -b["wide"] / 2, 0))) < 27:
                    pairs.append((p, q))
    for n, (p, q) in enumerate(pairs):
        long = np.hypot(*(q - p))
        m, d = (p + q) / 2, (q - p) / long
        c = min(middles, key=lambda c: np.hypot(*(c - m)))
        out = (m - c) / np.hypot(*(m - c))
        yaw = math.degrees(math.atan2(-out[0], -out[1]))  # +Z looks into the camp
        if long > 24:
            if count.get("SW_WAGON", 0) < 5:
                search("SW_WAGON", m + out * 2, yaw + 90 * (-1) ** n, 8.6, 4.4, 3.4, 16, (0, 15, -15), 0.4)
            search("SW_FREIGHT", m - out * 7, yaw + 12, 4.6, 3.1, 3.4, 14, (0, 90))
            search("SW_STAKES", m + out * 13 + d * 7, yaw, 5.2, 2.8, 4.0, 14, (0, 25, -25))
        for side in (-0.3, 0.3) if long > 34 else (0,):
            search("SW_WINDBREAK", m + d * long * side + out * 3, yaw, 7.2, 2.0, 5.0, 10, (0, 20, -20), 0.3)
    for n, h in enumerate(lots_):
        if h["kind"] in ("craft", "store") and n % 2 and count.get("SW_FREIGHT", 0) < 8:
            search("SW_FREIGHT", corner(h, h["wide"] / 2 + 5, 0), h["yaw"], 4.6, 3.1, 3.4, 16, (0, 90))
        elif count.get("SW_STAKES", 0) < 9:
            back = corner(h, 0, -h["deep"] / 2 - 7)
            search("SW_STAKES", back, h["yaw"], 5.2, 2.8, 4.0, 10, (0, 30, -30))
    print("CAMP PIECES", count, flush=True)


def camp_ropes(kit, city):
    """What holds the camp together: ropes from mast to mast, and long cloths from each tent's porch to the sail over the fire, so that the
    court between them lies in shade. The tents are the houses set's: they stand where it last put them."""
    path = ROOT / "assets/export/world/props/city_saffron_wells_houses/placements.json"
    if not path.exists():
        return
    masts, porches = [], []
    for p in json.loads(path.read_text(encoding="utf-8"))["placements"]:
        at = lambda x, y, z, p=p: np.array(p["at"]) + turn((x * p["scale"], y * p["scale"], z * p["scale"]), p["yaw"])  # noqa: E731
        if p["mesh"].startswith("SH_TENT_"):
            masts.append((at(0, 22.8, 0), len(porches)))
            porches.append((at(0, 13.9, 10.6), p["yaw"]))
        elif p["mesh"].startswith("SH_HALL_"):
            masts += [(at(-8, 22.6, -2), len(porches)), (at(8, 22.6, -2), len(porches))]
            porches.append((at(0, 15.0, 12.6), p["yaw"]))
    decks = [(np.array(p["at"]), p["yaw"], p["scale"]) for p in kit.placements if p["mesh"] == "SW_CAMP_DECK"]
    s, done = Shape(), set()
    O = np.array((masts[0][0][0], 0, masts[0][0][2]))
    for i, (a, u) in enumerate(masts):
        near = sorted((float(np.linalg.norm(a - b)), j) for j, (b, v) in enumerate(masts) if v != u)
        for far, j in near[:2]:
            if far < 66 and (min(i, j), max(i, j)) not in done:
                done.add((min(i, j), max(i, j)))
                rope(s, a - O, masts[j][0] - O, 0.06, 0.34)
    kit.mesh("SW_CAMP_ROPES", s, solid=False)
    kit.place("SW_CAMP_ROPES", O[0], O[2], 0, y=0)
    s = Shape()
    for n, (p, yaw) in enumerate(porches):
        deck, turned, k = min(decks, key=lambda d: np.hypot(*(d[0] - p)[[0, 2]]))
        way = (p - deck) * (1, 0, 1)
        far = np.linalg.norm(way)
        if not 20 < far < 48:
            continue
        tip = deck + way / far * 14.2 * k + (0, 17.4 * k, 0)
        low = min(tip[1], p[1]) - 1.5 - max(ground(*(tip + (p - tip) * u)[[0, 2]]) for u in np.linspace(0, 1, 7))
        if low < 8.5 or abs(tip[1] - p[1]) > 14:
            print("NO SHADE over", np.round(p), round(float(low), 1), round(float(tip[1] - p[1]), 1))
            continue
        shade_cloth(s, tip - O, p - O, 6.4, (homes.CRIMSON, homes.SAFFRON, homes.BLUE)[n % 3], 1.5)
    kit.mesh("SW_CAMP_SHADE", s, solid=False)
    kit.place("SW_CAMP_SHADE", O[0], O[2], 0, y=0)


def lanes(kit, city):
    """The lane between the two rings of houses, kept in shade: cloths from the fronts of one ring to the backs of the other."""
    path = ROOT / "assets/export/world/props/city_saffron_wells_houses/placements.json"
    if not path.exists():
        return
    floors = [p["at"] for p in json.loads(path.read_text(encoding="utf-8"))["placements"] if p["mesh"] == "SH_FOOT"]
    rows = [h for h in city.plan["lots"] if h["kind"] == "home" and np.hypot(*(np.array(h["at"]) - city.P)) < homes.OLD_QUARTER]
    for h in rows:
        near = [f[1] for f in floors if math.hypot(f[0] - h["at"][0], f[2] - h["at"][1]) < 8]
        h["floor"] = near[0] if near else h["high"]
    s, m, O = Shape(), 0, np.array((city.P[0], 0, city.P[1]))
    for h in rows:
        k = h["wide"] / 28
        for x in (-7.5, 0.5, 8.0):
            a = homes.spot(h, x * k, h["deep"] / 2 - 4.6 * k)
            best = None
            for o in rows:
                if o is h:
                    continue
                q = o["wide"] / 28
                for u in (-7.5, 0, 7.5):
                    b = homes.spot(o, u * q, -o["deep"] / 2 + 0.9 * q)
                    far = math.hypot(a[0] - b[0], a[1] - b[1])
                    look = turn((0, 0, 1), h["yaw"])
                    if 9 < far < 30 and ((b[0] - a[0]) * look[0] + (b[1] - a[1]) * look[2]) / far > 0.93 and (best is None or far < best[0]):
                        best = (far, b, o["floor"] + 9.6 * q, o)
            if best is None:
                continue
            y0, y1 = h["floor"] + 9.9 * k, best[2]
            A, B = np.array((a[0], y0, a[1])), np.array((best[1][0], y1, best[1][1]))
            low = min((A + (B - A) * u)[1] - 6.0 * u * (1 - u) - ground(*(A + (B - A) * u)[[0, 2]]) for u in np.linspace(0.05, 0.95, 9))
            if low < 7.6 or abs(y0 - y1) > 9:
                continue
            shade_cloth(s, A - O, B - O, 4.6, (homes.HAY, homes.CRIMSON, homes.HAY, homes.BLUE, homes.SAFFRON)[m % 5], 1.5)
            m += 1
    print("LANE CLOTHS", m, flush=True)
    if m:
        kit.mesh("SW_LANE_SHADE", s, solid=False)
        kit.place("SW_LANE_SHADE", O[0], O[2], 0, y=0)


# ---------------------------------------------------------------- street furniture
def lamp():
    """A post a little out of true, with an arm braced in bronze that the light hangs from."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.7, -3), (1.7, 0.5), (1.3, 0.7), (1.3, 1.6), (0.9, 1.8), (0.7, 3.4)], lambda i, k: (FOOT, STONE, CLAY, STONE, CLAY)[i], 6)
    s.beam((0, 3.2, 0), (0.15, 17, -0.3), 0.8, WOOD, 6).box((0.05, 7, -0.1), (1.0, 0.6, 1.0), GOLD, 45)
    s.beam((0.12, 15.7, -1.2), (0.12, 15.9, 3.1), 0.55, WOOD, 5)
    s.beam((0.1, 12.6, -0.2), (0.12, 15.6, 1.9), 0.35, GOLD, 5)
    return s.beam((0.12, 15.8, 2.6), (0.12, 14.6, 2.6), 0.2, GOLD, 4)


def bench():
    """Faces +Z. A tiled back with stepped ends."""
    s = Shape()
    block(s, (-4.6, 4.6), (-3.5, 1.5), (-1, 1), CLAY)
    block(s, (-5, 5), (1.5, 2.2), (-1.4, 1.5), PALE)
    block(s, (-4.4, 4.4), (2.2, 5), (-1.6, -0.9), CLAY, (-0.3, -0.3))
    block(s, (-4.6, 4.6), (5, 5.5), (-2.1, -1.1), GOLD)
    for x in (-5.2, 5.2):
        block(s, (x - 0.7, x + 0.7), (-3.5, 3.4), (-1.7, 1.7), SAND)
        block(s, (x - 0.5, x + 0.5), (3.4, 4.3), (-1.5, 1.2), GOLD)
    for x in (-2.8, 0, 2.8):
        s.hull([(x + a, 3.6 + b, z) for a, b in ((-0.9, 0), (0.9, 0), (0, 0.9), (0, -0.9)) for z in (-1.1, -0.85 - 0.12)], SAFFRON)
    return s


def palm():
    s = Shape()
    lathe(s, (0, 0, 0), [(4.2, -4), (4.2, 0.5), (4.5, 0.8), (4.1, 1), (4.4, 2.8), (4.8, 3), (4.8, 3.6), (3.8, 3.6), (3.6, 3.1), (0.1, 3.3)], lambda i, k: (FOOT, GOLD, GOLD, (CLAY, HONEY)[k // 2 % 2], PALE, PALE, PALE, DEEP, 0x7A5A3A)[i], 8)
    path = [(0, 3, 0), (0.7, 6.4, 0.2), (1.0, 9.8, 0.2), (0.9, 13.2, 0), (0.4, 16.6, -0.1)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        s.beam(a, b, 1.5 - 0.14 * k, shade(WOOD, 1.5 if k % 2 else 1.25), 6)
    for k in range(0, 5, 2):
        s.rock((0.4 + math.sin(k * 1.26) * 0.9, 16 + 0.2 * (k % 2), math.cos(k * 1.26) * 0.9), (1.1, 1.3, 1.1), SAFFRON if k % 2 else EMBER, k, 8)
    return s


def leaves():
    """The palm's crown; y = 0 is the top of its trunk."""
    s = Shape()
    for k in range(11):
        one, far, up = Shape(), 8.4 - 0.8 * (k % 3), 1.0 + 1.1 * (k % 3)
        line = [(0.2, 0.2, 0.3), (far * 0.36, up + 0.9, 1.5), (far * 0.72, up - 0.2, 1.25), (far, up - 3.4, 0.15)]
        for (r0, y0, w0), (r1, y1, w1) in zip(line, line[1:]):
            for side in (-1, 1):  # two halves, folded down from the rib, each seen from both sides
                pts = [(0, y0, r0), (side * w0, y0 - 0.55 * w0, r0 + 0.1), (side * w1, y1 - 0.55 * w1, r1 + 0.1), (0, y1, r1)]
                c = shade((0x6E8F3E, 0x86A548, 0x557A3C)[k % 3], 1.08 if side > 0 else 0.9)
                quad(one, pts, c, (side * 0.5, 1, 0.3 if y1 < y0 else -0.3))
                quad(one, pts, shade(c, 0.8), (-side * 0.5, -1, -0.3 if y1 < y0 else 0.3))
        s.add(one, yaw=360 / 11 * k + 8 * (k % 2))
    return s


# ---------------------------------------------------------------- where things may stand
class City:
    """The plan of the town and what is already taken in it."""

    def __init__(self):
        folder = ROOT / "assets/source/world/continent"
        self.plan = json.loads((folder / "saffron_wells.json").read_text(encoding="utf-8"))
        self.P = np.array(self.plan["centre"][0], float)
        self.lines = []
        for r in json.loads((folder / "places.json").read_text(encoding="utf-8"))["roads"].values():
            p = np.array([(q[0] * 16, -q[1] * 16) for q in r["points"]])
            if np.hypot(*(p - self.P).T).min() < 500:
                self.lines.append((p, r["width"] / 2))
        self.streets = []  # the town's own, which run on through the camp
        for town in json.loads((folder / "towns.json").read_text(encoding="utf-8")):
            if town["name"] == "Saffron Wells":
                self.streets = [(np.array(q["points"], float).reshape(-1, 2), q["half"]) for q in town["streets"]]
        self.used = []
        for kind in ("walls", "gates"):  # face away from what they guard
            for w in self.plan[kind]:
                a = math.radians(w["yaw"])
                if (np.array(w["at"]) - self.P) @ (math.sin(a), math.cos(a)) < 0:
                    w["yaw"] = (w["yaw"] + 360) % 360 - 180

    def street(self, p):
        """Distance past the edge of the nearest road or street of the town."""
        return self.road(p, [*self.lines, *self.streets])

    def road(self, p, lines=None):
        """Distance past the nearest road's edge."""
        best = 1e9
        for line, half in lines or self.lines:
            a, b = line[:-1], line[1:]
            d = b - a
            t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-6), 0, 1)
            best = min(best, np.hypot(*(p - a - t[:, None] * d).T).min() - half)
        return best

    def free(self, p, r, level=2.6, road=1.2):
        """Room round p for something this wide, off every road, plot, wall and doorway, on fairly level ground."""
        p = np.array(p, float)
        if self.street(p) < r + road or (r >= 3 and self.road(p) > BESIDE and paving(*p) > -min(r, 14)) or any(np.hypot(*(p - q)) < d + r + 1.5 for q, d in self.used):
            return False
        for h in [*self.plan["lots"], *(dict(m, kind="landmark") for m in self.plan["landmark"])]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            half, front = h["wide"] / 2, z - h["deep"] / 2
            if abs(x) < half + r + 4 and abs(z) < h["deep"] / 2 + r + 4:
                return False
            if 0 < front < (26 if h["kind"] == "shop" else 14) + r and abs(x) < half + r:
                return False
            if h["kind"] == "landmark" and 0 < front < 40 and abs(x) < 16 + r:
                return False
        blocks = [(w["at"], 15) for w in self.plan["walls"]]
        for g in self.plan["gates"]:
            a = math.radians(g["yaw"])
            blocks += [((g["at"][0] + math.cos(a) * d, g["at"][1] - math.sin(a) * d), 17) for d in (-30, 30)]
        if any(np.hypot(p[0] - q[0], p[1] - q[1]) < d + r for q, d in blocks):
            return False
        around = [ground(p[0] + math.sin(a) * (r + 1), p[1] + math.cos(a) * (r + 1)) for a in np.radians((0, 90, 180, 270))]
        return max(around) - min(around) < level + 0.25 * r

    def take(self, p, r):
        self.used.append((np.array(p, float), r))

    def near(self, p, r, reach, **k):
        """The free spot closest to p."""
        for far in np.arange(0, reach, 3.0):
            for a in np.arange(0, 2 * math.pi, max(0.2, 3 / max(far, 3))):
                q = np.array(p) + (math.sin(a) * far, math.cos(a) * far)
                if self.free(q, r, **k):
                    return q
        return None

    def unhidden(self, c, r, yaw):
        """How far the four masts of a camp's sail, turned this way, stay from the ground before the nearest counter."""
        gap = 99.0
        for h in self.plan["lots"]:
            if h["kind"] == "shop":
                for a in np.radians(yaw + np.arange(0, 360, 90)):
                    x, _, z = turn((c[0] + math.sin(a) * r - h["at"][0], 0, c[1] + math.cos(a) * r - h["at"][1]), -h["yaw"])
                    front = z - h["deep"] / 2
                    gap = min(gap, max(abs(x) - h["wide"] / 2, front - 26, -front))
        return gap

    def camps(self):
        """The fires of the caravan camps: where the fronts of each cluster of plots outside the old quarter meet."""
        far = [h for h in self.plan["lots"] if np.hypot(*(np.array(h["at"]) - self.P)) > 215]
        front = lambda h: np.array((math.sin(math.radians(h["yaw"])), math.cos(math.radians(h["yaw"]))))  # noqa: E731
        found = []
        for h in far:
            spot = np.array(h["at"]) + front(h) * (h["deep"] / 2 + 33)  # a camp's inner ring stands this far from its fire
            for c in found:
                if np.hypot(*(np.mean(c, 0) - spot)) < 26:
                    c.append(spot)
                    break
            else:
                found.append([spot])
        return [np.mean(c, 0) for c in found if len(c) > 2]


def runs(pieces):
    """Wall pieces in unbroken runs, each with the height it stands at: never under its ground, never a big step from the next."""
    out = [[pieces[0]]]
    for a, b in zip(pieces, pieces[1:]):
        if np.hypot(a["at"][0] - b["at"][0], a["at"][1] - b["at"][1]) > a["wide"] + 6:
            out.append([])
        out[-1].append(b)
    for run in out:
        for i, w in enumerate(run):
            w["y"] = max(o["high"] - RISE * abs(i - j) for j, o in enumerate(run))
    return out


def beams(lines):
    s = Shape()
    for a, b in lines:
        s.beam(a, b, 0.85, LIGHT)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit, city = Set("city_saffron_wells_works"), City()
    P, plan = city.P, city.plan
    put = lambda mesh, at, yaw, y, **k: kit.place(mesh, at[0], at[1], yaw, y=y, **k)  # noqa: E731
    aside = lambda at, yaw, x, z=0.0: np.array(at) + turn((x, 0, z), yaw)[[0, 2]]  # noqa: E731

    # Shared lights.
    kit.mesh("SW_LAMP_GLOW", drop(1, 3.6), solid=False, anim="Hover", effect="Lamp")
    kit.mesh("SW_SUN_GLOW", sun(), solid=False, anim="Spin", effect="Glow")
    kit.mesh("SW_SUN_RING", hoop(14.6, 1.0, 8, sides=32), solid=False, anim="Spin")
    kit.mesh("SW_SUN_HOOP", hoop(18, 1.1, 12, flat=False, sides=36), solid=False, anim="Roll")

    # The Sun dome.
    d = plan["landmark"][0]
    D, turned, k = np.array(d["at"]), d["yaw"], d["wide"] / 70
    floor = max(d["floor"], d["high"]) + 0.3
    before = [ground(*aside(D, turned, x, (z + 35) * k)) for x in (-9, 0, 9) for z in (3, 6)]
    kit.mesh("SW_DOME_BASE", dome_base(max(10.0, (floor - d["low"]) / k + 8), max(0.3, (floor - min(before)) / k)))
    kit.mesh("SW_DOME_WALL", dome_wall())
    kit.mesh("SW_DOME_JAMB", dome_jamb())
    kit.mesh("SW_DOME_LINTEL", dome_lintel())
    kit.mesh("SW_DOME_DOOR", dome_door())
    kit.mesh("SW_DOME_DECK", deck(False))
    kit.mesh("SW_DOME_STAIRWELL", deck(True))
    kit.mesh("SW_DOME_FLIGHT", flight())
    kit.mesh("SW_DOME_COLUMN", dome_column())
    kit.mesh("SW_DOME_BUTTRESS", dome_buttress())
    kit.mesh("SW_DOME_SHELL", dome_shell(), solid=False)
    kit.mesh("SW_DOME_LIGHT_GLOW", dome_light(), solid=False, effect="Glow")
    kit.mesh("SW_DOME_DIAL", dial())
    kit.mesh("SW_BENCH", bench())
    dome = lambda mesh, x, y, z, yaw=0.0, scale=1.0: put(mesh, aside(D, turned, x * k, z * k), turned + yaw, floor + y * k, scale=k * scale)  # noqa: E731
    dome("SW_DOME_BASE", 0, 0, 0)
    for n in range(8):
        a = math.radians(45 * n + 22.5)
        if n:
            dome("SW_DOME_WALL", 0, 0, 0, 45 * n)
        dome("SW_DOME_STAIRWELL" if n == 7 else "SW_DOME_DECK", 0, 0, 0, 45 * n)
        dome("SW_DOME_BUTTRESS", 0, 0, 0, 45 * n + 22.5)
        dome("SW_DOME_COLUMN", math.sin(a) * 18.5, 0.02, math.cos(a) * 18.5, 45 * n + 22.5)
        dome("SW_DOME_COLUMN", math.sin(a) * 12.4, DECK, math.cos(a) * 12.4, 45 * n + 22.5, 0.67)
    for side in (-1, 1):
        dome("SW_DOME_JAMB", side * 9.75, 0, 0)
        dome("SW_DOME_DOOR", side * 6.5, 0, 27.2, 90 + side * 22)
        dome("SW_DOME_SHELL", 0, 0, 0, 90 - side * 90)
    dome("SW_DOME_LINTEL", 0, 0, 0)
    for n in range(3):  # three flights round the left wall, from the back of the hall up to the terrace
        dome("SW_DOME_FLIGHT", 0, 9.6 * n, 0, 45 * (5 + n))
        q = turn((0, 0, 25), 45 * (n + 1))
        dome("SW_BENCH", q[0], 0.15, q[2], 45 * (n + 1) + 180)
    dome("SW_DOME_DIAL", 0, 0.1, 0)
    dome("SW_DOME_LIGHT_GLOW", 0, 0, 0)
    dome("SW_SUN_GLOW", 0, SUN_Y, 0)
    dome("SW_SUN_RING", 0, SUN_Y, 0)
    dome("SW_SUN_HOOP", 0, SUN_Y, 0)
    dome("SW_LAMP_GLOW", 0, LENS_Y, 0, 0, 2.3)
    dome("SW_SUN_HOOP", 0, LENS_Y, 0, 0, 0.42)

    # The half wall: its mirage hangs over it, and a tower stands at each end and at every fifth pier.
    pieces = plan["walls"]
    gaps = [np.hypot(a["at"][0] - b["at"][0], a["at"][1] - b["at"][1]) for a, b in zip(pieces, pieces[1:])]
    pitch = float(np.median(gaps))
    half = pitch / 2 + 0.5
    kit.mesh("SW_WALL_ARCADE", wall(half, pitch / 2, False))
    kit.mesh("SW_WALL_ARCH", wall(half, pitch / 2, True))
    kit.mesh("SW_WALL_MIRAGE", crown(half), solid=False, anim="Float", clear=0.45)
    kit.mesh("SW_TURRET", turret())
    kit.fit("SW_TURRET", "SW_SUN_GLOW", (0, 44.4 + TURRET, 0), scale=0.25)
    for name in ("SW_WALL_ARCADE", "SW_WALL_ARCH"):
        kit.fit(name, "SW_WALL_MIRAGE", (0, 32.6, 5.4))
    n, gates = 0, [np.array(g["at"]) for g in plan["gates"]]
    for run in runs(pieces):
        for i, w in enumerate(run):
            assert w["y"] - WALL_FOOT <= w["low"] - 6, (w, "its foot is too short")
            put("SW_WALL_ARCH" if n % 2 else "SW_WALL_ARCADE", w["at"], w["yaw"], w["y"])
            n += 1
        ends = [aside(w["at"], w["yaw"], side * pitch / 2) for w in run for side in (-1, 1)]
        spots = [max(ends[:2], key=lambda e: np.hypot(*(e - ends[-1]))), max(ends[-2:], key=lambda e: np.hypot(*(e - ends[0])))]
        spots += [(np.array(run[i]["at"]) + run[i + 1]["at"]) / 2 for i in range(4, len(run) - 3, 5)]
        for i, e in enumerate(spots):
            if all(np.hypot(*(e - g)) > 50 for g in gates):
                w = min(run, key=lambda w: np.hypot(*(np.array(w["at"]) - e)))
                if i < 2:  # back from the very end, so that it keeps off its neighbours
                    e = e + (np.array(w["at"]) - e) / np.hypot(*(np.array(w["at"]) - e)) * 4
                put("SW_TURRET", e, w["yaw"], max(o["y"] for o in run if np.hypot(*(np.array(o["at"]) - e)) < pitch))
                city.take(e, 12)

    # The great gate. The road runs between two separate towers.
    g = plan["gates"][0]
    pier = 16.0
    G, yaw = np.array(g["at"]), g["yaw"]
    base = max(g["high"], ground(*aside(G, yaw, -GATE_HALF - pier / 2)), ground(*aside(G, yaw, GATE_HALF + pier / 2)))
    kit.mesh("SW_GATE_PIER", gate_pier(pier, g["deep"]))
    kit.mesh("SW_GATE_ARCH", gate_arch(GATE_HALF + 4))
    kit.mesh("SW_GATE_RAYS", gate_rays(), solid=False, anim="Float")
    kit.mesh("SW_GATE_SUN_GLOW", gate_light(), solid=False, effect="Glow")
    kit.mesh("SW_BANNER", banner(), solid=False, anim="Sway")
    for side in (-1, 1):
        put("SW_GATE_PIER", aside(G, yaw, side * (GATE_HALF + pier / 2)), yaw, base)
        for face in (-1, 1):
            put("SW_BANNER", aside(G, yaw, side * (GATE_HALF + pier / 2), face * (g["deep"] / 2 - 0.6)), yaw + (0 if face > 0 else 180), base + 45.4, scale=0.8)
    put("SW_GATE_ARCH", G, yaw, base)
    put("SW_GATE_RAYS", G, yaw, base + GATE_TOP + 6)
    put("SW_GATE_SUN_GLOW", G, yaw, base + GATE_TOP + 6)

    # Three wells round the square, and the star over it that their water runs to.
    kit.mesh("SW_WELL", well(), smooth=40)
    kit.mesh("SW_WELL_TWIN", twin(), solid=False, smooth=40)
    water.mesh(kit, "SW_WELL_WATER", rising(), effect="Flow", smooth=70)
    for k in range(4):  # what climbs in the middle comes down all round it
        a = 2 * math.pi * k / 4 + 0.3
        water.fall(kit, "SW_WELL_FALLS", (math.sin(a) * 3.3, TWIN + 0.8, math.cos(a) * 3.3), yaw=math.degrees(a), out=0.9, drop=TWIN + 0.8 - POOL, wide=3.9, thick=3.0, piece="TONGUE", land=1.7 if k % 2 else 0, phase=k * 0.39 % 1)
    water.mesh(kit, "SW_WELL_FALLS", smooth=70, effect="Fall")
    water.rings(kit, "SW_WELL_POOL", (0, POOL + 0.06, 0), 1.2, 4.9, 3, 1.7)
    water.mesh(kit, "SW_WELL_POOL", moved(pool(5.06), (0, POOL, 0)), smooth=80, effect="Water")
    kit.fit("SW_WELL", "SW_WELL_WATER")
    kit.fit("SW_WELL", "SW_WELL_FALLS")
    kit.fit("SW_WELL", "SW_WELL_POOL")
    kit.fit("SW_WELL", "SW_WELL_TWIN", (0, TWIN, 0))
    angles = [a for a in np.radians(np.arange(0, 360, 4)) if any(city.free(P + np.array((math.sin(a), math.cos(a))) * r, 9.2, 4) for r in (46, 49, 52))]
    apart = lambda t: min(abs(math.remainder(a - b, 2 * math.pi)) for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))  # noqa: E731
    best = max(((a, b, c) for a in angles for b in angles for c in angles if a < b < c), key=apart)
    print("WELLS", [round(math.degrees(a)) for a in best], "free angles", len(angles), flush=True)
    wells, level = [], ground(*P)
    for a in best:
        w = next(q for q in (P + np.array((math.sin(a), math.cos(a))) * r for r in (46, 49, 52)) if city.free(q, 9.2, 4))
        y = max(ground(w[0] + math.sin(t) * 7, w[1] + math.cos(t) * 7) for t in np.arange(0, 6.3, 0.7)) + 0.1
        put("SW_WELL", w, 0, y)
        city.take(w, 9.4)
        wells.append((w[0] - P[0], y + TWIN + 11.6 - level - HUB, w[1] - P[1]))
    kit.mesh("SW_HUB", hub(), solid=False, smooth=32)
    kit.mesh("SW_HUB_CHAINS", moorings([(x * (1 - 8.2 / math.hypot(x, z)), y - 5.2, z * (1 - 8.2 / math.hypot(x, z))) for x, y, z in wells]), solid=False)
    for k, (x, y, z) in enumerate(wells):  # a jet from the back of each twin into the star
        far, up, low = math.hypot(x, z) - 5.2, 27, y - 1.0
        water.fall(kit, "SW_HUB_JETS", (x, y, z), yaw=math.degrees(math.atan2(-x, -z)), out=far / water.flight(0, up, low), up=up, drop=low, wide=2.4, piece="TONGUE", land=1.9, phase=0.31 * k)
    water.mesh(kit, "SW_HUB_JETS", smooth=70, effect="Fall")
    water.glints(kit, "SW_HUB_WATER", (0, -3.4, 0), 6)
    water.mesh(kit, "SW_HUB_WATER", held_water(), smooth=80, effect="Water")
    for mesh in ("SW_HUB", "SW_HUB_WATER", "SW_HUB_JETS", "SW_HUB_CHAINS"):
        put(mesh, P, 0, level + HUB)
    s = square(P)
    s.verts = [(x - P[0], y - level, z - P[1]) for x, y, z in s.verts]
    kit.mesh("SW_SQUARE", s, solid=False)
    put("SW_SQUARE", P, 0, level)
    city.take(P, 34)

    # Caravan fires.
    kit.mesh("SW_CAMP_DECK", camp_deck())
    kit.mesh("SW_CAMP_TENT", camp_tent(), solid=False)
    kit.mesh("SW_CAMP_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.fit("SW_CAMP_DECK", "SW_CAMP_TENT")
    kit.fit("SW_CAMP_DECK", "SW_CAMP_FIRE_GLOW", (0, 0.6, 0))
    kit.fit("SW_CAMP_DECK", "SW_LAMP_GLOW", (0, 25.4, 0), scale=1.5)
    camps = city.camps()
    for n, c in enumerate(camps):
        y = max(ground(c[0] + math.sin(t) * r, c[1] + math.cos(t) * r) for t in np.arange(0, 6.3, 0.5) for r in (0, 5, 8.6)) + 0.1
        put("SW_CAMP_DECK", c, max(range(0, 90, 5), key=lambda a: city.unhidden(c, 16.6, a)), y, scale=0.9)
        city.take(c, 18)
        print("CAMP", [round(v, 1) for v in (*c, y)], "ground at its edge", round(min(ground(c[0] + math.sin(t) * 18, c[1] + math.cos(t) * 18) for t in np.arange(0, 6.3, 0.5)), 1), flush=True)

    # The mirrors: the lens over the dome lights the gate and the first pylon, and each passes the light on.
    kit.mesh("SW_PYLON", pylon())
    kit.mesh("SW_PYLON_MIRROR", dish(5), solid=False)
    lens = np.array((D[0], floor + LENS_Y * k, D[1]))
    away = (P - D) / np.hypot(*(P - D))
    posts, lines = [], [(lens, (G[0], base + GATE_TOP + 9, G[1]))]
    wanted = [P + away * 74, *(c + (P - c) / np.hypot(*(P - c)) * 27 for c in camps)]
    for q in wanted:
        spot = city.near(q, 4.6, 60, level=3)
        if spot is None:
            print("NO ROOM for a pylon near", q)
            continue
        posts.append((spot, ground(*spot) - 0.4))
        put("SW_PYLON", spot, 0, posts[-1][1])
        city.take(spot, 4.6)
    top = [np.array((q[0], y + PYLON, q[1])) for q, y in posts]
    source = [None] * len(top)

    def room(a, b):
        """How far a beam passes over the lowest roof under it."""
        gap = [99.0]
        for h in plan["lots"]:
            for q in np.array(a) + (np.array(b) - a) * np.linspace(0, 1, 80)[:, None]:
                if np.hypot(q[0] - h["at"][0], q[2] - h["at"][1]) < h["wide"] * 0.7:
                    gap.append(q[1] - h["high"] - h["tall"])
        return min(gap)
    for i, t in enumerate(top):
        source[i] = lens if i == 0 else max((lens, *top[:i]), key=lambda a: min(room(a, t), 12) - 0.01 * np.linalg.norm(a - t))
        lines.append((source[i], t))
    for i, t in enumerate(top):  # a mirror faces between where its light comes from and where it goes
        to = [b for a, b in lines if a is t] or [np.array((P[0], level + HUB, P[1]))]
        dirs = [(v - t) / np.linalg.norm(v - t) for v in (source[i], *to)]
        way = np.sum(dirs, 0)
        put("SW_PYLON_MIRROR", posts[i][0], math.degrees(math.atan2(way[0], way[2])), t[1])
    O = np.array((P[0], level, P[1]))
    kit.mesh("SW_BEAMS_GLOW", beams([(np.array(a) - O, np.array(b) - O) for a, b in lines]), solid=False, anim="Pulse")
    put("SW_BEAMS_GLOW", P, 0, level)
    print("BEAMS clear the roofs by", [round(float(room(a, b)), 1) for a, b in lines], flush=True)

    # What joins the houses, and what closes the camp.
    homes.join(kit, city.street)
    for name, make in dict(WAGON=wagon, LANCE=lance, WINDBREAK=windbreak, FREIGHT=freight, STAKES=stakes).items():
        kit.mesh(f"SW_{name}", homes.worked(make()))
    kit.fit("SW_LANCE", "SW_LAMP_GLOW", tuple(np.array((0, 7.4, 0)) + np.array((0, math.sin(math.radians(17)), math.cos(math.radians(17)))) * 12.4), scale=0.9)
    camp(kit, city, camps)
    camp_ropes(kit, city)
    lanes(kit, city)

    # Shade sails across the roads, wherever both sides have room for a mast.
    kit.mesh("SW_MAST", mast())
    kit.mesh("SW_SAIL", sail(), solid=False)
    sails = []
    for line, wide in city.lines:
        for p, q in zip(line, line[1:]):
            along = (q - p) / np.hypot(*(q - p))
            across = np.array((along[1], -along[0]))
            for t in np.arange(0, np.hypot(*(q - p)), 4.0):
                m = p + along * t
                if not 44 < np.hypot(*(m - P)) < 235 or any(np.hypot(*(m - v)) < 27 for v in sails) or np.hypot(*(m - G)) < 62 or (m - G) @ (G - P) > 0:  # none may hide the gate
                    continue
                for near, far in ((a, b) for a in (wide + 3.4, wide + 5, wide + 7, wide + 9) for b in (wide + 3.4, wide + 5, wide + 7, wide + 9)):
                    ends = [m + across * near, m - across * far]
                    if all(city.free(e, 1.8, 4, 0.4) for e in ends):
                        size = (near + far) / SPAN
                        y = [ground(*e) for e in ends]
                        if abs(y[0] - y[1]) > 7:
                            continue
                        turn_to = math.degrees(math.atan2(-across[0], -across[1]))
                        put("SW_MAST", ends[0], turn_to, max(y), scale=size)
                        put("SW_MAST", ends[1], turn_to + 180, max(y), scale=size)
                        put("SW_SAIL", (ends[0] + ends[1]) / 2, turn_to, max(y), scale=size)
                        for e in ends:
                            city.take(e, 1.5)
                        sails.append(m)
                        break
    print("SAILS", len(sails), flush=True)

    # Lamps, benches and palms: along the roads, then along the lanes before the houses.
    kit.mesh("SW_LAMP", lamp())
    kit.fit("SW_LAMP", "SW_LAMP_GLOW", (0, 12.6, 2.5))
    kit.mesh("SW_PALM", palm())
    kit.mesh("SW_PALM_LEAVES", leaves(), solid=False, anim="Foliage")
    kit.fit("SW_PALM", "SW_PALM_LEAVES", (0.4, 16.4, -0.1))
    stands, count = [], dict(SW_LAMP=0, SW_BENCH=0, SW_PALM=0)

    def stand(mesh, p, yaw, r, gap, most):
        if count[mesh] >= most or not city.free(p, r) or any(m == mesh and np.hypot(*(p - q)) < gap for m, q in stands):
            return
        kit.place(mesh, p[0], p[1], yaw)
        city.take(p, r)
        stands.append((mesh, p))
        count[mesh] += 1
    spots = []
    for line, wide in city.lines:
        for p, q in zip(line, line[1:]):
            along = (q - p) / np.hypot(*(q - p))
            for t in np.arange(0, np.hypot(*(q - p)), 3.0):
                for side in (-1, 1):
                    out = np.array((along[1], -along[0])) * side
                    m = p + along * t
                    if np.hypot(*(m - P)) < 225:
                        spots.append((m + out * (wide + 3.2), m + out * (wide + 6), math.degrees(math.atan2(-out[0], -out[1]))))
    for a in np.radians(np.arange(0, 360, 6)):  # round the square
        out = np.array((math.sin(a), math.cos(a)))
        spots.append((P + out * 38, P + out * 41, math.degrees(a) + 180))
    for h in plan["lots"]:
        for side in (-1, 1):
            q = aside(h["at"], h["yaw"], side * (h["wide"] / 2 + 6.4), h["deep"] / 2 + 5)
            spots.append((q, q, h["yaw"]))
            q = aside(h["at"], h["yaw"], side * h["wide"] / 2, h["deep"] / 2 + 17.5)
            spots.append((q, q, h["yaw"] + 180))
    for h in plan["lots"]:  # and in the open ground behind the camps' own houses
        q = aside(h["at"], h["yaw"], h["wide"] / 2 + 11, 0)
        spots.append((q, q, h["yaw"]))
    spots.sort(key=lambda v: np.hypot(*(v[0] - P)))
    for near, back, to in spots:
        stand("SW_LAMP", near, to, 1.8, 52, 17)
    for near, back, to in spots:
        stand("SW_PALM", back, to, 4.6, 44, 5)
    for near, back, to in spots:
        stand("SW_BENCH", back if city.free(back, 4) else near, to, 4, 40, 10)
    print("STANDS", count, flush=True)
    kit.free(*(m for m in kit.meshes if m not in count))

    # Review pictures.
    Y = lambda q, up: (q[0], ground(*q) + up, q[1])  # noqa: E731
    way = np.array((math.sin(math.radians(yaw)), math.cos(math.radians(yaw))))
    face = np.array((math.sin(math.radians(turned)), math.cos(math.radians(turned))))
    kit.view("gate_outside", Y(G + way * 92 + (10, 0), 7), (G[0], base + 42, G[1]))
    kit.view("gate_inside", Y(G - way * 96, 7), (G[0], base + 30, G[1]))
    kit.view("wells", Y(P - away * 30 + (-26, 0), 7), (P[0] + 14, level + 19, P[1] + 6))
    kit.view("dome", (D[0] + face[0] * 96 - 34, floor + 22, D[1] + face[1] * 96), (D[0], floor + 66, D[1]))
    q = aside(D, turned, 1, 25)
    kit.view("hall", (q[0], floor + 7, q[1]), (*aside(D, turned, -8, -14)[[0]], floor + 11, aside(D, turned, -8, -14)[1]))
    q, r = aside(D, turned, 2, 28), aside(D, turned, -2, -10)
    kit.view("terrace", (q[0], floor + DECK + 6, q[1]), (r[0], floor + DECK + 22, r[1]))
    w = pieces[-6]
    q = aside(w["at"], w["yaw"], 26, 46)
    kit.view("wall", Y(q, 8), (w["at"][0], w["y"] + 14, w["at"][1]))
    if camps:
        c = camps[0]
        q = c + (P - c) / np.hypot(*(P - c)) * -38
        kit.view("camp", Y(q, 9), (c[0], ground(*c) + 12, c[1]))
    if sails:
        near = min(sails, key=lambda v: np.hypot(*(v - P)))
        q = P + (near - P) * 0.3
        kit.view("street", Y(q, 7), (near[0], ground(*near) + 14, near[1]))
    q = D - face * 14 + np.array((face[1], -face[0])) * 88
    kit.view("dome_side", (q[0], ground(*q) + 8, q[1]), (D[0], floor + 34, D[1]))
    kit.view("above", (P[0] + 190, level + 120, P[1] + 130), (P[0] - 40, level + 20, P[1] - 50))
    kit.view("above_west", (P[0] - 330, level + 170, P[1] - 60), (P[0] + 20, level + 30, P[1] - 40))
    kit.finish()


if __name__ == "__main__":
    main()
