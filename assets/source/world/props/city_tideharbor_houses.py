"""Tideharbor's houses: homes, shops, workshops, stores, two inns, the shrine and the guard houses, one for every lot of the plan.

The people here put a tide where they want it and it stays. So every house wears a ribbon of held water round its eaves and between its
floors, and its roof is something the sea makes: a scallop, a row of sails, a breaking wave, a whelk, an upturned hull. Walls are white,
coral and sea green under brass and pale ribs that curl over like a crest; windows are round.

One shell of separate walls (floor, back, two sides, lintel) serves every building that can be entered, scaled to its lot. Homes that stay
shut are one closed mesh. Storeys and roofs all share one outline, so few meshes make rows in which no neighbours match.

A lot's middle is x = 0, z = 0; +Z faces the street; y = 0 is the floor. The floor stands just over the highest ground under the house and
the footing goes far below it. Where the street lies lower, steps run down to it, straight or along the front, and on into the ground.
Places come from continent/tideharbor.json (tools/build_world_plan.py) and are never written here.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground, turn
from palettes import TOWNS, WARM
from city_wayhaven_trades import cut_box, disc, plate, slab
from town_wayhaven import lathe, shade

P = TOWNS["tideharbor"]
PALE, FOOT, STONE, BRASS, DEEP, WOOD, LIGHT = (P[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
CREAM, FOAM, SHELL, MIST = P["WALLS"]
TERRA, NAVY, TEAL, RUST = P["ROOFS"]
CORAL, AMBER = P["ACCENT"]
PANE = 0xDDA860  # a lit pane that is not Neon
KELP = 0x4F8A6B
WIDE, DEEP_LOT = 28, 22  # what the shell is drawn for
W, ZF, ZB = 13.4, 10.2, -10.8  # outer faces of the walls: half width, front, back
MID = (ZF + ZB) / 2
T = 16.7  # top of the ground floor
LIP = 10.9  # front edge of the floor slab, where steps begin
DOOR, HEAD = 4.6, 12.7  # half the doorway, and its height
SIDE_X = 8.5  # middle of the wall beside a door, and of its window
RISE, RUN = 1.15, 1.5
rng = np.random.default_rng(17)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- small builders
def quad(s, pts, color, ref):
    """One face that looks away from ref, whichever way its corners were given."""
    p = np.array(pts, float)
    n = sum((np.cross(a - p[0], b - p[0]) for a, b in zip(p[1:], p[2:])), np.zeros(3))
    return s.poly(p, [tuple(range(len(p)))] if n @ (p.mean(0) - np.array(ref, float)) > 0 else [tuple(range(len(p)))[::-1]], color)


def skin(s, rows, color, ref):
    """A surface over rows of points. ref is a point it looks away from, or a function of a face's middle that gives one."""
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(len(a) - 1):
            pts = [a[j], a[j + 1], b[j + 1], b[j]]
            m = np.mean(np.array(pts, float), 0)
            quad(s, pts, color(i, j) if callable(color) else color, ref(m) if callable(ref) else ref)
    return s


def face_box(s, x, y, z, color, bevel=0.0):
    """A block on a wall that faces +Z: z is (wall, front). Its back is left out, and its under side where it is thin."""
    b = [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0])]
    f = [(x[0] + bevel, y[0] + bevel, z[1]), (x[1] - bevel, y[0] + bevel, z[1]), (x[1] - bevel, y[1] - bevel, z[1]), (x[0] + bevel, y[1] - bevel, z[1])]
    keep = 5 if z[1] - z[0] > 0.8 else 4
    return s.poly(b + f, [(4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 1, 5, 4)][:keep], [color, shade(color, 0.95), shade(color, 1.05), shade(color, 0.95), shade(color, 0.88)][:keep])


def crests(s, x, y, high, z, color, count, amp=0.8, low=False):
    """A moulding whose upper edge is a row of small breaking waves. Its top is left out where it hangs over everybody's head."""
    cuts, line = np.linspace(*x, count * 3 + 1), (0, 0.38, 1)
    tops = [y + high + amp * line[k % 3] for k in range(len(cuts))]
    for k in range(len(cuts) - 1):
        (a, b), (p, q) = cuts[k:k + 2], tops[k:k + 2]
        if k % 3 == 2:  # the breaking side falls straight
            q = y + high
        s.poly([(a, y, z[1]), (b, y, z[1]), (b, q, z[1]), (a, p, z[1]), (b, q, z[0]), (a, p, z[0])], [(0, 1, 2, 3), (3, 2, 4, 5)][:1 + low], [color, shade(color, 1.05)][:1 + low])
    return s.poly([(x[0], y, z[0]), (x[1], y, z[0]), (x[1], y, z[1]), (x[0], y, z[1])], [(0, 1, 2, 3)], shade(color, 0.85))


def scales(s, x, y, z, wide, high, colors, skip=None):
    """Lapped tiles with cut corners, like a fish's, on a wall that faces +Z."""
    for row in range(max(1, round((y[1] - y[0]) / high))):
        step = (y[1] - y[0]) / max(1, round((y[1] - y[0]) / high))
        low, n = y[0] + row * step, max(1, round((x[1] - x[0]) / wide))
        w = (x[1] - x[0]) / n
        for k in range(n + row % 2):
            l, r = x[0] + (k - 0.5 * (row % 2)) * w, x[0] + (k + 1 - 0.5 * (row % 2)) * w
            l, r = max(l, x[0]) + 0.06, min(r, x[1]) - 0.06
            top = min(low + step * 1.35, y[1])
            if r - l < 0.4 or (skip and skip((l + r) / 2, low + step / 2)):
                continue
            c, e, m = tone(colors[int(rng.integers(len(colors)))], 0.05), (r - l) * 0.27, low + step * 0.36
            s.poly([(l, top, z + 0.05), (l, m, z + 0.36), (l + e, low, z + 0.46), (r - e, low, z + 0.46), (r, m, z + 0.36), (r, top, z + 0.05), (l + e, low, z), (r - e, low, z)],
                   [(0, 1, 2, 3, 4, 5), (2, 6, 7, 3)], [c, shade(c, 0.8)])
    return s


def fan(s, at, r, n, colors, span=170, thick=0.5, bulge=0.6, yaw=0, back=False, lean=0.0):
    """A scallop that stands on its hinge and faces +Z. lean tips its rim forward."""
    one, step = Shape(), math.radians(span) / n

    def p(a, q, z):
        return (math.sin(a) * q, math.cos(a) * q, z + lean * q / r)
    for k in range(n):
        a = -math.radians(span) / 2 + k * step
        e = [p(a, r * 0.95, thick * 0.5), p(a + step * 0.3, r * 1.02, thick + bulge), p(a + step * 0.7, r * 1.02, thick + bulge), p(a + step, r * 0.95, thick * 0.5)]
        c = tone(colors[k % len(colors)], 0.03)
        o = (0, 0, thick)
        one.poly([o, *e], [(0, 2, 1), (0, 3, 2), (0, 4, 3)], [shade(c, 0.93), c, shade(c, 0.87)])
        b = [p(a, r * 0.95, 0), p(a + step * 0.5, r * 1.02, 0), p(a + step, r * 0.95, 0)]
        one.poly([*e, *b], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 6, 5)], shade(c, 1.06))
        if back:
            one.poly([(0, 0, 0), *b], [(0, 1, 2), (0, 2, 3)], shade(c, 0.8))
    one.hull([(math.sin(t) * r * 0.17, math.cos(t) * r * 0.17, z) for t in np.linspace(-2, 2, 5) for z in (0, thick + 0.5)], BRASS)
    return s.add(one, at, yaw)


def porthole(s, x, y, r, z=0.0, frame=PALE, rim=BRASS, pane=None, sides=10, bars=True):
    """A round window in a wall that faces +Z at z. The pane is baked in only where it does not glow."""
    ring = [2 * math.pi * (k + 0.5) / sides for k in range(sides)]
    rows = [[(x + math.sin(a) * q, y + math.cos(a) * q, z + d) for a in [*ring, ring[0]]] for q, d in ((r + 0.95, -0.05), (r + 0.6, 0.65), (r, 0.18))]
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(sides):
            c = (frame, rim)[k]
            s.poly([b[j], a[j], a[j + 1], b[j + 1]], [(3, 2, 1, 0)], c if j % 2 else shade(c, 0.93))
    if pane:
        s.poly([(x + math.sin(a) * r, y + math.cos(a) * r, z + 0.12) for a in ring], [tuple(range(sides))[::-1]], pane)
    if bars:  # the glazing bars ride like a swell
        for q in (-0.34, 0.34):
            pts = [(-0.93, q), (-0.3, q + 0.16), (0.3, q - 0.12), (0.93, q + 0.04)]
            s.poly([(x + a * r, y + b * r + d, z + 0.3) for a, b in pts for d in (0, 0.2)], [(k, k + 2, k + 3, k + 1) for k in (0, 2, 4)], DEEP)
    return s


def light(s, x, y, r, z=0.0, color=WARM, sides=10):
    return s.poly([(x + math.sin(2 * math.pi * (k + 0.5) / sides) * r, y + math.cos(2 * math.pi * (k + 0.5) / sides) * r, z + 0.14) for k in range(sides)], [tuple(range(sides))[::-1]], color)


def crest(s, at, points, wide, color=PALE, tip=BRASS, yaw=0):
    """A rib that climbs a wall and curls over at its top. points are (y, out, depth); it faces +Z."""
    one, n = Shape(), len(points)
    rows = []
    for k, (y, q, d) in enumerate(points):
        w = wide * (1 - 0.7 * (k / (n - 1)) ** 2) / 2
        rows.append([(-w, y, q - d), (-w * 0.7, y, q), (w * 0.7, y, q), (w, y, q - d)])
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        c = tip if k >= n - 2 else tone(color, 0.03)
        m = np.mean(np.array(a + b), 0)
        for j in range(3 if k < n - 5 else 4):  # against the wall it needs no back
            quad(one, [a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]], shade(c, 0.93) if j % 2 == 0 else c, m)
    quad(one, rows[-1], tip, np.mean(np.array(rows[-2]), 0))
    return s.add(one, at, yaw)


CURL = [(-3, 1.6, 2.4), (6, 0.7, 1.4), (12.5, 1.0, 1.3), (15.6, 2.2, 1.5), (17.2, 3.6, 1.1), (16.3, 4.7, 0.3)]


def bush(s, at, r, color, leaves=4):
    """Sea grass and coral as people keep it in a pot."""
    for k in range(leaves):
        a = 2 * math.pi * k / leaves + 0.4
        s.hull([(at[0] + math.sin(a + d) * q * r, at[1] + h * r, at[2] + math.cos(a + d) * q * r) for d, q, h in ((-0.7, 0.4, 0), (0.7, 0.4, 0), (0, 0, 0.4), (0.1, 0.95, 1.1), (0, 1.15, 2 + 0.2 * (k % 3)))], tone(color, 0.12))
    return s


def pot(s, at, r=1.2, color=KELP):
    lathe(s, at, [(r * 0.6, 0), (r, r * 0.5), (r * 0.8, r * 1.1), (r * 1.05, r * 1.3)], lambda i, k: (DEEP, TERRA, PALE)[i], 6)
    return bush(s, (at[0], at[1] + r * 1.25, at[2]), r, color)


