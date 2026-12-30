"""What stands on the levels of Wayhaven's castle: the ten ward buildings, the training yard, the royal gardens, the paved way up, the
light lifts, the cover and tools of war on the first two levels, and the water and stairs of the chasm. The levels themselves, their
walls, gates and ramps are city_wayhaven_tiers.py.

Ward buildings share a few shells of wall; the roof, the sign over the door and what stands inside tell them apart.

Buildings face +Z. Local Y = 0 is the ground of the level they stand on. Where things stand comes from continent/castle_hill.py and
continent/wayhaven.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground
import castle_hill as hill
import fittings as fit
import townhouse as th
import water as running
from city_wayhaven import DARK, GOLD, INDIGO, STONE, VIOLET, crystal, face, hoop, horn, stair, tone
from town_wayhaven import lathe, shade, star

IVORY, TEAL, ROSE_RED, MOSS, WARM = 0xF3EDE0, 0x3E8C97, 0xA8567E, 0x4F7D63, 0xE8792E
LIGHT, GLASS = 0x2F7690, 0x36506A  # the glow of the place, and window glass with a little of it behind
GRAIN, CLOTH, STEEL, SOIL = 0xD9B65C, 0x8E7FD6, 0x9AA3BF, 0x4A3F5E
rng = np.random.default_rng(21)


# ---------------------------------------------------------------- shapes used throughout
def curve(radius, turn=0.0):
    """Points on a curved wall: x along it from the middle, y up, q outwards from its middle line."""
    def at(x, y, q):
        a = math.radians(turn) + x / radius
        return (math.sin(a) * (radius + q), y, math.cos(a) * (radius + q) - radius)
    return at


def slab(s, at, x, y, q, color, lean=(0, 0)):
    """A block on such a wall; lean moves its upper edges outwards."""
    return s.hull([at(a, h, b + (lean[i] if k else 0)) for a in x for k, h in enumerate(y) for i, b in enumerate(q)], color)


def flat(x, y, q):
    return (x, y, q)


def lancet(s, at, x, half, low, spring, tip, q, color):
    """A tall pointed panel."""
    return s.hull([at(x + a, h, b) for a, h in ((-half, low), (half, low), (half, spring), (-half, spring), (0, tip)) for b in q], color)


def frame(s, at, x, half, low, spring, tip, wide, q, color, sill=GOLD):
    """The border of a lancet, open in the middle."""
    k = wide * (1 + (tip - spring) / (2 * half) * 0.6)
    for side in (-1, 1):
        slab(s, at, sorted((x + side * half, x + side * (half + wide))), (low, spring), q, color)
        s.hull([at(x + side * a, h, b) for a, h in ((half, spring), (half + wide, spring), (0, tip), (0, tip + k)) for b in q], color)
    return slab(s, at, (x - half - wide * 1.5, x + half + wide * 1.5), (low - wide, low), (q[0], q[1] + (0.35 if q[1] > q[0] else -0.35)), sill)


def quad(s, pts, outward, color):
    a, b, c = (np.array(p, float) for p in pts[:3])
    s.poly(pts, [(0, 1, 2, 3) if np.cross(b - a, c - a) @ np.array(outward, float) > 0 else (3, 2, 1, 0)], color)


def shell(s, rings, color, z=0.0, cut=6.0):
    """Closed solid of rectangles from bottom to top: (half width, half depth, y). color(band) or one colour. Long sides are
    split about every `cut` studs, so a roof shows its plates."""
    pick = color if callable(color) else lambda i: color
    for i, ((w0, d0, y0), (w1, d1, y1)) in enumerate(zip(rings, rings[1:])):
        for nx, nz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = max(1, round(2 * (d0 if nx else w0) / cut)) if cut else 1
            up = (w0 + d0 - w1 - d1) * 0.5
            for k in range(n):
                t = (2 * k / n - 1, 2 * (k + 1) / n - 1)
                pts = [((nx * w, y, z + e * d) if nx else (e * w, y, z + nz * d)) for w, d, y, ends in ((w0, d0, y0, t), (w1, d1, y1, t[::-1])) for e in ends]
                quad(s, pts, (nx * abs(y1 - y0), up, nz * abs(y1 - y0)), pick(i))
    for (w, d, y), up in ((rings[0], -1), (rings[-1], 1)):
        quad(s, [(-w, y, z - d), (w, y, z - d), (w, y, z + d), (-w, y, z + d)], (0, up, 0), pick(0 if up < 0 else len(rings) - 2))
    return s


def tube(s, points, color, sides=6):
    """A bent stem: (x, y, z, radius) from foot to tip."""
    for k, (a, b) in enumerate(zip(points, points[1:])):
        ring = [2 * math.pi * i / sides for i in range(sides)]
        s.hull([(p[0] + math.cos(t) * p[3], p[1], p[2] + math.sin(t) * p[3]) for p in (a, b) for t in ring], color if isinstance(color, int) else color[k % len(color)])
    return s


def prism(s, outline, y, color, grow=(0, 0)):
    """A convex plan drawn up from y[0] to y[1], pushed out by grow at each end."""
    mid = np.mean(outline, 0)
    pts = []
    for h, g in zip(y, grow):
        for p in outline:
            d = np.array(p) - mid
            q = np.array(p) + d / np.hypot(*d) * g
            pts.append((q[0], h, q[1]))
    return s.hull(pts, color)


# ---------------------------------------------------------------- the inner wall
def breast(s, a, b, low, high=3.7):
    """A breast wall between two points (x, z), with leaning blades of indigo in its face."""
    a, b = np.array(a, float), np.array(b, float)
    run, one = float(np.hypot(*(b - a))), Shape()
    one.box((0, high / 2 - 0.6, 0), (run + 0.4, high + 1.2, 1.5), IVORY)
    one.box((0, high + 0.35, 0), (run + 0.9, 0.7, 2.3), GOLD)
    n = max(1, round(run / 4.2))
    for k in range(n):
        x = (k + 0.5) * run / n - run / 2
        for z in (-1, 1):
            one.hull([(x + e, y, z * d) for e, y in ((-1.2, 0.5), (0.9, 0.5), (1.4, high - 0.5), (-0.7, high - 0.5)) for d in (0.6, 0.95)], INDIGO if k % 2 else VIOLET)
    m = (a + b) / 2
    return s.add(one, (m[0], low, m[1]), math.degrees(math.atan2(-(b - a)[1], (b - a)[0])))


FRONT, BACK, HIGH, THICK, FLOOR, JAMB = 13.0, -10.0, 18.0, 2.4, 0.9, 16.4
EAVE = 1.2  # how far a roof passes its end walls: little, for the rows stand on a curve and lean together in front


def panel(long, royal, windows):
    """A straight wall, its outer face at z = 0 looking +Z, its room behind. Returns the wall and the light in its windows."""
    s, light, e = Shape(), Shape(), long / 2
    stone_, pale = (th.STONE_PALE, 0xE4DEEA) if royal else (0xA39DB4, 0xC9C3D6)
    s.box((0, HIGH / 2 - 1, -THICK / 2), (long, HIGH + 2, THICK), shade(stone_, 0.9))
    holes = [(x - 1.95, x + 1.95, 5.3, 14.2) for x in windows]
    th.stones(s, (-e, e), (-2, 2.6), 0.35, 0x6B6580, 1.5, 3.4)  # plinth
    s.box((0, 0.3, 0.1), (long, 4.6, 0.5), 0x6B6580)
    th.course(s, -e, e, 2.6, 0.6, 0.3, 0.45, pale, 3.2, gold=GOLD if royal else None)
    if royal:  # pale plaster between bands, with an inlaid star
        th.plaster(s, (-e, e), (3.2, 15.2), 0.03, 0xDDD6E4, 3)
        cuts = sorted([-e + 0.8, e - 0.8, *(w + k * 3.2 for w in windows for k in (-1, 1))])
        for a, b in zip(cuts[::2], cuts[1::2]):
            if b - a > 3:
                s.add(star(1.5, (GOLD, shade(GOLD, 0.8)), 8, 0.42, 0.2, flat=False), ((a + b) / 2, 9.4, 0.12))
                th.tablet(s, [((a + b) / 2 + math.sin(q) * 2.0, 9.4 + math.cos(q) * 2.0) for q in np.arange(16)[::-1] * math.pi / 8], 0.03, 0.12, 0x5A4A8A, 0.05)
    else:
        th.stones(s, (-e, e), (3.2, 15.2), 0, stone_, 1.5, 3.0, holes=holes, mossy=th.MOSS)
    th.course(s, -e, e, 15.2, 0.9, 0, 0.6, pale, 3.0, gold=GOLD)
    th.course(s, -e, e, 16.1, 1.9, 0, 0.35, stone_, 3.4)
    for x in windows:
        for back in (0, 1):  # both faces of the wall
            one, lit = Shape(), Shape()
            sill, high = (7.0, 4.0) if back else (5.6, 5.2)
            th.surround(one, 0, sill, 3.4, high, 2.6, 0, pale, GOLD if royal else pale, 0.7, 0.5, course_=1.2)
            th.glass(lit, 0, sill, 3.4, high, 2.6, 0.18, GLASS, (3, 4))
            th.bars(one, 0, sill, 3.4, high, 2.6, 0.2, 0x3A3F52, (3, 4))
            th.slip(one, -2.4, 2.4, sill - 0.45, sill, 0, 0.8, pale, 0.08)
            fit.put(s, one, (x, 0, -THICK if back else 0), 180 * back), fit.put(light, lit, (x, 0, -THICK if back else 0), 180 * back)
    # Inside: panelling to the height of a rail, plaster over it, a cornice.
    one = Shape()
    n = max(2, round(long / 2.6))
    th.slip(one, -e, e, FLOOR, FLOOR + 5.0, 0, 0.14, fit.OAK_DARK, 0.04)
    for k in range(n):
        a, b = -e + long * k / n, -e + long * (k + 1) / n
        th.slip(one, a + 0.22, b - 0.22, FLOOR + 0.9, FLOOR + 4.5, 0.12, 0.14, fit.tone(0x6B4A3E if not royal else 0x5A466E, 0.05), 0.08)
    th.slip(one, -e, e, FLOOR, FLOOR + 0.6, 0.1, 0.24, fit.OAK_DARK, 0.05), th.slip(one, -e, e, FLOOR + 4.8, FLOOR + 5.2, 0.1, 0.34, fit.OAK, 0.06)
    th.plaster(one, (-e, e), (FLOOR + 5.2, 15.9), 0.02, 0xD6CCC4 if not royal else 0xDCD3E0, 3)
    th.course(one, -e, e, 15.9, 1.0, 0, 0.6, pale, 4.0, gold=GOLD if royal else None)
    m = max(2, round(long / 5.2))
    for k in range(1, m):  # slim posts between the windows
        x = -e + long * k / m
        if all(abs(-x - w) > 3 for w in windows):
            th.slip(one, x - 0.4, x + 0.4, FLOOR + 5.2, 15.9, 0, 0.45, fit.OAK_DARK if not royal else pale, 0.08), th.slip(one, x - 0.7, x + 0.7, 14.9, 15.9, 0, 0.7, GOLD, 0.1)
    return fit.put(s, one, (0, 0, -THICK), 180), light


def post(s, x, z, royal):
    """A corner of a building: round, banded, with a cap that lifts to a point."""
    rings = [(1.95, -2), (1.95, 2.55), (1.65, 3.5), (1.5, 14.6), (1.9, 16), (1.9, 17.9), (1.2, 18.3)]
    return lathe(s, (x, 0, z), rings, lambda i, k: (DARK, GOLD, IVORY if royal else shade(STONE, 1.1), IVORY, GOLD, GOLD)[i], 10)


def walls(wide, royal):
    """Back and both sides of a building; its front stays open for two jambs and the way in between them."""
    s, light, long = Shape(), Shape(), FRONT - THICK - BACK
    for yaw, at, size, windows in ((180, (0, 0, BACK), wide - 2 * THICK, [k * 9.6 for k in ((-2, -1, 1, 2) if wide > 50 else (-1.5, 1.5))]),
                                   (90, (wide / 2, 0, BACK + long / 2), long, (-4.6, 4.6)), (-90, (-wide / 2, 0, BACK + long / 2), long, (-4.6, 4.6))):
        a, b = panel(size, royal, windows)
        s.add(a, at, yaw)
        light.add(b, at, yaw)
    for side in (-1, 1):
        post(s, side * (wide / 2 - 1.1), BACK + 1.1, royal)
    # What the roof rests on: a plain stone band all round.
    for x, z, w, d in ((0, BACK + 1.2, wide - 3, 0.8), (0, FRONT - 1.2, wide - 3, 0.8), (wide / 2 - 1.2, 1.5, 0.8, 20), (1.2 - wide / 2, 1.5, 0.8, 20)):
        s.box((x, HIGH + 0.75, z), (w, 0.8, d), shade(STONE, 0.9))
    for side in (-1, 1):
        _, b = panel(JAMB, royal, (0,))
        light.add(b, (side * (wide / 2 - JAMB / 2), 0, FRONT))
    return s, light


def jamb(royal):
    """The wall beside a doorway, the same from left and right."""
    s, _ = panel(JAMB - 1.2, royal, (0,))
    for side in (-1, 1):
        post(s, side * (JAMB / 2 - 1.5), -THICK / 2 + 0.1, royal)
    return s


def door_wide(wide):
    return wide - 2 * JAMB


# ---------------------------------------------------------------- roofs. Each says what the building is for.
def cover(wide, trim=IVORY):
    """Ceiling, eaves and the beam over the doorway. The rest of the roof goes on top, from y = 22."""
    s, w, d, z, door = Shape(), wide / 2, (FRONT - BACK) / 2, (FRONT + BACK) / 2, door_wide(wide)
    shell(s, [(w - 0.6, d - 0.6, HIGH + 1.5), (w + 0.6, d + 0.6, HIGH + 2), (w + EAVE - 0.3, d + 2.8, HIGH + 3), (w + EAVE, d + 3.2, HIGH + 3.1), (w + EAVE, d + 3.2, HIGH + 4)],
          lambda i: (trim, trim, DARK, GOLD)[i], z, 0)
    shell(s, [(w - 3, d - 3, HIGH + 1.2), (w - 3, d - 3, HIGH + 1.6)], shade(INDIGO, 0.85), z, 0)
    for k in range(-2, 3):
        s.box((k * wide / 5.6, HIGH + 0.75, z), (1.3, 1.1, 2 * d - 5.4), trim)
    s.box((0, HIGH - 1.4, FRONT - THICK / 2), (door + 0.2, 6, THICK - 0.5), trim)
    s.box((0, HIGH - 4.1, FRONT - THICK / 2), (door + 0.1, 0.8, THICK + 0.3), GOLD)
    for side in (-1, 1):  # brackets into the posts
        s.hull([(side * a, y, FRONT - THICK / 2 + b) for a, y in ((door / 2, HIGH - 4.4), (door / 2 - 2.6, HIGH - 4.4), (door / 2, HIGH - 5.8)) for b in (-0.6, 0.6)], GOLD)
    return s


def sweep(s, wide, steps, colors):
    """A tiled roof: (in from the ends, in from the front, y) for each bend of it, from the eaves up."""
    w, d, z = wide / 2 + EAVE - 0.6, (FRONT - BACK) / 2 + 2.6, (FRONT + BACK) / 2
    shell(s, [(w - a - 0.1, d - b - 0.1, y - 0.12) for a, b, y in steps], shade(colors[0], 0.7), z, 0)
    rows = [(w - a, d - b, y) for a, b, y in steps]
    for (w0, d0, y0), (w1, d1, y1) in zip(rows, rows[1:]):
        for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # left and right as seen from outside
            at = lambda a, b, y, e, sx=sx, sz=sz: (sx * a + sz * e * a, y, z + sz * b - sx * e * b)  # noqa: E731
            th.slope(s, None, at(w0, d0, y0, -1), at(w0, d0, y0, 1), at(w1, d1, y1, -1), at(w1, d1, y1, 1), (*colors, shade(colors[0], 1.1)), 0.0, 1.8, 2.2)
    for a in (-1, 1):
        for b in (-1, 1):
            fit.bar(s, [(a * w_, y + 0.2, z + b * d_) for w_, d_, y in rows], 0.36, GOLD, 6)
    return s


def corner_horns(s, wide, color=GOLD, high=7, reach=1.0):
    for a, b, yaw in ((1, 1, 45), (1, -1, 135), (-1, -1, 225), (-1, 1, 315)):
        one = Shape()
        horn(one, 0, [(-0.6, 0.4, 4), (high * 0.3, 1.6 * reach, 2.4), (high * 0.7, 2.4 * reach, 1.4), (high, 1.8 * reach, 0.3)], 2.2, color, radius=0, turn=0)
        s.add(one, (a * (wide / 2 + EAVE - 0.6), HIGH + 3.6, (FRONT + BACK) / 2 + b * 14.1), yaw)


def crest(s, r=4.6, y=24.4, color=INDIGO):
    """The plate over the door that carries a building's sign. Returns where the sign goes."""
    z = FRONT + 3.7
    s.hull([(a, h, z + b) for a, h in ((-r * 0.7, y - r), (r * 0.7, y - r), (-r, y + r * 0.3), (r, y + r * 0.3), (0, y + r * 1.25), (0, y - r * 1.4)) for b in (-1.2, 0)], color)
    s.hull([(a * 1.18, y + (h - y) * 1.18, z + b) for a, h in ((-r * 0.7, y - r), (r * 0.7, y - r), (-r, y + r * 0.3), (r, y + r * 0.3), (0, y + r * 1.25), (0, y - r * 1.4)) for b in (-1.6, -0.6)], GOLD)
    s.box((0, y - r * 0.2, z - 2.6), (r, r * 1.4, 3.6), IVORY)
    return np.array((0, y, z))


def fin(s, x, z, y, long, high, color, tip=GOLD, wide=1.3, lean=0.5):
    """A blade that stands along a ridge, swept back."""
    s.hull([(x + a, y + h, z + b) for a in (-wide / 2, wide / 2) for h, b in ((0, long / 2), (0, -long / 2), (high * 0.7, -long * 0.2 - lean * high * 0.4), (high * 0.7, long * 0.1 - lean * high * 0.4))], color)
    s.hull([(x + a, y + h, z + b) for a in (-wide / 2, wide / 2) for h, b in ((high * 0.7, -long * 0.2 - lean * high * 0.4), (high * 0.7, long * 0.1 - lean * high * 0.4))] + [(x, y + high, z - lean * high)], tip)


def sword(s, at, size, color=STEEL, down=False):
    """Stands in the XY plane, its hilt at the bottom."""
    k, f = size / 10, -1 if down else 1
    p = lambda x, y, z: (at[0] + x * k, at[1] + y * k * f, at[2] + z * k)  # noqa: E731
    s.hull([p(x, y, z) for x, y, z in ((-0.55, 2.4, 0), (0.55, 2.4, 0), (0, 2.4, 0.22), (0, 2.4, -0.22), (-0.5, 8.6, 0), (0.5, 8.6, 0), (0, 8.6, 0.2), (0, 8.6, -0.2), (0, 10, 0))], color)
    s.hull([p(x, y, z) for x, y in ((-1.7, 2.7), (1.7, 2.7), (-1.2, 2), (1.2, 2)) for z in (-0.3, 0.3)], GOLD)
    s.hull([p(x, y, z) for x in (-0.25, 0.25) for y in (0.5, 2) for z in (-0.25, 0.25)], INDIGO)
    return s.hull([p(x, y, z) for x, y, z in ((-0.5, 0.3, 0), (0.5, 0.3, 0), (0, 0.75, 0), (0, -0.2, 0), (0, 0.3, 0.4), (0, 0.3, -0.4))], GOLD)


def shield(s, at, r, color=INDIGO):
    for grow, z, c in ((1, (0, 0.18), GOLD), (0.84, (0.05, 0.32), color)):
        s.hull([(at[0] + x * r * grow, at[1] + y * r * grow, at[2] + q * r) for x, y in ((-0.8, 0.8), (0.8, 0.8), (0, 1), (-0.8, -0.1), (0.8, -0.1), (0, -1.2)) for q in z], c)
    return s.add(star(r * 0.5, (GOLD, IVORY), 4, 0.34, r * 0.12, flat=False), (at[0], at[1] + r * 0.12, at[2] + r * 0.3))


