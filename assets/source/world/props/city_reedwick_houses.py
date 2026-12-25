"""Reedwick's houses: twenty homes, six shops, five crafts, four stores, the inn, the shrine and the guard house, on decks in the marsh.

What bends here is still water. It stands on edge, so it serves as walls and windows, and the lamps burn under the floors, so every
deck is lit from below. Decks stand on heron legs; roofs are leaves, snail shells, reed vaults, lily pads and folded wings.

Leaf and vault houses, shops, crafts, stores, the inn and the guard house share one open shell of separate walls, scaled to the lot; what
tells them apart is the roof, the front and what stands inside. Snail, lily and heron homes are closed.

Small stories, each once or twice in the village: a rod that fishes in a house wall, a skiff afloat over a storehouse, a heron's stockings on
the line, a frog asleep on a roof, a hammer and a saw at work alone, and a teapot over the inn's porch. Fine curls of light mark what moves itself.
The ground meshes lay stones, reeds and flowers round every house; they are shaped to the land, so they are made anew when the plan changes.

Local axes: the middle of a lot is x = z = 0, +Z faces the court, y = 0 is the floor. Where they stand comes from continent/reedwick.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from town_wayhaven import lathe, shade
from city_wayhaven_trades import cut_box, disc, plate, slab, tone

P = TOWNS["reedwick"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
SAGE, STRAW, MIST, CLAY = P["WALLS"]
FERN, MOSS, TEAL, PLUM = P["ROOFS"]
PINK, BLUSH = P["ACCENT"]
WATER = shade(TEAL, 1.3)  # still water on edge, and the lighter bands in it
RIPPLE, FOAM = shade(TEAL, 1.65), shade(PALE, 1.08)
GLASS = 0xD9A85A  # lamplight behind a small pane: a flat colour, not Neon
W, FZ, BZ, H = 11.6, 5.0, -9.6, 14.2  # the shell: side walls at +-W, front line, back wall, height of a wall
DZ, DX = 10.8, 13.7  # half the deck
RUN, RISE = 1.5, 1.0
rng = np.random.default_rng(88)
GROUNDS = 2  # the stones and reeds round all the lots are cut into this many meshes


# ---------------------------------------------------------------- builders for grown shapes
def sheet(s, grid, thick, color, under=None):
    """A curved skin through a grid of points, for leaves, pads, wings and water. Its face is on the side of (along i) x (along j).
    color is one value or a function of the cell (i, j)."""
    g = np.array(grid, float)
    n, m = g.shape[:2]
    normal = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
    size = np.linalg.norm(normal, axis=2, keepdims=True)
    normal = np.where(size > 1e-6, normal / np.maximum(size, 1e-6), (0, 1, 0))
    points = np.concatenate([g.reshape(-1, 3), (g - normal * thick).reshape(-1, 3)])
    pick, k = color if callable(color) else lambda i, j: color, n * m
    faces, colors = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
            top = pick(i, j)
            low = under or shade(top, 0.72)
            faces += [(a, b, c), (a, c, d), (c + k, b + k, a + k), (d + k, c + k, a + k)]
            colors += [top, top, low, low]
    edge = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    for (i, j), (p, q) in zip(edge, edge[1:] + edge[:1]):
        a, b = i * m + j, p * m + q
        faces += [(a, b, b + k), (a, b + k, a + k)]
        colors += [shade(pick(min(i, n - 2), min(j, m - 2)), 0.86)] * 2
    return s.poly(points, faces, colors)


def loft(s, rings, color):
    """A closed solid through rings of points that run counter-clockwise seen from the end it grows towards."""
    n, m = len(rings), len(rings[0])
    pick = color if callable(color) else lambda i, k: color
    faces, colors = [], []
    for i in range(n - 1):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            faces.append((a, b, b + m, a + m))
            colors.append(pick(i, k))
    faces += [tuple(range(m - 1, -1, -1)), tuple(range((n - 1) * m, n * m))]
    return s.poly([p for r in rings for p in r], faces, colors + [pick(0, 0), pick(n - 2, 0)])


def tube(s, path, radii, color, sides=5, squash=1.0):
    """A reed, leg, horn or shell whorl: round, along a bent path. squash flattens it upwards."""
    path = np.array(path, float)
    ahead = np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    u = np.cross(ahead[0], (0, 1, 0) if abs(ahead[0][1]) < 0.9 else (1, 0, 0))
    rings = []
    for p, t, r in zip(path, ahead, np.broadcast_to(radii, len(path))):
        u = u - t * np.dot(u, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        rings.append([p + (u * math.cos(a) + v * math.sin(a)) * (1, squash, 1) * r for a in (2 * math.pi * k / sides for k in range(sides))])
    return loft(s, rings, color)


def loop(s, points, r, color, normal, sides=4):
    """A closed ring of rod through points that lie in one plane, for frames and rims."""
    p, normal = np.array(points, float), np.array(normal, float)
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    n, verts, faces, colors = len(p), [], [], []
    for i in range(n):
        u = np.cross(normal, ahead[i])
        for k in range(sides):
            a = 2 * math.pi * (k + 0.5) / sides
            verts.append(p[i] + (u * math.cos(a) + normal * math.sin(a)) * r)
            j, q = (i + 1) % n, (k + 1) % sides
            faces.append((i * sides + k, i * sides + q, j * sides + q, j * sides + k))
            colors.append(color(i, k) if callable(color) else color)
    return s.poly(verts, faces, colors)


def ball(s, at, r, color, sides=10, rings=5, tall=1.0):
    return lathe(s, at, [(r * math.sin(math.pi * k / rings), -r * tall * math.cos(math.pi * k / rings)) for k in range(rings + 1)], color, sides)


def worn(s, x, y, z, color, c=0.16):
    """A board or stone whose upper edges are worn round."""
    return s.hull([(a, b, d) for a in x for b in (y[0], y[1] - c) for d in z] + [(a, y[1], d) for a in (x[0] + c, x[1] - c) for d in (z[0] + c, z[1] - c)], color)


def peg(s, at, out, r=0.17, color=METAL):
    """The head of a peg: a small point standing off a face."""
    at, out = np.array(at, float), np.array(out, float)
    u = np.cross((0, 1, 0) if abs(out[1]) < 0.9 else (0, 0, 1), out)
    v = np.cross(out, u)
    return s.poly([at + u * r, at + v * r, at - u * r, at - v * r, at + out * r * 0.9], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [shade(color, k) for k in (1, 1.12, 0.94, 0.86)])


def fish(s, path, size, color, belly):
    """A carp along a bent path from tail to nose; deep and narrow."""
    one, path = Shape(), np.array(path, float)
    t = np.linspace(0, 1, len(path))
    r = size * np.interp(t, (0, 0.12, 0.35, 0.65, 0.88, 1), (0.16, 0.3, 0.8, 1, 0.72, 0.2))
    tube(one, path - path.mean(0), r, lambda i, k: belly if k in (6, 7, 8) else tone(shade(color, 1.12 if (i + k) % 2 else 0.95), 0.03), 10)
    a, d = one.verts[0], path[0] - path[1]
    a, d = path[0] - path.mean(0), d / np.linalg.norm(d)
    for q in (-1, 1):  # tail
        one.hull([a + d * u + np.array((w, q * v, 0)) for u, v in ((-0.3, 0), (0.7 * size, 0.2 * size), (1.9 * size, 1.5 * size), (1.3 * size, 0.5 * size)) for w in (-0.1, 0.1)], shade(color, 1.25))
    top = path[len(path) // 2] - path.mean(0)
    one.hull([top + np.array(v) * size for v in ((-0.08, 0.8, -1), (0.08, 0.8, -1), (0, 1.7, -0.7), (0, 1.5, 0.1), (-0.08, 0.7, 0.9), (0.08, 0.7, 0.9))], shade(color, 1.25))
    head = path[-2] - path.mean(0)
    for q in (-1, 1):
        ball(one, head + np.array((q * 0.62, 0.18, 0)) * size, 0.2 * size, lambda i, k: (FOAM, FOOT)[i > 1], 6, 4)
        one.hull([head + np.array((q * w, h, l)) * size for w, h, l in ((0.7, -0.3, -0.5), (1.3, -0.8, -1.5), (0.8, -0.8, -1.4), (0.75, -0.6, -0.5))], shade(color, 1.3))
    one.verts = [(v[0] * 0.72, v[1], v[2]) for v in one.verts]
    return s.add(one, path.mean(0))


def reed(s, a, b, c, thick, color=PALE, tip=METAL, sides=5, n=6):
    """A rib bent through three points, thick at its foot and fine at its tip."""
    a, b, c = (np.array(p, float) for p in (a, b, c))
    t = np.linspace(0, 1, n)[:, None]
    return tube(s, (1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t ** 2 * c, thick / 2 * (1 - 0.82 * t[:, 0] ** 1.6), lambda i, k: tip if i == n - 2 else shade(color, 1 - 0.05 * (k % 2)), sides)


def staves(s, x, y, z, color, n, rise=0.32, spread=0.08):
    """Upright boards on a wall that faces +Z at z. No two stand out alike. Their ends are left open, under a rail or a beam."""
    cuts = np.linspace(*x, n + 1) + np.array([0, *rng.uniform(-0.14, 0.14, n - 1), 0]) * (x[1] - x[0]) / n
    for a, b in zip(cuts, cuts[1:]):
        q, c = z + rise * rng.uniform(0.4, 1), tone(color, spread)
        a, b, e = a + 0.06, b - 0.06, 0.16
        s.poly([(a, y[0], z), (a + e, y[0], q), (b - e, y[0], q), (b, y[0], z), (a, y[1], z), (a + e, y[1], q), (b - e, y[1], q), (b, y[1], z)],
               [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], [shade(c, 0.94), c, shade(c, 0.88)])
    return s


def leg(s, x, z, down=-20, bow=1.3, thick=1.5):
    """A heron's leg: it bends back at the knee, and goes deep, for a lot on a slope."""
    d = np.array((x, z)) / max(math.hypot(x, z), 1)
    return tube(s, [(x + d[0] * bow * q, y, z + d[1] * bow * q) for q, y in ((0, -0.9), (0.95, -3.7), (1.05, -4.4), (0.5, -6.2), (0, down))],
                np.array((0.85, 0.58, 0.9, 0.5, 0.62)) * thick, lambda i, k: (shade(PALE, 0.86), METAL, METAL, FOOT)[i], 5)


def restyle(shape, pairs, scale=1.0):
    """Another town's plain object in Reedwick's colours."""
    out, keys = Shape(), np.array([[k >> 16 & 255, k >> 8 & 255, k & 255] for k in pairs])
    for c in shape.colors:
        rgb = np.array([c >> 16 & 255, c >> 8 & 255, c & 255])
        near = int(np.abs(keys - rgb).sum(1).argmin())
        out.colors.append(shade(list(pairs.values())[near], rgb.sum() / keys[near].sum()))
    out.verts, out.faces = [tuple(np.array(v) * scale) for v in shape.verts], shape.faces
    return out


def ringed(s, at, r, h, c, band=METAL):
    """A cask bound with copper."""
    return lathe(s, at, [(0.8 * r, 0), (r, 0.3 * h), (1.04 * r, 0.34 * h), (1.04 * r, 0.46 * h), (r, 0.5 * h), (0.8 * r, h)], lambda i, k: band if i in (1, 2, 3) else tone(c, 0.05), 8)


def jar(s, at, r, c):
    return lathe(s, at, [(0.45 * r, 0), (0.95 * r, 0.7 * r), (r, 1.3 * r), (0.5 * r, 2 * r), (0.66 * r, 2.3 * r)], lambda i, k: (c, shade(c, 1.12), shade(c, 0.95), PALE)[i], 6)


# ---------------------------------------------------------------- decks, steps and the light under them
def rail(s, x, z0, z1):
    for z in (z0, z1):
        tube(s, [(x, -0.6, z), (x, 3.5, z)], (0.4, 0.22), PALE, 5)
        ball(s, (x, 3.9, z), 0.36, METAL, 4, 3)
    for a, b in ((3.4, 2.9), (1.9, 1.6)):
        tube(s, [(x, a, z0 - 0.7), (x, b, (z0 + z1) / 2), (x, a, z1 + 0.7)], 0.16, METAL, 3)
    return s


def deck():
    s = Shape()
    slab(s, (-DX + 0.5, DX - 0.5), (-1.5, -0.42), (-DZ + 0.4, DZ - 0.4), FOOT)
    z = -DZ + 0.15
    for k, wide in enumerate(np.array((1, 1.2, 0.85, 1.1, 0.95, 1.25, 0.9, 1.05)) * 21.3 / 8.3):  # boards, no two cut alike
        a, b = rng.uniform(-0.3, 0.12, 2)
        x = (-DX + 0.1 - a, DX - 0.1 + b)
        worn(s, x, (-0.6, 0), (z + 0.05, z + wide - 0.05), tone((WOOD, shade(WOOD, 1.2), shade(WOOD, 1.08))[k % 3], 0.06), 0.13)
        if z > 0:
            for e in (x[0] + 0.7, x[1] - 0.7):
                peg(s, (e, -0.01, z + wide / 2), (0, 1, 0))
        z += wide
    for z in (-DZ + 0.12, DZ - 0.12):  # a log along each edge, bound with copper
        tube(s, [(x, -0.95, z) for x in (-DX + 0.2, -DX + 1.2, DX - 1.2, DX - 0.2)], (0.3, 0.45, 0.45, 0.3), lambda i, k: tone(PALE, 0.03), 5)
        for x in (-9.4, 9.4) if z > 0 else ():
            tube(s, [(x - 0.35, -0.95, z), (x + 0.35, -0.95, z)], 0.58, METAL, 5)
    for x, z in ((-12, -8.7), (12, -8.7), (-12, 8.7), (12, 8.7), (-12, 0), (12, 0)):
        leg(s, x, z, bow=1.1)
    for x in (-DX + 0.4, DX - 0.4):
        rail(s, x, 6.6, 9.6)
    return s


def deck_round():
    """A lily pad of boards for the round homes, with a small pad beside it for the household's water jar and reeds."""
    s = Shape()
    lathe(s, (0, 0, 0), [(10.4, -1.5), (11.5, -1.2), (11.7, -0.5), (11.2, -0.35)], lambda i, k: (FOOT, tone(PALE, 0.03), FOOT)[i], 18)
    for k in range(18):
        a, b = 2 * math.pi * k / 18 + 0.01, 2 * math.pi * (k + 1) / 18 - 0.01
        s.hull([(math.sin(t) * r, y, math.cos(t) * r) for t in (a, b) for r in (1, 11.5 + 0.25 * (k % 2)) for y in (-0.6, 0)], tone((WOOD, shade(WOOD, 1.18))[k % 2], 0.05))
    worn(s, (-5.5, 5.5), (-0.9, 0.06), (8.7, 11.44), shade(WOOD, 1.3))  # the landing before the steps
    for k in range(6):
        a = math.radians(30 + 60 * k)
        leg(s, math.sin(a) * 9.6, math.cos(a) * 9.6)
    x, z = -10.6, 7.4  # the small pad
    pad(s, (x, -0.95, z), 3.3, 200, MOSS, shade(MOSS, 1.35), bands=(0.05, 0.62, 1), count=15)
    lathe(s, (x, -0.95, z), [(0.6, -1.6), (2.2, -0.55)], shade(MOSS, 0.7), 9)
    leg(s, x, z, bow=0.6, thick=1.1)
    jar(s, (x - 0.9, -0.76, z + 0.7), 1.0, CLAY)
    for a, b, h in ((0.8, -0.9, 7), (1.4, 0.2, 5.4), (0.2, -1.5, 6)):
        reed(s, (x + a, -0.8, z + b), (x + a * 1.2, h / 2, z + b * 1.1), (x + a * 1.9, h, z + b * 1.5), 0.42, MOSS, MOSS, 3, 5)
        tube(s, [(x + a * 1.55, h * 0.8, z + b * 1.35), (x + a * 1.62, h * 0.84, z + b * 1.38), (x + a * 1.8, h * 0.95, z + b * 1.46), (x + a * 1.86, h, z + b * 1.5)], (0.12, 0.3, 0.3, 0.1), WOOD, 6)
    return s


def steps(count, wide=10.5):
    """A flight of heavy boards down from y = 0 towards +Z, bound along both sides. It runs on into the ground."""
    s = Shape()
    for k in range(count):
        y, z = -RISE * (k + 1), RUN * k
        d = rng.uniform(0, 0.22, 2)
        worn(s, (-wide / 2 - d[0], wide / 2 + d[1]), (y - 1.6, y), (z + 0.02, z + RUN + 0.1), tone((WOOD, shade(WOOD, 1.2))[k % 2], 0.06), 0.14)
    for x in (-wide / 2 - 0.35, wide / 2 + 0.35):  # logs for strings, their heads cut round
        tube(s, [(x, 0.5, -0.1), (x, -0.1, 0.5), (x, -RISE * count * 0.5, RUN * count * 0.5), (x, -RISE * count + 0.1, RUN * count + 0.2)], (0.3, 0.52, 0.5, 0.46), lambda i, k: METAL if i == 0 else shade(PALE, 0.8), 7)
        slab(s, (x - 0.22, x + 0.22), (-RISE * count - 2, -RISE), (0.2, RUN * 1.2), FOOT)
    return s


def under_light():
    """The lamps under a floor: a thin ring of light below the boards, lanterns hung from it, and gratings the light comes up through."""
    s = Shape()
    loop(s, [(math.sin(a) * 10.8, -2, math.cos(a) * 10.8) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], 0.2, WARM, (0, 1, 0), 3)
    for x, z in ((-7.6, 7.6), (7.6, 7.6), (-8.4, -5.4), (8.4, -5.4)):
        lathe(s, (x, 0, z), [(0.1, -4.2), (0.95, -2.9), (0.2, -1.6)], lambda i, k: shade(LIGHT, (0.95, 1.05)[i]), 4)
    for x in (-7, 7):
        for k in range(2):
            slab(s, (x - 1.2 + k * 1.3, x - 0.2 + k * 1.3), (-0.2, 0.05), (7.2, 8.6), WARM)
    return s


