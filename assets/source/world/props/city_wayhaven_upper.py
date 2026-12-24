"""Wayhaven's upper city: fifteen noble houses, five guild halls and three grand shrines, on the hill between the upper wall and the
castle's chasm. White walls and gold begin here; the lower city has neither (city_wayhaven_trades.py, whose builders this borrows).

Everything stands on one deep, worked base, because the hill falls by up to eight studs under a single house. Noble houses have a court
before a closed door. A guild hall's ground floor is a room of separate walls round an open doorway, the same for all five; what stands on
it, and the sign, is each guild's own. A shrine has no walls at all: four ribs, and a roof that nothing carries.

Drawn 40 studs wide and scaled to the lot. Local z = 0 is the front line, inside is negative, y = 0 the floor.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, SLAB, STONE, VIOLET, crystal, hoop, roof
from city_wayhaven_trades import (GAP, GREEN, INK, PANE, ROSE, STRAW, TEAL, WARM, WOOD, at_lot, courses, cut_box, disc, floor_of, lamp, look, plate, rib,
                                  roof_spire, roof_sweep, rows, sign, slab, steps, tone, window)
from town_wayhaven import lathe, shade, star

WHITE, FROST, PETAL = 0xF3EFE8, 0xDCD7EE, 0xEEDCDD  # walls
WIDE, DEEP, HALL = 40, 23.4, 17.0  # the drawn width and depth, and the height of a guild's ground floor
SET_BACK = -5.0  # front wall of a noble house; the court lies before it


# ---------------------------------------------------------------- shared
def base():
    s, w = Shape(), 19.7
    s.hull([(x * a, y, z) for x in (-1, 1) for a, z in ((w, 0.1), (w * 0.955, -DEEP)) for y in (-18, -1.2)], DARK)
    s.hull([(x * (a + 0.1), y, z) for x in (-1, 1) for a, z in ((w, 0.9), (w * 0.955, -DEEP - 0.6)) for y in (-1.2, -0.14)], WHITE)
    for z, side, a in ((0.1, 1, w), (-DEEP, -1, w * 0.955)):  # both faces are worked: a slope shows up to eight studs of them
        courses(s, (-a, a), (-10.6, -6.6), z, 4, 7, shade(STONE, 0.84), 0.08, 0.7 * side)
        slab(s, (-a, a), (-6.6, -5.9), sorted((z, z + side * 1.0)), GOLD)
        courses(s, (-a, a), (-5.9, -1.3), z, 2.3, 8, STONE, 0.07, 0.45 * side, lambda x, y: abs(abs(x) - 11.5) < 2.4)
        for x in (-19, -4, 4, 19):
            s.hull([(x * a / 19.7 + p, y, z + side * q) for p in (-0.8, 0.8) for y, q in ((-18, 0), (-18, 1.9), (-1.2, 0), (-1.2, 0.7))], PALE)
        for x in (-11.5, 11.5):  # blind arches with light in them
            one = Shape()
            window(one, 0, -5.7, 2.8, 4.1, 0, SLAB)
            s.add(one, (x, 0, z), 0 if side > 0 else 180)
    for side in (-1, 1):
        one = Shape()
        courses(one, (-11, 11), (-9, -1.4), 0, 2.6, 4, STONE, 0.07, 0.25)
        s.add(one, (side * w * 0.978, 0, -DEEP / 2), side * 87.8)
    for i in range(7):
        for j in range(4):
            z0, z1 = -DEEP + 0.4 + j * 5.7, -DEEP + 0.4 + (j + 1) * 5.7
            a = [w * (0.955 + 0.045 * (z + DEEP) / DEEP) - 0.4 for z in (z0, z1)]
            s.hull([((-1 + 2 * (i + e) / 7) * a[k] + (0.09 if e == 0 else -0.09), y, (z0 + 0.09, z1 - 0.09)[k]) for e in (0, 1) for k in (0, 1) for y in (-0.5, 0)],
                   tone((WHITE, FROST, shade(STONE, 1.04))[(i + 2 * j) % 3], 0.03))
    return s


def pane(g, x, y, wide, high, z, color=WARM):
    w, up = wide / 2, y + high - wide * 0.6
    plate(g, [(x - w, y), (x + w, y), (x + w, up), (x - w, up), (x, y + high)], (z - 0.2, z + 0.14), color)


def block(s, g, x, y, z, color, wins=(), ends=True, high=2.7):
    """One worked storey. z is (back, front). wins are (x, y, wide, high); their frames go on s and their light on g."""
    mid, deep = sum(z) / 2, z[1] - z[0]
    slab(s, x, y, z, shade(color, 0.88))
    n = max(2, round((x[1] - x[0]) / 5.2))

    def near(p, q):
        return any(abs(p - a) < w / 2 + 1.5 and b - 1 < q < b + h + 0.6 for a, b, w, h in wins)
    courses(s, x, (y[0] + 1, y[1] - 1.2), z[1], high, n, color, 0.045, 0.4, near)
    courses(s, x, (y[0] + 1, y[1] - 1.2), z[0], high * 1.5, max(2, n // 2), color, 0.045, -0.35)
    for a, b, w, h in wins:
        window(s, a, b, w, h, z[1], None, PALE)
        pane(g, a, b, w, h, z[1])
    for side, edge in ((-1, x[0]), (1, x[1])) if ends else ():
        one = Shape()
        tall = min(6, (y[1] - y[0]) * 0.55)
        courses(one, (-deep / 2, deep / 2), (y[0] + 1, y[1] - 1.2), 0, high * 1.3, 4, color, 0.045, 0.3, lambda p, q: abs(p) < 2.8)
        window(one, 0, (y[0] + y[1]) / 2 - tall / 2, 3, tall, 0.1, PANE, PALE)
        s.add(one, (edge, 0, mid), side * 90)
    slab(s, (x[0] - 0.4, x[1] + 0.4), (y[0], y[0] + 0.9), (z[0] - 0.45, z[1] + 0.6), PALE)
    return slab(s, (x[0] - 0.5, x[1] + 0.5), (y[1] - 1.1, y[1]), (z[0] - 0.5, z[1] + 0.8), GOLD)


def band(g, x, y, z):
    """Light between two storeys."""
    for q in z:
        slab(g, x, y, (q - 0.3, q + 0.3), LIGHT)
    for p in x:
        slab(g, (p - 0.3, p + 0.3), y, (z[0] + 0.4, z[1] - 0.4), LIGHT)


def balcony(s, at, r, n=8):
    """Half a round of floor that hangs over a crystal, with a gold rail."""
    x, y, z = at
    ring = [(math.sin(t), math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]
    s.hull([(x + a * r * k, y + h, z + b * r * k) for a, b in ring for k, h in ((1, 0), (1, -0.8), (0.55, -2.2))] + [(x, y - 4, z + 0.4)], WHITE)
    for (a, b), (c, d) in zip(ring, ring[1:]):
        s.hull([(x + p * r * k, y + h, z + q * r * k) for p, q in ((a, b), (c, d)) for k in (0.97, 1.06) for h in (-0.9, -0.2)], GOLD)
        s.hull([(x + p * r * k, y + h, z + q * r * k) for p, q in ((a, b), (c, d)) for k in (0.9, 1.0) for h in (2.9, 3.4)], GOLD)
        s.hull([(x + (p + e) * r * 0.95, y + h, z + q * r * 0.95) for p, q in (((a + c) / 2, (b + d) / 2),) for h, e in ((0, -0.05), (0, 0.05), (3, -0.02), (3, 0.02), (1.4, -0.1), (1.4, 0.1))] +
               [(x + (a + c) / 2 * r * 0.9, y + 1.4, z + (b + d) / 2 * r * 0.9)], PALE)


# ---------------------------------------------------------------- noble houses
def doorway(s, z):
    plate(s, [(-4.6, 0.02), (4.6, 0.02), (4.6, 9.6), (-4.6, 9.6), (0, 14)], (z, z + 0.5), INK)
    for q in (-1, 1):
        plate(s, [(q * 4.4, 0.02), (q * 5.9, 0.02), (q * 4.4, 9.4), (q * 5.9, 9.8)], (z, z + 1.5), WHITE)
        plate(s, [(q * 4.4, 9.4), (q * 5.9, 9.8), (0, 13), (0, 15)], (z, z + 1.5), GOLD)


def noble_door():
    """Two leaves, shut. Its origin is the middle of its foot."""
    s = Shape()
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y in ((0.08, 0.05), (4.3, 0.05), (4.3, 9.4), (0.08, 12.8)) for z in (-0.2, 0.35)], INDIGO)
        for y0, y1 in ((0.8, 4), (4.6, 8.4)):
            plate(s, [(q * 0.8, y0), (q * 3.7, y0), (q * 3.7, y1), (q * 0.8, y1 + 0.9)], (0.3, 0.6), VIOLET)
            plate(s, [(q * 1.6, y0 + 0.7), (q * 2.9, y0 + 0.7), (q * 2.9, y1 - 0.5), (q * 1.6, y1)], (0.55, 0.8), INDIGO)
        slab(s, sorted((q * 0.1, q * 4.2)), (4.05, 4.5), (0.3, 0.75), GOLD)
        s.add(hoop(0.55, 0.2, 0, GOLD, False, 8), (q * 0.9, 5.4, 0.95))
    return s.add(star(1.3, (GOLD, PALE), 8, 0.4, 0.3, flat=False), (0, 10, 0.35))


def ribs(s, xs, z, top, color=WHITE):
    for x in xs:
        rib(s, (x, 0, z), [(-4, 1.3, 1.6), (1, 1.4, 1.8), (top * 0.4, 1.0, 1.6), (top * 0.8, 1.4, 1.6), (top + 2, 3, 1.4), (top + 7, 3.7, 1), (top + 11, 2.6, 0.3)], 1.6, color)


def manor():
    """A broad front with a tall gabled bay over the door, and the balcony hanging under it."""
    s, g, f = Shape(), Shape(), SET_BACK
    block(s, g, (-19, 19), (0.02, 14.5), (-23, f), WHITE, [(-13.2, 3.4, 4.4, 8), (13.2, 3.4, 4.4, 8)])
    block(s, g, (-18.6, 18.6), (14.5, 26), (-22.8, f - 0.3), WHITE, [(-14.6, 16.8, 3, 6.4), (-9.8, 16.8, 3, 6.4), (9.8, 16.8, 3, 6.4), (14.6, 16.8, 3, 6.4)])
    block(s, g, (-5.6, 5.6), (16, 30), (-12, f + 1.6), FROST, [(0, 17.4, 5, 10)], ends=False)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y in ((6.6, 29.6), (6.6, 30.8), (0, 38), (0, 40)) for z in (f + 2.4, -13)], INDIGO)
        s.hull([(q * x, y, z) for x, y in ((6.9, 29.4), (6.9, 31.2), (0, 37.7), (0, 40.6)) for z in (f + 2.2, f + 3)], GOLD)
    s.hull([(x, y, z) for x, y in ((-5.6, 29.8), (5.6, 29.8), (0, 37.6)) for z in (-13, f + 1.8)], WHITE)
    s.add(star(2.1, (GOLD, shade(GOLD, 0.8)), 8, 0.4, 0.4, flat=False), (0, 32.6, f + 1.8))
    balcony(s, (0, 16, f + 1.4), 4.6)
    doorway(s, f)
    ribs(s, (-18.4, 18.4), f, 26)
    band(g, (-17.6, 17.6), (26.2, 27.4), (-21.8, f - 1.2))
    return s, g


def tower_house():
    """A lower wing and a round tower that stands well over it."""
    s, g, f = Shape(), Shape(), SET_BACK
    block(s, g, (-19, 8), (0.02, 14.5), (-23, f), FROST, [(-13, 3.4, 4.4, 8)])
    block(s, g, (-18.6, 7.6), (14.5, 25), (-22.8, f - 0.3), WHITE, [(-14, 16.6, 3, 5.8), (-7, 16.6, 3, 5.8), (0, 16.6, 3, 5.8)])
    at, r = (12.1, 0, -11.6), 6.8
    mix = {}
    lathe(s, at, [(r, 0.02), (r, 1.4), (r * 0.94, 1.6), (r * 0.9, 8), (r * 0.9, 14), (r * 1.02, 14.6), (r * 1.02, 15.8), (r * 0.88, 16), (r * 0.86, 23), (r * 0.86, 30), (r * 1.08, 33), (r * 1.08, 34), (r * 0.8, 34.4), (r * 0.8, 38)],
          lambda i, k: {0: DARK, 5: GOLD, 10: PALE, 11: GOLD, 12: GOLD, 1: GOLD, 4: PALE, 6: GOLD}.get(i) or mix.setdefault((i, (k + i) // 2), tone(WHITE, 0.05)), 14)
    for a in (-28, 28, 90):
        for y, h in ((4, 7), (18, 8)):
            one, light = Shape(), Shape()
            q = r * (0.92 if y < 10 else 0.86)
            window(one, 0, y, 2.6, h, q - 0.1, None, PALE)
            pane(light, 0, y, 2.6, h, q)
            s.add(one, at, a)
            g.add(light, at, a)
    for k in range(6):
        rib(s, at, [(27, r * 0.86, 0.9), (33, r * 1.15, 1.6), (37.5, r * 1.22, 1.3), (42, r, 0.4)], 1.4, yaw=30 + 60 * k)
    lathe(g, at, [(r * 0.74, 38.2), (r * 0.74, 39.6)], LIGHT, 12)
    balcony(s, (0, 16, f), 4)
    doorway(s, f)
    ribs(s, (-18.4,), f, 25)
    band(g, (-17.6, 6.4), (25.2, 26.4), (-21.8, f - 1.2))
    return s, g


def hung_house():
    """The upper house hangs in the air over the lower one, round a crystal."""
    s, g, f = Shape(), Shape(), SET_BACK
    block(s, g, (-19, 19), (0.02, 14.5), (-23, f), PETAL, [(-14.6, 3.6, 3, 7.6), (-9.6, 3.6, 3, 7.6), (9.6, 3.6, 3, 7.6), (14.6, 3.6, 3, 7.6)])
    s.hull([(x * a, y, -13.6 + b * z) for x in (-1, 1) for z in (-1, 1) for a, b, y in ((15, 6.6, 14.5), (9, 4, 15.8))], INDIGO)
    s.hull([(x * a, y, -13.6 + b * z) for x in (-1, 1) for z in (-1, 1) for a, b, y in ((17.6, 8, 20.6), (6, 3, 18.8))], INDIGO)
    block(s, g, (-18.2, 18.2), (20.5, 33), (-22.6, f + 0.9), WHITE, [(-14, 23, 3.4, 7.4), (-7.4, 23, 3.4, 7.4), (7.4, 23, 3.4, 7.4), (14, 23, 3.4, 7.4)])
    s.hull([(x, y, z) for x, z in ((-4, f + 0.8), (4, f + 0.8), (-2.4, f + 3.4), (2.4, f + 3.4)) for y in (21, 32)] + [(0, 17.8, f + 1)], FROST)
    plate(g, [(-1.9, 23), (1.9, 23), (1.9, 28.4), (-1.9, 28.4), (0, 30.6)], (f + 3.3, f + 3.62), WARM)
    s.hull([(x, y, z) for x, y, z in ((-4.6, 32, f + 0.8), (4.6, 32, f + 0.8), (-2.8, 32, f + 4), (2.8, 32, f + 4), (0, 36, f + 1.6))], GOLD)
    for x in (-15, -7.5, 7.5, 15):
        g.add(crystal(1, 5.4), (x, 17.6, f - 0.6))
    doorway(s, f)
    for x in (-18.4, 18.4):
        rib(s, (x, 0, f), [(-4, 1.3, 1.6), (1, 1.4, 1.8), (9, 1.2, 1.6), (14, 2.6, 1.6), (18, 3.6, 1.1), (21.4, 3, 0.3)], 1.6)
        rib(s, (x * 0.96, 0, f + 0.9), [(19.4, 0.6, 1.2), (24, 1.2, 1.5), (32, 1.6, 1.5), (38, 3, 1), (42, 2, 0.3)], 1.5)
    band(g, (-17, 17), (33.2, 34.4), (-21.4, f - 0.4))
    return s, g


def roof_manor():
    return roof_sweep(-3, -24, 19.2, 18.6, 12.5, (INDIGO, shade(INDIGO, 1.14)), 10, GOLD)


def roof_hung():
    return roof_spire(-2.4, -24, 19, 18.4, (VIOLET, shade(VIOLET, 0.86)), 1.12, GOLD)


def roof_tower():
    s = Shape().add(roof_sweep(-3, -24, 12.9, 12.9, 12, (VIOLET, shade(INDIGO, 1.2)), 7, GOLD), (-5.6, 0, 0))
    return s.add(roof(6.5), (12.1, 17.2, -11.6))


def court():
    """Half of a court's front rail, 12 wide, the same from both ends."""
    s = Shape()
    slab(s, (-5.2, 5.2), (0.02, 0.8), (-0.55, 0.55), WHITE)
    cut_box(s, (-5.4, 5.4), (3, 3.6), (-0.6, 0.6), GOLD, 0.12)
    for k in range(6):
        x = -4.2 + k * 1.68
        s.hull([(x + a, y, z) for a, y, z in ((-0.35, 0.8, 0), (0.35, 0.8, 0), (0, 0.8, 0.32), (0, 0.8, -0.32), (-0.6, 1.8, 0), (0.6, 1.8, 0), (0, 1.8, 0.4), (0, 1.8, -0.4), (0, 3.1, 0))], (PALE, STONE)[k % 2])
    for x in (-5.8, 5.8):
        cut_box(s, (x - 0.9, x + 0.9), (0.02, 4.6), (-0.9, 0.9), WHITE, 0.18)
        slab(s, (x - 1.1, x + 1.1), (4.6, 5.1), (-1.1, 1.1), GOLD)
        s.hull([(x + a, 5.1 + y, z) for a, z, y in ((-0.7, 0, 0), (0.7, 0, 0), (0, 0.7, 0), (0, -0.7, 0), (0, 0, 2.4))], INDIGO)
    return s


