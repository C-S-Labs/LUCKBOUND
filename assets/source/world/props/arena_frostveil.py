"""Frostveil's three action spots (arenas.json), built from Rimeford's black logs, iron, red cloth and deep blue ice.

ring   The Sunken Jotun: a stone giant sunk to the chest, one hand on the rim, looks down on a stake-ringed fighting floor.
climb  The Upright Keel: a dragon ship stood on its stern in a fang of ice. Up the thwarts, out along the mast, up to the prow.
run    The Sawyers' Run: the ice cutters' timber slide, with saws, swinging blocks and breaking floes, to the horn arch.

Each spot has one floor piece that everything on level ground is fitted to. Whatever a game rule would use is a slot on its host
(kind trigger, hazard, launch, prize, spawn, gate, emblem, target) and, where it moves, a mesh of its own. want() records the
motion a part should have where ANIMS has none like it.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import prop_tools
from cover_tools import boulder
from prop_tools import Set, Shape, arenas, turn
from town_highwatch import cloth
from town_rimeford import (CUT, DARK, FIRE, FUR, HEMP, LOG, OCHRE, RED, SNOW_DEEP, SNOW_LOW, STONE, TRIM, House, crystal, drift_, head, loft, mound,
                           pipe, solid, timber, timber_fire, tongue)
from town_wayhaven import lathe, shade

ICE = (0x44749B, 0x376287, 0x5488AC, 0x2B5074)  # cut from deep in the glacier
SLAB, IRON, COLD = 0x6C748A, 0x3D3B42, 0x7FD0F0
SNOW = 0xBCCAD8


class Piece(House):
    """A House that also carries slots: (name, kind, at, size, yaw, stand-in, part standing there)."""

    def __init__(self):
        super().__init__()
        self.slots = []

    def slot(self, name, kind, at, size, yaw=0, stand_in=None, part=None):
        self.slots.append((name, kind, at, size, yaw, stand_in, part))
        return self


def make(kit, name, s, **kw):
    kit.mesh(name, s, **kw)
    for mesh, at, yaw, scale in getattr(s, "parts", ()):
        kit.fit(name, mesh, at, yaw, scale)
    for slot, kind, at, size, yaw, stand_in, part in getattr(s, "slots", ()):
        kit.show(name, slot, at, size, stand_in, yaw, kind)
        if part:
            kit.fit(name, part, at, yaw)
            kit.fitted[name][-1] += (slot,)


def want(kit, name, **motion):
    """axis, seconds a turn or swing, swing in degrees, slide in studs: for the game to read."""
    kit.meshes[name]["want"] = motion


def lay(s, other, at=(0, 0, 0), yaw=0, pitch=0, roll=0):
    """Add another shape, tipped over first."""
    r = Shape()
    r.faces, r.colors, r.verts = other.faces, other.colors, [tuple(p) for p in Shape._set(other.verts, (0, 0, 0), 0, pitch, roll)]
    return s.add(r, at, yaw)


def wedge(s, a0, a1, r0, r1, y0, y1, color, worn=0.3):
    """Floor or kerb stone between two bearings (degrees) and two radii, its upper edge worn."""
    pts = []
    for y, w in ((y0, 0), (y1 - worn, 0), (y1, worn)):
        for r, e in ((r0 + w, w), (r1 - w, w)):
            for a, d in ((a0, 1), ((a0 + a1) / 2, 0), (a1, -1)):
                t = math.radians(a + d * math.degrees((e + 0.08) / max(r, 1)))
                pts.append((math.sin(t) * r, y, math.cos(t) * r))
    return s.hull(pts, color)


def stake(s, a, b, r, tone, tip=0.24):
    """Sharpened log, the cut point paler."""
    a, b = np.array(a, float), np.array(b, float)
    neck = b + (a - b) * tip
    timber(s, a, neck, r * 2, tone, shade(CUT, 0.8), 7)
    pipe(s, [neck, b], [r * 1.06, 0], shade(CUT, 0.86), 7)


def hewn(s, at, size, color, yaw=0, cut=0.9):
    """Sawn ice or dressed stone with bold cut corners."""
    x, y, z = np.array(size) / 2
    r = Shape()
    r.hull([(sx * a, sy * b, sz * c) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)
            for a, b, c in ((x, y - cut, z - cut), (x - cut, y, z - cut), (x - cut, y - cut, z))], color)
    for k, f in enumerate(r.faces):  # worn corners catch the light, faces differ a little
        p = np.array([r.verts[i] for i in f[:3]])
        v = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
        r.colors[k] = shade(color, 1.15 if v.max() < 0.98 * np.linalg.norm(v) else 1.05 if v.argmax() == 1 else 0.88 + 0.06 * (k % 3))
    return s.add(r, at, yaw)


def chain(s, a, b, size=1.0, tone=IRON):
    """Heavy links, turned by quarters."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / (1.5 * size)))
    step = (b - a) / n
    axis = step / np.linalg.norm(step)
    u = np.cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    for k in range(n):
        side, m = (u, np.cross(axis, u))[k % 2] * 0.42 * size, a + step * (k + 0.5)
        for e in (-1, 1):
            s.beam(m - step * 0.62 + side * e, m + step * 0.62 + side * e, 0.3 * size, shade(tone, 1.25 - 0.15 * (k % 2)))
        for e in (-0.6, 0.6):
            s.beam(m + step * e - side * 1.25, m + step * e + side * 1.25, 0.3 * size, tone)
    return s


# ---------------------------------------------------------------- shared parts
def shared(kit):
    s = Shape()  # flames for a bowl about 5 wide
    for k, (x, z, h, r) in enumerate(((0, 0, 5.6, 1.0), (1.1, 0.4, 4.1, 0.8), (-0.9, 0.8, 4.4, 0.8), (-0.3, -1.1, 3.8, 0.8), (0.9, -0.9, 3.1, 0.6))):
        tongue(s, x, z, h, r, (0.3 * (-1) ** k, 0.2), (0xF08A30, 0xF5A03A)[k % 2], k)
    kit.mesh("AF_FLAMES_GLOW", s, solid=False, anim="Flicker", effect="Fire")
    s = Shape()
    for k, (x, z, h) in enumerate(((0.2, 0.5, 3.2), (-0.6, -0.2, 2.6), (0.7, -0.3, 2.2))):
        tongue(s, x, z, h, 0.6, (0, 0.1), FIRE, k + 5)
    kit.mesh("AF_FLAME_HEART_GLOW", s, solid=False, anim="Flicker")
    s, rng = Shape(), np.random.default_rng(3)
    for k in range(9):
        a, y, q = k * 2.4, 3.4 + k * 0.55, rng.uniform(0.09, 0.17)
        c = np.array((math.sin(a) * (0.6 + 0.12 * k), y, math.cos(a) * (0.6 + 0.12 * k)))
        s.hull([c + np.array(d) * q for d in ((1, 0, 0), (-1, 0, 0), (0, 1.6, 0), (0, -1.6, 0), (0, 0, 1), (0, 0, -1))], 0xFF9A3C)
    kit.mesh("AF_EMBERS_GLOW", s, solid=False, anim="Float", effect="Embers")

    s = Piece()  # brazier on three clawed legs
    for k in range(3):
        a = math.radians(120 * k + 60)
        pipe(s, [(math.sin(a) * r, y, math.cos(a) * r) for r, y in ((3.4, -0.4), (2.5, 0.6), (1.5, 2.6), (2.1, 4.6), (3.3, 6.2), (3.1, 7.4))], [0.55, 0.5, 0.42, 0.42, 0.36, 0], IRON, 5)
        s.box((math.sin(a) * 1.6, 2.7, math.cos(a) * 1.6), (0.9, 0.9, 0.9), OCHRE, yaw=math.degrees(a))
    lathe(s, (0, 3.4, 0), [(0.8, 0), (1.8, 0.4), (2.9, 1.8), (3.1, 1.9), (3.1, 2.4), (2.6, 2.4), (1.6, 1.2)], lambda i, k: shade(IRON, 1.2 if i in (3, 4) else 0.95 + 0.1 * (k % 2)), 12)
    timber_fire(s, (0, 4.9, 0), 1.9)
    s.part("AF_FLAMES_GLOW", (0, 5.2, 0)).part("AF_FLAME_HEART_GLOW", (0, 5.3, 0), 40).part("AF_EMBERS_GLOW", (0, 5.2, 0))
    make(kit, "AF_BRAZIER", s)

    kit.mesh("AF_BANNER", cloth(6.4, 13, RED, 0.8, 3.0, 6, 8, 0.22, OCHRE), solid=False, anim="Sway", pivot=(3.2, 0, 0))
    want(kit, "AF_BANNER", axis=[1, 0, 0], seconds=4, swing=8)
    s = Piece()  # war banner: a leaning pole, a cross-tree with tusks, a plain field for an emblem
    pipe(s, [(0, -3, 0), (0, 10, 0.4), (0, 21, 1.6)], [0.85, 0.7, 0.55], shade(LOG, 1.1), 7)
    pipe(s, [(0, 20.6, 1.5), (0, 23, 1.9), (0, 26.4, 2.6)], [0.9, 1.0, 0], IRON, 6)
    for e in (-1, 1):
        pipe(s, [(0, 18.6, 1.4), (e * 4, 18.7, 1.4), (e * 5.8, 20.2, 1.4), (e * 6.0, 22.4, 1.4)], [0.5, 0.45, 0.35, 0], TRIM, 6)
        s.box((e * 3.6, 18.6, 1.4), (0.5, 1.3, 1.3), OCHRE)
    for y in (2.6, 9, 15):
        lathe(s, (0, y, 0.03 * y), [(0.95, -0.4), (1.05, 0), (0.95, 0.4)], IRON, 8)
    s.hull([(x * q, y, z * q) for y, q in ((-2, 2.2), (0.6, 1.9), (1.4, 1.2)) for x, z in ((1, 0.4), (0.4, 1), (-0.4, 1), (-1, 0.4), (-1, -0.4), (-0.4, -1), (0.4, -1), (1, -0.4))], shade(STONE, 0.8))
    s.part("AF_BANNER", (-3.2, 18.2, 2.1)).slot("EMBLEM", "emblem", (0, 10.6, 2.9), (4, 4, 0.4))
    make(kit, "AF_BANNER_POLE", s)

    s = Shape()  # where a prize stands until there are real ones
    lathe(s, (0, 0, 0), [(1.0, 0), (1.0, 0.3), (0.35, 0.8), (0.35, 1.5), (1.2, 2.3), (1.4, 3.6), (1.1, 3.6), (0.6, 2.6)], lambda i, k: 0xA08A5C if i % 2 else 0x8C7850, 8)
    kit.mesh("AF_STAND_IN_HERO", s)
    s = Piece()  # the pedestal it stands on
    for r, y0, y1, k in ((4.2, -1.2, 1.0, 0.85), (3.3, 1.0, 1.8, 1.0)):
        lathe(s, (0, 0, 0), [(r, y0), (r, y1 - 0.3), (r - 0.3, y1)], lambda i, j, k=k: shade(SLAB, k * (1.12 if i else 0.95 + 0.06 * (j % 2))), 8)
    lathe(s, (0, 1.8, 0), [(2.2, 0), (1.8, 0.6), (1.8, 1.9), (2.5, 2.5), (2.5, 3.0), (2.2, 3.2)], lambda i, k: OCHRE if i == 3 else shade(SLAB, 0.9 + 0.07 * (k % 2)), 8)
    s.slot("PRIZE", "prize", (0, 5, 0), (3, 4, 3), 0, "AF_STAND_IN_HERO")
    make(kit, "AF_PEDESTAL", s)

    s = Shape()  # ice teeth that shoot up through a grate
    for k, (x, z, h) in enumerate(((0, 0, 7.4), (2.3, 1.0, 5.4), (-2.1, 1.5, 5.8), (0.9, -2.4, 5.2), (-1.8, -1.7, 4.6), (2.6, -1.4, 3.8), (0.2, 2.7, 4.2))):
        crystal(s, (x, -1.4, z), (x * 1.35, h, z * 1.35), 1.25 - 0.06 * k, ICE[k % 3])
    kit.mesh("AF_ICE_TEETH", s, effect="Snow", emit=(0, 0.6, 0))
    want(kit, "AF_ICE_TEETH", axis=[0, 1, 0], seconds=3, slide=-8)
    s = Piece()
    for k in range(16):
        wedge(s, k * 22.5, k * 22.5 + 22.5, 4.1, 5.2, -0.6, 0.55 + 0.05 * (k % 2), shade(IRON, 1.1 + 0.1 * (k % 2)), 0.15)
    s.cylinder((0, -0.6, 0), 4.2, 0.75, DARK, 16)
    s.slot("TEETH", "hazard", (0, 0, 0), (9, 8, 9), 0, None, "AF_ICE_TEETH")
    make(kit, "AF_GRATE", s)

    for k, (rx, rz, h) in enumerate(((6.5, 4.6, 1.5), (4.2, 5.4, 1.1), (9, 5, 2.2))):
        kit.mesh(f"AF_MOUND_{k + 1}", mound(rx, rz, h, 20 + k, SNOW_DEEP), seat="free")
    kit.mesh("AF_DRIFT", drift_(17, 7, 2.6, 4), seat="free")
    s = Shape()  # dark rock breaking the snow
    for k, (x, z, w) in enumerate(((0, 0, 7), (5, 1.6, 4.6), (-3.4, 3.4, 3.6))):
        boulder(s, (x, w * 0.2, z), (w * 1.2, w * 1.1, w), 0x55607C, 0x6C7893, 0x3F4860, 20, 30 + k, 3.0, 25 * k)
    kit.mesh("AF_ROCKS", s, seat="free")

    s = Shape()  # hide stretched over a hoop: throws whoever lands on it
    lathe(s, (0, 0, 0), [(4.0, -0.4), (4.4, 0), (4.4, 0.9), (4.0, 1.2), (3.6, 1.1), (0.6, 0.7)], lambda i, k: (IRON, IRON, OCHRE, OCHRE, shade(FUR, 1.08 - 0.12 * (k % 2)))[i], 14)
    kit.mesh("AF_LAUNCH_DRUM", s)
    want(kit, "AF_LAUNCH_DRUM", axis=[0, 1, 0], seconds=0.4, slide=2)
    s = Shape()  # two cut blocks to climb by
    for k, (x, z, y) in enumerate(((0, 0, 4.4), (5.4, 3.4, 8.8))):
        hewn(s, (x, y / 2 - 1.5, z), (7.4, y + 3, 7), ICE[(k + 1) % 3], 12 - 30 * k, 0.8)
        s.box((x, y - 1.6, z), (7.7, 0.8, 7.3), IRON, yaw=12 - 30 * k)
    kit.mesh("AF_ICE_STEPS", s)
    covers(kit)