# ---------------------------------------------------------------- the open shell
def side(color):
    """The same on both faces, so one mesh serves both ends. A leaf of still water is set in it."""
    s, mid = Shape(), (BZ + FZ) / 2
    slab(s, (-0.35, 0.35), (0.02, H), (BZ, FZ), shade(color, 0.82))
    for f in (-1, 1):
        one = Shape()
        a, b = (-FZ + 0.4, -BZ - 0.1) if f > 0 else (BZ + 0.1, FZ - 0.4)
        c = -f * mid
        staves(one, (a, c - 2.4), (3.4, 13.2), 0.35, color, 3)
        staves(one, (c + 2.4, b), (3.4, 13.2), 0.35, color, 3)
        staves(one, (a, b), (0.6, 3.4), 0.35, shade(color, 0.88), 4)
        s.add(one, yaw=90 * f)
    slab(s, (-0.8, 0.8), (3.2, 3.7), (BZ + 0.1, FZ - 0.2), METAL)
    slab(s, (-0.6, 0.6), (13, H + 1.1), (BZ + 0.14, FZ - 0.1), PALE)
    ring = [(0, 13), (1.7, 11.5), (2.7, 9.4), (2.6, 7), (1.5, 4.8), (0, 3.9), (-1.5, 4.8), (-2.6, 7), (-2.7, 9.4), (-1.7, 11.5)]
    s.hull([(x * w, 8.4 + (y - 8.4) * g, mid + z * g) for z, y in ring for x in (-1, 1) for g, w in ((1, 0.55), (0.45, 0.85))], WATER)
    for x in (-1, 1):
        loop(s, [(x * 0.62, y, mid + z) for z, y in ring], 0.34, lambda i, k: shade(PALE, 1 - 0.05 * (k % 2)), (1, 0, 0), 3)
        for z in (BZ + 1.2, FZ - 1.2):
            peg(s, (x * 0.8, 3.45, z), (x, 0, 0))
    horn = [(0, -2, FZ + 0.5), (0, 2.6, FZ + 1.05), (0, 7, FZ + 1.3), (0, 11.4, FZ + 0.9), (0, 15, FZ + 1.3), (0, 18.6, FZ + 2.8), (0, 21.8, FZ + 5)]
    tube(s, horn, (1.25, 1.12, 1.2, 1.02, 0.86, 0.55, 0.06), lambda i, k: METAL if i == 5 else shade(PALE, 1 - 0.04 * (k % 2)), 6)
    for (x, y, z), r in zip((horn[1], horn[3]), (1.24, 1.13)):  # copper bands
        tube(s, [(x, y - 0.35, z - 0.04), (x, y, z), (x, y + 0.35, z + 0.04)], (r + 0.02, r + 0.1, r), METAL, 6)
    return tube(s, [(0, -2, BZ - 0.1), (0, 8, BZ - 0.7), (0, 15, BZ - 0.4), (0, 18.5, BZ - 1.0)], (1.1, 1.0, 0.7, 0.08), lambda i, k: METAL if i == 2 else PALE, 5)


def back():
    """Two panels of staves with a gap that standing water fills."""
    s = Shape()
    for q in (-1, 1):
        x = sorted((q * 4.6, q * (W - 0.4)))
        slab(s, x, (0.02, H), (BZ - 0.3, BZ + 0.3), shade(SAGE, 0.82))
        for f in (-1, 1):
            one = Shape()
            staves(one, [v * f for v in x][::f], (0.1, 13.2), f * BZ + 0.3, SAGE, 3)
            s.add(one, yaw=0 if f > 0 else 180)
        tube(s, [(q * 4.7, y, BZ) for y in (0.02, 3, 11, H - 0.1)], (0.95, 0.78, 0.76, 0.95), lambda i, k: shade(PALE, 1 - 0.04 * (k % 2)), 6)
        for f in (-1, 1):
            for x_ in (6.3, 9.8):
                peg(s, (q * x_, 3.45, BZ + f * 0.75), (0, 0, f))
                peg(s, (q * x_, 14, BZ + f * 0.65), (0, 0, f), 0.24)
        slab(s, sorted((q * 5.1, q * (W - 0.6))), (3.2, 3.7), (BZ - 0.75, BZ + 0.75), METAL)
    slab(s, (-W + 0.7, W - 0.7), (13, H + 1), (BZ - 0.65, BZ + 0.65), PALE)
    return slab(s, (-W + 0.7, W - 0.7), (0.02, 0.8), (BZ - 0.7, BZ + 0.7), FOOT)


def waves(x, rows):
    """Heights of the bands in a sheet of standing water: they swing a little, and so do its two faces."""
    return [(y + 0.42 * math.sin(x * 0.75 + 1.1 * k) * (0 < k < len(rows) - 1), 0.2 * math.sin(x * 0.8 + y * 0.6)) for k, y in enumerate(rows)]


def water():
    """A pane of still water 9 wide and 12 high that stands by itself, with a small crest along its top. Origin at the middle of its foot."""
    s, rows = Shape(), (0, 3.4, 4.1, 8.3, 8.8, 11.5, 12.3)
    grid = [[(x, y, d + (0.45 if y > 12 else 0)) for y, d in waves(x, rows)] for x in np.linspace(-4.5, 4.5, 6)]
    return sheet(s, grid, 0.35, lambda i, j: (shade(WATER, 0.9), RIPPLE, WATER, RIPPLE, shade(WATER, 1.08), FOAM)[j], shade(WATER, 0.94))


def lintel():
    """An arched beam over the front, on brackets, with drops hung from it. It and the walls are apart, so the way in stays open."""
    s = Shape()
    xs = np.linspace(-W + 0.7, W - 0.7, 6)
    for a, b in zip(xs, xs[1:]):
        s.hull([(x, y + q, z) for x in (a, b) for y, q in ((12.3, 1 - (x / W) ** 2), (H + 0.9, 1.2 - (x / W) ** 2)) for z in (FZ - 0.5, FZ + 0.5)], tone(WOOD, 0.08))
        x = (a + b) / 2
        peg(s, (x, 14.6 - (x / W) ** 2, FZ + 0.5), (0, 0, 1), 0.26)
    for y, r, c in ((12.4, 0.62, PALE), (H + 0.95, 0.4, METAL)):  # rounded logs under and over it
        tube(s, [(x, y + 1.05 * (1 - (x / W) ** 2), FZ) for x in np.linspace(-W + 0.75, W - 0.75, 6)], r, c, 4)
    for q in (-1, 1):
        for x, z in ((5.6, FZ + 1), (9.4, FZ + 1)):  # drops of glazed clay on threads
            y = 12.3 + 1.05 * (1 - (x / W) ** 2)
            s.beam((q * x, y, z), (q * x, y - 1.2, z), 0.09, METAL, 3)
            lathe(s, (q * x, y - 2.0, z), [(0.05, 0), (0.36, 0.45), (0.05, 1)], (PINK, RIPPLE)[x > 7], 5)
        s.hull([(q * x, y, FZ + w) for x, y in ((10.8, 9), (10.8, 12.6), (7.6, 12.9), (9.6, 11.8)) for w in (-0.3, 0.3)], PALE)
    return s


def front():
    """Half of a home's front, alike on both faces: a low wall, and water standing in the frame above it. Its middle is its origin."""
    s = Shape()
    for x in (-3.0, 3.0):
        tube(s, [(x, y, 0) for y in (0.02, 1.6, 10, 12.6)], (0.62, 0.48, 0.42, 0.52), lambda i, k: shade(PALE, 1 - 0.04 * (k % 2)), 6)
    lathe(s, (-1.5, 3.5, 0.5), [(0.22, 0), (0.42, 0.45), (0.3, 0.8), (0.4, 0.95)], CLAY, 7)  # a pot in flower, and a cup, on the sill
    for x, y, z in ((-1.75, 1.45, 0.5), (-1.3, 1.75, 0.65), (-1.45, 1.3, 0.8)):
        ball(s, (x, 3.5 + y, z), 0.26, PINK, 5, 3)
    lathe(s, (1.5, 3.5, 0.55), [(0.2, 0), (0.32, 0.55), (0.25, 0.5)], MIST, 6)
    for x in (-2.2, -0.7, 0.7, 2.2):
        peg(s, (x, 3.25, 0.85), (0, 0, 1), 0.15)
    slab(s, (-2.7, 2.7), (0.02, 3), (-0.35, 0.35), shade(CLAY, 0.85))
    for f in (0, 180):
        one = Shape()
        staves(one, (-2.65, 2.65), (0.1, 3.1), 0.35, CLAY, 3)
        s.add(one, yaw=f)
    slab(s, (-2.7, 2.7), (3, 3.5), (-0.85, 0.85), METAL)
    slab(s, (-2.7, 2.7), (3.4, 12.5), (-0.14, 0.14), WATER)
    for x, y, c in ((1.1, 6.2, RIPPLE),):
        s.hull([(x + a * 1.5, y + b * 0.4, z) for a, b in disc(1, sides=5) for z in (-0.24, 0.24)], c)
    reed(s, (-1.4, 3.4, 0), (-0.4, 8, 0), (1.7, 12.4, 0), 1.0, MOSS, MOSS, 3, 4)
    return s


def door():
    """One of two leaves, hung at its origin and reaching along +X; alike on both faces."""
    s = Shape()
    slab(s, (0.1, 3.9), (0.15, 11.8), (-0.25, 0.25), PINK)
    for x in (1.1, 2.9):
        slab(s, (x - 0.7, x + 0.7), (4.4, 11), (-0.36, 0.36), BLUSH)
    slab(s, (0.14, 3.86), (3, 3.6), (-0.42, 0.42), METAL)
    slab(s, (0.14, 3.2), (10.1, 10.6), (-0.42, 0.42), METAL)
    for x in (0.7, 1.7, 2.7):
        for f in (-1, 1):
            peg(s, (x, 3.3, f * 0.42), (0, 0, f), 0.15)
            peg(s, (x, 10.35, f * 0.42), (0, 0, f), 0.15)
    return s.hull([(3.3 + a, 6.2 + b, c) for a, b in ((0, -0.7), (0.4, 0), (0, 0.7), (-0.4, 0)) for c in (-0.6, 0.6)], METAL)


# ---------------------------------------------------------------- roofs of the shell; y = 0 is the wall top
def gable(s, z, face, outline, frame=PALE, reeds=True):
    """The end of a roof: water standing in its frame. outline runs over the top from one foot to the other; the feet are level."""
    half, low, high = outline[0][0], outline[0][1], max(y for _, y in outline)
    plate(s, outline, (z - 0.2, z + 0.2), WATER)
    plate(s, [(-half * 0.3 + a * 1.9, low + (high - low) * 0.36 + b * 0.55) for a, b in disc(1, sides=6)], (z - 0.3, z + 0.3), RIPPLE)
    for x in (-0.5, 0, 0.5) if reeds else ():
        reed(s, (x * half * 1.1, low, z + face * 0.2), (x * half, (low + high) / 2, z + face * 0.35), (x * half * 0.35, high - 0.4 - abs(x) * 1.4, z + face * 0.2), 0.75, frame, frame, 3, 3)
    return slab(s, (-half, half), (low - 0.5, low + 0.4), (z - 0.5, z + 0.5), frame)


PROFILE = ((1.07, 0.15), (0.97, 0.0), (0.84, 0.18), (0.62, 0.56), (0.38, 0.83), (0.19, 0.95), (0, 1))


def pointed(half, low, high):
    return [(half * x, low + (high - low) * y) for x, y in ((1, 0), (0.9, 0.24), (0.72, 0.52), (0.42, 0.82), (0, 1), (-0.42, 0.82), (-0.72, 0.52), (-0.9, 0.24), (-1, 0))]


def leaf_line(z):
    """Half width, eave and ridge of the leaf roof at a depth. It sags in the middle and sweeps up at both ends."""
    at = (-10.9, -9.4, -4, 1, 5, 7.6, 9.3, 10.3)
    return [np.interp(z, at, v) for v in ((8.6, 12.2, 12.9, 13, 12.6, 9.4, 5.2, 0.5), (2.6, 0.6, -0.1, 0, 0.8, 5, 10, 16.4), (11.6, 10, 8.6, 9, 11, 13.2, 15, 17))]


def leaf(color, second, trim=PALE):
    """Two broad leaves, one laid over the other, pleated between their veins, their stem sweeping up over the door."""
    s = Shape()

    def skin(z0, z1, count, wide, up, c, flick):
        grid = []
        for k, z in enumerate(np.linspace(z0, z1, count)):
            half, eave, ridge = leaf_line(z)
            fold = 0.24 * (k % 2)
            line = [(half * wide * x, eave + up + fold * (1 if n else -1) + (ridge - eave) * (y if wide == 1 else 1 - (1 - y) * flick)) for n, (x, y) in enumerate(PROFILE)]
            grid.append([(x, y, z) for x, y in line] + [(-x, y, z) for x, y in line[-2::-1]])
        return sheet(s, [row[::-1] for row in grid], 0.45, lambda i, j: tone(shade(c, (1.1 if i % 2 else 0.94) * (1.05 if min(j, 11 - j) % 3 == 0 else 1)), 0.05))
    skin(-10.9, 10.3, 12, 1, 0, color, 1)
    skin(-10.3, 5.6, 6, 0.66, 1.0, second, 0.6)
    stem = [(0, leaf_line(z)[2] + 0.2 + up, z) for z, up in ((-10.6, 3.6), (-11.0, 2.3), (-9.8, 1.0), (-7, 1), (-4, 1), (-1, 1), (2, 1), (5.4, 0.9), (8, 0.5), (9.6, 0.5), (10.6, 2.2), (10.4, 3.9), (9.4, 5.2), (8.6, 4.8))]
    tube(s, stem, (0.08, 0.3, 0.5, 0.6, 0.66, 0.66, 0.66, 0.66, 0.6, 0.54, 0.46, 0.34, 0.24, 0.1), lambda i, k: METAL if i < 2 or i > 8 else trim, 6)
    for q in (-1, 1):  # the vein along each edge, and those that branch from the stem
        tube(s, [(q * leaf_line(z)[0] * 0.97, leaf_line(z)[1] + 0.12, z) for z in (-10.6, -7, -1, 5, 7.6, 9.3, 10.1)], 0.3, trim, 4)
        for z in (-8.6, -4.4, -0.2, 4):
            pts = []
            for n in (4, 3, 2):
                w = z + (5 - n) * 0.7
                half, eave, ridge = leaf_line(w)
                pts.append((q * half * PROFILE[n][0], eave + (ridge - eave) * PROFILE[n][1] + 0.62, w))
            tube(s, pts, (0.26, 0.22, 0.1), trim, 3)
    gable(s, FZ - 0.1, 1, pointed(9.6, 1.5, 9.8))
    return gable(s, BZ + 0.1, -1, pointed(9, 1.5, 8.6), reeds=False)