def tree():
    """A blossom tree in a bowl that hangs a stud above the court."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.05, 0.5), (0.9, 1.2), (1.8, 2.2), (2.05, 2.3), (2.05, 2.7), (1.6, 2.8)], lambda i, k: (GOLD, INDIGO, GOLD, GOLD, 0x5C4A52)[i], 10)
    s.beam((0, 2.6, 0), (0.3, 5.2, 0.1), 0.6, WOOD, 6).beam((0.3, 5.1, 0.1), (-0.8, 7, -0.2), 0.42, WOOD, 5)
    for k, (x, y, z, r, c) in enumerate(((0.8, 6.9, 0.1, 4.2, ROSE), (-1, 8.1, -0.2, 4, shade(ROSE, 1.22)), (0.4, 9.8, 0.2, 3.5, 0xD88BB0), (-1.1, 6.2, 0.4, 3, 0xD88BB0), (0.9, 8.4, 0.3, 3.2, shade(ROSE, 1.12)))):
        s.rock((x, y, z), (r, r * 0.85, r * 0.95), c, k, 16)
    return s


def turret():
    """An oriel that keeps company with a house and touches it nowhere; y = 0 is the middle of its window."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, -7), (1.5, -5), (2.9, -3.6), (3.1, -3.4), (3.1, -2.8), (2.6, -2.6), (2.6, 3.4), (3.1, 3.7), (3.1, 4.3), (2, 4.6)], lambda i, k: (GOLD, INDIGO, GOLD, GOLD, WHITE, tone(WHITE, 0.04), GOLD, GOLD, INDIGO)[i], 8)
    lathe(s, (0, 0, 0), [(1.2, 5.6), (3.5, 6), (3.6, 6.5), (2, 8.4), (1, 11.2), (0.05, 16)], lambda i, k: (INK, GOLD, (INDIGO, VIOLET)[k % 2], (VIOLET, INDIGO)[k % 2], GOLD)[i], 8)
    for k in range(4):
        window(s, 0, -2, 1.5, 4.6, 2.5, None, PALE) if k == 0 else None
        rib(s, (0, 0, 0), [(-3.4, 3, 0.7), (0, 2.7, 0.7), (4, 3.4, 0.9), (6.6, 3.9, 0.3)], 0.6, GOLD, PALE, yaw=45 + 90 * k)
    return s


