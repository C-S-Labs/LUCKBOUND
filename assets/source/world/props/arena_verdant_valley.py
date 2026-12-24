"""Verdant Valley's three action spots: the Rootbound Ring, the Goblin Fang and the Wolf Gauntlet. Spots: prop_tools.arenas().

Ring: a stone-and-stake fighting ring under the Rootbound Guardian, a giant of twisted trunks with both fists on the kerb.
Climb: a limestone fang chained to the ground, goblin decks nailed up it in a spiral, a treadwheel to ride, a prize nest on top.
Run: a trestle dash past swinging logs, spiked rollers, a sweeper and axes into the jaws of a timber wolf.
Whatever moves, burns, triggers or can be won is its own mesh or a show() spot. No game rules here. Run as prop_tools.py says.
arena_ethereal_scape.py borrows the general shapes at the top of this file."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, arenas  # noqa: E402
from cover_tools import boulder, mix, solid  # noqa: E402

WOOD, WOOD2, DARK, CUT = 0x7A5232, 0x8E6440, 0x46301F, 0xB59468
BARK, BARK2, HOLLOW = 0x6B4F39, 0x7F6148, 0x2F2118
STONE, STONE2, STONE3, SHADOW = 0xA79C84, 0x958A72, 0xB4A88C, 0x665D4D
MOSS, MOSS2, EARTH, EARTH2 = 0x6A9446, 0x557D39, 0xA88758, 0x967549
IRON, IRON2, BONE, BONE2, ROPE = 0x3C3936, 0x56514B, 0xCDBD96, 0xB3A27A, 0xB79E6C
RED, RED2, EMBER, FLAME, CORE = 0xC23B28, 0x98291D, 0xE8641E, 0xFF9A2E, 0xFFD36A


# ---------------------------------------------------------------- shapes
def rot(yaw=0, pitch=0, roll=0):
    """Turn matrix: roll about Z, then pitch about X, then yaw about Y."""
    (a, b), (c, d), (e, f) = ((math.cos(math.radians(q)), math.sin(math.radians(q))) for q in (yaw, pitch, roll))
    return np.array([(a, 0, b), (0, 1, 0), (-b, 0, a)]) @ np.array([(1, 0, 0), (0, c, -d), (0, d, c)]) @ np.array([(e, -f, 0), (f, e, 0), (0, 0, 1)])


def pose(s, other, at=(0, 0, 0), m=None, flip=False):
    """Add a shape turned by a matrix; flip mirrors it left to right first."""
    n, m = len(s.verts), np.eye(3) if m is None else m
    v = np.array(other.verts) * ((-1, 1, 1) if flip else (1, 1, 1))
    s.verts += [tuple(p) for p in v @ m.T + np.array(at, float)]
    s.faces += [tuple(n + i for i in (f[::-1] if flip else f)) for f in other.faces]
    s.colors += other.colors
    return s


def both(s, half):
    """A half and its mirror image."""
    return pose(pose(s, half), half, flip=True)


def block(s, at, size, color, m=None, bevel=0.35, top=1.0):
    """Box with its edges cut off. top below 1 narrows the upper face."""
    h, pts = np.array(size, float) / 2, []
    b = min(bevel, *(h * 0.8))
    for i in range(8):
        q = np.array([1 if i >> k & 1 else -1 for k in range(3)])
        for k in range(3):
            p = q * (h - b)
            p[k] = q[k] * h[k]
            pts.append(p * ((top, 1, top) if q[1] > 0 else (1, 1, 1)))
    return s.hull([(np.eye(3) if m is None else m) @ p + np.array(at, float) for p in pts], color)


def frames(path, up=(0, 0, 1)):
    """Point, tangent and two cross directions at each point of a path, carried along so nothing twists."""
    path, out, e = [np.array(p, float) for p in path], [], None
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        if e is None:
            e = np.cross(t, up if abs(np.dot(t, up)) < 0.9 else (1, 0, 0))
        e = e - t * np.dot(e, t)
        e /= np.linalg.norm(e)
        out.append((p, t, e, np.cross(t, e)))
    return out


def loft(s, rings, color, closed=False):
    """Skin through rings of equal length, capped or joined end to end. color is one value or color(gap, side)."""
    n, m, pts = len(rings[0]), len(rings), [p for r in rings for p in r]
    pick = color if callable(color) else lambda i, k: color
    faces, cols = [], []
    for i in range(m if closed else m - 1):
        for k in range(n):
            a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + k, (i + 1) % m * n + (k + 1) % n
            faces += [(a, c, d), (a, d, b)]
            cols += [pick(i, k)] * 2
    if not closed:
        for i, end in ((0, 1), (m - 1, -1)):  # fans, because a ridged end is not convex
            pts.append(tuple(np.mean(rings[i], 0)))
            faces += [(i * n + k, i * n + (k + 1) % n, len(pts) - 1)[::end] for k in range(n)]
            cols += [pick(min(i, m - 2), k) for k in range(n)]
    p = np.array(pts, float)
    size = sum(np.dot(p[f[0]], np.cross(p[f[1]], p[f[2]])) for f in faces)
    return s.poly(pts, faces if size > 0 else [f[::-1] for f in faces], cols)


def around(path, radii, sides, start=0.0):
    """Rings for loft(): a round tube along a path."""
    return [[p + (e * math.cos(t) + f * math.sin(t)) * w for t in start + np.arange(sides) * 2 * math.pi / sides] for (p, _, e, f), w in zip(frames(path), radii)]


def bark(s, path, radii, seed=0, sides=10, tones=(BARK, BARK2, HOLLOW), moss=0.35, ridge=0.17, twist=0.22, green=(MOSS, MOSS2)):
    """Trunk, bough or root: ridges that wind round it, dark furrows between them, moss on what faces up."""
    r, start = np.random.default_rng(seed), len(s.faces)
    lobes, rings = 1 + 0.12 * np.sin(np.arange(sides) * 2 * math.pi / sides * 3 + r.uniform(0, 6)), []
    for i, ((p, _, e, f), q) in enumerate(zip(frames(path), radii)):
        a = np.arange(sides) * 2 * math.pi / sides + i * twist
        w = q * lobes * (1 + ridge * np.where(np.arange(sides) % 2, 1, -1)) * r.uniform(0.94, 1.06, sides)
        rings.append([p + e * math.cos(t) * g + f * math.sin(t) * g for t, g in zip(a, w)])
    loft(s, rings, tones[0])
    v, furrow = np.array(s.verts), r.permutation(np.resize((0.05, 0.6, 0.0, 0.18), sides))
    for k in range(start, len(s.faces)):
        p = v[list(s.faces[k])]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        up, j = n[1] / max(np.linalg.norm(n), 1e-9), (k - start) // 2 % sides
        c = mix(tones[j % 2], tones[2], furrow[j] + r.uniform(0, 0.12))
        x, y, z = p[0]
        if moss and up + 0.22 * math.sin(x * 0.31 + seed) + 0.22 * math.sin(z * 0.37 + y * 0.23) > 0.82 - moss * 0.75:
            c = green[int(r.integers(len(green)))]
        s.colors[k] = mix(c, tones[2], 0.4) if up < -0.4 else c
    return s


def curve(points, n):
    """n points on a smooth line through a few."""
    p, out = np.array([points[0], *points, points[-1]], float), []
    for u in np.linspace(0, len(points) - 1 - 1e-6, n):
        i, t = int(u), u % 1
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def taper(a, b, n, power=1.0):
    return [a + (b - a) * (k / (n - 1)) ** power for k in range(n)]


def spike(s, a, b, r, color, tip=None, sides=6, bend=(0, 0, 0)):
    """Horn, thorn or tooth from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    return loft(s, around([a, a + (b - a) * 0.55 + np.array(bend, float), b], (r, r * 0.66, r * 0.06), sides), lambda i, k: mix(color if i == 0 or tip is None else tip, 0, 0.1 * (k % 2)))


def log(s, a, b, r, color=WOOD, sides=9, seed=0, point=0.0):
    """Round timber with pale sawn ends; point sharpens the far end by that many studs."""
    a, b, rng = np.array(a, float), np.array(b, float), np.random.default_rng(abs(seed) + int(r * 100))
    _, t, e, f = frames([a, b])[0]
    rows = [(a - t * 0.02, 0.84), (a, 1)] + ([(b - t * point, 0.95), (b - t * point * 0.3, 0.42), (b, 0.05)] if point else [(b, 0.92), (b + t * 0.02, 0.78)])
    tones = [mix(color, DARK, x) for x in rng.uniform(0, 0.4, sides)]
    return loft(s, [[p + (e * math.cos(q) + f * math.sin(q)) * r * k for q in np.arange(sides) * 2 * math.pi / sides] for p, k in rows],
                lambda i, k: tones[k] if i == 1 else mix(CUT, DARK, 0.12 * (k % 2)))


def board(s, a, b, wide, thick, color, side=(1, 0, 0), rng=None):
    """Plank between two points; side is the way its width runs."""
    a, b, side = np.array(a, float), np.array(b, float), np.array(side, float)
    t = (b - a) / np.linalg.norm(b - a)
    side = side - t * np.dot(side, t)
    side /= np.linalg.norm(side)
    n, j = np.cross(t, side) * thick / 2, (0, 0) if rng is None else rng.uniform(-0.3, 0.3, 2)
    return s.hull([p + side * w * wide / 2 + n * h + t * k * w for p, k in ((a, j[0]), (b, j[1])) for w in (-1, 1) for h in (-1, 1)], color)


def hoop(s, at, axis, r, thick, wide, color, n=12):
    """Band or ring round an axis."""
    _, t, e, f = frames([np.array(at, float), np.array(at, float) + np.array(axis, float)])[0]
    rows = [[np.array(at) + (e * math.cos(a) + f * math.sin(a)) * (r + o) + t * w for o, w in ((0, -wide / 2), (thick, -wide / 2), (thick, wide / 2), (0, wide / 2))] for a in np.arange(n) * 2 * math.pi / n]
    return loft(s, rows, color, closed=True)


