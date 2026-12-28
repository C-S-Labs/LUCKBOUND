"""The citadel on the crown of Wayhaven's castle: the wall and stair that lead up to it, the great hall with Fate's throne, and the
broken spire that hangs over it. It is the seat of the kingdom, and its spire is the skyline of the whole continent.

The hall is round, a wheel with a pillar at every twelfth part, so that everything in it turns about one point: the crystal at the
spire's heart, which hangs down through the open top of the ceiling. Above it nothing touches. Each piece of the spire is cradled by the
crystal under it, and rings of gold turn round the gaps. A ring at its waist hands its light on to the eight towers of the outer wall.

Pieces of the hall are drawn round its middle, those of the crown's edge round the crown's. +Z faces the plaza; angles are degrees from
there; local Y = 0 is CROWN_Y. Heights and places come from continent/castle_hill.py.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape
import castle_hill as hill
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, STONE, VIOLET, banner, crystal, face, hoop, rose, tone, tower_kit
from town_wayhaven import lathe, shade, star

NIGHT, DEEP = 0x2A2560, 0x37317E  # the ceiling and the dark stones of the floor
PAVE, FLOOR = 0.6, 3.0  # tops of the crown's paving and of the hall's floor
UPPER = FLOOR + 28  # the gallery
BACK = 8  # the hall's middle lies this far behind the crown's
WALL, EAVES = 47.6, 63.6  # inner face of the hall's wall, top of its cornice
PILLARS = 34  # radius of the pillar ring
STAIR_HALF, STAIR_END, STAIR_FOOT = 22, 81, 134  # of the ceremonial stair, from the crown's middle
LOW = hill.INNER_Y - hill.CROWN_Y
CLIMB, CLIMB_TURN, CLIMB_FROM = 8, 24, 33  # steps in a piece of the gallery stairs, the degrees it turns, where they start
WAIST = (47, 160)  # radius and height of the ring that hands out the power
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- drawing round an axis
def at(a, r, y):
    t = math.radians(a)
    return math.sin(t) * r, y, math.cos(t) * r


def ring(s, a, b, section, color, parts=1):
    """A curved block between two angles; section is its outline as (radius, height) corners."""
    cuts = np.linspace(a, b, parts + 1)
    for p, q in zip(cuts, cuts[1:]):
        s.hull([at(t, r, y) for t in (p, q) for r, y in section], color)
    return s


def run(s, angles, section, color):
    """Curved blocks whose outline changes with the angle: section(angle) gives it."""
    for k, (p, q) in enumerate(zip(angles, angles[1:])):
        s.hull([at(t, r, y) for t in (p, q) for r, y in section(t)], color(k) if callable(color) else color)
    return s


def rect(r0, r1, y0, y1):
    return [(r0, y0), (r1, y0), (r1, y1), (r0, y1)]


def blade(s, path, wide, deep, color, tip=None, x=0.0):
    """A swept rib in the plane of +Z and up, through (radius, height) points, with a width and a depth at each."""
    p, cuts = np.array(path, float), []
    for k in range(len(p)):
        d = p[min(k + 1, len(p) - 1)] - p[max(k - 1, 0)]
        n = np.array([d[1], -d[0]]) / np.hypot(*d) * deep[k] / 2
        cuts.append([(x + i * wide[k] / 2, p[k][1] + j * n[1], p[k][0] + j * n[0]) for i in (-1, 1) for j in (-1, 1)])
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        s.hull(a + b, tip if tip and k == len(cuts) - 2 else shade(color, 1 - 0.05 * (k % 2)))
    return s


def around(s, part, angles):
    for a in angles:
        s.add(part, yaw=a)
    return s


def band(s, r, y, thick, color, sides=24, center=(0, 0)):
    """A thin level ring of light or metal."""
    for k in range(sides):
        pts = [at(360 * (k + e) / sides, q, h) for e in (0, 1) for q, h in rect(r - thick / 2, r + thick / 2, y - thick / 2, y + thick / 2)]
        s.hull([(px + center[0], h, pz + center[1]) for px, h, pz in pts], color)
    return s


def gem(profile, sides=8):
    """A long crystal, its facets in several depths of light."""
    return lathe(Shape(), (0, 0, 0), profile, lambda i, k: shade(LIGHT, (1, 0.8, 0.92, 0.74)[(k + i) % 4]), sides)


# ---------------------------------------------------------------- the crown's edge and the ceremonial stair
EDGE = 16.6  # degrees each side of the front that the stair takes
EDGE_PARTS = 24
EDGE_TURN = (360 - 2 * EDGE) / EDGE_PARTS


def crown_wall():
    """Holds up the crown: leaning stone on a dark foot, a walk along its top and a low parapet."""
    s, h = Shape(), EDGE_TURN / 2
    ring(s, -h, h, [(79.3, LOW - 6), (95.4, LOW - 6), (94, LOW + 4.6), (79.3, LOW + 4.6)], DARK, 2)
    ring(s, -h, h, rect(79.3, 94.6, LOW + 4.6, LOW + 5.8), PALE, 2)
    ring(s, -h, h, [(79.3, LOW + 5.8), (92.6, LOW + 5.8), (90.4, -3.4), (79.3, -3.4)], shade(STONE, 0.84), 2)
    y = LOW + 6
    for row, tall in enumerate((5.4, 4.8, 4.2, 2.1)):
        cuts = [-h, *(np.linspace(-h, h, 4)[1:-1] + (1.1 if row % 2 else -1.1) + rng.uniform(-0.4, 0.4, 2)), h]
        for a, b in zip(cuts, cuts[1:]):
            lean, proud = 92.6 - 2.2 * (y - LOW - 5.8) / 16.8, rng.uniform(0.25, 0.8)
            ring(s, a + 0.09, b - 0.09, [(lean - 1, y + 0.15), (lean + proud, y + 0.15), (lean + proud - 0.1 * tall, y + tall - 0.15), (lean - 1, y + tall - 0.15)], tone(STONE, 0.09))
        y += tall
    ring(s, -h, h, [(79.3, -3.4), (91.2, -3.4), (92.8, -1.4), (92.8, -0.9), (79.3, -0.9)], PALE, 2)
    ring(s, -h, h, rect(92.7, 93.2, -1.3, -0.95), GOLD, 2)
    ring(s, -h, h, rect(79.1, 92.4, -0.9, 0.5), tone(DARK, 0.03), 2)
    ring(s, -h, h, [(89.8, 0.5), (91.9, 0.5), (92.3, 2.8), (90, 2.8)], tone(STONE), 2)
    ring(s, -h, h, rect(89.5, 92.8, 2.8, 3.7), PALE, 2)
    for a in (-h * 0.52, h * 0.52):  # leaning blades, as on the outer wall
        s.hull([at(a + d, r, y) for d, r, y in ((-1.1, 90.3, 3.7), (-1.1, 92, 3.7), (1.1, 90.3, 3.7), (1.1, 92, 3.7), (-1.2, 91.4, 5.9), (1.2, 91.4, 5.9), (0, 93, 8.2))], INDIGO)
    one = blade(Shape(), [(96, LOW - 6), (94.4, LOW + 7), (92.6, -5), (93.9, 2), (95.8, 7), (95.2, 12)], (3.6, 3.4, 3, 2.7, 1.8, 0.4), (5, 4.6, 3.6, 3.2, 2, 0.5), PALE, GOLD)
    return s.add(one, yaw=-h)


def crown_glow():
    """One line of light under the whole parapet."""
    return ring(Shape(), EDGE + 0.6, 360 - EDGE - 0.6, rect(91, 91.75, -4.5, -3.8), LIGHT, 48)


def terrace():
    """Paving over the crown, with the compass at the head of the stair. The hall stands on it."""
    s = lathe(Shape(), (0, 0, 0), [(79.6, -3), (79.6, 0.4), (79, PAVE - 0.15)], shade(DARK, 1.2), 48)
    edges = (79.2, 70.6, 62, 53.6, 45)
    for n, (b, a) in enumerate(zip(edges, edges[1:])):
        count = round(2 * math.pi * b / (9.5, 11, 9, 10)[n])
        for k in range(count):
            t = [360 * (k + e) / count for e in (0.02, 0.98)]
            pts = [at(q, r, y) for q in t for r in (a + 0.18, b - 0.18) for y in (0, PAVE)]
            if min(math.hypot(x, z + BACK) for x, _, z in pts) > 55.4:
                s.hull(pts, tone((PALE, STONE, shade(VIOLET, 1.25), STONE)[n], 0.06))
    s.add(star(7.6, (GOLD, shade(GOLD, 0.8)), 8, 0.38, 0.12), (0, PAVE - 0.02, STAIR_END - 9.5))
    return band(s, 8.4, PAVE + 0.02, 0.5, INDIGO, 24, (0, STAIR_END - 9.5))


def great_stair():
    """Steps from the inner ward to the crown, with a band of night-blue stone up the middle."""
    s, rise = Shape(), PAVE - LOW
    count = math.ceil(rise / 1.22)
    deep = (STAIR_FOOT - STAIR_END) / count
    for k in range(count):
        z, top = STAIR_FOOT - (k + 0.5) * deep, LOW + rise * (k + 1) / count
        for side in (-1, 1):
            s.box((side * 14.6, (top + LOW - 6) / 2, z), (14.8, top - LOW + 6, deep + 0.02), tone(PALE, 0.03))
            s.box((side * 6.75, (top + LOW - 6) / 2 + 0.03, z), (0.9, top - LOW + 6.06, deep + 0.1), GOLD)
        s.box((0, (top + LOW - 6) / 2, z), (12.6, top - LOW + 6, deep + 0.04), INDIGO if k % 2 else shade(INDIGO, 1.13))
    return s


def stair_side():
    """The swept wall beside the stair. The same on both sides, so one mesh does for both."""
    s, parts, rise = Shape(), 9, PAVE - LOW

    def line(t):
        return STAIR_FOOT + 0.5 - (STAIR_FOOT + 1.5 - STAIR_END) * t, LOW + rise * t + 4.4 + 2.6 * math.sin(math.pi * t)
    for k in range(parts):
        (z0, y0), (z1, y1) = line(k / parts), line((k + 1) / parts)
        s.hull([(x, y, z) for z, top in ((z0, y0), (z1, y1)) for x, y in ((-1.5, LOW - 6), (1.5, LOW - 6), (-1.3, top), (1.3, top))], tone(STONE, 0.07))
        s.hull([(x, y + top, z) for z, top in ((z0, y0), (z1, y1)) for x in (-1.9, 1.9) for y in (0, 1.1)], PALE if k % 4 else GOLD)
        if k % 2:  # a small claw holds each lamp
            z, y = (z0 + z1) / 2, (y0 + y1) / 2 + 1.1
            for x in (-1, 1):
                s.hull([(x * a, y + b, z + c) for a, b, c in ((0.5, -0.4, -0.9), (0.5, -0.4, 0.9), (1.7, 0.2, -0.5), (1.7, 0.2, 0.5), (1.9, 2.4, 0), (1.5, 2.4, 0))], GOLD)
    for y in (LOW + 3, LOW + 9.4):
        s.box((0, y, STAIR_FOOT - 0.6), (4, 1.1, 6.2), GOLD)
    path = [(STAIR_FOOT - 0.2, LOW - 6), (STAIR_FOOT - 0.8, LOW + 4), (STAIR_FOOT - 0.4, LOW + 11), (STAIR_FOOT + 1, LOW + 17), (STAIR_FOOT, LOW + 23)]
    return blade(s, path, (3.7, 3.6, 2.9, 2, 0.4), (6.4, 5.8, 4.2, 2.6, 0.5), PALE, GOLD)


def stair_lamps():
    s, parts, rise = Shape(), 9, PAVE - LOW
    for k in range(1, parts, 2):
        t = (k + 0.5) / parts
        s.add(crystal(0.95, 4.4), (0, LOW + rise * t + 7.9 + 2.6 * math.sin(math.pi * t), STAIR_FOOT + 0.5 - (STAIR_FOOT + 1.5 - STAIR_END) * t))
    return s


# ---------------------------------------------------------------- the hall's shell
HEAD = ((5.2, 46), (3.6, 50.4), (1.9, 53.6), (0, 57))  # the window's pointed top: half its angle, height


def shell(s, a, b, blocks=2):
    """Plain wall between two angles: foot, plinth, stone courses outside, quieter ones inside, cornice."""
    parts = max(1, round((b - a) / 5))
    ring(s, a, b, [(46.2, -8), (55.4, -8), (53.8, 2.1), (46.2, 2.1)], DARK, parts)
    ring(s, a, b, [(47.1, 2.1), (54.1, 2.1), (54.1, 3.3), (52.2, 4.6), (47.1, 4.6)], PALE, parts)
    ring(s, a, b, rect(WALL, 51, 4.6, 59.8), shade(STONE, 0.84), parts)
    y = 4.7
    for row, tall in enumerate((7.6, 7, 6.6, 6.2, 5.8, 5.4, 5, 4.6, 4.2)):
        cuts = [a, *(np.linspace(a, b, blocks + 1)[1:-1] + (0.8 if row % 2 else -0.8) + rng.uniform(-0.3, 0.3, blocks - 1)), b]
        for p, q in zip(cuts, cuts[1:]):
            ring(s, p + 0.14, q - 0.14, rect(50.6, 51.4 + rng.uniform(0.05, 0.75), y + 0.15, y + tall - 0.15), tone(STONE, 0.09))
        if row % 2 == 0:
            ring(s, a + 0.2, b - 0.2, rect(WALL - rng.uniform(0.15, 0.4), WALL + 0.4, y + 0.1, y + tall + 5), tone(shade(STONE, 0.94), 0.05), parts)
        y += tall
    return s


def cornice(s, a, b, parts):
    ring(s, a, b, rect(50.8, 52.5, 57.4, 58.5), GOLD, parts)
    ring(s, a, b, [(46.6, 59.8), (51.8, 59.8), (55, 62.2), (55, EAVES), (46.6, EAVES)], PALE, parts)
    ring(s, a, b, rect(54.9, 55.5, 62.4, 63.2), GOLD, parts)
    ring(s, a, b, rect(46.1, 47.4, 60.6, 61.8), GOLD, parts)
    return s


RIB = [(58, -8), (56.6, 5), (54.6, 22), (53.8, 42), (55.4, 56), (58.4, 67), (59.4, 77), (57.4, 88)]


def outer_rib(a):
    s = blade(Shape(), RIB, (3.8, 3.6, 3.1, 2.8, 2.8, 2.4, 1.6, 0.4), (7.5, 6.6, 5, 4.4, 4.4, 3.4, 2.2, 0.5), PALE, GOLD)
    for y, r in ((14, 55.4), (34, 54.1), (52, 54.9)):
        s.box((0, y, r + 0.2), (3.9, 1.3, 5.6), GOLD)
    return Shape().add(s, yaw=a)


def hall_bay():
    """One of ten equal parts of the hall's wall, with a tall window. Its left edge carries the rib and the pilaster."""
    s = Shape()
    for a, b in ((-15, -5.4), (5.4, 15)):
        shell(s, a, b)
    ring(s, -5.4, 5.4, [(46.2, -8), (55.4, -8), (53.8, 2.1), (46.2, 2.1)], DARK, 2)
    ring(s, -5.4, 5.4, [(47.1, 2.1), (54.1, 2.1), (54.1, 3.3), (52.2, 4.6), (47.1, 4.6)], PALE, 2)
    ring(s, -5.4, 5.4, rect(WALL, 51.3, 4.6, 9), tone(STONE), 2)
    ring(s, -6.2, 6.2, rect(46.7, 53, 9, 10.2), GOLD, 2)
    head = [(a, y) for a, y in HEAD]
    for side in (-1, 1):
        run(s, [side * a for a, _ in head], lambda t: [(r, y) for r in (WALL, 51.3) for y in (np.interp(abs(t), [h[0] for h in head[::-1]], [h[1] for h in head[::-1]]), 59.8)], shade(STONE, 0.92))
        ring(s, *sorted((side * 4.7, side * 6)), rect(46.9, 52.7, 10.2, 46), PALE)
        for (a0, y0), (a1, y1) in zip(head, head[1:]):
            s.hull([at(side * (a + d), r, y + e) for a, y in ((a0, y0), (a1, y1)) for d, e in ((-0.5, -1), (0.8, 1.4)) for r in (46.9, 52.7)], PALE)
        ring(s, *sorted((side * 2.35, side * 2.6)), rect(48.5, 50.5, 10.2, 51.4), GOLD)
    ring(s, -0.18, 0.18, rect(48.3, 50.7, 10.2, 56), GOLD)
    for y in (19, 28, 37, 45.6):
        ring(s, -4.8, 4.8, rect(48.6, 50.4, y, y + 0.7), GOLD, 2)
    for z, way in ((52, 0), (47.2, 180)):  # the kingdom's star over each window, seen from both sides
        one = star(2.6, (GOLD, PALE), 8, 0.4, 0.5, flat=False)
        s.add(one, (0, 50.5, z if not way else 48.4), yaw=way)
    cornice(s, -15, 15, 4)
    s.add(blade(Shape(), [(46.9, 2.8), (46.8, 30), (46.6, 60)], (4.4, 3.6, 3.6), (2.6, 2.2, 2.6), PALE), yaw=-15)
    for y in (6, 27, 50):
        s.add(Shape().box((0, y, 46.6), (4.8, 1.2, 3.2), GOLD), yaw=-15)
    return s.add(outer_rib(-15))


