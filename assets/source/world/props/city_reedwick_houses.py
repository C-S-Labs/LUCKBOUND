"""Reedwick's houses: twenty homes, six shops, five crafts, four stores, the inn, the shrine and the guard house, on decks in a black-water marsh.

Tall, narrow houses of peat-dark timber stand on leaning piles under steep roofs of shingle and reed. What is wrong here is the water: it is
still, and it stands on edge. It stands between posts as a wall of the shops, beside the water houses, and in the shrine, and it shows a lit
window that the house in front of it does not have. The lamps burn under the floors, so the boards are lit from below. It is quiet, not merry.

Shops, crafts, stores, the inn, the guard house and the four open homes ("HALL") share one open shell of separate walls, scaled to the lot.
The other homes are shut, each kind one mesh: TALL has an upper floor that hangs over the lower, SALT a long roof down one side, PILE stands
high on its legs, MERE is a narrow tower beside a sheet of water. The ground meshes bank mud against every house; they are
shaped to the land, so they are made anew when the plan changes.

Local axes: the middle of a lot is x = z = 0, +Z faces the court, y = 0 is the floor. Where they stand comes from continent/reedwick.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import fittings
from sculpt_tools import mix
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from town_wayhaven import lathe, shade
from city_wayhaven_trades import cut_box, disc, plate, slab, tone

P = TOWNS["reedwick"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
SAGE, STRAW, MIST, CLAY = P["WALLS"]
FERN, MOSS, TEAL, PLUM = P["ROOFS"]
RUST = P["ACCENT"][1]
OXBLOOD = shade(RUST, 0.72)  # doors and cloth keep to one brown red
PEAT, TAR = shade(WOOD, 0.88), shade(WOOD, 0.55)  # old timber, and the dark behind it
REED, LINEN = shade(STRAW, 0.95), shade(PALE, 0.9)
WATER, SHEEN = shade(DEEP, 1.45), shade(DEEP, 1.85)  # still water on edge, and the faint bands in it
GLASS = shade(WARM, 1.15)  # lamplight behind a small pane: a flat colour, not Neon
STEEL = shade(MIST, 1.35)
W, FZ, BZ, H = 11.6, 5.0, -9.6, 14.2  # the shell: side walls at +-W, front line, back wall, height of a wall
DZ, DX = 10.8, 13.7  # half the deck
RUN, RISE = 1.5, 1.0
UP = 6.0  # how high a pile house stands
rng = np.random.default_rng(88)
GROUNDS = 2  # the stones and rushes round all the lots are cut into this many meshes


# ---------------------------------------------------------------- builders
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


def worn(s, x, y, z, color, c=0.16):
    """A board or stone whose upper edges are worn round."""
    return s.hull([(a, b, d) for a in x for b in (y[0], y[1] - c) for d in z] + [(a, y[1], d) for a in (x[0] + c, x[1] - c) for d in (z[0] + c, z[1] - c)], color)


def peg(s, at, out, r=0.17, color=METAL):
    """The head of a peg: a small point standing off a face."""
    at, out = np.array(at, float), np.array(out, float)
    u = np.cross((0, 1, 0) if abs(out[1]) < 0.9 else (0, 0, 1), out)
    v = np.cross(out, u)
    return s.poly([at + u * r, at + v * r, at - u * r, at - v * r, at + out * r * 0.9], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [shade(color, k) for k in (1, 1.12, 0.94, 0.86)])


def timber(s, a, b, w, d, color, end=1.0):
    """A squared beam from a to b, w across and d the other way; upright ones are w along x and d along z. end thins its far end."""
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    u = np.cross((0, 1, 0), way)
    u = np.array((1.0, 0, 0)) - way * way[0] if np.linalg.norm(u) < 0.45 else u
    u /= np.linalg.norm(u)
    v = np.cross(way, u)
    return s.hull([p + u * i * w / 2 * k + v * j * d / 2 * k for p, k in ((a, 1), (b, end)) for i in (-1, 1) for j in (-1, 1)], color)


def quad(a, b, c, d):
    """A flat or twisted patch from its corners, seen from outside: bottom left, bottom right, top right, top left."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    return lambda u, v: (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v


def lap(s, patch, high, wide, color, lift=0.3, ragged=0.12, jut=0.0):
    """Overlapping pieces over a patch, each row lying on the one below: boards, shingles and reed. Every piece has its own length, colour and
    lift. color is one value or a function of the height (0 to 1) of the piece."""
    tall = np.linalg.norm(patch(0.5, 1) - patch(0.5, 0))
    rows = max(1, round(tall / high))
    for r in range(rows):
        v0, v1 = r / rows, min(1.0, (r + 1.25) / rows)
        a, b = patch(0, v0), patch(1, v0)
        n = max(1, round(np.linalg.norm(b - a) / wide))
        cuts = np.arange(n + 1) / n
        cuts[1:-1] += (0.25 if r % 2 else -0.25) / n + rng.uniform(-0.13, 0.13, n - 1) / n
        for u0, u1 in zip(cuts, cuts[1:]):
            g = 0.035 / max(np.linalg.norm(b - a), 1)
            low = v0 - (rng.uniform(-0.2, 1) * ragged / rows if r or jut else 0)
            pts = [patch(u, v) for u, v in ((u0 + g, low), (u1 - g, low), (u1 - g, v1), (u0 + g, v1))]
            out = np.cross(pts[1] - pts[0], pts[3] - pts[0])
            size = np.linalg.norm(out)
            if size < 1e-6:
                continue
            out /= size
            q, c = lift * rng.uniform(0.75, 1.2), color(v0) if callable(color) else color
            c = tone(c, 0.09)
            front = [pts[0] + out * q, pts[1] + out * q, pts[2] + out * 0.05, pts[3] + out * 0.05]
            s.poly([*front, pts[0] - out * 0.05, pts[1] - out * 0.05], [(0, 1, 2, 3), (4, 5, 1, 0), (4, 0, 3), (5, 2, 1)], [c, shade(c, 0.62), shade(c, 0.8), shade(c, 0.8)])
    return s


def moss(c, old=0.12):
    """The look of an old roof: damp moss low down, and a few newer pieces let in."""
    def pick(v):
        x = rng.uniform()
        return shade(MOSS, 1.0) if x < 0.34 - 0.6 * v else shade(c, 1.35) if x > 1 - old else c
    return pick


def roof(s, left, right, ridge, z0, z1, color, reed=False, sag=0.8, front=True, small=1.0):
    """A steep gabled roof with its ridge along z, hollow in its back and flared at the eaves. left, right and ridge are (x, y). Its skin is
    of shingles, or of reed in thick coats."""
    def slope(eave, q):
        eave, top = np.array(eave, float), np.array(ridge, float)
        run = top - eave
        inward = np.array((-run[1], run[0])) / np.linalg.norm(run) * (1 if q > 0 else -1)

        def patch(u, v):
            p = eave + run * v + inward * 0.035 * np.linalg.norm(run) * math.sin(math.pi * v)
            z = z1 + (z0 - z1) * u if q > 0 else z0 + (z1 - z0) * u
            return np.array((p[0], p[1] - sag * (4 * u * (1 - u)) * (0.3 + 0.7 * v), z))
        return patch
    sides = [slope(right, 1), slope(left, -1)]
    under = shade(color, 0.5)
    for patch in sides:
        sheet(s, [[patch(u, v) for v in np.linspace(0, 1, 4)] for u in np.linspace(0, 1, 4)], 0.5, under, TAR)
        if reed:
            lap(s, patch, 3.4 * small, 1.5 * small, moss(color, 0.06), 0.75, 0.5, 1)
        else:
            lap(s, patch, 1.75 * small, 2.3 * small, moss(color), 0.36, 0.35, 1)
        for u, out in ((0, 1), (1, -1)):  # boards up the edge of the gable
            out = out if patch is sides[0] else -out
            pts = [patch(u, v) + (0, -0.25, out * 0.22) for v in (0, 0.5, 1)]
            pts[0], pts[2] = pts[0] * 1.03 - pts[1] * 0.03, pts[2] * 1.07 - pts[1] * 0.07
            for a, b in zip(pts, pts[1:]):
                timber(s, a, b, 0.4, 1.15, tone(PEAT, 0.06))
        for v in (0.3, 0.68):  # purlins, their ends out under the edge
            a, b = patch(0, v), patch(1, v)
            inner = np.array((-np.sign(a[0] - ridge[0]) * 0.75, -0.75, 0))
            timber(s, a + inner + (0, -0.2, 0), b + inner + (0, -0.2, 0), 0.7, 0.7, WOOD)
    line = [sides[0](u, 1) + (0, 0.25, 0) for u in np.linspace(0.02, 0.98, 6)]
    tube(s, line, 0.95 if reed else 0.5, (lambda i, k: tone(shade(color, 1.1), 0.06)) if reed else (lambda i, k: tone(PEAT, 0.05)), 7)
    if reed:  # staves that pin the roll of the ridge
        for u in np.linspace(0.12, 0.88, 5):
            p = sides[0](u, 1)
            for q in (-1, 1):
                timber(s, p + (-q * 0.7, 1.7, 0), p + (q * 1.7, -1.5, 0), 0.3, 0.3, PEAT)
    return s


def wall(s, half, z0, z1, y0, y1, color, lean=0.0, high=1.6, wide=7.0, sides="FBLR"):
    """A storey: a dark core, lapped boards on the faces named, and posts at the corners. It draws in by lean at the top. half is (left, right)."""
    (l, r), k = half, lean
    low = [(l, z1), (r, z1), (r, z0), (l, z0)]
    top = [(l + k, z1 - k), (r - k, z1 - k), (r - k, z0 + k), (l + k, z0 + k)]
    s.hull([(x, y, z) for ring, y in ((low, y0), (top, y1)) for x, z in ring], shade(color, 0.55))
    for n, name in enumerate("FRBL"):
        if name in sides:
            a, b, c, d = low[n], low[(n + 1) % 4], top[(n + 1) % 4], top[n]
            lap(s, quad((a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1])), high, wide, color, 0.26, 0.05)
    for (x, z), (u, v) in zip(low, top):
        timber(s, (x, y0 - 0.2, z), (u, y1 + 0.1, v), 1.15, 1.15, tone(PEAT, 0.05))
    return s


def turned(s, draw, at, yaw):
    one = Shape()
    draw(one)
    return s.add(one, at, yaw)


def window(s, at, w, h, yaw=0, lit=False, bars=1):
    """A narrow window in a heavy frame that stands proud of the boards; at is the middle of its sill on the wall."""
    def draw(o):
        slab(o, (-w / 2, w / 2), (0, h), (0, 0.42), GLASS if lit else WATER)
        for q in (-1, 1):
            slab(o, sorted((q * w / 2, q * (w / 2 + 0.5))), (-0.2, h + 0.2), (0, 0.85), WOOD)
        slab(o, (-w / 2 - 0.9, w / 2 + 0.9), (h, h + 0.7), (0, 1.1), PEAT)
        slab(o, (-w / 2 - 0.8, w / 2 + 0.8), (-0.6, 0), (0, 1.25), tone(LINEN, 0.05))
        for k in range(bars):
            slab(o, (-0.13, 0.13) if bars == 1 else (-w / 2 + (k + 1) * w / (bars + 1) - 0.1, -w / 2 + (k + 1) * w / (bars + 1) + 0.1), (0, h), (0.3, 0.6), PEAT)
    return turned(s, draw, at, yaw)


def shut_door(s, z, color, wide=8.0, high=12.0, y=0.0, hood=0.0, swap=1):
    """A deep doorway: two boarded cheeks stand 2.3 out from the wall and carry a heavy head. Inside is a door for one person (4.6 by 8), a
    narrow light beside it over a ledge to sit on, and a row of small panes above. hood: how far a shingled roof stands out over it. Faces +Z
    at z; swap = -1 hangs the door on the other side."""
    h, out, one = wide / 2, 2.3, Shape()
    slab(one, (-h, h), (0.05, high), (-0.4, 0.3), TAR)
    for q in (-1, 1):  # the cheeks: a post at the front, boards between it and the wall
        slab(one, sorted((q * h, q * (h + 1.0))), (0.02, high), (0, out - 0.7), shade(PEAT, 0.8))
        timber(one, (q * (h + 0.55), -0.1, out - 0.5), (q * (h + 0.5), high + 0.2, out - 0.6), 1.35, 1.3, tone(PEAT, 0.05))
        slab(one, sorted((q * (h - 0.16), q * (h + 1.28))), (0.5, 1.15), (out - 1.25, out + 0.24), METAL)
        timber(one, (q * (h + 0.5), high - 2.4, out - 0.2), (q * (h - 1.5), high + 0.1, out - 0.35), 0.6, 0.55, PEAT)
    timber(one, (-h - 1.9, high + 0.75, out - 0.6), (h + 1.9, high + 0.75, out - 0.6), 1.8, 1.7, WOOD)
    for x in (-h - 0.5, 0, h + 0.5):
        peg(one, (x, high + 0.75, out + 0.26), (0, 0, 1), 0.24)
    # the leaf
    a, b = -h + 0.35, -h + 4.95
    for k in range(4):
        x = a + k * 1.15
        slab(one, (x + 0.04, x + 1.11), (0.4, 8.35), (0.3, 0.3 + rng.uniform(0.34, 0.46)), tone(color, 0.09))
    for v in (1.5, 6.7):
        slab(one, (a, b - 0.6), (v, v + 0.42), (0.6, 0.86), METAL)
        for x in (0.7, 2.0, 3.3):
            peg(one, (a + x, v + 0.21, 0.86), (0, 0, 1), 0.12)
    one.beam((b - 0.5, 3.0, 1.0), (b - 0.5, 4.2, 1.0), 0.2, STEEL, 6)
    slab(one, (b - 0.75, b - 0.25), (2.85, 4.35), (0.7, 0.84), METAL)
    timber(one, ((a + b) / 2, 6.0, 0.78), ((a + b) / 2, 7.9, 0.78), 0.16, 0.12, METAL)  # a grille where a face can look out
    for x in (a - 0.18, b + 0.18):
        timber(one, (x, 0.05, 0.7), (x, 8.6, 0.7), 0.42, 0.9, PEAT)
    timber(one, (-h, 8.85, 0.7), (h, 8.85, 0.7), 0.7, 1.0, WOOD)
    # the light beside it, over a ledge, and the panes above
    c, d = b + 0.45, h
    slab(one, (c, d), (3.4, 8.5), (0.28, 0.42), GLASS)
    slab(one, (c, d), (1.35, 3.4), (0.3, 0.6), tone(PEAT, 0.05))
    worn(one, (c, d), (1.1, 1.55), (0.3, 1.9), tone(WOOD, 0.06), 0.1)
    for x in (c + 0.12, (c + d) / 2, d - 0.12):
        slab(one, (x - 0.1, x + 0.1), (3.4, 8.5), (0.4, 0.62), PEAT)
    for v in (3.4, 5.1, 6.8):
        slab(one, (c, d), (v, v + 0.2), (0.4, 0.66), PEAT)
    slab(one, (-h + 0.2, h - 0.2), (9.2, high - 0.15), (0.28, 0.4), shade(GLASS, 0.8))
    for x in np.linspace(-h + 0.3, h - 0.3, 6):
        slab(one, (x - 0.13, x + 0.13), (9.2, high - 0.1), (0.36, 0.66), PEAT)
    worn(one, (-h, h), (0.02, 0.38), (0.3, out + 0.2), tone(STONE, 0.05))
    if swap < 0:
        one.verts = [(-p[0], p[1], p[2]) for p in one.verts]
        one.faces = [f[::-1] for f in one.faces]
    s.add(one, (0, y, z))
    if hood:
        e, f, w = y + high + 1.75, z + out + hood, h + 2.4
        s.hull([(x, v, d_) for x in (-w + 0.15, w - 0.15) for v, d_ in ((e, f - 0.2), (e + 0.4, f - 0.2), (e + 2.0, z - 0.2), (e + 1.4, z - 0.2))], TAR)
        lap(s, quad((-w, e + 0.45, f), (w, e + 0.45, f), (w, e + 2.2, z - 0.1), (-w, e + 2.2, z - 0.1)), 1.35, 1.9, moss(shade(FERN, 1.1)), 0.3, 0.3, 1)
        for x in (-h - 0.6, h + 0.6):
            timber(s, (x, y + high - 0.4, z + out - 0.2), (x, e + 0.2, f - 0.6), 0.6, 0.6, PEAT)
    return s


