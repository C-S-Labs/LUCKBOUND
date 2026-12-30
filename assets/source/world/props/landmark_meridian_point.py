"""Meridian Point, Stormreach: a brass armillary taller than a keep, on a slate terrace ringed by hour stones.

Every ring, wanderer and orrery arm is a mesh of its own with its origin on the centre it turns about. The sky turns about AXIS,
which no motion in ANIMS can do yet: parts that would strike the axle if they turned about the vertical carry no anim, and all of
them carry want(), the axis and seconds a turn they should have. Shells are sized so that nothing ever touches.
Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import boulder, tuft  # noqa: E402
from prop_tools import Set, Shape, ground, turn  # noqa: E402

X, Z, HEART = 2592, -3712, 116  # middle of the ridge top; HEART is the height of the armillary's sun
AXIS = np.array((0.0, math.sin(math.radians(52)), -math.cos(math.radians(52))))  # leans north, as the sky turns
SLATE, SLATE2, SLATE3, PALE = 0x7C8394, 0x6A7180, 0x555C6B, 0xA3A9B6
BRASS, BRASS2, BRASS3, TEAL, TEAL2, SUN, SUN2, SPARK = 0xDCA24A, 0xC98F3C, 0x9A6A2C, 0x3C8C88, 0x2F7472, 0xFFC95A, 0xFAB94C, 0x9FD8F2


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


def hoop(s, centre, radius, normal, wide, thick, color, color2, n=36, ticks=0, tick=None, rim=None, bolts=0):
    """Brass band round normal with a raised rim along each edge, marks on its outer face and bolts on its inner one."""
    c, w = np.array(centre, float), np.array(normal, float)
    w /= np.linalg.norm(w)
    u = np.cross(w, (0, 1, 0) if abs(w[1]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(w, u)

    def at(a, r, d):
        return c + (u * math.cos(a) + v * math.sin(a)) * r + w * d
    a, b, e = thick / 2, wide / 2, wide * 0.13
    cut = ((-a, -b), (a, -b), (a, -b + e), (a * 0.62, -b + e), (a * 0.62, b - e), (a, b - e), (a, b), (-a, b)) if rim else ((-a, -b), (a, -b), (a, b), (-a, b))
    tone = (lambda i, k: rim if k in (1, 5) else color if (i // 2 + (k % 2)) % 2 else color2) if rim else (lambda i, k: color if (i + (k % 2)) % 2 else color2)
    loft(s, [[at(q, radius + r, d) for r, d in cut] for q in np.arange(n) * 2 * math.pi / n], tone, closed=True)
    for k in range(ticks):
        q, big = 2 * math.pi * k / ticks, k % 3 == 0
        h, m = (wide * 0.3 if big else wide * 0.17), (0.9 if big else 0.55) * wide / 7
        s.hull([at(q + f * m / radius, radius + r, d) for f in (-1, 1) for r in (thick * 0.2, thick * 0.5 + (0.45 if big else 0.2)) for d in (-h, h)], tick or BRASS3)
    for k in range(bolts):
        q = 2 * math.pi * (k + 0.5) / bolts
        s.hull([at(q + f * wide * 0.09 / radius, radius + r, d) for f in (-1, 1) for r in (-thick * 0.3, -thick * 0.5 - 0.3) for d in (-wide * 0.09, wide * 0.09)], BRASS3)
    return s


def want(kit, name, axis=(0, 1, 0), seconds=None, swing=None):
    """The motion a part should have, for the game to read: turning axis, seconds a turn, degrees of swing."""
    kit.meshes[name]["want"] = {"axis": [round(float(v), 4) for v in axis], **({"seconds": seconds} if seconds else {}), **({"swing": swing} if swing else {})}


def axle():
    """The one fixed piece of the sky: the axle through it all, arrow to the north, feathers to the south. Origin: the centre."""
    s, east = Shape(), np.array((1.0, 0, 0))
    e = np.cross(AXIS, east)
    s.beam(-AXIS * 82, AXIS * 82, 2.6, BRASS3, 10)

    def collar(d, r, long, color, n=12):
        s.hull([AXIS * (d + q) + (e * math.cos(a) + east * math.sin(a)) * k for q, k in ((-long / 2, r * 0.75), (-long * 0.3, r), (long * 0.3, r), (long / 2, r * 0.75)) for a in np.arange(n) * 2 * math.pi / n], color)
    for d, r, long, c in ((13, 3.6, 3, BRASS2), (-13, 3.6, 3, BRASS2), (38, 3, 4, BRASS), (-38, 3, 4, BRASS), (62.5, 5, 7, BRASS2), (-62.5, 5, 7, BRASS2), (68, 3.4, 2, TEAL), (-67, 3.4, 2, TEAL), (76, 3, 3, BRASS)):
        collar(d, r, long, c)
    ring_ = [e * math.cos(a) + east * math.sin(a) for a in np.arange(8) * math.pi / 4]  # arrow: a faceted head on a barbed collar
    s.hull([AXIS * 96] + [AXIS * 82 + r * 5.6 for r in ring_] + [AXIS * 80 + r * 2 for r in ring_], 0x7FB4CC)
    for r in ring_[::2]:
        s.hull([AXIS * 90 + r * 2.2 + n * d for n in (np.cross(r, AXIS),) for d in (-0.4, 0.4)] + [AXIS * p + r * q + np.cross(r, AXIS) * d for p, q in ((79, 8), (82, 2)) for d in (-0.4, 0.4)], BRASS)
    for a in (0, math.pi / 2):  # four feathers, each cut in barbs
        for side in (-1, 1):
            u = (e * math.cos(a) + east * math.sin(a)) * side
            n = np.cross(u, AXIS) * 0.35
            for k in range(5):
                r0 = 68 + k * 3.7
                s.hull([-AXIS * r + u * w + n * d for r, w in ((r0, 0.8), (r0 + 3.4, 0.8), (r0 + 5.6, 8 - 0.35 * k), (r0 + 2.8, 8.4 - 0.35 * k)) for d in (-1, 1)], (TEAL, TEAL2)[(k + (a > 0)) % 2])
    return s


def sky_rings():
    """name: (shape, axis, seconds a turn, spins about the vertical for now)."""
    out, road = {}, AXIS + np.array((0.42, 0.1, 0.2))
    o = (0, 0, 0)
    out["MERIDIAN"] = hoop(Shape(), o, 63, (1, 0, 0), 7, 3.2, BRASS, BRASS2, 48, 36, rim=0xEBB862, bolts=24), (1, 0, 0), None, False
    out["HORIZON"] = hoop(Shape(), o, 63, (0, 1, 0), 8, 3, BRASS2, BRASS3, 48, 36, BRASS, rim=BRASS, bolts=24), (0, 1, 0), 240, True
    s = hoop(Shape(), o, 55, AXIS, 6, 2.6, TEAL, TEAL2, 44, 24, BRASS, rim=BRASS2)
    out["EQUATOR"] = s, AXIS, 120, True
    s = hoop(Shape(), o, 46.5, road, 8, 2.2, BRASS, BRASS2, 40, 0, rim=0xEBB862)
    w = road / np.linalg.norm(road)  # twelve signs of the year on the sun's road
    u = np.cross(w, (0, 1, 0))
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    for k in range(12):
        a = math.pi * k / 6
        r, side = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        c = r * 47.4
        shape_ = [(math.cos(q) * 2, math.sin(q) * 2) for q in np.arange((3, 4, 6, 10)[k % 4]) * 2 * math.pi / (3, 4, 6, 10)[k % 4]]
        s.hull([c + side * p + w * q + r * d for p, q in shape_ for d in (0, 0.9)], (TEAL, 0x7FB4CC, TEAL2, 0xEBB862)[k % 4])
    out["ECLIPTIC"] = s, AXIS, 90, True
    for d, name in ((1, "NORTH"), (-1, "SOUTH")):  # the two tropics, spoked to the axle they ride on
        s = hoop(Shape(), AXIS * d * 38, 34, AXIS, 3.4, 2, BRASS2, BRASS3, 32, 12, TEAL, rim=BRASS)
        e = np.cross(AXIS, (1, 0, 0))
        for k in range(6):
            q = e * math.cos(k * math.pi / 3) + np.array((1.0, 0, 0)) * math.sin(k * math.pi / 3)
            s.beam(AXIS * d * 38 + q * 2, AXIS * d * 38 + q * 33.2, 0.7, BRASS3, 6)
        out["TROPIC_" + name] = s, AXIS, 120, False
    return out


def wanderer(k):
    """One planet on its arm, origin at the sun. Each arm goes round at its own pace."""
    r, a, size, tones = ((21, 0.6, 3.2, (0x7FB4CC, 0x6CA3BC)), (29, 2.7, 4.3, (TEAL, TEAL2)), (37, 5.0, 2.9, (0xB98A5E, 0xA87A50)))[k]
    s, e = Shape(), np.cross(AXIS, (1, 0, 0))
    u, v = e * math.cos(a) + np.array((1.0, 0, 0)) * math.sin(a), np.array((1.0, 0, 0)) * math.cos(a) - e * math.sin(a)
    c = u * r
    s.beam(u * 9, c, 0.8, BRASS3, 6)
    s.beam(u * 11, u * 14, 1.7, BRASS, 8)
    ball(s, c, size, *tones, 14, 9)
    s.hull([c + u * (d - size) + (v * math.cos(q) + AXIS * math.sin(q)) * 1.3 for d in (-0.9, 0.4) for q in np.arange(8) * math.pi / 4], BRASS2)
    if k == 1:  # girdled
        hoop(s, c, 7, AXIS + v * 0.5, 0.4, 1.8, 0xEBB862, BRASS, 24)
    if k == 0:  # with a moon
        s.beam(c, c + (v * 0.8 + AXIS * 0.6) * 5.4, 0.35, BRASS3, 5)
        ball(s, c + (v * 0.8 + AXIS * 0.6) * 5.6, 1.1, PALE, 0x8F96A4, 8, 5)
    if k == 2:  # banded
        hoop(s, c, 3.05, AXIS, 0.9, 0.5, BRASS2, BRASS, 14)
    return s


def ball(s, c, r, a, b, n=12, m=8):
    rows = [[(c[0] + math.cos(t) * math.sin(p) * r, c[1] + math.cos(p) * r, c[2] + math.sin(t) * math.sin(p) * r) for t in (np.arange(n) + 0.5 * (j % 2)) * 2 * math.pi / n] for j, p in enumerate(np.linspace(0.22, math.pi - 0.22, m))]
    return loft(s, rows, lambda i, k: a if (i + k) % 2 else b)


def slabs(s, inner, outer, y, count, seed, gap=0.12, thick=0.5, skip=()):
    """Ring of paving stones, each a little off level."""
    r, tones = np.random.default_rng(seed), (SLATE, 0x858C9C, SLATE2, 0x747B8B)
    for k in range(count):
        a, b = 2 * math.pi * (k + 0.06 * (seed % 5)) / count, 2 * math.pi * (k + 1 + 0.06 * (seed % 5)) / count
        if any(abs((math.degrees((a + b) / 2) - q + 180) % 360 - 180) < w for q, w in skip):
            continue
        h = y + r.uniform(-0.05, 0.06)
        s.hull([(math.sin(t) * q, p, math.cos(t) * q) for t, q in ((a + gap / inner, inner + gap), (a + gap / outer, outer - gap), (b - gap / outer, outer - gap), (b - gap / inner, inner + gap)) for p in (y - thick, h)], tones[r.integers(4)])


def coursed(s, r0, r1, y0, y1, sides, seed, high=1.6, skip=()):
    """Bonded blocks round a drum whose radius goes from r0 at y0 to r1 at y1."""
    r, rows = np.random.default_rng(seed), max(1, round((y1 - y0) / high))
    for j in range(rows):
        a, b = (y0 + (y1 - y0) * q for q in (j / rows, (j + 1) / rows))
        ra, rb = (r0 + (r1 - r0) * q for q in (j / rows, (j + 1) / rows))
        for k in range(sides):
            t0, t1 = (2 * math.pi * (k + q + 0.5 * (j % 2)) / sides for q in (0, 1))
            if any(abs((math.degrees((t0 + t1) / 2) - q + 180) % 360 - 180) < w for q, w in skip):
                continue
            g, out = 0.08, r.uniform(0.15, 0.55)
            s.hull([(math.sin(t) * q, y, math.cos(t) * q) for t in (t0 + g / ra, t1 - g / ra) for y, q in ((a + g, ra - 0.6), (b - g, rb - 0.6))]
                   + [(math.sin(t) * q, y, math.cos(t) * q) for t in (t0 + 0.2 / ra, t1 - 0.2 / ra) for y, q in ((a + 0.2, ra + out), (b - 0.2, rb + out))], (SLATE2, SLATE, 0x61687A, 0x747B8B)[r.integers(4)])


STAIRS = ((0, 15), (90, 11), (180, 11), (270, 15))


def terrace():
    """Three steps of coursed slate, a stair on each side, a dial of hours let into the top."""
    s = Shape()
    loft(s, [ring(r, y, 32, 0.5) for r, y in ((48.6, -4), (47.4, 2.8), (42.6, 2.8), (41.6, 7.3), (36.6, 7.3), (35.6, 11.6), (12, 11.6))], 0x4A505F)
    gaps = [((180 + a) % 360, w) for a, w in ((0, 13), (90, 10), (180, 10), (270, 13))]
    for r0, r1, y0, y1, n, seed in ((48.7, 47.4, -1.4, 2.4, 44, 1), (42.6, 41.6, 3, 6.9, 40, 2), (36.6, 35.6, 7.5, 11.2, 36, 3)):
        coursed(s, r0, r1, y0, y1, n, seed, 1.9, gaps)
    for r0, r1, y, n, seed in ((42, 48.6, 3, 40, 4), (36, 42.8, 7.5, 36, 5), (31.4, 36.8, 12, 36, 6), (20.6, 28, 12, 24, 8), (14, 20.6, 12, 16, 9)):
        slabs(s, r0, r1, y, n, seed, thick=0.7, skip=gaps if y < 12 else ())
    for a, wide in STAIRS:
        for k in range(8):  # worn treads
            r = 34 + k * 2.6
            p = turn((0, 0, -r), -a)
            y = 11.6 - k * 1.5
            s.box((p[0], y - 3.4, p[2]), (wide, 6.2, 2.7), SLATE3, yaw=-a)
            for e in (-1, 0, 1):
                q = turn((e * wide / 3 + 0.25 * (k % 3 - 1) * (e == 0), 0, -r), -a)
                s.box((q[0], y - 0.15 - 0.04 * ((k + e) % 2), q[2]), (wide / 3 - 0.12, 0.6, 2.95), (SLATE, 0x858C9C, 0x747B8B)[(k + e) % 3], yaw=-a)
        for d in (-1, 1):  # cheek walls that step down, each with a capped newel
            for k in range(3):
                p = turn((d * (wide / 2 + 1.7), 0, -38.5 - k * 6.4), -a)
                high = 10.6 - k * 2.2
                s.box((p[0], (high - 4) / 2, p[2]), (3.2, high + 4, 6.3), (SLATE3, 0x61687A)[k % 2], yaw=-a)
                s.box((p[0], high + 0.35, p[2]), (4, 0.8, 6.7), (0x858C9C, SLATE)[k % 2], yaw=-a)
            p = turn((d * (wide / 2 + 1.7), 0, -53.6), -a)
            s.box((p[0], 1.6, p[2]), (3.8, 11.2, 3.8), SLATE2, yaw=-a, top=0.92).box((p[0], 7.5, p[2]), (4.4, 0.7, 4.4), 0x858C9C, yaw=-a)
            ball(s, (p[0], 9.2, p[2]), 1.5, BRASS, BRASS2, 10, 6)
    hoop(s, (0, 11.9, 0), 29.7, (0, 1, 0), 0.8, 3, BRASS, BRASS2, 48)
    for k in range(24):  # hours and half hours
        p = turn((0, 0, -24.3), 15 * k)
        s.box((p[0], 12.02, p[2]), ((1.8 if k % 6 == 0 else 1.1) if k % 2 == 0 else 0.5, 0.6, 7 if k % 6 == 0 else 5.4 if k % 2 == 0 else 3), TEAL if k % 6 == 0 else BRASS, yaw=15 * k)
    return s


def pedestal():
    """Fluted stand on raking buttresses, and the four arms whose forks hold the horizon ring."""
    s = Shape()
    loft(s, [ring(r, y, 24, 0.5) for r, y in ((15.6, 11.6), (15.6, 13.6), (14.6, 14), (14.6, 16), (12.4, 17.6))], lambda i, k: (SLATE2, 0x858C9C, SLATE2, SLATE)[i] if k % 2 else (SLATE3, SLATE, SLATE3, SLATE2)[i])
    flute = lambda r, y: [(math.cos(a) * r * q, y, math.sin(a) * r * q) for k in range(16) for a, q in ((2 * math.pi * k / 16, 1.0), (2 * math.pi * (k + 0.5) / 16, 0.86))]  # noqa: E731
    loft(s, [flute(r, y) for r, y in ((11.4, 17.4), (9.2, 22), (8, 29), (7.6, 38), (8.6, 41.6))], lambda i, k: (0x61687A, SLATE, SLATE2, 0x747B8B)[(k + i) % 4])
    loft(s, [ring(r, y, 20, 0.5) for r, y in ((8.8, 41), (9.9, 42), (9.9, 43), (12.4, 45), (13.4, 45.4), (13.4, 47.6), (11, 48.4), (4.4, 50))], lambda i, k: (BRASS2, BRASS, BRASS2, SLATE2, BRASS, BRASS2, BRASS3)[i] if k % 2 else (BRASS3, BRASS2, BRASS3, SLATE, BRASS2, BRASS3, BRASS2)[i])
    s.cylinder((0, 48, 0), 2.6, HEART - 58 - 48, BRASS3, 10).cylinder((0, 53.4, 0), 3.6, 1.6, BRASS, 10)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        u, side = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        pts = [(8, 40), (15, 42.4), (24, 47), (34, 54), (43, 63.4), (50.4, 74.6), (56, 87.4), (59.4, 99), (61, 109)]
        tube(s, [u * r + (0, y, 0) for r, y in pts], [4.1, 3.9, 3.6, 3.4, 3.1, 2.9, 2.7, 2.5, 2.4], lambda i, j: (BRASS, BRASS2, 0xD39A3E)[(i + 2 * j) % 3], 10)
        for i in (2, 4, 6):  # bands
            p, q = (np.array((u[0] * r, y, u[2] * r)) for r, y in (pts[i], pts[i + 1]))
            d = (q - p) / np.linalg.norm(q - p)
            m = np.cross(d, side)
            s.hull([p + d * t + (side * math.cos(z) + m * math.sin(z)) * (4.4 - 0.22 * i) for t in (-0.8, 0.8) for z in np.arange(10) * math.pi / 5], TEAL if i == 4 else BRASS3)
        for r in (59.2, 66.8):  # fork: the ring slides between its two prongs
            s.hull([u * (r + d) + side * e + (0, y, 0) for d in (-0.6, 0.6) for e, y in ((-3, HEART - 6.4), (3, HEART - 6.4), (-1.8, HEART + 5.6), (1.8, HEART + 5.6))], BRASS2)
        s.hull([u * r + side * e + (0, y, 0) for r in (58.4, 67.6) for e in (-3.2, 3.2) for y in (HEART - 7.6, HEART - 5.2)], BRASS3)
        s.hull([u * r + side * e + (0, y, 0) for r in (58.6, 67.4) for e in (-2.2, 2.2) for y in (HEART + 5.2, HEART + 6.6)], BRASS)
        for r0, r1, y0, y1, w0, w1 in ((13, 30, 11, 15.4, 2.6, 2.9), (11.6, 25.8, 15.6, 21.6, 2.3, 2.5), (9.6, 19.2, 21.8, 28.4, 2, 2.1), (8, 12.8, 28.6, 34.4, 1.6, 1.7)):  # buttress in four stones
            s.hull([u * r + side * d + (0, y, 0) for r, y, w in ((r0 - 3, y0, w0), (r1, y0, w1), (r1 - (y1 - y0) * 0.92, y1, w1 * 0.94), (r0 - 3, y1, w0 * 0.94)) for d in (-w, w)], (SLATE3, 0x61687A)[int(y0) % 2])
    return s


def bank_stones(k):
    """Boulders and moor grass that gather against the terrace."""
    s = Shape()
    for j, (x, z, w, h) in enumerate((((0, 0, 6, 3.4), (3.8, 1, 3.4, 2), (-3.4, 1.4, 2.6, 1.4)), ((-1.4, 0, 4, 4.2), (2, 0.6, 5, 2.2), (5, 0.4, 2, 1.1)))[k]):
        boulder(s, (x, h * 0.12, z), (w, h, w * 0.75), (SLATE3, SLATE2, 0x61687A)[j], 0x71765F, 0x4A4E56, 18, 70 + k * 9 + j, 3.4, 35 * j)
    for j in range(4):
        tuft(s, (-4 + j * 2.7, 0, 1.6 + 0.8 * math.sin(j * 2)), 2, 1.6, 7, (0x7E8659, 0x6D7A4C, 0x8F9163), 80 + k * 5 + j, 0.2, (0.3, 0.1))
    return s


def beads():
    """The four lights on the forks."""
    s = Shape()
    for k in range(4):
        a = math.radians(45 + 90 * k)
        ball(s, (math.cos(a) * 63, HEART + 9.4, math.sin(a) * 63), 3.1, SPARK, 0x7FC2E4, 12, 7)
    return s


def sun():
    s = ball(Shape(), (0, 0, 0), 9.6, SUN, SUN2, 18, 11)
    for d in np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float):  # short rays, clear of the axle
        d /= np.linalg.norm(d)
        if abs(d @ AXIS) < 0.93:
            u = np.cross(d, (0.3, 1, 0.2))
            u /= np.linalg.norm(u)
            v = np.cross(d, u)
            s.hull([d * 13] + [d * 8.6 + (u * math.cos(a) + v * math.sin(a)) * 2 for a in np.arange(4) * math.pi / 2], SUN2)
    return s


def hour_stone(height, seed):
    """Standing stone in three weathered lifts, bound in brass, a socket cut through to the light set in it."""
    s, r = Shape(), np.random.default_rng(seed)
    j = lambda q=0.35: r.uniform(-q, q)  # noqa: E731
    plan = ((-1, -0.8), (-0.55, -1.08), (0.6, -1.05), (1.02, -0.7), (1.12, 0.1), (0.95, 0.85), (0.3, 1.08), (-0.6, 1.0), (-1.05, 0.5))
    rows = []
    for t in (-0.18, 0.02, 0.2, 0.42, 0.6, 0.78, 0.92, 1.0):
        k = 1 - 0.27 * max(t, 0)
        rows.append([(x * 4.4 * k + j() + 0.6 * max(t, 0), -4 if t < 0 else t * height + (x * height * 0.075 if t == 1 else 0) + j(0.2), z * 3 * k + j()) for x, z in plan])
    loft(s, rows, lambda i, k: (SLATE2, SLATE3, SLATE, 0x61687A)[(i * 2 + k * 3 + (i * k) % 2) % 4])
    q = 1 - 0.27 * 0.72
    band = [(x * 4.4 * q + 0.43, z * 3 * q) for x, z in plan]
    for y, g in ((0.72, 1.2), (0.3, 1.13)):
        k = (1 - 0.27 * y) / q
        s.hull([((x - 0.43) * k * g + 0.6 * y, height * y + h, z * k * g) for x, z in band for h in (-0.65, 0.65)], BRASS2)
        for x in (-2.4, 0, 2.4):
            s.box((x * k + 0.6 * y, height * y, -3.7 * k), (0.6, 0.6, 0.7), BRASS)
    for k in range(5):  # hour strokes
        s.box((-1.7 + 0.85 * k + 0.35, height * 0.58, -2.9), (0.24, 1.8 if k != 2 else 2.6, 0.5), PALE)
    s.hull([(0.3 + x * 1.35, height * 0.43 + y * 1.3, z) for x, y in ((0, 2.6), (1.3, 0), (0, -2.6), (-1.3, 0)) for z in (-3.45, -1)], BRASS3)
    for x, z, w, h, k in ((-4.4, -3, 4.6, 3.4, 1), (4.8, 2.4, 5.4, 3, 2), (-3.4, 3.4, 3.4, 2, 3), (4.4, -3.2, 2.6, 1.5, 4)):
        boulder(s, (x, 0.2, z), (w, h, w * 0.8), SLATE3 if k % 2 else SLATE2, 0x71765F, 0x4A4E56, 12, seed + k, 3.4, 30 * k)
    for x, z in ((-1.4, -4), (2.8, 3.8), (-5.6, 0.6)):
        tuft(s, (x, 0, z), 2.4, 1.6, 8, (0x7E8659, 0x6D7A4C, 0x8F9163), seed + int(x * 9) + 40, 0.3, (0.3, 0.1))
    return s


def hour_light(height):
    return Shape().hull([(0.3 + x, height * 0.43 + y, z) for x, y in ((0, 2.5), (1.25, 0), (0, -2.5), (-1.25, 0)) for z in (-3.6, -3)] + [(0.3, height * 0.43, -4.2)], SPARK)


def sighter():
    """Stand of the sighting tube, with a graded arc and a step to reach it."""
    s = Shape()
    s.box((0, -1.4, -3), (7.4, 5.2, 7.4), SLATE3, top=0.94).box((0, 1.4, -3), (6.6, 0.7, 6.6), 0x858C9C).box((0, 3.4, -3.4), (3, 4, 3), SLATE2, top=0.84)
    for d in (-1, 1):
        s.beam((d * 1.6, 5, -3.4), (d * 2.8, 6.4, -3.4), 0.7, BRASS3, 6).beam((d * 2.8, 6.4, -3.4), (d * 2.8, 11, -3.4), 0.8, BRASS3, 6)
        s.cylinder((d * 2.8 - 0.55, 10.6, -3.4), 0.95, 1.1, BRASS, 10, roll=-90)
    for k in range(9):  # arc of heights
        a, b = math.radians(8 + 9 * k), math.radians(8 + 9 * (k + 1))
        p = [(3.7, 10.6 + math.sin(t) * r, -3.4 - math.cos(t) * r) for t in (a, b) for r in (4.6, 5.5)]
        s.hull([(x + e, y, z) for x, y, z in p for e in (-0.14, 0.14)], BRASS if k % 2 else BRASS2)
    s.beam((3.7, 10.6, -3.4), (3.7, 11.3, -8), 0.3, BRASS3).beam((3.7, 10.6, -3.4), (3.7, 15.9, -4.2), 0.3, BRASS3)
    s.box((0, -0.6, 4.6), (7, 2.8, 4.6), SLATE2).box((0, 0.95, 4.6), (7.4, 0.5, 5), 0x858C9C)
    boulder(s, (-4.2, 0, -4.6), (3.4, 2.4, 3), SLATE3, 0x71765F, None, 12, 5)
    tuft(s, (3.8, 0, 1.8), 2, 1.6, 8, (0x7E8659, 0x6D7A4C, 0x8F9163), 6, 0.3, (0.3, 0.1))
    return s


def sight_tube():
    """The tube, aimed so the armillary's sun fills it. Origin: its trunnions."""
    s = Shape()
    aim = np.array((0, HEART + 12 - 10.6, -70.0))
    aim /= np.linalg.norm(aim)
    e = np.array((1.0, 0, 0))
    f = np.cross(e, aim)

    def round_at(d, r, n=14):
        return [aim * d + (e * math.cos(a) + f * math.sin(a)) * r for a in np.arange(n) * 2 * math.pi / n]
    for d0, d1, r in ((-5, 6.4, 1.85), (-5.7, -4.5, 2.35), (5.6, 7, 2.45), (-0.8, 0.8, 2.3), (2.9, 3.4, 2.1), (-3.2, -2.7, 2.1), (-6.6, -5.6, 1.9)):
        q = 1.4 if r < 1.9 else 1.5
        rows = list(zip(round_at(d0, r), round_at(d1, r), round_at(d1, q), round_at(d0, q)))
        loft(s, rows, (lambda i, k: BRASS if i % 2 else BRASS2) if r > 1.9 else (lambda i, k: TEAL if i % 2 else TEAL2) if d0 == -5 else (lambda i, k: 0x4A3A34), closed=True)
    s.beam((-2.5, 0, 0), (-1.9, 0, 0), 0.9, BRASS3, 8).beam((1.9, 0, 0), (2.5, 0, 0), 0.9, BRASS3, 8)
    return s


