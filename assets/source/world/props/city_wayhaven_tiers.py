"""The castle rock of Wayhaven: the walls that hold up its second and third level, the prow that splits its front with two tunnels and a
court on top, the gates and ramps of the way up, and the faster, riskier ways beside it.

The way up crosses the whole front for every level, always under the wall of the next. Whoever will not walk it has four choices: a stair
in the alley behind the barracks, broken buttresses to jump up from the second level, a narrow stair up the court's far side, and straight
down over any gap in a parapet.

Single pieces are drawn in the castle's own axes: x across, z towards the plaza, y = 0 at the height of the court. Wall pieces face +Z,
with y = 0 at the ground they hold up. Every place comes from continent/castle_hill.py.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape
import castle_hill as hill  # prop_tools puts the continent folder on the path
import townhouse as th
from city_wayhaven import DARK, GOLD, INDIGO, PALE, STONE, VIOLET, crystal, face, tone
from city_wayhaven_walls import ROCKS, tube
from town_wayhaven import lathe, shade

DEEP, SLATE, LIGHT = 0xA39BB8, 0xC1B9D2, 0x2F7690  # the castle's stone, darker first, and its light
LIFT, TOP = hill.LIFT, hill.CROWN_Y
PIECE = 15  # about how long a wall piece is
MOUTH, HEAD = 9.5, 24  # half the width of a tunnel, and its height
rng = np.random.default_rng(71)


# ---------------------------------------------------------------- the stone of it
def box(s, x, y, z, color, lean=(0, 0)):
    """A block between two corners; lean moves its upper edges in z."""
    return s.hull([(a, h, b + (lean[i] if k else 0)) for a in x for k, h in enumerate(y) for i, b in enumerate(z)], color)


def rockface(s, x0, x1, y0, y1, z=0.0):
    """Split rock: every block breaks at its own point, and juts further the lower it lies."""
    rows, n = max(1, round((y1 - y0) / 8.5)), max(1, round((x1 - x0) / 7.5))
    out = lambda y: z + (y1 - y) * 0.05  # noqa: E731
    for r in range(rows):
        a, b = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
        for k in range(n):
            l, m = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            mid, crest, proud, c = l + (m - l) * rng.uniform(0.28, 0.72), a + (b - a) * rng.uniform(0.45, 0.8), rng.uniform(0.8, 2.3), ROCKS[int(rng.integers(3))]
            for u, v, near in ((l + 0.07, mid - 0.05, mid - 0.05), (mid + 0.05, m - 0.07, mid + 0.05)):
                s.hull([(w, y, out(y) + d) for w in (u, v) for y, d in ((a + 0.1, -1.5), (b - 0.1, -1.5), (a + 0.15, 0.4), (b - 0.2, 0.2))]
                       + [(near, crest, out(crest) + proud), (near, a + 0.3, out(a) + proud * 0.5)], shade(c, rng.uniform(0.9, 1.25)))
    return s


def panels(s, x0, x1, y0, y1, z=0.0, color=DEEP):
    """Tall fitted panels, their joints in line."""
    n, rows = max(1, round((x1 - x0) / 3.7)), max(1, round((y1 - y0) / 7.5))
    for r in range(rows):
        a, b = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
        for k in range(n):
            u, v, d = x0 + (x1 - x0) * k / n + 0.1, x0 + (x1 - x0) * (k + 1) / n - 0.1, rng.uniform(0.35, 0.65)
            s.hull([(w, h, z - 0.6) for w in (u, v) for h in (a + 0.1, b - 0.1)] + [(w, h, z + d) for w in (u + 0.25, v - 0.25) for h in (a + 0.35, b - 0.35)], tone(color, 0.06))
    return s


def tusk(s, x, low, high, reach=5.0, wide=1.0, color=SLATE, z=0.0):
    """A rib that grows out of the wall's foot, hugs it and sweeps out over its top. low and high are its ends."""
    h = high - low
    tube(s, [(x, low, z + 3.2, 1.7 * wide), (x, low + h * 0.3, z + 2.4, 1.9 * wide), (x, low + h * 0.62, z + 1.5, 1.5 * wide), (x, low + h * 0.82, z + 2.6, 1.15 * wide), (x, low + h * 0.93, z + reach * 0.8, 0.7 * wide), (x, high, z + reach, 0.06)],
         color, 7, 1.2, steps=2)
    lathe(s, (x, low + h * 0.63, z + 1.6), [(1.5 * wide, -0.5), (2.0 * wide, -0.25), (2.0 * wide, 0.25), (1.5 * wide, 0.5)], GOLD, 8)
    return s


def rock_wall(long, drop, high=11):
    """Holds up a level: split rock below, fitted panels above, a tusk at the left end. y = 0 is the ground on top; high is where the tusk ends."""
    s, h = Shape(), long / 2
    box(s, (-h, h), (-drop - 3, 0.1), (-5, 0.4), ROCKS[0])
    rockface(s, -h, h, -drop - 2, -15, 1.4)
    box(s, (-h, h), (-15.2, -13.9), (0, 2.6), GOLD)
    panels(s, -h, h, -13.8, -1.6, 0.6)
    box(s, (-h, h), (-1.6, 0.5), (-1, 2.4), SLATE, (0, 0.7))
    return tusk(s, -h, -drop - 1, high, 6.4 if high > 0 else 3.4)


def rock_light(long):
    return box(Shape(), (-long / 2 + 1.6, long / 2 - 1.6), (-2.5, -1.9), (0.8, 1.45), LIGHT)


