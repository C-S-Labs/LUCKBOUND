"""Cinder Quay's works: the Great forge, the basalt wall that faces the volcano, the magma pipes over the working streets and the casting square.

Two forces belong to this town (docs/ART_DIRECTION.md, "Towns and cities"). Magma runs through pipes and caged machines: it glows wherever a casing
is open. And basalt grows where it is told: every wall, horn and lamp here is a bundle of six-sided columns that was bent while it grew, never masonry.

Every place comes from continent/cinder_quay.json and the roads in continent/places.json, so a new plan only needs a new run. Walls, claws and
buildings face +Z; local Y = 0 is a wall's highest ground, a claw's road and the forge's floor.
"""
import itertools, json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import fittings as F
from prop_tools import ROOT, Set, Shape, ground, turn
from build_land import paving  # noqa: E402
from city_wayhaven import face, lathe, shade
from city_wayhaven_trades import courses, disc, plate, slab, tier
from palettes import TOWNS, WARM
from city_cinder_quay_houses import hoist, ladle, lane_ground, lane_point, lanes, tub

BESIDE = 14  # further from the road than this, nothing wide may stand on the paving
T = TOWNS["cinder_quay"]
PALE, FOOT, STONE, METAL, DEEP, WOOD, LIGHT = (T[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
ASH, RUST, BONE, PLUM = T["WALLS"]
SOOT, VERDE, OXIDE, UMBER = T["ROOFS"]
FLAME = T["ACCENT"][0]
METAL = shade(METAL, 0.72)  # brass that has stood in soot: the full colour outshone the seams
CROWD = 34  # the middle of the square stays open this far out
PIPE_UP, REACH = 27, 23.1  # the middle of a pipe over the road, and how far a claw reaches to hold it there
HEART_UP, HEART_FROM = 48, 41.5  # the heart over the square, and how far from its middle the horns stand
WALL_FOOT, WALK, RISE = 29, 22, 1.15  # RISE: the most the wall walk may step between two pieces
HALL, DOOR, DOOR_HIGH, CEILING = 25, 10, 22, 34  # half the hall's width, half the doorway, and heights inside the forge
CAGE = 11.2  # the heart's cage turns inside this radius; the pipes stop at it
BOWL = 92  # the crucible's middle above the forge's floor
GALLERY = 14
PATH = 2.01  # how wide the footprints' path is kept clear
IRON, STEEL = 0x4A4448, 0x77777C
rng = np.random.default_rng(77)


def tone(color, spread=0.07):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def way(yaw):
    a = math.radians(yaw)
    return np.array([math.sin(a), math.cos(a)])


# ---------------------------------------------------------------- grown basalt
def column(s, x, z, r, y0, y1, color, lean=(0, 0), knee=None, slant=0.25, cut=True):
    """One six-sided column. Above the knee it leans; its broken top slants. Its foot is always buried, so it has no underside."""
    a0, c, tip = rng.uniform(0, 1.05), tone(color, 0.13), rng.uniform(-slant, slant, 2) * r
    rings = [(y0, x, z, r)] + ([(knee, x, z, r)] if knee is not None else [])
    top = (x + lean[0], z + lean[1])
    rings += [(y1 - r * 0.45, *top, r), (y1, *top, r * 0.7)] if cut else [(y1, *top, r)]
    pts, faces, cols, n = [], [], [], len(rings)
    for i, (y, cx, cz, q) in enumerate(rings):
        for k in range(6):
            a = a0 + math.pi * k / 3
            dx, dz = math.sin(a) * q, math.cos(a) * q
            pts.append((cx + dx, y + ((dx * tip[0] + dz * tip[1]) / r if i >= n - 2 + (not cut) else 0), cz + dz))
    for i in range(n - 1):
        for k in range(6):
            a, b = i * 6 + k, i * 6 + (k + 1) % 6
            faces.append((a, b, b + 6, a + 6))
            cols.append(shade(c, 1.3) if cut and i == n - 2 else shade(c, (1, 0.9, 1.08)[k % 3]))
    return s.poly(pts, [*faces, tuple((n - 1) * 6 + k for k in range(6))], [*cols, shade(c, 1.18)])


def spline(points, n):
    """A smooth line through the points, whatever each holds, as n + 1 rows."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(points) - 1, n + 1):
        i = min(int(t), len(points) - 2)
        u, (a, b, c, d) = t - i, p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def frames(path, first=(1, 0, 0)):
    """Two directions across the line at each of its points, turned along with it."""
    path = np.array(path, float)
    ahead = np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side, out = np.array(first, float), []
    if abs(side @ ahead[0]) > 0.97:  # the line starts along that very direction
        side = np.roll(side, 1)
    for t in ahead:
        side = side - t * (side @ t)
        side /= np.linalg.norm(side)
        out.append((side, np.cross(t, side)))
    return out


def tube(s, path, radii, color, sides=6, first=(1, 0, 0), start=0.0):
    """A closed skin along a line; a radius may be a pair, for a flat section. color: one, or a function of (ring, side)."""
    path, across = np.array(path, float), frames(path, first)
    radii = [r if isinstance(r, tuple) else (r, r) for r in radii]
    pts = [p + r[0] * math.cos(a) * u + r[1] * math.sin(a) * v for p, r, (u, v) in zip(path, radii, across) for a in (start + 2 * math.pi * k / sides for k in range(sides))]
    pick, n, faces, cols = color if callable(color) else (lambda i, k: color), len(path), [], []
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
            cols.append(pick(i, k))
    faces += [tuple(range(sides))[::-1], tuple((n - 1) * sides + k for k in range(sides))]
    return s.poly(pts, faces, [*cols, pick(0, 0), pick(n - 2, 0)])


def bundle(s, spine, n, ring, color, first=(1, 0, 0), tip=PALE, sharp=True):
    """A horn grown from several columns that follow one bent spine and stop one after another. spine rows are x, y, z, width.
    ring rows are (angle, how far out, thickness, where it stops), all measured in the spine's width there; the middle one goes on to a point."""
    line = spline(spine, n)
    across = frames(line[:, :3], first)
    for angle, far, thick, stop in [(0, 0, 0.62, 1.0), *ring]:
        last, a = max(2, round(stop * n)), math.radians(angle)
        path = [line[i, :3] + line[i, 3] * far * (math.cos(a) * across[i][0] + math.sin(a) * across[i][1]) for i in range(last + 1)]
        radii = [line[i, 3] * thick * (1 if i % 2 else 0.93) for i in range(last + 1)]
        c = tone(color, 0.1)
        shades = [shade(c, rng.uniform(0.9, 1.1) * (1 + 0.3 * i / n)) for i in range(n)]
        if stop == 1.0:
            radii[-1] = 0.05 if sharp else radii[-1]
            shades[-1] = tip
            if sharp:
                shades[-2] = shade(tip, 0.82)
        else:
            step = path[-1] - path[-2]
            path.append(path[-1] + step / np.linalg.norm(step) * radii[-1] * 0.5)
            radii.append(radii[-1] * 0.55)
            shades = [*shades[:last], shade(shades[last - 1], 1.35)]
        tube(s, path, radii, lambda i, k, m=shades: shade(m[i], (1, 0.9, 1.06)[k % 3]), 6, first)
    return s


def vein(s, spine, n, angle, far, thick, start, stop, first=(1, 0, 0), color=LIGHT):
    """Magma showing in the joint between two columns of a bundle."""
    line = spline(spine, n)
    across, a = frames(line[:, :3], first), math.radians(angle)
    rows = range(round(start * n), round(stop * n) + 1)
    path = [line[i, :3] + line[i, 3] * far * (math.cos(a) * across[i][0] + math.sin(a) * across[i][1]) for i in rows]
    return tube(s, path, [0.08, *[line[i, 3] * thick for i in rows][1:-1], 0.08], color, 4, first)


def band(s, at, axis, r, wide, color=METAL, sides=12):
    """A metal collar round something round."""
    at, axis = np.array(at, float), np.array(axis, float) / np.linalg.norm(axis)
    path = [at + axis * wide * k for k in (-0.5, -0.3, 0.3, 0.5)]
    return tube(s, path, [r * 0.94, r * 1.08, r * 1.08, r * 0.94], lambda i, k: shade(color, (0.86, 1.08, 0.94)[i]), sides, (1, 0, 0) if abs(axis[0]) < 0.9 else (0, 1, 0))


# ---------------------------------------------------------------- the wall that faces the volcano
def wall(half, bend, crown, prow):
    """One fan of columns. The walk behind it is level right across, so that it runs on from piece to piece. bend: how much wider a piece is
    for every stud further out, because the wall stands on a curve."""
    s = Shape()

    def across(rows, color):
        s.hull([(x * (half + q * bend), y, q) for x in (-1, 1) for y, a, b in rows for q in (a, b)], color)
    across(((-WALL_FOOT, -10.6, 8.6), (2, -8.7, 6.4)), FOOT)
    across(((2, -8.4, 6.2), (WALK - 0.9, -7.8, 4)), shade(STONE, 0.8))
    slab(s, (-half, half), (WALK - 0.9, WALK), (-8.8, 3.4), shade(UMBER, 1.15))
    slab(s, (-half, half), (WALK - 0.7, WALK + 0.1), (-9.3, -8.7), METAL)
    count = round(2 * half / 3.75)
    xs = [-half + (k + 0.5) * 2 * half / count for k in range(count)]
    for k, x in enumerate(xs):
        u = x / half
        fan = math.cos(u * 1.35)  # tallest in the middle, low at the joints
        column(s, x, -8.2 - rng.uniform(0, 0.8), 1.9, -WALL_FOOT, 6 + 9 * abs(u) + rng.uniform(0, 4), STONE, cut=False)
        column(s, x + 0.6, 4.6 + rng.uniform(-0.3, 0.6), 2.2, -WALL_FOOT, 10 + 10 * fan + rng.uniform(-2, 2), (ASH, RUST, STONE, PLUM)[(k + prow) % 4], (u * 2.6, 4))
        column(s, x, 3 + rng.uniform(-0.3, 0.4), 2.2, 14, WALK + 3.6 + (crown - WALK - 3.6) * fan ** 1.5 + rng.uniform(-1.5, 1.5) * fan, (STONE, ASH, UMBER)[(k + 1) % 3], (u * 4.6, 3 + 6.5 * fan))
        if k % 2:
            column(s, x, 9.2, 1.8, -WALL_FOOT, -2.5 + rng.uniform(0, 1.6), SOOT, cut=False)
    # The gutter: what comes down the mountain is taken along the wall instead of through it.
    across(((-7, 8, 9.4), (-1.6, 7.6, 14.4), (-0.4, 7.6, 14.4)), SOOT)
    across(((-0.5, 12.6, 14.8), (3.2, 13.6, 15.2)), ASH)
    across(((3.2, 13.4, 15.5), (3.8, 13.4, 15.5)), METAL)
    if prow:  # a plough that parts a flow before it reaches the gutter
        for side in (-1, 1):
            s.hull([(side * x, y, q) for x, y, q in ((0, -WALL_FOOT, 25), (0, 11, 20.5), (0, -WALL_FOOT, 12), (0, 6, 12), (9.6, -WALL_FOOT, 13), (8, 1.8, 15.4))], tone(PLUM if side > 0 else ASH))
        tusk = [(0, -10, 14, 4.4), (0, 4, 15.6, 4.2), (0, 17, 19, 3.6), (0, 28, 26, 2.8), (0, 37, 32.5, 1.8), (0, 46, 34, 0.5)]
        bundle(s, tusk, 6, [(0, 0.78, 0.46, 0.5), (90, 0.78, 0.46, 0.62), (180, 0.78, 0.46, 0.4), (270, 0.78, 0.46, 0.75)], STONE)
        band(s, (0, 15.6, 18.6), (0, 0.93, 0.37), 5.2, 2)
    return s


def wall_light(half, bend):
    s = Shape()
    s.hull([(x * (half + q * bend), y, q) for x in (-1, 1) for y, a, b in ((-0.5, 7.8, 12.9), (1.5, 7.6, 13.2)) for q in (a, b)], LIGHT)
    for x, y, h in ((-half * 0.7, 9, 7), (-half * 0.2, 13, 10), (half * 0.28, 11, 8), (half * 0.78, 8, 6)):  # seams that climb out of the gutter
        s.hull([(x + a + b * 0.06, y + b, 9 + b * 0.02 + c) for a, b, c in ((-0.7, 0, 0), (0.7, 0, 0), (0, h, -1), (0, -h, 0), (0, 0, 0.6), (0, 0, -2))], shade(LIGHT, 0.9))
    return s


def wall_stair():
    """Climbs from inside the town straight up to the walk; y = 0 as for the wall, z = 0 the edge of its walk. Its foot runs into the ground."""
    s, rise, run = Shape(), 1.1, 1.9
    count = round(WALK / rise) + 6
    for k in range(count):
        y = WALK - rise * (k + 1)
        slab(s, (-5, 5), (-WALL_FOOT, y), (-run * (k + 1), -run * k - 0.01), tone(UMBER if k % 2 else ASH, 0.05))
        slab(s, (-5.05, 5.05), (y - 0.3, y + 0.05), (-run * (k + 1) - 0.12, -run * (k + 1) + 0.2), METAL)
    for side in (-1, 1):
        for k in range(9):
            z = -2 - k * 4.8
            column(s, side * (6.7 + 0.4 * (k % 2)), z, 2.5, -WALL_FOOT, WALK + 2.8 + z * rise / run + rng.uniform(-0.6, 1.6), (STONE, RUST, ASH)[k % 3], cut=False)
    return s


# ---------------------------------------------------------------- the Great forge
def forge_foot(deep):
    """The rock the forge grew out of. The land falls away behind it, so its sides are seen there; slag leaves through two spouts."""
    s = Shape()
    s.hull([(x * w, y, z * d) for x in (-1, 1) for z in (-1, 1) for y, w, d in ((-deep, 33.4, 33.4), (-1.3, 31.6, 32.4))], FOOT)
    for side in range(3):  # not at the front, where it lies in the ground
        one = Shape()
        for k in range(13):
            x = -30 + k * 5
            if side == 1 and abs(abs(x) - 15) < 3:
                continue
            column(one, x, 31.6 + rng.uniform(-0.4, 0.5), 2.8, -deep, -3.5 - rng.uniform(0, 7) - 5 * abs(math.sin(k * 1.3)), (STONE, SOOT, ASH, RUST)[k % 4])
        s.add(one, yaw=90 + side * 90)
    for x in (-15, 15):
        s.hull([(x + a, y, z) for a in (-2.8, 2.8) for y, z in ((-4, -30), (-9.5, -30), (-7.6, -36.2), (-9.5, -36.2))], METAL)
        for a in (-2.7, 2.7):
            s.hull([(x + a + b, y, z) for b in (-0.5, 0.5) for y, z in ((-2.6, -30), (-8, -30), (-5.6, -36.6), (-8, -36.6))], SOOT)
    return s


def forge_floor():
    s = Shape()
    slab(s, (-28.4, 28.4), (-1.4, -0.3), (-30.4, 32.2), SOOT)
    slab(s, (-10.8, 10.8), (-0.4, 0.06), (26.9, 32), UMBER)
    for i in range(7):  # worn slabs, no two of one shade
        for j in range(8):
            x, z = -24.4 + i * 7 + 3.4, -26.6 + j * 6.7 + 3.3
            slab(s, (x - 3.4, x + 3.4), (-0.4, 0), (z - 3.25, z + 3.25), tone(shade(ASH, 0.8), 0.1))
    return s


def forge_side():
    """The same turned about, so it serves both sides. +X is outside; the middle is left low for the great horn."""
    s = Shape()
    slab(s, (-1.6, 1.6), (0.02, CEILING + 0.5), (-30.8, 30.8), DEEP)
    one = Shape()
    courses(one, (-27, 27), (2.6, 30.4), 1.6, 4.6, 8, BONE, 0.16, 0.5, lambda x, y: abs(abs(x) - 13.5) < 3.4 and 7 < y < 28)
    s.add(one, yaw=-90)
    slab(s, (-2.3, -1.5), (0.02, 2.4), (-26.9, 26.9), METAL)
    slab(s, (-2.5, -1.5), (30.6, 31.6), (-26.9, 26.9), METAL)
    for z in (-13.5, 13.5):  # a sill, a head and one bar for each of the tall windows
        for y, w in ((7.6, 3.1), (27.2, 2.6)):
            slab(s, (-2.6, -1.5), (y - 0.5, y + 0.5), (z - w, z + w), METAL)
        slab(s, (-2.75, -1.5), (8, 27), (z - 0.25, z + 0.25), SOOT)
    for z in (-20.5, -6.6, 6.6, 20.5):
        s.hull([(x, y, z + a * w) for a in (-1, 1) for x, y, w in ((-1.5, 0.05, 1.4), (-3.2, 0.05, 1.2), (-1.5, CEILING, 1.4), (-4.6, CEILING, 1.2), (-2.4, 20, 1))], SOOT)
    for k in range(14):
        z = -28.4 + k * 4.37
        u = abs(z) / 29
        if u > 0.24:
            column(s, 3.3, z, 2.45, -13, 27 + 15 * u ** 2 + rng.uniform(-2, 4), (STONE, ASH, RUST, PLUM)[k % 4], (1 + 4 * u, z * 0.07), 8)
        if k % 2 and u > 0.3:
            column(s, 5.6, z + 2, 2.1, -13, 9 + 8 * u + rng.uniform(-3, 3), (SOOT, UMBER, STONE)[k % 3], (0.4, 0))
    return s


def forge_back():
    s = Shape()
    slab(s, (-25.2, 25.2), (0.02, CEILING + 0.45), (-30.6, -27.6), DEEP)
    courses(s, (-25, 25), (2.6, 30.4), -27.6, 4.6, 8, BONE, 0.16, 0.5)
    slab(s, (-25, 25), (0.02, 2.4), (-27.8, -26.8), METAL)
    for k in range(13):
        x = -26 + k * 4.33
        column(s, x, -31.9, 2.4, -13, 38 + 9 * math.cos(x / 9) + rng.uniform(-3, 3), (STONE, RUST, ASH, PLUM)[k % 4], (x * 0.08, -2.6), 10)
    return s


def forge_jamb(side):
    """Beside the doorway: columns fanned away from it, and the horn that frames it."""
    s = Shape()
    slab(s, sorted((side * DOOR, side * 25.3)), (0.02, CEILING + 0.4), (27.5, 30.5), DEEP)
    one = Shape()  # the face seen from the hall
    courses(one, (-24.6, -DOOR - 0.6), (2.6, 30.4), 0, 4.6, 3, BONE, 0.16, 0.45) if side > 0 else courses(one, (DOOR + 0.6, 24.6), (2.6, 30.4), 0, 4.6, 3, BONE, 0.16, 0.45)
    s.add(one, (0, 0, 27.5), 180)
    for k in range(5):
        x, u = 13.6 + k * 3.6, k / 4
        column(s, side * x, 31.2, 2.2, -4, 27 + 18 * u + rng.uniform(-1.5, 1.5), (ASH, RUST, STONE, ASH, RUST)[k], (side * (1 + 4.5 * u), 1.6 + 1.4 * u), 6)
        if k % 2 == 0:
            column(s, side * (x + 1.6), 33.4, 1.8, -5, 7 + 9 * u + rng.uniform(-1, 2), (UMBER, STONE, ASH)[k // 2], (side * 0.4, 0.3), cut=False)
    bundle(s, [(side * 12.2, -5, 32, 2.2), (side * 11.8, 8, 32.4, 2.1), (side * 12, 20, 32.6, 1.9), (side * 9.4, 28, 33.6, 1.7), (side * 4.4, 33, 35.4, 1.2), (side * 1.6, 38, 38, 0.5)], 10,
           [(0, 0.75, 0.5, 0.62), (180, 0.75, 0.5, 0.5)], SOOT)
    for y in (6, 17):
        band(s, (side * 11.9, y, 32.4), (0, 1, 0), 3, 1.1)
    swept(s, [(side * 14, 19.6, 33.4, 0.5), (side * 14.6, 21.8, 36, 0.45), (side * 14.8, 21.4, 38.6, 0.4), (side * 14.8, 20.4, 39.4, 0.15)], 8, METAL, 8)  # a lantern each side of the door
    for k in range(4):
        s.beam((side * 14.8, 21 - k * 0.8, 38.8), (side * 14.8, 20.3 - k * 0.8, 38.8), 0.5 if k % 2 else 0.28, SOOT, 6)
    for y, q in ((17.4, 1.7), (12.4, 1.2)):
        lathe(s, (side * 14.8, y, 38.8), [(q, 0), (q * 1.1, 0.3), (q * 0.35, 1)], METAL, 12)
    for k in range(6):
        a = math.pi * k / 3
        swept(s, [(side * 14.8 + math.sin(a) * q, y, 38.8 + math.cos(a) * q, 0.16) for q, y in ((1.5, 17.5), (2, 15.4), (1.1, 12.7))], 3, METAL, 6)
    return s


def forge_lintel():
    s = Shape()
    slab(s, (-DOOR - 0.3, DOOR + 0.3), (DOOR_HIGH, CEILING + 0.35), (27.3, 30.8), UMBER)
    slab(s, (-DOOR - 0.5, DOOR + 0.5), (DOOR_HIGH - 0.4, DOOR_HIGH + 1), (27, 31.4), METAL)
    for k in range(6):  # columns that hang
        x = -7.5 + k * 3
        s.add(Shape().cylinder((0, 0, 0), 1.3, 6.4 + 1.6 * (k % 2), tone((STONE, ASH)[k % 2]), 6, 1.5), (x, 24.4 + 0.5 * abs(k - 2.5), 31.6))
    # The sign: a pouring crucible between two horns, over the head of anyone who comes in.
    plate(s, disc(4.4, (0, 30.4)), (31, 34), DEEP)
    for a, b in itertools.pairwise(disc(4.7, (0, 30.4)) + disc(4.7, (0, 30.4))[:1]):
        s.beam((*a, 34), (*b, 34), 0.9, METAL)
    plate(s, [(-2.6, 32), (2.6, 32), (1.7, 28.9), (-1.7, 28.9)], (34, 34.7), METAL)
    for side in (-1, 1):
        plate(s, [(side * 2.8, 29.6), (side * 3.7, 30.4), (side * 3.2, 33.6)], (34, 34.8), PALE)
    # The mouth the great pipe leaves by.
    tube(s, [(0, 41.5, 22), (0, 41.5, 33), (0, 41.5, 34.4)], [4.6, 4.6, 3.8], SOOT, 10)
    band(s, (0, 41.5, 33), (0, 0, 1), 4.8, 2, METAL, 10)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y in ((0.5, 34.2), (5.6, 34.2), (4.4, 42)) for z in (27.6, 32.4)], UMBER)
    return s


def forge_roof():
    s = Shape()
    slab(s, (-28.3, 28.3), (CEILING + 0.6, CEILING + 1.9), (-30, 30.2), SOOT)
    for k in range(7):
        z = -24 + k * 8
        slab(s, (-25.2, 25.2), (CEILING - 1, CEILING + 0.7), (z - 0.8, z + 0.8), METAL if k == 3 else UMBER)
    lathe(s, (0, 0, 0), [(6.2, CEILING - 1.9), (6.8, CEILING - 1.2), (6.8, CEILING + 0.7)], METAL, 12)
    tier(s, (28, 28, 29.6, -29.4), (17, 17, 18, -18), 35.9, 43.5, (SOOT, UMBER, SOOT, UMBER), 8)
    slab(s, (-17.6, 17.6), (43.4, 44.6), (-18.6, 18.6), METAL)
    tier(s, (16.6, 16.6, 17.6, -17.6), (8, 8, 8, -8), 44.6, 54, (shade(VERDE, 0.7), SOOT, UMBER), 5)
    lathe(s, (0, 0, 0), [(8, 53), (10.4, 54.6), (10.8, 57), (8.8, 59.4), (6, 59.6), (5, 55)], lambda i, k: (SOOT, METAL, UMBER, METAL, SOOT)[i], 12)
    return s


GREAT = [(30, -14, 0, 8.4), (31, 4, 0, 8), (36, 30, 0, 7), (41.5, 60, 0, 6), (42, 88, 0, 5.2), (36, 114, 0, 4.3), (25, 138, 0, 3), (11, 160, 0, 0.8)]


def forge_horn():
    """One of the two that hold the crucible. Turned about, it serves the other side."""
    s = Shape()
    bundle(s, GREAT, 16, [(0, 0.78, 0.46, 0.5), (60, 0.8, 0.44, 0.76), (120, 0.78, 0.46, 0.66), (240, 0.8, 0.44, 0.7), (300, 0.78, 0.46, 0.84)], STONE)  # none on the hall's side
    for at, n in ((0.2, 9.8), (0.47, 8), (0.655, 6.4)):
        line = spline(GREAT, 60)
        i = round(at * 60)
        band(s, line[i, :3], line[i + 1, :3] - line[i - 1, :3], n, 2.6)
    # The arm that takes the crucible's axle.
    for z in (-1, 1):
        s.hull([(x, y, z * w) for x, y, w in ((40, BOWL - 9, 2.4), (40, BOWL + 7, 2.4), (24.4, BOWL + 2.6, 2.6), (24.4, BOWL - 2.6, 2.6), (24.4, BOWL + 2.6, 4), (24.4, BOWL - 2.6, 4), (36, BOWL + 6, 4.6), (36, BOWL - 6, 4.6))], SOOT)
    tube(s, [(23.6, BOWL, 0), (27.6, BOWL, 0)], [4.6, 4.6], METAL, 8, (0, 1, 0))
    for a in range(5):  # spines on its back
        line = spline(GREAT, 60)[18 + a * 7]
        s.hull([(line[0] + line[3] * 0.7 + x, line[1] + y, z) for x, y, z in ((0, -3, -1), (0, -3, 1), (0, 3, -1), (0, 3, 1), (6.5 - a * 0.7, 6.5, 0))], tone(PALE))
    return s


def crucible():
    """y = 0 is its axle."""
    s = Shape()
    rings = [(3, -24), (5.4, -22.6), (10, -20), (15.4, -12), (18.4, -2), (19, 5), (21.4, 8), (21.8, 11.6), (19, 12.6), (17.6, 9), (17, 6)]
    lathe(s, (0, 0, 0), rings, lambda i, k: (METAL, SOOT, tone(UMBER), tone(SOOT, 0.1), tone(SOOT, 0.1), METAL, tone(UMBER), METAL, SOOT, DEEP)[i], 24)
    for k in range(8):
        one = Shape()
        for (y0, q0), (y1, q1) in itertools.pairwise(((-21, 10), (-11, 16.8), (-1, 19.6), (7, 21.6), (13.6, 23.4), (19 + 3 * (k % 2), 21.4))):
            w0, w1 = (1.3 if y < 13 else 1 if y < 15 else 0.2 for y in (y0, y1))
            one.hull([(x * w, y, q + d) for x in (-1, 1) for y, q, w in ((y0, q0, w0), (y1, q1, w1)) for d in (-1.6, 0.5)], SOOT if y1 > 14 else tone(METAL if k % 2 else UMBER))
        s.add(one, yaw=k * 45 + 22.5)
    for side in (-1, 1):
        tube(s, [(side * 17, 0, 0), (side * 23.8, 0, 0)], [3.4, 3.4], ASH, 8, (0, 1, 0))
        # A pouring lip over the front and one over the back.
        s.hull([(x, y, side * z) for x, y, z in ((-4.4, 7, 19), (4.4, 7, 19), (-4.8, 12.8, 19), (4.8, 12.8, 19), (-2.6, 13.6, 27), (2.6, 13.6, 27), (0, 9.4, 25.6))], UMBER)
    for y, r in ((-16.5, 12.9), (-6.6, 17.8)):
        lathe(s, (0, y, 0), [(r - 0.5, -1), (r + 0.6, -0.7), (r + 0.8, 0.7), (r - 0.3, 1)], METAL, 24)
        for k in range(16):  # rivets
            a = 2 * math.pi * (k + 0.5) / 16
            stud(s, (math.sin(a) * (r + 0.7), y, math.cos(a) * (r + 0.7)), 0.62)
    return s


def crucible_light():
    s = Shape()
    lathe(s, (0, 0, 0), [(17.2, 7), (17.4, 9.6), (9, 11), (0.1, 10.4)], lambda i, k: shade(LIGHT, (1, 0.86, 1.1)[(i + k) % 3]), 20)
    for k in range(8):  # cracks between the ribs
        one = Shape()
        for y, q, t in ((-12, 15.5, 3.6), (1.2, 18.9, 5)):
            one.hull([(a, y + b, q + b * 0.3 * (y < -5) + c) for a, b, c in ((-1.7, 0, -0.2), (1.7, 0, -0.2), (0, t, 0), (0, -t, 0), (0, 0, 0.9), (0, 0, -1.4))], LIGHT)
        s.add(one, yaw=k * 45)
    for side in (-1, 1):  # it brims over both lips
        for (y0, z0, w0), (y1, z1, w1) in itertools.pairwise(((13, 18, 1.9), (14.3, 26.6, 1.8), (9, 27.9, 1.4), (-1, 28.2, 1), (-9, 28.2, 0.3))):
            s.hull([(x * w, y + b, side * (z + c)) for x in (-1, 1) for y, z, w in ((y0, z0, w0), (y1, z1, w1)) for b, c in ((-0.35, -0.35), (0.35, 0.35))], shade(LIGHT, 1.05))
    for k in range(5):  # tongues over the brim
        a, r = k * 1.26, 9 + 3 * (k % 2)
        x, z, t = math.sin(a) * r, math.cos(a) * r, 8 + 3 * (k % 3)
        s.hull([(x - 2, 9.6, z), (x + 2, 9.6, z), (x, 9.6, z - 2), (x, 9.6, z + 2), (x * 0.8, 9.6 + t, z * 0.8), (x + 1.4, 12.6, z + 1.2)], shade(LIGHT, 0.9 if k % 2 else 1.1))
    return s


def heart_pour():
    """What runs from the crucible down through the roof into the basin, and the pool there."""
    s = Shape()
    ys = [BOWL - 23.5, 60, 50, CEILING, 26, 18, 10, 5, 1.6]
    tube(s, [(math.sin(y * 0.33) * 0.4, y, math.cos(y * 0.33) * 0.4) for y in ys], [2.2, 1.9, 2, 1.8, 1.6, 1.7, 1.9, 2.6, 4.6], lambda i, k: shade(LIGHT, (1, 0.84, 1.1, 0.92)[(i + k) % 4]), 12)
    lathe(s, (0, 0, 0), [(8.2, 1), (8.2, 1.9), (4.4, 2.3), (0.1, 2.4)], lambda i, k: shade(LIGHT, (0.86, 1, 1.1)[(i + k) % 3]), 12)
    return s


def basin():
    s = Shape()
    lathe(s, (0, 0, 0), [(11.4, 0.05), (11.6, 1.1), (10.6, 1.4), (10.2, 3.4), (8.6, 3.4), (8.3, 0.6)], lambda i, k: (METAL, METAL, tone(STONE), ASH, SOOT)[i], 24)
    for k in range(6):  # stone fingers that hold the pour in its place
        one = Shape()
        bundle(one, [(0, 0, 9.8, 1.4), (0, 5, 10.8, 1.3), (0, 10, 10, 1), (0, 14.4, 6.6, 0.4)], 5, [(90, 0.7, 0.45, 0.6)], SOOT)
        s.add(one, yaw=60 * k + 30)
    return s


def chimney():
    """y = 0 is the forge's floor. Below, its stove opens into the hall towards +Z."""
    s = Shape()
    lathe(s, (0, 0, 0), [(5.2, 0.02), (5.2, 12), (4.8, 13), (4.6, 36)], lambda i, k: tone((STONE, ASH, SOOT)[k % 3]), 14)
    slab(s, (-2.9, 2.9), (0.05, 8.6), (3, 5.6), SOOT)
    for a in (-2.6, 2.6):
        slab(s, (a - 0.6, a + 0.6), (0.05, 9.2), (3, 6.2), METAL)
    s.hull([(x, y, z) for x, y in ((-3.4, 8.8), (3.4, 8.8), (-2, 11.2), (2, 11.2)) for z in (3, 6.5)], METAL)
    shaft = [(4.6, 35), (4.3, 60), (4, 84), (4.4, 108), (5.8, 116), (6, 119), (4.6, 121), (3.6, 118)]
    lathe(s, (0, 0, 0), shaft, lambda i, k: tone((ASH, STONE, UMBER, SOOT, METAL, SOOT, DEEP)[i], 0.1), 16)
    for y, r in ((40, 4.7), (56, 4.5), (78, 4.3), (100, 4.5)):
        band(s, (0, y, 0), (0, 1, 0), r + 0.3, 1.8, METAL)
    for k in range(4):
        one = Shape()
        bundle(one, [(0, 30, 4.4, 1.5), (0, 46, 6.4, 1.4), (0, 62, 5.2, 0.5)], 4, [], SOOT)
        bundle(one, [(0, 102, 4.6, 1), (0, 114, 7.2, 1.1), (0, 126, 7, 0.3)], 4, [], SOOT)
        s.add(one, yaw=90 * k + 45)
    return s


def forge_door():
    """One leaf; its hinge is at x = 0 and it reaches along +X."""
    s, w, h = Shape(), DOOR - 0.6, DOOR_HIGH - 0.8
    slab(s, (0, w), (0.15, h), (-0.7, 0.7), SOOT)
    for y in (2.4, 10, 18):
        slab(s, (0.2, w - 0.2), (y - 0.7, y + 0.7), (-1, 1), METAL)
        for x in (1, 3.1, 6.2, 8.4):
            for z in (-1, 1):
                stud(s, (x, y, z), 0.42)
    for x in (1.6, 4.6, 7.6):
        slab(s, (x - 0.9, x + 0.9), (0.4, h - 0.4), (-0.88, 0.88), tone(UMBER))
    s.hull([(4.6 + x, 14 + y, z) for x, y in disc(2, sides=6) for z in (-1.3, 1.3)], OXIDE)
    return s


def hammer():
    """A machine that beats by itself: a caged piston of magma over an anvil. +Z is where its smith stands."""
    s = Shape()
    slab(s, (-4.4, 4.4), (0.05, 1.2), (-3.4, 3.4), SOOT)
    s.hull([(x * a, y, z * b) for x in (-1, 1) for z in (-1, 1) for y, a, b in ((1.2, 2.2, 1.6), (3.9, 2.8, 2.1), (3, 1.7, 1.2))], ASH)
    for side in (-1, 1):
        for y0, y1, q0, q1 in ((1.2, 9, 3.6, 3.2), (9, 17, 3.2, 2.6)):
            s.hull([(side * (q + d), y, z) for y, q in ((y0, q0), (y1, q1)) for d in (-0.6, 0.6) for z in (-1.8, 0.6)], tone(UMBER))
        slab(s, sorted((side * 2.4, side * 4)), (8.6, 9.6), (-2, 0.9), METAL)
        s.hull([(side * x, y, z) for x, y in ((1.8, 17), (3.4, 17), (4.2, 21)) for z in (-1.2, 0.2)], PALE)
    for z in ((-2.4, -1.5), (0.3, 1.2)):  # the rod runs between them
        slab(s, (-3.4, 3.4), (15.4, 17.4), z, METAL)
    for k in range(6):  # the cage
        a = math.pi * (k + 0.5) / 3
        s.beam((math.sin(a) * 1.9, 17.3, math.cos(a) * 1.9 - 0.6), (math.sin(a) * 1.6, 22, math.cos(a) * 1.6 - 0.6), 0.45, METAL)
    lathe(s, (0, 22, -0.6), [(2.2, -0.3), (2.3, 0.6), (0.9, 1.4)], SOOT, 6)
    return s


def hammer_head():
    """Beats; y = 0 is its face."""
    s = Shape()
    s.hull([(x, y, z - 0.6) for x in (-1.7, 1.7) for z in (-1.5, 1.5) for y in (0, 2.6)], SOOT)
    slab(s, (-1.8, 1.8), (2.6, 3.3), (-2.2, 1), METAL)
    return s.add(Shape().cylinder((0, 0, 0), 0.8, 7.4, BONE, 8), (0, 3.2, -0.6))


def fittings():
    """The benches, billets, tools and quenching troughs of the hall, in the forge's own axes."""
    s = Shape()

    def trough(x, z, yaw):
        one = Shape()
        slab(one, (-4.4, 4.4), (0.05, 3), (-1.9, 1.9), UMBER)
        for a in (-3.4, 0, 3.4):
            slab(one, (a - 0.4, a + 0.4), (0.05, 3.2), (-2.15, 2.15), METAL)
        slab(one, (-4.1, 4.1), (2.9, 3.3), (-1.5, 1.5), shade(VERDE, 0.55))
        s.add(one, (x, 0, z), yaw)

    def bench(x, z, yaw):
        one = Shape()
        slab(one, (-4.6, 4.6), (2.9, 3.6), (-1.7, 1.7), BONE)
        for a in (-3.6, 3.6):
            slab(one, (a - 0.6, a + 0.6), (0.05, 2.9), (-1.4, 1.4), SOOT)
        slab(one, (-4.6, 4.6), (6.6, 7.1), (-1.9, -1.4), METAL)
        for k in range(5):  # tongs and hammers on a rail
            a = -3.6 + k * 1.8
            slab(one, (a - 0.14, a + 0.14), (4.4, 6.7), (-1.4, -1.2), WOOD)
            slab(one, (a - 0.55, a + 0.55), (4 - 0.2 * (k % 2), 4.8), (-1.55, -0.95), ASH if k % 2 else METAL)
        for a in (-4.3, 4.3):
            slab(one, (a - 0.25, a + 0.25), (3.6, 7), (-1.8, -1.4), METAL)
        one.add(Shape().box((0, 4, 0.2), (2.6, 0.8, 1), FLAME))
        s.add(one, (x, 0, z), yaw)

    def billets(x, z, yaw):
        one = Shape()
        for row in range(3):
            for k in range(4 - row):
                slab(one, (-3, 3), (0.05 + row * 1.25, 1.2 + row * 1.25), (k * 1.7 + row * 0.85 - 3.3, k * 1.7 + row * 0.85 - 1.8), tone((METAL, ASH, OXIDE)[(k + row) % 3]))
        s.add(one, (x, 0, z), yaw)
    trough(-20.4, 0, 90)
    bench(-20.5, 21.6, 90)
    billets(-20, -21.4, 0)
    trough(20.4, 18.6, 90)
    bench(8, -24.4, 0)
    bench(-8, -24.4, 0)
    return s


def gallery():
    """Where the overseer walks. Its brackets grow out of the back wall, so the floor under it stays free."""
    s = Shape()
    slab(s, (-24.9, 24.9), (GALLERY - 1, GALLERY), (-27.2, -17), UMBER)
    slab(s, (-24.9, 24.9), (GALLERY - 1.2, GALLERY - 0.2), (-17, -16.4), METAL)
    slab(s, (-24.9, 17.4), (GALLERY + 2.6, GALLERY + 3.2), (-17.3, -16.7), METAL)
    for k in range(9):
        x = -24.4 + k * 5.2
        slab(s, (x - 0.3, x + 0.3), (GALLERY, GALLERY + 2.7), (-17.25, -16.75), SOOT)
        slab(s, (x + 0.8, x + 4.4), (GALLERY + 0.4, GALLERY + 2.2), (-17.1, -16.9), tone(UMBER, 0.1)) if k < 8 else None
    return s


def gallery_stair():
    """Rises towards -Z beside the hall's right-hand wall; its top meets the gallery."""
    s, count = Shape(), 13
    for k in range(count):
        y = GALLERY * (k + 1) / count - (0.04 if k == count - 1 else 0)
        slab(s, (17.8, 24.8), (0.03, y), (9 - 2 * (k + 1), 9 - 2 * k - 0.01), tone(ASH if k % 2 else UMBER, 0.05))
        slab(s, (17.7, 24.7), (y - 0.25, y + 0.05), (9 - 2 * k - 0.2, 9 - 2 * k + 0.12), METAL)
    s.hull([(x, y, z) for x in (17.1, 17.8) for y, z in ((0.05, 9.4), (3.4, 9.4), (GALLERY + 3.1, -16.4), (GALLERY + 0.2, -16.4), (0.05, -16.4))], SOOT)
    s.hull([(x, y, z) for x in (16.9, 18) for y, z in ((3.4, 9.6), (4, 9.6), (GALLERY + 3.1, -16.5), (GALLERY + 3.7, -16.5))], METAL)
    return s


STACKS = ((-16.5, 1.0), (16.5, 0.86))  # where the chimneys stand along the back wall, and their size


def seams(deep):
    """Everything else in the forge that glows, in its own axes: slit windows, stoves, chimney throats, the sign and the slag spouts."""
    s = Shape()
    for side in (-1, 1):
        for z in (-13.5, 13.5):
            s.hull([(side * x, 17 + b, z + c) for x in (HALL - 0.35, HALL + 0.7) for b, c in ((9.4, 0), (-8.6, 0), (6, 2.2), (-5.4, 2.2), (6, -2.2), (-5.4, -2.2))], WARM)
        for angle, stop in ((30, 0.62), (330, 0.72), (90, 0.6), (270, 0.6)):  # all on the outside
            vein(s, [(side * x, y, z, w) for x, y, z, w in GREAT], 40, angle if side > 0 else 180 - angle, 0.93, 0.11, 0.14, stop)
        s.hull([(side * 15 + a, y, z) for a in (-2, 2) for y, z in ((-6.4, -31), (-7.6, -31), (-7.2, -36.8), (-8.4, -36.8))], LIGHT)
        s.hull([(side * 15 + a * w, y, z) for a in (-1, 1) for y, z, w in ((-7.2, -36.7, 2), (-8.6, -37.6, 2), (-deep, -36.4, 1.2), (-deep, -38.2, 1.5), (-18, -38, 1.4))], LIGHT)
        for k in range(3):  # the doorway's own seams
            s.hull([(side * (16 + k * 3.7) + a, 14 + k * 3 + b, 33.4 + c) for a, b, c in ((-0.45, 0, 0), (0.45, 0, 0), (0, 5, 0), (0, -5, 0), (0, 0, 0.9), (0, 0, -1.6))], LIGHT)
    for side in (-1, 1):
        lathe(s, (side * 14.8, 15, 38.8), [(0.05, -1.7), (1, -0.8), (1.25, 0.2), (0.7, 1.4), (0.05, 2)], LIGHT, 10)
    for x, k in STACKS:
        s.hull([(x + a * k, y * k, -26.6 + c * k) for a, y in ((-1.9, 0.9), (1.9, 0.9), (-1.9, 6.6), (1.9, 6.6), (0, 8.2)) for c in (3, 5.8)], LIGHT)
        lathe(s, (x, 0, -26.6), [(4 * k, 116.6 * k), (3.8 * k, 119.4 * k), (0.1, 120.4 * k)], LIGHT, 8, 22.5)
    s.hull([(x, y, z) for x, y in ((-1.7, 32.2), (1.7, 32.2), (0, 34.2)) for z in (33.8, 34.9)], LIGHT)
    s.hull([(x, y, 34.4 + z) for x, y, z in ((-0.5, 29, 0), (0.5, 29, 0), (0, 26.4, 0), (0, 29, 0.8), (0, 29, -0.8))], LIGHT)
    return s


def forge_steps(drop):
    """From the doorway down to the square; its last steps run on into the ground."""
    s, count = Shape(), max(2, math.ceil(drop / 1.1) + 1)
    for k in range(count):
        w = 14.4 + k * 1.2
        slab(s, (-w, w), (-1.1 * (k + 1) - 6, -1.1 * (k + 1)), (31.2, 32.2 + 2.2 * (k + 1) + 0.01 * k), tone(ASH if k % 2 else UMBER, 0.05))
        slab(s, (-w - 0.05, w + 0.05), (-1.1 * (k + 1) - 0.35, -1.1 * (k + 1) + 0.08), (32 + 2.2 * (k + 1), 32.4 + 2.2 * (k + 1)), METAL)
    return s


# ---------------------------------------------------------------- pipes
CLAW = [(0, -14, 0, 2.6), (0, 0, 0, 2.55), (0, 14, -0.8, 2.45), (0, 26, -0.6, 2.4), (0, 35, 4.6, 2.3), (0, 39, 13, 2), (0, 37.4, 22, 1.6), (0, 31, 29.4, 0.6)]


def claw():
    """Stands beside the road, reaches over it and holds the pipe in a brass ring. Seams of magma show that it is alive."""
    s = Shape()
    bundle(s, CLAW, 8, [(0, 0.76, 0.5, 0.72), (180, 0.76, 0.5, 0.6), (270, 0.8, 0.5, 0.86)], STONE)
    line = spline(CLAW, 44)
    band(s, line[17, :3], line[18, :3] - line[16, :3], 1.32 * line[17, 3], 1.7, METAL, 10)
    s.hull([(x, y, REACH + z) for x, y, z in ((-0.9, 38, -1.4), (0.9, 38, -1.4), (-0.9, 38, 1.4), (0.9, 38, 1.4), (-0.6, PIPE_UP + 3, -0.6), (0.6, PIPE_UP + 3, -0.6), (-0.6, PIPE_UP + 3, 0.6), (0.6, PIPE_UP + 3, 0.6))], METAL)
    band(s, (0, PIPE_UP, REACH), (1, 0, 0), 3.2, 2.6)
    s.beam((-3.4, 34.6, 8), (3.4, 34.6, 8), 0.7, METAL)
    return s


def banner():
    """The works' colours, cut like a blade; hangs from y = 0."""
    s = Shape()
    s.beam((-3.1, 0, 0), (3.1, 0, 0), 0.6, METAL, 6)
    folds = (0, 0.4, 0.1, 0.45)
    for k, (a, b, w0, w1) in enumerate(((0, -4.6, 2.7, 2.6), (-4.6, -9.2, 2.6, 2.3), (-9.2, -12.4, 2.3, 1.7))):
        for x0, x1, c in ((-1, -0.62, SOOT), (-0.62, 0.62, OXIDE if k != 1 else shade(OXIDE, 1.14)), (0.62, 1, SOOT)):
            s.hull([(x * w, y, z + d) for x in (x0, x1) for y, w, z in ((a, w0, folds[k]), (b, w1, folds[k + 1])) for d in (0, 0.22)], c)
    s.hull([(x, y, 0.45 + d) for x, y in ((-1.7, -12.4), (1.7, -12.4), (0.5, -15.6)) for d in (0, 0.22)], OXIDE)
    plate(s, [(-1.5, -4), (1.5, -4), (0.9, -6.4), (-0.9, -6.4)], (-0.14, 0.8), METAL)
    return s


def pipe(s, light, points, r=2.2):
    """Casings, collars and open lengths where the magma is seen behind bars, along a line of points with a holder at each."""
    for n, (a, b) in enumerate(itertools.pairwise(np.array(points, float))):
        long = float(np.linalg.norm(b - a))
        d = (b - a) / long
        across = np.cross(d, (0, 1, 0)) if abs(d[1]) < 0.9 else np.array((1.0, 0, 0))
        parts = max(1, round(long / 38))
        for k in range(parts):
            p, q = a + (b - a) * k / parts, a + (b - a) * (k + 1) / parts
            g0, g1 = p + (q - p) * 0.27, p + (q - p) * 0.73
            for u, v in ((p, g0), (g1, q)):
                tube(s, [u, v], [r, r], lambda i, j: shade((SOOT, UMBER)[j % 2], 1.12), 12, across)
                if v is q and k == parts - 1:
                    continue  # its holder is here
                tube(s, [(u + v) / 2 - d * 0.5, (u + v) / 2 + d * 0.5], [r * 1.13, r * 1.13], shade(UMBER, 1.3), 12, across)
            for at in (g0, g1):
                band(s, at, d, r * 1.24, 1.7, METAL, 12)
            tube(light, [g0, g1], [r * 0.8, r * 0.8], lambda i, j: shade(LIGHT, (1, 0.86, 1.12)[j % 3]), 9, across)
            up = np.cross(across / np.linalg.norm(across), d)
            for j in range(4):
                e = (across / np.linalg.norm(across) * math.cos(math.pi * (j + 0.5) / 2) + up * math.sin(math.pi * (j + 0.5) / 2)) * r * 1.02
                s.beam(g0 + e, g1 + e, 0.34, METAL)


def wellhead():
    """Where a street's pipe goes down into the ground, on towards the quay. The pipe comes in from above at y = 27."""
    s = Shape()
    lathe(s, (0, 0, 0), [(5.6, -9), (5.6, 1.2), (6, 1.4), (6, 2.6), (5, 3)], lambda i, k: (FOOT, METAL, METAL, UMBER)[i], 16)
    lathe(s, (0, 0, 0), [(4.2, 2.9), (4.2, 11), (4.8, 11.6), (4.8, 13), (2.6, 15.4)], lambda i, k: (tone(SOOT), METAL, METAL, tone(UMBER))[i], 16)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3
        column(s, math.sin(a) * 5, math.cos(a) * 5, 1.7, -9, 5 + 7 * ((k * 3) % 7) / 7, (STONE, ASH, SOOT)[k % 3], (math.sin(a) * 1.6, math.cos(a) * 1.6), 1)
    band(s, (0, 17.6, 0), (0, 1, 0), 2.8, 1.8)
    for k in range(6):  # the wheel that shuts it
        a, b = (math.pi * (k + e) / 3 for e in (0, 1))
        s.beam((math.sin(a) * 2.6, 8 + math.cos(a) * 2.6, 6.4), (math.sin(b) * 2.6, 8 + math.cos(b) * 2.6, 6.4), 0.5, FLAME)
        s.beam((0, 8, 6.4), (math.sin(a) * 2.6, 8 + math.cos(a) * 2.6, 6.4), 0.36, METAL) if k % 2 else None
    return s.beam((0, 8, 3.8), (0, 8, 6.8), 0.9, METAL, 6)


# ---------------------------------------------------------------- the casting square
TALON = [(0, -14, -1, 5), (0, 0, 0, 4.8), (0, 17, -4, 4.2), (0, 35, -4.6, 3.7), (0, 51, 2, 3.2), (0, 60, 13, 2.6), (0, 61, 25, 1.9), (0, 56, 33.6, 0.6)]


def talon():
    """One of the three horns whose points close over the heart of the square. +Z faces it."""
    s = Shape()
    bundle(s, TALON, 13, [(0, 0.78, 0.46, 0.66), (60, 0.8, 0.44, 0.5), (120, 0.8, 0.44, 0.58), (180, 0.78, 0.46, 0.74), (240, 0.8, 0.44, 0.88), (300, 0.8, 0.44, 0.8)], STONE)
    line = spline(TALON, 52)
    for i in (14, 28, 38):
        band(s, line[i, :3], line[i + 1, :3] - line[i - 1, :3], 1.3 * line[i, 3], 1.7)
    for k in range(9):  # young columns round its foot
        a = 2 * math.pi * k / 9
        column(s, math.sin(a) * 4.6, math.cos(a) * 3.4 - 1.4, 1.4, -12, 2 + 3.4 * ((k * 4) % 9) / 9, (SOOT, ASH, UMBER)[k % 3], cut=k % 2 == 0)
    return s


def heart_cage():
    s = Shape()
    for k in range(4):
        one, n = Shape(), 24
        for j in range(n):
            a, b = (2 * math.pi * (j + e) / n for e in (0, 1))
            one.hull([(math.sin(t) * q, math.cos(t) * q, z) for t in (a, b) for q in (8, 9) for z in (-0.6, 0.6)], METAL if j % 12 else PALE)
        s.add(one, yaw=45 * k)
    for y in (-9.6, 7.6):
        lathe(s, (0, y, 0), [(1.6, 0), (2.8, 0.5), (2.8, 1.5), (1.6, 2)], METAL, 8)
    for y, q in ((-4.6, 7.9), (4.6, 7.9), (0, 9.4)):
        for j in range(24):
            a, b = (2 * math.pi * (j + e) / 24 for e in (0, 1))
            s.hull([(math.sin(t) * (q + d), y + h, math.cos(t) * (q + d)) for t in (a, b) for d, h in ((0, -0.7), (0, 0.7), (0.9, 0))], SOOT if y else (METAL if j % 4 else FLAME))
    return s


def heart_core():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, -6.6), (3.6, -5.4), (5.8, -2.4), (6.3, 1), (4.8, 4.4), (2.2, 6.2), (0.1, 6.8)], lambda i, k: shade(LIGHT, (1, 0.82, 1.14, 0.92)[(i * 3 + k) % 4]), 16)
    return s


