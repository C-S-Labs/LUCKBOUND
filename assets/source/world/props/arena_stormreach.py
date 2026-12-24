"""Stormreach's three action spots (arenas.json), built from Highwatch's dark slate, copper, verdigris and captive lightning.

ring   The Storm's Grip: an armoured hand as tall as a tower, clenched round a live bolt over a floor swept by a turning arm.
climb  The Stroke: a slate tower built as a lightning flash. Up each slanting back, across the front, onto the next limb.
run    The Gale Run: coil launch, side winds from two great fans, turning wheels, a hammer, and a leap through the storm ring.

One host piece per spot carries everything on level ground. Slots, kinds and want() are as in arena_frostveil.py.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import town_highwatch as hw
from arena_frostveil import Piece, chain, hewn, lathe_ring, lay, make, want, wedge
from cover_tools import boulder
from prop_tools import Set, Shape, arenas, turn
from town_highwatch import COPPER, DARK, FLAG, GREEN, IRON, SPARK, TEAL, bolt, cloth, spark
from town_rimeford import pipe
from town_wayhaven import lathe, shade

NIGHT, EDGE = 0x515764, 0x92959A  # wet slate, a honed edge
ROCK = (0x565B66, 0x6E747C, 0x3A3F4A)
SWIRL = 66.3, 142.1, 217.9, 293.7  # ways in, as in Frostveil: the great hand stands in the wide space between the last and the first
SPAN = 56.8


def borrow(s, fn, *args, **kw):
    """One of Highwatch's own fittings, its moving parts under this set's names."""
    r = hw.House()
    fn(r, *args, **kw)
    s.add(r)
    for mesh, at, yaw, scale in r.parts:
        s.part(mesh.replace("HW_", "AS_"), at, yaw, scale)
    return s


def arc(s, a, b, r=0.35, seed=0, wild=0.13, forks=2, n=7):
    """A live arc from a to b, with short forks."""
    rng, a, b = np.random.default_rng(seed), np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    pts = [a] + [a + (b - a) * (k + rng.uniform(-0.2, 0.2)) / n + rng.normal(size=3) * long * wild * 0.5 for k in range(1, n)] + [b]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        s.beam(p, q, r * 2 * (1.15 - 0.5 * abs(k / (n - 1) - 0.5)), SPARK[k % 3], 4)
    for k in rng.choice(np.arange(1, n), forks, replace=False):
        p, m = pts[k], pts[k] + rng.normal(size=3) * long * 0.09
        pipe(s, [p, m, m + (m - p) * 0.7 + rng.normal(size=3) * long * 0.04], [r * 0.7, r * 0.5, 0], SPARK[1], 4)
    return s


def blade(s, at, size, yaw=0, lean=0, seed=0, tone=NIGHT):
    """Standing slate split to a slant edge: size is (wide, high, thick); lean tips it sideways along its width."""
    w, h, t = size
    rng, r = np.random.default_rng(seed), Shape()
    c = rng.uniform(0.62, 0.86)
    front = [(-w / 2, -3), (w / 2, -3), (w * 0.47, h * c), (w * 0.12, h), (-w * 0.5, h * c * 0.78)]
    r.hull([(x * k, y, z) for z, k in ((-t / 2, 0.9), (0, 1), (t / 2, 0.9)) for x, y in front], tone)
    for k, f in enumerate(r.faces):
        p = np.array([r.verts[i] for i in f[:3]])
        v = np.cross(p[1] - p[0], p[2] - p[0])
        up = v[1] / np.linalg.norm(v)
        r.colors[k] = shade(tone, 1.3 if up > 0.3 else (0.9, 1.0, 1.1)[k % 3])
    return lay(s, r, at, yaw, 0, -lean)


def cuff(s, p, q, r, tone=COPPER, sides=10):
    pipe(s, [p, np.array(p) + (np.array(q) - p) * 0.25, np.array(p) + (np.array(q) - p) * 0.75, q], [r, r * 1.12, r * 1.12, r], tone, sides)


# ---------------------------------------------------------------- shared parts
def shared(kit):
    kit.mesh("AS_ROD_TIP_GLOW", spark(0.55, 1.9, SPARK[1], 3, 7), solid=False, anim="Flicker", effect="Lightning")
    kit.mesh("AS_COIL_SPARK_GLOW", spark(2.3, 4.6, SPARK[0], 5), solid=False, anim="Pulse", effect="Lightning")
    kit.mesh("AS_BANNER", cloth(6.4, 13, FLAG, 0.9, 3.2, 6, 8, 0.22, IRON), solid=False, anim="Sway", pivot=(3.2, 0, 0))
    want(kit, "AS_BANNER", axis=[1, 0, 0], seconds=3, swing=14)
    s = Piece()  # standard: iron pole raked into the wind, a plain field for an emblem
    pipe(s, [(0, -3, 0), (0, 11, 0.8), (0, 22, 3)], [0.8, 0.65, 0.5], IRON, 7)
    for e in (-1, 1):
        pipe(s, [(0, 18.8, 2.4), (e * 3.6, 19, 2.4), (e * 5.4, 20.6, 2.4), (e * 5.2, 23.4, 2.4)], [0.5, 0.42, 0.34, 0], COPPER, 5)
    lathe(s, (0, 21, 2.8), [(0.5, -1), (1.3, 0), (0.5, 1)], COPPER, 8)
    pipe(s, [(0, 21.6, 2.9), (0, 27, 4.4)], [0.7, 0], EDGE, 4)
    for k in range(3):
        blade(s, tuple(turn((0, 0, 1.6), 120 * k)), (3, 4.4 - 0.7 * k, 1.5), 120 * k, 8, k)
    s.part("AS_BANNER", (-3.2, 18.4, 3.1)).slot("EMBLEM", "emblem", (0, 10.8, 3.9), (4, 4, 0.4))
    make(kit, "AS_BANNER_POLE", s)
    s = Piece()  # storm lamp: a forked rod on a slate foot
    hewn(s, (0, -0.4, 0), (4.4, 3.4, 4.4), NIGHT, 20, 0.6)
    borrow(s, hw.rod, 0, 1.6, 0, 14, 2, 1.25)
    make(kit, "AS_ROD", s)
    s = Shape()
    lathe(s, (0, 0, 0), [(1.0, 0), (1.0, 0.3), (0.35, 0.8), (0.35, 1.5), (1.2, 2.3), (1.4, 3.6), (1.1, 3.6), (0.6, 2.6)], lambda i, k: 0x9C8A58 if i % 2 else 0x86754C, 8)
    kit.mesh("AS_STAND_IN_HERO", s)
    s = Piece()
    for r, y0, y1, k in ((4.2, -1.4, 1.0, 0.95), (3.3, 1.0, 1.9, 1.15)):
        lathe(s, (0, 0, 0), [(r, y0), (r, y1 - 0.3), (r - 0.3, y1)], lambda i, j, k=k: shade(NIGHT, k * (1.18 if i else 0.95 + 0.07 * (j % 2))), 8)
    lathe(s, (0, 1.9, 0), [(2.3, 0), (1.7, 0.6), (1.7, 1.9), (2.5, 2.5), (2.6, 2.9), (2.3, 3.1)], lambda i, k: COPPER if i in (0, 3) else shade(NIGHT, 1.1 + 0.08 * (k % 2)), 8)
    s.slot("PRIZE", "prize", (0, 5, 0), (3, 4, 3), 0, "AS_STAND_IN_HERO")
    make(kit, "AS_PEDESTAL", s)
    s = Shape()  # launch coil: its cap jumps
    lathe(s, (0, 0, 0), [(4.0, -0.3), (4.5, 0.1), (4.5, 0.9), (3.9, 1.2), (3.2, 1.0)], lambda i, k: (IRON, FLAG if k % 2 else IRON, COPPER, COPPER)[i], 16)
    kit.mesh("AS_LAUNCH_CAP", s)
    want(kit, "AS_LAUNCH_CAP", axis=[0, 1, 0], seconds=0.4, slide=3)
    kit.mesh("AS_LAUNCH_GLOW", lathe(Shape(), (0, 0, 0), [(3.2, 0.5), (3.1, 1.06), (0.3, 1.2)], lambda i, k: SPARK[k % 3], 16), solid=False, anim="Pulse", effect="Glow")
    kit.fit("AS_LAUNCH_CAP", "AS_LAUNCH_GLOW")
    s = Piece()
    for k in range(3):
        lathe(s, (0, 0.9 * k - 1.2, 0), [(4.2, 0), (4.8 - 0.2 * k, 0.45), (4.2, 0.9)], shade(COPPER, 0.82 + 0.1 * k), 16)
    s.slot("LAUNCH", "launch", (0, 1.6, 0), (9, 2, 9), 0, None, "AS_LAUNCH_CAP")
    make(kit, "AS_LAUNCH_COIL", s)
    s = Shape()
    for k in range(5):
        a = 72 * k
        arc(s, turn((0, 0.2, 0.4), a), turn((0.8, 5.4 - 0.7 * (k % 3), 2.8), a), 0.2, 20 + k, 0.2, 1, 5)
    kit.mesh("AS_SHOCK_GLOW", s, solid=False, anim="Strobe", effect="Lightning")
    s = Piece()  # shock plate, level with the floor
    lathe(s, (0, 0, 0), [(4.4, -0.8), (4.4, 0.35), (4.1, 0.55), (3.2, 0.55), (3.1, 0.38), (0.3, 0.38)], lambda i, k: (IRON, IRON, COPPER, IRON, shade(IRON, 0.8 + 0.25 * (k % 2)))[i], 12)
    for k in range(6):
        u = turn((0, 0, 1), 60 * k)
        s.hull([u * r + turn((w, 0, 0), 60 * k) + (0, y, 0) for r, w, y in ((0.4, 0.2, 0.3), (0.4, -0.2, 0.3), (2.9, 0.55, 0.3), (2.9, -0.55, 0.3), (0.4, 0, 0.75), (2.7, 0, 0.6))], COPPER)
    s.slot("SHOCK", "hazard", (0, 0.5, 0), (8, 6, 8), 0, None, "AS_SHOCK_GLOW")
    make(kit, "AS_SHOCK_PLATE", s)
    for k, sizes in enumerate((((0, 0, 8, 13, 3), (5, 2, 5, 8, 2.4), (-4.4, 3, 5, 6, 2.2)), ((0, 0, 11, 8, 3.4), (-6, 2, 6, 11, 2.4)))):  # slate standing down the wind
        s = Shape()
        for j, (x, z, w, h, t) in enumerate(sizes):
            blade(s, (x, 0, z), (w, h, t), -8 + 9 * j, 20 + 5 * j, 10 * k + j, shade(NIGHT, 1.1 - 0.08 * j))
        boulder(s, (2, 0.2, 4), (6, 4, 5), *ROCK, 18, 50 + k, 3)
        kit.mesh(f"AS_SLATE_{k + 1}", s, seat="free")
    s = Shape()
    for k, (x, z, w) in enumerate(((0, 0, 7), (5, 2, 4.4), (-3.6, 3, 3.6))):
        boulder(s, (x, w * 0.15, z), (w * 1.3, w, w), *ROCK, 20, 70 + k, 3.2, 25 * k)
    kit.mesh("AS_ROCKS", s, seat="free")
    covers(kit)
    machines(kit)


# ---------------------------------------------------------------- the ring
def ring_floor():
    s, rng = Piece(), np.random.default_rng(21)
    lathe(s, (0, 0, 0), [(39.6, -5), (39.6, 0.2), (35, 0.45), (1, 0.45)], shade(NIGHT, 0.7), 40)
    for r0, r1, n, y, tone in ((26.4, 34.6, 24, 1.0, NIGHT), (12.2, 24.4, 16, 1.0, shade(NIGHT, 1.18)), (5.4, 11.8, 8, 1.0, NIGHT)):
        for k in range(n):
            wedge(s, 360 * (k + 0.5) / n, 360 * (k + 1.5) / n, r0, r1, 0.2, y + rng.uniform(-0.07, 0.09), shade(tone, rng.choice([0.92, 1.0, 1.08, 1.18])), 0.35)
    for k in range(32):
        wedge(s, k * 11.25, k * 11.25 + 11.25, 24.5, 26.3, 0.2, 1.05, shade(COPPER, 0.86 + 0.14 * (k % 2)), 0.12)
    for k in range(4):  # four flashes run out from the middle
        a = 45 + 90 * k
        for pts in (((1.6, 6), (3.6, 6), (0.7, 14.2), (-1.4, 13)), ((-2.6, 12.8), (2.2, 14.4), (1.6, 12.6), (-0.8, 12)), ((0.6, 13.8), (2.2, 14.4), (-1.0, 23.8))):
            s.hull([turn((x, y, z), a) for x, z in pts for y in (0.8, 1.2)], FLAG)
    for k, a in enumerate(SWIRL):
        s.slot(f"SPAWN_{k + 1}", "spawn", tuple(turn((0, 1, 31), a)), (4, 6, 4), a + 180)
    return s.slot("BOSS", "spawn", (0, 1.2, 14), (12, 14, 12), 180)


def rim():
    """A fifth of the lip: a copper-bound kerb, and slates behind it that all lean one way, like a storm turning."""
    s, rng, n = Shape(), np.random.default_rng(8), 6
    for k in range(n):
        a0, a1 = -SPAN / 2 + SPAN * k / n, -SPAN / 2 + SPAN * (k + 1) / n
        wedge(s, a0, a1, 34.8, 39.6, -1, 3.8 + rng.uniform(-0.3, 0.3), shade(NIGHT, rng.uniform(1.1, 1.35)), 0.6)
        wedge(s, a0, a1, 34.4, 35.6, 0.4, 1.5, shade(COPPER, 0.85 + 0.12 * (k % 2)), 0.2)
        a = math.radians(a1)
        if k < n - 1:
            s.box((math.sin(a) * 37.1, 2.2, math.cos(a) * 37.1), (1.0, 4.4, 5.6), IRON, yaw=a1)
    m = 8
    for k in range(m):
        a = -SPAN / 2 + 4 + (SPAN - 9) * k / (m - 1)
        h = (10, 14, 8.6, 12)[k % 4]
        blade(s, tuple(turn((0, 0, 41 + 0.7 * (k % 2)), a)), (5.6, h, 1.8), a, 27, 30 + k, shade(NIGHT, rng.uniform(0.9, 1.2)))
    return s


def pylon(s, x, k=1.0):
    """Gate pylon at x: slate foot, copper coil, an iron horn bent in over the way."""
    e = math.copysign(1, x)
    hewn(s, (x, 0.8, 0), (6.6, 5.4, 6.6), shade(NIGHT, 1.05), 0, 0.8)
    hewn(s, (x, 4.6, 0), (5.2, 2.4, 5.2), shade(NIGHT, 1.3), 0, 0.5)
    s.cylinder((x, 5.6, 0), 1.5, 11, IRON, 10, 1.2)
    for j in range(6):
        r, y = 2.7 - 0.17 * j, 6.6 + 1.6 * j
        lathe(s, (x, y, 0), [(r * 0.7, -0.62), (r, -0.3), (r, 0.3), (r * 0.7, 0.62)], lambda i, q, j=j: shade(COPPER, (0.78, 1.0, 1.15)[i] * (0.94 + 0.03 * j)), 12)
    lathe(s, (x, 16.2, 0), [(1.2, 0), (2.7, 0.6), (2.9, 1.2), (2.2, 1.9), (1.0, 2.6)], lambda i, q: GREEN[(i + q) % 3], 12)
    pipe(s, [(x, 17.6, 0), (x + e * 2.6, 20.6, 0), (x + e * 2.8, 25, 0), (x - e * 0.4, 29.4, 0), (x - e * 4.4, 30.8, 0)], [1.3, 1.25, 1.05, 0.8, 0], IRON, 6)
    pipe(s, [(x + e * 2.6, 21.6, 0), (x + e * 5.4, 24.4, 0), (x + e * 6.2, 28.6, 0)], [0.9, 0.7, 0], IRON, 5)
    for a, b, r in (((x + e * 2.66, 21.4, 0), (x + e * 2.74, 23.2, 0), 1.35),):
        cuff(s, np.array(a), np.array(b), r)


def gate():
    s = Piece()
    for x in (-8.4, 8.4):
        pylon(s, x)
    s.part("AS_HIGH_ARC_GLOW", (0, 0, 0)).slot("CURTAIN", "gate", (0, 0.8, 0), (12, 14, 2), 0, None, "AS_GATE_ARC_GLOW").slot("WAY_IN", "trigger", (0, 1, 0), (10, 10, 6))
    return s


def ring_parts(kit):
    kit.mesh("AS_HIGH_ARC_GLOW", arc(Shape(), (-4.2, 30.6, 0), (4.2, 30.6, 0), 0.3, 3, 0.2, 2, 6), solid=False, anim="Strobe", effect="Lightning")
    s = Shape()
    for k, y in enumerate((3.6, 7.4, 11.4)):
        arc(s, (-6.2, y, 0), (6.2, y + 0.8, 0), 0.32, 40 + k, 0.12, 2, 7)
    kit.mesh("AS_GATE_ARC_GLOW", s, solid=False, anim="Strobe", effect="Lightning")
    s = Piece()  # the sweeping arm: a hub and two low booms to jump over
    lathe(s, (0, 0, 0), [(4.6, 0), (4.8, 0.6), (4.2, 2.0), (3, 3.2), (3, 4.4), (3.6, 5), (3.4, 6), (1.2, 7.6), (0.3, 10.5)], lambda i, k: (IRON, COPPER, shade(IRON, 1.2), IRON, GREEN[k % 3], GREEN[(k + 1) % 3], COPPER, IRON)[i], 12)
    for e in (-1, 1):
        s.beam((0, 2.4, e * 2.5), (0, 2.4, e * 20.5), 1.5, IRON, 6)
        for z in (6, 10.5, 15):
            lay(s, lathe(Shape(), (0, 0, 0), [(0.8, -0.9), (1.35, -0.6), (1.35, 0.6), (0.8, 0.9)], COPPER, 10), (0, 2.4, e * z), 0, 90)
        lathe(s, (0, 2.4, e * 21), [(0.6, -1.7), (1.5, -1.0), (1.8, 0), (1.5, 1.0), (0.6, 1.7)], lambda i, k: shade(COPPER, 0.85 + 0.1 * i), 10)
        s.beam((0, 6.4, e * 2), (0, 3, e * 12), 0.4, IRON)
        s.part("AS_ARM_SPARK_GLOW", (0, 2.4, e * 22.8), 90 - 90 * e)
    kit.mesh("AS_ARM_SPARK_GLOW", spark(1.0, 1.7, SPARK[1], 9, 9), solid=False, anim="Flicker", effect="Lightning")
    make(kit, "AS_SWEEPER", s, anim="Spin")
    want(kit, "AS_SWEEPER", axis=[0, 1, 0], seconds=5)


def machines(kit):
    """Wheels, hammers, loose slabs and arcs used by more than one spot."""
    s = Shape()  # toothed copper wheel, lying flat; its top is y 0
    n = 10
    for k in range(n):
        a = 360 * k / n
        wedge(s, a, a + 360 / n, 1.6, 4.4, -0.9, 0, (GREEN[k % 3], shade(GREEN[0], 1.12))[k % 2], 0.12)
        wedge(s, a, a + 360 / n, 4.3, 4.9, -1.2, 0.15, shade(COPPER, 0.95 + 0.1 * (k % 2)), 0.12)
        wedge(s, a + 9, a + 27, 4.8, 5.8, -1.0, -0.05, COPPER, 0.2)
    lathe(s, (0, 0, 0), [(1.7, -1.0), (1.8, 0.2), (1.2, 0.6), (0.4, 0.7)], IRON, 10)
    kit.mesh("AS_WHEEL", s, anim="Spin")
    want(kit, "AS_WHEEL", axis=[0, 1, 0], seconds=6)
    s = Shape()  # slab that drops; its middle is the origin
    s.hull([(x, y, z) for x, z in ((-3.3, -2.6), (3.1, -2.6), (3.4, 1.6), (1.2, 2.7), (-3.2, 2.3)) for y in (-1.3, 0)], shade(NIGHT, 1.5))
    s.hull([(x, 0.05, z) for x, z in ((-1.6, -2.4), (-1.1, -2.4), (0.5, 0.4), (0.1, 0.5))] + [(-0.5, -0.1, -1)], IRON).hull([(x, 0.05, z) for x, z in ((0.1, 0.5), (0.5, 0.4), (-0.4, 2.3), (-0.8, 2.2))] + [(-0.1, -0.1, 1)], IRON)
    for x in (-2.4, 2.4):
        s.beam((x, -1.2, -2.4), (x, -4.6, -3), 0.6, COPPER)
    kit.mesh("AS_LOOSE_SLAB", s, anim="Sway")
    want(kit, "AS_LOOSE_SLAB", axis=[0, 1, 0], seconds=1, slide=-30)
    s = Shape()  # tuning-fork hammer, hung from its origin
    s.beam((0, 0.4, 0), (0, -11, 0), 1.2, IRON, 6)
    lay(s, lathe(Shape(), (0, 0, 0), [(1.4, -1.2), (1.7, 0), (1.4, 1.2)], COPPER, 10), (0, 0, 0), 0, 90)
    r = lathe(Shape(), (0, 0, 0), [(1.6, -5.6), (3.4, -5.0), (3.6, -3.4), (2.2, -2.8), (2.2, 2.8), (3.6, 3.4), (3.4, 5.0), (1.6, 5.6)], lambda i, k: (IRON, COPPER, FLAG, shade(NIGHT, 1.2), FLAG, COPPER, IRON)[i], 10)
    lay(s, r, (0, -12.6, 0), 0, 0, 90)
    for e in (-1, 1):
        for a in range(4):
            u = np.array((0, math.sin(a * math.pi / 2 + 0.78), math.cos(a * math.pi / 2 + 0.78)))
            pipe(s, [np.array((e * 5, -12.6, 0)) + u * 1.4, np.array((e * 7.4, -12.6, 0)) + u * 1.7], [0.7, 0], EDGE, 5)
    long = Shape()  # the same head on a longer arm, for the run
    long.beam((0, 0.4, 0), (0, -4, 0), 1.2, IRON, 6).add(s, (0, -3.4, 0))
    for name, r in (("AS_HAMMER", s), ("AS_RUN_HAMMER", long)):
        kit.mesh(name, r, anim="Sway", pivot=(0, 0, 0))
        want(kit, name, axis=[0, 0, 1], seconds=2.8, swing=55)
    kit.mesh("AS_RUN_ARC_GLOW", arc(Shape(), (-5.4, 0, 0), (5.4, 0, 0), 0.32, 6, 0.2, 2, 6), solid=False, anim="Strobe", effect="Lightning")
    s = Shape()
    for k, y in enumerate((3.4, 7.2, 11.2)):
        arc(s, (-7.4, y, 0), (7.4, y + 0.8, 0), 0.32, 50 + k, 0.1, 2, 7)
    kit.mesh("AS_START_ARC_GLOW", s, solid=False, anim="Strobe", effect="Lightning")


def covers(kit):
    s = Shape()  # braced slates
    blade(s, (-2.6, 0, 0), (6.6, 9, 2.6), 0, 10, 61, shade(NIGHT, 1.12))
    blade(s, (3.4, 0, 0.5), (6, 7, 2.4), 6, 14, 62, NIGHT)
    s.box((0, 2.2, 0.2), (13, 1.1, 3.6), COPPER, yaw=2).box((0.6, 4.6, 0.2), (11.4, 0.9, 3.3), IRON, yaw=2)
    boulder(s, (-5.6, 0.2, 2.2), (4, 3, 3.4), *ROCK, 16, 63, 3)
    kit.mesh("AS_COVER_SLATE", s)
    s = Shape()  # storm jar on its side in a cradle
    r = lathe(Shape(), (0, 0, 0), [(1.2, -5.6), (2.6, -5.2), (3, -4.4), (3, 4), (2.6, 5), (1.4, 5.6), (1.4, 6.6), (0.6, 7)], lambda i, k: (IRON, COPPER, GREEN[k % 3], shade(COPPER, 1.1), COPPER, IRON, IRON)[i], 12)
    for y in (-3.2, 0, 2.8):
        lathe(r, (0, y, 0), [(3, -0.5), (3.35, -0.35), (3.35, 0.35), (3, 0.5)], IRON, 12)
    lay(s, r, (0, 3.3, 0), 0, 0, 90)
    for x in (-3.4, 3.4):
        s.hull([(x + a, y, z) for a in (-0.7, 0.7) for y, z in ((-0.6, -3.8), (-0.6, 3.8), (2.4, -3.4), (2.4, 3.4), (0.8, 0))], shade(NIGHT, 1.2))
    kit.mesh("AS_COVER_JAR", s)
    s = Shape()  # the garrison's mantlet
    for k in range(5):
        s.box((-4.8 + 2.4 * k, 3.6 + 0.3 * (k % 2), 0), (2.3, 7.4, 0.9), (TEAL, shade(TEAL, 1.12))[k % 2], pitch=-9)
    for y in (1.4, 5.4):
        s.box((0, y, 0.35 - 0.16 * (y - 3.4) + 0.5), (12.6, 1.0, 0.7), IRON, pitch=-9)
    s.add(bolt(2.4, FLAG, 0.5), (0, 3.6, 0.95))
    for x in (-4, 4):
        s.beam((x, 6, -1), (x, -0.6, -5.4), 0.9, COPPER).beam((x, 0.3, 0), (x, 0.3, -5), 0.7, IRON)
    for x in (-5.4, 5.4):
        pipe(s, [(x, 6.4, -0.4), (x, 8.4, 0.2), (x * 1.08, 10, 1.6)], [0.6, 0.5, 0], EDGE, 5)
    kit.mesh("AS_COVER_MANTLET", s)


def grip(kit):
    """The hand, palm to +Z. Fingers, bolt and arcs are apart."""
    s = Piece()
    for k, (x, z, w, h) in enumerate(((-13, 4, 14, 13), (13, 2, 15, 15), (0, -12, 20, 14), (-8, 12, 9, 7), (10, 13, 8, 6), (0, 8, 17, 9))):
        boulder(s, (x, 0, z), (w, h, w * 0.9), *ROCK, 20, 80 + k, 3.4, 30 * k)
    for k, (x, z, w, h, yaw, tip) in enumerate(((-20, -2, 9, 20, 60, -20), (20, -4, 10, 24, -60, 20), (-14, -13, 9, 27, 25, -16), (13, -15, 9, 22, -25, 16), (-19, 10, 7, 12, 80, -24), (20, 9, 7, 13, -80, 24))):
        blade(s, (x, 0, z), (w, h, 3), yaw, tip, 90 + k, shade(NIGHT, 0.95 + 0.07 * k))
    pipe(s, [(0, -6, -3), (0, 14, -2), (0, 30, 0), (0, 40, 0)], [12, 10.6, 8.6, 8.4], shade(IRON, 0.95), 12)
    for j, (y, r) in enumerate(((3, 13.6), (11, 12.6), (19, 11.6))):  # arm plates in laps, flaring up
        lathe(s, (0, y, -2.4 + 0.12 * y), [(r - 2, 0), (r - 0.9, 0.4), (r, 7.4), (r + 0.9, 9.6), (r + 0.4, 10.2), (r - 1.6, 8.6)], lambda i, k, j=j: (NIGHT, shade(NIGHT, 1.12 + 0.14 * (k % 2)), COPPER, FLAG, IRON)[i], 12)
    lathe(s, (0, 28, 0), [(9.4, 0), (11.4, 2.4), (15.2, 10.4), (16, 12.2), (15.2, 12.8), (12, 6)], lambda i, k: (GREEN[k % 3], GREEN[(k + 1) % 3], COPPER, FLAG, IRON)[i], 12)
    for e in (-1, 1):  # fins raked back off the cuff, and spikes on the arm
        s.hull([(e * x, y, z) for x, y, z in ((13.6, 31, 1.4), (13.6, 31, -2), (15.4, 39, 1.2), (15.4, 39, -2), (26, 50, -5), (20.6, 40, -3.6))], shade(NIGHT, 1.3))
        s.hull([(e * x, y, z) for x, y, z in ((13, 30.6, 2), (13, 30.6, 0.6), (15.6, 38.4, 1.9), (15.6, 38.4, 0.6), (22, 41, -0.4))], COPPER)
        for y, long in ((9.6, 6), (17.6, 7), (25.4, 8)):
            pipe(s, [(e * 11.6, y, -1), (e * (13.4 + long * 0.6), y + long * 0.35, -2), (e * (13 + long), y + long, -3)], [1.9, 1.3, 0], EDGE, 6)
    s.hull([(x, y, z) for x, y, z in ((-9, 35, 5), (9, 35, 5), (-9, 35, -5.4), (9, 35, -5.4), (-13.6, 47, 5.6), (15.4, 45, 6.4), (-13.8, 48, -5.6), (15, 47, -5.6), (-14, 56, 3), (13.6, 56, 3), (-13.6, 58, -4.6), (13.2, 57, -4.6), (0, 58.6, -4.6))], shade(IRON, 1.05))
    s.hull([(x, y, z) for x, y, z in ((-7.6, 38, -5), (7.6, 38, -5), (-10.4, 48, -5.4), (10.4, 48, -5.4), (-9.6, 55, -5), (9.6, 55, -5), (-6, 40, -7.4), (6, 40, -7.4), (-8.4, 48, -8.2), (8.4, 48, -8.2), (-7.4, 53.6, -7.4), (7.4, 53.6, -7.4))], shade(NIGHT, 1.25))
    s.add(bolt(5.4, FLAG, 0.8), (0, 47, -7.6), 180)
    lay(s, lathe(Shape(), (0, 0, 0), [(7.4, -0.8), (7.6, 0.8), (6.4, 1.4), (5.6, 0.8), (5.4, 0.2), (0.4, 0.2)], lambda i, k: (COPPER, COPPER, FLAG, IRON, shade(TEAL, 0.8 + 0.2 * (k % 2)))[i], 16), (0.6, 46.4, 6.4), 0, 90)
    s.part("AS_GRIP_FINGERS", (0, 56, 0)).part("AS_GRIP_BOLT_GLOW", (0, 66, 12)).part("AS_GRIP_ARCS_GLOW", (0, 66, 12))
    f = Shape()  # origin at the knuckles
    lines = [[(x, 0 - abs(x) * 0.12, -1), (x * 1.3, 10.5 - abs(x) * 0.2, -6.5), (x * 1.5, 21.5 - abs(x) * 0.3, -1), (x * 1.32, 27 - abs(x) * 0.35, 9.5), (x * 0.9, 20.5 - abs(x) * 0.35, 19.5)] for x in (-10.4, -3.5, 3.5, 10.4)]
    lines.append([(12.6, -13, 3), (21, -7, 8), (22, 2.5, 16), (13.4, 7.4, 23)])
    for n, line in enumerate(lines):
        r = [3.7, 3.5, 3.1, 2.7] if n < 4 else [4.4, 3.8, 3.2]
        line = [np.array(p, float) for p in line]
        for j, (p, q) in enumerate(zip(line, line[1:])):
            last, d = j == len(line) - 2, (q - p) / np.linalg.norm(q - p)
            if last:
                pipe(f, [p, p + (q - p) * 0.35, q], [r[j], r[j] * 0.8, 0], EDGE, 7)
            else:
                pipe(f, [p, (p + q) / 2, q], [r[j], r[j] * 1.02, r[j] * 0.88], shade(NIGHT, 1.12 + 0.1 * (j % 2)), 8)
                side = np.cross(d, (1, 0, 0) if n < 4 else (0, 1, 0))
                side *= -math.copysign(1, side[2]) / np.linalg.norm(side)
                m = p + (q - p) * 0.8  # a hooked plate over each joint
                f.hull([m + side * a + np.array((b, 0, 0)) + d * c for a, b, c in ((1.6, 2.6, -2.4), (1.6, -2.6, -2.4), (1.6, 2.4, 1.6), (1.6, -2.4, 1.6), (3.9, 1.2, -1.2), (3.9, -1.2, -1.2), (5.4, 0, 2.6))], GREEN[(n + j) % 3])
            cuff(f, p - d * 0.9, p + d * 1.5, r[j] * 1.1, FLAG if j == 0 else COPPER, 8)
    kit.mesh("AS_GRIP_FINGERS", f, pivot=(0, 0, 0))
    want(kit, "AS_GRIP_FINGERS", axis=[1, 0, 0], seconds=7, swing=6)
    kit.mesh("AS_GRIP_BOLT_GLOW", spark(7.4, 11.5, SPARK[0], 14, 13), solid=False, anim="Pulse", effect="Lightning")
    s2 = Shape()
    for n, line in enumerate(lines):
        arc(s2, np.array(line[-1]) + (0, -10, -12), (math.sin(n * 1.3) * 4.4, 4 - n * 2, math.cos(n * 1.3) * 4.4), 0.4, 60 + n, 0.16, 1, 6)
    kit.mesh("AS_GRIP_ARCS_GLOW", s2, solid=False, anim="Strobe")
    make(kit, "AS_GRIP", s, seat="free")


def ring(kit, spot):
    X, Z, Y, yaw = spot["x"], spot["z"], spot["level"] + 0.7, 90
    ring_parts(kit)
    grip(kit)
    kit.mesh("AS_RING_RIM", rim())
    make(kit, "AS_GATE", gate())
    s = ring_floor()
    s.part("AS_GRIP", (0, 0, 58), 180)
    for a in (-SPAN / 2, SPAN / 2, (SWIRL[0] + SWIRL[1]) / 2, 180, (SWIRL[2] + SWIRL[3]) / 2):
        s.part("AS_RING_RIM", (0, 0, 0), a)
    for k, a in enumerate(SWIRL):
        s.part("AS_GATE", tuple(turn((0, 0, 37.4), a)), a).part("AS_BANNER_POLE", tuple(turn((-14.6 if k % 2 else 14.6, 0, 47), a)), a)
        s.part("AS_ROD", tuple(turn((14.6 if k % 2 else -14.6, 0, 47), a)), a)
    s.slot("SWEEPER", "hazard", (0, 1.0, 0), (47, 5, 47), 0, None, "AS_SWEEPER").part("AS_PEDESTAL", (0, 1.2, 31))
    for mesh, x, z, a in (("AS_COVER_SLATE", -20, 20, -45), ("AS_COVER_MANTLET", 21, 19, 48), ("AS_COVER_JAR", 9, -28.5, -16), ("AS_COVER_MANTLET", -11, -28, 201), ("AS_SHOCK_PLATE", 29.5, -1, 0), ("AS_SHOCK_PLATE", -29.5, -1, 30), ("AS_SHOCK_PLATE", 0, -20, 0)):
        s.part(mesh, (x, 0.95 if "SHOCK" not in mesh else 0.7, z), a)
    make(kit, "AS_RING_FLOOR", s, seat="free")
    kit.place("AS_RING_FLOOR", X, Z, yaw, y=Y)
    scatter(kit, X, Z, yaw, (("AS_SLATE_1", 32, 38, 60), ("AS_SLATE_2", -33, 39, 0), ("AS_ROCKS", -12, -46, 0), ("AS_ROCKS", 46, 4, 80), ("AS_SLATE_2", 49, -10, 30), ("AS_SLATE_1", -48, -8, 0), ("AS_ROCKS", -24, 60, 20), ("AS_ROCKS", 26, 64, 140)))
    look(kit, X, Y, Z, yaw, "ring", far=((-70, 34, -250), (0, 26, 20)), gate=((32, 6, -70), (-4, 24, 30)), **{"in": ((3, 6.5, -31), (0, 26, 50))}, above=((-60, 85, -80), (0, 8, 10)),
         hand=((-34, 34, -4), (0, 46, 56)), back=((6, 8, 27), (0, 6, -30)))


def scatter(kit, X, Z, yaw, rows):
    for mesh, x, z, a in rows:
        p = turn((x, 0, z), yaw)
        kit.place(mesh, X + p[0], Z + p[2], a + yaw, sink=0.2)


def look(kit, X, Y, Z, yaw, spot, **views):
    """Views in the spot's own axes."""
    for name, pair in views.items():
        kit.view(f"{spot}_{name}", *(tuple(turn(p, yaw) + np.array((X, Y, Z))) for p in pair))


