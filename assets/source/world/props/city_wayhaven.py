"""Wayhaven's layered city, built from the castle outwards. So far: the bridge fort, both bridges of light, the grand stair, and
the castle's outer wall with its towers and gate. What is not modelled yet still shows as an outline (tools/build_world_plan.py).

Fate holds the city up (docs/ART_DIRECTION.md, "Towns and cities"): stone sweeps up into horns, towers end in a claw that holds a
crystal, and their roofs hang clear above it. Every number for where things stand comes from continent/castle_hill.py.

Walls, towers and gates face +Z outwards; local Y = 0 is the ground inside. Anything that moves, glows or opens is its own mesh.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape, ground
import castle_hill as hill  # prop_tools puts the continent folder on the path
import townhouse as th
from town_wayhaven import lathe, shade, star

STONE, PALE, DARK = 0xBDB5CF, 0xEDE6DA, 0x5B5473
INDIGO, VIOLET, GOLD = 0x443F9E, 0x7466CF, 0xE3AE45
PANE = 0x33587A  # window glass, with only a little light behind it
LIGHT, SLAB = 0x2C9FD6, 0xA8D8EA  # LIGHT is deep because Neon washes a pale colour out to white
R = hill.WALL
STEP = 7.5  # degrees of wall in one piece
rng = np.random.default_rng(12)


def tone(color, spread=0.06):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def face(d):
    """Yaw that points a model's +Z along this direction on the ground."""
    return math.degrees(math.atan2(d[0], d[1]))


def out(angle):
    return hill.spot(np.zeros(2), 1, angle)


# ---------------------------------------------------------------- the curved wall
def bent(s, u, y, q, color, radius=R, turn=STEP, slope=(0, 0)):
    """A block of curved wall. u runs -1 to 1 along the piece, y up, q outwards from the wall's middle; slope moves its top out."""
    pts = []
    for a in u:
        t = math.radians(a * turn / 2)
        for k, h in enumerate(y):
            for i, b in enumerate(q):
                r = radius + b + (slope[i] if k else 0)
                pts.append((math.sin(t) * r, h, math.cos(t) * r - radius))
    return s.hull(pts, color)


def horn(s, x, points, wide, color, tip=GOLD, radius=R, turn=STEP):
    """A rib that sweeps up and out. points are (y, outwards, depth) from the foot; it narrows to its tip."""
    n = len(points)
    for k, ((y0, q0, d0), (y1, q1, d1)) in enumerate(zip(points, points[1:])):
        pts = []
        for i, (y, q, d) in enumerate(((y0, q0, d0), (y1, q1, d1))):
            w = wide * (1 - 0.8 * ((k + i) / (n - 1)) ** 2) / 2
            t = math.radians(x * turn / 2)
            for side in (-1, 1):
                for r in (radius + q, radius + q - d):
                    pts.append((math.sin(t) * r + side * w * math.cos(t), y, math.cos(t) * r - radius - side * w * math.sin(t)))
        s.hull(pts, tip if k == n - 2 else tone(color, 0.03))


HORN = [(-10, 9.6, 6), (4, 8.6, 5.5), (11, 7.4, 4), (18, 7.8, 4), (26, 9.8, 4), (33, 12.4, 3.4), (40, 13.6, 2.2), (46, 12.6, 0.8)]