def chain(s, a, b, size, color=IRON, sag=0.0, worn=IRON2):
    """Heavy links, each turned a quarter from the last."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / size / 1.55))
    at = [a + (b - a) * k / n - (0, sag * 4 * (k / n) * (1 - k / n), 0) for k in range(n + 1)]
    for k, (p, q) in enumerate(zip(at, at[1:])):
        _, t, e, f = frames([p, q], (0.3, 0.1, 1))[0]
        u, v, long = (e, f)[k % 2], (f, e)[k % 2], 0.59 * np.linalg.norm(q - p)
        w, rows = size * 0.17, []
        for x, y in ((-1, -0.45), (-0.55, -1), (0.55, -1), (1, -0.45), (1, 0.45), (0.55, 1), (-0.55, 1), (-1, 0.45)):
            out = t * x * long + u * y * size * 0.52
            d = out / np.linalg.norm(out)
            rows.append([(p + q) / 2 + out + d * i * w + v * j * w for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        loft(s, rows, lambda i, j: worn if j == 1 else color, closed=True)
    return s


def rope(s, at, axis, r, turns=3, thick=0.5):
    """Lashing: a few coils round a timber."""
    at, t = np.array(at, float), np.array(axis, float) / np.linalg.norm(axis)
    far = [(k / 2 - turns / 2) * thick for k in range(turns * 2 + 1)]
    return loft(s, around([at + t * q for q in far], [r * 1.04 + thick * 0.3 * (k % 2) for k in range(len(far))], 7), lambda i, k: mix(ROPE, DARK, 0.28 * (i % 2) + 0.12 * (i // 2 % 2)))


def rim(a, r, y=0.0):
    """Point at a compass angle in degrees: 0 is +Z, 90 is +X, as yaw turns."""
    return np.array((math.sin(math.radians(a)) * r, y, math.cos(math.radians(a)) * r))


def fire(r, tall, seed=0, tones=(EMBER, FLAME, CORE)):
    """Nested tongues of flame, the outer ones lower and darker."""
    s, rng = Shape(), np.random.default_rng(seed)
    for n, far, high, c in ((6, 1.0, 0.62, tones[0]), (4, 0.6, 0.85, tones[1]), (2, 0.25, 0.7, tones[2])):
        for k in range(n):
            a = 2 * math.pi * k / n + n
            p, h = np.array((math.cos(a), 0, math.sin(a))) * r * far * 0.6, tall * high * rng.uniform(0.75, 1.15)
            ringed = [p * g + (r * w * math.cos(t), y * h, r * w * math.sin(t)) for g, w, y in ((1, 0.32, 0), (1.25, 0.42, 0.3)) for t in np.arange(5) * 1.257]
            s.hull([*ringed, p * 0.7 + (rng.uniform(-0.2, 0.2) * r, h, rng.uniform(-0.2, 0.2) * r)], c)
    return s


def flag(wide, tall, color, dark, seed=0, bands=6, thick=0.22):
    """Hanging war banner, torn at the foot, with a plain middle for an emblem. Origin at the middle of its top."""
    s, rng, cols = Shape(), np.random.default_rng(seed), 5
    rows = [[(u * (1 - 0.12 * v), -tall * v, 0.35 * math.sin(k * 2.1 + v * 4) * (0.3 + v)) for k, u in enumerate(np.linspace(-wide / 2, wide / 2, cols + 1))] for v in np.linspace(0, 0.8, bands)]
    for k in range(cols):
        for i in range(bands - 1):
            c = dark if k in (0, cols - 1) or i == 0 else color
            s.hull([np.array(p) + (0, 0, z) for p in (rows[i][k], rows[i][k + 1], rows[i + 1][k], rows[i + 1][k + 1]) for z in (-thick / 2, thick / 2)], mix(c, 0, 0.07 * (k % 2)))
        a, b = np.array(rows[-1][k]), np.array(rows[-1][k + 1])  # ragged end
        tip = (a + b) / 2 + (rng.uniform(-0.1, 0.1) * wide, -tall * rng.uniform(0.08, 0.26), 0.2)
        s.hull([p + np.array((0, 0, z)) for p in (a, b, tip) for z in (-thick / 2, thick / 2)], dark if k in (0, cols - 1) else color)
    return s


def skull(s, at, k, m=None):
    """Ram skull, facing +Z."""
    q, half = Shape(), Shape()
    q.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((1, 1.2, -0.8), (1, 1.2, 0.5), (1.15, 0.1, -0.7), (1.15, 0.1, 0.8), (0.42, -1.9, 1.5), (0.5, -1.7, 0.4))], BONE)
    half.hull([(0.35, 0.35, 1.0), (0.95, 0.5, 0.95), (0.85, -0.25, 1.05), (0.45, -0.2, 1.16), (0.6, 0.1, 0.4)], HOLLOW)
    half.hull([(0.05, -1.2, 1.34), (0.3, -1.25, 1.36), (0.15, -1.75, 1.56), (0.12, -1.4, 0.9)], HOLLOW)
    path = curve([(0.8, 0.9, -0.1), (2.2, 1.5, -0.5), (3.1, 0.4, -0.2), (2.7, -1.0, 0.7), (1.9, -1.0, 1.5)], 7)
    loft(half, around(path, taper(0.66, 0.08, 7, 1.4), 5), lambda i, j: BONE2 if i % 2 else mix(BONE2, DARK, 0.35))
    both(q, half)
    q.verts = [tuple(np.array(v) * k) for v in q.verts]
    return pose(s, q, at, m)


# ---------------------------------------------------------------- the ring
def ring_floor():
    """Trodden earth, worn slabs let into it, and claw marks raked across the middle."""
    s, rng, n = Shape(), np.random.default_rng(3), 36
    pts, faces, cols = [(0, 0.45, 0)], [], []
    for i, r in enumerate((7, 14, 21, 28, 34, 39.5)):
        pts += [tuple(rim(360 * (k + 0.5 * (i % 2)) / n, r, 0.45 + (0 if i == 5 else rng.uniform(-0.05, 0.1)))) for k in range(n)]
    pts += [tuple(rim(360 * (k + 0.5) / n, 40.5, -3)) for k in range(n)]
    tones = [mix(c, DARK, 0.2) for c in (EARTH, mix(EARTH, EARTH2, 0.5), EARTH2, mix(EARTH2, DARK, 0.14))]

    def tone(i):
        return tones[3] if i == 5 else tones[min(3, int(rng.uniform(0, 2) + (i > 3) + (i == 0) * 2))]
    for i in range(-1, 6):
        a, b = 1 + i * n, 1 + (i + 1) * n
        for k in range(n):
            j = (k + 1) % n
            faces += [(0, 1 + k, 1 + j)] if i < 0 else [(a + k, b + k, a + j), (a + j, b + k, b + j)] if i % 2 else [(a + k, b + k, b + j), (a + k, b + j, a + j)]
            cols += [tone(i + 1) for _ in range(1 if i < 0 else 2)]
    s.poly(pts, faces, cols)
    for k in range(34):  # slabs, thick round the middle and thinning out
        r, a = (9.5, k * 40) if k < 9 else (16.5, k * 30 + 12) if k < 21 else (rng.uniform(24, 35), k * 137.5)
        if rng.uniform() < 0.86:
            block(s, rim(a, r, 0.3), (rng.uniform(4.4, 5.8) if k < 21 else rng.uniform(3, 5), 0.9, rng.uniform(4.2, 5.2)), mix((STONE, STONE2, STONE3)[k % 3], EARTH, rng.uniform(0.1, 0.35)),
                  rot(a + rng.uniform(-9, 9), rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5)), 0.3)
    s.cylinder((0, 0.1, 0), 5.6, 0.75, STONE2, 10).cylinder((0, 0.2, 0), 4.6, 0.8, SHADOW, 10).cylinder((0, 0.3, 0), 3.9, 0.85, mix(RED2, EARTH, 0.3), 10)
    for k in range(3):
        s.hull([(x, y, z) for x, z in ((k * 1.9 - 3.0, 2.4 - k * 0.5), (k * 1.9 - 1.6, 2.8 - k * 0.5), (k * 1.9 - 0.6, -2.6 - k * 0.2)) for y in (0.5, 1.28)], HOLLOW)
    return s


def kerb(seed=1):
    """A quarter of the ring's edge, its middle at +Z: two courses of rough stone, stakes leaning out, a thorn root over it."""
    s, rng = Shape(), np.random.default_rng(seed)
    for a in np.arange(-32, 33, 8):  # dark heart, seen only between the stones
        s.hull([rim(a + d, r, y) for d in (-4.1, 4.1) for r, y in ((39.4, -4), (43.6, -4), (39.8, 3.2), (43.2, 3.2))], SHADOW)
    for row, (y, high, out) in enumerate(((-0.6, 4.6, 0.5), (2.75, 2.3, 0))):
        a = -36.5
        while a < 35.5:
            w = min(rng.uniform(6.0, 10.5), 36.5 - a)
            w = 36.5 - a if 36.5 - a - w < 3 else w
            r, k = 41.5 + rng.uniform(-0.3, 0.3), rng.uniform(-0.25, 0.35)
            block(s, rim(a + w / 2, r, y + k / 2), (math.radians(w) * 41.5 - 0.25, high + k, 5.2 + out + rng.uniform(-0.3, 0.5)), mix((STONE, STONE2, STONE3)[int(rng.integers(3))], SHADOW, rng.uniform(0, 0.22)),
                  rot(a + w / 2 + rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(-2, 2)), 0.55, 0.97)
            if row and rng.uniform() < 0.5:
                block(s, rim(a + w / 2, r + rng.uniform(-1, 1), y + 1.35), (2.6, 0.5, 2.8), MOSS if rng.uniform() < 0.6 else MOSS2, rot(a + 20), 0.25, 0.8)
            a += w
    for e in (-1, 1):  # broad end stones, cut to a point and daubed red
        b, m = rim(e * 34.6, 41.5), rot(e * 34.6)
        block(s, b + (0, 1.6, 0), (4.6, 11, 7.2), STONE2, m, 0.7, 0.9)
        s.hull([b + m @ np.array(p) for p in [(x * w, y, z * d) for x in (-1, 1) for z in (-1, 1) for w, y, d in ((2.5, 6.8, 3.7), (2.2, 7.8, 3.4))] + [(0, 11.2, 1.8)]], STONE3)
        for y in (3.4, 5.0):
            for d in (-1, 1):
                s.hull([b + m @ np.array((x, y + h - abs(x) * 0.5, z * d)) for x in (-1.7, 0, 1.7) for h in (0, 0.9) for z in (3.0, 3.8 - y * 0.03)], RED)
    for k, a in enumerate(np.linspace(-29, 29, 11)):
        log(s, rim(a, 44.6, -3), rim(a + rng.uniform(-2, 2), 49 + rng.uniform(-0.8, 1.4), 8.6 + rng.uniform(-1, 2.2)), rng.uniform(0.75, 1.05), (WOOD, BARK, WOOD2)[k % 3], 7, k, 2.8)
    for a, b in ((-31, -11), (-11, 11), (11, 31)):
        log(s, rim(a, 46.8, 2.9), rim(b, 46.8, 3.3), 0.5, DARK, 6)
    path = curve([rim(-30, 46, -2), rim(-25, 43, 3.2), rim(-17, 40.6, 4.7), rim(-8, 42.6, 4.6), rim(1, 40.0, 4.2), rim(9, 41.5, 5.2), rim(18, 43.4, 4.6), rim(24, 40.2, 3.4), rim(27, 38.2, -1.5)], 26)
    bark(s, path, [0.5 + 0.55 * math.sin(math.pi * (k + 2) / 29) for k in range(26)], seed, 6, moss=0.15, twist=0.1)
    for k in range(3, 24):
        d = rim(rng.uniform(0, 360), 1) + (0, rng.uniform(0.4, 1.1), 0)
        spike(s, path[k], np.array(path[k]) + d / np.linalg.norm(d) * rng.uniform(1.8, 2.7), 0.3, DARK, RED2, 4)
    return s


def basket(s, at, k=1.0):
    """Iron fire basket with a clawed rim. The fire is a separate mesh standing 0.8 * k above at."""
    at = np.array(at, float)
    s.cylinder(at, 1.0 * k, 0.6 * k, IRON, 8, 1.5 * k)
    for y, r in ((0.5, 1.5), (2.0, 2.0)):
        hoop(s, at + (0, y * k, 0), (0, 1, 0), r * k, 0.25 * k, 0.4 * k, IRON2, 8)
    for a in range(0, 360, 45):
        spike(s, at + rim(a, 1.35 * k, 0.3 * k), at + rim(a, 2.7 * k, 3.4 * k), 0.26 * k, IRON, sides=4, bend=rim(a, 0.3 * k))
    for a in (20, 140, 260):
        log(s, at + rim(a, 1.2 * k, 0.7 * k), at + rim(a + 180, 0.9 * k, 1.5 * k), 0.4 * k, DARK, 6)
    return s


def tusk():
    """One of a pair at each way in: a barbed timber horn that curls over the way (+X), banded in iron, a fire basket behind it."""
    s, radii = Shape(), taper(2.3, 0.16, 16, 1.5)
    path = curve([(-1.5, -6, 0), (-1.2, 2, 0), (-2.4, 9, 0), (-1.4, 16, 0), (2.4, 21.5, 0), (7.5, 23.6, 0)], 16)
    bark(s, path, radii, 5, 10, (DARK, BARK, HOLLOW), 0.0, 0.1, 0.05)
    for k in (4, 7, 10):
        p, t, r = *frames(path)[k][:2], radii[k]
        hoop(s, p, t, r * 1.02, 0.45, 1.5, IRON, 10)
        for a in (90, 210, 330) if k < 10 else (90,):
            d = np.array((-math.sin(math.radians(a)), 0.45, math.cos(math.radians(a))))
            spike(s, p + d * r * 0.8, p + d * (r + 2.6 - k * 0.12), 0.55, IRON2, BONE2, 5)
    for k, (x, z, w) in enumerate(((-3, 2.6, 4.2), (1.6, 2.2, 3.4), (-1, -2.8, 4.4), (-4.4, -1.2, 3.2), (2, -1.4, 2.8))):
        boulder(s, (x, 0.2, z), (w, w * 0.9, w), STONE, MOSS if k % 2 else STONE3, SHADOW, 10, k)
    for a, z in ((0, 2.1), (180, -2.1)):
        skull(s, (-1.5, 12.6, z), 1.25, rot(a, -8))
    log(s, (-2.2, 8.2, 0), (-8.2, 9.2, 0), 0.6, WOOD, 7)
    log(s, (-2.0, 3.4, 0), (-6.6, 8.6, 0), 0.5, DARK, 6)
    return basket(s, (-7.4, 9.6, 0))


def giant_body():
    """The Guardian from the waist up: trunks wound round one another, open at the chest where its heart shows."""
    s, rng = Shape(), np.random.default_rng(7)
    core = [(0, -6, -3), (0, 10, -4), (0, 24, -6), (0, 38, -5), (0, 52, 0), (0, 62, 7)]
    loft(s, [[np.array(p) + (math.cos(a) * r * 1.25, 0, math.sin(a) * r * 0.8) for a in np.arange(12) * math.pi / 6] for p, r in zip(core, (13, 11, 8.5, 9, 12, 7))], HOLLOW)
    for k, (foot, waist, chest, top, r) in enumerate((
            ((-27, -5, 6), (-8, 23, 2), (-17, 45, 7), (-25, 60, 5), 5.2), ((27, -5, 9), (8.5, 24, 2), (17, 44, 7), (25, 60, 5), 5.4), ((-15, -5, 20), (-5, 22, 5), (-13, 38, 10), (-19, 57, 11), 4.2),
            ((14, -5, 21), (5.5, 21, 5), (13, 37, 10), (18, 58, 11), 4.4), ((-24, -5, -16), (-8, 24, -8), (-14, 44, -8), (-20, 62, -3), 5.0), ((23, -5, -17), (9, 24, -8), (15, 45, -8), (21, 62, -3), 5.2),
            ((2, -5, -24), (0, 24, -13), (0, 46, -12), (0, 63, -1), 6.0), ((-34, -5, -4), (-10, 20, -3), (-6, 34, -10), (6, 60, -7), 3.6), ((35, -5, -3), (11, 21, -3), (8, 36, -11), (-7, 61, -7), 3.6))):
        mid = (np.array(foot) * 0.42 + np.array(waist) * 0.58) * (1, 0.72, 1)
        bark(s, curve([foot, mid, waist, chest, top], 15), r * np.interp(np.linspace(0, 1, 15), (0, 0.22, 0.5, 0.8, 1), (1.35, 1.0, 0.82, 1.2, 0.85)), 20 + k, 10, moss=0.4)
    for e in (-1, 1):  # ribs that close over the heart
        for y, reach, z in ((49, 3.4, 15.5), (43.5, 2.2, 15), (38, 1.8, 13.4)):
            bark(s, curve([(e * 15, y + 4, 8), (e * 10, y + 1.5, z), (e * reach, y - 2, z + 1.6)], 8), taper(2.1, 0.5, 8), int(y) + e, 7, moss=0.1, twist=0.1)
        bark(s, curve([(e * 26, 62, 0), (e * 14, 66, 6), (0, 65, 11)], 8), taper(5.8, 3.8, 8), 50 + e, 9, moss=0.8)  # yoke of the shoulders
        for j, (a, b, r) in enumerate((((22, 62, -5), (34, 80, -13), 2.4), ((28, 60, 2), (45, 72, -4), 2.0), ((17, 66, -6), (20, 85, -17), 1.9), ((20, 50, -7), (41, 57, -17), 2.0))):  # snapped boughs on its back
            spike(s, np.array(a) * (e, 1, 1), np.array(b) * (e, 1, 1), r, BARK, CUT, 7, (0, -2 + j, 2))
    for k in range(9):  # smaller roots over the ground
        a = -110 + k * 27.5 + rng.uniform(-6, 6)
        far = rng.uniform(24, 31) if abs(a) > 50 else 20
        bark(s, curve([rim(a, 13, 7), rim(a + 5, 19, 2.4), rim(a - 6, far - 4, 0.8), rim(a + 4, far + 3, -2.5)], 8), taper(2.4, 0.6, 8), 70 + k, 7, moss=0.5)
    return s


