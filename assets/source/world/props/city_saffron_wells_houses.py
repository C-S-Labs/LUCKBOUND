"""Where Saffron Wells lives and trades: every lot of the desert city that is not its walls, landmark or streets.

Two worlds on one hill. Inside the wall, cubes and domes of adobe, whose upper floors are solid mirages: they hover over a shimmer, and
under them hangs their own reflection. Outside it, a caravan camp of swept cloth whose crowns have come loose from their tents. Both run
on sun engines: gold mirrors that turn round a star of glowing glass.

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
from sculpt_tools import ball, curve, sculpt
from sculpt_tools import tube as bar
from town_wayhaven import lathe, shade

P = TOWNS["saffron_wells"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
SAND, ROSE, HONEY, CLAY = P["WALLS"]
TEAL, SAFFRON, CRIMSON, BLUE = P["ROOFS"]
RED, ORANGE = P["ACCENT"]
PANE, PANE2 = 0xE39A3A, 0xB9661F  # a lit window that is not Neon, in the two tones of a star lattice
HAY, LEAF, JAR = 0xCFA24A, 0x6F8F4E, 0xB4623F
WALL = 16.0  # floor to ceiling in the shell
FRONT = 6.4  # the shell's front line; the terrace runs on to EDGE, where the steps begin
EDGE, EDGE_WIDE = 10.8, 12.5
OLD_QUARTER = 215  # studs from the middle: city inside it, camp outside
RISE, RUN, TREADS = 1.2, 1.5, 15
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


def parapet(s, x, y, z, high=1.7, color=SAND, band=TEAL):
    """The lip of a flat roof with a line of tiles under it."""
    return collar(s, x, z, [(0.02, y - 1.3), (0.45, y - 0.3), (0.75, y - 0.1), (0.75, y + high), (-0.35, y + high), (-0.35, y + 0.08)],
                  (band, color, color, PALE, shade(color, 0.86)))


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


ROUND = ((0.95, 0.0), (1.02, 0.09), (1.06, 0.24), (1.02, 0.41), (0.9, 0.58), (0.69, 0.75), (0.4, 0.9), (0.17, 1.0), (0.07, 1.09))


def dome(s, at, r, high, colors, sides=20, tip=True, down=False, ring=METAL):
    """A swelling dome in gores of two colours. down hangs it upside down: a mirage carries its own reflection."""
    line = ROUND[:1] + ROUND[2:] if sides > 16 else ROUND[::2]  # big ones are round enough to stand under
    rows = [(r * a, high * b) for a, b in line]
    last = len(rows) - 2
    if tip:
        rows += [(r * 0.17, high * 1.13), (r * 0.02, high * 1.44)] if sides > 10 else [(r * 0.17, high * 1.1), (r * 0.02, high * 1.42)]
    color = lambda i, k: METAL if i >= last else ring if i == 0 else shade(colors[(k // 2 if sides > 10 else k) % len(colors)], 1.1 - 0.2 * i / last)  # noqa: E731
    one = Shape()
    lathe(one, (0, 0, 0), rows, color, sides)
    if down:
        one.verts, one.faces = [(x, -y, z) for x, y, z in one.verts], [f[::-1] for f in one.faces]
    return s.add(one, at)


def star_line(r, inner=0.74):
    return [(math.sin(math.pi * k / 8) * r * (inner if k % 2 else 1), math.cos(math.pi * k / 8) * r * (inner if k % 2 else 1)) for k in range(16)]


def star_window(r, lit=True):
    """The city's own window: an eight-pointed star, sunk in a bevelled frame. Unlit ones wait for a star of glass."""
    s, out, line = Shape(), star_line(r * 1.3), star_line(r)
    pts = [(x, y, -0.1) for x, y in out] + [(x, y, 0.45) for x, y in line] + [(0, 0, 0.08)]
    faces, tones = [], []
    for k in range(16):
        j = (k + 1) % 16
        faces += [(j, k, 16 + k, 16 + j), (16 + j, 16 + k, 32)]
        tones += [PALE if k % 4 < 2 else METAL, (PANE, PANE2)[k % 2] if lit else (DEEP, shade(DEEP, 1.25))[k % 2]]
    return s.poly(pts, faces, tones)


def star_tile(r):
    """The same star laid flat on a wall, for sides and backs that few people see close by."""
    s, out, line = Shape(), star_line(r * 1.3), star_line(r)
    s.poly([(x, y, 0.12) for x, y in out], [tuple(range(15, -1, -1))], PALE)
    return s.poly([(x, y, 0.24) for x, y in line] + [(0, 0, 0.24)], [((k + 1) % 16, k, 16) for k in range(16)], [(PANE, PANE2)[k % 2] for k in range(16)])


def arch_line(w, h):
    """A desert arch: straight, then swelling, then drawn to a point."""
    half = [(0.5, 0), (0.525, 0.62), (0.47, 0.79), (0.28, 0.915), (0, 1)]
    return [(-w * x, h * y) for x, y in half] + [(w * x, h * y) for x, y in half[-2::-1]]


def arch(w, h, fill=None, frame=PALE, other=METAL, thick=0.7, out=0.7):
    """A pointed frame standing out of a wall and falling back to what fills it: one colour, or the two of a lattice."""
    s, line = Shape(), arch_line(w, h)
    edge = [(x * (1 + 2 * thick / w), y if y == 0 else y * (1 + thick * 1.1 / h)) for x, y in line]
    pts = [(x, y, 0.1) for x, y in line] + [(x, y, out) for x, y in edge] + [(x, y, -0.1) for x, y in edge]
    n = len(line)
    faces = [(q * n + n + k + 1, q * n + n + k, q * n + k, q * n + k + 1) for k in range(n - 1) for q in range(2)]
    s.poly(pts, faces, [shade(c, q) for k in range(n - 1) for c in ((other if k in (3, 4) else frame),) for q in (1, 0.88)])
    if fill:
        two = fill if isinstance(fill, tuple) else (fill, shade(fill, 0.93))
        s.poly([(x, y, 0.1) for x, y in line] + [(0, h * 0.52, 0.1)], [(k + 1, k, n) for k in range(n - 1)] + [(0, n - 1, n)], [two[k % 2] for k in range(n)])
    return s


def niche(s, x, y, w, h, z, color, rim, out=0.1):
    """A blind arch drawn on a wall that faces +Z, for places seen from afar or by the dozen."""
    for q, c, d in ((1.35, rim, out), (1, color, 2 * out)):
        s.poly([(x + a * q, y + b * (q * 0.3 + 0.7), z + d) for a, b in arch_line(w, h)], [tuple(range(8, -1, -1))], c)
    return s


def lattice(s, x, y, z, nx, ny, colors=(PANE, DEEP)):
    """A screen of diamonds before light, facing +Z."""
    s.poly([(x[0], y[0], z), (x[1], y[0], z), (x[1], y[1], z), (x[0], y[1], z)], [(0, 1, 2, 3)], colors[0])
    w, h = (x[1] - x[0]) / nx, (y[1] - y[0]) / ny
    for i in range(nx):
        for j in range(ny):
            a, b = x[0] + (i + 0.5) * w, y[0] + (j + 0.5) * h
            s.poly([(a - w * 0.43, b, z + 0.1), (a, b - h * 0.43, z + 0.1), (a + w * 0.43, b, z + 0.1), (a, b + h * 0.43, z + 0.1)], [(0, 1, 2, 3)], colors[1])
    return s


def bay(w=6.0, h=5.6, out=2.4):
    """A box of lattice hung on a wall, under a little hood; y = 0 is its sill."""
    s = Shape()
    s.hull([(x, y, z) for x in (-w / 2, w / 2) for y, z in ((0, 0), (0, out), (0.6, out))] + [(x, -1.7, 0) for x in (-w / 4, w / 4)], PALE)
    brick(s, (-w / 2 + 0.2, w / 2 - 0.2), (0.6, h), (0, out - 0.2), WOOD)
    lattice(s, (-w / 2 + 0.5, w / 2 - 0.5), (1.1, h - 0.5), out - 0.08, 4, 3)
    s.hull([(x * w, y, z) for x, y, z in ((-0.62, h, 0), (0.62, h, 0), (-0.62, h, out + 0.7), (0.62, h, out + 0.7), (-0.62, h + 0.45, out + 0.7), (0.62, h + 0.45, out + 0.7), (-0.4, h + 2, 0), (0.4, h + 2, 0))], TEAL)
    lathe(s, (w * 0.3, 0.6, out + 0.3), [(0.22, 0), (0.42, 0.35), (0.26, 0.75), (0.34, 0.9)], (TEAL), 8)
    brick(s, (0.15 - w / 2, w / 2 - 0.15), (0.35, 0.6), (out - 0.1, out + 0.75), WOOD)
    return s


def door(w=8.6, h=13.4, leaf=RED):
    """A closed door in a deep gate of its own: the tall square frame every desert house is proud of."""
    s, half, up = Shape(), w / 2 + 2.0, h + 2.4
    for x in (-half, half - 1.3):
        proud(s, (x, x + 1.3), (0, up), (0, 1.5), HONEY)
    proud(s, (-half + 1.2, half - 1.2), (up - 1.4, up + 0.02), (0, 1.45), HONEY)
    s.poly([(x, y, 0.68) for x, y in ((-half + 1.2, h * 0.55), (half - 1.2, h * 0.55), (half - 1.2, up - 1.3), (-half + 1.2, up - 1.3))], [(0, 1, 2, 3)], TEAL)
    s.add(arch(w, h, (leaf, shade(leaf, 0.9)), PALE, METAL, 0.7, 0.75), (0, 0, 0.72))
    proud(s, (-0.2, 0.2), (0.1, h * 0.86), (0.75, 1.1), METAL)
    for x in (-w * 0.25, w * 0.25):
        s.add(star_window(1.05), (x, h * 0.52, 0.8))
        proud(s, (x - 1.5, x + 1.5), (2.2, 2.8), (0.75, 1.05), METAL)
    for x in (-half + 0.65, half - 0.65):
        merlon(s, x, 0.8, up, 1.0, 1.8)
    return s


def pegs(s, xs, y, z, out=1.5, color=WOOD):
    """Roof beams that come through the wall."""
    for x in xs:
        proud(s, (x - 0.32, x + 0.32), (y - 0.32, y + 0.32), (z, z + out), color, 0.05)
    return s


def fin(s, x, z, y0, y1, out=2.4, wide=1.5, color=HONEY, tip=METAL, yaw=0.0, deep=1.6):
    """A buttress that leaves its corner and sweeps up past the roof like a horn. Its face is rounded and it has no back."""
    h, pts, faces, tones = y1 - y0, [], [], []
    line = ((0, 1.1, 1), (0.25, 0.62, 0.94), (0.5, 0.5, 0.86), (0.68, 0.42 * out, 0.76), (0.82, 0.8 * out, 0.6), (0.92, out, 0.4), (1, 0.8 * out, 0.08))
    for k, (up, q, w) in enumerate(line):
        w *= wide / 2
        pts += [(a * w, y0 + h * up, q - b) for a, b in ((-1, deep * (1 if k < 5 else 0.5)), (-1, 0.75 * w), (0, 0), (1, 0.75 * w), (1, deep * (1 if k < 5 else 0.5)))]
        if k:
            i = 5 * k - 5
            for j in range(5 if k > 3 else 4):
                faces.append((i + j, i + (j + 1) % 5, i + (j + 1) % 5 + 5, i + j + 5))
                tones.append(tip if k > 4 else shade(color, (0.93, 1.03, 1.03, 0.93, 0.8)[j] * (1 + 0.03 * (k % 2))))
    return s.add(Shape().poly(pts, faces, tones), (x, 0, z), yaw)


def jar(s, x, z, q=1.0, color=JAR, y=0.0, sides=8):
    """Thrown by hand, so round in the belly, with a gold band and a dark mouth."""
    lathe(s, (x, y, z), [(0.6 * q, 0), (1.15 * q, 0.7 * q), (1.4 * q, 1.5 * q), (1.25 * q, 2.1 * q), (0.62 * q, 2.8 * q), (0.85 * q, 3.3 * q), (0.5 * q, 3.2 * q)], lambda i, k: (color, shade(color, 1.08), METAL, shade(color, 1.05), shade(color, 0.9), DEEP)[i], sides)
    return s


def bare(s, x, y, z, high=1):
    """Where the plaster has come off and the bricks look out. Faces +Z."""
    for k, (a, b, w) in enumerate(((-1.3, 0, 1.5), (0.35, 0.05, 1.5), (-0.45, 0.75, 1.6), (1.1, 0.8, 1.1), (0.1, 1.5, 1.2))[:5 if high else 3]):
        proud(s, (x + a - w / 2, x + a + w / 2), (y + b, y + b + 0.62), (z, z + rng.uniform(0.16, 0.34)), tone((CLAY, JAR)[k % 2], 0.1), 0.07)
    return s


