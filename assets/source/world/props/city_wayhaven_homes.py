"""Where Wayhaven's people live: the homes of the lower city, its guard houses and its shrines of Fate.

Homes stand joined in curved rows, drawn with townhouse.py at the size of a 5-stud player. Nine designs share two widths (26 and 32), each in two
colourings, and are scaled by a few hundredths to the width each lot has, so that a street has no two neighbours alike. The twelve nearest the plaza and
the guard houses can be entered: the same houses with a hollow ground floor and a room someone uses.

A house faces +Z; local Y = 0 is its floor. The floor stands just over the highest ground along its front, steps run down from the door into the ground
wherever the street lies, and a dark footing goes far below. Where things stand comes from continent/wayhaven.json (tools/build_world_plan.py). What is
strange here is quiet: a bay with nothing under it, a floor that came loose and stayed, chimney tops that hover.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import castle_hill as hill  # prop_tools puts the continent folder on the path
import townhouse as th
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, STONE, VIOLET, crystal, hoop, horn, tone
from fittings import (BRASS, OAK, OAK_DARK, arch_line, barrel, basket, bed, block, candle, chair, chest, crate, helmet, lantern,
                      loaf, logs, mug, pieces, plate, put, rug, sack, shield, shelves, stool, sword, table, things, tree_of, turned, workbench)
from city_wayhaven_streets import PLAN, STONE_UP as PAVING, surface
from sculpt_tools import mix
from town_wayhaven import lathe, shade, star
from townhouse import B, BROAD, F, GROUND, INDIGOS, NARROW, SEAS, UPPER, VIOLETS, House
from townhouse import town as look

MIST, CLOTH, BLOOM = 0xC3C9E0, 0xB65C78, 0xB06FB4
ZF = 10.4  # front wall of a shrine
WALL, SHRINE = 1.3, 16.9
RISE, RUN = 1.15, 1.5  # a shrine's steps are broad and slow
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- the shrines of Fate, larger than life on purpose
class Front:
    """A wall line seen from outside, given left to right as (x, z). u runs along it from 0 at x = 0; q is the distance out."""

    def __init__(self, pts):
        self.p = np.array(pts, float)
        d = np.diff(self.p, axis=0)
        long = np.hypot(*d.T)
        self.n = np.array([-d[:, 1], d[:, 0]]).T / long[:, None]
        self.u = np.concatenate([[0], np.cumsum(long)])
        x = self.p[:, 0]
        k = next((k for k in range(len(d)) if x[k] <= 0 < x[k + 1]), None)
        self.u -= self.u[-1] / 2 if k is None else self.u[k] - x[k] * long[k] / d[k, 0]
        self.a, self.b = self.u[0], self.u[-1]

    def seg(self, u):
        return int(np.clip(np.searchsorted(self.u, u, "right") - 1, 0, len(self.n) - 1))

    def at(self, u, q=0.0):
        k = self.seg(u)
        for j in (k, k + 1):  # at a bend, both sides meet on the same line
            if 0 < j < len(self.n) and abs(u - self.u[j]) < 1e-6:
                m = self.n[j - 1] + self.n[j]
                return self.p[j] + m * 2 / (m @ m) * q
        t = (u - self.u[k]) / (self.u[k + 1] - self.u[k])
        return self.p[k] + (self.p[k + 1] - self.p[k]) * t + self.n[k] * q

    def yaw(self, u):
        return math.degrees(math.atan2(*self.n[self.seg(u)]))

    def block(self, s, u0, u1, y0, y1, q0, q1, color, slope=0.0):
        """A piece of wall from u0 to u1. slope moves the top of its outer face out."""
        cuts = [u0, *[u for u in self.u[1:-1] if u0 + 0.05 < u < u1 - 0.05], u1]
        for a, b in zip(cuts, cuts[1:]):
            pts = []
            for u in (a, b):
                for y, q in ((y0, q0), (y1, q0), (y0, q1), (y1, q1 + slope)):
                    x, z = self.at(u, q)
                    pts.append((x, y, z))
            s.hull(pts, color)
        return s

    def stone(self, s, u0, u1, y0, y1, q, color):
        """A block whose back and top are left out: nobody sees them, and a street has thousands."""
        cuts = [u0, *[u for u in self.u[1:-1] if u0 + 0.05 < u < u1 - 0.05], u1]
        for a, b in zip(cuts, cuts[1:]):
            pts = [(x, y, z) for x, z, y in ((*self.at(u, v), y) for u in (a, b) for y in (y0, y1) for v in (-0.2, q))]
            s.poly(pts, [(1, 5, 7, 3), (0, 1, 3, 2), (5, 4, 6, 7), (0, 4, 5, 1)], color)

    def line(self, s, y0, y1, q0, q1, color, slope=0.0, a=None, b=None):
        a, b = self.a if a is None else a, self.b if b is None else b
        if q0 < -0.6:  # stands free, or is seen from behind
            return self.block(s, a, b, y0, y1, q0, q1, color, slope)
        cuts = [a, *[u for u in self.u[1:-1] if a + 0.05 < u < b - 0.05], b]  # a moulding on a wall needs no back
        pts = [(x, y, z) for u in cuts for y, q in ((y0, q0), (y1, q0), (y0, q1), (y1, q1 + slope)) for x, z in (self.at(u, q),)]
        faces = [f for k in range(0, 4 * len(cuts) - 4, 4) for f in ((k + 2, k + 6, k + 7, k + 3), (k + 3, k + 7, k + 5, k + 1), (k, k + 4, k + 6, k + 2))]
        end = len(pts) - 4
        return s.poly(pts, [*faces, (0, 2, 3, 1), (end + 2, end, end + 1, end + 3)], color)

    def put(self, s, one, u, y=0.0, q=0.0):
        x, z = self.at(u, q)
        return s.add(one, (x, y, z), self.yaw(u))

    def stones(self, s, y0, y1, rows, holes, color, size=6.2, proud=0.3, spread=0.06, a=None, b=None):
        """Uneven blocks standing a little out of the wall, leaving the holes (u0, u1, y0, y1) free."""
        a, b, high = self.a if a is None else a, self.b if b is None else b, (y1 - y0) / rows
        for r in range(rows):
            low, top, free = y0 + r * high + 0.09, y0 + (r + 1) * high - 0.09, [(a, b)]
            for h0, h1, g0, g1 in holes:
                if g0 < top and g1 > low:
                    free = [p for f0, f1 in free for p in ((f0, min(f1, h0)), (max(f0, h1), f1)) if p[1] - p[0] > 0.9]
            for f0, f1 in free:
                n = max(1, round((f1 - f0) / size + rng.uniform(-0.35, 0.35)))
                cuts = np.linspace(f0, f1, n + 1)
                cuts[1:-1] += rng.uniform(-0.16, 0.16, n - 1) * size
                for c0, c1 in zip(cuts, cuts[1:]):
                    self.stone(s, c0 + 0.09, c1 - 0.09, low, top, proud + rng.uniform(-0.1, 0.12), tone(color, spread))


def flight(s, x, z, wide, count, color=PALE, rise=RISE):
    """Steps going down and out from z, the first a riser below y = 0."""
    for k in range(1, count + 1):
        s.box((x, -rise * k - 3, z + RUN * (k - 0.5)), (wide, 6, RUN + 0.04), tone(color, 0.03))
    run, drop = (count + 1) * RUN, (count + 1) * rise
    for side in (-1, 1):
        s.hull([(x + side * (wide / 2 + a), y, z + b) for a in (0, 1.2) for y, b in ((0.8, -0.4), (-7, -0.4), (0.8 - drop, run), (-7 - drop, run))], tone(STONE, 0.05))
        s.hull([(x + side * (wide / 2 + a), y, z + b) for a in (-0.15, 1.4) for y, b in ((1.2, -0.6), (0.8, -0.6), (1.2 - drop, run + 0.1), (0.8 - drop, run + 0.1))], GOLD)
    return s


def footing(s, front, back, down=-22):
    """Dark stone from the floor down into the hill, with courses that show where the ground falls away."""
    base = [(*front.at(u, 0.45), y) for u in front.u for y in (down, -0.35)] + [(x, z, y) for x, z in back for y in (down, -0.35)]
    s.hull([(x, y, z) for x, z, y in base], DARK)
    front.stones(s, -8.6, -0.6, 2, [], shade(DARK, 1.12), 8.5, 0.95, 0.1)
    front.line(s, -9.6, -8.7, 0, 1.2, STONE)


def eaves(half, half_back, front=13.5, back=-12.9, bow=0.0):
    """Outline of a roof, front left to right and round the back."""
    f = [(half * k, front - bow * abs(k) ** 1.6) for k in (-1, -0.82, -0.45, 0, 0.45, 0.82, 1)]
    mid = (half + half_back) / 2
    return f + [(mid, 0), (half_back, back), (half_back * 0.4, back), (-half_back * 0.4, back), (-half_back, back), (-mid, 0)]


def crown(outline, high, ridge, color, courses=3, lift=2.0, centre=(0, 0), swoop=0.35, tips=True):
    """A roof in overlapping courses that hangs with its rim at y = 0: flat at the eave and steeper as it rises, corners turned
    up. ridge is how much of its width and depth is left at the top."""
    s, o, c = Shape(), np.array(outline, float), np.array(centre, float)
    n, reach = len(o), np.abs(o - c).max(0)
    corner = (np.abs(o - c) / reach).prod(1) ** 3 * lift
    rings = [(0.0, 1, 0, 1), (0.0, 1, 0.75, 1)]  # course, size, height, corner lift
    paint = [GOLD]
    for k in range(courses):
        a, b = k / courses, (k + 1) / courses
        up = lambda t: 0.75 + (high - 0.75) * (swoop * t + (1 - swoop) * t ** 2.1)  # noqa: E731
        rings.append((b, 0, up(b), 1 - b))
        paint.append(color[k % 2])
        if k < courses - 1:
            rings.append((b - 0.035, 0, up(b) + 0.42, 1 - b))
            paint.append(shade(color[(k + 1) % 2], 1.22))
    pts, faces, cols = [], [], []
    for t, size, y, rise in rings:
        keep = np.array([1 - t * (1 - r) for r in ridge]) if size == 0 or t else np.array([size, size])
        for p, up_ in zip(o, corner):
            q = c + (p - c) * keep
            pts.append((q[0], y + up_ * max(rise, 0) ** 2, q[1]))
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
            t = tone(paint[i], 0.05) if i else paint[i]
            cols += [t, shade(t, 0.97)]
    for i, up_ in ((0, False), (len(rings) - 1, True)):
        ring = np.array(pts[i * n:(i + 1) * n])
        pts.append((c[0], ring[:, 1].mean() + (0 if up_ else 0.5), c[1]))
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, len(pts) - 1) if up_ else (b, a, len(pts) - 1))
            cols.append(GOLD if up_ else DARK)
    s.poly(pts, faces, cols)
    if tips:  # the crest: a gold spine whose ends rear up
        along_x = ridge[0] * reach[0] >= ridge[1] * reach[1]
        half = max(ridge[0] * reach[0], ridge[1] * reach[1])
        one = Shape()
        if half > 1.5:
            one.hull([(x, high + y, z) for x, y, z in ((-half - 0.4, -0.5, 0.6), (half + 0.4, -0.5, 0.6), (-half - 0.4, -0.5, -0.6), (half + 0.4, -0.5, -0.6), (-half, 0.7, 0), (half, 0.7, 0))], GOLD)
            for side in (-1, 1):
                one.hull([(side * (half + x), high + y, z) for x, y, z in ((-1.6, 0, 0.4), (-1.6, 0, -0.4), (0.3, -0.4, 0.5), (0.3, -0.4, -0.5), (0.9, 2.2, 0.25), (0.9, 2.2, -0.25), (-0.2, 1.9, 0))], PALE)
                one.hull([(side * (half + x), high + y, z) for x, y, z in ((0.9, 2.1, 0.25), (0.9, 2.1, -0.25), (-0.1, 1.9, 0), (0.6, 4.4, 0))], GOLD)
        else:
            one.cylinder((0, high - 0.4, 0), 1.0, 0.7, GOLD, 6).cylinder((0, high + 0.3, 0), 0.45, 4.6, PALE, 5, top=0)
        s.add(one, (c[0], 0, c[1]), 0 if along_x else 90)
    return s


def straight(half):
    return Front([(-half, ZF), (half, ZF)])


def shrine_floor():
    s, front = Shape(), straight(SHRINE)
    footing(s, front, [(15, -12), (-15, -12)])
    for r, (a, b, count) in enumerate(((0.1, 3.4, 6), (3.4, 6.8, 12), (6.8, 10, 18))):  # rings of slabs round the bowl
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            s.hull([(math.sin(q) * v, y, math.cos(q) * v - 1) for q in t for v in (a + 0.08, b - 0.08) for y in (-0.4, 0)], tone((VIOLET, PALE, STONE)[r], 0.06))
    for side in (-1, 1):
        s.box((side * 12.4, -0.25, -1), (4.6, 0.42, 21), tone(PALE, 0.03))
        s.box((side * 12.4, 1.1, -3.6), (2.6, 0.5, 9), PALE).box((side * 12.4, 0.5, -3.6), (1.6, 0.9, 7.6), INDIGO)  # a bench along each wall
    s.box((0, -4, ZF + 0.6), (25, 8.05, 2), PALE)
    return s


def shrine_steps(kit, name, r, floor, put_):
    """The way up to a shrine, as long as its street asks for."""
    down = way_to_street(r, floor, 0, ZF + 1.6, 1, 1.0, (RISE, RUN), 9)
    way = th.way_down(kit, name, down, lambda n, rise: put(Shape(), flight(Shape(), 0, 0, 22, n, rise=rise), (0, rise, 0)))
    if way:
        put_(way[0], r, floor, at=(0, way[1], ZF + 1.6))


def shrine_side(side):
    """A side wall and the great horn at its front, which leans in over the way in."""
    s = Shape()
    flank = Front([(-15, -12), (-SHRINE, ZF)]) if side < 0 else Front([(SHRINE, ZF), (15, -12)])
    flank.block(s, flank.a, flank.b, -0.38, 21, -1.4, 0, shade(MIST, 0.94))
    flank.stones(s, 1, 19.6, 4, [], MIST, 8, 0.14, 0.05)
    inside = Front(flank.p[::-1])  # the same wall seen from the room
    inside.stones(s, 1, 19.6, 4, [], PALE, 7, 1.55, 0.05, inside.a + 1, inside.b - 1)  # its own face lies 1.4 in from the line
    flank.line(s, 19.6, 21.1, -1.7, 0.2, GOLD)
    for z, k in ((ZF + 0.4, 1), (-9.6, 0.8)):
        one = Shape()
        horn(one, 0, [(-14, 16.9, 4), (0.4, 16.7, 3.8), (12, 16.5, 3), (19, 16, 3.2), (24, 14.2, 3.4), (28.5, 10.6, 2.6), (32, 6.4, 1)], 3.2 * k, PALE, radius=0, turn=0)
        s.add(one, (0, 0, z), 90 * side)
    for y in (6, 13):
        s.box((side * 15.4, y, ZF + 1.6), (3.2, 0.6, 1.4), GOLD)
    return s


def shrine_back():
    s, wall = Shape(), Front([(15, -11.9), (-15, -11.9)])
    wall.line(s, -0.37, 20.9, -1.3, 0, shade(MIST, 0.94))
    front = Front([(-13.4, -10.6), (13.4, -10.6)])
    front.stones(s, 0.4, 19.4, 5, [(-6.6, 6.6, 2, 20)], PALE, 6, 0.2)
    for r, c, z in ((7, INDIGO, 0.5), (6, VIOLET, 0.8)):
        s.hull([(math.sin(t) * r, 11.4 + math.cos(t) * r, -10.6 + d) for t in np.radians(np.arange(0, 360, 30)) for d in (-0.1, z)], c)
    for side in (-1, 1):
        s.box((side * 8, 9.4, -10), (1.4, 18.6, 1.6), PALE).box((side * 8, 0.8, -9.9), (2, 1.6, 2.2), INDIGO).box((side * 8, 18.4, -9.9), (2, 0.8, 2.2), GOLD)
    return s


def shrine_outside():
    """The shrine's back as the street behind it sees it: laid stone, two half pillars and the same star, cut in the wall."""
    one, e = Shape(), 14.7
    th.stones(one, (-e, e), (-9.5, -0.4), 0.1, shade(th.PLINTH, 0.8), 1.8, 3.6)
    th.course(one, -e, e, -0.4, 1.2, 0, 0.5, th.PLINTH, 3.4)
    th.stones(one, (-e, e), (0.8, 18.8), 0, MIST, 1.8, 3.4, holes=[(-6.6, 6.6, 3.4, 16.6)], mossy=th.MOSS)
    th.plaster(one, (-6.6, 6.6), (3.4, 16.6), 0.02, shade(MIST, 0.94), 3)
    for r, c, z in ((6.4, PALE, 0.4), (5.5, VIOLET, 0.55)):
        th.tablet(one, [(math.sin(t) * r, 10 + math.cos(t) * r) for t in np.arange(20)[::-1] * math.pi / 10], 0, z, c, 0.12)
    one.add(star(4.6, (GOLD, shade(GOLD, 0.8)), 8, 0.42, 0.25, flat=False), (0, 10, 0.55))
    for x in (-10.6, 10.6):
        th.slip(one, x - 1, x + 1, 0.8, 18.8, 0, 0.7, PALE, 0.12)
        th.slip(one, x - 1.4, x + 1.4, 0.8, 2.4, 0, 1.0, INDIGO, 0.12), th.slip(one, x - 1.4, x + 1.4, 17.8, 18.8, 0, 1.0, GOLD, 0.12)
    th.course(one, -e, e, 18.8, 1.0, 0, 0.7, PALE, 3.2, gold=GOLD)
    return put(Shape(), one, (0, 0, -11.93), 180)