def hall_window():
    s = Shape()
    return s.hull([at(side * a, r, y) for side in (-1, 1) for a, y in ((4.9, 10), (4.9, 46), *HEAD[1:]) for r in (49.2, 49.8)], 0x33587A)  # window glass, dimmer than the crystals


GATE_HALF, SPRING, PEAK = 13.2, FLOOR + 32, FLOOR + 44  # the doorway; the open door leaves take 1.1 of each side


def jamb(side):
    """The wall on one side of the great door, with a deep pier that the open door leaf folds against."""
    s = shell(Shape(), *sorted((side * 18, side * 30)))
    cornice(s, *sorted((side * 18, side * 30)), 2)

    def pier(x0, x1, z0, z1, y0, y1, color, out=0.0):
        s.hull([(side * x, y, z) for x, y, z in ((x0, y0, z0 - out), (x1, y0, z0 - out), (x0, y0, z1 + out), (x1, y0, z1 + out), (x0, y1, z0), (x1, y1, z0), (x0, y1, z1), (x1, y1, z1))], color)
    pier(GATE_HALF, 21, 44.4, 60, -8, 2.4, DARK, 0.6)
    pier(GATE_HALF, 20, 45, 58, 2.4, 9, PALE, 0.4)
    y = 9
    for tall in (6.5, 6.2, 5.9, 5.6, 5.3, 5, 4.7, 4.4):
        pier(GATE_HALF + rng.uniform(0, 0.16), 19.2, 45.4 - rng.uniform(0, 0.3), 57.2 + rng.uniform(0, 0.4), y + 0.06, y + tall - 0.06, tone(STONE, 0.07))
        y += tall
    pier(GATE_HALF + 0.3, 19, 45.7, 57, 8.8, 61, shade(STONE, 0.8))
    for h in (9, 26, 44):
        pier(GATE_HALF - 0.06, 19.6, 44.9, 58, h, h + 1.3, GOLD)
    pier(GATE_HALF - 0.4, 20.4, 44.2, 58.8, 52.6, 55, PALE)
    path = [(62, -8), (61, 6), (59.8, 24), (59.4, 42), (61.4, 57), (64.6, 69), (65, 79), (62.4, 90)]
    s.add(blade(Shape(), path, (3.6, 3.4, 3, 2.7, 2.6, 2.2, 1.5, 0.4), (6.4, 5.8, 4.4, 4, 4, 3.2, 2.2, 0.5), PALE, GOLD, side * 16.6))
    for y, r in ((14, 60.5), (32, 59.7), (50, 60.4)):
        s.box((side * 16.6, y, r), (3.8, 1.3, 5.6), GOLD)
    if side < 0:  # the bay on the other side brings this joint's rib with it
        s.add(outer_rib(-30))
        s.add(blade(Shape(), [(46.9, 2.8), (46.8, 30), (46.6, 60)], (4.4, 3.6, 3.6), (2.6, 2.2, 2.6), PALE), yaw=-30)
    return s


