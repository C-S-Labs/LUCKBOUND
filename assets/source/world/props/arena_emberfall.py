"""Emberfall's three action spots, in countryside that is burning down now (docs/biomes/EMBERFALL.md): farm timber, straw,
fieldstone and black iron, with crimson cloth as the hot accent. Nothing volcanic.

ring   The Straw King: a stone threshing floor under a burning harvest effigy that leans over it with its scythe.
climb  The Warning Beacon: a split, leaning watchtower built like a torch, climbed by ledges, fire buckets and a treadwheel.
run    The Firebreak Dash: trestles over burning ditches, past a swinging log, a turning harrow and a burning wheel.

Each piece a game rule would touch is its own mesh, and show() marks its kind: trigger, hazard, launch, prize or spawn.
arena_sunscar.py uses the tools at the top. Heights below are above the levelled ground (LIFT over the planned level).
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
from prop_tools import Set, arenas, ground, turn  # noqa: E402
from town_saffron_wells import Work, drape, tube, wedge  # noqa: E402

LIFT = 0.7
STONE, STONE_DARK, ASHLAR, CHARSTONE = 0x857B6E, 0x635A50, 0x9F9585, 0x4C4541
TIMBER, TIMBER_LIGHT, CHAR, CHAR_GREY = 0x4A362B, 0x7F5A3C, 0x2E2725, 0x4A423E
IRON, IRON_LIGHT, STEEL, EDGE, BRASS = 0x35302F, 0x544C49, 0x77736F, 0xA7A097, 0xC98A3A
STRAW, STRAW_DARK, SINGED = 0xB9964A, 0x957435, 0x6B4A2A
CRIMSON, CRIMSON_DARK, HORN, BONE = 0xA6301F, 0x7C2419, 0xA58D66, 0xB9A47E
SOIL, ASH = 0x4E3D33, 0x625650
FLAME = (0xD84A20, 0xF06C28, 0xFB9430, 0xFFC04E)


# ---------------------------------------------------------------- tools
def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def basis(axis):
    """Two directions square to an axis and to each other."""
    axis = unit(axis)
    side = unit(np.cross(axis, (0, 1, 0) if abs(axis[1]) < 0.95 else (0, 0, 1)))
    return side, np.cross(axis, side)


def block(s, centre, size, color, cut=0.4, yaw=0, pitch=0, roll=0):
    """Box with its edges taken off."""
    half = np.array(size, float) / 2
    c = min(cut, half.min() * 0.8)
    pts = [np.array(k) * (half - [0 if i == j else c for i in range(3)])
           for k in ((a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)) for j in range(3)]
    return s.hull(s._set(pts, centre, yaw, pitch, roll), color)


def bundle(s, a, b, r, n, colors, seed=0, thick=None, loose=0.12, sides=5):
    """Logs bound side by side round the line a-b, ends uneven. r is one radius or one for each end."""
    rnd, a, b = np.random.default_rng(seed), np.array(a, float), np.array(b, float)
    (ra, rb), (u, v), run = (r if isinstance(r, tuple) else (r, r)), basis(b - a), b - a
    for k in range(n):
        t = 2 * math.pi * (k + rnd.uniform(-0.2, 0.2)) / n
        out, w = u * math.cos(t) + v * math.sin(t), (thick or 2.5 * max(ra, rb) / n * 1.25) * rnd.uniform(0.85, 1.15)
        e0, e1 = rnd.uniform(-loose, loose / 3), rnd.uniform(1 - loose / 3, 1 + loose)
        path = [a + run * e + out * (ra + (rb - ra) * e) * rnd.uniform(0.9, 1.08) for e in (e0, (e0 + e1) / 2, e1)]
        tube(s, path, [w, w * 0.92, w * 0.8], colors[rnd.integers(len(colors))], sides)
    return s


def hoop(s, centre, axis, r, wide, thick, color, sides=10):
    """Iron band round an axis."""
    centre, axis, (u, v) = np.array(centre, float), unit(axis), basis(axis)
    rows = []
    for t in np.arange(sides) * 2 * math.pi / sides:
        out = u * math.cos(t) + v * math.sin(t)
        rows.append([centre + out * q + axis * w for q, w in ((r, -wide / 2), (r + thick, -wide / 2), (r + thick, wide / 2), (r, wide / 2))])
    return s.strip(rows, color, True)


def sheaf(s, centre, axis, r0, r1, length, n, colors, seed=0, thick=0.5, arc=(0, 360), wide=1.5):
    """Ring of straw locks, bound at centre and spreading along the axis. Ends uneven."""
    rnd, centre, axis, (u, v) = np.random.default_rng(seed), np.array(centre, float), unit(axis), basis(axis)
    for k in range(n):
        t = math.radians(arc[0] + (arc[1] - arc[0]) * (k + rnd.uniform(0.2, 0.8)) / n)
        out, L = u * math.cos(t) + v * math.sin(t), length * rnd.uniform(0.72, 1.18)
        side, w = np.cross(axis, out), math.radians(abs(arc[1] - arc[0])) * max(r0, r1 * 0.7) / n * wide / 2
        mid, end = centre + axis * L * 0.55 + out * (r0 + (r1 - r0) * 0.72), centre + axis * L + out * r1 * rnd.uniform(0.9, 1.1) + side * rnd.uniform(-w, w)
        top = centre + out * r0
        s.hull([top - side * w * 0.8, top + side * w * 0.8, top + out * thick, mid - side * w, mid + side * w, mid + out * thick * 1.3, end], colors[rnd.integers(len(colors))])
    return s


def chain(s, a, b, size, color, sag=0.0):
    """Fat links from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / (size * 1.55)))
    pts = [a + (b - a) * t - np.array((0, sag * 4 * t * (1 - t), 0)) for t in np.linspace(0, 1, n + 1)]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        d, (u, v) = unit(q - p), basis(q - p)
        u, v = (u, v) if k % 2 else (v, u)
        half, wide, t = np.linalg.norm(q - p) * 0.66, size * 0.42, size * 0.15
        ring = [(-1, 0.45), (-0.5, 1), (0.5, 1), (1, 0.45), (1, -0.45), (0.5, -1), (-0.5, -1), (-1, -0.45)]
        rows = [[(p + q) / 2 + d * half * x * e + u * wide * y * e + v * w for e, w in ((0.72, -t), (1.1, -t), (1.1, t), (0.72, t))] for x, y in ring]
        s.strip(rows, color, True)
    return s


def blade(s, path, inward, widths, thick, steel, edge, back=IRON):
    """Curved blade: a thick back along the path, a sharp edge on the inward side."""
    path, rows = [np.array(p, float) for p in path], []
    for i, (p, w) in enumerate(zip(path, widths)):
        t = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        into = np.array(inward[i] if isinstance(inward, list) else inward, float)
        into = unit(into - t * np.dot(into, t))
        side = np.cross(t, into) * thick / 2 * (0.35 + 0.65 * w / max(widths))
        rows.append([p + side, p + into * w * 0.62 + side * 0.7, p + into * w, p + into * w * 0.62 - side * 0.7, p - side])
    n, m = 5, len(rows)
    tones = [(steel, edge, edge, steel, back)[k] for _ in range(m - 1) for k in range(n)]
    faces = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(m - 1) for k in range(n)]
    return s.solid([p for r in rows for p in r], faces + [list(range(n)), list(range((m - 1) * n, m * n))], tones + [back, edge])


def fire(r, h, seed=0, n=7, lean=(0.0, 0.0), tones=FLAME):
    """A blaze as three nests of curling tongues, pale and tall in the middle."""
    s, rnd = Work(), np.random.default_rng(seed)
    for ring, (out, tall, fat, color) in enumerate(((0.8, 0.5, 0.36, tones[0]), (0.45, 0.76, 0.34, tones[1]), (0.12, 1.0, 0.3, tones[2]))):
        count = (n, max(3, n - 3), 2)[ring]
        for k in range(count):
            a = 2 * math.pi * (k + rnd.uniform(-0.25, 0.25) + ring * 0.4) / count
            d, H, bend = np.array((math.cos(a), 0, math.sin(a))), h * tall * rnd.uniform(0.75, 1.1), rnd.uniform(-0.3, 0.3)
            side = np.array((-d[2], 0, d[0])) * bend * r
            path = [d * r * out * f + side * g + np.array((lean[0] * t * t, H * t, lean[1] * t * t)) for t, f, g in ((-0.06, 0.8, 0), (0.22, 1.1, 0.5), (0.5, 0.95, -0.3), (0.76, 0.6, 0.7), (1, 0.75, 1.5))]
            tube(s, path, [r * fat * f for f in (0.7, 1.0, 0.75, 0.38, 0)], color, 5)
    for k in range(4):  # sparks
        a = rnd.uniform(0, 6.28)
        s.rock((math.cos(a) * r * 0.7, h * rnd.uniform(0.7, 1.15), math.sin(a) * r * 0.7), (r * 0.12,) * 3, tones[3], k, 6)
    return s


class Spot:
    """One levelled action spot: put() places things in its own axes, heights above the ground there."""

    def __init__(self, kit, biome, kind, yaw=0):
        self.kit, self.yaw = kit, yaw
        self.row = next(a for a in arenas(biome) if a["kind"] == kind)
        self.at = np.array((self.row["x"], self.row["level"] + LIFT, self.row["z"]))

    def world(self, p):
        return turn(p, self.yaw) + self.at

    def put(self, mesh, x=0, y=0, z=0, yaw=0, scale=1.0):
        p = self.world((x, y, z))
        self.kit.place(mesh, p[0], p[2], self.yaw + yaw, y=p[1], scale=scale)

    def drop(self, mesh, x, z, yaw=0, scale=1.0, sink=0.2):
        """On the land as it really lies there."""
        p = self.world((x, 0, z))
        self.kit.place(mesh, p[0], p[2], self.yaw + yaw, sink=sink, scale=scale)

    def view(self, name, camera, target):
        self.kit.view(name, tuple(self.world(camera)), tuple(self.world(target)))


def floor(rings, top, colors, under, seed=0, joint=0.12, deep=1.6):
    """Round paving of wedge stones with real joints. rings are (inner radius, outer radius, stones, colour index)."""
    s, rnd = Work(), np.random.default_rng(seed)
    s.lathe([(rings[-1][1] - 0.5, -3), (rings[-1][1] - 0.3, top - 0.3)], under, 32)
    for r0, r1, n, tone in rings:
        cuts = np.cumsum(rnd.uniform(0.75, 1.25, n))
        cuts = cuts / cuts[-1] * 2 * math.pi + rnd.uniform(0, 1)
        for a, b in zip(np.append(cuts[-1] - 2 * math.pi, cuts[:-1]), cuts):
            gap = joint / max(r0, 2)
            wedge(s, r0 + joint, r1 - joint, a + gap, b - gap, top - deep, top + rnd.uniform(-0.1, 0.06), colors[tone][rnd.integers(len(colors[tone]))])
    return s