def barracks_roof():
    """A long helmet: low plates and a row of five blades along its ridge."""
    s = cover(52)
    sweep(s, 52, [(-0.6, -0.6, 22), (0.6, 2.4, 23.4), (1.4, 5.4, 26.2), (2.8, 9, 30), (4.6, 12, 32.6)], (INDIGO, shade(INDIGO, 1.12)))
    s.box((0, 33, 1.5), (47, 1.2, 4), GOLD)
    for k in range(5):
        fin(s, (k - 2) * 9.6, 3, 33.4, 9, 10.5 - abs(k - 2) * 1.8, IVORY, wide=1.7)
    corner_horns(s, 52, reach=0)
    p = crest(s)
    for side in (-1, 1):  # crossed spears behind a shield
        s.beam(p + (side * 5.4, -5.6, 0.5), p + (-side * 5.4, 6.4, 0.5), 0.6, IVORY)
        s.hull([p + (-side * 5.4 + a, 6.4 + b, c) for a, b, c in ((-0.9, 0, 0.5), (0.9, 0, 0.5), (0, 0.6, 0.1), (0, 0.6, 1), (-side * 1.6, 3.6, 0.5))], GOLD)
        shield(s, (side * 17, 25.6, 16.4), 2.6, VIOLET)
        s.box((side * 17, 25.4, 15.4), (1.4, 2.4, 2.6), IVORY)
    shield(s, p + (0, 0.2, 0.9), 3.4)
    return s


def hall_roof():
    """Steep and high, with the wardens' star on a mast of light over it and a turret at each end."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2, 2.6, 24.2), (3.6, 5.6, 28.6), (6, 8.6, 34.4), (9.4, 12.2, 40.6)], (shade(TEAL, 0.82), shade(TEAL, 0.94)))
    s.box((0, 41, 1.5), (30, 1.4, 3), GOLD)
    for side in (-1, 1):
        lathe(s, (side * 19.6, 0, 1.5), [(3.4, 20), (3.4, 31), (4.4, 32.4), (4.4, 33.4), (3.2, 36), (1.6, 42), (0.05, 50)], lambda i, k: (IVORY, IVORY, GOLD, TEAL, TEAL, GOLD)[i], 8)
        for z in (4.6, -1.6):
            lancet(s, flat, side * 19.6, 0.9, 25, 28.6, 30.4, (1.5 + (z - 1.5) - 0.3, 1.5 + (z - 1.5) + 0.3), GOLD)
    corner_horns(s, 46, reach=0)
    p = crest(s, 5, 24.6, shade(TEAL, 0.7))
    s.add(star(5.6, (GOLD, IVORY), 8, 0.4, 0.9, flat=False), p)
    s.add(star(2.7, (VIOLET, INDIGO), 4, 0.4, 0.8, 45, flat=False), p + (0, 0, 0.7))
    s.hull([(x, y, 1.5 + z) for x, y, z in ((-1.4, 41.6, 0), (1.4, 41.6, 0), (0, 41.6, 1.4), (0, 41.6, -1.4), (0, 51, 0))], IVORY)
    return s


def armoury_roof():
    """Overlapping plates like a gauntlet, and one great sword driven down through them."""
    s = cover(46)
    for k in range(5):
        x, wide = -18.4 + k * 9.2, 5.9
        rows = [(15.2, 22), (15.6, 24.4), (13, 29.4 + (k == 2) * 1.5), (7, 33.4 + (k == 2) * 2), (0, 34.6 + (k == 2) * 2)]
        rows = [(a, y + 0.25 * (k % 2)) for a, y in rows]  # every other plate rides over its neighbours
        for (a, y0), (b, y1) in zip(rows, rows[1:]):
            for side in (-1, 1):
                s.hull([(x + e * wide * (0.8 if e * (k - 2) > 0 else 1), y, 1.5 + side * q) for e in (-1, 1) for q, y in ((a, y0), (b, y1), (max(a - 1.6, 0), y0), (max(b - 1.6, 0), y1 - 1.5))], tone(STEEL if k % 2 else shade(INDIGO, 1.1), 0.05))
        s.hull([(x + 4.6 + e, y, 1.5 + z) for e in (-0.5, 0.5) for y, z in ((25, 15.6), (25, -15.6), (31, 12.6), (31, -12.6), (36, 5), (36, -5))], GOLD) if k < 4 else None
    corner_horns(s, 46, IVORY)
    sword(s, (0, 67, 1.5), 32, STEEL, down=True)
    p = crest(s)
    shield(s, p + (0, 0.3, 0.3), 4.6, VIOLET)
    for side in (-1, 1):
        sword(s, p + (side * 6.6, -5, -1.9), 12)
    return s


def smith_roof():
    """Two horns hold a chimney over the forge; its ember hangs between them."""
    s = cover(46)
    red = 0x6B3F63
    sweep(s, 46, [(-0.6, -0.6, 22), (3, 2.2, 23.6), (7, 5, 26.6), (12, 8, 31)], (shade(DARK, 0.9), red))
    s.box((0, 31.5, 0.5), (27, 1.2, 11), GOLD)
    lathe(s, (0, 0, -1), [(6.6, 30), (5.4, 35), (5, 40), (6.4, 43), (6.4, 44.4), (4, 45)], lambda i, k: (STONE, tone(STONE, 0.08), IVORY, GOLD, DARK)[i], 8)
    for side in (-1, 1):
        one = Shape()
        horn(one, 0, [(30, 9.6, 6), (40, 10.8, 5), (50, 10.2, 3.6), (58, 7.2, 2.2), (64, 3, 0.5)], 5, IVORY, radius=0, turn=0)
        s.add(one, (0, 0, -1), side * 90)
    corner_horns(s, 46, shade(WARM, 0.8))
    p = crest(s, 4.6, 24.4, 0x4E3A5C)
    s.hull([p + (x, y, z) for x, y in ((-4.2, 0.2), (3, 0.2), (3, -1.2), (1.6, -2), (-1.8, -1.6)) for z in (0.1, 1.5)], STEEL)  # anvil
    s.hull([p + (x, y, z) for x, y in ((-1.2, -1.6), (1.6, -1.6), (2.4, -3.8), (-2, -3.8)) for z in (0.1, 1.3)], STEEL)
    s.beam(p + (4.6, 1.2, 0.8), p + (-1.6, 4.9, 0.8), 0.8, GOLD)  # hammer
    s.beam(p + (-2.9, 2.9, 0.8), p + (-0.6, 6.8, 0.8), 2.4, IVORY)
    return s


def skiff_roof():
    """An upturned hull with two sails of plate, for the skiffs and mounts."""
    s = cover(56)
    line = [(np.interp(q, (0, 1, 2, 3), (22, 25, 29, 32.5)), np.interp(q, (0, 1, 2, 3), (0, 1.6, 5.2, 11))) for q in np.linspace(0, 3, 10)]
    for i, ((y0, a), (y1, b)) in enumerate(zip(line, line[1:])):  # nine strakes of planks
        for k in range(7):
            x0, x1 = np.clip((-30.4 + (k - 0.5 * (i % 2)) * 60.8 / 6 + 0.06, -30.4 + (k + 1 - 0.5 * (i % 2)) * 60.8 / 6 - 0.06), -30.4, 30.4)
            if x1 - x0 < 0.5:
                continue
            a_ = a - 0.35  # each laps over the one below
            for side in (-1, 1):
                t = lambda x: 1 - 0.3 * (x / 31) ** 2  # noqa: E731  narrower towards bow and stern
                s.hull([(x, y, 1.5 + side * q * t(x)) for x in (x0, x1) for y, q in ((y0, 14 - a_), (y1, 14 - b), (y0, 13 - a), (y1, 13 - b))], tone((MOSS, shade(MOSS, 1.12), shade(TEAL, 0.9))[i // 3], 0.09))
    s.hull([(x, y, 1.5 + z) for x, k in ((-30.2, 0.7), (0, 0.98), (30.2, 0.7)) for y, z in ((22, 13.2 * k), (22, -13.2 * k), (25, 11.6 * k), (25, -11.6 * k), (29, 8 * k), (29, -8 * k), (32.4, 2.4 * k), (32.4, -2.4 * k))], shade(MOSS, 0.7))
    s.hull([(x, y, 1.5 + z) for x, y, z in ((-27, 32.4, 1), (27, 32.4, 1), (-27, 32.4, -1), (27, 32.4, -1), (-33, 36, 0), (33, 36, 0), (-20, 34, 0), (20, 34, 0))], GOLD)
    for x, high in ((-11, 17), (9, 21)):
        for k in range(3):
            y0, y1 = 33 + high * k / 3, 33 + high * (k + 1) / 3
            w0, w1 = 9 * (1 - k / 3.6), 9 * (1 - (k + 1) / 3.6)
            s.hull([(x + a, y, 1.5 + z) for y, w, o in ((y0, w0, k * k * 0.8), (y1, w1, (k + 1) ** 2 * 0.8)) for a, z in ((o, -0.4), (o, 0.4), (o + w, -0.3), (o + w, 0.3))], (IVORY, shade(IVORY, 0.92), GOLD)[k])
        s.beam((x - 0.4, 32, 1.5), (x + 7.4, 34 + high, 1.5), 1, GOLD, 6)
    p = crest(s, 4.6, 24.4, shade(TEAL, 0.7))
    for side in (-1, 1):  # a pair of wings
        for k in range(4):
            s.hull([p + (side * x, y, z) for x, y in ((0.4, -1.8 + k * 0.9), (0.4, -0.6 + k * 0.9), (5.4 + k * 1.1, 0.4 + k * 1.9), (4.2 + k * 1.1, -0.9 + k * 1.7)) for z in (0.1 + k * 0.16, 0.6 + k * 0.16)], IVORY if k % 2 else GOLD)
    s.add(crystal(1.2, 6), p + (0, 0, 0.8))
    return s


def crate(s, at, size, yaw=0, color=IVORY):
    """The strong-box on the storehouse's roof: gold corners and a band of colour."""
    s.box((at[0], at[1] + size / 2, at[2]), (size * 0.92, size * 0.92, size * 0.92), color, yaw)
    for h in (0.09, 0.91):
        s.box((at[0], at[1] + size * h, at[2]), (size, size * 0.18, size), GOLD if h > 0.5 else DARK, yaw)
    return s.box((at[0], at[1] + size / 2, at[2]), (size * 0.98, size * 0.2, size * 0.98), INDIGO, yaw)


def store_roof():
    """Stepped like stacked chests, with loads hanging in a ring of gold over it."""
    s = cover(46)
    for k, (a, b, y0, y1) in enumerate(((0, 0, 22, 26.4), (7, 3.6, 26.4, 30.6), (14, 7, 30.6, 34.6))):
        w, d = 25 - a, 13.6 - b
        shell(s, [(w, d, y0), (w - 0.5, d - 0.5, y1 - 1), (w + 0.5, d + 0.5, y1 - 1), (w + 0.5, d + 0.5, y1)], lambda i, k=k: tone((VIOLET, INDIGO, VIOLET)[k], 0.05) if i == 0 else GOLD, 1.5, 0)
        for x in np.arange(-w + 4, w - 3, 6.2):
            for side in (-1, 1):
                s.box((x, (y0 + y1) / 2 - 0.4, 1.5 + side * d), (1.5, y1 - y0 - 1, 1), IVORY)
    s.add(hoop(9, 1.1, 8), (0, 41.5, 1.5))
    for x, y, z, r, yaw, c in ((-2.6, 41.4, 0, 5, 12, IVORY), (3, 42.4, 3, 4.4, 40, CLOTH), (0.6, 46.4, 1, 3.8, 65, STONE)):
        crate(s, (x, y - r / 2, z), r, yaw, c)
    p = crest(s)
    crate(s, p + (0, -3.2, 0.6), 5.6, 45, IVORY)
    return s