def shrine_light():
    g = Shape()
    for side in (-1, 1):
        for k in range(3):
            g.add(crystal(0.6, 2.4), (side * 14.2, 3.2, -8 + k * 5))
    for k in range(8):  # rays behind the symbol
        t = 2 * math.pi * (k + 0.5) / 8
        w = 0.11
        g.hull([(math.sin(a) * r, 11.4 + math.cos(a) * r, z) for a, r in ((t - w, 2), (t + w, 2), (t, 5.6)) for z in (-9.9, -9.6)], LIGHT)
    for x in (-14, 14):  # the band the roof rides on runs along the walls only
        g.box((x, 22, -0.5), (0.8, 1.4, 19), LIGHT)
    return g.box((0, 22, -10.4), (27, 1.4, 0.8), LIGHT)


def bowl():
    s = Shape()
    lathe(s, (0, 0, 0), [(2.6, 0), (2.6, 0.7), (1.1, 1), (0.8, 2.6), (1.4, 3), (3, 4.1), (3.1, 4.5), (2.6, 4.4), (0.6, 3.6)], lambda i, k: (INDIGO, GOLD, PALE, PALE, GOLD, PALE, GOLD, DARK)[i], 10)
    for k, c in enumerate((CLOTH, PALE, BLOOM, VIOLET)):  # what people leave
        s.rock((math.sin(k * 1.6) * 1.7, 4.4, math.cos(k * 1.6) * 1.7), (0.9, 0.7, 0.9), c, k, 7)
    return s


