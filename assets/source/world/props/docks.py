"""The two docks: a long timber ramp from the land down to the sea, then a wide head with a boat landing.

Run: python tools/run_blender.py -b --factory-startup --python assets/source/world/props/docks.py -- [--render FOLDER] [--no-export] [--check]

Each follows its surveyed line in places.json. Deck, rails, bents, stones and weeds come from bridges.py. Run this again after
the land changes. Boats ride the water (Moored); their sails and pennants, the crane's hook and the bell are parts of their own.
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import Set, Shape  # noqa: E402
import build_land  # noqa: E402
import bridges  # noqa: E402
from bridges import DEEP, LONGEST, OVER, Builder, Land, Path  # noqa: E402
from road_furniture import LOOK, banner, chip, coil, lamp, lathe, light, pennant, sag, shade, sweep, tube, tusk  # noqa: E402

HALF = 11
HEAD_W, HEAD_L, HEAD_Y = 76, 42, 10   # the platform at the end; HEAD_Y is the survey's last height
FLOAT_Y = 2
TIMBER = dict(wood=(0x93795A, 0x846B4F, 0xA28866), dark=0x57452F, cap=0x6B7466, rope=0xB59B6A)
WEED = 0x4F6B45      # what the sea leaves on the piles
SAIL = (0xCDBB92, 0xBFAC83)
bridges.SIZES["DK"] = (44, 90, 140)


def planks(sh, look, x0, x1, z0, z1, y0, y1=None, size=2.6, thick=1.6):
    """A plank floor as one solid, uneven boards across with dark joints, sloping from y0 at z0 to y1 at z1."""
    y1 = y0 if y1 is None else y1
    row = np.linspace(z0, z1, max(2, round(abs(z1 - z0) / size)) + 1)
    rings = []
    for k, (a, b) in enumerate(zip(row, row[1:])):
        out = (0, 0.35, 0.15, 0.5)[k * 3 % 4]
        for z in (a, b - (0.14 if k + 2 < len(row) else 0)):
            y = y0 + (y1 - y0) * (z - z0) / (z1 - z0)
            m = (x0 + x1) / 2 + (x1 - x0) * (0.12, -0.2, 0.04)[k % 3]  # where the two lengths of board meet
            rings.append([(x0 - out, y, z), (m, y, z), (x1 + 0.5 - out, y, z), (x1 + 0.5 - out, y - thick, z), (x0 - out, y - thick, z)])
    joint = shade(look["wood"][1], 0.62)
    return sweep(sh, rings, lambda n, i: look["dark"] if i > 1 else joint if n % 2 else shade(look["wood"][(n // 2 + n // 8 + i * (n % 3 == 0)) % 3], 1 + 0.05 * ((n // 2) % 3 - 1)))


def pile(sh, look, x, z, top, r=1.5, color=None):
    """A driven pile: weed and shells at the water line, iron band and a worn, chamfered head."""
    c = color or look["wood"][0]
    lathe(sh, (x, 0, z), ((r * 1.12, DEEP), (r * 1.1, -1.4), (r * 1.3, -0.7), (r * 1.26, 0.5), (r * 1.05, 1.2), (r * 0.92, top - 1.9)), 8,
          lambda k, i: (shade(c, 0.7), WEED, WEED, shade(WEED, 0.8), shade(c, 0.94 + 0.12 * (i % 2)))[min(k, 4)], x * 7)
    lathe(sh, (x, top - 1.9, z), ((r * 1.08, 0), (r * 1.08, 0.7), (r * 0.94, 0.75), (r * 0.94, 1.5), (r * 0.6, 1.9)), 8, (look["trim"], look["trim"], c, shade(c, 1.15)), x * 7)


def head_deck(look):
    """Origin: sea level where the ramp ends. Z runs out to sea."""
    sh = Shape()
    planks(sh, look, -HEAD_W / 2, HEAD_W / 2, 0, HEAD_L, HEAD_Y)
    planks(sh, look, -7, 7, HEAD_L, HEAD_L + 26, HEAD_Y, FLOAT_Y)
    planks(sh, look, -24, 24, HEAD_L + 26, HEAD_L + 42, FLOAT_Y)
    for k in range(11):  # cleats on the way down, too low to trip on
        z = HEAD_L + 2.4 + 2.1 * k
        sh.box((0, HEAD_Y - 8 * (z - HEAD_L) / 26 + 0.04, z), (11, 0.24, 0.4), look["dark"])
    return sh


def head_frame(look):
    sh, wood, dark, trim = Shape(), look["wood"], look["dark"], look["trim"]
    w, z1 = HEAD_W / 2, HEAD_L
    line = np.linspace(-w + 2, w - 2, 6)
    for z in (3, z1 / 2, z1 - 3):
        for k, x in enumerate(line):
            pile(sh, look, x * 1.02, z, HEAD_Y + (4.6 if k in (0, 5) else -1), 1.5, wood[k % 3])
        for d in (-1.5, 1.5):
            sh.beam((-w + 0.4, HEAD_Y - 2.7, z + d), (w - 0.4, HEAD_Y - 2.7, z + d), 1.3, dark if d > 0 else wood[1])
        for a, b in zip(line, line[1:]):
            sh.beam((a, HEAD_Y - 3.4, z), (b, 1.4, z), 0.8, wood[2])
    for x in line:
        for a, b in ((4, z1 / 2), (z1 - 4, z1 / 2)):
            sh.beam((x, HEAD_Y - 3, a), (x, 0.6, b), 0.9, wood[1])
        sh.beam((x + 1.6, HEAD_Y - 2, 0.4), (x + 1.6, HEAD_Y - 2, z1 - 0.4), 0.9, wood[2])
    for side in (-1, 1):  # string pieces, with gaps for the ropes, and rope fenders over the side
        x = side * (w - 0.5)
        for a, b in ((0.4, 9.6), (14.4, 28.6), (33.4, z1 - 0.4)):
            chip(sh, (x, HEAD_Y + 0.45, (a + b) / 2), (1, 0.9, b - a), wood[1], bevel=0.2)
        for z in (7.5, 17, 26, 37):
            lathe(sh, (side * (w + 0.95), HEAD_Y - 6.4, z), ((0.35, 0), (0.95, 0.7), (1, 2.8), (0.45, 3.6)), 7, (shade(look["rope"], 0.8), look["rope"], shade(look["rope"], 0.86)), z * 9)
            sh.beam((side * (w + 0.95), HEAD_Y - 3, z), (side * (w - 0.6), HEAD_Y + 0.8, z), 0.22, look["rope"], 4)
        # Rails on the land side and beside the ramp; the mooring edges stay open.
        run = np.linspace(HALF + 0.6, w - 1, 5)
        for k, a in enumerate(run):
            tube(sh, ((side * a, HEAD_Y - 2, 1), (side * a, HEAD_Y + 2, 1), (side * a, HEAD_Y + 4.7, 1)), (0.76, 0.7, 0.6), lambda n, i: shade(dark, 1 + 0.12 * (i % 2)), 6)
            lathe(sh, (side * a, HEAD_Y + 4.6, 1), ((0.75, 0), (0.85, 0.25), (0.1, 0.85)), 6, (trim, look["cap"]))
            if k:
                for y, r, drop in ((4.2, 0.24, 0.7), (2.3, 0.2, 0.5)):
                    tube(sh, sag((side * run[k - 1], HEAD_Y + y, 1), (side * a, HEAD_Y + y, 1), drop, 5), r, (look["rope"], shade(look["rope"], 0.86)), 5)
        q = [(side * 6.4, HEAD_Y - 8 * k / 3, HEAD_L + 1 + 24 * k / 3) for k in range(4)]
        for k, p in enumerate(q):
            tube(sh, ((p[0], p[1] - 1.5, p[2]), (p[0], p[1] + 4.3, p[2])), (0.6, 0.5), dark, 6)
            lathe(sh, (p[0], p[1] + 4.2, p[2]), ((0.62, 0), (0.62, 0.3), (0.1, 0.7)), 6, look["cap"])
            if k:
                for y, r in ((3.8, 0.36), (2, 0.26)):
                    tube(sh, [(q[k - 1][0], q[k - 1][1] + y, q[k - 1][2]), (p[0], p[1] + y, p[2])], r, wood[2], 6)
        for z in (HEAD_L + 28, HEAD_L + 40):  # guide piles and barrels of the floating landing
            pile(sh, look, side * 22, z, 9, 1.2)
            tube(sh, [(side * 22 + math.cos(t) * 1.75, FLOAT_Y + 0.5, z + math.sin(t) * 1.75) for t in np.linspace(0, 2 * math.pi, 9)], 0.22, trim, 4)
            for x in (6, 13):
                lathe(sh, (side * x - 3.2, FLOAT_Y - 2.4, z), ((0.9, 0), (1.3, 1), (1.42, 3.2), (1.3, 5.4), (0.9, 6.4)), 8, (look["wood"][1], shade(look["wood"][1], 0.86)), lying=True)
    for x in (-3.4, 3.4):  # a ladder from the head to the water
        sh.beam((x * 0.4 - 28, HEAD_Y + 2.6, z1 + 1), (x * 0.4 - 28, -4, z1 + 1), 0.5, dark, 6)
    for y in np.arange(-2, HEAD_Y + 1, 1.5):
        sh.beam((-29.4, y, z1 + 1), (-26.6, y, z1 + 1), 0.36, wood[2], 5)
    return sh


def bollard(look):
    """A mooring post with turns of rope and a spare coil on the boards."""
    sh, rope = Shape(), look["rope"]
    lathe(sh, (0, 0, 0), ((1.5, -1), (1.5, 0.3), (1.05, 0.5), (0.86, 2.6), (1.25, 3), (1.25, 3.5), (0.6, 3.9)), 8, (look["trim"], look["trim"], look["dark"], look["dark"], look["trim"], shade(look["trim"], 1.3)))
    coil(sh, (0, 0.75, 0), 1.05, 4, 0.4, rope, 9)
    for k, (r, y) in enumerate(((1.6, 0.2), (1.35, 0.55), (1.5, 0.88))):
        ring = [(3 + math.cos(a) * r, y + 0.06 * math.sin(3 * a + k), 0.2 * k + math.sin(a) * r) for a in np.linspace(0, 2 * math.pi, 11)]
        tube(sh, ring, 0.24, (rope, shade(rope, 0.86)), 5)
    return tube(sh, ((1, 1, 0.5), (1.7, 0.4, 1.2), (2.4, 0.2, 1.6)), 0.22, rope, 5)


def crate(sh, at, size, yaw, look):
    """A framed crate with separate boards and corner irons."""
    x, y, z = at
    wood = look["wood"]
    sh.box((x, y + size / 2, z), (size * 0.88,) * 3, look["dark"], yaw)
    for a in (0, 90, 180, 270):
        for k in range(3):  # boards of each side
            p = prop_tools.turn(((k - 1) * size * 0.25, 0, size * 0.44), yaw + a)
            sh.box((x + p[0], y + size / 2, z + p[2]), (size * 0.235, size * 0.8, size * 0.06), wood[(k + a // 90) % 3], yaw + a)
        p = prop_tools.turn((size * 0.44, 0, size * 0.44), yaw + a)
        chip(sh, (x + p[0], y + size / 2, z + p[2]), (size * 0.15, size, size * 0.15), shade(wood[1], 0.85), yaw, bevel=size * 0.025)
        for h in (0.08, 0.92):
            p = prop_tools.turn((0, 0, size * 0.455), yaw + a)
            sh.box((x + p[0], y + size * h, z + p[2]), (size * 0.76, size * 0.14, size * 0.1), wood[2], yaw + a)
    for k in range(3):  # lid
        p = prop_tools.turn(((k - 1) * size * 0.27, 0, 0), yaw)
        sh.box((x + p[0], y + size * 0.95, z + p[2]), (size * 0.25, size * 0.08, size * 0.82), wood[(k + 1) % 3], yaw)


def barrel(sh, at, look, lid):
    c = look["wood"][1]
    lathe(sh, at, ((1.1, 0), (1.34, 0.7), (1.38, 0.72), (1.42, 1), (1.38, 1.02), (1.48, 1.75), (1.38, 2.48), (1.42, 2.5), (1.38, 2.8), (1.34, 2.82), (1.1, 3.5), (0.95, 3.5), (0.95, 3.3)), 10,
          lambda k, i: look["trim"] if k in (1, 2, 3, 6, 7, 8) else lid if k > 11 else shade(c, 0.93 + 0.14 * (i % 2)), at[0] * 40)
    lathe(sh, (at[0], at[1] + 3, at[2]), ((0.96, 0), (0.96, 0.36)), 10, lid)


def cargo(look):
    """A pile of crates, barrels, sacks and pots about 12 studs across."""
    sh, sack = Shape(), 0xB3A27C
    crate(sh, (0, 0, 0), 4.6, 12, look)
    crate(sh, (4.9, 0, 0.6), 3.8, -8, look)
    crate(sh, (0.6, 4.6, 0.2), 3.2, 38, look)
    crate(sh, (-3.4, 0, 4), 3, 25, look)
    barrel(sh, (1.6, 0, 4.2), look, look["flag"])
    barrel(sh, (4.6, 0, 4.4), look, look["trim"])
    for k, (x, y, z, a) in enumerate(((-4.8, 0, -1, 20), (-4.6, 0, 1.3, -10), (-4.7, 1.1, 0.1, 50), (4.6, 3.8, 0.4, 70))):  # tied sacks
        c = shade(sack, (1, 0.9, 1.06)[k % 3])
        lathe(sh, (x, y, z), ((1.1, 0), (1.5, 0.5), (1.35, 1.1), (0.6, 1.5), (0.26, 1.65), (0.5, 2)), 7, (c, c, shade(c, 1.08), look["rope"], c), a)
    return sh


def nets(look):
    """A drying rack for a net."""
    sh = Shape()
    for x in (-5.5, 5.5):
        for d in (-1.8, 1.8):
            tube(sh, ((x, -0.2, d), (x * 0.99, 7.4, -d * 0.12)), (0.4, 0.28), look["dark"], 6)
        coil(sh, (x, 6.2, 0), 0.5, 3, 0.24, look["rope"], 7)
    tube(sh, ((-6.6, 6.8, 0), (0, 6.6, 0), (6.6, 6.8, 0)), 0.32, look["wood"][2], 6)
    return sh


def net(look):
    """The net itself, hung from the rack's pole: origin at the middle of the pole."""
    sh, cord = Shape(), shade(look["rope"], 0.78)

    def at(a, b):  # a across, b down
        return (a, -b + 0.12 * math.sin(a * 2), 0.4 + b * 0.16 + 0.35 * math.sin(a * 0.9 + b * 0.5))
    for a in np.arange(-6.5, 5.2, 1.3):
        for s in (1, -1):
            pts = [at(a + (0.65 if s > 0 else 0.65) + s * 0.65 * (-1) ** k, k * 0.95) for k in range(6)]
            tube(sh, pts, 0.055, cord, 3)
    tube(sh, [at(a, 0) for a in np.linspace(-5.4, 5.4, 9)], 0.13, look["rope"], 4)
    tube(sh, [at(a, 4.8) for a in np.linspace(-5.4, 5.4, 9)], 0.12, look["rope"], 4)
    for k, a in enumerate(np.arange(-5, 5.1, 2)):
        lathe(sh, (a, -5.15, at(a, 4.8)[2]), ((0.12, 0), (0.42, 0.3), (0.42, 0.5), (0.12, 0.8)), 7, look["flag"] if k % 2 else 0xC9B07A)
    return sh


