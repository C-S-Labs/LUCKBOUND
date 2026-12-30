"""Every building lot of Cinder Quay: ten shops, eighteen open workshops, ten stores, two inns, a shrine, four guard houses, 26 homes.

The city lives on magma run through pipes and on basalt that grows where it is told. So foundations are bundles of basalt columns, ribs of
the same stone climb the corners and curl over the eaves, roofs are foundry hoods of patinated copper, and light comes out of slots.

One shell of separate walls, drawn 38 wide for a workshop, serves every building that is open or can be entered: it is scaled to the lot, and
its top, its sides and what stands in it tell the trades apart. The other homes are closed, in five shapes of their own.

Shell, homes and fittings: local z = 0 is the front line, inside is negative, y = 0 the floor. Where they stand, how wide and how high the
ground lies there all come from continent/cinder_quay.json and the land itself.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import fittings as F
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS
from sculpt_tools import mix as blend
from city_wayhaven_trades import slab, stock
from town_wayhaven import lathe, shade

P = TOWNS["cinder_quay"]
PALE, FOOT, STONE, BRASS, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
ASH, BRICK, CLAY, SLATE = P["WALLS"]
BRICK = blend(BRICK, FOOT, 0.34)  # everything here has stood in soot for a hundred years
COAL, COPPER, RUST, UMBER = P["ROOFS"]
COPPER, RUST = blend(COPPER, COAL, 0.56), blend(RUST, COAL, 0.5)
ORANGE, TEAL = blend(P["ACCENT"][0], WOOD, 0.4), blend(P["ACCENT"][1], COAL, 0.5)
BRASS = blend(BRASS, FOOT, 0.52)
STEEL = 0x77777C
PANE = 0xE07A2C  # firelight on a pane that is not Neon
IRON = 0x4A4448  # pipes and machine frames, a little lighter than COAL so that they stand off a dark wall
WIDE, DEPTH, HIGH, HEAD = 38, 29.7, 22.5, 16.5  # the shell: width, depth, wall height, and the room to pass under its lintel
PAVED = 0.75  # a forecourt lies this far over the land: the streets' stones rise 0.6
SMALL = 28 / WIDE  # the shell on a 28 stud lot: its beams are then 16 studs up
MID = -DEPTH / 2
SIGN_Y = 25.3  # middle of the round frame over a front
rng = np.random.default_rng(83)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def sheet(colors):
    """One sheet of a metal roof: mostly like its neighbours, now and then patched with a blacker or a greener one."""
    base = colors if isinstance(colors, int) else colors[0]
    p = rng.random()
    return tone(blend(base, FOOT, 0.35) if p < 0.16 else blend(base, P["ROOFS"][1], 0.3) if p > 0.9 else base, 0.07)


# ---------------------------------------------------------------- small builders, all thrifty: no faces where nobody can see them
def boss(s, points, z0, z1, color, inset=0.0):
    """A raised figure on a wall that faces +Z, without a back. points run counter-clockwise."""
    n = len(points)
    cx, cy = np.mean(points, 0)
    k = 1 - inset
    pts = [(x, y, z0) for x, y in points] + [(cx + (x - cx) * k, cy + (y - cy) * k, z1) for x, y in points]
    return s.poly(pts, [tuple(range(n, 2 * n)), *((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))], [color] + [shade(color, 0.86)] * n)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def round_(r, at=(0, 0), n=8):
    return [(at[0] + math.cos(2 * math.pi * (k + 0.5) / n) * r, at[1] + math.sin(2 * math.pi * (k + 0.5) / n) * r) for k in range(n)]


def pane(s, points, z, color=PANE):
    return s.poly([(x, y, z) for x, y in points], [tuple(range(len(points)))], color)


def block(s, x, y, z, color, omit=""):
    """slab() without the faces nobody sees: b bottom, t top, k back, f front, l and r the ends."""
    p = [(a, b, c) for a in x for b in y for c in z]
    faces = dict(l=(0, 1, 3, 2), r=(4, 6, 7, 5), b=(0, 4, 5, 1), t=(2, 3, 7, 6), k=(0, 2, 6, 4), f=(1, 5, 7, 3))
    return s.poly(p, [q for k, q in faces.items() if k not in omit], color)


def tiles(s, x, y, z, rows, cols, color, spread=0.1, skip=None):
    """Bricks on a wall that faces +Z, as thin faces just off its dark core: the gaps between them are the joints."""
    high = (y[1] - y[0]) / rows
    for j in range(rows):
        inner = (np.arange(1, cols) + (0.25 if j % 2 else -0.25) + rng.uniform(-0.1, 0.1, cols - 1)) / cols
        cuts = [0, *inner, 1]
        for a, b in zip(cuts, cuts[1:]):
            l, r, low = x[0] + (x[1] - x[0]) * a + 0.09, x[0] + (x[1] - x[0]) * b - 0.09, y[0] + j * high
            if skip and skip((l + r) / 2, low + high / 2):
                continue
            q = z + rng.uniform(0.1, 0.24)
            s.poly([(l, low + 0.09, q), (r, low + 0.09, q), (r, low + high - 0.09, q), (l, low + high - 0.09, q)], [(0, 1, 2, 3)], tone(color, spread))
    return s


def spun(s, at, rings, color, sides=6, top=True):
    """lathe() without its lower end, and with a plain upper one."""
    n = len(rings)
    pts = [(at[0] + math.sin(a) * r, at[1] + y, at[2] + math.cos(a) * r) for r, y in rings for a in (2 * math.pi * (k + 0.5) / sides for k in range(sides))]
    pick = color if callable(color) else lambda i, k: color
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    cols = [pick(i, k) for i in range(n - 1) for k in range(sides)]
    if top:
        faces.append(tuple(range((n - 1) * sides, n * sides)))
        cols.append(pick(n - 2, 0))
    return s.poly(pts, faces, cols)


def visor(s, x, half, y, z, high, out, color):
    """A bent sheet over an opening: top, underside and ends."""
    p = [(x + a * half, b, c) for a in (-1, 1) for b, c in ((y + 0.2, z), (y + high, z), (y, z + out))]
    return s.poly(p, [(2, 5, 4, 1), (0, 3, 5, 2), (0, 2, 1), (3, 4, 5)], [color, shade(color, 0.7), shade(color, 0.85), shade(color, 0.85)])


def hoop_(s, at, r, thick, color, n=10):
    """A hoop against a wall behind it: its face and its two rims."""
    pts = [(at[0] + math.cos(t) * q, at[1] + math.sin(t) * q, at[2] + h) for t in (2 * math.pi * k / n for k in range(n)) for q, h in ((r - thick, 0), (r - thick, thick), (r, thick), (r, 0))]
    faces = [(4 * k + j + 1, 4 * ((k + 1) % n) + j + 1, 4 * ((k + 1) % n) + j, 4 * k + j)[::-1] for k in range(n) for j in range(3)]
    return s.poly(pts, [f[::-1] for f in faces], [shade(color, (0.8, 1.05 - 0.1 * (k % 2), 0.9)[j]) for k in range(n) for j in range(3)])


def port(s, x, y, r, z, frame=PALE):
    """A round furnace window with a cross bar."""
    boss(s, round_(r, (x, y)), z, z + 0.5, frame, 0.08)
    for a in (-1, 1):  # two half panes: the frame shows between them as the bar
        pts = [(x + a * 0.09 * r, y - r * 0.74), *((x + a * math.cos(t) * r * 0.74, y + math.sin(t) * r * 0.74) for t in (-0.9, 0, 0.9)), (x + a * 0.09 * r, y + r * 0.74)]
        pane(s, pts if a > 0 else pts[::-1], z + 0.62)
    return s


def slot(s, x, y, w, h, z, frame=PALE, hood=COPPER, lit=True):
    """An upright window: a frame, a bar, and a copper hood that throws the ash off."""
    boss(s, rect(x - w / 2 - 0.45, x + w / 2 + 0.45, y - 0.4, y + h + 0.4), z, z + 0.4, frame, 0.05)
    for a in (-1, 1):
        pane(s, rect(*sorted((x + a * 0.15, x + a * w / 2)), y, y + h), z + 0.52)
    if hood:
        visor(s, x, w / 2 + 0.8, y + h + 0.1, z, 1.6, 1.4, hood)
    return s


def tube(s, points, radii, color, sides=6, caps=True):
    """A round bar through the points: pipes, ribs and grown stone. color: one, or one for each length."""
    p = np.array(points, float)
    radii = [radii] * len(p) if np.isscalar(radii) else radii
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    way = [d[0], *((a + b) / np.linalg.norm(a + b) for a, b in zip(d, d[1:])), d[-1]]
    u = np.cross(way[0], (0, 0, 1) if abs(way[0][2]) < 0.9 else (0, 1, 0))
    pts, faces, cols = [], [], []
    for i, (at, t, r) in enumerate(zip(p, way, radii)):
        u = u - t * (u @ t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        pts += [at + (u * math.cos(a) + v * math.sin(a)) * r for a in (2 * math.pi * (k + 0.5) / sides for k in range(sides))]
        if i:
            c = color if isinstance(color, int) else color[i - 1]
            for k in range(sides):
                a, b = (i - 1) * sides + k, (i - 1) * sides + (k + 1) % sides
                faces.append((a, b, b + sides, a + sides))
                cols.append(shade(c, 0.93 + 0.14 * (k % 2)))
    if caps:
        n = len(pts) - sides
        faces += [tuple(range(n, n + sides)), tuple(range(sides - 1, -1, -1))]
        cols += [shade(cols[-1], 1.1), cols[0]]
    return s.poly(pts, faces, cols)


def flange(s, at, axis, r, w=0.7, color=BRASS):
    a = np.array(axis, float) * w / 2
    return tube(s, [np.array(at) - a, np.array(at) + a], r, color)


def ring(s, at, r, thick, color, n=12, flat=False):
    """A square hoop facing +Z, or lying down."""
    pts, faces = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        for q, h in ((r - thick, 0), (r, 0), (r, thick), (r - thick, thick)):
            x, y = math.cos(a) * q, math.sin(a) * q
            pts.append((at[0] + x, at[1] + h, at[2] - y) if flat else (at[0] + x, at[1] + y, at[2] + h))
        b = (k + 1) % n
        faces += [(4 * k + j, 4 * k + (j + 1) % 4, 4 * b + (j + 1) % 4, 4 * b + j)[::-1] for j in range(4)]
    return s.poly(pts, faces, [shade(color, 0.92 + 0.12 * (k // 4 % 2)) for k in range(len(faces))])


def column(s, x, z, r, y0, y1, color=STONE, tilt=(0.0, 0.0), top=1.0):
    """One six-sided basalt column with its head cut askew."""
    a = [math.pi * (k + 0.5) / 3 for k in range(6)]
    pts = [(x + math.sin(t) * r, y0, z + math.cos(t) * r) for t in a]
    pts += [(x + math.sin(t) * r * top, y1 + math.sin(t) * tilt[0] + math.cos(t) * tilt[1], z + math.cos(t) * r * top) for t in a]
    c = tone(color, 0.09)
    return s.poly(pts, [*((k, (k + 1) % 6, (k + 1) % 6 + 6, k + 6) for k in range(6)), tuple(range(6, 12))], [shade(c, 0.9 + 0.09 * (k % 3)) for k in range(6)] + [shade(c, 1.22)])


def basalt(s, w, front, back, y0, y1, nf, ns, color=STONE, bump=0.45, cap=STONE, wb=None, hidden=""):
    """A bundle of columns fused into one block: the foundation under everything here."""
    wb = w if wb is None else wb
    pts, cols = [], []
    for a, b, n in (((-w, front), (w, front), nf), ((w, front), (wb, back), ns), ((wb, back), (-wb, back), nf), ((-wb, back), (-w, front), ns)):
        a, b = np.array(a, float), np.array(b, float)
        out = np.array((-(b - a)[1], (b - a)[0])) / np.linalg.norm(b - a)  # x, z
        for k in range(n):
            c, q = tone(color, 0.13), bump * rng.uniform(0.5, 1)
            for t, h in ((0.0, 0), (0.3, q)):
                pts.append(a + (b - a) * (k + t) / n + (-out if (out @ ((a + b) / 2 - (0, (front + back) / 2))) < 0 else out) * h)
            cols += [shade(c, 0.86), shade(c, 1.04)]
    n, back_ = len(pts), range(2 * (nf + ns), 2 * (2 * nf + ns)) if "k" in hidden else ()
    all_ = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts] + [(0, y1, (front + back) / 2)]
    faces = [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)] + [(k + n, (k + 1) % n + n, 2 * n) for k in range(n)]
    keep = [k for k in range(2 * n) if k not in back_]
    return s.poly(all_, [faces[k] for k in keep], [(cols + [cap] * n)[k] for k in keep])


def loft(s, rects, colors, nx=4, nz=3, cap=None):
    """A hood: sheets hung between rectangles (half width, half depth, y), each side in strips. The middle is x = 0, z = 0."""
    for i, (a, b) in enumerate(zip(rects, rects[1:])):
        for side, n in ((0, nx), (1, nz), (2, nx), (3, nz)):
            def at(r, f):
                w, d, y = r
                q = -1 + 2 * f
                return [(q * w, y, d), (w, y, -q * d), (-q * w, y, -d), (-w, y, q * d)][side]
            for k in range(n):
                c = sheet(colors)
                s.poly([at(a, k / n), at(a, (k + 1) / n), at(b, (k + 1) / n), at(b, k / n)], [(0, 1, 2, 3)], c)
    w, d, y = rects[-1]
    return s.poly([(-w, y, d), (w, y, d), (w, y, -d), (-w, y, -d)], [(0, 1, 2, 3)], cap or COAL)


def seams(s, rects, color, r=0.4):
    """Ribs down the four corners of a hood."""
    for a in (-1, 1):
        for b in (-1, 1):
            tube(s, [(a * w, y + 0.1, b * d) for w, d, y in rects], r, color, 3, False)
    return s


def chimney(s, x, z, r, y0, y1, color=BRICK, collar=COPPER, sides=6):
    """Swells at the head, with a copper collar and a hot throat."""
    h = y1 - y0
    spun(s, (x, 0, z), [(r * 1.15, y0), (r * 0.86, y0 + h * 0.7), (r * 1.3, y0 + h * 0.8), (r * 1.3, y0 + h * 0.9), (r * 0.95, y1)], lambda i, k: (shade(color, 0.92 + 0.12 * (k % 2)), collar, collar, shade(collar, 0.85))[i], sides, False)
    return s.poly([(x + math.sin(2 * math.pi * (k + 0.5) / 6) * r * 0.95, y1, z + math.cos(2 * math.pi * (k + 0.5) / 6) * r * 0.95) for k in range(6)], [tuple(range(6))], ORANGE)


# ---------------------------------------------------------------- ways up
def landing(wide, half_steps=4):
    """A forecourt level with the floor, then steps that simply run on into the ground. Where the street is as high as the floor, only
    the forecourt shows; it bridges the dip between the street and the lot."""
    s = Shape()
    w = wide / 2
    basalt(s, w, 8.2, 0.55, -20, -0.5, max(2, round(wide / 5)), 2, hidden="k")
    slab(s, (-w - 0.3, w + 0.3), (-0.55, -0.12), (0.5, 8.35), PALE)
    for k in range(1, half_steps + 1):
        block(s, (-w, w), (-1.15 * k - 8, -1.15 * k - 0.12), (6.6 + 1.55 * k, 8.3 + 1.55 * k), tone(CLAY if k % 2 else PALE, 0.04), "bk")
    for a in (-1, 1):
        column(s, a * (w + 0.4), 7.8, 0.95, -20, 1.7, SLATE, (0.2 * a, 0.2))
    return s


def terrace():
    """For a floor far above the street: a landing along the front, a short flight to one side, a turn, and a long flight back in front of
    it. The long flight goes far below every street; where the ground is higher it lies in it."""
    s, rise, run = Shape(), 1.25, 1.55
    basalt(s, 11.8, 6.4, 0.55, -36, -0.5, 7, 2, bump=0.8, hidden="k")
    s.verts = [(x - 7.2, y, z) for x, y, z in s.verts]
    slab(s, (-19.2, 4.7), (-0.55, -0.12), (0.5, 6.5), PALE)
    for k in range(1, 6):
        block(s, (4.7 + run * (k - 1), 4.7 + run * k + (0 if k < 5 else 0.02)), (-36, -rise * k - 0.12), (0.6, 6.5), tone(CLAY if k % 2 else PALE, 0.04), "bkl")
    x, y = 4.7 + run * 5, -rise * 5 - 0.12
    slab(s, (x, 19.1), (-36, y - 0.12), (0.55, 13), tone(STONE))
    slab(s, (x + 0.1, 19.2), (y - 0.3, y), (0.5, 13.1), PALE)
    for k in range(1, 22):
        block(s, (x - run * k, x - run * (k - 1)), (-36 - 0.1 * (k % 2), y - rise * k), (6.65, 12.9), tone(CLAY if k % 2 else PALE, 0.04), "br")
    # A breast wall along the landing, and grown posts that follow the long flight down.
    slab(s, (-19, 4.4), (-0.1, 1.9), (5.7, 6.4), SLATE)
    slab(s, (-19.1, 4.5), (1.9, 2.4), (5.5, 6.6), COPPER)
    slab(s, (18.4, 19.2), (y + 0.1, y + 2.4), (0.8, 12.9), SLATE)
    slab(s, (18.2, 19.4), (y + 2.4, y + 2.9), (0.7, 13.2), COPPER)
    for k in range(8):
        px = 17.6 - k * 4.4
        py = y - max(0, (x - px) / run) * rise
        column(s, px, 13.5, 1.0, -40, py + 2.6 + (k % 2) * 0.8, STONE, (0.35, 0.1))
    for px, h in ((-18.6, 4.6), (4.2, 4)):
        column(s, px, 6.1, 1.0, -36, h, STONE, (0.3, 0.3))
    return s


# ---------------------------------------------------------------- between two houses
def lanes(lots):
    """The gaps between neighbours that face the same street: at(x, z) is a point across and along the gap (z = 0 at the fronts, inside is
    negative), wide the clear width between the walls, back where the shorter house ends."""
    out = []
    for i, q in enumerate(lots):
        a = math.radians(q["yaw"])
        u, f, best = np.array((math.cos(a), -math.sin(a))), np.array((math.sin(a), math.cos(a))), None
        for r in lots:
            if r is q or abs((q["yaw"] - r["yaw"] + 180) % 360 - 180) > 12:
                continue
            d = np.array(r["at"]) - q["at"]
            step, gap = d @ f + (r["deep"] - q["deep"]) / 2, d @ u - (q["wide"] + r["wide"]) / 2
            if d @ u > 0 and abs(step) < 10 and gap < 29 and (best is None or gap < best[0]):
                best = gap, step, r
        if best:
            gap, step, r = best
            front, back_ = min(0, step), max(-q["deep"], step - r["deep"])
            foot = np.array(q["at"]) + u * (q["wide"] + gap) / 2 + f * (q["deep"] / 2 + front)
            out.append(dict(foot=foot, u=u, f=f, yaw=q["yaw"], wide=gap + 0.5, back=back_ - front, fall=abs(q["high"] - r["high"])))
    return out


def lane_point(n, x, z):
    return n["foot"] + n["u"] * x + n["f"] * z


def lane_ground(n, x, z, half=0.6, deep=0.6):
    return max(ground(*lane_point(n, x + a * half, z + b * deep)) for a in (-1, 0, 1) for b in (-1, 0, 1))


def lane_gate(half):
    """Stands in a gap between two houses: grown posts, a riveted girder that carries the mains across, a lamp in a cage, and an iron leaf that
    was swung in against the wall and never closed since. The way through stays open."""
    s = Shape()
    for a in (-1, 1):
        column(s, a * (half - 0.75), 0, 0.85, -12, 11.2, STONE, (0.1, 0.1))
        column(s, a * (half - 0.6), 1.1, 0.6, -12, 3.4 + a, ASH, (0.2, 0.3))
        for y in (2.2, 8.4):
            tube(s, [(a * (half - 0.75), y, 0), (a * (half - 0.75), y + 0.5, 0)], 1.0, BRASS, 6)
        s.hull([(a * x, y, z) for x, y in ((half - 1.4, 8.2), (half - 1.4, 10.4), (half - 3.0, 10.4)) for z in (-0.3, 0.3)], IRON)
    for z in (-0.6, 0.42):
        block(s, (-half, half), (10.3, 12.1), (z, z + 0.18), IRON, "lr")
    for y in (10.1, 12.05):
        block(s, (-half, half), (y, y + 0.24), (-0.85, 0.85), shade(IRON, 1.2), "lr")
    for x in np.linspace(-half + 1.2, half - 1.2, 4):
        block(s, (x - 0.14, x + 0.14), (10.35, 12.05), (0.6, 0.8), shade(IRON, 0.85), "ktb")
        stud(s, x + 0.6, 11.2, 0.6, 0.17)
    for y, z, q, c in ((13.0, 0.35, 0.55, IRON), (12.75, -0.62, 0.34, blend(COPPER, IRON, 0.3)), (14.0, -0.2, 0.34, RUST)):  # the mains
        tube(s, [(-half - 0.2, y, z), (half + 0.2, y, z)], q, c, 6, False)
        flange(s, (half * (0.4 if q > 0.4 else -0.35), y, z), (1, 0, 0), q * 1.45, 0.36)
    wheel_(s, -half * 0.35, 13.0, 0.75, 0.62)
    s.beam((0, 10.1, 0), (0, 9.4, 0), 0.14, COAL)  # the lamp
    F.turned(s, (0, 7.7, 0), [(0.3, 0), (0.5, 0.15), (0.36, 0.2), (0.36, 1.3), (0.66, 1.35), (0.15, 1.8)], lambda i, k: (IRON, IRON, PANE, IRON, COAL)[i], 6)
    x = -half + 1.75  # the leaf, against the left-hand wall
    for y in (0.6, 3.9, 7.4):
        block(s, (x - 0.1, x + 0.1), (y, y + 0.3), (-4.4, -0.7), RUST)
    for k in range(5):
        z = -0.95 - k * 0.82
        s.poly([(x + q, y, z + w) for y in (0.35, 8.1 - 0.12 * abs(k - 2.5)) for q, w in ((-0.08, 0), (0.08, -0.09), (0.08, 0.09))] + [(x, 8.8 - 0.12 * abs(k - 2.5), z)], [(3, 4, 1, 0), (4, 5, 2, 1), (5, 3, 0, 2), (6, 4, 3), (6, 5, 4), (6, 3, 5)], IRON)
    return s


def lane_wall():
    """Closes a wide gap at the height of a chest: plates between grown posts, 5.6 across. Good to shoot over."""
    s = Shape()
    for x, h in ((-2.7, 5.0), (2.7, 4.4)):
        column(s, x, 0, 0.8, -6, h, STONE, (0.3, 0.3))
        column(s, x * 0.8, -0.85, 0.6, -6, h - 1.6, ASH, (0.2, -0.3))
    block(s, (-2.6, 2.6), (-6, 3.3), (-0.42, 0.42), shade(SLATE, 0.8), "blr")
    for yaw in (0, 180):
        one = Shape()
        for k in range(2):
            boss(one, rect(-1.95 + k * 1.98, k * 1.98 - 0.05, 0.4, 3.0), 0.42, 0.62, tone(SLATE, 0.1), 0.02)
            for a in (-1.6, -0.4):
                stud(one, a + k * 1.98, 2.6, 0.62)
        block(one, (-2, 2), (-3, 0.35), (0.42, 0.75), tone(STONE), "kb")
        s.add(one, (0, 0, 0), yaw)
    for k in range(3):
        F.block(s, (-1.35 + k * 1.35, 3.28, 0), (1.32, 0.5, 1.25), tone(ASH, 0.1), 0.1)
    return s


def set_lanes(kit, lots):
    """Gates in the narrow gaps, low walls with a way through in the wide ones."""
    for n in lanes(lots):
        w = n["wide"]
        if w < 14.6 and n["fall"] > 7:
            continue  # one roof lies as low as the other's floor: a girder would run into it
        if w < 14.6:
            name, made = ("CH_LANE_GATE", 8.6) if w < 10.4 else ("CH_LANE_GATE_WIDE", 12.4)
            y = max(ground(*lane_point(n, a, -1.6)) for a in (-w / 2 + 1, 0, w / 2 - 1)) + 0.1
            kit.place(name, *lane_point(n, 0, -1.6), n["yaw"], y=y, scale=round(w / made, 4))
            continue
        for a in (-1, 1):
            x = a * (w / 2 - 3.1)
            kit.place("CH_LANE_WALL", *lane_point(n, x, -2), n["yaw"] + (180 if a < 0 else 0), y=lane_ground(n, x, -2, 2, 0.4) - 0.1)


# ---------------------------------------------------------------- the shell
def base():
    s = Shape()
    basalt(s, 18.7, 0.25, -29.4, -32, -0.5, 7, 5, bump=0.95, cap=DEEP)
    for z0, z1, o in ((-0.7, 0.5, "b"), (-29.7, -28.6, "b")):
        block(s, (-19, 19), (-0.8, -0.14), (z0, z1), PALE, o)
    for i in range(5):  # iron floor plates, with dark joints between them
        for j in range(3):
            x0, z1 = -17.5 + i * 7, -0.7 - j * 9.27
            c = tone((ASH, CLAY, SLATE)[(i + 2 * j) % 3], 0.05)
            s.poly([(x0 + 0.1, 0, z1 - 0.1), (x0 + 6.9, 0, z1 - 0.1), (x0 + 6.9, 0, z1 - 9.17), (x0 + 0.1, 0, z1 - 9.17)], [(0, 1, 2, 3)], c)
    return s


def stud(s, x, y, z, r=0.16, color=None):
    """A rivet head on a wall that faces +Z."""
    return s.poly([(x - r, y - r, z), (x + r, y - r, z), (x + r, y + r, z), (x - r, y + r, z), (x, y, z + r * 0.8)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color or shade(IRON, 1.5))


def wedge(s, x, half, y, z, out, color):
    """A bracket on a wall that faces +Z: how far it stands out at its foot and at its head. No back."""
    p = [(x + a * half, b, q) for a in (-1, 1) for b, q in ((y[0], z), (y[0], z + out[0]), (y[1], z + out[1]), (y[1], z))]
    return s.poly(p, [(1, 5, 6, 2), (0, 1, 2, 3), (4, 7, 6, 5), (2, 6, 7, 3), (0, 4, 5, 1)], [color, shade(color, 0.85), shade(color, 0.85), shade(color, 1.25), shade(color, 0.7)])


def post(s, x, y0, y1, z, out=0.95, wide=0.6):
    """A rolled iron buttress on a wall that faces +Z: shoe, web, flange and a splayed head. Its hidden faces are left out."""
    block(s, (x - wide * 0.6, x + wide * 0.6), (y0, y1), (z, z + out - 0.2), shade(IRON, 0.7), "btkf")
    block(s, (x - wide, x + wide), (y0, y1), (z + out - 0.2, z + out), IRON, "btk")
    for y in np.arange(y0 + 2.6, y1 - 2, 5.4):
        stud(s, x, y, z + out, 0.17)
    for a, b, k in ((y0, y0 + 1.3, 0.85), (y1 - 1.1, y1, 1.15)):
        wedge(s, x, wide + 0.32, (a, b), z, (out + 0.32, out + 0.12) if k < 1 else (out + 0.1, out + 0.5), shade(IRON, k))
    return s


def wheel_(s, x, y, z, r=0.85, color=RUST):
    """A valve's hand wheel, standing off the wall on its spindle."""
    hoop_(s, (x, y, z + 0.55), r, 0.2, color, 8)
    for k in (0, 1):
        block(s, (x - r * (0.85, 0.09)[k], x + r * (0.85, 0.09)[k]), (y - r * (0.09, 0.85)[k], y + r * (0.09, 0.85)[k]), (z + 0.6, z + 0.7), color, "klrtb")
    return tube(s, [(x, y, z), (x, y, z + 0.8)], 0.2, BRASS, 4)