# ---------------------------------------------------------------- the climb
LIMBS = ((0, 28, 10.5, 7.4), (28, 56, 9.6, 6.8), (56, 83, 8.6, 6.2))  # foot, head, half width, half depth
RAKE = 6.6  # each limb runs from this far left at its foot to this far right at its head


def axis_at(y):
    y0, y1, w, d = next(t for t in LIMBS if y <= t[1] + 0.01)
    return -RAKE + 2 * RAKE * (y - y0) / (y1 - y0), w, d


def limb(k):
    """One slanting limb of the flash: coursed slate, honed corners bound in copper, a dark channel for the light."""
    y0, y1, w, d = LIMBS[k]
    s, rng = Shape(), np.random.default_rng(40 + k)
    low, high = y0 - (6 if k == 0 else 0), y1
    at = lambda y: -RAKE + 2 * RAKE * (y - y0) / (y1 - y0)  # noqa: E731
    s.hull([(at(y) + x, y, z) for y in (low, high - 0.3) for x in (-w + 0.6, w - 0.6) for z in (-d + 0.6, d - 0.6)], shade(NIGHT, 0.6))
    n = 8
    for j in range(n):
        a, b = low + (high - low) * j / n, low + (high - low) * (j + 1) / n
        for side in range(4):
            half, out = (w, d) if side % 2 == 0 else (d, w)
            m = 4 if side % 2 == 0 else 3
            cut = np.linspace(-half, half, m + 1)
            cut[1:-1] += rng.uniform(-0.8, 0.8, m - 1) + (0.6 if j % 2 else -0.6)
            for i, (p, q) in enumerate(zip(cut, cut[1:])):
                if k and side == 0 and i in (1, 2) and rng.uniform() < 0.12:
                    continue
                proud, pts = rng.uniform(0.0, 0.55), []
                for u, o, e in ((p, out - 1, 0), (q, out - 1, 0), (p, out + proud - 0.35, 0), (q, out + proud - 0.35, 0), (p + 0.4, out + proud, 0.35), (q - 0.4, out + proud, 0.35)):
                    for v in (a + 0.06 + e, b - 0.06 - e):
                        t = turn((u, 0, o), 90 * side)
                        pts.append((t[0] + at(v), v, t[2]))
                s.hull(pts, shade(NIGHT, rng.choice([0.92, 1.02, 1.12, 1.26])))
    for x in (-w - 0.1, w + 0.1):  # copper down every slanting corner
        for z in (-d - 0.1, d + 0.1):
            s.beam((at(low) + x, low, z), (at(high) + x, high + 0.4, z), 1.5, shade(COPPER, 0.95 if z > 0 else 0.8))
            for t in (0.2, 0.5, 0.8):
                y = low + (high - low) * t
                s.box((at(y) + x, y, z), (2.2, 1.3, 2.2), IRON)
    for e in (-1, 1):  # channel edges on the front
        s.beam((at(max(low, y0)) + e * 2.3, max(low, y0), d + 0.4), (at(high) + e * 2.3, high, d + 0.4), 0.9, COPPER)
    s.hull([(at(y) + x, y, z) for y in (max(low, y0), high) for x in (-1.9, 1.9) for z in (d - 0.4, d + 0.62)], shade(IRON, 0.8))
    for r in range(3):  # worn cap: the ledge at the top of the limb
        s.hull([(at(high) - w - 0.6 + (2 * w + 1.2) * (r + q) / 3 + g, y, z) for q, g in ((0, 0.05), (1, -0.05)) for y, e in ((high - 0.6, 0), (high + 0.5, 0), (high + 0.9, 0.5)) for z in (-d - 1.5 + e, d + 1.5 - e)], shade(NIGHT, (1.35, 1.2, 1.3)[r]))
    return s