def wall(window):
    """Low enough that the levels behind it show over it, and that a drop from the second level clears it."""
    s = Shape()
    bent(s, (-1, 1), (-12, 5), (-6.6, 9), DARK, slope=(0.5, -1.6))
    bent(s, (-1, 1), (5, 6.4), (-6.4, 7.8), PALE)
    bent(s, (-1, 1), (6.4, 22), (-5, 5.2), shade(STONE, 0.86))
    y = 6.6
    for row, tall in enumerate((5.6, 5, 4.6)):  # big blocks, smaller as they rise, no two quite alike
        cuts = [-1, *(np.linspace(-1, 1, 5)[1:-1] + (0.14 if row % 2 else -0.14) + rng.uniform(-0.05, 0.05, 3)), 1]
        for a, b in zip(cuts, cuts[1:]):
            for q in ((5, 5.7 + rng.uniform(0.1, 0.75)), (-5.5 - rng.uniform(0, 0.4), -4.8)):
                if window and q[0] > 0 and abs(a + b) / 2 < 0.36 and row == 1:
                    continue
                bent(s, (a + 0.012, b - 0.012), (y + 0.14, y + tall - 0.14), q, tone(STONE, 0.09))
        y += tall
    if window:  # a tall pointed window of light in a pale frame
        for side in (-1, 1):
            bent(s, sorted((side * 0.2, side * 0.33)), (10.4, 15.4), (5.4, 7), PALE)
            s.hull([(side * a, h, z) for a, h in ((2.8, 15.4), (4.6, 15.4), (0, 20.4), (0, 18.4)) for z in (5.3, 7)], PALE)
        s.box((0, 10.2, 6.2), (10, 1.2, 2.6), GOLD)
    bent(s, (-1, 1), (20.2, 21), (5.4, 6.8), GOLD)
    bent(s, (-1, 1), (22, 25), (-6.2, 6.2), PALE, slope=(-0.6, 2.6))
    bent(s, (-1, 1), (25, 25.8), (-6.8, 8.8), tone(DARK, 0.03))  # the wall walk
    bent(s, (-1, 1), (25.8, 29), (6.9, 8.8), PALE, slope=(0.4, 0.8))
    bent(s, (-1, 1), (25.8, 28), (-6.8, -6), PALE)
    for a in (-0.62, 0, 0.62):  # leaning blades in place of square battlements
        bent(s, (a - 0.21, a + 0.21), (29, 30), (7.3, 9.8), GOLD)
        t = [math.radians((a + k) * STEP / 2) for k in (-0.2, 0.2, 0)]
        s.hull([(math.sin(t[k]) * (R + q), y, math.cos(t[k]) * (R + q) - R) for k, y, q in
                ((0, 30, 7.6), (0, 30, 9.4), (1, 30, 7.6), (1, 30, 9.4), (0, 34, 8.6), (1, 34, 8.6), (2, 37.5, 10.4))], INDIGO)
    horn(s, -1, HORN, 3.6, PALE)
    return s


def wall_light():
    s = Shape()
    bent(s, (-1, 1), (21.15, 21.75), (5.4, 6.1), LIGHT)
    return s


def window_light():
    s = Shape()
    s.hull([(x, h, z) for x, h in ((-2.9, 10.8), (2.9, 10.8), (2.9, 15.4), (-2.9, 15.4), (0, 18.8)) for z in (5.4, 6)], PANE)
    return s


def banner():
    """Hangs from y = 0."""
    s = Shape()
    s.beam((-4.6, 0, 0), (4.6, 0, 0), 0.7, GOLD, 6)
    for k, (a, b) in enumerate(((0, -6), (-6, -12), (-12, -17))):
        z = (0.0, 0.45, 0.1, 0.5)[k:k + 2]
        for x0, x1, c in ((-3.9, -3.1, GOLD), (-3.1, 3.1, INDIGO if k % 2 else shade(INDIGO, 1.12)), (3.1, 3.9, GOLD)):
            s.hull([(x, h, zz + d) for x in (x0, x1) for h, zz in ((a, z[0]), (b, z[1])) for d in (0, 0.25)], c)
    s.hull([(x, h, 0.5 + d) for x, h in ((-3.9, -17), (3.9, -17), (0, -22)) for d in (0, 0.25)], GOLD)
    return s.add(star(2.7, (GOLD, PALE), 8, 0.35, 0.3, flat=False), (0, -8, 0.6))


