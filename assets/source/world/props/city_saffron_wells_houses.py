"""Where Saffron Wells lives and trades: every lot of the desert city that is not its walls, landmark or streets.

Two worlds on one hill. Inside the wall, sun-baked mud brick: battered walls, deep dark openings, rows of beam ends, roofs people live on.
Over some houses the hot air holds a second one, upside down and clear as glass, that never goes away. Outside the wall, a caravan camp of
wide tents, each in one plain dyed cloth. Bronze mirrors on the roofs follow the sun and gather it on a lamp. Only the inn and the
shrines have gilded domes, and the gilding is wearing off.

Shops, guard houses, the inn, the shrines and some homes share one shell of separate walls, so a player can walk in; a different top makes
each its own building. The other homes are closed. Shell and tops are drawn for a lot 28 wide and scaled to it. Local Y = 0 is the floor,
+Z the street. Where things stand comes from continent/saffron_wells.json alone.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from city_wayhaven_homes import blade
from city_wayhaven_trades import disc, plate
from sculpt_tools import ball, curve, mix
from sculpt_tools import tube as bar
from town_wayhaven import lathe, shade

P = TOWNS["saffron_wells"]
FOOT, STONE, WOOD, LIGHT = (P[k] for k in ("FOOT", "STONE", "WOOD", "LIGHT"))
SAND, ROSE, HONEY, CLAY = (mix(c, STONE, q) for c, q in zip(P["WALLS"], (0.42, 0.34, 0.5, 0.2)))  # mud brick, in the town's four earths
PALE = mix(P["PALE"], STONE, 0.6)  # carved stone: lintels, sills, copings
METAL, GILD = mix(P["METAL"], FOOT, 0.56), mix(P["METAL"], STONE, 0.3)  # old bronze; gilding, for the greatest domes only
DEEP = mix(P["DEEP"], WOOD, 0.55)
PLINTH = mix(CLAY, FOOT, 0.55)  # the foot of a wall, dark with damp
SHADOW = mix(WOOD, 0x000000, 0.66)  # what an opening shows
TEAL, SAFFRON, CRIMSON, BLUE = (mix(c, d, q) for c, d, q in zip(P["ROOFS"], (FOOT, STONE, WOOD, FOOT), (0.38, 0.42, 0.25, 0.42)))  # plain dyes, faded by the sun
RED, ORANGE = mix(P["ACCENT"][0], WOOD, 0.45), mix(P["ACCENT"][1], WOOD, 0.5)
IRON, STEEL, TIMBER = mix(FOOT, 0x5C5448, 0.55), mix(P["PALE"], 0x8A9096, 0.5), mix(WOOD, STONE, 0.4)
HAY, LEAF, JAR = mix(SAFFRON, SAND, 0.4), 0x5F6E45, mix(CLAY, RED, 0.3)
WALL = 16.0  # floor to ceiling in the shell
FRONT = 6.4  # the shell's front line; the terrace runs on to EDGE, where the steps begin
EDGE, EDGE_WIDE = 10.8, 12.5
OLD_QUARTER = 215  # studs from the middle: city inside it, camp outside
RISE, RUN, FLIGHTS = 1.2, 1.5, (10, 15)
rng = np.random.default_rng(53)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- small builders. All leave out what nobody sees: 69 lots share one budget
def quilt(s, a, b, ys, size, color, spread=0.06, lean=0.0):
    """One wall face of blocks in many tones, all in one plane. a and b are its ends (x, z), left to right seen from outside. lean draws it
    in as it rises."""
    a, b = np.array(a, float), np.array(b, float)
    long = float(np.hypot(*(b - a)))
    d = (b - a) / long
    n, cols = np.array((-d[1], d[0])), max(1, round(long / size))
    u = np.linspace(0, 1, cols + 1)
    u[1:-1] += rng.uniform(-0.17, 0.17, cols - 1) / cols
    pts = []
    for y in ys:
        t = (y - ys[0]) * lean
        pts += [(q[0], y, q[1]) for q in (a + d * (t + k * (long - 2 * t)) - n * t for k in u)]
    w, faces, tones = cols + 1, [], []
    for r in range(len(ys) - 1):
        for c in range(cols):
            i = r * w + c
            faces.append((i, i + 1, i + w + 1, i + w))
            tones.append(tone(color[(r + c) % len(color)] if isinstance(color, tuple) else color, spread))
    return s.poly(pts, faces, tones)


def round_rect(x, z, q=0.0, c=1.0):
    """The corners of a rectangle grown by q, each one worn off. In order from the front left, as seen from above."""
    c = min(c, 0.2 * (x[1] - x[0]), 0.2 * (z[1] - z[0]))
    a, b, e, f = x[0] - q, x[1] + q, z[0] - q, z[1] + q
    return [(a + c, f), (b - c, f), (b, f - c), (b, e + c), (b - c, e), (a + c, e), (a, e + c), (a, f - c)]


def cube(s, x, y, z, color, rows=2, size=6.0, lean=0.015, top=None, spread=0.06, under=False):
    """A block of adobe that narrows a little as it rises, its corners rounded by wind. under: it can be seen from below."""
    ys = np.linspace(*y, rows + 1)
    if rows > 1:
        ys[1:-1] += rng.uniform(-0.1, 0.1, rows - 1) * (y[1] - y[0]) / rows
    line = round_rect(x, z)
    base = color[0] if isinstance(color, tuple) else color
    for k in range(0, 8, 2):
        quilt(s, line[k], line[k + 1], ys, size, color, spread, lean)
        pts = [(p, h, q) for h in ys for p, q in (round_rect(x, z, -(h - y[0]) * lean)[k + 1], round_rect(x, z, -(h - y[0]) * lean)[(k + 2) % 8])]
        s.poly(pts, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(rows)], [tone(shade(base, 1.03), spread) for _ in range(rows)])
    up = round_rect(x, z, -(y[1] - y[0]) * lean)
    s.poly([(a, y[1], b) for a, b in up], [tuple(range(8))], shade(base, 1.06) if top is None else top)
    return s.poly([(a, y[0], b) for a, b in line], [tuple(range(7, -1, -1))], shade(base, 0.7)) if under else s


def collar(s, x, z, line, colors):
    """A moulding right round a building, corners worn like its walls: line is its section as (outwards, y), read upwards along the outside."""
    pts, faces, tones = [], [], []
    for q, y in line:
        pts += [(a, y, b) for a, b in round_rect(x, z, q)]
    for k in range(len(line) - 1):
        for i in range(8):
            j = (i + 1) % 8
            faces.append((8 * k + i, 8 * k + j, 8 * k + j + 8, 8 * k + i + 8))
            tones.append(colors[k % len(colors)] if isinstance(colors, tuple) else colors)
    return s.poly(pts, faces, tones)


def parapet(s, x, y, z, high=1.7, color=SAND, band=None):
    """The lip of a flat roof, over a course that keeps the rain off the wall."""
    return collar(s, x, z, [(0.02, y - 1.3), (0.45, y - 0.3), (0.75, y - 0.1), (0.75, y + high), (-0.35, y + high), (-0.35, y + 0.08)],
                  (shade(color, 0.8) if band is None else band, shade(color, 0.92), color, shade(color, 1.06), shade(color, 0.8)))


def brick(s, x, y, z, color, c=0.0):
    """A block that stands on something, so it has no underside. c narrows its top."""
    pts = [(x[0], y[0], z[1]), (x[1], y[0], z[1]), (x[1], y[0], z[0]), (x[0], y[0], z[0]), (x[0] + c, y[1], z[1] - c), (x[1] - c, y[1], z[1] - c), (x[1] - c, y[1], z[0] + c), (x[0] + c, y[1], z[0] + c)]
    return s.poly(pts, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], [color, shade(color, 0.95), shade(color, 0.9), shade(color, 0.95), shade(color, 1.07)])


def proud(s, x, y, z, color, e=0.12):
    """A block standing out of a wall that faces +Z: z is (wall, face)."""
    pts = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0]), (x[0] + e, y[0] + e, z[1]), (x[1] - e, y[0] + e, z[1]), (x[1] - e, y[1] - e, z[1]), (x[0] + e, y[1] - e, z[1])]
    return s.poly(pts, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [color, shade(color, 0.86), shade(color, 0.95), shade(color, 1.08), shade(color, 0.95)])


def merlon(s, x, z, y, w=1.7, high=2.4, color=HONEY):
    """The stepped tooth of a desert wall."""
    brick(s, (x - w, x + w), (y, y + high * 0.5), (z - w * 0.5, z + w * 0.5), color)
    return brick(s, (x - w * 0.5, x + w * 0.5), (y + high * 0.5, y + high), (z - w * 0.38, z + w * 0.38), shade(color, 1.03), 0.1)


def corners(s, x, y, z, w=1.7, high=2.4, color=HONEY, behind=True):
    for a in (x[0] + w - 0.6, x[1] - w + 0.6):
        for b in (z[0] + 0.3, z[1] - 0.3)[0 if behind else 1:]:
            merlon(s, a, b, y, w, high, color)
    return s


ROUND = ((1.03, 0.0), (1.03, 0.07), (0.99, 0.1), (0.97, 0.27), (0.91, 0.45), (0.8, 0.62), (0.63, 0.78), (0.4, 0.91), (0.17, 0.98), (0.06, 1.0))


def dome(s, at, r, high, color, sides=20, gild=False):
    """A mud dome, heavy and a little uneven, with a short bronze spike. gild: covered in gold leaf, of which the wind has taken some."""
    line = ROUND if sides > 14 else ROUND[1::2]
    rows = [(r * a, high * b) for a, b in line] + [(r * 0.05, high * 1.08), (r * 0.09, high * 1.12), (r * 0.01, high * 1.26)]
    last = len(rows) - 5

    def tint(i, k):
        if i > last:
            return METAL
        if gild and i > 1:
            return tone(CLAY, 0.08) if rng.random() < 0.1 + 0.24 * (1 - i / last) else tone(GILD, 0.07)
        return tone(shade(color, 1.06 - 0.16 * i / last), 0.045)
    return lathe(s, at, rows, tint, sides)


def star_line(r, inner=0.74):
    return [(math.sin(math.pi * k / 8) * r * (inner if k % 2 else 1), math.cos(math.pi * k / 8) * r * (inner if k % 2 else 1)) for k in range(16)]


def star_window(r):
    """The city's own window: an eight-pointed star cut through a slab of stone, dark inside."""
    s, out, line = Shape(), star_line(r * 1.3), star_line(r)
    pts = [(x, y, -0.1) for x, y in out] + [(x, y, 0.45) for x, y in line] + [(0, 0, 0.08)]
    faces, tones = [], []
    for k in range(16):
        j = (k + 1) % 16
        faces += [(j, k, 16 + k, 16 + j), (16 + j, 16 + k, 32)]
        tones += [shade(PALE, 1.0 - 0.14 * abs(math.cos(math.pi * k / 16))), SHADOW]
    return s.poly(pts, faces, tones)


def slot(r):
    """A deep narrow window under a stone lintel, for sides and backs."""
    s, w, h = Shape(), r * 0.62, r * 1.25
    s.poly([(x, y, 0.08) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))], [(0, 1, 2, 3)], SHADOW)
    proud(s, (-w * 1.7, w * 1.7), (h, h + 0.75), (0, 0.62), PALE, 0.08)
    proud(s, (-w * 1.45, w * 1.45), (-h - 0.4, -h), (0, 0.5), PALE, 0.08)
    for x in (-w * 0.36, w * 0.36):
        proud(s, (x - 0.09, x + 0.09), (-h, h), (0.08, 0.3), WOOD, 0.02)
    return s


def arch_line(w, h):
    """A desert arch: straight, then swelling, then drawn to a point."""
    half = [(0.5, 0), (0.525, 0.62), (0.47, 0.79), (0.28, 0.915), (0, 1)]
    return [(-w * x, h * y) for x, y in half] + [(w * x, h * y) for x, y in half[-2::-1]]


def arch(w, h, fill=None, frame=PALE, other=None, thick=0.7, out=0.7):
    """A pointed frame of cut stones standing out of a wall and falling back to what fills it."""
    s, line = Shape(), arch_line(w, h)
    edge = [(x * (1 + 2 * thick / w), y if y == 0 else y * (1 + thick * 1.1 / h)) for x, y in line]
    pts = [(x, y, 0.1) for x, y in line] + [(x, y, out) for x, y in edge] + [(x, y, -0.1) for x, y in edge]
    n = len(line)
    faces = [(q * n + n + k + 1, q * n + n + k, q * n + k, q * n + k + 1) for k in range(n - 1) for q in range(2)]
    s.poly(pts, faces, [shade(c, q) for k in range(n - 1) for c in (shade((other or frame), 1.06) if k in (3, 4) else tone(frame, 0.04),) for q in (1, 0.88)])
    if fill:
        two = fill if isinstance(fill, tuple) else (fill, shade(fill, 0.93))
        s.poly([(x, y, 0.1) for x, y in line] + [(0, h * 0.52, 0.1)], [(k + 1, k, n) for k in range(n - 1)] + [(0, n - 1, n)], [two[k % 2] for k in range(n)])
    return s


def niche(s, x, y, w, h, z, color, rim, out=0.1):
    """A blind arch drawn on a wall that faces +Z, for places seen from afar or by the dozen."""
    for q, c, d in ((1.35, rim, out), (1, color, 2 * out)):
        s.poly([(x + a * q, y + b * (q * 0.3 + 0.7), z + d) for a, b in arch_line(w, h)], [tuple(range(8, -1, -1))], c)
    return s


def lattice(s, x, y, z, nx, ny, colors=(SHADOW, TIMBER)):
    """A screen of diamonds before light, facing +Z."""
    s.poly([(x[0], y[0], z), (x[1], y[0], z), (x[1], y[1], z), (x[0], y[1], z)], [(0, 1, 2, 3)], colors[0])
    w, h = (x[1] - x[0]) / nx, (y[1] - y[0]) / ny
    for i in range(nx):
        for j in range(ny):
            a, b = x[0] + (i + 0.5) * w, y[0] + (j + 0.5) * h
            s.poly([(a - w * 0.43, b, z + 0.1), (a, b - h * 0.43, z + 0.1), (a + w * 0.43, b, z + 0.1), (a, b + h * 0.43, z + 0.1)], [(0, 1, 2, 3)], colors[1])
    return s


def bay(w=6.0, h=5.6, out=2.4):
    """A box of wooden lattice carried on beams, from which a street can be watched unseen; y = 0 is its sill."""
    s = Shape()
    for x in np.linspace(-w * 0.4, w * 0.4, 4):
        s.hull([(x + a, y, z) for a in (-0.22, 0.22) for y, z in ((0, 0), (0, out + 0.3), (-0.55, out), (-1.5, 0))], WOOD)
    brick(s, (-w / 2, w / 2), (0, 0.5), (0, out), TIMBER)
    brick(s, (-w / 2 + 0.2, w / 2 - 0.2), (0.5, h), (0, out - 0.2), SHADOW)
    lattice(s, (-w / 2 + 0.4, w / 2 - 0.4), (0.9, h - 0.4), out - 0.08, 5, 4)
    for x in (-w / 2, w / 2 - 0.45):
        brick(s, (x, x + 0.45), (0.5, h), (out - 0.45, out + 0.08), WOOD)
    s.hull([(x * w, y, z) for x, y, z in ((-0.57, h, 0), (0.57, h, 0), (-0.57, h, out + 0.8), (0.57, h, out + 0.8), (-0.57, h + 0.3, out + 0.8), (0.57, h + 0.3, out + 0.8), (-0.57, h + 1.3, 0), (0.57, h + 1.3, 0))], TIMBER)
    return s


def planks(s, w, h, z, color, pointed=True):
    """A door of heavy planks under iron straps and rivets, facing +Z at z."""
    n = 5
    for k in range(n):
        a, b = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        top = lambda x: h * (1 - 0.32 * (2 * abs(x) / w) ** 1.6) if pointed else h  # noqa: E731
        s.poly([(a + 0.04, 0.05, z), (b - 0.04, 0.05, z), (b - 0.04, top(b), z), (a + 0.04, top(a), z)], [(0, 1, 2, 3)], tone(color, 0.1))
    for y in (h * 0.14, h * 0.56):
        proud(s, (-w / 2 + 0.1, w / 2 - 0.1), (y, y + 0.55), (z, z + 0.16), IRON, 0.04)
        for x in np.linspace(-w * 0.42, w * 0.42, 6):
            s.poly([(x - 0.17, y + 0.27, z + 0.16), (x, y + 0.1, z + 0.16), (x + 0.17, y + 0.27, z + 0.16), (x, y + 0.44, z + 0.16), (x, y + 0.27, z + 0.36)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], METAL)
    return s


def ring(s, x, y, z, r=0.55):
    """A bronze pull on its plate."""
    s.poly([(x + a, y + b, z + 0.05) for a, b in disc(r * 0.6, sides=8)], [tuple(range(7, -1, -1))], METAL)
    return s.add(bar([(x + math.sin(t) * r, y - r * 0.7 + math.cos(t) * r, z + 0.12) for t in np.linspace(0, 2 * math.pi, 9)], 0.1, METAL, 4))


def door(w=8.6, h=13.4, leaf=WOOD):
    """A closed door, set deep in a gate of mud brick as thick as a man is tall."""
    s, half, up = Shape(), w / 2 + 2.0, h + 2.4
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y, z in ((w / 2 - 0.1, 0, 0), (w / 2 - 0.1, 0, 2.3), (half + 0.5, 0, 0), (half + 0.5, 0, 2.3), (w / 2 - 0.1, up, 0), (w / 2 - 0.1, up, 1.5), (half, up, 0), (half, up, 1.5))], tone(HONEY, 0.03))
    proud(s, (-half, half), (up - 0.05, up + 0.9), (0, 1.75), PALE)
    proud(s, (-half + 0.5, half - 0.5), (h + 0.2, h + 1.5), (0, 1.9), WOOD, 0.06)  # one beam carries it all
    proud(s, (-w / 2 - 0.1, w / 2 + 0.1), (h + 1.45, up), (0, 1.3), shade(HONEY, 0.9))
    s.poly([(x, y, 0.1) for x, y in ((-w / 2, 0), (w / 2, 0), (w / 2, h + 0.3), (-w / 2, h + 0.3))], [(0, 1, 2, 3)], SHADOW)
    planks(s, w - 0.5, h - 0.4, 0.3, leaf)
    for x in (-0.9, 0.9):
        ring(s, x, h * 0.42, 0.5)
    return s


