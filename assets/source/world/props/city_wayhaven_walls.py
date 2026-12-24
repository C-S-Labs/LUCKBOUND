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
from city_wayhaven import DARK, GOLD, INDIGO, LIGHT, PALE, SLAB, STONE, VIOLET, crystal, face, hoop, horn, lathe, shade, star, tone

NIGHT, DEEP, SLATE = 0x2D2947, 0x3F3963, 0x514A70  # the upper wall's stone, darkest first
LEAF, BLOOM = 0x4E7F6B, 0xB66FA8
LOW_FOOT, HIGH_FOOT = 24, 27  # how far a wall piece reaches below its own zero
RISE = 3.2  # the most one wall piece may stand above the next
LOW_LONG, HIGH_LONG = (17.1, 18.3, 19.4, 21), (12.1, 13.4, 15.7)  # wall pieces are made in these lengths
CLEAR_FRONT = 26  # nothing stands this far in front of a counter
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


# ---------------------------------------------------------------- the lower wall
LOW_HORN = [(-24, 8.8, 7), (3, 6.6, 5.6), (13, 4.4, 4.6), (23, 2.6, 3.4), (31, 2.8, 3), (37, 4.6, 2.6), (42, 7.2, 1.8), (45.5, 8.4, 0.5)]


def low_post(s, x):
    block(s, (x - 2.8, x + 2.8), (-LOW_FOOT, 2.4), (-8.6, 7.8), DARK, (1.8, -1.6))
    block(s, (x - 2.3, x + 2.3), (2.4, 12.6), (-5.6, 5.6), PALE, (1.6, -1.6))
    block(s, (x - 2.6, x + 2.6), (12.6, 13.8), (-4.8, 4.8), GOLD, (0.5, -0.5))
    rib(s, x, LOW_HORN, 3.4, PALE)
    rib(s, x, [(12, 3.6, 3), (20, 2.6, 2.6), (28, 3, 2.2), (34, 4.6, 0.5)], 2.6, PALE, back=True)


def low_wall(long, mark):
    s, h, inner = Shape(), long / 2, long / 2 - 2.2
    # The footing steps out as it goes down; on a slope several of its courses show.
    for y0, y1, q, c in ((-LOW_FOOT, -12.4, 7.6, 0.8), (-12.4, -5.6, 6.9, 0.9), (-5.6, 1.6, 6.2, 1)):
        block(s, (-h, h), (y0, y1 - 0.7), (-q, q), shade(DARK, c), (0.4, -0.4))
        block(s, (-h, h), (y1 - 0.7, y1), (-q - 0.1, q + 0.1), shade(DARK, c * 1.22), (0.5, -0.5))
    block(s, (-h, h), (1.6, 2.8), (-5.7, 5.7), PALE, (0.5, -0.5))
    block(s, (-h, h), (2.8, 10.2), (-3.9, 3.9), shade(STONE, 0.84))
    y = 2.9
    for row, tall in enumerate((2.7, 2.4, 2.1)):  # uneven stones, each standing out by its own amount
        cuts = [-inner, *(np.linspace(-inner, inner, 5)[1:-1] + (0.9 if row % 2 else -0.9) + rng.uniform(-0.5, 0.5, 3)), inner]
        for a, b in zip(cuts, cuts[1:]):
            block(s, (a + 0.12, b - 0.12), (y + 0.1, y + tall - 0.1), (3.8, 4.3 + rng.uniform(0.1, 0.8)), tone(STONE, 0.09))
        for a, b in ((cuts[0], cuts[2 - row % 2]), (cuts[2 - row % 2], cuts[-1])):
            block(s, (a + 0.12, b - 0.12), (y + 0.1, y + tall - 0.1), (-4.3 - rng.uniform(0, 0.5), -3.8), tone(STONE, 0.09))
        y += tall
    block(s, (-h, h), (10.2, 11.5), (-4.9, 4.9), PALE, (-0.7, 0.7))
    block(s, (-h, h), (11.5, 12.3), (-1.5, 1.5), GOLD, (0.4, -0.4))
    line = [(-h + long * t, 31.6 + 2.4 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 4)]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):  # a thin rail that the light hangs from
        s.beam((x0, y0, 0), (x1, y1, 0), 0.8, GOLD)
    s.hull([(x, 34 + a, z) for x, a, z in ((-1.7, 0, 0), (1.7, 0, 0), (0, 0, 0.8), (0, 0, -0.8), (0, 4.6, 0), (0, -2.6, 0))], INDIGO)
    if mark:  # Fate's star between the strands
        s.add(star(3.5, (GOLD, PALE), 8, 0.4, 0.9, flat=False), (0, 22, -0.45))
    low_post(s, -h)
    return s


def barrier(long, mark):
    """Strands of light: some rise from the stone, shorter ones hang from the rail between them. Never a closed sheet."""
    s, h = Shape(), long / 2
    n = round((long - 5) / 2.1)
    for k in range(n):
        x, t = -h + 3.4 + (long - 5.9) * k / (n - 1), k % 3
        if mark and abs(x) < 4.4:
            shard(s, x, 0, 12.4, 16.6 + abs(x) * 0.5, 0.9, LIGHT)
            continue
        shard(s, x, 0, 12.4, 27.5 + (0, 2.6, 1.2)[t], 1.05, shade(LIGHT, (1, 0.86, 0.94)[t]), 0.7 if k % 2 else -0.7)
    for k in range(n - 1):
        x = -h + 3.4 + (long - 5.9) * (k + 0.5) / (n - 1)
        top = 31.2 + 2.4 * math.sin(math.pi * (x + h) / long) - 0.2
        shard(s, x, 0, top, top - (4.6 if k % 2 else 7.4) + (1.6 if mark and abs(x) < 3 else 0), 0.8, shade(LIGHT, 0.9))
    s.add(crystal(1.0, 4.6), (-h, 36.6, 0.6))
    return s


