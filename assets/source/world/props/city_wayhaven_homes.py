"""Where Wayhaven's people live: the homes of the lower city, its guard houses and its shrines of Fate.

Homes stand joined in curved rows. Nine designs share two widths (26 and 32) and are scaled a little to the width each lot has, so
few meshes make a street in which no two neighbours match. The twelve nearest the plaza can be entered: their ground floor is made
of separate walls round a real room, and only the storey above and the roof differ. Guard houses use the same ground floor.

A house faces +Z; local Y = 0 is its floor. The floor stands just over the highest ground along its front, a flight of steps runs
down from the doorstep and into the ground wherever the street lies, and a dark footing goes far below. Where things stand comes
from continent/wayhaven.json (tools/build_world_plan.py). Windows are warm because someone is home; what Fate holds up is cyan.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
import castle_hill as hill  # prop_tools puts the continent folder on the path
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, STONE, VIOLET, crystal, hoop, horn, rose, tone
from town_wayhaven import lathe, shade, star

WARM = 0xA2651F  # lamplight behind a window; deep, because Neon washes colours out
CREAM, MIST, BLUSH, SAGE = 0xE4DACB, 0xC3C9E0, 0xD3BFCF, 0xBCCCC6
# Homes are a step humbler than the castle: coloured walls, and gold only on the door and the clamps that hold the roof.
LAVENDER, SAND, SLATE, ROSE, TEAL, FAIR = 0xA79BCB, 0xE6D2AE, 0x807BB0, 0xC58FA5, 0x74A5A4, 0xE4DEE8
PLUM, DUSK, SEA = 0x57498F, 0x6E628F, 0x2F6C79  # trims, and the third roof colour
CLAMP = GOLD + 1  # gold that humble() leaves alone
LEAF, BLOOM, WOOD, CLOTH = 0x4F8A6B, 0xB06FB4, 0x8C6B72, 0xB65C78
STOREY = 16.4  # top of the ground floor; a door with its arch fits under it
NARROW_HALF, BROAD_HALF = 12.95, 15.95  # half the front of the two house widths
ZF = 10.4  # front wall of a straight house; bays, balconies and eaves use the rest of the 24 studs
CEILING, DOOR_HALF, DOOR_HIGH = 16.75, 4.2, 12.6  # of the homes that can be entered, before scaling
RISE, RUN = 1.15, 1.5  # one step; scaled for the widest lot it is still under 1.3
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- walls that follow a plan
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


def window(w, h, light=WARM, frame=PALE, point=0.6, bars=True):
    """A tall pointed window facing +Z; y = 0 is its sill. Returns its frame and its light."""
    s, g, t, p = Shape(), Shape(), 0.5, w * point
    line = [(-w / 2, 0), (-w / 2, h), (0, h + p), (w / 2, h), (w / 2, 0)]
    edge = [(-w / 2 - t, 0), (-w / 2 - t, h), (0, h + p + t * 1.5), (w / 2 + t, h), (w / 2 + t, 0)]
    pts = [(x, y, z) for (x, y), (u, v) in zip(line, edge) for x, y, z in ((x, y, -0.3), (x, y, 0.8), (u, v, 0.8), (u, v, -0.3))]
    s.poly(pts, [(k + j, k + j + 1, k + j + 5, k + j + 4) for k in range(0, 16, 4) for j in range(3)], frame)  # no back: it is in the wall
    s.box((0, -0.35, 0.42), (w + 1.9, 0.7, 1.5), GOLD)
    if bars:
        for x, y, z in ((0.15, h + p - 0.15, 0.24), (w / 2, 0.15, 0.2)):
            y0, y1 = (0, y) if x < 1 and y > 1 else (h * 0.62 - y, h * 0.62 + y)
            s.poly([(a, b, z) for a, b in ((-x, y0), (x, y0), (x, y1), (-x, y1))], [(0, 1, 2, 3)], INDIGO)
    g.poly([(x, y, 0.1) for x, y in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + p), (-w / 2, h))], [(0, 1, 2, 3, 4)], light)
    return s, g


def porthole(r, light=WARM):
    s, n = Shape(), 8
    for k in range(n):
        t = [2 * math.pi * (k + e) / n for e in (0, 1)]
        s.hull([(math.sin(a) * q, math.cos(a) * q, z) for a in t for q in (r, r + 0.6) for z in (-0.3, 0.75)], GOLD if k % 2 else PALE)
    g = Shape().hull([(math.sin(2 * math.pi * k / n) * r, math.cos(2 * math.pi * k / n) * r, z) for k in range(n) for z in (-0.4, 0.1)], light)
    s.box((0, 0, 0.2), (0.26, 2 * r, 0.36), INDIGO)
    return s, g


def arch(wall, half=DOOR_HALF + 0.1, spring=12.0, peak=15.7, deep=2.6):
    """The pointed head of a doorway with the wall over it, up to the storey line."""
    s = Shape()
    curve = [(half, spring), (half * 0.86, spring + (peak - spring) * 0.42), (half * 0.45, spring + (peak - spring) * 0.72), (0, peak)]
    for side in (-1, 1):
        for k, ((x0, y0), (x1, y1)) in enumerate(zip(curve, curve[1:])):
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0, STOREY), (x1, STOREY)) for z in (-deep, 0)], wall)
            d = np.array((y1 - y0, x0 - x1)) / math.hypot(y1 - y0, x0 - x1) * 0.95
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0 + d[0], y0 + d[1]), (x1 + d[0], min(y1 + d[1], STOREY + 0.2))) for z in (-deep * 0.6, 0.95)], (PALE, GOLD, PALE)[k])
        s.box((side * (half + 0.55), spring / 2 + 0.6, -0.85), (1.1, spring - 1.2, 3.6), PALE)
        s.box((side * (half + 0.62), 0.6, -0.8), (1.5, 1.3, 4), INDIGO).box((side * (half + 0.6), spring - 0.35, -0.8), (1.4, 0.7, 4), GOLD)
    return s


def fanlight(deep=2.6):
    return Shape().hull([(x, y, z) for x, y in ((-4, 12.9), (4, 12.9), (-3.5, 13.6), (3.5, 13.6), (-1.7, 14.5), (1.7, 14.5), (0, 15.3)) for z in (-deep - 0.05, -deep + 0.35)], WARM)


def lamp():
    """A light on a gold hook, over a door."""
    s = Shape().beam((0, 17.6, 0.3), (0, 17.9, 2.4), 0.35, GOLD).beam((0, 17.9, 2.4), (0, 16.9, 2.4), 0.25, GOLD)
    return s, Shape().add(crystal(0.75, 2.6), (0, 15.9, 2.4))


def flight(s, x, z, wide, count, color=PALE):
    """Steps going down and out from z. Where the ground is higher they simply lie in it, so one flight fits every street."""
    for k in range(1, count + 1):
        s.box((x, -RISE * k - 3, z + RUN * (k - 0.5)), (wide, 6, RUN + 0.04), tone(color, 0.03))
    run, drop = count * RUN, count * RISE
    for side in (-1, 1):
        s.hull([(x + side * (wide / 2 + a), y, z + b) for a in (0, 1.2) for y, b in ((0.8, -0.4), (-7, -0.4), (0.8 - drop, run), (-7 - drop, run))], tone(STONE, 0.05))
        s.hull([(x + side * (wide / 2 + a), y, z + b) for a in (-0.15, 1.4) for y, b in ((1.2, -0.6), (0.8, -0.6), (1.2 - drop, run + 0.1), (0.8 - drop, run + 0.1))], GOLD)


def bud(r, high, color):
    """A bush clipped to the shape of a crystal, as the people here like them."""
    s = crystal(r, high)
    s.colors = [shade(color, 1.12 - 0.07 * (k % 6)) for k in range(len(s.colors))]
    return s


def pot(high=1.6, bloom=BLOOM):
    s = Shape().box((0, high / 2, 0), (2, high, 2), INDIGO, top=0.8).box((0, high + 0.1, 0), (2.2, 0.35, 2.2), GOLD)
    return s.add(bud(1.35, 3.6, LEAF), (0, high + 1.5, 0)).add(bud(0.6, 1.5, bloom), (0, high + 3.7, 0))


def doorstep(s, x, z, deep, steps=5, wide=9.6):
    """The slab before a door, reaching back into the recess, a pot on each side, and its steps."""
    s.box((x, -0.95, z - deep / 2 + 0.05), (2 * DOOR_HALF + 0.3, 2, deep + 0.2), tone(PALE, 0.03))
    s.box((x, -3.95, z + 1.75), (14, 8, 3.3), tone(STONE, 0.05)).box((x, -0.15, z + 1.85), (14.6, 0.4, 3.5), PALE)
    for side in (-1, 1):
        s.add(pot(bloom=BLOOM if side < 0 else CLOTH), (x + side * 6, 0.05, z + 2))
    flight(s, x, z + 3.55, wide, steps)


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


def rib(s, x, z, T, reach=14.9, wide=2.2, foot=-16, color=STONE):
    """Sweeps up a front corner and round the eave like the castle's ribs, so the roof seems held in a claw."""
    blade(s, (x, 0, 0), [(foot, z + 2.4, 3.6), (0.5, z + 1.7, 2.9), (T * 0.5, z + 1.15, 2.2), (T - 5, z + 1.6, 2.4), (T - 0.6, z + 3.2, 2.4), (T + 2.6, reach, 1.5), (T + 7, reach - 1.6, 0.5)], wide, color, GOLD, bare=3)