def arch_line(t, half=GATE_HALF):
    """An ogee from the pier (t = 0) to the point of the arch (t = 1)."""
    return half * (1 - t) ** 0.62 * (1 - 0.16 * math.sin(math.pi * t)), SPRING + (PEAK - SPRING) * (0.62 * math.sin(t * math.pi / 2) + 0.38 * t ** 3)


def lintel():
    """The arch over the door and the swept gable above it."""
    s, n = Shape(), 7
    gable = [(20.6, 61.6), (15, 63.6), (9.6, 67.6), (5.4, 74), (2.4, 82), (0, 94)]
    for side in (-1, 1):
        for k in range(n):
            (x0, y0), (x1, y1) = arch_line(k / n), arch_line((k + 1) / n)
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0, 61.4), (x1, 61.4)) for z in (46, 56.6)], tone(STONE, 0.05))
            d = np.array((y1 - y0, x0 - x1)) / math.hypot(y1 - y0, x0 - x1) * 2.4
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1)) for e in (-0.07, 1) for x, y in ((x + d[0] * e, y + d[1] * e),) for z in (45, 58.8)], GOLD if k % 2 else PALE)
        for k, ((x0, y0), (x1, y1)) in enumerate(zip(gable, gable[1:])):
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (0, y0), (0, y1)) for z in (47.4, 56.2)], tone(INDIGO if k % 2 else VIOLET, 0.04))
            s.hull([(side * x, y + e, z) for x, y in ((x0, y0), (x1, y1)) for e in (-0.4, 2.2) for z in (52, 58)], PALE if k < 3 else GOLD)
        s.box((side * 10.3, 60.9, 51.8), (20.6, 1.5, 12.6), GOLD)
    return s


def veil():
    """The barrier of light that closes the hall, drawn up into its arch."""
    s = Shape()
    for k in range(-5, 6):
        x = k * 2.1
        top = max(arch_line(t)[1] for t in np.linspace(0, 1, 60) if arch_line(t)[0] >= abs(x) - 0.01) - 0.4
        low = FLOOR + 33 + (1.4 if k % 2 else 0)
        if top > low + 1:
            s.hull([(x + a, y, 51 + c) for a, y, c in ((-0.5, top, 0), (0.5, top, 0), (0, top, 0.4), (0, top, -0.4), (0, low, 0))] + [(x + a, low + 2, 51) for a in (-0.6, 0.6)], LIGHT)
    return s


def door_leaf():
    """One leaf, folded back against its pier: x = 0 is its hinge side at the wall, it runs along Z, both faces are finished."""
    s, wide, high = Shape(), 11.6, 31.4
    s.box((0, high / 2 + 0.2, 0), (0.6, high - 0.4, wide - 0.4), INDIGO)
    for z in (-1, 1):
        s.box((0, high / 2 + 0.2, z * (wide / 2 - 0.5)), (0.9, high, 1), GOLD)
    for y in (0.8, 10.6, 21, high - 0.4):
        s.box((0, y, 0), (0.96, 1.2, wide - 0.1), GOLD if y in (0.8, high - 0.4) else PALE)
    for y in (5.7, 26.2):
        s.box((0, y, 0), (0.8, 5.6, wide - 4.4), VIOLET)
    disc = Shape().cylinder((0, 0, -0.44), 3.9, 0.88, PALE, 14, pitch=90)
    disc.add(star(3.7, (GOLD, shade(GOLD, 0.82)), 8, 0.42, 0.14, flat=False), (0, 0, 0.42)).add(star(3.7, (GOLD, shade(GOLD, 0.82)), 8, 0.42, 0.14, flat=False), (0, 0, -0.42), yaw=180)
    return s.add(disc, (0, 15.8, 0), yaw=90)


def porch():
    """The threshold and the two broad steps before it."""
    s = Shape()
    for k, (x, z, top, c) in enumerate(((30.4, 70.4, 1.8, tone(PALE, 0.02)), (28, 68, FLOOR - 0.1, STONE))):
        s.hull([(side * a, y, b) for side in (-1, 1) for a, b in ((x, 44 + 6 * k), (x, z - 5), (x - 5, z)) for y in (-7 + k, top)], c)
        s.hull([(side * (a + e), y, b + e) for side in (-1, 1) for a, b in ((x, 52), (x, z - 5), (x - 5, z)) for e, y in ((0, top - 0.7), (0.3, top - 0.55), (0.3, top - 0.25), (0, top - 0.1))], GOLD)
    for k in range(6):  # slabs from the steps to the door
        for side in (-1, 1):
            z = 47.6 + k * 3.35
            s.box((side * (12.4 if z > 59 else 6.3), FLOOR - 0.12, z + 1.6), (24.4 if z > 59 else 12.2, 0.24, 3.15), tone(PALE if (k + (side > 0)) % 2 else STONE, 0.05))
    return s