def low_end():
    """Closes a run of the lower wall."""
    s = Shape()
    low_post(s, 0)
    return s


# ---------------------------------------------------------------- the upper wall
HIGH_HORN = [(-16, 13.4, 10), (2, 11.4, 9), (16, 9.2, 6), (29, 8.8, 5), (39, 11.4, 5.4), (48, 14.6, 4.6), (56, 16.2, 3), (63, 14.8, 0.7)]


def plate(s, x0, x1, low, high, q, out, color, side=1):
    """A slab with one sharp crease down it, like split obsidian. Its top runs up to one corner."""
    m, up = x0 + (x1 - x0) * rng.uniform(0.3, 0.7), rng.uniform(-1.6, 1.6)
    pts = [(x, y, q) for x, y in ((x0, low), (x1, low), (x0, high + up), (x1, high - up))]
    pts += [(x, y, q + out * 0.45) for x, y in ((x0, low), (x1, low), (x0, high + up - 0.8), (x1, high - up - 0.8))]
    pts += [(m, low, q + out), (m, high - 2.6, q + out * 0.85)]
    s.hull([(x * side, y, z * side) for x, y, z in pts], color)


def plates(s, half, side, out):
    cuts = [-half, *(np.linspace(-half, half, 4)[1:-1] + rng.uniform(-0.8, 0.8, 2)), half]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        plate(s, a + 0.24, b - 0.24, 4.6, 26.6 + (1.2 if k == 1 else 0), 4.9, out * rng.uniform(0.85, 1.15), tone((SLATE, DEEP, SLATE)[k], 0.08), side)
    return cuts


EYE_Y, EYE_Q = 16.5, 7.0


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
    s, h, half = Shape(), long / 2, long / 2 - 2
    block(s, (-h, h), (-HIGH_FOOT, 3.2), (-10.4, 10.4), NIGHT, (2.6, -2.6))
    block(s, (-h, h), (3.2, 4.6), (-7.4, 7.4), DARK, (0.6, -0.6))
    block(s, (-h, h), (4.6, 37), (-5, 5), NIGHT)  # nothing gets through this
    if watching:
        for side in (-1, 1):
            plate(s, side * half if side < 0 else half - 1.9, side * half + 1.9 if side < 0 else half, 4.6, 27, 4.9, 2.4, tone(DEEP))
        block(s, (-half + 1.6, half - 1.6), (4.6, 28), (4.8, 6.5), SLATE, (0, -0.5))
        for y in (7.4, 25.2):
            block(s, (-half + 2.4, half - 2.4), (y - 0.5, y + 0.5), (6, 7.1 if y < 20 else 6.7), GOLD)
        eye(s, 9.4, 7.4, EYE_Y, EYE_Q)
    else:
        plates(s, half, 1, 3.2)
    plates(s, half, -1, 1.9)
    # The crown: a second wall that hovers over a line of light, with teeth of stone hanging before it.
    block(s, (-h, h), (31.6, 41), (-6.6, 6.8), DEEP, (-0.6, 2))
    block(s, (-h, h), (32.2, 33.1), (6.7, 7.6), GOLD, (0.2, 0.2))
    n = max(3, round((long - 4) / 3.2))
    for k in range(n):
        x = -half + (k + 0.5) * 2 * half / n
        s.hull([(x + a, y, z) for a, y, z in ((-1.35, 34.8, 7), (1.35, 34.8, 7), (-1.35, 34.8, 8.5), (1.35, 34.8, 8.5), (-1.2, 32.4, 7.6), (1.2, 32.4, 7.6), (0, 27.6 - k % 2 * 1.4, 7.9))], tone(SLATE, 0.07))
    block(s, (-h, h), (41, 41.9), (-7.6, 9.4), DARK)
    block(s, (-h, h), (41.9, 44.6), (7, 9.2), DEEP, (0.3, 0.5))
    block(s, (-h, h), (41.9, 43.4), (-7.4, -6.6), DEEP)
    for k, (x, tall, lean) in enumerate(((-half * 0.42, 8.6, 1.5), (half * 0.5, 6.4, -1.2))):  # broken blades, no two alike
        w = half * 0.42
        s.hull([(x + a, y, z) for a, y, z in ((-w, 44.7, 7.4), (w, 44.7, 7.4), (-w, 44.7, 9.6), (w, 44.7, 9.6), (-w * 0.8, 47, 10.4), (w * 0.8, 47, 10.4), (lean, 44.7 + tall, 11.4))], tone(INDIGO if k else NIGHT, 0.05))
    rib(s, -h, HIGH_HORN, 5, DEEP)
    for y, q in ((8, 10.9), (33, 9.9)):
        block(s, (-h - 2.5, -h + 2.5), (y, y + 1.3), (4, q), GOLD, (0, -0.2))
    block(s, (-h - 2.4, -h + 2.4), (8, 9.2), (-9.6, -4), GOLD, (0.2, 0))
    block(s, (-h, h), (32.2, 33), (-7.2, -6.5), GOLD, (-0.1, -0.1))
    rib(s, -h, [(-16, 11.4, 6), (3, 9.6, 5), (20, 7.8, 3), (34, 8.6, 3.4), (41.4, 9.8, 3), (47, 9.6, 0.6)], 4.6, DEEP, back=True)
    return s


