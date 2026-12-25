"""Highwatch, Stormreach: a garrison town built to take lightning. Battered pale stone, heavy hipped roofs of green copper, a
rod on every ridge. Skyline: the Storm Watch, a finned tower with a forked mast round a captive spark. Shop: the Stormwright,
under a great copper coil. Shared parts and town planning: town_wayhaven.py.

A building is a House: its still body, its panes (one glowing mesh), and a list of shared parts that move, glow or open. Doors
and wheels have their origin on the hinge or hub. want() records the motion a part should have where ANIMS has none like it.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from cover_tools import boulder, tuft
from prop_tools import ROOT, Shape, lots, turn
from town_wayhaven import Town, lathe, roof, shade

STONE, DARK, IRON, COPPER, WOOD, SOOT = 0xA9A89E, 0x646C7C, 0x3C414D, 0xB8693C, 0x7A5F45, 0x2B303B
GREEN, GLOW, SPARK, FLAG, TEAL, RED = (0x5A9383, 0x4F8576, 0x669A8A), 0xFFCB66, (0x86D3EE, 0xA6DCEE, 0x6CC6F2), 0xDDA83A, 0x3E6F78, 0x9A3F35
OAK, LIME, HOT = 0x4B3C36, 0xA79F8C, 0xE5952A


class House(Shape):
    def __init__(self):
        super().__init__()
        self.panes, self.parts = Shape(), []

    def part(self, mesh, at, yaw=0, scale=1.0):
        self.parts.append((mesh, at, yaw, scale))

    def merge(self, other, at=(0, 0, 0), yaw=0):
        self.add(other, at, yaw)
        self.panes.add(other.panes, at, yaw)
        self.parts += [(m, tuple(turn(p, yaw) + np.array(at)), y + yaw, k) for m, p, y, k in other.parts]


# ---------------------------------------------------------------- walls and openings
def courses(s, width, depth, y0, y1, holes=(), seed=1, color=STONE, quoin=DARK, odd=0, high=2.9, long=5.2, proud=0.34):
    """Bevelled blocks on a wall that faces +Z. width(y) and depth(y) say where the wall stands. holes (x, y, w, h) stay clear."""
    rng, n = np.random.default_rng(seed), max(1, round((y1 - y0) / high))

    def block(x0, x1, a, b, out, tone):
        s.hull([(x, y, depth(y) - 0.2) for x in (x0, x1) for y in (a, b)] + [(x, y, depth(y) + out) for x in (x0 + 0.17, x1 - 0.17) for y in (a + 0.17, b - 0.17)], tone)
    for j in range(n):
        a, b = y0 + (y1 - y0) * j / n + 0.07, y0 + (y1 - y0) * (j + 1) / n - 0.07
        w = width((a + b) / 2) / 2
        if quoin is not None:
            reach = (2.3, 3.5)[(j + odd) % 2]
            for x in (-1, 1):
                block(*sorted((x * (w + 0.42), x * (w - reach))), a, b, 0.46, shade(quoin, 1.14 - 0.07 * rng.integers(3)))
            w -= reach + 0.12
        runs = [(-w, w)]
        for x, y, hw, hh in holes:
            if y - hh / 2 < b - 0.15 and y + hh / 2 > a + 0.15:
                runs = [r for p, q in runs for r in ((p, min(q, x - hw / 2)), (max(p, x + hw / 2), q)) if r[1] - r[0] > 0.7]
        for p, q in runs:
            m = max(1, round((q - p) / long + rng.uniform(-0.3, 0.3)))
            cut = np.linspace(p, q, m + 1)
            cut[1:-1] += rng.uniform(-0.2, 0.2, m - 1) * (q - p) / m + (j % 2 - 0.5) * 0.5 * (q - p) / m
            for x0, x1 in zip(cut, cut[1:]):
                if rng.uniform() > 0.06:
                    block(x0 + 0.07, x1 - 0.07, a, b, proud * rng.uniform(0.45, 1.15), shade(color, rng.choice([0.9, 0.96, 1.0, 1.03])))


def base(s, w, d, at=(0, 0), seed=1, top=2.4):
    """Battered footing of rough dark slate, 4 studs of it below ground, with a drip course on top."""
    s.box((at[0], (top - 4) / 2, at[1]), (w, top + 4, d), shade(DARK, 0.72))
    for side in range(4):
        wide, deep = (w, d) if side % 2 == 0 else (d, w)
        r = Shape()
        courses(r, lambda y: wide + 0.5 * (top - y), lambda y: deep / 2 + 0.25 * (top - y), -1.4, top - 0.3, (), seed * 7 + side, shade(DARK, 1.02), None, high=1.75, long=4, proud=0.42)
        s.add(r, (at[0], 0, at[1]), side * 90)
    s.box((at[0], top - 0.05, at[1]), (w + 1, 0.55, d + 1), shade(DARK, 1.16))


def window(s, x, y, z, w=2.0, h=5.0, bars=(0, 2), shutters=True):
    """Deep storm window: stone jambs, keystone, sill on corbels, iron bars, shutters folded back. Its pane goes to s.panes."""
    s.box((x, y, z), (w + 0.3, h + 0.3, 0.24), SOOT)
    s.panes.box((x, y, z + 0.18), (w - 0.1, h - 0.1, 0.26), GLOW)
    for e in (-1, 1):
        for k in range(3):
            wide = (0.75, 1.15)[k % 2]
            s.box((x + e * (w / 2 + wide / 2), y + (k - 1) * h / 3, z + 0.3), (wide, h / 3 - 0.08, 1.3), shade(DARK, 1.12 - 0.05 * k))
        s.box((x + e * (w / 2 - 0.05), y - h / 2 - 0.95, z + 0.45), (0.6, 0.8, 1.1), DARK, top=1.2)
        if shutters:
            r = Shape()
            for k in (-1, 1):
                r.box((k * 0.33, 0, 0), (0.6, h - 0.1 * (k > 0), 0.28), shade(TEAL, 0.92 + 0.07 * k))
            for k in (-0.32, 0.32):
                r.box((0, k * h, 0.1), (1.3, 0.34, 0.3), IRON)
            s.add(r, (x + e * (w / 2 + 1.75), y, z + 0.62), e * -20)
    s.box((x, y - h / 2 - 0.3, z + 0.5), (w + 2.4, 0.55, 1.9), shade(DARK, 1.18))
    s.hull([(x + p, y + q, z + d) for p, q in ((-w / 2 - 1.3, h / 2), (w / 2 + 1.3, h / 2), (-w / 2 - 0.7, h / 2 + 1.1), (w / 2 + 0.7, h / 2 + 1.1)) for d in (-0.2, 1.05)], shade(DARK, 1.1))
    s.hull([(x + p, y + q, z + d) for p, q in ((-0.42, h / 2 - 0.12), (0.42, h / 2 - 0.12), (-0.7, h / 2 + 1.45), (0.7, h / 2 + 1.45)) for d in (0, 1.35)], STONE)
    for k in range(bars[0]):
        s.box((x + (k + 1) * w / (bars[0] + 1) - w / 2, y, z + 0.28), (0.24, h, 0.4), IRON)
    for k in range(bars[1]):
        s.box((x, y + (k + 1) * h / (bars[1] + 1) - h / 2, z + 0.27), (w, 0.24, 0.36), IRON)


def lantern(s, at, k=1.0):
    """Cage only; its flame is HW_FLAME_GLOW at the same point."""
    x, y, z = at
    lathe(s, at, [(0.5 * k, -0.7 * k), (1.25 * k, -0.15 * k), (1.25 * k, 0.1 * k)], COPPER, 8)
    for a in range(4):
        t = math.radians(45 + 90 * a)
        s.beam((x + math.sin(t) * k, y, z + math.cos(t) * k), (x + math.sin(t) * 1.15 * k, y + 2.7 * k, z + math.cos(t) * 1.15 * k), 0.2 * k, COPPER)
    lathe(s, at, [(1.6 * k, 2.6 * k), (1.65 * k, 2.85 * k), (0.8 * k, 3.6 * k), (0.4 * k, 3.7 * k), (0.4 * k, 4 * k), (0.05 * k, 4.6 * k)], lambda i, q: GREEN[(i + q) % 3], 8)
    s.part("HW_FLAME_GLOW", at, 0, k)


def entry(s, x, z, leaf="HW_DOOR", k=1.0, y=1.2, canopy=True, steps=True, lamp=1, porch=0):
    """Door at z; porch is how far its stone surround runs back to a wall that stands behind the footing."""
    w, h = 5.4 * k, 8.2 * k
    if porch:
        s.box((x, y + h / 2 - 0.2, z - porch / 2), (w + 3, h + 2.4, porch), shade(DARK, 0.92))
    s.box((x, y + h / 2, z - 0.15), (w + 0.3, h + 0.2, 0.6), SOOT)
    s.part(leaf, (x - w / 2, y, z + 0.28), 0, k)
    for e in (-1, 1):
        for j in range(4):
            wide = (1.1, 1.7)[j % 2]
            s.box((x + e * (w / 2 + wide / 2), y + (j + 0.5) * h / 4, z + 0.25), (wide, h / 4 - 0.08, 1.5), shade(DARK, 1.14 - 0.06 * (j % 3)))
    s.box((x, y + h + 0.6, z + 0.3), (w + 3.6, 1.2, 1.8), shade(DARK, 1.12))
    s.hull([(x + p, y + h + q, z + d) for p, q in ((-0.6, -0.1), (0.6, -0.1), (-0.95, 1.5), (0.95, 1.5)) for d in (0, 1.5)], STONE)
    if steps:
        for j, (wide, deep) in enumerate(((w + 2.4, 2.8), (w + 3.6, 3.9), (w + 4.8, 5))):
            s.box((x, y - 1.9 - j * 0.55, z + deep / 2), (wide, 3.8, deep), shade(DARK, (1.12, 1, 0.9)[j]))
    if canopy:
        lo, hi, out = y + h + 2.2, y + h + 5, 3.9
        s.hull([(x + a * q, p, z + d) for a in (-1, 1) for q, p, d in ((w / 2 + 2.1, lo, -0.3), (w / 2 + 2.1, lo, out - 0.3), (w / 2 + 2.1, lo + 0.4, out - 0.3), (w / 2 + 1.6, hi - 0.3, -0.3))], shade(GREEN[1], 0.7))
        for a, b in ((0, 0.52), (0.48, 1)):
            q = [(x + e * (w / 2 + 2.5 - 0.6 * t), lo + 0.4 + (hi - lo - 0.4) * t, z + out * (1 - t)) for t in (a, b) for e in (-1, 1)]
            sheets(s, *q, 4 if a else 5, np.random.default_rng(int(k * 100) + int(a * 10)), thick=0.32, start=int(a * 9))
        for e in (-1, 1):
            q = x + e * (w / 2 + 1.4)
            for a, b in (((lo - 3.2, 0.7), (lo - 1.4, 1.2)), ((lo - 1.4, 1.2), (lo - 0.1, 2.9))):
                s.beam((q, a[0], z + a[1]), (q, b[0], z + b[1]), 0.5, COPPER, 5)
    if lamp:
        q, p = x + lamp * (w / 2 + 3), y + h * 0.62
        s.box((q, p + 2.2, z + 0.4), (0.9, 1.8, 0.5), IRON)
        s.beam((q, p + 2.8, z + 0.5), (q, p + 3.1, z + 2.1), 0.3, IRON)
        lantern(s, (q, p, z + 1.7), 0.68)


def face(d, h, y, top=0.92):
    return d / 2 * (1 - (1 - top) * y / h)


def walls(s, w, d, h, openings, top=0.92, y0=2.7, seed=1, at=(0, 0), color=STONE):
    """Four leaning walls of coursed stone on a dark footing. openings: side (0 front, 1 right, 2 back, 3 left) to a list of
    (x, y, w, h, bars, shutters) windows; a door only leaves its hole, as (x, 'door', w)."""
    base(s, w + 0.8, d + 0.8, at, seed)
    s.box((at[0], h / 2, at[1]), (w, h, d), shade(color, 0.8), top=top)
    for side in range(4):
        wide, deep = (w, d) if side % 2 == 0 else (d, w)
        r, holes = House(), []
        for o in openings.get(side, ()):
            if o[1] == "door":
                holes.append((o[0], 5.5, o[2] + 3, 13))
                continue
            x, y, ww, hh, bars, shut = o
            window(r, x, y, face(deep, h, y, top) + 0.05, ww, hh, bars, shut)
            holes.append((x, y + 0.2, ww + 1.7, hh + 2.6))
        courses(r, lambda y: wide * (1 - (1 - top) * y / h), lambda y: face(deep, h, y, top), y0, h, holes, seed * 9 + side, color, odd=side % 2, long=4.8 if side == 0 else 6)
        s.merge(r, (at[0], 0, at[1]), side * 90)


# ---------------------------------------------------------------- roofs and what stands on them
def sheets(s, a, b, c, d, n, rng, thick=0.45, start=0, colors=GREEN):
    """Copper sheets lapped over the next course down. a to b is the lower edge and c to d the upper, left to right seen from outside."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    up = np.cross(b - a, (c + d) / 2 - a)
    up /= np.linalg.norm(up)
    u = np.linspace(0, 1, n + 1)
    u[1:-1] += rng.uniform(-0.12, 0.12, n - 1) / n
    for k in range(n):
        low, high = [a + (b - a) * q for q in u[k:k + 2]], [c + (d - c) * q for q in u[k:k + 2]]
        fall = (low[0] + low[1] - high[0] - high[1]) / 2
        fall *= rng.uniform(-0.05, 0.45) / np.linalg.norm(fall)
        t = thick * rng.uniform(0.75, 1.3)
        tone = shade(COPPER, 0.86) if rng.uniform() < 0.035 else shade(colors[(k + start) % len(colors)], rng.uniform(0.93, 1.06))
        s.hull([p + fall + up * h for p in low for h in (-0.12, t)] + [p + up * h for p in high for h in (-0.12, 0.1)], tone)


def hip(s, at, w, d, ridge, rise, rows=4, over=2.6, flare=0.62, wide=5, seed=1, tails=4.2):
    """Heavy hipped roof in lapped copper, rafter tails under the eave, capped hips, a crested ridge along X."""
    x, y, z = at
    rng, eave = np.random.default_rng(seed), (w / 2 + over, d / 2 + over)
    s.hull([(x + a * (eave[0] - 0.4), y + h, z + b * (eave[1] - 0.4)) for a in (-1, 1) for b in (-1, 1) for h in (-0.5, 0.5)], shade(DARK, 0.86))
    s.hull([(x + a * eave[0], y + h, z + b * eave[1]) for a in (-1, 1) for b in (-1, 1) for h in (0.1, 0.6)], WOOD)
    for side in range(4):  # rafter tails
        long, out = (w, eave[1]) if side % 2 == 0 else (d, eave[0])
        r, n = Shape(), round(long / tails)
        for k in range(n + 1):
            r.hull([((k / n - 0.5) * long * 0.97 + e, q, p) for e in (-0.32, 0.32) for q, p in ((-0.4, out - over - 0.3), (-1.5, out - over - 0.3), (-0.4, out - 0.7), (-0.8, out - 0.7))], shade(WOOD, 0.86 + 0.1 * (k % 2)))
        s.add(r, at, side * 90)

    def half(t):
        return eave[0] * (1 - t) + ridge / 2 * t, eave[1] * (1 - t) + 0.35 * t, y + 0.6 + rise * (t * (1 - flare * 0.35) + flare * 0.35 * t * t)
    line = [half(k / rows) for k in range(rows + 1)]
    for k, ((a0, b0, h0), (a1, b1, h1)) in enumerate(zip(line, line[1:])):
        s.hull([(x + i * a, h, z + j * b) for i in (-1, 1) for j in (-1, 1) for a, b, h in ((a0 - 0.2, b0 - 0.2, h0 - 0.1), (a1, b1, h1))], shade(GREEN[1], 0.8))
        for e in (1, -1):
            sheets(s, (x - e * a0, h0, z + e * b0), (x + e * a0, h0, z + e * b0), (x - e * a1, h1, z + e * b1), (x + e * a1, h1, z + e * b1), max(2, round(2 * a0 / wide)), rng, start=k)
            sheets(s, (x + e * a0, h0, z + e * b0), (x + e * a0, h0, z - e * b0), (x + e * a1, h1, z + e * b1), (x + e * a1, h1, z - e * b1), max(1, round(2 * b0 / wide)), rng, start=k + 1)
            for j in (-1, 1):
                s.beam((x + e * a0, h0 + 0.35, z + j * b0), (x + e * a1, h1 + 0.35, z + j * b1), 0.85, shade(COPPER, 1 - 0.06 * (k % 2)), 5)
    top = line[-1][2]
    s.box((x, top + 0.1, z), (ridge + 1.6, 0.9, 1.5), shade(COPPER, 0.92))
    n = max(3, round(ridge / 2))
    for k in range(n):  # crest
        q = x + (k + 0.5) / n * ridge - ridge / 2
        s.hull([(q - 0.62, top + 0.5, z - 0.16), (q + 0.62, top + 0.5, z - 0.16), (q - 0.62, top + 0.5, z + 0.16), (q + 0.62, top + 0.5, z + 0.16), (q, top + 1.7, z)], COPPER)
    for e in (-1, 1):
        lathe(s, (x + e * (ridge / 2 + 0.6), top + 0.4, z), [(0.5, 0), (0.95, 0.6), (0.7, 1.2), (0.08, 2.4)], COPPER, 8)
    for e in (-1, 1):  # gutter and its two pipes
        s.beam((x - eave[0] - 0.2, y + 0.35, z + e * (eave[1] + 0.35)), (x + eave[0] + 0.2, y + 0.35, z + e * (eave[1] + 0.35)), 0.8, shade(COPPER, 0.85), 6)
    return top


def pipe(s, x, z, y0, y1, out, wall):
    """Down-pipe on a wall that faces +Z: from the gutter out studs away, in to the wall, down to a shoe."""
    pts = [(x, y1, out), (x, y1 - 2, wall + 0.7), (x, y0 + 0.8, wall + 1.5), (x, y0, wall + 2.6)]
    for a, b in zip(pts, pts[1:]):
        s.beam(a, b, 0.7, shade(COPPER, 0.85), 6)
    for y in np.linspace(y0 + 2.5, y1 - 3, 3):
        s.box((x, y, wall + 0.9), (1.05, 0.4, 1.5), IRON)


def rod(s, x, y, z, h=12, balls=2, size=1.0):
    """Lightning rod: copper spheres and glass discs on an iron mast, forked round a tip that glows."""
    lathe(s, (x, y, z), [(1.3 * size, -0.8), (1.3 * size, 0.2 * size), (0.7 * size, 0.7 * size)], IRON, 8)
    s.cylinder((x, y, z), 0.42 * size, h * 0.72, IRON, 8, 0.28 * size)
    for k in range(balls):
        r, q = (1.25 - k * 0.28) * size, y + h * (0.24 + k * 0.22)
        lathe(s, (x, q, z), [(r * 0.35, -r * 0.95), (r * 0.85, -r * 0.6), (r * 1.05, 0), (r * 0.85, r * 0.6), (r * 0.35, r * 0.95)], lambda i, k_: shade(COPPER, 0.86 + 0.1 * i), 10)
        for e in (-1.5, 1.5):
            lathe(s, (x, q + e * r, z), [(r * 0.35, -0.16 * size), (r * 0.72, 0), (r * 0.35, 0.16 * size)], 0x5B8FA0, 8)
    lathe(s, (x, y + h * 0.7, z), [(0.4 * size, -0.4 * size), (0.75 * size, 0), (0.4 * size, 0.4 * size)], COPPER, 8)
    for a in (0, 120, 240):
        t = math.radians(a)
        pts = [(0.3, 0.69), (1.35, 0.77), (1.5, 0.88), (0.95, 1.0)]
        for k, ((p, q), (m, n)) in enumerate(zip(pts, pts[1:])):
            s.beam(*((x + math.sin(t) * r * size, y + h * v, z + math.cos(t) * r * size) for r, v in ((p, q), (m, n))), (0.36 - 0.06 * k) * size, shade(COPPER, 0.95 + 0.08 * k), 5)
    s.part("HW_ROD_TIP_GLOW", (x, y + h * 0.87, z), 0, size * max(1, h / 14 / size))


def flue(s, x, z, y0, y1, r=1.2):
    """Copper stove pipe. The turning cowl on it carries the smoke."""
    s.cylinder((x, y0, z), r, y1 - y0, shade(COPPER, 0.88), 10)
    lathe(s, (x, y0, z), [(r + 1.1, (y1 - y0) * 0.36), (r + 0.1, (y1 - y0) * 0.36 + 0.9)], GREEN[1], 10)
    for k in (0.6, 0.94):
        lathe(s, (x, y0 + (y1 - y0) * k, z), [(r, -0.4), (r + 0.25, -0.3), (r + 0.25, 0.3), (r, 0.4)], IRON, 10)
    s.part("HW_COWL", (x, y1, z), 0, r / 1.2)


def bolt(size, color=FLAG, thick=0.5):
    """Lightning flash, facing +Z, middle at the origin."""
    s = Shape()
    for pts in (((0.25, 1), (0.75, 1), (0.12, -0.02), (-0.42, 0.12)), ((-0.3, 0.12), (0.52, 0.2), (0.42, 0.02), (-0.12, -0.06)), ((0.08, 0.12), (0.5, 0.2), (-0.4, -1.05))):
        s.hull([(x * size, y * size, z) for x, y in pts for z in (0, thick)], color)
    return s


def bez(s, at, r, sides=16):
    """The garrison's sign on a wall that faces +Z: a flash in a riveted copper ring."""
    x, y, z = at
    s.cylinder((x, y, z), r, 1.1, COPPER, sides, pitch=90)
    s.cylinder((x, y, z + 0.5), r * 0.82, 0.9, IRON, sides, pitch=90)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        s.box((x + math.sin(a) * r * 0.91, y + math.cos(a) * r * 0.91, z + 1.1), (r * 0.12, r * 0.12, 0.4), shade(COPPER, 1.2))
    s.add(bolt(r * 0.68, FLAG, 0.4), (x, y, z + 1.3))


def barrel(s, x, z, y=0.0, k=1.0, lid=True):
    lathe(s, (x, y, z), [(1.15 * k, -0.3), (1.45 * k, 1.5 * k), (1.15 * k, 3.3 * k)], lambda i, q: shade(WOOD, (0.92, 1.05, 1.12)[(q + i) % 3]), 10)
    for h, r in ((0.7, 1.4), (2.3, 1.42)):
        lathe(s, (x, y + h * k, z), [(r * k, -0.18), (r * k + 0.08, 0), (r * k, 0.18)], IRON, 10)
    s.cylinder((x, y + 3.2 * k, z), 1.2 * k, 0.25, shade(WOOD, 0.8 if lid else 0.5), 10)


# ---------------------------------------------------------------- buildings
def blockhouse():
    s = House()
    long, short = (2, 5, (0, 2), True), (4, 4.4, (1, 1), True)
    walls(s, 28, 22, 15, {0: [(-4, "door", 5.4), (6, 7.6, *short)], 1: [(0, 8, *long)], 2: [(-6, 8, *long), (6, 8, *long)], 3: [(0, 8, *long)]}, seed=1)
    for x in (-1, 1):
        for z in (-1, 1):  # raking buttresses, each in three stones
            for k, (y0, y1, g0, g1) in enumerate(((-4, 2, 3, 2.7), (2.2, 7.4, 2.4, 1.0), (7.6, 12.8, 0.8, -0.7))):
                s.hull([(x * (14 + a), y, z * (11 + b)) for y, g in ((y0, g0), (y1, g1)) for a, b in ((g, g), (g, g - 4.4), (g - 4.4, g))], shade(DARK, 1.06 - 0.05 * k))
    entry(s, -4, 12.05, porch=1.9)
    hip(s, (0, 15.4, 0), 25.8, 20.3, 9, 11, seed=1)
    r = Shape()
    pipe(r, 8.6, 0, 1.4, 15.6, 13.1, 10.4)
    s.add(r, yaw=180)
    rod(s, 0, 26.6, 0, 13)
    flue(s, -7, -4, 19, 28)
    for k, (x, y) in enumerate(((0, 0), (1, 0), (2, 0), (0.5, 0.85), (1.5, 0.85), (1, 1.7))):  # split logs under the eave
        s.cylinder((9.4 + x * 1.25, 1 + y * 1.1, 11.2), 0.6, 2.8, shade(WOOD, (0.9, 1.05, 1.2)[k % 3]), 7, pitch=90)
    s.box((10.6, 0, 12.6), (4.6, 0.8, 2.6), DARK)
    return s


def roundhouse():
    """Turret home with a conical cap and a lean-to."""
    s, n = House(), 10
    wall = lambda y: 11.4 - (y - 2) / 22  # noqa: E731
    flat, half = math.cos(math.pi / n), math.sin(math.pi / n)
    lathe(s, (0, 0, 0), [(13, -4), (12.4, 1.9)], shade(DARK, 0.72), n)
    lathe(s, (0, 0, 0), [(13, 1.9), (13, 2.5), (11.4, 2.6)], shade(DARK, 1.16), n)
    for k in range(n):
        r = Shape()
        courses(r, lambda y: 2 * (12.9 - 0.18 * y) * half, lambda y: (12.6 - 0.18 * y) * flat, -1.4, 2, (), 160 + k, shade(DARK, 1.02), None, high=1.7, long=4, proud=0.42)
        s.add(r, yaw=36 * k)
    lathe(s, (0, 0, 0), [(11.4, 2), (10.4, 24)], shade(STONE, 0.8), n)
    seen = {72: (7.6,), 144: (7.6, 18), 216: (18,), 0: (18,), 288: (18,)}
    for k in range(n):
        r, holes = House(), [(0, 13.3, 9, 1.6)]
        for y in seen.get(36 * k, ()):
            window(r, 0, y, wall(y) * flat + 0.05, 1.9, 4.4, shutters=y > 10)
            holes.append((0, y + 0.2, 3.7, 7))
        if k == 0:
            holes.append((0, 5.5, 9, 13))
        if 36 * k != 252:  # the lean-to stands there
            courses(r, lambda y: 2 * wall(y) * half, lambda y: wall(y) * flat, 2.7, 22, holes, 60 + k, quoin=None, high=3.1, long=4.4)
        s.merge(r, yaw=36 * k)
    lathe(s, (0, 0, 0), [(10.9, 12.6), (11.7, 13), (11.7, 13.8), (10.8, 14)], shade(DARK, 1.08), n)
    lathe(s, (0, 0, 0), [(10.2, 22), (11.4, 23.4), (12.6, 24.6), (12.6, 25.6)], lambda i, k: shade(DARK, 1.12 - 0.05 * i), n)
    for k in range(20):
        r = Shape().hull([(e, y, z) for e in (-0.4, 0.4) for y, z in ((21.4, 9.8), (24.6, 9.8), (24.6, 12.9), (23.8, 12.9))], shade(DARK, 0.9))
        s.add(r, yaw=18 * k)
    entry(s, 0, 12.75, porch=2.6)
    cone = [(14.6, 25.6), (11.9, 28.8), (9.7, 32.4), (7.7, 36.4), (5.4, 41), (3.0, 45.4), (0.9, 49)]
    lathe(s, (0, 0, 0), [(14.4, 25.2), *((r - 0.25, y + 0.2) for r, y in cone)], shade(GREEN[1], 0.8), n)
    rng = np.random.default_rng(8)
    for k in range(n):
        r = Shape()
        for j, ((r0, y0), (r1, y1)) in enumerate(zip(cone, cone[1:])):
            q = [(e * a * half, y, a * flat) for a, y in ((r0, y0), (r1, y1)) for e in (-1, 1)]
            sheets(r, *q, 2 if j < 3 else 1, rng, start=k + j)
        s.add(r, yaw=36 * k)
    lathe(s, (0, 48.4, 0), [(1.3, -0.6), (1.6, 0), (1.3, 0.8), (0.5, 1.4)], COPPER, 10)
    rod(s, 0, 48.6, 0, 11)
    # Lean-to, wood store and kitchen.
    r = House()
    walls(r, 11, 12, 10.6, {0: [(0, 6.2, 2.4, 3.4, (1, 1), False)], 3: [(0, 6, 2, 3.2, (0, 1), False)]}, 0.95, seed=4)
    s.merge(r, (-14, 0, -1))
    s.hull([(x, y, z) for x, y in ((-20.6, 9.4), (-20.6, 10.4), (-8.4, 14), (-8.4, 15)) for z in (-8, 6)], shade(GREEN[1], 0.75))
    for j in range(3):
        a, b = (np.array((-21 + 12.8 * t, 10.5 + 4.6 * t)) for t in (j / 3, (j + 1) / 3))
        sheets(s, (a[0], a[1], -8.4), (a[0], a[1], 6.4), (b[0], b[1], -8.4), (b[0], b[1], 6.4), 4, rng, start=j)
    flue(s, -15, -4.6, 11, 21, 1.0)
    barrel(s, -10.6, 7.4)
    barrel(s, -13.4, 7.6, 0, 0.8, False)
    return s