# ---------------------------------------------------------------- the ring
def ring_floor():
    s, rng = Piece(), np.random.default_rng(11)
    lathe(s, (0, 0, 0), [(39.6, -5), (39.6, 0.2), (35, 0.45), (1, 0.45)], shade(SLAB, 0.55), 40)
    for r0, r1, n, y in ((25.4, 34.6, 26, 1.0), (14.6, 23.6, 18, 1.0), (6.4, 14.4, 11, 1.0)):
        for k in range(n):
            wedge(s, 360 * k / n + r0, 360 * (k + 1) / n + r0, r0, r1, 0.2, y + rng.uniform(-0.08, 0.1), shade(SLAB, rng.choice([0.84, 0.92, 1.0, 1.07])), 0.35)
    for k in range(32):  # iron ring set in the floor
        wedge(s, k * 11.25, k * 11.25 + 11.25, 23.7, 25.3, 0.2, 1.06, shade(IRON, 1.1 + 0.12 * (k % 2)), 0.12)
    lathe(s, (0, 0, 0), [(6.2, 0.2), (6.2, 1.0), (5.8, 1.2), (4.6, 1.2), (4.5, 1.02), (0.5, 1.02)], lambda i, k: (IRON, IRON, OCHRE, DARK, shade(RED, 0.85 + 0.12 * (k % 2)))[i], 16)
    for k in range(8):  # iron-shod darts pointing out from the middle
        a, long = math.radians(45 * k), (20.5, 13.2)[k % 2]
        u, v = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        s.hull([u * r + v * w + np.array((0, y, 0)) for r, w, y in ((6.4, 0.3, 0.8), (6.4, 0.3, 1.2), (8.8, 1.5, 0.8), (8.8, -1.5, 0.8), (8.8, 0, 1.36), (long, 0, 0.8), (long, 0, 1.12), (6.4, -0.3, 0.8))], (shade(RED, 0.9), OCHRE)[k % 2])
    for k, a in enumerate(GATES):
        p = turn((0, 1, 31), a)
        s.slot(f"SPAWN_{k + 1}", "spawn", tuple(p), (4, 6, 4), a + 180)
    return s.slot("BOSS", "spawn", (0, 1.2, 0), (12, 14, 12), 180)


GATES, SPAN = (66.3, 142.1, 217.9, 293.7), 56.8


def rim():
    """A fifth of the raised lip, middle on +Z: kerb blocks bound with iron, and sharpened logs leaning out behind them."""
    s, rng = Shape(), np.random.default_rng(5)
    n = 7
    for k in range(n):
        a0, a1 = -SPAN / 2 + SPAN * k / n, -SPAN / 2 + SPAN * (k + 1) / n
        wedge(s, a0, a1, 34.8, 39.4 + rng.uniform(-0.2, 0.3), -1, 3.9 + rng.uniform(-0.25, 0.25), shade(STONE, rng.uniform(0.78, 0.94)), 0.55)
        wedge(s, a0, a1, 34.45, 36, 0.4, 1.6, shade(SLAB, 0.8 + 0.08 * (k % 2)), 0.2)
        a = math.radians(a1)
        if k < n - 1:
            s.box((math.sin(a) * 37, 2.2, math.cos(a) * 37), (1.0, 4.3, 5.3), IRON, yaw=a1)
            s.hull([(math.sin(a) * r + math.cos(a) * w, y, math.cos(a) * r - math.sin(a) * w) for r, w, y in ((36, 0.8, 4.2), (36, -0.8, 4.2), (38, 0.8, 4.2), (38, -0.8, 4.2), (37, 0, 6.2))], shade(IRON, 1.3))
    m = 13
    for k in range(m):
        a, long = math.radians(-SPAN / 2 + 2 + (SPAN - 4) * k / (m - 1)), (9.5, 12.5, 8.6, 11.2)[k % 4]
        d = np.array((math.sin(a), 0, math.cos(a)))
        stake(s, d * 40.2 + (0, -2, 0), d * (41 + long * 0.42) + (0, long, 0), 0.95 + 0.1 * (k % 3), shade(LOG, rng.uniform(0.9, 1.2)))
    for k in range(4):  # rail that ties them
        a0, a1 = (math.radians(-SPAN / 2 + 1 + (SPAN - 2) * (k + e) / 4) for e in (-0.04, 1.04))
        timber(s, (math.sin(a0) * 41.2, 3.4 + 0.3 * (k % 2), math.cos(a0) * 41.2), (math.sin(a1) * 41.2, 3.4 + 0.3 * (k % 2), math.cos(a1) * 41.2), 1.1, TRIM)
    return s


def crossed(s, y, half, top, k=1.0, z=0.0, thick=1.3):
    """Two boards that cross over a gate and end in beasts' heads."""
    r = Shape()
    for side in (1, -1):
        a, b = np.array((side * 0.5, y, -side * half)), np.array((side * 0.5, y + top, side * half * 0.42))
        r.beam(a, b, thick * k, shade(TRIM, 1.0 + 0.08 * side))
        head(r, b, b - a, side, 1.25 * k)
    return s.add(r, (0, 0, z), 90)


def gate():
    """Stands on the rim and faces out along +Z."""
    s = Piece()
    for x in (-1, 1):
        stones_ = [(7.4, -1.5, 3.2, 5.4), (7.3, 3.2, 4.9, 4.3)]
        for px, y0, y1, w in stones_:
            hewn(s, (x * px, (y0 + y1) / 2, 0), (w, y1 - y0, w * 1.15), shade(STONE, 0.86), 0, 0.5)
        timber(s, (x * 7.2, 3, 0), (x * 8.4, 23, 0), 3.1, LOG, sides=10)
        for y in (6.6, 13.5, 20.4):
            lathe(s, (x * (7.02 + 0.06 * y), y, 0), [(1.6, -0.6), (1.85, -0.4), (1.85, 0.4), (1.6, 0.6)], IRON, 10)
        for y in (9.2, 11.2):
            pipe(s, [(x * 7.6, y, 1), (x * 7.7, y + 0.3, 3.2), (x * 7.7, y + 1.8, 4.6)], [0.6, 0.45, 0], OCHRE, 5)
        pipe(s, [(x * 8.4, 22.4, 0), (x * 11, 24, 0), (x * 12.4, 27.4, 0), (x * 11.6, 31, 0)], [1.3, 1.1, 0.7, 0], shade(FUR, 0.92), 7)
        lathe(s, (x * 8.4, 22.6, 0), [(1.8, -0.8), (2.0, 0), (1.5, 0.9)], OCHRE, 10)
        s.beam((x * 7.5, 13.2, 0), (x * 3, 17.4, 0), 1.0, shade(TRIM, 1.1))
        chain(s, (x * 3.6, 18.4, -1.7), (x * 3.6, 13.4, -1.7), 0.8)
    timber(s, (-11.4, 18.2, 0), (11.4, 18.2, 0), 2.3, shade(LOG, 1.15), sides=9)
    timber(s, (-9.6, 20.6, 0), (9.6, 20.6, 0), 1.4, TRIM)
    crossed(s, 18.5, 6.5, 9.5, 1.0, 1.5)
    s.cylinder((0, 21.2, 2.2), 2.7, 0.7, OCHRE, 14, pitch=90).cylinder((0, 21.2, 2.7), 2.1, 0.6, shade(RED, 0.9), 14, pitch=90)
    s.slot("BARS", "gate", (0, 11.2, -1.7), (10.4, 12, 1.6), 0, None, "AF_GATE_BARS").slot("EMBLEM", "emblem", (0, 19.6, 3.5), (3.2, 3.2, 0.4))
    s.slot("WAY_IN", "trigger", (0, 1, 0), (10, 10, 6))
    return s


def gate_bars():
    s = Shape()
    for k in range(6):
        stake(s, (-4.4 + k * 1.76, 11.5, 0), (-4.4 + k * 1.76, -0.2 + 0.5 * (k % 2), 0), 0.62, shade(LOG, 1.0 + 0.1 * (k % 2)), 0.16)
    for y in (4, 8.6):
        s.box((0, y, 0), (10.2, 0.9, 1.6), IRON)
        for k in range(6):
            s.hull([(-4.4 + k * 1.76 + dx, y + dy, 0.8) for dx, dy in ((-0.35, 0), (0.35, 0), (0, 0.35), (0, -0.35))] + [(-4.4 + k * 1.76, y, 1.15)], OCHRE)
    return s


