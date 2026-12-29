"""Wayhaven's two city walls with their towers and gates, the plaza, the King's road, the parade ground and the street lamps.

The two walls say how far in you are. The lower wall is open and proud: a low stone base with strands of light rising between
slender horned posts. The upper wall is dark, shut and heavy: slabs of night stone under a crown that hovers on a line of light,
and here and there an eye that watches the lower city. The castle's own wall (city_wayhaven.py) is pale again.

Positions come from continent/wayhaven.json and continent/castle_hill.py. Wall pieces, towers and gates face +Z outwards; local
Y = 0 is the ground a piece stands on. Neighbouring pieces overlap inside the post at the left end of each, which hides the joint.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import castle_hill as hill
import city_wayhaven_streets as streets
import townhouse as th
import water
from fittings import OAK, block as fittings_block, pieces
from sculpt_tools import mix
from city_wayhaven import DARK, GOLD, INDIGO, PALE, SLAB, STONE, VIOLET, crystal, face, hoop, horn, lathe, shade, star, tone

LIGHT = 0x2F7690  # quieter than the castle's own
NIGHT, DEEP, SLATE = 0x6A6284, 0xA39BB8, 0xC1B9D2  # the upper wall's stone, darkest first: the castle's own
LOW_FOOT, HIGH_FOOT = 24, 27  # how far a wall piece reaches below its own zero
RISE = 3.2  # the most one wall piece may stand above the next
LOW_LONG, HIGH_LONG = (17.1, 18.3, 19.4, 21), (12.1, 13.4, 15.7)  # wall pieces are made in these lengths
CLEAR_FRONT = 26  # nothing stands this far in front of a counter
GARDEN = (-124, 735), 50  # city_wayhaven_garden.py stands here and brings its own
rng = np.random.default_rng(31)


# ---------------------------------------------------------------- small parts
def block(s, x, y, q, color, slope=(0, 0)):
    """A straight block: x along the wall, y up, q outwards; slope moves its top edges out."""
    return s.hull([(a, h, b + (slope[i] if k else 0)) for a in x for k, h in enumerate(y) for i, b in enumerate(q)], color)


def rib(s, x, points, wide, color, tip=GOLD, back=False):
    """One horn standing at x along a straight wall, on its outer side, or with back=True on its inner side."""
    one = Shape()
    horn(one, 0, points, wide, color, tip, radius=0, turn=0)
    return s.add(one, (x, 0, 0), 180 if back else 0)


def shard(s, x, z, low, high, wide, color, lean=0.0, deep=None):
    """A blade that is broadest a third of the way from its foot, in the wall's plane. low may be above high: then it hangs."""
    d, at = deep or wide * 0.6, low + (high - low) * 0.3
    return s.hull([(x + a, low, z) for a in (-wide * 0.3, wide * 0.3)] + [(x + lean * 0.3 + a, at, z) for a in (-wide / 2, wide / 2)]
                  + [(x + lean * 0.3, at, z + b) for b in (-d / 2, d / 2)] + [(x + lean, high, z)], color)