def rail(s, a, b, high=3.2, color=PALE, bar=BRASS):
    """Posts and two bars from a to b, both on one level."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, round(np.linalg.norm(b - a) / 6))
    for k in range(n + 1):
        p = a + (b - a) * k / n
        s.hull([(p[0] + x * q, p[1] + y, p[2] + z * q) for y, q in ((0, 0.42), (high + 0.35, 0.26)) for x in (-1, 1) for z in (-1, 1)], color)
    for y, t in ((high - 0.2, 0.45), (high * 0.5, 0.3)):
        s.beam(a + (0, y, 0), b + (0, y, 0), t, bar)
    return s


# ---------------------------------------------------------------- walls
def around(make):
    """The two sides and the back of a house from make(width, name), each drawn facing +Z on z = 0."""
    s = Shape()
    long = ZF - ZB
    s.add(make(long - 0.4, "side"), (W, 0, MID), 90)
    s.add(make(long - 0.4, "side"), (-W, 0, MID), -90)
    return s.add(make(2 * W - 0.4, "back"), (0, 0, ZB), 180)


def foot(s, w=13.8, front=LIP, back=-11.3, down=-21):
    """Dark stone from the floor deep into the hill. Where the ground falls away it shows the lines that old tides left on it."""
    s.hull([(x * (w - 0.35), y, z) for x in (-1, 1) for z in (front - 0.45, back + 0.4) for y in (down, -0.9)], FOOT)
    s.hull([(x * w, y, z) for x in (-1, 1) for z in (front, back) for y in (-1.0, -0.05)], PALE)
    for wide, at, yaw in ((2 * w, (0, 0, front - 0.45), 0), (2 * w, (0, 0, back + 0.4), 180), (front - back, (w - 0.35, 0, (front + back) / 2), 90), (front - back, (0.35 - w, 0, (front + back) / 2), -90)):
        one, h = Shape(), wide / 2 - 0.5
        n = 4 if wide > 25 else 3
        for k in range(n):
            a, b = -h + 2 * h * k / n, -h + 2 * h * (k + 1) / n
            face_box(one, (a + 0.1, b - 0.1), (-4.6, -1.2), (0, rng.uniform(0.3, 0.55)), tone(shade(STONE, 0.8), 0.09), 0.2)
        face_box(one, (-h, h), (-6.4, -5.3), (0, 0.5), shade(FOAM, 0.75), 0.12)
        face_box(one, (-h, h), (-9.7, -8.8), (0, 0.45), shade(TEAL, 0.72))
        face_box(one, (-h, h), (-13.6, -12.8), (0, 0.5), shade(FOOT, 1.5))
        s.add(one, at, yaw)
    for x in (-1, 1):  # buttresses at the corners, like the fenders of a quay
        for z in (front - 1.1, back + 1.1):
            s.hull([(x * (w - 1.6 + a), y, z + b * (1 if z > 0 else -1)) for y, q in ((down, 2.3), (-1.1, 1.95)) for a in (0, q) for b in (-0.6, q - 0.7)], tone(shade(STONE, 0.7)))
    return s


def base():
    """Footing and floor of the shell."""
    s = foot(Shape())
    for i in range(7):  # boards laid towards the street, with a brass line between the pairs
        a, b = -12.3 + 24.6 * i / 7, -12.3 + 24.6 * (i + 1) / 7
        slab(s, (a + 0.07, b - 0.07), (-0.5, 0.02 if i % 2 else 0.05), (ZB + 1, LIP - 0.3), tone(PALE if i % 2 else shade(CREAM, 0.88), 0.04))
    return s


def wall_dress(one, h, color, low=0.3, high=T, window=None):
    """What every outer wall of a ground floor wears between its corners."""
    face_box(one, (-h, h), (low, 1.7), (0, 0.6), DEEP, 0.12)
    for (y0, y1), n in (((1.8, 6.6), 3), ((6.7, 11.4), 3 if window else 2)):
        for k in range(n):
            a, b = -h + 2 * h * k / n, -h + 2 * h * (k + 1) / n
            if not window or abs((a + b) / 2) > 1:
                a, b = (a, min(b, -window[1] - 0.5)) if window and a < 0 else (max(a, window[1] + 0.5), b) if window else (a, b)
                face_box(one, (a + 0.09, b - 0.09), (y0, y1), (0, rng.uniform(0.16, 0.38)), tone(color, 0.045), 0.16)
    return crests(one, (-h, h), 11.6, 0.8, (0, 0.6), PALE, 4, 0.7)


def side(color):
    """A side wall of the shell: the same on both faces, so one mesh serves both ends. Its front edge is a crest."""
    s = Shape()
    slab(s, (-0.5, 0.5), (0.03, T - 0.03), (ZB + 0.05, ZF - 0.05), shade(color, 0.9))
    h = (ZF - ZB) / 2 - 0.5
    for f in (-1, 1):
        one = Shape()
        wall_dress(one, h, color, window=(0, 2.6))
        porthole(one, 0, 6.8, 2.0, 0.02, pane=PANE, sides=8)
        scales(one, (-h, h), (13.4, T - 0.5), 0, 3.9, 2.8, (shade(color, 0.88), shade(FOAM, 0.9)))
        s.add(one, (0.5 * f, 0, MID), 90 * f)
    return crest(s, (0, 0, ZF - 0.1), CURL, 1.7)


def back():
    s, h = Shape(), 12.3
    slab(s, (-h, h), (0.03, T - 0.03), (ZB, ZB + 0.9), shade(CREAM, 0.9))
    one = Shape()
    wall_dress(one, h, CREAM)
    scales(one, (-h, h), (13.4, T - 0.4), 0, 4.1, 3, (TEAL, shade(TEAL, 0.9)))
    s.add(one, (0, 0, ZB + 0.9))
    one = Shape()
    wall_dress(one, h, MIST, window=(0, 5.2))
    for x in (-3.2, 3.2):
        porthole(one, x, 7, 1.7, 0.02, pane=PANE, sides=8)
    return s.add(one, (0, 0, ZB), 180)


def lintel():
    """Over the open front. It and the walls are apart, so the way in stays open."""
    s, h = Shape(), 12.3
    slab(s, (-h, h), (HEAD, T - 0.03), (ZF - 1, ZF), shade(CREAM, 0.95))
    slab(s, (-h, h), (HEAD - 0.35, HEAD + 0.6), (ZF - 1.2, ZF + 0.35), PALE)
    for q in (0, 180):
        one = Shape()
        crests(one, (-h, h), HEAD + 0.7, 0.9, (0, 0.55), CORAL, 6, 0.9)
        face_box(one, (-h, h), (T - 1.5, T - 0.7), (0, 0.5), BRASS, 0.1)
        s.add(one, (0, 0, ZF if q == 0 else ZF - 1), q)
    return s


def beside_door():
    """The wall on either side of a doorway, with its window. Straight across, so it serves both sides."""
    s, h = Shape(), SIDE_X - DOOR
    slab(s, (-h, h), (0.03, HEAD - 0.38), (ZF - 1, ZF), shade(SHELL, 0.92))
    for q in (0, 180):
        one = Shape()
        face_box(one, (-h, h), (0.3, 1.7), (0, 0.55), DEEP, 0.12)
        for x in (-1, 1):
            face_box(one, (x * h - (x > 0) * 0.9, x * h + (x < 0) * 0.9), (1.75, HEAD - 0.5), (0, 0.6), PALE, 0.12)
        for y0, y1 in ((1.9, 3.5), (10.5, HEAD - 0.5)):
            face_box(one, (-h + 1, h - 1), (y0, y1), (0, 0.3), tone(SHELL), 0.15)
        porthole(one, 0, 7, 2.3, 0.02, pane=None if q == 0 else PANE)
        s.add(one, (0, 0, ZF if q == 0 else ZF - 1), q)
    fan(s, (0, 10.1, ZF + 0.1), 2.6, 5, (PALE, CORAL), 150, 0.25, 0.35)
    return s


def door():
    """One leaf, hung on its left edge at x = 0."""
    s = Shape()
    slab(s, (0.1, 8.7), (0.12, HEAD - 0.6), (-0.3, 0.3), CORAL)
    for f in (0, 180):
        one = Shape()
        for y0, y1 in ((0.6, 3), (3.3, 5.2)):
            face_box(one, (-3.7, 3.7), (y0, y1), (0, 0.22), tone(shade(CORAL, 0.86)), 0.15)
        fan(one, (0, 5.7, 0.02), 4.2, 7, (PALE, shade(PALE, 0.9)), 170, 0.12, 0.25)
        lathe(one, (3.3, 4.6, 0.55), [(0.2, -0.3), (0.42, 0), (0.2, 0.3)], BRASS, 6)
        s.add(one, (4.4, 0, 0.3 if f == 0 else -0.3), f)
    return s


# ---------------------------------------------------------------- homes that stay shut
def low(kind, color):
    """A closed ground floor with a door in a recess. Its windows stand where low_glow() has its lights."""
    s = foot(Shape())
    s.hull([(x, y, z) for x in (-W, W) for y in (-0.6, T) for z in (ZB, ZF - 1.7)], shade(color, 0.92))
    for x in (-1, 1):
        slab(s, sorted((x * DOOR, x * W)), (-0.06, T - 0.02), (ZF - 1.75, ZF), shade(color, 0.92))
    slab(s, (-DOOR - 0.05, DOOR + 0.05), (HEAD, T - 0.02), (ZF - 1.75, ZF), shade(color, 0.92))
    slab(s, (-DOOR, DOOR), (-0.3, 0.1), (ZF - 1.8, LIP - 0.4), DEEP)
    one = Shape()  # the door itself
    face_box(one, (-DOOR, DOOR), (0.1, HEAD), (0, 0.15), DEEP)
    leaf = {"plain": CORAL, "scale": TEAL, "lobed": NAVY}[kind]
    for x in (-1, 1):
        face_box(one, sorted((x * 0.08, x * 3.95)), (0.15, 6.6), (0.1, 0.5), leaf, 0.2)
        face_box(one, sorted((x * 0.7, x * 3.3)), (1.2, 5.4), (0.5, 0.72), shade(leaf, 1.14), 0.3)
    fan(one, (0, 6.9, 0.15), 4.9, 7, (PALE, shade(leaf, 1.05)), 172, 0.15, 0.4)
    s.add(one, (0, 0, ZF - 1.7))
    f = Shape()  # the street front
    for x in (-1, 1):
        a, b = DOOR + 0.1, W - 1.1
        face_box(f, sorted((x * a, x * (a + 1.1))), (0.1, HEAD + 0.4), (-0.4, 0.75), PALE, 0.15)
        face_box(f, sorted((x * (a - 0.1), x * (a + 1.35))), (HEAD - 1.4, HEAD - 0.7), (0, 1.0), BRASS, 0.1)
        inner = sorted((x * (a + 1.3), x * b))
        face_box(f, inner, (0.1, 1.7), (0, 0.6), DEEP, 0.12)
        porthole(f, x * SIDE_X, 7, 2.3)
        if kind == "plain":
            for y0, y1 in ((1.8, 3.4), (10.7, 12.6)):
                face_box(f, inner, (y0, y1), (0, 0.32), tone(color), 0.16)
            fan(f, (x * SIDE_X, 10.2, 0.1), 2.7, 5, (PALE, CORAL), 150, 0.25, 0.35)
        elif kind == "scale":
            scales(f, inner, (1.8, 13), 0, 2.6, 2.2, (color, shade(FOAM, 1.08), shade(color, 0.9)), lambda u, v: math.hypot(abs(u) - SIDE_X, v - 7) < 3.3)
        else:  # a window box and shutters shaped like fins
            face_box(f, (x * SIDE_X - 3, x * SIDE_X + 3), (2.6, 3.9), (0, 1.5), BRASS, 0.2)
            for d in (-1.5, 1.5):
                bush(f, (x * SIDE_X + d, 3.6, 0.8), 0.95, KELP if d * x > 0 else CORAL, 3)
            face_box(f, inner, (11, 12.7), (0, 0.4), tone(color, 0.03), 0.2)
    crests(f, (-W + 0.2, W - 0.2), HEAD + 0.6, 1.0, (0, 0.8), PALE, 8, 0.9)
    s.add(f, (0, 0, ZF))
    for x in (-1, 1):
        crest(s, (x * (W - 0.75), 0, ZF - 0.1), CURL, 1.7)

    def quiet(w, name):
        one = wall_dress(Shape(), w / 2, color, window=(0, 2.6))
        return porthole(one, 0, 6.8, 2.0, 0.02, pane=PANE, sides=8)
    return s.add(around(quiet))


def low_glow():
    s = Shape()
    for x in (-1, 1):
        light(s, x * SIDE_X, 7, 2.3, ZF + 0.02)
        lathe(s, (x * 5.25, 9.4, ZF + 1.5), [(0.1, -0.9), (0.55, 0.1), (0.1, 1.2)], WARM, 5)
    return s


# ---------------------------------------------------------------- upper floors: y = 0 is the top of the ground floor
UPS = {"A": 9.0, "B": 11.6, "C": 9.4}


SMALL = 0.76  # the roof and ribbon on a set-back floor


def turret(s, h, color, trim):
    """A smaller room with eight sides, set back so that the roof of the floor below is a terrace all round it."""
    deck(s, ribs=False)
    hw, hd, cut, mid = 9.9, 7.9, 3.4, MID * SMALL
    ring = [(-hw + cut, hd), (hw - cut, hd), (hw, hd - cut), (hw, cut - hd), (hw - cut, -hd), (cut - hw, -hd), (-hw, cut - hd), (-hw, hd - cut)]
    s.hull([(x, y, mid + z) for x, z in ring for y in (0.9, h)], shade(color, 0.92))
    for k, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        one, w = Shape(), math.dist(a, b) / 2
        if k == 0:  # the way out onto the terrace
            face_box(one, (-2.6, 2.6), (1, 7.2), (0, 0.4), PALE, 0.25)
            for x in (-1, 1):
                face_box(one, sorted((x * 0.12, x * 2)), (1.1, 6), (0.4, 0.5), PANE)
            fan(one, (0, 6.1, 0.35), 2.8, 5, (PALE, trim), 160, 0.2, 0.4)
            for x in (-1, 1):
                porthole(one, x * 4.5, 4.4, 1.1, 0, pane=PANE, sides=8, bars=False)
        elif k in (1, 7):
            porthole(one, 0, 4.6, 1.3, 0, pane=PANE, sides=8)
        scales(one, (-w + 0.1, w - 0.1), (6.4 if k in (1, 7) else 1.2, h - 0.4), 0, 4.2, 2.5, (color, trim) if k in (1, 7) else (color, shade(color, 0.93)), lambda u, v: (k == 0 and (abs(u) < 3 or v < 6.2)) or (k in (1, 7) and v < 6.6))
        face_box(one, (-w, w), (0.95, 1.7), (0, 0.62), DEEP)
        s.add(one, ((a[0] + b[0]) / 2, 0, mid + (a[1] + b[1]) / 2), 45 * k)
    for x in (-1, 1):
        slab(s, sorted((x * 12.9, x * 13.5)), (0.95, 2.6), (-10.8, 10.4), PALE)
        rail(s, (x * 4.4, 1, 10.2), (x * 12.8, 1, 10.2), 2.6)
    return pot(s, (-11, 1, 8), 1.2)


def upper(kind, color, trim):
    h, s = UPS[kind], Shape()
    if kind == "C":
        return turret(s, h, color, trim)
    s.hull([(x, y, z) for x in (-W + 0.1, W - 0.1) for y in (0, h) for z in (ZB + 0.1, ZF - 0.1)], shade(color, 0.92))
    f = Shape()
    face_box(f, (-2.9, 2.9), (0.4, 6.9), (0, 0.45), PALE, 0.25)  # frame of the window door; its light lies on it
    fan(f, (0, 5.7, 0.3), 3.3, 7, (PALE, trim), 160, 0.25, 0.4)
    for x in (-1, 1):
        porthole(f, x * 8, 3.9, 1.7)
    if kind == "A":  # a balcony on two curled brackets
        slab(f, (-5.6, 5.6), (0.1, 0.7), (0.1, 2.9), PALE)
        slab(f, (-5.3, 5.3), (-0.25, 0.12), (0.1, 2.5), BRASS)
        for x in (-4.4, 4.4):
            crest(f, (x, 0, 0), [(-3.6, 0.2, 0.6), (-2, 0.6, 0.8), (-0.7, 1.6, 1.4), (-0.2, 2.4, 1.6)], 0.9, tip=PALE)
        rail(f, (-5.3, 0.7, 2.6), (5.3, 0.7, 2.6), 2.6)
        scales(f, (-W + 1.6, W - 1.6), (6.3, h - 0.9), 0, 2.4, 1.6, (trim, shade(trim, 0.9)), lambda u, v: abs(u) < 3.4)
    else:  # a loggia behind four pillars that carry a wave
        slab(f, (-12.6, 12.6), (0.1, 0.7), (0.1, 2.6), PALE)
        rail(f, (-11.8, 0.7, 2.2), (-4, 0.7, 2.2), 2.4)
        rail(f, (4, 0.7, 2.2), (11.8, 0.7, 2.2), 2.4)
        for x in (-12, -4, 4, 12):
            lathe(f, (x, 0, 1.9), [(0.75, 0.7), (0.5, 1.4), (0.42, 7.2), (0.85, 8.2)], lambda i, k: (BRASS, PALE, BRASS)[i], 6)
        crests(f, (-12.7, 12.7), 8.2, 1.2, (0, 2.8), trim, 6, 1.2, True)
        slab(f, (-12.6, 12.6), (7.95, 8.18), (0, 2.6), PALE)
        scales(f, (-W + 1, W - 1), (9.6, h - 0.6), 0, 2.4, 1.6, (color, PALE))
    s.add(f, (0, 0, ZF - 0.1))
    for x in (-1, 1):
        crest(s, (x * (W - 0.8), 0, ZF - 0.2), [(0.2, 0.9, 1.3), (h * 0.6, 0.7, 1.1), (h * 0.9, 1.3, 1.2), (h + 0.8, 2.1, 1.0), (h + 1.2, 2.8, 0.3)], 1.5)

    def plain(w, name):
        one = Shape()
        porthole(one, 0, 4, 1.6, 0.02, pane=PANE, sides=8)
        scales(one, (-w / 2, w / 2), (0.6, h - 0.7), 0, 4.2, 2.3, (color, shade(color, 0.93)), lambda u, v: math.hypot(u, v - 4) < 3.4)
        return one
    return s.add(around(plain))


def up_glow():
    s = Shape()
    for x in (-1, 1):
        light(s, x * 8, 3.9, 1.7, ZF - 0.09)
    for x in (-1, 1):
        s.poly([(a, y, ZF + 0.42) for a, y in ((x * 0.15, 0.9), (x * 2.3, 0.9), (x * 2.3, 5.4), (x * 0.15, 5.4))], [(0, 1, 2, 3)[::x]], WARM)
    return s


def ribbon():
    """Held water: it clings to the wall all the way round, thick here and thin there, and hangs at one corner without falling."""
    s, line = Shape(), []
    for (x0, z0), (x1, z1), n in (((-W, ZF), (W, ZF), 7), ((W, ZF), (W, ZB), 4), ((W, ZB), (-W, ZB), 3), ((-W, ZB), (-W, ZF), 4)):
        line += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n)]
    n, rows = len(line), []
    for k, (x, z) in enumerate(line):
        out = np.array((np.sign(x) * (abs(x) > W - 0.1), (z > ZF - 0.1) * 1.0 - (z < ZB + 0.1) * 1.0))
        a, d = 2 * math.pi * k / n, 0.55 + 0.25 * math.sin(4 * math.pi * k / n * 2 + 1)
        lift, thick = 0.35 * math.sin(6 * a), 0.75 + 0.3 * math.sin(5 * a + 1)
        rows.append([(x + out[0] * q, lift + y * thick, z + out[1] * q) for q, y in ((0.02, -1.0), (d, -0.75), (d * 1.15, 0.55), (0.02, 1.15))])
    rows.append(rows[0])
    skin(s, rows, lambda i, j: (shade(LIGHT, 0.72), LIGHT, shade(LIGHT, 1.18))[j] if (i + j) % 4 else shade(LIGHT, 0.86), (0, 0, MID))
    drop = [(0, 0.1, 1.5), (-2, 0.5, 1.25), (-4.4, 0.2, 1.0), (-7, 0.5, 0.75), (-9.2, 0.5, 0.2)]
    pts = [[(9.9 + math.sin(y * 0.8) * 0.5 + a * w, y, ZF + 0.5 + q * 0.6 + (0.45 if a == 0 else 0)) for a in (-0.6, 0, 0.6)] for y, q, w in drop]
    return skin(s, pts, lambda i, j: (LIGHT, shade(LIGHT, 0.8))[(i + j) % 2], (9.9, -4, ZF - 5))


# ---------------------------------------------------------------- roofs: y = 0 is the top of the walls
def deck(s, wide=13.9, front=LIP, back=-11.3, color=PALE, ribs=True):
    """The slab every roof stands on, with a lip of small waves; its underside is the ceiling of an open room."""
    slab(s, (-wide, wide), (0, 1.0), (back, front), color)
    for w, at, yaw in ((wide, (0, 0, front), 0), (wide, (0, 0, back), 180), ((front - back) / 2, (wide, 0, (front + back) / 2), 90), ((front - back) / 2, (-wide, 0, (front + back) / 2), -90)):
        s.add(crests(Shape(), (-w, w), 0.25, 0.7, (-0.3, 0.35), BRASS if yaw % 180 else CORAL, round(w * 0.45), 0.7), at, yaw)
    if ribs:
        for x in (-9, -3, 3, 9):
            slab(s, (x - 0.4, x + 0.4), (-0.5, 0.1), (back + 1.6, front - 2), WOOD)
    return s


def roof_shell(colors, high=14.5, n=9):
    """A scallop that opens towards the street, its hinge over the door."""
    s = deck(Shape())
    hinge, reach = np.array((0, 1.4, 9.4)), math.radians(80)
    spots, front, rear = np.linspace(-reach, reach, 2 * n + 1), [], []
    for k, a in enumerate(spots):
        ridge = k % 2
        top = np.array((13.0 * math.sin(a), 1.4 + high * math.cos(a) ** 0.85, 2.4 - 3.4 * math.cos(a)))
        top = hinge + (top - hinge) * (1.07 if ridge else 0.98)
        line = []
        for t in (0.08, 0.36, 0.7, 1):
            line.append(hinge + (top - hinge) * t + np.array((0.25 * math.sin(a), 0.62, 0.78)) * (2.6 * math.sin(math.pi * t ** 0.9) + (0.85 * t if ridge else 0)))
        front.append(line)
        end = np.array((12.9 * math.sin(a) * (1.02 if ridge else 1), 0.95, -10.6))
        rear.append([line[-1], line[-1] * (1, 0.92, 1) + (0, 0, -1.2), (line[-1] + end) / 2 + (0, 2.2, -1.6), end])
    skin(s, front, lambda i, j: tone(shade(PALE if (i // 2) % 2 else colors[0], (0.86, 0.95, 1.04)[j] * (1 if i % 2 else 0.94)), 0.02), (0, -30, -6))
    skin(s, rear, lambda i, j: PALE if j == 0 else tone(shade(colors[1 if j == 2 else 0], 1 if i % 2 else 0.92), 0.02), (0, 0, -3))
    for x in (0, -1):  # close the two low edges down to the deck
        line = front[x]
        skin(s, [line, [(p[0], 0.9, p[2]) for p in line]], shade(colors[1], 0.8), (0, 0, 0))
    lathe(s, (0, 1, 9.3), [(2.3, 0), (2.5, 0.7), (1.5, 1.7), (0.5, 2.3)], lambda i, k: (DEEP, BRASS, BRASS)[i], 8)
    lathe(s, (0, 3.4, 9.3), [(0.3, 0), (0.95, 0.5), (0.95, 1.1), (0.3, 1.6)], PALE, 6)
    for x in (-10.8, 10.8):
        pot(s, (x, 1, 8.2), 1.2, KELP if x > 0 else CORAL)
    return s


def sail(s, back_, mouth, w, h, lean, colors, glass=PANE, at=(0, 0, 0), yaw=0):
    """A shell like a full sail: it swells from a point at the back to a tall mouth towards +Z, closed by glass."""
    one = Shape()
    arch = [(-1, 0), (-0.94, 0.3), (-0.68, 0.66), (0, 1), (0.68, 0.66), (0.94, 0.3), (1, 0)]

    def rows(k, first=0):
        out = []
        for t in (0.02, 0.22, 0.46, 0.72, 1):
            q, up = math.sin(t * math.pi / 2) ** 0.6, h * math.sin(t * math.pi / 2) ** 0.9 * (0.86 + 0.14 * t)
            out.append([(x * w * q * k, 0.9 + y * up * k, back_ + (mouth - back_) * t + lean * t * t * y) for x, y in arch])
        return out
    outer, inner = rows(1), rows(0.93)
    skin(one, outer, lambda i, j: tone(shade(colors[i % len(colors)], (0.93, 1, 1.05, 1.05, 1, 0.93)[j]), 0.02), lambda m: (0, 0, m[2]))
    skin(one, inner[2:], shade(PALE, 0.75), lambda m: (m[0] * 3, m[1] * 3 + 1, m[2]))
    for a, b, c, d in zip(outer[-1], outer[-1][1:], inner[-1], inner[-1][1:]):  # the bright bound edge
        ma, z = np.array(a), np.array((0, 0, 0.55))
        one.hull([ma + z, np.array(b) + z, np.array(c) + z, np.array(d) + z, ma * (1.03, 1.03, 1) - z, np.array(b) * (1.03, 1.03, 1) - z, np.array(c) - z, np.array(d) - z], BRASS if b[1] > 1 + h * 0.5 and a[1] > h * 0.5 else PALE)
    m = [np.array(p) for p in inner[3]]
    mid = (m[0] + m[-1]) / 2
    for k, (a, b) in enumerate(zip(m, m[1:])):
        quad(one, [mid, a, b], shade(glass, (0.9, 1, 1.08)[k % 3]), mid - (0, 0, 9))
    for p in m[1:-1:2]:
        one.beam(mid + (0, 0.1, 0.1), p * (0.97, 0.97, 1) + (0, 0, 0.1), 0.34, PALE)
    return s.add(one, at, yaw)


def roof_sail(colors):
    """Three sails, one behind the other, all filled by a wind that is not there."""
    s = deck(Shape())
    sail(s, -11, -2.4, 12.9, 18, 3.4, (colors[0], PALE, colors[1], PALE))
    sail(s, -5, 4, 10.6, 12.4, 2.8, (colors[1], PALE, PALE, PALE))
    sail(s, 1, 9.4, 7.8, 7.6, 1.9, (colors[0], colors[0], PALE, PALE))
    for x in (-10.7, 10.7):
        pot(s, (x, 1, 7.6), 1.15)
    return s


def roof_wave(colors, z0=-11.0, z1=10.7):
    """A wave that breaks along the street and stays there. Under its curl is a small terrace."""
    s = deck(Shape())
    over = [(-13.8, 1.0), (-10.4, 1.9), (-7, 4.0), (-3.6, 7.5), (-0.2, 11.2), (3.4, 13.6), (7.2, 14.2), (10.4, 12.7), (12.5, 9.8), (12.9, 7.2)]
    under = [(-13.6, 0.9), (-9, 0.9), (-4, 0.9), (0.6, 0.9), (3.6, 1.4), (2.6, 5.4), (4.3, 9.0), (7.4, 10.6), (10.3, 9.6), (12.6, 7.1)]
    zs = np.linspace(z0, z1, 5)
    top, inside = [], []
    for k, z in enumerate(zs):
        d = 0.45 * (k % 2)  # ridges in the water, across the slope
        top.append([(x, y + (d if 0 < j < 9 else 0), z) for j, (x, y) in enumerate(over)])
        inside.append([(x, y - (0.3 * (k % 2) if j else 0), z) for j, (x, y) in enumerate(under[4:])])
    skin(s, top, lambda i, j: tone(PALE if j == 8 else shade(colors[(i + j) % 2], 0.86 + 0.035 * j), 0.03), lambda m: (3, 1, m[2]))
    skin(s, inside, lambda i, j: tone(shade(colors[1], 0.66 + 0.08 * j), 0.03), lambda m: (m[0] * 2 - 9, m[1] * 2 - 5, m[2]))
    for z, way in ((z0, -1), (z1, 1)):  # the cut face, in the lines a wave is drawn with
        a, b = np.array(over), np.array(under)
        for k, c in ((0, colors[0]), (1, PALE), (2, colors[1]), (3, shade(colors[1], 0.7))):
            lo, hi = ((0, 0.26, 0.38, 0.68, 1)[k + e] for e in (0, 1))
            for j in range(9):
                pts = [(*(a[j + e] + (b[j + e] - a[j + e]) * t), z) for e, t in ((0, lo), (1, lo), (1, hi), (0, hi))]
                quad(s, pts, tone(c, 0.02), (0, 0, z - way * 9))
        for p, q in zip(over[2:], over[3:]) if way > 0 else ():
            s.beam((*p, z + 0.1 * way), (*q, z + 0.1 * way), 0.8, PALE, 3)
    for k, z in enumerate(np.linspace(z0 + 1, z1 - 1, 5)):  # fingers of foam at the lip
        d = 0.6 * (k % 2)
        s.hull([(12.1, 9.4, z - 1.1), (12.1, 9.4, z + 1.1), (13.1, 7.8, z - 1), (13.1, 7.8, z + 1), (12.3, 7.4, z), (13.1, 6.2 - d, z + 0.3)], PALE)
    rail(s, (5.6, 1, 10.2), (13.3, 1, 10.2), 2.8)
    rail(s, (13.3, 1, 10.2), (13.3, 1, -10), 2.8)
    s.cylinder((8.8, 1, 4), 1.7, 2.2, WOOD, 7)
    slab(s, (6.4, 7.4), (1, 2.4), (-3, 1), CORAL)
    return s


def roof_conch(colors):
    """A round room under a whelk that winds up to a point, beside a terrace with a parasol."""
    s = deck(Shape())
    cx, cz, r = -4.2, -0.8, 8.6
    lathe(s, (cx, 0, cz), [(r + 0.3, 0.9), (r + 0.3, 1.7), (r - 0.4, 1.9), (r - 0.4, 6.4), (r + 0.5, 7.2)], lambda i, k: (DEEP, PALE, CREAM if k % 2 else shade(CREAM, 0.94), BRASS)[i], 10)
    for a in (-45, 45, 180):
        one = porthole(Shape(), 0, 4.2, 1.5, 0, pane=PANE, sides=8)
        s.add(one, (cx + math.sin(math.radians(a)) * (r - 0.75), 0, cz + math.cos(math.radians(a)) * (r - 0.75)), a)
    per, turns = 9, 4.2
    total, rows = int(per * turns), []

    def curve(u):
        u = min(u, 1)
        return (r + 0.6) * (1 - u) ** 0.95 + 0.25, 6.7 + 17.5 * u ** 0.92
    for k in range(total + 1):
        a = 2 * math.pi * k / per
        (q0, y0), (q1, y1) = curve(k / total * 0.98 - 0.98 / turns if k > per else 0), curve(k / total * 0.98)
        if k <= per:
            y0, q0 = 6.7, r + 0.4
        g = max(q0, q1) * 1.12 + 0.15
        rows.append([(cx + math.sin(a) * q, y, cz + math.cos(a) * q) for q, y in ((q0 * 0.93, y0), (g, y0 + (y1 - y0) * 0.55 + 0.1), (q1 * 0.9, y1 + 0.25))])
        if k % 4 == 1 and per < k < total - per:
            c, t = np.array(rows[-1][1]), np.array((math.sin(a), 0.55, math.cos(a)))
            across = np.array((math.cos(a), 0, -math.sin(a)))
            s.hull([c + across * 0.8, c - across * 0.8, c + (0, 0.8, 0), c - (0, 0.5, 0), c + t * (2.4 - 1.2 * k / total)], PALE)
    skin(s, rows, lambda i, j: tone(shade((colors[0], colors[1])[j] if i % 5 else PALE, 0.94 + 0.06 * (i % 2)), 0.02), lambda m: (cx, m[1] + (1 if m[1] < 9 else -2), cz))
    lathe(s, (cx, 24, cz), [(0.5, -0.8), (0.55, 0.2), (0.15, 1.4), (0.02, 4)], BRASS, 6)
    rail(s, (5, 1, 10.2), (13.2, 1, 10.2), 2.8)
    rail(s, (13.2, 1, 10.2), (13.2, 1, -10.6), 2.8)
    s.beam((9.2, 1, 4.5), (9.2, 9.4, 4.5), 0.4, WOOD, 5)
    for k in range(8):  # parasol
        a, b = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        rim = [(9.2 + math.sin(t) * 4, 7.6, 4.5 + math.cos(t) * 4) for t in (a, b)]
        for tip, c in ((9.6, CORAL if k % 2 else PALE), (9.2, shade(CORAL if k % 2 else PALE, 0.75))):
            quad(s, [(9.2, tip, 4.5), *rim], c, (9.2, 0 if tip > 9.3 else 40, 4.5))
    pot(s, (8, 1, -7.5), 1.3)
    return s


def roof_hull(colors):
    """A boat turned over, keel to the sky, its two stems swept up at the ends of the ridge."""
    s = deck(Shape())
    xs = np.linspace(-13.7, 13.7, 8)
    shape = [(1, 0), (0.97, 0.3), (0.82, 0.6), (0.5, 0.86), (0, 1)]

    def at(x, k, push=0.0):
        e = abs(x) / 13.7
        z, y = shape[k]
        low_, top = 0.95 + 2.6 * e ** 3, 9.3 + 6 * e ** 2.6
        return (x, low_ + (top - low_) * y + push * 0.3, z * (10.9 - 1.2 * e ** 3) + (push if z else 0))
    for way in (1, -1):
        for k in range(4):  # strakes, each lapped over the one below
            for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
                a, b, c, d = at(x0, k, 0.42), at(x1, k, 0.42), at(x1, k + 1), at(x0, k + 1)
                pts = [(p[0], p[1], p[2] * way + MID) for p in (a, b, c, d)]
                col = tone(PALE if k == 1 else colors[(k + i) % 2], 0.05)
                quad(s, pts, col, (0, 0, MID))
                quad(s, [pts[0], pts[1], (x1, pts[1][1] - 0.35, pts[1][2] - 0.5 * way), (x0, pts[0][1] - 0.35, pts[0][2] - 0.5 * way)], shade(col, 0.72), (x0, 90, pts[0][2]))
    for x in (-1, 1):
        rim = [at(13.7, k) for k in range(5)]
        rim = [(x * 13.65, y, z + MID) for _, y, z in rim] + [(x * 13.65, y, MID - z) for _, y, z in rim[3::-1]]
        mid = (x * 13.65, 5, MID)
        for k, (a, b) in enumerate(zip(rim, rim[1:])):
            quad(s, [mid, a, b], shade(CREAM, 0.93 + 0.04 * (k % 3)), (0, 5, MID))
        quad(s, [mid, rim[0], rim[-1]], CREAM, (0, 5, MID))
        s.add(porthole(Shape(), 0, 7, 1.7, 0, pane=PANE), (x * 13.65, 0, MID), 90 * x)
        crest(s, (x * 13.2, 0, MID), [(9, 0.8, 1.8), (14.4, 0.9, 1.8), (17, 1.1, 1.6), (19, 0.6, 1.2), (20.2, -0.6, 0.4)], 1.7, colors[1], BRASS, 90 * x)
    ridge = [at(x, 4) for x in xs]
    for a, b in zip(ridge, ridge[1:]):
        s.hull([(p[0], p[1] + y, MID + z) for p in (a, b) for y, z in ((-0.4, -0.9), (-0.4, 0.9), (1.2, -0.5), (1.2, 0.5))], PALE)
    for x in (-5, 5):
        porthole(s, x, 4, 1.5, MID + 11.0, pane=PANE, sides=8)
        s.hull([(x + a, 4 + b, MID + c) for a, b, c in ((-2, -1.8, 10.9), (2, -1.8, 10.9), (-2.2, 1.6, 10.9), (2.2, 1.6, 10.9), (0, 2.6, 10.9), (-2, 0, 8), (2, 0, 8), (0, 3.4, 8))], colors[1])
    return s


# ---------------------------------------------------------------- steps
def steps(count=8, wide=25):
    """A broad bowed flight down from a shop floor. It runs on into the ground, so one mesh suits every height."""
    s = Shape()
    for k in range(count):
        y, z = -0.1 - RISE * (k + 1), RUN * (k + 1)
        for a, b, up, c in ((0, 0, 0, tone(PALE if k % 2 else shade(CREAM, 0.9), 0.03)), (0.14, 0.22, 0.32, shade(TEAL, 0.9) if k % 2 else BRASS)):
            line = [(-wide / 2 - a, -0.35), (-wide * 0.3, z + b), (wide * 0.3, z + b), (wide / 2 + a, -0.35)] if not up else None
            if line:
                s.hull([(x, h, q) for x, q in line for h in (y - 4, y)], c)
            else:
                for (x0, q0), (x1, q1) in zip([(-wide * 0.3, z)], [(wide * 0.3, z)]):
                    s.hull([(x, h, q + d) for x, q in ((x0, q0), (x1, q1)) for h in (y - 0.36, y - 0.08) for d in (-0.1, b)], c)
    return s


STEPS_LONG = 12


def flight():
    """Steps along +X from x = 0, y = 0, the same on both sides, so it can go down to the left, to the right or straight out."""
    s, n = Shape(), STEPS_LONG
    for k in range(n):
        y, x = -RISE * (k + 1), RUN * k
        s.hull([(a, b, z) for a in (x - 0.02, x + RUN) for b in (y - 2.5, y) for z in (-4, 4)], tone(PALE if k % 2 else shade(CREAM, 0.9), 0.03))
    run, drop = n * RUN, n * RISE
    for q in (-1, 1):  # the wall under the steps, and a rail like a line of surf
        s.hull([(x, y, q * z) for z in (4.0, 4.8) for x, y in ((0, 0.12), (0, -drop - 7), (run, -drop + 0.12), (run, -drop - 7))], shade(STONE, 0.82))
        s.hull([(x, y + d, q * z) for z in (3.85, 4.95) for d in (0, 0.3) for x, y in ((-0.1, 0.05), (run, -drop + 0.05))], PALE)
        a, b = q * 4.92, -RISE / RUN * run
        quad(s, [(0.5, -4.3, a), (run, b - 4, a), (run, b - 5.2, a), (0.5, -5.5, a)], shade(TEAL, 0.8), (3, -8, 0))
    return s


def landing():
    """The terrace before a door that stands high over its street."""
    s = Shape()
    slab(s, (-5, 5), (-21, -0.9), (0.05, 8.6), shade(STONE, 0.8))
    slab(s, (-5.2, 5.2), (-0.95, -0.12), (0.02, 8.9), PALE)
    slab(s, (-4.4, 4.4), (-0.5, -0.05), (0.4, 7.6), shade(CREAM, 0.86))
    one = Shape()
    crests(one, (-5, 5), -5, 0.9, (0, 0.4), shade(FOAM, 0.8), 4, 0.6)
    face_box(one, (-5, 5), (-8.6, -7.7), (0, 0.4), shade(TEAL, 0.75))
    s.add(one, (0, 0, 8.6))
    slab(s, (-5.2, 5.2), (-0.12, 2.3), (8.0, 8.8), shade(CREAM, 0.95))
    crests(s, (-5.3, 5.3), 2.0, 0.6, (7.8, 9.0), PALE, 4, 0.7)
    slab(s, (-5.3, 5.3), (1.9, 2.5), (7.8, 8.95), PALE)
    return s


# ---------------------------------------------------------------- shop fittings
def counter():
    """Stands across the front, waist high to a player, its face a row of shells."""
    s = Shape()
    s.hull([(x, y, z) for x in (-6.4, 6.4) for y, z in ((0.05, -1), (0.05, 0.5), (1.6, 0.8), (3.1, 1.5), (3.1, -1.2))], TEAL)
    slab(s, (-6.7, 6.7), (0.05, 0.5), (-1.2, 0.95), DEEP)
    for x in (-4.4, 0, 4.4):
        fan(s, (x, 0.6, 0.72), 2.2, 5, (PALE, SHELL), 150, 0.15, 0.3)
    slab(s, (-7.2, 7.2), (3.12, 3.7), (-1.6, 2), PALE)
    slab(s, (-7, 7), (2.85, 3.15), (-1.4, 1.75), BRASS)
    for x in (-6.8, 6.8):
        crest(s, (x, 0, 0), [(0.1, 1.7, 1.6), (2, 1.6, 1.4), (3.6, 2.3, 1.2), (4.8, 3.1, 0.9), (4.7, 3.7, 0.3)], 0.9)
    return s


def awning():
    """Four small sails set side by side, their feet drawn out on brass arms well over a player's head."""
    s = Shape()
    for k in range(6):
        x0, x1 = -12 + 4 * k, -8 + 4 * k
        c = CORAL if k % 2 else PALE
        m = (x0 + x1) / 2
        rows = [[(x0 + 0.05, 13.2, 0.5), (m, 13.3, 0.5), (x1 - 0.05, 13.2, 0.5)], [(x0 + 0.05, 12.7, 2.6), (m, 13.2, 2.8), (x1 - 0.05, 12.7, 2.6)], [(x0 + 0.05, 11.7, 4.5), (m, 12.1, 4.9), (x1 - 0.05, 11.7, 4.5)], [(x0 + 0.6, 10.8, 5.0), (m, 10.2, 5.5), (x1 - 0.6, 10.8, 5.0)]]
        skin(s, rows, lambda i, j: shade(c, (1, 1.04, 0.9)[i] * (1 if j else 0.96)), lambda q: (q[0], 0, -8))
        skin(s, [[(a, b - 0.12, d - 0.05) for a, b, d in r] for r in rows], shade(c, 0.74), lambda q: (q[0], 40, 20))
    s.beam((-12.4, 11.75, 4.5), (12.4, 11.75, 4.5), 0.4, BRASS, 5)
    for x in (-12.2, -4, 4, 12.2):
        s.beam((x, 13.4, 0.2), (x, 11.75, 4.9), 0.32, BRASS, 4)
    return s