def covers(kit):
    s = Shape()  # stacked ice, climbable
    for k, (x, y, z, w, h, d) in enumerate(((-3.6, 2.2, 0, 6.6, 5.2, 7.4), (3.6, 1.7, 0.6, 7.0, 4.2, 6.6), (-3.2, 6.9, -0.4, 5.6, 4.0, 5.8), (0.6, 1.2, 5.2, 5, 3.2, 3.8))):
        hewn(s, (x, y, z), (w, h, d), ICE[k % 3], (4, -9, 11, 20)[k], 0.75)
    for z in (-1.8, 1.9):  # iron straps
        s.box((-3.6, 4.9, z), (6.9, 0.25, 0.7), IRON, yaw=4).box((-0.1, 2.4, z - 0.1), (0.3, 5.2, 0.7), IRON, yaw=4)
    kit.mesh("AF_COVER_ICE", s)
    s = Shape()  # spiked trestle
    timber(s, (-7, 3.2, 0), (7, 3.2, 0), 1.9, shade(LOG, 1.05), sides=9)
    for k in range(6):
        x = -5.7 + k * 2.28
        for e in (-1, 1):
            stake(s, (x + e * 0.35, -0.8, -e * 3.0), (x + e * 0.35, 7.6 + 0.5 * (k % 2), e * 3.2), 0.62, shade(TRIM, 0.85 + 0.12 * ((k + e) % 3)))
    for x in (-6.4, 0, 6.4):
        lathe_ring(s, (x, 3.2, 0), 1.05, 0.9, OCHRE if x == 0 else IRON)
    kit.mesh("AF_COVER_STAKES", s)
    s = Shape()  # fallen column, cut with bands
    r = Shape()
    for k, (y0, y1, a, b) in enumerate(((0, 5.4, 3.1, 3.0), (5.9, 11.2, 3.0, 2.85), (12, 16.4, 2.8, 2.7))):
        q = Shape()
        lathe(q, (0, 0, 0), [(a * 0.9, y0), (a, y0 + 0.35), (b, y1 - 0.35), (b * 0.88, y1)], lambda i, j: shade(STONE, (0.7, 0.86, 1.0)[i] * (1 + 0.05 * (j % 3))), 9)
        lathe(q, (0, (y0 + y1) / 2, 0), [(a, -0.8), (a + 0.22, -0.6), (a + 0.22, 0.6), (a, 0.8)], (OCHRE, IRON, shade(RED, 0.9))[k], 9)
        r.add(q, (0.5 * (k % 2), 0, 0.3 * k), 13 * k)
    lay(s, r, (8.4, 2.3, 0), 0, 0, 88)
    boulder(s, (-8.6, 0.8, 2.4), (4.2, 3.6, 3.6), shade(STONE, 0.86), shade(STONE, 0.96), shade(STONE, 0.7), 18, 4)
    boulder(s, (9.8, 0.4, -2.6), (3.0, 2.6, 2.8), shade(STONE, 0.86), shade(STONE, 0.96), shade(STONE, 0.7), 16, 8)
    kit.mesh("AF_COVER_COLUMN", s)


def lathe_ring(s, at, r, wide, color, sides=9):
    """Band round a log that lies along X."""
    q = lathe(Shape(), (0, 0, 0), [(r, -wide / 2), (r * 1.15, -wide * 0.35), (r * 1.15, wide * 0.35), (r, wide / 2)], color, sides)
    return lay(s, q, at, 0, 0, 90)


def jotun(kit):
    """The giant, facing +Z. Head, axe and the hand that strikes are apart so they can move."""
    rock = (0x686E82, 0x858BA0, 0x474D60)
    s, rng = Piece(), np.random.default_rng(2)
    for at, size, n, seed in (((0, 2, -1), (54, 22, 30), 34, 1), ((0, 17, -2), (47, 30, 25), 34, 2), ((-10.5, 23, 5), (20, 16, 17), 24, 3), ((10.5, 23, 5), (20, 16, 17), 24, 4),
                              ((-7, 10, 8), (13, 9, 11), 18, 5), ((7, 10, 8), (13, 9, 11), 18, 6), ((0, 34, 0), (19, 12, 17), 20, 7)):
        boulder(s, at, size, *rock, n, seed, 3.6)
    for e in (-1, 1):  # straps across the chest
        pipe(s, [(e * 21, 30, 7), (e * 11, 25, 14), (0, 18, 16), (-e * 11, 9, 15.5), (-e * 18, 2, 14)], [1.7] * 5, shade(LOG, 0.92 + 0.1 * (e > 0)), 5, 0.6)
    r = lathe(Shape(), (0, 0, 0), [(4.6, 0), (4.8, 1.2), (3.7, 2), (3.4, 1.4), (0.4, 2.4)], lambda i, k: (OCHRE, OCHRE, IRON, shade(RED, 0.85 + 0.1 * (k % 2)))[i], 14)
    lay(s, r, (0, 17.5, 15.2), 0, 90)
    for k in range(22):  # fur over the shoulders
        a = 2 * math.pi * k / 22
        u, v = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        c, long = np.array((math.sin(a) * 13, 34 + 1.2 * (k % 2), math.cos(a) * 9.5)), rng.uniform(9, 13)
        s.hull([c + v * 2.9, c - v * 2.9, c - u * 3 + (0, 2.6, 0), c + u * 5 + v * 2.6 + (0, -2.6, 0), c + u * 5 - v * 2.6 + (0, -2.6, 0), c + u * 3.6 + (0, 1.6, 0), c + u * 7.5 + v * rng.uniform(-1, 1) + (0, -long, 0)],
               shade(FUR, rng.choice([0.62, 0.72, 0.82])))
    for e in (-1, 1):  # shoulder plates in three laps, horned
        tip = math.radians(30)
        for j, (r0, h) in enumerate(((13.6, 5.5), (12.2, 6.2), (10.8, 8))):  # one axis, each lap clear of the next
            q = lathe(Shape(), (0, 0, 0), [(r0 - 0.9, 0), (r0, 0.2), (r0, 1.5), (r0 * 0.9, h * 0.55), (r0 * 0.6, h * 0.9), (0.6, h * 1.05)], lambda i, k, j=j: OCHRE if i == 1 else shade(IRON, (0.9, 1, 1.12, 1.24, 1.34)[i] * (0.95 + 0.07 * ((k + j) % 2))), 12)
            lay(s, q, (e * (24 + math.sin(tip) * (j * 3.6 - 3.6)), 29.5 + math.cos(tip) * (j * 3.6 - 3.6), 0), 0, 0, -e * 30)
        for z, long in ((-5, 11), (3.6, 13)):
            pipe(s, [(e * 27, 35, z), (e * 31, 39.5, z * 1.15), (e * 32.6, 39 + long * 0.7, z * 1.2), (e * 31, 38 + long, z * 1.2)], [2.7, 2.1, 1.3, 0], shade(FUR, 0.86), 7)
    m = mound(8.5, 7.5, 2.4, 8, SNOW_DEEP)
    s.add(m, (-24.5, 39.2, -1.5)).add(m, (24, 39.4, -3), 70, 0.85)
    for k, (x, z, w) in enumerate(((-25, 12, 11), (24, 13, 9), (-29, -6, 13), (28, -9, 14), (-10, 17, 7), (12, 17.5, 6))):  # broken ground he came up through
        boulder(s, (x, 0.2, z), (w * 1.3, w, w * 1.1), 0x5C6276, 0x787E94, 0x3E4456, 20, 40 + k, 3.0, 31 * k)
    for k, (x, z, h, r, lean) in enumerate(((-30, 5, 19, 4.0, -6), (-34, -2, 12, 3.2, -8), (32, -4, 22, 4.4, 5), (27, -13, 15, 3.6, 7), (-20, -14, 17, 4, -3))):
        crystal(s, (x, -4, z), (x + lean, h, z - 2), r, ICE[k % 3])
    s.part("AF_JOTUN_HEAD", (0, 36, 2)).part("AF_JOTUN_AXE", (38, 0, 19)).part("AF_JOTUN_ARM", (0, 0, 0))
    s.slot("SLAM", "hazard", (-29, 24, 4), (16, 12, 16), 0, None, "AF_JOTUN_HAND")
    make_later = s

    s = Piece()  # head; origin at the neck
    boulder(s, (0, 7.5, 0), (18, 19, 16), 0x4E5468, 0x5A6076, 0x3A4052, 30, 12, 3.4)
    for e in (-1, 1):
        boulder(s, (e * 5.6, 5.4, 6.6), (7, 5.6, 5.4), *rock, 18, 13 + e, 3.0)
        s.hull([(e * x, y, z) for x, y, z in ((1.6, 9.6, 8.2), (7.8, 11.4, 6.6), (1.6, 8.0, 8.6), (7.2, 9.4, 7.2), (1.6, 9.6, 7), (7.8, 11.4, 5), (1.6, 8, 7), (7.2, 9.4, 5))], DARK)
        s.hull([(e * x, y, z) for x, y, z in ((8.4, 12.4, 6.4), (11, 12.4, -3), (9.8, 12.4, 7), (12, 12.4, -3), (7.2, 0.6, 8.6), (9.6, -0.4, 1), (8.6, 0.6, 9), (10.8, -0.4, 1))], shade(IRON, 1.12))  # cheek guard
        s.hull([(e * x, y, z) for x, y, z in ((8.2, 5, 9.1), (9.4, 5, 5), (8.2, 6.4, 9), (9.4, 6.4, 5), (9.6, 5, 9), (11.4, 5, 5), (9.8, 6.4, 8.9), (11.6, 6.4, 5))], OCHRE)
        horn = [(e * 10, 17, -1), (e * 17, 18.2, -1), (e * 23.5, 22.5, 0), (e * 27, 30, 2), (e * 26.4, 39, 4.4), (e * 22, 46, 6)]
        pipe(s, horn, [4.0, 3.8, 3.3, 2.6, 1.6, 0], shade(FUR, 0.86), 9)
        for (p, q), r in zip(zip(horn, horn[1:]), (4.5, 4.0)):
            a, b = np.array(p, float), np.array(q, float)
            pipe(s, [a + (b - a) * 0.3, a + (b - a) * 0.62], [r, r * 0.97], OCHRE if r > 4.2 else IRON, 9)
    lathe(s, (0, 11.6, -0.5), [(11, 0), (11.4, 0.4), (11.2, 3), (10, 7.4), (7.2, 11.4), (3, 14), (0.4, 15)], lambda i, k: shade(IRON, (0.95, 1.05, 1.15, 1.25, 1.35, 1.4)[i] * (0.94 + 0.09 * (k % 2))), 14)
    lathe(s, (0, 11.2, -0.5), [(11.6, -0.4), (12.2, 0), (12.2, 2.4), (11.6, 2.8)], lambda i, k: shade(OCHRE, 0.9 + 0.06 * i), 14)
    for a in (0, 90, 180, 270):
        t = math.radians(a + 0.001)
        pipe(s, [(math.sin(t) * r, 11.6 + y, math.cos(t) * r - 0.5) for r, y in ((12, 1.4), (10.9, 7.4), (7.8, 12), (3.2, 14.9), (0.2, 16))], [1.0, 1.0, 0.95, 0.9, 0.7], OCHRE, 5)
    pipe(s, [(0, 26, -0.5), (0, 29, -0.7), (0, 34, -1.6)], [2.2, 1.5, 0], shade(IRON, 1.3), 6)
    s.hull([(x, y, z) for x, y, z in ((-1.7, 13.4, 11), (1.7, 13.4, 11), (-1.7, 13.4, 13), (1.7, 13.4, 13), (-1.3, 3.8, 9.4), (1.3, 3.8, 9.4), (-0.9, 3.2, 12.6), (0.9, 3.2, 12.6))], shade(IRON, 1.2))  # nose guard
    for k, (x, long, r) in enumerate(((0, 22, 2.9), (-3.6, 18.5, 2.5), (3.6, 19.5, 2.5), (-6.6, 13.5, 2.1), (6.6, 14.5, 2.1), (-1.9, 14, 2.3), (1.9, 15, 2.3), (-8.4, 8, 1.6), (8.4, 9, 1.6))):  # beard of ice
        crystal(s, (x * 0.8, 3.4 - abs(x) * 0.05, 7.6 - abs(x) * 0.18 + (1.4 if k in (5, 6) else 0)), (x * 1.12, 3 - long, 10.6 - abs(x) * 0.2 + (1.4 if k in (5, 6) else 0)), r, ICE[(k * 2) % 3])
    for e in (-1, 1):
        pipe(s, [(e * 0.4, 3.6, 10.6), (e * 4.4, 2.4, 11), (e * 8, 0, 9.4), (e * 10.4, -5.5, 8.4)], [1.5, 1.9, 1.5, 0], ICE[3], 6)
    lathe(s, (0, -9.4, 10.1), [(2.5, -1), (3, -0.5), (3, 0.5), (2.5, 1)], OCHRE, 8)
    s.part("AF_JOTUN_EYES_GLOW", (0, 0, 0))
    eyes = Shape()
    for e in (-1, 1):
        eyes.hull([(e * x, y, z) for x, y, z in ((2.4, 8.5, 8.9), (6.6, 9.9, 7.9), (2.6, 9.5, 8.7), (6.9, 11.0, 7.4), (4.4, 8.6, 8.9), (4.4, 9.2, 7), (4.4, 10.3, 8.4))], COLD)
    kit.mesh("AF_JOTUN_EYES_GLOW", eyes, solid=False, anim="Pulse", effect="Glow")
    make(kit, "AF_JOTUN_HEAD", s, effect="Mist", emit=(0, 3, 12), pivot=(0, 0, 0))
    want(kit, "AF_JOTUN_HEAD", axis=[0, 1, 0], seconds=9, swing=12)

    def limb(s, a, b, r0, r1, bands=3):
        a, b = np.array(a, float), np.array(b, float)
        pipe(s, [a, a + (b - a) * 0.5, b], [r0, (r0 + r1) / 2 * 1.06, r1], shade(IRON, 1.05), 9)
        for k in range(bands):
            t = 0.16 + 0.7 * k / max(bands - 1, 1)
            m, d, r = a + (b - a) * t, (b - a) / np.linalg.norm(b - a), r0 + (r1 - r0) * t
            pipe(s, [m - d * 0.9, m - d * 0.5, m + d * 0.5, m + d * 0.9], [r * 1.05, r * 1.16, r * 1.16, r * 1.05], OCHRE if k % 2 == 0 else shade(IRON, 1.35), 9)
    s = Shape()  # the arm that holds the axe
    boulder(s, (31, 19, 1.5), (15, 21, 15), *rock, 24, 21, 3.2)
    limb(s, (33.5, 13, 5), (37.6, 26, 16), 6.4, 4.8)
    for k in range(4):  # fist round the haft
        y = 24.6 + k * 2.6
        pipe(s, [(35.4, y, 15), (34.6, y + 0.1, 19.4), (36.8, y + 0.2, 22.6), (40.6, y + 0.2, 21.4), (41.4, y, 18.4)], [1.5, 1.6, 1.5, 1.4, 1.1], shade(rock[k % 2], 1.0), 6)
    boulder(s, (37.4, 28.6, 15.4), (8.6, 11, 6.6), *rock, 18, 23, 3)
    kit.mesh("AF_JOTUN_ARM", s)
    s = Piece()  # upper arm, forearm and open hand; origin at the shoulder
    boulder(s, (-2.6, -5.6, -1), (14, 20, 15), *rock, 24, 22, 3.2)
    limb(s, (-3, -10, 2), (7, -13.6, 20.5), 6.4, 4.8)
    boulder(s, (9, -15.6, 24.4), (13, 7, 9.6), *rock, 20, 25, 3)
    for k, x in enumerate((4.4, 7.4, 10.4, 13.3)):
        c = np.array((x, -14.8, 27.5))
        pipe(s, [c, c + (0.1 * (x - 9), 1.2, 3), c + (0.2 * (x - 9), 0, 6.2), c + (0.25 * (x - 9), -4.6, 8.0)], [1.75, 1.85, 1.6, 1.0], shade(rock[k % 2], 1.02), 6)
    pipe(s, [(13.6, -15.4, 23), (17.2, -14.6, 25), (19, -16.6, 28)], [1.9, 1.8, 1.1], rock[0], 6)
    kit.mesh("AF_JOTUN_HAND", s, pivot=(0, 0, 0))
    want(kit, "AF_JOTUN_HAND", axis=[1, 0, 0], seconds=5, swing=35)
    s = Piece()  # the axe; origin where the haft meets the ground
    top = np.array((9, 74, -3))
    pipe(s, [(-0.6, -5, 0.2), top * 0.5, top * 1.12], [2.1, 1.9, 1.9], shade(LOG, 0.95), 9)
    for t, tone in ((0.1, IRON), (0.2, OCHRE), (0.52, IRON), (0.62, OCHRE), (0.7, IRON), (1.09, OCHRE)):
        pipe(s, [top * (t - 0.012), top * (t + 0.012)], [2.6, 2.6], tone, 9)
    r = Shape()  # head: a great bearded blade outward, a beak inward
    edge = [(20, 13), (22.5, 6), (22, -2), (18.5, -10), (13, -16)]
    inner = [(3, 6), (3, 3), (3, 0), (4, -3), (6.5, -7)]
    for (a, b), (c, d) in zip(zip(edge, edge[1:]), zip(inner, inner[1:])):
        mid = lambda p, q: (p[0] + (q[0] - p[0]) * 0.8, p[1] + (q[1] - p[1]) * 0.8)  # noqa: E731
        m0, m1 = mid(c, a), mid(d, b)
        r.hull([(x, y, z) for (x, y), w in ((c, 1.5), (d, 1.5), (m0, 0.8), (m1, 0.8)) for z in (-w, w)], shade(IRON, 1.12))
        r.hull([(x, y, z) for (x, y), w in ((m0, 0.8), (m1, 0.8), (a, 0.08), (b, 0.08)) for z in (-w, w)], 0x8693AE)
    r.box((0, 1.5, 0), (7, 12, 5.4), shade(IRON, 0.95), top=0.86).box((0, 1.5, 0), (7.6, 2.2, 6), OCHRE)
    r.hull([(-3, 5.4, 1.6), (-3, 5.4, -1.6), (-3, -2.4, 1.6), (-3, -2.4, -1.6), (-9, 1.6, 0.9), (-9, 1.6, -0.9), (-15, -4.5, 0)], shade(IRON, 1.3))
    r.hull([(-2, 7, 1.4), (2, 7, 1.4), (-2, 7, -1.4), (2, 7, -1.4), (0, 20, 0)], shade(IRON, 1.3))
    lay(s, r, tuple(top * 0.97), 0, 0, -7)
    s.part("AF_AXE_CLOTH", tuple(top * 0.8 + np.array((-3.0, 0, 2.6))))
    kit.mesh("AF_AXE_CLOTH", cloth(6, 19, RED, 1.1, 3.4, 5, 9, 0.25, shade(RED, 0.75)), solid=False, anim="Sway", pivot=(3, 0, 0))
    want(kit, "AF_AXE_CLOTH", axis=[1, 0, 0], seconds=4, swing=10)
    make(kit, "AF_JOTUN_AXE", s)
    make(kit, "AF_JOTUN", make_later)