def crane(look):
    """Loading crane: post on a braced step, jib over the water along +Z, drum with a crank and a back stay. Its hook is apart."""
    sh, wood, rope, trim = Shape(), look["wood"], look["rope"], look["trim"]
    for z in (-2.6, 2.6):
        chip(sh, (0, 0.6, z), (9, 1.2, 1.5), look["dark"], bevel=0.2)
    for x in (-2.6, 2.6):
        chip(sh, (x, 0.9, 0), (1.5, 1.2, 8), wood[1], bevel=0.2)
        for z in (-1, 1):
            sh.beam((x * 1.3, 1, z * 0.4), (0, 8, 0), 0.9, wood[1], 6)
            sh.beam((x * 0.2, 1, z * 3.4), (0, 7, 0), 0.8, wood[2], 6)
    tube(sh, ((0, 0, 0), (0, 10, 0), (0, 21, 0)), (1.25, 1.1, 0.9), lambda k, i: shade(wood[0], 0.94 + 0.1 * (i % 2)), 8)
    for y in (8, 13.4, 19.8):
        lathe(sh, (0, y, 0), ((1, 0), (1.36, 0.1), (1.36, 0.8), (1, 0.9)), 8, trim)
    lathe(sh, (0, 20.8, 0), ((0.9, 0), (1.3, 0.3), (0.08, 3.6)), 8, (trim, look["flag"]))
    for a in np.arange(4) * math.pi / 2 + 0.8:
        tusk(sh, [(math.cos(a) * 1.1, 20.2, math.sin(a) * 1.1), (math.cos(a) * 2.4, 20.6, math.sin(a) * 2.4), (math.cos(a) * 3, 22, math.sin(a) * 3)], 0.36, shade(trim, 1.3), 5)
    for x in (-0.62, 0.62):  # the jib is a pair of spars
        tube(sh, ((x, 12.6, -1), (x, 18.4, 8), (x * 0.7, 24, 17)), (0.62, 0.56, 0.44), wood[2], 6)
        sh.beam((x, 7, 0.6), (x, 17.2, 6.4), 0.8, wood[1], 6)
    for y, z in ((15, 2.8), (18.4, 8), (21.6, 13.1)):
        sh.beam((-1.1, y, z), (1.1, y, z), 0.7, trim, 6)
    for x in (-0.5, 0.5):  # two sheaves at the tip
        lathe(sh, (x - 0.15, 24, 16.8), ((0.5, 0), (0.95, 0.02), (0.72, 0.16), (0.95, 0.3), (0.5, 0.32)), 10, trim, lying=True)
    tube(sh, ((0, 20.6, 0), (0, 22.6, 9), (0, 24.6, 16.6)), 0.2, rope, 5)
    tube(sh, ((0, 20.6, 0), (0, 10, -3), (0, 1.4, -5.4)), 0.24, rope, 5)
    lathe(sh, (-1.9, 4, -2.2), ((1.4, 0), (1.4, 0.4), (0.85, 0.45), (0.95, 1), (0.85, 1.9), (0.95, 2.8), (0.85, 3.35), (1.4, 3.4), (1.4, 3.8)), 10, (trim, trim, rope, shade(rope, 0.86), rope, shade(rope, 0.86), trim, trim), lying=True)
    tube(sh, ((1.9, 4, -2.2), (2.8, 4, -2.2), (2.8, 5.4, -2.6), (3.8, 5.4, -2.6)), 0.2, trim, 5)
    return tube(sh, ((0, 4.8, -2), (0, 13, 0.6), (0, 24.7, 16.4)), 0.16, rope, 4)