def barracks():
    """Two floors over an arcade. Its roof is a mesh of its own."""
    s, w, d = House(), 48, 22
    base(s, w + 0.8, d + 0.8, seed=5)
    s.box((0, 12.6, -2), (w - 0.4, 21.2, d - 4), shade(STONE, 0.72))
    s.box((0, 17.8, 0), (w, 11, d), shade(STONE, 0.8))
    s.box((0, 12.4, 0), (w + 1, 0.7, d + 1), shade(DARK, 1.16))
    s.box((0, 13.1, 0), (w + 0.5, 0.8, d + 0.5), DARK)
    for side in range(4):  # upper floor, then the ends and back of the lower one
        wide, deep = (w, d) if side % 2 == 0 else (d, w)
        r, at = House(), (-18.7, -11.2, -3.7, 3.7, 11.2, 18.7) if side % 2 == 0 else (-5, 5)
        for x in at:
            window(r, x, 17.9, deep / 2 + 0.05, 2.2, 4.8, shutters=side == 0)
        courses(r, lambda y: wide, lambda y: deep / 2, 13.6, 23.2, [(x, 18.1, 4, 7.4) for x in at], 70 + side, odd=side % 2, long=5 if side == 0 else 7)
        if side:
            low = (5,) if side == 1 else (-5,) if side == 3 else ()
            for x in low:
                window(r, x, 7.6, deep / 2 + 0.05, 2.2, 4.8, shutters=False)
            courses(r, lambda y: wide, lambda y: deep / 2 - (0.0 if side == 2 else 0.2), 2.7, 11.9, [(x, 7.8, 4, 7.4) for x in low], 80 + side, odd=side % 2, high=2.6, long=7.4 if side == 2 else 5)
        s.merge(r, yaw=side * 90)
    for x in (-23.1, 23.1):
        s.box((x, 7.4, 9), (1.4, 9.8, 3.8), shade(STONE, 0.8))
    for k in range(7):  # arcade: coursed piers, arches in cut stones
        x = -22.4 + k * 7.47
        for j in range(4):
            s.box((x, 3.5 + j * 1.72, d / 2 - 1.4), (2.5 - 0.16 * (j % 2), 1.62, 2.9 - 0.16 * (j % 2)), shade(DARK, 1.18 - 0.06 * ((j + k) % 3)))
        s.box((x, 9.4, d / 2 - 1.4), (3.1, 0.7, 3.5), shade(DARK, 0.92))
        if k < 6:
            for e in range(5):
                a, b = math.pi * e / 5, math.pi * (e + 1) / 5
                p = [(x + 3.735 - math.cos(t) * (2.45 + o), 9.7 + math.sin(t) * (1.75 + o * 0.62)) for t in (a, b) for o in (0, 1.5)]
                s.hull([(q, min(y, 12.3), z) for q, y in p for z in (8.2, 11.0 + 0.2 * (e == 2))], shade(STONE, 1.03 if e == 2 else 0.94 + 0.05 * (e % 2)))
            s.hull([(q, y, z) for q, y in ((x + 1.1, 11.2), (x + 6.3, 11.2), (x + 1.1, 12.4), (x + 6.3, 12.4)) for z in (8.4, 10.6)], shade(STONE, 0.86))
    for x in (-18.7, -11.2, 11.2, 18.7):
        window(s, x, 7.4, 7, 3, 3.8, (1, 1), False)
    for x in (-3.735, 3.735):
        entry(s, x, 7.1, "HW_DOOR", 0.86, 2.4, False, False, 0)
    for x in (-7.47, 0, 7.47):  # lamps between the arches
        s.beam((x, 8.6, 11.2), (x, 8.9, 12.9), 0.3, IRON)
        lantern(s, (x, 6.2, 12.7), 0.62)
    for j in range(3):
        s.box((0, 0.6 - j * 0.6, 11.4 + (j + 1) * 0.6), (15 + j * 2, 2.4, 1.2 * (j + 1)), shade(DARK, 1.1 - 0.09 * j))
    for x in (-15, 15):
        s.box((x, 22.4, 11.7), (3.8, 0.5, 0.9), IRON)
        s.part("HW_PENNANT", (x, 22.4, 12.3))
    s.part("HW_BARRACKS_ROOF", (0, 0, 0))
    return s


def barracks_roof():
    s, w, d = House(), 48, 22
    top = hip(s, (0, 23.8, 0), w - 1, d - 1, 30, 12, 4, seed=5, wide=5, tails=4)
    for x in (-14, 0, 14):
        s.box((x, 28, 7.6), (5, 6, 6), shade(STONE, 0.86))
        for e in (-1, 1):
            s.box((x + e * 2.4, 28, 10.4), (0.8, 6, 1), shade(DARK, 1.1))
        window(s, x, 28.4, 10.6, 2.6, 3.2, (1, 1), False)
        roof(s, (x, 0, 6.8), 9.8, [(4.2, 30.2), (2.2, 32), (0, 34.6)], GREEN, COPPER, 0.5, 2, 90, 0.7)
        lathe(s, (x, 34.8, 11.6), [(0.5, 0), (0.75, 0.6), (0.08, 2)], COPPER, 6)
    for x in (-15.6, 15.6):
        rod(s, x, top, 0, 12)
    flue(s, 7, -4, 30, 40, 1.4)
    flue(s, -7, -4, 30, 38.6, 1.2)
    return s


def bunker():
    """Barrel-vaulted storm store, half roof."""
    s, w, d = House(), 32, 20
    line = [(11.4, 3.4), (11.5, 6.4), (10.9, 9.8), (9.4, 13), (7.1, 15.9), (3.9, 18.2), (0, 19.1)]
    base(s, d + 0.8, w + 0.4, seed=6)
    s.box((0, 5, 0), (d - 1, 7, w - 1.4), shade(STONE, 0.8))
    s.hull([(e * (a - 0.5), b - 0.4, z) for a, b in line for e in (-1, 1) for z in (-w / 2 + 0.7, w / 2 - 0.7)], shade(STONE, 0.8))
    rng = np.random.default_rng(6)
    for e in (0, 180):
        r = Shape()
        for (a, b), (c, f) in zip(line, line[1:]):  # sheets run the length of the vault, five bays between the ribs
            for k in range(6):
                z = -w / 2 - 0.4 + (w + 0.8) * np.array((k, k + 1)) / 6
                sheets(r, (a, b, z[1]), (a, b, z[0]), (c, f, z[1]), (c, f, z[0]), 1, rng, 0.5, k + int(a))
        s.add(r, yaw=e)
    for z in (-10.8, 0, 10.8):  # copper ribs with bolted feet
        for q in (-1, 1):
            for (a, b), (c, e) in zip(line, line[1:]):
                s.beam((q * (a + 0.55), b + 0.4, z), (q * (c + 0.55 * (c > 0)), e + 0.55, z), 1.25, shade(COPPER, 0.95), 5)
            s.box((q * 12.1, 2.6, z), (1.9, 2.6, 2.6), IRON, top=0.8)
    s.box((0, 19.8, 0), (1.3, 0.8, w + 1.6), COPPER)
    for e in (1, -1):  # end walls in cut stone under a ring of voussoirs
        r = House()
        half = lambda y: float(np.interp(y, [p[1] for p in line], [p[0] for p in line])) - 1.5  # noqa: E731
        holes = [(0, 5.4, 8.4, 12.6), (-6.3, 6.8, 3.4, 6.4), (6.3, 6.8, 3.4, 6.4), (0, 14.4, 5, 5)] if e > 0 else [(0, 9.2, 4.8, 7.6)]
        courses(r, lambda y: 2 * half(y), lambda y: w / 2 - 0.7, 2.7, 17, holes, 90 + e, quoin=None, long=3.6)
        fine = [(q * a, b) for q in (-1, 1) for a, b in (line if q < 0 else line[::-1])]
        for k, ((a, b), (c, f)) in enumerate(zip(fine, fine[1:])):
            if (a, b) != (c, f):
                r.hull([(p * t, 3.4 + (y - 3.4) * t, z) for p, y in ((a, b), (c, f)) for t in (0.87, 1.0) for z in (w / 2 - 0.9, w / 2 + 0.35)], shade(DARK, 1.12 - 0.08 * (k % 2)))
        if e > 0:
            entry(r, 0, w / 2 + 0.75, "HW_DOOR", 1.0, canopy=False, lamp=0, porch=1.6)
            for x in (-6.3, 6.3):
                window(r, x, 6.6, w / 2 - 0.6, 1.8, 3.8, shutters=False)
            bez(r, (0, 14.4, w / 2 - 0.6), 2.4)
        else:
            window(r, 0, 9, w / 2 - 0.6, 3, 5, (1, 2), False)
        s.merge(r, yaw=0 if e > 0 else 180)
    rod(s, 0, 20, -8, 11)
    rod(s, 0, 20, 8, 11)
    s.cylinder((0, 19.4, 0), 0.35, 4, IRON, 6)
    s.part("HW_VANE", (0, 23.4, 0))
    return s


def coil(s, x, y, z, h, r, turns=7, size=2.2):
    """Copper coil round a dark core, its captive spark (a part of its own) held in four claws."""
    s.cylinder((x, y, z), r * 0.62, h, IRON, 12, r * 0.5)
    for k in range(turns):
        t = (k + 0.5) / turns
        q, v = r * (1 - 0.28 * t), h / turns
        lathe(s, (x, y + h * t, z), [(q * 0.8, -v * 0.36), (q * 0.97, -v * 0.24), (q, 0), (q * 0.97, v * 0.24), (q * 0.8, v * 0.36)], lambda i, k_: shade(COPPER, (0.74, 0.96, 1.1, 1.18)[i]), 16)
    top = y + h
    lathe(s, (x, top, z), [(r * 0.5, 0), (r * 0.9, 0.4 * size), (r * 0.95, 0.6 * size), (r * 0.8, 0.8 * size), (r * 0.4, size)], lambda i, k: GREEN[(i + k) % 3], 16)
    for a in (0, 90, 180, 270):
        t = math.radians(a + 45)
        pts = [(r * 0.7, 0.6), (size * 1.6, size * 1.2), (size * 1.85, size * 2.4), (size * 1.5, size * 3.7), (size * 0.5, size * 5)]
        for k, ((p, q), (m, n)) in enumerate(zip(pts, pts[1:])):
            s.beam((x + math.sin(t) * p, top + q, z + math.cos(t) * p), (x + math.sin(t) * m, top + n, z + math.cos(t) * m), size * (0.3 - 0.035 * k), IRON, 5)
    s.part("HW_COIL_SPARK_GLOW", (x, top + size * 2.6, z), 0, size / 3)


def stormwright():
    """The shop. The coil on its roof is a mesh of its own."""
    s, top = House(), 0.93
    side = (9, 2, 5, (0, 2), True)
    walls(s, 44, 28, 18, {0: [(0, "door", 6), (-12.6, 8.6, 9, 5.6, (3, 1), False), (12.6, 8.6, 9, 5.6, (3, 1), False)], 1: [(0, *side)], 2: [(-12, *side), (12, *side)], 3: [(0, *side)]}, top, seed=7)
    for x in (-23.4, 23.4):
        for z in (-1, 1):
            for k, (y0, y1, g0, g1) in enumerate(((-4, 2.6, 3.4, 3), (2.8, 9.4, 2.7, 0.9), (9.6, 16, 0.7, -1.3))):
                s.hull([(x + a, y, z * (14 + b)) for y, g in ((y0, g0), (y1, g1)) for a in (-1.6, 1.6) for b in (g, -2.4)], shade(DARK, 1.08 - 0.05 * k))
    entry(s, 0, 15.05, "HW_DOOR_HOT", 1.1, porch=1.9)
    for x in (-1, 1):  # open counters under awnings
        q = x * 12.6
        for e in (-5.8, 5.8):
            s.cylinder((q + e, -2, 20.6), 0.34, 13.2, IRON, 8)
            lathe(s, (q + e, 0, 20.6), [(0.9, -1), (0.8, 0.6), (0.45, 1)], DARK, 8)
            s.beam((q + e, 11, 20.6), (q + e, 13.2, 13), 0.4, IRON)
        s.beam((q - 6, 11, 20.6), (q + 6, 11, 20.6), 0.4, IRON)
        s.part("HW_SHOP_AWNING", (q, 13.5, 13))
    bez(s, (0, 21, 14.1), 4.8, 20)
    s.box((0, 20.4, 12.2), (13, 10, 4), shade(STONE, 0.8))
    r = House()
    courses(r, lambda y: 13, lambda y: 14.2, 17, 25, [(0, 21, 10, 10)], 71, quoin=None, long=2.4)
    s.merge(r)
    s.hull([(x, y, z) for x, y in ((-7.4, 25.2), (7.4, 25.2), (-4.4, 28.4), (4.4, 28.4)) for z in (8, 15.4)], shade(GREEN[2], 0.8))
    rng = np.random.default_rng(3)
    for e in (1, -1):
        sheets(s, (e * 7.8, 25, 15.8 if e > 0 else 8), (e * 7.8, 25, 8 if e > 0 else 15.8), (e * 4.3, 28.6, 15.8 if e > 0 else 8), (e * 4.3, 28.6, 8 if e > 0 else 15.8), 3, rng, 0.35)
    s.box((0, 28.8, 11.9), (9.4, 0.8, 8.2), COPPER)
    hip(s, (0, 18.4, -0.6), 40.6, 25.6, 22, 9, 3, seed=7, wide=5, tails=4.2)
    flue(s, -19, -8, 20, 34, 1.7)
    # Hanging sign over the corner.
    s.beam((21.6, 15, 14.4), (21.6, 15.4, 19.6), 0.45, IRON)
    s.beam((21.6, 12.6, 14.6), (21.6, 15.2, 17.8), 0.3, IRON)
    s.part("HW_SIGN", (21.6, 15.1, 18))
    s.part("HW_STORMWRIGHT_COIL", (0, 0, 0))
    return s


def stormwright_coil():
    s = House()
    s.box((0, 27, -0.6), (17.4, 6, 11.4), shade(STONE, 0.8))
    for side in range(4):
        wide, deep = (17.4, 11.4) if side % 2 == 0 else (11.4, 17.4)
        r = House()
        courses(r, lambda y: wide, lambda y: deep / 2, 25, 29.6, (), 30 + side, odd=side % 2, high=2.2, long=3.4)
        s.merge(r, (0, 0, -0.6), side * 90)
    s.box((0, 30.2, -0.6), (20, 0.9, 14), DARK)
    s.box((0, 30.9, -0.6), (18.6, 0.6, 12.6), COPPER)
    coil(s, 0, 31, -0.6, 21.6, 7, 9, 3)
    s.part("HW_COIL_RING", (0, 58, -0.6))
    for x in (-15, 15):
        lathe(s, (x, 24, -0.6), [(3.6, -1.5), (3.6, 0.6), (3, 1.2)], DARK, 12)
        coil(s, x, 25, -0.6, 9, 3, 5, 1.5)
        e = math.copysign(1, x)  # cables slung from the great coil to the small ones, on glass
        pts = [(e * 5.4, 49), (e * 8.2, 43.6), (e * 11, 40), (e * 13.4, 38.2), (e * 15, 36.4)]
        for (a, b), (c, f) in zip(pts, pts[1:]):
            s.beam((a, b, -0.6), (c, f, -0.6), 0.42, IRON, 5)
        for a, b in (pts[1], pts[3]):
            lathe(s, (a, b - 0.5, -0.6), [(0.3, 0), (0.75, 0.3), (0.75, 0.6), (0.3, 1)], 0x5B8FA0, 8)
    return s


SHAFT = [(16.4, 3), (13, 30), (11.2, 58), (11, 80)]
COS8, SIN8 = math.cos(math.pi / 8), math.sin(math.pi / 8)


def girth(y):
    return float(np.interp(y, [p[1] for p in SHAFT], [p[0] for p in SHAFT]))


def stormwatch():
    """Skyline landmark, 158 studs. This is the shaft; stormwatch_head() is the rest."""
    s = House()
    lathe(s, (0, 0, 0), [(21.6, -4), (20.8, 2.5), (21.4, 2.6), (21.4, 3.4), (17, 3.6)], lambda i, k: shade(DARK, 1.14 if i > 0 else 0.72), 8)
    for k in range(8):
        r = Shape()
        courses(r, lambda y: 2 * (21.2 - 0.12 * y) * SIN8, lambda y: (21.2 - 0.12 * y) * COS8, -1.4, 2.6, (), 260 + k, shade(DARK, 1.02), None, high=2, long=5, proud=0.5)
        s.add(r, yaw=45 * k)
    lathe(s, (0, 0, 0), SHAFT, shade(STONE, 0.8), 8)
    for side in range(4):
        r, high = House(), (30, 52, 73)
        for y in high:
            window(r, 0, y, girth(y) * COS8 + 0.05, 2.4, 6, (0, 3))
        holes = [(0, y + 0.2, 4.2, 9) for y in high] + [(0, y, 40, 2.4) for y in (22, 44, 66)] + [(0, 6, 9.4, 18)] * (side == 0) + [(0, 21.6, 40, 8)] * (side == 0)
        courses(r, lambda y: 2 * girth(y) * SIN8, lambda y: girth(y) * COS8, 3.8, 77, holes, 200 + side, quoin=None, high=3.1, long=4.6, proud=0.4)
        s.merge(r, yaw=side * 90)
    for y in (22, 44, 66):
        q = girth(y)
        lathe(s, (0, 0, 0), [(q, y - 1.1), (q + 0.9, y - 0.6), (q + 1.1, y + 0.6), (q, y + 1.1)], lambda i, k: shade(DARK, 1.04 + 0.08 * i), 8)
    edge = ((21.4, 12, -4), (20.6, 12, 14), (16.4, 10, 36), (13.4, 9, 56), (10, 9, 70))
    for k in range(4):  # fins, their outer edge bonded in long and short stones
        r = Shape()
        for (a, b, y0), (c, e, y1) in zip(edge, edge[1:]):
            r.hull([(x, y, z) for x in (-1.7, 1.7) for z, y in ((a, y0), (b, y0), (c, y1), (e, y1))], shade(DARK, 0.92))
        n = 24
        for j in range(n):
            y0, y1 = 0.2 + j * 69 / n, 0.2 + (j + 1) * 69 / n - 0.16
            p, q = (np.interp(y, [f[2] for f in edge], [f[0] for f in edge]) for y in (y0, y1))
            deep = (2.2, 3.6)[j % 2]
            r.hull([(x, y, z) for x in (-2, 2) for y, o in ((y0, p), (y1, q)) for z in (o + 0.35, max(o - deep, 8.4))], shade(DARK, 1.12 - 0.05 * ((j * 2 + k) % 3)))
        for y, z, deep in ((36.4, 13.4, 7.4), (14.4, 16.6, 9.4)):
            r.box((0, y, z), (4.9, 1.2, deep + 0.6), COPPER)
            for x in (-2.55, 2.55):
                for e in (-2, 1.6):
                    r.box((x, y, z + e), (0.3, 0.6, 0.6), shade(COPPER, 1.2))
        s.add(r, yaw=45 + 90 * k)
    entry(s, 0, 15.4, "HW_DOOR_HOT", 1.05, 3.4, steps=False)
    for j in range(4):
        s.box((0, 0.9 - j * 1.1, 20.4 + j * 1.5), (9.4 + j * 1.2, 5, 5), shade(DARK, 1.12 - 0.05 * j))
    bez(s, (0, 22.6, 12.9), 3.8)
    s.part("HW_STORMWATCH_HEAD", (0, 0, 0))
    return s


def stormwatch_head():
    s = House()
    # Gallery on corbels, with battlements.
    lathe(s, (0, 0, 0), [(11, 76), (12.4, 79), (16.2, 83.4), (17.4, 84), (17.4, 87)], lambda i, k: shade(DARK, (0.92, 1.05)[k % 2]) if i < 3 else shade(STONE, 0.8), 8)
    for k in range(8):
        r = House()
        for x in (-4.2, 0, 4.2):
            q = x * 0.72
            r.hull([(q * (1 if y < 80 else 1.25) + e, y, z) for e in (-0.8, 0.8) for y, z in ((75.4, 10), (77, 11), (81, 14.4), (83.9, 17.2), (83.9, 12))], shade(DARK, 1.16))
            r.box((x, 88.4, 15.4), (2.8, 3.4, 1.7), shade(STONE, 0.97))
            r.hull([(x + a, y, 15.4 + b) for a, y, b in ((-1.7, 90, -1.1), (1.7, 90, -1.1), (-1.7, 90, 1.1), (1.7, 90, 1.1), (-1.4, 90.8, 0), (1.4, 90.8, 0))], DARK)
        courses(r, lambda y: 2 * 17.4 * SIN8, lambda y: 17.4 * COS8, 84.2, 86.9, (), 300 + k, quoin=None, high=1.35, long=3.2, proud=0.25)
        s.merge(r, yaw=45 * k)
    # Lamp room: the spark, caged in copper; two rings turn round it.
    lathe(s, (0, 0, 0), [(9, 86.8), (9, 92), (9.8, 92.2), (9.8, 93.2), (4, 93.3)], lambda i, k: shade(STONE, 0.9) if i == 0 else DARK, 8)
    lathe(s, (0, 0, 0), [(4, 93), (3.4, 94.4), (1.6, 95), (1.2, 97)], COPPER, 12)
    lathe(s, (0, 0, 0), [(1.2, 106.4), (1.6, 107.6), (3.6, 108.6), (4, 109.6)], COPPER, 12)
    for k in range(8):
        a, b = math.pi * (k + 0.5) / 4, math.pi * (k + 1.5) / 4
        pts = [(8.6, 93), (9.6, 97), (9.6, 105), (8.6, 109)]
        for (p, y), (q, h) in zip(pts, pts[1:]):
            s.beam((math.sin(a) * p, y, math.cos(a) * p), (math.sin(a) * q, h, math.cos(a) * q), 0.95, COPPER, 6)
        for y in (97, 105):
            s.beam((math.sin(a) * 9.6, y, math.cos(a) * 9.6), (math.sin(b) * 9.6, y, math.cos(b) * 9.6), 0.55, shade(COPPER, 0.9), 5)
            s.box((math.sin(a) * 9.7, y, math.cos(a) * 9.7), (1.5, 1.5, 1.5), IRON, yaw=math.degrees(a))
    s.part("HW_WATCH_SPARK_GLOW", (0, 101.4, 0))
    s.part("HW_WATCH_RING", (0, 101.4, 0))
    s.part("HW_WATCH_RING", (0, 101.4, 0), 75, 0.86)
    # Cap.
    cone = [(13.4, 109.4), (11.4, 111.4), (9.6, 114.2), (7.8, 117.6), (5.8, 121), (3.6, 124.2), (1.8, 126.6)]
    lathe(s, (0, 0, 0), [(12.6, 108.2), (13.2, 109), *((r - 0.25, y + 0.2) for r, y in cone)], lambda i, k: DARK if i == 0 else shade(GREEN[1], 0.8), 8)
    rng = np.random.default_rng(12)
    for k in range(8):
        r = Shape()
        for j, ((r0, y0), (r1, y1)) in enumerate(zip(cone, cone[1:])):
            sheets(r, *[(e * a * SIN8, y, a * COS8) for a, y in ((r0, y0), (r1, y1)) for e in (-1, 1)], (3, 2, 2, 2, 1, 1)[j], rng, start=k + j)
            t = math.pi / 8
            r.beam((math.sin(t) * r0, y0 + 0.3, math.cos(t) * r0), (math.sin(t) * r1, y1 + 0.3, math.cos(t) * r1), 0.6, COPPER, 5)
        r.hull([(e, y, z) for e in (-0.4, 0.4) for y, z in ((106.6, 9), (109, 9), (109, 12.4), (108.2, 12.4))], shade(WOOD, 0.9))
        s.add(r, yaw=45 * k)
    # Forked mast round a second spark.
    s.cylinder((0, 125, 0), 1.3, 14, IRON, 10, 0.9)
    for y, q in ((128.4, 3.2), (133.4, 2.5)):
        lathe(s, (0, y, 0), [(q * 0.35, -q * 0.8), (q * 0.85, -q * 0.5), (q, 0), (q * 0.85, q * 0.5), (q * 0.35, q * 0.8)], lambda i, k: shade(COPPER, 0.84 + 0.1 * i), 14)
    for y in (131, 136):
        lathe(s, (0, y, 0), [(0.9, -0.3), (2, 0), (0.9, 0.3)], 0x5B8FA0, 12)
    for turned, pts, thick in ((0, [(0, 137), (5.4, 139), (9, 143), (10.8, 150), (10.2, 157), (8.4, 164)], 1.5), (90, [(0, 138), (4.4, 140), (6.9, 144), (8, 149.6), (7.4, 154), (6.2, 158)], 1.3)):
        for a in (-1, 1):
            t = math.radians(turned)
            for k, ((p, y), (q, h)) in enumerate(zip(pts, pts[1:])):
                s.beam((a * p * math.cos(t), y, a * p * math.sin(t)), (a * q * math.cos(t), h, a * q * math.sin(t)), thick - k * 0.2, shade(COPPER, 0.94 + 0.04 * k), 6)
    s.beam((0, 137, 0), (0, 146, 0), 1.1, COPPER, 6)
    s.part("HW_MAST_SPARK_GLOW", (0, 152, 0))
    # Instruments on arms out over the gallery.
    for a, part in ((45, "HW_CUPS"), (225, "HW_VANE")):
        t = math.radians(a)
        s.beam((math.sin(t) * 15.6, 87, math.cos(t) * 15.6), (math.sin(t) * 20, 93, math.cos(t) * 20), 0.6, IRON, 6)
        s.beam((math.sin(t) * 20, 92.6, math.cos(t) * 20), (math.sin(t) * 20, 95.4, math.cos(t) * 20), 0.5, IRON, 6)
        s.part(part, (math.sin(t) * 20, 95.4, math.cos(t) * 20), 0, 1.3)
    s.cylinder((-11.4, 87, 11.4), 0.4, 4.2, IRON, 8)
    s.part("HW_SPYGLASS_TUBE", (-11.4, 91.6, 11.4), 135, 1.2)
    return s