def tube(s, line, color, sides=10, squash=1.0, steps=5):
    """A bent, tapering limb through (x, y, z, radius) points; its rounds are joined, so it can be shaded smooth."""
    p = np.array(line, float)
    t = np.linspace(0, len(p) - 1, (len(p) - 1) * steps + 1)
    k = np.clip(t.astype(int), 0, len(p) - 2)
    f = (t - k)[:, None]
    a, b, c, d = p[np.maximum(k - 1, 0)], p[k], p[k + 1], p[np.minimum(k + 2, len(p) - 1)]
    q = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    way = np.gradient(q[:, :3], axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.cross(way, (0.31, 0.11, 0.94) if abs(way[len(way) // 2][2]) < 0.8 else (1, 0, 0))
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(side, way)
    ring = np.arange(sides) * 2 * math.pi / sides
    pts = [q[i, :3] + (side[i] * math.cos(r) + up[i] * math.sin(r) * squash) * max(q[i, 3], 0.02) for i in range(len(q)) for r in ring]
    faces = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(q) - 1) for j in range(sides)]
    m = Shape().poly(pts, faces, color)
    if sum(np.dot(np.cross(np.subtract(pts[g[1]], pts[g[0]]), np.subtract(pts[g[2]], pts[g[0]])), np.subtract(pts[g[0]], q[g[0] // sides, :3])) for g in faces) < 0:
        m.faces = [g[::-1] for g in m.faces]
    return s.add(m)


# ---------------------------------------------------------------- the lower wall
LAID, IRONWORK = 0xA7A0BB, 0x3A4060


def both(s, draw):
    """The same work on the outer and the inner face of a wall."""
    for yaw in (0, 180):
        one = Shape()
        draw(one, yaw == 0)
        s.add(one, yaw=yaw)


def low_post(s, x):
    block(s, (x - 2.5, x + 2.5), (-LOW_FOOT, 1.6), (-7.6, 7.6), th.PLINTH, (1.2, -1.2))
    block(s, (x - 2.0, x + 2.0), (1.6, 12.4), (-5.3, 5.3), LAID, (0.9, -0.9))
    for yaw in (0, 180):
        one = Shape()
        for k in range(6):  # its own cut stones, long and short in turn
            w = 2.35 if k % 2 else 1.95
            th.slip(one, -w, w, 1.7 + 1.75 * k, 3.4 + 1.75 * k, 5.25 - 0.14 * k, 0.32, th.tone(th.STONE_PALE, 0.06), 0.1)
        s.add(one, (x, 0, 0), yaw)
    for y0, y1, w, q, c in ((12.4, 13.0, 2.5, 5.2, th.STONE_PALE), (13.0, 13.35, 2.2, 4.8, th.BRASS), (13.35, 14.6, 1.9, 4.4, th.STONE_PALE)):
        block(s, (x - w, x + w), (y0, y1), (-q, q), c, (0.25, -0.25))


def low_horns(s, x):
    """What grows out of a post. Added after the shading of the stone, which would leave bands on it."""
    tube(s, [(x, -2, 7.4, 1.7), (x, 6, 6.9, 1.6), (x, 13, 5.2, 1.35), (x, 23, 3.3, 1.05), (x, 31, 3.1, 0.9), (x, 37, 4.3, 0.72), (x, 42, 6.5, 0.45), (x, 45.8, 8.2, 0.06)], 0xDDD8E6, 8, 1.2, steps=3)
    tube(s, [(x, 13, -3.4, 1.1), (x, 20, -2.4, 0.95), (x, 28, -2.6, 0.7), (x, 34, -4.4, 0.06)], 0xDDD8E6, 7, 1.2, steps=3)
    for y, z, r in ((14.9, 4.8, 1.75), (24.4, 3.3, 1.35), (33.4, 3.5, 1.1)):
        lathe(s, (x, y, z), [(r - 0.35, -0.36), (r, -0.2), (r, 0.2), (r - 0.35, 0.36)], th.BRASS, 10)
    return s


def low_wall(long, mark):
    """Laid stone below, forged iron above it. The light that used to fill it is down to a few threads."""
    s, h = Shape(), long / 2
    for y0, y1, q in ((-LOW_FOOT, -5.6, 7.2), (-5.6, 1.5, 6.4), (1.5, 11.2, 4.1)):
        block(s, (-h, h), (y0, y1), (-q, q), th.PLINTH if y1 < 2 else LAID)

    def face_(one, outer):
        th.stones(one, (-h, h), (-12, -5.7), 7.2, shade(th.PLINTH, 0.84), 2.0, 4.2, proud=0.3)
        th.course(one, -h, h, -5.7, 0.7, 6.4, 1.0, th.tone(th.PLINTH), 4.0)
        th.stones(one, (-h, h), (-5.0, 1.4), 6.4, th.PLINTH, 1.8, 3.6, proud=0.3, mossy=0x6F7F4E)
        th.course(one, -h, h, 1.4, 0.8, 4.1, 2.6, th.STONE_PALE, 3.4)
        th.stones(one, (-h, h), (2.2, 10.2), 4.1, LAID, 1.6, 3.0, proud=0.3, mossy=0x7E8A68 if outer else None)
        th.course(one, -h, h, 10.2, 0.55, 4.1, 0.75, th.STONE_PALE, 2.6)
        th.course(one, -h, h, 10.75, 0.75, 3.4, 1.8, th.STONE_PALE, 3.1, gold=th.BRASS)
    both(s, face_)
    block(s, (-h, h), (11.1, 11.7), (-3.6, 3.6), th.STONE_PALE, (0.6, -0.6))
    top = lambda x: 29.4 + 2.2 * math.sin(math.pi * (x + h) / long)  # noqa: E731
    line = np.linspace(-h, h, 7)
    for d, w in ((0, 0.42), (-1.5, 0.26)):
        th.rail(s, [(x, top(x) + d, 0) for x in line], w, w, IRONWORK, sharp=1)
    for y in (13.0, 14.6):
        th.rail(s, [(-h, y, 0), (h, y, 0)], 0.3, 0.3, IRONWORK, sharp=1)
    n = round((long - 5) / 1.75)
    xs = [-h + 2.6 + (long - 5.2) * k / n for k in range(n + 1)]
    for k, x in enumerate(xs):
        if mark and abs(x) < 3.4:
            th.pole(s, (x, 11.6, 0), (x, 21.5 - math.sqrt(12.2 - x * x), 0), 0.15, IRONWORK, 5)
            th.pole(s, (x, 21.5 + math.sqrt(12.2 - x * x), 0), (x, top(x), 0), 0.15, IRONWORK, 5)
        else:
            th.pole(s, (x, 11.6, 0), (x, top(x) + 0.5, 0), 0.15, IRONWORK, 5)
        tall = 2.6 if k % 2 == 0 else 1.7  # a leaf-shaped point on each
        y = top(x) + 0.3
        s.hull([(x, y, 0), (x - 0.34, y + tall * 0.4, 0), (x + 0.34, y + tall * 0.4, 0), (x, y + tall * 0.4, 0.16), (x, y + tall * 0.4, -0.16), (x, y + tall, 0)], th.BRASS if k % 2 == 0 else IRONWORK)
    for a, b in zip(xs, xs[1:]):  # small pointed arches under the rail and over the stone
        m, w = (a + b) / 2, (b - a) / 2
        for y, up in ((top(m) - 3.6, 1.9), (14.8, 1.7)):
            if mark and abs(m) < 3 and y < 20:
                continue
            for q in (-1, 1):
                th.pole(s, (m + q * w, y, 0), (m + q * w * 0.62, y + up * 0.65, 0), 0.09, IRONWORK, 4)
                th.pole(s, (m + q * w * 0.62, y + up * 0.65, 0), (m, y + up, 0), 0.09, IRONWORK, 4)
    if mark:  # Fate's star in a ring
        ring = [(math.sin(t) * 3.5, 21.5 + math.cos(t) * 3.5, 0) for t in np.linspace(0, 2 * math.pi, 21)]
        for a, b in zip(ring, ring[1:]):
            th.pole(s, a, b, 0.2, th.BRASS, 5)
        for yaw in (0, 180):
            s.add(star(3.1, (th.BRASS, shade(th.BRASS, 0.8)), 8, 0.4, 0.3, flat=False), (0, 21.5, 0), yaw)
    low_post(s, -h)
    return s


def barrier(long, mark):
    """A few threads of light between the bars, and a small drop over each post."""
    s, h = Shape(), long / 2
    for k, x in enumerate((-h * 0.62, -h * 0.2, h * 0.3, h * 0.7)):
        if mark and abs(x) < 4:
            continue
        shard(s, x, 0, 18.4 + k % 2, 25.4 + (k * 7) % 3, 0.32, LIGHT)
    s.add(crystal(0.5, 2.2), (-h, 36.4, 1.2))
    return s


def low_end():
    """Closes a run of the lower wall."""
    s = Shape()
    low_post(s, 0)
    return s


# ---------------------------------------------------------------- the upper wall



EYE_Y, EYE_Q = 9.7, 7.0


def eye(s, wide, high, y, q):
    """A lidded eye of gold; its pupil is part of the glow mesh."""
    def lid(t, up):
        return (wide * (t - 0.5), y + up * high / 2 * math.sin(math.pi * t) ** 0.8)
    s.hull([(*lid(t, up), z) for up in (-1, 1) for t in np.linspace(0, 1, 9) for z in (q - 0.6, q + 0.15)], NIGHT)
    s.add(Shape().cylinder((0, 0, 0), high * 0.4, 0.5, VIOLET, 12, pitch=90), (0, y, q + 0.1))
    s.add(star(high * 0.37, (INDIGO, shade(VIOLET, 1.2)), 8, 0.6, 0.25, flat=False), (0, y, q + 0.6))
    for up in (-1, 1):
        for t0, t1 in zip(np.linspace(0, 1, 9), np.linspace(0, 1, 9)[1:]):
            thick = [0.35 + (1.5 if up > 0 else 0.9) * math.sin(math.pi * t) for t in (t0, t1)]
            pts = [(lid(t, up)[0], lid(t, up)[1] + up * d, z) for t, w in ((t0, thick[0]), (t1, thick[1])) for d in (0, w) for z in (q - 0.6, q + 1.15)]
            s.hull(pts, GOLD if up > 0 else shade(GOLD, 0.85))
    for side in (-1, 1):  # drawn out to points at the corners
        s.hull([(side * x, y + a, z) for x, a, z in ((wide / 2 - 0.9, -0.5, q - 0.6), (wide / 2 - 0.9, 0.8, q - 0.6), (wide / 2 - 0.9, 0, q + 1.1), (wide / 2 + 1.5, 1.4, q - 0.3))], GOLD)


def high_wall(long, watching):
    """Shut and heavy: courses of night stone, a crown carried out on corbels, merlons with a slit in each. Low enough that the castle's levels show over it."""
    s, h, half = Shape(), long / 2, long / 2 - 2
    block(s, (-h, h), (-HIGH_FOOT, 3.2), (-9.6, 9.6), NIGHT, (2.2, -2.2))
    block(s, (-h, h), (3.2, 4.6), (-7.2, 7.2), DARK, (0.6, -0.6))
    block(s, (-h, h), (4.6, 23), (-5, 5), NIGHT)  # nothing gets through this
    block(s, (-h, h), (18.4, 27), (-6.6, 8.2), NIGHT)

    def face_(one, outer):
        th.stones(one, (-h, h), (4.6, 14.8), 5.0, SLATE, 2.4, 4.6, proud=0.42, spread=0.09)
        th.course(one, -h, h, 14.6, 0.7, 5.0, 0.8, DEEP, 4.4)
        z = 8.2 if outer else 6.6
        for k in range(max(3, round(long / 2.6))):
            n = max(3, round(long / 2.6))
            th.corbel(one, -h + long * (k + 0.5) / n, 18.4, 5.0, z - 4.7, 3.3, 0.95, th.tone(DEEP, 0.07))
        th.course(one, -h, h, 18.4, 0.8, z, 0.5, DEEP, 3.6, gold=th.BRASS)
        th.stones(one, (-h, h), (19.2, 26.4), z, DEEP, 1.8, 3.2, proud=0.3, spread=0.08)
        th.course(one, -h, h, 26.4, 0.9, z, 0.8, SLATE, 3.4)
    both(s, face_)
    block(s, (-h, h), (27, 27.4), (-7.2, 8.9), DARK)
    block(s, (-h, h), (27.3, 29.2), (6.9, 8.5), DEEP)
    block(s, (-h, h), (27.3, 29.6), (-7.0, -6.2), DEEP)
    n = max(3, round((long - 3) / 3.6))
    for k in range(n):  # merlons, each cut to a point, with a slit to look through
        x, w = -h + 2.2 + (long - 2.4) * (k + 0.5) / n, 1.2
        tall = 34.4 if k % 2 else 33.2
        for q in (-1, 1):
            s.hull([(x + a, y, z) for a in (q * 0.16, q * w) for y in (29.2, 32.2) for z in (6.9, 8.5)], th.tone(DEEP, 0.06))
        s.hull([(x + a, y, z) for a in (-w, w) for y in (32.2, 32.6) for z in (6.9, 8.5)] + [(x, tall, 7.7)], th.tone(SLATE, 0.06))
        block(s, (x - w - 0.12, x + w + 0.12), (32.0, 32.35), (6.75, 8.65), th.BRASS if k % 2 else SLATE)
    if watching:
        block(s, (-half + 1.6, half - 1.6), (5.2, 14.6), (4.8, 6.5), DEEP, (0, -0.2))
        for y in (5.4, 14.0):
            th.course(s, -half + 1.4, half - 1.4, y, 0.7, 6.3, 0.5, SLATE, 2.4, gold=th.BRASS)
        eye(s, 8, 5.6, EYE_Y, EYE_Q)
    else:
        for x in (-half * 0.36, half * 0.36):  # splinters of stone that grew out of it
            tube(s, [(x, 1, 8.6, 1.5), (x, 6, 7.0, 1.2), (x, 11, 6.2, 0.85), (x, 16, 6.6, 0.06)], DEEP, 7, 1.1, steps=3)
    tube(s, [(-h, -14, 10.6, 3.0), (-h, 2, 9.2, 2.7), (-h, 10, 7.4, 2.2), (-h, 17, 7.4, 1.8), (-h, 25, 9.8, 1.9), (-h, 33, 13.0, 1.5), (-h, 41, 14.8, 0.95), (-h, 48, 14.6, 0.08)], DEEP, 9, 1.15, steps=3)
    tube(s, [(-h, -14, -8.8, 2.3), (-h, 3, -7.4, 2.0), (-h, 12, -6.0, 1.5), (-h, 20, -7.0, 1.3), (-h, 27.4, -8.4, 1.0), (-h, 33, -9.0, 0.08)], DEEP, 8, 1.15, steps=3)
    for y, z, r in ((8.6, 8.4, 3.0), (19, 8.2, 2.35), (30, 12.2, 2.0)):
        lathe(s, (-h, y, z), [(r - 0.5, -0.5), (r, -0.3), (r, 0.3), (r - 0.5, 0.5)], th.BRASS, 12)
    return s


def high_light(long, watching):
    s, h, half = Shape(), long / 2, long / 2 - 2
    for q in ((4.8, 5.7), (-5.7, -4.8)):
        block(s, (-h, h), (15.8, 16.3), q, LIGHT)
    if watching:
        s.hull([(x, EYE_Y + y, EYE_Q + z) for x, y, z in ((0, 2.3, 0.3), (0, -2.3, 0.3), (0.75, 0, 0.3), (-0.75, 0, 0.3), (0, 1.6, 1.3), (0, -1.6, 1.3))], LIGHT)
        for side in (-1, 1):
            for y in (7.4, 12.2):
                s.hull([(side * (half - 3.1) + a, y + b, z) for a, b in ((-0.4, 0), (0.4, 0), (0, 1.5), (0, -1.5)) for z in (6, 6.75)], LIGHT)
    else:  # runes in the joints between the slabs
        for x, y in ((-half * 0.34, 8.6), (half * 0.34, 10.8)):
            s.hull([(x + a, y + b, z) for a, b in ((-0.42, 0), (0.42, 0), (0, 3), (0, -3)) for z in (6.2, 8.5)], LIGHT)
    return s


def high_end():
    """A turret of split stone: ends an arm over the chasm and turns a corner. It hangs from the wall, well above the stairs in the chasm."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1, -13), (7.8, -5), (9.6, 3), (9.6, 4.4), (8.2, 6), (7.2, 14)], lambda i, k: GOLD if i == 2 else tone((NIGHT, NIGHT, GOLD, DEEP, SLATE)[i], 0.08), 6)
    lathe(s, (0, 0, 0), [(6, 13.9), (6, 17.4)], NIGHT, 6, 30)
    lathe(s, (0, 0, 0), [(4, 17.4), (8.4, 19.6), (9.2, 28), (9.8, 29.4), (8.6, 30.6), (3.2, 32)], lambda i, k: (NIGHT, tone(DEEP), GOLD, DARK, DARK)[i], 6, 30)
    for k in range(6):
        one = Shape()
        horn(one, 0, [(20, 8.4, 3), (29, 10.6, 3.4), (38, 11, 2.6), (46 + k % 2 * 6, 8, 0.6)], 3.4, DEEP, radius=0, turn=0)
        s.add(one, yaw=60 * k)
    s.hull([(a, y, b) for a, b in ((-3, 0), (3, 0), (0, 3), (0, -3)) for y in (31,)] + [(a, 38, b) for a, b in ((-4, 1), (4, -1), (1, 4), (-1, -4))] + [(1, 56, 1)], INDIGO)
    return s


# ---------------------------------------------------------------- towers
def round_courses(s, rings, color, count=14, high=1.55, proud=0.26):
    """A round wall laid in courses. rings are (radius, y); the stones follow them."""
    r_, y_ = np.array(rings).T
    n = max(1, round((y_[-1] - y_[0]) / high))
    lathe(s, (0, 0, 0), [(r - 0.06, y) for r, y in rings], shade(color, 0.62), count * 2)
    for k in range(n):
        y0, y1 = (y_[0] + (y_[-1] - y_[0]) * (k + e) / n for e in (0.03, 0.97))
        a0, a1 = np.interp((y0, y1), y_, r_)
        for i in range(count):
            t0, t1 = (2 * math.pi * (i + e + 0.5 * (k % 2)) / count for e in (0.015, 0.985))
            m, out = (t0 + t1) / 2, proud * rng.uniform(0.6, 1.15)
            v = [(math.sin(t) * r, y, math.cos(t) * r) for y, r in ((y0, a0), (y1, a1)) for t in (t0, m, t1)]
            v += [(math.sin(t) * (r + out), y, math.cos(t) * (r + out)) for y, r in ((y0 + 0.1, a0), (y1 - 0.1, a1)) for t in (t0 + 0.012, m, t1 - 0.012)]
            f = [(6, 7, 10, 9), (7, 8, 11, 10), (0, 1, 7, 6), (1, 2, 8, 7), (9, 10, 4, 3), (10, 11, 5, 4), (0, 6, 9, 3), (8, 2, 5, 11)]
            s.poly(v, f, th.tone(color, 0.08))


def low_tower(glow=False):
    """Pale and slender: a round stem of laid stone with a stair and windows in it, which opens into five petals round a crystal."""
    s, g = Shape(), Shape()
    lathe(s, (0, 0, 0), [(6, -30), (9.6, -3), (9.6, 1.4)], lambda i, k: th.tone(th.PLINTH, 0.05), 20)
    round_courses(s, [(9.5, -4), (9.2, 2.2)], th.PLINTH, 16, 2.0, 0.32)
    lathe(s, (0, 0, 0), [(9.2, 2.2), (10.0, 2.6), (10.0, 3.2), (9.2, 3.8), (8.4, 4.2)], lambda i, k: th.STONE_PALE if i != 1 else th.BRASS, 28)
    round_courses(s, [(8.3, 4.2), (7.2, 9), (6.5, 18), (6.1, 31.6)], LAID, 13, 2.0)
    lathe(s, (0, 0, 0), [(6.1, 31.5), (7.0, 31.9), (7.0, 32.6), (6.3, 33), (6.3, 36), (7.0, 40), (8.4, 44), (9.6, 46.4)], lambda i, k: (th.STONE_PALE, th.BRASS, th.STONE_PALE)[i] if i < 3 else (th.STONE_PALE if k // 2 % 2 else 0xC4BDD6), 32, step=0.94)
    lathe(s, (0, 0, 0), [(9.4, 46.4), (10.4, 47.0), (10.4, 48.2), (9.8, 48.6), (3, 50.4)], lambda i, k: (th.STONE_PALE, th.BRASS, th.STONE_PALE, 0x5A548C)[i], 32)
    for k in range(20):  # a low railing round the top
        a = 2 * math.pi * k / 20
        b = 2 * math.pi * (k + 1) / 20
        th.pole(s, (math.sin(a) * 9.7, 48.4, math.cos(a) * 9.7), (math.sin(a) * 9.7, 51, math.cos(a) * 9.7), 0.13, IRONWORK, 4)
        th.pole(s, (math.sin(a) * 9.7, 51, math.cos(a) * 9.7), (math.sin(b) * 9.7, 51, math.cos(b) * 9.7), 0.17, th.BRASS, 4)
    for c, y in ((0, 10.5), (90, 15.5), (180, 20.5), (270, 25.5), (0, 24.5), (180, 9.5)):  # windows that climb with the stair
        one, lit = Shape(), Shape()
        z = float(np.interp(y, (4.2, 9, 18, 31.6), (8.3, 7.2, 6.5, 6.1))) + 0.2
        th.window(one, lit, None, 0, y, 1.7, 3.0, z, LOW_LOOK, 0.9, (1, 2))
        s.add(one, yaw=c)
        g.add(lit, yaw=c)
    for c in range(5):
        one = Shape()
        tube(one, [(0, 37, 6.4, 0.9), (0, 46, 9.2, 1.45), (0, 54, 11.2, 1.35), (0, 63, 11.2, 1.05), (0, 71, 8.4, 0.7), (0, 77, 5.2, 0.06)], 0xDDD8E6, 9, 1.35, steps=4)
        lathe(one, (0, 50, 10.4), [(1.5, -0.36), (1.9, -0.2), (1.9, 0.2), (1.5, 0.36)], th.BRASS, 10)
        s.add(one, yaw=72 * c)
    for c in range(4):
        one = Shape()
        tube(one, [(0, -4, 10.4, 1.9), (0, 4, 9.6, 1.6), (0, 12, 7.9, 0.95), (0, 20, 6.7, 0.06)], 0xDDD8E6, 8, 1.2, steps=3)
        s.add(one, yaw=90 * c + 45)
    return g if glow else s


def low_tower_light():
    return low_tower(True)


LOW_LOOK = th.look(0xD9D4E4, LAID, 0x3F3963, th.INDIGOS, 0x8C7BC4)
HIGH_LOOK = th.look(SLATE, DEEP, 0x2F2B66, (0x3B3784, 0x443F9E, 0x322E72), 0x5A50B4)
INSIDE = ("WL_HIGH", "WL_GATE_", "WL_KEYSTONE", "WL_EDGE_D", "WL_MONUMENT", "WL_SCARP", "WL_CAUSEWAY", "WL_SHARD", "WL_CORE_GLOW", "WL_RING", "WL_WHEEL")  # the inner kingdom's; the rest is the outer town's


def low_cap():
    """A tiled roof that hangs over the petals; y = 0 is its rim."""
    s, body = Shape(), Shape()
    th.cone(s, body, (0, 0.2, 0), 6.5, 19, LOW_LOOK, 14)
    lathe(s, (0, 0, 0), [(0.1, -3.6), (0.5, -2.4), (2.2, -1.2), (5.2, 0.1), (6.0, 0.4)], lambda i, k: (th.BRASS, th.BRASS, 0x5A548C, 0x4A3F7C)[i], 20)
    return s.add(body)


def high_tower(glow=False):
    """A dark keep in two blocks. The upper one is turned and hovers on light; its claws close over a crystal."""
    s, g, r = Shape(), Shape(), 10.4
    flat = math.cos(math.pi / 6)
    lathe(s, (0, 0, 0), [(6, -40), (r * 1.2, -5), (r * 1.2, 3.4)], lambda i, k: tone(NIGHT, 0.06), 6)
    lathe(s, (0, 0, 0), [(r * 1.22, 3.4), (r * 1.22, 4.6), (r * 1.05, 6.4)], lambda i, k: th.BRASS if i == 0 else DARK, 6)
    lathe(s, (0, 0, 0), [(r, 6.3), (r, 37.4)], NIGHT, 6)
    lathe(s, (0, 0, 0), [(r * 1.0, 35.2), (r * 1.09, 36), (r * 1.09, 37.2), (r * 0.9, 38)], lambda i, k: (SLATE, th.BRASS, SLATE)[i], 6)
    lathe(s, (0, 0, 0), [(r * 0.6, 37.3), (r * 0.6, 43)], NIGHT, 6, 30)
    lathe(s, (0, 0, 0), [(r * 0.45, 42.9), (r * 0.98, 45.6), (r * 1.08, 46), (r * 1.08, 47), (r, 47.4), (r, 67)], lambda i, k: (NIGHT, SLATE, th.BRASS, SLATE, NIGHT)[i], 6, 30)
    lathe(s, (0, 0, 0), [(r, 66.6), (r * 1.14, 67.6), (r * 1.2, 68), (r * 1.2, 69.6), (r * 0.8, 71), (r * 0.3, 72)], lambda i, k: (SLATE, SLATE, th.BRASS, DEEP, NIGHT)[i], 6, 30)
    for c in range(6):
        for turn_, y0, y1, w, h, sills, color in ((0, 6.4, 35.2, 1.1, 4.4, (13.4, 24.6), SLATE), (30, 47.4, 66.6, 2.2, 6.4, (53.4,), DEEP)):
            one, lit = Shape(), Shape()
            e = r / 2 - 0.55
            holes = [th.window(one, lit, None, 0, y, w, h, r * flat, HIGH_LOOK, w * 0.7, (1, 3)) for y in (sills if len(sills) == 1 or c % 2 else sills[:1])]
            th.stones(one, (-e, e), (y0, y1), r * flat, color, 2.6, 4.8, holes=holes, proud=0.36, spread=0.09)
            s.add(one, yaw=60 * c + 30 - turn_)
            g.add(lit, yaw=60 * c + 30 - turn_)
        one = Shape()
        tube(one, [(0, -14, 13.4, 2.7), (0, 4, 12.6, 2.2), (0, 16, 11.2, 1.5), (0, 28, 10.6, 1.0), (0, 36, 12.2, 0.08)], DEEP, 8, 1.1, steps=3)
        s.add(one, yaw=60 * c)
        one, k = Shape(), c % 2
        tube(one, [(0, 48, 10.6, 1.0), (0, 58, 11.4, 1.7), (0, 68, 14, 1.8), (0, 79, 15.8, 1.5), (0, 90, 13.4 - k * 2, 1.05), (0, 100 + k * 7, 8.4 - k * 3, 0.08)], DEEP, 9, 1.2, steps=4)
        lathe(one, (0, 73, 15), [(1.7, -0.5), (2.15, -0.3), (2.15, 0.3), (1.7, 0.5)], th.BRASS, 10)
        s.add(one, yaw=60 * c)
    lathe(g, (0, 0, 0), [(6.6, 39.6), (6.6, 40.6)], LIGHT, 6, 30)
    return g if glow else s


def high_tower_light():
    return high_tower(True)


def high_cap():
    """A steep dark roof, tiled above and drawn to a splinter below."""
    s, body = Shape(), Shape()
    th.cone(s, body, (0, 1.4, 0), 7.4, 32, HIGH_LOOK, 12)
    lathe(s, (0, 0, 0), [(0.1, -6), (2.4, -2.4), (5.6, 0.2), (7.0, 1.2)], lambda i, k: (th.BRASS, NIGHT, DEEP)[i], 12)
    return s.add(body)


# ---------------------------------------------------------------- gates
def low_arch():
    """Cut stones that hang in a bow between the towers with nothing but air in the joints."""
    s, n = Shape(), 17
    for k in range(n):
        a0, a1 = (math.pi * (0.03 + 0.94 * (k + e) / n) for e in (0.05, 0.95))
        mid, grow = k == n // 2, 1 + 0.5 * math.sin(math.pi * (k + 0.5) / n)
        far = 4 * grow + (1.6 if mid else 0.5 * (k % 2))
        at = lambda a, d: (-math.cos(a) * (22 + d), 29 + math.sin(a) * (15 + d))  # noqa: E731
        e = 0.012
        pts = [(*at(a, d), z) for a in (a0, a1) for d, deep in ((0, 3.2), (far, 4.4)) for z in (-deep, deep)]
        pts += [(*at(a, d), z) for a in (a0 + e, a1 - e) for d, deep in ((0.3, 3.5), (far - 0.3, 4.7)) for z in (-deep, deep)]
        s.hull(pts, th.BRASS if mid else th.tone(th.STONE_PALE if k % 2 else LAID, 0.05))
        if mid or k % 4 == 0:  # a finial on some
            a = (a0 + a1) / 2
            x, y = at(a, far)
            w = np.array((-math.cos(a), math.sin(a)))
            lean = math.degrees(math.atan2(-w[0], w[1]))
            one = lathe(Shape(), (0, 0, 0), [(0.9, -0.3), (1.1, 0.1), (0.5, 0.5), (0.7, 1.1), (0.75, 1.5), (0.05, 5.6 if mid else 4)], lambda i, k: th.STONE_PALE if i < 2 else th.BRASS, 10)
            c_, s_ = math.cos(math.radians(lean)), math.sin(math.radians(lean))
            one.verts = [(p * c_ - q * s_, p * s_ + q * c_, o) for p, q, o in one.verts]
            s.add(one, (x, y, 0))
    for z in (-1, 1):
        s.add(star(3.6, (th.BRASS, shade(th.BRASS, 0.8)), 8, 0.4, 0.5, flat=False), (0, 47.2, z * 4.8), 0 if z > 0 else 180)
    return s


def low_curtain():
    """The gate's own light: a drop in every other joint of the bow, and a few threads drawn up out of the way."""
    s, n = Shape(), 17
    for k in range(2, n - 1, 3):
        a = math.pi * (0.03 + 0.94 * k / n)
        s.add(crystal(0.45, 1.9), (-math.cos(a) * 24.4, 28.7 + math.sin(a) * 17.4, 0))
    for k in range(-3, 4):
        x = k * 5.0
        top = 28.4 + 15 * math.sqrt(1 - (x / 22) ** 2)
        shard(s, x, 0, top, top - (4.4 if k % 2 else 7), 0.42, LIGHT)
    return s


def high_arch(side):
    """Half of the Upper gate's pointed arch, black with gold ribs, and a crest that climbs to the middle."""
    s, half, spring, peak, deep, n = Shape(), 22.5, 23, 47, 8, 8

    def curve(t):
        return half * (1 - t) ** 0.62 * (1 - 0.18 * math.sin(math.pi * t)), spring + (peak - spring) * (0.62 * math.sin(t * math.pi / 2) + 0.38 * t ** 3)

    def top(x):
        return 52 + 9 * (1 - x / half)
    for k in range(n):
        (x0, y0), (x1, y1) = curve(k / n), curve((k + 1) / n)
        s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0, top(x0)), (x1, top(x1))) for z in (-deep * 0.7, deep * 0.7)], tone(DEEP if k % 2 else SLATE, 0.05))
        d = np.array((y1 - y0, x0 - x1)) / math.hypot(y1 - y0, x0 - x1) * 2.8
        s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0 + d[0], y0 + d[1]), (x1 + d[0], y1 + d[1])) for z in (-deep, deep)], GOLD if k % 2 else NIGHT)
        if 1 <= k <= 6:  # teeth
            m, w = ((x0 + x1) / 2, (y0 + y1) / 2), d / 2.8
            along = np.array((x1 - x0, y1 - y0)) / math.hypot(x1 - x0, y1 - y0) * 1.2
            for z in (-5.4, 5.4):
                s.hull([(side * (m[0] + along[0] * a + w[0] * 0.4), m[1] + along[1] * a + w[1] * 0.4, z + b) for a in (-1, 1) for b in (-1.2, 1.2)] + [(side * (m[0] - w[0] * 3), m[1] - w[1] * 3 - 0.8, z)], NIGHT)
    s.hull([(side * x, y, z) for x in (22, 29) for y in (22.5, 52) for z in (-5.6, 5.6)], DEEP)
    s.hull([(side * x, y, z * d) for x, y, d in ((21.4, 23, 6.8), (28, 23, 6.8), (21.4, 20.6, 6.8), (28, 20.6, 6.8), (28, 10, 2)) for z in (-1, 1)], NIGHT)
    for z in (-1, 1):
        s.hull([(side * x, top(x) + a, z * b) for x in (0.02, 22.5) for a in (0, 1.6) for b in (4.6, 7.8)], GOLD)
    for k in range(4):  # the crest
        x, w = 3.2 + k * 5.6, 2.5
        s.hull([(side * (x + a), top(x + a) + 0.2, z) for a in (-w, w) for z in (-3, 5)] + [(side * (x + a), top(x) + 7, z) for a in (-w, w) for z in (3, 6)]
               + [(side * (x + 1.6), top(x) + 21 - k * 3, 7.6)], tone(INDIGO if k % 2 else NIGHT, 0.05))
    return s