def pegs(s, xs, y, z, out=1.5, color=WOOD):
    """Roof beams that come through the wall, each cut where the tree ended."""
    for x in xs:
        h, q = y + rng.uniform(-0.12, 0.12), rng.uniform(0.75, 1.15)
        proud(s, (x - 0.32, x + 0.32), (h - 0.32, h + 0.32), (z, z + out * q), tone(color, 0.12), 0.05)
    return s


def fin(s, x, z, y0, y1, out=1.6, wide=1.7, color=HONEY, yaw=0.0, deep=1.6):
    """A buttress of mud brick: broad at the foot, drawn in by the rain, and carried up past the roof as a blunt pinnacle with beam ends."""
    y1 = y0 + (y1 - y0) * 0.86
    h, pts, faces, tones = y1 - y0, [], [], []
    line = ((0, 1.25, 1.5), (0.3, 0.85, 1.22), (0.62, 0.5, 1.0), (0.78, 0.4, 0.86), (0.9, 0.3, 0.7), (0.97, 0.05, 0.42), (1, -0.35, 0.12))
    for k, (up, q, w) in enumerate(line):
        w *= wide / 2
        back_ = deep if k < 3 else deep * (0.95, 0.85, 0.6, 0.3)[k - 3]
        pts += [(a * w, y0 + h * up, q - b) for a, b in ((-1, back_), (-1, 0.6 * w), (0, 0), (1, 0.6 * w), (1, back_))]
        if k:
            i = 5 * k - 5
            for j in range(5 if k > 2 else 4):
                faces.append((i + j, i + (j + 1) % 5, i + (j + 1) % 5 + 5, i + j + 5))
                tones.append(tone(shade(color, (0.93, 1.02, 1.02, 0.93, 0.85)[j]), 0.035))
    one = Shape().poly(pts, faces, tones)
    pegs(one, (0,), y0 + h * 0.83, 0.1, 1.5)
    return s.add(one, (x, 0, z), yaw)


def jar(s, x, z, q=1.0, color=JAR, y=0.0, sides=8):
    """Thrown by hand, so round in the belly, with a darker band and a dark mouth."""
    lathe(s, (x, y, z), [(0.6 * q, 0), (1.15 * q, 0.7 * q), (1.4 * q, 1.5 * q), (1.25 * q, 2.1 * q), (0.62 * q, 2.8 * q), (0.85 * q, 3.3 * q), (0.5 * q, 3.2 * q)], lambda i, k: (color, shade(color, 1.08), shade(color, 0.86), shade(color, 1.05), shade(color, 0.9), DEEP)[i], sides)
    return s


def bare(s, x, y, z, high=1):
    """Where the plaster has come off and the bricks look out. Faces +Z."""
    for k, (a, b, w) in enumerate(((-1.3, 0, 1.5), (0.35, 0.05, 1.5), (-0.45, 0.75, 1.6), (1.1, 0.8, 1.1), (0.1, 1.5, 1.2))[:5 if high else 3]):
        proud(s, (x + a - w / 2, x + a + w / 2), (y + b, y + b + 0.62), (z, z + rng.uniform(0.16, 0.34)), tone((CLAY, JAR)[k % 2], 0.1), 0.07)
    return s


def palm(s, x, z, q=1.0):
    """A pot with blades of green."""
    brick(s, (x - 0.9 * q, x + 0.9 * q), (0, 1.5 * q), (z - 0.9 * q, z + 0.9 * q), JAR, 0.15)
    for k in range(8):
        a = 2 * math.pi * k / 8 + x
        d, e = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
        p = [np.array((x, 1.4 * q, z)), *(np.array((x + d[0] * 1.2 * q + e[0] * w * q, 4.2 * q, z + d[1] * 1.2 * q + e[1] * w * q)) for w in (-0.45, 0.45)), np.array((x + d[0] * 2.7 * q, 4.4 * q, z + d[1] * 2.7 * q))]
        s.poly(p, [(0, 1, 2), (0, 2, 1), (1, 3, 2), (1, 2, 3)], [LEAF, shade(LEAF, 0.8), shade(LEAF, 1.15), shade(LEAF, 0.85)])
    return s


def cloth(s, quads, colors, thick=0.14, lap=0.0):
    """Sheets seen from both sides. lap makes each four-cornered one that much wider, so that no light comes between neighbours."""
    for k, q in enumerate(quads):
        if lap:
            a, b, c_, d = (np.array(p, float) for p in q)
            q = a - (b - a) * lap, b + (b - a) * lap, c_ + (c_ - d) * lap, d - (c_ - d) * lap
        q, c = [np.array(p, float) for p in q], colors[k % len(colors)]
        n = np.cross(q[1] - q[0], q[-1] - q[0])
        n = n / np.linalg.norm(n) * thick
        s.poly([*q, *(p - n for p in q)], [tuple(range(len(q))), tuple(range(2 * len(q) - 1, len(q) - 1, -1))], [c, shade(c, 0.84)])
    return s


def tube(s, line, r, color, tip=None):
    """A bent pole, six-sided."""
    line, pts, faces = [np.array(p, float) for p in line], [], []
    for k, p in enumerate(line):
        axis = line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]
        axis /= np.linalg.norm(axis)
        side = np.cross(axis, (0, 1, 0) if abs(axis[1]) < 0.9 else (0, 0, 1))
        side /= np.linalg.norm(side)
        up, q = np.cross(side, axis), r * (0.35 if tip and k == len(line) - 1 else 1)
        pts += [p + (side * math.cos(t) + up * math.sin(t)) * q for t in np.arange(6) * math.pi / 3]
        if k:
            i = 6 * k - 6
            faces += [(i + j + 6, i + (j + 1) % 6 + 6, i + (j + 1) % 6, i + j) for j in range(6)]
    n = len(pts)
    return s.poly(pts, [*faces, tuple(range(6)), tuple(range(n - 1, n - 7, -1))], [tip if tip and k >= len(faces) - 6 else tone(color, 0.03) for k in range(len(faces))] + [color, tip or color])


# ---------------------------------------------------------------- ground works
def paving(s, x, z, nx, nz, colors):
    xs, zs = np.linspace(*x, nx + 1), np.linspace(*z, nz + 1)
    pts = [(a, 0, b) for b in zs for a in xs]
    w = nx + 1
    return s.poly(pts, [(r * w + c + w, r * w + c + w + 1, r * w + c + 1, r * w + c) for r in range(nz) for c in range(nx)], [tone(colors[(r + c) % len(colors)], 0.04) for r in range(nz) for c in range(nx)])


def footing(half, z, count=(3, 3), nx=5, nz=3):
    """A terrace and its retaining wall. It goes 22 down, so it reads as a wall with blind arches wherever a lot hangs on the slope."""
    s, x = Shape(), (-half, half)
    paving(s, x, z, nx, nz, (STONE, shade(STONE, 1.08), mix(STONE, SAND, 0.5), shade(STONE, 0.93)))
    collar(s, x, z, [(-0.4, -1.2), (0.2, -1.0), (0.2, -0.12), (0, 0)], (shade(STONE, 0.75), STONE, PALE))
    for a, b, n in (((x[0], z[1]), (x[1], z[1]), count[0]), ((x[1], z[1]), (x[1], z[0]), count[1]), ((x[1], z[0]), (x[0], z[0]), count[0]), ((x[0], z[0]), (x[0], z[1]), count[1])):
        a, b = np.array(a, float), np.array(b, float)
        long = float(np.hypot(*(b - a)))
        d = (b - a) / long
        out = np.array((-d[1], d[0]))
        quilt(s, a + d * 0.4 - out * 0.4, b - d * 0.4 - out * 0.4, (-22, -7, -1.2), 9.5, (STONE, shade(STONE, 0.9), CLAY), 0.07, 0)
        yaw = math.degrees(math.atan2(*out))
        for k in range(n):  # piers, and between them blind arches
            p = a + d * long * (k + 0.5) / n - out * 0.4
            one = Shape()
            if k % 2:
                niche(one, 0, 0, 3.4, 6.0, 0, DEEP, SAND)
                s.add(one, (p[0], -8.6, p[1]), yaw)
            else:
                blade(s, (p[0], 0, p[1]), [(-22, 2.2, 2.2), (-1.3, 0.5, 0.6)], 2.4, SAND, SAND, yaw, bare=0)
    cut = np.linspace(-half + 0.1, half - 0.1, count[0] * 2 + 2)
    cut[1:-1] += rng.uniform(-0.6, 0.6, len(cut) - 2)
    for a, b in zip(cut, cut[1:]):  # the kerb: worn stones, no two alike
        brick(s, (a + 0.05, b - 0.05), (-0.9, rng.uniform(0.06, 0.2)), (z[1] - rng.uniform(0.9, 1.5), z[1] + rng.uniform(0.25, 0.7)), tone((PALE, SAND, HONEY)[int(rng.integers(3))], 0.06), 0.14)
    collar(s, x, z, [(0.3, -22), (-0.3, -14.8)], FOOT)
    return s.poly([(q, -22, w) for q, w in ((x[0], z[1]), (x[1], z[1]), (x[1], z[0]), (x[0], z[0]))], [(3, 2, 1, 0)], FOOT)


def steps(treads):
    """A flight from the terrace down into the ground, however far that is: where the street is higher it simply lies inside it."""
    s, half, run, drop = Shape(), 5.0, RUN * treads, RISE * treads
    line = [(0, 0)]
    for k in range(treads):
        line += [(k * RUN, -RISE * (k + 1)), ((k + 1) * RUN, -RISE * (k + 1))]
    n = len(line)
    pts = [(x, y, z) for x in (-half, half) for z, y in line]
    s.poly(pts, [(k + 1, n + k + 1, n + k, k) for k in range(n - 1)], [tone(shade(STONE, 0.72) if k % 2 == 0 else (PALE, mix(PALE, STONE, 0.5))[k // 2 % 2], 0.06) for k in range(n - 1)])
    for q in (-1, 1):
        s.hull([(q * (half + a), y + b, z) for a in (-0.02, 1) for y, z in ((0, -0.1), (-drop, run)) for b in (-7, 0.25)], tone(STONE, 0.06))
    return s.poly([(x, y, z) for x in (-half, half) for y, z in ((-7, 0), (-drop - 7, run), (-drop, run))], [(3, 4, 1, 0), (4, 5, 2, 1)], STONE)


# ---------------------------------------------------------------- the shell a player walks into
def side(color):
    """One end wall, worked on both faces so that it serves left and right."""
    s = Shape()
    for q in (-1, 1):
        one = Shape()
        a, b = (-FRONT, 9.6) if q > 0 else (-9.6, FRONT)  # seen from that face, left to right
        quilt(one, (a, 0.6), (b, 0.6), (0.02, 4.6, 9.4, WALL), 5.4, color, 0.06)
        proud(one, (a + 0.1, b - 0.1), (0.05, 1.3), (0.55, 0.8), PLINTH)
        proud(one, (a + 0.1, b - 0.1), (13.3, 14.4), (0.55, 0.85), shade(color, 0.86))
        m = (a + b) / 2
        one.add(slot(1.9), (m, 7.4, 0.6))
        pegs(one, np.linspace(a + 2, b - 2, 4), 12.1, 0.55, 1.2 if q > 0 else 1.1)
        bare(one, m + 5.6 * q, 9.6, 0.58, 0)
        s.add(one, (0, 0, 0), 90 * q)
    s.poly([(x, y, z) for x in (-0.6, 0.6) for y in (0.02, WALL) for z in (-9.6, FRONT)], [(0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1)], [shade(color, 0.9), PALE, shade(color, 0.9), shade(color, 0.6)])
    fin(s, 0, FRONT - 0.5, 0.02, 24.5, 2.8, 1.9)
    return s


def back():
    s = Shape()
    for q in (-1, 1):
        one, z = Shape(), 0.6
        quilt(one, (-12, z), (12, z), (0.02, 5.4, 10.6, WALL), 6, (SAND, shade(SAND, 0.95)) if q > 0 else HONEY, 0.05)
        proud(one, (-11.9, 11.9), (0.05, 1.3), (0.55, 0.9), PLINTH)
        proud(one, (-11.9, 11.9), (13.3, 14.4), (0.55, 0.85), shade(SAND, 0.86))
        for x in (-7.2, 7.2) if q > 0 else (0,):
            one.add(slot(1.5 if q > 0 else 2.4), (x, 11.2 if q > 0 else 8, z + 0.02))
        for x in (-3.6, 3.6) if q > 0 else (-8, 8):
            proud(one, (x - 0.6, x + 0.6), (1.3, 13.3), (0.55, 1.05), PALE if q < 0 else STONE)
        s.add(one, (0, 0, -9.2), 0 if q > 0 else 180)
    return s.poly([(x, y, z) for x in (-12, 12) for y in (0.02, WALL) for z in (-9.8, -8.6)], [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1)], SAND)


def lintel():
    """Over an open front or over a door between two piers."""
    s = Shape()
    s.box((0, 14.32, FRONT - 0.7), (23.7, 3.3, 1.2), SAND)
    for x in np.linspace(-10.6, 10.6, 9):  # a course of cut blocks
        proud(s, (x - 1.2, x + 1.2), (14.05, 15.35), (FRONT - 0.12, FRONT + rng.uniform(0.12, 0.28)), tone(shade(SAND, 0.93), 0.05), 0.1)
    proud(s, (-11.8, 11.8), (15.5, 15.98), (FRONT - 0.2, FRONT + 0.6), PALE)
    proud(s, (-11.8, 11.8), (12.68, 13.9), (FRONT - 0.2, FRONT + 0.9), WOOD)  # the beam that carries the front
    for x in (-10.2, -7.6, 7.6, 10.2):  # brackets under it
        s.hull([(x + a, 12.66, FRONT - 0.7 + b) for a in (-0.4, 0.4) for b in (-0.55, 0.9)] + [(x + a, 12.66 - (2.0 if abs(x) > 9 else 1.2), FRONT - 0.7) for a in (-0.4, 0.4)], WOOD)
    return s


def pier():
    """Half of a closed front. It looks the same from the street and from the room, so one mesh does for both sides of the door."""
    s = Shape()
    for q in (-1, 1):
        one = Shape()
        quilt(one, (-3.75, 0.6), (3.75, 0.6), (0.02, 5, 12.6), 7, SAND, 0.06)
        proud(one, (-3.7, 3.7), (0.05, 1.3), (0.55, 0.9), PLINTH)
        one.add(arch(3.6, 6.6, SHADOW, PALE, None, 0.55, 0.6), (0, 3.4, 0.6))
        lattice(one, (-1.7, 1.7), (3.5, 7.4), 0.82, 4, 5)
        proud(one, (q * 3.1 - 0.62, q * 3.1 + 0.62), (1.3, 12.5), (0.55, 1.1), PALE)
        s.add(one, (0, 0, 0), 0 if q > 0 else 180)
    return s.poly([(x, y, z) for x in (-3.75, 3.75) for y in (0.02, 12.6) for z in (-0.6, 0.6)], [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1)], shade(PALE, 0.95))


def leaf():
    """A door on its hinge: x runs from the origin, z is its thickness."""
    s = Shape().box((4.1, 6.1, 0), (8.1, 12.1, 0.5), WOOD)
    for q in (0, 180):
        one = planks(Shape(), 8.0, 12.0, 0.27, WOOD, False)
        ring(one, 3.1 if q == 0 else -3.1, 5.4, 0.42)
        s.add(one, (4.1, 0, 0), q)
    return s


# ---------------------------------------------------------------- what the sun drives
def thread(s, line, thick=0.13, color=LIGHT):
    """A fine line of light through points, three-sided."""
    line, pts, faces = [np.array(p, float) for p in line], [], []
    for k, p in enumerate(line):
        axis = line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]
        axis /= np.linalg.norm(axis)
        side_ = np.cross(axis, (0, 1, 0) if abs(axis[1]) < 0.9 else (0, 0, 1))
        side_ /= np.linalg.norm(side_)
        up, q = np.cross(side_, axis), thick * (0.25 if k in (0, len(line) - 1) else 1)
        pts += [p + side_ * math.cos(t) * q + up * math.sin(t) * q for t in (0, 2.094, 4.189)]
        if k:
            i = 3 * k - 3
            faces += [(i + j + 3, i + (j + 1) % 3 + 3, i + (j + 1) % 3, i + j) for j in range(3)]
    return s.poly(pts, faces, color)


def shimmer():
    """Air that bends: fine lines of light between a house and the one that hangs over it. 22 x 14, 2 high."""
    s = Shape()
    for n, (k, y, waves) in enumerate(((1.0, 0.5, 5), (0.82, 1.1, 7), (0.6, 1.6, 4))):
        thread(s, [(math.sin(t) * 11 * k, y + 0.42 * math.sin(waves * t + n), math.cos(t) * 7 * k) for t in np.linspace(n, n + 2 * math.pi * 0.97, 20)], 0.15)
    return s


def mirror():
    """A dish of beaten bronze in an iron yoke, bolted together from plates. It turns after the sun and gathers it on the lamp. The lamp is
    3.2 over the origin."""
    s, n = Shape(), 12
    lathe(s, (0, 0, 0), [(0.9, -0.4), (1.0, 0.2), (0.5, 0.5)], IRON, 10)
    look, up = np.array((0, 0.5, 0.866)), np.array((0, 0.866, -0.5))
    mid = np.array((0, 3.2, 0)) - look * 1.7
    rings_ = [[mid + look * (0.13 * r * r) + (np.array((1, 0, 0)) * math.sin(t) + up * math.cos(t)) * r for t in np.arange(n) * 2 * math.pi / n] for r in (0.5, 1.9, 3.3)]
    pts = [p for row in rings_ for p in row] + [p - look * 0.18 for row in rings_ for p in row]
    m = 3 * n
    faces = [(q * n + n + k, q * n + n + (k + 1) % n, q * n + (k + 1) % n, q * n + k)[::-1] for q in (0, 1) for k in range(n)]
    s.poly(pts, faces + [tuple(m + v for v in f[::-1]) for f in faces], [tone(mix(METAL, GILD, 0.45), 0.12) for _ in faces] + [tone(METAL, 0.08) for _ in faces])
    edge = [rings_[2][k % n] - look * 0.09 for k in range(n + 1)]
    s.add(bar(edge, 0.17, IRON, 5))
    for q in (-1, 1):
        s.add(bar([(q * 0.5, 0.2, 0), (q * 2.6, 1.0, -0.4), (q * 3.45, 2.7, -0.5)], 0.2, IRON, 5))
    for k in range(3):  # three rods hold the lamp where the light meets
        s.beam(tuple(rings_[2][4 * k + 2]), (0, 3.2, 0), 0.12, IRON, 3)
    return s


def glass():
    """A lamp of thick glass, for windows, doors and the heart of a mirror."""
    return recolour(ball((0, 0, 0), (0.42, 0.5, 0.42), sides=8), LIGHT)


def recolour(shape, color):
    shape.colors = [color] * len(shape.colors)
    return shape


def fire():
    s = Shape()
    for x, z, r, h in ((0, 0, 0.9, 3.2), (0.8, 0.3, 0.55, 2), (-0.7, 0.4, 0.6, 2.3), (0.1, -0.8, 0.5, 1.7)):
        s.cylinder((x, 0, z), r, h, WARM if h < 3 else LIGHT, 5, top=0)
    return s


def stand(s, x, y, z, high=2.0):
    """The foot of a sun engine, built into the roof that carries it."""
    lathe(s, (x, y, z), [(2.0, 0), (1.5, 0.5), (0.7, 0.9), (0.6, high), (1.1, high + 0.3)], lambda i, k: (STONE, STONE, IRON, IRON)[i], 10)
    return s


ENGINE = {}  # where each top or home carries its sun engine: mesh -> (x, y, z, scale)


def engine(s, name, x, y, z, scale=1.0, high=2.0):
    stand(s, x, y, z, high)
    ENGINE[name] = (x, y + high + 0.7 * scale, z, scale)


# ---------------------------------------------------------------- tops for the shell; y = 0 is the top of its walls
def ceiling(s, x=(-13.2, 13.2), z=(-10.2, 7.0), high=1.1, color=SAND):
    """The roof plate, with beams under it for whoever stands in the room."""
    cube(s, x, (0.2, high), z, color, 1, 9, 0, under=True)
    s.poly([(a, 0.04, b) for a, b in ((x[0] + 0.1, z[1] - 0.1), (x[1] - 0.1, z[1] - 0.1), (x[1] - 0.1, z[0] + 0.1), (x[0] + 0.1, z[0] + 0.1))], [(3, 2, 1, 0)], shade(CLAY, 0.8))
    k = x[1] / 13.2
    for b in np.linspace(-7 * k, 3.6 * k, 4):
        s.poly([(a, y, b + c) for a in (-11.7 * k, 11.7 * k) for y, c in ((0, -0.4), (-0.7, -0.4), (-0.7, 0.4), (0, 0.4))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], WOOD)
    pegs(s, np.linspace(x[0] + 2.6, x[1] - 2.6, 4), 0.55, z[1], 1.2)
    return s


def top_dome():
    """One broad dome of mud on a drum with small dark windows."""
    s, m = Shape(), -1.6
    ceiling(s)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0))
    lathe(s, (0, 0, m), [(8.9, 1.1), (8.5, 3.0), (8.3, 5.0)], lambda i, k: tone(SAND, 0.05), 24, 0)
    lathe(s, (0, 0, m), [(8.3, 4.9), (8.9, 5.1), (8.9, 5.7), (8.2, 5.9)], lambda i, k: tone(PALE, 0.05), 24)
    dome(s, (0, 5.8, m), 8.2, 7.4, HONEY)
    for k in range(-2, 3):
        a = math.radians(30 * k)
        s.add(slot(1.0), (math.sin(a) * 8.45, 3.1, m + math.cos(a) * 8.45), 30 * k)
    for x in (-6.6, 0, 6.6):  # beams left in the dome: the masons climb on them when it needs a new coat
        pegs(s, (x,), 9.4, m + math.sqrt(8.0 ** 2 - x * x) * 0.86 - 0.9, 2.4)
    corners(s, (-13.4, 13.4), 2.7, (-10.4, 7.2))
    return s


