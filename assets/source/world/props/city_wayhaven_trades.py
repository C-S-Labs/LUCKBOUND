"""Wayhaven's lower city at work: six shops round the plaza, seven open workshops, eleven storehouses, stables and granaries, and the inn. The two
smithies are city_wayhaven_smithy.py.

Each is a townhouse (townhouse.py, city_wayhaven_homes.py) whose ground floor is open to the street through arches, with a room behind them at the size
of a 5-stud player. A shop sells over a counter in one arch and lets people in through the other. What goods stand on (counter, table, shelf, rack,
pedestal, stand, bins) are meshes of their own with named slots, and the goods in them are stand-ins, so either can change without the building.
In every workshop one thing is not as it should be, and nobody there minds.

House axes: x along the front, z = 0 the middle of the lot, the street at +Z, y = 0 the floor. Where they stand comes from continent/wayhaven.json.
The builders in the first part are older and shared with the upper city and the other towns.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import townhouse as th
from city_wayhaven import GOLD, INDIGO, LIGHT, PALE, SLAB, STONE, VIOLET, hoop, horn
from city_wayhaven_homes import HOMES, end_wall, flights, hearth, neighbours, stairs
from fittings import (BRASS, IRON, OAK, OAK_DARK, OAK_LIGHT, SIZE, arch_line, axe, barrel, basket, block, bottle, bucket, candle, chair, chest, crate, heap, helmet, lantern, loaf, logs,
                      mug, pieces, put, rug, sack, settle, shelves, shield, stool, sword, table, things, tool_board, tree_of, turned, wheel, workbench)
from fittings import plate as plate_
from town_wayhaven import lathe, shade, star
from townhouse import B, BROAD, F, GROUND, INDIGOS, NARROW, SEAS, UPPER, VIOLETS, House
from townhouse import town as look_

TEAL, ROSE, GREEN, WOOD, STRAW = 0x3F9A9C, 0xB8506E, 0x4E8F66, 0xA8825F, 0xE0BE73
INK, TRIM = 0x37335F, 0x6E669C  # TRIM takes the place gold has in the upper city: down here gold is for signs
WARM, PANE = 0xA2651F, 0xE9AE5E  # lamplight as Neon, and the same light on a pane that is not
LAVENDER, CREAM, SLATE, BLUSH, SAGE = 0xC3BBDA, 0xE8DCC4, 0x9C94C6, 0xCFA6B4, 0x93B4B4  # walls
SEA = 0x3B7284
WIDE, WALL, GAP = 28, 15.5, 1.6  # the shell: its width, the height of a storey, and the light between storeys
FRONT = 11.7  # from the middle of a lot to the front line
LOFT = 7.0
rng = np.random.default_rng(31)


# ---------------------------------------------------------------- builders shared with other towns
def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def rows(*kinds):
    table = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))["rows"]
    return [r for r in table if (r["row"], r["kind"]) in kinds]


def lot_ground(r, x, z):
    """Land height at a point of a lot, x along its front and z towards the street."""
    p = turn((x, 0, z), r["yaw"])
    return ground(r["at"][0] + p[0], r["at"][1] + p[2])


def slab(s, x, y, z, color):
    """A box from its limits on each axis."""
    return s.hull([(a, b, c) for a in x for b in y for c in z], color)


def cut_box(s, x, y, z, color, c=0.25):
    """A box with its edges cut, for things seen close by."""
    pts = []
    for i, a in enumerate(x):
        for j, b in enumerate(y):
            for k, d in enumerate(z):
                e = [(1 - 2 * n) * c for n in (i, j, k)]
                pts += [(a, b + e[1], d + e[2]), (a + e[0], b, d + e[2]), (a + e[0], b + e[1], d)]
    return s.hull(pts, color)


def plate(s, points, z, color):
    """A flat convex figure facing +Z, for signs."""
    return s.hull([(x, y, q) for x, y in points for q in z], color)


def disc(r, at=(0, 0), sides=12, squash=1.0):
    return [(at[0] + math.sin(2 * math.pi * k / sides) * r, at[1] + math.cos(2 * math.pi * k / sides) * r * squash) for k in range(sides)]


def courses(s, x, y, z, high, count, color, spread=0.07, rise=0.35, skip=None):
    """Blocks on a wall that faces +Z at z, or -Z when rise is negative. No two stand out alike."""
    n = max(1, round((y[1] - y[0]) / high))
    tall = (y[1] - y[0]) / n
    for row in range(n):
        inner = np.linspace(0, 1, count + 1)[1:-1] + (0.25 / count if row % 2 else -0.25 / count) + rng.uniform(-0.05, 0.05, count - 1) / count
        cuts = [0, *inner, 1]
        for a, b in zip(cuts, cuts[1:]):
            l, r = x[0] + (x[1] - x[0]) * a + 0.1, x[0] + (x[1] - x[0]) * b - 0.1
            low, top = y[0] + row * tall + 0.1, y[0] + (row + 1) * tall - 0.1
            if skip and skip((l + r) / 2, (low + top) / 2):
                continue
            q = z + rise * rng.uniform(0.35, 1)
            c, e = tone(color, spread), 0.14
            back = [(l, low, z), (r, low, z), (r, top, z), (l, top, z)]
            front = [(l + e, low + e, q), (r - e, low + e, q), (r - e, top - e, q), (l + e, top - e, q)]
            faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            s.poly(back + front, faces if rise > 0 else [f[::-1] for f in faces], [c, shade(c, 0.9), shade(c, 0.96), shade(c, 1.05), shade(c, 0.96)])
    return s


def window(s, x, y, wide, high, z, glass=SLAB, frame=PALE):
    """A pointed window in a raised frame, facing +Z."""
    w, up = wide / 2, y + high - wide * 0.6
    if glass:
        plate(s, [(x - w, y), (x + w, y), (x + w, up), (x - w, up), (x, y + high)], (z - 0.2, z + 0.12), glass)
    for side in (-1, 1):
        plate(s, [(x + side * w, y), (x + side * (w + 0.6), y), (x + side * w, up), (x + side * (w + 0.6), up)], (z - 0.2, z + 0.6), frame)
        plate(s, [(x + side * w, up), (x + side * (w + 0.6), up), (x, y + high), (x, y + high + 0.9)], (z - 0.2, z + 0.6), frame)
    slab(s, (x - w - 0.9, x + w + 0.9), (y - 0.6, y), (z - 0.2, z + 0.9), GOLD)
    return slab(s, (x - 0.14, x + 0.14), (y, y + high * 0.9), (z + 0.05, z + 0.34), GOLD)


def rib(s, at, points, wide, color=PALE, tip=GOLD, yaw=0):
    """A sweeping rib that stands at a point and leans towards +Z."""
    one = Shape()
    horn(one, 0, points, wide, color, tip, radius=0, turn=0)
    return s.add(one, at, yaw)


def back():
    s = Shape()
    slab(s, (-12.5, 12.5), (0.02, WALL), (-20.1, -19.2), shade(STONE, 0.9))
    slab(s, (-12.4, 12.4), (0.02, 1.4), (-19.3, -18.7), INDIGO)
    courses(s, (-12.4, 12.4), (1.6, 12.6), -19.2, 2.7, 5, PALE, 0.045, 0.28)
    courses(s, (-12.4, 12.4), (0.4, WALL - 0.6), -20.1, 3.6, 4, STONE, 0.08, -0.35)
    slab(s, (-12.4, 12.4), (12.8, 13.5), (-19.3, -18.6), TRIM)
    slab(s, (-12.4, 12.4), (13.9, 15.1), (-19.3, -18.9), VIOLET)
    # The outer face: many of these backs look onto a street or the plaza.
    one = Shape()
    slab(one, (-12.4, 12.4), (0.02, 1.5), (20.2, 20.9), INDIGO)
    slab(one, (-12.4, 12.4), (12.9, 13.7), (20.2, 21), TRIM)
    for x in (-6.4, 6.4):
        window(one, x, 4.2, 3.6, 7, 20.5, PANE, PALE)
    for x in (-11.4, 0, 11.4):
        rib(one, (x, 0, 20.3), [(0, 0.8, 1.2), (7, 0.4, 1), (12.4, 0.8, 1), (15.2, 1, 0.5)], 1.4, PALE, TRIM)
    return s.add(one, (0, 0, 0), 180)


def side(color, post):
    """The same on both faces, so one mesh serves both ends of the room. z = 0 is its front."""
    s = Shape()
    slab(s, (-0.5, 0.5), (0.02, WALL), (-19.1, -0.2), shade(color, 0.86))
    slab(s, (-0.62, 0.62), (0.02, 1.4), (-18.9, -0.7), INDIGO)
    slab(s, (-0.66, 0.66), (13.2, 13.9), (-18.9, -0.7), TRIM)
    slab(s, (-0.7, 0.7), (14.7, WALL + 0.12), (-19, -0.3), PALE)
    for face in (-1, 1):
        one = Shape()
        courses(one, (0.8 if face > 0 else -18.8, 18.8 if face > 0 else -0.8), (1.6, 13), 0.5, 2.8, 4, color, 0.07, 0.25)
        s.add(one, (0, 0, 0), 90 * face)
    rib(s, (0, 0, 0), [(-6, 0.9, 1.5), (0, 1.0, 1.7), (7, 0.7, 1.6), (12, 1.3, 1.6), (16, 2.7, 1.5), (20, 3.6, 1.2), (23.5, 2.7, 0.4)], 1.5, post, TRIM)
    slab(s, (-0.86, 0.86), (0.02, 1.8), (-0.2, 1.3), TRIM)
    return s


def tiled(s, line, wide, colors, count, thick=0.4):
    """A slope of overlapping plates. line runs from the eave to the ridge as (z, y); wide(z) is half the width there."""
    for i, ((z0, y0), (z1, y1)) in enumerate(zip(line, line[1:])):
        up = np.array((y1 - y0, z0 - z1))
        up = up / np.hypot(*up) * thick
        up = up if up[1] > 0 else -up
        for k in range(count):
            f = [-1 + 2 * (k + e) / count for e in (0.012, 0.988)]
            lift, c = rng.uniform(1.4, 2.1), tone(colors[(i + k) % len(colors)], 0.06)
            pts = []
            for z, y, t in ((z0, y0, lift), (z1, y1, 0.9)):
                for q in f:
                    pts += [(q * wide(z), y, z), (q * wide(z), y + up[1] * t, z + up[0] * t * 0.6)]
            s.hull(pts, c)
    return s


def eave(s, w0, w1, z0, z1, color=INK, rim=TRIM):
    """The flat underside of a roof with its rim; y = 0 is its lowest face."""
    s.hull([(x * w, y, z) for x in (-1, 1) for w, z in ((w0, z0), (w1, z1)) for y in (0, 0.5)], color)
    s.hull([(x * (w + 0.05), y, z) for x in (-1, 1) for w, z in ((w0, z0 + 0.4), (w1, z1 - 0.3)) for y in (0.5, 1.1)], rim)
    for k in range(1, 6):  # ribs seen from the room below
        x = -1 + k / 3
        s.hull([(x * w + a, y, z) for w, z in ((w0 - 1, z0 - 3), (w1, z1 + 2)) for a in (-0.3, 0.3) for y in (-0.3, 0.1)], PALE if k % 2 else TRIM)
    return s


def roof_sweep(front=2.4, end=-21, w0=13.4, w1=12.5, peak=11.2, colors=(INDIGO, shade(INDIGO, 1.14)), plates=8, rim=TRIM):
    """A steep roof whose slopes sweep up to a ridge along the row, with horns at both ends."""
    s = Shape()
    mid, reach = (front + end) / 2, (front - end) / 2

    def wide(z):
        return w1 + (w0 - w1) * (z - end) / (front - end)
    eave(s, w0, w1, front, end, rim=rim)
    shape = [(1.0, 0.08), (0.78, 0.17), (0.54, 0.36), (0.3, 0.64), (0.06, 0.97)]
    for side in (1, -1):
        line = [(mid + side * reach * a, 0.3 + peak * b) for a, b in shape]
        for (z0, y0), (z1, y1) in zip(line, line[1:]):
            s.hull([(x * (wide(z) - 0.5), y, z) for x in (-1, 1) for z, top in ((z0, y0), (z1, y1)) for y in (0.9, top)], shade(STONE, 0.94))
        tiled(s, line, wide, colors, plates)
        for x in (-1, 1):  # the barge board
            for (z0, y0), (z1, y1) in zip(line, line[1:]):
                s.hull([(x * (wide(z) + a), y + b, z) for z, y in ((z0, y0), (z1, y1)) for a in (-0.55, 0.12) for b in (-0.5, 1.05)], PALE)
    slab(s, (-wide(mid) + 0.3, wide(mid) - 0.3), (peak + 0.1, peak + 1.4), (mid - 0.9, mid + 0.9), rim)
    for x in (-1, 1):
        rib(s, (x * (wide(mid) - 0.6), 0, mid), [(peak * 0.7, 0.2, 1.6), (peak + 1.2, 0.5, 1.5), (peak + 3.4, 0.2, 1), (peak + 5.6, -1, 0.3)], 1.4, GOLD, PALE, yaw=-90 * x)
    for x in (-0.5, 0, 0.5):
        s.hull([(x * w0 + a, peak + b, mid + c) for a, b, c in ((-0.6, 1.2, 0), (0.6, 1.2, 0), (0, 1.2, 0.6), (0, 1.2, -0.6), (0, 3.4 if x else 5, 0))], PALE)
    for x in (-1, 1):  # a round light in each gable, for the ends of a row
        one = Shape()
        for r, z0, z1, c in ((2.2, -0.2, 0.3, TRIM), (1.6, 0.1, 0.45, PANE)):
            plate(one, disc(r, (0, peak * 0.42)), (z0, z1), c)
        one.add(star(1.7, (PALE, STONE), 4, 0.2, 0.2, flat=False), (0, peak * 0.42, 0.42))
        for q in (-1, 1):
            plate(one, [(q * 2.6, peak * 0.2), (q * 3.4, peak * 0.2), (q * 0.5, peak * 0.74), (q * 0.5, peak * 0.86)], (-0.2, 0.25), VIOLET)
        s.add(one, (x * (wide(mid) - 0.45), 0, mid), 90 * x)
    for x in (-0.52, 0.52):  # a dormer on each side
        z, y = mid + reach * 0.62, 0.3 + peak * 0.3
        s.hull([(x * w0 + a, y + b, c) for a, b in ((-1.7, -0.6), (1.7, -0.6), (-1.7, 1.7), (1.7, 1.7), (0, 3.4)) for c in (z + 1.5, z - 4)], PALE)
        plate(s, [(x * w0 + a, y + b) for a, b in ((-1, 0), (1, 0), (1, 1.6), (-1, 1.6), (0, 2.6))], (z + 1.3, z + 1.65), PANE)
        for q in (-1, 1):
            s.hull([(x * w0 + q * a, y + b, c) for a, b in ((2.4, 1.1), (2.4, 1.6), (0, 3.6), (0, 4.3)) for c in (z + 2.2, z - 4)], colors[1])
    return s


def tier(s, low, high, y0, y1, colors, count):
    """Four plated slopes from one rectangle to a smaller one. Each is (half width front, half width back, z front, z back)."""
    corners = [[(-r[0], y, r[2]), (r[0], y, r[2]), (r[1], y, r[3]), (-r[1], y, r[3])] for r, y in ((low, y0), (high, y1))]
    s.hull(corners[0] + corners[1], INK)
    for k in range(4):
        a, b, c, d = (np.array(p) for p in (corners[0][k], corners[0][(k + 1) % 4], corners[1][k], corners[1][(k + 1) % 4]))
        out = np.cross(b - a, c - a)
        out = out / np.linalg.norm(out) * 0.45
        n = count if k % 2 == 0 else max(2, round(count * 0.75))
        for i in range(n):
            f = ((i + 0.015) / n, (i + 0.985) / n)
            low_, top = [a + (b - a) * q for q in f], [c + (d - c) * q for q in f]
            lift = rng.uniform(1.2, 1.9)
            s.hull([p + out * h for p in low_ for h in (0, lift)] + [p + out * h for p in top for h in (0, 0.9)], tone(colors[(i + k) % len(colors)], 0.06))
    return s


def roof_spire(front=2.4, end=-21, w0=13.4, w1=12.5, colors=(SEA, shade(SEA, 0.86)), lift=1.0, rim=TRIM):
    """A hipped roof in two tiers with a lantern between them, drawn up to a spire."""
    s = Shape()
    eave(s, w0, w1, front, end, rim=rim)
    mid = (front + end) / 2

    def rect(k):
        return (w0 * k, w1 * k, mid + (front - mid) * k, mid + (end - mid) * k)
    tier(s, rect(0.99), rect(0.74), 1, 2.6 * lift, colors, 8)
    tier(s, rect(0.74), rect(0.52), 2.6 * lift, 5.6 * lift, colors, 6)
    a, b, c, d = rect(0.5)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, z in ((a, c), (b, d)) for y in (5 * lift, 7.8 * lift)], PALE)
    for x in (-0.72, -0.24, 0.24, 0.72):
        plate(s, [(x * a + p, q * lift) for p, q in ((-1, 6), (1, 6), (1, 7.2), (-1, 7.2))], (c - 0.2, c + 0.12), PANE)
    s.hull([(x * (w + 0.7), y, z) for x in (-1, 1) for w, z in ((a, c + 0.7), (b, d - 0.7)) for y in (7.8 * lift, 8.4 * lift)], rim)
    tier(s, rect(0.6), rect(0.3), 8.4 * lift, 10.4 * lift, colors, 5)
    tier(s, rect(0.3), rect(0.12), 10.4 * lift, 14 * lift, colors, 3)
    lathe(s, (0, 0, mid), [(2.2, 13.6 * lift), (2.4, 14.4 * lift), (0.9, 15 * lift), (0.5, 17.4 * lift), (0.02, 21 * lift)], lambda i, k: (GOLD, GOLD, PALE, GOLD)[i], 6)
    for x in (-1, 1):
        rib(s, (x * (w0 - 0.7), 0, front - 1.2), [(0.4, 0, 1.2), (1.8, 1.2, 1.2), (4, 1.8, 0.8), (6, 1, 0.2)], 1.3, GOLD, PALE, yaw=45 * x)
    return s


def steps(wide=25, count=9, rise=1.0, run=1.9, edge=TRIM):
    """A flight down from y = 0 towards +Z. It simply runs on into the ground, so one mesh suits every height."""
    s = Shape()
    for k in range(count):
        slab(s, (-wide / 2, wide / 2), (-rise * (k + 1) - 5, -rise * (k + 1)), (run * k + 0.72, run * (k + 1) + 0.72 - 0.01 * k), tone(PALE if k % 2 else STONE, 0.04))
        slab(s, (-wide / 2, wide / 2), (-rise * (k + 1) - 0.4, -rise * (k + 1) + 0.12), (run * (k + 1) + 0.6, run * (k + 1) + 0.86), edge)
    for side in (-1, 1):
        a, b = side * (wide / 2 - 0.05), side * (wide / 2 + 0.9)
        s.hull([(x, y, z) for x in (a, b) for y, z in ((0.55, 0.8), (-7, 0.8), (-rise * count - 0.1, run * count + 1.4), (-rise * count - 7, run * count + 1.4))], shade(STONE, 0.95))
    return s


def sign(draw):
    """A disc that hangs before the front, with a raised figure. Its gold ring is a mesh of its own."""
    s = Shape()
    s.hull([(x * k, y * k, z) for x, y in disc(4.3, sides=14) for k, z in ((1, 0), (1, 0.5), (0.9, 0.75), (0.9, -0.25))], INDIGO)
    s.add(star(4, (shade(INDIGO, 1.25), shade(INDIGO, 1.4)), 8, 0.5, 0.12, flat=False), (0, 0, 0.74))
    draw(s, 0.8)
    for k in range(14):  # rim
        a, b = disc(4.3, sides=14)[k], disc(4.3, sides=14)[(k + 1) % 14]
        s.hull([(x * q, y * q, z) for x, y in (a, b) for q in (0.97, 1.09) for z in (0.1, 0.95)], GOLD if k % 2 else shade(GOLD, 0.88))
    return s


def draw_sword(s, z):
    plate(s, [(-0.55, -0.6), (0.55, -0.6), (0.5, 2.8), (-0.5, 2.8), (0, 3.9)], (z, z + 0.35), PALE)
    plate(s, [(-0.12, -0.6), (0.12, -0.6), (0.12, 3), (-0.12, 3)], (z + 0.3, z + 0.55), SLAB)
    plate(s, [(-1.9, -0.9), (1.9, -0.9), (1.5, -0.3), (-1.5, -0.3)], (z, z + 0.6), GOLD)
    plate(s, [(-0.32, -2.7), (0.32, -2.7), (0.32, -0.9), (-0.32, -0.9)], (z, z + 0.45), ROSE)
    plate(s, disc(0.62, (0, -3), 8), (z, z + 0.6), GOLD)


def draw_shield(s, z):
    edge = [(-2.7, 2.4), (2.7, 2.4), (2.6, -0.4), (-2.6, -0.4), (1.5, -2.3), (-1.5, -2.3), (0, -3.6)]
    plate(s, edge, (z, z + 0.3), GOLD)
    plate(s, [(x * 0.82, y * 0.82) for x, y in edge], (z + 0.2, z + 0.55), TEAL)
    s.add(star(1.7, (PALE, GOLD), 4, 0.36, 0.4, flat=False), (0, 0, z + 0.5))


def draw_flask(s, z):
    plate(s, disc(2.5, (0, -0.9), 12), (z, z + 0.35), PALE)
    plate(s, [p for p in disc(2.1, (0, -0.9), 16) if p[1] < 0.3], (z + 0.3, z + 0.6), ROSE)
    plate(s, [(-0.75, 1), (0.75, 1), (0.6, 2.9), (-0.6, 2.9)], (z, z + 0.4), PALE)
    plate(s, [(-1, 2.6), (1, 2.6), (1, 3), (-1, 3)], (z, z + 0.55), GOLD)
    plate(s, [(-0.55, 3), (0.55, 3), (0.4, 3.8), (-0.4, 3.8)], (z, z + 0.45), WOOD)
    for x, y, r in ((-0.6, -1.1, 0.42), (0.5, -0.5, 0.32), (0.3, -1.9, 0.5)):
        plate(s, disc(r, (x, y), 6), (z + 0.55, z + 0.75), shade(ROSE, 1.4))


def draw_loaf(s, z):
    plate(s, [(-3.3, -2.3), (3.3, -2.3), (3.4, -1.2), (2.4, 0), (-3.4, -1.2), (-2.4, 0)], (z, z + 0.5), 0xC98A4B)
    for x in (-1.8, 0, 1.8):
        plate(s, [(x - 0.55, -1.6), (x - 0.1, -1.6), (x + 0.6, -0.2), (x + 0.15, -0.2)], (z + 0.4, z + 0.68), 0xF0D9A4)
    for x in (-1.35, 1.35):  # an apple and a pear behind it
        plate(s, disc(1.35, (x, 1.35), 10), (z, z + 0.4), ROSE if x < 0 else GREEN)
        plate(s, [(x - 0.12, 2.5), (x + 0.12, 2.5), (x + 0.4, 3.4), (x + 0.16, 3.4)], (z, z + 0.35), WOOD)
        plate(s, [(x + 0.2, 2.9), (x + 1.2, 3.5), (x + 0.8, 2.7)], (z, z + 0.3), GREEN if x < 0 else STRAW)


def draw_map(s, z):
    for k in range(3):  # three folds, up and down
        x, y = -3 + 2 * k, (0.35, -0.35)[k % 2]
        a, b = (0.1, 0.6) if k % 2 == 0 else (0.6, 0.1)
        s.hull([(x + e * 2, q + y * (1 - 2 * e), z + d + t) for e, d in ((0, a), (1, b)) for q in (-2.2, 2.2) for t in (0, 0.25)], (0xF1DFB4, 0xE2CB97)[k % 2])
    for x, y in ((-2.3, -1.3), (-1.5, -0.6), (-0.6, -0.8), (0.2, 0), (0.9, 0.5)):
        plate(s, [(x - 0.28, y - 0.16), (x + 0.28, y - 0.16), (x + 0.28, y + 0.16), (x - 0.28, y + 0.16)], (z + 0.5, z + 1.0), ROSE)
    for d in (-1, 1):
        plate(s, [(1.5, 0.75 + d * 0.2), (1.8, 0.75 - d * 0.2 + 0.3 * d), (2.6, 1.7 * (d > 0) + 0.8 * (d < 0)), (2.3, 1.9 * (d > 0) + 0.6 * (d < 0))], (z + 0.5, z + 1.05), ROSE)


def draw_ring(s, z):
    s.add(hoop(1.9, 0.75, 0, GOLD, False, 14), (0, -1, z + 0.4))
    plate(s, [(-1.1, 1), (1.1, 1), (0.7, 1.7), (-0.7, 1.7)], (z, z + 0.7), PALE)
    plate(s, [(-1.6, 2.5), (1.6, 2.5), (0.9, 3.4), (-0.9, 3.4), (0, 0.9)], (z + 0.1, z + 0.9), LIGHT)
    plate(s, [(-0.7, 2.5), (0.7, 2.5), (0, 1.3)], (z + 0.8, z + 1.05), SLAB)


def good_sword():
    """Hangs point down from its guard at y = 5."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.6, 5, 0), (0.6, 5, 0), (0, 5, 0.16), (0, 5, -0.16), (-0.5, 1.2, 0), (0.5, 1.2, 0), (0, 1.2, 0.12), (0, 0.1, 0))], 0xF2F0FA)
    cut_box(s, (-1.3, 1.3), (5, 5.4), (-0.24, 0.24), GOLD, 0.1)
    s.cylinder((0, 5.4, 0), 0.2, 1.3, ROSE, 6)
    return lathe(s, (0, 6.7, 0), [(0.1, 0), (0.36, 0.25), (0.1, 0.55)], GOLD, 6)