def footing(s, front, back, down=-22):
    """Dark stone from the floor down into the hill, with courses that show where the ground falls away."""
    base = [(*front.at(u, 0.45), y) for u in front.u for y in (down, -0.35)] + [(x, z, y) for x, z in back for y in (down, -0.35)]
    s.hull([(x, y, z) for x, z, y in base], DARK)
    front.stones(s, -8.6, -0.6, 2, [], shade(DARK, 1.12), 8.5, 0.95, 0.1)
    front.line(s, -9.6, -8.7, 0, 1.2, STONE)


def sides(front, back):
    """The two party walls as wall lines. They show at the ends of a row and beside an alley."""
    l, r = front.at(front.a, -2.6), front.at(front.b, -2.6)
    return Front([back[1], l]), Front([r, back[0]])


def home(front, T, door, windows, low, high, half_back=11.4, thick=2.6, core=None, ribs=(), rows=4, crown=True, down=-22, steps=7):
    """A closed house. windows are (u, y, wide, high, light) or, with high = 0, a round one. Returns body and light."""
    s, g = Shape(), Shape()
    back = [(half_back, -12), (-half_back, -12)]
    footing(s, front, back, down)
    inner = [tuple(front.at(u, -thick)) for u in front.u] if core is None else core
    for y0, y1, c in ((-0.4, STOREY, shade(low, 0.9)), (STOREY, T, shade(high, 0.93))):
        if y1 - y0 > 0.5:
            s.hull([(x, y, z) for x, z in [*inner, *back] for y in (y0, y1)], c)
    holes = [(door - 5.9, door + 5.9, -1, STOREY)]
    for u, y, w, h, *_ in windows:
        holes.append((u - w / 2 - 0.75, u + w / 2 + 0.75, y - 0.8 - (0 if h else w / 2 + 0.2), y + h + w * 0.6 if h else y + w / 2 + 0.6))
    for a, b in ((front.a, door - DOOR_HALF - 0.1), (door + DOOR_HALF + 0.1, front.b)):
        front.block(s, a, b, -0.4, STOREY, -thick, 0, shade(low, 0.84))
    front.put(s, arch(shade(low, 0.84), deep=thick), door)
    front.put(g, fanlight(thick), door)
    hook, light = lamp()
    front.put(s, hook, door)
    front.put(g, light, door)
    x, z = front.at(door)
    s.box((x, 12.62, z - thick + 0.2), (8.4, 0.5, 0.9), GOLD)
    doorstep(s, x, z, thick, steps)
    if T > STOREY + 1:
        front.line(s, STOREY, T, -thick, 0, shade(high, 0.86))
    for a, b in ((front.a, door - 5.4), (door + 5.4, front.b)):
        if b - a > 0.5:
            front.block(s, a, b, -0.3, 1.2, -0.4, 0.75, INDIGO, -0.2)
    front.stones(s, 1.3, STOREY - 0.1, rows, holes, low)
    front.line(s, STOREY + 0.05, STOREY + 0.9, -0.5, 0.8, PALE, 0.25)
    if T > STOREY + 4:
        front.stones(s, STOREY + 1.1, T - 2.2, max(1, round((T - STOREY - 3) / 3.7)), holes, high, 7.5, 0.22, 0.045)
        front.line(s, T - 2.1, T - 1.6, -0.3, 0.45, GOLD)
    front.line(s, T - 1.5, T + 0.12, -1, 0.5, PALE, 0.9)
    for u, y, w, h, *light in windows:
        frame, pane = window(w, h, *light) if h else porthole(w / 2, *light)
        front.put(s, frame, u, y)
        front.put(g, pane, u, y)
    for wall in (*sides(front, back), Front(back)):  # quiet, but never blank
        q = 0.22
        wall.line(s, STOREY + 0.05, STOREY + 0.75, -0.3, q, PALE)
        wall.line(s, T - 1.4, T + 0.06, -0.3, q, PALE)
        if T > STOREY + 5:  # below, a neighbour or an end_wall() covers it
            m = (wall.a + wall.b) / 2
            wall.stones(s, STOREY + 1, T - 1.6, max(1, round((T - STOREY) / 4.5)), [(m - 1.9, m + 1.9, STOREY, STOREY + 7.4)], shade(high, 0.95), 8, 0.16, 0.08)
            frame, pane = window(2.2, 3.6, bars=False)
            wall.put(s, frame, m, STOREY + 2.4, -0.55)
            wall.put(g, pane, m, STOREY + 2.4, -0.03)
    for x, z, out in ribs:
        rib(s, x, z, T, out, color=shade(low, 1.1))
    if crown:  # the light the roof rides on, and the clamps that stop it going further
        ring = [front.at(u, -1.6) for u in front.u] + [np.array(b) * (0.9, 0.9) for b in back]
        g.hull([(x * 0.95, y, z) for x, z in ring for y in (T + 0.15, T + 1.75)], LIGHT)
        for u in (front.a * 0.55, front.b * 0.55):
            one = Shape().box((0, T + 0.6, 0.6), (1.5, 3.6, 0.9), CLAMP).box((0, T + 2.1, -0.4), (1.1, 0.5, 2.6), CLAMP)
            front.put(s, one, u, 0, 0.9)
    return s, g


def humble(s, trim):
    """The same shape with its gold turned to a plain trim, for a home. A clamp or a door emblem keeps its gold."""
    swap = {shade(GOLD, k): shade(trim, k) for k in (1, 0.97, 0.88)}
    s.colors = [swap.get(c, c) for c in s.colors]
    return s


def end_wall():
    """Stands against a side or back wall that no neighbour covers: courses of stone, two lit windows and a rib. Faces +Z."""
    s, g, wall, wide = Shape(), Shape(), Front([(-9.8, 0), (9.8, 0)]), 9.8
    wall.stones(s, -9.6, -0.5, 2, [], shade(DARK, 1.12), 7, 0.75, 0.1)
    wall.line(s, -0.4, 1, -0.3, 0.7, DUSK, -0.2)
    wall.stones(s, 1.2, 15, 4, [(x - 2.4, x + 2.4, 3.8, 12.6) for x in (-5, 5)] + [(-1, 1, 0, 16)], STONE, 5.4, 0.42, 0.1)
    wall.line(s, 15.1, 16, -0.3, 0.6, shade(STONE, 1.15), 0.25)
    for x in (-5, 5):
        frame, pane = window(2.8, 5.4)
        s.add(frame, (x, 4.8, 0.1))
        g.add(pane, (x, 4.8, 0.2))
    blade(s, (0, 0, 0), [(-14, 2.4, 3), (0.5, 1.7, 2.2), (8, 1.1, 1.6), (13, 1.3, 1.6), (16.8, 2.6, 0.6)], 1.8, STONE, DUSK, bare=1)
    return humble(s, DUSK), g


# ---------------------------------------------------------------- what is hung on a front
def balcony(s, g, front, a, b, y, out=3.2):
    """A slab on brackets with a rail of light."""
    front.block(s, a, b, y - 0.8, y, -0.3, out, PALE, 0.2)
    front.block(s, a + 0.2, b - 0.2, y - 1.25, y - 0.9, -0.3, out - 0.5, GOLD)
    for u in np.linspace(a + 0.9, b - 0.9, max(2, round((b - a) / 5))):
        one = Shape().hull([(x, h, z) for x in (-0.45, 0.45) for h, z in ((-1.2, 0), (-1.2, out - 0.8), (-2.1, out - 1.2), (-4.6, 0.1))], PALE)
        front.put(s, one, u, y)
    for u in np.linspace(a + 0.35, b - 0.35, max(2, round((b - a) / 5)) + 1):
        one = Shape().hull([(x, h, z) for h, w, z in ((0, 0.4, out - 0.3), (3.5, 0.24, out + 0.3)) for x in (-w, w) for z in (z - 0.35, z + 0.25)], PALE)
        front.put(s, one, u, y)
    front.block(s, a + 0.2, b - 0.2, y + 2.5, y + 2.8, out - 0.25, out + 0.25, GOLD)
    front.block(g, a + 0.4, b - 0.4, y + 1.5, y + 1.8, out - 0.15, out + 0.1, LIGHT)


def oriel(s, g, x, y, high, half=3.6, z=ZF, out=2.6, wall=PALE, cap=INDIGO, light=WARM):
    """A bay hung on the wall, narrowing below to a gold drop."""
    line = Front([(x - half, z - 0.4), (x - half * 0.62, z + out), (x + half * 0.62, z + out), (x + half, z - 0.4)])
    for y0, y1, k0, k1, c in ((y, y + high, 1, 1, wall), (y - 3.4, y - 0.1, 0.25, 1.05, tone(PALE)), (y + high + 0.5, y + high + 3.4, 1.2, 0.2, cap)):
        s.hull([(x + (p - x) * k, h, z - 0.4 + (q - z + 0.4) * k) for p, q in line.p for h, k in ((y0, k0), (y1, k1))], c)
    for u, w in ((line.u[1] / 2 + line.a / 2, 1.5), (0 if abs(x) < 0.01 else (line.u[1] + line.u[2]) / 2, half * 0.8), (line.u[2] / 2 + line.b / 2, 1.5)):
        frame, pane = window(w, high - 3.4 - w * 0.5, light, bars=w > 2)
        line.put(s, frame, u, y + 1.4)
        line.put(g, pane, u, y + 1.4)
    line.line(s, y - 0.1, y + 0.5, -0.4, 0.5, GOLD)
    line.line(s, y + high - 0.6, y + high + 0.5, -0.4, 0.6, PALE, 0.4)
    s.hull([(x + a, h, z + b) for a, h, b in ((-0.6, y - 3.3, 0), (0.6, y - 3.3, 0), (0, y - 3.3, 1), (0, y - 5, 0.3))], GOLD)