def corbel(s, at, wide=6.4, deep=5, tone=NIGHT):
    """Ledge standing out from a wall behind it (towards +Z), on a copper bracket."""
    x, y, z = at
    s.hull([(x + a, y + b, z + c) for a in (-wide / 2, wide / 2) for b, c in ((0, -1.5), (0, deep), (-1.0, deep), (-2.0, -1.5))], shade(tone, 1.32))
    s.box((x, y - 0.3, z + deep), (wide + 0.3, 0.95, 0.6), COPPER)
    for e in (-1, 1):
        pipe(s, [(x + e * wide * 0.32, y - 5, z - 0.4), (x + e * wide * 0.32, y - 3.4, z + 1.6), (x + e * wide * 0.32, y - 0.9, z + deep * 0.8)], [0.55, 0.6, 0.5], COPPER, 5)


def tower():
    s = Piece()
    for k in range(3):
        s.part(f"AS_STROKE_{k + 1}", (0, 0, 0)).part(f"AS_STROKE_SEAM_{k + 1}_GLOW", (0, 0, 0))
    r = Shape()
    # An iron mast holds the limbs where they jump, with claws round each joint.
    for y in (28, 56):
        r.beam((0, y - 5, 0), (0, y + 6, 0), 6, IRON, 8)
        for z in (-8.4, 8.4):
            r.hull([(x, y + v, z + o) for x, v in ((-4, -4.6), (3.4, -4.6), (5.6, 0), (4, 5), (-3.4, 5), (-5.6, 0)) for o in (-0.8, 0.8)], shade(IRON, 1.2))
            r.add(bolt(3.0, FLAG, 0.5), (0, y + 0.2, z + (0.8 if z > 0 else -1.3)))
        for e in (-1, 1):
            chain(r, (e * 4.4, y - 2, 8.6), (e * 10.4, y - 11 * e if e > 0 else y + 9, 7.8), 1.0)
    s.add(r)
    # Up the slanting backs: teeth of slate, left and right of the ridge.
    for y0, y1, w, d in LIMBS:
        for j, y in enumerate(np.arange(y0 + (5.2 if y0 == 0 else 7.6), y1 - 2.5, 5.2)):
            x, z = axis_at(y)[0] - w, (-2.9, 2.9)[j % 2]
            s.hull([(x + a, y + b, z + c) for c in (-2.9, 2.9) for a, b in ((2.5, 0), (-4.6, 0), (-5.2, -0.9), (-1.2, -4.2), (1.5, -4.4))], shade(NIGHT, 1.3 - 0.1 * (j % 2)))
            s.box((x - 4.4, y - 0.35, z), (0.8, 1.0, 6), COPPER)
    # Across the fronts, left to right limb by limb.
    for x, y, z in ((8.4, 31.4, 7.2), (-10.6, 38.0, 7.0), (12.8, 59.4, 6.8), (-9.4, 65.6, 6.4)):
        corbel(s, (x, y, z))
    s.slot("LOOSE_1", "trigger", (0.4, 35.0, 9.8), (6, 1, 5), 0, None, "AS_LOOSE_SLAB").slot("LOOSE_2", "trigger", (1.6, 62.8, 9.2), (6, 1, 5), 0, None, "AS_LOOSE_SLAB")
    for k, (x, y, z) in enumerate(((3.6, 22.6, 14.4), (13, 26.4, 13.4), (4.6, 51.4, 13.4), (14.2, 54.8, 12.4))):  # wheels from each back to the next shelf
        s.beam((x, y - 1.6, 5), (x, y - 1.6, z + 0.8), 1.4, IRON, 6).beam((x, y - 7, 5.6), (x, y - 2, z - 1.4), 0.9, COPPER)
        lathe(s, (x, y - 2.6, z), [(1.0, 0), (1.5, 0.4), (1.5, 1.4), (0.9, 1.8)], COPPER, 10)
        s.slot(f"WHEEL_{k + 1}", "trigger", (x, y, z), (9, 1.5, 9), 0, None, "AS_WHEEL")
    s.slot("HAMMER", "hazard", (0.2, 53.4, 12.6), (24, 18, 4), 0, None, "AS_HAMMER")
    s.beam((0.2, 53.6, 5), (0.2, 53.6, 14), 1.6, IRON, 6)
    s.slot("VANE", "hazard", (0, 74.5, 11.4), (20, 20, 3), 0, None, "AS_VANE")
    s.beam((0, 74.5, 4), (0, 74.5, 12), 1.8, IRON, 8)
    for k, (x0, x1, y) in enumerate(((-21.5, -13.6, 17.6), (-20, -12.4, 45.6))):  # arcs that jump over the climbing side
        for z in (-7.8, 7.8):
            base = axis_at(y)[0] - axis_at(y)[1]
            pipe(s, [(base + 1, y - 4, z * 0.95), (base - 4, y - 2.4, z * 1.12), (base - 6.4, y + 2.4, z * 1.02)], [0.8, 0.65, 0.4], COPPER, 6)
            lathe(s, (base - 6.4, y + 2.6, z * 1.02), [(0.4, -0.9), (1.1, 0), (0.4, 0.9)], FLAG, 8)
        s.slot(f"ARC_{k + 1}", "hazard", (base - 6.4, y + 2.6, 0), (3, 4, 16), 0, None, "AS_SPAN_ARC_GLOW")
    # The crown: a fork of horns round the prize.
    lathe(s, (RAKE - 1, 83.4, 0), [(8.0, 0), (8.6, 0.8), (8.6, 1.5), (8.0, 1.9)], lambda i, k: (IRON, COPPER, shade(NIGHT, 1.3))[i], 12)
    s.part("AS_PEDESTAL", (RAKE - 1, 85.2, 0), 0, 0.85)
    for k in range(4):
        u = turn((0, 0, 1), 45 + 90 * k)
        o = np.array((RAKE - 1, 84, 0))
        pipe(s, [o + u * 7, o + u * 10.6 + (0, 6, 0), o + u * 10.2 + (0, 14, 0), o + u * 6.4 + (0, 21, 0), o + u * 3.2 + (0, 26.5, 0)], [1.5, 1.35, 1.1, 0.8, 0], IRON, 6)
        cuff(s, o + u * 9.6 + (0, 4.4, 0), o + u * 10.5 + (0, 6.6, 0), 1.5)
        pipe(s, [o + u * 10.4 + (0, 9, 0), o + u * 14.4 + (0, 13, 0), o + u * 15.4 + (0, 18.6, 0)], [1.0, 0.8, 0], COPPER, 5)
    s.part("AS_CROWN_SPARK_GLOW", (RAKE - 1, 104, 0))
    s.slot("START", "trigger", (-22, 1, 6), (9, 8, 12)).slot("SPAWN", "spawn", (-30, 0.3, 10), (6, 6, 6), 90)
    s.slot("TOP", "trigger", (RAKE - 1, 85.4, 0), (15, 8, 15))
    return s


