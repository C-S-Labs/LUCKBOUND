"""Reedwick, Hollowfen: thatched houses on stilts round a raised boardwalk, with pools and reeds beneath.

The Fen Lantern is the skyline: a woven lantern hung from three bog-oak trunks. The shop is the Fen Apothecary, a round house
with a still on its roof. Every porch meets the ring walk at DECK height. Build and Town come from town_cinder_quay.py.

Whatever moves, burns or glows is its own mesh. A Host collects its own such parts while it is drawn (part) and hangs shared
ones on itself (hang): gourd lanterns, doors, smoke pots, herb bundles. add() turns all of that into meshes and fits.
landmark_heron_pool.py borrows these pieces too.
A door's origin is its hinge at the sill, so it opens by turning about its own Y.
"""
import json, math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import turn  # noqa: E402
from town_cinder_quay import Build, Town  # noqa: E402

THATCH, THATCH_DARK, THATCH_OLD, MOSS, REED, REED_DARK = 0xC4A35E, 0xAC8D4F, 0x7E6A3E, 0x7F9C4E, 0xB59A66, 0x8A7147
OAK, OAK_DARK, PLANK, PLANK_PALE, DOOR, CLOTH = 0x5B463A, 0x41332B, 0x82674B, 0x9B7F5D, 0x2F8A78, 0xAE3577
GLOW, GLOW_GREEN, WATER, MUD, ROPE, COPPER = 0xE9BE5C, 0xA2BE66, 0x3F7F80, 0x54503C, 0xBBA36F, 0xB0703F
DARK, IRON, STONE, STONE_DARK, CLAY, LEAF, LEAF_DARK, RUST, INNER = 0x251F1B, 0x4A4744, 0x6B7568, 0x525C54, 0xA5694A, 0x5F8C4C, 0x4A7344, 0xB4563F, 0x5E4F33
STRAW, OLD, MOSSY = (THATCH, 0xB7975A, THATCH_DARK), (THATCH_DARK, 0x9E814A, 0x90764A), (0x8E9450, 0x818B4A, 0x9A985A)
DECK, PORCH = 7.0, 16.0          # studs: height of the walk, and how far a house's porch edge is in front of its origin
RING, HALF, STEP = 62.0, 4.5, 16.6  # the ring walk: radius, half width, degrees a segment covers


class Piece(Build):
    def beam(self, a, b, thick, color, sides=4):
        """Slender poles do with four sides, stouter ones with five or six: at this size nobody can count them."""
        return super().beam(a, b, thick, color, min(sides, 4 if thick < 0.8 else 5 if thick < 1.4 else 6 if thick < 2.4 else 14))


class Host(Piece):
    """A model and the moving parts that go with it, all drawn in the model's own axes."""

    def __init__(self):
        super().__init__()
        self.parts, self.fits = {}, []

    def part(self, name, **moving):
        """The shape of one part, drawing in the frame this one is in now. moving is what Set.mesh takes."""
        shape, how = self.parts.setdefault(name, (Piece(), {}))
        how.update(moving)
        shape.frame = self.frame
        return shape

    def spot(self, *p):
        o, yaw = self.frame
        return o + turn(p, yaw)

    def hang(self, mesh, at, yaw=0, scale=1.0):
        self.fits.append((mesh, self.spot(*at), self.frame[1] + yaw, scale))


class Fen(Town):
    def mesh(self, name, shape, solid=True, **moving):
        self.kit.mesh(name, shape, solid, **moving)
        v = np.array(shape.verts)
        low = v[(v[:, 1] < 9) & (v[:, 1] > -0.8)]
        low = low if len(low) else v
        self.kit.meshes[name]["box"] = (*low.min(0)[[0, 2]], *low.max(0)[[0, 2]])

    def add(self, name, host, solid=True, **moving):
        add(self.kit, name, host, solid, self.mesh, **moving)


def add(kit, name, host, solid=True, mesh=None, **moving):
    """Makes the meshes of a Host and its parts in a Set. Shared pieces it hangs must be there already, under that set's own letters."""
    mesh = mesh or kit.mesh
    mesh(name, host, solid, **moving)
    for part, (shape, how) in host.parts.items():
        mesh(f"{name}_{part}", shape, False, **how)
        kit.fit(name, f"{name}_{part}")
    for shared, *where in host.fits:
        kit.fit(name, name[:2] + shared[2:], *where)


# ---------------------------------------------------------------- pieces
def loft(s, rings, color, closed=False):
    """Skin through rings of equal length, capped, or joined end to end. color is one value or color(gap, side)."""
    n, m = len(rings[0]), len(rings)
    pick = color if callable(color) else lambda i, k: color
    faces, shades = [], []
    for i in range(m if closed else m - 1):
        for k in range(n):
            a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + k, (i + 1) % m * n + (k + 1) % n
            faces += [(a, c, d), (a, d, b)] if k % 2 else [(a, c, b), (c, d, b)]
            shades += [pick(i, k)] * 2
    if not closed:
        faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
        shades += [pick(0, 0), pick(m - 2, 0)]
    return s.solid([p for r in rings for p in r], faces, shades)