def orrery():
    """Small working model on a table: the thing itself, at eye level. Its arms, sun and hoops are parts."""
    s = Shape()
    loft(s, [ring(r, y, 12, 0.5) for r, y in ((3.6, -3), (3.4, 0.4), (3.1, 0.7), (2, 1), (1.3, 2), (1.2, 2.8), (2, 3.3), (3.9, 3.5), (4.1, 3.7), (4.1, 4.2), (3.9, 4.3))], lambda i, k: (SLATE3, 0x858C9C, SLATE2, SLATE2, SLATE, SLATE2, SLATE2, SLATE, 0x858C9C, SLATE)[i] if k % 2 else (0x61687A, SLATE, SLATE3, SLATE, SLATE2, SLATE, SLATE3, SLATE2, SLATE, 0x858C9C)[i])
    hoop(s, (0, 4.25, 0), 3.3, (0, 1, 0), 0.24, 0.5, BRASS, BRASS2, 20)
    for k in range(12):
        p = turn((0, 0, -2.6), 30 * k)
        s.box((p[0], 4.35, p[2]), (0.16, 0.16, 0.7 if k % 3 else 1.1), TEAL if k % 3 == 0 else BRASS3, yaw=30 * k)
    s.cylinder((0, 4.2, 0), 0.9, 0.5, BRASS2, 12).cylinder((0, 4.6, 0), 0.22, 2, BRASS3, 8)
    s.cylinder((3.3, 4.2, 0.6), 0.45, 0.5, BRASS3, 8).beam((3.3, 4.6, 0.6), (3.9, 5.1, 1), 0.16, BRASS)
    boulder(s, (-3.6, 0, 2), (3, 2.2, 2.6), SLATE3, 0x71765F, None, 12, 9)
    tuft(s, (3, 0, -2.2), 1.9, 1.5, 8, (0x7E8659, 0x6D7A4C, 0x8F9163), 11, 0.28, (0.3, 0.1))
    return s