def granary_roof():
    """Three great jars of grain under pointed lids."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2.4, 3, 23.6), (4.4, 6.4, 26)], (shade(GRAIN, 0.72), GOLD))
    for x, k in ((-14, 0.88), (0, 1.12), (14, 0.88)):
        rings = [(5, 0), (6.6, 3), (6.8, 6.4), (5.4, 10), (5.4, 10.8), (7, 11.2), (7.2, 12), (4.4, 15), (1.8, 19), (0.05, 25)]
        lathe(s, (x, 25.4, 1.5), [(a * k, b * k) for a, b in rings], lambda i, j: (IVORY, tone(IVORY, 0.04) if j % 2 else tone(GRAIN, 0.05), IVORY, GOLD, DARK, GOLD, shade(ROSE_RED, 0.8), shade(ROSE_RED, 0.92), GOLD)[i], 20)
    corner_horns(s, 46)
    p = crest(s, 4.6, 24.4, shade(MOSS, 0.75))
    for x, high in ((-2.2, 4.4), (0, 6), (2.2, 4.4)):  # ears of corn
        s.beam(p + (x * 0.25, -5, 0.5), p + (x, high - 3, 0.7), 0.45, GOLD)
        for j in range(4):
            for side in (-1, 1):
                q = p + (x + side * 0.55, high - 3.4 + j * 1.25, 0.8)
                s.hull([q + np.array(v) for v in ((-0.4, 0, 0), (0.4, 0, 0), (0, 0.2, 0.5), (0, 0.2, -0.4), (side * 0.6, 1.5, 0))], GRAIN)
    return s


def royal_roof():
    """Two swept domes under a crown."""
    s = cover(52)
    sweep(s, 52, [(-0.6, -0.6, 22), (1.6, 2.2, 23.8), (3.4, 4.6, 26.6)], (INDIGO, VIOLET))
    for x, k in ((-14.5, 0.86), (14.5, 0.86), (0, 1.2)):
        rings = [(9, 0), (9.4, 1), (9.6, 4), (8.4, 7.4), (5.4, 10.6), (2.4, 13.6), (0.9, 18), (0.05, 24)]
        lathe(s, (x, 26, 1.5), [(a * k, b * k) for a, b in rings], lambda i, j: GOLD if i in (0, 5, 6) else tone(shade((INDIGO, VIOLET)[(j // 2 + (x == 0)) % 2], 1 + 0.03 * i), 0.04), 24)
    corner_horns(s, 52)
    p = crest(s, 5, 25)
    s.hull([p + (x, y, z) for x, y in ((-4, -2.6), (4, -2.6), (4.4, -0.8), (-4.4, -0.8)) for z in (0.1, 1.3)], GOLD)
    for k in range(-2, 3):
        s.hull([p + (k * 2 + x, y, z) for x, y in ((-1, -0.9), (1, -0.9), (k * 0.25, 4.8 - abs(k) * 0.4 - (k % 2) * 1.4)) for z in (0.2, 1.1)], GOLD if k % 2 else shade(GOLD, 1.08))
    s.add(crystal(0.9, 2.6), p + (0, -1.7, 1.6))
    return s


def guest_roof():
    """Three gables in a row, one for each guest, and a crescent moon."""
    s = cover(46)
    sweep(s, 46, [(-0.6, -0.6, 22), (2, 4, 25), (3, 9, 31), (4, 13, 35.4)], (shade(ROSE_RED, 0.86), ROSE_RED))
    s.box((0, 35.8, 1.5), (41, 1, 2), GOLD)
    for x in (-15.6, 0, 15.6):
        z = 15.4 if x else 10
        for side in (-1, 1):
            s.hull([(x + side * a, y, q) for a, y in ((0, 33.4), (0, 32), (5.4, 23.6), (5.4, 22.6)) for q in (z + 0.9, 0)], shade(ROSE_RED, 0.95 if side > 0 else 1.05))
        s.hull([(x + a, y, q) for a, y in ((-4.6, 22), (4.6, 22), (0, 31.4)) for q in (z, 2)], IVORY)
        lancet(s, flat, x, 1.3, 23.4, 26, 28.4, (z - 0.4, z + 0.3), INDIGO)
        s.hull([(x + a, y, z + 0.9 + b) for a, y in ((-0.7, 33), (0.7, 33), (0, 37.6)) for b in (-0.8, 0.4)], GOLD)
    p = crest(s, 4.4, 25, shade(ROSE_RED, 0.7))
    for k in range(7):  # the moon
        t = [math.radians(-120 + 40 * (k + j)) + math.pi for j in (0, 1)]
        w = [1.7 * math.sin(math.pi * (k + j) / 7) + 0.12 for j in (0, 1)]
        s.hull([p + (math.cos(a) * (3.4 - o * b * 1.0) + 0.6, math.sin(a) * (3.4 - o * b) + 0.2, z) for a, b in zip(t, w) for o in (0, 1.4) for z in (0.1, 1.1)], GOLD)
    s.add(star(1.5, (IVORY, GOLD), 4, 0.35, 0.7, flat=False), p + (1.2, 0.4, 0.1))
    return s


# ---------------------------------------------------------------- floors and what stands on them
def base(wide, dark=STONE, pale=IVORY):
    """Footing, step and floor."""
    s, w, d, z = Shape(), wide / 2, (FRONT - BACK) / 2, (FRONT + BACK) / 2
    shell(s, [(w + 0.9, d + 1.8, -9), (w + 0.9, d + 1.6, -0.6), (w + 0.7, d + 1.2, 0.2), (w + 0.7, d + 1.2, 0.5)], lambda i: DARK if i < 2 else GOLD, z, 0)
    s.box((0, 0.05, z), (wide - 0.6, 1.3, 2 * d - 0.6), shade(DARK, 0.9))
    door = door_wide(wide)
    s.box((0, -1.8, FRONT + 3), (door + 9, 4.5, 6.4), dark).box((0, -1.42, FRONT + 6.2), (door + 9.4, 3.9, 0.8), GOLD)  # the step before the door
    nx, nz = round(wide / 3), 8
    for i in range(nx):
        for k in range(nz):
            x = (-w + THICK + (wide - 2 * THICK) * i / nx, -w + THICK + (wide - 2 * THICK) * (i + 1) / nx)
            y = (BACK + THICK + (2 * d - THICK) * k / nz, BACK + THICK + (2 * d - THICK) * (k + 1) / nz)
            c = dark if i in (0, nx - 1) or k in (0, nz - 1) else shade(pale, 0.86) if (i + k) % 2 else shade(pale, 0.78)
            s.hull([(a, h, b) for a in (x[0] + 0.05, x[1] - 0.05) for b in (y[0] + 0.05, y[1] - 0.05) for h in (0.5, FLOOR)], tone(c, 0.05))
    return s


# What stands in the rooms is drawn on y = 0, their floor: the back wall is at z = -7.6, the front one at 10.6, the ceiling 17 up.
def chandelier(s, g, x, z, y=9.6, r=2.6):
    """A brass ring of eight candles on three chains."""
    one = Shape()
    fit.hoop(one, (0, 0, 0), r, 0.18, 0.34, fit.BRASS, 24)
    fit.turned(one, (0, 2.2, 0), [(0.1, 0), (0.4, 0.3), (0.2, 0.7), (0.3, 1.1), (0.05, 1.4)], fit.BRASS, 10)
    for k in range(3):
        a = k * math.pi * 2 / 3
        fit.bar(one, [(math.sin(a) * r, 0.3, math.cos(a) * r), (0, 2.6, 0)], 0.05, fit.IRON, 5)
    fit.chain(one, (0, 3.4, 0), (0, 17 - y, 0), 0.34)
    fit.put(s, one, (x, y, z))
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        fit.turned(s, (x + math.sin(a) * r, y + 0.3, z + math.cos(a) * r), [(0.12, 0), (0.34, 0.12), (0.36, 0.2)], fit.BRASS, 8)
        fit.candle(s, g, (x + math.sin(a) * r, y + 0.46, z + math.cos(a) * r), 0.6)


def armour(s, at, yaw=0, cloth=0x4B467F, k=1.0):
    """A suit of plate on its stand, as tall as who would wear it."""
    one, steel = Shape(), fit.STEEL
    for a in (0, 90):
        fit.block(one, (0, 0.05, 0), (2.0, 0.24, 0.34), fit.OAK_DARK, 0.05, a)
    fit.turned(one, (0, 0.2, 0), [(0.14, 0), (0.12, 4.4)], fit.OAK_DARK, 8)
    fit.turned(one, (0, 2.35, 0), [(0.62, 0), (0.6, 0.35), (0.86, 1.1), (0.94, 1.6), (0.7, 2.05), (0.3, 2.25)], steel, 14, squash=0.68)
    fit.turned(one, (0, 2.5, 0), [(0.68, 0), (0.68, 0.16)], fit.LEATHER, 14, squash=0.7)
    for x in (-0.42, 0.42):  # tassets and greaves
        for q in range(3):
            fit.block(one, (x, 2.02 - 0.3 * q, 0.12), (0.72 - 0.05 * q, 0.36, 0.7 - 0.04 * q), shade(steel, 1.06 - 0.06 * q), 0.08)
        fit.turned(one, (x * 0.8, 0.3, 0), [(0.2, 0), (0.24, 0.3), (0.19, 0.95), (0.27, 1.2)], shade(steel, 0.95), 9)
    for x in (-1, 1):
        for q in range(3):
            fit.turned(one, (x * (0.98 + 0.07 * q), 4.05 - 0.26 * q, 0), [(0.46 - 0.03 * q, 0), (0.44 - 0.03 * q, 0.18), (0.2, 0.36)], shade(steel, 1.08 - 0.07 * q), 10)
        fit.bar(one, [(x * 1.12, 3.6, 0), (x * 1.2, 2.9, 0.1), (x * 1.08, 2.1, 0.25)], 0.2, shade(steel, 0.92), 8)
    one.hull([(x, y, z) for x, y in ((-0.5, 3.9), (0.5, 3.9), (0.62, 1.2), (-0.62, 1.2)) for z in (-0.72, -0.64)], cloth)
    fit.block(one, (0, 3.35, 0.66), (0.34, 0.34, 0.08), fit.BRASS, 0.03, 0, 0, 45)
    fit.helmet(one, (0, 4.62, 0))
    return fit.put(s, one, at, yaw, k=k)


def bunk(s, x, z, cloth):
    """Two beds and a ladder."""
    fit.bed(s, (x, 0, z), cover=cloth, wide=3.0)
    fit.bed(s, (x, 4.5, z), cover=shade(cloth, 1.12), wide=3.0)
    for a in (-1, 1):
        for b in (-1, 1):
            fit.block(s, (x + a * 1.62, 0, z + b * 3.1), (0.34, 7.0, 0.34), fit.OAK_DARK, 0.05)
            fit.turned(s, (x + a * 1.62, 7.0, z + b * 3.1), [(0.12, 0), (0.24, 0.2), (0.05, 0.46)], fit.BRASS, 8)
    for a in (-0.5, 0.5):
        fit.bar(s, [(x + 0.7 + a, 0, z + 3.9), (x + 0.7 + a, 5.6, z + 3.3)], 0.1, fit.OAK, 6)
    for q in range(5):
        fit.bar(s, [(x + 0.2, 0.8 + q * 0.95, z + 3.82 - q * 0.1), (x + 1.2, 0.8 + q * 0.95, z + 3.82 - q * 0.1)], 0.08, fit.OAK_LIGHT, 6)


def form(s, at, wide, yaw=0):
    """A long bench."""
    one = Shape()
    for q in range(2):
        fit.block(one, (0, 1.2, -0.27 + 0.54 * q), (wide, 0.18, 0.5), fit.tone(fit.OAK), 0.04)
    for x in (-wide / 2 + 0.6, wide / 2 - 0.6):
        fit.block(one, (x, 0, 0), (0.24, 1.2, 0.9), fit.OAK_DARK, 0.05)
    fit.block(one, (0, 0.5, 0), (wide - 1.2, 0.2, 0.2), fit.OAK_DARK, 0.03)
    return fit.put(s, one, at, yaw)


def round_table(s, at, r, color=fit.OAK):
    fit.turned(s, at, [(1.5, 0), (1.5, 0.2), (0.7, 0.45), (0.5, 0.8), (0.75, 1.4), (0.5, 1.8), (1.3, 2.0)], fit.OAK_DARK, 14)
    fit.turned(s, (at[0], at[1] + 1.98, at[2]), [(r - 0.12, 0), (r, 0.08), (r, 0.2), (r - 0.06, 0.26)], color, 28)
    fit.hoop(s, (at[0], at[1] + 2.0, at[2]), r, 0.06, 0.14, fit.BRASS, 28)


def rack():
    """Stands against a wall, facing +Z: three rests for blades and one for a shield. What hangs there is shown by the game."""
    s = Shape()
    for x in (-3.6, 3.6):
        fit.block(s, (x, 0, 0), (0.4, 6.2, 0.4), fit.OAK_DARK, 0.06), fit.block(s, (x, 0, 0.3), (0.5, 0.36, 1.8), fit.OAK_DARK, 0.08)
        fit.turned(s, (x, 6.2, 0), [(0.14, 0), (0.3, 0.25), (0.06, 0.6)], fit.BRASS, 9)
    for k in range(9):
        fit.block(s, (-3.0 + 0.75 * k, 0.7, -0.14), (0.7, 5.0, 0.14), fit.tone(fit.OAK, 0.09), 0.04)
    for y in (0.9, 3.9, 5.5):
        fit.block(s, (0, y, 0.08), (7.0, 0.36, 0.34), fit.OAK_DARK, 0.06)
    fit.block(s, (-1.2, 1.2, 0.42), (4.2, 0.2, 0.7), fit.OAK_DARK, 0.05)  # the points stand here
    for x in (-2.8, -1.5, -0.2):
        for a in (-0.2, 0.2):
            fit.bar(s, [(x + a, 4.05, 0.2), (x + a, 4.0, 0.62), (x + a, 4.2, 0.72)], 0.05, fit.BRASS, 5)
    for y in (2.0, 4.1):
        fit.bar(s, [(2.0, y, 0.1), (2.0, y - 0.05, 0.34), (2.0, y + 0.15, 0.4)], 0.07, fit.BRASS, 6)
    return s


RACK_SLOTS = (("BLADE_1", -2.8, "WD_STAND_IN_BLADE"), ("BLADE_2", -1.5, "WD_STAND_IN_BLADE"), ("BLADE_3", -0.2, "WD_STAND_IN_BLADE"), ("SHIELD", 2.0, "WD_STAND_IN_SHIELD"))


def barracks_room():
    s, g = Shape(), Shape()
    for k, x in enumerate((-20.4, -14.6, -8.8, 8.8, 14.6, 20.4)):
        c = (0x4B467F, 0x3F7F86, 0x7B3F4E)[k % 3]
        bunk(s, x, -4.2, c)
        fit.chest(s, (x - 0.9, 0, 0.7), 0, 1.7)
    for x in (-19.6, -11.6):
        fit.table(s, (x, 0, 6.6), 6.6, 2.6)
        form(s, (x, 0, 4.6), 6.0), form(s, (x, 0, 8.6), 6.0)
        fit.candle(s, g, (x, 2.24, 6.6))
        for q, z in ((-2.2, 6.0), (1.9, 7.2), (0.9, 5.9)):
            fit.mug(s, (x + q, 2.24, z))
    fit.plate(s, (-18.4, 2.24, 7.0)), fit.loaf(s, (-18.4, 2.3, 7.0)), fit.plate(s, (-12.8, 2.24, 6.2))
    armour(s, (12.2, 0, 7.4), -160), armour(s, (16.2, 0, 8.2), -175, 0x7B3F4E)
    fit.barrel(s, (22.0, 0, 9.0), 0.9), fit.stool(s, (8.6, 0, 8.4)), fit.grindstone(s, (20.4, 0, 7.4), 200)
    fit.rug(s, (0, 0.06, 1.8), 7.6, 12, (0x4B467F, 0xC79C54, 0x7B3F4E))
    chandelier(s, g, -14, 4.5), chandelier(s, g, 13, 4.5)
    return base(52), s, g


def hall_room():
    """The wardens meet round a table that shows the land."""
    s, g = Shape(), Shape()
    fit.rug(s, (0, 0.06, 1.0), 17, 14, (0x2F5F66, 0xC79C54, 0x3F7F86))
    round_table(s, (0, 0, 1.0), 4.4)
    fit.turned(s, (0, 2.24, 1.0), [(3.5, 0), (3.5, 0.05)], 0xD9C99A, 26)  # the map, its hills and towns in the round
    q = np.random.default_rng(4)
    for k in range(26):
        a, r = q.uniform(0, 6.28), 3.1 * math.sqrt(q.uniform(0.02, 1))
        x, z = math.sin(a) * r, 1.0 + math.cos(a) * r
        if k % 3 == 0:
            fit.turned(s, (x, 2.28, z), [(q.uniform(0.3, 0.6), 0), (0.2, 0.2), (0.02, q.uniform(0.3, 0.7))], (0x7E8A62, 0x8D8798, 0xA9825A)[k // 3 % 3], 7)
        else:
            fit.block(s, (x, 2.28, z), (0.16, 0.16, 0.16), (0x7B3F4E, 0x4B467F)[k % 2], 0.02, q.uniform(0, 90))
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        fit.chair(s, (math.sin(a) * 5.7, 0, 1.0 + math.cos(a) * 5.7), math.degrees(a) + 180, cover=0x3F7F86)
    for side in (-1, 1):
        for z in (-3.4, 1.0, 5.4):
            fit.shelves(s, (side * 19.4, 0, z), 4.2, 6.2, 1.2, -90 * side)
        armour(s, (side * 11.4, 0, -5.9), 0, 0x2F5F66), armour(s, (side * 15.2, 0, -5.9), 0, 0x7B3F4E)
        fit.table(s, (side * 13.6, 0, 5.4), 4.0, 2.2, 90), fit.chair(s, (side * 11.6, 0, 5.4), 90 * side, cover=0x3F7F86)
        fit.candle(s, g, (side * 13.6, 2.24, 4.2)), fit.book(s, (side * 13.6, 2.3, 5.8), (0.9, 0.2, 1.2), 0x7B3F4E)
    fit.shield(s, (0, 6.6, -6.95), 0, 0, 0, 0x2F5F66, k=2.0)
    for side in (-1, 1):
        fit.sword(s, (side * 4.6, 7.0, -6.95)), fit.axe(s, (side * 6.8, 7.2, -6.95))
    chandelier(s, g, 0, 1.0, 10.4, 3.6)
    return base(46, shade(TEAL, 0.8)), s, g


def armoury_room():
    s, g = Shape(), Shape()
    for k, (x, z) in enumerate(((-9.6, 2.6), (-4.6, 0.6), (4.6, 0.6), (9.6, 2.6))):
        fit.block(s, (x, 0, z), (3.0, 0.5, 3.0), 0x6B6580, 0.1), fit.block(s, (x, 0.5, z), (2.6, 0.2, 2.6), fit.BRASS, 0.05)
        armour(s, (x, 0.7, z), (-1 if x > 0 else 1) * 14, (0x4B467F, 0x7B3F4E, 0x3F7F86, 0x9C7A3A)[k])
    fit.workbench(s, (0, 0, -6.4), 8.0)
    fit.tool_board(s, (0, 4.4, -6.95), 7.0)
    for x in (-6.4, 6.4):
        fit.barrel(s, (x, 0, -6.4), 0.9)
        for k in range(4):  # spears and swords stand in the barrels
            fit.sword(s, (x + 0.3 * math.sin(k * 1.6), 2.0, -6.4 + 0.3 * math.cos(k * 1.6)), 50 * k, 8, 6 - 4 * k)
    for x in (-15.6, 15.6):
        fit.chest(s, (x, 0, 8.4), 180), fit.crate(s, (x + 3.0, 0, 8.4), 2.0, 12)
    for k, x in enumerate((-10.0, -7.8, 7.8, 10.0)):
        fit.shield(s, (x, 7.0, -6.95), field=(0x7B3F4E, 0x3F7F86, 0x4B467F, 0x5E8450)[k])
    fit.rug(s, (0, 0.06, 6.6), 12, 5, (0x4B467F, 0xC79C54, 0x2F3A5C))
    chandelier(s, g, -9, 3.4), chandelier(s, g, 9, 3.4)
    return base(46, shade(STEEL, 0.9)), s, g


def smith_room():
    """Hearth at the back, with a hood that goes up into the chimney; anvils in reach of it."""
    s, g, pale = Shape(), Shape(), 0x8F899A
    s.box((0, 1.2, -5.2), (8.6, 2.4, 4.4), 0x55506A)
    th.stones(s, (-4.4, 4.4), (0, 2.2), -3.0, pale, 1.0, 1.9)
    for side in (-1, 1):
        one = Shape()
        th.stones(one, (-2.3, 2.3), (0, 2.2), 0, pale, 1.0, 1.9)
        fit.put(s, one, (side * 4.4, 0, -5.3), 90 * side)
        fit.block(s, (side * 4.0, 2.6, -6.6), (1.0, 4.4, 1.8), pale, 0.1), fit.block(s, (side * 4.0, 2.6, -3.6), (0.7, 4.0, 0.7), fit.OAK_DARK, 0.08)
    th.course(s, -4.7, 4.7, 2.2, 0.4, -3.0, 0.3, 0xB9B2C8, 1.9)
    s.box((0, 2.4, -5.3), (7.0, 0.3, 3.6), 0x201C28)
    fit.heap(s, (0, 2.5, -5.2), 5.6, 0.7, 2.8, fit.COAL, 70, 0.55)
    s.hull([(x, y, z) for x, y, z in ((-4.8, 7.0, -7.4), (4.8, 7.0, -7.4), (-4.8, 7.0, -2.8), (4.8, 7.0, -2.8), (-2.0, 13.0, -7.0), (2.0, 13.0, -7.0), (-2.0, 13.0, -3.8), (2.0, 13.0, -3.8))], 0x7C768C)
    fit.block(s, (0, 6.6, -5.1), (10.2, 0.5, 4.9), fit.OAK_DARK, 0.1), s.box((0, 15, -5.4), (4.0, 4.4, 3.2), 0x7C768C)
    fit.bellows(s, (-6.8, 1.9, -5.0), 90)
    for x, yaw in ((-3.4, 20), (4.6, -30)):
        fit.anvil_on_stump(s, (x, 0, 1.4), yaw)
    fit.hammer(s, (4.7, 2.4, 1.4), 40, 90), fit.tongs(s, (-3.0, 2.42, 1.2), 70)
    fit.barrel(s, (8.2, 0, -3.4), 1.1, inside=0x35506E), fit.bucket(s, (6.6, 0, -1.0), inside=0x35506E)
    fit.workbench(s, (-14.0, 0, -6.4), 8.0), fit.tool_board(s, (9.2, 4.6, -6.95), 5.4)
    fit.grindstone(s, (13.2, 0, 3.0), -60)
    fit.ingots(s, (10.6, 0, -6.2)), fit.ingots(s, (-8.6, 0, -6.0), 90, 0xB98A3E)
    fit.logs(s, (-18.8, 0, -1.0), 4, 3.0, yaw=90), fit.crate(s, (18.4, 0, 8.6), 2.2, 10), fit.crate(s, (15.8, 0, 8.8), 1.8, -8)
    fit.sack(s, (19.0, 0, 5.8)), fit.stool(s, (-10.8, 0, -3.4))
    for k in range(5):
        fit.horseshoe(s, (-11.6 + 1.0 * k, 8.4, -6.95), 0, 0, 0)
    for x in (-9.5, 9.5):
        chandelier(s, g, x, 3.6, 10)
    return base(46, shade(DARK, 1.2), STONE), s, g


def mounts_room():
    """Two stalls on the left; the skiff's cradle on the right."""
    s, g = Shape(), Shape()
    for z in (-7.2, 1.2, 9.8):  # the stalls: posts, boards and a rail
        for x in (-25.2, -19.2, -13.2):
            fit.block(s, (x, 0, z), (0.5, 5.4 if x > -20 else 6.4, 0.5), fit.OAK_DARK, 0.07)
        for q in range(4):
            fit.block(s, (-19.2, 0.4 + 0.95 * q, z), (12.0, 0.8, 0.22), fit.tone(fit.OAK, 0.09), 0.05)
        fit.block(s, (-19.2, 4.4, z), (12.4, 0.34, 0.5), fit.OAK_DARK, 0.07)
        fit.turned(s, (-13.2, 5.4, z), [(0.2, 0), (0.4, 0.3), (0.08, 0.8)], fit.BRASS, 9)
    for z in (-3.0, 5.6):
        for q in range(3):  # a manger with hay
            fit.block(s, (-22.9, 1.0 + 0.5 * q, z), (0.2, 0.46, 5.4), fit.tone(fit.OAK, 0.08), 0.04)
        fit.block(s, (-24.0, 0.9, z), (2.2, 0.2, 5.4), fit.OAK_DARK, 0.04)
        fit.heap(s, (-24.0, 1.6, z), 2.0, 1.2, 5.0, 0xC9A44E, 60, 0.5)
        fit.heap(s, (-18.4, 0, z), 7.4, 0.28, 5.4, 0xBE9C50, 90, 0.7, seed=3)
        fit.bucket(s, (-14.4, 0, z + 2.4), inside=0x35506E)
    fit.bar(s, [(-13.2, 3.2, -7.0), (-13.2, 2.9, -3.0), (-13.2, 3.2, 1.0)], 0.12, fit.ROPE, 6)
    for z in (-2.6, 5.4):  # the cradle
        fit.block(s, (14, 0, z), (9.4, 0.5, 1.2), fit.OAK_DARK, 0.1), fit.block(s, (14, 0.5, z), (5.0, 0.4, 0.9), fit.OAK, 0.08)
        for side in (-1, 1):
            fit.bar(s, [(14 + side * 3.2, 0.6, z), (14 + side * 4.4, 2.4, z), (14 + side * 4.0, 4.8, z)], 0.24, fit.OAK, 8), fit.bar(s, [(14 + side * 4.4, 0.4, z), (14 + side * 3.7, 1.6, z)], 0.16, fit.OAK_DARK, 6)
            fit.turned(s, (14 + side * 4.0, 4.7, z), [(0.34, 0), (0.34, 0.24), (0.1, 0.6)], fit.BRASS, 10)
    fit.shelves(s, (-3.6, 0, -6.3), 6.0, 7.4, 1.4, 0), fit.shelves(s, (3.4, 0, -6.3), 6.0, 7.4, 1.4, 0)
    fit.workbench(s, (22.4, 0, -5.6), 6.0, 0), fit.barrel(s, (24.2, 0, 1.0)), fit.barrel(s, (24.0, 0, 3.4), 0.85), fit.crate(s, (23.6, 0, 8.8), 2.2, 9)
    fit.bar(s, [(-10.8, 2.7, 8.4), (-3.2, 2.7, 8.4)], 0.24, fit.OAK, 8)  # saddles on a trestle
    for x in (-10.2, -3.8):
        for a in (-1, 1):
            fit.bar(s, [(x, 2.7, 8.4), (x, 0, 8.4 + a * 1.1)], 0.17, fit.OAK_DARK, 6)
    for k in range(3):
        x, c = -8.9 + 1.9 * k, (fit.LEATHER, 0x7A4A30)[k % 2]
        for a in (-1, 1):  # flap, girth and stirrup
            fit.block(s, (x, 1.5, 8.4 + a * 0.42), (1.3, 1.5, 0.14), shade(c, 0.85), 0.05, 0, a * -12)
            fit.bar(s, [(x + 0.1, 1.9, 8.4 + a * 0.62), (x + 0.1, 0.9, 8.4 + a * 0.72)], 0.05, fit.OAK_DARK, 5)
            fit.hoop(s, (x + 0.1, 0.7, 8.4 + a * 0.72), 0.2, 0.05, 0.12, fit.STEEL, 10, 0, 90)
        for q, (w, h) in enumerate(((0.55, 0.62), (0.5, 0.3), (0.5, 0.28), (0.55, 0.44))):  # seat, dipped between pommel and cantle
            fit.block(s, (x - 0.6 + 0.4 * q, 2.78, 8.4), (w, h, 1.15 - 0.08 * (q == 0)), c, 0.12)
    fit.sack(s, (-9.8, 0, -6.0), open_=GRAIN), fit.sack(s, (-8.2, 0, -5.4))
    fit.lantern(s, g, (-13.2, 8.6, 1.2), 1.4), fit.chain(s, (-13.2, 8.6, 1.2), (-13.2, 17, 1.2), 0.3)
    chandelier(s, g, 4, 3.0, 11)
    return base(56, shade(MOSS, 0.9)), s, g


def store_room():
    s, g = Shape(), Shape()
    for x in (-8.1, -2.7, 2.7, 8.1):  # a heavy rack: what lies on it is shown by the game
        for z in (-7.2, -5.2):
            fit.block(s, (x, 0, z), (0.4, 7.2, 0.4), fit.OAK_DARK, 0.06)
    for y in (0.5, 3.6, 6.7):
        for q in range(4):
            fit.block(s, (0, y - 0.2, -7.05 + 0.55 * q), (16.8, 0.2, 0.5), fit.tone(fit.OAK, 0.08), 0.04)
    q = np.random.default_rng(8)
    for x, z, n in ((-18.6, -5.8, 3), (-15.8, -6.0, 2), (-18.8, -3.0, 2), (18.6, -5.8, 3), (16.0, -6.0, 2), (18.8, -3.0, 1), (18.4, 8.6, 2), (-18.6, 8.6, 1)):
        y = 0
        for _ in range(n):
            w = q.uniform(1.9, 2.5)
            fit.crate(s, (x + q.uniform(-0.15, 0.15), y, z + q.uniform(-0.15, 0.15)), w, q.uniform(-12, 12), (fit.OAK_LIGHT, fit.OAK, 0x9A7450)[int(q.integers(3))])
            y += w
    for x, z, r in ((-12.4, -6.0, 1.0), (-12.2, -3.4, 0.9), (12.2, -6.0, 1.0), (12.8, -3.6, 0.9), (-19.4, 2.0, 1.0), (-19.2, 4.4, 1.0), (19.2, 1.6, 1.0)):
        fit.barrel(s, (x, 0, z), r)
    for x, z in ((15.6, 8.6), (13.6, 8.0), (-15.6, 8.4), (19.0, 4.6)):
        fit.sack(s, (x, 0, z), 0.8, yaw=q.uniform(0, 360))
    fit.table(s, (-9.6, 0, 6.2), 4.4, 2.4, 12), fit.stool(s, (-9.6, 0, 8.6)), fit.candle(s, g, (-11.0, 2.24, 6.4)), fit.book(s, (-9.4, 2.3, 6.2), (1.3, 0.16, 1.5), 0x7B3F4E)
    for k, (x, c) in enumerate(((9.0, 0xA8567E), (10.6, 0x3E8C97), (12.0, 0x8E6A48))):
        fit.jar(s, (x, 0, 8.8), 0.65, 2.0 - 0.2 * k, c)
    chandelier(s, g, 0, 3.4)
    return base(46, shade(VIOLET, 0.8)), s, g