def high_curtain():
    s = Shape()
    for k in range(-7, 8):
        x = k * 2.3
        top = 44 - abs(k) * 1.55
        shard(s, x, 0, top, max(29.5 - abs(k) * 0.2, top - (9 if k % 2 else 14)), 1.25, shade(LIGHT, 0.9 if k % 2 else 1))
    return s


def keystone():
    """Hangs before the Upper gate, clear of it: a black stone with an eye on each side."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-8, 0, 1.6), (8, 0, 1.6), (-8, 0, -1.6), (8, 0, -1.6), (0, 12, 1), (0, 12, -1), (0, -14, 1), (0, -14, -1), (0, 0, 2.6), (0, 0, -2.6),
                                     (4.6, 6.6, 2), (-4.6, 6.6, 2), (4.6, 6.6, -2), (-4.6, 6.6, -2))], NIGHT)
    for a in (0, 180):
        one = Shape()
        eye(one, 10.6, 7.6, 0, 2.7)
        s.add(one, yaw=a)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((6, 2, 1.4), (6, 2, -1.4), (6, -2, 0), (9, 5, 1), (9, 5, -1), (9.6, 15, 0))], DEEP)
    return s


def keystone_light():
    s = Shape()
    for a in (0, 180):
        one = Shape()
        one.hull([(x, y, 3 + z) for x, y, z in ((0, 3, 0.3), (0, -3, 0.3), (0.75, 0, 0.3), (-0.75, 0, 0.3), (0, 1.6, 1.4), (0, -1.6, 1.4))], LIGHT)
        s.add(one, yaw=a)
    return s


# ---------------------------------------------------------------- plaza
HORN = [(0, -4, 21.4, 1.9), (0, 3, 21.6, 1.75), (0, 10, 22.6, 1.4), (0, 19, 23.4, 1.15), (0, 28, 22.6, 0.95), (0, 36, 19.4, 0.75), (0, 43, 14.2, 0.55), (0, 47.5, 8.4, 0.12)]


def basin():
    """Two pools of cut stone, a fluted stem between them, and four horns that lean in over the heart and hold it there."""
    s = Shape()
    for k in range(28):  # laid stones: a foot, the wall, and a broad coping people sit on
        for y0, y1, r0, r1, c, half in ((-5, 0.55, 16, 18.9, th.PLINTH, 0), (0.55, 1.75, 16.2, 17.9, 0xA79FBC, 0.5), (1.75, 2.35, 15.9, 18.5, th.STONE_PALE, 0)):
            t = [2 * math.pi * (k + half + e) / 28 for e in (0.012, 0.988)]
            m = (t[0] + t[1]) / 2
            s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a in (t[0], m, t[1]) for r in (r0, r1) for y in (y0, y1 - 0.08)] + [(math.sin(a) * r, y1, math.cos(a) * r) for a in (t[0] + 0.004, m, t[1] - 0.004) for r in (r0 + 0.08, r1 - 0.08)], th.tone(c, 0.05))
    lathe(s, (0, 0, 0), [(16.1, -1), (16.1, 0.2)], 0x54789A, 28)
    lathe(s, (0, 0, 0), [(5.6, 0), (5.4, 1.2), (4.4, 1.5), (4.1, 2.2), (3.2, 3.0), (2.5, 4.4), (2.2, 6.6), (2.3, 8.6), (3.0, 9.8)], lambda i, k: shade(0xCFC9DC, 1 if k % 2 else 0.9) if i > 2 else th.STONE_PALE, 24, step=0.93)
    lathe(s, (0, 0, 0), [(2.6, 9.6), (3.0, 9.9), (4.6, 10.6), (6.6, 11.8), (7.9, 13.2), (8.3, 14.3), (8.7, 14.5), (8.7, 14.95), (8.3, 15.1), (7.8, 14.9), (7.5, 14.1), (0.1, 13.7)],
          lambda i, k: (th.BRASS, 0xD9D4E4, 0xD9D4E4, 0xCFC9DC, 0xD9D4E4, th.STONE_PALE, th.BRASS, th.STONE_PALE, 0x8E86A8, 0x54789A, 0x54789A)[i], 40)
    for k in range(20):  # petals under the bowl
        a = 2 * math.pi * k / 20
        at = lambda r, y, d: (math.sin(a + d) * r, y, math.cos(a + d) * r)  # noqa: E731
        s.hull([at(3.0, 9.9, -0.08), at(3.0, 9.9, 0.08), at(5.4, 10.7, -0.13), at(5.4, 10.7, 0.13), at(5.7, 11.5, -0.13), at(5.7, 11.5, 0.13), at(7.5, 12.5, 0)], shade(0xBDB3D4, 1 if k % 2 else 0.9))
    lathe(s, (0, 0, 0), [(1.3, 13.6), (1.1, 15), (0.7, 16.2), (1.5, 17.3), (1.7, 17.8), (1.3, 18), (0.1, 17.7)], lambda i, k: (th.STONE_PALE, 0xCFC9DC, 0xCFC9DC, th.BRASS, th.BRASS, 0x54789A)[i], 18)
    for k in range(4):
        one = Shape()
        tube(one, HORN, 0xDDD8E6, 12, 1.25)
        tube(one, [(0, 4, 23.6, 0.1), (0, 10, 24.3, 0.34), (0, 19, 24.8, 0.3), (0, 28, 23.8, 0.26), (0, 36, 20.4, 0.1)], th.BRASS, 6)  # a gold line down its back
        for x in (-1, 1):  # small thorns
            for y, z in ((13, 23.0), (23, 23.3), (32, 21.4)):
                tube(one, [(x * 0.8, y, z, 0.34), (x * 1.9, y + 0.9, z + 0.3, 0.22), (x * 2.4, y + 2.6, z + 0.2, 0.03)], 0xDDD8E6, 6)
        for y, z, r in ((2.8, 21.6, 2.05), (5.0, 21.8, 1.9), (15.6, 23.2, 1.5), (28.2, 22.6, 1.2), (39, 17.6, 0.9)):
            lathe(one, (0, y, z), [(r - 0.35, -0.42), (r, -0.28), (r + 0.08, 0), (r, 0.28), (r - 0.35, 0.42)], th.BRASS, 14)
        s.add(one, yaw=90 * k + 45)
    return s


def pool():
    """The two waters of the fountain, in broad clean rings of blue."""
    s = Shape()
    blue = (0x3C8DB6, 0x3C8DB6, 0x4A9FC6, 0x4396BE, 0x3C8DB6, 0x3583AC)
    lathe(s, (0, 0, 0), [(16.1, 1.2), (16.1, 1.64), (14.6, 1.7), (12.2, 1.66), (9.2, 1.68), (5, 1.72)], lambda i, k: blue[i], 40)
    lathe(s, (0, 0, 0), [(7.7, 14.2), (7.7, 14.64), (5, 14.7), (0.1, 14.68)], lambda i, k: blue[i + 1], 28)
    return s


def fountain_water(kit):
    """The bowl runs over in eight tongues, broad and narrow by turns, and five arcs leap from the crown into the bowl."""
    for c in range(8):
        a, big = math.radians(45 * c), c % 2 == 0
        water.fall(kit, "WL_FALLS", (math.sin(a) * 8.1, 15.3, math.cos(a) * 8.1), 45 * c, out=6.6 if big else 5.4, up=2, drop=13.6, wide=4.4 if big else 2.1,
                   thick=2.6 if big else 1.9, land=1.5 if big else 0.9, phase=(c * 0.37) % 1)
    for c in range(5):
        a = math.radians(72 * c + 20)
        water.fall(kit, "WL_FALLS", (math.sin(a) * 0.5, 17.7, math.cos(a) * 0.5), 72 * c + 20, out=4.6, up=18, drop=3.0, wide=0.85, piece="ROPE", land=0.55, phase=(c * 0.41) % 1)
    water.rings(kit, "WL_POOL", (0, 1.7, 0), 13.4, 15.9, 2, 1.9)
    water.rings(kit, "WL_POOL", (0, 1.7, 0), 12, 5.6, 3, 4.2)
    water.rings(kit, "WL_POOL", (0, 14.7, 0), 3.4, 7.5, 2, 2.3)
    water.glints(kit, "WL_POOL", (0, 1.8, 0), 14.5)


def bench():
    """Room for two 5-stud players side by side, arms and all: 8.4 long, the seat 1.65 up and 2 deep, the back to their shoulders. +Z is the front."""
    s = Shape()
    for x in (-3.75, 3.75):
        s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((-0.6, 1.15), (-0.6, -1.25), (1.35, 0.95), (1.35, -1.15))], tone(th.PLINTH, 0.04))
        for (y0, z0, d0), (y1, z1, d1) in zip(((1.2, -1.1, 0.42), (2.6, -1.35, 0.32), (3.7, -1.7, 0.2)), ((2.6, -1.35, 0.32), (3.7, -1.7, 0.2), (4.7, -1.75, 0.03))):
            s.hull([(x + a, y, z + d * e) for a in (-0.22, 0.22) for y, z, d in ((y0, z0, d0), (y1, z1, d1)) for e in (-1, 1)], GOLD if y1 > 4 else th.STONE_PALE)
        s.hull([(x + a, y, z) for a in (-0.36, 0.36) for y, z in ((1.35, 1.05), (1.35, -1.2), (1.5, 1.05), (1.5, -1.2))], GOLD)
    s.hull([(x, y, z) for x in (-3.5, 3.5) for y, z in ((0.55, -0.15), (0.55, 0.15), (1.0, -0.15), (1.0, 0.15))], th.PLINTH)
    for i in range(4):
        fittings_block(s, (0, 1.57, -0.78 + i * 0.52), (8.4, 0.18, 0.46), tone(OAK, 0.05), 0.05)
    for i in range(3):
        fittings_block(s, (0, 2.25 + i * 0.56, -1.05 - i * 0.16), (8.1, 0.46, 0.16), tone(OAK, 0.05), 0.05, pitch=-15)
    return th.settle_(s)


def planter():
    """A round stone tub with a broad rim to sit on, and a tree in it that has been there a long time."""
    s = Shape()
    n = 14
    for k in range(n):  # laid stones round the tub
        for y0, y1, r0, r1, c in ((-2.4, 0.42, 2.72, 2.9, th.PLINTH), (0.42, 1.34, 2.5, 2.66, 0xA79FBC), (1.34, 1.72, 2.2, 3.02, th.STONE_PALE)):
            t = [2 * math.pi * (k + e + 0.5 * (y0 > 0 and y0 < 1)) / n for e in (0.02, 0.98)]
            s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a in t for r in (r0 - 0.5, r1) for y in (y0, y1)], th.tone(c, 0.05))
    s.cylinder((0, 0.2, 0), 2.3, 1.25, 0x4A372B, 14)
    trunk = [(0, 1.2, 0), (0.25, 3.0, 0.1), (0.05, 5.0, 0.35), (0.35, 6.6, 0.2)]
    for k, (a, b) in enumerate(zip(trunk, trunk[1:])):
        th.pole(s, a, b, 0.5 - 0.09 * k, 0x5B4A42, 8, 0.41 - 0.09 * k)
    for k in range(5):  # roots
        a = k * 1.26 + 0.4
        th.pole(s, (0.1 * math.sin(a), 2.0, 0.1 * math.cos(a)), (0.95 * math.sin(a), 1.35, 0.95 * math.cos(a)), 0.3, 0x5B4A42, 6, 0.08)
    for a, b in LIMBS:
        th.pole(s, a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.25, (a[2] + b[2]) / 2), 0.25, 0x5B4A42, 6, 0.18)
        th.pole(s, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.25, (a[2] + b[2]) / 2), b, 0.18, 0x5B4A42, 6, 0.07)
    th.greens(s, [(math.sin(a) * 1.7, 1.5, math.cos(a) * 1.7) for a in np.linspace(0, 2 * math.pi, 13)], 70, 26, 0.7, 0.5)
    return s


LIMBS = [((0.2, 5.0, 0.3), (2.6, 7.6, 1.0)), ((0.1, 4.6, 0.3), (-2.4, 7.2, 1.2)), ((0.2, 5.6, 0.3), (0.6, 8.0, -2.5)), ((0.3, 6.4, 0.2), (-1.2, 9.2, -0.8)), ((0.3, 6.4, 0.2), (1.3, 9.6, 0.6)), ((0.1, 5.2, 0.3), (0.2, 7.6, 2.8))]


def crown_leaves():
    """Every leaf and petal modelled: clusters round the ends of the limbs, lit from above."""
    s, q = Shape(), np.random.default_rng(8)
    for k, (_, (x, y, z)) in enumerate(LIMBS):
        r = (1.9, 1.8, 1.8, 1.7, 1.9, 1.7)[k]
        s.rock((x, y + 0.35, z), (r * 1.15, r * 0.8, r * 1.15), 0x6E4F7A, 40 + k, 14)  # shade inside the cluster
        for _ in range(210):
            n = q.normal(size=3)
            n /= np.linalg.norm(n)
            at = np.array((x, y + 0.35, z)) + n * r * np.array((1.0, 0.72, 1.0)) * q.uniform(0.72, 1.06)
            a = np.cross(n, q.normal(size=3))
            a /= np.linalg.norm(a)
            b = np.cross(n, a) + n * q.uniform(-0.5, 0.7)
            w = q.uniform(0.2, 0.32)
            c = mix(0x8A5F98, (0xD9A8C4, 0xE6C6D6, 0xB889C0, 0x7F9A62)[int(q.integers(4))], np.clip(0.55 + 0.45 * n[1] + q.uniform(-0.2, 0.2), 0, 1))
            s.poly([at - a * w, at - b * w * 0.55, at + a * w, at + b * w * 0.55], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.93), shade(c, 0.8), shade(c, 0.76)])
    return s


# ---------------------------------------------------------------- street furniture
def lamp(glow=False):
    """A slender post that opens into three claws. The globe between them hangs in the air and touches none of them."""
    s, g = Shape(), Shape()
    lathe(s, (0, 0, 0), [(0.95, -2.5), (0.95, 0.35), (0.7, 0.5), (0.5, 1.3), (0.3, 1.7), (0.2, 4.6), (0.16, 7.0), (0.3, 7.5), (0.34, 7.7), (0.1, 7.9)],
          lambda i, k: (th.PLINTH, th.PLINTH, th.STONE_PALE, th.STONE_PALE, 0x3E4250, 0x3E4250, th.BRASS, th.BRASS, th.BRASS)[i], 8)
    for k in range(3):
        a = 2 * math.pi * k / 3
        line = [(0.18, 7.6), (0.72, 8.0), (0.98, 8.7), (0.86, 9.5), (0.5, 10.1)]
        for i, ((r0, y0), (r1, y1)) in enumerate(zip(line, line[1:])):
            th.pole(s, (math.sin(a) * r0, y0, math.cos(a) * r0), (math.sin(a) * r1, y1, math.cos(a) * r1), (0.11, 0.13, 0.11, 0.08)[i], th.BRASS, 5, (0.13, 0.11, 0.08, 0.02)[i])
    lathe(g, (0, 8.85, 0), [(0.06, -0.56), (0.44, -0.34), (0.58, 0.0), (0.44, 0.36), (0.06, 0.58)], lambda i, k: shade(0xC8842E, 0.9 + 0.08 * i), 8)
    return g if glow else s


ROCKS = (0x484250, 0x3D3845, 0x544D5C)  # the cliff's own stone


def scarp(long):
    """What holds the inner kingdom up: a face of split rock under one length of the upper wall, with a fin of it at the left end. y = 0 is the wall's."""
    s, h = Shape(), long / 2 + 0.4
    s.hull([(x, y, z) for x in (-h, h) for y, z in ((2, 4), (2, 10.2), (-HIGH_FOOT - 10, 4), (-HIGH_FOOT - 10, 15.4))], ROCKS[1])
    rows, n = np.linspace(1.4, -HIGH_FOOT - 9, 6), 3
    for (y1, y0) in zip(rows, rows[1:]):
        for k in range(n):
            x0, x1 = -h + 2 * h * k / n, -h + 2 * h * (k + 1) / n
            z = lambda y: 10.2 + (2 - y) * 5.2 / (HIGH_FOOT + 12)  # noqa: E731
            m, q = th.rng.uniform(0.25, 0.75), th.rng.uniform(1.0, 3.0)  # each block of it breaks at its own point
            c, mid, crest = ROCKS[int(th.rng.integers(3))], x0 + (x1 - x0) * m, y0 + (y1 - y0) * th.rng.uniform(0.45, 0.8)
            for u0, u1 in ((x0 + 0.08, mid - 0.06), (mid + 0.06, x1 - 0.08)):  # it has split from top to bottom at its proudest point
                near = mid + (-0.06 if u0 < mid else 0.06)
                s.hull([(u, y, z(y) + d) for u in (u0, u1) for y, d in ((y0, -1), (y1, -1), (y0 + 0.2, 0.45), (y1 - 0.25, 0.2))] + [(near, crest, z(crest) + q), (near, y0 + 0.3, z(y0) + 0.5 * q)], shade(c, th.rng.uniform(0.86, 1.2)))
    s.hull([(-h + x, y, z) for x, y, z in ((-1.6, -HIGH_FOOT - 10, 10), (2.2, -HIGH_FOOT - 10, 10), (0.2, -HIGH_FOOT - 10, 24), (-1.3, -8, 9), (1.7, -8, 9), (0.3, -9, 17.4), (0.3, 7.5, 11.6))], ROCKS[2])
    return s