# ---------------------------------------------------------------- pieces all three spots share
def shared(kit):
    kit.mesh("AE_FIRE_L_GLOW", fire(3.2, 11, 1, 8), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("AE_FIRE_M_GLOW", fire(1.9, 6, 2, 7), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("AE_FIRE_S_GLOW", fire(1.0, 3.2, 3, 5), solid=False, anim="Flicker", effect="Fire")

    s = Work()  # iron fire basket on a tripod of horns
    for k in range(3):
        a = 2 * math.pi * k / 3
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * 3.0, -1.2, d * 3.0), (c * 1.9, 2.4, d * 1.9), (c * 1.5, 4.6, d * 1.5), (c * 2.9, 6.6, d * 2.9), (c * 2.7, 8.2, d * 2.7)], [0.42, 0.4, 0.42, 0.34, 0], IRON, 5)
    s.lathe([(0.7, 3.9), (1.7, 4.5), (2.3, 5.9), (2.0, 5.95), (1.3, 4.9)], (IRON, IRON_LIGHT, IRON, CHAR), 10)
    hoop(s, (0, 2.4, 0), (0, 1, 0), 1.7, 0.4, 0.3, IRON_LIGHT, 9)
    for k in range(4):
        s.beam((math.cos(k * 1.6) * 1.5, 5.3, math.sin(k * 1.6) * 1.5), (-math.cos(k * 1.6) * 0.9, 6.0, -math.sin(k * 1.6) * 1.2), 0.65, CHAR, 5)
    kit.mesh("AE_BRAZIER", s, seat="free")
    kit.fit("AE_BRAZIER", "AE_FIRE_M_GLOW", (0, 5.2, 0))

    s = Work()  # stand-in prize: a plain cup
    s.lathe([(0.9, 0), (0.9, 0.3), (0.3, 0.7), (0.3, 1.4), (1.0, 2.2), (1.15, 3.2)], 0x9A8458, 8)
    kit.mesh("AE_PRIZE", s, solid=False)
    s = Work()
    block(s, (0, 0.5, 0), (6, 2.0, 6), STONE_DARK, 0.5)
    block(s, (0, 1.9, 0), (4.6, 1.2, 4.6), STONE, 0.4, 45)
    s.lathe([(1.9, 2.2), (1.3, 3.0), (1.2, 4.0), (1.9, 4.7), (1.9, 5.2)], (ASHLAR, STONE, ASHLAR, STONE_DARK), 8)
    for k in range(4):
        with s.at(yaw=45 + 90 * k):
            tube(s, [(0, 1.8, 2.6), (0, 3.6, 3.1), (0, 5.2, 2.5), (0, 6.4, 2.6)], [0.5, 0.45, 0.3, 0], IRON, 5)
    kit.mesh("AE_PLINTH", s, seat="free")
    kit.show("AE_PLINTH", "PRIZE", (0, 5.2, 0), (3, 4, 3), "AE_PRIZE", kind="prize")

    s = Work()  # pressure plate to stand on
    s.lathe([(3.0, 0), (3.0, 0.35), (2.6, 0.6)], (IRON, IRON_LIGHT), 8)
    for k in range(4):
        with s.at(yaw=k * 90):
            s.hull([(0, 0.5, 0.4), (-0.7, 0.5, 1.4), (0.7, 0.5, 1.4), (0, 0.5, 2.4), (0, 0.85, 1.4)], CRIMSON)
    kit.mesh("AE_PLATE", s, anim="Pulse", effect="Glow", seat="free")
    kit.show("AE_PLATE", "TRIGGER", (0, 0.6, 0), (6, 6, 6), kind="trigger")


    s, rnd = Work(), np.random.default_rng(19)  # ground the fire has crossed: a low black mound, stubble, the last tongues
    edge = [(math.cos(t) * q, math.sin(t) * q * 0.72) for t, q in zip(np.arange(13) * 2 * math.pi / 13, rnd.uniform(8, 13, 13))]
    mid = [(x * 0.55 + rnd.uniform(-0.6, 0.6), z * 0.55 + rnd.uniform(-0.6, 0.6)) for x, z in edge]
    pts, n = [(x * 1.1, -1.5, z * 1.1) for x, z in edge] + [(x, -0.05, z) for x, z in edge] + [(x, 0.45, z) for x, z in mid] + [(0, 0.6, 0)], 13
    faces = [[k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j] for k in (0, 1) for j in range(n)]
    faces += [[2 * n + j, 2 * n + (j + 1) % n, 3 * n] for j in range(n)] + [list(range(n))]
    s.solid(pts, faces, [(SOIL, 0x3E302A)[j % 2] for j in range(n)] + [(CHAR, 0x3B312D, SOIL)[rnd.integers(3)] for j in range(n)] + [(CHAR, 0x352C29)[j % 2] for j in range(n)] + [CHAR])
    for k in range(9):
        t, q = rnd.uniform(0, 6.28), rnd.uniform(1, 8)
        sheaf(s, (math.cos(t) * q, 0.1, math.sin(t) * q * 0.7), (rnd.uniform(-0.3, 0.3), 1, rnd.uniform(-0.3, 0.3)), 0.25, 1.1, 2.2, 5, (CHAR, CHAR_GREY, SINGED), 400 + k, 0.3)
    tube(s, [(-3.4, 0.7, 1), (0.6, 1.1, 2.2), (4, 0.6, 1.4)], [0.7, 0.6, 0.4], CHAR_GREY, 5)
    kit.mesh("AE_BURN", s, solid=False, seat="free")
    s = Work()
    for k, (x, z, h) in enumerate(((-9, 2.2, 1.7), (-7.4, 3.6, 2.9), (-6, 4.4, 1.9), (-3.6, 5.6, 3.5), (-2, 6.0, 2.0), (0.4, 6.4, 2.7), (1.8, 6.2, 1.6), (4.4, 5.6, 2.3))):
        bend = (0.5, -0.35)[k % 2]
        tube(s, [(x, -0.3, z), (x + bend, h * 0.3, z), (x - bend * 0.6, h * 0.65, z + 0.2), (x + bend, h, z + 0.4)], [0.7, 0.85, 0.42, 0], FLAME[(0, 2, 1)[k % 3]], 4)
    kit.mesh("AE_BURN_FRONT_GLOW", s, solid=False, anim="Flicker", effect="Fire")
    kit.fit("AE_BURN", "AE_BURN_FRONT_GLOW")


def burns(spot, rows):
    """Burnt patches with a creeping flame front, along (x, z, scale) rows."""
    for k, (x, z, size) in enumerate(rows):
        spot.drop("AE_BURN", x, z, 77 * k, size, 0)


# ---------------------------------------------------------------- the ring
def king(kit):
    """The Straw King, facing +Z, feet at y = 0. Its legs carry everything else."""
    wood, straw = (TIMBER, CHAR, CHAR_GREY, 0x3B2C25), (STRAW, STRAW_DARK, 0xA98540)
    s = Work()
    for x in (-1, 1):
        ankle, knee, hip = (x * 12, -1.5, 1), (x * 11, 17, 5), (x * 5.5, 33, 0)
        bundle(s, ankle, knee, (4.2, 3.4), 8, wood, 3 + x)
        bundle(s, knee, hip, (3.6, 4.4), 8, wood, 13 + x)
        hoop(s, (x * 11.6, 7, 2.9), np.subtract(knee, ankle), 4.6, 1.4, 0.7, IRON)
        for t in range(6):  # spikes on the shin band
            a = math.pi * t / 5
            tube(s, [(x * 11.6 + math.cos(a) * 5, 7, 2.9 + math.sin(a) * 5), (x * 11.6 + math.cos(a) * 8, 8, 2.9 + math.sin(a) * 8)], [0.8, 0], IRON_LIGHT, 5)
        sheaf(s, (x * 11, 19, 5), (0, -1, 0.1), 3.9, 6.6, 8, 15, straw, 5 + x)
        hoop(s, (x * 11, 18.6, 5), (x * -0.1, 1, 0), 4.4, 1.2, 0.7, CRIMSON_DARK)
        for t in (-50, -15, 20, 55):  # root toes
            a = math.radians(t)
            tube(s, [(x * 12 + math.sin(a) * 2, 3.2, 1 + math.cos(a) * 2), (x * 12 + math.sin(a) * 6.5, 2.6, 1 + math.cos(a) * 6.5), (x * 12 + math.sin(a) * 10, -1, 1 + math.cos(a) * 10)], [1.9, 1.5, 0.4], wood[abs(t) % 3], 6)
    sheaf(s, (0, 34, 0), (0, -1, 0), 6.5, 13.5, 17, 24, (SINGED, STRAW_DARK, CHAR_GREY), 8, 0.8)
    sheaf(s, (0, 36, 0), (0, -1, 0), 6.5, 12, 12, 22, straw, 9, 0.8)
    s.lathe([(7.4, 32.6), (8.3, 33.4), (8.3, 36), (7.2, 36.8)], (IRON, IRON_LIGHT, IRON), 12)
    s.hull([(-3.2, 37, 8.2), (3.2, 37, 8.2), (-2.4, 32.5, 8.6), (2.4, 32.5, 8.6), (0, 29.5, 9), (0, 35, 10)], BRASS)
    kit.mesh("AE_KING_LEGS", s, seat="free")

    s = Work()  # chest: ribs of bent timber round an open furnace of a heart
    bundle(s, (0, 34, -3.5), (0, 60, -1), 2.2, 6, wood, 21)
    for k, (y, r, deep) in enumerate(((39, 7.4, 7), (43.5, 9.2, 8.4), (48, 10.8, 9.2), (52.5, 11.6, 9.2))):
        for x in (-1, 1):
            path = [(x * math.sin(a) * r, y + 1.6 * math.sin(a) - a * 0.5, 0.5 - math.cos(a) * deep) for a in (0.15, 0.7, 1.3, 1.9, 2.45, 2.8)]
            tube(s, path, [1.5, 1.45, 1.35, 1.25, 1.0, 0.35], wood[(k + (x > 0)) % 4], 6)
    tube(s, [(-23, 54, 3), (-17, 58.5, 2), (-9, 61, 1.5), (0, 58.5, 2.5), (9, 61, 1.5), (17, 58.5, 2), (23, 54, 3)], [1.6, 2.6, 3.0, 2.8, 3.0, 2.6, 1.6], TIMBER_LIGHT, 8)  # an ox yoke for shoulders
    for x in (-1, 1):
        hoop(s, (x * 12.5, 60.1, 1.7), (1, x * -0.25, 0), 3.0, 1.6, 0.6, IRON)
        sheaf(s, (x * 17, 60, 2), (x * 0.75, -0.75, 0.05), 2.6, 9, 13, 16, straw, 30 + x, 0.8)
        sheaf(s, (x * 15.5, 61, 2), (x * 0.7, -0.6, 0.05), 2.2, 7.5, 8.5, 13, (STRAW, 0xC6A558), 40 + x, 0.8)
        for k, (h, out) in enumerate(((8, 4), (11, 8), (7.5, 11.5))):
            tube(s, [(x * (11.5 + k * 3.4), 60.5 - k, 1), (x * (11.5 + k * 3.4 + out * 0.3), 60.5 - k + h * 0.55, 0), (x * (11.5 + k * 3.4 + out * 0.8), 60.5 - k + h, 1)], [1.2, 0.9, 0], IRON, 6)
        chain(s, (x * 9, 58, 5.5), (x * 1.6, 41, 11), 2.4, IRON_LIGHT, 2)
    kit.mesh("AE_KING_CHEST", s, seat="free")

    s = Work()  # head: an iron-bound plank mask, origin at the neck
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((2.6, -1, 3), (4.6, 4, 4.4), (5.2, 9, 4.2), (4.4, 13, 2.2), (4.6, 9, -4), (3.2, 1, -3))], CHAR)
    for k in range(5):  # face boards, ends broken into teeth
        x, low = (k - 2) * 2.0, (2.2, 0.2, 2.6, -0.2, 1.8)[k]
        s.hull([(x + e, y, z + d) for e in (-0.92, 0.92) for y, z in ((3.6 + low * 0.3, 5.0 - abs(k - 2) * 0.25), (6.2, 5.3 - abs(k - 2) * 0.45)) for d in (-0.8, 0.4)], wood[(k + 1) % 4])
        s.hull([(x + e * 0.92, 1.6, 4.9 - abs(k - 2) * 0.3) for e in (-1, 1)] + [(x + e * 0.92, 1.6, 3.4) for e in (-1, 1)] + [(x, -1.6 - low * 0.4, 5.1 - abs(k - 2) * 0.3)], (TIMBER_LIGHT, TIMBER)[k % 2])
    for x in (-1, 1):  # the scowl
        s.hull([(x * a, y, z) for a, y, z in ((0.2, 8.4, 5.2), (0.2, 10.4, 4.8), (6.4, 11.4, 3.6), (6.8, 13.4, 2.2), (0.2, 8.4, 7.0), (0.2, 10.2, 6.6), (6.4, 11.6, 5.6), (6.6, 13.2, 4.6))], TIMBER)
        tube(s, [(x * 3.8, 11.5, 0.5), (x * 9.5, 13, 0), (x * 14.5, 17.5, 0.5), (x * 16, 24, 2.5), (x * 14, 30, 5)], [2.3, 2.1, 1.7, 1.05, 0], HORN, 8)
        for t, r in ((7.2, 2.2), (12, 1.95)):
            hoop(s, (x * t, 12.4 + (t - 7) * 0.62, 0.1), (x, 0.35 + (t - 7) * 0.1, 0), r, 1.0, 0.45, IRON)
        s.hull([(x * 4.3, y, z) for y, z in ((2, 3.6), (8.5, 4.2), (2, -2), (9, -3))] + [(x * 5.7, y, z) for y, z in ((3, 2.8), (8.6, 3.4), (3, -1.4), (8.6, -2.4))], IRON_LIGHT)
    for k in range(5):  # harrow crown
        a = math.radians((k - 2) * 30)
        tube(s, [(math.sin(a) * 4, 11.8, math.cos(a) * 3.2 - 0.6), (math.sin(a) * 5, 16.6 + (2 - abs(k - 2)) * 1.6, math.cos(a) * 4.4)], [1.0, 0], IRON_LIGHT, 5)
    s.lathe([(4.9, 11.2), (5.2, 12.8)], IRON, 10, (0, 0, -0.6), 0.86)
    sheaf(s, (0, 12.5, -2), (0, -0.7, -0.7), 3.4, 8, 14, 13, straw, 50, 0.9)
    sheaf(s, (0, 1.4, 1.4), (0, -1, 0.12), 2.6, 4.6, 9, 13, straw, 51, 0.7)
    kit.mesh("AE_KING_HEAD", s, solid=False, anim="Sway")
    s = Work()
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, y, z in ((0.9, 7.2, 5.0), (4.6, 9.9, 4.4), (4.2, 7.3, 4.6), (2.2, 6.4, 4.9), (1.2, 7.3, 5.9), (4.2, 9.4, 5.2), (3.6, 7.4, 5.4))], FLAME[3])
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.9, 3.6, 4.4), (3.0, 1.6, 4.2), (3.9, 3.6, 3.6), (3.0, 1.4, 3.4))], FLAME[1])
    kit.mesh("AE_KING_FACE_GLOW", s, solid=False, anim="Pulse", effect="Glow")
    kit.fit("AE_KING_HEAD", "AE_KING_FACE_GLOW")

    for name, x, elbow, hand, down in (("AE_KING_ARM_REACH", 1, (31, 47, 12), (23, 50, 29), False), ("AE_KING_ARM_LEAN", -1, (-34, 36, 11), (-24, 10.5, 24), True)):
        s, shoulder = Work(), np.array((x * 21, 55.5, 3))  # origin at the shoulder
        e, h = np.array(elbow) - shoulder, np.array(hand) - shoulder
        bundle(s, (0, 0, 0), e, (2.4, 2.1), 6, wood, 60 + x)
        bundle(s, e, h, (2.5, 1.8), 6, wood, 70 + x)
        s.rock(e, (6.2, 6.2, 6.2), TIMBER, 6 + x, 16)
        tube(s, [e, e + unit(e - h / 2) * 4.5, e + unit(e - h / 2) * 8 + (0, 2, 0)], [1.6, 1.0, 0], IRON, 6)
        along = unit(h - e)
        hoop(s, h - along * 5.5, along, 2.6, 3.6, 0.6, IRON)
        sheaf(s, h - along * 7.5, -along, 2.7, 5.6, 8, 14, straw, 80 + x, 0.7)
        block(s, h, (4.6, 3.2, 4.6), TIMBER, 0.8, pitch=0 if down else 20)
        for k in range(4):
            f = (k - 1.5) * 1.35
            if down:  # fingers hooked over the kerb
                path = [h + (f, 0.4, 1.4), h + (f * 1.3, 0.2, 5.0), h + (f * 1.45, -4.2, 7.6), h + (f * 1.5, -6.6, 7.0)]
            else:  # closed round the shaft
                path = [h + (f, 1.0, 1.6), h + (f, -0.6, 4.4), h + (f, -3.2, 3.6), h + (f, -3.8, 0.8)]
            tube(s, path, [1.0, 1.0, 0.8, 0.15], wood[k], 5)
        kit.mesh(name, s, solid=not down, anim="Sway", seat="free")

    s, head = Work(), np.array((-38, 9, 20))  # scythe, origin in the fist
    along = unit(head)
    tube(s, [along * -24 + (0, 1.5, 0), along * -8, along * 12, head * 1.04], [1.1, 1.25, 1.2, 1.35], TIMBER_LIGHT, 7)
    for t in (-23, -4.5, 4.5, 38):
        hoop(s, along * t, along, 1.15, 1.6, 0.45, IRON)
    tube(s, [along * 14, along * 14 + (1, -4.5, 1)], [0.9, 0.7], TIMBER, 6)
    down = unit(np.array((0, -1, 0)) + along * along[1])
    path = [head + down * 33 * math.sin(t) - along * 30 * (1 - math.cos(t)) for t in np.linspace(-0.12, 1.45, 10)]
    inward = [unit(head - along * 30 - p) for p in path]
    blade(s, path, inward, [5, 7.4, 8.2, 8.2, 7.8, 7.0, 5.9, 4.4, 2.5, 0.2], 1.5, STEEL, EDGE)
    for t in (1, 3, 5):  # notches of rust and rivets on the back
        block(s, path[t] + inward[t] * 1.3, (1.9, 1.9, 1.9), IRON, 0.5)
    block(s, head, (4.4, 4.4, 4.4), IRON, 0.9)
    tube(s, [head, head + along * 4, head + along * 8 + (0, 2.5, 0)], [1.7, 1.1, 0], IRON_LIGHT, 6)
    kit.mesh("AE_KING_SCYTHE", s, solid=False, anim="Sway")

    s = Work()  # torn cloak, origin between the shoulders
    burnt = lambda i, j: CHAR if j == 6 or (j == 5 and i % 3) else (CRIMSON, CRIMSON_DARK)[i % 2]  # noqa: E731
    drape(s, (-18, 0, 0), (18, 0, 0), (27, -47, -13), (-27, -47, -13), burnt, 8, 7, 5, 1.6, (0, 0, -1), 0.4)
    for k in range(9):  # tatters
        x = -24 + k * 6
        s.hull([(x + e, -46, -13 + d) for e in (-2.6, 2.6) for d in (-0.2, 0.3)] + [(x + (k % 3 - 1), -52 - (k * 5) % 7, -13.5)], CHAR)
    kit.mesh("AE_KING_CLOAK", s, solid=False, anim="Sway")
    s = fire(5.2, 15, 7, 9)
    s.rock((0, 1.5, 0), (10, 8, 9), FLAME[1], 4, 18)
    kit.mesh("AE_KING_HEART_GLOW", s, solid=False, anim="Pulse", effect="Fire")
    s = Work()  # tether, from a ground stake up to the belt
    for a, b in ((-0.4, 1.7), (0.5, -1.5)):
        tube(s, [(a, -3, 0), (b, 5.4, -1.4)], [1.1, 0.5], IRON, 6)
    chain(s, (0, 2.2, 0), (0, 32, 19), 3.2, IRON_LIGHT, 4)
    kit.mesh("AE_TETHER", s, seat="free")

    legs = "AE_KING_LEGS"
    kit.fit(legs, "AE_KING_CHEST")
    kit.fit(legs, "AE_KING_HEAD", (0, 60, 7))
    kit.fit("AE_KING_ARM_REACH", "AE_KING_SCYTHE", (2, -5.5, 26))
    kit.fit(legs, "AE_KING_ARM_REACH", (21, 55.5, 3))
    kit.fit(legs, "AE_KING_ARM_LEAN", (-21, 55.5, 3))
    kit.fit(legs, "AE_KING_CLOAK", (0, 60, -2))
    kit.fit(legs, "AE_KING_HEART_GLOW", (0, 41, 1.5))
    kit.fit(legs, "AE_FIRE_L_GLOW", (-15, 61, 0))
    kit.fit(legs, "AE_FIRE_L_GLOW", (5, 34, -9), 40, 0.8)
    kit.fit(legs, "AE_FIRE_M_GLOW", (17, 60, 0), 70)
    for x, yaw in ((-1, 38), (1, -38)):
        kit.fit(legs, "AE_TETHER", tuple(np.array((x * 7, 0, -4)) - turn((0, 0, 19), yaw * -x * x)), yaw * -1)
    kit.show(legs, "SCYTHE_SWEEP", (0, 1, 57), (60, 40, 40), kind="hazard")