def vault(color, second):
    """A long arched hall of reeds: ribs that cross over the ridge, and a skin that swells between them."""
    s, half, high = Shape(), 12.9, 9.4
    ribs = (-10.3, -4, 2.3, 8.6)

    def arc(t, grow=0.0):
        a = math.pi * t
        return (half + grow) * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), (high + grow) * math.sin(a) ** 0.75
    grid = []
    for k, z in enumerate(ribs):
        grid.append([(*arc(t), z) for t in np.linspace(0, 1, 11)])
        if k < len(ribs) - 1:
            for d, grow in ((1.0, 0.7), (3.15, 1.05), (5.3, 0.7)):  # each bay swells like a pumpkin's
                grid.append([(*arc(t, grow), z + d) for t in np.linspace(0, 1, 11)])
    sheet(s, grid, 0.45, lambda i, j: tone(shade((color, second)[(i // 4) % 2], (0.92, 1.05, 1.05, 0.92)[i % 4] * (1.04 if j % 2 else 0.98)), 0.04))
    for z in ribs:
        lean = 1.6 if z == ribs[-1] else 0
        for q in (-1, 1):
            pts = [(q * x, y, z + q * 0.32) for x, y in (arc(t, 0.45) for t in (0.0, 0.08, 0.2, 0.35, 0.5))]
            pts = [*pts[:-1], (0, high + 1.1, z + q * 0.32), (-q * 1.7, high + 2.6, z + q * 0.32 + lean * 0.4), (-q * 3.4, high + 4.6, z + q * 0.32 + lean)]
            tube(s, pts, (0.7, 0.66, 0.6, 0.54, 0.46, 0.36, 0.06), lambda i, k: METAL if i == 5 else shade(PALE, 1 - 0.04 * (k % 2)), 5)
        tube(s, [(-0.9, high + 0.95, z), (0, high + 1.15, z), (0.9, high + 0.95, z)], (0.5, 0.95, 0.5), METAL, 7)  # the binding where they cross
    for q in (-1, 1):  # closes the space between the wall top and the vault
        slab(s, sorted((q * 11.3, q * 11.9)), (1.0, 4.6), (BZ + 0.4, FZ - 0.4), STRAW)
    end = [arc(t, -0.5) for t in (0.06, 0.16, 0.3, 0.5, 0.7, 0.84, 0.94)]
    end = [(x, max(y, 2.4)) for x, y in end]
    end[0], end[-1] = (end[0][0], 1.5), (end[-1][0], 1.5)
    gable(s, FZ + 0.3, 1, end)
    return gable(s, BZ - 0.2, -1, end, reeds=False)


# ---------------------------------------------------------------- the round homes
def round_door(s, r):
    """A rounded porch frame round a shut door, on the +Z side of a drum."""
    def arch(w, up, n=11):
        return [(w * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), max(0.1, up * (0.5 + 0.5 * math.sin(a)) if a < 0 else up * 0.56 + up * 0.44 * math.sin(a))) for a in np.linspace(0, math.pi, n)] + [(-w * 0.94, 0.1), (w * 0.94, 0.1)]
    s.hull([(x, y, z) for x, y in arch(4.6, 12.7) for z in (r - 2.2, r + 0.4)], shade(PALE, 0.92))
    pts = arch(4.55, 12.6)
    tube(s, [(4.3, 0.1, r + 0.45)] + [(x, y, r + 0.45) for x, y in pts[:-2]] + [(-4.3, 0.1, r + 0.45)], 0.52, lambda i, k: shade(PALE, 1 - 0.04 * (k % 2)), 6)
    s.hull([(x, y, z) for x, y in arch(4.1, 12) for z in (r, r + 0.6)], FOOT)
    for q in (-1, 1):
        leafy = [(q * max(0.08, q * x), y) for x, y in arch(3.85, 11.7) if q * x > -0.1]
        s.hull([(x, y, z) for x, y in leafy for z in (r + 0.5, r + 0.85)], PINK if q < 0 else shade(PINK, 0.92))
        for k in range(3):  # raised boards
            x = q * (0.75 + k * 1.1)
            s.hull([(x + a, y, r + w) for a, w in ((-0.46, 0.8), (0.46, 0.8), (-0.36, 1.0), (0.36, 1.0)) for y in (0.5, 5.6)], tone(shade(PINK, 1.08), 0.05))
        s.hull([(q * x, y, z) for x, y in ((0.75, 6.4), (2.9, 6.4), (3.1, 7.6), (2.3, 9), (0.75, 10)) for z in (r + 0.8, r + 1.0)], GLASS)
        loop(s, [(q * x, y, r + 1.0) for x, y in ((0.75, 6.4), (2.9, 6.4), (3.1, 7.6), (2.3, 9), (0.75, 10))], 0.19, METAL, (0, 0, 1), 3)
        slab(s, sorted((q * 0.14, q * 3.7)), (3, 3.55), (r + 0.95, r + 1.15), METAL)
        for x in (0.8, 1.9, 3):
            peg(s, (q * x, 3.27, r + 1.15), (0, 0, 1), 0.18)
        loop(s, [(q * 0.55 + math.sin(a) * 0.34, 4.6 + math.cos(a) * 0.42, r + 1.12) for a in np.linspace(0, 2 * math.pi, 8)[:-1]], 0.11, METAL, (0, 0, 1), 3)
    return s


def drum():
    """The body of a snail or lily home: a gourd of staves with ribs, and tall panes of water. It is shut."""
    s, z0 = Shape(), -1.6
    lathe(s, (0, 0, z0), [(7.9, 0.05), (8.25, 0.7), (8.4, 1.1), (9, 4.6), (8.9, 8), (8.4, 10.6), (7.8, 12.2), (8.15, 12.6), (8.2, 13.2)],
          lambda i, k: (FOOT, METAL, *(tone((CLAY, STRAW, shade(CLAY, 1.12))[(k + (i > 3)) % 3], 0.06) for _ in range(4)), METAL, METAL)[i], 20)
    ring = [(0, 11.6), (1.0, 10.4), (1.75, 8.8), (1.95, 7), (1.6, 5), (0.8, 3.6), (0, 3), (-0.8, 3.6), (-1.6, 5), (-1.95, 7), (-1.75, 8.8), (-1.0, 10.4)]
    for n, a in enumerate((65, -65, 135, -135)):
        one = Shape()
        one.hull([(x * g, 7.3 + (y - 7.3) * g, 8.6 + d) for x, y in ring for g, d in ((1, -1.2), (1, 0.25), (0.5, 0.6))], WATER)
        loop(one, [(x * 1.06, 7.3 + (y - 7.3) * 1.04, 8.9 - 0.02 * (y - 7) ** 2) for x, y in ring], 0.36, lambda i, k: shade(PALE, 1 - 0.05 * (k % 2)), (0, 0, 1), 3)
        tube(one, [(-0.5, 3.8, 9), (-0.2, 6, 9.2), (0.5, 8.4, 9.2), (0.6, 10.4, 8.9)], (0.17, 0.16, 0.13, 0.08), PALE, 3)
        worn(one, (-2, 2), (2.0, 2.5), (8.3, 10), WOOD)
        for x, c in ((-1.1, CLAY), (0.2, MIST), (1.25, PLUM))[: 3 - n] if n < 2 else ():  # pots on the sills one sees from the street
            lathe(one, (x, 2.5, 9.4), [(0.28, 0), (0.45, 0.5), (0.35, 1)], c, 6)
            ball(one, (x, 3.7, 9.4), 0.4, (MOSS, PINK)[(n + int(x > 0)) % 2], 5, 3)
        s.add(one, (0, 0, z0), a)
    for a in (38, -38, 98, -98, 172, -172):  # ribs that stand clear of it
        d = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        tube(s, [d * r + (0, y, z0) for r, y in ((8.4, -0.8), (9.3, 2), (9.7, 6), (8.8, 11.4), (8.4, 13.4))], (0.72, 0.62, 0.56, 0.5, 0.3), lambda i, k: METAL if i == 0 else shade(PALE, 1 - 0.05 * (k % 2)), 5)
    return round_door(s, 7.4)


def conch(color, second):
    """A snail's shell for a roof: one whorl grows into the next and it leans as it climbs. Its open mouth is a window over the porch."""
    s, z0 = Shape(), -1.6
    lathe(s, (0, 0, z0), [(9.0, -0.6), (9.7, -0.4), (9.95, 0.05), (9.7, 0.5), (8.4, 1.2), (6.6, 2.2), (4, 5)], lambda i, k: (METAL, METAL, METAL, tone(color, 0.05), tone(shade(color, 1.1), 0.05), color)[i], 26)
    path, radii = [], []
    for k, t in enumerate(np.linspace(0, 2.8, 40)):
        f, a = 0.56 ** t, math.pi * 0.62 - 2 * math.pi * t
        y = 3.4 + 12.6 * (1 - f)
        path.append((math.cos(a) * 3.6 * f + 0.10 * (y - 3), y, z0 + math.sin(a) * 3.6 * f - 0.12 * (y - 3)))
        radii.append(5.5 * f * (1.05 if k % 3 == 0 else 0.98))  # the shell's yearly ridges
    path += [(path[-1][0], path[-1][1] + 1.2, path[-1][2]), (path[-1][0] + 0.3, path[-1][1] + 2.8, path[-1][2])]
    radii += [0.6, 0.06]
    stripes = (PALE, shade(PALE, 0.9), color, color, shade(color, 1.12), shade(second, 1.05), shade(second, 1.05), shade(color, 1.12), color, color, shade(PALE, 0.9), PALE, PALE, PALE)
    tube(s, path, radii, lambda i, k: METAL if i >= 39 else tone(shade(stripes[k], 0.92 if i % 3 == 2 else 1.03), 0.03), 14, 0.86)
    a, b = np.array(path[0]), np.array(path[1])  # the mouth, with a rolled lip
    out = (a - b) / np.linalg.norm(a - b)
    tube(s, [a - out * 0.5, a - out * 0.1, a + out * 0.4, a + out * 0.6], (5.6, 6.1, 5.9, 5.0), lambda i, k: (shade(PALE, 0.95), PALE, METAL)[i], 18, 0.86)
    tube(s, [a, a + out * 0.75], (4.7, 4.3), WATER, 16, 0.86)
    return tube(s, [a, a + out * 0.95], (2.6, 2.3), GLASS, 12, 0.86)


def pad(s, at, r, notch, color, vein, tilt=(0, 0), bands=(0.05, 0.32, 0.62, 0.88, 1), count=21):
    """One lily pad: a dish with a wavy turned-up rim, raised between its veins, and its cut."""
    grid = []
    for q in bands:
        row = []
        for n, a in enumerate(np.linspace(math.radians(notch + 7), math.radians(notch + 353), count)):
            x, z = math.sin(a) * r * q, math.cos(a) * r * q
            rim = 0.18 * r * max(0, (q - 0.62) / 0.38) ** 1.6 * (1 + 0.28 * math.sin(3 * a) + 0.12 * math.sin(7 * a))
            row.append((at[0] + x, at[1] + 0.03 * r * q + rim + (0.16 if n % 2 and 0.1 < q < 1 else 0) + x * tilt[0] + z * tilt[1], at[2] + z))
        grid.append(row)
    return sheet(s, grid, 0.45, lambda i, j: tone(vein if i == 0 or (i < 3 and j % 4 == 0) else shade(color, 1.1 if j % 2 else 0.94), 0.04))


def frog(cap=PINK):
    """A frog, twice the size it should be, fast asleep in a nightcap, with a bubble at its nose. It sits on y = 0 facing +Z."""
    s, skin = Shape(), shade(MOSS, 1.35)
    tube(s, [(0, 0.9, -2.2), (0, 1.3, -1.7), (0, 1.7, -0.7), (0, 2.0, 0.4), (0, 2.2, 1.4), (0, 2.15, 2.2), (0, 2.05, 2.6)], (0.4, 1.35, 1.85, 1.9, 1.75, 1.15, 0.3), lambda i, k: shade(PALE, 0.97) if 2 <= k <= 6 else tone(shade(skin, 1.0 if (i + k) % 3 else 0.86), 0.03), 14, 0.86)
    tube(s, [(-1.45, 2.3, 1.6), (-1.0, 1.95, 2.3), (0, 1.8, 2.62), (1.0, 1.95, 2.3), (1.45, 2.3, 1.6)], 0.09, FOOT, 4)
    for q in (-1, 1):
        ball(s, (q * 0.95, 3.3, 1.25), 0.62, lambda i, k: skin, 10, 6)
        tube(s, [(q * 0.5, 3.2, 1.8), (q * 0.95, 3.02, 1.92), (q * 1.4, 3.2, 1.75)], 0.08, FOOT, 4)  # shut eyes
        tube(s, [(q * 1.2, 0.9, -1.4), (q * 2.3, 1.5, -0.8), (q * 2.5, 1.1, 0.3), (q * 2.0, 0.5, 0.5), (q * 2.3, 0.25, 1.4)], (0.7, 0.95, 0.75, 0.4, 0.3), skin, 9)
        tube(s, [(q * 1.2, 1.3, 1.5), (q * 1.5, 0.7, 2.1), (q * 1.3, 0.2, 2.6)], (0.5, 0.36, 0.28), skin, 7)
        for x, z in ((2.0, 2.1), (2.5, 2.2), (3.0, 1.8), (1.0, 3.2), (1.5, 3.2)):  # toes
            ball(s, (q * x, 0.2, z), 0.22, shade(skin, 0.9), 5, 3)
    tube(s, [(0, 3.4, 0.3), (0, 3.9, 0.1), (0.3, 4.9, -0.3), (1.2, 5.6, -0.7), (2.2, 5.3, -0.9), (2.7, 4.4, -0.9)], (1.15, 1.2, 0.85, 0.6, 0.36, 0.14), lambda i, k: (FOAM, cap, BLUSH, cap, BLUSH)[i], 11)
    ball(s, (2.75, 4.1, -0.9), 0.4, FOAM, 8, 4)
    return ball(s, (0.45, 2.75, 3.25), 0.6, lambda i, k: (WATER, RIPPLE)[(i + k) % 2], 10, 6)


def lily(color, second, sleeper=False):
    """Three pads on one stem over a small upper room. At the top is a bud; on one kind of roof a frog sleeps."""
    s, z0 = Shape(), -1.6
    lathe(s, (0, 0, z0), [(5.8, 0.4), (5.5, 0.9), (5.5, 1.4), (5.6, 3.4), (5.0, 5.0), (4, 5.6)], lambda i, k: (METAL, METAL, tone((STRAW, STRAW, WATER)[k % 3], 0.03), tone((STRAW, STRAW, WATER)[k % 3], 0.03), METAL)[i], 21)
    pad(s, (0, 0.4, z0), 10.2, 150, color, shade(color, 1.35), count=23)
    for k in range(6):
        a = math.radians(60 * k + 20)
        d = np.array((math.sin(a), 0, math.cos(a)))
        reed(s, d * 7.4 + (0, 0.9, z0), d * 6.9 + (0, 4, z0), d * 4.6 + (0.8, 6.4, z0 - 0.4), 1.0, PALE, PALE, 6, 5)
        ball(s, d * 7.4 + (0, 1.3, z0), 0.62, METAL, 7, 3)
    pad(s, (0.8, 6, z0 - 0.4), 7.2, 250, second, shade(second, 1.4), (0.08, -0.03))
    if sleeper:
        s.add(frog(), (2.4, 6.6, z0 + 1.4), 16, 1.15)
        reed(s, (-2.6, 6, z0 - 1.4), (-4, 10, z0 - 1.8), (-1.2, 13.6, z0 - 1), 1.2, PALE, PALE, 7, 7)  # a leaf keeps the sun off it
        pad(s, (0.6, 13.2, z0), 5, 20, color, shade(color, 1.35), (-0.1, 0.1))
        return s
    reed(s, (0.6, 5.8, z0), (0.4, 8, z0), (-0.9, 9.6, z0 + 0.4), 2.6, PALE, PALE, 9, 5)
    pad(s, (-0.9, 9.6, z0 + 0.4), 4.7, 40, color, shade(color, 1.35), (-0.1, 0.06))
    for turned, r, h in ((0, 1.0, 1), (22, 0.78, 1.18)):
        for k in range(8):  # petals
            a = math.radians(45 * k + turned)
            d, w = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
            c = np.array((-0.9, 9.7, z0 + 0.4))
            s.hull([c + d * u * r + w * v + (0, y * h, 0) for u, v, y in ((0.4, 0, 0), (1.5, 0.75, 1.6), (1.5, -0.75, 1.6), (1.95, 0, 1.5), (1.2, 0, 1.8), (1.7, 0, 3.6))], tone((PINK, BLUSH)[(k + (turned > 0)) % 2], 0.05))
    return ball(s, (-0.9, 11.3, z0 + 0.4), 1.0, GLASS, 10, 5, 1.3)


# ---------------------------------------------------------------- the heron home
UP = 6.0  # its floor over the ground


def heron_legs():
    """Four tall legs with toes spread on the ground, the landing, and the stair down from it. y = 0 is the ground."""
    s = Shape()
    for x, z, b in ((-6.2, -7.4, -2.4), (6.2, -7.4, -2.4), (-6.6, 0.4, -1.6), (6.6, 0.4, -1.6)):
        tube(s, [(x, UP - 0.2, z), (x * 1.1, 5, z + b * 0.4), (x * 1.2, 3.9, z + b * 0.85), (x * 1.24, 3, z + b), (x * 1.2, 2.2, z + b * 0.85), (x * 1.17, 0.4, z + b * 0.6), (x * 1.14, -4, z + b * 0.3), (x * 1.1, -16, z)],
             (1.35, 0.95, 0.66, 1.05, 0.6, 0.55, 0.8, 0.8), lambda i, k: (PALE, PALE, METAL, METAL, METAL, FOOT, FOOT)[i], 7)
        for a in (-38, 0, 38, 180):
            d = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
            c = np.array((x * 1.17, 0, z + b * 0.6))
            tube(s, [c + (0, 0.7, 0), c + d * 1.4 + (0, 0.75, 0), c + d * 2.5 + (0, 0.1, 0), c + d * 3.1 + (0, -0.7, 0)], (0.4, 0.42, 0.34, 0.08), lambda i, k: (METAL, METAL, FOOT)[i], 4)
    slab(s, (-4.9, 4.9), (UP - 0.9, UP - 0.3), (2.4, 5.9), FOOT)
    for k in range(3):
        worn(s, (-5.1, 5.1), (UP - 0.5, UP), (2.5 + k * 1.22, 3.66 + k * 1.22), tone((WOOD, shade(WOOD, 1.18))[k % 2], 0.05), 0.12)
    for k in range(9):
        y, z = UP - 1.2 * (k + 1), 6.16 + 1.15 * k
        worn(s, (-4.4 - rng.uniform(0, 0.2), 4.4 + rng.uniform(0, 0.2)), (y - (0.6 if k < 4 else 1.4), y), (z, z + 1.3 - 0.01 * k), tone((WOOD, shade(WOOD, 1.18))[k % 2], 0.05), 0.12)
        for x in (-3.8, 3.8):
            peg(s, (x, y - 0.01, z + 0.6), (0, 1, 0))
    for x in (-4.85, 4.85):
        tube(s, [(x, UP + 0.1, 5.7), (x, UP - 1.2, 7), (x, 0.6, 11.3), (x, -5.6, 16.3)], (0.4, 0.45, 0.45, 0.4), lambda i, k: shade(PALE, 1 - 0.04 * (k % 2)), 6)
        tube(s, [(x, UP - 0.2, 5.9), (x, UP + 2.2, 5.8), (x, UP + 3, 6.2), (x, UP + 2.4, 7.2), (x, 5.6, 9.6), (x, 3.0, 11.6), (x, 1.4, 12.1), (x, -1, 12)], (0.34, 0.28, 0.28, 0.26, 0.26, 0.28, 0.3, 0.36), METAL, 4)
        for z, y in ((7.8, 4.6), (9.8, 2.6)):
            s.beam((x, y - 0.8, z), (x, y + 2.3, z), 0.24, PALE, 5)
    return s


def heron(color, second, washing=False):
    """The home on the legs: a body like a bird's, two folded wings for a roof, a tail behind and a beak over the door. It is shut."""
    s, n = Shape(), 18
    rings = []
    for z, r, up in ((-11.2, 0.9, 9.2), (-10, 3.4, 7.7), (-8.4, 5.2, 6.6), (-6, 6.9, 6), (-3.4, 7.7, 6), (-1, 7.7, 6), (0.7, 7, 6.2), (1.6, 6, 6.6)):
        rings.append([(math.cos(a) * r, UP + max(0.06 if abs(z) < 9 else 0, up + math.sin(a) * r * (0.82 if a < math.pi else 0.92)), z) for a in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    loft(s, rings, lambda i, k: tone(shade(MIST, (1.0, 1.05, 1.1)[(i + (k % 2)) % 3]), 0.03))
    s.add(round_door(Shape(), 2.3), (0, UP, 0), 0, 0.98)
    for q in (-1, 1):  # a round pane of water on each side, like an eye, with its lid
        eye, ring = Shape(), [2 * math.pi * k / 14 for k in range(14)]
        eye.hull([(math.sin(a) * r, math.cos(a) * r, z) for a in ring for r, z in ((2.2, -1), (2.2, 0.35), (1.1, 0.75))], WATER)
        loop(eye, [(math.sin(a) * 2.3, math.cos(a) * 2.3, 0.35) for a in ring], 0.4, PALE, (0, 0, 1), 6)
        tube(eye, [(-2.9, 0.9, 0.3), (-1.6, 2.4, 0.9), (0, 2.9, 1.1), (1.6, 2.4, 0.9), (2.9, 0.9, 0.3)], (0.12, 0.4, 0.5, 0.4, 0.12), METAL, 6)
        s.add(eye, (q * 7.75, UP + 6.2, -2.2), 90 * q)
        for layer, (c, drop, out_, z0, z1) in enumerate(((color, 1, 1, -8.9, 5.2), (second, 0.62, 0.72, -6.6, 4.2), (shade(PALE, 0.96), 0.34, 0.46, -4.6, 3.6))):
            grid = []
            for k, t in enumerate(np.linspace(0, 1, 11)):
                z = z0 + (z1 - z0) * t
                body = math.sin(math.pi * min(1, 0.22 + 0.72 * t)) ** 0.6
                ridge = 12.4 + 2.2 * t + layer * 0.55 + (1 - t) * -1.6
                tip, lift = (1, 0) if k % 2 else (0.87, 0.22)  # feathers, each with a fold down its middle
                line = [(0, ridge), (2.6 * out_, ridge - 0.5), (5 * out_, ridge - 1.8 * drop), (8 * out_ * body, ridge - 4 * drop), (10 * out_ * body, ridge - 6.6 * drop), (11.4 * out_ * body * tip, ridge - 9.4 * drop * tip)]
                grid.append([(q * x, UP + y + lift, z - 0.55 * n_) for n_, (x, y) in enumerate(line)])
            grid = grid if q > 0 else grid[::-1]
            sheet(s, grid, 0.4, lambda i, j, c=c: tone(shade(c, (1.1 if i % 2 else 0.93) * (1 - 0.03 * j)), 0.04))
        for k in range(3):  # the tail
            s.hull([(q * (0.3 + k * 1.1 + a * w), UP + 11.2 - k * 0.7 + b + e * -2.2, -7.6 - e * 4.1 + k * 0.3) for e, w in ((0, 0.8), (0.8, 0.75), (1, 0.1)) for a in (-1, 1) for b in (0, 0.4)], tone((second, PALE, color)[k], 0.04))
    beak = [(0, UP + 11.2, -10), (0, UP + 12.6, -7), (0, UP + 13.5, -4), (0, UP + 14.3, -1), (0, UP + 15.1, 2), (0, UP + 16, 4.6), (0, UP + 16.4, 6.4), (0, UP + 16.2, 8), (0, UP + 15.6, 9.8), (0, UP + 14.6, 11.6)]
    tube(s, beak, (0.3, 0.6, 0.8, 0.9, 1.0, 1.35, 1.3, 0.9, 0.5, 0.06), lambda i, k: METAL if i > 5 else shade(PALE, 1 - 0.04 * (k % 2)), 9)
    for q in (-1, 1):
        ball(s, (q * 1.1, UP + 16.6, 5.4), 0.42, lambda i, k: (GLASS, FOOT)[i in (1, 2) and k % 3 == 0], 8, 4)
        for a, b, c in ((1.1, 18.8, -4.4), (1.9, 18, -2.6), (0.5, 19.6, -2.4)):  # crest plumes
            reed(s, (q * 0.4, UP + 16, 4.4), (q * a * 0.7, UP + b, 1.6), (q * a * 1.4, UP + b, c), 0.7, PALE, PINK, 5, 6)
    if washing:  # the house's own stockings, long and thin as its legs, hung out to dry between its knees
        for q in (-1, 1):
            tube(s, [(q * 8.2, UP - 1.0 - 0.7 * math.sin(math.pi * t), -7 + 7.6 * t) for t in np.linspace(0, 1, 7)], 0.08, STRAW, 4)
            for n, z in enumerate((-5.6, -3.8, -2.0) if q > 0 else (-4.6,)):
                x, y = q * 8.2, UP - 1.55
                tube(s, [(x, y, z), (x, y - 0.3, z), (x, y - 0.9, z), (x, y - 1.5, z), (x, y - 2.1, z), (x, y - 2.7, z), (x, y - 3.2, z + 0.1), (x, y - 3.5, z + 0.6), (x, y - 3.5, z + 1.2)], (0.4, 0.42, 0.36, 0.33, 0.3, 0.3, 0.34, 0.3, 0.1), lambda i, k, n=n: ((PINK, PALE), (TEAL, PALE), (PLUM, BLUSH))[n][i % 2], 8, 0.7)
                s.box((x, y + 0.15, z), (0.2, 0.5, 0.2), WOOD)
    return s


# ---------------------------------------------------------------- inside a home, and shop fittings
def home_room():
    """A bed under a shell, a stove, a table and stools: everything that fills a leaf or vault home. Its floor is the deck."""
    s = Shape()
    slab(s, (-10.6, -6.2), (0.1, 1.7), (-8.6, -1.2), WOOD)
    slab(s, (-10.4, -6.4), (1.6, 2.5), (-8.4, -1.4), PALE)
    slab(s, (-10.5, -6.3), (2.2, 2.8), (-5.6, -1.3), PINK)
    grid = [[(-8.4 + math.cos(a) * 2.6, 2.4 + math.sin(a) * 3.6 * k, -8.7 + (0, 1.2, 3)[n]) for a in np.linspace(math.pi, 0, 6)] for n, k in enumerate((0.5, 1.0, 1.35))]
    sheet(s, grid, 0.25, lambda i, j: (TEAL, shade(PALE, 0.95))[j % 2], STRAW)
    lathe(s, (8.2, 0, -6.6), [(2, 0.05), (2.2, 0.5), (1.7, 0.8), (2, 3.2), (1.2, 4.8), (0.6, 5.4), (0.6, 10.6)], lambda i, k: (FOOT, METAL, CLAY, shade(CLAY, 0.9), METAL, FOOT)[i], 8)
    s.hull([(8.2 + x, y, -4.65 + z) for x, y in disc(0.95, (0, 2), 7) for z in (-0.4, 0.25)], GLASS)
    lathe(s, (8.4, 0, -1.2), [(1.3, 0.05), (0.5, 0.5), (0.5, 2.6), (2.3, 3), (2.2, 3.4)], lambda i, k: (FOOT, WOOD, WOOD, METAL)[i], 8)
    for a in (-100, 10):
        x, z = 8.4 + math.sin(math.radians(a)) * 3.1, -1.2 + math.cos(math.radians(a)) * 3.1
        lathe(s, (x, 0, z), [(0.6, 0.05), (0.9, 1.8), (0.9, 2.2)], lambda i, k: (WOOD, BLUSH)[i], 6)
    jar(s, (8.8, 3.4, -0.9), 0.6, MIST)
    slab(s, (2.8, 5.4), (0.1, 2.4), (-8.7, -6.9), WOOD)
    return slab(s, (2.7, 5.5), (1.5, 1.8), (-8.75, -6.75), METAL)


def counter():
    """A low hull of staves with a copper-bound top. y = 0 is the floor."""
    s, half = Shape(), 4.7
    for k in range(6):
        x0, x1 = -half + k * 2 * half / 6, -half + (k + 1) * 2 * half / 6
        bow = [0.55 * math.cos(x / half * 1.4) for x in (x0, x1)]
        s.hull([(x, y, z) for x, b in zip((x0 + 0.04, x1 - 0.04), bow) for y, z in ((0.05, -0.9), (3.2, -0.9), (0.05, 0.5 + b), (1.6, 0.95 + b), (3.2, 0.7 + b))], tone((STRAW, MIST, CLAY)[k % 3], 0.05))
    s.hull([(x * (half + 0.4), y, z) for x, z in ((-1, -1.3), (1, -1.3), (-1, 1.2), (1, 1.2), (-0.5, 1.75), (0.5, 1.75)) for y in (3.2, 3.75)], PALE)
    s.hull([(x * (half + 0.2), y, z) for x, z in ((-1, 1.1), (1, 1.1), (-0.5, 1.6), (0.5, 1.6), (-1, 0), (1, 0)) for y in (2.7, 3.21)], METAL)
    for x in (-half, half):
        reed(s, (x, 0, 0.4), (x * 1.12, 2.6, 1.2), (x * 1.02, 5, 1.3), 0.8)
    return s


def shelf():
    """Two broad boards on bent reeds, against a wall. y = 0 is the floor and z = 0 its back."""
    s = Shape()
    slab(s, (-3.2, 3.2), (0.6, 12), (0.05, 0.3), DEEP)
    for y in (2.7, 7.1):
        slab(s, (-3.5, 3.5), (y, y + 0.4), (0.1, 2.5), PALE)
        slab(s, (-3.3, 3.3), (y - 0.3, y + 0.1), (2.1, 2.62), METAL)
    slab(s, (-3.2, 3.2), (0.05, 2.2), (0.1, 2.2), CLAY)
    for x in (-3.3, 3.3):
        reed(s, (x, 0, 2.2), (x * 1.08, 6, 2.7), (x * 0.4, 13.2, 1), 0.8, PALE, METAL, 3, 4)
    return s


def pedestal():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.5, 0.05), (0.8, 0.8), (0.6, 1.9), (1.5, 2.9)], lambda i, k: (FOOT, PALE, PALE)[i], 7)
    return lathe(s, (0, 0, 0), [(1.4, 2.85), (2.1, 2.95), (2.0, 3.1)], lambda i, k: (MOSS, shade(MOSS, 1.3))[i], 9)


def sign_board():
    """A lily pad hung on edge before the front, copper round its rim. A giant sample of the goods stands before it, on SIGN."""
    s = Shape()
    s.hull([(x, y, z) for x, y in disc(3.7, sides=10) for z in (0, 0.5)], DEEP)
    s.hull([(x, y, z) for x, y in disc(3, sides=10) for z in (0.3, 0.7)], shade(TEAL, 0.8))
    tube(s, [(math.sin(a) * 3.8, math.cos(a) * 3.8, 0.35) for a in np.linspace(0.35, 2 * math.pi - 0.35, 11)], 0.46, METAL, 3)
    for q in (-1, 1):
        reed(s, (q * 3.4, 1.2, 0.2), (q * 5.4, 2.7, -0.6), (q * 7.2, 5, -1.7), 0.8, PALE, PALE, 3, 3)
    return s


def good_sword():
    """Stands on its point, 4 high."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.42, 2.7, 0), (0.42, 2.7, 0), (0, 2.7, 0.14), (0, 2.7, -0.14), (-0.5, 1.2, 0), (0.42, 1.2, 0), (0.1, 0, 0))], 0xDDE6E0)
    s.hull([(x, y, z) for x, y in ((-0.95, 3.05), (0.95, 3.05), (0, 2.6), (0, 3.0)) for z in (-0.2, 0.2)], METAL)
    s.cylinder((0, 2.95, 0), 0.16, 0.8, PINK, 5)
    return lathe(s, (0, 3.7, 0), [(0.1, 0), (0.28, 0.18), (0.08, 0.4)], METAL, 5)


def good_shield():
    """A leaf-shaped shield, 4 high, facing +Z."""
    s, edge = Shape(), [(-1.5, 2.9), (1.5, 2.9), (-0.7, 4), (0.7, 4), (1.3, 1.5), (-1.3, 1.5), (0, 0)]
    plate(s, edge, (0, 0.2), METAL)
    s.hull([(x * 0.84, 0.35 + y * 0.84, 0.18) for x, y in edge] + [(0, 2.3, 0.75)], TEAL)
    plate(s, [(-0.14, 0.7), (0.14, 0.7), (0, 3.6)], (0.6, 0.86), PALE)
    return s.hull([(x, 2.3 + y, 0.6 + z) for x, y, z in ((-0.5, 0, 0), (0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, 0.45))], PALE)


def good_flask():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.6, 0), (1.05, 0.6), (1.0, 1.3), (0.36, 2.1)], lambda i, k: (PINK, shade(PINK, 1.2 if k % 2 else 1.05), PALE)[i], 7)
    return lathe(s, (0, 0, 0), [(0.34, 2.05), (0.5, 2.65), (0.36, 3.2)], lambda i, k: (PALE, WOOD)[i], 5)


def good_loaf():
    """A basket with a loaf and two fruits."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.9, 0), (1.3, 0.6), (1.3, 0.8)], lambda i, k: (WOOD, METAL)[i], 7)
    s.hull([(x, 0.75 + y * 1.5, z) for x, y, z in ((-0.9, 0, -0.4), (0.9, 0, -0.4), (-0.9, 0, 0.3), (0.9, 0, 0.3), (-0.7, 0.9, 0), (0.7, 0.9, 0), (0, 1.15, 0))], 0xC98A4B)
    for x, c in ((-0.55, PINK), (0.5, MOSS)):
        s.rock((x, 1.25, 0.75), (1.1, 1.1, 0.9), c, 3, 8)
    return s


def good_scroll():
    """Three charts standing in a jar."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.7, 0), (1, 0.7), (0.75, 1.6), (0.95, 1.9)], lambda i, k: (MIST, METAL, MIST)[i], 6)
    for x, z, roll, c in ((-0.3, 0.1, 9, 0xEFE3BD), (0.3, 0.2, -11, 0xE0CD9C), (0, -0.3, -2, 0xEFE3BD)):
        s.cylinder((x, 1.4, z), 0.33, 2.3, c, 5, roll=roll)
    s.box((0, 2.75, 0.1), (1.35, 0.3, 1.1), PINK)
    return s


def good_trinket():
    """A ring on edge with a stone of marsh light."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.9, 0), (0.7, 0.4)], PLUM, 7)
    tube(s, [(math.sin(a) * 0.85, 1.35 + math.cos(a) * 0.85, 0) for a in np.linspace(0.3, 2 * math.pi - 0.3, 8)], 0.22, METAL, 3)
    return s.hull([(x, 2.55 + y, z) for x, y, z in ((-0.6, 0, 0), (0.6, 0, 0), (0, 0, 0.45), (0, 0, -0.45), (0, 0.6, 0), (0, -0.7, 0))], shade(LIGHT, 1.25))


# ---------------------------------------------------------------- crafts; built full size for a shell scaled 1.33: x within 14, z from -12 to 6
SIGN = (0, 23.2, 9.3)  # where a craft's figure hangs, before the sign board


def figure(s, draw):
    one = Shape()
    draw(one)
    return s.add(one, SIGN, 0, 1.2)


def bench(s, x, z, wide, deep=2.8, yaw=0):
    one = Shape()
    cut_box(one, (-wide / 2, wide / 2), (2.8, 3.4), (-deep / 2, deep / 2), shade(WOOD, 1.2), 0.12)
    for q in (-1, 1):
        one.hull([(q * (wide / 2 - 0.7) + a, y, b) for y, w in ((0.05, deep / 2), (2.9, 0.5)) for a in (-0.3, 0.3) for b in (-w, w)], PALE)
    return s.add(one, (x, 0, z), yaw)


def smith():
    """The forge is a snail's shell with the fire in its mouth; blades are quenched in a pillar of water that stands alone."""
    s = Shape()
    tube(s, [(-7.5, 3.8, 0.6), (-7.5, 3.9, -1.4), (-7.4, 4.1, -4)], (3.5, 3.9, 3.8), lambda i, k: (METAL, STONE)[i], 18)
    tube(s, [(-7.4, 4.1, -4), (-6.6, 5, -7), (-7.6, 8, -8.2), (-8.6, 9.8, -6.6), (-7.6, 12, -6.6), (-7.4, 17, -7.2)], (3.8, 3.7, 2.7, 1.9, 1.2, 0.8), lambda i, k: tone((STONE, CLAY)[i % 2], 0.06), 16)
    tube(s, [(-7.5, 3.8, 0.45), (-7.5, 3.8, 0.8)], (2.6, 2.6), FOOT, 18)
    for x in (-10, -5):
        s.hull([(x + a, y, z) for a in (-0.7, 0.7) for y, z in ((0.05, 0.4), (0.05, -5), (2.6, -0.2), (2.6, -4))], FOOT)
    lathe(s, (0.8, 0, -1.5), [(1.9, 0.05), (1.5, 0.6), (1.5, 2.1), (1.8, 2.4)], lambda i, k: (FOOT, WOOD, METAL)[i], 14)
    s.hull([(0.8 + x, y, z - 1.5) for x, y, z in ((-1.8, 2.4, -0.9), (1.6, 2.4, -0.9), (-1.8, 2.4, 0.9), (1.6, 2.4, 0.9), (-1.9, 3.7, -1), (1.8, 3.7, -1), (-1.9, 3.7, 1), (1.8, 3.7, 1), (3.6, 3.6, 0))], FOOT)
    lathe(s, (8.6, 0, -2), [(2.6, 0.05), (2.85, 0.5), (2.8, 0.9), (2.3, 1)], lambda i, k: (FOOT, FOOT, METAL)[i], 16)
    tube(s, [(8.6, 0.9, -2), (8.8, 2.6, -2), (8.9, 4.4, -2), (8.5, 6.2, -2), (8.3, 7.8, -2), (8.5, 8.9, -2), (8.7, 9.5, -2)], (2.1, 1.8, 1.65, 1.75, 1.95, 1.6, 0.8), lambda i, k: FOAM if i > 4 else (WATER, RIPPLE)[(k + i) % 7 == 0], 16)
    s.hull([(8.6 + x, y, z) for x, y, z in ((-0.35, 5, -0.6), (0.35, 5, -0.6), (0, 5, -0.4), (0, 2.6, -0.5), (0, 8.2, -0.5))], 0xDDE6E0)
    bench(s, 7.6, -10, 9)
    for k in range(4):
        reed(s, (4.6 + k * 2, 3.4, -10.8), (4.8 + k * 2, 5.6, -11), (4.9 + k * 2, 7.6, -11.3), 0.4, WOOD, WOOD, 4, 3)
        s.box((4.9 + k * 2, 7.8, -11.3), (1.3, 0.8, 0.7) if k % 2 else (0.6, 1.5, 0.6), FOOT)

    def hammer(o):
        plate(o, [(-0.35, -2.4), (0.35, -2.4), (0.35, 0.8), (-0.35, 0.8)], (0, 0.5), WOOD)
        plate(o, [(-1.8, 0.7), (1.2, 0.7), (1.2, 2.2), (-1.8, 2.2), (2.2, 1.6), (2.2, 1.2)], (0, 0.7), PALE)
    return figure(s, hammer)


def carpenter():
    """A marsh skiff in frame, on trestles, with its boards going on."""
    s = Shape()
    keel = [(-10.2, 7.2, -3), (-8.2, 4, -3), (-4, 2.9, -3), (2, 2.9, -3), (6, 4, -3), (8, 7.6, -3)]
    tube(s, keel, (0.25, 0.6, 0.6, 0.6, 0.6, 0.25), PALE, 5)
    for k, (x, w, y) in enumerate(((-7, 1.6, 3.6), (-4.6, 2.6, 3), (-2, 3.1, 2.9), (0.6, 3.1, 2.9), (3.2, 2.5, 3.1), (5.4, 1.5, 3.8))):
        for q in (-1, 1):
            reed(s, (x, y, -3), (x, y + 0.9, -3 + q * w * 0.85), (x, y + 3.6, -3 + q * w * 1.1), 0.6, STRAW, STRAW, 4, 4)
    for q in (-1, 1):  # planking on half of its length
        rows = [[(x, y + 0.2 + 3 * t ** 1.4, -3 + q * w * (0.35 + 0.78 * t ** 0.6)) for t in (0, 0.4, 0.75)] for x, w, y in ((-8.6, 0.5, 4.8), (-6.6, 1.7, 3.6), (-4, 2.7, 3), (-1, 3.1, 2.9), (1.2, 3.1, 2.9))]
        sheet(s, rows if q < 0 else rows[::-1], 0.3, lambda i, j: tone((WOOD, shade(WOOD, 1.25))[(i + j) % 2], 0.05))
    for x in (-5.6, 3.6):
        s.hull([(x + a, y, z) for a in (-0.45, 0.45) for y, z in ((0.05, -6), (0.05, 0), (2.5, -3.7), (2.5, -2.3))], FOOT)
    for k in range(6):  # boards leaning on the wall
        s.hull([(x + 0.2 * k, y, z) for x in (-13 + k * 1.2, -12.05 + k * 1.2) for y, z in ((0.05, -9.8), (0.05, -10.2), (11 + k % 3, -11.6), (11 + k % 3, -12))], tone((WOOD, STRAW)[k % 2], 0.09))
    bench(s, 9.4, -9.4, 8)
    s.hull([(x, y, z) for x, y, z in ((8, 3.4, -9.9), (10.6, 3.4, -9.9), (8, 3.4, -9), (10.6, 3.4, -9), (8.4, 4.2, -9.7), (9.8, 4.2, -9.2))], PLUM)
    worn(s, (4.2, 11.8), (3.42, 3.8), (-9.0, -7.5), STRAW)  # a board over the bench's end, and the saw halfway through it, alone
    blade_ = Shape()
    blade_.hull([(x, y, z) for x, y in ((0, 0), (3.6, -0.5), (3.6, 1.1), (0, 0.6)) for z in (-0.07, 0.07)], FOAM)
    for n in range(11):
        plate(blade_, [(0.32 * n, -0.05 * n + 0.05), (0.32 * n + 0.3, -0.05 * n), (0.32 * n + 0.15, -0.05 * n - 0.32)], (-0.07, 0.07), PALE)
    loop(blade_, [(3.9, -0.5, 0), (5.0, -0.7, 0), (5.4, 0.2, 0), (5.0, 1.3, 0), (3.9, 1.2, 0), (4.2, 0.4, 0)], 0.27, WOOD, (0, 0, 1), 7)
    s.add(blade_, (5.4, 3.75, -6.4), 65)
    for y in (0.6, 1.5, 2.4):
        s.hull([(x, y + a, z + b) for x in (8.6, 13) for a, b in disc(0.48, sides=6) for z in (2.4,)], tone(WOOD, 0.1))

    def saw(o):
        plate(o, [(-2.5, -0.4), (1.2, -1), (1.2, 1), (-2.5, 0.5)], (0, 0.45), PALE)
        for k in range(5):
            plate(o, [(-2.4 + k * 0.72, -0.35 - k * 0.12), (-1.75 + k * 0.72, -0.45 - k * 0.12), (-2.2 + k * 0.72, -1.05 - k * 0.12)], (0, 0.45), PALE)
        plate(o, [(1.1, -1.2), (2.5, -0.9), (2.5, 1), (1.1, 1.2)], (0, 0.7), WOOD)
    return figure(s, saw)


def mason():
    """A disc of water, turned on edge, cuts the stone; a heron comes out of a block behind it."""
    s = Shape()
    lathe(s, (0, 0, -3), [(3.8, 0.05), (4, 0.8), (3.4, 1.1), (3.2, 1.7)], lambda i, k: (FOOT, METAL, STONE)[i], 10)
    for q in (-1, 1):  # a block parted by the blade
        cut_box(s, sorted((q * 0.45, q * 2.6)), (1.72, 5), (-4.8, -1.2), tone(STONE, 0.06), 0.25)
    blade = Shape()
    blade.hull([(x, y, z) for x, y in disc(3.7, sides=14) for z in (-0.12, 0.12)], WATER)
    blade.hull([(x, y, z) for x, y in disc(2.4, sides=12) for z in (-0.22, 0.22)], RIPPLE)
    s.add(blade, (0, 6.2, -3), 90)
    for q in (-1, 1):
        reed(s, (0, 0.2, -3 + q * 4.6), (0, 6, -3 + q * 5), (0, 10.8, -3 + q * 1.6), 1.1, PALE, METAL, 5, 5)
    cut_box(s, (6.4, 11.4), (0.05, 3.2), (-9.6, -5.4), STONE, 0.4)
    tube(s, [(8.9, 3.1, -7.6), (8.9, 5, -7.2), (8.9, 7, -7.8), (8.9, 9, -7), (8.9, 10.6, -6.6), (8.9, 10.8, -5.6), (8.9, 9.9, -3.4)], (1.7, 1.8, 1, 0.55, 0.7, 0.55, 0.06), PALE, 6)
    for q in (-1, 1):
        s.hull([(8.9 + q * x, y, z) for x, y, z in ((0.9, 6.6, -6.8), (1.9, 5.6, -7.4), (1.3, 3.2, -8.8), (0.8, 4, -6.6), (0.6, 6.2, -8.6))], shade(PALE, 0.88))
    for x, z, h, w in ((-9.6, -9, 4.4, 3.4), (-10.4, -5, 2.4, 3), (-6, -9.6, 2, 2.8), (-10, -0.6, 1.6, 2.6)):
        cut_box(s, (x - w / 2, x + w / 2), (0.05, h), (z - w / 2, z + w / 2), tone((STONE, CLAY)[int(h) % 2], 0.08), 0.25)
    for k, (x, z) in enumerate(((5.2, -1), (4.6, 0.6), (-4.8, 0))):
        s.rock((x, 0.5, z), (1.5, 1.2, 1.3), tone(STONE), k)
    bench(s, 10, 0.6, 5.4)
    for k in range(3):
        s.beam((8.4 + k * 1.5, 3.62, -0.2), (8.8 + k * 1.5, 3.62, 1.4), 0.36, (FOOT, METAL, PALE)[k], 5)

    def pick(o):
        plate(o, [(-0.3, -2.4), (0.3, -2.4), (0.3, 1.8), (-0.3, 1.8)], (0, 0.45), WOOD)
        for q in (-1, 1):
            plate(o, [(0, 2.2), (0, 1.3), (q * 1.4, 1.7), (q * 1.4, 1), (q * 2.6, 0.1)], (0, 0.65), PALE)
    return figure(s, pick)


def tanner():
    """Hides drawn tight in hoops of reed, and vats of dye."""
    s = Shape()
    hide = [(-1.7, 2.2), (1.7, 2.2), (2.2, 0.8), (-2.2, 0.8), (1.9, -1.2), (-1.9, -1.2), (0.8, -2.4), (-0.8, -2.4)]
    for x, z, y, c, yaw in ((-8.4, -2, 6, 0xA8744A, 26), (0, -5.6, 7.4, TEAL, 0), (8.4, -2, 6, PLUM, -26)):
        one = Shape()
        tube(one, [(math.sin(a) * 3.4, math.cos(a) * 3.4, 0) for a in np.linspace(0, 2 * math.pi, 12)], 0.32, METAL, 3)
        plate(one, hide, (-0.12, 0.12), c)
        plate(one, [(a * 0.6, b * 0.6) for a, b in hide], (0.08, 0.24), shade(c, 1.18))
        for a, b in hide[::2] + hide[1::4]:
            k = 3.3 / math.hypot(a, b)
            one.beam((a, b, 0), (a * k, b * k, 0), 0.14, PALE, 3)
        for q in (-1, 1):
            reed(one, (q * 3, -y + 0.05, -0.8), (q * 4, -y / 2, -0.2), (q * 2.2, 4.6, 0), 0.8, PALE, PALE, 4, 4)
        s.add(one, (x, y, z), yaw)
    for x, z, c in ((-11, -9.4, TEAL), (-6.6, -9.8, PINK), (11, -9.4, 0xB9803F)):
        lathe(s, (x, 0, z), [(1.8, 0.05), (2.1, 1.4), (2.2, 1.5), (2.2, 2.9), (1.8, 3)], lambda i, k: (tone(WOOD, 0.08), METAL, tone(WOOD, 0.08), PALE)[i], 9)
        s.cylinder((x, 2.9, z), 1.7, 0.3, c, 9)
    tube(s, [(2, 11.6, -11.4), (5.6, 11.2, -11.4), (9.2, 11.8, -11.4)], 0.24, METAL, 4)
    for k in range(4):
        s.hull([(2.4 + k * 1.7 + a, y, z) for a in (0, 1.35) for y, z in ((11.5, -11.6), (11.5, -11.2), (4.6 + k % 2 * 1.6, -11.1), (4.6 + k % 2 * 1.6, -10.8))], tone((0xA8744A, PINK, 0x85603F, TEAL)[k], 0.07))

    def skin(o):
        plate(o, [(-1.1, 1.3), (1.1, 1.3), (1.4, -0.8), (-1.4, -0.8)], (0, 0.5), PALE)
        for q in (-1, 1):
            plate(o, [(q * 0.8, 1.3), (q * 1.1, 0.2), (q * 2.6, 2.1), (q * 2, 2.5)], (0, 0.5), PALE)
            plate(o, [(q * 1.2, -0.8), (q * 0.4, -0.8), (q * 2.3, -2.1), (q * 1.7, -2.5)], (0, 0.5), PALE)
        plate(o, [(-0.5, 1.2), (0.5, 1.2), (0.35, 2.5), (-0.35, 2.5)], (0, 0.5), PALE)
    return figure(s, skin)


def potter():
    """A kiln like a wasp's nest, a wheel, and shelves of jars."""
    s = Shape()
    lathe(s, (-7.6, 0, -5.4), [(4.6, 0.05), (4.9, 0.7), (4.4, 0.9), (5, 3), (4.4, 5.6), (4.7, 5.8), (3.3, 8.6), (3.5, 8.8), (1.6, 11), (1.1, 14.6), (1.6, 15.2)],
          lambda i, k: (FOOT, METAL, tone(CLAY, 0.08), tone(CLAY, 0.08), METAL, tone(shade(CLAY, 0.9), 0.08), METAL, tone(shade(CLAY, 0.8), 0.08), FOOT, METAL)[i], 9)
    tube(s, [(-7.5, 3.6, -1.4), (-7.5, 3.6, 0.3)], (3, 2.8), METAL, 9)
    tube(s, [(-7.5, 3.6, 0), (-7.5, 3.6, 0.5)], (2.2, 2.2), FOOT, 9)
    lathe(s, (3, 0, -2.4), [(1.9, 0.05), (1.8, 0.5), (0.6, 0.8), (0.6, 2.1), (2.1, 2.5), (2.1, 2.9)], lambda i, k: (FOOT, WOOD, WOOD, METAL, PALE)[i], 9)
    jar(s, (3, 2.92, -2.4), 1.5, CLAY)
    slab(s, (4.2, 13), (0.05, 11), (-12, -11.7), DEEP)
    for y in (0.6, 4.2, 7.8):
        slab(s, (4, 13.2), (y, y + 0.4), (-11.9, -9.2), PALE)
        for k in range(3):
            jar(s, (5.6 + k * 3, y + 0.4, -10.5), rng.uniform(0.95, 1.2), (TEAL, CLAY, PLUM, STRAW, BLUSH)[(k + round(y)) % 5])
    for x in (3.9, 13.3):
        reed(s, (x, 0, -9.6), (x, 6, -9.2), (x, 12.6, -11), 0.7)
    jar(s, (11.2, 0.05, -1.6), 1.9, MIST)

    def pot(o):
        plate(o, [(-0.9, -2.3), (0.9, -2.3), (1.9, -0.5), (-1.9, -0.5), (1.6, 0.8), (-1.6, 0.8), (0.7, 1.4), (-0.7, 1.4)], (0, 0.6), PALE)
        plate(o, [(-0.6, 1.3), (0.6, 1.3), (1.2, 2.3), (-1.2, 2.3)], (0, 0.5), PALE)
        plate(o, [(-1.8, -0.4), (1.8, -0.4), (1.75, 0.2), (-1.75, 0.2)], (0.5, 0.75), PINK)
    return figure(s, pot)


def craft_light():
    """Two fine curls of marsh light, one rising through the other: what lifts and holds. Its origin is its middle."""
    s = Shape()
    for start, r, turns, c in ((0, 2.3, 1.7, LIGHT), (2.4, 1.6, 1.3, shade(LIGHT, 1.1))):
        t = np.linspace(0, 1, 22)
        tube(s, [(math.sin(start + a * turns * 2 * math.pi) * r * (1 - 0.35 * a), 3.4 * (a - 0.5), math.cos(start + a * turns * 2 * math.pi) * r * (1 - 0.35 * a)) for a in t], 0.02 + 0.13 * np.abs(np.sin(np.pi * t)) ** 0.6, c, 3)
    return s


def fire():
    s = Shape()
    for x, z, h in ((-1.1, 0, 1.9), (-0.4, 0.3, 2.9), (0.4, 0, 3.6), (1.1, 0.2, 2.3)):
        s.hull([(x + a * 0.55, 0.05 + b * h, z + c * 0.45) for a, b, c in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


# ---------------------------------------------------------------- stores
def crate(s, at, w, c, yaw=0):
    one, h = Shape(), w / 2
    slab(one, (-h, h), (0, w), (-h, h), c)
    for y in (0.12 * w, 0.74 * w):
        slab(one, (-h - 0.1, h + 0.1), (y, y + 0.14 * w), (-h - 0.1, h + 0.1), PALE)
    return s.add(one, at, yaw)


def sack(s, at, c, r=1.2):
    return lathe(s, at, [(0.8 * r, 0), (1.1 * r, 0.5 * r), (0.95 * r, 1.4 * r), (0.35 * r, 1.9 * r), (0.55 * r, 2.3 * r)], lambda i, k: (c, c, shade(c, 0.92), METAL)[i], 7)


def crates():
    """A stack for one side of a storehouse, about 9 wide and 7 deep. Its origin is the middle of its foot."""
    s = Shape()
    crate(s, (-2.6, 0.05, -1.4), 3.7, WOOD, 4)
    crate(s, (1.6, 0.05, -1.6), 3.5, shade(WOOD, 1.2), -7)
    crate(s, (-0.9, 3.72, -1.6), 3, CLAY, 14)
    crate(s, (-2.8, 0.05, 1.9), 2, MIST, 20)
    ringed(s, (4.6, 0.05, -0.2), 1.3, 3.6, WOOD)
    jar(s, (2.4, 3.6, -1.4), 1.0, TEAL)
    sack(s, (0.4, 0.05, 2.2), STRAW)
    sack(s, (2.8, 0.05, 1.8), shade(STRAW, 0.9), 1)
    return s


def stalls():
    """Three open stalls for the marsh's beasts, each with a trough of standing water. Full size for a shell scaled 1.18."""
    s = Shape()
    for x in (-12.2, -4.2, 4.2, 12.2):
        s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((0.05, -10.6), (6.4, -10.6), (0.05, -1.8), (3.8, -1.8), (4.6, -6))], WOOD)
        tube(s, [(x, 6.6, -10.6), (x, 4.8, -6), (x, 4, -1.7)], 0.45, METAL, 4)
        reed(s, (x, 0, -1.6), (x, 4, -1.1), (x, 8.6, -2), 1.1)
    for x in (-8.2, 0, 8.2):
        s.hull([(x + a, y, z) for a, z, y in ((-3, -10.6, 3), (3, -10.6, 3), (-3, -8.4, 3), (3, -8.4, 3), (-2.5, -10.6, 0.8), (2.5, -10.6, 0.8), (-2.5, -9, 0.8), (2.5, -9, 0.8))], STONE)
        s.hull([(x + a, y, z) for a in (-2.6, 2.6) for y, z in ((2.9, -8.7), (3.9, -9.4), (3.3, -10.4), (2.9, -10.4))], WATER)
        s.rock((x + 1.2, 0.5, -5.6), (3.2, 1.2, 2.8), tone(STRAW, 0.06), 9)
        s.rock((x - 1.4, 0.4, -4.6), (2.4, 0.9, 2), tone(STRAW, 0.06), 4)
    for x in (-4.2, 4.2):  # saddles
        s.hull([(x + a, y, z) for a, y, z in ((-1.1, 4.1, -3), (1.1, 4.1, -3), (-1.1, 4.4, -5.4), (1.1, 4.4, -5.4), (0, 5.6, -3.4), (0, 6, -5.4), (0, 5.2, -4.4))], PINK)
    return s


def silo():
    """A great gourd holds the grain, held up in a claw of reeds; it runs out below in a steady stream. For a shell scaled 1.18."""
    s, z = Shape(), -4.4
    lathe(s, (0, 0, z), [(0.6, 5), (1, 5.4), (4.4, 7.4), (5.2, 10), (4.9, 11), (5.1, 11.2), (3.6, 14), (1.5, 16.6), (1.3, 19), (1.9, 19.6)],
          lambda i, k: (METAL, shade(MOSS, 1 + 0.1 * (k % 2)), (MOSS, shade(MOSS, 1.25))[k % 2], (MOSS, shade(MOSS, 1.2))[k % 2], METAL, (MOSS, shade(MOSS, 1.25))[k % 2], MOSS, WOOD, METAL)[i], 10)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = np.array((math.sin(a), 0, math.cos(a)))
        reed(s, d * 7 + (0, 0, z), d * 7.2 + (0, 7, z), d * 4.6 + (0, 14, z), 1.4, PALE, METAL, 5, 6)
    lathe(s, (0, 0, z), [(3.8, 0.05), (2.9, 1), (1.6, 2.1), (0.4, 3.2), (0.26, 5.2)], lambda i, k: tone(STRAW, 0.07), 9)
    for x, q, r in ((-10.4, 1.5, 1.4), (-10.8, -1.6, 1.2), (10.6, 1, 1.3), (10.8, -2.2, 1.4), (-9.6, -8.6, 1.5)):
        sack(s, (x, 0.05, q), tone(STRAW, 0.06), r)
    return s


# ---------------------------------------------------------------- the inn, on the shell scaled 1.43
def inn_roof():
    """A leaf roof with two smaller leaves stacked over it, a lantern room between them and the house's cup over the door."""
    s = leaf(PLUM, shade(PLUM, 1.25))
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y in ((5.6, 6), (5, 14)) for z in (-7.4, 0.6)], WOOD)
    for x in (-3.3, 0, 3.3):
        for z, f in ((0.5, 1), (-7.3, -1)):
            plate(s, [(x - 1.2, 10.4), (x + 1.2, 10.4), (x + 1, 12.6), (x - 1, 12.6), (x, 13.3)], sorted((z, z + f * 0.45)), GLASS)
    for x in (-5.4, 5.4):
        for z in (-5.4, -1.6):
            s.hull([(x + a, y, z + b) for a in (-0.35, 0.35) for b, y in ((-1.2, 10.4), (1.2, 10.4), (-1, 12.6), (1, 12.6))], GLASS)
    for up, wide, lo, hi, c in ((13.4, 8.2, -10.6, 4.4, PLUM), (16.8, 4.8, -7.6, 3.2, TEAL)):
        grid = []
        for t in np.linspace(0, 1, 6):
            half, z = wide * math.sin(math.pi * (0.16 + 0.80 * t)) ** 0.7, lo + (hi - lo) * t
            sweep = 2.6 * max(0, t - 0.6) / 0.4 + 1.2 * max(0, 0.3 - t) / 0.3
            row = [(half * a, up + sweep * 0.8 + 3.2 * b, z) for a, b in ((1.05, 0.12), (0.9, 0), (0.5, 0.7), (0, 1))]
            grid.append(([(x, y, q) for x, y, q in row] + [(-x, y, q) for x, y, q in row[-2::-1]])[::-1])
        sheet(s, grid, 0.45, lambda i, j, c=c: tone(shade(c, 1.15 if (i + j) % 2 else 0.95), 0.03))
        tube(s, [(0, up + 3.4 + y, z) for y, z in ((1.6, lo - 0.4), (0.2, lo + 4), (0.2, hi - 5), (2.3, hi), (3.8, hi + 0.8))], (0.12, 0.5, 0.55, 0.4, 0.06), lambda i, k: METAL if i in (0, 3) else PALE, 5)
    z = 7.2  # the cup: this is the inn
    s.hull([(x, y + 4.6, q) for x, y in disc(3.3, sides=12) for q in (z - 0.5, z)], DEEP)
    tube(s, [(math.sin(a) * 3.4, 4.6 + math.cos(a) * 3.4, z - 0.2) for a in np.linspace(0, 2 * math.pi, 13)], 0.36, METAL, 4)
    plate(s, [(-1.5, 2.9), (0.9, 2.9), (1.1, 5.4), (-1.7, 5.4)], (z - 0.1, z + 0.4), PALE)
    plate(s, [(-1.8, 5.2), (1.2, 5.2), (0.9, 6.2), (-1.4, 6.2), (-0.4, 6.7)], (z - 0.1, z + 0.6), FOAM)
    tube(s, [(0.9, 5, z + 0.2), (2.1, 4.8, z + 0.2), (2.1, 3.7, z + 0.2), (0.9, 3.4, z + 0.2)], 0.24, PALE, 4)
    for q in (-1, 1):
        reed(s, (q * 3.2, 5.4, z - 0.3), (q * 4.6, 6.6, z - 0.9), (q * 5.8, 6.4, FZ), 0.6, PALE, PALE, 4, 4)
    pot = Shape()  # a teapot, tipped, fills a cup on the porch with nobody near
    stripes = (FOOT, TEAL, shade(TEAL, 1.2), PALE, shade(TEAL, 1.2), TEAL, METAL, METAL)
    lathe(pot, (0, 0, 0), [(0.7, -1.3), (1.0, -1.25), (1.55, -0.7), (1.75, 0), (1.62, 0.55), (1.2, 1.05), (0.7, 1.25), (0.62, 1.4), (0.1, 1.75)], lambda i, k: tone(stripes[i], 0.03), 18)
    ball(pot, (0, 1.95, 0), 0.26, PINK, 8, 4)
    tube(pot, [(1.3, -0.5, 0), (2.1, -0.1, 0), (2.5, 0.7, 0), (3.0, 1.2, 0)], (0.5, 0.38, 0.26, 0.22), lambda i, k: METAL if i == 2 else TEAL, 9)
    tube(pot, [(-1.4, 0.8, 0), (-2.2, 1.2, 0), (-2.7, 0.5, 0), (-2.4, -0.4, 0), (-1.5, -0.7, 0)], 0.18, METAL, 7)
    c, n = math.cos(-0.62), math.sin(-0.62)
    pot.verts = [(x * c - y * n, x * n + y * c, w) for x, y, w in pot.verts]
    s.add(pot, (-11.4, -6.1, 8.2))
    spout = (-11.4 + 3.0 * c - 1.2 * n, -6.1 + 3.0 * n + 1.2 * c, 8.2)
    tube(s, [spout, (spout[0] + 0.45, spout[1] - 0.5, 8.2), (spout[0] + 0.6, spout[1] - 2, 8.2), (spout[0] + 0.62, -12.0, 8.2)], (0.16, 0.2, 0.16, 0.22), lambda i, k: (RIPPLE, WATER)[k % 2], 6)
    x = spout[0] + 0.62
    lathe(s, (x, -14.2, 8.2), [(0.95, 0.02), (1.3, 0.12), (1.2, 0.3), (0.55, 0.5), (0.9, 0.9), (1.2, 1.7), (1.22, 2.3), (1.08, 2.3), (1.0, 1.95), (0.02, 1.97)], lambda i, k: (METAL, METAL, PALE, PALE, PINK if k % 2 else PALE, PALE, METAL, PALE, shade(CLAY, 0.8))[i], 16)
    tube(s, [(x - 1.1, -12.2, 8.2), (x - 1.8, -12.3, 8.2), (x - 1.8, -13.0, 8.2), (x - 0.95, -13.2, 8.2)], 0.14, PALE, 6)
    return s


def inn_bar():
    """The long counter against the right wall, casks behind it. Its keeper stands between, facing -X."""
    s = Shape()
    for k in range(7):
        z0 = -5.6 + k * 1.6
        s.hull([(x, y, z) for z in (z0 + 0.04, z0 + 1.56) for x, y in ((0.7, 0.05), (0.7, 3.2), (-0.7, 0.05), (-1.1, 1.6), (-0.9, 3.2))], tone((STRAW, MIST, CLAY)[k % 3], 0.05))
    cut_box(s, (-1.6, 1.1), (3.2, 3.8), (-6, 6), PALE, 0.15)
    slab(s, (-1.45, 0.9), (2.9, 3.25), (-5.8, 5.8), METAL)
    for k in range(4):
        lathe(s, (-3.3, 0, -4.6 + k * 3), [(0.7, 0.05), (0.35, 1.9), (0.95, 2.1), (0.95, 2.5)], lambda i, j: (METAL, METAL, PINK)[i], 6)
    for z in (-4, -1.2, 2.6):
        lathe(s, (-0.3, 3.8, z), [(0.32, 0), (0.45, 0.8)], METAL, 6)
    for y in (0.3, 4.6):  # casks on their sides, on two racks
        slab(s, (4.2, 6.6), (y, y + 0.4), (-5.8, 5.8), WOOD)
        for z in (-3.9, 0, 3.9):
            tube(s, [(6.7, y + 2.1, z), (5.4, y + 2.1, z), (4.1, y + 2.1, z)], (1.4, 1.75, 1.4), tone(WOOD, 0.08), 8)
            s.box((4.0, y + 1.6, z), (0.5, 0.6, 0.4), METAL)
    slab(s, (4.4, 6.6), (9, 9.4), (-5.8, 5.8), PALE)
    for k in range(5):
        lathe(s, (5.4, 9.4, -4.8 + k * 2.4), [(0.42, 0), (0.45, 1), (0.16, 1.5), (0.16, 2.1)], (PINK, TEAL, MOSS, PLUM, STRAW)[k % 5], 5)
    return s


def inn_hall():
    """The common room: a round hearth on heron feet, two tables, and two bunks in a leaf of reeds along the back."""
    s = Shape()
    lathe(s, (-9, 0, -1.6), [(3, 0.05), (3.4, 1), (3.6, 1.1), (3.6, 1.6), (2.8, 1.7), (2.6, 1.3)], lambda i, k: (FOOT, METAL, tone(STONE, 0.08), PALE, FOOT)[i], 9)
    for k in range(3):  # its hood
        a = math.radians(60 + 120 * k)
        d = np.array((math.sin(a), 0, math.cos(a)))
        reed(s, d * 4.2 + (-9, 0, -1.6), d * 4.6 + (-9, 6, -1.6), d * 1.6 + (-9, 11, -1.6), 0.9, PALE, METAL, 4, 5)
    lathe(s, (-9, 0, -1.6), [(3, 9), (3.1, 9.4), (1.2, 12), (0.9, 18)], lambda i, k: (METAL, FOOT, FOOT)[i], 9)
    for x, z in ((0.6, -7.6), (-1.4, 1)):
        lathe(s, (x, 0, z), [(1.3, 0.05), (0.45, 0.6), (0.45, 2.5), (2.4, 2.9), (2.3, 3.3)], lambda i, k: (FOOT, WOOD, WOOD, METAL)[i], 8)
        for k in range(4):
            a = math.radians(45 + 90 * k)
            lathe(s, (x + math.sin(a) * 3.6, 0, z + math.cos(a) * 3.6), [(0.6, 0.05), (0.9, 1.8), (0.9, 2.2)], lambda i, j, k=k: (WOOD, (PINK, TEAL)[k % 2])[i], 6)
        lathe(s, (x + 0.6, 3.3, z), [(0.32, 0), (0.44, 0.8)], METAL, 6)
        lathe(s, (x - 0.7, 3.3, z - 0.4), [(0.7, 0), (0.95, 0.25)], PALE, 7)
    for x in (-11.4,):  # bunks, one over the other
        for y in (0.9, 7):
            slab(s, (x - 3.8, x + 3.8), (y, y + 0.7), (-12.8, -8.8), WOOD)
            slab(s, (x - 3.6, x + 3.6), (y + 0.6, y + 1.4), (-12.6, -9), PALE)
            slab(s, (x - 1, x + 3.65), (y + 1.1, y + 1.7), (-12.65, -8.95), (TEAL, PLUM)[y > 1])
        for q in (-1, 1):
            reed(s, (x + q * 4, 0, -9), (x + q * 4.3, 6, -8.8), (x + q * 3.6, 12.6, -9.4), 0.8)
        for y in (2.4, 3.6, 4.8, 6):
            slab(s, (x + 4.4, x + 6), (y, y + 0.3), (-9.4, -8.9), METAL)
        for q in (4.3, 6.1):
            s.beam((x + q, 0.1, -8.8), (x + q, 9.4, -9.4), 0.4, WOOD, 4)
    return s


# ---------------------------------------------------------------- the guard house: a room below, a watch nest over it
def guard_top():
    s = Shape()
    low, high = [(-13.4, -11.2), (13.4, -11.2), (13.4, 6.6), (-13.4, 6.6)], [(-5, -7.4), (5, -7.4), (5, 2.8), (-5, 2.8)]
    for k in range(4):  # the skirt: four slopes of long feathers
        (ax, az), (bx, bz), (cx, cz), (dx, dz) = low[k], low[(k + 1) % 4], high[k], high[(k + 1) % 4]
        n = 7
        rows = []
        for t, y in ((0, -0.2), (0.45, 1.1), (1, 4.4)):
            rows.append([((ax + (bx - ax) * f) * (1 - t) + (cx + (dx - cx) * f) * t, y - (0.7 if t == 0 and i % 2 else 0), (az + (bz - az) * f) * (1 - t) + (cz + (dz - cz) * f) * t) for i, f in enumerate(np.linspace(0, 1, n))])
        sheet(s, rows[::-1], 0.45, lambda i, j: tone((FERN, shade(FERN, 1.25))[(i + j) % 2], 0.04))
        tube(s, [(ax * 1.02, 0, az * 1.02), (ax * 0.7 + cx * 0.3, 1.2, az * 0.7 + cz * 0.3), (cx, 4.8, cz)], (0.4, 0.5, 0.5), PALE, 4)
    lathe(s, (0, 0, -2.3), [(6.2, 3.6), (5.4, 4.6), (6, 6.8), (6.8, 8), (6.9, 8.5), (5.9, 8.5), (5.5, 5.4)], lambda i, k: (WOOD, tone((STRAW, CLAY)[k % 2], 0.05), tone((CLAY, STRAW)[k % 2], 0.05), METAL, METAL, WOOD)[i], 10)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = np.array((math.sin(a), 0, math.cos(a)))
        reed(s, d * 6 + (0, 7.6, -2.3), d * 6.9 + (0, 11, -2.3), d * 5 + (0, 14.2, -2.3), 0.9, PALE, PALE, 4, 4)
    pad(s, (0, 13.4, -2.3), 8, 180, MOSS, shade(MOSS, 1.35))
    lathe(s, (0, 13.2, -2.3), [(4.6, 0.4), (2, 2.4), (0.5, 4.6)], lambda i, k: (FERN, shade(FERN, 1.2))[k % 2], 8)
    for q in (-1, 1):  # two horns for the alarm, and spears of reed
        tube(s, [(q * 4.6, 7.4, 2), (q * 5.4, 9.2, 4.4), (q * 6.4, 9.6, 6.8), (q * 7, 10.6, 8.6)], (0.25, 0.45, 0.8, 1.5), METAL, 7)
        reed(s, (q * 11, -10, 6.4), (q * 11.4, 4, 7), (q * 10.6, 13, 7), 0.8, WOOD, METAL, 4, 5)
    plate(s, [(-2.2, 0.4), (2.2, 0.4), (1.9, -4), (-1.9, -4), (0, -6)], (6.9, 7.2), PINK)  # their pennant
    plate(s, [(-0.35, -4.6), (0.35, -4.6), (0.3, -0.6), (-0.3, -0.6)], (7.1, 7.45), PALE)
    return plate(s, [(-1.2, -1.4), (1.2, -1.4), (0, 0.1)], (7.1, 7.5), PALE)


def guard_room():
    """Two bunks, a rack of spears and shields, and a table with a map of the marsh."""
    s = Shape()
    for q in (-1, 1):
        x = sorted((q * 6.4, q * 10.6))
        cut_box(s, x, (0.9, 1.7), (-8.6, -1.4), WOOD, 0.15)
        cut_box(s, [v - 0.15 * n for v, n in zip(x, (-1, 1))], (1.6, 2.4), (-8.4, -1.6), PALE, 0.25)
        cut_box(s, [v - 0.08 * n for v, n in zip(x, (-1, 1))], (2.1, 2.7), (-5.6, -1.5), (TEAL, PLUM)[q > 0], 0.2)
        for z in (-8.2, -1.8):
            for a in x:
                s.beam((a, 0.05, z), (a, 3, z), 0.5, PALE, 5)
    slab(s, (-4.2, 4.2), (3, 3.4), (-8.7, -7.7), METAL)
    slab(s, (-4.2, 4.2), (0.05, 0.6), (-8.7, -7.3), WOOD)
    for k in range(5):
        x = -3.6 + k * 1.8
        s.beam((x, 0.6, -8), (x, 9.6, -8.3), 0.26, WOOD, 5)
        s.hull([(x + a, y, -8.3 + b) for a, b, y in ((-0.45, 0, 9.8), (0.45, 0, 9.8), (0, 0.18, 9.8), (0, -0.18, 9.8), (0, 0, 11.8), (0, 0, 9.2))], 0xDDE6E0)
    return s


# ---------------------------------------------------------------- the shrine: 34 by 42, a nave of water between ribs
NAVE = 13.0


def shrine_base():
    """Its deck, the bowl, and four benches. y = 0 is the floor."""
    s = Shape()
    slab(s, (-15.4, 15.4), (-1.7, -0.42), (-20, 20), FOOT)
    for k in range(11):
        z = -20.2 + k * 3.67
        s.hull([(x, y, q) for x in (-15.8 + 0.3 * (k % 2), 15.8 - 0.3 * (k % 3) / 2) for y in (-0.6, 0) for q in (z + 0.09, z + 3.58)], tone((STONE, shade(STONE, 1.14), shade(PALE, 0.85))[k % 3], 0.04))
    for x in (-14, 14):
        for z in (-18, -9, 0, 9, 18):
            leg(s, x, z, -21, 1.4, 1.9)
    for z in (-17.6, 17.6):
        leg(s, 0, z, -21, 1.2, 1.9)
    lathe(s, (0, 0, -9.4), [(2.6, 0.05), (1.2, 0.9), (0.9, 2.4), (2.6, 3.4), (3, 3.6), (2.4, 3.6), (1.8, 3.2)], lambda i, k: (FOOT, PALE, PALE, METAL, METAL, WATER)[i], 9)
    for q in (-1, 1):
        for z in (-3.4, 3.4):
            slab(s, sorted((q * 5.6, q * 10.6)), (2, 2.6), (z - 1, z + 1), shade(WOOD, 1.2))
            for x in (6.4, 9.8):
                s.hull([(q * x + a, y, z + b) for y, w in ((0.05, 0.9), (2.05, 0.4)) for a in (-0.25, 0.25) for b in (-w, w)], PALE)
        for k, (z, h) in enumerate(((-13.6, 3.2), (-12.2, 2.2), (-11, 2.7))):
            lathe(s, (q * (6 + k * 0.9), 0.05, z), [(0.6, 0), (0.55, h), (0.2, h + 0.1), (0.05, h + 0.9)], lambda i, j: (PALE, PALE, METAL)[i], 6)
    return s


def shrine_side():
    """Four ribs with water standing between them. Alike on both faces, so it serves both sides. z = 0 is its middle."""
    s = Shape()
    zs = (-14.6, -5, 4.6, 14.2)
    slab(s, (-0.6, 0.6), (0.02, 2.4), (-14.4, 14), shade(STONE, 0.9))
    for f in (-1, 1):
        one = Shape()
        staves(one, (-14 if f > 0 else -14.4, 14.4 if f > 0 else 14), (0.1, 2.5), 0.6, STONE, 9, 0.4)
        s.add(one, yaw=90 * f)
    slab(s, (-1.0, 1.0), (2.4, 2.9), (-14.5, 14.1), METAL)
    for a, b in zip(zs, zs[1:]):
        grid = [[(0.25 + d + (0.5 if y > 16.5 else 0), y, z) for y, d in waves(z, (2.7, 6.2, 7, 11.6, 12.2, 15.9, 17.1))] for z in np.linspace(b - 0.3, a + 0.3, 4)]
        sheet(s, grid, 0.5, lambda i, j: (shade(WATER, 0.88), RIPPLE, WATER, RIPPLE, shade(WATER, 1.08), FOAM)[j], shade(WATER, 0.95))
        reed(s, ((0, 2.6, (a + b) / 2 - 2)), (0, 9, (a + b) / 2 + 0.6), (0, 15.6, (a + b) / 2 + 2.4), 0.8, MOSS, MOSS, 4, 4)
    for z in zs:
        tube(s, [(0, -2.4, z), (0, 8, z), (0, 16, z), (0, 20.4, z)], (1.25, 1.35, 1.2, 0.9), lambda i, k: shade(PALE, 1 - 0.06 * (k % 2)), 6)
        tube(s, [(0, 9, z), (0, 10.4, z)], 1.55, METAL, 6)
    return slab(s, (-0.7, 0.7), (17.4, 18.4), (-15, 14.6), PALE)


def shrine_roof():
    """A leaf over the nave, and two heron's wings raised above it. y = 0 is the wall top, 18 over the floor."""
    s = Shape()
    grid = []
    for t in np.linspace(0, 1, 8):
        z = -18.6 + 38.4 * t
        half = 16 * min(1, (1.12 - t) / 0.42) ** 0.8 if t > 0.7 else 16 - 3 * max(0, 0.12 - t) / 0.12
        ridge, eave = 9.5 + 5.5 * t ** 2, 0.4 + 9 * max(0, t - 0.7) / 0.3
        line = [(half * x, eave + (ridge - eave) * y) for x, y in PROFILE]
        grid.append(([(x, y, z) for x, y in line] + [(-x, y, z) for x, y in line[-2::-1]])[::-1])
    sheet(s, grid, 0.6, lambda i, j: tone(shade(TEAL, 1.14 if (i + j) % 2 else 0.92), 0.03))
    tube(s, [(0, 12.6, -20), (0, 10.4, -16), (0, 11.4, -4), (0, 13, 8), (0, 15.6, 17), (0, 19, 20.2), (0, 21.4, 18.6)], (0.15, 0.8, 0.9, 0.9, 0.8, 0.5, 0.08), lambda i, k: METAL if i > 3 or i == 0 else PALE, 6)
    for q in (-1, 1):
        for layer, (reach, top, c, z0, z1) in enumerate(((1, 28, PALE, -14, 11), (0.7, 21, TEAL, -11, 9.5))):  # wings, swept back
            rows = []
            for k, t in enumerate(np.linspace(0, 1, 11)):
                z = z0 + (z1 - z0) * t
                tall = (0.36 + 0.64 * math.sin(math.pi * (0.12 + 0.7 * t)) ** 1.2) * (1 if k % 2 else 0.88)
                foot = 9.6 + 2.4 * t
                rows.append([(q * (2 + layer * 1.1 + reach * a), foot + (top - foot) * tall * b, z - 5.5 * b ** 1.5) for a, b in ((0, 0), (5.2, 0.32), (8.6, 0.68), (10.4, 1))])
            sheet(s, rows if q < 0 else rows[::-1], 0.5, lambda i, j, c=c: tone(shade(c, 1.06 if (i + j) % 2 else 0.9), 0.02), shade(c, 0.85))
    # The front: water in a pointed frame, high enough to walk under.
    gable(s, 13.9, 1, pointed(10.6, 1.2, 11.6))
    gable(s, -15, -1, pointed(11, -0.35, 8.4), reeds=False)
    return s


def shrine_light():
    """A ring of marsh light round the moon of water behind the bowl, and lamps under the floor that shine up through it."""
    s = Shape()
    tube(s, [(math.sin(a) * 5.6, 8.6 + math.cos(a) * 5.6, -13.4) for a in np.linspace(0, 2 * math.pi, 19)], 0.3, LIGHT, 4)
    for q in (-1, 1):
        for z in (-7, 0, 7, 16):
            slab(s, sorted((q * 11.4, q * 11.9) if z < 15 else (q * 6, q * 9.5)), (-0.2, 0.07), (z - 2.4, z + 2.4) if z < 15 else (16.4, 16.9), WARM)
        slab(s, sorted((q * 12.9, q * 13.4)), (-2.5, -2), (-17, 17), WARM)
    slab(s, (-12, 12), (-2.5, -2), (18.4, 18.9), WARM)
    return s.hull([(x, y, z - 9.4) for x, y, z in ((-0.6, 6, 0), (0.6, 6, 0), (0, 6, 0.6), (0, 6, -0.6), (0, 7.6, 0), (0, 4.8, 0))], LIGHT)


# ---------------------------------------------------------------- where things stand
def skiff():
    """A marsh skiff that took to the air and was tied to the roof, still loaded. Its rope hangs from the bow; the origin is under its middle."""
    s = Shape()
    grid = []
    for t in np.linspace(0, 1, 13):
        x = -7.6 + 15.2 * t
        w = 2.7 * math.sin(math.pi * (0.03 + 0.94 * t)) ** 0.62
        rise = 3.4 * abs(2 * t - 1) ** 3
        grid.append([(x, rise + 2.6 * (1 - math.cos(a)) if abs(a) < 1.6 else 0, w * math.sin(a)) for a in np.linspace(-1.5, 1.5, 9)])
    sheet(s, grid, 0.3, lambda i, j: tone((WOOD, shade(WOOD, 1.25))[(j + i // 4) % 2], 0.05), shade(WOOD, 0.8))
    for j in (0, 8):  # the rail, and the ribs inside
        tube(s, [row[j] for row in grid], 0.3, lambda i, k: METAL if i in (0, 11) else PALE, 6)
    for i in (3, 5, 7, 9):
        tube(s, [(x, y + 0.36, z * 0.9) for x, y, z in grid[i]], 0.16, PALE, 4)
    for x in (-3.6, 2.9):
        worn(s, (x - 0.6, x + 0.6), (1.7, 2.05), (-2.3, 2.3), shade(WOOD, 1.3))
    for x, q in ((-7.6, -1), (7.6, 1)):  # both ends curl like a leaf's tip
        tube(s, [(x - q * 0.5, 2.4, 0), (x, 4, 0), (x + q * 0.5, 5.4, 0), (x + q * 0.2, 6.6, 0), (x - q * 0.7, 6.8, 0), (x - q * 0.9, 6.1, 0)], (0.5, 0.48, 0.4, 0.32, 0.22, 0.08), lambda i, k: METAL if i == 4 else PALE, 7)
    crate(s, (0.6, 0.5, -0.3), 2.1, CLAY, 14)
    sack(s, (-1.7, 0.4, 0.2), STRAW, 1.1)
    jar(s, (4.4, 0.8, 0), 0.8, TEAL)
    tube(s, [(-5.2, 2.5, 2.2), (-3.2, 3.6, 3.2), (0, 1.0, 4.6), (2.2, -1.4, 5.5)], 0.16, WOOD, 5)  # an oar still in its place
    s.hull([(x, y, z + q) for x, y, z in ((2.0, -1.0, 5.2), (2.6, -1.0, 5.9), (3.8, -3.2, 6.0), (4.2, -3.0, 6.6), (3.2, -1.7, 6.3)) for q in (-0.1, 0.1)], shade(WOOD, 1.2))
    lathe(s, (7.0, 4.0, 1.3), [(0.1, -1.5), (0.5, -1.1), (0.62, -0.5), (0.4, 0), (0.1, 0.2)], lambda i, k: METAL if i in (0, 3) else GLASS, 8)
    return tube(s, [(-7.4, 3, 0), (-6.6, 0, 0.3), (-4.4, -3, 0.2), (-4.2, -7.4, -0.2), (-4.6, -14, 0)], 0.16, STRAW, 5)


def rod():
    """A rod props itself up on a porch and fishes in the wall: the carp has just come out of the pane. Its origin is the foot of the pane."""
    s = Shape()
    lathe(s, (2.7, 0.02, 4.1), [(1.0, 0), (1.05, 0.2), (0.85, 1.2), (1.0, 1.9), (0.8, 1.95), (0.7, 1.5)], lambda i, k: (METAL, tone(WOOD, 0.08), tone(WOOD, 0.08), METAL, FOOT)[i], 12)  # the bucket it leans in
    tube(s, [(2.8, 0.3, 4.2), (2.5, 3, 4.5), (2.1, 6, 4.6), (1.5, 9, 4.2), (0.9, 11, 3.2), (0.4, 11.6, 2.2)], (0.28, 0.24, 0.19, 0.14, 0.09, 0.05), lambda i, k: (METAL, WOOD, STRAW, STRAW, PINK)[i], 6)
    loop(s, [(2.05 + math.sin(a) * 0.5, 3.4 + math.cos(a) * 0.5, 4.3) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.16, METAL, (0, 0, 1))
    s.beam((0.4, 11.6, 2.2), (0.15, 8.6, 2.45), 0.07, FOAM, 3)
    fish(s, [(-1.1, 5.4, -0.3), (-0.9, 6.0, 0.3), (-0.6, 6.7, 0.9), (-0.3, 7.4, 1.5), (0, 8.0, 2.0), (0.12, 8.4, 2.35), (0.16, 8.6, 2.55)], 1.0, PINK, FOAM)
    for r in (1.5, 2.3):  # rings on the standing water where it broke through
        loop(s, [(-1.0 + math.sin(a) * r * 0.82, 6.0 + math.cos(a) * r, 0.32) for a in np.linspace(0, 2 * math.pi, 15)[:-1]], 0.13, FOAM, (0, 0, 1), 4)
    for x, y, z, r in ((-2.2, 7.6, 0.9, 0.24), (-1.9, 5.0, 1.2, 0.18), (0.4, 5.6, 1.0, 0.26), (-0.2, 4.6, 0.8, 0.16), (-2.4, 6.2, 1.3, 0.16)):
        ball(s, (x, y, z), r, RIPPLE, 6, 4, 1.3)
    return s


def hammer():
    """The smith's hammer, twice the size of a hand's, striking on its own. Its origin is the middle of its head."""
    s = Shape()
    tube(s, [(-1.5, 0, 0), (-1.35, 0, 0), (-0.8, 0, 0), (-0.55, 0, 0), (0.55, 0, 0), (0.8, 0, 0), (1.3, 0, 0), (1.45, 0, 0)], (0.7, 0.86, 0.86, 0.68, 0.68, 0.9, 0.9, 0.74), lambda i, k: METAL if i in (2, 4) else tone(FOOT, 0.05), 12)
    one = Shape()
    tube(one, [(0, 0.95, 0), (0, 0.6, 0), (0, -1.4, 0), (0, -2.6, 0), (0, -4, 0), (0, -4.7, 0), (0, -4.9, 0)], (0.2, 0.3, 0.26, 0.36, 0.3, 0.42, 0.1), lambda i, k: PINK if i == 3 else METAL if i > 4 else WOOD, 8)
    for y in (-2.8, -3.3, -3.8):
        tube(one, [(0, y - 0.1, 0), (0, y + 0.1, 0)], 0.41, METAL, 8)
    s.add(one)
    c, n = math.cos(0.9), math.sin(0.9)  # its handle points up and away, as if a hand had it
    s.verts = [(x, y * -n - z * c, y * c - z * n) for x, y, z in s.verts]
    return s


def scatter(found, places):
    """Stones, reeds, flowers and banked mud round some of the lots, laid on the land itself, as one mesh in the world's own axes about
    the middle of those lots. It lies clear of the steps and stays inside the lot, but for the path before the door."""
    s, mid = Shape(), np.mean([r["at"] for r in found], 0)

    def land(r, x, z):
        u, v = spot(r, x, z)
        return np.array((u - mid[0], ground(u, v), v - mid[1]))

    def stone(r, x, z, size):
        c, n, a0 = land(r, x, z), rng.integers(5, 8), rng.uniform(0, 6)
        rim, top = [], []
        for k in range(n):
            a, q = a0 + 2 * math.pi * k / n, size * rng.uniform(0.75, 1.15)
            u, v = c[0] + math.sin(a) * q * 1.2, c[2] + math.cos(a) * q
            rim.append((u, ground(u + mid[0], v + mid[1]) - 0.35, v))
        high = max(y for _, y, _ in rim) + 0.35 + rng.uniform(0.14, 0.3)
        top = [(c[0] + (u - c[0]) * 0.84, high, c[2] + (v - c[2]) * 0.84) for u, _, v in rim]
        shade_ = tone((STONE, shade(STONE, 1.14), shade(PALE, 0.86))[rng.integers(3)], 0.07)
        s.poly(rim + top, [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], [shade_] + [shade(shade_, 0.8)] * n)

    def blade(c, a, tall, lean, c1, wide=0.26):
        d, w = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a))) * wide
        b, e = c - (0, 0.4, 0), c + d * lean + (0, tall, 0)
        s.poly([b + w, b - w, b + d * wide * 1.4, e], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], [c1, shade(c1, 1.15), shade(c1, 0.82)])

    def tuft(r, x, z, n, tall):
        c, g = land(r, x, z), (MOSS, shade(MOSS, 1.25), FERN, shade(FERN, 1.2))[rng.integers(4)]
        for k in range(n):
            blade(c + (rng.uniform(-0.5, 0.5), 0, rng.uniform(-0.5, 0.5)), rng.uniform(0, 6.28), tall * rng.uniform(0.7, 1.15), tall * rng.uniform(0.2, 0.5), tone(g, 0.06))

    def flowers(r, x, z):
        c, hue = land(r, x, z), (PINK, BLUSH, FOAM)[rng.integers(3)]
        for k in range(3):
            h = c + (rng.uniform(-0.9, 0.9), rng.uniform(0.7, 1.4), rng.uniform(-0.9, 0.9))
            ring = [h + (math.sin(a) * 0.42, 0.16, math.cos(a) * 0.42) for a in (0, 1.57, 3.14, 4.71)]
            s.poly([h - (0, 1.9, 0), *ring, h + (0, 0.02, 0)], [(5, 1 + j, 1 + (j + 1) % 4) for j in range(4)] + [(0, 1 + (j + 1) % 4, 1 + j) for j in range(4)], [tone(hue, 0.05)] * 4 + [shade(MOSS, 1.1)] * 4)

    for r in found:
        k, half = r["k"], r["wide"] / 2
        side = (DX if r["kind"] != "faith" else 15.8) * k
        end = r["front"] + RUN * min(k, 1.2) * r["steps"] if r.get("pick", ("",))[0] != "HERON" else 16.4 * k
        for n in range(places["stone"]):  # flat stones wander from the last step out, wide at the foot of it
            t = n / places["stone"]
            stone(r, rng.uniform(-1, 1) * (4.6 - 1.6 * t) * k, end + 0.7 + 7.5 * t + rng.uniform(-0.4, 0.4), rng.uniform(0.7, 1.35))
        for q in (-1, 1):
            for n in range(places["bank"]):  # mud banked against the feet at the front corners, with a stone on it
                x, z = q * (side - 2.6 * n - rng.uniform(0.4, 1.4)), r["front"] + rng.uniform(0.2, 1.1)
                c, m = land(r, x, z), 7
                ring = [(c[0] + math.sin(a) * w, 0, c[2] + math.cos(a) * w * 0.8) for a in np.linspace(0, 2 * math.pi, m + 1)[:-1] for w in (rng.uniform(1.4, 2.1),)]
                ring = [(u, ground(u + mid[0], v + mid[1]) - 0.15, v) for u, _, v in ring]
                inner = [((u + c[0]) / 2, (y + c[1]) / 2 + 0.55, (v + c[2]) / 2) for u, y, v in ring]
                mud = tone(shade(FOOT, 1.25), 0.05)
                s.poly(ring + inner + [c + (0, 0.7, 0)], [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)], [shade(mud, 0.94 + 0.04 * (j % 3)) for j in range(m)] + [shade(mud, 1.1)] * m)
                stone(r, x + 1.3 * q, z + 0.9, rng.uniform(0.5, 0.8))
            for n in range(places["tuft"]):
                along = rng.uniform(-r["deep"] / 2, r["front"])
                tuft(r, q * (min(half, side + 0.5) - rng.uniform(0, 0.5)), along, 4, rng.uniform(1.6, 3.4))
            tuft(r, q * rng.uniform(6.6, side / k) * k, r["front"] + rng.uniform(0.8, 1.6), 6, rng.uniform(2, 4.2))
            tuft(r, q * rng.uniform(5.8, 7) * min(k, 1.2), end + rng.uniform(0, 1), 4, 1.5)
            flowers(r, q * rng.uniform(7, 11) * k, r["front"] + rng.uniform(1.2, 2.4))
            flowers(r, q * rng.uniform(6, 7.4) * min(k, 1.2), end - rng.uniform(-1.4, 1.5))
    return s, mid


def lots():
    return json.loads((ROOT / "assets/source/world/continent/reedwick.json").read_text(encoding="utf-8"))["lots"]


def spot(r, x, z):
    p = turn((x, 0, z), r["yaw"])
    return r["at"][0] + p[0], r["at"][1] + p[2]


def survey(r):
    """Floor height and scale of a lot. The floor clears the ground everywhere under the deck and just before it; on a level lot it is
    raised a little more, so that legs and light show under it."""
    size = min(r["wide"] / 34, r["deep"] / 42) if r["kind"] == "faith" else min(r["wide"] / 28, r["deep"] / 22)
    r["k"] = size
    w, d = (15.8, 20.05) if r["kind"] == "faith" else (DX, DZ)
    r["front"] = d * size
    under = [ground(*spot(r, x * size, z * size)) for x in np.linspace(-w, w, 9) for z in np.linspace(-d, d, 9)]
    before = [ground(*spot(r, x, r["front"] + z)) for x in (-5, 0, 5) for z in (0.5, 2)]
    r["drop"] = max(under) - min(under)
    top = max(*under, *before)
    r["floor"] = top + 0.35 + max(0.0, 2.3 - 0.4 * max(r["drop"], top - min(before)))
    k, tread = 1, min(size, 1.2)
    while k < 8 and min(ground(*spot(r, x, r["front"] + RUN * k * tread)) for x in (-5, 0, 5)) < r["floor"] - RISE * k * tread:
        k += 1
    r["steps"] = k


def at_lot(kit, r):
    """Put a mesh on a lot, in the lot's own axes and studs. Heights count from the floor."""
    def put(mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        u, v = spot(r, x, z)
        return kit.place(mesh, u, v, r["yaw"] + yaw, y=r["floor"] + y, scale=round(scale, 4))
    return put


def stock(kit, goods, only=None, scale=1.0):
    """Set stand-ins out on the host placed last. The game later puts real items in the same slots."""
    host = next(k for k in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[k]["mesh"]])
    p = kit.placements[host]
    kit.meshes[goods]["stand_in"] = True
    for slot, spec in kit.meshes[p["mesh"]]["slots"].items():
        if spec["kind"] == "keeper" or only and slot not in only:
            continue
        q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
        kit.place(goods, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1], scale=round(p["scale"] * scale, 4))
        kit.placements[-1].update(of=host, slot=slot)