def bough(s, path, radii, colors, sides=8, seed=0, ridge=0.1):
    """Trunk, branch, pipe or rope through points; ridge roughens it into bark."""
    r, path = np.random.default_rng(seed), [np.array(p, float) for p in path]
    first = path[1] - path[0]
    u = np.cross(first, (0, 0, 1) if abs(first[2]) < 0.9 * np.linalg.norm(first) else (1, 0, 0))
    rough = 1 + ridge * (np.arange(sides) % 2 * 2 - 1) + r.uniform(-ridge, ridge, sides) * 0.6
    rings = []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        u = u - t * np.dot(u, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        k = rough * (1 + r.uniform(-ridge, ridge, sides) * 0.5)
        rings.append([p + (u * math.cos(a) + v * math.sin(a)) * radii[i] * k[j] for j, a in enumerate(np.arange(sides) * 2 * math.pi / sides)])
    return loft(s, rings, colors if isinstance(colors, int) or callable(colors) else lambda i, k: colors[(k + (i * 3 + k * 5) % 7 // 5) % len(colors)])


def skirt(s, foot, head, out, colors, rag=0.9, thick=0.9, seed=0, closed=True, moss=-0.75):
    """One lapped course of reed: bundles of uneven length with their cut ends showing. foot, head and out (outward) run along it.
    Moss has crept over it in patches: moss is how far, -1 for none to 1 for all."""
    r, n = np.random.default_rng(seed), len(foot)
    foot, head, out = (np.array(v, float) for v in (foot, head, out))
    fall = foot - head
    fall /= np.linalg.norm(fall, axis=1, keepdims=True)
    ripple = (np.where(np.arange(n) % 2, 0.2, -0.17) + r.uniform(-0.09, 0.09, n))[:, None]
    low = foot + fall * (rag * (r.uniform(0.05, 0.8, n) + 0.3 * np.sin(np.arange(n) * 0.8 + seed)))[:, None]
    rows = [low - fall * 0.3 - out * thick, low + out * ripple, head + out * ripple * 0.5]
    faces, shades = [], []
    last = n if closed else n - 1
    creep = np.sin(np.arange(n) * 6.283 / n * 3 + seed * 1.7) * 0.6 + np.sin(np.arange(n) * 6.283 / n * 5 + seed * 2.9) * 0.4
    for b in range(3):
        for j in range(last):
            i, c = (j + 1) % n, (b + 1) % 3
            p, q, u, v = b * n + j, b * n + i, c * n + i, c * n + j
            faces += [(p, q, v), (q, u, v)] if j % 2 else [(p, q, u), (p, u, v)]
            tone = (THATCH_OLD, (MOSSY if creep[j] < moss else colors)[r.integers(3)], INNER)[b]
            shades += [tone, tone]
    if not closed:
        faces += [[b * n for b in range(3)], [b * n + n - 1 for b in range(3)]]
        shades += [THATCH_OLD] * 2
    return s.solid([v for row in rows for v in row.tolist()], faces, shades)


def thatch(s, r, h, y, layers=5, sides=30, colors=(STRAW, OLD), lean=(0, 0), curve=1.35, at=(0, 0), tip=0.05, rag=0.9, square=False, rods=True, seed=0, rafters=True, thick=0.9, moss=(-0.75,)):
    """Lapped roof, round or four-sided, sagging inward, its point leaning by lean. r is one radius or (x, z).
    Returns the point on its surface at (how far up, bearing in degrees)."""
    rx, rz = (r, r) if np.isscalar(r) else r

    def way(a):
        c, q = math.cos(a), math.sin(a)
        if not square:
            return np.array((c, q)), np.array((c, q))
        k = 1 / max(abs(c), abs(q))
        k = min(k, 1.34)  # corners rounded off
        return np.array((c * k, q * k)), np.array((c, q) if abs(abs(c) - abs(q)) < 0.2 else (np.sign(c), 0) if abs(c) > abs(q) else (0, np.sign(q)))

    def wide(t):
        return tip + (1 - tip) * max(0, 1 - t) ** curve

    def on(t, a, off=0.0):
        u, _ = way(a)
        k = wide(t)
        return np.array((at[0] + lean[0] * t * t + u[0] * (k * rx + off), y + h * t, at[1] + lean[1] * t * t + u[1] * (k * rz + off)))
    loft(s, [[on(t, 2 * math.pi * j / 12 + 0.26, -min(1.0, wide(t) * rx * 0.5)) + (0, 0.3, 0) for j in range(12)] for t in (0, 0.3, 0.65, 1)], INNER)  # closes it from below
    for k in range(layers):
        t0, t1 = k / layers, min(1, (k + 1.2) / layers)
        n = max(12, round(sides * 0.8 * (0.45 + 0.55 * wide(t0)) / 2) * 2)
        a = [2 * math.pi * (j + 0.5 * (k % 2)) / n for j in range(n)]
        side, up = (wide(t0) - wide(t1)) * rx, h * (t1 - t0)
        out = [np.array((way(b)[1][0] * up, side, way(b)[1][1] * up)) / math.hypot(up, side) for b in a]
        lift = 0.0 if k == 0 else 0.55
        skirt(s, [on(t0, b) + o * lift for b, o in zip(a, out)], [on(t1, b) + o * 0.1 for b, o in zip(a, out)], out, colors[k % len(colors)], rag * (1 if k else 1.25), thick, seed * 7 + k, True, moss[k % len(moss)])
    if rafters:
        for j in range(sides // 4):
            a = 2 * math.pi * (j + 0.3) / (sides // 4)
            s.beam(on(0, a, -rx * 0.42) + (0, 0.3, 0), on(0, a, -0.7) - (0, 0.35, 0), 0.55, OAK if j % 2 else OAK_DARK)
    if rods:  # twine holds the cap down
        for u in (1 - 1.02 / layers, 1 - 0.35 / layers):
            p = [on(u, b, 0.75) + (0, 0.3, 0) for b in np.arange(8) * math.pi / 4]
            for a, b in zip(p, p[1:] + p[:1]):
                s.beam(a, b, 0.5, ROPE)
    return lambda t, a: on(t, math.radians(a))


def slope(s, ridge, eave, along, courses, n, colors, rag=0.9, seed=0, thick=1.0, moss=(-0.75,)):
    """Lapped courses down one flat pitch. ridge and eave are (height, z); along is the pair of X ends."""
    ridge, eave = np.array(ridge, float), np.array(eave, float)
    d = eave - ridge
    o = np.array((0, abs(d[1]), -d[0] * np.sign(d[1]))) / np.hypot(*d)
    for k in range(courses):  # from the eave up
        b, a = 1 - k / courses, max(0, 1 - (k + 1.2) / courses)
        x = np.linspace(along[0], along[1], n) + (0.4 if k % 2 else 0)
        lift = o * (0.55 if k else 0.0)
        skirt(s, [(q, *(ridge + d * b)) + lift for q in x], [(q, *(ridge + d * a)) + o * 0.1 for q in x], [o] * n, colors[k % len(colors)], rag, thick, seed + k, False, moss[k % len(moss)])


def reedwall(s, w, h, tone=(REED, 0xA98E5C, 0xBFA470), y=0, deep=0.4, top=None, seed=0, pitch=1.5):
    """Wall of upright bound reeds on the wall plane z = 0, centred. top(x) gives its height where that varies."""
    r, n = np.random.default_rng(seed), max(4, round(w / pitch) * 2)
    x = np.linspace(-w / 2, w / 2, n + 1)
    front = [deep if k % 2 else deep * 0.35 for k in range(n + 1)]
    up = [h if top is None else top(v) for v in x]
    pts = [(v, y, f) for v, f in zip(x, front)] + [(v, y + u, f) for v, u, f in zip(x, up, front)] + [(x[0], y, -0.3), (x[-1], y, -0.3)] + [(v, y + u, -0.3) for v, u in zip(x, up)]
    m = n + 1
    faces = [(k, k + 1, m + k + 1, m + k) for k in range(n)] + [(m + k, m + k + 1, 2 * m + 3 + k, 2 * m + 2 + k) for k in range(n)]
    faces += [(*range(m), 2 * m + 1, 2 * m), (0, m, 2 * m + 2, 2 * m), (n, 2 * m - 1, 3 * m + 1, 2 * m + 1), (2 * m, 2 * m + 1, *reversed(range(2 * m + 2, 3 * m + 2)))]
    s.solid(pts, faces, [tone[r.integers(len(tone))] for _ in range(2 * n)] + [REED_DARK] * 4)


def woven(s, profile, sides=34, hoops=(), posts=6, squash=1.0, seed=0):
    """Round wall of upright reeds through (radius, height) rows, with twisted hoops and oak posts."""
    r = np.random.default_rng(seed)
    tone = [(REED, 0xA98E5C, 0xBFA470)[r.integers(3)] for _ in range(sides)]
    loft(s, [[((q + (0.17 if k % 2 else -0.17)) * math.cos(a), y, (q + (0.17 if k % 2 else -0.17)) * math.sin(a) * squash) for k, a in enumerate(np.arange(sides) * 2 * math.pi / sides)] for q, y in profile],
         lambda i, k: tone[k])
    rs, ys = zip(*profile)
    for y in hoops:
        q = float(np.interp(y, ys, rs)) + 0.32
        s.lathe([(q - 0.1, y - 0.32), (q + 0.12, y - 0.05), (q - 0.1, y + 0.3)], REED_DARK, 18, squash=squash)
    for j in range(posts):
        a = 2 * math.pi * (j + 0.5) / posts
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            s.beam(((r0 + 0.25) * math.cos(a), y0 - 0.2, (r0 + 0.25) * math.sin(a) * squash), ((r1 + 0.25) * math.cos(a), y1, (r1 + 0.25) * math.sin(a) * squash), 0.95, OAK, 6)
        for y in hoops:  # lashings
            q = float(np.interp(y, ys, rs)) + 0.5
            s.box((q * math.cos(a), y, q * math.sin(a) * squash), (0.9, 0.8, 1.25), ROPE, yaw=-math.degrees(a))


def stilts(s, spots, top=DECK, thick=1.3, braces=()):
    """Tarred legs, rope-bound under the deck, green where the water has stood. braces are pairs of legs."""
    for k, (x, z) in enumerate(spots):
        a, b = np.array((x + 0.5 * math.sin(k * 2.1), -10, z + 0.5 * math.cos(k * 1.7))), np.array((x, top, z))
        s.beam(a, b, thick, OAK if k % 2 else OAK_DARK, 6)
        p = lambda y: a + (b - a) * (y + 10) / (top + 10)  # noqa: B023, E731
        s.beam(p(-1.5), p(0.5 + 0.5 * (k % 3)), thick * 1.1, 0x4E5B3C if k % 2 else 0x55603F, 6)
        s.beam(p(top - 2.5), p(top - 1.7), thick * 1.22, ROPE, 6)
    for i, j in braces:
        (x0, z0), (x1, z1) = spots[i], spots[j]
        s.beam((x0, 1.2, z0), (x1, top - 1.6, z1), 0.55, OAK, 5)


def deck(s, x0, x1, z0, z1, boards=None):
    """Planked floor whose top is DECK, on two round bearers."""
    n = boards or max(3, round((x1 - x0) / 1.7))
    w = (x1 - x0) / n
    for k in range(n):
        s.box((x0 + w * (k + 0.5), DECK - 0.4 - 0.05 * (k * 7 % 3 % 2), (z0 + z1) / 2 + 0.12 * (k * 5 % 3 - 1)), (w - 0.14, 0.8, z1 - z0 - k * 3 % 4 * 0.16), (PLANK, PLANK_PALE, 0x77604A, PLANK)[k * 5 % 4])
    for z in (z0 + 1.2, z1 - 1.2):
        s.beam((x0 - 0.7, DECK - 1.35, z), (x1 + 0.7, DECK - 1.35, z), 1.15, OAK_DARK, 7)


def rope(s, a, b, sag=0.5, thick=0.3, n=4, color=ROPE):
    p = [np.array(a, float) + (np.array(b, float) - a) * t - (0, sag * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, n + 1)]
    for u, v in zip(p, p[1:]):
        s.beam(u, v, thick, color, 3)


def rail(s, a, b, posts=3, h=3.6):
    """Knobbed posts, a pole on top and slack ropes under it."""
    a, b = np.array(a, float), np.array(b, float)
    for k in range(posts):
        p = a + (b - a) * k / (posts - 1)
        s.beam(p - (0, 0.9, 0), p + (0.1 * (k % 2), h + 0.25, 0), 0.62, OAK if k % 2 else OAK_DARK, 5)
        s.beam(p + (0, h - 0.62, 0), p + (0, h - 0.05, 0), 0.86, ROPE, 5)
    s.beam(a + (0, h - 0.3, 0), b + (0, h - 0.24, 0), 0.5, PLANK, 5)
    for k in range(posts - 1):
        p, q = a + (b - a) * k / (posts - 1), a + (b - a) * (k + 1) / (posts - 1)
        for u, sag in ((h * 0.62, 0.25), (h * 0.3, 0.32)):
            rope(s, p + (0, u, 0), q + (0, u, 0), sag, 0.26, 3)


def steps(s, z, w=7, run=9.4, x=0):
    """Flight of split logs from the deck edge at z down to the ground."""
    n = 6
    for k in range(n):
        y, q = DECK - (k + 1) * DECK / (n + 1), z + (k + 0.5) * run / n
        s.box((x, y - 0.35, q), (w - 0.15 * (k % 3), 0.7, run / n + 0.05), PLANK if k % 2 else PLANK_PALE)
        s.box((x, y - 0.3, q + run / n / 2 - 0.05), (w + 0.25 * (k % 2), 0.72, 0.34), OAK)
    for e in (-1, 1):
        s.beam((x + e * (w / 2 + 0.2), DECK - 0.8, z - 0.4), (x + e * (w / 2 + 0.2), -0.8, z + run + 0.3), 0.85, OAK_DARK, 6)


def pane(s, w=3.2, h=3.6, blind=True, pot=None):
    """Round-topped window: lattice, sill on brackets and a rolled reed blind. Its light is the building's PANES_GLOW."""
    s.arch(w, h * 0.55, h * 0.45, 0.55, 1.0, OAK, fill=DARK, n=2)
    lit = [(w / 2 * c, h * 0.55 + h * 0.45 * q) for c, q in ((math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi, 7))]
    s.part("PANES_GLOW").hull([(x, y, z) for x, y in [*lit, (-w / 2, 0.05), (w / 2, 0.05)] for z in (0.3, 0.42)], GLOW)
    for e in (-1, 1):
        s.beam((-e * w * 0.46, h * 0.12, 0.62), (e * w * 0.36, h * 0.88, 0.62), 0.24, OAK_DARK)
        s.box((e * w * 0.36, -0.95, 0.7), (0.5, 0.9, 1.0), OAK_DARK, top=1.3)
    s.box((0, h * 0.5, 0.62), (w, 0.24, 0.24), OAK_DARK)
    s.box((0, -0.35, 0.8), (w + 1.9, 0.5, 1.9), PLANK_PALE)
    if blind:
        s.beam((-w / 2 - 0.7, h + 0.75, 1.0), (w / 2 + 0.7, h + 0.8, 1.0), 0.95, REED, 7)
        s.beam((-0.2, h + 0.77, 1.0), (0.2, h + 0.77, 1.0), 1.15, ROPE)
    if pot is not None:  # a herb pot on the sill
        s.lathe([(0.4, 0), (0.62, 0.75), (0.5, 0.8)], CLAY, 7, (pot, -0.1, 1.1))
        s.rock((pot, 1.15, 1.1), (1.5, 1.2, 1.3), LEAF, int(abs(pot) * 10), 11)


def doorway(s, mesh="RW_DOOR", w=4.7, h=7.9):
    """Dark opening in a frame of peeled logs; the leaf hangs in it as its own mesh."""
    s.box((0, h / 2, 0.0), (w + 0.6, h + 0.4, 0.5), DARK)
    for e in (-1, 1):
        s.beam((e * (w / 2 + 0.62), -0.1, 0.5), (e * (w / 2 + 0.5), h + 0.5, 0.45), 1.15, OAK, 7)
        s.beam((e * (w / 2 + 0.6), h - 0.9, 0.5), (e * (w / 2 + 0.6), h - 0.1, 0.5), 1.4, ROPE, 7)
    s.beam((-w / 2 - 2.0, h + 0.8, 0.55), (w / 2 + 2.0, h + 1.05, 0.55), 1.45, OAK_DARK, 7)
    s.box((0, 0.12, 0.9), (w + 1.8, 0.3, 2.0), PLANK_PALE)
    s.hang(mesh, (-w / 2, 0.3, 0.55))


def gourd(s, at, k=1.0, cord=1.0):
    """Hanging lantern: the shared one, its cord made longer where cord asks for it."""
    x, y, z = at
    if cord > k:
        s.beam((x, y, z), (x, y - cord + k, z), 0.2, ROPE)
    s.hang("RW_GOURD", (x, y - max(0, cord - k), z), scale=k)


def chimney(s, at, tall=4.5, r=1.5):
    """Daubed smoke stack through the thatch; the pot on it is its own mesh and smokes."""
    x, y, z = at
    s.lathe([(r * 1.15, -3.5), (r * 1.05, 0), (r * 0.9, tall)], (0x8C7D64, 0x9A8A6E), 9, (x, y, z))
    s.lathe([(r * 1.5, 0), (r * 1.25, 0.9)], MOSS, 9, (x, y + 0.1, z))
    for k in range(7):
        a = k * 0.9
        s.box((x + math.cos(a) * r, y + tall - 0.35 + 0.1 * (k % 2), z + math.sin(a) * r), (0.75, 0.75, 1.25), STONE if k % 2 else STONE_DARK, yaw=-math.degrees(a))
    s.lathe([(r * 1.0, tall - 0.6), (r * 1.02, tall + 0.15)], STONE_DARK, 9, (x, y, z))
    s.hang("RW_SMOKE_POT", (x, y + tall + 0.1, z), scale=r / 1.5)


def flame(s, at, r, h, color, lean=(0, 0), sides=7, spin=0.0):
    """One tongue of fire, twisting to its point."""
    rows = ((0, 0.5), (0.16, 0.95), (0.34, 1.0), (0.56, 0.66), (0.78, 0.32), (1, 0.03))
    loft(s, [[(at[0] + lean[0] * t ** 1.6 + r * k * (1.08 if j % 2 else 0.86) * math.cos(a), at[1] + h * t, at[2] + lean[1] * t ** 1.6 + r * k * (1.08 if j % 2 else 0.86) * math.sin(a))
              for j, a in enumerate(np.arange(sides) * 2 * math.pi / sides + spin + t * 1.3)] for t, k in rows], color)


def basket(s, at, r=1.2, h=1.6, fill=None):
    s.lathe([(r * 0.72, 0), (r * 0.98, h * 0.5), (r * 0.92, h * 0.96), (r * 1.08, h), (r * 0.98, h * 1.08)], (REED, REED_DARK, REED, REED_DARK), 10, at)
    if fill is not None:
        s.rock((at[0], at[1] + h * 1.05, at[2]), (r * 1.6, h * 0.55, r * 1.6), fill, 3, 14)


def jar(s, at, k, color):
    s.lathe([(0.6 * k, 0), (0.85 * k, 0.45 * k), (0.8 * k, 1.05 * k), (0.36 * k, 1.45 * k), (0.42 * k, 1.6 * k), (0.4 * k, 1.95 * k)], (color, color, color, PLANK_PALE, PLANK_PALE), 7, at)


def stool(s, at, h=1.7):
    x, y, z = at
    s.cylinder((x, y + h - 0.35, z), 0.95, 0.4, PLANK_PALE, 9, 0.88)
    for k in range(3):
        a = k * 2.1 + 0.4
        s.beam((x + math.cos(a), y, z + math.sin(a)), (x + math.cos(a) * 0.5, y + h - 0.2, z + math.sin(a) * 0.5), 0.3, OAK, 5)


def rods(s, at, yaw=0, n=3):
    """Eel spears and poles leaning on a wall plane."""
    with s.at(*at, yaw):
        for k in range(n):
            x = k * 0.55
            s.beam((x, 0, 1.6 + 0.2 * k), (x + 0.5 - 0.3 * k, 8.6 + k * 0.7, 0.5), 0.24, PLANK_PALE if k % 2 else PLANK, 5)
        for e in (-0.35, 0, 0.35):
            s.beam((0.5 + e * 0.6, 8.3, 0.54), (0.55 + e * 1.4, 9.9, 0.4), 0.16, IRON, 3)


def post(s, x, z, h, thick=0.95, y=DECK):
    """Porch post with a rope-bound head and a foot block."""
    s.beam((x, y - 0.3, z), (x, y + h, z - 0.3), thick, OAK, 7)
    s.beam((x, y - 0.05, z), (x, y + 0.7, z), thick * 1.4, OAK_DARK, 7)
    s.beam((x, y + h - 1.3, z - 0.25), (x, y + h - 0.5, z - 0.28), thick * 1.3, ROPE, 7)


# ---------------------------------------------------------------- shared moving pieces
def gourd_lamp():
    """Hanging lantern, its cord's top at the origin: a caged gourd, the light in it a separate mesh."""
    s = Host()
    s.beam((0, 0, 0), (0, -1.1, 0), 0.2, ROPE)
    rows = [(0.42, -3.75), (1.08, -3.05), (1.08, -2.2), (0.5, -1.45)]
    s.lathe([(0.16, -4.35), (0.5, -3.7)], OAK, 5)
    s.lathe([(1.15, -1.62), (0.12, -0.85)], THATCH, 6)
    for k in range(4):
        a = k * math.pi / 2
        p = [(r * 1.07 * math.cos(a), y, r * 1.07 * math.sin(a)) for r, y in rows]
        for u, v in zip(p, p[1:]):
            s.beam(u, v, 0.17, OAK_DARK, 3)
    s.beam((0, -4.3, 0), (0.1, -5.1, 0.05), 0.24, CLOTH, 3)
    s.part("GLOW", anim="Flicker", effect="Lamp").lathe([(r * 0.94, y) for r, y in rows], (GLOW_GREEN, GLOW, GLOW), 6)
    return s


def door_leaf(w, h, color, wreath=False):
    """Plank door, hinge at the origin, opening towards +Z."""
    s = Piece()
    n = 5
    x = 0.08
    for k in range(n):
        b = (w - 0.16) / n * (1 + 0.12 * math.sin(k * 2.3))
        s.box((x + b / 2, h / 2, 0.03 * (k % 2)), (b - 0.07, h - 0.1 - 0.12 * (k * 3 % 4 == 0), 0.42), color)
        x = min(x + b, w - 0.08)
    s.box((w / 2, h / 2, -0.12), (w - 0.3, h - 0.3, 0.2), OAK_DARK)
    for y in (0.17, 0.8):
        s.hull([(q, h * y + e * t, z) for q, t in ((0.0, 0.34), (w * 0.6, 0.2), (w * 0.74, 0.02)) for e in (-1, 1) for z in (0.2, 0.38)], IRON)
        s.beam((0.02, h * y - 0.5, 0.16), (0.02, h * y + 0.5, 0.16), 0.34, IRON, 6)
        for q in (0.25, 0.48):
            s.box((w * q, h * y, 0.4), (0.18, 0.18, 0.14), 0x6E6A64)
    s.box((w - 0.65, h * 0.47, 0.3), (0.5, 0.95, 0.14), IRON)
    s.ring((w - 0.65, h * 0.44, 0.44), 0.32, 0.12, COPPER, 9, "z")
    if wreath:
        for k in range(9):
            a = k * 2 * math.pi / 9
            s.rock((w / 2 + 0.95 * math.cos(a), h * 0.62 + 0.95 * math.sin(a), 0.42), (0.75, 0.75, 0.5), (LEAF, MOSS, LEAF_DARK)[k % 3], k, 9)
        for k in range(3):
            s.rock((w / 2 + 0.8 * math.cos(3.6 + k * 0.6), h * 0.62 + 0.9 * math.sin(3.6 + k * 0.6), 0.66), (0.4, 0.4, 0.4), GLOW, k, 8)
    return s


def smoke_pot():
    """Clay pot under a little reed hat on three sticks. It smokes from between them."""
    s = Piece()
    s.lathe([(1.0, 0), (1.12, 0.5), (0.82, 1.5), (1.02, 2.0), (0.6, 1.6)], (CLAY, 0x8E5840, CLAY, DARK), 7)
    for k in range(3):
        a = k * 2.09 + 0.5
        s.beam((0.85 * math.cos(a), 1.8, 0.85 * math.sin(a)), (0.95 * math.cos(a), 3.1, 0.95 * math.sin(a)), 0.2, OAK, 4)
    s.lathe([(1.55, 2.9), (0.75, 3.75), (0.1, 4.3)], (THATCH, THATCH_DARK), 7)
    return s


def herbs(leaf, tone, bloom, seed):
    """Bundle tied by the stalks, hanging head down from the origin."""
    s, r = Piece(), np.random.default_rng(seed)
    s.beam((0, 0, 0), (0, -0.7, 0), 0.12, ROPE, 3)
    s.lathe([(0.24, -0.95), (0.3, -0.75), (0.18, -0.55)], ROPE, 6)
    for k in range(7):
        a, d = k * 0.9, 0.35 + 0.35 * (k % 2)
        tip = np.array((d * math.cos(a), -2.5 - 0.7 * r.uniform(), d * math.sin(a)))
        s.beam((0.1 * math.cos(a), -0.6, 0.1 * math.sin(a)), tip, 0.13, 0x8B8A52, 3)
        s.rock(tip + (0, 0.35, 0), (0.75, 1.3, 0.75), (leaf, tone, leaf)[k % 3], seed + k, 9)
        if k % 2:
            s.rock(tip - (0, 0.3, 0), (0.45, 0.5, 0.45), bloom, seed + k, 7)
    return s


def eel_trap():
    """Bottle-shaped basket hanging by its tail from the origin."""
    s = Piece()
    s.beam((0, 0, 0), (0, -0.9, 0), 0.16, ROPE, 4)
    rows = [(0.16, -0.7), (0.6, -1.9), (1.05, -3.6), (0.98, -4.8), (1.3, -5.5)]
    s.lathe([(r, y) for r, y in reversed(rows)], (REED_DARK, REED, THATCH_DARK, REED), 7, twist=0.25)
    s.lathe([(1.0, -5.56), (1.0, -5.4)], DARK, 6)
    for r, y in ((1.02, -3.3), (1.38, -5.4)):
        s.lathe([(r, y - 0.17), (r + 0.06, y + 0.17)], OAK, 7)
    return s


def spinner():
    """Copper wind-ring with two reed fish chasing each other. Turns about its own Y on top of a pole."""
    s = Piece()
    s.lathe([(0.3, -0.5), (0.42, 0), (0.12, 0.5)], COPPER, 7)
    s.ring((0, 1.9, 0), 1.45, 0.22, COPPER, 14, "z", wide=0.34)
    s.beam((0, 0.3, 0), (0, 3.6, 0), 0.16, COPPER, 5)
    for e in (-1, 1):
        s.beam((0, 1.9, 0), (e * 2.6, 1.9 + e * 0.15, 0), 0.16, OAK, 4)
        y = 1.9 + e * 0.15
        s.hull([(e * 2.0, y, 0.1), (e * 2.7, y + 0.55, 0.05), (e * 2.7, y - 0.5, 0.05), (e * 2.7, y, 0.3), (e * 2.7, y, -0.3), (e * 3.9, y, 0)], REED if e > 0 else CLOTH)
        s.hull([(e * 3.7, y, 0.05), (e * 3.7, y, -0.05), (e * 4.5, y + 0.6, 0), (e * 4.3, y, 0.06), (e * 4.5, y - 0.6, 0)], REED_DARK)
    return s


def cloth_strip(s, p0, along, drop, n, color, wave=0.3, thick=0.12, fork=0.0, band=None):
    """Hanging or flying cloth: n folds along `along` (x, y, z), falling by drop. fork notches its far end."""
    p0, along = np.array(p0, float), np.array(along, float)
    side = np.cross(along, (0, 1, 0))
    side /= np.linalg.norm(side)
    rows = []
    for k in range(n + 1):
        t = k / n
        d = drop * (1 - 0.35 * t if fork else 1.0)
        c = p0 + along * t + side * wave * math.sin(k * 1.9) * min(1, t * 3 if fork else 1)
        low = c - (0, d, 0) + side * wave * 0.7 * math.sin(k * 1.9 + 1)
        rows.append([c + side * thick, c - side * thick, (c + low) / 2 - side * thick * 1.2, low - side * thick, low + side * thick, (c + low) / 2 + side * thick * 1.2])
    if fork:
        for i in (2, 5):
            rows[-1][i] = rows[-1][i] - along / np.linalg.norm(along) * fork
    return loft(s, rows, color if band is None else lambda i, k: band if i == 1 else color)


def pennant():
    """Swallow-tailed flag flying along +X from its pole at the origin."""
    return cloth_strip(Piece(), (0.3, 0, 0), (7.2, -0.5, 0), 3.2, 7, CLOTH, 0.42, 0.09, 1.6, GLOW)


def tripod_pot():
    """Cauldron on its chain over a stone hearth. Fire, coals and brew are separate."""
    s = Host()
    s.lathe([(2.9, -0.3), (2.8, 0.35), (2.5, 0.45)], STONE_DARK, 12)
    for k in range(10):
        a = k * 2 * math.pi / 10
        s.rock((2.35 * math.cos(a), 0.65, 2.35 * math.sin(a)), (1.45, 1.1, 1.35), (STONE, STONE_DARK, 0x7B8374)[k % 3], k, 14)
    for k in range(5):
        a = k * 1.26 + 0.3
        s.beam((1.5 * math.cos(a), 0.55, 1.5 * math.sin(a)), (0.25 * math.cos(a + 0.6), 1.25, 0.25 * math.sin(a + 0.6)), 0.52, 0x33281F if k % 2 else OAK, 7)
    for k in range(3):
        a = k * 2.094 + 0.55
        s.beam((2.7 * math.cos(a), 0, 2.7 * math.sin(a)), (-0.35 * math.cos(a), 8.6, -0.35 * math.sin(a)), 0.36, OAK, 6)
    s.beam((0, 7.5, 0), (0, 8.1, 0), 1.0, ROPE, 7)
    s.beam((0, 7.6, 0), (0, 6.2, 0), 0.18, IRON, 4)
    pot = [(0.7, 2.35), (1.55, 2.8), (1.95, 3.7), (1.75, 4.6), (1.5, 4.9), (1.85, 5.15), (1.8, 5.35), (1.42, 5.3), (1.4, 4.7)]
    s.lathe(pot, (IRON, 0x3F3C3A, IRON, IRON, 0x5A5550, 0x5A5550, 0x5A5550, DARK), 14)
    for e in (-1, 1):
        for u, v in (((e * 1.8, 5.1, 0), (e * 1.1, 6.0, 0)), ((e * 1.1, 6.0, 0), (0, 6.3, 0))):
            s.beam(u, v, 0.17, IRON, 5)
    s.beam((0.7, 4.4, 0.4), (2.1, 7.2, 1.0), 0.2, PLANK_PALE, 5)  # the ladle
    s.part("BREW", anim="Pulse", effect="Steam", emit=(0, 5.3, 0)).lathe([(1.36, 4.72), (1.38, 4.98), (0.8, 5.06), (0.1, 5.1)], (GLOW_GREEN, 0x8FB058, 0xB4CC78), 12)
    f = s.part("FIRE_GLOW", anim="Flicker", effect="Fire", pivot=(0, 0.6, 0), emit=(0, 1.2, 0))
    for k, (x, z, h) in enumerate(((0, 0, 1.75), (0.75, 0.3, 1.9), (-0.55, 0.6, 1.7), (-0.35, -0.8, 1.9), (0.6, -0.75, 1.5), (1.1, 1.0, 1.4), (-1.15, -0.1, 1.5))):
        flame(f, (x, 0.75, z), 0.42, h, (0xF0A040, 0xE8812F, 0xF5C65A)[k % 3], (x * 0.35, z * 0.35), 6, k)
    c = s.part("COALS_GLOW", anim="Flicker", effect="Embers", emit=(0, 0.9, 0))
    for k in range(9):
        a, d = k * 2.4, 0.35 + 0.14 * k
        c.rock((d * math.cos(a), 0.6, d * math.sin(a)), (0.75, 0.6, 0.7), (0xD8602B, 0xE8812F)[k % 2], k, 9)
    return s


# ---------------------------------------------------------------- houses
def round_hut():
    """Round house under a tall crooked cone."""
    s = Host()
    ring = [(10.4 * math.cos(a), 10.4 * math.sin(a) - 2) for a in (2 * math.pi * k / 8 for k in range(8))]
    stilts(s, ring + [(-8, PORCH - 1.4), (8, PORCH - 1.4)], braces=((2, 1), (4, 5), (6, 7)))
    s.lathe([(12, DECK - 1), (12.1, DECK - 0.5), (11.9, DECK - 0.05)], PLANK, 18, (0, 0, -2))
    for k in range(9):  # joist ends under the round floor
        a = math.radians(158 + k * 28)
        s.beam((9 * math.cos(a), DECK - 1.4, 9 * math.sin(a) - 2), (12.8 * math.cos(a), DECK - 1.4, 12.8 * math.sin(a) - 2), 0.8, OAK_DARK, 6)
    deck(s, -10, 10, 6, PORCH)
    with s.at(0, 0, -2):
        woven(s, [(10.3, DECK), (10.95, DECK + 5.5), (10.2, DECK + 11)], 40, (DECK + 0.7, DECK + 2.6, DECK + 9.2), 6)
        top = thatch(s, 16, 25, DECK + 9.6, 6, 34, (STRAW, OLD, STRAW), (3.4, -1.6), seed=1, moss=(-0.35, -0.6, -0.8))
        s.beam((3.2, DECK + 32, -1.5), (4.3, DECK + 37.6, -2), 0.62, OAK, 6)
        s.hang("RW_SPINNER", (4.3, DECK + 37.9, -2))
        chimney(s, top(0.36, -36))
        with s.at(0, DECK, 10.2):
            s.box((0, 4.6, 0.2), (8.2, 10, 2.0), REED_DARK)
            for e in (-1, 1):
                with s.at(e * 3.5, 0, 1.0):
                    reedwall(s, 1.6, 9.4)
            with s.at(0, 0, 1.3):
                doorway(s)
        for a in (-48, 48, 118, 180, 242):
            with s.at(0, DECK + 3.6, 0, a), s.at(0, 0, 10.75):
                pane(s, pot={48: 0.9, 180: -0.8}.get(a))
    for e in (-1, 1):
        post(s, e * 9.2, PORCH - 1, 9.4)
        s.beam((e * 9.2, DECK + 6.6, PORCH - 1.2), (e * 6.6, DECK + 9.1, PORCH - 1.4), 0.5, OAK, 5)
        gourd(s, (e * 8.2, DECK + 8.8, PORCH - 1.3), 0.8, 0.8)
    s.beam((-10.4, DECK + 9.2, PORCH - 1.3), (10.4, DECK + 9.35, PORCH - 1.3), 0.8, OAK, 7)
    rail(s, (-9.7, DECK, 7), (-9.7, DECK, PORCH - 1))
    rail(s, (9.7, DECK, 7), (9.7, DECK, PORCH - 1))
    for x in (4.6, 6.0):
        s.hang("RW_HERBS_SAGE" if x < 5 else "RW_HERBS_HEATHER", (x, DECK + 9, PORCH - 1.3), scale=0.85)
    stool(s, (-7.2, DECK, 12.4))
    basket(s, (-8, DECK, 9.4), 1.15, 1.7, RUST)
    rods(s, (6.6, DECK, 7.9), 14)
    basket(s, (7.9, DECK, 12.6), 0.9, 1.1)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(8.6, DECK + 5.6, 7.4))
    return s


def longhouse():
    """Reed hall: bundled arches carry one long rounded roof, its end wall facing the walk."""
    s = Host()
    z0, z1, w, h = -28, 8, 11.5, 19
    legs = [(x, z) for x in (-9.6, 0, 9.6) for z in (-26, -14, -2, 7)] + [(-9.6, PORCH - 1.4), (9.6, PORCH - 1.4)]
    stilts(s, legs, braces=((0, 1), (2, 3), (8, 9), (10, 11), (0, 4), (4, 8)))
    deck(s, -12.6, 12.6, z0 - 1, PORCH)

    def section(k, t):  # rounded, slightly pointed
        a = math.pi * t
        return w * k * math.cos(a) * (1 - 0.1 * math.sin(a)), DECK + h * k * math.sin(a) ** 0.85
    n = 14
    s.hull([(*section(0.95, j / n), z) for j in range(n + 1) for z in (z0, z1)], INNER)
    along = np.linspace(z0 - 0.9, z1 + 0.9, 23)
    for k in range(6):  # lapped courses up each side
        for side in (0, 1):
            t0, t1 = 0.5 * k / 6, min(0.5, 0.5 * (k + 1.25) / 6)
            (x0, y0), (x1, y1) = section(1.0, t0), section(0.99, t1)
            d = np.array((x1 - x0, y1 - y0)) / math.hypot(x1 - x0, y1 - y0)
            o = np.array((d[1], -d[0]))
            m = -1 if side else 1
            lift = o * (0.6 if k else 0.1)
            skirt(s, [(m * (x0 + lift[0]), y0 + lift[1] + (0.4 if k == 0 else 0), z) for z in along], [(m * (x1 + o[0] * 0.15), y1 + o[1] * 0.15, z) for z in along], [(m * o[0], o[1], 0)] * 23,
                  (STRAW, OLD)[k % 2], 0.9, 0.95, k * 2 + side, False, (-0.1, -0.5, -0.7, -0.6, -0.4, -0.1)[k])
    for i in range(7):  # arches of bound reed
        z = z0 + (z1 - z0) * i / 6
        end = i in (0, 6)
        pts = [section(1.12 if end else 1.075, j / 12) for j in range(13)]
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            s.beam((*p, z), (*q, z), 2.3 if end else 1.35, THATCH_OLD if end else REED_DARK, 7 if end else 5)
            if end and j % 3 == 1:
                a, b = np.array((*p, z)), np.array((*q, z))
                s.beam(a + (b - a) * 0.3, a + (b - a) * 0.62, 2.65, ROPE, 7)
    ridge = DECK + h * 1.03
    for e in (-1, 1):  # moss-grown ridge, pinned with crossed rods
        skirt(s, [(e * 3.4, ridge - 0.9, z) for z in along], [(e * 0.1, ridge + 0.9, z) for z in along], [(e * 0.45, 0.9, 0)] * 23, MOSSY, 0.8, 0.8, 30 + e, False)
    for k in range(12):
        z = z0 + 1 + k * 3.05
        s.beam((-2.6, ridge + 0.35, z), (2.6, ridge + 0.35, z + 2.2), 0.3, OAK, 4)
        s.beam((2.6, ridge + 0.4, z), (-2.6, ridge + 0.4, z + 2.2), 0.3, OAK_DARK, 4)
    chimney(s, (4.6, ridge - 1.4, -15), 4.2, 1.6)
    with s.at(0, DECK, z1):  # end wall: bound reed, door, lattice
        reedwall(s, 20.6, 1, top=lambda x: max(1.2, section(0.97, math.acos(np.clip(x / 11.6, -0.98, 0.98)) / math.pi)[1] - DECK - 0.4), seed=3)
        for e in (-1, 1):
            for x, top in ((4.5, 17), (8.9, 12.0)):
                s.beam((e * x, 0, 0.9), (e * x * 0.95, top, 0.7), 1.7, REED, 9)
                for y in (0.6, 3, 7, 11):
                    s.lathe([(1.0, y), (1.02, y + 0.6)], ROPE, 9, (e * x * (1 - 0.004 * y), 0, 0.85))
            with s.at(e * 6.7, 3.6, 0.5):
                pane(s, 2, 3.6)
            s.beam((e * 2.6, 10, 0.75), (e * 10.4, 9.7, 0.75), 0.6, OAK, 6)
        with s.at(0, 0, 0.5):
            doorway(s, "RW_DOOR_WIDE", 5.4)
        fan = [(x, y) for x, y in ((-3.6, 10.4), (3.6, 10.4), (3.2, 14.4), (1.6, 15.9), (-1.6, 15.9), (-3.2, 14.4))]
        s.hull([(x, y, z) for x, y in fan for z in (0.2, 0.55)], DARK)
        s.part("PANES_GLOW").hull([(x * 0.94, 13 + (y - 13) * 0.94, z) for x, y in fan for z in (0.56, 0.72)], GLOW)
        for (x0, y0), (x1, y1) in zip(fan, fan[1:] + fan[:1]):
            s.beam((x0, y0, 0.8), (x1, y1, 0.8), 0.6, OAK, 6)
        for k in range(5):
            s.beam((0, 10.3, 0.95), (4.2 * math.cos(0.55 + k * 0.51), 10.3 + 5.4 * math.sin(0.55 + k * 0.51), 0.95), 0.32, OAK_DARK, 5)
    for e in (-1, 1):
        gourd(s, (e * 8.7, DECK + 13.0, z1 + 3.0), 0.9, 2)
        s.beam((e * 8.4, DECK + 13.2, z1 + 0.4), (e * 8.7, DECK + 13.4, z1 + 3.6), 0.5, OAK, 6)
        s.beam((e * 8.4, DECK + 11.2, z1 + 0.6), (e * 8.65, DECK + 13.2, z1 + 2.4), 0.4, OAK_DARK, 5)
        rail(s, (e * 12.2, DECK, 9.6), (e * 12.2, DECK, PORCH - 1))
    s.box((-9, DECK + 1.5, 11.0), (5, 0.4, 1.7), PLANK_PALE)  # bench, baskets, a barrel
    for x in (-10.8, -7.2):
        s.box((x, DECK + 0.7, 11.0), (0.5, 1.4, 1.4), OAK)
    basket(s, (-9.8, DECK + 1.7, 11), 0.7, 0.9, LEAF)
    s.barrel((10, DECK, 11.4), 1.3, 3.2, PLANK, IRON, 10)
    basket(s, (8.0, DECK, 11.6), 1.0, 1.4, 0x9DA0A0)
    rods(s, (-11.3, DECK, 9.0), 0, 2)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(0, DECK + 13, 10.5))
    return s


def tier_house():
    """Square house with two skirts of thatch and a lookout room."""
    s = Host()
    stilts(s, [(x, z) for x in (-10, 0, 10) for z in (-13, -2.5, 8)] + [(-10, PORCH - 1.4), (10, PORCH - 1.4)], braces=((0, 1), (2, 1), (6, 7), (8, 7), (0, 3), (6, 3)))
    deck(s, -13, 13, -15.5, PORCH)
    with s.at(0, 0, -3):
        s.box((0, DECK + 5.4, 0), (19.6, 11, 18.6), REED_DARK)
        for a, w, q in ((0, 20, 9.4), (90, 19, 9.9), (180, 20, 9.4), (270, 19, 9.9)):
            with s.at(0, DECK, 0, a), s.at(0, 0, q):
                reedwall(s, w, 10.8, seed=a)
                for y in (0.4, 9.6):
                    s.beam((-w / 2, y, 0.45), (w / 2, y, 0.45), 0.75, OAK, 6)
                if a:
                    s.beam((-w / 2, 2.4, 0.45), (w / 2, 2.4, 0.45), 0.45, REED_DARK, 6)
        for x in (-1, 1):
            for z in (-1, 1):
                s.beam((x * 10, DECK - 0.5, z * 9.5), (x * 10, DECK + 11, z * 9.5), 1.5, OAK, 8)
                s.beam((x * 10, DECK + 8.8, z * 9.5), (x * 10, DECK + 9.6, z * 9.5), 1.85, ROPE, 8)
        low = thatch(s, (14.7, 14.4), 7.4, DECK + 9.6, 4, 32, (STRAW, OLD, STRAW, OLD), curve=1.15, tip=0.5, square=True, rods=False, seed=5, moss=(-0.3, -0.6))
        s.box((0, DECK + 20, 0), (12, 10, 11.2), REED_DARK)
        for a, w, q in ((0, 12.4, 5.7), (90, 11.6, 6.1), (180, 12.4, 5.7), (270, 11.6, 6.1)):
            with s.at(0, DECK + 15.6, 0, a), s.at(0, 0, q):
                reedwall(s, w, 9, seed=a + 1)
                s.beam((-w / 2, 1.4, 0.45), (w / 2, 1.4, 0.45), 0.55, OAK, 6)
        for x in (-1, 1):
            for z in (-1, 1):
                s.beam((x * 6.2, DECK + 15, z * 5.8), (x * 6.2, DECK + 25, z * 5.8), 1.15, OAK, 7)
        thatch(s, (10.2, 9.9), 13, DECK + 24, 5, 28, (OLD, STRAW), curve=1.25, square=True, seed=6)
        for a, q in ((0, 5.9), (90, 6.3), (180, 5.9), (270, 6.3)):
            with s.at(0, DECK + 18.4, 0, a), s.at(0, 0, q):
                pane(s, 4.4, 3.8, False)
        s.beam((0, DECK + 35, 0), (0, DECK + 41.4, 0), 0.7, OAK, 7)
        s.rock((0, DECK + 41.6, 0), (1.3, 1.3, 1.3), COPPER, 3, 14)
        s.hang("RW_PENNANT", (0.1, DECK + 40.6, 0))
        chimney(s, low(0.3, 205), 5.6, 1.5)
        with s.at(-2.6, DECK, 9.8):
            doorway(s)
        with s.at(6, DECK + 3.4, 9.8):
            pane(s, pot=-0.7)
        for a in (90, 180, 270):
            with s.at(0, 0, 0, a):
                for x in (-5, 5):
                    with s.at(x, DECK + 3.4, 10.3 if a != 180 else 9.8):
                        pane(s, blind=x > 0)
    for e in (-1, 1):
        rail(s, (e * 12.6, DECK, 7), (e * 12.6, DECK, PORCH - 1))
        post(s, e * 11, PORCH - 1.4, 8.4)
        s.beam((e * 11, DECK + 8.3, PORCH - 1.4), (e * 11, DECK + 9.0, 8.4), 0.6, OAK, 6)
        gourd(s, (e * 11, DECK + 8.0, 13.4), 0.8, 0.8)
    s.barrel((9.6, DECK, 9), 1.5, 3.8, PLANK, IRON, 10)
    s.lathe([(1.18, 3.75), (1.1, 3.9)], WATER, 10, (9.6, DECK, 9))
    s.crate((-9.6, DECK, 9.6), 2.6, PLANK_PALE, OAK, 12)
    basket(s, (-9.6, DECK + 2.6, 9.6), 0.8, 1.0, GLOW_GREEN)
    s.crate((-6.9, DECK, 9.0), 1.8, PLANK, OAK_DARK, -8)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(6, DECK + 5.4, 8.6))
    return s


def boathouse():
    """Steep A-frame of moss and thatch with a punt slung under the floor."""
    s = Host()
    stilts(s, [(x, z) for x in (-9, 9) for z in (-13, -2, 9)] + [(-9, PORCH - 1.4), (9, PORCH - 1.4)], braces=((0, 1), (2, 1), (3, 4), (5, 4)))
    deck(s, -12, 12, -15, PORCH)
    y0, rise, half, end = DECK + 1.2, 26, 10, 11
    with s.at(0, 0, -2.5, 90):  # ridge along the depth
        s.hull([(sx * (end - 0.3), y, z) for sx in (-1, 1) for y, z in ((y0 - 1, -half + 0.2), (y0 - 1, half - 0.2), (y0 + rise - 1.2, 0))], INNER)
        for e in (-1, 1):
            slope(s, (y0 + rise + 0.2, 0), (y0 - 2.4, e * (half + 1.5)), (-end - 3, end + 3), 7, 19, (OLD, STRAW, OLD, STRAW), seed=20 + e, moss=(-0.2, -0.1, 0.1, -0.3, -0.6))
            skirt(s, [(x, y0 + rise - 2.6, e * 1.9) for x in np.linspace(-14.4, 14.4, 19)], [(x, y0 + rise + 1.1, 0.05 * e) for x in np.linspace(-14.4, 14.4, 19)], [(0, 0.5, e * 0.86)] * 19, MOSSY, 0.9, 0.7, 40 + e, False)
            for sx in (-1, 1):  # barge poles
                s.beam((sx * (end + 3.1), y0 - 3.4, e * (half + 1.7)), (sx * (end + 3.1), y0 + rise + 4.6, -e * 1.7), 0.85, OAK, 7)
        for sx in (-1, 1):
            s.beam((sx * (end + 3.1) - 0.6, y0 + rise + 0.4, 0), (sx * (end + 3.1) + 0.6, y0 + rise + 0.4, 0), 1.8, ROPE, 7)
        for k in range(9):
            s.beam((-12 + 3 * k, y0 + rise - 1.6, -2.1), (-10.6 + 3 * k, y0 + rise - 1.4, 2.1), 0.3, OAK, 4)
    for face, z in ((0, 8.6), (180, 13.6)):
        with s.at(0, DECK, 0, face), s.at(0, 0, z - 0.3):
            tall = lambda x: max(0.5, 26.6 * (1 - abs(x) / 10.2))  # noqa: E731
            reedwall(s, 19.6, 1, top=tall, seed=face + 9)
            for y in (0.5, 10.6, 19):
                q = 10 * (1 - (y - 1.2) / 26) + 0.5
                s.beam((-q, y, 0.6), (q, y, 0.6), 0.85, OAK, 7)
            for e in (-1, 1):
                s.beam((e * 3.4, 10.6, 0.6), (e * 0.3, 19, 0.6), 0.55, OAK_DARK, 6)
    with s.at(0, DECK, 8.7):
        with s.at(-1, 0, 0):
            doorway(s)
        with s.at(0, 12.4, 0):
            pane(s, 3.4, 4.6, False)
        with s.at(5.6, 3, 0):
            pane(s, 1.8, 3)
        s.hang("RW_EEL_TRAP", (-6.6, 9.6, 2.0), scale=0.8)
        s.beam((-6.6, 9.9, 0.4), (-6.6, 9.9, 2.6), 0.4, OAK, 5)
        gourd(s, (4.0, 9.9, 1.8), 0.8, 0.8)
        s.beam((4.0, 10.1, 0.4), (4.0, 10.0, 2.4), 0.35, OAK, 5)
    for e in (-1, 1):
        rail(s, (e * 11.6, DECK, 11.6), (e * 11.6, DECK, PORCH - 1), 2)
    for k, x in enumerate((7.6, 8.6, 9.4)):  # oars against the wall, a coil of rope, a net float
        s.beam((x, DECK, 11.6), (x - 1.8, DECK + 9.4 - k, 9.3), 0.3, PLANK_PALE, 6)
        s.hull([(x - 1.8 + a, DECK + 9.2 - k + b, 9.3 + c) for a, b, c in ((-0.55, 0, 0), (0.55, 0, 0), (-0.4, 2.6, -0.5), (0.4, 2.6, -0.5), (0, 1.3, 0.05))], (DOOR, RUST, PLANK)[k])
    for k in range(3):
        s.ring((-9.4, DECK + 0.2 + 0.32 * k, 13), 1.15 - 0.12 * k, 0.36, ROPE, 11)
    s.barrel((-9.6, DECK, 9.9), 1.2, 3, PLANK, IRON, 10)
    p = s.part("SLUNG", anim="Sway", pivot=(0, DECK - 1, 4))  # the punt hanging under the floor
    p.boat(22, 5, 2.2, (DOOR, PLANK, OAK), PLANK_PALE, rise=1.2, stern=0.7, at=(0, 1.2, 4))
    for x in (-6, 0, 6):
        p.box((x, 2.9, 4), (1.2, 0.35, 4.3), PLANK)
        for z, q in ((1.2, 1.55), (6.8, 6.45)):
            p.beam((x, DECK - 1, z), (x, 3.4, q), 0.28, ROPE, 5)
            p.beam((x, 3.4, q), (x, 1.05, 4 + (q - 4) * 0.35), 0.28, ROPE, 5)
        p.beam((x, 1.1, 3.1), (x, 1.1, 4.9), 0.28, ROPE, 5)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(0, DECK + 14.6, 10.6))
    return s


def small_hut():
    """Roadside hut with its own steps."""
    s = Host()
    stilts(s, [(x, z) for x in (-6.5, 6.5) for z in (-7, 2, 9.4)], braces=((0, 1), (3, 4), (0, 3)))
    deck(s, -9, 9, -9, 11)
    steps(s, 11, 6)
    with s.at(0, 0, -1.6):
        s.box((0, DECK + 5, 0), (13.2, 10, 12), REED_DARK)
        for a, w, q in ((0, 13.6, 6.1), (90, 12.4, 6.7), (180, 13.6, 6.1), (270, 12.4, 6.7)):
            with s.at(0, DECK, 0, a), s.at(0, 0, q):
                reedwall(s, w, 9.9, seed=a + 2)
                for y, t in ((0.4, 0.65), (8.8, 0.65), *(((2.2, 0.4),) if a else ())):
                    s.beam((-w / 2, y, 0.42), (w / 2, y, 0.42), t, OAK if t > 0.5 else REED_DARK, 6)
        for x in (-1, 1):
            for z in (-1, 1):
                s.beam((x * 6.8, DECK - 0.5, z * 6.2), (x * 6.8, DECK + 10, z * 6.2), 1.25, OAK, 7)
        top = thatch(s, 13.6, 17, DECK + 9, 5, 28, (OLD, STRAW, OLD, STRAW), (-2.2, 1), seed=11, moss=(-0.2, -0.45, -0.7))
        chimney(s, top(0.34, -140), 4, 1.3)
        with s.at(-1.6, DECK, 6.4):
            doorway(s)
        with s.at(4.6, DECK + 3.4, 6.5):
            pane(s, 2.4, 3.2)
        for a in (90, 270, 180):
            with s.at(0, DECK + 3.4, 0, a), s.at(0, 0, 7.1 if a != 180 else 6.5):
                pane(s)
    for e in (-1, 1):
        rail(s, (e * 8.6, DECK, 5.4), (e * 8.6, DECK, 10.4), 2)
    s.beam((6.4, DECK + 8.9, 4.6), (6.4, DECK + 8.7, 9), 0.4, OAK, 5)
    gourd(s, (6.4, DECK + 8.6, 8.4), 0.8, 0.8)
    s.hang("RW_HERBS_SAGE", (-7.4, DECK + 8.6, 6.4), scale=0.8)
    basket(s, (6.9, DECK, 6.6), 1.0, 1.4, GLOW_GREEN)
    stool(s, (4.8, DECK, 7.4), 1.5)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(4.6, DECK + 5.2, 6.4))
    return s


def apothecary():
    """The Fen Apothecary: a swollen round house, a cauldron and shelves of jars at the door, a copper still steaming on the roof."""
    s = Host()
    ring = [(14 * math.cos(a), 14 * math.sin(a) - 6) for a in (2 * math.pi * k / 10 for k in range(10))]
    stilts(s, ring + [(x, PORCH - 1.4) for x in (-15, -5, 5, 15)], thick=1.5, braces=((6, 5), (7, 8), (9, 0)))
    s.lathe([(16.3, DECK - 1), (16.5, DECK - 0.5), (16.2, DECK - 0.05)], PLANK, 20, (0, 0, -6))
    deck(s, -17, 17, 6, PORCH)
    with s.at(0, 0, -6):
        woven(s, [(13.2, DECK), (15, DECK + 5), (14.8, DECK + 9), (12.4, DECK + 13)], 42, (DECK + 2.2, DECK + 11), 7)
        thatch(s, 20.5, 19, DECK + 11.4, 5, 44, (STRAW, OLD), curve=0.95, tip=0.32, rag=1.1, rods=False, seed=15, moss=(-0.5, 0.1, -0.2, 0.3, 0.1))
        # The still: copper pot, caged glass globe, coil running down to the porch
        y = DECK + 28
        s.lathe([(7.4, y - 1), (7.8, y + 0.4), (6.4, y + 1.2)], OAK, 16)
        still = s.part("STILL")
        still.lathe([(5, y + 1), (6.2, y + 4), (5.9, y + 6.4), (4.6, y + 8.8), (2.2, y + 10.4), (2.2, y + 12)], (COPPER, 0xBB7C49, COPPER, 0xC28652, COPPER), 16)
        for q, u in ((6.05, 3.4), (5.75, 7.0)):
            still.lathe([(q, y + u - 0.35), (q + 0.22, y + u), (q, y + u + 0.35)], 0x8A5533, 16)
        still.lathe([(2.6, y + 10.2), (2.75, y + 10.7), (2.5, y + 11.1)], 0x8A5533, 12)
        globe = [(2.4, y + 11.8), (4.4, y + 13.6), (5.0, y + 15.8), (4.3, y + 18.2), (2.6, y + 20), (1.4, y + 21.4)]
        s.part("GLOBE", anim="Pulse", effect="Glow").lathe([(r * 0.95, q) for r, q in globe], (0x86AE58, GLOW_GREEN, 0xB2CC78, 0xBFD492, 0xBFD492), 14)
        for k in range(6):
            a = k * math.pi / 3
            for (r0, h0), (r1, h1) in zip(globe, globe[1:]):
                still.beam((r0 * math.cos(a), h0, r0 * math.sin(a)), (r1 * math.cos(a), h1, r1 * math.sin(a)), 0.32, 0x8A5533, 4)
        still.ring((0, y + 15.8, 0), 5.05, 0.34, 0x8A5533, 14)
        still.lathe([(2.3, y + 11.5), (2.6, y + 11.7), (2.3, y + 12.1)], 0x8A5533, 10)
        still.lathe([(1.5, y + 21.2), (1.75, y + 21.6), (1.2, y + 22.2), (1.0, y + 23.4)], COPPER, 10)
        pipe = [(0, y + 22.6, 0), (1.2, y + 23.6, 0.3), (4.2, y + 24.2, 1.0), (7.4, y + 23.2, 2.1), (10.2, y + 20.4, 3), (11.6, y + 17, 3.5), (12.4, y + 13, 4), (12.6, y + 9.5, 4.8), (13, y + 6, 6), (14.0, DECK + 26, 8), (14.8, DECK + 19, 10.4), (16.2, DECK + 14.4, 15)]
        bough(still, pipe, [0.7] * 12, (COPPER, 0xBB7C49), 8, 2, 0)
        for k in (3, 6, 9):
            a, b = np.array(pipe[k]), np.array(pipe[k + 1])
            still.beam(a, a + (b - a) * 0.22, 2.0, 0x8A5533, 9)
        for k in range(5):
            still.ring((12.35 + k * 0.08, y + 12.6 - k * 1.55, 4.1 + k * 0.38), 2.4, 0.62, COPPER if k % 2 else 0xBB7C49, 12)
        still.beam((-4.6, y + 7.4, 1.2), (-6.4, y + 9.4, 1.6), 0.9, COPPER, 8)
        s.hang("RW_STILL_VENT", (-6.4, y + 9.2, 1.6))
        for k in range(3):  # a stay from the still to the thatch
            a = 1.1 + k * 2.1
            still.beam((5.6 * math.cos(a), y + 7, 5.6 * math.sin(a)), (9.4 * math.cos(a), y - 5.4, 9.4 * math.sin(a)), 0.3, OAK_DARK, 5)
        with s.at(0, DECK, 13.4):  # the porch box and its hood
            s.box((0, 5.8, 0.4), (10.6, 11.6, 3.6), REED_DARK)
            for e in (-1, 1):
                with s.at(e * 4.6, 0, 2.2):
                    reedwall(s, 1.6, 11.4)
                s.beam((e * 5.4, 0, 2.3), (e * 5.4, 11.8, 2.3), 0.9, OAK, 7)
            with s.at(0, 12.7, 3.9, 90):
                s.hull([(x, h, z) for x in (-3.4, 6.0) for h, z in ((-1.5, -5.8), (-1.5, 5.8), (3.0, 0))], INNER)
                for e in (-1, 1):
                    slope(s, (3.9, 0), (-1.9, e * 7.0), (-4, 6.4), 3, 9, (STRAW, OLD, STRAW), 0.7, 50 + e, 0.7)
                s.beam((-4.4, 4.2, 0), (6.8, 4.2, 0), 0.9, REED_DARK, 7)
            with s.at(0, 0, 2.4):
                doorway(s, "RW_DOOR_WREATH", 5.4)
        for a in (-66, 66, 118, 180, 242):
            with s.at(0, DECK + 4.4, 0, a), s.at(0, 0, 15.2):
                pane(s, 4.2, 4.6, abs(a) != 66)
    jars = (GLOW_GREEN, CLOTH, COPPER, 0x5FA39C, GLOW, RUST)
    for x in (7, 15):  # jar shelves right of the door
        s.box((x, DECK + 4.6, 11.4), (0.7, 9.2, 2.2), OAK)
    for j in range(2):
        s.box((11, DECK + 1.2 + j * 4, 11.4), (8.6, 0.45, 2.7), PLANK_PALE)
    s.box((11, DECK + 9.3, 11.4), (9.4, 0.4, 3.0), OAK)
    s.hang("RW_CAULDRON", (-11.2, DECK, 12.2), 20)  # and the cauldron's hearth on its left
    for k in range(5):
        jar(s, (-14.8 + 0.4 * (k % 2), DECK, 8.2 + 1.1 * k), 0.75 + 0.2 * (k % 3), jars[(k * 2 + 1) % 6])
    for k in range(7):  # firewood
        s.beam((-8.2 + 0.7 * (k % 4) + 0.35 * (k // 4), DECK + 0.35 + 0.6 * (k // 4), 7.3), (-8.2 + 0.7 * (k % 4) + 0.35 * (k // 4), DECK + 0.35 + 0.6 * (k // 4), 9.6), 0.66, OAK if k % 2 else PLANK, 6)
    for e in (-1, 1):
        post(s, e * 16, PORCH - 1, 11, 1.05)
        s.beam((e * 16.8, DECK + 10.6, PORCH - 1.2), (e * 5.8, DECK + 10.6, PORCH - 1.2), 0.65, OAK, 6)
        s.beam((e * 16, DECK + 7.6, PORCH - 1.1), (e * 13.4, DECK + 10.4, PORCH - 1.2), 0.5, OAK, 5)
        s.beam((e * 5.8, DECK + 10.6, PORCH - 1.4), (e * 5.6, DECK + 11.2, 8.8), 0.55, OAK, 6)
        for i in range(4):  # drying herbs
            s.hang(("RW_HERBS_SAGE", "RW_HERBS_HEATHER")[i % 2], (e * (7.4 + i * 2.0), DECK + 10.5, PORCH - 1.2), i * 50, 0.95 + 0.12 * (i % 3))
        rail(s, (e * 16.6, DECK, 7), (e * 16.6, DECK, PORCH - 1))
    # Mortar and pestle on the right post, a painted board swinging from the left one
    s.lathe([(1, 0), (1.35, 0.35), (0.8, 1), (1.9, 2.5), (2.15, 3.6), (1.8, 3.6), (1.4, 2.6)], (COPPER, COPPER, 0xBB7C49, COPPER, OAK_DARK, OAK_DARK), 12, (16, DECK + 11, PORCH - 1))
    s.beam((15.6, DECK + 13.4, PORCH - 1), (18.4, DECK + 17.4, PORCH - 1), 0.85, PLANK_PALE, 7)
    s.beam((-16, DECK + 10.7, PORCH - 1), (-16, DECK + 10.9, PORCH + 4), 0.6, OAK, 6)
    s.beam((-16, DECK + 8.4, PORCH - 1), (-16, DECK + 10.7, PORCH + 1.6), 0.4, OAK, 5)
    s.hang("RW_APOTHECARY_SIGN", (-16, DECK + 10.5, PORCH + 2.2), 90)
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp", emit=(15, DECK + 6.5, 1))
    return s


def sign():
    """Painted board, a leaf on both faces, hanging from the origin and facing +Z."""
    s = Piece()
    for e in (-1, 1):
        s.beam((e * 1.2, 0, 0), (e * 1.2, -1.0, 0), 0.14, IRON, 4)
    s.hull([(x, y, z) for x, y in ((-1.9, -1.0), (1.9, -1.0), (2.1, -2.6), (1.3, -4.0), (0, -4.6), (-1.3, -4.0), (-2.1, -2.6)) for z in (-0.17, 0.17)], PLANK)
    for a, b in zip(((-1.9, -1.0), (1.9, -1.0), (2.1, -2.6), (1.3, -4.0), (0, -4.6), (-1.3, -4.0), (-2.1, -2.6)), ((1.9, -1.0), (2.1, -2.6), (1.3, -4.0), (0, -4.6), (-1.3, -4.0), (-2.1, -2.6), (-1.9, -1.0))):
        s.beam((*a, 0), (*b, 0), 0.5, OAK_DARK, 5)
    for z in (-0.24, 0.24):
        for e, y in ((-1, -2.4), (1, -2.0), (0, -1.6)):
            s.hull([(0, y - 1.0, z), (e * 0.55 + 0.32, y - 0.35, z), (e * 0.55 - 0.32, y - 0.25, z), (e * 1.1, y + 0.25, z), (e * 0.5, y - 0.3, z * 1.4)], GLOW_GREEN if e else LEAF)
        s.beam((0, -3.9, z), (0, -1.8, z), 0.18, GLOW_GREEN, 3)
    return s


def vent():
    """Copper whistle on the still, always steaming."""
    s = Piece()
    s.lathe([(0.55, 0), (0.6, 0.9), (0.95, 1.3), (0.9, 2.1), (0.6, 2.2), (0.55, 1.5)], (COPPER, 0xBB7C49, COPPER, 0x8A5533, DARK), 10)
    s.lathe([(0.12, 2.6), (1.05, 2.75), (0.2, 3.4)], (0x8A5533, COPPER), 10)
    s.beam((0, 1.4, 0), (0, 2.8, 0), 0.2, 0x8A5533, 4)
    return s


# ---------------------------------------------------------------- the lantern
def tripod():
    """The Fen Lantern's three bog-oak trunks, bound where they cross. The lantern hangs from (0, 72, 0)."""
    s = Host()
    apex = np.array((0, 74.0, 0))
    bark = (OAK, OAK_DARK, OAK, 0x6A5445, OAK_DARK)
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 6
        foot = np.array((27 * math.cos(a), 0, 27 * math.sin(a)))
        side = np.array((-math.sin(a), 0, math.cos(a)))
        path = [foot * 1.1 + (0, -14, 0), foot * 1.02 + (0, -1, 0), foot * 0.95 + (0, 6, 0) + side * 0.5, foot * 0.72 + (0, 24, 0) + side * 1.6, foot * 0.53 + (0, 38, 0) + side * 0.4, foot * 0.36 + (0, 52, 0) - side * 1.2,
                foot * 0.16 + (0, 65, 0) + side * 0.3, apex + side * 1.4, apex + (0, 13, 0) - foot * 0.2 + side * 2, apex + (0, 19, 0) - foot * 0.33 + side * 1.2, apex + (0, 26, 0) - foot * 0.52 + side * 1]
        bough(s, path, [4.6, 4.5, 3.7, 3.1, 2.8, 2.6, 2.4, 2.1, 1.5, 1.0, 0.25], bark, 11, k, 0.13)
        for i, reach, up in ((8, 9, 6), (9, 6, 6.5), (7, 7, 4)):  # broken side branches
            out = -foot / 27 * 0.7 + side * (0.6 if i != 9 else -0.8)
            bough(s, [path[i], path[i] + out * reach * 0.55 + (0, up * 0.35, 0), path[i] + out * reach + (0, up, 0)], [0.95, 0.7, 0.15], bark, 6, i + k, 0.1)
        for j in range(5):  # roots
            b = a + (j - 2) * 0.78
            u, r = np.array((math.cos(b), 0, math.sin(b))), 7.5 + 2.6 * (j * 2 % 3)
            bough(s, [foot + (0, 5.5, 0) + u * 1.6, foot + u * 4.2 + (0, 1.9, 0), foot + u * r * 0.8 + (0, 0.1, 0), foot + u * r + (0, -3.5, 0)], [1.5, 1.35, 1.0, 0.5], bark, 7, j + k * 5, 0.12)
        def on(y, path=path):  # the middle of the trunk at a height
            return np.array([np.interp(y, [q[1] for q in path[:8]], [q[i] for q in path[:8]]) for i in range(3)])
        for y in (12.6, 13.9, 15.2, 30.4, 31.6):  # rope wound round it, square to its lean
            c, d = on(y), on(y + 1) - on(y)
            s.beam(c - d * 0.5, c + d * 0.5, 8.0 if y < 20 else 6.9, ROPE if y != 13.9 else 0xA38E5E, 11)
        for j in range(4):  # moss up the wet side
            s.rock(on(1.5 + j * 2.1) + np.array((math.cos(a + 2.2 + j * 0.3), 0, math.sin(a + 2.2 + j * 0.3))) * (3.6 - 0.1 * j), (2.6 - 0.3 * j, 3.4, 2.6), (0x5E6E46, 0x6A7A48, 0x718048)[j % 3], j + k, 14)
        for j in range(3):  # shelf fungus
            q = on(20 + j * 3.4) - side * 2.6
            s.cylinder(tuple(q), 1.5 - 0.25 * j, 0.45, 0xA9794C, 9, 1.0)
        for j in range(17 if k == 0 else 0):  # the keeper's way up
            c = on(6 + j * 2.6)
            s.beam(c - side * (4.6 - 0.09 * j), c + side * (4.9 - 0.09 * j + 0.3 * (j % 2)), 0.5, PLANK_PALE if j % 2 else PLANK, 6)
    for y, r in ((68.2, 3.9), (69.7, 3.6), (71.2, 3.4), (72.6, 3.3)):
        s.ring((0, y, 0), r, 1.5, ROPE if y != 69.7 else 0xA38E5E, 14, wide=1.5)
    s.beam((0, 74, 0), (0, 70.6, 0), 1.3, ROPE, 8)
    s.hang("RW_FEN_LANTERN_CAGE", (0, 72, 0))
    return s


def lantern_cage():
    """The great lantern, hanging from the origin: a woven cage open round its middle, so the fire in its bowl shows."""
    s, off = Host(), 72.0
    prof = [(3.6, 24), (8.4, 27.4), (11.0, 32), (11.7, 37.5), (11.0, 43), (8.4, 49), (3.9, 54.4)]
    prof = [(r, y - off) for r, y in prof]
    s.beam((0, 0, 0), (0, 58 - off, 0), 0.85, ROPE, 8)
    for y in (-3, -7, -11):
        s.beam((0, y, 0), (0, y - 0.9, 0), 1.25, 0xA38E5E, 8)
    n = 16
    for k in range(n):
        a = 2 * math.pi * k / n
        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            s.beam((r0 * math.cos(a), y0, r0 * math.sin(a)), (r1 * math.cos(a), y1, r1 * math.sin(a)), 0.78 if k % 2 else 0.6, OAK if k % 2 else REED_DARK, 5)
    rs, ys = [p[0] for p in prof], [p[1] for p in prof]
    for y, t in ((-44.6, 1.1), (-39.8, 0.8), (-34.5, 0.95), (-29, 0.8), (-23, 1.1)):
        s.ring((0, y, 0), float(np.interp(y, ys, rs)) + 0.25, t, REED_DARK if t < 1 else OAK, n, wide=t)
    for band, (y0, y1) in enumerate(((-47.8, -44.7), (-23, -17.8))):  # woven collars, top and bottom
        for k in range(n):
            for j in range(3):
                q0, q1 = y0 + (y1 - y0) * j / 3 + 0.1, y0 + (y1 - y0) * (j + 1) / 3 - 0.1
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                d = 0.3 if (j + k) % 2 else -0.3
                r0, r1 = float(np.interp(q0, ys, rs)) + d, float(np.interp(q1, ys, rs)) + d
                s.hull([(r * math.cos(b), y, r * math.sin(b)) for r, y in ((r0, q0), (r1, q1), (r0 - 0.35, q0), (r1 - 0.35, q1)) for b in (a0, a1)], (REED, THATCH_DARK, REED_DARK)[(j + k) % 3])
    thatch(s, 9.8, 8.4, 53.4 - off, 4, 26, (STRAW, OLD), tip=0.12, rag=1.0, seed=33, rafters=False, thick=0.7)
    # Bowl on four chains
    s.lathe([(1.2, -42.6), (4.2, -41.2), (5.6, -38.9), (5.9, -38.4), (5.2, -38.4), (4.6, -39.6)], (COPPER, 0xBB7C49, COPPER, 0x8A5533, DARK), 14)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        s.beam((5.6 * math.cos(a), -38.6, 5.6 * math.sin(a)), (9.6 * math.cos(a), -24.6, 9.6 * math.sin(a)), 0.32, IRON, 5)
    s.lathe([(0.3, -58.4), (1.5, -55), (3.0, -50.4), (3.9, -47.4)], (CLOTH, THATCH_DARK, OAK), 12)
    s.lathe([(1.75, -54.6), (1.9, -54.1), (1.8, -53.6)], ROPE, 10)
    p = s.part("PANES", anim="Pulse", effect="Glow", emit=(0, -35, 0))  # oiled reed paper in every other bay
    for k in range(0, n, 2):
        a0, a1 = 2 * math.pi * (k + 0.06) / n, 2 * math.pi * (k + 0.94) / n
        for y0, y1 in ((-39.6, -34.7), (-34.3, -29.2), (-28.8, -23.4)):
            r0, r1 = float(np.interp(y0, ys, rs)) - 0.2, float(np.interp(y1, ys, rs)) - 0.2
            p.hull([(r * math.cos(b), y, r * math.sin(b)) for r, y in ((r0, y0), (r1, y1), (r0 - 0.25, y0), (r1 - 0.25, y1)) for b in (a0, a1)], 0xE2C983)
    f = s.part("FLAME_GLOW", anim="Flicker", effect="Fire", pivot=(0, -38.8, 0), emit=(0, -34, 0))
    for k in range(6):
        a, d = k * 1.05, 2.3 + 0.7 * (k % 2)
        flame(f, (d * math.cos(a), -39, d * math.sin(a)), 1.55, 7.6 + 2.6 * (k * 2 % 3), (0xE6A23C, 0xD9B84A)[k % 2], (0.9 * math.cos(a + 1), 0.9 * math.sin(a + 1)), 8, k)
    h = s.part("HEART_GLOW", anim="Flicker", pivot=(0, -38.8, 0))
    flame(h, (0, -39, 0), 2.5, 15.4, GLOW_GREEN, (0.8, -0.6), 9)
    flame(h, (0.9, -39, -0.6), 1.5, 12, 0xD8D98A, (2.6, -1.5), 8, 1)
    c = s.part("COALS_GLOW", anim="Flicker", effect="Embers", emit=(0, -37.5, 0))
    for k in range(13):
        a, d = k * 2.4, 1.25 * math.sqrt(k)
        c.rock((d * math.cos(a), -38.7, d * math.sin(a)), (1.7, 1.3, 1.5), (0xD8602B, 0xE8812F)[k % 2], k, 10)
    t = s.part("RIBBONS", anim="Sway", pivot=(0, -47.5, 0))
    for k in range(8):
        a = 2 * math.pi * k / 8
        cloth_strip(t, (3.7 * math.cos(a), -47.3, 3.7 * math.sin(a)), (0.5 * math.sin(a), 0, -0.5 * math.cos(a)), 7 + 3.2 * (k * 3 % 4) / 1.5, 1, (CLOTH, RUST, DOOR, THATCH)[k % 4], 0.35, 0.06)
    return s


# ---------------------------------------------------------------- the walk, square and water
def walk(open_side):
    """One segment of the ring walk; +Z is the square. open_side carries the steps, the others a rail."""
    s, a, n = Host(), math.radians(STEP / 2), 10

    def p(r, t, y):
        return r * math.sin(t), y, RING - r * math.cos(t)
    for k in range(n):
        t0, t1 = -a + 2 * a * k / n + 0.0011, -a + 2 * a * (k + 1) / n - 0.0011
        wob = 0.25 * (k % 3)
        s.hull([p(r, t, y) for t in (t0, t1) for r in (RING - HALF + wob * 0.6, RING + HALF - 0.1 - 0.12 * (k * 2 % 3)) for y in (DECK - 0.75 - 0.05 * (k % 2), DECK - 0.05 * (k % 2))], (PLANK, PLANK_PALE, 0x77604A, PLANK, OAK)[k * 3 % 5])
    for r in (RING - 3.4, RING + 3.4):
        s.beam(p(r, -a, DECK - 1.35), p(r, a, DECK - 1.35), 1.05, OAK_DARK, 7)
        for t in ((-0.62 * a, 0.62 * a) if r < RING else (0,)):
            c = lambda y: np.array(p(r + 0.05 * (DECK - y), t, y))  # noqa: B023, E731
            s.beam(c(-9), c(DECK - 0.9), 1.15, OAK, 7)
            s.beam(c(-1.4), c(0.7), 1.32, 0x5C6B42, 7)
            s.beam(c(DECK - 2.5), c(DECK - 1.8), 1.4, ROPE, 7)
    s.beam(p(RING - 3.4, -0.6 * a, 1.6), p(RING + 3.4, 0, DECK - 1.8), 0.5, OAK, 5)
    if open_side:
        steps(s, HALF - 0.4, 9)
        for e in (-1, 1):
            q = np.array((e * 5.6, DECK, HALF - 0.9))
            s.beam(q - (0, 1, 0), q + (e * 0.12, 8.6, 0), 0.9, OAK, 7)
            s.beam(q + (0, 3.0, 0), q + (0, 3.7, 0), 1.2, ROPE, 7)
            s.beam(q + (0, 8, -0.4), q + (0, 8.15, 2.0), 0.5, OAK, 6)
            s.beam(q + (0, 6.4, 0.1), q + (0, 8.0, 1.4), 0.36, OAK_DARK, 5)
            gourd(s, tuple(q + (0, 8.0, 1.5)), 0.8, 0.8)
            foot = np.array((e * 5.4, 0, HALF + 9.2))  # hand rope down the steps
            s.beam(foot - (0, 1.5, 0), foot + (0, 3.4, 0), 0.6, OAK_DARK, 6)
            rope(s, q + (0, 3.4, 0), foot + (0, 3.1, 0), 0.5, 0.24, 5)
    else:
        b = a * 0.94
        rail(s, p(RING - HALF + 0.5, -b, DECK), p(RING - HALF + 0.5, b, DECK), 3)
    return s


def plaza():
    """Corduroy floor: split logs laid across the square, held in by a kerb of half-sunk ones."""
    s, r, rng = Piece(), 44.0, np.random.default_rng(11)
    s.lathe([(r + 1.6, -3), (r + 0.6, 0.12), (r - 0.4, 0.25)], MUD, 36)
    z, tones = -r + 1.6, (PLANK, PLANK_PALE, 0x7B6248, 0x90755A, 0x6E5B45)
    while z < r - 1.6:
        w = rng.uniform(2.5, 3.4)
        half = math.sqrt(max(0, (r - 0.6) ** 2 - max(abs(z), abs(z + w)) ** 2))
        x = -half
        while x < half - 3:
            run = min(rng.uniform(12, 27), half - x)
            if half - (x + run) < 6:
                run = half - x
            top, tone = rng.uniform(0.44, 0.58), tones[rng.integers(5)]
            s.hull([(x + e, y, z + q) for e in (0.1, run - 0.1) for q, y in ((0.08, 0), (w - 0.08, 0), (0.3, top * 0.72), (w - 0.3, top * 0.72), (w * 0.34, top), (w * 0.68, top))], tone)
            if run > 14 and rng.uniform() < 0.45:  # pegs
                for e in (0.9, run - 0.9):
                    s.box((x + e, top + 0.02, z + w * 0.5), (0.34, 0.1, 0.34), OAK_DARK, yaw=20)
            x += run
        z += w
    n = 30
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n + 0.012, 2 * math.pi * (k + 1) / n - 0.012
        s.beam(((r + 0.5) * math.cos(a0), 0.2, (r + 0.5) * math.sin(a0)), ((r + 0.5) * math.cos(a1), 0.2, (r + 0.5) * math.sin(a1)), 1.15 + 0.15 * (k % 3), OAK if k % 3 else 0x6A5445, 7)
    return s


def pool(seed, w, d):
    """Rim of mud, moss and stones. The water in it is its own mesh, and so are the lilies."""
    r, s = np.random.default_rng(seed), Host()
    n = 26
    a = np.arange(n) * 2 * math.pi / n
    k = 1 + 0.09 * np.sin(a * 2 + seed) + 0.07 * np.sin(a * 3 + seed * 2) + r.uniform(-0.03, 0.03, n)

    def ring(f, y, extra=0.0, rough=0.0):
        return [((w / 2 * f * k[i] + extra) * math.cos(t), y + (rough * (r.uniform(-1, 1) if rough else 0)), (d / 2 * f * k[i] + extra) * math.sin(t)) for i, t in enumerate(a)]
    loft(s, [ring(1, -1.6, 3.6), ring(1, 0.1, 2.8, 0.08), ring(1, 0.82, 1.2, 0.16), ring(0.985, 0.72, 0, 0.1), ring(0.95, -0.4), ring(0.94, -1.6)],
         lambda i, j: (MUD, MOSS if (j * 7 + seed) % 5 > 1 else 0x6A7A45, MOSSY[1] if (j * 3 + seed) % 4 else MUD, 0x453F33, 0x3A352B, MUD)[i], True)
    for i in range(9):
        t = r.uniform(0, 6.28)
        c = np.array(((w / 2 * np.interp(t, a, k) + r.uniform(-0.2, 1.6)) * math.cos(t), 0.6, (d / 2 * np.interp(t, a, k) + r.uniform(-0.2, 1.6)) * math.sin(t)))
        q = r.uniform(1.2, 2.7)
        s.rock(c, (q * 1.3, q * 0.8, q), (STONE, STONE_DARK, 0x7B8374, MOSS)[i % 4], seed * 10 + i, 15)
    for i in range(7):  # sedge on the bank
        t = 0.5 + i * 0.93
        x, z = (w / 2 * np.interp(t % 6.28, a, k) + 1.3) * math.cos(t), (d / 2 * np.interp(t % 6.28, a, k) + 1.3) * math.sin(t)
        for j in range(6):
            b = j * 1.05 + i
            s.hull([(x + 0.3 * math.cos(b + e), 0.3, z + 0.3 * math.sin(b + e)) for e in (0, 2.1, 4.2)] + [(x + 1.35 * math.cos(b), 1.9 + 0.7 * math.sin(j * 2.2 + i), z + 1.35 * math.sin(b))], (0x7F9C4E, 0x93A152, 0x68894A)[j % 3])
    rows = [ring(f, y) for f, y in ((0.97, -1.2), (0.97, 0.36), (0.7, 0.39), (0.36, 0.41), (0.04, 0.42))]
    tone = lambda i, j: ((0x3A7476, 0x3A7476, 0x35696D, 0x2F5F66)[i], (0x427E7E, 0x427E7E, 0x3A7374, 0x33666B)[i])[(j * 5 + i) % 3 == 0]  # noqa: E731
    loft(s.part("WATER", effect="Water", emit=(0, 0.42, 0)), rows, tone)
    for i in range(3 if w > 30 else 2):
        t, q = 1.2 + i * 2.2 + seed, 0.5
        s.hang("RW_LILIES", (w / 2 * q * math.cos(t), 0.4, d / 2 * q * math.sin(t)), i * 100 + seed * 9, 1.0 - 0.15 * i)
    return s


def lilies():
    """Three notched pads and a flower, riding the water at y = 0."""
    s, r = Piece(), np.random.default_rng(6)
    for k, (x, z, w) in enumerate(((0, 0, 1.9), (2.9, 1.1, 1.4), (-0.6, 2.9, 1.25))):
        cut = r.uniform(0, 6.3)
        rim = [(x + math.cos(cut + b) * w, z + math.sin(cut + b) * w) for b in np.linspace(0.28, 6.0, 9)]
        n = 10
        top = [(x, 0.13, z)] + [(p, 0.22 + 0.06 * (j % 2), q) for j, (p, q) in enumerate(rim)]
        low = [(x, -0.12, z)] + [(p, 0.03, q) for p, q in rim]
        faces = [(0, j, j + 1) for j in range(1, n - 1)] + [(n, n + j, n + j + 1) for j in range(1, n - 1)] + [(j, j + 1, n + j + 1, n + j) for j in range(1, n - 1)] + [(0, 1, n + 1, n), (0, n - 1, 2 * n - 1, n)]
        s.solid(top + low, faces, [(0x5E9A55, 0x558F50, 0x6AA35A)[(j // 2 + k) % 3] for j in range(n - 2)] + [0x3F6B45] * (len(faces) - n + 2))
    for layer, (n, q, h) in enumerate(((6, 0.95, 0.75), (5, 0.6, 1.1))):
        for j in range(n):
            b = j * 2 * math.pi / n + layer * 0.4
            u, v, c = np.array((math.cos(b), 0, math.sin(b))), np.array((-math.sin(b), 0, math.cos(b))), np.array((0.5, 0.2, 0.2))
            s.hull([c, c + u * q * 0.62 + v * 0.27 + (0, h * 0.45, 0), c + u * q * 0.62 - v * 0.27 + (0, h * 0.45, 0), c + u * q * 0.8 + (0, h * 0.4, 0), c + u * q + (0, h, 0)], (0xBF8AA6, 0xCB9DB4)[layer])
    return s.rock((0.5, 0.75, 0.2), (0.5, 0.6, 0.5), GLOW, 2, 10)


def reeds(seed=4):
    """Thick clump of bulrushes: bent blades, seed heads on stalks. Rocks in the wind about its foot."""
    r, s = np.random.default_rng(seed), Piece()
    for k in range(21):
        t, q = r.uniform(0, 6.28), 3.5 * math.sqrt(r.uniform())
        x, z, h = q * math.cos(t), q * math.sin(t) * 0.72, r.uniform(4.2, 8.6) * (1 - q * 0.07)
        out = np.array((math.cos(t), 0, math.sin(t))) * r.uniform(0.4, 1.5) + (0.7, 0, 0.3)
        c = (MOSS, 0x97A358, 0x6C8E48, 0x87984F)[k % 4]
        if k % 5:  # a blade: broad below, bent over at the tip
            b = t + r.uniform(-1, 1)
            w, f = np.array((math.sin(b), 0, -math.cos(b))) * 0.36, np.array((math.cos(b), 0, math.sin(b))) * 0.12
            p0, p1, p2 = np.array((x, -0.8, z)), np.array((x, h * 0.6, z)) + out * 0.35, np.array((x, h, z)) + out * (1.0 + 0.7 * (k % 3 == 0)) - (0, 0.8 * (k % 3 == 0), 0)
            s.solid([p0 - w, p0 + w, p0 + f * 2, p1 - w * 0.9, p1 + w * 0.9, p1 + f * 2, p2], [(0, 1, 2), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)], c)
        else:
            tip = np.array((x, h + 1.2, z)) + out * 0.7
            s.beam((x, -0.6, z), tip, 0.2, 0x7E9150, 3)
            along = tip - (x, -0.6, z)
            along /= np.linalg.norm(along)
            p = tip - along * 2.1
            s.beam(p, p + along * 1.7, 0.66, (0x5E3F2D, 0x6F4A33)[k % 2], 6)
    return s


def punt():
    """Flat fenland boat afloat, its keel at the origin."""
    s = Host()
    s.boat(22, 5.4, 2.2, (DOOR, PLANK, OAK), PLANK_PALE, rise=1.25, stern=0.7)
    for k in range(6):  # floor boards
        s.box((-7 + 2.7 * k, 0.62, 0), (2.5, 0.2, 2.9 if k < 5 else 2.0), PLANK if k % 2 else 0x77604A)
    for x in (-6.4, 0.6, 6):
        s.box((x, 1.75, 0), (1.3, 0.32, 4.5 if x < 5 else 3.4), PLANK_PALE)
        for e in (-1, 1):
            s.box((x, 1.2, e * (2.0 if x < 5 else 1.4)), (0.4, 1.0, 0.35), OAK)
    s.beam((-10.4, 2.7, 1.5), (11.6, 3.5, -0.9), 0.32, PLANK_PALE, 6)
    s.beam((11.4, 3.5, -0.9), (12.4, 3.53, -0.95), 0.5, IRON, 5)
    for k in range(3):
        s.ring((3.4, 0.9 + 0.26 * k, 0.4), 0.95 - 0.1 * k, 0.3, ROPE, 10)
    basket(s, (-3.2, 0.7, -0.6), 1.1, 1.6, 0x8E9690)
    s.lathe([(0.9, 0), (1.05, 0.9), (0.5, 2.6), (0.22, 3.0)], (REED, REED_DARK, REED), 9, (-2.2, 0.75, 1.3))
    s.beam((-10.2, 2.0, 0), (-10.6, 6.6, 0), 0.34, OAK, 6)
    s.beam((-10.6, 6.4, 0), (-8.9, 6.8, 0), 0.26, OAK, 5)
    s.hang("RW_GOURD", (-9.1, 6.75, 0), scale=0.7)
    return s


def eel_rack():
    """Pole on crossed legs, four woven traps drying on it."""
    s = Host()
    for x in (-6.4, 6.4):
        for e in (-1, 1):
            s.beam((x - e * 1.5, -1.4, e * 0.9), (x + e * 0.35, 8.4, -e * 0.15), 0.62, OAK if e > 0 else OAK_DARK, 7)
        s.beam((x - 0.05, 7.0, 0), (x + 0.05, 7.9, 0), 1.35, ROPE, 7)
    s.beam((-8, 7.75, 0), (8, 7.6, 0), 0.62, OAK, 7)
    for k in range(4):
        x = -4.6 + 3.05 * k
        s.beam((x - 0.2, 7.68, 0), (x + 0.2, 7.68, 0), 0.8, ROPE, 7)
        s.hang("RW_EEL_TRAP", (x, 7.5, 0), 70 * k, 1.0 if k % 2 else 0.9)
    s.barrel((9.3, -0.3, 1.6), 1.5, 3.6, PLANK, IRON, 10)
    basket(s, (-3.4, 0, 1.8), 1.2, 1.3, 0x6E7A72)
    stool(s, (0.6, 0, 2.3))
    return s


def lamp():
    """Bent bog-oak pole with a hooked end and a gourd light."""
    s = Host()
    s.rock((0, 0, 0), (3.4, 2.4, 3.2), STONE, 2, 18).rock((1.6, 0, 0.9), (2.0, 1.5, 1.8), STONE_DARK, 3, 15).rock((-1.3, 0.1, 1.0), (1.9, 1.3, 1.9), MOSS, 4, 13)
    pts = [(0, -1.4, 0), (-0.45, 3, -0.2), (-0.4, 7, -0.25), (0.05, 10.4, 0.2), (0.5, 12.8, 1.3), (0.65, 13.9, 2.8), (0.62, 13.6, 4.1), (0.6, 13.0, 4.5)]
    bough(s, pts, [0.62, 0.56, 0.5, 0.46, 0.4, 0.33, 0.25, 0.12], (OAK, 0x6A5445, OAK_DARK), 8, 5, 0.09)
    bough(s, [pts[2], (-1.2, 8.4, -0.9), (-1.5, 9.8, -1.0)], [0.3, 0.22, 0.05], OAK, 5, 2)
    for y in (4.6, 5.1, 5.6):
        s.lathe([(0.66, y - 0.2), (0.7, y), (0.66, y + 0.2)], ROPE, 8, (-0.42, 0, -0.22))
    s.beam((0.62, 13.75, 3.4), (0.62, 13.3, 3.4), 0.5, ROPE, 6)
    s.hang("RW_GOURD", (0.62, 13.5, 3.4), scale=1.15)
    return s


def wattle():
    """Six studs of woven hazel fence."""
    s, r = Piece(), np.random.default_rng(8)
    for k in range(4):
        s.beam((-3 + 2 * k, -2.4, 0), (-3 + 2 * k + 0.15, 4.5 + 0.4 * (k * 2 % 3), 0.05), 0.5, OAK, 6)
    for j in range(7):
        y, tone = -0.3 + j * 0.6, (REED, REED_DARK, 0x9A8456)[j % 3]
        ends = r.uniform(0.1, 0.5, 2)
        pts = [(v, h, (0.34 if (j + k) % 2 else -0.34)) for k, (v, h) in enumerate(((-3 - ends[0], y), (-1, y + 0.05), (1, y - 0.04), (3 + ends[1], y)))]
        for u, v in zip(pts, pts[1:]):
            s.beam(u, v, 0.54, tone, 4)
    return s


def net():
    """Fishing net drying between two poles."""
    s = Host()
    for x in (-6, 6):
        s.beam((x, -1.8, 0), (x * 1.04, 9, 0.2), 0.6, OAK, 7)
        s.beam((x * 1.02, 7.6, 0.15), (x * 1.025, 8.3, 0.17), 0.95, ROPE, 7)
        s.rock((x + 0.5, 0, 0.5), (1.9, 1.3, 1.7), STONE, int(x) + 9, 13)
    s.beam((-7, 8.4, 0.2), (7, 8.5, 0.2), 0.42, PLANK, 6)
    p = s.part("CLOTH", anim="Sway", pivot=(0, 8.4, 0.2))

    def at(u, v):
        sag = 1.1 * (1 - (2 * u - 1) ** 2)
        return -5.6 + 11.2 * u, 8.3 - v * (5.6 + 0.5 * math.sin(u * 9)) - sag * (0.3 + v * 0.7), 0.2 + 0.5 * v * math.sin(u * 7) + 0.5 * v
    n, m = 7, 3
    for i in range(n + 1):  # diagonal mesh
        for d in (-1, 1):
            q = [(i + d * j, j) for j in range(m + 1) if 0 <= i + d * j <= n]
            for (a, b), (c, e) in zip(q, q[1:]):
                p.beam(at(a / n, b / m), at(c / n, e / m), 0.13, 0x8F9A78, 3)
    for v in (0, 1):
        for i in range(n):
            p.beam(at(i / n, v), at((i + 1) / n, v), 0.2, ROPE, 3)
    for i in range(0, n + 1, 2):
        p.rock(at(i / n, 1), (0.7, 0.7, 0.7), RUST if i % 4 else PLANK_PALE, i, 9)
    basket(s, (3.4, 0, 1.6), 1.1, 1.3, 0x6E7A72)
    return s


def washing():
    """A line of washing between two forked poles."""
    s = Host()
    for x in (-6.4, 6.4):
        s.beam((x * 1.03, -1.8, 0), (x, 7.6, 0), 0.5, OAK, 7)
        for e in (-1, 1):
            s.beam((x, 7.3, 0), (x, 8.4, e * 0.55), 0.32, OAK, 5)
    rope(s, (-6.4, 7.6, 0), (6.4, 7.6, 0), 0.55, 0.18, 6)
    p = s.part("CLOTH", anim="Sway", pivot=(0, 7.2, 0))
    for x, w, d, c, b in ((-4.9, 2.4, 3.6, 0xB9AC88, None), (-1.9, 1.5, 2.2, CLOTH, None), (0.3, 2.8, 4.0, DOOR, 0xCDBB8C), (3.8, 1.5, 2.6, RUST, None)):
        y = 7.52 - 0.55 * (1 - ((x + w / 2) / 6.4) ** 2)
        cloth_strip(p, (x, y, 0), (w, 0, 0), d, 4, c, 0.16, 0.06, band=b)
        for q in (x + 0.2, x + w - 0.2):
            p.box((q, y + 0.05, 0), (0.18, 0.5, 0.34), PLANK_PALE)
    basket(s, (-1.4, 0, 1.4), 1.2, 1.2, 0xB9AC88)
    return s


def drift_log():
    """Half-sunk trunk, mossed over. Mist lies along it."""
    s = Piece()
    bough(s, [(-7, -0.6, 0.4), (-3, 0.5, 0), (2, 0.7, 0.3), (6.5, 0.9, -0.3), (8.4, 1.2, -0.6)], [1.5, 1.45, 1.3, 1.1, 0.85], (0x6B6252, 0x575044, 0x766C5A), 8, 3, 0.12)
    s.cylinder((8.3, 1.18, -0.58), 0.62, 0.35, 0x9A8763, 9, 0.6, yaw=20, roll=-80)
    bough(s, [(3.4, 1.4, 0.4), (4.4, 3.0, 1.0), (4.2, 4.6, 1.3)], [0.5, 0.36, 0.08], 0x6B6252, 6, 4)
    bough(s, [(-2.4, 1.2, 0), (-3.6, 2.5, -1.2)], [0.42, 0.1], 0x575044, 6, 5)
    for x, z, w in ((-4.4, 0.3, 3.2), (-0.8, -0.3, 2.8), (2.0, 0.5, 2.2), (5.4, -0.2, 1.8)):
        s.rock((x, 1.25 + 0.05 * x, z), (w, 1.2, 1.9), MOSSY[int(abs(x)) % 3], int(x * 3) + 40, 14)
    for k in range(4):
        s.cylinder((-1.5 + 1.1 * k, 0.9 + 0.1 * (k % 2), 1.35), 0.75 - 0.1 * (k % 2), 0.28, 0xA9794C, 8, 0.5)
    return s


def fenlight():
    """Rotten stump with toadstools that shine at dusk; fireflies gather over it."""
    s = Host()
    bough(s, [(0, -2, 0), (0, 0.4, 0), (0.1, 2.0, 0), (0.3, 3.0, 0.1)], [2.6, 2.0, 1.5, 1.35], (0x6B6252, 0x575044, 0x766C5A), 8, 9, 0.13)
    s.cylinder((0.3, 2.75, 0.1), 1.0, 0.32, DARK, 10)
    for k in range(5):
        a = k * 1.3
        bough(s, [(1.3 * math.cos(a), 0.9, 1.3 * math.sin(a)), (2.9 * math.cos(a), 0.2, 2.9 * math.sin(a)), (4.0 * math.cos(a), -1, 4.0 * math.sin(a))], [0.7, 0.5, 0.2], 0x575044, 7, k, 0.1)
    s.rock((-1.0, 2.6, 0.7), (2.2, 1.2, 1.9), MOSS, 3, 14).rock((1.5, 0.7, -1.4), (2.4, 1.3, 2.0), 0x718D48, 4, 14)
    caps = s.part("CAPS_GLOW", anim="Pulse", effect="Motes", emit=(0, 4, 0))
    for x, y, z, k in ((1.7, 1.1, 1.2, 0.85), (2.5, 0.3, 1.9, 1.0), (0.4, 0.4, 2.6, 0.75), (-2.3, 0.3, 1.2, 0.9), (0.9, 2.9, 0.3, 0.7), (-0.2, 2.9, -0.5, 0.55)):
        s.beam((x, y - 0.5, z), (x + 0.08, y + 0.85 * k, z), 0.26 * k, 0xBFB48E, 7)
        caps.lathe([(0.62 * k, 0), (0.55 * k, 0.3 * k), (0.3 * k, 0.62 * k), (0.06 * k, 0.72 * k)], (0x9FC270, 0xB4CF82, 0xC6D898), 5, (x + 0.08, y + 0.8 * k, z))
    return s


def footing(seed):
    """What gathers round a leg: half-sunk stones, silt, sedge and a drowned branch, fading into the ground."""
    s, r = Piece(), np.random.default_rng(seed)
    n = 9
    rim = [(math.cos(a) * q, -1.6, math.sin(a) * q * 0.75) for a, q in zip(np.arange(n) * 2 * math.pi / n, r.uniform(2.9, 4.0, n))]
    loft(s, [rim, [(x * 0.96, 0.02, z * 0.96) for x, _, z in rim], [(x * 0.55, 0.42 + r.uniform(-0.1, 0.1), z * 0.55) for x, _, z in rim], [(x * 0.1, 0.62, z * 0.1) for x, _, z in rim]], lambda i, k: (0x4C7450, 0x4A6B4C, 0x57704A)[(i + k * 2) % 3])
    for k in range(4 + seed % 2):
        a, q = r.uniform(0, 6.3), r.uniform(0.9, 2.8)
        w = r.uniform(1.0, 2.2)
        s.rock((math.cos(a) * q, 0.35, math.sin(a) * q * 0.75), (w * 1.3, w * 0.85, w), (STONE, STONE_DARK, 0x7B8374, 0x5E6E50)[k % 4], seed * 9 + k, 13)
    for k in range(7):
        a, b = r.uniform(0, 6.3), k * 0.9
        x, z = math.cos(a) * 1.9, math.sin(a) * 1.4
        s.hull([(x + 0.22 * math.cos(b + e), -0.1, z + 0.22 * math.sin(b + e)) for e in (0, 2.1, 4.2)] + [(x + 1.0 * math.cos(b), r.uniform(1.4, 2.8), z + 1.0 * math.sin(b))], (0x7F9C4E, 0x93A152, 0x68894A)[k % 3])
    if seed % 2:
        bough(s, [(-3.2, 0.2, 1.0), (-0.6, 0.75, 1.5), (2.2, 0.5, 1.9), (3.6, 1.1, 2.2)], [0.42, 0.38, 0.28, 0.06], (0x766C5A, 0x6B6252), 7, seed, 0.1)
    return s


# ---------------------------------------------------------------- the grown town: platforms and their houses
# A house on a lot is a platform (the host: legs, deck, porch gear) that carries a body, a roof and its fittings, each a mesh used by
# several hosts, so neighbours differ by what they carry. Everything stands on the deck at DECK; lay() finds the floor height, sets
# flights of steps to the real ground and hangs rope bridges between decks that face each other.
BLACK, HOT, HOT2, BONE, BLADE = 0x3A3029, CLOTH, 0x8E3370, 0xCDBB8C, 0x6F7A78
REED_BLACK = (0x5F4B37, 0x54432F, 0x6A553C)
DECKS = {"S": (20, -12, 9), "M": (26, -14, 11), "L": (30, -16, 13), "X": (36, -17, 14), "G": (44, -18, 15)}  # width, back, front


def horn(s, at, out, up, r, color=BONE, curl=0.35, sides=5):
    """Curved spike growing out along `out` and hooking up."""
    at, out = np.array(at, float), np.array(out, float)
    bough(s, [at, at + out * 0.5 + (0, up * 0.12, 0), at + out * 0.92 + (0, up * 0.5, 0), at + out * (1 - curl) + (0, up, 0)], [r, r * 0.8, r * 0.5, 0.06], color, sides, 1, 0.02)


def platform(size, back=True):
    """Fat legs down to whatever ground there is, a deck of broad planks and horned corner posts at the front."""
    s, (w, z0, z1) = Host(), DECKS[size]
    s.size = size
    xs = np.linspace(-w / 2 + 1.7, w / 2 - 1.7, 2 if w < 24 else 3 if w < 40 else 4)
    for i, x in enumerate(xs):
        for j, z in enumerate((z0 + 1.6, (z0 + z1) / 2, z1 - 1.4)):
            k = i * 3 + j
            foot, top = np.array((x * 1.06, -17, z * 1.05)), np.array((x, DECK - 0.7, z))
            on = lambda y: foot + (top - foot) * (y + 17) / (DECK + 16.3)  # noqa: B023, E731
            s.beam(foot, top, 1.9, OAK if k % 2 else OAK_DARK, 6)
            s.beam(on(-2.5), on(0.6 + 0.6 * (k % 3)), 2.1, 0x4E5B3C, 6)
            s.beam(on(DECK - 3.2), on(DECK - 2.1), 2.35, ROPE, 6)
    for a, b in ((0, 1), (-1, -2)):  # one great cross brace under each end, and down the sides
        s.beam((xs[a], -1, z1 - 1.4), (xs[b], DECK - 1.8, z1 - 1.4), 0.85, OAK, 4)
        s.beam((xs[a], DECK - 1.8, z0 + 1.6), (xs[a], -1, (z0 + z1) / 2), 0.85, OAK_DARK, 4)
    n = round(w / 2.6)
    for k in range(n):
        x = -w / 2 + w / n * (k + 0.5)
        s.box((x, DECK - 0.5 - 0.06 * (k * 7 % 3 % 2), (z0 + z1) / 2 + 0.3 * (k * 5 % 3 - 1)), (w / n - 0.16, 1.0, z1 - z0 - 0.6 * (k * 3 % 3)), (PLANK, PLANK_PALE, 0x77604A, PLANK)[k * 5 % 4])
    for z in (z0 + 1.6, z1 - 1.4):
        s.beam((-w / 2 - 1.2, DECK - 1.7, z), (w / 2 + 1.2, DECK - 1.7, z), 1.6, BLACK, 6)
    for e in (-1, 1):  # corner posts with a bone spike
        x = e * (w / 2 - 0.9)
        s.beam((x, DECK - 1, z1 - 1), (x + e * 0.35, DECK + 4.6, z1 - 0.8), 1.25, OAK_DARK, 5)
        s.beam((x + e * 0.25, DECK + 3.1, z1 - 0.85), (x + e * 0.3, DECK + 3.9, z1 - 0.82), 1.6, HOT, 5)
        horn(s, (x + e * 0.35, DECK + 4.3, z1 - 0.8), (e * 1.5, 0, 0.6), 2.4, 0.5)
        if back:
            s.beam((x, DECK - 1, z1 - 7), (x, DECK + 3.6, z1 - 7), 0.95, OAK, 5)
    return s


def slit(s, w=2.8, h=3.8):
    """Pointed window in a heavy frame. Its light belongs to the building's PANES_GLOW."""
    p = [(-w / 2, 0), (w / 2, 0), (w * 0.62, h * 0.6), (0, h), (-w * 0.62, h * 0.6)]
    s.part("PANES_GLOW", anim="Flicker", effect="Lamp").hull([(x * 0.86, 0.2 + y * 0.9, z) for x, y in p for z in (0.25, 0.42)], GLOW)
    for a, b in zip(p, p[1:] + p[:1]):
        s.beam((*a, 0.4), (*b, 0.4), 0.8, BLACK, 4)
    s.beam((0, 0.1, 0.5), (0, h, 0.5), 0.34, BLACK, 4).box((0, h * 0.5, 0.5), (w, 0.32, 0.3), BLACK)


def portal(s, mesh="RW_DOOR_HOT", w=4.6, h=7.4):
    """Doorway of two leaning posts under a horned lintel; the leaf is its own mesh."""
    s.box((0, h / 2, 0.05), (w + 0.5, h + 0.2, 0.5), DARK)
    for e in (-1, 1):
        s.beam((e * (w / 2 + 1.1), -0.1, 0.6), (e * (w / 2 + 0.45), h + 0.6, 0.5), 1.35, BLACK, 5)
    s.hull([(x, y, z) for x, y in ((-w / 2 - 2.4, h + 1.9), (-w / 2 - 1.2, h + 0.2), (w / 2 + 1.2, h + 0.2), (w / 2 + 2.4, h + 1.9), (0, h + 2.3)) for z in (0, 1.3)], OAK)
    s.box((0, 0.15, 1.0), (w + 2.2, 0.35, 2.2), PLANK_PALE)
    s.hang(mesh, (-w / 2, 0.32, 0.6))


def cabin(w, d, h, door=0.0, seed=0, mesh="RW_DOOR_HOT", front=True, tone=(REED, 0xA98E5C, 0xBFA470), sides=(90, 270, 180)):
    """Walls on the deck, origin in the middle of the floor: reed panels between fat splayed posts, beam ends you can stand on."""
    s = Host()
    s.box((0, h / 2, 0), (w - 0.9, h, d - 0.9), INNER)
    for a in (0, *sides):
        long, q = (w, d / 2) if a % 180 == 0 else (d, w / 2)
        with s.at(0, 0, 0, a), s.at(0, 0, q - 0.35):
            reedwall(s, long - 0.6, h, tone, seed=seed + a, pitch=2.3)
            s.beam((-long / 2, 0.6, 0.5), (long / 2, 0.6, 0.5), 1.2, BLACK, 4)
            s.beam((-long / 2 - 1, h - 0.5, 0.5), (long / 2 + 1, h - 0.5, 0.5), 1.2, OAK, 4)
            if a:
                s.beam((-long / 2 + 0.6, 1.2, 0.55), (long / 2 - 0.6, h - 1, 0.55), 0.75, OAK_DARK, 4)
                if a != 180:  # two beam ends, a foothold up to the eaves
                    s.box((long * 0.28, 4.6, 1.3), (1.5, 1.2, 2.6), OAK, top=0.85).box((-long * 0.2, h - 1.6, 1.3), (1.5, 1.2, 2.6), OAK, top=0.85)
                with s.at(-long * 0.24 if a != 180 else 0, 3.6, 0.1):
                    slit(s)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * (w / 2 + 0.6), -0.4, z * (d / 2 + 0.5)), (x * (w / 2 - 0.1), h + 0.4, z * (d / 2 - 0.1)), 1.9, OAK_DARK if x * z > 0 else BLACK, 5)
            s.beam((x * (w / 2 - 0.2), h - 3, z * (d / 2)), (x * (w / 2 + 2.4), h + 0.4, z * (d / 2 + 2.2)), 0.9, OAK, 4)
    if front:
        with s.at(door, 0, d / 2):
            portal(s, mesh)
        for x in ((w / 2 + door) / 2 + 1.4, (door - w / 2) / 2 - 1.4):
            if abs(x - door) > 4.6 and abs(x) < w / 2 - 1.8:
                with s.at(x, 3.4, d / 2 - 0.25):
                    slit(s)
    return s


def spire(r, h, colors, seed, lean=(0, 0), curve=1.75, layers=4, sides=20, moss=(-0.6,), hook=HOT):
    """Swept roof, wide and low at the eaves and drawn out to a hooked point. Origin: middle of the wall tops."""
    s = Host()
    thatch(s, r, h, -1.6, layers, sides, colors, lean, curve, square=not np.isscalar(r), rods=False, rafters=False, seed=seed, thick=1.2, rag=1.2, moss=moss, tip=0.07)
    top = np.array((lean[0], h - 2.2, lean[1]))
    bough(s, [top - (0, 2.4, 0), top + (0, 1.2, 0), top + (0.3, 3.8, 0.8), top + (0.4, 5.2, 2.8), top + (0.3, 4.6, 4.2)], [1.5, 1.05, 0.7, 0.42, 0.08], BLACK, 6, seed, 0.05)
    s.lathe([(1.9, -0.9), (1.7, 0), (1.35, 0.8)], (hook, ROPE), 8, tuple(top - (0, 0.6, 0)))
    return s


def saddle(length, half, rise, colors, seed, up=4.0, courses=4, n=12, moss=(-0.6,), trim=HOT):
    """Long roof whose ridge and eaves sweep up at both ends, with crossed horns on the gables. Ridge along X, origin at the middle of the wall tops."""
    s = Host()
    x = np.linspace(-length / 2, length / 2, n)
    lift = up * (2 * x / length) ** 2
    ridge, eave = rise + lift, -2.2 + lift * 0.45
    inner = [[(q * 0.93, rr - 1.3, 0), (q * 0.93, e + 0.5, half - 0.7), (q * 0.93, e + 0.5, 0.7 - half)] for q, rr, e in zip(x[::2].tolist() + [x[-1]], ridge[::2].tolist() + [ridge[-1]], eave[::2].tolist() + [eave[-1]])]
    loft(s, inner, INNER)
    for e in (-1, 1):
        for k in range(courses):
            b, a = 1 - k / courses, max(0, 1 - (k + 1.2) / courses)
            on = lambda t, off=0.0: [(q, rr + (ee - rr) * t ** 0.86 + off, e * half * t) for q, rr, ee in zip(x, ridge, eave)]  # noqa: B023, E731
            o = np.array((0, half, e * rise)) / math.hypot(half, rise)
            skirt(s, [np.array(p) + o * (0.6 if k else 0) for p in on(b)], [np.array(p) + o * 0.1 for p in on(a)], [o] * n, colors[k % len(colors)], 1.1, 1.2, seed + k + e, False, moss[k % len(moss)])
        for d in (-1, 1):  # barge boards crossing into horns
            p, q = np.array((d * (length / 2 + 0.3), eave[0] - 0.9, e * (half + 1.2))), np.array((d * (length / 2 + 0.6), ridge[0] + 1.2, -e * 1.2))
            s.beam(p, q, 1.25, BLACK, 5)
            horn(s, q - (q - p) * 0.04, (d * 0.8, 0, -e * 2.6), 4.4, 0.75, BLACK)
    for k in range(0, n - 1, 2):
        s.beam((x[k], ridge[k] + 0.35, 0), (x[min(k + 2, n - 1)], ridge[min(k + 2, n - 1)] + 0.35, 0), 1.5, ROPE if k % 4 else trim, 5)
    return s


def upturned(paint, seed):
    """An old hull keel-up for a roof, prow to the street. Origin: middle of the wall tops."""
    s, rings = Host(), []
    for t in np.linspace(0, 1, 10):
        w = 10.6 * (0.62 + 0.38 * math.sin(min(1, t * 1.7) * math.pi / 2)) * (1 - max(0, (t - 0.55) / 0.45) ** 2.3 * 0.94)
        h, z, low = 11.5 + 5.5 * max(0, t - 0.5) ** 2 * 4 + 1.5 * (1 - t) ** 3, -13 + 32 * t, -2.2 + 7.5 * max(0, t - 0.6) ** 2 * 6
        rings.append([(math.cos(a) * w * (1.04 if k % 2 else 0.97), low + (h - low) * math.sin(a) ** 0.8 if 0 < a < 3.1 else low, z) for k, a in enumerate(np.linspace(0, math.pi, 9))])
    loft(s, rings, lambda i, k: (paint, paint, HOT, PLANK, PLANK, HOT, paint, paint, INNER)[k] if (i + k) % 4 else (0x6D553E if k in (3, 4) else paint))
    keel = [np.array(r[4]) + (0, 0.5, 0) for r in rings]
    for u, v in zip(keel, keel[1:]):
        s.beam(u, v, 1.4, BLACK, 5)
    horn(s, keel[-1] - (0, 0.4, 0.5), (0, 0, 5.5), 6.5, 1.15, BLACK, 0.45, 6)
    s.beam(keel[-1] + (0, 0.4, 1.6), keel[-1] + (0, 1.0, 2.6), 2.2, HOT, 6)
    for i in (2, 5, 7):  # ropes thrown over it, weighted with stones
        p = [np.array(q) * (1.03, 1.02, 1) for q in rings[i]]
        for u, v in zip(p[::2], p[2::2]):
            s.beam(u, v, 0.42, ROPE, 4)
        for q in (p[0], p[-1]):
            s.beam(q, q - (0, 1.8, 0), 0.34, ROPE, 4).rock(q - (0, 2.5, 0), (1.9, 1.9, 1.9), STONE, i + 7 * (q[0] > 0), 13)
    return s


def tower_body():
    """Crooked upper house, each storey leaning the other way, with a gallery round the second. Origin on the deck."""
    s = Host()
    rows = [(5.8, 0, 0, 0), (5.2, 10, 0.5, 0.2), (6.6, 10.4, 0.5, 0.2), (6.0, 20.5, -0.8, 0)]  # half width, height, offset
    sq = lambda q, y, x, z, g=0.0: [(x + a * (q + g), y, z + b * (q + g)) for a, b in ((-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0))]  # noqa: E731
    loft(s, [sq(*rows[0]), sq(*rows[1])], lambda i, k: (REED, 0xA98E5C)[k % 2])
    loft(s, [sq(*rows[2]), sq(*rows[3])], lambda i, k: (0xBFA470, REED)[k % 2])
    for (q0, y0, x0, z0), (q1, y1, x1, z1) in (rows[:2], rows[2:]):
        for a in (-1, 1):
            for b in (-1, 1):
                s.beam((x0 + a * q0, y0 - 0.4, z0 + b * q0), (x1 + a * q1, y1 + 0.4, z1 + b * q1), 1.6, BLACK if a * b > 0 else OAK_DARK, 5)
            s.beam((x0 + a * q0, y0 + 0.8, z0 + q0), (x1 + a * q1, y1 - 0.8, z1 - q1), 0.8, OAK_DARK, 4)
    for k in range(4):  # gallery: brackets, floor, rail
        with s.at(0.5, 10, 0.2, 90 * k):
            s.box((0, 0.3, 8.0), (19, 0.8, 3.4), (PLANK, PLANK_PALE)[k % 2])
            for x in (-6.5, 6.5):
                s.beam((x, -4, 5.2), (x, 0, 9.2), 0.95, OAK, 4)
                s.beam((x * 1.38, 0.3, 9.1), (x * 1.38, 4.3, 9.3), 0.85, BLACK, 4)
            if k != 1:
                s.beam((-9, 3.8, 9.2), (9, 3.8, 9.2), 0.62, PLANK, 4)
                rope(s, (-9, 2.2, 9.2), (9, 2.2, 9.2), 0.5, 0.3, 3)
        with s.at(-0.2, 14, 0.1, 90 * k), s.at(0, 0, 6.2):
            slit(s, 3.0, 4.0)
    with s.at(0, 0, 5.75):
        portal(s, "RW_DOOR_OLD")
    for k in range(4):  # pegs up the open side
        s.beam((5.2, 2.2 + 2.3 * k, 2), (8.0, 2.4 + 2.3 * k, 2), 0.8, OAK, 5)
    return s


def shed():
    """Open workshop roofed like a tent on six fat posts, its back wall boarded. Origin on the deck; what is made in it is the host's."""
    s = Host()
    for x in (-13, 0, 13):
        for z in (-6.5, 6):
            s.beam((x * 1.03, -0.4, z), (x, 10.5 if z < 0 else 12, z * 0.95), 1.7, OAK_DARK if x else BLACK, 6)
    with s.at(0, 0, -6.4):
        reedwall(s, 25, 9, seed=5, pitch=2.3)
        for y in (0.8, 5, 8.6):
            s.beam((-13, y, 0.5), (13, y, 0.5), 0.9, OAK, 4)
    for z, y in ((-6.3, 10.4), (5.8, 12)):
        s.beam((-15.5, y, z), (15.5, y, z), 1.4, BLACK, 5)
    for x in (-13, 0, 13):
        s.beam((x, 9.6, -9), (x, 13.6, 9.4), 1.0, OAK, 5)
        horn(s, (x, 13.3, 8.8), (0, 0, 2.6), 2.8, 0.6)
    x = np.linspace(-16, 16, 11)
    for k in range(4):
        a, b = np.array((0, 14.9, 11.5)) + np.array((0, -4.9, -21.5)) * (k / 4), np.array((0, 14.9, 11.5)) + np.array((0, -4.9, -21.5)) * ((k + 1.2) / 4)
        sag = 0.7 * np.cos(x * 0.24) - 0.4
        skirt(s, [b + (q, g + 0.3, 0) for q, g in zip(x, sag)], [a + (q, g + 0.8, 0) for q, g in zip(x, sag)], [(0, 0.97, -0.22)] * 11, (STRAW, OLD)[k % 2], 0.9, 1.0, 70 + k, False, -0.4)
    s.hull([(sx * 15.4, y, z) for sx in (-1, 1) for y, z in ((14.4, 10.8), (13.4, 10.8), (9.6, -9.6), (10.4, -9.6))], INNER)
    return s


def hall_body():
    """Great hall, 36 by 20: cross-braced black timbers, a double door under a shield wall of slits."""
    s = cabin(36, 20, 13, 0, 31, front=False)
    with s.at(0, 0, 10):
        s.box((0, 4.6, 0.05), (10, 9.4, 0.6), DARK)
        for e in (-1, 1):
            s.beam((e * 6.6, -0.2, 0.8), (e * 5.4, 10.6, 0.7), 2.1, BLACK, 6)
            with s.at(e * 11.6, 4.2, -0.25):
                slit(s, 4.0, 6.0)
            s.beam((e * 7.4, 1, 0.5), (e * 16.6, 12, 0.5), 0.9, OAK_DARK, 4)
        s.hull([(x, y, z) for x, y in ((-9.4, 13.4), (-6.4, 9.8), (6.4, 9.8), (9.4, 13.4), (0, 12.6)) for z in (0, 1.9)], OAK)
        s.hang("RW_DOOR_HOT", (-4.7, 0.3, 0.7), scale=1.02)
        s.hang("RW_DOOR_RIGHT", (4.7, 0.3, 0.7), scale=1.02)
        for e in (-1, 1):
            horn(s, (e * 8.6, 13.0, 1), (e * 3.4, 0, 0.8), 5, 0.95)
    return s


def light_door(w, h, color, flip=False):
    """Leaf of four boards with two blade-shaped straps, hinge at the origin."""
    s, d = Piece(), -1 if flip else 1
    for k in range(4):
        s.box((d * w / 4 * (k + 0.5), h / 2 - 0.1 * (k % 2), 0.05 * (k % 2)), (w / 4 - 0.1, h - 0.15, 0.55), color)
    for y in (0.2, 0.78):
        s.hull([(d * x, h * y + e * t, z) for x, t in ((0, 0.42), (w * 0.5, 0.5), (w * 0.86, 0.0)) for e in (-1, 1) for z in (0.28, 0.46)], BLACK)
    return s.box((d * (w - 0.7), h * 0.48, 0.45), (0.5, 1.3, 0.4), COPPER)


def stack():
    """Squat chimney of piled stone, crooked, its pot apart. Set into a roof."""
    s = Host()
    for k, (y, r, x) in enumerate(((-3, 2.2, 0), (1.2, 1.9, 0.1), (3.6, 1.7, -0.15), (5.8, 1.55, 0.15))):
        s.lathe([(r, 0), (r * 1.08, 1.0), (r * 0.94, 4.0 if not k else 2.3)], (STONE_DARK, STONE, 0x7B8374)[k % 3], 7, (x, y, 0.1 * k), twist=0.2)
    s.lathe([(2.1, 0), (2.2, 0.5), (1.7, 1.0)], BLACK, 7, (0.1, 7.7, 0.2))
    s.hang("RW_SMOKE_POT", (0.1, 8.5, 0.2), scale=1.15)
    return s


# ---------------------------------------------------------------- shops: every piece its own mesh, every ware a slot
SLOTS = {"SMALL": (1.4, 1.4, 1.4), "TALL": (1.4, 3.2, 1.4), "LONG": (5, 1.2, 1.4), "WIDE": (3, 2, 2), "HERO": (3, 4, 3)}


def stand_ins(t):
    """Placeholder wares, plain on purpose, one per slot kind and trade."""
    grey, tan, dim = 0x8A8478, 0xA59676, 0x6F6A60
    ware = lambda name, s: t.mesh(f"RW_WARE_{name}", s, False)  # noqa: E731
    ware("BOX", Piece().box((0, 0.5, 0), (1.0, 1.0, 1.0), tan).box((0, 1.05, 0), (1.12, 0.2, 1.12), grey))
    ware("FRUIT", Piece().rock((0, 0.55, 0), (1.15, 1.1, 1.15), tan, 3, 14))
    ware("RING", Piece().box((0, 0.25, 0), (1.0, 0.5, 0.9), dim).ring((0, 0.85, 0), 0.32, 0.14, tan, 8, "z"))
    ware("BOTTLE", Piece().lathe([(0.5, 0), (0.6, 0.4), (0.55, 1.5), (0.2, 2.1), (0.22, 2.7)], (grey, grey, tan, tan), 7))
    ware("BLADE", Piece().hull([(x, 0.35 + y, z) for x, y, z in ((-0.8, 0, 0.35), (-0.8, 0, -0.35), (1.7, 0, 0.32), (1.7, 0, -0.32), (2.4, 0, 0), (-0.8, 0.22, 0), (1.7, 0.22, 0))], grey).box((-1.0, 0.45, 0), (0.3, 0.4, 1.2), dim).beam((-2.3, 0.45, 0), (-1.0, 0.45, 0), 0.34, tan, 5))
    ware("ROLL", Piece().beam((-2.2, 0.55, 0), (2.2, 0.55, 0), 1.05, tan, 8).beam((-2.4, 0.55, 0), (2.4, 0.55, 0), 0.5, dim, 6))
    ware("FISH", Piece().hull([(-2.0, 0.4, 0), (-0.6, 0.85, 0), (-0.6, 0.05, 0), (-0.4, 0.4, 0.42), (-0.4, 0.4, -0.42), (1.5, 0.4, 0)], grey).hull([(1.3, 0.4, 0.1), (1.3, 0.4, -0.1), (2.2, 0.85, 0), (2.2, 0.0, 0)], dim))
    ware("SHIELD", Piece().hull([(x, y, z) for x, y in ((-1.2, 3.2), (1.2, 3.2), (1.3, 1.8), (0, 0.2), (-1.3, 1.8)) for z in (-0.2, 0.15)] + [(0, 2.0, 0.5)], grey).box((0, 0.2, 0), (1.6, 0.4, 1.2), dim))
    ware("SACK", Piece().rock((0, 0.8, 0), (2.4, 1.7, 1.7), tan, 5, 16).box((0, 1.65, 0), (0.6, 0.4, 0.5), dim))
    ware("PAPER", Piece().box((0, 0.7, 0.05), (1.1, 1.4, 0.08), 0xB9AD8C))
    ware("EMBLEM", Piece().hull([(x, y, z) for x, y in ((0, 0), (1.1, 1.2), (0, 2.6), (-1.1, 1.2)) for z in (0, 0.14)], GLOW))
    ware("SPROUT", Piece().rock((0, 0.35, 0), (0.9, 0.9, 0.9), LEAF, 2, 11))


def shop_pieces(t):
    """Counter, shelf, pedestal, rack, hooks, awning, sign and scales, shared by all the shops."""
    s = Piece()  # counter, 13 wide, its top at 3.4
    s.box((0, 3.15, 0), (13.4, 0.55, 3.2), PLANK_PALE).box((0, 1.4, 0.2), (12.2, 2.9, 1.9), PLANK)
    for x in (-6.2, -2.1, 2.1, 6.2):
        s.hull([(x + a, y, z) for a in (-0.45, 0.45) for y, z in ((-0.1, -1), (-0.1, 1.9), (2.9, 1.5), (2.9, -1))], BLACK)
    s.beam((-6.9, 3.0, 1.65), (6.9, 3.0, 1.65), 0.55, HOT, 4)
    t.mesh("RW_COUNTER", s)
    s = Piece()  # two shelves on brackets, 13 wide, against a wall at z = 0
    for y in (0, 3.9):
        s.box((0, y - 0.2, 1.0), (13, 0.4, 2.1), PLANK_PALE)
        for x in (-5.6, 0, 5.6):
            s.hull([(x + a, y - b, z) for a in (-0.3, 0.3) for b, z in ((0.4, 0), (0.4, 1.8), (1.9, 0))], BLACK)
    t.mesh("RW_SHELF", s, False)
    t.mesh("RW_PEDESTAL", Piece().lathe([(2.0, 0), (1.9, 0.5), (1.2, 0.9), (1.1, 1.9), (1.8, 2.4), (1.9, 2.8)], (BLACK, STONE_DARK, STONE_DARK, STONE_DARK, HOT), 6))
    s = Piece()  # wall rack with pegs for four long things
    for x in (-1.9, 1.9):
        s.beam((x, -0.4, 0.3), (x * 1.05, 7.2, 0.3), 0.7, BLACK, 4)
        for k in range(4):
            horn(s, (x, 0.7 + 1.75 * k, 0.5), (0, 0, 1.3), 0.7, 0.24, BONE, 0.0, 4)
    t.mesh("RW_RACK_WALL", s, False)
    s = Piece()  # bar with four hooks
    s.beam((-6, 0, 0), (6, 0, 0), 0.6, BLACK, 5)
    for k in range(4):
        s.beam((-4.5 + 3 * k, 0, 0), (-4.5 + 3 * k, -0.9, 0), 0.2, IRON, 4).beam((-4.5 + 3 * k, -0.9, 0), (-4.5 + 3 * k, -1.1, 0.5), 0.2, IRON, 4)
    t.mesh("RW_HOOK_BAR", s, False)
    for name, a, b in (("HOT", HOT, BONE), ("TEAL", DOOR, BONE), ("RUST", RUST, 0x4A3B31)):  # awning, 15 wide, hinge line at the origin
        s, n = Piece(), 6
        for k in range(n):
            x, w = -7.5 + 15 / n * k, 15 / n
            p = lambda u, y, z: (x + w * u, y, z)  # noqa: B023, E731
            top = [p(0.02, 0, 0), p(0.98, 0, 0), p(0.02, -1.5, 3.4), p(0.98, -1.5, 3.4), p(0.02, -2.4, 6), p(0.98, -2.4, 6)]
            s.solid(top + [(q[0], q[1] - 0.22, q[2]) for q in top], [(0, 1, 3, 2), (2, 3, 5, 4), (6, 7, 9, 8), (8, 9, 11, 10), (0, 1, 7, 6), (4, 5, 11, 10), (0, 2, 8, 6), (2, 4, 10, 8), (1, 3, 9, 7), (3, 5, 11, 9)], a if k % 2 else b)
            s.hull([p(0.05, -2.45, 5.95), p(0.95, -2.45, 5.95), p(0.05, -2.45, 6.1), p(0.95, -2.45, 6.1), p(0.5, -4.3, 6.15)], b if k % 2 else a)
        t.mesh(f"RW_AWNING_{name}", s, False, anim="Sway")
    s = Piece()  # blank board on two chains, both faces plain
    for e in (-1, 1):
        s.beam((e * 1.3, 0, 0), (e * 1.3, -1.0, 0), 0.2, IRON, 4)
    s.hull([(x, y, z) for x, y in ((-2.2, -0.9), (2.2, -0.9), (2.5, -2.4), (1.6, -4.2), (0, -5.3), (-1.6, -4.2), (-2.5, -2.4)) for z in (-0.25, 0.25)], BLACK)
    s.hull([(x * 0.84, y * 0.86 - 0.36, z) for x, y in ((-2.2, -0.9), (2.2, -0.9), (2.5, -2.4), (1.6, -4.2), (0, -5.3), (-1.6, -4.2), (-2.5, -2.4)) for z in (-0.34, 0.34)], HOT)
    t.mesh("RW_SIGN_BOARD", s, False, anim="Sway")
    flat = lambda pts, c, s: s.hull([(x, y - 2.8, z) for x, y in pts for z in (-0.5, 0.5)], c)  # noqa: E731
    icons = {"WEAPONS": lambda s: [flat(((-0.3, -1.3), (0.3, -1.3), (0.42, 0.8), (0, 1.5), (-0.42, 0.8)), BONE, s), flat(((-1, -0.6), (1, -0.6), (1, -0.95), (-1, -0.95)), GLOW, s)],
             "ARMOUR": lambda s: [flat(((-1.1, 1.1), (1.1, 1.1), (1.1, 0), (0, -1.5), (-1.1, 0)), BONE, s), flat(((-0.2, 1.2), (0.2, 1.2), (0.2, -1.5), (-0.2, -1.5)), GLOW, s)],
             "POTIONS": lambda s: [flat(((-1, -1.2), (1, -1.2), (1.1, -0.3), (0.4, 0.5), (-0.4, 0.5), (-1.1, -0.3)), GLOW_GREEN, s), flat(((-0.35, 0.4), (0.35, 0.4), (0.4, 1.4), (-0.4, 1.4)), BONE, s)],
             "FOOD": lambda s: [flat(((-1.4, 0), (-0.4, 0.75), (0.7, 0.3), (0.7, -0.3), (-0.4, -0.75)), BONE, s), flat(((0.6, 0), (1.5, 0.8), (1.5, -0.8)), BONE, s)],
             "CLOTH": lambda s: [flat(((-1.2, 1.0), (1.2, 1.0), (0.7, -0.1), (1.2, -1.3), (-1.2, -1.3), (-0.7, -0.1)), GLOW, s)],
             "TOOLS": lambda s: [flat(((-1.2, 1.2), (1.2, 1.2), (1.2, 0.5), (-1.2, 0.5)), BONE, s), flat(((-0.25, 0.6), (0.25, 0.6), (0.25, -1.4), (-0.25, -1.4)), GLOW, s)],
             "CURIOS": lambda s: [flat(((-1.4, 0), (0, 0.9), (1.4, 0), (0, -0.9)), BONE, s), flat(((-0.4, 0), (0, 0.6), (0.4, 0), (0, -0.6)), 0x7E5AC0, s)]}
    for name, draw in icons.items():
        s = Piece()
        draw(s)
        t.mesh(f"RW_ICON_{name}", s, False, anim="Sway")
    s = Piece().box((0, 0.2, 0), (1.6, 0.4, 1.0), BLACK).beam((0, 0.3, 0), (0, 2.6, 0), 0.24, COPPER, 5).beam((-1.4, 2.4, 0), (1.4, 2.6, 0), 0.2, COPPER, 4)
    for e, y in ((-1.3, 1.1), (1.3, 1.3)):
        s.beam((e, y + 1.2, 0), (e, y + 0.2, 0), 0.08, IRON, 3).lathe([(0.3, 0), (0.75, 0.3)], COPPER, 7, (e, y, 0))
    t.mesh("RW_SCALES", s, False)


def shell():
    """Shop walls open to the front, 24 by 11, origin on the deck in the middle of the floor."""
    s = Host()
    for a, long, q in ((180, 24, 5.5), (90, 11, 12), (270, 11, 12)):
        with s.at(0, 0, 0, a), s.at(0, 0, q - 0.4):
            reedwall(s, long, 11, seed=a + 8, pitch=2.3)
            s.box((0, 5.5, -0.35), (long, 11, 0.3), INNER)
            s.beam((-long / 2, 0.7, 0.5), (long / 2, 0.7, 0.5), 1.2, BLACK, 4).beam((-long / 2, 10.4, 0.5), (long / 2, 10.4, 0.5), 1.2, OAK, 4)
            s.beam((-long / 2 + 0.6, 1.2, 0.55), (long / 2 - 0.6, 10, 0.55), 0.8, OAK_DARK, 4)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 12.6, -0.4, z * 5.9), (x * 11.8, 11.4, z * 5.4), 2.0, BLACK if z > 0 else OAK_DARK, 5)
        s.beam((x * 12, 7.4, 5.5), (x * 8.6, 10.8, 5.6), 1.0, OAK, 4)
    s.beam((-14, 11, 5.7), (14, 11, 5.7), 1.7, OAK, 5)
    for e in (-1, 1):
        horn(s, (e * 13.6, 11, 5.7), (e * 2.4, 0, 1), 3.4, 0.75)
    return s


def shop(t, kind, wares, roof, awning, shelf=None, rack=False, hooks=False):
    """One shop on an L platform. wares fills counter, shelves, rack and hooks: (slot kind, stand-in) for each."""
    name, y, z = f"RW_SHOP_{kind}", DECK, -7.0
    s = platform("L")
    s.beam((13.4, y + 9.2, -1.2), (13.6, y + 9.6, 8.4), 1.0, BLACK, 5).beam((13.4, y + 5.6, -1.2), (13.5, y + 9.4, 4.6), 0.7, OAK, 4)  # sign arm
    s.crate((-12.4, y, 4.2), 3.2, PLANK, BLACK, 12).barrel((-12.2, y, 8.2), 1.5, 3.4, PLANK, IRON, 8)
    s.hang("RW_SHOP_SHELL", (0, y, z))
    s.hang(roof, (0, y + 11, z))
    s.hang("RW_COUNTER", (0, y, 0.2))
    s.hang(awning, (0, y + 11.3, -0.7))
    s.hang("RW_SIGN_BOARD", (13.6, y + 9.2, 6.2), 90)
    s.hang(f"RW_ICON_{kind}", (13.6, y + 9.2, 6.2), 90)
    s.hang("RW_GOURD", (-9.6, y + 10.2, -0.4))
    s.hang("RW_SCALES", (5.4, y + 3.42, -0.3))
    s.hang("RW_PEDESTAL", (10.6, y, 4.6))
    if shelf:
        s.hang("RW_SHELF", (0, y + 4.0, -12))
    if rack:
        for x in (-8.6, 8.6):
            s.hang("RW_RACK_WALL", (x, y + 1, -11.9))
    if hooks:
        s.hang("RW_HOOK_BAR", (0, y + 10.2, -2.2))
    t.add(name, s, seat="free")
    show = lambda slot, at, size, ware, yaw=0: t.kit.show(name, slot, at, SLOTS[size], f"RW_WARE_{ware}", yaw)  # noqa: E731
    size, ware = wares["counter"]
    for k in range({"SMALL": 5, "TALL": 5, "LONG": 2, "WIDE": 3}[size]):
        show(f"COUNTER_{k + 1}", ((-5.4 + 2.2 * k) if size in ("SMALL", "TALL") else (-3.6 + 5.4 * k if size == "LONG" else -4.8 + 3.5 * k), y + 3.42, 0.4), size, ware)
    if shelf:
        for j in range(2):
            size, ware = shelf[j]
            n = {"SMALL": 5, "TALL": 5, "WIDE": 3, "LONG": 2}[size]
            for k in range(n):
                show(f"SHELF_{j + 1}_{k + 1}", (-5.2 + 10.4 * k / (n - 1) if n > 2 else -3 + 6 * k, y + 4.0 + 3.9 * j, -10.9), size, ware)
    if rack:
        for i, x in enumerate((-8.6, 8.6)):
            for k in range(4):
                show(f"RACK_{i + 1}_{k + 1}", (x, y + 1.85 + 1.75 * k, -10.7), "LONG", wares["rack"])
    if hooks:
        for k in range(4):
            t.kit.show(name, f"HOOK_{k + 1}", (-4.5 + 3 * k, y + 5.9, -1.8), SLOTS["TALL"], "RW_WARE_BOTTLE" if hooks == "BOTTLE" else f"RW_WARE_{hooks}", kind="hanging")
    show("HERO", (10.6, y + 2.8, 4.6), "HERO", wares["hero"])
    t.kit.show(name, "KEEPER", (0, y, -4), (3, 6, 3), kind="stand")
    for k in range(4):
        t.kit.show(name, f"CUSTOMER_{k + 1}", (-7 + 4.4 * k, y, 5 + 1.6 * (k % 2)), (3, 6, 3), yaw=180, kind="stand")


def booth(t, kind, wares, hot, seed, icon):
    """Market stall on the ground: a leaning mast, a trestle and a cloth hood. The frame is the host."""
    name, s = f"RW_STALL_{kind}", Host()
    for x in (-5.6, 5.6):
        s.beam((x * 1.1, -2, -3), (x * 0.96, 11.4 + (seed % 2) * (0.8 if x > 0 else 0), -2.4), 1.2, BLACK, 5)
        s.beam((x * 1.06, -2, 3.4), (x, 8.6, 3.0), 0.95, OAK_DARK, 5)
        s.beam((x, 11, -2.6), (x, 8.3, 3.6), 0.8, OAK, 4)
        horn(s, (x * 0.96, 11, -2.4), (np.sign(x) * 1.8, 0, -0.4), 3.2, 0.6)
    s.beam((-7.6, 10.9, -2.5), (7.6, 11.2, -2.5), 1.0, OAK, 5)
    s.rock((-6.6, 0, 3.6), (2.4, 1.8, 2.2), STONE, seed, 14).rock((6.8, 0, -3.2), (2.6, 1.7, 2.0), STONE_DARK, seed + 1, 14)
    s.crate((-4.6, -0.1, -4.6), 2.8, PLANK, BLACK, 20 + seed * 9)
    s.hang("RW_COUNTER", (0, -0.1, 1.0), scale=0.9)
    s.hang(hot, (0, 11.2, -2.4), scale=0.95)
    s.hang("RW_GOURD", (-4.4, 8.9, 2.4), scale=0.85)
    s.hang("RW_SIGN_BOARD", (5.6, 10.8, -0.6), 90, 0.75)
    s.hang(f"RW_ICON_{icon}", (5.6, 10.8, -0.6), 90, 0.75)
    t.add(name, s, seat="free")
    size, ware = wares
    n = {"SMALL": 5, "TALL": 5, "LONG": 2, "WIDE": 3}[size]
    for k in range(n):
        t.kit.show(name, f"COUNTER_{k + 1}", (-4.6 + 9.2 * k / (n - 1) if n > 2 else -2.8 + 5.6 * k, 2.98, 1.0), SLOTS[size], f"RW_WARE_{ware}")
    t.kit.show(name, "KEEPER", (0, 0, -2.4), (3, 6, 3), kind="stand")
    for k in range(3):
        t.kit.show(name, f"CUSTOMER_{k + 1}", (-4 + 4 * k, 0, 6.4), (3, 6, 3), yaw=180, kind="stand")


# ---------------------------------------------------------------- who carries what
def houses(t):
    """Bodies and roofs first, then the platforms that wear them."""
    y, tall = DECK, 9.6
    t.mesh("RW_DOOR_HOT", light_door(4.6, 7.2, HOT))
    t.mesh("RW_DOOR_RIGHT", light_door(4.6, 7.2, HOT, True))
    t.mesh("RW_DOOR_OLD", light_door(4.6, 7.2, 0x6D5A45))
    t.add("RW_STACK", stack())
    body = lambda name, s: t.add(name, s, seat="free")  # noqa: E731
    body("RW_HOOK_BODY", cabin(14, 12, tall, -1.4, 1))
    body("RW_HOOK_BODY_OLD", cabin(13, 12, tall - 0.6, 1.6, 2, "RW_DOOR_OLD", tone=(0x9A8458, 0x8A7147, 0x92804F)))
    body("RW_HORN_BODY", cabin(24, 13, 10, -4, 3))
    body("RW_HULL_BODY", cabin(15.5, 20, 6.8, 0, 4, "RW_DOOR_OLD", front=False, tone=(0x8A7A5E, 0x7C6C52, 0x968464), sides=(90, 270, 180)))
    body("RW_CROOK_BODY", tower_body())
    body("RW_SHED", shed())
    body("RW_HALL_BODY", hall_body())
    body("RW_SHOP_SHELL", shell())
    body("RW_ROOF_HOOK", spire((11.4, 10.4), 18, (STRAW, OLD), 3, (0.6, -1.2)))
    body("RW_ROOF_HOOK_BLACK", spire((11.6, 10.6), 21, (REED_BLACK, REED_BLACK, OLD), 4, (-1.4, 0.8), moss=(-0.2, -0.6)))
    body("RW_ROOF_HOOK_MOSS", spire((11, 10.2), 14.5, (OLD, MOSSY), 5, (1.6, 0.6), 1.5, moss=(0.3, 0.6, 0.1), hook=ROPE))
    body("RW_ROOF_CROOK", spire(11.5, 19, (REED_BLACK, OLD, REED_BLACK), 6, (1.6, 1.0), 1.6, 4, 18))
    body("RW_ROOF_CROOK_STRAW", spire(11.5, 16, (OLD, STRAW), 7, (-1.8, 0.4), 1.6, 4, 18))
    body("RW_ROOF_HORN", saddle(32, 10.6, 11, (STRAW, OLD), 8))
    body("RW_ROOF_HORN_BLACK", saddle(32, 10.6, 12.5, (REED_BLACK, REED_BLACK, OLD), 9, 5.5))
    body("RW_ROOF_HORN_MOSS", saddle(31, 10.4, 10, (MOSSY, OLD), 10, 3, moss=(0.2, 0.5), trim=OAK))
    body("RW_ROOF_HULL", upturned(DOOR, 1))
    body("RW_ROOF_HULL_RUST", upturned(0x8E4A38, 2))
    body("RW_ROOF_HALL", saddle(46, 15.4, 16, (REED_BLACK, REED_BLACK, OLD, STRAW), 11, 7, 4, 16))
    body("RW_ROOF_HALL_TOP", spire((9, 8.4), 19, (REED_BLACK, OLD), 12, (0, 0)))

    def gear(s, kind):
        """What a household keeps on its porch."""
        w, z0, z1 = DECKS[s.size]
        x, z = w / 2 - 2.6, z1 - 4
        if kind in "ac":
            s.barrel((x - 0.2, y, z - 3.4), 1.5, 3.6, PLANK, BLACK, 8)
            basket(s, (x - 2.4, y, z - 3.8), 1.1, 1.5, GLOW_GREEN if kind == "a" else 0xB9A06A)
        if kind in "bc":
            s.crate((-x, y, z - 3), 3.0, PLANK_PALE, BLACK, 12).crate((-x + 0.2, y + 3, z - 3.2), 2.0, PLANK, OAK, -14)
        if kind == "b":
            for k in range(6):
                s.beam((x + 0.6 - 0.95 * (k % 3) - 0.45 * (k // 3), y + 0.5 + 0.8 * (k // 3), z0 + 9), (x + 0.6 - 0.95 * (k % 3) - 0.45 * (k // 3), y + 0.5 + 0.8 * (k // 3), z0 + 13), 0.85, OAK if k % 2 else PLANK, 5)

    def house(name, size, parts, lamp=None, trap=None, banner=None, kind="a"):
        s = platform(size)
        gear(s, kind)
        for mesh, *where in parts:
            s.hang(mesh, *where)
        if lamp:
            x, up, z = lamp
            s.beam((x, y + up + 0.2, z - 4), (x, y + up + 0.6, z + 0.4), 0.7, OAK, 4)
            s.hang("RW_GOURD", (x, y + up + 0.4, z))
        if trap:
            s.beam((trap[0], y + trap[1] + 0.2, trap[2] - 3), (trap[0], y + trap[1] + 0.2, trap[2] + 0.5), 0.6, OAK, 4)
            s.hang("RW_EEL_TRAP", (trap[0], y + trap[1], trap[2]), 40, 0.9)
        if banner:
            s.hang("RW_BANNER_LONG", banner)
        body(name, s)
    hz = -4.5
    hook = lambda roof, b="RW_HOOK_BODY", h=tall: [(b, (0, y, hz)), (roof, (0, y + h, hz))]  # noqa: E731
    house("RW_HOOK_A", "S", hook("RW_ROOF_HOOK") + [("RW_STACK", (-5.6, y + 13, hz - 2.4))], (5.6, 7.6, 4), kind="a")
    house("RW_HOOK_B", "S", hook("RW_ROOF_HOOK_BLACK"), (-6.2, 7.6, 4), banner=(5.8, y + 9.4, 4.4), kind="c")
    house("RW_HOOK_C", "S", hook("RW_ROOF_HOOK_MOSS", "RW_HOOK_BODY_OLD", tall - 0.6) + [("RW_STACK", (4.8, y + 11.4, hz - 3), 30, 0.9)], trap=(-5.8, 7.8, 4), kind="b")
    crook = lambda roof: [("RW_CROOK_BODY", (0, y, -3.4)), (roof, (-0.8, y + 20.6, -3.4))]  # noqa: E731
    house("RW_CROOK_A", "S", crook("RW_ROOF_CROOK"), kind="c", banner=(0.5, y + 13.4, 6.6))
    house("RW_CROOK_B", "S", crook("RW_ROOF_CROOK_STRAW") + [("RW_STACK", (4, y + 23.6, -5.6), 60, 0.8)], trap=(-5.6, 7.6, 6.4), kind="b")
    horn_ = lambda roof: [("RW_HORN_BODY", (0, y, -5.4)), (roof, (0, y + 10, -5.4))]  # noqa: E731
    house("RW_HORN_A", "L", horn_("RW_ROOF_HORN") + [("RW_STACK", (7, y + 15, -9))], (9.6, 8.0, 4.2), kind="a")
    house("RW_HORN_B", "L", horn_("RW_ROOF_HORN_BLACK") + [("RW_STACK", (-7.6, y + 15, -2.4), 80)], (4, 8.0, 4.2), banner=(9.6, y + 9.6, 3.8), kind="c")
    house("RW_HORN_C", "L", horn_("RW_ROOF_HORN_MOSS"), (9.6, 8.0, 4.2), trap=(5, 8.4, 4.2), kind="b")

    def hull(name, roof, side):
        s = platform("M")
        gear(s, "b" if side > 0 else "c")
        s.hang("RW_HULL_BODY", (0, y, -3.5))
        s.hang(roof, (0, y + 7, -3.5))
        with s.at(0, y, 6.4):  # gable under the prow
            reedwall(s, 14.8, 1, (0x8A7A5E, 0x7C6C52), top=lambda x: 7 + 8.5 * (1 - (abs(x) / 7.6) ** 2), pitch=2.1)
            portal(s, "RW_DOOR_HOT")
        for k in range(3):  # oars stacked by the wall
            s.beam((side * 9.4 + 0.5 * k, y, 8), (side * 8.6 + 0.4 * k, y + 11 - k, 5.6), 0.42, PLANK_PALE, 5)
            s.hull([(side * 8.6 + 0.4 * k + a, y + 10.6 - k + b, 5.6 + c) for a, b, c in ((-0.7, 0, 0), (0.7, 0, 0), (-0.5, 3.2, -0.6), (0.5, 3.2, -0.6), (0, 1.5, 0.1))], (HOT, BONE, DOOR)[k])
        s.hang("RW_GOURD", (0, y + 15.6, 13.2), scale=1.1)
        s.beam((0, y + 15.4, 11), (0, y + 15.8, 13.6), 0.7, OAK, 4)
        body(name, s)
    hull("RW_HULL_A", "RW_ROOF_HULL", 1)
    hull("RW_HULL_B", "RW_ROOF_HULL_RUST", -1)

    def hall(name, extra, spike=True):
        s = platform("G")
        s.hang("RW_HALL_BODY", (0, y, -6))
        s.hang("RW_ROOF_HALL", (0, y + 13, -6))
        if spike:
            s.hang("RW_ROOF_HALL_TOP", (0, y + 28.5, -6))
        for e in (-1, 1):
            s.hang("RW_BANNER_LONG", (e * 9.2, y + 13.6, 6.8), scale=1.5)
            s.hang("RW_GOURD", (e * 6.8, y + 11, 7.4), scale=1.3)
            s.beam((e * 6.8, y + 11.2, 5), (e * 6.8, y + 11.4, 7.8), 0.8, OAK, 4)
        extra(s)
        body(name, s)
        for k, e in enumerate((-1, 1)):
            t.kit.show(name, f"EMBLEM_{k + 1}", (e * 9.2, y + 7.4, 7.3), (3, 4, 0.5), "RW_WARE_EMBLEM", kind="emblem")
        t.kit.show(name, "TROPHY", (0, y + 15.4, 11.6), (5, 5, 3), kind="trophy")

    def moot(s):  # ship-shaped speaking step and two fires in iron baskets
        for e in (-1, 1):
            s.hang("RW_BRAZIER", (e * 15, y, 11.4))

    def brew(s):
        for k in range(3):
            with s.at(-17.4 + 4.2 * k, y, 8.4):
                s.barrel((0, 0, 0), 2.0, 5.2, PLANK if k % 2 else 0x7B5A3C, BLACK, 9)
        s.lathe([(2.6, 0), (3.4, 1.4), (3.2, 3.8), (1.4, 5.2), (1.2, 7)], (BLACK, COPPER, 0xBB7C49, COPPER), 12, (15.6, y, 9))
        s.hang("RW_STILL_VENT", (15.6, y + 6.8, 9), scale=1.2)

    def loom(s):
        for e, c in ((-1, "RW_CLOTH_HOT"), (1, "RW_CLOTH_TEAL")):
            s.beam((e * 13, y, 10), (e * 13, y + 9, 10.4), 0.9, OAK, 5).beam((e * 20.4, y, 10), (e * 20.4, y + 9, 10.4), 0.9, OAK, 5)
            s.beam((e * 12, y + 8.6, 10.4), (e * 21.4, y + 8.8, 10.4), 0.8, BLACK, 5)
            s.hang(c, (e * 16.7, y + 8.4, 10.4))

    def guard(s):
        moot(s)
        s.hang("RW_RACK", (-17, y, 7.4), 20)
        s.hang("RW_RACK", (17, y, 7.4), -20)
    hall("RW_HALL_MOOT", moot)
    hall("RW_HALL_BREWERS", brew, False)
    hall("RW_HALL_WEAVERS", loom)
    hall("RW_HALL_GUARD", guard, False)

    def work(name, fill, size="L"):
        s = platform(size, False)
        s.hang("RW_SHED", (0, y, -3.4))
        with s.at(0, y, -3.4):
            fill(s)
        s.hang("RW_GOURD", (10, y + 11, 3.4))
        body(name, s)

    def smith(s):
        s.lathe([(4.2, 0), (3.8, 2.6), (3.0, 3.4), (2.4, 3.4), (2.2, 2.8)], (STONE_DARK, STONE, BLACK, BLACK), 9, (-7.6, 0, -1.6))
        s.lathe([(3.4, 6.6), (2.6, 8.4), (1.3, 10.4), (1.2, 16)], (BLACK, IRON, IRON), 8, (-7.6, 0, -2.4))
        for e in (-1, 1):
            s.beam((-7.6 + e * 3, 2.6, -2.4), (-7.6 + e * 3, 7, -2.4), 0.7, BLACK, 4)
        s.hang("RW_SMOKE_POT", (-7.6, 15.6, -2.4), scale=1.2)
        s.hang("RW_FORGE_FIRE_GLOW", (-7.6, 3.0, -1.6))
        s.lathe([(1.5, 0), (1.2, 1.6), (1.4, 2.2)], OAK, 8, (0.4, 0, 1.2))
        s.hull([(x, yy, z) for x, yy, z in ((-1.4, 3.6, 0.6), (-1.4, 3.6, 1.8), (1.8, 3.6, 0.6), (1.8, 3.6, 1.8), (3.4, 3.4, 1.2), (-0.7, 2.2, 0.8), (-0.7, 2.2, 1.6), (1.5, 2.2, 0.8), (1.5, 2.2, 1.6))], BLADE)
        s.barrel((-1.8, 0, -3.6), 1.6, 3.2, PLANK, BLACK, 8)
        s.hang("RW_RACK", (7.6, 0, -3.4))

    def weaver(s):
        for k, c in enumerate((HOT, DOOR, GLOW)):
            s.lathe([(1.9, 0), (2.3, 1.2), (2.2, 2.8), (1.9, 2.8), (1.8, 2.3)], (PLANK, BLACK, PLANK, DARK), 9, (-8.4 + 5.4 * k, 0, 2.2))
            s.lathe([(1.85, 2.2), (0.2, 2.45)], c, 9, (-8.4 + 5.4 * k, 0, 2.2))
        s.beam((-11, 8.4, -1.6), (4, 8.4, -1.6), 0.6, OAK, 5)
        s.hang("RW_CLOTH_HOT", (-7.4, 8.2, -1.6))
        s.hang("RW_CLOTH_TEAL", (-0.4, 8.2, -1.6))
        for e in (-1, 1):  # upright loom
            s.beam((8.4 + e * 2.8, 0, -3.4), (8.4 + e * 2.6, 8, -4), 0.8, BLACK, 5)
        s.beam((5, 7.4, -3.9), (11.8, 7.4, -3.9), 0.7, OAK, 5)
        s.box((8.4, 5, -3.7), (4.4, 4.4, 0.25), BONE).box((8.4, 4, -3.5), (4.4, 1.0, 0.25), HOT)

    def brewer(s):
        s.lathe([(2.4, 2.6), (3.4, 4.0), (3.2, 6.4), (1.2, 7.8), (1.0, 9.4)], (BLACK, COPPER, 0xBB7C49, COPPER), 11, (-7, 0, -1))
        for k in range(3):
            a = k * 2.1
            s.beam((-7 + 2.8 * math.cos(a), 0, -1 + 2.8 * math.sin(a)), (-7 + 2.2 * math.cos(a), 4, -1 + 2.2 * math.sin(a)), 0.7, BLACK, 4)
        s.hang("RW_FORGE_FIRE_GLOW", (-7, 0.5, -1), scale=0.8)
        s.hang("RW_STILL_VENT", (-7, 9.2, -1))
        for k in range(5):
            with s.at(2.4 + 3.8 * (k % 3) + 1.9 * (k // 3), 0 + 3.4 * (k // 3), -3.4):
                s.beam((0, 1.75, -1.8), (0, 1.75, 1.8), 3.4, PLANK if k % 2 else 0x7B5A3C, 9).beam((0, 1.75, -1.2), (0, 1.75, -0.8), 3.6, BLACK, 9).beam((0, 1.75, 0.8), (0, 1.75, 1.2), 3.6, BLACK, 9)

    def smoker(s):
        for j, z in enumerate((-3, 0.6)):
            s.beam((-12, 9 + j, z), (12, 9 + j, z), 0.6, OAK, 5)
            for k in range(6):
                s.hang("RW_WARE_FISH_HUNG", (-10 + 4 * k + j, 8.8 + j, z), 30 * k)
        s.lathe([(3.4, 0), (3, 1.6), (2.4, 1.6), (2.2, 1.0)], (STONE_DARK, STONE, BLACK), 9, (-4, 0, -1))
        s.hang("RW_FORGE_FIRE_GLOW", (-4, 1, -1), scale=0.7)
        s.lathe([(3.4, 0), (3, 1.6), (2.4, 1.6), (2.2, 1.0)], (STONE_DARK, STONE, BLACK), 9, (6, 0, -1))
        s.hang("RW_SMOKE_POT", (6, 0.6, -1), scale=1.4)
    work("RW_WORK_SMITH", smith)
    work("RW_WORK_WEAVER", weaver)
    work("RW_WORK_BREWER", brewer)
    work("RW_WORK_SMOKER", smoker)

    shop(t, "WEAPONS", {"counter": ("LONG", "BLADE"), "rack": "BLADE", "hero": "BLADE"}, "RW_ROOF_HORN_BLACK", "RW_AWNING_HOT", rack=True)
    shop(t, "ARMOUR", {"counter": ("WIDE", "BOX"), "hero": "SHIELD"}, "RW_ROOF_HORN_BLACK", "RW_AWNING_RUST", (("WIDE", "SHIELD"), ("SMALL", "BOX")))
    shop(t, "POTIONS", {"counter": ("TALL", "BOTTLE"), "hero": "BOTTLE"}, "RW_ROOF_HORN", "RW_AWNING_TEAL", (("TALL", "BOTTLE"), ("SMALL", "RING")))
    shop(t, "FOOD", {"counter": ("SMALL", "FRUIT"), "hero": "SACK"}, "RW_ROOF_HORN_MOSS", "RW_AWNING_RUST", (("WIDE", "SACK"), ("SMALL", "FRUIT")), hooks="FISH_HUNG")
    shop(t, "CLOTH", {"counter": ("LONG", "ROLL"), "hero": "ROLL"}, "RW_ROOF_HORN", "RW_AWNING_HOT", (("LONG", "ROLL"), ("LONG", "ROLL")))
    shop(t, "TOOLS", {"counter": ("WIDE", "BOX"), "rack": "BLADE", "hero": "SACK"}, "RW_ROOF_HORN_MOSS", "RW_AWNING_TEAL", rack=True)


# ---------------------------------------------------------------- street gear, towers and open lots
def small_things(t):
    s = Piece()  # brazier: iron basket on three horns
    for k in range(3):
        a = k * 2.094
        s.beam((1.5 * math.cos(a), 0, 1.5 * math.sin(a)), (1.1 * math.cos(a), 4.2, 1.1 * math.sin(a)), 0.45, BLACK, 4)
        horn(s, (1.3 * math.cos(a), 4.0, 1.3 * math.sin(a)), (math.cos(a) * 0.9, 0, math.sin(a) * 0.9), 2.0, 0.3, IRON)
    s.lathe([(0.8, 2.6), (1.7, 3.6), (1.9, 4.6), (1.5, 4.6), (1.3, 4.0)], (BLACK, IRON, IRON, DARK), 7)
    fire = Piece()
    for k, (x, z, h) in enumerate(((0, 0, 3.0), (0.7, 0.3, 2.2), (-0.6, 0.5, 2.4), (0, -0.8, 2.0))):
        flame(fire, (x, 0, z), 0.62, h, (0xF0A040, 0xE8812F, 0xF5C65A, 0xD8602B)[k], (x * 0.3, z * 0.3), 5, k)
    t.mesh("RW_FORGE_FIRE_GLOW", fire, False, anim="Flicker", effect="Fire", emit=(0, 1, 0))
    b = Host()
    b.add(s)
    b.hang("RW_FORGE_FIRE_GLOW", (0, 4.1, 0), scale=0.9)
    t.add("RW_BRAZIER", b)
    f = Piece().hull([(0, -0.6, 0), (0.42, -1.6, 0), (-0.42, -1.6, 0), (0, -1.6, 0.25), (0, -1.6, -0.25), (0, -3.4, 0)], 0x8A8478).hull([(-0.1, -3.2, 0), (0.1, -3.2, 0), (0.5, -4.1, 0.05), (-0.5, -4.1, -0.05), (0, -3.6, 0.1)], 0x6F6A60)
    t.mesh("RW_WARE_FISH_HUNG", f.beam((0, 0, 0), (0, -0.7, 0), 0.12, ROPE, 3), False, anim="Sway")
    t.kit.meshes["RW_WARE_FISH_HUNG"]["stand_in"] = True
    s = Piece()  # long banner from a yard at the origin, its field plain for an emblem
    s.beam((-2.4, 0, 0), (2.4, 0, 0), 0.4, BLACK, 5)
    cloth = lambda w, a, c: s.hull([(x * w, y, z) for x, y in ((-1, -0.2), (1, -0.2), (0.92, a), (0, a - 1.8), (-0.92, a)) for z in (0.02 + 0.1 * (w < 1.8), 0.16 + 0.1 * (w < 1.8))], c)  # noqa: E731
    cloth(2.0, -6.6, HOT)
    cloth(1.5, -5.6, HOT2)
    t.mesh("RW_BANNER_LONG", s, False, anim="Sway")
    for name, c, d in (("HOT", HOT, 5.4), ("TEAL", DOOR, 6.4)):
        s = cloth_strip(Piece(), (-2.8, 0, 0), (5.6, 0, 0), d, 5, c, 0.35, 0.1, band=BONE)
        t.mesh(f"RW_CLOTH_{name}", s, False, anim="Sway")
    s = Piece()  # standing rack for weapons, four slots
    for x in (-3, 3):
        s.beam((x, -0.2, 1), (x, 6.4, -0.6), 0.9, BLACK, 4).beam((x, -0.2, -1.8), (x, 5, -0.4), 0.7, OAK, 4)
        horn(s, (x, 6.2, -0.6), (np.sign(x) * 1.2, 0, 0), 1.8, 0.4)
    for k in range(4):
        s.beam((-3.6, 1.3 + 1.35 * k, 0.75 - 0.33 * k), (3.6, 1.3 + 1.35 * k, 0.75 - 0.33 * k), 0.42, OAK, 4)
    t.mesh("RW_RACK", s)
    for k in range(4):
        t.kit.show("RW_RACK", f"RACK_{k + 1}", (0, 1.45 + 1.35 * k, 1.35 - 0.33 * k), SLOTS["LONG"], "RW_WARE_BLADE", kind="weapon")


def street_things(t):
    seat = lambda name, s, **kw: t.add(name, s, seat="free", **kw)  # noqa: E731
    s = Host()  # lamp: a black hooked trunk with a spike
    bough(s, [(0, -2.5, 0), (-0.5, 4, 0), (-0.2, 10, 0), (0.9, 13.6, 0), (3.2, 14.8, 0), (4.8, 13.6, 0)], [1.25, 1.0, 0.8, 0.65, 0.45, 0.1], (BLACK, OAK_DARK), 6, 3, 0.06)
    horn(s, (0.3, 12.4, 0), (-2.0, 0, 0), 3.6, 0.5)
    s.beam((-0.42, 5, 0), (-0.38, 6.2, 0), 2.0, HOT, 6).rock((0.6, 0, 0.8), (2.8, 2, 2.4), STONE, 3, 13)
    s.hang("RW_GOURD", (3.6, 14.7, 0), scale=1.2)
    seat("RW_HOOK_LAMP", s)
    s = Host()  # twelve studs of leaning stakes
    r = np.random.default_rng(4)
    for k in range(8):
        x, h = -5.3 + 1.5 * k, r.uniform(3.8, 6.0)
        s.hull([(x + a, -2.4, c) for a in (-0.5, 0.5) for c in (-0.35, 0.35)] + [(x + a + 0.2 * (k % 3 - 1), h - 1.5, c) for a in (-0.46, 0.46) for c in (-0.3, 0.3)] + [(x + 0.2, h, 0)], (OAK, OAK_DARK, 0x6A5445)[k % 3])
    for y in (1.2, 3.0):
        s.beam((-6.1, y, 0.45), (6.1, y + 0.2, 0.45), 0.55, ROPE if y > 2 else OAK, 4)
    seat("RW_STAKES", s)
    s = Host().crate((-1.6, -0.2, 0), 4.4, PLANK, BLACK, 8).crate((2.6, -0.2, 1.2), 3.2, PLANK_PALE, BLACK, -16).box((-1.4, 5.6, 0.1), (3.2, 2.8, 3.0), PLANK, yaw=-12).box((-1.4, 6.8, 0.1), (3.5, 0.5, 3.3), BLACK, yaw=-12).barrel((2.8, -0.3, -2.6), 1.8, 4.2, 0x7B5A3C, BLACK, 8)
    seat("RW_PILE", s)
    s = Host()  # cart with two broad loads that can be swapped
    s.box((0, 3.2, 0), (9, 0.6, 5.2), PLANK)
    for e in (-1, 1):
        s.hull([(x, y, e * 2.7 + z) for x, y in ((-4.6, 3.2), (4.6, 3.2), (5.4, 5.2), (-5.4, 5.2)) for z in (-0.2, 0.2)], PLANK_PALE)
        s.beam((0.4, 2.3, e * 3.0), (0.4, 2.3, e * 3.7), 5.0, BLACK, 10).beam((0.4, 2.3, e * 3.1), (0.4, 2.3, e * 4.1), 1.3, HOT, 6)
        s.beam((4.4, 3, e * 1.6), (11, 0.6, e * 1.3), 0.55, OAK, 5)
    seat("RW_CART", s)
    for k, x in enumerate((-2.4, 1.6)):
        t.kit.show("RW_CART", f"LOAD_{k + 1}", (x, 3.5, 0), SLOTS["WIDE"], "RW_WARE_SACK", kind="load")
    s = Host()  # log bench and a crooked planter
    s.beam((-4, 1.6, 0), (4, 1.7, 0), 1.6, PLANK_PALE, 6)
    for x in (-3, 3):
        s.beam((x, -1, 0.5), (x, 1.4, 0), 1.5, BLACK, 5)
    s.lathe([(1.4, -0.4), (1.9, 1.4), (1.6, 1.8)], (BLACK, OAK), 7, (6.4, 0, 0))
    for k in range(4):
        s.rock((6.4 + 0.8 * math.cos(k * 1.57), 2.2 + 0.4 * (k % 2), 0.8 * math.sin(k * 1.57)), (1.8, 1.7, 1.8), (LEAF, HOT, LEAF_DARK, MOSS)[k], k, 11)
    seat("RW_BENCH", s)
    s = Host()  # finger post
    s.beam((0, -2, 0), (0.4, 11, 0), 1.1, BLACK, 5)
    for k, (a, c) in enumerate(((10, PLANK_PALE), (130, HOT), (235, PLANK))):
        with s.at(0.25, 6 + 1.8 * k, 0, a):
            s.hull([(x, y, z) for x, y in ((-0.8, -0.7), (4.2, -0.7), (5.6, 0), (4.2, 0.7), (-0.8, 0.7)) for z in (0.4, 0.75)], c)
    horn(s, (0.4, 10.6, 0), (1.4, 0, 0), 2.6, 0.45)
    seat("RW_FINGERPOST", s)
    s = Host()  # split logs between stakes
    for k in range(9):
        row = (0, 0, 0, 0, 1, 1, 1, 2, 2)[k]
        i = (0, 1, 2, 3, 0, 1, 2, 0, 1)[k]
        s.beam((-2.2, 0.8 + 1.35 * row, -2.4 + 1.6 * i + 0.8 * row), (2.2, 0.8 + 1.35 * row, -2.4 + 1.6 * i + 0.8 * row), 1.55, (OAK, PLANK, 0x6A5445)[k % 3], 6)
    s.beam((0, -1.5, -3.6), (0, 5, -3.7), 0.6, BLACK, 4).beam((0, -1.5, 3.6), (0, 5, 3.7), 0.6, BLACK, 4)
    seat("RW_WOODPILE", s)
    s = Host()  # fen willow for the streets
    bough(s, [(0, -4, 0), (0.2, 0.6, 0), (-0.9, 6, 0.5), (0.4, 12, 0), (0.2, 17, -0.4)], [2.9, 2.0, 1.4, 1.1, 0.5], (BLACK, OAK_DARK, 0x6A5445), 8, 6, 0.12)
    crown = s.part("LEAVES", anim="Foliage", pivot=(0, 13, 0))
    for k in range(7):
        a, q = k * 0.9, 5.2 if k < 6 else 0
        c = np.array((q * math.cos(a), 16.5 + 1.6 * (k % 2) + (4 if k == 6 else 0), q * math.sin(a)))
        crown.rock(c, (9.5, 6.6, 9.5), (LEAF, LEAF_DARK, 0x6B9A4E)[k % 3], k, 20)
        if k < 6:
            for j in range(2):
                p = c + np.array((math.cos(a + j - 0.5), 0, math.sin(a + j - 0.5))) * 3.2
                crown.hull([p + v for v in ((0.8, 0, 0), (-0.6, 0, 0.5), (0, 0, -0.8), (0.5, -3.5, 0.2), (-0.5, -3.6, 0), (0.2, -7 - k % 3, 0.2))], (MOSS, LEAF)[j])
    seat("RW_WILLOW", s)

    s = Host()  # notice board
    for x in (-3.6, 3.6):
        s.beam((x * 1.1, -2, 0), (x, 8, 0), 1.0, BLACK, 5)
        horn(s, (x, 7.6, 0), (np.sign(x) * 1.4, 0, 0), 2.0, 0.4)
    s.box((0, 5, 0), (6.6, 4.6, 0.6), PLANK_PALE).box((0, 7.5, 0.3), (8, 0.7, 1.4), HOT)
    seat("RW_NOTICE", s)
    for k in range(6):
        t.kit.show("RW_NOTICE", f"PAPER_{k + 1}", (-2.1 + 2.1 * (k % 3), 2.95 + 2.1 * (k // 3), 0.32), (1.4, 1.8, 0.3), "RW_WARE_PAPER", kind="paper")
    lid = Piece().hull([(x, y, z) for x in (-2.1, 2.1) for y, z in ((0, 0), (0, 2.7), (0.9, 2.2), (1.2, 1.35), (0.9, 0.4))], PLANK)
    for x in (-1.5, 1.5):
        lid.hull([(x + e, y, z) for e in (-0.25, 0.25) for y, z in ((0, -0.1), (0, 2.85), (1.02, 2.3), (1.34, 1.35), (1.02, 0.3))], BLACK)
    t.mesh("RW_CHEST_LID", lid)  # hinge along X at the origin
    s = Host().box((0, 1.1, 0), (4.2, 2.2, 2.7), PLANK).box((0, 0.2, 0), (4.4, 0.5, 2.9), BLACK).box((0, 1.9, 1.4), (0.9, 1.0, 0.3), COPPER)
    s.hang("RW_CHEST_LID", (0, 2.2, -1.35))
    t.add("RW_CHEST", s)
    t.kit.show("RW_CHEST", "INSIDE", (0, 0.5, 0), SLOTS["WIDE"], kind="chest")


def yards(t):
    """What the open lots are made of."""
    seat = lambda name, s, **kw: t.add(name, s, seat="free", **kw)  # noqa: E731
    s = Host()  # raised bed: earth held by logs
    s.box((0, 0.3, 0), (13, 1.6, 5), 0x4A3F30)
    for z in (-2.7, 2.7):
        s.beam((-7, 0.7, z), (7, 0.7, z), 1.1, OAK, 5)
    for x in (-6.8, 6.8):
        s.beam((x, 0.6, -3), (x, 0.6, 3), 1.1, BLACK, 5)
    seat("RW_BED", s)
    for k in range(8):
        t.kit.show("RW_BED", f"PLANT_{k + 1}", (-5.1 + 3.4 * (k % 4), 1.05, -1.2 + 2.4 * (k // 4)), SLOTS["SMALL"], "RW_WARE_SPROUT", kind="plant")
    s = Host()  # training dummy: the body rocks on its post
    s.beam((0, -2, 0), (0, 3, 0), 1.0, BLACK, 5).rock((0.8, 0, 0.8), (2.2, 1.4, 2.0), STONE, 2, 12)
    d = s.part("BODY", anim="Sway", pivot=(0, 2, 0))
    d.lathe([(0.7, 2.4), (1.5, 3.6), (1.7, 5.4), (0.8, 6.4)], (REED, THATCH, REED), 8).rock((0, 7.4, 0), (2.2, 2.2, 2.2), THATCH_DARK, 4, 16)
    d.beam((-3.2, 5.6, 0), (3.2, 5.8, 0), 0.7, OAK, 5).lathe([(1.72, 4.0), (1.8, 4.6)], HOT, 8)
    horn(d, (0.8, 8.0, 0), (1.1, 0, 0), 1.5, 0.35)
    horn(d, (-0.8, 8.0, 0), (-1.1, 0, 0), 1.5, 0.35)
    seat("RW_DUMMY", s)
    s = Host()  # archery target on an easel
    for x in (-1.8, 1.8):
        s.beam((x * 1.3, -1, 0.8), (x * 0.4, 7.4, -0.6), 0.6, OAK, 4)
    s.beam((0, -1, -3), (0, 7, -0.5), 0.6, OAK, 4)
    f = s.part("FACE")
    for r, z, c in ((2.9, 0, THATCH_DARK), (2.3, 0.35, BONE), (1.6, 0.5, HOT), (0.7, 0.65, GLOW)):
        f.beam((0, 4.3, 0.2), (0, 4.4, 0.9 + z), r * 2, c, 10)
    seat("RW_TARGET", s)
    t.kit.show("RW_TARGET", "HIT", (0, 1.6, 1.4), (5, 5, 1), kind="target")
    s = Host()  # well under a horned hood
    s.lathe([(4.6, -2), (4.4, 2.4), (4.7, 3.0), (3.4, 3.0), (3.3, 0.4)], (STONE_DARK, STONE, 0x7B8374, DARK), 12)
    s.part("WATER", effect="Water").lathe([(3.4, 0.9), (0.2, 1.0)], WATER, 12)
    for e in (-1, 1):
        s.beam((e * 5, -2, 0), (e * 4.2, 12, 0), 1.4, BLACK, 5)
    s.beam((-5.4, 9, 0), (5.4, 9, 0), 0.9, OAK, 6).beam((0.4, 9, 0), (0.4, 4.6, 0), 0.2, ROPE, 4).lathe([(0.7, 3.2), (0.95, 4.8), (0.75, 4.8), (0.6, 3.6)], (PLANK, BLACK, DARK), 8, (0.4, 0, 0))
    thatch(s, (7.6, 6.2), 9, 11, 3, 16, (OLD, STRAW), curve=1.5, square=True, rods=False, rafters=False, seed=9)
    seat("RW_WELL", s)
    for k in range(2):  # boat graves: a prow standing in a mound
        s = Host()
        s.rock((0, -0.6, 0), (15, 4.4, 8), 0x4C6B48, 20 + k, 26)
        bow = [(-1.8, 0, 0.9), (1.8, 0, 0.9), (1.5, 5, 0.7), (-1.5, 5, 0.7), (0, 10 - 2 * k, 1.6), (0, 0, -0.9), (0, 6, -0.7)]
        s.hull([(z * 1.0 - 5, y, x) for x, y, z in bow], (DOOR, 0x6D553E)[k])
        s.beam((-5.6, 0, 0), (-5.2, 11 - 2 * k, 0), 0.8, BLACK, 5)
        horn(s, (-5.2, 10.6 - 2 * k, 0), (1.8, 0, 0), 2.2, 0.5)
        for j in range(7):
            a = j * 0.9
            s.rock((7.4 * math.cos(a), 0, 4.2 * math.sin(a)), (2, 1.8, 1.8), (STONE, STONE_DARK, 0x7B8374)[j % 3], j + 40, 12)
        seat(f"RW_GRAVE_{'AB'[k]}", s)
    s = Host()  # plinth for a statue
    s.lathe([(5, -3), (4.8, 1.2), (3.8, 1.4), (3.4, 4.8), (4.0, 5.4), (3.8, 6)], (STONE_DARK, STONE, STONE_DARK, STONE, HOT), 6)
    seat("RW_PLINTH", s)
    t.kit.show("RW_PLINTH", "HERO", (0, 6, 0), SLOTS["HERO"], "RW_WARE_SHIELD", kind="statue")
    s = Host()  # low trough stall for marsh ponies
    for x in (-8, 0, 8):
        s.beam((x, -3, -4), (x, 9, -4), 1.4, BLACK, 5).beam((x, -3, 4), (x, 11.5, 4), 1.4, OAK_DARK, 5)
    s.hull([(sx * 10.5, y, z) for sx in (-1, 1) for y, z in ((8.6, -7), (12.6, 7), (13.6, 6.6), (9.8, -7))], THATCH_DARK)
    for k in range(3):
        a, b = np.array((0, 13.7, 7.4)) + np.array((0, -3.9, -15)) * (k / 3), np.array((0, 13.7, 7.4)) + np.array((0, -3.9, -15)) * ((k + 1.2) / 3)
        x = np.linspace(-11, 11, 9)
        skirt(s, [b + (q, 0.4, 0) for q in x], [a + (q, 0.9, 0) for q in x], [(0, 0.96, -0.26)] * 9, (STRAW, OLD)[k % 2], 0.8, 0.9, 90 + k, False, -0.2)
    s.box((0, 4, -4), (17, 6, 0.6), PLANK).box((-4, 1.6, -2), (7, 1.6, 2), PLANK_PALE)
    s.rock((4.6, 0.6, -1.4), (5, 3.4, 3.6), THATCH, 4, 18)
    seat("RW_STABLE", s)


def watch():
    """Lookout on three heron legs, sixty studs tall: climbing pegs, a mid landing, a horned crow's nest with a bell-shaped lamp."""
    s = Host()
    for k in range(3):
        a = k * 2.094 + 0.5
        u = np.array((math.cos(a), 0, math.sin(a)))
        bough(s, [u * 13 - (0, 14, 0), u * 11.5 + (0, 2, 0), u * 9 + (0, 18, 0), u * 10.5 + (0, 25, 0), u * 6 + (0, 44, 0)], [2.3, 1.8, 1.5, 1.9, 1.3], (BLACK, OAK_DARK, OAK), 7, k, 0.08)
        s.beam(u * 9.2 + (0, 19, 0), u * 9.6 + (0, 21, 0), 4.2, HOT, 7)
        for j in range(3):  # claws
            b = a + (j - 1) * 0.7
            v = np.array((math.cos(b), 0, math.sin(b)))
            bough(s, [u * 11.5 + (0, 2.6, 0), u * 11.5 + v * 4 + (0, 1.4, 0), u * 11.5 + v * 7.4 - (0, 2.4, 0)], [1.5, 1.1, 0.2], BLACK, 5, j)
    s.lathe([(8.2, 0), (8.6, 0.6), (8.4, 1.2)], (BLACK, PLANK), 10, (0, 22, 0))
    s.lathe([(6.5, -3), (9.4, 0), (9.6, 1.2)], (OAK_DARK, PLANK), 10, (0, 44, 0))
    for k in range(10):
        a = k * 0.628
        u = np.array((math.cos(a), 0, math.sin(a)))
        s.hull([u * 9.4 + v for v in ((0.8, 44.6, 0.8), (-0.8, 44.6, -0.8), (0.8, 44.6, -0.8), (-0.8, 44.6, 0.8), (u[0] * 1.6, 50 + 1.4 * (k % 2), u[2] * 1.6))], OAK if k % 2 else BLACK)
    for k in range(17):  # spiral pegs up to the landing and on to the nest
        a, y = 0.5 + k * 0.62, 3.2 + 2.5 * k
        r = 6.8 if y < 21 else 6.0
        u = np.array((math.cos(a), 0, math.sin(a)))
        s.beam(u * 1.2 + (0, y, 0), u * r + (0, y + 0.3, 0), 1.5, PLANK if k % 2 else PLANK_PALE, 5)
    s.beam((0, -10, 0), (0, 56, 0), 3.0, OAK_DARK, 8)
    for k in range(3):
        a = k * 2.094
        s.beam((7 * math.cos(a), 45, 7 * math.sin(a)), (6 * math.cos(a), 55, 6 * math.sin(a)), 1.1, BLACK, 5)
    thatch(s, 11.6, 15, 53, 4, 18, (REED_BLACK, OLD), (0.8, 1), 1.6, rods=False, rafters=False, seed=33)
    horn(s, (0.8, 66.4, 1), (3, 0, 0), 5, 0.9, BLACK)
    s.hang("RW_GOURD", (3.4, 54, 0), scale=1.7)
    s.hang("RW_BANNER_LONG", (0, 43.6, 9.8), scale=2.0)
    return s


def kiln():
    """The smokers' chimney: a bent tower of black staves hooped in copper, always smoking, with ledges round it."""
    s = Host()
    rows = [(9, -8, 0), (8.2, 4, 0), (6.6, 16, 0.6), (5.2, 28, -0.6), (4.4, 38, -2.2), (5.4, 45, -3.4), (4.6, 47, -3.6)]
    loft(s, [[(x + r * (1.04 if k % 2 else 0.95) * math.cos(a), y, r * (1.04 if k % 2 else 0.95) * math.sin(a)) for k, a in enumerate(np.arange(14) * 2 * math.pi / 14)] for r, y, x in rows], lambda i, k: (OAK_DARK, BLACK, OAK)[(k * 2 + i) % 3])
    for y, r, x in ((9, 7.9, 0.25), (22, 6.1, 0), (34, 4.9, -1.5)):
        s.lathe([(r, 0), (r + 0.5, 0.6), (r, 1.4)], COPPER, 14, (x, y, 0))
    for k in range(9):
        a, y = k * 0.8, 6 + 4.4 * k
        x, r = np.interp(y, [q[1] for q in rows], [q[2] for q in rows]), np.interp(y, [q[1] for q in rows], [q[0] for q in rows])
        with s.at(x, y, 0, math.degrees(-a)):
            s.box((r + 1.6, 0, 0), (4.4, 1.0, 4.6), PLANK_PALE if k % 2 else PLANK).beam((r - 0.6, -3.2, 0), (r + 3, -0.4, 0), 0.9, BLACK, 4)
    for k in range(5):
        a = k * 1.257
        horn(s, (-3.4 + 5 * math.cos(a), 44.6, 5 * math.sin(a)), (2.6 * math.cos(a), 0, 2.6 * math.sin(a)), 5, 0.8, BLACK)
    s.box((0, 4, 8), (6, 8, 2), DARK)
    s.part("MOUTH_GLOW", anim="Flicker", effect="Embers").hull([(x, y, 9.05) for x, y in ((-2.2, 0.6), (2.2, 0.6), (1.6, 5), (-1.6, 5))] + [(0, 2, 9.25)], 0xE8812F)
    s.hang("RW_SMOKE_POT", (-3.6, 46.6, 0), scale=2.6)
    return s


def gate():
    """Where a road comes in: two bent bog oaks leaning to each other over the way, a chained skull-lamp between them, ledges to fight on."""
    s = Host()
    for e in (-1, 1):
        bough(s, [(e * 27, -9, 0), (e * 25.4, 3, 0), (e * 26.4, 14, 0.6), (e * 23, 26, 0), (e * 14, 35, -0.6), (e * 4, 37.5, 0), (e * -5, 42, 0)], [4.6, 3.6, 2.9, 2.5, 2.0, 1.4, 0.2], (BLACK, OAK_DARK, OAK, BLACK), 9, 3 + e, 0.11)
        bough(s, [(e * 24, 24, 0), (e * 28, 33, 1), (e * 26, 42, 0)], [1.8, 1.2, 0.1], BLACK, 7, 5 + e, 0.1)
        for j in range(4):
            a = j * 1.57 + 0.6
            u = np.array((math.cos(a), 0, math.sin(a)))
            bough(s, [np.array((e * 25.6, 4, 0)) + u, np.array((e * 25.6, 1, 0)) + u * 5, np.array((e * 25.6, -3, 0)) + u * 8], [2, 1.3, 0.3], OAK_DARK, 6, j)
        for y in (9, 10.6):
            s.beam((e * 25.9, y, 0.2), (e * 26.0, y + 1.0, 0.3), 7.2, ROPE if y < 10 else HOT, 9)
        s.box((e * 26, 15.6, 0.4), (11, 1.0, 10), PLANK)  # watch ledge with a stake wall
        for k in range(5):
            s.hull([(e * 26 - 4.8 + 2.4 * k + a, 15.6, 5 + c) for a in (-0.9, 0.9) for c in (-0.4, 0.4)] + [(e * 26 - 4.8 + 2.4 * k, 21.4 + (k % 2), 5.4)], (OAK, BLACK)[k % 2])
        for z in (-3.6, 4.4):
            s.beam((e * 26, 9, 0), (e * 26 + 3 * e, 15.4, z), 1.1, BLACK, 5)
        for k in range(5):  # steps up the outer side
            s.beam((e * 27, 2.6 + 2.6 * k, -1), (e * 27, 2.8 + 2.6 * k, -6.4), 1.3, PLANK_PALE, 5)
        s.hang("RW_BANNER_LONG", (e * 25.4, 13.6, 5.9), scale=1.7)
        s.hang("RW_BRAZIER", (e * 26.6, 16.1, -1.6))
    for e in (-1, 1):
        for k in range(5):
            p, q = np.array((e * 10 * (1 - k / 5) + e * 2, 36 - 1.5 * k, 0)), np.array((e * 10 * (1 - (k + 1) / 5) + e * 2, 34.5 - 1.5 * k, 0))
            s.beam(p, q, 0.6 if k % 2 else 0.85, IRON, 4)
    s.hang("RW_GOURD", (0, 30.4, 0), scale=2.8)
    s.beam((-2.6, 29, 0), (2.6, 29, 0), 0.9, BLACK, 5).beam((0, 29, 0), (0, 30.6, 0), 0.5, IRON, 4)
    return s


FLIGHTS = (3, 5, 7, 9.5, 12, 15)


def flight(rise):
    """Steps from a deck edge at the origin down along +Z."""
    s, n = Host(), max(2, round(rise / 1.35))
    run = rise * 1.12
    for k in range(n):
        s.box((0.1 * (k % 2), -rise * (k + 1) / (n + 1) - 0.45, run * (k + 0.5) / n), (7 - 0.3 * (k % 3), 0.9, run / n + 0.35), PLANK if k % 2 else PLANK_PALE)
    for e in (-1, 1):
        s.hull([(e * 3.7 + a, y, z) for a in (-0.5, 0.5) for y, z in ((-0.2, -0.4), (-1.8, -0.4), (-rise - 0.2, run + 0.4), (-rise - 2.4, run + 0.4), (-rise - 2.4, run - 1.4))], BLACK)
        s.beam((e * 3.7, -rise - 2.5, run + 0.4), (e * 3.9, -rise + 4.2, run + 0.5), 1.1, OAK_DARK, 5)
        s.beam((e * 3.88, -rise + 2.6, run + 0.46), (e * 3.9, -rise + 3.4, run + 0.48), 1.4, HOT, 5)
    return s


def bridge(span, drop):
    """Rope bridge from the origin along +X, down by drop at the far end: sagging planks, two hand ropes, horned posts."""
    s, n = Host(), max(5, round(span / 2.0))
    sag = min(1.6, span * 0.06)
    y = lambda t: -drop * t - sag * 4 * t * (1 - t)  # noqa: E731
    for k in range(n):
        t = (k + 0.5) / n
        roll = math.degrees(math.atan2(y(t + 0.02) - y(t - 0.02), 0.04 * span))
        s.box((span * t, y(t) + 0.1, 0.12 * (k % 3 - 1)), (span / n - 0.28, 0.5, 5.4 + 0.3 * (k * 2 % 3)), (PLANK, PLANK_PALE, 0x77604A)[k % 3], roll=roll)
    ts = np.linspace(0, 1, 6)
    for e in (-1, 1):
        for up, thick in ((0.0, 0.5), (3.4, 0.44)):
            for a, b in zip(ts, ts[1:]):
                s.beam((span * a, y(a) + up * (1 - 0.25 * math.sin(math.pi * a)), e * 2.6), (span * b, y(b) + up * (1 - 0.25 * math.sin(math.pi * b)), e * 2.6), thick, ROPE, 4)
        for a in ts[1:-1]:
            s.beam((span * a, y(a), e * 2.6), (span * a, y(a) + 3.4 * (1 - 0.25 * math.sin(math.pi * a)), e * 2.6), 0.26, ROPE, 3)
        for t0 in (0, 1):
            s.beam((span * t0, y(t0) - 1.6, e * 2.8), (span * t0, y(t0) + 4.6, e * 3.0), 1.1, BLACK, 5)
            horn(s, (span * t0, y(t0) + 4.3, e * 3.0), (0, 0, e * 1.2), 1.9, 0.42)
    return s


# ---------------------------------------------------------------- the town
def make(t):
    """Every mesh, shared pieces first: a host's own fits need them to exist."""
    t.add("RW_GOURD", gourd_lamp(), False, anim="Sway")
    stand_ins(t)
    t.mesh("RW_DOOR", door_leaf(4.7, 7.5, DOOR))
    t.mesh("RW_DOOR_WIDE", door_leaf(5.4, 7.5, CLOTH))
    t.mesh("RW_DOOR_WREATH", door_leaf(5.4, 7.5, CLOTH, True))
    t.mesh("RW_SMOKE_POT", smoke_pot(), effect="Smoke", emit=(0, 2.6, 0))
    t.mesh("RW_STILL_VENT", vent(), effect="Steam", emit=(0, 2.5, 0))
    t.mesh("RW_SPINNER", spinner(), False, anim="Spin")
    t.mesh("RW_PENNANT", pennant(), False, anim="Sway")
    t.mesh("RW_HERBS_SAGE", herbs(LEAF, 0x7C9A5E, GLOW, 1), False, anim="Sway")
    t.mesh("RW_HERBS_HEATHER", herbs(0x6E7F56, CLOTH, 0xA886B8, 2), False, anim="Sway")
    t.mesh("RW_EEL_TRAP", eel_trap(), False, anim="Sway")
    t.mesh("RW_APOTHECARY_SIGN", sign(), False, anim="Sway")
    t.mesh("RW_LILIES", lilies(), False, anim="Moored")
    t.add("RW_CAULDRON", tripod_pot())
    t.add("RW_FEN_LANTERN_CAGE", lantern_cage(), False, anim="Sway")
    # Everything on legs meets the ground by itself: its stilts run on down past the lowest of it.
    for name, build in (("RW_ROUND_HUT", round_hut), ("RW_LONGHOUSE", longhouse), ("RW_TIER_HOUSE", tier_house), ("RW_BOATHOUSE", boathouse), ("RW_SMALL_HUT", small_hut),
                        ("RW_APOTHECARY", apothecary), ("RW_FEN_LANTERN", tripod), ("RW_EEL_TRAPS", eel_rack), ("RW_LAMP", lamp), ("RW_NET", net),
                        ("RW_WASHING", washing), ("RW_FENLIGHT", fenlight)):
        t.add(name, build(), seat="free")
    t.add("RW_WALK", walk(False), seat="free")
    t.add("RW_WALK_STEPS", walk(True), seat="free")
    t.add("RW_PUNT", punt(), anim="Moored", pivot=(0, 0.6, 0))
    t.add("RW_POOL_LARGE", pool(3, 38, 26), seat="free")
    t.add("RW_POOL_SMALL", pool(8, 22, 17), seat="free")
    t.mesh("RW_PLAZA", plaza())
    t.mesh("RW_FENCE", wattle())
    t.mesh("RW_DRIFT_LOG", drift_log(), effect="Mist", emit=(0, 1, 0))
    t.mesh("RW_REEDS", reeds(), False, anim="Foliage")
    for k in range(3):
        t.mesh(f"RW_FOOTING_{'ABC'[k]}", footing(k + 1), k != 1)
    for j in range(2):  # the Fen Apothecary's shelves by the door
        for i in range(5):
            t.kit.show("RW_APOTHECARY", f"SHELF_{j + 1}_{i + 1}", (7.9 + i * 1.55, DECK + 1.42 + j * 4, 11.4), SLOTS["TALL"], "RW_WARE_BOTTLE")
    t.kit.show("RW_APOTHECARY", "KEEPER", (5, DECK, 11.6), (3, 6, 3), kind="stand")
    t.kit.show("RW_APOTHECARY", "CUSTOMER", (8, DECK, 14.4), (3, 6, 3), yaw=180, kind="stand")
    # The grown town
    small_things(t)
    shop_pieces(t)
    houses(t)
    for kind, wares, hot, seed, icon in (("FRUIT", ("SMALL", "FRUIT"), "RUST", 1, "FOOD"), ("CURIOS", ("SMALL", "RING"), "HOT", 2, "CURIOS"), ("FISH", ("WIDE", "FISH"), "TEAL", 3, "FOOD"), ("CLOTH", ("LONG", "ROLL"), "HOT", 4, "CLOTH")):
        booth(t, kind, wares, f"RW_AWNING_{hot}", seed, icon)
    street_things(t)
    yards(t)
    t.add("RW_WATCH", watch(), seat="free")
    t.add("RW_KILN", kiln(), seat="free")
    t.add("RW_GATE", gate(), seat="free")
    for k, rise in enumerate(FLIGHTS):
        t.add(f"RW_STEPS_{k + 1}", flight(rise), seat="free")


HOUSES = (("RW_ROUND_HUT", -122), ("RW_APOTHECARY", -89), ("RW_TIER_HOUSE", -56), ("RW_LONGHOUSE", -27), ("RW_ROUND_HUT", 0), ("RW_BOATHOUSE", 28), ("RW_LONGHOUSE", 91), ("RW_ROUND_HUT", 118), ("RW_TIER_HOUSE", 170))
HUTS = ((-118, -106, (-138, -63)), (46, 150, (92, 140)), (135, 113, (86, 137)), (-160, -22, (-146, -67)))
FEET = {"RW_ROUND_HUT": ((-10, 5), (10, -7), (-4, -13), (6, 14.6)), "RW_APOTHECARY": ((-15, 14.6), (14, -6), (-11, -15), (4, -20), (5, 14.6)), "RW_TIER_HOUSE": ((-10, -13), (10, -2.5), (0, -14), (10, 14.6)),
        "RW_LONGHOUSE": ((-9.6, -26), (9.6, -14), (0, -27), (-9.6, 14), (9.6, 7)), "RW_BOATHOUSE": ((-9, -13), (9, -2), (9, 14.6)), "RW_SMALL_HUT": ((-6.5, -7), (6.5, -7), (6.5, 9.4), (-7, 2), (0, -8))}


def lay(t):
    """Where it all stands, in studs from the town's centre."""
    t.put("RW_PLAZA", 0, 0, yaw=0, y=t.y, check=None)

    def polar(r, deg):
        return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))

    def gather(name, u, v, yaw):
        """Stones, silt and sedge round some of a house's legs, each on the real ground."""
        for k, (x, z) in enumerate(FEET[name][:3]):
            p = turn((x, 0, z), yaw)
            t.put(f"RW_FOOTING_{'ABC'[(k + int(abs(u))) % 3]}", u + p[0], v + p[2], yaw=k * 77 + u, scale=0.85 + 0.12 * (k % 3), sink=0.15, check=None)
    # The ring walk, in two runs between the roads. Steps on the segments listed.
    for start, count, stairs in ((-130, 10, (0, 2, 5, 8)), (82, 6, (1, 4))):
        for k in range(count):
            t.put("RW_WALK_STEPS" if k in stairs else "RW_WALK", *polar(RING, start + STEP * (k + 0.5)), y=t.y, check=None)
    for mesh, deg in HOUSES:
        u, v = polar(RING + HALF + PORCH, deg)
        t.put(mesh, u, v, y=t.y)
        gather(mesh, u, v, math.degrees(math.atan2(-u, -v)))
    t.put("RW_FEN_LANTERN", *polar(118, 144), scale=1.22, check=False)
    for u, v, face in HUTS:
        t.put("RW_SMALL_HUT", u, v, face=face)
        gather("RW_SMALL_HUT", u, v, math.degrees(math.atan2(face[0] - u, face[1] - v)))
    # Pools under and behind the houses, reeds at their edges
    for u, v, yaw, big in ((-20, -92, 10, 1), (60, -78, 50, 1), (92, -20, 80, 1), (-60, -84, 130, 0), (96, 30, 100, 0), (-8, 88, 5, 1), (-80, 20, 80, 0), (-66, 58, 40, 1), (-92, 66, 0, 0)):
        t.put("RW_POOL_LARGE" if big else "RW_POOL_SMALL", u, v, yaw=yaw, check=None)
        for k in range(4 if big else 2):
            a = math.radians(yaw * 1.7 + k * 97 + u)
            x, z = (17, 12) if big else (10, 8)
            b, q = math.radians(-yaw), (x * math.cos(a), z * math.sin(a))
            t.put("RW_REEDS", u + q[0] * math.cos(b) - q[1] * math.sin(b), v + q[0] * math.sin(b) + q[1] * math.cos(b), yaw=k * 80 + u, scale=(1.15, 0.8, 1, 0.65)[k], check=False)
    for u, v, yaw in ((-66, 60, 30), (94, -26, 100), (64, -82, 150)):
        t.put("RW_PUNT", u, v, yaw=yaw, y=t.y + 0.3, check=False)
    for (u, v), kind in zip(((-33, 24), (36, -20), (10, 44)), ("FRUIT", "CURIOS", "FISH")):
        t.put(f"RW_STALL_{kind}", u, v, check=False)
    for u, v, yaw in ((-49, 4, 80), (44, 12, 100), (-100, -76, 20), (74, 150, 120)):
        t.put("RW_EEL_TRAPS", u, v, yaw=yaw, check=False)
    for u, v in ((-49, 2), (-40, -46), (52, 42), (14, 50), (-76, -62), (-104, -24), (34, 92), (80, 86), (-134, -92), (94, 118)):
        t.put("RW_LAMP", u, v, check=False)
    for u, v, yaw in ((-107, -81, 26), (-101, -78, 26), (-95, -75, 26), (-89, -72, 26), (28, 101, -58), (31, 106, -58), (36, 115, -58), (39, 120, -58), (90, 97, -58), (93, 103, -58)):
        t.put("RW_FENCE", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((106, 48, 40), (-68, -98, 70), (122, 98, -30)):
        t.put("RW_NET", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((24, 108, 20), (-138, -112, 64), (-98, 36, 100)):
        t.put("RW_WASHING", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-36, -104, 20), (80, -92, 130), (104, -6, 70), (-54, 76, 200), (10, 106, 100), (-112, 88, 30)):
        t.put("RW_DRIFT_LOG", u, v, yaw=yaw, sink=0.2, check=False)
    for u, v, yaw in ((-2, -112, 0), (106, 14, 80), (-78, 74, 150), (34, -98, 210), (-122, -36, 60), (62, 128, 10)):
        t.put("RW_FENLIGHT", u, v, yaw=yaw, sink=0.1, check=False)


# Lot number (nearest the middle first) to building. Lots 0 and 1 touch the plaza and stay empty; the open ones are in OPEN.
SMITHS = {10: "SHOP_WEAPONS", 18: "CROOK_A", 36: "WORK_SMITH", 27: "HOOK_A", 31: "CROOK_B", 51: "HOOK_B", 5: "SHOP_TOOLS", 7: "SHOP_ARMOUR"}
FISHERS = {11: "HULL_A", 17: "HULL_B", 19: "HULL_A", 28: "CROOK_B", 42: "WORK_SMOKER", 44: "HULL_A", 56: "HULL_B", 38: "HULL_B", 20: "HORN_C"}
WEAVERS = {4: "SHOP_CLOTH", 6: "HOOK_A", 21: "WORK_WEAVER", 29: "HOOK_A", 32: "HOOK_B", 22: "HORN_B", 40: "HALL_WEAVERS"}
BREWERS = {3: "SHOP_FOOD", 13: "HALL_BREWERS", 23: "WORK_BREWER", 34: "HORN_C", 48: "HORN_A", 54: "HALL_GUARD"}
RICH = {14: "HALL_MOOT", 9: "HORN_B", 12: "SHOP_POTIONS", 15: "HORN_A", 24: "CROOK_A", 26: "HOOK_B", 43: "CROOK_A", 37: "HORN_B", 39: "HORN_A", 41: "HOOK_A", 49: "HORN_B", 46: "HOOK_B", 57: "HORN_C"}
POOR = {25: "HOOK_C", 35: "HOOK_C", 50: "CROOK_B", 52: "HOOK_C"}
LOTS = {**SMITHS, **FISHERS, **WEAVERS, **BREWERS, **RICH, **POOR}
OPEN = {2: "market", 8: "well", 16: "yard", 30: "garden", 47: "stable", 53: "graves", 33: "watch", 45: "watch", 55: "kiln"}
JOINED = ((4, 6), (10, 18), (18, 36), (17, 19), (19, 28), (20, 38), (21, 29), (21, 32), (26, 43), (27, 31), (34, 54), (41, 49))
SIZE = {"HOOK": "S", "CROOK": "S", "HULL": "M", "HORN": "L", "WORK": "L", "SHOP": "L", "HALL": "G"}


def grow(t):
    """The streets round the old middle: houses on their lots, steps, rope bridges, open lots, gates and street gear."""
    import build_land
    survey, r = prop_tools._survey, np.random.default_rng(7)
    level = lambda u, v: build_land.shape(survey, np.atleast_1d(u) + t.x, np.atleast_1d(v) + t.z)  # noqa: E731
    taken = []  # u, v, yaw, box of everything that stands somewhere

    def claim(mesh, u, v, yaw, scale=1.0, grow_=0.0):
        a, b, c, d = np.array(t.kit.meshes[mesh]["box"]) * scale
        taken.append((u, v, yaw, a - grow_, b - grow_, c + grow_, d + grow_))

    def clear(u, v, room):
        for x, z, yaw, a, b, c, d in taken:
            p = turn((u - x, 0, v - z), -yaw)
            if a - room < p[0] < c + room and b - room < p[2] < d + room:
                return False
        return t.road(u, v) > room * 0.7
    for p in t.kit.placements:
        if "of" not in p:
            claim(p["mesh"], p["at"][0] - t.x, p["at"][2] - t.z, p["yaw"], p["scale"])

    def put(mesh, u, v, yaw=0.0, scale=1.0, sink=0.0, room=None):
        if room is not None and not clear(u, v, room):
            return False
        t.kit.place(mesh, t.x + u, t.z + v, yaw, y=float(level(u, v)[0]), sink=sink, scale=scale)
        claim(mesh, u, v, yaw, scale)
        return True
    plan = prop_tools.lots("reedwick")
    spots = {}
    for i, kind in LOTS.items():  # floor heights first, since joined houses share them
        lot, size = plan[i], SIZE[kind.split("_")[0]]
        (w, z0, z1), yaw = DECKS[size], lot["yaw"]
        shift = turn((0, 0, lot["deep"] / 2 - 2.5 - z1), yaw)
        u, v = lot["x"] - t.x + shift[0], lot["z"] - t.z + shift[2]
        q = np.array([turn((a, 0, b), yaw) for a in np.linspace(-w / 2, w / 2, 7) for b in np.linspace(z0, z1, 7)])
        front = turn((0, 0, z1 + 5), yaw)
        base = max(float(level(u + front[0], v + front[2])[0]) + r.uniform(-1.6, 0.4), float(level(u + q[:, 0], v + q[:, 2]).max()) - DECK + 1.9)
        spots[i] = [u, v, yaw, size, base]
    for _ in range(3):
        for i, j in JOINED:
            if abs(spots[i][4] - spots[j][4]) < 2.6:
                spots[i][4] = spots[j][4] = max(spots[i][4], spots[j][4])
    for i, (u, v, yaw, size, base) in spots.items():
        w, z0, z1 = DECKS[size]
        t.kit.place(f"RW_{LOTS[i]}", t.x + u, t.z + v, yaw, y=base)
        taken.append((u, v, yaw, -w / 2 - 1, z0 - 1, w / 2 + 1, z1 + 1))
        # Steps to the ground: straight out, or along the front where the drop is long
        foot = lambda x, z: base + DECK - float(level(*(np.array((u, v)) + turn((x, 0, z), yaw)[[0, 2]]))[0])  # noqa: B023, E731
        rise = foot(0, z1 + 8)
        if rise < 10.4:
            pick = next(f for f in FLIGHTS if f >= rise - 0.5)
            at, face, box = (0, 0, z1), 0, (-4.5, z1, 4.5, z1 + pick * 1.12 + 2)
        else:
            e = 1 if foot(w / 2 - 2, z1 + 4) < foot(2 - w / 2, z1 + 4) else -1
            rise = foot(e * 5, z1 + 4)
            pick = next((f for f in FLIGHTS if f >= rise - 0.5), FLIGHTS[-1])
            at, face, box = (-e * min(w / 2 - 4, 8), 0, z1 + 3.9), 90 * e, (-w / 2, z1, w / 2, z1 + 8)
            if rise > 15.5:
                print("STEPS short", i, LOTS[i], round(rise, 1))
        p = turn(at, yaw)
        t.kit.place(f"RW_STEPS_{FLIGHTS.index(pick) + 1}", t.x + u + p[0], t.z + v + p[2], yaw + face, y=base + DECK)
        taken.append((u, v, yaw, *box))
    for i, j in JOINED:
        a, b = spots[i], spots[j]
        side = np.sign(turn((b[0] - a[0], 0, b[1] - a[1]), -a[2])[0])
        ends = [np.array((s[0], 0, s[1])) + turn((e * (DECKS[s[3]][0] / 2 - 0.3), 0, DECKS[s[3]][2] - 4), s[2]) for s, e in ((a, side), (b, -side))]
        p, q = ends if a[4] >= b[4] else ends[::-1]
        drop, d = abs(a[4] - b[4]), q - p
        span = float(math.hypot(d[0], d[2]))
        if drop > span * 0.62:
            print("BRIDGE too steep", i, j, round(span), round(drop, 1))
            continue
        name = f"RW_BRIDGE_{i}_{j}"
        t.add(name, bridge(span, drop), seat="free")
        t.kit.place(name, t.x + p[0], t.z + p[2], math.degrees(math.atan2(-d[2], d[0])), y=max(a[4], b[4]) + DECK)
        taken.append((p[0], p[2], math.degrees(math.atan2(-d[2], d[0])), 0, -3.5, span, 3.5))

    # Open lots, drawn in the lot's own axes: x, z, mesh, turn
    yards_ = {"market": ((-9, 3, "RW_STALL_CLOTH", 14), (9, 4, "RW_STALL_FISH", -12), (0, -12, "RW_STALL_CURIOS", 0), (-15, -9, "RW_NOTICE", 50), (14.5, -9, "RW_PILE", 20), (16, 14, "RW_HOOK_LAMP", 200)),
              "well": ((0, 0, "RW_WELL", 20), (-10, 6, "RW_BENCH", 60), (9.5, -7, "RW_PILE", 0), (10, 9, "RW_HOOK_LAMP", 230), (-8, -9, "RW_WILLOW", 0)),
              "yard": ((-9, 2, "RW_DUMMY", 10), (0, 0, "RW_DUMMY", -8), (9, 3, "RW_DUMMY", 5), (-8, -11, "RW_TARGET", 8), (2, -12, "RW_TARGET", -4), (12, -9, "RW_RACK", -30), (-14, -5, "RW_CHEST", 80), (14, 11, "RW_BRAZIER", 0), (-14, 11, "RW_BRAZIER", 0)),
              "garden": ((-9, 7, "RW_BED", 0), (8, 7, "RW_BED", 0), (-9, -3, "RW_BED", 0), (8, -3, "RW_BED", 0), (-10, -13, "RW_WILLOW", 0), (9, -13, "RW_WASHING", 10), (16, 13, "RW_FENLIGHT", 0)),
              "stable": ((0, -6, "RW_STABLE", 0), (11, 8, "RW_CART", 200), (-11, 8, "RW_WOODPILE", 80), (-13, -3, "RW_REEDS", 0)),
              "graves": ((-9, -3, "RW_GRAVE_A", 90), (9, -5, "RW_GRAVE_B", 100), (0, -11, "RW_GRAVE_A", 80), (0, 5, "RW_PLINTH", 0), (-13, 9, "RW_FENLIGHT", 0), (13, 8, "RW_FENLIGHT", 90), (-6, 13, "RW_BRAZIER", 0), (6, 13, "RW_BRAZIER", 0)),
              "watch": ((0, 0, "RW_WATCH", 0), (-14, 12, "RW_RACK", 30), (14, 12, "RW_BRAZIER", 0), (14, -12, "RW_PILE", 40), (-14, -12, "RW_WOODPILE", 10)),
              "kiln": ((0, -2, "RW_KILN", 0), (-13, 9, "RW_WOODPILE", 20), (14, 6, "RW_PILE", 70), (13, -12, "RW_NET", 30), (-13, -10, "RW_EEL_TRAPS", 100))}
    for i, kind in OPEN.items():
        lot = plan[i]
        for x, z, mesh, face in yards_[kind]:
            p = turn((x * min(1, lot["wide"] / 34), 0, z * min(1, lot["deep"] / 34)), lot["yaw"])
            put(mesh, lot["x"] - t.x + p[0], lot["z"] - t.z + p[2], lot["yaw"] + face, sink=0.2)

    # Gates over the two roads
    for r0, near in ((398, 57), (398, 201)):
        rows = [(t.road(r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))), a) for a in np.arange(near - 9, near + 9, 0.5)]
        a = math.radians(min(rows)[1])
        b = math.radians(min((t.road((r0 + 24) * math.cos(math.radians(c)), (r0 + 24) * math.sin(math.radians(c))), c) for c in np.arange(near - 9, near + 9, 0.5))[1])
        u, v = r0 * math.cos(a), r0 * math.sin(a)
        put("RW_GATE", u, v, math.degrees(math.atan2((r0 + 24) * math.cos(b) - u, (r0 + 24) * math.sin(b) - v)))

    # Lots: stakes along the front, household clutter at the sides and behind
    clutter = ("RW_WOODPILE", "RW_PILE", "RW_REEDS", "RW_FOOTING_B", "RW_WASHING", "RW_REEDS", "RW_NET", "RW_BENCH", "RW_EEL_TRAPS", "RW_DRIFT_LOG", "RW_CART")
    n = 0
    for i in LOTS:
        lot, (u, v, yaw, size, _) = plan[i], spots[i]
        w, (_, z0, z1) = lot["wide"], DECKS[size]
        def here(x, z, u=lot["x"] - t.x, v=lot["z"] - t.z, yaw=yaw):
            p = turn((x, 0, z), yaw)
            return u + p[0], v + p[2]
        for e in (-1, 1):
            put("RW_STAKES", *here(e * (w / 2 - 6.4), lot["deep"] / 2 + 0.6), yaw, room=0.3)
        for x, z, face in ((-w / 2 - 0.5, lot["deep"] / 2 - 7, 90), (w / 2 + 0.5, lot["deep"] / 2 - 7, -90), (-w / 2 + 6, -lot["deep"] / 2 - 2, 180), (w / 2 - 6, -lot["deep"] / 2 - 2.5, 170)):
            mesh = clutter[n % len(clutter)]
            n += put(mesh, *here(x, z), yaw + face + r.uniform(-12, 12), 0.95 if "REEDS" in mesh else 1.0, 0.25, room=2.6)

    # Streets: a lamp every fifty studs on alternate sides, something to look at between them
    gear = ("RW_WILLOW", "RW_BENCH", "RW_PILE", "RW_CART", "RW_FINGERPOST", "RW_WOODPILE", "RW_WILLOW", "RW_CHEST", "RW_NOTICE", "RW_FENLIGHT")
    lines = [(s["half"], [(x - t.x, z - t.z) for x, z in s["points"]]) for s in next(p for p in json.loads((prop_tools.ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8")) if p["name"] == "Reedwick")["streets"]]
    for near in (57, 201):
        lines.append((19, [min((t.road(d * math.cos(math.radians(a)), d * math.sin(math.radians(a))), d * math.cos(math.radians(a)), d * math.sin(math.radians(a))) for a in np.arange(near - 7, near + 9, 1.0))[1:] for d in range(110, 385, 12)]))
    m = 0
    for half, pts in lines:
        for k in range(1, len(pts) - 1, 2):
            (x0, z0), (x1, z1) = pts[k - 1], pts[k + 1]
            d = np.array((x1 - x0, z1 - z0)) / max(math.hypot(x1 - x0, z1 - z0), 1e-6)
            for e in ((1, -1) if (k // 2) % 4 < 2 else (-1, 1)):
                u, v = np.array(pts[k]) + np.array((-d[1], d[0])) * e * (half + 3.4)
                back = np.array((d[1], -d[0])) * e  # towards the street
                if k % 4 == 1:
                    if put("RW_HOOK_LAMP", u, v, math.degrees(math.atan2(-back[1], back[0])), room=1.6):
                        break
                elif put(gear[m % len(gear)], *(np.array((u, v)) - back * 1.6), math.degrees(math.atan2(back[0], back[1])), sink=0.15, room=3.6):
                    m += 1
                    break


def main():
    t = Fen("U", "town_reedwick")
    make(t)
    lay(t)
    grow(t)
    t.view("above", (-60, 200, 200), (0, 0, 0))
    t.view("road_south", (113, 173, 7), (8, 10, 20))
    t.view("square_north", (4, 32, 7), (0, -80, 24))
    t.view("square_west", (30, -16, 7), (-90, 60, 36))
    t.view("road_west", (-190, -86, 7), (-10, 0, 20))
    t.view("shop", (12, -26, 7), (0, -80, 24))
    t.view("walk", (56, -30, 15), (0, -70, 12))
    t.view("under", (72, -58, 6), (30, -96, 6))
    t.view("lantern", (-46, 20, 7), (-92, 66, 50))
    t.view("lantern_foot", (-128, 104, 7), (-95, 69, 22))
    t.view("hut", (74, 172, 7), (46, 150, 10))
    t.view("hut_low", (24, 164, 5), (46, 150, 8))
    t.view("behind", (-44, -122, 7), (-6, -84, 12))
    t.view("far", (420, 620, 60), (0, 0, 40))
    t.kit.finish()


if __name__ == "__main__":
    main()