def orrery_arm(k):
    """Planet k on its arm. Origin: the sun's middle; arms leave the post at different heights so they pass each other."""
    r, y, size, tones = ((1.6, -0.7, 0.3, (0xB98A5E, 0xA87A50)), (2.5, -1.0, 0.42, (0x7FB4CC, 0x6CA3BC)), (3.5, -1.3, 0.6, (TEAL, TEAL2)), (4.6, -1.6, 0.46, (0xB7674A, 0xA55A40)))[k]
    s = Shape()
    s.cylinder((0, y - 0.13, 0), 0.42, 0.26, BRASS, 10).beam((-0.9, y, 0), (r, y, 0), 0.15, BRASS2, 6)
    s.box((-1, y, 0), (0.4, 0.34, 0.34), BRASS3).beam((r, y, 0), (r, -size * 0.6, 0), 0.13, BRASS2, 6)
    ball(s, (r, 0, 0), size, *tones, 10, 6)
    if k == 2:
        hoop(s, (r, 0, 0), 0.98, (0.3, 1, 0.1), 0.07, 0.3, 0xEBB862, BRASS, 16)
    if k == 1:
        s.beam((r, 0, 0), (r + 0.5, 0.35, 0.4), 0.07, BRASS2)
        ball(s, (r + 0.5, 0.35, 0.4), 0.15, PALE, 0x8F96A4, 6, 4)
    return s