def shelf():
    """Stands against a wall: three boards between two ribs. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    slab(s, (-3.7, 3.7), (0.05, 11), (0.05, 0.35), NAVY)
    slab(s, (-3.75, 3.75), (0.05, 2.6), (0.1, 2.2), TEAL)
    for x in (-2.45, 0, 2.45):
        face_box(s, (x - 1.05, x + 1.05), (0.6, 2.2), (2.18, 2.42), shade(TEAL, 1.15), 0.15)
    for y in (2.6, 5.6, 8.6):
        slab(s, (-3.9, 3.9), (y, y + 0.35), (0.1, 2.5), PALE)
        face_box(s, (-3.7, 3.7), (y - 0.06, y + 0.22), (2.45, 2.66), BRASS)
    for x in (-3.9, 3.9):
        crest(s, (x, 0, 0), [(0.05, 2.7, 2.6), (6, 2.2, 2.1), (10.5, 2.4, 1.8), (12.2, 3.2, 1.2), (12, 3.9, 0.3)], 0.7)
    return fan(s, (0, 11, 0.1), 2.7, 5, (CORAL, PALE), 165, 0.3, 0.3)


def pedestal():
    s = Shape()
    lathe(s, (0, 0, 0), [(1.9, 0.05), (1.9, 0.5), (0.9, 1.0), (0.8, 2.0), (1.7, 3.1), (1.75, 3.4)], lambda i, k: (DEEP, BRASS, PALE if k % 2 else SHELL, PALE if k % 2 else SHELL, BRASS)[i], 7)
    return s


def rack():
    """A panel on the wall with two brass arms, for blades, shields and coats. y = 0 is the floor, z = 0 its back."""
    s = Shape()
    plate(s, [(-5.6, 3), (5.6, 3), (5.6, 10.6), (-5.6, 10.6), (-3, 12), (3, 12)], (0.05, 0.45), NAVY)
    for y in (4.6, 9.2):
        s.beam((-5.7, y + 0.2, 0.8), (5.7, y + 0.2, 0.8), 0.4, BRASS, 5)
        for x in (-4, 0, 4):
            slab(s, (x - 0.75, x + 0.75), (y + 0.1, y + 0.5), (0.5, 1.5), PALE)
    slab(s, (-5.8, 5.8), (0.05, 2.72), (0.07, 2), SHELL)
    slab(s, (-6, 6), (2.7, 3.05), (0.05, 2.3), PALE)
    return crests(s, (-5.7, 5.7), 0.7, 0.6, (1.9, 2.2), CORAL, 5, 0.7)


def bin_():
    """A tipped crate that shows what lies in it to the street."""
    s = Shape()
    s.hull([(x, y, z) for x in (-2.6, 2.6) for y, z in ((0.05, -1.5), (0.05, 1.3), (1.7, 1.5), (3.5, -1.6))], shade(FOAM, 0.95))
    for x in (-2.7, 2.45):
        s.hull([(x + a, y, z) for a in (0, 0.25) for y, z in ((0.05, -1.6), (0.05, 1.5), (2.4, 1.8), (4.2, -1.7))], WOOD)
    for y, z, h in ((0.5, 1.45, 0.6), (1.4, 1.6, 0.8)):
        s.hull([(x, y + a, z + b) for x in (-2.86, 2.86) for a in (0, h) for b in (0, 0.25)], tone(WOOD, 0.1))
    s.hull([(x, y, z) for x in (-2.86, 2.86) for y, z in ((3, -1.6), (4.2, -1.8), (4.2, -1.5), (3, -1.3))], BRASS)
    return s


def sign():
    """A scallop on a brass arm over the front. What the shop sells hangs before it, large."""
    s = Shape()
    fan(s, (0, 0, 0), 7.2, 9, (NAVY, shade(NAVY, 1.18)), 176, 0.4, 0.5, back=True)
    for x in (-1, 1):
        crest(s, (x * 5.2, -0.3, 0.2), [(0, 0.5, 0.6), (1.2, 1.0, 0.8), (2, 2, 0.7), (1.6, 2.6, 0.2)], 1.1, PALE, BRASS, yaw=x * 35)
    slab(s, (-6.4, 6.4), (-1.0, -0.2), (-0.2, 0.9), BRASS)
    slab(s, (-0.5, 0.5), (-0.9, -0.3), (-2.4, 0), DEEP)
    return s


def sign_craft():
    """Crossed hammer and saw: work is done here."""
    s = sign()
    one = Shape()
    plate(one, [(-0.4, -3.4), (0.4, -3.4), (0.4, 2.4), (-0.4, 2.4)], (0, 0.4), WOOD)
    plate(one, [(-1.9, 1.6), (1.9, 1.6), (1.9, 3.2), (-1.3, 3.2), (-1.9, 2.6)], (-0.1, 0.6), PALE)
    tilt = Shape()
    tilt.verts = [tuple(v) for v in Shape._set(one.verts, (0, 0, 0), roll=-38)]
    tilt.faces, tilt.colors = one.faces, one.colors
    s.add(tilt, (-0.3, 3.2, 1.3))
    one = Shape()
    plate(one, [(-0.5, -1.6), (0.5, -1.6), (1.0, 3.4), (-0.8, 3.4)], (0, 0.25), MIST)
    for k in range(5):
        plate(one, [(0.52 + k * 0.1, -1.4 + k), (0.62 + k * 0.1, -0.5 + k), (1.25 + k * 0.1, -0.7 + k)], (0, 0.25), MIST)
    plate(one, [(-0.8, -3.4), (0.8, -3.4), (0.7, -1.5), (-0.7, -1.5)], (-0.1, 0.4), CORAL)
    tilt = Shape()
    tilt.verts = [tuple(v) for v in Shape._set(one.verts, (0, 0, 0), roll=38)]
    tilt.faces, tilt.colors = one.faces, one.colors
    return s.add(tilt, (0.3, 3.2, 1.9))


# ---------------------------------------------------------------- stand-ins for goods; two more are the lamp and the pearl
def good_sword():
    """A cutlass, point down, its guard at y = 5."""
    s = Shape()
    for a, b in (((0, 5, 0.55), (0.1, 2.6, 0.6)), ((0.1, 2.6, 0.6), (-0.5, 0, 0.05))):
        s.hull([(p[0] + d * p[2], p[1], z) for p in (a, b) for d, z in ((-1, 0), (1, 0), (0.4, 0.14), (0.4, -0.14))], 0xF6F0DE)
    slab(s, (-1.2, 1.2), (5, 5.4), (-0.3, 0.3), BRASS)
    slab(s, (-0.22, 0.22), (5.4, 6.8), (-0.22, 0.22), CORAL)
    return s.hull([(x, y, z) for x, y in ((0.9, 5.4), (1.2, 5.4), (0.2, 6.9), (0.2, 6.6), (1.2, 6.2)) for z in (-0.12, 0.12)], BRASS)


def good_shield():
    """A round shell with a brass boss. y = 0 is its lowest point."""
    s = fan(Shape(), (0, 0.4, 0), 3.8, 5, (CORAL, PALE), 150, 0.2, 0.35, back=True)
    return s


def good_flask():
    s = Shape()
    return lathe(s, (0, 0, 0), [(0.6, 0), (0.95, 0.6), (0.28, 1.45), (0.4, 2.2)], lambda i, k: (TEAL, shade(TEAL, 1.3 if k % 2 else 1.1), BRASS)[i], 5)


def good_fish():
    """A fish on its side, nose to the left, standing up a little so that it reads from the street."""
    s = Shape()
    s.hull([(-1.2, 0.55, 0), (-0.5, 1.05, 0.1), (0.5, 0.85, 0.1), (0.9, 0.5, 0), (-0.5, 0, 0.1), (0.5, 0.15, 0.1), (-0.2, 0.55, 0.42), (-0.2, 0.55, -0.4)], CORAL)
    s.hull([(0.75, 0.5, 0.1), (0.75, 0.5, -0.1), (1.5, 1.15, 0), (1.3, 0.5, 0), (1.5, -0.05 + 0.1, 0)], AMBER)
    s.hull([(-0.4, 0.95, 0.06), (0.4, 0.85, 0.06), (0.35, 1.35, 0), (-0.4, 0.95, -0.06)], AMBER)
    return s.hull([(-0.85 + x, 0.65 + y, 0.24 + z) for x, y, z in ((0, 0.14, 0), (0.14, 0, 0), (-0.14, 0, -0.1), (0, -0.14, 0), (0, 0, 0.12))], DEEP)


def good_scroll():
    """A chart half unrolled."""
    s = Shape()
    s.hull([(x, y, z) for x in (-0.8, 0.8) for y, z in ((0.1, 0.1), (0.1, 0.25), (1.9, -0.2), (1.9, -0.35))], 0xF1DFB4)
    for y, z in ((0.28, 0.2), (1.85, -0.25)):
        s.cylinder((-1.0, y, z), 0.27, 2, 0xE2CB97, 4, roll=-90)
    plate(s, [(-0.5, 0.7), (-0.1, 0.6), (0.4, 1.2), (0.3, 1.5), (-0.3, 1.3)], (0.05, 0.22), TEAL)
    plate(s, [(0.2, 0.6), (0.5, 0.6), (0.5, 0.85), (0.2, 0.85)], (0.1, 0.27), CORAL)
    return s


def good_robe():
    """A coat with wide sleeves. y = 0 is its hem."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-1.5, 0, 0.5), (1.5, 0, 0.5), (-1.5, 0, -0.3), (1.5, 0, -0.3), (-0.7, 3, 0.35), (0.7, 3, 0.35), (-0.9, 4.8, 0.2), (0.9, 4.8, 0.2), (-0.9, 4.8, -0.2), (0.9, 4.8, -0.2))], TEAL)
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, y in ((0.7, 4.8), (0.7, 3.7), (2.3, 2.6), (1.9, 1.9)) for z in (-0.4, 0.4)], shade(TEAL, 0.85))
    s.hull([(x, y, 0.72 - 0.08 * y) for x, y in ((-0.2, 0.1), (0.2, 0.1), (0.2, 4.7), (-0.2, 4.7))] + [(0, 2, 0.2)], PALE)
    slab(s, (-0.95, 0.95), (2.6, 3), (-0.45, 0.5), CORAL)
    return s.hull([(x, y, z) for x, y in ((-0.6, 4.7), (0.6, 4.7), (0.4, 5.3), (-0.4, 5.3)) for z in (-0.3, 0.3)], PALE)