def pavement(centre, base):
    """Basalt told to grow flat: six-sided stones over the middle of the square, with magma in some of the joints between them. It ends 30
    studs out, where the paving of the streets begins (city_cinder_quay_streets)."""
    s, light, r = Shape(), Shape(), 3.7
    dx, dz = r * math.sqrt(3), r * 1.5
    rows = round(CROWD / dz) + 1

    def at(x, z, up):
        p = np.array(centre) + (x, z)
        return (x, float(ground(*p)) - base + up, z)

    def edge(p, q, w, up=0.24):
        d = np.array((q[1] - p[1], p[0] - q[0])) / math.hypot(q[0] - p[0], q[1] - p[1]) * w / 2
        c = [(p[0] - d[0], p[1] - d[1]), (q[0] - d[0], q[1] - d[1]), (q[0] + d[0], q[1] + d[1]), (p[0] + d[0], p[1] + d[1])]
        light.hull([at(*v, h) for v in c for h in (up, -0.6)], LIGHT)
    for j in range(-rows, rows + 1):
        for i in range(-rows, rows + 1):
            x, z = (i + (j % 2) / 2) * dx, j * dz
            q = i - (j - j % 2) / 2
            ring = round(max(abs(q), abs(j), abs(q + j)))
            c = [(math.sin(math.pi * k / 3), math.cos(math.pi * k / 3)) for k in range(6)]
            if min(math.hypot(x + a * r, z + b * r) for a, b in c) > 28.6:
                continue
            if ring > 3:  # the outer stones are cut to the circle where the streets' paving starts
                k_ = [min(1, 30.7 / math.hypot(x + a * r, z + b * r)) for a, b in c]
                c = [(((x + a * r) * k - x) / r, ((z + b * r) * k - z) / r) for (a, b), k in zip(c, k_)]
            up = 0.2 + 0.16 * rng.random()
            tint = tone((SOOT, STONE, UMBER, STONE, SOOT, ASH)[min(ring, 5)], 0.12)
            tops = [at(x + a * (r - 0.3), z + b * (r - 0.3), up) for a, b in c]
            foot = [at(x + a * (r - 0.12), z + b * (r - 0.12), -0.7) for a, b in c]
            s.poly(foot + tops, [(k, (k + 1) % 6, (k + 1) % 6 + 6, k + 6) for k in range(6)] + [tuple(range(6, 12))], [shade(tint, 0.8)] * 6 + [tint])
            for k in range(6):  # the joints on the outside of rings two and three
                p, n = c[k], c[(k + 1) % 6]
                m = ((p[0] + n[0]) / 2 * 2 * r, (p[1] + n[1]) / 2 * 2 * r)
                jj = round((z + m[1]) / dz)
                ii = round((x + m[0]) / dx - (jj % 2) / 2)
                qq = ii - (jj - jj % 2) / 2
                if ring in (2, 3) and max(abs(qq), abs(jj), abs(qq + jj)) > ring:
                    edge((x + p[0] * r, z + p[1] * r), (x + n[0] * r, z + n[1] * r), 0.62)
    return s, light