def ring(kit, spot):
    X, Z, Y = spot["x"], spot["z"], spot["level"] + 0.7
    kit.mesh("AF_RING_RIM", rim())
    kit.mesh("AF_GATE_BARS", gate_bars())
    want(kit, "AF_GATE_BARS", axis=[0, 1, 0], seconds=2, slide=-11)
    make(kit, "AF_GATE", gate())
    jotun(kit)
    s = ring_floor()
    s.part("AF_JOTUN", (0, 0, 58), 180)
    for a in (-SPAN / 2, SPAN / 2, (GATES[0] + GATES[1]) / 2, 180, (GATES[2] + GATES[3]) / 2):
        s.part("AF_RING_RIM", (0, 0, 0), a)
    for k, a in enumerate(GATES):
        s.part("AF_GATE", tuple(turn((0, 0, 37.4), a)), a)
        for e in (-1, 1):
            if (k, e) not in ((0, -1), (3, 1)):
                s.part("AF_BRAZIER", tuple(turn((e * 12.4, 0, 46), a)), a)
        s.part("AF_BANNER_POLE", tuple(turn((13.4 if k % 2 else -13.4, 0, 42.6 if k in (1, 2) else 51), a)), a)
    s.part("AF_BRAZIER", (-9, 0.9, 31.6), 20).part("AF_BRAZIER", (9, 0.9, 31.6), 70).part("AF_PEDESTAL", (0, 1.4, 31))
    s.part("AF_COVER_ICE", (-17, 0.9, 9), 28).part("AF_COVER_STAKES", (15.5, 0.9, 14), -38).part("AF_COVER_COLUMN", (12, 0.9, -15.5), 32).part("AF_COVER_STAKES", (-13, 0.9, -17), -30)
    for x, z in ((0, 18), (-22, -4), (22, -2)):
        s.part("AF_GRATE", (x, 0.75, z), x)
    make(kit, "AF_RING_FLOOR", s, seat="free")
    kit.place("AF_RING_FLOOR", X, Z, y=Y)
    for k, (a, r, mesh) in enumerate(((180, 47, "AF_MOUND_3"), (103, 47, "AF_MOUND_1"), (98, 53, "AF_ROCKS"), (258, 47, "AF_MOUND_2"), (252, 55, "AF_ROCKS"), (20, 72, "AF_ROCKS"), (338, 71, "AF_MOUND_3"), (188, 53, "AF_ROCKS"),
                                       (118, 46, "AF_MOUND_2"), (241, 47, "AF_MOUND_1"), (38, 60, "AF_MOUND_1"), (322, 59, "AF_MOUND_2"))):
        p = turn((0, 0, r), a)
        kit.place(mesh, X + p[0], Z + p[2], a + 40 * k, sink=0.2)
    d = lambda x, y, z: (X + x, Y + y, Z + z)  # noqa: E731
    kit.view("ring_far", d(70, 34, -250), d(0, 26, 20))
    kit.view("ring_gate", d(40, 6, -66), d(-4, 22, 30))
    kit.view("ring_in", d(3, 6.5, -31), d(2, 22, 50))
    kit.view("ring_above", d(-60, 85, -80), d(0, 8, 10))
    kit.view("ring_giant", d(-20, 28, 10), d(4, 42, 50))
    kit.view("ring_back", d(4, 7, 26), d(2, 6, -30))


# ---------------------------------------------------------------- the climb
KEYS = (-6, 6, 20, 34, 48, 60, 70, 78)


def beam_(y):
    return float(np.interp(y, KEYS, (10.5, 12.2, 13.2, 13, 11.6, 8.8, 5.6, 2.2)))


def depth_(y):
    return float(np.interp(y, KEYS, (9, 10, 10.6, 10.6, 9.6, 7.8, 5.4, 3)))


def lean(p):
    """The ship leans aside and back; every height keeps its level."""
    return np.array((p[0] + 0.1 * p[1], p[1], p[2] - 0.13 * p[1]))


def hull_at(y, side, t, out=0.0):
    """A point on the planking: t runs from the gunwale (0) to the keel (1)."""
    a = math.radians(90 * t)
    return lean((side * (beam_(y) * math.cos(a) ** 0.75 + out * math.cos(a)), y, -depth_(y) * math.sin(a) ** 1.1 - out * math.sin(a)))