def cladding(s, x, high, z, low, upper, trim, bays, main=9.3, stones=True):
    """The outer face of a wall, sized to someone who walks past it: grown stone at the foot, bolted plates up to the hand, a magma main in
    brackets over the head, brick under the eave, and in every bay one thing with a use. bays names them: WINDOW, VENT, HATCH, DUCT, DOOR."""
    edge = np.linspace(x[0] + 0.7, x[1] - 0.7, len(bays) + 1)
    if stones:
        cx = x[0]
        while cx < x[1] - 0.6:  # half columns, their heads broken
            r = min(rng.uniform(0.95, 1.4), (x[1] - cx) / 2)
            m, h, d, c = cx + r, rng.uniform(1.0, 2.7), rng.uniform(0.5, 0.95), tone((STONE, STONE, ASH, SLATE)[rng.integers(4)], 0.1)
            if not any(b == "DOOR" and abs(m - (edge[i] + edge[i + 1]) / 2) < 3.2 for i, b in enumerate(bays)):
                p = [(m + a, y, q) for y, k in ((-1.2, 0), (h, 1)) for a, q in ((-r, z), (-r * 0.5, z + d), (r * 0.5, z + d), (r, z))]
                p[5], p[6] = (p[5][0], h - 0.25, p[5][2]), (p[6][0], h - 0.4, p[6][2])
                s.poly(p, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)], [shade(c, 0.88), c, shade(c, 0.94), shade(c, 1.3)])
            cx += r * 2
    for b in edge:
        post(s, b, 0.1, high - 0.3, z)
    for a, b, what in zip(edge, edge[1:], bays):
        m, w = (a + b) / 2, b - a
        for j, (y0, y1) in enumerate(((0.3, 4.5), (4.65, main - 1.1))):  # plates, lapped and bolted
            n = 1 if j == 0 and what != "DOOR" else 2
            for k in range(n):
                l, r = a + 0.7 + (w - 1.4) * k / n + 0.06, a + 0.7 + (w - 1.4) * (k + 1) / n - 0.06
                if what == "DOOR":
                    l, r = (l, m - 3) if k == 0 else (m + 3, r)
                q = z + rng.uniform(0.14, 0.34)
                boss(s, rect(l, r, y0, y1), z, q, tone(low, 0.09), 0.02)
                for u in (l + 0.4, r - 0.4) if j else ():
                    stud(s, u, y1 - 0.45, q, 0.19)
        skip = (lambda u, v, m=m: abs(u - m) < 2.5 and main + 2.6 < v < main + 9) if what in ("WINDOW", "DOOR") else (lambda u, v, m=m: abs(u - m) < 1.6) if what == "DUCT" else None
        tiles(s, (a + 0.6, b - 0.6), (main + 1.6, high - 1.4), z, max(3, round((high - main - 3) / 2.1)), 3, upper, 0.13, skip)
        if what in ("WINDOW", "DOOR"):  # a deep furnace window: jambs, a sill to lean on, bars, a hood
            y = main + 3.4
            pane(s, rect(m - 1.5, m + 1.5, y, y + 4.6), z + 0.08)
            for k in (-1, 1):
                block(s, tuple(sorted((m + k * 1.45, m + k * 2.15))), (y - 0.5, y + 5.2), (z, z + 0.9), shade(ASH, 1.1), "kb")
            block(s, (m - 2.5, m + 2.5), (y - 1.1, y - 0.3), (z, z + 1.25), CLAY, "k")
            for k in (-0.55, 0.55):
                block(s, (m + k - 0.11, m + k + 0.11), (y - 0.3, y + 4.7), (z + 0.35, z + 0.53), COAL, "kbt")
            block(s, (m - 1.5, m + 1.5), (y + 2.1, y + 2.35), (z + 0.3, z + 0.6), COAL, "klrb")
            visor(s, m, 2.7, y + 4.8, z, 1.5, 1.7, trim)
        if what == "VENT":  # slats over a dark throat, and what it has breathed out
            pane(s, rect(m - 1.7, m + 1.7, 3.2, 6.8), z + 0.4, 0x141112)
            for y0, y1 in ((2.8, 3.3), (6.7, 7.2)):
                block(s, (m - 2.1, m + 2.1), (y0, y1), (z, z + 0.85), IRON, "k")
            for k in (-1, 1):
                block(s, tuple(sorted((m + k * 1.65, m + k * 2.1))), (3.3, 6.7), (z, z + 0.85), IRON, "kbt")
            for k in range(4):
                y = 3.45 + k * 0.84
                s.poly([(m - 1.65, y + 0.5, z + 0.42), (m + 1.65, y + 0.5, z + 0.42), (m + 1.65, y, z + 0.8), (m - 1.65, y, z + 0.8)], [(0, 3, 2, 1), (0, 1, 2, 3)], [shade(trim, 1.1), shade(trim, 0.7)])
        if what == "HATCH":  # coal goes in here: a chute with a lid on hinges
            boss(s, rect(m - 1.8, m + 1.8, 1.2, 5.4), z, z + 0.6, shade(BRASS, 0.9), 0.03)
            s.hull([(m + k * 1.45, y, z + q) for k in (-1, 1) for y, q in ((1.6, 0.6), (4.9, 0.6), (1.6, 1.15), (4.7, 0.8))], RUST)
            for k in (-0.9, 0.9):
                wedge(s, m + k, 0.15, (1.7, 5.2), z + 0.6, (0.62, 0.3), IRON)
            block(s, (m - 0.6, m + 0.6), (2.1, 2.3), (z + 1.0, z + 1.35), shade(BRASS, 1.2), "k")
        if what == "DUCT":  # out of the wall, up, and away over the eave
            tube(s, [(m, main + 3.2, z), (m, main + 3.2, z + 0.9), (m, main + 4.2, z + 1.25), (m, high + 1.4, z + 1.25)], 0.72, IRON, 6, False)
            for y in (main + 5, high - 1.6):
                flange(s, (m, y, z + 1.25), (0, 1, 0), 0.98, 0.45)
            for y in (main + 7.6, high - 3.4):
                block(s, (m - 1.15, m + 1.15), (y, y + 0.35), (z, z + 1.0), COAL, "k")
        if what == "DOOR":  # the way out to the yard, in a player's size
            boss(s, [(m - 2.9, 0.05), (m + 2.9, 0.05), (m + 2.9, 7.6), (m + 1.9, 8.9), (m - 1.9, 8.9), (m - 2.9, 7.6)], z, z + 0.6, shade(ASH, 1.05), 0.02)
            for k in range(4):
                boss(s, rect(m - 2.3 + k * 1.15 + 0.04, m - 1.15 + k * 1.15 - 0.04, 0.15, 7.7 + (0.35 if k in (1, 2) else 0)), z + 0.6, z + 0.78, tone(WOOD, 0.12), 0.02)
            for y in (1.5, 6.3):
                block(s, (m - 2.2, m + 1.5), (y, y + 0.42), (z + 0.75, z + 0.92), BRASS, "k")
            hoop_(s, (m + 1.6, 3.9, z + 0.8), 0.36, 0.12, shade(BRASS, 1.3), 8)
            visor(s, m, 3.4, 8.9, z, 1.2, 1.9, trim)
    # The main over the head, in brackets, with a valve where a hand reaches it.
    for y, r, c in ((main, 0.42, IRON), (main + 0.95, 0.27, blend(COPPER, IRON, 0.3))):
        tube(s, [(x[0] + 0.2, y, z + 1.32), (x[1] - 0.2, y, z + 1.32)], r, c, 5)
    for b in edge:
        block(s, (b - 0.2, b + 0.2), (main - 0.75, main - 0.42), (z + 0.9, z + 1.85), COAL, "k")
    flange(s, (edge[-2] + 1.6, main, z + 1.32), (1, 0, 0), 0.62, 0.4)
    v = edge[1] + 1.9
    tube(s, [(v, main, z + 1.32), (v, 4.9, z + 1.32), (v, 4.3, z + 0.2)], 0.3, IRON, 5, False)
    flange(s, (v, 7.4, z + 1.32), (0, 1, 0), 0.5, 0.4)
    wheel_(s, v, 5.9, z + 1.2, 0.7)
    block(s, (x[0] + 0.1, x[1] - 0.1), (high - 1.3, high - 0.5), (z, z + 0.5), trim, "k")
    for u in np.arange(x[0] + 2.2, x[1] - 1, 4.8):  # corbels under the eave
        wedge(s, u, 0.36, (high - 2.3, high - 0.5), z, (0.1, 1.15), shade(ASH, 0.9))
    return s


def side(low, high, trim, out):
    """One end of the shell. Its inner face is plain, for shelves to stand at; the outer one is dressed for the lane beside it. At its front
    a basalt rib has been told to climb and curl over the eave. out: 1 for the end at +X, -1 for the other."""
    s = Shape()
    block(s, (-0.5, 0.5), (0.02, HIGH - 0.03), (-29.1, -0.7), shade(low, 0.72), "bt")
    for f in (-1, 1):
        one = Shape()
        x = (0.9, 28.9) if f > 0 else (-28.9, -0.9)
        if f == out:
            cladding(one, x, HIGH, 0.5, low, high, trim, ("WINDOW", "DUCT", "HATCH") if low == BRICK else ("VENT", "WINDOW", "DUCT"))
        else:
            for k in range(4):
                a, b = (x[0] + 7 * (k + q) for q in (0.012, 0.988))
                pane(one, rect(a, b, 0.4, 8.5), 0.5 + rng.uniform(0.2, 0.36), tone(low))
            tiles(one, x, (9.8, HIGH - 0.4), 0.5, 4, 4, high)
            block(one, (x[0] + 0.1, x[1] - 0.1), (8.7, 9.7), (0.5, 0.9), trim, "klr")
        s.add(one, (0, 0, 0), 90 * f)
    tube(s, [(0, -1.5, 0.35), (0, 14, 0.35), (0, 24, 1.8), (0, 30, 2.7), (0, 34, 0.9)], [1.1, 0.95, 0.9, 0.6, 0.03], [STONE, tone(STONE), shade(STONE, 1.15), PALE], 5, False)
    return column(s, 0, -1.6, 0.98, -1.5, 18, STONE, (0.1, 0.5))