def turret_glow():
    s = Shape()
    pane(s, 0, -2, 1.5, 4.6, 2.5)
    lathe(s, (0, 0, 0), [(1.7, 4.75), (1.7, 5.45)], LIGHT, 8)
    return s


# ---------------------------------------------------------------- the guild halls' room
def g_back():
    s, w, z = Shape(), 18.4, -DEEP + 0.3
    slab(s, (-w, w), (0.02, HALL), (z, z + 1), shade(WHITE, 0.88))
    slab(s, (-w, w), (0.02, 1.6), (z + 0.9, z + 1.6), INDIGO)
    courses(s, (-w, w), (1.8, 12.6), z + 1, 2.7, 7, WHITE, 0.04, 0.25)
    courses(s, (-w, w), (0.4, HALL - 0.6), z, 4, 6, WHITE, 0.05, -0.35)
    slab(s, (-w, w), (13, 13.8), (z + 0.9, z + 1.7), GOLD)
    for x in (-14.4, -4.8, 4.8, 14.4):
        rib(s, (x, 0, z + 1), [(0.05, 0.9, 1), (6, 0.7, 0.9), (12, 0.9, 1), (15.4, 1.9, 1), (16.9, 2.4, 0.6)], 1.1, PALE)
    return s


def g_side():
    s = Shape()
    slab(s, (-0.5, 0.5), (0.02, HALL), (-DEEP + 1.4, -0.3), shade(WHITE, 0.88))
    slab(s, (-0.65, 0.65), (0.02, 1.6), (-DEEP + 1.5, -1), INDIGO)
    slab(s, (-0.72, 0.72), (13, 13.8), (-DEEP + 1.5, -1), GOLD)
    for f in (-1, 1):
        one = Shape()
        courses(one, (1 if f > 0 else -DEEP + 1.7, DEEP - 1.7 if f > 0 else -1), (1.8, 12.8), 0.5, 2.7, 4, WHITE, 0.04, 0.22)
        s.add(one, (0, 0, 0), 90 * f)
    return rib(s, (0, 0, -0.3), [(-6, 1.2, 1.8), (0, 1.4, 2), (10, 1.0, 1.7), (17, 1.5, 1.7), (22, 3, 1.4), (27, 3.7, 0.9), (31, 2.6, 0.3)], 1.6, WHITE)


def g_pier():
    """Front wall on one side of the doorway: 11.6 wide, a tall window, the same on both faces."""
    s = Shape()
    for x in (-4.4, 4.4):
        slab(s, (x - 1.4, x + 1.4), (0.02, HALL), (-0.7, 0.7), WHITE)
    slab(s, (-3.1, 3.1), (0.02, 3.2), (-0.7, 0.7), FROST)
    slab(s, (-3.1, 3.1), (13.8, HALL), (-0.7, 0.7), FROST)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y in ((3.1, 14), (0.01, 14), (3.1, 10.6), (0.01, 13.7)) for z in (-0.7, 0.7)], WHITE)
    for f in (0, 180):
        one = Shape()
        window(one, 0, 3.8, 6.2, 10, 0.5, None, GOLD)
        courses(one, (-5.8, -3.8), (0.4, 15), 0.7, 2.4, 1, WHITE, 0.05, 0.35)
        courses(one, (3.8, 5.8), (0.4, 15), 0.7, 2.4, 1, WHITE, 0.05, 0.35)
        courses(one, (-3, 3), (0.4, 3), 0.7, 1.3, 2, STONE, 0.06, 0.35)
        s.add(one, yaw=f)
    return s