def top_terrace():
    """A roof to live on: a room, a shade of plain cloth, jars and folded carpets."""
    s = Shape()
    ceiling(s, color=ROSE)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 1.7)
    corners(s, (-13.4, 13.4), 2.7, (-10.4, 7.2))
    cube(s, (-12, -1), (1.1, 9.4), (-9.4, 1.6), HONEY, 2, 5)
    parapet(s, (-11.9, -1.1), 9.4, (-9.3, 1.5), 0.9)
    pegs(s, (-10.4, -8, -5.6, -3.2), 7.6, 1.4, 1.7)
    s.add(arch(3, 5.4, SHADOW), (-3.8, 1.1, 1.6))
    s.add(slot(1.3), (-8.6, 4.8, 1.55))
    for x in (2.6, 12):
        for z in (-7.6, 4.4):
            s.beam((x, 1.1, z), (x + (x - 7) * 0.05, 8.4 if z < 0 else 7.6, z), 0.55, WOOD)
    xs, zs = np.linspace(1.9, 12.7, 6), (-8.4, -5, -1.6, 2, 5.8)
    swept(s, [[(x, 8.7 - 0.09 * (z + 8.4) - 1.1 * math.sin(math.pi * (x - 1.9) / 10.8) * math.sin(math.pi * (z + 8.4) / 14.2), z) for x in xs] for z in zs], (SAFFRON, shade(SAFFRON, 0.96)))
    jar(s, 4.4, 5.2, 0.8, JAR, 1.1)
    jar(s, 10.8, -6.2, 1, CLAY, 1.1)
    for k in range(3):
        brick(s, (4 + 0.2 * k, 9.5 - 0.2 * k), (1.1 + 0.55 * k, 1.65 + 0.55 * k), (-5.4 + 0.2 * k, -1.4 - 0.2 * k), (DEEP, CRIMSON, BLUE)[k])
    engine(s, "SH_TOP_TERRACE", 0.7, 1.1, 4.6, 0.72, 2.6)
    return s


LOFT_TOP = 11.4  # the upper floor's roof; its double starts GAP over it
GAP = 5.2


def upper(s):
    """The upper floor of the houses that have a double. y = 0 is the top of the walls under it."""
    x, z = (-11.6, 11.6), (-9.1, 5.8)
    cube(s, x, (1.0, 10.2), z, (SAND, HONEY), 2, 5.2, 0.02)
    parapet(s, (-11.4, 11.4), 10.2, (-8.9, 5.6), 1.2)
    corners(s, (-11.6, 11.6), 11.4, (-9.1, 5.8), 1.5, 2.0)
    s.add(bay(7, 5.6, 2.0), (0, 3.2, z[1] - 0.05))
    for a in (-8, 8):
        s.add(arch(2.5, 5.2, SHADOW), (a, 3.0, z[1] - 0.05))
    for a, b, yaw in ((x[1], -1.6, 90), (x[0], -1.6, -90), (0, z[0], 180)):
        s.add(slot(1.7), (a - math.sin(math.radians(yaw)) * 0.1, 6, b), yaw)
    pegs(s, np.linspace(-9.6, 9.6, 6), 9.3, z[1] - 0.2, 1.5)
    return s


def top_loft():
    s = Shape()
    ceiling(s, color=HONEY)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 0.7)
    return upper(s)


def double():
    """The same floor again, upside down in the hot air over the first: a mirage that has set, clear as glass."""
    s = upper(Shape())
    s.verts = [(x, 2 * LOFT_TOP + GAP - y, z) for x, y, z in s.verts]
    s.faces = [f[::-1] for f in s.faces]
    cool = mix(P["ROOFS"][0], P["PALE"], 0.35)
    s.colors = [mix(c, cool, 0.6) for c in s.colors]
    return s


def top_vault():
    """Three long barrels of mud brick side by side, the middle one lifted to let light in."""
    s = Shape()
    ceiling(s, color=CLAY)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 0.5)
    for x, y, r, h in ((-8.7, 1.2, 4.0, 4.2), (8.7, 1.2, 4.0, 4.2), (0, 5.4, 4.5, 4.8)):
        if x == 0:
            cube(s, (-4.4, 4.4), (1.1, 5.6), (-9.6, 6.4), SAND, 1, 5, 0)
            for b in (-5.6, 2.4):
                for q in (-1, 1):
                    s.add(slot(1.0), (q * 4.4, 3.3, b), 90 * q)
        n, zs = 10, np.linspace(6.6, -9.8, 6)
        ring_ = [(x - math.cos(math.pi * k / n) * r, y + math.sin(math.pi * k / n) ** 0.8 * h) for k in range(n + 1)]
        pts = [(a, b, c) for c in zs for a, b in ring_]
        s.poly(pts, [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(5) for k in range(n)], [tone(HONEY if x else SAND, 0.06) for _ in range(5 * n)])
        for c, q in ((zs[0], 1), (zs[-1], -1)):
            s.poly([(a, b, c) for a, b in ring_], [tuple(range(n + 1))[::-q]], shade(SAND, 0.92))
            if q < 0:
                s.add(slot(r * 0.34), (x, y + h * 0.42, c), 180)
                continue
            one = Shape()  # a rim of cut stone round the gable
            out = [((a - x) * 1.1, (b - y) * 1.09) for a, b in ring_]
            inn_ = [((a - x) * 0.88, (b - y) * 0.88) for a, b in ring_]
            one.poly([(a, b, 0.5) for a, b in out + inn_] + [(a, b, -0.6) for a, b in out], [f for k in range(n) for f in ((k + 1, k, n + 1 + k, n + 2 + k), (k, k + 1, 2 * n + 3 + k, 2 * n + 2 + k))], [t for k in range(n) for t in (tone(PALE, 0.06), SAND)])
            one.add(star_window(r * 0.32), (0, h * 0.42, 0.02))
            s.add(one, (x, y, c))
    for x in (-13, 13):
        fin(s, x, 6.6, 1.1, 8, 0.8, 1.3)
    engine(s, "SH_TOP_VAULT", 0, 10.0, -1.6, 0.85, 1.6)
    return s


def top_guard():
    """A square watch tower: thick, battered, stuck full of the beams its masons climb by."""
    s, m = Shape(), -1.6
    ceiling(s, color=CLAY)
    collar(s, (-13.2, 13.2), (-10.2, 7.0), [(0.1, -1.4), (1.3, 0.6), (1.3, 3.0), (0.1, 3.0), (0.1, 1.12)], (shade(CLAY, 0.7), CLAY, PALE, shade(CLAY, 0.8)))
    for x in (-13, -6.6, 0, 6.6, 13):
        for z in (-10.8, 7.6):
            merlon(s, x, z, 3.0, 1.6, 2.2, CLAY)
    cube(s, (-6.6, 6.6), (1.1, 20), (m - 6.2, m + 6.2), (CLAY, ROSE), 4, 4.4, 0.075)
    for k in range(4):
        one, wide = Shape(), 5.6
        for y in (6.4, 11.2, 16):
            pegs(one, (-3.4, 0, 3.4) if y != 11.2 else (-3.4, 3.4), y, wide - 0.075 * (y - 1) + (0.1 if k % 2 else -0.3), 2.1)
        one.add(slot(1.5), (0, 11.4, wide - 0.62 + (0.8 if k % 2 else 0.2)))
        s.add(one, (0, 0, m), 90 * k)
    for x in (-5.2, 0, 5.2):  # the fighting floor stands out on beams
        for z in (m - 4.9, m, m + 4.9):
            s.beam((x * 1.38, 19.7, z) if z == m else (x, 19.7, z * 1.0 + (z - m) * 0.4), (x * 0.6, 19.7, z), 0.6, WOOD)
    cube(s, (-6.7, 6.7), (20, 21.2), (m - 6.5, m + 6.5), TIMBER, 1, 9, 0, under=True)
    collar(s, (-6.5, 6.5), (m - 6.3, m + 6.3), [(0.1, 21.2), (0.1, 23.6), (-0.8, 23.6), (-0.8, 21.2)], (CLAY, PALE, shade(CLAY, 0.8)))
    for x in (-5.4, 0, 5.4):
        for z in (m - 5.9, m + 5.9):
            merlon(s, x, z, 23.6, 1.3, 2.0, CLAY)
    for x in (-4.6, 4.6):  # a roof of beams and mats against the sun
        for z in (m - 4.4, m + 4.4):
            s.beam((x, 21.2, z), (x, 28.4, z), 0.5, WOOD)
    s.hull([(x, y, z) for x in (-6.4, 6.4) for y, z in ((28.4, m - 6), (28.9, m - 6), (28.0, m + 6), (28.5, m + 6))], HAY)
    return s


def top_inn():
    """Two floors of guests over the common room, drawn full size for the largest shell: an arcade, two mud domes and a gilded one."""
    s, x, z = Shape(), (-18.7, 18.7), (-14.4, 9.9)
    ceiling(s, x, z, 1.4, ROSE)
    parapet(s, x, 1.4, z, 1.6)
    corners(s, (-18.9, 18.9), 2.9, (-14.6, 10.1), 2.0, 2.4)
    cube(s, (-15.6, 15.6), (1.4, 11.4), (-12.4, 5.6), (HONEY, SAND), 2, 6, 0)
    parapet(s, (-15.6, 15.6), 11.4, (-12.4, 5.6), 1.2)
    for a in (-12, -6, 0, 6, 12):
        s.add(arch(4, 7.4, SHADOW), (a, 1.5, 5.6))
    pegs(s, np.linspace(-14, 14, 9), 10.3, 5.5, 1.8)
    for q in (-1, 1):
        for b in (-8.6, 1.4):
            s.add(slot(1.7), (q * 15.6, 7, b), 90 * q)
        s.add(slot(1.7), (q * 8, 7, -12.4), 180)
        cube(s, (q * 11 - 4.2, q * 11 + 4.2), (11.4, 15.0), (-7.8, 0.6), ROSE, 1, 9)
        dome(s, (q * 11, 15.0, -3.6), 3.9, 3.7, HONEY, 16)
        fin(s, q * 15.4, 5.3, 1.5, 17, 1.6, 2.2, yaw=45 * q)
    lathe(s, (0, 0, -3.4), [(6.9, 11.4), (6.6, 17.0), (7.2, 17.3), (7.2, 18.0), (6.5, 18.2)], lambda i, k: (tone(SAND, 0.05), PALE, PALE, PALE)[i], 24)
    for k in (-1, 0, 1):
        s.add(slot(1.2), (math.sin(math.radians(30 * k)) * 6.62, 14.6, -3.4 + math.cos(math.radians(30 * k)) * 6.62), 30 * k)
    dome(s, (0, 18.1, -3.4), 6.5, 6.6, HONEY, 24, gild=True)
    lamp = Shape()  # the traveller's lamp, in an iron cage over the door
    lamp.beam((0, 5.4, -0.6), (0, 5.4, 3.4), 0.5, WOOD).beam((0, 2.2, -0.6), (0, 5.2, 2.4), 0.35, WOOD)
    lamp.beam((0, 5.2, 2.9), (0, 4.0, 2.9), 0.14, IRON, 3)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        lamp.beam((a * 0.75, 0.9, 2.9 + b * 0.75), (a * 0.75, 3.4, 2.9 + b * 0.75), 0.18, IRON, 3)
    brick(lamp, (-1.0, 1.0), (0.6, 0.9), (1.9, 3.9), IRON)
    brick(lamp, (-1.1, 1.1), (3.4, 4.1), (1.8, 4.0), IRON, 0.6)
    return s.add(lamp, (0, -1.2, 10.4))


def top_shrine():
    """A roof with a round eye, and over it, on eight piers, a dome whose gold is older than the town."""
    s, x, z = Shape(), (-15.8, 15.8), (-12.2, 8.4)
    m, h = -1.9, 5.6
    for a, b in (((x[0], -h), z), ((h, x[1]), z), ((-h, h), (z[0], m - h)), ((-h, h), (m + h, z[1]))):
        cube(s, a, (0.04, 1.4), b, PALE, 1, 9, 0, under=True)
    parapet(s, x, 1.4, z, 1.8)
    corners(s, (-16, 16), 3.1, (-12.4, 8.6), 2, 2.6)
    for k in range(8):
        a0, a1 = (math.radians(45 * k + q) for q in (-22.5, 22.5))
        s.hull([(math.sin(a) * r, y, m + math.cos(a) * r) for a in (a0, a1) for r, y in ((8.1, 1.3), (6.1, 1.3), (7.7, 5.0), (6.3, 5.0))], tone(SAND, 0.05))
        q = math.radians(45 * k + 22.5)
        s.hull([(math.sin(q) * r + math.cos(q) * w, y, m + math.cos(q) * r - math.sin(q) * w) for r, y, w0 in ((9.4, 1.3, 1.3), (6.4, 1.3, 1.1), (8.3, 11.4, 0.95), (6.2, 11.4, 0.85)) for w in (-w0, w0)], tone(PALE, 0.05))
        s.add(arch(3.6, 5.6, None, PALE, None, 0.5, 0.5), (math.sin(math.radians(45 * k)) * 7.0, 5.0, m + math.cos(math.radians(45 * k)) * 7.0), 45 * k)
    lathe(s, (0, 0, m), [(6.0, 11.4), (8.6, 11.4), (8.9, 11.8), (8.9, 13.0), (8.0, 13.2)], lambda i, k: tone(PALE, 0.05), 24)
    dome(s, (0, 13.1, m), 8.0, 8.4, HONEY, 24, gild=True)
    return s


# ---------------------------------------------------------------- homes that stay shut
def dress(s, x, z=9.0):
    """What people leave before a house."""
    palm(s, x, z - 0.4, 1.05)
    jar(s, x + 2.9, z + 0.3, 0.8, JAR)
    return jar(s, x - 2.6, z + 0.5, 0.6, BLUE)