def garden(s, g, front, T, half_back=11.4, seed=0):
    """A terrace under the sky: breast wall, planters, a blossom tree and an arbour of horns that holds a light."""
    r = np.random.default_rng(seed)
    front.line(s, T + 0.1, T + 2.4, -1.4, 0.2, STONE, 0.4)
    front.line(s, T + 2.4, T + 3, -1.6, 0.9, PALE, 0.2)
    front.line(g, T + 1.2, T + 1.55, -0.4, 0.42, LIGHT)
    back = [(half_back, -12), (-half_back, -12)]
    for wall in (*sides(front, back), Front(back)):
        wall.line(s, T + 0.05, T + 2.5, -1.2, 0, tone(STONE), a=wall.a + 0.05, b=wall.b - 0.05)
        wall.line(s, T + 2.5, T + 2.95, -1.4, 0.15, PALE)
    wide = front.at(front.b)[0]
    for side in (-1, 1):  # beds of green that spill over the front
        x = side * wide * 0.56
        s.box((x, T + 1.6, ZF - 3.4), (wide * 0.62, 3, 2.6), INDIGO).box((x, T + 3.2, ZF - 3.4), (wide * 0.66, 0.4, 3), GOLD)
        for k in range(4):
            c = (LEAF, shade(LEAF, 1.2), BLOOM, shade(LEAF, 0.85))[k]
            s.rock((x + (k - 1.5) * wide * 0.15, T + 4.2 + r.uniform(0, 0.7), ZF - 3 + r.uniform(-0.4, 0.5)), (3.4, 3.2, 3.2), c, int(r.integers(99)), 9)
    x = -wide * 0.5
    for a, b, t in (((x, T, -5), (x + 0.8, T + 4.5, -4.6), 1.3), ((x + 0.8, T + 4.4, -4.6), (x - 0.6, T + 8, -5), 0.9), ((x + 0.8, T + 4.4, -4.6), (x + 2.8, T + 7.6, -3.8), 0.6)):
        s.beam(a, b, t, PALE, 5)
    for k, (p, q, h) in enumerate(((-0.8, -5.2, 9.4), (2.6, -3.6, 8.6), (0.8, -6.4, 10.8), (-2.8, -3.4, 8.0))):
        s.rock((x + p, T + h, q), (6.2, 4.4, 5.8), (BLOOM, shade(BLOOM, 1.15), shade(BLOOM, 0.88), shade(VIOLET, 1.1))[k], int(r.integers(99)), 11)
    x = wide * 0.45
    for k in range(4):
        blade(s, (x, T, -4), [(0, 4.6, 0.8), (4, 5.2, 0.9), (8, 3.8, 0.8), (10.5, 1.4, 0.5)], 1, PALE, GOLD, 45 + 90 * k, 3)
    s.add(hoop(3.6, 0.5, 0, sides=10), (x, T + 8.6, -4))
    s.box((x, T + 1, -4), (3.4, 0.4, 3.4), PALE).box((x, T + 0.45, -4), (1, 0.9, 1), INDIGO)
    g.add(crystal(1.1, 3.6), (x, T + 6.6, -4))


# ---------------------------------------------------------------- roofs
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


def chimney(s, x, y, z, high=7):
    """A leaning horn that lets the hearth's light out."""
    blade(s, (x, y, z), [(0, 1.3, 2.6), (high * 0.45, 1.1, 2.1), (high * 0.8, 1.6, 1.8), (high, 2.3, 1.5)], 2.4, STONE, PALE, bare=3)
    s.cylinder((x, y + high * 0.6, z + 0.2), 1.5, 0.5, GOLD, 6)


# ---------------------------------------------------------------- the nine closed homes
def straight(half):
    return Front([(-half, ZF), (half, ZF)])


def crescent(low, high):
    """A bowed front, a balcony that follows it, and eaves that bow with it."""
    front, T = Front([(-NARROW_HALF, 7.4), (-9.3, 9.7), (-5.5, 10.9), (5.5, 10.9), (9.3, 9.7), (NARROW_HALF, 7.4)]), 27
    a, b = (front.u[1] + front.u[2]) / 2, (front.u[0] + front.u[1]) / 2
    rooms = [(k * a, 4, 2.6, 6.6) for k in (-1, 1)] + [(k * b, 4, 2.4, 6.6) for k in (-1, 1)]
    rooms += [(0, 18.2, 3.4, 5), (-3.9, 18.2, 2, 4.4), (3.9, 18.2, 2, 4.4)] + [(k * a, 18.6, 2.4, 3.8) for k in (-1, 1)] + [(k * b, 18.6, 2.2, 3.8) for k in (-1, 1)]
    s, g = home(front, T, 0, rooms, low, high, ribs=((-11.9, 7.6, 13.4), (11.9, 7.2, 13.0)))
    balcony(s, g, front, front.u[1] + 0.4, front.u[-2] - 0.4, 17.9, 2.4)
    return s, g


def needle(low, high):
    """Narrow and tall: a bay runs up the middle under a spire."""
    s, g = home(straight(NARROW_HALF), 30, 0, [(k * 8.6, 4, 3, 7) for k in (-1, 1)] + [(k * 8.4, 19, 2.8, 6) for k in (-1, 1)],
                low, high, ribs=((-11.9, ZF, 14.9), (11.7, ZF - 0.4, 14.5)))
    oriel(s, g, 0, 19.6, 8.6, 4.4, out=2.9, wall=shade(low, 1.1))
    for x in (-5.6, 5.6):
        rib(s, x, ZF - 0.6, 30, 14.4, 1.4, STOREY + 0.6, shade(low, 1.1))
    return s, g


def rounded(low, high):
    """One corner turned in a curve of windows; the door stands at the other end."""
    front, T = Front([(-NARROW_HALF, ZF), (4.2, ZF), (8.2, 9.3), (11.2, 6.4), (12.6, 2.6), (12.7, -1.6)]), 24
    u = front.u
    curve = [((u[k] + u[k + 1]) / 2, y, 2.7, h) for k in (1, 2, 3, 4) for y, h in ((4, 6.8), (18.4, 2.6))]
    s, g = home(front, T, -5.4, [*curve, (2.2, 4, 2.2, 6.8), (-8.6, 18.4, 2.6, 2.4), (-2.6, 18.4, 2.6, 2.4), (2, 18.4, 2.2, 2.4)], low, high, ribs=((-11.9, ZF, 14.9),))
    for k in (1, 2, 3, 4):  # slim ribs between the lights of the curve
        x, z = front.at(u[k])
        blade(s, (x, 0, z), [(1, 1.2, 1.2), (12, 0.9, 1.1), (T - 3, 1.2, 1.2), (T + 0.8, 2.4, 1)], 0.9, PALE, PALE, (front.yaw(u[k] - 0.1) + front.yaw(u[k] + 0.1)) / 2, 1)
    return s, g


def baywindow(low, high):
    """The door to one side with a balcony over it, and a deep bay on the other."""
    front = straight(NARROW_HALF)
    s, g = home(front, 24, 5.6, [(-6.4, 4, 5.4, 6), (5.4, 18.6, 3, 2.8), (9.4, 18.6, 2, 2.6)], low, high, ribs=((-11.9, ZF, 14.9), (11.9, ZF - 0.4, 14.5)))
    oriel(s, g, -5.4, 17.9, 5.4, 4, out=2.4, wall=shade(low, 1.12), cap=VIOLET)
    balcony(s, g, front, 1.2, 10.4, 17.8, 2.6)
    return s, g


def skyroom(low, high):
    """A low house whose top room has left it: it hangs over the terrace with a ring round its foot."""
    front, T = straight(NARROW_HALF), 17.6
    s, g = home(front, T, -5.2, [(6, 4, 4, 6.4), (2, 4.6, 1.8, 5.6), (10, 4.6, 1.8, 5.6)], low, high, ribs=((-11.9, ZF, 14.3), (11.9, ZF - 0.4, 13.9)), crown=False)
    front.line(s, T + 0.1, T + 2.2, -1.2, 0.2, STONE, 0.4)
    front.line(s, T + 2.2, T + 2.8, -1.5, 0.9, PALE, 0.2)
    front.line(g, T + 1.1, T + 1.45, -0.4, 0.42, LIGHT)
    back = [(11.4, -12), (-11.4, -12)]
    for wall in (*sides(front, back), Front(back)):
        wall.line(s, T + 0.05, T + 2.4, -1.2, 0, tone(STONE), a=wall.a + 0.05, b=wall.b - 0.05)
    c, y = (1.6, -0.6), T + 5.4  # the room in the air
    ring = Front([(math.sin(math.radians(a)) * 7 + c[0], math.cos(math.radians(a)) * 7 + c[1]) for a in range(-180, 181, 45)])
    lathe(s, (c[0], y, c[1]), [(0.4, -3.6), (3, -2.2), (7.4, -0.2), (7.7, 0.5), (7, 0.9), (7, 7.4), (7.9, 8), (7.9, 8.5)], lambda i, k: (GOLD, DARK, PALE, GOLD, shade(high, 0.98 + 0.05 * (k % 2)), PALE, PALE)[i], 8, yaw=0)
    for k in range(8):
        frame, pane = window(2.5, 3.2, bars=False)
        if k in (0, 1, 2, 5, 6, 7):
            t = math.radians(45 * k + 22.5 + 22.5)
            at = (c[0] + math.sin(t) * 6.5, y + 2.1, c[1] + math.cos(t) * 6.5)
            s.add(frame, at, math.degrees(t))
            g.add(pane, at, math.degrees(t))
    s.add(hoop(9, 0.7, 6, sides=16), (c[0], y - 1.4, c[1]))
    g.add(crystal(1.3, 4), (c[0], T + 1.6, c[1]))
    o = [(math.sin(t) * 9.4, math.cos(t) * 9.4) for t in np.radians(np.arange(-180, 180, 30))]
    s.add(crown(o, 8.4, (0.06, 0.06), (SEA, shade(SEA, 1.2)) if low == SKY_TEAL else (VIOLET, INDIGO), 3, 0), (c[0], y + 9.6, c[1]))
    g.hull([(c[0] + math.sin(t) * 6.6, y + h, c[1] + math.cos(t) * 6.6) for t in np.radians(np.arange(0, 360, 45)) for h in (8.6, 9.9)], LIGHT)
    for k in range(4):  # steps of light stone up to it
        s.box((-9.4 + k * 1.1, T + 1.1 + k * 1.15, 5.6 - k * 1.9), (3.4, 0.5, 1.7), PALE, yaw=-28)
    s.add(pot(), (9.6, T, 6.4)).add(pot(bloom=CLOTH), (-9.4, T, -7))
    return s, g