def climb_parts(kit):
    for k, (y0, y1, w, d) in enumerate(LIMBS):
        make(kit, f"AS_STROKE_{k + 1}", limb(k))
        s, n = Shape(), 7
        x = lambda y, y0=y0, y1=y1: -RAKE + 2 * RAKE * (y - y0) / (y1 - y0)  # noqa: E731
        pts = [(x(y0 + (y1 - y0) * j / n) + (0.7 if j % 2 else -0.7) * (0 < j < n), y0 + (y1 - y0) * j / n) for j in range(n + 1)]
        for j, ((a, b), (c, e)) in enumerate(zip(pts, pts[1:])):
            s.hull([(px + q, py, z) for px, py in ((a, b), (c, e)) for q in (-0.75, 0.75) for z in (d + 0.4, d + 0.95)], SPARK[j % 3])
        kit.mesh(f"AS_STROKE_SEAM_{k + 1}_GLOW", s, solid=False, anim="Pulse", effect="Lightning")
    kit.mesh("AS_CROWN_SPARK_GLOW", spark(3.6, 6.4, SPARK[0], 12, 12), solid=False, anim="Hover", effect="Lightning")
    s = Shape()  # four-bladed wind wheel in its own XY plane
    lay(s, lathe(Shape(), (0, 0, 0), [(1.0, -1.4), (2.3, -0.9), (2.5, 0.6), (1.4, 1.6), (0.3, 2.8)], lambda i, k: (IRON, COPPER, FLAG, COPPER)[i], 10), (0, 0, 0), 0, 90)
    for k in range(4):
        r = Shape()
        r.beam((0, 1.4, 0), (0, 9.4, 0), 0.8, IRON)
        r.hull([(x, y, z) for x, y, z in ((0.2, 2.4, 0.3), (0.2, 2.4, -0.1), (3.0, 4.2, 1.1), (3.0, 4.2, 0.8), (3.8, 8.6, 1.3), (3.8, 8.6, 1.0), (0.2, 10.6, 0.3), (0.2, 10.6, -0.1))], GREEN[k % 3])
        r.beam((0.3, 10.6, 0.1), (3.8, 8.6, 1.15), 0.6, COPPER).beam((3.0, 4.2, 0.95), (3.8, 8.6, 1.15), 0.6, COPPER)
        lay(s, r, (0, 0, 0), 0, 0, 90 * k)
    kit.mesh("AS_VANE", s, anim="Roll")
    want(kit, "AS_VANE", axis=[0, 0, 1], seconds=3)
    kit.mesh("AS_SPAN_ARC_GLOW", arc(Shape(), (0, 0, -8), (0, 0, 8), 0.4, 77, 0.14, 2, 8), solid=False, anim="Strobe", effect="Lightning")
    s = Shape()  # the broken ground it struck
    for k, (x, z, w, h) in enumerate(((-14, -9, 13, 11), (9, -10, 15, 13), (13, 5, 11, 8), (-3, 10, 13, 6), (3, -14, 12, 9))):
        boulder(s, (x, 0, z), (w, h, w * 0.9), *ROCK, 20, 110 + k, 3.4, 40 * k)
    for k, (x, z, w, h, yaw, tip) in enumerate(((17, -6, 8, 22, -40, 26), (12, -15, 9, 27, -10, 22), (-9, -16, 8, 18, 15, -14), (22, 4, 6, 13, -70, 30), (-22, -12, 7, 12, 50, -28))):
        blade(s, (x, 0, z), (w, h, 3), yaw, tip, 120 + k, shade(NIGHT, 0.95 + 0.08 * k))
    kit.mesh("AS_STROKE_FOOT", s)
    s = Piece()  # ground anchor for a stay cable
    hewn(s, (0, 0.6, 0), (6, 5, 6), shade(NIGHT, 1.1), 0, 0.9)
    pipe(s, [(0, 2, 0), (0, 5, -0.6), (0, 7.4, -2.2)], [1.6, 1.2, 0.8], IRON, 6)
    lay(s, lathe(Shape(), (0, 0, 0), [(1.2, -0.7), (2.0, -0.4), (2.0, 0.4), (1.2, 0.7)], COPPER, 10), (0, 4.6, -0.6), 0, 60)
    kit.mesh("AS_ANCHOR_BLOCK", s)