def breast(s, long, high=4.2):
    """A parapet on z = 1: low enough to shoot over, with blades that lean out."""
    h, n = long / 2, max(1, round(long / 5.2))
    for k in range(n):
        a, b = -h + long * k / n, -h + long * (k + 1) / n
        cut = high if k % 2 else high * 0.62
        box(s, (a + 0.05, b - 0.05), (0.2, cut), (-0.4, 2.3), tone(DEEP, 0.06), (0, 0.5))
        box(s, (a, b), (cut, cut + 0.6), (-0.7, 3.2), GOLD if k % 2 else SLATE)
        if k % 2:
            m = (a + b) / 2
            s.hull([(m + x, y, z) for x, y, z in ((-1.7, cut + 0.5, 0), (1.7, cut + 0.5, 0), (-1.7, cut + 0.5, 2.4), (1.7, cut + 0.5, 2.4), (-1.3, cut + 2.6, 2.7), (1.3, cut + 2.6, 2.7), (0.4, cut + 5.6, 4.8))], tone(INDIGO, 0.05))
    return s


def drum(high, r=10.0):
    """A blunt tower with a crown of teeth."""
    s = Shape()
    neck = high * 0.78
    lathe(s, (0, 0, 0), [(r * 1.35, -4), (r * 1.25, 3), (r * 1.25, 4.2), (r * 1.06, 6), (r * 0.94, neck), (r * 1.24, high * 0.88), (r * 1.3, high * 0.9), (r * 1.3, high * 0.92), (r * 1.24, high), (r * 0.2, high + 0.3)],
          lambda i, k: (ROCKS[k % 3], GOLD, DARK, shade(DEEP, 0.95 + 0.05 * (k % 3)), shade(DEEP, 0.84), SLATE, GOLD, tone(DEEP), DARK)[i], 12)
    for y in (0.3, 0.55):
        lathe(s, (0, high * y, 0), [(r * 0.95, -0.7), (r * 1.09, -0.4), (r * 1.09, 0.4), (r * 0.95, 0.7)], SLATE if y < 0.5 else GOLD, 12)
    for k in range(8):
        one = Shape()
        tube(one, [(0, neck - 6, r * 0.9, 1.2), (0, high * 0.9, r * 1.34, 1.9), (0, high + 5, r * 1.52, 1.6), (0, high + 11, r * 1.4, 1.0), (0, high + 16.5, r * 1.04, 0.06)], SLATE if k % 2 else PALE, 6, 1.2, steps=2)
        s.add(one, yaw=45 * k + 22.5)
    return s


def drum_light(high, r=10.0):
    s = Shape()
    for k in range(4):
        for y in (0.4, 0.66):
            one, w = Shape(), 0.75
            q = r * (1.03 if y < 0.5 else 0.99)
            one.hull([(a * w, high * y + b, z) for a, b in ((-1, -3), (1, -3), (1, 3), (-1, 3), (0, 5), (0, -5)) for z in (q - 1.2, q + 0.15)], LIGHT)
            s.add(one, yaw=90 * k + (45 if y > 0.5 else 0))
    return s


# ---------------------------------------------------------------- gates, ramps and stairs
def arch(s, half, spring, peak, z, color, thick=1.8, parts=6):
    """A pointed arch's edge, drawn between two depths."""
    curve = lambda t: (half * (1 - t) ** 0.62, spring + (peak - spring) * (0.7 * math.sin(t * math.pi / 2) + 0.3 * t ** 3))  # noqa: E731
    for side in (-1, 1):
        for k in range(parts):
            (x0, y0), (x1, y1) = curve(k / parts), curve((k + 1) / parts)
            d = np.array((y1 - y0, x0 - x1)) / math.hypot(y1 - y0, x0 - x1) * thick
            s.hull([(side * x, y, q) for x, y in ((x0, y0), (x1, y1), (x0 + d[0], y0 + d[1]), (x1 + d[0], y1 + d[1])) for q in z], color if isinstance(color, int) else color[k % len(color)])
    return curve


def jaw(s, half, spring, peak, z, long=3.4, parts=6):
    """Teeth round the inside of an arch, all of them well over a player's head."""
    curve = lambda t: (half * (1 - t) ** 0.62, spring + (peak - spring) * (0.7 * math.sin(t * math.pi / 2) + 0.3 * t ** 3))  # noqa: E731
    for side in (-1, 1):
        for k in range(1, parts):
            x, y = curve((k + 0.3) / parts)
            s.hull([(side * (x + a), y + b, z + q) for a, b in ((-1, 0.7), (1, 0.3)) for q in (-0.9, 0.9)] + [(side * (x - 0.5), y - long * (0.6 + 0.4 * k / parts), z + 0.5)], PALE)


def gate():
    """Closes a ramp: two leaning piers with a jaw between them, a crest of blades over it. y = 0 is the ground it lets you onto."""
    s, half = Shape(), 9.5
    for side in (-1, 1):
        for (w0, w1, y0, y1, d0, d1), c in zip(((9, 8, -LIFT - 2, -14, 8, 6.4), (7.6, 7.2, -14, 26, 6, 5.4), (8.6, 7.4, 26, 31, 6.6, 6), (6.6, 4.4, 31, 41, 5, 3.4)), (ROCKS[1], DEEP, SLATE, INDIGO)):
            s.hull([(side * x, y, z) for y, w, d in ((y0, w0, d0), (y1, w1, d1)) for x in (half + 0.4, half + 0.4 + w) for z in (-d, d)], c)
        for z in (-1, 1):  # panels and a brass band on both faces
            one = Shape()
            panels(one, half + 0.9, half + 7.4, 0.6, 24.6, 5.6, DEEP)
            s.add(one, yaw=0 if z > 0 else 180)
        box(s, sorted((side * half, side * (half + 8.6))), (24.6, 26.2), (-6.8, 6.8), GOLD)
        for z, reach in ((5.8, 1), (-5.8, -1)):
            tube(s, [(side * (half + 5), -8 if z > 0 else 0, z, 0.5), (side * (half + 5.4), 6, z + reach * 1.2, 1.7), (side * (half + 5), 22, z + reach * 1.6, 1.5), (side * (half + 3), 36, z + reach * 4, 1.2), (side * (half - 2.5), 47, z + reach * 5.4, 0.8), (side * (half - 8), 53, z + reach * 4, 0.06)], SLATE, 7, 1.2, steps=2)
    curve = arch(s, half, 15, 26, (-6, 6), (GOLD, DARK))
    for side in (-1, 1):
        for k in range(5):
            (x0, y0), (x1, y1) = curve(k / 5), curve((k + 1) / 5)
            s.hull([(side * x, y, z) for x, y in ((x0 + 0.6, y0 + 1), (x1 + 0.6, y1 + 1), (x0 + 0.6, 33), (x1 + 0.6, 33)) for z in (-4.8, 4.8)], shade(DEEP, 0.9))
        s.hull([(side * x, y, z) for x, y in ((half, 14.6), (half + 1.6, 14.6), (half + 1.6, 33), (half, 33)) for z in (-4.8, 4.8)], DEEP)
    for z in (5.4, -5.4):
        jaw(s, half - 0.4, 15.5, 25.6, z)
    box(s, (-half - 1, half + 1), (32.6, 34), (-6, 6), GOLD)
    for k in range(-2, 3):
        x = k * 4.2
        s.hull([(x + a, y, z) for a, y, z in ((-2, 34, -2), (2, 34, -2), (-2, 34, 3), (2, 34, 3), (-1.6, 40 - abs(k), 4), (1.6, 40 - abs(k), 4), (0, 52 - abs(k) * 4.6, 6.4))], tone(INDIGO if k % 2 else VIOLET, 0.04))
    return s