def scarp_tower():
    s = Shape()
    lathe(s, (0, 0, 0), [(14.5, 2), (15.6, -8), (18, -22), (21, -HIGH_FOOT - 10)][::-1], lambda i, k: ROCKS[(i + k) % 3], 10)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        u, v = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
        s.hull([(*(p[[0]]), y, *(p[[1]])) for p, y in ((u * 12 + v * 2.4, -HIGH_FOOT - 10), (u * 12 - v * 2.4, -HIGH_FOOT - 10), (u * 27, -HIGH_FOOT - 10), (u * 20, -13), (u * 13 + v * 1.6, -6), (u * 13 - v * 1.6, -6), (u * 14.6, 9))], ROCKS[k % 3])
    return s


def shard_(k):
    """A slab that came down when the ground broke: beds of stone that have slipped over each other, split down the middle, with what fell off it at its
    foot. It leans, it is taller than a player, and it stops a shot."""
    s, q = Shape(), np.random.default_rng(40 + k)
    for x, z, wide, deep, tall, lean, turn_ in (((0, 0, 8, 4.4, 17, 5.5, 0), (6, 2.4, 5, 3.6, 8.5, 2.6, 40)), ((0, 0, 6, 4.6, 12, -3.8, 0), (-4.6, 1.6, 6, 3.6, 20, -6, -24)), ((0, 0, 12, 4.4, 8, 2.8, 0), (3.6, -3.4, 5, 3.8, 14, 4.4, 65)))[k]:
        one, beds = Shape(), max(4, round(tall / 2.6))
        for half in (-1, 1):
            low, top = -5.0, tall * (1 if half > 0 else 0.8)
            for n in range(beds):
                high = low + (top + 5) / beds * q.uniform(0.8, 1.2) if n < beds - 1 else top
                slip, thin = q.uniform(-0.35, 0.35), 1 - 0.38 * max(high, 0) / tall
                at = lambda y, u, v: (half * (0.09 + u * wide / 2) + slip * 0.6, y, v * deep / 2 + lean * (max(y, 0) / tall) ** 1.2 + slip)  # noqa: E731, B023
                cut = q.uniform(0.1, 0.5) * (n > 0)
                roof = [at(high - cut, u, v) for u in (0, 0.93 * thin) for v in (-thin, thin)] if n < beds - 1 else [at(high, 0.12, 0.1), at(high - 1.7, 0, -0.5), at(high - 1.4, 0, 0.6), at(high - 2.6, 0.55, 0)]
                one.hull([at(low, u, v) for u in (0, thin + 0.06) for v in (-thin - 0.05, thin + 0.05)] + roof, shade(ROCKS[int(q.integers(3))], q.uniform(0.9, 1.25)))
                low = high - cut - 0.02
        s.add(one, (x, 0, z), turn_)
    for n in range(7):  # rubble
        a, r, w = q.uniform(0, 6.283), q.uniform(4.5, 8), q.uniform(0.5, 1.3)
        s.hull([(math.sin(a) * r + q.uniform(-w, w), y, math.cos(a) * r + q.uniform(-w, w)) for y in (-1.6, -1.6, -1.6, 0.2 * w, 0.5 * w, 0.9 * w) for _ in (0, 1)], shade(ROCKS[n % 3], 1.15))
    return s