def home_stack(name, wall, second, roof, leaf=WOOD):
    """Cubes piled as they were needed, each roof the next one's yard."""
    s = Shape()
    cube(s, (-12.6, 12.4), (0, 12.6), (-10, 5.6), wall, 3, 5)
    parapet(s, (-12.4, 12.2), 12.6, (-9.8, 5.4), 1.4)
    cube(s, (-12, 2), (12.6, 22), (-9.4, 2.6), second, 2, 5)
    parapet(s, (-11.8, 1.8), 22, (-9.2, 2.4), 1.2)
    cube(s, (-11.2, -3.2), (22, 27), (-8.8, -1), wall, 1, 5)
    dome(s, (-7.2, 26.9, -4.9), 3.7, 3.4, roof, 16)
    s.add(door(leaf=leaf), (4.6, 0, 5.6))
    s.add(bay(7, 6, 2.4), (-6, 14.2, 2.45))
    s.add(star_window(1.7), (-7, 7.2, 5.5))
    s.add(star_window(1.1), (-7.2, 24.6, -1.0))
    for x in (-10.6, -3.4):
        s.add(arch(1.9, 4, SHADOW, PALE, None, 0.45, 0.45), (x, 2.2, 5.5))
    for a, y, b, yaw in ((12.3, 6.5, -2, 90), (-12.5, 6.5, -2, -90), (-11.9, 17, -3, -90), (4, 7, -9.9, 180), (-5, 17, -9.3, 180), (1.9, 17, -5, 90)):
        s.add(slot(1.5), (a, y, b), yaw)
    for k in range(7):  # a stair from the terrace to the roof
        brick(s, (2.1, 4.9), (12.6, 14.0 + 1.15 * k), (1.4 - 1.5 * k, 2.9 - 1.5 * k), tone(PALE, 0.03))
    pegs(s, (-10.5, -7, -3.5, 0, 9.6), 11, 5.45)
    corners(s, (-12.8, 12.6), 14, (-10.2, 5.8), 1.6, 2.2, behind=False)
    near = 4.4
    for x, z in ((6.4, near), (11.8, near), (6.4, -8.6), (11.8, -8.6)):
        s.beam((x, 12.6, z), (x, 19.6, z), 0.45, WOOD)
    zs = np.linspace(-9.4, near + 1, 6)
    swept(s, [[(x, 19.9 - 0.07 * (x - 5.7) - 0.8 * math.sin(math.pi * k / 5) * math.sin(math.pi * (x - 5.7) / 6.8), z) for x in (5.7, 8, 10.2, 12.5)] for k, z in enumerate(zs)], (BLUE, shade(BLUE, 0.95)))
    fin(s, -12.4, 5.4, 0, 19, 2.2, 1.7, yaw=-45)
    fin(s, 12.2, 5.4, 0, 18, 2.2, 1.7, yaw=45)
    engine(s, name, -0.6, 22.1, -6.6, 0.75)
    return dress(s, -7.6)


def home_domed(name, wall, roof, side_roof, leaf=WOOD):
    """One round room under a great dome, two small ones beside it, and a tall gate before them."""
    s = Shape()
    lathe(s, (1, 0, -2.2), [(8.7, 0), (8.65, 4.4), (8.6, 8.6), (8.5, 12.4)], lambda i, k: tone(wall, 0.05), 20)
    lathe(s, (1, 0, -2.2), [(8.5, 12.2), (9.5, 12.8), (9.5, 14.2), (8.8, 14.6)], lambda i, k: tone(PALE if i else shade(wall, 0.85), 0.04), 20)
    dome(s, (1, 14.5, -2.2), 8.5, 7.6, roof, 20)
    cube(s, (-13, -5), (0, 9.4), (-9.4, 4.8), wall, 2, 5)
    parapet(s, (-12.9, -5.1), 9.4, (-9.3, 4.7), 1.1)
    for z in (-5.6, 1.2):
        dome(s, (-9, 9.7, z), 2.9, 2.7, side_roof, 12)
    cube(s, (8, 12.8), (0, 8), (-7.4, 3.6), shade(wall, 1.05), 2, 5)
    parapet(s, (8.1, 12.7), 8, (-7.3, 3.5), 1.0)
    cube(s, (-5.4, 7.4), (0, 17.6), (4, 6.8), SAND, 3, 4.4)
    parapet(s, (-5.2, 7.2), 17.6, (4.1, 6.7), 0.8)
    corners(s, (-5.8, 7.8), 18.4, (3.8, 7), 1.2, 2.4, behind=False)
    pegs(s, (-3.6, -0.6, 2.6, 5.6), 16.3, 6.5, 1.5)
    s.add(door(8.4, 12.2, leaf), (1, 0, 6.7))
    s.add(star_window(1.7), (-9, 5.4, 4.7))
    for a, y, b, yaw in ((12.7, 4.6, -2, 90), (-12.9, 5, -5.6, -90), (-12.9, 5, 1, -90), (-9, 5, -9.3, 180)):
        s.add(slot(1.4), (a, y, b), yaw)
    s.add(arch(2, 4.6, SHADOW, PALE, None, 0.45, 0.45), (1, 6.6, -10.75), 180)
    for x, q in ((-5.2, -1), (7.2, 1)):
        fin(s, x, 6.4, 0, 25, 2.4, 1.7, yaw=q * 40)
    engine(s, name, 10.4, 8.1, -2, 0.75)
    return dress(s, -9.4, 8.6)


def home_wind(name):
    """Lives under a wind tower: its slots catch the breeze off the desert and pour it into the rooms."""
    s = Shape()
    cube(s, (-12.4, 12.4), (0, 11.4), (-9.8, 5.2), HONEY, 2, 5)
    parapet(s, (-12.2, 12.2), 11.4, (-9.6, 5), 1.2)
    cube(s, (-12, -3.2), (11.4, 25), (-7.6, 1.2), ROSE, 2, 4.4, 0.02)
    cube(s, (-12.4, -2.8), (25, 26.2), (-8, 1.6), PALE, 1, 9, 0, under=True)
    for k in range(4):  # the catcher: tall slots on every side
        one = Shape()
        for x in (-3.9, -1.3, 1.3, 3.9):
            proud(one, (x - 0.55, x + 0.55), (0, 6.6), (-0.6, 0), ROSE)
        lattice(one, (-3.6, 3.6), (0, 6.6), -1.2, 3, 1, (SHADOW, shade(ROSE, 0.7)))
        s.add(one, (-7.6 + math.sin(math.pi * k / 2) * 4.4, 26.2, -3.2 + math.cos(math.pi * k / 2) * 4.4), 90 * k)
    for k, (q, h) in enumerate(((5.2, 1.2), (4.2, 1.2), (3, 1.2))):
        cube(s, (-7.6 - q, -7.6 + q), (32.8 + 1.2 * k, 34 + 1.2 * k), (-3.2 - q, -3.2 + q), (PALE, ROSE, PALE)[k], 1, 9, 0, under=k == 0)
    lathe(s, (-7.6, 36.4, -3.2), [(1.2, 0), (0.8, 0.5), (0.2, 0.7), (0.2, 3.0), (0.02, 3.4)], METAL, 8)
    for k in range(4):
        one = Shape()
        for y in (17.5, 22.6):
            pegs(one, (-2.4, 0, 2.4), y, 4.0, 2.0)
        s.add(one, (-7.6, 0, -3.2), 90 * k)
    for z0, z1 in ((-9.2, -4.8), (-4.6, -0.2), (0, 4.4)):  # three vaults over the rooms
        n = 10
        ring = [((z0 + z1) / 2 + math.cos(math.pi * k / n) * (z1 - z0) / 2, 11.5 + math.sin(math.pi * k / n) * 3.6) for k in range(n + 1)]
        xs = (12, 7, 2.4, -3) if z1 < 1.3 else (12, 6, 0, -6, -12)
        m = len(xs)
        s.poly([(x, y, z) for x in xs for z, y in ring], [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(m - 1) for k in range(n)], [tone(SAND, 0.06) for j in range(m - 1) for k in range(n)])
        s.poly([(12, y, z) for z, y in ring], [tuple(range(n, -1, -1))], shade(SAND, 0.92))
        if z1 > 1.3:
            s.poly([(-12, y, z) for z, y in ring], [tuple(range(n + 1))], shade(SAND, 0.92))
        s.add(slot(0.95), (12.02, 12.9, (z0 + z1) / 2), 90)
    s.add(door(), (3.4, 0, 5.2))
    s.add(star_window(1.7), (-7, 6.4, 5.1))
    s.add(bay(5, 5.4, 1.9), (-7.6, 15.4, 1.1))
    for a, y, b, yaw in ((12.3, 6, -2.4, 90), (-12.3, 6, -4, -90), (-5, 6, -9.7, 180), (5, 6, -9.7, 180), (-11.8, 18, -3.2, -90), (-7.6, 18, -7.5, 180), (-3.3, 19, -3.2, 90)):
        s.add(slot(1.45), (a, y, b), yaw)
    pegs(s, (-10.8, -8.2, -5.6, 10.8), 9.8, 5.1)
    fin(s, -12.2, 5.0, 0, 17, 2.2, 1.6, yaw=-45)
    fin(s, 12.2, 5.0, 0, 19, 2.4, 1.6, yaw=45)
    return dress(s, -7.4, 8.8)


def home_mirage(name):
    """The low half of a house that the hot air copied one noon. SH_TOP_LOFT stands on it."""
    s = Shape()
    cube(s, (-12.6, 12.6), (0, 13.4), (-9.9, 5.4), (ROSE, CLAY), 3, 5)
    collar(s, (-12.6, 12.6), (-9.9, 5.4), [(-0.1, 12.2), (0.5, 12.5), (0.5, 13.4)], (shade(ROSE, 0.8), PALE))
    pegs(s, np.linspace(-10.8, 10.8, 7), 11.2, 5.3, 1.6)
    s.add(door(8.4, 8.6), (-3.6, 0, 5.3))
    s.add(star_window(1.7), (6.8, 5.4, 5.3))
    for x in (2.6, 11):
        s.add(arch(1.8, 4, SHADOW, PALE, None, 0.45, 0.45), (x, 2.4, 5.3))
    for a, b, yaw in ((12.5, -2.4, 90), (-12.5, -2.4, -90), (-5, -9.8, 180), (5, -9.8, 180)):
        s.add(slot(1.5), (a, 5.6, b), yaw)
    for x, q in ((-12.4, -1), (12.4, 1)):
        fin(s, x, 5.2, 0, 16.5, 2.6, 1.8, yaw=45 * q)
    return dress(s, 7.4, 8.8)


# ---------------------------------------------------------------- what the camp keeps chained
def carpet():
    """A flying carpet, worth more than the house it is kept in. It ripples, and it pulls. 5 wide, 9 long, its middle at the origin."""
    s = Shape()
    xs, zs = np.linspace(-2.5, 2.5, 6), np.linspace(-4.5, 4.5, 11)
    h = lambda x, z: 0.42 * math.sin(z * 1.25) + 0.05 * x * x * (0.6 + 0.4 * math.sin(z)) + (0.5 * (z - 3.2) if z > 3.2 else 0)  # noqa: E731
    pts = [(x, h(x, z), z) for z in zs for x in xs]
    n = len(pts)
    pts += [(x, y - 0.2, z) for x, y, z in pts]
    def color(r_, c):
        edge = min(r_, 9 - r_, c, 4 - c)
        return DEEP if edge == 0 else CRIMSON if edge == 1 or abs(r_ - 4.5) > 1 else mix(GILD, CRIMSON, 0.45)
    faces, tones = [], []
    for a in range(10):
        for c in range(5):
            i = a * 6 + c
            faces += [(i + 6, i + 7, i + 1), (i + 6, i + 1, i), (n + i, n + i + 1, n + i + 7), (n + i, n + i + 7, n + i + 6)]
            tones += [tone(color(a, c), 0.04)] * 2 + [shade(DEEP, 1.15)] * 2
    rim = [*range(5), *range(5, 60, 6), *range(65, 60, -1), *range(60, 0, -6)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        faces.append((a, b, b + n, a + n))
        tones.append(METAL)
    s.poly(pts, faces, tones)
    for x in (-2.5, 0.5, 2.5):
        for z, q in ((-4.5, -1), (4.5, 1)):
            y = h(x, z)
            s.add(bar([(x, y - 0.05, z), (x, y - 0.35, z + 0.5 * q), (x, y - 1.0, z + 0.65 * q)], [0.1, 0.17, 0.24], METAL, 4))
    return s


# ---------------------------------------------------------------- where a house meets the desert. Each lies on the ground under it
def tuft(s, x, z, q=1.0, bloom=None):
    """Dry grass in a clump, or low flowers."""
    for k in range(5):
        a, w = 2 * math.pi * k / 5 + x, rng.uniform(0.8, 1.25) * q
        d, e = (math.sin(a), math.cos(a)), (math.cos(a) * 0.14 * q, -math.sin(a) * 0.14 * q)
        root, tip = (x + d[0] * 0.15 * q, -0.2, z + d[1] * 0.15 * q), (x + d[0] * 0.85 * w, 1.35 * w, z + d[1] * 0.85 * w)
        p = [(root[0] - e[0], root[1], root[2] - e[1]), (root[0] + e[0], root[1], root[2] + e[1]), tip]
        s.poly(p, [(0, 1, 2), (2, 1, 0)], [tone(HAY if bloom is None else LEAF, 0.12)] * 2)
        if bloom and k % 2 == 0:
            s.hull([(tip[0] + i * 0.24 * q, tip[1] + j * 0.2 * q, tip[2] + m * 0.24 * q) for i, j, m in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))], tone(bloom, 0.1))
    return s


def flag(s, x, z, w, d):
    """A flat worn stone set into the earth."""
    n, a0 = 5, rng.uniform(0, 1.2)
    out = [(x + math.sin(a0 + 2 * math.pi * k / n) * w * q, z + math.cos(a0 + 2 * math.pi * k / n) * d * q) for k, q in enumerate(rng.uniform(0.82, 1.1, n))]
    high, c = rng.uniform(0.12, 0.24), tone((STONE, SAND, shade(CLAY, 1.1), PALE)[int(rng.integers(4))], 0.06)
    pts = [(a, -0.8, b) for a, b in out] + [(x + (a - x) * 0.88, high, z + (b - z) * 0.88) for a, b in out]
    return s.poly(pts, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [tuple(range(n, 2 * n))], [shade(c, 0.88)] * n + [c])


def path():
    """Loose stones before a door, a clump of flowers at the edge. 11 wide, 7 deep."""
    s = Shape()
    for x, z, w, d in ((-0.6, -2.4, 1.5, 0.95), (1.9, -1.0, 1.1, 0.8), (-2.2, -0.2, 1.2, 0.85), (0.2, 0.9, 1.45, 1.0), (2.9, 1.7, 0.8, 0.65), (-1.5, 2.5, 0.95, 0.7), (4.4, -2.2, 0.7, 0.5)):
        flag(s, x, z, w, d)
    tuft(s, -4.6, -1.8, 0.8)
    return tuft(s, 5.1, 0.6, 0.9)


def drift():
    """Sand the wind has banked against a wall, with what grows in its lee. 10 wide; z = 0 is the wall."""
    s, n = Shape(), 7
    rows = []
    for f, h in ((-0.3, 1.0), (0.4, 0.68), (0.8, 0.18), (1.0, -0.5)):
        rows.append([(-5 + 10 * k / (n - 1), -0.5 + (h * 2.1 + 0.3) * math.sin(math.pi * k / (n - 1)) ** 0.7 * (0.85 + 0.15 * math.sin(k * 1.9)), 3.2 * f * (0.35 + 0.65 * math.sin(math.pi * k / (n - 1)) ** 0.6)) for k in range(n)])
    s.poly([p for row in rows for p in row], [(j * n + n + k, j * n + n + k + 1, j * n + k + 1, j * n + k) for j in range(3) for k in range(n - 1)], [shade(HONEY, 0.98 + 0.05 * ((j + k) % 2)) for j in range(3) for k in range(n - 1)])
    flag(s, -2.6, 3.0, 0.9, 0.6)
    flag(s, 3.4, 2.6, 0.7, 0.55)
    tuft(s, -3.6, 1.6, 1.1)
    return tuft(s, 2.2, 2.4, 0.9)


# ---------------------------------------------------------------- the camp: cloth on bent poles
def swept(s, grid, colors, thick=0.18):
    """A sheet through a grid of points, seen from both sides. colors go by column."""
    rows, cols = len(grid), len(grid[0])
    pts = [p for row in grid for p in row]
    n = len(pts)
    pts += [(x, y - thick, z) for x, y, z in pts]
    faces, tones = [], []
    for r in range(rows - 1):
        for c in range(cols - 1):
            i = r * cols + c
            t = colors[c % len(colors)]
            for f in ((i, i + cols, i + cols + 1), (i, i + cols + 1, i + 1)):
                faces += [f, tuple(q + n for q in f[::-1])]
                tones += [tone(t, 0.025), shade(t, 0.8)]
    return s.poly(pts, faces, tones)


HALL_X, HALL_Z, MASTS = 17.2, (-12.2, 12.2), ((-8, -2), (8, -2))


def hall_roof(x, z):
    """How high the cloth hangs: two peaks, a front lifted in the middle, and corners drawn out low."""
    front = max(0.0, (z + 2) / 14.2)
    low = 10.6 + 4.4 * front * (1 - (abs(x) / HALL_X) ** 2) + 1.4 * (abs(x) / HALL_X) ** 4
    k = max((1 - min(1, math.hypot((x - a) * 1.05, z - b) / 11.5)) ** 1.9 for a, b in MASTS)
    return low + (22.5 - low) * k


def hall(a, trim):
    """A great open pavilion for a craft or a store: two masts, a front arch, and walls of cloth behind."""
    s = Shape()
    xs, zs = (-17.2, -14, -11, -8, -5, -1.8, 1.8, 5, 8, 11, 14, 17.2), (-12.2, -7, -2, 1.6, 6, 12.2)
    grid = [[(x * (1 + 0.05 * abs(z / 12.2) ** 3 * (abs(x) > 15)), hall_roof(x, z), z * (1 + 0.09 * abs(x / 17.2) ** 4)) for x in xs] for z in zs]
    swept(s, grid, (a, shade(a, 0.95)))
    front, rear = grid[-1], grid[0]
    cloth(s, [((p[0], p[1] - 1.3, p[2] + 0.12), (q[0], q[1] - 1.3, q[2] + 0.12), (q[0], q[1], q[2] + 0.1), (p[0], p[1], p[2] + 0.1)) for p, q in zip(front, front[1:])], (shade(a, 0.86),))  # the hem
    pleat = lambda p, k: (p[0] * 0.94, 0.05, p[2] * 0.94 + 0.7 * (k % 2))  # noqa: E731
    cloth(s, [(pleat(q, k + 1), pleat(p, k), (p[0] * 0.96, p[1] - 0.25, p[2] * 0.96), (q[0] * 0.96, q[1] - 0.25, q[2] * 0.96)) for k, (p, q) in enumerate(zip(rear, rear[1:]))], (shade(a, 0.9), shade(a, 0.84)), lap=0.06)
    for q in (-1, 1):
        edge = [row[-1 if q > 0 else 0] for row in grid][:4]
        foot = lambda p, k: (p[0] * 0.95 - q * 0.6 * (k % 2), 0.05, p[2] * 0.94)  # noqa: E731, B023
        walls = [(foot(p, k), foot(r, k + 1), (r[0] * 0.965, r[1] - 0.25, r[2] * 0.95), (p[0] * 0.965, p[1] - 0.25, p[2] * 0.95)) for k, (p, r) in enumerate(zip(edge, edge[1:]))]
        cloth(s, [w if q < 0 else (w[1], w[0], w[3], w[2]) for w in walls], (shade(a, 0.9), shade(a, 0.84)), lap=0.05)
        c = grid[-1][-1 if q > 0 else 0]
        s.add(bar([(c[0] - q * 1.1, 0, c[2] - 1.2), (c[0] - q * 0.5, 6, c[2] - 0.6), (c[0] + q * 0.1, c[1] + 1.2, c[2])], [0.5, 0.44, 0.36], WOOD, 7))
        for x_, z_ in ((q * 11.6, 12.1), (q * 17.0, 6.0)):
            s.beam((c[0], c[1] - 0.1, c[2] - 0.1), (x_, 0.1, z_), 0.13, HAY, 3)  # it is roped down hard
        w = (q * 8, -2)
        tube(s, [(w[0], 0, w[1]), (w[0] - q * 0.5, 11, w[1]), (w[0], 22.7, w[1])], 0.55, WOOD)
        lathe(s, (w[0], 0, w[1]), [(1.5, 0.05), (1.3, 1), (0.8, 1.5)], (lambda i, k: (IRON, IRON)[i]), 12)
        lathe(s, (w[0], 21.2, w[1]), [(1.7, 0), (1.9, 0.6), (0.8, 1.9)], (lambda i, k: (METAL, trim)[i]), 12)
    line = [front[k] for k in range(len(front))]
    tube(s, [(x, y - 0.35, z - 0.25) for x, y, z in (*line[::2], line[-1])], 0.42, WOOD)
    return s