def flight(put, r, at=None):
    put("RH_STEPS" if r["steps"] <= 4 else "RH_STEPS_LONG", 0, 0, r["front"] + 0.02 if at is None else at, scale=min(r["k"], 1.2))


def shell(put, r, wall, roof, closed):
    """Deck, steps, light and walls. closed puts a home's front in, and hangs its doors open."""
    k = r["k"]
    for mesh in ("RH_DECK", "RH_UNDER_GLOW", "RH_BACK", "RH_LINTEL", roof):
        put(mesh, 0, (H + 0.05) * k if mesh == roof else 0, scale=k)
    flight(put, r)
    for q in (-1, 1):
        put(f"RH_SIDE_{wall}", q * W * k, scale=k)
        if closed:
            put("RH_FRONT", q * 7.75 * k, 0, FZ * k, scale=k)
    put("RH_WATER", 0, 0.7 * k, BZ * k, scale=k)


def goods_of(name):
    return dict(Weapons="SWORD", Armour="SHIELD", Potions="FLASK", Food="LOAF", Maps="SCROLL", Trinkets="TRINKET")[name]


def shop(kit, put, r, n):
    k, goods = r["k"], f"RH_GOOD_{goods_of(r['name'])}"
    shell(put, r, "AB"[n % 2], f"RH_LEAF_{('MOSS', 'FERN')[n % 2]}", False)
    put("RH_SIGN", 0, 18.3 * k, 6.6 * k, scale=k)
    stock(kit, goods, scale={"SWORD": 1.45, "SHIELD": 1.4, "FLASK": 1.7, "LOAF": 1.8, "SCROLL": 1.6, "TRINKET": 1.8}[goods_of(r["name"])])
    put("RH_COUNTER", -3.8 * k, 0, 2.6 * k, scale=k)
    stock(kit, goods, scale=0.8)
    for q in (-1, 1):
        put("RH_SHELF", q * 7.6 * k, 0, (BZ + 0.75) * k, scale=k)
        stock(kit, goods)
    put("RH_PEDESTAL", 9.2 * k, 0, -2.2 * k, scale=k)
    stock(kit, goods, scale=1.15)