# ---------------------------------------------------------------- parts that move, glow or open
def cloth(w, h, color, wave=0.6, tail=1.6, nx=4, ny=7, thick=0.14, hem=None, mark=None, seed=0):
    """Hanging cloth, top edge from x 0 to w at y 0, wavy, notched at the foot, with a flash on it."""
    def z(x, y):
        t, u = -y / h, x / w
        return wave * t * math.sin(5.2 * t + 1.7 * u + seed) + 0.2 * t * math.cos(u * math.pi * nx)
    pts, faces, cols, s = [], [], [], Shape()
    for side in (thick / 2, -thick / 2):
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = w * i / nx, -h * j / ny
                y += tail * (1 - abs(2 * i / nx - 1)) * (j / ny) ** 3
                pts.append((x, y, z(x, y) + side))
    row, back = nx + 1, (nx + 1) * (ny + 1)
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = j * row + i, j * row + i + 1, (j + 1) * row + i, (j + 1) * row + i + 1
            tone = hem if hem and (j == ny - 1 or i in (0, nx - 1) and nx > 4) else shade(color, 1 - 0.045 * ((i + j) % 2) - 0.01 * j)
            faces += [(a, c, d), (a, d, b), (back + a, back + d, back + c), (back + a, back + b, back + d)]
            cols += [tone] * 4
    ring = [i for i in range(nx)] + [j * row + nx for j in range(ny)] + [ny * row + i for i in range(nx, 0, -1)] + [j * row for j in range(ny, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append((a, b, back + b, back + a))
        cols.append(hem or color)
    s.poly(pts, faces, cols)
    if mark:
        for side in (1, -1):
            for q in (((0.25, 1), (0.75, 1), (0.12, -0.02), (-0.42, 0.12)), ((-0.3, 0.12), (0.52, 0.2), (0.42, 0.02), (-0.12, -0.06)), ((0.08, 0.12), (0.5, 0.2), (-0.4, -1.05))):
                p = [(w / 2 + x * mark, -h * 0.42 + y * mark) for x, y in q]
                s.hull([(x, y, z(x, y) + side * o) for x, y in p for o in (0.02, 0.2)], IRON)
    return s


def awning(w, deep, fall, strips, colors):
    """Striped cloth from its high edge at the origin out to +Z, with a cut valance."""
    s, q = Shape(), w / strips
    for k in range(strips):
        x, c = k * q - w / 2, colors[k % 2]
        line = [(0, 0), (-fall * 0.42, deep * 0.36), (-fall * 0.78, deep * 0.7), (-fall, deep)]
        for j, ((a, b), (e, f)) in enumerate(zip(line, line[1:])):
            s.hull([(x + p, y + t, z) for p in (0, q) for y, z in ((a, b), (e, f)) for t in (-0.12, 0.12)], shade(c, 1.02 - 0.05 * j))
        s.hull([(x + p, -fall + y, deep + z) for p, y in ((0, 0.12), (q, 0.12), (0, -0.7), (q, -0.7), (q / 2, -1.5)) for z in (-0.02, 0.14)], shade(c, 0.94))
    return s


def jar(s, x, y, z):
    """Copper foot and lid of a spark jar; the glass is HW_JAR_GLOW."""
    lathe(s, (x, y, z), [(0.85, 0), (0.9, 0.3), (0.7, 0.45)], COPPER, 8)
    lathe(s, (x, y, z), [(0.7, 1.95), (0.88, 2.1), (0.88, 2.4), (0.3, 2.7), (0.35, 3)], COPPER, 8)


def spark(r, tall, color, seed, points=11):
    """A captive bolt: a jagged crystal of light, with a brighter heart showing through its seams."""
    s, g = Shape(), np.random.default_rng(seed)
    s.hull([(0, tall, 0), (0, -tall, 0)] + [(math.sin(a) * r * g.uniform(0.65, 1), g.uniform(-0.5, 0.5) * tall, math.cos(a) * r * g.uniform(0.65, 1)) for a in np.arange(points) * 2 * math.pi / points * 2.6], color)
    for k in range(4):
        a, y = 2 * math.pi * k / 4 + 0.4, tall * (0.5 - 0.3 * k)
        u = np.array((math.sin(a), 0, math.cos(a)))
        s.hull([u * r * 0.5 + (0, y + r * 0.3, 0), u * r * 0.5 + (0, y - r * 0.3, 0), np.cross(u, (0, 1, 0)) * r * 0.25 + u * r * 0.4 + (0, y, 0), u * r * 1.35 + (0, y + r * 0.55, 0)], SPARK[k % 3])
    return s


def want(kit, name, axis=(0, 1, 0), seconds=None, swing=None):
    """The motion this part should have, for the game to read: turning axis, seconds a turn (or a swing), degrees of swing."""
    kit.meshes[name]["want"] = {"axis": [round(float(v), 4) for v in axis], **({"seconds": seconds} if seconds else {}), **({"swing": swing} if swing else {})}


def hoop(s, r, wide, thick, n, color, tilt=0.0, marks=0):
    """Flat ring about Y, leaning by tilt degrees."""
    t = Shape()
    at = lambda a, q, y: (math.sin(a) * q, y, math.cos(a) * q)  # noqa: E731
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        t.hull([at(p, q, y) for p in (a, b) for q in (r - thick, r) for y in (-wide / 2, wide / 2)], shade(color, 0.96 + 0.08 * (k % 2)))
    for k in range(marks):
        a = 2 * math.pi * k / marks
        t.box(at(a, r, 0), (0.09 * r, wide * 1.35, thick * 2.2), shade(color, 1.25), yaw=math.degrees(a))
    c, q = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    t.verts = [(x * c - y * q, x * q + y * c, z) for x, y, z in t.verts]
    return s.add(t)


def parts(kit):
    s = Shape()  # lit glass of every lamp
    lathe(s, (0, 0, 0), [(0.62, 0.15), (0.85, 0.7), (0.9, 1.7), (0.6, 2.5)], lambda i, k: shade(GLOW, (0.94, 1, 0.97)[(i + k) % 3]), 8)
    kit.mesh("HW_FLAME_GLOW", s, solid=False, anim="Flicker", effect="Lamp")
    kit.mesh("HW_ROD_TIP_GLOW", spark(0.72, 1.6, SPARK[0], 1, 7), solid=False, anim="Pulse", effect="Lightning", emit=(0, 1.6, 0))
    kit.mesh("HW_COIL_SPARK_GLOW", spark(2.7, 5.6, SPARK[0], 2, 13), solid=False, anim="Hover", effect="Lightning")
    kit.mesh("HW_WATCH_SPARK_GLOW", spark(4.4, 4.6, SPARK[1], 3, 17), solid=False, anim="Hover", effect="Lightning")
    kit.mesh("HW_MAST_SPARK_GLOW", spark(2.6, 7, SPARK[1], 4, 11), solid=False, anim="Hover", effect="Lightning")
    s = Shape()  # glass of a spark jar
    lathe(s, (0, 0, 0), [(0.62, 0.4), (0.78, 0.7), (0.78, 1.7), (0.6, 2)], lambda i, k: SPARK[(i + k) % 3], 8)
    kit.mesh("HW_JAR_GLOW", s, solid=False, anim="Pulse", effect="Glow")

    s = Shape()  # stove-pipe cowl, its hood turned from the wind
    lathe(s, (0, 0, 0), [(1.35, -0.1), (1.5, 0.3), (1.2, 0.8)], IRON, 10)
    s.hull([(x, y, z) for x in (-1.1, 1.1) for y, z in ((0.7, -1.2), (0.7, 0.5), (3, -1.2), (2.9, 1.7), (3.4, 0.6), (2.2, -1.6))], IRON)
    s.hull([(x, y, z) for x in (-1.45, 1.45) for y, z in ((2.7, 2.2), (3.6, 0.5), (3.1, 2.2), (3.9, 0.5), (3.1, -1.3), (2.7, -1.3))], shade(COPPER, 0.86))
    s.box((0, 3.2, -2.3), (0.16, 1.7, 2.2), shade(IRON, 1.2))
    kit.mesh("HW_COWL", s, anim="Spin", effect="Smoke", emit=(0, 3.6, 1.6))
    want(kit, "HW_COWL", seconds=9, swing=50)

    s = Shape()  # weather vane: a flash for an arrow
    lathe(s, (0, 0, 0), [(0.4, -0.3), (0.7, 0.3), (0.35, 0.8), (0.25, 2)], COPPER, 8)
    s.beam((0, 1.3, -3.2), (0, 1.3, 3), 0.28, IRON)
    s.hull([(x, y, z) for x in (-0.09, 0.09) for y, z in ((1.3, 4.6), (2.3, 2.7), (0.3, 2.7))], COPPER)
    for e in (-1, 1):
        s.hull([(x, 1.3 + e * y, z) for x in (-0.09, 0.09) for y, z in ((0, -2.2), (1.2, -3.2), (1.2, -4.6), (0, -3.8))], GREEN[0])
    kit.mesh("HW_VANE", s, solid=False, anim="Spin")
    want(kit, "HW_VANE", seconds=12, swing=35)

    s = Shape()  # wind cups
    lathe(s, (0, 0, 0), [(0.35, -0.3), (0.6, 0.2), (0.6, 0.8), (0.1, 1.5)], IRON, 8)
    for k in range(4):
        r = Shape()
        r.beam((0, 0.5, 0.3), (0, 0.5, 2.6), 0.2, IRON)
        for x0, r0, x1, r1 in ((-0.1, 0.82, 0.45, 0.68), (0.45, 0.68, 0.8, 0.3)):
            r.hull([(x, 0.5 + math.sin(a) * q, 3.1 + math.cos(a) * q) for x, q in ((x0, r0), (x1, r1)) for a in np.arange(8) * math.pi / 4], shade(COPPER, 1.1 if r0 > 0.7 else 0.9))
        r.hull([(x, 0.5 + math.sin(a) * 0.66, 3.1 + math.cos(a) * 0.66) for x in (-0.13, -0.05) for a in np.arange(8) * math.pi / 4], SOOT)
        s.add(r, yaw=90 * k)
    kit.mesh("HW_CUPS", s, solid=False, anim="Spin")
    want(kit, "HW_CUPS", seconds=2.5)

    kit.mesh("HW_COIL_RING", hoop(Shape(), 8.6, 1.1, 0.7, 24, COPPER, 14, 8), solid=False, anim="Spin")
    want(kit, "HW_COIL_RING", seconds=8)
    kit.mesh("HW_WATCH_RING", hoop(Shape(), 7.4, 1, 0.6, 24, COPPER, 24, 12), solid=False, anim="Spin")
    want(kit, "HW_WATCH_RING", seconds=16)
    kit.mesh("HW_GIMBAL_A", hoop(Shape(), 2.7, 0.55, 0.3, 20, COPPER, 90, 8), solid=False, anim="Spin")
    want(kit, "HW_GIMBAL_A", seconds=20)
    kit.mesh("HW_GIMBAL_B", hoop(Shape(), 2.2, 0.5, 0.28, 18, TEAL, 40, 6), solid=False, anim="Spin")
    want(kit, "HW_GIMBAL_B", (math.sin(math.radians(-40)), math.cos(math.radians(40)), 0), 12)

    for name, c in (("HW_DOOR", TEAL), ("HW_DOOR_HOT", HOT)):  # leaf, 5.4 by 8.2, origin at the foot of its hinge
        s = Shape()
        s.box((2.7, 4.1, 0), (5.3, 8.1, 0.3), shade(c, 0.6))
        for k in range(3):
            s.hull([(0.1 + k * 1.75 + x, y, z) for x, z in ((0.02, 0.1), (1.7, 0.1), (0.16, 0.44 + 0.06 * (k % 2)), (1.56, 0.44 + 0.06 * (k % 2))) for y in (0.06, 8.1)], shade(c, (1, 0.9, 1.05)[k]))
        for y in (1.5, 6.6):
            s.hull([(x, y + e, z) for x, h in ((0, 0.42), (3.8, 0.3), (4.7, 0.05)) for e in (-h, h) for z in (0.4, 0.66)], IRON)
            s.cylinder((0, y - 0.6, 0.45), 0.24, 1.2, IRON, 6)
        s.box((4.7, 3.9, 0.55), (0.6, 1.5, 0.3), COPPER)
        s.beam((4.7, 4.2, 0.6), (4.7, 4.2, 1), 0.25, IRON)
        for k in range(4):
            a, b = math.pi * k / 2, math.pi * (k + 1) / 2
            s.beam((4.7 + math.sin(a) * 0.42, 3.8 + math.cos(a) * 0.42, 1), (4.7 + math.sin(b) * 0.42, 3.8 + math.cos(b) * 0.42, 1), 0.15, IRON)
        s.box((2.7, 4.1, -0.2), (5.2, 0.6, 0.2), IRON)
        kit.mesh(name, s)
        want(kit, name, swing=100)

    s = cloth(3.6, 11, HOT, 0.7, 1.9, 5, 8, hem=IRON)
    kit.mesh("HW_EMBLEM", bolt(1.45, IRON, 0.35), solid=False)  # stands in for a player's or guild's emblem
    kit.mesh("HW_BANNER", s, solid=False, anim="Sway")
    kit.show("HW_BANNER", "EMBLEM", (1.8, -4.6, 0.25), (2.6, 3.4, 0.4), "HW_EMBLEM", 0, "emblem")
    s = cloth(3.2, 9, HOT, 0.35, 1.5, 5, 7, hem=IRON, seed=1.0)
    s.verts = [(x - 1.6, y, z) for x, y, z in s.verts]
    kit.mesh("HW_PENNANT", s, solid=False, anim="Sway")
    kit.show("HW_PENNANT", "EMBLEM", (0, -3.8, 0.15), (2.4, 3.2, 0.4), "HW_EMBLEM", 0, "emblem")
    kit.mesh("HW_SHOP_AWNING", awning(12.5, 6.4, 2.6, 7, (HOT, IRON)), solid=False, anim="Sway")
    kit.mesh("HW_STALL_AWNING", awning(12.8, 8.2, 2.4, 7, (IRON, HOT)), solid=False, anim="Sway")
    s = Shape()  # hanging sign
    for x in (-1.3, 1.3):
        s.beam((0, 0, x), (0, -1, x), 0.16, IRON)
    r = Shape()
    r.cylinder((0, -3, -0.25), 2.2, 0.5, IRON, 12, pitch=90)
    r.cylinder((0, -3, -0.35), 1.8, 0.7, TEAL, 12, pitch=90)
    s.add(r, yaw=90)
    kit.mesh("HW_SIGN", s, solid=False, anim="Sway")
    kit.show("HW_SIGN", "ICON", (0.36, -3, 0), (2.6, 2.6, 0.4), "HW_EMBLEM", 90, "icon")
    want(kit, "HW_SIGN", (0, 0, 1), 3.5, 9)

    s = Shape()  # wheel about its own Z, hub at the origin
    n = 10
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for r0, r1, z, c in ((2.0, 2.4, 0.32, IRON), (1.68, 2.02, 0.26, WOOD)):
            s.hull([(math.sin(t) * r, math.cos(t) * r, e) for t in (a, b) for r in (r0, r1) for e in (-z, z)], c)
        if k % 2 == 0:
            s.beam((math.sin(a) * 0.3, math.cos(a) * 0.3, 0), (math.sin(a) * 1.8, math.cos(a) * 1.8, 0), 0.26, shade(WOOD, 1.1))
    s.cylinder((0, 0, -0.55), 0.5, 1.1, IRON, 8, pitch=90)
    kit.mesh("HW_WHEEL", s, solid=False)
    want(kit, "HW_WHEEL", (0, 0, 1))
    s = Shape()  # well crank about its own Z
    s.cylinder((0, 0, -4.8), 0.3, 9.8, IRON, 8, pitch=90)
    s.cylinder((0, 0, -2.4), 0.85, 4.8, WOOD, 10, pitch=90)
    for k in range(6):
        s.cylinder((0, 0, -1.6 + k * 0.52), 1.02, 0.4, 0xA98D5F, 10, pitch=90)
    s.beam((0, 0, 4.8), (0, -1.8, 4.8), 0.4, IRON).beam((0, -1.8, 4.6), (0, -1.8, 6), 0.45, WOOD, 6)
    kit.mesh("HW_WELL_CRANK", s, solid=False)
    want(kit, "HW_WELL_CRANK", (0, 0, 1), 5)
    s = Shape()  # bucket on its rope, from the drum
    s.beam((0, 0, 0), (0, -3.6, 0), 0.2, 0xA98D5F, 5)
    lathe(s, (0, -5.8, 0), [(0.75, 0), (1.05, 1.7), (0.85, 1.7), (0.8, 1.2)], lambda i, k: shade(WOOD, 0.9 + 0.1 * (k % 2)), 9)
    lathe(s, (0, -5, 0), [(0.98, -0.15), (1.06, 0), (0.98, 0.15)], IRON, 9)
    s.beam((-1, -4.2, 0), (0, -3.4, 0), 0.14, IRON).beam((1, -4.2, 0), (0, -3.4, 0), 0.14, IRON)
    kit.mesh("HW_WELL_BUCKET", s, solid=False, anim="Sway")
    s = Shape()
    lathe(s, (0, 0, 0), [(3.5, -0.4), (3.5, 0), (2.2, 0.03), (1.0, 0)], lambda i, k: (0x35708E, 0x3E7FA0, 0x478BAA)[(i + k) % 3], 14)
    kit.mesh("HW_WELL_WATER", s, solid=False, effect="Water")

    s = Shape()  # spyglass, looking along +Z, pivot on its yoke
    axis = np.array((0, 0.34, 0.94))
    for a, b, r0, r1, c in ((-2.7, -2.2, 0.62, 0.62, IRON), (-2.2, 0.4, 0.46, 0.5, COPPER), (0.2, 0.7, 0.72, 0.72, shade(COPPER, 1.15)), (0.7, 3.2, 0.66, 0.72, TEAL), (3.1, 3.8, 0.92, 0.98, shade(COPPER, 1.15))):
        side, up = np.array((1, 0, 0)), np.cross((1, 0, 0), axis)
        s.hull([axis * t + (side * math.sin(q) + up * math.cos(q)) * r for t, r in ((a, r0), (b, r1)) for q in np.arange(12) * math.pi / 6], c)
    s.hull([axis * t + (np.array((1, 0, 0)) * math.sin(q) + np.cross((1, 0, 0), axis) * math.cos(q)) * 0.7 for t in (3.7, 3.86) for q in np.arange(10) * math.pi / 5], 0x5B8FA0)
    for x in (-0.85, 0.85):
        s.box((x, -0.1, 0.1), (0.2, 1.2, 0.7), IRON)
    s.box((0, -0.8, 0.1), (1.9, 0.3, 0.9), IRON)
    kit.mesh("HW_SPYGLASS_TUBE", s, solid=False, anim="Spin")
    want(kit, "HW_SPYGLASS_TUBE", seconds=24, swing=60)


class Garrison(Town):
    """A town whose buildings stand on their plot, dressed with stones and weeds where wall meets ground."""

    def __init__(self, *names):
        super().__init__(*names)
        self.streets, self.lot_of, self.plinth_at = {}, {}, {}

    def foot(self, mesh, x, z, yaw, grow=0.0):
        """As Town.foot, but what is fitted to a piece near the ground counts too."""
        if mesh not in self.feet:
            low = []

            def gather(name, at, turned, k):
                v = np.array([(q.co.x, q.co.z, -q.co.y) for q in self.meshes[name]["object"].data.vertices]) * k
                a = math.radians(turned)
                w = np.column_stack([v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a) + at[0], v[:, 1] + at[1], -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a) + at[2]])
                near = w[(w[:, 1] > -3) & (w[:, 1] < 6)]
                if len(near) and (self.meshes[name]["solid"] or name == mesh):
                    low.append(near[:, (0, 2)])
                for part, p, y, size, *_ in self.fitted.get(name, ()):
                    gather(part, turn(np.array(p, float) * k, turned) + at, turned + y, k * size)
            gather(mesh, np.zeros(3), 0, 1)
            low = np.concatenate(low)
            self.feet[mesh] = (*low.min(0), *low.max(0))
        return super().foot(mesh, x, z, yaw, grow)

    def put(self, mesh, x, z, yaw=0, sink=0.15, grow=-0.45, steep=1.3):
        if self.blocked(mesh, x, z, yaw, grow):
            return False
        level = self.height(x, z)
        if max(abs(self.height(*c) - level) for c in self.foot(mesh, x, z, yaw)) > steep:
            return False
        self.taken.append((mesh, self.foot(mesh, x, z, yaw, grow)))
        self.place(mesh, self.x + x, self.z + z, yaw, sink=sink)
        return True

    def build(self, mesh, x, z, yaw, front):
        hit = self.blocked(mesh, x, z, yaw)
        if hit:
            print("BLOCKED", mesh, round(x), round(z), "by", hit)
        self.taken.append((mesh, self.foot(mesh, x, z, yaw)))
        self.homes.append((mesh, x, z, yaw))
        return self.place(mesh, self.x + x, self.z + z, yaw)

    def rim(self, mesh, door=7.5):
        """Outline of a building where it meets the ground, without its front steps, corner by corner."""
        v = np.array([(q.co.x, -q.co.y) for q in self.meshes[mesh]["object"].data.vertices if -1 < q.co.z < 2.2])
        at = -4 if mesh == "HW_BLOCKHOUSE" else self.plinth_at.get(mesh, 0)
        v = np.unique(np.round(v[~((v[:, 1] > 0) & (abs(v[:, 0] - at) < door))], 2), axis=0)
        hull = []
        for points in (v, v[::-1]):  # lower chain, then upper
            chain = []
            for p in points:
                while len(chain) > 1 and np.cross(chain[-1] - chain[-2], p - chain[-1]) <= 0:
                    chain.pop()
                chain.append(p)
            hull += chain[:-1]
        return np.array(hull), at

    def dress(self, seed=0):
        """Half-buried stones and weeds along every wall: more uphill and at corners, none by the door."""
        done = 0
        for n, (mesh, x, z, yaw) in enumerate(self.homes):
            rng = np.random.default_rng([seed, n])
            hull, at = self.rim(mesh)
            ends = np.roll(hull, -1, 0)
            size = np.hypot(*(ends - hull).T)
            spots = []
            for _ in range(60):
                k = rng.choice(len(hull), p=size / size.sum())
                t = rng.uniform() if rng.uniform() < 0.6 else rng.choice((0.03, 0.97))
                p, way = hull[k] + (ends[k] - hull[k]) * t, (ends[k] - hull[k]) / max(size[k], 0.01)
                out = np.array((way[1], -way[0]))
                if p[1] > 0 and abs(p[0] - at) < 10:
                    continue
                far = turn((p[0] + out[0] * 14, 0, p[1] + out[1] * 14), yaw)
                spots.append((self.height(x + far[0], z + far[2]) + rng.uniform(0, 5), k, p + out * rng.uniform(0.2, 0.9)))
            taken = []
            for _, k, p in sorted(spots, key=lambda q: -q[0]):
                if len(taken) >= (3 if mesh in self.plinth_at else 8) or any(math.hypot(*(p - q)) < 6 for q in taken):
                    continue
                kind = ("HW_STONES_A", "HW_WEEDS_A", "HW_STONES_B", "HW_WEEDS_B")[len(taken) % 4]
                w = turn((p[0], 0, p[1]), yaw)
                if self.blocked(kind, x + w[0], z + w[2], 0, -1.5) not in (None, mesh):
                    continue
                self.place(kind, self.x + x + w[0], self.z + z + w[2], rng.uniform(0, 360), sink=0.25, scale=round(rng.uniform(0.75, 1.25), 2))
                taken.append(p)
                done += 1
        print("DRESSED", done, flush=True)

    def hold(self, steep=0.33):
        """Dry-stone walls across the banks round the buildings, a second row where the first is not enough. Each stands so
        that its turf meets the hill behind it, so it only shows as much stone as the slope needs."""
        done = {}
        for mesh, x, z, yaw in self.homes:
            x0, z0, x1, z1 = self.feet[mesh]
            for side in range(4):
                a = math.radians(yaw + side * 90)
                out, way = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a)))
                reach, half = ((z1, x1), (x1, -z0), (-z0, -x0), (-x0, z1))[side]
                if side == 0:
                    continue
                for row in (9, 18):
                    line = []
                    for k in range(-3, 4):
                        p = np.array((x, z)) + out * (reach + row) + way * k * 11.6
                        near, far = self.height(*(p - out * 5)), self.height(*(p + out * 5))
                        down = 1 if near > far else -1
                        turned = yaw + side * 90 + (0 if down > 0 else 180)
                        if abs(k * 11.6) <= half + 2 and abs(near - far) > steep * 10 and not self.blocked("HW_RETAIN", p[0], p[1], turned, -0.7, 4):
                            line.append((k, p, down, turned))
                    for k, p, down, turned in line:
                        if not any(abs(k - other[0]) == 1 for other in line):  # one length alone holds nothing
                            continue
                        top = min(self.height(*(p - out * down * 5 + way * e)) for e in (-5, 0, 5))
                        self.taken.append(("HW_RETAIN", self.foot("HW_RETAIN", p[0], p[1], turned, -0.7)))
                        self.place("HW_RETAIN", self.x + p[0], self.z + p[1], turned, y=top - 2.85)
                        done[mesh] = done.get(mesh, 0) + 1
        print("HELD", done, flush=True)


def ground_pieces(kit):
    """What gathers along walls, and the dry-stone wall that holds a bank."""
    grass, heath = (0x7E8659, 0x6D7A4C, 0x8F9163), (0x6F557C, 0x86709A)
    for name, rocks, seed in (("HW_STONES_A", ((0, 0, 5, 2.8, 3.6), (3, 0.9, 2.8, 1.7, 2.4), (-2.9, 1.2, 2.2, 1.2, 1.9)), 3), ("HW_STONES_B", ((-1, 0, 3.4, 3.6, 3), (1.8, 0.7, 3.6, 1.9, 2.6), (3.9, 0, 1.6, 0.9, 1.4)), 8)):
        s = Shape()
        for k, (x, z, w, h, d) in enumerate(rocks):
            boulder(s, (x, h * 0.12, z), (w, h, d), shade(0x646A74, 1 - 0.06 * k), 0x71765F, 0x4F545D, 14, seed + k, 3.4, 40 * k)
        tuft(s, (1.2, 0, 1.4), 2, 1.6, 7, grass, seed, 0.3, (0.3, 0.1))
        kit.mesh(name, s, seat="free")
    for name, seed, tall in (("HW_WEEDS_A", 4, 2.0), ("HW_WEEDS_B", 9, 1.5)):
        s = Shape()
        for k in range(4):
            tuft(s, ((k - 1.5) * 1.5, 0, 0.6 * math.sin(k * 2.2)), tall * (1 - 0.12 * (k % 3)), 1.6, 6, grass[k % 3:] + grass[:k % 3], seed + k, 0.2, (0.35, 0.12))
        r = np.random.default_rng(seed)
        for k in range(3 if name[-1] == "B" else 1):
            x, z, h = r.uniform(-2.4, 2.4), r.uniform(-0.8, 0.8), r.uniform(1.2, 1.9)
            s.beam((x, -0.4, z), (x + 0.4 * h, h, z + 0.1), 0.12, grass[1], 3)
            s.hull([(x + 0.4 * h + a * 0.3, h + b, z + c * 0.3) for a, c, b in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 0.7), (0, 0, -0.3))], heath[k % 2])
        kit.mesh(name, s, solid=False, anim="Foliage")

    s, rng = Shape(), np.random.default_rng(21)  # 12 studs of dry stone, facing down the hill, with turf laid level behind it
    s.box((0, 0, -0.5), (11.6, 6, 1.1), 0x474C56)
    courses(s, lambda y: 12, lambda y: 0.25 - 0.1 * y, -2, 2.6, (), 5, 0x6B7079, None, high=1.5, long=3, proud=0.4)
    for k in range(5):
        s.hull([(-6 + k * 2.4 + x, y + rng.uniform(-0.08, 0.08), z) for x in (0.06, 2.34) for y, z in ((2.6, -1.2), (2.6, 0.6), (3.15, -1.1), (3.15, 0.45))], shade(0x767B82, rng.uniform(0.9, 1.04)))
    turf = [(x, y, z) for x in (-6, -2, 2, 6) for y, z in ((2.7 + 0.12 * math.sin(x), -1), (3.0 + 0.2 * math.sin(x * 2), -5), (-1, -1), (-1, -5.5))]
    s.hull(turf, 0x78835A)
    for x, z in ((-3.6, -1.8), (2.2, -2.4), (4.8, -1.6)):
        tuft(s, (x, 2.8, z), 1.4, 1.4, 6, grass, int(x * 7) + 60, 0.19, (0.3, 0.1))
    kit.mesh("HW_RETAIN", s, seat="free")