def high_light(long, watching):
    s, h, half = Shape(), long / 2, long / 2 - 2
    for q in ((4.8, 5.7), (-5.7, -4.8)):
        block(s, (-h, h), (29.2, 30.6), q, LIGHT)
    if watching:
        s.hull([(x, EYE_Y + y, EYE_Q + z) for x, y, z in ((0, 3.1, 0.3), (0, -3.1, 0.3), (0.75, 0, 0.3), (-0.75, 0, 0.3), (0, 1.6, 1.3), (0, -1.6, 1.3))], LIGHT)
        for side in (-1, 1):
            for y in (10, 22.4):
                s.hull([(side * (half - 3.1) + a, y + b, z) for a, b in ((-0.4, 0), (0.4, 0), (0, 1.5), (0, -1.5)) for z in (6, 6.75)], LIGHT)
    else:  # runes in the joints between the slabs
        for x, y in ((-half * 0.34, 9), (half * 0.34, 14), (-half * 0.34, 20.5)):
            s.hull([(x + a, y + b, z) for a, b in ((-0.42, 0), (0.42, 0), (0, 3), (0, -3)) for z in (6.2, 8.5)], LIGHT)
    return s


def high_end():
    """A turret of split stone: ends an arm over the chasm and turns a corner. It hangs from the wall, well above the stairs in the chasm."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1, -13), (7.8, -5), (9.6, 3), (9.6, 4.4), (8.2, 6), (7.2, 28)], lambda i, k: GOLD if i == 2 else tone((NIGHT, NIGHT, GOLD, DEEP, SLATE)[i], 0.08), 6)
    lathe(s, (0, 0, 0), [(6, 27.9), (6, 31.4)], NIGHT, 6, 30)
    lathe(s, (0, 0, 0), [(4, 31.4), (8.4, 33.6), (9.2, 42), (9.8, 43.4), (8.6, 44.6), (3.2, 46)], lambda i, k: (NIGHT, tone(DEEP), GOLD, DARK, DARK)[i], 6, 30)
    for k in range(6):
        one = Shape()
        horn(one, 0, [(34, 8.4, 3), (43, 10.6, 3.4), (52, 11, 2.6), (60 + k % 2 * 6, 8, 0.6)], 3.4, DEEP, radius=0, turn=0)
        s.add(one, yaw=60 * k)
    s.hull([(a, y, b) for a, b in ((-3, 0), (3, 0), (0, 3), (0, -3)) for y in (45,)] + [(a, 52, b) for a, b in ((-4, 1), (4, -1), (1, 4), (-1, -4))] + [(1, 72, 1)], INDIGO)
    return s


# ---------------------------------------------------------------- towers
def low_tower():
    """Pale and slender: a fluted stem that opens into five petals round a tall crystal."""
    s, r = Shape(), 7.6
    lathe(s, (0, 0, 0), [(4, -30), (9.8, -3), (9.8, 2.4)], lambda i, k: tone(DARK, 0.05), 16)
    lathe(s, (0, 0, 0), [(9.9, 2.4), (10.2, 3.4), (9, 4.8)], lambda i, k: GOLD if i == 0 else PALE, 16)
    lathe(s, (0, 0, 0), [(9, 4.7), (7.7, 9), (6.7, 18), (6.1, 28), (6.2, 36), (7.2, 42), (9.2, 46.5)], lambda i, k: tone(STONE if k // 2 % 2 else PALE, 0.05), 12, step=0.87)
    for y, q in ((13, 7.9), (32, 7.0)):
        lathe(s, (0, y, 0), [(q * 0.9, -0.9), (q, -0.4), (q, 0.4), (q * 0.9, 0.9)], GOLD, 16)
    lathe(s, (0, 0, 0), [(9, 46.4), (10.4, 47.4), (10.4, 48.6), (7.4, 49.6), (3, 50.6)], lambda i, k: (PALE, GOLD, INDIGO, INDIGO)[i], 16)
    for c in range(5):
        one = Shape()
        horn(one, 0, [(38, 7.2, 1.8), (46, 9.8, 3), (54, 12, 2.8), (63, 11.8, 2.2), (71, 8.6, 1.6), (77, 5.4, 0.5)], 3.2, PALE, radius=0, turn=0)
        s.add(one, yaw=72 * c)
    for c in range(4):  # brackets that sweep up from the foot
        one = Shape()
        horn(one, 0, [(-4, 11.6, 5), (4, 10.6, 4.4), (12, 8.8, 2.4), (20, 7.4, 0.8)], 2.8, PALE, radius=0, turn=0)
        s.add(one, yaw=90 * c + 45)
    return s


def low_tower_light():
    s = Shape()
    for c in range(4):
        one = Shape()
        for y, q, t in ((23, 6.1, 5.4), (39, 6.2, 2.6)):
            one.hull([(x, y + b, z) for x, b in ((-0.75, -t * 0.4), (0.75, -t * 0.4), (0.75, t * 0.4), (-0.75, t * 0.4), (0, t), (0, -t)) for z in (q - 1.2, q + 0.75)], LIGHT)
        s.add(one, yaw=90 * c)
    return s


def low_cap():
    """Hangs over the petals; y = 0 is its rim."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, -3.4), (3.4, -0.6), (6.2, 0.2), (6.4, 1), (4.4, 3), (2.6, 6.6), (1.3, 12), (0.1, 23)], lambda i, k: (DARK, GOLD, GOLD, INDIGO, VIOLET, INDIGO, GOLD)[i], 10)
    return s