def drape(s, x, y, z, wide, long, a=CRIMSON, b=SAFFRON):
    """A carpet hung out over a wall top to air. y, z: the outer edge of that top."""
    w = wide / 2
    for p, q, c in ((-w, w, a), (-w * 0.72, w * 0.72, b), (-w * 0.5, w * 0.5, a)):
        d = 0.0 if c == a and p == -w else 0.1 if c == b else 0.2
        cloth(s, [((p + x, y - long + 3 * d, z + 0.35 + d), (q + x, y - long + 3 * d, z + 0.35 + d), (q + x, y + 0.2 + d, z + 0.2 + d), (p + x, y + 0.2 + d, z + 0.2 + d)),
                  ((p + x, y + 0.2 + d, z + 0.2 + d), (q + x, y + 0.2 + d, z + 0.2 + d), (q + x, y + 0.2 + d, z - 1.6), (p + x, y + 0.2 + d, z - 1.6))], (c,), 0.08)
    for k in range(5):  # its fringe
        c = x - w + wide * (k + 0.5) / 5
        cloth(s, [((c - w * 0.16, y - long, z + 0.36), (c, y - long - 0.9, z + 0.4), (c + w * 0.16, y - long, z + 0.36))], (METAL,), 0.08)
    return s


def palm(s, x, z, q=1.0):
    """A pot with blades of green."""
    brick(s, (x - 0.9 * q, x + 0.9 * q), (0, 1.5 * q), (z - 0.9 * q, z + 0.9 * q), BLUE, 0.15)
    for k in range(8):
        a = 2 * math.pi * k / 8 + x
        d, e = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
        p = [np.array((x, 1.4 * q, z)), *(np.array((x + d[0] * 1.2 * q + e[0] * w * q, 4.2 * q, z + d[1] * 1.2 * q + e[1] * w * q)) for w in (-0.45, 0.45)), np.array((x + d[0] * 2.7 * q, 4.4 * q, z + d[1] * 2.7 * q))]
        s.poly(p, [(0, 1, 2), (0, 2, 1), (1, 3, 2), (1, 2, 3)], [LEAF, shade(LEAF, 0.8), shade(LEAF, 1.15), shade(LEAF, 0.85)])
    return s


def cloth(s, quads, colors, thick=0.14):
    """Sheets seen from both sides."""
    for k, q in enumerate(quads):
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
    paving(s, x, z, nx, nz, (SAND, shade(CLAY, 1.1), HONEY, STONE))
    collar(s, x, z, [(-0.4, -1.2), (0.2, -1.0), (0.2, -0.12), (0, 0)], (METAL, SAND, PALE))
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