def furniture(kit):
    s = House()  # storm lamp
    lathe(s, (0, 0, 0), [(1.7, -2), (1.6, 0.5), (1.2, 0.8), (1.05, 1.6), (0.55, 2)], lambda i, k: shade(DARK, 1.1 - 0.07 * (k % 2)), 8)
    s.cylinder((0, 1.6, 0), 0.42, 7.4, IRON, 8, 0.3)
    for y, r in ((3.4, 0.6), (7.6, 0.55)):
        lathe(s, (0, y, 0), [(0.35, -0.3), (r, 0), (0.35, 0.3)], COPPER, 8)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        for p, q in (((0.3, 7.9), (1.1, 8.5)), ((1.1, 8.5), (1.1, 9.5))):
            s.beam(*((math.sin(a) * r, y, math.cos(a) * r) for r, y in (p, q)), 0.2, COPPER)
    lantern(s, (0, 9.7, 0))
    raise_(kit, "HW_LAMP", s)

    s = House()  # street rod
    s.box((0, -0.5, 0), (4.6, 3, 4.6), DARK)
    s.box((0, 1.4, 0), (3.9, 1.4, 3.9), shade(DARK, 1.12), top=0.94)
    s.box((0, 2.5, 0), (3.3, 1.2, 3.3), shade(DARK, 1.02), top=0.8)
    for side in range(4):
        r = Shape().add(bolt(0.75, COPPER, 0.16), (0, 1.3, 1.93))
        s.add(r, yaw=side * 90)
    rod(s, 0, 3.2, 0, 26, 3, 1.5)
    raise_(kit, "HW_ROD", s)

    s = House()  # flagpole, its cloth apart
    lathe(s, (0, 0, 0), [(1.4, -2), (1.3, 0.6), (0.7, 1)], DARK, 8)
    s.cylinder((0, -2, 0), 0.44, 20, IRON, 8, 0.3)
    lathe(s, (0, 18, 0), [(0.4, -0.8), (0.9, -0.2), (0.9, 0.3), (0.1, 1.6)], COPPER, 8)
    s.beam((-0.9, 16.8, 0), (4.6, 16.8, 0), 0.34, COPPER, 6)
    s.beam((0, 17.8, 0), (3.6, 16.9, 0), 0.12, IRON)
    lathe(s, (4.7, 16.8, 0), [(0.1, -0.35), (0.38, 0), (0.1, 0.35)], COPPER, 6)
    for x in (0.8, 1.9, 3.0, 4.1):
        s.box((x, 16.7, 0), (0.24, 0.6, 0.6), IRON)
    s.part("HW_BANNER", (0.6, 16.5, 0))
    raise_(kit, "HW_FLAGPOLE", s)

    s = House()  # parapet wall, 14 studs
    s.box((0, -0.8, 0), (14, 8, 1.6), shade(STONE, 0.8))
    for e in (0, 180):
        r = House()
        courses(r, lambda y: 11.6, lambda y: 0.8, -1.2, 3.2, (), 40 + e, quoin=None, high=1.5, long=3.4, proud=0.3)
        s.merge(r, yaw=e)
    for k in range(4):
        s.box((-4.4 + k * 2.93, 3.45, 0), (2.85, 0.55, 2.7), shade(DARK, 1.08 - 0.05 * (k % 3)))
    for x in (-4, 0, 4):
        s.box((x, 4.5, 0), (2.7, 1.6, 1.8), shade(STONE, 0.95))
        s.hull([(x + a, y, b) for a, y, b in ((-1.6, 5.3, -1.15), (1.6, 5.3, -1.15), (-1.6, 5.3, 1.15), (1.6, 5.3, 1.15), (-1.3, 6, 0), (1.3, 6, 0))], DARK)
    for x in (-7,):  # one pier each, so a row shares them
        s.box((x, -0.6, 0), (2.5, 8.8, 2.9), shade(DARK, 1.06), top=0.94)
        s.box((x, 4.7, 0), (2.1, 1.8, 2.4), shade(DARK, 0.96))
        s.hull([(x + a, y, b) for a, y, b in ((-1.4, 5.6, -1.6), (1.4, 5.6, -1.6), (-1.4, 5.6, 1.6), (1.4, 5.6, 1.6), (0, 7, 0))], GREEN[1])
    raise_(kit, "HW_PARAPET", s)

    s = House()  # well; water, crank and bucket apart
    lathe(s, (0, 0, 0), [(4.7, -5), (4.5, 2.5), (3.5, 2.5), (3.5, 0.2)], SOOT, 12)
    for j in range(3):
        for k in range(12):
            r = Shape().hull([(x, y, z) for y in (-0.4 + j * 1.03, 0.56 + j * 1.03) for x, z in ((-1.17, 4.3), (1.17, 4.3), (-1.08, 4.78 + 0.12 * ((j + k) % 3)), (1.08, 4.78 + 0.12 * ((j + k) % 3)))], shade(DARK, 1.12 - 0.06 * ((j * 2 + k) % 3)))
            s.add(r, yaw=30 * k + 15 * (j % 2))
    for k in range(12):
        r = Shape().hull([(x * z / 4.4, y, z) for y in (2.65, 3.4) for x in (-1.12, 1.12) for z in (3.3, 5.1)], shade(STONE, 0.95 - 0.05 * (k % 3)))
        s.add(r, yaw=30 * k)
    for x in (-1, 1):
        s.beam((x * 4.4, 2.6, 0), (x * 3.9, 11.4, 0), 0.75, WOOD)
        s.beam((x * 4.3, 7.6, 0), (x * 3.95, 10.8, 1.8), 0.4, WOOD).beam((x * 4.3, 7.6, 0), (x * 3.95, 10.8, -1.8), 0.4, WOOD)
        s.box((x * 4.12, 8.2, 0), (0.9, 1.3, 1.1), IRON)
    s.beam((-4.4, 11, 0), (4.4, 11, 0), 0.5, WOOD)
    rng = np.random.default_rng(5)
    lathe(s, (0, 10.7, 0), [(5.4, 0), (5.4, 0.3), (0.4, 4)], shade(GREEN[1], 0.75), 8)
    for k in range(8):
        r = Shape()
        for j, ((r0, y0), (r1, y1)) in enumerate(zip(((5.8, 10.9), (3.9, 12.3), (2, 13.7)), ((3.9, 12.3), (2, 13.7), (0.3, 15.1)))):
            sheets(r, *[(e * a * SIN8, y, a * COS8) for a, y in ((r0, y0), (r1, y1)) for e in (-1, 1)], 2 - (j > 0), rng, 0.25, k + j)
        s.add(r, yaw=45 * k)
    lathe(s, (0, 14.9, 0), [(0.5, 0), (0.8, 0.6), (0.1, 2)], COPPER, 8)
    s.part("HW_WELL_WATER", (0, 1.5, 0))
    s.part("HW_WELL_CRANK", (0, 8.2, 0), 90)
    s.part("HW_WELL_BUCKET", (0, 7.3, 0))
    raise_(kit, "HW_WELL", s)

    s = House()  # cart on wheels of its own; its load is two slots
    for k in range(5):
        s.box((-2.16 + k * 1.08, 3, 0), (1.02, 0.4, 9 + 0.3 * (k % 2)), shade(WOOD, 0.95 + 0.07 * (k % 3)))
    for z in (-3.4, 0, 3.4):
        s.box((0, 2.6, z), (5.6, 0.5, 0.6), shade(WOOD, 0.8))
        for x in (-2.75, 2.75):
            s.box((x, 4, z), (0.3, 2, 0.5), IRON)
    for x in (-2.7, 2.7):
        for y in (3.7, 4.6):
            s.box((x, y, 0), (0.28, 0.7, 9), shade(WOOD, 1.05))
        s.beam((x * 0.7, 2.7, 4), (x * 0.7, 1.2, 11), 0.42, WOOD, 6)
    s.box((0, 1.4, 10.4), (4.2, 0.35, 0.35), IRON)
    s.beam((-3, 2.4, -0.8), (3, 2.4, -0.8), 0.45, IRON, 6)
    for x in (-3.3, 3.3):
        s.part("HW_WHEEL", (x, 2.4, -0.8), 90)
    raise_(kit, "HW_CART", s)
    for k, z in enumerate((-2.6, 0.4, 3.2)):
        kit.show("HW_CART", f"LOAD_{k + 1}", (0, 3.2, z), (4.4, 3.4, 2.6), ("HW_HOLD_CRATE", "HW_HOLD_CRATE", "HW_HOLD_ROLL")[k], 0, "load")

    s = House()  # bench
    for z in (-0.72, 0, 0.72):
        s.box((0, 1.95, z), (7.4, 0.34, 0.64), shade(WOOD, 1.05 + 0.08 * z))
    for z, y in ((-1.25, 3.0), (-1.4, 3.75)):
        s.box((0, y, z), (7.4, 0.6, 0.26), shade(WOOD, 1.0), pitch=-10)
    for x in (-2.8, 2.8):
        s.box((x, 0.2, 0.3), (0.9, 3.1, 1.9), DARK, top=0.8)
        s.beam((x, 1.6, -1.05), (x, 4.2, -1.65), 0.36, IRON)
        s.beam((x, 2.1, 1.1), (x, 3, 1.1), 0.26, IRON).beam((x, 3, 1.25), (x, 3.1, -1.3), 0.3, IRON)
    raise_(kit, "HW_BENCH", s)

    s = House()  # spyglass stand
    for k in range(3):
        a = 2.09 * k + 0.5
        u = np.array((math.sin(a), 0, math.cos(a)))
        s.beam(u * 2.6 + (0, -1, 0), u * 0.35 + (0, 5.1, 0), 0.4, WOOD, 6)
        s.beam(u * 1.6 + (0, 1.5, 0), (0, 2, 0), 0.18, IRON)
        s.box(tuple(u * 2.35 + (0, 0, 0)), (0.7, 0.5, 0.7), IRON)
    lathe(s, (0, 5, 0), [(0.7, -0.5), (0.8, 0), (0.35, 0.3), (0.3, 0.8)], COPPER, 8)
    s.part("HW_SPYGLASS_TUBE", (0, 6.3, 0))
    raise_(kit, "HW_SPYGLASS", s)

    s = House()  # storm station: cups, vane and gimbal rings over a slate plinth
    lathe(s, (0, 0, 0), [(3.2, -2), (3, 0.6), (2.5, 0.8), (2.4, 2.6), (2.8, 2.8), (2.8, 3.3), (1, 3.5)], lambda i, k: shade(DARK if i != 3 else STONE, 1.1 - 0.07 * (k % 2)), 8)
    for k in range(4):
        r = Shape()
        r.cylinder((0, 1.7, 2.1), 0.75, 0.35, COPPER, 10, pitch=90)
        r.cylinder((0, 1.7, 2.2), 0.58, 0.32, 0xD8CBA4, 10, pitch=90)
        r.beam((0, 1.7, 2.58), (0.3 - 0.25 * k, 2.1, 2.58), 0.1, RED)
        s.add(r, yaw=90 * k)
    s.cylinder((0, 3.3, 0), 0.4, 1.2, IRON, 8)
    for x in (-1, 1):  # yoke round the gimbals
        for p, q in (((0.3, 4.3), (2.4, 5)), ((2.4, 5), (3.2, 7.2)), ((3.2, 7.2), (2.4, 9.6)), ((2.4, 9.6), (0.3, 10.4))):
            s.beam((x * p[0], p[1], 0), (x * q[0], q[1], 0), 0.36, IRON, 6)
    lathe(s, (0, 7.3, 0), [(0.1, -0.9), (0.75, -0.5), (0.9, 0), (0.75, 0.5), (0.1, 0.9)], lambda i, k: GREEN[(i + k) % 3], 10)
    s.cylinder((0, 10.1, 0), 0.32, 3.8, IRON, 8, 0.24)
    s.beam((-2.6, 12.2, 0), (0, 12.2, 0), 0.24, IRON).beam((-2.6, 12.1, 0), (-2.6, 13, 0), 0.24, IRON)
    s.part("HW_GIMBAL_A", (0, 7.3, 0))
    s.part("HW_GIMBAL_B", (0, 7.3, 0))
    s.part("HW_CUPS", (0, 14, 0))
    s.part("HW_VANE", (-2.6, 13, 0), 0, 0.45)
    raise_(kit, "HW_STATION", s)
    square(kit)


def square(kit):
    """Paved round: every slab its own stone, set in rings about a copper boss that holds a spark."""
    s, rng = House(), np.random.default_rng(9)
    lathe(s, (0, 0, 0), [(52.5, -4), (52.5, -0.4), (50, 0.42), (0.1, 0.42)], shade(DARK, 0.8), 64)
    tones = {"mid": (0x7C8494, 0x737B8B, 0x808898), "pale": (0x9FA09C, 0xA6A6A0, 0x979992), "edge": (0x8F96A2, 0x99A0A9, 0x878E9A), "copper": (COPPER, shade(COPPER, 0.92)), "kerb": (0x646C7C, 0x6D7585)}
    rings = [(4.2, 9.4, 12, "mid"), (9.4, 15, 16, "pale"), (15, 21, 24, "pale"), (21, 23.6, 32, "copper"), (23.6, 29, 24, "pale"), (29, 34.6, 32, "mid"), (34.6, 40.4, 32, "edge"), (40.4, 46.6, 36, "pale"), (46.6, 50, 40, "kerb")]
    for n, (r0, r1, count, kind) in enumerate(rings):
        for k in range(count):
            a, b = 2 * math.pi * (k + 0.5 * (n % 2)) / count, 2 * math.pi * (k + 1 + 0.5 * (n % 2)) / count
            g = 0.09
            top = 0.6 + rng.uniform(-0.035, 0.035) + (0.18 if kind == "kerb" else 0)
            mid = (a + b) / 2
            for x, y in ((a, mid), (mid, b)) if kind in ("mid", "edge") and r1 - r0 > 5.5 and count < 24 else ((a, b),):
                edge = [(math.sin(t) * r, math.cos(t) * r) for t, r in ((x + g / r0, r0 + g), (x + g / r1, r1 - g), (y - g / r1, r1 - g), (y - g / r0, r0 + g))]
                s.hull([(p, h, q) for p, q in edge for h in (0.3, top)], shade(tones[kind][rng.integers(len(tones[kind]))], rng.uniform(0.97, 1.03)))
    for k in range(3):  # three flashes striking out from the boss
        flash = bolt(8.4, FLAG, 0.75)
        flash.verts = [(x, z, y - 12.6) for x, y, z in flash.verts]
        flash.faces = [f[::-1] for f in flash.faces]
        s.add(flash, yaw=120 * k + 60)
    lathe(s, (0, 0, 0), [(4.6, 0), (4.6, 0.8), (4, 1.15), (3.2, 1.15), (2.9, 0.9)], lambda i, k: shade(COPPER, 0.9 + 0.08 * i), 20)
    for k in range(10):
        a = math.pi * k / 5
        s.box((math.sin(a) * 3.65, 1.15, math.cos(a) * 3.65), (0.5, 0.3, 0.5), IRON, yaw=36 * k)
    s.part("HW_SQUARE_SPARK_GLOW", (0, 0.9, 0))
    r = Shape()
    lathe(r, (0, 0, 0), [(2.85, 0), (2.6, 0.3), (1.4, 0.55), (0.1, 0.65)], lambda i, k: SPARK[(i + k) % 3], 12)
    kit.mesh("HW_SQUARE_SPARK_GLOW", r, solid=False, anim="Pulse", effect="Glow")
    raise_(kit, "HW_SQUARE", s)


def raise_(kit, name, house, light=None):
    """A House becomes its meshes. light is where its lit windows shed their light, outside the front."""
    kit.mesh(name, house)
    if house.panes.faces:
        kit.mesh(name + "_PANES_GLOW", house.panes, solid=False, anim="Flicker", effect="Lamp", emit=light)
        kit.fit(name, name + "_PANES_GLOW")
    for mesh, at, yaw, scale in house.parts:
        kit.fit(name, mesh, at, yaw, round(scale, 3))


# ---------------------------------------------------------------- the quarters round the old middle: how a house is made
# A house stands on a plinth, and the plinth is what is placed: it carries the body, one of several roofs, a door, shutters and
# what else tells it from its neighbour. Body and roof meshes are shared; three plinths make three houses.
SLATE, RUST = (0x59637A, 0x4E5869, 0x667085), (0x9C5A3B, 0x8B5136, 0xAC6641)
BOARDS = (0x6E655E, 0x655C57, 0x776E66)


def sash(s, x, y, z, w=2.2, h=4.6, hood=True, bars=1):
    """A house window on a wall facing +Z: four cut stones, a pointed hood, one cross bar."""
    s.box((x, y, z), (w + 0.2, h + 0.2, 0.2), SOOT)
    s.panes.box((x, y, z + 0.16), (w - 0.1, h - 0.1, 0.22), GLOW)
    for e in (-1, 1):
        s.box((x + e * (w / 2 + 0.42), y - 0.1, z + 0.35), (0.85, h + 0.5, 1.2), shade(DARK, 1.05), top=1.12)
    s.box((x, y - h / 2 - 0.35, z + 0.6), (w + 2.6, 0.7, 1.9), shade(DARK, 1.2))
    if hood:
        s.hull([(x + p, y + h / 2 + q, z + d) for p, q in ((-w / 2 - 1.5, 0), (w / 2 + 1.5, 0), (-w / 2 - 1.2, 0.9), (w / 2 + 1.2, 0.9), (0, 2.0)) for d in (-0.2, 1.4)], shade(DARK, 1.12))
    if bars:
        s.box((x, y, z + 0.25), (0.3, h, 0.36), IRON)
    s.box((x, y + h * 0.1, z + 0.25), (w, 0.3, 0.36), IRON)


def stone(s, w, d, y0, y1, top=0.94, seed=1, windows=None, loose=9, at=(0, 0), color=STONE, big=3.6):
    """Leaning rubble walls: a plain body, huge bonded corners, and cut stones standing proud here and there.
    windows: side to a list of (x, y, w, h); a door hole is given as height 0. Returns where shutters can hang in front."""
    rng, high, hang = np.random.default_rng(seed), y1 - y0, []
    s.box((at[0], (y0 + y1) / 2, at[1]), (w, high, d), shade(color, 0.93), top=top)
    n = max(2, round(high / big))
    for a in (-1, 1):
        for b in (-1, 1):
            for j in range(n):
                y = y0 + (j + 0.5) * high / n
                k = 1 - (1 - top) * (y - y0) / high
                p, q = ((4.2, 2.6), (2.6, 4.2))[j % 2]
                s.box((at[0] + a * (w / 2 * k - p / 2 + 0.55), y, at[1] + b * (d / 2 * k - q / 2 + 0.55)), (p, high / n - 0.22, q), shade(DARK, 1.12 - 0.09 * rng.integers(3)), top=0.93)
    for side in range(4):
        wide, deep = (w, d) if side % 2 == 0 else (d, w)
        r, holes = House(), []
        for x, y, ww, hh in (windows or {}).get(side, ()):
            if hh:
                z = deep / 2 * (1 - (1 - top) * (y - y0) / high)
                sash(r, x, y, z, ww, hh)
                holes.append((x, y, ww + 3.4, hh + 3.6))
                if side == 0:
                    hang += [(x + e * (ww / 2 + 0.95) + at[0], y, z + 0.95 + at[1], e, hh) for e in (-1, 1)]
            else:
                holes.append((x, y0 + 5, ww + 4, 13))
        for _ in range(loose * 3):
            if len(holes) >= loose + len((windows or {}).get(side, ())):
                break
            a, b = rng.uniform(2.2, 3.9), rng.uniform(1.3, 1.9)
            x, y = rng.uniform(-1, 1) * (wide * top / 2 - 3.4 - a / 2), rng.uniform(y0 + 1.2, y1 - 1.4)
            if any(abs(x - p) < (a + c) / 2 + 0.2 and abs(y - q) < (b + e) / 2 + 0.2 for p, q, c, e in holes):
                continue
            holes.append((x, y, a, b))
            r.box((x, y, deep / 2 * (1 - (1 - top) * (y - y0) / high) - 0.05), (a, b, 0.7), shade(color, rng.choice((0.84, 1.0, 1.05))), top=0.9)
        s.merge(r, (at[0], 0, at[1]), side * 90)
    return hang


def timber(s, w, d, y0, y1, seed=1, windows=None, at=(0, 0), fill=LIME, post=1.3):
    """An upper floor in fat black oak, its posts and braces standing out from the fill, on a row of joist ends."""
    s.box((at[0], (y0 + y1) / 2, at[1]), (w, y1 - y0, d), fill)
    hang = []
    for side in range(4):
        wide, deep = (w, d) if side % 2 == 0 else (d, w)
        r, z = House(), deep / 2
        seen = (windows or {}).get(side, ())
        for y, h, out in ((y0 + 0.5, 1.3, 0.9), (y1 - 0.5, 1.1, 0.7)):
            r.box((0, y, z), (wide + 1.4, h, out * 2), shade(OAK, 1.05))
        for x in (-wide / 2, *([] if wide < 16 else [-wide / 5, wide / 5] if len(seen) != 2 else [0])):
            if not any(abs(x - p[0]) < p[2] / 2 + 1.3 for p in seen):
                r.box((x, (y0 + y1) / 2, z + 0.12), (post, y1 - y0 - 1, 1.1 if x > -wide / 2 else 1.5), OAK)
        for e in (-1, 1):  # raking braces, crossed low
            r.beam((e * (wide / 2 - 0.4), y0 + 1.2, z + 0.2), (e * (wide / 2 - (y1 - y0) * 0.5), y1 - 1, z + 0.2), 0.95, shade(OAK, 0.94))
        for x, y, ww, hh in seen:
            sash(r, x, y, z, ww, hh, hood=False)
            if side == 0:
                hang += [(x + e * (ww / 2 + 0.95) + at[0], y, z + 0.95 + at[1], e, hh) for e in (-1, 1)]
        for k in range(max(3, round(wide / 4.5))):  # joist ends
            n = max(3, round(wide / 4.5)) - 1
            r.hull([((k / n - 0.5) * (wide - 1.4) + a, y, q) for a in (-0.5, 0.5) for y, q in ((y0 - 0.1, z - 2), (y0 - 0.1, z + 1.3), (y0 - 0.8, z + 1.3), (y0 - 1.9, z - 2))], shade(OAK, 0.9))
        s.merge(r, (at[0], 0, at[1]), side * 90)
    return hang


def prow(s, w, d, y, rise, over=3.0, cols=4, rows=3, colors=GREEN, seed=1, lift=3.0, horn=5.0, fill=LIME, pane=True, tails=True, turned=False, at=(0, 0), sweep=0.55):
    """Steep roof with a gable at each end: its slopes sweep out at the eaves, its ridge climbs to the ends, and the verge boards
    cross there and run on as copper-tipped horns. The ridge runs along X, or along Z when turned."""
    r, rng = House(), np.random.default_rng(seed)
    L, D = w + 2 * over, d / 2 + over

    def spot(u, t, e, down=0.0):
        climb = lift * abs(2 * u - 1) ** 2.4
        return np.array(((u - 0.5) * L * (1 + 0.1 * t), y - 0.6 + rise * (t * (1 - sweep) + sweep * t * t) * (1 + over / d) + climb * (0.3 + 0.7 * t) - down, e * D * (1 - t)))
    U, T = np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1)
    for j in range(rows):
        for k in range(cols):
            for e in (1, -1):
                a, b = (U[k], U[k + 1]) if e > 0 else (U[k + 1], U[k])
                sheets(r, spot(a, T[j], e), spot(b, T[j], e), spot(a, T[j + 1], e), spot(b, T[j + 1], e), 1, rng, 0.62, j + k, colors)
    inner = np.clip((np.linspace(-w / 2, w / 2, cols + 1)) / L + 0.5, 0, 1)
    for j in range(rows):  # what fills it, its ends the gables
        for u0, u1 in zip(inner, inner[1:]):
            q = [spot(u, t, e, 0.45) * (1, 1, d / 2 / D if j == 0 and t == 0 else 1) for u in (u0, u1) for t in (T[j], T[j + 1]) for e in (-1, 1)]
            r.hull([((x if abs(abs(x) - w / 2) > over else math.copysign(w / 2, x)), v, z) for x, v, z in q], fill)
    for e in (-1, 1):
        u = (1 + e) / 2
        g = e * (w / 2 + 0.25)
        apex = spot(u, 1, 0)[1]
        r.box((g, y + 0.3, 0), (1.3, 1.5, d + 1.6), OAK)
        r.box((g, (y + apex) / 2, 0), (1.1, apex - y - 1, 1.2), OAK)
        for f in (-1, 1):  # verge boards, crossing at the top into horns
            line = [spot(u, t, f) + (e * 0.4, 0.55, 0) for t in T]
            for a, b in zip(line, line[1:]):
                r.hull([p + q for p in (a, b) for q in ((-0.45, -0.9, 0), (0.45, -0.9, 0), (-0.45, 0.75, 0), (0.45, 0.75, 0))], shade(OAK, 1.0 if f > 0 else 0.92))
            way = np.array((e * 0.4, 1, -f * 0.55))
            a, b, c = line[-1], line[-1] + way * horn * 0.55, line[-1] + way * horn + (e * horn * 0.35, 0, f * horn * 0.1)
            r.hull([p + q * k for p, k in ((a - way * 0.8, 1), (b, 0.8)) for q in np.array(((-0.45, 0, -0.7), (0.45, 0, -0.7), (-0.45, 0, 0.7), (0.45, 0, 0.7)))], OAK)
            r.hull([*(b + np.array(q) * 0.85 for q in ((-0.45, 0, -0.7), (0.45, 0, -0.7), (-0.45, 0, 0.7), (0.45, 0, 0.7))), c], COPPER)
        if pane:
            t = House()
            sash(t, 0, y + rise * 0.3, w / 2 + 0.2, 2.6 if d < 24 else 3.4, rise * 0.24, False)
            r.merge(t, yaw=90 * e)
    for u0, u1 in zip(U, U[1:]):
        a, b = spot(u0, 1, 0), spot(u1, 1, 0)
        r.hull([p + q for p in (a, b) for q in ((0, 1.25, 0), (0, 0.1, 1.05), (0, 0.1, -1.05), (0, -0.6, 0.6), (0, -0.6, -0.6))], shade(COPPER, 0.92))
    if tails:
        n = max(3, round(w / 5))
        for k in range(n + 1):
            for e in (-1, 1):
                x = (k / n - 0.5) * (w - 1)
                r.hull([(x + a, v, e * z) for a in (-0.45, 0.45) for v, z in ((y - 0.5, d / 2 - 0.5), (y - 2, d / 2 - 0.5), (y - 0.5, D - 0.8), (y - 1.2, D - 0.8))], shade(OAK, 0.95))
    s.merge(r, (at[0], 0, at[1]), 90 if turned else 0)
    return spot(0.5, 1, 0)[1]


def spike(s, x, y, z, h=6, k=1.0, tip=False):
    """Iron finial with a copper blade; tip gives it the glow of a live rod."""
    s.cylinder((x, y - 0.6, z), 0.55 * k, h, IRON, 6, 0.12 * k)
    lathe(s, (x, y, z), [(0.5 * k, 0), (1.15 * k, 0.7 * k), (0.4 * k, 1.5 * k)], COPPER, 8)
    s.hull([(x + a * k, y + b * h, z + c * k) for a, b, c in ((0, 0.42, 0.2), (0, 0.42, -0.2), (1.5, 0.72, 0), (0.5, 0.78, 0), (0, 0.62, 0))], COPPER)
    if tip:
        s.part("HW_ROD_TIP_GLOW", (x, y + h * 0.96, z), 0, round(0.8 * k, 3))


def spire(s, w, d, y, rise, over=2.4, rows=4, colors=GREEN, seed=1, sweep=0.75, at=(0, 0), finial=8, corner=True, tip=True):
    """Four-sided roof swept up to a needle, with a copper claw at each corner."""
    rng, r = np.random.default_rng(seed), House()
    A, B = w / 2 + over, d / 2 + over
    line = [(A * (1 - t) + 0.45 * t, B * (1 - t) + 0.45 * t, y + rise * (t * (1 - sweep) + sweep * t * t)) for t in np.linspace(0, 1, rows + 1)]
    r.hull([(a * (A - 0.3), v, b * (B - 0.3)) for a in (-1, 1) for b in (-1, 1) for v in (y - 0.9, y + 0.1)], shade(OAK, 0.9))
    for j, ((a0, b0, h0), (a1, b1, h1)) in enumerate(zip(line, line[1:])):
        r.hull([(i * a, h, k * b) for i in (-1, 1) for k in (-1, 1) for a, b, h in ((a0 - 0.25, b0 - 0.25, h0 - 0.1), (a1, b1, h1))], shade(colors[1], 0.72))
        for e in (1, -1):
            sheets(r, (-e * a0, h0, e * b0), (e * a0, h0, e * b0), (-e * a1, h1, e * b1), (e * a1, h1, e * b1), max(1, round(2 * a0 / 6.5)), rng, 0.6, j, colors)
            sheets(r, (e * a0, h0, e * b0), (e * a0, h0, -e * b0), (e * a1, h1, e * b1), (e * a1, h1, -e * b1), max(1, round(2 * b0 / 6.5)), rng, 0.6, j + 1, colors)
            for k in (-1, 1):
                r.beam((e * a0, h0 + 0.3, k * b0), (e * a1, h1 + 0.3, k * b1), 1.05 - 0.12 * j, shade(COPPER, 0.95), 4)
    if corner:
        for i in (-1, 1):
            for k in (-1, 1):
                p = np.array((i * A, y + 0.3, k * B))
                u = np.array((i, 0, k)) * 0.707
                r.hull([*(p - u * 1.6 + q for q in ((0, 0.8, 0), (0, -0.6, 0), (k * 0.6, 0, -i * 0.6), (-k * 0.6, 0, i * 0.6))), p + u * 2.6 + (0, 2.6, 0)], COPPER)
    spike(r, 0, line[-1][2], 0, finial, 1.0, tip)
    s.merge(r, (at[0], 0, at[1]))
    return line[-1][2]