STAYS = ((-33, 27, (-10, 55, 7)), (31, 24, (14, 55, 7)), (-29, -27, (-10, 55, -7)), (32, -24, (14, 55, -7)))  # x, z of the block, and where the cable meets the tower


def stays():
    s = Shape()
    for x, z, top in STAYS:
        a, b = np.array(top, float), np.array((x, 6.6, z), float)
        path = [a + (b - a) * t + (0, -9 * math.sin(math.pi * t) * (1 - 0.3 * t), 0) for t in np.linspace(0, 1, 8)]
        pipe(s, path, [0.65] * 8, shade(COPPER, 0.8), 5)
        for k in (2, 4, 6):
            d = (path[k] - path[k - 1]) / np.linalg.norm(path[k] - path[k - 1])
            cuff(s, path[k] - d * 1.1, path[k] + d * 1.1, 1.0, TEAL, 6)
    return s


def climb(kit, spot):
    X, Z, Y, yaw = spot["x"], spot["z"], spot["level"] + 0.7, 270
    climb_parts(kit)
    kit.mesh("AS_STAYS", stays())
    s = tower()
    s.part("AS_STROKE_FOOT", (0, 0, 0)).part("AS_STAYS", (0, 0, 0))
    make(kit, "AS_STROKE", s, seat="free")
    kit.place("AS_STROKE", X, Z, yaw, y=Y)
    scatter(kit, X, Z, yaw, [("AS_ANCHOR_BLOCK", x, z, math.degrees(math.atan2(x, z))) for x, z, _ in STAYS] +
            [("AS_ROD", -20, 24, 0), ("AS_ROD", 14, 27, 40), ("AS_BANNER_POLE", -26, -2, -40), ("AS_BANNER_POLE", -8, 27, 0), ("AS_SLATE_1", 36, 2, 40), ("AS_SLATE_2", -10, -38, 10), ("AS_ROCKS", 21, 33, 0),
             ("AS_ROCKS", -40, -8, 70), ("AS_SLATE_1", -40, 40, 0), ("AS_SHOCK_PLATE", -20, 3, 0), ("AS_COVER_JAR", 24, 14, 70)])
    look(kit, X, Y, Z, yaw, "climb", far=((-100, 30, 270), (0, 46, 0)), front=((-22, 26, 84), (1, 50, 0)), side=((-84, 40, 20), (0, 48, 0)), foot=((-34, 5.5, 24), (-6, 22, 0)),
         cross=((-2, 41, 40), (3, 36, 0)), top=((-28, 92, 30), (5, 82, 0)))


