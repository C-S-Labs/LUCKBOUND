"""Where Rimeford lives and works: every lot of the stronghold in Frostveil, 48 buildings.

Time has frozen here, and people build with what it holds. Roofs are ships turned over and the backs of whales, their gables are
crossed tusks. Snow stops half way off the eaves, smoke stands still over the chimneys, a breaker hangs over a house as its roof.
Icicles are shards that hang on nothing. Only fire still moves, so nothing but flame and lamplight has a motion.

Shops, crafts, stores, guard houses, both inns and four homes stand in one shell of separate walls, drawn 28 studs wide and scaled
to the lot: floor, back, two sides, and a roof one can look up into. Shell and fittings: z = 0 is the front line, inside is
negative, y = 0 the floor. The closed homes are drawn round the middle of their lot. Everything stands where continent/rimeford.json
says, at a height taken from the land.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from city_wayhaven import DARK, hoop
from sculpt_tools import mix
from city_wayhaven_trades import disc, draw_flask, draw_loaf, draw_map, draw_ring, draw_shield, draw_sword, plate, slab, stock
from city_wayhaven_trades import good_sword
import city_wayhaven_trades as wayhaven
from town_wayhaven import lathe, shade
from city_rimeford_works import Town, gate_arch, moved, prong, snow_wall, stakes
import fittings as ft

P = TOWNS["rimeford"]
PALE, STONE, FOOT, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "STONE", "FOOT", "METAL", "DEEP", "WOOD", "LIGHT"))
WALLS, ROOFS, (RED, EMBER) = P["WALLS"], P["ROOFS"], P["ACCENT"]
IRON = shade(FOOT, 1.3)
WARMWOOD, HEARTHSTONE = 0x86604E, 0x9A8482  # walls and vaults on the inside: warmer than anything outdoors
BONE = mix(WOOD, STONE, 0.3)  # crucks, rafters and window frames: old timber, grey with frost
SNOW, SHADOW = 0xE9F1F7, 0xB4C8DC  # snow, and its cut edges
ICE, SMOKE, PANE, HIDE = 0x9CC4DC, 0xAFB9D0, 0xE0A04E, 0x8A6A52
WIDE, WALL = 28.4, 12.5  # the shell over its eaves, and the top of its walls
DEEPEST = 22.0  # the shell from its doorstep to its back
RISE, RUN = 1.15, 1.5  # one step
PAVED = 0.75  # a floor's least height over the land: the paving rises 0.6 above it
rng = np.random.default_rng(88)


def tone(color, spread=0.07):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def recolour(s):
    """Wayhaven's small things in this town's colours."""
    w = wayhaven
    swap = {w.GOLD: METAL, w.PALE: PALE, w.STONE: STONE, w.INDIGO: DEEP, w.INK: DEEP, w.VIOLET: ROOFS[1], w.TEAL: ROOFS[2], w.ROSE: RED,
            w.SLAB: ICE, w.WOOD: WOOD, w.GREEN: 0x5E8A7C, w.STRAW: 0xC9A66A, DARK: FOOT, w.LIGHT: LIGHT}
    s.colors = [swap.get(c, c) for c in s.colors]
    return s


# ---------------------------------------------------------------- curved things
def cut_box(s, x, y, z, color, c=0.25):
    """A box with its upper edges cut. Half the faces of Wayhaven's, whose lower edges nobody sees."""
    e = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[0], z[1]), (x[0], y[0], z[1])]
    return s.hull([*e, *[(a, y[1] - c, b) for a, _, b in e], *[(a + (c if a == x[0] else -c), y[1], b + (c if b == z[0] else -c)) for a, _, b in e]], color)


def face(s, pts, color, away):
    """One flat face whose front looks along `away`, so no list of corners has to be wound by hand."""
    a, b, c = (np.array(p, float) for p in pts[:3])
    n = np.cross(b - a, c - a)
    if np.linalg.norm(n) < 1e-6:
        n = np.cross(c - a, np.array(pts[-1], float) - a)
    return s.poly(pts, [tuple(range(len(pts))) if n @ np.array(away, float) >= 0 else tuple(range(len(pts)))[::-1]], color)


def smooth(points, n):
    """n + 1 rows on a soft curve through the points. Rows may hold more than a position, such as a radius."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for q in np.linspace(0, len(p) - 3, n + 1):
        k = min(int(q), len(p) - 4)
        t, (a, b, c, d) = q - k, p[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def tube(s, points, n, color, sides=6, flat=1.0):
    """A solid drawn along (x, y, z, radius). color: one, or a function of (length, side). flat squashes it across its bend."""
    rows = smooth(points, n)
    path, radius = rows[:, :3], np.maximum(rows[:, 3], 0.03)
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way[0], (0, 0, 1) if abs(way[0][2]) < 0.8 else (1, 0, 0))
    rings = []
    for p, r, w in zip(path, radius, way):
        side = side - w * (side @ w)
        side /= np.linalg.norm(side)
        up = np.cross(w, side)
        rings.append([p + (side * math.cos(a) * flat + up * math.sin(a)) * r for a in 2 * math.pi * np.arange(sides) / sides])
    pick = color if callable(color) else lambda i, k: color
    pts = [q for ring in rings for q in ring]
    faces = [(i * sides + k, (i + 1) * sides + k, (i + 1) * sides + (k + 1) % sides, i * sides + (k + 1) % sides) for i in range(n) for k in range(sides)]
    cols = [pick(i, k) for i in range(n) for k in range(sides)]
    a, b, c = (np.array(pts[i]) for i in faces[0][:3])
    if np.cross(b - a, c - a) @ (a - path[0]) < 0:
        faces = [f[::-1] for f in faces]
    s.poly(pts, faces, cols)
    face(s, rings[0], pick(0, 0), -way[0])
    return face(s, rings[-1], pick(n - 1, 0), way[-1])


def tusk(s, points, n=8, sides=6, bands=(0.22,), color=BONE, tip=BONE):
    """A bent timber, bound with iron."""
    marks = {round(b * n) for b in bands}
    return tube(s, points, n, lambda i, k: IRON if i in marks else tip if i >= n - 1 else shade(color, 1 - 0.13 * (k % 2) - 0.05 * (i % 2)), sides)


def mirror(points, x=-1):
    return [(p[0] * x, *p[1:]) for p in points]


def strakes(s, grid, colors, middle, lap=0.5, thick=0.7, inner=None, spread=0.09, back=None):
    """Planks lapped like a ship's. grid[i][j] runs from eave (i = 0) to ridge and along the hull; middle(p) is a point inside,
    level with p. inner gives it a second skin, for a roof seen from the room below; back a plain one, for what shows under its ends."""
    g = np.array(grid, float)
    for i in range(len(g) - 1):
        low, up, out = g[i], g[i + 1], []
        for j in range(g.shape[1]):
            n = np.cross(low[min(j + 1, g.shape[1] - 1)] - low[max(j - 1, 0)], up[j] - low[j])
            n /= np.linalg.norm(n)
            out.append(n if n @ (low[j] - middle(low[j])) > 0 else -n)
        out = np.array(out)
        a, b, c, d = low + out * lap, up + out * 0.08, low - out * thick, up - out * thick
        for j in range(g.shape[1] - 1):
            color = tone(colors[(i + (j + i) // 2) % len(colors)], spread)
            face(s, (a[j], a[j + 1], b[j + 1], b[j]), color, out[j])
            face(s, (a[j], a[j + 1], c[j + 1], c[j]) if i == 0 else (a[j], a[j + 1], low[j + 1], low[j]), shade(color, 0.62), low[j] - up[j])
            if inner:
                face(s, (c[j], c[j + 1], d[j + 1], d[j]), tone(inner, 0.08), -out[j])
            elif back is not None:
                face(s, (c[j], c[j + 1], d[j + 1], d[j]), back, -out[j])
        for j, k in ((0, 1), (-1, -2)):
            face(s, (a[j], b[j], d[j], c[j]), shade(colors[0], 0.8), low[j] - low[k])
    return s


def surface(grid, t, v):
    """A point on a hull at t strakes up and v from 0 to 1 along it. Below the eave (t < 0) it runs on and droops."""
    g = np.array(grid, float)
    q = np.clip(v, 0, 1) * (g.shape[1] - 1)
    j = min(int(q), g.shape[1] - 2)
    line = g[:, j] + (g[:, j + 1] - g[:, j]) * (q - j)
    if t < 0:
        d = line[0] - line[1]
        return line[0] + d * -t * 0.8 + np.array((0, -0.9 * t * t * np.linalg.norm(d) / 4, 0))
    i = min(int(t), len(line) - 2)
    return line[i] + (line[i + 1] - line[i]) * (t - i)


def snow(s, grid, middle, t0, t1, v0, v1, high=1.5, nt=4, nv=4):
    """A slab of snow lying on a hull. With t0 below 0 it has slid past the eave and stopped there."""
    top, base = {}, {}
    for i in range(nt + 1):
        for j in range(nv + 1):
            v = v0 + (v1 - v0) * j / nv
            t = t0 + (t1 - t0) * i / nt + (rng.uniform(-0.3, 0.25) if i in (0, nt) else 0)
            p = surface(grid, t, v)
            n = np.cross(surface(grid, t, min(v + 0.03, 1)) - surface(grid, t, max(v - 0.03, 0)), surface(grid, t + 0.05, v) - surface(grid, t - 0.05, v))
            n /= np.linalg.norm(n)
            n = n if n @ (p - middle(p)) > 0 else -n
            edge = 0.5 if i in (0, nt) or j in (0, nv) else 1
            top[i, j], base[i, j] = p + n * (0.5 + high * edge * rng.uniform(0.85, 1.15)), p + n * 0.02
    for i in range(nt):
        for j in range(nv):
            q = [top[i, j], top[i, j + 1], top[i + 1, j + 1], top[i + 1, j]]
            up = q[0] - base[i, j]
            face(s, q[:3], tone(SNOW, 0.025), up)
            face(s, [q[0], q[2], q[3]], tone(SNOW, 0.025), up)
            if t0 + (t1 - t0) * i / nt < 0:
                face(s, [base[i, j], base[i, j + 1], base[i + 1, j + 1], base[i + 1, j]], SHADOW, -up)
    for a, b, d in [((0, j), (0, j + 1), (1, j)) for j in range(nv)] + [((nt, j), (nt, j + 1), (nt - 1, j)) for j in range(nv)] + \
                   [((i, 0), (i + 1, 0), (i, 1)) for i in range(nt)] + [((i, nv), (i + 1, nv), (i, nv - 1)) for i in range(nt)]:
        face(s, [base[a], base[b], top[b], top[a]], tone(SHADOW, 0.05), base[a] - base[d])
    return s


def held(s, at, size, count=3, seed=0):
    """Lumps of snow that stopped as they fell."""
    r = np.random.default_rng(seed)
    y = 0.0
    for k in range(count):
        w = size * (1 - 0.24 * k)
        y -= w * 1.05 + 0.5
        s.rock((at[0] + r.uniform(-0.7, 0.7), at[1] + y, at[2] + r.uniform(-1.2, 1.2)), (w * 1.4, w, w * 1.3), tone(SNOW if k % 2 else PALE, 0.03), seed + k, 9)
    return s


def shard(s, x, y, z, long, wide=0.5, color=LIGHT):
    """An icicle that hangs on nothing; y is its top."""
    return s.hull([(x, y, z), (x - wide, y - long * 0.22, z), (x + wide, y - long * 0.22, z), (x, y - long * 0.22, z - wide), (x, y - long * 0.22, z + wide), (x, y - long, z)], color)


def smoke(s, at, size=1.0, lean=1):
    """Smoke that stopped as the wind took it. It stands on a chimney."""
    pts = [(0, 0, 0, 0.6), (0.3, 1.6, 0.1, 0.9), (1.2, 3.4, 0.3, 1.25), (2.6, 5.2, 0.2, 1.3), (3.9, 7.4, -0.2, 1.45), (4.6, 9.8, 0.1, 1.2), (6, 12, 0.3, 0.85), (6.8, 14, 0, 0.1)]
    return tube(s, [(at[0] + x * size * lean, at[1] + y * size, at[2] + z * size, r * size) for x, y, z, r in pts], 8,
                lambda i, k: shade(SMOKE, 1.12 - 0.09 * ((i + k) % 3) + 0.012 * i), 5)


def chimney(s, x, y, z, high, lean=1, size=1.0):
    s.box((x, y + high / 2, z), (3.4, high, 3.4), STONE, top=0.82)
    s.box((x, y + high * 0.45, z), (3.5, 0.7, 3.5), shade(STONE, 0.8))
    s.box((x, y + high + 0.3, z), (3.6, 0.8, 3.6), FOOT)
    s.hull([(x + a, y + high + b, z + c) for a, c in ((-1.7, -1.7), (0.2, -1.7), (0.2, 1.7), (-1.7, 1.7)) for b in (0.68, 1.2)], SNOW)
    return smoke(s, (x, y + high + 0.5, z), size, lean)


def courses(s, x, y, z, high, count, color, spread=0.1, rise=0.35, skip=None):
    """Blocks on a wall that faces +Z at z, or -Z when rise is negative; the lower ones larger and standing out further."""
    n = max(1, round((y[1] - y[0]) / high))
    lines = y[0] + (y[1] - y[0]) * (np.arange(n + 1) / n) ** 0.9
    for row in range(n):
        inner = np.linspace(0, 1, count + 1)[1:-1] + (0.25 / count if row % 2 else -0.25 / count) + rng.uniform(-0.08, 0.08, count - 1) / count
        cuts = [0, *inner, 1]
        for a, b in zip(cuts, cuts[1:]):
            l, r, low, top = x[0] + (x[1] - x[0]) * a + 0.1, x[0] + (x[1] - x[0]) * b - 0.1, lines[row] + 0.1, lines[row + 1] - 0.1
            if skip and skip((l + r) / 2, (low + top) / 2):
                continue
            q, c, e = z + rise * rng.uniform(0.5, 1.2) * (1.35 - 0.5 * row / n), tone(color, spread), 0.2
            back = [(l, low, z), (r, low, z), (r, top, z), (l, top, z)]
            front = [(l + e, low + e, q), (r - e, low + e, q), (r - e, top - e, q), (l + e, top - e, q)]
            faces = [(4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]  # no underside
            s.poly(back + front, faces if rise > 0 else [f[::-1] for f in faces], [c, shade(c, 0.94), shade(c, 1.08), shade(c, 0.94)])
    return s


def roundshield(s, at, r, color, yaw=0):
    one = Shape()
    one.hull([(x, y, 0) for x, y in disc(r, sides=7)] + [(x, y, 0.35) for x, y in disc(r * 0.97, sides=7)], METAL)
    one.poly([(x, y, 0.4) for x, y in disc(r * 0.8, sides=7)] + [(0, 0, 0.75)], [((k + 1) % 7, k, 7) for k in range(7)], [shade(color, 1.1 - 0.06 * (k % 3)) for k in range(7)])
    one.hull([(x, y, 0.5) for x, y in disc(r * 0.3, sides=4)] + [(0, 0, 1.05)], PALE)
    return s.add(one, at, yaw)


# ---------------------------------------------------------------- the shell
def base():
    """Footing and floor in one: dark stone far into the hill, a ship's deck on top."""
    s = Shape()
    s.hull([(x * w, y, z) for x in (-1, 1) for y, w, z in ((-24, 13.9, 0.2), (-24, 13.9, -21), (-1.1, 13.5, 0.2), (-1.1, 13.5, -20.9))], FOOT)
    s.hull([(x * 13.7, y, z) for x in (-1, 1) for z in (0.75, -21.1) for y in (-1.1, -0.15)], STONE)
    courses(s, (-13.3, 13.3), (-8, -1.2), 0.2, 3.4, 3, shade(STONE, 0.72), 0.12, 0.45)
    for q in (-1, 1):
        for z in (-3, -10.4, -18):  # buttresses, for the lots on a slope
            s.hull([(q * x, y, z + d) for d in (-1.1, 1.1) for x, y in ((13, -1.2), (14.1, -1.2), (13, -22), (15, -22))], shade(STONE, 0.66))
    for k in range(7):
        x = -13.2 + k * 3.77
        slab(s, (x + 0.07, x + 3.7), (-0.5, 0), (-20.2, 0.6), tone((WOOD, shade(WOOD, 1.2), 0x6E6A78)[k * 2 % 3], 0.06))
    return s


def back(kind=0):
    """The room's end wall. Streets run behind half the town, so its outside is a face too: a loading hatch under a hoist, or a chimney
    breast between two slits."""
    s = Shape()
    slab(s, (-12.6, 12.6), (0.02, WALL), (-20.6, -19.8), shade(WALLS[0], 0.8))
    courses(s, (-12.4, 12.4), (0.3, 7), -19.8, 3.3, 4, HEARTHSTONE, 0.08, 0.25)
    for k in range(4):  # planks above the stone
        slab(s, (-12.4 + k * 6.2, -12.4 + k * 6.2 + 6.04), (7.3, WALL), (-19.9, -19.5 + 0.12 * (k % 2)), tone(WARMWOOD, 0.08))
    slab(s, (-12.5, 12.5), (6.9, 7.5), (-19.9, -19.2), METAL)
    hole = (lambda x, y: abs(x) < 3.2 and 2.4 < y < 10.6) if kind == 0 else (lambda x, y: abs(x) < 3.4 or (abs(abs(x) - 7.4) < 1.5 and 4 < y < 9))
    courses(s, (-12.6, 12.6), (-3, 1.6), -20.6, 2.3, 7, shade(STONE, 0.72), 0.12, -0.75)
    courses(s, (-12.6, 12.6), (1.7, 8.8), -20.6, 1.75, 8, WALLS[2], 0.12, -0.36, hole)
    for k in range(7):  # boards above, upright, and the string course under them
        x = -12.6 + k * 3.6
        if kind or not 2 <= k <= 4:
            slab(s, (x + 0.05, x + 3.55), (9.5, WALL - 0.1), (-21.05 - 0.16 * (k % 2), -20.5), tone((WOOD, 0x5E5A66)[k % 3 == 1], 0.09))
    slab(s, (-12.8, 12.8), (8.9, 9.5), (-21.4, -20.5), METAL if kind else DEEP)
    out = Shape()  # drawn facing +Z and turned about
    if kind == 0:
        slab(out, (-3.1, 3.1), (2.6, 10.4), (-0.2, 0.1), FOOT)
        for q in (-1, 1):
            for k in range(3):
                slab(out, sorted((q * (0.08 + k), q * (0.98 + k))), (2.9, 10.1), (0.05, 0.34 + 0.08 * (k % 2)), tone(shade(WOOD, 1.25), 0.1))
            for y in (4, 8.8):
                out.hull([(q * x, y + e, z) for x, e in ((3.0, 0.42), (3.0, -0.42), (0.7, 0.12), (0.7, -0.12)) for z in (0.4, 0.62)], METAL)
            out.hull([(q * x, y, z) for x, y in ((3.1, 2.2), (4.1, 2.2), (3.1, 10.6), (3.9, 10.6)) for z in (-0.1, 0.95)], BONE)
        slab(out, (-4.4, 4.4), (1.7, 2.45), (-0.1, 1.7), STONE)
        slab(out, (-4.4, 4.4), (10.5, 11.5), (-0.1, 1.2), DEEP)
        out.beam((0, 12.0, -0.5), (0, 12.5, 5.4), 0.85, BONE, 4)  # the hoist
        out.beam((0, 9.6, 0.6), (0, 12.1, 3.4), 0.5, BONE, 4)
        out.beam((0, 12.2, 4.6), (0, 7.4, 4.6), 0.2, IRON, 4)
        lathe(out, (0, 6.4, 4.6), [(0.1, 0), (0.55, 0.35), (0.3, 1.1)], METAL, 6)
    else:
        out.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.3, -9, -0.1), (3.3, -9, 2.6), (3.0, 7.4, -0.1), (3.0, 7.4, 2.2))], shade(STONE, 0.74))
        out.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.0, 7.41, -0.1), (3.0, 7.41, 2.2), (1.9, 11, -0.1), (1.9, 11, 1.7), (1.9, 13.4, -0.1), (1.9, 13.4, 1.5))], shade(STONE, 0.86))
        courses(out, (-3.0, 3.0), (-1, 7.2), 2.2, 1.9, 3, STONE, 0.14, 0.3)
        slab(out, (-3.4, 3.4), (7.2, 7.8), (-0.1, 2.7), METAL)
        for q in (-1, 1):
            pane(out, q * 7.4, 4.4, 1.7, 3.8, 0.1)
    s.add(out, (0, 0, -20.6), 180)
    for x in (-11.6, 11.6):
        s.hull([(x + a, y, z) for a in (-0.75, 0.75) for y, z in ((-4, -20.5), (-4, -22.4), (WALL, -20.5), (WALL, -21.3))], BONE)
    return s