def symbol():
    """The compass of Fate, two-sided, so it can turn."""
    s = Shape()
    for yaw in (0, 180):
        s.add(star(4.4, (GOLD, PALE), 8, 0.4, 0.5, flat=False), (0, 0, 0), yaw)
        s.add(star(2.6, (VIOLET, INDIGO), 4, 0.32, 0.9, 45, flat=False), (0, 0, 0), yaw)
    return s


def blade(s, at, points, wide, color, tip, yaw=0, bare=2):
    """The castle's horn() at half the triangles: one skin from foot to tip, without a back until the last `bare` lengths, where it
    leaves the wall. points are (y, outwards, depth)."""
    n, pts, faces, cols = len(points), [], [], []
    for k, (y, q, d) in enumerate(points):
        w = wide * (1 - 0.8 * (k / (n - 1)) ** 2) / 2
        pts += [(-w, y, q - d), (-w, y, q), (w, y, q), (w, y, q - d)]
        if k:
            i = 4 * k - 4
            sides_ = [(i + j, i + (j + 1) % 4, i + (j + 1) % 4 + 4, i + j + 4) for j in range(4 if k >= n - bare else 3)]
            faces += sides_
            cols += [tip if k == n - 1 else tone(color, 0.03)] * len(sides_)
    i = len(pts) - 4
    return s.add(Shape().poly(pts, [*faces, (i, i + 1, i + 2, i + 3)], [*cols, tip]), at, yaw)


# ---------------------------------------------------------------- the houses
def gable_home(k, plan=None):
    """Its gable faces the street, and the floors above lean out."""
    h = House(NARROW, k, (GROUND, UPPER), plan)
    h.footing()
    h.low(-6.6, [(5.2, 5.4, 4.0, 1.7, True)])
    front = F + 1.3
    h.jetty(h.y[1], front)
    h.high(1, [(-6.6, 3.2, 4.2, 0, True, True), (6.6, 3.2, 4.2, 0, True, True), (0, 3.0, 4.2, 1.2, False, False)], front)
    y, top = h.y[2], h.y[2] + 13.4
    edge = th.gable_front(h.skin, h.body, (-h.edge, h.edge), front, B, y, top, k, 0.5)
    th.plaster(h.skin, (-h.half, h.half), (y, y + 0.2), front + 0.03, k["wall"], 2.6, edge)
    th.window(h.skin, h.glow, h.green, 0, y + 1.6, 4.4, 3.4, front, k, 2.0, (2, 2), box=True)
    h.band(y + 0.5, front, 0.4)
    th.chimney(h.skin, h.glow, 7.2, -5.5, y + 2, 9.5, k)
    th.climber(h.green, 11.4, -0.5, F + 0.4, 13, 1.6)
    return h


def dormer_home(k, plan=None):
    """A ridge along the street, two dormers, and a balcony over a door in the middle."""
    h = House(NARROW, k, (GROUND, UPPER), plan)
    h.footing()
    h.low(0, [(-7.6, 3.6, 4.0, 1.2, True), (7.6, 3.6, 4.0, 1.2, True)])
    h.band(h.y[1] + 0.05)
    y = h.y[1]
    h.high(1, [(-8, 3.0, 4.4, 0, False, True), (8, 3.0, 4.4, 0, False, True)])
    th.glass(h.glow, 0, y + 0.3, 4.4, 6.0, 1.4, F + 0.08, grid=(2, 3))
    th.bars(h.skin, 0, y + 0.3, 4.4, 6.0, 1.4, F + 0.06, k["frame"], (2, 3))
    th.surround(h.skin, 0, y + 0.3, 4.4, 6.0, 1.4, F, k["stone"], k["key"])
    th.balcony(h.skin, h.green, h.body, 0, y, F, 9.4, 2.5, k)
    y, top = h.y[2], h.y[2] + 11
    h.band(y, proud=0.6)
    f = th.gable_side(h.skin, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, top, k)
    th.eaves(h.skin, f(0, 0), f(1, 0), k, 0.96, h.y[2] - 1)
    for x in (-6.2, 6.2):
        th.dormer(h.skin, h.glow, h.body, x, y + 1.4, F - 1.2, 0, 4.8, 4.6, k)
    th.chimney(h.skin, h.glow, -10.2, -3, y + 5, 8.5, k)
    return h


def turret_home(k, plan=None):
    """A round tower stands in its corner. Its cap has come apart, and the pieces go on turning."""
    h = House(NARROW, k, (GROUND, UPPER), plan)
    h.footing()
    h.low(-5.2, [(-10.6, 1.7, 4.0, 0.9, False), (1.6, 3.2, 4.0, 1.2, True)])
    h.band(h.y[1] + 0.05)
    h.high(1, [(-8.4, 3.0, 4.4, 1.1, True, False), (-1.6, 3.0, 4.4, 1.1, True, False)])
    y, top = h.y[2], h.y[2] + 11
    h.band(y, proud=0.6)
    f = th.gable_side(h.skin, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, top, k)
    th.eaves(h.skin, f(0, 0), f(0.62, 0), k, 0.04, h.y[2] - 1)
    th.round_tower(h, (8.0, F - 2.6), 4.55, y + 7.2, 12.5, apart=True)
    th.chimney(h.skin, h.glow, -8.5, -4, y + 5, 7.5, k)
    return h


def oriel_home(k, plan=None):
    """Three floors and a roof with four slopes. Its bay drifted off the wall; the family still sits in it."""
    h = House(NARROW, k, (GROUND, UPPER, UPPER - 1), plan)
    h.footing()
    h.low(-7.4, [(4.6, 3.4, 4.0, 1.2, True), (-1.2, 1.7, 4.0, 0.9, False)])
    h.band(h.y[1] + 0.05)
    h.high(1, [(-7.4, 3.0, 4.4, 1.1, True, False)])
    h.high(2, [(-7.4, 3.0, 3.9, 0, False, True), (-1.6, 2.2, 3.9, 0, False, False)])
    h.band(h.y[2] + 0.05, proud=0.34, high=0.55)
    for q in (h.y[1] + 2.7, h.y[2] + 2.7):  # where it was, two tall openings
        th.window(h.skin, h.glow, h.green, 5.4, q, 3.2, 3.9, F, k, 1.2)
    bay, lit, plants = Shape(), Shape(), Shape()
    th.oriel(bay, lit, plants, bay, 0, h.y[1] + 2.4, 0, 8.2, 12.2, 2.6, k, h=4.0, w=2.6, under=th.DUSK)
    for s in (bay, lit):  # turned a little away from the house it left
        s.verts = [(5.6 + x * 0.985 - z * 0.174, y, F + 3.2 + z * 0.985 + x * 0.174) for x, y, z in s.verts]
    h.skin.add(bay), h.glow.add(lit)
    for q in (h.y[1] + 1.7, h.y[2] + 1.7):  # one slab to step across by
        h.skin.hull([(5.4 + a * f, q - d, F + z) for f, d in ((1.3, 0), (0.7, 0.6)) for a in (-1, 1) for z in (0.6, 1.9)], th.DUSK)
    y = h.y[3]
    h.band(y, proud=0.6)
    th.hip(h.skin, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 10.5, k, 0.34)
    th.eaves(h.skin, (-h.edge, y, F + 1.3), (h.edge, y, F + 1.3), k, 0.03, y - 1)
    th.chimney(h.skin, h.glow, 6.6, -6, y + 2, 9, k)
    return h


def terrace_home(k, plan=None):
    """A garden where other houses have a roof."""
    h = House(NARROW, k, (GROUND, UPPER), plan)
    h.footing()
    h.low(6.4, [(-1.6, 2.6, 4.0, 1.0, True), (-8.2, 2.6, 4.0, 1.0, True)])
    h.band(h.y[1] + 0.05)
    h.high(1, [(x, 3.0, 4.4, 1.2, q, not q) for x, q in ((-8, False), (0, True), (8, False))])
    y = h.y[2]
    s, v = h.skin, h.green
    h.band(y + 0.1, proud=0.7, high=1.0)
    for q in ((F - 0.5, F + 0.3), (B - 0.1, B + 0.6)):
        h.core((-h.half, h.half), (y, y + 2.6), q)
    for q in (-1, 1):
        h.core(sorted((q * h.half, q * (h.half - 0.7))), (y, y + 2.6), (B, F))
    th.course(s, -h.half - 0.1, h.half + 0.1, y + 2.5, 0.55, F + 0.24, 0.3, k["stone"], gold=k["key"])
    th.plaster(s, (-h.half, h.half), (y + 0.1, y + 2.5), F + 0.31, k["wall"], 3)
    s.poly([(-h.half, y + 0.06, F), (h.half, y + 0.06, F), (h.half, y + 0.06, B), (-h.half, y + 0.06, B)], [(0, 1, 2, 3)], 0xA8839A)
    for x in (-8.5, 0, 8.5):
        th.flowers(s, v, x, y + 2.0, F + 0.4, 5.2, k["trim"])
    for x in (-7.6, -0.6):  # an arbour, half eaten by what grows on it
        for z in (3.4, -3.6):
            th.pole(s, (x, y, z), (x, y + 7.2, z), 0.24, k["frame"], 6)
        th.rail(s, [(x, y + 7.2, 6.0), (x, y + 7.2, -6.2)], 0.36, 0.42, k["frame"], sharp=1)
    for z in np.arange(-5.4, 5.6, 1.8):
        th.rail(s, [(-9.8, y + 7.6, z), (1.6, y + 7.6, z)], 0.26, 0.3, k["frame"], sharp=1)
        th.greens(v, [(-9.4, y + 7.9, z), (1.2, y + 7.9, z)], 20, 4, 1.0, 0.62)
    h.core((4.6, 11.6), (y, y + 7.6), (B + 0.4, -3.4), k["wall"])  # the stair comes up here
    th.plaster(s, (4.6, 11.6), (y, y + 7.6), -3.36, k["wall"], 3.4)
    th.window(s, h.glow, v, 8.1, y + 2.4, 2.6, 3.0, -3.38, k, 1.0)
    th.hip(s, h.body, (3.9, 12.3), -2.6, B - 0.6, y + 7.6, y + 13.5, k, 0.0)
    return h