def giant_arm():
    """Its left arm (+X), shoulder at the origin: three strands wound together, down to a fist of roots clenched on the kerb."""
    s, line = Shape(), curve([(0, 0, 0), (13, -1, 5), (24, -13, 14), (25, -30, 26), (20.5, -46, 38), (18.5, -55, 46)], 18)
    for k in range(3):
        path = []
        for i, (p, _, e, f) in enumerate(frames(line)):
            a, w = 2.094 * k + i * 0.17, (3.6, 4.2, 3.2, 2.6, 3.0, 3.4)[i // 3]
            path.append(p + e * math.cos(a) * w + f * math.sin(a) * w)
        bark(s, path, np.interp(np.linspace(0, 1, 18), (0, 0.25, 0.5, 0.8, 1), (4.6, 4.4, 3.5, 4.3, 3.6)), 30 + k, 9, moss=0.45)
    for d, r in (((15, 8, -8), 2.0), ((13, -5, -15), 1.6), ((5, 13, -13), 1.5)):
        spike(s, line[8], np.array(line[8]) + d, r, BARK, CUT, 7)
    wrist = np.array(line[-1])
    block(s, wrist + (-0.5, -1.4, 3), (11, 7.5, 9.5), BARK, rot(-24, 14), 2.2)
    for k, x in enumerate((-6.4, -2.4, 1.8, 6.0)):  # fingers hook over the top of the stones
        root, out = wrist + rot(-24) @ np.array((x, 0, 6)), rot(-24 + (k - 1.5) * 9) @ np.array((0, 0, 1))
        path = curve([root, root + out * 5 + (0, 2.6, 0), root + out * 9 + (0, -0.4, 0), root + out * 10.6 + (0, -6, 0)], 9)
        bark(s, path, taper(2.2, 1.2, 9), 90 + k, 7, moss=0.25)
        spike(s, path[-2], path[-1] - out * 0.8 + (0, -3.2, 0), 1.1, IRON2, HOLLOW, 6)
    path = curve([wrist + (-4, 0, -1), wrist + (-9, 1, 2), wrist + (-10, -3, 6), wrist + (-8.6, -8, 8)], 8)
    bark(s, path, taper(2.4, 1.2, 8), 95, 7, moss=0.25)
    return spike(s, path[-2], np.array(path[-1]) + (0.8, -3, 0.6), 1.1, IRON2, HOLLOW, 6)


def giant_head():
    """A long war mask of split timber, tusked and antlered. Neck joint at the origin; it looks down along +Z."""
    s, half = Shape(), Shape()
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((6.5, 12, 0), (8, 6, 7), (7.5, -6, 6.5), (4, -13, 7), (7, 10, 10), (5, -9, -1), (8, 4, -5))], HOLLOW)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((2.4, 14, 10.6), (3.4, 7, 12.6), (2.1, -5, 17.2), (3.0, -7.5, 15.6), (4.2, 7, 9), (3.0, -7, 10), (1.4, 18, 7))], BARK2)  # nose ridge
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.55, 15, 11.6), (0.75, 7, 13.6), (0.5, -4, 18.0), (0.7, 7, 12), (0.5, -4, 16.6))], CUT)
    half.hull([(1.6, 8.5, 13), (11.8, 12.6, 7.5), (13.6, 10.6, 3), (12, 8.2, 8.6), (2.2, 5.0, 14.4), (3, 12, 9.5), (11, 15, 3)], BARK2)  # angry brow
    half.hull([(2.8, 13.4, 9.6), (10.6, 17.2, 4), (7.5, 21, 0), (1.2, 18.5, 6.6), (4, 14, 4), (9, 14, 0)], BARK)
    half.hull([(3.4, 1.6, 13.6), (11.2, 3.4, 9.4), (12.6, -2, 5.6), (7.6, -9.5, 10), (3.8, -5.6, 14.6), (8, 0, 6)], BARK)  # cheek
    half.hull([(10.4, 6, 7.4), (14.6, 9, 1), (15, -2, 0), (11.6, -6.5, 5), (10, 2, 2)], mix(BARK, DARK, 0.5))
    half.hull([(0, -11.4, 15), (4.6, -10.6, 12.6), (8.4, -8, 7), (6.4, -13.6, 7.6), (0, -16.6, 12.8), (0, -14, 7)], BARK2)  # jaw
    half.hull([(5.0, 0.9, 13.2), (9.6, 1.9, 10.9), (8.4, -2.6, 11.2), (5.6, -3.4, 13.6), (7, -1, 9)], RED2)  # war paint
    for a, b, r in (((5.4, -9.8, 12.4), (8.8, -3.4, 19), 1.15), ((2.6, -11.2, 14), (3.8, -6.6, 18), 0.8)):  # tusks
        spike(half, a, b, r, BONE2, BONE, 7, (0.9, -1.4, 1.2))
    for k in range(4):  # beard of roots
        x = 0.8 + k * 2.1
        bark(half, curve([(x, -12, 11 - k * 0.7), (x + 0.6, -18, 12.5 - k), (x - 0.4 + k * 0.7, -25 + k * 2.4, 10 - k)], 7), taper(1.3, 0.18, 7), 110 + k, 6, moss=0.1)
    for k, (y, z, long) in enumerate(((13, -2, 9), (8, -4, 10), (2, -4, 8.4), (-4, -2, 6.4))):  # splinters swept back like a mane
        spike(half, (9, y, z), (13 + long * 0.8, y + 4 - k * 1.6, z - long), 1.7, BARK, CUT, 5)
    main = curve([(6, 15, 0), (13, 22, -6), (22, 28, -7), (29, 38, -2), (29, 50, 4)], 13)
    bark(half, main, taper(2.5, 0.35, 13, 1.2), 120, 8, (BARK2, CUT, DARK), 0.12)
    for i, out, r in ((3, (-3, 13, 7), 1.4), (5, (6, -1, 11), 1.3), (6, (12, 6, -4), 1.3), (8, (-6, 13, -2), 1.2), (9, (9, 7, 6), 1.0), (10, (-7, 8, 4), 0.8)):
        spike(half, main[i], np.array(main[i]) + out, r, BARK2, CUT, 6, (0, -1.6, 0.8))
    return pose(Shape(), both(s, half), m=rot(0, 24))


def giant_eyes():
    half = Shape().hull([(4.3, 5.2, 14.3), (10.6, 8.0, 10.4), (10.2, 6.0, 10.6), (5.0, 2.9, 14.4), (7, 5, 7)], FLAME)
    return pose(Shape(), both(Shape(), half), m=rot(0, 24))


def leaves(parts, seed):
    """Moss and leaf masses with a jagged edge: drooping blades over a low mound."""
    s, r = Shape(), np.random.default_rng(seed)
    for at, size in parts:
        at, size = np.array(at, float), np.array(size, float)
        for tier, (n, far, drop) in enumerate(((13, 1.0, -0.55), (9, 0.66, 0.1), (5, 0.34, 0.5))):
            for k in range(n):
                a, w = 2 * math.pi * (k + 0.5 * tier) / n + r.uniform(-0.15, 0.15), size[0] * 0.24
                d, side = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
                root, tip = at + d * size * far * 0.25 + (0, size[1] * (0.35 + 0.3 * tier), 0), at + d * size * far * r.uniform(0.85, 1.15) + (0, size[1] * drop, 0)
                mid = (root + tip) / 2 + (0, size[1] * 0.3, 0)
                solid(s, [root - side * w * 0.6, root + side * w * 0.6, mid - side * w, mid + side * w, mid + (0, w * 0.5, 0), tip, mid - (0, w * 0.4, 0)],
                      [(0, 4, 1), (0, 2, 4), (1, 4, 3), (4, 2, 5), (4, 5, 3), (0, 1, 6), (0, 6, 2), (1, 3, 6), (2, 6, 5), (3, 5, 6)], mix((MOSS2, MOSS, 0x86AB50)[tier], 0x3C5C2C, r.uniform(0, 0.3)))
    return s


def cover_stone():
    """Standing stone, split and leaning, clawed on both faces."""
    s, m = Shape(), rot(0, -7, 4)
    s.hull([m @ np.array(p) for p in ((-4.6, -4, -2.2), (4.4, -4, -2.4), (4.6, -4, 2.2), (-4.4, -4, 2.4), (-4.2, 6.4, -1.7), (1.2, 10.6, -1.4), (1.0, 10.2, 1.4), (-4.0, 6.0, 1.8), (2.6, 3.0, -2.0), (2.4, 2.6, 2.0))], STONE)
    s.hull([m @ np.array(p) for p in ((4.7, -4, -2.1), (4.7, -4, 2.0), (3.0, 2.8, 1.9), (3.1, 3.2, -1.9), (1.7, 10.2, -1.2), (1.6, 9.9, 1.1), (4.6, 7.2, 0.9), (4.7, 7.4, -1.0))], STONE2)
    for z in (-1, 1):
        for k in range(3):
            s.hull([m @ np.array((x, y, z * w)) for x, y in ((-3.2 + k * 1.3, 6.2 - k * 0.2), (-2.6 + k * 1.3, 6.4 - k * 0.2), (-1.7 + k * 1.1, 1.6)) for w in (1.5, 2.12)], HOLLOW)
    for k, (x, z, w) in enumerate(((-5.4, 1.4, 3), (5.6, -1, 2.6), (3.4, 3.2, 2.2), (-2, -3.4, 2.6))):
        boulder(s, (x, 0.1, z), (w * 1.2, w, w), STONE2, MOSS if k % 2 else STONE, SHADOW, 12, 30 + k)
    for z in (-1, 1):  # a raised band of angular runes, and chips off the corners
        for k in range(4):
            x = k * 1.75 - 3.4
            s.hull([m @ np.array((x + dx, 0.2 + dy, z * w)) for dx, dy in ((0, 0), (1.2, 0.35), (1.3, 1.5), (0.1, 1.2)) for w in (1.6, 2.36)], STONE3)
            s.hull([m @ np.array((x + dx, 0.2 + dy, z * w)) for dx, dy in (((0.3, 0.3), (0.55, 0.35), (1.0, 1.2), (0.7, 1.15)) if k % 2 else ((0.3, 1.0), (0.5, 1.15), (1.0, 0.55), (0.8, 0.45))) for w in (1.7, 2.46)], RED2)
        for x, y in ((-4.4, 3.2), (-0.9, 8.6), (3.4, 6.6)):  # flakes gone from the edges
            s.hull([m @ np.array((x + dx, y + dy, z * w)) for dx, dy in ((-0.7, -0.9), (0.5, -0.4), (0.9, 0.7), (-0.2, 1.0)) for w in (1.2, 1.98 if y < 5 else 1.76)], STONE3)
    return block(s, (-3.6, 6.0, 0), (2.6, 1.0, 3.4), MOSS, m, 0.4, 0.7)


def cover_stump():
    """Hacked stump of a great tree: step up on a root, then on top. A woodsman's axe is still in it."""
    s = Shape()
    bark(s, [(0, -4, 0), (0, 0, 0), (0.1, 1.6, 0), (0.2, 4, 0.1), (0.3, 5.8, 0.1)], [7.2, 6.0, 4.9, 4.5, 4.6], 8, 14, moss=0.5, twist=0.08)
    s.cylinder((0.3, 5.3, 0.1), 4.1, 0.75, CUT, 12, 3.9).cylinder((0.3, 5.4, 0.1), 2.7, 0.85, mix(CUT, BARK, 0.3), 10, 2.6).cylinder((0.3, 5.5, 0.1), 1.3, 0.85, BARK, 8, 1.2)
    for k, a in enumerate((20, 95, 150, 230, 300)):
        bark(s, curve([rim(a, 3.6, 3.4), rim(a + 6, 6.6, 1.5), rim(a - 4, 9.4, -0.4), rim(a + 5, 11.4, -2.6)], 7), taper(1.6, 0.6, 7), 40 + k, 7, moss=0.45)
    for a, h in ((60, 4.6), (120, 3.2), (265, 5.4), (330, 3.4)):
        spike(s, rim(a, 4.0, 4.4), rim(a, 4.9, 5.6 + h * 0.55), 1.1, BARK, CUT, 5)
    log(s, (2.0, 6.2, 1.0), (6.2, 11.6, 2.6), 0.36, WOOD2, 7)
    return s.hull([(x, y, z) for x, y in ((0.2, 6.6), (1.6, 4.8), (3.0, 7.0), (2.0, 8.1)) for z in (0.8, 1.35)], IRON2)


def shield(s, at, m, color):
    q = Shape().cylinder((0, 0, 0), 2.5, 0.5, color, 12, 2.2, pitch=90).cylinder((0, 0, 0.4), 0.9, 0.55, IRON2, 8, 0.4, pitch=90)
    return pose(s, hoop(q, (0, 0, 0.25), (0, 0, 1), 2.25, 0.4, 0.65, IRON, 12), at, m)