def side(out=1):
    """A side wall; `out` is the side the weather is on. Within it is plain, outside it has a foot, laid stone, a slit window or two, tie
    irons and a buttress. z = 0 is its front."""
    s = Shape()
    slab(s, (-0.42, 0.42), (0.02, WALL), (-19.7, -0.4), shade(WALLS[0], 0.8))
    for f in (-1, 1):
        one = Shape()
        x = (0.9, 19.3) if f > 0 else (-19.3, -0.9)
        c = 10.1 * f
        if f == out:
            slits = (c - 5.4, c + 5.4)
            courses(one, x, (-1.6, 1.9), 0.42, 1.75, 6, shade(STONE, 0.72), 0.12, 0.72)
            courses(one, x, (2.0, 7.05), 0.42, 1.68, 7, WALLS[2], 0.12, 0.34, lambda a, b: any(abs(a - q) < 1.35 and b > 2.6 for q in slits))
            for q in slits:
                pane(one, q, 3.1, 1.4, 3.4, 0.42)
            for k in range(3):  # lapped boards, the lowest standing out furthest
                slab(one, x, (7.65 + k * 1.62, 9.4 + k * 1.62), (0.35, 1.02 - 0.2 * k), tone((WOOD, 0x5E5A66, shade(WOOD, 1.2))[k], 0.07))
            one.hull([(c + a, y, z) for a in (-1.0, 1.0) for y, z in ((-9, 0.3), (-9, 2.6), (6.2, 0.3), (6.2, 1.2))], shade(STONE, 0.8))
            one.hull([(c + a, y, z) for a in (-1.2, 1.2) for y, z in ((6.2, 0.3), (6.2, 1.5), (7.0, 0.3))], PALE)
            for q in (c - 8.4, c + 8.4):  # tie irons
                for b in (-1, 1):
                    one.beam((q - 0.75, 8.9 - 0.75 * b, 1.06), (q + 0.75, 8.9 + 0.75 * b, 1.06), 0.3, IRON)
        else:
            courses(one, x, (0.1, 7.2), 0.42, 3.4, 3, WALLS[0], 0.1, 0.32)
            for k in range(2):  # strakes above the stone, lapped like the roof
                slab(one, x, (7.5 + k * 2.45, 9.9 + k * 2.45), (0.35, 0.86 - 0.16 * k), tone((WOOD, 0x6E6A78)[k % 2], 0.06))
        s.add(one, (0, 0, 0), 90 * f)
    slab(s, (-0.95, 0.95), (7.1, 7.6), (-19.5, -0.6), METAL)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((1.0, 0.02, -1.5), (1.0, 0.02, 0.5), (0.8, WALL, -1.5), (0.8, WALL, 0.1))], DEEP)
    return s


def front():
    """One side of a closed front, alike on both faces, with a window. 8.5 wide, its middle at the origin."""
    s = Shape()
    slab(s, (-4.2, 4.2), (0.02, WALL - 0.1), (-0.5, 0.5), shade(WALLS[1], 0.72))
    for f in (0, 180):
        one = Shape()
        courses(one, (-4.2, 4.2), (0.1, WALL - 0.2), 0.5, 2.05 if f == 0 else 6, 4 if f == 0 else 3, WALLS[1], 0.11, 0.4, lambda x, y: abs(x) < 1.7 and 3.4 < y < 10.5)
        pane(one, 0, 4, 2.6, 5, 0.5)
        s.add(one, yaw=f)
    for x in (-3.9, 3.9):
        s.hull([(x + a, y, b) for a in (-0.45, 0.45) for y, q in ((0.02, 1.2), (WALL - 0.1, 0.85)) for b in (-q, q)], BONE)
    return s


def pane(s, x, y, wide, high, z, light=PANE):
    """A pointed window, deep in a frame of tusk. light None leaves the pane out, for one that glows."""
    w, up = wide / 2, y + high - wide * 0.55
    line = [(-w, y), (-w, up), (0, y + high), (w, up), (w, y)]
    if light:
        plate(s, [(x + a, b) for a, b in line], (z - 0.1, z + 0.12), light)
    edge = [(-w - 0.6, y), (-w - 0.6, up + 0.1), (0, y + high + 0.9), (w + 0.6, up + 0.1), (w + 0.6, y)]
    pts = [(x + a, b, z + c) for (a, b), (e, f) in zip(line, edge) for a, b, c in ((a, b, -0.05), (a, b, 0.75), (e, f, 0.75), (e, f, -0.05))]
    s.poly(pts, [(k + j, k + j + 4, k + j + 5, k + j + 1) for k in range(0, 16, 4) for j in range(3)], BONE)
    slab(s, (x - w - 0.8, x + w + 0.8), (y - 0.55, y), (z - 0.1, z + 1.0), SNOW)
    f = z + 0.34  # the bars show from the front only
    m = y + high * 0.42
    s.poly([(x - 0.15, y, f), (x + 0.15, y, f), (x + 0.15, y + high * 0.95, f), (x - 0.15, y + high * 0.95, f)], [(0, 1, 2, 3)], DEEP)
    return s.poly([(x - w, m, f - 0.03), (x + w, m, f - 0.03), (x + w, m + 0.28, f - 0.03), (x - w, m + 0.28, f - 0.03)], [(0, 1, 2, 3)], DEEP)


def light(s, x, y, wide, high, z):
    w, up = wide / 2, y + high - wide * 0.55
    return plate(s, [(x - w, y), (x + w, y), (x + w, up), (x - w, up), (x, y + high)], (z - 0.08, z + 0.14), WARM)


def leaf(s, x, y, wide, high, z, color=RED):
    """The face of a door: red boards, bone straps, and a ring to pull it by."""
    for k in range(4):
        w = wide / 4
        slab(s, (x - wide / 2 + k * w + 0.05, x - wide / 2 + (k + 1) * w - 0.05), (y, y + high), (z - 0.1, z + 0.35 + 0.1 * (k % 2)), tone(color, 0.08))
    for h in (0.16, 0.76):
        s.hull([(x - wide / 2 + a, y + high * h + b, z + c) for a, b in ((0.1, -0.5), (0.1, 0.5), (wide * 0.86, 0)) for c in (0.4, 0.75)], BONE)
    return s.hull([(x + wide * 0.33 + a, y + high * 0.45 + b, z + c) for a, b, c in ((-0.5, 0, 0.4), (0.5, 0, 0.4), (0, 0.8, 0.4), (0, -0.8, 0.4), (0, 0, 1.0))], METAL)


def door():
    """An open door, hung at its origin and reaching along +X."""
    s = Shape()
    slab(s, (0.1, 8.3), (0.1, 12), (-0.25, 0.25), DEEP)
    for yaw in (0, 180):
        one = Shape()
        leaf(one, 4.2 if yaw == 0 else -4.2, 0.2, 7.9, 11.6, 0.28)
        s.add(one, yaw=yaw)
    return s


def steps():
    """A flight down from the doorstep. It simply runs on into the ground, so one mesh suits every height."""
    s = Shape()
    flight(s, 0, 0, 0, 23, 13)
    return s


def flight(s, x, y, z, wide, count):
    """Steps down and out from (y, z), between two stepped cheeks of dark stone with a little snow on them."""
    for k in range(count):
        top = y - RISE * (k + 1)
        slab(s, (x - wide / 2, x + wide / 2), (top - 5, top), (z + RUN * k, z + RUN * (k + 1)), tone((STONE, WALLS[1])[k % 2], 0.05))
    run, drop, k = count * RUN, count * RISE, RISE / RUN
    for q in (-1, 1):
        a = sorted(x + q * (wide / 2 + e) for e in (-0.05, 1.3))
        s.hull([(b, h, d) for b in a for h, d in ((y + 0.35, z), (y - 7, z), (y - drop + 0.35, z + run), (y - drop - 7, z + run))], shade(STONE, 0.7))
        c = (a[0] - 0.22, a[1] + 0.22)
        for i in range(4):  # coping stones
            z0, z1 = z + run * i / 4 - 0.05, z + run * (i + 1) / 4 - 0.12
            s.hull([(b, y + 0.36 - (d - z) * k + h, d) for b in c for d in (z0, z1) for h in (0, 0.5)], tone(STONE, 0.1))
        s.box((sum(a) / 2, y - 0.6, z + 0.75), (1.9, 3.6, 1.5), tone(STONE, 0.05), top=0.8)
    return s


# ---------------------------------------------------------------- roofs of the shell
PROW = [(14.0, 10.6), (13.4, 14.0), (11.3, 17.2), (8.0, 19.8), (4.2, 21.5), (0, 22.2)]


def prow_at(t, v, q=1):
    """A point of the ship: t from eave to ridge, v from stern (0) to bow (1). Its keel lifts and juts out over the front."""
    i = min(int(t * 5), 4)
    (x0, y0), (x1, y1) = PROW[i], PROW[i + 1]
    k = t * 5 - i
    x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    z0, z1 = -21.4 - 1.2 * t ** 1.5, 0.7 + 4.6 * t ** 1.6
    return (q * x * (1 - 0.05 * (2 * v - 1) ** 2), y + (3.6 * v ** 4 + 1.6 * (1 - v) ** 4) * t ** 1.2, z0 + (z1 - z0) * v)


def roof_prow(a, b, wall):
    s = Shape()

    def middle(p):
        return np.array((0, min(p[1], 13), p[2]))
    hull = {q: [[prow_at(i / 5, v, q) for v in np.linspace(0, 1, 6)] for i in range(6)] for q in (-1, 1)}
    for q in (-1, 1):
        strakes(s, hull[q], (a, shade(a, 0.86), b), middle, inner=WARMWOOD)
        arch = [(q * 13.1, -1.5, 1.5, 1.25), (q * 14.1, 5, 1.6, 1.3), (q * 13.7, 11.5, 1.5, 1.2)]
        arch += [(q * (x + 0.2), y + 0.5, z + 0.3, r) for (x, y, z), r in ((prow_at(0.42, 1), 1.1), (prow_at(0.7, 1), 1.0))]
        tusk(s, [*arch, (q * 0.6, 26.6, 5.5 + 0.55 * q, 0.85), (-q * 3.4, 30.4, 5.6 + 0.5 * q, 0.55), (-q * 4.2, 34, 4.6 + 0.3 * q, 0.06)], 10, 4, (0.12, 0.36))
        for v in (0.14, 0.5):  # ribs in the vault
            z = prow_at(0, v)[2]
            tube(s, [(q * 12.6, 11.4, z, 0.5), *[(x * 0.93, y - 0.95, z, 0.5) for x, y, _ in (prow_at(t, v, q) for t in (0.3, 0.6, 0.85))], (0, prow_at(1, v)[1] - 1.1, z, 0.55)], 4, BONE, 3)
        s.hull([(q * x, y, z) for x in (12.2, 13.5) for y in (WALL - 0.4, WALL + 0.6) for z in (-20.4, -0.4)], DEEP)
    tube(s, [(*prow_at(1, v)[:2], prow_at(1, v)[2], 0.75) for v in np.linspace(0, 1, 6)], 6, DEEP, 4)
    tusk(s, [(0, 21, -21.6, 1.0), (0, 24.6, -23, 0.8), (0, 28, -22.4, 0.4), (0, 29.4, -20.6, 0.05)], 5, 5)
    for z0, z1, d, count in ((-1.1, -0.35, 1, 7), (-20.4, -19.7, -1, 3)):  # gables: boards, upright, uneven
        s.hull([(q * x, y, z) for q in (-1, 1) for z in (z0, z1) for x, y in ((12.6, WALL - 0.1), (12.5, 14), (10.5, 17), (7.4, 19.5), (3.9, 21.2), (0, 22))], shade(wall, 0.72))
        w = 12.1 / count - 0.12
        for k in range(count):
            x = -12.1 + (2 * k + 1) * 12.1 / count
            tops = [np.interp(abs(x + e), [0, 3.9, 7.4, 10.5, 12.5], [21.9, 21, 19.2, 16.6, 13.4]) for e in (-w, w)]
            f = (z1 if d > 0 else z0) + d * (0.3 + 0.2 * (k % 2))
            s.hull([(x + e, y, z) for e, t in zip((-w, w), tops) for y in (13.8, t) for z in (f, f - d * 0.6)], tone(wall, 0.09))
    slab(s, (-12.8, 12.8), (12.4, 13.7), (-1.9, 0.4), DEEP)
    for x in (-6.4, 6.4):
        pane(s, x, 14.4, 2.6, 3.7, 0.1, None)
    snow(s, hull[1], middle, -1.1, 2.3, 0.18, 0.62, 1.7, 3, 3)
    snow(s, hull[1], middle, 3.1, 4.7, 0.05, 0.86, 1.1, 1, 4)
    snow(s, hull[-1], middle, 0.6, 4.5, 0.5, 0.92, 1.5, 3, 3)
    snow(s, hull[-1], middle, 1.8, 4.6, 0.04, 0.36, 1.2, 2, 2)
    held(s, (16.2, 8, -13), 2.2, 2, 5)
    held(s, (-15, 10, -5), 1.7, 2, 8)
    return chimney(s, -6.4, 18.5, -15.5, 6.6)


def prow_light():
    s = Shape()
    for x in (-6.4, 6.4):
        light(s, x, 14.4, 2.6, 3.7, 0.15)
    return s


WHALE = [(1.9, 12.9), (1.2, 16.0), (-1.0, 19.0), (-4.2, 21.4), (-7.6, 22.8), (-10.3, 23.3)]


def whale_at(t, v, q=1):
    """A point of the whale's back: t from eave to spine, v from tail (0) to head (1), q = 1 the street side."""
    i = min(int(t * 5), 4)
    (z0, y0), (z1, y1) = WHALE[i], WHALE[i + 1]
    k, x = t * 5 - i, -14.2 + 28.4 * v
    f = (1 - abs(2 * v - 1.0) ** 2.8 * 0.97) ** 0.55
    y = WALL + 0.4 + (y0 + (y1 - y0) * k - WALL - 0.4) * f * (0.9 + 0.2 * v)
    return (x, y, -10.3 + q * (z0 + (z1 - z0) * k + 10.3) * (0.93 + 0.07 * f))


def roof_whale(a, b, wall):
    s = Shape()

    def middle(p):
        return np.array((p[0] * 0.8, 11, -10.3 + (p[2] + 10.3) * 0.3))
    hull = {q: [[whale_at(i / 5, v, q) for v in (0, 0.07, 0.22, 0.5, 0.78, 0.93, 1)] for i in range(6)] for q in (-1, 1)}
    for q in (-1, 1):
        strakes(s, hull[q], (a, b, shade(a, 0.88)), middle, inner=WARMWOOD)
    for v in (0.1, 0.32, 0.68, 0.9):  # ribs over the back, their points hooked round the eaves
        line = [whale_at(t, v, q) for q, ts in ((1, (0, 0.35, 0.7)), (-1, (1, 0.7, 0.35, 0))) for t in ts]
        path = [(line[0][0], 11.9, 3.2, 0.1)]
        for x, y, z in line:
            n = np.array((0, y - 9, z + 10.3))
            n = n / np.linalg.norm(n) * 0.75
            path.append((x, y + n[1], z + n[2], 0.8))
        tusk(s, [*path, (line[-1][0], 11.4, -23.6, 0.1)], 10, 4, (0.17, 0.83))
    for k in range(7):  # the spine
        v = 0.08 + 0.84 * k / 6
        x, y, z = whale_at(1, v)
        s.hull([(x + e, y + h, z + d) for e in (-0.6, 0.6) for h, d in ((-0.2, -1), (-0.2, 1), (1, -0.6), (1, 0.6), (2.8 - abs(k - 4) * 0.2, -0.9))], tone(BONE, 0.05))
    slab(s, (-12.8, 12.8), (12.4, 13.6), (-1.8, 0.3), DEEP)
    slab(s, (-12.8, 12.8), (12.4, 13.6), (-20.8, -19.6), DEEP)
    for k in range(8):  # a carved running wave
        x = -11.4 + k * 3.1
        s.hull([(x + e, h, d) for e, h in ((-1.4, 12.5), (1.4, 12.5), (0.9, 13.5), (0.2, 13.5)) for d in (0.2, 0.7)], BONE)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x in (12.4, 13.3) for y, z in ((WALL - 0.3, -20.3), (WALL - 0.3, -0.3), (14, -4), (14, -16.6))], shade(wall, 0.8))
    for x in (-7.1, 7.1):  # dormers
        s.hull([(x + e, y, z) for e, y in ((-2, 14), (2, 14), (-2, 17), (2, 17), (0, 19)) for z in (0.6, -5)], shade(wall, 0.85))
        pane(s, x, 14.4, 2.4, 3.8, 0.6, None)
        for q in (-1, 1):
            s.hull([(x + q * e, y, z) for e, y in ((2.7, 16.4), (2.7, 17), (0, 19.2), (0, 20.2)) for z in (1.7, -5)], shade(b, 0.9))
    snow(s, hull[1], middle, 2.6, 4.8, 0.36, 0.66, 1.6, 2, 3)  # nothing lower down: the sign hangs there
    snow(s, hull[1], middle, 3.2, 4.7, 0.7, 0.92, 1.2, 1, 2)
    snow(s, hull[-1], middle, -0.9, 2.4, 0.15, 0.55, 1.6, 3, 3)
    snow(s, hull[-1], middle, 2.8, 4.8, 0.4, 0.92, 1.1, 1, 4)
    for k in range(7):  # held icicles, ice and not light: the panes are what should draw the eye
        shard(s, -12 + k * 4 + 0.6 * (k % 2), 13.6, 3.3 + 0.3 * (k % 2), (1.7, 1.2, 2.0, 1.4)[k % 4], 0.34, ICE)
    return chimney(s, 9, 17, -15.6, 8, -1)


def pair_light():
    """Two panes, 7.1 either side of the door. Every closed home and whale-back roof has its frames at that distance."""
    s = Shape()
    for x in (-7.1, 7.1):
        light(s, x, 0, 2.4, 3.8, 0)
    return s


# ---------------------------------------------------------------- closed homes, drawn round the middle of the lot
def entry(s, z, color=RED, y=0.0, count=12, hood=True):
    """A shut door between two tusks, its doorstep and the steps down."""
    leaf(s, 0, y + 0.1, 7.8, 11.6, z, color)
    for q in (-1, 1):
        slab(s, sorted((q * 3.9, q * 4.9)), (y - 0.5, y + 12), (z - 0.6, z + 1.1), DEEP)
        if hood:
            tusk(s, [(q * 5.3, y - 1.5, z + 1.5, 0.75), (q * 5.8, y + 5, z + 1.7, 0.75), (q * 4.4, y + 10.6, z + 1.9, 0.65), (q * 0.4, y + 14.2, z + 2 + 0.3 * q, 0.5), (-q * 2.4, y + 16.6, z + 2 + 0.3 * q, 0.05)], 7, 4)
    slab(s, (-5, 5), (y + 11.9, y + 13.2), (z - 0.6, z + 1.3), DEEP)
    slab(s, (-6, 6), (y - 8, y - 0.02), (z - 0.5, z + 2.6), STONE)
    for q in (-1, 1):  # nails in the hinges, a grating to scrape boots on, a lantern of cold iron either side
        for h, xs in ((0.16, (-3.4, -1.9, -0.4)), (0.76, (-3.4, -1.9, -0.4))):
            for x in xs if q > 0 else ():
                s.hull([(x + a, y + 0.1 + 11.6 * h + b, z + c) for a, b, c in ((-0.17, 0, 0.7), (0.17, 0, 0.7), (0, 0.17, 0.7), (0, -0.17, 0.7), (0, 0, 0.92))], IRON)
        x0 = q * 7.6  # a ledge under each window: firewood on one, a cask and a sack on the other
        slab(s, (x0 - 2.1, x0 + 2.1), (y - 8, y + 0.7), (z + 0.35, z + 2.35), shade(STONE, 0.8))
        cut_box(s, (x0 - 2.25, x0 + 2.25), (y + 0.72, y + 1.1), (z + 0.3, z + 2.5), tone(STONE, 0.06), 0.12)
        if q > 0:
            for i, n in enumerate((4, 3, 2)):
                for k in range(n):
                    s.beam((x0 + (k - (n - 1) / 2) * 0.82, y + 1.5 + i * 0.7, z + 0.75), (x0 + (k - (n - 1) / 2) * 0.82, y + 1.5 + i * 0.7, z + 2.3), 0.76, tone(0x7A5F4A, 0.16), 6)
        else:
            cask(s, (x0 - 0.9, y + 1.11, z + 1.4), 0.78, 1.9)
            sack(s, (x0 + 0.9, y + 1.11, z + 1.4), 0.62)
    return flight(s, 0, y, z + 2.6, 10, count)