def ring(kit):
    s = floor(((4.4, 11, 9, 0), (11, 19, 15, 1), (19, 22, 24, 2), (22, 30, 22, 0), (30, 38.4, 26, 1)), 1.6,
              ((STONE, 0x786E62, 0x8D8375), (STONE_DARK, 0x6E655A, CHARSTONE), (0x7E4234, 0x8E4B39)), CHAR, 4)
    s.lathe([(4.3, 0), (4.3, 1.5), (3.9, 1.85)], (IRON, IRON_LIGHT), 12)
    kit.mesh("AE_RING_FLOOR", s, seat="free")

    s, rnd = Work(), np.random.default_rng(6)  # a quarter of the raised lip, between two gates; its middle is on +Z
    for k in range(8):
        a0, a1 = (math.radians(90 + 32 - 64 * (k + e) / 8) for e in (0.985, 0.015))
        c, h = ((STONE, STONE_DARK, ASHLAR, CHARSTONE)[rnd.integers(4)], 5.2 + rnd.uniform(-0.25, 0.35))
        wedge(s, 38.2, 42.6, a0, a1, -2.5, h, c, 0.5)
        wedge(s, 42.3, 44.4, a0 + 0.01, a1 - 0.01, -2.5, 2.4 + rnd.uniform(-0.5, 0.6), STONE_DARK, 0.5)
    for k in range(9):  # stakes: a black crown round the ring
        a, tall, lean = math.radians(90 + 29.5 - 59 * k / 8), (9, 12, 15, 11, 16.5, 12, 14.5, 10, 9)[k], rnd.uniform(0.1, 0.3)
        d, side = np.array((math.cos(a), 0, math.sin(a))), rnd.uniform(-0.8, 0.8)
        foot, tip = d * 43.6 + (0, -2, 0), d * (43.6 + tall * lean) + np.array((-d[2] * side, tall, d[0] * side))
        tube(s, [foot, (foot + tip) / 2, foot + (tip - foot) * 0.8, tip], [1.35, 1.3, 1.15, 0], (CHAR, TIMBER, CHAR_GREY)[k % 3], 6)
        hoop(s, foot + (tip - foot) * 0.72, tip - foot, 1.1, 0.8, 0.35, IRON, 7)
    for r, y in ((43.9, 6.2), (44.6, 8.6)):  # rails that bind them
        pts = [(math.cos(a) * r, y + 0.3 * math.sin(k * 2.2), math.sin(a) * r) for k, a in enumerate(np.radians(np.linspace(90 + 31, 90 - 31, 7)))]
        tube(s, pts, [0.6] * 7, TIMBER, 5)
    for k in range(9):  # tumbled stones and earth against the back
        a = math.radians(90 + 30 - 60 * (k + rnd.uniform(0, 0.8)) / 9)
        s.rock((math.cos(a) * 46, 0.0, math.sin(a) * 46), rnd.uniform(1.8, 4.2, 3), (STONE_DARK, SOIL, STONE)[k % 3], 90 + k, 11)
    kit.mesh("AE_RING_LIP", s, seat="free")

    s = Work()  # gate, facing out along +Z, middle of the lip at z = 0
    block(s, (0, -0.2, 1), (15, 3.6, 8.6), STONE_DARK, 0.3)
    block(s, (0, -0.8, 6.6), (13, 3.2, 4), STONE, 0.3)
    for x in (-1, 1):
        block(s, (x * 9.6, 2.8, 0), (5.4, 9, 6.6), STONE, 0.9)
        block(s, (x * 9.6, 7.8, 0), (6.2, 1.8, 7.2), CHARSTONE, 0.6)
        bundle(s, (x * 9.4, 8, 0), (x * 10.4, 19, 0), 1.5, 5, (TIMBER, CHAR), 7 + x)
        hoop(s, (x * 9.8, 12.5, 0), (0.09 * x, 1, 0), 2.3, 1.2, 0.5, IRON)
        tube(s, [(x * 10.2, 17, 0), (x * 13.5, 21, 0.6), (x * 13.6, 26, 1.0), (x * 10.2, 30.5, 1.0), (x * 5, 32.5, 0.8)], [2.0, 1.9, 1.5, 0.95, 0], HORN, 8)
        hoop(s, (x * 12.6, 19.8, 0.4), (x * 0.65, 0.75, 0.1), 1.95, 1.3, 0.5, IRON)
        for k in range(3):
            tube(s, [(x * (7.4 + k * 2.2), 8.4, 3.0), (x * (7.4 + k * 2.4), 10.6 + k % 2, 5.6)], [0.6, 0], IRON_LIGHT, 5)
        s.beam((x * 9.8, 11, 0), (x * 4.6, 16.4, 0), 1.3, TIMBER)
    block(s, (0, 17.4, 0), (24, 2.8, 2.8), TIMBER_LIGHT, 0.5)
    for x in (-8, 8):
        block(s, (x, 17.4, 0), (1.4, 3.4, 3.4), IRON, 0.3)
    kit.mesh("AE_GATE", s, seat="free")
    s = Work()  # the harrow that drops to shut it; origin at its top edge
    for x in np.linspace(-5.2, 5.2, 5):
        block(s, (x, -3.6, 0), (0.9, 8, 0.9), IRON, 0.2)
        tube(s, [(x, -7.4, 0), (x, -10.4, 0)], [0.75, 0], IRON_LIGHT, 5)
    for y in (-0.8, -3.6, -6.4):
        block(s, (0, y, 0.2), (12.4, 1.1, 1.5), TIMBER, 0.25)
    kit.mesh("AE_GATE_HARROW", s, anim="Float", pivot=(0, 0, 0), seat="free")
    s = Work()  # shield with a blank field for an emblem
    s.hull([(-3.4, 4, 0), (3.4, 4, 0), (-3.4, 0, 0), (3.4, 0, 0), (0, -4.4, 0), (-2.9, 3.5, 0.9), (2.9, 3.5, 0.9), (-2.9, 0, 0.9), (2.9, 0, 0.9), (0, -3.6, 0.9)], CRIMSON)
    for a, b in (((-3.5, 4.1), (3.5, 4.1)), ((-3.5, 4.1), (-3.5, 0)), ((3.5, 4.1), (3.5, 0)), ((-3.5, 0), (0, -4.6)), ((3.5, 0), (0, -4.6))):
        s.beam((*a, 0.5), (*b, 0.5), 1.0, IRON, 5)
    kit.mesh("AE_SHIELD", s, solid=False, anim="Static")
    kit.fit("AE_GATE", "AE_GATE_HARROW", (0, 24, -2.4))
    kit.fit("AE_GATE", "AE_SHIELD", (0, 18, 1.8))
    for x in (-1, 1):
        kit.fit("AE_GATE", "AE_FIRE_S_GLOW", (x * 9.6, 8.5, -2.4), 30 * x)
    kit.show("AE_GATE", "GATE", (0, 1.6, 0), (12, 12, 3), kind="trigger")

    s = Work()  # floor grate; its jet is the hazard
    s.ring((0, 0.1, 0), 3.2, 0.9, IRON, 10, wide=1.0)
    for x in (-2, -0.7, 0.7, 2):
        s.box((x, 0.2, 0), (0.5, 0.6, 2 * math.sqrt(9 - x * x)), IRON_LIGHT)
    kit.mesh("AE_GRATE", s, seat="free")
    s = Work()
    s.cylinder((0, -0.4, 0), 2.8, 0.45, FLAME[1], 10)
    kit.mesh("AE_GRATE_COALS_GLOW", s, solid=False, anim="Pulse", effect="Embers")
    kit.mesh("AE_JET_GLOW", fire(1.7, 9, 12, 6), solid=False, anim="Flicker", effect="Fire")
    kit.fit("AE_GRATE", "AE_GRATE_COALS_GLOW")
    kit.fit("AE_GRATE", "AE_JET_GLOW", (0, 0.1, 0))
    kit.show("AE_GRATE", "JET", (0, 0.4, 0), (6, 12, 6), kind="hazard")
    cover(kit)
    king(kit)

    a = Spot(kit, "Emberfall", "ring", 180)  # the king stands to the south and faces the road
    kit.show("AE_RING_FLOOR", "PRIZE_DROP", (0, 1.9, 0), (4, 4, 4), kind="prize")
    for k in range(6):
        t = math.radians(30 + 60 * k)
        kit.show("AE_RING_FLOOR", f"SPAWN_{k + 1}", (math.cos(t) * 32, 1.6, math.sin(t) * 32), (4, 6, 4), kind="spawn", yaw=(270 - math.degrees(t)) % 360)
    a.put("AE_RING_FLOOR")
    a.put("AE_KING_LEGS", 0, 0, -58)
    for k in range(4):
        a.put("AE_RING_LIP", yaw=90 * k)
        p = turn((0, 0, 40.4), 45 + 90 * k)
        a.put("AE_GATE", p[0], 0, p[2], 45 + 90 * k)
        g = turn((0, 1.6, 15), 20 + 90 * k)
        a.put("AE_GRATE", *g, yaw=20 + 90 * k)
        b = turn((0, 0, 50), 45 + 90 * k + 13)
        a.drop("AE_BRAZIER", b[0], b[2], 40 * k)
    a.put("AE_PLATE", 0, 1.85, 0)
    a.put("AE_WAGON", -1, 1.6, -25, 78)
    a.put("AE_RICK", 25, 1.6, 1)
    a.put("AE_MILLSTONES", -25, 1.6, -2, 30)
    a.put("AE_BROKEN_WALL", 2, 1.6, 26, -12)
    burns(a, ((-58, 22, 1.2), (56, 26, 1.0), (24, 58, 1.1), (-30, 60, 0.9), (-46, -48, 1.2), (48, -44, 1.0)))
    a.view("ring_far", (120, 62, 250), (0, 34, -20))
    a.view("ring_gate", (52, 7, 62), (0, 30, -40))
    a.view("ring_in", (6, 7, 34), (0, 24, -40))
    a.view("ring_top", (70, 95, 75), (0, 8, -12))
    a.view("ring_close", (2, 7.4, 4), (-22, 5, -6))
    a.view("ring_king", (-8, 30, 12), (2, 42, -55))
    a.view("ring_road", (0, 14, 122), (0, 30, 0))
    a.view("ring_back", (-75, 30, -135), (0, 42, -45))