def lamp():
    """A lantern of light that hangs in the air; its origin is its middle."""
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.05, -1.5), (0.8, -0.3), (0.8, 0.3), (0.05, 1.5)], lambda i, k: shade(WARM, (1, 0.85)[k % 2]), 6)


def at_lot(r, y):
    """Put a mesh on a lot: x along the front, z from the front line, both in studs."""
    def put(kit, mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        p = turn((x, 0, z + FRONT), r["yaw"])
        return kit.place(mesh, r["at"][0] + p[0], r["at"][1] + p[2], r["yaw"] + yaw, y=y + up, scale=round(scale, 4))
    return put


def look(kit, name, r, y, eye, to):
    """A review picture from a point of the lot to another; x along the front, y over the floor, z from the front line."""
    pts = []
    for x, up, z in (eye, to):
        p = turn((x, 0, z + FRONT), r["yaw"])
        pts.append((r["at"][0] + p[0], y + up, r["at"][1] + p[2]))
    kit.view(name, *pts)


# ---------------------------------------------------------------- fronts that open
def open_front(h, gates, windows=(), apron=True):
    """A ground floor with ways in: arches (x, width, spring, rise) in a wall of laid stone, a real room behind them, windows (x, w, h, arch, box)."""
    s, k, e, top = h.skin, h.look, h.half, h.y[1]
    h.hollow([(x - w / 2, x + w / 2, up + rise) for x, w, up, rise in gates], [(x, w, q) for x, w, q, _, _ in windows])
    holes = [th.window(s, h.glow, h.green, x, 3.0, w, q, F, k, a, (2, 2), box=box) for x, w, q, a, box in windows]
    for x, w, up, rise in gates:
        line = arch_line(w / 2, up, rise, 3, 0.5)
        for (a, b), (c, d) in zip(line, line[1:]):
            h.body.hull([(x + p, q, z) for p, q in ((a, b), (c, d), (a, up + rise + 0.05), (c, up + rise + 0.05)) for z in (F - 0.8, F)], k["wall_stone"])
        th.surround(s, x, 0, w, up, rise, F, k["stone"], k["key"], 0.8, 0.55, course_=1.3)
        holes.append((x - w / 2 - 0.3, x + w / 2 + 0.3, -1, up + 0.2))
        for i in range(4):  # the stones follow the arch
            t0, t1 = i / 4, (i + 1) / 4
            holes.append((x - w / 2 * (1 - t0 ** 2.2) - 0.35, x + w / 2 * (1 - t0 ** 2.2) + 0.35, up + rise * t0, up + rise * t1 + 0.3))
    th.stones(s, (-e + 0.95, e - 0.95), (0, top - 0.7), F, k["wall_stone"], holes=holes, mossy=th.MOSS)
    for side in (-1, 1):
        th.quoins(s, side * e, (0, top - 0.7), F, k["corner"], side)
    if apron:
        th.flight(h.body, 0, F, 2 * e - 1.4, 2, k["stone"])
    h.door = None


def barn(k, plan):
    """A storehouse: one broad gable to the street, a loading door high in it, and a beam to hoist by."""
    h = House(BROAD, k, (GROUND, 6.4), plan)
    s, e = h.skin, h.half
    h.footing()
    h.low(None, [])
    h.band(h.y[1] + 0.05)
    y = h.y[1]
    h.high(1, [(-10.6, 2.8, 3.0, 0, False, True), (10.6, 2.8, 3.0, 0, False, True)])
    top = h.y[2]
    edge = th.gable_front(s, h.body, (-h.edge, h.edge), F + 0.2, B, top, top + 12.6, k, 0.45)
    th.plaster(s, (-e, e), (top, top + 0.1), F + 0.24, k["wall"], 2.8, edge)
    th.surround(s, 0, y + 0.6, 5.2, 5.4, 0, F + 0.2, k["stone"], k["key"], 0.6, 0.5)
    for i in range(4):  # a shutter of plates that slide up behind one another
        th.slip(s, -2.55, 2.55, y + 0.65 + 1.32 * i, y + 1.95 + 1.32 * i, F + 0.2, 0.32 - 0.07 * i, shade(k["trim"], 1 + 0.08 * i), 0.1)
        th.slip(s, -2.5, 2.5, y + 0.72 + 1.32 * i, y + 0.86 + 1.32 * i, F + 0.5 - 0.07 * i, 0.07, BRASS, 0.03)
    for i in range(7):  # ribs that fan out over the gable from one point
        a = math.radians(-66 + 22 * i)
        th.pole(s, (math.sin(a) * 3.0, top + 0.8 + math.cos(a) * 3.0, F + 0.3), (math.sin(a) * 6.4, top + 0.8 + math.cos(a) * (5.2 + 3.6 * math.cos(a)), F + 0.3), 0.2, k["stone"], 5, 0.08)
    th.slip(s, -14.4, 14.4, top - 0.1, top + 0.5, F + 0.2, 0.34, k["trim"])
    # The hoist: a ring of brass that waits in the air before the shutter, and lifts whatever is set in it.
    for q in range(12):
        a, b = 2 * math.pi * q / 12, 2 * math.pi * (q + 1) / 12
        th.pole(s, (math.sin(a) * 1.9, y + 0.2, F + 3.6 + math.cos(a) * 1.9), (math.sin(b) * 1.9, y + 0.2, F + 3.6 + math.cos(b) * 1.9), 0.2, BRASS, 5)
    crate(h.loose("LOAD", None, (0, y + 2.6, F + 3.6)), (0, y + 1.5, F + 3.6), 1.9, 20)
    th.porthole(s, h.glow, 0, top + 2.6, 1.5, F + 0.2, k)
    th.chimney(s, h.glow, 9.5, -6, top + 2.4, 7.5, k)
    return h


def inn_house(k, plan):
    """The largest roof on the plaza: a high hall with rooms over it."""
    h = House(38, k, (12.6, UPPER), plan)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.footing()
    h.low(None, [])
    y, front = h.y[1], F + 1.3
    h.jetty(y, front, 9)
    h.high(1, [(x, 2.9, 4.3, 1.1 * (abs(x) < 12), abs(x) < 12, abs(x) > 12) for x in (-15.4, -10, 10, 15.4)], front)
    th.oriel(s, g, v, h.body, 0, y + 0.9, front, 8.4, 7.6, 2.3, k, h=4.0, w=2.6, cap=2.2)
    y, top = h.y[2], h.y[2] + 13
    h.band(y, front, proud=0.6)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 2.4, B - 1, y, top, k)
    th.eaves(s, f(0, 0), f(1, 0), k, 0.97, y - 1)
    for x in (-12.6, 12.6):
        th.dormer(s, g, h.body, x, y + 1.4, F - 0.4, 0, 4.8, 4.6, k)
    edge = th.gable_front(s, h.body, (-6.6, 6.6), front + 0.2, -2, y + 0.4, y + 11.4, {**k, "patch": None}, 0.4, 0.9)
    th.plaster(s, (-6.2, 6.2), (y + 0.4, y + 0.5), front + 0.24, k["wall"], 2.4, edge)
    th.window(s, g, v, 0, y + 1.8, 4.2, 3.4, front + 0.2, k, 1.9, (2, 2), box=True)
    th.chimney(s, g, -16, -4, y + 4, 11, k), th.chimney(s, g, 15.4, -5, y + 4, 10, k)
    th.climber(v, -17.6, -0.5, F + 0.4, 15, 2.0)
    return h