# ---------------------------------------------------------------- the run
def causeway(s, z0, z1, y, wide=13, seed=0):
    """Slate slabs between copper rails, on battered piers."""
    rng, n = np.random.default_rng(seed), max(2, round((z1 - z0) / 4))
    for k in range(n):
        a, b, cut = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n, rng.uniform(-2, 2)
        for p, q in ((-wide / 2, cut), (cut, wide / 2)):
            top = y + rng.uniform(-0.06, 0.08)
            s.hull([(x, v, z) for v, e in ((y - 2, 0), (top - 0.3, 0), (top, 0.3)) for x in (p + e + 0.05, q - e - 0.05) for z in (a + e + 0.05, b - e - 0.05)], shade(NIGHT, rng.choice([1.0, 1.12, 1.24])))
    for e in (-1, 1):
        s.box((e * (wide / 2 + 0.5), y - 0.6, (z0 + z1) / 2), (1.2, 2.2, z1 - z0 + 0.6), shade(COPPER, 0.92))
        for z in np.linspace(z0 + 0.8, z1 - 0.8, max(2, round((z1 - z0) / 6))):
            s.box((e * (wide / 2 + 0.6), y - 0.4, z), (1.8, 3.2, 1.3), IRON)
            s.hull([(e * (wide / 2 + x), y + v, z + d) for x, v, d in ((0.1, 1.1, -0.6), (0.1, 1.1, 0.6), (1.2, 1.1, -0.6), (1.2, 1.1, 0.6), (1.7, 3.6, 0))], COPPER)
    for z in np.linspace(z0 + 3, z1 - 3, max(1, round((z1 - z0) / 12))):
        for v0, v1, w, tone in ((-4, y * 0.35, 1.0, 0.95), (y * 0.35, y * 0.72, 0.86, 1.1), (y * 0.72, y - 1.9, 0.98, 1.25)):
            hewn(s, (0, (v0 + v1) / 2, z), (wide * 0.62 * w, v1 - v0 + 0.1, 5 * w), shade(NIGHT, tone), 0, 0.6)
        for e in (-1, 1):
            pipe(s, [(e * wide * 0.33, y * 0.5, z), (e * wide * 0.46, y * 0.72, z), (e * wide * 0.5, y - 1.6, z)], [0.9, 0.8, 0.8], COPPER, 6)