def home_long(a, b, wall, cloth):
    """A longship keel up, its bow to the street and its shields still along the rail."""
    s = Shape()
    line = [(12.6, 2.8), (12.6, 7.6), (11.2, 12.2), (8.2, 16), (4.4, 18.6), (0, 19.8)]

    def at(i, v, q):
        x, y = line[i]
        t, m = i / 5, (0.56 - v) / 0.56 if v < 0.56 else (v - 0.56) / 0.44
        z0, z1 = -9.6 - 1.8 * t, 8.6 + 2.6 * t ** 1.5
        return (q * x * (1 - (0.42 if v < 0.56 else 0.1) * m * m), y + (4.4 * v ** 4 + 3.4 * (1 - v) ** 4) * t ** 1.2, z0 + (z1 - z0) * v)

    def middle(p):
        return np.array((0, min(p[1], 8), p[2]))
    hull = {q: [[at(i, v, q) for v in (0, 0.18, 0.4, 0.7, 1)] for i in range(6)] for q in (-1, 1)}
    s.hull([(q * x, y, z) for q in (-1, 1) for y in (-24, 4) for x, z in ((6.4, -9), (11.6, -1), (10.9, 7.4))], FOOT)
    for q in (-1, 1):
        strakes(s, hull[q], (a, shade(a, 0.86), b), middle, back=shade(WARMWOOD, 0.75))
        for k, v in enumerate((0.36, 0.6, 0.84)):
            p = surface(hull[q], 0.55, v)
            roundshield(s, (p[0] + q * 0.4, p[1], p[2]), 1.65, (cloth, PALE, cloth)[k], q * 90)
    s.hull([(q * x * 0.9, y, z) for q in (-1, 1) for z in (6.6, 7.4) for x, y in ((12.1, -2), (12.4, 7.6), (11.2, 12.2), (8.2, 16.2), (4.4, 19.6), (0, 21.2))], shade(wall, 0.72))
    courses(s, (-10.6, 10.6), (-6, 4), 7.4, 3, 5, WALLS[0], 0.1, 0.5, lambda x, y: abs(x) < 4)
    for k in range(8):
        x = -9.1 + k * 2.6
        tops = [np.interp(abs(x + e), [0, 4, 7.4, 10, 11], [20.8, 19, 15.6, 11.8, 8]) for e in (-1.2, 1.2)]
        s.hull([(x + e, y, z) for e, t in zip((-1.2, 1.2), tops) for y in (4.2 if abs(x) > 5 else 12.6, t) for z in (7.2, 7.9 + 0.2 * (k % 2))], tone(wall, 0.09))
    for x in (-7.1, 7.1):
        pane(s, x, 4.8, 2.4, 3.8, 8.1, None)
    pane(s, 0, 14.6, 2.2, 3.4, 8, PANE)
    entry(s, 7.9, cloth, hood=False)
    tube(s, [(*at(5, v, 1)[:2], at(5, v, 1)[2], 0.8) for v in np.linspace(0, 1, 6)], 6, DEEP, 4)
    tusk(s, [(0, 18, 8.8, 1.2), (0, 22, 11.0, 1.1), (0, 25.4, 12.6, 0.85), (0, 28.4, 13.4, 0.5)], 6, 6, (0.35,))
    tusk(s, [(0, 18, -10, 1.0), (0, 22, -11.4, 0.8), (0, 25, -12.2, 0.4)], 4, 5)
    snow(s, hull[1], middle, -0.35, 2.6, 0.14, 0.6, 1.6, 3, 3)
    snow(s, hull[1], middle, 3.2, 4.7, 0.2, 0.9, 1.1, 1, 3)
    snow(s, hull[-1], middle, 1.1, 4.6, 0.36, 0.9, 1.6, 3, 3)
    return chimney(s, -4.6, 16, -5.6, 7)


def home_rib(a, b, wall, cloth):
    """The house in the whale: a dark back inside its own ribs, which stand clear of it and reach the ground."""
    s = Shape()
    line = [(8.7, 0.4), (9.2, 5.6), (7.8, 10.6), (5, 14.4), (2.2, 16.4), (0, 17)]

    def at(i, v, q):
        z, y = line[i]
        f = max(1 - abs(2 * v - 1.06) ** 2.6 * 0.86, 0.06) ** 0.6
        return (-12.6 + 25.2 * v, 0.4 + (y - 0.4) * f, q * z * (0.55 + 0.45 * f))

    def middle(p):
        return np.array((p[0] * 0.7, 2, 0))
    hull = {q: [[at(i, v, q) for v in (0, 0.08, 0.24, 0.5, 0.76, 0.92, 1)] for i in range(6)] for q in (-1, 1)}
    s.hull([(x * k, y, z * k) for y, k in ((-24, 1.05), (0.9, 1)) for x, z in ((-12.4, -6), (-12.4, 6), (12.4, -6), (12.4, 6), (-9, 8.9), (9, 8.9), (-9, -8.9), (9, -8.9))], FOOT)
    courses(s, (-9, 9), (-7, 0.8), 9, 3.2, 4, shade(STONE, 0.8), 0.1, 0.5, lambda x, y: abs(x) < 4)
    for q in (-1, 1):
        strakes(s, hull[q], (a, shade(a, 0.88), b), middle, 0.6)
        s.hull([(q * x, y, z) for x, y, z in ((12.2, 0, -5), (12.2, 0, 5), (12.2, 7, -3.4), (12.2, 7, 3.4), (10, 0, -5), (10, 0, 5), (10, 8, 0))], shade(wall, 0.8))
    for x, k in ((-12, 0.62), (-9.9, 0.86), (-4.4, 1.03), (4.9, 1.06), (9.9, 0.92), (12.2, 0.7)):
        w = 0.9 if abs(x) > 5.5 else 0.95
        high = 19.2 * k
        half = [(-3, 11.2 * w), (high * 0.36, 11.9 * w), (high * 0.68, 10.2 * w), (high * 0.92, 5.6 * w)]
        if abs(x) < 5.5:  # these two spring from over the door
            half = [(11.8, 11.6), (high * 0.8, 9), (high * 0.94, 5)]
        back_ = [(-3, 11.2 * w), (high * 0.36, 11.9 * w), (high * 0.68, 10.2 * w), (high * 0.92, 5.6 * w)]
        tusk(s, [(x, y, z, 0.35 if n == 0 and abs(x) < 5.5 else 0.8) for n, (y, z) in enumerate(half)] + [(x, high, 0, 0.8)] + [(x, y, -z, 0.8) for y, z in back_[::-1]], 9, 4, (0.27, 0.73))
    for k in range(7):
        x = -11.6 + k * 3.9
        y = 17.6 * (1 - abs(x - 0.8) ** 2.6 / 12.6 ** 2.6 * 0.86) ** 0.6 if abs(x) < 12.6 else 9
        s.hull([(x + e, y + h, d) for e in (-0.75, 0.75) for h, d in ((-1.2, -1.2), (-1.2, 1.2), (1.6, -0.8), (1.6, 0.8), (4.2 - 0.4 * abs(k - 3), 0))], tone(BONE, 0.05))
    s.hull([(q * x, y, z) for q in (-1, 1) for z in (3, 9.3) for x, y in ((5, -1), (5, 11.8), (3.2, 14.2), (0, 16))], shade(wall, 0.85))
    for q in (-1, 1):  # the mouth's own small roof
        s.hull([(q * x, y, z) for x, y in ((6.2, 11), (6.2, 11.8), (0, 16), (0, 17.2)) for z in (3.4, 11.2)], shade(a, 0.95))
        s.hull([(q * x, y, 9.9 + d) for x, y in ((7.1 - 2.2, 3.4), (7.1 + 2.2, 3.4), (7.1 - 2.2, 8.2), (7.1 + 2.2, 8.2), (7.1, 10.4)) for d in (-0.1, -5)], shade(wall, 0.9))
        pane(s, q * 7.1, 4.2, 2.4, 3.8, 9.8, None)
        s.hull([(q * x, y, z) for x, y in ((9.7, 8.0), (9.7, 8.7), (7.1, 10.6), (7.1, 11.6), (5.3, 9.2), (5.3, 9.9)) for z in (5, 11)], shade(b, 0.9))
        tusk(s, [(q * 5.6, -1.5, 11, 0.8), (q * 6.6, 5, 11.4, 0.8), (q * 5, 11.4, 11.8, 0.7), (q * 0.4, 16.4, 12 + 0.35 * q, 0.55), (-q * 2.8, 19.6, 11.8 + 0.3 * q, 0.05)], 8, 5)
    entry(s, 9.4, cloth, hood=False)
    snow(s, hull[1], middle, 2.4, 4.8, 0.08, 0.9, 1.3, 2, 4)
    snow(s, hull[-1], middle, -0.1, 3.4, 0.3, 0.72, 1.7, 3, 3)
    held(s, (-10.9, 9.5, 11.4), 1.5, 2, 12)
    return chimney(s, 7.6, 12, -4.4, 8, -1)


def home_horn(a, b, wall, cloth):
    """A round lodge drawn up into one bent horn, as if the wind that turned it had stopped with it."""
    s = Shape()
    lathe(s, (0, 0, -0.4), [(11.8, -24), (11.4, -1), (11.9, -0.6), (11.9, 0.3), (10.7, 0.4), (10.2, 10)], lambda i, k: (FOOT, STONE, STONE, STONE, tone(wall, 0.06))[i], 12)
    for row in range(3):
        for k in range(12):
            if (k + row) % 2 and k not in (0, 11, 5, 6):
                t = 2 * math.pi * (k + 1) / 12
                r = 10.55 - row * 0.13
                one = Shape()
                slab(one, (-2.3, 2.3), (0.7 + row * 3, 3.4 + row * 3), (-0.6, 0.35), tone(wall, 0.12))
                s.add(one, (math.sin(t) * (r - 0.45), 0, -0.4 + math.cos(t) * (r - 0.45)), math.degrees(t))
    axis = smooth([(0, 8, -0.4), (0, 14, -0.5), (0.5, 19, -0.5), (1.5, 24, -0.2), (3.1, 28.6, 0.2), (5.4, 32.6, 0.6)], 9)
    r = [13.0, 10.6, 8.5, 6.7, 5.1, 3.7, 2.7, 1.8, 1.0, 0.08]
    for i in range(9):  # each course laps the one below
        way = axis[i + 1] - axis[i]
        lean = [np.array((0, 1, 0)) if j == 0 else axis[min(j + 1, 9)] - axis[max(j - 1, 0)] for j in (i, i + 1)]
        rings = []
        for c, n, q in zip((axis[i] - way * 0.12, axis[i + 1]), lean, (r[i] + 0.55, r[i + 1])):
            n = n / np.linalg.norm(n)
            u = np.cross(n, (0, 0, 1))
            u /= np.linalg.norm(u)
            w = np.cross(u, n)
            rings.append([c + (u * math.cos(t) + w * math.sin(t)) * q for t in 2 * math.pi * (np.arange(11) + 0.5 * i) / 11])
        for k in range(11):
            m = (k + 1) % 11
            face(s, (rings[0][k], rings[0][m], rings[1][m], rings[1][k]), tone((a, b, shade(a, 0.88))[(k + i) % 3], 0.06), rings[0][k] - axis[i])
        face(s, rings[0], shade(a, 0.55), -way)
    twist = []  # a rope of roots winds up it and holds the shingles
    for k in range(17):
        f = k / 16 * 8.6
        i = min(int(f), 8)
        c, q = axis[i] + (axis[i + 1] - axis[i]) * (f - i), r[i] + (r[i + 1] - r[i]) * (f - i) + 0.35
        t = 0.6 + k * 0.62
        n = axis[i + 1] - axis[i]
        n = n / np.linalg.norm(n)
        u = np.cross(n, (0, 0, 1))
        u /= np.linalg.norm(u)
        w = np.cross(u, n)
        twist.append((*(c + (u * math.cos(t) + w * math.sin(t)) * q), max(0.72 - k * 0.032, 0.15)))
    tube(s, twist, 24, lambda i, k: IRON if i % 8 == 4 else shade(BONE, 1 - 0.12 * (k % 2)), 4)
    s.hull([(q * x, y, z) for q in (-1, 1) for z in (6, 10) for x, y in ((9.6, -9), (9.6, 9), (8, 10.6), (0, 14.2))], shade(wall, 0.88))
    courses(s, (-9.5, 9.5), (-7, 10), 10, 2.8, 5, wall, 0.1, 0.4, lambda x, y: (abs(x) < 4.6 and y > -1) or (abs(abs(x) - 7.1) < 1.9 and 3.4 < y < 8.6))
    for q in (-1, 1):
        pane(s, q * 7.1, 4.2, 2.4, 3.8, 10.1, None)
        s.hull([(q * x, y, z) for x, y in ((10.8, 8.8), (10.8, 9.7), (0, 14), (0, 15.3)) for z in (4, 11.8)], shade(b, 0.95))
        s.hull([(q * x, y, z) for x, y in ((11, 9.6), (9, 11.6), (3.4, 14), (3.4, 14.4), (9, 11.0)) for z in (5, 11.5)], SNOW)
    entry(s, 10.1, cloth)
    for t in (2.2, 4.1):  # drifts that never finished sliding
        tube(s, [(math.sin(t) * 9, 14.5, math.cos(t) * 9, 0.6), (math.sin(t) * 12, 11, math.cos(t) * 12, 1.7), (math.sin(t) * 14.2, 8.4, math.cos(t) * 13.4, 1.4), (math.sin(t) * 14.8, 5.4, math.cos(t) * 13.8, 0.3)], 5, lambda i, k: tone(SNOW, 0.03), 6)
    return chimney(s, -6.6, 10, -4.6, 7, -1, 0.85)


def home_wave(a, wall, cloth):
    """A snow slide that stopped in the air. Someone put a house under it."""
    s = Shape()
    slab(s, (-12.6, 12.6), (-24, 0.3), (-9.6, 8.4), FOOT)
    slab(s, (-12.2, 12.2), (0.2, 12), (-9, 8), shade(wall, 0.76))
    courses(s, (-12.4, 12.4), (-7, 0.2), 8.4, 3.4, 5, shade(STONE, 0.8), 0.1, 0.5, lambda x, y: abs(x) < 4)
    courses(s, (-12.2, 12.2), (0.4, 11.8), 8, 2.8, 7, wall, 0.12, 0.5, lambda x, y: abs(x) < 4.8 or (abs(abs(x) - 7.1) < 2 and 3.4 < y < 8.8))
    for q in (-1, 1):
        one = Shape()
        courses(one, (-8.8, 8.8), (0.4, 11.8), 12.2, 2.8, 4, wall, 0.12, 0.45)
        s.add(one, yaw=90 * q)
        pane(s, q * 7.1, 4.2, 2.4, 3.8, 8.1, None)
    slab(s, (-12.8, 12.8), (12, 13), (-9.4, 9), DEEP)
    entry(s, 8.1, cloth, hood=False)
    outer = [(-10.4, -4), (-12, 5), (-11.4, 13), (-8.8, 20.5), (-3.6, 26.6), (2.6, 29.6), (8.6, 28.6), (12.4, 25), (12.6, 21.4)]
    inner = [(10.6, 23.6), (7.2, 25.4), (2.6, 24.6), (-2, 21), (-4.8, 16.6), (-6, 12.4), (-7, -4)]
    dirt = shade(STONE, 0.8)
    bands = [dirt, dirt, mix(dirt, SHADOW, 0.4), mix(dirt, SHADOW, 0.75), SHADOW, mix(SHADOW, SNOW, 0.5), SNOW, SNOW, SNOW] + [SHADOW, mix(SHADOW, STONE, 0.3), mix(SHADOW, STONE, 0.55), mix(SHADOW, dirt, 0.7), dirt, dirt]
    loop, xs = outer + inner, np.linspace(-13, 13, 8)
    size = [0.66, 0.84, 0.97, 1.03, 1.0, 0.9, 0.8, 0.6]
    rings = []
    for x, k in zip(xs, size):
        rings.append([(x + 0.9 * (y > 14) * (1 - k), 13 + (y - 13) * k if y > 13 else y, z * (0.86 + 0.14 * k) if z > 0 else z) for z, y in loop])
    for j in range(7):
        for i in range(len(loop) - 1):
            q = [rings[j][i], rings[j + 1][i], rings[j + 1][i + 1], rings[j][i + 1]]
            for tri in ((0, 1, 2), (0, 2, 3)):
                face(s, [q[n] for n in tri], tone(bands[i], 0.08), wave_out(loop, i))
    for j, x in ((0, -1), (7, 1)):  # its cut ends
        for i in range(7):
            face(s, [rings[j][i], rings[j][i + 1], rings[j][14 - i if i < 6 else 9], rings[j][15 - i]], shade(bands[i], 0.95), (x, 0, 0))
        face(s, [rings[j][7], rings[j][8], rings[j][9]], SNOW, (x, 0, 0))
    for k in range(13):  # the front of it, all broken slabs
        f = k / 12 * 7
        j = min(int(f), 6)
        p = np.array(rings[j][8]) + (np.array(rings[j + 1][8]) - np.array(rings[j][8])) * (f - j)
        w = (1.7, 1.2, 2.1, 1.4)[k % 4]
        s.rock((p[0], p[1] + 0.5 * (k % 3), p[2] + 0.5 * (k % 2)), (w * 1.3, w, w * 1.2), tone((SNOW, SHADOW)[k % 2], 0.03), 40 + k, 9)
    for x, y, z, w in ((-7, 23, 14.6, 1.5), (1.6, 21.4, 15.2, 1.1), (7.6, 22.4, 14.8, 1.6), (-9, 27, 13, 1.2), (-5.4, 32, 10, 1.7), (-1.4, 30.4, 14, 1.2), (3.4, 32.4, 10, 1.5), (6.4, 27, 14.4, 1.2), (10, 27.6, 10, 1.3), (-3.4, 17.6, 12.4, 0.8), (4.6, 16.6, 12.8, 0.9)):  # spray
        s.rock((x, y, z), (w, w * 1.2, w), tone((SNOW, SHADOW)[int(x) % 2]), int(x + 20), 9)
    snow_cap = [(q * 13, 13, z) for q in (-1, 1) for z in (3.5, 9.2)] + [(q * 12, 14.4, z) for q in (-1, 1) for z in (3.5, 8.2)]
    s.hull(snow_cap, SNOW)
    return s


def wave_out(loop, i):
    """Outwards from the wave's own cross section at edge i, whose corners run over the back and home along the belly."""
    (z0, y0), (z1, y1) = loop[i], loop[i + 1]
    return (0, z1 - z0, -(y1 - y0))


# ---------------------------------------------------------------- shop fittings
def counter():
    """A small boat drawn up across the front, planked over. Waist high to a player."""
    s = Shape()
    for k, (y0, y1, w0, w1, d0, d1) in enumerate(((0.05, 1.1, 5.6, 6.2, 0.7, 1.1), (1.1, 2.2, 6.2, 6.9, 1.15, 1.45), (2.2, 3.2, 6.9, 7.5, 1.5, 1.7))):
        s.hull([(q * w, y, d * e) for q in (-1, 1) for y, w, d in ((y0, w0, d0), (y1, w1, d1)) for e in (-1, 1)] + [(q * (w1 + 0.7), y1, 0) for q in (-1, 1)], tone((ROOFS[2], ROOFS[0], RED)[k], 0.05))
    cut_box(s, (-7.4, 7.4), (3.2, 3.8), (-1.6, 1.8), 0x8A7568, 0.18)
    slab(s, (-7.5, 7.5), (2.9, 3.25), (-1.45, 1.92), METAL)
    for q in (-1, 1):
        tusk(s, [(q * 6.4, 0.2, 0, 0.5), (q * 8, 2.6, 0, 0.6), (q * 8.8, 5, 0, 0.45), (q * 8, 6.8, 0, 0.05)], 5, 5, (0.4,))
    for x in (-4, 0, 4):
        roundshield(s, (x, 1.7, 1.35), 1.0, (RED, PALE, RED)[int(x / 4) + 1])
    return s


def shelf():
    """Stands against a wall: three boards between two tusks. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    slab(s, (-3.6, 3.6), (0.05, 11), (0.05, 0.35), DEEP)
    cut_box(s, (-3.7, 3.7), (0.05, 2.6), (0.1, 2.3), WALLS[2], 0.15)
    for k in (-1, 0, 1):
        cut_box(s, (k * 2.4 - 1.0, k * 2.4 + 1.0), (0.6, 2.2), (2.1, 2.5), tone(WOOD, 0.1), 0.12)
    for y in (2.6, 5.6, 8.6):
        cut_box(s, (-3.9, 3.9), (y, y + 0.35), (0.1, 2.5), 0x8A7568, 0.1)
        slab(s, (-3.7, 3.7), (y + 0.02, y + 0.22), (2.4, 2.64), METAL)
    for q in (-1, 1):
        tusk(s, [(q * 4, 0.05, 1.7, 0.45), (q * 4.3, 5, 1.6, 0.45), (q * 3.9, 10.4, 1.3, 0.35), (q * 1.6, 13, 1.1, 0.05)], 5, 4)
    return s


def rack():
    """Oars on the wall with bone pegs, for blades and mail. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    plate(s, [(-5.4, 3), (5.4, 3), (5.6, 10.6), (-5.6, 10.6)], (0.05, 0.4), DEEP)
    for y in (4.4, 9.1):
        slab(s, (-5.7, 5.7), (y, y + 0.55), (0.38, 0.95), WOOD)
        for x in (-4, 0, 4):
            for d in (-0.5, 0.5):
                s.hull([(x + d + e, y + 0.3 + h, z) for e, h, z in ((-0.14, -0.14, 0.9), (0.14, -0.14, 0.9), (0, 0.18, 0.9), (0, 0.45, 1.9))], BONE)
    for q in (-1, 1):
        tusk(s, [(q * 5.5, 0.1, 0.8, 0.5), (q * 6.1, 5, 0.9, 0.5), (q * 5.2, 10.6, 0.8, 0.4), (q * 2.2, 13.2, 0.8, 0.05)], 6, 4)
    cut_box(s, (-5.4, 5.4), (0.05, 2.7), (0.05, 1.8), WALLS[2], 0.15)
    return slab(s, (-5.6, 5.6), (2.7, 3.05), (0.05, 2.1), 0x8A7568)