# ---------------------------------------------------------------- towers
def tower(radius, high, foot=12, claws=6):
    """Shaft, flared head and a claw of horns. The crystal it holds sits at 1.08 of the height given. The foot narrows as it goes
    down, so where the shaft stands out past the edge of the rock it is seen to spring from it."""
    s, k = Shape(), radius / 11
    rows = max(5, round(high / 7))
    rings = [(radius * 0.4, -foot * 1.2), (radius * 1.24, 2 * k), (radius * 1.24, 3.4 * k), (radius * 1.02, 5 * k)]
    rings += [(radius * (1.02 - 0.16 * math.sin(math.pi * 0.62 * i / rows)), 5 * k + (high * 0.8 - 5 * k) * i / rows) for i in range(1, rows + 1)]
    n = len(rings)
    rings += [(radius * 1.2, high * 0.9), (radius * 1.2, high * 0.93), (radius * 1.02, high * 0.93), (radius * 0.6, high * 0.96)]
    mix = {}

    def color(i, side):
        if i < 3:
            return DARK if i != 1 else GOLD
        if i >= n - 1:
            return (PALE, GOLD, INDIGO, INDIGO)[i - n + 1]
        return mix.setdefault((i, (side + i) // 2 % 6), tone(STONE, 0.08))
    lathe(s, (0, 0, 0), rings, color, 12)
    for y in (0.36, 0.62):
        r = radius * 0.95
        lathe(s, (0, high * y, 0), [(r * 0.94, -0.7 * k), (r * 1.05, -0.5 * k), (r * 1.05, 0.5 * k), (r * 0.94, 0.7 * k)], GOLD if y > 0.5 else PALE, 12)
    for c in range(claws):
        one = Shape()
        path = [(high * 0.78, radius * 0.95, 1.6 * k), (high * 0.92, radius * 1.42, 3 * k), (high * 1.04, radius * 1.58, 2.6 * k), (high * 1.16, radius * 1.34, 1.9 * k), (high * 1.25, radius * 0.92, 0.7 * k)]
        horn(one, 0, path, 2.9 * k, PALE, radius=0, turn=0)
        s.add(one, yaw=360 / claws * (c + 0.5))
    return s


def slits(radius, high):
    s = Shape()
    for side in range(4):
        for y in (0.24, 0.5):
            one, w, t = Shape(), radius * 0.09, high * 0.055
            q = radius * (0.985 if y < 0.4 else 0.93)
            one.hull([(x, h + high * (y + 0.0), z) for x, h in ((-w, -t), (w, -t), (w, t), (-w, t), (0, t * 1.7), (0, -t * 1.7)) for z in (q - 1.2, q + 0.25)], LIGHT)
            s.add(one, yaw=side * 90 + (45 if y > 0.4 else 0))
    return s


def crystal(r, high):
    s, n = Shape(), 6
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        ring = [(math.sin(t) * r, 0, math.cos(t) * r) for t in (a, b)]
        c = shade(LIGHT, (1, 0.82, 0.92)[k % 3])
        s.poly([*ring, (0, high * 0.62, 0), (0, -high * 0.38, 0)], [(0, 1, 2), (1, 0, 3)], [c, shade(c, 0.85)])
    return s


def roof(r):
    """A hanging roof; y = 0 is its rim. Its underside comes to a point over the crystal."""
    s = Shape()
    shape = [(0.03, -0.62), (0.5, -0.24), (0.98, -0.02), (1.06, 0.06), (1.0, 0.16), (0.72, 0.42), (0.46, 0.86), (0.25, 1.5), (0.1, 2.2), (0.01, 3.0)]
    lathe(s, (0, 0, 0), [(a * r, b * r) for a, b in shape], lambda i, k: (DARK, DARK, GOLD, GOLD)[i] if i < 4 else shade(INDIGO if (k + i) % 2 else VIOLET, 1.05 - 0.03 * i), 12)
    for k in range(4):
        one = Shape()
        horn(one, 0, [(0.02 * r, 1.0 * r, 0.3 * r), (0.2 * r, 1.22 * r, 0.24 * r), (0.62 * r, 1.3 * r, 0.05 * r)], 0.16 * r, GOLD, radius=0, turn=0)
        s.add(one, yaw=90 * k + 45)
    return s


def hoop(r, thick, studs=8, color=GOLD, flat=True, sides=36):
    """A gold ring with raised studs; flat lies level, otherwise it stands facing +Z."""
    s = Shape()

    def at(a, q, h):
        x, y = math.sin(a) * q, math.cos(a) * q
        return (x, h, y) if flat else (x, y, h)
    for k in range(sides):
        a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        s.hull([at(t, q, h) for t in (a, b) for q, h in ((r - thick * 0.5, 0), (r, thick * 0.6), (r + thick * 0.5, 0), (r, -thick * 0.6))], shade(color, 1 if k % 3 else 0.88))
    for k in range(studs):
        a, w = 2 * math.pi * k / studs, thick * 0.9 / r
        s.hull([at(a, r + thick * 1.7, 0), at(a, r - thick * 1.5, 0), at(a - w, r, thick), at(a + w, r, thick), at(a - w, r, -thick), at(a + w, r, -thick)], PALE)
    return s


# ---------------------------------------------------------------- gate, fort, bridges, stair
def arch(side, half=16, spring=20, peak=38, deep=9):
    """One half of a pointed arch between two towers, up to the parapet over it."""
    s = Shape()

    def curve(t):  # an ogee: up, over, then sweeping to a point
        return half * (1 - t) ** 0.62 * (1 - 0.18 * math.sin(math.pi * t)), spring + (peak - spring) * (0.62 * math.sin(t * math.pi / 2) + 0.38 * t ** 3)
    n = 8
    for k in range(n):
        (x0, y0), (x1, y1) = curve(k / n), curve((k + 1) / n)
        s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0, 47), (x1, 47)) for z in (-deep * 0.7, deep * 0.7)], tone(STONE, 0.05))
        d = np.array((y1 - y0, x0 - x1)) / math.hypot(y1 - y0, x0 - x1) * 2.6
        s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0 + d[0], y0 + d[1]), (x1 + d[0], y1 + d[1])) for z in (-deep, deep)], GOLD if k % 2 else PALE)
    # Pier and bracket that carry the arch into the tower beside it.
    s.hull([(side * x, y, z) for x in (15.6, 21) for y in (19.5, 47) for z in (-5.6, 5.6)], shade(STONE, 0.94))
    s.hull([(side * x, y, z * d) for x, y, d in ((15, 19.6, 6.6), (21, 19.6, 6.6), (15, 17.6, 6.6), (21, 17.6, 6.6), (21, 9, 2)) for z in (-1, 1)], PALE)
    s.box((side * 10, 48, 0), (20, 2.4, 17), PALE).box((side * 10, 49.6, 0), (20, 1, 18.6), GOLD)
    for k in range(3):
        x = side * (4 + k * 6)
        s.hull([(x + a, y, z) for a, y, z in ((-2, 50, 7), (2, 50, 7), (-2, 50, 9), (2, 50, 9), (-2, 54.5, 8.2), (2, 54.5, 8.2), (0, 58.5, 10.2))], INDIGO)
    return s