def barricade():
    """Spiked log on crossed trestles, shields roped to it. Chest high, open underneath."""
    s = log(Shape(), (-8.4, 4.4, 0), (8.6, 4.9, 0), 1.25, BARK, 10, 2)
    for x in (-5.6, 5.8):
        for d in (-1, 1):
            log(s, (x + d * 0.5, -2.6, d * 4.2), (x - d * 0.4, 8.2, -d * 2.4), 0.72, WOOD, 7, int(x) + d, 1.8)
        rope(s, (x, 4.6, 0), (1, 0, 0), 1.35, 4, 0.55)
    for k in range(5):
        for d in (-1, 1):
            spike(s, (k * 1.75 - 4.2, 4.6, d * 0.8), (k * 1.75 - 4.2 + 0.4 * d, 4.0 + k % 3, d * 4.4), 0.5, WOOD2, CUT, 4)
    for x, d, c in ((-2.6, 1, RED2), (2.8, 1, WOOD2), (0.4, -1, RED2)):
        shield(s, (x, 4.2, d * 1.9), rot(0 if d > 0 else 180, -12, x * 3), c)
    return s


def claws(seed=2):
    """Root claws that burst out of the ground. As modelled they are out; sunk 9 studs they are gone."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(7):
        a, far = k * 60 + r.uniform(-12, 12), 0.6 if k == 6 else r.uniform(2.6, 3.4)
        h = 9 if k == 6 else r.uniform(5, 7.4)
        path = curve([rim(a, far + 1.2, -4), rim(a, far + 1.6, 0.5), rim(a, far + 1.2, h * 0.6), rim(a, max(far - 1.2, 0), h)], 7)
        bark(s, path, taper(1.15, 0.08, 7, 1.3), 60 + k, 6, (BARK, BARK2, RED2), 0.0, 0.12)
        for j in (2, 3):
            spike(s, path[j], np.array(path[j]) + rim(a + 60 * (-1) ** j, 1.6, 1.0), 0.3, RED2, sides=4)
    return s


def cracked(seed=6):
    """Heaved earth where the claws come up."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(9):
        a = 40 * k + r.uniform(-8, 8)
        s.hull([rim(a + d, q, y) for d, q, y in ((-17, 3.2, -1), (17, 3.2, -1), (0, 2.6, 1.9), (-15, 6.4, -1), (15, 6.4, -1), (-9, 3.4, 1.5), (9, 3.4, 1.4))], mix(EARTH2, DARK, r.uniform(0.1, 0.4)))
    return s


def drum():
    """War drum on tusked legs: beat it to start the fight."""
    s = Shape().cylinder((0, 3.6, 0), 3.4, 2.3, RED2, 14, 4.3).cylinder((0, 5.9, 0), 4.3, 2.0, RED2, 14, 3.9)
    for y, r in ((3.7, 3.45), (5.9, 4.3), (7.7, 3.95)):
        hoop(s, (0, y, 0), (0, 1, 0), r - 0.1, 0.4, 0.7, IRON, 14)
    for k in range(14):
        a = 360 * k / 14
        s.beam(rim(a, 4.12, 7.5), rim(a + 12.9, 4.42, 5.9), 0.22, ROPE).beam(rim(a + 12.9, 4.42, 5.9), rim(a, 3.75, 4.0), 0.22, ROPE)
    for a in (45, 135, 225, 315):
        path = curve([rim(a, 5.6, -2.4), rim(a, 6.0, 1.5), rim(a, 4.8, 4.6), rim(a, 6.8, 9.6)], 8)
        loft(s, around(path, (0.95, 0.9, 0.85, 0.85, 0.8, 0.65, 0.4, 0.05), 7), lambda i, k: BONE if (i + k) % 2 else BONE2)
        rope(s, path[3], (0, 1, 0.1), 0.9, 3, 0.45)
    return s


def altar():
    """Prize table: a cleft boulder held in a hand of roots."""
    s = block(Shape(), (0, 0.6, 0), (10, 5.2, 8), STONE2, None, 1.2, 0.92)
    block(block(s, (0, 3.9, 0), (7.6, 1.6, 6), STONE3, None, 0.5, 0.95), (0, -0.4, 5.2), (7, 3.2, 3.4), STONE, None, 0.5, 0.94)
    for k, a in enumerate((35, 100, 145, 215, 260, 325)):
        bark(s, curve([rim(a, 9, -3), rim(a, 7.6, 1.6), rim(a + 6, 5.2, 4.6), rim(a, 6.2, 8.4), rim(a, 4.4, 10.8)], 9), taper(1.5, 0.12, 9, 1.4), 200 + k, 7, moss=0.3)
    return s


def rack():
    """Weapon rack: two arms of antler for each blade."""
    s = Shape()
    for x in (-3.4, 3.4):
        log(s, (x, -2.5, 0), (x * 1.05, 8.2, 0), 0.6, WOOD, 7, int(x), 1.6)
        log(s, (x, -1.6, 2.6), (x, 3.6, 0.2), 0.42, DARK, 6)
        for y in (2.6, 4.8, 7.0):
            spike(s, (x, y - 0.3, 0.3), (x * 1.04, y + 0.7, 2.6), 0.32, BONE2, BONE, 5, (0, -0.7, 0.3))
    for y in (1.4, 5.8):
        log(s, (-4.4, y, -0.4), (4.4, y + 0.1, -0.4), 0.4, WOOD2, 6)
    return s


def war_pole():
    """Tall banner pole, crossed timbers and a ram skull; the cloth is separate."""
    s = log(Shape(), (0, -5, 0), (0.5, 31, 0), 0.95, WOOD, 8, 4, 3.4)
    log(s, (-5.2, 25.0, 0.9), (5.8, 25.6, 0.9), 0.55, DARK, 7)
    rope(s, (0.4, 25.3, 0.4), (0, 1, 0), 1.0, 4, 0.5)
    rope(s, (0.1, 7.4, 0), (0, 1, 0), 1.3, 4, 0.6)
    for d in (-1, 1):
        log(s, (d * 4.2, -2, -d * 1.4), (d * 0.3, 8, 0), 0.6, BARK, 7, d)
        spike(s, (d * 5, 25.3, 0.9), (d * 7.6, 28.4, 0.9), 0.5, IRON2, BONE2, 5, (0.6 * d, -0.4, 0))
    skull(s, (0.45, 28.2, 1.2), 1.15, rot(0, -8))
    for k, (x, z) in enumerate(((2, 2), (-2.4, 1.6), (-0.4, -2.6))):
        boulder(s, (x, 0, z), (3, 2.4, 2.8), STONE, STONE3, SHADOW, 9, 80 + k)
    return s


def common(kit):
    """Stand-ins and small parts used at every spot."""
    kit.mesh("VVA_STAND_IN_BLADE", Shape().box((-1.7, 0.45, 0), (1.5, 0.5, 0.5), 0x8A7A66).box((-0.8, 0.45, 0), (0.4, 0.7, 1.4), 0x8A7A66).box((0.95, 0.45, 0), (3.1, 0.3, 0.9), 0x9FA39F))
    kit.mesh("VVA_STAND_IN_PRIZE", Shape().box((0, 1.1, 0), (2.6, 2.2, 2.0), 0x9A7B4F).box((0, 2.5, 0), (2.6, 0.6, 2.0), 0x86693F).box((0, 1.9, 1.05), (0.7, 0.8, 0.3), 0xB9A05A))
    kit.mesh("VVA_FIRE_GLOW", fire(1.9, 6.2, 2), solid=False, anim="Flicker", effect="Fire", emit=(0, 1.6, 0))
    kit.mesh("VVA_FLAG", flag(7.4, 15, RED, RED2, 1), solid=False, anim="Sway")
    kit.show("VVA_FLAG", "EMBLEM", (0, -8.6, 0.6), (4, 4, 0.4), kind="emblem")
    kit.mesh("VVA_WAR_POLE", war_pole())
    kit.fit("VVA_WAR_POLE", "VVA_FLAG", (0.4, 25.0, 1.7))
    kit.mesh("VVA_BARRICADE", barricade())
    kit.mesh("VVA_RACK", rack())
    for k, y in enumerate((2.95, 5.15, 7.35)):
        kit.show("VVA_RACK", f"WEAPON_{k + 1}", (0, y, 1.7), (5, 1.2, 1.4), "VVA_STAND_IN_BLADE" if k != 2 else None, kind="weapon")


def ring(kit, put):
    kit.mesh("VVA_RING_FLOOR", ring_floor())
    for k, a in enumerate((0, 60, 120, 180, 240, 300)):
        kit.show("VVA_RING_FLOOR", f"SPAWN_{k + 1}", tuple(rim(a, 13, 0.6)), (4, 6, 4), yaw=a + 180, kind="spawn")
    kit.mesh("VVA_RING_KERB", kerb())
    kit.mesh("VVA_RING_TUSK", tusk())
    kit.fit("VVA_RING_TUSK", "VVA_FIRE_GLOW", (-7.4, 10.4, 0))
    kit.show("VVA_RING_TUSK", "WAY_IN", (8, 0, 0), (14, 12, 4), kind="trigger")
    kit.mesh("VVA_GIANT", giant_body(), seat="free")
    kit.mesh("VVA_GIANT_HEART_GLOW", Shape().rock((0, 0, 1.5), (12, 17, 10), FLAME, 3, 16).rock((0, 0.6, 4.6), (7, 11, 6.5), CORE, 5, 12), solid=False, anim="Pulse", effect="Glow")
    kit.mesh("VVA_GIANT_HEAD", giant_head(), anim="Sway")
    kit.mesh("VVA_GIANT_EYES_GLOW", giant_eyes(), solid=False, anim="Pulse", effect="Glow")
    arm = giant_arm()
    kit.mesh("VVA_GIANT_ARM_L", arm, seat="free")
    kit.mesh("VVA_GIANT_ARM_R", pose(Shape(), arm, flip=True), seat="free")
    kit.mesh("VVA_GIANT_MOSS", leaves((((-25, 64, 1), (13, 6, 12)), ((25, 64, 1), (13, 6, 12)), ((0, 67, -3), (15, 6, 11)), ((-13, 60, -11), (12, 5, 9)), ((14, 59, -12), (12, 5, 9))), 5), solid=False, anim="Foliage", pivot=(0, 62, 0))
    kit.mesh("VVA_GIANT_MANE", pose(Shape(), leaves((((0, 19, -3), (12, 5, 9)), ((-8, 13, -6), (9, 5, 8)), ((8, 13, -6), (9, 5, 8))), 9), m=rot(0, 24)), solid=False, anim="Foliage", pivot=(0, 12, 0))
    for part, at in (("HEART_GLOW", (0, 43, 6)), ("HEAD", (0, 66, 16)), ("EYES_GLOW", (0, 66, 16)), ("MANE", (0, 66, 16)), ("ARM_L", (25, 60, 4)), ("ARM_R", (-25, 60, 4)), ("MOSS", (0, 0, 0))):
        kit.fit("VVA_GIANT", "VVA_GIANT_" + part, at)
    kit.mesh("VVA_COVER_STONE", cover_stone(), seat="free")
    kit.mesh("VVA_COVER_STUMP", cover_stump(), seat="free")
    kit.mesh("VVA_CRACKED_GROUND", cracked())
    kit.mesh("VVA_ROOT_CLAWS", claws())
    kit.fit("VVA_CRACKED_GROUND", "VVA_ROOT_CLAWS")
    kit.show("VVA_CRACKED_GROUND", "BURST", (0, 0, 0), (9, 9, 9), kind="hazard")
    kit.mesh("VVA_DRUM", drum())
    kit.mesh("VVA_DRUM_SKIN", Shape().cylinder((0, 7.75, 0), 3.95, 0.45, 0xC9AE82, 14, 3.7).cylinder((0, 7.8, 0), 1.7, 0.5, RED2, 10, 1.5))
    kit.fit("VVA_DRUM", "VVA_DRUM_SKIN")
    kit.show("VVA_DRUM", "START", (0, 8.3, 0), (7, 5, 7), kind="trigger")
    kit.mesh("VVA_ALTAR", altar(), seat="free")
    kit.show("VVA_ALTAR", "PRIZE", (0, 4.7, 0), (3, 4, 3), "VVA_STAND_IN_PRIZE", kind="prize")

    put("VVA_RING_FLOOR", 0, 0)
    for a in (0, 90, 180, 270):
        put("VVA_RING_KERB", 0, 0, a)
    for a in (45, 135, 225, 315):
        for d in (-1, 1):  # the pair curls together over the way in; their fires burn on the outside
            p = rim(a, 47) + rim(a + 90, 9.5 * d)
            put("VVA_RING_TUSK", p[0], p[2], a + (180 if d > 0 else 0))
    put("VVA_GIANT", 0, -58)
    for mesh, x, z, a in (("COVER_STONE", -21, 8, 70), ("COVER_STONE", 9, 25, 160), ("COVER_STUMP", 22, -3, 30), ("BARRICADE", -13, -18, 24), ("CRACKED_GROUND", -24, -11, 0), ("CRACKED_GROUND", 5, 3, 40),
                          ("CRACKED_GROUND", 20, 19, 100), ("CRACKED_GROUND", -9, 28, 200), ("ALTAR", 0, -31, 0)):
        put("VVA_" + mesh, x, z, a, y=0.4)
    for mesh, x, z, a in (("DRUM", 0, 53, 0), ("RACK", 19, 53.5, 196), ("RACK", -19, 53.5, 164), ("WAR_POLE", -53, 34, 20), ("WAR_POLE", 53, 34, -20), ("WAR_POLE", -30, 60, 10), ("WAR_POLE", 30, 60, -10)):
        put("VVA_" + mesh, x, z, a, y=None)