def granary_room():
    """Bins of grain inside, and a tall jar beside the building that feeds them."""
    s, g = Shape(), Shape()
    for x, z, c in ((-17.4, -4.4, 0xD2AC55), (-11.0, -4.4, 0xC99A44), (11.0, -4.4, 0xDBBE74), (17.4, -4.4, 0xC99A44), (-17.4, 5.8, 0xDBBE74), (17.4, 5.8, 0xD2AC55)):
        for a in (-1, 1):
            for b in (-1, 1):
                fit.block(s, (x + a * 2.7, 0, z + b * 2.7), (0.44, 3.4, 0.44), fit.OAK_DARK, 0.06)
            for q in range(3):
                fit.block(s, (x + a * 2.62, 0.1 + 0.98 * q, z), (0.24, 0.92, 5.2), fit.tone(fit.OAK, 0.09), 0.05), fit.block(s, (x, 0.1 + 0.98 * q, z + a * 2.62), (5.2, 0.92, 0.24), fit.tone(fit.OAK, 0.09), 0.05)
        s.box((x, 1.1, z), (5.1, 2.2, 5.1), shade(c, 0.8))
        fit.heap(s, (x, 2.1, z), 4.9, 1.1, 4.9, c, 150, 0.42, seed=int(x + 40))
    q = np.random.default_rng(9)
    for x, z, y in ((-6.6, -6.4, 0), (-4.9, -6.5, 0), (-3.2, -6.3, 0), (-5.8, -6.4, 1.25), (4.2, -6.4, 0), (5.9, -6.2, 0), (-13.0, 8.4, 0), (-11.4, 8.8, 0), (12.6, 8.6, 0)):
        fit.sack(s, (x, y, z), 0.84, yaw=q.uniform(0, 360))
    fit.sack(s, (7.4, 0, -4.4), 0.8, open_=0xD2AC55), fit.sack(s, (10.8, 0, 8.0), 0.8, open_=0xDBBE74)
    fit.table(s, (0, 0, -5.8), 4.6, 2.2), fit.basket(s, (1.4, 2.24, -5.8), 0.6, 0.6, inside=0xD2AC55), fit.candle(s, g, (-1.8, 2.24, -5.6))
    fit.turned(s, (-0.3, 2.24, -5.8), [(0.5, 0), (0.12, 0.2), (0.09, 1.6), (0.16, 1.7)], fit.BRASS, 10), fit.bar(s, [(-1.1, 3.8, -5.8), (0.5, 3.8, -5.8)], 0.06, fit.BRASS, 6)  # the scales
    for x in (-1.1, 0.5):
        fit.turned(s, (x, 2.9, -5.8), [(0.06, 0), (0.36, 0.12), (0.38, 0.18)], fit.BRASS, 12), fit.bar(s, [(x, 3.0, -5.8), (x, 3.8, -5.8)], 0.025, fit.IRON, 4)
    fit.barrel(s, (8.6, 0, -6.4), 0.9, inside=0xC99A44), fit.bucket(s, (-8.4, 0, 8.6), inside=0xD2AC55)
    chandelier(s, g, 0, 3.0)
    floor = base(46, shade(GRAIN, 0.8))
    for side in (1, ):  # on the side away from the storehouse, which stands close
        x = side * 29.4
        rings = [(4, -8), (4.8, 1), (4.8, 2), (4.2, 3), (4.7, 12), (4.4, 22), (3.6, 27), (3.6, 28), (4.9, 28.6), (5.1, 29.4), (3, 32.6), (1.2, 37), (0.05, 43)]
        lathe(floor, (x, 0, 2), rings, lambda i, k: {0: DARK, 1: GOLD, 6: GOLD, 7: DARK, 8: GOLD, 9: shade(ROSE_RED, 0.8), 10: ROSE_RED, 11: GOLD}.get(i, tone(IVORY if k % 2 else GRAIN, 0.05)), 10)
        tube(floor, [(x - side * 2, 21, 2, 1.1), (x - side * 5, 19.5, 2, 1), (side * 21.4, 16.5, 2, 0.9)], GOLD)
    return floor, s, g


def royal_room():
    s, g = Shape(), Shape()
    fit.rug(s, (0, 0.06, 2.0), 18, 13, (0x3E3870, 0xC79C54, 0x7B3F4E))
    fit.block(s, (0, 0, -3.6), (8.4, 0.5, 8.0), 0x4A3A6E, 0.1), fit.block(s, (0, 0.5, -3.6), (7.8, 0.16, 7.4), fit.BRASS, 0.05)
    fit.bed(s, (0, 0.66, -3.8), wide=5.2, cover=0x7B3F5E)
    for a in (-1, 1):  # a canopy on four turned posts, its curtains tied back
        for z in (-7.0, -0.7):
            fit.turned(s, (a * 3.1, 0.6, z), [(0.34, 0), (0.24, 0.5), (0.34, 1.0), (0.2, 1.5), (0.17, 6.4), (0.3, 6.8), (0.16, 7.2)], fit.OAK_DARK, 10)
            for q in range(4):
                fit.turned(s, (a * (3.06 - 0.02 * q), 3.4, z + (0.34 + 0.34 * q) * (1 if z < -3 else -1)), [(0.2, 0), (0.26, 1.0), (0.3, 4.2)], tone(0x5A4A8A, 0.05), 7)
    fit.block(s, (0, 7.7, -3.85), (7.0, 0.5, 7.0), 0x5A4A8A, 0.12), fit.block(s, (0, 8.1, -3.85), (7.4, 0.24, 7.4), fit.BRASS, 0.06)
    for q in range(9):
        fit.block(s, (-3.1 + 0.775 * q, 7.0, -0.34), (0.7, 0.8 + 0.2 * (q % 2), 0.14), (0x5A4A8A, 0x7B3F5E)[q % 2], 0.04)
    for a in (-1, 1):
        fit.block(s, (a * 5.6, 0, -6.4), (1.9, 1.9, 1.7), fit.OAK_DARK, 0.08), fit.block(s, (a * 5.6, 1.9, -6.4), (2.1, 0.16, 1.9), fit.OAK, 0.05), fit.turned(s, (a * 5.6, 1.2, -5.5), [(0.09, 0), (0.09, 0.14)], fit.BRASS, 7)
        fit.candle(s, g, (a * 5.6, 2.06, -6.4), 0.7)
    fit.block(s, (17.4, 0, -5.9), (6.0, 7.2, 2.2), fit.OAK_DARK, 0.1), fit.block(s, (17.4, 7.2, -5.9), (6.6, 0.4, 2.6), fit.OAK, 0.1)  # wardrobe
    for x in (16.0, 18.8):
        for y, h in ((0.6, 2.6), (3.5, 3.3)):
            fit.block(s, (x, y, -4.78), (2.5, h, 0.14), 0x6B3F52, 0.06), fit.block(s, (x, y + 0.3, -4.7), (1.8, h - 0.6, 0.12), 0x7E4C60, 0.05)
    for x in (17.2, 17.6):
        fit.turned(s, (x, 3.6, -4.6), [(0.1, 0), (0.1, 0.3)], fit.BRASS, 7)
    fit.table(s, (-22.0, 0, 2.0), 5.0, 2.0, 90), fit.stool(s, (-19.8, 0, 2.0), cover=0x7B3F5E)  # a table with a glass
    ring = [(math.sin(t) * 1.3, 4.5 + math.cos(t) * 1.7) for t in np.arange(20)[::-1] * math.pi / 10]
    one = Shape()
    th.tablet(one, ring, 0, 0.2, fit.BRASS, 0.08), th.tablet(one, [(x * 0.86, 4.5 + (y - 4.5) * 0.88) for x, y in ring], 0.2, 0.04, 0xB9C6D8, 0.02)
    fit.put(s, one, (-22.95, 0, 2.0), 90)
    for z, c in ((0.6, 0x3F7F86), (3.2, 0x7B3F4E), (3.8, 0x9C7A3A)):
        fit.bottle(s, (-22.2, 2.24, z), 0.7, c)
    fit.chest(s, (0, 0, 3.0), 0, 3.4)
    for x in (18.6,):  # a couch by the window
        fit.block(s, (x, 0.4, 5.6), (7.4, 0.9, 2.6), 0x4B467F, 0.16), fit.block(s, (x, 1.2, 6.8), (7.4, 1.9, 0.6), 0x4B467F, 0.18)
        for a in (-1, 1):
            fit.block(s, (x + a * 3.7, 0.4, 5.7), (0.6, 1.7, 2.8), 0x3E3870, 0.14), fit.block(s, (x + a * 1.4, 1.35, 6.2), (1.7, 1.3, 0.5), (0x7B3F5E, 0xC79C54)[a > 0], 0.16, a * 10, -14)
            for z in (4.6, 6.8):
                fit.turned(s, (x + a * 3.3, 0, z), [(0.1, 0), (0.18, 0.4)], fit.BRASS, 7)
    round_table(s, (18.4, 0, 2.2), 1.5), fit.candle(s, g, (18.0, 2.24, 2.2)), fit.mug(s, (19.0, 2.24, 2.4))
    for x in (-19.4, -14.6, -9.8):
        fit.shelves(s, (x, 0, -6.35), 4.4, 8.4, 1.2, 0)
    fit.table(s, (-12.0, 0, 6.6), 5.2, 2.6, 180), fit.chair(s, (-12.0, 0, 8.8), 180, cover=0x4B467F), fit.candle(s, g, (-14.0, 2.24, 6.6)), fit.book(s, (-11.6, 2.3, 6.8), (1.3, 0.16, 1.6), 0x3F7F86)
    chandelier(s, g, 0, 4.6, 11, 3.2), chandelier(s, g, -16, 2.4, 11), chandelier(s, g, 16, 2.4, 11)
    return base(52, shade(VIOLET, 0.9)), s, g


def guest_room():
    """Three beds, each with its own screen, chest and table."""
    s, g = Shape(), Shape()
    for x, c in ((-15, 0x3F7F86), (0, 0x5A4A8A), (15, 0x8A4A66)):
        fit.bed(s, (x, 0, -4.2), wide=3.6, cover=c)
        fit.rug(s, (x, 0.06, 2.0), 6.6, 5.0, (c, 0xC79C54, shade(c, 0.7)))
        fit.chest(s, (x, 0, 0.2), 0, 2.6)
        fit.block(s, (x + 3.0, 0, -6.6), (1.5, 1.9, 1.4), fit.OAK, 0.07), fit.candle(s, g, (x + 3.0, 1.9, -6.6))
        fit.table(s, (x, 0, 8.6), 4.0, 2.0), fit.chair(s, (x, 0, 6.6), 0, cover=c), fit.candle(s, g, (x - 1.4, 2.24, 8.6)), fit.jar(s, (x + 1.2, 2.24, 8.6), 0.3, 0.8, c)
        fit.shelves(s, (x - 3.6, 0, -6.4), 2.6, 5.4, 1.0, 0)
    for x in (-6.95, 7.4):  # folding screens
        for k in range(4):
            fit.block(s, (x + (0.36 if k % 2 else -0.36) * 0, 0.2, -6.2 + 2.0 * k), (0.16, 6.0, 2.06), 0xB9A5C8, 0.04, 20 if k % 2 else -20)
            for y in (0.2, 3.0, 5.9):
                fit.block(s, (x, y, -6.2 + 2.0 * k), (0.28, 0.26, 2.1), fit.OAK_DARK, 0.04, 20 if k % 2 else -20)
    for x in (-15, 0, 15):
        chandelier(s, g, x, 3.4, 10.4, 2.0)
    return base(46, shade(ROSE_RED, 0.9)), s, g


BUILDINGS = {  # name in castle_hill.WARDS: (mesh, width, royal, roof, room, racks (x, z, yaw), stand-ins on shelves)
    "Barracks": ("BARRACKS", 52, False, barracks_roof, barracks_room, ((0, -6.6, 0), (22.4, 5, -90)), ()),
    "Wardens' hall": ("HALL", 46, True, hall_roof, hall_room, ((-15, 9.7, 180), ), ()),
    "Royal armoury": ("ARMOURY", 46, False, armoury_roof, armoury_room, ((-14, -6.6, 0), (14, -6.6, 0), (-19.4, 2.6, 90), (19.4, 2.6, -90)), ()),
    "Royal smith": ("SMITH", 46, False, smith_roof, smith_room, ((-19.4, 4, 90), (15.4, -6.6, 0)), ()),
    "Mounts and skiffs": ("MOUNTS", 56, False, skiff_roof, mounts_room, (), ()),
    "Storehouse": ("STORE", 46, False, store_roof, store_room, (), [(x, y) for y in (0.55, 3.65) for x in (-5.4, 0, 5.4)]),
    "Granary": ("GRANARY", 46, False, granary_roof, granary_room, (), ()),
    "Royal rooms": ("ROYAL", 52, True, royal_roof, royal_room, (), ()),
    "Guest rooms": ("GUEST", 46, True, guest_roof, guest_room, (), ()),
}


# ---------------------------------------------------------------- what moves, glows or can be swapped
def skiff():
    """Pointed at both ends, 15 long, with a fin; it hangs in the cradle."""
    s = Shape()
    rows = [(-8.4, 0.1, 2.2), (-5, 1.5, 0.7), (-1, 2.2, 0), (3.4, 1.8, 0.4), (7, 0.7, 1.4), (9, 0.05, 2.6)]
    for (z0, w0, y0), (z1, w1, y1) in zip(rows, rows[1:]):
        s.hull([(a * w, y, z) for z, w, low in ((z0, w0, y0), (z1, w1, y1)) for a, y in ((-0.5, low), (0.5, low), (-1, low * 0.5 + 1.8), (1, low * 0.5 + 1.8))], IVORY)
        s.hull([(a * (w + 0.25), y + low * 0.5, z) for z, w, low in ((z0, w0, y0), (z1, w1, y1)) for a in (-1, 1) for y in (1.7, 2.15)], GOLD)
    s.hull([(x, y, z) for x in (-0.2, 0.2) for y, z in ((2, -6.8), (2, -3.4), (7, -8.6), (6, -7))], INDIGO)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((1.6, 1.2, -2), (1.6, 1.2, 2), (5, 0.4, -3.4), (4.6, 0.4, -1.4), (1.6, 0.8, 0))], VIOLET)
    for z in (-1, 2):
        s.box((0, 2.5, z), (2.4, 0.5, 1.2), VIOLET)
    return s


def fire():
    """The forge's heart, also the ember over its chimney. Warm, so it reads as heat among all the blue."""
    s = Shape()
    for x, z, r, h in ((0, 0, 1.9, 5.4), (-2.3, 0.4, 1.2, 3.4), (2.2, 0.3, 1.3, 3.8), (0.7, 1.4, 1, 2.6), (-1, -1.1, 1, 2.8)):
        s.hull([(x + math.sin(a) * r, h * 0.3, z + math.cos(a) * r) for a in np.arange(5) * math.pi * 0.4] + [(x + 0.2, h, z), (x, 0, z)], (0xF2641E, 0xFF9A2E)[abs(x) > 2])
    return s


# ---------------------------------------------------------------- the shrine
def shrine_floor():
    s = Shape()
    plan = [(-20, -6), (-20, 6), (-13, 13), (13, 13), (20, 6), (20, -6), (13, -13), (-13, -13)]
    prism(s, plan, (-9, -0.4), DARK, (1.6, 1.2))
    for y, g, c in ((0.1, 2.2, IVORY), (1.0, 0.8, IVORY), (1.9, -0.4, shade(IVORY, 0.96))):  # three steps all round
        prism(s, plan, (y - 0.6, y + 0.1), GOLD, (g + 0.25, g + 0.25))
        prism(s, plan, (y - 0.5, y + 0.3), c, (g, g))
    for n, (a, b) in enumerate(((4.4, 8), (8, 11.4))):
        for k in range(12 + 4 * n):
            t = [2 * math.pi * (k + e) / (12 + 4 * n) for e in (0.03, 0.97)]
            s.hull([(math.sin(q) * r * 1.15, y, math.cos(q) * r) for q in t for r in (a + 0.15, b - 0.15) for y in (1.8, 2.3)], tone((VIOLET, shade(STONE, 1.05))[n], 0.06))
    return s


def shrine_arms():
    """Six swept arms that would hold a roof if it needed holding, and a screen of three tall leaves behind the altar."""
    s = Shape()
    for x, z, yaw, k in ((-16.6, 5.6, -70, 1), (16.6, 5.6, 70, 1), (-17.2, -4.6, -105, 1.1), (17.2, -4.6, 105, 1.1), (-9.4, -10.4, -150, 1.22), (9.4, -10.4, 150, 1.22)):
        one = Shape()
        horn(one, 0, [(1.6, 2, 4.2), (8 * k, 3, 3.6), (17 * k, 3, 3), (25 * k, 1, 2.4), (31 * k, -3, 1.6), (35 * k, -7.4, 0.4)], 4, IVORY, radius=0, turn=0)
        lathe(one, (0, 0, 0), [(2.9, 1.8), (2.9, 3.4), (2.3, 4)], lambda i, j: (GOLD, DARK)[i], 8)
        s.add(one, (x, 0, z), yaw)
    for x, high in ((-5.6, 17), (0, 23), (5.6, 17)):
        z = -10.6 + abs(x) * 0.1
        for grow, q, c in ((1, (-0.7, 0.3), GOLD), (0.82, (-0.9, 0.55), INDIGO if x == 0 else VIOLET)):
            s.hull([(x + a * 2.7 * grow, 2.2 + h * high * (grow if h > 0.1 else 1), z + b) for a, h in ((-0.8, 0), (0.8, 0), (-1, 0.5), (1, 0.5), (0, 1)) for b in q], c)
    s.add(star(2.4, (GOLD, IVORY), 8, 0.36, 0.5, flat=False), (0, 17, -10.1))
    return s


def shrine_roof():
    """A star of eight leaves with a needle, y = 0 at its underside. It hangs clear of the arms."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.5, -2.4), (7, 0), (11, 1.4), (11.4, 2.4), (8, 4.4), (5, 8.6), (3.4, 13), (4.2, 14.4), (4.2, 15.2), (2, 17), (0.9, 24), (0.05, 34)],
          lambda i, k: {0: GOLD, 1: DARK, 2: GOLD, 6: GOLD, 7: GOLD, 9: GOLD, 10: GOLD}.get(i, shade(INDIGO if (k + i) % 2 else VIOLET, 1.05)), 16)
    for k in range(8):
        one, long = Shape(), 1.0 if k % 2 else 1.22
        for (r0, w0, y0), (r1, w1, y1) in zip(*[[(9, 3.6, 1.4), (13 * long, 3, 1.2), (16.4 * long, 1.8, 2.8), (18.4 * long, 0.2, 5.6)][j:] for j in (0, 1)]):
            one.hull([(a * w, y + b, r) for r, w, y in ((r0, w0, y0), (r1, w1, y1)) for a in (-1, 1) for b in (0, 0.6)] + [(0, y0 + 1.5, r0), (0, y1 + (1.5 if w1 > 1 else 0.6), r1)], VIOLET if k % 2 else GOLD)
        s.add(one, yaw=45 * k)
    return s


def altar():
    """The wheel of Fate lies on it, for whoever comes to ask. Local y = 0 is the ward's ground."""
    s = Shape()
    prism(s, [(math.sin(a) * 4.6, math.cos(a) * 4.6) for a in np.arange(8) * math.pi / 4], (2, 3), DARK, (0.4, 0))
    prism(s, [(math.sin(a) * 3.2, math.cos(a) * 3.2) for a in np.arange(8) * math.pi / 4], (3, 5.4), IVORY, (0, -0.9))
    lathe(s, (0, 5.4, 0), [(2, 0), (4.4, 1), (4.8, 1.3), (4.8, 1.9), (4, 2)], lambda i, k: (INDIGO, GOLD, GOLD, GOLD)[i], 16)
    for k in range(12):
        t = [2 * math.pi * (k + e) / 12 for e in (0, 1)]
        s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (0.9, 4) for y in (7.2, 7.5)], (INDIGO, IVORY, VIOLET)[k % 3])
    return s.add(star(3, (GOLD, shade(GOLD, 0.8)), 4, 0.3, 0.3), (0, 7.5, 0))


# ---------------------------------------------------------------- yard, gardens, ways, lifts
YARD = (24.0, 13.0)