def cover(kit):
    """Four things to fight round, each with steps up."""
    s = Work()  # hay wagon on its side, bed facing +Z
    for k in range(5):
        block(s, (0, 1.2 + k * 1.75, 0), (17, 1.6, 0.8), (TIMBER_LIGHT, TIMBER, 0x6B4B34)[k % 3], 0.15, roll=(k % 3 - 1) * 0.8)
    for x in (-7, -2.4, 2.4, 7):
        block(s, (x, 4.8, 0.7), (1.0, 10.2, 0.9), TIMBER, 0.2)
    block(s, (0, 9.8, 1.2), (18, 1.4, 3.6), TIMBER, 0.3)
    for x in np.linspace(-7.6, 7.6, 6):
        s.beam((x, 9.8, 2.4), (x + 0.4, 9.6, 7.0), 0.8, TIMBER_LIGHT)
    s.beam((-8.6, 9.7, 6.6), (8.8, 9.5, 6.8), 1.0, TIMBER)
    for x in (-5.6, 5.6):  # axles
        tube(s, [(x, 4.8, -0.4), (x, 4.8, -4.4)], [0.8, 0.6], IRON, 6)
    tube(s, [(8.5, 3, -0.6), (14, 1.4, -1), (20, 0.2, -2)], [0.75, 0.7, 0.5], TIMBER_LIGHT, 5)
    for k, x in enumerate((-6, -1.5, 4)):
        sheaf(s, (x, 0.2 + k % 2, 3.6), (0.2 * (k - 1), 1, 0.3), 0.8, 2.4, 3.4, 9, (STRAW, STRAW_DARK), 100 + k)
    block(s, (1, 0.9, 4.2), (6, 3.2, 3.6), STRAW, 0.4, 20)
    block(s, (-4.4, 0.7, 5.4), (5.4, 3, 3.4), STRAW_DARK, 0.4, -14)
    kit.mesh("AE_WAGON", s, seat="free")
    kit.mesh("AE_WHEEL", wheel(4.4, 10), anim="Roll", seat="free")
    kit.fit("AE_WAGON", "AE_WHEEL", (-5.6, 4.8, -3.4))
    kit.fit("AE_WAGON", "AE_WHEEL", (5.6, 4.8, -3.2), 6)
    kit.fit("AE_WAGON", "AE_FIRE_S_GLOW", (6.5, 10.4, 1.4))

    s = Work()  # hay rick, one side burnt through
    for k, (r, y, h) in enumerate(((6.6, -0.6, 3.6), (6.9, 2.8, 3.4), (6.0, 6.0, 3.0))):
        s.lathe([(r * 0.96, y), (r, y + h * 0.5), (r * 0.9, y + h)], (STRAW_DARK, STRAW), 13, twist=0.3)
        sheaf(s, (0, y + h, 0), (0, -1, 0), r * 0.8, r * 1.1, h * 1.15, 24, (STRAW, STRAW_DARK, 0xA98540) if k else (SINGED, STRAW_DARK, CHAR_GREY), 110 + k, 0.7)
    s.lathe([(5.4, 8.8), (2.5, 12.6), (0.6, 15)], STRAW, 13)
    sheaf(s, (0, 14.6, 0), (0, -1, 0), 0.7, 6.6, 6.4, 18, (STRAW, 0xC6A558), 115, 0.6)
    tube(s, [(0, 12, 0), (0.6, 18.4, 0.3)], [0.6, 0.35], TIMBER, 5)
    for k in range(4):  # pitchforks and props to climb by
        a = 0.9 + k * 1.5
        tube(s, [(math.cos(a) * 9.4, -0.6, math.sin(a) * 9.4), (math.cos(a) * 5.4, 9.6, math.sin(a) * 5.4)], [0.55, 0.45], TIMBER_LIGHT, 5)
    block(s, (4.2, 1.0, 7.0), (6.2, 3.8, 4), STRAW, 0.5, 25)
    s.rock((-4.4, 5.4, 4), (6, 9, 6), CHAR, 5, 16)
    kit.mesh("AE_RICK", s, seat="free")
    s = Work()
    for k, p in enumerate(((-6.6, 4, 5.9), (-5.2, 7, 6.6), (-7.2, 6.6, 3.6), (-4, 3.4, 7.1))):
        s.rock(p, (1.5, 2.6, 1.2), FLAME[k % 2], k, 9)
    kit.mesh("AE_RICK_EMBERS_GLOW", s, solid=False, anim="Pulse", effect="Smoke", emit=(-4, 10, 4))
    kit.fit("AE_RICK", "AE_RICK_EMBERS_GLOW")
    kit.fit("AE_RICK", "AE_FIRE_M_GLOW", (-3.4, 8.8, 3.4))

    s = Work()  # millstones, a stair of three
    for at, r, h, tilt in (((0, 1.2, 0), 6.2, 3.4, 0), ((-1.0, 4.4, -0.8), 5.0, 3.0, 0), ((8.6, 1.4, 2.6), 4.2, 3.0, 0), ((0.4, 7.2, -1.6), 3.8, 2.6, 0)):
        with s.at(*at):
            s.lathe([(r * 0.94, -h / 2), (r, -h / 2 + 0.4), (r, h / 2 - 0.4), (r * 0.94, h / 2)], (STONE_DARK, STONE, ASHLAR), 14)
            for k in range(7):
                with s.at(yaw=k * 51.4):
                    s.box((0, h / 2, r * 0.58), (0.5, 0.3, r * 0.6), STONE_DARK)
            s.cylinder((0, h / 2 - 0.1, 0), r * 0.2, 0.3, CHAR, 8)
            hoop(s, (0, 0, 0), (0, 1, 0), r * 0.99, 0.9, 0.25, IRON, 14)
    with s.at(-6.6, 3.0, 4.2, 40):  # one leaning
        s.cylinder((0, 0, -1.2), 4.4, 2.4, STONE, 14, pitch=68)
    kit.mesh("AE_MILLSTONES", s, seat="free")

    s, rnd = Work(), np.random.default_rng(9)  # broken field wall
    for row, (x0, x1) in enumerate(((-10, 10), (-9.6, 8), (-9.8, 4), (-8.4, 0.5), (-7.8, -2.5))):
        x = x0
        while x < x1:
            w = rnd.uniform(2.4, 4.2)
            block(s, (x + w / 2, row * 2.1 + 0.4, rnd.uniform(-0.2, 0.2)), (w - 0.1, 2.15, 4.2 - row * 0.3), (STONE, STONE_DARK, ASHLAR, CHARSTONE)[rnd.integers(4)], 0.35, rnd.uniform(-4, 4))
            x += w
    block(s, (6.2, 6.6, 0), (5.6, 1.0, 5), STONE, 0.3, 4)
    for k in range(6):
        s.rock((7 + rnd.uniform(-2, 5), 0, rnd.uniform(-5, 5)), rnd.uniform(1.6, 3.4, 3), (STONE, STONE_DARK)[k % 2], 120 + k, 11)
    for x in (-8.6, -4.4):
        tube(s, [(x, 8, 0.4), (x - 0.4, 12.6, 0.6)], [0.6, 0], IRON, 5)
    kit.mesh("AE_BROKEN_WALL", s, seat="free")


def wheel(r, spokes, thick=1.3):
    """Wagon wheel about its own Z, iron tyred."""
    s = Work()
    s.ring((0, 0, 0), r - 0.55, 1.1, TIMBER, 14, "z", wide=thick)
    s.ring((0, 0, 0), r + 0.12, 0.3, IRON, 14, "z", wide=thick + 0.2)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        s.beam((math.cos(a) * r * 0.16, math.sin(a) * r * 0.16, 0), (math.cos(a) * (r - 0.8), math.sin(a) * (r - 0.8), 0), 0.62, TIMBER_LIGHT)
    s.cylinder((0, 0, -thick * 0.9), r * 0.23, thick * 1.8, TIMBER, 9, pitch=90)
    s.cylinder((0, 0, thick * 0.7), r * 0.14, thick * 0.7, IRON, 8, r * 0.08, pitch=90)
    return s