def gate_light():
    s = Shape()
    for z in (-1, 1):
        s.hull([(x, y, z * q) for x, y in ((-1.4, 29.4), (1.4, 29.4), (0, 32), (0, 26.9)) for q in (4.6, 5.6)], LIGHT)
        for side in (-1, 1):
            box(s, sorted((side * 13.2, side * 14.2)), (4, 20), sorted((z * 5.6, z * 6.5)), LIGHT)
    return s


def way_up(run, flat, wide, rise, outer):
    """A ramp that climbs along +Z from y = 0, then runs level to its gate. outer is the side away from the wall it leans on."""
    s, half = Shape(), wide
    up = lambda z: rise * min(max(z / run, 0), 1)  # noqa: E731
    cuts = [*np.linspace(0, run, 25), run + flat]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        s.hull([(x, y, z) for x in (-half, half) for z in (a, b) for y in (-3, up(z))], shade(0x6E6880, 1.1 if k % 2 else 0.96))
        s.hull([(outer * x, up(z) + y, z) for x in (half - 1.6, half) for z in (a, b) for y in (-0.5, 0.06)], GOLD if k % 6 == 0 else SLATE)
    for a, b in zip(np.linspace(0, run, 7), np.linspace(0, run, 7)[1:]):  # the outer face of it, laid in steps
        one, long = Shape(), b - a
        if up(b) > 6:
            rockface(one, -long / 2, long / 2, -2, up(a) + 0.6, 0.6)
        s.add(one, (outer * half, 0, (a + b) / 2), 90 * outer)
        s.hull([(outer * x, y, z) for x in (half - 0.4, half + 2) for z in (a, b) for y in (max(up(z) - 3, -3), up(z) + (3.4 if round(a) % 2 else 2.4))], tone(DEEP, 0.06))
        s.hull([(outer * x, up(z) + (3.4 if round(a) % 2 else 2.4) + y, z) for x in (half - 0.7, half + 2.6) for z in (a, b) for y in (0, 0.5)], SLATE)
    for long, at, turned in ((flat, (outer * half, 0, run + flat / 2), 90 * outer), (2 * half, (0, 0, run + flat), 0)):  # the landing's two open sides
        one = Shape()
        rockface(one, -long / 2, long / 2, -2, rise - 1.4, 0.6)
        s.add(one, at, turned)
    top = Shape()
    breast(top, flat)
    s.add(top, (outer * half, rise, run + flat / 2), 90 * outer)
    top = Shape()
    breast(top, 2 * half)
    s.add(top, (0, rise, run + flat - 1))
    for z in (run * 0.22, run * 0.5, run * 0.78):
        one = Shape()
        tusk(one, 0, max(up(z) - 26, -2), up(z) + 17, 7, 1.15)
        s.add(one, (outer * (half + 1), 0, z), 90 * outer)
    return s


def steps(s, x, z0, z1, y0, y1, bottom, colors, stripe=None):
    """Steps between two walls, from (z0, y0) to (z1, y1). Solid down to bottom."""
    n = math.ceil(abs(y1 - y0) / 1.2)
    for k in range(n):
        a, b, top = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n
        low = bottom(k / n) if callable(bottom) else bottom
        box(s, x, (low, top), sorted((a, b)), tone(colors[k % len(colors)], 0.03))
        if stripe:
            m, w = sum(x) / 2, stripe
            box(s, (m - w, m + w), (top - 0.6, top + 0.05), sorted((a - 0.05, b + 0.05)), INDIGO if k % 2 else shade(INDIGO, 1.13))
            for e in (-1, 1):
                box(s, sorted((m + e * w, m + e * (w + 0.7))), (top - 0.6, top + 0.08), sorted((a - 0.06, b + 0.06)), GOLD)
    return s


STAIR = (44.6, 62, -8, 64)  # the great stair: its two sides, where it starts and ends