# ---------------------------------------------------------------- the climb
TALL = 78


def spine(y):
    """Middle of the fang at a height, and its radius: broad at the foot, hooked over at the tip."""
    t = min(1, max(0, y / TALL))
    return np.array((17 * t ** 2.2, y, -7 * math.sin(t * 2.6))), 21 * (1 - t) ** 0.8 + 4.2


def fang(low, high, seed):
    """Limestone broken along upright cracks: nine columns round a dark core, each with its own beds, ledges and overhangs."""
    s, rng, n = Shape(), np.random.default_rng(seed), 9
    side, levels = np.random.default_rng(5).uniform(0.84, 1.12, n), np.linspace(low, high, 9)
    loft(s, [[spine(y)[0] + rim(a, spine(y)[1] * 0.8) for a in range(0, 360, 30)] for y in levels], SHADOW)

    def edge(a, y, k):
        c, w = spine(y)
        return c + rim(a, w * k)
    for j in range(n):
        y, a = low - rng.uniform(0, 3), 360 / n * j
        while y < high - 2:
            tall = min(rng.uniform(7, 15), high - y)
            tall = high - y if high - y - tall < 4 else tall
            k, lean, tone = side[j] * rng.uniform(0.93, 1.09), rng.uniform(-0.05, 0.07), mix((STONE, STONE2, STONE3)[int(rng.integers(3))], SHADOW, rng.uniform(0, 0.25))
            half, tilt, first = 360 / n * rng.uniform(0.52, 0.6), rng.uniform(-1.6, 1.6), len(s.faces)
            pts = []
            for q, d, f in ((0, 0, 0.93), (0.12, 0, 1.0), (0.86, lean, 1.0), (1, lean, 0.9)):  # chamfered foot and shoulder
                pts += [edge(a + half * u, y + tall * q + tilt * u, (k + d) * f * (1.05 if u == 0.15 else 1 - 0.07 * abs(u))) for u in (-1, 0.15, 1)]
            pts += [edge(a + half * u, y + tall * q, 0.6) for u in (-1, 1) for q in (0, 1)]
            s.hull(pts, tone)
            for f in range(first, len(s.faces)):
                v = np.array([s.verts[i] for i in s.faces[f][:3]])
                m = np.cross(v[1] - v[0], v[2] - v[0])
                up = m[1] / max(np.linalg.norm(m), 1e-9)
                s.colors[f] = (MOSS, MOSS2)[j % 2] if up > 0.6 else mix(tone, SHADOW, 0.5) if up < -0.3 else mix(tone, SHADOW, rng.uniform(0, 0.16))
            for _ in range(2):  # a slab standing proud, or a chip
                u, h = rng.uniform(-0.6, 0.6), rng.uniform(0.2, 0.75)
                w, at, m = rng.uniform(2.6, 5.4) * (0.6 + 0.4 * (high < 40)), edge(a + half * u, y + tall * h, k * 0.95), rot(a + half * u, 0, rng.uniform(-12, 12))
                s.hull([at + m @ np.array(q) * w * rng.uniform(0.85, 1.15) for q in ((-0.5, -0.7, -0.4), (0.45, -0.8, -0.4), (0.5, 0.6, -0.4), (-0.4, 0.8, -0.4), (-0.4, -0.5, 0.34), (0.3, -0.62, 0.3), (0.36, 0.4, 0.22), (-0.3, 0.5, 0.18))], mix(tone, STONE3, 0.4))
            y += tall
    return s


def fang_tip():
    """The hooked point, bent over the nest. Origin where it leaves the nest's floor."""
    s, path = Shape(), curve([(-3, -9, 0), (-3.4, 0, 0), (-3.0, 9, 0), (0.4, 18, 0), (7.0, 24.6, 0), (15.5, 26.6, 0)], 13)
    start = len(s.faces)
    loft(s, [[p + (e * math.cos(q) + f * math.sin(q)) * w * k for q, k in zip(np.arange(9) * 2 * math.pi / 9, (1, 0.86, 1.08, 0.92, 1.05, 0.84, 1.1, 0.9, 1.02))] for (p, _, e, f), w in zip(frames(path), taper(6.2, 0.25, 13, 0.9))],
         lambda i, k: mix((STONE, STONE2, STONE3)[k % 3], SHADOW, 0.4 if k % 4 == 1 else 0.08 * (i % 3)))
    for f in range(start, start + 40):  # moss low on its back
        if f % 5 == 0:
            s.colors[f] = MOSS2
    for k in (5, 9):
        p, u = frames(path)[k][:2]
        hoop(s, p, u, taper(6.2, 0.25, 13, 0.9)[k] * 1.0, 0.7, 1.8, IRON, 10)
    rope(s, path[10], np.array(path[11]) - path[10], 1.5, 5, 0.6)
    return skull(s, (-3.0, 7.0, 6.0), 2.0, rot(0, -6))


def fang_foot():
    """Fallen blocks and thorn roots round the foot of the fang."""
    s, rng = Shape(), np.random.default_rng(12)
    for k in range(17):
        a = k * 21.2 + rng.uniform(-6, 6)
        w = rng.uniform(4, 9)
        boulder(s, rim(a, 24.5 + rng.uniform(-1, 3.5), w * 0.05), (w * 1.2, w * rng.uniform(0.7, 1.1), w), (STONE, STONE2)[k % 2], MOSS if k % 3 == 0 else STONE3, SHADOW, 16, 300 + k, 3.4, a)
    for k, a in enumerate((25, 118, 205, 300)):
        path = curve([rim(a, 31, -3), rim(a + 6, 26, 3), rim(a + 22, 21.5, 9), rim(a + 34, 19.5, 18), rim(a + 52, 18.5, 25), rim(a + 60, 15, 30)], 18)
        bark(s, path, taper(1.7, 0.3, 18), 310 + k, 7, moss=0.3)
        for j in range(3, 17, 2):
            spike(s, path[j], np.array(path[j]) + rim(a + 25 + rng.uniform(-50, 50), 2.6, rng.uniform(0, 2)), 0.42, DARK, RED2, 4)
    return s


def deck(seed=1, wide=11.0, deep=10.5, rail=True):
    """Goblin ledge: split planks on two fat brackets. Origin on the rock face, +Z outwards; top at Y 0."""
    s, rng = Shape(), np.random.default_rng(seed)
    x = -wide / 2
    while x < wide / 2 - 0.5:
        w = min(rng.uniform(1.5, 2.3), wide / 2 - x)
        board(s, (x + w / 2, -0.4 + rng.uniform(-0.06, 0.06), -3), (x + w / 2, -0.4, deep + rng.uniform(-0.7, 0.9)), w - 0.12, 0.8, mix((WOOD, WOOD2, 0x86603F)[int(rng.integers(3))], DARK, rng.uniform(0, 0.25)), rng=rng)
        x += w
    for d in (-1, 1):
        log(s, (d * wide * 0.36, -1.5, -5), (d * wide * 0.38, -1.4, deep + 1.4), 0.8, BARK, 8, d)
        log(s, (d * wide * 0.3, -10.5, -4), (d * wide * 0.37, -2.0, deep * 0.72), 0.85, DARK, 8, 3 + d)
        rope(s, (d * wide * 0.37, -1.6, deep * 0.7), (0, 0, 1), 0.85, 4, 0.55)
        spike(s, (d * wide * 0.38, -1.2, deep), (d * wide * 0.46, 1.6, deep + 3.6), 0.7, IRON2, BONE2, 5, (0, -1, 0.6))
    log(s, (-wide * 0.56, -1.3, deep * 0.66), (wide * 0.56, -1.2, deep * 0.62), 0.55, WOOD, 7)
    for k in range(int(wide / 2)):
        s.box((k * 2 - wide / 2 + 1.1, 0.05, deep * 0.64), (0.4, 0.25, 0.4), IRON, yaw=20 * k)
    if rail:
        log(s, (-wide * 0.46, -2, deep * 0.2), (-wide * 0.5, 4.6, deep * 0.2), 0.45, WOOD, 6, 7, 1.2)
        shield(s, (-wide * 0.5, 2.0, deep * 0.2), rot(-90, 0, 12), RED2)
    return s


def shroom(r=6.0, seed=3):
    """Bracket fungus to bounce on. Origin on the rock face, +Z outwards; the pad's top is at Y 0. Stem and cap in one."""
    s, rng, n = Shape(), np.random.default_rng(seed), 14
    rows = []
    for w, y in ((0.12, -5.2), (0.3, -4.0), (0.74, -2.3), (1.0, -1.2), (1.03, -0.6), (0.9, -0.05), (0.45, 0.25)):
        rows.append([(math.sin(a) * r * w * (1 + 0.05 * (k % 2)), y, r * 0.62 + math.cos(a) * r * w * 1.05 * (1 + 0.05 * (k % 2)) - (1 - w) * 3.2) for k, a in enumerate(np.arange(n) * 2 * math.pi / n)])
    loft(s, rows, lambda i, k: (0xC9AE7E, 0xBFA270, 0xD0B788, 0x8F2F22, RED, mix(RED, 0xE8641E, 0.35))[i] if i > 2 or k % 2 else 0xA98C5C)
    for k in range(9):  # raised spots
        a, q = k * 137.5, r * (0.18 + 0.085 * k)
        p = rim(a, q)
        s.cylinder((p[0], -0.1 - 0.1 * (q > r * 0.6), p[2] + r * 0.62), 0.75 - 0.04 * k, 0.45, 0xD9C08E, 7, 0.45 - 0.03 * k)
    return s


def crane():
    """Boom that carries a hanging deck. Origin on the rock face, +Z outwards; the chains hang from Z 13, 12 studs up."""
    s = Shape()
    log(s, (0, 12.5, -7), (0, 12.8, 17), 1.25, BARK, 9, 5)
    log(s, (0, 2, -5), (0, 12.2, 9), 1.0, DARK, 8, 6)
    for z in (9.4, 13):
        rope(s, (0, 12.75, z), (0, 0, 1), 1.3, 4, 0.6)
    s.beam((-5.2, 12.9, 13), (5.2, 12.9, 13), 1.3, WOOD, 6)
    for d in (-1, 1):
        s.cylinder((d * 4.4, 11.6, 13), 0.7, 0.9, IRON, 8)
    return spike(s, (0, 12.8, 16.6), (0, 15.4, 21), 1.1, IRON2, BONE2, 6, (0, -0.9, 0.5))


def swing_deck():
    """Deck on two chains. Origin at the boom, 12 studs over the planks."""
    s, rng = Shape(), np.random.default_rng(4)
    for d in (-1, 1):
        for z in (-3.6, 3.6):
            chain(s, (d * 4.4, -0.8, 0), (d * 4.6, -12.2, z), 1.25)
        log(s, (d * 4.6, -12.9, -5.4), (d * 4.6, -12.9, 5.4), 0.7, DARK, 7, d)
    for k in range(6):
        board(s, (-5.7, -12.2, -4.6 + k * 1.85), (5.7, -12.2, -4.6 + k * 1.85), 1.72, 0.7, mix(WOOD2, DARK, rng.uniform(0, 0.35)), (0, 0, 1), rng)
    return s


def ram(long=13.0):
    """Hanging log that swings across the way. Origin at the pin it hangs from; the log lies along Z."""
    s = Shape()
    s.cylinder((-0.9, 0, 0), 0.9, 1.8, IRON, 8, roll=-90)
    for z in (-1, 1):
        chain(s, (0, -0.4, 0), (0, -9.4, z * long * 0.3), 1.35)
        hoop(s, (0, -11.3, z * long * 0.3), (0, 0, 1), 1.95, 0.45, 1.2, IRON, 10)
    log(s, (0, -11.3, -long / 2), (0, -11.3, long / 2), 2.0, BARK, 11, 8)
    for d in (-1, 1):  # iron-shod ends
        q = Shape().cylinder((0, 0, 0), 2.35, 1.4, IRON, 10, 2.1).cylinder((0, 1.4, 0), 1.5, 0.6, IRON2, 8, 0.7)
        for a in range(0, 360, 60):
            spike(q, rim(a, 1.7, 0.8), rim(a, 3.1, 2.7), 0.45, IRON2, RED, 4)
        pose(s, q, (0, -11.3, d * (long / 2 - 0.9)), rot(0, 90 * d))
    return s


def treadwheel(r=13.5, wide=9.0):
    """Spiked treadwheel that carries climbers up on its boards. Turns about Z, axle at the origin."""
    s, n = Shape(), 12
    log(s, (0, 0, -wide / 2 - 2.6), (0, 0, wide / 2 + 2.6), 1.4, DARK, 10)
    for d in (-1, 1):
        z = d * wide / 2
        hoop(s, (0, 0, z), (0, 0, 1), 2.4, 0.9, 1.3, IRON, 10)
        hoop(s, (0, 0, z), (0, 0, 1), r - 2.2, 1.5, 1.1, WOOD, 24)
        hoop(s, (0, 0, z + d * 0.45), (0, 0, 1), r - 1.7, 0.6, 0.6, IRON, 24)
        for k in range(6):
            a = math.radians(60 * k + 15)
            u = np.array((math.sin(a), math.cos(a), 0))
            s.beam(u * 1.6 + (0, 0, z), u * (r - 1.6) + (0, 0, z), 1.15, WOOD2 if k % 2 else WOOD)
    for k in range(n):  # wide treads, a fang behind every other one
        a = 360 / n * k
        m = np.array([(math.cos(math.radians(a)), math.sin(math.radians(a)), 0), (-math.sin(math.radians(a)), math.cos(math.radians(a)), 0), (0, 0, 1)])
        q = Shape()
        block(q, (0, r - 0.7, 0), (4.4, 0.9, wide + 1.8), (WOOD2, WOOD)[k % 2], None, 0.2)
        block(q, (-1.7, r - 1.6, 0), (0.8, 1.6, wide + 1.0), DARK, None, 0.15)
        for d in (-1, 1):
            q.box((0, r - 0.15, d * wide * 0.42), (3.6, 0.3, 0.9), IRON)
            if k % 2:
                spike(q, (0, r - 1, d * (wide / 2 + 0.6)), (0, r + 1.6, d * (wide / 2 + 2.4)), 0.55, IRON2, RED, 5)
        pose(s, q, m=m.T)
    return s