def marker():
    """Trail post: a slate stub under a brass collar and cradle; two hoops and a light turn above it."""
    s = Shape()
    loft(s, [ring(r, y, 9, 0.5) for r, y in ((2, -3), (1.8, 0.6), (1.5, 3), (1.25, 5))], lambda i, k: (SLATE2, SLATE3, SLATE)[(i + k) % 3])
    s.cylinder((0, 4.7, 0), 1.65, 0.5, BRASS2, 10).cylinder((0, 5.2, 0), 1.2, 0.4, BRASS, 10, 0.7).cylinder((0, 5.5, 0), 0.18, 1.6, BRASS3, 6)
    boulder(s, (1.6, 0, 1), (2.8, 2, 2.4), SLATE3, 0x71765F, None, 12, 4)
    boulder(s, (-1.5, 0, 0.9), (1.8, 1.2, 1.7), SLATE2, 0x71765F, None, 10, 6)
    return tuft(s, (-0.4, 0, -1.6), 2, 1.6, 9, (0x7E8659, 0x6D7A4C, 0x8F9163), 8, 0.28, (0.3, 0.1))


def main():
    kit = Set("landmark_meridian_point")
    for name, shape in (("MP_TERRACE", terrace), ("MP_PEDESTAL", pedestal), ("MP_ARMILLARY", axle)):
        kit.mesh(name, shape(), seat="plot" if name == "MP_TERRACE" else None)
    for name, (shape, axis, seconds, spins) in sky_rings().items():
        # Studio fills a tilted ring in to a solid disc, so only the upright one, which meets the ground, is solid.
        kit.mesh("MP_RING_" + name, shape, anim="Spin" if spins else None, solid=name == "MERIDIAN")
        if seconds:
            want(kit, "MP_RING_" + name, axis, seconds)
        kit.fit("MP_ARMILLARY", "MP_RING_" + name)
    for k in range(3):
        kit.mesh(f"MP_WANDERER_{'ABC'[k]}", wanderer(k), solid=False, anim="Spin")
        want(kit, f"MP_WANDERER_{'ABC'[k]}", AXIS, (24, 40, 66)[k])
        kit.fit("MP_ARMILLARY", f"MP_WANDERER_{'ABC'[k]}")
    kit.mesh("MP_SUN_GLOW", sun(), anim="Pulse", effect="Glow")
    kit.mesh("MP_BEADS_GLOW", beads(), solid=False, anim="Pulse", effect="Lightning", emit=(math.cos(math.radians(45)) * 63, HEART + 12, math.sin(math.radians(45)) * 63))
    kit.fit("MP_ARMILLARY", "MP_SUN_GLOW")
    kit.fit("MP_TERRACE", "MP_PEDESTAL")
    kit.fit("MP_TERRACE", "MP_BEADS_GLOW")
    kit.fit("MP_TERRACE", "MP_ARMILLARY", (0, HEART, 0))
    for k, h in enumerate((24, 17, 31)):
        name = f"MP_HOURSTONE_{'ABC'[k]}"
        kit.mesh(name, hour_stone(h, 20 + k * 5), seat="free")
        kit.mesh(name + "_GLOW", hour_light(h), solid=False, anim="Pulse", effect="Glow")
        kit.fit(name, name + "_GLOW")
    kit.mesh("MP_SIGHTER", sighter(), seat="free")
    kit.mesh("MP_SIGHTER_TUBE", sight_tube(), anim="Sway")
    want(kit, "MP_SIGHTER_TUBE", (1, 0, 0), 14, 12)
    kit.fit("MP_SIGHTER", "MP_SIGHTER_TUBE", (0, 10.6, -3.4))
    kit.mesh("MP_ORRERY", orrery(), seat="free")
    kit.mesh("MP_ORRERY_SUN_GLOW", ball(Shape(), (0, 0, 0), 0.75, SUN, SUN2, 12, 7), solid=False, anim="Pulse", effect="Glow")
    kit.fit("MP_ORRERY", "MP_ORRERY_SUN_GLOW", (0, 7.2, 0))
    for k in range(4):
        name = f"MP_ORRERY_ARM_{'ABCD'[k]}"
        kit.mesh(name, orrery_arm(k), solid=False, anim="Spin")
        want(kit, name, (0, 1, 0), (6, 11, 19, 31)[k])
        kit.fit("MP_ORRERY", name, (0, 7.2, 0), (20, 140, 250, 320)[k])
    kit.mesh("MP_MARKER", marker(), seat="free")
    kit.mesh("MP_MARKER_HOOP_A", hoop(Shape(), (0, 0, 0), 2.7, (0.3, 0.2, 1), 0.8, 0.4, BRASS, BRASS2, 24, 12), solid=False, anim="Spin")
    kit.mesh("MP_MARKER_HOOP_B", hoop(Shape(), (0, 0, 0), 2.05, (1, 0.5, 0), 0.6, 0.34, TEAL, TEAL2, 20, 8, BRASS), solid=False, anim="Spin")
    kit.mesh("MP_MARKER_GLOW", ball(Shape(), (0, 0, 0), 0.85, SPARK, 0x7FC2E4, 10, 6), solid=False, anim="Pulse", effect="Glow")
    want(kit, "MP_MARKER_HOOP_A", (0, 1, 0), 16)
    want(kit, "MP_MARKER_HOOP_B", (0, 1, 0), 9)
    for part in ("HOOP_A", "HOOP_B", "GLOW"):
        kit.fit("MP_MARKER", "MP_MARKER_" + part, (0, 8.6, 0))
    for k in range(2):
        kit.mesh(f"MP_STONES_{'AB'[k]}", bank_stones(k), seat="free")
    print("EACH", {k: m["triangles"] for k, m in kit.meshes.items()}, flush=True)
    _, floor, _ = kit.place("MP_TERRACE", X, Z)
    for k in range(12):  # an hour is missing where the trail comes in, north west
        if k != 10:
            p = turn((0, 0, -82), -30 * k)
            kit.place(f"MP_HOURSTONE_{'CABAAB'[k % 6]}", X + p[0], Z + p[2], -30 * k, sink=0.4)
    for k, a in enumerate((26, 48, 63, 118, 142, 157, 205, 228, 251, 298, 312, 339)):  # between the stairs
        p = turn((0, 0, 49.4 + k % 3 * 0.8), a)
        kit.place(f"MP_STONES_{'AB'[k % 2]}", X + p[0], Z + p[2], a, sink=0.3, scale=(1, 0.75, 1.15, 0.6)[k % 4])
    kit.place("MP_SIGHTER", X - 70, Z, -90, sink=0.2)
    kit.place("MP_ORRERY", X + 58, Z - 26, 20)
    for x, z in ((-112, -52), (-84, -78), (-142, -96), (-110, -110), (-178, -18), (-146, -4), (-208, 50), (-178, 62)):
        kit.place("MP_MARKER", X + x, Z + z, x * 3, sink=0.3)
    kit.view("far", (X - 1468, ground(X - 1468, Z + 116) + 9, Z + 116), (X, floor + 70, Z))
    kit.view("near", (X - 122, floor + 1, Z - 92), (X, floor + 84, Z))
    kit.view("side", (X + 70, ground(X + 70, Z + 120) + 8, Z + 120), (X, floor + 80, Z))
    kit.view("close", (X - 88, floor + 8, Z + 10), (X - 40, floor + 30, Z))
    kit.finish()


main()