def great_stair():
    """From the third level to the court, along the court's own wall. It is the one broad stair in the castle."""
    s, (x0, x1, z0, z1) = Shape(), STAIR
    steps(s, (x0, x1), z0, z1, -LIFT, 0, -LIFT - 3, (SLATE, DEEP), 3.4)
    lip = Shape()  # the head of it hangs out over the wall below
    for n, (a, b) in enumerate(((z1, z1 + 8), (z1 + 8, z1 + 17))):
        lip.hull([(x, y, z) for z in (a, b) for x, y in ((x0 - 0.8, 0), (x1, 0), (x1, -5), (x0 - 0.8, -34 + 8 * n), (x0 + 3, -30 + 8 * n))], ROCKS[n])
        box(lip, (x0 - 0.8, x1), (-0.4, 0.06), (a + 0.05, b - 0.05), tone(SLATE, 0.04))
    s.add(lip)
    parts = 8
    line = lambda t: (z0 - 2 + (z1 + 2 - z0) * t, -LIFT + LIFT * max(0, (t * (z1 + 2 - z0) - 2) / (z1 - z0)) + 3.2 + 1.8 * math.sin(math.pi * t))  # noqa: E731
    for k in range(parts):
        (a, p), (b, q) = line(k / parts), line((k + 1) / parts)
        s.hull([(x, y, z) for z, top in ((a, p), (b, q)) for x, y in ((x1 - 0.2, -LIFT - 3), (x1 + 2.8, -LIFT - 3), (x1 - 0.2, top), (x1 + 2.4, top))], tone(DEEP, 0.06))
        s.hull([(x, y + top, z) for z, top in ((a, p), (b, q)) for x in (x1 - 0.7, x1 + 3) for y in (0, 0.8)], GOLD if k % 3 == 0 else SLATE)
        if k % 2:
            one = Shape()
            tusk(one, 0, max(p - 26, -LIFT - 2), p + 12, 5, 0.9)
            s.add(one, (x1 + 1.8, 0, (a + b) / 2), 90)
    for at, long, turned in (((x1, 0, z1 + 9.5), 15, 90), (((x0 + x1) / 2 + 1, 0, z1 + 16.6), x1 - x0 - 2, 0)):
        one = Shape()
        breast(one, long)
        s.add(one, at, turned)
    return s


POSTERN = (-52.4, -44.6, -8, 54)


def postern():
    """The narrow way up the court's far side: steep, and hidden from below behind its own wall."""
    s, (x0, x1, z0, z1) = Shape(), POSTERN
    steps(s, (x0, x1), z0, z1, -LIFT, 0, -LIFT - 3, (DEEP, shade(DEEP, 0.92)))
    s.hull([(x, y, z) for z in (z1, z1 + 9) for x, y in ((x1 + 0.8, 0.05), (x0, 0.05), (x0, -4), (x1 + 0.8, -26))], ROCKS[1])
    for k in range(6):
        a, b = z0 + 5 + (z1 - z0 - 5) * k / 6, z0 + 5 + (z1 - z0 - 5) * (k + 1) / 6
        p, q = (-LIFT + LIFT * (z - z0) / (z1 - z0) + 7 for z in (a, b))
        s.hull([(x, y, z) for z, top in ((a, p), (b, q)) for x, y in ((x0 + 0.1, -LIFT - 3), (x0 - 2.6, -LIFT - 3), (x0 + 0.1, top), (x0 - 1.9, top))], ROCKS[k % 3])
        s.hull([(x0 - 0.9, max(p, q) + 6 + 2 * (k % 2), (a + b) / 2 - 1)] + [(x0 + x, y, z) for z, y in ((a, p), (b, q)) for x in (0, -1.9)], tone(DEEP, 0.08))
    for at, long, turned in (((x0, 0, z1 + 5.5), 7, -90), (((x0 + x1) / 2, 0, z1 + 8.6), x1 - x0, 0)):
        one = Shape()
        breast(one, long)
        s.add(one, at, turned)
    return s


def alley(run, wide, flat):
    """The stair behind the barracks, climbing along +Z from y = 0 with the wall on one side. It has no parapet, only stubs of one."""
    s = steps(Shape(), (-wide / 2, wide / 2), 0, run, 0, LIFT, lambda t: max(-3, LIFT * t - 9), (DEEP, shade(DEEP, 0.92)))
    box(s, (-wide / 2, wide / 2), (LIFT - 7, LIFT), (run, run + flat), DEEP)
    for z in np.arange(8, run - 4, 13):  # what carries it, out of the wall
        y = LIFT * z / run
        s.hull([(x, y + h, z + d) for x, h, d in ((-wide / 2, -6, -1.4), (-wide / 2, -6, 1.4), (wide / 2, -6, -1.4), (wide / 2, -6, 1.4), (-wide / 2, -min(y, 20) - 2, -1.4), (-wide / 2, -min(y, 20) - 2, 1.4))], ROCKS[1])
    return s


def stub(k):
    """A buttress that broke off: flat on top, one jump above the one before. y = 0 is where a player lands."""
    s, q = Shape(), np.random.default_rng(90 + k)
    w = 4.4 + 0.5 * (k % 2)
    s.hull([(x, 0, z) for x, z in ((-w, 0), (w, 0), (-w * 0.8, 9.6), (w * 0.7, 10.6))] + [(x, -3.4, z) for x, z in ((-w, 0), (w, 0), (-w * 0.6, 8.4), (w * 0.5, 9))] + [(q.uniform(-1, 1), -17, 0.5)], tone(SLATE, 0.05))
    s.hull([(x, 0.05, z) for x, z in ((-w * 0.7, 1.4), (w * 0.7, 1.4), (-w * 0.55, 8.2), (w * 0.45, 9))] + [(x, -0.4, z) for x, z in ((-w * 0.7, 1.4), (w * 0.7, 1.4), (-w * 0.55, 8.2), (w * 0.45, 9))], shade(DEEP, 0.9))
    for x in (-w * 0.8, w * 0.75):
        s.hull([(x + a, y, z) for a in (-0.7, 0.7) for y, z in ((-2.4, 6), (-2.4, 8.6), (-0.6, 6.4), (-0.6, 9.6))] + [(x, -4.4, 12)], GOLD)
    return s


# ---------------------------------------------------------------- the prow
ALONG, HALF = [-u for u, _ in hill.PROW], [w for _, w in hill.PROW]  # z towards the plaza, and half its width there
SHOULDER = 214  # where the prow leaves the rock and hangs over the chasm


def width(z):
    return float(np.interp(z, ALONG, HALF))


def floor(z):
    """What the prow stands on at a place, under the court."""
    return (hill.ROYAL_Y if z < 95 else hill.INNER_Y if z < 160 else hill.OUTER_Y) - TOP