# ---------------------------------------------------------------- what goods stand on
def counter(wide=9.4):
    """Waist high, panels to the street, shelves on the keeper's side. Bare on top: that is where goods go."""
    s, n, high = Shape(), 6, SIZE["counter"]
    s.box((0, high / 2, 0.2), (wide, high - 0.3, 0.7), OAK_DARK)
    for k in range(4):
        s.box((-wide / 2 + 0.08 + k * (wide - 0.16) / 3, high / 2, -0.5), (0.16, high - 0.3, 0.8), OAK)
    for y in (0.4, 1.5):
        block(s, (0, y, -0.5), (wide, 0.12, 0.8), tone(OAK), 0.03)
    things(s, (-wide / 2 + 0.3, wide / 2 - 0.3), 1.62, -0.5, 0.8, 4)
    for k in range(n):
        x = -wide / 2 + (k + 0.5) * wide / n
        block(s, (x, 0.4, 0.62), (wide / n - 0.14, high - 1.0, 0.18), tone(OAK, 0.08), 0.05)
        block(s, (x, 0.75, 0.72), (wide / n - 0.55, high - 1.7, 0.1), tone(0x4B467F, 0.08), 0.05)
        turned(s, (x, high / 2 + 0.05, 0.78), [(0.17, 0), (0.13, 0.06), (0.03, 0.1)], BRASS, 6, pitch=90)
    block(s, (0, 0, 0.1), (wide + 0.1, 0.36, 1.7), th.PLINTH, 0.07)
    for k in range(3):
        block(s, (0, high - 0.24, -0.72 + k * 0.72), (wide + 0.3, 0.24, 0.7), tone(0xA87C50, 0.05), 0.05)
    return s


def show_table():
    """Low, with a cloth and a rim, for goods people may pick up."""
    s = Shape()
    table(s, (0, -0.1, 0), 5.0, 2.8)
    s.poly([(-2.4, 2.24, -1.2), (2.4, 2.24, -1.2), (2.4, 2.24, 1.2), (-2.4, 2.24, 1.2)], [(3, 2, 1, 0)], 0x5C4A84)
    for x in (-1, 1):
        s.poly([(x * 0.5, 2.25, -1.3), (x * 0.7, 2.25, -1.3), (x * 0.7, 2.25, 1.3), (x * 0.5, 2.25, 1.3)], [(3, 2, 1, 0), (0, 1, 2, 3)], BRASS)
    return s


def rack():
    """A board on the wall with brass pegs; blades, bows and shields hang here."""
    s = Shape()
    for k in range(5):
        block(s, (0, 2.7 + k * 0.86, 0.1), (7.4, 0.82, 0.14), tone(OAK_DARK, 0.1), 0.03)
    for y in (2.55, 6.95):
        block(s, (0, y, 0.18), (7.8, 0.2, 0.36), tone(OAK), 0.05)
    for k in range(5):
        for a in (-0.22, 0.22):
            turned(s, (-2.9 + k * 1.45 + a, 5.7, 0.16), [(0.06, 0), (0.05, 0.34), (0.1, 0.4), (0.04, 0.46)], BRASS, 6, pitch=90)
    block(s, (0, 0, 0.45), (7.4, 0.3, 0.9), th.PLINTH, 0.06)
    block(s, (0, 0.3, 0.45), (7.2, 1.3, 0.8), OAK, 0.05)
    for k in range(3):
        block(s, (-2.4 + k * 2.4, 0.45, 0.84), (2.1, 0.95, 0.12), tone(OAK, 0.08), 0.05)
        turned(s, (-2.4 + k * 2.4, 0.95, 0.9), [(0.14, 0), (0.14, 0.06), (0.05, 0.12)], BRASS, 6, pitch=90)
    return s


def pedestal():
    s = turned(Shape(), (0, 0, 0), [(1.05, 0), (1.05, 0.3), (0.8, 0.42), (0.55, 0.7), (0.5, 1.9), (0.72, 2.15), (0.95, 2.3), (0.95, 2.5), (0.86, 2.56)], lambda i, k: (th.PLINTH, th.PLINTH, BRASS, th.STONE_PALE, th.STONE_PALE, BRASS, th.STONE_PALE, 0x5C4A84)[i], 10)
    return s


def stand():
    """A wooden body to hang armour on."""
    s = turned(Shape(), (0, 0, 0), [(0.95, 0), (0.95, 0.16), (0.3, 0.34), (0.13, 0.5), (0.13, 2.3)], OAK_DARK, 10)
    turned(s, (0, 0, 0), [(0.42, 2.2), (0.5, 2.6), (0.42, 3.0), (0.62, 3.7), (0.5, 4.05), (0.15, 4.2), (0.15, 4.45)], OAK, 10, squash=0.7)
    return s


def bins():
    """Six slanted boxes in two rows, for bread, fruit and roots."""
    s = Shape()
    for x in (-2.0, 0, 2.0):
        for y, z in ((1.0, 0.75), (2.0, -0.65)):
            one = Shape()
            block(one, (0, 0, 0), (1.9, 0.12, 1.35), OAK_DARK, 0.03)
            for a in (-0.9, 0.9):
                block(one, (a, 0, 0), (0.12, 0.6, 1.35), tone(OAK_LIGHT), 0.03)
            for b in (-0.62, 0.62):
                block(one, (0, 0, b), (1.9, 0.6 if b < 0 else 0.4, 0.12), tone(OAK_LIGHT), 0.03)
            put(s, one, (x, y, z), 0, 16)
    for x in (-3.0, -1, 1, 3.0):
        for z, high in ((1.2, 1.0), (-1.2, 2.3)):
            block(s, (x * 0.97, 0, z), (0.2, high, 0.2), OAK_DARK, 0.03)
    return s


def awning(a, wide=11.6):
    """Heavy dark cloth on two iron arms, torn to long points at the edge, one darker band across it."""
    s, n = Shape(), 9
    w = wide / n
    for i in range(n):
        x0, x1 = -wide / 2 + i * w, -wide / 2 + (i + 1) * w
        line = [(0, 0), (1.3, -0.5), (2.7, -1.25), (3.9, -2.15)]
        for k, ((z0, y0), (z1, y1)) in enumerate(zip(line, line[1:])):
            c = shade(a, 0.62 if i % 2 else 0.7) if k != 1 else shade(a, 0.4)
            s.poly([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], [(3, 2, 1, 0), (0, 1, 2, 3)], [tone(c, 0.03), shade(c, 0.6)])
        z, y = line[-1]
        long = (1.7, 1.0, 1.35)[i % 3]
        s.poly([(x0, y, z), (x1, y, z), (x0 + w * (0.35 + 0.3 * (i % 2)), y - long, z + 0.08)], [(0, 2, 1), (0, 1, 2)], [shade(a, 0.66), shade(a, 0.45)])
    for x in (-wide / 2 + 0.1, wide / 2 - 0.1):
        th.pole(s, (x, -2.6, 0.1), (x, -2.2, 3.85), 0.09, IRON, 5), th.pole(s, (x, -0.1, 0.1), (x, -2.2, 3.85), 0.08, IRON, 5)
        s.hull([(x + q, -2.2 + r, 3.9) for q, r in ((-0.2, 0), (0.2, 0), (0, 0.2), (0, -0.2))] + [(x, -1.7, 5.1)], IRON)
    th.pole(s, (-wide / 2, -2.2, 3.88), (wide / 2, -2.2, 3.88), 0.09, IRON, 5)
    return s


# ---------------------------------------------------------------- stand-ins for goods, at the size a player would hold
def cuirass():
    s = turned(Shape(), (0, 0, 0), [(0.62, 0), (0.7, 0.25), (0.52, 0.7), (0.8, 1.45), (0.68, 1.85), (0.3, 2.0)], lambda i, k: (BRASS, 0x7E8798, 0x8D96A6, 0x99A2B2, BRASS)[i], 10, squash=0.72)
    for x in (-1, 1):
        turned(s, (x * 0.85, 1.45, 0), [(0.34, -0.3), (0.42, 0), (0.3, 0.28), (0.04, 0.42)], lambda i, k: (0x7E8798, 0x99A2B2, BRASS)[i], 8)
    return put(s, star(0.4, (GOLD, PALE), 4, 0.4, 0.12, flat=False), (0, 1.25, 0.56))


def flask(c=0xB8506E):
    s = turned(Shape(), (0, 0, 0), [(0.2, 0), (0.42, 0.18), (0.44, 0.45), (0.14, 0.8), (0.14, 1.0), (0.2, 1.03), (0.2, 1.1)], lambda i, k: (shade(c, 0.8), c, shade(c, 1.25), 0xC9D0DC, 0xC9D0DC, BRASS)[i], 9)
    return turned(s, (0, 1.08, 0), [(0.12, 0), (0.15, 0.2)], OAK_LIGHT, 7)


def scroll():
    s = turned(Shape(), (-0.55, 0.2, 0), [(0.19, 0), (0.19, 1.1)], 0xE9D9B0, 9, roll=-90)
    for x in (-0.72, 0.55):
        turned(s, (x, 0.2, 0), [(0.1, 0), (0.12, 0.08), (0.05, 0.17)], BRASS, 7, roll=-90)
    return turned(s, (-0.08, 0.2, 0), [(0.215, 0), (0.215, 0.16)], 0x9C3F52, 9, roll=-90)


