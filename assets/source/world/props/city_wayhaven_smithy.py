"""Wayhaven's two smithies, and the bar for every other building in the towns (owner, 2026-12-25: "inner buildings and outer details need immense
work", proportions off, "looks rushed").

Sized to a 5-stud player through fittings.py and never scaled to fill its lot: a wider lot gets a yard, not a bigger door. You walk in under the right
arch, past the anvils to the forge; the left arch is the sales counter. A stair at the back climbs to the loft where the smith lives. The yard beside it
holds coal, wood, iron and the grindstone. What is strange here, as everywhere in Wayhaven: one hammer keeps working with nobody holding it, and the
top of the chimney has come loose and stays where it is.

Building axes: x along the front, z = 0 the middle of the lot, the street at +Z, y = 0 the floor. Every mesh shares that origin, so one placement per
mesh sets the whole house. Solid cores are plain; the stones and tiles over them are not solid, which keeps collision simple.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, STONE, VIOLET
from city_wayhaven_trades import rows
from fittings import (BRASS, COAL, IRON, LEATHER, OAK, OAK_DARK, OAK_LIGHT, ROPE, SIZE, STEEL, anvil_on_stump, arch_line, arched, axe, bar, barrel, basket, bed,
                      bellows, block, boards, book, bottle, bucket, candle, chain, chair, chest, crate, grindstone, hammer, heap, helmet, hoop, horseshoe,
                      ingots, lantern, loaf, logs, masonry, mug, over_arch, pane, pieces, plate, put, rivet, rug, sack, settle, shade, shelves, shield, shingles, stack,
                      stool, sword, table, tone, tongs, tool_board, tree_of, turned, wheel, workbench)
from prop_tools import Set, Shape, ground, turn
from sculpt_tools import curve, leaf, mix, stone, tube

WARM, HOT = 0xA2651F, 0xD2571A
LAVENDER, CREAM, MOSS, SOOT = 0xB9B0D4, 0xE3D8C2, 0x6F8A4E, 0x3A3644
WALL_STONE = 0xA79FBC
L, R, F, B = -16.4, 4.6, 10.5, -10.8  # the house: left, right, front, back
YARD = 16.4
UP = 11.6  # the loft's floor
EAVE, RIDGE, MID = 17.4, 28.6, 0.2
ARCHES = ((-10.9, 4.3), (-0.7, 4.0))  # middle and half width: the counter, and the way in
SPRING, RISE = 5.6, 3.4
GABLE = (-9.3, 4.7, 25.8)  # the front gable: middle, half width, peak
ROOF_LINE = [(13.4, EAVE - 0.6), (10.6, EAVE + 1.0), (5.4, 22.6), (MID, RIDGE)]
rng = np.random.default_rng(77)


def slab(s, x, y, z, color):
    return s.hull([(a, b, c) for a in x for b in y for c in z], color)


def facing(s, build, at, yaw):
    """Build something for a wall that faces +Z, then stand it on another wall."""
    one = Shape()
    build(one)
    return put(s, one, at, yaw)


def plaster(s, x, y, z, color, holes=(), cell=1.3, stain=None):
    """Hand-laid plaster: small patches that differ a little in tone and depth, darker towards the foot. Holes are (x0, x1, y0, y1)."""
    nx, ny = max(1, round((x[1] - x[0]) / cell)), max(1, round((y[1] - y[0]) / cell))
    gx, gy = np.linspace(*x, nx + 1), np.linspace(*y, ny + 1)
    gx, gy = np.unique(np.r_[gx, [np.clip(h[k], *x) for h in holes for k in (0, 1)]]), np.unique(np.r_[gy, [np.clip(h[k], *y) for h in holes for k in (2, 3)]])
    deep = rng.uniform(0, 0.09, (len(gx), len(gy)))
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            mx, my = (gx[i] + gx[i + 1]) / 2, (gy[j] + gy[j + 1]) / 2
            if gx[i + 1] - gx[i] < 0.01 or gy[j + 1] - gy[j] < 0.01 or any(h[0] < mx < h[1] and h[2] < my < h[3] for h in holes):
                continue
            low = (my - y[0]) / (y[1] - y[0])
            c = shade(color, rng.uniform(0.96, 1.03) * (0.9 + 0.1 * min(1, low * 2.5)))
            c = mix(c, stain, max(0, 0.35 - low) * rng.uniform(0.2, 1)) if stain else c
            p = [(gx[a], gy[b], z + deep[a, b]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            s.poly(p, [(0, 1, 2), (0, 2, 3)], [c, shade(c, 1.012)])
    return s


# ---------------------------------------------------------------- the house itself
def foot():
    """Footing, floor and steps, solid. It goes deep, because the land falls away behind one of the two."""
    s = Shape()
    slab(s, (L - 0.4, YARD), (-12, -0.04), (B - 0.4, F + 0.6), shade(DARK, 0.9))
    for k in range(7):  # the steps run on into the ground: each lot shows as many as it needs
        slab(s, (-6.4, 4.4), (-0.6 * k - 6, -0.6 * (k + 1) - 0.02), (F + 0.4, F + 1.7 + 1.1 * k), shade(STONE, 0.7))
    slab(s, (6.2, 15.4), (-8, -0.05), (F + 0.4, F + 1.0), DARK)
    for k in range(6):
        slab(s, (6.2, 15.4), (-8 - k, -0.66 * (k + 1)), (F + 0.6, F + 2.2 + 1.2 * k), shade(DARK, 0.9))
    return s


def foot_skin():
    s = Shape()
    for x in ((L - 0.4, -6.6), (4.6, 6.2), (15.4, YARD)):
        masonry(s, x, (-8, -0.25), F + 0.6, shade(WALL_STONE, 0.8), 1.3, 2.2, proud=0.22)
    facing(s, lambda o: masonry(o, (-YARD, -L + 0.4), (-11, -0.25), 0, shade(WALL_STONE, 0.76), 1.5, 2.6, proud=0.24), (0, 0, B - 0.4), 180)
    for x, yaw, a, b in ((L - 0.4, -90, B - 0.4, F + 0.6), (YARD, 90, -F - 0.6, -B + 0.4)):
        facing(s, lambda o, a=a, b=b: masonry(o, (a, b), (-9, -0.25), 0, shade(WALL_STONE, 0.78), 1.5, 2.6, proud=0.2), (x, 0, 0), yaw)
    for k in range(7):  # treads worn hollow in the middle
        cuts = np.linspace(-6.4, 4.4, 6) + np.r_[0, rng.uniform(-0.5, 0.5, 4), 0]
        for a, b in zip(cuts, cuts[1:]):
            block(s, ((a + b) / 2, -0.6 * (k + 1) - 0.42, F + 1.05 + 1.1 * k), (b - a - 0.04, 0.44 - rng.uniform(0, 0.03), 1.4), tone(PALE if k % 2 else STONE, 0.06), 0.08)
    q = np.random.default_rng(9)
    for k in range(6):
        for x in np.arange(6.9, 15.2, 1.15):
            stone(s, (x + q.uniform(-0.1, 0.1), -0.66 * (k + 1) - 0.3, F + 1.55 + 1.2 * k), (1.1, 0.36, 1.2), 0x857C98, q, 7)
    return s


def floor():
    """Flagstones inside, each its own size; black with soot by the forge."""
    s, z, q = Shape(), B + 0.5, np.random.default_rng(5)
    while z < F + 0.4:
        d = min(q.uniform(1.7, 2.5), F + 0.55 - z)
        d = F + 0.55 - z if F + 0.55 - z - d < 1.1 else d
        x = L + 0.6
        while x < R - 0.3:
            w = q.uniform(1.8, 3.4)
            w = R - 0.2 - x if R - 0.2 - x - w < 1.3 else w
            c = mix(shade((STONE, 0xA9A0B8, PALE)[q.integers(3)], q.uniform(0.84, 0.98)), SOOT, max(0, 0.62 - math.hypot(x + w / 2 + 10, z + 7) / 14))
            block(s, (x + w / 2, -0.22, z + d / 2), (w - 0.06, 0.24 + q.uniform(-0.02, 0.02), d - 0.06), c, 0.05, edge=1.1)
            x += w
        z += d
    return s


def yard_floor():
    s, q = Shape(), np.random.default_rng(15)
    slab(s, (R, YARD), (-0.2, -0.06), (B, F + 0.6), 0x4B4358)
    for i, x in enumerate(np.arange(R + 0.75, YARD - 0.2, 1.22)):
        for z in np.arange(B + 0.7 + (i % 2) * 0.5, F + 0.4, 1.12):
            stone(s, (x + q.uniform(-0.08, 0.08), -0.16, z + q.uniform(-0.08, 0.08)), (1.16, 0.2, 1.06), mix(0x8D84A2, SOOT, 0.55 if z < -3 and x > 10 else q.uniform(0, 0.15)), q, 6)
    return s


HOLES_L = ((-5.6, -2.6, 3.4, 7.9),)  # windows of the left wall, in its own axis (z of the house)


def cores():
    """The solid walls of the ground floor, without their stones."""
    s = Shape()
    slab(s, (L, R), (-0.3, UP - 0.5), (B, B + 0.9), shade(WALL_STONE, 0.62))
    for a, b in ((B, -5.6), (-2.6, F)):  # left, round its window
        slab(s, (L, L + 0.9), (-0.3, UP - 0.5), (a, b), shade(WALL_STONE, 0.62))
    for y in ((-0.3, 3.4), (7.9, UP - 0.5)):
        slab(s, (L, L + 0.9), y, (-5.6, -2.6), shade(WALL_STONE, 0.62))
    for z, y in (((B, 4.2), (-0.3, UP - 0.5)), ((9.3, F), (-0.3, UP - 0.5)), ((4.2, 9.3), (8.0, UP - 0.5))):  # right, round the way to the yard
        slab(s, (R - 0.9, R), y, z, shade(WALL_STONE, 0.62))
    return s


def front():
    """Two arches in the street front."""
    s, c = Shape(), shade(WALL_STONE, 0.62)
    for a, b in ((L, ARCHES[0][0] - ARCHES[0][1] - 0.3), (ARCHES[0][0] + ARCHES[0][1] + 0.3, ARCHES[1][0] - ARCHES[1][1] - 0.3), (ARCHES[1][0] + ARCHES[1][1] + 0.3, R)):
        slab(s, (a, b), (-0.3, UP - 0.5), (F - 1.0, F), c)
    for x, half in ARCHES:
        over_arch(s, x, half + 0.3, SPRING, RISE + 0.3, UP - 0.5, (F - 1.0, F), c)
        s.hull([(x + side * (half + 0.3), y, z) for side in (-1, 1) for y in (UP - 0.9, UP - 0.5) for z in (F - 1.0, F)], c)
    return s


def skin():
    """Stones over the street front and the outer walls."""
    s = Shape()
    for x, half in ARCHES:
        arched(s, x, half - 0.35, 0, SPRING, RISE - 0.3, (F - 1.25, F + 0.35), 0.75, PALE, GOLD if x > -5 else VIOLET)
    holes = []
    for x, half in ARCHES:
        for (a, h), (b, i) in zip(*(lambda n: (n, n[1:]))(arch_line(half + 0.55, SPRING, RISE + 0.6, 5))):
            holes.append((x + a, x + b, -1, min(h, i) + 0.35))
    masonry(s, (L - 0.05, R + 0.05), (0, 2.6), F, shade(WALL_STONE, 0.86), 1.25, 2.0, holes, 0.26, mossy=MOSS)
    masonry(s, (L - 0.05, R + 0.05), (2.6, UP - 1.1), F, WALL_STONE, 1.0, 1.9, holes, 0.18)
    for k in range(9):  # the course the loft sits on, and its corbels
        w = (R - L + 0.7) / 9
        block(s, (L - 0.35 + (k + 0.5) * w, UP - 1.05, F + 0.3), (w - 0.04, 0.6, 1.0), tone(PALE, 0.05), 0.1)
    for x in np.linspace(L + 0.7, R - 0.7, 8):
        s.hull([(x + a, y, z) for a in (-0.32, 0.32) for y, z in ((UP - 0.45, F), (UP - 0.45, F + 1.25), (UP - 0.95, F + 1.15), (UP - 1.9, F + 0.35), (UP - 2.2, F))], tone(PALE, 0.05))
    return s


def side_skin():
    s = Shape()

    def left(o):
        masonry(o, (B, F), (0, 2.6), 0, shade(WALL_STONE, 0.84), 1.25, 2.3, HOLES_L, 0.24, mossy=MOSS)
        masonry(o, (B, F), (2.6, UP - 0.6), 0, WALL_STONE, 1.1, 2.3, [(-6.4, -1.8, 2.8, 8.8)], 0.17)
    facing(s, left, (L, 0, 0), -90)
    facing(s, lambda o: masonry(o, (-R, -L), (0, UP - 0.6), 0, shade(WALL_STONE, 0.93), 1.2, 2.4, (), 0.18, mossy=MOSS), (0, 0, B), 180)
    for k in range(9):  # the back gets its course and corner stones too: the next row looks at it
        w = (R - L + 0.7) / 9
        block(s, (L - 0.35 + (k + 0.5) * w, UP - 0.75, B - 0.3), (w - 0.04, 0.62, 0.8), tone(PALE, 0.05), 0.1)
    for x in (L, R):
        for k in range(13):
            w = 1.0 if k % 2 else 1.7
            block(s, (x + (w / 2 - 0.2) * (1 if x < 0 else -1), k * 0.83, B - 0.12), (w, 0.79, 0.7), tone(PALE, 0.06), 0.08)
    for x in (L + 0.12, R - 0.12):
        for z in np.arange(B + 1.2, F, 2.2):
            block(s, (x + (-0.4 if x < 0 else 0.4), UP - 0.75, z), (0.8, 0.62, 2.14), tone(PALE, 0.05), 0.1)
    # The wall that looks onto the yard, with the stones of its doorway.
    door = [(-9.9, -3.6, 0, 8.6)]
    facing(s, lambda o: masonry(o, (-F, -B), (0, UP - 0.6), 0, shade(WALL_STONE, 0.97), 1.15, 2.2, door, 0.16), (R, 0, 0), 90)
    for z in (4.2, 9.3):
        for k in range(7):
            block(s, (R - 0.45, k * 1.14, z + (0.05 if z > 5 else -0.05)), (1.35, 1.1, 0.75 if k % 2 else 1.05), tone(PALE, 0.06), 0.08)
    for k in range(5):
        block(s, (R - 0.45, 8.0, 4.25 + (k + 0.5) * 1.02), (1.4, 0.8 + 0.25 * (k == 2), 0.98), tone(PALE, 0.05), 0.09)
    return s


def inner():
    """The inside of the ground floor: rough plaster over the stones, which show where it has come off."""
    s, warm = Shape(), 0xB9AD9F
    bare = [(-13.5, -11.2, 0.6, 3.6), (0.2, 2.4, 5.8, 8.4)]
    facing(s, lambda o: plaster(o, (L + 0.9, R - 0.9), (0, UP - 0.5), 0, warm, bare, stain=SOOT), (0, 0, B + 0.9), 0)
    masonry(s, (-13.5, -11.2), (0.6, 3.6), B + 0.9, WALL_STONE, 0.75, 1.2, proud=0.08)
    masonry(s, (0.2, 2.4), (5.8, 8.4), B + 0.9, WALL_STONE, 0.65, 1.1, proud=0.08)
    facing(s, lambda o: plaster(o, (-F + 1, -B - 0.9), (0, UP - 0.5), 0, warm, [(2.6, 5.6, 3.4, 7.9)], stain=SOOT), (L + 0.9, 0, 0), 90)
    facing(s, lambda o: plaster(o, (B + 0.9, F - 1), (0, UP - 0.5), 0, warm, [(4.2, 9.3, -1, 8.0)], stain=SOOT), (R - 0.9, 0, 0), -90)
    holes = []  # and round the two arches, seen from inside
    for x, half in ARCHES:
        line = arch_line(half + 0.3, SPRING, RISE + 0.3, 14)
        holes += [(-x - max(a, b), -x - min(a, b), -1, max(h, i)) for (a, h), (b, i) in zip(line, line[1:])]
    facing(s, lambda o: plaster(o, (-R + 0.9, -L - 0.9), (0, UP - 0.5), 0, warm, holes, stain=SOOT), (0, 0, F - 1.0), 180)
    return s


def loft_floor():
    """Boards above, joists and beams below: the ceiling of the forge is the floor of the bedroom. A hatch is left for the stair."""
    s = Shape()
    for x, z in (((L + 0.05, 0.9), (B + 0.1, F + 1.1)), ((0.9, R - 0.05), (B + 0.1, -9.1)), ((0.9, R - 0.05), (-0.8, F + 1.1))):
        slab(s, x, (UP - 0.42, UP - 0.16), z, OAK_DARK)
        boards(s, x, (UP - 0.18, UP), z, OAK, max(2, round((x[1] - x[0]) / 1.05)), "z", 0.035, 0.035)
    for z in np.arange(B + 1.9, F, 2.55):
        x1 = 0.9 if -9.1 < z < -0.8 else R - 0.9
        block(s, ((L + 0.9 + x1) / 2, UP - 1.1, z), (x1 - L - 0.9, 0.7, 0.5), tone(OAK_DARK), 0.07)
    for x in (-10.6, -4.8):
        block(s, (x, UP - 1.75, (B + F) / 2), (0.8, 0.75, F - B - 1.6), shade(OAK_DARK, 0.9), 0.09)
    for z in (-9.1, -0.8):
        block(s, (2.3, UP - 0.75, z), (2.9, 0.6, 0.24), OAK_DARK, 0.05)
    block(s, (0.95, UP - 0.75, -4.95), (0.24, 0.6, 8.3), OAK_DARK, 0.05)
    return s


def stair():
    """Seventeen steps up the right wall, towards the back. Closed treads on two strings."""
    s, n = Shape(), 17
    rise, run = UP / n, 0.75
    for k in range(n):
        z = 3.55 - run * (k + 0.5)
        block(s, (2.3, rise * (k + 1) - 0.16, z - 0.03), (2.6, 0.16, run + 0.12), tone(OAK, 0.1), 0.04)
        slab(s, (1.1, 3.5), (rise * k, rise * (k + 1) - 0.15), (z - 0.34, z - 0.24), shade(OAK_DARK, 1.05))
    for x in (1.02, 3.6):
        s.hull([(x + a, y, z) for a in (-0.1, 0.1) for y, z in ((0, 3.75), (0, 2.6), (0.75, 3.75), (UP - 1.4, -9.15), (UP - 0.1, -9.15))], shade(OAK_DARK, 1.1))
    return s


def stair_rail():
    s, n = Shape(), 17
    rise, run = UP / n, 0.75
    for k in (0, 4, 8, 12):
        z = 3.55 - run * (k + 0.5)
        turned(s, (1.02, rise * (k + 1), z), [(0.1, 0), (0.13, 0.15), (0.08, 0.5), (0.12, 1.4), (0.08, 2.3), (0.13, 2.7), (0.1, 2.85)], tone(OAK), 9)
    bar(s, [(1.02, rise + 2.9, 3.4), (1.02, rise * 13.4 + 2.9, 3.55 - run * 12.9)], 0.13, OAK_LIGHT, 8)
    turned(s, (1.02, 0, 3.75), [(0.2, 0), (0.22, 0.2), (0.15, 0.5), (0.2, 1.8), (0.13, 3.0), (0.24, 3.3), (0.25, 3.5), (0.08, 3.8)], OAK, 10)
    for x0, z0, x1, z1 in ((0.95, -9.0, 0.95, -0.75), (0.95, -0.75, 3.6, -0.75)):  # round the hatch
        m = max(3, round(math.hypot(x1 - x0, z1 - z0) / 0.75))
        for k in range(m + 1):
            x, z = x0 + (x1 - x0) * k / m, z0 + (z1 - z0) * k / m
            big = k in (0, m)
            turned(s, (x, UP, z), [(0.16 if big else 0.07, 0), (0.17 if big else 0.1, 0.3), (0.11 if big else 0.05, 0.9), (0.16 if big else 0.09, 2.0), (0.13 if big else 0.06, 2.95)] + ([(0.2, 3.2), (0.05, 3.5)] if big else []), tone(OAK), 8)
        block(s, ((x0 + x1) / 2, UP + 2.92, (z0 + z1) / 2), (abs(x1 - x0) + 0.2, 0.16, abs(z1 - z0) + 0.2), OAK_LIGHT, 0.05)
    return s


# ---------------------------------------------------------------- the loft and its roof
LOFT_F = F + 1.15
WINDOWS = ((-2.0, 13.6, 2.6, 2.6), (2.0, 13.6, 2.6, 2.6))  # beside the gable: middle, sill, width, height


BACK_WINDOWS = (-13.2, 1.4)


def slope(z):
    p = np.array(ROOF_LINE)[::-1]
    return float(np.interp(z, p[:, 0], p[:, 1]))


def loft():
    """The loft's walls: front, back, two gable ends. Solid; plaster and stones go over them."""
    s, c = Shape(), shade(LAVENDER, 0.7)
    g, half, peak = GABLE
    for a, b in ((L, g - 3.0), (g + 3.0, -3.3), (-0.7, 0.7), (3.3, R)):
        slab(s, (a, b), (UP - 0.4, EAVE + 0.2), (LOFT_F - 0.7, LOFT_F), c)
    for a, b in ((-3.3, -0.7), (0.7, 3.3)):
        slab(s, (a, b), (UP - 0.4, 13.6), (LOFT_F - 0.7, LOFT_F), c)
        slab(s, (a, b), (16.2, EAVE + 0.2), (LOFT_F - 0.7, LOFT_F), c)
    slab(s, (g - 3.0, g + 3.0), (UP - 0.4, 13.3), (LOFT_F - 0.7, LOFT_F), c)
    for side in (-1, 1):
        s.hull([(g + side * x, y, z) for x, y in ((3.0, EAVE), (half - 0.3, EAVE), (half - 0.3, EAVE + 0.7), (3.0, 21.3), (2.9, 21.3)) for z in (LOFT_F - 0.7, LOFT_F)], c)
    s.hull([(g + x, y, z) for x, y in ((-3.0, 20.4), (3.0, 20.4), (-2.9, 21.3), (2.9, 21.3), (0, peak - 0.5)) for z in (LOFT_F - 0.7, LOFT_F)], c)
    cuts = [L, *(x + d for x in BACK_WINDOWS for d in (-1.1, 1.1)), R]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        for y in ((UP - 0.4, 13.4), (16.0, EAVE + 0.4)) if k % 2 else ((UP - 0.4, EAVE + 0.4),):
            slab(s, (a, b), y, (B - 0.3, B + 0.4), c)
    for x in (L, R - 0.7):
        for a, b in ((B - 0.3, -1.6), (1.6, LOFT_F)):
            m = 5.6 if a > 0 else -5.6
            s.hull([(x + e, y, z) for e in (0, 0.7) for z, y in ((a, UP - 0.4), (b, UP - 0.4), (a, slope(abs(a - MID)) - 0.5), (b, slope(abs(b - MID)) - 0.5), (m, slope(abs(m - MID)) - 0.5))], c)
        slab(s, (x, x + 0.7), (UP - 0.4, 14.0), (-1.6, 1.6), c)
        s.hull([(x + e, y, z) for e in (0, 0.7) for z, y in ((-1.6, 18.4), (1.6, 18.4), (-1.6, slope(1.8) - 0.5), (1.6, slope(1.4) - 0.5), (MID, RIDGE - 0.6))], c)
    return s


