"""The Glassworks, Emberfall: a giant bottle kiln split open, its last melt frozen where it poured, ringed by basalt columns.

GW_MELT is the set glass; GW_MELT_GLOW is what still runs inside it. The seams of the columns, the blown globes over their
stands, the fires and the gather on the pipe are parts of their own too. Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, ground, turn  # noqa: E402
from town_cinder_quay import BASALT as FOOT, SOIL, Build, Quay, coals, flames, sparks  # noqa: E402

X, Z, FACING, SIZE = 4526, 532, 130, 1.26  # the crack faces the trail, which arrives along Z = 672 from the west
BRICK, BRICK2, BRICK3, SOOT, IRON, IRON2 = 0xA5513A, 0x934532, 0xB8644A, 0x6E4038, 0x5A5350, 0x746A64
BASALT, BASALT2, BASALT3, ASH = 0x5E5655, 0x4E4748, 0x6E645F, 0x8A8078
DEEP = 0xB9611F
AMBER, AMBER2, AMBER3, HOT, CRUST, CRUST2, TEAL, ROSE, WOOD = 0xDE8A2C, 0xCB6D22, 0xEDA944, 0xFFC25C, 0x9C4A26, 0x7A3B2A, 0x3E8F84, 0xB95A68, 0x6A4632
PROFILE = ((0, 35), (16, 38.5), (32, 39), (46, 35.5), (60, 28.5), (76, 21), (92, 16), (108, 13.5), (124, 12.6), (134, 13.4), (142, 16))


def ring(r, y, n, start=0.0):
    return [(math.cos(2 * math.pi * (k + start) / n) * r, y, math.sin(2 * math.pi * (k + start) / n) * r) for k in range(n)]


def loft(s, rings, color, closed=False):
    """Skin through rings of equal length, capped, or joined end to end. color is one value or color(gap, side)."""
    n, m, pts = len(rings[0]), len(rings), [p for r in rings for p in r]
    pick = color if callable(color) else lambda i, k: color
    faces, cols = [], []
    for i in range(m if closed else m - 1):
        for k in range(n):
            a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + k, (i + 1) % m * n + (k + 1) % n
            faces += [(a, c, d), (a, d, b)]
            cols += [pick(i, k)] * 2
    if not closed:
        last = (m - 1) * n
        faces += [tuple(range(n)), tuple(reversed(range(last, last + n)))]
        cols += [pick(0, 0), pick(m - 2, 0)]
    p = np.array(pts, float)
    size = sum(np.dot(p[f[0]], np.cross(p[f[k]], p[f[k + 1]])) for f in faces for k in range(1, len(f) - 1))
    return s.poly(pts, faces if size > 0 else [f[::-1] for f in faces], cols)


def tube(s, path, radii, color, sides=7, depth=1.0):
    """Horn or rope through points. depth squashes it across the plane it bends in."""
    path = [np.array(p, float) for p in path]
    rings = []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        e = np.cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0))
        e /= np.linalg.norm(e)
        f = np.cross(t, e)
        rings.append([p + e * math.cos(a) * radii[i] + f * math.sin(a) * radii[i] * depth for a in np.arange(sides) * 2 * math.pi / sides + 0.2])
    return loft(s, rings, color)


def radius(y):
    return float(np.interp(y, [p[0] for p in PROFILE], [p[1] for p in PROFILE]))


def crack(y):
    """Middle and half width, in degrees, of the split down the front (0 is -Z)."""
    middle = 7 * math.sin(y * 0.11) + 5 * math.sin(y * 0.29)
    return middle, float(np.interp(y, (0, 12, 34, 60, 84, 104, 112), (30, 27, 25, 24, 21, 13, 0)))


def out(angle, r, y=0.0):
    a = math.radians(angle)
    return np.array((math.sin(a) * r, y, -math.cos(a) * r))


def kiln():
    s, r, n = Build(), np.random.default_rng(6), 24
    y, row = -5.0, 0
    while y < 141.5:
        tall = 6.3 if y < 110 else 5.0
        lip = y > 134
        middle, half = crack(max(0, y + tall / 2))
        for k in range(n):
            a = (k + 0.5 * (row % 2)) * 360 / n
            off = (a - middle + 180) % 360 - 180
            if abs(off) < half:
                continue
            near = abs(off) < half + 20 and half > 0
            push = r.uniform(0.3, 1.8) if near else r.uniform(-0.12, 0.2)
            wide, thick = 180 / n, 5 if y < 80 else 3.6
            lean = 0 if not near else math.copysign(r.uniform(0, 1.5), off)
            gap = 0.94 if near else 0.975
            pts = [out(a + lean + d * wide * gap, radius(max(0, h)) + push - q, h) for h in (y + 0.1, y + tall - 0.1) for d in (-1, 1) for q in (0, thick)]
            s.hull(pts, IRON if lip else SOOT if y > 116 or (near and r.random() < 0.5) else (BRICK, BRICK2, BRICK3, BRICK)[int(r.integers(4))])
        y, row = y + tall, row + 1
    # Iron straps, snapped where the wall let go.
    for y in (9, 37, 66, 97, 122):
        middle, half = crack(y)
        q = half + 5 if half else 0
        span = [middle + q + (360 - 2 * q) * k / 26 for k in range(27)]
        rings = [[out(a, radius(y + h) + d + (3.5 * (max(0, 1.5 - min(k, 26 - k)) if half else 0)), y + h) for d, h in ((-0.6, -1.3), (1.6, -1.3), (1.6, 1.3), (-0.6, 1.3))] for k, a in enumerate(span[:-1] if not half else span)]
        loft(s, rings, lambda i, k: IRON2 if i % 2 else IRON, closed=not half)
        for k in range(0, 26, 4):
            s.box(out(span[k + 1], radius(y) + 1.9, y), (1.7, 1.7, 1.2), ASH, yaw=-span[k + 1])
    # Fire doors round the foot, and a gantry with a ladder on the sound side.
    for a in (90, 180, 270):
        loft(s, [[out(a, q) + turn((w, 0, 0), -a) + (0, h, 0) for w, h in ((-8, -4), (8, -4), (8, 11), (4.6, 16), (-4.6, 16), (-8, 11))] for q in (32, 43.5)], BRICK2)
        loft(s, [[out(a, q) + turn((w, 0, 0), -a) + (0, h, 0) for w, h in ((-5, -3), (5, -3), (5, 9), (2.8, 12.4), (-2.8, 12.4), (-5, 9))] for q in (42, 44.2)], IRON)
        for h in (3, 7):
            s.box(out(a, 44.4, h), (8.4, 1.2, 0.8), IRON2, yaw=-a)
        for x in (-3.4, -1.7, 0, 1.7, 3.4):  # rivets
            for h in (3, 7):
                s.box(out(a, 45.1, h) + turn((x, 0, 0), -a), (0.5, 0.5, 0.4), ASH, yaw=-a)
        s.box(out(a, 43.8, -1.2), (12, 3, 5), FOOT[a // 90], yaw=-a)
    for k in range(7):
        a = 122 + 14 * k
        s.beam(out(a, 45, 54), out(a, 33, 41), 1.2, IRON)
        if k < 6:
            s.hull([out(b, q, 54 + h) for b in (a, a + 14) for q in (30, 46) for h in (0, 1.4)], WOOD if k % 2 else 0x7A523A)
            s.beam(out(a, 45.4, 60.4), out(a + 14, 45.4, 60.4), 0.8, IRON2)
        s.beam(out(a, 45.4, 54.4), out(a, 45.4, 61), 0.9, IRON2)
    for d in (-2, 2):
        s.beam(out(164, 48.5) + turn((d, 0, 0), -164), out(164, 47, 57) + turn((d, 0, 0), -164), 0.8, WOOD)
    for a in np.arange(0, 360, 9.0):  # basalt foot, uneven, sunk in the ground
        if abs((a + 180) % 360 - 180) > 34 and min(abs((a - b + 180) % 360 - 180) for b in (90, 180, 270)) > 11:
            w, top, q = r.uniform(4.4, 6.0), r.uniform(0.8, 2.6), r.uniform(37.0, 38.4)
            s.hull([out(a, q + e, y) + turn((x * w / 2, 0, 0), -a) for x in (-1, 1) for e, y in ((-2, -4), (2.2, -4), (1.7, top - 0.5), (0.9, top), (-2, top))], FOOT[int(r.integers(4))] if r.random() < 0.8 else BRICK2)
    for h in range(3, 56, 3):
        s.beam(out(164, 48.4, h) + turn((-2, 0, 0), -164), out(164, 48.4, h) + turn((2, 0, 0), -164), 0.6, WOOD)
    return s


def rubble():
    """Fallen brick either side of the pour, leaving the front open to walk up; drifts of ash and earth gather under it."""
    s, r = Quay(), np.random.default_rng(17)
    for k in range(10):
        p = out((-1 if k % 2 else 1) * (36 + 4 * k + r.uniform(-3, 3)), r.uniform(41, 47))
        s.drift(p[0], p[2], r.uniform(11, 17), r.uniform(9, 13), r.uniform(1.6, 3.4), k, (0x4C4344, 0x5A4A42, 0x625650))
    for k in range(64):
        side, near = -1 if k % 2 else 1, r.random() ** 1.6
        a, q = side * r.uniform(29, 72), 40.5 + near * 22
        big = k < 30
        w = r.uniform(5, 9) if big else r.uniform(2, 4)
        p = out(a, q, r.uniform(0.2, 1.8) if big else r.uniform(-0.2, 2.6 * (1 - near)))
        s.box(p, (w, w * r.uniform(0.5, 0.7), w * r.uniform(0.55, 0.75)), (BRICK, BRICK2, BRICK3, SOOT)[k % 4], yaw=r.uniform(0, 180), pitch=r.uniform(-22, 22), roll=r.uniform(-24, 24), top=0.94)
    for k in range(3):  # a length of strap that came down with the wall
        s.beam(out(44 + 5 * k, 52 - k, 1.6 + 0.8 * k), out(49 + 5 * k, 51 - k, 2.4 + 0.6 * k), 1.5, IRON2)
    for k in range(9):
        p = out((-1 if k % 2 else 1) * r.uniform(34, 80), r.uniform(44, 56))
        s.weeds(p[0], p[2], r.uniform(1.8, 2.8), 6, k)
    return s


LANES = ((-19, 34, 66, 8), (-8, 74, 92, 10), (7, 47, 74, 11), (19, 62, 80, 7), (0, 22, 84, 13), (-28, 26, 52, 6), (27, 40, 56, 6))


def lanes(floor):
    """The folds the glass ran down in: for each, rows of (middle, across, outward, half width, thickness, 0 at the top to 1 at the
    end). Past the kiln's foot they lie on the land itself and go over the edge with it."""
    def land(p):
        w = turn(p * SIZE, FACING)
        return (ground(X + w[0], Z + w[2]) - floor) / SIZE
    made = []
    for lane, (a, top, reach, w) in enumerate(LANES):
        keys = [(radius(top) - 9, top), (radius(top) + 3.5, top - 5), (radius(top * 0.6) + 5.5, top * 0.55), (45, 10), (50, 4.4), (reach - 5, 3.0), (reach, 1.2)]
        run, rows = np.linspace(0, 6, 17), []
        for t in run:
            q, h = (float(np.interp(t, range(7), [k[j] for k in keys])) for j in (0, 1))
            wide = w * float(np.interp(t, range(7), (0.62, 0.72, 0.85, 1.0, 1.15, 0.95, 0.3))) * (1 + 0.07 * math.sin(t * 5 + lane))
            c = out(a + (t - 2) * (2 if lane % 2 else -1.4) + 1.3 * math.sin(t * 2.3 + lane * 2), q, h)
            lying = float(np.clip((t - 3) / 1.2, 0, 1))
            if q > 44:
                c[1] += land(c)
            nrm = out(a, 0.95, 0.3) * (1 - lying) + np.array((0, 1, 0)) * lying
            deep = 4.2 - 1.3 * lying + 0.35 * math.sin(t * 6.1 + lane)
            rows.append((c, turn((1, 0, 0), -a), nrm / np.linalg.norm(nrm), wide, deep * (0.5 if t > 5.9 else 1), t / 6))
        made.append(rows)
    return made