def hook(look):
    """What swings from the jib: rope, block, hook and a netted load. Origin: the jib's tip."""
    sh, rope, trim = Shape(), look["rope"], look["trim"]
    for x in (-0.35, 0.35):
        sh.beam((x, 0, 0), (x * 0.7, -10, 0), 0.2, rope, 5)
    chip(sh, (0, -10.6, 0), (1.1, 1.7, 0.8), look["wood"][1], bevel=0.2)
    tube(sh, ((0, -11.3, 0), (0, -12, 0), (0.5, -12.5, 0), (0.1, -13, 0), (-0.5, -12.6, 0)), (0.2, 0.24, 0.24, 0.2, 0.08), trim, 6)
    crate(sh, (0, -18.6, 0), 3.8, 30, look)
    ring = [(math.cos(a) * 2.75, -15.2, math.sin(a) * 2.75) for a in np.linspace(0, 2 * math.pi, 9)]
    tube(sh, ring, 0.13, rope, 4)
    for k, p in enumerate(ring[:-1]):
        a = (k + 0.5) * math.pi / 4
        tube(sh, ((0, -12.8, 0), p, (math.cos(a) * 2.6, -17.2, math.sin(a) * 2.6), (0, -19, 0)), 0.11, (rope, shade(rope, 0.86)), 4)
    return sh