def bed():
    """A casting bed: moulds in black sand, 20 long and 11 wide."""
    s = Shape()
    s.hull([(x * w, y, z * d) for x in (-1, 1) for z in (-1, 1) for y, w, d in ((-5, 6, 10.6), (2, 5.4, 10))], STONE)
    for z in (-10, 10):
        slab(s, (-5.7, 5.7), (1.6, 3), (z - 0.6, z + 0.6), METAL)
    for x in (-5.4, 5.4):
        slab(s, (x - 0.5, x + 0.5), (1.6, 2.8), (-9.5, 9.5), UMBER)
        for z in (-6, 0, 6):
            column(s, x * 1.1, z, 1.3, -5, 3.5 + rng.uniform(0, 1.2), ASH, cut=False)
    slab(s, (-4.9, 4.9), (1.9, 2.2), (-9.4, 9.4), DEEP)
    for z in (-7.4, -2.5, 2.5, 7.4):  # one casting is a sword, one a shield, the rest bars
        slab(s, (-4.4, 4.4), (2.1, 2.5), (z - 2.15, z - 1.75), WOOD)
    return s


def bed_light():
    s = Shape()
    slab(s, (-0.4, 0.4), (2.1, 2.42), (-9.2, 9.2), LIGHT)
    for z in (-7.2, 5):
        for x in (-2.6, 2.6):
            for k in (0, 1.6):
                s.hull([(x + a * w, y, z + k + c * d) for a in (-1, 1) for c in (-1, 1) for y, w, d in ((2.15, 1.7, 0.6), (2.7, 1.4, 0.4))], shade(LIGHT, 1 if k else 0.86))
    s.hull([(x, y, z) for x, z in ((-4.4, 0), (-3.4, -0.5), (-3.4, 0.5), (-1.2, 0.35), (-1.2, -0.35)) for y in (2.15, 2.75)], LIGHT).hull([(x, y, z) for x, z in ((-1.4, -1.1), (-1.9, 0), (-1.4, 1.1), (-1, 0)) for y in (2.15, 2.8)], LIGHT)
    s.hull([(2.7 + a, y, b) for a, b in ((-1.3, -0.9), (-1.3, 0.9), (0.4, -1.1), (0.4, 1.1), (1.6, 0)) for y in (2.15, 2.8)], LIGHT)
    return s


