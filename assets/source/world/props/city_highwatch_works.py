"""Highwatch's works: the Keep, the storm wall with its one gate, the pylons and their cables, the muster square and the street furniture.

A fortress that lives off lightning. One shape is repeated at every size: the fork, two sharp tines with a charge held between them. A lamp
is a small one, a pylon a tall one, the gate towers carry a pair, and the Keep stands inside four, with its storm core in the middle and
its upper tiers hanging over it. Plates meet at hard edges, and everything points up; only the pots and pipes that hold the current are round.

The storm's power is shown in two places and kept dark elsewhere. The Catcher beside the square takes the strikes, stores them in jars and leads
them off to the Keep and into the earth. The Standing Strike, where two roads part, is one that nobody caught: it went to black glass as it fell and
still stands, chained down so that it does not finish falling.

Positions come from continent/highwatch.json and the surveyed roads in places.json. Pieces of wall and the gate are turned so that +Z faces
away from the town, whichever way their row says. Local Y = 0 is the ground a wall stands on, and the floor of the Keep.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import build_land  # noqa: E402
from build_land import paving  # noqa: E402
import fittings as fit
from palettes import TOWNS, WARM
from town_wayhaven import lathe, shade

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
INK = TOWNS["highwatch"]
PALE, WALLS, ROOFS, FOOT, STONE = INK["PALE"], INK["WALLS"], INK["ROOFS"], INK["FOOT"], INK["STONE"]
COPPER, GOLD, DEEP, WOOD, LIGHT = INK["METAL"], INK["ACCENT"], INK["DEEP"], INK["WOOD"], INK["LIGHT"]
WALL_FOOT = 34      # how far a wall piece reaches below its own zero
WALL_RISE = 10      # the most one wall piece may stand above the next
TREAD, RUN = 1.2, 2.4  # one step
LAND = 44.0            # how far the landing before the Keep's door reaches from its middle
GALLERY = 16 * TREAD   # the Keep's upper floor
CLEAR = {"shop": 26}   # kept free before a front; 14 for anything but a shop
rng = np.random.default_rng(77)


# ---------------------------------------------------------------- small builders
def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def slab(s, x, y, z, color):
    """A box from its limits on each axis."""
    return s.hull([(a, b, c) for a in x for b in y for c in z], color)


def wedge(s, x, y, z, color, top=(0, 0), nose=0.0):
    """A slab along X whose top edges move by top (back, front), and whose front runs out to a sharp vertical nose in the middle."""
    pts = [(a, b, c + (top[i] if k else 0)) for a in x for k, b in enumerate(y) for i, c in enumerate(z)]
    if nose:
        pts += [((x[0] + x[1]) / 2, b, z[1] + nose + (top[1] if k else 0)) for k, b in enumerate(y)]
    return s.hull(pts, color)


def spar(s, sections, colors, square=False):
    """A sharp post through sections (y, x, z, wide, deep). Its plan is a diamond, or a rectangle when square."""
    def ring(y, x, z, w, d):
        if square:
            return [(x + a * w / 2, y, z + b * d / 2) for a in (-1, 1) for b in (-1, 1)]
        return [(x - w / 2, y, z), (x + w / 2, y, z), (x, y, z - d / 2), (x, y, z + d / 2)]
    for k, (a, b) in enumerate(zip(sections, sections[1:])):
        s.hull(ring(*a) + ring(*b), colors if isinstance(colors, int) else colors[min(k, len(colors) - 1)])
    return s


def clad(s, a, b, c, d, rows, cols, color, lift=0.6, spread=0.08, gap=0.14, skip=None, slant=0.5):
    """Plates over a four-cornered face, seen from outside as bottom left, bottom right, top right, top left. Their joints run aslant, so it
    reads as armour and not as brickwork, and each stands out by its own amount. color is one, or several to pick from."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    normal = np.cross(b - a, d - a)
    normal /= np.linalg.norm(normal)
    wide, high = np.linalg.norm(b - a), np.linalg.norm(d - a)

    def at(u, v):
        return (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
    # How far a level joint climbs from its middle to either end. In a single column all climb one way, towards +slant: two such make chevrons.
    tilt = slant * min(0.38 / rows, 0.36 * wide / high)
    lines = [(0, 0), *(tuple(k / rows + tilt * e * (1 if cols == 1 or k % 2 else -1) for e in (-1, 1)) for k in range(1, rows)), (1, 1)]
    for row, (low, top) in enumerate(zip(lines, lines[1:])):
        inner = np.linspace(0, 1, cols + 1)[1:-1] + (0.2 if row % 2 else -0.2) / cols + rng.uniform(-0.08, 0.08, cols - 1) / cols
        lean = slant * min(0.3 / cols, 0.3 * high / rows / wide)
        cuts = [(0, 0), *((u - lean * (1 if (row + k) % 2 else -1), u + lean * (1 if (row + k) % 2 else -1)) for k, u in enumerate(inner)), (1, 1)]
        for l, r in zip(cuts, cuts[1:]):
            if skip and skip((l[0] + r[0]) / 2, (sum(low) + sum(top)) / 4):
                continue
            g, h, e, f = gap / wide, gap / high, 0.18 / wide, 0.18 / high

            def corners(x, y):
                return [(l[0] + g + x, low[0] + (low[1] - low[0]) * l[0] + h + y), (r[0] - g - x, low[0] + (low[1] - low[0]) * r[0] + h + y),
                        (r[1] - g - x, top[0] + (top[1] - top[0]) * r[1] - h - y), (l[1] + g + x, top[0] + (top[1] - top[0]) * l[1] - h - y)]
            out = normal * lift * rng.uniform(0.35, 1)
            pts = [at(*q) for q in corners(0, 0)] + [at(*q) + out for q in corners(e, f)]
            k = tone(color if isinstance(color, int) else color[int(rng.integers(len(color)))], spread)
            s.poly(pts, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [k, shade(k, 0.86), shade(k, 0.95), shade(k, 1.08), shade(k, 0.95)])
    return s


def bolt(s, a, b, thick, bends=5, jag=0.12, color=LIGHT, fork=True):
    """Lightning from a to b: straight strokes with sudden turns, thinner at its end."""
    a, b = np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    pts = [a, *(a + (b - a) * (k + rng.uniform(-0.2, 0.2)) / bends + rng.uniform(-1, 1, 3) * long * jag for k in range(1, bends)), b]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        t = thick * (1 - 0.6 * k / bends)
        s.beam(p, q + (q - p) * 0.04, t, shade(color, 1 if k % 2 else 0.86), 3)
        if fork and k in (1, 3):
            s.beam(q, q + (q - p) * 0.7 + rng.uniform(-1, 1, 3) * long * 0.09, t * 0.5, shade(color, 0.9), 3)
    return s


def mark(r, colors=(PALE, COPPER), thick=0.5):
    """The town's sign, facing +Z: a bolt between two tines."""
    s = Shape()
    for side in (-1, 1):
        s.hull([(side * x * r, y * r, z) for x, y in ((0.42, -0.62), (0.62, -0.42), (0.62, 0.55), (0.52, 1.0), (0.42, 0.5)) for z in (0, thick)], colors[0])
        s.hull([(side * x * r, y * r, z) for x, y in ((0.0, -1.0), (0.0, -0.7), (0.44, -0.66), (0.6, -0.44)) for z in (0, thick * 0.9)], colors[0])
    s.hull([(x * r, y * r, z) for x, y in ((0.16, 0.8), (-0.26, 0.02), (0.04, 0.02), (0.22, 0.8)) for z in (0, thick * 1.4)], colors[1])
    return s.hull([(x * r, y * r, z) for x, y in ((0.26, 0.14), (-0.06, 0.14), (-0.18, -0.56), (-0.16, -0.58)) for z in (0, thick * 1.6)], colors[1])


def coil(s, x, y, z, r, count, pitch=1.1, sides=6, color=COPPER):
    """Stacked insulator discs round a post."""
    for k in range(count):
        s.add(Shape().cylinder((0, 0, 0), r * (1 - 0.05 * k), pitch * 0.55, color if k % 2 == 0 else shade(color, 0.72), sides, top=r * 0.72 * (1 - 0.05 * k)), (x, y + k * pitch, z))
    return s


def tines(s, y, high, gap, wide, deep, color, tip=COPPER, z=0.0, lean=0.0):
    """The fork: two blades that part, stand up and close a little at their points. gap is the clear space between them."""
    for side in (-1, 1):
        far = gap / 2 + wide / 2
        spar(s, [(y, side * wide * 0.3, z, wide * 1.3, deep * 1.1), (y + high * 0.16, side * far, z, wide * 1.2, deep), (y + high * 0.66, side * far, z + lean * 0.6, wide * 0.9, deep * 0.8),
                 (y + high, side * far * 0.72, z + lean, wide * 0.08, deep * 0.08)], (shade(color, 0.9), color, tip))
    return s


def lancet(s, x, y, wide, high, z, out=0.9):
    """The frame of a tall window with a sharp head, on a wall facing +Z."""
    w = wide / 2
    for side in (-1, 1):
        s.hull([(x + side * a, b, c) for a, b in ((w, y), (w + 0.8, y - 0.6), (w, y + high * 0.8), (w + 0.8, y + high * 0.82)) for c in (z - 0.3, z + out)], PALE)
        s.hull([(x + side * a, b, c) for a, b in ((w, y + high * 0.8), (w + 0.8, y + high * 0.82), (0, y + high), (0, y + high + 1.7)) for c in (z - 0.3, z + out)], PALE)
    slab(s, (x - w - 1.2, x + w + 1.2), (y - 1.4, y - 0.4), (z - 0.3, z + out + 0.5), COPPER)
    return slab(s, (x - 0.16, x + 0.16), (y - 0.4, y + high * 0.94), (z, z + 0.5), DEEP)


def pane(s, x, y, wide, high, z, color=LIGHT):
    w = wide / 2
    return s.hull([(x + a, b, c) for a, b in ((-w, y - 0.5), (w, y - 0.5), (w, y + high * 0.8), (-w, y + high * 0.8), (0, y + high)) for c in z], color)


def fins(s, x0, x1, y, z, count, tall, wide=0.78, color=ROOFS[0], lean=2.4):
    """Raked blades in place of battlements, no two of a height, copper on their edge."""
    step = (x1 - x0) / count
    for k in range(count):
        m, w, h = x0 + (k + 0.5) * step, step * wide / 2, tall * (1 if k % 2 else 0.78)
        side = 1 if k % 2 else -1
        s.hull([(m + a, b, z + c) for a, b, c in ((-w, y, -0.9), (w, y, -0.9), (-w, y, 0.9), (w, y, 0.9), (-w, y + h * 0.45, lean * 0.4 - 0.6), (w, y + h * 0.45, lean * 0.4 - 0.6),
                                                 (-w, y + h * 0.45, lean * 0.4 + 0.7), (w, y + h * 0.45, lean * 0.4 + 0.7), (side * w * 0.8, y + h, lean))], tone(color, 0.08))
        s.hull([(m + a, y + b, z + c) for a in (-w - 0.12, w + 0.12) for b, c in ((h * 0.3, lean * 0.27 + 0.5), (h * 0.3, lean * 0.27 + 1.05), (h * 0.42, lean * 0.38 + 0.5), (h * 0.42, lean * 0.38 + 1.05))], COPPER)
    return s


# ---------------------------------------------------------------- the storm wall
LONG = 26.4  # one piece, without its piers


def wall(prow):
    """Outer face +Z. With prow its plates meet in a sharp edge down the middle; without, they frame a channel for the charge."""
    s, h = Shape(), LONG / 2
    for y0, y1, q0, q1, c in ((-WALL_FOOT, -17, -9.4, 12, 0.9), (-17, -6, -8.6, 11.2, 1.1), (-6, 3, -7.8, 10.4, 1.3)):
        wedge(s, (-h, h), (y0, y1 - 0.9), (q0, q1), shade(FOOT, c))
        wedge(s, (-h, h), (y1 - 0.9, y1), (q0 - 0.3, q1 + 0.4), shade(STONE, 0.72 + 0.1 * c), (0.6, -0.7))
    clad(s, (-h + 2.4, -16.8, 11.2), (h - 2, -16.8, 11.2), (h - 2, -7.1, 11.2), (-h + 2.4, -7.1, 11.2), 1, 3, shade(STONE, 0.7), 0.5)
    clad(s, (h - 2, -16.8, -8.6), (-h + 2.4, -16.8, -8.6), (-h + 2.4, -7.1, -8.6), (h - 2, -7.1, -8.6), 1, 3, shade(STONE, 0.7), 0.5)
    a, b, nose = 8.4, 5.6, 3.4 if prow else 0
    wedge(s, (-h, h), (3, 36), (-6, a), shade(WALLS[2], 0.62), (1.4, b - a), nose)
    x0, x1 = -h + 2.5, h - 2.1
    if prow:
        def edge(x, y):
            return (x, y, a + (b - a) * (y - 3) / 33 + nose * (1 - abs(x) / h))
        for l, r in ((x0, -0.5), (0.5, x1)):
            clad(s, edge(l, 3.4), edge(r, 3.4), edge(r, 34), edge(l, 34), 4, 1, WALLS, 1.3, 0.12, 0.26, slant=1 if l < 0 else -1)
        spar(s, [(3, 0, a + nose - 0.4, 2, 2.6), (30, 0, b + nose + 0.2, 1.6, 2.4), (38, 0, b + nose + 1.6, 0.3, 0.4)], (PALE, PALE))
    else:
        for l, r in ((x0, -2.6), (2.6, x1)):
            clad(s, (l, 3.4, a), (r, 3.4, a), (r, 34, b), (l, 34, b), 4, 1, WALLS, 1.3, 0.12, 0.26, slant=1 if l < 0 else -1)
            m = l if l > 0 else r
            spar(s, [(3, m, a + 0.4, 1.5, 2.6), (34, m, b + 0.4, 1.3, 2.6)], PALE, True)
        slab(s, (-1.9, 1.9), (3, 34), (4, 6.2), DEEP)
        for y in (7, 14, 21, 28):  # what holds the charge in its channel
            slab(s, (-2, 2), (y, y + 1.1), (6, a + 1.4 - y * 0.08), COPPER)
    clad(s, (h - 2.1, 3.4, -6), (-h + 2.5, 3.4, -6), (-h + 2.5, 20, -5.3), (h - 2.1, 20, -5.3), 3, 4, (WALLS[2], shade(WALLS[2], 0.9), STONE), 0.7)
    clad(s, (h - 2.1, 22, -5.2), (-h + 2.5, 22, -5.2), (-h + 2.5, 34, -4.7), (h - 2.1, 34, -4.7), 2, 4, (WALLS[0], WALLS[2]), 0.7)
    # The side the town sees: two courses, stepped buttresses, brackets under the walk, and the bar that leads a strike down.
    wedge(s, (-h, h), (20, 21.4), (-7.4, -5), shade(STONE, 1.1), (0.5, 0))
    for x in (-5.6, 1.6, 8.6):
        s.hull([(x + a, y, z) for a in (-1.1, 1.1) for y, z in ((-WALL_FOOT + 4, -10.6), (4, -9.8), (13, -7.9), (-WALL_FOOT + 4, -5), (13, -5))], shade(STONE, 0.95))
        s.hull([(x + a, y, z) for a in (-0.8, 0.8) for y, z in ((12, -7.6), (25, -7), (30, -5), (12, -5))], shade(WALLS[2], 0.92))
    for k in range(7):
        x = -h + 4 + k * 3.3
        s.hull([(x + a, y, z) for a in (-0.6, 0.6) for y, z in ((38.4, -7.5), (37.3, -7.5), (34, -5), (38.4, -5))], tone(shade(STONE, 1.1), 0.05))
    slab(s, (4.8, 5.4), (-6, 38), (-7.2, -6.8), COPPER)
    for y in (8, 17, 27):
        s.hull([(5.1 + a, y + b, z) for a, b in ((-1.1, 0), (1.1, 0), (0, 0.8), (0, -0.8)) for z in (-7.6, -5)], PALE)
    wedge(s, (-h, h), (35.4, 38.6), (-5.6, 7.4), PALE, (-1.6, 2.4), nose * 0.6)
    wedge(s, (-h, h), (38.6, 39.4), (-7.6, 10.4), DEEP, (0, 0), nose * 0.6)  # the wall walk
    wedge(s, (-h, h), (39.4, 42.6), (7.6, 9.6), WALLS[0], (0.2, 0.5))
    slab(s, (-h, h), (39.4, 41.4), (-7.4, -6.6), COPPER)
    fins(s, x0 + 0.4, x1 - 0.2, 45.4, 9, 3, 11.5)  # they stand over the rail
    # Piers. The left one is the larger and swallows the end of the next piece.
    for x, w, y, out, c in ((-h, 5, 41, 0, PALE), (h, 3.6, 40, -0.9, shade(WALLS[0], 0.9))):
        wedge(s, (x - w / 2, x + w / 2), (-WALL_FOOT, 3.4), (-10.4 - out, 13 + out), shade(STONE, 0.8), (1.6, -1.6))
        wedge(s, (x - w / 2 + 0.2, x + w / 2 - 0.2), (3.4, y), (-8.4 - out, 11 + out), c, (1, 0.6), 2.2)
    for y in (12, 27):
        slab(s, (-h - 2.7, -h + 2.7), (y, y + 1.4), (8, 11.9 + y * 0.02), COPPER)
    spar(s, [(40.9, -h, 9, 4.4, 5), (47, -h, 11, 3.4, 4.6), (62, -h, 12.6, 0.2, 0.2)], (WALLS[2], COPPER))
    return dead_rail(s)


def dead_rail(s):
    """The bar along the top that carries what the turrets catch, on its pots."""
    slab(s, (-LONG / 2 + 2.3, LONG / 2 - 1.6), (42.9, 43.7), (8.4, 9.4), COPPER)
    for x in (-7, 0, 7):  # what holds the blades up
        s.hull([(x + a, y, 8.9 + b) for a, y, b in ((-1.1, 43.8, 0), (1.1, 43.8, 0), (0, 43.8, 0.5), (0, 43.8, -0.5), (0, 45.6, 0))], PALE)
    return s


def channel_light():
    s = Shape()
    pts = [(0.8, 3.6), (-0.8, 11), (0.8, 15), (-0.8, 24), (0.6, 28), (0, 33.6)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        s.hull([(x + a, y, z) for x, y in ((x0, y0), (x1, y1)) for a in (-0.75, 0.75) for z in (6.1, 7.1)], LIGHT)
    return s


def turret():
    """Stands where two pieces of wall meet. An open watch floor under a roof in two halves, parted by twin rods."""
    s = Shape()

    def plan(r, y, nose=1.35):
        return [(r * x, y, r * z) for x, z in ((-1, -0.72), (1, -0.72), (-1, 0.55), (1, 0.55), (0, nose))]
    levels = [(12.4, -46), (12, -8), (10.8, 3), (9.6, 5), (8.6, 44)]
    for (r0, y0), (r1, y1), c in zip(levels, levels[1:], (FOOT, shade(FOOT, 1.35), COPPER, shade(WALLS[2], 0.7))):
        s.hull(plan(r0, y0) + plan(r1, y1), c)
    for side in (-1, 1):
        def edge(k, y):  # k from the side of the tower to its nose
            r = 9.6 - (y - 5) / 39
            return (side * r * (1 - k), y, r * (0.55 + 0.8 * k))
        quad = [edge(0, 6), edge(0.96, 6), edge(0.96, 43), edge(0, 43)]
        clad(s, *(quad if side < 0 else [quad[k] for k in (1, 0, 3, 2)]), 5, 1, WALLS, 1.2, 0.12, 0.26, slant=-side)
        wall_ = [(side * 9.57, 6, -6.6), (side * 9.57, 6, 5), (side * 8.62, 43, 4.4), (side * 8.62, 43, -6)]
        clad(s, *([wall_[k] for k in (1, 0, 3, 2)] if side > 0 else wall_), 4, 1, WALLS, 1.0, 0.12, 0.26, slant=side)
    spar(s, [(4, 0, 12.6, 1.8, 2.2), (44, 0, 11.4, 1.5, 2), (52, 0, 15, 0.2, 0.2)], (PALE, COPPER))
    s.hull(plan(8.6, 43.8) + plan(12.6, 49), PALE).hull(plan(12.8, 49) + plan(12.8, 50), DEEP)
    for a, b in (((-12.6, 7), (-0.4, 17)), ((0.4, 17), (12.6, 7)), ((-12.6, -9), (-12.6, 6.4)), ((12.6, 6.4), (12.6, -9)), ((12.2, -9.1), (-12.2, -9.1))):  # breast walls
        s.hull([(p[0] * k, y, p[1] * k) for p in (a, b) for k in (0.9, 1) for y in (50, 53.4)], tone(WALLS[0], 0.05))
    for x, z in ((-10.6, -7.4), (10.6, -7.4), (-10.6, 5.6), (10.6, 5.6)):
        spar(s, [(50, x, z, 1.6, 1.6), (61.4, x * 0.94, z * 0.94, 1.3, 1.3)], shade(PALE, 0.92), True)
    for side in (-1, 1):  # the roof's halves, each a leaning wedge of plates
        eave = [(side * 1.5, 61.2, -9.4), (side * 13.4, 60.2, -9.4), (side * 13.4, 60.2, 7), (side * 1.5, 61.2, 17.4)]
        ridge = [(side * 1.5, 74, -5), (side * 1.5, 76, 7)]
        s.hull([(x, y + 1, z) for x, y, z in eave] + ridge, shade(ROOFS[0], 0.8)).hull([(x, y + k, z) for x, y, z in eave for k in (0, 1)], COPPER)
        q = [eave[1], eave[2], ridge[1], ridge[0]]
        q = [(x, y + 1, z) if k < 2 else (x, y, z) for k, (x, y, z) in enumerate(q)]
        clad(s, *(q if side < 0 else [q[k] for k in (1, 0, 3, 2)]), 3, 2, (ROOFS[0], ROOFS[1]), 0.8)
    spar(s, [(44, 0, -1, 2.2, 2.2), (66, 0, -1, 1.8, 1.8)], DEEP, True)
    coil(s, 0, 62, -1, 1.7, 4, 1.2)
    return tines(s, 66, 32, 3.4, 1.7, 2.4, PALE, z=-1)


# ---------------------------------------------------------------- the gate
def gate_tower():
    """The same from front and back, so it serves on both sides; +X faces the road. Twin lightning rods over a leaning block."""
    s = Shape()

    def plan(x0, x1, z, y, cut=0.62):
        return [(x0, y, z * cut), (x0, y, -z * cut), (x1, y, z * cut), (x1, y, -z * cut), ((x0 + x1) / 2, y, z), ((x0 + x1) / 2, y, -z)]
    s.hull(plan(-13, 11.4, 19.5, -30) + plan(-12.4, 11.2, 18, -4), FOOT).hull(plan(-12.4, 11.2, 18, -4) + plan(-11.6, 10.6, 16.6, 5), shade(FOOT, 1.4))
    s.hull(plan(-12, 11, 17.2, 5) + plan(-11.4, 10.4, 16, 6.8), COPPER)
    lo, hi = (-11, 10.2, 15.6, 6.8), (-8.6, 8.6, 12, 58)
    s.hull(plan(*lo) + plan(*hi), shade(WALLS[2], 0.6))
    p, q = plan(*lo), plan(*hi)
    for i, j, cols, flip in ((0, 4, 2, 0), (4, 2, 2, 0), (3, 5, 2, 0), (5, 1, 2, 0), (1, 0, 3, 0)):  # leave the road side for the charge
        a, b, c, d = (np.array(v) for v in (p[i], p[j], q[j], q[i]))
        a, b, c, d = a + (d - a) * 0.01 + (b - a) * 0.05, b + (c - b) * 0.01 + (a - b) * 0.05, c + (b - c) * 0.02 + (d - c) * 0.05, d + (a - d) * 0.02 + (c - d) * 0.05
        clad(s, a, b, c, d, 6, 1 if cols == 2 else 2, WALLS, 1.5, 0.12, 0.26, slant=1 if i in (0, 3) else -1)
    for z in (-1, 1):  # edges
        spar(s, [(5, -0.4, z * 16.4, 3, 3), (58, 0, z * 12.3, 2.4, 2.4), (74, 0, z * 17, 0.2, 0.2)], (PALE, COPPER))
        for x0, x1 in ((-11.4, -8.8), (10.4, 8.8)):
            spar(s, [(5, x0, z * 9.8, 2.2, 2.6), (58, x1, z * 7.6, 1.8, 2.2)], shade(PALE, 0.94))
        for y in (22, 40):  # ribs that hold the charge on the road side
            slab(s, (8, 11 - (y - 7) * 0.03), (y, y + 1.6), sorted((z * 1.4, z * 8.4)), COPPER)
    slab(s, (6, 9), (7, 56), (-1.2, 1.2), DEEP)
    s.hull(plan(-8.8, 8.8, 12.4, 57.8) + plan(-13, 12, 17.4, 64), PALE).hull(plan(-13.2, 12.2, 17.8, 64) + plan(-13.2, 12.2, 17.8, 65.6), DEEP)
    for z in (-1, 1):
        one = fins(Shape(), -11.6, 10.8, 65.5, 12.6, 4, 12, color=ROOFS[0])
        s.add(one if z > 0 else one, (0, 0, 0) if z > 0 else (-0.8, 0, 0), 0 if z > 0 else 180)
    s.hull(plan(-9.4, 8.6, 12, 65.4) + plan(-5, 4.4, 5, 80), shade(ROOFS[0], 0.85))
    r0, r1 = plan(-9.4, 8.6, 12, 65.6), plan(-5, 4.4, 5, 79.6)
    for i, j in ((0, 4), (4, 2), (2, 3), (3, 5), (5, 1), (1, 0)):
        clad(s, r0[i], r0[j], r1[j], r1[i], 3, 2, (ROOFS[0], ROOFS[2]), 0.6)
    for z in (-3.2, 3.2):  # twin rods, each its own fork
        coil(s, 0, 79, z, 2.4, 5, 1.4)
        spar(s, [(78, 0, z, 2, 2), (92, 0, z, 1.8, 1.8)], PALE, True)
    for side in (-1, 1):
        spar(s, [(86, 0, side * 2.6, 3, 4), (95, 0, side * 6.4, 2.6, 3.4), (122, 0, side * 6, 1.8, 2.4), (138, 0, side * 3.6, 0.2, 0.2)], (DEEP, PALE, COPPER))
    return s


def gate_span():
    """Hangs between the towers with nothing under it: a broken lintel in five wedges, the middle one a shield. y = 0 is its lowest point."""
    s = Shape()

    def stone(x0, x1, low0, low1, top0, top1, deep, c):
        s.hull([(x, y, z * d) for x, y, d in ((x0, low0, 0.6), (x1, low1, 0.6), (x0, (low0 + top0) / 2, 1), (x1, (low1 + top1) / 2, 1), (x0, top0, 0.7), (x1, top1, 0.7)) for z in (-deep, deep)], c)
        for z in (-1, 1):
            q = [(x0, low0 + 0.6, z * deep * 0.66), (x1, low1 + 0.6, z * deep * 0.66), (x1, (low1 + top1) / 2, z * deep), (x0, (low0 + top0) / 2, z * deep)]
            left = (x1 > x0) == (z > 0)
            clad(s, *(q if left else [q[k] for k in (1, 0, 3, 2)]), 2, 2, WALLS, 0.5)
            q = [q[3], q[2], (x1, top1, z * deep * 0.7), (x0, top0, z * deep * 0.7)]
            clad(s, *(q if left else [q[k] for k in (1, 0, 3, 2)]), 2, 2, WALLS, 0.5)
    for side in (-1, 1):
        stone(side * 21.6, side * 15.6, 9.4, 7, 22, 24, 6.6, shade(WALLS[2], 0.7))
        stone(side * 14.4, side * 8.4, 6.6, 4, 24.6, 27.4, 7.4, shade(WALLS[0], 0.7))
        s.hull([(side * x, y, z) for x, y in ((21, 22.4), (15.8, 24.2), (17, 34)) for z in (-1.4, 1.4)], ROOFS[0])
        s.hull([(side * x, y, z) for x, y in ((14, 25), (8.6, 27.4), (9.4, 40)) for z in (-1.6, 1.6)], ROOFS[2])
        for x0, y0, x1, y1 in ((21.4, 9, 15.8, 6.6), (14.2, 6.2, 8.6, 3.6)):  # teeth of copper under each
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), ((x0 + x1) / 2 - 1, (y0 + y1) / 2 - 4)) for z in (-2, 2)], COPPER)
    s.hull([(x, y, z) for x, y, z in ((-7.2, 9, 5), (7.2, 9, 5), (-7.2, 9, -5), (7.2, 9, -5), (-7.4, 29, 6), (7.4, 29, 6), (-7.4, 29, -6), (7.4, 29, -6),
                                     (0, 0, 2), (0, 0, -2), (0, 20, 8.6), (0, 20, -8.6), (0, 40, 1), (0, 40, -1))], shade(ROOFS[0], 0.9))
    for a in (0, 180):
        s.add(mark(8.6, (PALE, GOLD[0]), 0.9), turn((0, 19, 8.2), a), a)
        for side in (-1, 1):
            s.add(Shape().hull([(side * x, y, z) for x, y, z in ((7.6, 9, 5.6), (7.6, 9, 4), (7.8, 29, 6.6), (7.8, 29, 5), (0, 40.6, 1.6), (0, 38.6, 1.2), (6.4, 28, 7), (6.2, 10, 6))], COPPER), yaw=a)
    return s