def split_home(k, plan=None):
    """The top of it let go one night, turned a little, and has stayed there since. The people who live in it did not move out."""
    h = House(NARROW, k, (GROUND, UPPER, UPPER - 1), plan)
    s, e = h.skin, h.half
    h.footing()
    h.low(6.8, [(-6.2, 5.0, 4.0, 1.7, True)])
    h.band(h.y[1] + 0.05)
    h.high(1, [(-8.2, 2.8, 4.2, 0, False, True), (0, 2.8, 4.2, 0, False, True), (8.2, 2.8, 4.2, 0, False, True)])
    y, gap, mid = h.y[2], 6.4, (F + B) / 2
    h.band(y, proud=0.6)
    h.core((-e, e), (y, y + 0.7), (B, F), k["stone"])
    h.body.hull([(x * w, q, mid + z * w) for q, w in ((y + 0.7, 7.0), (y + 1.9, 1.0)) for x in (-1, 1) for z in (-0.8, 0.8)], th.DUSK)
    th.ring(h.loose("RING", None, (0, y + 2.6, mid)), (0, y + 2.6, mid), 9.4, 0.42)
    marks = h.mark()
    h.y = [v + (gap if n > 1 else 0) for n, v in enumerate(h.y)]
    y = h.y[2]
    th.keel(h.body, (-e, e), (B, F), y, 4.2, th.DUSK, 0.08, 3)
    h.high(2, [(-7.4, 3.0, 3.9, 1.0, True, False), (0, 3.0, 3.9, 1.0, True, False), (7.4, 3.0, 3.9, 1.0, True, False)])
    h.band(y, proud=0.5)
    rear, lit = Shape(), Shape()
    for x in (-6, 6):
        th.window(rear, lit, None, x, y + 2.7, 2.8, 3.9, 0, k, 1.0)
    put(s, rear, (0, 0, B), 180), put(h.glow, lit, (0, 0, B), 180)
    y = h.y[3]
    h.band(y, proud=0.6)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 10.5, k)
    th.eaves(s, f(0, 0), f(1, 0), k)
    th.dormer(s, h.glow, h.body, 0, y + 1.4, F - 1.2, 0, 5.4, 4.6, k, round_=True)
    h.carry(marks, 9, 0.86, (0, 0, 1.0))
    return h


def arcade_home(k, plan=None):
    """A walk under arches, and the house over it. The two middle pillars never reach the ground."""
    h = House(BROAD, k, (GROUND, UPPER), plan)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.footing()
    back = F - 5.0
    h.core((-e, e), (0, GROUND), (B, back), k["wall_stone"])
    h.core((-e, e), (GROUND - 1.5, GROUND), (back, F))
    one, lit = Shape(), Shape()
    holes = [th.doorway(one, lit, -5.2, 0, k), th.window(one, lit, None, 3.4, 3.0, 3.4, 4.0, 0, k, 1.2), th.window(one, lit, None, 10.6, 3.0, 3.4, 4.0, 0, k, 1.2), th.window(one, lit, None, -12, 3.0, 2.4, 4.0, 0, k, 1.0)]
    th.stones(one, (-e, e), (0, GROUND - 1.5), 0, k["wall_stone"], holes=holes)
    s.add(one, (0, 0, back))
    g.add(lit, (0, 0, back))
    h.door, h.door_z = -5.2, back
    s.poly([(-e, 0.03, back), (-e, 0.03, F), (e, 0.03, F), (e, 0.03, back)], [(0, 1, 2, 3)], 0xB9B2C8)
    s.poly([(-e, GROUND - 1.52, back), (e, GROUND - 1.52, back), (e, GROUND - 1.52, F), (-e, GROUND - 1.52, F)], [(0, 1, 2, 3)], shade(OAK, 0.8))
    for q in (-1, 1):  # the two ends of the walk, as those under the arches see them
        s.poly([(q * (e - 0.02), y, z) for y, z in ((0.03, back), (0.03, F - 1.6), (GROUND - 1.5, F - 1.6), (GROUND - 1.5, back))], [(0, 1, 2, 3) if q > 0 else (3, 2, 1, 0)], shade(k["wall_stone"], 0.92))
    piers, half = (-e, -e / 3, e / 3, e), (2 * e / 3 - 1.7) / 2
    for x in piers:
        a, b = max(-e, x - 0.85), min(e, x + 0.85)
        hangs = abs(x) < e - 1
        h.core((a, b), (4.9 if hangs else 0, GROUND - 1.5), (F - 1.7, F), k["wall_stone"])
        th.slip(s, a - 0.05, b + 0.05, 4.95 if hangs else 0.03, 5.8, F, 0.3, k["stone"], 0.16)
        for y in () if hangs else (0.7, 5.3):
            th.slip(s, a - 0.09, b + 0.09, y, y + 0.26, F, 0.4, BRASS, 0.06)
        if hangs:  # it stops short and comes to a point; a brass plate marks where it ought to stand
            m = (a + b) / 2
            h.body.hull([(m + p, y, F - 0.85 + q) for y, w in ((4.9, 0.85), (4.4, 0.7), (2.9, 0.02)) for p in (-w, w) for q in (-w, w)], th.DUSK)
            turned(s, (m, 4.75, F - 0.85), [(1.02, 0), (1.2, 0.18), (1.02, 0.36)], BRASS, 8, yaw=22.5)
            turned(s, (m, 0.02, F - 0.85), [(1.0, 0), (0.9, 0.09), (0.5, 0.09), (0.42, 0.04)], BRASS, 10)
    for a, b in zip(piers, piers[1:]):
        m = (a + b) / 2
        line = arch_line(half + 0.05, 6.0, 2.9, 5, 0.35)
        for (p, u), (q, w) in zip(line, line[1:]):
            h.body.hull([(m + c, d, z) for c, d in ((p, u), (q, w), (p, GROUND - 1.4), (q, GROUND - 1.4)) for z in (F - 1.7, F)], k["wall"])
        th.surround(s, m, 5.9, 2 * half + 0.1, 0.1, 2.9, F, k["stone"], k["key"], 0.7, 0.36, 0.35)
        th.lamp(s, g, m, 5.6, F - 3.2, 1.2, held=False)
    th.landing(h.body, 0, F, 9.0, k["stone"])
    h.sides(0, GROUND)
    h.band(GROUND + 0.05, proud=0.6)
    h.high(1, [(x, 2.9, 4.4, 1.1, abs(x) > 5, False) for x in (-12, -6.6, 6.6, 12)] + [(0, 3.6, 4.6, 1.5, True, False)])
    y, top = h.y[2], h.y[2] + 11.5
    h.band(y, proud=0.6)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, top, k, skip=lambda p: abs(p[0]) < 4.6 - (p[1] - y) * 0.55 and p[2] > 0)
    th.eaves(s, f(0, 0), f(0.33, 0), k, 0.05, y - 1)
    th.eaves(s, f(0.67, 0), f(1, 0), k)
    edge = th.gable_front(s, h.body, (-5.4, 5.4), F + 0.3, -1, y, y + 9.6, {**k, "patch": None}, 0.4, 0.9)
    th.plaster(s, (-5, 5), (y, y + 0.1), F + 0.34, k["wall"], 2.4, edge)
    th.porthole(s, g, 0, y + 3.6, 1.5, F + 0.3, k)
    for x in (-10.6, 10.6):
        th.dormer(s, g, h.body, x, y + 1.4, F - 1.2, 0, 4.6, 4.4, k)
    th.chimney(s, g, 13, -4, y + 4, 9, k)
    return h