def causeway(long, line, ribs=False):
    """The one way up: a ramp over the Scar, shut at the foot and open beneath at the top, between ribs that close over it. It runs along +z from y = 0. line(x) is how high it
    ends at the head, all across: the street begins there without a step."""
    s, half = Shape(), hill.ROAD_HALF
    at = lambda x, z: line(x) * min(max((z - 4) / (long - 4), 0), 1)  # noqa: E731
    up = lambda z, e=0: at(e * half, z)  # noqa: E731
    if ribs:
        for k, z in enumerate(np.linspace(long * 0.24, long * 0.8, 5)):
            for e in (-1, 1):
                y = up(z, e)
                tall = 30 + 3 * k
                tube(s, [(e * (half + 2.6), y - 9, z, 0.4), (e * (half + 4.2), y - 3, z, 2.5), (e * (half + 5.4), y + 6, z - 0.6, 2.7), (e * (half + 4), y + tall * 0.55, z - 1.4, 2.1), (e * (half - 3), y + tall * 0.88, z - 2.4, 1.3), (e * 8.5, y + tall, z - 3.6, 0.07)],
                     0xB9B0C6, 8, 1.25, steps=3)
                for t, r in ((-1, 3.1), (9, 3.0)):
                    lathe(s, (e * (half + 5), y + t, z - 0.4), [(r - 0.4, -0.7), (r + 0.1, -0.4), (r + 0.1, 0.4), (r - 0.4, 0.7)], th.BRASS, 10)
        return s
    cuts = np.linspace(0, long, 25)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):  # the deck, slab by slab, with no step between them
        for x0, x1 in zip((-half, -half / 2, 0, half / 2), (-half / 2, 0, half / 2, half)):
            s.hull([(x, at(x, z) + y, z) for x in (x0, x1) for z in (a, b) for y in (0, -2.6)], shade(0x57525F, 1.12 if k % 2 else 0.94))
        for e in (-1, 1):
            tall = (2.6, 2.6, 3.4, 1.2)[k % 4]  # a parapet with bites out of it
            s.hull([(e * x, up(z, e) + y, z) for x in (half - 0.1, half + 2.4) for z in (a, b) for y in (-4.6, tall)], ROCKS[k % 3])
    shut = long * 0.48
    s.hull([(e * x, y, z) for e in (-1, 1) for x, y, z in ((half + 1.4, -8, -1), (half + 4, -8, shut + 5), (half + 1.4, 0.1, 4), (half + 1, up(shut) - 2.4, shut))], ROCKS[1])
    for z in (long * 0.72, long * 0.955):
        y = up(z)
        s.hull([(e * x, h_, z + q) for e in (-1, 1) for x, h_, q in ((half + 4, -8, -4.6), (half + 4, -8, 4.6), (half + 1, y - 2.4, -2.6), (half + 1, y - 2.4, 2.6))], ROCKS[2])
    return s


def banner_post():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.15, -3), (1.15, 0.4), (0.85, 0.6), (0.7, 1.5), (0.42, 1.8), (0.3, 2.1)], lambda i, k: (th.PLINTH, th.PLINTH, th.STONE_PALE, th.BRASS, 0x3E4250)[i], 8)
    th.pole(s, (0, 2, 0), (0, 13.6, 0), 0.24, 0x3E4250, 8, 0.17)
    th.pole(s, (-2.1, 12.5, 0.45), (2.1, 12.5, 0.45), 0.11, th.BRASS, 6)
    for x in (-2.1, 2.1):
        lathe(s, (x, 12.5, 0.45), [(0.03, -0.3), (0.2, 0), (0.03, 0.36)], th.BRASS, 6)
    lathe(s, (0, 13.6, 0), [(0.17, 0), (0.34, 0.24), (0.26, 0.5), (0.03, 1.5)], th.BRASS, 6)
    return s


def flag():
    """Hangs from y = 0, split into two tails."""
    s, w = Shape(), 2.9
    bend = (0, 0.35, 0.1, 0.45, 0.2)
    for k in range(4):
        a, b = -k * 3.1, -(k + 1) * 3.1
        for x0, x1, c in ((-w, -w + 0.6, GOLD), (-w + 0.6, w - 0.6, (INDIGO, shade(INDIGO, 1.12))[k % 2]), (w - 0.6, w, GOLD)):
            s.hull([(x, y, z + d) for x in (x0, x1) for y, z in ((a, bend[k]), (b, bend[k + 1])) for d in (0, 0.22)], c)
    for side in (-1, 1):
        s.hull([(side * x, y, z + d) for x, y, z in ((0.1, -12.4, 0.2), (w, -12.4, 0.2), (w * 0.8, -16.2, 0.5)) for d in (0, 0.22)], VIOLET)
    return s.add(star(2.0, (GOLD, PALE), 8, 0.35, 0.25, flat=False), (0, -5.4, 0.55))


def slot_gate():
    """Shuts the slot between two rows of houses: two leaning posts and a grille of spears, +Z faces out.
    3.2 wide: the slot is 3.4 between the deepest houses, and a post may not come through into a room."""
    s = Shape()
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y in ((1.05, -4), (1.55, -4), (1.05, 6.5), (1.55, 7.4)) for z in (-0.7, 0.7)], tone(th.PLINTH, 0.04))
        s.hull([(side * x, y, z) for x, y in ((0.95, 5.6), (1.6, 5.6), (0.95, 6.1), (1.6, 6.1)) for z in (-0.82, 0.82)], GOLD)
        s.hull([(side * 1.05, 6.4, -0.6), (side * 1.55, 6.4, -0.6), (side * 1.05, 6.4, 0.6), (side * 1.55, 6.4, 0.6), (side * 1.4, 7.8, -0.3), (side * 1.4, 7.8, 0.5), (side * 0.7, 10.4, 0.2)], th.STONE_PALE)
    s.box((0, 0.1, 0), (2.2, 0.9, 1.1), th.PLINTH)
    for k in range(3):
        x, high = (k - 1) * 0.58, 7.4 - 0.7 * abs(k - 1)
        s.box((x, (0.5 + high) / 2, 0), (0.2, high - 0.5, 0.2), 0x3E4250)
        s.hull([(x + a, high + b, c) for a, b, c in ((-0.24, 0, 0), (0.24, 0, 0), (0, 0, 0.16), (0, 0, -0.16), (0, 1.3, 0), (0, -0.3, 0))], GOLD)
    for y in (1.3, 5.4):
        s.box((0, y, 0), (2.2, 0.26, 0.34), 0x3E4250)
    return s.add(star(0.8, (GOLD, shade(GOLD, 0.8)), 8, 0.35, 0.2, flat=False), (0, 3.5, 0.2))


def pedestal(s, wide, deep, high=6.0):
    for y0, y1, grow, c in ((-7, 0.8, 0.9, DARK), (0.8, 1.6, 0.6, GOLD), (1.6, high - 1, 0, STONE), (high - 1, high, 0.5, PALE)):
        s.hull([(x * (wide / 2 + grow), y, z * (deep / 2 + grow - 0.9 * (abs(x) > 0.9))) for x in (-1, 1) for z in (-1, 1) for y in (y0, y1)]
               + [(x * (wide / 2 + grow - 0.9), y, z * (deep / 2 + grow)) for x in (-1, 1) for z in (-1, 1) for y in (y0, y1)], c)
    s.add(star(1.7, (GOLD, shade(GOLD, 0.8)), 8, 0.4, 0.3, flat=False), (0, high / 2 + 0.3, deep / 2))