def gate_light():
    """The barrier, drawn up into the lintel, chips in its joints and the arcs over it. Zero is the lintel's own."""
    s = Shape()
    for side in (-1, 1):
        for x, low, top in ((15, 8, 22), (7.8, 8, 25)):
            s.hull([(side * x + a, y, z) for a, y, z in ((-0.35, low, 0), (0.35, low, 0), (0, low, 4), (0, low, -4), (-0.35, top, 0), (0.35, top, 0), (0, top, 3), (0, top, -3))], LIGHT)
        for x, low in ((18.6, 1), (11.4, -2.4)):
            spar(s, [(9, side * x, 0, 1.6, 1.2), (low, side * x, 0, 0.1, 0.1)], LIGHT)
        slab(s, sorted((side * 23.2, side * 24.6)), (-16, 27), (-0.8, 0.8), LIGHT)  # the charge in the towers' channels
    bolt(s, (-32, 90, 0), (0, 41, 0), 1.6, 6, 0.09)
    bolt(s, (32, 90, 0), (0, 41, 0), 1.6, 6, 0.09)
    return s


# ---------------------------------------------------------------- the Keep
IN, OUT, CEIL = 31.5, 36.0, 40.0  # inner and outer face of the hall's walls, and its ceiling


def keep_base(low):
    """Footing, terrace and floor. low is how far down the ground falls under it."""
    s, foot = Shape(), low + 7

    def ring(h, y, cut=7):
        return [(x * a, y, z * b) for x in (-1, 1) for z in (-1, 1) for a, b in ((h, h - cut), (h - cut, h))]
    steps = [(-foot, 43), (-15, 41.4), (-7, 40.4), (-2, 39.6)]
    for k, ((y0, h0), (y1, h1)) in enumerate(zip(steps, steps[1:])):
        s.hull(ring(h0, y0) + ring(h0 - 1, y1 - 1.1), shade(FOOT, 1 + 0.16 * k)).hull(ring(h0 - 0.4, y1 - 1.1) + ring(h0 - 1, y1), shade(STONE, 0.72 + 0.1 * k))
    for k in range(4):
        one = Shape()
        clad(one, (-31, -14.8, 40.9), (31, -14.8, 40.9), (31, -8.2, 40.5), (-31, -8.2, 40.5), 2, 9, shade(STONE, 0.78), 0.6)
        clad(one, (-31, -min(foot - 1, 27), 42.6), (31, -min(foot - 1, 27), 42.6), (31, -16.4, 42.1), (-31, -16.4, 42.1), 3, 8, shade(STONE, 0.66), 0.7)
        for x in (-22, 0, 22):
            spar(one, [(-foot, x, 44, 4, 5), (-2.2, x, 40.2, 3, 3.6)], shade(WALLS[2], 0.8), True)
        s.add(one, yaw=90 * k)
    s.hull(ring(39.6, -2, 6.6) + ring(39.6, -0.75, 6.6), COPPER).hull(ring(39, -0.75, 6.6) + ring(39, -0.12, 6.6), DEEP)
    n = 9  # slabs of the floor; the hall's own are darker, with a pale way to the table
    for i in range(n):
        for j in range(n):
            a, b = (-38.4 + 76.8 * i / n, -38.4 + 76.8 * j / n)
            w = 76.8 / n
            if (i in (0, n - 1)) and (j in (0, n - 1)):
                continue
            c = PALE if i == n // 2 else STONE if (i + j) % 2 else WALLS[0]
            slab(s, (a + 0.1, a + w - 0.1), (-0.5, 0), (b + 0.1, b + w - 0.1), tone(c, 0.05))
    return s