def pedestal():
    """One bone of a whale's back with a block of old ice on it."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.6, 0.05), (1.9, 0.5), (1.1, 1.1), (1.1, 1.6), (1.7, 2.1), (1.5, 2.4)], lambda i, k: shade(BONE, 0.85 + 0.07 * i + 0.05 * (k % 2)), 6)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        s.hull([(math.sin(a) * r + math.cos(a) * e, y, math.cos(a) * r - math.sin(a) * e) for r, y in ((1, 0.7), (1, 1.9), (2.6, 1.1), (2.4, 1.7)) for e in (-0.3, 0.3)], shade(BONE, 0.9))
    cut_box(s, (-1.6, 1.6), (2.4, 3.4), (-1.6, 1.6), ICE, 0.25)
    return slab(s, (-1.7, 1.7), (2.55, 2.8), (-1.7, 1.7), METAL)


def sign(draw):
    """A drum skin in a ring of metal between two horns, carrying one raised figure. Two irons reach back to the front of the house."""
    s = Shape()
    s.hull([(x * k, y * k, z) for x, y in disc(2.9, sides=12) for k, z in ((1, 0), (1, 0.4), (0.92, 0.6))], DEEP)
    for k in range(12):
        a, b = disc(2.9, sides=12)[k], disc(2.9, sides=12)[(k + 1) % 12]
        s.hull([(x * q, y * q, z) for x, y in (a, b) for q in (0.96, 1.13) for z in (0.05, 0.85)], IRON if k % 2 else shade(IRON, 0.86))
    one = Shape()
    draw(one, 0.95)
    s.add(recolour(one), scale=0.68)
    for q in (-1, 1):
        tusk(s, [(q * 0.4, -3.6, 0.4, 0.45), (q * 3.4, -2.8, 0.4, 0.5), (q * 4.3, 0.8, 0.4, 0.4), (q * 3.5, 4.2, 0.4, 0.05)], 6, 5, (0.17,))
        s.beam((q * 2.2, 1.6, 0.1), (q * 2.2, 1.6, -2.4), 0.36, DEEP)
    return s


def draw_inn(s, z):
    """A mug with its head on."""
    plate(s, [(-2.4, -3), (1.4, -3), (1.7, 1.4), (-2.7, 1.4)], (z, z + 0.5), METAL)
    for x in (-1.9, -0.5, 0.9):
        plate(s, [(x - 0.28, -2.7), (x + 0.28, -2.7), (x + 0.28, 1), (x - 0.28, 1)], (z + 0.45, z + 0.72), WOOD)
    for x, y, r in ((-2.1, 1.9, 1.1), (-0.5, 2.3, 1.35), (1.1, 1.8, 1.1)):
        plate(s, disc(r, (x, y), 7), (z + 0.1, z + 0.85), SNOW)
    for a, b in (((1.4, 0.6), (3.2, 0.3)), ((3.2, 0.4), (3, -1.8)), ((3.1, -1.7), (1.3, -2.2))):
        s.beam((*a, z + 0.25), (*b, z + 0.25), 0.7, METAL, 4)


def good_blade():
    """The player's own sword, a head larger: goods for a king."""
    one = Shape()
    ft.sword(one, grip=RED, metal=METAL)
    return Shape().add(one, scale=1.35)


def good_flask():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.5, 0), (0.85, 0.7), (0.28, 1.35), (0.28, 1.8)], lambda i, k: (RED, shade(RED, 1.25), ICE)[i] if k % 2 else (shade(RED, 0.9), shade(RED, 1.1), ICE)[i], 6)
    return s.box((0, 1.95, 0), (0.45, 0.35, 0.45), WOOD)


def good_trinket():
    """A ring on a cushion, with its stone up."""
    s = Shape().box((0, 0.2, 0), (1.6, 0.4, 1.2), ROOFS[1], top=0.8)
    s.add(hoop(0.62, 0.24, 0, METAL, False, 7), (0, 1.0, 0))
    return s.hull([(x, y, z) for x, y, z in ((-0.4, 1.9, 0), (0.4, 1.9, 0), (0, 1.9, 0.4), (0, 1.9, -0.4), (0, 2.4, 0), (0, 1.4, 0))], ICE)


def good_scroll():
    s = Shape().cylinder((-1.1, 0.42, 0), 0.4, 2.2, 0xE4D3A8, 6, roll=-90)
    return s.cylinder((-0.2, 0.42, 0), 0.47, 0.4, RED, 6, roll=-90)


def good_cuirass():
    """A coat of plates on its stand: collar, ribs of iron, shoulder pieces, a belt."""
    s = Shape()
    rows = ((0.5, 1.15, 0.75), (1.5, 1.0, 0.66), (2.6, 1.3, 0.85), (3.6, 1.45, 0.85), (4.3, 1.0, 0.6))
    for k, ((y0, w0, d0), (y1, w1, d1)) in enumerate(zip(rows, rows[1:])):
        s.hull([(x * w + 0.0, y, z * d) for y, w, d in ((y0, w0 * 1.06, d0 * 1.1), (y1 - 0.06, w1, d1)) for x, z in ((-1, 0.35), (-0.45, 1), (0.45, 1), (1, 0.35), (1, -0.6), (-1, -0.6))], tone((IRON, METAL, ft.STEEL, ft.STEEL)[k], 0.06))
    s.box((0, 1.5, 0), (2.3, 0.4, 1.6), WOOD)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y, z in ((1.0, 4.4, -0.7), (1.0, 4.4, 0.7), (2.1, 3.7, -0.6), (2.1, 3.7, 0.6), (1.9, 2.9, -0.5), (1.9, 2.9, 0.5), (1.4, 4.6, 0))], tone(IRON, 0.06))
    s.beam((0, 0, 0), (0, 5.4, 0), 0.3, WOOD)
    return s.box((0, 0.12, 0), (1.7, 0.24, 1.7), WOOD)


def good_fish():
    """A fish on its tail end, stiff with frost. y = 0 is what it lies on."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-1.2, 0.45, 0), (-0.6, 0.02, 0.2), (-0.6, 0.02, -0.2), (0.2, 0, 0.25), (0.2, 0, -0.25), (0.2, 1, 0), (-0.5, 0.95, 0), (1, 0.45, 0))], 0x6E9DB8)
    s.hull([(x, y, z) for x, y in ((0.8, 0.45), (1.6, 1.1), (1.5, 0), (1.3, 0.5)) for z in (-0.08, 0.08)], RED)
    return s.hull([(x, y, z) for x, y in ((-0.4, 0.9), (0.3, 0.9), (0.3, 1.4)) for z in (-0.06, 0.06)], RED)


# ---------------------------------------------------------------- fire, lamps and furniture
def hearth():
    """The one warm thing: an open fire in a ring of stone under four tusks and a pot."""
    s = Shape()
    lathe(s, (0, 0, 0), [(3.2, 0.05), (3.3, 0.5), (2.8, 1.2), (2.2, 1.25), (2.0, 0.7)], lambda i, k: (FOOT, tone(STONE, 0.1), tone(STONE, 0.1), FOOT)[i], 9)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        tusk(s, [(math.sin(a) * r, y, math.cos(a) * r, q) for r, y, q in ((3.1, 0.1, 0.45), (3.4, 3.4, 0.45), (2.2, 6.8, 0.35), (0.4, 8.6, 0.2), (-0.8, 9.6, 0.04))], 4, 3)
    lathe(s, (0, 0, 0), [(0.5, 3.6), (1.2, 4.2), (1.3, 5.1), (1.05, 5.4)], FOOT, 6)
    for q in (-1, 1):
        s.beam((q * 1.1, 5.3, 0), (0, 8.3, 0), 0.16, METAL, 3)
        s.beam((q * 1.5, 1.0, -0.8), (-q * 0.9, 1.5, 0.9), 0.6, WOOD, 5)
    return s


def fire():
    s = Shape()
    for x, z, h in ((-0.9, 0.1, 1.9), (0, -0.4, 2.8), (0.8, 0.2, 2.2), (0.1, 0.8, 1.7)):
        s.hull([(x + a * 0.55, 1 + b * h, z + c * 0.55) for a, b, c in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.4, 1, 0))], WARM)
    return s


def lamp():
    """A lantern that hangs in the air; its origin is its middle."""
    return lathe(Shape(), (0, 0, 0), [(0.05, -1.5), (0.8, -0.3), (0.8, 0.4), (0.05, 1.3)], lambda i, k: shade(WARM, (1, 0.85)[k % 2]), 6)


def table():
    """A long board on two bones, a bench on each side, and a meal."""
    s = Shape()
    cut_box(s, (-4.6, 4.6), (2.9, 3.4), (-1.5, 1.5), 0x8A7568, 0.15)
    for x in (-3.2, 3.2):
        s.hull([(x + a, y, z) for a, y, z in ((-0.4, 0.05, -1.2), (0.4, 0.05, -1.2), (-0.4, 0.05, 1.2), (0.4, 0.05, 1.2), (-0.3, 2.9, -0.8), (0.3, 2.9, -0.8), (-0.3, 2.9, 0.8), (0.3, 2.9, 0.8))], BONE)
    for q in (-1, 1):
        cut_box(s, (-4.2, 4.2), (1.5, 1.95), (q * 2.9 - 0.65, q * 2.9 + 0.65), WOOD, 0.12)
        for x in (-3.4, 3.4):
            slab(s, (x - 0.3, x + 0.3), (0.05, 1.5), (q * 2.9 - 0.5, q * 2.9 + 0.5), shade(WOOD, 0.8))
        slab(s, (-2.6 + q, -1 + q), (1.93, 2.1), (q * 2.9 - 0.7, q * 2.9 + 0.7), RED)
    for x, z in ((-3, 0.6), (2.6, -0.6)):
        lathe(s, (x, 3.4, z), [(0.3, 0), (0.42, 0.7), (0.3, 0.75)], METAL, 6)
    lathe(s, (-1, 3.4, 0), [(0.8, 0), (1.1, 0.3), (0.4, 0.35)], PALE, 8)
    return s.rock((-1, 4, 0), (1.3, 0.8, 0.9), 0xA8643C, 3, 9)


def quarters():
    """Two bunks one over the other, a chest and a shield, along a wall. z = 0 is the wall."""
    s = Shape()
    for x in (-4.4, 4.4):
        for z in (0.5, 4):
            s.hull([(x + a, y, z + b) for y, q in ((0.05, 0.5), (9.4, 0.3)) for a in (-q, q) for b in (-q, q)], BONE)
    for y, c in ((1.2, RED), (5.6, ROOFS[2])):
        cut_box(s, (-4.4, 4.4), (y, y + 0.7), (0.3, 4.2), WOOD, 0.12)
        cut_box(s, (-4.0, 4.0), (y + 0.65, y + 1.3), (0.5, 4.0), PALE, 0.25)
        cut_box(s, (-1.8, 4.1), (y + 1.0, y + 1.65), (0.4, 4.15), c, 0.25)
        cut_box(s, (-3.9, -2.3), (y + 1.2, y + 1.9), (0.9, 3.6), SNOW, 0.25)
    for y in (2.6, 3.8, 5.0):
        s.beam((4.4, y, 0.6), (4.4, y, 3.9), 0.3, WOOD, 4)
    cut_box(s, (6, 9.4), (0.05, 2.2), (0.3, 2.6), shade(WOOD, 1.15), 0.2)
    for x in (6.6, 8.8):
        slab(s, (x - 0.25, x + 0.25), (0.05, 2.35), (0.2, 2.75), METAL)
    return roundshield(s, (7.7, 6.2, 0.2), 1.9, RED)


# ---------------------------------------------------------------- crafts
def figure(s, draw):
    """The trade's sign: a figure of bone on dark board, out before the eave."""
    one = Shape()
    plate(one, [(-3.4, -2.2), (3.4, -2.2), (3.8, 1.8), (-3.8, 1.8), (0, 3.6), (0, -3)], (-0.4, 0), DEEP)
    draw(one)
    for q in (-1, 1):
        tusk(one, [(q * 0.6, -3.3, 0, 0.4), (q * 3.8, -2.6, 0, 0.45), (q * 4.4, 1, 0, 0.35), (q * 3.4, 4.2, 0, 0.05)], 5, 4)
        one.beam((q * 2, 0.6, -0.3), (q * 2, 0.6, -3), 0.35, DEEP)
    return s.add(one, (0, 16.2, 3.4))


def bar(o, a, b, w, z=(0, 0.45), color=BONE):
    """A flat stroke of a figure."""
    d = np.array((a[1] - b[1], b[0] - a[0])) / math.hypot(b[0] - a[0], b[1] - a[1]) * w / 2
    return plate(o, [(p[0] + q * d[0], p[1] + q * d[1]) for p in (a, b) for q in (-1, 1)], z, color)


CRAFT = 38 / WIDE  # what the shell of a craft is scaled by; its tools are drawn in studs, at a player's size, and shrunk to match
OLDWOOD = 0x7A5F4C


def in_studs(s, one):
    return s.add(one, scale=1 / CRAFT)


def lean(one, tool, x, z, yaw, tilt=14, **how):
    """A long tool stood against the wall behind it."""
    a = Shape()
    tool(a, **how)
    return ft.put(one, a, (x, 0.05, z), yaw, -tilt)


def smith():
    s = Shape()
    x, z = -6.4, -14  # the forge: a skull of stone with fire in its mouth
    lathe(s, (x, 0, z), [(3.9, 0.05), (4.1, 0.9), (3.6, 1.1), (3.4, 1.2)], lambda i, k: tone(STONE, 0.1), 9)
    s.hull([(x + a, y, z + b) for a, b, y in ((-3.6, -3.4, 5), (3.6, -3.4, 5), (-3.6, 2.6, 5.6), (3.6, 2.6, 5.6), (-1.6, -3, 11.4), (1.6, -3, 11.4), (-1.6, 0, 11.4), (1.6, 0, 11.4))], shade(STONE, 0.8))
    slab(s, (x - 3.6, x + 3.6), (1, 5.2), (z - 3.6, z - 2.6), FOOT)
    for q in (-1, 1):
        tusk(s, [(x + q * 3.6, 0.2, z + 2.8, 0.7), (x + q * 4.6, 4, z + 3, 0.7), (x + q * 3.2, 7.4, z + 3, 0.5), (x + q * 0.6, 8.6, z + 3, 0.05)], 6, 5)
        s.hull([(x + q * a, y, z + b) for a, y in ((3, 1), (3.8, 1), (3, 5.2), (3.8, 5.2)) for b in (-3, 2.4)], tone(STONE, 0.08))
    one = Shape()  # in studs
    ft.anvil_on_stump(one, (2.6, 0.02, -11.5), 8)
    ft.hammer(one, (2.3, 2.42, -11.5), 25)
    ft.tongs(one, (4.4, 0.06, -9.6), 60)
    ft.bellows(one, (-0.6, 0.02, -20.6), -90, color=0x5E3A2C)
    cask(one, (5.6, 0.02, -12.6), 1.15, 2.3)
    one.cylinder((5.6, 2.2, -12.6), 0.95, 0.14, ICE, 8)
    ft.workbench(one, (10.6, 0.02, -23.6), 7.4, color=OLDWOOD, vise=True, drawers=False)
    ft.tool_board(one, (10.6, 0.4, -25.2), 7, back=DEEP)
    ft.ingots(one, (-13.6, 0.02, -9), 30, IRON)
    for x, z, w in ((-13.8, -23.6, 1.7), (-12.4, -22.6, 1.2), (-14.6, -21.8, 1.3), (-13, -24.4, 1.5)):
        one.rock((x, 0.5, z), (w * 1.6, w, w * 1.5), ft.COAL, int(w * 10), 9)
    lean(one, ft.axe, 15.6, -17.5, -90)
    lean(one, ft.axe, 15.6, -16, -90)
    ft.sword(one, (15.4, 0.05, -14.2), 90, 0, 14)
    in_studs(s, one)

    def hammer(o):
        bar(o, (0, -2.2), (0, 0.8), 0.7)
        bar(o, (-1.9, 1.3), (1.9, 1.3), 1.5, (0, 0.6), METAL)
    return figure(s, hammer)


def carpenter():
    """A boat on the stocks, half planked."""
    s = Shape()
    tube(s, [(-9.4, 5.2, -9, 0.3), (-8.4, 2.2, -9, 0.5), (0, 1.3, -9, 0.5), (8, 2.2, -9, 0.5), (9.4, 6, -9, 0.4), (8.6, 7.6, -9, 0.1)], 9, WOOD, 4)
    for x, w in ((-6.4, 1.9), (-3.4, 2.8), (0, 3.2), (3.4, 2.9), (6.4, 2)):
        tusk(s, [(x, 4.9, -9 - w - 0.3, 0.2), (x, 3, -9 - w, 0.32), (x, 1.7, -9 - w * 0.5, 0.35), (x, 1.4, -9, 0.35), (x, 1.7, -9 + w * 0.5, 0.35), (x, 3, -9 + w, 0.32), (x, 4.9, -9 + w + 0.3, 0.2)], 6, 4, ())
    for q, rows in ((-1, 3), (1, 1)):
        for k in range(rows):
            for x0, x1, a, b in ((-8.6, -6.4, 0.3, 1.9), (-6.4, 0, 1.9, 3.2), (0, 6.4, 3.2, 2), (6.4, 8.7, 2, 0.3)):
                f = 0.62 + 0.2 * k
                s.hull([(x, 1.7 + y + 1.05 * k, -9 + q * (w * f + 0.3 + e)) for x, w in ((x0, a), (x1, b)) for y in (0, 1.2) for e in (0, 0.22)], tone((WOOD, 0x8A7568)[k % 2], 0.08))
    for x in (-4.8, 4.8):
        s.hull([(x + a, y, -9 + z) for a in (-0.5, 0.5) for y, z in ((0.05, -2.6), (0.05, 2.6), (1.0, -0.8), (1.0, 0.8))], FOOT)
    for k in range(7):  # boards against the wall
        x = -11.4 + k * 1.1
        s.hull([(x + a, y, z) for a in (0, 0.9) for y, z in ((0.05, -17.4), (0.05, -17.8), (9.5 + k % 3, -19), (9.5 + k % 3, -19.4))], tone((WOOD, 0x8A7568)[k % 2], 0.1))
    one = Shape()  # in studs
    ft.workbench(one, (8.4, 0.02, -23.6), 8, color=OLDWOOD, vise=True, drawers=False)
    ft.tool_board(one, (8.4, 0.4, -25.2), 7, back=DEEP)
    ft.hammer(one, (6.4, 2.55, -23.5), 20)
    for x in (-13, -10.4):  # a trestle with a plank half sawn through
        for q in (-1, 1):
            for e in (-1, 1):
                one.beam((x + e * 0.7, 0.05, -6 + q * 1.1), (x, 2.3, -6 + q * 0.8), 0.24, OLDWOOD)
        one.beam((x, 2.35, -7.2), (x, 2.35, -4.8), 0.36, OLDWOOD)
    one.box((-11.4, 2.66, -6), (6.4, 0.26, 1.2), 0x9A7C5C)
    one.hull([(-10 + a, y, -6.2 + z) for a, y in ((-0.03, 2.5), (0.03, 2.5), (-0.03, 3.1), (0.03, 3.1)) for z in (-1.6, 2.2)], ft.STEEL)
    one.beam((-10, 2.9, -4.0), (-10, 3.6, -3.4), 0.34, WOOD)
    for k in range(14):  # shavings, on the floor
        one.box((-11 + math.sin(k * 2.3) * 2.6, 0.12, -6 + math.cos(k * 1.7) * 2.2), (0.5, 0.1, 0.24), 0xB09060, yaw=k * 40)
    in_studs(s, one)

    def axe(o):
        bar(o, (-1.6, -2), (0.9, 1.6), 0.6)
        plate(o, [(0.2, 1.8), (1.2, 0.6), (2.9, 1.0), (2.2, 3), (1.6, 2.9)], (0, 0.6), METAL)
    return figure(s, axe)