def loft_skin():
    s = Shape()
    g, half, peak = GABLE
    holes = [(x - w / 2 - 0.5, x + w / 2 + 0.5, y - 0.3, y + h + 0.6) for x, y, w, h in WINDOWS] + [(g - 3.4, g + 3.4, 13.0, 20.9)]
    plaster(s, (L + 0.9, R - 0.9), (UP + 0.1, EAVE), LOFT_F + 0.02, LAVENDER, [*holes, (-5.2, -3.6, UP + 0.3, 13.4)], stain=shade(LAVENDER, 0.6))
    masonry(s, (-5.2, -3.6), (UP + 0.3, 13.4), LOFT_F, WALL_STONE, 0.5, 0.9, proud=0.09)
    for y in np.arange(EAVE, peak - 1.2, 0.72):  # up into the gable, row by row
        w = (half - 0.5) * (1 - (y + 0.5 - EAVE) / (peak - EAVE))
        if w > 0.4:
            plaster(s, (g - w, g + w), (y, y + 0.72), LOFT_F + 0.02, LAVENDER, [(g - 3.4, g + 3.4, 13.0, 20.9)], cell=1.1)
    for x in (L - 0.05, R - 0.75):  # corner stones
        for k in range(7):
            w = 0.8 if k % 2 else 1.25
            block(s, (x + (w / 2 if x < 0 else 0.8 - w / 2), UP + 0.12 + k * 0.82, LOFT_F - 0.3), (w, 0.78, 0.95), tone(PALE, 0.06), 0.08)
    for k in range(9):
        w = (R - L + 0.5) / 9
        block(s, (L - 0.25 + (k + 0.5) * w, UP - 0.42, LOFT_F - 0.1), (w - 0.03, 0.52, 0.85), tone(INDIGO, 0.08), 0.07)
    # The gable ends and the back.
    for x, yaw in ((L, -90), (R, 90)):
        def end(o, m=1 if yaw < 0 else -1):
            hole = [(-1.9, 1.9, 13.6, 18.8)]
            for y in np.arange(UP - 0.3, RIDGE - 2.2, 1.2):
                top = min(y + 1.2, RIDGE - 1.5)
                p = np.array(ROOF_LINE)[::-1]
                w = float(np.interp(top + 0.5, p[::-1][:, 1][np.argsort(p[::-1][:, 1])], p[::-1][:, 0][np.argsort(p[::-1][:, 1])]))
                a, b = (max(-w, B - 0.2), min(w, LOFT_F)) if m > 0 else (max(-w, -LOFT_F), min(w, -B + 0.2))
                plaster(o, (a, b), (y, top), 0.02, shade(LAVENDER, 0.97), hole, stain=None)
        facing(s, end, (x, 0, 0), yaw)
    facing(s, lambda o: plaster(o, (-R, -L), (UP - 0.3, EAVE), 0.02, shade(LAVENDER, 0.94), [(-x - 1.4, -x + 1.4, 13.2, 16.2) for x in BACK_WINDOWS]), (0, 0, B - 0.3), 180)
    return s