def keep_terrace(deep, count):
    """The landing before the door and the steps down from it. The lower steps go into the ground where the land is higher.
    deep is how far down its footing reaches."""
    s, w = Shape(), 13
    s.hull([(x, y, z) for x in (-w - 6, w + 6) for y in (-deep, -1.6) for z in (38, LAND)], shade(FOOT, 1.3))
    slab(s, (-w - 6.6, w + 6.6), (-1.6, -0.3), (39.7, LAND + 0.6), PALE)
    for i in range(4):
        slab(s, (-19.2 + i * 9.6 + 0.1, -9.6 + i * 9.6 - 0.1), (-0.6, 0), (39.75, LAND + 0.4), tone(STONE, 0.06))
    for k in range(count):
        z = LAND + 0.65 + k * RUN
        slab(s, (-w, w), (-deep, -(k + 1) * TREAD), (z, z + RUN - 0.02), tone(PALE if k % 2 else shade(PALE, 0.88), 0.03))
        slab(s, (-w + 0.4, w - 0.4), (-(k + 1) * TREAD - 0.5, -(k + 1) * TREAD - 0.15), (z + RUN - 0.03, z + RUN + 0.1), COPPER)
    end = LAND + 0.7 + count * RUN
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x in (w + 0.02, w + 3.4) for y, z in ((-deep, LAND + 0.7), (-deep, end + 1), (2.6, LAND + 0.7), (2.6 - count * TREAD, end + 1))], tone(WALLS[2], 0.04))
        s.hull([(side * x, y, z) for x in (w - 0.3, w + 3.8) for y, z in ((2.6, LAND + 0.7), (3.7, LAND + 0.7), (2.6 - count * TREAD, end + 1.4), (3.7 - count * TREAD, end + 1.4))], PALE)
        x = side * (w + 1.8)
        spar(s, [(-deep, x, end + 1.2, 4.4, 4.4), (4 - count * TREAD, x, end + 1.2, 3.4, 3.4)], DEEP, True)
        one = tines(Shape(), 3.8 - count * TREAD, 13, 1.8, 1.1, 1.8, PALE)
        s.add(one, (x, 0, end + 1.2))
        slab(s, sorted((side * (w + 4.4), side * (w + 6.4))), (-0.1, 3.4), (40, LAND + 0.4), tone(WALLS[0]))
        slab(s, sorted((side * (w + 4), side * (w + 6.8))), (3.4, 4.3), (40, LAND + 0.7), COPPER)
    return s


def inside_face(s, x0, x1, z, holes=None):
    """The hall's own lining, on the inner side of a wall whose outside is +Z."""
    slab(s, (x0, x1), (0.02, 5), (z - 0.7, z + 0.2), DEEP)
    slab(s, (x0, x1), (5, 5.9), (z - 1, z + 0.2), COPPER)
    clad(s, (x1, 6, z), (x0, 6, z), (x0, 37.4, z), (x1, 37.4, z), 4, max(2, round((x1 - x0) / 9)), (WALLS[0], WALLS[3]), 0.5, 0.06, skip=holes)
    return slab(s, (x0, x1), (37.6, CEIL), (z - 1.2, z + 0.2), PALE)


SLITS, SLIT = (-20, 0, 20), (11, 3.4, 22)  # windows of a side wall: x; then foot, width, height


def keep_side():
    """One closed side of the hall, outside +Z; three are placed. Corners belong to the blades."""
    s, y, w, h = Shape(), *SLIT
    slab(s, (-33, 33), (-0.3, CEIL + 1.6), (IN, OUT), shade(WALLS[2], 0.62))

    def hole(x):
        return any(abs(x - k) < 3.2 for k in SLITS)
    s.hull([(x, a, b) for x in (-33, 33) for a, b in ((-0.1, OUT - 0.1), (-0.1, 39.2), (5, OUT - 0.1), (7, 37))], shade(FOOT, 1.4))
    for x0, x1 in ((-32, -27.4), (-12.8, -7.2), (7.2, 12.8), (27.4, 32)):
        clad(s, (x0, 7.4, OUT), (x1, 7.4, OUT), (x1, 37, OUT), (x0, 37, OUT), 5, 1, WALLS, 1.3, 0.12, 0.24, slant=1 if x0 < 0 else -1)
    for k in SLITS:
        clad(s, (k - 7, 35.4, OUT), (k + 7, 35.4, OUT), (k + 7, 38, OUT), (k - 7, 38, OUT), 1, 3, WALLS, 0.8)
        lancet(s, k, y, w, h, OUT, 1.4)
    for x in (-26, -14, 14, 26, -6, 6):  # long blades between the windows
        spar(s, [(0, x, 38, 1.8, 4), (30, x, 36.8, 1.5, 3), (CEIL + 3, x, 38.6, 1.2, 3), (CEIL + (13 if abs(x) in (14, 6) else 9), x, 40.6, 0.1, 0.1)], (PALE, PALE, COPPER))
    inside_face(s, -31.4, 31.4, IN, lambda u, v: hole((0.5 - u) * 62.8) and v < 0.88)
    for k in SLITS:
        one = lancet(Shape(), 0, y, w, h, 0, 0.8)
        s.add(one, (k, 0, IN - 0.1), 180)
    slab(s, (-33, 33), (CEIL - 0.6, CEIL + 0.8), (OUT - 0.4, OUT + 1.6), COPPER)
    return s


def keep_front(side):
    """The wall beside the doors, on one side. Its inner end is the jamb of the doorway and of the way to the balcony over it."""
    s, y, w, h = Shape(), *SLIT
    x0, x1 = sorted((side * 8, side * 33))
    slab(s, (x0, x1), (-0.3, CEIL + 1.6), (IN, OUT), shade(WALLS[2], 0.62))
    s.hull([(side * x, a, b) for x in (13.6, 33) for a, b in ((-0.1, OUT - 0.1), (-0.1, 39.2), (5, OUT - 0.1), (7, 37))], shade(FOOT, 1.4))
    for a, b in ((14, 16.8), (23.6, 32)):
        a, b = sorted((side * a, side * b))
        clad(s, (a, 7.4, OUT), (b, 7.4, OUT), (b, 37.6, OUT), (a, 37.6, OUT), 5, 1, WALLS, 1.3, 0.12, 0.24, slant=-side)
    lancet(s, side * 20, y, w, h, OUT, 1.4)
    # The great jamb: a leaning blade that carries the balcony and goes on up past it.
    s.hull([(side * x, a, b) for x, a, b in ((8.02, 0, 36), (13, 0, 36), (8.02, 0, 40.5), (13, 0, 41.5), (8.02, 17.2, 36), (13, 17.2, 36), (8.02, 17.2, 38.6), (13, 17.2, 40))], PALE)
    for a in (4, 13):
        slab(s, sorted((side * 7.9, side * 13.5)), (a, a + 1.2), (36, 41.6 - a * 0.1), COPPER)
    spar(s, [(19.3, side * 10.6, 36.9, 4, 3), (38, side * 10.6, 37, 3, 3), (56, side * 11.6, 40, 0.1, 0.1)], (PALE, COPPER))
    a, b = sorted((side * 8.3, side * 31.4))
    slab(s, (a, b), (0.02, 5), (IN - 0.7, IN + 0.2), DEEP)
    slab(s, (a, b), (5, 5.9), (IN - 1, IN + 0.2), COPPER)
    clad(s, (b, 6, IN), (a, 6, IN), (a, 17, IN), (b, 17, IN), 2, 3, (WALLS[0], WALLS[3]), 0.5)
    clad(s, (b, 19.6, IN), (a, 19.6, IN), (a, 37.4, IN), (b, 37.4, IN), 3, 3, (WALLS[0], WALLS[3]), 0.5, skip=lambda u, v: abs(b + (a - b) * u - side * 20) < 3.4 and v < 0.9)
    s.add(lancet(Shape(), 0, 20.8, w, h - 9.8, 0, 0.8), (side * 20, 0, IN - 0.1), 180)
    slab(s, (a, b), (37.6, CEIL), (IN - 1.2, IN + 0.2), PALE)
    slab(s, sorted((side * 8, side * 33)), (CEIL - 0.6, CEIL + 0.8), (OUT - 0.4, OUT + 1.6), COPPER)
    return s


def keep_lintel():
    """Closes the front over the balcony and carries the town's sign, which stands up over the roof's edge."""
    s = Shape()
    slab(s, (-7.98, 7.98), (33.4, CEIL + 1.4), (IN + 0.2, OUT + 0.3), shade(WALLS[2], 0.7))
    s.hull([(x, y, z) for x, y in ((-7.9, 33), (7.9, 33), (0, 35.6), (-7.9, 35), (7.9, 35), (0, 37.8)) for z in (IN - 0.3, OUT + 1.2)], COPPER)
    s.hull([(x, y, z) for x, y in ((-7.4, 40), (7.4, 40), (-6, 56), (6, 56), (0, 36.6), (0, 62)) for z in (OUT + 0.6, OUT + 2.6)], shade(ROOFS[0], 0.9))
    return s.add(mark(9.4, (PALE, GOLD[0]), 0.9), (0, 48.4, OUT + 2.6))


def keep_gallery():
    s = Shape()
    slab(s, (-31.35, 31.35), (GALLERY - 1.5, GALLERY - 0.3), (20, IN - 0.05), DEEP)
    slab(s, (-7.95, 7.95), (GALLERY - 1.5, GALLERY - 0.3), (IN - 0.05, OUT + 0.6), DEEP)
    for k in range(8):
        slab(s, (-31.3 + k * 7.825 + 0.08, -31.3 + (k + 1) * 7.825 - 0.08), (GALLERY - 0.6, GALLERY), (20.05, IN - 0.1), tone((STONE, WALLS[0])[k % 2], 0.05))
    slab(s, (-7.9, 7.9), (GALLERY - 0.6, GALLERY), (IN, OUT + 0.06), PALE)
    return slab(s, (-23.2, 31.3), (GALLERY - 1.9, GALLERY - 0.35), (19.4, 20.4), COPPER)


PROW = [(-15, 36.4), (-15, 46), (-6, 54), (6, 54), (15, 46), (15, 36.4)]  # outline of the balcony


def keep_balcony():
    s = Shape()

    def ring(k, y, back=36.05):
        return [(x * k, y, back + (z - back) * k) for x, z in PROW]
    s.hull(ring(0.9, GALLERY - 2.4) + ring(1, GALLERY - 1.2), DEEP).hull(ring(1.03, GALLERY - 1.2, 36.06) + ring(1.03, GALLERY - 0.3, 36.06), COPPER)
    s.hull([(x * 0.97, y, min(z, 53.4)) for x, z in PROW for y in (GALLERY - 0.35, GALLERY - 0.12)], DEEP)
    for i in range(5):
        x0, x1 = -14.4 + i * 5.76, -14.4 + (i + 1) * 5.76

        def far(x):
            return 45.6 + (15 - max(abs(x), 6)) / 9 * 7.6
        s.hull([(x, y, z) for x in (x0 + 0.1, x1 - 0.1) for y in (GALLERY - 0.4, GALLERY) for z in (36.1, far(x))], tone((STONE, WALLS[0])[i % 2], 0.05))
    for side in (-1, 1):  # brackets on the great jambs, clear of the way in
        s.hull([(side * x, y, z) for x in (8.4, 12.6) for y, z in ((16.9, 40.6), (16.9, 51), (11, 40.8), (15.6, 50))], shade(WALLS[2], 0.8))
    return s


def keep_stair():
    s = Shape()
    for k in range(16):
        z = 20 - (16 - k) * RUN
        slab(s, (-31.35, -23.4), (-0.3, (k + 1) * TREAD), (z, z + RUN - 0.03), tone((STONE, WALLS[0])[k % 2], 0.03))
        slab(s, (-31.2, -23.3), ((k + 1) * TREAD - 0.4, (k + 1) * TREAD - 0.12), (z - 0.12, z + 0.4), PALE)
    for k in range(4):  # worked on its open side
        z = 1 + k * 4.8
        top = (z + 18.4) / RUN * TREAD - 1.4
        s.hull([(x, y, z + a) for x in (-23.5, -22.9) for a, y in ((-1.9, 0.02), (1.9, 0.02), (-1.9, top - 0.95), (1.9, top + 0.95))], tone(WALLS[2], 0.06))
    return s


def rail(s, a, b, posts=2):
    """A breast rail between two points on a floor; both may be at different heights."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([-d[2], 0, d[0]]) / math.hypot(d[0], d[2]) * 0.22
    for y0, y1, w, c in ((0.5, 2.5, 0.8, DEEP), (2.9, 3.6, 1.7, PALE)):
        s.hull([p + n * w * k + (0, y, 0) for p in (a, b) for k in (-1, 1) for y in (y0, y1)], c)
    for k in range(posts + 1):
        p = a + d * k / posts
        spar(s, [(p[1] - 0.2, p[0], p[2], 1.3, 1.3), (p[1] + 4.3, p[0], p[2], 1, 1), (p[1] + 5.6, p[0], p[2], 0.1, 0.1)], (COPPER, GOLD[0]))
    return s


def keep_rails():
    s = Shape()
    rail(s, (-22.7, GALLERY, 20.6), (30.8, GALLERY, 20.6), 7)
    rail(s, (-22.9, 1.6, -17.6), (-22.9, GALLERY - 0.2, 19.2), 5)
    line = [(x * 0.94, GALLERY, 36.4 + (z - 36.4) * 0.95) for x, z in PROW]
    for k, (a, b) in enumerate(zip(line, line[1:])):
        rail(s, (a[0], a[1], max(a[2], 38.4)), (b[0], b[1], max(b[2], 38.4)), 2 if k != 2 else 3)
    return s


def eighth(k, r, h, y):
    """Corners of one eighth of a square ring from the opening (radius r) to half width h."""
    def ray(j):
        a = math.pi / 4 * j
        c, d = math.cos(a), math.sin(a)
        m = max(abs(c), abs(d))
        return (r * c, y, r * d), (h * c / m, y, h * d / m)
    return [*ray(k), *ray(k + 1)]


def keep_roof():
    """The hall's ceiling, open in the middle where the core reaches down, and the stepped roof that cradles it."""
    s = Shape()
    levels = ((CEIL, CEIL + 1.5, 33, 33, 9.5, DEEP), (CEIL + 1.5, 46, 34.4, 35.4, 10, PALE), (46, 47, 36, 36, 10.4, DEEP), (47, 53, 30, 18, 11, shade(ROOFS[0], 0.8)), (53, 54.4, 18.6, 18.6, 11, COPPER))
    for y0, y1, h0, h1, r, c in levels:
        for k in range(8):
            s.hull(eighth(k, r, h0, y0) + eighth(k, r, h1, y1), tone(c, 0.03))
    for k in range(4):
        one = Shape()
        clad(one, (-29, 47.2, 29.9), (29, 47.2, 29.9), (17.6, 52.8, 18.4), (-17.6, 52.8, 18.4), 2, 6, (ROOFS[0], ROOFS[1], ROOFS[0]), 0.7)
        if k:
            fins(one, -30, 30, 46.8, 34.4, 8, 10)
        else:
            fins(one, -30, -13, 46.8, 34.4, 2, 10).add(fins(Shape(), 13, 30, 46.8, 34.4, 2, 10))
        for x in (-12, 12):  # ribs under the ceiling run to the opening
            slab(one, (x - 0.9, x + 0.9), (CEIL - 2.2, CEIL + 0.1), (9.6, 30.2), PALE)
        one.hull([(x, y, z) for x in (-3.8, 3.8) for y, z in ((CEIL - 2.4, 9.2), (CEIL - 2.4, 10.4), (CEIL + 0.2, 8.6), (CEIL + 0.2, 10.4))], COPPER)
        spar(one, [(52, 0, 17.4, 5, 4), (61, 0, 19.4, 3.6, 3.4), (73, 0, 17, 0.1, 0.1)], (PALE, COPPER))
        s.add(one, yaw=90 * k)
        two = Shape()  # and claws on the corners of the last step
        spar(two, [(50, 0, 27, 6, 5), (59, 0, 27, 4.4, 4.4), (70, 0, 22, 0.1, 0.1)], (WALLS[2], PALE))
        s.add(two, yaw=90 * k + 45)
    return s