def twin_home(k, plan=None):
    """Two gables, one family. The smaller one floats over the terrace it left behind."""
    h = House(BROAD, k, (GROUND, UPPER), plan)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.footing()
    h.low(-1.2, [(-9.6, 5.0, 4.0, 1.7, True), (5.0, 2.6, 4.0, 1.0, False), (11.2, 2.6, 4.0, 1.0, False)])
    left, front = 3.0, F + 1.3
    y = h.y[1]
    h.jetty(y, front, 8)
    h.high(1, [(-11, 2.9, 4.2, 0, False, True), (-3, 2.9, 4.2, 0, False, True), (6.4, 2.6, 4.2, 1.1, True, False), (12, 2.6, 4.2, 1.1, True, False)], front)
    y = h.y[2]
    h.core((-e, left), (y, y + 6.4), (B, front))
    th.plaster(s, (-e, left), (y, y + 6.4), front + 0.02, k["wall"], 2.9)
    th.quoins(s, -e, (y, y + 6.4), front, k["corner"], -1, 1.2)
    th.quoins(s, left, (y, y + 6.4), front, k["corner"], 1, 1.2)
    th.window(s, g, v, (left - e) / 2, y + 1.6, 5.0, 4.6, front, k, 2.2, (2, 2), box=True)
    one = Shape()
    th.plaster(one, (-(front - B) / 2, (front - B) / 2), (y, y + 6.4), 0.03, k["wall"], 5)
    put(s, one, (left, 0, (front + B) / 2), 90)
    put(s, one, (-e, 0, (front + B) / 2), -90)
    edge = th.gable_front(s, h.body, (-h.edge, left + 0.9), front, B, y + 6.4, y + 17.6, k, 0.5)
    th.plaster(s, (-e, left), (y + 6.4, y + 6.5), front + 0.03, k["wall"], 2.6, edge)
    th.porthole(s, g, (left - e) / 2, y + 11.2, 1.1, front, k)
    h.band(y + 0.2, front, 0.36, 0.5)
    # The smaller gable is a room that went up one day. Where it stood there is a terrace now.
    h.core((left, e), (y, y + 0.35), (B, front), k["stone"])
    m, w, up, a, b = (left + e) / 2, (e - left) / 2 - 1.1, y + 9.0, front - 0.6, -2.6
    at = (m, up + 3, (a + b) / 2)
    attic, lit = h.loose("ATTIC", None, at), h.loose("ATTIC_GLOW", None, at)
    attic.hull([(x, q, z) for x in (m - w, m + w) for q in (up, up + 4.6) for z in (b, a)], k["wall"])
    th.keel(attic, (m - w, m + w), (b, a), up, 4.4, th.DUSK, 0.06, 3)
    th.course(attic, m - w, m + w, up - 0.1, 0.7, a, 0.3, k["stone"])
    for x, side in ((m - w, -1), (m + w, 1)):
        th.quoins(attic, x, (up + 0.6, up + 4.6), a, k["corner"], side, 1.0)
    edge = th.gable_front(attic, attic, (m - w - 0.7, m + w + 0.7), a, b, up + 4.6, up + 11.4, k, 0.45, 0.8)
    th.window(attic, lit, None, m, up + 1.6, 3.0, 3.0, a, k, 1.3)
    rail_ = [(left + 0.6, front - 0.5), (e - 0.5, front - 0.5)]
    for x in np.linspace(rail_[0][0], rail_[1][0], 6):
        th.pole(s, (x, y + 0.35, front - 0.5), (x, y + 2.7, front - 0.5), 0.12, k["stone"], 5, 0.07)
    th.pole(s, (rail_[0][0], y + 2.5, front - 0.5), (rail_[1][0], y + 2.5, front - 0.5), 0.12, BRASS, 5)
    th.climber(v, -15.0, -0.5, F + 0.4, 12, 1.4)
    return h


def mansard_home(k, plan=None):
    """Steep below and flat on top, with round windows; the upper half of its roof rides in the air over a turning ring."""
    h = House(BROAD, k, (GROUND, UPPER), plan)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.footing()
    h.low(10.4, [(-11.2, 2.8, 4.0, 1.1, True), (-4.4, 2.8, 4.0, 1.1, False), (2.6, 2.8, 4.0, 1.1, True)])
    h.band(h.y[1] + 0.05)
    h.high(1, [(-11.4, 2.8, 4.4, 1.1, False, False), (11.2, 2.8, 4.4, 1.1, True, False), (5.4, 2.8, 4.4, 1.1, True, False)])
    th.oriel(s, g, v, h.body, -4.2, h.y[1] + 1.2, F, 7.6, 7.2, 2.3, k, h=3.6, w=2.4, cap=2.2)
    y = h.y[2]
    h.band(y, proud=0.7)
    q = 2.6
    for a, b, c, d in ((((-h.edge, y, F + 1.2), (h.edge, y, F + 1.2)), None, ((-h.edge + q, y + 8.2, F - q), (h.edge - q, y + 8.2, F - q)), None), (((h.edge, y, B - 1), (-h.edge, y, B - 1)), None, ((h.edge - q, y + 8.2, B + q), (-h.edge + q, y + 8.2, B + q)), None),
                       (((h.edge, y, F + 1.2), (h.edge, y, B - 1)), None, ((h.edge - q, y + 8.2, F - q), (h.edge - q, y + 8.2, B + q)), None), (((-h.edge, y, B - 1), (-h.edge, y, F + 1.2)), None, ((-h.edge + q, y + 8.2, B + q), (-h.edge + q, y + 8.2, F - q)), None)):
        f = th.slope(s, h.body, *a, *c, k["roof"], 0.55, *((1.4, 1.7) if a[0][2] > 0 and a[1][2] > 0 else (2.0, 2.6)), patch=k["patch"])
        th.horn(s, [f(0, t) for t in np.linspace(1, 0, 5)], k, 0.5, 0.5, 1.2, 1.4)
    h.body.poly([(-h.edge + q, y + 8.2, F - q), (h.edge - q, y + 8.2, F - q), (h.edge - q, y + 8.2, B + q), (-h.edge + q, y + 8.2, B + q)], [(0, 1, 2, 3)], k["trim"])
    th.course(s, -h.edge + q, h.edge - q, y + 7.9, 0.6, F - q, 0.4, k["stone"], gold=k["key"])
    mid = (0, y + 11, (F + B) / 2)
    top = h.loose("TOP", None, mid)
    th.keel(top, (-h.edge + q - 0.2, h.edge - q + 0.2), (B + q - 0.3, F - q + 0.3), y + 13.2, 2.6, th.DUSK, 0.3, 2)
    th.hip(top, top, (-h.edge + q - 0.5, h.edge - q + 0.5), F - q + 0.6, B + q - 0.6, y + 13.2, y + 18.6, k, 0.5, 0.35, under=False)
    th.ring(h.loose("TOP_RING", None, (mid[0], y + 10.0, mid[2])), (mid[0], y + 10.0, mid[2]), 8.4, 0.38)
    th.eaves(s, (-h.edge, y, F + 1.2), (h.edge, y, F + 1.2), k, 0.97, y - 1)
    for x in (-10, 0, 10):
        th.dormer(s, g, h.body, x, y + 1.2, F - 0.4, 3, 4.6, 4.6, k, round_=x == 0)
    return h


HOMES = dict(GABLE=(gable_home, NARROW, 27), DORMER=(dormer_home, NARROW, 24), TURRET=(turret_home, NARROW, 26), ORIEL=(oriel_home, NARROW, 32), TERRACE=(terrace_home, NARROW, 20), SPLIT=(split_home, NARROW, 34),
             ARCADE=(arcade_home, BROAD, 25), TWIN=(twin_home, BROAD, 29), MANSARD=(mansard_home, BROAD, 28))
LOOKS = dict(
    GABLE=(look(0xD8CBB4, 0x9A93AE, 0x4B3F7E, INDIGOS, 0x8C7BC4), look(0xB79AAE, 0x8D869F, 0x3F5F6C, SEAS, 0x7FA9A6)),
    DORMER=(look(0xB3ABCB, 0x9A93AE, 0x4A3B66, INDIGOS, 0x8C7BC4), look(0xD9CFC2, 0xA39A9F, 0x35646E, VIOLETS, 0x9C86C8)),
    TURRET=(look(0xAFC0BC, 0x8F92A6, 0x57407C, VIOLETS, 0x9C86C8), look(0xDCD2BE, 0xA29AAE, 0x3D3A78, INDIGOS, 0x8C7BC4),
            look(0xB9BCCB, 0x7F7C96, 0x37406F, INDIGOS, 0x8C7BC4)),  # the third is the watch's: dark stone and blue
    ORIEL=(look(0xC6A9B4, 0x9A93AE, 0x4B3F7E, SEAS, 0x7FA9A6), look(0xBFC4D8, 0x8B8AA6, 0x5C3F6E, INDIGOS, 0x8C7BC4)),
    TERRACE=(look(0xDDD0BE, 0xA09AB0, 0x5A447F, VIOLETS, None), look(0xA9B9BE, 0x8D8FA4, 0x7A4A62, SEAS, None)),
    SPLIT=(look(0xCFC6DA, 0x928BAA, 0x46407C, INDIGOS, 0x8C7BC4), look(0xD6C2A8, 0x9C93A2, 0x3A6470, SEAS, 0x7FA9A6)),
    ARCADE=(look(0xD9CBB8, 0xA39CB4, 0x54407E, INDIGOS, 0x8C7BC4), look(0xB7AEC9, 0x918BA6, 0x37646F, VIOLETS, 0x9C86C8)),
    TWIN=(look(0xBFCAC8, 0x9793AB, 0x4A3F7C, VIOLETS, 0x9C86C8), look(0xD8C5AC, 0x9E97A8, 0x6B4158, INDIGOS, 0x8C7BC4)),
    MANSARD=(look(0xC5B2C6, 0x968FAA, 0x413C78, SEAS, 0x7FA9A6), look(0xDAD2C6, 0xA19BB0, 0x5A3F72, INDIGOS, 0x8C7BC4)),
)
DOORS = (0x6B3F52, 0x3F5C78, 0x4E6B52, 0x7A5638)