JIB = 17


def crane():
    """Lifts slag off the beds: a riveted post on a turntable, a lattice jib, a cab with a ladder, and a full pot on its hook. +Z is where it
    reaches. It stands still: the pot hangs over the end of the bed, its foot 7 studs up."""
    s = Shape()
    lathe(s, (0, 0, 0), [(4.6, -9), (4.6, 0.7), (4.2, 1.0), (4.2, 1.7), (3.5, 1.9), (3.5, 2.5), (2.6, 2.7)], lambda i, k: (FOOT, ASH, SOOT, METAL, IRON, shade(IRON, 1.2))[i], 16)
    for k in range(12):
        a = math.pi * k / 6
        stud(s, (math.sin(a) * 3.85, 1.75, math.cos(a) * 3.85), 0.3, METAL)
    for x in (-1, 1):  # the post: two plated sides, laced
        s.hull([(x * w, y, z) for w in (1.1, 1.6) for y, z in ((2.4, -2), (2.4, 2), (27, -1.3), (27, 1.3))], IRON)
        for z in (-1, 1):
            for y in (4, 8.5, 13, 17.5, 22):
                stud(s, (x * 1.62, y, z * (1.5 - y * 0.02)), 0.24, METAL)
    for k in range(6):
        y = 4 + k * 3.7
        for z in (-1.55, 1.5):
            s.beam((-1.2, y, z), (1.2, y + 2.8, z), 0.42, shade(IRON, 1.25))
            slab(s, (-1.4, 1.4), (y - 0.35, y + 0.15), (z - 0.2, z + 0.2), IRON)
    slab(s, (-2.1, 2.1), (26.6, 28), (-2.2, 2.2), METAL)
    tip = JIB
    for x in (-1.15, 1.15):  # the jib
        s.beam((x, 26, 1.2), (x, 28.6, tip + 1), 0.62, IRON).beam((x, 30.4, -9.4), (x, 30.6, tip - 1), 0.62, IRON)
        s.beam((x, 30.6, tip - 1), (x, 28.6, tip + 1), 0.55, IRON)
        for k in range(5):
            z = 1.6 + k * 2.9
            s.beam((x, 26.2 + z * 0.16, z), (x, 30.5, z + 1.45), 0.36, shade(IRON, 1.25)).beam((x, 30.5, z + 1.45), (x, 26.2 + (z + 2.9) * 0.16, z + 2.9), 0.36, shade(IRON, 1.25))
        s.beam((x, 27.6, -1), (x, 30.4, -9), 0.5, IRON)
    for z in (-8, -3, 3, 8, 13):
        slab(s, (-1.2, 1.2), (30.2, 30.7), (z - 0.25, z + 0.25), METAL)
    for k in range(3):  # the counterweight: three cast slabs in a cradle
        s.hull([(x * (2.6 - 0.12 * abs(y - 28)), y, -10.6 + k * 1.75 + z) for x in (-1, 1) for y in (25.6, 26.2, 30.6, 31.2) for z in (-0.78, 0.78)], tone(OXIDE, 0.12))
    slab(s, (-2.8, 2.8), (25.1, 25.65), (-11.8, -6), IRON)
    # The cab, one storey for one driver, and the way up to it.
    slab(s, (1.7, 6.3), (10.4, 11), (-2.6, 2.8), IRON)
    s.beam((1.6, 7, 0), (5.6, 10.5, 0), 0.7, IRON)
    for x, z in ((1.9, -2.4), (6.1, -2.4), (1.9, 2.6), (6.1, 2.6)):
        slab(s, (x - 0.22, x + 0.22), (11, 17.4), (z - 0.22, z + 0.22), IRON)
    for x, z in (((1.9, 6.1), (-2.5, -2.2)), ((1.9, 6.1), (2.3, 2.6)), ((5.9, 6.2), (-2.4, 2.5))):
        slab(s, x, (11, 13.6), z, tone(OXIDE))
        slab(s, x, (13.5, 13.85), (z[0] - 0.1, z[1] + 0.1), METAL)
    s.hull([(4 + x * w, y, 0.1 + z * d) for x in (-1, 1) for z in (-1, 1) for y, w, d in ((17.3, 2.9, 3.4), (17.8, 2.9, 3.4), (18.9, 1.4, 1.8))], VERDE)
    slab(s, (3.4, 4.6), (11, 12.4), (-1.4, -0.4), WOOD)
    for k in (0, 1, 2):
        s.beam((4.9 - k * 0.5, 11, 1.4), (4.9 - k * 0.5, 13.9, 1.0 + 0.3 * k), 0.16, STEEL)
    for z in (-0.6, 0.6):
        slab(s, (6.35, 6.6), (0, 14), (z - 0.12, z + 0.12), IRON)
    for k in range(13):
        slab(s, (6.4, 6.55), (0.7 + k, 0.9 + k), (-0.6, 0.6), shade(IRON, 1.3))
    # Sheave, falls and pot.
    for x in (-0.55, 0.55):
        band(s, (x, 28.4, tip + 0.9), (1, 0, 0), 1.35, 0.5, SOOT, 14)
    for x in (-0.55, 0.55):
        s.beam((x, 28.4, tip), (x, 17.2, tip), 0.22, SOOT, 5)
    s.hull([(x * w, y, tip + z * 0.6) for x in (-1, 1) for z in (-1, 1) for y, w in ((17.6, 0.7), (16.8, 1.1), (15.6, 0.8))], METAL)
    F.bar(s, [(0, 15.7, tip), (0, 14.9, tip), (0.7, 14.3, tip), (0.1, 13.6, tip), (-0.7, 14, tip)], 0.26, STEEL, 7)
    ladle(s, (0, 7, tip), 1.5)
    return s


# ---------------------------------------------------------------- lamps and seats
def lamp():
    """A post that gave a little under its load, an iron arm, and a cage on a chain."""
    s = Shape()
    bundle(s, [(0, -4, 0, 1.2), (0, 4, -0.1, 1.05), (0, 9, -0.35, 0.95), (0, 13.2, -0.7, 0.8)], 4, [(180, 0.8, 0.5, 0.6)], STONE, sharp=False, tip=ASH)
    column(s, 0.9, 0.9, 0.9, -4, 1.7, ASH, cut=False)
    column(s, -0.9, 0.7, 0.8, -4, 1, SOOT, cut=False)
    s.beam((0, 12.2, -1.6), (0, 12.2, 4), 0.42, METAL).beam((0, 9.2, 0.2), (0, 12.1, 2.7), 0.3, METAL)
    slab(s, (-1.05, 1.05), (11.6, 12.7), (-1.6, 0.35), METAL)
    s.beam((0, 12.2, 3.2), (0, 10.7, 3.2), 0.22, SOOT)
    for y, r in ((10.4, 1.2), (7, 0.9)):
        lathe(s, (0, y, 3.2), [(r, 0), (r * 0.4, 0.5)], METAL, 6)
    for k in range(3):
        a = 2 * math.pi * k / 3
        s.hull([(math.sin(a) * q + d * math.cos(a), y, 3.2 + math.cos(a) * q - d * math.sin(a)) for q, y in ((1, 10.3), (1.5, 8.8), (0.7, 7.1), (1.25, 8.8)) for d in (-0.13, 0.13)], METAL)
    return s


def lamp_light():
    """A drop of magma in its cage."""
    return lathe(Shape(), (0, 0, 0), [(0.05, -1.5), (0.8, -0.5), (0.95, 0.1), (0.05, 1.5)], lambda i, k: shade(LIGHT, 1.1 if k % 2 else 0.95), 8)


def warm_seat():
    """A seat round a cooling vent: the square's heat goes out through the stone behind it."""
    s = Shape()
    for x in (-3.4, 0, 3.4):
        column(s, x, 1, 1, -3, 1.5, SOOT, cut=False)
    slab(s, (-4.6, 4.6), (1.45, 2.05), (-0.2, 2.3), BONE)
    slab(s, (-4.7, 4.7), (1.25, 1.5), (-0.3, 2.45), METAL)
    for k in range(6):
        column(s, -4 + k * 1.6, -1.4, 1, -3, 3.4 + 2 * math.cos((k - 2.5) * 0.7) + 0.4 * (k % 2), (STONE, ASH, SOOT)[k % 3], (0, -0.5))
    lathe(s, (0, 0, -3), [(2, -3), (1.9, 5), (2.3, 5.6), (2.3, 6.4), (1.5, 6.6), (1.4, 5.8)], lambda i, k: (tone(UMBER), METAL, METAL, METAL, DEEP)[i], 6)
    return s


# ---------------------------------------------------------------- where things may stand
class Town:
    def __init__(self):
        plan = ROOT / "assets/source/world/continent"
        self.plan = json.loads((plan / "cinder_quay.json").read_text(encoding="utf-8"))
        self.centre, self.forge = np.array(self.plan["centre"][0]), self.plan["landmark"][0]
        self.used, self.horns = [], []
        self.spot = np.array(self.forge["at"])
        gap = self.spot - self.centre
        self.long = float(np.hypot(*gap))
        self.axis = gap / self.long  # from the middle of the square to the forge
        self.roads = []
        for r in json.loads((plan / "places.json").read_text(encoding="utf-8"))["roads"].values():
            p = np.array([(q[0] * 16, -q[1] * 16) for q in r["points"]])
            if np.hypot(*(p - self.centre).T).min() < 460:
                self.roads.append((p, r["width"] / 2))

    def streets(self):
        """The widest roads out of the square, each from its middle outwards; one that runs beside another is left out."""
        out = []
        for p, half in sorted(self.roads, key=lambda r: -r[1]):
            away = np.hypot(*(p - self.centre).T)
            if away.min() > 30:
                continue
            k = int(away.argmin())
            for leg in (p[k:], p[:k + 1][::-1]):
                far = leg[np.hypot(*(leg - self.centre).T) > 60]
                if not len(far):
                    continue
                d = (far[0] - self.centre) / np.hypot(*(far[0] - self.centre))
                if all(d @ e < 0.85 for _, _, e in out):
                    out.append((np.vstack([self.centre, leg[np.hypot(*(leg - self.centre).T) > 4]]), half, d))
        return out

    def off_road(self, p):
        best = 1e9
        for line, half in self.roads:
            a, b = line[:-1], line[1:]
            t = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-9), 0, 1)
            best = min(best, float(np.hypot(*(p - a - (b - a) * t[:, None]).T).min()) - half)
        return best

    def free(self, p, r, road=0.6):
        """Room for something this wide: off the roads, off every lot and the ground before it, and out of the forge's way in."""
        if self.off_road(p) < r + road or (r >= 3 and self.off_road(p) > BESIDE and paving(*p) > -min(r, 14)):
            return False
        for h in [*self.plan["lots"], self.forge]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            half, front = h["wide"] / 2, z - h["deep"] / 2
            if abs(x) < half + r + 4 and abs(z) < h["deep"] / 2 + r + 0.5:
                return False
            if 0 < front < (26 if h.get("kind") == "shop" else 14) + r and abs(x) < half + r:
                return False
        e = (p - self.centre) @ self.axis
        if 0 < e < self.long and abs(self.across(p)) < 15 + r:
            return False
        return all(np.hypot(p[0] - q[0], p[1] - q[1]) > d + r + 1.5 for q, d in self.used)

    def across(self, p):
        d = np.array(p) - self.centre
        return d[1] * self.axis[0] - d[0] * self.axis[1]

    def at(self, e, n):
        """A point this far towards the forge and this far to its side."""
        return self.centre + self.axis * e + np.array((-self.axis[1], self.axis[0])) * n

    def take(self, p, r):
        self.used.append((tuple(p), r))


def street_line(leg, step=1.0):
    """The road as evenly spaced points with its direction at each."""
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(leg, axis=0).T))])
    t = np.arange(0, long[-1], step)
    p = np.column_stack([np.interp(t, long, leg[:, 0]), np.interp(t, long, leg[:, 1])])
    wide = 12  # turns are smoothed over this many points, so a claw does not stand askew
    d = np.array([p[min(i + wide, len(p) - 1)] - p[max(i - wide, 0)] for i in range(len(p))])
    return p, d / np.hypot(*d.T)[:, None]


def claws_along(town, leg, half):
    """Where claws stand: beside the road in the gaps between buildings, never far apart, changing sides where they can."""
    line, ahead = street_line(leg)
    lots = np.array([h["at"] for h in town.plan["lots"]])
    built = [i for i, p in enumerate(line) if np.hypot(*(lots - p).T).min() < half + 34]
    last, out, i, side = max(built), [], 56, 1
    while i < last - 8:
        spot = None
        for want, low, high in ((side, 46, 74), (-side, 40, 74), (side, 40, 74), (-side, 24, 96), (side, 24, 96)):
            start = i if not out else out[-1][0] + low
            stop = i + 40 if not out else out[-1][0] + high
            for k in range(start, min(stop, last + 14, len(line))):
                p = line[k] + np.array((-ahead[k][1], ahead[k][0])) * want * REACH
                if town.free(p, 3.65, road=-0.4):
                    spot = (k, want, p, line[k], ahead[k])
                    break
            if spot:
                break
        if not spot:
            i += 20
            if out and i > out[-1][0] + 90:
                break
            continue
        out.append(spot)
        town.take(spot[2], 3.6)
        i, side = spot[0], -spot[1]
    return out, line, ahead