def melt(rows):
    """Glass that filled the kiln, burst the wall and set as it ran: folds down the front and tongues over the ground."""
    s, r, n = Build(), np.random.default_rng(9), 18
    core = [[out(k * 360 / n, (radius(y) - 6.5) * (1 + 0.045 * (-1) ** (k + int(y / 9))), y + (r.uniform(-1.4, 1.4) if 0 < y < 100 else 0)) for k in range(n)] for y in np.linspace(-3, 94, 12)]
    loft(s, core, lambda i, k: (AMBER2, DEEP, AMBER)[(k + i // 4) % 3])
    for lane, fold in enumerate(rows):
        rings = [[c + side * wide * x + nrm * deep * z for x, z in ((-1.05, -1.6), (-0.98, -0.2), (-0.8, 0.38), (-0.5, 0.78), (-0.15, 0.95), (0.2, 1.0), (0.55, 0.8), (0.82, 0.4), (1.0, -0.2), (1.05, -1.6))] for c, side, nrm, wide, deep, _ in fold]
        loft(s, rings, lambda i, k: ((AMBER3, AMBER), (AMBER, AMBER2), (AMBER2, DEEP), (DEEP, CRUST), (CRUST, CRUST2))[min(4, int((i + (k * 5 + lane) % 3) / 3.6))][(k + (k > 4) + lane + (i // 5) * (k % 3 == 0)) % 2])
    for k in range(9):  # beads that rolled clear
        c, side, nrm, wide, _, _ = rows[k % 5][15]
        w = r.uniform(1.6, 3.8)
        s.rock(c + side * (wide + 2 + w) * (-1) ** k + (0, w * 0.1, 0), (w * 1.3, w, w * 1.3), DEEP if k % 2 else CRUST, 60 + k, 22)
    return s


def veins(rows):
    """What still runs: a bright, broken channel down the back of each fold, and drips under the lip of the crack."""
    s, r = Build(), np.random.default_rng(4)
    for lane, fold in enumerate(rows):
        for i0, i1, off, fat in ((0, 9, -0.18 + 0.1 * (lane % 3), 0.15), (6, 15, 0.12 - 0.12 * (lane % 2), 0.17)):
            path, wide = [], []
            for i in range(i0, i1 + 1):
                c, side, nrm, w, deep, _ = fold[i]
                x = off + 0.16 * math.sin(i * 0.9 + lane * 2)
                fat_ = max(0.12, w * fat * (0.2 if i in (i0, i1) else 1 + 0.35 * math.sin(i * 1.9 + lane)))
                path.append(c + side * w * x + nrm * (deep * float(np.interp(x, (-0.5, -0.15, 0.2, 0.55), (0.78, 0.95, 1.0, 0.8))) - fat_ * 0.62))
                wide.append(fat_)
            tube(s, path, wide, lambda i, k, n=lane: (AMBER3, HOT, AMBER3)[(k + n) % 3], 9)
    for k in range(10):
        a, h = r.uniform(-24, 24), r.uniform(66, 88)
        p = out(crack(h)[0] + a * 0.55, radius(h) - 5.2, h)
        tube(s, [p, p + out(0, 0.5, -r.uniform(2, 4)), p + out(0, 0.8, -r.uniform(5, 9))], [0.9, 0.55, 0.12], AMBER3, 6)
    return s


def columns(seed, count, tall):
    """Basalt columns: six sides, broken tops, stepped like organ pipes. Returns the stone and its glowing seams."""
    s, g, r = Build(), Build(), np.random.default_rng(seed)
    w, cells = 6.4, [(q, p) for q in range(-4, 5) for p in range(-2, 3)]
    cells = sorted(cells, key=lambda c: (c[0] * 0.8) ** 2 + (c[1] * 1.6) ** 2 + r.uniform(0, 2.5))[:count]
    for k, (q, p) in enumerate(cells):
        x, z = q * w * 1.5, (p + 0.5 * (q % 2)) * w * 1.732
        h = tall * max(0.18, 1 - (abs(q + 0.6) / 5.2) ** 1.3 - 0.13 * abs(p + 0.5) + r.uniform(-0.12, 0.1))
        lean = (q * 0.5, 0, p * 0.7)
        cuts = [-66, h * r.uniform(0.18, 0.34), h * r.uniform(0.44, 0.62), h * r.uniform(0.72, 0.88), h]
        for i in range(4):
            lo, hi = cuts[i] + (0.9 if i else 0), cuts[i + 1]
            shift = np.array((r.uniform(-0.5, 0.5), 0, r.uniform(-0.5, 0.5))) * (i > 0)
            ringed = [[shift + np.array((x + lean[0] * y / 30 + math.cos(a) * w * f, y + (t if y == hi else 0), z + lean[2] * y / 30 + math.sin(a) * w * f)) for a, t in zip(np.arange(6) * math.pi / 3, (0, 0.6, 1.2, 0.8, 0.2, -0.4))] for y, f in ((lo, 0.9), (lo + 0.8, 0.97), (hi - 0.9, 0.96), (hi, 0.84))]
            loft(s, ringed, lambda _, j: (BASALT3 if _ == 2 else (BASALT, BASALT2, BASALT3)[(j + k + i) % 3]))
            if i and (k * 3 + i) % 4:
                g.cylinder((x + lean[0] * lo / 30, lo - 1.4, z + lean[2] * lo / 30), w * 0.84, 1.9, AMBER if (k + i) % 2 else AMBER2, 6)
    return s, g


def globe(color, shade, r=3.4):
    """A blown globe with its colour drawn round in a twist and a neck still on it. The origin is its middle."""
    s, n, rows = Build(), 14, 9
    rings = [[(math.cos(t) * math.sin(p) * r, math.cos(p) * r, math.sin(t) * math.sin(p) * r) for t in (np.arange(n) * 2 * math.pi / n + j * 0.23)] for j, p in enumerate(np.linspace(0.16, math.pi - 0.16, rows))]
    loft(s, rings, lambda i, k: shade if (k // 2) % 3 == 0 else mix(color, 0xFFE9B8, 0.35) if (k // 2) % 3 == 1 and i in (1, 2) else color)
    s.lathe([(r * 0.3, r * 0.94), (r * 0.17, r * 1.14), (r * 0.17, r * 1.34), (r * 0.3, r * 1.44), (r * 0.27, r * 1.52)], shade, 10)
    return s.lathe([(r * 0.05, -r * 1.16), (r * 0.16, -r * 1.02), (r * 0.12, -r * 0.94)], shade, 8)


def mix(a, b, t):
    return sum(round((a >> k & 255) * (1 - t) + (b >> k & 255) * t) << k for k in (16, 8, 0))


def stand():
    """Iron tripod on a basalt stub. Its globe hangs in the air over the ring."""
    s = Build()
    s.lathe([(2.6, -5), (2.5, 0.2), (2.0, 0.7), (1.5, 0.8)], (BASALT2, BASALT, BASALT3), 6)
    for k in range(3):
        a = k * 2.094 + 0.5
        c, q = math.cos(a), math.sin(a)
        for (r0, y0), (r1, y1) in zip(((1.5, 0.4), (0.7, 1.8), (1.2, 3.2)), ((0.7, 1.8), (1.2, 3.2), (2.7, 4.2))):
            s.beam((c * r0, y0, q * r0), (c * r1, y1, q * r1), 0.4, IRON2, 6)
        s.beam((c * 2.7, 4.1, q * 2.7), (c * 3.3, 5.0, q * 3.3), 0.3, IRON2, 6)
    s.ring((0, 1.8, 0), 0.8, 0.3, IRON, 10)
    return s.ring((0, 4.2, 0), 2.7, 0.5, IRON, 16)


def bench():
    """The blower's place: bench, pipes in their rack, a small brick reheating furnace, and work half done."""
    s = Quay()
    for k in range(4):
        s.box((0, 3.4, -1.9 + k * 1.27), (13 - 0.3 * (k % 2), 0.7, 1.18), (WOOD, 0x745038)[k % 2])
    for z in (-2.1, 2.1):
        s.box((0, 4.0, z), (13, 0.7, 0.5), IRON2)
    for x in (-5.4, 5.4):
        for z in (-1.8, 1.8):
            s.beam((x, -1.4, z), (x * 0.96, 3.4, z), 0.9, WOOD)
        s.beam((x, 1.2, -1.8), (x, 1.2, 1.8), 0.5, WOOD)
    s.beam((-5.4, 1.4, 0), (5.4, 1.4, 0), 0.5, WOOD)
    s.beam((-9.2, 4.7, 0.6), (7, 4.7, 0.6), 0.34, IRON2, 8)
    s.beam((5.6, 4.7, 0.6), (7.4, 4.7, 0.6), 0.6, WOOD, 8)
    s.part("GW_GATHER_GLOW", (-10.2, 4.7, 0.6))
    for x in (12, 19):
        s.beam((x, -1.4, -1.6), (x, 11, 0), 0.8, WOOD).beam((x, -1.4, 1.6), (x, 11, 0), 0.8, WOOD).beam((x, 4, -1.1), (x, 4, 1.1), 0.5, WOOD)
    s.beam((11.0, 10.6, 0), (20.0, 10.6, 0), 0.8, WOOD).beam((11.4, 3.2, -0.9), (19.6, 3.2, -0.9), 0.5, WOOD)
    for k in range(6):
        x = 12.8 + k * 1.15
        s.beam((x, 0.0, -2.6), (x + 0.1, 12.4 - 0.8 * (k % 3), -0.4), 0.3, IRON2, 6).beam((x + 0.07, 8.6, -1.05), (x + 0.1, 10.6, -0.7), 0.5, WOOD, 6)
    s.lathe([(0.9, 3.8), (1.25, 4.3), (1.2, 5.6), (0.4, 6.2), (0.42, 7.0), (0.6, 7.1)], TEAL, 12, (3, 0, -0.5)).lathe([(0.8, 3.8), (1.0, 4.6), (0.5, 5.6), (0.7, 6.6)], ROSE, 10, (5.2, 0, -0.6))
    s.lathe([(0.5, 3.8), (0.14, 4.1), (0.14, 4.7), (0.7, 5.2), (0.76, 6.2), (0.6, 6.2)], TEAL, 10, (0.4, 0, -0.8))
    s.beam((-2.4, 3.95, 0.2), (-4.0, 4.05, -0.6), 0.22, IRON).beam((-2.4, 3.95, -0.1), (-4.0, 4.05, 0.3), 0.22, IRON)  # jacks
    for at, c in (((-2, -0.4, 8), AMBER2), ((5.4, -0.4, 8.6), 0x4E8A80)):  # bins of cullet
        s.crate(at, 3.8, WOOD, 0x4F3527, at[0] * 8)
        for k in range(9):
            s.rock((at[0] + math.cos(k * 2.4) * 1.2, 3.2 + 0.25 * (k % 3), at[2] + math.sin(k * 2.4) * 1.2), (1.4, 1.0, 1.2), mix(c, 0x3A2A20, 0.1 * (k % 4)), k, 11)
    s.bucket((-6.6, -0.4, 4.4), WOOD, 0x4E8287).logs((22.6, -0.4, 5.6), 40, 3, 4)
    with s.at(-16, 0, 6, 100):  # furnace: a brick drum on basalt with an open mouth
        s.lathe([(4.6, -3), (4.5, 0.6), (3.9, 0.9), (4.0, 1.2)], (BASALT2, BASALT, BASALT3), 14)
        s.lathe([(3.7, 0.8), (3.9, 3.6), (3.7, 6.2), (2.6, 8.2), (1.5, 9.4), (1.35, 12.6), (1.7, 12.9), (1.6, 13.5), (1.0, 13.5), (0.95, 12)], (BRICK2, BRICK, BRICK, BRICK2, SOOT, SOOT, IRON, IRON, SOOT), 14)
        r = np.random.default_rng(8)
        for row in range(5):
            for k in range(12):
                a = (k + 0.5 * (row % 2)) * 30
                if r.random() < 0.6 and abs((a + 180) % 360 - 180) > 34:
                    with s.at(0, 1.7 + row * 1.0, 0, a):
                        s.box((0, 0, 3.84), (1.7, 0.9, 0.4), (BRICK, BRICK3, BRICK2)[r.integers(3)])
        for y in (1.4, 6.0):
            s.lathe([(4.02, y), (4.0, y + 0.5)], IRON, 14)
        with s.at(0, 2.6, 3.5):
            s.arch(2.4, 1.3, 1.2, 0.7, 0.9, BRICK3, fill=SOOT, n=4)
            s.box((0, -0.3, 1.0), (4.2, 0.5, 1.8), IRON)
        s.part("GW_FURNACE_FIRE_GLOW", (0, 2.7, 3.95)).part("GW_FURNACE_SMOKE", (0, 13.3, 0))
    s.drift(-20, 10, 8, 6, 1.5, 3).drift(24, 1, 7, 6, 1.2, 5).weeds(-11, 9, 2, 6, 4)
    return s.finish()


def main():
    kit = Set("landmark_the_glassworks")
    floor = ground(X, Z)
    rows = lanes(floor)
    kit.mesh("GW_KILN", kiln(), seat="plot")
    kit.mesh("GW_MELT", melt(rows), effect="Glow", seat="free")
    kit.mesh("GW_MELT_GLOW", veins(rows), solid=False, anim="Pulse", effect="Glow")
    kit.mesh("GW_MELT_SPARKS_GLOW", sparks(26, 15, 60, 3, 0.45), solid=False, anim="Float", effect="Embers", emit=(0, 12, 0), seat="free")
    kit.mesh("GW_RUBBLE", rubble(), seat="free")
    slot = Build()
    for x in (-1, 1):  # firelight round the edges of a shut iron door
        slot.box((x * 5.05, 4.6, 0), (0.42, 9.2, 0.5), AMBER3)
    slot.box((0, 12.7, 0), (4.6, 0.4, 0.5), AMBER3).box((2.6, 5, 0.6), (0.9, 2.2, 0.5), AMBER)
    kit.mesh("GW_FIREDOOR_GLOW", slot, solid=False, anim="Flicker", effect="Embers", emit=(0, 1, 2))
    for a in (90, 180, 270):
        kit.fit("GW_KILN", "GW_FIREDOOR_GLOW", out(a, 44.0), 180 - a)
    for name, seed, count, tall in (("A", 3, 23, 82), ("B", 11, 15, 46)):
        stone, seams = columns(seed, count, tall)
        kit.mesh(f"GW_COLUMNS_{name}", stone, seat="free")
        kit.mesh(f"GW_SEAMS_{name}_GLOW", seams, solid=False, anim="Pulse", effect="Glow")
        kit.fit(f"GW_COLUMNS_{name}", f"GW_SEAMS_{name}_GLOW")
    for name, color, shade in (("AMBER", AMBER3, AMBER2), ("TEAL", TEAL, 0x2F6F67), ("ROSE", ROSE, 0x96424F)):
        kit.mesh(f"GW_FLOAT_{name}", globe(color, shade), solid=False, anim="Hover", effect="Glow")
        kit.mesh(f"GW_STAND_{name}", stand(), seat="free")
        kit.fit(f"GW_STAND_{name}", f"GW_FLOAT_{name}", (0, 8.4, 0))
    kit.mesh("GW_GATHER_GLOW", Build().lathe([(0.3, -1.9), (1.15, -1.3), (1.5, -0.3), (1.25, 0.7), (0.5, 1.4)], (HOT, AMBER3, AMBER3, AMBER), 12), solid=False, anim="Pulse", effect="Glow")
    kit.mesh("GW_FURNACE_FIRE_GLOW", flames(5, 0.55, 2.2, 3, long=1.4), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.4, 0.3))
    kit.mesh("GW_FURNACE_SMOKE", Build().lathe([(1.5, 0), (1.55, 0.5), (0.9, 0.5), (0.85, 0.1)], IRON, 12), solid=False, effect="Smoke", emit=(0, 0.7, 0))
    work = bench()
    kit.mesh("GW_BENCH", work, seat="plot")
    for mesh, at, yaw, scale in work.parts:
        kit.fit("GW_BENCH", mesh, at, yaw, scale)
    kit.place("GW_KILN", X, Z, FACING, y=floor, scale=SIZE)
    for name in ("GW_MELT", "GW_MELT_GLOW", "GW_MELT_SPARKS_GLOW", "GW_RUBBLE"):
        kit.place(name, X, Z, FACING, y=floor, scale=SIZE)
    # Columns stand behind and to both sides. The trail side stays open to the south.
    for name, x, z, yaw, scale in (("A", 4, -92, 180, 1.1), ("B", 62, -62, 135, 1.15), ("A", 88, 2, 96, 0.76), ("B", -56, -82, 205, 1.2), ("A", -104, -40, 245, 0.85), ("B", -122, 18, 270, 0.75)):
        kit.place(f"GW_COLUMNS_{name}", X + x, Z + z, yaw, sink=2, scale=scale)
    drums = Build()  # broken lengths of column, half sunk
    for k, (x, z, a, w) in enumerate(((0, 0, 20, 8), (8, 5, 75, 6.4), (-7, 6, 130, 5.4), (3, -7, 160, 4.6))):
        d = turn((w * 0.7, 0.5 - 0.4 * k, 0), a)
        drums.beam(np.array((x, w * 0.12, z)) - d, np.array((x, w * 0.12, z)) + d, w, (BASALT, BASALT3, BASALT2)[k % 3], 6)
    kit.mesh("GW_DRUMS", drums, seat="free")
    for k, (x, z) in enumerate(((40, -88), (-30, -84), (66, -34), (-78, -56), (86, 40), (-94, -6), (-70, 20))):
        kit.place("GW_DRUMS", X + x, Z + z, k * 77, scale=(1, 0.75, 1.15)[k % 3])
    kit.place("GW_BENCH", X + 34, Z + 72, 200)
    for k, (x, z) in enumerate(((-250, 130), (-220, 152), (-182, 130), (-148, 151), (-112, 130), (-84, 104), (6, 84), (62, 58))):
        kit.place(f"GW_STAND_{('AMBER', 'TEAL', 'ROSE')[k % 3]}", X + x, Z + z, k * 40, sink=0.2, scale=(1, 1.3, 0.9)[k % 3])
    kit.view("far", (X - 1441, ground(X - 1441, Z + 38) + 9, Z + 38), (X, floor + 40, Z))
    kit.view("near", (X - 40, ground(X - 40, Z + 138) + 7, Z + 138), (X, floor + 66, Z))
    kit.view("side", (X - 20, ground(X - 20, Z + 112) + 8, Z + 112), (X, floor + 72, Z))
    kit.view("bench", (X + 20, floor + 7, Z + 104), (X + 34, floor + 4, Z + 72))
    kit.view("front", (X - 128, ground(X - 128, Z + 108) + 14, Z + 108), (X, floor + 40, Z))
    kit.view("pour", (X - 100, floor + 24, Z + 40), (X - 40, floor + 6, Z + 30))
    kit.view("globe", (X - 98, ground(X - 98, Z + 118) + 6, Z + 118), (X - 84, ground(X - 84, Z + 104) + 7, Z + 104))
    kit.view("columns", (X + 30, floor + 6, Z - 46), (X + 60, floor + 14, Z - 66))
    kit.view("back", (X + 150, floor + 30, Z - 170), (X, floor + 40, Z - 20))
    kit.view("close", (X - 86, floor + 7, Z + 22), (X - 20, floor + 26, Z + 6))
    kit.free("GW_MELT_GLOW")
    kit.finish()


if __name__ == "__main__":
    main()