# ---------------------------------------------------------------- the rooms
def hearth(s, body, g, fire, x, z, k):
    """A fireplace standing out from a wall that faces +Z at z."""
    for a, b, c, d in ((-3.0, -1.5, 0, 4.0), (1.5, 3.0, 0, 4.0), (-3.0, 3.0, 4.0, 9.6)):
        body.hull([(x + p, y, z + q) for p in (a, b) for y in (c, d) for q in (0, 1.7)], k["wall_stone"])
    th.stones(s, (x - 3.0, x + 3.0), (0, 9.6), z + 1.7, k["wall_stone"], 1.0, 1.9, holes=[(x - 1.5, x + 1.5, -1, 3.95)])
    s.poly([(x - 1.5, 0, z + 0.1), (x + 1.5, 0, z + 0.1), (x + 1.5, 4, z + 0.1), (x - 1.5, 4, z + 0.1)], [(0, 1, 2, 3)], 0x2B2630)
    block(s, (x, 4.0, z + 1.5), (7.2, 0.5, 1.5), OAK_DARK, 0.08)
    block(s, (x, 0, z + 1.9), (6.6, 0.22, 2.6), k["stone"], 0.06)
    things(s, (x - 3.0, x + 2.9), 4.5, z + 1.75, 0.9, 5)
    for e in (-0.5, 0.45):
        th.pole(s, (x - 0.9, 0.35, z + 0.8 + e * 0.5), (x + 0.9, 0.4 + e * 0.2, z + 0.8 - e * 0.4), 0.2, 0x4A372B, 6)
    for i in range(7):
        a, h = x + (i - 3) * 0.27, 0.9 + 0.55 * ((i * 7) % 4)
        fire.poly([(a - 0.24, 0.35, z + 0.8), (a + 0.24, 0.35, z + 0.86), (a + 0.05, 0.4 + h, z + 0.8)], [(0, 1, 2), (2, 1, 0)], (0xD2571A, 0xE7902C)[i % 2])


def stairs(body, s, x, z, wide, high, color=OAK):
    """A steep stair along the right-hand wall, up to a hatch."""
    n = round(high / 0.8)
    for i in range(n):
        body.hull([(x + a, y, z - i * 0.78 - b) for a in (-wide / 2, wide / 2) for y in (i * 0.8, (i + 1) * 0.8) for b in (0, 0.95)], tone(color))
    for a in (-wide / 2 - 0.08,):
        th.rail(s, [(x + a, 3.0, z), (x + a, high + 2.2, z - n * 0.78)], 0.2, 0.22, OAK_DARK, sharp=1)
        for i in range(0, n, 2):
            th.pole(s, (x + a, (i + 1) * 0.8, z - i * 0.78 - 0.45), (x + a, (i + 1) * 0.8 + 2.7, z - i * 0.78 - 0.45), 0.07, OAK_DARK, 4)


def furnish(kind, k):
    """What stands in a room: solid things, light, fire. The room is 23 wide and 19 deep; the door is in its front wall."""
    s, body, g, fire = Shape(), Shape(), Shape(), Shape()
    z = B + 0.8
    if kind == "guard":
        for side, y in ((-1, 0), (-1, 3.4)):  # two bunks, one over the other
            bed(s, (-9.4, y, -5.4), 0, 2.8, OAK_DARK, 0x46508C)
        for a in (-10.8, -8.0):
            for b in (-8.6, -2.3):
                block(s, (a, 0, b), (0.3, 7.2, 0.3), OAK_DARK, 0.05)
        block(s, (0.5, 5.6, z + 0.2), (9.4, 0.4, 0.4), OAK, 0.06)
        block(s, (0.5, 1.2, z + 0.4), (9.4, 0.35, 0.9), OAK, 0.06)
        for i in range(4):
            sword(s, (-3.4 + i * 1.3, 1.5, z + 0.6), 0, -6, 0)
        for i in range(2):
            shield(s, (2.4 + i * 2.1, 4.4, z + 0.65), field=0x46508C)
        block(s, (0.5, 7.4, z + 0.45), (9.4, 0.25, 1.0), OAK, 0.05)
        for i in range(4):
            helmet(s, (-3.0 + i * 2.2, 7.65, z + 0.5), 10 * i - 15)
        table(s, (1.0, 0, 1.4), 4.4, 2.6)
        stool(s, (-0.6, 0, 3.6)), stool(s, (2.6, 0, 3.4)), stool(s, (1.0, 0, -0.8))
        mug(s, (0.2, 2.2, 1.7)), mug(s, (2.0, 2.2, 1.0), yaw=60), loaf(s, (1.1, 2.2, 1.3), 30)
        chest(s, (-9.4, 0, 1.0), 90)
        crate(s, (9.4, 0, 6.6), 2.0, 8), barrel(s, (9.6, 0, 4.0))
    else:
        hearth(s, body, g, fire, -1.5, z, k)
        rug(s, (-1.4, 0.07, -0.6), 7.0, 5.0, (0x7B4C6E, 0x4B467F, 0xC79C54))
        if kind == "family":
            table(s, (-1.4, 0, -0.4), 4.2, 2.4)
            chair(s, (-3.0, 0, 1.6), 170), chair(s, (0.4, 0, 1.7), 195), chair(s, (-1.4, 0, -2.6), 5)
            for a, b in ((-2.6, 0.2), (-0.3, 0.3), (-1.4, -1.0)):
                plate(s, (a, 2.2, b))
            loaf(s, (-1.5, 2.2, -0.2), 20), mug(s, (-3.0, 2.2, -0.6)), mug(s, (0.3, 2.2, -0.5), yaw=80)
            candle(s, g, (-0.7, 2.2, -0.2))
            shelves(s, (-10.9, 0, -3.0), 5.0, 6.6, 1.0, 90)
            bed(s, (-9.3, 0, 4.6), 0, cover=0x7B4C6E)
            basket(s, (5.6, 0, z + 1.4)), barrel(s, (7.4, 0, z + 1.4), 0.9), sack(s, (5.2, 0, z + 3.0))
        elif kind == "scholar":
            block(s, (-1.4, 2.1, -0.8), (5.6, 0.22, 2.6), OAK, 0.05)
            for a in (-3.7, 0.9):
                block(s, (a, 0, -0.8), (0.9, 2.1, 2.2), OAK_DARK, 0.06)
            chair(s, (-1.4, 0, 1.4), 180)
            for i, c in enumerate((0x7B4C6E, 0x3F5F6C, 0x8A6A3E)):
                block(s, (-3.0, 2.32 + 0.25 * i, -0.8), (0.8, 0.22, 1.1), c, 0.03, yaw=12 * i)
            candle(s, g, (0.4, 2.32, -1.2), 0.7)
            shelves(s, (-10.9, 0, -5.6), 5.4, 8.2, 1.0, 90, rows=5), shelves(s, (-10.9, 0, 0.4), 5.4, 8.2, 1.0, 90, rows=5)
            chest(s, (5.6, 0, z + 1.2)), chair(s, (-6.4, 0, z + 3.4), 40, cover=0x4B467F)
            s.poly([(4.2, 4.4, z + 0.1), (8.4, 4.2, z + 0.1), (8.5, 7.0, z + 0.1), (4.1, 7.2, z + 0.1)], [(0, 1, 2, 3)], 0xD9C79C)  # a map of somewhere
        else:
            workbench(s, (-10.4, 0, -2.6), 6.2, 90), stool(s, (-7.9, 0, -2.6))
            table(s, (-1.4, 0, 0.0), 3.6, 2.2), stool(s, (-3.4, 0, 0.4)), stool(s, (0.8, 0, 0.6))
            mug(s, (-1.8, 2.2, 0.2)), candle(s, g, (-0.8, 2.2, -0.2))
            crate(s, (-10.4, 0, 6.4), 2.2, 6), basket(s, (-10.2, 0, 3.4)), barrel(s, (5.8, 0, z + 1.5)), logs(s, (3.6, 0, z + 1.3), 3, 2.2, 0.26, 90)
    stairs(body, s, 10.2, 5.2, 2.6, GROUND - 0.7)
    for a, b in ((-5.6, 3.4), (4.2, -2.4)):  # they hang a hand below the beam, from nothing
        lantern(s, g, (a, 7.6, b), 1.1)
    return s, body, g, fire


# ---------------------------------------------------------------- life at the doorsteps
def end_wall(k=None):
    """For a side wall with no neighbour: its lower two floors as the front has them, drawn on z = 0, 21 studs wide."""
    s, g, v = Shape(), Shape(), Shape()
    k = k or look(0xCFC6DA, 0x9A93AE, 0x4B3F7E, INDIGOS)
    e = (F - B) / 2 - 0.05
    holes = [th.window(s, g, v, x, 3.0, 2.8, 4.0, 0, k, 1.0, box=x < 0, shutters=x > 0) for x in (-5.2, 5.0)]
    th.stones(s, (-e + 0.9, e - 0.9), (0, GROUND - 0.7), 0, k["wall_stone"], holes=holes, mossy=0x6F8A4E)
    for side in (-1, 1):
        th.quoins(s, side * e, (0, GROUND - 0.7), 0, k["corner"], side)
    th.course(s, -e, e, GROUND - 0.7, 0.75, 0, 0.45, k["stone"])
    for x in (-5.2, 5.0):
        th.window(s, g, v, x, GROUND + 2.7, 2.7, 4.0, 0.06, k, shutters=True)
    th.course(s, -e, e, -1.1, 1.1, 0.1, 0.3, th.PLINTH, 3.4)
    th.stones(s, (-e, e), (-9.5, -1.1), 0.1, shade(th.PLINTH, 0.8), 1.7, 3.6)
    th.climber(v, 0.2, -1.0, 0.3, 14, 3.4, 130)
    return s, g, v