# ---------------------------------------------------------------- the climb
LEAN = 0.055  # studs sideways for every stud up


def girth(y):
    """Outside of the tower at a height."""
    return 13.2 - 3.4 * min(max(y, 0) / 60, 1)


def tower(low, high, seed):
    """Courses of stone between two heights, with the split the fire broke open on the +Z side."""
    s, rnd = Work(), np.random.default_rng(seed)
    s.lathe([(girth(y) - 3.6, y) for y in np.linspace(low, high, 5)], (CHAR, 0x3A2A24, CHAR, 0x3A2A24), 12)
    for k, y in enumerate(np.arange(low, high - 0.1, 4.6)):
        n, r = 13, girth(y)
        open_ = 0 if y < 6 or y > 54 else (15 + 9 * math.sin(y * 0.09)) * (1 + 0.25 * (k % 2))
        for j in range(n):
            a0, a1 = 2 * math.pi * (j + 0.5 * (k % 2) + 0.02) / n, 2 * math.pi * (j + 0.5 * (k % 2) + 0.98) / n
            off = abs((math.degrees((a0 + a1) / 2) - 90 - 5 * math.sin(y * 0.2) + 180) % 360 - 180)
            if off < open_:
                continue
            c = CHARSTONE if off < open_ + 24 and open_ else 0x74483A if math.sin(a0 * 3 + y * 0.21) > 0.86 else (STONE, STONE_DARK, ASHLAR, STONE, STONE_DARK, 0x786E62)[rnd.integers(6)]
            wedge(s, r - 3.7, r + rnd.uniform(-0.35, 0.55), a0, a1, y + 0.04, y + 4.52, c, 0.35)
    return s


def sheared(s):
    s.verts = [(x + y * LEAN, y, z) for x, y, z in s.verts]
    return s