def g_lintel():
    s = Shape()
    slab(s, (-6.7, 6.7), (13.4, HALL), (-1.2, 0.5), WHITE)
    for q in (-1, 1):  # brackets drawn out of the jambs into a point
        s.hull([(q * x, y, z) for x, y in ((6.6, 13.5), (6.6, 10.6), (0, 13.5), (3, 13)) for z in (-0.9, 0.9)], GOLD)
    slab(s, (-18.6, 18.6), (15.4, 16.2), (0.2, 1.4), GOLD)
    slab(s, (-18.6, 18.6), (16.2, HALL), (0, 1.9), WHITE)
    for x in (-15.5, -9.5, 9.5, 15.5):
        s.hull([(x + a, y, z) for a in (-0.6, 0.6) for y, z in ((15.6, 0.3), (15.6, 1.8), (12.6, 0.3))], PALE)
    return s


def g_glow():
    s = Shape()
    for x in (-12.4, 12.4):
        pane(s, x, 3.8, 6, 9.8, -0.9)
    slab(s, (-17.4, 17.4), (14.3, 14.9), (-DEEP + 1.5, -DEEP + 1.9), LIGHT)
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, z in ((17.9, -2), (17.4, -DEEP + 2.6)) for y in (14.3, 14.9)] + [(x * a, y, z) for a, z in ((18.2, -2), (17.7, -DEEP + 2.6)) for y in (14.3, 14.9)], LIGHT)
    return s


def desk():
    """A guild master's desk, bowed towards the visitor (+Z)."""
    s = Shape()
    for k in range(5):
        a = [math.radians(-40 + 16 * (k + e)) for e in (0, 1)]
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 8) for t in a for r in (7.4, 9.2) for y in (0.05, 3.2)], tone(INDIGO, 0.04))
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 8) for t in a for r in (7, 9.8) for y in (3.2, 3.8)], WHITE)
        s.hull([(math.sin(t) * r, y, math.cos(t) * r - 8) for t in a for r in (9.1, 9.5) for y in (2.7, 3.2)], GOLD)
        one = Shape()
        window(one, 0, 0.8, 1.2, 1.7, 9.1, VIOLET, GOLD)
        s.add(one, (0, 0, -8), -32 + 16 * k)
    cut_box(s, (-1.6, 1.6), (3.8, 4.05), (0, 1.3), 0xF1DFB4, 0.08)  # ledger
    lathe(s, (3, 3.8, -0.6), [(0.5, 0), (0.3, 0.3), (0.16, 0.5), (0.7, 1.1), (0.05, 1.9)], GOLD, 6)
    cut_box(s, (-1.5, 1.5), (0.05, 2.2), (-4.6, -2.4), VIOLET, 0.2)  # the seat behind it
    return s.hull([(x, y, z) for x, y in ((-1.7, 2), (1.7, 2), (-1.4, 6), (1.4, 6), (0, 7.6)) for z in (-5, -4.4)], INDIGO)


def board():
    """A board for tasks: papers pinned in rows. Faces +Z, stands on its own feet."""
    s = Shape()
    plate(s, [(-5.6, 2.6), (5.6, 2.6), (5.6, 9.4), (-5.6, 9.4), (0, 11)], (-0.2, 0.2), INK)
    for q in (-1, 1):
        rib(s, (q * 5.7, 0, 0), [(0.05, 1.2, 2.4), (3, 0.6, 1.2), (8, 0.5, 1), (11, 1.4, 0.8), (13, 1, 0.2)], 0.8)
        plate(s, [(q * 5.8, 9.2), (q * 5.8, 9.9), (0, 10.8), (0, 11.7)], (-0.4, 0.5), GOLD)
    slab(s, (-5.8, 5.8), (2.2, 2.8), (-0.4, 0.6), GOLD)
    for i in range(4):
        for j in range(3):
            x, y = -4 + i * 2.6 + 0.3 * (j % 2), 3.4 + j * 2.1
            c = (0xF6F1E8, 0xF1DFB4, SLAB, 0xF6F1E8, 0xE8C3CC)[(i * 2 + j) % 5]
            s.hull([(x + a, y + b, z) for a, b in ((0, 0.1), (1.7, 0), (1.8, 1.6), (0.1, 1.7)) for z in (0.2, 0.34)], c)
            s.box((x + 0.9, y + 1.45, 0.4), (0.3, 0.3, 0.2), ROSE if (i + j) % 2 else GOLD)
    return s


def cabinet():
    """Tall shelves of books, rolls and cases. z = 0 is its back."""
    s = Shape()
    cut_box(s, (-4.6, 4.6), (0.05, 11.6), (0.05, 0.5), INDIGO)
    for x in (-4.5, 4.5):
        cut_box(s, (x - 0.35, x + 0.35), (0.05, 12), (0.05, 2.2), WHITE, 0.12)
    for y in (0.4, 3.4, 6.4, 9.2, 11.8):
        slab(s, (-4.7, 4.7), (y, y + 0.35), (0.05, 2.1), WHITE)
        slab(s, (-4.7, 4.7), (y + 0.02, y + 0.3), (2.05, 2.3), GOLD)
    k = 0
    for y in (0.75, 3.75, 6.75, 9.55):
        x = -3.9
        while x < 3.6:
            w, h = (0.7, 1.9) if k % 4 else (1.3, 1.4)
            slab(s, (x, x + w), (y, y + h + 0.25 * (k % 3) * (y < 9)), (0.5, 1.7), (ROSE, TEAL, VIOLET, STRAW, GREEN)[k * 3 % 5])
            x, k = x + w + 0.12, k + 1
    return s.hull([(x, y, z) for x, y in ((-4.8, 12), (4.8, 12), (0, 14)) for z in (0.1, 1.2)], GOLD)


def chandelier():
    s = Shape().add(hoop(4.4, 0.45, 8, GOLD, True, 18))
    return s.add(hoop(2.6, 0.32, 4, GOLD, True, 12), (0, 1.3, 0))


# ---------------------------------------------------------------- what stands on each hall: y = 0 is the top of its walls
def deck(s):
    s.hull([(x * a, y, z) for x in (-1, 1) for a, z in ((19.4, 1.2), (18.6, -DEEP - 0.3)) for y in (0.02, 1.2)], WHITE)
    s.hull([(x * (a + 0.15), y, z) for x in (-1, 1) for a, z in ((19.4, 1.5), (18.6, -DEEP - 0.6)) for y in (1.2, 1.9)], GOLD)
    for x in (-12, -6, 0, 6, 12):  # beams over the room
        slab(s, (x - 0.5, x + 0.5), (-0.5, 0.1), (-DEEP + 1.4, -1.6), GOLD if x == 0 else PALE)
    return s


def pillars(s, r, n, y0, y1, at, wide=0.8):
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        lathe(s, (at[0] + math.sin(a) * r, 0, at[1] + math.cos(a) * r), [(wide * 1.5, y0), (wide * 1.4, y0 + 0.7), (wide, y0 + 1), (wide * 0.8, y1 - 1.4), (wide * 1.5, y1)], lambda i, j: (GOLD, WHITE, WHITE, GOLD)[i], 6)