def ship():
    """The dragon ship on its stern, deck towards +Z."""
    s, rng = Piece(), np.random.default_rng(6)
    rows, n = np.linspace(-6, 78, 13), 6
    gaps = {(1, 2): (7, 8), (-1, 1): (3, 4), (1, 4): (2, 3), (-1, 3): (8, 9)}  # stove-in planks: side, strake -> rows left out
    for side in (-1, 1):
        for k in range(n):
            t0, t1, tone = k / n, min((k + 1.12) / n, 1), (shade(RED, 0.95), LOG, shade(LOG, 1.12), shade(LOG, 0.92), shade(LOG, 1.08), LOG)[k]
            miss = gaps.get((side, k))
            for part in ((rows,) if not miss else (rows[:miss[0]], rows[miss[1]:])):
                rings = []
                for j, y in enumerate(part):
                    e = rng.uniform(-1.6, 1.6) if miss and j in (0, len(part) - 1) and 0 < y < 77 else 0
                    rings.append([hull_at(y + e + d, side, t, o) for t, o, d in ((t0, 1.05, 0), (t1, 0.55, e), (t1, 0.0, e), (t0, 0.45, 0))])
                loft(s, rings, lambda i, q, tone=tone, k=k: shade(tone, (1, 0.85, 0.8, 1.25)[q] * (0.95 + 0.07 * ((i + k) % 3))))
        pipe(s, [hull_at(y, side, 0, 0.6) + (0, 0, 0.5) for y in rows], [1.15] * len(rows), TRIM, 6)
        for y in range(5, 76, 14):
            p = hull_at(y, side, 0, 0.6) + (0, 0, 0.5)
            s.box(p, (3, 1.4, 3), IRON)
    pipe(s, [hull_at(y, 1, 1, 1.1) for y in rows], [1.5] * len(rows), shade(TRIM, 0.9), 6)
    for y in np.arange(3, 74, 6.4):  # ribs
        pipe(s, [hull_at(y, e, t, -0.5) for e, t in ((-1, 0), (-1, 0.3), (-1, 0.65), (-1, 0.95), (1, 0.65), (1, 0.3), (1, 0))], [0.75] * 7, shade(TRIM, 0.86), 4)
    for y, side, share in LEDGES:
        if share:
            bench(s, y, side, share)
    # Mast, yard and the spars the swings hang from.
    m = lean((0, 40, 0))
    pipe(s, [m + (0, 0, -9), m + (0, 0, 14), m + (0, 0.4, 37)], [1.9, 1.75, 1.4], LOG, 9)
    for z in (4, 12, 20, 30):
        lay(s, lathe(Shape(), (0, 0, 0), [(1.8, -0.7), (2.15, -0.5), (2.15, 0.5), (1.8, 0.7)], OCHRE if z in (4, 20) else IRON, 9), m + (0, 0.15, z), 0, 90)
    pipe(s, [m + (-23, 1.6, 26), m + (0, 2.6, 26), m + (23, 1.6, 26)], [0.8, 1.3, 0.8], TRIM, 8)
    for e in (-1, 1):
        stake(s, m + (e * 22, 1.7, 26), m + (e * 28, 1.4, 26), 0.9, TRIM, 0.6)
        top = lean((e * 8, 77, 0))
        timber(s, top + (0, 0, -7), top + (0, 1.5, 27), 2.0, shade(TRIM, 1.05))
        s.beam(lean((e * 6.4, 65, -1)), top + (0, 0.4, 11), 1.1, TRIM)
        lay(s, lathe(Shape(), (0, 0, 0), [(1.1, -0.6), (1.4, -0.4), (1.4, 0.4), (1.1, 0.6)], OCHRE), top + (0, 1.0, 19), 0, 90)
    lathe(s, m + (0, -0.9, 36), [(0.4, -2.6), (3.6, 0), (4.6, 0.6), (4.8, 1.8)], lambda i, k: (IRON, shade(TRIM, 0.85 + 0.1 * (k % 2)), OCHRE)[i], 12)  # top basket
    s.part("AF_LAUNCH_DRUM", tuple(m + (0, 0.9, 36))).slot("LAUNCH", "launch", tuple(m + (0, 2.0, 36)), (7, 1, 7))
    s.part("AF_SAIL", tuple(m + (0, 0.9, 26.2)))
    for k, (x, z, y) in enumerate(((8, 23, 54), (-8, 14, 59))):
        top = lean((x, 77, 0)) + (0, 0.9, z)
        s.slot(f"SWING_{k + 1}", "trigger", tuple(top), (8, 24, 7), 0, None, ("AF_SWING_LONG", "AF_SWING_SHORT")[k])
    s.slot("ANCHOR", "hazard", tuple(m + (0, -1.6, 7.5)), (8, 16, 3), 0, None, "AF_ANCHOR")
    s.slot("LOOSE_PLANK_1", "trigger", tuple(lean((6.4, 21.6, -3.2))), (11, 1, 8), 0, None, "AF_LOOSE_BENCH").slot("LOOSE_PLANK_2", "trigger", tuple(lean((-3.4, 61.6, -1.5))), (11, 1, 8), 0, None, "AF_LOOSE_BENCH")
    s.slot("ICICLES", "hazard", tuple(lean((0, 48.6, -3))), (16, 6, 6), 0, None, "AF_FALLING_ICE")
    # The lookout under the dragon's chin.
    for k in range(5):
        s.box(lean((0, 72.5, 0)) + (-10.8 + 2.4 * k, 0, 1), (2.3, 0.9 + 0.12 * (k % 2), 15 + 0.8 * (k % 3)), shade(TRIM, 0.92 + 0.07 * (k % 3)))
    for z in (-5, 6.5):
        timber(s, lean((0, 71.6, 0)) + (-12.6, 0, z), lean((0, 71.6, 0)) + (3, 0, z), 1.3, LOG)
    for x in (-11,):
        s.beam(lean((0, 71.4, 0)) + (x, 0, 6), lean((-6, 60, -1)), 1.2, LOG)
        for z in (-5, 7.6):
            stake(s, lean((0, 71, 0)) + (x, 0, z), lean((0, 71, 0)) + (x * 1.12, 6.6, z * 1.05), 0.6, LOG)
        s.beam(lean((0, 75.4, 0)) + (x * 1.04, 0, -5), lean((0, 75.4, 0)) + (x * 1.04, 0, 7.6), 0.55, HEMP, 5)
    s.part("AF_PEDESTAL", tuple(lean((0, 73.0, 0)) + (-6, 0, 2.6)), 0, 0.8)
    s.part("AF_PROW", tuple(lean((0, 76, 0)) + (0, 0, -3))).part("AF_SHIP_SIDES", (0, 0, 0)).part("AF_ICE_FANG", (0, 0, 0))
    return s


# Top of each bench, the side it is on and how much of the beam it takes: 0 is a loose one, 2 the whole width.
LEDGES = ((6, -1, 1), (11.5, 1, 1), (17, -1, 1), (22.5, 1, 0), (28, -1, 1), (33.5, 1, 1), (39, 0, 2), (62.5, -1, 0), (67.5, 1, 1))


def bench(s, y, side, share):
    b, d, rng = beam_(y), depth_(y), np.random.default_rng(int(y * 2))
    x0, x1 = (-b, b) if share == 2 else sorted((side * b, side * b * 0.06))
    for k in range(3):  # boards run across the ship
        z, w = 1.6 - 2.9 * k, rng.uniform(-0.7, 0.5)
        q = min(1, math.sqrt(max(0.05, 1 - (max(-z, 0) / d) ** 2)))
        s.hull([lean((x + (w if abs(x) < 2 else 0), y + v, 0)) + (0, 0, z + u) for x in (max(x0, -b * q), min(x1, b * q)) for v in (-1.0, 0.05 * k) for u in (-1.38, 1.38)], shade(TRIM, (1.1, 0.96, 1.04)[k]))
    for x in np.linspace(x0 * 0.8 + x1 * 0.2, x0 * 0.2 + x1 * 0.8, 3 if share == 2 else 2):
        s.beam(lean((x, y - 1.3, 0)) + (0, 0, 2.6), lean((x, y - 1.3, 0)) + (0, 0, -6), 0.9, LOG)
        s.box(lean((x, y - 0.5, 0)) + (0, 0, 3.1), (1.2, 1.5, 0.4), IRON)