def planter():
    s, v = Shape(), Shape()
    lathe(s, (0, 0, 0), [(1.15, 0), (1.3, 0.3), (1.1, 0.5), (1.35, 1.7), (1.5, 1.75), (1.5, 2.05), (1.2, 2.05), (1.1, 1.8)], lambda i, k: (th.PLINTH, th.PLINTH, th.STONE_PALE, th.STONE_PALE, th.STONE_PALE, th.STONE_PALE, 0x4A372B)[i], 10)
    tube_ = [(0, 1.8, 0), (0.1, 3.4, 0.05), (-0.05, 4.6, 0)]
    for a, b in zip(tube_, tube_[1:]):
        th.pole(v, a, b, 0.14, 0x5B4632, 5, 0.1)
    r = np.random.default_rng(3)
    for y, q in ((5.3, 1.25), (6.6, 0.95), (7.6, 0.55)):  # a small clipped tree
        for i in range(70 if q > 1 else 46 if q > 0.6 else 24):
            n = r.normal(size=3)
            n /= np.linalg.norm(n)
            a = np.cross(n, r.normal(size=3))
            a /= np.linalg.norm(a)
            b, o, c = np.cross(n, a), np.array((0, y, 0)) + n * q, mix(0x3F6A41, 0x86A352, 0.5 + 0.4 * n[1] + r.uniform(-0.15, 0.15))
            v.poly([o - a * 0.42, o - b * 0.24 + n * 0.1, o + a * 0.42, o + b * 0.24 + n * 0.1], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.88), shade(c, 0.76), shade(c, 0.7)])
    th.greens(v, [(-0.9, 2.1, 0.6), (0.9, 2.1, 0.6)], 14, 6, 0.6, 0.4)
    th.greens(v, [(-0.9, 2.1, -0.4), (0.9, 2.1, -0.4)], 10, 3, 0.6, 0.4)
    return s, v


# ---------------------------------------------------------------- the set
def lots(rows):
    """The lots this set fills, nearest the plaza first."""
    rows = [r for r in rows if r["kind"] in ("home", "guard", "faith")]
    for r in rows:
        r["far"] = math.hypot(r["at"][0] - hill.PLAZA[0], r["at"][1] - hill.PLAZA[1])
    return sorted(rows, key=lambda r: r["far"])


def spot(r, x, z):
    """A point of a lot, given in the house's own axes."""
    p = turn((x, 0, z), r["yaw"])
    return r["at"][0] + p[0], r["at"][1] + p[2]


def neighbours(rows):
    """For every lot of the lower rows: who it is joined to on its left (-1) and right (1), across an alley, and behind."""
    for a in rows:
        a["next"], a["alley"] = {-1: None, 1: None}, {}
        for side in (-1, 1):
            p = spot(a, side * a["wide"] / 2, 4)
            for b in rows:
                if b is not a and b["radius"] == a["radius"]:
                    q = spot(b, -side * b["wide"] / 2, 4)
                    far = math.hypot(p[0] - q[0], p[1] - q[1])
                    if far < 5:
                        a["next"][side] = b
                    elif far < 22:
                        a["alley"][side] = b
        a["behind"] = []  # at its left, middle and right: does another house stand right behind it
        for x in (-8, 0, 8):
            p = spot(a, x, -19)
            near = [turn((p[0] - b["at"][0], 0, p[1] - b["at"][1]), -b["yaw"]) for b in rows if b is not a]
            a["behind"].append(any(abs(c[0]) < b["wide"] / 2 and abs(c[2]) < 12 for c, b in zip(near, [b for b in rows if b is not a])))


ENTER = 12  # homes that can be entered
ROOMS = ("family", "scholar", "maker")


def way_to_street(r, floor, x, z, way, scale=1.0, size=th.SIZE["step"], wide=3.0, slab=False):
    """(drop, risers) from a floor to the paving where steps from (x, z) end, in the drawing's own measure: as many as it takes until the foot of
    the flight stands on the ground it has come to."""
    rise, run = size
    for n in range(1, 24):
        out = z + way * ((n - (not slab)) * run + 0.8)
        drop = (floor - sum(surface(*spot(r, (x + u) * scale, out * scale)) for u in (-wide, 0, wide)) / 3 - PAVING) / scale
        if drop <= n * rise * 1.12:
            break
    return drop, n


def choose(r, used, near):
    """The design, colouring and hand for a home: near the height the plan asks for, unlike both neighbours and whatever else is in sight, and used
    evenly. The broad designs also come mirrored; lots a little over the narrow width can take either kind."""
    beside, best = [n for n in r["next"].values() if n], None
    for name, (_, wide, high) in HOMES.items():
        if not (r["wide"] <= 29.6 if wide == NARROW else r["wide"] > 28):
            continue
        for k in (0, 1):
            for hand in (1, -1) if wide == BROAD else (1,):
                cost = 0.16 * abs(high - r["tall"]) + 0.3 * used.get(name, 0) + 0.25 * used.get((name, k, hand), 0) + sum(30 * (n.get("design") == name) for n in beside)
                cost += sum(2 * (LOOKS[n["design"]][n["k"]]["roof"] == LOOKS[name][k]["roof"]) for n in beside if "k" in n)
                cost += sum((4 if q["k"] == k and q["hand"] == hand else 1.5) * (q["design"] == name) for q in near)
                if best is None or cost < best[0]:
                    best = (cost, name, k, hand)
    for key in (best[1], best[1:]):
        used[key] = used.get(key, 0) + 1
    return best[1:]