def wheel_stand(axle=19.0, wide=9.0):
    """Two A-frames that hold the treadwheel. Origin on the ground under the axle."""
    s = Shape()
    for d in (-1, 1):
        z = d * (wide / 2 + 2.4)
        for e in (-1, 1):
            log(s, (e * 10.5, -5, z + d * 2.6), (-e * 1.3, axle + 3.2, z - d * 0.1 + e * 0.5), 1.15, WOOD if e > 0 else BARK, 9, e + d * 2)
            boulder(s, (e * 9.2, 0.2, z + d * 2.4), (4.6, 3.4, 4.2), STONE2, MOSS if e == d else STONE, SHADOW, 13, 50 + e * 2 + d)
        log(s, (-7.2, 7.4, z + d * 1.4), (7.2, 7.0, z + d * 1.4), 0.75, DARK, 7, d)
        for e in (-1, 1):
            rope(s, (e * 6.0, 7.2, z + d * 1.4), (1, 0, 0), 0.85, 3, 0.55)
        rope(s, (0, axle + 0.9, z), (0, 1, 0), 1.9, 5, 0.65)
        block(s, (0, axle, z + d * 0.2), (4.2, 2.6, 1.9), IRON, None, 0.5)
    return s


def nest():
    """The top: a round deck on the tip of the fang, ringed with spikes like a crown. Top at Y 0."""
    s, rng = Shape(), np.random.default_rng(9)
    for k in range(9):
        x = -9.0 + k * 2.25
        half = math.sqrt(max(4, 10.8 ** 2 - x * x))
        board(s, (x, -0.45, -half), (x, -0.4, half), 2.1, 0.9, mix((WOOD, WOOD2)[k % 2], DARK, rng.uniform(0, 0.25)), rng=rng)
    for a in range(0, 360, 45):
        log(s, rim(a, 2.5, -9), rim(a, 9.6, -1.4), 0.75, DARK, 7, a)
        log(s, rim(a + 22, 9.4, -3), rim(a + 22, 13.2, 7.6 if a % 90 else 10.4), 0.85, (WOOD, BARK)[a // 45 % 2], 7, a, 2.8)
    for y, r in ((-1.5, 9.2), (-1.0, 10.4)):
        hoop(s, (0, y, 0), (0, 1, 0), r, 0.8, 0.9, IRON if r > 10 else DARK, 16)
    for a in (22, 112, 202, 292):
        skull(s, rim(a, 11.0, 0.8), 1.15, rot(a, -10))
    return s


def anchor():
    """Rock-hung stake a great chain is made fast to. The chain leaves along +Z."""
    s = Shape()
    log(s, (0, -5, -2), (0, 8.5, -4.2), 2.0, BARK, 10, 3)
    log(s, (-3.4, -4, -6.5), (0.4, 6.4, -3.4), 1.0, DARK, 7).cylinder((0, 5.0, -3.4), 2.4, 1.2, IRON, 10, pitch=-10)
    hoop(s, (0, 4.2, -1.0), (1, 0, 0), 1.2, 0.6, 0.7, IRON2, 10)
    for k, (x, z, w) in enumerate(((3, -1.5, 4.6), (-3.2, 0.4, 4.0), (0.6, 2.2, 3.4), (2, -6, 4))):
        boulder(s, (x, 0, z), (w, w * 0.8, w), STONE, MOSS if k == 1 else STONE3, SHADOW, 14, 90 + k)
    return s


def route():
    """The way up: kind, compass angle and height of every step, each within a jump of the last."""
    kinds = ("DECK", "DECK", "SHROOM", "DECK_NARROW", "CRUMBLE", "DECK", "CRANE", "DECK_NARROW", "CRUMBLE", "SHROOM", "DECK", "DECK_NARROW", "CRUMBLE", "DECK")
    a, y, out = 20.0, 5.0, []
    for k, kind in enumerate(kinds):
        out.append((kind, a, y))
        y += 8.6 if kind == "SHROOM" else 4.7
        a += math.degrees((17.2 if kind != "CRANE" else 12.5) / (spine(y)[1] + (6 if y < 60 else 7.5)))
    return out


def climb(kit, put, level):
    kit.mesh("VVA_FANG_LOW", fang(-7, 36, 1), seat="free")
    kit.mesh("VVA_FANG_HIGH", fang(35.4, TALL - 3, 2), seat="free")
    kit.mesh("VVA_FANG_FOOT", fang_foot(), seat="free")
    kit.mesh("VVA_DECK", deck(), seat="free")
    kit.mesh("VVA_DECK_NARROW", deck(5, 7.4, 9.5, False), seat="free")
    kit.mesh("VVA_CRUMBLE", deck(8, 6.4, 8.4, False), anim="Static", seat="free")
    kit.show("VVA_CRUMBLE", "FALLS", (0, 0, 4), (6, 5, 8), kind="hazard")
    kit.mesh("VVA_SHROOM_PAD", shroom(), seat="free")
    kit.show("VVA_SHROOM_PAD", "BOUNCE", (0, 0.2, 3.7), (9, 4, 9), kind="launch")
    kit.mesh("VVA_CRANE", crane(), seat="free")
    kit.mesh("VVA_SWING_DECK", swing_deck(), anim="Sway")
    kit.fit("VVA_CRANE", "VVA_SWING_DECK", (0, 12.2, 13))
    kit.mesh("VVA_RAM_LOG", ram(), anim="Sway")
    kit.show("VVA_RAM_LOG", "HIT", (0, -13.5, 0), (4.5, 5, 15), kind="hazard")
    kit.mesh("VVA_RAM_BOOM", crane(), seat="free")
    kit.fit("VVA_RAM_BOOM", "VVA_RAM_LOG", (0, 12, 11))
    kit.mesh("VVA_TREADWHEEL", treadwheel(), anim="Roll")
    kit.mesh("VVA_WHEEL_STAND", wheel_stand())
    kit.fit("VVA_WHEEL_STAND", "VVA_TREADWHEEL", (0, 19, 0))
    kit.mesh("VVA_NEST", nest(), seat="free")
    kit.mesh("VVA_FANG_TIP", fang_tip())
    kit.mesh("VVA_GREAT_FLAG", flag(9.5, 26, RED, RED2, 3, 8, 0.3), solid=False, anim="Sway")
    kit.show("VVA_GREAT_FLAG", "EMBLEM", (0, -14, 0.8), (6, 6, 0.4), kind="emblem")
    kit.mesh("VVA_CHEST_STONE", block(block(Shape(), (0, 0.9, 0), (6.4, 1.9, 5.2), STONE2, None, 0.5, 0.9), (0, 2.4, 0), (5, 1.3, 4.2), STONE3, None, 0.35, 0.95))
    kit.show("VVA_CHEST_STONE", "PRIZE", (0, 3.05, 0), (3, 4, 3), "VVA_STAND_IN_PRIZE", kind="prize")
    kit.fit("VVA_NEST", "VVA_CHEST_STONE", (3.6, -0.1, 1.5), 90)
    kit.fit("VVA_NEST", "VVA_FANG_TIP", (-3.4, 0, 0), scale=1.35)
    kit.fit("VVA_NEST", "VVA_GREAT_FLAG", (13.4, 35.4, 0), 90)
    kit.mesh("VVA_FANG_ANCHOR", anchor())

    for part in ("LOW", "HIGH", "FOOT"):
        put("VVA_FANG_" + part, 0, 0)
    for kind, a, y in route():
        c, r = spine(y)
        p = c + rim(a, r * 0.93)
        name = {"SHROOM": "SHROOM_PAD", "CRANE": "CRANE"}.get(kind, kind)
        put("VVA_" + name, p[0], p[2], a, y=y - (0 if kind != "CRANE" else 0.3))
    for a, y in ((82, 28.5), (308, 52)):  # rams that sweep the ledges below them
        c, r = spine(y + 6)
        p = c + rim(a, r * 0.9)
        put("VVA_RAM_BOOM", p[0], p[2], a, y=y)
    top = spine(TALL - 3)[0]
    put("VVA_NEST", top[0], top[2], 0, y=TALL - 1.2)
    put("VVA_WHEEL_STAND", *(rim(330, 38.5)[[0, 2]]), 240)
    for a, y in ((150, 66), (252, 60), (52, 58)):  # the chains that hold it down
        c, r = spine(y)
        g, h = rim(a, 47), c + rim(a, r * 0.85)
        foot = np.array((g[0], put("VVA_FANG_ANCHOR", g[0], g[2], a + 180, y=None)[1] - level + 4.2, g[2])) - rim(a, 1.6)
        name = f"VVA_FANG_CHAIN_{a}"
        kit.mesh(name, chain(Shape(), h, foot, 4.2, sag=5.0), solid=False, anim="Sway", pivot=tuple(h), seat="free")
        put(name, 0, 0)
    gate = rim(20, 40)
    for d in (-1, 1):
        p = gate + rim(110, 9.5 * d)
        put("VVA_RING_TUSK", p[0], p[2], 20 + (180 if d > 0 else 0))
    for x, z, a in ((-8, 48, 0), (36, 46, 30)):
        put("VVA_WAR_POLE", x, z, a, y=None)
    put("VVA_BARRICADE", -14, 41, 190, y=None)
    put("VVA_RACK", 33, 34, 225, y=None)


# ---------------------------------------------------------------- the run
FUR, FUR2, FUR3 = 0x7B6B5A, 0x907F6A, 0x4B4037


def run_deck(long=18.0, wide=16.0, seed=1):
    """Raised track on log legs. Origin at the middle of its top; it runs along Z."""
    s, rng, z = Shape(), np.random.default_rng(seed), -long / 2
    while z < long / 2 - 0.5:
        w = min(rng.uniform(1.6, 2.4), long / 2 - z)
        board(s, (-wide / 2 - rng.uniform(0, 0.9), -0.45, z + w / 2), (wide / 2 + rng.uniform(0, 0.9), -0.45 + rng.uniform(-0.06, 0.06), z + w / 2), w - 0.12, 0.9, mix((WOOD, WOOD2, 0x86603F)[int(rng.integers(3))], DARK, rng.uniform(0, 0.25)), (0, 0, 1), rng)
        z += w
    for d in (-1, 1):
        log(s, (d * wide * 0.36, -1.7, -long / 2 - 0.8), (d * wide * 0.36, -1.7, long / 2 + 0.8), 0.95, BARK, 8, d)
        log(s, (d * wide * 0.51, 0.5, -long / 2 + 0.4), (d * wide * 0.51, 0.5, long / 2 - 0.4), 0.55, WOOD2, 7, d + 4)  # kick rail
        for e in (-1, 1):
            z = e * long * 0.36
            log(s, (d * wide * 0.52, -22, z + e), (d * wide * 0.36, -1.2, z), 1.05, (WOOD, BARK)[e > 0], 8, d + e)
            rope(s, (d * wide * 0.37, -2.0, z), (0, 0, 1), 1.05, 4, 0.55)
        log(s, (d * wide * 0.44, -11, -long * 0.38), (d * wide * 0.38, -3, long * 0.38), 0.55, DARK, 6, d)
        spike(s, (d * wide * 0.4, -1.4, long / 2), (d * wide * 0.46, 1.4, long / 2 + 3), 0.7, IRON2, RED, 5, (0, -1, 0.5))
    for e in (-1, 1):
        log(s, (-wide * 0.5, -10.5, e * long * 0.37), (wide * 0.45, -3.0, e * long * 0.37), 0.6, DARK, 6, e)
    return s


def run_ramp():
    """Way up: cleated planks from the ground (+Z end) to 6 studs (-Z end). Origin at ground level under the top end."""
    s, rng = Shape(), np.random.default_rng(6)
    for k in range(7):
        board(s, (k * 2.25 - 6.75, 5.55, -0.4), (k * 2.25 - 6.75 + rng.uniform(-0.2, 0.2), -2.2, 19.5 + rng.uniform(0, 1)), 2.1, 0.9, mix((WOOD, WOOD2)[k % 2], DARK, rng.uniform(0, 0.25)), rng=rng)
    for k in range(5):
        log(s, (-7.6, 5.4 - k * 1.33, 1.6 + k * 3.5), (7.6, 5.4 - k * 1.33, 1.6 + k * 3.5), 0.4, DARK, 6, k)
    for d in (-1, 1):
        log(s, (d * 7.9, 5.7, -0.6), (d * 8.3, -2.6, 20), 0.85, BARK, 8, d)
        log(s, (d * 8.4, -6, 1.2), (d * 7.8, 10.5, 0.6), 0.95, WOOD, 8, d + 2, 2.6)
        rope(s, (d * 7.9, 5.4, 0.8), (0, 1, 0), 1.0, 4, 0.55)
        boulder(s, (d * 8.6, -0.2, 17.6), (4, 3.2, 4), STONE2, MOSS if d > 0 else STONE, SHADOW, 13, 60 + d)
    return s


def gantry():
    """Frame over the track that a ram or an axe hangs from. Origin at track level; the pin is at (0, 15, 0)."""
    s = Shape()
    for d in (-1, 1):
        for e in (-1, 1):
            log(s, (d * 15, -22, e * 5.4), (d * 9.4, 17.5, e * 0.9), 1.2, BARK if e > 0 else WOOD, 8, d + 2 * e)
        log(s, (d * 12.6, -4, -3.4), (d * 12.6, -4, 3.4), 0.7, DARK, 7, d)
        rope(s, (d * 9.8, 15.4, 0), (0.12 * d, 1, 0), 2.0, 5, 0.65)
        spike(s, (d * 10.5, 16.8, 0), (d * 15.6, 22.5, 0), 1.3, IRON2, BONE2, 7, (1.0 * d, -1.4, 0))
        log(s, (d * 9.7, 9.5, 0), (d * 3.4, 15.6, 0), 0.65, DARK, 7, d)
    log(s, (-12.4, 16.4, 0), (12.4, 16.6, 0), 1.6, WOOD, 10, 7)
    block(s, (0, 16.2, 0), (4.6, 4.0, 4.0), IRON, None, 0.7)
    for d in (-1, 1):
        s.hull([(x, y, d * z) for x in (-1.3, 1.3) for y, z in ((15.6, 1.9), (14.4, 1.9), (14.4, 1.2), (15.6, 1.2))], IRON2)
    return skull(s, (0, 19.6, 0.8), 1.5, rot(0, -8))


def axe():
    """Great bearded axe on a pole. Hangs from its origin; the blade swings along X."""
    s = Shape()
    s.cylinder((0, 0, -1.1), 0.9, 2.2, IRON, 9, pitch=90)
    log(s, (0, -0.4, 0), (0, -12.4, 0), 0.62, WOOD, 8, 3)
    for y in (-2.2, -7.0):
        rope(s, (0, y, 0), (0, 1, 0), 0.62, 4, 0.45)
    block(s, (0, -10.8, 0), (2.6, 3.8, 2.0), IRON, None, 0.4)
    for d in (-1, 1):
        arc = [(1.0, -9.6), (3.2, -8.4), (6.0, -6.4), (7.3, -9.2), (7.1, -12.4), (5.2, -15.2), (3.0, -13.0), (1.0, -12.0)]
        s.hull([(d * x, y, z) for x, y in arc[:2] + arc[-2:] for z in (-0.65, 0.65)], IRON2)
        s.hull([(d * x, y, z) for (x, y), w in zip(arc[1:7], (0.6, 0.06, 0.06, 0.06, 0.06, 0.6)) for z in (-w, w)], 0x8C9296)
        s.hull([(d * x, y, z) for x, y in ((2.2, -9.6), (3.9, -9.0), (4.3, -11.6), (2.4, -11.6)) for z in (-0.72, 0.72)], RED2)
    return spike(s, (0, -12.4, 0), (0, -15.4, 0), 0.8, IRON, IRON2, 6)


def roller():
    """Log that rolls under the feet, set with iron studs. Turns about Z."""
    s = log(Shape(), (0, 0, -8.6), (0, 0, 8.6), 2.6, BARK, 12, 9)
    s.cylinder((0, 0, -11), 0.9, 22, IRON, 8, pitch=90)
    for z in (-7.6, 0, 7.6):
        hoop(s, (0, 0, z), (0, 0, 1), 2.55, 0.4, 1.1, IRON, 12)
    for k in range(20):
        a, z = k * 137.5, -6.4 + (k % 10) * 1.42
        if abs(z) > 1:
            d = np.array((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
            spike(s, d * 2.3 + (0, 0, z), d * 3.7 + (0, 0, z), 0.42, IRON2, RED, 4)
    return s


def roller_posts():
    """Forked posts for the roller. Origin at its axle; the axle runs along X."""
    s = Shape()
    for d in (-1, 1):
        for e in (-1, 1):
            log(s, (d * 10.2, -20, e * 3.6), (d * 10.2, 2.6, -e * 1.5), 0.95, WOOD if e > 0 else BARK, 8, d + e)
        rope(s, (d * 10.2, -0.9, 0), (0, 0, 1), 1.3, 5, 0.55)
    return s


def round_deck():
    """Round deck for the sweeper, on one fat trunk with braces. Top at Y 0."""
    s, rng, n = Shape(), np.random.default_rng(3), 16
    for k in range(n):
        s.hull([rim(360 * (k + e) / n, r, y) for e, r in ((0.02, 1.5), (0.98, 1.5), (0.01, 9.4), (0.99, 9.4 + rng.uniform(-0.2, 0.5))) for y in (-0.95, -0.0)], mix((WOOD, WOOD2)[k % 2], DARK, rng.uniform(0, 0.25)))
    hoop(s, (0, -0.6, 0), (0, 1, 0), 9.1, 0.8, 0.9, IRON, 16)
    bark(s, [(0, -22, 0), (0, -9, 0), (0, -4, 0), (0, -0.9, 0)], [4.2, 3.4, 3.2, 4.0], 4, 12, moss=0.2)
    for a in range(0, 360, 60):
        log(s, rim(a, 2.4, -9.5), rim(a, 8.0, -1.2), 0.7, DARK, 7, a)
        spike(s, rim(a + 30, 9.4, -0.8), rim(a + 30, 12.4, 1.4), 0.6, IRON2, RED, 5, (0, -0.8, 0))
    return s


def sweeper():
    """Turning post with one low arm to jump and one high arm to duck. Turns about Y."""
    s = Shape()
    log(s, (0, -0.3, 0), (0, 8.6, 0), 1.35, WOOD, 10, 2, 2.4)
    for y in (0.5, 4.2):
        hoop(s, (0, y, 0), (0, 1, 0), 1.3, 0.5, 1.0, IRON, 10)
    for d, y in ((1, 1.7), (-1, 5.6)):
        log(s, (-d * 1.6, y, 0), (d * 8.8, y, 0), 0.75, BARK, 9, d)
        hoop(s, (d * 8.0, y, 0), (1, 0, 0), 0.75, 0.35, 1.0, IRON, 9)
        for k in range(5):
            for e in (-1, 1):
                spike(s, (d * (2.6 + k * 1.35), y, 0), (d * (2.6 + k * 1.35), y + 0.5 * (k % 2), e * 2.3), 0.34, IRON2, RED, 4)
    return s


def stump_step(seed=1):
    """Lone pile to land on. Top at Y 0."""
    s = bark(Shape(), [(0, -24, 0), (0.4, -10, 0.2), (0.1, -3, 0), (0, -0.4, 0)], [3.4, 2.7, 2.5, 3.0], seed, 12, moss=0.1, twist=0.1)
    s.cylinder((0, -0.9, 0), 2.9, 0.9, CUT, 11, 2.75).cylinder((0, -0.8, 0), 1.8, 0.86, mix(CUT, BARK, 0.35), 9)
    hoop(s, (0, -1.6, 0), (0, 1, 0), 2.7, 0.5, 0.9, IRON, 12)
    return s.hull([(0.2, y, 0.1) for y in (-0.5, 0.05)] + [(x, y, z) for x, z in ((2.7, 0.5), (2.6, 1.1)) for y in (-0.5, 0.06)], HOLLOW)


def stake_pit(seed=1):
    """Sharpened stakes under a gap, 16 by 9 studs."""
    s, rng = Shape(), np.random.default_rng(seed)
    s.hull([(x * 9, y, z * 5) for x in (-1, 1) for z in (-1, 1) for y in (-3,)] + [(x * 7.6, 0.5, z * 3.8) for x in (-1, 1) for z in (-1, 1)], mix(EARTH2, DARK, 0.45))
    for k in range(17):
        x, z = -7.2 + (k % 6) * 2.9 + rng.uniform(-0.6, 0.6), -3 + k // 6 * 3 + rng.uniform(-0.6, 0.6)
        log(s, (x, -1.5, z), (x + rng.uniform(-1.4, 1.4), rng.uniform(3.4, 5.6), z + rng.uniform(-1.2, 1.2)), rng.uniform(0.5, 0.7), (WOOD, WOOD2, BARK)[k % 3], 6, k, 2.0)
    return s


def wolf_head():
    """Upper half of the wolf: carved and planked, with bone teeth. Hinge at the origin; the track runs under it along Z."""
    s, half = Shape(), Shape()
    o = np.array((0, 14, -14))

    def h(points, color):
        half.hull([np.array(p) - o for p in points], color)
    h([(0, 31, -2), (0, 27.5, 22), (4.5, 26.5, 23), (6.5, 28.4, 6), (7.5, 30, -2), (5, 24, 23), (8, 24, 6), (0, 24, 23)], FUR2)
    h([(0, 32.4, -3), (0, 29.0, 21), (1.6, 28.2, 21), (2.4, 31.2, -3), (0, 27, 20)], FUR3)  # dark blaze
    h([(0, 29.4, 21.6), (3.6, 28.2, 21.6), (4.4, 25.5, 24.5), (0, 27.8, 26.8), (2.6, 23.2, 25), (0, 23, 25.4), (0, 24, 21), (4, 25, 21)], 0x2B2623)
    h([(4.8, 25, 23.5), (5.5, 18.5, 22), (8.4, 26, 8), (10.5, 17, 6), (12, 24, -4), (13, 15.5, -8), (8.4, 18, 20), (9, 24.5, 6), (6, 19, 19)], FUR)
    h([(5.6, 19.6, 22.6), (5.9, 18.2, 22.4), (11.2, 18.2, 6), (11, 16.4, 5.6), (13.6, 16.6, -8), (13.4, 14.8, -8), (8.8, 19.0, 20.4), (8.9, 17.6, 20.2)], 0x2B2623)  # black lip
    h([(9, 26, 4), (14.5, 24, -6), (16, 16, -12), (13, 11, -10), (11, 17, 2), (12, 28, -8)], FUR2)
    h([(2, 33, 3), (11, 37, -4), (13, 34.5, -7), (9.6, 31.4, 5), (2.5, 30.2, 9), (4, 36, -6)], FUR)
    h([(3, 31, 6.5), (11, 33.5, 2.6), (12, 28, 1.6), (6, 26.6, 7.4), (8, 30, -3)], 0x2B2623)  # eye hollow
    h([(0, 38, -8), (7, 38.4, -9), (10, 35, -12), (0, 34.5, 2), (4, 34, 1), (0, 36, -20), (10, 32, -20)], FUR2)
    h([(6, 36.5, -9), (13.8, 34, -11), (9, 35, -15), (13.4, 55, -12.5)], FUR)
    h([(7.6, 37.4, -9.3), (12.6, 35.6, -10.2), (13.2, 50, -11.4), (10, 40, -13)], RED2)
    h([(5.8, 25.6, 16), (9.4, 24.8, 4.5), (9.8, 23.4, 4.5), (6.4, 24, 16.6)], RED)  # war paint down the muzzle
    for k in range(5):  # the muzzle is boarded too
        z = 18.5 - k * 3.7
        h([(6.6 + k * 0.75, 24.8, z + 2.2), (7.8 + k * 0.8, 24.6, z - 1.8), (6.9 + k * 0.95, 20.4, z + 1.6), (8.6 + k * 0.95, 20.0, z - 2.2), (8.2 + k * 0.95, 18.8, z - 3.0), (5, 22, z)], mix((FUR2, FUR)[k % 2], FUR3, 0.16 * (k % 3)))
    for k in range(3):
        h([(8.8 + k * 1.8, 25.6 - k * 0.6, 3.5 - k * 2.6), (10.2 + k * 1.8, 25.2 - k * 0.6, 1.9 - k * 2.6), (11.4 + k * 1.6, 19.4, 1.4 - k * 3), (9, 22, -2)], RED if k < 2 else RED2)
    h([(0, 24.6, 21), (6, 24.4, 20), (9, 23.6, -4), (0, 25.6, -6), (0, 27, 5), (5, 27, 5)], RED2)  # roof of the mouth
    for row, (z, n, long) in enumerate(((-10, 6, 11), (-15, 7, 14), (-20, 7, 16))):  # ruff of split shakes, in layers
        for k in range(n):
            t = k / (n - 1)
            a = math.radians(-32 + t * 128)
            root = np.array((13.5 * math.cos(a), 21 + 14 * math.sin(a), z + 4))
            out = np.array((math.cos(a), math.sin(a), 0))
            side = np.array((-math.sin(a), math.cos(a), 0)) * 3.0
            tip = root + out * long * 0.62 + (0, 0, -long * 0.75)
            h([root - side, root + side, root + out * 2.4, root + (tip - root) * 0.5 - side * 0.8 + out, root + (tip - root) * 0.5 + side * 0.8 + out, tip], mix((FUR, FUR2, FUR3)[(row + k) % 3], FUR3, 0.12 * row))
    for a, b, r in (((6.9, 19.4, 20.4), (7.2, 8.6, 21.8), 1.75), ((8.6, 18.4, 15.6), (8.7, 13.0, 16.4), 1.05), ((9.6, 18, 11.4), (9.7, 13.6, 12), 1.0), ((10.5, 17.6, 7.2), (10.6, 12.2, 7.6), 1.15), ((11.5, 17, 2.8), (11.6, 12.8, 3), 1.05), ((12.4, 16.6, -1.6), (12.4, 12.6, -1.6), 1.0), ((3.2, 23.8, 23), (3.3, 19.8, 23.6), 0.8), ((1.1, 23.8, 23.6), (1.1, 20.4, 24.2), 0.7)):
        spike(half, np.array(a) - o, np.array(b) - o, r, BONE2, BONE, 7, (0.3, 0, 0.5))
    for p, q in (((8.2, 26.6, 9), (12.4, 25.2, -3)), ((4.4, 28.6, 16), (7.2, 30.4, 0))):  # iron straps and their rivets
        p, q = np.array(p) - o, np.array(q) - o
        board(half, p, q, 1.1, 0.7, IRON, (0, 1, 0.1))
        for t in (0.12, 0.5, 0.88):
            half.cylinder(p + (q - p) * t + (0.1, 0.1, 0), 0.36, 0.55, IRON2, 6, 0.2, roll=-70)
    return both(s, half)


def wolf_eyes():
    half = Shape().hull([np.array(p) - (0, 14, -14) for p in ((3.8, 29.6, 8.2), (10.2, 32.6, 4.2), (11.2, 30.0, 3.4), (6.0, 27.6, 8.4), (7, 30, 3))], FLAME)
    return both(Shape(), half)


def wolf_jaw():
    """Lower jaw, the floor through it and the timbers that carry the head. Origin at track level; the hinge is at (0, 14, -14)."""
    s, half, rng = Shape(), Shape(), np.random.default_rng(3)
    for k in range(21):
        z = 21 - k * 2.1
        board(s, (-7.6 - (k > 6) * 2.4, -0.5, z), (7.6 + (k > 6) * 2.4, -0.5, z), 2.0, 1.0, mix((WOOD, WOOD2)[k % 2], DARK, rng.uniform(0, 0.25)), (0, 0, 1), rng)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.4, 0.05, 20), (4.2, 0.05, 2), (4.4, 0.05, -12), (3.0, 0.4, 19), (3.8, 0.45, 2), (4.0, 0.4, -12))], RED2)  # tongue
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((6, -1, 22.6), (4.5, -5, 19), (8, -1, 12), (6.4, -6.4, 8), (9, -6, -10), (10, -1, -10))], FUR)
    half.hull([(5.6, -1.6, 23), (8.4, 3.2, 21), (11.2, 3.0, 2), (14, 9, -12), (13.4, -4, -12), (9.4, -4.6, 5), (7.4, 1.0, 22), (8.0, 1.6, 4), (10.4, 1.6, -11)], FUR2)
    half.hull([(7.2, 3.3, 21.4), (8.8, 3.4, 20.6), (11.6, 3.4, 2), (10.0, 3.8, 2), (14.2, 9.6, -12), (12.6, 9.9, -12), (8, 2, 20), (11, 2, 2)], 0x2B2623)
    for a, b, r in (((8.3, 2.6, 18.8), (9.6, 12.2, 20.6), 1.6), ((9.2, 2.6, 14.4), (9.8, 7.4, 14.8), 0.95), ((9.9, 2.6, 10), (10.3, 7.0, 10.2), 0.95), ((10.6, 2.8, 5.4), (11, 8.2, 5.4), 1.1), ((11.4, 3.6, 0.6), (11.8, 8.2, 0.4), 1.0), ((5.4, -0.8, 22.2), (5.5, 3.0, 23.6), 0.75)):
        spike(half, a, b, r, BONE2, BONE, 7, (0.4, 0, 0.4))
    for k in range(6):  # jaw fur: split boards laid over one another, and two iron straps
        z = 17 - k * 5.4
        x = 8.6 + k * 0.85
        half.hull([(x - 0.6, 2.4 + k * 0.5, z + 3), (x + 0.9, 2.2 + k * 0.6, z - 2), (x + 0.3, -3.2 - k * 0.3, z + 2.4), (x + 1.3, -4.6 - k * 0.25, z - 2.6), (x + 0.6, -7.4 - k * 0.2, z - 4.4), (x - 1.4, -1, z), (x - 1, 0.6, z - 4)], mix((FUR, FUR2, FUR3)[k % 3], FUR3, 0.25))
    for z in (9, -3):
        x = 10.4 - z * 0.13
        board(half, (x, 4.2, z), (x - 0.4, -6.2, z + 0.6), 1.5, 0.9, IRON, (0, 0, 1))
        for y in (2.6, -1, -4.6):
            half.cylinder((x + 0.2, y, z + 0.2), 0.42, 0.7, IRON2, 6, 0.24, roll=-90)
    for z, top, r in ((-13.5, 27, 2.0), (-22, 25, 1.6)):
        log(half, (18.5, -26, z - 2), (12.5, top, z), r, BARK, 10, int(z))
        log(half, (12.6, -26, z + 6), (14.6, 4, z), r * 0.7, WOOD, 8, int(z))
        rope(half, (14.6, 9, z), (-0.1, 1, 0), r * 1.1, 4, 0.7)
    log(half, (17, -7, -24), (17, -7, -10), 0.9, DARK, 7)
    half.cylinder((11.6, 14, -14), 2.6, 3.4, IRON, 12, roll=-90).cylinder((14.8, 14, -14), 1.5, 1.0, IRON2, 8, 0.8, roll=-90)
    for k, (x, z, w) in enumerate(((19, -12, 7), (17, -24, 6), (13, -4, 5))):
        boulder(half, (x, -19.4, z), (w, w * 0.9, w), STONE2, MOSS, SHADOW, 14, 70 + k)
    log(s, (-14, 24.6, -22), (14, 24.6, -22), 1.2, DARK, 8)
    return both(s, half)