GORES = 16


def tent_line(k):
    """The eave of a tent, gore by gore: a drawn-out star, its front lifted over the way in."""
    a = 2 * math.pi * k / GORES
    c, d = math.sin(a), math.cos(a)
    r = 1 / (abs(c / 13.4) ** 3.2 + abs(d / 10.4) ** 3.2) ** (1 / 3.2) * (0.92 if k % 2 else 1.0)
    front = max(0.0, d) ** 6
    return c * r, 9.4 + (0.9 if k % 2 else 0) + 4.6 * front, d * r


def tent(a):
    """A round caravan house in one dyed cloth, tight as a drum, over a single mast."""
    s = Shape()
    rim = [tent_line(k) for k in range(GORES)]
    line = ((1, 0.0), (0.78, 0.09), (0.55, 0.27), (0.34, 0.56), (0.21, 1.0))  # out from the mast, and how far up
    grid = [[(x * f, y + (19.0 - y) * g, z * f) for x, y, z in (*rim, rim[0])] for f, g in line[::-1]]
    swept(s, [row[::-1] for row in grid[::-1]], (a, shade(a, 0.95)))
    lathe(s, (0, 0, 0), [(3.3, 17.6), (2.2, 19.6), (0.7, 20.8), (0.5, 20.9)], shade(a, 0.78), 12)  # the cap over the smoke hole
    lathe(s, (0, 0, 0), [(0.34, 20.6), (0.3, 23.6), (0.05, 23.9)], WOOD, 7)
    foot = [(x * (0.86 if k % 2 else 0.8), 0.05, z * (0.88 if k % 2 else 0.82)) for k, (x, y, z) in enumerate(rim)]
    top = [(x * 0.9, y + 0.55, z * 0.9) for x, y, z in rim]
    for k in range(2, GORES - 2):  # the two gores either side of the front stay open
        s_ = [foot[k], foot[k + 1], top[k + 1], top[k]]
        cloth(s, [s_], ((shade(a, 0.9), shade(a, 0.85))[k % 2],), lap=0.05)
    tube(s, [(0, 0, 0), (0, 21, 0)], 0.5, WOOD)
    for q in (-1, 1):  # flaps drawn aside, and the poles of the porch
        x, y, z = tent_line(q * 2 % GORES)
        s.hull([(q * 6.6, 12.6, 8.6), (q * 8.6, 10.4, 7.8), (q * 7.4, 6, 8.6), (q * 8.4, 6, 8), (q * 7.0, 0.1, 8.6), (q * 9, 0.1, 7.6)], shade(a, 0.82))
        s.box((q * 7.7, 6, 8.4), (1.9, 0.35, 1.5), HAY)
        s.add(bar([(q * 7.0, 0, 9.4), (q * 6.8, 7, 9.7), (q * 6.6, 14.2, 9.9)], [0.42, 0.38, 0.3], WOOD, 7))
        s.beam((q * 6.6, 13.4, 9.9), (q * 11.6, 0.1, 10.3), 0.13, HAY, 3)
    tube(s, [(x, y - 0.3, z) for x, y, z in (tent_line(k % GORES) for k in range(-2, 3))], 0.36, WOOD)
    return s


# ---------------------------------------------------------------- fittings
def rug(s, x, z, w, d, a=CRIMSON, b=DEEP):
    for k, (q, c) in enumerate(((0, a), (0.7, shade(a, 0.7)), (1.1, a), (min(w, d) * 0.36, b))):
        y = 0.08 + 0.1 * k
        s.poly([(x + i * (w / 2 - q), y, z + j * (d / 2 - q)) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 1, 2, 3)], c)
    return s


def counter():
    s = Shape()
    brick(s, (-6.6, 6.6), (0.03, 3.3), (-1.0, 1.0), HONEY)
    brick(s, (-6.9, 6.9), (0.03, 0.6), (-1.2, 1.25), PLINTH)
    for x in (-5, -2.5, 0, 2.5, 5):
        niche(s, x, 0.75, 1.6, 2.2, 1.0, SHADOW, shade(HONEY, 0.86))
    s.box((0, 3.55, 0.1), (14.4, 0.5, 3.2), PALE)
    return s


def shelf():
    """A niche wall such as every bazaar has, stepped at the top. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    proud(s, (-3.8, 3.8), (0.05, 11.6), (0.02, 0.4), DEEP)
    brick(s, (-3.9, 3.9), (0.03, 2.5), (0.05, 2.3), HONEY)
    for x in (-1.9, 1.9):
        lattice(s, (x - 1.6, x + 1.6), (0.6, 2.1), 2.42, 4, 1, (shade(HONEY, 0.7), HONEY))
    for y in (2.55, 5.55, 8.55):
        s.box((0, y + 0.15, 1.3), (7.4, 0.36, 2.5), TIMBER)
    for x in (-4, 4):
        brick(s, (x - 0.4, x + 0.4), (0.03, 11.8), (0.05, 2.7), WOOD)
    brick(s, (-4.5, 4.5), (11.8, 12.6), (0.05, 2.9), WOOD)
    return s


def rack():
    """A red board under a sun, with arms for blades and shields."""
    s = Shape()
    proud(s, (-5.6, 5.6), (3, 11), (0.02, 0.45), shade(WOOD, 0.8))
    proud(s, (-6, 6), (11, 11.6), (0.02, 0.8), TIMBER)
    for y in (4.4, 8.9):
        proud(s, (-5.7, 5.7), (y, y + 0.4), (0.4, 0.95), IRON)
    for x in (-4, 0, 4):
        proud(s, (x - 0.6, x + 0.6), (8.4, 8.7), (0.9, 1.7), IRON)
    brick(s, (-5.8, 5.8), (0.03, 2.8), (0.05, 2), HONEY)
    brick(s, (-6, 6), (2.8, 3.1), (0.02, 2.3), PALE)
    return s


def pedestal():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, 0.04), (1.7, 0.7), (0.9, 1.3), (1.0, 2.2), (1.8, 3.0), (1.8, 3.4)], lambda i, k: (STONE, STONE, PALE, PALE, PALE)[i], 10)
    return s


def awning(a):
    """One heavy cloth, hung from the beam and held out on two poles, and over it the board that shows the trade."""
    s = Shape()
    xs = np.linspace(-11.6, 11.6, 8)
    sag = lambda x, t: 0.9 * math.sin(math.pi * t) + 0.55 * t * (1 - (x / 11.6) ** 2)  # noqa: E731
    swept(s, [[(x, 13.7 - 2.1 * t - sag(x, t), FRONT + 0.6 + 4.6 * t) for x in xs] for t in (0, 0.35, 0.7, 1)][::1], (a, shade(a, 0.95)), 0.2)
    cloth(s, [((p, 10.7 - sag(p, 1), 11.3), (q, 10.7 - sag(q, 1), 11.3), (q, 11.6 - sag(q, 1), 11.2), (p, 11.6 - sag(p, 1), 11.2)) for p, q in zip(xs, xs[1:])], (shade(a, 0.84),))
    for q in (-1, 1):
        s.add(bar([(q * 11.4, 0, 10.2), (q * 11.5, 6, 10.7), (q * 11.6, 12.3, 11.1)], [0.4, 0.36, 0.3], WOOD, 7))
        s.beam((q * 11.6, 11.9, 11.1), (q * 11.9, 13.9, FRONT + 0.4), 0.16, HAY, 3)
    rim = disc(3.4, (0, 17.6), 18)  # the board: planks in an iron tyre
    s.poly([(x, y, 7.5) for x, y in rim] + [(x, y, 8.15) for x, y in rim] + [(x * 0.9, (y - 17.6) * 0.9 + 17.6, 8.15) for x, y in rim] + [(x * 0.9, (y - 17.6) * 0.9 + 17.6, 7.95) for x, y in rim],
           [(r_ * 18 + (k + 1) % 18, r_ * 18 + k, r_ * 18 + 18 + k, r_ * 18 + 18 + (k + 1) % 18) for r_ in range(3) for k in range(18)] + [tuple(range(18)), tuple(range(71, 53, -1))], [IRON] * 54 + [WOOD, shade(WOOD, 0.75)])
    for x in (-2.2, 2.2):
        s.beam((x, 13.4, 7.2), (x, 15.4, 7.8), 0.4, WOOD)
    return s


def bed():
    """A low divan under a bright blanket, a rug before it and a chest at its foot."""
    s = Shape()
    rug(s, 2.4, 0.4, 6.4, 8.6)
    brick(s, (-2.6, 2.0), (0.03, 1.5), (-4.4, 4.4), WOOD)
    brick(s, (-2.4, 1.8), (1.5, 2.3), (-4.2, 4.2), PALE, 0.15)
    s.box((-0.3, 2.05, 1.45), (4.5, 0.9, 5.7), TEAL)
    brick(s, (-2.6, 2.0), (2.46, 2.56), (0.4, 1.4), SAFFRON)
    for x, c in ((-1.4, CRIMSON), (0.7, SAFFRON)):
        brick(s, (x - 0.95, x + 0.95), (2.25, 3.1), (-4, -2.6), c, 0.3)
    proud(s, (-2.8, 2.2), (0.05, 4.6), (-4.9, -4.4), WOOD)
    brick(s, (3.4, 6.2), (0.45, 2.2), (-4.2, -2.4), CLAY)
    brick(s, (3.3, 6.3), (2.2, 2.6), (-4.3, -2.3), WOOD, 0.2)
    return s


def table():
    """A low round table with cushions, and a pot that somebody has just put down."""
    s = Shape()
    s.poly([(x, 0.12, -y) for x, y in disc(4.8, sides=16)], [tuple(range(15, -1, -1))], CRIMSON)
    s.poly([(x, 0.26, -y) for x, y in disc(4.0, sides=16)], [tuple(range(16))[::-1]], DEEP)
    lathe(s, (0, 0, 0), [(1.1, 0.3), (0.5, 0.9), (0.6, 1.5), (2.2, 1.9), (2.2, 2.2)], lambda i, k: (DEEP, METAL, WOOD, METAL)[i], 10)
    for k, c in enumerate((TEAL, SAFFRON, BLUE)):
        a = math.radians(45 + 120 * k)
        lathe(s, (math.sin(a) * 3.5, 0.28, math.cos(a) * 3.5), [(1.05, 0), (1.25, 0.35), (0.85, 0.75)], c, 6)
    lathe(s, (0.3, 2.2, 0), [(0.35, 0), (0.6, 0.4), (0.45, 0.9), (0.04, 1.5)], METAL, 7)
    for x, z in ((-0.9, 0.7), (1.4, 0.6)):
        s.cylinder((x, 2.2, z), 0.2, 0.4, TEAL, 5)
    return s


# ---------------------------------------------------------------- stand-ins for goods. Each also hangs, larger, on its shop's sun
def good_sword():
    """A curved blade, point down."""
    s = Shape()
    line = [(-0.1, 0.0, 0.05), (0.5, 1.4, 0.42), (0.62, 3.0, 0.5), (0.2, 4.9, 0.4)]
    for (x0, y0, w0), (x1, y1, w1) in zip(line, line[1:]):
        s.hull([(x + a, y, z) for x, y, w in ((x0, y0, w0), (x1, y1, w1)) for a, z in ((-w, 0), (0, 0.12), (w, 0), (0, -0.12))], STEEL)
    s.box((0.1, 5.05, 0), (2.3, 0.4, 0.5), METAL)
    s.cylinder((0, 5.2, 0), 0.22, 1.4, RED, 5, roll=8)
    return s.box((-0.2, 6.75, 0), (0.6, 0.5, 0.5), METAL)


def good_shield():
    """A round sun, facing +Z; y = 0 is its lowest point."""
    s, rim, star = Shape(), disc(1.9, (0, 1.9), 12), star_line(1.45, 0.6)
    s.poly([(x, y, 0) for x, y in rim] + [(x, (y - 1.9) * 0.9 + 1.9, 0.4) for x, y in rim], [((k + 1) % 12, k, 12 + k, 12 + (k + 1) % 12) for k in range(12)] + [tuple(range(12)), tuple(range(23, 11, -1))], [METAL] * 12 + [WOOD, shade(WOOD, 0.8)])
    return s.poly([(x, y + 1.9, 0.52) for x, y in star] + [(0, 1.9, 0.95)], [((k + 1) % 16, k, 16) for k in range(16)], [(METAL, shade(METAL, 1.25))[k % 2] for k in range(16)])


def good_flask():
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.5, 0), (0.95, 0.4), (0.92, 0.95), (0.3, 1.6), (0.3, 2.1), (0.42, 2.6)], lambda i, k: (TEAL, shade(TEAL, 1.12), shade(TEAL, 1.28), PALE, METAL)[i], 7)


def good_loaf():
    """Two flat breads and a fig."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.9, 0), (1.05, 0.25), (0.8, 0.5)], HAY, 7)
    lathe(s, (0.15, 0.5, 0), [(0.75, 0), (0.88, 0.22), (0.62, 0.46)], shade(HAY, 1.12), 7)
    s.box((0.15, 1.0, 0), (1.0, 0.1, 0.18), PALE, 30)
    return s


def good_scroll():
    s = Shape().cylinder((-1.0, 0.45, 0), 0.42, 2, shade(PALE, 1.1), 6, roll=-90)
    for x in (-1.2, 1.0):
        s.box((x + 0.1, 0.45, 0), (0.22, 0.62, 0.62), METAL)
    return s.cylinder((-0.2, 0.45, 0), 0.5, 0.4, RED, 5, roll=-90)


def good_trinket():
    """An amulet: a gem in a gold crescent on a cushion."""
    s = Shape()
    brick(s, (-0.85, 0.85), (0, 0.45), (-0.6, 0.6), CRIMSON, 0.15)
    for k in range(4):
        a, b = (math.radians(30 + 75 * (k + e)) for e in (0, 1))
        s.hull([(math.sin(t) * r, 1.3 + math.cos(t) * r, q) for t in (a, b) for r in (0.62, 0.86) for q in (-0.12, 0.12)], METAL)
    return s.hull([(-0.4, 1.35, 0), (0.4, 1.35, 0), (0, 1.35, 0.3), (0, 1.35, -0.3), (0, 1.95, 0), (0, 0.75, 0)], TEAL)


def good_cloth():
    """A long robe on a bar, open at the neck."""
    s = Shape()
    s.hull([(x, y, z) for x, y in ((-0.75, 5), (0.75, 5), (-1.3, 0), (1.3, 0)) for z in (-0.22, 0.22)], BLUE)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y in ((0.5, 5), (0.9, 4.9), (1.85, 2.6), (1.2, 2.2)) for z in (-0.12, 0.12)], shade(BLUE, 1.2))
    s.poly([(x, y, 0.34) for x, y in ((-0.35, 5), (-0.35, 0), (0.35, 0), (0.35, 5))], [(0, 1, 2, 3)], SAFFRON)
    s.box((0, 3.0, 0), (2.0, 0.4, 0.95), RED)
    return s.box((0, 5.15, 0), (2.4, 0.22, 0.24), WOOD)


GOODS = dict(SWORD=(good_sword, 0.95, 6.9), SHIELD=(good_shield, 1.35, 3.8), FLASK=(good_flask, 2.1, 2.6), LOAF=(good_loaf, 2.3, 1.0), SCROLL=(good_scroll, 2.1, 0.9), TRINKET=(good_trinket, 2.3, 2.2), CLOTH=(good_cloth, 1.0, 5.2))  # maker, size on the sign, height


# ---------------------------------------------------------------- workshops and stores: the tools, and a sign on its post at the front corner
def signpost(s, draw):
    """The craft's own figure on a red disc, at head height beside the way in."""
    x, z = -14.2, 10.6
    lathe(s, (x, 0, z), [(1.3, 0.04), (1.0, 0.9), (0.4, 1.3), (0.4, 3.6)], lambda i, k: (DEEP, METAL, WOOD)[i], 10)
    one, rim = Shape(), disc(3.1, sides=14)
    one.poly([(a, b, 0) for a, b in rim] + [(a * 0.94, b * 0.94, 0.7) for a, b in rim], [((k + 1) % 14, k, 14 + k, 14 + (k + 1) % 14) for k in range(14)] + [tuple(range(14)), tuple(range(27, 13, -1))], [IRON] * 14 + [WOOD, shade(WOOD, 0.8)])
    draw(one)
    return s.add(one, (x, 6.6, z - 0.2), 12)


def mark(o, *figures, color=TIMBER):
    for f in figures:
        plate(o, f, (0.72, 1.05 if color == TIMBER else 1.25), color)


def anvil(s, x, z):
    brick(s, (x - 1.2, x + 1.2), (0.03, 2.2), (z - 1.0, z + 1.0), WOOD, 0.2)
    s.hull([(x + a, y, z + b) for a, y in ((-1.7, 2.9), (1.4, 2.9), (-1.7, 3.8), (1.4, 3.8)) for b in (-0.8, 0.8)] + [(x + 3.1, 3.7, z), (x - 0.7, 2.2, z), (x + 0.7, 2.2, z)], IRON)
    return s.box((x - 0.2, 4.0, z), (2.4, 0.3, 0.5), ORANGE)