def hall_floor():
    """Rings of dark and pale stone round the compass. It lies under the crystal: whoever stands there stands before Fate."""
    s = lathe(Shape(), (0, 0, 0), [(47.4, -2), (47.4, FLOOR - 0.2)], DEEP, 36)
    s.hull([at(k * 15, 12, y) for k in range(24) for y in (FLOOR - 0.3, FLOOR)], NIGHT)
    s.add(star(11.6, (GOLD, shade(GOLD, 0.8)), 8, 0.4, 0.1), (0, FLOOR, 0)).add(star(7.4, (PALE, STONE), 8, 0.42, 0.22, 22.5), (0, FLOOR, 0))
    for n, (a, b, count) in enumerate(((12.9, 20.5, 24), (21.1, 29.4, 24), (30, 38.4, 36), (38.8, 47.2, 36))):
        ring(s, 0, 360, rect(a - 0.5 if n else 12, a, FLOOR - 0.3, FLOOR + 0.03), GOLD, 36)
        for k in range(count):
            t = [360 * (k + e) / count for e in (0.015, 0.985)]
            s.hull([at(q, r, y) for q in t for r in (a + 0.1, b - 0.1) for y in (FLOOR - 0.35, FLOOR)], tone((DEEP, PALE)[(k + n) % 2] if n < 3 else (STONE, shade(VIOLET, 0.9))[k % 2], 0.04))
    return s


def carpet():
    """From the door to the compass. The throne's own steps carry it on."""
    s, y = Shape(), FLOOR + 0.05
    for x, wide, c, h in ((0, 9, INDIGO, 0.2), (-5, 1, GOLD, 0.24), (5, 1, GOLD, 0.24), (-6, 1, VIOLET, 0.2), (6, 1, VIOLET, 0.2)):
        s.box((x, y + h / 2, 29), (wide, h, 32), c)
    for k in range(4):
        s.add(star(2.6, (GOLD, PALE), 4, 0.3, 0.1), (0, y + 0.18, 17 + k * 8))
    return s


# ---------------------------------------------------------------- pillars, gallery and its stairs
def pillar():
    """Broken at a man's height and a half again, and held together by the light between. +Z points at the wall, y = 0 is the floor."""
    s = Shape()

    def color(i, k):
        return PALE if k % 2 else shade(PALE, 0.9)
    lathe(s, (0, 0, 0), [(3.2, -0.3), (3.2, 1.1), (2.7, 1.8), (2.7, 2.6), (2.1, 3.6), (1.95, 12), (2.6, 13.2), (2.6, 14), (1, 15.4)], lambda i, k: (DARK, GOLD, INDIGO, GOLD, color(i, k), PALE, GOLD, INDIGO)[i], 12)
    lathe(s, (0, 0, 0), [(0.8, 22.2), (2.4, 23.6), (2.4, 24.4), (1.95, 25.4), (1.9, 45), (2.6, 47.4), (3.5, 49), (3.5, 50.2), (2.2, 51)], lambda i, k: (INDIGO, GOLD, PALE, color(i, k), PALE, INDIGO, GOLD, PALE)[i], 12)
    for a in range(45, 360, 90):
        s.add(blade(Shape(), [(1.9, 13.6), (2.8, 15), (2.7, 16.8), (1.9, 18.2)], (0.9, 0.8, 0.6, 0.2), (1, 0.8, 0.5, 0.2), GOLD), yaw=a)
        s.add(blade(Shape(), [(1.9, 24), (2.8, 22.6), (2.7, 20.8), (1.9, 19.4)], (0.9, 0.8, 0.6, 0.2), (1, 0.8, 0.5, 0.2), GOLD), yaw=a)
    for y in (31, 39):
        lathe(s, (0, y, 0), [(1.8, -0.5), (2.25, -0.3), (2.25, 0.3), (1.8, 0.5)], GOLD, 12)
    f = PILLARS
    inward = [(34 - f, 49.4), (33 - f, 60), (29.6 - f, 69.4), (23 - f, 76.4), (13.8 - f, 80)]
    blade(s, inward, (3, 2.8, 2.6, 2.2, 1.8), (3.4, 3, 2.8, 2.4, 2), PALE)
    blade(s, [(r + 0.9, y - 1.6) for r, y in inward[1:]], (0.9, 0.9, 0.9, 0.8), (1.4, 1.4, 1.2, 1), GOLD)
    return blade(s, [(34.6 - f, 49.4), (37 - f, 55), (41 - f, 58.4), (47 - f, 59.6)], (2.8, 2.6, 2.4, 2.4), (2.8, 2.4, 2.2, 2), PALE)


def gallery():
    """A twelfth of the ring round the upper wall."""
    s, y = Shape(), UPPER
    ring(s, -15, 15, [(38.4, y - 2.8), (47.4, y - 2.8), (47.4, y - 0.3), (37, y - 0.3), (37, y - 1.6)], tone(STONE, 0.03), 4)
    for k in range(6):
        ring(s, -15 + k * 5 + 0.08, -10 + k * 5 - 0.08, rect(37, 47.3, y - 0.4, y), tone(PALE if k % 2 else shade(VIOLET, 1.2), 0.04))
    ring(s, -15, 15, rect(36.4, 37.1, y - 1.5, y + 0.4), GOLD, 4)
    for k in range(8):
        a = -15 + (k + 0.5) * 30 / 8
        s.hull([at(a + d, r, y + h) for d, r, h in ((-0.7, 36.5, 0.4), (0.7, 36.5, 0.4), (-0.7, 37.1, 0.4), (0.7, 37.1, 0.4), (-1.3, 36.6, 1.9), (1.3, 36.6, 1.9), (-1.3, 37, 1.9), (1.3, 37, 1.9), (-0.7, 36.5, 3.4), (0.7, 36.5, 3.4), (-0.7, 37.1, 3.4), (0.7, 37.1, 3.4))], PALE if k % 2 else INDIGO)
    ring(s, -15, 15, rect(36.2, 37.3, y + 3.4, y + 4.2), PALE, 4)
    for a in (-7.5, 7.5):  # brackets that seem to pull it out of the wall
        s.add(blade(Shape(), [(46.6, y - 14), (45.4, y - 8), (42, y - 4.4), (38.6, y - 2.6)], (1.6, 1.8, 1.8, 1.4), (1.4, 2.4, 2.4, 1), PALE, GOLD), yaw=a)
    return s


def climb(side):
    """A third of a gallery stair: it turns round the hall as it rises, and is hung from the wall."""
    s, rise = Shape(), 28 / 3
    for k in range(CLIMB):
        a, b, top = side * k * CLIMB_TURN / CLIMB, side * (k + 1) * CLIMB_TURN / CLIMB, rise * (k + 1) / CLIMB
        ring(s, a, b, rect(37.1, 46.3, top - 2.4, top - 0.35), tone(STONE, 0.03))
        ring(s, a - side * 0.12, b, rect(37.1, 46.4, top - 0.35, top), tone(PALE, 0.03))
        if k % 2 == 0:
            m = (a + b) / 2
            s.hull([at(m + d, r, h) for d in (-0.6, 0.6) for r in (36.4, 37) for h in (top - 1, top + 3.4)], INDIGO)
    steps = [side * t for t in np.linspace(0, CLIMB_TURN, 5)]

    def level(t):
        return rise * abs(t) / CLIMB_TURN
    run(s, steps, lambda t: rect(36.2, 37.15, level(t) - 1.7, level(t) + 1.5), GOLD)
    run(s, steps, lambda t: rect(36.1, 37.3, level(t) + 4, level(t) + 4.8), PALE)
    run(s, steps, lambda t: [(38, level(t) - 2.4), (46.2, level(t) - 2.4), (46.2, level(t) - 4.6), (43, level(t) - 3.6)], shade(STONE, 0.8))
    return s


def hall_light():
    """Lines of light in the hall: under the gallery's rim, on its stairs, in the floor."""
    s = Shape()
    ring(s, 105.5, 254.5, rect(37.6, 38.2, UPPER - 3, UPPER - 2.5), LIGHT, 20)
    for side in (-1, 1):
        a = [side * (CLIMB_FROM + t) for t in np.linspace(0.5, 71.5, 13)]
        run(s, a, lambda t: rect(36, 36.3, FLOOR + 28 * (abs(t) - CLIMB_FROM) / 72 - 0.4 + 0.8, FLOOR + 28 * (abs(t) - CLIMB_FROM) / 72 + 0.9), LIGHT)
    return ring(s, 0, 360, rect(12.15, 12.5, FLOOR - 0.2, FLOOR + 0.14), LIGHT, 36)


# ---------------------------------------------------------------- the throne
SEAT_Z, DAIS_STEPS = -26.6, 5