def keep_blade(foot):
    """One of four great forks on the hall's corners. Built on +Z, placed turned by 45 degrees."""
    s = Shape()
    spar(s, [(-foot, 0, 50.6, 24, 24), (-2, 0, 49.6, 19, 21), (6, 0, 49, 17, 19)], (FOOT, shade(FOOT, 1.4)))
    spar(s, [(6, 0, 49, 18, 20), (7.6, 0, 49, 17.4, 19.4)], COPPER)
    spar(s, [(7.6, 0, 49, 16, 18), (46, 0, 49, 13.4, 15)], shade(WALLS[2], 0.62))
    for side in (-1, 1):
        def edge(k, y):  # k = 0 at the wall, 1 at the outer edge
            t = (y - 7.6) / 38.4
            return (side * (8 - 1.3 * t) * (1 - k), y, 49 + (9 - 1.5 * t) * k)
        q = [edge(0.04, 8), edge(0.94, 8), edge(0.94, 45.6), edge(0.04, 45.6)]
        clad(s, *(q if side < 0 else [q[k] for k in (1, 0, 3, 2)]), 6, 1, WALLS, 1.4, 0.12, 0.26, slant=-side)
    spar(s, [(5, 0, 58.4, 2, 3), (46, 0, 57, 1.6, 2.6), (60, 0, 61.4, 0.1, 0.1)], (PALE, COPPER))
    spar(s, [(46, 0, 49, 16, 17.6), (47.8, 0, 49, 17.4, 19), (48.4, 0, 49, 10, 12)], (COPPER, DEEP))
    for k in range(5):  # coil
        spar(s, [(48.4 + k * 2.2, 0, 49, 13 - k * 0.8, 14.4 - k * 0.8), (49.6 + k * 2.2, 0, 49, 11 - k * 0.8, 12.4 - k * 0.8)], COPPER if k % 2 == 0 else shade(COPPER, 0.7))
        spar(s, [(49.5 + k * 2.2, 0, 49, 8, 9), (50.7 + k * 2.2, 0, 49, 8, 9)], DEEP)
    for side in (-1, 1):
        path = [(58, side * 2.4, 49, 5, 8), (66, side * 5.6, 49.6, 4.8, 8), (88, side * 5.4, 48.6, 4, 6.8), (104, side * 4.6, 45.6, 3, 5), (118, side * 3, 41, 0.1, 0.1)]
        spar(s, path, (WALLS[2], PALE, shade(PALE, 0.93), COPPER))
        for y in (74, 82, 90):
            spar(s, [(y, side * 5.5, 49.1, 5.6, 8.8), (y + 1.4, side * 5.5, 49, 5.4, 8.6)], COPPER)
    return s


def tier(half, body, under, peak, cols, windows=1):
    """A floating storey: a keel, clad walls that lean in, and a steep plated roof. y = 0 is the foot of its walls."""
    s, lean, top = Shape(), half * 0.9, half * 1.12
    k = half / 21

    def corner(h, y):
        return [(x * h, y, z * h) for x in (-1, 1) for z in (-1, 1)]
    s.hull(corner(half * 0.22, -under) + corner(half * 0.6, -under * 0.55), shade(FOOT, 1.3)).hull(corner(half * 0.6, -under * 0.55) + corner(half * 1.06, -1.6 * k), shade(WALLS[2], 0.6))
    s.hull(corner(half * 1.12, -1.6 * k) + corner(half * 1.12, 0.1), COPPER)
    s.hull(corner(half, 0) + corner(lean, body), shade(WALLS[2], 0.6))
    s.hull(corner(lean, body - 0.1) + corner(top, body + 2.4 * k), PALE).hull(corner(top * 1.02, body + 2.4 * k) + corner(top * 1.02, body + 3.4 * k), DEEP)
    y0, h0 = body + 3.4 * k, half * 0.84
    s.hull(corner(h0, y0) + corner(half * 0.12, peak), shade(ROOFS[0], 0.8))
    for n in range(4):
        one = Shape()
        clad(one, (-half * 0.95, 0.4, half), (half * 0.95, 0.4, half), (lean * 0.95, body - 0.6, lean), (-lean * 0.95, body - 0.6, lean), 3, cols, WALLS, 0.8 * k + 0.2, 0.1, skip=lambda u, v: abs(u - 0.5) * 2 * half < 3.4 * k and v < 0.8)
        clad(one, (-half * 0.56, -under * 0.53, half * 0.6), (half * 0.56, -under * 0.53, half * 0.6), (half, -2.2 * k, half * 1.05), (-half, -2.2 * k, half * 1.05), 2, max(2, cols - 1), (STONE, WALLS[2]), 0.7 * k + 0.2)
        clad(one, (-h0 * 0.95, y0 + 0.4, h0), (h0 * 0.95, y0 + 0.4, h0), (half * 0.12, peak - 1, half * 0.13), (-half * 0.12, peak - 1, half * 0.13), 4, 2, (ROOFS[0], ROOFS[0], ROOFS[1]), 0.6 * k + 0.2, gap=0.08)
        if windows:
            slab(one, (-1.7 * k, 1.7 * k), (2 * k, body * 0.72), (half - 2, half + 0.1), DEEP)
            lancet(one, 0, 2.4 * k, 3.4 * k, body * 0.74, half - 0.6, 1.4)
        s.add(one, yaw=90 * n)
        two = Shape()  # blades on the corners, below and above
        r = half * 1.414
        spar(two, [(-under * 0.9, 0, r * 0.74, 1, 1), (-1.6 * k, 0, r * 1.1, 5 * k, 6 * k), (body, 0, r * 0.98, 4 * k, 5 * k), (body + 6 * k, 0, r * 1.14, 3.4 * k, 4.6 * k), (body + 20 * k, 0, r * 1.16, 0.1, 0.1)], (COPPER, PALE, PALE, COPPER))
        s.add(two, yaw=90 * n + 45)
    return s


def tier_top():
    """The last tier: hardly more than a spear with twin rods. y = 0 is the foot of its walls; it ends 28 above."""
    s = tier(6.6, 9, 6, 18, 3, 0)
    coil(s, 0, 14, 0, 2, 4, 1.1, 4)
    return tines(s, 17, 12.4, 1.5, 1.3, 2, PALE)


def core():
    """Storm made solid. It hangs from y = 34, over the war table, to y = 84."""
    s = Shape()
    s.hull([(0.4, 34, -0.3), *((math.sin(a) * r, y, math.cos(a) * r) for r, y, n in ((5, 47, 5), (8.4, 62, 6), (6, 73, 5)) for a in np.arange(n) * 2 * math.pi / n + y), (-0.5, 84, 0.4)], LIGHT)
    for k in range(7):
        a, y = k * 2.4, 46 + k * 4.4
        d = np.array([math.sin(a), 0, math.cos(a)])
        side = np.array([d[2], 0, -d[0]])
        far = 8.6 if y < 54 else 11.5 + k % 3 * 1.5  # the shorter ones pass the hole in the ceiling
        s.hull([d * 4 + (0, y - 2, 0), d * 4 + (0, y + 3, 0), d * 5 + side * 1.9 + (0, y, 0), d * 5 - side * 1.9 + (0, y, 0), d * far + (0, y + 6.4, 0)], shade(LIGHT, (0.84, 1.1, 0.95)[k % 3]))
    return s


def keep_arcs():
    """Everything that jumps a gap: tier to tier, blades to the lowest tier, core to the claws round it."""
    s = Shape()
    for a in (0.3, 2.4, 4.6):
        d = np.array([math.sin(a), 0, math.cos(a)])
        bolt(s, d * 3 + (0, 122, 0), d * 2.4 + (0, 131, 0), 1.0, 3, 0.16, fork=False)
        bolt(s, d * 1.6 + (0, 159, 0), d * 1.2 + (0, 167, 0), 0.7, 3, 0.16, fork=False)
    for k in range(4):
        d, side = turn((0, 0, 1), 90 * k + 45), turn((1, 0, 0), 90 * k + 45)
        bolt(s, d * 44 + side * 3.6 + (0, 106, 0), d * 26 + (0, 96, 0), 1.9, 4, 0.1)
        bolt(s, d * 49.4 + side * 4.2 + (0, 71, 0), d * 49.4 - side * 4.2 + (0, 79, 0), 1.2, 3, 0.12, fork=False)
        bolt(s, d * 23 + (0, 67.6, 0), d * 6 + (0, 62 + k, 0), 1.3, 4, 0.1)
    return s


def keep_windows():
    s, y, w, h = Shape(), *SLIT
    for k in (90, 180, 270):
        one = Shape()
        for x in SLITS:
            pane(one, x, y, w, h, (IN - 0.4, OUT + 0.7))
        s.add(one, yaw=k)
    for x in (-20, 20):
        pane(s, x, y, w, h, (OUT - 0.5, OUT + 0.7))
        pane(s, x, 20.8, w, h - 9.8, (IN - 0.4, IN + 0.3))
    return s


def coil_ring(r, thick, sides=12):
    """A broken copper hoop with teeth; level, it turns round the core."""
    s = Shape()
    for k in range(sides):
        a, b = (2 * math.pi * (k + e) / sides for e in (0.06, 0.94))
        s.hull([(math.sin(t) * q, y, math.cos(t) * q) for t in (a, b) for q, y in ((r - thick, 0), (r, thick * 0.8), (r + thick, 0), (r, -thick * 0.8))], COPPER if k % 2 else shade(COPPER, 0.8))
        m = (a + b) / 2
        if k % 3 == 0:
            s.hull([(math.sin(t) * q, y, math.cos(t) * q) for t, q, y in ((a, r, thick), (b, r, thick), (a, r, -thick), (b, r, -thick), (m, r + thick * 3.4, 0), (m, r - thick * 1.6, 0))], PALE)
    return s


def door():
    """One leaf, hinged at x = 0 and reaching to +X, the same on both faces."""
    s = Shape()
    slab(s, (0.1, 7.8), (0.15, 16.4), (-0.35, 0.35), DEEP)
    for z in (-1, 1):
        for y0, y1 in ((0.6, 5), (5.8, 10.6), (11.4, 16)):
            s.hull([(x, y, z * q) for x, y, q in ((0.6, y0, 0.3), (7.4, y0, 0.3), (0.6, y1, 0.3), (7.4, y1, 0.3), (3.4, (y0 + y1) / 2 + 0.6, 0.95))], tone(ROOFS[1], 0.08))
        for y in (5.1, 10.7):
            slab(s, (0.1, 7.7), (y, y + 0.6), sorted((z * 0.3, z * 0.8)), COPPER)
        slab(s, (6.5, 7.1), (4, 12.6), sorted((z * 0.3, z * 1.3)), GOLD[0])
    return slab(s, (-0.35, 0.35), (0.1, 16.8), (-0.6, 0.6), COPPER)


def war_table():
    """The land round Highwatch in relief, on a table twelve can stand at."""
    s = Shape()
    lathe(s, (0, 0, 0), [(5.4, 0.02), (4.4, 0.8), (3.4, 2.2), (6.8, 2.8), (7.6, 3.2), (7.6, 3.8), (6.9, 3.8)], lambda i, k: (DEEP, COPPER, WALLS[2], PALE, PALE, DEEP)[i], 8)
    lathe(s, (0, 0, 0), [(6.8, 3.7), (6.8, 3.95)], lambda i, k: shade(ROOFS[3], 0.7 if k % 2 else 0.8), 8)
    for k in range(11):  # peaks round a pass
        a = 0.5 + k * 0.52
        r = 4.9 - 1.5 * (k % 3) / 2
        h = 1 + 1.5 * ((k * 7) % 5) / 4
        x, z = math.sin(a) * r, math.cos(a) * r
        s.hull([(x + 0.9, 3.9, z), (x - 0.8, 3.9, z + 0.5), (x - 0.2, 3.9, z - 0.9), (x + 0.4, 3.9, z + 0.8), (x + 0.1, 3.9 + h, z)], tone((STONE, WALLS[3], PALE)[k % 3], 0.06))
    slab(s, (-0.5, 0.5), (3.9, 5.2), (-0.5, 0.5), GOLD[0])
    for x, z, c in ((2.2, 1.6, GOLD[1]), (-1.6, 2.4, ROOFS[3]), (-2.4, -1.4, GOLD[1]), (1.2, -2.6, ROOFS[3])):  # markers
        s.hull([(x + a, 3.9, z + b) for a, b in ((-0.3, 0), (0.3, 0), (0, 0.3), (0, -0.3))] + [(x, 5, z)], c)
    for k in range(8):  # stools
        a = math.radians(45 * k + 22.5)
        s.add(Shape().cylinder((0, 0.02, 0), 0.7, 2, DEEP, 6, top=0.5).cylinder((0, 2, 0), 1.1, 0.45, GOLD[1] if k % 2 else ROOFS[1], 6), (math.sin(a) * 10.4, 0, math.cos(a) * 10.4)) if k not in (3, 4) else None
    return s


def war_light():
    """Lines of force on the map: every pylon, and the storm coming."""
    s = Shape()
    for a, b in (((0, 0), (2.2, 1.6)), ((0, 0), (-1.6, 2.4)), ((0, 0), (-2.4, -1.4)), ((0, 0), (1.2, -2.6)), ((2.2, 1.6), (4.6, 0.4)), ((-2.4, -1.4), (-3.4, -3.6))):
        s.beam((a[0], 4.0, a[1]), (b[0], 4.0, b[1]), 0.2, LIGHT, 4)
    return s.hull([(x, y, z) for x, y, z in ((-0.5, 6.4, 0), (0.5, 6.4, 0), (0, 6.4, 0.5), (0, 6.4, -0.5), (0, 5.4, 0), (0, 8.4, 0))], LIGHT)


COLUMNS = [(x, z) for x in (-17.5, 17.5) for z in (-15, 5)] + [(-11, 21.6), (11, 21.6), (25, 21.6)]
HALL_LAMPS = [(x, 13.4, z + 2.2) for x, z in COLUMNS[:4]] + [(-11, 12.2, 19.2), (11, 12.2, 19.2), (-6.6, 9, -27.6), (6.6, 9, -27.6), (-20, 32, 26), (20, 32, 26)]


def keep_fittings():
    """What stands in the hall: columns, the captain's seat, racks, chests, and the arms the lamps hang on."""
    s = Shape()
    for k, (x, z) in enumerate(COLUMNS):
        top = CEIL if k < 4 else GALLERY - 1.5
        spar(s, [(0.02, x, z, 4.6, 4.6), (1.6, x, z, 4.2, 4.2), (2.4, x, z, 3, 3)], (DEEP, COPPER), True)
        spar(s, [(2.4, x, z, 3.4, 3.4), (top - 5, x, z, 2.8, 2.8)], WALLS[3])
        spar(s, [(2.4, x, z, 2, 2), (top - 5, x, z, 2.3, 2.3)], shade(WALLS[2], 0.8), True)
        spar(s, [(top - 5, x, z, 3, 3), (top - 0.05, x, z, 7 if k < 4 else 4.6, 7 if k < 4 else 4.6)], PALE, True)
        for y in ((9, 10.4, 20, 21.4) if k < 4 else (8, 9.4)):
            s.add(Shape().cylinder((0, 0, 0), 2.1, 0.8, COPPER, 8, top=1.9), (x, y, z))
    for x, y, z in HALL_LAMPS:
        back = -31 if y == 9 else 31 if y == 32 else z - 2.2 if z < 19 else z + 2.2
        s.beam((x, y + 1.9, back), (x, y + 1.9, z), 0.4, COPPER)
        s.beam((x, y + 2, z), (x, y + 1.2, z), 0.5, COPPER)
    for k, (w, d) in enumerate(((11, 9.6), (8.4, 7.4))):
        slab(s, (-w, w), (0.02, (k + 1) * 1.1), (-31, -31 + d), (DEEP, STONE)[k])
        slab(s, (-w, w), ((k + 1) * 1.1 - 0.35, (k + 1) * 1.1 + 0.03), (-31 + d - 0.3, -31 + d + 0.12), COPPER)
    slab(s, (-2, 2), (2.2, 4.4), (-29.6, -26.4), DEEP).hull([(x, y, z) for x, y, z in ((-2.2, 4.4, -29.9), (2.2, 4.4, -29.9), (-2.2, 4.4, -29.2), (2.2, 4.4, -29.2), (-2.6, 9, -30.2), (2.6, 9, -30.2), (0, 14.4, -30.5))], ROOFS[1])
    slab(s, (-1.7, 1.7), (4.4, 4.9), (-29, -26.6), GOLD[1])
    for side in (-1, 1):
        slab(s, sorted((side * 2, side * 2.7)), (2.2, 6), (-29.4, -26.2), PALE)
        spar(s, [(2.2, side * 3.4, -30, 1, 1), (12, side * 3.6, -30, 0.9, 0.9), (17, side * 3.0, -30, 0.1, 0.1)], (PALE, COPPER))
    for z in (-24, -8, 8):  # racks of spears and halberds on the east wall
        slab(s, (28.6, 30.6), (0.02, 1.2), (z - 5, z + 5), WOOD).box((30.2, 6.2, z), (0.6, 0.7, 10), WOOD)
        for k in range(6):
            q = z - 4 + k * 1.6
            s.beam((29.2, 1.2, q), (30, 11, q), 0.35, WOOD)
            if k % 2:
                s.hull([(30 + a, y, q + b) for a, y, b in ((-0.2, 10.4, 0.7), (0.2, 10.4, 0.7), (-0.2, 10.4, -0.7), (0.2, 10.4, -0.7), (0.2, 14, 0))], PALE)
            else:
                s.hull([(30 + a, y, q + b) for a in (-0.15, 0.15) for y, b in ((9.6, 0), (12.8, 0), (9.2, 1.2), (11.6, 1.4))], COPPER)
    for x, z in ((20, -28), (-20, -28)):  # chests of maps
        slab(s, (x - 3.4, x + 3.4), (0.02, 2.6), (z - 1.8, z + 1.8), WOOD)
        s.gable((x, 2.6, z), (7, 1.4, 3.8), shade(WOOD, 1.25))
        for a in (-2.4, 2.4):
            slab(s, (x + a - 0.3, x + a + 0.3), (0.05, 2.9), (z - 2, z + 2), COPPER)
    return s


