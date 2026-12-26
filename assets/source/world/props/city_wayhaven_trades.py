"""Wayhaven's lower city at work: six shops round the plaza, nine open workshops, eleven storehouses, stables and granaries, and the
inn. The upper city is city_wayhaven_upper.py, which borrows the builders here; homes and shrines are another set.

Every trade but the inn stands in one shell of separate walls, drawn 28 studs wide and scaled to its place in the row, so its whole front
is open: what is sold or made there is seen from the street. Each storey, and the roof, hovers on a band of light.

Shell and dressing: local z = 0 is the front line, inside is negative, y = 0 the floor. Where they stand comes from continent/wayhaven.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, SLAB, STONE, VIOLET, hoop, horn
from town_wayhaven import lathe, shade, star

TEAL, ROSE, GREEN, WOOD, STRAW = 0x3F9A9C, 0xB8506E, 0x4E8F66, 0xA8825F, 0xE0BE73
INK, TRIM = 0x37335F, 0x6E669C  # TRIM takes the place gold has in the upper city: down here gold is for signs
WARM, PANE = 0xA2651F, 0xE9AE5E  # lamplight as Neon, and the same light on a pane that is not
LAVENDER, CREAM, SLATE, BLUSH, SAGE = 0xC3BBDA, 0xE8DCC4, 0x9C94C6, 0xCFA6B4, 0x93B4B4  # walls
SEA = 0x3B7284
WIDE, WALL, GAP = 28, 15.5, 1.6  # the shell: its width, the height of a storey, and the light between storeys
FRONT = 11.7  # from the middle of a lot to the front line
LOFT = 7.0
rng = np.random.default_rng(31)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def rows(*kinds):
    table = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))["rows"]
    return [r for r in table if (r["row"], r["kind"]) in kinds]


def lot_ground(r, x, z):
    """Land height at a point of a lot, x along its front and z towards the street."""
    p = turn((x, 0, z), r["yaw"])
    return ground(r["at"][0] + p[0], r["at"][1] + p[2])


def floor_of(r):
    """Just over the highest ground under the building and the first steps of the street before it."""
    w = r["wide"] / 2
    return max(lot_ground(r, x, z) for x in np.linspace(-w, w, 11) for z in np.linspace(-12.5, 15.5, 12)) + 0.3


# ---------------------------------------------------------------- small builders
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


# ---------------------------------------------------------------- the shell
def base():
    """Footing and floor in one. It goes deep, for the lots on a slope, and its faces are worked wherever they come to light."""
    s = Shape()
    s.hull([(x * w, y, z) for x in (-1, 1) for w, z in ((13.8, 0.1), (12.6, -20.2)) for y in (-20, -1.1)], DARK)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, z in ((13.9, 0.7), (12.7, -20.5)) for y in (-1.1, -0.14)], PALE)
    for z, side, w in ((0.1, 1, 13.4), (-20.2, -1, 12.3)):
        courses(s, (-w, w), (-10.3, -1.2), z, 4.5, 4, shade(STONE, 0.86), 0.09, 0.5 * side)
        for x in (-0.94, -0.34, 0.34, 0.94):
            s.hull([(x * w + a, y, z + side * q) for a in (-0.7, 0.7) for y, q in ((-20, 0), (-20, 1.5), (-1.1, 0), (-1.1, 0.6))], shade(PALE, 0.9))
    for i in range(5):  # floor slabs, each a little different
        for j in range(4):
            z0, z1 = -19.3 + j * 4.95, -19.3 + (j + 1) * 4.95
            wide = [12.2 + (z + 19.3) / 19.8 * 1.1 for z in (z0, z1)]
            pts = [((-1 + 2 * (i + e) / 5) * wide[k] + (0.09 if e == 0 else -0.09), y, (z0 + 0.09, z1 - 0.09)[k]) for e in (0, 1) for k in (0, 1) for y in (-0.5, 0)]
            s.hull(pts, tone((PALE, STONE)[(i + j) % 2], 0.05))
    return s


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


def lintel():
    """Over the open front. It and the walls are apart, so the way in stays open."""
    s = Shape()
    slab(s, (-12.5, 12.5), (12.4, WALL), (-1.4, -0.3), STONE)
    slab(s, (-12.5, 12.5), (12.2, 13), (-1.6, 0.4), PALE)
    slab(s, (-12.5, 12.5), (14.9, WALL + 0.03), (-1.6, 0.5), PALE)
    courses(s, (-12.4, 12.4), (13.1, 14.8), -0.3, 1.7, 8, VIOLET, 0.09, 0.45)
    for x in (-8.4, -4.2, 0, 4.2, 8.4):
        s.hull([(x + a, y, z) for a, y, z in ((-0.6, 15.2, 0.3), (0.6, 15.2, 0.3), (-0.6, 15.2, 1.1), (0.6, 15.2, 1.1), (-0.3, 12, 0.3), (0.3, 12, 0.3), (0, 11.5, 0.8))], PALE)
    return s


def band():
    """The light a storey or a roof hovers on; y = 0 is the wall top under it."""
    s = Shape()
    slab(s, (-12.3, 12.3), (0.2, GAP - 0.2), (-1.3, -0.7), LIGHT)
    slab(s, (-11.7, 11.7), (0.2, GAP - 0.2), (-19.7, -19.1), LIGHT)
    for side in (-1, 1):
        s.hull([(side * (w + a), y, z) for w, z in ((12.5, -1.5), (11.6, -18.9)) for a in (0, 0.5) for y in (0.2, GAP - 0.2)], LIGHT)
    return s


def loft(color):
    """An upper storey with a bay window over the door. Its panes are a mesh of light."""
    s, w = Shape(), 13.2
    s.hull([(x * a, y, z) for x in (-1, 1) for a, z in ((w - 0.3, -0.5), (11.4, -19.2)) for y in (0, LOFT)], shade(color, 0.86))
    for x in (-8, -4, 0, 4, 8):  # the ceiling of the room below
        slab(s, (x - 0.35, x + 0.35), (-0.3, 0.2), (-19, -1), PALE)
    courses(s, (-w, w), (0.9, LOFT - 1), -0.5, 1.6, 8, color, 0.08, 0.35, lambda x, y: 5.6 < abs(x) < 10.4 or abs(x) < 4)
    courses(s, (-11.3, 11.3), (0.9, LOFT - 1), -19.2, 2.6, 4, color, 0.08, -0.3)
    for side in (-1, 1):  # the ends show where the next house is lower
        one = Shape()
        courses(one, (-8.6, 8.6), (0.9, LOFT - 1), 0, 2.6, 4, color, 0.08, 0.3, lambda x, y: abs(x) < 2.6)
        window(one, 0, 1.6, 3, 4, 0.1, PANE, TRIM)
        slab(one, (-9.1, 9.1), (0, 0.8), (-0.3, 0.4), PALE)
        s.add(one, (side * 12.2, 0, -9.85), side * 85.4)
    slab(s, (-w, w), (0, 0.8), (-0.7, 0.3), PALE)
    slab(s, (-w, w), (LOFT - 0.9, LOFT + 0.02), (-0.7, 0.5), TRIM)
    for x in (-8, 8):
        window(s, x, 1.5, 3, 4.2, -0.4, None)
    s.hull([(x, y, z) for x, z in ((-3.9, -0.6), (3.9, -0.6), (-2.2, 1.6), (2.2, 1.6)) for y in (0.9, LOFT - 1)] + [(0, -1.6, -0.3)], PALE)
    s.hull([(x, y, z) for x, y, z in ((-4.4, LOFT - 0.9, 0), (4.4, LOFT - 0.9, 0), (-2.5, LOFT - 0.9, 2.2), (2.5, LOFT - 0.9, 2.2), (0, LOFT + 1.4, 0.7))], INDIGO)
    for x in (-w + 0.8, w - 0.8):
        rib(s, (x, 0, -0.5), [(0, 1, 1.4), (3, 1.2, 1.5), (6.5, 2.2, 1.4), (10, 3, 1), (13, 2.2, 0.3)], 1.3, PALE, TRIM)
    return s


def loft_light():
    s = Shape()
    for x in (-8, 8):
        plate(s, [(x - 1.5, 1.5), (x + 1.5, 1.5), (x + 1.5, 3.9), (x - 1.5, 3.9), (x, 5.7)], (-0.6, -0.28), WARM)
    for x0, z0, x1, z1 in ((-3.9, -0.6, -2.2, 1.6), (-2.2, 1.6, 2.2, 1.6), (2.2, 1.6, 3.9, -0.6)):  # the bay's three panes
        d = np.array((x1 - x0, z1 - z0))
        n = np.array((-d[1], d[0])) / np.hypot(*d) * 0.12
        a, b = np.array((x0, z0)) + d * 0.12, np.array((x0, z0)) + d * 0.88
        s.hull([(p[0] + k * n[0], y, p[1] + k * n[1]) for p in (a, b) for y in (2, LOFT - 2) for k in (-1, 1)], WARM)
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


# ---------------------------------------------------------------- shop fittings
def counter():
    """Stands across the front, waist high to a player, with the seller's floor clear behind it."""
    s = Shape()
    cut_box(s, (-6.6, 6.6), (0.05, 3.2), (-1, 1), STONE, 0.2)
    for x in (-5, -2.5, 0, 2.5, 5):
        plate(s, [(x - 0.95, 0.7), (x + 0.95, 0.7), (x + 0.95, 2.1), (x - 0.95, 2.1), (x, 2.8)], (0.9, 1.16), INDIGO if x % 5 else VIOLET)
    slab(s, (-6.8, 6.8), (0.05, 0.5), (-1.2, 1.3), DARK)
    cut_box(s, (-7.2, 7.2), (3.2, 3.8), (-1.5, 1.7), PALE, 0.18)
    slab(s, (-7, 7), (2.95, 3.25), (-1.3, 1.45), GOLD)
    for x in (-6.7, 6.7):
        rib(s, (x, 0, 0), [(0.05, 1.4, 1.4), (1.6, 1.5, 1.4), (3.4, 2.2, 1), (4.9, 1.9, 0.3)], 1.1)
    return s


def awning(a, b):
    """Cloth in long tongues, held out by light gold arms. It hangs well over a player's head."""
    s, n = Shape(), 9
    for k in range(n):
        x0, x1 = -11.7 + 23.4 * k / n, -11.7 + 23.4 * (k + 1) / n
        c = a if k % 2 else b
        for (z0, y0), (z1, y1) in (((0.55, 13), (2.6, 12.6)), ((2.6, 12.6), (4.7, 11.6))):
            s.hull([(x + e, y + d, z) for x, e in ((x0, 0.03), (x1, -0.03)) for z, y in ((z0, y0), (z1, y1)) for d in (0, 0.22)], c if z0 < 1 else shade(c, 1.08))
        m = (x0 + x1) / 2
        s.hull([(x, y, z) for x, y in ((x0 + 0.05, 11.6), (x1 - 0.05, 11.6), (x0 + 0.05, 10.7), (x1 - 0.05, 10.7), (m, 9.9)) for z in (4.7, 4.92)], shade(c, 0.93))
    s.beam((-12, 11.75, 4.85), (12, 11.75, 4.85), 0.45, GOLD, 6)
    for x in (-11.9, 0, 11.9):
        s.beam((x, 12.8, 0.3), (x, 11.7, 4.8), 0.34, GOLD, 5)
        s.hull([(x + a_, y, z) for a_, y, z in ((-0.5, 11.75, 4.9), (0.5, 11.75, 4.9), (0, 12.5, 4.9), (0, 11, 4.9), (0, 11.75, 5.9))], PALE)
    return s