def terrace_home(low, high):
    """One storey and a garden on top."""
    front = straight(NARROW_HALF)
    s, g = home(front, 18, 0, [(k * 8.6, 4.4, 3.2, 6.6) for k in (-1, 1)], low, high, ribs=((-11.9, ZF, 14.3), (11.9, ZF - 0.4, 13.9)), crown=False)
    garden(s, g, front, 18, seed=3)
    return s, g


def gallery(low, high):
    """Broad: a long gallery under deep eaves, the door at one end."""
    front, T = straight(BROAD_HALF), 22.6
    s, g = home(front, T, -6.6, [(5.4, 4, 4.4, 6), (1.2, 4.4, 2, 5.4), (9.6, 4.4, 2, 5.4), (13, 9.4, 2, 0)] + [(u, 18.2, 2.6, 2) for u in (-12, -7.4, -2.6, 2.6, 7.4, 12)],
                low, high, 14.2, ribs=((-14.9, ZF, 14.9), (14.9, ZF - 0.4, 14.5)))
    balcony(s, g, front, -13.2, 13.2, 17.8, 3)
    return s, g


def twins(low, high):
    """Broad and tall: two houses that grew together, each with its own roof, and a bridge between them."""
    front = Front([(-BROAD_HALF, 11.4), (-6.9, 11.4), (-6, 9.2), (6, 9.2), (6.9, 11.4), (BROAD_HALF, 11.4)])
    T, m = 28.6, (front.u[0] + front.u[1]) / 2
    s, g = home(front, T, 0, [(k * m, 3.6, 4, 7) for k in (-1, 1)] + [(k * m - d, 18.6, 2.4, 5) for k in (-1, 1) for d in (-1.9, 1.9)] + [(0, 18.8, 3, 4.6)],
                low, high, 14.2, 2.4, [(-BROAD_HALF, 6.8), (BROAD_HALF, 6.8)], ((-14.9, 11.4, 15), (14.9, 11, 14.6)), crown=False)
    for side in (-1, 1):  # behind each half's front, which stands further out than the door
        for y0, y1, c in ((-0.35, STOREY - 0.05, low), (STOREY + 0.02, T - 0.05, high)):
            s.hull([(side * x, y, z) for x in (6.9, BROAD_HALF - 0.05) for y in (y0, y1) for z in (6.7, 9.1)], c)
    balcony(s, g, Front([(-6, 9.2), (6, 9.2)]), -5.6, 5.6, 17.9, 2.6)
    for side in (-1, 1):
        g.hull([(side * x, y, z) for x in (3.8, 14.4) for y in (T + 0.15, T + 1.75) for z in (-9, 10)], LIGHT)
        s.box((side * 9.6, T + 0.6, 12.9), (1.5, 3.6, 0.9), CLAMP).box((side * 9.6, T + 2.1, 12), (1.1, 0.5, 2.6), CLAMP)
    s.add(hoop(2.2, 0.45, 4, flat=False, sides=10), (0, T + 3.6, 6)).beam((0, T, 6), (0, T + 1.3, 6), 0.7, PALE)
    g.add(crystal(0.9, 3), (0, T + 3.4, 6))
    return s, g


def broad_garden(low, high):
    front = straight(BROAD_HALF)
    s, g = home(front, 18, 6, [(-4.6, 4, 5, 6), (-10.8, 4.4, 2.6, 6)], low, high, 14.2, ribs=((-14.9, ZF, 14.3), (14.9, ZF - 0.4, 13.9)), crown=False)
    garden(s, g, front, 18, 14.2, 11)
    return s, g


# ---------------------------------------------------------------- the ground floor that can be entered
WALL = 1.3


def room_floor():
    """Footing, floor, doorstep and steps: nothing here stands higher than the floor."""
    s, front = Shape(), straight(NARROW_HALF)
    footing(s, front, [(11.4, -12), (-11.4, -12)])
    for k in range(6):  # boards of pale stone, laid the way one walks in
        for j, (z0, z1) in enumerate(((-10.6, -1.4), (-1.4, 8.2))):
            x = -11.4 + k * 3.8
            s.box((x + 1.9, -0.2, (z0 + z1) / 2), (3.7, 0.4, z1 - z0 - 0.1), tone((STONE, PALE)[(k + j) % 2], 0.05))
    doorstep(s, 0, ZF, 2.4, 8)
    for side in (-1, 1):
        front.block(s, *sorted((side * 5.6, side * 12.9)), -0.3, 1.2, -0.4, 0.75, INDIGO, -0.2)
    return s


def room_side(side, wall):
    """One party wall and the front beside the door."""
    s, front, T = Shape(), straight(NARROW_HALF), CEILING
    flank = Front([(-11.4, -12), (-NARROW_HALF, ZF)]) if side < 0 else Front([(NARROW_HALF, ZF), (11.4, -12)])
    flank.block(s, flank.a, flank.b, -0.38, T, -WALL, 0, wall)
    a, b = sorted((side * 12.9, side * (DOOR_HALF + 0.06)))
    front.block(s, a, b, -0.36, T, -2.4, 0, shade(wall, 0.86))
    front.stones(s, 1.3, T - 0.5, 4, [(side * 8.6 - 2.4, side * 8.6 + 2.4, 3, 13.4)], wall, a=min(a, b) if side < 0 else 5.5, b=-5.5 if side < 0 else max(a, b))
    frame, _ = window(3.2, 6.8)
    s.add(frame, (side * 8.6, 4, ZF))
    x = side * (DOOR_HALF + 0.7)
    s.box((x, 6.6, ZF - 0.85), (1.2, 12, 3.7), PALE).box((x, 0.65, ZF - 0.8), (1.5, 1.3, 4.1), INDIGO).box((x, 12.3, ZF - 0.8), (1.45, 0.7, 4.1), GOLD)
    if side > 0:  # inside: the window shows on this side too; the open door covers the other
        for k in (-1, 1):
            s.box((side * 8 + k * 1.9, 7.6, 7.85), (0.5, 7.4, 0.7), PALE)
        s.box((side * 8, 3.8, 7.6), (4.8, 0.5, 1.4), GOLD)
    s.box((side * 11.1, 8, -9.6), (0.9, 16.2, 0.9), PALE).box((side * 11.4, 8, 7.4), (0.8, 16.2, 0.9), PALE)
    rib(s, side * 11.9, ZF - (0.4 if side > 0 else 0), 18.4, 14.4 - (0.4 if side > 0 else 0), color=shade(wall, 1.1))
    return s


def room_back():
    """The back wall with its chimney breast: horns that lean together over the hearth."""
    s, wall = Shape(), CREAM
    s.hull([(x, y, z) for x in (-10.05, 10.05) for y in (-0.37, CEILING - 0.02) for z in (-11.9, -10.7)], wall)
    s.box((0, 0.5, -9.4), (9, 1.2, 3), INDIGO).box((0, 1.25, -9.3), (9.6, 0.35, 3.4), PALE)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y in ((3.2, 1.4), (4.6, 1.4), (3.2, 7), (4.6, 7), (1.2, 10.5), (3.2, 10.5)) for z in (-10.8, -8.4)], PALE)
        s.box((side * 7.4, 12.6, -10.4), (3.4, 0.35, 1.6), GOLD).box((side * 7.4, 13.2, -10.3), (1, 1, 0.9), (INDIGO, CLOTH)[side > 0])
    s.hull([(x, y, z) for x, y in ((-3.6, 10.4), (3.6, 10.4), (-2, 16.6), (2, 16.6)) for z in (-10.8, -8.9)], STONE)
    s.box((0, 10.3, -9.3), (8.2, 0.7, 2.6), GOLD)
    return s.add(star(1.5, (GOLD, PALE), 8, 0.4, 0.25, flat=False), (0, 13, -8.9))


def room_light():
    g = Shape()
    for side in (-1, 1):
        _, pane = window(3.2, 6.8)
        g.add(pane, (side * 8.6, 4, ZF))
    g.box((8, 7.6, 7.9), (3.3, 7.2, 0.3), WARM)
    g.box((0, 15.5, 1), (1.2, 0.9, 1.2), LIGHT, 45, top=0.5)  # hangs under the ceiling
    _, light = lamp()
    return g.add(light, (0, 0, ZF)).add(Shape().hull([(x, y, z) for x, y in ((-4, 12.95), (4, 12.95), (-1.6, 14.6), (1.6, 14.6), (0, 15.4)) for z in (8.3, 8.7)], WARM))


def hearth_light():
    """A fire of light, standing on nothing."""
    s = Shape()
    for x, z, h, r in ((0, 0, 4.2, 0.9), (-1.2, 0.2, 2.8, 0.6), (1.1, -0.2, 3.1, 0.6), (0.3, 0.7, 2, 0.45)):
        s.add(crystal(r, h), (x, h * 0.38, z))
    return s