def yard():
    """Pale sand in a dark kerb, a ring marked to fight in, open at both ends: the way up runs along one side of it."""
    s, (w, d) = Shape(), YARD
    s.box((0, -1.35, 0), (2 * w, 3.1, 2 * d), shade(DARK, 1.1))
    for k in range(4):
        for j in range(2):
            s.hull([(x, y, z) for x in (-w + 1.4 + k * 11.35, -w + 1.2 + (k + 1) * 11.35) for z in (-d + 1.4 + j * 11.7, -d + 1.2 + (j + 1) * 11.7) for y in (0, 0.4)], tone(0xC9B79C, 0.035))
    for side in (-1, 1):
        for x in (-15.4, 15.4):  # kerb with a gap a player walks through
            s.hull([(x + a, y, side * (d + b)) for a, y, b in ((-7.5, -1, 0.6), (7.5, -1, 0.6), (-7.5, 1.5, 0.2), (7.5, 1.5, 0.2), (-7.5, -1, -1.4), (7.5, -1, -1.4), (-7.5, 1.5, -0.9), (7.5, 1.5, -0.9))], IVORY)
            s.box((x, 1.65, side * (d - 0.35)), (15.6, 0.4, 1.5), GOLD)
    for k in range(20):
        t = [2 * math.pi * (k + e) / 20 for e in (0.1, 0.9)]
        s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (9, 9.9) for y in (0.3, 0.52)], INDIGO if k % 5 else GOLD)
    return s


def dummy():
    """A sparring figure: plate on a post, with a crystal where its heart would be."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, -0.6), (1.7, 0.9), (0.5, 1.2), (0.45, 3), (1.3, 3.5), (1.6, 5.4), (0.5, 6.2), (0.5, 6.5), (0.95, 7), (0.9, 8), (0.1, 9)], lambda i, k: (DARK, GOLD, IVORY, INDIGO, STEEL, GOLD, IVORY, VIOLET, VIOLET, GOLD)[i], 8)
    for side in (-1, 1):
        s.hull([(side * a, y, z) for a, y in ((1, 5.6), (1, 4.8), (3.6, 5.3), (3.6, 4.7)) for z in (-0.35, 0.35)], IVORY)
        s.hull([(side * a, y, z) for a, y in ((3.2, 5.9), (3.2, 4.1), (4.6, 5)) for z in (-0.7, 0.7)], GOLD)
    return s.add(crystal(0.6, 1.8), (0, 4.6, 1.6))


def target():
    """Hangs in the air in its own ring, facing +Z."""
    s = Shape()
    for r, z, c in ((3, 0.3, IVORY), (2.2, 0.5, ROSE_RED), (1.4, 0.7, IVORY), (0.6, 0.95, GOLD)):
        s.cylinder((0, 0, 0), r, z, c, 14, pitch=90)
    s.cylinder((0, 0, -0.5), 2.6, 0.5, INDIGO, 14, pitch=90)
    s.add(hoop(3.7, 0.5, 4, flat=False, sides=24))
    return s.hull([(x, y, z) for x, y, z in ((-1, -4.6, 0), (1, -4.6, 0), (0, -4.6, 0.8), (0, -4.6, -0.8), (0, -7.4, 0))], LIGHT)


BED_R = 129


def planter():
    s, at = Shape(), curve(BED_R)
    for a, b in ((-13, -4.4), (-4.4, 4.4), (4.4, 13)):
        slab(s, at, (a, b), (-4, 1.7), (-4.4, 4.4), shade(STONE, 1.05), (-0.4, 0.4))
        slab(s, at, (a * 1.03, b * 1.03), (1.7, 2.3), (-5, 5), GOLD)
        slab(s, at, (a * 0.96, b * 0.96), (2, 2.6), (-4, 4), SOIL)
        s.hull([at(a + (b - a) * t, 2.5 + h, q) for t, h, q in ((0.1, 0, -3), (0.9, 0, -3), (0.1, 0, 3), (0.9, 0, 3), (0.4, 1.1, 0.4))], shade(SOIL, 1.15))
    for x in (-13, 13):
        for q in (-3.9, 3.9):
            p = at(x, 0, q)
            lathe(s, p, [(1.1, -3), (1.1, 3), (1.5, 3.4), (1.5, 3.9), (0.1, 6.6)], lambda i, k: (IVORY, GOLD, GOLD, INDIGO)[i], 8)
    for k, x in enumerate((-9.6, -3, 5.4, 10.4)):
        s.rock(at(x, 2.9, (2.6, -2.8, 2.7, -2.4)[k]), (2.4, 1.8, 2), tone(CLOTH), k + 3)
    return s


def tree():
    """A stem that winds round nothing. y = 0 is its foot."""
    s = Shape()
    for turn, tall in ((0, 15), (180, 12.4)):
        pts = []
        for k in range(8):
            t = k / 7
            a, r = math.radians(turn + 300 * t), 1.9 * math.sin(math.pi * min(t * 1.15, 1)) + 0.2
            pts.append((math.sin(a) * r, tall * t, math.cos(a) * r, 0.75 * (1 - 0.62 * t)))
        tube(s, pts, (shade(STONE, 0.95), IVORY), 6)
    return s


def tree_leaves():
    """Discs of leaf that hang round the stem in tiers, broad and thin. Origin at the stem's foot."""
    s = Shape()
    for y, r, n, lift, c in ((9.4, 5.6, 7, 0.9, 0x5C4FC0), (12.6, 4.4, 6, 1.4, 0x7F6BE0), (15.6, 3, 5, 1.8, 0xB28AF0)):
        for k in range(n):
            a = 2 * math.pi * (k + y) / n + rng.uniform(-0.12, 0.12)
            side, reach = np.array((math.cos(a), 0, -math.sin(a))), np.array((math.sin(a), 0, math.cos(a)))
            tips = [reach * r * q + side * r * w + np.array((0, y + h, 0)) for q, w, h in ((0.16, 0, 0.2), (0.5, 0.3, lift * 0.5), (0.5, -0.3, lift * 0.5), (0.84, 0.22, lift), (0.84, -0.22, lift), (1.12, 0, lift * 0.4), (0.6, 0, lift * 0.4 + 0.55))]
            s.hull(tips, tone(c, 0.08))
    return s


def fern():
    """Curling fronds and bells, teal over violet."""
    s = Shape()
    for k in range(9):
        a, long = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2), rng.uniform(3, 4.4)
        out_, side = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        rows = [(0.1, 0, 0.16), (0.36, 0.5, 0.5), (0.72, 0.66, 0.42), (0.96, 0.5, 0.2), (0.9, 0.3, 0.04)]
        for (q0, y0, w0), (q1, y1, w1) in zip(rows, rows[1:]):
            s.hull([out_ * long * q + side * long * w * e * 0.42 + np.array((0, long * y + d, 0)) for q, y, w in ((q0, y0, w0), (q1, y1, w1)) for e in (-1, 1) for d in (0, 0.14)], tone((TEAL, 0x57AE9E, 0x4C63B8)[k % 3], 0.08))
    return s


def blooms():
    """Lanterns that float over a bed, tied to nothing."""
    s = Shape()
    for x, y, z, r in ((-6.4, 7.4, 0.6, 0.8), (-2.6, 5.4, -1.8, 0.55), (5.8, 8.2, -0.8, 0.75), (9.2, 5.8, 1.2, 0.55), (-10.4, 5.2, -0.6, 0.5), (2.4, 4.8, 2.2, 0.45)):
        s.add(crystal(r, r * 3), (x, y, z))
    return s


def lift_pad():
    """Round, about 15 across its top, two low steps up from any side. The game moves whoever stands on it. It has no wider foot: the one in the
    inner ward stands close beside the citadel's stair."""
    s = Shape()
    lathe(s, (0, 0, 0), [(6.8, -9), (7.8, -1.2), (7.8, 0.1), (7.7, 0.5), (7.35, 0.55), (7.25, 1), (7.1, 1.1), (6.4, 1.12), (0.1, 1.12)], lambda i, k: (DARK, tone(STONE, 0.04), GOLD, tone(IVORY, 0.03), GOLD, GOLD, IVORY, tone(IVORY, 0.02))[i], 24)
    s.add(star(4.8, (GOLD, VIOLET), 8, 0.4, 0.14), (0, 1.1, 0))
    for k in range(3):  # three arms lean over it, wide apart
        one = Shape()
        horn(one, 0, [(-3, 8, 1.5), (5, 8.9, 1.6), (11, 8.7, 1.4), (16, 6.6, 0.3)], 2.2, IVORY, radius=0, turn=0)
        s.add(one, yaw=120 * k + 60)
    return s


def lift_light():
    s = Shape()
    for k in range(24):
        t = [2 * math.pi * (k + e) / 24 for e in (0.12, 0.88)]
        s.hull([(math.sin(q) * r, y, math.cos(q) * r) for q in t for r in (5.5, 6.05) for y in (0.8, 1.26)], LIGHT)
    for k in range(3):
        s.add(crystal(0.7, 3), (math.sin(math.radians(120 * k + 60)) * 5.8, 17, math.cos(math.radians(120 * k + 60)) * 5.8))
    return s


def way(kit, name, points, level, top):
    """A paved way along these points (x, z, half width), three slabs across. Its mesh is drawn round its own middle."""
    s, line = Shape(), [np.array(p, float) for p in points]
    mid = np.mean([p[:2] for p in line], 0)
    fine = [line[0]]
    for a, b in zip(line, line[1:]):
        n = max(1, round(np.hypot(*(b - a)[:2]) / 6.5))
        fine += [a + (b - a) * (k + 1) / n for k in range(n)]
    fine = np.array(fine)
    d = np.gradient(fine[:, :2], axis=0)
    d /= np.hypot(*d.T)[:, None]
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    for k in range(len(fine) - 1):
        cuts = (-1, -0.86, -0.3 + 0.12 * (k % 2), 0.3 + 0.12 * (k % 2), 0.86, 1)
        for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
            pts, edge = [], j in (0, 4)
            for i, e in ((k, 0.015 if not edge else 0), (k + 1, -0.015 if not edge else 0)):
                for u in (a + (0.01 if not edge else 0), b - (0.01 if not edge else 0)):
                    p = fine[i, :2] + d[i] * e * 6.5 + side[i] * u * fine[i, 2] - mid
                    pts += [(p[0], -0.8, p[1]), (p[0], top + (0.08 if edge else 0), p[1])]
            s.hull(pts, GOLD if edge and k % 6 == 0 else DARK if edge else tone(shade(STONE, 1.12) if (k + j) % 3 else IVORY, 0.04))
    kit.mesh(name, s)
    kit.place(name, *mid, 0, y=level)


# ---------------------------------------------------------------- cover and the tools of war on the first two levels
# All of it is solid and drawn round its own middle with y = 0 on the ground. A player is 5 tall: what is 3.6 high is shot over, what is 6 or more hides.
MAIL, SLATE = 0xC4BDD0, 0x8F87A6  # carved armour and carved cloth
GROUPS = (  # level, (mesh, across, along, the way it faces as (across, along)); groups keep 16 studs apart and 12 from every mouth of the ways
    ("O", (("WD_BOLT_THROWER", -174, -73, (-0.9, -0.42)), ("WD_BOLT_THROWER", -181, -55, (-0.95, -0.3)), ("WD_AMMUNITION", -169, -60, (-0.4, 0.9)), ("WD_MANTLET", -186, -68, (0.2, -1)), ("WD_BANNER", -166, -76, (-0.9, -0.42)))),
    ("O", (("WD_BASTION", -158, -118, (-0.35, 0.95)), ("WD_LOW_WALL", -152, -108, (0.9, 0.42)))),
    ("O", (("WD_TROPHY", -194, -12, (0.25, -1)), ("WD_STAKES", -190, -24, (0.3, -1)))),
    ("O", (("WD_BELL", 51, -162.5, (0.42, -0.9)),)),
    ("O", (("WD_ARMS", 88, -149, (-0.35, -1)), ("WD_PELL", 80, -157, (0, -1)), ("WD_PELL", 88, -161, (0, -1)), ("WD_PELL", 96, -156, (0.4, -1)))),
    ("O", (("WD_BASTION", 114, -141, (-0.6, -0.8)),)),
    ("O", (("WD_SENTINEL", -34, -161.5, (-0.1, -1)), ("WD_LOW_WALL", -39, -170, (0.12, -1)))),
    ("O", (("WD_GUARD", -136, -144, (0.75, 0.66)), ("WD_BANNER", -143, -138, (0.85, 0.5)))),
    ("O", (("WD_AMMUNITION", -102, -135, (-0.6, -0.8)),)),
    ("O", (("WD_STAKES", 199, 24, (0, -1)),)),
    ("O", (("WD_GUARD", -172.5, 4, (-0.6, -0.8)),)),
    ("O", (("WD_AMMUNITION", 157, -22, (0.92, -0.39)),)),
    ("O", (("WD_BANNER", -44, -198.6, (0.2, 1)),)),
    ("O", (("WD_BANNER", -67, -192.6, (0.33, 0.94)),)),
    ("I", (("WD_MANTLET", 103, -78, (-0.39, -0.92)), ("WD_ARMS", 109.5, -71, (0.39, 0.92)), ("WD_PELL", 111.5, -84, (-0.39, -0.92)))),
    ("I", (("WD_BASTION", -108.5, -31, (-0.75, 0.66)), ("WD_LOW_WALL", -103.5, -42, (0.6, -0.8)))),
    ("I", (("WD_BANNER", 72, -126, (-0.92, 0.39)),)),
    ("I", (("WD_GUARD", -97, -64, (-0.91, -0.41)),)),
    ("I", (("WD_AMMUNITION", -38.5, -114.5, (-0.4, -0.9)),)),
    ("I", (("WD_SENTINEL", 185, 41.4, (-1, -0.12)),)),
)


def plinth(s, w, d, high, sign=True):
    """What a statue or a trophy stands on: a dark foot, a pale body with cut corners, a gold line under its cap."""
    fit.block(s, (0, -1.2, 0), (w, 1.9, d), DARK, 0.3)
    fit.block(s, (0, 0.6, 0), (w - 0.9, high - 1.2, d - 0.9), IVORY, 0.42, top=0.95, edge=0.9)
    fit.block(s, (0, high - 0.85, 0), (w - 0.6, 0.26, d - 0.6), GOLD, 0.08)
    fit.block(s, (0, high - 0.62, 0), (w - 0.2, 0.62, d - 0.2), shade(IVORY, 1.02), 0.2)
    if sign:
        s.hull([(x, y, d / 2 - 0.5 + z) for x, y in ((-1.2, high * 0.5), (0, high * 0.5 + 0.8), (1.2, high * 0.5), (0, high * 0.5 - 0.8)) for z in (0, 0.22)], INDIGO)
        s.add(star(0.62, (GOLD, shade(GOLD, 0.75)), 4, 0.3, 0.12, flat=False), (0, high * 0.5, d / 2 - 0.29))
    return high


def bent(s, line, radii, color, sides=7):
    """A claw or horn: a bar through a smooth line, its thickness given at each point."""
    return fit.bar(s, line, list(np.interp(np.arange(2 * len(line) - 1) / 2, np.arange(len(line)), radii)), color, sides, smooth=2)


def low_wall():
    """Eleven long and 3.6 high, two stout ends and one stone knocked out of its cap, so a shot goes through where a shoulder does not."""
    s = Shape()
    fit.block(s, (0, -1.2, 0), (11.4, 2.0, 2.9), DARK, 0.25)
    for k, x in enumerate((-3.4, -1.15, 1.15, 3.4)):
        high = (2.3, 2.3, 1.7, 2.3)[k]
        fit.block(s, (x, 0.8, 0), (2.22, high, 1.9), tone(IVORY, 0.04), 0.14, edge=0.92)
        for z in (-1, 1):  # leaning blades, as on every breast wall of the castle
            s.hull([(x + e, y, z * q) for e, y in ((-0.72, 1.1), (0.34, 1.1), (0.72, 0.5 + high), (-0.34, 0.5 + high)) for q in (0.9, 1.12)], (INDIGO, VIOLET)[k % 2])
        if k != 2:
            fit.block(s, (x, 3.02, 0), (2.24, 0.6, 2.5), tone(shade(STONE, 1.08), 0.04), 0.16)
    fit.block(s, (0.6, -0.1, 2.3), (1.9, 0.62, 1.5), shade(STONE, 1.02), 0.16, 24, 8, 5)  # the stone that is missing
    for x in (-5.1, 5.1):
        fit.block(s, (x, 0.6, 0), (1.7, 3.3, 2.5), shade(STONE, 1.1), 0.24, top=0.93)
        fit.block(s, (x, 3.75, 0), (1.95, 0.34, 2.75), GOLD, 0.1)
        s.hull([(x + a, y, b) for a, y, b in ((-0.8, 4.05, -1.1), (0.8, 4.05, -1.1), (-0.8, 4.05, 1.1), (0.8, 4.05, 1.1), (0, 5.5, 0))], INDIGO)
    return s


def bastion():
    """A turret's foot that was shot away: whole and 7.6 high on its left, down to a knee on its right. It bows towards +Z."""
    s, q = Shape(), np.random.default_rng(4)
    r, at = 7.4, curve(7.4)
    tops, wide = (7.4, 7.6, 6.9, 5.6, 4.1, 2.7), 2.15
    for k, top in enumerate(tops):
        a, b = (k - 3) * wide, (k - 2) * wide
        after = tops[k + 1] if k < 5 else 1.6
        slab(s, at, (a, b), (-1.2, 0.9), (-1.75, 1.55), DARK, (0.15, -0.2))
        y, row = 0.9, 0
        while y < top - 0.3:
            up = min(y + 1.55, top)
            cuts = (a, (a + b) / 2 + (0.35 if row % 2 else -0.3), b)
            for i, (u, v) in enumerate(zip(cuts, cuts[1:])):
                end = max(y + 0.5, up - (0 if up < top else q.uniform(0, 0.5) + (0.3 + 0.35 * (top - after)) * i))  # its broken edge steps down
                slab(s, at, (u + 0.03, v - 0.03), (y, end), (-1.2 - q.uniform(0, 0.14), 1.1 + q.uniform(0, 0.2)), tone(shade(IVORY, 0.93) if (row + k) % 3 else shade(STONE, 1.02), 0.05))
            y, row = up, row + 1
        if top > 5:
            slab(s, at, (a, b), (4.0, 4.42), (-1.5, 1.6), GOLD)
    for x in (-4.3, 0.1):  # slits to shoot through, dark
        lancet(s, at, x, 0.34, 1.9, 3.2, 3.75, (-1.5, 1.42), shade(DARK, 0.55))
        frame(s, at, x, 0.4, 1.9, 3.2, 3.75, 0.24, (1.1, 1.62), shade(STONE, 0.95), DARK)
    for x, high, back in ((-6.5, 9.8, 0.0), (-2.15, 8.3, 0.2)):  # the claws that held its roof
        p = [np.array(at(x, y, z)) for y, z in ((-0.8, 2.0), (3.0, 2.3), (6.4, 1.9), (high - 1, 0.7), (high + 0.6, -0.9 + back))]
        fit.bar(s, p, [0.85, 0.78, 0.66, 0.42, 0.06], shade(IVORY, 0.97), 6)
        fit.bar(s, [p[1] - (0, 0.25, 0), p[1] + (0, 0.25, 0)], 0.95, GOLD, 6)
    for x, z, w, turn in ((6.6, 1.4, 2.0, 20), (8.0, -1.6, 1.5, 55), (5.2, -4.2, 1.7, -30), (7.6, 0.9, 1.1, 70)):  # what fell from it
        fit.block(s, (x, -0.2 if w > 1.2 else 1.0, z), (w, w * 0.62, w * 0.75), tone(IVORY, 0.08), 0.2, turn, 9, 6)
    return s


def mantlet():
    """A siege shield that three men carry forward: planks faced with steel, bowed, two struts behind, teeth in the ground. It faces +Z."""
    s = Shape()
    for k, (x, turn) in enumerate(((-2.75, -20), (0, 0), (2.75, 20))):
        one, high = Shape(), 7.9 if k == 1 else 7.0
        for j in range(3):
            fit.block(one, (-0.94 + 0.94 * j, 0.25, -0.24), (0.9, high - 0.5, 0.3), fit.tone(fit.OAK_DARK), 0.05)
        one.hull([(a, y, z) for a, y in ((-1.42, 0.5), (1.42, 0.5), (-1.42, high - 0.9), (1.42, high - 0.9), (0, high)) for z in (-0.05, 0.2)], shade(STEEL, 0.62))
        one.hull([(a, y, z) for a, y in ((-1.08, 1.5), (1.08, 1.5), (-1.08, high - 1.5), (1.08, high - 1.5), (0, high - 0.8), (0, 0.9)) for z in (0.1, 0.36)], INDIGO if k == 1 else shade(INDIGO, 0.8))
        for y in (1.05, high - 1.25):
            fit.block(one, (0, y - 0.2, 0.3), (2.9, 0.42, 0.3), fit.IRON, 0.08)
            for a in (-1.1, 1.1):
                fit.rivet(one, (a, y, 0.45), 0.15)
        for e in (-1, 1):  # its edge, and a tooth under it
            one.hull([(e * a, y, z) for a, y in ((1.36, 0.3), (1.62, 0.3), (1.36, high - 0.9), (1.62, high - 0.8)) for z in (-0.12, 0.36)], GOLD)
            one.hull([(e * 0.8 + a, 0.6, z) for a in (-0.3, 0.3) for z in (-0.1, 0.2)] + [(e * 0.8, -1.1, 0.1)], fit.IRON)
        if k != 1:  # what hit it
            for a, y, long in ((-0.5, 3.2, 1.7), (0.05, 3.5, 2.1), (0.6, 3.4, 1.4)):
                one.hull([(a - 0.3, y - long / 2, 0.38), (a + 0.3, y + long / 2, 0.38), (a - 0.05, y, 0.43), (a + 0.14, y, 0.3), (a - 0.14, y, 0.3)], shade(fit.STEEL, 1.15))
        s.add(one, (x, 0, -abs(x) * 0.17), turn)
    fit.turned(s, (0, 4.1, 0.3), [(1.15, 0), (1.1, 0.2), (0.85, 0.3), (0.3, 0.75), (0.02, 1.35)], lambda i, k: shade(GOLD, 1.0 if k % 2 else 0.86) if i < 2 else shade(STEEL, 1.05 if k % 2 else 0.7), 8, pitch=90)
    for x in (-2.5, 2.5):
        fit.bar(s, [(x, 5.7, -0.7), (x * 1.15, -0.2, -4.0)], 0.27, fit.OAK, 6)
        fit.bar(s, [(x, 0.9, -0.7), (x * 1.13, 0.55, -3.7)], 0.2, fit.OAK_DARK, 6)
        fit.block(s, (x * 1.15, -0.5, -4.0), (0.9, 1.1, 0.9), fit.IRON, 0.12)
    return fit.bar(s, [(-2.6, 3.2, -2.1), (2.6, 3.2, -2.1)], 0.2, fit.OAK_DARK, 6)