def dais():
    s = Shape()
    for k in range(DAIS_STEPS):
        w, front, top = 13.5 - k, -12.4 - 2.2 * k, FLOOR + 1.1 * (k + 1)

        def slab(low, high, grow, color):
            s.hull([(side * (a + grow), y, b + grow) for side in (-1, 1) for a, b in ((w, -46 + 0.14 * k - grow), (w, front - 4), (w - 4, front)) for y in (low, high)], color)
        slab(FLOOR - 0.4 + 0.02 * k, top - 0.3, 0, (DEEP, INDIGO)[k % 2])
        slab(top - 0.3, top, 0.14, PALE if k < DAIS_STEPS - 1 else STONE)
        s.box((0, top - 0.42, front - 0.95), (8, 1.1, 2.7), INDIGO)
        for x in (-4.3, 4.3):
            s.box((x, top - 0.4, front - 0.95), (0.7, 1.1, 2.76), GOLD)
    top = FLOOR + 1.1 * DAIS_STEPS
    s.add(star(5.4, (GOLD, shade(GOLD, 0.8)), 8, 0.4, 0.12), (0, top, SEAT_Z))
    return s


def throne():
    """A seat that is not held up by anything but the crystal below it. +Z is its front, y = 0 the top of the dais."""
    s = Shape()
    s.hull([(x * a, y, z) for x in (-1, 1) for a, y, z in ((3.9, 3.4, -3), (3.9, 3.4, 3.4), (1.3, 2.2, -1.2), (1.3, 2.2, 1.6))], INDIGO)  # keel
    s.box((0, 3.75, 0.2), (8.4, 0.7, 7), GOLD)
    s.box((0, 4.4, 0.2), (7.4, 0.8, 6.2), PALE).box((0, 4.95, 0.5), (5.8, 0.5, 5.2), VIOLET, top=0.92)
    for k in range(4):  # steps that hang in front of it: the seat is as high as a head
        y, z = 0.75 + 0.8 * k, 5.6 - 0.62 * k
        s.box((0, y - 0.14, z), (5.6 - 0.24 * k, 0.28, 0.98), PALE).box((0, y - 0.36, z), (4.9 - 0.24 * k, 0.2, 0.7), INDIGO).box((0, y - 0.13, z + 0.47), (5.7 - 0.24 * k, 0.16, 0.12), GOLD)
    for x in (-1, 1):  # arms: horns that sweep forward out of the back
        blade(s, [(-3.4, 10), (-1.6, 8.4), (1.2, 7.6), (3.8, 7.5), (5.2, 9), (5, 11)], (1.8, 1.9, 1.7, 1.5, 1.1, 0.3), (2.2, 1.8, 1.5, 1.5, 1.2, 0.3), PALE, GOLD, x * 3.9)
        s.hull([(x * a, y, z) for a, y, z in ((3.2, 4.4, -2.8), (4.4, 4.4, -2.8), (3.2, 4.4, 3), (4.4, 4.4, 3), (3.4, 7.6, -2), (4.4, 7.6, -2), (3.4, 7.2, 1.8), (4.4, 7.2, 1.8))], INDIGO)
    # The back: a tall blade of night between two of gold.
    s.hull([(x, y, z) for x, y in ((-2.7, 4.6), (2.7, 4.6), (-3.3, 11), (3.3, 11), (0, 21)) for z in (-3.6, -2.4)], DEEP)
    s.hull([(x, y, -2.2 + d) for x, y in ((-1.9, 5.4), (1.9, 5.4), (-2.3, 10.6), (2.3, 10.6), (0, 14.6)) for d in (-0.4, 0.25)], VIOLET)
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, y in ((2.8, 4.4), (3.8, 4.4), (3.5, 11), (4.9, 12), (0.2, 21), (0.2, 23.4)) for z in (-3.9, -2.1)], GOLD)
    return s


def throne_blades():
    """Nine shards stand round the back like the points of a compass, touching nothing."""
    s = Shape()
    for k in range(-4, 5):
        a, long = math.radians(k * 24), (19, 11.5, 13, 8, 7)[abs(k)]
        u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        big = k % 2 == 0
        w = 1.9 if big else 1.2
        for side in (-1, 1):
            pts = [u * 6.2, u * (6.2 + long * 0.34) + v * side * w, u * (6.2 + long)]
            s.hull([(p[0], 12 + p[1], z) for p in (pts[0], pts[2]) for z in (-4.9, -4.1)] + [(pts[1][0], 12 + pts[1][1], -4.6)] + [(p[0], 12 + p[1], -3.9) for p in (u * (6.2 + long * 0.34),)],
                   (INDIGO if side > 0 else VIOLET) if big else (GOLD if side > 0 else shade(GOLD, 0.82)))
    return s


def throne_light():
    """The crystal that carries the seat, the one over its head, and the two on its arms."""
    s = crystal(1.7, 3.4)
    out = Shape().add(s, (0, 1.4, 0.2))
    out.add(crystal(1.7, 6.4), (0, 24.6, -3))
    for x in (-1, 1):
        out.add(crystal(0.55, 1.9), (x * 3.9, 9.4, 3.6))
    return out


def canopy():
    """A piece of night standing behind the throne, so that it is seen against darkness and with light round its edge."""
    s, low = Shape(), FLOOR + 1.1 * DAIS_STEPS - 0.3
    line = [(-15.4, 40), (-13, 45.6), (-8, 50.4), (-3.4, 55.6), (0, 63), (3.4, 55.6), (8, 50.4), (13, 45.6), (15.4, 40)]
    for k, ((a, y0), (b, y1)) in enumerate(zip(line, line[1:])):
        s.hull([at(180 + t, r, y) for t, top in ((a, y0), (b, y1)) for r in (35.7, 36.3) for y in (low, top)], NIGHT if k % 2 else shade(NIGHT, 1.18))
        s.hull([at(180 + t, r, y) for t, top in ((a, y0), (b, y1)) for r in (35.3, 36.7) for y in (top - 0.5, top + 1.1)], GOLD)
    for a in (-15.4, 15.4):
        s.hull([at(180 + a + d, r, y) for d in (-0.8, 0.8) for r in (35.3, 36.7) for y in (low, 41)], GOLD)
    s.add(star(3.6, (GOLD, PALE), 8, 0.36, 0.5, flat=False), (0, 53.4, -35.7))
    for a, y, r in ((-11, 41, 1), (-6.6, 45.6, 0.7), (7, 44.6, 1), (11.4, 39.6, 0.7), (-12.4, 30, 0.7), (12.6, 25, 1), (-12, 18, 1), (12.2, 14, 0.7)):
        s.add(star(r, (PALE, STONE), 4, 0.3, 0.25, flat=False), at(180 + a, 35.7, y), yaw=a)
    return s


def compass_ring(r, thick, long, short):
    """An upright ring with the eight points of the compass on it."""
    s = hoop(r, thick, 0, flat=False, sides=40)
    for k in range(8):
        a, reach, w = k * math.pi / 4, long if k % 2 == 0 else short, (long if k % 2 == 0 else short) * 0.2
        u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        for side in (-1, 1):
            pts = [(*(u * (r - reach * 0.3)), 0), (*(u * (r + reach)), 0)] + [(*(u * r), z) for z in (-thick, thick)] + [(*(u * r + v * side * w), 0)]
            s.hull(pts, (GOLD, PALE)[side > 0])
    return s


# ---------------------------------------------------------------- smaller things in the hall
def brazier():
    s = lathe(Shape(), (0, 0, 0), [(1.7, -0.1), (1.7, 0.6), (0.8, 1.3), (0.5, 3.6), (0.9, 4.2), (1.9, 5.2), (2, 5.7), (1.4, 5.7)], lambda i, k: (DARK, GOLD, INDIGO, GOLD, INDIGO, GOLD, GOLD)[i], 10)
    for a in range(0, 360, 72):
        s.add(blade(Shape(), [(1.5, 4.6), (2.5, 5.8), (2.4, 7.6), (1.7, 9)], (0.7, 0.7, 0.5, 0.15), (0.7, 0.6, 0.4, 0.15), PALE, GOLD), yaw=a)
    return s


def flame():
    """A cold flame: a tuft of shards."""
    s = Shape().add(crystal(0.95, 5.2), (0, 2, 0))
    for k in range(5):
        a = 2 * math.pi * k / 5
        s.hull([(math.sin(a + d) * r, y, math.cos(a + d) * r) for d, r, y in ((-0.45, 1, 0.2), (0.45, 1, 0.2), (0, 0.2, 0), (0, 1.5, 1.2), (0, 1.1, 3 + 0.5 * (k % 2)))], shade(LIGHT, 0.85))
    return s


def bench():
    """A curved seat for the court."""
    s = Shape()
    ring(s, -13, 13, rect(23, 25.4, 1.3, 1.9), PALE, 4)
    ring(s, -12.7, 12.7, rect(23.1, 25.1, 1.9, 2.3), VIOLET, 4)
    ring(s, -13, 13, [(25.3, 1.2), (25.9, 1.2), (26.5, 4.6), (26.1, 4.6)], INDIGO, 4)
    ring(s, -13, 13, rect(26, 26.7, 4.6, 5), GOLD, 4)
    for a in (-12, -4, 4, 12):
        s.add(blade(Shape(), [(24.6, -0.1), (25.6, 1.4), (26.5, 4.4), (27, 6.4)], (0.9, 0.9, 0.8, 0.2), (2, 1.4, 0.8, 0.2), GOLD), yaw=a)
    return s