# ---------------------------------------------------------------- pylons and cables
ARM, HUNG = 5.2, 33.0  # where a pylon carries its two cables


def pylon():
    """Three splayed legs, a mast, arms with insulators, and the fork."""
    s = Shape()
    for k in range(3):
        d = turn((0, 0, 1), 120 * k)
        s.hull([d * 4.4 + np.array(p) for p in ((-1.3, -7, -1.3), (1.3, -7, -1.3), (-1.3, -7, 1.3), (1.3, -7, 1.3), (-1, 0.9, -1), (1, 0.9, -1), (-1, 0.9, 1), (1, 0.9, 1))], FOOT)
        s.beam(d * 4.3 + (0, 0.6, 0), d * 0.7 + (0, 13, 0), 1.2, PALE)
        s.beam(d * 2.7 + (0, 5.4, 0), turn((0, 0, 1), 120 * k + 120) * 2.7 + (0, 5.4, 0), 0.5, COPPER)
    spar(s, [(5, 0, 0, 1.6, 1.6), (12, 0, 0, 3, 3), (30, 0, 0, 2.2, 2.2), (37, 0, 0, 2.2, 2.2)], (DEEP, WALLS[2], WALLS[0]))
    for y in (13, 21):
        spar(s, [(y, 0, 0, 3.8, 3.8), (y + 1.1, 0, 0, 3.4, 3.4)], COPPER)
    s.hull([(x, y, z) for x, y, z in ((-ARM - 0.8, 35.6, 0), (ARM + 0.8, 35.6, 0), (0, 36.4, 0.8), (0, 36.4, -0.8), (0, 34, 0.8), (0, 34, -0.8))], PALE)
    for x in (-ARM, ARM):
        coil(s, x, HUNG - 0.1, 0, 0.8, 3, 0.75)
    coil(s, 0, 37, 0, 1.8, 4, 1)
    return tines(s, 39.6, 17, 2.6, 1.3, 2, PALE)


def pylon_light():
    s = Shape()
    bolt(s, (-1.5, 45.4, 0), (1.4, 48.4, 0), 0.6, 3, 0.18, fork=False)
    return bolt(s, (1.5, 48, 0), (-1.2, 52.4, 0), 0.5, 3, 0.18, fork=False)


def strike():
    """A leap between a turret's rods, on the few places where lightning really plays. Zero is the root of the fork."""
    s = Shape()
    bolt(s, (-1.9, 8, 0), (1.9, 15, 0), 0.9, 4, 0.14)
    return bolt(s, (1.9, 14, 0), (0.2, 34, 0), 0.8, 5, 0.1)


def cable(s, a, b, sag, thick=0.42):
    a, b = np.array(a, float), np.array(b, float)
    n = max(5, round(np.linalg.norm(b - a) / 14))
    pts = [a + (b - a) * t - (0, sag * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, n + 1)]
    for p, q in zip(pts, pts[1:]):
        s.beam(p, q, thick, DEEP, 3)
    for t in (0.33, 0.67):  # weights that keep it from swinging
        p = a + (b - a) * t - (0, sag * 4 * t * (1 - t), 0)
        s.hull([p + np.array(d) for d in ((0.6, -0.3, 0), (-0.6, -0.3, 0), (0, -0.3, 0.6), (0, -0.3, -0.6), (0, 0.6, 0), (0, -1.6, 0))], COPPER)
    return s


# ---------------------------------------------------------------- the square and the streets
def lay(s, corners, top, color, down=0.7):
    """A thin stone whose corners follow the ground."""
    return s.hull([(x, ground(x, z) + h, z) for x, z in corners for h in (top, -down)], color)


def local(s, at, y):
    s.verts = [(a - at[0], b - y, c - at[1]) for a, b, c in s.verts]
    return s


def square(at, toward):
    """The muster ground, flush with the land: a ring, bolts that run in to the middle, and a stone for every soldier in the ranks."""
    s = Shape()

    def p(r, a):
        t = toward + a
        return at[0] + math.sin(t) * r, at[1] + math.cos(t) * r
    for r0, r1, m in ((4, 12.6, 14), (12.6, 20.6, 22), (20.6, 28.8, 32)):
        for k in range(m):
            t = [2 * math.pi * (k + e + 0.3 * (m % 4)) / m for e in (0.015, 0.985)]
            lay(s, [p(q, a) for a in t for q in (r0 + 0.1, r1 - 0.1)], 0.07, tone((STONE, WALLS[0], WALLS[2])[k % 3], 0.05))
    n = 48
    for k in range(n):
        a, b = 2 * math.pi * (k + 0.04) / n, 2 * math.pi * (k + 0.96) / n
        lay(s, [p(r, t) for t in (a, b) for r in (31, 33.6)], 0.2, tone(PALE if k % 4 else COPPER, 0.05))
        lay(s, [p(r, t) for t in (a, b) for r in (28.8, 30.8)], 0.13, tone(DEEP, 0.08))
    for k in range(6):
        a = 2 * math.pi * k / 6
        line = [(28.4, a), (20.6, a + 0.13), (21.4, a - 0.05), (12.4, a + 0.12), (13.4, a - 0.12), (4.6, a)]
        for i, ((r0, a0), (r1, a1)) in enumerate(zip(line, line[1:])):
            w = 1.5 - 0.16 * i
            u, v = np.array(p(r0, a0)), np.array(p(r1, a1))
            d = np.array([v[1] - u[1], u[0] - v[0]]) / np.linalg.norm(v - u) * w
            lay(s, [u + d, u - d, v + d * 0.8, v - d * 0.8], 0.32 + 0.11 * (i % 2), COPPER if i % 2 else shade(COPPER, 0.86))
        for i in range(3):  # ranks
            for j in range(4 - (i == 0)):
                r, b = 14.5 + i * 5, a + math.pi / 6 + (j - (3 - (i == 0)) / 2) * 3.2 / (14.5 + i * 5)
                lay(s, [p(r + dr, b + da / r) for dr in (-0.8, 0.8) for da in (-0.8, 0.8)], 0.2, tone(PALE, 0.05))
    lay(s, [p(4.2, 2 * math.pi * k / 6) for k in range(6)], 0.55, DEEP)
    return lay(s, [p(3, 2 * math.pi * (k + 0.5) / 6) for k in range(6)], 0.68, GOLD[0])


def standard():
    """A company's stone at the edge of the square: its fork, its number in copper bars, a rail for its spears."""
    s = Shape()
    spar(s, [(-4, 0, 0, 5.4, 4.4), (0.8, 0, 0, 5, 4)], FOOT, True).box((0, 1.2, 0), (4.4, 0.8, 3.4), COPPER)
    s.hull([(x, y, z) for x, y, z in ((-1.8, 1.6, 1.2), (1.8, 1.6, 1.2), (-1.8, 1.6, -1.2), (1.8, 1.6, -1.2), (-1.4, 13, 0.7), (1.4, 13, 0.7), (-1.4, 13, -0.7), (1.4, 13, -0.7), (0, 1.6, 2), (0, 12, 1.4), (0, 1.6, -2), (0, 12, -1.4))], WALLS[2])
    for y in (4, 5.4, 6.8):
        slab(s, (-1.3, 1.3), (y, y + 0.7), (-2 + y * 0.05, 2 - y * 0.05), COPPER)
    return tines(s, 12.6, 12, 1.8, 1.2, 1.7, PALE)


WATCH_STEPS, WATCH_TURN = 14, 20  # steps round the mast, degrees each


def watch():
    """A watch platform that hangs on a mast: its steps are slabs with nothing under them. Zero is the ground."""
    s, top = Shape(), (WATCH_STEPS + 0) * TREAD

    def p(r, a, y):
        t = math.radians(a)
        return (math.sin(t) * r, y, math.cos(t) * r)
    spar(s, [(-10, 0, 0, 7, 7), (0.6, 0, 0, 6, 6)], FOOT).add(coil(Shape(), 0, 0.6, 0, 2.8, 2, 1.2))
    spar(s, [(0.6, 0, 0, 3.6, 3.6), (top - 1, 0, 0, 3, 3), (top + 12, 0, 0, 2.2, 2.2)], (WALLS[2], WALLS[0]))
    for k in range(WATCH_STEPS):
        a, y = k * WATCH_TURN, (k + 1) * TREAD
        s.hull([p(r, a + e, y - d) for r in (3.4, 11) for e in (0.1, WATCH_TURN - 0.1) for d in (0, 0.7)], tone((STONE, WALLS[0])[k % 2], 0.04))
        s.hull([p(r, a + e, y - d) for r, e, d in ((4, 4, 0.7), (10, 3, 0.7), (4, 16, 0.7), (10, 17, 0.7), (6, 10, 2))], shade(COPPER, 0.85))
    start, wide = WATCH_STEPS * WATCH_TURN, 220
    parts = 8
    for k in range(parts):
        a, b = start + wide * k / parts, start + wide * (k + 1) / parts
        s.hull([p(r, t, y) for t in (a, b) for r, y in ((2, top), (13, top), (13.6, top - 0.5), (2, top - 0.9), (11, top - 1.3))], tone((STONE, WALLS[0])[k % 2], 0.05))
        s.hull([p(r, t, top + y) for t in (a + 0.6, b - 0.6) for r, y in ((12, 0), (13.2, 0), (12.9, 2.8), (13.9, 2.8))], tone(WALLS[2], 0.06))
        s.hull([p(r, t, top + y) for t in (a, b) for r in (12.6, 14.2) for y in (2.8, 3.5)], COPPER)
        if k % 2:
            m = (a + b) / 2
            s.hull([p(12.8, m - 4, top + 3.5), p(12.8, m + 4, top + 3.5), p(14.2, m - 4, top + 3.5), p(14.2, m + 4, top + 3.5), p(15.6, m, top + 9)], ROOFS[0])
    s.hull([p(r, start + wide + e, top + y) for e in (0, 1.4) for r in (3, 13) for y in (0, 3)], WALLS[2])  # no step off the far end
    coil(s, 0, top + 11, 0, 1.8, 3, 1.1)
    tines(s, top + 14, 13, 2, 1.2, 1.8, PALE)
    s.beam((0, top + 9, 0), p(5, start + wide / 2, top + 10), 0.6, COPPER)  # carries a lamp
    return s


def lamp():
    """A leaning blade on a cut foot that holds a warm drop out over the street between two tines, in a cage of iron."""
    s = Shape()
    spar(s, [(-3, 0, 0, 3.2, 3.2), (0.4, 0, 0, 2.8, 2.8), (1.2, 0, 0, 1.9, 1.9)], (FOOT, STONE))
    spar(s, [(1.1, 0, 0, 1.3, 2.2), (10.4, 0, -0.5, 0.95, 1.6), (13, 0, 0.1, 0.95, 1.5), (16.2, 0, 0.5, 0.05, 0.05)], (WALLS[2], shade(PALE, 0.85), COPPER))
    for y, w in ((1.9, 1.75), (5.2, 1.6), (9.4, 1.35)):  # straps
        spar(s, [(y, 0, -0.05 * y, w, w * 1.5), (y + 0.5, 0, -0.05 * y, w, w * 1.5)], IRON_)
    for x in (-0.95, 0.95):
        s.hull([(x + a, y, z) for a in (-0.14, 0.14) for y, z in ((12.8, 0), (13.6, 0), (13.2, 4.9), (12.9, 3.6))], COPPER)
        s.hull([(x + a, y, z) for a in (-0.14, 0.14) for y, z in ((10, 0.3), (10.5, 0.3), (12.9, 2.6), (12.9, 3.1))], IRON_)
    slab(s, (-1.05, 1.05), (12.95, 13.35), (4.2, 4.6), COPPER)
    slab(s, (-0.95, 0.95), (12.9, 13.3), (2.2, 2.6), COPPER)
    for a in range(4):  # the cage round the drop
        x, z = math.sin(math.pi / 4 + a * math.pi / 2) * 0.95, math.cos(math.pi / 4 + a * math.pi / 2) * 0.95
        s.beam((x, 13, 3.7 + z), (x * 0.9, 10.6, 3.7 + z * 0.9), 0.14, IRON_, 4)
    return s.hull([(x, y, 3.7 + z) for y, r in ((10.3, 1), (10.55, 1)) for x in (-r, r) for z in (-r, r)], IRON_)


def drop_shape():
    s = Shape()
    for k in range(4):
        a, b = math.pi / 2 * k, math.pi / 2 * (k + 1)
        ring = [(math.sin(t) * 0.75, 0.2, math.cos(t) * 0.75) for t in (a, b)]
        s.poly([*ring, (0, 1.3, 0), (0, -1.7, 0)], [(0, 1, 2), (1, 0, 3)], [shade(WARM, 1 if k % 2 else 0.9), shade(WARM, 0.8)])
    return s


def bench():
    """A seat for one watch: thick boards on cut stone, a back that leans, iron at the ends."""
    s = Shape()
    for x in (-2.7, 2.7):
        s.hull([(x + a, y, z) for a in (-0.55, 0.55) for y, z in ((-3.5, -1.1), (-3.5, 0.9), (1.05, -1), (1.05, 0.95))], STONE)
        s.hull([(x + a, y, z) for a in (-0.16, 0.16) for y, z in ((1, -1.05), (1, -0.7), (3.5, -1.75), (3.5, -1.45))], IRON_)
    for k in range(3):
        slab(s, (-3.9 + 0.1 * (k % 2), 3.9 - 0.12 * (k % 2)), (1.05, 1.36), (-0.9 + k * 0.62, -0.34 + k * 0.62), tone(shade(WOOD, 1.5), 0.08))
    for k in range(2):
        y, z = 2 + k * 0.85, -1.22 - k * 0.24
        s.hull([(x, y + b, z + c) for x in (-3.8, 3.8) for b, c in ((0, 0), (0.62, -0.17), (0, 0.24), (0.62, 0.07))], tone(shade(WOOD, 1.4), 0.08))
    return s


def banner_post():
    s = Shape()
    spar(s, [(-3.5, 0, 0, 3.6, 3.6), (0.7, 0, 0, 3.2, 3.2), (2, 0, 0, 2, 2)], (FOOT, COPPER))
    spar(s, [(1.8, 0, 0, 1.4, 1.4), (24, 0, 0, 1, 1)], DEEP)
    s.beam((-3.6, 22.4, 0.9), (3.6, 22.4, 0.9), 0.5, COPPER)
    return tines(s, 23.4, 7, 1.2, 0.8, 1.1, PALE)


def banner():
    """Hangs from y = 0, cut to a slant like a torn sail, and carries the bolt."""
    s, w = Shape(), 3
    bend = (0, 0.35, 0.05, 0.4, 0.15)
    for k in range(4):
        y0, y1 = -k * 3.6, -(k + 1) * 3.6
        for x0, x1, c in ((-w, -w + 0.7, DEEP), (-w + 0.7, w - 0.7, GOLD[k % 2]), (w - 0.7, w, DEEP)):
            low = [y1 - (1.7 * (x / w + 1) if k == 3 else 0) for x in (x0, x1)]
            s.hull([(x, y, z + d) for x, l in ((x0, low[0]), (x1, low[1])) for y, z in ((y0, bend[k]), (l, bend[k + 1])) for d in (0, 0.2)], c)
    for pts in (((0.5, -2), (-1.3, -7), (0.2, -7), (1.1, -2)), ((1.4, -5.8), (-0.4, -5.8), (-0.9, -11.6))):
        s.hull([(x, y, z) for x, y in pts for z in (0.05, 0.72)], DEEP)
    return s


# ---------------------------------------------------------------- the Catcher: lightning caught, stored and led away
CROWN, JAR_RING = 72.0, 10.4  # where its fork begins, and how far out its jars stand