def lantern(s, at, drop=1.0):
    """An iron lantern on a chain; at is where it hangs from."""
    x, y, z = at
    s.beam((x, y, z), (x, y - drop, z), 0.12, METAL, 3)
    y -= drop
    slab(s, (x - 0.42, x + 0.42), (y - 1.55, y - 0.35), (z - 0.42, z + 0.42), GLASS)
    s.hull([(x + a * w, y - b, z + c * w) for w, b in ((0.62, 0.4), (0.12, 0)) for a in (-1, 1) for c in (-1, 1)], FOOT)
    slab(s, (x - 0.58, x + 0.58), (y - 1.75, y - 1.5), (z - 0.58, z + 0.58), FOOT)
    for a in (-0.46, 0.46):
        for c in (-0.46, 0.46):
            slab(s, (x + a - 0.08, x + a + 0.08), (y - 1.6, y - 0.35), (z + c - 0.08, z + c + 0.08), FOOT)
    return s


def chimney(s, x, z, y0, y1, w=2.6):
    """A stack of field stones, wider at its foot, with a slab on two bricks to keep the rain out."""
    n = max(3, round((y1 - y0) / 1.7))
    ys = np.linspace(y0, y1, n + 1)
    for k in range(n):
        h = w / 2 * (1.12 - 0.22 * k / n) + rng.uniform(-0.1, 0.1)
        cut = rng.uniform(-0.3, 0.3)
        for a, b in ((-h, cut), (cut, h)):
            worn(s, (x + a + 0.03, x + b - 0.03), (ys[k] + 0.03, ys[k + 1]), (z - h, z + h), tone(STONE, 0.12), 0.2)
    for q in (-1, 1):
        slab(s, (x + q * 0.8 - 0.25, x + q * 0.8 + 0.25), (y1 - 0.1, y1 + 0.5), (z - 0.8, z + 0.8), CLAY)
    return worn(s, (x - w * 0.62, x + w * 0.62), (y1 + 0.45, y1 + 0.85), (z - w * 0.62, z + w * 0.62), tone(STONE, 0.1))


def staves(s, x, y, z, color, n, rise=0.3, spread=0.08):
    """Upright boards on a wall that faces +Z at z, no two alike. Their ends are left open, under a rail or a beam."""
    cuts = np.linspace(*x, n + 1) + np.array([0, *rng.uniform(-0.14, 0.14, n - 1), 0]) * (x[1] - x[0]) / n
    for a, b in zip(cuts, cuts[1:]):
        q, c = z + rise * rng.uniform(0.4, 1), tone(color, spread)
        a, b = a + 0.05, b - 0.05
        s.poly([(a, y[0], z), (a, y[0], q), (b, y[0], q), (b, y[0], z), (a, y[1], z), (a, y[1], q), (b, y[1], q), (b, y[1], z)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], [shade(c, 0.75), c, shade(c, 0.7)])
    return s


def pile(s, x, z, down=-20, lean=1.2, thick=1.5):
    """A driven pile, leaning out, worn thin at the water line, with an iron collar under the floor. Goes deep, for a lot on a slope."""
    d = np.array((x, z)) / max(math.hypot(x, z), 1) * lean
    at = lambda y: (x + d[0] * min(1, -y / 6), y, z + d[1] * min(1, -y / 6))
    tube(s, [at(y) for y in (-0.8, -4.4, down)], np.array((0.62, 0.5, 0.62)) * thick, lambda i, k: tone((PEAT, shade(FOOT, 1.2))[i], 0.05), 6)
    return tube(s, [at(-1.7), at(-2.4)], 0.7 * thick, METAL, 6) if z > 0 else s


def cask(s, at, r, h, c=WOOD):
    """A cask in iron hoops."""
    return lathe(s, at, [(0.82 * r, 0), (0.95 * r, 0.22 * h), (1.02 * r, 0.23 * h), (1.05 * r, 0.31 * h), (1.0 * r, 0.32 * h), (1.0 * r, 0.68 * h), (1.05 * r, 0.69 * h), (1.02 * r, 0.77 * h), (0.95 * r, 0.78 * h), (0.82 * r, h)],
                 lambda i, k: FOOT if i in (1, 2, 3, 5, 6, 7) else tone(c, 0.07), 12)


def jar(s, at, r, c):
    return lathe(s, at, [(0.5 * r, 0), (0.9 * r, 0.6 * r), (r, 1.2 * r), (0.8 * r, 1.75 * r), (0.5 * r, 2 * r), (0.62 * r, 2.25 * r)], lambda i, k: (shade(c, 0.9), c, shade(c, 1.06), shade(c, 0.95), shade(c, 0.8))[i], 8)