def craft(kit, put, r, n):
    k = r["k"]
    shell(put, r, "AB"[n % 2], f"RH_VAULT_{('TEAL', 'PLUM')[n % 2]}", False)
    put("RH_SIGN", 0, 17.45 * k, 6.45 * k, scale=k)
    put(f"RH_{r['name'].upper()}", scale=k / 1.33)
    x, y, z = dict(Smith=(8.6, 10.6, -2), Carpenter=(-1, 10.4, -3), Mason=(0, 11.6, -3), Tanner=(0, 13, -4), Potter=(3, 8.4, -2.4))[r["name"]]
    put("RH_CRAFT_GLOW", x * k / 1.33, y * k / 1.33, z * k / 1.33)
    if r["name"] == "Smith":
        put("RH_HAMMER", 0.8 * k / 1.33, 6.2 * k / 1.33, -1.5 * k / 1.33)
        put("RH_CRAFT_GLOW", 0.8 * k / 1.33, 8.6 * k / 1.33, -0.4 * k / 1.33, scale=0.6)
    if r["name"] == "Carpenter":
        put("RH_CRAFT_GLOW", 7.0 * k / 1.33, 6.2 * k / 1.33, -8.6 * k / 1.33, scale=0.6)
    if r["name"] in ("Smith", "Potter"):
        put("RH_FIRE_GLOW", -7.5 * k / 1.33, 2.0 * k / 1.33, 0.95 * k / 1.33, scale=0.95)