def shelf():
    """Stands against a wall: three boards between two ribs. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    slab(s, (-3.7, 3.7), (0.05, 11.4), (0.05, 0.35), INDIGO)
    cut_box(s, (-3.75, 3.75), (0.05, 2.6), (0.1, 2.3), STONE, 0.15)
    for k in (-1, 0, 1):
        cut_box(s, (k * 2.45 - 1.05, k * 2.45 + 1.05), (0.6, 2.2), (2.1, 2.45), VIOLET, 0.12)
        s.box((k * 2.45, 1.4, 2.55), (0.4, 0.4, 0.3), GOLD)
    for y in (2.6, 5.6, 8.6):
        cut_box(s, (-3.9, 3.9), (y, y + 0.35), (0.1, 2.5), PALE, 0.1)
        slab(s, (-3.7, 3.7), (y - 0.05, y + 0.2), (2.4, 2.62), GOLD)
    for x in (-3.9, 3.9):
        rib(s, (x, 0, 0), [(0.05, 2.5, 2.4), (4, 2.2, 2.1), (9, 2, 1.9), (11.6, 2.8, 1.6), (13, 2.4, 0.4)], 0.6)
    s.hull([(x, y, z) for x, y in ((-3.9, 11.4), (3.9, 11.4), (-2, 12.4), (2, 12.4), (0, 13)) for z in (0.1, 0.8)], GOLD)
    return s


def pedestal():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, 0.05), (1.9, 0.5), (1.4, 0.8), (0.95, 1.6), (1.0, 2.3), (1.6, 3.0), (1.75, 3.1), (1.75, 3.4)], lambda i, k: (DARK, GOLD, STONE, PALE, PALE, GOLD, PALE)[i], 8)
    for k in range(4):
        rib(s, (0, 0, 0), [(0.3, 1.7, 0.6), (1.6, 1.35, 0.5), (2.9, 1.9, 0.5), (3.7, 2.1, 0.2)], 0.5, GOLD, PALE, yaw=45 + 90 * k)
    return s


def rack():
    """A pointed panel on the wall with gold arms, for blades and shields. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    plate(s, [(-5.6, 3), (5.6, 3), (5.6, 10.4), (-5.6, 10.4), (0, 12.6)], (0.05, 0.45), INDIGO)
    plate(s, [(-4.9, 3.6), (4.9, 3.6), (4.9, 10), (-4.9, 10), (0, 11.7)], (0.4, 0.6), INK)
    for y in (4.6, 9):
        slab(s, (-5.7, 5.7), (y, y + 0.4), (0.5, 0.95), GOLD)
        for x in (-4, 0, 4):
            for d in (-0.5, 0.5):
                s.box((x + d, y + 0.3, 1.2), (0.22, 0.5, 1), PALE)
    cut_box(s, (-5.8, 5.8), (0.05, 2.7), (0.05, 2), STONE, 0.15)
    slab(s, (-6, 6), (2.7, 3.05), (0.05, 2.3), PALE)
    slab(s, (-5.7, 5.7), (0.9, 1.7), (1.9, 2.15), INDIGO)
    return s


def stand():
    """A post with shoulders, for armour or a robe."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.7, 0.05), (1.7, 0.5), (1.1, 0.9), (0.28, 1.2), (0.28, 6.2)], lambda i, k: (DARK, GOLD, PALE, WOOD)[i], 8)
    s.beam((-1.5, 5.2, 0), (1.5, 5.2, 0), 0.4, WOOD, 6)
    return lathe(s, (0, 0, 0), [(0.3, 6), (0.62, 6.5), (0.55, 7.2), (0.1, 7.6)], PALE, 8)


def bin_():
    """A tipped crate that shows what lies in it to the street."""
    s = Shape()
    s.hull([(x, y, z) for x in (-2.6, 2.6) for y, z in ((0.05, -1.5), (0.05, 1.3), (1.7, 1.5), (3.5, -1.6))], WOOD)
    for x in (-2.7, 2.45):
        s.hull([(x + a, y, z) for a in (0, 0.25) for y, z in ((0.05, -1.6), (0.05, 1.5), (2.4, 1.8), (4.2, -1.7))], shade(WOOD, 0.84))
    s.hull([(x, y, z) for x in (-2.7, 2.7) for y, z in ((1.2, 1.4), (2.35, 1.8), (2.35, 1.5), (1.2, 1.2))], GOLD)
    s.hull([(x, y, z) for x in (-2.7, 2.7) for y, z in ((3, -1.6), (4.2, -1.8), (4.2, -1.5), (3, -1.3))], GOLD)
    return s


# ---------------------------------------------------------------- signs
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


# ---------------------------------------------------------------- stand-ins for goods
def good_sword():
    """Hangs point down from its guard at y = 5."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.6, 5, 0), (0.6, 5, 0), (0, 5, 0.16), (0, 5, -0.16), (-0.5, 1.2, 0), (0.5, 1.2, 0), (0, 1.2, 0.12), (0, 0.1, 0))], 0xF2F0FA)
    cut_box(s, (-1.3, 1.3), (5, 5.4), (-0.24, 0.24), GOLD, 0.1)
    s.cylinder((0, 5.4, 0), 0.2, 1.3, ROSE, 6)
    return lathe(s, (0, 6.7, 0), [(0.1, 0), (0.36, 0.25), (0.1, 0.55)], GOLD, 6)


def good_shield():
    """Faces +Z; y = 0 is its lowest point."""
    s, edge = Shape(), [(-1.7, 4), (1.7, 4), (0, 4.4), (1.65, 2), (-1.65, 2), (0, 0)]
    plate(s, edge, (0, 0.25), GOLD)
    s.hull([(x * 0.86, 0.3 + y * 0.87, 0.2) for x, y in edge] + [(0, 2.4, 0.7)], TEAL)
    return s.add(star(0.85, (PALE, GOLD), 4, 0.4, 0.3, flat=False), (0, 2.4, 0.6))


def good_cuirass():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.1, 0), (1.25, 0.5), (0.95, 1.2), (1.4, 2.5), (1.25, 3.3), (0.5, 3.7)], lambda i, k: (GOLD, STONE, STONE, PALE, GOLD)[i], 8)
    for x in (-1.55, 1.55):
        s.hull([(x + a, y, z) for a, y, z in ((-0.8, 2.6, 0), (0.8, 2.4, 0), (0, 2.5, 0.9), (0, 2.5, -0.9), (0, 3.6, 0))], INDIGO)
    return s.add(star(0.8, (GOLD, PALE), 4, 0.4, 0.3, flat=False), (0, 2, 1.15))


def good_flask():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.45, 0), (0.85, 0.4), (0.85, 0.9), (0.3, 1.4)], lambda i, k: (ROSE, shade(ROSE, 1.25 if k % 2 else 1.1), SLAB)[i], 8)
    lathe(s, (0, 0, 0), [(0.28, 1.35), (0.28, 1.8), (0.4, 1.85), (0.3, 2.2)], lambda i, k: (SLAB, GOLD, WOOD)[i], 6)
    return s


def good_loaf():
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.95, 0, -0.45), (0.95, 0, -0.45), (-0.95, 0, 0.45), (0.95, 0, 0.45), (-0.7, 0.75, 0), (0.7, 0.75, 0), (-1.15, 0.35, 0), (1.15, 0.35, 0), (0, 0.85, 0.2), (0, 0.85, -0.2))], 0xC98A4B)
    for x in (-0.5, 0, 0.5):
        s.box((x, 0.76, 0), (0.16, 0.16, 0.7), 0xF0D9A4, yaw=25)
    return s


def good_scroll():
    s = Shape()
    s.cylinder((-1.0, 0.42, 0), 0.4, 2, 0xF1DFB4, 8, roll=-90)
    for x in (-1.25, 1.0):
        s.cylinder((x, 0.42, 0), 0.24, 0.25, GOLD, 6, roll=-90)
    return s.cylinder((-0.2, 0.42, 0), 0.47, 0.4, ROSE, 8, roll=-90)


def good_trinket():
    """A ring standing in a cushion, with its stone up."""
    s = Shape()
    cut_box(s, (-0.8, 0.8), (0, 0.5), (-0.6, 0.6), VIOLET, 0.2)
    s.add(hoop(0.62, 0.24, 0, GOLD, False, 10), (0, 1.0, 0))
    return s.hull([(x, y, z) for x, y, z in ((-0.4, 1.9, 0), (0.4, 1.9, 0), (0, 1.9, 0.4), (0, 1.9, -0.4), (0, 2.4, 0), (0, 1.4, 0))], LIGHT)


# ---------------------------------------------------------------- workshops: the tool, and its light with the trade's figure over the door
def figure(s, draw):
    """The trade's sign, drawn in light before the eave."""
    one = Shape()
    draw(one)
    return s.add(one, (0, 17.6, 2.9))


def light_ring(s, r, at, thick=0.32, flat=True, sides=20):
    return s.add(hoop(r, thick, 0, LIGHT, flat, sides), at)