def council():
    """A great dome that hangs over a ring of pillars."""
    s, g = deck(Shape()), Shape()
    block(s, g, (-18.4, 18.4), (1.9, 11), (-DEEP + 0.6, -0.4), WHITE, [(x, 3.6, 3, 5.4) for x in (-15, -9.6, 9.6, 15)])
    c = (0, -11.6)
    lathe(s, (0, 0, -11.6), [(11.2, 10.8), (11.2, 12), (9.6, 12.3), (9.6, 13)], lambda i, k: (GOLD, WHITE, WHITE)[i], 20)
    pillars(s, 8.6, 10, 13, 20, c)
    lathe(g, (0, 0, -11.6), [(4.6, 13.2), (3.8, 16), (4.6, 19)], lambda i, k: shade(LIGHT, (1, 0.86)[k % 2]), 10)
    lathe(s, (0, 0, -11.6), [(8, 20), (10.8, 20.3), (11.2, 21.4), (10.4, 21.8)], lambda i, k: (INK, GOLD, WHITE)[i], 20)
    lathe(g, (0, 0, -11.6), [(9.2, 21.95), (9.2, 23)], LIGHT, 20)
    lathe(s, (0, 0, -11.6), [(9.6, 23.2), (11, 23.5), (11.1, 24.2), (10.6, 27), (8.8, 30.4), (5.8, 33), (2.6, 34.4), (2.4, 35.6), (0.5, 36.2), (0.3, 40), (0.02, 43)],
          lambda i, k: (INK, GOLD, *[(INDIGO, shade(INDIGO, 1.16), GOLD, shade(INDIGO, 1.08))[k % 4]] * 4, GOLD, GOLD, PALE, GOLD)[i], 20)
    for x in (-1, 1):  # two small ones at the corners
        lathe(s, (x * 14.6, 0, -5.6), [(3.2, 10.9), (3.2, 12), (2.6, 12.3), (2.6, 15), (3.3, 15.4), (3.3, 16), (2.9, 18), (1.4, 20), (0.3, 20.6), (0.02, 25)], lambda i, k: (GOLD, WHITE, WHITE, GOLD, GOLD, INDIGO, INDIGO, GOLD, GOLD)[i], 10)
    return s, g


def explorers():
    """A ship's hull turned over for a roof, with its sails still set and a turning globe at the masthead."""
    s, g = deck(Shape()), Shape()
    block(s, g, (-18.2, 18.2), (1.9, 10), (-DEEP + 0.8, -0.6), WHITE, [(x, 3.4, 3, 5) for x in (-14, -8, 8, 14)])
    band(g, (-17, 17), (10.2, 11.3), (-DEEP + 2, -1.8))
    cols, xs, c = (TEAL, shade(TEAL, 0.86), shade(TEAL, 1.12)), np.linspace(-20.4, 20.4, 13), -11.6

    def rib_at(x):
        t = abs(x) / 20.4
        d, lift, top = 12.2 * (1 - t ** 3) ** 0.5 + 0.5, 5.5 * t ** 4, 22 + 7 * t ** 3
        return [(x, 11.5 + lift, c + d), (x, 15 + lift, c + d * 1.04), (x, 18.8 + 0.6 * lift, c + d * 0.72), (x, top, c)]
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        p, q = rib_at(a), rib_at(b)
        for side in (1, -1):
            def m(v, side=side):
                return (v[0], v[1], c + side * (v[2] - c))
            for i in range(3):
                low = [m(p[i]), m(q[i]), m(p[i + 1]), m(q[i + 1])]
                s.hull(low + [(v[0], v[1] - 0.5, c + (v[2] - c) * 0.86) for v in low], tone(cols[(i + k) % 3], 0.05))
            s.hull([m(v) for v in (p[0], q[0])] + [(v[0], v[1] - 0.9, v[2]) for v in (m(p[0]), m(q[0]))] + [(v[0], v[1] - d, v[2] + side * 0.6) for v in (m(p[0]), m(q[0])) for d in (0, 0.9)], GOLD)
        s.hull([(v[0], v[1] + h, c + z) for v in (p[3], q[3]) for h in (-0.8, 0.7) for z in (-0.6, 0.6)], GOLD)
        s.hull([(v[0], v[1] - 0.2, c + z * (1 - abs(v[0]) / 24)) for v in (p[0], q[0]) for z in (-10.5, 10.5)] + [(v[0], v[1] + 0.3, c) for v in (p[0], q[0])], INK)
    for x in (-1, 1):
        rib(s, (x * 20, 0, c), [(17, 0, 1.6), (25, 1.6, 1.8), (32, 3, 1.4), (37, 2, 0.4)], 1.4, GOLD, PALE, yaw=90 * x)
    s.beam((0, 21, c), (0, 38, c), 0.9, WOOD, 6)
    for q in (-1, 1):  # sails
        for y0, y1, w0, w1 in ((23.4, 29, 9, 6), (29.6, 34, 5.8, 3)):
            s.hull([(q * x, y, c + z) for x, y, z in ((0.7, y0, 0), (w0, y0 + 0.6, 1.2), (0.7, y1, 0), (w1, y1, 0.4), (w0 * 0.6, (y0 + y1) / 2, 2))], WHITE if y0 < 25 else FROST)
            s.beam((q * 0.3, y1 + 0.2, c), (q * (w1 + 0.6), y1 + 0.2, c + 0.4), 0.35, GOLD, 5)
    lathe(g, (0, 0, c), [(0.1, 38.6), (1.9, 39.6), (2.4, 41), (1.9, 42.4), (0.1, 43.4)], LIGHT, 9)
    s.add(hoop(3.3, 0.35, 4, GOLD, False, 16), (0, 41, c)).add(hoop(3.3, 0.35, 4, GOLD, True, 16), (0, 41, c))
    return s, g


def merchants():
    """Three stepped gables like stacked chests, and gold turning over the tallest."""
    s, g = deck(Shape()), Shape()
    for x, w, top, color, z in ((-12.4, 5.9, 14, WHITE, -1.6), (0, 6.3, 21, FROST, 0.2), (12.4, 5.9, 14, WHITE, -1.6)):
        wins = [(x - 2.6, 4, 2.6, 6), (x + 2.6, 4, 2.6, 6)] + ([(x - 2.6, 13, 2.6, 5.6), (x + 2.6, 13, 2.6, 5.6)] if top > 15 else [])
        block(s, g, (x - w, x + w), (1.9, top), (-DEEP + 0.8, z), color, wins, ends=x != 0)
        for k in range(4):  # steps of the gable, every one capped in gold
            h, a = top + 3.1 * k, w * (1 - 0.24 * k)
            slab(s, (x - a, x + a), (h, h + 2.6), (z - 2.2, z + 0.2), tone(color, 0.03))
            slab(s, (x - a - 0.4, x + a + 0.4), (h + 2.6, h + 3.1), (z - 2.5, z + 0.6), GOLD)
        s.hull([(x + q, y, d) for q, y in ((-w - 0.3, top), (w + 0.3, top), (0, top + 11)) for d in (z - 2.4, -DEEP + 0.4)], shade(TEAL, 0.9))
        for q in (-1, 1):
            for k in range(4):
                a, b = k / 4, (k + 1) / 4
                s.hull([(x + q * (w + 0.5) * (1 - t), top + 11 * t + h + 0.25, d) for t in (a, b) for h in (0, 0.55 if t == b else 1.0) for d in (z - 2.6, -DEEP + 0.1)], tone(TEAL if k % 2 else shade(TEAL, 0.84), 0.05))
        s.add(star(1.9, (GOLD, shade(GOLD, 0.8)), 8, 0.45, 0.4, flat=False), (x, top + 3, z + 0.2))
        s.hull([(x + a, top + 12.3 + y, z - 1 + b) for a, b, y in ((-0.7, 0, 0), (0.7, 0, 0), (0, 0.7, 0), (0, -0.7, 0), (0, 0, 4))], GOLD)
    for k in range(3):  # coins on edge, one over another, apart in the air
        r = 2.9 - 0.7 * k
        s.hull([(a, 39.8 + k * 4.6 + b, -1 + d) for a, b in disc(r, sides=12) for d in (-0.35, 0.35)], GOLD)
        s.hull([(a, 39.8 + k * 4.6 + b, -1 + d) for a, b in disc(r * 0.7, sides=4) for d in (-0.55, 0.55)], shade(GOLD, 1.18))
    g.add(crystal(0.9, 5), (0, 36.6, -1))
    return s, g