def prow():
    """The rock itself, open where the way up goes through."""
    s = Shape()
    holes = sorted((-u - MOUTH, -u + MOUTH, y - TOP) for u, y in hill.TUNNELS)
    cuts = sorted({*ALONG[:5], SHOULDER, 95.0, 160.0, *(v for a, b, _ in holes for v in (a, b))})
    cuts = [z for z in cuts if z <= SHOULDER]
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        low = next((y + HEAD for p, q, y in holes if p <= m <= q), floor(m) - 3)
        s.hull([(e * (width(z) - 1.2), y, z) for e in (-1, 1) for z in (a, b) for y in (low, -0.6)], ROCKS[1])
    # The beak: it leans out over the chasm and ends in an edge.
    keel = lambda z: -LIFT * 3 - 30 + (z - SHOULDER) ** 1.18 * 2.05  # noqa: E731
    line = [SHOULDER, 226, 240, 252, 262]
    for a, b in zip(line, line[1:]):
        for e in (-1, 1):
            pts = [(e * (width(z) - 0.2), -0.6, z) for z in (a, b)] + [(0, y, z) for z in (a, b) for y in (-0.6, keel(z))]
            pts += [(e * width(z) * 0.86, keel(z) * 0.55, z) for z in (a, b)]
            s.hull(pts, ROCKS[(line.index(a) + (e > 0)) % 3])
    return s


def beak():
    """What makes the prow a weapon: a pale edge down its keel that ends in a hook over the chasm, and ribs that sweep back along both cheeks."""
    s = Shape()
    keel = lambda z: -LIFT * 3 - 30 + (z - SHOULDER) ** 1.18 * 2.05  # noqa: E731
    tube(s, [(0, keel(z) - 0.6, z + 0.8, r) for z, r in ((214, 0.4), (222, 2.2), (232, 2.9), (244, 3.2), (254, 3.0))] + [(0, -4, 263.5, 2.6), (0, 12, 268, 1.9), (0, 26, 266, 1.0), (0, 36, 260, 0.06)], PALE, 8, 1.3, steps=3)
    for y, z in ((keel(238) - 0.6, 238.8), (keel(252) - 0.6, 252.8)):
        lathe(s, (0, y, z), [(3.4, -0.9), (4.3, -0.5), (4.3, 0.5), (3.4, 0.9)], GOLD, 10)
    for e in (-1, 1):
        for k, (y0, y1, z1) in enumerate(((-118, -84, 229), (-88, -50, 238), (-56, -16, 247))):
            q = lambda z, out: e * (width(z) * 0.93 + out)  # noqa: E731
            tube(s, [(q(207, 1), y0, 207, 1.4), (q(216, 1.4), y0 + (y1 - y0) * 0.35, 216, 2.4), (q((216 + z1) / 2, 1.6), y0 + (y1 - y0) * 0.75, (216 + z1) / 2, 2.0), (q(z1, 2), y1, z1, 1.2), (q(z1, 4), y1 + 13, z1 + 6, 0.06)], SLATE, 7, 1.2, steps=3)
        for a, b in ((214, 226), (226, 240), (240, 252), (252, 261)):
            s.hull([(e * (width(z) + x), y, z) for z in (a, b) for x in (-1, 0.9) for y in (-3.2, -1.4)], GOLD)
    return s


def prow_side(e, part):
    """One face of the prow, on one of the levels it stands on: rock below, panels above, tusks between, a frame round the tunnel."""
    s = Shape()
    a, b = ((ALONG[0], 95), (95, 160), (160, SHOULDER))[part]
    marks = sorted({a, b, *(z for z in ALONG if a < z < b)})
    hole = next(((-u - MOUTH - 0.6, -u + MOUTH + 0.6) for u, _ in hill.TUNNELS if a < -u < b), None)
    marks = sorted({*marks, *(hole or ())})
    base = floor((a + b) / 2)
    for p, q in zip(marks, marks[1:]):
        x0, x1 = width(p), width(q)
        long, d = math.hypot(q - p, x1 - x0), np.array((x1 - x0, q - p)) / math.hypot(q - p, x1 - x0)
        turned = math.degrees(math.atan2(e * d[1], -d[0]))
        one, low = Shape(), base - 1.5
        if hole and hole[0] - 0.1 < (p + q) / 2 < hole[1] + 0.1:
            low = base + HEAD
        h = long / 2
        if low < -22:
            rockface(one, -h, h, low, -16, -0.4)
        box(one, (-h, h), (-16.2, -14.9), (-1, 1.4), GOLD)
        panels(one, -h, h, -14.8, -1.6, -0.3)
        box(one, (-h, h), (-1.7, 0.4), (-2, 1.7), SLATE, (0, 0.6))
        if low < base and long > 9:
            n = max(1, round(long / 17))
            for k in range(n):
                x = -h + long * (k + 0.5) / n
                if part == 0 and ((e > 0 and (p + q) / 2 < 64) or (e < 0 and (p + q) / 2 < 54)):
                    continue  # a stair climbs there
                tusk(one, x, max(low, base - 1), 10, 6, 1.1 + 0.25 * part)
        s.add(one, (e * (x0 + x1) / 2, 0, (p + q) / 2), turned)
    return s


def mouth():
    """The way into a tunnel, drawn as jaws. Faces +Z; y = 0 is the road."""
    s = Shape()
    curve = arch(s, MOUTH, 13, HEAD - 2, (-2.5, 2.6), (GOLD, DARK), 1.8)
    for side in (-1, 1):
        box(s, sorted((side * MOUTH, side * (MOUTH + 1.8))), (-1, 13), (-2.5, 2.6), DARK)
        for k in range(6):  # what is left between the arch and the square hole
            (x0, y0), (x1, y1) = curve(k / 6), curve((k + 1) / 6)
            s.hull([(side * x, y, z) for x, y in ((x0, y0), (x1, y1), (x0, HEAD + 0.5), (x1, HEAD + 0.5)) for z in (-2, 1)], ROCKS[k % 3])
        tube(s, [(side * (MOUTH + 3), -2, 3.6, 2.2), (side * (MOUTH + 3.6), 8, 4.8, 2.1), (side * (MOUTH + 2.6), 19, 5.8, 1.7), (side * (MOUTH - 1), 28, 7.4, 1.2), (side * 4, 33, 8.4, 0.06)], SLATE, 8, 1.2, steps=3)
        lathe(s, (side * (MOUTH + 3.5), 10, 4.95), [(1.9, -0.6), (2.5, -0.3), (2.5, 0.3), (1.9, 0.6)], GOLD, 10)
    jaw(s, MOUTH - 0.3, 13.6, HEAD - 2.4, 1.2, 4.2)
    s.hull([(x, y, z) for x, y, z in ((-3.4, 27, 1.6), (3.4, 27, 1.6), (0, 32.6, 1.6), (0, 23, 1.6), (0, 27.4, 4.2))], INDIGO)
    return s