def loft_inner():
    """Limewash inside the loft."""
    s = Shape()
    g, half, peak = GABLE
    holes = [(-x - w / 2, -x + w / 2, y, y + h) for x, y, w, h in WINDOWS] + [(-g - 3.0, -g + 3.0, 13.3, 30)]
    facing(s, lambda o: plaster(o, (-R + 0.7, -L - 0.7), (UP, EAVE), 0.02, CREAM, holes), (0, 0, LOFT_F - 0.7), 180)
    facing(s, lambda o: plaster(o, (L + 0.7, R - 0.7), (UP, EAVE + 0.3), 0.02, CREAM, [(x - 1.1, x + 1.1, 13.4, 16.0) for x in BACK_WINDOWS]), (0, 0, B + 0.4), 0)
    for x, yaw in ((L + 0.7, 90), (R - 0.7, -90)):
        facing(s, lambda o: [plaster(o, (max(-10.3, -w), min(10.3, w)), (y, y + 1.3), 0.02, CREAM, [(-1.6, 1.6, 14, 18.4)]) for y in np.arange(UP, RIDGE - 2.6, 1.3) for w in (max(0.8, (RIDGE - y - 1.6) * 1.02),)], (x, 0, 0), yaw)
    return s


def roof_under():
    """Boards and rafters: what one sees lying in bed."""
    s = Shape()
    for side in (-1, 1):
        line = [(MID + side * (z - MID) if side > 0 else MID - (z - MID), y - 0.32) for z, y in ROOF_LINE]
        # Cut finely in front, where the gable's room breaks through.
        fine = [(float(z), slope(abs(z - MID) + MID) - 0.32) for z in np.linspace(line[0][0], line[-1][0], 15 if side > 0 else 5)]
        for (z0, y0), (z1, y1) in zip(fine, fine[1:]):
            cuts = np.linspace(L - 0.5, R + 0.5, 23) if side > 0 else (L - 0.5, R + 0.5)
            for a, b in zip(cuts, cuts[1:]):
                if side < 0 or gable_top((a + b) / 2) < slope((z0 + z1) / 2) + 0.1:
                    s.hull([(x, y + d, z) for x in (a, b) for z, y in ((z0, y0), (z1, y1)) for d in (0, 0.18)], tone(0x7B5B40, 0.05))
        for x in np.arange(L + 1.6, R - 0.6, 2.32):
            for (z0, y0), (z1, y1) in zip(fine, fine[1:]):
                if side > 0 and gable_top(x) > slope((z0 + z1) / 2) + 0.1:
                    continue
                s.hull([(x + a, y + d, z) for a in (-0.2, 0.2) for z, y in ((z0, y0), (z1, y1)) for d in (-0.5, 0.02)], tone(OAK_DARK, 0.08))
    for x in np.arange(L + 1.6 + 2.32, R - 1, 4.64):
        block(s, (x, 23.4, MID), (0.36, 0.5, 9.2), OAK_DARK, 0.06)
    slab(s, (L - 0.3, R + 0.3), (RIDGE - 1.2, RIDGE - 0.5), (MID - 0.25, MID + 0.25), OAK_DARK)
    g, half, peak = GABLE
    for side in (-1, 1):
        for (x0, y0), (x1, y1) in (((half + 0.7, EAVE - 0.4), (half * 0.55, 20.9)), ((half * 0.55, 20.9), (0, peak))):
            for k in range(4):
                (a0, b0), (a1, b1) = ((x0 + (x1 - x0) * e, y0 + (y1 - y0) * e) for e in (k / 4, k / 4 + 0.25))
                back = float(np.interp(-(b0 + b1) / 2, [-p[1] for p in ROOF_LINE[::-1]], [p[0] for p in ROOF_LINE[::-1]]))
                s.hull([(g + side * x, y + d, z) for x, y in ((a0, b0), (a1, b1)) for d in (-0.34, -0.14) for z in (LOFT_F + 1.0, back - 0.3)], tone(0x7B5B40, 0.05))
    return s


def gable_top(x):
    """Height of the gable's roof at a point along the front, or far below where it does not reach."""
    g, half, peak = GABLE
    return float(np.interp(abs(x - g), [0, half * 0.55, half + 1.0], [peak, 20.9, EAVE - 0.4], right=-99))


def roof(side):
    s = Shape()
    line = [(MID + side * (z - MID), y) for z, y in ROOF_LINE]
    shingles(s, line, (L - 1.0, R + 1.0), (INDIGO, shade(INDIGO, 1.18), 0x574FAE, shade(VIOLET, 0.86)), 10, 1.12, 0.13, 0x8E86C9,
             skip=(lambda x, z: gable_top(x) - 0.45 > slope(z)) if side > 0 else None)
    return s


def valley():
    """Lead in the two valleys where the gable meets the main roof."""
    s = Shape()
    g, half, peak = GABLE
    line = np.array(ROOF_LINE)[::-1]
    for side in (-1, 1):
        pts = []
        for d in np.linspace(0, half + 0.9, 9):
            y = gable_top(g + d)
            pts.append((g + side * d, y + 0.12, float(np.interp(-y, -line[:, 1], line[:, 0]))))
        s.add(tube(pts, 0.34, 0x6B6688, 6, 0.5))
    return s


def roof_gable():
    s = Shape()
    g, half, peak = GABLE
    for side in (-1, 1):
        one = Shape()
        shingles(one, [(side * (half + 1.0), EAVE - 0.4), (side * half * 0.55, 21.0), (0, peak + 0.15)], (-LOFT_F - 1.3, -2.0), (INDIGO, shade(INDIGO, 1.18), 0x574FAE, shade(VIOLET, 0.86)), 8, 1.05, 0.13, 0x8E86C9,
                 skip=lambda x, z: slope(-x) - 0.45 > gable_top(g + z))
        put(s, one, (g, 0, 0), 90)
    return s