def steps():
    """A flight from the terrace down into the ground, however far that is: where the street is higher it simply lies inside it."""
    s, half, run, drop = Shape(), 5.0, RUN * TREADS, RISE * TREADS
    line = [(0, 0)]
    for k in range(TREADS):
        line += [(k * RUN, -RISE * (k + 1)), ((k + 1) * RUN, -RISE * (k + 1))]
    n = len(line)
    pts = [(x, y, z) for x in (-half, half) for z, y in line]
    s.poly(pts, [(k + 1, n + k + 1, n + k, k) for k in range(n - 1)], [tone((TEAL if k // 2 % 3 == 0 else CLAY) if k % 2 == 0 else (HONEY, SAND)[k // 2 % 2], 0.04) for k in range(n - 1)])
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
        proud(one, (a + 0.1, b - 0.1), (0.05, 1.3), (0.55, 0.8), DEEP)
        proud(one, (a + 0.1, b - 0.1), (13.3, 14.4), (0.55, 0.85), TEAL)
        m = (a + b) / 2
        niche(one, m, 2.6, 4.6, 8.2, 0.6, shade(color, 0.74), PALE, 0.12)
        one.add(star_tile(1.5), (m, 7, 0.86))
        bare(one, m + 5.6 * q, 9.6, 0.58, 0)
        s.add(one, (0, 0, 0), 90 * q)
    s.poly([(x, y, z) for x in (-0.6, 0.6) for y in (0.02, WALL) for z in (-9.6, FRONT)], [(0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1)], [shade(color, 0.9), PALE, shade(color, 0.9), shade(color, 0.6)])
    fin(s, 0, FRONT - 0.5, 0.02, 24.5, 2.8, 1.9)
    return s


def back():
    s = Shape()
    for q in (-1, 1):
        one, z = Shape(), 0.6
        quilt(one, (-12, z), (12, z), (0.02, 5.4, 10.6, WALL), 6, (SAND, shade(PALE, 0.94)) if q > 0 else HONEY, 0.05)
        proud(one, (-11.9, 11.9), (0.05, 1.3), (0.55, 0.9), DEEP)
        proud(one, (-11.9, 11.9), (13.3, 14.4), (0.55, 0.85), TEAL)
        for x in (-7.2, 7.2) if q > 0 else (0,):
            one.add(star_tile(1.5 if q > 0 else 2.4), (x, 11.2 if q > 0 else 8, z + 0.02))
        for x in (-3.6, 3.6) if q > 0 else (-8, 8):
            proud(one, (x - 0.6, x + 0.6), (1.3, 13.3), (0.55, 1.05), PALE if q < 0 else STONE)
        s.add(one, (0, 0, -9.2), 0 if q > 0 else 180)
    return s.poly([(x, y, z) for x in (-12, 12) for y in (0.02, WALL) for z in (-9.8, -8.6)], [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1)], SAND)


def lintel():
    """Over an open front or over a door between two piers."""
    s = Shape()
    s.box((0, 14.32, FRONT - 0.7), (23.7, 3.3, 1.2), SAND)
    lattice(s, (-11.6, 11.6), (13.2, 15.6), FRONT - 0.02, 12, 1, (TEAL, PALE))
    proud(s, (-11.8, 11.8), (15.5, 15.98), (FRONT - 0.2, FRONT + 0.6), PALE)
    proud(s, (-11.8, 11.8), (12.68, 13.2), (FRONT - 0.2, FRONT + 0.4), METAL)
    for x in (-10.2, -7.6, 7.6, 10.2):  # honeycomb corners
        s.hull([(x + a, 12.66, FRONT - 0.7 + b) for a in (-1.2, 1.2) for b in (-0.55, 0.55)] + [(x, 12.66 - (2.4 if abs(x) > 9 else 1.2), FRONT - 0.7)], PALE)
    return s


def pier():
    """Half of a closed front. It looks the same from the street and from the room, so one mesh does for both sides of the door."""
    s = Shape()
    for q in (-1, 1):
        one = Shape()
        quilt(one, (-3.75, 0.6), (3.75, 0.6), (0.02, 5, 12.6), 7, SAND, 0.06)
        proud(one, (-3.7, 3.7), (0.05, 1.3), (0.55, 0.9), DEEP)
        one.add(arch(3.6, 6.6, None, PALE, METAL, 0.55, 0.6), (0, 3.4, 0.6))
        lattice(one, (-1.75, 1.75), (3.5, 7.2), 0.72, 2, 3)
        proud(one, (q * 3.1 - 0.62, q * 3.1 + 0.62), (1.3, 12.5), (0.55, 1.1), PALE)
        s.add(one, (0, 0, 0), 0 if q > 0 else 180)
    return s.poly([(x, y, z) for x in (-3.75, 3.75) for y in (0.02, 12.6) for z in (-0.6, 0.6)], [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1)], shade(PALE, 0.95))


def leaf():
    """A door on its hinge: x runs from the origin, z is its thickness."""
    s = Shape().box((4.1, 6.1, 0), (8.1, 12.1, 0.5), RED)
    for q in (0, 180):
        one = Shape()
        for y in (2, 10):
            proud(one, (-3.9, 3.9), (y - 0.35, y + 0.35), (0.22, 0.45), METAL)
        one.add(star_window(2.1), (0, 6.1, 0.22))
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
    """Air that bends: fine lines of light that run round and through each other, for a mirage to stand on. 22 x 14, 2 high."""
    s = Shape()
    for n, (k, y, waves) in enumerate(((1.0, 0.5, 5), (0.82, 1.1, 7), (0.6, 1.6, 4))):
        thread(s, [(math.sin(t) * 11 * k, y + 0.42 * math.sin(waves * t + n), math.cos(t) * 7 * k) for t in np.linspace(n, n + 2 * math.pi * 0.97, 20)], 0.15)
    for k in range(4):  # and curls that climb from the roof to the floor above it
        a = math.pi / 4 + math.pi / 2 * k
        thread(s, [(math.sin(a) * 9 + math.sin(t * 2.2 + k) * 0.8 * (1 - t / 6), t * 0.42, math.cos(a) * 5.4 + math.cos(t * 2.2 + k) * 0.8 * (1 - t / 6)) for t in np.linspace(0, 5.4, 9)], 0.12)
    return s


def curl():
    """Two threads that wind round whatever is moving by itself. One stud in radius, three high."""
    s = Shape()
    for n in (0, 1):
        thread(s, [(math.sin(t + n * 2.6) * (1.05 - 0.05 * t), 0.4 * n + 0.32 * t, math.cos(t + n * 2.6) * (1.05 - 0.05 * t)) for t in np.linspace(0, 8.4, 19)], 0.075)
    return s


def mirror():
    """A crown of gold leaves that turns round a star of glass and throws light on it."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.1, -0.35), (2.5, 0.25)], shade(METAL, 0.85), 5)
    for k in range(5):
        a = math.radians(-96 + 48 * k)
        d, e = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
        rows = [[(d[0] * r + e[0] * w, y, d[1] * r + e[1] * w) for w in (-half, 0, half)] for r, y, half in ((2.3, 0.2, 0.55), (3.3, 2.2, 1.35), (3.5, 4.0, 1.2))]
        for p in rows:
            p[1] = (p[1][0] + d[0] * 0.35, p[1][1], p[1][2] + d[1] * 0.35)
        top = (d[0] * 3.0, 6.4, d[1] * 3.0)
        quads = [(rows[i][j + 1], rows[i][j], rows[i + 1][j], rows[i + 1][j + 1]) for i in (0, 1) for j in (0, 1)]
        cloth(s, quads + [(rows[2][1], rows[2][0], top), (rows[2][2], rows[2][1], top)], (METAL, shade(METAL, 1.14)), 0.12)
    return s


def glass():
    """The star itself, one stud in radius: in a window, over a door, at the heart of an engine."""
    line = star_line(1)
    pts = [(x, y, 0) for x, y in line] + [(0, 0, 0.42), (0, 0, -0.42)]
    return Shape().poly(pts, [f for k in range(16) for f in (((k + 1) % 16, k, 16), (k, (k + 1) % 16, 17))], LIGHT)


def fire():
    s = Shape()
    for x, z, r, h in ((0, 0, 0.9, 3.2), (0.8, 0.3, 0.55, 2), (-0.7, 0.4, 0.6, 2.3), (0.1, -0.8, 0.5, 1.7)):
        s.cylinder((x, 0, z), r, h, WARM if h < 3 else LIGHT, 5, top=0)
    return s


def stand(s, x, y, z, high=2.0):
    """The foot of a sun engine, built into the roof that carries it."""
    lathe(s, (x, y, z), [(2.0, 0), (1.5, 0.5), (0.7, 0.9), (0.6, high), (1.1, high + 0.3)], lambda i, k: (STONE, PALE, DEEP, METAL)[i], 8)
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
    s, m = Shape(), -1.6
    ceiling(s)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0))
    lathe(s, (0, 0, m), [(8.4, 1.1), (8.0, 4.6)], lambda i, k: tone((SAND, HONEY)[k // 2 % 2], 0.05), 24, 0)
    lathe(s, (0, 0, m), [(8.0, 4.5), (8.9, 4.9), (8.9, 5.6), (8.2, 5.8)], lambda i, k: (PALE, METAL, PALE)[i], 24)
    dome(s, (0, 5.7, m), 8.2, 9.2, (TEAL, shade(TEAL, 0.86)))
    for k in (-1, 0, 1):
        a = math.radians(30 * k)
        s.add(star_window(1.15), (math.sin(a) * 8.15, 2.95, m + math.cos(a) * 8.15), 30 * k)
    for x in (-10.9, 10.9):
        cube(s, (x - 1.9, x + 1.9), (1.1, 5.4), (3.0, 6.8), HONEY, 1, 9)
        dome(s, (x, 5.4, 4.9), 1.8, 2.6, (CRIMSON, shade(CRIMSON, 1.2)), 12)
        merlon(s, x, -9.6, 2.8)
    return s


def top_terrace():
    s = Shape()
    ceiling(s, color=ROSE)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 1.7, SAND, CRIMSON)
    corners(s, (-13.4, 13.4), 2.7, (-10.4, 7.2))
    cube(s, (-12, -1), (1.1, 9.4), (-9.4, 1.6), HONEY, 2, 5)
    parapet(s, (-11.9, -1.1), 9.4, (-9.3, 1.5), 0.9)
    dome(s, (-6.5, 9.5, -3.9), 4.7, 5.6, (CRIMSON, shade(CRIMSON, 1.16)), 16)
    s.add(arch(3, 6, DEEP, PALE), (-3.8, 1.1, 1.6))
    s.add(star_window(1.3), (-8.4, 5.6, 1.6))
    for x in (2.6, 12):  # a shade over the terrace
        for z in (-7.6, 4.4):
            s.beam((x, 1.1, z), (x, 8.4 if z < 0 else 7.6, z), 0.55, WOOD)
    n = 5
    xs = np.linspace(1.9, 12.7, n + 1)
    cloth(s, [((a, yb, zb), (b, yb, zb), (b, ya, za), (a, ya, za)) for (za, ya), (zb, yb) in (((-8.2, 8.7), (-1.6, 7.4)), ((-1.6, 7.4), (5.8, 7.9))) for a, b in zip(xs, xs[1:])], (SAFFRON, PALE, SAFFRON, PALE, SAFFRON))
    jar(s, 4.4, 5.2, 0.8, JAR, 1.1)
    jar(s, 10.8, -6.2, 1, BLUE, 1.1)
    for k in range(3):
        brick(s, (4 + 0.2 * k, 9.5 - 0.2 * k), (1.1 + 0.55 * k, 1.65 + 0.55 * k), (-5.4 + 0.2 * k, -1.4 - 0.2 * k), (CRIMSON, SAFFRON, TEAL)[k])
    for x in (-9.2, 9.6):
        drape(s, x, 2.8, 7.6, 3.4, 3.2, *((CRIMSON, SAFFRON) if x < 0 else (BLUE, ORANGE)))
    engine(s, "SH_TOP_TERRACE", 0.7, 1.1, 4.6, 0.72, 2.6)
    return s


def top_loft():
    """An upper floor that is only a mirage, and solid all the same. Its own reflection hangs under it, down to the shimmer."""
    s = Shape()
    ceiling(s, color=HONEY)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 0.7)
    x, z = (-11.4, 11.4), (-8.9, 5.7)
    line = [(-5.6, 3.7), (-5.6, 4.5), (-3.6, 4.5), (-3.6, 5.5), (0, 5.5), (0, 6.6)]
    collar(s, x, z, line, (TEAL, shade(PALE, 0.8), SAFFRON, shade(PALE, 0.86), PALE))
    s.poly([(a, 3.7, b) for a, b in ((-5.8, 0.1), (5.8, 0.1), (5.8, -3.3), (-5.8, -3.3))], [(3, 2, 1, 0)], METAL)
    cube(s, x, (6.6, 14.6), z, (SAND, HONEY), 2, 5.2, 0)
    parapet(s, x, 14.6, z, 1.5)
    s.add(bay(7, 5.6, 2.0), (0, 8, z[1]))
    for a in (-7.6, 7.6):
        s.add(arch(2.7, 5.2, (PANE, PANE2)), (a, 7.9, z[1]))
    for a, b, yaw in ((x[1], -1.6, 90), (x[0], -1.6, -90), (0, z[0], 180)):
        s.add(star_tile(1.7), (a, 10.6, b), yaw)
    for a in (-1, 1):  # horns, and the same horns upside down
        fin(s, a * 11.2, z[1] - 0.3, 6.4, 19, 2.2, 1.4, yaw=a * 45)
        one = Shape()
        fin(one, 0, 0, 0, 5.6, 1.4, 1.2, TEAL, METAL)
        one.verts, one.faces = [(p, -q, r) for p, q, r in one.verts], [f[::-1] for f in one.faces]
        s.add(one, (a * 11.0, 6.7, z[1] - 0.5), a * 45)
    for a, c in ((0, CRIMSON), (0.8, SAFFRON), (1.4, TEAL)):  # a carpet laid out for the evening
        s.poly([(1.2 + p * (4 - a), 14.72 + a * 0.14, 1.2 + q * (3 - a)) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 1, 2, 3)], c)
    dome(s, (-6.6, 14.8, -3.4), 3.7, 4.6, (SAFFRON, shade(SAFFRON, 0.86)), 12)
    engine(s, "SH_TOP_LOFT", 7.6, 14.7, -4.6, 0.85)
    return s


def top_vault():
    """Three tiled barrels side by side, the middle one lifted to let light in."""
    s = Shape()
    ceiling(s, color=CLAY)
    parapet(s, (-13.2, 13.2), 1.1, (-10.2, 7.0), 0.5, SAND, BLUE)
    for x, y, r, h in ((-8.7, 1.2, 4.0, 4.6), (8.7, 1.2, 4.0, 4.6), (0, 5.4, 4.5, 6.2)):
        if x == 0:
            cube(s, (-4.4, 4.4), (1.1, 5.6), (-9.6, 6.4), SAND, 1, 5, 0)
            for b in (-5.6, 2.4):
                for q in (-1, 1):
                    s.add(star_tile(1.2), (q * 4.4, 3.3, b), 90 * q)
        n, zs = 8, np.linspace(6.6, -9.8, 5)
        ring = [(x - math.cos(math.pi * k / n) * r, y + math.sin(math.pi * k / n) ** 0.8 * h) for k in range(n + 1)]
        pts = [(a, b, c) for c in zs for a, b in ring]
        s.poly(pts, [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(4) for k in range(n)],
               [tone((SAFFRON, shade(SAFFRON, 0.82))[j % 2] if x else (TEAL, shade(TEAL, 0.84))[j % 2], 0.05) for j in range(4) for k in range(n)])
        for c, q in ((zs[0], 1), (zs[-1], -1)):
            face = [(a, b, c) for a, b in ring]
            s.poly(face, [tuple(range(n + 1))[::-q]], PALE)
            if q < 0:
                s.add(star_tile(r * 0.4), (x, y + h * 0.42, c), 180)
                continue
            one = Shape()  # a raised rim round the gable
            out = [((a - x) * 1.1, (b - y) * 1.09) for a, b in ring]
            inn = [((a - x) * 0.88, (b - y) * 0.88) for a, b in ring]
            one.poly([(a, b, 0.5) for a, b in out + inn] + [(a, b, -0.6) for a, b in out], [f for k in range(n) for f in ((k + 1, k, n + 1 + k, n + 2 + k), (k, k + 1, 2 * n + 3 + k, 2 * n + 2 + k))], [t for k in range(n) for t in (PALE if k % 2 else METAL, SAND)])
            one.add(star_window(r * 0.36), (0, h * 0.42, 0.02))
            s.add(one, (x, y, c))
    for x in (-13, -4.4, 4.4, 13):
        fin(s, x, 6.6, 1.1, 9.5 if abs(x) > 9 else 13.5, 1.8, 1.2)
    engine(s, "SH_TOP_VAULT", 0, 11.4, -1.6, 0.85, 1.6)
    return s


def top_guard():
    """A watch post cut loose from its own house: it hangs over the roof and turns away the sun with a shield of gold."""
    s, m = Shape(), -1.6
    ceiling(s, color=CLAY)
    collar(s, (-13.2, 13.2), (-10.2, 7.0), [(0.1, -1.4), (1.3, 0.6), (1.3, 3.0), (0.1, 3.0), (0.1, 1.12)], (DEEP, CLAY, PALE, shade(CLAY, 0.8)))
    for x in (-13, -6.6, 0, 6.6, 13):
        for z in (-10.8, 7.6):
            merlon(s, x, z, 3.0, 1.6, 3.0, SAND)
    collar(s, (-3, 3), (m - 3, m + 3), [(1, 1.1), (0.2, 2.6)], STONE)
    s.poly([(a, 2.6, b) for a, b in ((-3.2, m + 3.2), (3.2, m + 3.2), (3.2, m - 3.2), (-3.2, m - 3.2))], [(0, 1, 2, 3)], METAL)
    lathe(s, (0, 0, m), [(1.2, 5.2), (3.8, 6.2), (5.4, 8), (5.2, 15), (7, 16.6), (7, 18.2), (6.2, 18.3)], lambda i, k: (METAL, TEAL, CLAY, tone((CLAY, ROSE)[k // 2 % 2], 0.06), PALE, shade(PALE, 0.92))[i], 16)
    lathe(s, (0, 0, m), [(6.4, 18.3), (4.4, 20.4), (3.1, 23), (1.6, 26), (0.5, 28), (0.8, 28.6), (0.05, 31)], lambda i, k: METAL if i > 3 else (CRIMSON, shade(CRIMSON, 1.22))[k // 2 % 2], 16)
    for k in range(4):
        blade(s, (0, 0, m), [(5.6, 5.0, 1.4), (10, 6.4, 1.6), (15, 7.8, 1.6), (20, 9.2, 1.2), (24, 8.2, 0.2)], 1.4, PALE, METAL, 45 + 90 * k, 5)
    for k in range(4):
        a = math.radians(90 * k)
        s.add(arch(1.8, 4.6, (PANE, PANE2), PALE, METAL, 0.45, 0.5), (math.sin(a) * 5.25, 9.6, m + math.cos(a) * 5.25), 90 * k)
    sun = Shape()  # the shield over the door
    sun.poly([(x, y, 0.6) for x, y in star_line(3.4, 0.6)] + [(0, 0, 1.5)], [((k + 1) % 16, k, 16) for k in range(16)], [(METAL, shade(METAL, 0.84))[k % 2] for k in range(16)])
    sun.poly([(x, y, 0) for x, y in disc(3, sides=10)] + [(x, y, 0.75) for x, y in disc(2.7, sides=10)], [((k + 1) % 10, k, 10 + k, 10 + (k + 1) % 10) for k in range(10)] + [tuple(range(19, 9, -1))], [CRIMSON] * 11)
    return s.add(sun, (0, 1.2, 8.4))


def top_inn():
    """Two floors of guests over the common room, drawn full size for the largest shell: an arcade, and three domes that float over it."""
    s, x, z = Shape(), (-18.7, 18.7), (-14.4, 9.9)
    ceiling(s, x, z, 1.4, ROSE)
    parapet(s, x, 1.4, z, 1.6, SAND, SAFFRON)
    corners(s, (-18.9, 18.9), 2.9, (-14.6, 10.1), 2.0, 2.8)
    cube(s, (-15.6, 15.6), (1.4, 11.4), (-12.4, 5.6), (HONEY, SAND), 2, 6, 0)
    parapet(s, (-15.6, 15.6), 11.4, (-12.4, 5.6), 1.2)
    for a in (-12, -6, 0, 6, 12):
        s.add(arch(4, 7.4, (PANE, PANE2) if a % 12 else (RED, shade(RED, 0.9))), (a, 1.5, 5.6))
    for q in (-1, 1):
        for b in (-8.6, 1.4):
            s.add(star_window(1.7), (q * 15.6, 7, b), 90 * q)
        s.add(star_window(1.7), (q * 8, 7, -12.4), 180)
        cube(s, (q * 11 - 4.2, q * 11 + 4.2), (11.4, 15.6), (-7.8, 0.6), ROSE, 1, 9)
        dome(s, (q * 11, 15.6, -3.6), 4.2, 5.4, (SAFFRON, shade(SAFFRON, 0.85)), 16)
        fin(s, q * 15.4, 5.3, 1.5, 19, 2.8, 1.8, yaw=45 * q)
    dome(s, (0, 20.2, -3.4), 6.2, 8.4, (TEAL, shade(TEAL, 0.86)), 20)
    lathe(s, (0, 0, -3.4), [(5.9, 19.2), (6.9, 19.5), (6.9, 20.1), (6, 20.3)], METAL, 24)
    dome(s, (0, 19.3, -3.4), 5.8, 4.0, (shade(TEAL, 0.7), TEAL), 16, False, True)  # the same dome, seen in hot air
    lathe(s, (0, 0, -3.4), [(4.2, 11.4), (3.4, 13)], PALE, 8)
    sign = Shape()  # a crescent moon with a star in it: rest here
    n = 9
    for k in range(n):
        a, b = (math.radians(38 + 284 * (k + e) / n) for e in (0, 1))
        w = [1.75 * math.sin(math.pi * (k + e) / n) + 0.12 for e in (0, 1)]
        sign.hull([(math.sin(t) * r, math.cos(t) * r, q) for t, v in ((a, w[0]), (b, w[1])) for r in (3.7, 3.7 - v) for q in (0, 0.7)], METAL)
    sign.beam((-3.4, -1.6, 0.2), (-3.4, -5.6, 0.2), 0.5, METAL).beam((3.4, -1.6, 0.2), (3.4, -5.6, 0.2), 0.5, METAL)
    cup(s, -13.2, 1.5, 8.0)
    return s.add(sign, (5.5, 7.9, 10.4))


def top_shrine():
    """A roof with a round eye, and over it a sun of gold and blue that no one has ever seen touch it."""
    s, x, z = Shape(), (-15.8, 15.8), (-12.2, 8.4)
    m, h = -1.9, 5.6
    for a, b in (((x[0], -h), z), ((h, x[1]), z), ((-h, h), (z[0], m - h)), ((-h, h), (m + h, z[1]))):
        cube(s, a, (0.04, 1.4), b, PALE, 1, 9, 0, under=True)
    parapet(s, x, 1.4, z, 1.8, SAND, BLUE)
    corners(s, (-16, 16), 3.1, (-12.4, 8.6), 2, 3)
    for k in range(8):
        a0, a1 = (math.radians(45 * k + q) for q in (-22.5, 22.5))
        s.hull([(math.sin(a) * r, y, m + math.cos(a) * r) for a in (a0, a1) for r, y in ((7.9, 1.3), (6.1, 1.3), (7.4, 5.6), (6.3, 5.6))], tone((SAND, HONEY)[k % 2], 0.04))
        a = math.radians(45 * k)
        s.add(star_window(1.1), (math.sin(a) * 7.12, 3.4, m + math.cos(a) * 7.12), 45 * k)
        q = math.radians(45 * k + 22.5)
        blade(s, (math.sin(q) * 7.4, 0, m + math.cos(q) * 7.4), [(1.4, 1.0, 1.6), (6, 1.2, 1.6), (11, 3.2, 1.5), (16, 5.6, 1), (20, 5.2, 0.2)] if k % 2 == 0 else [(1.4, 1.0, 1.6), (5, 1.0, 1.5), (9, 2.4, 1.3), (12.5, 4, 0.9), (15, 3.8, 0.2)], 1.5, PALE, METAL, 45 * k + 22.5, 4)
    dome(s, (0, 13.4, m), 7.4, 9.2, (SAFFRON, BLUE), 20)
    dome(s, (0, 12.6, m), 7.0, 5.6, (shade(BLUE, 0.9), shade(SAFFRON, 0.8)), 16, False, True)
    lathe(s, (0, 0, m), [(7.2, 12.4), (8.4, 12.7), (8.4, 13.2), (7.2, 13.5)], METAL, 24)
    face = Shape()  # the sun over the door
    face.poly([(a, b, 0.5) for a, b in star_line(3.6, 0.55)] + [(0, 0, 1.5)], [((k + 1) % 16, k, 16) for k in range(16)], [(METAL, shade(METAL, 0.82))[k % 2] for k in range(16)])
    return s.add(face, (0, 2.6, 9))


# ---------------------------------------------------------------- homes that stay shut
def dress(s, x, z=9.0):
    """What people leave before a house."""
    palm(s, x, z - 0.4, 1.05)
    jar(s, x + 2.9, z + 0.3, 0.8, JAR)
    return jar(s, x - 2.6, z + 0.5, 0.6, BLUE)


def home_stack(name, wall, second, roof):
    """Cubes piled as they were needed, each roof the next one's yard."""
    s = Shape()
    cube(s, (-12.6, 12.4), (0, 12.6), (-10, 5.6), wall, 3, 5)
    parapet(s, (-12.4, 12.2), 12.6, (-9.8, 5.4), 1.4)
    cube(s, (-12, 2), (12.6, 22), (-9.4, 2.6), second, 2, 5)
    parapet(s, (-11.8, 1.8), 22, (-9.2, 2.4), 1.2, SAND, CRIMSON)
    cube(s, (-11.2, -3.2), (22, 27), (-8.8, -1), wall, 1, 5)
    dome(s, (-7.2, 27, -4.9), 3.9, 5, roof, 16)
    s.add(door(leaf=RED), (4.6, 0, 5.6))
    s.add(bay(7, 6, 2.4), (-6, 14.2, 2.45))
    s.add(star_window(2.1, False), (-7, 7.2, 5.5))
    s.add(star_window(1.1), (-7.2, 24.6, -1.0))
    for x in (-10.6, -3.4):
        s.add(arch(1.9, 4, (PANE, PANE2), PALE, METAL, 0.45, 0.45), (x, 2.2, 5.5))
    for a, y, b, yaw in ((12.3, 6.5, -2, 90), (-12.5, 6.5, -2, -90), (-11.9, 17, -3, -90), (4, 7, -9.9, 180), (-5, 17, -9.3, 180), (1.9, 17, -5, 90)):
        s.add(star_tile(1.5), (a, y, b), yaw)
    for k in range(7):  # a stair from the terrace to the roof
        brick(s, (2.1, 4.9), (12.6, 14.0 + 1.15 * k), (1.4 - 1.5 * k, 2.9 - 1.5 * k), tone(PALE, 0.03))
    pegs(s, (-10.5, -7, -3.5, 0, 9.6), 11, 5.45)
    corners(s, (-12.8, 12.6), 14, (-10.2, 5.8), 1.6, 2.2, behind=False)
    near = 4.4 if name[-1] == "A" else -2.0  # the shade, drawn back where the cactus takes the sun
    for x, z in ((6.4, near), (11.8, near), (6.4, -8.6), (11.8, -8.6)):
        s.beam((x, 12.6, z), (x, 19.6, z), 0.45, WOOD)
    zs = np.linspace(-9.4, near + 1, 6)
    cloth(s, [((5.7, 19.9, b), (12.5, 19.4, b), (12.5, 19.4, a), (5.7, 19.9, a)) for a, b in zip(zs, zs[1:])], (RED, PALE))
    fin(s, -12.4, 5.4, 0, 19, 2.2, 1.7, yaw=-45)
    fin(s, 12.2, 5.4, 0, 18, 2.2, 1.7, yaw=45)
    if name[-1] == "B":
        cactus(s, 9.2, 12.6, 3.0)
    engine(s, name, -0.6, 22.1, -6.6, 0.75)
    return dress(s, -7.6)


def home_domed(name, wall, roof, side_roof):
    """One round room under a great dome, two small ones beside it, and a tall gate before them."""
    s = Shape()
    lathe(s, (1, 0, -1.8), [(9.0, 0), (8.9, 4.4), (8.75, 8.6), (8.6, 12.4)], lambda i, k: tone(wall, 0.05), 20)
    lathe(s, (1, 0, -1.8), [(8.6, 12.2), (9.5, 12.8), (9.5, 14.2), (8.8, 14.6)], lambda i, k: PALE if i else (BLUE, PALE)[k % 2], 20)
    dome(s, (1, 14.5, -1.8), 8.7, 9.8, roof, 20)
    cube(s, (-13, -5), (0, 9.4), (-9.4, 4.8), wall, 2, 5)
    parapet(s, (-12.9, -5.1), 9.4, (-9.3, 4.7), 1.1)
    for z in (-5.6, 1.2):
        if z < 0 or name[-1] == "B":
            dome(s, (-9, 9.6, z), 3.0, 3.8, side_roof, 12)
    if name[-1] == "A":
        cat(s, -9, 10.6, 5.2)
    cube(s, (8, 12.8), (0, 8), (-7.4, 3.6), shade(wall, 1.05), 2, 5)
    parapet(s, (8.1, 12.7), 8, (-7.3, 3.5), 1.0)
    cube(s, (-5.4, 7.4), (0, 17.6), (4, 6.8), PALE, 3, 4.4)
    parapet(s, (-5.2, 7.2), 17.6, (4.1, 6.7), 0.8)
    corners(s, (-5.8, 7.8), 18.4, (3.8, 7), 1.2, 2.4, behind=False)
    s.add(door(8.4, 12.6, ORANGE), (1, 0, 6.7))
    s.add(star_window(2.0, False), (-9, 5.4, 4.7))
    for a, y, b, yaw in ((12.7, 4.6, -2, 90), (-12.9, 5, -5.6, -90), (-12.9, 5, 1, -90), (-9, 5, -9.3, 180)):
        s.add(star_tile(1.4), (a, y, b), yaw)
    s.add(arch(2, 4.6, (PANE, PANE2), PALE, METAL, 0.45, 0.45), (1, 6.6, -10.65), 180)
    for x, q in ((-5.2, -1), (7.2, 1)):
        fin(s, x, 6.4, 0, 25, 2.4, 1.7, yaw=q * 40)
    engine(s, name, 10.4, 8.1, -2, 0.75)
    return dress(s, -9.4, 8.6)


def home_wind(name):
    """Lives under a wind tower: its slots catch the breeze off the desert and pour it into the rooms."""
    s = Shape()
    cube(s, (-12.4, 12.4), (0, 11.4), (-9.8, 5.2), HONEY, 2, 5)
    parapet(s, (-12.2, 12.2), 11.4, (-9.6, 5), 1.2, SAND, CRIMSON)
    cube(s, (-12, -3.2), (11.4, 25), (-7.6, 1.2), ROSE, 2, 4.4, 0.02)
    cube(s, (-12.4, -2.8), (25, 26.2), (-8, 1.6), PALE, 1, 9, 0, under=True)
    for k in range(4):  # the catcher: tall slots on every side
        one = Shape()
        for x in (-3.9, -1.3, 1.3, 3.9):
            proud(one, (x - 0.5, x + 0.5), (0, 6.6), (-0.6, 0), PALE)
        lattice(one, (-3.6, 3.6), (0, 6.6), -1.2, 3, 1, (DEEP, TEAL))
        s.add(one, (-7.6 + math.sin(math.pi * k / 2) * 4.4, 26.2, -3.2 + math.cos(math.pi * k / 2) * 4.4), 90 * k)
    for k, (q, h) in enumerate(((5.2, 1.2), (4.2, 1.2), (3, 1.2))):
        cube(s, (-7.6 - q, -7.6 + q), (32.8 + 1.2 * k, 34 + 1.2 * k), (-3.2 - q, -3.2 + q), (PALE, TEAL, PALE)[k], 1, 9, 0, under=k == 0)
    lathe(s, (-7.6, 36.4, -3.2), [(1.6, 0), (1.2, 1.4), (0.3, 2), (0.5, 2.6), (0.02, 6)], METAL, 10)
    for z0, z1 in ((-9.2, -4.8), (-4.6, -0.2), (0, 4.4)):  # three vaults over the rooms
        n = 8
        ring = [((z0 + z1) / 2 + math.cos(math.pi * k / n) * (z1 - z0) / 2, 11.5 + math.sin(math.pi * k / n) * 3.6) for k in range(n + 1)]
        xs = (12, 7, 2.4, -3) if z1 < 1.3 else (12, 6, 0, -6, -12)
        m = len(xs)
        s.poly([(x, y, z) for x in xs for z, y in ring], [(j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k) for j in range(m - 1) for k in range(n)], [tone((BLUE, shade(BLUE, 1.2))[j % 2], 0.05) for j in range(m - 1) for k in range(n)])
        s.poly([(12, y, z) for z, y in ring], [tuple(range(n, -1, -1))], PALE)
        if z1 > 1.3:
            s.poly([(-12, y, z) for z, y in ring], [tuple(range(n + 1))], PALE)
        s.add(star_tile(0.95), (12.02, 12.9, (z0 + z1) / 2), 90)
    s.add(door(leaf=CRIMSON), (3.4, 0, 5.2))
    s.add(star_window(2.1, False), (-7, 6.4, 5.1))
    s.add(bay(5, 5.4, 1.9), (-7.6, 15.4, 1.1))
    for a, y, b, yaw in ((12.3, 6, -2.4, 90), (-12.3, 6, -4, -90), (-5, 6, -9.7, 180), (5, 6, -9.7, 180), (-11.8, 18, -3.2, -90), (-7.6, 18, -7.5, 180), (-3.3, 19, -3.2, 90)):
        s.add(star_tile(1.45), (a, y, b), yaw)
    pegs(s, (-10.8, -8.2, -5.6, 10.8), 9.8, 5.1)
    fin(s, -12.2, 5.0, 0, 17, 2.2, 1.6, yaw=-45)
    fin(s, 12.2, 5.0, 0, 19, 2.4, 1.6, yaw=45)
    drape(s, 9.9, 12.7, 5.6, 2.8, 5.0)
    return dress(s, -7.4, 8.8)


def home_mirage(name):
    """The low half of a house whose upper floor went up with the hot air one noon, and stayed. SH_TOP_LOFT hangs over it."""
    s = Shape()
    cube(s, (-12.6, 12.6), (0, 13.4), (-9.9, 5.4), (ROSE, CLAY), 3, 5)
    collar(s, (-12.6, 12.6), (-9.9, 5.4), [(-0.1, 12.2), (0.5, 12.5), (0.5, 13.4)], (TEAL, PALE))
    s.add(arch(8.6, 12.2, (RED, shade(RED, 0.9)), PALE, METAL, 1.1, 1.3), (-3.6, 0, 5.4))
    proud(s, (-3.8, -3.4), (0.1, 10.4), (5.45, 5.85), METAL)
    for x in (-5.6, -1.6):
        s.add(star_window(1.0), (x, 4.6, 5.52))
    s.add(star_window(2.1, False), (6.8, 5.4, 5.3))
    for x in (2.6, 11):
        s.add(arch(1.8, 4, (PANE, PANE2), PALE, METAL, 0.45, 0.45), (x, 2.4, 5.3))
    for a, b, yaw in ((12.5, -2.4, 90), (-12.5, -2.4, -90), (-5, -9.8, 180), (5, -9.8, 180)):
        s.add(star_tile(1.5), (a, 5.6, b), yaw)
    for x, q in ((-12.4, -1), (12.4, 1)):
        fin(s, x, 5.2, 0, 16.5, 2.6, 1.8, yaw=45 * q)
    return dress(s, 7.4, 8.8)


# ---------------------------------------------------------------- small stories: things of the sun and the hot air, caught in the act
def carpet():
    """A flying carpet, awake: it ripples, and its tassels hang. 5 wide, 9 long, its middle at the origin."""
    s = Shape()
    xs, zs = np.linspace(-2.5, 2.5, 6), np.linspace(-4.5, 4.5, 11)
    h = lambda x, z: 0.42 * math.sin(z * 1.25) + 0.05 * x * x * (0.6 + 0.4 * math.sin(z)) + (0.5 * (z - 3.2) if z > 3.2 else 0)  # noqa: E731
    pts = [(x, h(x, z), z) for z in zs for x in xs]
    n = len(pts)
    pts += [(x, y - 0.2, z) for x, y, z in pts]
    def color(r_, c):
        edge = min(r_, 9 - r_, c, 4 - c)
        return CRIMSON if edge == 0 else SAFFRON if edge == 1 and (r_ + c) % 2 else (TEAL if abs(r_ - 4.5) < 2 else CRIMSON)
    faces, tones = [], []
    for a in range(10):
        for c in range(5):
            i = a * 6 + c
            faces += [(i + 6, i + 7, i + 1), (i + 6, i + 1, i), (n + i, n + i + 1, n + i + 7), (n + i, n + i + 7, n + i + 6)]
            tones += [tone(color(a, c), 0.04)] * 2 + [(ORANGE, shade(SAFFRON, 1.1))[a % 2]] * 2
    rim = [*range(5), *range(5, 60, 6), *range(65, 60, -1), *range(60, 0, -6)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        faces.append((a, b, b + n, a + n))
        tones.append(METAL)
    s.poly(pts, faces, tones)
    for x in (-2.5, 0.5, 2.5):
        for z, q in ((-4.5, -1), (4.5, 1)):
            y = h(x, z)
            s.add(bar([(x, y - 0.05, z), (x, y - 0.35, z + 0.5 * q), (x, y - 1.0, z + 0.65 * q)], [0.1, 0.17, 0.24], SAFFRON, 4))
    return s


def tilt(shape, degrees):
    """Leans a shape over towards +X."""
    c, d = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    shape.verts = [(x * c + y * d, y * c - x * d, z) for x, y, z in shape.verts]
    return shape


def teapot():
    """The inn's own: it pours by itself for whoever comes up the hill. The tea falls from the origin, 5 studs down."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.7, -2.5), (1.5, -2.1), (2.6, -1.4), (3.1, -0.3), (2.9, 0.8), (2.0, 1.7), (1.4, 2.0), (1.6, 2.25), (1.5, 2.45), (0.5, 3.1), (0.3, 3.3), (0.5, 3.7), (0.05, 4.3)],
          lambda i, k: (DEEP, METAL, TEAL, (PALE, TEAL)[k // 2 % 2], TEAL, METAL, METAL, PALE, TEAL, METAL, RED, RED)[i], 20)
    s.add(bar(curve([(2.4, -0.9, 0), (4.0, -0.4, 0), (4.5, 1.3, 0), (5.6, 2.3, 0)], 5), np.linspace(0.85, 0.32, 16), PALE, 10))
    s.add(bar(curve([(-2.2, 1.4, 0), (-3.9, 1.8, 0), (-4.2, -0.2, 0), (-2.8, -1.2, 0)], 5), 0.3, WOOD, 8))
    tilt(s, 32)
    c, d = math.cos(math.radians(32)), math.sin(math.radians(32))
    x, y = 5.6 * c + 2.3 * d, 2.3 * c - 5.6 * d
    s.verts = [(p - x, q - y, w) for p, q, w in s.verts]
    return s.add(bar(curve([(-0.15, 0.1, 0), (0.5, -0.5, 0), (0.75, -2.4, 0), (0.75, -5.2, 0)], 4), np.linspace(0.3, 0.16, 13), ORANGE, 7))


def cup(s, x, y, z, q=1.0):
    lathe(s, (x, y, z), [(1.9 * q, 0), (2.1 * q, 0.25 * q), (0.8 * q, 0.35 * q), (1.3 * q, 0.8 * q), (1.55 * q, 1.7 * q), (1.65 * q, 2.3 * q), (1.45 * q, 2.3 * q), (1.35 * q, 1.9 * q)], lambda i, k: (METAL, PALE, TEAL, TEAL, (PALE, TEAL)[k // 2 % 2], METAL, PALE)[i], 20)
    return s.poly([(x + a, y + 1.95 * q, z - b) for a, b in disc(1.4 * q, sides=20)], [tuple(range(19, -1, -1))], ORANGE)


def cat(s, x, y, z):
    """Twice the size of any cat, asleep on the warmest roof it could find, with its tail down the wall. z is the edge it hangs over."""
    fur = sculpt([ball((0, 1.7, -2.6), (3.3, 1.9, 2.1), sides=16), ball((-1.8, 1.8, -2.7), (1.9, 1.95, 2.0), sides=14), ball((2.6, 1.9, -0.7), (1.45, 1.25, 1.3), sides=14), ball((2.9, 1.5, 0.35), (0.75, 0.6, 0.6), sides=12),
                  *(Shape().hull([(2.6 + q * 0.8 + a, 2.5, -0.9 + b) for a in (-0.55, 0.55) for b in (-0.3, 0.3)] + [(2.6 + q * 1.15, 4.0, -0.9)], 0) for q in (-1, 1)),
                  *(bar([(a, 1.1, -1.6), (a, 0.75, 0.2), (a + 0.1, -0.3, 0.6)], [0.6, 0.55, 0.5], 0, 8) for a in (0.6, 4.0)),
                  bar(curve([(-3.6, 1.2, -2.4), (-4.2, 0.9, -0.2), (-4.0, -0.4, 0.75), (-3.8, -2.6, 0.75), (-3.0, -3.6, 0.8), (-2.3, -3.0, 0.8)], 5), 0.45, 0, 8)],
                 lambda p, n: PALE if (p[0] > 2.1 and p[2] > 0.25 and p[1] < 1.9) or p[1] < -3.0 else shade(CRIMSON, 0.9) if p[1] > 1.4 and math.sin(p[0] * 3.1) > 0.62 and p[2] < 0 else shade(ORANGE, 1.0 + 0.1 * n[1]), 0.3, 6, 660)
    for q in (-1, 1):  # eyes shut, and quite happy
        fur.add(bar([(2.9 + q * 0.75, 2.0, 0.42), (2.9 + q * 0.5, 1.85, 0.56), (2.9 + q * 0.25, 2.0, 0.52)], 0.09, DEEP, 4))
    fur.add(ball((2.9, 1.65, 0.98), (0.2, 0.15, 0.12), sides=6))
    fur.colors = [c or DEEP for c in fur.colors]
    return s.add(fur, (x, y, z))


def cactus(s, x, y, z):
    """The household cactus, up on the roof for its health, in the owner's hat and sun glasses."""
    ribs = lambda i, k: shade(LEAF, (0.86, 1.08)[k % 2])  # noqa: E731
    lathe(s, (x, y, z), [(1.0, 0), (1.5, 1.2), (1.7, 1.3), (1.6, 1.6)], lambda i, k: (JAR, METAL, METAL)[i], 14)
    lathe(s, (x, y + 1.5, z), [(0.9, 0), (1.35, 1.2), (1.4, 2.8), (1.15, 4.1), (0.6, 4.8), (0.05, 5.0)], ribs, 12, step=0.84)
    for q, h in ((-1, 2.0), (1, 1.4)):
        s.add(bar(curve([(x + q * 1.0, y + 1.5 + h, z), (x + q * 2.2, y + 1.6 + h, z), (x + q * 2.5, y + 2.6 + h, z), (x + q * 2.4, y + 3.9 + h, z)], 3), [0.5] * 8 + [0.42, 0.2], LEAF, 7))
        for k in range(5):  # a flower on each hand
            a = 2 * math.pi * k / 5
            s.hull([(x + q * 2.4 + math.sin(a) * r_, y + 3.8 + h + r_ * 0.7, z + math.cos(a) * r_ + b) for r_ in (0.1, 0.62) for b in (-0.12, 0.12)] + [(x + q * 2.4, y + 3.7 + h, z)], RED)
    lathe(s, (x, y + 5.75, z), [(2.5, 0.25), (2.6, 0.1), (1.2, 0.35), (1.15, 1.2), (0.8, 1.7), (0.1, 1.8)], lambda i, k: (HAY, HAY, CRIMSON, HAY, HAY)[i], 16)
    for q in (-1, 1):
        for r_, d, c in ((0.62, 0.0, METAL), (0.46, 0.09, DEEP)):
            s.poly([(x + q * 0.66 + a, y + 4.95 + b, z + 1.42 + d) for a, b in star_line(r_ * 1.15, 0.72)] + [(x + q * 0.66 + a, y + 4.95 + b, z + 1.1) for a, b in star_line(r_ * 1.15, 0.72)], [tuple(range(15, -1, -1))] + [((k + 1) % 16, k, 16 + k, 16 + (k + 1) % 16)[::-1] for k in range(16)], c)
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
    tuft(s, -4.6, -1.8, 0.8, SAFFRON)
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
    return tuft(s, 2.2, 2.4, 0.9, RED)


# ---------------------------------------------------------------- the camp: cloth on bent poles
def swept(s, grid, colors, thick=0.18):
    """A sheet through a grid of points, seen from both sides. A column is one stripe."""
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
                tones += [shade(t, 1 + 0.05 * (r % 2)), shade(t, 0.82)]
    return s.poly(pts, faces, tones)


def finial(s, x, y, z, flag=RED, q=1.0):
    lathe(s, (x, y, z), [(0.35 * q, 0), (1.0 * q, 0.7 * q), (0.05 * q, 4.4 * q)], METAL, 5)
    return cloth(s, [((x, y + 3.6 * q, z), (x, y + 1.9 * q, z), (x + 4.6 * q, y + 2.2 * q, z - 0.8 * q))], (flag,), 0.1)


HALL_X, HALL_Z, MASTS = 17.2, (-12.2, 12.2), ((-8, -2), (8, -2))


def hall_roof(x, z):
    """How high the cloth hangs: two peaks, a front lifted in the middle, and corners drawn out low."""
    front = max(0.0, (z + 2) / 14.2)
    low = 10.6 + 4.4 * front * (1 - (abs(x) / HALL_X) ** 2) + 1.4 * (abs(x) / HALL_X) ** 4
    k = max((1 - min(1, math.hypot((x - a) * 1.05, z - b) / 11.5)) ** 1.9 for a, b in MASTS)
    return low + (22.5 - low) * k


def hall(a, b, trim):
    """A great open pavilion for a craft or a store: two masts, a front arch, and walls of cloth behind."""
    s = Shape()
    xs, zs = (-17.2, -14, -11, -8, -5, -1.8, 1.8, 5, 8, 11, 14, 17.2), (-12.2, -7, -2, 1.6, 6, 12.2)
    grid = [[(x * (1 + 0.05 * abs(z / 12.2) ** 3 * (abs(x) > 15)), hall_roof(x, z), z * (1 + 0.09 * abs(x / 17.2) ** 4)) for x in xs] for z in zs]
    swept(s, grid, (a, b))
    front, rear = grid[-1], grid[0]
    cloth(s, [((*p[:2], p[2] + 0.1), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 2.1, p[2] + 0.25), (*q[:2], q[2] + 0.1)) for p, q in zip(front, front[1:])], (trim, METAL))  # a fringe of points
    pleat = lambda p, k: (p[0] * 0.94, 0.05, p[2] * 0.94 + 0.7 * (k % 2))  # noqa: E731
    cloth(s, [(pleat(q, k + 1), pleat(p, k), (p[0] * 0.96, p[1] - 0.25, p[2] * 0.96), (q[0] * 0.96, q[1] - 0.25, q[2] * 0.96)) for k, (p, q) in enumerate(zip(rear, rear[1:]))], (b, shade(a, 0.92)))
    for q in (-1, 1):
        edge = [row[-1 if q > 0 else 0] for row in grid][:4]
        foot = lambda p, k: (p[0] * 0.95 - q * 0.6 * (k % 2), 0.05, p[2] * 0.94)  # noqa: E731, B023
        walls = [(foot(p, k), foot(r, k + 1), (r[0] * 0.965, r[1] - 0.25, r[2] * 0.95), (p[0] * 0.965, p[1] - 0.25, p[2] * 0.95)) for k, (p, r) in enumerate(zip(edge, edge[1:]))]
        cloth(s, [w if q < 0 else (w[1], w[0], w[3], w[2]) for w in walls], (shade(a, 0.92), b))
        c = grid[-1][-1 if q > 0 else 0]
        blade(s, (c[0] - q * 0.4, 0, c[2] - 0.6), [(0, 0.7, 1.5), (4.5, 0.5, 1.25), (9, 0.6, 1.05), (13, 1.1, 0.85), (16.4, 1.9, 0.6), (19, 2.8, 0.15)], 1.3, HONEY, METAL, 40 * q, 6)
        w = (q * 8, -2)
        tube(s, [(w[0], 0, w[1]), (w[0] - q * 0.5, 11, w[1]), (w[0], 22.7, w[1])], 0.55, WOOD)
        lathe(s, (w[0], 0, w[1]), [(1.5, 0.05), (1.3, 1), (0.8, 1.5)], (lambda i, k: (DEEP, METAL)[i]), 12)
        lathe(s, (w[0], 21.2, w[1]), [(1.7, 0), (1.9, 0.6), (0.8, 1.9)], (lambda i, k: (METAL, trim)[i]), 12)
        finial(s, w[0], 23, w[1], trim, 1.1)
    line = [front[k] for k in range(len(front))]
    tube(s, [(x, y - 0.35, z - 0.25) for x, y, z in (*line[::2], line[-1])], 0.42, WOOD)
    one = Shape()  # the crest that says a caravan is home
    one.poly([(x, y, 0.4) for x, y in star_line(2.5, 0.6)] + [(0, 0, 1.0)], [((k + 1) % 16, k, 16) for k in range(16)], [(METAL, shade(METAL, 0.84))[k % 2] for k in range(16)])
    one.poly([(x, y, 0.4) for x, y in star_line(2.5, 0.6)], [tuple(range(16))], CRIMSON)
    return s.add(one, (0, 16.2, 12.2))


GORES = 16


def tent_line(k):
    """The eave of a tent, gore by gore: a drawn-out star, its front lifted over the way in."""
    a = 2 * math.pi * k / GORES
    c, d = math.sin(a), math.cos(a)
    r = 1 / (abs(c / 13.4) ** 3.2 + abs(d / 10.4) ** 3.2) ** (1 / 3.2) * (0.92 if k % 2 else 1.0)
    front = max(0.0, d) ** 6
    return c * r, 9.4 + (0.9 if k % 2 else 0) + 4.6 * front, d * r


def tent(a, b, trim):
    """A round caravan house. Its crown has let go of the rest and floats over a band of light."""
    s = Shape()
    rim = [tent_line(k) for k in range(GORES)]
    line = ((1, 0.0), (0.78, 0.09), (0.55, 0.27), (0.34, 0.56), (0.21, 1.0))  # out from the mast, and how far up
    grid = [[(x * f, y + (20.5 - y) * g, z * f) for x, y, z in (*rim, rim[0])] for f, g in line[::-1]]
    swept(s, [row[::-1] for row in grid[::-1]], (a, b))
    lathe(s, (0, 0, 0), [(2.2, 20.2), (3.0, 20.6), (3.0, 21.2), (0.5, 21.4)], (lambda i, k: (METAL, PALE, DEEP)[i]), 12)
    lathe(s, (0, 0, 0), [(1.2, 23.3), (4.0, 23.1), (3.9, 23.6), (2.0, 26), (0.9, 29.4), (0.25, 33)], lambda i, k: DEEP if i == 0 else METAL if i == 1 else (trim, b)[k // 2 % 2], 12)
    finial(s, 0, 32.4, 0, trim, 0.9)
    foot = [(x * (0.86 if k % 2 else 0.8), 0.05, z * (0.88 if k % 2 else 0.82)) for k, (x, y, z) in enumerate(rim)]
    top = [(x * 0.9, y + 0.55, z * 0.9) for x, y, z in rim]
    for k in range(2, GORES - 2):  # the two gores either side of the front stay open
        s_ = [foot[k], foot[k + 1], top[k + 1], top[k]]
        cloth(s, [s_], ((shade(b, 0.96), shade(a, 0.94))[k % 2],))
        mid = [tuple(np.array(p) * (1 - t) + np.array(q) * t) for p, q, t in ((s_[0], s_[3], 0.42), (s_[1], s_[2], 0.42), (s_[1], s_[2], 0.58), (s_[0], s_[3], 0.58))]
        if k % 2:
            cloth(s, [[(x * 1.03, y, z * 1.03) for x, y, z in mid]], (trim,), 0.1)
    tube(s, [(0, 0, 0), (0, 21, 0)], 0.5, WOOD)
    for q in (-1, 1):  # flaps drawn aside, and the poles of the porch
        x, y, z = tent_line(q * 2 % GORES)
        s.hull([(q * 6.6, 12.6, 8.6), (q * 8.6, 10.4, 7.8), (q * 7.4, 6, 8.6), (q * 8.4, 6, 8), (q * 7.0, 0.1, 8.6), (q * 9, 0.1, 7.6)], trim)
        s.box((q * 7.7, 6, 8.4), (1.9, 0.5, 1.5), METAL)
        blade(s, (q * 6.4, 0, 9.0), [(0, 0.6, 1), (6, 0.2, 0.9), (11, 0.6, 0.8), (14, 1.8, 0.7), (17, 2.8, 0.2)], 1.0, WOOD, METAL, 25 * q, 5)
    tube(s, [(x, y - 0.3, z) for x, y, z in (tent_line(k % GORES) for k in range(-2, 3))], 0.36, WOOD)
    one = Shape()
    one.poly([(x, y, 0) for x, y in star_line(2.2, 0.66)] + [(x * 0.94, y * 0.94, 0.5) for x, y in star_line(2.2, 0.66)], [((k + 1) % 16, k, 16 + k, 16 + (k + 1) % 16) for k in range(16)] + [tuple(range(31, 15, -1)), tuple(range(16))], [METAL] * 17 + [DEEP])
    return s.add(one, (0, 15.6, 10.4))


# ---------------------------------------------------------------- fittings
def rug(s, x, z, w, d, a=CRIMSON, b=SAFFRON):
    for k, (q, c) in enumerate(((0, a), (0.7, b), (1.2, a), (min(w, d) * 0.36, TEAL))):
        y = 0.08 + 0.1 * k
        s.poly([(x + i * (w / 2 - q), y, z + j * (d / 2 - q)) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 1, 2, 3)], c)
    return s


def counter():
    s = Shape()
    brick(s, (-6.6, 6.6), (0.03, 3.3), (-1.0, 1.0), HONEY)
    brick(s, (-6.9, 6.9), (0.03, 0.6), (-1.2, 1.25), DEEP)
    for x in (-5, -2.5, 0, 2.5, 5):
        niche(s, x, 0.75, 1.6, 2.2, 1.0, TEAL if x % 5 else CRIMSON, PALE)
    s.box((0, 3.55, 0.1), (14.4, 0.5, 3.2), PALE)
    for x in (-7, 7):
        merlon(s, x, 0.1, 3.8, 0.5, 1.3, METAL)
    return s


def shelf():
    """A niche wall such as every bazaar has, stepped at the top. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    proud(s, (-3.8, 3.8), (0.05, 11.6), (0.02, 0.4), DEEP)
    brick(s, (-3.9, 3.9), (0.03, 2.5), (0.05, 2.3), HONEY)
    for x in (-1.9, 1.9):
        lattice(s, (x - 1.6, x + 1.6), (0.6, 2.1), 2.42, 4, 1, (TEAL, PALE))
    for y in (2.55, 5.55, 8.55):
        s.box((0, y + 0.15, 1.3), (8, 0.36, 2.5), PALE)
    for x in (-4, 4):
        brick(s, (x - 0.4, x + 0.4), (0.03, 11.8), (0.05, 2.7), WOOD)
    brick(s, (-4.5, 4.5), (11.8, 12.6), (0.05, 2.9), PALE)
    merlon(s, 0, 1.4, 12.6, 1.8, 1.8, TEAL)
    return s


def rack():
    """A red board under a sun, with arms for blades and shields."""
    s = Shape()
    proud(s, (-5.6, 5.6), (3, 11), (0.02, 0.45), CRIMSON)
    proud(s, (-6, 6), (11, 11.6), (0.02, 0.8), METAL)
    for y in (4.4, 8.9):
        proud(s, (-5.7, 5.7), (y, y + 0.4), (0.4, 0.95), METAL)
    for x in (-4, 0, 4):
        proud(s, (x - 0.6, x + 0.6), (8.4, 8.7), (0.9, 1.7), PALE)
    brick(s, (-5.8, 5.8), (0.03, 2.8), (0.05, 2), HONEY)
    brick(s, (-6, 6), (2.8, 3.1), (0.02, 2.3), PALE)
    merlon(s, 0, 0.4, 11.6, 1.5, 1.6, METAL)
    return s


def pedestal():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, 0.04), (1.7, 0.7), (0.9, 1.3), (1.0, 2.2), (1.8, 3.0), (1.8, 3.4)], lambda i, k: (DEEP, PALE, (TEAL, PALE)[k % 2], PALE, METAL)[i], 8)
    return s


def awning(a, b):
    """Long tongues of cloth, and over them the golden sun that a shop hangs its trade on."""
    s, n = Shape(), 7
    xs = np.linspace(-11.6, 11.6, n + 1)
    top = [(FRONT + 0.05, 13.6), (8.7, 13.2), (10.7, 12.1)]
    for (z0, y0), (z1, y1) in zip(top, top[1:]):
        cloth(s, [((p + 0.03, y1, z1), (q - 0.03, y1, z1), (q - 0.03, y0, z0), (p + 0.03, y0, z0)) for p, q in zip(xs, xs[1:])], (a, b))
    cloth(s, [((p + 0.05, 12.05, 10.72), (p + 0.05, 11.2, 10.8), ((p + q) / 2, 10.2, 10.85), (q - 0.05, 11.2, 10.8), (q - 0.05, 12.05, 10.72)) for p, q in zip(xs, xs[1:])], (shade(a, 0.93), shade(b, 0.93)))
    s.beam((-12, 12.2, 10.75), (12, 12.2, 10.75), 0.42, METAL)
    for x in (-11.9, 11.9):
        s.beam((x, 13.4, FRONT), (x, 12.2, 10.8), 0.4, METAL)
    sun = star_line(4.4, 0.7)
    s.poly([(x, y + 17.6, 7.6) for x, y in sun] + [(x * 0.92, y * 0.92 + 17.6, 8.2) for x, y in sun], [((k + 1) % 16, k, 16 + k, 16 + (k + 1) % 16) for k in range(16)] + [tuple(range(16)), tuple(range(31, 15, -1))], [(METAL, shade(METAL, 0.85))[k % 2] for k in range(16)] + [DEEP, METAL])
    s.poly([(x, y + 17.6, 8.32) for x, y in disc(3.0, sides=14)], [tuple(range(13, -1, -1))], DEEP)
    for x in (-2.6, 2.6):
        s.beam((x, 13.5, 7.5), (x * 0.8, 15, 7.9), 0.4, METAL)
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
    merlon(s, -0.3, -4.65, 4.6, 1.2, 1.4, METAL)
    brick(s, (3.4, 6.2), (0.45, 2.2), (-4.2, -2.4), CLAY)
    brick(s, (3.3, 6.3), (2.2, 2.7), (-4.3, -2.3), METAL, 0.3)
    return s


def table():
    """A low round table with cushions, and a pot of tea that somebody has just put down."""
    s = Shape()
    s.poly([(x, 0.12, -y) for x, y in disc(4.8, sides=16)], [tuple(range(15, -1, -1))], CRIMSON)
    s.poly([(x, 0.26, -y) for x, y in star_line(3.8, 0.7)], [tuple(range(16))[::-1]], SAFFRON)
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
        s.hull([(x + a, y, z) for x, y, w in ((x0, y0, w0), (x1, y1, w1)) for a, z in ((-w, 0), (0, 0.12), (w, 0), (0, -0.12))], 0xEFE8D6)
    s.box((0.1, 5.05, 0), (2.3, 0.4, 0.5), METAL)
    s.cylinder((0, 5.2, 0), 0.22, 1.4, RED, 5, roll=8)
    return s.box((-0.2, 6.75, 0), (0.6, 0.5, 0.5), METAL)


def good_shield():
    """A round sun, facing +Z; y = 0 is its lowest point."""
    s, rim, star = Shape(), disc(1.9, (0, 1.9), 12), star_line(1.45, 0.6)
    s.poly([(x, y, 0) for x, y in rim] + [(x, (y - 1.9) * 0.9 + 1.9, 0.4) for x, y in rim], [((k + 1) % 12, k, 12 + k, 12 + (k + 1) % 12) for k in range(12)] + [tuple(range(12)), tuple(range(23, 11, -1))], [METAL] * 12 + [WOOD, TEAL])
    return s.poly([(x, y + 1.9, 0.52) for x, y in star] + [(0, 1.9, 0.95)], [((k + 1) % 16, k, 16) for k in range(16)], [(PALE, METAL)[k % 2] for k in range(16)])


def good_flask():
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.5, 0), (0.95, 0.4), (0.92, 0.95), (0.3, 1.6), (0.3, 2.1), (0.42, 2.6)], lambda i, k: (TEAL, shade(TEAL, 1.12), shade(TEAL, 1.28), PALE, METAL)[i], 7)


def good_loaf():
    """Two flat breads and a fig."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.9, 0), (1.05, 0.25), (0.8, 0.5)], 0xC98A4B, 7)
    lathe(s, (0.15, 0.5, 0), [(0.75, 0), (0.88, 0.22), (0.62, 0.46)], 0xDDA55E, 7)
    s.box((0.15, 1.0, 0), (1.0, 0.1, 0.18), PALE, 30)
    return s


def good_scroll():
    s = Shape().cylinder((-1.0, 0.45, 0), 0.42, 2, 0xF1DFB4, 6, roll=-90)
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
    one.poly([(a, b, 0) for a, b in rim] + [(a * 0.94, b * 0.94, 0.7) for a, b in rim], [((k + 1) % 14, k, 14 + k, 14 + (k + 1) % 14) for k in range(14)] + [tuple(range(14)), tuple(range(27, 13, -1))], [METAL] * 14 + [METAL, CRIMSON])
    draw(one)
    return s.add(one, (x, 6.6, z - 0.2), 12)


def mark(o, *figures, color=PALE):
    for f in figures:
        plate(o, f, (0.72, 1.05 if color == PALE else 1.25), color)


def anvil(s, x, z):
    brick(s, (x - 1.2, x + 1.2), (0.03, 2.2), (z - 1.0, z + 1.0), WOOD, 0.2)
    s.hull([(x + a, y, z + b) for a, y in ((-1.7, 2.9), (1.4, 2.9), (-1.7, 3.8), (1.4, 3.8)) for b in (-0.8, 0.8)] + [(x + 3.1, 3.7, z), (x - 0.7, 2.2, z), (x + 0.7, 2.2, z)], 0x4A4A55)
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
    s.hull([(1.2 + a, y, -1.4 + b) for a, y, q in ((-1.0, 4.7, 0.65), (1.0, 4.7, 0.65), (-1.15, 5.2, 0.8), (1.15, 5.2, 0.8), (-1.15, 6.3, 0.8), (1.15, 6.3, 0.8), (-0.9, 6.7, 0.6), (0.9, 6.7, 0.6)) for b in (-q, q)], 0x4A4A55)  # nobody holds the hammer
    s.add(bar([(1.2, 6.6, -1.4), (1.25, 9, -1.4), (1.2, 11.4, -1.4)], [0.28, 0.32, 0.42], 0x9A6B44, 10))
    brick(s, (5.6, 11.4), (0.03, 2.4), (-3.4, -0.6), STONE)
    brick(s, (6, 11), (2.4, 2.55), (-3.0, -1.0), TEAL)
    proud(s, (3.4, 13), (4, 10.4), (-9.2, -8.8), CRIMSON)
    for k in range(5):  # finished blades and tools on the board
        x = 4.6 + 1.8 * k
        if k % 2:
            s.beam((x, 4.8, -8.5), (x, 8.4, -8.5), 0.3, WOOD).box((x, 8.8, -8.4), (1.3, 0.8, 0.6), 0x4A4A55)
        else:
            s.hull([(x - 0.4, 9.6, -8.5), (x + 0.4, 9.6, -8.5), (x, 9.6, -8.3), (x - 0.1, 9.6, -8.7), (x + 0.5, 6.5, -8.5), (x + 0.1, 4.6, -8.5)], 0xEFE8D6)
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
    s.cylinder((-10.6, 5, -2), 1.1, 17, tone(0x9A6B44), 9, roll=-90)
    for x in (-10.65, 6.42):
        s.box((x, 5, -2), (0.12, 1.4, 1.4), HAY)
    saw = disc(3.0, sides=16)  # a great saw that the engine beside it turns
    one = Shape().poly([(a * (1.12 if k % 2 else 1), b * (1.12 if k % 2 else 1), q) for q in (0.12, -0.12) for k, (a, b) in enumerate(saw)], [tuple(range(15, -1, -1)), tuple(range(16, 32))] + [((k + 1) % 16, k, 16 + k, 16 + (k + 1) % 16)[::-1] for k in range(16)], [0xE8E0CC] * 18)
    one.box((0, 0, 0), (1.2, 1.2, 0.9), METAL)
    s.add(one, (-2.8, 5.6, -2), 90)
    for k in range(6):
        x = 6.5 + 1.15 * k
        s.hull([(x + a, y, z) for a in (0, 0.95) for y, z in ((0.05, -7.2), (0.05, -7.6), (9.5 + k * 1.7 % 3, -8.9), (9.5 + k * 1.7 % 3, -9.2))], tone((0x9A6B44, HAY)[k % 2], 0.08))
    brick(s, (6.6, 13), (2.6, 3.2), (-0.2, 3.6), 0x9A6B44)
    for x in (7.2, 12.4):
        for z in (0.4, 3):
            brick(s, (x - 0.3, x + 0.3), (0.03, 2.6), (z - 0.3, z + 0.3), WOOD)
    s.hull([(8 + a, y, 1.6 + b) for a, y, b in ((-1, 3.2, -0.4), (1, 3.2, -0.4), (-1, 3.2, 0.4), (1, 3.2, 0.4), (-0.7, 4.1, 0), (0.4, 4.1, 0))], BLUE)
    s.add(arch(3.6, 6.5, (0x9A6B44, HAY), WOOD, METAL, 0.5, 0.5), (-11.6, 0.1, -8.6), 25)  # a door on order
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
        s.beam((-12.4 + 1.4 * k, 3.15, -0.9), (-11.8 + 1.4 * k, 3.15, 0.9), 0.35, (METAL, 0x4A4A55, WOOD)[k])
    for k in range(4):
        s.rock((2.6 + k * 0.9, 0.35, 1.6 + k % 2 * 1.2), (1.2, 0.9, 1.1), tone(STONE), k, 8)

    def pick(o):
        mark(o, [(-0.3, -2.3), (0.3, -2.3), (0.3, 1.6), (-0.3, 1.6)])
        mark(o, [(0, 2.1), (0, 1.3), (1.5, 1.0), (2.4, 0.1), (1.6, 1.7)], [(0, 2.1), (0, 1.3), (-1.5, 1.0), (-2.4, 0.1), (-1.6, 1.7)], color=METAL)
    return signpost(s, pick)


def tanner():
    s = Shape()
    for x, z, c, yaw in ((-8.6, -6.6, 0xB07A4C, 14), (-1.4, -7.8, CRIMSON, 0), (5.8, -7.4, HAY, -10)):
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
        brick(s, (9.6 + 0.1 * k, 13.2 - 0.2 * k), (2.8 + 0.5 * k, 3.3 + 0.5 * k), (-4.6 + 0.2 * k, -0.8), (0xB07A4C, TEAL, CRIMSON, HAY)[k])

    def hide_(o):
        mark(o, [(-1.1, 1.3), (1.1, 1.3), (1.3, -1.1), (-1.3, -1.1)], [(-0.5, 1.3), (0.5, 1.3), (0.3, 2.3), (-0.3, 2.3)], *([(q * 0.7, y), (q * 1.1, y - 0.7 * d), (q * 2.3, y + 0.9 * d), (q * 1.7, y + 1.2 * d)] for q in (-1, 1) for y, d in ((1.0, 1), (-0.8, -1))))
    return signpost(s, hide_)


def potter():
    s = Shape()
    lathe(s, (-7, 0, -5.4), [(4.8, 0.04), (4.6, 1), (4.5, 4.4), (3.3, 7.2), (1.4, 8.8), (1.0, 11), (1.4, 11.5)], lambda i, k: (DEEP, tone(CLAY, 0.08), tone((CLAY, ROSE)[k // 2 % 2], 0.06), tone(ROSE, 0.06), METAL, METAL)[i], 20)
    s.add(arch(3.6, 4.6, DEEP, PALE, METAL, 0.6, 0.6), (-6.0, 0.5, -0.95), 12)
    lathe(s, (2.6, 0, -1.6), [(1.9, 0.04), (1.7, 0.5), (0.4, 0.8), (0.4, 2.6), (1.9, 2.8), (1.9, 3.2)], lambda i, k: (DEEP, METAL, WOOD, WOOD, PALE)[i], 16)
    lathe(s, (2.6, 3.2, -1.6), [(0.8, 0), (1.35, 0.9), (1.2, 1.8), (0.6, 2.5), (0.95, 3.3), (1.05, 4.0), (0.5, 5.0), (0.42, 5.8), (0.85, 6.6), (0.65, 6.6), (0.4, 6.1)], lambda i, k: shade(0xC98A6B, (1.0, 1.06)[i % 2]), 18)  # it has not been told to stop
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
    swept(s, rows, (CRIMSON, SAFFRON, CRIMSON, TEAL, TEAL, CRIMSON, SAFFRON, CRIMSON), 0.1)
    s.box((-4, 6, -5.1), (8.6, 0.4, 0.5), PALE)
    for k in range(6):  # bolts of finished cloth
        x, y = 5.4 + 2.6 * (k % 3), 0.9 + 1.6 * (k // 3)
        s.cylinder((x + 0.6 * (k // 3), y, -8.6), 0.82, 5.4, (TEAL, CRIMSON, SAFFRON, BLUE, PALE, ORANGE)[k], 7, pitch=90)
    s.beam((4.4, 9.8, -8.2), (13.2, 9.8, -8.2), 0.45, WOOD)
    jar(s, 2.6, 2.4, 1.0, CLAY, 0.03)  # what keeps the newest carpet from leaving
    s.add(bar(curve([(2.6, 2.6, 2.4), (3.0, 4.6, 2.2), (2.2, 6.4, 1.4), (2.4, 8.5, 0.8)], 5), 0.12, HAY, 5))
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
        s.add(star_tile(w * 0.17), (x, y + h * 0.5, z + w / 2 + 0.02))
    for x, y, z, w, c in ((-10.4, 0.03, -7, 5.4, 0x9A6B44), (-4.4, 0.03, -7.4, 4.8, WOOD), (-8, 5.45, -7.2, 4.4, HAY), (9.6, 0.03, -7, 5.4, WOOD), (9.2, 5.45, -7.2, 4, 0x9A6B44), (10.8, 0.03, -0.4, 4, 0x9A6B44)):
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
            s.beam((x, y, -8.4), (x, y, 0.4), 0.45, 0x9A6B44)
    for x, c in ((-8.4, CRIMSON), (0, TEAL), (8.4, SAFFRON)):
        s.hull([(x + a, y, z) for a, y, z in ((-2.6, 0.05, -8.6), (2.6, 0.05, -8.6), (-2.6, 0.05, -7), (2.6, 0.05, -7), (-3.1, 2.6, -8.8), (3.1, 2.6, -8.8), (-3.1, 2.6, -6.4), (3.1, 2.6, -6.4))], WOOD)
        s.rock((x, 2.7, -7.6), (5.4, 1.8, 2), HAY, int(x) + 20, 10)
        s.rock((x + 0.5, 0.35, -3), (6.4, 0.9, 5.4), shade(HAY, 0.9), int(x) + 40, 10)
        s.add(bar(curve([(x + 1.8, 4.7, 0.4), (x + 1.2, 2.9, 0.5), (x + 0.4, 3.4, 0.4)], 4), 0.12, HAY, 5))  # its halter
        s.hull([(x + a, y, 0.4 + b) for a, y, b in ((-1.4, 4.9, 0), (1.4, 4.9, 0), (-1.6, 3.4, 0.9), (1.6, 3.4, 0.9), (-1.6, 3.4, -0.9), (1.6, 3.4, -0.9))], c)  # a saddle cloth over the bar
        s.beam((x - 4, 4.7, 0.4), (x + 4, 4.7, 0.4), 0.4, 0x9A6B44)
    brick(s, (6.6, 13), (0.03, 1.7), (3.6, 6), BLUE)
    brick(s, (7, 12.6), (1.7, 1.8), (4, 5.6), TEAL)

    def shoe(o):
        for k in range(8):
            a, b = (math.radians(-145 + 290 * (k + e) / 8) for e in (0, 1))
            mark(o, [(math.sin(t) * r, math.cos(t) * r) for t in (a, b) for r in (1.3, 2.2)], color=(PALE, METAL)[k % 2])
    return signpost(s, shoe)


def granary():
    s = Shape()
    for x, q, c in ((-9, 2.9, HONEY), (-0.4, 3.2, ROSE), (8.6, 2.9, SAND)):
        lathe(s, (x, 0, -5.6), [(0.7 * q, 0.04), (1.3 * q, 1.0 * q), (1.32 * q, 1.7 * q), (0.8 * q, 2.7 * q), (0.95 * q, 2.95 * q)], lambda i, k: (tone(c, 0.05), (TEAL, PALE)[k // 2 % 2], tone(c, 0.05), METAL)[i], 20)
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
        cube(s, (q * 13 - 1.8, q * 13 + 1.8), (0.02, 2.2), (13.6, 17.2), DEEP, 1, 9, 0.05)
        cube(s, (q * 13 - 1.3, q * 13 + 1.3), (2.2, 15), (14.1, 16.7), (PALE, SAND), 4, 9, 0.035)
        s.hull([(q * 13 + a, 15, 15.4 + b) for a in (-0.86, 0.86) for b in (-0.86, 0.86)] + [(q * 13, 18, 15.4)], METAL)
        one = Shape().add(star_window(1.0), (0, 8, 1.1)).add(star_window(0.85), (0, 11.4, 0.98))
        s.add(one, (q * 13, 0, 15.4))
        brick(s, (q * 13 - 2.6, q * 13 + 2.6), (0.02, 1.1), (5.4, 11.6), PALE)  # still water either side of the way
        brick(s, (q * 13 - 2.1, q * 13 + 2.1), (1.1, 1.2), (5.9, 11.1), TEAL)
    m = -10.2
    lathe(s, (0, 0, m), [(5.6, 0.02), (5.6, 0.7)], PALE, 24)
    lathe(s, (0, 0.7, m), [(4.2, 0), (4.2, 0.7)], (lambda i, k: (TEAL, SAFFRON)[k // 2 % 2]), 24)
    lathe(s, (0, 1.4, m), [(1.2, 0), (0.8, 1.4), (1.5, 1.9), (2.3, 2.5), (2.3, 2.9)], (lambda i, k: (DEEP, PALE, PALE, METAL)[i]), 16)
    face, line = Shape(), star_line(4.2, 0.62)  # the gold sun behind it
    face.poly([(x, y, 0) for x, y in line] + [(0, 0, 0.9)], [((k + 1) % 16, k, 16) for k in range(16)], [(METAL, shade(METAL, 0.84))[k % 2] for k in range(16)])
    s.add(face, (0, 9.6, -18.0))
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


class Lot:
    """Puts meshes on a lot in the axes of the building: x along the front, y over the floor, z towards the street, all scaled."""

    def __init__(self, kit, r, scale, half):
        self.kit, self.r, self.k = kit, r, scale
        self.shift = r["deep"] / 2 - half * scale  # the terrace reaches the front of its lot

    def put(self, mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        px, pz = spot(self.r, x * self.k, z * self.k + self.shift)
        self.kit.place(mesh, px, pz, self.r["yaw"] + yaw, y=self.r["floor"] + y * self.k, scale=round(scale * self.k, 4))

    def steps(self, edge, *xs):
        """Only where the street lies lower than one step. A flight keeps its true size, so every step can be climbed."""
        if self.r["drop"] > 1.2:
            for x in xs:
                self.put("SH_STEPS", x, 0, edge, scale=1 / self.k)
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
        hang_sign(lot, r["name"], 17.6, 8.8)
        for x in (-10.4, 10.4):
            lot.put("SH_STAR_GLOW", x, 11.2, FRONT + 0.6, scale=0.8)
        lot.put("SH_COUNTER", 0, 0, 2.6)
        inside = 1.0
    else:
        lot.put(f"SH_TENT_{r['design']}")
        hang_sign(lot, r["name"], 15.6, 11.2, 0.62)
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
        lot.put("SH_STAR_GLOW", 0, 14.4, 7.4, 0, 1.1)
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
        lot.put("SH_STAR_GLOW", -8, 9.4, -1.2, scale=1.2)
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
    for x in (-6, 6):
        lot.put("SH_STAR_GLOW", x, 13.2, 7.3, 0, 0.9)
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
    lot.put("SH_STAR_GLOW", 0, WALL * 1.2 + 4.4, back_ - 1.9, 0, 2.4)
    lot.put("SH_FIRE_GLOW", 0, 4.32, back_ - 1.9, 0, 0.9)
    r["enter"] = True


def earth(kit, r, rows):
    """Loose stones where the steps come down, and sand banked against the walls. Nothing on a neighbour's lot."""
    def free(p):
        for q in rows:
            if q is not r:
                x, _, z = turn((p[0] - q["at"][0], 0, p[1] - q["at"][1]), -q["yaw"])
                if abs(x) < q["wide"] / 2 + 2 and abs(z) < q["deep"] / 2 + 2:
                    return False
        return True
    w, d = r["wide"] / 2, r["deep"] / 2
    for x in r["steps"] or [0]:
        out = d + 3.2
        while r["steps"] and out < d + RUN * TREADS and r["floor"] - RISE * ((out - 3.2 - d) / RUN + 1) > ground(*spot(r, x, out - 3.2)):
            out += RUN
        if free(spot(r, x, out)):
            kit.place("SH_PATH", *spot(r, x, out), r["yaw"] + rng.uniform(-20, 20))
    for x, z, yaw in ((w - 0.6, rng.uniform(-0.4, 0.3) * d, 90), (0.6 - w, rng.uniform(-0.4, 0.3) * d, -90), ((w - 5) * (1 if rng.random() < 0.5 else -1), d - 0.5, 0)):
        if yaw and rng.random() < 0.5:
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
    kit.mesh("SH_STEPS", steps())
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

    kit.mesh("SH_CURL_GLOW", curl(), solid=False, anim="Spin")
    kit.mesh("SH_CARPET", carpet(), solid=False, anim="Hover")
    kit.mesh("SH_TEAPOT", teapot(), solid=False, anim="Float")
    kit.mesh("SH_PATH", path(), solid=False)
    kit.mesh("SH_DRIFT", drift(), solid=False)

    kit.mesh("SH_TOP_DOME", top_dome())
    kit.mesh("SH_TOP_TERRACE", top_terrace())
    kit.mesh("SH_TOP_LOFT", top_loft())
    kit.mesh("SH_TOP_VAULT", top_vault())
    kit.mesh("SH_TOP_GUARD", top_guard())
    kit.mesh("SH_TOP_INN", top_inn())
    kit.mesh("SH_TOP_SHRINE", top_shrine())
    kit.mesh("SH_HOME_STACK_A", home_stack("SH_HOME_STACK_A", SAND, HONEY, (TEAL, shade(TEAL, 0.86))))
    kit.mesh("SH_HOME_STACK_B", home_stack("SH_HOME_STACK_B", CLAY, ROSE, (SAFFRON, shade(SAFFRON, 0.86))))
    kit.mesh("SH_HOME_DOMED_A", home_domed("SH_HOME_DOMED_A", HONEY, (TEAL, shade(TEAL, 0.84)), (CRIMSON, shade(CRIMSON, 1.18))))
    kit.mesh("SH_HOME_DOMED_B", home_domed("SH_HOME_DOMED_B", ROSE, (CRIMSON, shade(CRIMSON, 1.2)), (BLUE, shade(BLUE, 1.18))))
    kit.mesh("SH_HOME_WIND", home_wind("SH_HOME_WIND"))
    kit.mesh("SH_HOME_MIRAGE", home_mirage("SH_HOME_MIRAGE"))
    for name, (x, y, z, q) in ENGINE.items():
        kit.fit(name, "SH_MIRROR", (x, y, z), 0, q)
        kit.fit(name, "SH_STAR_GLOW", (x, y + 3.2 * q, z), 0, 1.7 * q)
    for name, at in {"STACK_A": (-7, 7.2, 5.85), "STACK_B": (-7, 7.2, 5.85), "DOMED_A": (-9, 5.4, 5.05), "DOMED_B": (-9, 5.4, 5.05), "WIND": (-7, 6.4, 5.45), "MIRAGE": (6.8, 5.4, 5.65)}.items():
        kit.fit(f"SH_HOME_{name}", "SH_STAR_GLOW", at, 0, 1.95)
    kit.fit("SH_TOP_LOFT", "SH_SHIMMER_GLOW", (0, 1.3, -1.6))
    kit.fit("SH_TOP_GUARD", "SH_SHIMMER_GLOW", (0, 2.9, -1.6), 0, 0.5)
    kit.fit("SH_HOME_MIRAGE", "SH_TOP_LOFT", (0, 13.45, 0))

    for name, colors in (("A", (SAFFRON, PALE, CRIMSON)), ("B", (CRIMSON, PALE, TEAL))):
        kit.mesh(f"SH_HALL_{name}", hall(*colors), solid=False)
        kit.mesh(f"SH_AWNING_{name}", awning(*(colors[:2] if name == "A" else (TEAL, PALE))), solid=False)
    for name, colors in (("A", (TEAL, PALE, CRIMSON)), ("B", (ORANGE, HONEY, BLUE))):
        kit.mesh(f"SH_TENT_{name}", tent(*colors), solid=False)
        kit.fit(f"SH_TENT_{name}", "SH_STAR_GLOW", (0, 22.3, 0), 0, 1.5)

    for name, make in dict(COUNTER=counter, SHELF=shelf, RACK=rack, PEDESTAL=pedestal, BED=bed, TABLE=table).items():
        kit.mesh(f"SH_{name}", make())
    for name, (make, _, _) in GOODS.items():
        kit.mesh(f"SH_GOOD_{name}", make(), solid=False)
    for make in (smith, carpenter, mason, tanner, potter, weaver, storehouse, stables, granary):
        kit.mesh(f"SH_{make.__name__.upper()}", make())
    for host, mesh, at, yaw, size in (
            ("TOP_INN", "TEAPOT", (-12.4, 9.2, 8.0), 180, 1.1), ("SMITH", "CURL_GLOW", (1.2, 7.0, -1.4), 0, 1.0), ("POTTER", "CURL_GLOW", (2.6, 4.0, -1.6), 0, 1.6),
            ("STABLES", "CARPET", (-8.4, 3.0, -3.0), 4, 0.8), ("STABLES", "CARPET", (0, 2.7, -3.2), -6, 0.8), ("STABLES", "CARPET", (8.4, 3.2, -2.9), 9, 0.8),
            ("WEAVER", "CARPET", (2.4, 9.0, -1.6), 24, 0.95), ("TOP_TERRACE", "CARPET", (6.8, 4.3, -3.6), 78, 0.75)):
        kit.fit(f"SH_{host}", f"SH_{mesh}", at, yaw, size)
    for x in range(4):
        kit.show("SH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0), (2.8, 3, 2.4))
    for y in range(3):
        for x in range(2):
            kit.show("SH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 3.5 - 1.75, 2.75 + 3 * y, 1.4), (3, 2.6, 2))
    for x in range(3):
        kit.show("SH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 3.5, 1.2), (3.6, 7.5, 1.2), kind="wall")
    kit.show("SH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 6, 3))


def main():
    kit = Set("city_saffron_wells_houses")
    meshes(kit)
    kit._material().use_backface_culling = True  # the game draws one side of a face, so the pictures must too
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
    for name, design in (("home_stack", "STACK_A"), ("home_domed", "DOMED_A"), ("home_wind", "WIND"), ("home_mirage", "MIRAGE"), ("tent", "TENT_A")):
        look(name, pick(lambda r: r["design"] == design if "design" in r else False), (9, 27), (0, 0), 10, 13)
    for name in ("Weapons", "Potions", "Clothes"):
        look(f"shop_{name.lower()}", pick(lambda r: r["name"] == name), (5, 30), (0, 0), 6, 12)
    look("shop_camp", pick(lambda r: r["kind"] == "shop" and not r["city"]), (4, 28), (0, 0), 6, 10)
    room = pick(lambda r: str(r.get("design")).startswith("ROOM"))
    look("room_front", room, (10, 34), (0, 0), 6, 14)
    look("room", room, (3, 5), (-3, -8), 7, 4, True)
    g = pick(lambda r: r["name"] == "Barracks")
    look("guard", pick(lambda r: r["name"] == "Armoury"), (10, 34), (0, 0), 7, 18)
    look("guard_room", g, (-2, 5), (4, -8), 7, 4, True)
    i = pick(lambda r: r["kind"] == "inn")
    look("inn", i, (18, 52), (0, 0), 8, 22)
    look("inn_room", i, (1, 8), (1, -9), 8, 5, True)
    f = pick(lambda r: r["kind"] == "faith")
    look("shrine", f, (18, 58), (0, 0), 12, 20)
    look("shrine_room", f, (0, 0), (0, -18), 6, 9, True)
    for name in ("Smith", "Carpenter", "Mason", "Tanner", "Potter", "Weaver", "Storehouse", "Stables", "Granary"):
        look(name.lower(), pick(lambda r: r["name"] == name and not r["city"]), (-3, 30), (0, 0), 7, 8)
    look("steep", max((r for r in rows if r["kind"] == "store"), key=lambda r: r["drop"]), (30, 40), (0, 0), 8, 2)
    mid = np.mean([r["at"] for r in rows if r["city"]], 0)
    out = np.mean([r["at"] for r in rows if not r["city"]], 0)
    look("cat", pick(lambda r: r.get("design") == "DOMED_A"), (-14, 22), (-9, 5), 14, 11)
    look("cactus", pick(lambda r: r.get("design") == "STACK_B"), (17, 25), (8, 2), 20, 17)
    look("teapot", i, (-10, 42), (-4, 6), 20, 24)
    look("stable_carpets", pick(lambda r: r["name"] == "Stables"), (-4, 12), (1, -4), 7.5, 2.5, True)
    look("weaver_carpet", pick(lambda r: r["name"] == "Weaver"), (-3, 14), (1, -3), 6, 6.5, True)
    look("smith_hammer", pick(lambda r: r["name"] == "Smith" and not r["city"]), (3, 11), (0.5, -2), 6, 6, True)
    look("potter_pot", pick(lambda r: r["name"] == "Potter"), (4, 11), (1.5, -3), 6, 6, True)
    look("ground", pick(lambda r: r.get("design") == "WIND"), (17, 24), (6, 9), 6, 1)
    kit.view("air_city", (mid[0] + 250, 430, mid[1] + 230), (mid[0], 235, mid[1]))
    kit.view("air_low", (mid[0] - 30, 285, mid[1] - 60), (mid[0] - 95, 250, mid[1] + 10))
    kit.view("air_ring", (mid[0] + 60, 330, mid[1] + 40), (mid[0] + 130, 225, mid[1] + 130))
    kit.view("air_camp", (out[0] + 130, 330, out[1] - 330), (out[0] - 10, 195, out[1] - 130))


if __name__ == "__main__":
    main()