def curtain():
    """The barrier of light, drawn up into the arch. Down, it would reach the ground."""
    s = Shape()
    for k in range(-5, 6):
        x, low = k * 2.5, 23 + abs(k) * 0.2 + (1.6 if k % 2 else 0)
        top = 34.5 - abs(k) * 1.75
        if top > low + 0.6:
            s.hull([(x + a, y, z) for a, y, z in ((-0.55, top, 0), (0.55, top, 0), (0, top, 0.5), (0, top, -0.5), (0, low, 0))] + [(x + a, low + 2.4, 0) for a in (-0.7, 0.7)], LIGHT)
    return s


def rose(r):
    """The compass of Fate over a gate, facing +Z."""
    s = Shape().cylinder((0, 0, 0), r, 1.6, INDIGO, 16, pitch=90)
    s.add(star(r * 0.92, (GOLD, PALE), 8, 0.42, 0.8, flat=False), (0, 0, 1.6))
    return s.add(star(r * 0.62, (VIOLET, shade(VIOLET, 0.8)), 4, 0.3, 0.7, 45, flat=False), (0, 0, 2.2))


def fort_floor():
    s, top = Shape(), 0.6
    lathe(s, (0, 0, 0), [(33, -14), (32.4, -3), (34.4, -1.4), (34.4, 0), (32.6, top)], lambda i, k: (tone(DARK), tone(PALE, 0.03), GOLD, PALE)[i], 24)
    rings = ((0.02, 7), (7, 15), (15, 23.5), (23.5, 32))
    for n, (a, b) in enumerate(rings):  # flat paving in rings of uneven slabs
        count = (8, 12, 18, 24)[n]
        for k in range(count):
            t = [2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (a + 0.2, b - 0.2) for y in (top - 0.3, top + 0.12)], tone((VIOLET, PALE, STONE, STONE)[n], 0.07))
    return s


def fort_mark():
    """The compass laid into the fort's floor."""
    return star(20, (GOLD, shade(GOLD, 0.8)), 8, 0.36, 0.34)


def parapet(turn):
    """A curved breast wall for the fort, this many degrees long."""
    s, r, parts = Shape(), 30.6, max(2, round(turn / 15))
    for k in range(parts):
        u = (-1 + 2 * k / parts, -1 + 2 * (k + 1) / parts)
        bent(s, u, (0, 7), (-1.6, 1.6), tone(STONE, 0.07), r, turn, (0.2, 0.9))
        bent(s, u, (7, 8.4), (-1.9, 3), PALE, r, turn)
        bent(s, u, (3, 3.8), (1.4, 2.4), GOLD, r, turn)
        horn(s, sum(u) / 2, [(-6, 3.4, 2.4), (4, 3.4, 2.4), (10, 5.4, 2), (16, 6.4, 0.6)], 2.4, PALE, radius=r, turn=turn)
    return s