def over(T, kind):
    """The storey above a room: ceiling, the wall over the door, and its own front. kind is garden, bay, balcony or guard."""
    s, g, front, back, half = Shape(), Shape(), straight(NARROW_HALF), [(11.4, -12), (-11.4, -12)], 11.4
    wall = dict(garden=ROSE, bay=TEAL, balcony=SLATE, guard=STONE)[kind]
    s.hull([(x, y, z) for x, z in ((-12.9, ZF - 0.1), (12.9, ZF - 0.1), *back) for y in (CEILING, T)], shade(wall, 0.86))
    for z in (-7, -1.5, 4):
        s.box((0, CEILING - 0.35, z), (21.6, 0.8, 1), PALE)
    s.box((0, (DOOR_HIGH + CEILING) / 2 + 0.05, ZF - 2), (8.3, CEILING - DOOR_HIGH - 0.1, 0.8), CREAM)
    for side in (-1, 1):  # the pointed head of the door
        s.hull([(side * x, y, z) for x, y in ((4.15, DOOR_HIGH + 0.1), (4.15, CEILING), (0.02, CEILING), (0.02, 15.7), (2.4, 14.8)) for z in (ZF - 1.4, ZF + 0.9)], PALE)
        s.hull([(side * x, y, z) for x, y in ((4.9, 12.7), (4.9, 13.8), (0, 16.9), (0, 15.8)) for z in (ZF - 0.5, ZF + 1.3)], GOLD)
    hook, _ = lamp()
    s.add(hook, (0, 0, ZF))
    front.line(s, STOREY + 0.45, STOREY + 1.3, -0.5, 0.85, PALE, 0.25)
    holes = []

    def put(u, y, w, h, light=WARM):
        frame, pane = window(w, h, light)
        front.put(s, frame, u, y)
        front.put(g, pane, u, y)
        holes.append((u - w / 2 - 0.75, u + w / 2 + 0.75, y - 0.8, y + h + w * 0.6))
    if kind == "bay":
        for u in (-9, 9):
            put(u, 19, 2.6, 1.9)
        oriel(s, g, 0, 19.4, T - 21, 4.6, out=2.6, wall=shade(wall, 1.05))
        holes.append((-4.8, 4.8, 17, T))
    elif kind == "balcony":
        for u in (-8.8, 0, 8.8):
            put(u, 18.9, 3, 5)
        balcony(s, g, front, -5.4, 5.4, 18.3, 2.8)
    elif kind == "guard":
        for u in (-9.4, -6.6, 6.6, 9.4):
            put(u, 18.6, 1, 1.6, LIGHT)
        s.add(rose(3.4), (0, T - 2.6, ZF + 0.6))
        holes.append((-4, 4, 17, T))
    if T > 20:
        front.stones(s, STOREY + 1.6, T - 2.2, max(1, round((T - STOREY - 3) / 3.7)), holes, wall, 7.5, 0.22, 0.05)
        front.line(s, T - 2.1, T - 1.6, -0.3, 0.45, GOLD)
    front.line(s, T - 1.5, T + 0.12, -1, 0.5, PALE, 0.9)
    for w in (*sides(front, back), Front(back)):
        w.line(s, CEILING + 0.1, CEILING + 0.9, -0.3, 0.2, PALE)
        w.line(s, T - 1.2, T + 0.06, -0.3, 0.2, PALE)
        if T > 21:
            w.stones(s, CEILING + 1.1, T - 1.4, max(1, round((T - CEILING) / 4.5)), [], shade(wall, 0.95), 8, 0.16, 0.08)
    if kind == "garden":
        garden(s, g, front, T, half, 5)
    elif kind == "guard":  # leaning blades, as on the castle wall, round a deck under the watch lantern
        front.line(s, T + 0.1, T + 2.2, -1.4, 0.4, PALE, 0.6)
        for u in (-10, -5, 0, 5, 10):
            one = Shape().hull([(x, y, z) for x, y, z in ((-1.7, 2.2, -0.6), (1.7, 2.2, -0.6), (-1.7, 2.2, 1), (1.7, 2.2, 1), (-1.7, 5, 0.6), (1.7, 5, 0.6), (0, 8, 1.8))], INDIGO)
            front.put(s, one, u, T)
            front.put(s, Shape().box((0, 2.35, 0.3), (4, 0.5, 2.2), GOLD), u, T)
        lathe(s, (0, T, -2), [(6.5, 0.1), (6.5, 0.9), (5, 1.1), (4.4, 1.8)], lambda i, k: (PALE, GOLD, INDIGO)[i], 10)
        g.add(crystal(1.6, 5), (0, T + 4, -2))
        front.line(g, T + 1, T + 1.35, 0.3, 0.78, LIGHT)
    else:
        for x, z in ((-11.9, ZF), (11.9, ZF - 0.4)):
            rib(s, x, z, T, z + 4.5, 2, STOREY + 1.5, shade(wall, 1.1))
        g.hull([(x, y, z) for x, z in ((-11, 8.6), (11, 8.6), (9.8, -10.8), (-9.8, -10.8)) for y in (T + 0.15, T + 1.75)], LIGHT)
        for u in (-7, 7):
            front.put(s, Shape().box((0, T + 0.6, 0.6), (1.5, 3.6, 0.9), CLAMP).box((0, T + 2.1, -0.4), (1.1, 0.5, 2.6), CLAMP), u, 0, 0.9)
    return s, g


def leaf():
    """A door. Its hinge is at x = 0; closed, it reaches to +X and faces +Z."""
    s, w, h = Shape(), 2 * DOOR_HALF - 0.12, 12.42
    s.box((w / 2, h / 2 + 0.06, 0), (w, h, 0.45), INDIGO)
    for k in range(3):
        x, half = w * (k + 0.5) / 3, w / 6 - 0.17
        s.poly([(x + a, b, 0.34) for a, b in ((-half, 0.8), (half, 0.8), (half, h - 0.7), (-half, h - 0.7))], [(0, 1, 2, 3)], tone(VIOLET, 0.05))
    for y in (2, 9.8):
        s.box((w * 0.46, y, 0), (w * 0.9, 0.55, 1.0), GOLD)
    s.add(star(1.5, (CLAMP, PALE), 4, 0.34, 1.2, flat=False), (w / 2, 6.6, -0.6))
    return humble(s.box((w - 0.9, 5.6, 0), (0.45, 1.5, 1.5), CLAMP), PLUM)


# ---------------------------------------------------------------- furniture
def bunk(s, x, z, cover, yaw=0, levels=(1.7, 7.2)):
    """Beds one over the other, 4 wide and 8.6 long, the head at -Z."""
    one = Shape()
    for y, c in zip(levels, cover):
        one.box((0, y, 0), (4.3, 0.5, 8.8), PALE).box((0, y + 0.6, 0.1), (3.9, 0.7, 8.2), CREAM)
        one.box((0, y + 0.8, 1.4), (4.1, 0.8, 5.6), c).box((0, y + 1.2, -3), (3, 0.6, 1.8), PALE)
        one.box((0, y + 1.25, -1.4), (4.15, 0.25, 0.7), shade(c, 1.25))
    top = levels[-1] + 2.6
    for a in (-1, 1):
        for b in (-1, 1):
            one.box((a * 2.1, top / 2, b * 4.35), (0.45, top, 0.45), INDIGO).cylinder((a * 2.1, top, b * 4.35), 0.4, 0.8, GOLD, 5, top=0)
    if len(levels) > 1:
        for y in (3, 4.4, 5.8):
            one.box((-2.3, y, 2.6), (0.3, 0.3, 2.2), GOLD)
    s.add(one, (x, 0, z), yaw)


def beds():
    """A bunk and a chest by the wall, a rug before the hearth."""
    s = Shape()
    bunk(s, 8.05, -6, (INDIGO, CLOTH), 180)  # its ladder faces the room
    s.box((-7.8, 1, -9.2), (3.6, 1.9, 2.2), WOOD).box((-7.8, 2.1, -9.2), (3.9, 0.4, 2.5), GOLD)
    lathe(s, (0, 0.03, -3.6), [(3.6, 0), (3.6, 0.1), (2.6, 0.14), (2.6, 0.18), (0.5, 0.2)], lambda i, k: (INDIGO, INDIGO, GOLD, VIOLET)[i], 12)
    return s


def table():
    """Table, two stools and the kitchen shelves."""
    s = Shape()
    lathe(s, (8, 0, 3.6), [(1.2, 0), (0.5, 0.5), (0.4, 2.2), (1.2, 2.7)], INDIGO, 6)
    lathe(s, (8, 0, 3.6), [(2.3, 2.7), (2.5, 2.9), (2.4, 3.15)], lambda i, k: GOLD if i == 0 else PALE, 10)
    for x, z in ((5, 5.2), (7, 0)):
        s.cylinder((x, 0, z), 0.7, 1.7, INDIGO, 6, top=0.95).cylinder((x, 1.7, z), 1.1, 0.35, CLOTH, 6)
    for a, r, h, c in (((7.4, 3.15, 3), 0.45, 0.6, CLOTH), ((8.8, 3.15, 3.4), 0.4, 0.9, VIOLET), ((8.2, 3.15, 4.6), 0.7, 0.35, WOOD)):
        s.cylinder(a, r, h, c, 6)
    x = -9.6
    s.box((x, 1.5, -3.6), (2.6, 3, 6.6), INDIGO).box((x + 0.05, 3.15, -3.6), (3, 0.35, 7), PALE)
    for y in (6, 8.8):
        s.box((x - 0.3, y, -3.6), (1.8, 0.35, 6.6), PALE)
        for k in range(4):
            s.cylinder((x - 0.2, y + 0.18, -6 + k * 1.6), 0.5, float(rng.uniform(0.7, 1.4)), (CLOTH, WOOD, SAGE, VIOLET)[(k + round(y)) % 4], 6)
    for z in (-6.8, -0.4):
        s.box((x - 0.3, 6.6, z), (1.5, 6.4, 0.35), INDIGO)
    return s