def mages():
    """A tower that turns as it climbs, held apart in three by rings, with a bare crystal for a crown."""
    s, g = deck(Shape()), Shape()
    block(s, g, (-18.4, 18.4), (1.9, 9), (-DEEP + 0.8, -0.6), FROST, [(x, 3.2, 2.6, 4.4) for x in (-15, -10.5, 10.5, 15)])
    c = -11.6
    lathe(s, (0, 0, c), [(12, 8.9), (12, 9.8), (9.6, 10.4), (9, 11)], lambda i, k: (GOLD, VIOLET, VIOLET)[i], 8)
    for k, (y0, y1, r0, r1) in enumerate(((11, 19, 8.2, 7), (20.6, 28, 6.8, 5.6), (29.6, 36, 5.4, 4.4))):
        yaw = 22.5 * k
        mix = {}
        lathe(s, (0, 0, c), [(r0 * 1.1, y0), (r0 * 1.1, y0 + 0.8), (r0, y0 + 1), ((r0 + r1) / 2, (y0 + y1) / 2), (r1, y1 - 1.2), (r1 * 1.2, y1 - 0.7), (r1 * 1.2, y1)],
              lambda i, j, mix=mix: (GOLD, WHITE, None, None, WHITE, GOLD)[i] or mix.setdefault((i, j), tone((WHITE, FROST)[(i + j) % 2], 0.03)), 8, yaw=yaw)
        for f in range(4):
            one, light = Shape(), Shape()
            q = (r0 + r1) / 2 * math.cos(math.pi / 8)
            window(one, 0, y0 + 1.8, r0 * 0.36, (y1 - y0) * 0.62, q, None, VIOLET)
            pane(light, 0, y0 + 1.8, r0 * 0.36, (y1 - y0) * 0.62, q + 0.1, LIGHT)
            s.add(one, (0, 0, c), yaw + 90 * f + (0 if k % 2 == 0 else 22.5))
            g.add(light, (0, 0, c), yaw + 90 * f + (0 if k % 2 == 0 else 22.5))
        lathe(g, (0, 0, c), [(r1 * 0.8, y1 + 0.15), (r1 * 0.8, y1 + 1.4)], LIGHT, 8)
    for k in range(6):
        rib(s, (0, 0, c), [(33, 4.6, 1), (38, 7.4, 1.6), (43, 7.8, 1.3), (48, 5, 0.4)], 1.3, GOLD, PALE, yaw=60 * k)
    g.add(crystal(2.8, 14), (0, 41.6, c))
    for x in (-1, 1):  # two lesser spires that hang over the corners
        at = (x * 14.4, 0, -6.4)
        lathe(s, at, [(0.1, 9.6), (2.8, 11.8), (3, 12.6), (2.4, 13), (2.2, 17.6), (3, 18.2), (3, 18.8), (1.6, 21), (0.8, 24.6), (0.02, 30)], lambda i, k: (GOLD, GOLD, GOLD, WHITE, GOLD, GOLD, (VIOLET, INDIGO)[k % 2], VIOLET, GOLD)[i], 8)
        g.add(crystal(0.8, 3), (at[0], 9.9, at[2]))
    return s, g


def hunters():
    """A long steep roof of green under a pair of antlers."""
    s, g = deck(Shape()), Shape()
    block(s, g, (-18.4, 18.4), (1.9, 9.4), (-DEEP + 0.8, -0.6), WHITE, [(x, 3.2, 2.8, 4.8) for x in (-14.6, -9.4, 9.4, 14.6)])
    band(g, (-17, 17), (9.6, 10.7), (-DEEP + 2, -1.8))
    s.add(roof_sweep(1.6, -DEEP - 1, 19.2, 18.6, 15.5, (GREEN, shade(GREEN, 0.84), shade(GREEN, 1.1)), 10, GOLD), (0, 10.9, 0))
    c = -11.4

    def branch(points, thick, color):
        for k, (a, b) in enumerate(zip(points, points[1:])):
            t = [thick * (1 - 0.8 * (k + e) / (len(points) - 1)) for e in (0, 1)]
            s.hull([np.array(p) + d for p, w in ((a, t[0]), (b, t[1])) for d in ((w, 0, 0), (-w, 0, 0), (0, w, 0), (0, -w, 0), (0, 0, w), (0, 0, -w))], color if k < len(points) - 2 else GOLD)
    for q in (-1, 1):
        branch([(q * 1.4, 26, c + 2), (q * 6, 30.4, c + 3), (q * 11.6, 33, c + 3.6), (q * 15.4, 38, c + 3), (q * 15.6, 44.6, c + 1.6)], 1.25, WHITE)
        branch([(q * 5.4, 30, c + 3), (q * 6.4, 35, c + 4.4), (q * 5.4, 39.6, c + 5)], 0.85, WHITE)
        branch([(q * 10.6, 32.8, c + 3.6), (q * 11, 38, c + 5), (q * 9.8, 42.6, c + 5.6)], 0.8, WHITE)
        branch([(q * 13.8, 35.4, c + 3.4), (q * 18.4, 38, c + 4.4), (q * 20, 41.6, c + 4.6)], 0.7, WHITE)
    lathe(s, (0, 0, c + 1.6), [(2.6, 24.6), (2.8, 27), (1.8, 28.4), (0.3, 29)], lambda i, k: (GOLD, INDIGO, GOLD)[i], 8)
    g.add(crystal(1.7, 8), (0, 33.6, c + 3))
    return s, g


# ---------------------------------------------------------------- signs
def draw_scales(s, z):
    plate(s, [(-0.28, -2.7), (0.28, -2.7), (0.2, 2.9), (-0.2, 2.9)], (z, z + 0.5), GOLD)
    plate(s, [(-1.6, -3.1), (1.6, -3.1), (0.9, -2.5), (-0.9, -2.5)], (z, z + 0.5), GOLD)
    plate(s, [(-3, 1.7), (3, 1.7), (3, 2.1), (-3, 2.1)], (z + 0.1, z + 0.6), WHITE)
    s.add(star(1.1, (GOLD, WHITE), 4, 0.4, 0.4, flat=False), (0, 3.1, z + 0.2))
    for q in (-1, 1):
        for a in (-1, 1):
            s.beam((q * 2.7, 1.8, z + 0.3), (q * 2.7 + a * 0.95, -0.7, z + 0.3), 0.14, WHITE, 3)
        plate(s, [(q * 2.7 - 1.25, -0.7), (q * 2.7 + 1.25, -0.7), (q * 2.7 + 0.6, -1.5), (q * 2.7 - 0.6, -1.5)], (z, z + 0.6), GOLD)


def draw_compass(s, z):
    s.add(hoop(3.1, 0.4, 0, GOLD, False, 16), (0, 0, z + 0.2))
    one = Shape()
    for q, c in ((1, ROSE), (-1, WHITE)):
        plate(one, [(-0.85, 0), (0.85, 0), (0, q * 3.3)], (0.2, 0.7), c)
    a = math.radians(-35)
    one.verts = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), q) for x, y, q in one.verts]
    s.add(one, (0, 0, z)).add(star(1.6, (TEAL, shade(TEAL, 1.2)), 4, 0.3, 0.2, 45, flat=False), (0, 0, z))
    return plate(s, disc(0.5, sides=8), (z + 0.6, z + 1), GOLD)