def back():
    s = Shape()
    block(s, (-17.5, 17.5), (0.02, HIGH - 0.03), (-29.1, -28.3), shade(ASH, 0.72), "btlr")
    tiles(s, (-17.3, 17.3), (0.5, 12), -28.3, 2, 4, ASH, 0.07)
    block(s, (-17.4, 17.4), (12.3, 13.3), (-28.3, -27.8), COPPER, "klr")
    one = Shape()  # the outer face: many of these backs look onto a lane
    cladding(one, (-17.4, 17.4), HIGH, 29.1, SLATE, CLAY, COPPER, ("HATCH", "DOOR", "VENT"))
    column(one, -18.3, 29.2, 1.1, -1.5, 24, STONE, (0.3, 0.5))
    return s.add(one, (0, 0, 0), 180)


def lintel():
    """Over the open front, between the walls. It carries the street's magma main, a hood against falling ash, and the round frame every
    trade shows its sign in."""
    s = Shape()
    block(s, (-17.45, 17.45), (HEAD, HIGH - 0.04), (-1.8, -0.6), shade(SLATE, 0.8), "lr")
    block(s, (-17.4, 17.4), (HEAD - 0.12, HEAD + 0.9), (-2, -0.35), BRASS, "tlr")
    n = 5
    line = [(18.7, -0.6), (18.2, 1.9), (17.1, 3.9), (HEAD + 0.1, 4.9), (17.3, 1.8), (17.6, -0.6)]
    for k in range(n):  # the hood
        x0, x1 = -16.9 + 33.8 * k / n + 0.05, -16.9 + 33.8 * (k + 1) / n - 0.05
        c, m = sheet(COPPER), len(line)
        pts = [(x, y, z) for x in (x0, x1) for y, z in line]
        faces = [((j + 1) % m, (j + 1) % m + m, j + m, j) for j in range(m - 1)]
        cols = [shade(c, (1.05, 1.0, 0.92, 0.72, 0.72)[j]) for j in range(m - 1)]
        if k in (0, n - 1):
            faces, cols = faces + [tuple(range(m - 1, -1, -1)) if k == 0 else tuple(range(m, 2 * m))], cols + [shade(c, 0.8)]
        s.poly(pts, faces, cols)
    tube(s, [(-17.2, 20.2, 0.75), (17.2, 20.2, 0.75)], 0.85, IRON, 6, False)
    for x in (-15.6, 15.6):
        tube(s, [(x - 0.35, 20.2, 0.75), (x + 0.35, 20.2, 0.75)], 1.2, BRASS, 5)
    pane(s, round_(5.1, (0, SIGN_Y), 10), 0.35, DEEP)
    hoop_(s, (0, SIGN_Y, 0.2), 5.6, 0.7, BRASS)
    pane(s, [(math.cos(t) * 5.6, SIGN_Y + math.sin(t) * 5.6) for t in np.arange(10)[::-1] * math.pi / 5], 0.2, shade(BRASS, 0.6))  # its back
    for a in (-1, 1):  # the pipe feeds the frame
        tube(s, [(a * 9, 20.4, 0.75), (a * 7.4, 22.6, 0.75), (a * 5.4, 23.4, 0.7)], 0.5, IRON, 4, False)
    return s


def front_glow():
    """Slots in the main, the light round the sign and the windows of the storey over it: the same on every front, so one mesh."""
    s = Shape()
    for x in (-13.4, 13.4):
        boss(s, rect(x - 2.1, x + 2.1, 19.85, 20.55), 1.35, 1.72, LIGHT)
    for x in (-3.5, 0, 3.5):
        boss(s, rect(x - 1.2, x + 1.2, 18.95, 19.35), 1.5, 1.85, LIGHT)
    for k in range(6):
        a, b = (math.pi * (k + f) / 3 for f in (0.14, 0.86))
        m = (a + b) / 2
        pts = [(math.cos(t) * r, SIGN_Y + math.sin(t) * r, 0.66) for r, t in ((4.75, a), (4.75, m), (4.75, b), (4.1, b), (4.1, m), (4.1, a))]
        s.poly(pts, [(0, 1, 4, 5), (1, 2, 3, 4)], LIGHT)
    for x in (-14, -8.2, 8.2, 14):
        pane(s, rect(x - 1.8, x + 1.8, HIGH + 1.7, HIGH + 4.7), -0.44, LIGHT)
    for c in range(len(s.colors)):
        s.colors[c] = LIGHT  # Neon has no shaded sides
    return s


def jamb():
    """Half of a closed front, the same both ways round: it stands to the left and to the right of a door."""
    s, w = Shape(), 6
    block(s, (-w, w), (0.02, HEAD - 0.16), (-1.7, -0.7), shade(SLATE, 0.75), "bt")
    for k in range(2):
        boss(s, rect(-5.9 + 6 * k, -0.1 + 6 * k, 0.3, 5.4), -0.7, -0.35, tone(ASH), 0.03)
    tiles(s, (-w, w), (5.8, HEAD - 0.4), -0.7, 3, 3, BRICK)
    port(s, 0, 10.6, 3, -0.4)
    visor(s, 0, 3.6, 13.6, -0.6, 1.8, 1.8, COPPER)
    one = Shape()
    port(one, 0, 10.6, 2.6, 1.75)
    s.add(one, (0, 0, 0), 180)
    for x in (-w + 0.8, w - 0.8):
        column(s, x, -0.35, 0.75, -1, HEAD - 0.3, STONE, (0, 0.1))
    return s


def door():
    """Its hinge is at x = 0; closed, it reaches to +X and faces +Z."""
    s = Shape()
    slab(s, (0.08, 10.6), (0.12, HEAD - 0.4), (-0.3, 0.3), UMBER)
    for yaw, x0 in ((0, 0), (180, -10.7)):
        one = Shape()
        for y0, y1, c in ((0.6, 5, TEAL), (5.6, 11, ORANGE), (11.6, 15.6, TEAL)):
            boss(one, rect(x0 + 0.7, x0 + 10, y0, y1), 0.3, 0.6, c, 0.05)
        hoop_(one, (x0 + 5.35, 8.3, 0.6), 2, 0.5, BRASS, 6)
        s.add(one, (0, 0, 0), yaw)
    return s


# ---------------------------------------------------------------- what stands on the shell; y = 0 is the top of its walls
def attic(s, wall, trim):
    """The low storey over every front, whose windows are lit by front_glow()."""
    slab(s, (-18.6, 18.6), (0, 6.4), (-29.3, -1.1), shade(wall, 0.75))
    for x in (-10, 0, 10):  # the ceiling of the room below
        block(s, (x - 0.5, x + 0.5), (-0.7, 0), (-28, -2), IRON, "tkf")
    for x in (-14, -8.2, 8.2, 14):
        boss(s, rect(x - 2.3, x + 2.3, 1.2, 5.2), -1.1, -0.72, PALE, 0.04)
        visor(s, x, 2.6, 5, -1.1, 1.2, 1.4, trim)
    for yaw, half, q, n in ((90, 14, 18.6, 4), (270, 14, 18.6, 4), (180, 18.4, 29.3 + 0.0, 5)):
        one = Shape()
        tiles(one, (-half, half), (0.3, 6.1), q, 2, n, wall)
        s.add(one, (0, 0, MID if half < 15 else 0), yaw)
    for z0, z1 in ((-1.3, -0.1), (-29.9, -28.9)):
        slab(s, (-19, 19), (6.3, 7.3), (z0, z1), trim)
    return s