def round_(s, at, rings, colors, sides=18):
    """Turned pots and pipes: rings are (radius, height), one colour for each step."""
    return lathe(s, at, rings, lambda i, k: colors[i % len(colors)], sides)


def catcher_base():
    """Three heavy steps in twelve parts, split by the channels that lead the rest of a strike into the earth."""
    s = Shape()
    for r0, r1, y0, y1, c in ((0, 15.4, -7, 1.1, shade(FOOT, 1.5)), (0, 13.4, 1.0, 2.2, shade(STONE, 0.86))):
        for k in range(12):
            a, b = math.radians(30 * k + 1), math.radians(30 * k + 29)
            s.hull([(math.sin(t) * r, y, math.cos(t) * r) for t in (a, b) for r, y in ((2, y0), (r1 + 0.6, y0), (r1, y1 - 0.25), (r1 - 0.3, y1), (2, y1))], tone(c, 0.06))
    for k in range(12):  # armour on the edge of the lower step
        t = math.radians(30 * k)
        if k % 4 == 2:
            continue
        s.hull([(math.sin(t + d) * r, y, math.cos(t + d) * r) for d in (-0.05, 0.05) for r, y in ((14.6, 1), (16, -1.5), (15.6, 1.6), (14.8, 1.9))], COPPER if k % 2 else WALLS[2])
    for k in range(3):  # the three earth bars: down the steps and into scorched, glassy ground
        d = turn((0, 0, 1), 120 * k + 60)
        n = turn((1, 0, 0), 120 * k + 60)
        for w in (-1.1, 1.1):
            line = [(9.4, 2.5), (13.6, 2.6), (14.2, 1.5), (15.8, 1.5), (17.4, -2.5)]
            for (r0, y0), (r1, y1) in zip(line, line[1:]):
                s.beam(d * r0 + n * w + (0, y0, 0), d * r1 + n * w + (0, y1, 0), 0.75, COPPER, 6)
        for r in (11.4, 14.9):
            s.hull([d * (r + e) + n * w + (0, y, 0) for e in (-0.4, 0.4) for w in (-2.1, 2.1) for y in ((2.1, 3.2) if r < 12 else (1, 2.1))], DEEP)
    return s


def catcher_blade():
    """One of three great blades that carry the column: +Z is outward."""
    s = Shape()
    line = [(2.2, 11.8, 5.6, 3.0), (14, 8.2, 5.2, 2.6), (34, 5.6, 4.2, 2.1), (56, 4.3, 3.2, 1.7), (CROWN - 4, 4.0, 2.4, 1.4)]  # height, middle, depth, thickness
    for (y0, m0, d0, w0), (y1, m1, d1, w1) in zip(line, line[1:]):
        s.hull([(a * w * f, y, m + b * d / 2) for y, m, d, w in ((y0, m0, d0, w0), (y1, m1, d1, w1)) for a in (-0.5, 0.5) for b, f in ((-1, 1), (0.55, 1), (1, 0.12))], tone(WALLS[2], 0.05))
        s.hull([(a * w * 0.17, y, m + d * b) for y, m, d, w in ((y0, m0, d0, w0), (y1, m1, d1, w1)) for a in (-0.5, 0.5) for b in (0.46, 0.56)], PALE)
        for q in (-1, 1):  # armour on both faces, a riveted strap at each joint
            quad = [(q * (w0 / 2), y0 + 0.4, m0 - d0 * 0.45), (q * (w0 / 2), y0 + 0.4, m0 + d0 * 0.2), (q * (w1 / 2), y1 - 1.2, m1 + d1 * 0.2), (q * (w1 / 2), y1 - 1.2, m1 - d1 * 0.45)]
            clad(s, *(quad if q < 0 else [quad[k] for k in (1, 0, 3, 2)]), 4, 2, (WALLS[0], WALLS[2], STONE), 0.5, 0.08, 0.2, slant=q)
            for e in range(4):  # studs on the strap
                s.hull([(q * (w1 / 2 + d), y1 - 0.2 + b, m1 + d1 * (-0.46 + 0.24 * e) + c) for d, b, c in ((0.3, 0.3, 0), (0.3, -0.3, 0), (0.3, 0, 0.3), (0.3, 0, -0.3), (0.62, 0, 0))], PALE)
        s.hull([(a * (w1 / 2 + 0.35), y1 + e, m1 + b * d1) for a in (-1, 1) for e in (-0.9, 0.5) for b in (-0.56, 0.36)], COPPER)
    s.hull([(a, y, z) for a in (-1.2, 1.2) for y, z in ((CROWN - 8, 3), (CROWN - 5, 5.4), (CROWN - 3.4, 5.2), (CROWN - 3.4, 1))], DEEP)
    return s


def catcher_column():
    """A stack of glazed pots round a copper core, and over it the fork."""
    s = Shape()
    round_(s, (0, 0, 0), [(5.2, 2), (5.2, 3.6), (4.2, 4.4), (3.4, 4.8)], (DEEP, COPPER, STONE), 16)
    y, k = 4.8, 0
    while y < CROWN - 12:  # each pot a skirt that sheds the rain, smaller as they go up
        r, h = 3.5 - 1.3 * y / CROWN, 5.6 - 1.6 * y / CROWN
        dark = k % 4 == 3
        round_(s, (0, y, 0), [(r * 0.55, 0), (r, h * 0.1), (r * 0.96, h * 0.26), (r * 0.56, h * 0.62), (r * 0.5, h)] if not dark else [(r * 0.7, 0), (r * 0.7, h * 0.94), (r * 0.5, h)], (shade(PALE, 0.8), shade(PALE, 0.92), PALE, shade(PALE, 0.9)) if not dark else (COPPER, COPPER), 16)
        y, k = y + h, k + 1
    round_(s, (0, y, 0), [(1.2, 0), (1.5, CROWN - 6 - y), (4.6, CROWN - 4 - y), (5, CROWN - 1.6 - y), (3.6, CROWN - y), (0.1, CROWN + 0.4 - y)], (COPPER, DEEP, COPPER, DEEP, DEEP), 16)
    for q in (-1, 1):  # arms for the cables
        s.beam((q * 3, CROWN - 5, 0), (q * 5.6, CROWN - 4.6, 0), 1, COPPER, 6)
    tines(s, CROWN - 1, 40, 5.4, 2.6, 3.8, PALE)
    for q in (-1, 1):
        for h in (9, 15):
            s.hull([(q * 4 + a, CROWN + h + b, c) for a in (-1.9, 1.9) for b in (-0.5, 0.5) for c in (-2.2, 2.2)], COPPER)
    return s


def catcher_jar():
    """A storage jar taller than two people: glazed clay in iron hoops, a slot of thick glass towards the square, and the arm that fills it from the column."""
    s = Shape()
    round_(s, (0, 0, 0), [(2.4, 0), (2.4, 0.8), (1.95, 1.0), (2.25, 2.6), (2.3, 6.4), (1.9, 8), (1.1, 8.7), (1.1, 9.2)], (IRON_, shade(STONE, 0.8), GLAZE, GLAZE, GLAZE, GLAZE, IRON_), 18)
    for y in (2.5, 6.2):
        round_(s, (0, y, 0), [(2.3, 0), (2.5, 0.05), (2.5, 0.6), (2.3, 0.65)], (IRON_,), 18)
    for q in (-1, 1):  # the frame of the slot
        s.hull([(q * x, y, z) for x in (0.42, 0.8) for y in (3, 6.3) for z in (1.9, 2.62)], COPPER)
    round_(s, (0, 9.2, 0), [(1.5, 0), (1.5, 0.35), (0.5, 0.7), (0.5, 1.9), (0.85, 2.1), (0.1, 2.8)], (COPPER, COPPER, COPPER, PALE, PALE), 14)
    pts = [(0, 11, 0), (0, 12.6, -1.6), (0, 13.6, -4.2), (0, 13.4, -7.4)]
    for a, b in zip(pts, pts[1:]):
        s.beam(a, b, 0.62, COPPER, 7)
    return s


IRON_, GLAZE = 0x353B48, 0x3C4964


def jar_light():
    return slab(Shape(), (-0.4, 0.4), (3.05, 6.25), (2.1, 2.45), LIGHT)


def catcher_light():
    """The strike itself, down the sky into the fork, and what is left of it between the tines."""
    s = Shape()
    bolt(s, (9, CROWN + 92, -6), (0.4, CROWN + 34, 0), 1.6, 6, 0.09)
    bolt(s, (0.4, CROWN + 36, 0), (0, CROWN + 1, 0), 1.2, 6, 0.05, fork=False)
    bolt(s, (-2.4, CROWN + 24, 0), (2.4, CROWN + 28, 0), 0.6, 4, 0.16, fork=False)
    return bolt(s, (2.4, CROWN + 11, 0), (-2.4, CROWN + 14, 0), 0.6, 4, 0.16, fork=False)


# ---------------------------------------------------------------- the Standing Strike
GLASS = (0x171B26, 0x222938, 0x2F394E, 0x465470)
STRUCK = [((-1, -3, 0), 4.4), ((4.4, 14.5, -0.8), 3.7), ((-3.2, 18.5, 0.6), 3.6), ((4.6, 38, 1), 3.1), ((-4.4, 42.5, -0.6), 3.0), ((3, 63, 0.4), 2.3), ((-3.4, 66.5, 1), 2.1), ((3.4, 88, 0), 0.12)]  # corners of the bolt, and how thick it is there
FORKS = [[((-3.6, 43, -0.6), 2.0), ((-12, 34.5, 2), 1.6), ((-10.4, 32, 2.4), 1.4), ((-17.5, 16.5, 4.5), 0.08)], [((4, 37.5, 1), 1.9), ((12.6, 29.5, -1.6), 1.4), ((11, 27.4, -2), 1.2), ((16.6, 12.5, -4), 0.08)],
         [((-2.8, 66, 1), 1.6), ((-10.6, 57.5, -1.6), 1.1), ((-9.2, 55.6, -1.8), 1.0), ((-13.6, 44, -3), 0.06)]]  # they part downwards, the way it came
ANCHORS = [(18.4 * math.sin(math.radians(a)), 18.4 * math.cos(math.radians(a))) for a in (36, 108, 180, 252, 324)]


def shard(s, a, b, r0, r1, sides=7, seed=0):
    """A stretch of black glass between two corners of a strike: broken faces of uneven width, their shine changing from one to the next."""
    q = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    ts = np.sort(q.uniform(0, 2 * math.pi / sides * 0.7, sides) + 2 * math.pi * np.arange(sides) / sides)
    a, b = a - d * r0 * 0.35, b + d * r1 * 0.35
    rings = []
    for t, r in ((0, r0), (0.33, r0 * 0.67 + r1 * 0.33), (0.7, r0 * 0.3 + r1 * 0.7), (1, r1)):
        k = q.uniform(0.82, 1.14, sides)
        rings += [a + (b - a) * t + (u * math.cos(w) + v * math.sin(w)) * max(r, 0.05) * e for w, e in zip(ts, k)]
    faces, colors = [], []
    for i in range(3):
        for k in range(sides):
            j = (k + 1) % sides
            c = [GLASS[int(q.integers(4))] for _ in range(2)]
            faces += [(i * sides + k, i * sides + j, (i + 1) * sides + j), (i * sides + k, (i + 1) * sides + j, (i + 1) * sides + k)]
            colors += c
    m = np.mean(rings, 0)
    p = [np.array(rings[i]) for i in faces[0]]
    if np.cross(p[1] - p[0], p[2] - p[0]) @ (np.mean(p, 0) - m) < 0:
        faces = [f[::-1] for f in faces]
    s.poly(rings, faces, colors)
    return s


def struck_glass():
    """Lightning that turned to black glass while it fell. It has stood here since."""
    s, n = Shape(), 0
    for (a, r), (b, q) in zip(STRUCK, STRUCK[1:]):
        n += 1
        shard(s, a, b, r, q, 8, n)
    for line in FORKS:
        for (a, r), (b, q) in zip(line, line[1:]):
            n += 1
            shard(s, a, b, r, q, 6, n)
    for k in range(9):  # what splashed up round its foot and set
        a = 2 * math.pi * k / 9 + 0.2 * (k % 3)
        r, h = 4.6 + 1.7 * (k % 3), 2.4 + 2.3 * ((k * 2) % 3)
        shard(s, (math.sin(a) * r * 0.75, -1.5, math.cos(a) * r * 0.75), (math.sin(a) * (r + h * 0.55), h, math.cos(a) * (r + h * 0.55)), 1.5, 0.1, 5, 40 + k)
    a, b = np.array(STRUCK[2][0]), np.array(STRUCK[3][0])  # the collar the chains hold it by
    for t in (0.2, 0.32):
        c = a + (b - a) * t
        ring = [(math.sin(w) * 4.1, math.cos(w) * 4.1) for w in np.arange(10) * math.pi / 5]
        for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
            s.hull([(c[0] + x * k, c[1] + y, c[2] + z * k) for x, z in ((x0, z0), (x1, z1)) for k in (0.86, 1.06) for y in (-0.55, 0.55)], IRON_)
    return s


def struck_ground(deep):
    """The earth where it came down: slabs thrown up and outward, a ring of anchors, and the helms of those who were standing here."""
    s, q = Shape(), np.random.default_rng(5)
    for ring, (r, n, tip, long) in enumerate(((7.6, 9, 46, 6.2), (12.4, 13, 26, 5.6), (16.6, 9, 9, 5))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (ring % 2) + q.uniform(-0.16, 0.16)) / n
            if ring == 2 and min(abs((math.degrees(a) - g + 180) % 360 - 180) for g in (36, 108, 180, 252, 324)) < 15:
                continue
            wide, thick = 2 * math.pi * r / n * q.uniform(0.62, 0.86), q.uniform(1.1, 1.7)
            one, t = Shape(), math.radians(tip * q.uniform(0.75, 1.2))
            w0, w1 = wide / 2, wide / 2 * q.uniform(0.6, 1.0)
            c = tone((STONE, WALLS[2], shade(FOOT, 1.7))[(k + ring) % 3], 0.07)
            foot = [(-w0, 0), (w0, 0), (w1, long * q.uniform(0.75, 1)), (-w1 * q.uniform(0.3, 1), long)]
            pts = []
            for x, z in foot:  # hinged at its outer edge, its inner edge lifted
                for h in (0, -thick):
                    pts.append((x, z * math.sin(t) + h * math.cos(t) - 0.9, -z * math.cos(t) + h * math.sin(t) + long * 0.5))
            one.hull(pts, c)
            s.add(one, (math.sin(a) * r, 0, math.cos(a) * r), math.degrees(a))
    round_(s, (0, 0, 0), [(8.4, -deep), (8.4, 0.02), (6, 0.3), (3, 0.9)], (GLASS[0], GLASS[1], GLASS[2]), 14)
    for x, z in ANCHORS:  # blocks as heavy as a wagon, with a ring
        a = math.degrees(math.atan2(x, z))
        one = Shape()
        one.hull([(p * w, y, e * w) for y, w in ((-deep, 2.5), (1.5, 2.3), (2.5, 1.7)) for p in (-1, 1) for e in (-1, 1)], shade(STONE, 0.86))
        for p in (-1.2, 1.2):
            slab(one, (p - 0.25, p + 0.25), (-0.5, 2.75), (-2.4, 2.4), IRON_)
        for w in range(8):
            t0, t1 = math.pi * w / 8, math.pi * (w + 1) / 8
            one.beam((math.cos(t0) * 0.95, 2.4 + math.sin(t0) * 1.3, -0.5), (math.cos(t1) * 0.95, 2.4 + math.sin(t1) * 1.3, -0.5), 0.42, COPPER, 6)
        s.add(one, (x, 0, z), a)
    kerb = [math.radians(a) for a in np.linspace(-20, 20, 6)]
    for k, a in enumerate(kerb):  # a low stone towards the square, a helm for each
        p = np.array((math.sin(a) * 20.4, 0, math.cos(a) * 20.4))
        one = Shape()
        one.hull([(x, y, z) for x in (-1.32, 1.32) for y, z in ((-deep, -1), (-deep, 1), (1.3, -0.85), (1.3, 0.85))], tone(WALLS[2], 0.06))
        fit.helmet(one, (0, 1.32, 0.05), (-14, 10, -5, 17, -9, 4)[k], shade(WALLS[0], 0.8 + 0.06 * (k % 3)), COPPER)
        s.add(one, p, math.degrees(a))
    return s