def roof_trim():
    """Ridge caps, barge boards that sweep up into horns, gutters and a down pipe."""
    s = Shape()
    g, half, peak = GABLE
    for k in range(16):
        x = L - 0.9 + (R - L + 1.8) * (k + 0.5) / 16
        s.hull([(x + a, RIDGE + y, MID + z) for a in (-0.68, 0.68) for y, z in ((-0.35, -0.62), (-0.35, 0.62), (0.22, -0.2), (0.22, 0.2))], tone(PALE if k % 5 else GOLD, 0.05))
    for k in range(8):
        z = 2.8 + (LOFT_F + 1.0 - 2.8) * (k + 0.5) / 8
        s.hull([(g + x, peak + y, z + a) for a in (-0.6, 0.6) for y, x in ((-0.3, -0.55), (-0.3, 0.55), (0.36, -0.18), (0.36, 0.18))], tone(PALE, 0.05))
    for side in (-1, 1):
        for x, dz in ((L - 1.05, side), (R + 1.05, side)):
            pts = curve([(x, y + 0.1, MID + dz * (z - MID)) for z, y in ROOF_LINE], 5)
            s.add(tube([(x, EAVE + 0.5, MID + dz * 14.6), *pts], np.r_[0.08, np.linspace(0.34, 0.3, len(pts))], tone(PALE, 0.03), 6, 1.5))
        z = LOFT_F + 1.35
        pts = curve([(g + side * (half + 1.0), EAVE - 0.3, z), (g + side * half * 0.55, 21.1, z), (g, peak + 0.3, z), (g - side * 0.9, peak + 2.3, z + 0.3)], 5)
        s.add(tube(pts, [*np.linspace(0.36, 0.3, len(pts) - 3), 0.24, 0.16, 0.04], PALE, 6, 1.6))
    turned(s, (g, peak - 1.0, LOFT_F + 1.35), [(0.0, 0), (0.55, 0.5), (0.62, 0.9), (0.4, 1.3), (0.0, 1.7)], GOLD, 8)
    for a, b in ((g + half + 0.8, R + 0.9), (L - 0.9, g - half - 0.8)):  # gutter
        s.add(tube([(a, EAVE - 0.75, LOFT_F + 1.95), (b, EAVE - 0.75, LOFT_F + 1.95)], 0.24, BRASS, 8))
        for x in np.linspace(a + 0.5, b - 0.5, max(2, round((b - a) / 2))):
            bar(s, [(x, EAVE - 0.6, LOFT_F + 0.2), (x, EAVE - 1.1, LOFT_F + 1.95), (x, EAVE - 0.7, LOFT_F + 2.25)], 0.05, IRON, 5)
    bar(s, [(R + 0.3, EAVE - 0.8, LOFT_F + 1.95), (R + 0.3, EAVE - 1.6, LOFT_F + 1.7), (R + 0.3, EAVE - 2.8, LOFT_F + 0.35), (R + 0.3, UP + 0.4, LOFT_F + 0.3), (R + 0.35, UP - 1.4, F + 0.45), (R + 0.35, 0.8, F + 0.45), (R + 0.35, 0.3, F + 1.0)], 0.19, BRASS, 8)
    for y in (UP + 1.6, 7.6, 3.2):
        hoop(s, (R + 0.33, y, F + 0.45 if y < UP else LOFT_F + 0.3), 0.19, 0.06, 0.16, IRON, 10)
    return s


def gable_window(s, g):
    """The large window in the gable: three lights and a pointed head, on a sill with a flower box."""
    x, _, _ = GABLE
    w, y0, y1 = 5.6, 13.6, 18.0
    for k in range(4):
        block(s, (x - w / 2 + k * w / 3, y0, LOFT_F - 0.15), (0.26, y1 - y0, 0.5), PALE, 0.05)
    for y in (y0 + 1.6, y0 + 3.1):
        block(s, (x, y, LOFT_F - 0.15), (w, 0.14, 0.24), PALE, 0.03)
    for i in range(3):
        for j in range(3):
            for h in range(2):
                g.box((x - w / 2 + (i + 0.27 + 0.46 * h) * w / 3, y0 + 0.75 + j * 1.5, LOFT_F - 0.2), (w / 6 - 0.16, 1.3, 0.08), shade(WARM, rng.uniform(0.74, 1.06)))
        bar(s, [(x - w / 2 + (i + 0.5) * w / 3, y0, LOFT_F - 0.12), (x - w / 2 + (i + 0.5) * w / 3, y1, LOFT_F - 0.12)], 0.045, IRON, 5)
    block(s, (x, y1, LOFT_F - 0.15), (w + 0.3, 0.26, 0.5), PALE, 0.05)
    line = arch_line(w / 2, y1 + 0.2, 2.3, 5, 0.6)
    g.hull([(x + p * 0.97, y - 0.05, z) for p, y in line for z in (LOFT_F - 0.24, LOFT_F - 0.16)], shade(WARM, 0.88))
    for a in (-0.62, -0.2, 0.2, 0.62):
        bar(s, [(x, y1 + 0.2, LOFT_F - 0.1), (x + a * w * 0.42, y1 + 0.2 + 2.2 * math.sqrt(1 - a * a) * 0.92, LOFT_F - 0.1)], 0.06, PALE, 5)
    arched(s, x, w / 2, y0, y1 + 0.2, 2.3, (LOFT_F - 0.45, LOFT_F + 0.4), 0.55, PALE, GOLD, 0.6)
    for k in range(5):
        block(s, (x + (k - 2) * 1.52, 13.0, LOFT_F + 0.2), (1.5, 0.5, 1.2), tone(PALE, 0.05), 0.09)
    for px, py, pw, ph in WINDOWS:
        pane(s, g, (px, py, LOFT_F - 0.1), (pw - 0.5, ph - 0.3), PALE, WARM, (2, 3), stone_=PALE, sill=PALE)
        for side in (-1, 1):  # shutters, folded back
            one = Shape()
            block(one, (0, 0, 0), (1.05, ph - 0.1, 0.12), INDIGO, 0.03)
            for k in range(5):
                block(one, (0, 0.16 + k * 0.44, 0.09), (0.8, 0.3, 0.06), tone(VIOLET, 0.07), 0.02, pitch=-14)
            for y in (0.3, ph - 0.55):
                block(one, (-0.1 * side, y, 0.13), (0.8, 0.1, 0.05), IRON, 0.01)
            if (px, side) not in ((-2.0, 1), (2.0, -1)):
                put(s, one, (px + side * (pw / 2 + 0.85), py - 0.05, LOFT_F + 0.2), side * -9)
    for side, yaw in ((L, -90), (R, 90)):
        pane(s, g, (side + (0.15 if side < 0 else -0.15), 14.2, 0), (2.5, 2.8), PALE, WARM, (2, 3), yaw, arch=1.4, stone_=PALE, sill=PALE)
    for x in BACK_WINDOWS:  # and two at the back of the loft
        pane(s, g, (x, 13.4, B - 0.2), (2.3, 2.6), PALE, WARM, (2, 3), 180, arch=1.0, stone_=PALE, sill=PALE)
    pane(s, g, (L + 0.2, 3.6, -4.1), (2.3, 4.0), IRON, shade(WARM, 0.8), (3, 5), -90, stone_=PALE, sill=PALE)


def flowers(s, x, y, z, wide, seed=1):
    """A planted trough: leaves that spill over, and blossoms."""
    q = np.random.default_rng(seed)
    block(s, (x, y, z), (wide, 0.75, 0.8), OAK_DARK, 0.07)
    for k in range(int(wide * 1.2)):
        rivet(s, (x - wide / 2 + (k + 0.5) / 1.2, y + 0.6, z + 0.41), 0.05, BRASS)
    for _ in range(int(wide * 34)):
        px, up = q.uniform(-wide / 2, wide / 2), q.uniform(-0.5, 1.0)
        leaf(s, (x + px, y + 0.75 + max(up, -0.45) * 0.7, z + (0.45 if up < 0.1 else q.uniform(-0.3, 0.4))), (px * 0.1, 0.5 if up > 0 else -0.4, 0.8), q.uniform(0.42, 0.7), mix(0x3E7A43, 0x86B85A, q.uniform(0, 1)), q)
    for _ in range(int(wide * 5)):
        px, c = q.uniform(-wide / 2, wide / 2), (0xD9628F, 0xF0E9FA, 0x9A78DE, 0xE7B84B)[int(q.integers(4))]
        p = np.array((x + px, y + 1.05 + q.uniform(-0.3, 0.55), z + q.uniform(0.0, 0.7)))
        for a in range(5):
            t = a * 1.2566
            s.poly([p, p + (math.cos(t - 0.5) * 0.17, math.sin(t - 0.5) * 0.17, 0.05), p + (math.cos(t) * 0.24, math.sin(t) * 0.24, 0.02), p + (math.cos(t + 0.5) * 0.17, math.sin(t + 0.5) * 0.17, 0.05)], [(0, 1, 2, 3)], shade(c, 1 - 0.05 * (a % 2)))
        turned(s, p, [(0.07, 0), (0.05, 0.06)], 0xE7B84B, 6, pitch=90)
    return s


def back_green():
    """A climber that has spread over the back wall."""
    s, q = Shape(), np.random.default_rng(18)
    for k in range(3):
        back_climber(s, k, q)
    return s


def back_climber(s, k, q):
    way = [(-1.5 + (k - 1) * 0.42 * i ** 1.05 + 0.4 * math.sin(i * 1.1 + k), i * 1.25, B - (0.35 if i * 1.25 < UP - 1 else 0.65)) for i in range(12 - 2 * abs(k - 1))]
    s.add(tube(way, np.linspace(0.16, 0.04, len(way)), 0x5A4636, 5))
    for p in way[1:]:
        for _ in range(16):
            leaf(s, np.array(p) + q.normal(0, 1, 3) * (0.8, 0.7, 0.08), (0, 0.2, -1), q.uniform(0.45, 0.75), mix(0x3A7044, 0x7FB45C, q.uniform(0, 1)), q)