def trinket():
    s = block(Shape(), (0, 0, 0), (0.8, 0.26, 0.6), 0x5C3F7C, 0.1)
    pts = [(math.sin(t) * 0.3, 0.52 + math.cos(t) * 0.3, 0) for t in np.linspace(0, 2 * math.pi, 13)]
    for a, b in zip(pts, pts[1:]):
        th.pole(s, a, b, 0.055, BRASS, 5)
    return s.hull([(x, 0.98 + y, z) for x, y, z in ((-0.17, 0, 0), (0.17, 0, 0), (0, 0, 0.17), (0, 0, -0.17), (0, 0.2, 0), (0, -0.22, 0))], 0x4FA3B5)


def apples():
    s = Shape()
    for k in range(7):
        a, y = k * 1.05, 0.2 if k < 6 else 0.46
        r = 0.42 if k < 6 else 0
        turned(s, (math.sin(a) * r, y - 0.2, math.cos(a) * r), [(0.08, 0.02), (0.21, 0.14), (0.2, 0.28), (0.06, 0.36)], tone((0xA8403C, 0xC58A3A, 0x86A352)[k % 3], 0.06), 7)
    return s


GOODS = dict(SWORD=lambda: sword(Shape()), AXE=lambda: axe(Shape()), SHIELD=lambda: shield(Shape()), HELMET=lambda: helmet(Shape()), CUIRASS=cuirass, FLASK=flask, FLASK_GREEN=lambda: flask(0x5E9A62), FLASK_GOLD=lambda: flask(0xC79A3F),
             LOAF=lambda: loaf(loaf(Shape(), (-0.1, 0, -0.25), 6), (0.1, 0, 0.3), -8), APPLES=apples, SCROLL=scroll, TRINKET=trinket)


# ---------------------------------------------------------------- signs
def saw(s, z):
    plate(s, [(-3, -0.4), (1.7, -1.2), (1.7, 1.3), (-3, 0.6)], (z, z + 0.35), PALE)
    for k in range(6):
        x = -2.9 + k * 0.78
        plate(s, [(x, -0.35 - k * 0.13), (x + 0.7, -0.45 - k * 0.13), (x + 0.2, -1.2 - k * 0.13)], (z, z + 0.35), PALE)
    for p in ([(1.5, -1.4), (2.1, -1.4), (2.1, 1.6), (1.5, 1.6)], [(3, -1.4), (3.6, -1.4), (3.6, 1.6), (3, 1.6)], [(1.5, 1.2), (3.6, 1.2), (3.6, 1.8), (1.5, 1.8)], [(1.5, -1.6), (3.6, -1.6), (3.6, -1), (1.5, -1)]):
        plate(s, p, (z, z + 0.5), GOLD)


def pick(s, z):
    plate(s, [(-0.35, -3.2), (0.35, -3.2), (0.35, 2.4), (-0.35, 2.4)], (z, z + 0.4), WOOD)
    for q in (-1, 1):
        plate(s, [(0, 2.9), (0, 1.9), (q * 1.8, 2.3), (q * 1.8, 1.5), (q * 3.4, 0.4)], (z, z + 0.6), PALE)


def hide(s, z):
    plate(s, [(-1.3, 1.6), (1.3, 1.6), (1.6, -1), (-1.6, -1)], (z, z + 0.4), 0xB07A4C)
    for q in (-1, 1):
        plate(s, [(q * 1, 1.6), (q * 1.3, 0.3), (q * 3.1, 2.6), (q * 2.3, 3.1)], (z, z + 0.4), 0xB07A4C)
        plate(s, [(q * 1.5, -1), (q * 0.5, -1), (q * 2.8, -2.6), (q * 2, -3)], (z, z + 0.4), 0xB07A4C)
    plate(s, [(-0.7, 1.5), (0.7, 1.5), (0.45, 3), (-0.45, 3)], (z, z + 0.4), 0xB07A4C)


def pot(s, z):
    plate(s, [(-1.1, -3), (1.1, -3), (2.3, -0.7), (-2.3, -0.7), (1.9, 0.9), (-1.9, 0.9), (0.9, 1.7), (-0.9, 1.7)], (z, z + 0.45), 0xC98A6B)
    plate(s, [(-0.75, 1.6), (0.75, 1.6), (1.5, 2.9), (-1.5, 2.9)], (z, z + 0.4), 0xC98A6B)
    plate(s, [(-2.3, -0.5), (2.3, -0.5), (2.15, 0.1), (-2.15, 0.1)], (z, z + 0.6), GOLD)


def spool(s, z):
    for y in (-3, 2.2):
        plate(s, [(-1.9, y), (1.9, y), (1.9, y + 0.8), (-1.9, y + 0.8)], (z, z + 0.5), GOLD)
    for k in range(4):
        plate(s, [(-1.4, -1.9 + k), (1.4, -1.6 + k), (1.4, -0.9 + k), (-1.4, -1.2 + k)], (z, z + 0.4), ROSE)


def horse_shoe(s, z):
    pts = [(math.sin(t) * 2.4, math.cos(t) * 2.7) for t in np.linspace(-2.5, 2.5, 11)]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        plate(s, [(a, b), (c, d), (c * 0.62, d * 0.62), (a * 0.62, b * 0.62)], (z, z + 0.5), PALE)


def ear(s, z):
    plate(s, [(-0.15, -3.4), (0.15, -3.4), (0.15, 2), (-0.15, 2)], (z, z + 0.3), GOLD)
    for k in range(5):
        for q in (-1, 1):
            plate(s, [(0, -0.6 + k * 0.8), (q * 1.1, 0.2 + k * 0.8), (q * 0.9, 1.0 + k * 0.8), (0, 0.4 + k * 0.8)], (z + 0.1, z + 0.5), STRAW)


def box_sign(s, z):
    plate(s, [(-2.4, -2.2), (2.4, -2.2), (2.4, 2.2), (-2.4, 2.2)], (z, z + 0.3), WOOD)
    for a in ([(-2.4, -2.2), (2.4, -2.2), (2.4, -1.6), (-2.4, -1.6)], [(-2.4, 1.6), (2.4, 1.6), (2.4, 2.2), (-2.4, 2.2)], [(-2.4, -1.6), (-1.7, -1.6), (2.4, 1.6), (1.7, 1.6)]):
        plate(s, a, (z, z + 0.5), GOLD)


def mug_sign(s, z):
    plate(s, [(-1.8, -2.6), (1.2, -2.6), (1.4, 1.4), (-2.0, 1.4)], (z, z + 0.4), WOOD)
    for x in (-1.5, 0.9):
        plate(s, [(x - 0.2, -2.6), (x + 0.2, -2.6), (x + 0.2, 1.4), (x - 0.2, 1.4)], (z, z + 0.55), GOLD)
    for x, r in ((-1.4, 0.8), (-0.2, 1.0), (0.9, 0.8)):
        plate(s, disc(r, (x, 1.8), 8), (z, z + 0.6), PALE)
    for p in ([(1.2, 0.6), (2.6, 0.6), (2.6, 0), (1.2, 0)], [(2.1, 0), (2.7, 0), (2.7, -1.6), (2.1, -1.6)], [(1.2, -1.2), (2.7, -1.2), (2.7, -1.8), (1.2, -1.8)]):
        plate(s, p, (z, z + 0.45), GOLD)


FIGURES = dict(WEAPONS=draw_sword, ARMOUR=draw_shield, POTIONS=draw_flask, FOOD=draw_loaf, MAPS=draw_map, TRINKETS=draw_ring, INN=mug_sign, CARPENTER=saw, MASON=pick, TANNER=hide, POTTER=pot, WEAVER=spool, STABLES=horse_shoe, GRANARY=ear, STOREHOUSE=box_sign)


def sign_board(draw):
    """A round board on two chains, the same on both sides. It hangs from y = 0, across the street, so people see it coming."""
    s = Shape()
    ring = np.array(disc(1.45, (0, -2.1), 14))
    s.hull([(0.11 * q, y, -x) for x, y in ring for q in (-1, 1)], 0x4A3A5E)
    for (a, b), (c, d) in zip(ring, np.roll(ring, -1, 0)):
        th.pole(s, (0, b, -a), (0, d, -c), 0.13, BRASS, 5)
    for z in (-0.8, 0.8):
        th.pole(s, (0, 0, z), (0, -0.92, z), 0.045, IRON, 4)
    for yaw in (90, -90):
        one = Shape()
        draw(one, 0.0)
        flat = Shape().poly([(x * 0.32, y * 0.32, z * 0.32) for x, y, z in one.verts], one.faces, one.colors)
        put(s, flat, (0.11 if yaw > 0 else -0.11, -2.1, 0), yaw)
    return s


def sign_arm():
    """Out from the wall at y = 0; the board hangs 2.3 before it."""
    s = Shape()
    th.slip(s, -0.24, 0.24, -1.5, 0.5, 0, 0.14, IRON, 0.05)
    th.pole(s, (0, 0.1, 0.1), (0, 0.1, 3.7), 0.09, IRON, 5)
    th.pole(s, (0, -1.2, 0.1), (0, 0.1, 2.3), 0.07, IRON, 5)
    return turned(s, (0, 0.1, 3.6), [(0.07, 0), (0.17, 0.12), (0.03, 0.4)], BRASS, 6, pitch=90)


# ---------------------------------------------------------------- the shops' own rooms
def mirror(s):
    s.verts, s.faces = [(-x, y, z) for x, y, z in s.verts], [f[::-1] for f in s.faces]
    return s


def hatch(s, x, z, top=GROUND - 0.75):
    """Where a stair goes through the ceiling: a framed trapdoor, shut."""
    block(s, (x, top - 0.16, z), (3.4, 0.2, 4.2), OAK_DARK, 0.05)
    for k in range(4):
        block(s, (x - 1.2 + k * 0.8, top - 0.24, z), (0.74, 0.14, 3.6), tone(OAK), 0.03)
    turned(s, (x, top - 0.36, z + 1.2), [(0.16, 0), (0.16, 0.06)], BRASS, 8)