def store(kit, put, r, n):
    k = r["k"]
    shell(put, r, "BA"[n % 2], ("RH_LEAF_PLUM", "RH_VAULT_TEAL", "RH_LEAF_FERN")[n % 3], False)
    if r["name"] == "Stables":
        put("RH_STALLS", scale=k / 1.18)
    elif r["name"] == "Granary":
        put("RH_SILO", scale=k / 1.18)
    else:
        put("RH_CRATES", -8 * k, 0, -5 * k, 6)
        put("RH_CRATES", 8 * k, 0, -5.6 * k, 184)
        put("RH_SKIFF", 5 * k, 33.5 * k, 1 * k, 16, scale=1.1)
        put("RH_CRAFT_GLOW", 5 * k, 32 * k, 1 * k, scale=1.6)


def inn(put, r):
    k = r["k"]
    shell(put, r, "A", "RH_INN_ROOF", True)
    put("RH_INN_HALL")
    put("RH_INN_BAR", 9, 0, -3.6)
    put("RH_FIRE_GLOW", -9, 1.3, -1.6, scale=1.3)
    put("RH_CRAFT_GLOW", -11.4 * k, 8.2 * k, 8.2 * k, scale=1.05)


def shrine(put, r):
    k = r["k"]
    put("RH_SHRINE_BASE", scale=k)
    for q in (-1, 1):
        put("RH_SHRINE_SIDE", q * NAVE * k, scale=k)
    put("RH_BACK", 0, 0, (-14.9 + 9.6 * 1.16) * k, scale=k * 1.16)
    put("RH_WATER", 0, 0.8 * k, -14.9 * k, scale=k * 1.16)
    put("RH_SHRINE_ROOF", 0, 18.45 * k, scale=k)
    put("RH_SHRINE_GLOW", scale=k)
    flight(put, r)