def stakes():
    """A hedge of steel-shod stakes on a beam: nobody runs through it, everybody can shoot over it."""
    s = Shape()
    fit.block(s, (0, 1.35, 0), (9.6, 0.9, 0.9), fit.OAK_DARK, 0.12)
    for x in (-3.9, 0, 3.9):
        fit.block(s, (x, 1.28, 0), (0.5, 1.04, 1.04), fit.IRON, 0.08)
    for k in range(9):
        x, e = -4.4 + 1.1 * k, 1 if k % 2 else -1
        a, b = np.array((x - 0.12, -0.3, -1.9 * e)), np.array((x + 0.12, 3.9 + 0.3 * (k % 3), 2.05 * e))
        n = (b - a) / np.linalg.norm(b - a)
        fit.bar(s, [a, b - n * 1.2], 0.24, fit.tone(fit.OAK), 6)
        fit.bar(s, [b - n * 1.5, b - n * 1.05, b], [0.3, 0.27, 0.02], shade(fit.STEEL, 1.1), 6)
    return s


def pell():
    """A post to beat with a blade: banded oak bound with rope where it is hit, hacked thin at the neck, a shield on its arm."""
    s = Shape()
    fit.block(s, (0, -0.9, 0), (3.0, 1.4, 3.0), DARK, 0.3)
    fit.block(s, (0, 0.5, 0), (2.2, 0.5, 2.2), STONE, 0.2)
    fit.turned(s, (0, 0.8, 0), [(0.62, 0), (0.6, 1.4), (0.56, 3.6), (0.44, 4.3), (0.58, 4.9), (0.6, 6.2), (0.5, 6.4)], lambda i, k: shade(fit.OAK, (0.92, 1.0, 1.35, 1.35, 1.0, 0.8)[i] * (1.06 if k % 2 else 0.94)), 9)
    for y in (1.0, 5.75):
        fit.turned(s, (0, y, 0), [(0.7, 0), (0.72, 0.1), (0.72, 0.42), (0.68, 0.5)], fit.IRON, 9)
    for k in range(5):
        fit.turned(s, (0, 2.4 + 0.3 * k, 0), [(0.62, 0), (0.78, 0.1), (0.78, 0.2), (0.62, 0.3)], shade(fit.ROPE, 1.05 if k % 2 else 0.85), 9)
    fit.turned(s, (0, 7.15, 0), [(0.7, 0), (0.66, 0.35), (0.05, 1.5)], shade(fit.STEEL, 0.9), 8)
    fit.bar(s, [(-2.1, 5.35, 0), (2.4, 5.35, 0)], 0.26, fit.OAK_DARK, 6)
    shield(s, (1.6, 4.5, 0.36), 1.3)
    return fit.bar(s, [(-1.5, 5.3, 0.2), (-2.0, 5.0, 1.3), (-2.05, 4.9, 2.6)], [0.2, 0.17, 0.12], fit.tone(fit.OAK), 6)


def arms():
    """Where a company takes its arms on the way past: long blades in a double rail, shields on one side, swords on the other. Eleven long."""
    s = Shape()
    fit.block(s, (0, -0.8, 0), (11.0, 1.4, 3.2), DARK, 0.2)
    for k in range(9):
        fit.block(s, (-4.0 + k, 0.6, 0), (0.94, 5.0, 0.4), fit.tone(fit.OAK_DARK), 0.06)
    for x in (-4.9, 4.9):
        s.hull([(x + a, y, z) for a in (-0.45, 0.45) for y, z in ((0.4, -1.4), (0.4, 1.4), (6.6, -0.55), (6.6, 0.55))], shade(STONE, 1.08))
        fit.block(s, (x, 6.5, 0), (1.2, 0.36, 1.5), GOLD, 0.1)
        s.hull([(x + a, 6.8, z) for a in (-0.42, 0.42) for z in (-0.55, 0.55)] + [(x, 8.7, 0)], INDIGO)
    for z in (-0.62, 0.62):
        for y in (1.15, 5.0):
            fit.block(s, (0, y, z), (9.2, 0.34, 0.5), fit.OAK, 0.07)
    for k, x in enumerate((-3.75, -2.25, -0.75, 0.75, 2.25, 3.75)):  # halberds and pikes stand between the rails
        z = 0.62 if k % 2 else -0.62
        fit.bar(s, [(x, 0.6, z * 1.15), (x, 8.2, z * 1.15)], 0.12, fit.OAK_LIGHT, 6)
        s.hull([(x, 9.9, z * 1.15)] + [(x + a, y, z * 1.15 + b) for a, y, b in ((-0.24, 8.5, 0), (0.24, 8.5, 0), (0, 8.5, 0.1), (0, 8.5, -0.1), (-0.1, 7.9, 0), (0.1, 7.9, 0))], fit.EDGE)
        if k % 2:
            s.hull([(x + a, y, z * 1.15 + b) for a, y in ((0.05, 7.2), (0.05, 8.1), (1.0, 7.0), (1.15, 7.7), (0.95, 8.5)) for b in (-0.05, 0.05)], shade(fit.STEEL, 1.15))
            s.hull([(x - 0.05, 7.5, z * 1.15), (x - 0.05, 8.0, z * 1.15), (x - 0.9, 7.5, z * 1.15), (x - 0.1, 7.8, z * 1.15 + 0.08), (x - 0.1, 7.8, z * 1.15 - 0.08)], fit.STEEL)
    for x in (-3.0, 0, 3.0):
        shield(s, (x, 3.2, 1.0), 1.25, INDIGO if x else VIOLET)
    for x in (-3.0, -1.5, 0, 1.5, 3.0):
        fit.sword(s, (x, 1.0, -0.98), 180, grip=INDIGO)
    return s


def ammunition():
    """Shot in a pyramid, bolts as long as a man in their cradle, and two chests of heads."""
    s = Shape()
    fit.block(s, (0, -0.8, 0), (8.6, 1.2, 5.4), DARK, 0.2)
    ball = [(0.02, 0), (0.62, 0.22), (0.9, 0.86), (0.66, 1.46), (0.02, 1.72)]
    for lift, spots in ((0.4, [(x, z) for x in (0.2, 1.95, 3.7) for z in (-1.75, 0, 1.75)]), (1.65, [(x, z) for x in (1.07, 2.82) for z in (-0.88, 0.88)]), (2.9, [(1.95, 0)])):
        for x, z in spots:
            fit.turned(s, (x, lift, z), ball, lambda i, k, c=fit.tone(0x5C5670, 0.1): shade(c, 1.12 if k % 2 else 0.94), 7, yaw=x * 40)
    for x in (-0.85, 4.75):
        fit.block(s, (x - 0.06, 0.4, 0), (0.3, 0.55, 5.2), fit.OAK_DARK, 0.06)
    for z in (-2.0, 1.2):
        for x in (-3.9, -1.5):
            fit.block(s, (x, 0.4, z), (0.34, 3.0, 0.4), fit.OAK_DARK, 0.06)
        fit.block(s, (-2.7, 0.4, z), (2.7, 0.34, 0.4), fit.OAK_DARK, 0.06)
    for k, (x, y) in enumerate(((-3.3, 1.0), (-2.7, 1.0), (-2.1, 1.0), (-3.0, 1.52), (-2.4, 1.52), (-3.3, 2.04), (-2.7, 2.04), (-2.1, 2.04), (-3.0, 2.56), (-2.4, 2.56))):
        fit.bar(s, [(x, y, -2.5), (x, y, 1.6)], 0.22, fit.tone(fit.OAK_LIGHT), 6)
        fit.bar(s, [(x, y, 1.5), (x, y, 1.75), (x, y, 2.7)], [0.26, 0.3, 0.02], fit.EDGE if k % 3 else fit.STEEL, 4)
        s.hull([(x + a, y + b, z) for a, b in ((-0.3, 0), (0.3, 0), (0, 0.05)) for z in (-2.4, -1.6)], INDIGO)
    return s


def bolt_thrower():
    """A field engine that looks along +Z, its bow of steel nine across, a shield for whoever aims it. Its string is drawn and a bolt lies in it."""
    s = Shape()
    for x in (-1.5, 1.5):  # the carriage
        fit.block(s, (x, 1.35, -0.8), (0.6, 0.9, 8.4), fit.OAK_DARK, 0.1)
        fit.block(s, (x, 1.3, 3.1), (0.74, 1.0, 0.6), fit.IRON, 0.1), fit.block(s, (x, 1.3, -4.6), (0.74, 1.0, 0.6), fit.IRON, 0.1)
    for z in (2.2, -3.4):
        fit.block(s, (0, 1.45, z), (3.6, 0.6, 0.8), fit.OAK, 0.1)
        fit.bar(s, [(-2.6, 1.55, z), (2.6, 1.55, z)], 0.2, fit.IRON, 6)
        for x in (-2.35, 2.35):
            w = Shape()
            fit.hoop(w, (0, -0.24, 0), 1.24, 0.3, 0.48, fit.OAK, 14), fit.hoop(w, (0, -0.27, 0), 1.53, 0.1, 0.54, fit.IRON, 14)
            for k in range(6):
                t = k * math.pi / 3
                fit.bar(w, [(0, 0, 0), (math.sin(t) * 1.3, 0, math.cos(t) * 1.3)], 0.13, fit.OAK_LIGHT, 4)
            fit.turned(w, (0, -0.36, 0), [(0.36, 0), (0.42, 0.36), (0.36, 0.72)], GOLD, 8)
            fit.put(s, w, (x, 1.6, z), roll=90)
    fit.turned(s, (0, 2.0, 0), [(1.5, 0), (1.5, 0.3), (0.9, 0.5), (0.7, 1.5), (1.0, 1.9)], fit.IRON, 10)
    one = Shape()  # what turns on the pin, tipped up a little
    fit.block(one, (0, -0.4, -1.0), (1.2, 0.8, 9.6), fit.OAK, 0.12)
    for x in (-0.42, 0.42):
        fit.block(one, (x, 0.36, -1.0), (0.24, 0.3, 9.4), GOLD, 0.05)
    fit.block(one, (0, -0.7, 2.7), (2.8, 1.5, 1.3), fit.IRON, 0.16)
    for e in (-1, 1):  # two leaves of steel a side
        for lift, long, r in ((0, 1.0, 0.36), (0.42, 0.68, 0.28)):
            line = [(e * 1.0, lift, 2.9), (e * 2.6 * long, lift, 3.0), (e * 4.0 * long, lift, 2.2), (e * 4.8 * long, lift, 0.9)]
            fit.bar(one, line, [r, r * 0.95, r * 0.8, r * 0.5], shade(fit.STEEL, 1.05), 6)
        fit.bar(one, [(e * 4.75, 0.05, 0.95), (0, 0.45, -4.4)], 0.07, fit.ROPE, 4)
        fit.bar(one, [(e * 4.5, 0, 1.45), (e * 5.0, 0, 0.6), (e * 5.0, 0.4, 0.2)], [0.26, 0.2, 0.08], GOLD, 5)
        one.hull([(e * x, y, z) for x, y in ((0.75, -0.6), (2.9, -0.9), (3.2, 1.3), (2.5, 2.7), (0.75, 2.2)) for z in (1.6, 1.85)], shade(INDIGO, 0.9))  # the aimer's shield
        one.hull([(e * x, y, z) for x, y in ((0.6, 2.05), (2.5, 2.6), (2.5, 2.9), (0.6, 2.4)) for z in (1.5, 1.95)], GOLD)
        fit.block(one, (e * 0.95, -0.35, -4.9), (0.35, 0.7, 1.3), fit.IRON, 0.08)
    fit.bar(one, [(-1.7, 0, -5.0), (1.7, 0, -5.0)], 0.3, fit.OAK_DARK, 8)
    for e in (-1, 1):
        for t in (0, 60, 120):
            a = math.radians(t)
            fit.bar(one, [(e * 1.75, math.sin(a) * 1.15, -5.0 + math.cos(a) * 1.15), (e * 1.75, -math.sin(a) * 1.15, -5.0 - math.cos(a) * 1.15)], 0.12, fit.OAK_LIGHT, 5)
    fit.bar(one, [(0, 0.62, -4.3), (0, 0.62, 3.6)], 0.24, fit.OAK_LIGHT, 6)
    fit.bar(one, [(0, 0.62, 3.4), (0, 0.62, 3.8), (0, 0.62, 5.6)], [0.3, 0.42, 0.02], fit.EDGE, 4)
    for turn in (0, 120, 240):
        a = math.radians(turn)
        one.hull([(math.sin(a) * r, 0.62 + math.cos(a) * r, z) for r, z in ((0.2, -4.2), (0.62, -4.2), (0.2, -2.6))] + [(math.sin(a) * 0.2 + 0.05, 0.62 + math.cos(a) * 0.2, -3.4)], VIOLET)
    return fit.put(s, one, (0, 4.1, 0.2), pitch=-9)


def bell():
    """The mustering bell: cast bronze taller than a man, hung between two claws of the castle's stone, with an iron-shod ram to strike it."""
    s = Shape()
    fit.block(s, (0, -1.0, 0), (15.4, 1.7, 7.2), DARK, 0.3)
    fit.block(s, (0, 0.62, 0), (13.5, 0.4, 5.7), GOLD, 0.06)
    fit.block(s, (0, 0.95, 0), (13.8, 0.65, 6.0), shade(STONE, 1.08), 0.2)
    for e in (-1, 1):
        for z in (-1, 1):
            line = [(e * 5.8, 1.3, z * 1.9), (e * 6.5, 5.5, z * 1.5), (e * 6.4, 9.6, z * 0.95), (e * 5.2, 13.2, z * 0.6), (e * 3.4, 15.8, z * 0.3)]
            bent(s, line, [1.0, 0.9, 0.78, 0.6, 0.34], shade(IVORY, 1.0 if z > 0 else 0.94), 7)
        fit.turned(s, (e * 3.2, 15.4, 0), [(0.46, 0), (0.4, 0.5), (0.03, 2.4)], GOLD, 6)
        for y, x, w in ((4.6, 6.4, 5.0), (9.4, 6.4, 3.7)):
            fit.block(s, (e * x, y, 0), (2.1, 0.55, w), GOLD, 0.12)
        fit.block(s, (e * 6.35, 5.2, 0), (0.9, 4.2, 1.2), shade(DARK, 1.15), 0.15)
        s.hull([(e * (6.35 + a), y, z) for a, y, z in ((0.4, 6.0, -0.5), (0.4, 6.0, 0.5), (0.4, 8.8, 0), (0.4, 5.4, 0), (0.75, 7.0, 0))], INDIGO)
    fit.bar(s, [(-5.7, 12.4, 0), (5.7, 12.4, 0)], 0.62, fit.IRON, 8)
    for x in (-1.5, 1.5):
        fit.block(s, (x, 11.6, 0), (0.6, 1.6, 1.6), GOLD, 0.14)
    bronze = 0x8C6A3A
    rings = [(0.2, 9.6), (1.7, 8.6), (2.25, 5.8), (2.75, 4.2), (3.15, 3.6), (3.3, 3.75), (3.2, 4.3), (2.8, 5.1), (2.5, 6.2), (2.3, 7.8), (2.1, 9.2), (1.5, 10.1), (0.7, 10.5), (0.6, 11.6)]
    fit.turned(s, (0, 0, 0), rings, lambda i, k: shade(bronze, 0.45) if i < 4 else GOLD if i in (5, 9) else shade(bronze, 1.1 if k % 2 else 0.98), 20)
    for turn in range(0, 360, 60):  # shields cast in its side
        one = Shape()
        one.hull([(x, y, z) for x, y in ((-0.55, 8.6), (0.55, 8.6), (0.6, 7.6), (0, 6.7), (-0.6, 7.6)) for z in (2.0, 2.52)], shade(bronze, 1.35))
        s.add(one, yaw=turn)
    for z in (-2.9, -6.4):  # the ram, drawn level with the lip
        for x in (-0.5, 0.5):
            fit.chain(s, (x, 5.2, z), (x * 0.4, 12.0, -0.4 if z > -4 else -2.6), 0.42)
    fit.block(s, (0, 11.8, -1.6), (0.7, 0.7, 3.4), fit.IRON, 0.12)
    ram = Shape()
    fit.turned(ram, (0, 0, 0), [(0.5, 0), (0.62, 0.2), (0.62, 4.6), (0.5, 4.8)], lambda i, k: shade(fit.OAK, 1.08 if k % 2 else 0.92), 8)
    for y in (0.5, 3.5):
        fit.turned(ram, (0, y, 0), [(0.72, 0), (0.74, 0.1), (0.74, 0.5), (0.7, 0.6)], fit.IRON, 8)
    fit.turned(ram, (0, 4.4, 0), [(0.7, 0), (0.85, 0.2), (0.85, 0.7), (0.5, 1.0)], GOLD, 8)
    return fit.put(s, ram, (0, 4.7, -8.2), pitch=90)


def banner():
    """Heavy cloth on an iron yard, weighted with gold at its foot; the mast stands in a block of stone. It faces +Z."""
    s = Shape()
    fit.block(s, (0, -0.9, 0), (3.4, 1.6, 3.0), DARK, 0.26)
    fit.block(s, (0, 0.7, 0), (2.5, 1.5, 2.2), IVORY, 0.26, top=0.86)
    fit.turned(s, (0, 2.1, 0), [(0.72, 0), (0.72, 0.35), (0.36, 0.6)], GOLD, 8)
    fit.bar(s, [(0, 1.6, 0), (0, 15.4, 0)], [0.34, 0.26], fit.IRON, 7)
    fit.turned(s, (0, 15.2, 0), [(0.3, 0), (0.62, 0.3), (0.3, 0.7), (0.7, 1.4), (0.04, 3.6)], GOLD, 4)
    fit.bar(s, [(-3.0, 14.3, 0.45), (3.0, 14.3, 0.45)], 0.24, fit.IRON, 7)
    for e in (-1, 1):
        s.hull([(e * 3.0, 14.3 + a, 0.45 + b) for a, b in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))] + [(e * 4.0, 14.5, 0.45)], GOLD)
    n = 8
    for k in range(n):  # folds, deeper towards the foot, the hem cut to two points
        a, b = -2.6 + 5.2 * k / n, -2.6 + 5.2 * (k + 1) / n
        fold = lambda x, y: 0.62 + (0.26 + 0.035 * (14.5 - y)) * math.sin(x * 2.42 + 0.4) + 0.012 * (14.5 - y) ** 1.6  # noqa: E731
        hem = lambda x: 4.6 + 1.5 * (1 - abs(abs(x) / 2.6 - 0.62) / 0.62)  # noqa: E731
        for high, low in ((14.4, 10.6), (10.6, 0)):
            low_a, low_b = (low, low) if low else (hem(a), hem(b))
            pts = [(x, y, fold(x, y) + d) for x, y in ((a, high), (b, high), (a, low_a), (b, low_b)) for d in (0, 0.16)]
            s.hull(pts, shade(INDIGO, 1.12 if k % 2 else 0.92) if 0 < k < n - 1 else VIOLET)
        s.hull([(x, y + h, fold(x, y) + d) for x, y in ((a, hem(a)), (b, hem(b))) for h in (-0.2, 0.3) for d in (-0.1, 0.27)], GOLD)
    return s.add(star(1.5, (GOLD, IVORY), 8, 0.36, 0.5, flat=False), (0, 10.6, 1.12))