def plinth(w, d, seed=1, top=2.0, door=0.0, wide=8.0, steps=True, yard=None):
    """What a house stands on, and what is placed: a skirt of rough slate, three worn steps at the door."""
    s, rng = House(), np.random.default_rng(seed)
    s.box((0, (top - 4) / 2, 0), (w, top + 4, d), shade(DARK, 0.8))
    for side in range(4):
        long, deep = (w, d) if side % 2 == 0 else (d, w)
        r, n = Shape(), max(3, round(long / 6))
        cut = np.linspace(-long / 2 - 0.5, long / 2 + 0.5, n + 1)
        cut[1:-1] += rng.uniform(-1, 1, n - 1)
        for a, b in zip(cut, cut[1:]):
            h, out = top - rng.uniform(0.0, 0.7), rng.uniform(0.5, 1.25)
            r.hull([(x, y, deep / 2 + z) for x, y, z in ((a + 0.1, -2, out + 0.7), (b - 0.1, -2, out + 0.7), (a + 0.2, h - 0.4, out), (b - 0.2, h - 0.4, out), (a + 0.35, h, 0), (b - 0.35, h, 0), (a, -2, -0.4), (b, -2, -0.4))], shade(DARK, rng.uniform(0.86, 1.1)))
        s.add(r, yaw=side * 90)
    s.box((0, top + 0.1, 0), (w + 0.7, 0.5, d + 0.7), shade(DARK, 1.18))
    if steps:
        for j in range(3):
            s.box((door + rng.uniform(-0.2, 0.2), top - 2.2 - j * 0.62, d / 2 + 1.4 + j * 0.8), (wide - 0.6 + j * 1.3, 4, 2.4 + j * 1.3), shade(DARK, 1.16 - 0.1 * j))
    return s


def doorway(s, x, y, z, k=1.0, leaf="HW_DOOR"):
    """A narrow keep's door: leaning jambs under a pointed lintel with a copper blade in it."""
    w, h = 5.4 * k, 8.2 * k
    s.box((x, y + h / 2, z - 0.1), (w + 0.4, h + 0.2, 0.5), SOOT)
    for e in (-1, 1):
        for j in range(3):
            s.box((x + e * (w / 2 + 0.85 - 0.12 * j), y + (j + 0.5) * h / 3, z + 0.35), (1.9 - 0.3 * (j % 2), h / 3 - 0.12, 1.7), shade(DARK, 1.14 - 0.07 * j))
    s.hull([(x + p, y + h + q, z + b) for p, q in ((-w / 2 - 2.2, 0), (w / 2 + 2.2, 0), (-w / 2 - 1.9, 1.3), (w / 2 + 1.9, 1.3), (0, 3)) for b in (-0.4, 1.7)], shade(DARK, 1.1))
    s.hull([(x + p, y + h + q, z + b) for p, q in ((-0.8, 0.9), (0.8, 0.9), (0, 3.9), (0, -0.4)) for b in (1.2, 2.1)], COPPER)
    s.part(leaf, (x - w / 2, y, z + 0.25), 0, k)


def cone_wall(s, w, d, y0, y1, sides, top, seed, color=STONE, at=(0, 0)):
    """Round or many-sided tower wall with scattered proud stones."""
    rng = np.random.default_rng(seed)
    r = Shape()
    lathe(r, (0, 0, 0), [(w / 2, y0), (w / 2 * top, y1)], shade(color, 0.93), sides)
    flat, half = math.cos(math.pi / sides), math.sin(math.pi / sides)
    for k in range(sides):
        f = Shape()
        for j in range(d):
            y = y0 + (j + rng.uniform(0.25, 0.75)) * (y1 - y0) / d
            q = w / 2 * (1 - (1 - top) * (y - y0) / (y1 - y0))
            f.box((rng.uniform(-0.25, 0.25) * q * half, y, q * flat), (q * half * rng.uniform(0.7, 1.1), rng.uniform(1.3, 2), 0.6), shade(color, rng.choice((0.84, 1, 1.05))), top=0.9)
        r.add(f, yaw=360 / sides * k)
    s.add(r, (at[0], 0, at[1]))


# ---------------------------------------------------------------- house kinds. Each gives its body, its roofs and where shutters hang.
def keep_house():
    """Narrow tower house: two leaning storeys of stone, a black oak watch room thrown out over the street."""
    s = House()
    hang = stone(s, 17, 16, 2, 20, 0.88, 11, {0: [(0, 0, 6, 0), (0, 15.8, 2.4, 3.8)], 1: [(0, 10, 2.2, 4.6)], 2: [(0, 12, 2.2, 4.6)], 3: [(0, 10, 2.2, 4.6)]}, 6)
    hang += timber(s, 18.6, 17.6, 21.4, 30, 11, {0: [(-4, 25.8, 2.6, 4.2), (4, 25.8, 2.6, 4.2)], 1: [(0, 25.8, 2.4, 4)], 3: [(0, 25.8, 2.4, 4)]})
    for x in (-1, 1):  # the two great struts under the watch room
        s.beam((x * 7.4, 14.6, 7.2), (x * 8, 21, 9.6), 1.5, OAK)
    doorway(s, 0, 2.2, 8.3, 0.92)
    return s, hang


def keep_roof(colors, seed):
    s = House()
    spire(s, 18.6, 17.6, 30.6, 21, 2.6, 4, colors, seed)
    return s


def prow_house():
    """Low hall with its great gable to the street."""
    s = House()
    hang = stone(s, 21, 25, 2, 11.6, 0.96, 21, {0: [(0, 0, 6, 0), (-7.2, 7.2, 2.4, 4.2), (7.2, 7.2, 2.4, 4.2)], 1: [(-5, 7.4, 2.4, 4), (6, 7.4, 2.4, 4)], 2: [(0, 7.4, 2.4, 4)], 3: [(5, 7.4, 2.4, 4)]}, 5, big=3.2)
    doorway(s, 0, 2.2, 12.6, 0.9)
    return s, hang


def prow_roof(colors, seed):
    s = House()
    top = prow(s, 24.4, 20.6, 11.4, 21, 3.2, 4, 3, colors, seed, 3.4, 6.5, turned=True)
    spike(s, 0, top + 0.8, 0, 7, 1, True)
    return s


def manor():
    """The rich row: a tall stone front, an oak storey over it, and a round stair tower at one corner."""
    s = House()
    hang = stone(s, 29, 20, 2, 14, 0.96, 31, {0: [(-3, 0, 6, 0), (-10.6, 8.6, 2.6, 5.2), (4.6, 8.6, 2.6, 5.2)], 1: [(0, 8.6, 2.4, 5)], 2: [(-7, 8.6, 2.4, 5), (6, 8.6, 2.4, 5)], 3: [(0, 8.6, 2.4, 5)]}, 6, at=(-3, 0))
    hang += timber(s, 30.4, 21.6, 15.2, 24.4, 32, {0: [(-9.4, 19.8, 2.8, 4.6), (-1.6, 19.8, 2.8, 4.6), (5.6, 19.8, 2.8, 4.6)], 2: [(-7, 19.8, 2.6, 4.4), (7, 19.8, 2.6, 4.4)], 3: [(0, 19.8, 2.6, 4.4)]}, (-3, 0))
    cone_wall(s, 14, 6, -1, 31, 8, 0.9, 33, at=(12.4, 6))
    lathe(s, (12.4, 0, 6), [(8.6, -4), (8, 2), (7, 2.6)], shade(DARK, 0.9), 8)
    for y in (15, 30):
        lathe(s, (12.4, y, 6), [(6.6, -0.6), (7.7, 0), (7.7, 0.9), (6.4, 1.2)], shade(DARK, 1.1), 8)
    for a in (0, 90):
        for y in (9, 22.5):
            r = House()
            sash(r, 0, y, 6.5 - 0.02 * y, 1.8, 4.6)
            s.merge(r, (12.4, 0, 6), a)
    doorway(s, -3, 2.2, 10.2)
    return s, hang


def manor_roof(colors, seed):
    s = House()
    top = prow(s, 30.4, 21.6, 25, 17, 2.8, 5, 3, colors, seed, 3, 5.5, at=(-3, 0))
    r = House()
    lathe(r, (0, 0, 0), [(8.4, 30.6), (9, 31.2), (6.4, 35.4), (4, 41), (1.9, 47.6), (0.3, 55)], lambda i, k: colors[(i + k) % 3], 8)
    for k in range(8):
        r.beam((math.sin(k * math.pi / 4) * 9, 31.3, math.cos(k * math.pi / 4) * 9), (math.sin(k * math.pi / 4) * 6.5, 35.6, math.cos(k * math.pi / 4) * 6.5), 0.7, COPPER)
    spike(r, 0, 54.4, 0, 9, 1.1, True)
    s.merge(r, (12.4, 0, 6))
    for x in (-10, 3):  # pointed dormers
        r = House()
        prow(r, 5.4, 5, 28.6, 5.6, 1, 1, 2, colors, seed + 3, 0.6, 1.6, LIME, False, False, True)
        r.box((0, 27, 0), (5, 5, 5.4), LIME)
        sash(r, 0, 28.8, 2.8, 2.4, 3.4, False)
        s.merge(r, (x, 0, 6.2))
    spike(s, -3, top + 0.8, 0, 6)
    return s


def bunk_house():
    """Two floors of rooms for the watch, with an outside stair and a gallery to run along."""
    s = House()
    doors = (-10.6, 0, 10.6)
    hang = stone(s, 34, 17, 2, 12.4, 0.97, 41, {0: [(x, 0, 5, 0) for x in doors], 1: [(0, 7.6, 2.4, 4.2)], 2: [(-10, 7.6, 2.4, 4.2), (0, 7.6, 2.4, 4.2), (10, 7.6, 2.4, 4.2)], 3: [(0, 7.6, 2.4, 4.2)]}, 6, at=(0, -2))
    timber(s, 35, 18, 13.2, 21.6, 42, {0: [(-6, 18, 2.6, 4), (6, 18, 2.6, 4)], 2: [(-9, 18, 2.4, 4), (9, 18, 2.4, 4)]}, (0, -2), BOARDS[0])
    for x in doors:
        doorway(s, x, 2.2, 6.7, 0.78)
    s.box((0, 13, 9.6), (37, 0.9, 6.4), shade(WOOD, 0.95))  # gallery floor
    for k in range(6):
        x = -17.6 + k * 7.04
        s.box((x, 7, 12), (1.3, 12, 1.3), OAK, top=0.85)
        s.beam((x, 9.4, 11.8), (x, 12.6, 8.4), 0.8, shade(OAK, 0.92))
        s.hull([(x + a, y, 12.2 + b) for a, y, b in ((-0.5, 13, -0.5), (0.5, 13, -0.5), (0.5, 13, 0.5), (-0.5, 13, 0.5), (0, 18.6, 0.2))], OAK)
    for y in (15.2, 16.8):
        s.box((0, y, 12.2), (35.6, 0.5, 0.5), shade(OAK, 1.1))
    s.part("HW_DOOR", (-2, 13.5, 7.3), 0, 0.72)
    for k in range(9):  # stair up the side to the gallery
        s.box((17.8 + 1.9, 2.2 + k * 1.24, -6 + k * 1.75), (3.6, 0.6, 2.0), shade(WOOD, 0.92 + 0.08 * (k % 2)))
    for e in (17.9, 21.5):
        s.beam((e, 1.0, -7), (e, 12.6, 9.4), 0.8, OAK)
    s.box((19.7, 0.2, -7.6), (4.6, 2.6, 2.6), shade(DARK, 1.05))
    s.box((19.8, 13, 10.6), (4.4, 0.9, 4.6), shade(WOOD, 0.9))
    s.box((21.4, 6.4, 12.4), (1.1, 13, 1.1), OAK)
    return s, hang


def bunk_roof(colors, seed):
    s = House()
    top = prow(s, 35, 19, 22, 15, 3, 5, 3, colors, seed, 2.8, 5, BOARDS[1], at=(0, -1.4))
    spike(s, -8, top + 0.4, -1.4, 6)
    spike(s, 8, top + 0.4, -1.4, 6)
    return s


def vault_house():
    """The poor edge: half a copper drum of patched sheets, dug in behind a board front."""
    s, rng = House(), np.random.default_rng(51)
    line = [(8.6, 1), (8.7, 5), (7.6, 9), (5, 12.2), (0, 14)]
    s.hull([(e * (a - 0.4), b - 0.35, z) for a, b in line for e in (-1, 1) for z in (-8, 7.6)], shade(OAK, 1.1))
    for k in range(6):  # board front
        x = -6.6 + k * 2.64
        h = float(np.interp(abs(x) + 1.3, [0, 5, 7.6, 8.7], [13.6, 11.8, 8.6, 4.6]))
        s.box((x, 1.6 + h / 2, 7.7), (2.5, h, 0.7), BOARDS[k % 3])
    sash(s, 5.2, 7, 8, 1.8, 2.8, False)
    s.beam((-7.6, 3.4, 8.2), (7.6, 3, 8.2), 0.9, OAK)
    doorway(s, -1.4, 1.9, 8.3, 0.82)
    return s, []


def vault_roof(colors, seed):
    s, rng = House(), np.random.default_rng(seed)
    line = [(9, 0.2), (9.2, 4.8), (8.1, 9.1), (5.3, 12.6), (0, 14.6)]
    for e in (1, -1):
        for j, ((a, b), (c, f)) in enumerate(zip(line, line[1:])):
            for k in range(4):
                z = -9.6 + (np.array((k, k + 1)) + rng.uniform(-0.06, 0.06, 2)) * 4.7
                p = [(e * a, b, z[1]), (e * a, b, z[0]), (e * c, f, z[1]), (e * c, f, z[0])]
                p = p if e > 0 else [p[1], p[0], p[3], p[2]]
                sheets(s, *p, 1, rng, 0.6, 0, (colors[rng.integers(3)],) if rng.uniform() > 0.25 else (RUST[rng.integers(3)],))
    for z in (-9.4, 9):  # ribs, their ends crossed over the ridge
        for e in (-1, 1):
            pts = [(e * (a + 0.4), b + 0.2) for a, b in line] + [(-e * 2.6, 18.6)]
            for (a, b), (c, f) in zip(pts, pts[1:]):
                s.beam((a, b, z), (c, f, z), 1.1, OAK)
    for z in (-3, 3):  # tyre weights and a rope of patches
        s.box((0, 15.1, z), (2.6, 0.7, 2.2), IRON)
    s.box((0, 14.8, 0), (1.4, 0.8, 19.6), shade(COPPER, 0.85))
    return s


def works():
    """Workshop: stone below, saw-tooth lights above, a hoist over the wide door."""
    s = House()
    hang = stone(s, 27, 21, 2, 13, 0.97, 61, {0: [(4.5, 0, 11, 0), (-8, 7.6, 3.4, 4.6)], 1: [(-4, 8, 2.6, 4.4), (5, 8, 2.6, 4.4)], 2: [(-7, 8, 2.6, 4.4), (6, 8, 2.6, 4.4)], 3: [(0, 8, 2.6, 4.4)]}, 6)
    s.box((4.5, 7, 10.35), (10.6, 9.8, 0.6), SOOT)
    for e in (-1, 1):
        s.box((4.5 + e * 6.1, 7, 10.7), (1.6, 10.4, 1.9), OAK, top=0.9)
        s.part("HW_BARNDOOR", (4.5 + e * 5.2, 2.2, 10.9), 0 if e < 0 else 180)
    s.hull([(4.5 + a, y, z) for a, y in ((-8, 12.2), (8, 12.2), (-7.4, 13.8), (7.4, 13.8)) for z in (9.6, 12)], OAK)
    s.box((0, 13.6, 0), (28.4, 1.2, 22.4), OAK)
    s.beam((4.5, 20, 6), (4.5, 21.6, 17), 1.3, OAK)  # hoist beam
    s.beam((4.5, 15, 10.6), (4.5, 20.8, 14.6), 0.9, OAK)
    s.part("HW_HOIST", (4.5, 20.9, 15.9))
    return s, hang


def works_roof(colors, seed):
    s, rng = House(), np.random.default_rng(seed)
    for k in range(3):  # three teeth, their lit faces to the left
        x0, x1 = -13.9 + k * 9.3, -13.9 + (k + 1) * 9.3
        s.hull([(x, y, z) for x, y in ((x0, 14), (x1, 14), (x0 + 0.6, 21.6), (x1, 14.6)) for z in (-10.4, 10.4)], BOARDS[k])
        for j in range(4):
            z0, z1 = 11.6 - j * 5.8, 11.6 - (j + 1) * 5.8
            for a, b in ((0, 0.5), (0.5, 1)):
                p = lambda t, z: (x1 + 0.4 + (x0 - x1 - 0.2) * t, 14.6 + 7.6 * t, z)  # noqa: E731
                sheets(s, p(a, z0), p(a, z1), p(b, z0), p(b, z1), 1, rng, 0.6, j + k, colors)
        for z in (-6.6, 0, 6.6):
            s.panes.box((x0 + 0.1, 17.6, z), (0.4, 4.6, 5), GLOW)
        for z in (-10, -3.3, 3.3, 10):
            s.beam((x0 - 0.2, 14, z), (x0 + 0.4, 22.6, z), 0.9, OAK)
        s.beam((x0 + 0.5, 22, -12.2), (x0 + 0.5, 22, 12.2), 1.1, shade(COPPER, 0.95))
        for z in (-12, 12):
            s.hull([(x0 + 0.5 + a, 22 + b, z) for a, b in ((-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6))] + [(x0 - 0.6, 25.4, z + math.copysign(2, z))], COPPER)
    return s


def forge():
    """Open-fronted smithy round a great hearth; its stack stands taller than the houses."""
    s = House()
    s.box((0, 1.4, 0), (27, 2, 20), shade(DARK, 0.96))
    r = House()
    stone(r, 27, 5, 2, 12.6, 0.97, 71, {2: [(-8, 7.6, 2.4, 4), (8, 7.6, 2.4, 4)]}, 5, at=(0, -8))
    s.merge(r)
    for x in (-13, 13):
        for z in (0, 9):
            s.box((x, 7.4, z), (2.1, 11, 2.1), OAK, top=0.86)
            s.box((x, 2.8, z), (2.8, 1.6, 2.8), IRON, top=0.9)
        for a, b in ((3.4, 0), (5.6, 9)):
            s.beam((x, 8, b), (x, 12.4, a), 0.9, OAK)
    s.box((0, 13, 1), (28.4, 1.3, 19.6), OAK)
    s.box((0, 4.4, -2.6), (10, 5, 6), shade(DARK, 1.04), top=0.94)  # hearth and its hood
    s.box((0, 6.95, -2.2), (7.4, 0.5, 4.4), SOOT)
    s.hull([(a * x, y, z) for a in (-1, 1) for x, y, z in ((5.6, 11, 1.2), (5.6, 11, -6), (5.6, 12.4, 1.2), (5.6, 12.4, -6), (3, 17, -2), (3, 17, -6.6))], shade(COPPER, 0.85))
    for e in (-1, 1):
        s.beam((e * 5, 6.8, 0.2), (e * 5.2, 11.2, 0.8), 0.8, IRON)
    s.part("HW_FORGE_FIRE_GLOW", (0, 7, -2.2))
    stack = Shape().box((0, 24, -5), (7, 24, 6), shade(DARK, 1.0), top=0.7)
    for k in range(5):
        for e in (-1, 1):
            q = 1 - 0.3 * (k * 4.6 + 2) / 24
            stack.box((e * 3.2 * q, 14.4 + k * 4.6, -5 + 2.6 * q * (-1) ** k), (2, 1.7, 1.4), shade(DARK, 1.14 - 0.08 * (k % 2)))
    stack.box((0, 36.2, -5), (6.4, 1.6, 5.6), IRON)
    for e in (-1, 1):
        for f in (-1, 1):
            stack.hull([(e * 2.6 + a, 36.6, -5 + f * 2.2 + b) for a in (-0.7, 0.7) for b in (-0.7, 0.7)] + [(e * 3.6, 41, -5 + f * 3)], IRON)
    s.add(stack)
    s.part("HW_FLUE_GLOW", (0, 37, -5))
    return s, []


def forge_roof(colors, seed):
    s, rng = House(), np.random.default_rng(seed)
    for e in (1, -1):  # two slopes, open where the stack comes through
        z0, z1 = (12.4, 0.4) if e > 0 else (-12, -0.6)
        for k in range(6):
            x0, x1 = -15.4 + k * 5.14, -15.4 + (k + 1) * 5.14
            for a, b in ((0, 0.5), (0.5, 1)):
                if e < 0 and k in (2, 3):
                    continue
                p = lambda t, x: (x, 13.7 + 8.4 * t + 1.2 * abs(x / 15.4) ** 3, z0 + (z1 - z0) * t)  # noqa: E731
                q = (x0, x1) if e > 0 else (x1, x0)
                sheets(s, p(a, q[0]), p(a, q[1]), p(b, q[0]), p(b, q[1]), 1, rng, 0.62, k, colors)
    for x in (-13.6, 13.6):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((13.6, -10.6), (13.6, 10.8), (21.6, -0.2))], BOARDS[0])
        for f in (-1, 1):
            s.beam((x * 1.12, 13.9, f * 12), (x * 1.16, 26.4, -f * 3), 1.2, OAK)
    s.box((0, 22.6, 0), (29.6, 1.1, 1.8), shade(COPPER, 0.92))
    return s


def shop_house():
    """Living rooms over an open shop front. Everything in the shop is a piece of its own: see trade()."""
    s = House()
    s.box((0, 1.2, 0), (25, 1.6, 20), shade(DARK, 0.96))
    r = House()
    stone(r, 25, 10, 2, 13, 0.98, 81, {1: [(0, 8, 2.2, 4)], 2: [(-6, 0, 6, 0), (5, 8, 2.4, 4)], 3: [(0, 8, 2.2, 4)]}, 5, at=(0, -5))
    s.merge(r)
    for x in (-1, 1):
        s.box((x * 11.6, 7.4, 5), (1.8, 11, 9.6), shade(STONE, 0.9))
        s.box((x * 11.4, 7.6, 9.4), (3.2, 11.2, 2.8), shade(DARK, 1.08), top=0.88)
        s.box((x * 11.4, 2.6, 9.4), (4, 1.6, 3.6), shade(DARK, 0.9))
        s.hull([(x * 11.4 + a, y, z) for a in (-0.9, 0.9) for y, z in ((10, 10.6), (13, 10.6), (13, 13))], OAK)
    s.box((0, 13.2, 4), (26, 1.4, 14), OAK)
    hang = timber(s, 26.4, 21.6, 14.6, 22.8, 82, {0: [(-7.6, 18.8, 2.6, 4), (7.6, 18.8, 2.6, 4)], 1: [(0, 18.8, 2.4, 4)], 2: [(0, 18.8, 2.4, 4)], 3: [(0, 18.8, 2.4, 4)]}, (0, 1))
    return s, hang


def shop_roof(colors, seed):
    s = House()
    top = prow(s, 26.4, 21.6, 23.4, 17, 2.8, 4, 3, colors, seed, 3.2, 5.5, at=(0, 1))
    r = House()  # one tall pointed dormer over the sign
    prow(r, 6, 7, 28.4, 8, 1.2, 1, 3, colors, seed + 2, 1, 3, LIME, False, False, True)
    r.box((0, 26.4, 0), (6.6, 6, 6), LIME)
    sash(r, 0, 27.4, 3.1, 2.6, 4, False)
    s.merge(r, (0, 0, 8.6))
    spike(s, 8, top + 0.6, 1, 6)
    return s


def guard_post():
    """Squat fort: a stair up the side to a fighting deck behind iron-shod battlements."""
    s = House()
    stone(s, 20, 20, 2, 15, 0.92, 91, {0: [(0, 0, 6, 0)], 1: [(0, 9, 1.4, 4.6)], 2: [(-4, 9, 1.4, 4.6), (4, 9, 1.4, 4.6)], 3: [(3, 9, 1.4, 4.6)]}, 8)
    s.box((0, 15.6, 0), (22, 1.5, 22), shade(DARK, 1.12))
    s.box((0, 16.5, 0), (20, 0.4, 20), shade(DARK, 0.96))
    for side in range(4):
        r = Shape()
        for x in (-8.6, -2.9, 2.9, 8.6):
            if side == 3 and x < -5:
                continue  # the stair comes up here
            r.box((x, 18.4, 10), (3.9, 4.2, 1.8), shade(STONE, 0.9), top=0.92)
            r.hull([(x + a, y, 10 + b) for a, y, b in ((-2.1, 20.2, -1.1), (2.1, 20.2, -1.1), (-2.1, 20.2, 1.1), (2.1, 20.2, 1.1), (0, 22.8, 0.3))], IRON)
        for x in (-7, 0, 7):
            r.hull([(x + a, y, z) for a in (-0.8, 0.8) for y, z in ((12, 9), (15, 9), (15, 11.4), (14, 11.2))], shade(DARK, 1.0))
        s.add(r, yaw=90 * side)
    for k in range(10):
        s.box((-12.4, 1.0 + k * 1.52 - 0.6, 8.6 - k * 1.86), (4, 2.6, 2.2), shade(DARK, 1.12 - 0.05 * (k % 3)))
    s.hull([(-12.4 + a, y, z) for a in (-1.8, 1.8) for y, z in ((-2, 9.6), (-2, -9.4), (13.4, -9.4), (0, 9.6))], shade(DARK, 0.86))
    doorway(s, 0, 2.2, 10, 0.9, "HW_DOOR_HOT")
    s.part("HW_BRAZIER", (6, 16.7, 6), 0, 0.8)
    s.cylinder((-6, 16, -6), 0.7, 14, OAK, 6, 0.4)
    s.part("HW_PENNON", (-6, 29.4, -6))
    s.box((0, 13.4, 10.2), (9, 1, 1), IRON)
    for x in (-3.6, 0, 3.6):
        s.hull([(x + a, 13.4 + b, 10.4) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))] + [(x, 12.6, 14)], COPPER)
    return s, []