def lamp():
    """A lantern like a drop of warm water. y = 0 is its foot."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.3, 0.25), (0.85, 0.7), (0.85, 1.5), (0.25, 2.3)], lambda i, k: shade(WARM, (0.9, 1, 1.1)[i]), 5)
    return s


def orb():
    """A pearl of held water, r = 1, with a ring that has left it. The shrine's is the same, only larger."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.45, -0.92), (0.96, -0.35), (0.96, 0.35), (0.45, 0.92)], lambda i, k: shade(LIGHT, (0.75, 0.95, 1.2)[i] * (1 if k % 2 else 0.92)), 7)
    for k in range(8):
        a, b = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        s.hull([(math.sin(t) * q, 0.18 * math.sin(3 * t) + y, math.cos(t) * q) for t in (a, b) for q, y in ((1.32, 0), (1.5, 0.09), (1.5, -0.09))], shade(LIGHT, 1.15))
    return s


# ---------------------------------------------------------------- work, stores and rooms. Same origin as the shell
def smith():
    """The forge is a brass kettle in a claw; the quench is a column of sea water that stands without a vat."""
    s = Shape()
    x, z = -7.6, -5.6
    lathe(s, (x, 0, z), [(3.7, 0.06), (3.7, 0.9), (3.0, 1.3), (3.4, 4.5), (2.8, 7), (1.4, 8.4), (1.2, 13.4), (1.9, 14.4)], lambda i, k: (FOOT, BRASS, shade(STONE, 0.7), shade(STONE, 0.78), DEEP, DEEP, BRASS)[i], 10)
    for k in range(5):
        crest(s, (x, 0, z), [(0.1, 4.5, 1.4), (3, 4, 1), (6, 3.7, 1), (8.4, 2.6, 0.8), (9.8, 3.1, 0.3)], 0.8, yaw=72 * k + 36)
    s.hull([(x + a, y, z + b) for a, y in ((-2, 2), (2, 2), (-2, 4.6), (2, 4.6), (0, 5.8)) for b in (2, 3.75)], FOOT)
    lathe(s, (1, 0, -1), [(2.2, 0.06), (2.2, 0.6), (1.4, 0.9), (1.2, 2.2)], lambda i, k: (FOOT, BRASS, STONE)[i], 8)  # anvil on a post
    s.hull([(1 + a, y, -1 + b) for a, y, b in ((-1.8, 2.2, -0.7), (1.5, 2.2, -0.7), (-1.8, 2.2, 0.7), (1.5, 2.2, 0.7), (-2.4, 3.6, -1), (2, 3.6, -1), (-2.4, 3.6, 1), (2, 3.6, 1), (3.9, 3.5, 0))], FOOT)
    lathe(s, (8.2, 0, -5.8), [(2.6, 0.06), (2.6, 0.8), (2.1, 1.0)], lambda i, k: (FOOT, BRASS)[i], 8)
    lathe(s, (8.2, 0, -5.8), [(1.7, 1.0), (1.95, 2.6), (1.6, 4.4), (1.9, 5.9), (0.8, 6.8)], lambda i, k: shade(TEAL, (0.95, 1.15, 1.0, 1.35)[i]), 8)
    cut_box(s, (-2.6, 4.6), (0.06, 3), (-9.6, -7.4), WOOD)
    slab(s, (-2.8, 4.8), (3, 3.4), (-9.7, -7.2), PALE)
    for k in range(4):
        q = -1.7 + k * 1.8
        s.beam((q, 5, -9.5), (q, 8.2, -9.5), 0.26, WOOD)
        s.box((q, 8.3, -9.4), (1.2, 0.8, 0.6) if k % 2 else (0.5, 1.5, 0.5), FOOT)
    slab(s, (-2.4, 4.4), (9.2, 9.6), (-9.7, -9.1), BRASS)
    return s