def main():
    kit, parts = Set("city_wayhaven_homes"), {}
    kit.grade = th.outer  # the outer town has its own colours
    House.lit_back = False
    for i, c in enumerate(DOORS):
        kit.mesh(f"WM_DOOR_{i + 1}", th.leaf_(c))

    def flight_(n, rise):
        return th.stair(Shape(), 7.4, n, shade(th.PLINTH, 1.16), rise)

    def build(name, k, plan=None, tag="", hand=1):
        """Meshes for one house; returns its door. hand -1 gives the mirrored one."""
        key = f"WM_{name}_{'ABC'[k]}{tag}{'' if hand > 0 else '_M'}"
        if key not in parts:
            th.reseed(len(parts) + 11)
            h = HOMES[name][0](LOOKS[name][k], plan)
            shapes = [h.body, h.skin, h.glow, h.green, h.room, h.inner_glow, *(s for s, *_ in h.adrift.values())]
            th.taper(shapes, F, B, 0.06)
            if hand < 0:
                for s in shapes:
                    s.verts, s.faces = [(-x, y, z) for x, y, z in s.verts], [f[::-1] for f in s.faces]
                h.door = -h.door
                h.adrift = {tag_: (s, anim, (-at[0], *at[1:])) for tag_, (s, anim, at) in h.adrift.items()}
            made = pieces(kit, f"{key}_WALLS", h.body)
            made += pieces(kit, f"{key}_SKIN", th.settle_(h.skin, tree_of([h.body], -3)), solid=False)
            made += pieces(kit, f"{key}_GLOW", h.glow, solid=False) + th.adrift(kit, key, h)
            if h.green.verts:
                made += pieces(kit, f"{key}_GREEN", h.green, solid=False)
            if h.room.verts:
                made += pieces(kit, f"{key}_INSIDE", h.room, solid=False)
                kit.mesh(f"{key}_INSIDE_GLOW", h.inner_glow, solid=False)
                made.append(f"{key}_INSIDE_GLOW")
            parts[key] = (made, h.door, h.door_z)
        return parts[key]

    rooms = {}

    def room(kind):
        if kind not in rooms:
            s, body, g, fire = furnish(kind, LOOKS["ORIEL"][0])
            made = pieces(kit, f"WM_{kind.upper()}_INSIDE", th.settle_(s, tree_of([body])))
            kit.mesh(f"WM_{kind.upper()}_INSIDE_STAIR", body)
            kit.mesh(f"WM_{kind.upper()}_INSIDE_LAMPS_GLOW", g, solid=False, effect="Lamp")
            made += [f"WM_{kind.upper()}_INSIDE_STAIR", f"WM_{kind.upper()}_INSIDE_LAMPS_GLOW"]
            if fire.verts:
                kit.mesh(f"WM_{kind.upper()}_INSIDE_FIRE_GLOW", fire, solid=False, anim="Flicker", effect="Fire", pivot=(-1.5, 0.4, B + 1.6))
                made.append(f"WM_{kind.upper()}_INSIDE_FIRE_GLOW")
            rooms[kind] = made
        return rooms[kind]

    backs = {}

    def back(r, door):
        key = (HOMES[r["design"]][1], 3 if r["design"] == "ORIEL" else 2, door)
        if key not in backs:
            name = f"WM_BACK_{'NB'[key[0] == BROAD]}{key[1]}{'D' if door else ''}"
            s, g, v = th.back_wall(*key[:2], look(0xCFC6DA, 0x9A93AE, 0x4B3F7E, INDIGOS), door)
            backs[key] = pieces(kit, name, th.settle_(s), solid=False) + pieces(kit, f"{name}_GLOW", g, solid=False) + pieces(kit, f"{name}_GREEN", v, solid=False)
        return backs[key]

    kit.mesh("WM_DIAL", hoop(2.3, 0.3, 6, color=BRASS, flat=False, sides=24), solid=False)  # turns slowly round the point of a gable

    s, g, v = end_wall()
    kit.mesh("WM_END", th.settle_(s), solid=False)
    kit.mesh("WM_END_GLOW", g, solid=False)
    kit.mesh("WM_END_GREEN", v, solid=False)

    # Shrines.
    kit.mesh("WM_SHRINE_FLOOR", shrine_floor())
    for side, name in ((-1, "LEFT"), (1, "RIGHT")):
        kit.mesh(f"WM_SHRINE_{name}", shrine_side(side))
    kit.mesh("WM_SHRINE_BACK", shrine_back())
    kit.mesh("WM_SHRINE_OUTSIDE", shrine_outside(), solid=False)
    kit.mesh("WM_SHRINE_GLOW", shrine_light(), solid=False)
    kit.mesh("WM_SHRINE_ROOF", crown(eaves(16.4, 15, 11.9), 9.5, (0.34, 0.3), (INDIGO, VIOLET), 2, 1.6, swoop=0.5, tips=False))
    o = [(math.sin(t) * 7, math.cos(t) * 7) for t in np.radians(np.arange(-180, 180, 30))]
    kit.mesh("WM_SHRINE_SPIRE", crown(o, 13, (0.04, 0.04), (VIOLET, INDIGO), 3, 0, swoop=0.2), solid=False)
    kit.mesh("WM_SHRINE_RING", hoop(6.2, 0.7, 8, flat=False, sides=28), solid=False)
    kit.mesh("WM_SYMBOL", symbol(), solid=False)
    kit.mesh("WM_BOWL", bowl())
    kit.mesh("WM_WATCH_GLOW", crystal(2.6, 9), solid=False, effect="Lamp")
    for part, at in dict(WM_SHRINE_LEFT=(0, 0, 0), WM_SHRINE_RIGHT=(0, 0, 0), WM_SHRINE_BACK=(0, 0, 0), WM_SHRINE_GLOW=(0, 0, 0), WM_SHRINE_ROOF=(0, 22.9, 0), WM_SYMBOL=(0, 11.4, -7.4), WM_SHRINE_RING=(0, 11.4, -7.4), WM_BOWL=(0, 0.02, -1)).items():
        kit.fit("WM_SHRINE_FLOOR", part, at)

    # The street's own things.
    s, v = planter()
    kit.mesh("WM_PLANTER", s)
    kit.mesh("WM_PLANTER_GREEN", v, solid=False, anim="Sway")
    kit.fit("WM_PLANTER", "WM_PLANTER_GREEN")
    import city_wayhaven_walls as walls  # the bench of the square: room for two 5-stud players
    kit.mesh("WM_BENCH", walls.bench())
    kit.mesh("WM_BARREL", barrel(Shape(), (0, 0, 0)))

    every = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))["rows"]
    every = [r for r in every if r["row"] == "lower rows"]
    neighbours(every)
    import city_wayhaven_trades as trades  # it reads this file, so not before now
    trades.designs(every)
    rows, used = lots(every), {}
    homes = [r for r in rows if r["kind"] == "home"]
    enter = [r for r in homes if r["wide"] <= 28][:ENTER]

    def put_(mesh, r, y, scale=1.0, at=(0, 0, 0), yaw=0):
        x, z = spot(r, at[0] * scale, at[2] * scale)
        kit.place(mesh, x, z, r["yaw"] + yaw, y=y + at[1] * scale, scale=round(scale, 4))

    drops, ends, seen, done = [], 0, 0, []
    for n, r in enumerate(sorted(rows, key=lambda r: (r not in enter, r["radius"], r["yaw"]))):
        if r["kind"] == "faith":
            floor = r["base"]
            put_("WM_SHRINE_FLOOR", r, floor)
            shrine_steps(kit, "WM_SHRINE_STEPS", r, floor, put_)
            if not all(r["behind"]):
                put_("WM_SHRINE_OUTSIDE", r, floor)
            put_("WM_SHRINE_SPIRE", r, floor, at=(0, r["tall"] - 4.5, 0))
            put_("WM_WATCH_GLOW", r, floor, at=(0, (r["tall"] - 4.5 + 32.4) / 2 - 0.6, 0))
            continue
        hand = 1
        plan = "room" if r in enter or r["kind"] == "guard" else None
        if r["kind"] == "guard":
            r["design"], r["k"] = "TURRET", 2
        elif plan:
            pick = [d for d in ("GABLE", "DORMER", "ORIEL") if all(n_.get("design") != d for n_ in r["next"].values() if n_)]
            r["design"] = min(pick, key=lambda d: used.get(d, 0))
            r["k"] = used.get(r["design"], 0) % 2
            used[r["design"]] = used.get(r["design"], 0) + 1
        else:
            r["design"], r["k"], hand = choose(r, used, [q for q in done if math.hypot(q["at"][0] - r["at"][0], q["at"][1] - r["at"][1]) < 80])
        r["hand"], k, wide = hand, r["k"], HOMES[r["design"]][1]
        scale = r["wide"] / wide
        done.append(r)
        r["floor"] = floor = r["base"]
        made, door, dz = build(r["design"], k, plan, "_ROOM" if plan else "", hand)
        r["door"] = door
        for m in made:
            put_(m, r, floor, scale)
        if plan:
            for m in room("guard" if r["kind"] == "guard" else ROOMS[n % 3]):
                put_(m, r, floor, scale)
        if r["design"] == "GABLE":
            put_("WM_DIAL", r, floor, scale, (0, GROUND + UPPER + 16.0, F + 2.2))
        w = th.DOOR[0]
        put_(f"WM_DOOR_{(n * 7 + k) % 4 + 1}", r, floor, scale, (door - w / 2 + 0.03, 0.05, dz - 0.3 if plan else dz + 0.02), 104 if plan else 0)
        x = door if dz == F else 0
        down = way_to_street(r, floor, x, F + 1.6, 1, scale)
        drops.append(round(down[0], 1))
        way = th.way_down(kit, "WM_STEPS", down, flight_)
        if way:
            put_(way[0], r, floor, scale, (x, way[1], F + 1.6))
        for side in (-1, 1):
            if not r["next"][side]:
                half = (wide / 2 - 0.5) * 0.97
                for m in ("WM_END", "WM_END_GLOW", "WM_END_GREEN"):
                    put_(m, r, floor, scale, (side * (half + 0.03), 0, (F + B) / 2), side * (90 + math.degrees(math.atan(wide / 2 * 0.06 / (F - B)))))
                ends += 1
        if not all(r["behind"]):
            yard = [ground(*spot(r, x * scale, (B - q) * scale)) for x in (-3, 0, 3) for q in (1, 4, 7)]
            door = max(yard) < floor + 0.2 and not r["behind"][1]
            down = way_to_street(r, floor, 0, B, -1, scale, slab=True)
            door = door and 0.1 < down[0] < 11
            foot = spot(r, 0, B * scale - down[1] - 1)  # its steps never run into another house
            door = door and all(math.hypot(foot[0] - w_["at"][0], foot[1] - w_["at"][1]) > 13 for w_ in PLAN["walls"])  # nor into the city wall
            for q in every:
                p = turn((foot[0] - q["at"][0], 0, foot[1] - q["at"][1]), -q["yaw"])
                door = door and not (q is not r and abs(p[0]) < q["wide"] / 2 + 4 and abs(p[2]) < 13.5)
            for m in back(r, door):
                put_(m, r, floor, scale, (0, 0, B - 0.02), 180)
            if door:
                put_(f"WM_DOOR_{(n * 5 + k) % 4 + 1}", r, floor, scale, (w / 2 - 0.03, 0.05, B - 0.04), 180)
                put_(th.way_down(kit, "WM_STEPS", down, flight_, slab=True)[0], r, floor, scale, (0, 0, B), 180)
            seen += 1
    print("ENDS", ends, "BACKS", seen, {k: len(v) for k, v in backs.items()}, "USED", {k: v for k, v in used.items() if isinstance(k, str)}, "LONGEST WAY DOWN", max(drops, default=0))

    th.foundations(kit, "WM_BASE", [r for r in every if r["row"] == "lower rows"], ground)  # under the shops and workshops too

    # Benches, tubs and casks against the fronts, clear of every door and step; lines across the alleys.
    for n, r in enumerate(homes):
        half, door, scale = r["wide"] / 2, r["door"], r["wide"] / HOMES[r["design"]][1]
        what = ("WM_BENCH", "WM_PLANTER", None, "WM_BARREL", "WM_PLANTER")[n % 5]
        if r["design"] == "GABLE" and what == "WM_PLANTER":
            what = "WM_BENCH"  # a climber grows in that corner
        x = (-1 if door > 0 else 1) * (half - (4.9 if what == "WM_BENCH" else 2.6))  # tubs and casks stand at the corner, clear of the window
        if what and abs(x - door * scale) > (8.4 if what == "WM_BENCH" else 7) and r["design"] not in ("ARCADE", "TURRET"):  # no room beside a tower
            wide = 3.9 if what == "WM_BENCH" else 1.2  # it stands on the street before the foundation, on the paving under it
            levels = [surface(*spot(r, x + u, z)) for u in (-wide, 0, wide) for z in (13.4, 15.6)]
            if max(levels) - min(levels) < 0.6:  # level enough to stand on without a leg in the air
                kit.place(what, *spot(r, x, 14.6), r["yaw"], y=(max(levels) + min(levels)) / 2 + PAVING)
    kit.free(*[m for m in kit.meshes if m not in ("WM_PLANTER", "WM_BENCH", "WM_BARREL")])  # they stand at the heights worked out here
    kit.finish()


if __name__ == "__main__":
    main()