def green():
    s = Shape()
    flowers(s, GABLE[0], 13.5, LOFT_F + 0.95, 5.6, 1)
    flowers(s, -2.0, 12.5, LOFT_F + 0.75, 2.6, 2)
    flowers(s, 2.0, 12.5, LOFT_F + 0.75, 2.6, 3)
    q = np.random.default_rng(8)
    for x0, high, seed in ((L + 0.6, 15.5, 1), (R - 0.4, 8.0, 5)):  # a climber at either corner
        way = [(x0 + 0.5 * math.sin(k * 0.9 + seed), k * high / 12, (F if k * high / 12 < UP - 1.2 else LOFT_F) + 0.4) for k in range(13)]
        s.add(tube(way, np.linspace(0.13, 0.04, 13), 0x5A4636, 5))
        for p in way[1:]:
            for _ in range(20):
                leaf(s, np.array(p) + q.normal(0, 1, 3) * (0.62, 0.6, 0.1), (0, 0.2, 1), q.uniform(0.4, 0.66), mix(0x3A7044, 0x7FB45C, q.uniform(0, 1)), q)
    return s


# ---------------------------------------------------------------- the forge
FX, FZ = -9.8, -7.9  # the middle of the hearth


def forge():
    s, q = Shape(), np.random.default_rng(3)
    slab(s, (FX - 3.0, FX + 3.0), (0, 2.15), (B + 0.9, FZ + 1.9), shade(SOOT, 1.1))
    masonry(s, (FX - 3.05, FX + 3.05), (0.05, 2.15), FZ + 1.9, 0x8C8399, 0.55, 1.05, [(FX - 1.0, FX + 1.0, 0, 1.45)], 0.13)
    for side, yaw in ((-1, -90), (1, 90)):
        facing(s, lambda o: masonry(o, (B + 0.9, FZ + 1.9) if yaw < 0 else (-FZ - 1.9, -B - 0.9), (0.05, 2.15), 0, 0x8C8399, 0.55, 1.05, proud=0.13), (FX + side * 3.0, 0, 0), yaw)
    arched(s, FX, 0.85, 0.05, 0.9, 0.5, (FZ + 1.75, FZ + 2.12), 0.3, 0xA79FB2, IRON, 0.1)  # the ash hole
    slab(s, (FX - 0.85, FX + 0.85), (0.05, 1.35), (FZ + 1.86, FZ + 1.93), 0x17151C)
    for k in range(5):  # rim stones round the fire
        for z, d in ((FZ + 1.65, 0.7), (B + 1.35, 0.9)):
            block(s, (FX - 2.55 + k * 1.28, 2.15, z), (1.24, 0.34, d), tone(0xA79FB2, 0.08), 0.08)
    for z in (FZ - 1.0, FZ + 0.4):
        for x in (FX - 2.75, FX + 2.75):
            block(s, (x, 2.15, z), (0.66, 0.34, 1.35), tone(0xA79FB2, 0.08), 0.08)
    slab(s, (FX - 2.4, FX + 2.4), (2.1, 2.2), (B + 1.5, FZ + 1.4), 0x201D26)
    for _ in range(70):
        a, d = q.uniform(0, 6.28), math.sqrt(q.uniform(0, 1))
        s.rock((FX + math.cos(a) * d * 2.2, 2.25 + 0.4 * (1 - d), FZ - 0.4 + math.sin(a) * d * 1.45), (0.44, 0.36, 0.44), shade(COAL, q.uniform(0.7, 1.5)), int(q.integers(999)), 8)
    # The hood: riveted iron on two corbels, up into the chimney.
    rows = [(5.3, 6.2, 4.3), (5.75, 6.2, 4.3), (7.6, 4.3, 3.4), (9.4, 3.2, 2.9), (UP - 0.4, 3.0, 2.8)]
    for (y0, w0, d0), (y1, w1, d1) in zip(rows, rows[1:]):
        for a, b in ((-1, -0.34), (-0.34, 0.34), (0.34, 1)):
            c = tone(0x4A4C5C, 0.09)
            s.hull([(FX + k * w / 2 * 0.995, y, B + 0.9 + z) for y, w, d in ((y0 + 0.02, w0, d0), (y1 - 0.02, w1, d1)) for k in (a + 0.01, b - 0.01) for z in (0, d)], c)
            for y, w, d in ((y0 + 0.16, w0, d0), (y1 - 0.16, w1, d1)):
                t = (y - y0) / (y1 - y0)
                dd = d0 + (d1 - d0) * t
                ww = w0 + (w1 - w0) * t
                for k in np.linspace(a + 0.08, b - 0.08, 4):
                    rivet(s, (FX + k * ww / 2, y, B + 0.9 + dd), 0.055, 0x8A8FA4)
    block(s, (FX, 5.22, B + 0.9 + 4.3), (6.5, 0.5, 0.22), BRASS, 0.05)
    for side in (-1, 1):
        block(s, (FX + side * 3.15, 5.22, B + 3.05), (0.22, 0.5, 4.5), BRASS, 0.05)
        s.hull([(FX + side * x, y, B + 0.9 + z) for x, y, z in ((2.7, 5.2, 0), (3.2, 5.2, 0), (2.7, 5.2, 3.4), (3.2, 5.2, 3.4), (2.7, 4.9, 3.4), (3.2, 4.9, 3.4), (2.7, 3.2, 0), (3.2, 3.2, 0))], tone(PALE))
    for x in (-2.0, -1.0, 1.4):  # what hangs from the hood
        chain(s, (FX + x, 5.2, B + 5.3), (FX + x, 4.1, B + 5.3), 0.15)
    bar(s, [(FX - 2.0, 4.1, B + 5.3), (FX - 2.0, 3.6, B + 5.3), (FX - 1.8, 3.45, B + 5.3), (FX - 1.65, 3.6, B + 5.3)], 0.05, IRON, 6)
    put(s, tongs(Shape(), (0, 0, 0)), (FX + 1.4, 3.1, B + 5.35), pitch=90, roll=90)
    return s


def coals():
    s, q = Shape(), np.random.default_rng(8)
    for _ in range(26):
        a, d = q.uniform(0, 6.28), math.sqrt(q.uniform(0, 1))
        s.rock((FX + math.cos(a) * d * 1.3, 2.46 + 0.32 * (1 - d), FZ - 0.4 + math.sin(a) * d * 0.95), (0.42, 0.36, 0.42), shade(HOT, q.uniform(0.6, 1.1)), int(q.integers(999)), 8)
    return s


def flames():
    """Tongues of fire, their hearts the blue of Fate's own light."""
    s = Shape()
    for x, z, h, r, c in ((0, 0, 1.9, 0.42, HOT), (-0.6, 0.15, 1.3, 0.32, 0xC98A1F), (0.62, -0.1, 1.45, 0.34, HOT), (0.2, 0.4, 1.0, 0.26, 0xC98A1F), (-0.25, -0.4, 1.2, 0.28, HOT), (0.05, 0.3, 0.75, 0.2, LIGHT)):
        turned(s, (FX + x, 2.55, FZ - 0.4 + z), [(r * 0.5, 0), (r, h * 0.2), (r * 0.7, h * 0.5), (r * 0.25, h * 0.8), (0.01, h)], lambda i, k, c=c: shade(c, 1.1 if (i + k) % 2 else 0.85), 6, roll=6 * x, pitch=-6 * z)
    return s


def chimney():
    """The breast that goes up through the loft and out of the back slope."""
    s = Shape()
    z = B + 2.3
    slab(s, (FX - 1.5, FX + 1.5), (UP - 0.4, 26.4), (z - 1.4, z + 1.4), shade(SOOT, 1.2))
    for yaw, at, w in ((0, (FX, 0, z + 1.4), 1.5), (180, (FX, 0, z - 1.4), 1.5), (90, (FX + 1.5, 0, z), 1.4), (-90, (FX - 1.5, 0, z), 1.4)):
        facing(s, lambda o, w=w: masonry(o, (-w - 0.06, w + 0.06), (UP, 26.3), 0, 0x9A90AC, 0.8, 1.3, proud=0.14), at, yaw)
    for y, w, c in ((26.2, 3.9, PALE), (26.75, 3.5, GOLD), (27.1, 3.9, PALE)):
        block(s, (FX, y, z), (w, 0.5, w - 0.2), c, 0.1)
    return s


def loose_top(k):
    """A piece of the chimney that came loose and stayed."""
    s, y = Shape(), (28.7, 31.0)[k]
    w = (3.0, 2.5)[k]
    s.box((FX, y, B + 2.3), (w - 0.5, 1.2, w - 0.6), shade(SOOT, 1.2), yaw=(9, -14)[k])
    for yaw in range(0, 360, 90):
        facing(s, lambda o: masonry(o, (-w / 2, w / 2), (y - 0.75, y + 0.65), w / 2 - 0.1, 0x9A90AC, 0.7, 1.1, proud=0.12), (FX, 0, B + 2.3), yaw + (9, -14)[k])
    block(s, (FX, y + 0.6, B + 2.3), (w + 0.5, 0.3, w + 0.4), GOLD if k else PALE, 0.09, yaw=(9, -14)[k])
    return s


def loose_light():
    """What holds the loose pieces up."""
    s = Shape()
    for y, r in ((27.85, 1.3), (30.15, 1.05)):
        hoop(s, (FX, y, B + 2.3), r, 0.16, 0.14, LIGHT, 20)
    return s


# ---------------------------------------------------------------- what stands in the forge
def anvil_place():
    """The smith's own anvil, a job half done on it."""
    s, a = Shape(), SIZE["anvil"]
    x, z = -9.4, -2.3
    anvil_on_stump(s, (x, 0, z), 8)
    hammer(s, (x - 0.55, a + 0.02, z + 0.12), 38)
    put(s, tongs(Shape(), (0, 0, 0), long=1.7), (x + 0.75, a + 0.05, z - 0.55), 118)
    turned(s, (x - 1.5, 0, z - 0.7), [(0.36, 0), (0.42, 0.1), (0.36, 0.7), (0.4, 0.8)], shade(OAK_DARK, 1.1), 10)  # a tub of hammers
    for k, (p, t) in enumerate(((-0.12, 8), (0.1, -10), (0.0, 16))):
        hammer(s, (x - 1.5 + p, 1.15, z - 0.7 + p), k * 70, 0, 90 - t, k % 3, 1.5)
    q = np.random.default_rng(2)
    for _ in range(26):  # scale and clippings on the floor
        t, d = q.uniform(0, 6.28), q.uniform(1.0, 2.5)
        block(s, (x + math.sin(t) * d, 0.02, z + math.cos(t) * d), (q.uniform(0.06, 0.22), 0.03, q.uniform(0.05, 0.12)), shade(STEEL, q.uniform(0.6, 1.1)), 0, q.uniform(0, 180))
    return s


def hot_blade():
    s, a = Shape(), SIZE["anvil"] + 0.06
    s.hull([(-9.4 + x, a + y, -2.55 + z) for x, y, z in ((-0.9, 0, 0), (-0.55, 0, 0.09), (0.5, 0, 0.09), (0.5, 0, -0.09), (-0.55, 0, -0.09), (-0.55, 0.06, 0), (0.5, 0.06, 0))], HOT)
    return s