# ---------------------------------------------------------------- small stories
SOIL = shade(WOOD, 1.25)


def swept(s, points, n, color, sides=14, first=(1, 0, 0)):
    """A rounded, tapering body along a smooth line. points are x, y, z, half width and, if it differs, half thickness."""
    line = spline([(*p[:4], p[-1]) for p in points], n)
    return tube(s, line[:, :3], [(max(q[3], 0.03), max(q[-1], 0.03)) for q in line], color, sides, first)


def ball(s, at, r, color, sides=10):
    return lathe(s, at, [(0.05, -r), (r * 0.71, -r * 0.71), (r, 0), (r * 0.71, r * 0.71), (0.05, r)], color, sides)


def stud(s, at, r, color=METAL):
    """A rivet: eight faces are enough for that."""
    p = [(r, 0, 0), (-r, 0, 0), (0, 0, r), (0, 0, -r), (0, r, 0), (0, -r, 0)]
    return s.poly([np.array(at, float) + q for q in p], [(0, 4, 2), (2, 4, 1), (1, 4, 3), (3, 4, 0), (0, 2, 5), (2, 1, 5), (1, 3, 5), (3, 0, 5)], [color, shade(color, 1.1), color, shade(color, 0.9)] * 2)


def great_anvil():
    """A sword nobody could lift, on an anvil to match, under the hammer that draws it out. A smith's own anvil stands beside it."""
    s = Shape()
    swept(s, [(0, -3, 0, 7, 5), (0, 0.8, 0, 6.8, 4.8), (0, 1.6, 0, 5.6, 4), (0, 3.4, 0, 3.6, 2.7), (0, 5, 0, 4.4, 2.9), (0, 5.8, 0, 6.4, 3.3)], 12, lambda i, k: shade(SOOT, 1.2 + 0.05 * (i % 3)), 18)
    s.hull([(x, y, z) for x, y, z in ((-7.6, 5.6, 2.9), (-7.6, 5.6, -2.9), (6.4, 5.6, 2.9), (6.4, 5.6, -2.9), (-8, 6, 3.2), (-8, 6, -3.2), (6.6, 6, 3.2), (6.6, 6, -3.2), (-8, 7.6, 3.2), (-8, 7.6, -3.2), (6.6, 7.6, 3.2), (6.6, 7.6, -3.2), (-7.7, 8, 2.9), (-7.7, 8, -2.9), (6.4, 8, 2.9), (6.4, 8, -2.9))], shade(UMBER, 1.25))
    swept(s, [(6, 6.5, 0, 2.8, 1.5), (9, 6.7, 0, 2.3, 1.3), (12.4, 7.3, 0, 1.4, 0.8), (15, 8.2, 0, 0.3, 0.2)], 7, shade(UMBER, 1.4), 16, (0, 0, 1))
    for x in (-4.5, 4.5):
        for z in (-1, 1):
            ball(s, (x, 1.3, z * 3.7), 0.55, METAL, 8)
    # The blade, cold at both ends; its middle is in the mesh of light.
    for x0, x1, w0, w1, c in ((-15, -9, 1.5, 2, ASH), (9.4, 15.5, 2, 1.5, ASH), (15.5, 20, 1.5, 0.05, shade(ASH, 1.3))):
        s.hull([(x, y, z * w) for x, w in ((x0, w0), (x1, w1)) for y, z in ((8.1, 0), (8.45, -1), (8.45, 1), (9, 0))], c)
    swept(s, [(-21.5, 8.5, 0, 0.6), (-18, 8.5, 0, 0.55), (-15, 8.5, 0, 0.7)], 4, WOOD, 10, (0, 0, 1))
    swept(s, [(-15.4, 8.5, -5, 0.4), (-15, 8.5, -3, 0.75), (-15.2, 8.5, 0, 0.95), (-15, 8.5, 3, 0.75), (-15.4, 8.5, 5, 0.4)], 8, METAL, 10)
    ball(s, (-22, 8.5, 0), 1.1, METAL, 12)
    # What the town's smiths use, for size.
    lathe(s, (8.6, 0, 8.4), [(1.7, -2), (1.5, 1.6), (1.6, 1.9)], WOOD, 12)
    slab(s, (7.4, 9.9), (2.6, 3.2), (7.9, 8.9), SOOT)
    s.hull([(8.6 + x, y, 8.4 + z) for x, y, z in ((-0.7, 1.9, -0.5), (0.7, 1.9, -0.5), (-0.7, 1.9, 0.5), (0.7, 1.9, 0.5), (-0.4, 2.7, -0.4), (0.4, 2.7, 0.4), (0.4, 2.7, -0.4), (-0.4, 2.7, 0.4))], SOOT)
    s.beam((8.2, 3.35, 8.6), (10.2, 3.5, 7.9), 0.2, WOOD, 6).box((8.2, 3.6, 8.6), (0.5, 0.5, 0.9), ASH, yaw=20)
    return s


def anvil_light():
    s = Shape()
    for x0, x1 in ((-9, -3), (-3, 3.2), (3.2, 9.4)):
        s.hull([(x, y, z * 2) for x in (x0, x1) for y, z in ((8.1, 0), (8.45, -1), (8.45, 1), (9, 0))], shade(LIGHT, 1.15 if x0 == -3 else 0.95))
    return s


HAMMER_GATE, HAMMER_HIGH = 15.6, 30  # the steam hammer's legs from its middle, and the foot of its cylinder


def steam_frame():
    """The steam hammer over the great anvil: four cast legs that lean together, a gallery for the driver, and a cylinder as wide as a house
    door is high. Its tup, CW_TUP, falls on the beat of the town."""
    s = Shape()
    for x in (-1, 1):
        for z in (-1, 1):
            line = [(x * HAMMER_GATE, -5, z * 6.6, 2.0, 1.6), (x * HAMMER_GATE, 0, z * 6.6, 2.0, 1.6), (x * 14.2, 9, z * 6.1, 1.6, 1.35), (x * 10.4, 19, z * 4.6, 1.5, 1.3), (x * 5.6, 26.5, z * 3.2, 1.7, 1.4), (x * 4.6, 30, z * 2.9, 1.7, 1.4)]
            swept(s, line, 14, lambda i, k: shade(IRON, (1.0, 1.12, 0.92)[k % 3]), 10)
            lathe(s, (x * HAMMER_GATE, 0, z * 6.6), [(3.2, -5), (3.2, 0.9), (2.8, 1.3), (2.8, 2.0), (2.2, 2.4)], lambda i, k: (FOOT, ASH, METAL, IRON)[i], 12)
            for k in range(6):
                a = math.pi * k / 3
                stud(s, (x * HAMMER_GATE + math.sin(a) * 2.95, 1.2, z * 6.6 + math.cos(a) * 2.95), 0.3, METAL)
        for y, q, half in ((10.6, 13.7, 5.9), (20.6, 9.6, 4.4)):  # ties between the two legs of a side
            s.beam((x * q, y, -half), (x * q, y, half), 1.1, IRON)
        s.beam((x * 13.6, 11, -5.6), (x * 10, 20.2, 4.2), 0.6, shade(IRON, 1.2)).beam((x * 13.6, 11, 5.6), (x * 10, 20.2, -4.2), 0.6, shade(IRON, 1.2))
        # The slides the tup runs between: they stand clear of it by half a stud.
        s.hull([(x * a, y, z) for a in (4.3, 5.4) for y in (16.4, 30) for z in (-1.6, 1.6)], METAL)
        for y in (18, 24):
            s.hull([(x * a, b, z) for a, b in ((5.3, y), (5.3, y + 2.2), (11.2 - (y - 18) * 0.62, y + 0.4), (11.2 - (y - 18) * 0.62, y + 1.8)) for z in (-1.0, 1.0)], shade(IRON, 0.9))
    # The entablature is a frame, so the rod passes through it.
    for z in (-1, 1):
        s.hull([(x, y, z * q) for x in (-7.4, 7.4) for y in (29.4, 32.4) for q in (1.5, 4.7)], IRON)
        slab(s, (-7.7, 7.7), (31.9, 32.7), sorted((z * 1.4, z * 5)), METAL)
        for k in range(7):
            stud(s, (-6.3 + k * 2.1, 30.6, z * 4.7), 0.34, METAL)
    for x in (-1, 1):
        s.hull([(x * q, y, z) for q in (1.5, 7.3) for y in (29.5, 32.3) for z in (-1.6, 1.6)], IRON)
    # The cylinder, with a true bore.
    n = 20
    prof = [(1.3, 32.8), (4.6, 32.8), (4.6, 34.2), (3.7, 34.6), (3.7, 38.4), (3.95, 38.5), (3.95, 39.3), (3.7, 39.4), (3.7, 43.4), (4.5, 43.8), (4.5, 45), (3.2, 46.2), (1.3, 47)]
    cols = (METAL, METAL, IRON, OXIDE, METAL, METAL, METAL, OXIDE, IRON, METAL, IRON, SOOT, SOOT)
    m = len(prof)
    s.poly([(math.sin(2 * math.pi * k / n) * q, y, math.cos(2 * math.pi * k / n) * q) for q, y in prof for k in range(n)],
           [(i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k) for i in range(m) for k in range(n)], [shade(cols[i], 0.94 + 0.12 * (k % 2)) for i in range(m) for k in range(n)])
    lathe(s, (0, 47, 0), [(1.6, -0.2), (1.6, 0.8), (0.9, 1.1), (0.9, 2.2), (0.3, 2.5)], lambda i, k: METAL if i < 2 else IRON, 12)
    swept(s, [(5, 36, -2, 0.8), (6.8, 37.4, -2.4, 0.8), (6.9, 42, -2.4, 0.8), (4.2, 44.2, -1.6, 0.8)], 9, UMBER, 10)  # valve chest and steam pipe
    slab(s, (3.4, 6), (35, 42.4), (-1.6, 1.6), IRON)
    slab(s, (5.9, 6.3), (35.6, 41.8), (-1.2, 1.2), METAL)
    swept(s, [(-3.4, 37, -1.6, 0.75), (-6.4, 36.4, -3, 0.75), (-9, 30, -5.6, 0.75), (-13.2, 18, -8.2, 0.75), (-14.6, 6, -9, 0.75), (-14.6, -3, -9, 0.75)], 14, UMBER, 10)
    # The driver's gallery on the right-hand legs, its rail, its levers and the ladder.
    slab(s, (13.4, 18.4), (10.9, 11.4), (-6, 6), SOOT)
    for z in (-5.8, 0, 5.8):
        slab(s, (18.1, 18.4), (11.4, 14.5), (z - 0.15, z + 0.15), IRON)
        s.beam((13.9, 7.6, z), (18, 11, z), 0.4, IRON)
    for y in (12.8, 14.4):
        slab(s, (18.05, 18.45), (y, y + 0.22), (-6, 6), METAL)
    for k in range(3):
        s.beam((16.4, 11.3, -1 + k), (15.9 - 0.4 * (k % 2), 14.2, -1 + k), 0.18, STEEL)
    for z in (4.0, 5.2):
        slab(s, (18.5, 18.75), (-1, 14.5), (z - 0.12, z + 0.12), IRON)
    for k in range(14):
        slab(s, (18.55, 18.7), (0.6 + k, 0.8 + k), (4, 5.2), shade(IRON, 1.3))
    return s


def tup():
    """The falling part of the steam hammer; y = 0 is its face, just over the blade."""
    s = Shape()
    F.block(s, (0, 0, 0), (4.6, 1.3, 4.2), STEEL, 0.2)
    F.stack(s, (0, 1.3, 0), [(0, 5.2, 5.2, 0.7), (0.9, 6.6, 6.0, 0.8), (5.2, 6.6, 6.0, 0.8), (6.4, 4.6, 4.4, 0.8)], shade(IRON, 1.1))
    for z in (-1, 1):
        for x in (-2.2, 0, 2.2):
            stud(s, (x, 4.4, z * 3.0), 0.4, METAL)
        slab(s, (-3.35, 3.35), (2.9, 3.6), sorted((z * 2.95, z * 3.15)), METAL)
    return lathe(s, (0, 7.6, 0), [(1.05, 0), (1.05, 22)], lambda i, k: shade(STEEL, 0.95 + 0.1 * (k % 2)), 14)


def hammer_gate():
    """Where a street leaves the town it passes under a hammer head as heavy as a house, chained up between two piers. Whoever comes in has
    to walk below its face. It has never been let down, and it is not said why it is kept hot. y = 0 is the road; its face hangs 25 over it."""
    s = Shape()
    for side in (-1, 1):
        x0 = side * GATE_HALF
        for i, (x, z, q, h) in enumerate(((0, 0, 3.4, 44), (-3.4, 2.4, 2.4, 37), (3.6, 2.2, 2.5, 34), (-3.2, -2.6, 2.4, 35), (3.4, -2.8, 2.4, 38), (0, 4.6, 2.2, 27), (0.4, -4.8, 2.2, 25), (6, -0.4, 2.1, 22), (5.4, 4.4, 1.8, 12), (-5.6 * side * side, 0, 1.6, 9))):
            column(s, x0 + side * x, z, q, -16, h, (STONE, ASH, STONE, SOOT)[i % 4], (-side * 0.6, 0), 14)
        for y in (9, 21.5):
            band(s, (x0 + side * 0.4, y, 0), (0, 1, 0), 6.9, 1.7, IRON, 14)
            for k in range(8):
                a = math.pi * k / 4
                stud(s, (x0 + side * 0.4 + math.sin(a) * 7.3, y, math.cos(a) * 7.3), 0.42, METAL)
    high, half = 40, GATE_HALF + 4.6  # two plate girders across, with stiffeners, and the caps they rest on
    for z in (-1, 1):
        slab(s, (-half, half), (high, high + 5), sorted((z * 1.7, z * 2.3)), IRON)
        for y in (high - 0.35, high + 5):
            slab(s, (-half, half), (y, y + 0.55), sorted((z * 0.9, z * 3.1)), shade(IRON, 1.2))
        for k in range(11):
            x = -half + 1 + (2 * half - 2) * k / 10
            slab(s, (x - 0.22, x + 0.22), (high + 0.2, high + 5), sorted((z * 2.3, z * 2.95)), shade(IRON, 0.9))
            if k < 10:
                stud(s, (x + half / 10, high + 2.5, z * 2.32), 0.4, METAL)
    for x in (-half + 3.6, half - 3.6):
        slab(s, (x - 3.4, x + 3.4), (high - 1.9, high - 0.4), (-3.8, 3.8), METAL)
    for x in (-9, 9):  # the winches the chains go up to
        band(s, (x, high + 7.4, 0), (1, 0, 0), 2.1, 3.4, OXIDE, 14)
        for a in (-1, 1):
            s.hull([(x + a * 2.1 + q, y, z) for q in (-0.25, 0.25) for y, z in ((high + 5.4, -2.6), (high + 5.4, 2.6), (high + 8.2, -0.9), (high + 8.2, 0.9))], METAL)
        for z in (-0.75, 0.75):
            chain(s, (x, high + 6.4, z), (x, 34.4, z), 0, 1.5, 3.0)
    # The hammer head.
    F.stack(s, (0, 25, 0), [(0, 25, 7.4, 1.0), (0.5, 26, 8.4, 1.0), (2.0, 26, 8.4, 1.0), (2.4, 24.4, 7.4, 1.0), (4.6, 23, 6.6, 1.2), (5.1, 24.6, 8.0, 1.0), (7.4, 24.6, 8.0, 1.0), (8.0, 22.4, 6.2, 1.0)], shade(SOOT, 1.35))
    for z in (-1, 1):
        slab(s, (-12.6, 12.6), (31, 31.6), sorted((z * 3.95, z * 4.2)), METAL)
        for k in range(8):
            stud(s, (-10.8 + k * 3.1, 31.3, z * 4.2), 0.4, METAL)
    for x in (-9, 9):
        F.stack(s, (x, 32.8, 0), [(0, 3.2, 3.4, 0.6), (1.2, 2.6, 2.8, 0.6), (1.9, 1.4, 2.2, 0.4)], METAL)
    for i in range(6):  # its face is cut in teeth
        for j in range(2):
            x, z = -10.2 + i * 4.08, -1.75 + j * 3.5
            s.hull([(x + a * w, y, z + b * w * 0.8) for a in (-1, 1) for b in (-1, 1) for y, w in ((25.05, 1.85), (24.2, 0.9))], shade(SOOT, 1.15))
    return s


def gate_light():
    """The heat still in the head: thin lines in its waist, before and behind."""
    s = Shape()
    for z in (-1, 1):
        for k in range(4):
            x = -8.6 + k * 5.7
            s.hull([(x + a * 2.3, y, z * q) for a in (-1, 1) for y in (28.0, 28.5) for q in (3.0, 3.68)], LIGHT)
    return s


GATE_HALF = 28.6  # a pier's middle from the middle of the road