def mason():
    """Blocks of old ice and stone, one of them up in the tongs."""
    s = Shape()
    for q in (-1, 1):  # a crane of two tusks
        tusk(s, [(q * 6.4, 0.05, -11, 1.0), (q * 7.4, 5, -10.8, 1.0), (q * 5.4, 10.4, -10.4, 0.8), (q * 0.6, 13, -10 + 0.4 * q, 0.6), (-q * 2.4, 14.4, -9.6, 0.1)], 8, 6, (0.25, 0.7))
        cut_box(s, (q * 6.4 - 1.5, q * 6.4 + 1.5), (0.05, 1.2), (-12.6, -9.4), FOOT)
        tusk(s, [(q * 0.2, 9.9, -10, 0.25), (q * 2.6, 8.4, -10, 0.35), (q * 2.7, 6.4, -10, 0.3), (q * 1.8, 5.4, -10, 0.05)], 5, 4, ())
    s.beam((0, 9.6, -10), (0, 12.8, -10), 0.4, METAL, 5)
    cut_box(s, (-2, 2), (4, 7.4), (-11.8, -8.2), ICE, 0.35)
    cut_box(s, (-2.4, 2.4), (0.05, 1.6), (-12.4, -7.6), tone(STONE), 0.3)
    r = np.random.default_rng(6)
    for k in range(6):
        s.rock((r.uniform(-3, 3), 2.4 + r.uniform(0, 1.2), -10 + r.uniform(-2.4, 2.4)), (0.6, 0.6, 0.6), ICE, k, 7)
    for x, y, z, w, h, c in ((-9.6, 0.05, -17, 3.6, 3.2, STONE), (-6, 0.05, -17.2, 3.2, 3, ICE), (-8, 3.3, -17.2, 3.2, 2.8, 0x74AECB), (9.4, 0.05, -17, 3.6, 3, WALLS[1]), (9.6, 0.05, -12.6, 2.8, 2.2, STONE), (-10, 0.05, -12, 2.4, 2, WALLS[3])):
        cut_box(s, (x - w / 2, x + w / 2), (y, y + h), (z - w / 2, z + w / 2), tone(c, 0.06), 0.28)
    one = Shape()  # in studs: a figure for the wall, half freed from its stone
    ft.block(one, (4.6, 0.02, -20.6), (3.4, 1.0, 3.0), STONE, 0.12)
    one.hull([(4.6 + x, y, -20.6 + z) for x, y, z in ((-1.4, 1.02, -1.2), (1.4, 1.02, -1.2), (-1.4, 1.02, 1.2), (1.4, 1.02, 1.2), (-1.3, 4.4, -1.2), (1.3, 4.4, -1.2), (-1.2, 4.1, 1.0), (1.2, 4.1, 1.0))], tone(PALE, 0.04))
    one.hull([(4.6 + x, y, -20.6 + z) for x, y, z in ((-1.5, 4.1, -1.1), (1.5, 4.1, -1.1), (-1.1, 6.0, -1.0), (1.1, 6.0, -1.0), (-1.2, 4.4, 0.7), (1.2, 4.4, 0.7), (-0.8, 5.8, 0.5), (0.8, 5.8, 0.5))], tone(PALE, 0.04))
    one.hull([(4.6 + x, y, -20.6 + z) for x, y, z in ((-0.55, 5.9, -0.7), (0.55, 5.9, -0.7), (-0.6, 7.3, -0.7), (0.6, 7.3, -0.7), (-0.5, 6.1, 0.55), (0.5, 6.1, 0.55), (0, 7.5, 0.2))], tone(PALE, 0.04))
    ft.hammer(one, (4.2, 1.06, -19.4), 40, kind=2)
    ft.workbench(one, (10.8, 0.02, -23.6), 6, color=OLDWOOD, vise=False, drawers=False)
    ft.tool_board(one, (10.8, 0.4, -25.2), 6, back=DEEP)
    for x, z, a_ in ((-13.4, -10, 20), (-11.6, -8.4, 70)):
        ft.block(one, (x, 0.02, z), (2.2, 1.3, 1.5), tone(WALLS[1]), 0.12, a_)
    for k in range(18):
        one.rock((4.6 + math.sin(k * 2.4) * (2 + k * 0.1), 0.15, -20 + math.cos(k * 2.4) * (1.9 + k * 0.1)), (0.5, 0.34, 0.4), PALE, k, 7)
    in_studs(s, one)

    def pick(o):
        bar(o, (0, -2.3), (0, 1.6), 0.6)
        for q in (-1, 1):
            plate(o, [(0, 2.2), (0, 1.2), (q * 1.6, 1.4), (q * 2.8, 0.1)], (0, 0.6), METAL)
    return figure(s, pick)


def tanner():
    s = Shape()
    hide = [(-1.7, 2.6), (1.7, 2.6), (2.5, 1.2), (-2.5, 1.2), (2, -1.2), (-2, -1.2), (1.1, -2.8), (-1.1, -2.8)]
    for x, z, y, c, yaw in ((-6.4, -10, 5.6, HIDE, 20), (0, -13.4, 6.2, 0xA8573C, 0), (6.4, -10, 5.6, 0x9FA6B8, -20)):
        one = Shape()  # a skin laced between two tusks
        for q in (-1, 1):
            tusk(one, [(q * 2.4, -y + 0.05, 0, 0.5), (q * 3.4, -1, 0, 0.5), (q * 2.6, 3, 0, 0.4), (q * 0.2, 4.6, 0.2 * q, 0.1)], 6, 5)
        one.beam((-2.9, -y + 1.2, 0), (2.9, -y + 1.2, 0), 0.4, WOOD, 5)
        plate(one, hide, (-0.12, 0.14), c)
        plate(one, [(a * 0.62, b * 0.62) for a, b in hide], (0.1, 0.26), shade(c, 1.2))
        for a, b in hide:
            one.beam((a, b, 0), (3.1 * np.sign(a) * (0.8 if abs(b) > 2 else 1), b * 1.12, 0), 0.12, METAL, 3)
        s.add(one, (x, y, z), yaw)
    for x, c in ((-10, 0x7A3A3A), (-6, 0x8C6B42), (10, ROOFS[2])):
        lathe(s, (x, 0, -17), [(1.7, 0.05), (2, 0.5), (1.9, 2.8), (2.1, 2.9), (2.1, 3.3)], lambda i, k: (WOOD, tone(WOOD, 0.1), METAL, METAL)[i], 9)
        s.cylinder((x, 3.2, -17), 1.65, 0.2, c, 9)
    s.beam((1, 11.2, -18.7), (8, 11.2, -18.7), 0.45, BONE, 5)
    for k in range(4):
        s.hull([(1.4 + k * 1.6 + a, y, z) for a in (0, 1.3) for y, z in ((11.1, -18.9), (11.1, -18.5), (5.2 + k % 2 * 1.4, -18.4), (5.2 + k % 2 * 1.4, -18))], tone((HIDE, 0xC8CDD8, 0x5F4A40, 0xA8573C)[k], 0.08))

    one = Shape()  # in studs: the fleshing beam, a hide thrown over it, the two-handled knife
    one.beam((9.6, 0.1, -8.2), (13, 3.2, -10.2), 1.5, OLDWOOD, 8)
    one.beam((12.4, 0.05, -9.2), (12.6, 2.8, -10), 0.4, WOOD)
    one.hull([(11.3 + a + e, y, -9.2 + z + e * 0.6) for a, y, z in ((0, 2.75, 0), (-0.3, 1.0, 1.25), (0.5, 1.0, -1.35)) for e in (-0.9, 0.9)], HIDE)
    one.beam((10.4, 2.75, -9.9), (11.9, 2.9, -8.2), 0.12, ft.STEEL, 4)
    ft.table(one, (13.4, 0.02, -17.6), 4.4, 2.4, 90, OLDWOOD)
    ft.bucket(one, (13.6, 0.02, -13), inside=0x6A4630)
    in_studs(s, one)

    def skin(o):
        plate(o, [(a * 0.85, b * 0.85 - 0.1) for a, b in hide], (0, 0.45), HIDE)
        for q in (-1, 1):
            bar(o, (q * 1.2, 1.4), (q * 2.8, 2.4), 0.7, (0, 0.4), HIDE)
            bar(o, (q * 1.2, -1.4), (q * 2.6, -2.2), 0.7, (0, 0.4), HIDE)
        bar(o, (0, 1.6), (0, -1.8), 0.4, (0.4, 0.65))
    return figure(s, skin)


def jar(s, at, r, c):
    return lathe(s, at, [(0.5 * r, 0), (r, 0.9 * r), (0.9 * r, 1.5 * r), (0.45 * r, 2.1 * r), (0.6 * r, 2.4 * r)], lambda i, k: (c, shade(c, 1.12), shade(c, 0.9), METAL)[i], 7)


def potter():
    s = Shape()
    x, z = -6.2, -13.4  # the kiln, a beehive with a lit mouth
    lathe(s, (x, 0, z), [(4.6, 0.05), (4.8, 0.9), (4.5, 1.1), (4.7, 4.4), (3.9, 7.4), (2.2, 9.4), (1.2, 10.2), (1.1, 12.2)], lambda i, k: tone((FOOT, METAL, WALLS[3], WALLS[3], 0x7A3A3A, 0x7A3A3A, FOOT)[i], 0.07), 10)
    one = Shape()
    plate(one, [(-2.2, 1), (2.2, 1), (2.2, 3.6), (-2.2, 3.6), (0, 5.8)], (4.1, 5.1), FOOT)
    for q in (-1, 1):
        tusk(one, [(q * 2.6, 0.2, 5, 0.5), (q * 3.2, 3, 5.1, 0.5), (q * 1.8, 5.8, 5.2, 0.4), (-q * 0.6, 7.4, 5.2, 0.05)], 5, 5)
    s.add(one, (x, 0, z), 20)
    lathe(s, (4, 0, -8), [(1.9, 0.05), (1.9, 0.5), (0.7, 0.8), (0.7, 2.2), (2, 2.5), (2, 2.9)], lambda i, k: (FOOT, METAL, BONE, BONE, WOOD)[i], 9)
    jar(s, (4, 2.95, -8), 1.4, 0x9A6A5A)
    for y in (0.3, 4, 7.6):
        cut_box(s, (2.4, 11.4), (y, y + 0.4), (-19, -16.4), WOOD, 0.1)
        for k in range(4):
            jar(s, (3.5 + k * 2.2, y + 0.42, -17.7), rng.uniform(0.5, 0.85), (0x9A6A5A, ROOFS[2], PALE, WALLS[0], RED)[(k + round(y)) % 5])
    for x in (2.2, 11.6):
        slab(s, (x - 0.3, x + 0.3), (0.05, 11), (-19, -16.6), BONE)

    one = Shape()  # in studs
    ft.stool(one, (5.2, 0.02, -8), 0, OLDWOOD)
    ft.table(one, (13.4, 0.02, -11), 5.4, 2.2, 90, OLDWOOD)
    for k, (z, h, c) in enumerate(((-12.6, 1.2, 0x9A6A5A), (-11.2, 0.9, PALE), (-9.4, 1.4, ROOFS[2]))):
        ft.jar(one, (13.4, 2.22, z), 0.42 + 0.05 * k, h, c, False)
    ft.bucket(one, (3.2, 0.02, -7), inside=0x8A6A5A)
    in_studs(s, one)

    def pot_(o):
        plate(o, [(-1, -2.2), (1, -2.2), (2.1, -0.4), (-2.1, -0.4), (1.6, 0.8), (-1.6, 0.8), (0.8, 1.4), (-0.8, 1.4)], (0, 0.5), EMBER)
        plate(o, [(-0.8, 1.3), (0.8, 1.3), (1.3, 2.3), (-1.3, 2.3)], (0, 0.55), BONE)
        plate(o, [(-2, -0.4), (2, -0.4), (1.8, 0.2), (-1.8, 0.2)], (0.4, 0.65), BONE)
    return figure(s, pot_)


def weaver():
    s = Shape()
    for q in (-1, 1):  # the loom hangs between two tusks
        tusk(s, [(q * 5.8, 0.05, -9.5, 0.9), (q * 6.6, 5, -9.5, 0.85), (q * 5.8, 10.4, -9.5, 0.7), (q * 3.4, 13.4, -9.2, 0.1)], 7, 6, (0.2, 0.7))
        cut_box(s, (q * 5.8 - 1.3, q * 5.8 + 1.3), (0.05, 0.9), (-11.4, -7.6), FOOT)
    for y, c in ((10.6, WOOD), (6.6, BONE)):
        s.beam((-6, y, -9.4), (6, y, -9.4), 0.7, c, 7)
    for k in range(9):
        y = 2.2 + k * 0.5
        slab(s, (-4.7, 4.7), (y, y + 0.48), (-9.5, -9.2 + 0.06 * (k % 2)), (RED, PALE, RED, ROOFS[2], PALE, ROOFS[2])[k % 6])
    s.hull([(x, y, z) for x in (-4.7, 4.7) for y, z in ((2.2, -8.9), (2.2, -9.3), (0.1, -6), (0.4, -5.8))], RED)
    for k in range(10):
        s.beam((-4.4 + k * 0.98, 6.9, -9.4), (-4.4 + k * 0.98, 10.4, -9.4), 0.14, PALE, 3)
    for i in range(3):
        slab(s, (-11.4, -2.4), (2.2 + i * 3.1, 2.55 + i * 3.1), (-19.1, -16.6), WOOD)
        for k in range(4):
            s.cylinder((-10.4 + k * 2.2, 3.45 + i * 3.1, -19), 0.85, 2.3, tone((RED, ROOFS[2], PALE, ROOFS[1], METAL)[(k + i * 2) % 5], 0.05), 7, pitch=90)
    for x in (-11.7, -2.1):
        slab(s, (x - 0.3, x + 0.3), (0.05, 11), (-19.1, -16.4), BONE)
    for k, c in enumerate((RED, ROOFS[2], PALE)):
        lathe(s, (4 + k * 2.9, 0, -17), [(1.1, 0.05), (1.1, 0.5), (0.7, 0.6), (1.0, 1.8), (0.7, 3), (1.1, 3.1), (1.1, 3.5)], lambda i, j, c=c: (WOOD, WOOD, c, c, WOOD, WOOD)[i], 7)

    one = Shape()  # in studs
    ft.stool(one, (0, 0.02, -6.4), 0, OLDWOOD)
    ft.basket(one, (4.4, 0.02, -6.2), 0.9, 0.9, inside=RED)
    ft.table(one, (13.6, 0.02, -13), 6, 2.4, 90, OLDWOOD)
    for k, c in enumerate((RED, ROOFS[2], PALE, ROOFS[1])):  # folded cloth
        ft.block(one, (13.6, 2.22, -15.2 + k * 1.45), (1.7, 0.5 + 0.18 * (k % 2), 1.2), c, 0.1, 3 * k)
    in_studs(s, one)

    def spool(o):
        for y in (-2.1, 1.6):
            plate(o, [(-1.7, y), (1.7, y), (1.7, y + 0.7), (-1.7, y + 0.7)], (0, 0.6), METAL)
        for k in range(3):
            plate(o, [(-1.2, -1.3 + k), (1.2, -1 + k), (1.2, -0.2 + k), (-1.2, -0.5 + k)], (0, 0.45), RED if k % 2 == 0 else BONE)
    return figure(s, spool)


# ---------------------------------------------------------------- stores
def crate(s, at, w, c, yaw=0):
    one, h = Shape(), w / 2
    cut_box(one, (-h, h), (0, w), (-h, h), c, 0.12)
    for y in (0.15, w - 0.6):
        slab(one, (-h - 0.1, h + 0.1), (y, y + 0.45), (-h - 0.1, h + 0.1), shade(c, 0.78))
    return s.add(one, at, yaw)


def cask(s, at, r, h):
    return lathe(s, at, [(0.8 * r, 0), (0.97 * r, 0.24 * h), (r, 0.34 * h), (r, 0.66 * h), (0.97 * r, 0.76 * h), (0.8 * r, h)], lambda i, k: METAL if i in (1, 3) else tone(WOOD, 0.08), 8)


def sack(s, at, r=1.2, c=0xB9A37E):
    return lathe(s, at, [(0.8 * r, 0), (1.1 * r, 0.5 * r), (0.95 * r, 1.4 * r), (0.35 * r, 1.9 * r), (0.55 * r, 2.3 * r)], lambda i, k: (c, c, shade(c, 0.92), RED)[i], 7)


def goods_in():
    """A laden sledge on tusk runners, stacks behind it and frozen fish on a line."""
    s = Shape()
    for q in (-1, 1):
        tusk(s, [(q * 2.4, 0.4, -13.4, 0.35), (q * 2.4, 0.4, -9, 0.4), (q * 2.4, 0.5, -5, 0.4), (q * 2.4, 1.8, -3, 0.35), (q * 2.2, 3.8, -3.4, 0.05)], 7, 5, (0.3, 0.6))
        for z in (-12, -6.4):
            slab(s, (q * 2.4 - 0.25, q * 2.4 + 0.25), (0.6, 1.8), (z - 0.3, z + 0.3), WOOD)
    slab(s, (-3, 3), (1.7, 2.1), (-13.2, -5), WOOD)
    crate(s, (-1.2, 2.12, -11.4), 2.7, 0x6E6A78, 4)
    crate(s, (1.4, 2.12, -8.8), 2.4, WOOD, -10)
    sack(s, (-1.3, 2.12, -7), 1.1)
    for x, y, z, w, c, a in ((-9.6, 0.05, -16.8, 3.8, WOOD, 3), (-5.4, 0.05, -17.2, 3.4, ROOFS[0], -6), (-8, 3.95, -17, 3.0, 0x8A7568, 14), (-10.4, 0.05, -12.4, 2.6, ROOFS[2], 18), (9.4, 0.05, -17, 3.8, 0x6E6A78, -5), (9.2, 3.95, -17, 2.8, WOOD, 11)):
        crate(s, (x, y, z), w, c, a)
    for x, z in ((5.6, -17.4), (10.2, -12.6), (7.4, -13.2)):
        cask(s, (x, 0.05, z), 1.4, 3.6)
    s.beam((-4, 11.4, -18.6), (6, 11.4, -18.6), 0.4, BONE, 5)
    for k in range(5):
        x = -3 + k * 2
        s.hull([(x + a, y, -18.4 + b) for a, y, b in ((0, 11.2, 0), (-0.7, 9.6, 0), (0.7, 9.6, 0), (0, 9.6, 0.3), (0, 8, 0), (-0.6, 7.2, 0), (0.6, 7.2, 0))], tone((0x6E9DB8, 0x8FA9BC)[k % 2], 0.06))
    return s


def stalls():
    """Three open stalls along the back with troughs and hay. Beasts later stand here."""
    s = Shape()
    for x in (-11.2, -3.8, 3.8, 11.2):
        s.hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((0.05, -19.2), (6.4, -19.2), (0.05, -9), (4, -9), (4.8, -13))], WOOD)
        tusk(s, [(x, 0.05, -8.6, 0.7), (x, 4, -8, 0.7), (x, 7.4, -8.6, 0.5), (x, 9.4, -10.4, 0.05)], 5, 5, (0.4,))
    for x in (-7.5, 0, 7.5):
        s.hull([(x + a, y, z) for a, z, y in ((-2.9, -19.2, 3), (2.9, -19.2, 3), (-2.9, -16.8, 3), (2.9, -16.8, 3), (-2.5, -19.2, 0.6), (2.5, -19.2, 0.6), (-2.5, -17.2, 0.6), (2.5, -17.2, 0.6))], STONE)
        slab(s, (x - 3, x + 3), (2.7, 3.1), (-17, -16.6), METAL)
        for k in range(3):
            s.rock((x - 1.7 + k * 1.6, 3.2, -18), (2, 1.4, 1.7), tone(0xB9A062, 0.08), k, 9)
        s.rock((x + 1.4, 0.4, -14), (3.2, 1.2, 2.8), tone(0xB9A062, 0.06), 9, 10)
        s.hull([(x + a, y, z) for a, y in ((-1.1, 8.2), (1.1, 8.2), (1.4, 9.8), (-1.4, 9.8), (0, 10.9)) for z in (-19.4, -19)], RED)  # a horseshoe's place, for a beast with claws
        for q in (-1, 0, 1):
            s.hull([(x + q * 0.7 + a, y, z) for a, y in ((-0.25, 9.9), (0.25, 9.9), (0, 8.6)) for z in (-19.1, -18.75)], BONE)
    for x in (-3.8, 3.8):
        s.hull([(x + a, y, z) for a, y, z in ((-1.2, 4.2, -10.8), (1.2, 4.2, -10.8), (-1.2, 4.4, -13), (1.2, 4.4, -13), (0, 5.9, -11.2), (0, 6.3, -13), (0, 5.4, -12))], RED)
    return s


def silo():
    """The granary's drum of ice hangs in tusks and lets its grain fall; the stream has stopped half way."""
    s = Shape()
    lathe(s, (0, 0, -11), [(0.8, 6), (1.2, 6.3), (4.4, 8.8), (4.7, 9.2), (4.7, 12.8), (4.9, 13), (4.9, 13.6), (3.4, 14.4)],
          lambda i, k: (METAL, shade(WALLS[0], 0.92 + 0.12 * (k % 2)), METAL, tone((WOOD, 0x8A7568)[k % 2], 0.04), METAL, METAL, SNOW)[i], 12)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        tusk(s, [(math.sin(a) * r, y, -11 + math.cos(a) * r, q) for r, y, q in ((7.6, 0.05, 0.9), (8, 5, 0.9), (6.2, 10.4, 0.8), (5.2, 14, 0.5), (6.4, 16.2, 0.05))], 6, 6, (0.33, 0.67))
    lathe(s, (0, 0, -11), [(4.2, 0.05), (3.2, 1.0), (1.6, 2.1), (0.3, 2.9)], lambda i, k: tone(0xC2A560, 0.07), 10)
    r = np.random.default_rng(2)
    for k in range(9):
        s.box((r.uniform(-0.4, 0.4), 3.2 + k * 0.33, -11 + r.uniform(-0.4, 0.4)), (0.34, 0.26, 0.34), 0xC2A560, yaw=k * 33, roll=k * 20)
    for x, z in ((-10, -6), (-10.3, -9), (10, -6.2), (-9.8, -17.6), (9.8, -17.6), (7.2, -18)):
        sack(s, (x, 0.05, z), rng.uniform(1.15, 1.45))
    return s