def peats(s, x, z, rows=4, n=4):
    """Cut peat stacked to dry against a wall, for a winter."""
    for r in range(rows):
        for k in range(n - r // 2):
            w = 1.05
            worn(s, (x + (k + 0.25 * (r % 2)) * w, x + (k + 0.25 * (r % 2)) * w + 0.95), (0.05 + r * 0.55, 0.55 + r * 0.55), (z - 0.9 + rng.uniform(-0.15, 0.15), z + 0.9), tone(shade(WOOD, 0.7), 0.12), 0.12)
    return s


def net(s, a, b, drop, color=REED):
    """A net hung to dry over a pole between two points: knotted lines that sag."""
    a, b = np.array(a, float), np.array(b, float)
    timber(s, a - (b - a) * 0.08, b + (b - a) * 0.08, 0.3, 0.3, WOOD)
    grid = [[a + (b - a) * u - np.array((0, drop * v * (1 - 0.25 * math.sin(math.pi * u * 2) ** 2), 0)) for v in np.linspace(0, 1, 4)] for u in np.linspace(0, 1, 5)]
    for i in range(5):
        for j in range(3):
            for p, q in ((grid[i][j], grid[min(4, i + 1)][j + 1]), (grid[i][j], grid[max(0, i - 1)][j + 1])):
                if np.linalg.norm(p - q) > 0.1 and abs(p - q)[1] > 0 and np.linalg.norm((p - q)[[0, 2]]) > 0.01:
                    s.beam(p, q, 0.1, color, 3)
    return s


# ---------------------------------------------------------------- decks, steps and the light under them
def rail(s, x, z0, z1):
    for z in (z0, z1):
        timber(s, (x, -0.7, z), (x, 3.9, z), 0.6, 0.6, tone(PEAT, 0.05), 0.85)
    for y in (3.3, 1.8):
        timber(s, (x + 0.02, y, z0 - 0.7), (x - 0.02, y - rng.uniform(0, 0.25), z1 + 0.7), 0.3, 0.5, tone(WOOD, 0.08))
    return s


def deck():
    s = Shape()
    slab(s, (-DX + 0.5, DX - 0.5), (-1.3, -0.42), (-DZ + 0.4, DZ - 0.4), TAR)
    z = -DZ + 0.15
    for k, wide in enumerate(np.array((1, 1.2, 0.85, 1.1, 0.95, 1.25, 0.9, 1.05, 1.15)) * 21.3 / 9.45):  # boards, no two cut alike
        a, b = rng.uniform(-0.3, 0.12, 2)
        x = (-DX + 0.1 - a, DX - 0.1 + b)
        cut = rng.uniform(-6, 6)
        for l, r in ((x[0], cut - 0.04), (cut + 0.04, x[1])) if k % 3 == 1 else (x,):
            worn(s, (l, r), (-0.6, 0), (z + 0.06, z + wide - 0.06), tone(WOOD, 0.13), 0.12)
        z += wide
    for z in (-DZ + 0.2, DZ - 0.2):  # a squared log along each edge, strapped at its ends
        timber(s, (-DX + 0.2, -1.05, z), (DX - 0.2, -1.05, z), 0.7, 1.0, tone(PEAT, 0.04))
        for x in (-9.4, 9.4):
            slab(s, (x - 0.35, x + 0.35), (-1.65, -0.48), (z - 0.45, z + 0.45), METAL)
    for x, z in ((-12, -8.7), (12, -8.7), (-12, 8.7), (12, 8.7), (-12, 0), (12, 0)):
        pile(s, x, z)
    for x in (-1, 1):  # braces between the piles
        timber(s, (x * 12.2, -1.6, 8.6), (x * 12.9, -7.2, 0.6), 0.45, 0.7, shade(PEAT, 0.9))
        timber(s, (x * 12.2, -1.6, -8.6), (x * 12.9, -7.2, -0.6), 0.45, 0.7, shade(PEAT, 0.9))
    for a, b in ((-1, 1), (1, -1)):
        timber(s, (a * 11.8, -1.8, 9.0), (b * 12.6, -8.4, 9.6 - 0.5 * a), 0.7, 0.4, shade(PEAT, 0.9))
    for x in (-DX + 0.4, DX - 0.4):
        rail(s, x, 6.6, 9.6)
    return s


def steps(count, wide=10.5):
    """A flight of heavy boards down from y = 0 towards +Z, let into a sloping beam on each side. It runs on into the ground."""
    s = Shape()
    for k in range(count):
        y, z = -RISE * (k + 1), RUN * k
        d = rng.uniform(0, 0.2, 2)
        worn(s, (-wide / 2 - d[0], wide / 2 + d[1]), (y - 0.6, y), (z + 0.02, z + RUN + 0.1), tone(WOOD, 0.13), 0.14)
        slab(s, (-wide / 2 + 0.2, wide / 2 - 0.2), (y - 1.6, y - 0.5), (z + 0.1, z + RUN - 0.2), TAR)
    for x in (-wide / 2 - 0.35, wide / 2 + 0.35):
        timber(s, (x, -0.5, 0.2), (x, -RISE * count - 0.5, RUN * count + 0.2), 0.7, 1.2, tone(PEAT, 0.05))
        slab(s, (x - 0.3, x + 0.3), (-RISE * count - 3, -RISE * count), (RUN * count - 0.6, RUN * count + 0.5), FOOT)
    return s


def under_light():
    """The lamps under a floor: four lanterns hung from it, and the cracks between boards where the light comes up."""
    s = Shape()
    for x, z in ((-7.6, 7.2), (7.6, 7.2), (-8.4, -5.4), (8.4, -5.4)):
        slab(s, (x - 0.55, x + 0.55), (-3.4, -1.9), (z - 0.55, z + 0.55), WARM)
    for x, z, l in ((-8.6, 8.35, 3.4), (8.2, 8.35, 3), (-4.6, -7.55, 3), (5, 2.75, 4.2), (-6, -1.05, 3.6)):
        slab(s, (x - l, x + l), (-0.3, 0.045), (z - 0.07, z + 0.07), WARM)
    return s


def porch_nets():
    """The left front corner of a home's deck: a screen of nets between posts under a strip of reed, a bench behind it, a bucket and a coil."""
    s = Shape()
    for x, z in ((-12.7, 10.1), (-6.9, 10.1), (-12.7, 6.0)):
        timber(s, (x, -0.7, z), (x, 7.9 if z > 9 else 8.9, z), 0.6, 0.6, tone(PEAT, 0.05))
    timber(s, (-13.3, 7.8, 10.1), (-6.3, 7.8, 10.1), 0.5, 0.6, WOOD)
    lap(s, quad((-13.6, 7.9, 10.9), (-6.0, 7.9, 10.9), (-6.0, 9.3, 5.8), (-13.6, 9.3, 5.8)), 2.6, 1.9, moss(REED, 0.08), 0.5, 0.4, 1)
    sheet(s, [[(x, 7.85 + 1.4 * v, 10.6 - 4.8 * v) for v in (0, 1)] for x in (-13.4, -6.2)][::-1], 0.3, TAR)
    net(s, (-12.3, 6.9, 10.1), (-7.3, 6.9, 10.1), 3.3)
    timber(s, (-12.7, 3.1, 10.1), (-6.9, 3.1, 10.1), 0.3, 0.55, tone(WOOD, 0.08))
    for k in range(5):
        slab(s, (-12.4 + 1.1 * k, -11.4 + 1.1 * k), (0.05, 2.7), (9.98, 10.22), tone(WOOD, 0.14))
    worn(s, (-12.2, -7.6), (1.1, 1.4), (7.6, 9.1), tone(WOOD, 0.08), 0.1)
    for x in (-11.7, -8.1):
        slab(s, (x - 0.2, x + 0.2), (0.02, 1.15), (7.8, 8.9), PEAT)
    lathe(s, (-9.0, 1.4, 8.3), [(0.3, 0), (0.55, 0.3), (0.5, 0.75), (0.42, 0.7)], LINEN, 8)
    return tube(s, [(-10.9 + math.sin(a) * 0.75, 0.2 + 0.04 * a, 6.6 + math.cos(a) * 0.75) for a in np.linspace(0, 6.2, 9)], 0.2, REED, 4)


def porch_traps():
    """The right front corner: a low boarded rail, eel traps stacked behind it, oars and an eel spear against a post, and a cask."""
    s = Shape()
    for x in (6.9, 12.7):
        timber(s, (x, -0.7, 10.1), (x, 3.9 if x < 10 else 8.6, 10.1), 0.6, 0.6, tone(PEAT, 0.05))
    timber(s, (6.6, 3.2, 10.1), (12.9, 3.2, 10.1), 0.3, 0.6, tone(WOOD, 0.08))
    for k in range(5):
        slab(s, (7.25 + 1.06 * k, 8.22 + 1.06 * k), (0.05, 2.8), (9.98, 10.22), tone(WOOD, 0.14))

    def trap(at, yaw, pitch):
        one = lathe(Shape(), (0, 0, 0), [(0.42, 0), (0.7, 0.5), (0.62, 1.9), (0.28, 2.8), (0.45, 3.1)], lambda i, k: tone((REED, shade(REED, 0.72))[(i + k) % 2], 0.05), 7)
        n = len(s.verts)
        s.verts += [tuple(p) for p in Shape._set(one.verts, at, yaw, pitch, 0)]
        s.faces += [tuple(n + i for i in f) for f in one.faces]
        s.colors += one.colors
    for z, y in ((7.0, 0.72), (8.45, 0.72), (7.7, 1.95)):
        trap((8.6, y, z), 90, 88)
    trap((12.0, 0.03, 8.9), 0, 0)
    for k, x in enumerate((12.1, 12.45)):
        timber(s, (x, 0.05, 8.0 - 0.3 * k), (x + 0.15, 7.4, 9.65), 0.17, 0.17, tone(REED, 0.05))
        slab(s, (x - 0.12, x + 0.42), (7.0, 8.8), (9.55, 9.68), tone(REED, 0.05))
    lantern(s, (11.6, 8.1, 10.1), 0.7)
    return timber(s, (12.9, 8.2, 10.1), (11.0, 8.2, 10.1), 0.35, 0.4, PEAT)


def under_reeds():
    """Bundles of cut reed kept dry under a floor, on two bearers. y = 0 is the ground; about 7 long (z) and 4 wide."""
    s = Shape()
    for z in (-2.2, 2.2):
        timber(s, (-2.2, 0.1, z), (2.2, 0.1, z), 0.4, 0.4, PEAT)
    for x, y in ((-1.4, 0.9), (0, 0.9), (1.4, 0.9)):
        d = rng.uniform(-0.4, 0.4)
        tube(s, [(x, y, -3.6 + d), (x, y, 0), (x, y, 3.6 + d)], (0.68, 0.6, 0.72), lambda i, k: tone(shade(REED, 0.9), 0.14), 8)
        for z in (-1.8, 1.9):
            tube(s, [(x, y, z - 0.12), (x, y, z + 0.12)], 0.72, PEAT, 7)
    return s


def under_boat():
    """A small punt pushed in under a floor, keel up, with cut peat beside it. y = 0 is the ground."""
    s, grid = Shape(), []
    for q in np.linspace(-4.6, 4.6, 7):
        t = abs(q) / 4.6
        w, y = 1.7 * (1 - 0.5 * t ** 3), 1.75 - 1.1 * t ** 3
        grid.append([(e * w * a, y * b + 0.1, q) for e, a, b in ((-1, 1.1, 0.05), (-1, 0.95, 0.6), (-1, 0.72, 1), (1, 0.72, 1), (1, 0.95, 0.6), (1, 1.1, 0.05))])
    sheet(s, grid, 0.2, lambda i, j: tone(PEAT, 0.12), TAR)
    return peats(s, 2.0, 2.4, 3, 2)


# ---------------------------------------------------------------- the open shell
def side(q, color):
    """An end wall, for the left (-1) or right (1). Lapped boards outside, planks inside, buttressed; a tall leaf of still water is set in it."""
    s, mid, f = Shape(), (BZ + FZ) / 2, FZ
    slab(s, (-0.35, 0.35), (0.02, H), (BZ, FZ), shade(color, 0.55))
    a, b = (f, BZ) if q > 0 else (BZ, f)
    lap(s, quad((q * 0.75, 0.1, a), (q * 0.75, 0.1, b), (q * 0.36, H, b), (q * 0.36, H, a)), 1.5, 7.4, color, 0.26, 0.05)
    s.hull([(q * x, y, z) for x, y in ((0.3, 0.02), (0.74, 0.02), (0.3, H)) for z in (BZ, FZ)], shade(color, 0.55))
    one = Shape()
    l, r = (-FZ + 0.1, -BZ - 0.1) if q < 0 else (BZ + 0.1, FZ - 0.1)
    staves(one, (l, r), (0.1, H - 0.4), 0.35, shade(color, 0.9), 8, 0.22)
    s.add(one, yaw=90 if q < 0 else -90)
    slab(s, sorted((-q * 0.3, -q * 0.95)), (3.4, 4.0), (BZ + 0.1, FZ - 0.2), WOOD)
    slab(s, (-0.75, 0.75), (H - 0.9, H + 0.6), (BZ + 0.14, FZ - 0.1), PEAT)
    # the leaf of water in its frame
    slab(s, (-1.0, 1.0), (4.2, 11.6), (mid - 1.5, mid + 1.5), WATER)
    slab(s, (-1.05, 1.05), (7.4, 7.75), (mid - 1.5, mid + 1.5), SHEEN)
    for z in (mid - 1.85, mid + 1.85):
        timber(s, (0, 3.4, z), (0, 12.4, z), 2.7, 0.7, PEAT)
    slab(s, (-1.5, 1.5), (11.6, 12.5), (mid - 2.7, mid + 2.7), WOOD)
    slab(s, (-1.45, 1.45), (3.5, 4.2), (mid - 2.4, mid + 2.4), WOOD)
    for z in (BZ + 1.2, FZ - 2.2):  # buttresses
        timber(s, (q * 1.7, 0.0, z), (q * 0.55, 11.4, z), 1.0, 1.0, tone(PEAT, 0.06))
        slab(s, sorted((q * 0.2, q * 2.0)), (2.6, 3.1), (z - 0.6, z + 0.6), METAL)
    # the corner posts, leaning in
    timber(s, (0, -1.5, FZ + 0.75), (0, H + 1.2, FZ + 0.1), 1.9, 1.7, tone(PEAT, 0.04), 0.85)
    for y in (1.6, 11.6):
        slab(s, (-1.06, 1.06), (y, y + 0.6), (FZ - 0.35, FZ + 1.62 - y * 0.045), METAL)
    timber(s, (0, -1.5, BZ - 0.3), (0, H + 0.9, BZ - 0.1), 1.6, 1.5, tone(PEAT, 0.04))
    return s


def back():
    """Two panels of boards with a gap that standing water fills."""
    s = Shape()
    for q in (-1, 1):
        x = sorted((q * 4.6, q * (W - 0.4)))
        slab(s, x, (0.02, H), (BZ - 0.3, BZ + 0.3), shade(SAGE, 0.55))
        staves(s, x, (0.1, H - 0.4), BZ + 0.3, shade(SAGE, 0.9), 5, 0.3, 0.2)
        lap(s, quad((x[1], 0.1, BZ - 0.3), (x[0], 0.1, BZ - 0.3), (x[0], H, BZ - 0.3), (x[1], H, BZ - 0.3)), 1.5, 6.6, SAGE, 0.26, 0.05)
        timber(s, (q * 4.75, 0.02, BZ), (q * 4.75, H - 0.1, BZ), 1.1, 1.7, PEAT)
        slab(s, sorted((q * 5.1, q * (W - 0.6))), (3.4, 4.0), (BZ - 0.75, BZ + 0.85), WOOD)
    slab(s, (-W + 0.7, W - 0.7), (H - 0.8, H + 0.9), (BZ - 0.75, BZ + 0.75), PEAT)
    for y in (4.6, 9.2):
        timber(s, (-5.2, y, BZ - 0.85), (5.2, y + 0.15, BZ - 0.85), 0.42, 0.6, tone(WOOD, 0.06))
    timber(s, (-4.6, 0.6, BZ - 0.85), (4.4, 9.1, BZ - 0.9), 0.3, 0.55, tone(PEAT, 0.06))
    for x, q in ((-2.9, 0.5), (0.2, -0.3)):  # sheaves of reed tied to the rail
        for low, high in (((2.6, 0.75), (4.9, 0.42)), ((4.9, 0.42), (7.6 + q, 0.9))):
            s.hull([(x + a * w, y, BZ - 1.45 - b * w * 0.6) for y, w in (low, high) for a, b in ((-1, -0.4), (-0.4, -1), (0.4, -1), (1, -0.4), (0.7, 1), (-0.7, 1))], tone(shade(REED, 0.92), 0.08))
    return slab(s, (-W + 0.7, W - 0.7), (0.02, 0.8), (BZ - 0.7, BZ + 0.7), FOOT)


def water(wide=4.5, tall=12.5):
    """A sheet of still water that stands by itself: nearly flat, two faint bands, a thin lip along its top. Origin at the middle of its foot."""
    s, xs, rows = Shape(), np.linspace(-wide, wide, 6), (0, 0.3, 0.52, 0.76, 0.975, 1.0)
    line = rng.uniform(-0.09, 0.09, len(xs))  # the ragged skyline of the marsh, where the dark ends and the dim sky begins
    grid = [[(x, tall * (v + (line[i] if n == 2 else 0)) + (0.1 * math.sin(x * 0.9 + n) if n in (1, 3) else 0), 0.09 * math.sin(x * 0.7 + n) + (0.12 if n == 5 else 0)) for n, v in enumerate(rows)] for i, x in enumerate(xs)]
    return sheet(s, grid, 0.35, lambda i, j: tone((shade(WATER, 0.62), shade(WATER, 0.85), shade(SHEEN, 1.05), shade(SHEEN, 1.2), shade(PALE, 0.7))[j], 0.05), shade(WATER, 0.94))


def lintel():
    """The beam over the front: one great adzed timber, strapped, with a lighter one under it on knees. It and the walls are apart, so the
    way in stays open."""
    s = Shape()
    timber(s, (-W + 0.7, 14.0, FZ), (W - 0.7, 14.0, FZ), 1.3, 2.0, tone(WOOD, 0.04))
    timber(s, (-W + 0.8, 12.75, FZ + 0.02), (W - 0.8, 12.75, FZ + 0.02), 0.9, 0.5, tone(PEAT, 0.04))
    for x in (-8, 0, 8):
        slab(s, (x - 0.4, x + 0.4), (12.92, 15.1), (FZ - 0.75, FZ + 0.75), METAL)
        for y in (13.5, 14.6):
            peg(s, (x, y, FZ + 0.75), (0, 0, 1), 0.2)
    for q in (-1, 1):
        timber(s, (q * 10.9, 9.6, FZ), (q * 8.6, 12.6, FZ), 0.8, 0.8, PEAT)
        lantern(s, (q * 6.6, 12.5, FZ + 0.9), 0.5)
    for x in np.linspace(-9.4, 9.4, 5):  # joists that carry the loft, ends out over the beam
        slab(s, (x - 0.4, x + 0.4), (15.0, 15.8), (FZ - 1.6, FZ + 1.5), tone(PEAT, 0.08))
    return s


def front():
    """Half of a home's front, alike on both faces: a low boarded wall, and water standing in the frame above it. Its middle is its origin."""
    s = Shape()
    for x in (-3.0, 3.0):
        timber(s, (x, 0.02, 0), (x, 12.5, 0), 0.9, 1.2, tone(PEAT, 0.05))
    slab(s, (-2.6, 2.6), (0.02, 3.9), (-0.35, 0.35), TAR)
    for f in (0, 180):
        one = Shape()
        lap(one, quad((-2.6, 0.1, 0.35), (2.6, 0.1, 0.35), (2.6, 3.9, 0.35), (-2.6, 3.9, 0.35)), 1.25, 3, CLAY, 0.24, 0.05)
        s.add(one, yaw=f)
    slab(s, (-2.7, 2.7), (3.9, 4.4), (-0.95, 0.95), WOOD)
    slab(s, (-2.7, 2.7), (4.3, 12.5), (-0.14, 0.14), WATER)
    slab(s, (-2.65, 2.65), (7.2, 7.5), (-0.2, 0.2), SHEEN)
    slab(s, (-2.6, 2.6), (9.4, 9.8), (-0.32, 0.32), PEAT)
    slab(s, (-0.17, 0.17), (4.4, 12.4), (-0.3, 0.3), PEAT)
    jar(s, (-1.5, 4.4, 0.5), 0.42, CLAY)
    lathe(s, (1.4, 4.4, 0.55), [(0.2, 0), (0.3, 0.5), (0.24, 0.45)], LINEN, 8)
    return s


def door():
    """One of two leaves, hung at its origin and reaching along +X; alike on both faces."""
    s = Shape()
    slab(s, (0.1, 3.9), (0.15, 11.8), (-0.22, 0.22), TAR)
    for k in range(4):
        x = 0.12 + k * 0.945
        slab(s, (x + 0.03, x + 0.91), (0.2, 11.75), (-rng.uniform(0.28, 0.34), rng.uniform(0.28, 0.34)), tone(RUST, 0.08))
    for y in (2.4, 9.4):
        slab(s, (0.14, 3.3), (y, y + 0.55), (-0.44, 0.44), METAL)
        for x in (0.7, 1.7, 2.7):
            for f in (-1, 1):
                peg(s, (x, y + 0.27, f * 0.44), (0, 0, f), 0.15)
    return slab(s, (3.2, 3.5), (5.2, 6.8), (-0.6, 0.6), METAL)


def gable(s, half, y0, ridge, z, face, color, x=0.0, loft=True):
    """The end of a roof: boards up to the ridge, a tie beam across its foot, and a loft hatch."""
    top = 0.6
    a, b = (-half, half) if face > 0 else (half, -half)
    c, d = (top, -top) if face > 0 else (-top, top)
    s.hull([(x + u, y, z + w) for u, y in ((-half, y0), (half, y0), (-top, ridge), (top, ridge)) for w in (-0.25, 0.25)], shade(color, 0.55))
    lap(s, quad((x + a, y0, z + face * 0.25), (x + b, y0, z + face * 0.25), (x + c, ridge, z + face * 0.25), (x + d, ridge, z + face * 0.25)), 1.5, 5, color, 0.26, 0.05)
    if loft:
        window(s, (x, y0 + (ridge - y0) * 0.42, z + face * 0.3), 1.7, 3.2, 0 if face > 0 else 180, lit=loft == "lit")
    return s


def shell_roof(color, reed):
    """The roof of the shell, very steep. y = 0 is the wall top. The gable stands back under it, so that a sign can hang there."""
    s = Shape()
    roof(s, (-13.1, -0.9), (13.1, -0.9), (0, 18.6), -10.9, 9.2, color, reed, small=1.12)
    gable(s, 11.3, 0.6, 16.6, FZ - 0.4, 1, PLUM if reed else SAGE, loft=False)
    gable(s, 11.3, 0.6, 16.6, BZ + 0.3, -1, PLUM if reed else SAGE)
    timber(s, (-10.4, 2.2, FZ + 0.35), (10.4, 2.2, FZ + 0.35), 0.8, 1.0, PEAT)
    for q in (-1, 1):  # struts that carry the front of the roof
        timber(s, (q * 11.5, -3.6, FZ + 0.9), (q * 11.7, 0.2, 8.4), 0.8, 0.8, PEAT)
        timber(s, (q * 10.2, 2.4, FZ + 0.4), (q * 4.8, 10.4, FZ + 0.4), 0.7, 0.6, PEAT)
    for z in (-5, 0.4):  # collars across the room
        timber(s, (-9.6, 4, z), (9.6, 4, z), 0.8, 1.1, PEAT)
    return s
# ---------------------------------------------------------------- the shut homes; y = 0 is the deck
def tall(a, b, cloth):
    """Two floors and a loft on a narrow foot; the upper floor hangs out over the lower on its joists."""
    s = Shape()
    wall(s, (-7.6, 7.6), -8.6, 4.4, 0.02, 13.4, a, 0.35)
    for x in np.linspace(-7, 7, 6):
        slab(s, (x - 0.42, x + 0.42), (13.2, 14.1), (-9.7, 6.9), tone(PEAT, 0.07))
    wall(s, (-8.4, 8.4), -9.2, 5.9, 14.1, 22.4, b, 0.0, wide=5.6)
    timber(s, (-8.7, 14.4, 6.1), (8.7, 14.4, 6.1), 0.8, 0.9, PEAT)
    for q in (-1, 1):
        timber(s, (q * 7.3, 9.4, 4.6), (q * 7.7, 13.4, 6.3), 0.8, 0.8, PEAT)
        window(s, (q * 4.1, 16.2, 6.1), 1.9, 4.4, lit=q > 0)
        window(s, (q * 7.9, 4.6, -2.4), 1.8, 5.6, 90 * q)
        window(s, (q * 8.6, 16.4, -2.0), 1.7, 3.8, 90 * q, lit=q < 0)
        timber(s, (q * 8.6, 14.8, -7.6), (q * 8.6, 21.6, -4.4), 0.7, 0.5, PEAT)
        timber(s, (q * 8.6, 14.8, 4.6), (q * 8.6, 21.6, 1.4), 0.7, 0.5, PEAT)
    timber(s, (0, 14.8, 6.15), (0, 22.0, 6.15), 0.9, 0.7, PEAT)
    shut_door(s, 4.4, RUST, high=11.6)
    roof(s, (-9.8, 21.6), (9.8, 21.6), (0, 38.4), -10.6, 8.0, cloth, small=1.15)
    gable(s, 8.3, 22.3, 36.4, 5.6, 1, a, loft=True)
    gable(s, 8.3, 22.3, 36.4, -8.9, -1, a, loft=False)
    chimney(s, 5.4, -5.6, 24, 39.5)
    lantern(s, (6.6, 12.9, 6.0), 0.9)
    peats(s, 8.6, -5.4)
    cask(s, (-10.6, 0.05, 2.6), 1.25, 3.4)
    for x in (5.9, 6.6):  # boots left by the door
        slab(s, (x, x + 0.4), (0.05, 1.0), (6.3, 6.7), FOOT)
        slab(s, (x, x + 0.4), (0.05, 0.35), (6.6, 7.2), FOOT)
    return s


def salt(a, b, cloth):
    """A narrow house whose roof runs down one side almost to the deck, over a store for eel baskets and reed. The coat of reed is thick."""
    s = Shape()
    wall(s, (-7.4, 5.6), -8.8, 4.6, 0.02, 20.4, a, 0.3)
    wall(s, (5.4, 11.6), -8.4, 2.4, 0.02, 8.8, b, 0.0, sides="FBR")
    shut_door(s, 4.6, shade(WOOD, 1.35), swap=-1)
    window(s, (-3.4, 15.2, 4.55), 1.7, 3.6, lit=True)
    window(s, (2.2, 15.2, 4.55), 1.7, 3.6)
    window(s, (-7.3, 5, -2.4), 1.9, 6.4, -90)
    window(s, (-7.15, 14.6, -4.6), 1.6, 3.2, -90)
    roof(s, (-9.6, 18.4), (13.0, 7.2), (-0.8, 34.6), -10.4, 7.2, cloth, reed=True, small=1.1)
    for z, f in ((4.0, 1), (-8.3, -1)):  # its ends, higher on one side
        s.hull([(x, y, z + w) for x, y in ((-7.3, 20.2), (5.5, 20.2), (5.5, 22.2), (-1.4, 32.6), (-0.2, 32.6), (-7.3, 21.4)) for w in (-0.25, 0.25)], shade(b, 0.55))
        l, r = (-7.2, 5.4) if f > 0 else (5.4, -7.2)
        c, d = (-0.2, -1.4) if f > 0 else (-1.4, -0.2)
        lap(s, quad((l, 20.2, z + f * 0.25), (r, 20.2, z + f * 0.25), (c, 32.6, z + f * 0.25), (d, 32.6, z + f * 0.25)), 1.6, 5, b, 0.26, 0.05)
    timber(s, (-8, 20.2, 4.75), (6.2, 20.2, 4.75), 0.9, 1.1, PEAT)
    slab(s, (6.6, 10.6), (0.3, 7.0), (2.3, 2.75), TAR)  # the store's low hatch
    for k in range(4):
        slab(s, (6.65 + k * 0.98, 7.58 + k * 0.98), (0.4, 6.9), (2.7, 2.95), tone(PEAT, 0.1))
    timber(s, (6.0, 7.4, 2.9), (11.2, 7.4, 2.9), 0.8, 0.8, WOOD)
    chimney(s, -4.6, -5.2, 22, 36.5, 2.8)
    lantern(s, (-6.4, 12.8, 6.0), 0.9)
    for x, z, r in ((8.0, 5.0, 1.0), (10.4, 5.8, 0.85)):  # eel baskets on end
        lathe(s, (x, 0.05, z), [(r, 0), (1.1 * r, 1.2), (0.9 * r, 2.6), (0.45 * r, 3.8), (0.55 * r, 4.2)], lambda i, k: tone((REED, shade(REED, 0.8))[(i + k) % 2], 0.05), 10)
    peats(s, -12.2, -6.6, 5, 4)
    peats(s, -12.2, -4.4, 3, 4)
    return s


def pile_legs():
    """Four long piles with braces, the landing, and the stair down from it. y = 0 is the ground."""
    s = Shape()
    feet = [(x, z) for x in (-6.4, 6.4) for z in (-8.4, 1.0)]
    for x, z in feet:
        tube(s, [(x, UP - 0.4, z), (x * 1.06, 3.4, z), (x * 1.14, 0, z * 1.05), (x * 1.18, -4, z * 1.08), (x * 1.18, -16, z * 1.08)], (0.95, 0.85, 0.95, 1.0, 1.0), lambda i, k: tone((PEAT, shade(PEAT, 0.85), shade(MOSS, 0.7), FOOT)[i], 0.05), 8)
        tube(s, [(x * 1.02, 4.9, z), (x * 1.05, 4.0, z)], 1.06, METAL, 8)
        for k in range(4):  # stones heaped at its foot
            t = 1.57 * k + x
            s.rock((x * 1.14 + math.sin(t) * 1.7, 0.1, z * 1.05 + math.cos(t) * 1.7), (1.9, 1.3, 1.7), tone(STONE, 0.12), k + int(abs(z)), 9)
    for x in (-1, 1):
        timber(s, (x * 6.5, 5.0, -8.0), (x * 7.3, 0.8, 0.8), 0.5, 0.8, PEAT)
        timber(s, (x * 6.5, 5.0, 0.6), (x * 7.3, 0.8, -8.4), 0.4, 0.7, shade(PEAT, 0.9))
        timber(s, (x * 6.4, 5.1, -8.4), (-x * 7.2, 0.8, -8.9), 0.7, 0.4 + 0.1 * x, PEAT)
    grid = []  # the family's punt, slung under the floor for the winter
    for q in np.linspace(-6.4, 6.4, 7):
        t = abs(q) / 6.4
        w, y = 1.7 * (1 - 0.45 * t ** 3), 2.75 + 1.1 * t ** 3
        grid.append([(q, y + b, -5.9 + e * w * a_) for e, a_, b in ((-1, 1.1, 1.5), (-1, 0.95, 0.6), (-1, 0.75, 0), (1, 0.75, 0), (1, 0.95, 0.6), (1, 1.1, 1.5))])
    sheet(s, [row[::-1] for row in grid], 0.22, lambda i, j: tone(PEAT, 0.1), TAR)
    for x in (-3.6, 3.6):
        tube(s, [(x, UP - 0.8, -7.9), (x, 3.2, -7.8), (x, 2.5, -5.9), (x, 3.2, -4.0), (x, UP - 0.8, -3.9)], 0.12, REED, 4)
    timber(s, (-5.6, 4.6, 0.6), (5.6, 4.6, 0.6), 0.26, 0.26, WOOD)  # eels on a pole, and a table to split them on
    for k in range(7):
        x, long = -4.9 + 0.62 * k, rng.uniform(1.7, 2.5)
        tube(s, [(x, 4.6, 0.6), (x + 0.1, 4.6 - long * 0.5, 0.62), (x, 4.6 - long, 0.6)], (0.1, 0.2, 0.04), tone(shade(FOOT, 1.8), 0.1), 4)
    worn(s, (0.6, 4.9), (2.0, 2.35), (-1.6, 0.0), tone(WOOD, 0.08), 0.1)
    for x in (1.0, 4.5):
        for z in (-1.35, -0.25):
            timber(s, (x, -4, z), (x, 2.05, z), 0.3, 0.3, PEAT)
    cask(s, (-4.6, -0.3, -1.6), 1.05, 2.7)
    for x, z, r in ((-2.4, -1.4, 0.62), (-3.0, 2.2, 0.55)):  # eel traps on end
        lathe(s, (x, -0.2, z), [(r, 0), (1.1 * r, 0.8), (0.9 * r, 1.9), (0.4 * r, 2.7), (0.6 * r, 3.0)], lambda i, k: tone((REED, shade(REED, 0.75))[(i + k) % 2], 0.05), 9)
    slab(s, (-4.9, 4.9), (UP - 0.9, UP - 0.3), (2.4, 5.9), TAR)
    for k in range(3):
        worn(s, (-5.1, 5.1), (UP - 0.5, UP), (2.5 + k * 1.22, 3.66 + k * 1.22), tone(WOOD, 0.13), 0.12)
    for k in range(9):
        y, z = UP - 1.2 * (k + 1), 6.16 + 1.15 * k
        worn(s, (-4.4 - rng.uniform(0, 0.2), 4.4 + rng.uniform(0, 0.2)), (y - (0.6 if k < 4 else 1.4), y), (z, z + 1.3 - 0.01 * k), tone(WOOD, 0.13), 0.12)
    for x in (-4.85, 4.85):
        timber(s, (x, UP - 0.5, 5.7), (x, -5.6, 16.3), 0.7, 1.1, tone(PEAT, 0.05))
        timber(s, (x, UP - 0.6, 5.5), (x, UP + 3.5, 5.5), 0.6, 0.6, PEAT)
        timber(s, (x, -2, 12.0), (x, 2.9, 12.0), 0.6, 0.6, PEAT)
        timber(s, (x, UP + 3.1, 5.4), (x, 2.7, 12.1), 0.35, 0.5, WOOD)
        timber(s, (x, 0, 5.4), (x, UP - 0.8, 5.4), 0.8, 0.8, PEAT)
    return s


def pile_house(a, b, cloth):
    """The home on the high piles: one tall room under a steep hipped roof, with a hoist at the back for the days when the water is up."""
    s = Shape()
    slab(s, (-7.9, 7.9), (UP - 0.9, UP - 0.1), (-10.2, 2.4), PEAT)
    wall(s, (-7.4, 7.4), -9.8, 1.6, UP, UP + 14.6, a, 0.5)
    shut_door(s, 1.6, OXBLOOD, y=UP, high=11.4)
    for q in (-1, 1):
        window(s, (q * 7.25, UP + 4.4, -4.2), 2.0, 6.6, 90 * q, lit=q > 0)
        timber(s, (q * 7.0, UP + 9.2, 1.5), (q * 7.4, UP + 13.8, 3.6), 0.7, 0.7, PEAT)
    y, top = UP + 14.0, UP + 29.5
    low, high = [(-9.4, 4.4), (9.4, 4.4), (9.4, -11.8), (-9.4, -11.8)], [(-0.5, -2.6), (0.5, -2.6), (0.5, -5.4), (-0.5, -5.4)]
    s.hull([(x * 0.97, y, z) for x, z in low] + [(x, top - 0.3, z) for x, z in high], TAR)
    for k in range(4):
        (p, q), (u, v), (m, n), (i, j) = low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]
        lap(s, quad((p, y, q), (u, y, v), (m, top, n), (i, top, j)), 1.75, 2.2, moss(cloth), 0.36, 0.35, 1)
        timber(s, (p * 1.02, y + 0.1, q * 1.02), (i, top + 0.4, j), 0.5, 0.6, tone(PEAT, 0.06))
        timber(s, (p, y - 0.1, q), (u, y - 0.1, v), 0.5, 0.7, PEAT)
    timber(s, (0, top - 0.6, -1.6), (0, top + 0.3, -6.4), 0.9, 0.9, PEAT)
    timber(s, (0, top, -4), (0, top + 4.4, -4), 0.4, 0.4, METAL, 0.3)
    chimney(s, -4.4, -7.6, UP + 17, UP + 29, 2.4)
    s.hull([(x, y_, z) for x in (-1.5, 1.5) for y_, z in ((UP + 19, 2.4), (UP + 19, -1), (UP + 22.4, 1.6), (UP + 22.4, -1.6))], shade(b, 0.7))  # a dormer over the door
    window(s, (0, UP + 19.0, 2.2), 1.8, 2.8, lit=True)
    lap(s, quad((-2.2, UP + 22.2, 3.4), (2.2, UP + 22.2, 3.4), (1.8, UP + 24.4, -1.2), (-1.8, UP + 24.4, -1.2)), 1.2, 1.4, cloth, 0.3, 0.3, 1)
    lantern(s, (-6.0, UP + 12.6, 3.0), 0.8)
    timber(s, (5.6, UP + 11.6, -9.6), (5.6, UP + 12.6, -13.0), 0.7, 0.8, PEAT)
    s.beam((5.6, UP + 12.2, -12.6), (5.6, UP + 1.5, -12.6), 0.16, REED, 4)
    cask(s, (5.6, UP - 1.6, -12.6), 1.0, 2.8)
    return s