def draw_coins(s, z):
    for x, y, r in ((-1.4, -1.1, 1.8), (1.5, -1.2, 1.7), (0.1, 1.3, 2)):
        plate(s, disc(r, (x, y), 12), (z + 0.15 * (y > 0), z + 0.4 + 0.2 * (y > 0)), GOLD)
        plate(s, disc(r * 0.76, (x, y), 12), (z + 0.4, z + 0.55 + 0.2 * (y > 0)), shade(GOLD, 1.2))
        plate(s, disc(r * 0.42, (x, y), 4), (z + 0.5, z + 0.72 + 0.2 * (y > 0)), shade(GOLD, 0.7))


def draw_moon(s, z):
    for k in range(8):
        a, b = (math.radians(50 + t * 32.5) for t in (k, k + 1))
        inner = [3 - 1.5 * math.sin(math.pi * t / 8) for t in (k, k + 1)]
        plate(s, [(math.cos(t) * r, math.sin(t) * r) for t, r in ((a, 3.1), (b, 3.1), (a, inner[0]), (b, inner[1]))], (z, z + 0.5), WHITE)
    s.add(star(1.9, (GOLD, shade(GOLD, 1.2)), 5, 0.42, 0.5, flat=False), (1.1, 0.1, z))


def draw_bow(s, z):
    for k in range(8):
        a, b = (math.radians(-68 + t * 17) for t in (k, k + 1))
        plate(s, [(-1.4 + math.cos(t) * (r + 0.24 * math.cos(t * 1.2)), math.sin(t) * r) for t in (a, b) for r in (3, 3.5)], (z, z + 0.5), GOLD if k in (0, 7) else STRAW)
    s.beam((-0.2, -3.1, z + 0.2), (-0.2, 3.1, z + 0.2), 0.14, WHITE, 3)
    plate(s, [(-3.2, -0.18), (2.8, -0.18), (2.8, 0.18), (-3.2, 0.18)], (z + 0.4, z + 0.7), WHITE)
    plate(s, [(2.5, -0.8), (2.5, 0.8), (3.9, 0)], (z + 0.35, z + 0.75), SLAB)
    for q in (-1, 1):
        plate(s, [(-3.3, 0), (-2.1, 0), (-2.7, q * 0.8), (-3.7, q * 0.8)], (z + 0.35, z + 0.6), GREEN)