def carpenter():
    """A boat builder: a hull half planked on its cradle, boards against the wall, a bench."""
    s = Shape()
    for x in (-5.5, 0.5):
        s.hull([(x + a, y, z) for a in (-0.4, 0.4) for y, z in ((0.05, -4.6), (0.05, 1), (1.2, -4.6), (1.2, 1), (2.6, -4.8), (2.6, 1.2))], WOOD)
    xs = np.linspace(-9.5, 5, 7)

    def half(x):
        t = (x + 9.5) / 14.5
        return 2.9 * math.sin(math.pi * min(0.93, 0.18 + 0.82 * t)) ** 0.7, 1.4 + 2.4 * t ** 3
    for i, x in enumerate(xs):  # ribs
        w, y = half(x)
        for q in (-1, 1):
            line = [(0, y), (0.75 * w, y + 0.7), (w, y + 2.4), (w * 1.06, y + 4)]
            for a, b in zip(line, line[1:]):
                s.beam((x, a[1], -1.8 + q * a[0]), (x, b[1], -1.8 + q * b[0]), 0.36, PALE)
    for a, b in zip(xs, xs[1:]):
        (wa, ya), (wb, yb) = half(a), half(b)
        s.beam((a, ya, -1.8), (b, yb, -1.8), 0.7, WOOD)
        for q in (-1, 1):
            for lo, hi, m0, m1 in ((0.1, 0.8, 0.2, 0.8), (0.85, 2.3, 0.82, 1.04), (2.4, 3.9, 1.06, 1.12)):
                if q > 0 and hi > 2 and a > -3:
                    continue  # not planked yet, so the ribs show
                s.hull([(x, y + h, -1.8 + q * (w * m + d)) for x, w, y in ((a, wa, ya), (b, wb, yb)) for h, m in ((lo, m0), (hi, m1)) for d in (0.05, 0.3)], tone((TERRA, SHELL, NAVY)[(lo > 0.5) + (lo > 2)], 0.05))
    s.beam((5, 3.8, -1.8), (6.4, 9, -1.8), 0.8, BRASS)
    for k in range(5):
        s.hull([(x, y, z) for x in (-11.6 + k * 1.2, -10.6 + k * 1.2) for y, z in ((0.05, -8), (0.05, -8.4), (10 + k % 3, -9.4), (10 + k % 3, -9.8))], tone((WOOD, SHELL)[k % 2], 0.1))
    cut_box(s, (3, 11.4), (2.7, 3.4), (-9.6, -6.4), WOOD)
    for x in (3.8, 10.6):
        slab(s, (x - 0.5, x + 0.5), (0.05, 2.75), (-9.2, -6.8), shade(WOOD, 0.8))
    s.hull([(x, y, z) for x, y, z in ((4.4, 3.4, -8.6), (7, 3.4, -8.6), (4.4, 3.4, -7.6), (7, 3.4, -7.6), (4.8, 4.3, -8.3), (6.2, 4.3, -7.9))], CORAL)
    cut_box(s, (9, 11.6), (0.05, 3.2), (0, 6.6), shade(WOOD, 0.9))  # saw bench
    s.hull([(10.3 + d, 3.2 + math.cos(a) * 1.8, 3.2 + math.sin(a) * 1.8) for d in (-0.1, 0.1) for a in np.linspace(-1.5, 1.5, 7)], MIST)
    return s


def crates():
    """Chests, casks and nets as they come off a ship. Round its own middle, about 9 by 8."""
    s = Shape()

    def chest(at, w, c, yaw):
        one = Shape()
        slab(one, (-w / 2, w / 2), (0.05, w * 0.85), (-w / 2, w / 2), c)
        for y in (0.2, 0.6):
            slab(one, (-w / 2 - 0.1, w / 2 + 0.1), (w * y, w * y + 0.4), (-w / 2 - 0.1, w / 2 + 0.1), BRASS if y > 0.5 else shade(c, 0.75))
        s.add(one, at, yaw)
    chest((-2.4, 0, 0.6), 3.8, WOOD, 6)
    chest((2, 0, -1), 4.4, TEAL, -9)
    chest((-2, 3.25, 0.2), 3, CORAL, 22)
    chest((-0.4, 0, 4), 2.6, shade(WOOD, 1.2), 30)
    for x, z, h, c in ((3.4, 3, 3.6, NAVY), (-4, -3.2, 4, RUST), (2.4, -4.6, 3.8, WOOD)):
        lathe(s, (x, 0, z), [(1.1, 0.05), (1.4, h * 0.3), (1.4, h * 0.7), (1.1, h)], lambda i, k: (c, BRASS, c)[i], 6)
    s.hull([(2 + math.sin(a) * r, 3.8 + y, -1 + math.cos(a) * r) for a in np.linspace(0, 5.5, 7) for r, y in ((1.7, 0), (1.1, 1.1))], FOAM)  # a net, coiled
    return s


def stalls():
    """Three boxes with half doors, water that stands in the troughs, hay above."""
    s = Shape()
    for x in (-4.1, 4.1):
        slab(s, (x - 0.3, x + 0.3), (0.05, 6.4), (-9.6, 1), SHELL)
        s.beam((x, 6.5, -9.7), (x, 6.5, 1.3), 0.9, BRASS)
        crest(s, (x, 0, 1), [(0.1, 0.7, 1), (4, 0.6, 1), (7, 1.2, 1), (8.6, 2.1, 0.8), (8.3, 2.8, 0.2)], 1.0)
    for x in (-8.2, 0, 8.2):
        cut_box(s, (x - 2.6, x + 2.6), (0.06, 2.4), (-9.6, -7.6), STONE, 0.2)
        s.hull([(x + a, y, z) for a, y, z in ((-2.3, 2.3, -9.3), (2.3, 2.3, -9.3), (-2.3, 2.3, -7.9), (2.3, 2.3, -7.9), (-1.2, 3.2, -8.8), (1.4, 2.9, -8.4))], TEAL)
        s.hull([(x + a * 3, 0.05 + y, -4 + b * 2.4) for a, b in ((-1, -0.6), (-0.6, 1), (0.8, 1), (1, -0.8), (0, -1.1)) for y in (0, 0.35)], AMBER)
        for q in (-1, 1):
            face_box(s, (x + q * 2 - 1.8, x + q * 2 + 1.8), (0.4, 4), (0.4, 0.75), CORAL if q > 0 else shade(CORAL, 0.9), 0.15)
            slab(s, (x + q * 2 - 1.7, x + q * 2 + 1.7), (0.4, 3.9), (0.1, 0.42), WOOD)
    for x in (-9, -3, 4, 9.4):
        s.box((x, 9.6 + 0.2 * (x > 0), -8), (4.4, 2.6, 2.6), tone(AMBER, 0.06), yaw=x)
    slab(s, (-12, 12), (7.8, 8.2), (-9.7, -6.2), WOOD)
    return s


def silo():
    """Two great jars of grain with brass spouts, and sacks filled at their feet."""
    s = Shape()
    for x, c in ((-6.2, SHELL), (6.2, FOAM)):
        lathe(s, (x, 0, -4), [(2.4, 2.4), (4.4, 5), (4.8, 8.4), (3.6, 11.4), (1.8, 12.8), (2.4, 14)], lambda i, k: (shade(c, 0.86), c if k % 2 else shade(c, 0.93), CORAL if k % 2 else PALE, c, BRASS)[i], 10)
        for k in range(3):
            crest(s, (x, 0, -4), [(0.05, 4.2, 1.2), (2, 3.6, 1), (4.4, 4.7, 0.8), (7, 5.3, 0.6), (8.6, 5.6, 0.2)], 1.0, yaw=60 + 120 * k)
        s.beam((x, 3, -2), (x, 1.9, 0.6), 1.1, BRASS, 6)
        s.hull([(x + math.sin(a) * r, y, 1.2 + math.cos(a) * r) for a in np.linspace(0, 5.4, 6) for r, y in ((2, 0.06), (0.4, 1.5))], AMBER)
    for x, z in ((-1.6, -7), (1.3, -7.4), (0, -4.6), (-0.4, -6.4)):
        y = 2.2 if (x, z) == (-0.4, -6.4) else 0
        lathe(s, (x, y, z), [(1.1, 0.05), (1.5, 0.8), (1.1, 1.9), (0.4, 2.3), (0.7, 2.8)], lambda i, k: (CREAM, shade(CREAM, 0.9), CREAM, CORAL)[i], 6)
    return s