def smith():
    s = Shape()
    lathe(s, (0, 0, -8), [(3.6, 0.05), (3.6, 0.7), (3.1, 0.9), (2.5, 1.9)], lambda i, k: (DARK, GOLD, STONE)[i], 8)
    s.hull([(x, y, z - 8) for x, y, z in ((-1.4, 1.9, -0.9), (1.4, 1.9, -0.9), (-1.4, 1.9, 0.9), (1.4, 1.9, 0.9), (-0.8, 2.8, -0.6), (0.8, 2.8, -0.6), (-0.8, 2.8, 0.6), (0.8, 2.8, 0.6))], INK)
    s.hull([(x, y, z - 8) for x, y, z in ((-2, 2.8, -1), (1.8, 2.8, -1), (-2, 2.8, 1), (1.8, 2.8, 1), (-2, 3.9, -1.1), (1.8, 3.9, -1.1), (-2, 3.9, 1.1), (1.8, 3.9, 1.1), (3.7, 3.8, 0))], shade(DARK, 0.8))
    for x in (-7.6,):  # the forge: a furnace held in a claw of ribs, its flue bent up the wall
        lathe(s, (x, 0, -15), [(3.6, 0.05), (3.6, 0.8), (3.1, 1.1), (3.3, 5.6), (2.6, 7.4), (1.3, 8.6), (1.2, 13.6), (1.7, 14.2)], lambda i, k: (DARK, GOLD, tone(STONE, 0.09), shade(STONE, 0.9), INDIGO, INDIGO, GOLD)[i], 10)
        for k in range(5):
            rib(s, (x, 0, -15), [(0.1, 4.2, 1.4), (3, 3.8, 1), (6, 3.7, 1), (9, 2.4, 0.9), (10.5, 2.6, 0.3)], 0.9, yaw=60 + 72 * k)
        plate(s, disc(2.1, (x, 3.3), 10), (-12.2, -11.3), GOLD)
        plate(s, disc(1.6, (x, 3.3), 10), (-11.5, -11.1), INK)
    cut_box(s, (5.2, 10.8), (0.05, 2.4), (-9.6, -7.2), STONE)  # quench trough
    slab(s, (5.6, 10.4), (2.2, 2.55), (-9.2, -7.6), TEAL)
    slab(s, (5, 11), (1.6, 2), (-9.8, -7), GOLD)
    cut_box(s, (4.6, 11), (0.05, 3.2), (-18.4, -15.8), WOOD)
    slab(s, (4.4, 11.2), (3.2, 3.6), (-18.5, -15.5), PALE)
    for k in range(4):  # hammers and tongs over the bench
        x = 5.4 + k * 1.6
        s.beam((x, 5.4, -18.3), (x, 8.4, -18.3), 0.26, WOOD, 5)
        s.box((x, 8.5, -18.2), (1.1, 0.7, 0.6) if k % 2 else (0.5, 1.4, 0.5), DARK)
    slab(s, (4.7, 10.9), (9.4, 9.8), (-18.6, -18), GOLD)
    return s


def smith_glow():
    s = Shape()
    light_ring(s, 3.9, (0, 8.6, -8), 0.5)
    light_ring(s, 2.5, (0, 10, -8))
    for k in range(6):
        a = math.pi * k / 3
        s.hull([(math.sin(a + d) * r, y, -8 + math.cos(a + d) * r) for d, r, y in ((-0.08, 3.6, 8.4), (0.08, 3.6, 8.4), (0, 3.9, 8.6), (0, 1.1, 4.8))], LIGHT)
    s.box((-0.2, 4.1, -8), (3, 0.25, 0.6), LIGHT)
    s.box((-7.6, 3.1, -11.05), (1.9, 1.4, 0.3), LIGHT)

    def hammer(o):
        plate(o, [(-0.4, -3.2), (0.4, -3.2), (0.4, 1), (-0.4, 1)], (0, 0.5), LIGHT)
        plate(o, [(-2.3, 1.1), (1.5, 1.1), (1.5, 3), (-2.3, 3), (2.8, 2.3), (2.8, 1.8)], (0, 0.6), LIGHT)
    return figure(s, hammer)


def carpenter():
    s = Shape()
    for x in (-6.8, 6.8):  # two claws that a beam hangs between, touching nothing
        cut_box(s, (x - 1.7, x + 1.7), (0.05, 1.1), (-10.2, -5.8), DARK)
        slab(s, (x - 1.4, x + 1.4), (1.1, 1.5), (-9.8, -6.2), GOLD)
        for d in (-1, 1):
            rib(s, (x, 0, -8), [(1.2, 1.7, 1), (3.5, 2.2, 1), (6, 2.1, 0.8), (7.8, 1.2, 0.2)], 1.2, yaw=90 - 90 * d)
    for x0, x1, c in ((-9.6, -0.35, WOOD), (0.35, 6.2, WOOD), (6.9, 9.8, shade(WOOD, 1.15))):  # cut in three, the parts just apart
        s.hull([(x, 4.8 + y, -8 + z) for x in (x0, x1) for y, z in ((-1.1, -0.7), (-1.1, 0.7), (1.1, 0.7), (1.1, -0.7), (0.7, 1.1), (-0.7, 1.1), (0.7, -1.1), (-0.7, -1.1))], tone(c, 0.05))
        for x in (x0 + 0.02, x1 - 0.02):
            s.hull([(x + a, 4.8 + math.sin(t) * 0.75, -8 + math.cos(t) * 0.75) for a in (-0.06, 0.06) for t in np.linspace(0, 5.5, 8)], STRAW)
    for k in range(6):  # finished boards against the wall
        s.hull([(x + 0.18 * k, y, z) for x in (-11.2 + k * 1.15, -10.3 + k * 1.15) for y, z in ((0.05, -16.6), (0.05, -17), (10 + k % 3, -18.4), (10 + k % 3, -18.8))], tone((WOOD, STRAW)[k % 2], 0.1))
    cut_box(s, (1.5, 10.8), (2.8, 3.5), (-18.2, -14.6), WOOD)
    for x in (2.4, 9.9):
        for z in (-17.6, -15.2):
            s.hull([(x + a, y, z + b) for y, q in ((0.05, 0.55), (2.9, 0.35)) for a in (-q, q) for b in (-q, q)], shade(WOOD, 0.8))
    s.hull([(x, y, z) for x, y, z in ((3, 3.5, -17), (6, 3.5, -17), (3, 3.5, -16), (6, 3.5, -16), (3.4, 4.3, -16.8), (5, 4.3, -16.2))], INDIGO)  # a plane
    rib(s, (8.6, 3.4, -17), [(0, 0.4, 0.7), (2, 0.6, 0.7), (4, 1.6, 0.6), (5.4, 1.4, 0.2)], 0.7)  # a rib like those on the fronts
    return s


def carpenter_glow():
    s = Shape()
    one = Shape()
    light_ring(one, 2.9, (0, 0, 0), 0.24, False, 18)
    light_ring(one, 1.7, (0, 0, 0), 0.16, False, 14)
    for k in range(10):  # a saw of light, teeth and all
        a = 2 * math.pi * k / 10
        plate(one, [(math.sin(a + d) * r, math.cos(a + d) * r) for d, r in ((-0.12, 2.9), (0.16, 2.9), (0.2, 3.7))], (-0.1, 0.1), LIGHT)
    s.add(one, (0, 5.6, -8), 90)
    light_ring(s, 1.6, (-6.8, 2.2, -8), 0.2, sides=12)
    light_ring(s, 1.6, (6.8, 2.2, -8), 0.2, sides=12)

    def saw(o):
        plate(o, [(-3, -0.4), (1.7, -1.2), (1.7, 1.3), (-3, 0.6)], (0, 0.5), LIGHT)
        for k in range(6):
            x = -2.9 + k * 0.78
            plate(o, [(x, -0.35 - k * 0.13), (x + 0.7, -0.45 - k * 0.13), (x + 0.2, -1.2 - k * 0.13)], (0, 0.5), LIGHT)
        for a, b in ((1.5, 2.1), (3, 3.6)):
            plate(o, [(a, -1.4), (b, -1.4), (b, 1.6), (a, 1.6)], (0, 0.5), LIGHT)
        plate(o, [(1.5, 1.2), (3.6, 1.2), (3.6, 1.8), (1.5, 1.8)], (0, 0.5), LIGHT)
        plate(o, [(1.5, -1.6), (3.6, -1.6), (3.6, -1), (1.5, -1)], (0, 0.5), LIGHT)
    return figure(s, saw)


def mason():
    s = Shape()
    lathe(s, (0, 0, -8.5), [(4.6, 0.05), (4.6, 0.6), (4, 0.9), (3.6, 1.5), (3.6, 1.7)], lambda i, k: (DARK, GOLD, STONE, PALE)[i], 12)
    one = Shape()  # a block of the city in the air, being cut into its parts
    for i in range(2):
        for j in range(2):
            for k in range(2):
                gap, c = 0.28 + 0.5 * (i + j + k == 3), tone((SLATE, BLUSH)[(i + j + k) % 2], 0.05)
                x, y, z = ((-1.75 - gap, 1.75 + gap)[n] for n in (i, j, k))
                cut_box(one, (x - 1.7, x + 1.7), (y - 1.7, y + 1.7), (z - 1.7, z + 1.7), c, 0.22)
    s.add(one, (0, 7.2, -8.5), 45)
    for x, z, h, w in ((-9.2, -16.4, 4, 3), (-9.4, -12.4, 2.2, 2.6), (-6, -17, 1.8, 2.4)):
        cut_box(s, (x - w / 2, x + w / 2), (0.05, h), (z - w / 2, z + w / 2), tone(STONE, 0.08))
    # A statue half out of its stone.
    cut_box(s, (6.6, 10.4), (0.05, 2.6), (-17.6, -14), STONE, 0.3)
    lathe(s, (8.5, 0, -15.8), [(1.5, 2.6), (1.2, 4.6), (0.75, 6), (1.2, 7.6), (0.9, 8.4), (0.4, 8.7)], PALE, 8)
    lathe(s, (8.5, 0, -15.8), [(0.4, 8.6), (0.75, 9.1), (0.6, 9.9), (0.1, 10.3)], PALE, 8)
    s.hull([(8.5 + x, y, z - 15.8) for x, y, z in ((0.6, 3, -1.6), (1.9, 2.6, -1.2), (2, 7, -1.8), (0.4, 9.2, -1.8), (-1.6, 6.8, -1.8), (-1.8, 2.6, -1.2), (0, 3, -2.2))], shade(STONE, 0.88))
    for k, (x, z) in enumerate(((5.4, -9), (6.4, -7.6), (5.2, -11.6))):
        s.rock((x, 0.5, z), (1.5, 1.2, 1.3), tone(STONE), k)
    cut_box(s, (-11.2, -7.4), (0.05, 3), (-8.6, -5.2), WOOD)
    for k in range(3):
        s.beam((-10.8 + k * 1.3, 3.2, -7.8), (-10.4 + k * 1.3, 3.2, -5.6), 0.35, (DARK, GOLD, INK)[k], 5)
    return s


def mason_glow():
    s = Shape()
    one = Shape()
    for y in (-3.95, 3.95):
        light_ring(one, 4.7, (0, y, 0), 0.24, sides=16)
    for x, z in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # four blades of light run down the cuts
        one.box((x * 4.1, 0, z * 4.1), (0.16 if z else 1.0, 7.2, 0.16 if x else 1.0), LIGHT)
    s.add(one, (0, 7.2, -8.5), 45)
    light_ring(s, 3, (0, 1.8, -8.5), 0.3, sides=16)

    def pick(o):
        plate(o, [(-0.35, -3.2), (0.35, -3.2), (0.35, 2.4), (-0.35, 2.4)], (0, 0.5), LIGHT)
        for q in (-1, 1):
            plate(o, [(0, 2.9), (0, 1.9), (q * 1.8, 2.3), (q * 1.8, 1.5), (q * 3.4, 0.4)], (0, 0.55), LIGHT)
    return figure(s, pick)