def smith():
    """No coal: a mirror bends the noon sun into the crucible."""
    s = Shape()
    lathe(s, (-6.5, 0, -5.4), [(3.9, 0.04), (3.7, 1.2), (2.7, 1.8), (3.0, 4.2), (2.0, 4.6)], lambda i, k: (DEEP, STONE, tone(CLAY, 0.08), METAL)[i], 18)
    n = 7  # the burning mirror, bent over the crucible
    rows = [[(-6.5 + math.sin(t) * r, y, -5.4 - math.cos(t) * r) for t in np.linspace(-1.25, 1.25, n)] for r, y in ((4.4, 3), (5.3, 6), (4.9, 9), (3.4, 11.4))]
    swept(s, rows, (METAL, shade(METAL, 1.15)), 0.12)
    for t in (-1.1, 0, 1.1):
        s.beam((-6.5 + math.sin(t) * 4.8, 0.05, -5.4 - math.cos(t) * 4.8), (-6.5 + math.sin(t) * 5.5, 6, -5.4 - math.cos(t) * 5.5), 0.5, WOOD)
    anvil(s, 1.6, -1.4)
    s.hull([(1.2 + a, y - 0.55, -1.4 + b) for a, y, q in ((-1.0, 4.7, 0.65), (1.0, 4.7, 0.65), (-1.15, 5.2, 0.8), (1.15, 5.2, 0.8), (-1.15, 6.3, 0.8), (1.15, 6.3, 0.8), (-0.9, 6.7, 0.6), (0.9, 6.7, 0.6)) for b in (-q, q)], IRON)
    s.add(bar([(1.2, 6.0, -1.4), (1.2, 8.4, -1.4)], [0.24, 0.3], TIMBER, 8))
    brick(s, (5.6, 11.4), (0.03, 2.4), (-3.4, -0.6), STONE)
    brick(s, (6, 11), (2.4, 2.55), (-3.0, -1.0), TEAL)
    proud(s, (3.4, 13), (4, 10.4), (-9.2, -8.8), CRIMSON)
    for k in range(5):  # finished blades and tools on the board
        x = 4.6 + 1.8 * k
        if k % 2:
            s.beam((x, 4.8, -8.5), (x, 8.4, -8.5), 0.3, WOOD).box((x, 8.8, -8.4), (1.3, 0.8, 0.6), IRON)
        else:
            s.hull([(x - 0.4, 9.6, -8.5), (x + 0.4, 9.6, -8.5), (x, 9.6, -8.3), (x - 0.1, 9.6, -8.7), (x + 0.5, 6.5, -8.5), (x + 0.1, 4.6, -8.5)], STEEL)
    brick(s, (4, 12.6), (0.03, 3), (-8.6, -6.2), WOOD)

    def hammer(o):
        mark(o, [(-0.35, -2.2), (0.35, -2.2), (0.35, 0.6), (-0.35, 0.6)])
        mark(o, [(-1.7, 0.5), (1.2, 0.5), (1.2, 1.9), (-1.7, 1.9), (2.1, 1.2)], color=METAL)
    return signpost(s, hammer)


def carpenter():
    s = Shape()
    for x in (-8.4, 3.0):
        for q in (-1, 1):
            s.beam((x, 0.05, -2 + q * 1.8), (x, 4.2, -2 - q * 0.6), 0.55, WOOD)
    s.cylinder((-10.6, 5, -2), 1.1, 17, tone(TIMBER), 9, roll=-90)
    for x in (-10.65, 6.42):
        s.box((x, 5, -2), (0.12, 1.4, 1.4), HAY)
    saw = disc(3.0, sides=16)  # a great saw that the engine beside it turns
    one = Shape().poly([(a * (1.12 if k % 2 else 1), b * (1.12 if k % 2 else 1), q) for q in (0.12, -0.12) for k, (a, b) in enumerate(saw)], [tuple(range(15, -1, -1)), tuple(range(16, 32))] + [((k + 1) % 16, k, 16 + k, 16 + (k + 1) % 16)[::-1] for k in range(16)], [STEEL] * 18)
    one.box((0, 0, 0), (1.2, 1.2, 0.9), METAL)
    s.add(one, (-2.8, 5.6, -2), 90)
    for k in range(6):
        x = 6.5 + 1.15 * k
        s.hull([(x + a, y, z) for a in (0, 0.95) for y, z in ((0.05, -7.2), (0.05, -7.6), (9.5 + k * 1.7 % 3, -8.9), (9.5 + k * 1.7 % 3, -9.2))], tone((TIMBER, HAY)[k % 2], 0.08))
    brick(s, (6.6, 13), (2.6, 3.2), (-0.2, 3.6), TIMBER)
    for x in (7.2, 12.4):
        for z in (0.4, 3):
            brick(s, (x - 0.3, x + 0.3), (0.03, 2.6), (z - 0.3, z + 0.3), WOOD)
    s.hull([(8 + a, y, 1.6 + b) for a, y, b in ((-1, 3.2, -0.4), (1, 3.2, -0.4), (-1, 3.2, 0.4), (1, 3.2, 0.4), (-0.7, 4.1, 0), (0.4, 4.1, 0))], BLUE)
    s.add(arch(3.6, 6.5, (TIMBER, HAY), WOOD, METAL, 0.5, 0.5), (-11.6, 0.1, -8.6), 25)  # a door on order
    for k in range(3):
        s.rock((0.5 + k * 1.6, 0.25, 1.4 + k % 2), (2, 0.6, 1.8), HAY, k, 8)

    def sawing(o):
        mark(o, [(-2.2, -0.2), (1.0, -1.0), (1.0, 0.8), (-2.2, 0.4)], *([(x, -0.2 - 0.12 * k), (x + 0.6, -0.35 - 0.12 * k), (x + 0.2, -1.0 - 0.12 * k)] for k, x in enumerate(np.linspace(-2.1, 0.3, 5))))
        mark(o, [(0.9, -1.3), (2.2, -0.9), (2.2, 0.9), (0.9, 1.1)], color=METAL)
    return signpost(s, sawing)


def mason():
    s = Shape()
    cube(s, (-5, 1.6), (0.03, 1.4), (-6, 0.6), STONE, 1, 9, 0.1)
    one = Shape()  # a capital of the city, half cut
    lathe(one, (0, 0, 0), [(2.2, 0), (1.7, 3), (1.7, 3.2), (3.2, 5.6), (3.2, 6.6)], lambda i, k: (tone(PALE, 0.05), METAL, (TEAL, PALE)[k % 2], PALE)[i], 8, 22.5)
    s.add(one, (-1.7, 1.4, -2.7))
    s.hull([(-1.7 + a, y, -2.7 + b) for a, y, b in ((-3.4, 1.42, -3.3), (-0.4, 1.42, -3.3), (-3.4, 1.42, 1), (-3.4, 6.5, -3.3), (-0.8, 5.8, -3.3), (-3.4, 4.8, 0.6))], shade(STONE, 0.86))
    for x, y, z, w, h in ((5.8, 0.03, -7.4, 5, 3.4), (11.2, 0.03, -7.2, 4.6, 2.6), (6.4, 3.43, -7.4, 3.6, 2.8), (11, 0.03, -2, 4, 3), (-11.6, 0.03, -7.2, 5, 4.6)):
        cube(s, (x - w / 2, x + w / 2), (y, y + h), (z - 1.7, z + 1.7), (STONE, SAND, ROSE)[int(w * 10) % 3], 1, 2.6, 0)
    s.add(star_window(1.6), (-11.6, 2.4, -5.45))
    for x in (4.4, 12.6):  # a hoist of light poles
        tube(s, [(x, 0, 0.4), (x + (8.5 - x) * 0.3, 6, 0.4), (8.5, 10, 0.4)], 0.3, WOOD)
    s.beam((8.5, 10, 0.4), (8.5, 6.2, 0.4), 0.18, METAL, 3)
    cube(s, (7.2, 9.8), (3.8, 6.2), (-0.9, 1.7), ROSE, 1, 9, 0, under=True)
    brick(s, (-13, -8.4), (0.03, 3), (-1.6, 1.4), WOOD)
    for k in range(3):
        s.beam((-12.4 + 1.4 * k, 3.15, -0.9), (-11.8 + 1.4 * k, 3.15, 0.9), 0.35, (METAL, IRON, WOOD)[k])
    for k in range(4):
        s.rock((2.6 + k * 0.9, 0.35, 1.6 + k % 2 * 1.2), (1.2, 0.9, 1.1), tone(STONE), k, 8)

    def pick(o):
        mark(o, [(-0.3, -2.3), (0.3, -2.3), (0.3, 1.6), (-0.3, 1.6)])
        mark(o, [(0, 2.1), (0, 1.3), (1.5, 1.0), (2.4, 0.1), (1.6, 1.7)], [(0, 2.1), (0, 1.3), (-1.5, 1.0), (-2.4, 0.1), (-1.6, 1.7)], color=METAL)
    return signpost(s, pick)


def tanner():
    s = Shape()
    for x, z, c, yaw in ((-8.6, -6.6, TIMBER, 14), (-1.4, -7.8, CRIMSON, 0), (5.8, -7.4, HAY, -10)):
        one = Shape()
        for q in (-1, 1):
            tube(one, [(q * 3, 0, 0), (q * 3.3, 4.5, 0), (q * 2.4, 9.4, 0)], 0.3, WOOD)
        one.beam((-2.8, 8.8, 0), (2.8, 8.8, 0), 0.4, WOOD).beam((-3.2, 1.6, 0), (3.2, 1.6, 0), 0.4, WOOD)
        hide = [(-1.7, 7.8), (-0.5, 8.3), (0.5, 8.3), (1.7, 7.8), (2.5, 6.8), (1.7, 5), (2.4, 2.8), (0.8, 3), (0, 2.2), (-0.8, 3), (-2.4, 2.8), (-1.7, 5), (-2.5, 6.8)]
        n = len(hide)
        one.poly([(a, b, 0.12) for a, b in hide] + [(0, 5.4, 0.3)] + [(a, b, -0.12) for a, b in hide] + [(0, 5.4, 0.0)], [f for k in range(n) for f in (((k + 1) % n, k, n), (n + 1 + k, n + 1 + (k + 1) % n, 2 * n + 1))], [t for k in range(n) for t in (tone(c, 0.05), shade(c, 0.75))])
        s.add(one, (x, 0, z), yaw)
    for x, z, c in ((-8.4, 0.6, TEAL), (-2.6, -1.4, CRIMSON), (3, 0.4, SAFFRON)):  # pits of dye, round as in every desert tannery
        lathe(s, (x, 0, z), [(2.5, 0.04), (2.5, 1.9), (2.0, 2.1), (1.95, 1.7)], lambda i, k: (tone(PALE, 0.05), STONE, STONE)[i], 18)
        s.poly([(x + a, 1.78, z - b) for a, b in disc(1.95, sides=18)], [tuple(range(17, -1, -1))], c)
    brick(s, (9.4, 13.4), (0.03, 2.8), (-5, 1.6), WOOD)
    for k in range(4):
        brick(s, (9.6 + 0.1 * k, 13.2 - 0.2 * k), (2.8 + 0.5 * k, 3.3 + 0.5 * k), (-4.6 + 0.2 * k, -0.8), (TIMBER, TEAL, CRIMSON, HAY)[k])

    def hide_(o):
        mark(o, [(-1.1, 1.3), (1.1, 1.3), (1.3, -1.1), (-1.3, -1.1)], [(-0.5, 1.3), (0.5, 1.3), (0.3, 2.3), (-0.3, 2.3)], *([(q * 0.7, y), (q * 1.1, y - 0.7 * d), (q * 2.3, y + 0.9 * d), (q * 1.7, y + 1.2 * d)] for q in (-1, 1) for y, d in ((1.0, 1), (-0.8, -1))))
    return signpost(s, hide_)