def shop_room(name):
    """What is in a shop besides its stands: solid things, light. Drawn with the counter on the left, seen from the street."""
    s, body, g = Shape(), Shape(), Shape()
    stairs(body, s, 10.2, 2.4, 2.6, GROUND - 0.7)
    hatch(s, 10.2, -7.4)
    rug(s, (3.0, 0.07, 1.6), 6.0, 7.6, {"Weapons": (0x7B3F4E, 0x4B3A4E, 0xC79C54), "Armour": (0x3F6472, 0x38425E, 0xC79C54), "Potions": (0x4F6B52, 0x3A4A56, 0xC79C54)}.get(name, (0x5C4A84, 0x7B4C6E, 0xC79C54)))
    stool(s, (-9.6, 0, 3.8))
    for a, b in ((-5.2, 3.6), (3.4, -3.4)):
        lantern(s, g, (a, 7.5, b), 1.15)
    if name == "Weapons":
        put(s, wheel(0.95), (-10.0, 1.7, -0.6), 90)
        for a in (-0.5, 0.5):
            block(s, (-10.0 + a, 0, -0.6), (0.2, 1.8, 0.5), OAK_DARK, 0.04)
        barrel(s, (6.0, 0, -9.2), 0.95)
        for k in range(5):  # staves and spears stood in the cask
            th.pole(s, (6.0 + 0.4 * math.sin(k * 1.3), 1.4, -9.2 + 0.4 * math.cos(k * 1.3)), (6.0 + 0.8 * math.sin(k * 1.3), 6.6 - 0.3 * k, -9.2 + 0.7 * math.cos(k * 1.3)), 0.075, OAK_LIGHT, 5, 0.05)
    elif name == "Armour":
        workbench(s, (-10.2, 0, -1.6), 5.0, 90)
        crate(s, (5.8, 0, -9.0), 2.0, 10), chest(s, (6.0, 0, -6.2), -90)
    elif name == "Potions":
        turned(s, (-9.6, 0, -1.4), [(0.4, 0.5), (1.15, 0.9), (1.25, 1.7), (0.95, 2.3), (1.12, 2.5)], IRON, 12)
        turned(g, (-9.6, 2.3, -1.4), [(0.98, 0), (0.98, 0.06)], 0x5E9A62, 12)
        for k in range(3):
            block(s, (-9.6 + 0.85 * math.sin(k * 2.1), 0, -1.4 + 0.85 * math.cos(k * 2.1)), (0.2, 0.9, 0.2), IRON, 0.03)
        for k in range(9):  # bundles of herbs on a line
            x = -9.4 + k * 1.35
            turned(s, (x, 7.4 + 0.2 * (k % 2), -5.6), [(0.04, 1.3), (0.1, 0.9), (0.34, 0.25), (0.12, 0)], tone((0x5E8450, 0x8AA653, 0x8C7BA8)[k % 3], 0.08), 6)
        th.pole(s, (-10.6, 8.75, -5.6), (2.6, 8.75, -5.6), 0.07, 0xBFA473, 4)
        table(s, (5.6, 0, -8.6), 3.0, 2.2), bottle_row(s, 4.6, 6.6, 2.2, -8.6)
    elif name == "Food":
        for k in range(6):
            x = -9.0 + k * 1.9
            turned(s, (x, 6.6 - 0.25 * (k % 2), -5.8), [(0.1, 0), (0.46, 0.45), (0.5, 1.0), (0.2, 1.6), (0.08, 1.8)], tone(0x9A4E42 if k % 2 else 0xC7A86C, 0.06), 8)
            th.pole(s, (x, 8.2, -5.8), (x, 9.6, -5.8), 0.04, 0xBFA473, 4)
        for k in range(3):
            barrel(s, (5.9 - 0.1 * k, 0, -9.0 + k * 2.3), 0.95)
        sack(s, (-10.4, 0, -0.6)), sack(s, (-10.2, 0, 1.0), 0.8), basket(s, (-9.2, 0, -1.8), inside=0xA8403C)
        turned(s, (-9.6, 0, -4.2), [(0.7, 0), (0.7, 0.8), (0.95, 0.95), (0.95, 1.2)], 0xE3D6A8, 12)  # rounds of cheese
        turned(s, (-9.6, 1.2, -4.2), [(0.7, 0), (0.74, 0.1), (0.74, 0.5), (0.68, 0.55)], 0xC98F3E, 12)
    elif name == "Maps":
        block(s, (-9.6, 2.2, -1.2), (2.6, 0.2, 5.4), OAK, 0.05)
        for z in (-3.4, 1.0):
            block(s, (-9.6, 0, z), (2.2, 2.2, 0.3), OAK_DARK, 0.05)
        for k in range(3):
            s.poly([(-10.6 + 0.2 * k, 2.42 + 0.02 * k, -3.4 + k), (-8.6, 2.42 + 0.02 * k, -3.2 + k), (-8.7, 2.42 + 0.02 * k, -1.4 + k), (-10.7, 2.42 + 0.02 * k, -1.6 + k)], [(3, 2, 1, 0)], tone(0xE3D2A6, 0.05))
        candle(s, g, (-9.0, 2.42, 1.0))
        turned(s, (5.9, 0, -8.8), [(0.9, 0), (0.9, 0.2), (0.2, 0.5), (0.2, 1.7), (0.5, 1.9)], OAK_DARK, 10)
        turned(s, (5.9, 2.0, -8.8), [(1.32 * math.sin(t), 1.32 - 1.32 * math.cos(t)) for t in np.linspace(0.12, math.pi - 0.12, 9)], lambda i, k: tone((0x3F7480, 0x7F9A5E, 0xC7B27A)[(i * 5 + k * 3 + k // 3) % 7 % 3], 0.05), 14, yaw=20)  # the known world, which is not the whole of it
    else:
        table(s, (-9.7, 0, -1.4), 2.4, 4.0), stool(s, (-7.7, 0, -1.4)), candle(s, g, (-9.9, 2.2, -2.6))
        for k in range(5):
            turned(s, (-9.6 + 0.2 * (k % 2), 2.2, -0.9 + k * 0.4), [(0.05, 0), (0.12, 0.06), (0.05, 0.14)], (BRASS, 0x8E4F7C, 0x4FA3B5)[k % 3], 6)
        chest(s, (5.8, 0, -9.2)), chest(s, (5.9, 0, -6.6), -90)
        th.pole(s, (-3, 9.5, -2), (-3, 7.9, -2), 0.04, BRASS, 4)
        for k in range(8):  # a wheel of small bells
            t = k * math.pi / 4
            th.pole(s, (-3, 7.9, -2), (-3 + 1.2 * math.sin(t), 7.8, -2 + 1.2 * math.cos(t)), 0.035, BRASS, 4)
            turned(s, (-3 + 1.2 * math.sin(t), 7.3 - 0.2 * (k % 2), -2 + 1.2 * math.cos(t)), [(0.17, 0), (0.12, 0.2), (0.03, 0.42)], (BRASS, 0xC9D0DC)[k % 2], 6)
    return s, body, g


def bottle_row(s, a, b, y, z):
    for k, x in enumerate(np.linspace(a, b, 5)):
        bottle(s, (x, y, z + 0.3 * (-1) ** k), 0.7 + 0.2 * (k % 3), (0x7FA05A, 0xB98A3F, 0x7C6BC0, 0x9C5A48, 0x3F7F86)[k])


# ---------------------------------------------------------------- workshops: solid things, light, and the one thing in each that is not as it should be
def trestle(s, x, z, yaw=0, high=2.2, wide=3.0):
    one = Shape()
    block(one, (0, high - 0.3, 0), (wide, 0.3, 0.45), OAK, 0.05)
    for a in (-1, 1):
        for b in (-1, 1):
            th.pole(one, (a * (wide / 2 - 0.3), high - 0.2, 0), (a * (wide / 2 - 0.1), 0, b * 0.8), 0.11, OAK_DARK, 5)
    put(s, one, (x, 0, z), yaw)


def carpenter():
    s, body, g, odd = Shape(), Shape(), Shape(), Shape()
    workbench(s, (-9.4, 0, -4.0), 7.0, 0), tool_board(s, (-14.2, 0, 2.8), 5.4, 90), workbench(s, (-13.4, 0, 3.0), 5.6, 90)
    trestle(s, -5.4, 2.6, 90), trestle(s, 0.2, 2.6, 90)
    for k in range(3):
        block(s, (-2.6, 2.2 + 0.02 * k, 2.0 + 0.62 * k), (8.4, 0.2, 0.58), tone(OAK_LIGHT), 0.03)
    for k in range(9):  # boards against the back wall
        put(s, block(Shape(), (0, 0, 0), (0.95, 8.4 - (k * 7) % 4 * 0.7, 0.18), tone((OAK, OAK_LIGHT, 0x9C7A52)[k % 3], 0.08), 0.04), (-3.6 + k * 1.02, 0, -9.2 + 0.1 * (k % 2)), 0, -7)
    logs(s, (10.6, 0, -8.4), 4, 5.0, 0.42, 90)
    heap(s, (-7.0, 0, 0.2), 2.4, 0.5, 1.8, 0xD9B98A, 40, 0.3, 4), heap(s, (-1.6, 0, 4.4), 1.8, 0.35, 1.4, 0xD9B98A, 26, 0.28, 5)
    table(s, (9.6, 0, -2.4), 4.2, 2.4), chair(s, (12.8, 0, 0.4), -120), chair(s, (11.0, 0, 1.8), 200)
    put(s, wheel_of_wood(), (13.6, 1.75, -3.6), -78)
    bucket(s, (-11.8, 0, -0.6)), crate(s, (13.0, 0, 5.4), 2.0, 8), stool(s, (-9.0, 0, -1.8))
    chair_apart(odd)
    for a, b in ((-8, 1.2), (6, 0.6)):
        lantern(s, g, (a, 7.6, b), 1.15)
    return s, body, g, odd, (4.6, 3.6, -3.4)


def chair_apart(s):
    """A chair that has not been put together yet, and waits in the air as if it had."""
    block(s, (0, 0.0, 0), (1.7, 0.18, 1.6), OAK, 0.05)
    for a in (-1, 1):
        for b in (-1, 1):
            th.pole(s, (a * 0.7, -0.35, b * 0.62), (a * 0.85, -1.75, b * 0.8), 0.1, OAK_LIGHT, 6, 0.08)
        th.pole(s, (a * 0.72, 0.5, -0.85), (a * 0.82, 2.5, -1.15), 0.1, OAK_LIGHT, 6)
    for y in (1.25, 1.9, 2.6):
        block(s, (0, y, -1.3 - 0.1 * y), (1.35, 0.34, 0.12), tone(OAK), 0.04)


def wheel_of_wood(r=1.7):
    s, n = Shape(), 12
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        s.hull([(math.sin(t) * q, math.cos(t) * q, z) for t in (a + 0.02, b - 0.02) for q in (r - 0.28, r) for z in (-0.17, 0.17)], tone(OAK, 0.07))
        s.hull([(math.sin(t) * q, math.cos(t) * q, z) for t in (a, b) for q in (r, r + 0.07) for z in (-0.14, 0.14)], IRON)
        if k % 2 == 0:
            th.pole(s, (math.sin(a) * 0.3, math.cos(a) * 0.3, 0), (math.sin(a) * (r - 0.25), math.cos(a) * (r - 0.25), 0), 0.11, OAK_LIGHT, 6, 0.08)
    turned(s, (0, 0, -0.35), [(0.3, 0), (0.36, 0.1), (0.36, 0.6), (0.24, 0.7)], OAK_DARK, 10, pitch=90)
    return s


def mason():
    s, body, g, odd = Shape(), Shape(), Shape(), Shape()
    turned(s, (-6.4, 0, 1.4), [(2.0, 0), (2.0, 0.3), (0.8, 0.5), (0.8, 1.0), (1.7, 1.2), (1.7, 1.45)], lambda i, k: tone((OAK_DARK, IRON, OAK, OAK_DARK, OAK)[i], 0.06), 12)
    c = 0xC9C2D2  # a lion's worth of stone, the head still inside it
    block(body, (-6.4, 1.45, 1.4), (2.5, 1.5, 2.1), tone(c), 0.14, yaw=14)
    turned(s, (-6.4, 2.95, 1.4), [(0.95, 0), (0.8, 0.8), (0.55, 1.5), (0.82, 2.2), (0.62, 2.6), (0.24, 2.8), (0.24, 3.0)], tone(c), 12, squash=0.7)
    s.rock((-6.4, 6.3, 1.4), (1.1, 1.25, 1.1), tone(c), 3, 16)
    for a in (-1, 1):
        s.rock((-6.4 + a * 0.95, 4.9, 1.4), (0.6, 0.9, 0.7), tone(c), 5 + a, 12)
    for k, (x, z, n) in enumerate(((-12.6, -8.4, 3), (-9.8, -8.8, 2), (-12.8, -5.2, 2), (-6.8, -9.0, 1))):
        for i in range(n):
            block(body, (x + 0.12 * i, i * 1.42, z), (2.5, 1.38, 2.1), tone((0x9A93AE, 0xB3ABC2, 0xA79FBC)[(k + i) % 3], 0.06), 0.1, yaw=5 * k - 4 * i)
    workbench(s, (-13.3, 0, 3.4), 5.4, 90, vise=False), tool_board(s, (-14.2, 0, 3.4), 5.0, 90)
    heap(s, (-3.8, 0, 3.0), 2.4, 0.5, 1.8, 0xB3ABC2, 34, 0.36, 8), bucket(s, (-9.6, 0, 3.6))
    # An arch stands finished on its frame, but for the keystone.
    line = arch_line(2.4, 3.6, 2.4, 4, 0.3)
    outer = arch_line(3.5, 3.6, 3.5, 4, 0.3)
    for side in (-1, 1):
        for k in range(3):
            block(body, (6.4 + side * 2.95, k * 1.2, -5.6), (1.1, 1.17, 1.5), tone(c, 0.05), 0.08)
    for k in range(8):
        if k in (3, 4):
            continue
        a, b, p, q = line[k], line[k + 1], outer[k + 1], outer[k]
        m = np.mean([a, b, p, q], 0)
        body.hull([(6.4 + m[0] + (x - m[0]) * 0.96, m[1] + (y - m[1]) * 0.96, -5.6 + z) for x, y in (a, b, p, q) for z in (-0.72, 0.72)], tone(c, 0.05))
    odd.hull([(x, y, z) for x, y in ((-0.6, -0.5), (0.6, -0.5), (0.95, 0.8), (-0.95, 0.8)) for z in (-0.75, 0.75)], GOLD)
    for x in (4.6, 8.2):
        th.pole(s, (x, 0, -5.6), (x, 3.7, -5.6), 0.16, OAK, 5)
    crate(s, (12.6, 0, -8.6), 2.2, 12), barrel(s, (13.2, 0, -5.8)), sack(s, (12.8, 0, 4.6)), sack(s, (13.4, 0, 6.2), 0.8), table(s, (10.6, 0, 1.2), 3.6, 2.4), stool(s, (8.6, 0, 1.8))
    s.poly([(9.2, 2.23, 0.3), (12.0, 2.23, 0.5), (11.8, 2.23, 2.1), (9.0, 2.23, 1.9)], [(3, 2, 1, 0)], 0xD9CDAA)
    for a, b in ((-8, 1.6), (6, 0.6)):
        lantern(s, g, (a, 7.6, b), 1.15)
    return s, body, g, odd, (6.4, 7.6, -5.6)


def tanner():
    s, body, g, odd = Shape(), Shape(), Shape(), Shape()
    skin = [(-1.2, 1.9), (0, 1.6), (1.2, 1.9), (1.0, 0.8), (1.45, -0.3), (1.2, -1.7), (0.35, -1.35), (0, -1.9), (-0.35, -1.35), (-1.2, -1.7), (-1.45, -0.3), (-1.0, 0.8)]

    def stretched(x, z, yaw, c):
        one = Shape()
        for a in (-1.9, 1.9):
            th.pole(one, (a, 0, 0), (a * 0.97, 5.6, -0.7), 0.15, OAK_DARK, 6)
        for y in (0.9, 5.3):
            th.pole(one, (-2.1, y, -0.12 * y), (2.1, y, -0.12 * y), 0.12, OAK, 6)
        th.pole(one, (0, 5.2, -0.65), (0, 0, -2.4), 0.12, OAK_DARK, 5)
        flat = [(a, 3.1 + b * 0.98, -0.12 * (3.1 + b) + 0.05) for a, b in skin]
        for d, q in ((0, 1.0), (0.06, 1.14)):
            m = (0, 3.1, -0.372 + d)
            pts = [m] + [(a * (1 if d == 0 else 0.7), 3.1 + (b - 3.1) * (1 if d == 0 else 0.7), z0 + d) for a, b, z0 in flat]
            one.poly(pts, [f for i in range(12) for f in ((0, 1 + (i + 1) % 12, 1 + i), (0, 1 + i, 1 + (i + 1) % 12))], tone(shade(c, q), 0.03))
        for a, b, z0 in flat:
            th.pole(one, (a, b, z0), (a * 1.9 / max(abs(a), 0.6) if abs(a) > 0.6 else a, b if abs(a) > 0.6 else (5.3 if b > 3 else 0.9), z0), 0.03, 0xD9CDAA, 3)
        put(s, one, (x, 0, z), yaw)
    stretched(-9.6, 1.0, 20, 0xB07A4C), stretched(-3.8, 0.4, -14, 0x8A5A3A), stretched(10.8, -0.6, -34, 0xC79A6A)
    for x, c in ((-12.6, 0x3F7480), (-9.2, 0x9C4A5E), (-5.8, 0x8A5A2E)):
        barrel(s, (x, 0, -8.6), 1.4, 2.6, inside=c)
        th.pole(s, (x + 0.4, 1.4, -8.4), (x + 1.1, 4.6, -7.4), 0.09, OAK_LIGHT, 5)
    th.pole(s, (-3.4, 8.4, -8.8), (6.6, 8.4, -8.8), 0.12, OAK_DARK, 6)
    for k in range(5):  # finished leather over a beam
        c, x, low = tone((0x8A5A3A, 0x3F7480, 0xB07A4C, 0x9C4A5E, 0x6E3F2C)[k], 0.05), -2.4 + k * 2.0, 3.6 + 0.6 * (k % 2)
        for z in (-0.18, 0.18):
            s.poly([(x - 0.8, 8.5, -8.8 + z * 0.4), (x + 0.8, 8.5, -8.8 + z * 0.4), (x + 0.9, low, -8.8 + z * 2), (x, low - 0.5, -8.8 + z * 2.4), (x - 0.85, low + 0.2, -8.8 + z * 2)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], shade(c, 1 if z > 0 else 0.85))
    logs(s, (12.0, 0, -8.6), 3, 3.0, 0.36, 90), table(s, (4.4, 0, -3.8), 4.6, 2.6), stool(s, (4.4, 0, -1.6)), bucket(s, (-11.6, 0, 4.8)), crate(s, (13.2, 0, 5.4), 2.0, -8)
    for k in range(3):
        block(s, (3.2 + 0.1 * k, 2.2 + 0.16 * k, -3.8), (1.5, 0.15, 1.8), tone((0x8A5A3A, 0xB07A4C, 0x6E3F2C)[k]), 0.04, yaw=5 * k)
    pts = [(a * 0.9, b * 0.9, 0.18 * math.sin(i * 1.7)) for i, (a, b) in enumerate(skin)]
    odd.poly([(0, 0, 0.1)] + pts, [f for i in range(12) for f in ((0, 1 + (i + 1) % 12, 1 + i), (0, 1 + i, 1 + (i + 1) % 12))], [shade(0x4FA3B5, 0.8 + 0.06 * (i % 4)) for i in range(12) for _ in (0, 1)])
    for a, b in ((-6.6, 3.4), (6, 1.6)):
        lantern(s, g, (a, 7.6, b), 1.15)
    return s, body, g, odd, (5.4, 6.0, -5.6)


def vase(s, at, k, c):
    turned(s, at, [(0.3 * k, 0), (0.55 * k, 0.45 * k), (0.62 * k, 0.9 * k), (0.28 * k, 1.4 * k), (0.4 * k, 1.62 * k)], lambda i, j: (c, shade(c, 1.12), BRASS if k > 0.9 else shade(c, 0.9), shade(c, 0.85))[i], 9)


def potter():
    s, body, g, odd = Shape(), Shape(), Shape(), Shape()
    q = np.random.default_rng(3)
    rings = [(3.4, 0), (3.4, 1.4), (3.3, 3.2), (2.7, 4.8), (1.7, 6.0), (1.0, 6.6), (0.9, 9.6)]
    turned(body, (-9.4, 0, -5.4), rings, 0x8E5B4C, 14)
    for (r0, y0), (r1, y1) in zip(rings, rings[1:]):  # brick by brick
        n = max(1, round(math.hypot(r1 - r0, y1 - y0) / 0.62))
        for i in range(n):
            a, b = i / n, (i + 1) / n
            count = max(8, round(2 * math.pi * r0 / 1.15))
            for j in range(count):
                t0, t1 = (2 * math.pi * (j + 0.5 * (i % 2) + e) / count for e in (0.03, 0.97))
                if math.cos((t0 + t1) / 2 - 0.5) > 0.88 and y0 + (y1 - y0) * a < 3.0:
                    continue
                p = [(r0 + (r1 - r0) * a, y0 + (y1 - y0) * a + 0.02), (r0 + (r1 - r0) * b, y0 + (y1 - y0) * b - 0.02)]
                pts = [(-9.4 + math.sin(t) * (r + d), y, -5.4 + math.cos(t) * (r + d)) for r, y in p for t in (t0, t1) for d in (0.0, 0.16)]
                s.hull(pts, tone((0xB0705A, 0xA0624E, 0xC08468)[int(q.integers(3))], 0.06))
    a = 0.5
    mouth = Shape()
    th.surround(mouth, 0, 0.5, 2.0, 1.3, 0.9, 0, 0xC9C2D2, BRASS, 0.5, 0.35)
    put(s, mouth, (-9.4 + math.sin(a) * 3.32, 0, -5.4 + math.cos(a) * 3.32), math.degrees(a))
    fire = Shape().poly([(-1, 0.5, 0), (1, 0.5, 0), (1, 1.8, 0), (0.6, 2.4, 0), (0, 2.7, 0), (-0.6, 2.4, 0), (-1, 1.8, 0)], [(0, 1, 2, 3, 4, 5, 6)], 0xD2571A)
    put(g, fire, (-9.4 + math.sin(a) * 3.36, 0, -5.4 + math.cos(a) * 3.36), math.degrees(a))
    logs(s, (-13.2, 0, 1.8), 3, 2.6, 0.26, 0)
    turned(s, (-3.4, 0, 2.6), [(1.3, 0), (1.3, 0.35), (0.22, 0.5), (0.22, 1.9), (0.95, 2.05), (0.95, 2.25)], lambda i, k: (0x9A948C, 0x9A948C, OAK_DARK, OAK, OAK)[i], 14)
    stool(s, (-3.4, 0, 0.2)), bucket(s, (-5.4, 0, 3.2), inside=0x8FA3B0)
    vase(odd, (0, 0, 0), 1.25, 0xB98068)
    shelves(s, (1.8, 0, -9.7), 6.0, 7.2, 1.1, fill=False), shelves(s, (8.4, 0, -9.7), 6.0, 7.2, 1.1, fill=False)
    for m, x0 in enumerate((1.8, 8.4)):
        for r in range(4):
            for c in range(4):
                vase(s, (x0 - 2.1 + c * 1.4 + q.uniform(-0.1, 0.1), 0.35 + r * 6.3 / 3.6 + 0.14, -9.65), q.uniform(0.55, 0.8), (0x3F7480, 0xB98068, 0x6D559A, 0xD9CDBA, 0x9C4A5E)[int(q.integers(5))])
    heap(s, (12.8, 0, 3.6), 2.8, 1.1, 2.4, 0xA87866, 24, 0.7, 6), table(s, (8.6, 0, -1.8), 4.6, 2.4), crate(s, (13.2, 0, -4.8), 2.0, 5)
    for k in range(5):
        vase(s, (6.9 + k * 0.85, 2.2, -1.8 + 0.4 * (-1) ** k), 0.6 + 0.12 * (k % 3), 0xC79A86)
    for a, b in ((-6.4, 3.4), (6, 1.6)):
        lantern(s, g, (a, 7.6, b), 1.15)
    return s, body, g, odd, (-3.4, 2.75, 2.6)


def weaver():
    s, body, g, odd = Shape(), Shape(), Shape(), Shape()
    x0, z0 = -7.0, 0.6
    for x in (-2.9, 2.9):  # the loom
        for z in (-1.7, 1.7):
            block(s, (x0 + x, 0, z0 + z), (0.42, 6.4 if z < 0 else 3.4, 0.42), OAK_DARK, 0.05)
        block(s, (x0 + x, 2.4, z0), (0.36, 0.4, 3.8), OAK, 0.05), block(s, (x0 + x, 0.5, z0), (0.36, 0.4, 3.8), OAK, 0.05)
        th.pole(s, (x0 + x, 6.2, z0 - 1.7), (x0 + x, 3.2, z0 + 1.5), 0.12, OAK, 5)
    for y, z, r in ((2.9, 1.7, 0.3), (6.2, -1.7, 0.34), (1.1, 1.3, 0.42)):
        turned(s, (x0 - 3.1, y, z0 + z), [(r, 0), (r, 6.2)], OAK_LIGHT, 10, roll=-90)
    for k in range(26):  # warp
        x = x0 - 2.4 + k * 0.19
        th.pole(s, (x, 6.5, z0 - 1.6), (x, 3.2, z0 + 0.2), 0.022, 0xE9E0CF, 3)
    for k in range(8):
        c = (0x6D559A, 0x4B467F, BRASS, 0x4B467F, 0x6D559A, 0x9C4A5E, 0xE2D9C6, 0x9C4A5E)[k]
        s.poly([(x0 + a * 2.45, 3.24 - 0.01 * k, z0 + 0.2 + (k + e) * 0.19) for e in (0, 1) for a in (-1, 1)], [(0, 2, 3, 1)], c)
        s.poly([(x0 + a * 2.45, 3.0 - (k + e) * 0.24, z0 + 2.02) for e in (0, 1) for a in (-1, 1)], [(0, 2, 3, 1), (1, 3, 2, 0)], c)
    block(s, (x0, 0, z0 + 3.6), (4.4, 1.35, 1.1), OAK, 0.06)
    put(s, wheel_of_wood(1.35), (3.4, 2.5, 1.4), 60)  # a spinning wheel
    block(s, (3.4, 0.9, 1.4), (0.5, 0.3, 3.4), OAK_DARK, 0.05, yaw=60 + 90)
    for a in (-1, 1):
        th.pole(s, (3.4 + a * 0.35, 1.0, 1.4), (3.4 + a * 0.3, 2.5, 1.4), 0.09, OAK_DARK, 5), th.pole(s, (3.4 + a * 1.3, 1.0, 1.4 - a * 0.6), (3.4 + a * 1.7, 0, 1.4 - a * 0.9), 0.09, OAK_DARK, 5)
    for m, x in enumerate((-10.6, -4.0)):  # bolts of cloth
        shelves(s, (x, 0, -9.7), 6.0, 7.2, 1.2, fill=False)
        for r in range(4):
            for c in range(5):
                turned(s, (x - 2.2 + c * 1.1, 0.35 + r * 6.3 / 3.6 + 0.62, -10.1), [(0.45, 0), (0.47, 0.05), (0.47, 1.1), (0.12, 1.12), (0.12, 1.3)], tone((0x9C4A5E, 0x3F7480, 0x4B467F, 0xC79A4B, 0x6D559A, 0x86A352, 0xE2D9C6)[(m * 3 + r * 2 + c) % 7], 0.05), 9, pitch=90)
    th.pole(s, (1.6, 9.0, -7.2), (13.4, 9.0, -7.2), 0.1, OAK_DARK, 5)
    for k in range(5):  # dyed lengths hung to dry
        x, c, low = 2.8 + k * 2.3, (0x9C4A5E, 0xC79A4B, 0x3F7480, 0x6D559A, 0xE2D9C6)[k], 2.4 + 0.8 * (k % 2)
        pts = [(x + (i / 4 - 0.5) * 1.8, y, -7.2 + 0.16 * math.sin(i * 1.8 + y)) for y in (9.1, 5.8, low) for i in range(5)]
        s.poly(pts, [f for j in (0, 5) for i in range(4) for f in ((j + i, j + 5 + i, j + 6 + i, j + 1 + i), (j + 1 + i, j + 6 + i, j + 5 + i, j + i))], [shade(c, 0.92 + 0.1 * (i % 2)) for _ in (0, 1) for i in range(4) for _ in (0, 1)])
    for k, c in enumerate((0x9C4A5E, 0x3F7480, 0xC79A4B)):
        basket(s, (7.6 + k * 1.9, 0, 0.6 + 0.5 * (k % 2)), 0.8, inside=c)
    table(s, (12.6, 0, 3.6), 2.6, 4.4), stool(s, (10.4, 0, 3.8)), chest(s, (13.2, 0, -2.4), -90)
    odd.hull([(x, y, z) for x, y, z in ((-0.75, 0, 0), (0.75, 0, 0), (-0.3, 0.1, 0.17), (0.3, 0.1, 0.17), (-0.3, 0.1, -0.17), (0.3, 0.1, -0.17), (0, -0.12, 0))], 0xC9973F)
    for a, b in ((-7, 4.4), (6, 3.0)):
        lantern(s, g, (a, 7.6, b), 1.15)
    return s, body, g, odd, (x0 + 0.6, 4.3, z0 + 0.4)


# ---------------------------------------------------------------- storehouses
def stables():
    s, body, g = Shape(), Shape(), Shape()
    for x in (-9.4, -3.6, 3.6, 9.4):  # boxes along the back, a way down the middle
        for k in range(4):
            block(s, (x, 0.2 + k * 0.95, -6.6), (0.22, 0.9, 7.4), tone(OAK), 0.04)
        block(s, (x, 0, -2.8), (0.5, 5.6, 0.5), OAK_DARK, 0.06)
        turned(s, (x, 5.6, -2.8), [(0.2, 0), (0.32, 0.16), (0.05, 0.4)], BRASS, 8)
    for x in (-12.0, -6.5, 6.5, 12.0):
        w = 4.6 if abs(x) > 8 else 5.2
        for k in range(3):
            block(s, (x, 0.5 + k * 1.05, -2.75), (w, 0.5, 0.2), tone(OAK), 0.04)
        put(s, block(Shape(), (0, 0, 0), (math.hypot(w, 2.3), 0.34, 0.14), OAK_DARK, 0.03), (x, 1.55, -2.6), 0, 0, math.degrees(math.atan2(2.3, w)))
        heap(s, (x, 0, -7.0), 3.6, 0.55, 4.6, 0xC9A95C, 40, 0.42, int(x) + 20)
        block(s, (x, 2.0, -10.0), (3.2, 0.2, 1.2), OAK, 0.04), block(s, (x, 2.1, -9.5), (3.2, 0.7, 0.18), OAK_DARK, 0.04)
    for k, (x, y, z) in enumerate(((-12.6, 0, 5.6), (-12.4, 1.9, 5.5), (-10.0, 0, 6.6), (12.4, 0, 6.4))):
        block(s, (x, y, z), (2.7, 1.85, 1.9), tone(0xC9A95C, 0.05), 0.16, yaw=5 * k)
        for a in (-0.7, 0.7):
            block(s, (x + a, y - 0.01, z), (0.09, 1.9, 1.95), 0x8E7440, 0.02, yaw=5 * k)
    block(s, (0, 0, -9.0), (4.6, 1.5, 1.8), OAK, 0.06), block(s, (0, 1.2, -9.0), (4.1, 0.1, 1.3), 0x6E93A8, 0.02)
    for k in range(4):  # tack on the wall
        th.pole(s, (-13.6, 5.2, 0.2 + k * 1.1), (-13.1, 5.4, 0.2 + k * 1.1), 0.06, IRON, 4)
        pts = [(-13.2, 5.3 - 1.3 * math.sin(t), 0.2 + k * 1.1 + 0.38 * math.cos(t)) for t in np.linspace(0, math.pi, 7)]
        for a, b in zip(pts, pts[1:]):
            th.pole(s, a, b, 0.055, 0x6E3F2C, 4)
    bucket(s, (4.8, 0, 0.4)), bucket(s, (-5.2, 0, -0.6), inside=0x6E93A8), barrel(s, (13.2, 0, 1.4))
    th.pole(s, (13.4, 0, 3.4), (14.0, 5.6, 3.6), 0.08, OAK_LIGHT, 5)
    for a in (-0.3, 0, 0.3):
        th.pole(s, (14.0, 5.5, 3.6 + a), (14.05, 6.6, 3.6 + a), 0.04, IRON, 4)
    for a in (-6, 6):
        lantern(s, g, (a, 7.6, 1.2), 1.15)
    return s, body, g


def granary():
    s, body, g = Shape(), Shape(), Shape()
    for x, c in ((-10.4, 0xD8B566), (-3.4, 0xC79A4B), (10.6, 0xE3CF92)):  # bins of grain
        for k in range(4):
            block(s, (x, 0.1 + k * 0.85, -4.6), (6.2, 0.8, 0.2), tone(OAK), 0.04)
        for a in (-3.1, 3.1):
            block(s, (x + a, 0, -7.6), (0.3, 4.0, 6.2), tone(OAK_DARK), 0.05)
        body.hull([(x + a, y, z) for a in (-3, 3) for y, z in ((0, -10.5), (0, -4.7), (4.6, -10.5), (2.9, -4.7))], c)
        heap(s, (x, 3.1, -7.4), 5.0, 0.7, 4.4, c, 50, 0.3, int(x) + 20)
    turned(s, (3.6, 0, -7.6), [(1.0, 3.6), (1.1, 3.9), (2.5, 7.6), (2.6, 8.4)], lambda i, k: tone((IRON, OAK, OAK_DARK)[i], 0.05), 8)  # a hopper on legs
    for a in (-1, 1):
        for b in (-1, 1):
            th.pole(s, (3.6 + a * 1.9, 0, -7.6 + b * 1.9), (3.6 + a * 1.6, 7.4, -7.6 + b * 1.6), 0.17, OAK_DARK, 6)
    sack(s, (3.6, 0, -7.6), 0.95)
    for k, (x, z, y) in enumerate(((-12.8, 3.4, 0), (-11.1, 3.8, 0), (-12.0, 5.6, 0), (-10.2, 5.8, 0), (-11.9, 4.4, 1.35), (12.6, 4.4, 0), (11.0, 5.4, 0), (13.0, 6.6, 0), (12.0, 5.4, 1.35))):
        sack(s, (x, y, z), 0.9, yaw=40 * k, tilt=6 * (k % 3) - 6)
    table(s, (-5.2, 0, 1.2), 3.4, 2.2), basket(s, (-7.6, 0, 1.8), 0.9, inside=0xD8B566), basket(s, (5.2, 0, 1.4), 0.9, inside=0xC79A4B)
    turned(s, (-5.2, 2.2, 1.2), [(0.4, 0), (0.42, 0.08), (0.08, 0.2), (0.06, 1.7), (0.1, 1.8)], BRASS, 10)  # scales
    th.pole(s, (-6.3, 3.75, 1.2), (-4.1, 3.9, 1.2), 0.05, BRASS, 5)
    for x, y in ((-6.3, 3.75), (-4.1, 3.9)):
        turned(s, (x, y - 1.1, 1.2), [(0.12, 0), (0.45, 0.14), (0.47, 0.2)], BRASS, 10)
        for t in range(3):
            th.pole(s, (x, y, 1.2), (x + 0.4 * math.sin(t * 2.1), y - 0.92, 1.2 + 0.4 * math.cos(t * 2.1)), 0.02, 0xBFA473, 3)
    for a in (-6, 6):
        lantern(s, g, (a, 7.6, 1.6), 1.15)
    return s, body, g


def storehouse():
    s, body, g = Shape(), Shape(), Shape()
    for k, (x, y, z, w) in enumerate(((-12.6, 0, -8.6, 2.6), (-9.8, 0, -8.8, 2.4), (-12.5, 2.6, -8.7, 2.2), (-7.0, 0, -8.8, 2.4), (-9.6, 2.4, -8.8, 2.0), (12.6, 0, -4.4, 2.6), (12.8, 0, -1.6, 2.2), (12.7, 2.6, -4.4, 2.0))):
        crate(s, (x, y, z), w, 5 * (k % 3) - 5)
    for k, (x, z) in enumerate(((-3.4, -9.0), (-1.2, -9.2), (1.0, -9.0), (-2.3, -7.0), (-0.1, -7.1))):
        barrel(s, (x, 0, z), yaw=30 * k)
    shelves(s, (6.0, 0, -9.7), 6.4, 7.4, 1.2), shelves(s, (-14.0, 0, -2.4), 6.0, 7.4, 1.2, 90)
    for k, (x, z) in enumerate(((-12.6, 3.6), (-11.0, 4.6), (-12.8, 5.6))):
        sack(s, (x, 0, z), 0.85, yaw=50 * k)
    one = Shape()  # a handcart
    for k in range(4):
        block(one, (-1.2 + k * 0.8, 1.7, 0), (0.76, 0.16, 4.4), tone(OAK), 0.03)
    for x in (-1.55, 1.55):
        block(one, (x, 1.8, 0), (0.14, 0.9, 4.4), OAK_DARK, 0.04)
        put(one, wheel_of_wood(1.3), (x * 1.22, 1.37, -0.4), 90)
        th.pole(one, (x * 0.9, 1.8, 2.2), (x * 0.8, 2.6, 4.8), 0.1, OAK_DARK, 5)
    crate(one, (-0.4, 1.86, -0.8), 1.7, 4), sack(one, (0.6, 1.86, 1.0), 0.7)
    put(s, one, (4.2, 0, -1.6), -38)
    table(s, (10.6, 0, 4.6), 3.6, 2.2), stool(s, (8.4, 0, 4.6)), candle(s, g, (11.6, 2.2, 4.4))
    block(s, (10.2, 2.2, 4.7), (1.1, 0.12, 0.8), 0xEDE2C8, 0.02, yaw=12)
    for a in (-6, 6):
        lantern(s, g, (a, 7.6, 1.2), 1.15)
    return s, body, g


def barn_door():
    """One half of a storehouse's door. Hinge at x = 0, closed towards +x."""
    s, w, h_ = Shape(), 5.4, 8.0
    for face in (0, 180):
        one = Shape()
        th.slip(one, 0.04, w - 0.04, 0.05, h_ - 0.05, 0.1, 0.08, 0x6B3F52, 0.08)
        for k in range(3):  # plates that lap like scales, each edged with brass
            y = 0.35 + 2.5 * k
            th.tablet(one, [(0.35, y), (w - 0.35, y), (w - 0.35, y + 1.9), (w / 2, y + 2.4), (0.35, y + 1.9)], 0.18, 0.1, shade(0x6B3F52, 1.18 + 0.06 * k), 0.1)
            for a, b in ((0.35, w / 2), (w - 0.35, w / 2)):
                th.pole(one, (a, y + 1.95, 0.3), (b, y + 2.45, 0.3), 0.06, BRASS, 4)
        put(s, one, (0 if face == 0 else w, 0, 0), face)
    s.box((w / 2, h_ / 2, 0), (w - 0.02, h_ - 0.06, 0.2), 0x4A2C3A)
    return s


# ---------------------------------------------------------------- the inn
def inn_hall(k):
    s, body, g, fire = Shape(), Shape(), Shape(), Shape()
    top = 12.6
    one, two, three = Shape(), Shape(), Shape()
    hearth(one, two, three, fire_ := Shape(), 0, 0, k)
    for a, b in ((s, one), (body, two), (g, three), (fire, fire_)):
        put(a, b, (-17.7, 0, 1.4), 90)
    # The bar, with its casks behind it.
    bar_ = counter(12.0)
    put(s, bar_, (10.4, 0, -1.2), -90)
    shelves(s, (17.0, 0, -5.6), 6.4, 8.0, 1.2, -90), shelves(s, (17.0, 0, 4.8), 4.6, 8.0, 1.2, -90)
    for y, zs in ((0.7, (-1.4, 1.2)), (3.4, (-0.1,))):
        for z in zs:
            put(s, barrel(Shape(), (0, 0, 0), 1.25, 2.9), (17.6, y + 1.25, z), 0, 0, 90)
            turned(s, (14.6, y + 0.6, z), [(0.08, 0), (0.08, 0.4)], BRASS, 6, roll=90)
    block(s, (16.2, 0, -0.1), (2.6, 0.7, 5.4), OAK_DARK, 0.06)
    for z in (-6, -3.6, -1.2, 1.2, 3.6):
        stool(s, (8.2, 0, z), cover=0x7B3F4E)
    for z in (-5, -2.6, 0.6, 2.9):
        mug(s, (10.4, 2.9, z))
    # Tables.
    for n, (x, z, yaw) in enumerate(((-9.8, 4.2, 4), (-10.4, -3.2, -6), (-2.6, -3.4, 5), (1.6, 3.4, 90), (-5.0, 4.9, -8))):
        one = Shape()
        table(one, (0, 0, 0), 3.8, 2.5)
        for a, b, y in ((-1.0, 2.0, 180), (1.0, 2.1, 172), (-1.0, -2.0, 4), (1.1, -2.0, -6)):
            (chair if n % 2 == 0 else stool)(one, (a, 0, b), y)
        plate_(one, (-1.0, 2.2, 0.6)), mug(one, (0.9, 2.2, 0.6)), mug(one, (-0.7, 2.2, -0.7), yaw=70), loaf(one, (0.5, 2.2, -0.3), 30)
        put(s, one, (x, 0, z), yaw)
        candle(s, g, (x, 2.2, z + 0.1))
    # A stair along the back wall, to a landing and the door to the rooms.
    up, one, two = 6.4, Shape(), Shape()
    stairs(one, two, 0, 0, 2.8, up)
    put(body, one, (0.6, 0, -9.1), 90), put(s, two, (0.6, 0, -9.1), 90)
    x1 = 0.6 - round(up / 0.8) * 0.78
    body.hull([(x, y, z) for x in (x1 - 6.2, x1) for y in (up - 0.5, up) for z in (-10.6, -7.7)], OAK)
    for x in (x1 - 6.0, x1 - 3.2, x1 - 0.2):
        block(s, (x, 0, -7.9), (0.4, up - 0.4, 0.4), OAK_DARK, 0.05), th.pole(s, (x, up, -7.8), (x, up + 3, -7.8), 0.1, OAK_DARK, 5)
    th.rail(s, [(x1 - 6.1, up + 3.0, -7.8), (x1, up + 3.0, -7.8)], 0.22, 0.24, OAK_DARK, sharp=1)
    for k in range(9):
        th.pole(s, (x1 - 5.7 + k * 0.66, up, -7.8), (x1 - 5.7 + k * 0.66, up + 3, -7.8), 0.06, OAK, 4)
    for k in range(4):
        th.slip(s, x1 - 4.9 + k * 0.95, x1 - 4.9 + (k + 1) * 0.95 - 0.05, up, up + 5.0, -10.55, 0.14, tone(0x6B3F52, 0.06), 0.05)
    th.surround(s, x1 - 3.0, up, 3.8, 5.0, 0, -10.58, OAK_DARK, OAK_DARK, 0.4, 0.3, course_=9)
    turned(s, (x1 - 1.6, up + 2.4, -10.38), [(0.16, 0), (0.12, 0.12)], BRASS, 8, pitch=90)
    rug(s, (-14.0, 0.07, 1.4), 3.6, 6.0, (0x7B3F4E, 0x4B467F, 0xC79C54))
    for x, y, z in ((-9, 8.8, 0.4), (-2, 9.4, 0.8), (4.6, 8.8, -0.6), (11, 8.6, 2.6)):  # lanterns with nothing over them
        lantern(s, g, (x, y, z), 1.4)
    barrel(s, (-16.2, 0, 7.0)), logs(s, (-16.4, 0, -3.6), 3, 2.4, 0.26, 0)
    return s, body, g, fire


# ---------------------------------------------------------------- the set
SHOPS = {  # the house over it, its colours, awning, mirrored; then what goods stand on: (stand, x, z, yaw, goods in turn)
    "Weapons": ("GABLE", look_(0xC9B7A6, 0x9A93AE, 0x6B3448, INDIGOS, 0x8C7BC4), "OXBLOOD", 1, [("RACK", -7.6, -10.5, 0, ("SWORD", "AXE", "SWORD", "SHIELD", "SWORD")), ("RACK", 0.6, -10.5, 0, ("SHIELD", "SWORD", "AXE", "SWORD", "SHIELD")), ("PEDESTAL", 1.4, 5.2, 0, ("SHIELD",)), ("PEDESTAL", -3.6, -3.6, 0, ("SWORD",))], ("AXE", None, "HELMET", None)),
    "Armour": ("ORIEL", look_(0xB9C2CE, 0x8B8AA6, 0x35606C, SEAS, 0x7FA9A6), "SOOT", -1, [("RACK", -7.4, -10.5, 0, ("SHIELD",) * 5), ("STAND", -1.6, -8.4, 10, ("CUIRASS", "HELMET")), ("STAND", 1.6, -8.8, -8, ("CUIRASS", "HELMET")), ("STAND", 1.2, 5.4, 0, ("CUIRASS", "HELMET")), ("TABLE", -4.0, -2.6, 0, ("HELMET", "SHIELD", "HELMET"))], ("HELMET", None, "HELMET", "SHIELD")),
    "Potions": ("TERRACE", look_(0xC4D0BC, 0x8F92A6, 0x3F6A56, SEAS, None), "OCHRE", 1, [("SHELF", -8.0, -9.9, 0, ("FLASK", "FLASK_GREEN", "FLASK_GOLD")), ("SHELF", -1.4, -9.9, 0, ("FLASK_GOLD", "FLASK", "FLASK_GREEN", "FLASK")), ("PEDESTAL", 1.6, 5.2, 0, ("FLASK_GREEN",)), ("TABLE", -3.0, -3.0, 0, ("FLASK", "FLASK_GOLD", "FLASK_GREEN"))], ("FLASK_GREEN", "FLASK", "FLASK_GOLD", None)),
    "Food": ("DORMER", look_(0xE0CFAE, 0xA39A9F, 0x5C7048, VIOLETS, 0x9C86C8), "OCHRE", -1, [("SHELF", -8.0, -9.9, 0, ("LOAF", "LOAF", "APPLES")), ("SHELF", -1.4, -9.9, 0, ("LOAF", "APPLES", "LOAF", "LOAF")), ("BINS", -3.6, -2.8, 0, ("APPLES", "LOAF")), ("PEDESTAL", 1.6, 5.4, 0, ("APPLES",))], ("LOAF", "APPLES", "LOAF", None)),
    "Maps": ("SPLIT", look_(0xCFC0A8, 0x928BAA, 0x4B3F7E, INDIGOS, 0x8C7BC4), "OXBLOOD", 1, [("SHELF", -8.0, -9.9, 0, ("SCROLL",)), ("SHELF", -1.4, -9.9, 0, ("SCROLL",)), ("TABLE", -3.0, -3.0, 0, ("SCROLL",)), ("PEDESTAL", 1.6, 5.2, 0, ("SCROLL",))], ("SCROLL", None, "SCROLL", "SCROLL")),
    "Trinkets": ("GABLE", look_(0xC2AFCB, 0x968FAA, 0x5A3F72, VIOLETS, 0x9C86C8), "WINE", -1, [("SHELF", -8.0, -9.9, 0, ("TRINKET",)), ("TABLE", -3.0, -3.0, 0, ("TRINKET",)), ("PEDESTAL", -2.8, -8.8, 0, ("TRINKET",)), ("PEDESTAL", 0.6, -8.8, 0, ("TRINKET",)), ("PEDESTAL", 1.6, 5.2, 0, ("TRINKET",))], ("TRINKET", "TRINKET", None, "TRINKET")),
}
AWNINGS = dict(OXBLOOD=0x8A2F2C, SOOT=0x5B4B40, OCHRE=0x9A6A34, WINE=0x5A2A30)
CRAFTS = {  # who works there, the houses over it for the first and the second lot
    "Carpenter": (carpenter, ("TWIN", "MANSARD")), "Mason": (mason, ("MANSARD", "TWIN")), "Tanner": (tanner, ("TWIN",)), "Potter": (potter, ("BARN",)), "Weaver": (weaver, ("MANSARD",)),
}
STORES = {"Stables": stables, "Granary": granary, "Storehouse": storehouse}
COATS = dict(TWIN=(look_(0xD8C5AC, 0x9E97A8, 0x6B4158, INDIGOS, 0x8C7BC4), look_(0xB4BECB, 0x8D8FA4, 0x3F5F6C, SEAS, 0x7FA9A6)), MANSARD=(look_(0xCDBBC4, 0x968FAA, 0x5A3F72, VIOLETS, 0x9C86C8), look_(0xD6CDB8, 0xA19BB0, 0x37646F, SEAS, 0x7FA9A6)),
             BARN=(look_(0xC9B79E, 0x8F879C, 0x5B4030, INDIGOS, 0x8C7BC4), look_(0xAEB4C2, 0x86849C, 0x4A3B52, SEAS, 0x7FA9A6), look_(0xC4A896, 0x9A8F9E, 0x4E4668, VIOLETS, 0x9C86C8)))
STALL, WAY = (-5.4, 10.0, 5.2, 2.5), (7.0, 5.0, 6.0, 1.7)  # a shop's two arches: over the counter, and in
WORK, SIDE = (-6.4, 12.4, 5.0, 3.6), (8.6, 6.4, 5.8, 2.1)  # a workshop's


def designs(every):
    """Sets which design each workshop and store has, unlike the ones before it: the homes beside them read it too."""
    seen = {}
    for r in every:
        if r["kind"] in ("craft", "store") and r["name"] != "Smith":
            n = seen[r["name"]] = seen.get(r["name"], -1) + 1
            r["design"] = CRAFTS[r["name"]][1][n % len(CRAFTS[r["name"]][1])] if r["kind"] == "craft" else ("BARN", "MANSARD", "BARN", "TWIN")[(n + len(r["name"])) % 4]


def trades(kit):
    every = rows(*(("lower rows", kind) for kind in ("home", "guard", "faith", "shop", "craft", "store", "inn")))
    neighbours(every)
    designs(every)
    built, ends = {}, 0

    def keep(name, shapes, near=()):
        """Meshes for a building or a room: (suffix, shape, how) each."""
        if name not in built:
            made = []
            tree = tree_of([s for s in near if s.verts], -3) if near else None
            for tag, s, how in shapes:
                if s.verts:
                    made += pieces(kit, f"{name}_{tag}", s if "GLOW" in tag or "GREEN" in tag else th.settle_(s, tree), **how)
            built[name] = made
        return built[name]

    def house(name, make, colours, plan):
        if name not in built:
            th.reseed(len(built) + 40)
            h = make(colours, plan)
            th.taper([h.body, h.skin, h.glow, h.green, h.room, h.inner_glow, *(s for s, *_ in h.adrift.values())], F, B, 0.06)
            keep(name, [("SKIN", h.skin, dict(solid=False)), ("GLOW", h.glow, dict(solid=False)), ("GREEN", h.green, dict(solid=False)), ("INSIDE", h.room, dict(solid=False)), ("INSIDE_GLOW", h.inner_glow, dict(solid=False))], [h.body])
            built[name] += pieces(kit, f"{name}_WALLS", h.body) + th.adrift(kit, name, h)
        return built[name]

    def room(name, make):
        if name not in built:
            got = make()
            keep(name, [("THINGS", got[0], {}), ("GLOW", got[2], dict(solid=False, effect="Lamp"))], [got[1]] if got[1].verts else ())
            if got[1].verts:
                built[name] += pieces(kit, f"{name}_FRAME", got[1])
            if len(got) == 4 and got[3].verts:
                kit.mesh(f"{name}_FIRE_GLOW", got[3], solid=False, anim="Flicker", effect="Fire", pivot=tuple(np.mean(got[3].verts, 0)))
                built[name].append(f"{name}_FIRE_GLOW")
            if len(got) == 5:
                kit.mesh(f"{name}_ODD", settle(got[3]), solid=False)
                built[name + "_AT"] = got[4]
        return built[name]

    seen = {}
    for r in [r for r in every if r["kind"] in ("shop", "craft", "store", "inn") and r["name"] != "Smith"]:
        name, kind = r["name"], r["kind"]
        n = seen[name] = seen.get(name, -1) + 1
        up = name.upper()
        k = dict(shop=r["wide"] / NARROW, inn=r["wide"] / 38).get(kind, min(r["wide"], 36) / BROAD)
        y = r["floor"] = r["base"]

        def set_(mesh, x=0.0, high=0.0, z=0.0, yaw=0.0, r=r, y=y, k=k):
            p = turn((x * k, 0, z * k), r["yaw"])
            kit.place(mesh, r["at"][0] + p[0], r["at"][1] + p[2], r["yaw"] + yaw, y=y + high * k, scale=round(k, 4))
        if kind == "shop":
            design, coat, cloth, flip, stands, on_top = SHOPS[name]
            m = lambda gate, flip=flip: (gate[0] * flip, *gate[1:])
            parts = house(f"WT_{up}", HOMES[design][0], coat, lambda h: open_front(h, [m(STALL), m(WAY)])) + room(f"WT_{up}_ROOM", lambda: tuple(mirror(s) if flip < 0 else s for s in shop_room(name)))
            for q in parts:
                set_(q)
            set_("WT_COUNTER", STALL[0] * flip, 0, F - 0.2)
            stock(kit, [f"WT_GOOD_{g}" if g else None for g in on_top])
            set_(f"WT_AWNING_{cloth}", STALL[0] * flip, 9.7, F + 0.4)
            for stand_, x, z, yaw, goods in stands:
                set_(f"WT_{stand_}", x * flip, 0, z, yaw * flip)
                stock(kit, [f"WT_GOOD_{g}" for g in goods])
            sign_x, sign_y = (STALL[0] + STALL[1] / 2 + WAY[0] - WAY[1] / 2) / 2 * flip, 9.3
        elif kind == "inn":
            coat = look_(0xDCC9A8, 0x9A93AE, 0x5B3A4A, INDIGOS, 0x8C7BC4)
            for q in house("WT_INN", inn_house, coat, lambda h: open_front(h, [(0, 6.6, 6.2, 2.4)], [(x, 4.0, 5.0, 1.6, True) for x in (-13.6, -7.8, 7.8, 13.6)])) + room("WT_INN_HALL", lambda: inn_hall(coat)):
                set_(q)
            sign_x, sign_y = 4.7, 10.4
        else:
            flip = 1 if (n + (kind == "craft")) % 2 else -1
            if kind == "craft":
                design = r["design"]
                gates, wins = [(WORK[0] * flip, *WORK[1:]), (SIDE[0] * flip, *SIDE[1:])], []
                inside = room(f"WT_{up}", CRAFTS[name][0])
            else:
                design, flip = r["design"], 1
                gates, wins = [(0, 11, 5.6, 3.0)], [(x, 2.0, 3.6, 0.9, False) for x in (-12.6, 12.6)]
                inside = room(f"WT_{up}", STORES[name])
            c = (n + len(name)) % len(COATS[design])
            make = barn if design == "BARN" else HOMES[design][0]
            for q in house(f"WT_{design}_{'ABC'[c]}_{kind.upper()}{'' if flip > 0 else '_M'}", make, COATS[design][c], lambda h: open_front(h, gates, wins)):
                set_(q)
            for q in inside:  # the same room, whichever way round the front is
                set_(q)
            if kind == "craft":
                x, high, z = built[f"WT_{up}_AT"]
                set_(f"WT_{up}_ODD", x, high, z)
                sign_x, sign_y = 2.6 * flip, 9.3
            else:
                set_("WT_BARN_DOOR", -5.6, 0.05, F + 0.75, 180 + 8), set_("WT_BARN_DOOR", 5.6, 0.05, F + 0.75, -8)
                sign_x, sign_y = 7.4, 10.2
        set_("WT_SIGN_ARM", sign_x, sign_y, F + 0.3)
        set_(f"WT_SIGN_{up}", sign_x, sign_y + 0.1, F + 2.6)
        for i in range(flights(r, y, 0, (F + 2) * k, 1, k, 2)):
            set_("WT_STEPS", 0, -(2 + 9 * i) * SIZE["step"][0], F + 2 + 9 * i)
        half = (dict(shop=NARROW, inn=38).get(kind, BROAD) / 2 - 0.5) * 0.97
        for side in (-1, 1):
            if not r["next"][side]:
                for q in ("WT_END", "WT_END_GLOW", "WT_END_GREEN"):
                    set_(q, side * (half + 0.03), 0, (F + B) / 2, side * (90 + math.degrees(math.atan(half * 0.06 / (F - B)))))
                ends += 1
    print("TRADES", len([r for r in every if "floor" in r]), "free sides", ends, "goods", sum(p["mesh"].startswith("WT_GOOD") for p in kit.placements))


def stock(kit, meshes, slots=None):
    """Set stand-ins out on the host placed last, one mesh or several in turn (None leaves a space). The game later puts real items in the same slots."""
    host = next(k for k in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[k]["mesh"]])
    p = kit.placements[host]
    names = [meshes] if isinstance(meshes, str) else meshes
    for n, (slot, spec) in enumerate(kit.meshes[p["mesh"]]["slots"].items()):
        mesh = names[n % len(names)]
        if mesh is None or slots and slot not in slots:
            continue
        kit.meshes[mesh]["stand_in"] = True
        q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
        kit.place(mesh, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=p["scale"])
        kit.placements[-1].update(of=host, slot=slot)


def main():
    kit = Set("city_wayhaven_trades")
    kit.grade = th.outer  # the outer town has its own colours
    kit.mesh("WT_COUNTER", settle(counter()))
    for x in range(4):
        kit.show("WT_COUNTER", f"COUNTER_{x + 1}", (x * 2.2 - 3.3, SIZE["counter"], 0.1), (2.0, 2.4, 1.4))
    kit.mesh("WT_TABLE", settle(show_table()))
    for x in range(3):
        kit.show("WT_TABLE", f"TOP_{x + 1}", (x * 1.6 - 1.6, 2.26, 0), (1.5, 2.4, 2.0))
    kit.mesh("WT_SHELF", settle(shelves(Shape(), (0, 0, 0), 6.2, 7.4, 1.2, fill=False)))
    for y in range(1, 4):
        for x in range(4):
            kit.show("WT_SHELF", f"SHELF_{y}_{x + 1}", (x * 1.45 - 2.18, 0.49 + y * 6.5 / 3.6, 0.05), (1.35, 1.5, 0.9))
    kit.mesh("WT_RACK", settle(rack()))
    for x in range(5):
        kit.show("WT_RACK", f"HOOK_{x + 1}", (x * 1.45 - 2.9, 3.0, 0.45), (1.3, 3.8, 0.7), kind="wall")
    kit.mesh("WT_PEDESTAL", settle(pedestal()))
    kit.show("WT_PEDESTAL", "TOP", (0, 2.56, 0), (1.8, 3, 1.8))
    kit.mesh("WT_STAND", settle(stand()))
    kit.show("WT_STAND", "BODY", (0, 2.2, 0), (2.4, 2.2, 1.6), kind="worn")
    kit.show("WT_STAND", "HEAD", (0, 4.3, 0), (1.4, 1.4, 1.4), kind="worn")
    kit.mesh("WT_BINS", settle(bins()))
    for y in range(2):
        for x in range(3):
            kit.show("WT_BINS", f"BIN_{y + 1}_{x + 1}", (x * 2.0 - 2.0, 1.14 + y * 1.0, 0.75 - 1.4 * y), (1.7, 1.2, 1.2))
    for name, make in GOODS.items():
        kit.mesh(f"WT_GOOD_{name}", settle(make()), solid=False)
    for name, color in AWNINGS.items():
        kit.mesh(f"WT_AWNING_{name}", awning(color), solid=False)
    kit.mesh("WT_SIGN_ARM", sign_arm(), solid=False)
    for name, draw in FIGURES.items():
        kit.mesh(f"WT_SIGN_{name}", sign_board(draw), solid=False)
    kit.mesh("WT_BARN_DOOR", settle(barn_door()))
    s = Shape()
    th.stair(s, 13, 9, shade(th.PLINTH, 1.16))
    kit.mesh("WT_STEPS", s)
    s, g, v = end_wall()
    kit.mesh("WT_END", th.settle_(s), solid=False)
    kit.mesh("WT_END_GLOW", g, solid=False)
    kit.mesh("WT_END_GREEN", v, solid=False)
    trades(kit)
    kit.free(*kit.meshes)  # floors are set from the ground under each lot, with footings that go below it
    kit.finish()


if __name__ == "__main__":
    main()