def tanner():
    s = Shape()
    hide = [(-1.5, 2), (1.5, 2), (2, 0.8), (-2, 0.8), (1.7, -1), (-1.7, -1), (0.8, -2.1), (-0.8, -2.1)]
    for x, z, y, c, yaw in ((-5.2, -9, 6.2, 0xB07A4C, 18), (0.2, -12, 7.6, TEAL, 0), (5.6, -9, 6.2, ROSE, -18)):
        one = Shape()  # a hide drawn tight inside a ring
        one.add(hoop(3.1, 0.42, 8, GOLD, False, 18))
        plate(one, hide, (-0.12, 0.12), c)
        plate(one, [(a * 0.6, b * 0.6) for a, b in hide], (0.08, 0.22), shade(c, 1.16))
        for a, b in hide:
            k = 2.75 / math.hypot(a, b)
            one.beam((a, b, 0), (a * k, b * k, 0), 0.12, PALE, 3)
        for q in (-1, 1):
            rib(one, (0, 0, 0), [(-y + 0.05, 2.4, 0.8), (-y + 1.4, 1.9, 0.6), (-2.6, 1.6, 0.5), (-1.4, 3.3, 0.2)], 0.7, yaw=90 * q)
        s.add(one, (x, y, z), yaw)
    for x, c in ((-9, TEAL), (-4.4, ROSE), (9, 0xC98A4B)):  # vats of dye
        lathe(s, (x, 0, -16), [(1.9, 0.05), (2.1, 0.4), (2.1, 2.8), (2.3, 2.9), (2.3, 3.3)], lambda i, k: (DARK, tone(STONE, 0.08), GOLD, GOLD)[i], 10)
        s.cylinder((x, 3.2, -16), 1.8, 0.24, c, 10)
    for k in range(4):
        s.hull([(1.2 + k * 1.4 + a, y, z) for a in (0, 1.1) for y, z in ((11.6, -18.6), (11.6, -18.2), (5.6 + k % 2 * 1.4, -18), (5.6 + k % 2 * 1.4, -17.7))], tone((0xB07A4C, ROSE, 0x8A5F3E, TEAL)[k], 0.08))
    s.beam((0.8, 11.7, -18.4), (7.2, 11.7, -18.4), 0.4, GOLD, 6)
    return s


def tanner_glow():
    s = Shape()
    for x, z, y in ((-5.2, -9, 6.2), (0.2, -12, 7.6), (5.6, -9, 6.2)):
        s.hull([(x + a, y - 3.6 + b, z + c) for a, b, c in ((-0.45, 0, 0), (0.45, 0, 0), (0, 0, 0.45), (0, 0, -0.45), (0, 0.8, 0), (0, -0.8, 0))], LIGHT)

    def skin(o):
        plate(o, [(-1.3, 1.6), (1.3, 1.6), (1.6, -1), (-1.6, -1)], (0, 0.5), LIGHT)
        for q in (-1, 1):
            plate(o, [(q * 1, 1.6), (q * 1.3, 0.3), (q * 3.1, 2.6), (q * 2.3, 3.1)], (0, 0.5), LIGHT)
            plate(o, [(q * 1.5, -1), (q * 0.5, -1), (q * 2.8, -2.6), (q * 2, -3)], (0, 0.5), LIGHT)
        plate(o, [(-0.7, 1.5), (0.7, 1.5), (0.45, 3), (-0.45, 3)], (0, 0.5), LIGHT)
        plate(o, [(-0.3, -1), (0.3, -1), (0, -3.4)], (0, 0.5), LIGHT)
    return figure(s, skin)


def pot(s, at, r, c):
    lathe(s, at, [(0.45 * r, 0), (0.95 * r, 0.7 * r), (r, 1.3 * r), (0.5 * r, 2 * r), (0.62 * r, 2.3 * r)], lambda i, k: (c, shade(c, 1.12), GOLD if r > 0.8 else c, shade(c, 0.85))[i], 8)


def potter():
    s = Shape()
    lathe(s, (-6.4, 0, -13), [(5.2, 0.05), (5.2, 0.9), (4.7, 1.1), (4.9, 4.6), (4.2, 7.6), (2.6, 9.6), (1.4, 10.4), (1.2, 13.4), (1.8, 14)],
          lambda i, k: (DARK, GOLD, tone(STONE, 0.1), tone(0xC79A8C, 0.08), tone(0xB98478, 0.08), INDIGO, INDIGO, GOLD)[i], 12)
    for k in range(5):
        rib(s, (-6.4, 0, -13), [(0.1, 6, 1.6), (4, 5.4, 1.2), (8, 4.4, 1), (11, 2.6, 0.8), (12.6, 3, 0.2)], 1.1, yaw=100 + 52 * k)
    one = Shape()  # its mouth, turned to the street
    plate(one, disc(2.9, (0, 3.9), 12), (4.2, 5.3), GOLD)
    plate(one, disc(2.3, (0, 3.9), 12), (4.4, 5.55), INK)
    s.add(one, (-6.4, 0, -13), 28)
    lathe(s, (4.6, 0, -7.4), [(1.9, 0.05), (1.9, 0.5), (0.7, 0.8), (0.7, 2.2), (2, 2.5), (2, 2.9)], lambda i, k: (DARK, GOLD, STONE, STONE, PALE)[i], 10)  # the wheel, and the pot that turns over it
    pot(s, (4.6, 3.9, -7.4), 1.5, 0xC98A6B)
    for y in (0.05, 4, 7.6):
        cut_box(s, (2.4, 11.4), (y + 0.3, y + 0.7), (-18.4, -15.6), WOOD if y < 1 else PALE, 0.1)
        for k in range(4):
            pot(s, (3.5 + k * 2.2, y + 0.7, -17), rng.uniform(0.75, 1), (TEAL, 0xC98A6B, VIOLET, PALE, ROSE)[(k + round(y)) % 5])
    for x in (2.2, 11.6):
        slab(s, (x - 0.25, x + 0.25), (0.05, 11), (-18.4, -15.8), GOLD)
    return s


def potter_glow():
    s = Shape()
    a = math.radians(28)
    x, z = -6.4 + math.sin(a) * 5.7, -13 + math.cos(a) * 5.7
    s.hull([(x + p, 3.9 + q, z + r) for p, q, r in ((-1.1, 0, 0), (1.1, 0, 0), (0, 0, 0.6), (0, 0, -0.6), (0, 2, 0), (0, -2, 0))], LIGHT)  # the crystal heart
    light_ring(s, 1.7, (4.6, 3.35, -7.4), 0.26, sides=14)
    light_ring(s, 2.6, (-6.4, 14.2, -13), 0.26, sides=14)

    def jar(o):
        plate(o, [(-1.1, -3), (1.1, -3), (2.3, -0.7), (-2.3, -0.7), (1.9, 0.9), (-1.9, 0.9), (0.9, 1.7), (-0.9, 1.7)], (0, 0.55), LIGHT)
        plate(o, [(-0.75, 1.6), (0.75, 1.6), (1.5, 2.9), (-1.5, 2.9)], (0, 0.5), LIGHT)
        for q in (-1, 1):
            plate(o, [(q * 1.7, 0.9), (q * 2.9, 1.3), (q * 2.6, 0.9)], (0, 0.4), LIGHT)
            plate(o, [(q * 2.9, 1.3), (q * 2.5, 1.2), (q * 1.1, 2.4), (q * 1.4, 2.7)], (0, 0.4), LIGHT)
    return figure(s, jar)


def weaver():
    s = Shape()
    for x in (-5.6, 5.6):  # the loom: two horns with a beam between
        cut_box(s, (x - 1.2, x + 1.2), (0.05, 1), (-12, -7), DARK)
        slab(s, (x - 0.9, x + 0.9), (1, 1.4), (-11.6, -7.4), GOLD)
        rib(s, (x, 0, -9.5), [(1.2, 0.8, 1.7), (5, 0.6, 1.4), (9, 0.9, 1.3), (12, 2.2, 1.2), (14, 2.6, 0.4)], 1.3)
    for y, z, c in ((11.4, -9.4, GOLD), (2.4, -9.4, GOLD), (7.4, -9.4, PALE)):
        s.beam((-5.8, y, z), (5.8, y, z), 0.7, c, 8)
    for k in range(9):  # cloth already woven, in bands of colour
        y = 2.7 + k * 0.52
        slab(s, (-4.7, 4.7), (y, y + 0.5), (-9.5, -9.25 + 0.05 * (k % 2)), (INDIGO, VIOLET, GOLD, VIOLET, INDIGO, TEAL)[k % 6])
    s.hull([(x, y, z) for x in (-4.7, 4.7) for y, z in ((2.6, -9), (2.6, -9.3), (0.2, -6.4), (0.4, -6.2))], VIOLET)
    for i in range(3):  # bolts on the wall
        slab(s, (-11.4, -2.4), (2.2 + i * 3.1, 2.5 + i * 3.1), (-18.5, -16.2), PALE)
        for k in range(4):
            s.cylinder((-10.4 + k * 2.2, 3.4 + i * 3.1, -18.4), 0.85, 2.2, tone((ROSE, TEAL, INDIGO, STRAW, VIOLET)[(k + i * 2) % 5], 0.05), 8, pitch=90)
            s.cylinder((-10.4 + k * 2.2, 3.4 + i * 3.1, -16.4), 0.3, 0.35, GOLD, 6, pitch=90)
    for x in (-11.6, -2.2):
        slab(s, (x - 0.25, x + 0.25), (0.05, 11.2), (-18.4, -16), GOLD)
    for k, c in enumerate((ROSE, TEAL, STRAW)):  # standing spools
        lathe(s, (4 + k * 2.9, 0, -16.4), [(1.1, 0.05), (1.1, 0.5), (0.7, 0.6), (0.95, 1.8), (0.7, 3), (1.1, 3.1), (1.1, 3.5)], lambda i, j, c=c: (GOLD, GOLD, c, c, GOLD, GOLD)[i], 8)
    return s


def weaver_glow():
    s = Shape()
    for k in range(13):  # the warp is light
        x = -4.5 + k * 0.75
        s.hull([(x + a, y, -9.45 + b) for a, b, y in ((-0.1, 0, 11.1), (0.1, 0, 11.1), (0, 0.16, 11.1), (-0.1, 0, 7.4), (0.1, 0, 7.4), (0, 0.16, 7.4))], LIGHT)
    s.hull([(x, y, z) for x, y, z in ((-1.8, 8.6, -8.8), (1.8, 8.6, -8.8), (0, 9.1, -8.8), (0, 8.1, -8.8), (0, 8.6, -8.4))], LIGHT)  # its shuttle

    def spool(o):
        for y in (-3, 2.2):
            plate(o, [(-1.9, y), (1.9, y), (1.9, y + 0.8), (-1.9, y + 0.8)], (0, 0.55), LIGHT)
        for k in range(4):
            plate(o, [(-1.4, -1.9 + k), (1.4, -1.6 + k), (1.4, -0.9 + k), (-1.4, -1.2 + k)], (0, 0.45), LIGHT)
        plate(o, [(1.3, -1.9), (1.4, -1.5), (3.4, -2.6), (3.3, -3)], (0, 0.4), LIGHT)
    return figure(s, spool)