def potter():
    s = Shape()
    lathe(s, (-7, 0, -5.4), [(4.8, 0.04), (4.6, 1), (4.5, 4.4), (3.3, 7.2), (1.4, 8.8), (1.0, 11), (1.4, 11.5)], lambda i, k: (DEEP, tone(CLAY, 0.08), tone((CLAY, ROSE)[k // 2 % 2], 0.06), tone(ROSE, 0.06), METAL, METAL)[i], 20)
    s.add(arch(3.6, 4.6, DEEP, PALE, METAL, 0.6, 0.6), (-6.0, 0.5, -0.95), 12)
    lathe(s, (2.6, 0, -1.6), [(1.9, 0.04), (1.7, 0.5), (0.4, 0.8), (0.4, 2.6), (1.9, 2.8), (1.9, 3.2)], lambda i, k: (DEEP, METAL, WOOD, WOOD, PALE)[i], 16)
    lathe(s, (2.6, 3.2, -1.6), [(0.8, 0), (1.35, 0.9), (1.5, 1.8), (1.2, 2.7), (0.6, 3.4), (0.85, 4.0), (0.6, 4.0), (0.4, 3.6)], lambda i, k: shade(CLAY, (1.0, 1.06)[i % 2]), 18)
    brick(s, (4.4, 6.4), (0.03, 1.9), (-1.6, 0.6), WOOD)
    for y in (2.4, 6):
        s.box((8, y, -8), (10.4, 0.4, 2.6), WOOD)
        for k in range(4):
            jar(s, 4.3 + 2.5 * k, -8, rng.uniform(0.6, 0.86), (TEAL, JAR, BLUE, PALE, CRIMSON)[(k + int(y)) % 5], y + 0.2)
    for x in (2.7, 13.3):
        brick(s, (x - 0.3, x + 0.3), (0.03, 9.6), (-9.3, -6.7), WOOD)
    for x, z, q, c in ((9.6, -1.6, 1.3, JAR), (12.6, 0.4, 1.0, BLUE), (12.4, -3.4, 1.5, SAND)):
        jar(s, x, z, q, c, 0.03)

    def pot(o):
        mark(o, [(-0.6, -2.3), (0.6, -2.3), (1.6, -0.5), (-1.6, -0.5)], [(-1.55, -0.1), (1.55, -0.1), (0.5, 1.0), (-0.5, 1.0)], [(-0.45, 1.0), (0.45, 1.0), (1.05, 2.2), (-1.05, 2.2)])
        mark(o, [(-1.7, -0.5), (1.7, -0.5), (1.7, -0.1), (-1.7, -0.1)], *([(q * 0.7, 1.6), (q * 1.9, 1.5), (q * 1.9, 1.1), (q * 0.6, 1.2)] for q in (-1, 1)), color=METAL)
    return signpost(s, pot)


def weaver():
    s = Shape()
    for x in (-8.4, 0.4):  # the loom
        tube(s, [(x, 0, -6), (x, 5, -6.3), (x, 11, -5.4)], 0.42, WOOD)
        s.beam((x, 0.3, -7.6), (x, 0.3, -2.6), 0.6, WOOD)
    for y, z in ((10.2, -5.6), (1.6, -6)):
        s.beam((-9.2, y, z), (1.2, y, z), 0.6, METAL, 6)
    n = 8
    xs = np.linspace(-7.6, -0.4, n + 1)
    rows = [[(x, y, z) for x in xs] for y, z in ((9.8, -5.3), (7.2, -5.55), (4.6, -5.7), (1.9, -5.75))]
    swept(s, rows, (DEEP, CRIMSON, CRIMSON, DEEP, DEEP, CRIMSON, CRIMSON, DEEP), 0.1)
    s.box((-4, 6, -5.1), (8.6, 0.4, 0.5), PALE)
    for k in range(6):  # bolts of finished cloth
        x, y = 5.4 + 2.6 * (k % 3), 0.9 + 1.6 * (k // 3)
        s.cylinder((x + 0.6 * (k // 3), y, -8.6), 0.82, 5.4, (TEAL, CRIMSON, SAFFRON, BLUE, PALE, ORANGE)[k], 7, pitch=90)
    s.beam((4.4, 9.8, -8.2), (13.2, 9.8, -8.2), 0.45, WOOD)
    s.rock((2.6, 0.7, 2.4), (2.4, 1.6, 2.2), STONE, 5, 12)  # what keeps the newest carpet from leaving
    s.add(bar([(2.6, 1.3, 2.4), (2.4, 8.5, 0.8)], 0.12, IRON, 5))
    cloth(s, [((x, 4.4, -8.0), (x + 2, 4.4, -7.7), (x + 2, 9.8, -8.1), (x, 9.8, -8.1)) for x in (4.9, 7.2, 9.5, 11.6)], (SAFFRON, BLUE, CRIMSON, TEAL))
    for x, z, c in ((6, 0.2, CRIMSON), (9.6, 1.2, TEAL), (12.8, -0.6, SAFFRON)):  # baskets of wool
        lathe(s, (x, 0.03, z), [(1.1, 0), (1.5, 0.6), (1.6, 1.4), (1.5, 1.7)], lambda i, k: (HAY, shade(HAY, 0.85))[(i + k) % 2], 12)
        s.rock((x, 2, z), (2.6, 1.8, 2.6), c, int(x), 9)
    lathe(s, (-11.6, 0, -1), [(1.3, 0.04), (0.4, 0.6), (0.4, 3)], WOOD, 6)  # the wheel
    ring = Shape()
    for k in range(10):
        a, b = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        ring.hull([(math.sin(t) * r, math.cos(t) * r, q) for t in (a, b) for r in (2.2, 2.6) for q in (-0.2, 0.2)], METAL if k % 2 else WOOD)
    for k in range(3):
        a = math.pi * k / 3
        ring.beam((math.sin(a) * 2.3, math.cos(a) * 2.3, 0), (-math.sin(a) * 2.3, -math.cos(a) * 2.3, 0), 0.22, WOOD, 3)
    s.add(ring, (-11.6, 4.2, -1), 35)

    def shuttle(o):
        mark(o, *([(-1.9, y), (1.9, y), (1.9, y + 0.5), (-1.9, y + 0.5)] for y in (-1.5, -0.5, 0.5, 1.5)))
        mark(o, *([(x, -1.9), (x + 0.4, -1.9), (x + 0.4, 2.3), (x, 2.3)] for x in (-1.3, -0.2, 0.9)), color=METAL)
    s = signpost(s, shuttle)
    return s


def storehouse():
    """Crates and jars from everywhere, and one crate that rides on hot air instead of a camel."""
    s = Shape()

    def crate(x, y, z, w, c, h=None):
        h = h or w
        brick(s, (x - w / 2, x + w / 2), (y, y + h), (z - w / 2, z + w / 2), c)
        for q in (-1, 1):
            proud(s, (x - w / 2 - 0.08, x + w / 2 + 0.08), (y + h * (0.5 + q * 0.36) - 0.25, y + h * (0.5 + q * 0.36) + 0.25), (z + w / 2 - 0.02, z + w / 2 + 0.2), METAL)
    for x, y, z, w, c in ((-10.4, 0.03, -7, 5.4, TIMBER), (-4.4, 0.03, -7.4, 4.8, WOOD), (-8, 5.45, -7.2, 4.4, HAY), (9.6, 0.03, -7, 5.4, WOOD), (9.2, 5.45, -7.2, 4, TIMBER), (10.8, 0.03, -0.4, 4, TIMBER)):
        crate(x, y, z, w, tone(c, 0.05))
    crate(0.6, 3.9, -2.6, 4.6, CLAY)
    for x, z, q, c in ((3.2, -8, 1.6, JAR), (-11.6, -0.6, 1.3, BLUE), (-8.6, 0.8, 1.1, SAND), (5.4, -5.6, 1.1, TEAL)):
        jar(s, x, z, q, c, 0.03)

    def box(o):
        mark(o, [(-1.7, -1.6), (1.7, -1.6), (1.7, 1.2), (-1.7, 1.2)])
        plate(o, [(-1.9, 1.1), (1.9, 1.1), (1.9, 1.9), (-1.9, 1.9)], (0.72, 1.4), METAL)
        plate(o, [(-0.3, -1.6), (0.3, -1.6), (0.3, 1.1), (-0.3, 1.1)], (1.0, 1.2), METAL)
    return signpost(s, box)


def stables():
    s = Shape()
    for x in (-12.6, -4.2, 4.2, 12.6):
        tube(s, [(x, 0, -8.6), (x, 6.6, -8.4), (x, 8.6, -7.4)], 0.42, WOOD)
        tube(s, [(x, 0, 0.4), (x, 5.4, 0.4), (x, 6.8, 1.2)], 0.42, WOOD)
        for y in (2.2, 4.4):
            s.beam((x, y, -8.4), (x, y, 0.4), 0.45, TIMBER)
    for x in (-8.4, 0, 8.4):
        for a in (-1, 1):  # chained by its corners to rings in the floor, and pulling
            for b in (-6.4, 0.2):
                s.beam((x + a * 2.6, 0.1, b - 0.3), (x + a * 1.9, 3.1, b * 0.94 - 0.2), 0.16, IRON, 3)
                brick(s, (x + a * 2.6 - 0.5, x + a * 2.6 + 0.5), (0.03, 0.3), (b - 0.8, b + 0.2), IRON)
        s.beam((x - 4, 4.7, 0.4), (x + 4, 4.7, 0.4), 0.4, TIMBER)
    brick(s, (6.6, 13), (0.03, 1.7), (3.6, 6), STONE)
    brick(s, (7, 12.6), (1.7, 1.8), (4, 5.6), SHADOW)

    def shoe(o):
        for k in range(8):
            a, b = (math.radians(-145 + 290 * (k + e) / 8) for e in (0, 1))
            mark(o, [(math.sin(t) * r, math.cos(t) * r) for t in (a, b) for r in (1.3, 2.2)], color=(TIMBER, METAL)[k % 2])
    return signpost(s, shoe)


def granary():
    s = Shape()
    for x, q, c in ((-9, 2.9, HONEY), (-0.4, 3.2, ROSE), (8.6, 2.9, SAND)):
        lathe(s, (x, 0, -5.6), [(0.7 * q, 0.04), (1.3 * q, 1.0 * q), (1.32 * q, 1.7 * q), (0.8 * q, 2.7 * q), (0.95 * q, 2.95 * q)], lambda i, k: (tone(c, 0.05), tone(shade(c, 0.88), 0.05), tone(c, 0.05), PALE)[i], 20)
        s.rock((x, 2.95 * q, -5.6), (1.6 * q, 1.6, 1.6 * q), HAY, int(q * 10), 12)
        s.add(arch(1.7, 2.4, DEEP, PALE, METAL, 0.35, 0.4), (x, 0.4, -5.6 + 1.02 * q))
    for x, z, c in ((-4.8, 0.4, SAND), (-7.4, 1.2, PALE), (-6, -0.9, HONEY), (5, 0.2, PALE), (7.4, 1.0, SAND)):
        s.hull([(x + a, y, z + b) for a, y, b in ((-1.1, 0.04, -0.9), (1.1, 0.04, -0.9), (-1.1, 0.04, 0.9), (1.1, 0.04, 0.9), (-1.3, 1.6, 0), (1.3, 1.6, 0), (0, 1.6, 1.1), (0, 1.6, -1.1), (-0.4, 2.7, 0), (0.4, 2.7, 0))], tone(c, 0.05))
        s.box((x, 2.75, z), (1.2, 0.5, 0.9), RED)
    s.beam((11.8, 0.05, 0), (11.8, 7, 0), 0.5, WOOD).beam((8.9, 6.6, 0), (14.7, 6.6, 0), 0.35, METAL)  # the scales
    for x in (9.1, 14.5):
        s.beam((x, 6.5, 0), (x, 3.8, 0), 0.12, METAL, 3)
        lathe(s, (x, 3.2, 0), [(0.4, 0), (1.3, 0.5), (1.3, 0.65)], METAL, 8)

    def wheat(o):
        mark(o, [(-0.18, -2.4), (0.18, -2.4), (0.18, 1.4), (-0.18, 1.4)], [(0, 2.5), (0.5, 1.7), (0, 1.1), (-0.5, 1.7)], *([(0, y), (q * 0.6, y + 0.9), (q * 1.4, y + 1.2), (q * 0.9, y + 0.3)] for q in (-1, 1) for y in (-1.4, -0.5, 0.4)))
    return signpost(s, wheat)


# ---------------------------------------------------------------- the shrine's ground: a forecourt under two sun pillars, and the altar indoors
def shrine_ground():
    s = footing(16.6, (-20.6, 20.6), (5, 5), 7, 8)
    for q in (-1, 1):
        cube(s, (q * 13 - 1.8, q * 13 + 1.8), (0.02, 2.2), (13.6, 17.2), PLINTH, 1, 9, 0.05)
        cube(s, (q * 13 - 1.3, q * 13 + 1.3), (2.2, 15), (14.1, 16.7), PALE, 4, 9, 0.035)
        s.hull([(q * 13 + a, 15, 15.4 + b) for a in (-0.86, 0.86) for b in (-0.86, 0.86)] + [(q * 13, 17, 15.4)], METAL)
        one = Shape().add(star_window(1.0), (0, 8, 1.1)).add(star_window(0.85), (0, 11.4, 0.98))
        s.add(one, (q * 13, 0, 15.4))
        brick(s, (q * 13 - 2.6, q * 13 + 2.6), (0.02, 1.1), (5.4, 11.6), PALE)  # still water either side of the way
        brick(s, (q * 13 - 2.1, q * 13 + 2.1), (1.1, 1.2), (5.9, 11.1), TEAL)
    m = -10.2
    lathe(s, (0, 0, m), [(5.6, 0.02), (5.6, 0.7)], PALE, 24)
    lathe(s, (0, 0.7, m), [(4.2, 0), (4.2, 0.7)], (lambda i, k: tone(STONE, 0.06)), 24)
    lathe(s, (0, 1.4, m), [(1.2, 0), (0.8, 1.4), (1.5, 1.9), (2.3, 2.5), (2.3, 2.9)], (lambda i, k: (STONE, PALE, PALE, METAL)[i]), 16)
    face = Shape()  # behind it a disc of old gold, dented, taller than a man
    for r0, r1, z0, z1, c in ((3.9, 3.5, 0.1, 0.55, METAL), (3.5, 1.4, 0.55, 0.35, GILD), (1.4, 0.02, 0.35, 0.7, GILD)):
        face.poly([(x, y, z) for r_, z in ((r0, z0), (r1, z1)) for x, y in disc(r_, sides=20)], [((k + 1) % 20, k, 20 + k, 20 + (k + 1) % 20) for k in range(20)], [tone(c, 0.09) for _ in range(20)])
    s.add(face, (0, 9.4, -18.0))
    for q in (-1, 1):
        for z in (-11.5, -6.5):
            brick(s, (q * 11 - 1.1, q * 11 + 1.1), (0.02, 1.6), (z - 2, z + 2), CRIMSON, 0.15)  # benches along the walls
    return s


# ---------------------------------------------------------------- lots
def lots():
    table = json.loads((ROOT / "assets/source/world/continent/saffron_wells.json").read_text(encoding="utf-8"))
    middle = table["centre"][0]
    for r in table["lots"]:
        r["from_middle"] = math.hypot(r["at"][0] - middle[0], r["at"][1] - middle[1])
        r["city"] = r["from_middle"] < OLD_QUARTER
    return table["lots"]


def spot(r, x, z):
    p = turn((x, 0, z), r["yaw"])
    return r["at"][0] + p[0], r["at"][1] + p[2]


def settle(r):
    """The floor stands just over the highest ground under the house and before its door; r["drop"] is how far the street lies below it."""
    w, d = r["wide"] / 2, r["deep"] / 2
    under = max(r["high"], *(ground(*spot(r, x, z)) for x in np.linspace(-w, w, 13) for z in np.linspace(-d, d, 13)))
    before = max(ground(*spot(r, x, d + z)) for x in (-5, 0, 5) for z in (1, 4, 8 if r["kind"] != "home" else 4))
    r["floor"] = max(under, min(before, under + 1.4)) + 0.4
    r["drop"] = r["floor"] - min(ground(*spot(r, x, d + z)) for x in (-5, 0, 5) for z in (0.6, 2))


HEARTHS = []  # the camps' fire decks, which are the works set's: where it last put them


def hearths():
    path = ROOT / "assets/export/world/props/city_saffron_wells_works/placements.json"
    if path.exists():
        HEARTHS[:] = [(*p["at"], p["scale"]) for p in json.loads(path.read_text(encoding="utf-8"))["placements"] if p["mesh"] == "SW_CAMP_DECK"]


def footfall(x, z):
    """What a foot finds here: the ground, or a tier of a camp's deck (its camp_deck(): 8.6 wide at the top, then 1.4 out and 1.15 down)."""
    y = ground(x, z)
    for a, top, b, q in HEARTHS:
        r = math.hypot(x - a, z - b) / q
        if r < 18.4:
            y = max(y, top - 1.15 * q * max(0, math.ceil((r - 8.6) / 1.4)))
    return y


class Lot:
    """Puts meshes on a lot in the axes of the building: x along the front, y over the floor, z towards the street, all scaled."""

    def __init__(self, kit, r, scale, half):
        self.kit, self.r, self.k = kit, r, scale
        self.shift = r["deep"] / 2 - half * scale  # the terrace reaches the front of its lot

    def put(self, mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        px, pz = spot(self.r, x * self.k, z * self.k + self.shift)
        self.kit.place(mesh, px, pz, self.r["yaw"] + yaw, y=self.r["floor"] + y * self.k, scale=round(scale * self.k, 4))

    def steps(self, edge, *xs):
        """Only where the street lies lower than one step. A flight keeps its true size, so every step can be climbed. It is no longer than
        it must be to reach the ground, or the steps of a camp's hearth."""
        if self.r["drop"] > 1.2:
            for x in xs:
                n = 0
                while n < FLIGHTS[-1]:
                    n += 1
                    under = min(footfall(*spot(self.r, x * self.k + a, edge * self.k + self.shift + RUN * n + 0.4)) for a in (-4, 0, 4))
                    if self.r["floor"] - RISE * n <= under + RISE:
                        break
                self.put(f"SH_STEPS_{next(f for f in FLIGHTS if f >= n)}", x, 0, edge, scale=1 / self.k)
        self.r["steps"] = [round(x * self.k, 2) for x in xs] if self.r["drop"] > 1.2 else []

    def stock(self, *goods):
        """Set stand-ins out in turn on the slots of the piece placed last."""
        kit = self.kit
        host = next(k for k in range(len(kit.placements) - 1, -1, -1) if "of" not in kit.placements[k])
        p = kit.placements[host]
        for n, (slot, spec) in enumerate(kit.meshes[p["mesh"]]["slots"].items()):
            what = goods[n % len(goods)]
            if what:
                kit.meshes[f"SH_GOOD_{what}"]["stand_in"] = True
                q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
                kit.place(f"SH_GOOD_{what}", q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=round(p["scale"] * LARGER.get(what, 1), 4))
                kit.placements[-1].update(of=host, slot=slot)


LARGER = dict(SHIELD=1.1)  # looks lost in its slot at its own size


def shell(lot, side_, closed=False, top=None):
    lot.put("SH_BACK")
    for q in (-1, 1):
        lot.put(f"SH_SIDE_{side_}", q * 12.6)
        if closed:
            lot.put("SH_PIER", q * 8.1, 0, FRONT - 0.7, 0 if q < 0 else 180)
    lot.put("SH_LINTEL")
    if top:
        lot.put(f"SH_TOP_{top}", 0, WALL)


SHOPS = {  # what stands inside: (mesh, x, z, yaw, goods...), and what lies on the counter
    "Weapons": ([("RACK", -6, -8, 0, "SWORD"), ("RACK", 6, -8, 0, "SWORD"), ("PEDESTAL", -9.4, -1.6, 0, "SHIELD"), ("PEDESTAL", 9.4, -1.6, 0, "SWORD")], (None,)),
    "Armour": ([("RACK", -6, -8, 0, "SHIELD"), ("RACK", 6, -8, 0, "SHIELD"), ("PEDESTAL", -9.4, -1.6, 0, "SHIELD"), ("PEDESTAL", 9.4, -1.6, 0, "CLOTH")], (None,)),
    "Potions": ([("SHELF", -6.6, -8, 0, "FLASK", "FLASK", "FLASK", None), ("SHELF", 6.6, -8, 0, None, "FLASK", "FLASK"), ("PEDESTAL", 0, -6, 0, "FLASK")], ("FLASK", None)),
    "Food": ([("SHELF", -6.6, -8, 0, "LOAF", "LOAF", None, "LOAF"), ("SHELF", 6.6, -8, 0, "LOAF", "FLASK", "LOAF", None), ("PEDESTAL", 0, -6, 0, "LOAF")], ("LOAF", "LOAF", None, "LOAF")),
    "Maps": ([("SHELF", -6.6, -8, 0, "SCROLL", "SCROLL", None), ("SHELF", 6.6, -8, 0, None, "SCROLL", "SCROLL"), ("PEDESTAL", 0, -6, 0, "SCROLL")], ("SCROLL", None)),
    "Trinkets": ([("SHELF", 0, -8, 0, "TRINKET"), ("PEDESTAL", -8.8, -6, 0, "TRINKET"), ("PEDESTAL", 8.8, -6, 0, "TRINKET"), ("PEDESTAL", -9.6, 0, 0, "TRINKET"), ("PEDESTAL", 9.6, 0, 0, "TRINKET")], ("TRINKET", None)),
    "Clothes": ([("RACK", -6, -8, 0, "CLOTH"), ("RACK", 6, -8, 0, "CLOTH"), ("PEDESTAL", -9.4, -1.6, 0, "CLOTH"), ("PEDESTAL", 9.4, -1.6, 0, "CLOTH")], (None, "TRINKET")),
    "General goods": ([("SHELF", -6.6, -8, 0, "FLASK", "LOAF", "SCROLL"), ("SHELF", 6.6, -8, 0, "LOAF", "TRINKET", "FLASK"), ("PEDESTAL", 0, -6, 0, "SHIELD")], ("SCROLL", "FLASK", None, "LOAF")),
}
SIGNS = {"Weapons": "SWORD", "Armour": "SHIELD", "Potions": "FLASK", "Food": "LOAF", "Maps": "SCROLL", "Trinkets": "TRINKET", "Clothes": "CLOTH"}


def hang_sign(lot, name, y, z, size=1.0):
    """The goods themselves, many times their size, before the shop's golden sun."""
    if name in SIGNS:
        what = SIGNS[name]
        _, q, high = GOODS[what]
        lot.put(f"SH_GOOD_{what}", 0, y - high * q * size / 2, z, scale=q * size)
    else:
        for what, x, up in (("FLASK", -1.1, -0.2), ("SCROLL", 0.5, -1.9), ("TRINKET", 1.4, 0.1)):
            lot.put(f"SH_GOOD_{what}", x * size, y + up * size, z, scale=1.05 * size)


def shop(kit, r):
    fittings, on_top = SHOPS[r["name"]]
    k = min(r["wide"] / 28, r["deep"] / 22)
    lot = Lot(kit, r, k, 11)
    lot.put("SH_FOOT")
    lot.steps(EDGE, -6 / k, 6 / k)
    if r["city"]:
        shell(lot, r["side"], False, r["design"])
        lot.put(f"SH_AWNING_{r['cloth']}")
        hang_sign(lot, r["name"], 17.6, 8.6, 0.86)
        for x in (-10.4, 10.4):
            lot.put("SH_STAR_GLOW", x, 10.6, FRONT + 0.5, scale=1.1)
        lot.put("SH_COUNTER", 0, 0, 2.6)
        inside = 1.0
    else:
        lot.put(f"SH_TENT_{r['design']}")
        hang_sign(lot, r["name"], 11.4, 10.6, 0.5)
        lot.put("SH_COUNTER", 0, 0, 5.0, scale=0.86)
        inside = 0.72  # a tent is lower at the back than a house
    lot.stock(*on_top)
    for mesh, x, z, yaw, *goods in fittings:
        if inside < 1:
            x, z = x * 0.74, z * 0.62
        lot.put(f"SH_{mesh}", x, 0, z, yaw, inside)
        lot.stock(*goods)


def home(kit, r):
    k = r["wide"] / 28
    lot = Lot(kit, r, k, 11)
    lot.put("SH_FOOT")
    d = r["design"]
    r["enter"] = False
    if d.startswith("TENT"):
        lot.steps(EDGE, 0)
        lot.put(f"SH_{d}")
        lot.put("SH_BED", -5.6, 0, -2.6, 0, 0.9)
        lot.put("SH_TABLE", 4.8, 0, 0.6, 20, 0.85)
        r["enter"] = True
    elif d.startswith("ROOM"):
        lot.steps(EDGE, 0)
        shell(lot, r["side"], True, d[5:])
        lot.put("SH_DOOR", -4.45, 0.1, 4.9, 94)
        lot.put("SH_BED", -8.2, 0, -3.4)
        lot.put("SH_SHELF", 1.6, 0, -8, 0, 0.8)
        lot.stock("FLASK", None, None, "SCROLL", None, "LOAF")
        lot.put("SH_TABLE", 5.6, 0, -1.4, 15)
        lot.put("SH_STAR_GLOW", 5.4, 11.6, 7.1, 0, 1.0)
        r["enter"] = True
    else:
        lot.steps(EDGE, {"STACK": 4.6, "DOMED": 1, "WIND": 3.4, "MIRAGE": -3.6}[d.split("_")[0]])
        lot.put(f"SH_HOME_{d}")


def guard(kit, r):
    lot = Lot(kit, r, r["wide"] / 28, 11)
    lot.put("SH_FOOT")
    lot.steps(EDGE, 0)
    shell(lot, "B", True, "GUARD")
    lot.put("SH_DOOR", -4.45, 0.1, 4.9, 94)
    lot.put("SH_RACK", 1.6, 0, -8)
    lot.stock("SWORD", "SHIELD", "SWORD")
    lot.put("SH_BED", -8.2, 0, -3.4)
    lot.put("SH_RACK", 11.6, 0, -2, -90, 0.86)
    lot.stock("SHIELD", "SWORD", "SHIELD") if r["name"] == "Armoury" else lot.stock("SHIELD", None, "SWORD")
    lot.put("SH_TABLE", 5.4, 0, -1.6, 15, 0.8)
    r["enter"] = True


def craft(kit, r):
    """Under a pavilion in the camp; in the old quarter the same tools stand in a house with an open front."""
    if r["city"]:
        lot = Lot(kit, r, min(r["wide"] / 28, r["deep"] / 22), 11)
        lot.put("SH_FOOT")
        lot.steps(EDGE, -6 / lot.k, 6 / lot.k)
        shell(lot, "B", False, "VAULT")
        inside = 1 / lot.k
    else:
        lot = Lot(kit, r, min(r["wide"] / 36, r["deep"] / 26), 13)
        lot.put("SH_FOOT_WIDE")
        lot.steps(EDGE_WIDE, -6 / lot.k, 6 / lot.k)
        lot.put(f"SH_HALL_{r['design']}")
        inside = 1.1
        lot.put("SH_STAR_GLOW", -7.0, 9.4, -1.4, scale=1.4)
    lot.put({"Smith": "SH_SMITH", "Carpenter": "SH_CARPENTER", "Mason": "SH_MASON", "Tanner": "SH_TANNER", "Potter": "SH_POTTER", "Weaver": "SH_WEAVER",
             "Storehouse": "SH_STOREHOUSE", "Stables": "SH_STABLES", "Granary": "SH_GRANARY"}[r["name"]], scale=inside)
    r["enter"] = True


def inn(kit, r):
    lot = Lot(kit, r, min(r["wide"] / 28, r["deep"] / 22), 11)
    lot.put("SH_FOOT")
    lot.steps(EDGE, 0)
    shell(lot, "A", True)
    lot.put("SH_TOP_INN", 0, WALL + 0.02, 0, scale=0.72)
    lot.put("SH_DOOR", -4.45, 0.1, 4.9, 94)
    n = 1 / lot.k  # furniture keeps its own size
    lot.put("SH_COUNTER", 8.0, 0, -2.6, -90, n)
    lot.stock("FLASK", "LOAF", None, "FLASK")
    lot.put("SH_SHELF", 11.66, 0, -2.6, -90, n)
    lot.stock("FLASK")
    for x, z, yaw in ((-8, 1.6, 10), (1.4, -4.2, 40)):
        lot.put("SH_TABLE", x, 0, z, yaw, n)
    for x in (-10, -5):
        lot.put("SH_BED", x, 0, -5.2, 0, n * 0.86)
    lot.put("SH_PEDESTAL", 4.4, 0, -7.4, 0, n)
    lot.put("SH_FIRE_GLOW", 4.4, 3.4 * n, -7.4, 0, n)
    lot.put("SH_STAR_GLOW", 0, WALL + 0.6 * 0.72, 13.3 * 0.72, 0, 0.72 * 1.6)
    r["enter"] = True


def shrine(kit, r):
    lot = Lot(kit, r, min(r["wide"] / 34, r["deep"] / 42), 21)
    lot.put("SH_SHRINE_GROUND")
    lot.steps(20.6, -6 / lot.k, 6 / lot.k)
    back_ = -8.4
    lot.put("SH_BACK", 0, 0, back_, scale=1.2)
    lot.put("SH_LINTEL", 0, 0, back_, scale=1.2)
    for q in (-1, 1):
        lot.put("SH_SIDE_A", q * 12.6 * 1.2, 0, back_, scale=1.2)
        lot.put("SH_PIER", q * 8.1 * 1.2, 0, back_ + (FRONT - 0.7) * 1.2, 0 if q < 0 else 180, 1.2)
    lot.put("SH_TOP_SHRINE", 0, WALL * 1.2, back_)
    lot.put("SH_STAR_GLOW", 0, WALL * 1.2 + 6.4, back_ - 1.9, 0, 4.5)
    lot.put("SH_FIRE_GLOW", 0, 4.32, back_ - 1.9, 0, 0.9)
    r["enter"] = True


def earth(kit, r, rows):
    """Loose stones where the steps come down, and sand banked against the walls. Nothing on a neighbour's lot."""
    def free(p):
        if any(math.hypot(p[0] - h[0], p[1] - h[2]) < 22 for h in HEARTHS):
            return False
        for q in rows:
            if q is not r:
                x, _, z = turn((p[0] - q["at"][0], 0, p[1] - q["at"][1]), -q["yaw"])
                if abs(x) < q["wide"] / 2 + 2 and abs(z) < q["deep"] / 2 + 2:
                    return False
        return True
    w, d = r["wide"] / 2, r["deep"] / 2
    for x in r["steps"] or [0]:
        out = d + 3.2
        while r["steps"] and out < d + RUN * FLIGHTS[-1] and r["floor"] - RISE * ((out - 3.2 - d) / RUN + 1) > ground(*spot(r, x, out - 3.2)):
            out += RUN
        if free(spot(r, x, out)):
            kit.place("SH_PATH", *spot(r, x, out), r["yaw"] + rng.uniform(-20, 20))
    for x, z, yaw in ((w - 0.6, rng.uniform(-0.4, 0.3) * d, 90), (0.6 - w, rng.uniform(-0.4, 0.3) * d, -90), ((w - 5) * (1 if rng.random() < 0.5 else -1), d - 0.5, 0)):
        if yaw and rng.random() < 0.6:
            continue
        if yaw == 0 and any(abs(x - q) < 11 for q in r["steps"]):
            continue
        if free(spot(r, x * 1.05, z * 1.05)):
            kit.place("SH_DRIFT", *spot(r, x, z), r["yaw"] + yaw, scale=round(rng.uniform(0.8, 1.15), 3))


CITY_HOMES = ("STACK_A", "DOMED_A", "WIND", "MIRAGE", "STACK_B", "DOMED_B")
TOPS = ("DOME", "TERRACE", "LOFT", "VAULT")


def choose(rows, kinds, key="design"):
    """Give each lot the look that its neighbours use least, so no two alike stand side by side."""
    for n, r in enumerate(rows):
        def cost(kind):
            near = [q for q in rows[:n] if q[key] == kind]
            return sum(4000 / (math.hypot(q["at"][0] - r["at"][0], q["at"][1] - r["at"][1]) ** 2) for q in near) + 0.35 * len(near)
        r[key] = min(kinds, key=lambda kind: (round(cost(kind), 6), kinds.index(kind)))


# ---------------------------------------------------------------- the set
def meshes(kit):
    plain = kit.mesh
    kit.mesh = lambda *a, **k: plain(*a, **{"smooth": 32, **k})  # round things look round; every real edge stays sharp
    kit.mesh("SH_FOOT", footing(13.4, (-10.6, EDGE)))
    kit.mesh("SH_FOOT_WIDE", footing(17.4, (-12.4, EDGE_WIDE), (5, 3), 6, 4))
    kit.mesh("SH_SHRINE_GROUND", shrine_ground())
    for n in FLIGHTS:
        kit.mesh(f"SH_STEPS_{n}", steps(n))
    kit.mesh("SH_SIDE_A", side(SAND))
    kit.mesh("SH_SIDE_B", side(ROSE))
    kit.mesh("SH_BACK", back())
    kit.mesh("SH_LINTEL", lintel())
    kit.mesh("SH_PIER", pier())
    kit.mesh("SH_DOOR", leaf())
    kit.mesh("SH_SHIMMER_GLOW", shimmer(), solid=False, anim="Pulse", effect="Glow")
    kit.mesh("SH_MIRROR", mirror(), solid=False, anim="Spin")
    kit.mesh("SH_STAR_GLOW", glass(), solid=False, anim="Pulse", effect="Lamp")
    kit.mesh("SH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")

    kit.mesh("SH_CARPET", carpet(), solid=False, anim="Hover")
    kit.mesh("SH_PATH", path(), solid=False)
    kit.mesh("SH_DRIFT", drift(), solid=False)

    kit.mesh("SH_TOP_DOME", top_dome())
    kit.mesh("SH_TOP_TERRACE", top_terrace())
    kit.mesh("SH_TOP_LOFT", top_loft())
    kit.mesh("SH_MIRAGE", double(), solid=False, anim="Hover", clear=0.3)
    kit.mesh("SH_TOP_VAULT", top_vault())
    kit.mesh("SH_TOP_GUARD", top_guard())
    kit.mesh("SH_TOP_INN", top_inn())
    kit.mesh("SH_TOP_SHRINE", top_shrine())
    kit.mesh("SH_HOME_STACK_A", home_stack("SH_HOME_STACK_A", SAND, HONEY, SAND))
    kit.mesh("SH_HOME_STACK_B", home_stack("SH_HOME_STACK_B", CLAY, ROSE, HONEY, RED))
    kit.mesh("SH_HOME_DOMED_A", home_domed("SH_HOME_DOMED_A", HONEY, SAND, SAND))
    kit.mesh("SH_HOME_DOMED_B", home_domed("SH_HOME_DOMED_B", ROSE, HONEY, HONEY, TEAL))
    kit.mesh("SH_HOME_WIND", home_wind("SH_HOME_WIND"))
    kit.mesh("SH_HOME_MIRAGE", home_mirage("SH_HOME_MIRAGE"))
    for name, (x, y, z, q) in ENGINE.items():
        kit.fit(name, "SH_MIRROR", (x, y, z), 0, q)
        kit.fit(name, "SH_STAR_GLOW", (x, y + 3.2 * q, z), 0, 1.7 * q)
    kit.fit("SH_TOP_LOFT", "SH_SHIMMER_GLOW", (0, LOFT_TOP + GAP / 2 - 1.0, -1.6))
    kit.fit("SH_TOP_LOFT", "SH_MIRAGE")
    kit.fit("SH_HOME_MIRAGE", "SH_TOP_LOFT", (0, 13.45, 0))

    for name, dye, other in (("A", CRIMSON, SAFFRON), ("B", SAFFRON, BLUE)):  # one plain cloth each
        kit.mesh(f"SH_HALL_{name}", hall(dye, IRON), solid=False)
        kit.mesh(f"SH_AWNING_{name}", awning(other), solid=False)
        kit.mesh(f"SH_TENT_{name}", tent(BLUE if name == "A" else mix(ORANGE, STONE, 0.3)), solid=False)
        kit.fit(f"SH_TENT_{name}", "SH_STAR_GLOW", (1.2, 11.4, 1.2), 0, 1.4)

    for name, make in dict(COUNTER=counter, SHELF=shelf, RACK=rack, PEDESTAL=pedestal, BED=bed, TABLE=table).items():
        kit.mesh(f"SH_{name}", make())
    for name, (make, _, _) in GOODS.items():
        kit.mesh(f"SH_GOOD_{name}", make(), solid=False)
    for make in (smith, carpenter, mason, tanner, potter, weaver, storehouse, stables, granary):
        kit.mesh(f"SH_{make.__name__.upper()}", make())
    for host, mesh, at, yaw, size in (
            ("STABLES", "CARPET", (-8.4, 3.0, -3.0), 4, 0.8), ("STABLES", "CARPET", (0, 2.7, -3.2), -6, 0.8), ("STABLES", "CARPET", (8.4, 3.2, -2.9), 9, 0.8),
            ("WEAVER", "CARPET", (2.4, 9.0, -1.6), 24, 0.95)):
        kit.fit(f"SH_{host}", f"SH_{mesh}", at, yaw, size)
    for x in range(4):
        kit.show("SH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0), (2.8, 3, 2.4))
    for y in range(3):
        for x in range(2):
            kit.show("SH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 3.5 - 1.75, 2.75 + 3 * y, 1.4), (3, 2.6, 2))
    for x in range(3):
        kit.show("SH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 3.5, 1.2), (3.6, 7.5, 1.2), kind="wall")
    kit.show("SH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 6, 3))


def glassy(kit):
    """Pictures show how clear a mesh is, too; the export does not need it."""
    draw = kit._render

    def render(folder):
        for m in kit.meshes.values():
            if m.get("clear"):
                mat = m["object"].data.materials[0].copy()
                mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1 - m["clear"]
                m["object"].data.materials[0] = mat
        draw(folder)
    kit._render = render


def main():
    kit = Set("city_saffron_wells_houses")
    meshes(kit)
    kit._material().use_backface_culling = True  # the game draws one side of a face, so the pictures must too
    glassy(kit)
    hearths()
    rows = lots()
    for r in rows:
        settle(r)
    homes = [r for r in rows if r["kind"] == "home"]
    town, camp = [r for r in homes if r["city"]], [r for r in homes if not r["city"]]
    rooms = sorted(town, key=lambda r: r["high"] - r["low"] + abs(r["drop"]))[:max(1, round(len(homes) / 6))]  # a room is easiest to reach on level ground
    choose([r for r in town if r not in rooms], CITY_HOMES)
    for n, r in enumerate(rooms):
        r.update(design=f"ROOM_{TOPS[(n + 1) % 4]}", side="AB"[n % 2])
    shops = [r for r in rows if r["kind"] == "shop"]
    choose([r for r in shops if r["city"]], TOPS)
    choose(shops, ("A", "B"), "side")
    choose(shops, ("A", "B"), "cloth")
    tents = camp + [r for r in shops if not r["city"]]
    choose(tents, ("A", "B"))
    for r in camp:
        r["design"] = f"TENT_{r['design']}"
    choose([r for r in rows if r["kind"] in ("craft", "store")], ("A", "B"))
    for r in rows:
        dict(shop=shop, home=home, guard=guard, craft=craft, store=craft, inn=inn, faith=shrine)[r["kind"]](kit, r)
    for r in rows:
        earth(kit, r, rows)
    kit.free(*kit.meshes)  # floors are worked out from the ground under each lot, and their footings go 22 studs below them
    views(kit, rows)
    kit.finish()
    if kit.args.render:  # for checking by numbers
        count = {}
        for p in kit.placements:
            count[p["mesh"]] = count.get(p["mesh"], 0) + 1
        print("COUNTS", sorted(((kit.meshes[m]["triangles"] * n, kit.meshes[m]["triangles"], n, m) for m, n in count.items()), reverse=True))
        print("UNUSED", [m for m in kit.meshes if m not in count])
        (pathlib.Path(kit.args.render) / "houses.json").write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")


def views(kit, rows):
    """Pictures from where a player stands, from inside, and from the air."""
    def look(name, r, a, b, up=5.5, y=9.0, inside=False):
        p, q = spot(r, *a), spot(r, *b)
        high = r["floor"] + up if inside else max(ground(*p) + up, r["floor"] + up - 3)
        kit.view(name, (p[0], high, p[1]), (q[0], r["floor"] + y, q[1]))
    pick = lambda test: next((r for r in rows if test(r)), rows[0])  # noqa: E731
    for name, design, at in (("home_stack", "STACK_A", (9, 25)), ("home_domed", "DOMED_B", (8, 29)), ("home_wind", "WIND", (9, 30)), ("mirage", "MIRAGE", (-5, 31)), ("tent", "TENT_A", (9, 29))):
        look(name, pick(lambda r: r.get("design") == design), at, (0, 0), 5.5, 22 if name == "mirage" else 13)
    look("shop", pick(lambda r: r["name"] == "Potions"), (6, 33), (0, 0), 5.5, 12)
    look("shop_weapons", pick(lambda r: r["name"] == "Weapons"), (6, 33), (0, 0), 5.5, 12)
    look("shop_camp", pick(lambda r: r["kind"] == "shop" and not r["city"]), (4, 30), (0, 0), 5.5, 9)
    room = pick(lambda r: str(r.get("design")).startswith("ROOM"))
    look("room_front", room, (10, 36), (0, 0), 5.5, 16)
    look("room", room, (3, 5), (-3, -8), 7, 4, True)
    look("guard", pick(lambda r: r["name"] == "Armoury"), (10, 38), (0, 0), 5.5, 20)
    i = pick(lambda r: r["kind"] == "inn")
    look("inn", i, (14, 50), (0, 0), 5.5, 22)
    look("inn_room", i, (1, 8), (1, -9), 8, 5, True)
    f = pick(lambda r: r["kind"] == "faith")
    look("shrine", f, (14, 50), (0, 0), 5.5, 20)
    look("shrine_room", f, (0, 0), (0, -18), 6, 9, True)
    for name in ("Smith", "Carpenter", "Potter", "Weaver", "Stables", "Granary"):
        look(name.lower(), pick(lambda r: r["name"] == name and not r["city"]), (-3, 30), (0, 0), 7, 8)
    look("carpets", pick(lambda r: r["name"] == "Stables"), (-5, 9), (0, -4), 7.5, 2.5, True)
    look("steep", max((r for r in rows if r["kind"] == "store"), key=lambda r: r["drop"]), (30, 40), (0, 0), 8, 2)
    mid = np.mean([r["at"] for r in rows if r["city"]], 0)
    out = np.mean([r["at"] for r in rows if not r["city"]], 0)
    kit.view("air_city", (mid[0] + 250, 430, mid[1] + 230), (mid[0], 235, mid[1]))
    kit.view("air_low", (mid[0] - 30, 285, mid[1] - 60), (mid[0] - 95, 250, mid[1] + 10))
    kit.view("air_ring", (mid[0] + 60, 330, mid[1] + 40), (mid[0] + 130, 225, mid[1] + 130))
    kit.view("air_camp", (out[0] + 130, 330, out[1] - 330), (out[0] - 10, 195, out[1] - 130))


if __name__ == "__main__":
    main()