def ghost_anvil():
    """The second anvil. Nobody has worked it for years, and yet it is worked."""
    s = Shape()
    anvil_on_stump(s, (-3.6, 0, -4.4), -28)
    hoop(s, (-3.6, 0.02, -4.4), 1.75, 0.16, 0.06, BRASS, 24)
    for k in range(8):
        t = k * math.pi / 4
        block(s, (-3.6 + math.sin(t) * 1.84, 0.03, -4.4 + math.cos(t) * 1.84), (0.3, 0.08, 0.5), PALE, 0.02, math.degrees(t))
    return s


def ghost_hammer():
    s = Shape()
    hammer(s, (-3.9, 4.0, -4.3), -28, 0, 24, 2, 2.3)
    return s


def ghost_light():
    s = Shape()
    hoop(s, (-3.6, 0.05, -4.4), 1.55, 0.09, 0.05, LIGHT, 24)
    hoop(s, (-3.25, 3.75, -4.5), 0.5, 0.07, 0.07, LIGHT, 16, roll=24)
    hoop(s, (-3.6, 3.0, -4.4), 0.75, 0.06, 0.05, LIGHT, 18)
    return s


def quench():
    s = Shape()
    barrel(s, (-13.6, 0, -3.6), 1.0, 2.5, inside=0x3E7387)
    stack(s, (-14.4, 0, -0.9), [(0, 1.5, 3.0, 0.15), (0.15, 1.6, 3.1, 0.15), (1.7, 1.7, 3.2, 0.12), (1.75, 1.35, 2.85, 0.1)], 0x857C98)
    block(s, (-14.4, 1.72, -0.9), (1.25, 0.05, 2.7), 0x3E7387, 0)
    put(s, sword(Shape()), (-14.1, 0.9, -0.3), 20, 0, 24)
    bucket(s, (-12.3, 0, -4.6), inside=0x3E7387, yaw=30)
    return s


def works():
    """Benches and boards along the left wall."""
    s, h = Shape(), SIZE["bench"]
    workbench(s, (-14.4, 0, 5.0), 6.0, 90)
    tool_board(s, (L + 0.95, 0, 5.0), 5.4, 90)
    for a in ((hammer, (-14.4, h, 3.4), 20), (hammer, (-14.0, h, 6.2), -65)):
        a[0](s, *a[1:])
    put(s, sword(Shape()), (-14.7, h + 0.1, 3.2), 0, 90, 0)
    helmet(s, (-14.6, h, 7.3), 70)
    ingots(s, (-14.8, h, 5.4), 85, rows=2)
    for k, z in enumerate((4.3, 4.6, 4.9)):
        book(s, (-15.0, h + k * 0.001, z), (0.14, 0.6, 0.45), (INDIGO, LEATHER, VIOLET)[k], 4)
    turned(s, (-13.9, h, 4.4), [(0.2, 0), (0.24, 0.05), (0.2, 0.4)], IRON, 10)
    for k in range(6):
        bar(s, [(-13.9 + 0.08 * math.sin(k), h + 0.1, 4.4 + 0.08 * math.cos(k)), (-13.9 + 0.22 * math.sin(k), h + 0.9 + 0.1 * (k % 3), 4.4 + 0.22 * math.cos(k))], 0.03, (STEEL, OAK_LIGHT)[k % 2], 5)
    stool(s, (-12.4, 0, 6.6), 20, cover=LEATHER)
    # A leather apron on a peg, a coil of chain, two racks of unfinished blades.
    s.hull([(x, y, z) for x, y, z in ((L + 1.05, 6.6, -7.6), (L + 1.05, 6.6, -7.0), (L + 1.12, 5.6, -8.1), (L + 1.12, 5.6, -6.5), (L + 1.2, 3.2, -8.2), (L + 1.2, 3.2, -6.4), (L + 1.4, 3.3, -7.8), (L + 1.36, 5.5, -7.3))], LEATHER)
    bar(s, [(L + 1.1, 6.6, -7.6), (L + 1.2, 7.1, -7.3), (L + 1.1, 6.6, -7.0)], 0.04, ROPE, 5)
    turned(s, (L + 0.95, 7.05, -7.3), [(0.05, 0), (0.05, 0.3), (0.09, 0.36)], BRASS, 7, pitch=0, roll=-90)
    for k in range(5):
        hoop(s, (L + 1.1, 5.6 - 0.08 * k, 0.6 + 0.05 * k), 0.62 - 0.03 * k, 0.07, 0.07, tone(IRON), 14, roll=90)
    return s


def counter():
    """The sales counter in the left arch, waist high, its flap at the right end."""
    s, h = Shape(), SIZE["counter"]
    x0, x1 = ARCHES[0][0] - ARCHES[0][1] + 0.5, ARCHES[0][0] + ARCHES[0][1] - 0.5
    z = F - 0.3
    slab(s, (x0, x1), (0, h - 0.25), (z - 0.05, z + 0.7), OAK_DARK)
    n = 6
    for k in range(4):  # the smith's side: open shelves with what is sold over the counter
        slab(s, (x0 + k * (x1 - x0 - 0.16) / 3, x0 + k * (x1 - x0 - 0.16) / 3 + 0.16), (0, h - 0.25), (z - 0.78, z), OAK)
    for y in (0.36, 1.5):
        block(s, ((x0 + x1) / 2, y, z - 0.4), (x1 - x0, 0.12, 0.74), tone(OAK_LIGHT), 0.03)
    w = (x1 - x0) / 3
    ingots(s, (x0 + 0.5 * w, 0.48, z - 0.4), 90, rows=2)
    for k in range(4):
        bottle(s, (x0 + w + 0.4 + k * 0.5, 0.48, z - 0.38), 0.85, (0x7FA05A, 0xB98A3F, 0x7C6BC0, 0x9C5A48)[k])
        horseshoe(s, (x0 + 2 * w + 0.45 + k * 0.5, 0.95, z - 0.3), 0, 90)
    for k in range(3):
        book(s, (x0 + 0.5 + k * 0.17, 1.62, z - 0.42), (0.14, 0.62, 0.5), (INDIGO, LEATHER, VIOLET)[k], 4)
    basket(s, (x0 + 1.5 * w, 1.62, z - 0.4), 0.36, 0.6, inside=0x8F8A9E)
    helmet(s, (x0 + 2.45 * w, 1.62, z - 0.4))
    for k in range(n):
        w = (x1 - x0) / n
        x = x0 + (k + 0.5) * w
        block(s, (x, 0.4, z + 0.68), (w - 0.18, h - 1.0, 0.16), tone(OAK, 0.08), 0.05)
        block(s, (x, 0.75, z + 0.76), (w - 0.6, h - 1.7, 0.1), tone(INDIGO, 0.08), 0.05)
        turned(s, (x, 1.45, z + 0.8), [(0.17, 0), (0.13, 0.06), (0.03, 0.1)], BRASS, 6, pitch=90)
    block(s, ((x0 + x1) / 2, 0, z + 0.05), (x1 - x0 + 0.1, 0.36, 1.75), shade(STONE, 0.8), 0.07)
    boards(s, (x0 - 0.1, x1 + 0.1), (h - 0.26, h), (z - 1.0, z + 1.05), OAK_LIGHT, 3, "x", 0.06, 0.02)
    for k in range(9):
        rivet(s, (x0 + 0.3 + k * (x1 - x0 - 0.6) / 8, h - 0.13, z + 1.05), 0.055, BRASS)
    # On it: a ledger, coins, scales, a small anvil as the maker's mark.
    one = Shape().box((0, 0.06, 0), (1.1, 0.1, 0.8), LEATHER).box((-0.27, 0.13, 0), (0.5, 0.05, 0.72), 0xEDE2C8).box((0.27, 0.13, 0), (0.5, 0.05, 0.72), 0xE6DABD)
    for k in range(5):
        one.box((-0.27, 0.158, -0.25 + k * 0.12), (0.36, 0.006, 0.03), 0x7A6A58).box((0.27, 0.158, -0.25 + k * 0.12), (0.3, 0.006, 0.03), 0x7A6A58)
    put(s, one, (x0 + 1.4, h, z - 0.2), 12)
    for k, (a, b, c) in enumerate(((2.4, 0.3, 3), (2.65, 0.1, 5), (2.5, -0.1, 2))):
        for j in range(c):
            turned(s, (x0 + a, h + j * 0.05, z + b), [(0.11, 0), (0.11, 0.045)], shade(GOLD, 1.1 - 0.1 * (j % 2)), 9)
    x = x0 + 4.4
    turned(s, (x, h, z), [(0.34, 0), (0.36, 0.06), (0.1, 0.14), (0.05, 0.3), (0.05, 1.15), (0.1, 1.2), (0.02, 1.34)], BRASS, 10)
    bar(s, [(x - 0.72, h + 1.12, z), (x, h + 1.2, z), (x + 0.72, h + 1.06, z)], 0.035, BRASS, 6)
    for d, y in ((-0.72, 1.12), (0.72, 1.06)):
        for a in range(3):
            bar(s, [(x + d, h + y, z), (x + d + 0.26 * math.sin(a * 2.09), h + y - 0.62, z + 0.26 * math.cos(a * 2.09))], 0.012, ROPE, 4)
        turned(s, (x + d, h + y - 0.72, z), [(0.1, 0), (0.28, 0.08), (0.3, 0.12), (0.2, 0.08)], BRASS, 12)
    return s


def arms_wall():
    """Finished work on the back wall: a board, its hooks, and a chest below. The arms are stand-ins, set out in slots."""
    s = Shape()
    x, z = -3.0, B + 0.95
    for k in range(5):
        block(s, (x, 3.6 + k * 0.92, z + 0.08), (5.6, 0.88, 0.16), tone(0x4B4468, 0.07), 0.04)
    for y in (3.45, 8.2):
        block(s, (x, y, z + 0.14), (6.0, 0.22, 0.3), PALE, 0.05)
    for k in range(5):
        for y in (5.0, 7.5):
            bar(s, [(x - 2.2 + k * 1.1, y, z + 0.15), (x - 2.2 + k * 1.1, y, z + 0.5), (x - 2.2 + k * 1.1, y + 0.16, z + 0.56)], 0.05, BRASS, 6)
    chest(s, (-1.5, 0, B + 1.8), 0, 2.4, metal=IRON)
    # A form with a breastplate on it.
    ax, az = -4.9, B + 2.1
    turned(s, (ax, 0, az), [(0.75, 0), (0.75, 0.15), (0.3, 0.3), (0.12, 0.5), (0.12, 2.4)], OAK_DARK, 10)
    turned(s, (ax, 2.2, az), [(0.5, 0), (0.62, 0.12), (0.52, 0.5), (0.72, 1.1), (0.7, 1.45), (0.34, 1.75)], lambda i, k: shade(STEEL, 1.15 if k % 2 else 0.95) if i not in (0, 4) else BRASS, 14, squash=0.68)
    for side in (-1, 1):
        turned(s, (ax + side * 0.86, 3.35, az), [(0.2, -0.3), (0.42, -0.1), (0.4, 0.16), (0.16, 0.34)], lambda i, k: shade(INDIGO, 1.2 if k % 2 else 1), 10, roll=side * -18)
    helmet(s, (ax, 4.05, az))
    return s