def guard(put, r):
    k = r["k"]
    shell(put, r, "B", "RH_GUARD_TOP", True)
    put("RH_GUARD_ROOM", scale=k)


HOMES = [("LEAF", "MOSS"), ("CONCH", "PLUM"), ("LILY", "MOSS"), ("HERON", "FERN"), ("VAULT", "PLUM"), ("CONCH", "TEAL"), ("LEAF", "PLUM"), ("LILY", "FERN"), ("HERON", "PLUM"), ("VAULT", "TEAL")]


def choose(r, used):
    """The kind of home least like its neighbours, then the one built least. A heron home wants level ground for its stair."""
    def cost(pick):
        near = sum((3 if a == pick[0] else 0) * 60 / max(30, math.dist(r["at"], q["at"])) for q, (a, _) in used if math.dist(r["at"], q["at"]) < 110)
        return near + 1.2 * sum(a == pick[0] for _, (a, _) in used) + sum(p == pick for _, p in used) + (50 if pick[0] == "HERON" and (r["steps"] > 4 or r["drop"] > 3.5) else 0) + 0.01 * HOMES.index(pick)
    return min(HOMES, key=cost)


def home(put, r, pick, n, enter):
    form, color = pick
    k = min(r["k"], 1.0)
    r["k"] = k
    if form in ("LEAF", "VAULT"):
        shell(put, r, "AB"[n % 2], f"RH_{form}_{color}", True)
        r["open"] = enter
        for q in (-1, 1):  # one home in five is open, its leaves folded inwards; the others are shut
            put("RH_DOOR", q * (4.5 if enter else 4.2) * k, 0, (FZ - 0.7) * k, 90 - q * 10 if enter else 90 + q * 90, scale=k)
        if enter:
            put("RH_HOME_ROOM", scale=k)
        elif n % 3 == 2:
            put("RH_ROD", -7.75 * k, 0, FZ * k, scale=k)
    elif form == "HERON":
        r["floor"] -= 1.6  # its legs do the lifting
        put("RH_HERON_LEGS", scale=k)
        put(f"RH_HERON_{color}", scale=k)
        put("RH_UNDER_GLOW", 0, (UP + 0.4) * k, -3 * k, scale=k * 0.62)
    else:
        put("RH_DECK_ROUND", scale=k)
        put("RH_UNDER_GLOW", scale=k)
        put("RH_DRUM", scale=k)
        put(f"RH_{form}_{color}", 0, 13.1 * k, scale=k)
        r["front"] = 11.45 * k
        flight(put, r)