# ---------------------------------------------------------------- stores
def store_door():
    """A broad leaf slid back behind the front; hung, not standing. Its origin is the middle of its foot."""
    s = Shape()
    cut_box(s, (-3.3, 3.3), (0.1, 12), (-0.35, 0.35), INDIGO, 0.15)
    for f in (-1, 1):
        for x in (-2.2, 0, 2.2):
            slab(s, (x - 0.95, x + 0.95), (0.8, 11.3), sorted((f * 0.3, f * 0.55)), tone(VIOLET, 0.08))
        for y in (2, 6, 10):
            slab(s, (-3.3, 3.3), (y, y + 0.6), sorted((f * 0.4, f * 0.75)), GOLD)
        for x in (-2.9, 2.9):
            slab(s, (x - 0.35, x + 0.35), (0.1, 12), sorted((f * 0.3, f * 0.65)), PALE)
    return s


def crate(s, at, w, c, yaw=0):
    one = Shape()
    h = w / 2
    cut_box(one, (-h, h), (0, w), (-h, h), c, 0.12)
    for f in range(4):
        side_ = Shape()
        for y in (0.1, w - 0.55):
            slab(side_, (-h + 0.1, h - 0.1), (y, y + 0.45), (h - 0.05, h + 0.14), shade(c, 0.8))
        side_.hull([(x, y, z) for x, y in ((-h + 0.2, 0.5), (-h + 0.6, 0.5), (h - 0.6, w - 0.5), (h - 0.2, w - 0.5)) for z in (h - 0.05, h + 0.1)], shade(c, 1.14))
        one.add(side_, yaw=90 * f)
    s.add(one, at, yaw)


def barrel(s, at, r, h, c):
    lathe(s, at, [(0.8 * r, 0), (0.95 * r, 0.22 * h), (0.98 * r, 0.3 * h), (0.98 * r, 0.7 * h), (0.95 * r, 0.78 * h), (0.8 * r, h)], lambda i, k: GOLD if i in (1, 3) else tone(c, 0.05), 9)


def sack(s, at, c=STRAW, r=1.2):
    lathe(s, at, [(0.8 * r, 0), (1.1 * r, 0.5 * r), (0.95 * r, 1.4 * r), (0.35 * r, 1.9 * r), (0.55 * r, 2.3 * r)], lambda i, k: (c, c, shade(c, 0.92), GOLD)[i], 7)


def crates():
    """A stack for one corner, about 9 wide and 6 deep. Origin at the middle of its foot."""
    s = Shape()
    crate(s, (-2.6, 0.05, -0.8), 3.6, WOOD, 4)
    crate(s, (1.5, 0.05, -1), 3.4, shade(WOOD, 1.12), -7)
    crate(s, (-1.1, 3.75, -1), 3, shade(VIOLET, 0.95), 12)
    crate(s, (-2.6, 0.05, 2.1), 1.9, TEAL, 20)
    barrel(s, (4.4, 0.05, 0.6), 1.3, 3.6, WOOD)
    barrel(s, (1.4, 3.5, -0.9), 1, 2.6, shade(WOOD, 0.86))
    sack(s, (0.6, 0.05, 2.2))
    return s


def cart():
    """A flat-bed skiff that rides on rings of light instead of wheels; y = 0 is the ground under it."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-2.6, 2.3, -4), (2.6, 2.3, -4), (-2.6, 2.3, 3.4), (2.6, 2.3, 3.4), (-1.7, 1.5, -3.2), (1.7, 1.5, -3.2), (-1.7, 1.5, 2.8), (1.7, 1.5, 2.8), (0, 2.1, 5.6))], INDIGO)
    slab(s, (-2.4, 2.4), (2.3, 2.6), (-3.8, 3.3), WOOD)
    for x in (-2.75, 2.75):
        s.hull([(x + a, y, z) for a in (-0.2, 0.2) for y, z in ((2.2, -4.2), (3.9, -4.4), (2.2, 3.5), (3.4, 3.5), (3.3, 5))], PALE)
        slab(s, sorted((x - 0.3, x + 0.3)), (3.4, 3.75), (-4.2, 3.2), GOLD)
        for z in (-2.4, 2.2):
            s.add(hoop(1.15, 0.3, 4, GOLD, True, 12), (x * 0.98, 1.2, z))
            s.hull([(x * 0.98 + a, y, z + b) for a, b, y in ((-0.5, 0, 1.2), (0.5, 0, 1.2), (0, 0.5, 1.2), (0, -0.5, 1.2), (0, 0, 1.9), (0, 0, 0.5))], LIGHT)
    crate(s, (-0.9, 2.62, -2), 2.4, WOOD, 8)
    crate(s, (1.1, 2.62, 1.2), 1.8, TEAL, -14)
    sack(s, (-1.1, 2.62, 1.3), STRAW, 0.95)
    return s


def stall():
    """Three open stalls along the back, each with its trough and hay. Beasts later stand here."""
    s = Shape()
    for x in (-11.4, -3.9, 3.9, 11.4):
        s.hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((0.05, -18.8), (6.6, -18.8), (0.05, -8.6), (4, -8.6), (5, -13))], INDIGO)
        s.hull([(x + a, y, z) for a in (-0.5, 0.5) for y, z in ((6.5, -18.8), (7.1, -18.8), (3.9, -8.4), (4.5, -8.4), (5, -13), (5.5, -13))], GOLD)
        rib(s, (x, 0, -8.6), [(0.05, 0.6, 1.4), (3, 0.6, 1.2), (6, 1.4, 1), (8, 1, 0.2)], 1.1)
    for x in (-7.6, 0, 7.6):
        s.hull([(x + a, y, z) for a, z, y in ((-2.9, -18.7, 3), (2.9, -18.7, 3), (-2.9, -16.4, 3), (2.9, -16.4, 3), (-2.5, -18.7, 1), (2.5, -18.7, 1), (-2.5, -17, 1), (2.5, -17, 1))], STONE)
        slab(s, (x - 3, x + 3), (2.8, 3.2), (-16.6, -16.2), GOLD)
        for k in range(4):
            s.rock((x - 1.9 + k * 1.25, 3.2, -17.5), (1.8, 1.3, 1.6), tone(STRAW, 0.08), k)
        s.rock((x + 1.4, 0.4, -14), (3, 1.1, 2.6), tone(STRAW, 0.06), 9)
        s.add(star(1.5, (GOLD, PALE), 4, 0.36, 0.25, flat=False), (x, 9.4, -18.75))
    for x in (-3.9, 3.9):  # saddles over the partitions
        s.hull([(x + a, y, z) for a, y, z in ((-1.1, 4.3, -10.8), (1.1, 4.3, -10.8), (-1.1, 4.3, -13), (1.1, 4.3, -13), (0, 5.9, -11.2), (0, 6.2, -13), (0, 5.4, -12))], ROSE)
    return s


def silo():
    """The granary's drum hangs in the air and lets its grain fall in a steady stream onto the heap below."""
    s = Shape()
    lathe(s, (0, 0, -11), [(0.7, 5.8), (1.1, 6.1), (4.6, 8.6), (4.9, 9), (4.9, 13.4), (5.1, 13.6), (5.1, 14.2), (3.8, 14.8)],
          lambda i, k: (GOLD, shade(STONE, 0.92 + 0.08 * (k % 2)), GOLD, tone((PALE, STONE)[k % 2], 0.04), GOLD, GOLD, INDIGO)[i], 14)
    for k in range(4):  # the claw it hangs between, standing clear of the way in
        rib(s, (0, 0, -11), [(0.05, 7.6, 1.6), (4, 7, 1.4), (8, 7.2, 1.3), (11.5, 6.4, 1.2), (14.2, 6.9, 0.3)], 1.2, yaw=45 + 90 * k)
    lathe(s, (0, 0, -11), [(4.2, 0.05), (3.4, 0.9), (1.9, 2.1), (0.4, 3.2), (0.28, 5.9)], lambda i, k: tone(STRAW, 0.07), 11)
    for x, z in ((-10, -5.4), (-10.4, -8.4), (10, -5.6), (10.3, -8.6), (-9.8, -17), (9.8, -17), (7.4, -17.4)):
        sack(s, (x, 0.05, z), tone(STRAW, 0.06), rng.uniform(1.1, 1.4))
    return s


# ---------------------------------------------------------------- the inn: its own shell, 38 wide, a common room and rooms over it
INN_W, INN_D, INN_UP = 18.7, 23.6, 18.0


def inn_base():
    s, w = Shape(), INN_W
    slab(s, (-w, w), (-12, -1.1), (-INN_D, 0.1), DARK)
    slab(s, (-w - 0.1, w + 0.1), (-1.1, -0.14), (-INN_D - 0.2, 0.7), PALE)
    courses(s, (-w, w), (-4.6, -1.2), 0.1, 3.3, 8, shade(STONE, 0.86), 0.09, 0.5)
    for i in range(7):
        for j in range(4):
            x, z = -w + 0.5 + i * 5.27, -INN_D + 0.5 + j * 5.8
            slab(s, (x + 0.09, x + 5.18), (-0.5, 0), (z + 0.09, z + 5.71), tone((PALE, 0xC9B7A6, STONE)[(i + 2 * j) % 3], 0.05))
    return s


def inn_side():
    s = Shape()
    slab(s, (-0.5, 0.5), (0.02, 34.4), (-INN_D + 1, -0.2), shade(CREAM, 0.88))
    slab(s, (-0.62, 0.62), (0.02, 1.4), (-INN_D + 1.2, -0.9), INDIGO)
    for y in (13, 31):
        slab(s, (-0.68, 0.68), (y, y + 0.7), (-INN_D + 1.2, -0.9), TRIM)
    for f in (-1, 1):
        one = Shape()
        for y0, y1 in ((1.6, 12.8), (18.4, 30.8)):
            courses(one, (1 if f > 0 else -INN_D + 1.4, INN_D - 1.4 if f > 0 else -1), (y0, y1), 0.5, 2.9, 4, CREAM, 0.06, 0.2)
        s.add(one, (0, 0, 0), 90 * f)
    rib(s, (0, 0, 0), [(-6, 0.9, 1.6), (0, 1.1, 1.8), (10, 0.7, 1.6), (17, 1.1, 1.6), (25, 0.8, 1.6), (32, 1.6, 1.6), (37, 3.4, 1.4), (42, 4.2, 1), (46, 3, 0.3)], 1.6)
    return slab(s, (-0.78, 0.78), (0, 2), (-0.2, 1.4), TRIM)