MERE_X = 9.6  # the middle of the sheet of water beside a water house


def mere(a, b, cloth):
    """A narrow tower beside a frame of old posts in which a sheet of black water stands, taller than a door by half. The tower's windows are dark."""
    s = Shape()
    wall(s, (-10.4, 5.0), -8.4, 4.4, 0.02, 24.4, a, 0.7)
    turned(s, lambda o: shut_door(o, 4.4, shade(TEAL, 1.15), hood=1.6), (-0.6, 0, 0), 0)
    timber(s, (-10.6, 14.4, 4.35), (5.2, 14.4, 4.35), 0.9, 1.1, PEAT)
    for x in (-6.4, 1.0):
        window(s, (x, 16.8, 3.95), 1.8, 4.6)
    window(s, (-10.05, 6, -2.2), 1.8, 7, -90)
    window(s, (4.75, 17.4, -2.2), 1.6, 3.8, 90)
    y, top = 23.8, 41.0
    low, high = [(-12.0, 6.6), (6.6, 6.6), (6.6, -10.6), (-12.0, -10.6)], [(-3.2, -1.4), (-2.2, -1.4), (-2.2, -2.6), (-3.2, -2.6)]
    s.hull([(x, y, z) for x, z in low] + [(x, top - 0.3, z) for x, z in high], TAR)
    for k in range(4):
        (p, q), (u, v), (m, n), (i, j) = low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]
        lap(s, quad((p, y, q), (u, y, v), (m, top, n), (i, top, j)), 1.75, 2.2, moss(cloth), 0.36, 0.35, 1)
        timber(s, (p, y, q), (i, top + 0.3, j), 0.5, 0.6, tone(PEAT, 0.06))
        timber(s, (p, y - 0.2, q), (u, y - 0.2, v), 0.5, 0.7, PEAT)
    timber(s, (-2.7, top - 0.6, -2), (-2.7, top + 5, -2), 0.45, 0.45, METAL, 0.3)
    for q in (-1, 1):
        x = MERE_X + q * 3.5
        timber(s, (x, -1.2, -2.2), (x - q * 0.1, 18.4, -2.4), 1.0, 1.3, tone(PEAT, 0.05))
        timber(s, (x, 0.4, 2.6), (x, 9.6, -1.9), 0.6, 0.7, PEAT)
        slab(s, (x - 0.65, x + 0.65), (3, 3.6), (-3.0, -1.5), METAL)
        slab(s, (x - 0.65, x + 0.65), (13, 13.6), (-3.0, -1.6), METAL)
    timber(s, (MERE_X - 4.0, 18.3, -2.4), (MERE_X + 4.0, 18.3, -2.4), 1.1, 1.1, WOOD)
    slab(s, (MERE_X - 3.1, MERE_X + 3.1), (0.02, 0.6), (-3.1, -1.4), STONE)
    slab(s, (MERE_X - 1.4, MERE_X + 1.2), (1.9, 2.3), (4.6, 6.4), WOOD)  # a stool set to face it, and somebody's cup
    for x in (MERE_X - 1.2, MERE_X + 0.8):
        slab(s, (x, x + 0.3), (0.02, 1.95), (4.8, 6.2), PEAT)
    lathe(s, (MERE_X + 0.6, 2.3, 5.4), [(0.2, 0), (0.3, 0.55), (0.24, 0.5)], LINEN, 8)
    lantern(s, (-7.4, 13.8, 5.6), 0.9)
    chimney(s, -8.4, -6.0, 24, 38, 2.6)
    return s


def mere_light():
    """What the sheet shows: a doorway standing open with a lamp behind it, in a house that is not there. It lies on the face of the water."""
    s = Shape()
    slab(s, (-1.5, 1.5), (1.2, 7.4), (-0.06, 0), shade(WARM, 0.8))
    s.hull([(x, y, z) for x, y in ((-1.5, 1.2), (-1.5, 7.4), (-0.1, 1.7), (-0.1, 7.0)) for z in (0.02, 0.08)], shade(DEEP, 1.2))  # its door, half open
    for x in (-2.6, 1.7):
        slab(s, (x, x + 0.9), (10.4, 12.6), (-0.06, 0), shade(WARM, 0.7))
    return s


def home_room():
    """A box bed, a stove, a table and stools: everything that fills an open home. Its floor is the deck."""
    s = Shape()
    slab(s, (-10.6, -6.2), (0.1, 1.9), (-8.6, -1.2), WOOD)
    slab(s, (-10.4, -6.4), (1.8, 2.6), (-8.4, -1.4), LINEN)
    slab(s, (-10.5, -6.3), (2.3, 2.9), (-5.6, -1.3), OXBLOOD)
    worn(s, (-10.0, -6.9), (2.5, 3.2), (-8.2, -6.8), LINEN, 0.3)
    for z in (-8.7, -1.1):
        for x in (-10.6, -6.2):
            timber(s, (x, 0.05, z), (x, 9.4, z), 0.6, 0.6, PEAT)
        slab(s, (-10.9, -5.9), (9.1, 9.7), (z - 0.4, z + 0.4), PEAT)
    slab(s, (-10.7, -6.1), (9.6, 9.9), (-8.8, -1.0), WOOD)
    slab(s, (-10.6, -6.2), (2.6, 9.2), (-8.75, -8.6), shade(WOOD, 0.8))
    lathe(s, (8.2, 0, -6.6), [(1.9, 0.05), (2.0, 0.5), (1.7, 0.7), (1.8, 3.8), (2.0, 4.0), (1.9, 4.4), (0.6, 4.9), (0.55, 13)], lambda i, k: (FOOT, FOOT, shade(FOOT, 1.5), FOOT, METAL, FOOT, FOOT)[i], 14)
    slab(s, (7.4, 9.0), (1.4, 2.9), (-4.95, -4.65), GLASS)
    for k in range(3):
        slab(s, (7.3 + k * 0.7, 7.5 + k * 0.7), (1.3, 3.0), (-4.75, -4.5), FOOT)
    slab(s, (6.6, 10.4), (3.0, 3.45), (-2.8, 0.6), tone(WOOD, 0.05))
    for x in (7.0, 10.0):
        for z in (-2.4, 0.2):
            slab(s, (x - 0.22, x + 0.22), (0.05, 3.05), (z - 0.22, z + 0.22), PEAT)
    for x, z in ((5.3, -1.1), (8.4, 2.0)):
        slab(s, (x - 0.8, x + 0.8), (1.8, 2.15), (z - 0.8, z + 0.8), WOOD)
        for u in (-0.6, 0.6):
            for v in (-0.6, 0.6):
                slab(s, (x + u - 0.13, x + u + 0.13), (0.05, 1.85), (z + v - 0.13, z + v + 0.13), PEAT)
    jar(s, (9.4, 3.45, -1.9), 0.55, CLAY)
    lathe(s, (7.6, 3.45, -0.6), [(0.6, 0), (0.85, 0.3), (0.75, 0.25)], LINEN, 10)
    slab(s, (2.8, 5.4), (0.1, 2.4), (-8.7, -6.9), WOOD)
    slab(s, (2.7, 5.5), (2.3, 2.7), (-8.75, -6.75), PEAT)
    return slab(s, (3.8, 4.4), (1.5, 2.45), (-6.95, -6.7), METAL)


# ---------------------------------------------------------------- shops
def counter():
    """A heavy board on a planked front. y = 0 is the floor."""
    s, half = Shape(), 4.7
    slab(s, (-half, half), (0.05, 3.2), (-0.9, 0.9), TAR)
    staves(s, (-half, half), (0.1, 3.0), 0.9, WOOD, 7, 0.25, 0.12)
    slab(s, (-half - 0.05, half + 0.05), (0.05, 0.55), (0.6, 1.35), PEAT)
    worn(s, (-half - 0.5, half + 0.5), (3.15, 3.75), (-1.3, 1.6), tone(shade(WOOD, 1.25), 0.03), 0.14)
    for x in (-half + 0.1, half - 0.1):
        timber(s, (x, 0.05, 1.05), (x, 3.2, 1.05), 0.7, 0.6, PEAT)
        slab(s, (x - 0.45, x + 0.45), (3.2, 3.82), (-0.5, 1.7), METAL)
    return s