def meshes(kit):
    kit.mesh("RH_DECK", deck())
    kit.mesh("RH_DECK_ROUND", deck_round())
    kit.mesh("RH_STEPS", steps(4))
    kit.mesh("RH_STEPS_LONG", steps(8))
    kit.mesh("RH_UNDER_GLOW", under_light(), solid=False, anim="Pulse", effect="Lamp", emit=(0, -2, 6))
    kit.mesh("RH_SIDE_A", side(STRAW))
    kit.mesh("RH_SIDE_B", side(MIST))
    kit.mesh("RH_BACK", back())
    kit.mesh("RH_WATER", water(), effect="Water", clear=0.25)
    kit.mesh("RH_LINTEL", lintel())
    kit.mesh("RH_FRONT", front())
    kit.mesh("RH_DOOR", door())
    for name, a, b in (("MOSS", MOSS, shade(MOSS, 1.2)), ("FERN", FERN, MOSS), ("PLUM", PLUM, shade(PLUM, 1.25))):
        kit.mesh(f"RH_LEAF_{name}", leaf(a, b), solid=False)
    for name, a, b in (("TEAL", TEAL, FERN), ("PLUM", PLUM, shade(CLAY, 0.8))):
        kit.mesh(f"RH_VAULT_{name}", vault(a, b), solid=False)
    kit.mesh("RH_DRUM", drum())
    for name, a, b in (("PLUM", shade(PLUM, 1.15), CLAY), ("TEAL", TEAL, SAGE)):
        kit.mesh(f"RH_CONCH_{name}", conch(a, b))
    for name, a, b in (("MOSS", MOSS, TEAL), ("FERN", FERN, MOSS)):
        kit.mesh(f"RH_LILY_{name}", lily(a, b, name == "FERN"))
    kit.mesh("RH_HERON_LEGS", heron_legs())
    for name, a, b in (("FERN", FERN, TEAL), ("PLUM", PLUM, MIST)):
        kit.mesh(f"RH_HERON_{name}", heron(a, b, name == "PLUM"))
    kit.mesh("RH_HOME_ROOM", home_room())

    kit.mesh("RH_COUNTER", counter())
    kit.mesh("RH_SHELF", shelf())
    kit.mesh("RH_PEDESTAL", pedestal())
    kit.mesh("RH_SIGN", sign_board(), solid=False)
    for name, make in dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, LOAF=good_loaf, SCROLL=good_scroll, TRINKET=good_trinket).items():
        kit.mesh(f"RH_GOOD_{name}", make(), solid=False)
    for make in (smith, carpenter, mason, tanner, potter):
        kit.mesh(f"RH_{make.__name__.upper()}", make())
    kit.mesh("RH_CRAFT_GLOW", craft_light(), solid=False, anim="Spin", effect="Motes")
    kit.mesh("RH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("RH_CRATES", crates())
    kit.mesh("RH_STALLS", stalls())
    kit.mesh("RH_SILO", silo())
    kit.mesh("RH_INN_ROOF", inn_roof(), solid=False)
    kit.mesh("RH_INN_BAR", inn_bar())
    kit.mesh("RH_INN_HALL", inn_hall())
    kit.mesh("RH_GUARD_TOP", guard_top(), solid=False)
    kit.mesh("RH_GUARD_ROOM", guard_room())
    kit.mesh("RH_SKIFF", skiff(), solid=False, anim="Float")
    kit.mesh("RH_ROD", rod(), solid=False)
    kit.mesh("RH_HAMMER", hammer(), solid=False, anim="Hover")
    kit.mesh("RH_SHRINE_BASE", shrine_base())
    kit.mesh("RH_SHRINE_SIDE", shrine_side())
    kit.mesh("RH_SHRINE_ROOF", shrine_roof(), solid=False)
    kit.mesh("RH_SHRINE_GLOW", shrine_light(), solid=False, effect="Lamp", emit=(0, 7, -11))

    for y in range(2):
        for x in range(3):
            kit.show("RH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.2 - 2.2, 3.12 + 4.4 * y, 1.3), (2, 4, 2))
    for x in range(3):
        kit.show("RH_COUNTER", f"COUNTER_{x + 1}", (x * 3 - 3, 3.77, 0.2), (2.6, 3.4, 2.2))
    kit.show("RH_COUNTER", "KEEPER", (0, 0, -3.4), (3, 6, 3), kind="keeper")
    kit.show("RH_PEDESTAL", "TOP", (0, 3.1, 0), (3, 4.6, 3))
    kit.show("RH_SIGN", "SIGN", (0, -2.9, 1.3), (5.6, 5.8, 1.6), kind="sign")


def look(kit, name, r, eye, to):
    """A review picture from a point of the lot to another: x along the front, y over the floor, z towards the court."""
    pts = []
    for x, y, z in (eye, to):
        u, v = spot(r, x, z)
        pts.append((u, r["floor"] + y, v))
    kit.view(name, *pts)


def main():
    kit = Set("city_reedwick_houses")
    meshes(kit)
    found, used, count = lots(), [], {}
    for r in found:
        survey(r)
    for r in found:
        kind, put = r["kind"], at_lot(kit, r)
        n = count[kind] = count.get(kind, -1) + 1
        if kind == "home":
            r["pick"] = choose(r, used)
            used.append((r, r["pick"]))
            home(put, r, r["pick"], n, sum(a[0] in ("LEAF", "VAULT") for _, a in used) % 2 == 1)
        elif kind in ("shop", "craft", "store"):
            dict(shop=shop, craft=craft, store=store)[kind](kit, put, r, n)
        else:
            dict(inn=inn, faith=shrine, guard=guard)[kind](put, r)
        print("LOT", kind, r["name"], r.get("pick", ""), "floor", round(r["floor"], 2), "drop", round(r["drop"], 1), "steps", r["steps"], "scale", round(r["k"], 3), flush=True)
    order = sorted(found, key=lambda r: r["at"][1])  # neighbours share a mesh, so each stays small
    for n in range(GROUNDS):
        shape, mid = scatter(order[n * len(order) // GROUNDS: (n + 1) * len(order) // GROUNDS], dict(stone=8, bank=2, tuft=2))
        kit.mesh(f"RH_GROUND_{n + 1}", shape, solid=False)
        kit.place(f"RH_GROUND_{n + 1}", mid[0], mid[1], y=0)
    kit.free(*kit.meshes)  # floors are worked out from the ground under each lot, with legs that go below it
    views(kit, found)
    kit.finish()


def views(kit, found):
    seen = set()
    for r in found:
        name = r["name"].lower().replace(" ", "_")
        if r["kind"] == "shop":
            look(kit, f"shop_{name}", r, (4, 4, 27), (0, 9, 0))
        elif r["kind"] in ("craft", "store") and name not in seen:
            look(kit, f"{r['kind']}_{name}", r, (-4, 4.5, 34), (0, 11, 0))
        elif r["kind"] == "home" and r["pick"][0] not in seen:
            seen.add(r["pick"][0])
            look(kit, f"home_{r['pick'][0].lower()}", r, (-15, 5, 27), (0, 12, 0))
            if r["pick"][0] == "LEAF":
                look(kit, "in_home", r, (-2.5, 7, 0.5), (3.5, 4.5, -8))
        seen.add(name)
    a, b, c = (next(r for r in found if r["kind"] == k) for k in ("inn", "faith", "guard"))
    look(kit, "inn_front", a, (-14, 5, 44), (0, 17, 0))
    look(kit, "inn_room", a, (3, 7, 6), (-3, 5, -10))
    look(kit, "shrine_front", b, (-8, 6, 46), (0, 22, 0))
    look(kit, "shrine_side", b, (-52, 34, 30), (0, 20, -4))
    look(kit, "inn_high", a, (-34, 40, 40), (0, 22, 0))
    look(kit, "shrine_room", b, (5, 7, 13), (-1, 8, -14))
    look(kit, "guard_front", c, (12, 5, 32), (0, 15, 0))
    s = next(r for r in found if r["name"] == "Potions")
    look(kit, "over_counter", s, (3, 6, 9), (-2, 5, -8))
    look(kit, "side_back", next(r for r in found if r["name"] == "Food"), (40, 8, -26), (0, 8, 0))
    for mesh, name, eye, up in (("RH_SKIFF", "tale_skiff", (-20, -16, 38), -3), ("RH_ROD", "tale_rod", (-9, 7, 16), 6), ("RH_HAMMER", "tale_hammer", (5, 1, 13), -1), ("RH_LILY_FERN", "tale_frog", (-6, 12, 17), 8), ("RH_HERON_PLUM", "tale_stockings", (24, 5, 10), 5)):
        q = next((q for q in kit.placements if q["mesh"] == mesh), None)
        if q:
            d = turn(eye, q["yaw"])
            kit.view(name, tuple(np.array(q["at"]) + d), (q["at"][0], q["at"][1] + up, q["at"][2]))
    look(kit, "tale_teapot", a, (-15, 7, 32), (-13, 8, 10))
    cr = next(r for r in found if r["name"] == "Carpenter")
    look(kit, "tale_saw", cr, (3.5, 8, -2.5), (8, 4, -9.5))
    look(kit, "ground", next(r for r in found if r["kind"] == "home" and r["pick"][0] == "VAULT"), (-12, 6, 26), (1, 1, 11))
    kit.view("court", (-2805, 312, -935), (-2760, 312, -935))
    mid = np.mean([r["at"] for r in found], 0)
    kit.view("air_east", (-2900, 372, -880), (-2790, 300, -960))
    kit.view("air_north", (-2900, 378, -1030), (-2990, 305, -1140))
    kit.view("air_all", (mid[0] + 190, 480, mid[1] + 250), (mid[0], 296, mid[1]))


if __name__ == "__main__":
    main()