def tunnel(long):
    """Its lining: panels, and a rib every few steps that closes to a point. Runs along Z."""
    s, n = Shape(), max(2, round(long / 7))
    for side in (-1, 1):
        one = Shape()
        panels(one, -long / 2, long / 2, 0.2, 13, 0.2, shade(DEEP, 0.92))
        s.add(one, (side * MOUTH, 0, 0), -90 * side)
        box(s, sorted((side * (MOUTH - 0.8), side * (MOUTH + 1))), (13, 14.2), (-long / 2, long / 2), GOLD)
    for k in range(n + 1):
        z = -long / 2 + long * k / n
        arch(s, MOUTH - 0.4, 1, HEAD - 3.4, (z - 0.7, z + 0.7), SLATE if k % 2 else DEEP, 1.6)
    for k in range(round(long / 5)):
        z = -long / 2 + 5 * k
        box(s, (-MOUTH - 0.5, MOUTH + 0.5), (-1, 0.12), (z + 0.06, min(z + 4.94, long / 2)), tone(0x6E6880, 0.05))
    return s


def tunnel_light(long):
    s = Shape()
    for side in (-1, 1):
        box(s, sorted((side * (MOUTH - 0.75), side * (MOUTH - 0.2))), (14.3, 14.8), (-long / 2 + 1, long / 2 - 1), LIGHT)
    return s


# ---------------------------------------------------------------- the court on top of it
def court():
    """Open, flat and high: a runner of night-blue stone from the keep's bridge to the blade at the tip."""
    s = Shape()
    rows = [*np.linspace(4, 82, 9), *np.linspace(92, 212, 13), 226, 240, 252]
    for a, b in zip(rows, rows[1:]):
        w = (width(a), width(b))
        n = max(1, round((sum(w) / 2 - 5) / 9.5))
        s.hull([(x, y, z) for z in (a + 0.05, b - 0.05) for x in ((-3.4, 3.4) if min(w) > 5 else (-min(w) * 0.6, min(w) * 0.6)) for y in (-0.8, 0.3)], INDIGO if rows.index(a) % 2 else shade(INDIGO, 1.14))
        if min(w) < 6:
            continue
        for e in (-1, 1):
            s.hull([(e * x, y, z) for z in (a, b) for x in (3.45, 4.5) for y in (-0.8, 0.36)], GOLD)
            for k in range(n):
                pts = [(e * (4.6 + (q - 4.8) * (k + f) / n), y, z) for z, q in ((a + 0.08, w[0]), (b - 0.08, w[1])) for f in (0.012, 0.988) for y in (-0.8, 0.3)]
                s.hull(pts, tone((SLATE, DEEP, STONE)[(rows.index(a) + k) % 3], 0.05))
    return s


def court_edge():
    """Its parapet, open at the great stair, at the narrow one, and at four gaps to leap from."""
    s = Shape()
    gaps = {1: ((64.5, 80.5), (98, 104), (176, 183)), -1: ((54.5, 62.5), (66, 74), (118, 125))}
    for e in (-1, 1):
        for a, b in zip(ALONG[:-1], ALONG[1:]):
            spans, at = [], a
            for p, q in gaps[e]:
                if a <= p < b:
                    spans.append((at, p))
                    at = q
            spans.append((at, b))
            for p, q in spans:
                if q - p < 2.5:
                    continue
                x0, x1 = width(p), width(q)
                one = Shape()
                breast(one, math.hypot(q - p, x1 - x0))
                s.add(one, (e * ((x0 + x1) / 2 - 1.4), 0, (p + q) / 2), math.degrees(math.atan2(e * (q - p), -(x1 - x0))))
    return s


def cover_stone(k):
    """A slab to fight round: chest high to a player, slanted like the blades on the walls."""
    s, w = Shape(), 6 if k else 4.6
    s.hull([(x, y, z) for x, y, z in ((-w, -1, -1.5), (w, -1, -1.5), (-w, -1, 1.5), (w, -1, 1.5), (-w + 0.8, 3.7, -0.8), (w * 0.7, 3.7, -0.8), (-w + 0.8, 3.7, 0.9), (w * 0.7, 3.7, 0.9), (w * 0.95, 5.2, 0))], tone(DEEP, 0.05))
    s.hull([(x, y, z) for x, y, z in ((-w - 0.4, -0.6, -1.9), (w + 0.4, -0.6, -1.9), (-w - 0.4, -0.6, 1.9), (w + 0.4, -0.6, 1.9), (-w - 0.2, 0.7, -1.65), (w + 0.2, 0.7, -1.65), (-w - 0.2, 0.7, 1.65), (w + 0.2, 0.7, 1.65))], GOLD)
    return s