def climb(kit):
    s = tower(-3, 33, 1)
    for k in range(14):  # battered foot
        a = 2 * math.pi * k / 14 + 0.2
        s.rock((math.cos(a) * 14.6, 0.6, math.sin(a) * 14.6), (6.6, 7 - k % 3, 5.6), (STONE_DARK, CHARSTONE, STONE)[k % 3], 200 + k, 14)
    hoop(s, (0, 24, 0), (0, 1, 0), girth(24) + 0.4, 1.5, 0.6, IRON, 20)
    kit.mesh("AE_TOWER_LOW", sheared(s), seat="free")
    s = tower(33.8, 66, 2)
    for y in (40, 58):
        hoop(s, (0, y, 0), (0, 1, 0), girth(y) + 0.4, 1.5, 0.6, IRON, 20)
    kit.mesh("AE_TOWER_HIGH", sheared(s), seat="free")
    s, rnd = Work(), np.random.default_rng(3)
    for k in range(15):
        y = 8 + k * 3.3
        s.rock((rnd.uniform(-2.4, 2.4) + 5 * math.sin(y * 0.2) * -0.15, y, girth(y) - 3.8), (rnd.uniform(3, 5.5), rnd.uniform(4, 6), 2.4), FLAME[k % 3 if k % 4 else 0], 230 + k, 11)
    kit.mesh("AE_TOWER_CORE_GLOW", sheared(s), solid=False, anim="Pulse", effect="Embers")
    s = Work()  # burnt floor joists still caught in the split
    for k, (y, roll) in enumerate(((14, 14), (23, -20), (31, 9), (41, -12), (49, 18))):
        with s.at(0, y, girth(y) - 2):
            tube(s, [(-6, -math.sin(math.radians(roll)) * 6, 0), (0, 0, 0.6), (6, math.sin(math.radians(roll)) * 6, 0)], [0.9, 1.0, 0.7], (CHAR, CHAR_GREY)[k % 2], 6)
    kit.mesh("AE_TOWER_JOISTS", sheared(s), seat="free")

    s = Work()  # crown, origin at the middle of its deck
    s.lathe([(9.6, -11), (10.6, -8), (13.2, -3.4), (13.8, -2.8), (13.8, -1.4)], (STONE_DARK, STONE_DARK, CHARSTONE, ASHLAR), 18)
    for k in range(12):
        with s.at(yaw=30 * k + 15):
            s.hull([(x, y, z) for x in (-1.15, 1.15) for y, z in ((-9.6, 9.5), (-2.4, 9.5), (-2.4, 16.2), (-4.4, 16.4), (-7, 13))], (STONE, STONE_DARK)[k % 2])
    for r0, r1, n in ((0.2, 5.4, 7), (5.4, 11, 13), (11, 16.4, 18)):
        for j in range(n):
            wedge(s, r0, r1 - 0.12, 2 * math.pi * (j + 0.02) / n, 2 * math.pi * (j + 0.98) / n, -2.6, 0.05 * (j % 3), (STONE, STONE_DARK, 0x786E62)[(j * 2 + n) % 3], 0.2)
    for k in range(16):  # merlons, left open where the ways up arrive
        if k in (0, 1, 14, 15):
            continue
        a, tall = 2 * math.pi * k / 16, (4.6, 2.0, 5.4, 2.0)[k % 4] - (1.4 if k in (6, 11) else 0)
        with s.at(math.cos(a) * 15, 0, math.sin(a) * 15, 90 - math.degrees(a)):
            block(s, (0, tall / 2 - 0.2, 0), (5.0, tall + 0.4, 2.6), (STONE, ASHLAR, CHARSTONE, STONE_DARK)[k % 4], 0.5)
            if k % 4 == 2:
                tube(s, [(0, tall - 0.4, 0), (0, tall + 4.5, 0.8)], [1.0, 0], IRON, 5)
    kit.mesh("AE_CROWN", s, seat="free")
    s = Work()  # four iron claws round the fire
    for k in range(4):
        with s.at(yaw=45 + 90 * k):
            tube(s, [(0, -10, 13), (0, -3, 18), (0, 7, 21), (0, 17, 20), (0, 26, 15.5), (0, 33, 8.5), (0, 36.5, 3.5)], [1.4, 2.4, 2.5, 2.3, 1.8, 1.1, 0], IRON, 8)
            for y, z in ((2, 20), (12, 21), (21.5, 18.6)):
                tube(s, [(0, y, z), (0, y + 2.6, z + 5)], [1.3, 0], IRON_LIGHT, 5)
            hoop(s, (0, -1, 18.8), (0, 1, 0.33), 2.5, 1.5, 0.5, BRASS, 9)
            chain(s, (0, 24, 16.4), (0, 21.5, 6.4), 2.0, IRON_LIGHT, 1.2)
    s.lathe([(1.2, 14.2), (4.4, 15.4), (7.0, 18.4), (7.4, 21.6), (6.6, 21.7), (5.6, 18.8)], (IRON, IRON_LIGHT, IRON, IRON_LIGHT, CHAR), 14)
    for k in range(7):
        with s.at(yaw=k * 51.4):
            tube(s, [(0, 21, 6.8), (0, 24.4, 8.4)], [0.8, 0], IRON, 5)
            tube(s, [(0, 19.4, 5), (1, 24.4, -2.2)], [0.95, 0.8], CHAR, 5)
    kit.mesh("AE_CLAWS", s, seat="free")
    kit.mesh("AE_BEACON_FIRE_GLOW", fire(6.4, 24, 21, 11), solid=False, anim="Flicker", effect="Fire")
    kit.fit("AE_CROWN", "AE_CLAWS")
    kit.fit("AE_CROWN", "AE_BEACON_FIRE_GLOW", (0, 18.6, 0))

    s = Work()  # long banner with a blank field, origin at its top edge, front to +Z
    tone = lambda i, j: BRASS if j == 0 else 0xC4A56A if 2 <= j <= 3 and i in (1, 2) else CRIMSON if i in (1, 2) else CRIMSON_DARK  # noqa: E731
    drape(s, (-3.6, 0, 0), (3.6, 0, 0), (3.2, -24, 0.6), (-3.2, -24, 0.6), tone, 4, 9, 0.8, 0.5, (0, 0, 1), 0.3)
    for x in (-1, 1):
        s.hull([(x * a, y, 0.7 + d) for a, y in ((3.2, -23.8), (0.1, -23.8), (2.6, -29.5)) for d in (-0.1, 0.25)], CRIMSON_DARK)
    s.beam((-4.4, 0.2, 0.1), (4.4, 0.2, 0.1), 0.8, IRON, 6)
    kit.mesh("AE_BANNER", s, solid=False, anim="Sway")

    s, rnd = Work(), np.random.default_rng(8)  # timber ledge: top middle at the origin, wall behind at z = -4
    for x in (-3, 3):
        block(s, (x, -1.7, -0.6), (1.5, 1.5, 9.6), TIMBER, 0.3)
        tube(s, [(x, -1.7, 4.0), (x, -1.4, 6.6)], [0.85, 0], IRON, 5)
        s.beam((x, -8.2, -4.4), (x, -2.2, 2.0), 1.15, CHAR_GREY)
        block(s, (x, -8.0, -4.3), (2.1, 2.6, 1.4), IRON, 0.3)
    for k in range(6):
        w = rnd.uniform(-0.5, 0.5)
        block(s, (w, -0.5, -3.4 + k * 1.36), (9.2 + rnd.uniform(-0.7, 0.7), 1.0, 1.26), (TIMBER_LIGHT, TIMBER, 0x6B4B34, CHAR_GREY)[rnd.integers(4)], 0.18, rnd.uniform(-2, 2))
    for x in (-3, 3):
        s.box((x, 0.06, 0), (0.7, 0.14, 7.8), IRON)
    kit.mesh("AE_LEDGE", s, seat="free")

    s = Work()  # stone brackets; the cracked slab on them falls away
    for x in (-2.8, 2.8):
        s.hull([(x + e, y, z) for e in (-0.8, 0.8) for y, z in ((-5.5, -4.6), (-1.5, -4.6), (-1.5, 2.6), (-3, 2.6))], STONE_DARK)
    kit.mesh("AE_CRUMBLE", s, seat="free")
    s = Work()
    for pts, c in ((((-4.6, -3.8), (-0.8, -3.8), (0.4, 0.2), (-4.4, 1.0)), STONE), (((-0.6, -3.8), (4.4, -3.8), (4.8, 0.6), (0.6, 0.2)), ASHLAR),
                   (((-4.4, 1.2), (0.3, 0.4), (-0.6, 3.6), (-3.6, 3.9)), 0x786E62), (((0.6, 0.4), (4.7, 0.9), (4.0, 3.8), (-0.3, 3.7)), STONE)):
        s.hull([(x, y, z) for x, z in pts for y in (-1.5, -0.12)] + [(x * 0.96, 0, z * 0.96) for x, z in pts], c)
    kit.mesh("AE_CRUMBLE_SLAB", s, seat="free")
    kit.fit("AE_CRUMBLE", "AE_CRUMBLE_SLAB")
    kit.show("AE_CRUMBLE", "FALLS", (0, 0, 0), (9, 4, 8), kind="hazard")

    s = Work()  # crane arm out of the wall, hook point at the origin
    block(s, (0, 1.4, -7), (2.0, 2.0, 18), TIMBER, 0.4)
    tube(s, [(0, 1.4, 1.8), (0, 2.2, 5.4)], [1.1, 0], IRON, 6)
    s.beam((0, -7, -12.6), (0, 0.8, -3.6), 1.4, CHAR_GREY)
    hoop(s, (0, 1.4, 0), (0, 0, 1), 1.35, 1.2, 0.5, IRON, 8)
    hoop(s, (0, 1.4, -9), (0, 0, 1), 1.35, 1.2, 0.5, IRON, 8)
    kit.mesh("AE_CRANE", s, seat="free")
    s = Work()  # great fire bucket: stand on its lid
    chain(s, (0, 0, 0), (0, -9, 0), 2.2, IRON_LIGHT)
    hoop(s, (0, -9.4, 0), (0, 0, 1), 0.8, 0.6, 0.5, IRON, 8)
    for x in (-1, 1):
        tube(s, [(0, -9.8, 0), (x * 3.8, -14.5, 0), (x * 4.6, -18.4, 0)], [0.4, 0.4, 0.4], IRON, 5)
    s.lathe([(3.4, -25), (4.5, -18.3), (4.5, -17.8)], (TIMBER, TIMBER_LIGHT), 12)
    for k in range(6):
        with s.at(yaw=k * 30):
            s.box((0, -21.4, 4.05), (1.0, 6.6, 0.5), CHAR_GREY, pitch=9)
            s.box((0, -21.4, -4.05), (1.0, 6.6, 0.5), CHAR_GREY, pitch=-9)
    for y, r in ((-23.6, 3.65), (-19.6, 4.3)):
        hoop(s, (0, y, 0), (0, 1, 0), r + 0.25, 0.9, 0.4, IRON, 12)
    kit.mesh("AE_BUCKET", s, anim="Sway", seat="free")
    kit.fit("AE_CRANE", "AE_BUCKET")
    kit.show("AE_CRANE", "BUCKET", (0, -17.8, 0), (9, 4, 9), kind="hazard")

    s = Work()  # treadwheel bearings, axle at the origin along Z, wall behind
    tube(s, [(0, 0, -9), (0, 0, 5.4)], [1.1, 0.95], IRON, 8)
    for x in (-1, 1):
        s.beam((x * 4, -6, -7.6), (0, -0.4, -4.4), 1.4, TIMBER)
        s.beam((x * 4, 6, -7.6), (0, 0.4, -4.4), 1.4, TIMBER)
    tube(s, [(0, 0, 5.2), (0, 0, 8.2)], [1.4, 0], IRON_LIGHT, 6)
    kit.mesh("AE_TREADWHEEL", s, seat="free")
    s = Work()
    for z in (-2.9, 2.9):
        s.ring((0, 0, z), 7.9, 1.3, TIMBER, 16, "z", wide=0.9)
        for k in range(4):
            a = math.pi * k / 4
            s.beam((math.cos(a) * 7.6, math.sin(a) * 7.6, z), (-math.cos(a) * 7.6, -math.sin(a) * 7.6, z), 0.85, TIMBER_LIGHT)
    for k in range(8):  # treads broad enough to land on
        a = 2 * math.pi * (k + 0.5) / 8
        block(s, (math.cos(a) * 9.4, math.sin(a) * 9.4, 0), (4.0, 1.0, 7.4), (TIMBER_LIGHT, 0x6B4B34)[k % 2], 0.2, roll=math.degrees(a))
        s.box((math.cos(a) * 11.2, math.sin(a) * 11.2, 0), (0.5, 1.3, 7.6), IRON, roll=math.degrees(a))
    s.cylinder((0, 0, -3.8), 1.9, 7.6, IRON, 9, pitch=90)
    kit.mesh("AE_TREADWHEEL_WHEEL", s, anim="Roll", seat="free")
    kit.fit("AE_TREADWHEEL", "AE_TREADWHEEL_WHEEL")
    kit.show("AE_TREADWHEEL", "WHEEL", (0, -11.5, 0), (23, 23, 8), kind="hazard")

    s = Work()  # fire slit in the wall, blowing out along +Z
    s.hull([(x * a, y, z) for x in (-1, 1) for a, y, z in ((2.6, -3.4, -2), (2.6, 3.4, -2), (2.2, -3, 1.4), (2.2, 3, 1.4), (0, 4.6, 1.2), (0, 4.8, -2))], CHARSTONE)
    s.hull([(x * 1.2, y, z) for x in (-1, 1) for y in (-2.2, 2.4) for z in (0, 1.5)], CHAR)
    for x in (-1, 1):
        tube(s, [(x * 1.7, -3.2, 1.2), (x * 1.9, -3.4, 3.6), (x * 1.2, -1.6, 5)], [0.7, 0.6, 0], IRON, 5)
        tube(s, [(x * 1.7, 3.2, 1.2), (x * 1.9, 3.6, 3.6), (x * 1.2, 1.9, 5)], [0.7, 0.6, 0], IRON, 5)
    kit.mesh("AE_SLIT", s, seat="free")
    s = fire(1.5, 9, 31, 6)
    s.verts = [(x, -z * 1.3, y) for x, y, z in s.verts]
    kit.mesh("AE_SLIT_JET_GLOW", s, solid=False, anim="Flicker", effect="Fire")
    kit.fit("AE_SLIT", "AE_SLIT_JET_GLOW", (0, 0, 1))
    kit.show("AE_SLIT", "JET", (0, -2.5, 6), (5, 5, 10), kind="hazard")

    s = Work()  # jumping sheet: iron hoop on wall arms; the sheet itself springs
    s.ring((0, -0.2, 0.6), 5.4, 0.9, IRON, 14)
    for a in (35, 145, 215, 325):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube(s, [(c * 5.4, -0.2, 0.6 + d * 5.4), (c * 6.4, 1.2, 0.6 + d * 6.4), (c * 6.3, 3.4, 0.6 + d * 6.3)], [0.7, 0.55, 0], IRON_LIGHT, 5)
    for x in (-3.6, 3.6):
        s.beam((x, -0.6, 3), (x, -1.4, -5.4), 1.2, TIMBER)
        s.beam((x, -7, -5), (x, -1, 1.2), 1.1, CHAR_GREY)
    kit.mesh("AE_SHEET", s, seat="free")
    s = Work()
    for k in range(12):
        a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        s.hull([(math.cos(a) * r, y + e, 0.6 + math.sin(a) * r) for a in (a0, a1) for r, y in ((5.1, 0), (2.4, -0.55)) for e in (-0.2, 0)], (CRIMSON, CRIMSON_DARK)[k % 2])
    s.cylinder((0, -0.8, 0.6), 2.45, 0.3, BRASS, 12)
    kit.mesh("AE_SHEET_CLOTH", s, anim="Float", seat="free")
    kit.fit("AE_SHEET", "AE_SHEET_CLOTH")
    kit.show("AE_SHEET", "LAUNCH", (0, 0, 0.6), (10, 6, 10), kind="launch")

    s = Work()  # chain with rungs, hung from the crown
    chain(s, (0, 0, 0), (0, -17.5, 0), 2.6, IRON_LIGHT)
    for k in range(6):
        tube(s, [(-1.9, -2 - k * 2.9, 0), (1.9, -2 - k * 2.9, 0)], [0.45, 0.45], (TIMBER_LIGHT, TIMBER)[k % 2], 5)
    kit.mesh("AE_RUNGS", s, anim="Sway", seat="free")
    kit.show("AE_RUNGS", "CLIMB", (0, -17.5, 0), (4, 18, 3), kind="trigger")

    s = Work()  # first steps: tumbled wall blocks
    for x, y, z, w, h, d, yaw in ((0, 0.4, 0, 9, 9.2, 8, 8), (-7.4, -0.8, 2.6, 7, 6.6, 7, -14), (-12.6, -1.6, 5, 5, 4.4, 5, 20)):
        block(s, (x, y, z), (w, h, d), (STONE, STONE_DARK, CHARSTONE)[int(w) % 3], 0.9, yaw)
    for k in range(5):
        s.rock((-13 + k * 5, 0, 7.4 + k % 2), (3, 2.6, 2.8), (STONE_DARK, CHARSTONE)[k % 2], 260 + k, 10)
    kit.mesh("AE_RUBBLE_STEPS", s, seat="free")
    for k in range(4):
        kit.show("AE_RUBBLE_STEPS", f"SPAWN_{k + 1}", (-12 + k * 5, 0, 16), (4, 6, 4), kind="spawn", yaw=180)
    s = Work()  # raking prop, foot at the origin, leaning on the wall towards -Z
    bundle(s, (0, -3, 0), (0, 27, -14), 1.6, 4, (TIMBER, CHAR, CHAR_GREY), 9, sides=6)
    for t in (0.35, 0.75):
        hoop(s, np.array((0, -3, 0)) + np.array((0, 30, -14)) * t, (0, 30, -14), 2.4, 1.1, 0.5, IRON, 9)
    block(s, (0, 0.2, 0.6), (6.5, 3, 5.5), STONE_DARK, 0.7)
    kit.mesh("AE_PROP", s, seat="free")
    s = Work()  # trough, buckets and a hand pump the brigade left
    block(s, (0, 1.2, 0), (12, 3.6, 5), TIMBER, 0.4)
    for x in (-4.6, 0, 4.6):
        block(s, (x, 1.3, 0), (1.0, 4.1, 5.6), IRON, 0.2)
    s.box((0, 3.05, 0), (10.8, 0.15, 3.8), CHAR)
    for k, (x, z) in enumerate(((8, 1), (9.6, 3.4), (-8, 3), (-9, -1))):
        s.lathe([(1.0, -0.2), (1.35, 2.2), (1.1, 2.2), (0.9, 1.6)], (TIMBER_LIGHT, IRON, CHAR), 8, (x, 0, z))
        s.ring((x, 2.2, z), 1.25, 0.2, IRON, 6, "z", arc=(0, 180))
    kit.mesh("AE_TROUGH", s, seat="free")
    s = Work()
    s.box((0, 0, 0), (10.6, 0.3, 3.6), 0x466C70)
    kit.mesh("AE_TROUGH_WATER", s, solid=False, anim="Float", effect="Water")
    kit.fit("AE_TROUGH", "AE_TROUGH_WATER", (0, 3.2, 0))

    a = Spot(kit, "Emberfall", "climb", -63)

    def ledge(mesh, h, turn_, out=4.2, y=None):
        """Hang a piece on the wall: turn_ is its angle round the tower, from +X towards +Z."""
        t, r = math.radians(turn_), girth(h) + out
        a.put(mesh, h * LEAN + math.cos(t) * r, h if y is None else y, math.sin(t) * r, 90 - turn_)
    for m in ("AE_TOWER_LOW", "AE_TOWER_HIGH", "AE_TOWER_CORE_GLOW", "AE_TOWER_JOISTS"):
        a.put(m)
    a.put("AE_CROWN", 74 * LEAN, 74, 0)
    a.put("AE_PLINTH", 74 * LEAN, 74, 0)
    for y, size in ((9, 0.8), (22, 1.0), (36, 0.9), (47, 0.7)):
        a.put("AE_FIRE_L_GLOW", y * LEAN, y, girth(y) - 2.6, scale=size)
    ledge("AE_RUBBLE_STEPS", 0, 66, 7.4)
    for h, t in ((10, 24), (15, -14), (33, -168), (38, -198), (51, -303), (56.5, -25)):
        ledge("AE_LEDGE", h, t)
    ledge("AE_CRUMBLE", 20, -52)
    ledge("AE_LEDGE", 25, -84)
    ledge("AE_LEDGE", 25, -106)
    ledge("AE_CRANE", 46.6, -138, 7)
    ledge("AE_TREADWHEEL", 45.4, -249, 6.4)
    ledge("AE_SHEET", 56, 15, 5)
    ledge("AE_RUNGS", 72.4, -25, 7.3)
    for h, t in ((21, -34), (38.5, -183), (55.5, 36)):
        ledge("AE_SLIT", h, t, 0.2)
    for t in (200, 250, 295):
        ledge("AE_BANNER", 64.6, t, 6.6)
    a.put("AE_SHIELD", 69.5 * LEAN, 69.5, 16.4, 0, 1.5)
    for t in (128, 164, 198):
        r = 27
        a.put("AE_PROP", math.cos(math.radians(t)) * r, 0, math.sin(math.radians(t)) * r, 90 - t)
    a.put("AE_PLATE", 4, 0.1, 31)
    a.put("AE_TROUGH", 25, 0, 27, 40)
    a.put("AE_BRAZIER", -10, 0, 33)
    a.put("AE_BRAZIER", 17, 0, 35)
    burns(a, ((-30, 20, 1.2), (-34, -8, 1.0), (30, -14, 1.2), (14, -36, 1.0), (40, 14, 0.9)))
    a.view("climb_far", (70, 26, 250), (0, 46, 0))
    a.view("climb_front", (12, 6, 70), (2, 44, 0))
    a.view("climb_foot", (30, 7, 40), (8, 18, 6))
    a.view("climb_back", (-60, 40, -62), (0, 40, 0))
    a.view("climb_side", (62, 44, -20), (2, 40, 0))
    a.view("climb_crown", (34, 92, 40), (4, 80, 0))
    a.view("climb_ledge", (33, 33, -20), (6, 24, -14))