def high_tower():
    """A black monolith in two blocks. The upper one is turned and hovers on light; its claws close over a crystal."""
    s, r = Shape(), 10.4
    lathe(s, (0, 0, 0), [(5, -40), (r * 1.22, -5), (r * 1.22, 3.4)], lambda i, k: tone(NIGHT, 0.06), 6)
    lathe(s, (0, 0, 0), [(r * 1.24, 3.4), (r * 1.24, 4.8), (r * 1.08, 6.4)], lambda i, k: GOLD if i == 0 else DARK, 6)
    lathe(s, (0, 0, 0), [(r * 1.06, 6.3), (r * 0.98, 18), (r * 0.9, 30), (r * 1.02, 37.4)], lambda i, k: tone((SLATE, DEEP, SLATE)[(i + k) % 3], 0.07), 6)
    for c in range(6):  # a buttress like a splinter on every edge
        one = Shape()
        horn(one, 0, [(-14, 15.4, 9), (4, 14.4, 7), (16, 12.6, 4), (28, 11.4, 3.4), (36, 12.8, 0.8)], 3.8, NIGHT, radius=0, turn=0)
        s.add(one, yaw=60 * c)
    lathe(s, (0, 0, 0), [(r * 0.62, 37.3), (r * 0.62, 43)], NIGHT, 6, 30)
    lathe(s, (0, 0, 0), [(r * 0.5, 42.9), (r * 1.06, 45.6), (r * 1.12, 47), (r * 1.02, 58), (r * 1.16, 67), (r * 1.24, 68.6), (r * 1.24, 70), (r * 0.8, 71.4), (r * 0.3, 72.6)],
          lambda i, k: (NIGHT, GOLD, tone(DEEP, 0.09), tone(SLATE, 0.07), DARK, GOLD, NIGHT, NIGHT)[i], 6, 30)
    for c in range(6):
        one, k = Shape(), c % 2
        horn(one, 0, [(48, 11.6, 3), (58, 12, 4), (68, 14.8, 4.4), (79, 16.6, 3.8), (90, 14 - k * 2, 2.8), (100 + k * 7, 8.4 - k * 3, 0.7)], 4 - k * 0.6, DEEP, radius=0, turn=0)
        s.add(one, yaw=60 * c)
    return s


def high_tower_light():
    s = Shape()
    lathe(s, (0, 0, 0), [(7.2, 39.4), (7.2, 41)], LIGHT, 6, 30)
    for c in range(6):
        one = Shape()
        q, t = 9.8, 5.6
        one.hull([(x, 57.5 + b, z) for x, b in ((-0.8, 0), (0.8, 0), (0, t), (0, -t)) for z in (q - 1.4, q + 0.55)], LIGHT)
        s.add(one, yaw=60 * c)
        one = Shape()
        for y in (13, 21):
            one.hull([(x, y + b, z) for x, b in ((-0.5, 0), (0.5, 0), (0, 2.8), (0, -2.8)) for z in (7.4, 9.35 - (y - 13) * 0.05)], LIGHT)
        s.add(one, yaw=60 * c + 30)
    return s