def shelf():
    """Two broad boards between posts, against a wall. y = 0 is the floor and z = 0 its back."""
    s = Shape()
    slab(s, (-3.2, 3.2), (0.6, 12), (0.05, 0.3), TAR)
    for y in (2.7, 7.1):
        slab(s, (-3.4, 3.4), (y, y + 0.4), (0.1, 2.5), tone(shade(WOOD, 1.2), 0.05))
        for q in (-1, 1):
            timber(s, (q * 3.0, y - 1.3, 0.4), (q * 3.0, y - 0.05, 2.2), 0.3, 0.3, PEAT)
    slab(s, (-3.2, 3.2), (0.05, 2.2), (0.1, 2.2), PEAT)
    slab(s, (-0.06, 0.06), (0.1, 2.1), (2.15, 2.28), FOOT)
    for x in (-3.4, 3.4):
        timber(s, (x, 0, 1.3), (x, 12.6, 0.7), 0.55, 0.9, PEAT)
    return slab(s, (-3.9, 3.9), (12, 12.6), (0.1, 1.5), PEAT)


def pedestal():
    """A post end bound with iron, with a slab of stone on it."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.45, 0.05), (1.3, 0.5), (1.2, 1.5), (1.32, 1.55), (1.32, 1.95), (1.2, 2.0), (1.3, 2.75)], lambda i, k: METAL if i in (2, 3, 4) else tone(PEAT, 0.07), 12)
    return worn(s, (-1.9, 1.9), (2.7, 3.1), (-1.9, 1.9), STONE, 0.18)


def sign_board():
    """A heavy board hung on chains before the gable. A large sample of the goods hangs before it, on SIGN."""
    s = Shape()
    for k in range(4):
        slab(s, (-3.6 + k * 1.8 + 0.04, -1.8 + k * 1.8 - 0.04), (-3.4 + rng.uniform(-0.15, 0.1), 3.4), (0, 0.4), tone(PEAT, 0.1))
    for y in (-2.6, 2.7):
        slab(s, (-3.8, 3.8), (y, y + 0.5), (0.1, 0.6), METAL)
        for x in (-3.2, -1, 1, 3.2):
            peg(s, (x, y + 0.25, 0.6), (0, 0, 1), 0.17)
    for q in (-1, 1):
        s.beam((q * 2.8, 3.2, 0.2), (q * 2.8, 6.6, 0.2), 0.22, METAL, 4)
    return timber(s, (-3.8, 6.8, 0.2), (3.8, 6.8, 0.2), 0.7, 0.8, PEAT)


def good_sword():
    """Stands on its point, 4 high."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.36, 2.7, 0), (0.36, 2.7, 0), (0, 2.7, 0.14), (0, 2.7, -0.14), (-0.34, 0.9, 0), (0.34, 0.9, 0), (0, 0, 0))], STEEL)
    s.hull([(x, y, z) for x, y in ((-0.95, 2.95), (0.95, 2.95), (-0.9, 2.65), (0.9, 2.65)) for z in (-0.17, 0.17)], METAL)
    s.cylinder((0, 2.95, 0), 0.16, 0.8, OXBLOOD, 6)
    return lathe(s, (0, 3.7, 0), [(0.1, 0), (0.28, 0.18), (0.08, 0.4)], METAL, 6)


def good_shield():
    """A boarded shield with an iron rim and boss, 4 high, facing +Z."""
    s, edge = Shape(), [(-1.5, 2.9), (1.5, 2.9), (-0.9, 4), (0.9, 4), (1.3, 1.3), (-1.3, 1.3), (0, 0)]
    plate(s, edge, (0, 0.2), METAL)
    s.hull([(x * 0.86, 0.32 + y * 0.86, z) for x, y in edge for z in (0.1, 0.42)], TEAL)
    slab(s, (-1.25, 1.25), (2.2, 2.5), (0.4, 0.56), METAL)
    return s.hull([(x * 0.6, 2.35 + y * 0.6, 0.45) for x, y in disc(1, sides=8)] + [(0, 2.35, 0.95)], STEEL)


def good_flask():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.7, 0), (0.95, 0.5), (0.95, 1.4), (0.36, 2.0)], lambda i, k: (OXBLOOD, OXBLOOD, shade(MIST, 1.2))[i], 10)
    return lathe(s, (0, 0, 0), [(0.34, 1.95), (0.4, 2.6), (0.3, 3.1)], lambda i, k: (shade(MIST, 1.2), WOOD)[i], 8)


def good_loaf():
    """A basket with two loaves."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.95, 0), (1.25, 0.6), (1.3, 0.85)], lambda i, k: tone((REED, WOOD)[i], 0.08), 10)
    for x, yaw in ((-0.4, 0.2), (0.45, -0.3)):
        s.hull([(x + u * 0.42 + v * yaw, 0.7 + y, v * 0.95) for u, y, v in ((-1, 0, -0.8), (1, 0, -0.8), (-1, 0, 0.8), (1, 0, 0.8), (-0.6, 0.8, -0.6), (0.6, 0.8, -0.6), (-0.6, 0.8, 0.6), (0.6, 0.8, 0.6), (0, 0.4, 1), (0, 0.4, -1))], tone(0x8A6238, 0.05))
    return s


def good_scroll():
    """Three charts standing in a jar."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.7, 0), (0.95, 0.7), (0.8, 1.6), (0.9, 1.9)], lambda i, k: (CLAY, CLAY, PEAT)[i], 7)
    for x, z, roll in ((-0.3, 0.1, 7), (0.3, 0.2, -9), (0, -0.3, -2)):
        s.cylinder((x, 1.4, z), 0.3, 2.3, tone(shade(PALE, 1.12), 0.05), 5, roll=roll)
    return s


def good_trinket():
    """A dull ring on edge on a block, set with a stone that keeps a little marsh light."""
    s = Shape()
    slab(s, (-0.85, 0.85), (0, 0.5), (-0.6, 0.6), PEAT)
    tube(s, [(math.sin(a) * 0.85, 1.4 + math.cos(a) * 0.85, 0) for a in np.linspace(0.3, 2 * math.pi - 0.3, 10)], 0.19, METAL, 4)
    return s.hull([(x, 2.45 + y, z) for x, y, z in ((-0.45, 0, 0), (0.45, 0, 0), (0, 0, 0.35), (0, 0, -0.35), (0, 0.45, 0), (0, -0.5, 0))], shade(LIGHT, 0.95))


# ---------------------------------------------------------------- crafts; built full size for a shell scaled 1.33: x within 14, z from -12 to 6
SIGN = (0, 23.2, 9.3)  # where a craft's figure hangs, before the sign board


def figure(s, draw):
    one = Shape()
    draw(one)
    return s.add(one, SIGN, 0, 1.2)


def bench(s, x, z, wide, deep=2.8, yaw=0):
    one = Shape()
    worn(one, (-wide / 2, wide / 2), (2.8, 3.4), (-deep / 2, deep / 2), shade(WOOD, 1.2), 0.12)
    for q in (-1, 1):
        for d in (-1, 1):
            timber(one, (q * (wide / 2 - 0.4), 0.05, d * (deep / 2 - 0.2)), (q * (wide / 2 - 0.8), 2.9, d * (deep / 2 - 0.6)), 0.5, 0.5, PEAT)
        slab(one, (q * (wide / 2 - 0.55) - 0.2, q * (wide / 2 - 0.55) + 0.2), (1.0, 1.4), (-deep / 2 + 0.4, deep / 2 - 0.4), PEAT)
    return s.add(one, (x, 0, z), yaw)


def hearth(s, x, z, wide, deep, tall, top, mouth=3.4):
    """A forge of field stone: two thick cheeks, a dark mouth between them, a hood that draws in to its stack. It faces +Z at z."""
    h, m = wide / 2, mouth / 2
    for q in (-1, 1):
        for r in range(4):
            y = 0.05 + r * 1.1
            worn(s, sorted((x + q * (m + rng.uniform(-0.1, 0.1)), x + q * (h - 0.05 * r))), (y, y + 1.06), (z - deep, z + rng.uniform(-0.12, 0.12)), tone(STONE, 0.12), 0.18)
    slab(s, (x - m - 0.2, x + m + 0.2), (0.05, 5), (z - deep, z - deep * 0.55), TAR)
    slab(s, (x - m, x + m), (0.05, 1.5), (z - deep, z - 0.4), shade(STONE, 0.6))
    worn(s, (x - h - 0.3, x + h + 0.3), (4.45, 5.4), (z - deep - 0.1, z + 0.4), tone(STONE, 0.05), 0.2)
    n = 6
    for r in range(n):
        a, b = r / n, (r + 1) / n
        g = lambda t: 0.42 + 0.58 * (1 - min(1, t * 2.2)) ** 1.0
        y0, y1 = 5.35 + (top - 5.35) * a, 5.35 + (top - 5.35) * b
        c = z - deep * 0.55
        s.hull([(x + i * h * 0.94 * g(t), y, c + j * deep * 0.5 * g(t)) for t, y in ((a, y0), (b, y1)) for i in (-1, 1) for j in (-1, 1)], tone(STONE, 0.12))
    return slab(s, (x - h - 0.1, x + h + 0.1), (5.35, 5.7), (z - deep, z + 0.15), METAL)


def smith():
    """The hearth, an anvil, and the quench: a block of black water that stands on the floor by itself between two iron posts."""
    s = Shape()
    hearth(s, -7.5, 0.6, 7.6, 6, 5, 19)
    tools = Shape()
    fittings.anvil_on_stump(tools, (0.8, 0, -1.5), 90, 1.15)
    fittings.hammer(tools, (0.5, 2.75, -1.2), yaw=60, pitch=90)
    fittings.ingots(tools, (4.4, 0, 1.6), 20, rows=2)
    cask(s, (-2.4, 0, -0.8), 0.9, 2.0)
    slab(s, (6.6, 10.6), (0.05, 0.7), (-3.8, -0.2), STONE)
    s.hull([(8.6 + x * k, y, -2 + z * k) for y, k in ((0.65, 1), (9.2, 0.94), (9.5, 0.8)) for x in (-1.5, 1.5) for z in (-1.3, 1.3)], WATER)
    slab(s, (7.08, 10.12), (5.4, 5.75), (-3.32, -0.68), SHEEN)
    for q in (-1, 1):
        timber(s, (8.6 + q * 1.95, 0.6, -2), (8.6 + q * 1.8, 10.4, -2), 0.4, 0.9, METAL)
    timber(s, (8.6, 3.2, -0.8), (8.6, 7.4, -0.55), 0.6, 0.18, STEEL)  # a blade left standing in it
    bench(s, 7.6, -10, 9)
    timber(s, (6.2, 7.6, -11.5), (13, 7.6, -11.5), 0.4, 0.4, PEAT)
    for k in range(3):  # what is in use hangs on the rail
        fittings.hammer(tools, (10.6 + 0.8 * k, 7.5, -11.1), roll=180, kind=k % 2)
        fittings.tongs(tools, (7.0 + 0.9 * k, 7.6, -11.1), roll=180)
    tools.colors = [mix(c, 0x4B4F47, 0.5) for c in tools.colors]  # the iron here is dull and brown, not blue
    s.add(tools)

    def hammer(o):
        plate(o, [(-0.35, -2.4), (0.35, -2.4), (0.35, 0.8), (-0.35, 0.8)], (0, 0.5), WOOD)
        plate(o, [(-1.8, 0.7), (1.8, 0.7), (1.8, 2.1), (-1.8, 2.1)], (0, 0.7), STEEL)
    return figure(s, hammer)


def carpenter():
    """A marsh punt in frame, on trestles, with its boards going on."""
    s = Shape()
    for z in (-3.5, -2.5):
        timber(s, (-9.4, 3.0, z), (6.6, 3.0, z), 0.5, 0.5, tone(WOOD, 0.08))
    for x, y in ((-9.4, -1), (6.6, 1)):
        timber(s, (x, 2.8, -3), (x + y * 1.8, 6.4, -3), 0.8, 0.7, PEAT)
    for x in np.linspace(-8, 5.4, 7):
        w = 2.7 * (1 - 0.35 * (abs(x + 1.3) / 7) ** 3)
        slab(s, (x - 0.22, x + 0.22), (3.2, 3.6), (-3 - w * 0.8, -3 + w * 0.8), tone(REED, 0.05))
        for q in (-1, 1):
            timber(s, (x, 3.4, -3 + q * w * 0.75), (x, 6.2, -3 + q * w), 0.4, 0.4, tone(REED, 0.05))
    for q in (-1, 1):
        a, b = (-9.6, 1.2) if q > 0 else (1.2, -9.6)
        side = (a, 3.0, -3 + q * 2.0), (b, 3.0, -3 + q * 2.3), (b, 6.2, -3 + q * 2.95), (a, 6.2, -3 + q * 2.2)
        lap(s, quad(*side), 0.85, 5, WOOD, 0.2, 0.05)
        s.poly([(x, y, z - q * 0.08) for x, y, z in side], [(0, 3, 2, 1)], shade(WOOD, 0.7))  # and from inside her
    for x in (-5.6, 3.6):
        for q in (-1, 1):
            timber(s, (x, 0.05, -3 + q * 3), (x, 2.8, -3 + q * 1.2), 0.6, 0.6, PEAT)
        slab(s, (x - 0.4, x + 0.4), (2.4, 2.9), (-5.6, -0.4), PEAT)
    for k in range(6):  # boards leaning on the wall
        s.hull([(x + 0.2 * k, y, z) for x in (-13 + k * 1.2, -12.05 + k * 1.2) for y, z in ((0.05, -9.8), (0.05, -10.2), (11 + k % 3, -11.6), (11 + k % 3, -12))], tone(WOOD, 0.16))
    bench(s, 9.4, -9.4, 8)
    worn(s, (6.4, 11.2), (3.42, 3.85), (-9.6, -8.2), REED)
    timber(s, (9.6, 3.9, -10.2), (9.6, 4.6, -7.4), 0.12, 0.9, STEEL)  # the saw, left in the cut
    timber(s, (9.6, 4.6, -7.4), (9.6, 4.9, -6.3), 0.35, 1.0, WOOD)
    timber(s, (5.6, 8.6, -11.6), (13, 8.6, -11.6), 0.5, 0.4, PEAT)
    for k in range(4):
        timber(s, (6.4 + k * 1.9, 5.4 + 0.5 * (k % 2), -11.2), (6.4 + k * 1.9, 8.9, -11.2), 0.7 if k % 2 else 0.3, 0.2, STEEL if k % 2 else WOOD)
    for r, n in ((0, 3), (1, 2), (2, 1)):  # logs
        for k in range(n):
            s.beam((8.2, 0.75 + r * 1.05, 0.6 + (k + r / 2) * 1.25), (13, 0.75 + r * 1.05, 0.6 + (k + r / 2) * 1.25), 1.2, tone(PEAT, 0.1), 8)

    def saw(o):
        plate(o, [(-2.5, -0.4), (1.2, -1), (1.2, 1), (-2.5, 0.5)], (0, 0.45), STEEL)
        plate(o, [(1.1, -1.2), (2.5, -0.9), (2.5, 1), (1.1, 1.2)], (0, 0.7), WOOD)
    return figure(s, saw)