def loft():
    """Over the back of every workshop, in studs: a storage deck on posts, its ladder, and what the trade has laid by for winter."""
    s = Shape()
    for k in range(9):
        slab(s, (-16.4 + k * 3.66, -16.4 + k * 3.66 + 3.56), (9.0, 9.4), (-25.4, -19.4), tone((WOOD, shade(WOOD, 1.25), 0x6E6A78)[k % 3], 0.07))
    slab(s, (-16.6, 16.6), (8.3, 9.0), (-19.9, -19.2), DEEP)
    for x in (-15.6, -4.2, 4.6, 15.6):
        s.hull([(x + a, y, -19.5 + b) for y, w in ((0.05, 0.6), (8.4, 0.42)) for a in (-w, w) for b in (-w, w)], BONE)
        s.box((x, 0.35, -19.5), (1.6, 0.7, 1.6), STONE)
        for q in (-1, 1):
            if abs(x + q * 2) < 16:
                s.beam((x, 6.2, -19.5), (x + q * 2.1, 8.4, -19.5), 0.5, BONE)
    for q in (-1, 1):  # the ladder
        s.beam((0.9 + q * 0.8, 0.05, -16.4), (0.9 + q * 0.8, 11.2, -19.0), 0.3, OLDWOOD)
    for k in range(8):
        y = 1.1 + k * 1.15
        s.beam((0.2, y, -16.4 - y * 0.233), (1.6, y, -16.4 - y * 0.233), 0.2, OLDWOOD)
    for x, w, c, a in ((-14.4, 2.6, WOOD, 4), (-11.2, 2.2, 0x6E6A78, -8), (-14, 1.8, 0x8A7568, 12), (3.4, 2.8, 0x8A7568, 5), (11.8, 2.4, WOOD, -4), (14.6, 2.0, ROOFS[2], 9)):
        crate(s, (x, 9.42 + (2.62 if w == 1.8 else 0), -22.9), w, c, a)
    for x in (-5.2, -3.0, 7.2):
        cask(s, (x, 9.42, -22.6), 1.0, 2.3)
    for x in (-7.6, -0.9, 9.3):
        sack(s, (x, 9.42, -22.2), 0.8)
    for k in range(5):  # rolled hides, ends out
        s.beam((0.6 + (k % 3) * 0.9 - 0.2, 9.9 + (k // 3) * 0.8, -24.6), (0.6 + (k % 3) * 0.9 - 0.2, 9.9 + (k // 3) * 0.8, -20.6), 0.84, tone(HIDE, 0.14), 6)
    for x, long in ((-2.6, 2.2), (2.6, 2.6), (3.6, 1.7)):  # hooks and lines
        s.beam((x, 8.5, -19.0), (x, 8.5 - long, -19.0), 0.12, IRON, 4)
        s.hull([(x - 0.3, 8.5 - long, -19), (x + 0.3, 8.5 - long, -19.1), (x, 8.0 - long, -18.8), (x + 0.1, 8.7 - long, -19)], METAL)
    crate(s, (-14.8, 0.05, -14.2), 2.3, 0x8A7568, 7)
    crate(s, (-14.6, 2.4, -14.4), 1.8, WOOD, -11)
    cask(s, (-14.9, 0.05, -11.6), 1.05, 2.5)
    return s


# ---------------------------------------------------------------- guard houses, the inn's gallery
def watch():
    """What tells a guard house from afar: a crow's nest on a mast through the roof with a beacon that burns blue and does not move,
    and two shields and long banners beside the door."""
    s = Shape()
    s.cylinder((0, 19, -10.4), 1.0, 13, WOOD, 7, top=0.8)
    lathe(s, (0, 26, -10.4), [(1.0, 0), (3.0, 2), (3.4, 2.4), (3.4, 5), (3.7, 5.1), (3.7, 5.6), (2.9, 5.6), (2.8, 3)], lambda i, k: (FOOT, WOOD, tone(WOOD, 0.1), METAL, METAL, METAL, FOOT)[i], 9)
    for k in range(3):
        a = 2 * math.pi * (k + 0.5) / 3
        tusk(s, [(math.sin(a) * r, y, -10.4 + math.cos(a) * r, q) for r, y, q in ((1.2, 24.5, 0.5), (4.3, 28, 0.6), (4.4, 32, 0.45), (2.6, 35.4, 0.05))], 6, 5, (0.33,))
    for a, h, w in ((0, 6.4, 1.1), (2.1, 4.6, 0.8), (4.2, 5.2, 0.9)):
        x, z = math.sin(a) * 0.9 * (a > 0), -10.4 + math.cos(a) * 0.9 * (a > 0)
        s.hull([(x + e * w, 31.6 + y * h, z + d * w) for e, y, d in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.6, 1, 0))], (0x5AA9D0, ICE, 0x74B7D6)[int(a / 2)])
    for q in (-1, 1):
        x = q * 8.6
        s.beam((x - 2, 11.9, 1.9), (x + 2, 11.9, 1.9), 0.4, METAL, 5)
        for k, (y0, y1) in enumerate(((11.8, 7.4), (7.4, 3.6))):  # it stays where the last gust put it
            z0, z1 = ((1.9, 2.4), (2.4, 3.7))[k]
            s.hull([(x + e, y, z + d) for e in (-1.7, 1.7) for y, z in ((y0, z0), (y1, z1)) for d in (0, 0.2)], (RED, shade(RED, 0.85))[k])
        s.hull([(x + e, y, 3.7 + d) for e, y in ((-1.7, 3.6), (1.7, 3.6), (0, 1.8)) for d in (0, 0.2)], METAL)
        roundshield(s, (x, 9, 2.4), 1.4, PALE)
    for q in (-1, 1):
        s.beam((q * 5, 13, 1.2), (-q * 5, 21, 1.4 + 0.3 * q), 0.4, WOOD, 5)
        s.hull([(-q * (5 + a), 21 + b, 1.4 + 0.3 * q + c) for a, b, c in ((-0.3, 0.6, 0), (0.6, -0.4, 0), (0, 0, 0.3), (0, 0, -0.3), (1.9, 1.6, 0))], PALE)
    return roundshield(s, (0, 17, 1.9), 2.3, RED)


GALLERY = 17.0


def gallery():
    """The inn's upper floor in full size: a deck across the back with four beds, and the stair to it along the left wall."""
    s = Shape()
    slab(s, (-12.2, 16.6), (GALLERY - 0.9, GALLERY - 0.1), (-27.2, -15.4), DEEP)
    slab(s, (-16.6, -12.21), (GALLERY - 0.9, GALLERY - 0.1), (-27.2, -25.2), DEEP)
    for k in range(9):
        slab(s, (-12.1 + k * 3.19, -12.1 + k * 3.19 + 3.05), (GALLERY - 0.4, GALLERY), (-27.1, -15.5), tone((WOOD, 0x6E6A78)[k % 2], 0.06))
    slab(s, (-16.5, -12.25), (GALLERY - 0.4, GALLERY), (-27.1, -25.3), WOOD)
    count = 15
    for k in range(count):
        y = GALLERY * (k + 1) / count
        z = -4.3 - k * 1.4
        slab(s, (-16.5, -12.3), (0.05, y - 0.02), (z - 1.4, z), tone((STONE, WALLS[1])[k % 2], 0.05))
    for x in (-3, 6.8, 15.8):
        tusk(s, [(x, 0.05, -16, 0.9), (x, 8, -15.4, 0.8), (x, 14, -14.8, 0.7), (x, 16.2, -13.4, 0.1)], 5, 6, (0.4,))
    cut_box(s, (-12, 16.4), (GALLERY + 3.1, GALLERY + 3.6), (-15.9, -15.3), METAL, 0.12)
    cut_box(s, (-12.4, -11.8), (GALLERY + 3.1, GALLERY + 3.6), (-24.8, -15.4), METAL, 0.12)
    for k in range(9):
        shard(s, -11 + k * 3.4, GALLERY + 3.1, -15.6, 3.1, 0.55, BONE)
    for k in range(3):
        shard(s, -12.1, GALLERY + 3.1, -17.4 - k * 3, 3.1, 0.55, BONE)
    for k in range(4):
        x = -6.4 + k * 6.2
        cut_box(s, (x - 2.1, x + 2.1), (GALLERY + 0.02, GALLERY + 1.3), (-26.8, -19.2), WOOD, 0.15)
        cut_box(s, (x - 1.9, x + 1.9), (GALLERY + 1.25, GALLERY + 2), (-26.5, -19.4), PALE, 0.25)
        cut_box(s, (x - 2, x + 2), (GALLERY + 1.6, GALLERY + 2.35), (-24, -19.2), (RED, ROOFS[2])[k % 2], 0.25)
        cut_box(s, (x - 1.4, x + 1.4), (GALLERY + 1.9, GALLERY + 2.6), (-26.3, -24.8), SNOW, 0.25)
        slab(s, (x + 2.95, x + 3.25), (GALLERY, GALLERY + 6), (-27, -20.4), WOOD)
    return s


# ---------------------------------------------------------------- the shrine: 32 by 40, open to the street
def shrine_floor():
    """The floor, and at its far end the altar where the glass stands."""
    s = Shape()
    s.hull([(x, y, z) for y in (-24, -0.6) for x, z in ((-16.4, 14), (-16.4, -14), (16.4, 14), (16.4, -14), (-9, 20), (9, 20), (-9, -20), (9, -20))], FOOT)
    courses(s, (-8.8, 8.8), (-10, -0.8), 20, 3.2, 4, shade(STONE, 0.75), 0.1, 0.45)
    for i, r in enumerate((16.2, 11.4, 6.6)):  # rings of pale and dark, like a dial
        for k in range(12):
            a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            q = (16.2, 11.4, 6.6, 0.02)[i + 1]
            pts = [(math.sin(t) * w * 0.99, math.cos(t) * w * 1.18) for t in (a + 0.012, b - 0.012) for w in (r - 0.08, q + 0.08)]
            s.hull([(x, y, z) for x, z in pts for y in (-0.7, 0.0)], tone((WALLS[1], STONE, PALE)[(k + i) % 2 + (i == 2 and k % 2 == 0)], 0.05))
    for r, y0, y1, c in ((5.6, 0.02, 1.1, STONE), (4.2, 1.1, 2.2, WALLS[1]), (2.8, 2.2, 3.3, DEEP)):
        lathe(s, (0, 0, -11.5), [(r, y0), (r, y1)], c, 10)
    for q in (-1, 1):  # benches of bone
        for z in (2, 8):
            cut_box(s, (q * 9.6 - 2.6, q * 9.6 + 2.6), (1.3, 1.9), (z - 0.8, z + 0.8), WOOD, 0.12)
            for e in (-1.8, 1.8):
                slab(s, (q * 9.6 + e - 0.3, q * 9.6 + e + 0.3), (0.02, 1.3), (z - 0.6, z + 0.6), BONE)
    return s


def shrine_side():
    """The low wall down one side, from the front corner round to the apse; the other is the same, turned about."""
    s = Shape()
    line = [(14.6, 13.6), (15.4, 4.5), (15.4, -4.5), (14.6, -13.6)]
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        d = np.array((x1 - x0, z1 - z0))
        yaw, long = math.degrees(math.atan2(-d[1], d[0])), np.hypot(*d)
        one = Shape()
        slab(one, (-long / 2, long / 2), (0.02, 9), (-0.5, 0.5), shade(WALLS[2], 0.8))
        slab(one, (-long / 2, long / 2), (9, 9.8), (-1, 1), DEEP)
        one.hull([(x, y, z) for x in (-long / 2 + 0.2, long / 2 - 0.2) for y, z in ((9.8, -0.9), (9.8, 0.9), (10.8, -0.3), (10.6, 0.5))], SNOW)
        courses(one, (-long / 2 + 0.2, long / 2 - 0.2), (0.1, 8.9), 0.5, 2.9, 3, WALLS[2], 0.1, 0.4)
        courses(one, (-long / 2 + 0.2, long / 2 - 0.2), (0.1, 8.9), -0.5, 2.9, 3, WALLS[0], 0.1, -0.35)
        s.add(one, ((x0 + x1) / 2, 0, (z0 + z1) / 2), yaw)
    return s


def shrine_roof():
    """Seven pairs of great tusks, sheets of ice held between them, and the spine they meet at. The wall of the apse is here too."""
    s = Shape()
    zs, high, wide = (17, 11, 5, -1, -7, -13, -18), (34, 39, 42, 42, 39, 34, 28), (12.6, 15.2, 16.4, 16.4, 15.4, 13, 8.6)
    for n, (z, h, w) in enumerate(zip(zs, high, wide)):
        for q in (-1, 1):
            tusk(s, [(q * w, -2, z, 1.3), (q * (w + 1.1), h * 0.22, z, 1.25), (q * w * 0.94, h * 0.52, z, 1.05), (q * w * 0.52, h * 0.8, z, 0.8), (-q * 0.6, h, z + 0.4 * q, 0.55), (-q * 3.2, h + 4.4, z + 0.4 * q, 0.05)], 9, 6, (0.12, 0.45))

    def at(t, k, q):
        """t up the tusks, k between them"""
        i = min(int(k), 5)
        f = k - i
        z, h, w = (a[i] + (a[i + 1] - a[i]) * f for a in (zs, high, wide))
        x = np.interp(t, (0.22, 0.52, 0.8, 1), (w + 1.1, w * 0.94, w * 0.52, 0))
        return np.array((q * x * 0.97, h * t, z))
    for q in (-1, 1):  # sheets of ice that broke loose and did not fall
        for i in range(6):
            for t0, t1, c in ((0.33, 0.5, 0x5B8FB2), (0.53, 0.69, 0x7FB3CF), (0.72, 0.9, 0xB9D8E8)):
                j = rng.uniform(-0.03, 0.03, 4)
                pts = [at(t0 + j[0], i + 0.14, q), at(t0 + j[1], i + 0.86, q), at(t1 + j[2], i + 0.86, q), at(t1 + j[3], i + 0.14, q)]
                n = np.array((q * 0.45, 0.32, 0))
                s.hull([p + n * e for p in pts for e in (-0.6, 0.6)], tone(c, 0.08))
    tube(s, [(0, h - 1, z, 0.9) for z, h in zip(zs, high)], 10, DEEP, 5)
    for n in range(12):
        z = 16.4 - n * 3
        h = np.interp(-z, [-a for a in zs], high)
        s.hull([(e, h + y, z + d) for d in (-0.6, 0.6) for e, y in ((-1.2, -0.6), (1.2, -0.6), (-0.7, 1), (0.7, 1), (0, 3.4))], tone(BONE, 0.05))
    for x0, z0, x1, z1 in ((-14, -14, -6, -18.8), (-6, -18.8, 6, -18.8), (6, -18.8, 14, -14)):
        s.hull([(x + e, y, z + e * 0.2) for x, z in ((x0, z0), (x1, z1)) for y in (0.02, 13) for e in (-0.4, 0.4)] + [((x0 + x1) / 2, 17, (z0 + z1) / 2)], tone(WALLS[2], 0.05))
    for q in (-1, 1):  # snow, held still in the air over the doorway
        for k in range(4):
            s.rock((q * (3 + k * 2.1), 22 + 2.2 * ((k * 3) % 4), 19 + 0.5 * k), (0.8, 0.8, 0.8), SNOW, k, 7)
    return s


def shrine_light():
    """An hourglass whose sand hangs half way down, and the shards round it."""
    s = Shape()
    lathe(s, (0, 0, -11.5), [(2.2, 4), (2.1, 5.2), (0.5, 8.6)], lambda i, k: shade(LIGHT, 1 - 0.15 * (k % 2)), 8)
    lathe(s, (0, 0, -11.5), [(0.5, 9.4), (2.1, 12.8), (2.2, 14)], lambda i, k: shade(LIGHT, 1 - 0.15 * (k % 2)), 8)
    s.hull([(x, y, -11.5 + z) for x, y, z in ((-0.4, 9, 0), (0.4, 9, 0), (0, 9, 0.4), (0, 9, -0.4), (0, 9.5, 0), (0, 8.5, 0))], WARM)
    for k in range(8):
        a = 2 * math.pi * k / 8
        shard(s, math.sin(a) * 5, 16 + 1.4 * (k % 2), -11.5 + math.cos(a) * 5, 4.6 + (k % 3), 0.5)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_rimeford_houses")
    kit.mesh("FH_BASE", base())
    kit.mesh("FH_BACK_HATCH", back(0))
    kit.mesh("FH_BACK_FLUE", back(1))
    for x, name in ((-1, "FH_SIDE_LEFT"), (1, "FH_SIDE_RIGHT")):
        kit.mesh(name, side(x))
        kit.fit("FH_BASE", name, at=(x * 13, 0, 0))
    kit.mesh("FH_FRONT", front())
    kit.mesh("FH_DOOR", door())
    kit.mesh("FH_STEPS", steps())
    kit.mesh("FH_PANES_GLOW", pair_light(), solid=False)
    kit.mesh("FH_PROW_GLOW", prow_light(), solid=False)
    for name, colors in (("BLUE", (ROOFS[0], ROOFS[2], WALLS[1])), ("PLUM", (ROOFS[1], ROOFS[3], WALLS[3]))):
        kit.mesh(f"FH_PROW_{name}", roof_prow(*colors), solid=False)
        kit.fit(f"FH_PROW_{name}", "FH_PROW_GLOW")
    for name, colors in (("SEA", (ROOFS[2], ROOFS[0], WALLS[0])), ("RUST", (ROOFS[3], ROOFS[1], WALLS[1]))):
        kit.mesh(f"FH_WHALE_{name}", roof_whale(*colors), solid=False)
        kit.fit(f"FH_WHALE_{name}", "FH_PANES_GLOW", at=(0, 14.4, 0.65))

    homes = dict(LONG_SEA=(home_long(ROOFS[2], ROOFS[0], WALLS[3], RED), (4.8, 8.15)), LONG_PLUM=(home_long(ROOFS[1], shade(ROOFS[1], 1.2), WALLS[1], ROOFS[2]), (4.8, 8.15)),
                 RIB_SLATE=(home_rib(ROOFS[0], shade(ROOFS[0], 1.18), WALLS[3], mix(WOOD, RED, 0.35)), (4.2, 9.85)), RIB_RUST=(home_rib(ROOFS[3], shade(ROOFS[3], 0.8), WALLS[0], ROOFS[2]), (4.2, 9.85)),
                 HORN=(home_horn(ROOFS[1], ROOFS[0], WALLS[1], RED), (4.2, 10.15)), WAVE=(home_wave(ROOFS[2], WALLS[2], mix(ROOFS[2], WOOD, 0.4)), (4.2, 8.15)))
    for name, (shape, (y, z)) in homes.items():
        kit.mesh(f"FH_HOME_{name}", shape)
        kit.fit(f"FH_HOME_{name}", "FH_PANES_GLOW", at=(0, y, z))

    kit.mesh("FH_COUNTER", counter())
    kit.mesh("FH_SHELF", shelf())
    kit.mesh("FH_RACK", rack())
    kit.mesh("FH_PEDESTAL", pedestal())
    for name, draw in dict(WEAPONS=draw_sword, ARMOUR=draw_shield, POTIONS=draw_flask, FOOD=draw_loaf, MAPS=draw_map, TRINKETS=draw_ring, INN=draw_inn).items():
        kit.mesh(f"FH_SIGN_{name}", sign(draw), solid=False)
    for name, make in dict(SWORD=good_blade, CUIRASS=good_cuirass, FLASK=good_flask, FISH=good_fish, SCROLL=good_scroll, TRINKET=good_trinket).items():
        kit.mesh(f"FH_GOOD_{name}", recolour(make()), solid=False)

    kit.mesh("FH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("FH_LAMP_GLOW", lamp(), solid=False, anim="Hover", effect="Lamp")
    kit.mesh("FH_HEARTH", hearth())
    kit.fit("FH_HEARTH", "FH_FIRE_GLOW")
    kit.mesh("FH_TABLE", table())
    kit.mesh("FH_QUARTERS", quarters())
    kit.mesh("FH_WATCH", watch(), solid=False)
    kit.mesh("FH_GALLERY", gallery())
    for name, make in dict(SMITH=smith, CARPENTER=carpenter, MASON=mason, TANNER=tanner, POTTER=potter, WEAVER=weaver, GOODS=goods_in, STALLS=stalls, SILO=silo).items():
        kit.mesh(f"FH_{name}", make())
    kit.fit("FH_SMITH", "FH_FIRE_GLOW", at=(-6.4, 0.2, -13.6), scale=1.15)
    a = math.radians(20)
    kit.fit("FH_POTTER", "FH_FIRE_GLOW", at=(-6.2 + math.sin(a) * 5.4, 0.4, -13.4 + math.cos(a) * 5.4), scale=0.8)
    kit.mesh("FH_LOFT", loft())
    kit.mesh("FH_SHRINE_FLOOR", shrine_floor())
    kit.mesh("FH_SHRINE_SIDE", shrine_side())
    kit.mesh("FH_SHRINE_ROOF", shrine_roof(), solid=False)
    kit.mesh("FH_SHRINE_GLOW", shrine_light(), solid=False, anim="Pulse", effect="Glow")
    kit.fit("FH_SHRINE_FLOOR", "FH_SHRINE_SIDE")
    kit.fit("FH_SHRINE_FLOOR", "FH_SHRINE_SIDE", yaw=180)
    kit.fit("FH_SHRINE_FLOOR", "FH_SHRINE_ROOF")
    kit.fit("FH_SHRINE_FLOOR", "FH_SHRINE_GLOW")

    # Where goods stand. What stands there depends on the shop, so stock() sets it out.
    for y in range(3):
        for x in range(3):
            kit.show("FH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.4 - 2.4, 2.97 + 3 * y, 1.3), (2.2, 2.5, 2))
    for x in range(3):
        kit.show("FH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 4.2, 1.35), (3.6, 7, 1.2), kind="wall")
    kit.show("FH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 4, 3))
    for x in range(4):
        kit.show("FH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.82, 0), (2.8, 3, 2.4))

    town(kit)
    kit.free(*kit.meshes)  # heights are taken from the land under each lot, and every footing goes far below it
    kit.finish()


def land(r, xs, zs):
    """Highest ground over a patch of a lot, x along its front and z towards the street."""
    best = -1e9
    for x in xs:
        for z in zs:
            p = turn((x, 0, z), r["yaw"])
            best = max(best, ground(r["at"][0] + p[0], r["at"][1] + p[2]))
    return best


class Lot:
    """Puts meshes on one lot: x along the front, z from the front line."""

    def __init__(self, kit, r, y, front, scale):
        self.kit, self.r, self.y, self.front, self.k = kit, r, y, front, scale
        r.update(floor=y, front=front, scale=scale)

    def put(self, mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=None):
        """Offsets are in the shell's own studs; scale is the shell's unless given."""
        p = turn((x * self.k, 0, z * self.k + self.front), self.r["yaw"])
        return self.kit.place(mesh, self.r["at"][0] + p[0], self.r["at"][1] + p[2], self.r["yaw"] + yaw, y=self.y + up * self.k, scale=round(self.k if scale is None else scale, 4))

    def look(self, name, eye, to):
        pts = []
        for x, up, z in (eye, to):
            p = turn((x, 0, z + self.front), self.r["yaw"])
            if not pts and z > 1:  # out of doors, never under the snow
                up = max(up, ground(self.r["at"][0] + p[0], self.r["at"][1] + p[2]) + 5.5 - self.y)
            pts.append((self.r["at"][0] + p[0], self.y + up, self.r["at"][1] + p[2]))
        self.kit.view(name, *pts)


def shell(kit, r, roof, closed):
    """Floor, walls, roof, steps and a lamp. closed adds the front with its door."""
    k = min(r["wide"] / WIDE, r["deep"] / DEEPEST, 1.4)
    w = WIDE * k / 2 - 0.4
    front_ = 10.4 * k
    y = max(land(r, np.linspace(-w, w, 15), np.linspace(-10.8 * k, front_ + 1, 13)), r["door"] if r["door"] - r["high"] < 2 else -1e9) + PAVED
    lot = Lot(kit, r, y, front_, k)
    lot.put("FH_BASE")
    lot.put("FH_BACK_HATCH" if r["kind"] in ("store", "craft", "shop") else "FH_BACK_FLUE")
    lot.put("FH_STEPS", z=0.76, scale=1)
    lot.put(f"FH_{roof}")
    if closed:
        for x in (-1, 1):
            lot.put("FH_FRONT", x * 8.75, 0, -0.9)
        if r["kind"] == "inn":  # thrown wide open to the street: inside it would stand before the stair and the tables
            lot.put("FH_DOOR", -4.6, 0, 1.1, 195)
        else:
            lot.put("FH_DOOR", -4.6, 0, -1.8, 108)
    return lot


SHOPS = {  # what stands at the back and sides: (mesh, x, z, yaw, goods, slots or None for all)
    "Weapons": ([("RACK", -6, -19.2, 0, "SWORD"), ("RACK", 6, -19.2, 0, "SWORD"), ("PEDESTAL", -10, -11, 0, "SWORD"), ("PEDESTAL", 10, -11, 0, "SWORD")], None),
    "Armour": ([("RACK", 0, -19.2, 0, "CUIRASS"), ("PEDESTAL", -9.4, -17, 0, "CUIRASS"), ("PEDESTAL", 9.4, -17, 0, "CUIRASS"), ("PEDESTAL", -10, -11, 20, "CUIRASS"), ("PEDESTAL", 10, -11, -20, "CUIRASS")], "CUIRASS"),
    "Potions": ([("SHELF", -8.4, -19.2, 0, "FLASK"), ("SHELF", 0, -19.2, 0, "FLASK"), ("SHELF", 8.4, -19.2, 0, "FLASK")], "FLASK"),
    "Food": ([("SHELF", -8.4, -19.2, 0, "FISH"), ("SHELF", 8.4, -19.2, 0, "FISH"), ("RACK", 0, -19.2, 0, "FISH"), ("PEDESTAL", -10, -11, 20, "FISH"), ("PEDESTAL", 10, -11, -20, "FISH")], "FISH"),
    "Maps": ([("SHELF", -8.4, -19.2, 0, "SCROLL"), ("SHELF", 0, -19.2, 0, "SCROLL"), ("SHELF", 8.4, -19.2, 0, "SCROLL")], "SCROLL"),
    "Trinkets": ([("SHELF", 0, -19.2, 0, "TRINKET"), ("PEDESTAL", -7.8, -17.4, 0, "TRINKET"), ("PEDESTAL", 7.8, -17.4, 0, "TRINKET"), ("PEDESTAL", -10, -11.5, 0, "TRINKET"), ("PEDESTAL", 10, -11.5, 0, "TRINKET")], "TRINKET"),
}
SOME = ("SHELF_1_1", "SHELF_1_3", "SHELF_2_1", "SHELF_2_2", "SHELF_3_2", "HOOK_1", "HOOK_2", "HOOK_3", "TOP", "COUNTER_1", "COUNTER_4")  # a few left empty


def shop(kit, r, n):
    lot = shell(kit, r, ("PROW_PLUM", "PROW_BLUE", "WHALE_SEA", "WHALE_RUST")[n % 4], False)
    fittings, on_top = SHOPS[r["name"]]
    lot.put(f"FH_SIGN_{r['name'].upper()}", 0, 16.4, 2.7)
    lot.put("FH_LAMP_GLOW", 0, 12.4, -10.5)
    lot.put("FH_COUNTER", 0, 0, -5.4)
    if on_top:
        stock(kit, f"FH_GOOD_{on_top}", SOME)
    for mesh, x, z, yaw, goods in fittings:
        lot.put(f"FH_{mesh}", x, 0, z, yaw)
        stock(kit, f"FH_GOOD_{goods}", SOME)
    return lot


def craft(kit, r, n):
    lot = shell(kit, r, ("WHALE_RUST", "PROW_BLUE", "WHALE_SEA", "PROW_PLUM")[n % 4], False)
    lot.put(f"FH_{r['name'].upper()}")
    lot.put("FH_LOFT", scale=1)
    lot.put("FH_LAMP_GLOW", 3, 13, -13)
    return lot


def store(kit, r, n):
    lot = shell(kit, r, ("PROW_BLUE", "WHALE_SEA", "PROW_PLUM", "WHALE_RUST")[n % 4], False)
    lot.put({"Stables": "FH_STALLS", "Granary": "FH_SILO"}.get(r["name"], "FH_GOODS"))
    return lot


def guard(kit, r, n):
    lot = shell(kit, r, ("PROW_BLUE", "PROW_PLUM")[n % 2], True)
    lot.put("FH_WATCH")
    lot.put("FH_HEARTH", 1, 0, -11)
    if r["name"] == "Armoury":
        for x in (-6, 6):
            lot.put("FH_RACK", x, 0, -19.2)
            stock(kit, f"FH_GOOD_{('SWORD', 'CUIRASS')[x > 0]}")
        for z in (-14, -8):
            lot.put("FH_PEDESTAL", 10, 0, z)
            stock(kit, "FH_GOOD_CUIRASS")
    else:
        lot.put("FH_QUARTERS", -2, 0, -19.2)
        lot.put("FH_TABLE" if r["name"] == "Guard house" else "FH_QUARTERS", *((9, 0, -9, 90) if r["name"] == "Guard house" else (12, 0, -11, -90)))
    return lot


def home_open(kit, r, n):
    lot = shell(kit, r, ("WHALE_SEA", "PROW_PLUM", "WHALE_RUST", "PROW_BLUE")[n % 4], True)
    lot.put("FH_HEARTH", 1, 0, -11)
    lot.put("FH_QUARTERS", -2.6, 0, -19.2)
    lot.put("FH_TABLE", 9, 0, -9, 90)
    return lot


def inn(kit, r, n):
    """Two of them: the Inn is the ship, with beds on a gallery; the Tavern is the whale, all one hall round its fire."""
    beds = r["name"] == "Inn"
    lot = shell(kit, r, "PROW_PLUM" if beds else "WHALE_SEA", True)
    k = lot.k
    lot.put("FH_SIGN_INN", 0, 16.4, 2.9)
    lot.put("FH_HEARTH", 0, 0, -8 if beds else -10.5, scale=1.2)
    lot.put("FH_COUNTER", 8.9, 0, -8, -90, 0.9)  # the bar, its keeper against the wall
    stock(kit, "FH_GOOD_FLASK", ("COUNTER_1", "COUNTER_3"))
    lot.put("FH_SHELF", 12.2, 0, -8, -90, 1)
    stock(kit, "FH_GOOD_FLASK", SOME)
    if beds:
        kit.place("FH_GALLERY", *(lambda p: (r["at"][0] + p[0], r["at"][1] + p[2]))(turn((0, 0, lot.front), r["yaw"])), r["yaw"], y=lot.y, scale=round(k / 1.4, 4))
        for x in (-2.4, 6.6):
            lot.put("FH_TABLE", x, 0, -15.6, 0 if x < 0 else 0, 1)
    else:
        for x, z, yaw in ((-7.6, -6, 90), (-7.6, -14.5, 90), (0.4, -17, 0)):
            lot.put("FH_TABLE", x, 0, z, yaw, 1.1)
        lot.put("FH_SHELF", 8.4, 0, -19.2)
        stock(kit, "FH_GOOD_FISH", SOME)
    for x, z in ((-5, -6), (5, -5) if beds else (5, -13)):
        lot.put("FH_LAMP_GLOW", x, 11.4, z)
    return lot


def faith(kit, r, n):
    k = min(r["wide"] / 34, r["deep"] / 41)
    y = max(land(r, np.linspace(-16, 16, 9), np.linspace(-20, 20, 11)), r["door"]) + PAVED
    lot = Lot(kit, r, y, 0, k)
    lot.put("FH_SHRINE_FLOOR")
    lot.put("FH_STEPS", 0, 0, 20.55, scale=0.85)
    lot.put("FH_LAMP_GLOW", -9, 12, -2)
    lot.put("FH_LAMP_GLOW", 9, 12, -2)
    return lot


HOMES = ("LONG_SEA", "RIB_RUST", "WAVE", "HORN", "LONG_PLUM", "RIB_SLATE", "WAVE", "LONG_SEA", "HORN", "RIB_RUST")


def home(kit, r, n):
    """A closed home is let into the hill by up to six studs, so its door stays near the street."""
    kind = HOMES[n % len(HOMES)]
    k = (0.96, 1.02, 0.99, 1.0)[n % 4] * (0.92 if kind == "HORN" else 1)  # the round one is as deep as it is wide
    y = max(land(r, np.linspace(-12, 12, 9), np.linspace(7, 13, 4)), r["high"] - 6) + PAVED
    lot = Lot(kit, r, y, 0, k)
    r["closed"] = True
    lot.put(f"FH_HOME_{kind}")
    return lot


def town(kit):
    lots = json.loads((ROOT / "assets/source/world/continent/rimeford.json").read_text(encoding="utf-8"))["lots"]
    flat = sorted((r for r in lots if r["kind"] == "home"), key=lambda r: max(r["high"], r["door"]) - min(r["door"], r["low"]))[:4]
    makers, count, first = dict(shop=shop, craft=craft, store=store, guard=guard, inn=inn, faith=faith), {}, {}
    for r in lots:
        kind = r["kind"] if r["kind"] != "home" else "open" if any(r is f for f in flat) else "home"
        n = count[kind] = count.get(kind, -1) + 1
        lot = first[kind, n] = first.setdefault(r["name"] if kind != "home" else f"home{n}", {**makers, "home": home, "open": home_open}[kind](kit, r, n))
        first[kind, n] = lot
    yards(kit, lots)
    views(kit, first)


# ---------------------------------------------------------------- between the houses
class Gap:
    """The ground between two neighbours, or beside the last of a row: x across it from the left house (seen from the street) to the
    right, z from the front line back into it (negative). Things are drawn in the world's own X and Z."""

    def __init__(self, left, right, street, long=9.0):
        """left and right are the front and back corners of the two houses: (front, back). right None: open ground `long` wide."""
        self.a, self.d = (np.array(p, float) for p in left)
        if right is None:
            n = (self.a - self.d) / np.hypot(*(self.a - self.d))
            e = np.array([n[1], -n[0]]) * long
            right = (self.a + e, self.d + e)
        self.b, self.c = (np.array(p, float) for p in right)
        self.street = street
        self.wide = float(np.hypot(*(self.b - self.a)))
        self.back = float(np.hypot(*(self.c - self.d)))
        self.deep = float(np.hypot(*((self.a + self.b) / 2 - (self.c + self.d) / 2)))
        n = (self.a + self.b) / 2 - (self.c + self.d) / 2
        self.yaw = math.degrees(math.atan2(n[0], n[1]))
        self.s, self.over = Shape(), Shape()

    def at(self, u, z):
        """u from 0 at the left house to 1 at the right, z studs in from the front line."""
        t = -z / self.deep
        return (self.a + (self.b - self.a) * u) * (1 - t) + (self.d + (self.c - self.d) * u) * t

    def ok(self, p, r=0.0):
        return self.street(p) > 1.2 + r

    def put(self, one, u, z, yaw=0.0, r=1.5, up=0.0, over=False):
        p = self.at(u, z)
        if not self.ok(p, r):
            return False
        g = [ground(p[0] + a, p[1] + b) for a, b in ((0, 0), (r * 0.6, 0), (-r * 0.6, 0), (0, r * 0.6), (0, -r * 0.6))]
        (self.over if over else self.s).add(one, (p[0], min(g) + 0.15 * (max(g) - min(g)) + up, p[1]), self.yaw + yaw)
        return True


def log_stack(long, rows, deep=2.6, seed=0):
    """Split logs between two posts, their ends to +Z, a plank and old snow over them."""
    s, r = Shape(), np.random.default_rng(seed)
    n = max(2, round(long / 0.86))
    for i in range(rows):
        for k in range(n - i % 2):
            x = -long / 2 + 0.43 + k * 0.86 + 0.43 * (i % 2)
            q, c = 0.41 * r.uniform(0.86, 1.05), tone(0x6A5240, 0.16)
            y, z0, z1 = 0.42 + i * 0.74, -deep / 2 + r.uniform(-0.1, 0.1), deep / 2 + r.uniform(-0.16, 0.16)
            ring = [(math.cos(t) * q, math.sin(t) * q) for t in np.arange(6) * math.pi / 3 + 0.3 * k]
            s.poly([(x + a, y + b, z) for z in (z1, z0) for a, b in ring], [(j, 6 + j, 6 + (j + 1) % 6, (j + 1) % 6) for j in range(6)] + [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)], [shade(c, 0.9)] * 6 + [tone(0xB39270, 0.1)] * 2)
    top = 0.42 + rows * 0.74
    for q in (-1, 1):
        s.box((q * (long / 2 + 0.3), top / 2 - 0.6, 0), (0.5, top + 1.6, 0.5), BONE)
    s.box((0, top + 0.12, 0), (long + 1.2, 0.24, deep + 0.7), OLDWOOD)
    return s.hull([(x, top + y, z) for x, y, z in ((-long / 2 - 0.5, 0.25, -deep / 2 - 0.2), (long / 2 + 0.5, 0.25, -deep / 2 - 0.2), (-long / 2 - 0.5, 0.25, deep / 2 + 0.3), (long / 2 + 0.5, 0.25, deep / 2 + 0.3), (-long / 4, 1.0, 0), (long / 3, 0.85, -0.2))], SNOW)


def chopping():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.15, -0.8), (1.0, 0.2), (0.95, 1.5)], lambda i, k: tone(0x5A4636, 0.1), 9)
    s.cylinder((0, 1.42, 0), 0.8, 0.12, 0xB39270, 9)
    one = Shape()
    ft.axe(one)
    ft.put(s, one, (0.7, 4.1, 0.1), 0, 0, 158)
    for k in range(5):
        s.beam((1.5 + k * 0.36, 0.2, -0.9 + k * 0.5), (2.7 + k * 0.2, 0.25, -0.5 + k * 0.62), 0.42, tone(0x8A6C52, 0.12), 3)
    return s


def fish_rack(long=6.0):
    """The catch of a winter, split and hung on three poles."""
    s, r = Shape(), np.random.default_rng(int(long * 10))
    for q in (-1, 1):
        for e in (-1, 1):
            s.beam((q * long / 2, -0.8, e * 1.7), (q * long / 2, 8.6, -e * 0.45), 0.42, BONE)
    for y, z in ((7.6, 0), (5.6, 0.75), (5.6, -0.75)):
        s.beam((-long / 2 - 0.7, y, z), (long / 2 + 0.7, y, z), 0.26, OLDWOOD)
        for k in range(int(long / 0.85)):
            x, h, c = -long / 2 + 0.7 + k * 0.85, r.uniform(1.4, 1.95), tone((0x7E95A4, 0x8C8A88, 0x6E8796)[k % 3], 0.09)
            s.hull([(x + a, y - b * h, z + d) for a, b, d in ((0, 0.02, 0), (-0.26, 0.16, 0), (0.26, 0.16, 0), (0, 0.42, 0.14), (0, 0.42, -0.14), (-0.3, 0.45, 0), (0.3, 0.45, 0), (0, 0.84, 0))], c)
            s.hull([(x + a, y - b * h, z + d) for a, b, d in ((0, 0.8, 0.04), (0, 0.8, -0.04), (-0.27, 1.04, 0), (0.27, 1.04, 0))], shade(c, 0.8))
    return s


def ice_store():
    """Blocks sawn from the lake, the long saw still leaning on them, one hanging from the shear legs."""
    s, r = Shape(), np.random.default_rng(3)
    for i, j, k in ((0, 0, 0), (1, 0, 0), (0, 0, 1), (1, 0, 1), (0, 1, 0), (1, 1, 0.5), (0, 2, 0.3)):
        x, y, z = -1.4 + i * 2.7 + r.uniform(-0.1, 0.1), j * 1.82, -1.1 + k * 2.1
        cut_box(s, (x - 1.25, x + 1.25), (y - (0.6 if j == 0 else -0.02), y + 1.8), (z - 0.95, z + 0.95), tone((ICE, 0xB2CCDC, 0x8FB4CC)[(i + j) % 3], 0.05), 0.22)
    s.hull([(x, y, 2.4 + z) for x, y, z in ((-0.2, 0.1, 0.2), (0.35, 0.1, 0.2), (1.2, 5.4, -0.9), (1.75, 5.2, -0.9), (-0.2, 0.1, 0.27), (1.2, 5.4, -0.83))], ft.STEEL)  # the saw
    s.beam((0.9, 5.4, 1.5), (2.2, 5.9, 1.5), 0.3, OLDWOOD)
    for a in (0.4, 2.5, 4.6):
        s.beam((4.6 + math.sin(a) * 2.2, -0.8, 0.2 + math.cos(a) * 2.2), (4.6 - math.sin(a) * 0.3, 8.8, 0.2 - math.cos(a) * 0.3), 0.5, BONE)
    s.beam((4.6, 8.2, 0.2), (4.6, 5.0, 0.2), 0.16, IRON)
    for q in (-1, 1):
        s.beam((4.6, 5.1, 0.2), (4.6 + q * 1.15, 4.0, 0.2), 0.2, IRON)
        s.beam((4.6 + q * 1.15, 4.05, 0.2), (4.6 + q * 0.8, 3.2, 0.2), 0.2, IRON)
    cut_box(s, (3.75, 5.45), (1.9, 3.6), (-0.6, 1.0), ICE, 0.2)
    return s


def arms():
    """Spears and shields on a rail, and the post that everyone here learned to fight on."""
    s = Shape()
    for x in (-3.2, 3.2):
        s.box((x, 1.6, 0), (0.6, 5.2, 0.6), BONE)
        s.box((x, 0.1, 0), (0.8, 0.6, 2.4), BONE)
    for y in (1.4, 3.6):
        s.beam((-3.6, y, 0.25), (3.6, y, 0.25), 0.34, OLDWOOD)
    for k in range(7):
        x = -2.7 + k * 0.9
        s.beam((x, 0.1, 1.0), (x + 0.1, 7.2, -0.3), 0.2, tone(OLDWOOD, 0.1), 5)
        s.hull([(x + 0.1 + a, y, -0.3 + b) for a, y, b in ((0, 7.1, 0.1), (0, 7.1, -0.1), (-0.28, 7.6, -0.05), (0.28, 7.6, -0.05), (0, 9.0, -0.35))], ft.STEEL)
    for x, c in ((-1.8, RED), (1.7, ROOFS[2])):
        roundshield(s, (x, 2.4, 1.05), 1.35, c)
    lathe(s, (0.4, 0, 5.2), [(0.75, -3.5), (0.62, 2.2), (0.95, 2.3), (0.95, 5.0), (0.6, 5.1), (0.5, 6.8)], lambda i, k: (WOOD, WOOD, ft.ROPE, ft.ROPE, WOOD)[i], 8)
    s.beam((-1.6, 4.4, 5.2), (2.4, 4.4, 5.2), 0.42, WOOD)
    one = Shape()
    ft.axe(one)
    ft.put(s, one, (1.0, 5.6, 5.4), 90, 0, 120)
    return s


def hides():
    """Skins laced in their frames to dry in the cold."""
    s = Shape()
    shape_ = [(-1.5, 2.2), (1.5, 2.2), (2.1, 1.0), (1.7, -1.0), (0.9, -2.4), (-0.9, -2.4), (-1.7, -1.0), (-2.1, 1.0)]
    for x, z, yaw, c in ((-1.4, -1.0, 16, HIDE), (1.7, 1.2, -12, 0xA08876)):
        one = Shape()
        for q in (-1, 1):
            one.beam((q * 2.6, -1, 0), (q * 2.5, 6.8, -0.5), 0.36, BONE)
        for y in (0.7, 6.3):
            one.beam((-3.0, y, -0.1 * y / 2), (3.0, y, -0.1 * y / 2), 0.32, BONE)
        one.hull([(a, 3.5 + b, -0.25 + d) for a, b in shape_ for d in (-0.06, 0.06)], c)
        one.hull([(a * 0.6, 3.5 + b * 0.6, -0.25 + d) for a, b in shape_ for d in (-0.1, 0.1)], shade(c, 1.22))
        for a, b in shape_:
            one.beam((a, 3.5 + b, -0.25), (a * 1.28 if abs(b) < 2 else a * 1.1, 3.5 + b * 1.2, -0.25), 0.08, ft.ROPE, 3)
        s.add(one, (x, 0, z), yaw)
    for x, z in ((4.0, -0.6), (3.6, 1.1)):
        sack(s, (x, 0, z), 0.8, PALE)
    return s


def sledge():
    """Loaded and lashed, its runners the ribs of something."""
    s = Shape()
    for q in (-1, 1):
        tube(s, [(q * 1.5, 0.15, -4.4, 0.24), (q * 1.5, 0.12, 0, 0.26), (q * 1.5, 0.3, 3.4, 0.26), (q * 1.45, 1.4, 5.0, 0.22), (q * 1.3, 2.9, 5.0, 0.08)], 7, BONE, 5)
        for z in (-3.4, -0.4, 2.6):
            s.box((q * 1.5, 0.7, z), (0.3, 1.1, 0.4), OLDWOOD)
    for k in range(5):
        slab(s, (-1.9 + k * 0.77, -1.9 + k * 0.77 + 0.7), (1.2, 1.4), (-4.2, 3.4), tone(OLDWOOD, 0.1))
    crate(s, (-0.6, 1.42, -2.6), 1.9, WOOD, 4)
    crate(s, (0.4, 1.42, 1.8), 1.7, 0x6E6A78, -6)
    cask(s, (0.6, 1.42, -0.2), 0.8, 1.9)
    sack(s, (-1.0, 1.42, 0.3), 0.7)
    for z in (-2.6, 1.7):
        s.beam((-1.95, 1.4, z), (1.95, 3.4, z + 0.2), 0.12, ft.ROPE, 3)
    return s


def goods():
    s = Shape()
    for x, y, z, w, c, a in ((-1.4, 0, -0.6, 2.4, WOOD, 5), (1.3, 0, -0.8, 2.1, 0x6E6A78, -8), (-1.2, 2.42, -0.6, 1.8, 0x8A7568, 16)):
        crate(s, (x, y - 0.1, z), w, c, a)
    cask(s, (3.2, -0.1, 0.2), 1.0, 2.4)
    cask(s, (1.0, -0.1, 1.5), 0.9, 2.1)
    sack(s, (-0.8, -0.1, 1.6), 0.75)
    return sack(s, (-2.6, -0.1, 1.2), 0.8)


KINDS = ("wood", "fish", "ice", "arms", "hides", "sledge", "way")


def fill_gap(g, kind, n):
    """One yard: a front that closes the row, something people do there, and a wall behind."""
    s, keep = g.s, lambda p: g.ok(p)
    line = lambda z, u0=0.0, u1=1.0: [g.at(u0, z), g.at(u1, z)]  # noqa: E731
    z0, zb = -3.2, -(g.deep - 2.2)
    n_ = np.array([math.sin(math.radians(g.yaw)), math.cos(math.radians(g.yaw))])
    toward = 1 if (lambda d: (-d[1], d[0]))(g.b - g.a) @ n_ > 0 else -1
    open_front = n % 2 == 0 or kind == "way"
    if g.wide > 15:  # wide enough for walls either side of a way in
        m = 5.4 / g.wide
        for a, b in ((0.0, 0.5 - m), (0.5 + m, 1.0)):
            (stakes if n % 3 else snow_wall)(s, line(z0, a, b), 6.4 if n % 3 else 5.0, keep, out=toward)
        if g.ok(g.at(0.5, z0), 4):
            gate_arch(g.over, g.at(0.5 - m, z0), g.at(0.5 + m, z0), 13)
    elif open_front:
        if g.ok(g.at(0.5, z0), 3):
            gate_arch(g.over, g.at(0.9 / g.wide, z0), g.at(1 - 0.9 / g.wide, z0), 12.4)
    else:
        (stakes if n % 4 == 1 else snow_wall)(s, line(z0), 7.0 if n % 4 == 1 else 4.4, keep, out=toward)
    if kind != "way":  # what is open in front is closed behind, and the other way round
        if g.back > 15:
            snow_wall(s, line(zb, 0.0, 0.32), 6.3, keep, out=-toward)
            snow_wall(s, line(zb, 0.72, 1.0), 6.3, keep, out=-toward)
        elif open_front:
            (snow_wall if n % 4 == 0 else stakes)(s, line(zb), 6.3 if n % 4 == 0 else 7.4, keep, out=-toward)
        else:
            stakes(s, line(zb, 0.0, 0.24), 7.0, keep, out=-toward)
    mid = -g.deep / 2
    if kind == "wood":
        g.put(log_stack(8, 5, seed=n), 0.0 + 2.2 / g.wide, mid, 90, 2.6)
        g.put(chopping(), 0.72, mid + 3.4, 30 * n, 1.6)
        lean_to(g, mid)
    elif kind == "fish":
        g.put(fish_rack(7.0), 0.5, mid + 1, 90 if g.wide < 13 else 0, 2.4)
        g.put(goods(), 0.45, mid - 7, 180, 2)
    elif kind == "ice":
        g.put(ice_store(), 0.42, mid, 90 if g.wide < 13 else 12, 3)
    elif kind == "arms":
        g.put(arms(), 2.0 / g.wide + 0.02, mid, 90, 2.4)
        g.put(goods(), 0.6, mid - 7.5, 0, 2)
    elif kind == "hides":
        g.put(hides(), 0.46, mid + 1.5, 90 if g.wide < 13 else 8, 2.6)
        g.put(log_stack(5, 4, seed=n), 0.5, zb + 4, 0, 2.4)
    elif kind == "sledge":
        g.put(sledge(), 0.4, mid + 1, 4, 2.6)
        g.put(goods(), 0.6, zb + 4.4, 0, 2)
    else:
        covered_way(g, n)


def lean_to(g, mid):
    """A roof of lapped planks against the house, its outer edge on two bent posts, half under snow."""
    base = max(ground(*g.at(u, mid + z)) for u in (0.05, 0.6) for z in (-5, 0, 5))
    reach = min(0.62, 6.2 / g.wide)
    if not g.ok(g.at(0.3, mid), 3):
        return
    rows = 4
    for i in range(rows):
        u0, u1 = reach * i / rows, reach * (i + 1) / rows + 0.012
        y0, y1 = base + 10.4 - 2.6 * i / rows, base + 10.2 - 2.6 * (i + 1) / rows
        pts = [(*g.at(u, mid + z), y - t) for u, y in ((u0, y0), (u1, y1)) for z in (-5.6, 5.6) for t in (0, 0.34)]
        g.over.hull([(x, y, z) for x, z, y in pts], tone((ROOFS[0], ROOFS[3], WOOD)[i % 3], 0.08))
    pts = [(*g.at(u, mid + z), base + 10.5 - 2.6 * u / reach + t) for u, z, t in ((0.03, -5, 0), (0.03, 3.4, 0), (reach * 0.8, -4.4, 0), (reach * 0.7, 2.4, 0), (reach * 0.2, -3.4, 1.0), (reach * 0.5, -1, 0.95), (reach * 0.25, 1.6, 0.8))]
    g.over.hull([(x, y, z) for x, z, y in pts], SNOW)
    for z in (-4.8, 4.8):
        p, q = g.at(reach * 0.93, mid + z), g.at(reach * 0.8, mid + z)
        y = float(ground(*p))
        tube(g.s, [(p[0], y - 2, p[1], 0.42), (p[0], y + 3.4, p[1], 0.42), (q[0], base + 7.9, q[1], 0.3)], 4, BONE, 5)


def covered_way(g, n):
    """A passage from the street to what lies behind, under bent ribs and lapped boards, so nobody crosses in the wind. Stores line it."""
    count = max(3, round(g.deep / 5.2))
    zs = np.linspace(-1.6, -g.deep + 0.6, count)
    wide = min(g.wide, g.back) * 0.5 - 0.6
    rows = []
    for z in zs:
        c = g.at(0.5, z)
        d = g.at(1.0, z) - g.at(0.0, z)
        d = d / np.hypot(*d)
        ok = g.ok(c, wide)
        y = max(float(ground(*(c + d * q))) for q in (-3, 0, 3))
        half = min(wide, 6.5)
        ring = [(q * half * a, y + h) for q, a, h in ((-1, 1.0, 7.4), (-1, 0.82, 10.2), (-1, 0.42, 12.3), (0, 0, 13.0), (1, 0.42, 12.3), (1, 0.82, 10.2), (1, 1.0, 7.4))]
        rows.append((c, d, y, ring, ok))
        if ok:
            pts = [(c[0] + d[0] * x * 1.04, h + 0.3, c[1] + d[1] * x * 1.04, 0.42) for x, h in ring]
            feet = [(c[0] + d[0] * q * half * 1.02, float(ground(*(c + d * q * half))) - 2, c[1] + d[1] * q * half * 1.02, 0.5) for q in (-1, 1)]
            tube(g.over, [feet[0], *pts, feet[1]], 10, lambda i, k: IRON if i in (2, 7) else shade(BONE, 1 - 0.12 * (k % 2)), 5)
    for (c0, d0, y0, r0, ok0), (c1, d1, y1, r1, ok1) in zip(rows, rows[1:]):
        if not (ok0 and ok1):
            continue
        for k in range(6):
            col = tone((ROOFS[n % 4], shade(ROOFS[n % 4], 1.2), WOOD)[k % 3], 0.08)
            a = [np.array((c[0] + d[0] * x, h, c[1] + d[1] * x)) for c, d, r in ((c0, d0, r0), (c1, d1, r1)) for x, h in (r[k], r[k + 1])]
            mid = np.array([(c0[0] + c1[0]) / 2, (y0 + y1) / 2 + 6.5, (c0[1] + c1[1]) / 2])
            out = np.mean(a, axis=0) - mid
            out /= np.linalg.norm(out)
            g.over.hull([p + out * t for p in a for t in (0.02, 0.34)], col)
        if (n + k) % 2:
            top = [np.array((c[0] + d[0] * x, h, c[1] + d[1] * x)) for c, d, r in ((c0, d0, r0), (c1, d1, r1)) for x, h in (r[2], r[3], r[4])]
            g.over.hull([p + (0, 0.36, 0) for p in top] + [(top[1] + top[4]) / 2 + (0, 1.2, 0)], SNOW)
    for k, z in enumerate(zs[1:-1:1]):
        one = goods() if k % 2 == 0 else log_stack(3.6, 4, 1.6, k)
        g.put(one, 2.2 / g.wide if k % 2 == 0 else 1 - 1.6 / g.wide, z, 90 if k % 2 == 0 else -90, 1.2)


def corners(r, side):
    """Front and back corner of a placed house on its left (-1) or right (1) hand seen from the street: where its walls really stand."""
    if r["kind"] == "home" and "closed" in r:
        half, z0, z1 = 12.4 * r["scale"], 8.6 * r["scale"], -9.4 * r["scale"]
    elif r["kind"] == "faith":
        half, z0, z1 = r["wide"] / 2, r["deep"] / 2 - 4, -r["deep"] / 2
    else:
        half, z0, z1 = 14.1 * r["scale"], r["front"], r["front"] - 21.6 * r["scale"]
    out = []
    for z in (z0, z1):
        p = turn((side * half, 0, z), r["yaw"])
        out.append((r["at"][0] + p[0], r["at"][1] + p[2]))
    return out


def yards(kit, lots):
    """Join the rows: every two neighbours share a yard, and a row's last house keeps one beside it if the land is free."""
    land_, made, n = Town(), [], 0
    taken = {}

    def beside(p, own):
        """Is this point clear of every lot but these, and of what they need before their doors?"""
        for k, h in enumerate(lots):
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            front = (26 if h["kind"] == "shop" else 14) if k not in own else 0
            if abs(x) < h["wide"] / 2 + (1 if k not in own else -3) and -h["deep"] / 2 - 1 < z < h["deep"] / 2 + front:
                return False
        mark = land_.plan["landmark"][0]
        return np.hypot(p[0] - mark["at"][0], p[1] - mark["at"][1]) > 58 and all(np.hypot(p[0] - w["at"][0], p[1] - w["at"][1]) > 15 for w in land_.plan["walls"]) and \
            all(np.hypot(p[0] - w["at"][0], p[1] - w["at"][1]) > 46 for w in land_.plan["gates"]) and np.hypot(*(np.array(p) - land_.middle)) > 60
    for i, (a, b) in enumerate(zip(lots, lots[1:])):
        d, bend = np.hypot(a["at"][0] - b["at"][0], a["at"][1] - b["at"][1]), abs((a["yaw"] - b["yaw"] + 180) % 360 - 180)
        if d > 76 or bend > 26:
            continue
        x, _, _ = turn((b["at"][0] - a["at"][0], 0, b["at"][1] - a["at"][1]), -a["yaw"])
        left, right = (i, i + 1) if x > 0 else (i + 1, i)
        g = Gap(corners(lots[left], 1), corners(lots[right], -1), land_.off_road)
        taken[left, 1] = taken[right, -1] = True
        kind = KINDS[(n * 3 + (n // 7)) % 7]
        fall = np.ptp([ground(*g.at(0.5, z)) for z in np.linspace(0, -g.deep, 7)])
        if kind == "way" and (g.wide < 9 or g.wide > 18 or fall > 4.5):
            kind = "arms" if n % 2 else "wood"
        fill_gap(g, kind, n)
        made.append(g)
        n += 1
    for i, r in enumerate(lots):
        for side_ in (-1, 1):
            if (i, side_) in taken or r["kind"] == "faith":
                continue
            c = corners(r, side_)
            long = 9.5
            g = Gap(c, None, land_.off_road, long) if side_ > 0 else None
            if side_ < 0:
                n_ = (np.array(c[0]) - np.array(c[1])) / np.hypot(*(np.array(c[0]) - np.array(c[1])))
                e = np.array([-n_[1], n_[0]]) * long
                g = Gap([np.array(p) + e for p in c], c, land_.off_road, long)
            far = [g.at(u, -t * g.deep) for u in ((0.4, 1.0) if side_ > 0 else (0.0, 0.6)) for t in (0.02, 0.5, 0.98)]
            level = np.ptp([ground(*p) for p in far])
            if not all(beside(p, (i,)) and land_.off_road(p) > 1.5 for p in far) or level > 9:
                continue
            u0, u1 = (0.0, 1.0) if side_ > 0 else (1.0, 0.0)
            back = [g.at(u0, -g.deep + 1.6), g.at(u1, -g.deep + 1.6), g.at(u1, -g.deep * 0.45)]
            (stakes if n % 2 else snow_wall)(g.s, back, 6.8 if n % 2 else 6.3, lambda p: land_.off_road(p) > 1, out=1 if side_ > 0 else -1)
            one, u = ((log_stack(7, 5, seed=n), 2.0), (hides(), 4.2), (sledge(), 3.6), (fish_rack(6), 3.4), (ice_store(), 4.4), (arms(), 2.2))[n % 6]
            g.put(one, u / long if side_ > 0 else 1 - u / long, -g.deep * 0.5, 90 * side_ if n % 6 != 2 else 6, 2.2)
            g.put(goods(), 0.7 if side_ > 0 else 0.3, -g.deep + 5, 0, 1.6)
            made.append(g)
            n += 1
    count = lambda q: sum(len(t) - 2 for t in q.faces)  # noqa: E731
    middle = lambda q: np.mean(q.verts, axis=0)  # noqa: E731
    for part, solid in (("YARD", True), ("OVER", False)):
        joined = []
        for q in (getattr(g, "s" if solid else "over") for g in made):
            if not q.faces:
                continue
            host = min((j for j in joined if count(j) + count(q) < 9300), key=lambda j: np.hypot(*(middle(j) - middle(q))[[0, 2]]), default=None)
            if host is None or np.hypot(*(middle(host) - middle(q))[[0, 2]]) > (95 if solid else 240):
                joined.append(Shape().add(q))
            else:
                host.add(q)
        for k, q in enumerate(joined):
            m = middle(q)
            o = np.array([round(m[0]), round(float(ground(m[0], m[2])), 1), round(m[2])], float)
            kit.mesh(f"FH_{part}_{k + 1}", moved(q, o), solid=solid)
            kit.place(f"FH_{part}_{k + 1}", o[0], o[2], 0, y=o[1])
        print("YARDS", part, len(joined), [count(q) for q in joined], flush=True)


def views(kit, a):
    a["Inn"].look("inn", (-14, 7, 40), (0, 14, 0))
    a["Inn"].look("inn_room", (13, 12, -3), (-9, 7, -22))
    a["Inn"].look("inn_up", (-9, 23.5, -16.5), (10, 19, -23))
    a["Tavern"].look("tavern", (16, 7, 42), (0, 14, 0))
    a["Tavern"].look("tavern_room", (-14, 12, -3), (6, 5, -22))
    for name in ("Weapons", "Armour", "Potions", "Food", "Maps", "Trinkets"):
        a[name].look(f"shop_{name.lower()}", (4, 5, 25), (0, 10, -4))
    for name in ("Smith", "Carpenter", "Mason", "Tanner", "Potter", "Weaver", "Storehouse", "Stables", "Granary"):
        a[name].look(name.lower(), (-4, 6, 29), (0, 11, -4))
    a["Shrine"].look("shrine", (12, 7, 46), (0, 20, 0))
    a["Shrine"].look("shrine_room", (3, 7, 17), (0, 9, -12))
    for name in ("Guard house", "Barracks", "Armoury"):
        a[name].look(name.lower().replace(" ", "_"), (12, 6, 30), (0, 15, 0))
    a["Barracks"].look("barracks_room", (10.5, 11, -2.4), (-4, 3, -17))
    a["open", 0].look("home_open", (-12, 6, 28), (0, 12, 0))
    a["open", 0].look("home_room", (10.5, 10, -2.6), (-3, 4, -16))
    for n in range(6):
        a["home", n].look(f"home_{n}", (-15, 7, 38), (0, 11, 0))
    s = [a["home", n].r for n in range(3)]
    a["Inn"].look("inn_stair", (2, 9, -5), (-15, 7, -16))
    kit.view("row", (s[1]["at"][0] + 80, s[1]["floor"] + 40, s[1]["at"][1] + 50), (s[1]["at"][0], s[1]["floor"] + 8, s[1]["at"][1]))
    kit.view("air", (-736, 700, -3830), (-740, 480, -4190))
    kit.view("air_east", (-380, 580, -4000), (-600, 450, -4110))


if __name__ == "__main__":
    main()