# ---------------------------------------------------------------- the ceiling
DOME = [(48.4, 62.2), (44.4, 69.6), (37.4, 76.4), (27.8, 81.4), (13.4, 85.2)]  # inside of the vault


def vault():
    """A twelfth of the ceiling, and the great petal that stands on it outside."""
    s = Shape()
    for k, ((r0, y0), (r1, y1)) in enumerate(zip(DOME, DOME[1:])):
        ring(s, -15, 15, [(r0, y0), (r1, y1), (r1 + 0.9, y1 + 1.7), (r0 + 1.6, y0 + 1.2)], NIGHT if k % 2 else shade(NIGHT, 1.12), 3)
        for a in (-15, 15):  # half of the gold line between two parts
            b = a - math.copysign(0.9 + k * 0.25, a)
            ring(s, *sorted((a, b)), [(r0 - 0.35, y0 - 0.3), (r1 - 0.35, y1 - 0.4), (r1 + 0.4, y1 + 0.4), (r0 + 0.4, y0 + 0.3)], GOLD)
    path = [(54.4, EAVES - 0.2, 14.7), (54.2, 70.5, 14.5), (50.8, 78.5, 13), (45.4, 86.4, 10.4), (41, 94.6, 7.4), (39.6, 102.6, 4.2), (42.4, 111, 0.3)]
    for k, ((r0, y0, w0), (r1, y1, w1)) in enumerate(zip(path, path[1:])):
        d = 1.9 - 0.25 * k
        for side in (-1, 1):
            s.hull([at(side * w * e, r + o, y) for r, y, w in ((r0, y0, w0), (r1, y1, w1)) for e, o in ((0, 1.3), (0, 1.3 - d), (1, 0), (1, -d))], shade((INDIGO, VIOLET)[(k + (side > 0)) % 2], 1.06 - 0.02 * k))
            s.hull([at(side * w * e, r + o, y) for r, y, w in ((r0, y0, w0), (r1, y1, w1)) for e, o in ((0.93, 0.6), (0.93, -d - 0.3), (1.01, 0.5), (1.01, -d - 0.3))], PALE)
    return blade(s, [(r + 1.5, y) for r, y, _ in path], (2, 1.8, 1.7, 1.5, 1.3, 1, 0.3), (1.6, 1.6, 1.5, 1.4, 1.2, 1, 0.3), GOLD)


def on_dome(r):
    return float(np.interp(r, [p[0] for p in DOME[::-1]], [p[1] for p in DOME[::-1]]))


def night_sky():
    """Stars over the whole ceiling, and the gold lines that make pictures of some of them."""
    stars, lines, spots = Shape(), Shape(), []
    while len(spots) < 150:
        r, a = 15.5 + 31 * rng.uniform() ** 0.7, rng.uniform(0, 360)
        if all(math.hypot(*np.subtract(at(a, r, 0), at(b, q, 0))) > 3.1 for b, q in spots) and abs((a + 15) % 30 - 15) * r > 100:
            spots.append((a, r))
    for k, (a, r) in enumerate(spots):
        x, y, z = at(a, r, on_dome(r) - 0.7)
        w = 0.95 if k % 9 == 0 else rng.uniform(0.3, 0.6)
        one = Shape()
        for turned in (0, 45) if k % 9 == 0 else (0,):
            g = w if not turned else w * 0.6
            one.hull([(math.sin(t) * g * q, h, math.cos(t) * g * q) for t0 in range(4) for t, q in ((math.pi / 2 * t0 + math.radians(turned), 1.6),) for h in (0,)] + [(0, 0.3, 0), (0, -0.4, 0)], LIGHT)
        stars.add(one, (x, y, z), yaw=float(rng.uniform(0, 90)))
    left = set(range(len(spots)))
    for _ in range(17):  # each picture walks from star to star, never far
        k = min(left)
        for _ in range(int(rng.integers(3, 6))):
            left.discard(k)
            p = np.array(at(spots[k][0], spots[k][1], on_dome(spots[k][1]) - 0.55))
            near = sorted(left, key=lambda j: math.hypot(*np.subtract(at(*spots[j], 0), (p[0], 0, p[2]))[[0, 2]]))[:1]
            if not near:
                break
            j = near[0]
            q = np.array(at(spots[j][0], spots[j][1], on_dome(spots[j][1]) - 0.55))
            if np.linalg.norm(q - p) > 9:
                break
            lines.beam(p, q, 0.2, GOLD, 3)
            k = j
    return stars, lines


# ---------------------------------------------------------------- the spire
BROAD = 1.24  # the spire is seen from thousands of studs away, so it is drawn broader than looks right close by


def tier(profile, colors, sides=24, flute=0.93):
    return lathe(Shape(), (0, 0, 0), [(r * BROAD, y) for r, y in profile], colors, sides, step=flute)


def fins(s, angles, path, wide, deep, color, tip=None):
    return around(s, blade(Shape(), [(r * BROAD, y) for r, y in path], wide, deep, color, tip), angles)


def tier_low():
    """The great bell of the spire. Its hollow foot takes the top of the crystal that hangs into the hall."""
    p = [(3, 143), (13, 139), (28, 130.5), (38, 124.4), (40.5, 123.4), (41.2, 125.4), (37.5, 128.4), (30, 134.4), (23, 143), (17.6, 155), (14, 169), (12, 183), (11.4, 194), (15, 199), (15.4, 201), (8, 203)]
    s = tier(p, lambda i, k: (NIGHT, NIGHT, DEEP, GOLD, GOLD, PALE, INDIGO, VIOLET, INDIGO, INDIGO, VIOLET, INDIGO, PALE, GOLD, INDIGO)[i] if k % 2 else (DEEP, DEEP, INDIGO, GOLD, GOLD, PALE, VIOLET, INDIGO, VIOLET, VIOLET, INDIGO, VIOLET, PALE, GOLD, INDIGO)[i])
    fins(s, range(0, 360, 45), [(12.4, 197), (12.6, 183), (15, 167), (19.6, 152.6), (27, 140.4), (37, 131.4), (47, 128), (54.6, 132), (57.4, 141), (55.4, 151)],
                (1.6, 1.8, 2.2, 2.6, 3, 3.2, 3, 2.4, 1.5, 0.3), (2, 2.4, 2.8, 3.2, 3.6, 3.8, 3.6, 3, 2, 0.4), PALE, GOLD)
    fins(s, [k * 45 + 22.5 for k in range(8)], [(38.4, 124.6), (33, 117), (24, 113), (17.4, 116)], (2, 2, 1.5, 0.3), (2.4, 2.2, 1.5, 0.3), GOLD)
    for y, r in ((148, 20.6 * BROAD), (176, 13 * BROAD)):
        lathe(s, (0, y, 0), [(r - 1.4, -1.2), (r + 0.5, -0.7), (r + 0.5, 0.7), (r - 1.6, 1.2)], GOLD, 24)
    return fins(s, [k * 45 + 22.5 for k in range(8)], [(13, 198), (18, 203), (20.6, 211), (19.6, 219), (16.4, 226)], (2.6, 2.6, 2.2, 1.5, 0.3), (2.6, 2.6, 2, 1.3, 0.3), PALE, GOLD)


def tier_mid():
    p = [(2, 267), (8, 264), (17, 256.4), (23, 252), (25, 251.2), (25.4, 252.8), (22.4, 255.2), (16.6, 260.6), (12, 269), (8.8, 279), (7, 289), (6.6, 294), (9, 297.4), (9.2, 298.6), (4, 299.8)]
    s = tier(p, lambda i, k: (NIGHT, NIGHT, DEEP, GOLD, GOLD, PALE, INDIGO, VIOLET, INDIGO, VIOLET, INDIGO, PALE, GOLD, INDIGO)[i] if k % 2 else (DEEP, DEEP, INDIGO, GOLD, GOLD, PALE, VIOLET, INDIGO, VIOLET, INDIGO, VIOLET, PALE, GOLD, INDIGO)[i])
    fins(s, range(0, 360, 45), [(7.4, 293), (8.4, 281), (11.6, 270), (17, 260.6), (24, 255.4), (28.4, 256.6), (31, 262), (30, 269)], (1.1, 1.4, 1.7, 2, 2.1, 1.8, 1.1, 0.25), (1.4, 1.8, 2.2, 2.6, 2.6, 2, 1.3, 0.3), PALE, GOLD)
    fins(s, [k * 45 + 22.5 for k in range(8)], [(23, 252), (20.6, 245.6), (15.6, 241.6)], (1.7, 1.4, 0.3), (2, 1.6, 0.3), GOLD)
    lathe(s, (0, 274, 0), [(r * BROAD, y) for r, y in ((9, -0.9), (11, -0.5), (11, 0.5), (8.8, 0.9))], GOLD, 24)
    return fins(s, range(0, 360, 90), [(7.6, 297), (9.6, 301), (9, 306), (6.6, 309)], (1.4, 1.3, 0.9, 0.2), (1.4, 1.2, 0.8, 0.2), PALE, GOLD)