def robe(s, base, color):
    lathe(s, (0, base, 0), [(3.9, 0), (3.5, 2), (2.7, 7), (2.05, 11), (2.5, 13.6), (2.7, 15), (1.1, 16.6), (0.7, 17.4)], lambda i, k: tone(color, 0.035) if k // 2 % 2 else shade(color, 0.88), 16, step=0.88)
    lathe(s, (0, base, 0), [(2.2, 10.4), (2.45, 10.8), (2.45, 11.4), (2.2, 11.8)], GOLD, 12)
    for x, w, back in ((-1.9, 1.5, 4.6), (0, 1.5, 5.6), (1.9, 1.5, 4.6)):  # the cloak
        s.hull([(x * k + a * w * k, base + y, z) for k, y, z in ((1.4, 0.1, -back), (1.4, 0.1, -back + 0.7), (0.9, 14.6, -1.5), (0.9, 14.6, -1.0), (1.05, 7, -back * 0.62)) for a in (-0.62, 0.62)], shade(INDIGO, 1.1 if x else 0.9))
    lathe(s, (0, base + 17.2, 0.25), [(0.6, 0), (1.05, 0.9), (1.25, 2.2), (1.0, 3.4), (0.4, 4.1)], PALE, 10)  # a head with no face


def limb(s, points, thick, color):
    for k, (a, b) in enumerate(zip(points, points[1:])):
        s.beam(a, b, thick * (1 - 0.18 * k), color, 6)


def ruler():
    """A lord of Fate leaning on a sword, a sun of blades behind an empty face."""
    s, b = Shape(), 6
    pedestal(s, 8.4, 8.4, b)
    robe(s, b, PALE)
    for side in (-1, 1):
        limb(s, [(side * 2.4, b + 14.6, 0), (side * 3.3, b + 11.2, 1.3), (side * 0.5, b + 9.6, 3.3)], 1.5, shade(PALE, 0.94))
        s.hull([(side * x, b + y, z) for x, y, z in ((1.4, 15.4, 1.2), (1.4, 15.4, -1.2), (3.2, 13.4, 1.2), (3.2, 13.4, -1.2), (1.6, 16.2, 0), (5.2, 17.6, -0.6))], GOLD)
    s.hull([(x, b + y, 3.6 + z) for x, y, z in ((-0.8, 8, 0), (0.8, 8, 0), (0, 8, 0.3), (0, 8, -0.3), (-0.65, 2, 0), (0.65, 2, 0), (0, 0.1, 0))], STONE)
    s.box((0, b + 8.4, 3.6), (4.4, 0.7, 0.8), GOLD).beam((0, b + 8.4, 3.6), (0, b + 11.6, 3.6), 0.6, INDIGO, 6).cylinder((0, b + 11.5, 3.6), 0.6, 0.8, GOLD, 6)
    s.add(star(4.8, (GOLD, shade(GOLD, 0.82)), 12, 0.5, 0.45, flat=False), (0, b + 19.6, -1.5))
    return s


def seer():
    """The other lord: horned, arms raised, with a ring held between the hands."""
    s, b = Shape(), 6
    pedestal(s, 8.4, 8.4, b)
    robe(s, b, shade(STONE, 1.06))
    for side in (-1, 1):
        limb(s, [(side * 2.3, b + 14.4, 0), (side * 4.6, b + 16.6, 1.2), (side * 4.3, b + 21.6, 1.8)], 1.5, shade(STONE, 1.0))
        s.hull([(side * x, b + y, z) for x, y, z in ((1.3, 15.3, 1.3), (1.3, 15.3, -1.3), (3.2, 13.6, 1.3), (3.2, 13.6, -1.3), (2.2, 16.2, 0))], GOLD)
        s.hull([(side * x, b + y, z) for x, y, z in ((3.6, 21.4, 1.2), (5, 21.4, 1.2), (4.3, 21.2, 2.5), (4.3, 23.6, 1.8))], PALE)
        limb(s, [(side * 0.8, b + 20.4, 0), (side * 1.9, b + 22.2, -0.5), (side * 1.7, b + 24.6, -0.9)], 0.75, GOLD)
    s.add(hoop(4.1, 0.55, 8, flat=False, sides=20), (0, b + 26.2, 1.8)).add(star(2.3, (GOLD, PALE), 8, 0.35, 0.4, flat=False), (0, b + 26.2, 1.6))
    return s


def beast():
    """Fate's hound: long, horned and winged, with a smooth plate where its face should be."""
    s, b = Shape(), 6
    pedestal(s, 7.4, 13, b)
    c = [tone(STONE, 0.05) for _ in range(6)]

    def lump(points, color):
        s.hull([(side * x, b + y, z) for x, y, z in points for side in (-1, 1)], color)
    lump([(1.9, 0.2, -5.4), (2.3, 2.6, -5.4), (2.2, 5, -3.6), (2.4, 0.3, -1.4), (2.2, 4.8, -1), (0.4, 6, -2.6), (0.4, 2.2, -6.2)], c[0])  # haunches
    lump([(1.7, 3.2, -2), (2.4, 5, 1.6), (2.1, 9.4, 2.8), (0.5, 8, -1.6), (0.5, 11, 2), (1.3, 4.6, 3.8), (0.5, 8.4, 4.4)], c[1])  # chest
    lump([(1.5, 9, 0.8), (1.4, 8.4, 3.8), (0.9, 14.4, 3), (0.8, 13.4, 5), (0.3, 15, 3)], c[2])  # neck
    lump([(1.2, 13.4, 3), (1.3, 14.6, 5), (0.9, 15.8, 3.4), (0.45, 12.6, 8.4), (0.4, 13.8, 8.2), (0.9, 12.4, 5)], c[3])  # head
    lump([(0.95, 14.5, 5.3), (0.5, 15.8, 4.2), (0.4, 13.7, 8.7), (0.6, 13.3, 8.6)], GOLD)
    for side in (-1, 1):
        limb(s, [(side * 1.7, b + 6, 2.8), (side * 1.9, b + 3, 3.4), (side * 1.9, b + 0.4, 3.6)], 1.7, c[4])
        s.hull([(side * x, b + y, z) for x in (1, 2.9) for y, z in ((0, 2.8), (0, 5.6), (1.2, 2.8), (0.7, 5.4))], c[5]).hull([(side * x, b + y, z) for x in (1.3, 3) for y, z in ((0, -4), (0, 0.6), (1.3, -4), (0.7, 0.4))], c[5])
        limb(s, [(side * 0.8, b + 15.2, 3.8), (side * 2, b + 17.6, 2.4), (side * 2.4, b + 20.6, 2.6), (side * 1.4, b + 23.2, 3.8)], 0.95, PALE)
        limb(s, [(side * 2, b + 17.6, 2.4), (side * 3.8, b + 19.4, 1.4)], 0.6, GOLD)
        for k in range(5):  # wings of separate blades
            y, z, x = 9.6 - k * 0.7, 0.6 - k * 0.8, 1.7
            tip = (5.6 + k * 0.5, 20.4 - k * 3.1, -4.4 - k * 1.1)
            s.hull([(side * (x + a), b + y + e, z + d) for a, e, d in ((0, 0.9, 0), (0, -0.9, -0.3), (0.5, 0, 0.4))] + [(side * ((x + tip[0]) / 2 + 0.7), b + (y + tip[1]) / 2 + e, (z + tip[2]) / 2 + d) for e, d in ((1.1, 0.3), (-1.0, -0.3))]
                   + [(side * tip[0], b + tip[1], tip[2])], (INDIGO, VIOLET, shade(INDIGO, 1.15), VIOLET, INDIGO)[k])
    limb(s, [(0, b + 1.4, -5.8), (1.2, b + 1, -7), (1.6, b + 3.6, -7.6), (0.4, b + 6.4, -7.4)], 1.0, c[0])
    s.hull([(0.4 + a, b + y, -7.4 + z) for a, y, z in ((-0.6, 6.2, 0), (0.6, 6.2, 0), (0, 6.2, 0.6), (0, 6.2, -0.6), (0, 9.4, 0.4))], GOLD)
    return s


def monument():
    """The parade ground's marker: a stone split by light, which the watch forms up on."""
    s = Shape()
    for k, (r, c) in enumerate(((7.9, DARK), (6.9, STONE), (5.9, PALE))):
        lathe(s, (0, 0, 0), [(r, -10 if k == 0 else k * 1.2 - 0.4), (r, k * 1.2 + 0.9), (r - 0.3, k * 1.2 + 1.2)], lambda i, n, c=c: tone(c, 0.05), 6)
    for side in (-1, 1):
        s.hull([(side * x + (0 if side > 0 else 0), y, z) for x, y, z in ((1.4, 3.6, 2.8), (1.4, 3.6, -2.8), (4.2, 3.6, 2), (4.2, 3.6, -2), (3, 15, 2.6), (3, 15, -2.6), (5, 14, 1.4), (5, 14, -1.4),
                                                                          (1.5, 27, 1.6), (1.5, 27, -1.6), (3.4, 25, 0.8), (3.4, 25, -0.8), (1.7, 34 if side > 0 else 30, 0))], DEEP if side > 0 else SLATE)
        for z in (-1, 1):
            s.hull([(side * x, y, z * d) for x, y, d in ((1.9, 6, 2.5), (3.8, 6, 2.3), (1.9, 7, 2.8), (3.8, 7, 2.6), (1.9, 6.5, 3.1), (3.8, 6.5, 2.8))], GOLD)
    return s


# ---------------------------------------------------------------- on the land's own surface
def lay(s, corners, top, color, down=0.8):
    """A thin stone whose corners follow the ground; it stands this high over it."""
    return s.hull([(x, ground(x, z) + h, z) for x, z in corners for h in (top, -down)], color)


def local(shape, at, y):
    """Laid shapes are made in world axes; this brings one to its own origin."""
    shape.verts = [(a - at[0], b - y, c - at[1]) for a, b, c in shape.verts]
    return shape


def edging(p, q, first, last, half=hill.ROAD_HALF):
    """Edge stones on both sides of one leg of the King's road, 0.3 high, so a cart rolls over them."""
    s, run = Shape(), float(np.hypot(*(q - p)))
    along, n = (q - p) / run, 0
    side = np.array([-along[1], along[0]])
    count = round(run / 5.4)
    for w in (-1, 1):
        for k in range(count):
            a = [p + along * run * (k + e) / count + side * w * half for e in (0.05, 0.95)]
            m = (a[0] + a[1]) / 2 + side * w * 0.7
            if hill.off_way(*m) < 0.3 or np.hypot(*(m - hill.GATE)) < 40 or not first <= k / count <= last:
                continue
            n += 1
            lay(s, [t + side * w * d for t in a for d in (0.1, 1.4)], 0.3, GOLD if k % 6 == 0 else tone(PALE, 0.06))
    return s


def compass():
    """The star in the plaza's paving: four broad rays, the first along the King's road, four lesser ones, and rings of small slabs.
    All of it is let into the floor: no higher than the paving round it, so nobody runs over a bump."""
    s, P = Shape(), hill.PLAZA
    base, start = math.atan2(*hill.UP), 20.6

    def at(a, r):
        return P[0] + math.sin(a) * r, P[1] + math.cos(a) * r
    for r, w, count, pick in ((23, 3.6, 40, (INDIGO, shade(INDIGO, 1.2))), (35.5, 1.1, 72, (GOLD,)), (38.2, 2.6, 72, (STONE, PALE, STONE, VIOLET)), (55.4, 2, 104, (PALE, STONE))):
        for k in range(count):  # the rings lie just under the rays
            t = [base + 2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            lay(s, [at(a, r + d) for a in t for d in (-w / 2, w / 2)], 0.19, tone(pick[k % len(pick)], 0.05))
    for k in range(8):
        far, wide, pair = (53, 7.4, (GOLD, shade(GOLD, 0.93))) if k % 2 == 0 else (44, 6, (VIOLET, INDIGO))
        a, cut = base + math.pi * k / 4, np.linspace(start, far, 7)
        for r0, r1 in zip(cut, cut[1:]):
            w0, w1 = (math.atan(wide * (far - r) / (far - start) / r) for r in (r0, r1))
            for side in (-1, 1):
                lay(s, [at(a, r0), at(a, r1), at(a + side * w0, r0)] + ([at(a + side * w1, r1)] if w1 > 0.002 else []), 0.23, pair[side > 0])
    for k in range(8):  # small stars between the rays
        a = base + math.pi * (k + 0.5) / 4
        lay(s, [at(a, 44), at(a, 51), at(a - 0.035, 47), at(a + 0.035, 47)], 0.21, INDIGO)
    return s


# ---------------------------------------------------------------- where things may stand
class City:
    """The planned houses, walls and roads, for keeping lamps and posts out of everyone's way."""

    def __init__(self):
        plan = ROOT / "assets/source/world/continent"
        self.plan = json.loads((plan / "wayhaven.json").read_text(encoding="utf-8"))
        roads = json.loads((plan / "places.json").read_text(encoding="utf-8"))["roads"].values()
        self.roads = np.array([(p[0] * 16, -p[1] * 16, r["width"] / 2) for r in roads for p in r["points"]])
        near = np.hypot(self.roads[:, 0] - hill.PLAZA[0], self.roads[:, 1] - hill.PLAZA[1]) < 900
        self.roads, self.used, self.lanes = self.roads[near], [], streets.lanes()
        g = next(g for g in self.plan["gates"] if g["name"] == "Upper gate")
        a = math.radians(g["yaw"])
        self.gate, self.through = np.array(g["at"]), np.array([math.sin(a), math.cos(a)])

    def part(self, wall, kind):
        return [w for w in self.plan[kind] if w["wall"] == wall]

    def free(self, p, r):
        """Room round p for something this wide: off every road, off every house, and before nobody's door or counter."""
        square = np.hypot(p[0] - hill.PLAZA[0], p[1] - hill.PLAZA[1]) < 58  # on the plaza only the ways into it stay clear
        off = self.kings(p) if square else hill.off_way(*p)
        if off < r + 0.8 or np.hypot(*(np.array(p) - GARDEN[0])) < GARDEN[1] + r:
            return False
        for a, b in self.lanes:
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            if np.hypot(*(p - a - t * (b - a))) < 9.5 + r + 0.2:
                return False
        t = np.clip((p - hill.STAIR) @ (hill.FORT - hill.STAIR) / ((hill.FORT - hill.STAIR) @ (hill.FORT - hill.STAIR)), 0, 1)
        if np.hypot(*(p - hill.STAIR - t * (hill.FORT - hill.STAIR))) < 26 + r:  # the grand stair up to the bridge fort
            return False
        q = np.array(p) - self.gate  # the sight line through the Upper gate stays open too
        if abs(q @ self.through) < 64 and abs(q[0] * self.through[1] - q[1] * self.through[0]) < 20 + r:
            return False
        for h in self.plan["rows"]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            shop, half, front = h["kind"] == "shop", h["wide"] / 2, z - h["deep"] / 2
            if abs(x) < half + r + 1 and abs(z) < h["deep"] / 2 + r + 2.6:
                return False
            if h["high"] - h["door"] > 0.4 and 0 < front < 4 + r + 2.4 * (h["high"] - h["door"]) and abs(x) < half + r:
                return False  # this one has steps down to the street
            if 0 < front < (CLEAR_FRONT + r if shop else 20) and abs(x) < (half + r if shop else 6.5 + r):
                return False
        blocks = [(w["at"], 9) for w in self.plan["walls"]] + [(w["at"], 14) for w in self.plan["towers"]]
        for g in self.plan["gates"]:
            a = math.radians(g["yaw"])
            blocks += [((g["at"][0] + math.cos(a) * d, g["at"][1] - math.sin(a) * d), 16) for d in (-34, 34)]
        return all(np.hypot(p[0] - q[0], p[1] - q[1]) > d + r for q, d in blocks) and all(np.hypot(p[0] - q[0], p[1] - q[1]) > d + r + 2 for q, d in self.used)

    @staticmethod
    def kings(p):
        """Distance past the edge of the King's road."""
        out = []
        for a, b, half in zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:], hill.KINGS_HALF):
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            out.append(np.hypot(*(p - a - t * (b - a))) - half)
        return min(out)

    def take(self, p, r):
        self.used.append((tuple(p), r))