def inn_back():
    s, w, z = Shape(), INN_W, -INN_D
    slab(s, (-w, w), (0.02, 34.4), (z, z + 0.9), shade(CREAM, 0.88))
    slab(s, (-w, w), (0.02, 1.4), (z + 0.8, z + 1.4), INDIGO)
    for y0, y1 in ((1.6, 12.8), (18.4, 30.8)):
        courses(s, (-w, w), (y0, y1), z + 0.9, 2.9, 7, CREAM, 0.06, 0.25)
    for y in (13, 31):
        slab(s, (-w, w), (y, y + 0.7), (z + 0.8, z + 1.5), TRIM)
    courses(s, (-w, w), (6, 33.6), z, 3.9, 6, CREAM, 0.08, -0.35)
    return s


def inn_front():
    """One side of a front: a low wall and a broad pointed window. Alike on both faces. 12 wide, middle at its origin."""
    s = Shape()
    for x in (-5.4, 5.4):
        slab(s, (x - 0.75, x + 0.75), (0.02, 13), (-0.6, 0.6), CREAM)
    slab(s, (-4.8, 4.8), (0.02, 3), (-0.6, 0.6), shade(STONE, 0.94))
    for x0, x1 in ((-4.8, -0.02), (4.8, 0.02)):  # over the arch
        s.hull([(x, y, z) for x, y in ((x0, 13), (x1, 13), (x0, 8.6), (x1, 12.2)) for z in (-0.6, 0.6)], CREAM)
    for f in (-1, 1):
        one = Shape()
        courses(one, (-6.1, 6.1), (0.2, 2.8), 0.6, 1.3, 5, BLUSH, 0.08, 0.3)
        slab(one, (-6.15, 6.15), (3, 3.6), (0.3, 1.25), TRIM)
        for q in (-1, 1):
            plate(one, [(q * 4.8, 3.6), (q * 4.2, 3.6), (q * 4.8, 8.7), (q * 4.2, 8.4)], (0.3, 1), PALE)
            plate(one, [(q * 4.8, 8.7), (q * 4.2, 8.4), (0, 12.4), (0, 11.4)], (0.3, 1), PALE)
            plate(one, [(q * 4.4, 6.4), (q * 0.1, 6.4), (q * 0.1, 6.75), (q * 4.4, 6.75)], (0.2, 0.55), TRIM)
        plate(one, [(-0.2, 3.6), (0.2, 3.6), (0.2, 11.4), (-0.2, 11.4)], (0.2, 0.65), TRIM)
        s.add(one, yaw=0 if f > 0 else 180)
    return s


def inn_window():
    s = Shape()
    return plate(s, [(-4.4, 3.5), (4.4, 3.5), (4.4, 8.6), (-4.4, 8.6), (0, 11.8)], (-0.15, 0.15), WARM)


def inn_deck():
    """Beam over the front, the floor behind it and the balcony before it. It stops short of the stair along the back wall. y = 0 is
    its top. A second one carries the roof."""
    s, w = Shape(), INN_W - 0.7
    slab(s, (-w, w), (-1, -0.14), (-17.8, 3.6), shade(STONE, 0.9))
    for i in range(6):
        for j in range(3):
            slab(s, (-w + 0.1 + i * 5.98, -w + 5.9 + i * 5.98), (-0.4, 0), (-17.7 + j * 5.8, -12.05 + j * 5.8), tone((WOOD, shade(WOOD, 1.14))[(i + j) % 2], 0.05))
    slab(s, (-w, w), (-5, -1), (-1.2, 0.5), STONE)
    slab(s, (-w, w), (-5, -4.2), (-1.4, 0.9), PALE)
    courses(s, (-w, w), (-4.1, -1.7), 0.5, 2.4, 10, BLUSH, 0.09, 0.4)
    slab(s, (-w - 0.1, w + 0.1), (-1.5, 0), (-0.25, 4.2), TRIM)
    for x in (-15, -9, -3, 3, 9, 15):
        slab(s, (x - 0.4, x + 0.4), (-1.7, -1), (-17.7, -1.5), TRIM if x % 2 == 0 else PALE)
        s.hull([(x + a, y, z) for a in (-0.5, 0.5) for y, z in ((-1.3, 0.4), (-1.3, 3.9), (-5.4, 0.6), (-3.2, 1.6))], PALE)
    return s


def inn_rail():
    """A railing 26 wide, middle at its origin."""
    s = Shape()
    slab(s, (-13, 13), (0.02, 0.5), (-0.4, 0.4), PALE)
    cut_box(s, (-13.2, 13.2), (3.2, 3.7), (-0.5, 0.5), GOLD, 0.12)
    for k in range(14):
        x = -12.35 + k * 1.9
        s.hull([(x + a, y, z) for a, y, z in ((-0.35, 0.5, 0), (0.35, 0.5, 0), (0, 0.5, 0.3), (0, 0.5, -0.3), (-0.55, 1.9, 0), (0.55, 1.9, 0), (0, 1.9, 0.35), (0, 1.9, -0.35), (0, 3.3, 0))], (PALE, INDIGO)[k % 2])
    return s


def inn_stair():
    """Climbs along the back wall towards +X in fifteen steps to a landing. Solid to the floor, so nobody is caught under it."""
    s, count, run, x0 = Shape(), 15, 1.7, -12
    for k in range(count):
        y = INN_UP * (k + 1) / count
        slab(s, (x0 + k * run, x0 + (k + 1) * run - 0.01), (0.05, y), (-22.5, -18), tone((PALE, STONE)[k % 2], 0.04))
        slab(s, (x0 + k * run - 0.14, x0 + k * run + 0.2), (y - 0.35, y + 0.06), (-22.4, -17.85), GOLD)
    slab(s, (x0 + count * run, 17.8), (INN_UP - 6, INN_UP), (-22.5, -17.81), shade(STONE, 0.95))
    slab(s, (x0 + count * run + 0.01, 17.8), (0.05, INN_UP - 6), (-22.5, -18.3), INDIGO)
    for k in range(5):  # the side below the steps is panelled
        a = x0 + 3 + k * 4.6
        h = (a - x0) / run * INN_UP / count
        if h > 3:
            plate(s, [(a, 0.6), (a + 4, 0.6), (a + 4, h - 0.6), (a, h - 1.2)], (-18.1, -17.75), (INDIGO, VIOLET)[k % 2])
    return s


def inn_room():
    """A wall between two rooms, with a bed, chest and table on each side of it. z = 0 is its end by the window."""
    s = Shape()
    slab(s, (-0.4, 0.4), (0.02, 12.6), (-11, -0.2), PALE)
    slab(s, (-0.55, 0.55), (0.02, 1.2), (-11.1, -0.3), INDIGO)
    slab(s, (-0.55, 0.55), (12, 12.6), (-11.1, -0.3), GOLD)
    for f in (-1, 1):
        cut_box(s, sorted((f * 0.7, f * 4.3)), (0.5, 1.6), (-10.6, -3.4), WOOD, 0.2)
        cut_box(s, sorted((f * 0.9, f * 4.1)), (1.5, 2.3), (-10.4, -3.6), PALE, 0.3)
        cut_box(s, sorted((f * 0.75, f * 4.25)), (2, 2.6), (-8, -3.3), (TEAL, ROSE)[f > 0], 0.25)
        cut_box(s, sorted((f * 1.3, f * 3.7)), (2.2, 2.9), (-10.2, -8.6), 0xF6F1E8, 0.25)
        s.hull([(f * x, y, z) for x, y in ((0.6, 0.5), (4.4, 0.5), (0.6, 4), (4.4, 4), (2.5, 5.8)) for z in (-10.95, -10.5)], INDIGO)
        cut_box(s, sorted((f * 0.7, f * 2.7)), (0.05, 2.3), (-2.8, -0.8), WOOD)
        slab(s, sorted((f * 0.6, f * 2.8)), (2.3, 2.6), (-2.9, -0.7), GOLD)
    return s


def inn_bar():
    """The long counter by the door, with casks hung in rings behind it. The keeper stands between, against +X."""
    s = Shape()
    cut_box(s, (-1.1, 1.1), (0.05, 3.3), (-6, 6), INDIGO, 0.2)
    for k in range(5):
        slab(s, (-1.3, -1.05), (0.7, 2.7), (-5.4 + k * 2.3, -3.8 + k * 2.3), VIOLET)
    cut_box(s, (-1.6, 1.4), (3.3, 3.9), (-6.4, 6.4), WOOD, 0.18)
    slab(s, (-1.4, 1.2), (3.05, 3.35), (-6.2, 6.2), GOLD)
    slab(s, (-2.1, -1.2), (0.6, 0.9), (-5.8, 5.8), GOLD)
    for k in range(4):  # stools
        z = -4.8 + k * 3.2
        lathe(s, (-3.5, 0, z), [(0.9, 0.05), (0.8, 0.3), (0.25, 0.5), (0.25, 1.9), (0.95, 2.1), (0.95, 2.5)], lambda i, j: (DARK, GOLD, GOLD, GOLD, ROSE)[i], 8)
    for z in (-4, -1.4, 2.8):  # cups
        lathe(s, (-0.5, 3.9, z), [(0.3, 0), (0.42, 0.7), (0.36, 0.75)], GOLD, 7)
    return s


def inn_casks():
    """Casks and bottles on the wall behind the bar, facing +Z; z = 0 is the wall."""
    s = Shape()
    for x in (-4, 0, 4):
        s.cylinder((x, 6.7, 0.2), 1.6, 2.4, WOOD, 10, pitch=90)
        s.add(hoop(1.72, 0.3, 4, GOLD, False, 12), (x, 6.7, 1.7))
        s.cylinder((x, 6.7, 2.6), 1.2, 0.14, shade(WOOD, 1.2), 10, pitch=90)
        s.box((x, 5.8, 2.9), (0.3, 0.6, 0.6), GOLD)
    for y in (3.2, 9.2):
        slab(s, (-6, 6), (y, y + 0.35), (0.05, 1.7), PALE)
        slab(s, (-6, 6), (y, y + 0.2), (1.65, 1.85), GOLD)
    for k in range(9):
        lathe(s, (-5 + k * 1.25, 9.55, 0.9), [(0.4, 0), (0.42, 0.9), (0.16, 1.3), (0.16, 1.9)], (ROSE, TEAL, GREEN, VIOLET, STRAW)[k % 5], 6)
    return s