# ---------------------------------------------------------------- what tells one house from the next
def extras(kit):
    s = Shape()  # shutter leaf: hinge at the origin, hanging out along +X
    for k in range(2):
        s.box((0.45 + k * 0.85, 0, 0), (0.8, 5 - 0.3 * k, 0.32), shade(HOT, 1 - 0.1 * k))
    for y in (-1.6, 1.6):
        s.hull([(x, y + e, 0.3) for x, h in ((-0.1, 0.35), (1.7, 0.1)) for e in (-h, h)] + [(0, y, 0)], IRON)
    kit.mesh("HW_SHUTTER_HOT", s, solid=False)
    s = Shape()
    for k in range(2):
        s.box((0.45 + k * 0.85, 0, 0), (0.8, 5 - 0.3 * k, 0.32), shade(TEAL, 1 - 0.1 * k))
    for y in (-1.6, 1.6):
        s.hull([(x, y + e, 0.3) for x, h in ((-0.1, 0.35), (1.7, 0.1)) for e in (-h, h)] + [(0, y, 0)], IRON)
    kit.mesh("HW_SHUTTER_DARK", s, solid=False)
    for name in ("HW_SHUTTER_HOT", "HW_SHUTTER_DARK"):
        want(kit, name, swing=150)

    s = Shape()  # hanging lantern, chain and cage; the flame apart
    s.beam((0, 0, 0), (0, -1.4, 0), 0.22, IRON)
    s.cylinder((0, -2.2, 0), 1.15, 0.9, IRON, 6, 0.3)
    s.cylinder((0, -5, 0), 0.95, 0.5, IRON, 6)
    for a in range(3):
        t = 2.1 * a
        s.beam((math.sin(t) * 0.85, -4.7, math.cos(t) * 0.85), (math.sin(t) * 0.95, -2.1, math.cos(t) * 0.95), 0.2, IRON)
    kit.mesh("HW_LANTERN", s, solid=False)
    kit.fit("HW_LANTERN", "HW_FLAME_GLOW", (0, -4.7, 0), 0, 0.85)

    s = Shape()  # pair of barn doors' leaf, 5 by 9.8, hinge at the origin
    for k in range(4):
        s.box((0.7 + k * 1.27, 4.8, 0.1), (1.2, 9.4 - 0.2 * (k % 2), 0.5), shade(HOT, (0.9, 0.8, 0.95, 0.84)[k]))
    for y in (1.6, 8):
        s.box((2.5, y, 0.45), (5, 0.8, 0.3), IRON)
    s.beam((0.4, 1.8, 0.5), (4.8, 7.8, 0.5), 0.6, IRON)
    kit.mesh("HW_BARNDOOR", s)
    want(kit, "HW_BARNDOOR", swing=100)

    s = Shape()  # hoist hook on its chain
    for k in range(5):
        s.box((0, -0.7 - k * 1.2, 0), (0.7, 1.3, 0.28), IRON, yaw=90 * (k % 2))
    s.box((0, -7, 0), (1.4, 1.2, 1), shade(COPPER, 0.9))
    for a, b in (((0, -7.4), (0.2, -8.4)), ((0.2, -8.4), (-0.7, -9.2)), ((-0.7, -9.2), (-1.3, -8.3))):
        s.beam((a[0], a[1], 0), (b[0], b[1], 0), 0.5, IRON)
    kit.mesh("HW_HOIST", s, solid=False, anim="Sway")
    want(kit, "HW_HOIST", (1, 0, 0), 4, 8)

    s = Shape()  # long torn pennon streaming from a pole
    for k in range(4):
        x0, x1 = 0.3 + k * 2.2, 0.3 + (k + 1) * 2.2
        z0, z1 = 0.5 * math.sin(k * 1.5), 0.5 * math.sin((k + 1) * 1.5)
        h0, h1 = 3.4 - 0.75 * k, 3.4 - 0.75 * (k + 1)
        s.hull([(x, -0.4 * n + e * h / 2 - 1.6, z + t) for x, h, z, n in ((x0, h0, z0, k), (x1, h1, z1, k + 1)) for e in (-1, 1) for t in (-0.08, 0.08)], shade(HOT, 1 - 0.07 * (k % 2)))
    kit.mesh("HW_PENNON", s, solid=False, anim="Sway")

    s = Shape()  # smoke only shows as an effect; the mesh is the glowing throat of the flue
    s.cylinder((0, -0.5, 0), 1.6, 0.8, 0x8A3A1C, 8)
    kit.mesh("HW_FLUE_GLOW", s, solid=False, anim="Flicker", effect="Smoke", emit=(0, 1, 0))

    s = Shape()  # hearth fire: five tongues over coals
    rng = np.random.default_rng(3)
    for k in range(5):
        a, h = 1.26 * k, rng.uniform(2, 3.4)
        x, z = math.sin(a) * 1.2, math.cos(a) * 0.9
        s.hull([(x + p * 0.75, 0.3, z + q * 0.75) for p, q in ((1, 0), (-0.5, 0.87), (-0.5, -0.87))] + [(x * 1.25, h * 0.45, z * 1.25), (x * 0.4, h, z * 0.4)], (0xF08A2E, 0xF5B044, 0xE8662A)[k % 3])
    s.rock((0, 0.2, 0), (4.4, 1, 3.6), 0xB23C1E, 2, 12)
    kit.mesh("HW_FORGE_FIRE_GLOW", s, solid=False, anim="Flicker", effect="Fire", emit=(0, 1, 0))

    s = Shape()  # brazier: an iron crown on three bent legs
    lathe(s, (0, 0, 0), [(0.7, 2.6), (1.9, 3.4), (2.1, 4.4), (1.7, 4.3)], IRON, 8)
    for k in range(4):
        t = math.pi / 2 * k + 0.4
        u = np.array((math.sin(t), 0, math.cos(t)))
        s.beam(u * 2 + (0, -0.8, 0), u * 0.6 + (0, 3, 0), 0.5, IRON)
        s.hull([u * 1.9 + (0, 3.8, 0) + p for p in ((0.35, 0, 0), (-0.35, 0, 0), (0, 0, 0.35), (0, 0, -0.35))] + [u * 2.7 + (0, 6.4, 0)], IRON)
    kit.mesh("HW_BRAZIER", s)
    kit.fit("HW_BRAZIER", "HW_FORGE_FIRE_GLOW", (0, 4, 0), 0, 0.8)

    s = Shape()  # chimney stack against a wall behind it, 26 studs
    s.box((0, 5, 0), (5.4, 18, 4.4), shade(DARK, 0.95), top=0.84)
    s.box((0, 19.6, 0), (4, 12, 3.4), shade(DARK, 1.04), top=0.9)
    for k in range(7):
        s.box(((-1) ** k * (2.2 - 0.09 * k), -1 + k * 3.9, 0.7 * (-1) ** (k // 2)), (1.8, 2, 3.0 - 0.1 * k), shade(DARK, 1.16 - 0.07 * (k % 3)))
    s.box((0, 25.6, 0), (5, 1.3, 4.4), IRON)
    for x in (-1.7, 1.7):
        s.hull([(x + a, 26, b) for a in (-0.5, 0.5) for b in (-1.6, 1.6)] + [(x * 1.4, 29, -1.4), (x * 1.4, 29, 1.4)], IRON)
    kit.mesh("HW_STACK", s)
    kit.fit("HW_STACK", "HW_FLUE_GLOW", (0, 26.4, 0), 0, 0.7)

    s = House()  # stove pipe with its turning cowl
    s.cylinder((0, 0, 0), 0.95, 9, shade(COPPER, 0.86), 8)
    for y in (2.6, 8):
        s.cylinder((0, y, 0), 1.25, 0.7, IRON, 8)
    s.part("HW_COWL", (0, 9, 0), 0, 0.8)
    raise_(kit, "HW_PIPE", s)

    s, rng = House(), np.random.default_rng(5)  # pointed porch on two raking posts, deck top at the door sill
    for e in (-1, 1):
        s.box((e * 4.4, 4.6, 4), (1.4, 13, 1.4), OAK, top=0.8)
        s.box((e * 4.4, 0, 4), (2.2, 3, 2.2), shade(DARK, 1.1), top=0.85)
        s.beam((e * 4.4, 8, 3.6), (e * 1.2, 12.6, 3.8), 0.7, OAK)
        for a, b in ((0, 0.5), (0.5, 1)):
            p = lambda t, z: (e * (6 * (1 - t)), 10.6 + 5.6 * t ** 1.3, z)  # noqa: E731
            q = (5.6, -0.4) if e > 0 else (-0.4, 5.6)
            sheets(s, p(a, q[0]), p(a, q[1]), p(b, q[0]), p(b, q[1]), 1, rng, 0.55, int(a * 2))
        s.beam((e * 6, 10.6, 5.7), (-e * 1.6, 18.2, 6), 0.9, OAK)
    s.hull([(x, y, z) for x, y in ((-4.6, 10.8), (4.6, 10.8), (0, 15.4)) for z in (0, 0.5)], BOARDS[0])
    s.part("HW_LANTERN", (0, 11.6, 4.6))
    raise_(kit, "HW_PORCH", s)

    s, rng = House(), np.random.default_rng(6)  # lean-to store: its roof is a step up to the next
    s.box((0, 1.4, 4), (10, 10.4, 7.4), BOARDS[1])
    for x in (-4.9, 0, 4.9):
        s.box((x, 2.4, 7.8), (1, 8.2, 1), OAK)
    s.box((2.45, 2.6, 7.75), (3.4, 6, 0.5), shade(OAK, 0.8))
    for k in range(4):
        sheets(s, (-5.8 + k * 2.9, 6.6, 9.4), (-2.9 + k * 2.9, 6.6, 9.4), (-5.8 + k * 2.9, 9.4, -0.2), (-2.9 + k * 2.9, 9.4, -0.2), 1, rng, 0.6, k, SLATE)
    for k in range(4):
        s.cylinder((-3.7 + (k % 2) * 1.5, 0.8 + (k // 2) * 1.3, 7.2), 0.75, 2.2, shade(WOOD, 0.9 + 0.1 * k), 6, pitch=90)
    raise_(kit, "HW_LEANTO", s)


def houses(kit):
    """Every kind: body, its roofs, and the plinths that make two or three different houses of it."""
    kinds = {  # body, roof, look of each roof, plinth (w, d, door x, door width), light, variants of (roof, shutters, more pieces)
        "KEEP": (keep_house, keep_roof, 19, 18, 0, 8, {
            "A": ("GREEN", "HOT", [("HW_STACK", (-10.4, 0, -2), 90)]),
            "B": ("SLATE", "DARK", [("HW_PORCH", (0, 1.4, 8.6), 0), ("HW_PIPE", (6, 33, -5), 0)]),
            "C": ("RUST", None, [("HW_LEANTO", (9, 0, -1), 90), ("HW_PIPE", (-6, 33, -5), 0)])}),
        "PROW": (prow_house, prow_roof, 23, 27, 0, 8, {
            "A": ("GREEN", "HOT", [("HW_PORCH", (0, 1.4, 13), 0), ("HW_STACK", (11.4, 0, -6), -90)]),
            "B": ("SLATE", "DARK", [("HW_LEANTO", (-10.8, 0, -4), -90), ("HW_PIPE", (5, 19, -6), 0)]),
            "C": ("RUST", "HOT", [("HW_STACK", (0, 0, -13.6), 0)])}),
        "MANOR": (manor, manor_roof, 32, 22, -3, 9, {
            "A": ("GREEN", "HOT", [("HW_PORCH", (-3, 1.4, 10.6), 0), ("HW_STACK", (-19, 0, 0), 90)]),
            "B": ("SLATE", "HOT", [("HW_STACK", (-6, 0, -11.6), 0), ("HW_STACK", (5, 0, -11.6), 0)])}),
        "BUNK": (bunk_house, bunk_roof, 35, 19, 0, 0, {
            "A": ("SLATE", None, [("HW_STACK", (-18.6, 0, -2), 90)]),
            "B": ("RUST", None, [("HW_LEANTO", (-17, 0, -3), -90), ("HW_PIPE", (6, 28, -5), 0)])}),
        "VAULT": (vault_house, vault_roof, 18, 17, -1.4, 7, {
            "A": ("GREEN", None, [("HW_PIPE", (4, 11, -4), 0)]),
            "B": ("SLATE", None, [("HW_LEANTO", (0, 0, -8.6), 180), ("HW_PIPE", (-4, 11, -3), 0)]),
            "C": ("RUST", None, [("HW_STACK", (0, 0, -10.6), 0)])}),
        "WORKS": (works, works_roof, 29, 23, 4.5, 13, {
            "A": ("GREEN", "HOT", [("HW_STACK", (-15.4, 0, 0), 90)]),
            "B": ("SLATE", "DARK", [("HW_LEANTO", (13.6, 0, 0), 90), ("HW_PIPE", (-8, 15, -8), 0)])}),
        "FORGE": (forge, forge_roof, 29, 22, 0, 0, {"A": ("SLATE", None, []), "B": ("RUST", None, [("HW_LEANTO", (13.6, 0, -4), 90)])}),
        "GUARD": (guard_post, None, 21, 21, 0, 8, {"A": (None, None, [])}),
    }
    looks = {"GREEN": GREEN, "SLATE": SLATE, "RUST": RUST}
    kit.plinth_at = {}
    for n, (kind, (body, cap, w, d, door, wide, variants)) in enumerate(kinds.items()):
        shape, hang = body()
        raise_(kit, f"HW_{kind}", shape, (door, 7, d / 2 + 5))
        for look in {v[0] for v in variants.values()} - {None}:
            raise_(kit, f"HW_{kind}_ROOF_{look}", cap(looks[look], 7 + n))
        for k, (letter, (look, shut, more)) in enumerate(variants.items()):
            host = f"HW_{kind}_{letter}"
            kit.mesh(host, plinth(w, d, 10 * n + k, 2.0, door, wide, wide > 0), seat="plot")
            kit.plinth_at[host] = door
            kit.fit(host, f"HW_{kind}")
            if look:
                kit.fit(host, f"HW_{kind}_ROOF_{look}")
            if shut:
                for x, y, z, e, h in hang:
                    kit.fit(host, f"HW_SHUTTER_{shut}", (x, y, z), -18 if e > 0 else 198)
            for mesh, at, yaw in more:
                kit.fit(host, mesh, at, yaw)
    raise_(kit, "HW_SHOP", shop_house()[0], (0, 8, 16))
    for look in ("GREEN", "RUST"):
        raise_(kit, f"HW_SHOP_ROOF_{look}", shop_roof(looks[look], 30))


# ---------------------------------------------------------------- shops. No goods are modelled into anything: every place where
# something is shown is a slot (Set.show) holding a plain grey stand-in until real items exist.
SMALL, TALL, LONG, BROAD, HERO = (1.4, 1.4, 1.4), (1.4, 3.2, 1.4), (5, 1.2, 1.4), (3, 2, 2), (3, 4, 3)
FIXTURES = {  # piece -> its slots: at, size, yaw
    "HW_COUNTER": [((-3, 4.2, 0.1), TALL, 0), ((-1, 4.2, 0.1), SMALL, 0), ((1, 4.2, 0.1), SMALL, 0), ((3, 4.2, 0.1), TALL, 0)],
    "HW_SHELF": [((x, y, 0.1), size, 0) for y, size in ((1.6, TALL), (5.7, SMALL)) for x in (-2.7, 0, 2.7)],
    "HW_RACK": [((0, y, 0.85), LONG, 0) for y in (2.2, 4.3, 6.4)],
    "HW_CASE": [((x, 3.7, 0), SMALL, 0) for x in (-2.4, -0.8, 0.8, 2.4)],
    "HW_PEDESTAL": [((0, 3.2, 0), HERO, 0)],
    "HW_HOOKS": [((x, 4.6, 0.7), TALL, 0) for x in (-3, -1, 1, 3)],
    "HW_TABLE": [((-1.8, 2.9, 0), BROAD, 0), ((1.8, 2.9, 0), BROAD, 0)],
}


def held_pieces(kit):
    kit.mesh("HW_HOLD_BOX", Shape().box((0, 0.6, 0), (1.2, 1.2, 1.2), 0x8A8F98, top=0.92))
    kit.mesh("HW_HOLD_CRATE", Shape().box((0, 0.8, 0), (2.7, 1.6, 1.7), 0x8A8F98, top=0.94).box((0, 1.65, 0), (2.8, 0.3, 1.8), 0xA49C8C))
    s = Shape()
    lathe(s, (0, 0, 0), [(0.55, 0), (0.62, 1.5), (0.22, 2.1), (0.22, 2.7)], 0xA49C8C, 6)
    kit.mesh("HW_HOLD_BOTTLE", s)
    s = Shape().hull([(x, y, z) for x, y, z in ((-1, 0.35, 0.1), (-1, 0.95, 0.1), (1.9, 0.4, 0.1), (1.9, 0.9, 0.1), (2.4, 0.65, 0.1), (-1, 0.65, 0.3), (1.9, 0.65, 0.3), (-1, 0.65, -0.1), (1.9, 0.65, -0.1))], 0x8A8F98)
    s.box((-1.1, 0.65, 0.1), (0.3, 1.2, 0.5), 0x6C7079).box((-1.8, 0.65, 0.1), (1.2, 0.35, 0.35), 0xA49C8C)
    kit.mesh("HW_HOLD_BLADE", s)
    s = Shape()
    lathe(s, (0, 0, 0), [(0.25, 0), (0.62, 0.35), (0.62, 0.8), (0.2, 1.15)], 0xA49C8C, 7)
    kit.mesh("HW_HOLD_FRUIT", s)
    kit.mesh("HW_HOLD_ROLL", Shape().cylinder((-1.3, 0.6, 0), 0.6, 2.6, 0xA49C8C, 7, roll=-90))
    s = Shape().box((0, 0.3, 0), (1.1, 0.6, 0.9), 0x6C7079)
    s.cylinder((0, 0.95, -0.1), 0.4, 0.2, 0xA49C8C, 8, pitch=90)
    kit.mesh("HW_HOLD_RING", s)
    kit.mesh("HW_HOLD_BUST", Shape().box((0, 1.2, 0), (2.4, 2.4, 1.6), 0x8A8F98, top=1.12).box((0, 3.1, 0), (1.3, 1.3, 1.3), 0xA49C8C, top=0.85))


def shop_pieces(kit):

    s = Shape()  # counter, 8.6 wide: raked slate front, copper-edged top
    s.box((0, 1.7, 0), (7.8, 3.8, 2.4), shade(OAK, 1.05), top=1.06)
    for k in range(5):
        s.hull([(-3.8 + k * 1.52 + x, y, z) for x in (0.06, 1.46) for y, z in ((-0.1, 1.2), (3.6, 1.35), (-0.1, 1.7 + 0.12 * (k % 2)), (3.6, 1.5))], BOARDS[k % 3])
    for e in (-1, 1):
        s.hull([(e * 4 + a, y, z) for a in (-0.4, 0.4) for y, z in ((-0.1, -1.2), (-0.1, 2.0), (3.7, -1.2), (3.7, 1.5))], OAK)
        s.hull([(e * 4.2 + a, 3.9 + b, 1.7) for a in (-0.35, 0.35) for b in (-0.35, 0.35)] + [(e * 5.1, 4.5, 2.6)], COPPER)
    s.box((0, 3.95, 0.1), (8.8, 0.5, 3.4), shade(WOOD, 1.05))
    s.box((0, 3.95, 1.85), (9, 0.62, 0.3), COPPER)
    kit.mesh("HW_COUNTER", s)
    s = Shape()  # shelves, back to a wall
    for e in (-1, 1):
        s.hull([(e * 4.2 + a, y, z) for a in (-0.35, 0.35) for y, z in ((0, -0.9), (0, 1), (8.4, -0.9), (8.4, 0.6), (9.6, -0.9))], OAK)
    for y in (1.35, 5.45):
        s.box((0, y, 0), (8.2, 0.45, 2), shade(WOOD, 1.0))
        s.box((0, y + 0.1, 1.05), (8.4, 0.7, 0.25), shade(COPPER, 0.9))
    s.box((0, 4.4, -0.8), (8.2, 8, 0.3), shade(OAK, 0.8))
    s.box((0, 8.7, -0.2), (9, 0.6, 1.6), OAK)
    kit.mesh("HW_SHELF", s)
    s = Shape()  # weapon rack: two posts like tusks, iron arms
    for e in (-1, 1):
        s.box((e * 1.7, 3.8, 0), (0.9, 7.8, 0.9), OAK, top=0.75)
        s.box((e * 1.7, 0.2, 0.2), (1.3, 0.7, 2.8), shade(OAK, 0.9))
        s.hull([(e * 1.7 + a, 7.5, b) for a in (-0.35, 0.35) for b in (-0.35, 0.35)] + [(e * 2.8, 9.6, 0.3)], COPPER)
        for y in (2.1, 4.2, 6.3):
            s.beam((e * 1.7, y, 0.3), (e * 1.7, y, 1.5), 0.35, IRON)
            s.beam((e * 1.7, y, 1.45), (e * 1.7, y + 0.8, 1.7), 0.3, IRON)
    s.box((0, 7.3, 0), (4.6, 0.7, 0.6), shade(OAK, 1.1)).box((0, 0.9, 0), (3.6, 0.5, 0.5), shade(OAK, 1.1))
    kit.mesh("HW_RACK", s)
    s = Shape()  # low display case with its lid propped back on a hinge
    s.box((0, 1.7, 0), (6.8, 3.4, 2.4), shade(OAK, 1.0), top=1.05)
    s.box((0, 3.5, 0), (6.6, 0.3, 2.2), shade(TEAL, 0.8))
    for z in (-1.25, 1.25):
        s.box((0, 3.8, z), (7.2, 0.8, 0.3), COPPER)
    for x in (-3.45, 3.45):
        s.box((x, 3.8, 0), (0.3, 0.8, 2.4), COPPER)
    kit.mesh("HW_CASE", s)
    s = Shape()  # lid: hinge along X at the origin
    for x in (-3.4, 0, 3.4):
        s.box((x, 0.15, 1.25), (0.3, 0.3, 2.5), COPPER)
    for z in (0.1, 2.5):
        s.box((0, 0.15, z), (7, 0.3, 0.3), COPPER)
    s.verts = [(x, y * math.cos(1.9) + z * math.sin(1.9), z * math.cos(1.9) - y * math.sin(1.9)) for x, y, z in s.verts]
    kit.mesh("HW_CASE_LID", s, solid=False)
    want(kit, "HW_CASE_LID", (1, 0, 0), swing=108)
    s = Shape()  # pedestal
    s.box((0, 0.3, 0), (4, 1.4, 4), shade(DARK, 0.9), top=0.92)
    s.box((0, 1.8, 0), (2.8, 1.9, 2.8), shade(DARK, 1.1), top=0.9)
    s.box((0, 2.95, 0), (3.8, 0.5, 3.8), COPPER)
    for a in range(4):
        r = Shape().hull([(x, y, 1.7) for x, y in ((-0.4, 2.7), (0.4, 2.7), (0, 1.2))] + [(x, 2.7, 2.2) for x in (-0.4, 0.4)], shade(COPPER, 0.85))
        s.add(r, yaw=90 * a)
    kit.mesh("HW_PEDESTAL", s)
    s = Shape()  # rail of hooks on two brackets
    s.box((0, 8.2, 0), (8.4, 0.7, 0.6), OAK)
    for x in (-3.8, 3.8):
        s.beam((x, 7, -0.9), (x, 8.2, 0), 0.5, OAK)
    for x in (-3, -1, 1, 3):
        s.beam((x, 8, 0.2), (x, 7.7, 0.8), 0.25, IRON).beam((x, 7.75, 0.8), (x, 8.2, 1.1), 0.22, IRON)
    kit.mesh("HW_HOOKS", s, solid=False)
    s = Shape()  # trestle table
    for k in range(3):
        s.box((0, 2.7, -1.0 + k), (7.4, 0.4, 0.94), shade(WOOD, 0.95 + 0.06 * k))
    for x in (-2.8, 2.8):
        s.beam((x, 0, -1.3), (x, 2.6, 0.8), 0.45, OAK).beam((x, 0, 1.3), (x, 2.6, -0.8), 0.45, OAK)
    kit.mesh("HW_TABLE", s)
    s = Shape()  # till: strong box with a crank
    s.box((0, 0.6, 0), (1.9, 1.2, 1.5), IRON).box((0, 1.5, -0.2), (1.7, 0.7, 1.0), shade(COPPER, 0.95), top=0.8)
    s.box((0, 0.55, 0.8), (1.4, 0.7, 0.2), COPPER).beam((0.95, 0.9, 0), (1.4, 0.9, 0), 0.22, IRON).beam((1.4, 0.8, 0), (1.4, 1.8, 0.2), 0.2, IRON)
    kit.mesh("HW_TILL", s)
    s = Shape()  # scales
    s.cylinder((0, 0, 0), 0.8, 0.4, IRON, 8, 0.5).cylinder((0, 0.3, 0), 0.16, 2.3, COPPER, 6)
    kit.mesh("HW_SCALES", s)
    s = Shape().box((0, 0, 0), (2.8, 0.2, 0.2), COPPER)  # beam and pans, turning on their middle
    for e in (-1, 1):
        for a in (-0.4, 0.4):
            s.beam((e * 1.3, 0, 0), (e * 1.3 + a, -1.3, 0), 0.07, IRON)
        s.cylinder((e * 1.3, -1.55, 0), 0.35, 0.25, COPPER, 8, 0.65)
    kit.mesh("HW_SCALES_BEAM", s, solid=False, anim="Sway")
    want(kit, "HW_SCALES_BEAM", (0, 0, 1), 5, 6)
    kit.fit("HW_SCALES", "HW_SCALES_BEAM", (0, 2.6, 0))

    s = Shape()  # sign board: a blade-ended plank with a blank face
    s.hull([(x, y, z) for x, y in ((-4.6, -1.9), (4.6, -1.9), (-5.4, 0.4), (5.4, 0.4), (-4.4, 2.1), (4.4, 2.1), (0, 2.8)) for z in (0, 0.6)], OAK)
    s.hull([(x, y, z) for x, y in ((-4, -1.4), (4, -1.4), (-4.7, 0.4), (4.7, 0.4), (-4, 1.6), (4, 1.6)) for z in (0.5, 0.85)], HOT)
    for e in (-1, 1):
        s.hull([(e * 5 + a, 0.4 + b, 0.3) for a in (-0.5, 0.5) for b in (-0.8, 0.8)] + [(e * 7.2, 1.7, 0.3), (e * 5, 0.4, 0.9)], COPPER)
    kit.mesh("HW_BOARD", s)
    icons = {}
    s = Shape()
    for e in (-1, 1):
        s.beam((-1.2 * e, -1.1, 0.12), (1.3 * e, 1.3, 0.12), 0.42, IRON).beam((-0.95 * e, -0.25, 0.14), (-0.3 * e, -0.9, 0.14), 0.3, IRON)
    icons["BLADE"] = s
    icons["SHIELD"] = Shape().hull([(x, y, z) for x, y in ((-1.1, 1.2), (1.1, 1.2), (-1.1, -0.1), (1.1, -0.1), (0, -1.4)) for z in (0, 0.4)], IRON).box((0, 0, 0.4), (0.3, 2.2, 0.3), COPPER)
    icons["JAR"] = Shape().hull([(x, y, z) for x, y in ((-0.9, -1.2), (0.9, -1.2), (-1, 0.2), (1, 0.2), (-0.45, 0.8), (0.45, 0.8)) for z in (0, 0.4)], IRON).box((0, 1.05, 0.2), (1.2, 0.4, 0.4), IRON)
    icons["LOAF"] = Shape().hull([(x, y, z) for x, y in ((-1.6, -0.7), (1.6, -0.7), (-1.5, 0.4), (1.5, 0.4), (-0.8, 1), (0.8, 1)) for z in (0, 0.4)], IRON)
    icons["CLOTH"] = Shape().hull([(x, y, z) for x, y in ((-1.5, 0.9), (1.5, 0.9), (-1.5, -0.2), (1.5, -0.2)) for z in (0, 0.45)], IRON).hull([(x, y, z) for x, y in ((0.4, 0), (1.5, 0), (0.4, -1.4), (1.5, -1.1)) for z in (0, 0.3)], IRON)
    s = Shape()
    for k in range(8):
        a, b = math.pi * k / 4, math.pi * (k + 1) / 4
        s.beam((math.sin(a) * 0.8, math.cos(a) * 0.8 - 0.3, 0.15), (math.sin(b) * 0.8, math.cos(b) * 0.8 - 0.3, 0.15), 0.35, IRON)
    icons["RING"] = s.box((0, 0.95, 0.2), (0.8, 0.8, 0.4), IRON, roll=45)
    for name, s in icons.items():
        kit.mesh(f"HW_ICON_{name}", s, solid=False)

    s = House()  # market stall frame: raking posts like tusks, a crossed ridge. The cloth is apart.
    for x in (-1, 1):
        for z, h in ((4, 9.4), (-4, 12)):
            s.box((x * 6.6, 0.2, z), (1.7, 1.6, 1.7), IRON, top=0.8)
            s.beam((x * 6.6, -1.6, z), (x * 6.3, h, z * 0.96), 0.9, OAK)
            s.hull([(x * 6.3 + a, h - 0.4, z * 0.96 + b) for a in (-0.45, 0.45) for b in (-0.45, 0.45)] + [(x * 7.6, h + 2.4, z * 1.1)], COPPER)
        s.beam((x * 6.4, 9, 4), (x * 6.4, 11.6, -4), 0.7, OAK)
        s.beam((x * 6.5, 5.6, 3.9), (x * 6.4, 10, 1), 0.5, OAK)
    s.beam((-6.8, 11.5, -3.9), (6.8, 11.5, -3.9), 0.7, OAK).beam((-6.8, 9.1, 3.9), (6.8, 9.1, 3.9), 0.7, OAK)
    s.part("HW_STALL_AWNING", (0, 12, -4))
    s.part("HW_LANTERN", (5.2, 9.2, 4.4), 0, 0.8)
    raise_(kit, "HW_STALL_FRAME", s)


TRADES = {  # icon, counter pieces (piece, x), back pieces (piece, x), a hero out front, what stands in where by slot size
    "BLADES": ("BLADE", ("HW_CASE", "HW_COUNTER"), ("HW_RACK", "HW_RACK"), {"SMALL": "RING", "TALL": "BOTTLE"}),
    "ARMOUR": ("SHIELD", ("HW_COUNTER", "HW_TABLE"), ("HW_HOOKS", "HW_SHELF"), {"SMALL": "BOX", "TALL": "BOX"}),
    "SPARKS": ("JAR", ("HW_COUNTER", "HW_COUNTER"), ("HW_SHELF", "HW_SHELF"), {"SMALL": "BOX", "TALL": "BOTTLE"}),
    "BREAD": ("LOAF", ("HW_COUNTER", "HW_TABLE"), ("HW_SHELF", "HW_HOOKS"), {"SMALL": "FRUIT", "TALL": "BOTTLE"}),
    "CLOTH": ("CLOTH", ("HW_TABLE", "HW_COUNTER"), ("HW_RACK", "HW_SHELF"), {"SMALL": "BOX", "TALL": "BOX", "LONG": "ROLL"}),
    "RINGS": ("RING", ("HW_CASE", "HW_CASE"), ("HW_SHELF", "HW_HOOKS"), {"SMALL": "RING", "TALL": "BOTTLE"}),
}
SIZES = {SMALL: ("SMALL", "BOX"), TALL: ("TALL", "BOTTLE"), LONG: ("LONG", "BLADE"), BROAD: ("BROAD", "CRATE"), HERO: ("HERO", "BUST")}


def fixture(kit, host, piece, at, yaw=0, held=None, tag=""):
    """A counter, shelf or rack on a host, with its slots. Slots belong to the host, so one mesh serves every trade."""
    kit.fit(host, piece, at, yaw)
    if piece == "HW_CASE":
        kit.fit(host, "HW_CASE_LID", tuple(turn((0, 4.2, -1.25), yaw) + np.array(at)), yaw)
    n = sum(k.startswith(piece[3:]) for k in kit.meshes[host].get("slots", {}))
    for k, (p, size, turned) in enumerate(FIXTURES[piece]):
        kind, plain = SIZES[size]
        kit.show(host, f"{piece[3:]}_{n + k + 1}", tuple(turn(p, yaw) + np.array(at)), size, "HW_HOLD_" + (held or {}).get(kind, plain), yaw + turned)


def stand(kit, host, keeper, customers):
    """Where the keeper and the customers stand."""
    kit.show(host, "KEEPER", keeper, (3, 6, 3), None, 0, "stand")
    for k, p in enumerate(customers):
        kit.show(host, f"CUSTOMER_{k + 1}", p, (3, 6, 3), None, 180, "stand")


def shops(kit):
    for k, trade in enumerate(("BLADES", "ARMOUR", "SPARKS", "CLOTH", "RINGS")):  # behind an open shop front
        icon, front, back, held = TRADES[trade]
        host = f"HW_SHOP_{trade}"
        kit.mesh(host, plinth(26, 21, 300 + k, 1.6, 0, 20), seat="plot")
        kit.plinth_at[host] = 0
        kit.fit(host, "HW_SHOP")
        kit.fit(host, "HW_SHOP_ROOF_" + ("GREEN", "RUST")[k % 2])
        for x, piece in zip((-5, 5), front):
            fixture(kit, host, piece, (x, 2, 8), 0, held)
        for x, piece in zip((-5.4, 5.4), back):
            fixture(kit, host, piece, (x, 2, 1.1), 0, held)
        if trade in ("BLADES", "ARMOUR"):
            fixture(kit, host, "HW_PEDESTAL", (11.2, 0, 13.4), 0, held)
        kit.fit(host, "HW_TILL", (-1.0, 6.2, 8) if front[0] == "HW_COUNTER" else (1.2, 6.2, 8.2))
        kit.fit(host, "HW_SCALES", (8.6, 6.2, 7.6) if front[1] == "HW_COUNTER" else (-5, 6.2, 7.2))
        for x in (-5.9, 5.9):
            kit.fit(host, "HW_SHOP_AWNING", (x, 13.2, 11.2), 0, 0.92)
        kit.fit(host, "HW_BOARD", (0, 16.8, 13))
        kit.show(host, "SIGN_ICON", (0, 16.8, 13.85), (3, 3, 0.5), f"HW_ICON_{icon}", 0, "icon")
        kit.fit(host, "HW_LANTERN", (0, 12.4, 6))
        if k % 2:
            kit.fit(host, "HW_STACK", (-14.6, 0, -4), 90)
        else:
            kit.fit(host, "HW_LEANTO", (12.2, 0, -5), 90)
        stand(kit, host, (0, 2, 4.4), ((-5, 0, 14), (0, 0, 15.4), (5, 0, 14), (2.6, 0, 18.4)))
    for k, trade in enumerate(("BREAD", "SPARKS", "BLADES", "RINGS", "CLOTH")):  # market stalls
        icon, front, back, held = TRADES[trade]
        host = f"HW_STALL_{trade}"
        s, rng = Shape(), np.random.default_rng(400 + k)  # a duckboard floor
        for j in range(6):
            s.box((-6.1 + j * 2.44, 0.1, -0.3), (2.3, 0.7, 9 + rng.uniform(-0.5, 0.5)), shade(BOARDS[j % 3], rng.uniform(0.92, 1.05)))
        for z in (-3, 2.6):
            s.box((0, -0.8, z), (14, 1.4, 0.9), OAK)
        kit.mesh(host, s)
        kit.fit(host, "HW_STALL_FRAME")
        fixture(kit, host, front[0], (-0.4 if front[0] != "HW_CASE" else 0, 0.45, 2.9), 0, held)
        fixture(kit, host, back[0], (0, 0.45, -3), 0, held)
        kit.fit(host, "HW_TILL" if k % 2 else "HW_SCALES", (0.1 if front[0] == "HW_COUNTER" else 5.2, 4.65 if front[0] == "HW_COUNTER" else 0.45, 2.4))
        kit.fit(host, "HW_BOARD", (0, 11, 4.6), 0, 0.72)
        kit.show(host, "SIGN_ICON", (0, 11, 5.22), (2.2, 2.2, 0.5), f"HW_ICON_{icon}", 0, "icon")
        stand(kit, host, (0, 0.45, -0.6), ((-3.6, 0, 7.4), (0, 0, 8.4), (3.6, 0, 7.4)))


# ---------------------------------------------------------------- small things for streets and yards
def yard_pieces(kit):
    s = Shape()  # street lamp: an iron claw holding a lantern
    s.box((0, 0, 0), (2.4, 2.8, 2.4), shade(DARK, 0.95), top=0.8)
    s.box((0, 5, 0), (0.95, 9, 0.95), OAK, top=0.8)
    for a, b, t in (((0, 9, 0), (0.7, 12, 0), 0.6), ((0.7, 12, 0), (2.6, 12.8, 0), 0.5), ((2.6, 12.8, 0), (3.6, 12, 0), 0.35)):
        s.beam(a, b, t, IRON)
    s.hull([(-0.5, 9.4, 0.3), (-0.5, 9.4, -0.3), (0.5, 9.4, 0.3), (0.5, 9.4, -0.3), (-2, 13, 0)], COPPER)
    s.box((0, 8.6, 0), (1.4, 0.6, 1.4), IRON)
    kit.mesh("HW_STREETLAMP", s)
    kit.fit("HW_STREETLAMP", "HW_LANTERN", (2.7, 12.7, 0))

    s, rng = Shape(), np.random.default_rng(1)  # stake fence, 11 studs
    for y in (1.3, 3):
        s.box((0, y, 0), (11, 0.5, 0.45), shade(OAK, 1.15))
    for k in range(7):
        x, h, a = -4.8 + k * 1.6, rng.uniform(4, 5.4), rng.uniform(-0.2, 0.2)
        s.hull([(x + p, y, z) for p in (-0.42, 0.42) for y in (-1.6, h - 0.9) for z in (0.2, 0.62)] + [(x + a, h, 0.4)], BOARDS[k % 3])
    kit.mesh("HW_FENCE", s, seat="free")
    s = Shape()  # low dry-stone wall with upright copes like teeth, 11 studs
    for j, (n, y, h, z) in enumerate(((4, -0.4, 3, 2.4), (5, 1.7, 1.3, 2.0))):
        for k in range(n):
            w = 11 / n
            s.box((-5.5 + (k + 0.5) * w, y, 0), (w - 0.12, h, z + rng.uniform(-0.15, 0.2)), shade(DARK, rng.uniform(0.86, 1.12)), top=0.94)
    for k in range(6):
        x = -4.6 + k * 1.84
        s.hull([(x + a, 2.2, b) for a in (-0.75, 0.75) for b in (-0.8, 0.8)] + [(x + rng.uniform(-0.3, 0.3) + a, 3.8 + rng.uniform(-0.3, 0.5), 0) for a in (-0.3, 0.3)], shade(DARK, rng.uniform(1.0, 1.2)))
    kit.mesh("HW_WALL", s, seat="free")

    s = Shape()  # crates and a drum in steps to climb: 4, then 8 studs
    for x, y, z, q, t in ((0, 1.9, 0, 4.2, 4), (4.4, 1.7, 0.6, 3.8, -8), (0.3, 5.9, -0.2, 3.8, 12)):
        r = Shape().box((0, 0, 0), (q - 0.4, q, q - 0.4), shade(WOOD, 0.85))
        for a in (-1, 1):
            for b in (-1, 1):
                r.box((a * (q / 2 - 0.25), 0, b * (q / 2 - 0.25)), (0.7, q + 0.1, 0.7), OAK)
        for e in (-1, 1):
            r.beam((-q / 2 + 0.4, e * -q / 2 + e * 0.4, q / 2 - 0.1), (q / 2 - 0.4, e * q / 2 - e * 0.4, q / 2 - 0.1), 0.45, shade(OAK, 1.2))
            r.box((0, e * q * 0.36, 0), (q + 0.04, 0.5, q + 0.04), shade(IRON, 1.1))
        s.add(r, (x, y, z), t)
    kit.mesh("HW_CRATES", s)
    s = Shape()
    for x, z, k in ((0, 0, 1), (3, 0.7, 0.9), (1.4, 2.7, 0.8)):
        lathe(s, (x, 0, z), [(1.15 * k, -0.4), (1.5 * k, 1.5 * k), (1.15 * k, 3.4 * k)], lambda i, q: shade(WOOD, 0.9 + 0.1 * ((q + i) % 3)), 8)
        s.cylinder((x, 2.3 * k, z), 1.5 * k, 0.35, IRON, 8).cylinder((x, 0.6 * k, z), 1.5 * k, 0.35, IRON, 8)
    kit.mesh("HW_BARRELS", s)
    s = Shape()  # woodpile between two stakes
    for j in range(3):
        for k in range(4 - j):
            s.cylinder((-3 + 0.95 * j + k * 1.9, 0.55 + j * 1.5, -1.8), 0.95, 3.6 + 0.4 * ((j + k) % 2), shade(WOOD, (0.86, 1.05, 1.2)[(j + k) % 3]), 6, pitch=90)
    for x in (-4.3, 4.3):
        s.beam((x, -1, 0), (x * 1.1, 4.6, 0), 0.6, OAK)
    kit.mesh("HW_WOODPILE", s)
    s = Shape()  # washing line, its cloths apart
    for x in (-6, 6):
        s.beam((x, -1.6, 0), (x * 1.06, 8.4, 0), 0.7, OAK).beam((x * 1.06, 7.8, -1.3), (x * 1.06, 7.8, 1.3), 0.4, OAK)
    for z in (-1, 1):
        s.beam((-6.3, 7.8, z), (0, 7.1, z), 0.12, IRON).beam((0, 7.1, z), (6.3, 7.8, z), 0.12, IRON)
    kit.mesh("HW_WASHING", s)
    s = Shape()
    for x, w, h, c, z in ((-3.8, 2.8, 4, 0x9C8F78, 1), (-0.4, 2.2, 3, TEAL, 1), (2.6, 2.6, 4.4, 0xA8683C, 1), (-1.6, 3, 4, 0x8D94A0, -1), (2.4, 2, 2.8, 0xB08B3E, -1)):
        s.hull([(x + p, 7.3 - (0 if q else h), z + (0.1 if q else 0.55) + t) for p in (-w / 2, w / 2) for q in (0, 1) for t in (-0.07, 0.07)] + [(x, 7.2 - h, z + 0.7)], c)
    kit.mesh("HW_LINEN", s, solid=False, anim="Sway")
    kit.fit("HW_WASHING", "HW_LINEN")
    s = Shape()  # stone trough; what grows in it apart
    s.box((0, 0.7, 0), (6.4, 2.8, 2.6), shade(DARK, 1.0), top=1.08)
    s.box((0, 2.1, 0), (6.1, 0.4, 2.2), 0x4A4238)
    for e in (-1, 1):
        s.box((e * 3, 0.9, 0), (0.9, 3.2, 3.1), shade(DARK, 1.15), top=1.05)
    kit.mesh("HW_TROUGH", s)
    s = Shape()
    for k in range(5):
        tuft(s, (-2.2 + k * 1.1, 0, 0.3 * (-1) ** k), 2.2 - 0.3 * (k % 2), 1.2, 5, (0x6D7A4C, 0x7E8659, 0x86709A), k + 70, 0.25, (0.3, 0.2))
    kit.mesh("HW_TROUGH_PLANTS", s, solid=False, anim="Foliage")
    kit.fit("HW_TROUGH", "HW_TROUGH_PLANTS", (0, 2.2, 0))
    s = Shape()  # signpost with three blade-pointed arms, their faces blank
    s.box((0, 0, 0), (2.4, 2.2, 2.4), shade(DARK, 1.0), top=0.8).box((0, 5.4, 0), (0.9, 11, 0.9), OAK, top=0.8)
    s.hull([(a, 10.8, b) for a in (-0.4, 0.4) for b in (-0.4, 0.4)] + [(0.5, 13, 0)], COPPER)
    for y, a, c in ((9.6, 20, HOT), (7.9, 150, BOARDS[2]), (6.3, 260, BOARDS[0])):
        r = Shape().hull([(x, y + b, z) for x, b in ((-1, -0.65), (-1, 0.65), (4.2, 0.65), (4.2, -0.65), (5.6, 0)) for z in (0.4, 0.75)], c)
        s.add(r, yaw=a)
    kit.mesh("HW_SIGNPOST", s)
    s = Shape()  # stakes set in a crossed frame against a charge
    s.beam((-5, 2.2, 0), (5, 2.2, 0), 1, OAK)
    for k in range(5):
        for e in (-1, 1):
            x = -4 + k * 2 + e * 0.4
            u = np.array((x, 2.2, 0))
            d = np.array((0, 0.62, e * 0.78))
            s.hull([u - d * 3.4 + p for p in ((0.35, 0, 0), (-0.35, 0, 0), (0, 0.3, 0.3))] + [u + d * 3 + p for p in ((0.3, 0, 0), (-0.3, 0, 0), (0, 0.3, 0.3))] + [u + d * 4.6], shade(WOOD, 0.8 + 0.1 * (k % 3)))
    kit.mesh("HW_STAKES", s)
    s = Shape()  # climbing frame: decks at 5, 10 and 15 studs
    for x in (-5, 5):
        for z in (-3, 3):
            s.beam((x, -1.5, z), (x * 0.92, 17, z), 0.9, OAK)
    for y, x, w in ((4.6, -2.4, 5.6), (9.6, 2.4, 5.6), (14.6, -1.4, 8)):
        for k in range(3):
            s.box((x, y, -2.4 + 2.4 * k), (w, 0.6, 2.3), shade(WOOD, 0.92 + 0.08 * k))
        for z in (-3.2, 3.2):
            s.box((0, y - 0.6, z), (10.6, 0.7, 0.6), OAK)
    for z in (-3.3, 3.3):
        s.beam((-4.9, 0.6, z), (4.7, 9, z), 0.6, shade(OAK, 1.15)).beam((4.8, 9.2, z), (-4.6, 14.2, z), 0.6, shade(OAK, 1.15))
    kit.mesh("HW_SCAFFOLD", s)

    s, rng = Shape(), np.random.default_rng(17)  # street tree, thrown over by the wind; its leaves apart
    pts = [(0, -1.6, 0), (0.3, 3.4, 0.1), (1.6, 7.6, 0), (4.2, 11, -0.2), (7.4, 12.8, 0)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        s.beam(a, b, 2.2 - 0.45 * k, shade(0x5B4A41, 1 + 0.06 * (k % 2)), 6)
    for k in range(5):
        t = 2 * math.pi * k / 5
        s.beam((math.sin(t) * 2.4, -0.6, math.cos(t) * 2.4), (0, 1.8, 0), 0.8, 0x54443C)
    for a, b in ((pts[2], (0.2, 11.4, 2.4)), (pts[3], (4.4, 14, -2.6)), (pts[3], (7, 10.4, 3))):
        s.beam(a, b, 0.7, 0x5B4A41, 5)
    kit.mesh("HW_TREE", s)
    s = Shape()
    for k, (x, y, z, q) in enumerate(((1.4, 12.6, 2.2, 5.4), (4.6, 14.8, -1.6, 6.4), (7.8, 13.6, 1.4, 6), (10.6, 13.4, -0.8, 4.4), (6.4, 11.6, 3.4, 4.2))):
        for j in range(3):
            s.rock((x + rng.uniform(-1.4, 1.8), y + rng.uniform(-0.7, 0.9), z + rng.uniform(-1.3, 1.3)), (q * 1.15, q * 0.5, q * 0.85), (0x5F7348, 0x6D7F4C, 0x53683F, 0x7E8850)[(k + j) % 4], k * 7 + j, 11)
    kit.mesh("HW_TREE_LEAVES", s, solid=False, anim="Foliage")
    kit.fit("HW_TREE", "HW_TREE_LEAVES")

    # Notice board, chest, training dummy and target, flower bed, cooking fire, standing stone.
    s = Shape()
    for x in (-3.6, 3.6):
        s.box((x, 3.8, 0), (0.9, 10, 0.9), OAK, top=0.85)
        s.hull([(x + a, 8.6, b) for a in (-0.4, 0.4) for b in (-0.4, 0.4)] + [(x * 1.35, 11, 0)], COPPER)
    s.box((0, 5.4, 0), (7, 5, 0.6), shade(WOOD, 0.9))
    for e in (-1, 1):
        s.hull([(e * 5, 8, 1.6), (e * 5, 8, -1.6), (0, 10, 1.6), (0, 10, -1.6), (e * 5, 8.5, 1.6), (e * 5, 8.5, -1.6), (0, 10.5, 1.6), (0, 10.5, -1.6)], shade(GREEN[1], 0.95))
    kit.mesh("HW_NOTICE", s)
    kit.mesh("HW_HOLD_PAPER", Shape().box((0, 0, 0), (1.5, 2, 0.1), 0xB3A88E).box((0, 0.9, 0.08), (0.25, 0.25, 0.12), IRON), solid=False)
    for k, (x, y) in enumerate(((-2.4, 6.4), (-0.6, 6.2), (1.4, 6.5), (-1.6, 4.1), (0.4, 3.9), (2.5, 4.3))):
        kit.show("HW_NOTICE", f"PAPER_{k + 1}", (x, y, 0.38), (1.6, 2.1, 0.2), "HW_HOLD_PAPER" if k != 4 else None, 0, "paper")
    s = Shape()
    s.box((0, 1.2, 0), (4.4, 2.4, 2.8), shade(WOOD, 0.85), top=1.04)
    for x in (-1.7, 1.7):
        s.box((x, 1.2, 0), (0.6, 2.6, 3.1), IRON, top=1.02)
    kit.mesh("HW_CHEST", s)
    s = Shape()  # lid, hinge at its back edge
    s.hull([(x, y, z) for x in (-2.3, 2.3) for y, z in ((0, 0), (0, 3), (0.9, 0.1), (1.4, 0.8), (1.4, 2.2), (0.9, 2.9))], shade(WOOD, 0.95))
    for x in (-1.7, 1.7):
        s.hull([(x + a, y, z) for a in (-0.32, 0.32) for y, z in ((0, -0.1), (0, 3.15), (1, 0), (1.55, 0.8), (1.55, 2.2), (1, 3.05))], IRON)
    s.box((0, 0.1, 3.1), (0.8, 1, 0.3), HOT)
    kit.mesh("HW_CHEST_LID", s)
    want(kit, "HW_CHEST_LID", (1, 0, 0), swing=-105)
    kit.fit("HW_CHEST", "HW_CHEST_LID", (0, 2.45, -1.5))
    s = Shape().box((0, 0, 0), (3, 1.6, 3), shade(DARK, 1.0), top=0.8).cylinder((0, 0.6, 0), 0.4, 1.8, IRON, 6)
    kit.mesh("HW_DUMMY", s)
    s = Shape()
    s.cylinder((0, 0, 0), 0.35, 1.6, OAK, 6).cylinder((0, 1.2, 0), 1.0, 3.2, 0x9C875A, 8, 1.35).cylinder((0, 4.9, 0), 0.8, 1.5, 0xA8925F, 8, 0.65)
    s.beam((-2.9, 3.6, 0), (2.9, 3.6, 0), 0.55, OAK).box((0, 2.7, 1.1), (1.8, 1.8, 0.4), HOT).box((0, 1.5, 0), (2.5, 0.35, 2.5), OAK)
    for e in (-1, 1):
        s.hull([(e * 0.5 + a, 6.2, b) for a in (-0.3, 0.3) for b in (-0.3, 0.3)] + [(e * 1.4, 7.6, 0)], IRON)
    kit.mesh("HW_DUMMY_BODY", s, anim="Sway")
    kit.fit("HW_DUMMY", "HW_DUMMY_BODY", (0, 2.2, 0))
    s = Shape()
    for x in (-1.7, 1.7):
        s.beam((x, -0.8, 0), (x * 0.5, 7.6, -0.4), 0.55, OAK)
    s.beam((0, -0.8, -3), (0, 6.6, -0.5), 0.5, OAK)
    kit.mesh("HW_TARGET", s)
    s = Shape()
    for r, z, c in ((2.4, 0, 0x9C875A), (2.0, 0.16, HOT), (1.25, 0.32, IRON), (0.55, 0.48, HOT)):
        s.cylinder((0, 0, z), r, 0.5, c, 12, pitch=90)
    kit.mesh("HW_TARGET_FACE", s)
    want(kit, "HW_TARGET_FACE", (0, 0, 1), 6)
    kit.fit("HW_TARGET", "HW_TARGET_FACE", (0, 5, 0.1), 0)
    s = Shape()  # raised bed; the crop apart
    for x in (-3.6, 3.6):
        s.box((x, 0.5, 0), (0.5, 2.2, 5), shade(WOOD, 0.85))
    for z in (-2.4, 2.4):
        s.box((0, 0.5, z), (7.6, 2.2, 0.5), shade(WOOD, 0.95))
    s.box((0, 0.7, 0), (7, 1.4, 4.6), 0x4A4238)
    kit.mesh("HW_BED", s)
    s = Shape()
    for k in range(8):
        tuft(s, (-2.6 + (k % 4) * 1.75, 0, -1.2 + 2.4 * (k // 4)), 1.5 + 0.3 * (k % 3), 1.2, 4, (0x6D8A4C, 0x7F9654, 0x5B7842), k + 40, 0.35, (0.4, 0.2))
    kit.mesh("HW_CROP", s, solid=False, anim="Foliage")
    kit.fit("HW_BED", "HW_CROP", (0, 1.4, 0))
    s = Shape()  # cooking fire: ring of stones, tripod, pot apart
    for k in range(7):
        t = 0.9 * k
        s.rock((math.sin(t) * 2.4, 0.2, math.cos(t) * 2.4), (1.5, 1.3, 1.3), shade(DARK, 0.9 + 0.08 * (k % 3)), k, 9)
    for k in range(3):
        t = 2.09 * k + 0.3
        s.beam((math.sin(t) * 3, -0.4, math.cos(t) * 3), (-math.sin(t) * 0.4, 7.4, -math.cos(t) * 0.4), 0.45, OAK)
    kit.mesh("HW_CAMPFIRE", s)
    kit.fit("HW_CAMPFIRE", "HW_FORGE_FIRE_GLOW", (0, 0, 0), 0, 0.75)
    s = Shape()
    s.beam((0, 0, 0), (0, -1.6, 0), 0.16, IRON)
    lathe(s, (0, -3.4, 0), [(0.6, 0), (1.3, 0.6), (1.2, 1.5), (1.4, 1.8), (1.1, 1.7)], IRON, 9)
    kit.mesh("HW_POT", s, solid=False, anim="Sway")
    kit.fit("HW_CAMPFIRE", "HW_POT", (0, 6.8, 0))
    s = Shape()  # statue plinth, its figure a slot
    s.box((0, 0, 0), (8, 3.4, 8), shade(DARK, 0.9), top=0.94).box((0, 3, 0), (6, 3, 6), shade(DARK, 1.08), top=0.86).box((0, 4.8, 0), (6.4, 0.9, 6.4), COPPER)
    for a in range(4):
        r = Shape().hull([(x, 1.7, z) for x in (-0.6, 0.6) for z in (3.4, 4.4)] + [(0, 5.4, 4.8)], IRON)
        s.add(r, yaw=45 + 90 * a, at=(0, 0, 0))
    kit.mesh("HW_STATUE_PLINTH", s)
    kit.mesh("HW_HOLD_STATUE", Shape().box((0, 3, 0), (3.4, 6, 2.4), 0x8A8F98, top=1.2).box((0, 7, 0), (2, 2.2, 2), 0xA49C8C, top=0.8))
    kit.show("HW_STATUE_PLINTH", "STATUE", (0, 5.25, 0), (6, 9, 6), "HW_HOLD_STATUE", 0, "statue")
    s, rng = Shape(), np.random.default_rng(4)  # struck stone: a leaning blade of rock, split and still lit
    s.hull([(x, y, z) for x, y, z in ((-2, -2, -1.2), (0.2, -2, -1.4), (0.2, -2, 1.2), (-2.2, -2, 1), (-1.6, 7, -0.6), (-0.2, 8.4, 0), (-0.3, 6, 0.8), (-2, 5, 0.6))], shade(DARK, 0.95))
    s.hull([(x, y, z) for x, y, z in ((0.7, -2, -1.4), (2.4, -2, -1), (2.2, -2, 1.2), (0.7, -2, 1.2), (0.6, 6.4, 0), (1.6, 10.4, -0.3), (2.2, 6, 0.5), (0.8, 5, 0.8))], shade(DARK, 1.12))
    kit.mesh("HW_STRUCK", s, seat="free")
    kit.mesh("HW_STRUCK_GLOW", Shape().hull([(x, y, z) for x, y in ((0.05, 0), (0.85, 0), (0.1, 3), (0.8, 3), (0.4, 5.8)) for z in (-0.5, 0.5)], SPARK[0]), solid=False, anim="Pulse", effect="Lightning", emit=(0.4, 4, 0))
    kit.fit("HW_STRUCK", "HW_STRUCK_GLOW")


# ---------------------------------------------------------------- what stands over the roofs, and the gates
def wind_tower():
    """Skyline: a leaning mill whose six bladed sails feed the rods. 84 studs."""
    s = House()
    cone_wall(s, 22, 9, 2, 40, 8, 0.7, 501)
    for y, r in ((20, 9.8), (39.6, 8.6)):
        lathe(s, (0, y, 0), [(r - 0.6, -0.8), (r + 0.7, 0), (r + 0.7, 0.9), (r - 0.6, 1.4)], shade(DARK, 1.1), 8)
    for a in range(4):  # raking struts carry the cap
        r = Shape().beam((0, 34, 7.4), (0, 43, 11), 1.4, OAK).beam((0, 0, 14), (0, 14, 9.4), 2.4, shade(DARK, 1.05))
        r.box((0, -0.4, 14), (4.4, 4, 4), shade(DARK, 0.9), top=0.8)
        s.add(r, yaw=45 + 90 * a)
    for a in (90, 180, 270):
        r = House()
        sash(r, 0, 28, 7.6, 2.2, 5)
        s.merge(r, yaw=a)
    s.box((0, 43.4, 0), (20, 1.4, 20), OAK)
    timber(s, 15, 15, 44, 54, 502, {1: [(0, 49, 2.6, 4)], 3: [(0, 49, 2.6, 4)]}, (0, 0), BOARDS[1])
    spire(s, 15, 15, 54.6, 22, 2.6, 4, RUST, 503, finial=11)
    s.cylinder((0, 50, 7), 2, 5, IRON, 8, 1.4, pitch=90)
    s.part("HW_SAILS", (0, 50, 13.4))
    for x in (-8, 8):
        for y in (45.8, 47.4):
            s.box((x * 1.15, y, 0), (0.5, 0.5, 19), OAK)
    doorway(s, 0, 2.2, 10.0, 1.0, "HW_DOOR_HOT")
    return s


def horn_tower():
    """Skyline: an open oak scaffold tower with the storm horn, a copper throat that curls out over the town. 78 studs."""
    s = House()
    stone(s, 19, 19, 2, 17, 0.88, 511, {0: [(0, 0, 6, 0)], 1: [(0, 10, 1.6, 5)], 2: [(0, 10, 1.6, 5)], 3: [(0, 10, 1.6, 5)]}, 6)
    s.box((0, 17.6, 0), (20, 1.4, 20), OAK)
    for y0, y1, a, b in ((18, 34, 7.6, 6.4), (34, 50, 6.4, 5.2)):
        for side in range(4):
            r = Shape()
            r.beam((a, y0, a), (b, y1, b), 1.6, OAK)
            r.beam((-a, y0 + 1, a), (b, y1 - 1, b), 0.8, shade(OAK, 1.2)).beam((a, y0 + 1, a), (-b, y1 - 1, b), 0.8, shade(OAK, 1.2))
            r.box((0, y1, b), (b * 2 + 3.6, 1.1, 1.3), OAK)
            for x in (-1, 1):
                r.hull([(x * (b + 1.6) + p, y1 + q, b + z) for p in (-0.4, 0.4) for q in (-0.4, 0.4) for z in (-0.4, 0.4)] + [(x * (b + 4), y1 + 1.8, b + 0.6)], COPPER)
            s.add(r, yaw=90 * side)
    for y, w in ((34.6, 14), (50.8, 16)):
        s.box((0, y, 0), (w, 0.8, w), shade(WOOD, 0.9))
    for k in range(14):  # ladder up the back
        s.box((0, 19 + k * 2.3, -7.6 + k * 0.17), (3, 0.5, 0.6), shade(WOOD, 1.1))
    for x in (-1.6, 1.6):
        s.beam((x, 17, -7.9), (x, 51, -5.4), 0.5, OAK)
    pts = [((0, 53, -7), 1.0), ((0, 54, -1), 1.5), ((0, 57, 4), 2.2), ((0, 62, 8), 3.2), ((0, 66, 13.4), 5), ((0, 67.6, 17.4), 7.4)]
    for k, ((p, r0), (q, r1)) in enumerate(zip(pts, pts[1:])):  # the horn
        axis = np.array(q, float) - p
        axis /= np.linalg.norm(axis)
        up = np.cross((1, 0, 0), axis)
        s.hull([np.array(c, float) + (np.array((1, 0, 0)) * math.sin(t) + up * math.cos(t)) * r for c, r in ((p, r0), (q, r1)) for t in np.arange(10) * math.pi / 5], shade(COPPER, (0.8, 0.9, 1.0, 1.08, 1.18)[k]))
        s.hull([np.array(q, float) + axis * o + (np.array((1, 0, 0)) * math.sin(t) + up * math.cos(t)) * (r1 + 0.35) for o in (-0.35, 0.35) for t in np.arange(10) * math.pi / 5], IRON)
    axis = np.array((0, 1.6, 4)) / math.hypot(1.6, 4)
    up = np.cross((1, 0, 0), axis)
    s.hull([np.array((0, 67.6, 17.4)) + axis * o + (np.array((1, 0, 0)) * math.sin(t) + up * math.cos(t)) * 6.4 for o in (0.3, 0.5) for t in np.arange(10) * math.pi / 5], SOOT)
    for x in (-1, 1):
        s.beam((x * 5, 51, 4), (x * 1.8, 60, 6.4), 1.2, OAK).beam((x * 5, 51, 5), (x * 4, 65, 12), 1.0, OAK)
    s.part("HW_PENNON", (-7, 56, -7), 0, 1.2)
    s.beam((-7, 50, -7), (-7, 59, -7), 0.6, OAK)
    for x in (-1, 1):
        s.part("HW_BANNER_LONG", (x * 6.4, 33.4, 7.6))
    doorway(s, 0, 2.2, 9.6, 0.95)
    return s


def kite_mast():
    """Skyline: a forked iron mast that flies a storm kite on a chain. 104 studs to the kite."""
    s = House()
    lathe(s, (0, 0, 0), [(10.4, -4), (9.6, 2.4), (7.4, 3), (6.6, 9), (5.2, 10)], lambda i, k: shade(DARK, 1.12 - 0.08 * ((i + k) % 2)), 8)
    for a in range(4):
        r = Shape()
        for (y0, z0), (y1, z1), t in (((0, 11.6), (14, 6.2), 2.2), ((14, 6.2), (40, 3.2), 1.6), ((40, 3.2), (70, 1.5), 1.2)):
            r.beam((0, y0, z0), (0, y1, z1), t, IRON)
        r.box((0, -0.6, 11.8), (3.6, 4, 3.6), shade(DARK, 0.95), top=0.8)
        for k in range(6):
            y = 14 + k * 9
            q = np.interp(y, (14, 40, 70), (6.2, 3.2, 1.5))
            p = np.interp(y + 9, (14, 40, 70), (6.2, 3.2, 1.5))
            r.beam((0, y, q), (p, y + 9, 0), 0.5, shade(COPPER, 0.9))
        s.add(r, yaw=90 * a)
    for y, r in ((14, 6.8), (40, 4), (58, 2.8)):
        lathe(s, (0, y, 0), [(r - 0.8, -0.6), (r, 0), (r - 0.8, 0.6)], COPPER, 8)
    for e in (-1, 1):
        for (a, b), (c, d), t in (((0, 68), (4, 72), 1.1), ((4, 72), (5, 78), 0.9), ((5, 78), (3, 84), 0.6)):
            s.beam((e * a, b, 0), (e * c, d, 0), t, shade(COPPER, 1.05))
    s.part("HW_MAST_SPARK_GLOW", (0, 78, 0), 0, 0.7)
    for k in range(9):  # chain out to the kite
        s.box((-3.2 - k * 1.6, 71 + k * 2.2, -1 - k * 1.1), (0.7, 2.3, 0.3), IRON, yaw=90 * (k % 2) + 30, roll=34)
    s.part("HW_KITE", (-18, 92, -11))
    return s


def gate_tower():
    """One of the pair beside a road: 52 studs, bladed buttresses, a spire like a spearhead."""
    s = House()
    hang = stone(s, 17, 17, -3, 28, 0.84, 521, {0: [(0, 17, 1.6, 6)], 1: [(0, 17, 1.6, 6)], 2: [(0, 17, 1.6, 6)], 3: [(0, 17, 1.6, 6)]}, 6)
    for a in range(4):
        r = Shape().hull([(x, y, z) for x in (-1.5, 1.5) for y, z in ((-3, 9), (-3, 15.4), (3, 14.4), (20, 9), (17, 7))], shade(DARK, 0.98))
        r.hull([(x, y, z) for x in (-0.5, 0.5) for y, z in ((3, 14.4), (19, 9.4), (9, 14.8))], IRON)
        s.add(r, yaw=45 + 90 * a)
    s.box((0, 28.8, 0), (19, 1.8, 19), shade(DARK, 1.1))
    for side in range(4):
        r = Shape()
        for x in (-7, 0, 7):
            r.box((x, 31.4, 8.4), (3.6, 4.2, 1.8), shade(STONE, 0.9), top=0.9)
            r.hull([(x + a, 33.2, 8.4 + b) for a in (-1.9, 1.9) for b in (-1.1, 1.1)] + [(x, 36, 8.9)], IRON)
        s.add(r, yaw=90 * side)
    s.box((0, 32, 0), (12, 6, 12), shade(OAK, 1.1))
    spire(s, 12, 12, 35, 19, 1.6, 3, GREEN, 522, finial=9, tip=True)
    s.part("HW_BANNER_LONG", (0, 27, 9.4))
    return s


def gate_span():
    """The fighting bridge between two gate towers, 60 studs, with teeth below and a lit bolt over the middle."""
    s = House()
    for k in range(10):
        x0, x1 = -30 + k * 6, -24 + k * 6
        a, b = (24 + 3.4 * (1 - (x / 30) ** 2) for x in (x0, x1))
        s.hull([(x, y + h, z) for x, y in ((x0 + 0.05, a), (x1 - 0.05, b)) for h in (-1, 0.4) for z in (-3.6, 3.6)], shade(WOOD, 0.9 + 0.08 * (k % 2)))
        for z in (-3.9, 3.9):
            s.beam((x0, a - 0.9, z), (x1, b - 0.9, z), 1.6, OAK)
            s.box((x0 + 3, (a + b) / 2 + 2.2, z), (0.8, 4.2, 0.6), OAK)
            s.beam((x0, a + 3.4, z), (x1, b + 3.4, z), 0.6, shade(OAK, 1.15))
        s.hull([(x0 + 3 + p, (a + b) / 2 - 1.4, q) for p in (-0.9, 0.9) for q in (-0.9, 0.9)] + [(x0 + 3, (a + b) / 2 - 5.4 - 1.4 * (k % 2), 0)], IRON)
    for e in (-1, 1):
        s.beam((e * 23, 17, 0), (e * 15, 25.6, 0), 1.8, OAK)
        for z in (-3.9, 3.9):  # horns over the middle
            s.beam((e * 5, 27, z), (e * 2.4, 36, z * 0.5), 1.1, OAK)
            s.hull([(e * 2.4 + a, 35.6, z * 0.5 + b) for a in (-0.6, 0.6) for b in (-0.6, 0.6)] + [(e * 5, 42, 0)], COPPER)
    flash = bolt(6, HOT, 1.4)
    s.add(flash, (0, 34, -0.7))
    s.box((0, 36, 0), (6, 1, 5), OAK)
    for x in (-12, 12):
        s.part("HW_LANTERN", (x, 25.2, 0), 0, 1.5)
        s.part("HW_BANNER_LONG", (x * 0.62, 26.4, 4.6), 0, 0.9)
    return s


def towers(kit):
    s = Shape()  # six sails like blades, turning about their own Z
    s.cylinder((0, 0, -1.6), 1.8, 3.4, IRON, 8, 1.2, pitch=90)
    for k in range(6):
        a = math.pi * k / 3
        u, v = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        s.beam(u * 1, u * 24, 0.8, OAK)
        for j in range(3):
            p, q, w0, w1 = 5 + j * 6.4, 11.2 + j * 6.4, 5.4 - j * 0.9, 4.7 - j * 0.9
            s.hull([u * r + v * m + (0, 0, z + t) for r, w in ((p, w0), (q, w1)) for m, z in ((0.2, 0), (w, 1.1)) for t in (-0.12, 0.12)], (HOT, shade(HOT, 0.88), TEAL)[j])
        s.hull([u * 24 + v * m for m in (-0.4, 0.4)] + [u * 23 + (0, 0, 0.4), u * 23 - (0, 0, 0.4), u * 28 + v * 1.4], COPPER)
    kit.mesh("HW_SAILS", s, solid=False, anim="Roll")
    want(kit, "HW_SAILS", (0, 0, 1), 14)
    s = cloth(4.2, 15, HOT, 0.7, 2.6, 4, 7, hem=IRON)  # long banner with a plain field
    s.verts = [(x - 2.1, y, z) for x, y, z in s.verts]
    s.beam((-2.6, 0.1, 0), (2.6, 0.1, 0), 0.4, OAK)
    kit.mesh("HW_BANNER_LONG", s, solid=False, anim="Sway")
    kit.show("HW_BANNER_LONG", "EMBLEM", (0, -6, 0.42), (3.4, 5, 0.4), "HW_EMBLEM", 0, "emblem")
    s = Shape()  # storm kite: bat-winged, ribbed, with a live tail
    for e in (-1, 1):
        for a, b, c in (((0, 0, 6), (0, 0, -5), (9, 1.6, -1)), ((9, 1.6, -1), (0, 0, -5), (6, 0.6, -6.4)), ((0, 0, 6), (9, 1.6, -1), (13, 3.4, 2.4))):
            s.hull([(e * p[0], p[1] + t, p[2]) for p in (a, b, c) for t in (-0.15, 0.15)], HOT if c[0] == 9 else shade(HOT, 0.85))
        s.beam((0, 0.3, 5.6), (e * 13.4, 3.6, 2.4), 0.5, OAK).beam((0, 0.3, -1), (e * 9, 1.8, -1), 0.4, OAK)
    s.beam((0, 0.2, 7), (0, 0.2, -6), 0.6, OAK)
    for k in range(5):
        s.hull([(x, -0.4 * k, -6.6 - k * 2.4 + z) for x, z in ((-1.1, 0.6), (1.1, 0.6), (-1.1, -0.6), (1.1, -0.6))] + [(0, -0.4 * k + 0.4, -6.6 - k * 2.4)], (COPPER, TEAL)[k % 2])
        s.beam((0, -0.4 * k, -6 - k * 2.4), (0, -0.4 * k - 0.4, -8.4 - k * 2.4), 0.16, IRON)
    kit.mesh("HW_KITE", s, solid=False, anim="Hover")
    want(kit, "HW_KITE", (0, 0, 1), 7, 14)
    for name, shape, w in (("WINDTOWER", wind_tower, 23), ("HORNTOWER", horn_tower, 21), ("KITEMAST", kite_mast, 21), ("GATETOWER", gate_tower, 0)):
        raise_(kit, f"HW_{name}_BODY" if w else "HW_GATETOWER", shape(), (0, 10, 16))
        if w:
            kit.mesh(f"HW_{name}", plinth(w, w, 530 + w, 2.0, 0, 9 if name != "KITEMAST" else 0, name != "KITEMAST"), seat="plot")
            kit.plinth_at[f"HW_{name}"] = 0
            kit.fit(f"HW_{name}", f"HW_{name}_BODY")
    kit.meshes["HW_GATETOWER"]["seat"] = "plot"
    raise_(kit, "HW_GATESPAN", gate_span())
    kit.meshes["HW_GATESPAN"]["seat"] = "free"


# ---------------------------------------------------------------- where everything stands
# Lots by number, nearest the middle first (prop_tools.lots). Quarters: the garrison in the north, the rich row north-east, kite
# makers and weavers west, smiths south-west, shops east, coopers and the poor edge south and far east.
PLAN = {
    "HW_SHOP_BLADES": (1,), "HW_SHOP_ARMOUR": (2,), "HW_SHOP_SPARKS": (13,), "HW_SHOP_CLOTH": (14,), "HW_SHOP_RINGS": (25,),
    "HW_MANOR_A": (5, 28, 11), "HW_MANOR_B": (10, 20), "HW_BUNK_A": (8, 27, 7), "HW_BUNK_B": (9, 18),
    "HW_FORGE_A": (33,), "HW_FORGE_B": (29,), "HW_WORKS_A": (15, 37), "HW_WORKS_B": (4, 17), "HW_GUARD_A": (0, 41, 35),
    "HW_KEEP_A": (16, 32, 47), "HW_KEEP_B": (21, 50), "HW_KEEP_C": (19, 12),
    "HW_PROW_A": (22, 23, 36, 46), "HW_PROW_B": (39, 24, 31, 42), "HW_PROW_C": (30, 38, 44, 51),
    "HW_VAULT_A": (49, 54, 57), "HW_VAULT_B": (52, 53), "HW_VAULT_C": (26, 55),
    "HW_HORNTOWER": (6,), "HW_WINDTOWER": (43,), "HW_KITEMAST": (45,),
}


def lot_frame(kit, lot, x, z):
    p = turn((x, 0, z), lot["yaw"])
    return lot["x"] - kit.x + p[0], lot["z"] - kit.z + p[2]


def quarters(kit):
    import json
    from build_land import straighten
    ground_lots = lots("highwatch")
    for k, t in enumerate(next(t for t in json.loads((ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8")) if t["name"] == "Highwatch")["streets"]):
        pts = straighten(np.array(t["points"], float).reshape(-1, 2)) - (kit.x, kit.z)
        kit.streets[k] = (np.column_stack([pts, np.zeros(len(pts))]), t["half"])
    for mesh, numbers in PLAN.items():
        for n in numbers:
            lot = ground_lots[n]
            kit.foot(mesh, 0, 0, 0)
            x0, z0, x1, z1 = kit.feet[mesh]
            if x1 - x0 > lot["wide"] + 1 or z1 - z0 > lot["deep"] + 1:
                print("BLOCK too big", mesh, "on lot", n, round(x1 - x0), round(z1 - z0), "of", lot["wide"], lot["deep"])
            front = (lot["deep"] / 2 - z1) - max(0, (lot["deep"] - z1 + z0) * 0.35)
            x, z = lot_frame(kit, lot, -(x0 + x1) / 2, front)
            kit.build(mesh, x, z, lot["yaw"], z1)
            kit.lot_of[len(kit.homes) - 1] = lot
    yards(kit, ground_lots)
    gates(kit)


def yards(kit, ground_lots):
    """The lots that are not houses."""
    def lay(n, items):
        for mesh, x, z, yaw in items:
            if not kit.put(mesh, *lot_frame(kit, ground_lots[n], x, z), ground_lots[n]["yaw"] + yaw, steep=2.2):
                print("BLOCK yard", n, mesh, x, z)
    lay(34, [("HW_DUMMY", -12, -6, 0), ("HW_DUMMY", -5, -8, 20), ("HW_DUMMY", 2, -6, -15), ("HW_TARGET", 14, -14, -20), ("HW_TARGET", 8, -15, -5), ("HW_SCAFFOLD", 11, 1, 90),
             ("HW_ARMS", -14.6, 3, 90), ("HW_ARMS", -14.6, 9, 90), ("HW_BRAZIER", 2, 6, 0), ("HW_CRATES", -10, 13, 10)])  # training yard
    lay(3, [("HW_STALL_BREAD", -12, -8, 20), ("HW_STALL_CLOTH", 11, -9, -20), ("HW_STALL_RINGS", 13, 11, -70), ("HW_CART", -15, 10, 30), ("HW_BARRELS", 0, -14, 0), ("HW_NOTICE", -3, 15, 0)])  # market corner
    lay(40, [("HW_BED", x, z, 0) for x in (-10, 0, 10) for z in (-10, -2, 6)] + [("HW_TREE", 13.4, 12.4, 0), ("HW_BENCH", -8, 12.6, 0), ("HW_BARRELS", 4, 12, 0)])  # kitchen garden
    lay(56, [("HW_STATUE_PLINTH", 0, -6, 0), ("HW_STRUCK", -12, -10, 20), ("HW_STRUCK", 12, -11, -30), ("HW_STRUCK", -14, 2, 60), ("HW_STRUCK", 14, 2, 100), ("HW_BRAZIER", -6, 4, 0), ("HW_BRAZIER", 6, 4, 0),
             ("HW_BENCH", -9, 13, 180), ("HW_BENCH", 9, 13, 180)])  # memorial to those the storm took
    lay(48, [("HW_WOODPILE", -14, -13, 0), ("HW_WOODPILE", -3, -14, 0), ("HW_WOODPILE", 8, -13, 0), ("HW_BARRELS", -15, -2, 0), ("HW_BARRELS", -9, 1, 60), ("HW_BARRELS", -15, 6, 120), ("HW_CART", 13, 4, 160),
             ("HW_SCAFFOLD", 1, 0, 0), ("HW_CAMPFIRE", -4, 12, 0), ("HW_CRATES", 15, -6, 0)])  # coopers' yard


def gates(kit):
    for road, run in (("NT", 348), ("TA", 352), ("TS", 366)):
        half = kit.roads[road][1]
        ends = [kit.spot(road, run, side, 34 - half) for side in (1, -1)]
        for x, z, yaw in ends:
            kit.build("HW_GATETOWER", x, z, yaw + 90, 12)
        x, z = (sum(e[k] for e in ends) / 2 for k in (0, 1))
        y = sum(kit.height(*e[:2]) for e in ends) / 2
        kit.place("HW_GATESPAN", kit.x + x, kit.z + z, ends[0][2] + 90, y=y, scale=1.1)
        for side in (1, -1):
            for more in (24, 38):
                kit.put("HW_STAKES", *kit.spot(road, run + more, side, 9), grow=0, steep=2.5)
            kit.put("HW_SIGNPOST" if side > 0 else "HW_BRAZIER", *kit.spot(road, run - 22, side, 4), grow=0)


def fill(kit):
    """Dress every lot, then every street: nothing in a road, nothing before a door."""
    ground_lots, count = lots("highwatch"), 0
    side_things = ("HW_WOODPILE", "HW_BARRELS", "HW_CRATES", "HW_WASHING", "HW_TROUGH", "HW_BENCH", "HW_BARRELS", "HW_BED")
    for n, lot in enumerate(ground_lots):
        rng = np.random.default_rng([77, n])
        w, d = lot["wide"] / 2, lot["deep"] / 2
        edge = "HW_WALL" if (lot["from_middle"] < 215 or n % 3 == 0) else "HW_FENCE"
        rows = [(x, -d + 0.4, 0) for x in np.arange(-w + 5.6, w - 5, 11.1)] + [(e * (w - 0.3), z, 90) for e in (-1, 1) for z in np.arange(-d + 6.4, d - 9, 11.1)]
        for x, z, yaw in rows:
            if rng.uniform() < 0.86:
                count += kit.put(edge, *lot_frame(kit, lot, x, z), lot["yaw"] + yaw, sink=0.3, grow=-0.8, steep=2.4)
        many = 0
        for x, z, yaw in ((w - 4, d - 6, 0), (-w + 4, d - 6, 0), (w - 4, -2, 90), (-w + 4, -2, -90), (w - 5, -d + 5, 0), (-w + 5, -d + 5, 0), (0, -d + 4, 0)):
            if many >= 2 + (n % 3 > 0):
                break
            thing = side_things[(n * 3 + many * 5 + int(rng.integers(3))) % len(side_things)]
            many += kit.put(thing, *lot_frame(kit, lot, x, z), lot["yaw"] + yaw, grow=0, steep=1.8)
        for e in (1, -1):
            if n % 3 == 1 and kit.put("HW_TREE", *lot_frame(kit, lot, e * (w - 2.5), d - 1), 90 + rng.uniform(-25, 25), grow=0.5, steep=2):
                break
    for k, (pts, half) in kit.streets.items():
        kit.roads[f"S{k}"] = (pts, half)
        long = float(np.hypot(*np.diff(pts[:, :2], axis=0).T).sum())
        for j, run in enumerate(np.arange(20, long - 8, 27)):
            thing = ("HW_STREETLAMP", ("HW_TREE", "HW_TROUGH", "HW_BENCH", "HW_BARRELS")[(j // 2 + k) % 4])[j % 2]
            for side in ((1, -1) if (j // 2) % 2 else (-1, 1)):
                x, z, yaw = kit.spot(f"S{k}", run, side, 2.2 if thing != "HW_TREE" else 3.6)
                if kit.put(thing, x, z, yaw - 90 if thing == "HW_STREETLAMP" else 90 if thing == "HW_TREE" else yaw, grow=0.2, steep=2):
                    break
        if half > 9:
            for run, thing in ((9, "HW_SIGNPOST"), (long * 0.55, "HW_NOTICE")):
                kit.put(thing, *kit.spot(f"S{k}", run, 1 if k % 2 else -1, 3), grow=0, steep=2)
    for road in ("NT", "TA", "TS"):
        for j, run in enumerate(range(90, 340, 25)):
            thing = ("HW_STREETLAMP", ("HW_TREE", "HW_TROUGH", "HW_CRATES", "HW_FLAGPOLE")[j // 2 % 4])[j % 2]
            for side in ((1, -1) if (j // 2) % 2 else (-1, 1)):
                x, z, yaw = kit.spot(road, run, side, 3 if thing != "HW_TREE" else 4)
                if kit.put(thing, x, z, yaw - 90 if thing == "HW_STREETLAMP" else 90 if thing == "HW_TREE" else yaw, grow=0.2, steep=2):
                    break
    print("FILL walls and fences", count, flush=True)


def main():
    kit = Garrison("town_highwatch", "Highwatch")
    parts(kit)
    ground_pieces(kit)
    for name, shape, light in (("HW_BLOCKHOUSE", blockhouse, (5, 6, 17)), ("HW_ROUNDHOUSE", roundhouse, (0, 14, 17)), ("HW_BARRACKS_ROOF", barracks_roof, (0, 28, 16)), ("HW_BARRACKS", barracks, (0, 9, 18)),
                               ("HW_BUNKER", bunker, (0, 7, 21)), ("HW_STORMWRIGHT_COIL", stormwright_coil, None), ("HW_STORMWRIGHT", stormwright, (0, 8, 22)), ("HW_STORMWATCH_HEAD", stormwatch_head, None), ("HW_STORMWATCH", stormwatch, (0, 30, 20))):
        raise_(kit, name, shape(), light)
    held_pieces(kit)
    furniture(kit)
    extras(kit)
    shop_pieces(kit)
    for x in (-12.6, 12.6):  # the Stormwright trades at two open counters
        fixture(kit, "HW_STORMWRIGHT", "HW_COUNTER", (x, 0, 18.4), 0, {"SMALL": "BOX"})
        fixture(kit, "HW_STORMWRIGHT", "HW_PEDESTAL", (x * 1.62, 0, 19.4))
    kit.fit("HW_STORMWRIGHT", "HW_TILL", (12.6, 4.2, 18.2))
    kit.fit("HW_STORMWRIGHT", "HW_SCALES", (-12.6, 4.2, 18.2))
    stand(kit, "HW_STORMWRIGHT", (12.6, 0, 15.6), ((-15, 0, 24), (-10, 0, 24.6), (10, 0, 24), (15, 0, 24.6)))
    kit.mesh("HW_ARMS", Shape().box((0, 0, 0), (5, 0.8, 3), shade(DARK, 1.0), top=0.9))
    fixture(kit, "HW_ARMS", "HW_RACK", (0, 0.4, 0))
    towers(kit)
    houses(kit)
    shops(kit)
    yard_pieces(kit)
    print("EACH", {k: m["triangles"] for k, m in kit.meshes.items()}, flush=True)
    kit.place("HW_SQUARE", kit.x, kit.z)
    kit.build("HW_STORMWATCH", 74, -40, -62, 26)
    kit.build("HW_STORMWRIGHT", -78, 18, 77, 20)
    kit.build("HW_BARRACKS", 82, 38, -115, 14)
    kit.build("HW_BLOCKHOUSE", 20, -82, 14, 12)
    for mesh, road, run, side, front in (
            ("HW_ROUNDHOUSE", "NT", 96, 1, 13), ("HW_BLOCKHOUSE", "NT", 140, 1, 12), ("HW_BUNKER", "NT", 140, -1, 17), ("HW_BARRACKS", "NT", 186, -1, 14),
            ("HW_BLOCKHOUSE", "TA", 100, 1, 12), ("HW_ROUNDHOUSE", "TA", 142, 1, 13), ("HW_BUNKER", "TA", 182, 1, 17), ("HW_BLOCKHOUSE", "TA", 196, -1, 12),
            ("HW_ROUNDHOUSE", "TS", 142, -1, 13), ("HW_BUNKER", "TS", 188, -1, 17)):
        kit.along(mesh, road, run, side, front, 7)
    quarters(kit)
    kit.put("HW_WELL", -20, 62, 0)
    stalls = ["HW_STALL_BLADES", "HW_STALL_SPARKS", "HW_STALL_BREAD"]
    for x, z, yaw in ((52, 60, 210), (-44, -40, 40), (-50, 60, 140)):
        kit.put(stalls.pop(), x, z, yaw)
    kit.ring(("HW_ROD", "HW_BENCH", "HW_FLAGPOLE", "HW_BENCH", "HW_LAMP"), 55, 9, 30)
    for road in kit.roads:
        kit.lamps("HW_LAMP", road, (66, 118, 168, 214, 250))
    for x, z, yaw in ((-46, -8, 77), (-62, 50, 20), (56, 14, 0), (40, -76, 80), (-60, -40, 0)):
        kit.put("HW_CRATES", x, z, yaw)
    for x, z, yaw in ((-48, 44, 60), (112, 14, 20)):
        kit.put("HW_CART", x, z, yaw)
    for k in range(9):  # watch wall over the western drop
        kit.put("HW_PARAPET", -112, -50 + k * 14.4, 90, grow=-1.2)
    kit.put("HW_SPYGLASS", -106, 70, -90)
    kit.put("HW_SPYGLASS", -106, -36, -110)
    kit.put("HW_STATION", -104, 58, 20)
    kit.put("HW_STATION", 48, -58, 0)
    fill(kit)
    kit.hold()
    kit.dress()
    print("PUT", {m: sum(p["mesh"] == m for p in kit.placements) for m in ("HW_WELL", "HW_STALL", "HW_GOODS", "HW_CART", "HW_PARAPET", "HW_SPYGLASS", "HW_STATION", "HW_LAMP", "HW_ROD", "HW_FLAGPOLE", "HW_BENCH")}, flush=True)
    kit.look("approach_north", (-262, -347, 6), (20, 0, 50))
    kit.look("approach_south", (52, 300, 6), (20, 0, 50))
    kit.look("square_east", (-34, 14, 6), (74, -34, 46))
    kit.look("square_west", (34, -6, 6), (-78, 18, 24))
    kit.look("square_south", (-10, -40, 6), (30, 110, 14))
    kit.look("above", (-200, 190, 190), (0, 0, 0))
    kit.look("far", (-560, -640, 60), (0, 0, 40))
    kit.look("barracks", (52, 22, 6), (82, 38, 14))
    kit.look("tower", (30, -14, 6), (74, -40, 40))
    kit.look("street", (-116, -166, 6), (0, 0, 20))
    kit.finish()


if __name__ == "__main__":
    main()