def runs(pieces):
    """Wall pieces in unbroken runs, each piece with the height it stands at: never under its ground, never a big step from the next."""
    out = [[pieces[0]]]
    for a, b in zip(pieces, pieces[1:]):
        if np.hypot(a["at"][0] - b["at"][0], a["at"][1] - b["at"][1]) > 30:
            out.append([])
        out[-1].append(b)
    for run in out:
        for i, w in enumerate(run):
            w["y"] = max(o["high"] - RISE * abs(i - j) for j, o in enumerate(run))
    return out


def end_of(w, side):
    """The world point at one end of a wall piece: side -1 is its left, where the post stands."""
    a = math.radians(w["yaw"])
    return np.array([w["at"][0] + math.cos(a) * side * w["long"] / 2, w["at"][1] - math.sin(a) * side * w["long"] / 2])


# ---------------------------------------------------------------- the set
def main():
    kit, city, P = Set("city_wayhaven_walls"), City(), hill.PLAZA
    put = lambda mesh, at, yaw, y, **k: kit.place(mesh, at[0], at[1], yaw, y=y, **k)  # noqa: E731

    kit.grade = lambda c, name: th.inner(c, name) if name.startswith(INSIDE) else th.outer(c, name)
    # Shared by towers, gates, the monument and the plaza, at their own scales.
    kit.mesh("WL_CORE_GLOW", crystal(3, 13), solid=False, effect="Glow")
    kit.mesh("WL_EMBER_GLOW", crystal(3, 13), solid=False, effect="Glow")
    kit.mesh("WL_RING", hoop(10, 0.95, sides=24), solid=False)
    kit.mesh("WL_WHEEL", hoop(10, 0.85, 12, flat=False), solid=False, anim="Strike")

    # Both walls.
    for k, (long, mark) in enumerate(((LOW_LONG[0], True), (LOW_LONG[1], False), (LOW_LONG[2], True), (LOW_LONG[3], True), (LOW_LONG[2], False))):
        name = f"WL_LOW_{'ABCDE'[k]}"
        kit.mesh(name, low_horns(th.settle_(low_wall(long, mark)), -long / 2), smooth=38)
        kit.mesh(f"{name}_GLOW", barrier(long, mark), solid=False)
        kit.fit(name, f"{name}_GLOW")
    kit.mesh("WL_LOW_END", low_horns(low_end(), 0), smooth=38)
    for k, (long, watching) in enumerate(((HIGH_LONG[0], False), (HIGH_LONG[1], False), (HIGH_LONG[2], False), (HIGH_LONG[2], True))):
        name = f"WL_HIGH_{'ABCD'[k]}"
        kit.mesh(name, th.settle_(high_wall(long, watching)), smooth=38)
        kit.mesh(f"{name}_GLOW", high_light(long, watching), solid=False)
        kit.fit(name, f"{name}_GLOW")
    kit.mesh("WL_HIGH_END", high_end())

    def raise_wall(wall, lengths, foot, name):
        for run in runs(city.part(wall, "walls")):
            for n, w in enumerate(run):
                k = next(i for i, long in enumerate(lengths) if long >= w["long"])
                assert w["y"] - foot <= w["low"] - 6, (w, "its foot is too short")
                k += ((n % 4 == 2) if foot == HIGH_FOOT else 2 * (n % 2)) if k == 2 else 0  # the commonest length has two looks
                put(f"{name}_{'ABCDE'[k]}", w["at"], w["yaw"], w["y"])
            yield run
    low_runs = list(raise_wall("lower wall", LOW_LONG, LOW_FOOT, "WL_LOW"))
    high_runs = list(raise_wall("upper wall", HIGH_LONG, HIGH_FOOT, "WL_HIGH"))
    for run in low_runs:
        for w, side in ((run[0], 1), (run[0], -1), (run[-1], 1), (run[-1], -1)):
            e = end_of(w, side)
            if any(np.hypot(e[0] - g["at"][0], e[1] - g["at"][1]) < 60 for g in city.part("lower wall", "gates")):
                continue  # a gate's tower closes this one
            if sum(np.hypot(*(e - end_of(o, s))) < 3 for o in run for s in (-1, 1)) < 2 and side > 0:  # the end with no post of its own
                put("WL_LOW_END", e + (e - w["at"]) * 0.22, w["yaw"], w["y"])
    # The arms of the upper wall go on to the very edge of the chasm and end in a turret that hangs over it.
    first, last = high_runs[0][0], high_runs[-1][-1]
    for w in (first, last):
        near = min((end_of(w, s) for s in (-1, 1)), key=lambda e: np.hypot(*(e - hill.HILL)))
        way = (hill.HILL - near) / np.hypot(*(hill.HILL - near))
        put("WL_HIGH_B", near + way * 6.6, w["yaw"], w["y"])
        put("WL_HIGH_END", near + way * 12.4, w["yaw"], w["y"])
    corner = next(w for w in high_runs[-1] if abs(w["yaw"] - last["yaw"]) < 1)  # the one corner with no tower
    e = max((end_of(corner, s) for s in (-1, 1)), key=lambda e: np.hypot(*(e - hill.HILL)))
    put("WL_HIGH_END", e, corner["yaw"], corner["y"])

    for k, long in enumerate(HIGH_LONG):
        kit.mesh(f"WL_SCARP_{'ABC'[k]}", scarp(long))
    kit.mesh("WL_SCARP_TOWER", scarp_tower())
    for run in high_runs:
        for w in run:
            put(f"WL_SCARP_{'ABC'[next(i for i, long in enumerate(HIGH_LONG) if long >= w['long'])]}", w["at"], w["yaw"], w["y"])

    # Towers.
    kit.mesh("WL_LOW_TOWER", th.settle_(low_tower()), smooth=38)
    kit.mesh("WL_LOW_TOWER_GLOW", low_tower_light(), solid=False)
    kit.mesh("WL_LOW_TOWER_CAP", low_cap(), smooth=30, solid=False)
    kit.fit("WL_LOW_TOWER", "WL_LOW_TOWER_GLOW")
    kit.fit("WL_LOW_TOWER", "WL_EMBER_GLOW", (0, 60, 0), scale=1.05)
    kit.fit("WL_LOW_TOWER", "WL_RING", (0, 66, 0), scale=0.62)
    kit.fit("WL_LOW_TOWER", "WL_LOW_TOWER_CAP", (0, 75, 0))
    kit.mesh("WL_HIGH_TOWER", th.settle_(high_tower()), smooth=38)
    kit.mesh("WL_HIGH_TOWER_GLOW", high_tower_light(), solid=False)
    kit.mesh("WL_HIGH_TOWER_CAP", high_cap(), smooth=30, solid=False)
    kit.fit("WL_HIGH_TOWER", "WL_HIGH_TOWER_GLOW")
    kit.fit("WL_HIGH_TOWER", "WL_CORE_GLOW", (0, 82, 0), scale=1.35)
    kit.fit("WL_HIGH_TOWER", "WL_RING", (0, 84, 0), scale=0.92)
    kit.fit("WL_HIGH_TOWER", "WL_HIGH_TOWER_CAP", (0, 99, 0))
    for wall, name in (("lower wall", "WL_LOW_TOWER"), ("upper wall", "WL_HIGH_TOWER")):
        for t in city.part(wall, "towers"):
            near = min(city.part(wall, "walls"), key=lambda w: np.hypot(w["at"][0] - t["at"][0], w["at"][1] - t["at"][1]))
            put(name, t["at"], t["yaw"], max(t["y"], near["y"] - 1), scale=0.86 if wall == "upper wall" else 1)
            if wall == "upper wall":
                put("WL_SCARP_TOWER", t["at"], t["yaw"], max(t["y"], near["y"] - 1))

    # Gates. The road's way through lies between separate towers; what hangs over it starts at 25 studs or more.
    kit.mesh("WL_LOW_ARCH", low_arch(), smooth=30, solid=False)
    kit.mesh("WL_LOW_CURTAIN_GLOW", low_curtain(), solid=False)
    for g in city.part("lower wall", "gates"):
        a, y = math.radians(g["yaw"]), g["y"]
        for side in (-1, 1):
            put("WL_LOW_TOWER", (g["at"][0] + math.cos(a) * side * 32, g["at"][1] - math.sin(a) * side * 32), g["yaw"] + 45, y)
        put("WL_LOW_ARCH", g["at"], g["yaw"], y)
        put("WL_LOW_CURTAIN_GLOW", g["at"], g["yaw"], y)
    kit.mesh("WL_GATE_LEFT", high_arch(-1))
    kit.mesh("WL_GATE_RIGHT", high_arch(1))
    kit.mesh("WL_GATE_CURTAIN_GLOW", high_curtain(), solid=False, effect="Glow")
    kit.mesh("WL_KEYSTONE", keystone(), solid=False)
    kit.mesh("WL_KEYSTONE_GLOW", keystone_light(), solid=False)
    g = city.part("upper wall", "gates")[0]
    gate, a, gy = np.array(g["at"]), math.radians(g["yaw"]), g["y"]
    way, along = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    for side in (-1, 1):
        put("WL_HIGH_TOWER", gate + along * side * 33.5, g["yaw"], gy, scale=1.05)
        put("WL_SCARP_TOWER", gate + along * side * 33.5, g["yaw"], gy)
    for mesh in ("WL_GATE_LEFT", "WL_GATE_RIGHT", "WL_GATE_CURTAIN_GLOW"):
        put(mesh, gate, g["yaw"], gy + 4.5)  # the ground inside the gate is higher than under its middle
    for mesh in ("WL_KEYSTONE", "WL_KEYSTONE_GLOW"):
        put(mesh, gate + way * 11, g["yaw"], gy + 67.5)
    put("WL_WHEEL", gate + way * 14.4, g["yaw"], gy + 67.5, scale=1.7)  # clear of the keystone and both towers

    # The plaza.
    base = float(ground(*P))
    up = face(hill.UP)
    basin_ = pieces(kit, "WL_BASIN", th.settle_(basin()), smooth=38)
    fountain_water(kit)
    water.mesh(kit, "WL_POOL", pool(), smooth=30, effect="Water")
    water.mesh(kit, "WL_FALLS", smooth=70, effect="Fall", emit=(0, 9, 0))
    for mesh in (*basin_, "WL_POOL", "WL_FALLS"):
        put(mesh, P, up, base)
    heart = crystal(2.3, 11)
    heart.colors = [mix(c, 0x3E6F96, 0.55) for c in heart.colors]
    kit.mesh("WL_HEART_GLOW", heart, solid=False, effect="Glow")
    kit.mesh("WL_HALO", hoop(7.6, 0.42, 12, th.BRASS, sides=60), solid=False, anim="Grind", smooth=40)
    put("WL_HEART_GLOW", P, up, base + 31)
    put("WL_HALO", P, up, base + 30)
    kit.mesh("WL_FOUNTAIN_WHEEL", hoop(13.2, 1.12, 12, flat=False), solid=False)  # it stands in the falls, so it stands still
    put("WL_FOUNTAIN_WHEEL", P, up, base + 32)
    kit.mesh("WL_COMPASS", local(compass(), P, base), solid=False)
    put("WL_COMPASS", P, 0, base)
    kit.mesh("WL_PLANTER", planter())
    kit.mesh("WL_BLOSSOM", crown_leaves(), solid=False, anim="Foliage", pivot=(0.3, 6.4, 0.2))
    kit.fit("WL_PLANTER", "WL_BLOSSOM")
    kit.mesh("WL_BENCH", bench())

    kit.mesh("WL_LAMP", lamp())
    kit.mesh("WL_LAMP_GLOW", lamp(True), solid=False, effect="Lamp")
    kit.fit("WL_LAMP", "WL_LAMP_GLOW")
    kit.mesh("WL_BANNER_POST", banner_post())
    kit.mesh("WL_FLAG", flag(), solid=False, anim="Sway")
    kit.fit("WL_BANNER_POST", "WL_FLAG", (0, 12.4, 0.5), 0, 0.62)
    kit.mesh("WL_RULER", ruler())
    kit.mesh("WL_SEER", seer())
    kit.mesh("WL_BEAST", beast())
    kit.mesh("WL_MONUMENT", monument())

    def stand(mesh, p, r, yaw, deep=False):
        """Only where there is room, at the lowest ground under it; a piece with a deep foot stands nearer the highest."""
        if not city.free(p, r):
            return False
        city.take(p, r)
        under = [ground(p[0] + dx * r, p[1] + dz * r) for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        put(mesh, p, yaw, max(min(under), max(under) - 1.4) if deep else min(under))
        return True
    count = {}

    def tally(what, ok):
        count[what] = count.get(what, 0) + bool(ok)
        return ok
    ring = lambda r, deg: P + r * np.array([math.sin(math.radians(deg)), math.cos(math.radians(deg))])  # noqa: E731
    lamps = []

    def lamp_at(p, yaw, apart):
        if all(np.hypot(*(np.array(p) - q)) > apart for q in lamps) and stand("WL_LAMP", p, 1.3, yaw):
            lamps.append(np.array(p))
            return True
        return False
    # Between every two ways into the square stands one group, the same on both sides of its middle: a lamp, trees beside it, a seat before each tree.
    ways = sorted([(face(hill.UP) % 360, 34)] + [(face(a - P) % 360, 9.5) for a, _ in city.lanes])
    for (a, w0), (b, w1) in zip(ways, ways[1:] + [(ways[0][0] + 360, ways[0][1])]):
        a, b = a + math.degrees(math.asin((w0 + 4) / 55)), b - math.degrees(math.asin((w1 + 4) / 55))
        mid, room = (a + b) / 2, (b - a) / 2
        if room < 0:
            continue
        tally("plaza lamp", lamp_at(ring(57, mid), mid + 180, 12))
        for off in (9.5, 19, 28.5):
            both_ = [ring(56.5, mid + side * off) for side in (-1, 1)]
            if off + 2 < room and all(city.free(p, 3.6) for p in both_):
                seats = False
                for side, p in zip((-1, 1), both_):
                    tally("planter", stand("WL_PLANTER", p, 3.6, mid + side * off * 7))
                    if off != 19 and all(city.free(ring(45, mid + e * (off - 1.5)), 4.2) for e in ((-1, 1) if side < 0 else (1,))) and (side < 0 or seats):
                        seats = tally("bench", stand("WL_BENCH", ring(45, mid + side * (off - 1.5)), 4.2, mid + side * (off - 1.5) + 180))

    # The King's road: statues first, then lamps and banners, always one on each side.
    legs = list(zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:], hill.KINGS_HALF))

    def beside(step, off):
        for p, q, half in legs[:3] + legs[4:]:  # none beside the causeway
            run = float(np.hypot(*(q - p)))
            d = (q - p) / run
            for t in np.arange(step / 2, run, step):
                for w in (-1, 1):
                    n = np.array([-d[1], d[0]]) * w
                    yield p + d * t + n * (half + off), face(-n)
    statues, placed = ["WL_SEER", "WL_RULER", "WL_BEAST"], []
    for side in (-1, 1):  # two beasts keep the foot of the causeway
        d = -way
        for back_ in (2, -4, 8, -10):
            p = hill.FOOT - d * back_ + np.array([-d[1], d[0]]) * side * (hill.KINGS_HALF[2] + 10)
            if stand("WL_BEAST", p, 7, g["yaw"], deep=True):
                placed.append((p, g["yaw"]))
                tally("statue", True)
                break
    for p, yaw in beside(6, 7.6):
        if np.hypot(*(p - P)) > 74 and all(np.hypot(*(p - q)) > (84 if abs((yaw - w + 180) % 360 - 180) < 60 else 46) for q, w in placed) and stand(statues[len(placed) % 3], p, 6.4, yaw, deep=True):
            placed.append((p, yaw))
            tally("statue", True)
    posts = []
    for what, wish in (("road lamp", (74, 72, 76, 70, 78)), ("road lamp", (108, 106, 110, 104, 102)), ("road banner", (91, 90, 92, 89, 93, 88, 94, 86, 96))):
        r, off = (1.3, 2.4) if what == "road lamp" else (2.1, 3.2)
        for t in wish:
            two = [P + hill.UP * t + hill.SIDE * side * (hill.KINGS_HALF[1] + off) for side in (-1, 1)]
            if all(city.free(p, r) for p in two):
                for side, p in zip((-1, 1), two):
                    yaw = face(-hill.SIDE * side)
                    tally(what, lamp_at(p, yaw, 5) if what == "road lamp" else stand("WL_BANNER_POST", p, r, yaw))
                break
        else:
            print("NO ROOM for a pair:", what, flush=True)
    for p, yaw in beside(4, 3):
        if np.hypot(*(p - hill.HILL)) < 440 and all(np.hypot(*(p - q)) > 17 for q in posts):
            if len(posts) % 3 == 1:
                ok = tally("road banner", stand("WL_BANNER_POST", p, 2.1, yaw))
            else:
                ok = tally("road lamp", lamp_at(p, yaw, 17))
            if ok:
                posts.append(p)
    for k, leg, first, last in (("B", 1, 0.4, 1), ("C", 2, 0, 1), ("D", 5, 0, 0.93)):  # they begin where the avenue leaves the square
        p, q, half = legs[leg]
        kit.mesh(f"WL_EDGE_{k}", local(edging(p, q, first, last, half), P, base), solid=False)
    for k in "BCD":
        put(f"WL_EDGE_{k}", P, 0, base)

    # The Scar, and the one way over it.
    foot, head = hill.FOOT, gate - way * 1.5
    long, ahead = float(np.hypot(*(head - foot))), face(head - foot)
    y0 = float(ground(*foot))
    n_ = np.array([(head - foot)[1], -(head - foot)[0]]) / long
    line = lambda x: streets.surface(*(head + n_ * x)) + 0.1 - y0  # noqa: E731
    kit.mesh("WL_CAUSEWAY", causeway(long, line))
    kit.mesh("WL_CAUSEWAY_RIBS", causeway(long, line, True), smooth=38)
    for mesh in ("WL_CAUSEWAY", "WL_CAUSEWAY_RIBS"):
        put(mesh, foot, ahead, y0 + 0.1)
    for k in range(3):
        kit.mesh(f"WL_SHARD_{'ABC'[k]}", shard_(k))
    lie = np.random.default_rng(12)
    for n, angle in enumerate(np.linspace(-56, 56, 40)):
        p = hill.spot(hill.HILL, lie.uniform(472, 512), angle)
        if hill.scar(*p) > 6 and city.kings(p) > 12 and all(np.hypot(*(p - q)) > r + 17 for q, r in city.used) and count.get("shard", 0) < 14:
            tally("shard", stand(f"WL_SHARD_{'ABC'[n % 3]}", p, 6, float(lie.uniform(0, 360)), deep=True))

    # The parade ground: its marker, and banners round the edge.
    marker = hill.PARADE - hill.UP * 34
    low = float(ground(*marker))
    if np.hypot(*(marker - gate)) > 40:
        put("WL_MONUMENT", marker, up, low)
        put("WL_CORE_GLOW", marker, up, low + 14)
        put("WL_RING", marker, up, low + 21, scale=0.8)
        city.take(marker, 10)
    for u in (-1, 1):
        for a in np.linspace(-1, 1, 6):
            tally("parade banner", stand("WL_BANNER_POST", hill.PARADE + hill.SIDE * a * (hill.PARADE_HALF[0] - 1) + hill.UP * u * (hill.PARADE_HALF[1] + 3), 2.1, face(-hill.UP * u)))

    # The slots between two rows are shut at both ends.
    kit.mesh("WL_SLOT_GATE", th.settle_(slot_gate()))
    kit.mesh("WL_HIGH_SLOT_GATE", th.settle_(slot_gate()))
    for p, out, upper in streets.slots():
        put("WL_HIGH_SLOT_GATE" if upper else "WL_SLOT_GATE", p, face(out), min(ground(*(p + d * np.array((out[1], -out[0])))) for d in (-1.4, 0, 1.4)))
        tally("slot gate", True)

    # Lanes to the gates and the ring road: a lamp on this side, then one on that, never in the mouth of a street.
    for way_, half, gap, begin in [([P, a], 9.5, 27, 100) for a, _ in city.lanes] + [(hill.RING_ROAD, 10, 34, 0)]:
        side, since, gone = 1, gap - 12, 0
        for p0, p1 in zip(way_[:-1], way_[1:]):
            run = float(np.hypot(*(p1 - p0)))
            d = (p1 - p0) / run
            for t in np.arange(0, run, 2.0):
                since, gone = since + 2, gone + 2
                n = np.array((-d[1], d[0])) * side
                p = p0 + d * t + n * (half + 2.4)
                if since < gap or gone < begin or streets.paved(np.array([p + n * 3]))[0] > 1.5:
                    continue
                if tally("lane lamp", lamp_at(p, face(-n), 24 if begin else 44)):
                    side, since = -side, 0

    # Street lamps: at the line between two houses, a little out from their fronts, facing the street.
    spots = []
    for h, side, ahead in [(h, side, ahead) for ahead in (5.4, 8.2, 11) for h in city.plan["rows"] for side in (-1, 1)]:
        off = turn((side * (h["wide"] / 2 + 0.2), 0, h["deep"] / 2 + ahead), h["yaw"])
        spots.append((np.array(h["at"]) + off[[0, 2]], h["yaw"]))
    for p, yaw in spots:
        tally("street lamp", lamp_at(p, yaw, 52))
    print("STANDING", count, flush=True)
    kit.free(*kit.meshes)  # walls and gates stand at heights worked out above, the rest at the lowest ground under them

    views(kit, gate, way, along, gy)
    kit.finish()