def top_saw():
    """A factory roof: three teeth whose glass looks out sideways, and two stacks behind."""
    s = attic(Shape(), BRICK, COPPER)
    for k in range(3):
        a, b = -18.8 + 12.55 * k, -18.8 + 12.55 * (k + 1) - 0.05
        s.hull([(x, y, z) for z in (-0.9, -29.4) for x, y in ((a, 6.4), (b, 6.4), (b, 8.2), (a + 1.6, 16.2), (a + 0.3, 15.6))], COAL)
        slope = ((a + 1.4, 16.1), (b - 0.05, 8.1))
        for j in range(3):  # sheets on the slope
            z0, z1, h = -0.5 - 9.75 * j, -0.5 - 9.75 * (j + 1) + 0.12, rng.uniform(0.3, 0.6)
            (x0, y0), (x1, y1) = slope
            c = tone(UMBER if j % 2 else RUST, 0.08)
            s.poly([(x0, y0 + h, z0), (x1, y1 + h, z0), (x1, y1 + h, z1), (x0, y0 + h, z1), (x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], [(0, 4, 5, 1), (0, 1, 2, 3), (1, 5, 6, 2), (2, 6, 7, 3), (0, 3, 7, 4)], [c, c, shade(c, 0.85), shade(c, 0.9), shade(c, 0.85)])
        one = Shape()
        for j in range(2):
            boss(one, rect(j * 13.8 - 13.5, j * 13.8 - 0.3, 8, 14.6), 0, 0.3, BRASS, 0.04)
            for q in range(3):
                pane(one, rect(j * 13.8 - 12.9 + 4.1 * q, j * 13.8 - 9.2 + 4.1 * q, 8.6, 14), 0.42, shade(PANE, 0.9 + 0.05 * (j + q)))
        s.add(one, (a + 0.05, 0, MID), -90)
        port(s, a + 4.4, 10.2, 2.4, -0.9, COPPER)
        tube(s, [(a + 0.7, 6.8, -0.4), (a + 0.7, 16.4, -0.4), (b - 0.2, 8.2, -0.4)], 0.5, BRASS, 4, False)
    for x, y in ((-8.5, 27), (12, 23)):
        chimney(s, x, -24, 2.3, 7, y, BRICK)
    return s


def top_hood():
    """The city's own roof: a foundry hood of patinated copper drawn up into one great flue."""
    s = attic(Shape(), CLAY, BRASS)
    rects = [(19, 14.8, 7), (18.7, 14.5, 8.4), (13.2, 10.4, 11.2), (8.8, 7.2, 15), (6, 5.2, 19.4), (4.7, 4.3, 24)]
    one = loft(Shape(), rects, (COPPER, shade(COPPER, 0.86), shade(COPPER, 1.12)))
    seams(one, rects, BRASS, 0.45)
    loft(one, [(5.2, 4.8, 23.4), (5.9, 5.5, 24.6), (5.9, 5.5, 26), (4.8, 4.4, 27)], (BRASS, shade(BRASS, 0.9)), 1, 1, ORANGE)
    for x in (-8, 0, 8):  # louvres in the front slope
        boss(one, rect(x - 2.4, x + 2.4, 9.6, 12.6), 9, 14, COAL)
        pane(one, rect(x - 1.9, x + 1.9, 10, 11.9), 14.12)
        visor(one, x, 2.9, 12.4, 13.4, 1.2, 1.8, BRASS)
    return s.add(one, (0, 0, MID))


def vault(s, half, high, y, z0, z1, colors, bands=3, n=8, rim=COAL, power=0.8):
    """A half round roof along z; returns its outline."""
    a = [math.pi * (1 - k / n) for k in range(n + 1)]
    line = [(math.cos(t) * half, y + math.sin(t) ** power * high) for t in a]
    zs = np.linspace(z0, z1, bands + 1)
    for j, (p, q) in enumerate(zip(zs, zs[1:])):
        for k, ((x0, y0), (x1, y1)) in enumerate(zip(line, line[1:])):
            s.poly([(x0, y0, p), (x1, y1, p), (x1, y1, q), (x0, y0, q)], [(0, 1, 2, 3)], sheet(colors))
    for z in ([z0 - 0.6, *zs[1:-1], z1 + 0.6]):  # hoops over the sheets
        inside = [z, 0.99] if z in (z0 - 0.6, z1 + 0.6) else None
        a, b = 0.55 if z == z0 - 0.6 else 0.4, -0.55 if z == z1 + 0.6 else -0.4  # the outer ones stand before the end walls
        pts = [(x * m, y + (h - y) * m, z + d) for x, h in line for m, d in ((0.94 if inside else 0.99, a), (1.035, a), (1.035, b), (0.94 if inside else 0.99, b))]
        faces = [(4 * k + j, 4 * k + 4 + j, 4 * k + 5 + j, 4 * k + 1 + j) for k in range(n) for j in range(3)]
        s.poly(pts, faces, rim)
    return line


def top_vault():
    """A round roof like half a boiler, with a fan of furnace glass in its front and a pair of stacks."""
    s = attic(Shape(), SLATE, RUST)
    line = vault(s, 18.6, 10.5, 7, -1.2, -29.2, (RUST, shade(RUST, 0.84), shade(RUST, 1.14)), 2, rim=BRASS)
    for z, order in ((-1.4, 1), (-29, -1)):
        s.poly([(x, y, z) for x, y in line], [tuple(range(len(line)))[::-order]], shade(SLATE, 0.8))
    for k in range(5):  # the fan
        a, b = (math.pi * (k + f) / 5 for f in (0.07, 0.93))
        pts = [(math.cos(t) * r * 1.5, 7.7 + math.sin(t) * r) for r, t in ((3.6, a), (7.2, a), (7.2, b), (3.6, b))]
        boss(s, pts, -1.4, -1.0, BRASS, 0.02)
        c = np.mean(pts, 0)
        pane(s, [tuple(c + (np.array(p) - c) * 0.82) for p in pts], -0.88)
    for z, y in ((-8, 27), (-19, 23)):
        chimney(s, 13, z, 2.4, 10, y, CLAY if y > 25 else BRICK)
    block(s, (-7, 4), (16.6, 19), (-24, -6), COAL, "bt")  # a ridge vent
    slab(s, (-7.8, 4.8), (19, 19.9), (-24.8, -5.2), RUST)
    return s


def top_guard():
    """A keep's head: basalt grown up all round into a crown, and a watch lantern under a copper cap."""
    s = attic(Shape(), ASH, RUST)
    slab(s, (-17, 17), (7.2, 9), (-27.8, -2.6), DEEP)
    for k in range(9):
        x = -17.6 + 4.4 * k
        h = 13.6 + (3.4, 0, 2, -1, 4.6, -1, 2, 0, 3.4)[k]
        for z, d in ((-1.7, 0.7), (-28.4, -0.7)):
            column(s, x, z, 1.75, 6.5, h + rng.uniform(-0.6, 0.6), STONE, (0, d), 0.9)
    for k in range(5):
        for a in (-1, 1):
            column(s, a * 17.6, -5.6 - 4.6 * k, 1.75, 6.5, 12.6 + (k * 7 % 4), STONE, (0.7 * a, 0), 0.9)
    mix = lambda i, k: (SLATE, BRASS, ASH if k % 2 else COAL, ASH if k % 2 else PANE, BRASS, COPPER, shade(COPPER, 0.86 + 0.2 * (k % 2)), COPPER, BRASS)[i]  # noqa: E731
    lathe(s, (0, 0, MID), [(9.4, 8.8), (8.2, 15), (9, 15.2), (8.8, 16.6), (8.8, 21.8), (10.6, 22), (10.8, 23), (5.4, 26.4), (2, 31), (0.1, 37)], mix, 8)
    for k in range(8):
        a = math.radians(45 * k)
        x, z = math.sin(a), math.cos(a)
        tube(s, [(x * 9.4, 10, MID + z * 9.4), (x * 9.6, 20, MID + z * 9.6), (x * 11.6, 25, MID + z * 11.6), (x * 9.4, 29.5, MID + z * 9.4)], [0.8, 0.7, 0.6, 0.03], STONE, 4, False)
    return s


def top_inn():
    """Two more floors of rooms with a gallery, under a hood in two tiers and a flue at each end."""
    s = attic(Shape(), BRICK, COPPER)
    slab(s, (-17.2, 17.2), (7.2, 17), (-28, -4), shade(ASH, 0.85))
    slab(s, (-18.9, 18.9), (7.3, 8), (-4, 0.6), PALE)
    slab(s, (-18.9, 18.9), (10.4, 10.9), (-0.1, 0.5), BRASS)
    for k in range(9):
        column(s, -18.4 + 4.6 * k, 0.2, 0.55, 7.8, 11.5 if k % 4 else 18.6, STONE, (0, 0.1))
    for x in (-13.6, -6.8, 0, 6.8, 13.6):
        slot(s, x, 9.6, 3, 4.8, -4, PALE, COPPER if x else ORANGE)
    for f in (-1, 1):
        one = Shape()
        for z in (-7, 0, 7):
            slot(one, z, 10, 3, 4.4, 0, PALE, COPPER)
        s.add(one, (17.2 * f, 0, -16), 90 * f)
    rects = [(19.4, 15.2, 17), (19, 14.8, 18.4), (14.2, 11, 21.4), (11.8, 8.8, 25)]
    one = loft(Shape(), rects, (COPPER, shade(COPPER, 0.86), shade(COPPER, 1.12)), 6, 4)
    seams(one, rects, BRASS)
    loft(one, [(11.4, 8.4, 24.8), (11.4, 8.4, 28)], (BRICK, shade(BRICK, 1.12)), 6, 4)
    for x in (-8, -2.7, 2.7, 8):
        pane(one, rect(x - 1.8, x + 1.8, 25.8, 27.3), 8.55)
    rects = [(13.8, 10.6, 28), (13.4, 10.2, 29.2), (8.6, 5.6, 32.4), (6.4, 2.4, 37), (5.8, 0.6, 39.6)]
    loft(one, rects, (RUST, shade(RUST, 0.86), shade(RUST, 1.14)), 6, 4)
    seams(one, rects, BRASS)
    s.add(one, (0, 0, MID))
    for x, y in ((-15.4, 34), (15.4, 38)):
        chimney(s, x, -22, 2.1, 17.5, y, CLAY)
    return s


# ---------------------------------------------------------------- shop fittings, at a player's size
def counter():
    """Stands across the front, waist high, with the seller's floor clear behind it."""
    s = Shape()
    block(s, (-6.6, 6.6), (0.05, 3.2), (-1, 0.9), SLATE, "bt")
    for k in range(5):  # furnace doors on its front
        x = k * 2.6 - 5.2
        boss(s, rect(x - 1.1, x + 1.1, 0.7, 2.9), 0.9, 1.15, (COPPER, RUST)[k % 2], 0.06)
        pane(s, rect(x - 0.6, x + 0.6, 1.6, 1.95), 1.27, BRASS)
    slab(s, (-7.2, 7.2), (3.2, 3.8), (-1.5, 1.6), PALE)
    block(s, (-7, 7), (2.92, 3.24), (-1.3, 1.45), BRASS, "t")
    for x in (-7, 7):
        for z, h in ((0.9, 4.6), (-0.7, 5.4)):
            column(s, x, z, 0.75, 0.02, h, STONE, (0.2, 0.2))
    return s


def shelf():
    """Stands against a wall. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    block(s, (-3.7, 3.7), (0.05, 11.4), (0.05, 0.35), UMBER, "bk")
    block(s, (-3.75, 3.75), (0.05, 2.6), (0.3, 2.3), SLATE, "btk")
    for k in (-1, 0, 1):
        boss(s, rect(k * 2.45 - 1.05, k * 2.45 + 1.05, 0.6, 2.2), 2.3, 2.5, COPPER, 0.08)
    for y in (2.6, 5.6, 8.6):
        block(s, (-3.9, 3.9), (y, y + 0.35), (0.1, 2.6), PALE, "klr")
    return tube(s, [(-3.95, 0.05, 1.4), (-3.95, 12.2, 1.4), (3.95, 12.2, 1.4), (3.95, 0.05, 1.4)], 0.42, BRASS, 4, False)


def rack():
    """An iron panel on the wall with brass arms, for blades and shields."""
    s = Shape()
    boss(s, [(-5.6, 2.8), (5.6, 2.8), (5.6, 11), (3.8, 12.6), (-3.8, 12.6), (-5.6, 11)], 0.05, 0.5, IRON, 0.03)
    for y in (4.6, 9):
        slab(s, (-5.7, 5.7), (y, y + 0.4), (0.45, 0.95), BRASS)
        for x in (-4, 0, 4):
            boss(s, rect(x - 0.7, x + 0.7, y, y + 0.5), 0.9, 1.6, PALE)
    slab(s, (-5.8, 5.8), (0.05, 2.7), (0.05, 2), SLATE)
    slab(s, (-6, 6), (2.7, 3.05), (0.05, 2.3), COPPER)
    return s


def pedestal():
    s = Shape()
    for x, z, h in ((0.9, 0.7, 1.7), (-1.0, 0.8, 1.2)):
        column(s, x, z, 1.0, 0.03, h, STONE)
    return spun(s, (0, 0, 0), [(1.15, 0.03), (0.95, 3), (1.75, 3.1), (1.75, 3.4)], lambda i, k: (tone(STONE, 0.09), BRASS, BRASS)[i], 6)


def good_sword():
    """Hangs point down from its guard at y = 5."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.65, 5, 0), (0.65, 5, 0), (0, 5, 0.18), (0, 5, -0.18), (-0.8, 1.6, 0), (0.8, 1.6, 0), (0, 1.6, 0.14), (0, 0.1, 0))], 0xDAD2C6)
    slab(s, (-1.4, 1.4), (5, 5.45), (-0.26, 0.26), BRASS)
    return tube(s, [(0, 5.4, 0), (0, 6.7, 0), (0, 7.2, 0)], [0.22, 0.22, 0.42], [ORANGE, BRASS], 5)


def good_shield():
    """Faces +Z; y = 0 is its lowest point."""
    s = Shape()
    boss(s, [(0, 0), (1.7, 1.6), (1.7, 3.8), (0.8, 4.4), (-0.8, 4.4), (-1.7, 3.8), (-1.7, 1.6)], 0, 0.35, BRASS)
    boss(s, [(0, 0.6), (1.3, 1.8), (1.3, 3.6), (0.6, 4), (-0.6, 4), (-1.3, 3.6), (-1.3, 1.8)], 0.35, 0.7, TEAL, 0.25)
    boss(s, round_(0.55, (0, 2.5), 6), 0.65, 1.05, ORANGE, 0.3)
    return s.poly([(0, 0, 0), (1.7, 1.6, 0), (1.7, 3.8, 0), (0.8, 4.4, 0), (-0.8, 4.4, 0), (-1.7, 3.8, 0), (-1.7, 1.6, 0)], [tuple(range(6, -1, -1))], UMBER)


def good_flask():
    s = Shape()
    return spun(s, (0, 0, 0), [(0.5, 0), (0.88, 0.6), (0.3, 1.4), (0.3, 1.8), (0.42, 2.2)], lambda i, k: (TEAL, shade(TEAL, 1.25 if k % 2 else 1.08), PALE, WOOD)[i], 5)


def good_loaf():
    """Bread baked on the pipes: black crust, pale where it split."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-1.05, 0, -0.5), (1.05, 0, -0.5), (-1.05, 0, 0.5), (1.05, 0, 0.5), (-0.7, 0.8, 0), (0.7, 0.8, 0))], 0xB97B42)
    for x in (-0.36, 0.36):
        s.hull([(x + a, y, z) for a in (-0.12, 0.12) for y, z in ((0.3, -0.42), (0.92, 0), (0.3, 0.42))], 0xE9C98C)
    return s


def good_scroll():
    s = Shape()
    for x0, x1, r, c in ((-1.3, 1.3, 0.36, 0xE3D3AC), (-0.25, 0.25, 0.46, ORANGE)):
        tube(s, [(x0, 0.42, 0), (x1, 0.42, 0)], r, c, 5)
    return s


def good_trinket():
    """A ring standing in a dish, its stone up."""
    s = Shape()
    slab(s, (-0.75, 0.75), (0, 0.4), (-0.55, 0.55), RUST)
    ring(s, (0, 1.05, -0.12), 0.75, 0.24, BRASS, 6)
    return s.hull([(x, y, z) for x, y, z in ((-0.42, 1.95, 0), (0.42, 1.95, 0), (0, 1.95, 0.42), (0, 1.95, -0.42), (0, 2.45, 0), (0, 1.45, 0))], TEAL)


def good_robe():
    """A coat on a stand, orange over coal, as worn beside the pipes."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.9, 0.0), (0.25, 0.3), (0.2, 1.1), (1.5, 1.2), (1.05, 3.1), (1.2, 4.3), (0.4, 4.9), (0.5, 5.2)], lambda i, k: (COAL, COAL, UMBER, ORANGE if k % 3 else COAL, ORANGE if k % 3 else COAL, BRASS, BRASS)[i], 6)
    for a in (-1, 1):
        tube(s, [(a * 0.9, 4.3, 0), (a * 1.7, 2.6, 0.2)], [0.55, 0.45], ORANGE, 5)
    return flange(s, (0, 3.1, 0), (0, 1, 0), 1.15, 0.35)


def gear():
    """The sign of every workshop: a brass wheel that turns in the frame over its front."""
    s = Shape()
    n = 8
    rim = [(math.cos(2 * math.pi * (k + f) / n) * r, math.sin(2 * math.pi * (k + f) / n) * r) for k in range(n) for f, r in ((0.0, 3.0), (0.12, 3.7), (0.42, 3.7), (0.54, 3.0))]
    m = len(rim)
    pts = [(x, y, z) for z in (-0.3, 0.3) for x, y in rim] + [(x * 1.9, y * 1.9, 0.3) for x, y in ((math.cos(2 * math.pi * k / m), math.sin(2 * math.pi * k / m)) for k in range(m))]
    faces = [(k, (k + 1) % m, (k + 1) % m + m, k + m) for k in range(m)] + [(k + m, (k + 1) % m + m, (k + 1) % m + 2 * m, k + 2 * m) for k in range(m)]
    s.poly(pts, faces, [shade(BRASS, 0.8)] * m + [shade(BRASS, 0.95 + 0.1 * (k // 4 % 2)) for k in range(m)])
    for k in range(3):
        a = math.pi * k / 3
        c, q = math.cos(a) * 2.2, math.sin(a) * 2.2
        s.beam((-c, -q, 0.03 * k), (c, q, 0.03 * k), 0.5, PALE)
    return flange(s, (0, 0, 0), (0, 0, 1), 0.95, 1.0, ORANGE)


def sign_beast():
    """The horned head of the ore beasts, for the stables."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-1.3, 1.4, 0), (1.3, 1.4, 0), (-1.5, 0.2, 0), (1.5, 0.2, 0), (-0.8, -2.8, 0), (0.8, -2.8, 0), (0, 1.2, 1.1), (-0.7, -2.6, 1.0), (0.7, -2.6, 1.0), (0, 0, 1.2))], CLAY)
    for a in (-1, 1):
        tube(s, [(a * 1.2, 0.9, 0.3), (a * 2.9, 1.2, 0.4), (a * 3.3, 3.2, 0.5)], [0.7, 0.5, 0.03], PALE, 5, False)
        s.hull([(a * x, y, z) for x, y, z in ((0.55, 0.3, 1.0), (1.2, 0.7, 0.8), (1.15, 0.1, 0.9), (0.8, 0.4, 1.35))], ORANGE)
    return ring(s, (0, -3.1, 0.7), 0.85, 0.25, BRASS, 6)


# ---------------------------------------------------------------- the crafts: each a machine that shows its trade, and what glows in it
def glow_box(s, x, y, z):
    return slab(s, x, y, z, LIGHT)


def tub(s, at, r=1.1, high=2.4, inside=0x2C4A4C):
    """A riveted iron tub with something in it; thriftier than a barrel of staves."""
    F.turned(s, at, [(r * 0.92, 0.02), (r, 0.3), (r, high - 0.35), (r * 1.09, high - 0.3), (r * 1.09, high), (r * 0.9, high), (r * 0.88, high - 0.3)], lambda i, k: (COAL, tone(IRON, 0.1), BRASS, BRASS, shade(BRASS, 1.2), COAL)[i], 12)
    return s.poly([(at[0] + math.sin(a) * r * 0.9, at[1] + high - 0.24, at[2] + math.cos(a) * r * 0.9) for a in np.arange(10) * math.pi / 5], [tuple(range(10))], inside)


def bench(s, at, yaw=0, wide=6.0):
    """A bench at the height of a hand, with a vise, a drawer and a shelf of offcuts under it."""
    one, high = Shape(), F.SIZE["bench"]
    F.block(one, (0, high - 0.36, 0), (wide, 0.36, 2.0), tone(WOOD, 0.05), 0.07)
    for x in (-wide / 2 + 0.4, wide / 2 - 0.4):
        for z in (-0.72, 0.72):
            block(one, (x - 0.2, x + 0.2), (0.02, high - 0.36), (z - 0.2, z + 0.2), IRON, "bt")
    block(one, (-wide / 2 + 0.3, wide / 2 - 0.3), (0.7, 0.85), (-0.8, 0.8), shade(WOOD, 0.8), "b")
    block(one, (-1.1, 0.9), (high - 0.95, high - 0.4), (0.2, 0.95), tone(WOOD, 0.1), "tk")
    for x, w in ((-2.1, 0.9), (0.9, 1.4)):
        F.block(one, (x, 0.86, 0), (w, 0.6, 0.9), tone(IRON, 0.1), 0.07)
    F.block(one, (wide / 2 - 0.9, high, 0.75), (0.75, 0.55, 0.5), IRON, 0.07)
    F.block(one, (wide / 2 - 0.9, high - 0.1, 1.25), (0.75, 0.65, 0.3), shade(IRON, 1.2), 0.07)
    F.bar(one, [(wide / 2 - 0.9, high + 0.1, 1.4), (wide / 2 - 0.9, high + 0.1, 1.85)], 0.09, STEEL, 5)
    return s.add(one, at, yaw)


def tool_rail(s, at, yaw=0, count=6, long=5.2):
    """Tongs, hammers and hooks hung on a flat bar, where a hand can take them. at is the middle of the bar, on the wall."""
    one = Shape()
    for y in (0, -1.5):
        block(one, (-long / 2, long / 2), (y, y + 0.28), (0, 0.22), WOOD, "k")
    for k in range(count):
        x, high = -long / 2 + 0.5 + (long - 1) * k / (count - 1), 1.8 + 0.4 * (k * 7 % 3)
        one.beam((x, 0.2, 0.4), (x, -high, 0.4), 0.15, STEEL if k % 3 == 1 else WOOD)
        if k % 3 == 0:
            F.block(one, (x, -high - 0.3, 0.42), (0.9, 0.42, 0.42), IRON, 0.05)
        elif k % 3 == 1:  # tongs: a second arm and a jaw
            one.beam((x + 0.32, 0.1, 0.42), (x, -high * 0.6, 0.42), 0.13, STEEL)
            F.bar(one, [(x, -high * 0.6, 0.42), (x - 0.22, -high, 0.42), (x + 0.02, -high - 0.45, 0.42)], 0.08, STEEL, 5)
        else:
            F.stack(one, (x, -high - 0.5, 0.42), [(0, 0.62, 0.62, 0.12), (0.62, 0.62, 0.62, 0.12)], RUST)
    return s.add(one, at, yaw)


def hoist(s, x0, x1, y, z, at, hook):
    """A travelling chain hoist: a rolled beam on two posts, a trolley at `at`, and its hook at that height."""
    for a, b in ((y, y + 0.22), (y + 1.1, y + 1.32)):
        block(s, (x0, x1), (a, b), (z - 0.5, z + 0.5), BRASS if a == y else IRON)
    block(s, (x0, x1), (y + 0.2, y + 1.12), (z - 0.12, z + 0.12), shade(IRON, 0.8), "bt")
    for x in (x0 + 0.5, x1 - 0.5):
        s.hull([(x + a * w, q, z + b * w) for a in (-1, 1) for b in (-1, 1) for q, w in ((0.03, 0.75), (0.8, 0.45))], COAL)
        block(s, (x - 0.35, x + 0.35), (0.7, y), (z - 0.35, z + 0.35), IRON, "bt")
        s.beam((x, y - 2.6, z), (x + (2.2 if x == x0 + 0.5 else -2.2), y + 0.1, z), 0.4, IRON)
    s.hull([(at + a * w, q, z + b * 0.75) for a in (-1, 1) for b in (-1, 1) for q, w in ((y - 0.2, 0.7), (y - 1.5, 1.0), (y - 2.1, 0.7))], RUST)  # the winding gear
    tube(s, [(at - 0.5, y - 1.2, z + 0.7), (at - 0.5, y - 1.2, z + 1.15)], 0.62, BRASS, 8)
    for a in (-0.7, 0.7):
        tube(s, [(at + a, y + 0.42, z - 0.75), (at + a, y + 0.42, z + 0.75)], 0.34, COAL, 7)
        for b in (-0.68, 0.68):
            s.beam((at + a, y + 0.4, z + b), (at + a * 0.7, y - 0.5, z + b), 0.2, IRON)
    F.chain(s, (at, y - 2, z), (at, hook + 1.2, z), 0.42, shade(IRON, 1.35))
    F.chain(s, (at - 0.9, y - 1.6, z + 0.95), (at - 0.75, 3.4, z + 0.95), 0.2, shade(IRON, 1.5))
    s.hull([(at + a * w, q, z + b * 0.4) for a in (-1, 1) for b in (-1, 1) for q, w in ((hook + 1.3, 0.3), (hook + 0.9, 0.55), (hook + 0.4, 0.3))], BRASS)
    return F.bar(s, [(at, hook + 0.5, z), (at, hook + 0.1, z), (at + 0.35, hook - 0.3, z), (at + 0.1, hook - 0.65, z), (at - 0.4, hook - 0.4, z)], 0.14, STEEL, 6)


def ladle(s, at, k=1.0):
    """A pouring pot on its bail: thick lip, spout, trunnions and a tilting wheel. at is the middle of its foot; hung by the bail 5.1 k over it."""
    x, y, z = at
    skin = lambda i, j: (COAL, tone(IRON, 0.05), tone(IRON, 0.05), RUST, IRON, shade(IRON, 1.25), shade(IRON, 1.4), COAL)[i]  # noqa: E731
    F.turned(s, at, [(q * k, h * k) for q, h in ((0.85, 0), (1.15, 0.2), (1.3, 1.0), (1.42, 1.2), (1.42, 1.65), (1.45, 2.3), (1.62, 2.4), (1.62, 2.7), (1.3, 2.7), (1.26, 2.45))], lambda i, j: skin(min(i, 7), j), 14)
    s.poly([(x + math.sin(a) * 1.28 * k, y + 2.52 * k, z + math.cos(a) * 1.28 * k) for a in np.arange(12) * math.pi / 6], [tuple(range(12))], 0xD9632A)
    s.hull([(x + a * k, y + b * k, z + c * k) for a, b, c in ((-0.45, 2.7, 1.4), (0.45, 2.7, 1.4), (-0.45, 1.9, 1.35), (0.45, 1.9, 1.35), (-0.2, 2.72, 2.25), (0.2, 2.72, 2.25), (0, 2.3, 2.05))], shade(IRON, 1.2))
    for a in (-1, 1):
        tube(s, [(x + a * 1.3 * k, y + 1.45 * k, z), (x + a * 2.1 * k, y + 1.45 * k, z)], 0.3 * k, BRASS, 7)
        block(s, tuple(sorted((x + a * 1.72 * k, x + a * 1.95 * k))), (y + 1.1 * k, y + 4.2 * k), (z - 0.22 * k, z + 0.22 * k), IRON)
    s.hull([(x + a * 1.98 * k, y + b * k, z + c * 0.24 * k) for a in (-1, 1) for b in (4.1, 4.5) for c in (-1, 1)], IRON)
    F.hoop(s, (x + 2.1 * k, y + 1.45 * k, z), 0.7 * k, 0.12 * k, 0.12 * k, RUST, 10, roll=-90)
    return s


def smith():
    """A magma hearth at the height of a hand, a power hammer, a hoist with a full ladle over the moulds, a cooling rack, and the smith's own
    anvil. The hammer's ram, CH_RAM, falls on the beat of the great forge."""
    s = Shape()
    basalt(s, 7.4, -18.8, -26.8, 0.02, 2.7, 7, 4, cap=DEEP, bump=0.55)
    for z0, z1 in ((-19.4, -18.2),):  # the hearth's lip, worn by tongs
        for k in range(4):
            F.block(s, (-5.7 + k * 3.8, 2.65, (z0 + z1) / 2), (3.7, 0.55, 1.3), tone(IRON, 0.08), 0.1)
    for a in (-1, 1):
        F.block(s, (a * 7.3, 2.65, -22.8), (1.2, 0.6, 7.8), tone(IRON, 0.08), 0.1)
        column(s, a * 7.6, -19.1, 0.85, 0.02, 8.4, STONE, (0, 0.3))
        column(s, a * 8.5, -20.6, 0.8, 0.02, 5.6 + a, ASH, (0.2, 0.3))
    rects = [(8.1, 4.8, 8.0), (8.4, 5.1, 8.5), (8.2, 4.9, 9.3), (5, 3.5, 12.6), (3, 2.5, 16), (2.6, 2.2, 21.6)]
    one = loft(Shape(), rects, (COPPER, shade(COPPER, 0.86), shade(COPPER, 1.1)), 5, 3)
    one.poly([(x * 8.1, 8.02, z * 4.8) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], COAL)
    seams(one, rects[1:5], BRASS, 0.3)
    for x in np.linspace(-7.4, 7.4, 9):
        stud(one, x, 8.9, 5.02, 0.17, BRASS)
    s.add(one, (0, 0, -22.8))
    F.bellows(s, (-13, 0, -22.6), 90, 4.6, 2.6)
    # The power hammer: a cast frame, open at the throat, turned so that the street sees its jaw.
    m = Shape()
    F.stack(m, (0, 0.02, -0.7), [(0, 4.2, 6.4, 0.5), (0.5, 4.2, 6.4, 0.5), (0.8, 3.4, 5.6, 0.5)], COAL)
    for x in (-1, 1):  # two cheeks and the back between them
        m.hull([(x * w, y, z) for w in (0.85, 1.45) for y, z in ((0.8, -3.4), (0.8, -0.9), (3.2, -1.6), (3.2, -3.5))], IRON)
        m.hull([(x * w, y, z) for w in (0.85, 1.45) for y, z in ((3.2, -3.5), (3.2, -1.6), (6.6, -1.7), (7.8, -3.4))], IRON)
        m.hull([(x * w, y, z) for w in (0.98, 1.45) for y, z in ((6.6, -1.7), (7.8, -3.4), (10.2, -2.6), (10.7, 0), (10.4, 1.5), (7.7, 1.5), (7.7, 0))], shade(IRON, 1.12))
        for y, z in ((1.4, -2.2), (3.2, -2.6), (5.2, -2.6), (8.7, 1.1), (9.7, 1.1), (8.6, -1.6)):
            F.rivet(m, (x * 1.45, y, z), 0.17, BRASS, (x, 0, 0))
        block(m, tuple(sorted((x * 0.88, x * 1.2))), (4.0, 7.7), (0.1, 1.1), BRASS)  # the slides the ram runs in
    m.hull([(x, y, z) for x in (-0.9, 0.9) for y, z in ((0.8, -3.3), (0.8, -2.2), (7.6, -3.3), (7.2, -2.3))], shade(IRON, 0.75))
    F.stack(m, (0, 0.8, 0.6), [(0, 2.7, 2.7, 0.4), (0.6, 2.5, 2.5, 0.4), (1.1, 1.7, 1.7, 0.25), (1.7, 2.2, 2.0, 0.2), (2.1, 2.2, 2.0, 0.2)], shade(IRON, 1.1))
    F.block(m, (0, 2.9, 0.6), (1.7, 0.4, 1.4), STEEL, 0.06)
    # The cylinder has a true bore, so the rod runs in it without touching.
    n, prof = 14, [(0.6, 7.75), (0.93, 7.75), (0.93, 10.6), (1.25, 10.7), (1.25, 11.2), (1.0, 11.3), (1.0, 13.0), (1.2, 13.1), (1.2, 13.6), (0.7, 14.0), (0.6, 13.4)]
    pts = [(math.sin(2 * math.pi * k / n) * r, y, 0.6 + math.cos(2 * math.pi * k / n) * r) for r, y in prof for k in range(n)]
    c = (BRASS, IRON, IRON, BRASS, BRASS, RUST, IRON, BRASS, BRASS, COAL, COAL)
    q = len(prof)
    m.poly(pts, [(i * n + k, i * n + (k + 1) % n, (i + 1) % q * n + (k + 1) % n, (i + 1) % q * n + k) for i in range(q) for k in range(n)], [shade(c[i], 0.95 + 0.1 * (k % 2)) for i in range(q) for k in range(n)])
    F.bar(m, [(1.5, 12.2, 0.6), (2.0, 12.2, 0.4), (2.0, 5.6, -2.2), (1.4, 4.8, -2.4)], 0.2, BRASS, 6)  # its feed, and the treadle
    F.bar(m, [(-1.9, 0.75, -1.6), (-1.9, 0.55, 2.9), (1.9, 0.55, 2.9), (1.9, 0.75, -1.6)], 0.15, STEEL, 6)
    F.turned(m, (-1.5, 5.6, -2.7), [(1.9, 0), (2.0, 0.1), (2.0, 0.6), (1.7, 0.65), (0.5, 0.45), (0.5, 0.9)], lambda i, k: (RUST, RUST, COAL, RUST, BRASS)[i], 16, roll=90)
    s.add(m, (-9.6, 0, -10.2), 38)
    F.heap(s, (-14.4, 0, -16.6), 4, 1.9, 3.6, 0x242126, 34, 0.6)
    return F.settle(s)


def smith_kit():
    """What the smith works with away from the fire."""
    s = Shape()
    # The hoist, its ladle, and moulds waiting for it.
    hoist(s, 1.4, 16.4, 13.2, -14.6, 6.4, 9.6)
    F.chain(s, (6.4, 9.2, -14.6), (6.4, 8.7, -14.6), 0.4, shade(IRON, 1.35))
    ladle(s, (6.4, 4.3, -14.6))
    for k, h in enumerate((1.0, 1.0, 1.3)):
        F.block(s, (4.0 + 2.4 * k, 0.02, -14.6), (2.1, h, 3.4), tone(ASH, 0.1), 0.12)
        pane_ = [(4.0 + 2.4 * k + a * 0.5, 0.03 + h, -14.6 + b * 1.2) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        s.poly([(a, b + 0.02, c_) for a, b, c_ in pane_], [(0, 1, 2, 3)], (0xD9632A, 0x8A3420, COAL)[k])
    # The cooling rack on the right-hand wall: hottest at the top, black at the foot.
    for z in (-12.2, -8.6, -5):
        block(s, (14.0, 14.3), (0.02, 6.6), (z - 0.15, z + 0.15), IRON, "b")
        block(s, (16.3, 16.6), (0.02, 6.6), (z - 0.15, z + 0.15), IRON, "b")
        for y in (0.9, 2.9, 4.9):
            block(s, (13.9, 16.7), (y, y + 0.25), (z - 0.2, z + 0.2), IRON)
    for j, (y, hot) in enumerate(((1.15, (COAL, IRON)), (3.15, (0x5E3028, IRON)), (5.15, (0xB8502A, 0x8A3420)))):
        for k in range(4):
            half, z = 3.8 - 0.35 * ((j + k) % 3), -8.6 + rng.uniform(-0.4, 0.4)
            block(s, (14.29 + k * 0.6, 14.71 + k * 0.6), (y, y + 0.42), (z - half, z + half), tone(hot[k % 2], 0.12), "b")
    F.anvil_on_stump(s, (0.4, 0, -8.6), 24)
    F.hammer(s, (1.4, 2.5, -8.2), 60, 0, 90)
    tub(s, (3.6, 0, -6.6), 1.2, 2.4)  # quench
    F.tongs(s, (3.0, 2.3, -6.4), 30, 24)
    tool_rail(s, (16.9, 5.6, -20.2), -90)
    bench(s, (15.4, 0, -20.2), -90)
    F.ingots(s, (11.6, 0, -23.6), 20)
    return F.settle(s)


def ram():
    """The power hammer's moving part; y = 0 is its face, just over the billet."""
    s = Shape()
    F.block(s, (0, 0, 0), (1.6, 0.4, 1.3), STEEL, 0.06)
    F.stack(s, (0, 0.4, 0), [(0, 1.5, 1.7, 0.2), (0.3, 1.66, 1.9, 0.2), (1.0, 1.66, 1.9, 0.2), (1.2, 1.2, 1.4, 0.2)], shade(IRON, 1.25))
    return F.turned(s, (0, 1.55, 0), [(0.44, 0), (0.44, 4.1)], STEEL, 10)


def smith_glow():
    s = glow_box(Shape(), (-6.3, 6.3), (2.6, 2.95), (-26, -19.6))
    for x, z, h, w in ((-2.6, -21.6, 1.1, 1.2), (0.4, -22.4, 1.7, 1.6), (3.0, -21.4, 0.9, 1.1), (-0.8, -20.6, 0.6, 0.9)):  # the heap over the tuyere
        s.hull([(x + math.sin(a) * w, 2.85, z + math.cos(a) * w * 0.8) for a in np.arange(6) * math.pi / 3] + [(x + 0.2, 2.9 + h, z)], LIGHT)
    one = glow_box(Shape(), (-2.6, 0.75), (3.32, 3.74), (0.3, 0.9))  # the billet under the hammer
    s.add(one, (-9.6, 0, -10.2), 38)
    return s


def carpenter():
    """Char-oak on a carriage, ripped by a hot saw taller than the sawyer."""
    s = Shape()
    for z in (-16.6, -11.4):
        slab(s, (-15.4, 15.4), (1.5, 2.3), (z - 0.4, z + 0.4), IRON)
        for x in (-13, -5, 5, 13):
            slab(s, (x - 0.5, x + 0.5), (0.03, 1.5), (z - 0.7, z + 0.7), BRASS)
    for z in ((-17.4, -14.7), (-13.3, -10.6)):  # the blade runs in the slot between
        slab(s, (-2.2, 2.2), (0.03, 3.2), z, SLATE)
    s.add(tube(Shape(), [(-14.6, 0, 0), (-6.6, 0, 0)], [2.7, 2.5], WOOD, 8), (0, 5, -14))
    pane_ = [(-14.72, 5 + math.sin(t) * 2, -14 + math.cos(t) * 2) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
    s.poly(pane_, [tuple(range(7, -1, -1)), tuple(range(8))], 0xC98A4B)
    for z, c in ((-15.5, 0xC07C42), (-12.5, 0xB06C38)):  # the two halves, just apart
        s.hull([(x, 5 + y, z + q) for x in (6.6, 14.8) for y, q in ((-2.2, 1 if z < -14 else -1), (2.2, 1 if z < -14 else -1), (-1.6, -0.7 if z < -14 else 0.7), (1.6, -0.7 if z < -14 else 0.7))], c)
    s.add(tube(Shape(), [(0, 0, -0.25), (0, 0, 0.25)], 4.05, COAL, 14), (0, 6.6, -14))  # the blade's dead middle
    flange(s, (0, 6.6, -14), (0, 0, 1), 1.5, 1.4)
    for z in (-16.2, -11.8):
        s.hull([(x, y, z + d) for x, y in ((-1.6, 2.6), (1.6, 2.6), (-0.8, 7.6), (0.8, 7.6)) for d in (-0.35, 0.35)], COPPER)
    for k in range(6):  # finished boards
        x = -15.4 + 2.2 * k
        s.hull([(x + a, y, z) for a in (0, 1.8) for y, z in ((0.05, -25), (0.05, -25.6), (13 + k % 3 * 1.4, -27.2), (13 + k % 3 * 1.4, -27.8))], tone((0xC07C42, WOOD, 0x9A5C34)[k % 3], 0.1))
    slab(s, (3, 15.6), (3.4, 4.2), (-27.4, -22.6), WOOD)
    for x in (3.8, 14.8):
        slab(s, (x - 0.6, x + 0.6), (0.03, 3.4), (-26.9, -23.1), IRON)
    bench(s, (15.2, 0, -6), -90)
    tool_rail(s, (16.9, 5.6, -6), -90)
    for row in range(3):  # char-oak waiting for the saw
        for k in range(3 - row):
            tube(s, [(-14.6 + k * 1.5 + row * 0.75, 0.75 + row * 1.28, z) for z in (-9.6, -3.2)], 0.72, tone(WOOD, 0.12), 8)
    for z in (-15.9, -12.1):  # rollers that carry the trunk to the blade
        for x in (-11, -7, 7, 11):
            tube(s, [(x, 2.75, z - 0.6), (x, 2.75, z + 0.6)], 0.42, STEEL, 7)
    s.hull([(x, y, z) for x, y, z in ((5, 4.2, -25.8), (8.4, 4.2, -25.8), (5, 4.2, -24.4), (8.4, 4.2, -24.4), (5.4, 5.3, -25.5), (7, 5.3, -24.7))], TEAL)
    for k in range(4):
        s.beam((10 + k * 1.4, 7.6, -27.6), (10 + k * 1.4, 11.6, -27.6), 0.4, (ORANGE, PALE)[k % 2])
    slab(s, (9, 15.4), (11.4, 11.9), (-28, -27.3), BRASS)
    return s


def saw_glow():
    """The saw's hot rim. It turns about its own middle."""
    s = Shape()
    ring(s, (0, 0, -0.35), 5.0, 0.6, LIGHT, 14)
    for k in range(14):
        a = 2 * math.pi * k / 14
        s.hull([(math.cos(a + d) * r, math.sin(a + d) * r, z) for d, r in ((-0.16, 4.9), (0.14, 4.9), (0.2, 6)) for z in (-0.3, 0.2)], LIGHT)
    return s


def mason():
    """Basalt grown to order: it climbs out of a hot bed to the heights the brass caller hums, and is lifted off in blocks."""
    s = Shape()
    slab(s, (-9.4, 9.4), (0.03, 1.2), (-23.6, -10.4), COAL)
    for z in (-24, -10):
        slab(s, (-10, 10), (0.03, 2.4), (z - 0.7, z + 0.7), BRASS)
    for x in (-10, 10):
        slab(s, (x - 0.7, x + 0.7), (0.03, 2.3), (-23.4, -10.6), BRASS)
        for z in (-24, -10):
            tube(s, [(x, 0.03, z), (x, 12, z), (x * 0.86, 17.4, -17 + (z + 17) * 0.86)], [0.9, 0.7, 0.5], IRON, 5)
    for i in range(5):
        for j in range(3):
            column(s, (i - 2) * 3.1 + (0.0, 1.0, 0.0)[j], -20.6 + 3 * j, 1.72, 1.1, 14.6 - 2.1 * i - 1.5 * j + rng.uniform(-0.3, 0.3), (STONE, ASH, SLATE)[(i + j) % 3], (0.15, 0.15))
    ring(s, (0, 17.2, -17), 9.4, 0.8, BRASS, 14, flat=True)
    for x, z, h, w in ((14, -8.5, 3.4, 3.6), (14.2, -8.6, 6, 2.8), (13.8, -13.4, 2.6, 3)):
        s.box((x, h - 1.3, z), (w, 2.6, w), tone(CLAY, 0.1))
    column(s, -14, -8, 1.8, 0.02, 4.8, ASH)
    column(s, -14.4, -12, 1.8, 0.02, 7.4, STONE, (0, 0.8))
    hoist(s, -16.6, 16.6, 13.6, -6.6, 7.4, 8.6)  # it takes a finished block away in tongs
    for a in (-1, 1):
        F.bar(s, [(7.4, 8.2, -6.6), (7.4 + a * 1.5, 7.2, -6.6), (7.4 + a * 1.7, 5.4, -6.6), (7.4 + a * 1.25, 4.9, -6.6)], 0.2, IRON, 6)
    F.block(s, (7.4, 3.4, -6.6), (2.5, 2.5, 2.5), tone(CLAY), 0.14)
    for x in (6.3, 8.5):  # the sledge under it
        F.block(s, (x, 0.02, -6.4), (0.5, 0.7, 5.4), WOOD, 0.08)
    for z in (-8.2, -6.4, -4.6):
        F.block(s, (7.4, 0.7, z), (3.4, 0.35, 1.2), tone(WOOD), 0.06)
    bench(s, (-9.4, 0, -4.4))
    F.hammer(s, (-10.6, 2.6, -4.2), 30, 0, 90)
    F.heap(s, (-15, 0, -5), 2.8, 1.3, 3.4, shade(CLAY, 0.9), 22, 0.6)
    return s


def mason_glow():
    s = glow_box(Shape(), (-9.2, 9.2), (1.2, 1.75), (-23.2, -10.8))
    ring(s, (0, 16.4, -17), 8.4, 0.45, LIGHT, 12, flat=True)
    for x in (-6, 0, 6):
        glow_box(s, (x - 1.6, x + 1.6), (0.9, 1.5), (-9.35, -9.1))
    return s


def tanner():
    """Hides of lava beasts, stretched on brass and run over a hot drum; three vats of dye."""
    s = Shape()
    hide = [(-1.0, -4.6), (1.0, -4.6), (2.6, -3.2), (4.4, -3.6), (3.4, -0.6), (4.6, 2.6), (2.2, 2.6), (0, 4.8), (-2.2, 2.6), (-4.6, 2.6), (-3.4, -0.6), (-4.4, -3.6), (-2.6, -3.2)]
    for x, z, y, c, yaw in ((-10.6, -14, 8.4, RUST, 20), (0, -20, 10.4, TEAL, 0), (10.6, -14, 8.4, ORANGE, -20)):
        one = Shape()
        n = len(hide)
        one.poly([(0, 0, 0.4), (0, 0, -0.4), *((a, b, 0) for a, b in hide)], [(0, k + 2, (k + 1) % n + 2) for k in range(n)] + [(1, (k + 1) % n + 2, k + 2) for k in range(n)], [tone(c, 0.08) for _ in range(2 * n)])
        for k in range(4):  # the beast's back plates
            q = 1.1 - 0.16 * k
            one.hull([(a, 2.6 - 1.8 * k + b, d) for a, b, d in ((-q, 0, 0.3), (q, 0, 0.3), (0, 1.1, 0.35), (0, -0.6, 0.3), (0, 0.2, 1.1))], shade(c, 0.66))
        for q in (-5.3, 5.3):
            tube(one, [(q, -y + 0.03, 0), (q, 5.8, 0)], 0.42, BRASS, 5)
        for q in (-4.9, 5.5):
            slab(one, (-5.8, 5.8), (q - 0.35, q + 0.35), (-0.35, 0.35), BRASS)
        for a, b, q in ((4.5, 2.6, 5.1), (4.3, -3.5, 5.1), (-4.5, 2.6, -5.1), (-4.3, -3.5, -5.1)):
            one.beam((a, b, 0), (q, b + 0.3, 0), 0.2, PALE, 3)
        slab(one, (-5.9, 5.9), (-y + 0.03, -y + 1), (-1.3, 1.3), SLATE)
        s.add(one, (x, y, z), yaw)
    tube(s, [(-5, 3.4, -10.4), (5, 3.4, -10.4)], 2.1, IRON, 10)
    for x in (-5.6, 5.6):
        slab(s, (x - 0.5, x + 0.5), (0.03, 4.6), (-11.6, -9.2), COPPER)
        tube(s, [(x, 0.03, -8.4), (x, 13.4, -8.4)], 0.8, IRON, 6)
        flange(s, (x, 13.2, -8.4), (0, 1, 0), 1.2)
    for x, c in ((-13, ORANGE), (13, TEAL), (7.4, RUST)):
        lathe(s, (x, 0, -24.6), [(2.4, 0.03), (2.7, 0.8), (2.7, 3.6), (3, 3.7), (3, 4.3)], lambda i, k: (COAL, tone(CLAY, 0.08), BRASS, BRASS)[i], 8)
        tube(s, [(x, 4.0, -24.6), (x, 4.42, -24.6)], 2.4, c, 8)
    return s


def pot(s, at, r, c):
    return spun(s, at, [(0.5 * r, 0), (r, 1.0 * r), (0.5 * r, 1.9 * r), (0.66 * r, 2.3 * r)], lambda i, k: (c, shade(c, 1.12), shade(c, 0.8))[i], 6)


def potter():
    """A bottle kiln that fills the room to its beams, the wheel, and shelves of ware."""
    s = Shape()
    at = (-7, 0, -17)
    lathe(s, at, [(7.6, 0.03), (7.6, 1.4), (7, 1.6), (7.3, 6), (6.6, 10), (4.6, 14), (2.9, 17), (2.5, 21), (3.1, 21.7)],
          lambda i, k: (COAL, BRASS, tone(BRICK, 0.1), tone(BRICK, 0.12), tone(CLAY, 0.1), tone(BRICK, 0.1), COPPER, BRASS)[i], 12)
    for k in range(6):
        a = math.radians(60 * k + 50)
        tube(s, [(at[0] + math.sin(a) * r, y, at[2] + math.cos(a) * r) for r, y in ((8, 0.03), (7.7, 6), (6.9, 10.2), (4.9, 14.4), (3.2, 17.2))], 0.45, IRON, 4)
    one = Shape()
    boss(one, [(-2.6, 0.3), (2.6, 0.3), (2.6, 4.6), (1.4, 6.6), (-1.4, 6.6), (-2.6, 4.6)], 6.2, 8, COPPER, 0.04)
    s.add(one, at, 14)
    lathe(s, (8.6, 0, -9.4), [(2.6, 0.03), (2.6, 0.7), (0.9, 1), (0.9, 2.6), (2.7, 2.9), (2.7, 3.3)], lambda i, k: (COAL, BRASS, SLATE, SLATE, PALE)[i], 10)
    pot(s, (8.6, 3.3, -9.4), 2.1, 0xB9643C)
    for y in (0.6, 6, 11.4):
        slab(s, (3, 16.4), (y, y + 0.5), (-27.6, -23.6), UMBER if y < 1 else PALE)
        for k in range(3):
            pot(s, (5.4 + k * 4.2, y + 0.5, -25.4), rng.uniform(1.5, 1.9), (TEAL, 0xB9643C, PALE, ORANGE)[(k + round(y)) % 4])
    for x in (2.7, 16.7):
        slab(s, (x - 0.3, x + 0.3), (0.03, 16.4), (-27.7, -23.4), BRASS)
    return s


def potter_glow():
    s = Shape()
    one = Shape()
    one.hull([(x, y, z) for x, y in ((-1.9, 0.9), (1.9, 0.9), (1.9, 4.3), (1, 5.7), (-1, 5.7), (-1.9, 4.3)) for z in (7.7, 8.3)], LIGHT)
    for a in (-52, 80):
        q = Shape()
        slab(q, (-0.35, 0.35), (8, 11.2), (6.5, 7.35), LIGHT)
        one.add(q, (0, 0, 0), a)
    slab(one, (-0.35, 0.35), (10.4, 13), (5.4, 6.9), LIGHT)
    s.add(one, (-7, 0, -17), 14)
    return ring(s, (8.6, 2.0, -9.4), 1.9, 0.35, LIGHT, 8, flat=True)


def weaver():
    """A loom as tall as the room: ash cloth woven on threads of hot wire."""
    s = Shape()
    for x in (-10, 10):
        tube(s, [(x, 0.03, -16), (x, 15, -16), (x * 0.92, 19.6, -14.6)], [1.2, 0.95, 0.5], IRON)
        slab(s, (x - 1.6, x + 1.6), (0.03, 1.4), (-18.6, -12.4), BRASS)
        s.beam((x, 1, -12.8), (x, 9, -16), 0.8, COPPER)
        for y in (3, 16.6):
            flange(s, (x, y, -16), (1, 0, 0), 1.8, 1.4)
    tube(s, [(-9.6, 16.6, -16), (9.6, 16.6, -16)], 1.1, BRASS, 8)
    tube(s, [(-9.6, 3, -16), (9.6, 3, -16)], 1.5, ORANGE, 8)
    rows = ((3.2, 4.6, ORANGE), (4.6, 5.2, PALE), (5.2, 7.2, COAL), (7.2, 7.8, PALE), (7.8, 9.4, TEAL))
    for y0, y1, c in rows:
        slab(s, (-7.6, 7.6), (y0, y1 - 0.02), (-15, -14.75), c)
    for k in range(5):  # a figure in the cloth
        x = -6 + 3 * k
        boss(s, [(x, 5.5), (x + 1.1, 6.2), (x, 6.9), (x - 1.1, 6.2)], -14.75, -14.55, RUST)
    slab(s, (-9, 9), (9.8, 10.7), (-15.6, -14.2), UMBER)
    slab(s, (-1.8, 1.8), (10.7, 11.5), (-15.3, -14.4), BRASS)
    for j, y in enumerate((3, 7.4)):  # spools on the wall
        slab(s, (-16.9, -12.4), (y - 0.5, y), (-26.6, -23.4), UMBER)
        for k in range(2):
            lathe(s, (-15.8 + 2.3 * k, y, -25), [(1, 0), (0.6, 0.25), (0.95, 1.4), (0.6, 2.5), (1, 2.8)], (TEAL, ORANGE, PALE, RUST)[k + 2 * j], 6)
    for k, (x, y, c) in enumerate(((11.6, 1.2, TEAL), (14.1, 1.2, RUST), (12.9, 3.2, ORANGE))):  # bolts
        tube(s, [(x, y, -27), (x, y, -20)], 1.15, c, 8)
        flange(s, (x, y, -20), (0, 0, 1), 0.5, 0.5)
    slab(s, (4.6, 9.4), (0.03, 2.2), (-9.6, -7), UMBER)
    slab(s, (4.4, 9.6), (2.2, 2.6), (-9.8, -6.8), BRASS)
    return s


def weaver_glow():
    s = Shape()
    for k in range(13):
        x = -7.2 + 1.2 * k
        slab(s, (x - 0.13, x + 0.13), (9.4, 16.4), (-15.02, -14.8), LIGHT)
    return glow_box(s, (-9, 9), (11.7, 12.1), (-15.2, -14.6))


# ---------------------------------------------------------------- stores
def stalls():
    """Four stalls of grown stone with warm pipes under the troughs, for the beasts that pull ore."""
    s = Shape()
    for x in (-8.7, 0, 8.7):
        slab(s, (x - 0.4, x + 0.4), (0.03, 5.6), (-27.6, -12), SLATE)
        slab(s, (x - 0.65, x + 0.65), (5.6, 6.2), (-27.6, -11.6), COPPER)
        column(s, x, -11.4, 1.2, 0.02, 9.4, STONE, (0, 0.5))
        column(s, x, -13.3, 1.0, 0.02, 7.2, STONE)
    for k in range(4):
        x = -13 + 8.7 * k
        s.box((x, 2.4, -26.2), (6.4, 1.8, 2.8), IRON)
        slab(s, (x - 2.8, x + 2.8), (3.2, 3.6), (-27.2, -25.2), (TEAL, 0xB98A4A)[k % 2])
        s.hull([(x + a, y, z) for a, y, z in ((-3, 0.04, -24), (3, 0.04, -24), (-3, 0.04, -14), (3, 0.04, -14.6), (-1.8, 0.7, -22), (1.8, 0.8, -21), (0, 0.6, -16))], tone(0xB98A4A, 0.1))
        hoop_(s, (x, 8.6, -27.9), 1.1, 0.3, BRASS, 6)
        tube(s, [(x + 1.4, 5.4, -27.9), (x + 1.4, 8.8, -27.9)], 0.35, ORANGE, 4)
    slab(s, (-17, 17), (11, 11.6), (-12, -11), BRASS)  # tack hangs from a rail
    for x, c in ((-12, RUST), (-4.4, ORANGE), (4.4, TEAL), (12, RUST)):
        s.hull([(x + a, y, z) for a, y, z in ((-1.6, 11.8, -12), (1.6, 11.8, -12), (-1.9, 9.4, -10.6), (1.9, 9.4, -10.6), (-1.9, 9.4, -12.6), (1.9, 9.4, -12.6), (0, 12.6, -11.5))], c)
    return s


def silo():
    """Three copper hoppers that hang over their chutes, the grain kept dry by the heat of the main."""
    s = Shape()
    for x in (-11.4, 0, 11.4):
        lathe(s, (x, 0, -20.4), [(0.9, 5.4), (1.2, 6.4), (4.8, 11), (4.9, 11.6), (4.6, 12), (4.6, 18.2), (5, 18.4), (5, 19.2), (1.8, 21.4)],
              lambda i, k: (BRASS, tone(COPPER, 0.08), BRASS, BRASS, tone(CLAY if k % 2 else COPPER, 0.06), BRASS, BRASS, RUST)[i], 8)
        for a in (45, 135, 225, 315):
            q = math.radians(a)
            s.beam((x + math.sin(q) * 4.9, 0.03, -20.4 + math.cos(q) * 4.9), (x + math.sin(q) * 4.5, 12, -20.4 + math.cos(q) * 4.5), 0.8, IRON)
        s.cylinder((x, 0.04, -20.4), 3.4, 2.6, 0xD0A050, 8, top=0.4)
        port(s, x, 15.2, 1.5, -16.3)
    for k, (x, z, h) in enumerate(((-14.6, -9.4, 0), (-11.6, -9, 0), (-13.2, -9.3, 1.9), (13.6, -9.4, 0), (10.6, -9.2, 0), (12, -9.4, 1.9), (14.6, -12.4, 0))):  # sacks
        s.hull([(x + a, 0.04 + h + b, z + c) for a, b, c in ((-1.4, 0, -1), (1.4, 0, -1), (-1.4, 0, 1), (1.4, 0, 1), (-1.6, 1, 0), (1.6, 1, 0), (-1, 1.9, 0.5), (1, 1.9, 0.5), (-1, 1.9, -0.6), (1, 1.9, -0.6))], tone((0xB79A6E, RUST, 0xA5875C)[k % 3], 0.06))
    return s


def crates():
    """A stack of iron-bound cases, casks and ingots; y = 0 is the floor, its front faces +Z."""
    s = Shape()
    for x, y, z, w, c in ((-3.2, 0, 0, 4.4, UMBER), (1.6, 0, 0.3, 4.6, WOOD), (-0.9, 4.6, 0.1, 4, RUST), (-3, 0, -4.8, 4.4, WOOD), (1.8, 0, -4.8, 4.2, UMBER)):
        h = w / 2
        block(s, (x - h, x + h), (y + 0.03, y + w), (z - h, z + h), tone(c, 0.06), "b")
        if z > -1:
            boss(s, rect(x - h + 0.5, x + h - 0.5, y + 0.6, y + w - 0.5), z + h, z + h + 0.2, shade(c, 1.35), 0.1)
        if z > -1:
            block(s, (x - h - 0.12, x + h + 0.12), (y + w * 0.42, y + w * 0.58), (z - h - 0.12, z + h + 0.34), BRASS, "b")
    for x, z, c in ((5.6, 0.4, TEAL), (5.4, -3.6, ORANGE)):
        spun(s, (x, 0.03, z), [(1.4, 0), (1.75, 1.2), (1.75, 1.7), (1.75, 3), (1.4, 4.4)], lambda i, k: (c, BRASS, c, c)[i], 7)
    for k in range(2):
        s.box((2 + k * 1.6, 4.95, 0.2), (1.3, 0.7, 2.6), 0xC9682F, top=0.8)
    return s


# ---------------------------------------------------------------- rooms
def bunk():
    """Beds one over the other, the head at -Z, on an iron frame."""
    s = Shape()
    for y, c in ((1.7, ORANGE), (6.6, TEAL)):
        slab(s, (-2.1, 2.1), (y - 0.3, y + 0.2), (-4.3, 4.3), UMBER)
        slab(s, (-1.9, 1.9), (y + 0.2, y + 0.9), (-4.1, 4.1), 0xD9CDB6)
        slab(s, (-2.05, 2.05), (y + 0.3, y + 1.2), (-1.4, 4.2), c)
        slab(s, (-1.5, 1.5), (y + 0.8, y + 1.5), (-3.9, -2.2), PALE)
    for x in (-2.2, 2.2):
        for z in (-4.4, 4.4):
            tube(s, [(x, 0.03, z), (x, 9.8, z)], 0.32, IRON, 4, False)
    for y in (3, 4.4, 5.8):
        block(s, (-2.5, -2.2), (y, y + 0.3), (1.6, 4.3), BRASS, "kfb")
    return s


def table():
    """A round table kept warm by a pipe, and three stools."""
    s = Shape()
    spun(s, (0, 0, 0), [(1.5, 0.03), (0.6, 0.6), (0.6, 2.6), (2.9, 2.8), (2.9, 3.2)], lambda i, k: (COAL, IRON, BRASS, PALE)[i], 8)
    for k in range(3):
        a = 2.1 * k + 0.5
        spun(s, (math.sin(a) * 4.3, 0, math.cos(a) * 4.3), [(0.6, 0.03), (0.5, 1.5), (1.1, 1.6), (1.1, 1.95)], lambda i, k: (IRON, IRON, RUST)[i], 5)
    for x, z, c in ((-0.9, 0.6, TEAL), (1.1, 0.2, ORANGE)):
        spun(s, (x, 3.2, z), [(0.42, 0), (0.42, 0.95)], c, 5)
    return s


# ---------------------------------------------------------------- closed homes, 28 wide and 24 deep
def footing(s, w, back_):
    basalt(s, w, -0.3, back_, -24, 0.9, 7, 6, bump=0.5)


def entry(s, x, z, color, hood=COPPER):
    """A round-shouldered iron door under a deep hood; its wall is at z."""
    boss(s, [(x - 5, 0.05), (x + 5, 0.05), (x + 5, 11.4), (x + 3, 13.6), (x - 3, 13.6), (x - 5, 11.4)], z, z + 0.7, PALE, 0.02)
    boss(s, [(x - 4, 0.1), (x + 4, 0.1), (x + 4, 10.8), (x + 2.4, 12.4), (x - 2.4, 12.4), (x - 4, 10.8)], z + 0.65, z + 1.0, color, 0.05)
    slab(s, (x - 0.12, x + 0.12), (0.3, 12), (z + 0.9, z + 1.15), COAL)
    for y in (2.4, 8.6):
        slab(s, (x - 3.5, x + 3.5), (y, y + 0.6), (z + 0.9, z + 1.25), BRASS)
    pane(s, round_(1.0, (x - 1.9, 6.2), 6), z + 1.12)
    s.box((x + 0.9, 5.6, z + 1.3), (0.4, 1.4, 0.6), BRASS)
    n = 3
    for k in range(n):
        x0, x1 = x - 5.6 + 11.2 * k / n + 0.05, x - 5.6 + 11.2 * (k + 1) / n
        s.hull([(a, y, z + d) for a in (x0, x1) for y, d in ((13.9, 0), (16, 0), (15.2, 1.7), (13.3, 3.2), (12.9, 3))], tone(hood, 0.06))
    return s


def riser(s, x, z, y0, y1, bend=None):
    """A magma pipe up a front. Its slots are PIPE_GLOW, hung at (x, y0 + 2, z)."""
    tube(s, [(x, y0, z), (x, y1, z), *([bend] if bend else [])], 0.8, IRON, 6, False)
    for y in (y0 + 1, y1 - 0.6):
        flange(s, (x, y, z), (0, 1, 0), 1.15, 0.6)
    return s


def pipe_glow():
    s = Shape()
    for y in (0, 2.9, 6.6, 9.5):
        slab(s, (-0.3, 0.3), (y, y + 1.9), (0.5, 0.98), LIGHT)
    return s


def home_kiln():
    """A bottle kiln with people in it."""
    s = Shape()
    basalt(s, 11.6, -0.5, -23.2, -24, 0.9, 6, 6, bump=0.6)
    at = (0, 0, -12)
    rings = [(11.0, 0.8), (10.8, 2.2), (10.7, 7.2), (10.6, 12.6), (11.4, 13), (11.4, 14.2), (10.1, 14.5), (8.4, 19), (6.2, 23.4), (4.3, 27.4), (3.4, 31.4), (4.5, 32.4), (4.5, 33.8), (3.3, 34.4)]
    brick = (UMBER, BRICK, BRICK, COPPER, COPPER, COPPER, BRICK, CLAY, BRICK, BRICK, COPPER, COPPER, COAL)
    lathe(s, at, rings, lambda i, k: tone(brick[i], 0.1 if brick[i] in (BRICK, CLAY) else 0.03), 10)
    for k in range(6):
        a = math.radians(60 * k + 30)
        tube(s, [(math.sin(a) * r, y, -12 + math.cos(a) * r) for r, y in ((12.0, -3), (11.6, 12.4), (12.3, 14), (9.2, 19.4), (5.2, 27.2), (5.4, 34), (4.6, 37))], [0.9, 0.8, 0.8, 0.65, 0.5, 0.45, 0.03], STONE, 4, False)
    s.poly([(math.sin(2 * math.pi * k / 8) * 2.6, 34.5, -12 + math.cos(2 * math.pi * k / 8) * 2.6) for k in range(8)], [tuple(range(8))], ORANGE)
    slab(s, (-5.4, 5.4), (0.02, 13.4), (-5, -1.6), shade(BRICK, 0.85))
    entry(s, 0, -1.6, TEAL)
    for a, y in ((75, 7), (-75, 7), (180, 7), (125, 7), (-125, 7)):
        one = Shape()
        port(one, 0, y, 2.1, 10.2)
        s.add(one, at, a)
    for a in (0, 90, 180, 270):
        one = Shape()
        slot(one, 0, 16, 2.4, 3.6, 9.0, BRASS, COPPER)
        s.add(one, at, a)
    return s


def walls(s, w, z0, z1, y1, low, high, split=5.4, skip=None):
    """Plate below, brick above, on all four sides of a plain body."""
    block(s, (-w, w), (0.5, y1), (z1, z0), shade(high, 0.75), "bt")
    for yaw, half, q in ((0, w, z0), (180, w, -z1), (90, (z0 - z1) / 2, w), (270, (z0 - z1) / 2, w)):
        one = Shape()
        side_ = yaw % 180
        for k in range(3):
            a, b = -half + 2 * half * (k + 0.012) / 3, -half + 2 * half * (k + 0.988) / 3
            if yaw or not skip or not skip((a + b) / 2, 3):
                boss(one, rect(a, b, 0.9, split), q, q + rng.uniform(0.2, 0.4), tone(low), 0.03)
        tiles(one, (-half + 0.1, half - 0.1), (split + 0.4, y1 - 0.1), q, max(2, round((y1 - split) / 2.8)), 3 if side_ else 4, high, 0.1, skip if yaw == 0 else None)
        if yaw:  # the sides nobody comes in by: iron, and the main that warms the rooms
            for u in (-half + 0.5, 0, half - 0.5):
                post(one, u, 0.6, y1 - 0.2, q, 0.85, 0.45)
            tube(one, [(-half + 0.3, split + 0.1, q + 0.8), (half - 0.3, split + 0.1, q + 0.8)], 0.42, IRON, 6)
            for u in (-half * 0.45, half * 0.6):
                flange(one, (u, split + 0.1, q + 0.8), (1, 0, 0), 0.64, 0.4)
        s.add(one, (0, 0, (z0 + z1) / 2 if side_ else 0), yaw)
    return s


def home_vault():
    """Low walls under half a boiler, with one great round window."""
    s = Shape()
    footing(s, 13.3, -23.4)
    walls(s, 12.8, -1.5, -22.6, 11.4, ASH, BRICK, skip=lambda x, y: -11.5 < x < -1.5 or (x > 3.5 and y > 5.4))
    slab(s, (-13.5, 13.5), (11.3, 12.4), (-23, -0.9), BRASS)
    line = vault(s, 13.3, 12.2, 12.3, -1.6, -22.4, (COPPER, shade(COPPER, 0.85), shade(COPPER, 1.14)), 2, 8, RUST)
    for z, order in ((-1.8, 1), (-22.3, -1)):
        s.poly([(x, y, z) for x, y in line], [tuple(range(len(line)))[::-order]], shade(SLATE, 0.9))
    port(s, 0, 17.6, 4.6, -1.8)
    slab(s, (-3.4, 3.4), (17.45, 17.75), (-1.25, -0.95), COAL)
    for a in (-1, 1):
        port(s, a * 7.9, 15, 1.9, -1.8, COPPER)
    entry(s, -6.6, -1.5, ORANGE, RUST)
    slot(s, 7, 5.4, 4.6, 4.2, -1.4, PALE, RUST)
    riser(s, 1.4, -0.4, 0.9, 13.2, (1.4, 14, -2.2))
    chimney(s, 7.6, -17, 2.0, 16, 31, BRICK)
    chimney(s, -7, -19, 1.5, 16, 27, CLAY)
    for a in (-1, 1):
        column(s, a * 13, -1.2, 1.0, -3, 13.6, STONE, (0.3 * a, 0.3))
    one = Shape()
    slot(one, -5, 4.6, 3, 4.6, 12.8)
    slot(one, 5, 4.6, 3, 4.6, 12.8)
    for yaw in (90, 270):
        s.add(one, (0, 0, -12), yaw)
    return s


def home_stack():
    """Narrow and tall: rooms piled round one flue, and a lean-to at its foot."""
    s = Shape()
    footing(s, 13.3, -23.4)
    for x0, x1, y0, y1, z0, z1, c, m in ((-12.8, 4.6, 0.5, 13, -1.5, -22.6, SLATE, 3), (-12.2, 4, 14, 22.4, -2.1, -22, CLAY, 3), (-11.6, 3.4, 23.4, 29.4, -2.7, -21.4, BRICK, 3)):
        slab(s, (x0, x1), (y0, y1), (z1, z0), shade(c, 0.8))
        slab(s, (x0 - 0.7, x1 + 0.7), (y1 - 0.02, y1 + 1.0), (z1 - 0.7, z0 + 0.7), BRASS if y1 < 20 else COPPER)
        door_ = (lambda x, y: -9.6 < x < 1.4) if y0 < 1 else (lambda x, y: abs(x + 4.1) < 3)
        for yaw, q, a, b in ((0, z0, x0, x1), (180, -z1, -x1, -x0), (90, x1, -z0, -z1), (270, -x0, z1, z0)):
            one = Shape()
            tiles(one, (a + 0.1, b - 0.1), (max(y0, 0.9) + 0.1, y1 - 0.2), q, round((y1 - y0) / 3), m, c, 0.1, door_ if yaw == 0 else (lambda x, y: abs(x - (a + b) / 2) < 2.2 and y > 5) if yaw != 180 else None)
            if yaw in (90, 270):
                slot(one, (a + b) / 2, y0 + 1.4 + (4 if y0 < 1 else 0), 2.6, 3.8, q)
            s.add(one, (0, 0, 0), yaw)
        if y0 > 1:
            slot(s, -4.1, y0 + 1.3, 4.2, 4 if y0 < 20 else 3, z0, PALE, COPPER)
    rects = [(9, 10.8, 30.2), (8.7, 10.5, 31.4), (5.4, 6.6, 33.6), (3.4, 4, 37), (2.9, 3.3, 41)]
    one = loft(Shape(), rects, (COPPER, shade(COPPER, 0.86), shade(COPPER, 1.12)), 3, 3)
    seams(one, rects, BRASS)
    loft(one, [(3.4, 3.8, 40.6), (3.8, 4.2, 41.8), (3, 3.4, 43)], RUST, 1, 1, ORANGE)
    s.add(one, (-4.1, 0, -12))
    entry(s, -4.1, -1.5, ORANGE, COPPER)
    # The lean-to.
    s.hull([(x, y, z) for z in (-4, -21) for x, y in ((4.8, 0.5), (12.6, 0.5), (12.6, 8.4), (4.8, 13))], shade(ASH, 0.85))
    for k in range(4):
        z0, z1 = -3.2 - 4.7 * k, -3.2 - 4.7 * (k + 1) + 0.1
        s.hull([(x, y + h, z) for x, y in ((4.8, 13.1), (13.5, 7.9)) for h in (0.05, 0.75) for z in (z0, z1)], tone(RUST, 0.12))
    slot(s, 8.8, 3, 4.2, 4, -4)
    one = Shape()
    tiles(one, (-8, 8), (1, 7.4), 12.6, 2, 3, ASH)
    s.add(one, (0, 0, -12.5), 90)
    riser(s, 5.6, -1.5, 0.9, 15.4, (5.0, 17, -2.6))
    for x, h in ((-13, 17), (-13.2, 9)):
        column(s, x, -1 if h > 10 else -3, 0.95, -3, h, STONE, (0, 0.5))
    return s


def home_grown():
    """Basalt told to grow into walls: taller and taller towards the back, and over the door like a wave."""
    s = Shape()
    footing(s, 13.3, -23.4)
    slab(s, (-11.4, 11.4), (0.5, 12.6), (-21.6, -3), shade(BRICK, 0.8))
    tiles(s, (-11, 11), (1, 12.4), -3, 4, 4, BRICK, 0.1, lambda x, y: abs(x) < 5.4 or y > 5)
    entry(s, 0, -3, TEAL, COPPER)
    for a in (-1, 1):
        slot(s, a * 8.2, 5.4, 3.2, 4.8, -3, PALE, COPPER)
    spots = [(a * 12, -1.8, 12) for a in (-1, 1)]
    spots += [(a * 12, -1.8 - 3.45 * k, 12.5 + 1.9 * k + (2.4 if a < 0 else 0)) for k in range(1, 7) for a in (-1, 1)]
    spots += [(-8.4 + 3.4 * k, -22.2, 27 - 1.2 * k + 2.6 * (k % 2)) for k in range(6)]
    for x, z, h in spots:
        column(s, x, z, 1.95, -2, h + rng.uniform(-0.8, 0.8), (STONE, ASH, SLATE)[rng.integers(3)], (0.4, 0.7), 0.96)
    for x, h, r in ((-10.4, 17, 1.2), (-5.6, 21, 1.35), (0.4, 23, 1.45), (6, 20, 1.3), (10.6, 16, 1.2)):  # the wave
        tube(s, [(x, h - 6, -6.4), (x, h + 1.4, -6), (x * 0.98, h + 4, -3.6), (x * 0.96, h + 3.2, -0.6), (x * 0.95, h + 0.4, 0.4)], [r, r, r * 0.85, r * 0.55, 0.03], [STONE, shade(STONE, 1.12), shade(STONE, 1.25), PALE], 5, False)
    rects = [(11, 8.2, 12.4), (10.6, 7.8, 16.4), (7.2, 5.4, 20), (4, 3.2, 23), (3.2, 2.6, 26.4)]
    one = loft(Shape(), rects, (COPPER, shade(COPPER, 0.85), shade(COPPER, 1.14)), 4, 3)
    loft(one, [(3.7, 3.1, 26), (4, 3.4, 27.2), (3.2, 2.6, 28.4)], BRASS, 1, 1, ORANGE)
    s.add(one, (0, 0, -13))
    riser(s, 5.9, -2.0, 0.9, 14.2)
    return s


def home_saw():
    """A small mill to live in: two teeth of glass, a hanging bay and a pair of flues."""
    s = Shape()
    footing(s, 13.3, -23.4)
    walls(s, 12.8, -1.5, -22.6, 13, SLATE, CLAY, 5.4, lambda x, y: 1.5 < x < 11.5 or (x < -1.5 and y > 5.6))
    slab(s, (-13.5, 13.5), (12.9, 13.9), (-23, -0.9), COPPER)
    for k in range(2):
        a, b = -13.2 + 13.2 * k, -13.2 + 13.2 * (k + 1) - 0.1
        s.hull([(x, y, z) for z in (-1.4, -22.4) for x, y in ((a, 13.8), (b, 13.8), (b, 15.2), (a + 1.6, 23.4), (a + 0.3, 22.8))], shade(BRICK, 0.8))
        for j in range(3):
            z0, z1 = -0.8 - 7.4 * j, -0.8 - 7.4 * (j + 1) + 0.12
            s.hull([(x, y + h, z) for x, y in ((a + 1.3, 23.4), (b + 0.05, 15.1)) for h in (0.05, rng.uniform(0.4, 0.7)) for z in (z0, z1)], tone(RUST if (j + k) % 2 else UMBER, 0.1))
        one = Shape()
        for j in range(3):
            boss(one, rect(j * 6.8 - 9.8, j * 6.8 - 3.8, 15.4, 21.8), 0, 0.3, BRASS, 0.05)
            pane(one, rect(j * 6.8 - 9.2, j * 6.8 - 4.4, 16, 21.2), 0.42)
        s.add(one, (a + 0.05, 0, -11.9), -90)
        port(s, a + 4.6, 17.4, 2.3, -1.4)
        tube(s, [(a + 0.7, 14, -0.9), (a + 0.7, 23.6, -0.9), (b - 0.1, 15.3, -0.9)], 0.5, BRASS, 4)
    entry(s, 6.4, -1.5, ORANGE, COPPER)
    s.hull([(x, y, z) for x, z in ((-11, -1.6), (-2.4, -1.6), (-9.8, 1.1), (-3.6, 1.1)) for y in (5.6, 11.6)] + [(-6.7, 3, -1.4)], COPPER)  # the bay
    for x in (-8.3, -5.1):
        boss(s, rect(x - 1.35, x + 1.35, 6.4, 10.8), 1.1, 1.3, PALE)
        pane(s, rect(x - 1.05, x + 1.05, 6.7, 10.5), 1.42)
    s.hull([(x, y, z) for x, z, y in ((-11.6, -1.4, 11.7), (-1.8, -1.4, 11.7), (-10.2, 1.8, 11.7), (-3.2, 1.8, 11.7), (-10, -1.4, 13.8), (-3.4, -1.4, 13.8))], RUST)
    riser(s, 0.2, -0.4, 0.9, 13.0, (0.2, 14.6, -1.6))
    chimney(s, -7, -19, 1.7, 14, 30, CLAY)
    chimney(s, 8.6, -19.4, 1.7, 14, 27, BRICK)
    one = Shape()
    slot(one, 0, 6.4, 3.4, 4.4, 12.8)
    for yaw in (90, 270):
        s.add(one, (0, 0, -12), yaw)
    for a in (-1, 1):
        column(s, a * 13, -1.2, 1.0, -3, 9 + 3 * a, STONE, (0.3 * a, 0.3))
    return s


# name: where its door is, and where its pipe's slots hang (x, y, z)
HOMES = {"KILN": (0, None), "VAULT": (-6.6, (1.4, 2.4, -0.4)), "STACK": (-4.1, (5.6, 2.8, -1.5)), "GROWN": (0, (5.9, 2.4, -2.0)), "SAW": (6.4, (0.2, 2.2, -0.4))}


# ---------------------------------------------------------------- the shrine: a heart of magma that floats still, in a cage of grown ribs
HEART = -21.0


def shrine_base():
    s = Shape()
    basalt(s, 16.4, -0.3, -41.4, -26, -0.5, 8, 9, cap=DEEP)
    slab(s, (-16.8, 16.8), (-1.3, -0.14), (-0.9, 0.5), PALE)
    n = 12
    for r0, r1, c in ((6.4, 10, (ASH, CLAY)), (10.1, 14.2, (SLATE, ASH))):  # a round floor of wedges
        for k in range(n):
            a, b = 2 * math.pi * (k + 0.03) / n, 2 * math.pi * (k + 0.97) / n
            s.poly([(math.sin(t) * r, 0, HEART + math.cos(t) * r) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))], [(0, 1, 2, 3)], tone(c[k % 2], 0.05))
    for x in (-15.6, 15.6):
        for z in (-3, -39):
            s.poly([(x - 1, -0.02, z + 2), (x + 1, -0.02, z + 2), (x + 1, -0.02, z - 2), (x - 1, -0.02, z - 2)], [(0, 1, 2, 3)], BRASS)
    slab(s, (-7, 7), (-0.5, -0.02), (-6.2, -0.95), tone(PALE))
    lathe(s, (0, 0, HEART), [(6.3, -0.4), (6.3, 1.0), (5.1, 1.05), (5.1, 2.1), (3.9, 2.15), (3.6, 3.4), (2.6, 3.5)], lambda i, k: (SLATE, BRASS, SLATE, BRASS, RUST if k % 2 else COPPER, COAL)[i], 12)
    for k in range(4):  # claws that hold nothing
        a = math.radians(45 + 90 * k)
        tube(s, [(math.sin(a) * r, y, HEART + math.cos(a) * r) for r, y in ((4.4, 1), (5.6, 6), (5.2, 11), (3.6, 14.4))], [0.8, 0.65, 0.45, 0.1], BRASS, 5)
    for a in (90, 270, 150, 210):  # benches
        one = Shape()
        slab(one, (-3, 3), (0.02, 1.7), (10.6, 12), SLATE)
        slab(one, (-3.2, 3.2), (1.7, 2.1), (10.4, 12.2), COPPER)
        s.add(one, (0, 0, HEART), a)
    return s


def shrine_rib():
    """One of six. It stands out along +Z from the heart and bends in over it."""
    s = Shape()
    tube(s, [(0, -8, 14.6), (0, 8, 14.8), (0, 19, 15.2), (0, 27, 14), (0, 34, 10.6), (0, 41, 9), (0, 47, 10.8), (0, 51, 10.4)], [2.1, 1.8, 1.6, 1.5, 1.3, 1.0, 0.6, 0.12], [STONE, tone(STONE), shade(STONE, 1.1), shade(STONE, 1.15), shade(STONE, 1.25), PALE, PALE])
    for x, z, h in ((-1.9, 14.8, 11), (1.9, 15, 7.4), (-0.6, 16.4, 4.6)):
        column(s, x, z, 1.2, -8, h, STONE, (0.4, 0.4))
    for y, z in ((12, 14.9), (22, 14.8)):
        flange(s, (0, y, z), (0, 1, 0), 2.3, 0.9)
    return s


def shrine_roof():
    s = Shape()
    rings = [(13.4, 24.4), (13.6, 25.8), (10.4, 28.6), (7, 32.4), (4.8, 37), (4.4, 40), (5.6, 41), (5.6, 42.4), (4, 43)]
    lathe(s, (0, 0, 0), rings, lambda i, k: BRASS if i in (0, 5, 6) else COAL if i == 7 else sheet(COPPER), 12)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tube(s, [(math.sin(a) * r, y + 0.1, math.cos(a) * r) for r, y in rings[1:6]], 0.32, BRASS, 4)
    for k in range(6):  # tongues of copper that hang from the rim
        a = 2 * math.pi * k / 6
        one = Shape()
        boss(one, [(0, 19.6), (1.8, 21.4), (1.8, 24.6), (-1.8, 24.6), (-1.8, 21.4)], 12.4, 12.8, shade(COPPER, 0.85), 0.03)
        one.poly([(0, 19.6, 12.4), (1.8, 21.4, 12.4), (1.8, 24.6, 12.4), (-1.8, 24.6, 12.4), (-1.8, 21.4, 12.4)], [(4, 3, 2, 1, 0)], BRASS)
        s.add(one, (0, 0, 0), math.degrees(a))
    return s


def shrine_core():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.05, -3), (1.9, -2.3), (2.9, -0.6), (2.9, 0.6), (1.9, 2.3), (0.05, 3)], lambda i, k: shade(LIGHT, 0.9 + 0.2 * ((i + k) % 2)), 8)
    return s


# ---------------------------------------------------------------- putting it on the ground
def at_lot(kit, r):
    """Put a mesh on a lot: x along the front, z from the front line, both in studs."""
    def put(mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        p = turn((x, 0, z + r["deep"] / 2), r["yaw"])
        return kit.place(mesh, r["at"][0] + p[0], r["at"][1] + p[2], r["yaw"] + yaw, y=r["floor"] + up, scale=round(scale, 4))
    return put


def land(r, x, z):
    p = turn((x, 0, z + r["deep"] / 2), r["yaw"])
    return ground(r["at"][0] + p[0], r["at"][1] + p[2])


def highest(r, xs, zs):
    return max(land(r, x, z) for x in xs for z in zs)


def choose(r, options, used, key):
    """The option seen least, and never one that a near neighbour already shows."""
    near = [q for q in used if math.hypot(q["at"][0] - r["at"][0], q["at"][1] - r["at"][1]) < 52]
    count = lambda o: sum(q.get(key) == o for q in used)  # noqa: E731
    r[key] = min(options, key=lambda o: (sum(q.get(key) == o for q in near), count(o), options.index(o)))
    return r[key]


def crowded(r):
    """Would a wide forecourt run into the lot across from it?"""
    for x, ahead in ((-12.6, 8.4), (12.6, 8.4), (-12.6, 14.6), (12.6, 14.6)):  # the forecourt, and the foot of its steps
        p = turn((x, 0, ahead + r["deep"] / 2), r["yaw"])[[0, 2]] + r["at"]
        for q in r["lots"]:
            d = p - np.array(q["at"])
            local = turn((d[0], 0, d[1]), -q["yaw"])
            if q is not r and abs(local[0]) < q["wide"] / 2 and abs(local[2]) < q["deep"] / 2:
                return True
    return False


def way_in(put, r, k, door_x=None):
    """Steps to suit the drop before the front: level ground, a few steps, or a terrace with a turning stair."""
    x = door_x or 0
    r["drop"] = r["floor"] - min(land(r, x + a, z) for a in (-4, 0, 4) for z in (9, 14))
    if r["drop"] > (6 if r.get("design") else 5.2):
        r["steps"] = "TERRACE"
        put("CH_TERRACE", scale=k)
    else:
        r["steps"] = "DOOR" if door_x is not None or crowded(r) else "WIDE"
        put(f"CH_STEPS_{r['steps']}", x)


def shell(put, r, k, top, closed=False):
    """Everything about a building that does not depend on its trade."""
    put("CH_BASE", scale=k)
    for a in (-1, 1):
        put(f"CH_SIDE_{r['side']}_{'L' if a < 0 else 'R'}", a * 18.1 * k, scale=k)
    put("CH_BACK", scale=k)
    put("CH_LINTEL", scale=k)
    put("CH_FRONT_GLOW", scale=k)
    put(f"CH_TOP_{top}", 0, HIGH * k, scale=k)
    way_in(put, r, k, 0 if closed else None)
    if closed:
        for a in (-1, 1):
            put("CH_JAMB", a * 11.5 * k, scale=k)
        put("CH_DOOR", -6.7 * k, 0, -2.6 * k, 97, k)  # open, clear of the way in


SHOPS = {  # what stands inside: (mesh, x, z, yaw, goods), what lies on the counter, and the sign: (mesh, its size, its height)
    "Weapons": ([("RACK", -6, -20.5, 0, "SWORD"), ("RACK", 6.2, -20.5, 0, "SWORD"), ("PEDESTAL", -9.6, -8.5, 0, "SHIELD"), ("PEDESTAL", 9.6, -8.5, 0, "SHIELD")], None, ("GOOD_SWORD", 0.8, 5.7)),
    "Armour": ([("RACK", 0, -20.5, 0, "SHIELD"), ("PEDESTAL", -9.8, -16, 15, "ROBE"), ("PEDESTAL", 9.8, -16, -15, "ROBE"), ("PEDESTAL", -9.8, -8.6, 15, "SHIELD"), ("PEDESTAL", 9.8, -8.6, -15, "SHIELD")], None, ("GOOD_SHIELD", 1.35, 5.9)),
    "Potions": ([("SHELF", -8.2, -20.5, 0, "FLASK"), ("SHELF", 0, -20.5, 0, "FLASK"), ("SHELF", 8.2, -20.5, 0, "FLASK"), ("PEDESTAL", -9.8, -9, 0, "FLASK"), ("PEDESTAL", 9.8, -9, 0, "FLASK")], "FLASK", ("GOOD_FLASK", 2.6, 5.7)),
    "Food": ([("SHELF", -8.2, -20.5, 0, "LOAF"), ("SHELF", 0, -20.5, 0, "FLASK"), ("SHELF", 8.2, -20.5, 0, "LOAF"), ("PEDESTAL", -9.8, -9, 0, "LOAF"), ("PEDESTAL", 9.8, -9, 0, "LOAF")], "LOAF", ("GOOD_LOAF", 2.7, 2.2)),
    "Maps": ([("SHELF", -8.2, -20.5, 0, "SCROLL"), ("SHELF", 0, -20.5, 0, "SCROLL"), ("SHELF", 8.2, -20.5, 0, "SCROLL"), ("PEDESTAL", -9.8, -9, 0, "SCROLL"), ("PEDESTAL", 9.8, -9, 0, "SCROLL")], "SCROLL", ("GOOD_SCROLL", 2.4, 2)),
    "Trinkets": ([("SHELF", 0, -20.5, 0, "TRINKET"), ("PEDESTAL", -9.8, -16, 0, "TRINKET"), ("PEDESTAL", 9.8, -16, 0, "TRINKET"), ("PEDESTAL", -9.8, -9, 0, "TRINKET"), ("PEDESTAL", 9.8, -9, 0, "TRINKET")], "TRINKET", ("GOOD_TRINKET", 2.3, 5.7)),
    "General goods": ([("SHELF", -8.2, -20.5, 0, "FLASK"), ("SHELF", 0, -20.5, 0, "SCROLL"), ("SHELF", 8.2, -20.5, 0, "LOAF"), ("CRATES", -9, -9.6, 10, None), ("PEDESTAL", 9.8, -9, 0, "FLASK")], "TRINKET", ("CRATES", 0.5, 4.4)),
    "Clothes": ([("SHELF", 0, -20.5, 0, "SCROLL"), ("PEDESTAL", -8.6, -17, 10, "ROBE"), ("PEDESTAL", 8.6, -17, -10, "ROBE"), ("PEDESTAL", -10, -9, 15, "ROBE"), ("PEDESTAL", 10, -9, -15, "ROBE")], None, ("GOOD_ROBE", 1.15, 6)),
}


def emblem(put, k, mesh, size, high):
    put(f"CH_{mesh}", 0, SIGN_Y * k - high / 2, 1.5 * k, 90 if mesh == "BUNK" else 0, size)


def shop(kit, put, r):
    k = r["wide"] / WIDE
    shell(put, r, k, r["top"])
    fittings, on_top, sign = SHOPS[r["name"]]
    emblem(put, k, *sign)
    put("CH_COUNTER", 0, 0, -3)
    if on_top:
        stock(kit, f"CH_GOOD_{on_top}")
    for mesh, x, z, yaw, goods in fittings:
        put(f"CH_{mesh}", x, 0, z, yaw, 0.7 if mesh == "CRATES" else 1)
        if goods:
            stock(kit, f"CH_GOOD_{goods}")


def craft(kit, put, r):
    k = r["wide"] / WIDE
    shell(put, r, k, r["top"])
    put(f"CH_{r['name'].upper()}", scale=k)
    put("CH_GEAR", 0, SIGN_Y * k, 1.3 * k, scale=k)


def store(kit, put, r):
    k = min(r["wide"] / WIDE, r["deep"] / DEPTH)
    shell(put, r, k, r["top"])
    if r["name"] == "Stables":
        put("CH_STALLS", scale=k)
        put("CH_SIGN_BEAST", 0, SIGN_Y * k, 1.0 * k, scale=k * 0.95)
    elif r["name"] == "Granary":
        put("CH_SILO", scale=k)
        emblem(put, k, "GOOD_LOAF", 3.2, 2.6)
    else:
        put("CH_CRATES", -9, 0, -16, 6)
        put("CH_CRATES", 8, 0, -18, -8)
        emblem(put, k, "CRATES", 0.58, 5.2)


def guard(kit, put, r):
    k = r["wide"] / WIDE
    shell(put, r, k, "GUARD", True)
    put("CH_RACK", -6.4, 0, -20.5)
    stock(kit, "CH_GOOD_SWORD")
    put("CH_BUNK", 10.2, 0, -16)
    put("CH_BUNK", 5.2, 0, -16)
    put("CH_TABLE", 7, 0, -5.8, 31)
    emblem(put, k, "GOOD_SHIELD", 1.35, 5.9)


def home_room(kit, put, r):
    shell(put, r, SMALL, r["top"], True)
    put("CH_HEART_GLOW", 0, SIGN_Y * SMALL, 2.9, scale=0.7)  # a hearth light, where a trade would show its sign
    put("CH_BUNK", 10.2, 0, -16)
    put("CH_TABLE", 7, 0, -5.8, 31)
    put("CH_SHELF", -8, 0, -20.5)


def inn(kit, put, r, first):
    k = 1.05
    shell(put, r, k, "INN" if first else "VAULT", first)
    if first:  # rooms upstairs; downstairs a hall with a bar
        emblem(put, k, "BUNK", 0.58, 5.6)
        bar, tables = ((8.6, -21), (-8.6, -21)), ((-9.6, -9.6), (9.8, -10), (0.4, -16.6))
        put("CH_BUNK", -16, 0, -25.6)
    else:  # one open drinking hall
        emblem(put, k, "GOOD_FLASK", 3.6, 7.9)
        bar, tables = ((-8.4, -21.4), (8.4, -21.4)), ((-11, -8), (11, -8), (0, -13.6), (-1.4, -4.2))
    for x, z in bar[:1] if first else bar:
        put("CH_COUNTER", x, 0, z)
        stock(kit, "CH_GOOD_FLASK")
        for a in (-4, 4):
            put("CH_SHELF", x + a, 0, -29.3)
            stock(kit, "CH_GOOD_FLASK" if a < 0 else "CH_GOOD_LOAF", {f"SHELF_{y}_{q}" for y in (1, 2) for q in (1, 2, 3)})
    for n, (x, z) in enumerate(tables[:3]):
        put("CH_TABLE", x, 0, z, 40 * n)


def shrine(kit, put, r):
    put("CH_SHRINE_BASE")
    way_in(put, r, 1.0, 0)
    for k in range(6):
        put("CH_SHRINE_RIB", 0, 0, HEART, 30 + 60 * k)
    put("CH_SHRINE_ROOF", 0, 0, HEART)
    put("CH_HEART_GLOW", 0, 12.6, HEART)


def home(kit, put, r):
    put(f"CH_HOME_{r['design']}")
    x, pipe = HOMES[r["design"]]
    if pipe:
        put("CH_PIPE_GLOW", *pipe)
    way_in(put, r, SMALL, x)


TOPS = ["HOOD", "SAW", "VAULT"]


def town(kit):
    plan = json.loads((ROOT / "assets/source/world/continent/cinder_quay.json").read_text(encoding="utf-8"))
    lots, used = plan["lots"], []
    middle = plan["centre"][0]
    # Homes to go into: the nearest to the square, no two side by side, about one in six.
    enter = []
    for r in sorted((r for r in lots if r["kind"] == "home"), key=lambda r: math.dist(r["at"], middle)):
        if len(enter) < round(sum(q["kind"] == "home" for q in lots) / 6) and all(math.dist(r["at"], q["at"]) > 45 for q in enter):
            enter.append(r)
    for r in lots:
        r["lots"] = lots
        w, d = r["wide"] / 2, r["deep"]
        open_ = r["kind"] != "home" or r in enter
        if open_:
            reach = 10 if r["kind"] in ("shop", "craft", "store") else 5.6  # half the forecourt that will lie before it
            r["floor"] = max(highest(r, np.linspace(-w, w, 9), np.linspace(-d, 0, 7)) + 0.3, highest(r, np.linspace(-reach, reach, 7), (1, 4, 8.2)) + PAVED)
            choose(r, ["BRICK", "ASH"], used, "side")
        if r["kind"] in ("shop", "craft", "store") or r in enter:
            choose(r, TOPS, used, "top")
        if not open_:
            x = HOMES[choose(r, list(HOMES), used, "design")][0]
            r["floor"] = highest(r, np.linspace(x - 6, x + 6, 5), (-2, 0, 3, 6, 8.2)) + PAVED
        r["enter"] = open_
        used.append(r)
        put = at_lot(kit, r)
        if r["kind"] == "inn":
            inn(kit, put, r, r["name"] == "Inn")
        elif r in enter:
            home_room(kit, put, r)
        else:
            dict(shop=shop, craft=craft, store=store, guard=guard, faith=shrine, home=home)[r["kind"]](kit, put, r)
        del r["lots"]
    return plan


def look(kit, name, r, eye, to):
    """A picture from a point of the lot to another; x along the front, y over the floor, z from the front line."""
    pts = []
    for n, (x, up, z) in enumerate((eye, to)):
        p = turn((x, 0, z + r["deep"] / 2), r["yaw"])
        a, b = r["at"][0] + p[0], r["at"][1] + p[2]
        pts.append((a, max(r["floor"] + up, ground(a, b) + 3.5) if not n else r["floor"] + up, b))
    kit.view(name, *pts)


def views(kit, plan):
    lots = plan["lots"]
    seen = set()
    for r in lots:
        key = r["name"].lower().replace(" ", "_")
        if r["kind"] in ("shop", "craft", "store") and key not in seen:
            seen.add(key)
            look(kit, f"{r['kind']}_{key}", r, (4, 5.5, 25 if r["kind"] == "shop" else 27), (0, 11, -4))
    for r in lots:
        if r["kind"] == "home" and not r["enter"] and r["design"] not in seen:
            seen.add(r["design"])
            look(kit, f"home_{r['design'].lower()}", r, (9, 9, 17), (0, 14, -6))
    one = lambda **k: next(r for r in lots if all(r.get(a) == b for a, b in k.items()))  # noqa: E731
    look(kit, "inn", one(name="Inn"), (-13, 7, 40), (0, 24, 0))
    look(kit, "inn_room", one(name="Inn"), (3, 9, -4), (4, 6, -24))
    look(kit, "tavern", one(name="Tavern"), (8, 6, 34), (0, 18, 0))
    look(kit, "shrine", one(kind="faith"), (9, 9, 13), (0, 22, -16))
    look(kit, "guard", one(kind="guard"), (12, 7, 30), (0, 18, -4))
    look(kit, "guard_room", one(kind="guard"), (-1, 8, -2), (3, 5, -18))
    look(kit, "terrace", one(steps="TERRACE", kind="store"), (-24, -4, 34), (2, 2, -2))
    look(kit, "terrace_down", one(steps="TERRACE", kind="craft"), (-22, 4, 30), (6, -3, 2))
    look(kit, "terrace_guard", one(steps="TERRACE", kind="guard"), (20, -8, 36), (-2, 6, -2))
    look(kit, "home_room", one(kind="home", enter=True), (0, 8, -2), (2, 4, -20))
    look(kit, "home_enter", one(kind="home", enter=True), (8, 8, 16), (0, 12, -6))
    look(kit, "behind", one(name="Tanner"), (-30, 16, -58), (0, 14, -14))
    a = one(name="Smith")
    look(kit, "street", a, (-34, 7, 30), (36, 14, 0))
    x, z = plan["centre"][0]
    kit.view("air", (x + 60, 520, z - 40), (x - 130, 340, z))
    kit.view("air_north", (x - 230, 430, z - 330), (x - 130, 345, z - 120))


def main():
    kit = Set("city_cinder_quay_houses")
    kit.mesh("CH_STEPS_DOOR", landing(11))
    kit.mesh("CH_STEPS_WIDE", landing(24))
    kit.mesh("CH_TERRACE", terrace())
    kit.mesh("CH_BASE", base())
    for end, out in (("L", -1), ("R", 1)):
        kit.mesh(f"CH_SIDE_BRICK_{end}", side(SLATE, BRICK, COPPER, out))
        kit.mesh(f"CH_SIDE_ASH_{end}", side(BRICK, CLAY, BRASS, out))
    kit.mesh("CH_BACK", back())
    kit.mesh("CH_LINTEL", lintel())
    kit.mesh("CH_FRONT_GLOW", front_glow(), solid=False, effect="Lamp", emit=(0, 13, -11))  # it also lights the room behind
    kit.mesh("CH_JAMB", jamb())
    kit.mesh("CH_DOOR", door())
    for name, make in dict(HOOD=top_hood, SAW=top_saw, VAULT=top_vault, GUARD=top_guard, INN=top_inn).items():
        kit.mesh(f"CH_TOP_{name}", make())
    for make in (counter, shelf, rack, pedestal, stalls, silo, crates, bunk, table):
        kit.mesh(f"CH_{make.__name__.upper()}", make())
    for make in (good_sword, good_shield, good_flask, good_loaf, good_scroll, good_trinket, good_robe):
        kit.mesh(f"CH_{make.__name__.upper()}", make(), solid=False)
    kit.mesh("CH_SIGN_BEAST", sign_beast(), solid=False)
    kit.mesh("CH_GEAR", gear(), solid=False, anim="Strike")  # one notch on every beat of the hammers
    crafts = dict(SMITH=(smith, smith_glow, "Embers", (0, 7, -22)), MASON=(mason, mason_glow, "Embers", (0, 3, -17)),  POTTER=(potter, potter_glow, "Glow", (-5, 4, -8)), WEAVER=(weaver, weaver_glow, "Glow", (0, 12, -14)))
    for name, (tool, light, effect, emit) in crafts.items():
        kit.mesh(f"CH_{name}", tool())
        kit.mesh(f"CH_{name}_GLOW", light(), solid=False, effect=effect, emit=emit)
        kit.fit(f"CH_{name}", f"CH_{name}_GLOW")
    kit.mesh("CH_SMITH_KIT", smith_kit())
    kit.fit("CH_SMITH", "CH_SMITH_KIT")
    kit.mesh("CH_RAM", ram(), solid=False, anim="Slam")
    p = turn((0, 3.78, 0.6), 38)
    kit.fit("CH_SMITH", "CH_RAM", (p[0] - 9.6, p[1], p[2] - 10.2), 38)
    kit.mesh("CH_PIPE_GLOW", pipe_glow(), solid=False, effect="Glow")
    kit.mesh("CH_TANNER", tanner())
    for x in (-5.6, 5.6):
        kit.fit("CH_TANNER", "CH_PIPE_GLOW", (x, 1.4, -8.4))
    kit.mesh("CH_CARPENTER", carpenter())
    kit.mesh("CH_CARPENTER_GLOW", saw_glow(), solid=False, anim="Roll", effect="Embers")
    kit.fit("CH_CARPENTER", "CH_CARPENTER_GLOW", (0, 6.6, -14))
    for name, make in dict(KILN=home_kiln, VAULT=home_vault, STACK=home_stack, GROWN=home_grown, SAW=home_saw).items():
        kit.mesh(f"CH_HOME_{name}", make())
    kit.mesh("CH_SHRINE_BASE", shrine_base())
    kit.mesh("CH_SHRINE_RIB", shrine_rib())
    kit.mesh("CH_SHRINE_ROOF", shrine_roof())
    kit.mesh("CH_HEART_GLOW", shrine_core(), solid=False, anim="Hover", effect="Embers")

    # Where goods stand. What stands there depends on the shop, so stock() sets it out.
    for y in range(3):
        for x in range(3):
            kit.show("CH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.45 - 2.45, 2.97 + 3 * y, 1.3), (2.2, 2.5, 2))
    for x in range(3):
        kit.show("CH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 4, 1.15), (3.6, 7.5, 1.2), kind="wall")
    kit.show("CH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 5, 3))
    for x in range(4):
        kit.show("CH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0), (2.8, 3, 2.4))

    kit.mesh("CH_LANE_GATE", lane_gate(4.3))
    kit.mesh("CH_LANE_GATE_WIDE", lane_gate(6.2))
    kit.mesh("CH_LANE_WALL", lane_wall())

    plan = town(kit)
    set_lanes(kit, plan["lots"])
    views(kit, plan)
    kit.free(*kit.meshes)  # floors are worked out from the ground under each lot, with footings that go below it
    kit.finish()
    if kit.args.render:  # for checking by numbers
        count = {}
        for p in kit.placements:
            count[p["mesh"]] = count.get(p["mesh"], 0) + 1
        print("COUNTS", sorted(((kit.meshes[m]["triangles"] * n, kit.meshes[m]["triangles"], n, m) for m, n in count.items()), reverse=True))
        (pathlib.Path(kit.args.render) / "lots.json").write_text(json.dumps(plan["lots"], indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