# ---------------------------------------------------------------- shrines
def shrine_rib():
    """One of four; it leans over the floor (+Z is inwards) and lets the roof go at the top."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.6, 0.02), (2.6, 0.9), (2, 1.2), (1.7, 2.4)], lambda i, k: (DARK, GOLD, WHITE)[i], 8)
    rib(s, (0, 0, 0), [(1, 1.2, 2.6), (8, 0.4, 2.3), (15, 0.6, 2), (21, 2.4, 1.8), (26, 5.2, 1.4), (30, 8, 0.4)], 2.2, WHITE)
    rib(s, (0, 0, 0), [(12, -0.6, 1), (18, -1.6, 1.2), (24, -2.2, 0.9), (28, -1.2, 0.3)], 1.3, GOLD, PALE)
    for y in (6, 14):
        lathe(s, (0, y, -0.6 + 0.02 * y), [(1.5, -0.4), (1.75, -0.2), (1.75, 0.2), (1.5, 0.4)], GOLD, 8)
    return s


def shrine_roof():
    """A flower of white and indigo that hangs by the crystal through its heart; y = 0 is its rim."""
    s = Shape()
    lathe(s, (0, 0, 0), [(2.8, 2.2), (9, 0.4), (14.4, -0.4), (15.2, 0.2), (12, 2.4), (7.6, 4.6), (4, 6.4), (2.6, 6.8)], lambda i, k: (INK, INDIGO, GOLD, (WHITE, INDIGO)[k // 2 % 2], (INDIGO, VIOLET)[k // 2 % 2], (WHITE, INDIGO)[k // 2 % 2], GOLD)[i], 16, step=0.86)
    for k in range(8):
        rib(s, (0, 0, 0), [(-0.6, 12.6, 1.4), (1.6, 14.6, 1.6), (4.6, 15.4, 1.2), (7.6, 13.6, 0.3)], 0.9, GOLD, PALE, yaw=45 * k + 11.25)
    return s


def shrine_spire():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, 0), (2.2, 1.6), (4, 2.4), (4.2, 3.1), (2.6, 4.6), (1.7, 8), (1.1, 13), (0.02, 20)], lambda i, k: (GOLD, GOLD, GOLD, (WHITE, INDIGO)[k % 2], (INDIGO, WHITE)[k % 2], VIOLET, GOLD)[i], 8)
    for k in range(4):
        rib(s, (0, 0, 0), [(2, 4, 0.8), (4.6, 5.2, 0.9), (8, 4.6, 0.7), (11, 2.8, 0.2)], 0.8, GOLD, PALE, yaw=90 * k)
    return s


def altar():
    """A stepped dais with a bowl, and the compass of Fate set round it in the floor."""
    s = Shape()
    s.add(star(9, (GOLD, shade(GOLD, 0.82)), 8, 0.42, 0.12), (0, 0.02, 0))
    for k, (r, y) in enumerate(((5.6, 0.9), (4.4, 1.8), (3.2, 2.7))):
        lathe(s, (0, 0, 0), [(r, y - 0.95), (r, y - 0.25), (r + 0.15, y - 0.2), (r + 0.15, y)], lambda i, j, k=k: ((FROST, WHITE, FROST)[k], GOLD, GOLD)[i], 12)
    return lathe(s, (0, 0, 0), [(1.3, 2.6), (0.8, 3.4), (0.9, 4), (2.3, 5), (2.5, 5.6), (2.1, 5.7), (0.6, 5.1)], lambda i, k: (GOLD, WHITE, INDIGO, GOLD, GOLD, INK)[i], 10)


def screen():
    """Pointed panels at the back of a shrine. z = 0 is its foot; it faces +Z."""
    s = Shape()
    slab(s, (-13.5, 13.5), (0.02, 1.2), (-0.9, 0.9), DARK)
    for x, w, h in ((-11, 2.3, 10), (-6, 2.4, 13.5), (0, 3.2, 18), (6, 2.4, 13.5), (11, 2.3, 10)):
        plate(s, [(x - w, 1), (x + w, 1), (x + w, h - w * 1.5), (x - w, h - w * 1.5), (x, h)], (-0.5, 0.5), WHITE)
        for f in (0, 180):
            one = Shape()
            window(one, 0, 2.4, w * 1.1, h * 0.62, 0.5, INDIGO if x else VIOLET, GOLD)
            s.add(one, (x, 0, 0), f)
    s.add(star(2.4, (GOLD, WHITE), 8, 0.4, 0.4, flat=False), (0, 9.4, 0.75))
    return s


# ---------------------------------------------------------------- the set
HOUSES = dict(MANOR=(manor, roof_manor, 26 + GAP), TOWER=(tower_house, roof_tower, 25 + GAP), HUNG=(hung_house, roof_hung, 33 + GAP))
GUILDS = {"Council hall": ("COUNCIL", council, draw_scales), "Explorers' guild": ("EXPLORERS", explorers, draw_compass), "Merchants' guild": ("MERCHANTS", merchants, draw_coins),
          "Mages' guild": ("MAGES", mages, draw_moon), "Hunters' guild": ("HUNTERS", hunters, draw_bow)}


def noble(kit, r, y, n):
    put, k = at_lot(r, y), r["wide"] / WIDE * (0.98 if r["outward"] else 1)  # backs of an outward row crowd together
    names = list(HOUSES)
    name = names[n % 3]
    top = "TOWER" if name == "TOWER" else ("MANOR", "HUNG")[(n // 3 + (name == "HUNG")) % 2]
    put(kit, "WU_BASE", scale=k)
    put(kit, "WU_STAIR", scale=min(1.05, k))
    put(kit, f"WU_{name}", scale=k)
    put(kit, f"WU_ROOF_{top}", 0, HOUSES[name][2] * k, scale=k)
    put(kit, "WU_DOOR", 0, 0, (SET_BACK + 0.65) * k, scale=k)
    for x in (-1, 1):
        put(kit, "WU_COURT", x * 13.1 * k, 0, -0.9 * k, scale=k)
        put(kit, "WU_TREE", x * 9.4 * k, 0, -2.8 * k, 60 * n * x, 0.9 * k)
        put(kit, "WU_LAMP_GLOW", x * 7.2 * k, 9.4 * k, -0.9 * k, scale=k)
    if name != "TOWER":
        put(kit, "WU_TURRET", (15.4, -15.4)[n % 2] * k, 21 * k, -1.6 * k, scale=k)


def guild(kit, r, y):
    put = at_lot(r, y)
    name = GUILDS[r["name"]][0]
    put(kit, "WU_BASE")
    put(kit, "WU_STAIR")
    put(kit, "WU_HALL_BACK")
    for x in (-1, 1):
        put(kit, "WU_HALL_SIDE", x * 18.78, 0, 0, x * 1.9)
        put(kit, "WU_HALL_PIER", x * 12.4, 0, -0.9)
        put(kit, "WU_LAMP_GLOW", x * 7.6, 10, 2.4)
    put(kit, "WU_HALL_LINTEL")
    put(kit, "WU_HALL_GLOW")
    put(kit, f"WU_{name}", 0, HALL)
    put(kit, f"WU_SIGN_{name}", 0, 20.4, 2.5)
    put(kit, "WU_SIGN_RING", 0, 20.4, 2.9)
    put(kit, "WU_CHANDELIER", 3, 13, -10.5)
    put(kit, "WU_LAMP_GLOW", 3, 12.2, -10.5)
    put(kit, "WU_DESK", -10.5, 0, -12.6, 30)
    put(kit, "WU_BOARD", 5.6, 0, -20.2)
    put(kit, "WU_CABINET", 17.4, 0, -15.4, -90)


def shrine(kit, r, y):
    put, k = at_lot(r, y), r["wide"] / WIDE
    lift = (r["tall"] - 40) * 0.5  # the tallest lets its spire climb higher
    put(kit, "WU_BASE", scale=k)
    put(kit, "WU_STAIR")
    for x in (-1, 1):
        for z in (-3.4, -20):
            put(kit, "WU_SHRINE_RIB", x * 16.2 * k, 0, z * k, math.degrees(math.atan2(-x * 16, -11.7 - z)), k)
    put(kit, "WU_SHRINE_ROOF", 0, 26 * k, -11.7 * k, scale=k * 0.86)
    put(kit, "WU_CORE_GLOW", 0, 36.5 * k + lift * 0.5, -11.7 * k, scale=k)
    put(kit, "WU_SHRINE_RING", 0, 36.5 * k + lift * 0.5, -11.7 * k, scale=k)
    put(kit, "WU_SHRINE_SPIRE", 0, 45 * k + lift, -11.7 * k, scale=k)
    put(kit, "WU_ALTAR", 0, 0, -11.4 * k, scale=k)
    put(kit, "WU_CORE_GLOW", 0, 10.4 * k, -11.4 * k, scale=k * 0.6)
    put(kit, "WU_SHRINE_SCREEN", 0, 0, -21.6 * k, scale=k)


def main():
    kit = Set("city_wayhaven_upper")
    kit.mesh("WU_BASE", base())
    kit.mesh("WU_STAIR", steps(13, 9, 1.15, 1.7, GOLD))
    for name, (house, top, _) in HOUSES.items():
        walls, light = house()
        kit.mesh(f"WU_{name}", walls)
        kit.mesh(f"WU_{name}_GLOW", light, solid=False)
        kit.fit(f"WU_{name}", f"WU_{name}_GLOW")
        kit.mesh(f"WU_ROOF_{name}", top(), solid=False)
    kit.mesh("WU_DOOR", noble_door())
    kit.mesh("WU_COURT", court())
    kit.mesh("WU_TREE", tree(), anim="Hover")
    kit.mesh("WU_TURRET", turret(), solid=False)
    kit.mesh("WU_TURRET_GLOW", turret_glow(), solid=False)
    kit.fit("WU_TURRET", "WU_TURRET_GLOW")
    kit.mesh("WU_LAMP_GLOW", lamp(), solid=False, anim="Hover", effect="Lamp")
    for name, make in dict(BACK=g_back, SIDE=g_side, PIER=g_pier, LINTEL=g_lintel).items():
        kit.mesh(f"WU_HALL_{name}", make())
    kit.mesh("WU_HALL_GLOW", g_glow(), solid=False)
    for name, crown, draw in GUILDS.values():
        walls, light = crown()
        kit.mesh(f"WU_{name}", walls)
        kit.mesh(f"WU_{name}_GLOW", light, solid=False, effect="Glow")
        kit.fit(f"WU_{name}", f"WU_{name}_GLOW")
        kit.mesh(f"WU_SIGN_{name}", sign(draw), solid=False, anim="Float")
    kit.mesh("WU_SIGN_RING", hoop(5.4, 0.55, 8, flat=False, sides=20), solid=False, anim="Roll")
    kit.mesh("WU_CHANDELIER", chandelier(), solid=False, anim="Spin")
    kit.mesh("WU_DESK", desk())
    kit.mesh("WU_BOARD", board())
    kit.mesh("WU_CABINET", cabinet())
    kit.mesh("WU_SHRINE_RIB", shrine_rib())
    kit.mesh("WU_SHRINE_ROOF", shrine_roof(), solid=False)
    kit.mesh("WU_SHRINE_SPIRE", shrine_spire(), solid=False, anim="Float")
    kit.mesh("WU_SHRINE_RING", hoop(6.4, 0.7, 8, sides=24), solid=False, anim="Spin")
    kit.mesh("WU_CORE_GLOW", crystal(2.2, 9.5), solid=False, anim="Hover", effect="Glow")
    kit.mesh("WU_ALTAR", altar())
    kit.mesh("WU_SHRINE_SCREEN", screen())

    n, found = 0, rows(("upper rows", "noble"), ("upper rows", "guild"), ("upper rows", "faith"))
    for r in found:
        r["floor"] = floor_of(r)
        if r["kind"] == "noble":
            noble(kit, r, r["floor"], n)
            n += 1
        elif r["kind"] == "guild":
            guild(kit, r, r["floor"])
        else:
            shrine(kit, r, r["floor"])
    kit.free(*kit.meshes)  # floors are set from the ground under each lot, with footings that go below it

    for r in found:
        if r["kind"] == "guild":
            look(kit, r["name"].split("'")[0].split()[0].lower(), r, r["floor"], (-11, 7, 34), (0, 25, -6))
    a = next(r for r in found if r["name"].startswith("Explorers"))
    look(kit, "hall_in", a, a["floor"], (5, 6, 1.5), (-3, 5.5, -16))
    look(kit, "hall_out", a, a["floor"], (-9, 6.5, -20), (8, 6, 0))
    b = [r for r in found if r["kind"] == "faith"]
    look(kit, "shrine", b[1], b[1]["floor"], (-9, 6, 32), (0, 21, -10))
    look(kit, "shrine_in", b[0], b[0]["floor"], (6, 5.5, 5), (-1, 9, -14))
    c = [r for r in found if r["kind"] == "noble"]
    look(kit, "noble_door", c[5], c[5]["floor"], (4, 5, 19), (0, 12, -5))
    look(kit, "street", c[6], c[6]["floor"], (16, 6, 21), (-46, 16, 2))
    d = max(c, key=lambda r: r["floor"] - r["door"])
    look(kit, "steep", d, d["floor"], (-24, 1, 17), (4, 6, -6))
    look(kit, "backs", c[2], c[2]["floor"], (-40, 16, -40), (0, 14, -10))
    kit.view("air", (-60, 420, 790), (-80, 278, 960))
    kit.view("west", (-330, 330, 1200), (-450, 280, 1290))
    kit.finish()


if __name__ == "__main__":
    main()