def inn_table():
    """A round table and four stools."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.4, 0.05), (1.2, 0.4), (0.4, 0.7), (0.4, 2.5), (2.4, 2.9), (2.5, 3.2), (2.4, 3.4)], lambda i, k: (DARK, GOLD, GOLD, INDIGO, GOLD, tone(WOOD, 0.05))[i], 10)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, z = math.sin(a) * 3.9, math.cos(a) * 3.9
        lathe(s, (x, 0, z), [(0.8, 0.05), (0.55, 0.4), (0.55, 1.6), (0.95, 1.8), (0.95, 2.2)], lambda i, j: (DARK, WOOD, GOLD, (ROSE, TEAL)[k % 2])[i], 8)  # noqa: B023
    lathe(s, (0.7, 3.4, 0.3), [(0.35, 0), (0.45, 0.8), (0.3, 0.9)], GOLD, 7)
    lathe(s, (-0.8, 3.4, -0.4), [(0.75, 0), (0.9, 0.2), (0.3, 0.25)], PALE, 8)
    return s


def inn_hearth():
    """Against the wall, facing +Z: a pointed mouth between two ribs. Its fire is light, a mesh of its own."""
    s = Shape()
    for q in (-1, 1):
        slab(s, sorted((q * 2.6, q * 4.6)), (0.05, 8), (0.1, 2.6), STONE)
        s.hull([(q * x, y, z) for x, y in ((4.6, 8), (0.02, 8), (2.6, 5), (4.6, 5), (0.02, 7.2)) for z in (0.1, 2.6)], shade(STONE, 1.06))
        plate(s, [(q * 2.6, 0.5), (q * 3.2, 0.5), (q * 2.6, 5.1), (q * 3.2, 5.4)], (2.5, 3), GOLD)
        plate(s, [(q * 2.6, 5.1), (q * 3.2, 5.4), (0, 7.3), (0, 8.1)], (2.5, 3), GOLD)
        rib(s, (q * 4.5, 0, 0), [(0.05, 3.3, 3.1), (5, 3, 2.8), (9, 3.4, 2.4), (11.6, 4.2, 1), (13, 3.6, 0.3)], 1.1)
    slab(s, (-2.7, 2.7), (0.05, 7.6), (0.05, 0.4), INK)
    cut_box(s, (-5, 5), (0.05, 0.6), (0.1, 4.4), DARK, 0.15)
    cut_box(s, (-5.2, 5.2), (8, 8.7), (0.1, 3.3), PALE, 0.15)
    return s.hull([(x, y, z) for x, y, z in ((-3, 8.7, 0.1), (3, 8.7, 0.1), (-3, 8.7, 2.4), (3, 8.7, 2.4), (-1.3, 12.6, 0.1), (1.3, 12.6, 0.1), (-1.3, 12.6, 1.4), (1.3, 12.6, 1.4))], INDIGO)


def inn_fire():
    s = Shape()
    for x, z, h in ((-1.5, 1.3, 2.4), (-0.6, 1.7, 3.6), (0.3, 1.3, 4.6), (1.1, 1.7, 3.2), (1.7, 1.2, 2.1)):
        s.hull([(x + a * 0.55, 0.7 + b * h, z + c * 0.45) for a, b, c in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


def lamp():
    """A lantern of light that hangs in the air; its origin is its middle."""
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.05, -1.5), (0.8, -0.3), (0.8, 0.3), (0.05, 1.5)], lambda i, k: shade(WARM, (1, 0.85)[k % 2]), 6)


def draw_inn(s, z):
    plate(s, [(-1.9, -2.7), (0.9, -2.7), (0.9, 0.5), (-1.9, 0.5)], (z, z + 0.5), GOLD)  # a full cup under a new moon
    plate(s, [(-2.1, 0.3), (1.1, 0.3), (0.9, 1.1), (-1.8, 1.1), (-0.5, 1.5)], (z, z + 0.65), 0xF6F1E8)
    for a, b in (((0.9, -0.2), (1.9, -0.5)), ((1.9, -0.5), (1.9, -1.8)), ((1.9, -1.8), (0.9, -2.1))):
        s.beam((*a, z + 0.25), (*b, z + 0.25), 0.42, GOLD, 4)
    for x in (-1.3, -0.5, 0.3):
        plate(s, [(x - 0.18, -2.3), (x + 0.18, -2.3), (x + 0.18, 0), (x - 0.18, 0)], (z + 0.45, z + 0.62), PALE)
    for k in range(7):
        a, b = math.radians(-60 + k * 34), math.radians(-60 + (k + 1) * 34)
        ring = [(1.9 + math.cos(t) * r, 2 + math.sin(t) * r) for t, r in ((a, 1.35), (b, 1.35), (a, 1.35 - 0.62 * math.sin(math.pi * k / 7)), (b, 1.35 - 0.62 * math.sin(math.pi * (k + 1) / 7)))]
        plate(s, ring, (z, z + 0.4), SLAB)


def inn_roof():
    """Two storeys of roof: the sweep, with a tall gable over the door."""
    s = roof_sweep(3.4, -INN_D - 0.6, INN_W - 0.3, INN_W - 0.6, 14, (VIOLET, shade(VIOLET, 0.84)), 12)
    z = 3.8
    s.hull([(x, y, q) for x, y in ((-5, 1), (5, 1), (-5, 6), (5, 6), (0, 14.6)) for q in (z - 0.6, -9)], CREAM)
    window(s, 0, 2.4, 4.4, 7.4, z - 0.5, PANE)
    for q in (-1, 1):
        for (x0, y0), (x1, y1) in (((6.6, 4.2), (4, 7.6)), ((4, 7.6), (1.9, 11.6)), ((1.9, 11.6), (0, 16))):
            s.hull([(q * x, y + d, zz) for x, y in ((x0, y0), (x1, y1)) for d in (0, 0.9) for zz in (z + 0.8, -9)], tone(VIOLET, 0.05))
            s.hull([(q * x, y + d, zz) for x, y in ((x0, y0), (x1, y1)) for d in (-0.4, 1.3) for zz in (z + 0.7, z + 1.4)], TRIM)
    return s.hull([(x, y, z + 1 + d) for x, y, d in ((-0.7, 15.6, 0), (0.7, 15.6, 0), (0, 15.6, 0.7), (0, 15.6, -0.7), (0, 21, 0))], PALE)


def inn_band():
    s, w = Shape(), INN_W - 1.4
    for z in (-1.2, -INN_D + 1.2):
        slab(s, (-w, w), (0.2, GAP - 0.2), (z - 0.3, z + 0.3), LIGHT)
    for x in (-w, w):
        slab(s, (x - 0.3, x + 0.3), (0.2, GAP - 0.2), (-INN_D + 1.6, -1.6), LIGHT)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_wayhaven_trades")
    kit.mesh("WT_BASE", base())
    kit.mesh("WT_BACK", back())
    for name, color, post in (("CREAM", CREAM, PALE), ("SLATE", SLATE, LAVENDER), ("BLUSH", BLUSH, CREAM)):
        kit.mesh(f"WT_SIDE_{name}", side(color, post))
    kit.mesh("WT_LINTEL", lintel())
    kit.mesh("WT_BAND_GLOW", band(), solid=False)
    kit.mesh("WT_LOFT_GLOW", loft_light(), solid=False)
    for name, color in (("LAVENDER", LAVENDER), ("BLUSH", BLUSH), ("SAGE", SAGE)):
        kit.mesh(f"WT_LOFT_{name}", loft(color))
        kit.fit(f"WT_LOFT_{name}", "WT_LOFT_GLOW")
    kit.mesh("WT_ROOF_SWEEP", roof_sweep(), solid=False)
    kit.mesh("WT_ROOF_SPIRE", roof_spire(), solid=False)
    kit.mesh("WT_STEPS", steps())
    kit.fit("WT_BASE", "WT_BACK")
    kit.fit("WT_BASE", "WT_LINTEL")

    kit.mesh("WT_COUNTER", counter())
    for name, colors in (("ROSE", (ROSE, PALE)), ("TEAL", (TEAL, PALE)), ("GREEN", (GREEN, 0xF1DFB4))):
        kit.mesh(f"WT_AWNING_{name}", awning(*colors), solid=False)
    kit.mesh("WT_SHELF", shelf())
    kit.mesh("WT_PEDESTAL", pedestal())
    kit.mesh("WT_RACK", rack())
    kit.mesh("WT_STAND", stand())
    kit.mesh("WT_BIN", bin_())
    kit.mesh("WT_SIGN_RING", hoop(5.3, 0.5, 8, flat=False, sides=18), solid=False, anim="Roll")
    figures = dict(WEAPONS=draw_sword, ARMOUR=draw_shield, POTIONS=draw_flask, FOOD=draw_loaf, MAPS=draw_map, TRINKETS=draw_ring, INN=draw_inn)
    for name, draw in figures.items():
        kit.mesh(f"WT_SIGN_{name}", sign(draw), solid=False, anim="Float")
    goods = dict(SWORD=good_sword, SHIELD=good_shield, CUIRASS=good_cuirass, FLASK=good_flask, LOAF=good_loaf, SCROLL=good_scroll, TRINKET=good_trinket)
    for name, make in goods.items():
        kit.mesh(f"WT_GOOD_{name}", make(), solid=False)
    crafts = dict(CARPENTER=(carpenter, carpenter_glow, "Motes"), MASON=(mason, mason_glow, "Glow"),
                  TANNER=(tanner, tanner_glow, "Glow"), POTTER=(potter, potter_glow, "Glow"), WEAVER=(weaver, weaver_glow, "Motes"))
    for name, (tool, light, effect) in crafts.items():
        kit.mesh(f"WT_{name}", tool())
        kit.mesh(f"WT_{name}_GLOW", light(), solid=False, effect=effect, emit=(0, 8, -8))
        kit.fit(f"WT_{name}", f"WT_{name}_GLOW")
    kit.mesh("WT_DOOR", store_door())
    kit.mesh("WT_CRATES", crates())
    kit.mesh("WT_CART", cart(), anim="Hover")
    kit.mesh("WT_STALLS", stall())
    kit.mesh("WT_SILO", silo())

    kit.mesh("WT_INN_BASE", inn_base())
    kit.mesh("WT_INN_SIDE", inn_side())
    kit.mesh("WT_INN_BACK", inn_back())
    kit.mesh("WT_INN_FRONT", inn_front())
    kit.mesh("WT_INN_WINDOW_GLOW", inn_window(), solid=False)
    kit.fit("WT_INN_FRONT", "WT_INN_WINDOW_GLOW")
    kit.mesh("WT_INN_DECK", inn_deck())
    kit.mesh("WT_INN_RAIL", inn_rail())
    kit.mesh("WT_INN_STAIR", inn_stair())
    kit.mesh("WT_INN_ROOM", inn_room())
    kit.mesh("WT_INN_BAR", inn_bar())
    kit.mesh("WT_INN_CASKS", inn_casks())
    kit.mesh("WT_INN_TABLE", inn_table())
    kit.mesh("WT_INN_HEARTH", inn_hearth())
    kit.mesh("WT_INN_FIRE_GLOW", inn_fire(), solid=False, anim="Flicker", effect="Fire")
    kit.fit("WT_INN_HEARTH", "WT_INN_FIRE_GLOW")
    kit.mesh("WT_LAMP_GLOW", lamp(), solid=False, anim="Hover", effect="Lamp")
    kit.mesh("WT_INN_BAND_GLOW", inn_band(), solid=False)
    kit.mesh("WT_INN_ROOF", inn_roof(), solid=False)

    # Where goods stand. What stands there depends on the shop, so stock() sets it out.
    for y in range(3):
        for x in range(3):
            kit.show("WT_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.45 - 2.45, 2.97 + 3 * y, 1.3), (2.2, 2.5, 2))
    for x in range(3):
        kit.show("WT_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 4, 1.15), (3.6, 7.5, 1.2), kind="wall")
    kit.show("WT_PEDESTAL", "TOP", (0, 3.42, 0), (3, 4, 3))
    kit.show("WT_STAND", "BODY", (0, 3.4, 0), (4, 4, 2.6), kind="worn")
    for x in range(4):
        kit.show("WT_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0), (2.8, 3, 2.4))
    for y in range(2):
        for x in range(2):
            kit.show("WT_BIN", f"BIN_{y + 1}_{x + 1}", (x * 2.4 - 1.2, 2.05 + 1.05 * y, 0.75 - 1.45 * y), (2.3, 2, 1.8))

    trades(kit)
    kit.free(*kit.meshes)  # floors are set from the ground under each lot, with footings that go below it
    kit.finish()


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


def stock(kit, mesh, slots=None):
    """Set stand-ins out on the host placed last. The game later puts real items in the same slots."""
    host = next(k for k in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[k]["mesh"]])
    p = kit.placements[host]
    kit.meshes[mesh]["stand_in"] = True
    for slot, spec in kit.meshes[p["mesh"]]["slots"].items():
        if slots and slot not in slots:
            continue
        q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
        kit.place(mesh, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=p["scale"])
        kit.placements[-1].update(of=host, slot=slot)


def shell(kit, put, scale, storeys, n):
    """Everything about a trade's building that does not depend on the trade."""
    put(kit, "WT_BASE", scale=scale)
    put(kit, "WT_STEPS", scale=min(scale, 1.25))
    put(kit, "WT_LAMP_GLOW", 0, 11.6 * scale, -11 * scale)
    for x in (-1, 1):
        put(kit, f"WT_SIDE_{('CREAM', 'SLATE', 'BLUSH')[n % 3]}", x * 12.95 * scale, 0, 0, x * 3.4, scale)
    y = WALL
    for _ in range(storeys):
        put(kit, "WT_BAND_GLOW", 0, y * scale, scale=scale)
        put(kit, f"WT_LOFT_{('LAVENDER', 'SAGE', 'BLUSH')[(n + n // 3) % 3]}", 0, (y + GAP) * scale, scale=scale * 0.98)  # a little in from the neighbours
        y += GAP + LOFT
    put(kit, "WT_BAND_GLOW", 0, y * scale, scale=scale)
    put(kit, f"WT_ROOF_{('SWEEP', 'SPIRE')[n % 2]}", 0, (y + GAP) * scale, scale=scale)