# ---------------------------------------------------------------- goods in the yard and in the gaps between the houses
def slag_cart():
    """A tipping cart on four flanged wheels, its load crusted over. Pushed by one, as wide as a passage allows."""
    s = Shape()
    for x in (-0.95, 0.95):
        slab(s, (x - 0.16, x + 0.16), (0.9, 1.35), (-2.4, 2.4), IRON)
        for z in (-1.4, 1.4):
            band(s, (x * 1.12, 0.72, z), (1, 0, 0), 0.68, 0.34, STEEL, 12)
            ball(s, (x * 1.32, 0.72, z), 0.24, METAL, 6)
    for z in (-1.4, 1.4):
        s.beam((-1.1, 0.72, z), (1.1, 0.72, z), 0.24, SOOT, 5)
        s.hull([(x, y, z + q) for x, y in ((-0.5, 1.35), (0.5, 1.35), (0, 2.1)) for q in (-0.14, 0.14)], METAL)
    F.stack(s, (0, 1.5, 0), [(0, 1.0, 2.8, 0.3), (0.5, 1.7, 3.4, 0.35), (1.7, 2.5, 4.2, 0.4), (1.75, 2.75, 4.5, 0.4), (2.0, 2.75, 4.5, 0.4)], IRON)
    for z in (-1.2, 0, 1.2):
        for x in (-1, 1):
            s.beam((x * 0.95, 2.1, z), (x * 1.36, 3.3, z), 0.2, METAL)
    for k in range(9):
        s.rock((rng.uniform(-0.8, 0.8), 3.55, rng.uniform(-1.6, 1.6)), (1.1, 0.7, 1.1), (SOOT, 0x7E3428, UMBER)[k % 3], k, 8)
    F.bar(s, [(-0.7, 1.2, 2.4), (-0.7, 2.9, 3.4), (0.7, 2.9, 3.4), (0.7, 1.2, 2.4)], 0.12, STEEL, 6)
    for x in (-1.07, 1.07):  # the bit of rail it was left on
        slab(s, (x - 0.12, x + 0.12), (-0.5, 0.06), (-3.6, 3.6), RUST)
    for z in (-3, -1, 1, 3):
        slab(s, (-1.7, 1.7), (-4.4, -0.12), (z - 0.3, z + 0.3), WOOD)
    return s


def cooling_rack():
    """Bars set to cool, as high as an arm reaches: orange at the top, black at the foot. Its back is at z = -0.9."""
    s = Shape()
    for x in (-3.2, 0, 3.2):
        for z in (-0.75, 0.75):
            slab(s, (x - 0.14, x + 0.14), (-4.4, 6.6), (z - 0.14, z + 0.14), IRON)
        for y in (0.7, 2.6, 4.5):
            slab(s, (x - 0.2, x + 0.2), (y, y + 0.24), (-0.95, 0.95), shade(IRON, 1.2))
        s.beam((x, 6.5, -0.75), (x, 6.5, 0.75), 0.26, METAL)
    for y, hot in ((0.94, (SOOT, IRON)), (2.84, (0x5E3028, IRON)), (4.74, (0xB8502A, 0x8A3420))):
        for k in range(4):
            half, m = 3.9 - 0.4 * (k * 7 % 3), rng.uniform(-0.3, 0.3)
            slab(s, (m - half, m + half), (y, y + 0.38), (-0.68 + k * 0.42, -0.36 + k * 0.42), tone(hot[k % 2], 0.12))
    return s


def pig_stack():
    """Pig iron piled crosswise, a tub of quench water, a coil of chain and a sledge left leaning."""
    s = Shape()
    slab(s, (-2.6, 1.6), (-4.4, 0.15), (-0.95, 0.95), WOOD)
    for row in range(4):
        n = 5 if row % 2 else 3
        for k in range(n):
            y, c = 0.16 + row * 0.56, tone((STEEL, IRON, UMBER)[(k + row) % 3], 0.12)
            if row % 2:
                x = -2.2 + k * 0.82
                s.hull([(x + a * w, y + h, b * 0.85) for a in (-1, 1) for b in (-1, 1) for h, w in ((0, 0.36), (0.52, 0.26))], c)
            else:
                z = -0.58 + k * 0.58
                s.hull([(-0.55 + b * 1.95, y + h, z + a * w) for a in (-1, 1) for b in (-1, 1) for h, w in ((0, 0.27), (0.52, 0.19))], c)
    tub(s, (2.7, 0, 0), 0.9, 2.2)
    slab(s, (1.7, 3.6), (-4.4, 0.03), (-0.95, 0.95), ASH)
    for k in range(3):
        F.hoop(s, (-0.5, 2.42 + k * 0.2, 0), 0.5 - 0.06 * k, 0.24, 0.2, tone(IRON, 0.15), 9)
    s.beam((1.35, 0.1, 0.9), (1.2, 3.6, -0.2), 0.17, shade(WOOD, 1.4))
    return s.add(Shape().box((0, 0, 0), (1.1, 0.5, 0.5), IRON), (1.34, 0.3, 0.86), 20)


def pump():
    """Keeps the mains moving: a standing boiler with a fire door, a gauge, a hand wheel, and pipes that go down into the ground."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.25, -4.4), (1.25, 0.5), (1.05, 0.7), (1.05, 2.6), (1.15, 2.65), (1.15, 3.0), (1.05, 3.05), (1.05, 5.4), (1.2, 5.5), (1.2, 5.8), (0.8, 6.5), (0.34, 6.8), (0.34, 8.4), (0.5, 8.5), (0.5, 8.8)],
          lambda i, k: (ASH, ASH, tone(OXIDE, 0.06), METAL, METAL, METAL, tone(IRON, 0.06), METAL, METAL, IRON, IRON, IRON, METAL, METAL)[i], 14)
    slab(s, (-0.55, 0.55), (1.1, 2.1), (0.9, 1.2), IRON)
    slab(s, (-0.36, 0.36), (1.3, 1.9), (1.18, 1.26), 0xC85A24)
    band(s, (0.1, 4.3, 1.15), (0, 0, 1), 0.36, 0.3, METAL, 10)
    slab(s, (0.06, 0.12), (4.25, 4.55), (1.28, 1.34), OXIDE)
    for a in (-1, 1):
        F.bar(s, [(a * 0.9, 3.8, 0), (a * 1.9, 3.8, 0), (a * 2.3, 3.4, 0), (a * 2.3, -2, 0)], 0.3, UMBER, 8)
        band(s, (a * 2.3, 1.4, 0), (0, 1, 0), 0.42, 0.4, METAL, 8)
    F.hoop(s, (2.3, 2.6, 0.62), 0.55, 0.14, 0.14, OXIDE, 10, pitch=90)
    s.beam((2.3, 2.6, 0), (2.3, 2.6, 0.7), 0.16, METAL)
    for a in (-0.4, 0.4):
        s.beam((2.3 - a, 2.6 - abs(a), 0.69), (2.3 + a, 2.6 + abs(a), 0.69), 0.12, OXIDE)
    return s


def fill_lanes(kit, town):
    """Something with a use in every second gap between the houses, against one wall, so that a player still gets past and has cover."""
    for name, make in dict(SLAG_CART=slag_cart, COOLING_RACK=cooling_rack, PIG_STACK=pig_stack, PUMP=pump).items():
        kit.mesh(f"CW_{name}", make(), smooth=32 if name == "PUMP" else None)
    half = dict(SLAG_CART=1.4, COOLING_RACK=1.0, PIG_STACK=1.0, PUMP=1.35)
    count = 0
    for i, n in enumerate(lanes(town.plan["lots"])):
        if count >= 30:
            break
        spots = [(-11.4, 1 if i % 2 else -1)] + ([(-20, -1 if i % 2 else 1)] if n["wide"] > 11 and i % 3 == 0 else [])
        for j, (z, side) in enumerate(spots):
            name = ("PIG_STACK", "COOLING_RACK", "PUMP")[(i + j) % 3] if n["wide"] < 10.4 else ("SLAG_CART", "PUMP", "COOLING_RACK", "PIG_STACK")[(i + j) % 4]
            if n["wide"] - 2.8 - 2 * half[name] < 3.4:
                name = "PIG_STACK"
            if n["wide"] - 2.8 - 2 * half[name] < 3.4:  # too tight to get past it
                continue
            x = side * (min(n["wide"] / 2, 7) - 1.85 - half[name])  # off the wall by the depth of its stones
            along = name != "SLAG_CART"
            wide, deep = (1.0, 3.2) if along else (1.3, 2.4)
            y = [ground(*lane_point(n, x + a * wide, z + b * deep)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            if max(y) - min(y) > 2.6:
                continue
            kit.place(f"CW_{name}", *lane_point(n, x, z), n["yaw"] + (-90 * side if along else 0), y=max(y) + 0.55)
            count += 1
    return count


def furnish_yard(kit, town):
    """Racks, pigs and carts round the casting beds before the forge."""
    front, out = town.long - town.forge["deep"] / 2, 0
    for name, e, n, r, spin in (("SLAG_CART", front - 34, 30, 3.4, 0), ("SLAG_CART", front - 34, -30, 3.4, 0), ("COOLING_RACK", front - 7, 33, 3.6, 180), ("COOLING_RACK", front - 7, -33, 3.6, 180), ("PIG_STACK", front - 38, 22, 3.2, 90), ("PIG_STACK", front - 38, -22, 3.2, 90)):
        for d in sorted(((a, b) for a in range(-15, 16, 3) for b in range(-24, 25, 3)), key=lambda q: math.hypot(*q)):
            p = town.at(e + d[0], n + d[1])
            if town.free(p, r) and abs(town.across(p)) > 15 + r:
                y = [ground(*(p + way(a) * r * 0.7)) for a in range(0, 360, 60)]
                kit.place(f"CW_{name}", *p, face(town.axis) + spin, y=max(y) + 0.1)
                town.take(p, r)
                out += 1
                break
    return out


def raise_gates(kit, town, lines):
    """One hammer gate at the outer end of each street, past the last lot and square to the road."""
    kit.mesh("CW_GATE", hammer_gate())
    kit.mesh("CW_GATE_GLOW", gate_light(), solid=False, effect="Embers", emit=(0, 25, 0))
    kit.fit("CW_GATE", "CW_GATE_GLOW")
    lots, out = np.array([h["at"] for h in town.plan["lots"]]), []
    for leg, half, _ in town.streets():
        line, ahead = street_line(leg)
        last = max(i for i, p in enumerate(line) if np.hypot(*(lots - p).T).min() < half + 34)
        ends = [np.hypot(*(line - points[-1][[0, 2]]).T) for points in lines[1:]]  # the pipe of this street must have come down before
        last = max(last, *(int(e.argmin()) + 18 for e in ends if e.min() < half + 20))
        for k in range(last + 6, len(line) - 1):
            across = np.array((-ahead[k][1], ahead[k][0]))
            if all(town.free(line[k] + across * a * GATE_HALF, 7.6, road=-0.4) for a in (-1, 1)):
                kit.place("CW_GATE", *line[k], face(ahead[k]), y=float(ground(*line[k])) + 0.4)
                for a in (-1, 1):
                    town.take(line[k] + across * a * GATE_HALF, 7.6)
                out.append([round(float(v), 1) for v in line[k]])
                break
    print("GATES", out, "half road", [h for _, h, _ in town.streets()], flush=True)


def chain(s, a, b, sag=0.0, size=0.6, link=1.7):
    """Iron links from a to b, hanging by sag in the middle."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(3, round(float(np.linalg.norm(b - a)) / link))
    row = [a + (b - a) * k / n - (0, 4 * sag * k / n * (1 - k / n), 0) for k in range(n + 1)]
    for k, (p, q) in enumerate(itertools.pairwise(row)):
        s.beam(p, q, size if k % 2 else size * 0.55, SOOT if k % 2 else METAL)
    return s


FIGURE = (  # who was cast: lines of x, z, half width along the mould, feet first
    [(-11.6, 1.5, 0.75), (-10.4, 1.3, 0.55), (-6, 1.35, 0.95), (-4.8, 1.3, 0.8), (0.4, 1, 1.35)],
    [(-11.6, -1.7, 0.75), (-10.4, -1.4, 0.55), (-6, -1.45, 0.95), (-4.8, -1.3, 0.8), (0.4, -1, 1.35)],
    [(-0.6, 0, 1.9), (2.6, 0, 1.6), (6, 0, 2.4), (7.8, 0, 2.5), (8.6, 0, 0.9)],
    [(8.2, 0, 0.75), (9.4, 0, 0.8), (10.4, 0, 1.15), (11.4, 0, 1.0), (12, 0, 0.3)],
    [(7.6, 2.4, 0.8), (4, 3.4, 0.66), (0.8, 3.7, 0.55), (-1.4, 3.6, 0.6), (-2.2, 3.5, 0.2)],
    [(7.6, -2.4, 0.8), (4, -3.4, 0.66), (0.8, -3.9, 0.55), (-1.4, -4, 0.6), (-2.2, -4, 0.2)])


def mould():
    """A mould as long as three men. It was found open and empty one morning, with footprints leading away from it."""
    s = Shape()
    outline = [(-14, -3.6), (-11.6, -6.6), (10.4, -6.8), (14, -4), (14.4, 3.4), (11, 6.6), (-10.6, 6.4), (-14, 3.6)]
    for k, (grow, a, b) in enumerate(((1, -2.5, 2.6), (0.97, 2.4, 3))):
        s.hull([(x * grow, y, z * grow) for x, z in outline for y in (a, b)], shade(STONE, 1.1 if k else 0.95))
    for x in (-9, 3, 10):  # its straps, let go
        for side in (-1, 1):
            slab(s, (x - 0.7, x + 0.7), (0.2, 3.25), (side * 6.75 - 0.35, side * 6.75 + 0.35), METAL)
            slab(s, (x - 0.7, x + 0.7), (2.8, 3.3), (min(side * 5.4, side * 7), max(side * 5.4, side * 7)), METAL)
    for line in FIGURE:
        swept(s, [(x, 3.0, z, w, 0.09) for x, z, w in line], 8, DEEP, 10, (0, 0, 1))
    lid = Shape()  # the other half, pushed off from inside and leaning on what it broke
    lid.hull([(x * k, y, z * k) for x, z in outline for y, k in ((0, 0.97), (0.5, 1), (2.8, 1), (3.2, 0.97))], shade(STONE, 1.02))
    for line in FIGURE:
        swept(lid, [(x, 0, z, w, 0.12) for x, z, w in line], 8, DEEP, 10, (0, 0, 1))
    n = len(s.verts)
    s.verts += [(x + 1.6, z * 0.92 - y * 0.38 + 5.4, -9.8 - y * 0.92 - z * 0.38) for x, y, z in lid.verts]
    s.faces += [tuple(n + i for i in f) for f in lid.faces]
    s.colors += lid.colors
    for k, x in enumerate((-9, -5.4, -1, 4, 8.6)):
        column(s, x, -14.4 - (k % 2), 1.8, -3, 3.4 + 2.2 * (k % 3), (STONE, ASH, SOOT)[k % 3], (0, -0.8))
    for k, (x, z, r) in enumerate(((-16, 5, 1.1), (15.8, 6.4, 0.9), (6, 9.4, 1.2), (-6.4, 9, 0.7), (16.4, -7.6, 1.5))):
        s.rock((x, r * 0.3, z), (r * 2.4, r * 1.6, r * 2), (STONE, SOOT)[k % 2], k + 3, 12)
    return s


def mould_light():
    """What stayed behind in the hollow is still hot along its edges."""
    s = Shape()
    for x, z, w in ((-11.4, 1.5, 0.4), (-11.4, -1.7, 0.4), (-2, 3.55, 0.3), (-2, -4, 0.3)):
        swept(s, [(x - 0.4, 3.05, z, 0.1, 0.08), (x + 0.3, 3.05, z, w, 0.08), (x + 1.7, 3.05, z, w * 0.5, 0.08), (x + 3, 3.05, z, 0.05)], 6, LIGHT, 8, (0, 0, 1))
    return s


def footprints(dark, light, start, end):
    """Bare feet, longer than an arm, burnt into the ground from the mould towards the square. The last one still glows."""
    run = float(np.hypot(*(end - start)))
    d = (end - start) / run
    n = np.array((-d[1], d[0]))
    steps = int(run / 5.6)
    for k in range(steps):
        p, side = start + d * (k + 0.5) * 5.6, 1 if k % 2 else -1
        for s, small, up, c in ((dark, 1, 0.24, DEEP), *(((light, 0.62, 0.34, shade(LIGHT, 0.9)),) if k >= steps - 2 else ())):
            for ahead, long, wide in ((0.65, 1.35, 0.85), (-1.35, 0.75, 0.62)):
                rim = [p + n * side * 1.7 + d * (ahead + math.cos(a) * long * small) + n * math.sin(a) * wide * small for a in (2 * math.pi * j / 9 for j in range(9))]
                pts = [(q[0], float(ground(*q)) + h, q[1]) for h in (-0.2, up) for q in rim]
                s.poly(pts, [(j + 9, (j + 1) % 9 + 9, (j + 1) % 9, j) for j in range(9)] + [tuple(range(17, 8, -1))], c)


def bound_stone():
    """Basalt that did not stop when it was told. They have chained it, and one of the chains has already gone."""
    s = Shape()
    for k in range(13):
        a, q = 2.4 * k, 0.95 * math.sqrt(k) * 1.15
        x, z = math.sin(a) * q, math.cos(a) * q
        column(s, x, z, 1.35, -5, 19.5 - 1.15 * k + rng.uniform(-1, 1), (SOOT, STONE, ASH)[k % 3], (x * 0.75 + 0.8, z * 0.75), 4)
    for y, r in ((4.4, 5.6), (8, 6.2)):
        lathe(s, (0.2, y, 0), [(r - 1.3, -0.8), (r, -0.7), (r, 0.7), (r - 1.3, 0.8)], METAL, 10)
    for k in range(4):
        a = math.pi * (k + 0.5) / 2
        x, z = math.sin(a), math.cos(a)
        foot = Shape()
        foot.hull([(p * w, y, q * w) for p in (-1.3, 1.3) for q in (-1.3, 1.3) for y, w in ((-4, 1.2), (1.5, 1), (2, 0.8))], UMBER)
        s.add(foot, (x * 9.6, 0, z * 9.6), 45 + 90 * k)
        if k == 2:  # the one that went
            chain(s, (x * 9.6, 1.9, z * 9.6), (x * 7.2 + 1.4, 0.35, z * 7.2 - 1.2), 0.2)
            chain(s, (x * 6.1, 8, z * 6.1), (x * 6.6, 2.6, z * 6.6), 0)
        else:
            chain(s, (x * 6.1, 8, z * 6.1), (x * 9.6, 1.9, z * 9.6), 0.25)
    for k in range(9):  # the paving it has lifted
        a = 2 * math.pi * k / 9 + 0.2
        one = Shape()
        w, t = rng.uniform(1.1, 1.7), rng.uniform(0.5, 1.5)
        one.hull([(x * w, y + (t if z < 0 else 0), z * 1.3) for x in (-1, 1) for z in (-1, 1) for y in (-0.5, 0.25)], tone(STONE, 0.14))
        s.add(one, (math.sin(a) * 6.6, 0, math.cos(a) * 6.6), math.degrees(a))
    return s