def run_parts(kit):
    s = Shape()  # rotor in its own XY plane
    lay(s, lathe(Shape(), (0, 0, 0), [(1.2, -1.8), (2.4, -1.2), (2.4, 0.8), (1.3, 1.9), (0.3, 3)], lambda i, k: (IRON, COPPER, FLAG, COPPER)[i], 10), (0, 0, 0), 0, 90)
    for k in range(6):
        r = Shape()
        r.hull([(-0.9, 1.6, -0.9), (0.9, 1.6, 0.9), (-0.7, 1.6, -1.1), (1.1, 1.6, 0.7), (-2.6, 8.8, -0.9), (2.2, 9.6, 0.9), (-2.4, 8.8, -1.2), (2.4, 9.6, 0.6)], GREEN[k % 3])
        lay(s, r, (0, 0, 0), 0, 0, 60 * k)
    kit.mesh("AS_FAN_ROTOR", s, anim="Roll", effect="Mist", emit=(0, 0, 4))
    want(kit, "AS_FAN_ROTOR", axis=[0, 0, 1], seconds=0.8)
    s = Piece()  # great fan blowing along +Z; the axle is 13 up
    for a, b, tone in ((-2.4, -1.2, IRON), (-1.3, 1.3, NIGHT), (1.2, 2.4, COPPER)):
        for k in range(16):
            r = wedge(Shape(), k * 22.5, k * 22.5 + 22.5, 10.2, 12.2 + 0.5 * (tone != NIGHT), a, b, shade(tone, 1.05 + 0.14 * (k % 2)), 0.2)
            lay(s, r, (0, 13, 0), 0, 90)
    for k in range(3):
        u = np.array((math.sin(2.1 * k), math.cos(2.1 * k), 0))
        s.beam(np.array((0, 13, -2.2)), np.array((0, 13, -2.2)) + u * 10.8, 1.1, IRON, 6)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y, z in ((6, -4, -5), (14.5, -4, -5), (6, -4, 5), (14.5, -4, 5), (10, 11, -2.4), (13.4, 13, -2.4), (10, 11, 2.4), (13.4, 13, 2.4))], shade(NIGHT, 1.15))
        pipe(s, [(e * 9, 21.4, 0), (e * 13, 25, -1.4), (e * 14, 31, -4)], [1.6, 1.2, 0], EDGE, 6)
    s.slot("ROTOR", "hazard", (0, 13, 0), (20, 20, 4), 0, None, "AS_FAN_ROTOR").slot("WIND", "trigger", (0, 6, 14), (20, 14, 24))
    make(kit, "AS_FAN", s)
    s = Shape()  # the ring that turns inside the finish hoop
    for k in range(12):
        lay(s, wedge(Shape(), k * 30, k * 30 + 30, 11.4, 12.6, -0.8, 0.8, (FLAG, IRON)[k % 2], 0.15), (0, 0, 0), 0, 90)
        if k % 3 == 0:
            u, v = (np.array((math.sin(t), math.cos(t), 0)) for t in (math.radians(30 * k + 15), math.radians(30 * k + 105)))
            s.hull([u * 11.6 + v * 1.2 + (0, 0, z) for z in (-0.5, 0.5)] + [u * 11.6 - v * 1.2 + (0, 0, z) for z in (-0.5, 0.5)] + [u * 8.2], EDGE)
    kit.mesh("AS_STORM_RING", s, anim="Roll")
    want(kit, "AS_STORM_RING", axis=[0, 0, 1], seconds=4)
    s = Shape()
    for k in range(5):
        a, b = math.radians(72 * k), math.radians(72 * k + 60)
        arc(s, (math.sin(a) * 13.4, math.cos(a) * 13.4, 1.8), (math.sin(b) * 13.4, math.cos(b) * 13.4, 1.8), 0.35, 200 + k, 0.1, 1, 6)
    kit.mesh("AS_STORM_RING_GLOW", s, solid=False, anim="Strobe", effect="Lightning")