def struck_chains():
    """Five chains from its collar to the ring of anchors, drawn tight."""
    s = Shape()
    a, b = np.array(STRUCK[2][0]), np.array(STRUCK[3][0])
    c = a + (b - a) * 0.26
    for x, z in ANCHORS:
        d = np.array((x, 0, z)) / math.hypot(x, z)
        fit.chain(s, c + d * 4, np.array((x, 3.5, z)) - d * 0.5, 0.95, IRON_, 0.6)
    return s


def struck_light():
    """What still runs in it: a thread along the cracks, no more."""
    s = Shape()
    for n, ((a, r), (b, q)) in enumerate(list(zip(STRUCK, STRUCK[1:]))[:6]):
        a, b, m = np.array(a, float), np.array(b, float), (r + q) / 2
        for way in (1, -1):
            e = np.array((0.25, 0, way * 0.97))
            mid = (a + b) / 2 + e * m * 1.03 + (0.5, 0, 0)
            if (n + (way > 0)) % 3:  # it breaks off and goes on elsewhere
                s.beam(a + e * r * 0.98, mid, 0.13, LIGHT, 3)
            if (n + (way > 0)) % 3 != 1:
                s.beam(mid, b + e * q * 0.98, 0.13, LIGHT, 3)
    return s


def barrier():
    """Cover by the road: three storm blades raked out of one block, tied by a copper bar."""
    s = Shape()
    s.hull([(x * w, y, z * d) for y, w, d in ((-4, 3.9, 1.7), (0.7, 3.7, 1.5), (1.2, 3.3, 1.1)) for x in (-1, 1) for z in (-1, 1)], shade(STONE, 0.86))
    for x, h in ((-2.3, 5.6), (0, 7.4), (2.3, 5)):
        s.hull([(x + a, y, z) for a in (-0.95, 0.95) for y, z in ((0.8, -0.8), (0.8, 0.6), (h * 0.7, 0.7), (h * 0.7, 1.5))] + [(x + 0.7, h, 1.9)], tone(WALLS[2], 0.07))
        s.hull([(x + a, y, z) for a in (0.8, 1.06) for y, z in ((1.2, 0.2), (1.2, 0.9), (h * 0.7, 1.2), (h * 0.7, 1.75))] + [(x + 0.75, h + 0.3, 2.05)], PALE)
    s.beam((-3.6, 2.8, 1.25), (3.6, 2.8, 1.25), 0.45, COPPER, 6)
    return s


def parapet():
    """A breastwork beside the road, twelve studs of it: a player can fire over the low parts and hide behind the high ones."""
    s = Shape()
    s.hull([(x, y, z) for x in (-6, 6) for y, z in ((-7, -1.9), (-7, 1.9), (0.8, -1.5), (0.8, 1.5), (1.3, -1), (1.3, 1))], shade(STONE, 0.84))
    s.hull([(x, y, z) for x in (-5.8, 5.8) for y, z in ((1.2, -0.8), (1.2, 0.8), (3, -0.7), (3, 0.7))], shade(WALLS[2], 0.75))
    for f in (0, 180):
        one = Shape()
        clad(one, (-5.7, 1.4, 0.8), (5.7, 1.4, 0.8), (5.7, 2.9, 0.7), (-5.7, 2.9, 0.7), 1, 5, (WALLS[2], WALLS[0]), 0.3)
        s.add(one, yaw=f)
    for x in (-4.3, 0, 4.3):
        s.hull([(x + a * w, y, z) for a in (-1, 1) for y, z, w in ((2.8, -1, 1.25), (2.8, 1, 1.25), (5, 0.3, 1.1), (5, 1.3, 1.1), (6.1, 1.55, 0.9))], tone(shade(WALLS[2], 1.04), 0.07))
    for x in (-2.15, 2.15):
        slab(s, (x - 1, x + 1), (2.95, 3.3), (-1.05, 1.05), PALE)
    for x in (-5.9, 5.9):
        spar(s, [(-7, x, 0, 2.6, 4), (3.6, x, 0, 2.2, 3.2), (4.8, x, 0, 0.3, 0.6)], shade(STONE, 1.05))
    return s