def bound_light():
    s = Shape()
    for k in range(7):  # seams low down, where it is still coming up
        a = 2 * math.pi * k / 7
        x, z = math.sin(a), math.cos(a)
        s.hull([(x * q + z * w, y, z * q - x * w) for q, y, w in ((4.7, -0.5, 0.35), (4.7, -0.5, -0.35), (5.6, 0.32, 0.3), (5.6, 0.32, -0.3), (4.4, 2.6 + (k % 3) * 0.5, 0))], LIGHT)
    return s


def hammer_row():
    """One hammer stands here for every smith the forge has kept. They face the door, and somebody oils the handles."""
    s = Shape()
    slab(s, (-4.5, 4.5), (-2, 0.7), (-1.5, 1.5), STONE)
    slab(s, (-4.2, 4.2), (0.6, 1.2), (-1.2, 1.2), ASH)
    slab(s, (-4.4, 4.4), (3.3, 3.75), (-1.05, -0.65), METAL)
    for x in (-4.1, 4.1):
        slab(s, (x - 0.35, x + 0.35), (0.5, 4.2), (-1.2, -0.5), SOOT)
    for k in range(7):
        x, high = -3.3 + k * 1.1, 4.3 + 0.5 * math.sin(k * 2.3)
        if k == 4:  # taken up again
            continue
        slab(s, (x - 0.36, x + 0.36), (1.15, 1.95), (-0.55, 0.85), tone((ASH, SOOT, STONE)[k % 3], 0.1))
        s.beam((x, 1.8, 0.15), (x, high, -0.5), 0.26, shade(WOOD, 1.1 + 0.08 * (k % 3)), 6)
    for k, x in enumerate((-5.4, 5.3)):
        column(s, x, -0.4, 0.9, -3, 2.2 + 1.7 * k, (STONE, SOOT)[k], (0, -0.3))
    return s


def stop_hand():
    """The land was told to keep the mountain out, and it did so in its own way: a hand of basalt, palm to the volcano (+Z). It has lost a finger."""
    s = Shape()

    def rock(i, k):
        return tone((shade(ASH, 1.18), ASH, shade(ASH, 1.06))[(i // 2 + k) % 3], 0.05)
    swept(s, [(0, -34, -2, 11, 9), (0, -12, -1, 9, 7.4), (0, 2, 0, 7.4, 5.6), (0, 9, 0.2, 7.8, 5.2), (0, 18, 0.4, 10.6, 5), (0, 27, 0, 12, 4.4), (0, 32, -0.6, 11.4, 3.4), (0, 34.4, -0.8, 9, 2)], 14, rock, 12)
    fingers = ((-9, 30, -13.4, 50, 2.7, 1), (-3.2, 32.4, -4.6, 57.5, 2.9, 1), (3, 32.4, 4.4, 55.5, 2.8, 0.52), (8.8, 30.4, 13, 46.5, 2.4, 1))
    for x0, y0, x1, y1, r, left in fingers:
        rows = []
        for t, w, bend in ((0, 1.08, 0), (0.18, 1.02, 0.3), (0.36, 1.1, -0.4), (0.52, 0.98, 0), (0.7, 1.0, 0.7), (0.88, 0.86, 2.2), (0.97, 0.66, 3.2), (1, 0.4, 3.6)):  # it bends its fingers forward
            if t <= left:
                rows.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, -0.6 + bend, r * w, r * w * 0.95))
        swept(s, rows, 9 if left == 1 else 5, rock, 7)
        if left < 1:  # broken: the stone inside is paler
            x, y, z = rows[-1][:3]
            s.hull([(x + math.sin(a) * r * 0.9, y - 0.4, z + math.cos(a) * r * 0.85) for a in (k * 1.05 for k in range(6))] + [(x - 1, y + 1.8, z - 0.6), (x + 0.9, y + 0.7, z + 0.9)], shade(BONE, 1.05))
    swept(s, [(8.4, 12, 0.6, 3.6, 3.2), (13, 17, 1.6, 3.4, 3), (17, 23.4, 2.6, 2.9, 2.7), (19, 29.4, 3.4, 2.7, 2.4), (20, 34, 4.4, 1.9, 1.7), (20.2, 35.6, 4.8, 0.8, 0.8)], 9, rock, 7)
    for a in (0.7, 2.5, 3.8, 5.6):  # they have chained it as well, to be sure
        x, z = math.sin(a), math.cos(a)
        chain(s, (x * 7.6, 3, z * 5.8), (x * 17, -16, z * 14), 1.5, 1.3, 2.6)
    lathe(s, (0, 3, 0), [(7.9, -1.2), (8.6, -1), (8.6, 1), (7.9, 1.2)], METAL, 14)
    for k in range(12):
        a = 2 * math.pi * k / 12
        column(s, math.sin(a) * 10.4, math.cos(a) * 8.6 - 1, 2.1, -32, -7 + 5 * ((k * 5) % 12) / 12, (SOOT, STONE, UMBER)[k % 3], (math.sin(a), math.cos(a)), -20)
    # The wave it caught, turned to a crust where it touched the stone.
    for k, (x, y, r) in enumerate(((-5, 17, 4.4), (1, 21.6, 5.2), (6.2, 16.4, 4), (-1.6, 12.4, 3.6), (-7.4, 24, 3.2), (6.6, 25.6, 3))):
        s.rock((x, y, 5.4), (r * 2, r * 1.7, 4.4), (SOOT, UMBER)[k % 2], k + 5, 22)
    return s


def hand_light():
    s = Shape()
    for x0, x1, y, w in ((-5.4, -8, 19, 1.2), (0.6, 1.4, 23, 1.7), (6.6, 8.6, 18, 1.1)):  # what is left of the wave runs off to the gutter
        swept(s, [(x0, y + 2, 6.6, w * 0.5, 0.5), (x0, y - 3, 8.1, w, 0.8), ((x0 + x1) / 2, y * 0.42, 8.2, w * 0.75, 0.7), (x1, -4, 9.2, w * 0.9, 0.7), (x1, -14, 10.4, w * 1.4, 0.8)], 10, lambda i, k: shade(LIGHT, (1, 1.14, 0.88)[(i + k) % 3]), 10)
    return s


def wonders(kit, town, lines, at, ys, forge_y):
    """Places the stories where the square and the streets leave room, nearest to where each is best seen."""
    light = Shape()
    base = town.centre

    def find(e, n, r, aside=6):
        want = town.at(e, n)
        spots = [want + np.array((x, z)) for x in range(-90, 91, 3) for z in range(-90, 91, 3)]
        for p, uneven, r in ((p, u, w) for u, w in ((2.6, r), (4.5, r), (4.5, r * 0.8)) for p in sorted(spots, key=lambda q: np.hypot(*(q - want)))):
            seen = all(abs((face(p - base) - face(h - base) + 180) % 360 - 180) > aside for h, _, _ in town.horns)
            if seen and np.hypot(*(p - base)) > CROWD + r and town.free(p, r, road=1.5):
                under = [float(ground(*(p + way(a) * d))) for a in range(0, 360, 45) for d in (r * 0.45, r * 0.8)]
                if max(under) - min(under) < uneven:
                    town.take(p, r)
                    return p, sum(under) / len(under)
        print("NO ROOM", e, n, r, flush=True)
        return None

    def stage(name, glow, spot, yaw):
        if not spot:
            return
        p, y = spot
        kit.place(name, *p, yaw, y=y)
        if glow:
            light.add(glow, (p[0], y, p[1]), yaw)
    kit.mesh("CW_GREAT_ANVIL", great_anvil(), smooth=45)
    kit.mesh("CW_STEAM_FRAME", steam_frame(), smooth=32, effect="Steam", emit=(0, 49.6, 0))
    kit.mesh("CW_TUP", tup(), solid=False, anim="Slam")
    kit.fit("CW_GREAT_ANVIL", "CW_STEAM_FRAME")
    kit.fit("CW_GREAT_ANVIL", "CW_TUP", (0, 9.1, 0))
    kit.mesh("CW_EMPTY_MOULD", mould())
    kit.mesh("CW_BOUND_STONE", bound_stone(), effect="Steam", emit=(0, 1, 0))
    kit.mesh("CW_HAMMER_ROW", hammer_row())
    kit.mesh("CW_STOP_HAND", stop_hand())
    placed = {}
    for name, glow, e, n, r, spin in (("CW_GREAT_ANVIL", anvil_light(), 50, -66, 17, 0), ("CW_EMPTY_MOULD", mould_light(), 56, 66, 16, 0), ("CW_BOUND_STONE", bound_light(), 96, 118, 10.6, 0)):
        spot = find(e, n, r, 15 if name == "CW_BOUND_STONE" else 6)
        yaw = face(base - spot[0]) + spin if spot else 0
        stage(name, glow, spot, yaw)
        placed[name] = spot
        if name == "CW_GREAT_ANVIL" and spot:
            town.take(spot[0], 20)  # the steam hammer's gallery reaches further than the anvil
    spot = find(town.long - town.forge["deep"] / 2 - 6, 29, 4.6) or find(town.long - 50, -29, 4.6)
    stage("CW_HAMMER_ROW", None, spot, face(-town.axis))
    placed["CW_HAMMER_ROW"] = spot
    # The hand stands before the middle of the wall.
    mid = min((i for i in range(len(at)) if i % 5 == 4), key=lambda i: abs(i - len(at) / 2))  # halfway between two ploughs
    out, big = (at[mid] - base) / np.hypot(*(at[mid] - base)), 1.45
    p = at[mid] + out * 30
    kit.place("CW_STOP_HAND", *p, face(out), y=ys[mid] + 5, scale=big)
    light.add(hand_light(), (p[0], ys[mid] + 5, p[1]), face(out), big)
    placed["CW_STOP_HAND"] = (p, ys[mid])
    middle = np.array((base[0], forge_y, base[1]))
    if placed["CW_EMPTY_MOULD"]:
        dark, p = Shape(), np.array(placed["CW_EMPTY_MOULD"][0])
        d = (base - p) / np.hypot(*(base - p))
        footprints(dark, light, p + d * 10, base + -d * (CROWD - 3))
        for k in np.arange(12, np.hypot(*(base - p)) - CROWD, 4):  # nothing may stand in this path
            town.take(p + d * k, PATH)
        dark.verts = [tuple(np.array(v) - middle) for v in dark.verts]
        kit.mesh("CW_FOOTPRINTS", dark, solid=False)
        kit.place("CW_FOOTPRINTS", *base, 0, y=forge_y)
    light.verts = [tuple(np.array(v) - middle) for v in light.verts]
    kit.mesh("CW_WONDER_GLOW", light, solid=False, anim="Flicker")
    kit.place("CW_WONDER_GLOW", *base, 0, y=forge_y)
    return placed


# ---------------------------------------------------------------- where the works meet the ground
def flag(s, x, z, r, color, high=0.16):
    """A loose flat stone set into the earth, its edge worn down."""
    n, a0, pts = int(rng.integers(5, 8)), rng.uniform(0, 6.3), []
    if n > 6:
        n = 6
    wide = [r * rng.uniform(0.72, 1.1) for _ in range(n)]
    for k, up in ((1.0, -0.12), (0.8, high)):
        for i in range(n):
            a = a0 + 2 * math.pi * i / n
            px, pz = x + math.sin(a) * wide[i] * k * 1.25, z + math.cos(a) * wide[i] * k
            pts.append((px, float(ground(px, pz)) + up, pz))
    c = tone(color, 0.12)
    return s.poly(pts, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))], [shade(c, 0.88)] * n + [shade(c, 1.1)])


def tuft(s, x, z, size, bloom):
    """Ember grass: stiff ash-coloured blades, a few with a scorched tip."""
    y, n = float(ground(x, z)) - 0.15, int(rng.integers(4, 7))
    for k in range(n):
        a, lean, h = 2 * math.pi * k / n + rng.uniform(-0.4, 0.4), rng.uniform(0.25, 0.9) * size, size * rng.uniform(1.1, 2)
        dx, dz, w = math.sin(a), math.cos(a), 0.17 * size
        root, tip = np.array((x + dx * 0.25 * size, y, z + dz * 0.25 * size)), np.array((x + dx * (0.25 * size + lean), y + h, z + dz * (0.25 * size + lean)))
        pts = [root + (dz * w, 0, -dx * w), root - (dz * w, 0, -dx * w), root + (dx * w, 0, dz * w), tip]
        c = SOOT if bloom and k % 2 == 0 else (shade(BONE, 0.78), shade(UMBER, 1.35), shade(BONE, 0.62))[k % 3]
        s.poly(pts, [(0, 1, 3), (1, 2, 3), (2, 0, 3)], tone(c, 0.1))


def earth(kit, town, at, placed):
    """What the wall has shed, and a few tufts. The streets and the square have their own paving, city_cinder_quay_streets."""
    grass, base = Shape(), float(ground(*town.centre))

    def clear(p, r=0.4):  # not inside a building, and not in the steps before it
        for h in [*town.plan["lots"], town.forge]:
            x, _, z = turn((p[0] - h["at"][0], 0, p[1] - h["at"][1]), -h["yaw"])
            if abs(x) < h["wide"] / 2 + r + 1 and -h["deep"] / 2 - r - 1 < z < h["deep"] / 2 + r + (9 if h is town.forge else 15):
                return False
        return True
    heavy = [(p, r) for p, r in town.used if r >= 3]

    def standing(p, r=0.0):
        return any(np.hypot(p[0] - q[0], p[1] - q[1]) < d * 0.72 + r for q, d in town.used)

    def lay(name, shape):
        shape.verts = [(a - town.centre[0], b - base, c - town.centre[1]) for a, b, c in shape.verts]
        kit.mesh(name, shape, solid=False)
        kit.place(name, *town.centre, 0, y=base)
    for p, r in town.used:  # a few stiff tufts where the paving stops
        if r != PATH:
            for _ in range(2 if r < 3 else 4):
                q = np.array(p) + way(rng.uniform(0, 360)) * (r * 1.12 + rng.uniform(0.5, 2.2))
                if town.off_road(q) > 0.5 and clear(q) and paving(*q) < -1:
                    tuft(grass, *q, rng.uniform(0.7, 1.4), rng.random() < 0.4)
    s = Shape()
    for i, p in enumerate(at):  # the wall has shed pieces of itself on both sides
        out = (p - town.centre) / np.hypot(*(p - town.centre))
        across = np.array((out[1], -out[0]))
        for k in range(5):
            inner = k < 4
            q = p + across * rng.uniform(-12.5, 12.5) + out * (-rng.uniform(10.6, 15) if inner else rng.uniform(16.5, 22))
            y, r = float(ground(*q)), rng.uniform(0.8, 1.9)
            if k % 3 == 0:
                s.rock((q[0], y + r * 0.25, q[1]), (r * 2.6, r * 1.9, r * 2.2), tone((STONE, SOOT, ASH)[k % 3]), i * 9 + k, 11)
            elif k % 3 == 1:
                stub = Shape()
                column(stub, 0, 0, r, -2, r * 1.2 + rng.uniform(0, 1.6), (ASH, RUST, STONE)[i % 3], (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6)))
                s.add(stub, (q[0], y, q[1]))
            else:
                flag(s, *q, r, STONE, 0.3)
        for k in range(2):
            q = p + across * rng.uniform(-13, 13) - out * rng.uniform(10.8, 17)
            tuft(grass, *q, rng.uniform(0.9, 1.6), k == 0)
    lay("CW_EARTH_WALL", s)
    lay("CW_EMBER_GRASS", grass)