TIP = 340  # as the framework has it


def needle():
    p = [(0.6, 318), (4, 315.4), (8.4, 312.4), (9, 313), (6.6, 315.4), (4.2, 319.4), (2.7, 325), (1.6, 331.6), (0.02, TIP)]
    s = tier(p, lambda i, k: (DEEP, NIGHT, GOLD, PALE, INDIGO, VIOLET, INDIGO, GOLD)[i] if k % 2 else (NIGHT, DEEP, GOLD, PALE, VIOLET, INDIGO, VIOLET, GOLD)[i], 16)
    return fins(s, range(0, 360, 90), [(3, 325), (4.6, 319.6), (8.4, 315.4), (12.4, 316), (13.4, 320.4)], (0.7, 0.9, 1.1, 0.9, 0.2), (0.9, 1.2, 1.4, 1, 0.2), PALE, GOLD)


def crescents():
    """A halo that has broken in two. The halves still turn round the heart of the spire. y = 0 is its middle."""
    s, r, n = Shape(), 60, 18
    for side in (-1, 1):
        cuts = []
        for k in range(n + 1):
            t = -64 + 128 * k / n
            w = 0.3 + 5.4 * math.cos(math.radians(t * 90 / 64)) ** 0.8
            u = np.array([math.cos(math.radians(t)), math.sin(math.radians(t))])
            cuts.append([(side * u[0] * (r + e * w), u[1] * (r + e * w), f * w * 0.62) for e, f in ((-0.8, 0), (0.15, 1), (1, 0), (0.15, -1))])
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            s.hull(a + b, PALE if k % 6 == 3 else shade(GOLD, 1 if k % 2 else 0.9))
        for t, reach in ((0, 24), (-31, 13), (31, 13)):
            u, v = np.array([math.cos(math.radians(t)), math.sin(math.radians(t))]), np.array([-math.sin(math.radians(t)), math.cos(math.radians(t))])
            for way in (-1, 1):
                pts = [(*(u * (r - reach * 0.45)), 0), (*(u * (r + reach)), 0), (*(u * (r + 1) + v * way * reach * 0.24), 0), (*(u * (r + 1)), 4), (*(u * (r + 1)), -4)]
                s.hull([(side * x, y, z) for x, y, z in pts], (PALE, INDIGO)[way > 0])
    return s


def spire_light():
    """Rims, lancets and the seams of the vault: everything on the spire that shines but does not turn."""
    s = band(Shape(), 37.4 * BROAD, 123.6, 0.9, LIGHT, 36)
    band(s, 22.6 * BROAD, 250.9, 0.7, LIGHT, 28)
    for k in range(8):
        one = Shape()
        for (r0, y0), (r1, y1), w in (((24.2, 141.6), (17.2, 157.6), 1.9), ((14.6, 167.6), (12.6, 181), 1.2)):
            r0, r1 = r0 * BROAD, r1 * BROAD
            m = ((r0 + r1) / 2 - 0.6, (y0 + y1) / 2)
            one.hull([(0, y0, r0 + 0.1), (0, y1, r1 + 0.1), (-w, m[1], m[0] + 0.1), (w, m[1], m[0] + 0.1), (0, m[1], m[0] + 0.7), (0, m[1], m[0] - 2.4)], LIGHT)
        s.add(one, yaw=k * 45 + 22.5)
    for k in range(12):
        one = Shape()
        for (r0, y0), (r1, y1) in zip(DOME[1:], DOME[2:]):
            one.hull([(x, y + e, r) for x in (-0.5, 0.5) for r, y in ((r0, y0), (r1 + 1, y1)) for e in (1, 2.5)], LIGHT)
        s.add(one, yaw=k * 30)
    return s


def waist(ways):
    """The ring that hands out the spire's power, with a claw for each tower it feeds."""
    s = hoop(WAIST[0], 2, 0, sides=48)
    for a in ways:
        for turned in (-3.4, 3.4):
            s.add(blade(Shape(), [(WAIST[0] - 3.4, 0), (WAIST[0] + 1, 1.8 if turned > 0 else -1.8), (WAIST[0] + 6.4, 0)], (0.5, 1.7, 0.2), (0.5, 1.6, 0.3), PALE), yaw=a + turned)
        s.add(Shape().hull([(x, y, WAIST[0] + z) for x, y, z in ((-2.4, 0, 0), (2.4, 0, 0), (0, 2.6, 0), (0, -2.6, 0), (0, 0, -5), (0, 0, 3))], INDIGO), yaw=a)
    return s