def ship_sides():
    """Shields along both gunwales, and oars frozen in their ports: another way up."""
    s = Shape()
    for side in (-1, 1):
        for k in range(8):
            y = 11 + 6.6 * k
            r = Shape()
            tone = (RED, OCHRE, 0x3E5F8A, shade(LOG, 1.3))[(k + (side > 0) * 2) % 4]
            lathe(r, (0, 0, 0), [(3.1, 0), (3.2, 0.2), (3.1, 0.7), (2.7, 0.9), (1.1, 1.25), (0.95, 1.9), (0.3, 2.2)], lambda i, j, tone=tone, k=k: IRON if i in (0, 1, 2, 4, 5) else shade(tone, (1, 0.72)[(j // 3 + k) % 2]), 12)
            lay(s, r, hull_at(y, side, 0.02, 1.0) + (side * 0.6, 0, 0.4), side * 62, 90)
        for k in range(5):
            y, long = 14.6 + 6.6 * k, (17, 11, 19, 12, 16)[(k + (side > 0)) % 5]
            a = hull_at(y, side, 0.14, -2)
            b = a + (side * (long + 2), -0.6, 1.5)
            pipe(s, [a, (a + b) / 2, b], [0.75, 0.7, 0.65], shade(TRIM, 1.05), 6)
            s.hull([b + (side * x, v, z) for x, z in ((-1, -1.1), (-1, 1.1), (1.6, -2.4), (1.6, 2.4), (7, -2.1), (7, 2.1)) for v in (-0.3, 0.45)], shade(TRIM, 1.18))
            s.box(b + (side * 1.4, 0.1, 0), (0.8, 1.3, 5), IRON)
            s.hull([b + (side * x, v, z) for x, z in ((3.2, -2), (6.7, -1.7), (6.7, 1.3), (3.4, 1.8)) for v in (0.3, 1.1)], SNOW_LOW)
    return s


def ice_fang():
    """The block of glacier that grips the stern: great cut faces, steps at the front."""
    s = Shape()
    for k, (x, y, z, w, h, d, yaw) in enumerate(((0, 2, -13, 34, 26, 22, 8), (-15, 1, -4, 17, 17, 20, -14), (16, 0, -5, 18, 21, 19, 20), (-22, -1, 6, 13, 11, 13, 30), (21, -1, 7, 11, 10, 12, -20), (0, -2, 0, 22, 13, 16, 0))):
        boulder(s, (x, y, z), (w, h, d), ICE[1], ICE[2], ICE[3], 20, 60 + k, 4.2, yaw)
    for k, (x, z, h, r, dx, dz) in enumerate(((-15, -13, 41, 6.4, -9, -4), (15, -15, 34, 6, 10, -5), (1, -20, 30, 6.6, -2, -7), (-25, -3, 24, 4.6, -9, 2), (26, -4, 27, 4.8, 9, 1), (-19, 9, 13, 3, -5, 4), (24, 11, 12, 2.8, 4, 4))):
        crystal(s, (x, -5, z), (x + dx, h, z + dz), r, ICE[k % 3])
    for k, (x, y, z, w, d) in enumerate(((-3, 2.4, 11.5, 11, 7), (-9.5, 0.9, 16, 9, 6), (12, 4.4, 9.5, 8, 7))):  # steps: tops at 2.4, 0.9 and 4.4
        hewn(s, (x, y - 2.5, z), (w, 5, d), ICE[(k + 2) % 3], (5, -8, 14)[k], 0.7)
    for k, (x, y, z, w, h) in enumerate(((0, 52, -5, 21, 11), (5, 57, -4.4, 10, 6), (-5, 48.6, -4, 11, 6))):  # and the plug higher up
        boulder(s, lean((x, y, z + 1)), (w, h, 12), ICE[1], ICE[2], ICE[3], 20, 80 + k, 3.6, 0)
    return s


def prow():
    """Neck and dragon's head. Origin at the foot of the neck, facing +Z."""
    s = Piece()
    neck = [(0, -9, -0.6), (0, 0, -1.6), (0, 8, -3.4), (0, 15.5, -1.6), (0, 20.5, 4), (0, 22.4, 9)]
    pipe(s, neck, [1.9, 3.1, 3.4, 3.3, 3.2, 3.0], shade(LOG, 1.1), 8)
    for k, (a, b) in enumerate(zip(neck[1:], neck[2:])):
        a, b = np.array(a, float), np.array(b, float)
        for t in (0.3, 0.75):
            m, d = a + (b - a) * t, (b - a) / np.linalg.norm(b - a)
            pipe(s, [m - d * 0.6, m + d * 0.6], [3.85, 3.85], (OCHRE, IRON, RED)[(k * 2 + (t > 0.5)) % 3], 8)
        back = np.cross(d, (1, 0, 0)) * -1
        for t in (0.1, 0.6):  # mane of curled boards
            m = a + (b - a) * t
            pipe(s, [m - back * -2.6, m + back * 5.2 - d * 1, m + back * 7.4 - d * 3.6, m + back * 6.6 - d * 6], [1.5, 1.2, 0.8, 0], (TRIM, shade(RED, 0.95))[t > 0.5], 5)
    r = Shape()  # head, along +Z from its own origin
    r.hull([(e * x, y, z) for e in (-1, 1) for x, y, z in ((3.0, -2.2, -2), (3.5, 2.4, -2), (4.3, 0.2, 3), (3.8, -2, 4.4), (3.0, 4.6, 2.4), (2.6, 3.6, 7), (3.0, -1.4, 7))], shade(LOG, 1.25))
    r.hull([(e * x, y, z) for e in (-1, 1) for x, y, z in ((2.9, -1.3, 6.4), (2.5, 3.4, 6.4), (2.5, -0.9, 16), (1.7, 1.9, 15.4), (2.0, 2.6, 17.4), (1.8, -1.4, 18.6), (0.9, 3.4, 17))], shade(LOG, 1.15))
    r.hull([(e * x, y, z) for e in (-1, 1) for x, y, z in ((2.7, -4.2, 3), (2.7, -2.6, 3), (2.0, -7.2, 14), (2.0, -5.6, 13.6), (1.1, -7, 17), (1.1, -5, 17.4))], shade(TRIM, 0.95))
    for e in (-1, 1):
        for k, (y, z, long) in enumerate(((-1.2, 8.4, 2.2), (-1.2, 11, 2.0), (-1.2, 13.6, 2.4), (-1.4, 16.6, 3.8))):
            r.hull([(e * 2.2 + a, y, z + b) for a, b in ((-0.55, -0.6), (0.55, -0.6), (0, 0.7))] + [(e * 2.3, y - long, z - 0.3)], 0xB59F74)
            if k:
                r.hull([(e * 1.6 + a, -5.6 - 0.12 * k, z - 1 + b) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0, 0.6))] + [(e * 1.7, -3.7, z - 1.2)], 0xB59F74)
        r.hull([(e * x, y, z) for x, y, z in ((2.4, 4.2, 7.6), (4.4, 3.0, 6.4), (4.8, 4.4, 1), (2.6, 5.9, 1.4), (3.2, 2.7, 7.2))], OCHRE)  # brow
        pipe(r, [(e * 3.2, 4, 0.6), (e * 5.4, 6.4, -2.6), (e * 6.4, 10, -6.4), (e * 5.4, 13.6, -11)], [1.7, 1.5, 1.0, 0], shade(FUR, 0.92), 6)  # horn
        pipe(r, [(e * 3.8, 0.8, 0), (e * 6.6, 1.6, -2.6), (e * 7.6, 1.2, -6.6)], [1.2, 1.0, 0], shade(RED, 0.95), 5)  # ear
        pipe(r, [(e * 1.7, 2.4, 16.4), (e * 2.7, 4.4, 17), (e * 2.4, 5.4, 15)], [0.9, 0.7, 0], OCHRE, 5)  # nostril curl
    r.box((0, -5.3, 2.2), (4.6, 4, 4), DARK)
    lay(s, r, (0, 23.4, 9.4), 0, 14)
    s.part("AF_PROW_EYES_GLOW", (0, 23.4, 9.4)).part("AF_PROW_LAMP", (0, 14.6, 20.6))
    chain(s, (0, 17.2, 20.4), (0, 14.4, 20.6), 0.8)
    return s


def climb_parts(kit):
    s = Shape()
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y, z in ((3.7, 1.6, 5.8), (4.3, 3.2, 3.4), (3.9, 2.9, 6), (4.7, 2.0, 4.4), (4.4, 1.4, 4.6), (3.3, 2, 4.6))], 0xFFA03C)
    kit.mesh("AF_PROW_EYES_GLOW", lay(Shape(), s, (0, 0, 0), 0, 14), solid=False, anim="Pulse", effect="Glow")
    s = Piece()  # the lamp in the dragon's teeth, seen from the whole valley; hung from its origin
    lathe(s, (0, 0, 0), [(3.6, -2.6), (3.8, -2.2), (1.7, -0.8), (0.5, 0.2)], lambda i, k: OCHRE if i == 0 else shade(IRON, 1 + 0.12 * (k % 2)), 8)
    lathe(s, (0, -8.2, 0), [(0.3, -2.4), (1.6, -0.8), (3.4, 0), (3.4, 0.6), (2.4, 0.8)], lambda i, k: OCHRE if i == 2 else shade(IRON, 1 + 0.12 * (k % 2)), 8)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        s.beam((math.sin(a) * 2.9, -8, math.cos(a) * 2.9), (math.sin(a) * 3.1, -2.4, math.cos(a) * 3.1), 0.5, IRON)
    kit.mesh("AF_PROW_FIRE_GLOW", lathe(Shape(), (0, -7.6, 0), [(1.3, 0), (2.2, 1.2), (1.9, 3), (0.9, 4.4), (0, 5.4)], lambda i, k: (0xF08A30, 0xF7A640, FIRE, FIRE)[i], 8), solid=False, anim="Flicker", effect="Lamp")
    s.part("AF_PROW_FIRE_GLOW", (0, 0, 0))
    make(kit, "AF_PROW_LAMP", s, anim="Sway", pivot=(0, 0, 0))
    want(kit, "AF_PROW_LAMP", axis=[0, 0, 1], seconds=5, swing=6)
    make(kit, "AF_PROW", prow())
    kit.mesh("AF_SHIP_SIDES", ship_sides())
    kit.mesh("AF_ICE_FANG", ice_fang())

    s = Shape()  # torn half sail, hung from the yard
    lathe_ring(s, (10.5, -0.3, 0), 1.7, 17, shade(0x8F6A58, 0.95), 8)
    for x in (4, 8, 12, 17):
        lathe_ring(s, (x, -0.3, 0), 2.0, 0.7, HEMP, 8)
    for k in range(5):
        c = cloth(3.8, (10, 14, 9, 13, 8)[k], (shade(RED, 0.95), 0x9C8468)[k % 2], 1.6, 3.2, 2, 9, 0.22, None, None, 0.35 * k)
        s.add(c, (-19.2 + 3.72 * k, 0, 0))
    kit.mesh("AF_SAIL", s, solid=False, anim="Sway", pivot=(0, 0, 0))
    want(kit, "AF_SAIL", axis=[1, 0, 0], seconds=5, swing=9)
    for name, drop, seed in (("AF_SWING_LONG", 23.8, 1), ("AF_SWING_SHORT", 18.8, 2)):  # raft of logs on four chains
        s = Shape()
        for k in range(5):
            timber(s, (-4 - 0.3 * (k % 2), -drop - 0.8, -2.9 + 1.45 * k), (4 + 0.4 * (k % 3), -drop - 0.8, -2.9 + 1.45 * k), 1.55, shade(TRIM, 0.92 + 0.08 * (k % 3)), sides=7)
        for x in (-3, 3):
            s.box((x, -drop - 0.1, 0), (0.9, 0.5, 7.4), IRON)
            for z in (-3.2, 3.2):
                s.beam((x, -drop, z), (x * 0.12, -5, z * 0.12), 0.4, shade(IRON, 1.2))
        chain(s, (0, -5.2, 0), (0, 0, 0), 1.1)
        kit.mesh(name, s, anim="Sway", pivot=(0, 0, 0))
        want(kit, name, axis=[0, 0, 1], seconds=5, swing=14)
    s = Shape()  # the ship's own anchor, swinging past the benches
    chain(s, (0, 0, 0), (0, -7, 0), 1.2)
    pipe(s, [(0, -6.6, 0), (0, -14.4, 0)], [0.75, 1.0], IRON, 6)
    pipe(s, [(-5.6, -9.6, 0), (-4.6, -13, 0), (0, -15.4, 0), (4.6, -13, 0), (5.6, -9.6, 0)], [0.3, 1.1, 1.4, 1.1, 0.3], shade(IRON, 1.15), 6)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y, z in ((5.7, -8.4, 0), (3.2, -11.2, 1.3), (3.2, -11.2, -1.3), (6.5, -11.8, 1.2), (6.5, -11.8, -1.2))], shade(IRON, 1.35))
    timber(s, (-3.4, -7.6, 0), (3.4, -7.6, 0), 1.1, TRIM)
    kit.mesh("AF_ANCHOR", s, anim="Sway", pivot=(0, 0, 0))
    want(kit, "AF_ANCHOR", axis=[0, 0, 1], seconds=3.2, swing=50)
    s = Shape()
    for k in range(3):
        s.hull([(x, y, 2.9 - 2.9 * k + z) for x in (-5.4 + 0.5 * (k % 2), 5.2 - 0.7 * (k % 2)) for y in (0, 0.9) for z in (-1.35, 1.35)], shade(TRIM, (1.2, 1.08, 1.16)[k]))
    for x in (-3.4, 3.2):
        s.beam((x, 0.95, 4.6), (x, 0.95, -4.4), 0.6, HEMP, 5).beam((x, -0.1, 4.4), (x, -0.1, -4.4), 0.7, HEMP, 5)
    s.hull([(1.2, 0.86, 4), (1.9, 0.86, 4), (0.4, 0.86, 0.5), (1.0, 0.86, 0.3), (1.5, 0.96, 3.9), (0.7, 0.96, 0.5)], DARK)
    kit.mesh("AF_LOOSE_BENCH", s, anim="Sway")
    want(kit, "AF_LOOSE_BENCH", axis=[0, 1, 0], seconds=1, slide=-30)
    s = Shape()
    for k, (x, z, h, r) in enumerate(((-6.6, 0, 2.4, 0.9), (-4.6, 1.4, 4, 1.2), (-2.2, -0.6, 3, 1.0), (0, 1.2, 4.4, 1.3), (2.4, 0, 3.2, 1.05), (4.6, 1.4, 3.9, 1.15), (6.8, 0.2, 2.4, 0.9))):
        crystal(s, (x, 1.8, z), (x * 1.02, -h, z), r, ICE[k % 3])
    kit.mesh("AF_FALLING_ICE", s, effect="Snow", emit=(0, 0, 0))
    want(kit, "AF_FALLING_ICE", axis=[0, 1, 0], seconds=1, slide=-10)

    s = Shape()  # capstan star, turning; its top is the walking face
    lathe(s, (0, 0, 0), [(2.4, -1.6), (2.8, -1.2), (2.8, 0.7), (2.3, 1.1), (0.8, 2.0)], lambda i, k: (IRON, shade(LOG, 1.1), OCHRE, IRON)[i], 12)
    for k in range(4):
        u = turn((0, 0, 1), 90 * k)
        v = turn((1, 0, 0), 90 * k)
        for e in (-1.05, 1.05):
            timber(s, u * 1.6 + v * e, u * 11.4 + v * e, 2.05, shade(TRIM, 0.95 + 0.09 * (e > 0)), sides=8)
        for d in (5, 9.6):
            s.box(u * d + (0, 0.1, 0), (4.7, 2.3, 0.9), IRON, yaw=90 * k)
    kit.mesh("AF_CAPSTAN", s, anim="Spin")
    want(kit, "AF_CAPSTAN", axis=[0, 1, 0], seconds=9)
    s = Piece()
    timber(s, (0, -4, 0), (0, 11.8, 0), 4.2, LOG, sides=10)
    for k in range(4):
        u = turn((0, 0, 1), 45 + 90 * k)
        s.beam(u * 5 + (0, -1.5, 0), u * 1.6 + (0, 7.6, 0), 1.3, TRIM)
        hewn(s, u * 4.9, (3, 2.6, 3), shade(STONE, 0.86), 45 + 90 * k, 0.5)
    for y in (3, 9.4):
        lathe(s, (0, y, 0), [(2.2, -0.7), (2.55, -0.5), (2.55, 0.5), (2.2, 0.7)], IRON, 10)
    s.slot("TURNING", "hazard", (0, 13.4, 0), (23, 3, 23), 0, None, "AF_CAPSTAN")
    make(kit, "AF_CAPSTAN_POST", s)