# ---------------------------------------------------------------- the set
def raise_forge(kit, town):
    f = town.forge
    y = max(f["floor"], f["high"]) + 0.4
    deep = y - f["low"] + 7
    for name, shape, more in (("FOOT", forge_foot(deep), {}), ("FLOOR", forge_floor(), {}), ("SIDE", forge_side(), {}), ("BACK", forge_back(), {}), ("JAMB_LEFT", forge_jamb(-1), {}),
                              ("JAMB_RIGHT", forge_jamb(1), {}), ("LINTEL", forge_lintel(), {}), ("ROOF", forge_roof(), {}), ("HORN", forge_horn(), {}), ("CRUCIBLE", crucible(), dict(smooth=32)),
                              ("CRUCIBLE_GLOW", crucible_light(), dict(solid=False, anim="Flicker", effect="Embers", emit=(0, 14, 0))),
                              ("HEART_GLOW", heart_pour(), dict(solid=False, anim="Pulse", effect="Glow", emit=(0, 6, 0))), ("BASIN", basin(), dict(smooth=32)),
                              ("CHIMNEY", chimney(), dict(smooth=32, effect="Smoke", emit=(0, 122, 0))), ("DOOR", forge_door(), {}), ("FITTINGS", fittings(), {}),
                              ("GALLERY", gallery(), {}), ("GALLERY_STAIR", gallery_stair(), {}), ("SEAMS_GLOW", seams(deep), dict(solid=False, effect="Glow", emit=(0, 20, 0)))):
        kit.mesh(f"CW_FORGE_{name}", shape, **more)
    kit.mesh("CW_HAMMER", hammer())
    kit.mesh("CW_HAMMER_HEAD", hammer_head(), solid=False, anim="Slam")
    kit.fit("CW_HAMMER", "CW_HAMMER_HEAD", (0, 5.4, 0))

    def put(name, at=(0, 0, 0), yaw=0.0, scale=1.0):
        p = turn(at, f["yaw"])
        kit.place(name, f["at"][0] + p[0], f["at"][1] + p[2], f["yaw"] + yaw, y=y + p[1], scale=scale)
    for name in ("FOOT", "FLOOR", "BACK", "JAMB_LEFT", "JAMB_RIGHT", "LINTEL", "ROOF", "HEART_GLOW", "BASIN", "FITTINGS", "GALLERY", "GALLERY_STAIR", "SEAMS_GLOW"):
        put(f"CW_FORGE_{name}")
    for turned in (0, 180):
        put("CW_FORGE_SIDE", (27.2 if turned == 0 else -27.2, 0, 0), turned)
        put("CW_FORGE_HORN", yaw=turned)
    for name in ("CW_FORGE_CRUCIBLE", "CW_FORGE_CRUCIBLE_GLOW"):
        put(name, (0, BOWL, 0))
    for x, k in STACKS:
        put("CW_FORGE_CHIMNEY", (x, 0, -26.6), scale=k)
    put("CW_FORGE_DOOR", (-DOOR - 0.9, 0, 27), 83)
    put("CW_FORGE_DOOR", (DOOR + 0.9, 0, 27), 97)
    for x, z, turned in ((-19.8, 11, 90), (-19.8, -9.6, 90), (13.6, 13.6, 180)):
        put("CW_HAMMER", (x, 0, z), turned)
    # Steps down to the square, as many as its ground asks for.
    front = [turn((x, 0, z), f["yaw"]) for x in (-14, 0, 14) for z in (36, 39, 42)]
    low = min(ground(f["at"][0] + p[0], f["at"][1] + p[2]) for p in front)
    kit.mesh("CW_FORGE_STEPS", forge_steps(y - low))
    put("CW_FORGE_STEPS")
    return y


def raise_wall(kit, town):
    pieces = town.plan["walls"]
    at = [np.array(w["at"]) for w in pieces]
    half = float(np.median([np.hypot(*(b - a)) for a, b in itertools.pairwise(at)])) / 2 + 0.03
    bend = math.tan(math.radians(float(np.median([abs((b["yaw"] - a["yaw"] + 180) % 360 - 180) for a, b in itertools.pairwise(pieces)])) / 2))
    for name, crown, prow in (("A", 41, False), ("B", 48, False), ("C", 44, True)):
        kit.mesh(f"CW_WALL_{name}", wall(half, bend, crown, prow))
    kit.mesh("CW_WALL_GLOW", wall_light(half, bend), solid=False)
    kit.mesh("CW_WALL_STAIR", wall_stair())
    for name in "ABC":
        kit.fit(f"CW_WALL_{name}", "CW_WALL_GLOW")
    # The walk may only step a little from piece to piece, so high ground carries its neighbours up with it.
    ys = [max(o["high"] - RISE * abs(i - j) for j, o in enumerate(pieces)) for i in range(len(pieces))]
    ys = [y + 0.13 * (i % 2) for i, y in enumerate(ys)]
    spots = {round(len(pieces) * t) for t in (0.18, 0.5, 0.82)}
    for i, (w, p) in enumerate(zip(pieces, at)):
        assert ys[i] - WALL_FOOT < w["low"] - 3, (w, ys[i], "its foot is too short")
        out = p - town.centre
        yaw = w["yaw"] if way(w["yaw"]) @ out > 0 else w["yaw"] + 180  # the plan's yaw may point either way; columns lean away from the town
        kit.place(f"CW_WALL_{'C' if i % 5 == 2 else 'AB'[i % 2]}", *p, yaw, y=ys[i])
        if i in spots:
            kit.place("CW_WALL_STAIR", *(p - way(yaw) * 8.8), yaw, y=ys[i])
    return at, ys


def raise_square(kit, town, forge_y):
    base = float(ground(*town.centre))
    # Three horns as evenly round the square as its roads allow.
    ring = [a for a in range(0, 360, 3) if town.free(town.centre + way(a) * HEART_FROM, 5.4, road=0) and town.free(town.centre + way(a) * (HEART_FROM + 6), 3.6, road=0)]

    def fit(c):
        """The widest gaps between them, and two that mirror each other beside the way to the forge."""
        off = [(a - face(town.axis) + 180) % 360 - 180 for a in c]
        return min((b - a) % 360 for a, b in zip(c, (*c[1:], c[0]))) - 0.7 * min(abs(a + b) for a, b in itertools.combinations(off, 2))
    three = max(itertools.combinations(ring, 3), key=fit)
    print("HORNS", three, "of", ring, flush=True)
    kit.mesh("CW_TALON", talon())
    kit.mesh("CW_HEART_CAGE", heart_cage(), solid=False, anim="Spin")
    kit.mesh("CW_HEART_GLOW", heart_core(), solid=False, anim="Pulse", effect="Lamp")
    heart = np.array((town.centre[0], base + HEART_UP, town.centre[1]))
    for a in three:
        p = town.centre + way(a) * HEART_FROM
        kit.place("CW_TALON", *p, a + 180, y=base)
        town.horns.append((p, base, a + 180))
        town.take(p, 6)
    for name in ("CW_HEART_CAGE", "CW_HEART_GLOW"):
        kit.place(name, *town.centre, 0, y=heart[1])
    # Beds and cranes on both sides of the way to the forge.
    front = town.long - town.forge["deep"] / 2
    kit.mesh("CW_BED", bed())
    kit.mesh("CW_BED_GLOW", bed_light(), solid=False, anim="Flicker", effect="Embers")
    kit.fit("CW_BED", "CW_BED_GLOW")
    kit.mesh("CW_CRANE", crane())
    yaw = face(town.axis)
    for side in (-1, 1):
        p, q = town.at(front - 20, side * 24), town.at(front - 20, side * (24 + JIB))
        under = [ground(*town.at(front - 20 + e, side * 24 + n)) for e in (-10, 0, 10) for n in (-5, 5)]
        kit.place("CW_BED", *p, yaw, y=max(under) + 0.1)
        kit.place("CW_CRANE", *q, face(p - q), y=float(ground(*q)))
        town.take(p, 11)
        town.take(q, 9.5)  # and its counterweight behind it
    stones, light = pavement(town.centre, base)
    kit.mesh("CW_PAVEMENT", stones, solid=False)
    kit.mesh("CW_PAVEMENT_GLOW", light, solid=False, anim="Pulse")
    for name in ("CW_PAVEMENT", "CW_PAVEMENT_GLOW"):
        kit.place(name, *town.centre, 0, y=base)
    return heart


def alive(light, spine, foot, y, yaw, scale=1.0):
    """Seams of magma up a horn, on the sides that face the street. They are part of the one mesh of light over the town."""
    one = Shape()
    for angle, a, b in ((225, 0.16, 0.76), (315, 0.24, 0.7)):
        vein(one, spine, 10, angle, 0.9, 0.14, a, b)
    light.add(one, (foot[0], y, foot[1]), yaw, scale)


def run_pipes(kit, town, heart, forge_y):
    """The forge feeds the heart, the heart feeds both streets, and each street's pipe ends at a wellhead."""
    kit.mesh("CW_CLAW", claw())
    kit.mesh("CW_BANNER", banner(), solid=False, anim="Sway", smooth=32)
    kit.mesh("CW_WELLHEAD", wellhead(), effect="Steam", emit=(0, 16, 0))
    light, count = Shape(), 0
    for p, y, yaw in town.horns:
        alive(light, TALON, p, y, yaw)
    mouth = town.at(town.long - 34, 0)
    mouth = np.array((mouth[0], forge_y + 41.5, mouth[1]))
    d = (heart - mouth) / np.linalg.norm(heart - mouth)
    lines = []
    middle, big = mouth + (heart - mouth) * 0.36, 1.5
    for side in (1, -1):  # one tall claw halfway to the forge
        foot = town.at((np.array((middle[0], middle[2])) - town.centre) @ town.axis, side * REACH * big)
        if town.free(foot, 4.6):
            kit.place("CW_CLAW", *foot, face(np.array((middle[0], middle[2])) - foot), y=middle[1] - PIPE_UP * big, scale=big)
            alive(light, CLAW, foot, middle[1] - PIPE_UP * big, face(np.array((middle[0], middle[2])) - foot), big)
            town.take(foot, 5)
            break
    lines.append([mouth, middle, heart - d * CAGE])
    for leg, half, _ in town.streets():
        claws, line, ahead = claws_along(town, leg, half)
        points = [heart]
        for k, side, foot, over, to in claws:
            y = max(ground(*over), ground(*foot) - 0.5)
            points.append(np.array((over[0], y + PIPE_UP, over[1])))
            kit.place("CW_CLAW", *foot, face(over - foot), y=y)
            alive(light, CLAW, foot, y, face(over - foot))
            if count % 2 == 0:
                hang = foot + way(face(over - foot)) * 8
                kit.place("CW_BANNER", *hang, face(over - foot) + 90, y=y + 34)
            count += 1
        points[0] = heart + (points[1] - heart) / np.linalg.norm(points[1] - heart) * CAGE
        # The end: the first free place beside the road past the last claw.
        k0, side0 = claws[-1][0], claws[-1][1]
        for k, side in ((k, s) for k in range(k0 + 16, len(line)) for s in (-side0, side0)):
            p = line[k] + np.array((-ahead[k][1], ahead[k][0])) * side * (half + 9.2)
            if town.free(p, 8.2):
                y = float(ground(*p))
                kit.place("CW_WELLHEAD", *p, face(line[k] - p), y=y)
                town.take(p, 7)
                top = np.array((p[0], y + PIPE_UP - 2, p[1]))
                points += [top, np.array((p[0], y + 15, p[1]))]
                break
        lines.append(points)
    for n, name in enumerate(("CW_PIPE_NORTH", "CW_PIPE_SOUTH")):
        s = Shape()
        if n == 0:
            pipe(s, light, lines[0], 2.7)
        for points in lines[1 + n::2]:
            pipe(s, light, points)
            band(s, points[-2], (0, 1, 0), 2.9, 4.4, SOOT)  # the elbow over the wellhead
        s.verts = [tuple(np.array(v) - heart) for v in s.verts]
        kit.mesh(name, s, solid=False, smooth=32)
        kit.place(name, heart[0], heart[2], 0, y=heart[1])
    light.verts = [tuple(np.array(v) - heart) for v in light.verts]
    kit.mesh("CW_PIPE_GLOW", light, solid=False, anim="Pulse")
    kit.place("CW_PIPE_GLOW", heart[0], heart[2], 0, y=heart[1])
    return count, lines


def furnish(kit, town):
    kit.mesh("CW_LAMP", lamp())
    kit.mesh("CW_LAMP_GLOW", lamp_light(), solid=False, anim="Flicker", effect="Lamp")
    kit.fit("CW_LAMP", "CW_LAMP_GLOW", (0, 8.8, 3.2))
    kit.mesh("CW_WARM_SEAT", warm_seat(), effect="Steam", emit=(0, 6.8, -3))
    seats, lamps = 0, []
    for r in (42, 46, 51, 56, 62):
        for a in range(0, 360, 3):
            p = town.centre + way(a) * r
            if seats < 9 and town.free(p, 5) and all(np.hypot(*(p - q)) > 24 for q, d in town.used if d == 5.2):
                kit.place("CW_WARM_SEAT", *p, a + 180)
                town.take(p, 5.2)
                seats += 1

    def stand(p, yaw, apart):
        if all(np.hypot(*(p - q)) > apart for q in lamps) and town.free(p, 1.8, road=3):
            kit.place("CW_LAMP", *p, yaw)
            town.take(p, 1.6)
            lamps.append(p)
    for r in (40.5, 46, 52, 58, 66):
        for a in range(0, 360, 4):
            stand(town.centre + way(a) * r, a + 180, 30)
    for side in (-1, 1):
        for e in (0.36, 0.62):
            stand(town.at(town.long * e, side * 17), face(-side * np.array((-town.axis[1], town.axis[0]))), 14)
    for leg, half, _ in town.streets():
        line, ahead = street_line(leg)
        for k in range(50, min(len(line), 400), 2):
            for side in (-1, 1):
                n = np.array((-ahead[k][1], ahead[k][0])) * side
                stand(line[k] + n * (half + 4.9), face(-n), 42)
    for ahead_, h, side in [(a, h, s) for a in (5.4, 8.2, 11, 15.6) for h in town.plan["lots"] for s in (-1, 1)]:
        off = turn((side * (h["wide"] / 2 + 2.2), 0, h["deep"] / 2 + ahead_), h["yaw"])
        if len(lamps) < 28:
            stand(np.array(h["at"]) + off[[0, 2]], h["yaw"], 40)
    return seats, len(lamps)


def main():
    kit, town = Set("city_cinder_quay_works"), Town()
    forge_y = raise_forge(kit, town)
    at, ys = raise_wall(kit, town)
    heart = raise_square(kit, town, forge_y)
    claws, lines = run_pipes(kit, town, heart, forge_y)
    raise_gates(kit, town, lines)
    placed = wonders(kit, town, lines, at, ys, forge_y)
    goods, yard = fill_lanes(kit, town), furnish_yard(kit, town)
    seats, lamps = furnish(kit, town)
    earth(kit, town, at, placed)
    kit.free(*[m for m in kit.meshes if m not in ("CW_LAMP", "CW_WARM_SEAT", "CW_WELLHEAD")])
    print("STORIES", {k: [round(float(v), 1) for v in (*p, h)] for k, (p, h) in ((k, v) for k, v in placed.items() if v)}, flush=True)
    print("STANDING", dict(yard=yard, goods=goods, claws=claws, seats=seats, lamps=lamps, forge_floor=round(forge_y, 2), heart=[round(float(v), 1) for v in heart], wall=[round(y, 2) for y in ys]), flush=True)
    views(kit, town, forge_y, at, ys, lines, placed)
    kit.finish()


def views(kit, town, y, at, ys, lines, placed):
    eye = lambda p, up=5.5: (float(p[0]), float(ground(*p)) + up, float(p[1]))  # noqa: E731
    C, S, base = town.centre, town.spot, float(ground(*town.centre))
    kit.view("forge", eye(town.at(-30, -6)), (S[0], y + 62, S[1]))
    kit.view("forge_far", (*town.at(-150, -190)[:1], base + 95, town.at(-150, -190)[1]), (S[0], y + 50, S[1]))
    kit.view("square", eye(town.at(40, 88), 30), (*town.at(26, -4)[:1], base + 14, town.at(26, -4)[1]))
    kit.view("door", eye(town.at(town.long - 66, 4)), (S[0], y + 20, S[1]))
    kit.view("bowl", (*town.at(town.long - 120, -96)[:1], y + 118, town.at(town.long - 120, -96)[1]), (S[0], y + 84, S[1]))
    kit.view("back", (*town.at(town.long + 96, 60)[:1], y - 6, town.at(town.long + 96, 60)[1]), (S[0], y + 26, S[1]))

    def inside(p, up):
        q = turn((p[0], 0, p[1]), town.forge["yaw"])
        return (S[0] + q[0], y + up, S[1] + q[2])
    kit.view("hall", inside((3, 27), 6.5), inside((-3, -26), 11))
    kit.view("hall_gallery", inside((3, -22), GALLERY + 6), inside((-4, 24), 6))
    for n, points in enumerate(lines[1:3]):
        a, b = points[min(3, len(points) - 1)], points[1]
        kit.view(f"street_{n}", eye((a[0], a[2])), (b[0], b[1] - 8, b[2]))
    mid = len(at) // 2
    out = way(face(at[mid] - C))
    kit.view("wall_out", eye(at[mid + 1] + out * 50 + np.array((-out[1], out[0])) * -20, 14), (at[mid][0], ys[mid] + 18, at[mid][1]))
    kit.view("wall_in", eye(at[mid] - out * 70 + np.array((-out[1], out[0])) * 34, 8), (at[mid][0], ys[mid] + 14, at[mid][1]))
    walk = at[mid + 1] - out * 4
    kit.view("wall_walk", (walk[0], ys[mid] + WALK + 5.5, walk[1]), (at[mid + 4][0], ys[mid] + WALK + 3, at[mid + 4][1]))
    for name, away, up, look in (("CW_GREAT_ANVIL", 30, 16, 9), ("CW_EMPTY_MOULD", 30, 11, 3), ("CW_BOUND_STONE", 27, 6, 8), ("CW_HAMMER_ROW", 13, 5.5, 3)):
        if placed.get(name):
            p, h = placed[name]
            d = (C - p) / np.hypot(*(C - p))
            q = p + d * away + np.array((-d[1], d[0])) * away * (-0.35 if name == "CW_EMPTY_MOULD" else 0.35)
            kit.view(name[3:].lower(), (q[0], max(h, float(ground(*q))) + up, q[1]), (p[0], h + look, p[1]))
    p, h = placed["CW_STOP_HAND"]
    q = p + out * 34 + np.array((-out[1], out[0])) * 62
    kit.view("stop_hand", (q[0], max(h + 30, float(ground(*q)) + 8), q[1]), (p[0], h + 36, p[1]))
    q = C + (p - C) * 0.55
    kit.view("hand_from_town", (q[0], float(ground(*q)) + 6, q[1]), (p[0], h + 34, p[1]))
    kit.view("above", (C[0] - 260, base + 300, C[1] - 60), (C[0] + 110, base, C[1]))
    kit.view("whole", (S[0] + 260, y + 160, S[1] + 330), (C[0] + 40, base, C[1]))


if __name__ == "__main__":
    main()