def power(ends, towers=()):
    """A thread of light to the ring from the spire, and one from there to the crystal of every outer tower. ends are in the hall's
    own axes. Each thread hangs in a curve, so it comes in under the tower's roof, and swings aside for any of the towers (x, z) in its way."""
    s = Shape()
    for x, y, z in ends:
        far, a = math.hypot(x, z), math.atan2(x, z)
        u = np.array([math.sin(a), 0, math.cos(a)])
        s.beam(u * 17 + np.array([0, WAIST[1] + 7, 0]), u * (WAIST[0] - 3) + np.array([0, WAIST[1], 0]), 0.8, LIGHT)
        side, swing = np.array([math.cos(a), 0, -math.sin(a)]), 0
        for p in towers:
            on, off = p[0] * u[0] + p[1] * u[2], p[0] * side[0] + p[1] * side[2]
            if WAIST[0] < on < far - 20 and abs(off) < 15:
                swing = math.copysign(16 - abs(off), -off) / math.sin(math.pi * (on - WAIST[0] - 4) / (far - WAIST[0] - 4))
        drop, long = WAIST[1] - y, far - WAIST[0] - 4
        hang = max(0.16 * far, drop - 0.85 * long)  # short threads hang more, or they would come down through the roof
        n, pts = 12, []
        for k in range(n + 1):
            t = k / n
            r = (WAIST[0] + 4) + (far - WAIST[0] - 4) * t
            pts.append(u * r + np.array([0, WAIST[1] + (y - WAIST[1]) * t - hang * t * (1 - t), 0]) + side * swing * math.sin(math.pi * t))
        for p, q in zip(pts, pts[1:]):
            s.beam(p, q, 0.7, LIGHT, 3)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_wayhaven_citadel")
    crown, base, yaw = hill.CROWN, hill.CROWN_Y, face(-hill.UP)
    middle = crown + hill.UP * BACK
    right = np.array([math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))])  # a model's +X

    def world(x, z, centre=middle):
        return centre + right * x - hill.UP * z

    def put(mesh, x=0.0, z=0.0, y=0.0, turned=0.0, centre=middle, scale=1.0):
        kit.place(mesh, *world(x, z, centre), yaw + turned, y=base + y, scale=scale)

    # The crown.
    kit.mesh("WK_CROWN_WALL", crown_wall())
    kit.mesh("WK_CROWN_GLOW", crown_glow(), solid=False)
    kit.mesh("WK_TERRACE", terrace())
    kit.mesh("WK_GREAT_STAIR", great_stair())
    kit.mesh("WK_STAIR_SIDE", stair_side())
    kit.mesh("WK_STAIR_LAMPS_GLOW", stair_lamps(), solid=False)
    kit.fit("WK_STAIR_SIDE", "WK_STAIR_LAMPS_GLOW")
    for k in range(EDGE_PARTS):
        put("WK_CROWN_WALL", turned=EDGE + (k + 0.5) * EDGE_TURN, centre=crown)
    for mesh in ("WK_CROWN_GLOW", "WK_TERRACE", "WK_GREAT_STAIR"):
        put(mesh, centre=crown)
    for side in (-1, 1):
        put("WK_STAIR_SIDE", side * (STAIR_HALF + 1.4), centre=crown)

    # Towers: one kind, the pair in front of the hall lower, the pair at the foot of the stair small.
    tower_kit(kit, "WK_TOWER", 9, 70, 9)
    for x, z, scale in ((66, -22, 1), (56, 48, 0.86)):
        for side in (-1, 1):
            put("WK_TOWER", side * x, z, PAVE, 45 + side * 15, crown, scale)
    for side in (-1, 1):
        put("WK_TOWER", side * 31, 98, LOW, 45, crown, 0.62)

    # The hall's shell.
    kit.mesh("WK_HALL_BAY", hall_bay())
    kit.mesh("WK_HALL_WINDOW_GLOW", hall_window(), solid=False)
    kit.fit("WK_HALL_BAY", "WK_HALL_WINDOW_GLOW")
    kit.mesh("WK_HALL_VAULT", vault())
    for k in range(10):
        put("WK_HALL_BAY", turned=45 + 30 * k)
    for k in range(12):
        put("WK_HALL_VAULT", turned=15 + 30 * k)
    stars, lines = night_sky()
    ways = [hill.spot(hill.HILL, 215, 45 * k) - middle for k in range(8)]
    ends = [(float(w @ right), hill.OUTER_Y + 66 - base, float(-w @ hill.UP)) for w in ways]
    plan = json.loads((pathlib.Path(hill.__file__).parent / "wayhaven.json").read_text(encoding="utf-8"))
    inner = [np.array(t["at"]) - middle for t in plan["towers"] if t["wall"] == "inner"]
    threads = power(ends, [(float(w @ right), float(-w @ hill.UP)) for w in inner])
    here = dict(WK_JAMB_LEFT=jamb(-1), WK_JAMB_RIGHT=jamb(1), WK_LINTEL=lintel(), WK_PORCH=porch(), WK_HALL_FLOOR=hall_floor(), WK_DAIS=dais(), WK_CANOPY=canopy())
    loose = dict(WK_VEIL_GLOW=veil(), WK_CARPET=carpet(), WK_HALL_LINES_GLOW=hall_light(), WK_STARS_GLOW=stars, WK_CONSTELLATIONS=lines, WK_POWER_GLOW=threads,
                 WK_SPIRE_LOW=tier_low(), WK_SPIRE_MIDDLE=tier_mid(), WK_SPIRE_NEEDLE=needle(), WK_SPIRE_LINES_GLOW=spire_light())
    for name, shape in {**here, **loose}.items():
        kit.mesh(name, shape, solid=name in here, effect={"WK_VEIL_GLOW": "Glow"}.get(name))
        put(name)
    kit.mesh("WK_DOOR_LEAF", door_leaf())
    for side in (-1, 1):
        put("WK_DOOR_LEAF", side * (GATE_HALF - 0.56), 51.5, FLOOR)
    kit.mesh("WK_ROSE", rose(7.5), solid=False)
    kit.mesh("WK_ROSE_RING", hoop(10.4, 1.1, 8, flat=False), solid=False, anim="Roll")
    put("WK_ROSE", 0, 57.6, 63.5)
    put("WK_ROSE_RING", 0, 59.4, 63.5)

    # Inside.
    kit.mesh("WK_PILLAR", pillar())
    kit.mesh("WK_PILLAR_GLOW", crystal(1.5, 6), solid=False, anim="Pulse")
    kit.mesh("WK_BANNER", banner(), solid=False, anim="Sway")
    kit.fit("WK_PILLAR", "WK_PILLAR_GLOW", (0, 18, 0))
    kit.fit("WK_PILLAR", "WK_BANNER", (0, 46.5, -3), 180, 0.86)
    for side in (-1, 1):
        for a in range(30, 151, 30):
            x, y, z = at(side * a, PILLARS, FLOOR)
            put("WK_PILLAR", x, z, y, side * a)
        put("WK_BANNER", *at(side * 25.4, 53.2, 0)[::2], 50, side * 25.4, scale=0.86)
    kit.mesh("WK_GALLERY", gallery())
    for a in range(120, 241, 30):
        put("WK_GALLERY", turned=a)
    for name, side in (("WK_CLIMB_RIGHT", 1), ("WK_CLIMB_LEFT", -1)):
        kit.mesh(name, climb(side))
        for k in range(3):
            put(name, y=FLOOR + 28 * k / 3, turned=side * (CLIMB_FROM + CLIMB_TURN * k))
    kit.mesh("WK_BRAZIER", brazier())
    kit.mesh("WK_BRAZIER_GLOW", flame(), solid=False, anim="Flicker", effect="Lamp")
    kit.fit("WK_BRAZIER", "WK_BRAZIER_GLOW", (0, 5.6, 0))
    kit.mesh("WK_BENCH", bench())
    for side in (-1, 1):
        for a in (45, 75, 105, 135):
            x, y, z = at(side * a, 33.2, FLOOR)
            put("WK_BRAZIER", x, z, y)
        for a in (61, 94):
            put("WK_BENCH", y=FLOOR, turned=side * a)

    # The throne.
    top = FLOOR + 1.1 * DAIS_STEPS
    kit.mesh("WK_THRONE", throne())
    kit.mesh("WK_THRONE_BLADES", throne_blades(), solid=False)
    kit.mesh("WK_THRONE_GLOW", throne_light(), solid=False, effect="Glow", emit=(0, 24.6, -3))
    kit.mesh("WK_THRONE_RING", compass_ring(10.4, 0.9, 3.4, 2.2), solid=False, anim="Roll")
    kit.fit("WK_THRONE", "WK_THRONE_BLADES")
    kit.fit("WK_THRONE", "WK_THRONE_GLOW")
    kit.fit("WK_THRONE", "WK_THRONE_RING", (0, 17, -5.8))
    put("WK_THRONE", 0, SEAT_Z, top)

    # The spire: a crystal in every gap, and gold turning round it.
    kit.mesh("WK_CORE_LOW_GLOW", gem([(0.1, 54), (4.6, 70), (8.6, 88), (10.4, 104), (7.6, 126), (0.1, 150)]), solid=False, anim="Spin", effect="Glow", emit=(0, 60, 0))
    kit.mesh("WK_CORE_HEART_GLOW", gem([(0.1, -28), (8, -15), (13.6, 0), (9.6, 14), (0.1, 29)]), solid=False, anim="Spin", effect="Glow")
    kit.mesh("WK_CORE_HIGH_GLOW", crystal(4.6, 16), solid=False, anim="Spin", effect="Glow")
    kit.mesh("WK_OCULUS", hoop(14, 2.2, 12, sides=36), solid=False)
    kit.mesh("WK_RING_LOW", hoop(26, 1.9, 12), solid=False, anim="Spin")
    kit.mesh("WK_RING_HEART", hoop(39, 2, 12, sides=48), solid=False, anim="Spin")
    kit.mesh("WK_RING_HIGH", hoop(17, 1.4, 8), solid=False, anim="Spin")
    kit.mesh("WK_CRESCENTS", crescents(), solid=False, anim="Spin")
    kit.mesh("WK_WAIST", waist([math.degrees(math.atan2(x, z)) for x, _, z in ends]), solid=False)
    for name, y in (("WK_CORE_LOW_GLOW", 0), ("WK_CORE_HEART_GLOW", 228), ("WK_CORE_HIGH_GLOW", 305), ("WK_OCULUS", 85.6), ("WK_RING_LOW", 104),
                    ("WK_RING_HEART", 228), ("WK_RING_HIGH", 305), ("WK_CRESCENTS", 228), ("WK_WAIST", WAIST[1])):
        put(name, y=y)
    kit.free(*kit.meshes)  # all of it stands at the height castle_hill.py gives

    def view(name, a, b):
        """Camera and target as x, height over CROWN_Y, z in the hall's axes."""
        (ax, az), (bx, bz) = world(a[0], a[2]), world(b[0], b[2])
        kit.view(name, (ax, base + a[1], az), (bx, base + b[1], bz))
    x, z = middle
    kit.view("plaza", (-469, 268, 846), (x, base + 120, z))
    view("ward", (26, LOW + 5, 190), (0, 40, 40))
    view("stair_head", (8, 7, 100), (0, 44, 40))
    view("door", (3, FLOOR + 6, 47), (0, 26, -30))
    view("throne", (7, FLOOR + 6, -4), (0, 21, SEAT_Z))
    view("gallery", at(135, 43, UPPER + 6), at(262, 30, 28))
    view("gallery_stair", at(24, 40, FLOOR + 6), at(95, 42, 26))
    view("ceiling", (6, FLOOR + 5, 22), (0, 80, -4))
    view("air", (190, 210, 330), (0, 120, 0))
    view("skyline", (700, 40, 1100), (0, 150, 0))
    view("behind", (-150, 60, -190), (0, 110, 0))
    view("crown", (120, 80, 150), (0, 40, 0))
    kit.finish()


if __name__ == "__main__":
    main()