def mason():
    """A thin disc of water, turned on edge in a frame, goes through stone. Beside it stands a marker for a grave, half cut."""
    s = Shape()
    worn(s, (-4, 4), (0.05, 0.9), (-6.6, 0.6), STONE, 0.2)
    slab(s, (-3.2, 3.2), (0.85, 1.72), (-5.6, -0.4), PEAT)
    for q in (-1, 1):  # a block parted by the blade
        cut_box(s, sorted((q * 0.45, q * 2.6)), (1.72, 5), (-4.8, -1.2), tone(STONE, 0.06), 0.25)
    blade = Shape()
    blade.hull([(x, y, z) for x, y in disc(3.7, sides=26) for z in (-0.12, 0.12)], WATER)
    blade.hull([(x, y, z) for x, y in disc(2.6, sides=22) for z in (-0.2, 0.2)], SHEEN)
    blade.hull([(x, y, z) for x, y in disc(0.7, sides=12) for z in (-0.6, 0.6)], METAL)
    s.add(blade, (0, 6.2, -3), 90)
    for q in (-1, 1):
        timber(s, (0, 0.2, -3 + q * 5), (0, 11, -3 + q * 4.2), 0.9, 1.0, PEAT)
        slab(s, (-0.6, 0.6), (5.8, 6.6), sorted((-3 + q * 3.9, -3 + q * 5.2)), METAL)
    timber(s, (0, 10.8, -7.8), (0, 10.8, 1.8), 1.0, 1.0, WOOD)
    worn(s, (6.4, 11.4), (0.05, 1.2), (-9.6, -5.4), STONE, 0.3)
    s.hull([(8.9 + x, y, -7.5 + z) for x, y in ((-1.7, 1.1), (1.7, 1.1), (-1.5, 8.6), (1.5, 8.6), (0, 10)) for z in (-0.6, 0.6)], tone(shade(STONE, 1.15), 0.03))
    slab(s, (8.6, 9.2), (3.2, 7.6), (-7.0, -6.75), shade(STONE, 0.7))
    slab(s, (7.9, 9.9), (6.0, 6.5), (-7.0, -6.72), shade(STONE, 0.7))
    for x, z, h, w in ((-9.6, -9, 4.4, 3.4), (-10.4, -5, 2.4, 3), (-6, -9.6, 2, 2.8), (-10, -0.6, 1.6, 2.6)):
        cut_box(s, (x - w / 2, x + w / 2), (0.05, h), (z - w / 2, z + w / 2), tone(STONE, 0.14), 0.25)
    for k, (x, z) in enumerate(((5.2, -1), (4.8, 0.8), (-5, 1.6))):
        s.rock((x, 0.5, z), (1.5, 1.2, 1.3), tone(STONE), k)
    bench(s, 10, 0.6, 5.4)
    for k in range(3):
        s.beam((8.4 + k * 1.5, 3.62, -0.2), (8.8 + k * 1.5, 3.62, 1.4), 0.3, (STEEL, METAL, WOOD)[k], 6)

    def pick(o):
        plate(o, [(-0.3, -2.4), (0.3, -2.4), (0.3, 1.8), (-0.3, 1.8)], (0, 0.45), WOOD)
        for q in (-1, 1):
            plate(o, [(0, 2.2), (0, 1.3), (q * 1.4, 1.7), (q * 1.4, 1), (q * 2.6, 0.1)], (0, 0.65), STEEL)
    return figure(s, pick)


def tanner():
    """Hides laced into square frames of poles, and vats of bark and dye."""
    s = Shape()
    hide = [(-1.7, 2.2), (1.7, 2.2), (2.2, 0.8), (-2.2, 0.8), (1.9, -1.2), (-1.9, -1.2), (0.8, -2.4), (-0.8, -2.4)]
    for x, z, y, c, yaw in ((-8.4, -2, 5.6, 0x7A5638, 26), (0, -5.6, 6.6, 0x5E4632, 0), (8.4, -2, 5.6, 0x8A6A48, -26)):
        one = Shape()
        for q in (-1, 1):
            timber(one, (q * 3.1, -y + 0.05, -0.8), (q * 2.8, 3.6, 0), 0.5, 0.5, PEAT)
            timber(one, (-3.4, q * 3.0, 0.02), (3.4, q * 3.0, 0.02), 0.5, 0.44, WOOD)
            timber(one, (q * 3.0, -y + 0.05, -2.6), (q * 2.8, 2.4, -0.3), 0.35, 0.35, PEAT)
        plate(one, hide, (-0.12, 0.12), c)
        plate(one, [(a * 0.6, b * 0.6) for a, b in hide], (0.08, 0.2), shade(c, 1.12))
        for a, b in hide:
            k = 2.9 / max(abs(a), abs(b))
            one.beam((a, b, 0), (a * k, b * k, 0), 0.1, REED, 3)
        s.add(one, (x, y, z), yaw)
    for x, z, c in ((-11, -9.4, TEAL), (-6.6, -9.8, OXBLOOD), (11, -9.4, 0x5E4226)):
        cask(s, (x, 0, z), 2.1, 3.0)
        s.cylinder((x, 2.9, z), 1.55, 0.2, c, 12)
    timber(s, (1.6, 11.7, -11.4), (9.6, 11.7, -11.4), 0.4, 0.4, PEAT)
    for k in range(4):
        s.hull([(2.4 + k * 1.7 + a, y, z) for a in (0, 1.35) for y, z in ((11.9, -11.6), (11.9, -11.2), (4.6 + k % 2 * 1.6, -11.1), (4.6 + k % 2 * 1.6, -10.8))], tone((0x7A5638, 0x5E4632, 0x8A6A48, PLUM)[k], 0.07))

    def skin(o):
        plate(o, [(-1.1, 1.3), (1.1, 1.3), (1.4, -0.8), (-1.4, -0.8)], (0, 0.5), 0x8A6A48)
        for q in (-1, 1):
            plate(o, [(q * 0.8, 1.3), (q * 1.1, 0.2), (q * 2.4, 1.6), (q * 2, 2.2)], (0, 0.5), 0x8A6A48)
            plate(o, [(q * 1.2, -0.8), (q * 0.4, -0.8), (q * 2.1, -2.1), (q * 1.6, -2.4)], (0, 0.5), 0x8A6A48)
    return figure(s, skin)


def potter():
    """A bottle kiln of brick, a wheel, and shelves of plain jars."""
    s = Shape()
    rings = [(4.7, 0.05), (4.7, 0.8), (4.45, 0.85), (4.5, 3), (4.4, 4.8), (4.5, 4.85), (4.5, 5.3), (4.3, 5.35), (3.7, 7.4), (2.8, 9.4), (1.9, 11.4), (1.35, 14), (1.2, 17.6), (1.45, 17.7), (1.4, 18.2)]
    lathe(s, (-7.6, 0, -5.4), rings, lambda i, k: tone((STONE, STONE, CLAY, CLAY, METAL, METAL, METAL, CLAY, CLAY, shade(CLAY, 0.9), shade(CLAY, 0.8), shade(CLAY, 0.7), FOOT, FOOT)[i], 0.07), 18)
    slab(s, (-9.6, -5.4), (0.05, 5.4), (-1.9, -0.6), tone(STONE, 0.05))
    slab(s, (-9.0, -6.0), (0.1, 4.4), (-0.9, -0.2), TAR)
    worn(s, (-9.9, -5.1), (4.4, 5.5), (-1.9, 0.1), STONE, 0.2)
    lathe(s, (3, 0, -2.4), [(1.9, 0.05), (1.9, 0.5), (0.5, 0.6), (0.5, 2.3), (1.8, 2.35), (1.8, 2.8)], lambda i, k: (WOOD, WOOD, PEAT, PEAT, STONE)[i], 16)
    jar(s, (3, 2.82, -2.4), 1.3, CLAY)
    slab(s, (4.2, 13), (0.05, 11), (-12, -11.7), TAR)
    for y in (0.6, 4.2, 7.8):
        slab(s, (4, 13.2), (y, y + 0.4), (-11.9, -9.2), tone(shade(WOOD, 1.2), 0.05))
        for k in range(3):
            jar(s, (5.6 + k * 3.0, y + 0.4, -10.5), rng.uniform(0.7, 1.05), tone((CLAY, CLAY, STRAW, TEAL)[(k + round(y)) % 4], 0.08))
    for x in (3.9, 13.3):
        timber(s, (x, 0, -9.8), (x, 12.2, -9.8), 0.6, 0.6, PEAT)
    jar(s, (11.2, 0.05, -1.6), 1.7, CLAY)
    jar(s, (9.6, 0.05, 1.2), 1.1, MIST)

    def pot(o):
        plate(o, [(-0.9, -2.3), (0.9, -2.3), (1.9, -0.5), (-1.9, -0.5), (1.6, 0.8), (-1.6, 0.8), (0.7, 1.4), (-0.7, 1.4)], (0, 0.6), CLAY)
        plate(o, [(-0.6, 1.3), (0.6, 1.3), (1.0, 2.2), (-1.0, 2.2)], (0, 0.5), CLAY)
    return figure(s, pot)