# ---------------------------------------------------------------- where things may stand
class Plan:
    """Lots, roads and walls, to ask whether a spot is free. The rules are the brief's: a front stays open, and so do the roads."""

    def __init__(self):
        folder = ROOT / "assets/source/world/continent"
        table = json.loads((folder / "highwatch.json").read_text(encoding="utf-8"))
        self.lots, self.walls, self.gate, self.keep = table["lots"], table["walls"], table["gates"][0], table["landmark"][0]
        self.centre = np.array(table["centre"][0])
        roads = json.loads((folder / "places.json").read_text(encoding="utf-8"))["roads"].values()
        self.roads = [(np.array([[p[0] * 16, -p[1] * 16] for p in r["points"]], float), r["width"] / 2) for r in roads]
        self.roads = [(p, h) for p, h in self.roads if (np.hypot(*(p - self.centre).T) < 420).any()]
        towns = json.loads((folder / "towns.json").read_text(encoding="utf-8"))
        self.streets = [(np.array(q["points"], float).reshape(-1, 2), q["half"]) for town in towns if town["name"] == "Highwatch" for q in town["streets"]]
        for row in (*self.walls, self.gate):  # +Z away from the town, whichever way the row has it
            out = np.array(row["at"]) - self.centre
            a = math.radians(row["yaw"])
            row["out"] = row["yaw"] + (0 if out @ (math.sin(a), math.cos(a)) > 0 else 180)
        self.used = []

    def road(self, x, z):
        """Studs past the nearest road's edge; below zero on it."""
        best = 1e9
        for p, half in self.roads:
            a, d = p[:-1], np.diff(p, axis=0)
            t = np.clip(((np.array([x, z]) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
            best = min(best, float(np.hypot(*(a + d * t[:, None] - (x, z)).T).min()) - half)
        return best

    def free(self, x, z, r, road=1.0, square=36):
        """Whether a thing of radius r may stand here."""
        if any(np.hypot(*(p - (x, z)).T).min() < half + r + 1 for p, half in self.streets):  # the mouths of the side streets stay open too
            return False
        if paving(x, z) > -(4.6 if r < 3 else 3.6):  # the paving is as wide as it is laid, not as the road was drawn
            return False
        if self.road(x, z) < r + road or (r >= 3 and self.road(x, z) > BESIDE and paving(x, z) > -min(r, 14)) or math.hypot(*(self.centre - (x, z))) < square + r or any(math.hypot(x - a, z - b) < r + c + 2 for a, b, c in self.used):
            return False
        for row in (*self.lots, self.keep, self.gate, *self.walls):
            u, _, v = turn((x - row["at"][0], 0, z - row["at"][1]), -row["yaw"])
            front = 34 if row is self.keep else CLEAR.get(row["kind"], 14) if "kind" in row else 6
            dx, dz = max(abs(u) - row["wide"] / 2 - 4, 0), max(v - row["deep"] / 2 - front, -v - row["deep"] / 2 - 4, 0)
            if math.hypot(dx, dz) < r:
                return False
        return True

    def open_ground(self, r, near, far, roads=0):
        """The nearest place to the square with r studs free all round it: no paving, no house, no slope. roads: how many roads must pass close by."""
        paving(*self.centre)  # reads the survey the first time
        step, reach = 4.0, far + r + 8
        n = int(2 * reach / step)
        gx, gz = np.meshgrid(self.centre[0] - reach + np.arange(n) * step, self.centre[1] - reach + np.arange(n) * step)
        full = build_land._survey[0].paved(gx.ravel(), gz.ravel()).reshape(gx.shape) > 0
        for row in (*self.lots, self.keep, self.gate, *self.walls):
            a = math.radians(row["yaw"])
            u, v = (gx - row["at"][0]) * math.cos(a) - (gz - row["at"][1]) * math.sin(a), (gx - row["at"][0]) * math.sin(a) + (gz - row["at"][1]) * math.cos(a)
            full |= (np.abs(u) < row["wide"] / 2 + 1) & (np.abs(v) < row["deep"] / 2 + 1)
        taken, best = np.column_stack([gx[full], gz[full]]), None
        for x, z in zip(gx[~full], gz[~full]):
            d = math.hypot(x - self.centre[0], z - self.centre[1])
            if not near <= d <= far or any(math.hypot(x - a, z - b) < r + c + 2 for a, b, c in self.used):
                continue
            free = np.hypot(taken[:, 0] - x, taken[:, 1] - z).min() - step / 2
            if free < r or (best and d - 6 * min(free - r, 6) >= best[0]):
                continue
            if roads:
                beside = sum(np.hypot(*(p - (x, z)).T).min() - half < 45 for p, half in self.roads)
                if beside < roads:
                    continue
            h = [ground(x + math.sin(t) * q, z + math.cos(t) * q) for q in (0, r * 0.6, r) for t in np.arange(0, 6.28, 0.7)]
            if max(h) - min(h) < 2.5:
                best = d - 6 * min(free - r, 6), np.array((x, z)), max(h), min(h)
        return best

    def along(self, k, step, first=0.0):
        """Points every step studs down road k, nearest the centre first: point, unit direction away from the centre, distance run."""
        p, _ = self.roads[k]
        if np.hypot(*(p[0] - self.centre)) > np.hypot(*(p[-1] - self.centre)):
            p = p[::-1]
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])

        def at(s):
            return np.array([np.interp(s, run, p[:, 0]), np.interp(s, run, p[:, 1])])
        for s in np.arange(first, min(run[-1], 900), step):
            here = at(s)
            if np.hypot(*(here - self.centre)) > 372:
                return
            d = at(s + 6) - at(max(s - 6, 0))
            yield here, d / np.hypot(*d), s


def bearing(d):
    return math.degrees(math.atan2(d[0], d[1]))


# ---------------------------------------------------------------- the set
def main():
    kit, plan = Set("city_highwatch_works"), Plan()

    # ---- the wall
    kit.mesh("HW_WALL_PROW", wall(True))
    kit.mesh("HW_WALL_CHANNEL", wall(False))
    kit.mesh("HW_WALL_CHANNEL_GLOW", channel_light(), solid=False, anim="Pulse")
    kit.fit("HW_WALL_CHANNEL", "HW_WALL_CHANNEL_GLOW")
    kit.mesh("HW_TURRET", turret())
    kit.mesh("HW_STRIKE_GLOW", strike(), solid=False, anim="Flicker", effect="Lightning")

    def under(row, wide, deep):
        spots = [turn((u * wide / 2, 0, v * deep / 2), row["yaw"]) for u in np.linspace(-1, 1, 7) for v in np.linspace(-1, 1, 5)]
        return [ground(row["at"][0] + p[0], row["at"][1] + p[2]) for p in spots]
    levels = [under(w, 30, 22) for w in plan.walls]
    base = [max(v) + 0.2 for v in levels]
    joined = [math.dist(a["at"], b["at"]) < 40 for a, b in zip(plan.walls, plan.walls[1:])]
    for _ in base:  # a piece may not stand far below its neighbour, or the walk would break
        for k, j in enumerate(joined):
            if j:
                base[k], base[k + 1] = max(base[k], base[k + 1] - WALL_RISE), max(base[k + 1], base[k] - WALL_RISE)
    for k, row in enumerate(plan.walls):
        assert base[k] - WALL_FOOT < min(levels[k]) - 3, ("wall footing too short", k, base[k], min(levels[k]))
        kit.place("HW_WALL_CHANNEL" if k % 3 == 1 else "HW_WALL_PROW", *row["at"], row["out"], y=base[k])
    posts, last = [], -9
    for k in range(-1, len(plan.walls)):
        ends = k < 0 or k == len(plan.walls) - 1
        if not ends and not joined[k]:
            last = k  # the gate's own towers stand here
            continue
        if ends:
            row = plan.walls[max(k, 0)]
            near = np.array(plan.walls[1 if k < 0 else -2]["at"])
            at, y, yaw = np.array(row["at"]) + (np.array(row["at"]) - near) / 2, base[max(k, 0)], row["out"]
        else:
            jump = abs(base[k] - base[k + 1])
            if not (k - last >= 6 or (jump > 8 and k - last >= 3)) or len(plan.walls) - k < 4:
                continue
            a, b = plan.walls[k], plan.walls[k + 1]
            at, y, yaw = (np.array(a["at"]) + b["at"]) / 2, max(base[k], base[k + 1]), a["out"]
        last = k
        kit.place("HW_TURRET", *at, yaw, y=y)
        posts.append((at, y, yaw))

    # ---- the gate
    kit.mesh("HW_GATE_TOWER", gate_tower())
    kit.mesh("HW_GATE_SPAN", gate_span(), anim="Float")
    kit.mesh("HW_GATE_GLOW", gate_light(), solid=False, anim="Flicker", effect="Lightning", emit=(0, 60, 0))
    g, yaw = np.array(plan.gate["at"]), plan.gate["out"]
    level = max(under(plan.gate, 54, 26))
    towers = []
    for side in (-1, 1):
        p = turn((side * 33.4, 0, 0), yaw)
        at = g + (p[0], p[2])
        kit.place("HW_GATE_TOWER", *at, yaw + (180 if side > 0 else 0), y=level)
        towers.append((at, level))
    kit.place("HW_GATE_SPAN", *g, yaw, y=level + 26)
    kit.place("HW_GATE_GLOW", *g, yaw, y=level + 26)

    # ---- the Keep
    k = plan.keep
    at, turned, floor = np.array(k["at"]), k["yaw"], max(k["floor"], k["high"]) + 0.4
    size = min(k["wide"], k["deep"]) / 80

    def keep_ground(x, z):
        p = turn((x * size, 0, z * size), turned)
        return ground(at[0] + p[0], at[1] + p[2])
    low = min(keep_ground(x, z) for x in np.linspace(-44, 44, 12) for z in np.linspace(-44, 44, 12))
    drop = max(floor - min(keep_ground(x, LAND + d) for x in (-13, -6, 0, 6, 13) for d in range(1, 16, 3)), 0) / size
    count = max(1, math.ceil((drop - 0.2) / TREAD))
    foot = (floor - low) / size
    deep = (floor - min(keep_ground(x, z) for x in np.linspace(-20, 20, 9) for z in np.linspace(38, LAND + 6 + count * RUN, 9))) / size + 7
    print("KEEP floor", floor, "ground from", low, "steps", count, flush=True)
    blade = keep_blade(foot + 7)
    kit.mesh("HW_KEEP_BASE", keep_base(foot))
    kit.mesh("HW_KEEP_TERRACE", keep_terrace(deep, count))
    kit.mesh("HW_KEEP_SIDE", keep_side())
    kit.mesh("HW_KEEP_FRONT_LEFT", keep_front(-1))
    kit.mesh("HW_KEEP_FRONT_RIGHT", keep_front(1))
    kit.mesh("HW_KEEP_LINTEL", keep_lintel())
    kit.mesh("HW_KEEP_GALLERY", keep_gallery())
    kit.mesh("HW_KEEP_BALCONY", keep_balcony())
    kit.mesh("HW_KEEP_STAIR", keep_stair())
    kit.mesh("HW_KEEP_RAILS", keep_rails())
    kit.mesh("HW_KEEP_ROOF", keep_roof())
    kit.mesh("HW_KEEP_BLADE", blade)
    kit.mesh("HW_KEEP_TIER_LOW", tier(20, 17, 10, 27, 5), solid=False, anim="Float")
    kit.mesh("HW_KEEP_TIER_MID", tier(12.4, 11, 8, 20, 4), solid=False, anim="Spin")
    kit.mesh("HW_KEEP_TIER_TOP", tier_top(), solid=False, anim="Float")
    kit.mesh("HW_KEEP_CORE_GLOW", core(), solid=False, anim="Pulse", effect="Lightning", emit=(0, 64, 0))
    kit.mesh("HW_KEEP_ARCS_GLOW", keep_arcs(), solid=False, anim="Flicker", effect="Lightning", emit=(0, 126, 0))
    kit.mesh("HW_KEEP_WINDOW_GLOW", keep_windows(), solid=False)
    kit.mesh("HW_KEEP_RING", coil_ring(14.5, 1.1), solid=False, anim="Spin")
    kit.mesh("HW_KEEP_DOOR", door())
    kit.mesh("HW_KEEP_WAR_TABLE", war_table())
    kit.mesh("HW_KEEP_WAR_GLOW", war_light(), solid=False, anim="Pulse")
    kit.mesh("HW_KEEP_FITTINGS", keep_fittings())
    kit.mesh("HW_LAMP_GLOW", drop_shape(), solid=False, effect="Lamp")
    kit.mesh("HW_BANNER", banner(), solid=False, anim="Sway")

    def put(mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        p = turn((x * size, 0, z * size), turned)
        kit.place(mesh, at[0] + p[0], at[1] + p[2], turned + yaw, y=floor + y * size, scale=scale * size)
    for mesh in ("BASE", "TERRACE", "FRONT_LEFT", "FRONT_RIGHT", "LINTEL", "GALLERY", "BALCONY", "STAIR", "RAILS", "ROOF", "CORE_GLOW", "ARCS_GLOW", "WINDOW_GLOW", "WAR_TABLE", "WAR_GLOW", "FITTINGS"):
        put(f"HW_KEEP_{mesh}")
    for a in (90, 180, 270):
        put("HW_KEEP_SIDE", yaw=a)
    for a in (45, 135, 225, 315):
        put("HW_KEEP_BLADE", yaw=a)
    put("HW_KEEP_TIER_LOW", y=95, yaw=45)
    put("HW_KEEP_TIER_MID", y=138)
    put("HW_KEEP_TIER_TOP", y=170.6, yaw=45)
    put("HW_KEEP_RING", y=60, scale=0.92)
    put("HW_KEEP_RING", y=77, yaw=20, scale=0.7)
    put("HW_KEEP_DOOR", -7.9, 0, IN - 1.4, 100)
    put("HW_KEEP_DOOR", 7.9, 0, IN - 1.4, 80)
    for x, y, z in HALL_LAMPS:
        put("HW_LAMP_GLOW", x, y, z)
    for x in (-15.4, 15.4):  # long cloths beside the door, and behind the captain's seat
        put("HW_BANNER", x, 35, 37.8, scale=1.0)
    for x in (-9.4, 9.4):
        put("HW_BANNER", x, 30, -30, scale=1.25)

    # ---- the two places where the storm shows
    kit.mesh("HW_CATCHER_BASE", catcher_base(), smooth=33)
    kit.mesh("HW_CATCHER_BLADE", catcher_blade())
    kit.mesh("HW_CATCHER_COLUMN", catcher_column(), smooth=33)
    kit.mesh("HW_CATCHER_JAR", catcher_jar(), smooth=33)
    kit.mesh("HW_CATCHER_GLOW", catcher_light(), solid=False, anim="Flicker", effect="Lightning", emit=(0, CROWN + 24, 0))
    kit.mesh("HW_JAR_GLOW", jar_light(), solid=False, anim="Pulse")
    kit.fit("HW_CATCHER_JAR", "HW_JAR_GLOW")
    _, catcher, top, _ = plan.open_ground(15.5, 45, 90)
    plan.used.append((*catcher, 17))
    face = bearing(plan.centre - catcher)
    top += 0.1
    kit.place("HW_CATCHER_BASE", *catcher, face, y=top)
    kit.place("HW_CATCHER_COLUMN", *catcher, face, y=top)
    kit.place("HW_CATCHER_GLOW", *catcher, face, y=top)
    for a in range(3):
        kit.place("HW_CATCHER_BLADE", *catcher, face + 60 + 120 * a, y=top)
        for b in (-24, 24):
            p = turn((0, 0, JAR_RING), face + 120 * a + b)
            kit.place("HW_CATCHER_JAR", catcher[0] + p[0], catcher[1] + p[2], face + 120 * a + b, y=top + 2.2)
    print("CATCHER", catcher.round(1), "facing", round(face), "ground", round(top, 1), flush=True)
    _, stood, top, low = plan.open_ground(21, 110, 260, roads=2)
    plan.used.append((*stood, 23))
    way = (plan.centre - stood) / math.dist(plan.centre, stood)
    plan.used += [(*(stood + way * d), 11) for d in (36, 52, 68, 84)]  # nothing stands between it and the square
    kit.mesh("HW_STRUCK_GLASS", struck_glass(), smooth=None)
    kit.mesh("HW_STRUCK_GROUND", struck_ground(top - low + 5))
    kit.mesh("HW_STRUCK_CHAINS", struck_chains(), solid=False)
    kit.mesh("HW_STRUCK_GLOW", struck_light(), solid=False, anim="Pulse", effect="Lightning", emit=(0, 30, 0))
    turn_ = bearing(plan.centre - stood)
    for part in ("GLASS", "GROUND", "CHAINS", "GLOW"):
        kit.place(f"HW_STRUCK_{part}", *stood, turn_, y=top)
    print("STANDING STRIKE", stood.round(1), "ground", round(top, 1), round(low, 1), flush=True)

    # ---- pylons down the roads, and everything they carry
    kit.mesh("HW_PYLON", pylon())
    kit.mesh("HW_PYLON_GLOW", pylon_light(), solid=False, anim="Flicker")
    strings = []
    for road in range(len(plan.roads)):
        half, line, side = plan.roads[road][1], [], None
        for here, d, s in plan.along(road, 6, 44):
            if line and math.dist(here, line[-1][3]) < 64:
                continue
            for way in ((side, -side) if side else (1, -1)):
                p = here + np.array([d[1], -d[0]]) * way * (half + 7.4)
                if plan.free(*p, 5.4) and (not line or math.dist(p, line[-1][0]) < 170):
                    side = way
                    plan.used.append((*p, 5.4))
                    line.append((p, bearing(d), ground(*p), here))
                    kit.place("HW_PYLON", *p, bearing(d))
                    break
        strings.append(line)
    streets, over = Shape(), Shape()

    def arms(post):
        p, yaw, y, _ = post
        return [np.array([p[0], y + HUNG, p[1]]) + turn((w * ARM, 0, 0), yaw) for w in (-1, 1)]

    def link(a, b, shape=streets, slack=0.05):
        """Two wires between two pairs of points, never crossed."""
        if np.linalg.norm(a[0] - b[0]) + np.linalg.norm(a[1] - b[1]) > np.linalg.norm(a[0] - b[1]) + np.linalg.norm(a[1] - b[0]):
            b = b[::-1]
        for p, q in zip(a, b):
            cable(shape, p, q, np.linalg.norm(q - p) * slack)
    for line in strings:
        for a, b in zip(line, line[1:]):
            link(arms(a), arms(b))
    heads = [line[0] for line in strings if line]
    for a, b in zip(heads, heads[1:]):  # over the square, high enough for anything
        link(arms(a), arms(b), slack=0.03)
    every = [q for line in strings for q in line]
    tines_at = [np.array([at[0], floor, at[1]]) + turn((0, 47.4, 57.5), turned + a) * size for a in (-45, 45, 135, 225)]
    near = min(((np.linalg.norm(arms(q)[0] - t), i, j) for i, q in enumerate(every) for j, t in enumerate(tines_at)))
    link(arms(every[near[1]]), [tines_at[near[2]] + turn((w, 0, 0), turned) for w in (-2, 2)])
    # The Catcher feeds the line nearest to it, and the lights of the forks play only there and where the Keep is fed.
    level_ = ground(*catcher) + CROWN - 5
    fed = min(every, key=lambda q: math.dist(q[0], catcher))
    link(arms(fed), [np.array([catcher[0], level_, catcher[1]]) + turn((w, 0, 0), face) for w in (-4.4, 4.4)], slack=0.06)
    for q in {id(q): q for q in (fed, every[near[1]])}.values():
        kit.place("HW_PYLON_GLOW", *q[0], q[1], y=q[2])
    if every:
        q = min(every, key=lambda q: math.dist(q[0], g))
        link(arms(q), [np.array([p[0], y + 79, p[1]]) for p, y in towers])
    # Along the wall, turret to turret, and to the gate.
    crest = [(np.array([p[0], y + 66, p[1]]) + turn((0, 0, -1), yaw_), 0) for p, y, yaw_ in posts] + [(np.array([p[0], y + 88, p[1]]), 1) for p, y in towers]
    crest.sort(key=lambda c: math.atan2(c[0][2] - plan.centre[1], c[0][0] - plan.centre[0]) % (2 * math.pi))
    for (a, i), (b, j) in zip(crest, crest[1:]):
        if not (i and j):
            cable(over, a, b, np.linalg.norm(b - a) * 0.045, 0.7)
    for name, shape in (("HW_CABLES_STREET", streets), ("HW_CABLES_WALL", over)):
        v = np.array(shape.verts)
        m = (v.min(0) + v.max(0)) / 2
        shape.verts = [tuple(p - m) for p in v]
        kit.mesh(name, shape, solid=False)
        kit.place(name, m[0], m[2], y=m[1])
    apart = sorted(posts, key=lambda p: -p[1])
    for p, y, yaw_ in [posts[0], posts[-1], *[q for q in apart if q is not posts[0] and q is not posts[-1]][:3:2]]:
        q = turn((0, 0, -1), yaw_)
        kit.place("HW_STRIKE_GLOW", p[0] + q[0], p[1] + q[2], yaw_, y=y + 66)

    # ---- the square
    c = plan.centre
    level = ground(*c)
    kit.mesh("HW_SQUARE", local(square(c, math.radians(bearing(at - c))), c, level), solid=False)
    kit.place("HW_SQUARE", *c, y=level)
    kit.mesh("HW_STANDARD", standard())
    made = 0
    for a in np.arange(0, 360, 6):
        for r in (40, 44, 48):
            p = c + r * np.array([math.sin(math.radians(a)), math.cos(math.radians(a))])
            if made < 6 and plan.free(*p, 3.6, 0.5) and not any(math.dist(p, u[:2]) < 16 for u in plan.used):
                plan.used.append((*p, 2.8))
                kit.place("HW_STANDARD", *p, a + 180)
                made += 1
                break

    # ---- watch platforms: by the gate, by the Keep, and where the east road comes in
    kit.mesh("HW_WATCH", watch())
    kit.fit("HW_WATCH", "HW_LAMP_GLOW", tuple(np.array([math.sin(math.radians(390)) * 5, WATCH_STEPS * TREAD + 8.2, math.cos(math.radians(390)) * 5])))
    inward = c - g
    inward = inward / np.hypot(*inward)
    seen = []
    for want in (g + inward * 60, at + (at - c) / np.hypot(*(at - c)) * 40 + (60, 0), c + (170, 60)):
        best = None
        for uneven, r in ((u, r) for u in (2.4, 4) for r in np.arange(0, 130, 8)):
            for a in np.arange(0, 6.28, 0.35):
                p = want + r * np.array([math.cos(a), math.sin(a)])
                if best is None and plan.free(*p, 14.5, 2, 44) and not any(math.dist(p, q) < 120 for q in seen):
                    h = [ground(p[0] + math.sin(t) * q, p[1] + math.cos(t) * q) for q in (0, 6, 11) for t in np.arange(0, 6.28, 0.7)]
                    if max(h) - min(h) < uneven:
                        best = p, max(h)
        if best:
            p, y = best
            seen.append(p)
            plan.used.append((*p, 14.5))
            # The first step looks to the nearest road, where people come from.
            ring = np.arange(0, 360, 15)
            yaw_ = min(ring, key=lambda a: plan.road(p[0] + math.sin(math.radians(a)) * 20, p[1] + math.cos(math.radians(a)) * 20))
            foot = math.radians(yaw_ - 14)
            kit.place("HW_WATCH", *p, yaw_ - 10, y=min(y - 0.15, ground(p[0] + math.sin(foot) * 7.5, p[1] + math.cos(foot) * 7.5) + 0.05))  # an easy first step
    print("WATCH", [tuple(np.round(p, 1)) for p in seen], flush=True)

    # ---- along the roads
    kit.mesh("HW_LAMP", lamp())
    kit.fit("HW_LAMP", "HW_LAMP_GLOW", (0, 11.9, 3.7))
    kit.mesh("HW_BENCH", bench())
    kit.mesh("HW_BANNER_POST", banner_post())
    kit.fit("HW_BANNER_POST", "HW_BANNER", (0, 22, 1.2))
    for road in range(len(plan.roads)):
        half, n = plan.roads[road][1], 0
        for here, d, s in plan.along(road, 5, 38):
            for way in (1, -1):
                out = np.array([d[1], -d[0]]) * way
                p, yaw_ = here + out * (half + 5.3), bearing(-out)
                if any(math.dist(p, q[:2]) < 26 for q in plan.used if q[2] < 2.2) or not plan.free(*p, 1.6, 0.6):
                    continue
                kind = ("HW_LAMP", "HW_LAMP", "HW_BANNER_POST")[n % 3]
                n += 1
                plan.used.append((*p, 1.6))
                kit.place(kind, *p, yaw_)
                b = p + d * 7.6 + out * 1.2
                if n % 2 == 0 and plan.free(*b, 3.6, 0.4) and np.hypot(*(b - c)) < 300:
                    plan.used.append((*b, 3.6))
                    kit.place("HW_BENCH", *b, yaw_)
    # ---- cover along the roads: storm blades set in the earth
    kit.mesh("HW_BARRIER", barrier())
    count, stood_ = 0, []
    for road in range(len(plan.roads)):
        half = plan.roads[road][1]
        for here, d, s in plan.along(road, 6, 70):
            for way in (1, -1):
                out = np.array([d[1], -d[0]]) * way
                p = here + out * (half + 7)
                if count < 12 and plan.free(*p, 4, 1.5) and all(math.dist(p, q) > 55 for q in stood_):
                    plan.used.append((*p, 4))
                    stood_.append(p)
                    kit.place("HW_BARRIER", *p, bearing(d) + 14 * way)
                    count += 1
    kit.mesh("HW_PARAPET", parapet())
    count = 0
    for road in range(len(plan.roads)):  # breastworks where the roads run between open ground, with ways through
        half = plan.roads[road][1]
        for here, d, s in plan.along(road, 4, 100):
            for way in (1, -1):
                out = np.array([d[1], -d[0]]) * way
                p = here + out * (half + 4.6)
                ends = [p + d * e for e in (-6, 0, 6)]
                if count >= 34 or not all(plan.free(*q, 2.4, 1.2) for q in ends) or max(ground(*q) for q in ends) - min(ground(*q) for q in ends) > 2.2:
                    continue
                plan.used += [(*(p + d * e), 4.5) for e in (-8, 0, 8)]
                kit.place("HW_PARAPET", *p, bearing(out), y=np.mean([ground(*q) for q in ends]) + 0.2)
                count += 1
    print("PARAPETS", count, flush=True)
    kit.free(*[m for m in kit.meshes if m not in ("HW_BARRIER", "HW_LAMP", "HW_BENCH", "HW_BANNER_POST", "HW_STANDARD", "HW_PYLON")])

    # ---- pictures
    def keep_at(x, y, z):
        p = turn((x * size, 0, z * size), turned)
        return at[0] + p[0], floor + y * size, at[1] + p[2]

    def by_gate(x, y, z):
        p = turn((x, 0, z), yaw)
        return g[0] + p[0], ground(g[0] + p[0], g[1] + p[2]) + y, g[1] + p[2]
    kit.view("keep", keep_at(58, 14, 150), keep_at(0, 84, 0))
    kit.view("door", keep_at(-9, 4.6, 84), keep_at(1, 24, 30))
    kit.view("hall", keep_at(3, 6, 27), keep_at(0, 13, -20))
    kit.view("hall_back", keep_at(9, 9, -27), keep_at(-6, 14, 16))
    kit.view("balcony", keep_at(3, GALLERY + 6, 30), keep_at(-4, GALLERY + 2, 60))
    kit.view("gate_out", by_gate(-16, 6, 92), by_gate(2, 44, 0))
    kit.view("gate_in", by_gate(-10, 6, -84), by_gate(2, 40, 0))
    w = plan.walls[len(plan.walls) * 3 // 4]
    p = turn((-30, 0, 62), w["out"])
    kit.view("wall", (w["at"][0] + p[0], ground(w["at"][0] + p[0], w["at"][1] + p[2]) + 12, w["at"][1] + p[2]), (w["at"][0], w["high"] + 26, w["at"][1]))
    away = (c - at) / np.hypot(*(c - at))
    kit.view("square", (c[0] + away[0] * 52, level + 10, c[1] + away[1] * 52), (at[0], level + 60, at[1]))
    kit.view("crown", keep_at(-86, 60, 92), keep_at(0, 84, 0))
    kit.view("above", (c[0] - 330, level + 250, c[1] - 560), (c[0] - 10, level, c[1] + 60))
    c_ = catcher + (c - catcher) * 1.1
    kit.view("catcher", (c_[0], level + 6, c_[1]), (catcher[0], level + 40, catcher[1]))
    kit.view("struck", (stood[0] - 30, top + 6, stood[1] - 38), (stood[0], top + 26, stood[1]))
    if seen:
        kit.view("watch", (seen[0][0] + 26, ground(*seen[0]) + 13, seen[0][1] + 26), (seen[0][0], ground(*seen[0]) + 11, seen[0][1]))
    line = max(strings, key=len)
    p, d = line[-1][3], line[0][3] - line[-1][3]
    kit.view("street", (p[0], ground(*p) + 6, p[1]), (line[0][3][0], ground(*line[0][3]) + 18, line[0][3][1]))
    kit.finish()


if __name__ == "__main__":
    main()