def great_blade():
    """The kingdom's mark at the tip of the prow, seen from every street of the lower town: a sword driven into the rock."""
    s = Shape()
    s.hull([(x, y, z) for x, z in ((-5.6, -4), (5.6, -4), (-3.6, 6), (3.6, 6)) for y in (-3, 1.6)] + [(x, 5.4, z) for x, z in ((-3, -1.8), (3, -1.8), (-2, 2.4), (2, 2.4))], ROCKS[1])
    for e in (-1, 1):  # two bevels to each side of a ridge, notched near the guard
        for f in (-1, 1):
            c = STEEL_[(e > 0) ^ (f > 0)]
            s.hull([(0, 4, 0), (0, 4, f * 1.0), (e * 3.6, 4, 0), (0, 38, 0), (0, 38, f * 1.3), (e * 4.6, 38, 0)], c)
            s.hull([(0, 37.9, 0), (0, 37.9, f * 1.3), (e * 4.6, 37.9, 0), (0, 47, 0), (0, 47, f * 1.4), (e * 3, 47, 0)], c)
        s.hull([(e * x, y, z) for x, y in ((3.9, 36), (4.4, 39), (7.4, 34)) for z in (-0.3, 0.3)], PALE)
        tube(s, [(0, 48.4, 0, 2.2), (e * 6, 48.6, 0, 1.9), (e * 11, 46.6, 0, 1.4), (e * 14, 42, 0, 0.9), (e * 14.4, 37.6, 0, 0.05)], GOLD, 7, 1, steps=3)
        for z in (-1.35, 1.35):
            box(s, sorted((e * 0.5, e * 0.95)), (9, 45), sorted((z * 0.6, z)), INDIGO)
    lathe(s, (0, 48, 0), [(1.6, 0), (1.35, 3), (1.6, 5), (1.3, 8), (1.6, 11), (2.4, 12.4), (1, 14)], lambda i, k: (INDIGO, GOLD, INDIGO, GOLD, GOLD, GOLD)[i], 8)
    for k in range(4):
        one = Shape()
        tube(one, [(0, 60.6, 1.6, 0.9), (0, 64, 3.1, 0.8), (0, 68, 2.7, 0.5), (0, 71, 1, 0.05)], GOLD, 6, 1, steps=2)
        s.add(one, yaw=90 * k + 45)
    return s


STEEL_ = (0xDDE3F2, 0x9DA6C6)


def keep_bridge():
    """Over the cut that parts the court from the keep: a slab in the grip of two claws. Runs along Z, y = 0 its middle."""
    s, long = Shape(), 16
    s.hull([(x, y, z) for x, y in ((-9.6, 0), (9.6, 0), (-8, -2.6), (8, -2.6)) for z in (-long / 2, long / 2)] + [(0, -7, 0)], DEEP)
    for k in range(4):
        z = -long / 2 + 4 * k
        box(s, (-9.4, 9.4), (-0.3, 0.12), (z + 0.08, z + 3.92), INDIGO if k % 2 else SLATE)
    for e in (-1, 1):
        box(s, sorted((e * 9.2, e * 10.4)), (-1.6, 1.6), (-long / 2, long / 2), GOLD)
        for f in (-1, 1):
            tube(s, [(e * 9.6, -12, f * 9.4, 0.4), (e * 11.4, -5, f * 8, 1.6), (e * 12, 2, f * 6, 1.5), (e * 11.4, 8, f * 3.4, 1.0), (e * 9.6, 12, f * 0.8, 0.06)], SLATE, 7, 1.2, steps=3)
    return s