def helm(s, at, k=1.0, yaw=0, pitch=0):
    """A closed helm with two horns laid back, the head of every statue here."""
    one = Shape()
    fit.stack(one, (0, 0, 0), [(-0.1, 0.9, 0.95, 0.2), (0.15, 1.12, 1.25, 0.28), (0.75, 1.22, 1.36, 0.32), (1.25, 1.12, 1.26, 0.34), (1.6, 0.7, 0.86, 0.24), (1.74, 0.3, 0.4, 0.1)], MAIL)
    one.hull([(x, y, z) for x, y, z in ((-0.3, 1.5, 0.35), (0.3, 1.5, 0.35), (-0.5, 0.75, 0.62), (0.5, 0.75, 0.62), (0, 0.72, 0.98), (0, 0.0, 0.84), (-0.36, -0.05, 0.5), (0.36, -0.05, 0.5), (0, 1.3, 0.74))], shade(MAIL, 1.08))
    for e in (-1, 1):
        one.hull([(e * x, y, z) for x, y, z in ((0.1, 0.72, 0.99), (0.56, 0.84, 0.66), (0.54, 0.98, 0.64), (0.1, 0.86, 0.95), (0.3, 0.8, 0.5))], shade(DARK, 0.45))
        fit.bar(one, [(e * 0.5, 1.1, 0.1), (e * 1.05, 1.55, -0.2), (e * 1.15, 2.2, -0.75), (e * 0.8, 2.9, -1.35)], [0.27, 0.24, 0.16, 0.02], GOLD, 6)
    return fit.put(s, one, at, yaw, pitch, k=k)


def pauldron(s, at, e, k=1.0, lean=0):
    """Three plates over a shoulder, the uppermost with a ridge."""
    for q in range(3):
        w = 0.98 - 0.1 * q
        s.hull([(at[0] + e * x * k, at[1] + (y - 0.42 * q) * k, at[2] + z * k + lean) for x, y, z in
                ((-0.55, 0.5, 0), (0.1, 0.62, 0), (w, 0.0, w * 0.55), (w, 0.0, -w * 0.55), (-0.5, 0.0, w * 0.85), (-0.5, 0.0, -w * 0.85), (w * 0.9, -0.34, w * 0.6), (w * 0.9, -0.34, -w * 0.6), (-0.4, -0.3, w * 0.8), (-0.4, -0.3, -w * 0.8))], shade(MAIL, 1.1 - 0.09 * q))
    s.hull([(at[0] + e * x * k, at[1] + y * k, at[2] + z * k + lean) for x, y, z in ((-0.4, 0.45, 0.16), (-0.4, 0.45, -0.16), (0.8, 0.05, 0.16), (0.8, 0.05, -0.16), (0.55, 1.25, 0))], shade(MAIL, 1.16))


def limb(s, points, radii, color, sides=7):
    return fit.bar(s, points, radii, color, sides)


def chest(s, low, high, lean=(0.0, 0.0)):
    """Belt, waist and breastplate between two heights; lean is how far forward each end stands."""
    one, tall = Shape(), high - low
    fit.stack(one, (0, 0, 0), [(0, 1.9, 1.35, 0.4), (0.5, 1.7, 1.2, 0.4)], shade(DARK, 1.1))
    fit.stack(one, (0, 0, 0), [(0.5, 1.75, 1.25, 0.4), (1.2, 2.2, 1.6, 0.5), (tall - 0.9, 2.8, 1.8, 0.55), (tall - 0.3, 2.4, 1.5, 0.5), (tall, 1.1, 1.0, 0.3)], MAIL)
    one.hull([(x, y, z) for x, y, z in ((-1.05, tall - 0.8, 0.8), (1.05, tall - 0.8, 0.8), (-0.75, 1.1, 0.72), (0.75, 1.1, 0.72), (0, 0.75, 0.86), (0, tall - 1.1, 1.22), (0, tall - 0.5, 0.85))], shade(MAIL, 1.1))
    one.hull([(x, tall - 1.35 + y, 1.06 + z) for x, y in ((-0.42, 0), (0.42, 0), (0, 0.55), (0, -0.8)) for z in (-0.2, 0.2)], GOLD)
    return fit.put(s, one, (0, low, lean[0]), pitch=math.degrees(math.atan2(lean[1] - lean[0], tall)))


def cloak(s, rows, color=SLATE):
    """Carved folds. rows are (y, half width, z, how far its edges come forward) from the shoulders down."""
    n = 6
    for (y0, w0, z0, c0), (y1, w1, z1, c1) in zip(rows, rows[1:]):
        for k in range(n):
            pts = []
            for y, w, z, c in ((y0, w0, z0, c0), (y1, w1, z1, c1)):
                for t in (2 * k / n - 1, 2 * (k + 1) / n - 1):
                    q = z + c * t * t
                    pts += [(t * w, y, q), (t * w, y, q + 0.3)]
                m = (2 * k + 1) / n - 1
                pts.append((m * w, y, z + c * m * m - 0.16 * w))
            s.hull(pts, shade(color, 1.08 if k % 2 else 0.9))
    return s


def sentinel():
    """The king's watch: a knight at rest, both hands on the pommel of a blade as tall as its breast. It looks along +Z."""
    s = Shape()
    up, one = plinth(s, 6.4, 6.0, 3.4), Shape()
    for e in (-1, 1):
        x = e * 1.12
        one.hull([(x + e * 0.22 + a, y, z) for a, y, z in ((-0.5, 0, 1.5), (0.4, 0, 1.6), (-0.55, 0, -0.7), (0.55, 0, -0.7), (-0.42, 0.75, 0.2), (0.42, 0.75, 0.2), (-0.4, 0.75, -0.6), (0.4, 0.75, -0.6), (0, 0.4, 1.5))], shade(MAIL, 0.9))
        limb(one, [(x + e * 0.2, 0.5, -0.2), (x + e * 0.12, 1.6, -0.18), (x, 2.9, 0.0)], [0.46, 0.66, 0.5], MAIL)
        one.hull([(x + e * 0.02 + a, y, z) for a, y, z in ((-0.46, 2.6, 0.3), (0.46, 2.6, 0.3), (-0.42, 3.5, 0.3), (0.42, 3.5, 0.3), (0, 3.05, 0.95), (0, 3.9, 0.45), (0, 2.2, 0.5))], GOLD)
        limb(one, [(x, 2.9, 0), (x - e * 0.15, 4.0, 0), (x - e * 0.35, 5.0, 0)], [0.55, 0.76, 0.78], shade(MAIL, 0.94))
        for q in range(2):  # plates over the hip
            one.hull([(e * a, y - 0.75 * q, z) for a, y, z in ((0.35, 5.3, 0.75), (1.15, 5.3, 0.45), (0.3, 4.2, 1.02), (1.5, 4.2, 0.72), (0.35, 5.3, 0.4), (1.1, 5.3, 0.1), (0.35, 4.2, 0.72), (1.42, 4.2, 0.3))], shade(MAIL, 1.06 - 0.1 * q))
        one.hull([(e * a, y, z) for a, y, z in ((1.0, 5.3, 0.4), (1.0, 5.3, -0.5), (1.66, 3.9, 0.6), (1.66, 3.9, -0.7), (0.8, 5.3, 0), (1.3, 3.9, 0))], shade(MAIL, 0.98))
        limb(one, [(e * 1.55, 7.7, 0.0), (e * 1.95, 6.7, 0.3), (e * 1.85, 5.9, 0.75)], [0.5, 0.52, 0.42], shade(MAIL, 0.94))
        limb(one, [(e * 1.88, 5.95, 0.7), (e * 1.2, 5.65, 1.5), (e * 0.32, 5.62, 1.98)], [0.46, 0.44, 0.34], MAIL)
        one.hull([(e * 1.9 + a, 5.9 + b, 0.7 + c) for a, b, c in ((e * 0.7, -0.1, -0.35), (0, 0.45, 0), (0, -0.5, 0), (0, 0, 0.5), (-e * 0.2, 0, -0.45))], GOLD)
        one.hull([(e * a, y, z) for a in (-0.1, 0.52) for y, z in ((5.35 + 0.2 * (e > 0), 1.7), (5.35 + 0.2 * (e > 0), 2.45), (5.95 + 0.2 * (e > 0), 1.75), (5.9 + 0.2 * (e > 0), 2.35))], shade(MAIL, 1.04))
        pauldron(one, (e * 1.5, 7.95, 0), e, 1.15)
    one.hull([(x, y, z) for x, y, z in ((-0.4, 5.2, 0.85), (0.4, 5.2, 0.85), (-0.55, 2.4, 1.15), (0.55, 2.4, 1.15), (0, 1.9, 1.15), (-0.4, 5.2, 0.6), (0.4, 5.2, 0.6), (0, 1.9, 0.95))], SLATE)
    chest(one, 5.0, 8.6, (0, 0))
    cloak(one, [(8.3, 1.35, -0.75, 0.5), (5.4, 1.9, -1.15, 0.7), (2.4, 2.35, -1.5, 0.9), (0.0, 2.7, -1.75, 0.8)])
    z = 2.05  # the blade
    one.hull([(x, y, z + b) for x, y, b in ((-0.42, 0.9, 0), (0.42, 0.9, 0), (0, 0, 0), (-0.5, 4.1, 0), (0.5, 4.1, 0), (0, 4.1, 0.2), (0, 4.1, -0.2), (0, 0.9, 0.17), (0, 0.9, -0.17))], shade(STEEL, 0.92))
    fit.bar(one, [(-1.35, 4.5, z), (-0.7, 4.25, z), (0.7, 4.25, z), (1.35, 4.5, z)], [0.12, 0.25, 0.25, 0.12], GOLD, 6)
    fit.bar(one, [(0, 4.2, z), (0, 5.9, z)], 0.17, INDIGO, 6)
    fit.turned(one, (0, 6.05, z), [(0.2, 0), (0.42, 0.25), (0.2, 0.6)], GOLD, 7)
    fit.turned(one, (0, 8.35, 0), [(0.62, 0), (0.6, 0.5)], shade(DARK, 1.15), 8)
    helm(one, (0, 8.75, 0.12), 1.05, 0, 7)
    return fit.put(s, one, (0, up, -0.55), k=1.08)


def guard():
    """The wall that knelt: a knight on one knee behind a tower shield, blade drawn back to strike. The shield is real cover. It faces +Z."""
    s = Shape()
    up, one = plinth(s, 7.4, 7.6, 1.5, False), Shape()
    for g, z, c in ((1.0, 0.0, GOLD), (0.9, 0.16, INDIGO)):  # the shield stands on the stone, bowed round whoever is behind it
        for a, b in ((-2.5, -0.9), (-0.9, 0.9), (0.9, 2.5)):
            pts = []
            for x in (a, b):
                for y in (3.0 - 3.0 * g + 0.02, 6.4 * g - (0.5 if abs(x) > 1 else 0) + 0.25):
                    q = 2.6 - 0.11 * x * x + z
                    pts += [(x * g, y, q), (x * g, y, q - 0.3)]
            s_ = c if c == GOLD or a == -0.9 else shade(c, 0.82)
            one.hull(pts, s_)
    s_ = star(1.75, (GOLD, shade(GOLD, 0.72)), 4, 0.24, 0.3, flat=False)
    one.add(s_, (0, 3.55, 2.72))
    fit.turned(one, (0, 3.55, 2.8), [(0.55, 0), (0.5, 0.3), (0.03, 0.95)], shade(STEEL, 0.9), 6, pitch=90)
    for x, y, long in ((-1.7, 4.6, 2.0), (-1.35, 4.4, 1.5), (1.75, 1.7, 1.4)):  # where blades have met it
        one.hull([(x + a * 1.0, y + b, 2.79 - 0.11 * (x + a) ** 2 + c) for a, b, c in ((-0.35, -long / 2, 0), (0.35, long / 2, 0), (0.08, -0.05, 0.07), (-0.08, 0.05, 0.07), (0, 0, -0.1))], MAIL)
    # Left leg bent in front, right knee on the ground.
    limb(one, [(-0.95, 3.0, -0.5), (-1.15, 3.35, 0.9), (-1.15, 3.1, 1.5)], [0.78, 0.7, 0.55], shade(MAIL, 0.94))
    limb(one, [(-1.15, 3.0, 1.4), (-1.15, 1.7, 1.2), (-1.15, 0.4, 1.05)], [0.55, 0.64, 0.44], MAIL)
    one.hull([(-1.15 + a, y, z) for a, y, z in ((-0.5, 3.0, 1.5), (0.5, 3.0, 1.5), (0, 3.7, 1.4), (0, 3.1, 2.1), (0, 2.4, 1.8))], GOLD)
    one.hull([(-1.15 + a, y, z) for a, y, z in ((-0.5, 0, 0.5), (0.5, 0, 0.5), (-0.45, 0, 2.2), (0.45, 0, 2.2), (-0.4, 0.8, 0.7), (0.4, 0.8, 0.7), (0, 0.4, 2.3))], shade(MAIL, 0.9))
    limb(one, [(0.95, 3.0, -0.5), (1.2, 1.7, -0.3), (1.25, 0.55, 0.0)], [0.78, 0.72, 0.55], shade(MAIL, 0.94))
    limb(one, [(1.25, 0.6, 0.0), (1.25, 0.6, -1.3), (1.2, 0.7, -2.6)], [0.52, 0.6, 0.4], MAIL)
    one.hull([(1.25 + a, y, z) for a, y, z in ((-0.5, 0.1, 0.2), (0.5, 0.1, 0.2), (0, 1.1, 0.35), (0, 0.6, 0.8), (0, 0, 0.4))], GOLD)
    one.hull([(1.2 + a, y, z) for a, y, z in ((-0.4, 0.0, -2.5), (0.4, 0.0, -2.5), (-0.4, 1.2, -2.7), (0.4, 1.2, -2.7), (-0.4, 0, -3.1), (0.4, 0, -3.1), (0, 0.9, -3.3))], shade(MAIL, 0.9))
    for e in (-1, 1):
        for q in range(2):
            one.hull([(e * a, y - 0.55 * q, z + 0.1 * q) for a, y, z in ((0.4, 3.7, 0.55), (1.2, 3.6, 0.2), (0.45, 2.8, 1.05), (1.75, 2.8, 0.7), (0.4, 3.7, 0.1), (1.2, 3.6, -0.5), (1.7, 2.7, -0.5))], shade(MAIL, 1.04 - 0.1 * q))
    chest(one, 3.1, 6.7, (-0.5, 0.35))
    pauldron(one, (-1.5, 6.15, 0.35), -1, 1.1), pauldron(one, (1.5, 6.3, 0.1), 1, 1.2)
    limb(one, [(-1.7, 5.9, 0.4), (-2.05, 4.9, 0.9), (-1.2, 4.3, 2.0)], [0.5, 0.48, 0.38], MAIL)  # the arm in the shield
    limb(one, [(1.7, 6.1, 0.0), (2.75, 6.2, -0.8), (3.05, 6.5, -1.0)], [0.5, 0.5, 0.42], shade(MAIL, 0.94))  # the arm that strikes
    limb(one, [(3.0, 6.4, -1.0), (2.9, 7.5, -0.9), (2.75, 8.4, -0.7)], [0.46, 0.44, 0.34], MAIL)
    one.hull([(3.05 + a, 6.35 + b, -1.0 + c) for a, b, c in ((0.55, -0.1, -0.2), (0, -0.55, 0), (0, 0.45, 0), (0, 0, 0.5), (0, 0, -0.55))], GOLD)
    one.hull([(2.72 + a, 8.6 + b, -0.65 + c) for a in (-0.36, 0.36) for b in (-0.32, 0.36) for c in (-0.36, 0.36)], shade(MAIL, 1.04))
    a, way = np.array((2.72, 8.6, -0.65)), np.array((-0.34, 0.34, -0.88)) / np.linalg.norm((-0.34, 0.34, -0.88))  # the blade, laid back over the shoulder
    side = np.cross(way, (1, 0, 0)) / np.linalg.norm(np.cross(way, (1, 0, 0)))
    flat_ = np.cross(way, side)
    fit.bar(one, [a - way * 0.9, a + way * 0.6], 0.16, INDIGO, 6)
    fit.turned(one, a - way * 1.2 - (0, 0.2, 0), [(0.15, 0), (0.34, 0.2), (0.15, 0.45)], GOLD, 7)
    fit.bar(one, [a + way * 0.6 + side * 0.95, a + way * 0.65, a + way * 0.6 - side * 0.95], [0.1, 0.22, 0.1], GOLD, 6)
    one.hull([a + way * u + side * v + flat_ * w for u, v, w in ((0.7, 0.42, 0), (0.7, -0.42, 0), (0.7, 0, 0.16), (0.7, 0, -0.16), (4.6, 0.36, 0), (4.6, -0.36, 0), (4.6, 0, 0.12), (4.6, 0, -0.12), (5.6, 0, 0))], shade(STEEL, 0.95))
    cloak(one, [(6.5, 1.3, -0.5, 0.5), (3.6, 1.8, -1.6, 0.8), (1.2, 2.3, -2.4, 0.9), (0.0, 2.6, -3.0, 0.7)])
    fit.turned(one, (0, 6.5, 0.45), [(0.6, 0), (0.56, 0.5)], shade(DARK, 1.15), 8)
    helm(one, (0, 6.85, 0.62), 1.05, 0, 10)
    return fit.put(s, one, (0, up, 0.1), k=1.1)


def trophy():
    """What came over the wall once: its skull, chained to a block, with the three lances that ended it still standing in it. It looks along +Z."""
    s, bone = Shape(), 0xDDD3C4
    plinth(s, 8.0, 7.0, 2.9)
    o = np.array((0, 2.9, 0.2))

    def lump(pts, color=bone, both=True):
        for e in (-1, 1) if both else (1,):
            s.hull([o + (e * x, y, z) for x, y, z in pts], color)
    lump([(0, 0.7, -2.7), (2.0, 0.9, -2.2), (0, 3.7, -1.9), (1.5, 3.4, -1.7), (2.2, 2.2, -1.2), (0, 3.9, -0.3), (1.6, 3.4, -0.1), (2.1, 1.9, 0.0), (0, 1.0, 0.3)], shade(bone, 0.97))  # the brain case
    lump([(0, 3.8, -0.3), (1.75, 3.5, -0.3), (2.35, 2.9, 0.4), (1.9, 2.75, 0.9), (0, 3.2, 1.1), (0.3, 2.6, 1.1)], shade(bone, 1.05))  # brows
    lump([(0, 3.1, 0.9), (0.75, 2.7, 1.0), (0.85, 1.4, 0.9), (0, 1.2, 0.8), (0, 1.9, 4.1), (0.7, 1.55, 3.9), (0.75, 1.0, 3.8), (0, 0.9, 3.9)], bone)  # snout
    lump([(1.0, 1.5, 0.2), (2.1, 1.7, -0.6), (2.0, 1.1, -0.6), (0.7, 1.4, 2.4), (0.8, 0.95, 2.4), (1.5, 1.0, 0.6)], shade(bone, 0.92))  # cheeks
    lump([(1.0, 1.7, 0.75), (1.85, 1.95, 0.35), (1.8, 2.8, 0.6), (0.95, 2.65, 0.98), (1.3, 2.2, -0.2)], shade(DARK, 0.4))  # eyes
    lump([(0.16, 1.7, 3.95), (0.5, 1.5, 3.85), (0.2, 2.15, 3.3), (0.45, 1.9, 3.2)], shade(DARK, 0.4))
    lump([(0.5, 0.0, 3.6), (1.0, 0.0, 3.3), (1.9, 0.0, -0.6), (1.4, 0.0, -0.8), (0.5, 0.42, 3.6), (1.0, 0.42, 3.3), (1.95, 0.9, -0.7), (1.4, 0.8, -0.8)], shade(bone, 0.86))  # jaw
    for k in range(5):
        x, z = 0.72 + 0.12 * k, 3.6 - 0.62 * k
        lump([(x - 0.17, 1.1, z), (x + 0.17, 1.1, z), (x, 1.1, z + 0.2), (x, 1.1, z - 0.2), (x + 0.03, 0.3 if k else -0.05, z + 0.05)], shade(bone, 1.1))
    for e in (-1, 1):
        bent(s, [o + (e * x, y, z) for x, y, z in ((1.3, 3.1, -1.0), (2.9, 3.9, -1.9), (4.3, 4.0, -1.6), (4.9, 4.9, -0.2), (4.5, 6.3, 1.2))], [0.72, 0.62, 0.5, 0.32, 0.03], shade(DARK, 0.85), 7)
        for q, (x, y, z) in enumerate(((2.3, 3.62, -1.6), (3.5, 4.0, -1.85))):
            fit.bar(s, [o + (e * (x - 0.16), y - 0.05, z + 0.08), o + (e * (x + 0.16), y + 0.05, z - 0.08)], 0.74 - 0.08 * q, GOLD, 7)
        fit.chain(s, (e * 3.1, 2.8, 2.2), o + (e * 0.5, 2.6, 1.9), 0.5)
        fit.chain(s, (e * 3.3, 2.8, -2.2), o + (e * 0.4, 3.8, -1.2), 0.5)
        for z in (2.2, -2.2):
            fit.turned(s, (e * 3.2, 2.7, z), [(0.46, 0), (0.42, 0.3), (0.2, 0.55)], fit.IRON, 7)
    for foot, tip in (((0.5, 3.2, -0.8), (2.4, 9.4, -2.6)), ((-0.6, 3.3, -1.2), (-1.6, 10.2, -2.9)), ((0.1, 2.6, 0.7), (0.5, 8.2, 2.9))):
        a, b = o + foot, o + tip
        fit.bar(s, [a, b], 0.19, fit.tone(fit.OAK_DARK), 6)
        n = (b - a) / np.linalg.norm(b - a)
        fit.bar(s, [b - n * 0.1, b + n * 0.5, b + n * 0.9 + (0.12, 0, 0)], [0.19, 0.13, 0.02], fit.OAK_LIGHT, 5)
        fit.bar(s, [a + n * 0.5, a + n * 1.4], 0.27, fit.IRON, 6)
    return s