def tread(deep, wide=24):
    s = Shape()
    s.box((0, -0.5, 0), (wide - 2.4, 1, deep), SLAB)
    s.hull([(x, y, z) for x, y, z in ((-7, -1, -deep / 3), (7, -1, -deep / 3), (-7, -1, deep / 3), (7, -1, deep / 3), (-3, -2.6, 0), (3, -2.6, 0))], shade(SLAB, 0.72))
    for side in (-1, 1):
        s.box((side * (wide / 2 - 0.6), -0.4, 0), (1.3, 1.4, deep), GOLD)
    return s


def tread_light(deep, wide=24):
    s = Shape()
    for side in (-1, 1):
        s.box((side * (wide / 2 - 2.6), 0.05, 0), (0.7, 0.16, deep * 0.9), LIGHT)
    return s.box((0, 0.05, 0), (wide - 5.2, 0.16, 0.5), LIGHT)


def stair(run, rise, wide=34):
    """Rises towards -Z; y = 0 is its foot. A swept wall runs up each side."""
    s, count = Shape(), math.ceil(rise / 1.2)
    for k in range(count):
        z = run / 2 - (k + 0.5) * run / count
        s.box((0, (rise * (k + 1) / count - 14) / 2, z), (wide - 5, rise * (k + 1) / count + 14, run / count + 0.02), tone(PALE, 0.035))
    parts = 7
    for side in (-1, 1):
        for k in range(parts):
            a, b = k / parts, (k + 1) / parts
            line = [(run / 2 + 3 - (run + 3) * t, rise * t + 4.2 + 3 * math.sin(math.pi * t)) for t in (a, b)]
            s.hull([(side * x, y, z) for z, top in line for x, y in ((wide / 2 - 3, -14), (wide / 2 + 1.6, -14), (wide / 2 - 3, top), (wide / 2 + 0.4, top))], tone(STONE, 0.07))
            s.hull([(side * x, y + top, z) for z, top in line for x in (wide / 2 - 3.6, wide / 2 + 1) for y in (0, 1.3)], GOLD if k in (0, parts - 1) else PALE)
        one = Shape()
        horn(one, 0, [(-12, 3, 5), (2, 3.4, 4.6), (9, 5.4, 3.6), (15, 6, 2.4), (20, 4.8, 0.7)], 3.4, PALE, radius=0, turn=0)
        s.add(one, (side * (wide / 2 - 0.8), 0, run / 2 + 1))
    return s


def pier(high, wide=36):
    """Holds up the head of the grand stair where the bridge begins."""
    s = Shape()
    s.hull([(x * (wide / 2 + a), y, z * (6 + a)) for x in (-1, 1) for z in (-1, 1) for a, y in ((3.4, -high), (0, -7))], DARK)
    s.hull([(x * (wide / 2 + a), y, z * (6 + a)) for x in (-1, 1) for z in (-1, 1) for a, y in ((0, -7), (1.6, -2.4))], STONE)
    s.box((0, -1.7, 0), (wide + 4, 1.4, 16), GOLD).box((0, -0.5, 0), (wide + 3, 1, 15), PALE)
    return s


# ---------------------------------------------------------------- the set
def tower_kit(kit, name, radius, high, foot):
    """A tower with its lights, crystal, turning ring and hanging roof."""
    k = radius / 11
    kit.mesh(name, tower(radius, high, foot))
    kit.mesh(f"{name}_SLIT_GLOW", slits(radius, high), solid=False)
    kit.mesh(f"{name}_CORE_GLOW", crystal(3.6 * k, 15 * k), solid=False, effect="Glow")
    kit.mesh(f"{name}_RING", hoop(radius * 1.05, 1.1 * k), solid=False)
    kit.mesh(f"{name}_ROOF", roof(radius * 1.12), solid=False)
    kit.fit(name, f"{name}_SLIT_GLOW")
    kit.fit(name, f"{name}_CORE_GLOW", (0, high * 1.08, 0))
    kit.fit(name, f"{name}_RING", (0, high * 1.31, 0))
    kit.fit(name, f"{name}_ROOF", (0, high * 1.36, 0))