# ---------------------------------------------------------------- the set
def main():
    kit, plaza = Set("city_wayhaven_tiers"), face(-hill.UP)
    kit.grade = th.inner  # castle and upper city share one scheme
    away = lambda d: face(hill.SIDE * d[0] + hill.UP * d[1])  # noqa: E731

    def put(mesh, p, turned, y, scale=1.0):
        kit.place(mesh, *hill.plan(p), turned, y=y, scale=scale)

    # The walls that hold up the second and third level.
    kinds = {}

    def piece(kind, long, make, **k):
        name = kinds.get((kind, long))
        if name is None:
            name = kinds[kind, long] = f"WT_{kind}_{sum(q == kind for q, _ in kinds) + 1}"
            kit.mesh(name, make(long), **k)
            if kind != "BREAST":
                kit.mesh(f"{name}_GLOW", rock_light(long), solid=False)
                kit.fit(name, f"{name}_GLOW")
        return name
    low, high = hill.GATE_LOW[0], hill.GATE_HIGH[0]
    a, b = np.array(hill.INNER_EDGE[8], float), np.array(hill.INNER_EDGE[9], float)  # the barracks' alley runs up under this one
    alley_way = (a - b) / np.hypot(*(a - b))
    alley_out = np.array([alley_way[1], -alley_way[0]])
    alley_top = b + alley_way * 109
    a, b = np.array(hill.ROYAL_EDGE[1], float), np.array(hill.ROYAL_EDGE[2], float)
    climb_way = (b - a) / np.hypot(*(b - a))
    climb_out = np.array([-climb_way[1], climb_way[0]])
    climb_top = a + climb_way * 80  # its first step stands clear of the smith's back wall
    for edge, walls, y, gaps in ((hill.INNER_EDGE, hill.INNER_WALLS, hill.INNER_Y, ((low, 18), (alley_top, 5.4), ((-52, -140), 5), ((60, -143), 5))),
                                 (hill.ROYAL_EDGE, hill.ROYAL_WALLS, hill.ROYAL_Y, ((high, 18), (climb_top, 6.5), ((-96, -23), 5)))):
        for k in walls:
            a, b = np.array(edge[k], float), np.array(edge[(k + 1) % len(edge)], float)
            way = (b - a) / np.hypot(*(b - a))
            out = np.array([way[1], -way[0]])
            if float(hill.within(edge, *(np.array([v]) for v in (a + b) / 2 + out))[0]) > 0:
                out = -out
            # Only what lies on the rock, and outside the prow.
            t = np.arange(0, np.hypot(*(b - a)) + 0.01, 0.5)
            q = a + way * t[:, None]
            clear = (np.hypot(*q.T) < hill.WALL - 3) & (np.abs(q[:, 0]) > np.interp(-q[:, 1], ALONG, HALF, left=99) - 1.5) | (np.hypot(*q.T) < hill.WALL - 3) & (q[:, 1] > -4)
            t = t[clear]
            if len(t) < 8:
                continue
            t0, t1 = t[0], t[-1]
            n = max(1, round((t1 - t0) / PIECE))
            long = round((t1 - t0) / n, 1)
            turned = away(out)
            stops = sorted((max(t0, c - w), min(t1, c + w)) for g, w in gaps for c, off in [((np.array(g) - a) @ way, abs((np.array(g) - a) @ out))] if off < 6 and t0 - w < c < t1 + w)
            left = 1 if hill.plan(way) @ (math.cos(math.radians(turned)), -math.sin(math.radians(turned))) < hill.plan((0, 0)) @ (math.cos(math.radians(turned)), -math.sin(math.radians(turned))) else 0
            for i in range(n):
                foot = t0 + (i + left) * long  # where this piece's tusk stands: it stays below the ground wherever people pass
                low_ = any(p - 1.8 < foot < r + 1.8 for p, r in stops)
                put(piece("LEDGE" if low_ else "ROCK", long, lambda v: rock_wall(v, LIFT, -2 if low_ else 11)), a + way * (t0 + (i + 0.5) * long), turned, y)
            at = t0
            for p, r in [*stops, (t1, t1)]:
                if p - at > 3:
                    m = max(1, round((p - at) / PIECE))
                    size = round((p - at) / m, 1)
                    for i in range(m):
                        put(piece("BREAST", size, lambda v: breast(Shape(), v)), a + way * (at + (i + 0.5) * size) - out * 0.4, turned, y)
                at = max(at, r)

    # The two gates, each at the head of its ramp.
    kit.mesh("WT_GATE", gate())
    kit.mesh("WT_GATE_GLOW", gate_light(), solid=False)
    kit.fit("WT_GATE", "WT_GATE_GLOW")
    for k, ((foot, head, half, y0, y1), (at, out)) in enumerate(((hill.RAMP_LOW, hill.GATE_LOW), (hill.RAMP_HIGH, hill.GATE_HIGH))):
        put("WT_GATE", at, away(out), y1)
        foot, head = np.array(foot), np.array(head)
        way, run = (head - foot) / np.hypot(*(head - foot)), float(np.hypot(*(head - foot)))
        turned = away(way)
        right = np.array([math.cos(math.radians(turned)), -math.sin(math.radians(turned))])
        outer = 1 if right @ (hill.SIDE * out[0] + hill.UP * out[1]) > 0 else -1
        name = f"WT_RAMP_{'AB'[k]}"
        kit.mesh(name, way_up(run, 27, half, y1 - y0, outer))
        put(name, foot, turned, y0)

    # The faster ways.
    kit.mesh("WT_GREAT_STAIR", great_stair())
    kit.mesh("WT_POSTERN", postern())
    kit.mesh("WT_ALLEY", alley(90, 7, 14))
    put("WT_ALLEY", np.array(hill.INNER_EDGE[9]) + alley_way * 12 + alley_out * 6.4, away(alley_way), hill.OUTER_Y)
    for k in range(3):
        kit.mesh(f"WT_STUB_{k + 1}", stub(k))
    for k in range(8):
        put(f"WT_STUB_{k % 3 + 1}", np.array(hill.ROYAL_EDGE[1]) + climb_way * (17 + 9 * k) + climb_out * 1.6, away(climb_out), hill.INNER_Y + 4.9 * (k + 1))

    # The prow.
    kit.mesh("WT_PROW", prow())
    kit.mesh("WT_BEAK", beak())
    for e, side in ((-1, "LEFT"), (1, "RIGHT")):
        for part in range(3):
            kit.mesh(f"WT_PROW_{side}_{part + 1}", prow_side(e, part))
    kit.mesh("WT_MOUTH", mouth())
    for k, (u, y) in enumerate(hill.TUNNELS):
        long = 2 * width(-u) - 1.2
        name = f"WT_TUNNEL_{'AB'[k]}"
        kit.mesh(name, tunnel(long))
        kit.mesh(f"{name}_GLOW", tunnel_light(long), solid=False)
        kit.fit(name, f"{name}_GLOW")
        put(name, (0, u), plaza + 90, y)
        for e in (-1, 1):
            lean = (width(-u + 10) - width(-u - 10)) / 20  # the wall slants, and the mouth lies flat against it
            put("WT_MOUTH", (e * (width(-u) + 0.3), u), away((e, lean)), y)
    kit.mesh("WT_COURT", court())
    kit.mesh("WT_COURT_EDGE", court_edge())
    for k in (0, 1):
        kit.mesh(f"WT_COVER_{k + 1}", cover_stone(k))
    for x, u, turned, k in ((-24, -26, 24, 1), (25, -40, -28, 1), (-20, -66, -40, 0), (22, -74, 35, 0), (0, -122, 90, 0)):
        put(f"WT_COVER_{k + 1}", (x, u), plaza + turned, TOP + 0.3)
    kit.mesh("WT_GREAT_BLADE", great_blade())
    kit.mesh("WT_BLADE_GLOW", crystal(1.7, 7), solid=False, effect="Glow")
    kit.fit("WT_GREAT_BLADE", "WT_BLADE_GLOW", (0, 66, 0))
    put("WT_GREAT_BLADE", (0, -224), plaza, TOP, 1.35)
    kit.mesh("WT_KEEP_BRIDGE", keep_bridge())
    put("WT_KEEP_BRIDGE", (0, 2.4), plaza, TOP + 0.3)
    for name in ("WT_GREAT_STAIR", "WT_POSTERN", "WT_PROW", "WT_BEAK", "WT_COURT", "WT_COURT_EDGE", *(f"WT_PROW_{side}_{part}" for side in ("LEFT", "RIGHT") for part in (1, 2, 3))):
        put(name, (0, 0), plaza, TOP)

    kit.mesh("WT_DRUM", drum(78))
    kit.mesh("WT_DRUM_GLOW", drum_light(78), solid=False)
    kit.fit("WT_DRUM", "WT_DRUM_GLOW")
    for kind, at, y, scale in hill.TOWERS:
        if kind == "DRUM":
            put("WT_DRUM", at, away(at), y, scale)
    kit.free(*kit.meshes)  # all of it stands at the height castle_hill.py gives
    kit.finish()


if __name__ == "__main__":
    main()