def climb(kit, spot):
    X, Z, Y, yaw = spot["x"], spot["z"], spot["level"] + 0.7, 135
    climb_parts(kit)
    s = ship()
    s.slot("START", "trigger", (-9, 1, 22), (8, 8, 5)).slot("SPAWN", "spawn", (-9, 0.3, 30), (6, 6, 6), 180)
    make(kit, "AF_SHIP", s, seat="free")
    kit.place("AF_SHIP", X, Z, yaw, y=Y)
    for mesh, x, z, a in (("AF_CAPSTAN_POST", 35, 17, 10), ("AF_ICE_STEPS", 24, 26, 0), ("AF_BRAZIER", -19, 25, 0), ("AF_BRAZIER", 3, 27, 40), ("AF_BANNER_POLE", -24, 21, 14), ("AF_BANNER_POLE", 13, 21, -16),
                          ("AF_DRIFT", -28, -12, -100), ("AF_DRIFT", 4, -32, 180), ("AF_DRIFT", 30, -14, 110), ("AF_MOUND_1", -30, 15, 20), ("AF_MOUND_2", 29, 6, 0), ("AF_MOUND_3", -20, -30, 40), ("AF_MOUND_1", 25, -28, 70),
                          ("AF_ROCKS", -38, 4, 0), ("AF_ROCKS", 38, -18, 130), ("AF_ROCKS", -8, -41, 70)):
        p = turn((x, 0, z), yaw)
        kit.place(mesh, X + p[0], Z + p[2], a + yaw, sink=0.1)

    def d(x, y, z):
        p = turn((x, 0, z), yaw)
        return X + p[0], Y + y, Z + p[2]
    kit.view("climb_far", d(90, 30, 270), d(0, 50, 0))
    kit.view("climb_front", d(-34, 22, 78), d(3, 50, 0))
    kit.view("climb_side", d(88, 40, 34), d(4, 50, 4))
    kit.view("climb_foot", d(-2, 5.5, 40), d(3, 24, 0))
    kit.view("climb_mast", d(4, 47, -2), d(4, 50, 34))
    kit.view("climb_top", d(-26, 82, 34), d(6, 78, -4))


# ---------------------------------------------------------------- the run
def deck(s, z0, y0, z1, y1, wide=13, posts=3, holes=(), seed=0):
    """Timber slide from (z0, y0) to (z1, y1) on braced trestles. holes (x, z, w, d) are slots cut through the boards."""
    rng, run = np.random.default_rng(seed + 100 + int(z0)), math.hypot(z1 - z0, y1 - y0)
    n, pitch = max(2, round(run / 2.5)), math.degrees(math.atan2(y1 - y0, z1 - z0))
    at = lambda t: (y0 + (y1 - y0) * t, z0 + (z1 - z0) * t)  # noqa: E731
    for k in range(n):
        y, z = at((k + 0.5) / n)
        a, b = -wide / 2 - rng.uniform(0, 0.8), wide / 2 + rng.uniform(0, 0.8)
        runs = [(a, b)]
        for hx, hz, hw, hd in holes:
            if abs(z - hz) < hd / 2:
                runs = [r for p, q in runs for r in ((p, min(q, hx - hw / 2)), (max(p, hx + hw / 2), q)) if r[1] - r[0] > 0.6]
        for p, q in runs:
            s.box(((p + q) / 2, y - 0.5, z), (q - p, 1.0 + 0.1 * (k % 2), run / n - 0.12), shade(TRIM, rng.uniform(0.88, 1.16)), pitch=-pitch)
    for x in (-1, 1):
        (ya, za), (yb, zb) = at(-0.02), at(1.02)
        timber(s, (x * wide * 0.42, ya - 1.6, za), (x * wide * 0.42, yb - 1.6, zb), 1.5, LOG)
        m = max(2, round(run / 5))
        for k in range(m):  # kerb logs, iron-shod
            (ya, za), (yb, zb) = at((k + 0.04) / m), at((k + 0.96) / m)
            timber(s, (x * (wide / 2 - 0.4), ya + 0.55, za), (x * (wide / 2 - 0.4), yb + 0.55, zb), 1.3 + 0.12 * (k % 2), shade(LOG, 1.05 + 0.1 * (k % 2)))
            y, z = at(k / m)
            if k:
                s.box((x * (wide / 2 - 0.4), y + 0.5, z), (1.7, 1.9, 0.7), IRON)
    for k in range(posts):
        y, z = at((k + 0.5) / posts)
        y -= 2.2
        if y < 1:
            continue
        for x in (-1, 1):
            timber(s, (x * (wide / 2 + 1.4 + y * 0.12), -3, z), (x * (wide / 2 - 1.2), y + 0.4, z), 1.7, LOG, sides=8)
        timber(s, (-wide / 2 - 1, y, z), (wide / 2 + 1, y, z), 1.5, shade(LOG, 1.15), sides=7)
        if y > 4:
            for x in (-1, 1):
                s.beam((x * (wide / 2 + 1), 0.4, z + x * 0.5), (-x * (wide / 2 - 1), y - 0.6, z + x * 0.5), 0.9, shade(TRIM, 0.9))
    return s