SHOPS = {  # awning, then what stands at the back: (mesh, x, z, yaw, goods)
    "Weapons": ("ROSE", [("RACK", -6.2, -18.9, 0, "SWORD"), ("RACK", 6.2, -18.9, 0, "SWORD"), ("PEDESTAL", -9.6, -9.5, 0, "SHIELD"), ("PEDESTAL", 9.6, -9.5, 0, "SHIELD")], None),
    "Armour": ("TEAL", [("RACK", 0, -18.9, 0, "SHIELD"), ("STAND", -9.4, -15.5, 12, "CUIRASS"), ("STAND", 9.4, -15.5, -12, "CUIRASS"), ("STAND", -9.6, -8.8, 25, "CUIRASS"), ("STAND", 9.6, -8.8, -25, "CUIRASS")], "SHIELD"),
    "Potions": ("TEAL", [("SHELF", -8.2, -18.9, 0, "FLASK"), ("SHELF", 0, -18.9, 0, "FLASK"), ("SHELF", 8.2, -18.9, 0, "FLASK"), ("PEDESTAL", -9.6, -9.5, 0, "FLASK"), ("PEDESTAL", 9.6, -9.5, 0, "FLASK")], "FLASK"),
    "Food": ("GREEN", [("SHELF", -4.2, -18.9, 0, "LOAF"), ("SHELF", 4.2, -18.9, 0, "LOAF"), ("BIN", -9.8, -10, 25, "LOAF"), ("BIN", 9.8, -10, -25, "LOAF"), ("BIN", -10.3, -15.8, 35, "LOAF"), ("BIN", 10.3, -15.8, -35, "LOAF")], "LOAF"),
    "Maps": ("ROSE", [("SHELF", -8.2, -18.9, 0, "SCROLL"), ("SHELF", 0, -18.9, 0, "SCROLL"), ("SHELF", 8.2, -18.9, 0, "SCROLL"), ("PEDESTAL", -9.6, -9.5, 0, "SCROLL"), ("PEDESTAL", 9.6, -9.5, 0, "SCROLL")], "SCROLL"),
    "Trinkets": ("GREEN", [("SHELF", 0, -18.9, 0, "TRINKET"), ("PEDESTAL", -9.8, -16, 0, "TRINKET"), ("PEDESTAL", 9.8, -16, 0, "TRINKET"), ("PEDESTAL", -9.8, -9.5, 0, "TRINKET"), ("PEDESTAL", 9.8, -9.5, 0, "TRINKET")], "TRINKET"),
}


def shop(kit, r, y, n):
    put, k = at_lot(r, y), r["wide"] / WIDE
    cloth, fittings, on_top = SHOPS[r["name"]]
    shell(kit, put, k, int(r["tall"] >= 20), n)
    put(kit, f"WT_AWNING_{cloth}", scale=k)
    put(kit, f"WT_SIGN_{r['name'].upper()}", 0, 17.9 * k, 3.6 * k)
    put(kit, "WT_SIGN_RING", 0, 17.9 * k, 4 * k)
    put(kit, "WT_COUNTER", 0, 0, -2.4 * k, scale=k)
    if on_top:
        stock(kit, f"WT_GOOD_{on_top}")
    for mesh, x, z, yaw, goods in fittings:
        put(kit, f"WT_{mesh}", x * k, 0, z * k, yaw, k)
        stock(kit, f"WT_GOOD_{goods}")


def craft(kit, r, y, n):
    put, k = at_lot(r, y), min(r["wide"], 34.6) / WIDE  # a wider shell would reach back into the next row
    shell(kit, put, k, int(r["tall"] >= 24), n)
    put(kit, f"WT_{r['name'].upper()}", scale=k)
    put(kit, "WT_SIGN_RING", 0, 17.6 * k, 3.2 * k, scale=1.05)


def store(kit, r, y, n):
    put, k = at_lot(r, y), min(r["wide"], 34.6) / WIDE  # a wider shell would reach back into the next row
    shell(kit, put, k, int(r["tall"] >= 23), n)
    for x in (-1, 1):
        put(kit, "WT_DOOR", x * 9.1 * k, 0, -2.4 * k, scale=k)
    if r["name"] == "Stables":
        put(kit, "WT_STALLS", scale=k)
    elif r["name"] == "Granary":
        put(kit, "WT_SILO", scale=k)
    else:
        put(kit, "WT_CRATES", -7.6 * k, 0, -13.6 * k, 8)
        put(kit, "WT_CRATES", 7.4 * k, 0, -15.4 * k, 186)
        put(kit, "WT_CART", 0.6 * k, 0, -9 * k, -14)


def inn(kit, r, y):
    put = at_lot(r, y)
    put(kit, "WT_INN_BASE")
    put(kit, "WT_STEPS", scale=1.2)
    put(kit, "WT_INN_BACK")
    for x in (-1, 1):
        put(kit, "WT_INN_SIDE", x * (INN_W - 0.8))
        for up in (0, INN_UP):
            put(kit, "WT_INN_FRONT", x * 11.9, up, -0.75)
        put(kit, "WT_INN_RAIL", x * 8.95, INN_UP, 3.5, scale=0.68)
        put(kit, "WT_INN_ROOM", x * 7.6, INN_UP, -1.5)
        put(kit, "WT_LAMP_GLOW", x * 5.8, 12.6, -10)
        put(kit, "WT_LAMP_GLOW", x * 7.2, 10, 2.6)
    for up in (INN_UP, 2 * INN_UP):
        put(kit, "WT_INN_DECK", 0, up)
    put(kit, "WT_INN_RAIL", 0.4, INN_UP, -17.3)
    put(kit, "WT_INN_STAIR")
    put(kit, "WT_INN_BAR", 13, 0, -8.4)
    put(kit, "WT_INN_CASKS", INN_W - 1.4, 1, -8.4, -90)
    put(kit, "WT_INN_HEARTH", -INN_W + 1.4, 0, -8, 90)
    for x, z in ((-8.4, -5.4), (1, -13.2)):
        put(kit, "WT_INN_TABLE", x, 0, z, x * 7)
    put(kit, "WT_SIGN_INN", 0, 15.2, 5)
    put(kit, "WT_SIGN_RING", 0, 15.2, 5.4)
    put(kit, "WT_INN_BAND_GLOW", 0, 2 * INN_UP)
    put(kit, "WT_INN_ROOF", 0, 2 * INN_UP + GAP)


def trades(kit):
    found = rows(*(("lower rows", kind) for kind in ("shop", "craft", "store", "inn")))
    for n, r in enumerate(found):
        if r["name"] == "Smith":  # city_wayhaven_smithy.py builds these two
            continue
        y = floor_of(r)
        r["floor"] = y
        if r["kind"] == "inn":
            inn(kit, r, y)
        else:
            dict(shop=shop, craft=craft, store=store)[r["kind"]](kit, r, y, n)
    seen = set()
    for r in found:
        if "floor" not in r:
            continue
        name = r["name"].lower()
        if r["kind"] == "shop":
            look(kit, f"shop_{name}", r, r["floor"], (3, 4.6, 22), (0, 9, -4))
        elif name not in seen and r["kind"] in ("craft", "store"):
            look(kit, name, r, r["floor"], (-3, 4.6, 24), (0, 10, -4))
        seen.add(name)
    a = next(r for r in found if r["kind"] == "inn")
    look(kit, "inn_front", a, a["floor"], (-12, 5, 40), (0, 20, 0))
    look(kit, "inn_room", a, a["floor"], (5, 5.5, -1.5), (-8, 6, -14))
    look(kit, "inn_up", a, a["floor"], (16.5, INN_UP + 6.5, -14.5), (-4, INN_UP + 3, -10))
    b = next(r for r in found if r["name"] == "Potions")
    look(kit, "over_counter", b, b["floor"], (2, 5.4, 3.4), (-1.5, 5, -14))
    steep = max((r for r in found if r["kind"] == "store"), key=lambda r: r["high"] - r["low"])
    look(kit, "steep", steep, steep["floor"], (20, -2, 34), (0, 2, 0))
    c = next(r for r in found if r["name"] == "Weaver")
    look(kit, "behind", c, c["floor"], (-34, 14, -46), (0, 14, -10))
    kit.view("plaza", (-470, 285, 800), (-610, 268, 700))
    kit.view("air", (-450, 380, 860), (-590, 262, 690))


if __name__ == "__main__":
    main()