def main():
    kit = Set("city_wayhaven")
    kit.grade = th.inner  # castle and upper city share one scheme
    H, F, e = hill.HILL, hill.FORT, hill.ENTRY
    toward = (H - F) / np.hypot(*(H - F))
    put = lambda mesh, at, yaw, y: kit.place(mesh, at[0], at[1], yaw, y=y)  # noqa: E731

    kit.mesh("WC_WALL_WINDOW", wall(True))
    kit.mesh("WC_WALL_PLAIN", wall(False))
    kit.mesh("WC_WALL_LINE_GLOW", wall_light(), solid=False)
    kit.mesh("WC_WINDOW_GLOW", window_light(), solid=False)
    kit.mesh("WC_BANNER", banner(), solid=False, anim="Sway")
    for name in ("WC_WALL_WINDOW", "WC_WALL_PLAIN"):
        kit.fit(name, "WC_WALL_LINE_GLOW")
    kit.fit("WC_WALL_WINDOW", "WC_WINDOW_GLOW")
    kit.fit("WC_WALL_PLAIN", "WC_BANNER", (0, 19.4, 7.6), scale=0.75)
    tower_kit(kit, "WC_TOWER", 11, 64, 18)
    tower_kit(kit, "WC_GREAT_TOWER", 14, 136, 18)
    tower_kit(kit, "WC_GATE_TOWER", 10, 74, 18)
    tower_kit(kit, "WC_FORT_TOWER", 5.4, 38, 10)
    kit.mesh("WC_ARCH_LEFT", arch(-1))
    kit.mesh("WC_ARCH_RIGHT", arch(1))
    kit.mesh("WC_CURTAIN_GLOW", curtain(), solid=False, effect="Glow")
    kit.mesh("WC_ROSE", rose(7.5), solid=False)
    kit.mesh("WC_ROSE_RING", hoop(10.6, 1.1, 8, flat=False), solid=False, anim="Strike")
    kit.mesh("WC_FORT_FLOOR", fort_floor())
    kit.mesh("WC_FORT_MARK", fort_mark(), solid=False)
    kit.mesh("WC_FORT_CRYSTAL_GLOW", crystal(3.4, 15), solid=False, effect="Glow")
    kit.mesh("WC_FORT_RING", hoop(9, 0.9), solid=False)
    kit.mesh("WC_BRIDGE_RING", hoop(19, 1.7, 12, flat=False, sides=44), solid=False)

    # The outer wall, on whichever level it stands. It runs into the prow, into the gate's towers, and into the great tower at each end of a level.
    ends = [math.degrees(math.atan2(s, -u)) for kind, (s, u), y, _ in hill.TOWERS if kind == "GREAT" and y == hill.OUTER_Y and math.hypot(s, u) > R - 8]
    n = 0
    for start, count, y in ((0, 3, hill.OUTER_Y), (hill.FORT_AT + STEP, round((max(ends) - hill.FORT_AT) / STEP - 1), hill.OUTER_Y), (min(ends), round(-min(ends) / STEP), hill.OUTER_Y),
                            (max(ends) + (360 + min(ends) - max(ends)) % STEP / 2, int((360 + min(ends) - max(ends)) // STEP), hill.ROYAL_Y)):
        for k in range(count):
            angle = start + (k + 0.5) * STEP
            put("WC_WALL_WINDOW" if n % 2 else "WC_WALL_PLAIN", hill.spot(H, R, angle), face(out(angle)), y)
            n += 1
    for kind, at, y, scale in hill.TOWERS:
        if kind != "DRUM":
            p = hill.plan(at)
            kit.place("WC_TOWER" if kind == "CLAW" else "WC_GREAT_TOWER", *p, face(p - H), y=y, scale=scale)
    gate, way = hill.spot(H, R, hill.FORT_AT), out(hill.FORT_AT)
    along, yaw = np.array([way[1], -way[0]]), face(way)
    for side in (-1, 1):
        put("WC_GATE_TOWER", gate + along * side * 27, yaw + 45, hill.OUTER_Y)  # turned, so no lit slit is behind the arch
    for mesh in ("WC_ARCH_LEFT", "WC_ARCH_RIGHT", "WC_CURTAIN_GLOW"):
        put(mesh, gate, yaw, hill.OUTER_Y)
    put("WC_ROSE", gate + way * 8, yaw, hill.OUTER_Y + 58)
    put("WC_ROSE_RING", gate + way * 11.7, yaw, hill.OUTER_Y + 58)

    # The fort: two openings, a tower on each side of both, and breast walls between.
    put("WC_FORT_FLOOR", F, face(e), hill.FORT_Y)
    put("WC_FORT_MARK", F, face(e), hill.FORT_Y + 0.62)
    put("WC_FORT_CRYSTAL_GLOW", F, 0, hill.FORT_Y + 27)
    put("WC_FORT_RING", F, 0, hill.FORT_Y + 27)
    a, b = face(e), face(toward)
    open_ = 38  # degrees each side of an opening: its tower stands there
    spans = []
    for start, end in ((a, b), (b, a)):
        turn = (end - start) % 360 - 2 * (open_ + 8)
        if turn > 12:
            spans.append((start + open_ + 8 + turn / 2, turn))
    for k, (middle, turn) in enumerate(spans):
        name = f"WC_FORT_PARAPET_{'AB'[k]}"
        kit.mesh(name, parapet(turn))
        t = math.radians(middle)
        put(name, F + 30.6 * np.array([math.sin(t), math.cos(t)]), middle, hill.FORT_Y)
    for way_out in (a, b):
        for side in (-1, 1):
            t = math.radians(way_out + side * open_)
            put("WC_FORT_TOWER", F + 28.5 * np.array([math.sin(t), math.cos(t)]), way_out, hill.FORT_Y)

    # Bridges: slabs that hang in the air, each a step above the last.
    def bridge(name, start, end, low, high, step):
        count, long = math.ceil((high - low) / step), float(np.hypot(*(end - start)))
        deep = long / count - 0.35
        kit.mesh(name, tread(deep))
        kit.mesh(f"{name}_GLOW", tread_light(deep), solid=False)
        kit.fit(name, f"{name}_GLOW")
        for k in range(count):
            put(name, start + (end - start) * (k + 0.5) / count, face(start - end), low + (high - low) * (k + 1) / count)
    head = hill.FORT_Y - 5
    bridge("WC_BRIDGE_LOW", F + e * 71, F + e * 34, head, hill.FORT_Y + 0.6, 1.2)
    bridge("WC_BRIDGE_HIGH", F + toward * 34, hill.spot(H, 221, hill.FORT_AT), hill.FORT_Y + 0.6, hill.OUTER_Y, 1.2)
    put("WC_BRIDGE_RING", F + e * 53, face(e), head + 8)
    foot, top = hill.STAIR, F + e * 86
    low = ground(*foot)
    kit.mesh("WC_GRAND_STAIR", stair(float(np.hypot(*(foot - top))), head - low))
    put("WC_GRAND_STAIR", (foot + top) / 2, face(e), low)
    kit.mesh("WC_LAMP_GLOW", crystal(1.5, 6), solid=False, effect="Lamp")
    for side in (-1, 1):
        put("WC_LAMP_GLOW", foot + e * 5.5 + np.array([e[1], -e[0]]) * side * 16.2, 0, low + 24)
    kit.mesh("WC_PIER", pier(head - hill.BED + 4))
    put("WC_PIER", F + e * 78.5, face(e), head)
    kit.free(*kit.meshes)  # all of it stands at the height castle_hill.py gives

    x, z = F
    g = hill.spot(H, 300, 12)
    s = F + e * 190 - toward * 60
    kit.view("fort", (s[0], hill.FORT_Y + 34, s[1]), (gate[0], hill.OUTER_Y + 12, gate[1]))
    s = foot + e * 26 - toward * 6
    kit.view("stair", (s[0], low + 8, s[1]), (x, hill.FORT_Y + 18, z))
    s = F + e * 20 - toward * 6
    kit.view("gate", (s[0], hill.FORT_Y + 7, s[1]), (gate[0], hill.OUTER_Y + 26, gate[1]))
    s = gate + toward * 45 + along * 30
    kit.view("inside", (s[0], hill.OUTER_Y + 7, s[1]), (gate[0], hill.OUTER_Y + 26, gate[1]))
    s = hill.spot(H, 330, -8)
    w = hill.spot(H, R, -26)
    kit.view("wall", (s[0], 285, s[1]), (w[0], hill.OUTER_Y + 22, w[1]))
    kit.view("whole", (g[0] - 330, 470, g[1] - 330), (H[0], 320, H[1]))
    kit.finish()


if __name__ == "__main__":
    main()