def boat(rows, color, rim, inner, strakes=3):
    """An open clinker hull from half sections (z, half width at the rim, rim height, half width at the floor, keel height)."""
    rings = []
    for z, w, top, floor, keel in rows:
        side = []
        for k in range(strakes):  # each strake overlaps the one below it
            t0, t1 = k / strakes, (k + 1) / strakes
            for t, o in ((t0, 0.13), (t1, 0)):
                bow = floor + (w - floor) * math.sin(t * math.pi / 2) ** 0.85
                side.append((bow + o * (w > 0.6), keel + (top - keel) * t))
        k = 0.88
        q = side + [(w + 0.2, top), (w + 0.2, top + 0.32), (w * k, top + 0.32), (w * k * 0.97, top - 0.3), (floor * k, keel + 0.7)]
        rings.append([(-x, y, z) for x, y in q[::-1]] + [(x, y, z) for x, y in q])
    n = len(rings[0])
    outer = 2 * strakes

    def color_at(_, i):
        j = min(i, n - 2 - i) if i < n - 1 else -1  # counted from the middle of the inside, the same on both sides
        half = n // 2
        k = (i - half) if i >= half else (half - 2 - i)
        if i == half - 1:
            return shade(color, 0.7)
        if j < 0:
            return inner
        if k < outer:
            return shade(color, (0.84, 0.95, 1.08)[(k // 2) % 3]) if k % 2 == 0 else shade(color, 0.72)
        return rim if k < outer + 3 else inner
    return sweep(Shape(), rings, color_at)


def rowboat(look):
    rows = [(-5.8, 1.4, 2.3, 0.7, 0.4), (-4.4, 2.1, 1.95, 1.1, -0.3), (-2, 2.6, 1.75, 1.5, -0.6), (0.8, 2.7, 1.7, 1.6, -0.7), (3.4, 2, 2, 1, -0.4), (5.2, 1.1, 2.5, 0.5, 0.1), (6.4, 0.3, 3.1, 0.15, 0.9)]
    sh, wood = boat(rows, look["flag"], look["dark"], look["wood"][1]), look["wood"]
    for z, w in ((-3.6, 3.7), (-0.6, 4.7), (2.4, 4)):
        chip(sh, (0, 1.05, z), (w, 0.3, 1.1), wood[2], bevel=0.08)
    for z in (-2, 1, 3.6):
        sh.box((0, -0.02 + 0.1 * (z > 3), z), (2.2, 0.24, 0.5), wood[0])
    for side in (-1, 1):  # oars laid along the seats, in their locks
        tube(sh, ((side * 0.9, 1.45, -4.9), (side * 1.15, 1.5, 1.6)), 0.15, wood[2], 6)
        chip(sh, (side * 1.18, 1.52, 2.5), (0.6, 0.14, 2.1), shade(wood[2], 0.9), 3 * side, bevel=0.05)
        tube(sh, ((side * 2.55, 1.9, 0.6), (side * 2.65, 2.5, 0.5), (side * 2.65, 2.5, 0.9)), 0.09, look["trim"], 4)
    coil(sh, (0, 0.3, 4.1), 0.62, 3, 0.26, look["rope"], 8)
    lathe(sh, (0.7, 0.1, -2.2), ((0.5, 0), (0.66, 0.9), (0.56, 0.9), (0.4, 0.3)), 8, (0x8A9296, look["trim"], look["dark"]))
    return sh


def sloop(look):
    """Small cargo boat, 34 studs long. Its sail and pennant are parts of their own."""
    wood, rope, dark, trim = look["wood"], look["rope"], look["dark"], look["trim"]
    rows = [(-15.4, 3.4, 6, 1.8, 1), (-13, 4.4, 5.3, 2.8, -0.4), (-9, 5.4, 4.4, 3.4, -1.6), (-4, 5.9, 3.9, 3.8, -2.1), (1, 6, 3.8, 3.8, -2.2), (6, 5.2, 4.2, 3.1, -1.8), (10.6, 3.7, 5, 1.9, -0.8), (14.4, 2, 6.1, 0.9, 0.5), (18, 0.45, 7.8, 0.3, 2.8)]
    sh = boat(rows, wood[1], look["flag"], wood[0], 4)
    planks(sh, look, -4.2, 3.7, -9, 9, 2, thick=0.6, size=1.8)
    lathe(sh, (0, 0, 2), ((0.72, -1), (0.62, 12), (0.42, 32.6)), 8, lambda k, i: shade(wood[2], 0.95 + 0.1 * (i % 2)))
    for y in (2.6, 10.2, 22, 31):
        lathe(sh, (0, y, 2), ((0.5, 0), (0.86, 0.1), (0.86, 0.5), (0.5, 0.6)), 8, trim)
    lathe(sh, (0, 32.5, 2), ((0.42, 0), (0.62, 0.3), (0.1, 1.1)), 8, look["flag"])
    tube(sh, ((0, 8.8, 1.4), (0, 9.4, -6), (0, 10, -13)), (0.42, 0.4, 0.3), wood[2], 7)   # boom
    tube(sh, ((0, 5.8, 13), (0, 8.4, 19), (0, 10.2, 23.6)), (0.5, 0.4, 0.22), wood[2], 7)   # bowsprit
    for a, b in (((0, 31.6, 2), (0, 10, 23.2)), ((0, 31.6, 2), (0, 6.2, -15)), ((0, 26, 2), (0, 10.2, -12.8))):
        tube(sh, (a, (np.array(a) + b) / 2 - (0, 0.25, 0), b), 0.12, rope, 4)
    for side in (-1, 1):  # shrouds with ratlines
        feet = [(side * 5.6, 4.2, z) for z in (-0.6, 2, 4.6)]
        for f in feet:
            sh.beam(f, (0, 27, 2), 0.17, rope, 4)
            lathe(sh, (f[0], f[1], f[2]), ((0.2, 0), (0.4, 0.3), (0.2, 0.8)), 6, dark)
        for k in range(1, 7):
            t = k * 0.115
            p, q = (np.array(f) + (np.array((0, 27, 2)) - f) * t for f in (feet[0], feet[2]))
            sh.beam(p, q, 0.12, rope, 3)
    tusk(sh, [(0, 6.6, 17.2), (0, 8.8, 19), (0, 11.6, 19.2), (0, 13.4, 17.6), (0, 13.2, 16)], 1, look["flag"], 7)   # figurehead
    for side in (-1, 1):
        tusk(sh, [(side * 0.4, 11.4, 18.8), (side * 1.8, 12.6, 18), (side * 2.4, 14.6, 16.4)], 0.4, 0xBFB08E, 5)
        for z in (-6, -2, 2, 6):  # shields along the rail
            x = side * (6.15 if abs(z) < 3 else 5.6)
            lathe(sh, (x, 4.1 + 0.03 * z * z * (z > 0) * 0.3, z), [(q, side * h) for q, h in ((1.2, -0.12), (1.25, 0.1), (0.45, 0.3), (0.08, 0.75))], 8, lambda k, i: trim if k == 2 else shade(look["flag"] if i % 2 else dark, 1), lying=True)
    chip(sh, (0, 4.4, -11.4), (6.4, 4.4, 5.4), wood[0], bevel=0.25, top=0.94)   # cabin
    chip(sh, (0, 6.9, -11.4), (7.2, 0.6, 6.4), dark, bevel=0.18)
    chip(sh, (0, 7.4, -11.4), (5.4, 0.5, 4.8), shade(dark, 1.15), bevel=0.18)
    chip(sh, (0.2, 3.9, -8.62), (1.9, 3.2, 0.3), dark, bevel=0.1)
    for side in (-1, 1):
        lathe(sh, (side * 3.16, 4.9, -11.4), ((0.5, -0.2), (0.8, -0.16), (0.8, 0.16), (0.5, 0.2)), 10, (trim, trim, trim), lying=True)
        tube(sh, ((side * 1.4, 6.6, -14.9), (side * 1.4, 8.3, -14.9)), 0.16, dark, 5)
    sh.beam((-1.8, 8.3, -14.9), (1.8, 8.3, -14.9), 0.34, dark, 6)
    tube(sh, ((0, 6.2, -15.6), (0, 2, -16), (0, -1.6, -15.8)), (0.4, 0.55, 0.7), dark, 5)   # rudder
    crate(sh, (1.6, 2, 6), 2.6, 20, look)
    barrel(sh, (-1.6, 2, 5.6), look, look["flag"])
    coil(sh, (-2, 2.1, -4), 1, 3, 0.32, rope, 9)
    return sh


def sail(look):
    """The loosened mainsail, held by hoops to the mast. Origin: the mast's foot, on the boat's own axes."""
    sh, rows, cols = Shape(), 7, 5
    luff = np.linspace(10.4, 25.6, rows)

    def at(j, i, d):  # j up, i back from the mast; it bellies to one side
        t, w = i / cols, j / (rows - 1)
        reach = 12.6 * (1 - 0.72 * w)
        return (1.7 * math.sin(math.pi * t * 0.9) * (0.5 + 0.8 * w * (1 - 0.4 * w)) + d, luff[j] - 0.4 * t + 2.2 * w * t, 1.2 - reach * t)
    rings = [[at(j, i, 0.07) for i in range(cols + 1)] + [at(j, i, -0.07) for i in range(cols, -1, -1)] for j in range(rows)]
    sweep(sh, rings, lambda j, i: look["flag"] if j == 4 else SAIL[j % 2])
    p, q = np.array(at(rows - 1, 0, 0)) + (0, 0.2, 0.2), np.array(at(rows - 1, cols, 0)) + (0, 0.5, -0.8)
    tube(sh, (p, (p + q) / 2, q), (0.3, 0.26, 0.16), look["wood"][2], 6)   # gaff
    for j in range(rows - 1):
        tube(sh, [(math.cos(a) * 0.85, luff[j] + 0.5, 2 + math.sin(a) * 0.85) for a in np.linspace(0, 2 * math.pi, 8)], 0.1, look["dark"], 4)
    for i in range(1, cols + 1):   # reef points
        b = at(1, i, 0.1)
        sh.beam(b, (b[0] + 0.15, b[1] - 1.1, b[2]), 0.1, look["rope"], 3)
    return sh


def bell_frame(look):
    """The harbour bell's frame, with a small roof."""
    sh, dark, wood = Shape(), look["dark"], look["wood"]
    for x in (-2, 2):
        chip(sh, (x, 0.35, 0), (1.5, 0.7, 4), wood[1], bevel=0.15)
        tube(sh, ((x, 0, 0), (x * 0.96, 8.4, 0)), (0.5, 0.42), lambda k, i: shade(dark, 1 + 0.12 * (i % 2)), 7)
        for z in (-1, 1):
            sh.beam((x, 0.6, z * 1.7), (x, 4, 0), 0.4, wood[2], 5)
        tube(sh, ((x, 5.8, 0), (x * 0.4, 7.6, 0)), 0.26, dark, 5)
    sh.beam((-3, 8, 0), (3, 8, 0), 0.8, wood[1], 6)
    for side in (-1, 1):
        bridges.shingles(sh, lambda t, w, up, side=side: (-3.6 + t, 8 + 2.1 * w + up, side * 2.4 * (1 - w)), 3, 7.2, (look["cap"], shade(look["cap"], 0.86), shade(look["cap"], 1.1)), 1.5, 0.22)
    tube(sh, ((-3.8, 10.4, 0), (3.8, 10.4, 0)), 0.32, dark, 6)
    return sh


def harbour_bell(look):
    """The bell and its rope. Origin: the pin it swings on."""
    sh, brass = Shape(), 0xB58F43
    sh.beam((-1, 0, 0), (1, 0, 0), 0.34, look["trim"], 6)
    lathe(sh, (0, 0, 0), ((0.2, 0.1), (0.4, -0.3), (0.8, -0.6), (1, -1.6), (1.15, -2.3), (1.6, -2.9), (1.6, -3.1), (1.3, -3.05), (0.8, -1.8), (0.4, -0.8), (0.1, -0.7)), 12,
          (look["trim"], brass, shade(brass, 1.15), brass, shade(brass, 1.12), shade(brass, 0.85), look["dark"], look["dark"], look["dark"], look["dark"]))
    sh.beam((0, -0.8, 0), (0, -3, 0), 0.16, look["trim"], 5)
    lathe(sh, (0, -3.5, 0), ((0.1, 0), (0.36, 0.25), (0.1, 0.6)), 7, look["trim"])
    tube(sh, ((0, -3.4, 0), (0.1, -4.6, 0), (0, -5.8, 0)), 0.1, look["rope"], 4)
    return lathe(sh, (0, -6.3, 0), ((0.1, 0), (0.24, 0.2), (0.1, 0.55)), 6, look["rope"])


def mast(look):
    """A fat raking mast with a horned top, for a banner over the water. +Z is out to sea."""
    sh, dark, trim = Shape(), look["dark"], look["trim"]
    chip(sh, (0, 0.6, 0), (4, 1.4, 4), look["wood"][1], bevel=0.3)
    tube(sh, ((0, -3, -0.4), (0, 8, 0), (0, 22, 1.4)), (1.15, 0.95, 0.6), lambda k, i: shade(dark, 1 + 0.13 * (i % 2)), 8)
    for y, w in ((2.6, 1.35), (9, 1.25), (17.6, 1.05)):
        lathe(sh, (0, y, y * 0.05), ((w - 0.35, 0), (w, 0.15), (w, 0.9), (w - 0.35, 1.05)), 8, trim)
    for side in (-1, 1):
        sh.beam((side * 1.8, 0.8, 0), (0, 6.4, 0), 0.6, look["wood"][2], 6)
        tusk(sh, [(0, 20.6, 1.3), (side * 1.8, 21.2, 1.4), (side * 2.8, 23, 1.5), (side * 2.2, 25.6, 1.6)], 0.55, 0xBFB08E, 6)
    tusk(sh, [(0, 21.8, 1.4), (0, 24, 1.6), (0, 27, 1.8)], 0.55, look["flag"], 6)
    sh.beam((0, 19.4, 1), (0, 19.4, 6), 0.6, dark, 6)
    return sh.beam((0, 14.6, 0.8), (0, 19.2, 4), 0.4, dark, 5)


def dock(kit, build, land, name, line, biome):
    look = {**LOOK[biome], **TIMBER}
    pts = np.array([(p[0] * build_land.SCALE, p[2] * build_land.SCALE, -p[1] * build_land.SCALE) for p in line])
    off = [y - land.height(x, z) for x, y, z in pts]
    first = max(4, next(k for k, d in enumerate(off) if d > 2))
    out = (pts[-1] - pts[-2]) / np.linalg.norm((pts[-1] - pts[-2])[[0, 2]]) * [1, 0, 1]
    path = Path(land, [*pts, pts[-1] + out * (OVER + 4)], first, len(pts) - 1, HALF, open_end=True)
    path.y[-1] = path.y[-2] = path.y[-3] = HEAD_Y
    piers, n, a = bridges.spans(path, 28, 5), max(1, math.ceil(path.length / LONGEST - 0.02)), 0
    piers = piers[piers < path.length - 6]
    cut = np.linspace(0, path.length, n + 1)
    for k in range(n):
        sh, a, b = bridges.deck(path, look, a, cut[k + 1], False)
        bridges.frame_timber(sh, path, look, a, b, piers)
        bridges.wings(sh, path, LOOK[biome], land, a, b, open_end=True)
        build.put(f"DK_{name}_DECK_{k + 1}", sh, path)
        build.put(f"DK_{name}_RAIL_{k + 1}", bridges.rail_timber(path, look, a, b), path, bridges.guard(path, a, b))
        a = b
    for s in piers:
        build.pier("DK_BENT", lambda w, h: bridges.bent(look, w, h), path, s, -5, HALF * 2, "DK")
    build.settle(biome, path, piers, open_end=True, wet=False)
    for k in range(7):
        s, side = 6 + (path.length - 12) * k / 6, 1 if k % 2 else -1
        x, y, z = path.at(s, side * (HALF + 0.4), -3)
        kit.place(lamp(kit, "Verdant Valley", foot=False), x, z, path.yaw(s) + 90 * side, y=y)
    end, yaw = path.at(path.length), path.yaw(path.length)

    def at(mesh, make, x, y, z, turn=0, parts=(), **how):
        """Places a mesh on the dock's own axes. parts: (name, builder, where, how it moves), made and fitted the first time."""
        if mesh not in kit.meshes:
            kit.mesh(mesh, make(look), seat="free", **how)
            for part, build_part, where, move in parts:
                kit.mesh(part, build_part(look), solid=False, **move)
                kit.fit(mesh, part, where)
        p = prop_tools.turn((x, 0, z), yaw)
        kit.place(mesh, end[0] + p[0], end[2] + p[2], yaw + turn, y=y)
    w = HEAD_W / 2
    at("DK_HEAD_DECK", head_deck, 0, 0, 0)
    at("DK_HEAD_FRAME", head_frame, 0, 0, 0)
    for side in (-1, 1):
        for z in (12, 31):
            at("DK_BOLLARD", bollard, side * (w - 3), HEAD_Y, z, 180 if side > 0 else 0)
        at("DK_BOLLARD", bollard, side * 19, FLOAT_Y, HEAD_L + 30, 180 if side > 0 else 0)
        p = prop_tools.turn((side * (w - 4), 0, HEAD_L - 2.4), yaw)
        kit.place(lamp(kit, "Verdant Valley", foot=False), end[0] + p[0], end[2] + p[2], yaw, y=HEAD_Y - 3)
    if "DK_MAST" not in kit.meshes:
        kit.mesh("DK_MAST", mast(look), seat="free")
        kit.fit("DK_MAST", banner(kit, "Verdant Valley"), (0, 18.8, 4.4), 90, 1.5)
    for side in (-1, 1):
        at("DK_MAST", mast, side * 10, HEAD_Y, HEAD_L - 2, 0)
    at("DK_CARGO", cargo, -24, HEAD_Y, 9, 20)
    at("DK_CARGO", cargo, 25, HEAD_Y, 14, 200)
    at("DK_CRANE", crane, 28, HEAD_Y, 28, 90, [("DK_CRANE_HOOK", hook, (0, 24, 16.8), dict(anim="Sway"))])
    at("DK_NETS", nets, -24, HEAD_Y, 27, 8, [("DK_NETS_NET", net, (0, 6.7, 0), dict(anim="Sway"))])
    at("DK_BELL", bell_frame, -17.5, HEAD_Y, HEAD_L - 3, 0, [("DK_BELL_BELL", harbour_bell, (0, 7.5, 0), dict(anim="Sway"))])
    at("DK_SLOOP", sloop, w + 9.4, 0, 20, 180, [("DK_SLOOP_SAIL", sail, (0, 0, 0), dict(anim="Sway", pivot=(0, 10, 2))),
                                               ("DK_SLOOP_PENNANT", lambda k: pennant(k["flag"]), (0, 32, 2.1), dict(anim="Sway"))], anim="Moored")
    for x, z, turned in ((-w - 5.2, 14, 8), (-w - 5.6, 32, -5), (12, HEAD_L + 46.6, 86)):
        at("DK_ROWBOAT", rowboat, x, 0.3, z, turned, anim="Moored")
    # Lines from the posts to the boats, slack enough for the swell. One mesh, so its ends meet every boat.
    if "DK_LINES" not in kit.meshes:
        lines, rope = Shape(), look["rope"]
        for p, q, drop in (((w - 3, 11.6, 12), (w + 6.4, 5.4, 7), 1.2), ((w - 3, 11.6, 31), (w + 6.6, 5.2, 33.4), 1.2), ((w - 3, 11.6, 31), (w + 5.2, 4.8, 25), 1),
                           ((-w + 3, 11.6, 12), (-w - 4.4, 3, 20), 1.4), ((-w + 3, 11.6, 31), (-w - 6.1, 3, 38), 1.4), ((19, FLOAT_Y + 1.6, HEAD_L + 30), (18, 3, HEAD_L + 46.2), 1)):
            tube(lines, sag(p, q, drop, 8), 0.2, (rope, shade(rope, 0.84)), 5)
        kit.mesh("DK_LINES", lines, solid=False, seat="free")
    kit.place("DK_LINES", end[0], end[2], yaw, y=0)

    def eye(x, y, z):
        p = prop_tools.turn((x, 0, z), yaw)
        return end[0] + p[0], y, end[2] + p[2]
    kit.view(f"{name}_head", eye(-85, 40, 115), eye(4, 6, 10))
    kit.view(f"{name}_sloop", eye(80, 16, 62), eye(38, 11, 20))
    kit.view(f"{name}_player", eye(4, HEAD_Y + 6, 4), eye(-14, HEAD_Y + 2, 34))
    kit.view(f"{name}_boats", eye(-66, 8, 34), eye(-34, 7, 20))
    kit.view(f"{name}_far", eye(260, 60, 60), eye(0, 40, -180))
    kit.view(f"{name}_deck", path.at(path.length - 70, 3, 8), eye(0, 9, 30))
    kit.view(f"{name}_land", path.at(0, 14, 8), path.at(50, 0, 0))
    return path


def main():
    check = "--check" in sys.argv
    if check:
        sys.argv.remove("--check")
    kit = Set("docks")
    survey = prop_tools._survey = build_land.Survey()
    land = Land(survey)
    build = Builder(kit, land)
    for k, line in enumerate(survey.places["docks"]):
        x, z = line[8][0] * build_land.SCALE, -line[8][1] * build_land.SCALE
        u, v = (int(round((w + build_land.HALF) / build_land.CELL)) for w in (x, z))
        biome = build_land.BIOMES[int(survey.biome[v, u])]
        name = f"DOCK{k + 1}"
        path = dock(kit, build, land, name, line, biome)
        text = f"{name} {biome} length {path.length:.0f}  off survey {np.abs(path.y - path.road)[2:-2].max():.1f}"
        if check:
            text += "  holes {}  step in half a stud {:.2f} at {}  land over deck {:.2f}".format(*bridges.walk(land, kit, f"DK_{name}", path, 0))
        print(text, flush=True)
    for name, m in kit.meshes.items():
        print("MESH", name, m["triangles"], sum(p["mesh"] == name for p in kit.placements))
    kit.finish()


if __name__ == "__main__":
    main()