def crib():
    """Log crib that lifts the spring drum. Top at Y 0."""
    s = Shape()
    for k in range(7):
        for d in (-1, 1):
            log(s, *(((-6.4, -1 - k * 1.7, d * 4.6), (6.4, -1 - k * 1.7, d * 4.6)) if k % 2 else ((d * 4.6, -1 - k * 1.7, -6.4), (d * 4.6, -1 - k * 1.7, 6.4))), 1.0, (WOOD, BARK, WOOD2)[k % 3], 8, k)
    for k in range(6):
        board(s, (-6.2, -0.1, k * 2.1 - 5.25), (6.2, -0.1, k * 2.1 - 5.25), 1.95, 0.8, mix(WOOD2, DARK, 0.06 * (k % 3)), (0, 0, 1))
    return s


def slide():
    """Greased boards from the back of the wolf down to the ground. Origin at the top edge; it runs down towards -Z."""
    s = Shape()
    for k in range(4):
        board(s, (k * 2.3 - 3.45, -0.5, 0.6), (k * 2.3 - 3.45, -21.5, -30), 2.2, 0.9, mix(WOOD2, DARK, 0.1 * k))
    for d in (-1, 1):
        log(s, (d * 5.1, 0.4, 0.8), (d * 5.1, -21, -30.4), 0.75, BARK, 8, d)
        for t in (0.3, 0.65):
            log(s, (d * 7.2, -26, -30 * t), (d * 5.0, -21 * t - 0.4, -30 * t), 0.7, WOOD, 7, d)
    return s