def guard_beds():
    """Two bunks for four, and a table for the watch."""
    s = Shape()
    bunk(s, 8.05, -6, (INDIGO, VIOLET), 180)
    bunk(s, 8.3, 3.2, (VIOLET, INDIGO), 180)
    s.box((-8.7, 2.7, -8.4), (3.6, 0.4, 3.6), PALE).box((-8.7, 1.3, -8.4), (1.2, 2.5, 1.2), INDIGO)
    return s.box((-5.6, 1.6, -8.3), (1.7, 0.35, 1.7), CLOTH).box((-5.6, 0.8, -8.3), (0.9, 1.5, 0.9), INDIGO)


def rack():
    """Stands against a wall behind it, facing +Z: four arms for weapons."""
    s = Shape().box((0, 0.35, 0), (8.4, 0.7, 2), INDIGO)
    for x in (-4, 4):
        s.box((x, 4, -0.5), (0.5, 7.6, 0.6), PALE).cylinder((x, 7.8, -0.5), 0.45, 1, GOLD, 5, top=0)
    for y in (2.2, 5.8):
        s.box((0, y, -0.4), (8, 0.45, 0.45), GOLD)
    return s


def weapon():
    s = Shape().box((0, 1.1, 0), (0.35, 2, 0.35), INDIGO).box((0, 2.2, 0), (1.5, 0.35, 0.45), GOLD)
    return s.hull([(x, y, z) for x, y, z in ((-0.42, 2.4, 0), (0.42, 2.4, 0), (0, 2.4, 0.16), (0, 2.4, -0.16), (-0.35, 5.6, 0), (0.35, 5.6, 0), (0, 6.6, 0))], PALE)