def table():
    """A round table on a shell foot, with four stools."""
    s = Shape()
    lathe(s, (0, 0, 0), [(1.6, 0.05), (0.7, 0.8), (0.6, 2.4), (2.8, 3.0), (2.9, 3.3)], lambda i, k: (BRASS, WOOD, WOOD, PALE)[i], 10)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        lathe(s, (math.sin(a) * 4.2, 0, math.cos(a) * 4.2), [(0.9, 0.05), (0.5, 0.8), (1.05, 1.7), (1.05, 2.0)], lambda i, k: (WOOD, WOOD, CORAL)[i], 5)
    for x, z in ((-1.2, 0.6), (1.1, -0.9)):
        lathe(s, (x, 3.3, z), [(0.36, 0), (0.4, 0.8), (0.3, 1.0)], lambda i, k: (BRASS, PALE)[i], 6)
    return s


def room():
    """Beds built like boats in the back corners, a chest between, a table by the wall and a rug. For homes, the inn and the barracks."""
    s = Shape()
    for x in (-1, 1):
        s.hull([(x * a, y, z) for a, z, k in ((11.9, -9.4, 1), (6.6, -9.4, 1), (11.9, -1.6, 0.8), (6.6, -1.6, 0.8), (9.3, 0.2, 0.1)) for y in (0.06 + 0.8 * (k < 0.5), 1.9)], TEAL if x > 0 else CORAL)
        s.hull([(x * a, y, z) for a, z in ((11.6, -9), (6.9, -9), (11.6, -1.8), (6.9, -1.8)) for y in (1.9, 2.6)], PALE)
        s.hull([(x * a, y, z) for a, z in ((11.7, -6), (6.8, -6), (11.7, -1.7), (6.8, -1.7)) for y in (2.0, 2.85)], NAVY if x > 0 else shade(TEAL, 0.9))
        slab(s, sorted((x * 10.9, x * 7.6)), (2.5, 3.2), (-8.8, -7), CREAM)
        fan(s, (x * 9.25, 1.6, -9.7), 3.6, 5, (PALE, SHELL), 170, 0.2, 0.3)
    cut_box(s, (-2.4, 2.4), (0.06, 2.4), (-9.5, -7.4), WOOD, 0.2)
    slab(s, (-2.5, 2.5), (1.5, 1.8), (-9.6, -7.3), BRASS)
    plate(s, disc(1.1, (0, 5.6), 8), (-9.6, -9.3), BRASS)
    s.hull([(math.sin(a) * 4.4, y, 0.6 + math.cos(a) * 3) for a in np.linspace(0, 2 * math.pi, 11)[:-1] for y in (0.05, 0.16)], CORAL)
    s.hull([(math.sin(a) * 3.4, y, 0.6 + math.cos(a) * 2.2) for a in np.linspace(0, 2 * math.pi, 11)[:-1] for y in (0.1, 0.27)], PALE)
    lathe(s, (9.6, 0, 5.4), [(1.0, 0.05), (0.5, 0.7), (0.5, 2.3), (1.9, 2.8), (1.9, 3.1)], lambda i, k: (BRASS, WOOD, WOOD, PALE)[i], 8)
    lathe(s, (9.6, 0, 1.9), [(0.8, 0.05), (0.5, 0.7), (0.9, 1.6), (0.9, 1.9)], lambda i, k: (WOOD, WOOD, TEAL)[i], 6)
    pot(s, (-10.6, 0.05, 6.8), 1.0)
    return s


def fire():
    """Tongues of flame in the mouth of a forge or a hearth, y = 0 at their foot."""
    s = Shape()
    for k, (x, z, h) in enumerate(((-1, 0, 1.9), (0, 0.2, 2.9), (1, 0, 2.2), (0.4, -0.5, 1.6), (-0.5, -0.4, 2.2))):
        s.hull([(x + a, y * h, z + b) for a, y, b in ((-0.5, 0, -0.3), (0.5, 0, -0.3), (0, 0, 0.45), (-0.4, 0.4, 0), (0.45, 0.35, 0), (0.1, 1, 0))], shade(0xB04A14 if k % 2 else WARM, 1))
    return s


# ---------------------------------------------------------------- inns, guard and shrine
INN_K = 1.42  # the shell under an inn


def inn_top():
    """A floor of guest rooms behind a long balcony, under three great sails; a crescent moon hangs out for a sign."""
    s, h, w, f, b = Shape(), 11.5, 19.2, 14.6, -15.4
    s.hull([(x, y, z) for x in (-w, w) for y in (0, h) for z in (b, f)], shade(FOAM, 0.95))
    one = Shape()
    for x in (-15, -7.6, 0, 7.6, 15):
        porthole(one, x, 5.6, 2.2, 0, pane=PANE)
        if x:
            fan(one, (x, 8.6, 0.05), 2.5, 5, (CORAL, PALE), 150, 0.2, 0.3)
    slab(one, (-19, 19), (0.1, 0.9), (0.1, 3.2), PALE)
    face_box(one, (-19, 19), (-0.7, 0), (0, 3.35), BRASS)
    for a, c in ((-18.6, -4.2), (4.2, 18.6)):
        rail(one, (a, 0.9, 2.8), (c, 0.9, 2.8), 3)
    for x in (-18.4, -11.3, -3.8, 3.8, 11.3, 18.4):
        crest(one, (x, 0, 0), [(-4, 0.3, 0.8), (-1.4, 1, 1.2), (0, 0.9, 1), (h - 3, 0.7, 1), (h, 1.6, 1), (h + 1.4, 2.6, 0.6)], 1.3)
    scales(one, (-19, 19), (0.95, h - 0.4), 0, 3.3, 2.6, (FOAM, shade(FOAM, 0.93), MIST), lambda u, v: min(math.hypot(u - q, v - 5.6) for q in (-15, -7.6, 0, 7.6, 15)) < 3.3 or v > 8.2 and abs((abs(u) + 3.6) % 7.5 - 3.6) < 2.5)
    s.add(one, (0, 0, f))
    for long, at, yaw in ((29, (w, 0, -0.4), 90), (29, (-w, 0, -0.4), -90), (37.6, (0, 0, b), 180)):
        one = Shape()
        for x in (-7, 7):
            porthole(one, x, 5.6, 1.9, 0, pane=PANE, sides=8)
        scales(one, (-long / 2, long / 2), (0.4, h - 0.4), 0, 6, 3.6, (FOAM, shade(FOAM, 0.93)), lambda u, v: math.hypot(abs(u) - 7, v - 5.6) < 3.6)
        s.add(one, at, yaw)
    top = Shape()
    deck(top, 19.9, 15.9, -16, ribs=False)
    sail(top, -15.6, -1, 16, 21, 5, (NAVY, PALE, TEAL, PALE))
    sail(top, -6, 8, 13.4, 14, 4, (TEAL, PALE, PALE, PALE))
    for x in (-1, 1):
        sail(top, -5, 5.6, 5.2, 11, 2.6, (NAVY, PALE, PALE, PALE), at=(x * 13.4, 0, 5.6), yaw=x * 24)
        pot(top, (x * 6.4, 1, 13.6), 1.4)
    s.add(top, (0, h, 0))
    moon = Shape()
    for k in range(9):
        a, c = math.radians(-70 + k * 33), math.radians(-37 + k * 33)
        plate(moon, [(math.cos(t) * r - q, math.sin(t) * r) for t, i in ((a, k), (c, k + 1)) for r, q in ((3.6, 0), (3.6 - 2.3 * math.sin(math.pi * i / 9), 0))], (0, 0.8), BRASS if k % 2 else shade(BRASS, 1.12))
    plate(moon, disc(4.6, (0, 0), 14), (-0.6, -0.1), DEEP)
    plate(moon, disc(0.9, (1.0, 0.4), 5), (-0.15, 0.5), PALE)
    return s.add(moon, (0, h + 1.2, f + 4.2), scale=1.15)


def tavern_top():
    """A fishing boat that came in on a high tide and was asked to stay, on the wave that carried it. A tankard stands over the door."""
    s = deck(Shape(), 19.7, 15.4, -16)
    xs = np.linspace(-19, 20, 10)

    def frame(x):
        t = (x + 19) / 39
        beam = 9.6 * (math.sin(math.pi * (0.24 + 0.76 * t) ** 1.0) ** 0.62 if t < 1 else 0.02)
        return max(beam, 0.15), 3.2 + 5.5 * t ** 4, 12.4 + 5.2 * t ** 3 + 2.4 * (1 - t) ** 3
    prof = [(0, 0), (0.5, 0.12), (0.84, 0.4), (0.97, 0.72), (1.04, 1)]
    for q in (-1, 1):
        for k in range(4):
            for i, (a, b) in enumerate(zip(xs, xs[1:])):
                pts = []
                for x, m, d in ((a, k, 0), (b, k, 0), (b, k + 1, 0.4), (a, k + 1, 0.4)):
                    w, y0, y1 = frame(x)
                    pts.append((x, y0 + (y1 - y0) * prof[m][1], q * (w * prof[m][0] + d)))
                c = tone((TERRA, TERRA, PALE, NAVY)[k], 0.05)
                quad(s, pts, c, (np.mean((a, b)), 14, 0))
                if k == 3:  # the rail along the gunwale
                    s.beam(pts[3], pts[2], 0.9, BRASS)
    w, y0, y1 = frame(xs[0])  # the stern, with its cabin windows
    ring = [(xs[0], y0 + (y1 - y0) * v, q * w * u) for q, rows in ((-1, prof), (1, prof[::-1])) for u, v in rows]
    for a, b in zip(ring[:-1], ring[1:]):
        quad(s, [(xs[0], 9, 0), a, b], RUST, (0, 9, 0))
    quad(s, [(xs[0], 9, 0), ring[0], ring[-1]], RUST, (0, 9, 0))
    for z in (-4.3, 0, 4.3):
        s.add(porthole(Shape(), 0, 10.4, 1.3, 0, pane=PANE, sides=8), (xs[0] - 0.02, 0, z), -90)
    decks = [[(x, frame(x)[1] + (frame(x)[2] - frame(x)[1]) * 0.8, q * frame(x)[0] * 0.98) for q in (-1, 1)] for x in xs]
    skin(s, decks, lambda i, j: tone(WOOD, 0.08), (0, -99, 0))
    slab(s, (-17, -8), (10, 17.4), (-6.4, 6.4), CREAM)  # cabin
    slab(s, (-17.7, -7.2), (17.4, 18.2), (-7.2, 7.2), TEAL)
    for x in (-14.6, -10.4):
        porthole(s, x, 14.8, 1.3, 6.4, pane=PANE, sides=8)
    s.beam((1.5, 9, 0), (0.5, 43, 0), 1.3, WOOD, 6)
    s.beam((0.4, 35, -1.2), (0.8, 18.6, 9.6), 0.6, WOOD, 5)
    for x0, x1, y0, y1, c in ((1.4, 15.5, 18.5, 41, PALE), (0, -15, 21, 39, CORAL)):  # two sails, each full, and full both ways
        rows = []
        for t in np.linspace(0, 1, 5):
            belly = 3.2 * math.sin(math.pi * min(t * 0.9 + 0.08, 1))
            rows.append([(x0 + (x1 - x0) * u * (1 - t), y0 + (y1 - y0) * t + 1.6 * u * (1 - t), belly * math.sin(math.pi * u) + 0.4) for u in (0, 0.34, 0.68, 1)])
        skin(s, rows, lambda i, j: tone(shade(c, 1 - 0.05 * (i % 2)), 0.02), lambda m: m - np.array((0, 0, 9)))
        skin(s, [[(x, y, z - 0.25) for x, y, z in r] for r in rows], shade(c, 0.86), lambda m: m + np.array((0, 0, 9)))
    s.hull([(0.5, 43, 0), (0.5, 40.6, 0), (-6, 41.4, 0.8), (-3, 42.6, 0.2), (0.4, 42, 0.3)], AMBER)
    for z, way in ((9.8, 1), (-9.8, -1)):  # the wave under it
        line = [(-19, 1, 2.2), (-14, 5.4, 1.4), (-9, 2.6, 2), (-3, 6, 1.2), (3, 2.8, 2), (9, 6.6, 1.2), (14, 3.4, 1.8), (19, 7.6, 1)]
        for (x0, y0, d0), (x1, y1, d1) in zip(line, line[1:]):
            s.hull([(x, y, z + way * q) for x, y1_, d in ((x0, y0, d0), (x1, y1, d1)) for y, q in ((0.9, d + 1.6), (y1_, d * 0.4), (0.9, -4))], tone(shade(TEAL, 1.05), 0.06))
            s.beam((x0, y0 + 0.1, z + way * d0 * 0.4), (x1, y1 + 0.1, z + way * d1 * 0.4), 0.9, PALE)
    lathe(s, (0, 1, 13.4), [(2.7, 0), (2.8, 1), (2.6, 1.1), (2.6, 5), (2.8, 5.1), (2.8, 6)], lambda i, k: (BRASS, BRASS, WOOD if k % 2 else shade(WOOD, 1.2), BRASS, BRASS)[i], 10)
    lathe(s, (0, 6.9, 13.4), [(3, 0), (3.2, 0.7), (2.2, 1.6), (0.8, 2.1)], PALE, 8, step=0.88)
    for a, b in (((2.6, 6), (4.8, 5.4)), ((4.8, 5.4), (4.8, 3.2)), ((4.8, 3.2), (2.6, 2.4))):
        s.beam((*a, 13.4), (*b, 13.4), 0.8, BRASS, 5)
    return s


def guard_top():
    """A lookout behind a parapet of standing waves, with a brass horn to call the coast."""
    s = deck(Shape())
    for w, at, yaw in ((13.4, (0, 0, LIP - 0.9), 0), (13.4, (0, 0, -10.4), 180), (10.6, (13, 0, MID), 90), (10.6, (-13, 0, MID), -90)):
        one = Shape()
        slab(one, (-w, w), (0.9, 3), (-0.5, 0.3), STONE)
        for x in np.linspace(-w + 1.8, w - 1.8, 3):
            fan(one, (x, 2.6, -0.4), 3.5, 5, (PALE, MIST), 165, 0.7, 0.4, back=True, lean=0.6)
        s.add(one, at, yaw)
    lathe(s, (0, 0, -2.2), [(6.6, 0.9), (5.9, 1.8), (5.3, 9), (5.6, 10), (7.6, 11.4), (7.6, 12.4)], lambda i, k: (DEEP, CREAM if k % 2 else MIST, BRASS, PALE, PALE)[i], 8)
    for a in (0, 90, 180, 270):
        s.add(porthole(Shape(), 0, 6, 1.5, 0, pane=PANE, sides=8), (math.sin(math.radians(a)) * 5.35, 0, -2.2 + math.cos(math.radians(a)) * 5.35), a)
    for k in range(4):
        crest(s, (0, 0, -2.2), [(11.6, 7.8, 1.2), (14, 7.6, 1), (17, 6.2, 1), (20, 3.8, 0.9), (21.6, 1.8, 0.4)], 1.4, yaw=45 + 90 * k)
    lathe(s, (0, 12.3, -2.2), [(2.4, 0), (1.2, 0.8), (1.2, 1.8), (2.2, 2.6)], lambda i, k: (DEEP, BRASS, BRASS)[i], 8)
    line = [(-3.4, 3.2, 5.2, 0.35), (-1, 2.4, 5.6, 0.6), (1.6, 3, 6.2, 0.9), (3.8, 4.8, 7, 1.3), (5.4, 7.4, 8, 2.4)]
    for (x0, y0, z0, r0), (x1, y1, z1, r1) in zip(line, line[1:]):  # the horn
        s.hull([(x + math.cos(a) * r * 0.75, y + math.sin(a) * r * 0.65, z + math.sin(a) * r * 0.3 + math.cos(a) * r * 0.65) for x, y, z, r in ((x0, y0, z0, r0), (x1, y1, z1, r1)) for a in np.linspace(0, 5.2, 6)], tone(BRASS, 0.06))
    s.beam((2, 1, 6.2), (2, 3, 6.4), 0.8, WOOD)
    s.beam((-9, 1, -7), (-9, 17, -7), 0.6, WOOD, 5)
    for k in range(4):
        x0, x1 = -9 + 2.1 * k, -9 + 2.1 * (k + 1)
        s.hull([(x, y, -7 + z) for x, e, t in ((x0, 0.5 * math.sin(k), k), (x1, 0.5 * math.sin(k + 1), k + 1)) for y in (16.6 - 0.55 * t, 11.6 + 0.55 * t) for z in (e, e + 0.15)], CORAL if k % 2 else shade(CORAL, 0.88))
    return s