# ---------------------------------------------------------------- the run
def run(kit):
    s, rnd = Work(), np.random.default_rng(11)  # trestle deck, 14 by 14, its top at the origin
    for x in (-5, 0, 5):
        block(s, (x, -1.9, 0), (1.6, 1.8, 15), TIMBER, 0.3)
        for z in (-1, 1):
            tube(s, [(x, -1.9, z * 7.4), (x, -1.7, z * 10)], [0.95, 0], IRON, 5)
    for k in range(10):
        c = (TIMBER_LIGHT, 0x6B4B34, TIMBER, 0x74523A, CHAR_GREY)[rnd.integers(5)]
        block(s, (rnd.uniform(-0.6, 0.6), -0.5, -6.3 + k * 1.4), (14.4 + rnd.uniform(-0.9, 0.9), 1.0, 1.3), c, 0.18, rnd.uniform(-1.5, 1.5))
    for x in (-6.4, 6.4):
        tube(s, [(x, 0.3, -7.2), (x + 0.2, 0.45, 0), (x, 0.3, 7.2)], [0.55, 0.6, 0.5], CHAR, 6)
    kit.mesh("AE_DECK", s, seat="free")
    s = Work()  # its legs, ten studs of them
    for z in (-5, 5):
        for x in (-1, 1):
            tube(s, [(x * 7.6, -11.5, z), (x * 5.8, 0, z)], [1.15, 1.0], TIMBER, 6)
            s.beam((-x * 7.4, -8.6, z + 0.8 * x), (x * 6.2, -1.8, z + 0.8 * x), 0.9, CHAR_GREY)
            hoop(s, (x * 6.6, -5, z), (x * -0.15, 1, 0), 1.1, 0.8, 0.35, IRON, 7)
        block(s, (0, -1.0, z), (15, 1.6, 1.8), TIMBER_LIGHT, 0.3)
    for x in (-1, 1):
        s.beam((x * 7.3, -8.8, -5), (x * 6.1, -1.6, 5), 0.8, TIMBER)
    kit.mesh("AE_DECK_LEGS", s, seat="free")
    s = Work()  # ramp, low edge at the origin, rising 8 over 16 along +Z
    slope = math.degrees(math.atan2(8, 16))
    for x in (-5.4, 0, 5.4):
        s.hull([(x + e, y, z) for e in (-0.8, 0.8) for y, z in ((-2, -1), (-0.7, -1.2), (6.9, 16), (4.6, 16), (-2, 4))], TIMBER)
    for k in range(12):
        t = (k + 0.5) / 12
        block(s, (rnd.uniform(-0.4, 0.4), 8 * t - 0.45, 16 * t), (13.8 + rnd.uniform(-0.8, 0.8), 0.9, 1.4), (TIMBER_LIGHT, 0x6B4B34, TIMBER)[rnd.integers(3)], 0.15, pitch=-slope)
        if k % 3 == 1:
            block(s, (0, 8 * t + 0.1, 16 * t), (10, 0.5, 0.5), IRON, 0.1, pitch=-slope)
    for x in (-1, 1):
        tube(s, [(x * 6, -2, 15), (x * 5.8, 6, 15)], [1.0, 0.9], CHAR_GREY, 6)
    kit.mesh("AE_RAMP", s, seat="free")

    s = Work()  # gallows over the deck; the log swings from it. Origin on the deck
    for x in (-1, 1):
        bundle(s, (x * 12.5, -11, 0), (x * 8.6, 21, 0), 1.35, 4, (TIMBER, CHAR, CHAR_GREY), 40 + x, sides=6)
        for y in (-3, 9):
            hoop(s, (x * (11.5 - y * 0.12), y, 0), (x * -0.12, 1, 0), 2.1, 1.2, 0.5, IRON, 9)
        for z in (-1, 1):
            s.beam((x * 12.6, -10, z * 6), (x * 10.4, 6, 0), 1.2, TIMBER)
        tube(s, [(x * 8.8, 20, 0), (x * 13, 23.5, 0), (x * 13.4, 28, 0), (x * 11, 32, 0)], [1.8, 1.6, 1.0, 0], HORN, 7)
        s.beam((x * 9.8, 11, 0), (x * 3.6, 18.4, 0), 1.2, CHAR_GREY)
    block(s, (0, 19.6, 0), (23, 2.6, 2.8), TIMBER_LIGHT, 0.5)
    hoop(s, (0, 19.6, 0), (1, 0, 0), 1.75, 2.4, 0.5, IRON, 8)
    kit.mesh("AE_GALLOWS", s, seat="free")
    s = Work()  # origin at the beam it turns about
    for z in (-2.6, 2.6):
        chain(s, (0, -0.6, z * 0.2), (0, -13.4, z), 1.9, IRON_LIGHT)
    s.lathe([(1.5, -5.2), (2.2, -4.6), (2.35, 0), (2.2, 4.6), (1.5, 5.2)], (CHAR, TIMBER, TIMBER, CHAR), 9)
    s.verts = [(x, y, z) if i < len(s.verts) - 45 else (x, -15.2 - z, y) for i, (x, y, z) in enumerate(s.verts)]
    for z in (-2.6, 2.6):
        hoop(s, (0, -15.2, z), (0, 0, 1), 2.3, 1.1, 0.45, IRON, 9)
    for z in (-3.9, -1.2, 1.2, 3.9):
        for k in range(5):
            t = math.radians(-162 + k * 36)
            tube(s, [(math.cos(t) * 2, -15.2 + math.sin(t) * 2, z), (math.cos(t) * 4.2, -15.2 + math.sin(t) * 4.2, z)], [0.65, 0], IRON_LIGHT, 5)
    kit.mesh("AE_SWING_LOG", s, solid=False, anim="Sway")
    kit.fit("AE_GALLOWS", "AE_SWING_LOG", (0, 19.6, 0))
    kit.show("AE_GALLOWS", "SWING", (0, 0.4, 0), (18, 8, 11), kind="hazard")

    s = Work()  # turning harrow: jump it or duck it
    s.lathe([(2.2, 0), (1.5, 0.8), (1.0, 1.4), (1.0, 6.4), (1.5, 6.8), (0, 9.4)], (IRON, IRON_LIGHT, IRON, IRON_LIGHT, IRON), 9)
    for k, y in ((0, 1.9), (1, 5.4)):
        with s.at(y=y, yaw=90 * k):
            for x in (-1, 1):
                block(s, (x * 4.2, 0, 0), (7.4, 1.1, 1.1), TIMBER_LIGHT, 0.25)
                blade(s, [(x * 2.4, 0, 0.5 * x), (x * 4.6, 0, 1.9 * x), (x * 6.6, 0, 2.2 * x), (x * 8.8, 0, 0.8 * x), (x * 9.8, 0, -1.4 * x)], (-x * 0.3, 0, -x), [1.0, 1.6, 1.7, 1.3, 0.1], 0.5, STEEL, EDGE)
                hoop(s, (x * 6.4, 0, 0), (1, 0, 0), 0.8, 0.9, 0.3, IRON, 6)
    kit.mesh("AE_HARROW", s, anim="Spin", seat="free")
    kit.show("AE_HARROW", "BLADES", (0, 0.5, 0), (20, 7, 20), kind="hazard")

    s = Work()  # burnt tree stump, top at the origin; the loose slice on it drops
    tube(s, [(0.5, -13, 0.2), (0.2, -8, 0), (-0.2, -4, 0.2), (0, -1.0, 0)], [4.2, 3.0, 2.7, 2.9], CHAR, 9)
    for k in range(5):
        a = k * 1.27
        tube(s, [(math.cos(a) * 1.8, -7, math.sin(a) * 1.8), (math.cos(a) * 4.4, -9.4, math.sin(a) * 4.4), (math.cos(a) * 7, -12.5, math.sin(a) * 7)], [1.1, 1.0, 0.3], (CHAR, CHAR_GREY)[k % 2], 5)
    for k in range(3):
        a = 0.8 + k * 2.2
        tube(s, [(math.cos(a) * 2, -4 - k, math.sin(a) * 2), (math.cos(a) * 4.4, -2.8 - k, math.sin(a) * 4.4), (math.cos(a) * 5.4, -0.9 - k, math.sin(a) * 5)], [0.7, 0.5, 0], CHAR_GREY, 5)
    kit.mesh("AE_STUMP", s, seat="free")
    s = Work()
    s.lathe([(3.1, -1.1), (3.7, -0.8), (3.6, -0.15), (3.3, 0)], (CHAR, CHAR_GREY, SINGED), 11)
    s.lathe([(2.2, -0.1), (2.2, 0.06)], STRAW_DARK, 9)
    s.lathe([(1.0, 0), (1.0, 0.12)], SINGED, 7)
    kit.mesh("AE_STUMP_CAP", s, seat="free")
    kit.fit("AE_STUMP", "AE_STUMP_CAP")
    kit.show("AE_STUMP", "FALLS", (0, 0, 0), (7, 4, 7), kind="hazard")

    s, rnd = Work(), np.random.default_rng(14)  # the burning ditch: logs, 15 by 9
    for k in range(9):
        a, x, z = rnd.uniform(-0.6, 0.6), rnd.uniform(-5, 5), rnd.uniform(-3, 3)
        d = np.array((math.cos(a), 0, math.sin(a))) * rnd.uniform(3, 5)
        tube(s, [np.array((x, 0.3 + (k % 3) * 0.9, z)) - d, np.array((x, 0.7 + (k % 3) * 0.9, z)) + d], [0.95, 0.75], (CHAR, CHAR_GREY, TIMBER)[k % 3], 6)
    for k in range(12):
        a = 2 * math.pi * k / 12
        s.rock((math.cos(a) * 8.4, -0.2, math.sin(a) * 5.4), rnd.uniform(1.8, 3.6, 3), (SOIL, STONE_DARK, CHARSTONE)[k % 3], 300 + k, 10)
    kit.mesh("AE_PYRE", s, seat="free")
    s = Work()
    for k in range(9):
        s.rock((rnd.uniform(-5.4, 5.4), 0.3, rnd.uniform(-3, 3)), (3.2, 1.7, 2.8), FLAME[k % 3], 320 + k, 9)
    kit.mesh("AE_PYRE_COALS_GLOW", s, solid=False, anim="Pulse", effect="Embers")
    kit.fit("AE_PYRE", "AE_PYRE_COALS_GLOW")
    for k, (x, z) in enumerate(((-4.4, 0.6), (0.4, -1), (4.6, 0.8))):
        kit.fit("AE_PYRE", "AE_FIRE_M_GLOW", (x, 1.2, z), 70 * k, (0.9, 1.1, 0.8)[k])
    kit.show("AE_PYRE", "BURNS", (0, 0, 0), (17, 7, 11), kind="hazard")

    s = Work()  # great forge bellows, nose towards -Z; its top board throws you up along +Z
    shape = lambda k, y: [(x * k, y, z * k) for x, z in ((-1.4, -8), (1.4, -8), (5.6, -2), (6, 3), (4, 6.4), (-4, 6.4), (-6, 3), (-5.6, -2))]  # noqa: E731
    s.hull(shape(1.08, -1) + shape(1.08, 0.9), TIMBER)
    for k in range(3):
        s.hull(shape(0.86, 0.9 + k * 1.0) + shape(1.0, 1.4 + k * 1.0) + shape(0.86, 1.9 + k * 1.0), (0x6A3524, 0x5A2C20)[k % 2])
    tube(s, [(0, 1.6, -7), (0, 1.4, -11), (0, 1.0, -14)], [1.6, 1.2, 0.9], IRON, 8)
    hoop(s, (0, 1.05, -13.6), (0, 0.1, 1), 0.9, 0.8, 0.5, BRASS, 8)
    for x in (-1, 1):
        for z in (-2, 3):
            block(s, (x * 6.4, 0.6, z), (1.4, 4.2, 1.6), IRON, 0.3)
        tube(s, [(x * 6.6, 1.5, 3), (x * 8.6, 4.4, 4.4), (x * 8.4, 8.4, 5.4)], [0.8, 0.65, 0], IRON_LIGHT, 5)
    kit.mesh("AE_BELLOWS", s, seat="free")
    s = Work()  # origin at its hinge, over the nose
    s.hull([(x, y, z + 7) for x, y, z in shape(1.04, 0) + shape(1.04, 0.9)], TIMBER_LIGHT)
    for z in (4.5, 8.5, 12):
        s.box((0, 0.95, z), (9.5, 0.25, 0.8), IRON)
    s.hull([(x, y, z) for x, z in ((0, 13.2), (-3, 8.8), (3, 8.8)) for y in (0.9, 1.25)], CRIMSON)
    s.hull([(x, y, z) for x, z in ((0, 9.6), (-3, 5.2), (3, 5.2)) for y in (0.9, 1.25)], CRIMSON)
    kit.mesh("AE_BELLOWS_BOARD", s, anim="Float", effect="Smoke", emit=(0, -2, -7), seat="free")
    kit.fit("AE_BELLOWS", "AE_BELLOWS_BOARD", (0, 3.9, -7))
    kit.show("AE_BELLOWS", "LAUNCH", (0, 5.0, 1), (12, 6, 12), kind="launch")

    s = Work()  # rail the burning wheel rolls along, side to side. Origin on the deck
    for z in (-1.7, 1.7):
        block(s, (0, 0.35, z), (24, 1.1, 0.9), IRON, 0.25)
    for x in (-1, 1):
        block(s, (x * 12, 0.9, 0), (2.4, 4.4, 5.4), TIMBER, 0.5)
        for z in (-1.8, 1.8):
            tube(s, [(x * 12, 2.6, z), (x * 11.6, 7.4, z)], [0.9, 0], IRON_LIGHT, 5)
        s.beam((x * 12, -0.4, 0), (x * 6.4, -8, 0), 1.4, CHAR_GREY)
    kit.mesh("AE_WHEEL_RAIL", s, seat="free")
    s = wheel(5.6, 10, 2.0)
    for k in range(10):
        a = 2 * math.pi * k / 10
        tube(s, [(math.cos(a) * 5.4, math.sin(a) * 5.4, 0), (math.cos(a) * 7.0, math.sin(a) * 7.0, 0)], [0.6, 0], IRON_LIGHT, 5)
    kit.mesh("AE_FIRE_WHEEL", s, solid=False, anim="Roll")
    s = Work()
    for k in range(20):
        a, r = 2 * math.pi * k / 20, 5.5
        d, e = np.array((math.cos(a), math.sin(a), 0)), np.array((math.sin(a), -math.cos(a), 0))
        tall = (3.6, 2.2, 3.0, 2.4)[k % 4]
        tube(s, [d * (r - 0.8), d * (r + tall * 0.3) + e * 0.7, d * (r + tall * 0.6) + e * 2.0, d * (r + tall * 0.8) + e * (2.4 + tall * 0.5)], [0.7, 1.05, 0.6, 0], FLAME[k % 3], 5)
    kit.mesh("AE_FIRE_WHEEL_FLAMES_GLOW", s, solid=False, anim="Roll", effect="Fire")
    kit.fit("AE_WHEEL_RAIL", "AE_FIRE_WHEEL", (-4, 7.4, 0))
    kit.fit("AE_WHEEL_RAIL", "AE_FIRE_WHEEL_FLAMES_GLOW", (-4, 7.4, 0))
    kit.show("AE_WHEEL_RAIL", "WHEEL", (0, 0.5, 0), (22, 15, 4), kind="hazard")

    s = Work()  # bales in steps: the slow way up
    for x, y, z, yaw in ((0, 1.4, 0, 4), (0.4, 1.4, 7.6, -5), (0, 5.6, 7.4, 8), (-0.4, 1.4, 15, 3), (0.2, 5.6, 15.2, -6), (0, 9.8, 15.4, 5), (0.4, 14, 15.2, -8), (0, 5.6, 20.6, 4)):
        block(s, (x, y, z), (8, 4.3, 7.4), (STRAW, STRAW_DARK, 0xA98540)[int(abs(x * 5 + y)) % 3], 0.5, yaw)
        for e in (-2.2, 2.2):
            with s.at(x, y, z, yaw):
                s.box((e, 0, 0), (0.4, 4.6, 7.7), SINGED)
    kit.mesh("AE_BALES", s, seat="free")
    s = Work()  # gong to start: frame of horns, disc on its own
    for x in (-1, 1):
        block(s, (x * 5, 0.4, 0), (3.4, 3, 4), STONE_DARK, 0.5)
        tube(s, [(x * 5, 1, 0), (x * 6.6, 6, 0), (x * 6.2, 11, 0), (x * 3.4, 15, 0), (x * 0.6, 16.6, 0)], [1.2, 1.25, 1.1, 0.8, 0.3], HORN, 8)
        hoop(s, (x * 6.5, 7.4, 0), (0, 1, 0), 1.35, 1.2, 0.4, IRON, 8)
    s.beam((-6, 13, 0), (6, 13, 0), 1.2, TIMBER, 6)
    kit.mesh("AE_GONG", s, seat="free")
    s = Work()
    s.lathe([(3.9, -0.35), (4.1, 0), (3.6, 0.45), (3.0, 0.25), (1.4, 0.35), (0.9, 0.8)], (0x8E6230, BRASS, 0xA8743A, BRASS, CRIMSON), 16)
    s.verts = [(x, -7 - z, y) for x, y, z in s.verts]
    for x in (-2.4, 2.4):
        chain(s, (x, 0, 0), (x, -3.8, 0), 1.0, IRON_LIGHT)
    kit.mesh("AE_GONG_DISC", s, solid=False, anim="Sway")
    kit.fit("AE_GONG", "AE_GONG_DISC", (0, 13, 0))
    kit.show("AE_GONG", "START", (0, 1, 3), (8, 10, 6), kind="trigger")
    for k in range(4):
        kit.show("AE_GONG", f"SPAWN_{k + 1}", (6 + k * 5, 0.4, 6 + k * 2.6), (4, 6, 4), kind="spawn", yaw=-30)

    s = Work()  # finish: two giant scythes crossed over the way, on bound posts
    for x in (-1, 1):
        block(s, (x * 13.5, 1.4, 0), (7, 8, 7.4), STONE, 1.0)
        block(s, (x * 13.5, 5.8, 0), (7.8, 1.8, 8.2), CHARSTONE, 0.6)
        bundle(s, (x * 14, 5, 0), (x * 11.4, 27, 0), 1.9, 5, (TIMBER, CHAR, TIMBER_LIGHT), 50 + x, sides=6)
        for y in (11, 21):
            hoop(s, (x * (14 - (y - 5) * 0.118), y, 0), (x * -0.118, 1, 0), 2.7, 1.5, 0.6, IRON, 10)
        for k in range(3):
            tube(s, [(x * (15.6 - k * 0.3), 9 + k * 6, 0), (x * (20 - k * 0.4), 11.6 + k * 6, 0)], [1.0, 0], IRON_LIGHT, 6)
        t = np.linspace(0, 1, 11)
        path = [(x * (12.6 - 27 * q ** 1.25), 25 + 19 * math.sin(q * 2.0), x * 1.3) for q in t]
        blade(s, path, (0, -1, 0), [4.0, 5.4, 6.4, 6.8, 6.8, 6.4, 5.8, 4.8, 3.6, 2.0, 0.1], 1.4, STEEL, EDGE)
        block(s, (x * 12.4, 25.4, x * 0.8), (5, 5.4, 4), IRON, 0.9)
        chain(s, (x * 11, 23, 0), (x * 5.4, 30, 0), 2.0, IRON_LIGHT, 2.5)
        with s.at(x * 13.5, 6.6, 3.2):
            s.lathe([(0.7, -0.4), (1.5, 0.8), (1.3, 0.8), (0.9, 0.3)], (IRON, IRON_LIGHT, CHAR), 8)
    kit.mesh("AE_FINISH", s, seat="free")
    s = Work()  # finish cloth, blank field
    tone = lambda i, j: CHAR if j == 5 else 0xC4A56A if j in (2, 3) and 2 <= i <= 5 else (CRIMSON, CRIMSON_DARK)[i % 2]  # noqa: E731
    drape(s, (-9, 0, 0), (9, 0, 0), (9, -8, 0.4), (-9, -8, 0.4), tone, 8, 6, 1.2, 0.4, (0, -0.4, 1), 0.3)
    for k in range(8):
        s.hull([(-9 + 2.25 * (k + e), -7.9, 0.4 + d) for e in (0.02, 0.98) for d in (0.1, 0.5)] + [(-9 + 2.25 * (k + 0.5), -10 - k * 5 % 3, 0.6)], CHAR)
    s.beam((-10.6, 0.2, 0), (10.6, 0.2, 0), 0.9, IRON, 6)
    kit.mesh("AE_FINISH_CLOTH", s, solid=False, anim="Sway")
    kit.fit("AE_FINISH", "AE_FINISH_CLOTH", (0, 28, 0))
    for x in (-1, 1):
        kit.fit("AE_FINISH", "AE_FIRE_M_GLOW", (x * 13.5, 7.2, 3.2), 50 * x)
    kit.show("AE_FINISH", "FINISH", (0, 0, 0), (20, 20, 4), kind="trigger")

    s, rnd = Work(), np.random.default_rng(17)  # length of field fence, half burnt through
    for k, x in enumerate((-8, 0, 8)):
        tube(s, [(x, -2, 0), (x + (0.3, -0.8, 1.6)[k], 6.4 - k * 0.8, 0.4 * k)], [0.85, 0.7], (TIMBER, CHAR, CHAR)[k], 6)
        tube(s, [(x + (0.3, -0.8, 1.6)[k], 6.2 - k * 0.8, 0.4 * k), (x + (0.3, -1.0, 2.0)[k], 8.2 - k, 0.4 * k)], [0.72, 0], (TIMBER_LIGHT, CHAR_GREY, CHAR_GREY)[k], 6)
    for y in (1.8, 4.2):
        tube(s, [(-9.4, y, 0.7), (-4, y + 0.3, 0.8), (0.6, y - 0.1, 0.9)], [0.5, 0.55, 0.45], TIMBER_LIGHT, 5)
        tube(s, [(0, y, 0.9), (4, y - 0.6 - y * 0.2, 1.0), (7.6, y - 1.6 - y * 0.2, 1.6)], [0.5, 0.45, 0.25], CHAR, 5)
    for k in range(5):
        sheaf(s, (-8 + k * 4 + rnd.uniform(-1, 1), -0.4, rnd.uniform(-0.6, 1.4)), (0.1, 1, 0), 0.4, 1.5, 2.8, 6, (STRAW_DARK, SINGED, CHAR_GREY)[k // 2:k // 2 + 1], 340 + k, 0.4)
    kit.mesh("AE_FENCE", s, seat="free")
    kit.fit("AE_FENCE", "AE_FIRE_S_GLOW", (0.4, 4.4, 0.6), 0, 1.1)

    a = Spot(kit, "Emberfall", "run", -60)  # +Z is the way to run
    a.at = a.at + turn((0, 0, -4), a.yaw)
    a.drop("AE_GONG", -14, -79, 30)
    a.drop("AE_PLATE", 0, -81, sink=0)
    a.put("AE_RAMP", 0, 0, -72)
    for z in (-49, -25):
        a.put("AE_DECK", 0, 8, z)
        a.put("AE_DECK_LEGS", 0, 5.8, z)
    a.put("AE_GALLOWS", 0, 8, -47.5)
    a.put("AE_HARROW", 0, 8, -25)
    a.put("AE_PYRE", 0, 0, -37)
    for k, (x, y, z) in enumerate(((-3.6, 9, -11.5), (3.8, 8.5, -2.5), (-2.4, 6.5, 6))):
        a.put("AE_STUMP", x, y, z, 80 * k)
    a.put("AE_PYRE", 3, 0, -13, 12, 0.9)
    a.put("AE_PYRE", -4, 0, 0, -20, 0.9)
    a.put("AE_BELLOWS", 0, 0.6, 18)
    for z in (35, 49):
        a.put("AE_DECK", 0, 18, z)
        a.put("AE_DECK_LEGS", 0, 15.8, z)
        a.put("AE_DECK_LEGS", 0, 5.8, z, scale=1.12)
    a.put("AE_WHEEL_RAIL", 0, 18, 41)
    a.put("AE_BALES", 12.4, 0, 13, 0)
    low = ground(*a.world((0, 0, 88))[[0, 2]]) - a.at[1]  # the land dips here, so the way down hangs from its foot
    a.put("AE_RAMP", 0, low + 8, 72, 180)
    a.put("AE_DECK_LEGS", 0, low + 7, 67)
    a.put("AE_RAMP", 0, low, 88, 180)
    a.drop("AE_FINISH", 0, 91)
    a.drop("AE_PLINTH", 0, 101)
    for k, (x, z, yaw) in enumerate(((-13, -62, 84), (13, -36, 96), (-14, -8, 80), (-13, 16, 100), (14, 42, 85), (-14, 58, 92))):
        a.drop("AE_FENCE", x * 1.1, z, yaw)
    burns(a, ((-16, -44, 1.1), (15, -20, 1.0), (-15, 4, 1.2), (12, -2, 0.8), (-13, 34, 1.0), (15, 56, 0.9), (17, -56, 0.8)))
    a.view("run_bellows", (13, 9, 2), (0, 5, 22))
    a.view("run_far", (150, 60, 170), (0, 12, 0))
    a.view("run_start", (6, 9, -102), (0, 11, -40))
    a.view("run_side", (72, 24, -34), (0, 9, -14))
    a.view("run_mid", (18, 13, -30), (-1, 9, 16))
    a.view("run_top", (9, 24.5, 22), (-2, 22, 60))
    a.view("run_finish", (24, 9, 124), (0, 19, 80))
    a.view("run_above", (-80, 95, 0), (0, 0, 5))


def main():
    kit = Set("arena_emberfall")
    shared(kit)
    ring(kit)
    climb(kit)
    run(kit)
    kit.free("AE_SHIELD", "AE_FIRE_L_GLOW", "AE_BANNER", "AE_TOWER_CORE_GLOW")
    kit.finish()


if __name__ == "__main__":
    main()