def watch():
    """The watch lantern's cradle: it has risen off the guard house and hangs over it."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.2, -5), (1.6, -3), (3.6, -0.6), (4.6, 0), (4.6, 0.7), (3.4, 1.1)], lambda i, k: (GOLD, DARK, STONE, GOLD, PALE)[i], 10)
    for k in range(5):
        one = Shape()
        horn(one, 0, [(0.4, 3.6, 1.2), (4, 5.2, 1.5), (8, 5, 1.3), (11.5, 3, 0.4)], 1.5, PALE, radius=0, turn=0)
        s.add(one, yaw=72 * k)
    o = [(math.sin(t) * 5.6, math.cos(t) * 5.6) for t in np.radians(np.arange(-180, 180, 36))]
    return s.add(crown(o, 7, (0.05, 0.05), (INDIGO, VIOLET), 2, 0), (0, 12.6, 0))


# ---------------------------------------------------------------- shrines of Fate, 34 wide, open to the street
SHRINE = 16.9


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
    flight(s, 0, ZF + 1.6, 22, 8)
    return s


def shrine_side(side):
    """A side wall and the great horn at its front, which leans in over the way in."""
    s = Shape()
    flank = Front([(-15, -12), (-SHRINE, ZF)]) if side < 0 else Front([(SHRINE, ZF), (15, -12)])
    flank.block(s, flank.a, flank.b, -0.38, 21, -1.4, 0, shade(MIST, 0.94))
    flank.stones(s, 1, 19.6, 4, [], MIST, 8, 0.14, 0.05)
    inside = Front(flank.p[::-1])  # the same wall seen from the room
    inside.stones(s, 1, 19.6, 4, [], PALE, 7, -1.12, 0.05, inside.a + 1, inside.b - 1)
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


# ---------------------------------------------------------------- life at the doorsteps
def planter():
    s = Shape().box((0, 0.6, 0), (4.4, 3, 1.8), INDIGO, top=1.12).box((0, 2.2, 0), (5.2, 0.35, 2.3), GOLD)
    for k in range(3):
        s.add(bud(0.95, 2.6 + 0.8 * (k % 2), (LEAF, shade(LEAF, 1.2), BLOOM)[k]), (-1.5 + k * 1.5, 3.2 + 0.3 * (k % 2), 0))
    return s


def bench():
    s = Shape().box((0, 1.85, 0), (6, 0.35, 1.8), PALE).box((0, 3.2, -0.9), (6, 1.1, 0.3), VIOLET, pitch=-8)
    for x in (-2.4, 2.4):
        s.hull([(x + a, y, z) for a in (-0.25, 0.25) for y, z in ((-1.4, 0.8), (-1.4, -0.8), (1.7, 0.7), (4, -1), (4, -0.7), (1.7, -0.9))], INDIGO)
    return s.cylinder((-1.6, 2, 0), 0.45, 0.8, CLOTH, 6)


def barrel():
    """Light kept for the night, in a gold-bound cask."""
    s = Shape()
    for y0, y1, a, b, c in ((-1.2, 0.8, 1.2, 1.55, PALE), (0.8, 1.2, 1.7, 1.7, GOLD), (2.6, 3, 1.7, 1.7, GOLD), (3, 4, 1.55, 1.2, PALE), (4, 4.4, 0.9, 0.6, INDIGO)):
        lathe(s, (0, 0, 0), [(a, y0), (b, y1)], c, 8)
    for k in range(4):
        s.box((math.sin(k * math.pi / 2) * 1.45, 1.9, math.cos(k * math.pi / 2) * 1.45), (0.35, 1.5, 0.35), INDIGO, yaw=k * 90)
    return s


def bunting(long=17):
    """Little flags on a line across an alley, along X, tied at y = 0."""
    s = Shape()
    pts = [(long * (k / 8 - 0.5), -2.4 * math.sin(math.pi * k / 8), 0) for k in range(9)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        s.beam(a, b, 0.16, GOLD, 3)
        m = (np.array(a) + b) / 2
        s.hull([m + p for p in ((-0.75, 0, 0.08), (0.75, 0, 0.08), (-0.75, 0, -0.08), (0.75, 0, -0.08), (0, -2.2, 0))], (INDIGO, CLOTH, PALE, VIOLET)[k % 4])
    return s


def washing(long=17):
    s = Shape().beam((-long / 2, 0, 0), (0, -1, 0), 0.16, PALE, 3).beam((0, -1, 0), (long / 2, 0, 0), 0.16, PALE, 3)
    for x, w, h, c in ((-5.6, 2.6, 3.4, CREAM), (-2.4, 2, 2.4, CLOTH), (0.6, 3, 3.8, MIST), (4.2, 1.8, 2.6, VIOLET), (6.4, 1.4, 2, SAGE)):
        y = -1 + abs(x) * 2 / long
        s.hull([(x + a * w / 2, y + b, z) for a, b, z in ((-1, 0, 0.09), (1, 0, 0.09), (-1, 0, -0.09), (1, 0, -0.09), (-0.9, -h, 0.35), (0.9, -h, 0.2), (-0.9, -h, 0.2), (0.9, -h, 0.05))], c)
    return s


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


def front_ground(r, z=(9, 11.5, 14)):
    return max(ground(*spot(r, r["wide"] * k, q)) for k in (-0.46, -0.23, 0, 0.23, 0.46) for q in z)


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
        a["behind"] = 3 == sum(abs(c[0]) < b["wide"] / 2 and abs(c[2]) < 12 for b in rows if b is not a for x in (-8, 0, 8)
                          for c in [turn((spot(a, x, -19)[0] - b["at"][0], 0, spot(a, x, -19)[1] - b["at"][1]), -b["yaw"])])


ENTER = 12  # homes that can be entered
SKY_TEAL = shade(FAIR, 0.97)  # the sky room whose roof is teal
# Closed designs: the builder, model width, height of its eave, where its door is, its roof and that roof's colour, and its two colourings:
# a name for the wall's colour, the wall below and above, and the trim.
HOMES = dict(
    TERRACE=(terrace_home, 26, 18, 0, None, "", (("rose", ROSE, ROSE, PLUM), ("slate", SLATE, SLATE, STONE))),
    SKYROOM=(skyroom, 26, 21, -5.2, None, "", (("lavender", LAVENDER, CREAM, PLUM), ("fair", SKY_TEAL, BLUSH, DUSK))),
    ROUNDED=(rounded, 26, 24, -5.4, "ROUNDED", "sea", (("sand", SAND, FAIR, DUSK), ("rose", ROSE, shade(ROSE, 1.18), PLUM))),
    BAY=(baywindow, 26, 24, 5.6, None, "", (("teal", TEAL, SAGE, DUSK), ("sand", SAND, SAND, PLUM))),
    CRESCENT=(crescent, 26, 27, 0, "CRESCENT", "violet", (("sand", SAND, CREAM, DUSK), ("teal", TEAL, shade(TEAL, 1.2), PLUM))),
    NEEDLE=(needle, 26, 30, 0, "SPIRE", "indigo", (("slate", SLATE, MIST, STONE), ("fair", FAIR, LAVENDER, DUSK))),
    GARDEN=(broad_garden, 32, 18, 6, None, "", (("fair", FAIR, FAIR, DUSK), ("teal", TEAL, TEAL, PLUM))),
    GALLERY=(gallery, 32, 22.6, -6.6, "GALLERY", "indigo", (("rose", ROSE, BLUSH, PLUM), ("slate", SLATE, MIST, STONE))),
    TWINS=(twins, 32, 28.6, 0, "TWINS", "violet", (("lavender", LAVENDER, MIST, PLUM), ("sand", SAND, CREAM, DUSK))),
)
HIPS = ("indigo", "violet", "sea")  # colours of the roof that several houses share


def choose(r, scale, used):
    """The design, colouring and roof for a closed home: near the height the plan asks for, unlike both neighbours, and used evenly."""
    best = None
    beside = [n for n in r["next"].values() if n]
    for name, (_, width, high, _, roof, colour, looks) in HOMES.items():
        if (width == 26) != (r["wide"] <= 28) or abs(high * scale - r["tall"]) > 4.6:
            continue
        if name == "ROUNDED" and r["next"][1]:
            continue  # its round corner is for the end of a row
        for k, look in enumerate(looks):
            for top in ([colour] if roof or name in ("TERRACE", "SKYROOM", "GARDEN") else HIPS):
                cost = 0.5 * abs(high * scale - r["tall"]) + 0.45 * used.get(name, 0) + 0.2 * used.get((name, k), 0) + 0.1 * used.get(top, 0) * (name == "BAY")
                cost += sum(9 * (n.get("design") == name) + 7 * (n.get("wall") == look[0]) + 3 * (bool(top) and n.get("roof") == top) for n in beside)
                if best is None or cost < best[0]:
                    best = (cost, name, k, look[0], top)
    _, name, k, wall, top = best
    for key in (name, (name, k), top):
        used[key] = used.get(key, 0) + 1
    return name, "AB"[k], wall, top


def main():
    kit = Set("city_wayhaven_homes")

    def pair(name, made):
        kit.mesh(name, made[0])
        kit.mesh(f"{name}_GLOW", made[1], solid=False)
        kit.fit(name, f"{name}_GLOW")

    # Closed homes: body in two colourings, light, roof and door.
    kit.mesh("WM_DOOR", leaf())
    hip, two = eaves(12.6, 11.4), eaves(15.6, 14.2)
    for name, c in (("INDIGO", INDIGO), ("VIOLET", VIOLET), ("SEA", SEA)):
        a = crown(hip, 12, (0.42, 0.03) if name != "VIOLET" else (0.03, 0.34), (c, shade(c, 1.16 if name != "VIOLET" else 0.86)))
        chimney(a, -7.4, 5.2, -4)
        kit.mesh(f"WM_ROOF_{name}", humble(a, DUSK))
    kit.mesh("WM_ROOF_SPIRE", humble(crown(hip, 19, (0.05, 0.05), (INDIGO, VIOLET), 4, 2.6, swoop=0.2), DUSK))
    a = crown(eaves(12.6, 11.4, 13.9, bow=3.4), 10.5, (0.5, 0.04), (shade(VIOLET, 0.94), INDIGO))
    chimney(a, 6.6, 5, -5)
    kit.mesh("WM_ROOF_CRESCENT", humble(a, PLUM))
    round_ = [(-12.6, 13.5), (-10, 13.5), (-5, 13.5), (0, 13.5), (5, 13.4), (9, 11.8), (11.6, 8.6), (12.6, 4), (12.6, -1), (11.4, -12.9), (4, -12.9), (-4, -12.9), (-11.4, -12.9), (-12, 0)]
    a = crown(round_, 13.5, (0.05, 0.05), (SEA, shade(SEA, 1.2)), 3, 1.2, (2.5, 0))
    chimney(a, -7, 4.6, -5)
    kit.mesh("WM_ROOF_ROUNDED", humble(a, DUSK))
    a = crown(two, 11, (0.5, 0.03), (INDIGO, VIOLET))
    for x in (-6.4, 6.4):  # dormers
        a.box((x, 4.2, 6.6), (4.2, 5.4, 5), PALE).add(crown([(-3.2, 4), (0, 4.4), (3.2, 4), (3, -3), (-3, -3)], 3.4, (0.05, 0.6), (VIOLET, VIOLET), 1, 0.7, tips=False), (x, 6.9, 6.4))
        a.add(window(2, 1.9, bars=False)[0], (x, 3.6, 9.1))
    chimney(a, 11, 4.4, -4, 8)
    kit.mesh("WM_ROOF_GALLERY", humble(a, PLUM))
    a = Shape()
    for side in (-1, 1):
        a.add(crown(eaves(6.3, 5.6, 14.3), 13 + side, (0.05, 0.3), (INDIGO, VIOLET) if side < 0 else (VIOLET, INDIGO), 3, 1.6), (side * 9.2, 0, 0))
    kit.mesh("WM_ROOF_TWINS", humble(a, DUSK))
    for name, (build, _, high, door, top, _, looks) in HOMES.items():
        for k, (_, low, up, trim) in zip("AB", looks):
            body, light = build(low, up)
            kit.mesh(f"WM_{name}_{k}", humble(body, trim))
            if k == "A":
                kit.mesh(f"WM_{name}_GLOW", light, solid=False)
            kit.fit(f"WM_{name}_{k}", f"WM_{name}_GLOW")
            z = dict(CRESCENT=10.9, TWINS=9.2 + 0.2).get(name, ZF) - 2.2
            kit.fit(f"WM_{name}_{k}", "WM_DOOR", (door - DOOR_HALF + 0.06, 0.02, z))
            if top:
                kit.fit(f"WM_{name}_{k}", f"WM_ROOF_{top}", (0, high + 1.95, 0))
    pair("WM_END", end_wall())
    kit.mesh("WM_CRYSTAL_GLOW", crystal(0.9, 3.4), solid=False, anim="Hover")

    # Homes and guard houses with a room.
    for name, made in dict(FLOOR=humble(room_floor(), DUSK), BACK=room_back()).items():
        kit.mesh(f"WM_ROOM_{name}", made)
    for k, wall in (("A", FAIR), ("B", SAND), ("C", LAVENDER)):
        for side, name in ((-1, "LEFT"), (1, "RIGHT")):
            kit.mesh(f"WM_ROOM_{name}_{k}", humble(room_side(side, wall), DUSK))
    kit.mesh("WM_ROOM_LIGHT_GLOW", room_light(), solid=False)
    kit.mesh("WM_HEARTH_GLOW", hearth_light(), solid=False, anim="Flicker", effect="Lamp")
    kit.mesh("WM_BEDS", beds())
    kit.mesh("WM_TABLE", table())
    made = over(18.3, "garden")
    pair("WM_OVER_GARDEN", (humble(made[0], PLUM), made[1]))
    made = over(23.4, "bay")
    pair("WM_OVER_BAY", (humble(made[0], PLUM), made[1]))
    made = over(28.4, "balcony")
    pair("WM_OVER_BALCONY", (humble(made[0], PLUM), made[1]))
    pair("WM_OVER_GUARD", over(22.4, "guard"))
    kit.mesh("WM_WATCH", watch(), solid=False)
    kit.mesh("WM_WATCH_GLOW", crystal(2.6, 9), solid=False, anim="Hover", effect="Lamp")
    kit.fit("WM_WATCH", "WM_WATCH_GLOW", (0, 5.4, 0))
    kit.mesh("WM_GUARD_BEDS", guard_beds())
    kit.mesh("WM_RACK", rack())
    kit.mesh("WM_WEAPON", weapon(), solid=False)
    for k in range(4):
        kit.show("WM_RACK", f"WEAPON_{k + 1}", (-2.7 + 1.8 * k, 0.72, 0.15), (1.7, 7, 1.2), "WM_WEAPON", kind="weapon")

    # Shrines.
    kit.mesh("WM_SHRINE_FLOOR", shrine_floor())
    for side, name in ((-1, "LEFT"), (1, "RIGHT")):
        kit.mesh(f"WM_SHRINE_{name}", shrine_side(side))
    kit.mesh("WM_SHRINE_BACK", shrine_back())
    kit.mesh("WM_SHRINE_GLOW", shrine_light(), solid=False)
    kit.mesh("WM_SHRINE_ROOF", crown(eaves(16.4, 15, 11.9), 9.5, (0.34, 0.3), (INDIGO, VIOLET), 2, 1.6, swoop=0.5, tips=False))
    o = [(math.sin(t) * 7, math.cos(t) * 7) for t in np.radians(np.arange(-180, 180, 30))]
    kit.mesh("WM_SHRINE_SPIRE", crown(o, 13, (0.04, 0.04), (VIOLET, INDIGO), 3, 0, swoop=0.2), solid=False, anim="Float")
    kit.mesh("WM_SHRINE_RING", hoop(6.2, 0.7, 8, flat=False, sides=28), solid=False, anim="Roll")
    kit.mesh("WM_SYMBOL", symbol(), solid=False, anim="Hover")
    kit.mesh("WM_BOWL", bowl())
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_LEFT")
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_RIGHT")
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_BACK")
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_GLOW")
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_ROOF", (0, 22.9, 0))
    kit.fit("WM_SHRINE_FLOOR", "WM_SYMBOL", (0, 11.4, -7.4))
    kit.fit("WM_SHRINE_FLOOR", "WM_SHRINE_RING", (0, 11.4, -7.4))
    kit.fit("WM_SHRINE_FLOOR", "WM_BOWL", (0, 0.02, -1))
    kit.fit("WM_SHRINE_FLOOR", "WM_HEARTH_GLOW", (0, 5, -1))

    # The street's own things.
    kit.mesh("WM_PLANTER", planter())
    kit.mesh("WM_BENCH", bench())
    kit.mesh("WM_BARREL", barrel())
    kit.mesh("WM_BARREL_GLOW", Shape().cylinder((0, 0.9, 0), 1.35, 2, LIGHT, 8), solid=False)
    kit.fit("WM_BARREL", "WM_BARREL_GLOW")
    kit.mesh("WM_BUNTING", bunting(), solid=False, anim="Sway")
    kit.mesh("WM_WASHING", washing(), solid=False, anim="Sway")
    kit.free(*[m for m in kit.meshes if m not in ("WM_PLANTER", "WM_BENCH", "WM_BARREL")])  # they stand at the heights worked out here

    every = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))["rows"]
    every = [r for r in every if r["row"] == "lower rows"]
    neighbours(every)
    rows, used, log = lots(every), {}, []
    homes = [r for r in rows if r["kind"] == "home"]
    enter = [r for r in homes if r["wide"] <= 28][:ENTER]

    def put(mesh, r, y, scale=1.0, at=(0, 0, 0), yaw=0):
        x, z = spot(r, at[0] * scale, at[2] * scale)
        kit.place(mesh, x, z, r["yaw"] + yaw, y=y + at[1] * scale, scale=round(scale, 4))

    def room(r, floor, scale, look):
        for part in ("FLOOR", f"LEFT_{look}", f"RIGHT_{look}", "BACK", "LIGHT_GLOW"):
            put(f"WM_ROOM_{part}", r, floor, scale)
        put("WM_DOOR", r, floor, scale, (-DOOR_HALF + 0.1, 0.02, 7.6), 138)  # standing open
        put("WM_HEARTH_GLOW", r, floor, scale, (0, 2.4, -9.2))

    ends = 0
    for r in sorted(rows, key=lambda r: (r not in enter, r["radius"], r["yaw"])):
        wide = r["wide"]
        r["scale"] = scale = wide / 26 if wide <= 28 else wide / 32
        beside = [n for n in r["next"].values() if n]
        if r["kind"] == "faith":
            r["floor"], r["scale"], r["design"] = r["high"] + 0.35, 1.0, "SHRINE"
            put("WM_SHRINE_FLOOR", r, r["floor"])
            put("WM_SHRINE_SPIRE", r, r["floor"], at=(0, r["tall"] - 4.5, 0))
            put("WM_WATCH_GLOW", r, r["floor"], at=(0, (r["tall"] - 4.5 + 32.4) / 2 - 0.6, 0))
            continue
        if r["kind"] == "guard":
            r["floor"], r["design"], r["wall"] = max(r["high"], front_ground(r)) + 0.35, "GUARD", "fair"
            room(r, r["floor"], scale, "A")
            put("WM_OVER_GUARD", r, r["floor"], scale)
            put("WM_WATCH", r, r["floor"], scale, (0, (r["tall"] + 11) / scale, -2))
            put("WM_GUARD_BEDS", r, r["floor"], scale)
            put("WM_RACK", r, r["floor"], scale, (-10.2, 0.02, -2.4), 90)
        elif r in enter:
            r["floor"] = max(r["high"], front_ground(r)) + 0.35
            top, high = min((("GARDEN", 18.3), ("BAY", 23.4), ("BALCONY", 28.4)), key=lambda t: abs(t[1] * scale - r["tall"]))
            looks = [k for k in (("A", "fair"), ("B", "sand"), ("C", "lavender")) if all(n.get("wall") != k[1] for n in beside)]
            look, r["wall"] = min(looks, key=lambda k: used.get(k, 0))
            used[look, r["wall"]] = used.get((look, r["wall"]), 0) + 1
            r["design"] = f"ROOM {top}"
            room(r, r["floor"], scale, look)
            put(f"WM_OVER_{top}", r, r["floor"], scale)
            if top != "GARDEN":
                r["roof"] = min(HIPS, key=lambda c: used.get(c, 0) + 9 * any(n.get("roof") == c for n in beside))
                used[r["roof"]] = used.get(r["roof"], 0) + 1
                put(f"WM_ROOF_{r['roof'].upper()}", r, r["floor"], scale, (0, high + 1.95, 0))
            put("WM_BEDS", r, r["floor"], scale)
            put("WM_TABLE", r, r["floor"], scale)
        else:
            r["floor"] = front_ground(r) + 0.35
            r["design"], look, r["wall"], r["roof"] = choose(r, scale, used)
            put(f"WM_{r['design']}_{look}", r, r["floor"], scale)
            if r["design"] == "BAY":
                put(f"WM_ROOF_{r['roof'].upper()}", r, r["floor"], scale, (0, 25.95, 0))
            if r["design"] == "NEEDLE" and look == "A":
                put("WM_CRYSTAL_GLOW", r, r["floor"], scale, (0, 57.5, 0))
        half, half_back, slant = (NARROW_HALF, 11.4, 4.0) if wide <= 28 else (BROAD_HALF, 14.2, 5.0)
        for side in (-1, 1):  # a wall nobody stands against gets its own face
            if not r["next"][side] and not (r["design"] == "ROUNDED" and side > 0):
                put("WM_END", r, r["floor"], scale, (side * ((half + half_back) / 2 + 0.05), 0, -1.6), side * (90 + slant))
                ends += 1
        if not r["behind"]:
            put("WM_END", r, r["floor"], scale, (0, 0, -12.05), 180)
            ends += 1
    print("ENDS", ends)

    # Benches, planters and casks against the fronts, well clear of every door and step; lines across the alleys.
    doors = {name: row[3] for name, row in HOMES.items()}
    for k, r in enumerate(homes):
        half, door = r["wide"] / 2 / r["scale"], doors.get(r["design"], 0)
        side = -1 if door > 0 else 1 if door < 0 else (1, -1)[k % 2]
        room_ = half - 3.2 - abs(door) if door == 0 else half + abs(door)
        x = side * (half - 4.6) if door else 0
        what = ("WM_BENCH", None, "WM_PLANTER", "WM_BARREL", None)[k % 5]
        if not door or not what or room_ < 12:  # a middle door leaves no free front beside its steps
            continue
        p, q = spot(r, x * r["scale"], 13.6 * r["scale"]), spot(r, x * r["scale"], 15.4 * r["scale"])
        if abs(ground(*p) - ground(*q)) < 1:
            kit.place(what, *p, r["yaw"])
    strung = 0
    for a in homes:
        b = a["alley"].get(1)
        if b:
            p, q = np.array(spot(a, a["wide"] / 2 - 0.3, 6)), np.array(spot(b, -b["wide"] / 2 + 0.3, 6))
            long, y = float(np.hypot(*(q - p))), max(ground(*p), ground(*q)) + 13.4
            kit.place(("WM_BUNTING", "WM_WASHING")[strung % 2], *((p + q) / 2), math.degrees(math.atan2(-(q - p)[1], (q - p)[0])), y=y, scale=round(long / 17, 3))
            strung += 1
    for r in rows:
        log.append(dict(kind=r["kind"], wall=r.get("wall"), roof=r.get("roof"), design=r["design"], at=r["at"], yaw=r["yaw"], wide=r["wide"], tall=r["tall"], floor=round(r["floor"], 2), scale=round(r["scale"], 4), enter=r["kind"] != "home" or r in enter,
                        low=r["low"], high=r["high"], door=doors.get(r["design"], 0), ground=round(ground(*spot(r, doors.get(r["design"], 0) * r["scale"], 15)), 2)))
    views(kit, rows, enter)
    kit.finish()
    if kit.args.render:  # for checking by numbers
        count = {}
        for p in kit.placements:
            count[p["mesh"]] = count.get(p["mesh"], 0) + 1
        print("COUNTS", sorted(((kit.meshes[m]["triangles"] * n, kit.meshes[m]["triangles"], n, m) for m, n in count.items()), reverse=True))
        (pathlib.Path(kit.args.render) / "homes.json").write_text(json.dumps(log, indent=1), encoding="utf-8")


def views(kit, rows, enter):
    """Pictures from where a player stands, and one from the air."""
    def eye(r, x, z, up=5.5):
        p = spot(r, x, z)
        return p[0], max(ground(*p) + up, r["floor"] + up - 2), p[1]

    def look(name, r, a, b, y=11.0, up=5.5):
        p = spot(r, *b)
        kit.view(name, eye(r, *a, up), (p[0], r["floor"] + y, p[1]))
    near = lambda x, z, *kinds: min((r for r in rows if not kinds or r["design"] in kinds or r["kind"] in kinds), key=lambda r: math.hypot(r["at"][0] - x, r["at"][1] - z))  # noqa: E731
    r = near(-655, 596)
    look("street", r, (-24, 26), (40, 14), 9)
    look("close_a", near(-550, 1037, "CRESCENT", "NEEDLE"), (12, 33), (-3, 10), 17)
    look("close_b", near(-435, 618, "SKYROOM", "TERRACE"), (-13, 32), (4, 10), 14)
    look("close_c", near(-670, 510, "ROUNDED", "BAY", "GALLERY"), (12, 32), (-2, 10), 15)
    r = enter[0]
    p, q = spot(r, 0, 7.6), spot(r, 0.5, -9)
    kit.view("room", (p[0], r["floor"] + 7, p[1]), (q[0], r["floor"] + 4, q[1]))
    look("enter", r, (6, 34), (0, 10), 13)
    g_ = near(-431, 527, "guard")
    look("guard", g_, (15, 36), (0, 8), 18)
    p, q = spot(g_, 0, 7.6), spot(g_, -1, -9)
    kit.view("guard_room", (p[0], g_["floor"] + 7, p[1]), (q[0], g_["floor"] + 4, q[1]))
    look("sunny", near(-503, 1063, "CRESCENT", "SKYROOM", "TWINS"), (24, 40), (-6, 10), 14, 9)
    look("twins", near(-580, 564, "TWINS"), (8, 38), (0, 10), 16)
    look("sky", near(-500, 560, "SKYROOM"), (10, 36), (0, 10), 18, 10)
    look("shrine", near(-718, 541, "faith"), (10, 44), (0, 5), 18)
    r = near(-811, 669)
    look("steep", r, (30, 34), (-16, 8), 12)
    look("back", near(-800, 754), (-60, -46), (10, -12), 8, 26)
    c = hill.PLAZA - hill.UP * 60
    kit.view("air", (c[0] - 60, 440, c[1] - 420), (c[0], 255, c[1] - 90))
    kit.view("air_near", (c[0] - 190, 335, c[1] - 130), (c[0] - 215, 258, c[1] + 30))


if __name__ == "__main__":
    main()