def high_cap():
    """A splinter of night stone, as long below its band as it is sharp above."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.1, -5), (4, -1), (7.4, 0.4), (7.8, 1.6), (6, 3), (4.4, 9), (2.6, 19), (0.1, 36)], lambda i, k: (NIGHT, NIGHT, GOLD, GOLD, DEEP, tone(INDIGO), INDIGO)[i], 6)
    for c in range(3):
        one = Shape()
        horn(one, 0, [(0.6, 7.6, 2.4), (5, 10, 2.4), (12, 10.4, 0.5)], 2.2, DEEP, radius=0, turn=0)
        s.add(one, yaw=120 * c)
    return s


# ---------------------------------------------------------------- gates
def low_arch():
    """Stones that hang in a bow between the towers with nothing but light in the joints."""
    s, n = Shape(), 9
    for k in range(n):
        a0, a1 = (math.pi * (0.03 + 0.94 * (k + e) / n) for e in (0.07, 0.93))
        mid, grow = k == n // 2, 1 + 0.5 * math.sin(math.pi * (k + 0.5) / n)
        pts = [(-math.cos(a) * (22 + d), 29 + math.sin(a) * (15 + d), z) for a in (a0, a1) for d, deep in ((0, 3.4), (4 * grow, 5)) for z in (-deep, deep)]
        s.hull(pts, tone(PALE if k % 2 else STONE, 0.04))
        a, (cx, cy) = (a0 + a1) / 2, (0, 29)
        x, y = cx - math.cos(a) * (22 + 4 * grow), cy + math.sin(a) * (15 + 4 * grow)
        s.hull([(x - math.cos(a) * d + math.sin(a) * b, y + math.sin(a) * d + math.cos(a) * b, z) for d, b, z in
                ((-0.4, -2, 2), (-0.4, 2, 2), (-0.4, -2, -2), (-0.4, 2, -2), (5 if mid else 3.6, 0, 0))], GOLD if mid else INDIGO)
    for z in (-1, 1):
        s.add(star(4.4, (GOLD, PALE), 8, 0.4, 0.7, flat=False), (0, 47.4, z * 5.2), 0 if z > 0 else 180)
    return s


def low_curtain():
    """The gate's own light: chips in the joints of the bow, and the barrier drawn up out of the way."""
    s, n = Shape(), 9
    for k in range(1, n):
        a = math.pi * (0.03 + 0.94 * k / n)
        s.add(crystal(0.8, 3), (-math.cos(a) * 24.6, 28.4 + math.sin(a) * 17.6, 0))
    for k in range(-7, 8):
        x = k * 2.5
        top = 28.6 + 15 * math.sqrt(1 - (x / 22) ** 2)
        shard(s, x, 0, top, max(25, top - (5 if k % 2 else 8.5)), 1.0, shade(LIGHT, 0.9 if k % 2 else 1))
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
def basin():
    s = Shape()
    lathe(s, (0, 0, 0), [(17, -5), (18.8, 0.5), (18.8, 1.1), (17.8, 1.5), (18.2, 3), (18.8, 3.4), (18.8, 4), (16.6, 4), (16.4, 1.6)],
          lambda i, k: (DARK, DARK, GOLD, tone(STONE), PALE, PALE, tone(PALE, 0.03), INDIGO)[i], 24)
    lathe(s, (0, 0, 0), [(6, 1), (5.4, 3.6), (3, 6), (2.5, 9.4), (4.6, 12), (8.4, 14), (9, 14.6), (9, 15.4), (7.9, 15.4), (7.6, 14.2)],
          lambda i, k: (DARK, tone(STONE), PALE, tone(STONE), tone(PALE), GOLD, PALE, PALE, INDIGO)[i], 16, step=0.92)
    for k in range(4):  # four horns lean in over the heart and hold it there
        one = Shape()
        horn(one, 0, [(-4, 21, 4.6), (3, 21, 4), (10, 21.8, 3), (19, 23, 2.6), (28, 22.4, 2.4), (36, 19, 2.1), (43, 13.6, 1.7), (47.5, 8, 0.4)], 3, PALE, radius=0, turn=0)
        for y, q0, q1 in ((5.2, 17.2, 21.8), (15.4, 19.6, 23)):
            one.hull([(x, y + a, z) for x in (-1.9, 1.9) for z in (q0, q1) for a in (0, 1.1)], GOLD)
        one.hull([(x, y, z) for x, y, z in ((-1, 6.4, 21.4), (1, 6.4, 21.4), (-0.8, 14, 22), (0.8, 14, 22), (0, 9.6, 24.2))], INDIGO)
        s.add(one, yaw=90 * k + 45)
    return s


def pool():
    s = Shape()
    lathe(s, (0, 0, 0), [(16.8, 2.0), (16.8, 3.1), (13, 3.24), (9, 3.12), (5, 3.3)], lambda i, k: shade(0x4FA9D8, (1, 1, 0.92, 1.06)[i] * (1.05 if k % 3 == 0 else 1)), 24)
    lathe(s, (0, 0, 0), [(8.0, 14.3), (8.0, 14.9), (4, 15.05), (0.1, 14.95)], lambda i, k: shade(0x4FA9D8, 1.05 if k % 2 else 0.95), 16)
    return s


def falls():
    """Water that leaves the bowl in eight tongues and parts into strands on its way down."""
    s = Shape()
    for c in range(8):
        one, big = Shape(), c % 2 == 0
        for x, w, far in ((0, 1.25, 0.6), (-1.5, 0.75, 0), (1.5, 0.75, 0.25)) if big else ((0, 0.8, -0.5),):
            path = [(8.4 + (4 + far) * t, 15.15 + 1.1 * t - 12.9 * t * t) for t in np.linspace(0, 1, 7)]
            for k, ((r0, y0), (r1, y1)) in enumerate(zip(path, path[1:])):
                grow = [1 - 0.55 * e / 6 for e in (k, k + 1)]
                one.hull([(x * (1 + 0.12 * e) + a * w * g, y, r + d) for e, g, r, y in ((k, grow[0], r0, y0), (k + 1, grow[1], r1, y1)) for a, d in ((-1, 0), (1, 0), (0, 0.35))],
                         shade(SLAB, 0.86 + 0.05 * k))
        s.add(one, yaw=45 * c)
    lathe(s, (0, 0, 0), [(1.1, 14.9), (0.6, 17), (1.5, 18.4), (0.1, 18.8)], SLAB, 8)
    return s


def bench():
    s = Shape()
    for k in range(5):  # one curved seat, hollow side to the front
        t = [math.radians((k + e - 2.5) * 9) for e in (0.03, 0.97)]
        s.hull([(math.sin(a) * r, y, 14 - math.cos(a) * r) for a in t for r in (12.6, 15.4) for y in (2.1, 2.9)], tone(PALE, 0.04))
        s.hull([(math.sin(a) * r, y, 14 - math.cos(a) * r) for a in t for r, y in ((15.0, 3.6), (15.4, 3.6), (15.8, 6.2 + 0.7 * (k % 2)), (16.1, 6.2 + 0.7 * (k % 2)))], INDIGO if k % 2 else shade(INDIGO, 1.15))
    for x in (-3.6, 3.6):
        z = 14 - math.sqrt(14 ** 2 - x * x)
        s.hull([(x + a, y, z + b) for a, y, b in ((-0.9, -0.6, 0), (0.9, -0.6, 0), (0, -0.6, 0.9), (0, -0.6, -0.9), (-0.4, 2.15, 0), (0.4, 2.15, 0), (0, 2.15, 0.4), (0, 2.15, -0.4))], GOLD)
        s.hull([(x + a, y, z - b) for a in (-0.3, 0.3) for y, b in ((2.2, 1.2), (2.2, 1.9), (5, 1.7), (5, 2.2))], GOLD)
    return s