def hangings(g):
    """Lanterns on the beams."""
    s = Shape()
    for x, y, z in ((-10.6, UP - 1.75, 2.6), (-4.8, UP - 1.75, 3.6), (-4.8, UP - 1.75, -6.6)):
        chain(s, (x, y, z), (x, y - 1.2, z), 0.16)
        lantern(s, g, (x, y - 1.2, z))
    for x in (ARCHES[0][0] - 5.0 + 0.0, -5.75, R - 0.4):  # and on brackets outside
        bar(s, [(x, 7.7, F), (x, 8.5, F + 0.5), (x, 8.6, F + 1.3), (x, 8.2, F + 1.7), (x, 7.95, F + 1.5)], 0.07, IRON, 6, smooth=4)
        block(s, (x, 7.3, F + 0.3), (0.4, 1.5, 0.14), IRON, 0.04)
        lantern(s, g, (x, 8.5, F + 1.3), 1.05)
    chain(s, (GABLE[0] + 2.0, 20.0, 7), (GABLE[0] + 2.0, 18.6, 7), 0.16)
    lantern(s, g, (GABLE[0] + 2.0, 18.6, 7))
    return s


# ---------------------------------------------------------------- the loft, lived in
def loft_room(g):
    s = Shape()
    bed(s, (-13.9, UP, 1.6), 0, cover=0x6A5CC0)
    rug(s, (-9.2, UP, 5.4), 5.6, 4.0, (0x5B3A6E, 0xC9973F, 0x8C6BC0, 0x5B3A6E))
    table(s, (-9.2, UP, 8.9), 3.4, 1.9)
    t = UP + SIZE["table"]
    chair(s, (-9.4, UP, 7.0), 10, cover=0x8C6BC0)
    plate(s, (-9.6, t, 8.6))
    loaf(s, (-9.6, t + 0.08, 8.6), 25)
    mug(s, (-8.5, t, 8.5), yaw=40)
    candle(s, g, (-10.4, t, 9.1))
    book(s, (-8.2, t, 9.2), (0.7, 0.12, 0.5), INDIGO)
    chest(s, (-13.9, UP, 6.2), 90, 2.6)
    shelves(s, (-3.4, UP, B + 1.0), 4.0)
    shelves(s, (R - 1.25, UP, 6.4), 3.6, yaw=-90, high=5.2, rows=3)
    stool(s, (-5.6, UP, 6.3), cover=0xB8506E)
    basket(s, (-5.9, UP, 9.8), inside=0xA8452F)
    # A washstand under the front window.
    block(s, (0.4, UP, 9.9), (1.9, 2.1, 1.1), OAK, 0.06)
    turned(s, (0.4, UP + 2.1, 9.9), [(0.3, 0), (0.62, 0.3), (0.66, 0.34), (0.5, 0.24)], 0xE9E2F0, 14)
    turned(s, (1.1, UP + 2.1, 9.7), [(0.18, 0), (0.28, 0.25), (0.14, 0.6), (0.2, 0.72)], 0xB9A5E0, 10)
    # Clothes on pegs by the chimney.
    x = FX + 1.62
    block(s, (x, UP + 4.7, B + 2.3), (0.12, 0.3, 2.6), OAK_LIGHT, 0.03)
    for k, c in enumerate((0x6A5CC0, 0x8E4F3C)):
        z = B + 1.7 + k * 1.2
        s.hull([(x + a, UP + y, z + w) for a, y, w in ((0.05, 4.8, -0.2), (0.05, 4.8, 0.2), (0.05, 4.4, -0.55), (0.05, 4.4, 0.55), (0.05, 2.0, -0.6), (0.05, 2.0, 0.6), (0.38, 2.0, -0.3), (0.38, 2.0, 0.35), (0.3, 4.3, 0))], c)
    return s


# ---------------------------------------------------------------- the yard
YZ = (-9.6, 8.6)
POSTS = ((15.6, YZ[1]), (15.6, -0.5), (15.6, YZ[0]), (5.3, YZ[1]))
YARD_LINE = [(16.9, 7.9), (11, 9.4), (4.7, 10.9)]  # the lean-to: (x, y)


def yard():
    """Posts, rails and a wall at the back: what can be bumped into."""
    s = Shape()
    for x, z in POSTS:
        y = float(np.interp(x, [4.7, 11, 16.9], [10.9, 9.4, 7.9])) - 0.7
        block(s, (x, 0, z), (0.95, 0.8, 0.95), tone(PALE, 0.05), 0.1)
        block(s, (x, 0.75, z), (0.5, y - 0.75, 0.5), tone(OAK_DARK), 0.07)
        for d in (-1, 1):
            if YZ[0] - 0.5 < z + d * 1.8 < YZ[1] + 0.5 and x > 6:
                s.beam((x, y - 1.9, z), (x, y - 0.1, z + d * 1.7), 0.3, tone(OAK))
        if x > 6:
            s.beam((x, y - 1.9, z), (x - 1.7, y + 0.25, z), 0.3, tone(OAK))
    block(s, (15.6, 7.35, (YZ[0] + YZ[1]) / 2), (0.5, 0.6, YZ[1] - YZ[0] + 1.4), OAK_DARK, 0.07)
    slab(s, (R, YARD), (-0.3, 4.6), (B, B + 0.8), shade(WALL_STONE, 0.62))
    masonry(s, (R, YARD), (0, 4.6), B + 0.8, shade(WALL_STONE, 0.95), 0.95, 1.8, proud=0.15, mossy=MOSS)
    facing(s, lambda o: masonry(o, (-YARD, -R), (0, 4.6), 0, shade(WALL_STONE, 0.95), 1.0, 1.9, proud=0.16), (0, 0, B), 180)
    for k in range(8):
        w = (YARD - R) / 8
        block(s, (R + (k + 0.5) * w, 4.55, B + 0.4), (w - 0.03, 0.4, 1.25), tone(PALE, 0.05), 0.09)
    for a, b in ((-0.5, YZ[1]),):  # a rail along the open side
        for y in (1.4, 2.7):
            block(s, (15.6, y, (a + b) / 2), (0.2, 0.3, b - a), tone(OAK), 0.05)
    return s


def yard_roof():
    s = Shape()
    one = Shape()
    shingles(one, [(x, y + 0.15) for x, y in YARD_LINE], (-YZ[1] - 1.2, -B + 0.2), (0x5E7F78, 0x6C8C80, 0x55706E, 0x7A9A86), 7, 1.1, 0.12, VIOLET)
    put(s, one, (0, 0, 0), 90)
    for z in np.arange(B + 0.8, YZ[1] + 0.6, 2.05):
        for (x0, y0), (x1, y1) in zip(YARD_LINE, YARD_LINE[1:]):
            s.hull([(x, y + d, z + a) for x, y in ((x0, y0), (x1, y1)) for d in (-0.5, -0.12) for a in (-0.17, 0.17)], tone(OAK_DARK))
    for (x0, y0), (x1, y1) in zip(YARD_LINE, YARD_LINE[1:]):
        s.hull([(x, y + d, z) for x, y in ((x0, y0), (x1, y1)) for d in (-0.13, -0.02) for z in (B - 0.1, YZ[1] + 1.1)], shade(0x7B5B40, 0.9))
    return s


def yard_goods():
    s = Shape()
    # A coal bay of sleepers, half full, with a shovel stuck in it.
    for k in range(4):
        block(s, (11.0, k * 0.62, -7.3), (0.4, 0.6, 4.6), tone(OAK_DARK, 0.1), 0.05)
    heap(s, (13.6, 0, -7.6), 4.6, 2.2, 4.4, COAL, 90, 0.6, 4)
    bar(s, [(12.6, 1.6, -6.0), (12.1, 4.3, -5.2)], 0.08, OAK_LIGHT, 7)
    put(s, stack(Shape(), (0, 0, 0), [(0, 0.8, 0.1, 0.03), (0.9, 0.9, 0.12, 0.03), (1.05, 0.3, 0.12, 0.03)], STEEL), (12.75, 0.9, -6.25), 0, 16, 10)
    logs(s, (7.7, 0, B + 2.4), 6, 2.6, 0.38)
    for k, (x, z, o) in enumerate(((14.6, -3.6, COAL), (13.4, -3.0, None), (14.5, -2.1, None))):
        sack(s, (x, 0, z), 0.72, yaw=k * 50, open_=o)
    # Bar iron leaning in a rack, and ingots on a pallet.
    for z in (0.6, 3.4):
        block(s, (14.8, 0, z), (0.3, 3.4, 0.3), OAK_DARK, 0.05)
    for y in (0.7, 3.0):
        block(s, (14.7, y, 2.0), (0.24, 0.24, 3.1), OAK, 0.05)
    q = np.random.default_rng(12)
    for k in range(9):
        z = 0.9 + k * 0.27
        bar(s, [(13.9 + q.uniform(-0.1, 0.1), 0, z), (14.75, q.uniform(5.0, 6.2), z + q.uniform(-0.15, 0.15))], q.uniform(0.05, 0.09), tone((IRON, STEEL, 0x7A5A48)[k % 3], 0.1), (4, 6)[k % 2])
    for k in range(3):
        block(s, (13.6 + 0.0, 0, 4.9 + k * 0.7), (2.6, 0.16, 0.5), tone(OAK), 0.04)
    ingots(s, (13.2, 0.16, 5.6), 4, rows=4)
    ingots(s, (14.4, 0.16, 5.7), -3, 0xA97B4C, 3)
    grindstone(s, (7.6, 0, 2.2), 24)
    crate(s, (6.0, 0, -5.4), yaw=8)
    crate(s, (6.2, 2.1, -5.5), 1.5, 30)
    crate(s, (8.4, 0, -5.8), 1.7, -12, 0x9C7A55, lid=False)
    barrel(s, (6.1, 0, 6.9), 0.92, 2.6)  # blanks for blades stand in the open one
    for k in range(5):
        put(s, sword(Shape(), metal=IRON, grip=IRON), (6.1 + 0.24 * math.sin(k * 1.3), 1.4, 6.9 + 0.24 * math.cos(k * 1.3)), k * 55, 7, 5)
    bucket(s, (9.3, 0, 3.8), inside=0x3E7387)
    for k in range(4):  # shoes on the wall
        horseshoe(s, (R + 0.22, 5.6 + 0.62 * (k % 2), 0.2 + k * 0.55), 90, 90)
    return s


def grind_wheel():
    return wheel()