COVER = (("WD_LOW_WALL", low_wall), ("WD_BASTION", bastion), ("WD_MANTLET", mantlet), ("WD_STAKES", stakes), ("WD_PELL", pell), ("WD_ARMS", arms), ("WD_AMMUNITION", ammunition),
         ("WD_BOLT_THROWER", bolt_thrower), ("WD_BELL", bell), ("WD_BANNER", banner), ("WD_SENTINEL", sentinel), ("WD_GUARD", guard), ("WD_TROPHY", trophy))


# ---------------------------------------------------------------- the chasm
WATERS = (0x2A74A6, 0x3080B2, 0x3A8CBC, 0x4C9DC8)  # as the fountain and the sea


def ripple(a, r):
    """Height of the water at an angle and radius. It repeats every 15 degrees, so pieces join."""
    t = math.radians(a) * 24
    return 0.2 * math.sin(t + r * 0.35) + 0.1 * math.sin(2 * t - r * 0.22)


def water(angles, radii, keep=None):
    """The whole ring of water in one sheet, in the world's own axes about the castle: broad clean bands, deeper towards the banks."""
    s = Shape()
    at = lambda a, r: (hill.spot(np.zeros(2), r, a)[0], ripple(a, r), hill.spot(np.zeros(2), r, a)[1])  # noqa: E731
    for a, b in zip(angles, angles[1:]):
        for r, q in zip(radii, radii[1:]):
            if keep and not keep(a, b, r, q):
                continue
            pts = [at(a, r), at(b, r), at(b, q), at(a, q)]
            up = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[1] > 0
            s.poly(pts, [(0, 1, 2, 3) if up else (3, 2, 1, 0)], WATERS[max(0, 3 - int(abs((r + q) / 2 - 260) / 9))])
    return s


def spout():
    """A mouth in the castle rock, facing +Z, that lets the water of the wards out. y = 0 is the sill."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-4, -3.4, -5), (4, -3.4, -5), (-3.2, -2, 6), (3.2, -2, 6), (-4, -0.4, -5), (4, -0.4, -5), (-3.4, -0.4, 6.4), (3.4, -0.4, 6.4))], IVORY)
    for side in (-1, 1):
        s.hull([(side * x, y, z) for x, y, z in ((2.6, -1, -5), (4.6, -1, -5), (2.6, -1, 6.6), (3.8, -1, 6.6), (2.6, 4, -5), (4.6, 4, -5), (2.6, 1.6, 6.6), (3.8, 1.6, 6.6))], shade(STONE, 1.05))
        s.hull([(side * x, y, z) for x, y, z in ((3.2, 1, 5), (4.8, 1, 5), (3.2, 1, 7), (4.8, 1, 7), (4.6, 5, 8.6))], GOLD)
    return s.hull([(x, y, z) for x, y, z in ((-4.8, 4, -6), (4.8, 4, -6), (-4.8, 4, 1.6), (4.8, 4, 1.6), (0, 7.4, 0.6), (0, 7.4, -6))], IVORY)


FALL = 39.5


def chasm_way(side):
    """The way up out of the water on one side: a stair along the bank, then a deck that reaches the land outside. Drawn in the
    stair's own axes: it rises towards -Z from y = 0 at the bed. Returns the mesh, its place, yaw, and the points walked."""
    H, at = hill.HILL, hill.spot
    start, end, deck = at(H, 267, side * (62 if side > 0 else 69)), at(H, 271, side * 84.5), at(H, 281, side * 86.1)
    out_, along = (deck - H) / np.hypot(*(deck - H)), None
    along = np.array([out_[1], -out_[0]])
    top = max(ground(*(deck + out_ * u + along * v)) for u in np.arange(0, 17.1, 1.5) for v in np.arange(-9, 9.1, 3)) + 0.3
    rise, run, mid = top - hill.BED, float(np.hypot(*(end - start))), (start + end) / 2
    yaw = face(start - end)
    s = stair(run, rise, 19)
    t = math.radians(-yaw)

    def local(p):
        d = p - mid
        return np.array([d[0] * math.cos(t) + d[1] * math.sin(t), -d[0] * math.sin(t) + d[1] * math.cos(t)])
    plan = [local(deck + out_ * u + along * v) for u, v in ((-17, -9.4), (-17, 9.4), (17, 9.4), (17, -9.4))]
    prism(s, plan, (-10, rise - 3.2), DARK, (1.2, 0.2))
    prism(s, plan, (rise - 3.2, rise - 2), GOLD, (1, 1))
    prism(s, plan, (rise - 2, rise + 0.08), IVORY, (0.7, 0.7))
    m = local(deck)
    s.add(star(7.4, (GOLD, VIOLET), 8, 0.38, 0.12), (m[0], rise + 0.08, m[1]))
    for k in range(1, 4):  # and down again to the land outside
        steps = [local(deck + out_ * u + along * v) for u, v in ((15, -7.6 - k * 0.3), (15, 7.6 + k * 0.3), (16.8 + k * 2.2, 7.6 + k * 0.3), (16.8 + k * 2.2, -7.6 - k * 0.3))]
        prism(s, steps, (rise - 9, rise - 1.1 * k), shade(STONE, 1.1 - 0.05 * k))
    far = 1 if (deck + along - H) @ (end - deck) < (deck - along - H) @ (end - deck) else -1  # the side away from the stair
    line = [local(deck + out_ * u + along * v) for u, v in ((-16.4, -far * 8.8), (-16.4, far * 8.8), (13, far * 8.8))]
    for a, b in zip(line, line[1:]):
        breast(s, a, b, rise)
    for a in line:
        lathe(s, (a[0], rise, a[1]), [(1.5, -1), (1.5, 5), (2, 5.6), (2, 6.2), (0.05, 10)], lambda i, k: (IVORY, GOLD, GOLD, INDIGO)[i], 8)
    walk = [(*start, hill.BED), (*end, top), (*deck, top), (*(deck + out_ * 21), None)]
    return s, mid, yaw, walk


# ---------------------------------------------------------------- the set
def main():
    kit = Set("city_wayhaven_wards")
    kit.grade = th.inner  # castle and upper city share one scheme
    H, C, at = hill.HILL, hill.CROWN, hill.spot
    O, U, T = hill.OUTER_Y, hill.INNER_Y, hill.ROYAL_Y
    plan = json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))
    out = lambda a: at(np.zeros(2), 1, a)  # noqa: E731
    put = lambda mesh, p, yaw, y: kit.place(mesh, p[0], p[1], yaw, y=y)  # noqa: E731

    # Ward buildings.
    kit.mesh("WD_STAND_IN_BLADE", fit.sword(Shape()), solid=False)
    kit.mesh("WD_STAND_IN_SHIELD", fit.shield(Shape()), solid=False)
    kit.mesh("WD_STAND_IN_CRATE", fit.crate(Shape(), (0, 0, 0), 2.1), solid=False)
    kit.mesh("WD_RACK", rack())
    for slot, x, thing in RACK_SLOTS:
        kit.show("WD_RACK", slot, (x, 1.4, 0.42) if thing.endswith("BLADE") else (x, 1.9, 0.36), (1.3, 3.8, 0.8), thing, kind="weapon")
    for royal, name in ((False, "WD_JAMB"), (True, "WD_JAMB_ROYAL")):
        kit.mesh(name, jamb(royal))
    shells = {}
    for wide, royal in ((46, False), (46, True), (52, False), (52, True), (56, False)):
        name = f"WD_WALLS_{wide}{'_ROYAL' if royal else ''}"
        s, light = walls(wide, royal)
        shells[wide, royal] = fit.pieces(kit, name, s)
        if f"WD_LIGHT_{wide}_GLOW" not in kit.meshes:
            kit.mesh(f"WD_LIGHT_{wide}_GLOW", light, solid=False, effect="Lamp", emit=(0, 13, 1))
    kit.mesh("WD_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("WD_SKIFF", skiff(), solid=False)
    rows = {w["name"]: w for w in plan["wards"]}
    doors = {}
    for label, (name, wide, royal, roof, room, racks, loads) in BUILDINGS.items():
        host, kind = f"WD_{name}", "WD_JAMB_ROYAL" if royal else "WD_JAMB"
        floor, things, lamps = room()
        kit.mesh(host, floor)
        for made in fit.pieces(kit, f"{host}_INSIDE", th.settle_(things, fit.tree_of([floor], 0))):
            kit.fit(host, made, (0, FLOOR, 0))
        kit.mesh(f"{host}_INSIDE_GLOW", lamps, solid=False, effect="Lamp", emit=(0, 10, 3))
        kit.fit(host, f"{host}_INSIDE_GLOW", (0, FLOOR, 0))
        tops = fit.pieces(kit, f"{host}_ROOF", roof())
        for side_ in shells[wide, royal]:
            kit.fit(host, side_)
        kit.fit(host, f"WD_LIGHT_{wide}_GLOW")
        for side in (-1, 1):
            kit.fit(host, kind, (side * (wide / 2 - JAMB / 2), 0, FRONT))
        for top in tops:
            kit.fit(host, top)
        for x, z, turn in racks:
            kit.fit(host, "WD_RACK", (x, FLOOR, z), turn)
        for k, (x, y) in enumerate(loads):
            kit.show(host, f"SHELF_{k + 1}", (x, FLOOR + y, -6.2), (4.6, 2.8, 2.2), "WD_STAND_IN_CRATE", kind="stores")
        if name == "SMITH":
            kit.fit(host, "WD_FIRE_GLOW", (0, FLOOR + 2.9, -5.2), scale=0.7)
            kit.fit(host, "WD_FIRE_GLOW", (0, 46, -1), scale=1.7)
        if name == "MOUNTS":
            kit.fit(host, "WD_SKIFF", (14, FLOOR + 3.0, 1.4))
        row = rows[label]
        a = math.radians(row["yaw"])
        ahead, p = np.array([math.sin(a), math.cos(a)]), np.array(row["at"])
        put(host, p, row["yaw"], row["y"])
        doors[label] = (p, ahead)

    row = rows["Fate shrine"]
    kit.mesh("WD_SHRINE", shrine_floor())
    kit.mesh("WD_SHRINE_ARMS", shrine_arms())
    kit.mesh("WD_SHRINE_ROOF", shrine_roof(), solid=False)
    kit.mesh("WD_ALTAR", altar())
    kit.mesh("WD_SHRINE_CORE_GLOW", crystal(3, 13), solid=False, effect="Motes")
    kit.mesh("WD_SHRINE_RING", hoop(6.4, 0.7, 8), solid=False)
    kit.mesh("WD_SHRINE_WHEEL", hoop(9.8, 0.8, 12, flat=False), solid=False, anim="Strike")
    for part, y in (("WD_SHRINE_ARMS", 0), ("WD_SHRINE_ROOF", 38), ("WD_ALTAR", 0.2), ("WD_SHRINE_CORE_GLOW", 21), ("WD_SHRINE_RING", 21), ("WD_SHRINE_WHEEL", 21)):
        kit.fit("WD_SHRINE", part, (0, y, 0))
    put("WD_SHRINE", row["at"], row["yaw"], row["y"])

    # The training yard, on the second level under the ramp; the targets hang along the parapet, so nobody shoots towards the way up.
    p, along = hill.YARD
    kit.mesh("WD_YARD", yard())
    kit.mesh("WD_DUMMY", dummy())
    kit.mesh("WD_TARGET", target(), solid=False)
    for x in (-16, 0, 16):
        kit.fit("WD_YARD", "WD_TARGET", (x, 8, -10.6))
    for x in (-19, 19):
        kit.fit("WD_YARD", "WD_DUMMY", (x, 0.4, 1), 180)
        kit.fit("WD_YARD", "WD_RACK", (x, 0.4, 10.6), 180)
    put("WD_YARD", p, face(hill.SIDE * along[0] + hill.UP * along[1]) + 90, U)

    # Cover and the tools of war between the walls.
    for name, make in COVER:
        kit.mesh(name, fit.settle(make()))
    for floor_, group in GROUPS:
        for name, across, along_, (u, v) in group:
            put(name, hill.plan((across, along_)), face(hill.SIDE * u + hill.UP * v), O if floor_ == "O" else U)

    # The royal gardens.
    kit.mesh("WD_BED", planter())
    kit.mesh("WD_TREE", tree())
    kit.mesh("WD_TREE_LEAVES", tree_leaves(), solid=False, anim="Foliage", pivot=(0, 8, 0))
    kit.mesh("WD_FERN", fern(), solid=False, anim="Foliage")
    kit.mesh("WD_BLOOMS_GLOW", blooms(), solid=False, effect="Motes")
    kit.fit("WD_TREE", "WD_TREE_LEAVES")
    kit.fit("WD_BED", "WD_BLOOMS_GLOW")
    on = curve(BED_R)
    for k, a in enumerate((-88, 62, 86)):  # round the foot of the keep, on the third level
        p, turn = at(C, 104, a), face(out(a))
        put("WD_BED", p, turn, T)
        t = math.radians(turn)

        def there(x, q):
            u, _, v = on(x, 0, q)
            return p + np.array([u * math.cos(t) + v * math.sin(t), -u * math.sin(t) + v * math.cos(t)])
        trees = ((0, 0, 1.15),) if k % 2 == 0 else ((-7.2, 0, 0.9), (7, 0.4, 1.02))
        for x, q, size in trees:
            u = there(x, q)
            kit.place("WD_TREE", u[0], u[1], 70 * k + x * 9, y=T + 2.6, scale=size)
        for x, q, size in (((-8.4, -0.4, 1), (8.2, 0.6, 0.9)) if k % 2 == 0 else ((0, 0, 1.1),)):
            u = there(x, q)
            kit.place("WD_FERN", u[0], u[1], 47 * k + x * 5, y=T + 2.7, scale=size)

    # The way up, paved. It is broken only where it runs through the prow, whose tunnels are paved themselves.
    def road(name, rows_, level, high=0.3):
        way(kit, name, [(*hill.plan(q[:2]), q[2]) for q in rows_], level, high)
    road("WD_WAY_ENTRY", ((103.5, -179, 11), (88, -178, 10), (60, -184, 9.5), (17, -187, 9)), O)
    road("WD_WAY_GUARDS", ((103, -170, 9), (128, -152, 7), (147, -137, 5.5), (160, -116, 6), (170, -95, 6), (184, -70, 7), (196, -34, 6), (198, 4, 5)), O, 0.24)  # a side way lies a little under the one it leaves
    road("WD_WAY_ARMOURY", ((-17, -187, 9), (-50, -183, 9), (-90, -171, 9), (-116, -148, 9.5), (-123, -120, 10)), O)
    road("WD_WAY_SMITH", ((-155, 11.4, 9), (-146, 6, 9), (-134, -20, 9), (-108, -78, 9), (-88, -109, 9), (-60, -127, 8.6), (-22, -137, 9)), U)
    road("WD_WAY_YARD", ((22, -137, 9), (36, -128, 9), (49, -106, 10)), U)
    road("WD_WAY_ROYAL", ((114, 20, 9), (98, 23, 9), (80, 19, 8), (66, 15, 6.6), (54, 12, 4)), T)
    road("WD_WAY_STORES", ((98, 22, 8), (118, 42, 7), (132, 74, 7), (140, 102, 6)), T, 0.24)
    road("WD_WAY_ROOMS", ((-49, 12.5, 3.6), (-71, 29, 5), (-96, 43, 6.6), (-122, 62, 7), (-136, 90, 7), (-122, 116, 5)), T)

    # The light lifts, where the outline had them.
    kit.mesh("WD_LIFT", lift_pad())
    kit.mesh("WD_LIFT_GLOW", lift_light(), solid=False, effect="Lamp", emit=(0, 6, 0))
    kit.mesh("WD_LIFT_RING", hoop(5.2, 0.6, 6), solid=False, anim="Spin")
    kit.fit("WD_LIFT", "WD_LIFT_GLOW")
    kit.fit("WD_LIFT", "WD_LIFT_RING", (0, 12.5, 0))
    low, high = hill.LIFTS
    put("WD_LIFT", low, face(out(28)), ground(*low))  # turned so the ways pass between its arms
    put("WD_LIFT", high, face(out(17)), U)

    # The chasm.
    radii = np.arange(228, 293, 8.0)
    wet = {}

    def level(a, r):
        return wet.setdefault((a, r), ground(*at(H, r, a)))

    def keep(a, b, r, q):
        near = [at(H, e, f) for e in (r, q) for f in (a, b)]
        if min(np.hypot(*(n - hill.FORT)) for n in near) > 108 and r >= 292:
            return False
        return r < 292 or min(level(x, y) for x in (a, b) for y in (r, q)) < hill.WATER + 1.5
    ring = water(np.arange(52.5, 367.6, 2.5), radii).add(water(np.arange(7.5, 52.6, 2.5), np.arange(228, 397, 8.0), keep))
    running.mesh(kit, "WD_WATER", ring, smooth=60, effect="Water", emit=(0, 0.5, 260))
    put("WD_WATER", H, 0, hill.WATER + 0.4)
    # Three rings of marks turn about the castle at their own speeds: broad pale water, low waves, and foam in front.
    for name, marks, high, period in (("WD_FOAM", running.current(238, 274, 74, (9, 26), (0.18, 0.42), running.FOAM), 0.78, 170), ("WD_SHEEN", running.current(236, 278, 46, (28, 70), (1.0, 2.4), 0x5AAAD0, seed=5), 0.74, 270),
                                      ("WD_WAVES", running.current(236, 276, 52, (18, 40), (0.8, 1.4), (0x5AAAD0, 0x9AD6E8), 0.16, seed=6), 0.7, 205)):
        running.turning(kit, name, -period)
        running.mesh(kit, name, marks, smooth=60)
        put(name, H, 0, hill.WATER + high)
    kit.mesh("WD_SPOUT", spout())
    running.fall(kit, "WD_FALL", (0, 0.4, 4.5), out=6.5, drop=FALL + 0.4, wide=5.6, thick=6, piece="SHEET", land=3.7)
    running.mesh(kit, "WD_FALL", smooth=70, effect="Fall", emit=(0, -FALL + 1, 12))
    kit.fit("WD_SPOUT", "WD_FALL")
    for a in (-19, 71, -108, 161):
        put("WD_SPOUT", at(H, 228, a), face(out(a)), 292)
    walks = {}
    for side, name in ((-1, "WD_CHASM_STAIR_WEST"), (1, "WD_CHASM_STAIR_EAST")):
        s, p, turn, walks[name] = chasm_way(side)
        kit.mesh(name, s)
        put(name, p, turn, hill.BED)
    kit.free(*kit.meshes)  # all of it stands at the height castle_hill.py gives
    for name, walk in walks.items():
        print("WALK", name, [tuple(None if v is None else round(float(v), 1) for v in q) for q in walk])
    for label, (p, ahead) in doors.items():
        print("DOOR", label, [round(float(v), 1) for v in (*(p + ahead * (FRONT + 10)), *p)])

    eye = lambda p, y, to, h: ((p[0], y, p[1]), (to[0], h, to[1]))  # noqa: E731
    for label, side in (("Barracks", 14), ("Royal smith", 9), ("Mounts and skiffs", -12), ("Royal rooms", 10), ("Royal armoury", -9), ("Storehouse", 8), ("Granary", 8), ("Guest rooms", -10), ("Wardens' hall", 12)):
        p, ahead = doors[label]
        across, y = np.array([ahead[1], -ahead[0]]), rows[label]["y"]
        eye_ = p + ahead * 9.6 + across * side * 0.45
        kit.view("in_" + label.split()[-1].strip("'").lower(), *eye(eye_, y + 7.5, p - ahead * 5 - across * side * 0.75, y + 4.5))
    kit.view("chasm", *eye(at(H, 250, 56), 266, at(H, 274, 84), 268))
    kit.view("chasm_west", *eye(at(H, 312, -80), 284, at(H, 270, -84), 268))
    kit.view("deck", *eye(at(H, 283, 88), 295, at(H, 268, 70), 258))
    kit.view("lift", *eye(low + (22, 18), 270, low, 268))
    kit.finish()


if __name__ == "__main__":
    main()