def run(kit, spot):
    X, Z, Y, yaw = spot["x"], spot["z"], spot["level"] + 0.7, 210
    run_parts(kit)
    s = Piece()  # start, launch, first fan, wheels, shock deck and hammer
    for x in (-9.6, 9.6):
        r = Shape()
        pylon(r, x)
        s.add(r, (0, 0, -66))
    s.part("AS_RUN_ARC_GLOW", (0, 30.6, -66)).slot("START_ARC", "gate", (0, 0.8, -66), (13, 14, 2), 0, None, "AS_START_ARC_GLOW")
    s.slot("START", "trigger", (0, 1, -71), (14, 8, 4)).slot("SPAWN", "spawn", (0, 0.3, -76), (10, 6, 5)).part("AS_LAUNCH_COIL", (0, 0.6, -56.5))
    for k, h in enumerate((3.4, 6.8)):  # the slow way up, beside the launch coil
        hewn(s, (10.6, h / 2 - 2, -56 + 5.4 * k), (6, h + 4, 5.2), shade(NIGHT, 1.15 + 0.1 * k), 0, 0.5)
    causeway(s, -49, -30, 10, seed=1)
    s.part("AS_FAN", (-21, 0, -39.5), 90)
    for k, (x, z, y) in enumerate(((-2.6, -23, 10.6), (2.6, -13.4, 11.4))):
        s.cylinder((x, -4, z), 1.9, y + 2, NIGHT, 8, 1.3)
        for v in (2, y - 3.4):
            lathe(s, (x, v, z), [(1.6, -0.7), (2.4, -0.3), (2.4, 0.3), (1.6, 0.7)], COPPER, 10)
        s.slot(f"WHEEL_{k + 1}", "trigger", (x, y, z), (11, 2, 11), 0, None, "AS_WHEEL")
    causeway(s, -6, 13, 12, seed=2)
    for k, (x, z) in enumerate(((-3, -1.4), (3.2, 9.4))):
        s.part("AS_SHOCK_PLATE", (x, 11.75, z), 30 * k, 0.75)
    for e in (-1, 1):  # forked frame for the hammer
        pipe(s, [(e * 13, -4, 4), (e * 11.4, 14, 4), (e * 9, 27, 4), (e * 3, 31.6, 4)], [2.2, 1.9, 1.5, 1.2], IRON, 7)
        pipe(s, [(e * 10.4, 21, 4), (e * 14.4, 27, 4), (e * 14.6, 34, 4)], [1.3, 1.0, 0], COPPER, 6)
        cuff(s, (e * 11.8, 12, 4), (e * 11.2, 15, 4), 2.0)
        hewn(s, (e * 13, 0.4, 4), (6, 5, 6), shade(NIGHT, 1.1), 0, 0.8)
    s.beam((-4, 31.7, 4), (4, 31.7, 4), 2.8, FLAG, 8)
    s.slot("HAMMER", "hazard", (0, 30.8, 4), (30, 20, 5), 0, None, "AS_RUN_HAMMER")
    make(kit, "AS_RUN_FIRST", s, seat="free")
    s = Piece()  # split slates, second fan, launch, the storm ring and its landing
    for k, (x, z, y) in enumerate(((-3, 18.6, 11.2), (3, 25.4, 13.4), (-2.4, 32.2, 15.2))):
        s.hull([(x + a * q, v, z + b * q) for v, q in ((-4, 1.25), (y * 0.6, 0.85), (y - 1.4, 1.0)) for a, b in ((-3.2, -1.6), (-1, -2.6), (2.8, -1.8), (3.3, 1.2), (0.4, 2.6), (-3, 1.8))], shade(NIGHT, 1.0 + 0.08 * k))
        s.slot(f"SLAB_{k + 1}", "trigger", (x, y, z), (6, 1, 5), 25 * k, None, "AS_LOOSE_SLAB")
        blade(s, (x - 6 * (-1) ** k, 0, z + 1), (5, y + 5, 2.2), 90, 12 * (-1) ** k, 150 + k, shade(NIGHT, 1.05))
    causeway(s, 37, 50, 16, seed=3)
    s.part("AS_FAN", (21, 0, 42), -90).part("AS_LAUNCH_COIL", (0, 16.4, 46.6), 0, 0.9)
    o = np.array((0, 30, 60.0))  # the hoop: middle 30 up
    for a, b, r0, r1, tone in ((-1.7, 1.7, 13.0, 15.6, NIGHT), (-2.2, -1.5, 12.8, 16.2, COPPER), (1.5, 2.2, 12.8, 16.2, COPPER)):
        for k in range(20):
            lay(s, wedge(Shape(), k * 18, k * 18 + 18, r0, r1, a, b, shade(tone, 1.05 + 0.13 * (k % 2)), 0.25), tuple(o), 0, 90)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y, z in ((9, -4, 55), (20, -4, 55), (9, -4, 65), (20, -4, 65), (13.4, 24, 57.6), (17.4, 27, 57.6), (13.4, 24, 62.4), (17.4, 27, 62.4))], shade(NIGHT, 1.1))
        s.hull([(e * x, y, z) for x, y, z in ((11, 9, 55.4), (19.8, 9, 55.4), (11, 9, 64.6), (19.8, 9, 64.6), (11.4, 12, 55.8), (19.4, 12, 55.8), (11.4, 12, 64.2), (19.4, 12, 64.2))], COPPER)
        pipe(s, [(e * 15.6, 27, 60), (e * 21, 34, 60), (e * 21.6, 43, 60), (e * 16, 52, 60)], [2.3, 2.0, 1.4, 0], IRON, 7)
        cuff(s, (e * 19.6, 32.2, 60), (e * 21, 35.4, 60), 2.2)
        pipe(s, [(e * 6, 44.4, 60), (e * 7.4, 49, 60), (e * 5, 54.6, 60)], [1.4, 1.1, 0], COPPER, 6)
        s.part("AS_BANNER", (e * 16 - 3.2, 23.4, 54.4)).beam((e * 12, 23.7, 54.3), (e * 20, 23.7, 54.3), 0.8, IRON).beam((e * 15.6, 23.7, 54.3), (e * 15.4, 23.7, 59), 0.8, IRON)
    s.part("AS_STORM_RING", tuple(o)).part("AS_STORM_RING_GLOW", tuple(o))
    causeway(s, 61, 76, 14, 17, seed=4)
    s.slot("FINISH", "trigger", (0, 20, 60), (22, 22, 3)).part("AS_PEDESTAL", (0, 14.2, 71), 0, 0.85)
    for k, h in enumerate((10.5, 7, 3.5)):
        hewn(s, (0, h / 2 - 2, 78.6 + 3.8 * k), (9, h + 4, 3.8), shade(NIGHT, 1.25 - 0.08 * k), 0, 0.4)
    make(kit, "AS_RUN_LAST", s, seat="free")
    kit.fit("AS_RUN_FIRST", "AS_RUN_LAST")
    kit.place("AS_RUN_FIRST", X, Z, yaw, y=Y)
    scatter(kit, X, Z, yaw, (("AS_ROD", -17, -62, 0), ("AS_ROD", 17, -62, 40), ("AS_BANNER_POLE", 13, -36, 190), ("AS_BANNER_POLE", -13, -16, 170), ("AS_BANNER_POLE", 13, 20, 190), ("AS_BANNER_POLE", -13, 46, 170),
                             ("AS_SLATE_1", 24, -24, 0), ("AS_SLATE_2", -26, 14, 40), ("AS_SLATE_1", -24, 30, 70), ("AS_ROCKS", 26, -46, 0), ("AS_ROCKS", -32, -20, 60), ("AS_ROCKS", 32, 24, 120), ("AS_COVER_JAR", 22, 4, 60),
                             ("AS_COVER_JAR", -24, -2, 100), ("AS_SLATE_2", 30, 58, 0), ("AS_ROCKS", -27, 60, 30)))
    look(kit, X, Y, Z, yaw, "run", far=((-230, 60, -190), (0, 18, 6)), start=((4, 7, -94), (0, 18, -40)), deck=((-4, 17.5, -47), (1, 13, 10)), side=((-84, 34, -16), (0, 15, 6)),
         end=((0, 21, 34), (0, 27, 66)), above=((62, 74, -74), (0, 9, 4)))


BUILD = {"ring": ring, "climb": climb, "run": run}


def main():
    kit = Set("arena_stormreach")
    shared(kit)
    for spot in arenas("Stormreach"):
        if spot["kind"] in BUILD:
            BUILD[spot["kind"]](kit, spot)
    kit.finish()


if __name__ == "__main__":
    main()