# ---------------------------------------------------------------- the sign
def sign_arm():
    s = Shape()
    x, y = -5.75, 10.0
    block(s, (x, y - 0.9, F + 0.35), (0.5, 2.0, 0.2), IRON, 0.05)
    z1 = F + 5.0
    bar(s, [(x, y + 0.6, F + 0.4), (x, y + 0.75, F + 2.4), (x, y + 0.6, z1), (x, y + 0.95, z1 + 0.35), (x, y + 1.15, z1 + 0.05)], 0.1, IRON, 8, smooth=4)
    bar(s, [(x, y - 0.7, F + 0.4), (x, y - 0.3, F + 1.4), (x, y + 0.4, F + 2.2), (x, y + 0.65, F + 3.4)], 0.08, IRON, 7, smooth=4)
    ring = [(x, y - 0.05 + 0.42 * math.cos(t), F + 1.05 + 0.42 * math.sin(t)) for t in np.linspace(0, 5.4, 12)]
    bar(s, ring, 0.05, BRASS, 6)
    for z in (F + 2.7, z1 - 0.35):
        chain(s, (x, y + 0.65, z), (x, y - 0.05, z), 0.15)
    return s


def sign_board():
    """An anvil and a raised hammer in gold, on both faces of a shield-shaped board. Hung from the middle of its top edge."""
    s, one = Shape(), Shape()
    edge = [(-1.5, 0), (1.5, 0), (1.55, -1.5), (1.0, -2.6), (0, -3.2), (-1.0, -2.6), (-1.55, -1.5)]
    one.hull([(x, y, z) for x, y in edge for z in (-0.12, 0.12)], OAK_DARK)
    for (a, b), (c, d) in zip(edge, edge[1:] + edge[:1]):
        bar(one, [(a, b, 0), (c, d, 0)], 0.15, BRASS, 6)
    for z in (0.13, -0.13):
        k = 1 if z > 0 else -1
        fig = Shape()
        fig.hull([(x * 0.86, y * 0.86 - 0.16, q) for x, y in edge for q in (0, 0.05)], INDIGO)
        for pts in (((-0.95, -1.35), (0.55, -1.35), (0.55, -1.7), (-0.6, -1.75)), ((0.5, -1.35), (1.1, -1.42), (0.5, -1.62)), ((-0.25, -1.7), (0.3, -1.7), (0.42, -2.2), (-0.38, -2.2)), ((-0.6, -2.15), (0.65, -2.15), (0.7, -2.4), (-0.65, -2.4))):
            fig.hull([(x, y, q) for x, y in pts for q in (0.03, 0.2)], GOLD)
        hammer(fig, (0.15, -0.72, 0.1), 0, 0, 24, 2, 1.0)
        put(one, fig, (0, 0, z), 0 if k > 0 else 180)
    return put(s, one, (0, 0, 0), 90)


def banner():
    """A long cloth beside the way in; its top edge hangs at y = 0."""
    s, n = Shape(), 9
    for k in range(n):
        y0, y1 = -k * 0.62, -(k + 1) * 0.62
        z0, z1 = 0.09 * math.sin(k * 1.1), 0.09 * math.sin((k + 1) * 1.1)
        for a, b, c in ((-0.8, -0.62, GOLD), (-0.62, 0.62, INDIGO if k % 4 else VIOLET), (0.62, 0.8, GOLD)):
            p = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]
            s.poly(p + [(x, y, z - 0.03) for x, y, z in p], [(3, 2, 1, 0), (4, 5, 6, 7)], shade(c, 1.05 - 0.02 * k))
    s.poly([(-0.8, -5.58, 0), (0, -6.5, 0.06), (0.8, -5.58, 0)], [(0, 1, 2), (2, 1, 0)], INDIGO)
    bar(s, [(-1.0, 0.05, 0), (1.0, 0.05, 0)], 0.08, BRASS, 7)
    turned(s, (0, -2.6, 0.12), [(0.42, 0), (0.42, 0.05)], GOLD, 8, pitch=90)
    turned(s, (0, -2.6, 0.17), [(0.26, 0), (0.05, 0.1)], PALE, 4, pitch=90)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_wayhaven_smithy")
    room = [cores(), front(), loft_floor(), roof_under(), loft()]
    glow = Shape()
    windows = Shape()
    gable_window(windows, glow)
    hung = hangings(glow)
    upstairs = loft_room(glow)
    near = tree_of(room, -0.05)
    solid = dict(FOOT=foot(), WALLS=room[0], FRONT=room[1], DECK=room[2], LOFT=room[4], STAIR=stair(), FORGE=forge(), CHIMNEY=chimney(), COUNTER=counter(), YARD=yard())
    loose = dict(FOOTING=foot_skin(), FLOOR=floor(), COBBLES=yard_floor(), SKIN=skin(), SIDES=side_skin(), PLASTER=inner(), LOFT_SKIN=loft_skin(), LOFT_LIME=loft_inner(),
                 RAFTERS=room[3], VALLEY=valley(), ROOF_F=roof(1), ROOF_B=roof(-1), ROOF_G=roof_gable(), TRIM=roof_trim(), WINDOWS=windows, RAIL=stair_rail(), LAMPS=hung, LEAN=yard_roof(), SIGN_ARM=sign_arm())
    stuff = dict(ANVIL=anvil_place(), GHOST=ghost_anvil(), QUENCH=quench(), WORKS=works(), ARMS=arms_wall(), ROOM=upstairs, GOODS=yard_goods())
    b = Shape()
    bellows(b, (-4.6, 0, -8.2), -90, 3.6, 2.0)
    stuff["BELLOWS"] = b
    parts = []
    for name, s in {**solid, **loose, **stuff}.items():
        outside = name in ("VALLEY", "ROOF_F", "ROOF_B", "ROOF_G", "TRIM", "SIGN_ARM", "FOOTING", "FOOT", "CHIMNEY", "COBBLES")
        parts += pieces(kit, "WS_" + name, settle(s, rays=12, among=None if outside else near), solid=name not in loose, smooth=38)
    kit.mesh("WS_GREEN", green(), solid=False)
    kit.mesh("WS_GREEN_BACK", back_green(), solid=False)
    kit.mesh("WS_LAMP_GLOW", glow, solid=False, effect="Lamp", emit=(-6, 7, 2))
    kit.mesh("WS_COAL_GLOW", coals(), solid=False, effect="Embers")
    kit.mesh("WS_FIRE_GLOW", flames(), solid=False, anim="Flicker", effect="Fire", pivot=(FX, 2.5, FZ - 0.4))
    kit.mesh("WS_BLADE_GLOW", hot_blade(), solid=False)
    kit.mesh("WS_GHOST_HAMMER", settle(ghost_hammer(), rays=12), solid=False, anim="Float", pivot=(-3.6, 4, -4.4), smooth=38)
    kit.mesh("WS_GHOST_GLOW", ghost_light(), solid=False, effect="Glow")
    kit.mesh("WS_LOOSE_A", settle(loose_top(0), rays=12), solid=False, anim="Float", pivot=(FX, 28.7, B + 2.3), smooth=38)
    kit.mesh("WS_LOOSE_B", settle(loose_top(1), rays=12), solid=False, anim="Float", effect="Smoke", emit=(FX, 32, B + 2.3), pivot=(FX, 31, B + 2.3), smooth=38)
    kit.mesh("WS_LOOSE_GLOW", loose_light(), solid=False)
    parts += ["WS_GREEN", "WS_GREEN_BACK", "WS_LAMP_GLOW", "WS_COAL_GLOW", "WS_FIRE_GLOW", "WS_BLADE_GLOW", "WS_GHOST_HAMMER", "WS_GHOST_GLOW", "WS_LOOSE_A", "WS_LOOSE_B", "WS_LOOSE_GLOW"]
    kit.mesh("WS_WHEEL", settle(grind_wheel(), rays=12), solid=False, anim="Roll", smooth=38)
    kit.mesh("WS_SIGN", settle(sign_board(), rays=14), solid=False, anim="Sway", smooth=38)
    kit.mesh("WS_BANNER", banner(), solid=False, anim="Sway", smooth=60)
    for name, make in dict(SWORD=sword, SHIELD=shield, AXE=axe).items():
        kit.mesh(f"WS_GOOD_{name}", settle(make(Shape()), rays=12), solid=False, smooth=38)
    for k, good in enumerate(("SWORD", "AXE", "SHIELD", "SWORD", "SWORD")):
        kit.show("WS_ARMS", f"HOOK_{k + 1}", (-5.2 + k * 1.1, 4.5, B + 1.4), (1.0, 3.6, 0.6), f"WS_GOOD_{good}", kind="wall")
    kit.fit("WS_GOODS", "WS_WHEEL", (7.6, 2.1, 2.2), 24 + 90)
    kit.fit("WS_SIGN_ARM", "WS_SIGN", (-5.75, 9.95, F + 3.7))
    for x in (3.95,):
        kit.fit("WS_SKIN", "WS_BANNER", (x, 9.0, F + 0.55))
    place(kit, parts)
    kit.free(*kit.meshes)  # the footing goes below the ground everywhere
    kit.finish()


def place(kit, parts):
    for n, r in enumerate(rows(("lower rows", "craft"))):
        if r["name"] != "Smith":
            continue

        def at(x, z, r=r):
            p = turn((x, 0, z), r["yaw"])
            return r["at"][0] + p[0], r["at"][1] + p[2]
        y = max(ground(*at(x, z)) for x in np.linspace(-15, 15, 9) for z in np.linspace(-10, 12, 9)) + 0.25
        for name in parts:
            kit.place(name, r["at"][0], r["at"][1], r["yaw"], y=y)

        def see(name, eye, to, y=y, at=at):
            (a, b), (c, d) = at(eye[0], eye[2]), at(to[0], to[2])
            kit.view(f"{name}_{n}", (a, y + eye[1], b), (c, y + to[1], d))
        see("street", (4, 6, 40), (-1, 11, 0))
        see("front", (-20, 7, 30), (-4, 9, 4))
        see("yard", (20, 7, 26), (8, 5, 0))
        see("enter", (0.5, 5.2, 13), (-8, 4, -6))
        see("forge", (-5.4, 5.2, 4), (-9.6, 3.4, -8))
        see("bench", (-6, 5, -2), (-15, 3.6, 5.5))
        see("back", (-13, 6, 3), (-1, 4, -8))
        see("loft", (0, UP + 5.2, 4), (-11, UP + 2.4, 3))
        see("loft_b", (-12, UP + 5.2, 9), (-2, UP + 2.6, -7))
        see("air", (26, 40, 34), (-1, 12, 0))
        see("behind", (-24, 16, -34), (0, 10, 0))
        see("yard_in", (9, 5.4, 9.8), (11, 2.6, -5))


if __name__ == "__main__":
    main()