def disc_saw(r, teeth, thick=0.5):
    """Sawblade in the XY plane, middle at the origin."""
    s, pts, faces, cols = Shape(), [], [], []
    m = teeth * 2
    for z in (-thick / 2, thick / 2):
        for k in range(m):
            a, q = 2 * math.pi * (k + (0.55 if k % 2 else 0)) / m, r if k % 2 else r * 0.84
            pts.append((math.sin(a) * q, math.cos(a) * q, z * (0.4 if k % 2 else 1)))
        pts.append((0, 0, z))
    for k in range(m):
        a, b = k, (k + 1) % m
        faces += [(a, b, m), (b + m + 1, a + m + 1, 2 * m + 1), (a, a + m + 1, b + m + 1), (a, b + m + 1, b)]
        cols += [shade(0x67728A, 0.94 + 0.1 * (k // 2 % 2))] * 2 + [0x78839A] * 2
    solid(s, pts, faces, cols[0])
    s.colors = cols
    for q, t, tone in ((0.46, 1.5, IRON), (0.3, 2.0, shade(RED, 0.95)), (0.13, 2.8, OCHRE)):
        s.cylinder((0, 0, -thick * t), r * q, thick * t * 2, tone, 12, pitch=90)
    for k in range(6):
        a = math.pi * k / 3
        s.box((math.sin(a) * r * 0.38, math.cos(a) * r * 0.38, 0), (r * 0.07, r * 0.07, thick * 3.5), OCHRE)
    return s


def gantry(s, z, half, high, k=1.0):
    """Two raking frames and a ridge log across the course."""
    for x in (-1, 1):
        for e in (-1, 1):
            timber(s, (x * (half + 3), -4, z + e * 6.5 * k), (x * half, high, z + e * 0.8), 2.4 * k, LOG, sides=9)
        timber(s, (x * (half + 1.7), high * 0.42, z - 4.6 * k), (x * (half + 1.7), high * 0.42, z + 4.6 * k), 1.4 * k, TRIM)
        for y in (0.2, 0.62):
            for e in (-1, 1):
                p, q = np.array((x * (half + 3), -4, z + e * 6.5 * k)), np.array((x * half, high, z + e * 0.8))
                pipe(s, [p + (q - p) * (y - 0.012), p + (q - p) * (y + 0.012)], [1.5 * k] * 2, IRON, 9)
        crossed_z(s, x * (half + 0.2), high - 3, z, k)
    timber(s, (-half - 4, high, z), (half + 4, high, z), 2.8 * k, shade(LOG, 1.15), sides=10)
    for x in (-half * 0.55, half * 0.55):
        lathe_ring(s, (x, high, z), 1.42 * k, 1.1, OCHRE, 10)


def crossed_z(s, x, y, z, k):
    """Beasts' heads crossing over one end of a gantry."""
    for side in (1, -1):
        a, b = np.array((x + side * 0.55, y - 3, z - side * 2.6)), np.array((x + side * 0.55, y + 8, z + side * 4.6))
        s.beam(a, b, 1.3 * k, shade(TRIM, 1.0 + 0.08 * side))
        r = Shape()
        head(r, b, b - a, side, 1.2 * k)
        s.add(r)


def run_parts(kit):
    s = Shape()  # cut block in tongs, on a long chain
    hewn(s, (0, -22.6, 0), (8, 7.4, 8), ICE[0], 0, 1.0)
    for e in (-1, 1):
        pipe(s, [(e * 0.8, -14, 0), (e * 4.2, -16.4, 0), (e * 5.2, -19.6, 0), (e * 3.8, -22, 0)], [0.55, 0.65, 0.6, 0.25], IRON, 6)
        s.box((0, -22.6, e * 2.4), (8.3, 1.0, 0.9), IRON).box((0, -22.6, e * 2.4), (0.9, 7.8, 0.9), IRON)
        for x in (-1, 1):  # spikes on the striking sides
            pipe(s, [(x * 3.9, -22.6, e * 2.4), (x * 6.2, -22.6, e * 2.4)], [0.9, 0], shade(IRON, 1.3), 6)
    s.box((0, -13.9, 0), (2.6, 1.4, 1.4), OCHRE)
    chain(s, (0, -13.4, 0), (0, 0, 0), 1.3)
    kit.mesh("AF_SWING_BLOCK", s, anim="Sway", pivot=(0, 0, 0))
    want(kit, "AF_SWING_BLOCK", axis=[0, 0, 1], seconds=3.6, swing=48)
    s = Shape()  # spiked log, turning about its own length (Z)
    r = Shape()
    lathe(r, (0, 0, 0), [(0.7, -7.6), (0.7, -6), (1.8, -5.8), (1.9, 0), (1.8, 5.8), (0.7, 6), (0.7, 7.6)], lambda i, k: (IRON, IRON, LOG, shade(LOG, 1.12), IRON, IRON)[i], 10)
    lay(s, r, (0, 0, 0), 0, 90)
    for k in range(20):
        a, z = k * 1.9, -5.2 + k * 0.55
        pipe(s, [(math.sin(a) * 1.5, math.cos(a) * 1.5, z), (math.sin(a) * 3.3, math.cos(a) * 3.3, z)], [0.55, 0], shade(IRON, 1.35), 5)
    kit.mesh("AF_ROLLER", s, anim="Roll")
    want(kit, "AF_ROLLER", axis=[0, 0, 1], seconds=1.6)
    kit.mesh("AF_SAW", disc_saw(5.2, 14), anim="Roll")
    want(kit, "AF_SAW", axis=[0, 0, 1], seconds=0.9)
    s = disc_saw(8.6, 18, 0.9)
    kit.mesh("AF_GREAT_SAW", s, anim="Roll")
    want(kit, "AF_GREAT_SAW", axis=[0, 0, 1], seconds=7)
    s = Shape()  # floe that breaks away underfoot
    s.hull([(x, y, z) for q, y in ((0.86, -1.6), (1, -0.9), (1, -0.1), (0.9, 0)) for x, z in ((-3.6 * q, -1.6 * q), (-1.8 * q, -3.0 * q), (2.2 * q, -2.9 * q), (3.8 * q, -0.8 * q), (3.2 * q, 2.1 * q), (0.4 * q, 3.1 * q), (-3 * q, 2.0 * q))], ICE[2])
    s.colors = [shade(ICE[2], 1.12 if sum(s.verts[i][1] for i in f) / len(f) > -0.02 else 0.86) for f in s.faces]
    for a, b, c in (((-2.6, -1.2), (0.2, 0.3), 0.16), ((0.2, 0.3), (2.6, -0.4), 0.14), ((0.2, 0.3), (-0.2, 2.5), 0.13)):
        p, q = np.array((a[0], 0, a[1])), np.array((b[0], 0, b[1]))
        w = np.cross(q - p, (0, 1, 0)) / np.linalg.norm(q - p) * c
        s.hull([v + (0, h, 0) for v in (p + w, p - w, q + w, q - w) for h in (-0.1, 0.05)], ICE[3])
    kit.mesh("AF_FLOE", s, anim="Sway")
    want(kit, "AF_FLOE", axis=[0, 1, 0], seconds=1, slide=-14)
    s = Shape()
    for x in range(5):  # bar that drops to start the race
        stake(s, (-5 + 2.5 * x, 3.4, 0), (-5 + 2.5 * x, -2.6, 0), 0.6, shade(LOG, 1.1), 0.25)
    timber(s, (-6.6, 3.2, 0), (6.6, 3.2, 0), 1.3, shade(RED, 1.0), sides=7)
    kit.mesh("AF_START_BAR", s)
    want(kit, "AF_START_BAR", axis=[0, 1, 0], seconds=0.5, slide=8)
    s = Shape()  # cutters' horn, blown at the line; hung from its origin
    pipe(s, [(-5.4, -2.6, 0), (-3, -3.8, 0), (0.6, -3.7, 0), (4, -1.8, 0), (6.4, 1.6, 0)], [0.35, 0.7, 1.15, 1.7, 2.5], shade(FUR, 0.95), 9)
    for p, q, w in (((-3.4, -3.6, 0), (-2.6, -3.9, 0), 0.95), ((0.2, -3.74, 0), (1.2, -3.5, 0), 1.45), ((5.7, 0.7, 0), (6.5, 1.75, 0), 2.7)):
        pipe(s, [p, q], [w, w], OCHRE, 9)
    s.beam((-2.4, -3.2, 0), (0, 0, 0), 0.3, IRON).beam((3, -1.6, 0), (0, 0, 0), 0.3, IRON)
    kit.mesh("AF_HORN", s, anim="Sway", pivot=(0, 0, 0))
    s = Piece()  # sledge of cut ice
    for x in (-3, 3):
        pipe(s, [(x, 0.4, -7), (x, 0.2, 5), (x, 1.2, 8), (x, 3.4, 9.4), (x, 5, 8.6)], [0.5, 0.55, 0.5, 0.45, 0.3], shade(TRIM, 0.95), 6)
        for z in (-5, 0, 4.6):
            s.beam((x, 0.4, z), (x * 0.9, 2.2, z), 0.6, LOG)
    for k in range(6):
        s.box((0, 2.5, -6 + 2.3 * k), (7.6, 0.6, 2.1), shade(TRIM, 1 + 0.09 * (k % 2)))
    timber(s, (-3.4, 4.9, 8.5), (3.4, 4.9, 8.5), 0.7, LOG)
    kit.mesh("AF_ICE_LOAD", hewn(hewn(hewn(Shape(), (-1.8, 1.9, -2.4), (3.5, 3.8, 5), ICE[0], 3, 0.5), (1.9, 1.7, -2.2), (3.4, 3.4, 5.2), ICE[2], -3, 0.5), (0.1, 1.6, 2.9), (5.4, 3.2, 4.2), ICE[1], 5, 0.5))
    s.slot("LOAD", "goods", (0, 2.8, -0.6), (7, 5, 11), 0, None, "AF_ICE_LOAD")
    make(kit, "AF_SLEDGE", s)
    s = Shape()  # log pile
    for row, n in enumerate((4, 3, 2)):
        for k in range(n):
            timber(s, (-6 + 0.4 * ((k * 3 + row) % 3), 1.0 + row * 1.75, (k - (n - 1) / 2) * 2.1), (6 + 0.5 * ((k + row) % 3), 1.0 + row * 1.75, (k - (n - 1) / 2) * 2.1), 2.05, shade(LOG, 0.95 + 0.1 * ((k + row) % 3)), seed=k + row)
    for x in (-4, 4):
        for z in (-1, 1):
            stake(s, (x, -1.5, z * 4.3), (x, 5, z * 4.9), 0.5, TRIM)
    kit.mesh("AF_LOG_PILE", s)


def run(kit, spot):
    X, Z, Y, yaw = spot["x"], spot["z"], spot["level"] + 0.7, 315
    run_parts(kit)
    s = Piece()  # first half: start, ramp, swinging block, rollers
    for x in (-1, 1):
        hewn(s, (x * 9.4, 0.6, -64), (5.4, 5, 5.4), shade(STONE, 0.86), 0, 0.6)
        timber(s, (x * 9.2, 2, -64), (x * 10.4, 22, -64), 3.0, LOG, sides=10)
        for y in (6, 14):
            lathe(s, (x * (9.1 + 0.06 * y), y, -64), [(1.55, -0.6), (1.8, -0.4), (1.8, 0.4), (1.55, 0.6)], IRON, 10)
        pipe(s, [(x * 10.4, 21.5, -64), (x * 13, 23, -64), (x * 14.4, 27, -64), (x * 13.2, 31, -64)], [1.4, 1.2, 0.7, 0], shade(FUR, 0.92), 7)
    timber(s, (-13, 18, -64), (13, 18, -64), 2.3, shade(LOG, 1.15), sides=9)
    crossed(s, 17, 7, 10, 1.1, -62.6)
    s.part("AF_HORN", (0, 16.8, -65.6)).slot("START_BAR", "gate", (0, 3.4, -61), (13, 6, 2), 0, None, "AF_START_BAR")
    s.slot("START", "trigger", (0, 1, -68), (14, 8, 5)).slot("SPAWN", "spawn", (0, 0.5, -73), (10, 6, 5))
    deck(s, -60, -0.4, -44, 9, posts=3)
    deck(s, -44, 9, -28, 9, posts=2, seed=1)
    gantry(s, -36, 13.5, 35)
    s.slot("SWING_BLOCK", "hazard", (0, 33.8, -36), (30, 30, 9), 0, None, "AF_SWING_BLOCK")
    deck(s, -18, 9, 2, 9, posts=3, holes=((0, -12.8, 11.4, 4.6), (0, -3, 11.4, 4.6)), seed=2)
    for k, z in enumerate((-12.6, -2.7)):
        s.slot(f"ROLLER_{k + 1}", "hazard", (0, 8.8, z), (13, 7, 7), 90, None, "AF_ROLLER")
        for x in (-1, 1):
            s.box((x * 6.9, 9.2, z), (1.4, 3.0, 2.6), IRON, top=0.8)
    for z in (-23, 8.5, 16, 23.5):  # what waits in the gaps
        s.slot(f"TEETH_{int(z * 2)}", "hazard", (0 if z < 0 else (-1) ** int(z) * -6, 0, z), (9, 8, 9), 0, None, "AF_GRATE")
    make(kit, "AF_RUN_FIRST", s, seat="free")
    s = Piece()  # second half: floes, saws, launch, the horn arch
    for k, (x, y, z) in enumerate(((-3, 9.4, 8.5), (3, 11.2, 16), (-2.4, 13, 23.5))):
        r = Shape()
        for j, (q, h0, h1) in enumerate(((5.4, -4, y * 0.42), (4.2, y * 0.42, y - 1.7))):
            boulder(r, (0.3 * j, (h0 + h1) / 2, 0), (q * 1.15, h1 - h0 + 1.6, q), ICE[(k + j) % 2], ICE[2], ICE[3], 16, 90 + k * 3 + j, 4, 20 * j)
        s.add(r, (x, 0, z), 50 * k).slot(f"FLOE_{k + 1}", "trigger", (x, y, z), (7, 2, 6), 25 * k, None, "AF_FLOE")
    holes = ((-3.2, 34, 1.6, 10.6), (3.2, 38, 1.6, 10.6))
    deck(s, 29.5, 13, 47, 13, posts=2, holes=holes, seed=3)
    for k, (x, z, _, _) in enumerate(holes):
        s.slot(f"SAW_{k + 1}", "hazard", (x, 13.4, z), (1.5, 11, 11), 90, None, "AF_SAW")
        for e in (-1, 1):
            s.box((x + e * 1.2, 12.9, z), (0.5, 1.6, 11), IRON)
    s.part("AF_LAUNCH_DRUM", (0, 13.2, 44.2)).slot("LAUNCH", "launch", (0, 14.4, 44.2), (8, 1, 8))
    rng = np.random.default_rng(9)
    for row, (y0, y1, w, d) in enumerate(((-5, 5, 25, 19), (5, 10, 22.5, 16.5), (10, 14, 20, 14))):  # the ice dock at the end
        n = 4 if row < 2 else 3
        for i in range(n):
            for j in range(3):
                if 0 < i < n - 1 and j == 1 and row < 2:
                    continue
                hewn(s, (-w / 2 + w * (i + 0.5) / n, (y0 + y1) / 2 + rng.uniform(-0.12, 0.12) * (row < 2), 65 - d / 2 + d * (j + 0.5) / 3), (w / n - 0.1, y1 - y0, d / 3 - 0.1), ICE[rng.integers(3)], 0, 0.6)
    s.box((0, 5, 65), (12, 9, 8), ICE[3])
    for k, (y, z) in enumerate(((11, 76), (8, 79), (5, 82), (2, 85))):  # steps down behind
        hewn(s, (0, y / 2 - 2, z), (9, y + 4, 3.6), ICE[(k + 1) % 3], 0, 0.4)
    gantry(s, 65, 12.5, 37, 1.25)
    for e in (-1, 1):
        timber(s, (e * 10, 14, 65), (e * 3.4, 36, 65), 1.6, TRIM)
        s.part("AF_BANNER", (e * 12.4 - 3.2, 34.6, 59.6 + 2.4)).beam((e * 8.6, 34.8, 62), (e * 16.2, 34.8, 62), 0.7, IRON).beam((e * 12.4, 34.8, 62), (e * 12.4, 36.6, 64.6), 0.7, IRON)
        s.part("AF_BRAZIER", (e * 7.6, 14.2, 60.4), 40 * e, 0.8)
        s.beam((e * 1.2, 36.5, 65), (e * 1.2, 45.6, 65), 1.5, IRON)
    s.beam((0, 45.6, 63), (0, 45.6, 67), 2.2, OCHRE, 8)
    s.part("AF_GREAT_SAW", (0, 45.6, 65)).slot("FINISH", "trigger", (0, 14.1, 62.5), (14, 12, 3)).part("AF_PEDESTAL", (0, 14, 68.4), 0, 0.85)
    make(kit, "AF_RUN_LAST", s, seat="free")
    kit.fit("AF_RUN_FIRST", "AF_RUN_LAST")
    kit.place("AF_RUN_FIRST", X, Z, yaw, y=Y)
    for mesh, x, z, a in (("AF_BRAZIER", -15, -68, 0), ("AF_BRAZIER", 15, -68, 40), ("AF_BANNER_POLE", -13.5, -52, 170), ("AF_BANNER_POLE", 14, -20, 190), ("AF_BANNER_POLE", -14, 12, 175), ("AF_BANNER_POLE", 14, 28, 185),
                          ("AF_SLEDGE", 20, -8, 28), ("AF_LOG_PILE", -21, -14, 84), ("AF_LOG_PILE", 22, -60, 70), ("AF_COVER_ICE", 21, 14, 40), ("AF_ICE_STEPS", -13, -23, -60), ("AF_ICE_STEPS", 12, 24, 100), ("AF_SLEDGE", -24, 38, 160),
                          ("AF_MOUND_1", -12, -34, 0), ("AF_MOUND_2", 13, -44, 50), ("AF_MOUND_3", 27, 4, 80), ("AF_MOUND_1", -20, 26, 30), ("AF_ROCKS", -28, -40, 0), ("AF_ROCKS", 30, 36, 120), ("AF_ROCKS", -27, 58, 60), ("AF_DRIFT", 17, 66, 90), ("AF_DRIFT", -17, 64, -90)):
        p = turn((x, 0, z), yaw)
        kit.place(mesh, X + p[0], Z + p[2], a + yaw, sink=0.1)

    def d(x, y, z):
        p = turn((x, 0, z), yaw)
        return X + p[0], Y + y, Z + p[2]
    kit.view("run_far", d(-230, 60, -190), d(0, 16, 6))
    kit.view("run_start", d(5, 6, -92), d(0, 17, -40))
    kit.view("run_deck", d(-5, 15.5, -28), d(1, 10, 10))
    kit.view("run_side", d(-74, 26, -10), d(0, 13, 4))
    kit.view("run_end", d(-1, 19, 26), d(0, 24, 66))
    kit.view("run_above", d(60, 70, -70), d(0, 8, 4))


BUILD = {"ring": ring, "climb": climb, "run": run}


def main():
    kit = Set("arena_frostveil")
    shared(kit)
    for spot in arenas("Frostveil"):
        if spot["kind"] in BUILD:
            BUILD[spot["kind"]](kit, spot)
    kit.finish()


if __name__ == "__main__":
    main()