SHRINE = (16.2, 20.4)  # half size of its floor


def shrine_base():
    """A floor like the inside of a shell, a pool ringed with coral at the far end, and seats that face it."""
    s, (w, d) = Shape(), SHRINE
    edge = [(-w, -d + 6), (-w + 5, -d), (w - 5, -d), (w, -d + 6), (w, d - 3), (w - 3, d), (-w + 3, d), (-w, d - 3)]
    s.hull([(x * 0.98, y, z * 0.98) for x, z in edge for y in (-22, -1)], FOOT)
    s.hull([(x, y, z) for x, z in edge for y in (-1.1, -0.1)], PALE)
    ring = edge + edge[:1]
    for (x0, z0), (x1, z1) in zip(ring, ring[1:]):
        one, long = Shape(), math.hypot(x1 - x0, z1 - z0)
        h, n = long / 2 - 0.3, max(1, round(long / 6))
        for k in range(n):
            face_box(one, (-h + 2 * h * k / n + 0.1, -h + 2 * h * (k + 1) / n - 0.1), (-4.8, -1.3), (0, rng.uniform(0.3, 0.6)), tone(shade(STONE, 0.8), 0.08), 0.2)
        crests(one, (-h, h), -6.8, 0.9, (0, 0.45), shade(FOAM, 0.78), max(1, round(long / 5)), 0.6)
        face_box(one, (-h, h), (-10, -9), (0, 0.4), shade(TEAL, 0.72))
        nx, nz = np.array((z1 - z0, x0 - x1)) / long
        if nx * (x0 + x1) + nz * (z0 + z1) < 0:
            nx, nz = -nx, -nz
        s.add(one, ((x0 + x1) / 2 * 0.98, 0, (z0 + z1) / 2 * 0.98), math.degrees(math.atan2(nx, nz)))
    hinge = (0, -12.5)  # rays of the floor run from the pool to the door
    marks = [math.radians(a) for a in np.linspace(-62, 62, 12)]
    for k, (a, b) in enumerate(zip(marks, marks[1:])):
        def reach(t):
            return min(30.6 / max(math.cos(t), 0.01), 13.4 / max(abs(math.sin(t)), 0.01))
        pts = [(hinge[0] + math.sin(t) * r, hinge[1] + math.cos(t) * r) for t, r in ((a, 6), (a, reach(a) - 0.2), (b, reach(b) - 0.2), (b, 6))]
        s.hull([(x, y, z) for x, z in pts for y in (-0.6, 0.02 + 0.03 * (k % 2))], tone((CREAM, SHELL, FOAM)[k % 3], 0.03))
    lathe(s, (0, 0, -12.5), [(6.2, -0.4), (6.2, 0.9), (5.4, 1.5), (4.8, 1.3)], lambda i, k: (TEAL, PALE, BRASS)[i], 12)
    lathe(s, (0, 0, -12.5), [(4.9, 1.1), (4.9, 1.2), (0.5, 1.2)], shade(LIGHT, 1.05), 12)
    fan(s, (0, 0, -18.6), 9.4, 11, (PALE, SHELL, CORAL), 172, 0.5, 0.8, back=True, lean=-0.4)
    for x in (-1, 1):
        for z in (-2.2, 3.6):
            cut_box(s, sorted((x * 4.6, x * 10.6)), (0.05, 1.6), (z, z + 1.9), DEEP, 0.2)
            slab(s, sorted((x * 4.4, x * 10.8)), (1.6, 2.0), (z - 0.2, z + 2.1), PALE)
        pot(s, (x * 12.4, 0, 17.4), 1.6, CORAL)
    return s


RIB = [(14.4, -0.8, 3.2), (15.4, 7, 2.6), (15, 15, 2.3), (12.8, 23, 2.1), (8.4, 30, 1.9), (1.2, 34.6, 1.4)]


def shrine_rib():
    """One rib of the nave. Each stands apart, so that people walk in between any two."""
    s = Shape()
    for k, ((x0, y0, t0), (x1, y1, t1)) in enumerate(zip(RIB, RIB[1:])):
        d = np.array((y1 - y0, x0 - x1)) / math.hypot(x1 - x0, y1 - y0)
        s.hull([(x + d[0] * q * t, y + d[1] * q * t, z * t * 0.36) for x, y, t in ((x0, y0, t0), (x1, y1, t1)) for q, z in ((-0.5, -1), (-0.5, 1), (0.5, -0.6), (0.5, 0.6))], tone(PALE, 0.03))
        if k:
            s.hull([(x0 + d[0] * q * t0 + d[1] * -e, y0 + d[1] * q * t0 + d[0] * e, z * t0 * 0.42) for q in (-0.62, 0.62) for e in (-0.4, 0.4) for z in (-1, 1)], BRASS)
    slab(s, (12.9, 16), (-1, 1.5), (-1.9, 1.9), DEEP)
    return s


def shrine_roof():
    """Lapped sheets of shell from rib to rib, and over the way in a scallop as wide as the nave."""
    s, zs = Shape(), np.linspace(-17.4, 15.4, 9)
    line = [(15.6, 17), (13.9, 23.8), (9.1, 31.2), (0, 36)]
    for q in (-1, 1):
        for way, dy, col in ((1, 0, None), (-1, -0.5, shade(FOAM, 0.8))):
            rows = []
            for k, z in enumerate(zs):
                b = 0.9 * (k % 2)
                rows.append([(q * (x + b * (0.6 if x else 0)), y + dy + b * (0.7 if y > 17 else -1.6), z) for x, y in line])
            skin(s, rows, (lambda i, j: tone(shade((TEAL, FOAM, NAVY)[j], 1 if i % 2 else 0.9), 0.03)) if col is None else col,
                 (lambda m: (0, 14, m[2])) if way > 0 else (lambda m: (m[0] * 3, m[1] * 3, m[2])))
        for a, b in zip(rows, rows[1:]):
            s.beam(np.array(a[0]) + (0, 0.3, 0), np.array(b[0]) + (0, 0.3, 0), 0.7, BRASS)
    for k in range(5):  # a crest along the ridge, highest at the front
        z = -14.5 + 6.6 * k
        s.hull([(x, y, z + c) for x, y, c in ((-0.8, 35, -3), (0.8, 35, -3), (-0.8, 35, 3), (0.8, 35, 3), (0, 38.4 + k, 2.4), (0, 37.6 + k, 3.6))], PALE if k % 2 else CORAL)
    fan(s, (0, 23.6, 15.6), 16.4, 13, (PALE, SHELL, CORAL), 178, 0.8, 1.3, back=True, lean=2.0)
    lathe(s, (0, 23.4, 17.4), [(1.6, -1.6), (2.2, 0), (1.6, 1.6)], BRASS, 8)
    return s


# ---------------------------------------------------------------- the set
ROOFS = ("SHELL_CORAL", "WAVE", "SAIL", "HULL", "SHELL_SEA", "CONCH")
SHOPS = {  # a wall's colour, the floor above it, its roof, and what stands inside: (mesh, x, z, yaw, goods); then goods on the counter
    "Weapons": ("CREAM", None, "HULL", [("RACK", -6.2, -9.7, 0, "SWORD"), ("RACK", 6.2, -9.7, 0, "SWORD"), ("PEDESTAL", -9.4, -1, 0, "SHIELD"), ("PEDESTAL", 9.4, -1, 0, "SHIELD")], None, "SWORD", 0.95),
    "Armour": ("CORAL", "C", "SAIL", [("RACK", 0, -9.7, 0, "SHIELD"), ("PEDESTAL", -9.4, -7, 20, "SHIELD"), ("PEDESTAL", 9.4, -7, -20, "SHIELD"), ("PEDESTAL", -9.4, 0, 20, "ROBE"), ("PEDESTAL", 9.4, 0, -20, "ROBE")], None, "SHIELD", 1.45),
    "Potions": ("CREAM", None, "CONCH", [("SHELF", -8.1, -9.7, 0, "FLASK"), ("SHELF", 0, -9.7, 0, "FLASK"), ("PEDESTAL", 9.2, -6, 0, "ORB_GLOW")], "FLASK", "FLASK", 2.6),
    "Food": ("CORAL", None, "WAVE", [("BIN", -9.4, -6.6, 35, "FISH"), ("BIN", 9.4, -6.6, -35, "FISH"), ("BIN", -9.8, 0, 35, "FISH"), ("BIN", 9.8, 0, -35, "FISH"), ("SHELF", 0, -9.7, 0, "FLASK")], "FISH", "FISH", 2.7),
    "Maps": ("CREAM", "A", "SHELL_SEA", [("SHELF", -8.1, -9.7, 0, "SCROLL"), ("SHELF", 8.1, -9.7, 0, "SCROLL"), ("PEDESTAL", 0, -7.6, 0, "SCROLL")], "SCROLL", "SCROLL", 2.8),
    "Trinkets": ("CORAL", None, "SHELL_CORAL", [("SHELF", 0, -9.7, 0, "ORB_GLOW"), ("PEDESTAL", -9.4, -7, 0, "ORB_GLOW"), ("PEDESTAL", 9.4, -7, 0, "ORB_GLOW"), ("PEDESTAL", -9.4, 0, 0, "ORB_GLOW"), ("PEDESTAL", 9.4, 0, 0, "ORB_GLOW")], None, "ORB_GLOW", 2.1),
    "General goods": ("CREAM", "C", "SAIL", [("SHELF", -8.1, -9.7, 0, "LAMP_GLOW"), ("SHELF", 8.1, -9.7, 0, "FLASK"), ("BIN", -9.8, 0, 35, "SCROLL"), ("BIN", 9.8, 0, -35, "FISH"), ("CRATES", 0, -5.6, 180, None)], None, "LAMP_GLOW", 2.6),
    "Clothes": ("CORAL", None, "HULL", [("RACK", -6.2, -9.7, 0, "ROBE"), ("RACK", 6.2, -9.7, 0, "ROBE"), ("PEDESTAL", -9.4, -1, 15, "ROBE"), ("PEDESTAL", 9.4, -1, -15, "ROBE")], None, "ROBE", 1.15),
}
TALL = dict(SWORD=6.9, SHIELD=4.3, FLASK=2.2, FISH=1.35, SCROLL=2.1, ROBE=5.3, LAMP_GLOW=2.4, ORB_GLOW=0)  # to centre a sign
STANDS = {"ORB_GLOW": (0.95, 0.42), "LAMP_GLOW": (0.0, 0.9)}  # lift and size of the two lights when they are goods