def views(kit, gate, way, along, gy):
    P = hill.PLAZA
    eye_ = lambda p, up=5.5: (p[0], float(ground(*p)) + up, p[1])  # noqa: E731
    ring_way = lambda deg: np.array([math.sin(math.radians(deg)), math.cos(math.radians(deg))])  # noqa: E731
    g = np.array([-814.66, 884.19])
    out = np.array([math.sin(math.radians(-79.59)), math.cos(math.radians(-79.59))])
    kit.view("low_gate", eye_(g + out * 66 + np.array([out[1], -out[0]]) * 9), (g[0], 284, g[1]))
    kit.view("low_wall", eye_(np.array([-915, 745]), 7), (-855, 250, 790))
    kit.view("high_gate", eye_(gate + way * 78 - along * 12), (gate[0], gy + 40, gate[1]))
    kit.view("high_wall", eye_(np.array([-524, 1075]), 7), (-462, 284, 1106))
    kit.view("chasm", (-318, 330, 1452), (-345, 285, 1372))
    kit.view("arm", (15, 296, 960), (72, 288, 960))
    kit.view("plaza", eye_(P + ring_way(-77) * 60), (P[0], 276, P[1]))
    kit.view("statue", eye_(gate - way * 26 - along * 2, 7), (-255, gy + 22, 974))
    kit.view("ruler", eye_(np.array([-395, 912]), 6), (-395, 274, 880))
    kit.view("bench", eye_(P + ring_way(-40) * 30, 7), (P[0] - 8, 264, P[1] + 60))
    kit.view("plaza_above", (P[0] - 60, 330, P[1] - 50), (P[0], 266, P[1]))
    kit.view("road", eye_(P + hill.UP * 88 - hill.SIDE * 2), (gate[0], gy + 26, gate[1]))
    kit.view("parade", eye_(hill.PARADE + hill.SIDE * 66 + hill.UP * 18, 8), (hill.PARADE[0], 276, hill.PARADE[1] - 26))
    kit.view("city", (-990, 560, 470), (-440, 260, 860))


if __name__ == "__main__":
    main()