def fire():
    s = Shape()
    for x, z, h in ((-1.0, 0, 1.6), (-0.4, 0.3, 2.4), (0.4, 0, 2.9), (1.0, 0.2, 1.8)):
        s.hull([(x + a * 0.5, 0.05 + b * h, z + c * 0.4) for a, b, c in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


# ---------------------------------------------------------------- stores
def crate(s, at, w, c, yaw=0):
    one, h = Shape(), w / 2
    slab(one, (-h, h), (0, w), (-h, h), shade(c, 0.7))
    for f in range(4):
        side_ = Shape()
        staves(side_, (-h, h), (0.05, w - 0.05), h, c, 3, 0.12, 0.1)
        one.add(side_, yaw=90 * f)
    for y in (0.08 * w, 0.78 * w):
        slab(one, (-h - 0.2, h + 0.2), (y, y + 0.14 * w), (-h - 0.2, h + 0.2), PEAT)
    slab(one, (-h - 0.05, h + 0.05), (w - 0.05, w + 0.12), (-h - 0.05, h + 0.05), tone(c, 0.08))
    return s.add(one, at, yaw)


def sack(s, at, c, r=1.2):
    return lathe(s, at, [(0.85 * r, 0), (1.12 * r, 0.35 * r), (1.08 * r, 0.9 * r), (0.8 * r, 1.5 * r), (0.32 * r, 1.85 * r), (0.45 * r, 2.2 * r)], lambda i, k: shade(c, (0.88, 1, 1.04, 0.95, 0.75)[i]), 10)


def crates():
    """A stack for one side of a storehouse, about 9 wide and 7 deep. Its origin is the middle of its foot."""
    s = Shape()
    crate(s, (-2.6, 0.05, -1.4), 3.7, WOOD, 4)
    crate(s, (1.6, 0.05, -1.6), 3.5, shade(WOOD, 1.2), -7)
    crate(s, (-0.9, 3.9, -1.6), 3, WOOD, 14)
    crate(s, (-2.8, 0.05, 1.9), 2, shade(STRAW, 0.8), 20)
    cask(s, (4.6, 0.05, -0.2), 1.3, 3.6)
    jar(s, (2.4, 3.7, -1.4), 0.9, CLAY)
    sack(s, (0.4, 0.05, 2.2), LINEN)
    sack(s, (2.8, 0.05, 1.8), shade(LINEN, 0.85), 1)
    return s


def punt():
    """A black punt, laden, that lies at its mooring as high as a man's head, with no water under it. Its rope hangs slack, almost to the floor."""
    s, n = Shape(), 11
    zs = np.linspace(-7, 7, n)
    grid = []
    for z in zs:
        t = abs(z) / 7
        w, y = 2.3 * (1 - 0.45 * t ** 3), 1.9 * t ** 3.2
        grid.append([(q * w * a, y + b, z) for q, a, b in ((-1, 1.12, 2.1), (-1, 0.98, 0.9), (-1, 0.82, 0.02), (1, 0.0, 0), (1, 0.82, 0.02), (1, 0.98, 0.9), (1, 1.12, 2.1))])
    sheet(s, [row for row in grid], 0.28, lambda i, j: tone(PEAT, 0.09), TAR)
    for j in (0, 6):
        tube(s, [row[j] for row in grid], 0.2, tone(WOOD, 0.04), 5)
    for z in (-6.7, 6.7):
        slab(s, (-1.6, 1.6), (2.6, 3.9), (z - 0.3, z + 0.3), PEAT)
    for z in (-3, 0.6, 3.6):
        slab(s, (-2.35, 2.35), (1.4, 1.7), (z - 0.5, z + 0.5), tone(WOOD, 0.08))
    crate(s, (0.1, 0.35, -1.3), 1.9, WOOD, 8)
    sack(s, (-0.5, 0.35, 2.1), LINEN, 0.9)
    s.beam((1.9, 2.3, -5), (2.4, 2.9, 7.6), 0.22, WOOD, 6)
    return tube(s, [(0, 2.9, 6.9), (0.3, 0.9, 7.6), (0.6, -0.6, 6.0), (1.0, -2.0, 3.0), (1.2, -5.5, 2.2), (1.6, -7.9, 1.6)], 0.11, REED, 5)


def stalls():
    """Three open stalls for the marsh's beasts, each with a trough. Full size for a shell scaled 1.18."""
    s = Shape()
    for x in (-12.2, -4.2, 4.2, 12.2):
        slab(s, (x - 0.15, x + 0.15), (0.05, 5.0), (-10.6, -1.8), TAR)
        for f in (-1, 1):
            for r in range(4):
                slab(s, sorted((x + f * 0.13, x + f * rng.uniform(0.26, 0.36))), (0.15 + r * 1.25, 1.3 + r * 1.25), (-10.6, -1.9), tone(WOOD, 0.12))
        timber(s, (x, 0, -1.6), (x, 8.2, -1.6), 0.9, 0.9, PEAT)
        timber(s, (x, 5.4, -10.6), (x, 5.4, -1.6), 0.6, 0.7, PEAT)
    for x in (-8.2, 0, 8.2):
        slab(s, (x - 3, x + 3), (0.8, 2.9), (-10.6, -8.5), tone(STONE, 0.05))
        slab(s, (x - 2.6, x + 2.6), (2.85, 3.0), (-10.3, -8.8), WATER)
        s.rock((x + 1.2, 0.5, -5.6), (3.2, 1.2, 2.8), tone(REED, 0.06), 9)
        s.rock((x - 1.4, 0.4, -4.6), (2.4, 0.9, 2), tone(REED, 0.06), 4)
    for x in (-4.2, 4.2):  # saddles over the rails
        s.hull([(x + a, y, z) for a, y, z in ((-1.0, 4.6, -3), (1.0, 4.6, -3), (-1.0, 4.8, -5.4), (1.0, 4.8, -5.4), (0, 6.1, -3.4), (0, 6.4, -5.4), (0, 5.8, -4.4))], RUST)
    return s


def silo():
    """A boarded bin holds the grain, high on posts; it runs out below through a chute into a heap. For a shell scaled 1.18."""
    s, z = Shape(), -4.6
    wall(s, (-5, 5), z - 4.4, z + 4.4, 9.6, 19, STRAW, 0.0, wide=4.5)
    s.hull([(x * k, y, z + d * k) for k, y in ((4.9, 9.7), (0.8, 5.2)) for x in (-1, 1) for d in (-0.88, 0.88)], tone(WOOD, 0.04))
    slab(s, (-1.05, 1.05), (4.6, 5.4), (z - 1.05, z + 1.05), METAL)
    for x in (-5, 5):
        for d in (-4.4, 4.4):
            timber(s, (x * 1.12, 0.05, z + d * 1.08), (x, 10, z + d), 1.0, 1.0, PEAT)
        timber(s, (x * 1.1, 1.2, z + 4.6), (x * 1.0, 9.4, z - 4.2), 0.5, 0.7, PEAT)
        for y in (12.4, 16.6):
            slab(s, (x - 0.75, x + 0.75), (y, y + 0.5), (z - 5.1, z + 5.1), METAL)
    lathe(s, (0, 0, z), [(3.8, 0.05), (2.9, 1), (1.6, 2.1), (0.5, 3.2), (0.32, 4.7)], lambda i, k: tone(shade(STRAW, 1.15), 0.05), 14)
    for x, q, r in ((-10.4, 1.5, 1.4), (-10.8, -1.6, 1.2), (10.6, 1, 1.3), (10.8, -2.2, 1.4), (-9.6, -8.6, 1.5)):
        sack(s, (x, 0.05, q), tone(LINEN, 0.08), r)
    for q in (4.6, 6.0):  # a ladder up to the hatch
        timber(s, (q, 0.05, z + 7.0), (q, 13.4, z + 5.2), 0.3, 0.35, WOOD)
    for k in range(9):
        t = (k + 0.7) / 9.6
        slab(s, (4.6, 6.0), (13.4 * t, 13.4 * t + 0.22), (z + 7.0 - 1.8 * t - 0.14, z + 7.0 - 1.8 * t + 0.14), WOOD)
    return s


# ---------------------------------------------------------------- the inn, on the shell scaled 1.43
def inn_roof():
    """The tallest roof in the village: a second, narrower house of three rooms rides on the ridge, its lamps lit. The house's cup hangs over the door."""
    s = shell_roof(PLUM, False)
    wall(s, (-4.6, 4.6), -8.2, 1.4, 9.5, 19.0, CLAY, 0.0, wide=3)
    roof(s, (-6.0, 18.2), (6.0, 18.2), (0, 28.4), -9.6, 3.4, FERN, small=0.85, sag=0.4)
    gable(s, 4.5, 18.9, 27.0, 1.1, 1, CLAY, loft=False)
    gable(s, 4.5, 18.9, 27.0, -7.9, -1, CLAY, loft=False)
    for x in (-2.2, 2.2):
        window(s, (x, 14.4, 1.6), 1.5, 3.2, lit=True)
    for q in (-1, 1):
        window(s, (q * 4.8, 14.6, -3.4), 1.5, 3, 90 * q, lit=True)
        timber(s, (q * 7.6, 9.6, 1.8), (q * 4.8, 13.4, 1.8), 0.6, 0.6, PEAT)
    chimney(s, -6.3, -5, 8, 29, 2.4)
    z = 7.0  # the board with its cup
    for k in range(4):
        slab(s, (-3 + k * 1.5 + 0.03, -1.5 + k * 1.5 - 0.03), (1.4, 7.4), (z - 0.4, z), tone(PEAT, 0.1))
    for y in (1.9, 6.4):
        slab(s, (-3.2, 3.2), (y, y + 0.45), (z - 0.3, z + 0.14), METAL)
    for q in (-1, 1):
        s.beam((q * 2.4, 7.2, z - 0.2), (q * 2.4, 11, z - 0.2), 0.18, METAL, 4)
    lathe(s, (-0.3, 2.7, z + 0.75), [(0.95, 0), (1.05, 0.2), (0.95, 0.4), (1.0, 2.6), (1.1, 2.7), (1.05, 2.95), (0.8, 2.7)], lambda i, k: METAL if i in (0, 1, 3, 4) else tone(WOOD, 0.08), 12)
    return tube(s, [(0.6, 5.1, z + 0.75), (1.6, 5.0, z + 0.75), (1.7, 3.8, z + 0.75), (0.6, 3.5, z + 0.75)], 0.17, METAL, 6)


def inn_bar():
    """The long counter against the right wall, casks behind it. Its keeper stands between, facing -X."""
    s = Shape()
    slab(s, (-0.8, 0.8), (0.05, 3.2), (-5.6, 5.6), TAR)
    one = Shape()
    staves(one, (-5.6, 5.6), (0.1, 3.0), 0.8, WOOD, 9, 0.22, 0.12)
    s.add(one, yaw=-90)
    worn(s, (-1.6, 1.1), (3.2, 3.8), (-6, 6), shade(WOOD, 1.25), 0.15)
    slab(s, (-1.25, -0.9), (0.4, 0.8), (-5.4, 5.4), METAL)
    for k in range(4):
        z = -4.6 + k * 3
        lathe(s, (-3.3, 0, z), [(0.75, 0.05), (0.7, 0.3), (0.28, 0.4), (0.28, 2.1), (0.85, 2.15), (0.85, 2.5)], lambda i, j: (PEAT, PEAT, PEAT, PEAT, WOOD)[i], 10)
    for z in (-4, -1.2, 2.6):
        lathe(s, (-0.3, 3.8, z), [(0.32, 0), (0.4, 0.8), (0.33, 0.7)], METAL, 9)
    for y in (0.3, 4.6):  # casks on their sides, on two racks
        slab(s, (4.2, 6.6), (y, y + 0.4), (-5.8, 5.8), PEAT)
        for z in (-3.9, 0, 3.9):
            tube(s, [(6.7, y + 2.1, z), (6.2, y + 2.1, z), (6.15, y + 2.1, z), (4.65, y + 2.1, z), (4.6, y + 2.1, z), (4.1, y + 2.1, z)], (1.45, 1.62, 1.72, 1.72, 1.62, 1.45), lambda i, k: FOOT if i in (1, 3) else tone(WOOD, 0.08), 12)
            slab(s, (3.75, 4.15), (y + 1.3, y + 1.6), (z - 0.15, z + 0.15), METAL)
    slab(s, (4.4, 6.6), (9, 9.4), (-5.8, 5.8), shade(WOOD, 1.2))
    for k in range(6):
        lathe(s, (5.4, 9.4, -4.9 + k * 1.95), [(0.42, 0), (0.42, 1), (0.16, 1.4), (0.16, 2.1)], tone((TEAL, PLUM, MOSS, CLAY)[k % 4], 0.08), 8)
    return s


def inn_hall():
    """The common room: a square hearth with its hood on chains, two tables, and two bunks along the back."""
    s = Shape()
    for x, z in ((-11.4, -1.6), (-6.6, -1.6)):
        worn(s, (x - 0.7, x + 0.7), (0.05, 1.7), (z - 3, z + 3), tone(STONE, 0.06), 0.2)
    for z in (-4, 0.8):
        worn(s, (-10.7, -7.3), (0.05, 1.65), (z - 0.6, z + 0.6), tone(STONE, 0.06), 0.2)
    slab(s, (-10.8, -7.2), (0.05, 1.15), (-3.5, 0.3), FOOT)
    for (h0, y0), (h1, y1), c in (((2.9, 9.2), (2.9, 9.8), METAL), ((2.8, 9.7), (1.0, 13), FOOT), ((1.0, 12.9), (0.85, 22), shade(FOOT, 1.2))):
        s.hull([(-9 + a * h, y, -1.6 + b * h) for h, y in ((h0, y0), (h1, y1)) for a in (-1, 1) for b in (-1, 1)], c)
    for a in (-1, 1):
        for b in (-1, 1):
            s.beam((-9 + a * 2.6, 9.6, -1.6 + b * 2.6), (-9 + a * 2.6, 19, -1.6 + b * 2.6), 0.16, METAL, 4)
    for x, z in ((0.6, -7.6), (-1.4, 1)):
        worn(s, (x - 2.3, x + 2.3), (2.9, 3.3), (z - 1.7, z + 1.7), tone(shade(WOOD, 1.2), 0.05), 0.12)
        for u in (-1.8, 1.8):
            timber(s, (x + u, 0.05, z - 1.2), (x + u, 2.95, z + 1.2), 0.4, 0.5, PEAT)
            timber(s, (x + u, 0.05, z + 1.2), (x + u, 2.95, z - 1.2), 0.36, 0.46, PEAT)
        for q in (-1, 1):  # settles on both sides
            slab(s, (x - 2.2, x + 2.2), (1.75, 2.1), (z + q * 2.9 - 0.6, z + q * 2.9 + 0.6), WOOD)
            for u in (-1.7, 1.7):
                slab(s, (x + u - 0.2, x + u + 0.2), (0.05, 1.8), (z + q * 2.9 - 0.45, z + q * 2.9 + 0.45), PEAT)
        lathe(s, (x + 0.6, 3.3, z), [(0.32, 0), (0.4, 0.8), (0.33, 0.7)], METAL, 9)
        lathe(s, (x - 0.7, 3.3, z - 0.4), [(0.6, 0), (0.9, 0.25), (0.8, 0.2)], LINEN, 10)
    x = -11.4  # bunks, one over the other
    for y in (0.9, 7):
        slab(s, (x - 3.8, x + 3.8), (y, y + 0.7), (-12.8, -8.8), WOOD)
        slab(s, (x - 3.6, x + 3.6), (y + 0.6, y + 1.4), (-12.6, -9), LINEN)
        slab(s, (x - 1, x + 3.65), (y + 1.1, y + 1.7), (-12.65, -8.95), (TEAL, OXBLOOD)[y > 1])
    for q in (-1, 1):
        timber(s, (x + q * 4, 0, -8.9), (x + q * 4, 12.6, -8.9), 0.7, 0.7, PEAT)
    for y in (2.4, 3.6, 4.8, 6):
        slab(s, (x + 4.4, x + 6), (y, y + 0.3), (-9.3, -8.9), WOOD)
    timber(s, (x + 6.1, 0.1, -8.9), (x + 6.1, 9.4, -9.2), 0.4, 0.5, WOOD)
    return s


# ---------------------------------------------------------------- the guard house: a room below, a watch loft over it
def guard_top():
    """A hipped skirt of shingles, and a boarded watch loft on stout posts with slits on every side and one banner."""
    s, y, top = Shape(), -0.7, 6.4
    low, high = [(-13.4, 7.4), (13.4, 7.4), (13.4, -11.3), (-13.4, -11.3)], [(-5.6, 2.6), (5.6, 2.6), (5.6, -7.0), (-5.6, -7.0)]
    for k in range(4):
        (p, q), (u, v), (m, n), (i, j) = low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]
        patch = quad((p, y, q), (u, y, v), (m, top, n), (i, top, j))
        sheet(s, [[patch(e, f) for f in (0, 0.5, 1)] for e in (0, 0.5, 1)], 0.45, TAR, TAR)
        lap(s, patch, 1.75, 2.3, moss(FERN), 0.34, 0.35, 1)
        timber(s, (p, y + 0.2, q), (i, top + 0.3, j), 0.6, 0.7, PEAT)
    wall(s, (-5.4, 5.4), -6.8, 2.4, 6.0, 12.6, SAGE, 0.0, wide=5.5)
    for a in (0, 90, 180, 270):
        def slits(o):
            for x in (-2.6, 0, 2.6):
                slab(o, (x - 0.45, x + 0.45), (8.4, 11.4), (4.7 if a % 180 == 0 else 5.5, 5.15 if a % 180 == 0 else 5.95), FOOT)
        turned(s, slits, (0, 0, -2.2), a)
    timber(s, (-6.2, 12.8, 2.9), (6.2, 12.8, 2.9), 0.9, 0.9, PEAT)
    timber(s, (-6.2, 12.8, -7.3), (6.2, 12.8, -7.3), 0.9, 0.9, PEAT)
    roof(s, (-7.4, 12.2), (7.4, 12.2), (0, 23.4), -8.9, 4.8, PLUM, small=0.9, sag=0.4)
    gable(s, 5.4, 12.8, 21.6, 2.0, 1, SAGE, loft=False)
    gable(s, 5.4, 12.8, 21.6, -6.5, -1, SAGE, loft=False)
    for q in (-1, 1):
        timber(s, (q * 9.4, -3.2, FZ + 0.9), (q * 10.6, -0.4, 6.8), 0.7, 0.7, PEAT)
    timber(s, (-2.6, 4.6, 7.3), (2.6, 4.6, 7.3), 0.4, 0.4, PEAT)
    timber(s, (0, 4.8, 3.0), (0, 4.6, 7.4), 0.5, 0.5, PEAT)
    plate(s, [(-1.9, 4.5), (1.9, 4.5), (1.7, -2.4), (-1.75, -3.0), (0.3, -2.7)], (7.2, 7.36), OXBLOOD)  # their colours
    plate(s, [(-0.22, -1.6), (0.22, -1.6), (0.22, 2.4), (-0.22, 2.4)], (7.3, 7.48), LINEN)
    return plate(s, [(-0.8, 2.2), (0.8, 2.2), (0, 3.8)], (7.3, 7.48), LINEN)


def guard_room():
    """Two bunks, a rack of spears, and a chest."""
    s = Shape()
    for q in (-1, 1):
        x = sorted((q * 6.4, q * 10.6))
        slab(s, x, (0.9, 1.7), (-8.6, -1.4), WOOD)
        slab(s, (x[0] + 0.15, x[1] - 0.15), (1.6, 2.4), (-8.4, -1.6), LINEN)
        worn(s, (x[0] + 0.08, x[1] - 0.08), (2.1, 2.75), (-5.6, -1.5), (TEAL, PLUM)[q > 0], 0.2)
        for z in (-8.2, -1.8):
            for a in x:
                timber(s, (a, 0.05, z), (a, 3.2, z), 0.5, 0.5, PEAT)
    slab(s, (-4.2, 4.2), (5, 5.5), (-8.7, -7.9), WOOD)
    slab(s, (-4.2, 4.2), (0.05, 0.6), (-8.7, -7.3), WOOD)
    for k in range(5):
        x = -3.6 + k * 1.8
        s.beam((x, 0.6, -7.8), (x, 9.6, -8.3), 0.26, WOOD, 6)
        s.hull([(x + a, y, -8.3 + b) for a, b, y in ((-0.4, 0, 10), (0.4, 0, 10), (0, 0.16, 10), (0, -0.16, 10), (0, 0, 12), (0, 0, 9.3))], STEEL)
    return s


# ---------------------------------------------------------------- the shrine: 34 by 42, a nave of water between great posts
NAVE = 13.0


def shrine_base():
    """Its floor of stone flags on a timber raft, the bowl, and four benches. y = 0 is the floor."""
    s = Shape()
    slab(s, (-15.4, 15.4), (-1.7, -0.42), (-20, 20), FOOT)
    for k in range(11):
        z, x = -20.2 + k * 3.67, -15.8
        cuts = [x, *(x + 31.6 * (np.arange(1, 5) + rng.uniform(-0.2, 0.2, 4) + 0.25 * (k % 2)) / 5), -x]
        for a, b in zip(cuts, cuts[1:]):
            worn(s, (a + 0.05, b - 0.05), (-0.6, 0), (z + 0.06, z + 3.61), tone(STONE, 0.1), 0.14)
    for x in (-14, 14):
        for z in (-18, -9, 0, 9, 18):
            pile(s, x, z, -21, 1.2, 1.9)
    for z in (-17.6, 17.6):
        pile(s, 0, z, -21, 1.0, 1.9)
    lathe(s, (0, 0, -9.4), [(2.6, 0.05), (2.5, 0.6), (1.4, 0.8), (1.2, 2.2), (2.4, 3.0), (2.9, 3.6), (2.4, 3.6), (2.1, 3.3)], lambda i, k: tone(shade(STONE, 1.15), 0.05) if i < 6 else WATER, 18)
    for q in (-1, 1):
        for z in (-3.4, 3.4):
            worn(s, sorted((q * 5.6, q * 10.6)), (2, 2.6), (z - 1, z + 1), shade(WOOD, 1.2), 0.14)
            for x in (6.4, 9.8):
                slab(s, (q * x - 0.3, q * x + 0.3), (0.05, 2.05), (z - 0.7, z + 0.7), PEAT)
        for k, (z, h) in enumerate(((-13.6, 3.2), (-12.2, 2.2), (-11, 2.7))):
            lathe(s, (q * (6 + k * 0.9), 0.05, z), [(0.55, 0), (0.5, h), (0.2, h + 0.05), (0.05, h + 0.5)], lambda i, j: (LINEN, LINEN, GLASS)[i], 9)
    return s


def shrine_side():
    """Four great posts with water standing between them. Alike on both faces, so it serves both sides. z = 0 is its middle."""
    s = Shape()
    zs = (-14.6, -5, 4.6, 14.2)
    slab(s, (-0.6, 0.6), (0.02, 2.4), (-14.4, 14), shade(STONE, 0.6))
    for f in (-1, 1):
        for r in range(2):
            cuts = np.linspace(-14.4, 14, 8 + r)
            for a, b in zip(cuts, cuts[1:]):
                worn(s, sorted((f * 0.5, f * rng.uniform(0.85, 1.0))), (0.03 + r * 1.2, 1.18 + r * 1.2), (a + 0.04, b - 0.04), tone(STONE, 0.12), 0.08)
    slab(s, (-1.25, 1.25), (2.4, 2.9), (-14.5, 14.1), PEAT)
    for a, b in zip(zs, zs[1:]):
        rows = (2.7, 7.4, 7.75, 12.6, 12.85, 16.7, 17.1)
        grid = [[(0.25 + 0.1 * math.sin(z * 0.8 + y * 0.5), y, z) for y in rows] for z in np.linspace(b - 0.3, a + 0.3, 5)]
        sheet(s, grid, 0.5, lambda i, j: (shade(WATER, 0.85), SHEEN, WATER, SHEEN, shade(WATER, 1.08), shade(SHEEN, 1.3))[j], shade(WATER, 0.95))
    for z in zs:
        timber(s, (0, -2.4, z), (0, 20.2, z), 2.2, 2.0, tone(PEAT, 0.05), 0.85)
        for y in (4.6, 14.2):
            slab(s, (-1.22, 1.22), (y, y + 0.7), (z - 1.12, z + 1.12), METAL)
        for q in (-1, 1):
            timber(s, (0, 13.6, z + q * 0.9), (0, 17.6, z + q * 3.0), 0.7, 0.7, PEAT) if -14 < z + q < 14 else None
    return slab(s, (-0.85, 0.85), (17.4, 18.5), (-15, 14.6), WOOD)


def shrine_roof():
    """Two steep roofs, one riding on the other, coats of reed below and shingle above, and a plain spire of iron. y = 0 is the wall top, 18
    over the floor."""
    s = Shape()
    roof(s, (-15.6, -0.6), (15.6, -0.6), (0, 21.0), -18.8, 18.4, TEAL, reed=True, sag=1.2, small=1.3)
    wall(s, (-4.6, 4.6), -7.6, 5.2, 13.0, 22.6, PLUM, 0.0, wide=5.5)
    for q in (-1, 1):
        for z in (-5, -1.2, 2.6):
            window(s, (q * 4.8, 18.4, z), 1.2, 3.2, 90 * q)
    window(s, (0, 18.2, 5.4), 1.8, 3.6, lit=True)
    roof(s, (-6.4, 21.6), (6.4, 21.6), (0, 33.6), -9.4, 7.4, PLUM, sag=0.5, small=0.95)
    gable(s, 4.6, 22.4, 32, 4.9, 1, PLUM, loft=False)
    gable(s, 4.6, 22.4, 32, -7.3, -1, PLUM, loft=False)
    timber(s, (0, 32.6, -1), (0, 41, -1), 0.6, 0.6, METAL, 0.25)
    timber(s, (-1.5, 36.4, -1), (1.5, 36.4, -1), 0.3, 0.35, METAL)
    # The front stands high enough to walk under; the back closes the nave.
    gable(s, 13.4, 1.4, 18.6, 13.6, 1, SAGE)
    gable(s, 13.4, -1.2, 18.6, -14.9, -1, SAGE)
    timber(s, (-13.6, 1.0, 13.7), (13.6, 1.0, 13.7), 1.4, 1.6, WOOD)
    for z in (-6, 4.4):
        timber(s, (-12.4, 1.2, z), (12.4, 1.2, z), 1.0, 1.4, PEAT)
        for q in (-1, 1):
            timber(s, (q * 11.4, 1.6, z), (q * 2.6, 13.2, z), 0.7, 0.7, PEAT)
    return s


def shrine_light():
    """A thin line of marsh light drawn round the sheet of water behind the bowl, and lamps under the floor that shine up at its edges."""
    s = Shape()
    for x in (-3.9, 3.9):
        slab(s, (x - 0.09, x + 0.09), (2.2, 14.6), (-14.0, -13.82), LIGHT)
    for y in (2.1, 14.5):
        slab(s, (-3.98, 3.98), (y, y + 0.18), (-13.98, -13.84), LIGHT)
    for q in (-1, 1):
        for z in (-7, 0, 7):
            slab(s, sorted((q * 11.5, q * 11.75)), (-0.2, 0.05), (z - 2.4, z + 2.4), WARM)
        slab(s, sorted((q * 12.9, q * 13.3)), (-2.5, -2), (-17, 17), WARM)
    return slab(s, (-12, 12), (-2.5, -2), (18.4, 18.8), WARM)


# ---------------------------------------------------------------- where things stand
def scatter(found, places):
    """Mud banked against the corner posts with a stone on it, and a few rushes along the sides, laid on the land itself, as one mesh in the
    world's own axes about the middle of those lots. The street before each door is planked by city_reedwick_streets."""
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
        c, g = land(r, x, z), (MOSS, shade(MOSS, 1.25), FERN, shade(REED, 0.85))[rng.integers(4)]
        for k in range(n):
            blade(c + (rng.uniform(-0.5, 0.5), 0, rng.uniform(-0.5, 0.5)), rng.uniform(0, 6.28), tall * rng.uniform(0.7, 1.15), tall * rng.uniform(0.2, 0.5), tone(g, 0.06))

    for r in found:
        k, half = r["k"], r["wide"] / 2
        side = (DX if r["kind"] != "faith" else 15.8) * k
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


def goods_of(name):
    return dict(Weapons="SWORD", Armour="SHIELD", Potions="FLASK", Food="LOAF", Maps="SCROLL", Trinkets="TRINKET")[name]


def shell(put, r, wall_, roof_, closed):
    """Deck, steps, light and walls. closed puts a home's front in, and hangs its doors open."""
    k = r["k"]
    for mesh in ("RH_DECK", "RH_UNDER_GLOW", "RH_BACK", "RH_LINTEL", roof_):
        put(mesh, 0, (H + 0.05) * k if mesh == roof_ else 0, scale=k)
    flight(put, r)
    for q in (-1, 1):
        put(f"RH_SIDE_{'L' if q < 0 else 'R'}{wall_}", q * W * k, scale=k)
        if closed:
            put("RH_FRONT", q * 7.75 * k, 0, FZ * k, scale=k)
    put("RH_WATER", 0, 0.7 * k, BZ * k, scale=k)


def under(put, r):
    """Something kept dry under each side of a floor, where the land is level enough and leaves the room."""
    k = r["k"]
    for q, pair in ((-1, ("RH_UNDER_REEDS", "RH_UNDER_BOAT")), (1, ("RH_UNDER_BOAT", "RH_UNDER_REEDS"))):
        mesh = pair[int(abs(r["at"][0] + r["at"][1])) % 2]
        for z in (0, -3.6, 3.6):
            x = q * (DX * k - (1.6 if mesh == "RH_UNDER_REEDS" else 2.4))
            h = [ground(*spot(r, x + a, z * k + b)) for a in (-2, 0, 2) for b in (-3.6, 0, 3.6)]
            if max(h) - min(h) < 1.0 and max(h) + 2.0 < r["floor"] - 1.0 * k:
                put(mesh, x, (max(h) + min(h)) / 2 - 0.2 - r["floor"], z * k, 0 if q > 0 else 180)
                r["kept"] = r.get("kept", 0) + 1
                break


def shop(kit, put, r, n):
    k, goods = r["k"], f"RH_GOOD_{goods_of(r['name'])}"
    shell(put, r, "AB"[n % 2], ("RH_ROOF_FERN", "RH_ROOF_REED", "RH_ROOF_PLUM")[n % 3], False)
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
    shell(put, r, "AB"[n % 2], ("RH_ROOF_REED", "RH_ROOF_PLUM", "RH_ROOF_MOSS")[n % 3], False)
    put("RH_SIGN", 0, 17.45 * k, 6.45 * k, scale=k)
    put(f"RH_{r['name'].upper()}", scale=k / 1.33)
    if r["name"] in ("Smith", "Potter"):
        put("RH_FIRE_GLOW", -7.5 * k / 1.33, (1.5 if r["name"] == "Smith" else 0.3) * k / 1.33, (-1.5 if r["name"] == "Smith" else 0.1) * k / 1.33, scale=0.95)


def store(kit, put, r, n):
    k = r["k"]
    shell(put, r, "BA"[n % 2], ("RH_ROOF_MOSS", "RH_ROOF_REED", "RH_ROOF_FERN")[n % 3], False)
    if r["name"] == "Stables":
        put("RH_STALLS", scale=k / 1.18)
    elif r["name"] == "Granary":
        put("RH_SILO", scale=k / 1.18)
    else:
        put("RH_CRATES", -8 * k, 0, -5 * k, 6)
        put("RH_CRATES", 8 * k, 0, -5.6 * k, 184)
        put("RH_PUNT", 0, 7.55 * k, -5.0 * k, 96)


def inn(put, r):
    shell(put, r, "A", "RH_INN_ROOF", True)
    put("RH_INN_HALL")
    put("RH_INN_BAR", 9, 0, -3.6)
    put("RH_FIRE_GLOW", -9, 1.1, -1.6, scale=1.3)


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


HOMES = [("TALL", "A"), ("MERE", "A"), ("SALT", "A"), ("PILE", "A"), ("HALL", "FERN"), ("SALT", "B"), ("TALL", "B"), ("PILE", "B"), ("MERE", "B"), ("HALL", "REED")]


def choose(r, used):
    """The kind of home least like its neighbours, then the one built least. A pile house wants level ground for its stair."""
    def cost(pick):
        near = sum((3 if a == pick[0] else 0) * 60 / max(30, math.dist(r["at"], q["at"])) for q, (a, _) in used if math.dist(r["at"], q["at"]) < 110)
        return near + 1.2 * sum(a == pick[0] for _, (a, _) in used) + sum(p == pick for _, p in used) + (50 if pick[0] == "PILE" and (r["steps"] > 4 or r["drop"] > 3.5) else 0) + 0.01 * HOMES.index(pick)
    return min(HOMES, key=cost)


def home(put, r, pick, n):
    form, color = pick
    k = r["k"] = min(r["k"], 1.0)
    if form == "HALL":  # these stand open, their leaves folded inwards
        shell(put, r, "AB"[n % 2], f"RH_ROOF_{color}", True)
        for q in (-1, 1):
            put("RH_DOOR", q * 4.5 * k, 0, (FZ - 0.7) * k, 90 - q * 10, scale=k)
        put("RH_HOME_ROOM", scale=k)
        put("RH_PORCH_NETS" if n % 4 < 2 else "RH_PORCH_TRAPS", scale=k)
    elif form == "PILE":
        feet = [ground(*spot(r, x * k, z * k)) for x in (-7, 0, 7) for z in (-9, -4, 1)]
        r["floor"] = 0.4 * max(feet) + 0.6 * float(np.median(feet)) + 0.1  # its legs do the lifting; this is the ground between them
        put("RH_PILE_LEGS", scale=k)
        put(f"RH_PILE_{color}", scale=k)
        put("RH_UNDER_GLOW", 0, (UP + 0.2) * k, -4 * k, scale=k * 0.62)
    else:
        put("RH_DECK", scale=k)
        put("RH_UNDER_GLOW", scale=k)
        put(f"RH_{form}_{color}", scale=k)
        flight(put, r)
        if form != "SALT":
            put("RH_PORCH_NETS", scale=k)
        if form != "MERE":
            put("RH_PORCH_TRAPS", scale=k)
        if form == "MERE":
            put("RH_MERE_WATER", MERE_X * k, 0.55 * k, -2.2 * k, scale=k)
            put("RH_MERE_GLOW", MERE_X * k, 0.55 * k, -1.98 * k, scale=k)


def meshes(kit):
    kit.mesh("RH_DECK", deck())
    kit.mesh("RH_STEPS", steps(4))
    kit.mesh("RH_STEPS_LONG", steps(8))
    kit.mesh("RH_PORCH_NETS", porch_nets())
    kit.mesh("RH_PORCH_TRAPS", porch_traps(), smooth=40)
    kit.mesh("RH_UNDER_REEDS", under_reeds(), smooth=40)
    kit.mesh("RH_UNDER_BOAT", under_boat(), smooth=30)
    kit.mesh("RH_UNDER_GLOW", under_light(), solid=False, anim="Pulse", effect="Lamp", emit=(0, -2, 6))
    for name, color in (("A", STRAW), ("B", MIST)):
        kit.mesh(f"RH_SIDE_L{name}", side(-1, color))
        kit.mesh(f"RH_SIDE_R{name}", side(1, color))
    kit.mesh("RH_BACK", back())
    kit.mesh("RH_WATER", water(), effect="Water", clear=0.25)
    kit.mesh("RH_LINTEL", lintel())
    kit.mesh("RH_FRONT", front())
    kit.mesh("RH_DOOR", door())
    for name, color, reed in (("FERN", FERN, False), ("PLUM", PLUM, False), ("MOSS", TEAL, False), ("REED", REED, True)):
        kit.mesh(f"RH_ROOF_{name}", shell_roof(color, reed), solid=False)
    for name, make, first, second in (("TALL", tall, (SAGE, CLAY, PLUM), (CLAY, MIST, TEAL)), ("SALT", salt, (STRAW, SAGE, REED), (MIST, CLAY, shade(REED, 0.85))),
                                      ("PILE", pile_house, (CLAY, SAGE, FERN), (SAGE, STRAW, PLUM)), ("MERE", mere, (MIST, SAGE, PLUM), (CLAY, STRAW, FERN))):
        kit.mesh(f"RH_{name}_A", make(*first))
        kit.mesh(f"RH_{name}_B", make(*second))
    kit.mesh("RH_PILE_LEGS", pile_legs())
    kit.mesh("RH_MERE_WATER", water(3.1, 17.0), effect="Water", clear=0.3)
    kit.mesh("RH_MERE_GLOW", mere_light(), solid=False)
    kit.mesh("RH_HOME_ROOM", home_room())

    kit.mesh("RH_COUNTER", counter())
    kit.mesh("RH_SHELF", shelf())
    kit.mesh("RH_PEDESTAL", pedestal(), smooth=50)
    kit.mesh("RH_SIGN", sign_board(), solid=False)
    for name, make in dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, LOAF=good_loaf, SCROLL=good_scroll, TRINKET=good_trinket).items():
        kit.mesh(f"RH_GOOD_{name}", make(), solid=False, smooth=50)
    for make in (smith, carpenter, mason, tanner, potter):
        kit.mesh(f"RH_{make.__name__.upper()}", make())
    kit.mesh("RH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("RH_CRATES", crates(), smooth=50)
    kit.mesh("RH_PUNT", punt(), anim="Float", solid=False)
    kit.mesh("RH_STALLS", stalls())
    kit.mesh("RH_SILO", silo(), smooth=50)
    kit.mesh("RH_INN_ROOF", inn_roof(), solid=False)
    kit.mesh("RH_INN_BAR", inn_bar(), smooth=50)
    kit.mesh("RH_INN_HALL", inn_hall())
    kit.mesh("RH_GUARD_TOP", guard_top(), solid=False)
    kit.mesh("RH_GUARD_ROOM", guard_room())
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
    kit.show("RH_PEDESTAL", "TOP", (0, 3.12, 0), (3, 4.6, 3))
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
            home(put, r, r["pick"], n)
        elif kind in ("shop", "craft", "store"):
            dict(shop=shop, craft=craft, store=store)[kind](kit, put, r, n)
        else:
            dict(inn=inn, faith=shrine, guard=guard)[kind](put, r)
        if r.get("pick", ("",))[0] != "PILE" and kind != "faith":
            under(put, r)
        print("LOT", kind, r["name"], r.get("pick", ""), "floor", round(r["floor"], 2), "drop", round(r["drop"], 1), "steps", r["steps"], "scale", round(r["k"], 3), "under", r.get("kept", 0), flush=True)
    order = sorted(found, key=lambda r: r["at"][1])  # neighbours share a mesh, so each stays small
    for n in range(GROUNDS):
        shape, mid = scatter(order[n * len(order) // GROUNDS: (n + 1) * len(order) // GROUNDS], dict(bank=1, tuft=1))
        kit.mesh(f"RH_GROUND_{n + 1}", shape, solid=False)
        kit.place(f"RH_GROUND_{n + 1}", mid[0], mid[1], y=0)
    kit.free(*kit.meshes)  # floors are worked out from the ground under each lot, with legs that go below it
    views(kit, found)
    kit.finish()


def views(kit, found):
    seen = set()
    for r in found:
        name = r["name"].lower().replace(" ", "_")
        if r["kind"] == "shop" and r["name"] in ("Weapons", "Armour", "Potions", "Trinkets"):
            look(kit, f"shop_{name}", r, (4, 4, 30), (0, 13, 0))
        elif r["kind"] in ("craft", "store") and name not in seen:
            look(kit, f"{r['kind']}_{name}", r, (-4, 5, 38), (0, 15, 0))
        elif r["kind"] == "home" and r["pick"][0] not in seen:
            seen.add(r["pick"][0])
            look(kit, f"home_{r['pick'][0].lower()}", r, (dict(MERE=16, SALT=10, HALL=6).get(r["pick"][0], -15), 4, dict(SALT=26, HALL=26).get(r["pick"][0], 33)), (0, 15, 0))
            if r["pick"][0] == "MERE":
                look(kit, "mere_near", r, (9, 5, 17), (7, 9, -2))
            if r["pick"][0] == "HALL":
                look(kit, "in_home", r, (-2.5, 7, 0.5), (3.5, 4.5, -8))
        seen.add(name)
    a, b, c = (next(r for r in found if r["kind"] == k) for k in ("inn", "faith", "guard"))
    look(kit, "inn_front", a, (-14, 5, 50), (0, 22, 0))
    look(kit, "inn_room", a, (3, 7, 6), (-3, 5, -10))
    look(kit, "shrine_front", b, (-8, 6, 52), (0, 25, 0))
    look(kit, "shrine_side", b, (-52, 34, 30), (0, 24, -4))
    look(kit, "shrine_room", b, (5, 7, 13), (-1, 8, -14))
    look(kit, "guard_front", c, (12, 5, 36), (0, 17, 0))
    smith_, store_ = (next(r for r in found if r["name"] == k) for k in ("Smith", "Storehouse"))
    look(kit, "in_smith", smith_, (2, 7, 8), (1, 5, -8))
    look(kit, "in_store", store_, (-3, 5, 17), (0, 8, -5))
    look(kit, "over_counter", next(r for r in found if r["name"] == "Potions"), (3, 6, 9), (-2, 5, -8))
    look(kit, "side_back", next(r for r in found if r["name"] == "Food"), (40, 8, -26), (0, 12, 0))
    kit.view("court", (-2805, 312, -935), (-2760, 316, -935))
    mid = np.mean([r["at"] for r in found], 0)
    kit.view("air_east", (-2900, 372, -880), (-2790, 300, -960))
    kit.view("air_all", (mid[0] + 190, 480, mid[1] + 250), (mid[0], 296, mid[1]))


if __name__ == "__main__":
    main()