def meshes(kit):
    kit.mesh("TH_BASE", base())
    kit.mesh("TH_BACK", back())
    kit.mesh("TH_SIDE_CREAM", side(CREAM))
    kit.mesh("TH_SIDE_CORAL", side(SHELL))
    kit.mesh("TH_LINTEL", lintel())
    kit.mesh("TH_FRONT", beside_door())
    kit.mesh("TH_DOOR", door())
    for name, kind, color in (("CREAM", "plain", CREAM), ("SEA", "scale", FOAM), ("CORAL", "lobed", SHELL)):
        kit.mesh(f"TH_LOW_{name}", low(kind, color))
    kit.mesh("TH_LOW_GLOW", low_glow(), solid=False)
    for name, color, trim in (("A", CREAM, TERRA), ("B", SHELL, TEAL), ("C", MIST, NAVY)):
        kit.mesh(f"TH_UP_{name}", upper(name, color, trim))
    kit.mesh("TH_UP_GLOW", up_glow(), solid=False)
    kit.mesh("TH_RIBBON_GLOW", ribbon(), solid=False, effect="Flow", emit=(9.9, -4, ZF + 1))
    kit.mesh("TH_ROOF_SHELL_CORAL", roof_shell((TERRA, RUST)), solid=False)
    kit.mesh("TH_ROOF_SHELL_SEA", roof_shell((NAVY, TEAL), 11.5, 7), solid=False)
    kit.mesh("TH_ROOF_SAIL", roof_sail((NAVY, TEAL)), solid=False)
    kit.mesh("TH_ROOF_WAVE", roof_wave((TEAL, NAVY)), solid=False)
    kit.mesh("TH_ROOF_CONCH", roof_conch((TERRA, shade(SHELL, 0.95))), solid=False)
    kit.mesh("TH_ROOF_HULL", roof_hull((RUST, TERRA)), solid=False)
    kit.mesh("TH_STEPS", steps())
    kit.mesh("TH_FLIGHT", flight())
    kit.mesh("TH_LANDING", landing())
    kit.mesh("TH_COUNTER", counter())
    kit.mesh("TH_AWNING", awning(), solid=False)
    kit.mesh("TH_SHELF", shelf())
    kit.mesh("TH_PEDESTAL", pedestal())
    kit.mesh("TH_RACK", rack())
    kit.mesh("TH_BIN", bin_())
    kit.mesh("TH_SIGN", sign(), solid=False)
    kit.mesh("TH_SIGN_CRAFT", sign_craft(), solid=False)
    for name, make in dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, FISH=good_fish, SCROLL=good_scroll, ROBE=good_robe).items():
        kit.mesh(f"TH_GOOD_{name}", make(), solid=False)
    kit.mesh("TH_LAMP_GLOW", lamp(), solid=False, effect="Lamp")
    kit.mesh("TH_ORB_GLOW", orb(), solid=False, anim="Hover", effect="Glow")
    kit.mesh("TH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("TH_SMITH", smith())
    kit.mesh("TH_CARPENTER", carpenter())
    kit.mesh("TH_CRATES", crates())
    kit.mesh("TH_STALLS", stalls())
    kit.mesh("TH_SILO", silo())
    kit.mesh("TH_TABLE", table())
    kit.mesh("TH_ROOM", room())
    kit.mesh("TH_INN_TOP", inn_top(), solid=False)
    kit.mesh("TH_TAVERN_TOP", tavern_top(), solid=False)
    kit.mesh("TH_GUARD_TOP", guard_top())
    kit.mesh("TH_SHRINE_BASE", shrine_base())
    kit.mesh("TH_SHRINE_RIB", shrine_rib())
    kit.mesh("TH_SHRINE_ROOF", shrine_roof(), solid=False)

    kit.fit("TH_BASE", "TH_BACK")  # what goes wherever its host goes
    kit.fit("TH_BASE", "TH_LINTEL")
    for name in ("CREAM", "SEA", "CORAL"):
        kit.fit(f"TH_LOW_{name}", "TH_LOW_GLOW")
    for name in "AB":
        kit.fit(f"TH_UP_{name}", "TH_UP_GLOW")
    for y in range(3):
        for x in range(3):
            kit.show("TH_SHELF", f"SHELF_{y + 1}_{x + 1}", (x * 2.45 - 2.45, 2.97 + 3 * y, 1.3), (2.2, 2.5, 2))
    for x in range(3):
        kit.show("TH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 4, 1.15), (3.6, 7.5, 1.2), kind="wall")
    kit.show("TH_PEDESTAL", "TOP", (0, 3.42, 0), (3, 4, 3))
    for x in range(4):
        kit.show("TH_COUNTER", f"COUNTER_{x + 1}", (x * 3.4 - 5.1, 3.72, 0.2), (2.8, 3, 2.4))
    for y in range(2):
        for x in range(2):
            kit.show("TH_BIN", f"BIN_{y + 1}_{x + 1}", (x * 2.4 - 1.2, 2.05 + 1.05 * y, 0.75 - 1.45 * y), (2.3, 2, 1.8))


class Lot:
    """One place of the plan. put() takes points in the lot's own axes: x along the front, z towards the street, y over the floor."""

    def __init__(self, kit, row, n):
        self.kit, self.n, self.__dict__["row"] = kit, n, row
        self.k = min(row["wide"] / WIDE, row["deep"] / DEEP_LOT)
        self.y = self.floor()

    def world(self, x, z):
        p = turn((x, 0, z), self.row["yaw"])
        return self.row["at"][0] + p[0], self.row["at"][1] + p[2]

    def land(self, x, z):
        return ground(*self.world(x, z))

    def floor(self):
        w, d = self.row["wide"] / 2, self.row["deep"] / 2
        return max(self.land(x, z) for x in np.linspace(-w, w, 11) for z in np.linspace(-d, d + 1.5, 11)) + 0.3

    def put(self, mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        at = self.world(x, z)
        return self.kit.place(f"TH_{mesh}", *at, self.row["yaw"] + yaw, y=self.y + up, scale=round(scale, 4))

    def look(self, name, eye, to):
        pts = []
        for x, up, z in (eye, to):
            a, b = self.world(x, z)
            pts.append((a, self.y + up, b))
        self.kit.view(name, *pts)

    def stock(self, good, slots=None):
        """Set stand-ins out on the fitting placed last. The game later puts real items in the same slots."""
        kit, lift, size = self.kit, *STANDS.get(good, (0, 1))
        mesh = f"TH_{good}" if good in STANDS else f"TH_GOOD_{good}"
        host = next(i for i in range(len(kit.placements) - 1, -1, -1) if "slots" in kit.meshes[kit.placements[i]["mesh"]])
        p = kit.placements[host]
        if good not in STANDS:
            kit.meshes[mesh]["stand_in"] = True
        for slot, spec in kit.meshes[p["mesh"]]["slots"].items():
            if slots and slot not in slots:
                continue
            q = turn(np.array(spec["at"]) * p["scale"], p["yaw"]) + np.array(p["at"])
            grow = 1.6 if p["mesh"] == "TH_PEDESTAL" and good in ("SCROLL", "FLASK", "FISH", "ORB_GLOW") else 1
            grow = {"SHIELD": 0.5, "ROBE": 0.78}.get(good, 1) if p["mesh"] == "TH_RACK" else grow  # three hang side by side
            kit.place(mesh, q[0], q[2], p["yaw"] + spec["yaw"], y=q[1] + lift * size * grow * p["scale"], scale=round(p["scale"] * size * grow, 4))
            kit.placements[-1].update(of=host, slot=slot)

    # ------------------------------------------------ what all buildings share
    def way_down(self):
        """Steps from a door. Straight out if that is short; else a landing and a flight along the front, towards the nearer ground."""
        def count(path):
            for i in range(STEPS_LONG):
                if self.land(*path(RUN * (i + 0.5))) >= self.y - 0.15 - RISE * (i + 1) - 0.2:
                    return i + 1
            return 99
        self.straight = count(lambda d: (0, LIP * self.k + d))
        if self.straight <= 7:
            self.put("FLIGHT", 0, -0.05, LIP * self.k, -90)
            self.steps = ("straight", self.straight)
            return
        z = LIP * self.k + 4.3
        ways = [(count(lambda d, q=q: (q * (5 + d), z)), q) for q in (-1, 1)]
        n, q = min(ways)
        self.put("LANDING", 0, 0, LIP * self.k)
        self.put("FLIGHT", 5 * q, -0.12, z, 0 if q > 0 else 180)
        self.steps = ("left" if q < 0 else "right", n)

    def shell(self, color):
        self.put("BASE", scale=self.k)
        for x in (-1, 1):
            self.put(f"SIDE_{color}", x * 12.9 * self.k, scale=self.k)

    def front(self):
        for x in (-1, 1):
            self.put("FRONT", x * SIDE_X * self.k, scale=self.k)
        self.put("LOW_GLOW", scale=self.k)
        self.put("DOOR", -4.45 * self.k, 0, 8.7 * self.k, 96, scale=self.k)

    def top(self, up, roof):
        """Upper floor, roof and the water on both."""
        y, r = T, SMALL if up == "C" else 1
        self.put("RIBBON_GLOW", 0, (y - 0.95) * self.k, scale=self.k)
        if up:
            self.put(f"UP_{up}", 0, y * self.k, scale=self.k)
            y += UPS[up]
            self.put("RIBBON_GLOW", 0, (y - 1.0) * self.k, MID * 2 * self.k * r, 180, scale=self.k * (0.755 if r < 1 else 1))
        self.put(roof, 0, y * self.k, scale=self.k * r)
        self.peak = y * self.k


def shop(lot):
    color, up, roof, fittings, on_top, figure, size = SHOPS[lot.row["name"]]
    k = lot.k
    lot.shell(color)
    lot.put("STEPS", 0, 0, LIP * k)
    lot.top(up, f"ROOF_{roof}")
    lot.put("AWNING", 0, 0, ZF * k, scale=k)
    lot.put("SIGN", 0, 18.3 * k, 12.6 * k, scale=k)
    mesh = figure if figure in STANDS else f"GOOD_{figure}"
    lot.put(mesh, 0, (21.6 - TALL[figure] * size / 2) * k, 14.0 * k, scale=size * k)
    lot.put("COUNTER", 0, 0, 7.2 * k, scale=k)
    if on_top:
        lot.stock(on_top, ("COUNTER_1", "COUNTER_4"))
    for mesh, x, z, yaw, goods in fittings:
        lot.put(mesh, x * k, 0, z * k, yaw, scale=k * (0.8 if mesh == "CRATES" else 1))
        if goods:
            lot.stock(goods)
    lot.put("LAMP_GLOW", 0, 12.6 * k, 1 * k, scale=1.2 * k)


def craft(lot):
    k = lot.k
    lot.shell("CREAM" if lot.row["name"] == "Smith" else "CORAL")
    lot.put("STEPS", 0, 0, LIP * k)
    lot.put(lot.row["name"].upper(), scale=k)
    lot.put("SIGN_CRAFT", 0, 18.2 * k, 12.4 * k, scale=k)
    if lot.row["name"] == "Smith":
        lot.put("FIRE_GLOW", -7.6 * k, 2.2 * k, -1.7 * k, scale=k)
        lot.top(None, "ROOF_WAVE")
    else:
        lot.top(None, "ROOF_SAIL")
        lot.put("ORB_GLOW", 10.3 * k, 6.6 * k, 3.2 * k, scale=0.9 * k)
    lot.put("LAMP_GLOW", 3 * k, 12.4 * k, 3 * k, scale=1.3 * k)


def store(lot):
    k, name = lot.k, lot.row["name"]
    lot.shell(("CREAM", "CORAL")[lot.n % 2])
    lot.put("STEPS", 0, 0, LIP * k)
    if name == "Stables":
        lot.put("STALLS", scale=k)
    elif name == "Granary":
        lot.put("SILO", scale=k)
    else:
        for x, z, yaw in ((-6.6, -5, 8), (6.4, -5, 186), (-7.6, 3, 100)):
            lot.put("CRATES", x * k, 0, z * k, yaw, scale=1.05)
    lot.top(None, {"Stables": "ROOF_HULL", "Granary": "ROOF_CONCH"}.get(name, ("ROOF_SHELL_SEA", "ROOF_HULL")[lot.n % 2]))
    lot.put("LAMP_GLOW", 0, 12.4 * k, 4 * k, scale=1.3 * k)


def inn(lot):
    k, name = lot.k, lot.row["name"]
    lot.shell("CREAM" if name == "Inn" else "CORAL")
    lot.put("STEPS", 0, 0, LIP * k)
    lot.put("RIBBON_GLOW", 0, (T - 0.95) * k, scale=k)
    if name == "Inn":  # quiet: a closed front, beds at the back, a desk
        lot.front()
        lot.put("INN_TOP", 0, T * k)
        lot.put("ROOM", scale=k)
        lot.put("COUNTER", -11.5, 0, 6.5, 90, scale=0.8)
    else:  # loud: open to the street, tables, a long bar and casks
        lot.put("TAVERN_TOP", 0, T * k)
        for x, z in ((-10, 2.5), (9.8, 5), (0.5, -1.2)):
            lot.put("TABLE", x, 0, z, x * 9)
        lot.put("COUNTER", 0, 0, -9.4, scale=1.2)
        lot.stock("FLASK")
        for x in (-11.4, 0, 11.4):
            lot.put("SHELF", x, 0, -13.9, scale=1.25)
            lot.stock("FLASK", ("SHELF_1_1", "SHELF_1_3", "SHELF_2_2", "SHELF_3_1"))
    for x in (-1, 1):
        lot.put("LAMP_GLOW", x * 7, 14, 1, scale=1.8)


def guard(lot):
    lot.shell("CREAM")
    lot.front()
    lot.way_down()
    if lot.row["name"] == "Barracks":
        lot.top(None, "GUARD_TOP")
        lot.put("ROOM", scale=lot.k)
    else:
        lot.top("B", "GUARD_TOP")
        lot.put("TABLE", 5, 0, -2, 20, scale=0.9)
        lot.put("RACK", -6, 0, -9.7 * lot.k, scale=0.95)
        lot.stock("SWORD")
        lot.put("RACK", 6, 0, -9.7 * lot.k, scale=0.95)
        lot.stock("SHIELD")
    lot.put("ORB_GLOW", 0, lot.peak + 17.4 * lot.k, -2.2 * lot.k, scale=1.7)
    lot.put("LAMP_GLOW", 0, 12.4, 2, scale=1.3)


def shrine(lot):
    lot.put("SHRINE_BASE")
    lot.put("STEPS", 0, 0, SHRINE[1] - 0.1)
    for z in (-14.6, -5.2, 4.2, 13.6):
        for yaw in (0, 180):
            lot.put("SHRINE_RIB", 0, 0, z, yaw)
    lot.put("SHRINE_ROOF")
    lot.put("ORB_GLOW", 0, 9.5, -12.5, scale=3.6)
    for x in (-1, 1):
        lot.put("LAMP_GLOW", x * 9, 14, 8, scale=1.8)


def home(lot, enter):
    """Which floor, wall and roof a home gets depends on its place in the row, so that neighbours differ in all three."""
    n = lot.n
    lot.way_down()
    if enter:
        lot.shell(("CORAL", "CREAM")[n % 2])
        lot.front()
        lot.put("ROOM", scale=lot.k)
        lot.put("LAMP_GLOW", 0, 12.2, -1, scale=1.2)
    else:
        lot.put(f"LOW_{('CREAM', 'CORAL', 'SEA')[n % 3]}", scale=lot.k)
    lot.top(("C", None, "A", None, "C", None, "B")[n % 7], f"ROOF_{ROOFS[n * 5 % 6]}")


def main():
    kit = Set("city_tideharbor_houses")
    meshes(kit)
    table = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))["lots"]
    lots, count = [], {}
    for r in table:
        n = count[r["kind"]] = count.get(r["kind"], -1) + 1
        lots.append(Lot(kit, r, n))
    homes = [t for t in lots if t.row["kind"] == "home"]
    enter = sorted(homes, key=lambda t: t.y - t.row["door"])[:round(len(homes) / 6)]  # those with the shortest way up
    for lot in lots:
        kind = lot.row["kind"]
        first = len(kit.placements)
        if kind == "home":
            home(lot, lot in enter)
        else:
            dict(shop=shop, craft=craft, store=store, inn=inn, guard=guard, faith=shrine)[kind](lot)
        used = sum(kit.meshes[p["mesh"]]["triangles"] for p in kit.placements[first:])
        print("LOT", kind, lot.row["name"], [round(v) for v in lot.row["at"]], "floor", round(lot.y, 1), getattr(lot, "steps", ""), "enter" if lot in enter else "", used, flush=True)
    views(kit, lots, homes, enter)
    print("BIG", sorted(((m["triangles"], k) for k, m in kit.meshes.items()), reverse=True), flush=True)
    kit.free(*kit.meshes)  # floors are set from the ground under each lot, with footings that go below it
    kit.finish()


def views(kit, lots, homes, enter):
    by = {}
    for t in lots:
        by.setdefault(t.row["name"], t)
    for name in ("Weapons", "Potions", "Food", "Maps", "Trinkets", "Clothes", "Armour", "General goods"):
        by[name].look(f"shop_{name.lower().split()[0]}", (5, 5, 34), (0, 12, 0))
    by["Food"].look("over_counter", (2, 5.6, 13), (-1.5, 5, -8))
    for name in ("Smith", "Carpenter", "Stables", "Granary", "Storehouse"):
        by[name].look(name.lower(), (-5, 5, 34), (0, 11, 0))
    by["Inn"].look("inn", (-14, 5, 46), (0, 24, 0))
    by["Inn"].look("inn_room", (3, 6, 11), (-3, 5, -14))
    by["Tavern"].look("tavern", (14, 5, 50), (0, 26, 0))
    by["Tavern"].look("tavern_room", (4, 6, 17), (-2, 6, -14))
    by["Shrine"].look("shrine", (-24, 6, 37), (0, 19, 0))
    by["Shrine"].look("shrine_in", (3, 6, 17), (0, 9, -14))
    by["Guard house"].look("guard", (-14, 4, 40), (0, 20, 0))
    by["Barracks"].look("barracks", (14, 4, 40), (0, 16, 0))
    enter[0].look("home_room", (1, 6, 8.5), (-3, 4, -9))
    for k in range(0, len(homes), 5):
        homes[k].look(f"row_{k}", (-26, 10, 44), (24, 12, 0))
    steep = max(homes, key=lambda t: t.y - t.row["door"])
    steep.look("steep", (-22, -4, 36), (2, 4, 6))
    steep.look("behind", (30, 14, -44), (-10, 12, 0))
    c = json.loads((ROOT / "assets/source/world/continent/tideharbor.json").read_text(encoding="utf-8"))["centre"][0]
    y = ground(*c)
    kit.view("street", (c[0] + 4, y + 7, c[1] + 40), (c[0] + 8, y + 16, c[1] - 90))
    kit.view("air_sea", (c[0] + 40, y + 170, c[1] - 420), (c[0] - 10, y - 20, c[1] - 80))
    kit.view("air_west", (c[0] - 330, y + 120, c[1] + 40), (c[0] - 120, y - 10, c[1] - 40))


if __name__ == "__main__":
    main()