def planter():
    s = Shape()
    lathe(s, (0, 0, 0), [(4.2, -3), (4.4, 0.4), (4.9, 0.8), (4.6, 2.2), (5.3, 2.9), (5.3, 3.5), (4.5, 3.5), (4.4, 3.0), (0.1, 3.3)], lambda i, k: (DARK, GOLD, tone(STONE), PALE, PALE, PALE, DARK, 0x3E5B4A)[i], 8)
    path = [(0, 2.6, 0), (0.8, 5.4, 0.3), (0.2, 8.2, 0.9), (0.9, 11, 0.2)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        s.beam(a, b, 1.5 - 0.3 * k, shade(STONE, 0.72 - 0.05 * k), 6)
    s.beam((0.3, 7.6, 0.8), (-2.2, 10.6, 1.4), 0.6, shade(STONE, 0.66), 5)
    for k in range(9):
        a, r = k * 2.4, 2.4 + 1.2 * (k % 2)
        s.rock((math.sin(a) * r, 3.9 + 0.3 * (k % 3), math.cos(a) * r), (2.4, 2.1 + 0.5 * (k % 2), 2.4), shade(LEAF, (1, 0.86, 1.12)[k % 3]) if k % 4 else GOLD, k, 9)
    return s


def crown_leaves():
    s = Shape()
    for k, (x, y, z, r) in enumerate(((0.9, 13.4, 0.2, 7), (-2.6, 11.8, 1.6, 5.4), (3.6, 11.6, -1.2, 5), (0.4, 11.4, -3, 4.6), (1.6, 11.2, 3.4, 4.8), (0.2, 16.4, 0.4, 4.6))):
        s.rock((x, y, z), (r * 1.1, r * 0.8, r * 1.1), shade((VIOLET, BLOOM, VIOLET, BLOOM, VIOLET, BLOOM)[k], (1.06, 1, 0.92, 0.9, 1.12, 1.12)[k]), 40 + k, 16)
    return s


# ---------------------------------------------------------------- street furniture
def lamp():
    """A horn that bows over the street and holds a drop of light in a small gold ring."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.5, -2.5), (1.6, 0.5), (1.2, 1), (0.9, 2.2), (0.5, 2.6)], lambda i, k: (DARK, DARK, GOLD, PALE)[i], 6)
    path = [(0, 2.2, 0), (0, 6.4, -0.35), (0, 10, -0.2), (0, 12.8, 0.7), (0, 14.2, 2.1), (0, 13.8, 3.3)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        s.beam(a, b, 1.0 - 0.13 * k, GOLD if k == 4 else tone(PALE, 0.03), 5)
    s.hull([(x, y, z) for x, y, z in ((-0.4, 12.4, 0.4), (0.4, 12.4, 0.4), (0, 13.6, 0.9), (0, 16.6, -0.8))], INDIGO)
    lathe(s, (0, 6.6, -0.33), [(0.4, -0.5), (0.85, -0.25), (0.85, 0.25), (0.4, 0.5)], GOLD, 6)
    return s.add(hoop(1.5, 0.3, 0, sides=6), (0, 10.8, 3.3))


def banner_post():
    s = Shape()
    lathe(s, (0, 0, 0), [(2, -3), (2.1, 0.6), (1.5, 1.4), (1.1, 3.2), (0.5, 3.8)], lambda i, k: (DARK, DARK, GOLD, INDIGO)[i], 6)
    s.beam((0, 3, 0), (0, 21, 0), 0.95, DARK, 6).beam((-3.7, 19.6, 0.75), (3.7, 19.6, 0.75), 0.55, GOLD, 5)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((3.4, 19.3, 0.5), (3.4, 19.3, 1), (3.4, 20, 0.75), (4.8, 21.6, 0.75))], PALE)
    s.hull([(a, y, b) for a, b, y in ((-0.9, 0, 21.6), (0.9, 0, 21.6), (0, 0.9, 21.6), (0, -0.9, 21.6), (0, 0, 20.6), (0, 0, 25.4))], GOLD)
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


def edging(p, q, first, last):
    """Edge stones on both sides of one leg of the King's road, 0.3 high, so a cart rolls over them."""
    s, run = Shape(), float(np.hypot(*(q - p)))
    along, n = (q - p) / run, 0
    side = np.array([-along[1], along[0]])
    count = round(run / 5.4)
    for w in (-1, 1):
        for k in range(count):
            a = [p + along * run * (k + e) / count + side * w * hill.ROAD_HALF for e in (0.05, 0.95)]
            m = (a[0] + a[1]) / 2 + side * w * 0.7
            if hill.off_way(*m) < 0.3 or np.hypot(*(m - hill.GATE)) < 40 or not first <= k / count <= last:
                continue
            n += 1
            lay(s, [t + side * w * d for t in a for d in (0.1, 1.4)], 0.3, GOLD if k % 6 == 0 else tone(PALE, 0.06))
    return s


def compass():
    """The star in the plaza's paving: four broad rays, the first along the King's road, four lesser ones, and rings of small slabs."""
    s, P = Shape(), hill.PLAZA
    base, start = math.atan2(*hill.UP), 20.6

    def at(a, r):
        return P[0] + math.sin(a) * r, P[1] + math.cos(a) * r
    for r, w, count, pick in ((23, 3.6, 40, (INDIGO, shade(INDIGO, 1.2))), (35.5, 1.1, 72, (GOLD,)), (38.2, 2.6, 72, (STONE, PALE, STONE, VIOLET)), (55.4, 2, 104, (PALE, STONE))):
        for k in range(count):  # the rings lie just under the rays
            t = [base + 2 * math.pi * (k + e) / count for e in (0.03, 0.97)]
            lay(s, [at(a, r + d) for a in t for d in (-w / 2, w / 2)], 0.13, tone(pick[k % len(pick)], 0.05))
    for k in range(8):
        far, wide, pair = (53, 7.4, (GOLD, shade(GOLD, 0.78))) if k % 2 == 0 else (44, 6, (VIOLET, INDIGO))
        a, cut = base + math.pi * k / 4, np.linspace(start, far, 7)
        for r0, r1 in zip(cut, cut[1:]):
            w0, w1 = (math.atan(wide * (far - r) / (far - start) / r) for r in (r0, r1))
            for side in (-1, 1):
                lay(s, [at(a, r0), at(a, r1), at(a + side * w0, r0)] + ([at(a + side * w1, r1)] if w1 > 0.002 else []), 0.26, pair[side > 0])
    for k in range(8):  # small stars between the rays
        a = base + math.pi * (k + 0.5) / 4
        lay(s, [at(a, 44), at(a, 51), at(a - 0.035, 47), at(a + 0.035, 47)], 0.2, INDIGO)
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
        self.roads, self.used = self.roads[near], []
        g = next(g for g in self.plan["gates"] if g["name"] == "Upper gate")
        a = math.radians(g["yaw"])
        self.gate, self.through = np.array(g["at"]), np.array([math.sin(a), math.cos(a)])

    def part(self, wall, kind):
        return [w for w in self.plan[kind] if w["wall"] == wall]

    def free(self, p, r):
        """Room round p for something this wide: off every road, off every house, and before nobody's door or counter."""
        square = np.hypot(p[0] - hill.PLAZA[0], p[1] - hill.PLAZA[1]) < 58  # on the plaza only the ways into it stay clear
        off = self.kings(p) if square else hill.off_way(*p)
        if (np.hypot(self.roads[:, 0] - p[0], self.roads[:, 1] - p[1]) - self.roads[:, 2]).min() < r + 1 or off < r + 0.8:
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
        for a, b in zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:]):
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            out.append(np.hypot(*(p - a - t * (b - a))) - hill.ROAD_HALF)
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

    # Shared by towers, gates, the monument and the plaza, at their own scales.
    kit.mesh("WL_CORE_GLOW", crystal(3, 13), solid=False, anim="Hover", effect="Glow")
    kit.mesh("WL_RING", hoop(10, 0.95, sides=24), solid=False, anim="Spin")
    kit.mesh("WL_WHEEL", hoop(10, 0.85, 12, flat=False), solid=False, anim="Roll")

    # Both walls.
    for k, (long, mark) in enumerate(((LOW_LONG[0], True), (LOW_LONG[1], False), (LOW_LONG[2], True), (LOW_LONG[3], True), (LOW_LONG[2], False))):
        name = f"WL_LOW_{'ABCDE'[k]}"
        kit.mesh(name, low_wall(long, mark))
        kit.mesh(f"{name}_GLOW", barrier(long, mark), solid=False)
        kit.fit(name, f"{name}_GLOW")
    kit.mesh("WL_LOW_END", low_end())
    for k, (long, watching) in enumerate(((HIGH_LONG[0], False), (HIGH_LONG[1], False), (HIGH_LONG[2], False), (HIGH_LONG[2], True))):
        name = f"WL_HIGH_{'ABCD'[k]}"
        kit.mesh(name, high_wall(long, watching))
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

    # Towers.
    kit.mesh("WL_LOW_TOWER", low_tower())
    kit.mesh("WL_LOW_TOWER_GLOW", low_tower_light(), solid=False)
    kit.mesh("WL_LOW_TOWER_CAP", low_cap(), solid=False, anim="Float")
    kit.fit("WL_LOW_TOWER", "WL_LOW_TOWER_GLOW")
    kit.fit("WL_LOW_TOWER", "WL_CORE_GLOW", (0, 60, 0), scale=1.05)
    kit.fit("WL_LOW_TOWER", "WL_RING", (0, 66, 0), scale=0.62)
    kit.fit("WL_LOW_TOWER", "WL_LOW_TOWER_CAP", (0, 75, 0))
    kit.mesh("WL_HIGH_TOWER", high_tower())
    kit.mesh("WL_HIGH_TOWER_GLOW", high_tower_light(), solid=False)
    kit.mesh("WL_HIGH_TOWER_CAP", high_cap(), solid=False, anim="Float")
    kit.fit("WL_HIGH_TOWER", "WL_HIGH_TOWER_GLOW")
    kit.fit("WL_HIGH_TOWER", "WL_CORE_GLOW", (0, 82, 0), scale=1.35)
    kit.fit("WL_HIGH_TOWER", "WL_RING", (0, 84, 0), scale=0.92)
    kit.fit("WL_HIGH_TOWER", "WL_HIGH_TOWER_CAP", (0, 99, 0))
    for wall, name in (("lower wall", "WL_LOW_TOWER"), ("upper wall", "WL_HIGH_TOWER")):
        for t in city.part(wall, "towers"):
            near = min(city.part(wall, "walls"), key=lambda w: np.hypot(w["at"][0] - t["at"][0], w["at"][1] - t["at"][1]))
            put(name, t["at"], t["yaw"], max(t["y"], near["y"] - 1))

    # Gates. The road's way through lies between separate towers; what hangs over it starts at 25 studs or more.
    kit.mesh("WL_LOW_ARCH", low_arch(), solid=False)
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
    for mesh in ("WL_GATE_LEFT", "WL_GATE_RIGHT", "WL_GATE_CURTAIN_GLOW"):
        put(mesh, gate, g["yaw"], gy + 4.5)  # the ground inside the gate is higher than under its middle
    for mesh in ("WL_KEYSTONE", "WL_KEYSTONE_GLOW"):
        put(mesh, gate + way * 11, g["yaw"], gy + 67.5)
    put("WL_WHEEL", gate + way * 11, g["yaw"], gy + 67.5, scale=1.7)

    # The plaza.
    base = float(ground(*P))
    up = face(hill.UP)
    kit.mesh("WL_BASIN", basin())
    kit.mesh("WL_POOL", pool(), solid=False, effect="Water")
    kit.mesh("WL_FALLS", falls(), solid=False, effect="Fall", emit=(0, 9, 0))
    for mesh in ("WL_BASIN", "WL_POOL", "WL_FALLS"):
        put(mesh, P, up, base)
    put("WL_CORE_GLOW", P, up, base + 30, scale=1.7)
    put("WL_RING", P, up, base + 27, scale=0.95)
    put("WL_WHEEL", P, up, base + 32, scale=1.32)
    kit.mesh("WL_COMPASS", local(compass(), P, base), solid=False)
    put("WL_COMPASS", P, 0, base)
    kit.mesh("WL_PLANTER", planter())
    kit.mesh("WL_BLOSSOM", crown_leaves(), solid=False, anim="Foliage", pivot=(0.9, 10, 0.2))
    kit.fit("WL_PLANTER", "WL_BLOSSOM")
    kit.mesh("WL_BENCH", bench())

    kit.mesh("WL_LAMP", lamp())
    kit.mesh("WL_LAMP_GLOW", crystal(0.95, 4.2), solid=False, anim="Hover", effect="Lamp")
    kit.fit("WL_LAMP", "WL_LAMP_GLOW", (0, 10.4, 3.3))
    kit.mesh("WL_BANNER_POST", banner_post())
    kit.mesh("WL_FLAG", flag(), solid=False, anim="Sway")
    kit.fit("WL_BANNER_POST", "WL_FLAG", (0, 19.3, 0.75))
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
    # Seats, trees and lamps stand only between the ways in: every road into the plaza stays open.
    for deg in range(0, 360, 2):
        tally("bench", stand("WL_BENCH", ring(43, deg), 4.8, deg + 180))
    for deg in range(0, 360, 2):
        tally("planter", stand("WL_PLANTER", ring(55.5, deg), 5.2, deg * 7))
    lamps = []

    def lamp_at(p, yaw, apart):
        if all(np.hypot(*(np.array(p) - q)) > apart for q in lamps) and stand("WL_LAMP", p, 1.8, yaw):
            lamps.append(np.array(p))
            return True
        return False
    for r in (50, 47, 57, 61):
        for deg in range(0, 360, 2):
            tally("plaza lamp", lamp_at(ring(r, deg), deg + 180, 26))

    # The King's road: statues first, then lamps and banners in turn on both sides.
    legs = list(zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:]))

    def beside(step, off):
        for p, q in legs:
            run = float(np.hypot(*(q - p)))
            d = (q - p) / run
            for t in np.arange(step / 2, run, step):
                for w in (-1, 1):
                    n = np.array([-d[1], d[0]]) * w
                    yield p + d * t + n * (hill.ROAD_HALF + off), face(-n)
    statues, placed = ["WL_SEER", "WL_RULER", "WL_BEAST"], []
    for side in (-1, 1):  # two beasts keep the Upper gate
        for out in (27, 31, 35, 39, 43):
            p = gate + way * out + along * side * (hill.ROAD_HALF + 8.4)
            if stand("WL_BEAST", p, 7, g["yaw"], deep=True):
                placed.append((p, g["yaw"]))
                tally("statue", True)
                break
    for p, yaw in beside(6, 7.6):
        if np.hypot(*(p - P)) > 74 and all(np.hypot(*(p - q)) > (84 if abs((yaw - w + 180) % 360 - 180) < 60 else 46) for q, w in placed) and stand(statues[len(placed) % 3], p, 6.4, yaw, deep=True):
            placed.append((p, yaw))
            tally("statue", True)
    posts = []
    for p, yaw in beside(4, 3):
        if np.hypot(*(p - P)) > 60 and all(np.hypot(*(p - q)) > 17 for q in posts):
            if len(posts) % 3 == 1:
                ok = tally("road banner", stand("WL_BANNER_POST", p, 2.1, yaw))
            else:
                ok = tally("road lamp", lamp_at(p, yaw, 17))
            if ok:
                posts.append(p)
    kit.mesh("WL_EDGE_A", *[local(edging(*legs[0], 0, 1), P, base)], solid=False)
    kit.mesh("WL_EDGE_B", local(edging(*legs[1], 0, 1), P, base), solid=False)
    kit.mesh("WL_EDGE_C", local(edging(*legs[2], 0, 1), P, base), solid=False)
    kit.mesh("WL_EDGE_D", local(edging(*legs[4], 0, 0.93), P, base), solid=False)
    for k in "ABCD":
        put(f"WL_EDGE_{k}", P, 0, base)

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