def run(kit, put):
    kit.mesh("VVA_RUN_DECK", run_deck(), seat="free")
    kit.mesh("VVA_RUN_RAMP", run_ramp(), seat="free")
    kit.show("VVA_RUN_RAMP", "START", (0, 0, 24), (16, 8, 4), kind="trigger")
    kit.mesh("VVA_GANTRY_RAM", gantry(), seat="free")
    kit.fit("VVA_GANTRY_RAM", "VVA_RAM_LOG", (0, 15, 0), 90)
    kit.mesh("VVA_GANTRY_AXE", gantry(), seat="free")
    kit.mesh("VVA_AXE", axe(), anim="Sway")
    kit.show("VVA_AXE", "HIT", (0, -15.4, 0), (15, 9, 2), kind="hazard")
    kit.fit("VVA_GANTRY_AXE", "VVA_AXE", (0, 15, 0))
    kit.mesh("VVA_ROLLER_POSTS", roller_posts(), seat="free")
    kit.mesh("VVA_ROLLER", roller(), anim="Roll")
    kit.show("VVA_ROLLER", "SPIKES", (0, 0, 0), (8, 8, 17), kind="hazard")
    kit.fit("VVA_ROLLER_POSTS", "VVA_ROLLER", yaw=90)
    kit.mesh("VVA_ROUND_DECK", round_deck(), seat="free")
    kit.mesh("VVA_SWEEPER", sweeper(), anim="Spin")
    kit.show("VVA_SWEEPER", "ARMS", (0, 0.4, 0), (18, 6.5, 5), kind="hazard")
    kit.fit("VVA_ROUND_DECK", "VVA_SWEEPER")
    kit.mesh("VVA_STUMP_STEP", stump_step(), seat="free")
    kit.show("VVA_STUMP_STEP", "FALLS", (0, 0, 0), (6, 5, 6), kind="hazard")
    kit.mesh("VVA_STAKE_PIT", stake_pit())
    kit.show("VVA_STAKE_PIT", "STAKES", (0, 0, 0), (16, 5, 9), kind="hazard")
    kit.mesh("VVA_SPRING_DRUM", drum(), seat="free")
    kit.mesh("VVA_SPRING_SKIN", Shape().cylinder((0, 7.75, 0), 3.95, 0.45, RED, 14, 3.7).cylinder((0, 7.8, 0), 2.2, 0.5, 0xC9AE82, 10, 2.0))
    kit.fit("VVA_SPRING_DRUM", "VVA_SPRING_SKIN")
    kit.show("VVA_SPRING_DRUM", "BOUNCE", (0, 8.3, 0), (7, 4, 7), kind="launch")
    kit.mesh("VVA_SPRING_CRIB", crib(), seat="free")
    kit.mesh("VVA_WOLF_JAW", wolf_jaw(), seat="free")
    kit.mesh("VVA_WOLF_HEAD", wolf_head(), anim="Sway")
    kit.mesh("VVA_WOLF_EYES_GLOW", wolf_eyes(), solid=False, anim="Pulse", effect="Glow")
    for part in ("HEAD", "EYES_GLOW"):
        kit.fit("VVA_WOLF_JAW", "VVA_WOLF_" + part, (0, 14, -14))
    kit.show("VVA_WOLF_JAW", "FINISH", (0, 0, 14), (15, 10, 3), kind="trigger")
    kit.fit("VVA_WOLF_JAW", "VVA_CHEST_STONE", (0, 0, -15))
    kit.mesh("VVA_SLIDE", slide(), seat="free")

    put("VVA_RUN_RAMP", 0, 58)
    put("VVA_RUN_DECK", 0, 48.6, y=6)
    put("VVA_STAKE_PIT", 0, 35, y=0)
    put("VVA_RUN_DECK", 0, 21.4, 180, y=6)
    put("VVA_GANTRY_RAM", 0, 21.4, y=6)
    put("VVA_ROLLER_POSTS", 0, 6.4, y=3.4)
    put("VVA_ROUND_DECK", 0, -8.6, y=8)
    put("VVA_STUMP_STEP", -4, -23.4, y=9)
    put("VVA_STUMP_STEP", 4, -30, 140, y=10.4)
    put("VVA_STAKE_PIT", 0, -26, 180, y=-0.6)
    put("VVA_RUN_DECK", 0, -43.4, y=11)
    for z, a in ((-39, 0), (-48.6, 180)):
        put("VVA_GANTRY_AXE", 0, z, a, y=11)
    put("VVA_SPRING_CRIB", 0, -58.6, y=2)
    put("VVA_SPRING_DRUM", 0, -58.6, y=2.2)
    put("VVA_WOLF_JAW", 0, -85, y=15)
    put("VVA_SLIDE", 0, -108, y=15)
    for d in (-1, 1):
        put("VVA_RING_TUSK", 11 * d, 80, 180 if d > 0 else 0, y=None)
        put("VVA_WAR_POLE", 21 * d, 62, -12 * d, y=None)
    put("VVA_DRUM", 20, 78, 0, y=None)
    put("VVA_BARRICADE", -21, 40, 80, y=None)
    put("VVA_BARRICADE", 22, 8, 96, y=None)


# ---------------------------------------------------------------- set
def main():
    kit = Set("arena_verdant_valley")
    spots = {a["kind"]: {**a, "level": a["level"] + 0.7} for a in arenas("Verdant Valley")}  # the land finishes 0.7 over the level

    def at(kind):
        o = spots[kind]
        return lambda mesh, x, z, yaw=0, y=0.0, scale=1.0: kit.place(mesh, o["x"] + x, o["z"] + z, yaw, None if y is None else o["level"] + y, scale=scale)

    def look(name, kind, eye, to):
        o = np.array((spots[kind]["x"], spots[kind]["level"], spots[kind]["z"]))
        kit.view(name, tuple(o + eye), tuple(o + to))
    common(kit)
    ring(kit, at("ring"))
    look("ring_far", "ring", (90, 40, 260), (0, 35, 0))
    look("ring_gate", "ring", (36, 7, 62), (-6, 30, -40))
    look("ring_in", "ring", (-4, 6.5, 34), (0, 42, -50))
    look("ring_above", "ring", (70, 95, 95), (0, 15, -14))
    climb(kit, at("climb"), spots["climb"]["level"])
    look("climb_far", "climb", (-160, 40, 230), (6, 42, 0))
    look("climb_foot", "climb", (27, 7, 66), (0, 34, 0))
    look("climb_mid", "climb", (-58, 40, 46), (4, 40, 0))
    look("climb_top", "climb", (44, 96, 34), (15, 78, -6))
    run(kit, at("run"))
    look("run_far", "run", (170, 40, 60), (0, 14, -10))
    look("run_start", "run", (5, 9, 92), (0, 14, 0))
    look("run_mid", "run", (3, 17, 34), (0, 14, -20))
    look("run_wolf", "run", (-34, 16, -34), (0, 32, -82))
    look("run_above", "run", (60, 80, 40), (0, 0, -30))
    look("ring_fist", "ring", (22, 7, 14), (44, 14, -14))
    look("run_side", "run", (62, 30, -44), (0, 16, -44))
    kit.finish()


if __name__ == "__main__":
    main()
