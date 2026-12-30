"""Every bridge on the continent's roads, built along the surveyed road in its biome's style.

Run: python tools/run_blender.py -b --factory-startup --python assets/source/world/props/bridges.py -- [--render FOLDER] [--no-export]
     ... -- --only HK LW1 [--render FOLDER]     (some crossings, never exported)
     ... -- --check [--only ...]                (walk each deck over the real land mesh and print the table)

A crossing is a run of road points with bridge = 1. Its deck is a plain solid strip that starts and ends on the road, keeps
the surveyed heights, and rises over any land that stands above them. It is fitted to the finished land mesh: run this
again after the land changes. Each crossing has two meshes of its own, or two for every LONGEST studs: DECK (what players
walk on, with the frame that holds it up and the stone wings that run into the bank) and RAIL. Piers, gate posts, lamps,
lights, banners, stones and weeds are shared: a mesh called RD_* is the one road_furniture.py makes, so it needs loading only once.
"""
import math, pathlib, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import Set, Shape  # noqa: E402
import build_land  # noqa: E402
from road_furniture import (LOOK, banner, bell, boulder, cage, chip, coil, footing, lamp, lathe, light, paint, pennant, pick, reed_cage, sag, shade,  # noqa: E402
                            stone_at, sweep, tube, tusk)

SCALE = build_land.SCALE
LONGEST = 410    # studs in one mesh
STEP = 2         # spacing of the path samples
OVER = 24        # studs of deck lying on the road at each end
PROUD = 0.4      # deck above the land it lies on
THICK = 2
RAIL_H = 4
DEEP = -46       # piers go no lower than this under the sea

# Runs of one or two points are left out: the land there is unbroken. Two runs 16 studs apart make one bridge.
JOIN = {("GA", 404): 448}
# This road starts 47 studs above the road it meets, so its deck climbs from that road instead.
CLIMB_FROM = {("OP", 0): 128}
# These two roads run side by side: each deck stops halfway to the other. Value: the other road, its side here.
BESIDE = {("AK", 273): ("KM", 1), ("KM", 21): ("AK", 1)}


# ---------------------------------------------------------------- land and path
class Land:
    """Heights of the finished land mesh, building each tile when it is first asked for."""

    def __init__(self, survey):
        self.survey, self.trees = survey, {}

    def tree(self, tile):
        if tile not in self.trees:
            pts, y, tri, *_ = build_land.build_tile(self.survey, *tile)
            self.trees[tile] = BVHTree.FromPolygons([(p[0], -p[1], h) for p, h in zip(pts, y)], tri.tolist(), all_triangles=True)
        return self.trees[tile]

    def height(self, x, z):
        best = -1e9
        for tile in {(math.floor((x + a) / 1024), math.floor((z + b) / 1024)) for a in (-80, 80) for b in (-80, 80)}:  # tile borders wander
            hit = self.tree(tile).ray_cast(Vector((x, -z, 3000)), Vector((0, 0, -1)))[0]
            best = max(best, hit.z) if hit else best
        return best

    def lowest(self, x, z, r):
        """The lowest ground within r of a point."""
        return min(self.height(x + a, z + b) for a, b in ((0, 0), *((r * math.cos(k * math.pi / 4), r * math.sin(k * math.pi / 4)) for k in range(8))))


class Path:
    """The centre line of a deck. at(s, u, v) is the point s studs along, u to the right and v above the deck's top."""

    def __init__(self, land, points, start, end, half, neighbour=None, climb_from=None, open_end=False):
        """points: x, y, z. The gap runs from index start to end. open_end: a dock, which ends in the air."""
        pts = np.array(points, float)
        if start == 0:
            back = pts[0] - (pts[1] - pts[0]) / np.linalg.norm((pts[1] - pts[0])[[0, 2]]) * (OVER + 4)
            pts, start, end = np.concatenate([[back], pts]), 1, end + 1
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts[:, [0, 2]], axis=0).T))])
        self.gap = run[end] - run[start]
        self.length = self.gap + 2 * OVER
        self.s = np.linspace(0, self.length, int(self.length / STEP) + 1)
        along = self.s + run[start] - OVER
        self.x, self.z = np.interp(along, run, pts[:, 0]), np.interp(along, run, pts[:, 2])
        road = np.interp(along, run, pts[:, 1])
        if climb_from is not None:
            stop = self.length - OVER
            road = np.interp(self.s, [0, OVER, stop, self.length], [climb_from, climb_from, np.interp(stop, self.s, road), road[-1]])
        turn = np.unwrap(np.arctan2(np.gradient(self.x), np.gradient(self.z)))
        self.turn = np.convolve(np.pad(turn, 4, mode="edge"), np.ones(9) / 9, "valid")
        self.left, self.right = np.full(len(self.s), half), np.full(len(self.s), half)
        self.shared = neighbour is not None
        if neighbour:
            line, side = neighbour
            near = np.array([np.hypot(line[:, 0] - x, line[:, 2] - z).min() for x, z in zip(self.x, self.z)]) / 2 - 0.8
            setattr(self, "right" if side > 0 else "left", np.minimum(half, near))
        lanes = np.linspace(-1, 1, 15)
        u = np.where(lanes[:, None] < 0, lanes[:, None] * self.left, lanes[:, None] * self.right)
        gx, gz = self.x - u * np.cos(self.turn), self.z + u * np.sin(self.turn)
        ground = np.array([land.height(a, b) for a, b in zip(gx.ravel(), gz.ravel())]).reshape(gx.shape)
        self.low, self.high, self.mid = ground.min(0), ground.max(0), ground[7]
        self.high = np.max([np.roll(np.pad(self.high, 1, mode="edge"), k)[1:-1] for k in (-1, 0, 1)], axis=0)  # peaks between samples
        # The land stays level a little way past the last road point, so where the road drops away the deck must stay on top.
        floor = np.maximum(road, self.high + PROUD)
        apart = np.abs(self.s[:, None] - self.s[None, :])
        for self.grade in np.arange(0.36, 0.9, 0.03):
            y = (floor[None, :] - self.grade * apart).max(1)
            if max(y[2] - self.high[2], -9 if open_end else y[-3] - self.high[-3]) < PROUD + 0.1:
                break
        # Round the dips and the kinks, never cutting into the land.
        n = int(20 / STEP)
        bell = np.concatenate([np.arange(1, n + 2), np.arange(n, 0, -1)]) / (n + 1) ** 2
        line = np.concatenate([y[0] + (y[1] - y[0]) * np.arange(-n, 0), y, y[-1] + (y[-1] - y[-2]) * np.arange(1, n + 1)])
        y = np.maximum(np.convolve(line, bell, "valid"), floor)
        # Both ends dip under the road, at its lowest corner, so there is no edge to step up.
        for end, rest in ((0, 2), (-1, -3))[:1 if open_end else 2]:
            foot = max(self.low[end] - 0.3, y[end] - 3)
            y[end], y[(end + rest) // 2] = foot, (foot + y[rest]) / 2
        self.y = y
        self.road = road

    def get(self, name, s):
        return np.interp(s, self.s, getattr(self, name))

    def at(self, s, u=0, v=0):
        a = self.get("turn", s)
        return np.array([self.get("x", s) - u * math.cos(a), self.get("y", s) + v, self.get("z", s) + u * math.sin(a)])

    def yaw(self, s):
        return math.degrees(self.get("turn", s))

    def block(self, shape, s0, s1, u0, u1, v0, v1, color):
        return shape.hull([self.at(s, u, v) for s in (s0, s1) for u in (u0, u1) for v in (v0, v1)], color)


def strip(path, shape, s0, s1, u, v, color, step=8):
    """A straight-edged bar that follows the deck, between u and v ranges given as numbers or functions of s."""
    f = [w if callable(w) else (lambda s, w=w: w) for w in (*u, *v)]
    row = np.linspace(s0, s1, max(2, round((s1 - s0) / step) + 1))
    rings = [[path.at(s, f[0](s), f[3](s)), path.at(s, f[1](s), f[3](s)), path.at(s, f[1](s), f[2](s)), path.at(s, f[0](s), f[2](s))] for s in row]
    return sweep(shape, rings, color if callable(color) else lambda k, i: color)


def bar(path, shape, stops, u, v, wide, high, color):
    """A worn rail that follows the deck through the given stops: six-sided, narrower on top and below. u is a function of s."""
    side = [(-0.5, 0.18), (-0.28, 0.5), (0.28, 0.5), (0.5, 0.18), (0.42, -0.5), (-0.42, -0.5)]
    return sweep(shape, [[path.at(s, u(s) + a * wide, v + b * high) for a, b in side] for s in stops], paint(color))


# ---------------------------------------------------------------- decks
def deck(path, look, a, b, slabs):
    """Separate boards across the road, or paving, with a dark joint between rows. One clean solid: joints are flush."""
    size, across = (6, 5) if slabs else (3.1, 3)
    rows = [0, 4, *np.linspace(4, path.length - 4, max(2, round((path.length - 8) / size)) + 1)[1:], path.length]
    first, last = min(range(len(rows)), key=lambda k: abs(rows[k] - a)), min(range(len(rows)), key=lambda k: abs(rows[k] - b))
    tones = look["stone"] if slabs else look["wood"]
    joint, rings = shade(tones[1], 0.66), []

    def ring(s, v, k):
        left, right = path.get("left", s), path.get("right", s)
        if not slabs:  # board ends are uneven
            left, right = left + pick((0, 0.3, 0.12, 0.45), k, 1), right + pick((0.3, 0, 0.45, 0.12), k, 2)
        rings.append([path.at(s, u, v) for u in np.linspace(-left, right, across + 1)] + [path.at(s, right, -THICK), path.at(s, -left, -THICK)])
    for k in range(first, last):
        up = pick((0, 0.05, 0.1), k, 5) if 0 < k < len(rows) - 2 else 0
        ring(rows[k], up if k > first else 0, k)
        ring(rows[k + 1] - (0.16 if k + 1 < last else 0), up if k + 1 < last else 0, k)

    def color(n, i):
        k = n // 2 + first
        if not 0 <= i < across:
            return tones[1] if slabs else look["dark"]
        if n % 2:
            return joint
        if slabs:
            return shade(pick(tones, k, i, 7), pick((1, 0.95, 1.05), k, i, 9))
        return shade(tones[(k + k // 4 + pick((0, 0, 1), k, i, 3)) % 3], pick((1, 0.94, 1.06), k, 8))  # some boards are pieced from two lengths
    return sweep(Shape(), rings, color), rows[first], rows[last]


# ---------------------------------------------------------------- rails: posts every GAP studs, on both sides
def posts(path, a, b, gap, inset):
    """(index, s, side, u, next s) for each post between a and b. The same posts whichever chunk asks."""
    count = max(1, round((path.length - OVER) / gap))
    for k in range(count + 1):
        s = OVER / 2 + (path.length - OVER) * k / count
        if a <= s < b or (k == count and b >= path.length):
            nxt = OVER / 2 + (path.length - OVER) * (k + 1) / count if k < count else None
            for side in (-1, 1):
                def u(q, side=side):
                    return side * (path.get("right" if side > 0 else "left", q) - inset)
                yield k, s, side, u, nxt


def through(path, a, b, gap, inset):
    """(side, stops, u) for each unbroken rail between a and b."""
    for side in (-1, 1):
        run = [(s, u, nxt) for _, s, w, u, nxt in posts(path, a, b, gap, inset) if w == side]
        stops = [s for s, _, _ in run] + ([run[-1][2]] if run and run[-1][2] else [])
        if len(stops) > 1:
            yield side, stops, run[0][1]


def guard(path, a, b):
    """What stops a player at the edge, as plain walls (from, to) in world positions. Studio's own collision for a long
    curved rail fills in the bend and blocks the deck, so rails themselves are not solid."""
    return [(path.at(s, u(s)), path.at(nxt, u(nxt))) for _, s, _, u, nxt in posts(path, a, b, 10.5, 1.2) if nxt]


def rail_timber(path, look, a, b, crooked=0.0):
    sh, wood, r, gap = Shape(), look["wood"], np.random.default_rng(int(a) + 5), 10.5
    for side, stops, u in through(path, a, b, gap, 1.2):
        bar(path, sh, [stops[0] - 0.7, *stops[1:-1], stops[-1]], u, RAIL_H, 1.5, 0.95, lambda k, i: shade(pick(wood, k, side), 1.05 if i == 1 else 0.96))
        strip(path, sh, stops[0], stops[-1], (lambda s: u(s) - 0.45, lambda s: u(s) + 0.45), (0.05, 0.7), lambda k, i: wood[(k + 1) % 3], gap)
    for k, s, side, u, nxt in posts(path, a, b, gap, 1.2):
        lean = r.uniform(-1, 1, 2) * crooked
        stake = k % 3 == 0  # every third post is a tall sharpened stake
        tall = 5 + crooked * r.uniform(-0.6, 0.8) + 1.6 * stake
        p, q = path.at(s, u(s), -2.6), path.at(s + lean[0], u(s) + lean[1], tall)
        tube(sh, [p, (p + q) / 2, q], (1.05, 0.95, 0.85), lambda n, i, k=k: shade(look["dark"], 1 + 0.12 * ((n + i + k) % 2)), 5 if crooked else 4)
        if stake:
            sh.hull([q + (math.cos(t) * 0.86, -0.1, math.sin(t) * 0.86) for t in np.arange(5) * 1.26] + [q + (0.25 * side, 2.2, 0.1)], shade(wood[2], 1.12))
            coil(sh, q - (0, 1.2, 0), 0.85, 2, 0.34, look["cap"], 6)
        elif crooked:
            sh.hull([q + (math.cos(t) * 0.85, -0.15, math.sin(t) * 0.85) for t in np.arange(5) * 1.26] + [q + (0.1, 0.45, 0)], look["cap"])
        else:  # a little hipped cap on a collar
            lathe(sh, path.at(s, u(s), 4.7), ((0.98, 0), (1.12, 0.12), (1.12, 0.38), (0.1, 1)), 4, (look["dark"], shade(look["cap"], 0.8), look["cap"]), path.yaw(s) + 45)
        sh.beam(path.at(s, u(s) + side * 1.7, -2.6), path.at(s, u(s) + side * 0.4, 2.7), 0.5, wood[k % 3])  # raking strut outside
        if nxt:
            m = (s + nxt) / 2
            wave = r.uniform(-0.18, 0.18) - 0.5 * crooked
            tube(sh, [path.at(s, u(s), 2.35), path.at(m, u(m), 2.35 + wave), path.at(nxt, u(nxt), 2.35)], (0.34, 0.3, 0.36), wood[k % 3], 5)
    return sh


def hang(path, u, s, nxt, v, drop, n):
    """Points of a slack rope or chain between two posts."""
    w = np.linspace(0, 1, n + 1)
    return [path.at(t, u(t), v - drop * (1 - (2 * k - 1) ** 2)) for k, t in zip(w, s + (nxt - s) * w)]


def rail_rope(path, look, a, b):
    """Frost-worn posts with two slack hand ropes laced together."""
    sh, rope, old, cap = Shape(), look["trim"], shade(look["trim"], 0.88), look["cap"]
    for k, s, side, u, nxt in posts(path, a, b, 10, 1.2):
        sh.beam(path.at(s, u(s), -2.6), path.at(s, u(s), 5.2), 1.15, pick(look["wood"], k, side), 6)
        lathe(sh, path.at(s, u(s), 5.1), ((0.75, 0), (0.95, 0.3), (0.45, 0.85)), 6, (shade(cap, 0.92), cap), k * 20)
        lathe(sh, path.at(s, u(s), 4), ((0.6, 0), (0.86, 0.3), (0.6, 0.65)), 6, rope, k * 10)
        if nxt:
            hi, lo = hang(path, u, s, nxt, 4.35, 0.8, 4), hang(path, u, s, nxt, 1.7, 0.4, 4)
            tube(sh, hi, 0.24, (rope, old), 4)
            tube(sh, lo, 0.2, (old, rope), 4)
            tube(sh, [hi[0], lo[1], hi[2], lo[3], hi[4]], 0.1, shade(rope, 0.8), 3)
    return sh


def rail_baluster(path, look, a, b, pointed):
    """Stone parapet: plinth, slim balusters, coping. Ethereal's is pointed arches in gold, Azure's is turned stone with blue tiles."""
    sh, stone, gap = Shape(), look["stone"], 12 if pointed else 14
    for side, stops, u in through(path, a, b, gap, 1.4):
        strip(path, sh, stops[0], stops[-1], (lambda s: u(s) - 0.75, lambda s: u(s) + 0.75), (-0.3, 0.75), stone[1], gap)
        bar(path, sh, stops, u, 3.85, 1.5, 0.65, lambda k, i: stone[2] if i in (0, 1, 2) else stone[1])
    for k, s, side, u, nxt in posts(path, a, b, gap, 1.4):
        yaw = path.yaw(s)
        sh.box(path.at(s, u(s), 2.1), (2, 5, 2), stone[0], yaw)
        chip(sh, path.at(s, u(s), 4.85), (2.6, 0.7, 2.6), stone[1], yaw, bevel=0.2)
        if pointed:
            lathe(sh, path.at(s, u(s), 5.1), ((0.6, 0), (0.85, 0.5), (0.1, 2)), 6, look["trim"])
        else:
            lathe(sh, path.at(s, u(s), 5.1), ((0.5, 0), (0.95, 0.55), (0.2, 1.35)), 6, (look["trim"], look["cap"]))
        if not nxt:
            continue
        for w in (0.27, 0.5, 0.73) if pointed else (0.2, 0.4, 0.6, 0.8):
            m = s + (nxt - s) * w
            if pointed:
                tube(sh, [path.at(m + d, u(m), v) for d, v in ((-1.3, 0.6), (-1.2, 2), (0, 3.7), (1.2, 2), (1.3, 0.6))], (0.26, 0.24, 0.2, 0.24, 0.26), (stone[0], look["trim"], look["trim"], stone[0]), 4)
            else:
                lathe(sh, path.at(m, u(m), 0.65), ((0.42, 0), (0.7, 0.8), (0.32, 2), (0.55, 3)), 5, (stone[1], stone[0], stone[2]), yaw + 36 * w)
    return sh


def rail_iron(path, look, a, b):
    sh, iron, gap = Shape(), look["trim"], 10.5
    for side, stops, u in through(path, a, b, gap, 1.2):
        bar(path, sh, stops, u, RAIL_H, 0.8, 0.5, lambda k, i: shade(iron, 1.2) if i == 1 else iron)
        strip(path, sh, stops[0], stops[-1], (lambda s: u(s) - 0.25, lambda s: u(s) + 0.25), (0.8, 1.25), iron, gap)
    for k, s, side, u, nxt in posts(path, a, b, gap, 1.2):
        sh.box(path.at(s, u(s), 0.35), (1.9, 1.5, 1.9), look["stone"][k % 3], path.yaw(s), top=0.8)
        lathe(sh, path.at(s, u(s), 0.9), ((0.46, 0), (0.36, 3.4), (0.75, 3.7), (0.75, 4.1), (0.05, 6.8 if k % 2 else 5.4)), 5, (iron, shade(iron, 1.25), shade(iron, 1.4), look["cap"]), k * 15)
        if nxt:  # a forked bolt of wrought iron
            q = [path.at(s + (nxt - s) * w, u(s + (nxt - s) * w), v) for w, v in ((0.06, 1.1), (0.4, 3), (0.52, 1.9), (0.94, 3.8))]
            tube(sh, q, 0.2, look["wood"][2], 4)
            sh.beam(q[2], path.at(s + (nxt - s) * 0.82, u(nxt), 1.1), 0.26, look["cap"], 3)
    return sh


def rail_basalt(path, look, a, b):
    """Broken columns joined by slack chain."""
    sh, stone, iron = Shape(), look["stone"], look["trim"]
    for k, s, side, u, nxt in posts(path, a, b, 11, 1.7):
        tall = (4.4, 3.6, 5.2, 3.9)[(k + side) % 4]
        for d, r, h in ((0, 1.35, tall), (1.95, 1.05, tall * 0.55)):
            c = pick(stone, k, side, d * 3)
            spike = d == 0 and k % 2 == 0  # every other one is a fang
            lathe(sh, path.at(s + d, u(s), 0), ((r * 1.08, -2.4), (r, h - 0.25), (0.1, h + 2.4) if spike else (r * 0.74, h)), 6, (c, shade(c, 1.2)), path.yaw(s))
        lathe(sh, path.at(s, u(s), 0), ((1.3, tall - 1.5), (1.5, tall - 1.4), (1.5, tall - 1), (1.3, tall - 0.9)), 6, look["cap"], path.yaw(s))
        if nxt:
            for v, drop, r in ((3.1, 1.1, 0.27), (1.6, 0.8, 0.22)):
                tube(sh, hang(path, u, s, nxt, v, drop, 4), [r * (1.25 if m % 2 else 0.8) for m in range(5)], (iron, shade(iron, 1.4)), 3)
    return sh


def rail_sandstone(path, look, a, b):
    """Stepped merlons on a low course with a tile band, and pierced stone between them."""
    sh, stone, gap = Shape(), look["stone"], 9
    for side, stops, u in through(path, a, b, gap, 1.4):
        strip(path, sh, stops[0], stops[-1], (lambda s: u(s) - 0.75, lambda s: u(s) + 0.75), (-0.35, 1.1), stone[1], gap)
        bar(path, sh, stops, u, 3.3, 1.1, 0.6, stone[0])
    for k, s, side, u, nxt in posts(path, a, b, gap, 1.4):
        big, yaw = k % 4 == 0, path.yaw(s)
        sh.box(path.at(s, u(s), 1.15), (1.9, 3.1, 3.4), stone[0], yaw, top=0.94)
        sh.box(path.at(s, u(s), 3.4 if big else 3.1), (1.7, 4 if big else 2.2, 2), stone[2], yaw, top=0.92)
        if big:
            lathe(sh, path.at(s, u(s), 5.3), ((0.95, 0), (1.15, 0.2), (0.8, 0.9), (0.08, 1.5)), 8, (stone[1], look["cap"], shade(look["cap"], 0.86)))
        else:
            sh.box(path.at(s, u(s), 4.5), (1.3, 0.7, 1), stone[1], yaw, top=0.7)
        if nxt:
            for w in (0.36, 0.5, 0.64):
                m = s + (nxt - s) * w
                sh.beam(path.at(m, u(m), 1), path.at(m, u(m), 3.1), 0.55, stone[(k + 1) % 3])
            path.block(sh, s + 2.4, nxt - 2.4, u(s) - 0.82, u(s) + 0.82, 0.25, 0.75, look["trim"])
    return sh


# ---------------------------------------------------------------- what holds the deck up: built into the deck's own mesh
def spans(path, want, least):
    """Pier positions: even spans over the part where the deck stands at least `least` studs off the ground."""
    open_ = np.nonzero(path.y - path.low > least)[0]
    if not len(open_):
        return np.array([])
    a, b = path.s[open_[0]], path.s[open_[-1]]
    return np.linspace(a, b, max(1, round((b - a) / want)) + 1)


def wings(sh, path, look, land, a, b, open_end=False):
    """Rough dry-stone walls that run from each corner of the deck into the bank, so it grows out of the ground."""
    stone = look["stone"]
    for end, d in ((0, 1), (path.length, -1))[:1 if open_end else 2]:
        if not a <= abs(end - 1) <= b + 1 and not a <= end <= b:
            continue
        for side in (-1, 1):
            start = next((q for q in np.arange(8, min(60, path.length / 2), 2) if path.get("y", end + d * q) - path.get("low", end + d * q) > 3), None)
            if start is None:
                continue
            last = None
            for k in range(7):  # splayed out and back, one step lower each time
                s, out = end + d * (start + 6 - 2.4 * k), 0.4 + 2.5 * k
                edge = path.get("right" if side > 0 else "left", s)
                p = path.at(s, side * (edge + out))
                foot, crown = land.lowest(p[0], p[2], 2.2), path.get("y", s) - 1.4 - 0.9 * k
                if land.height(p[0], p[2]) - foot > 4 or (last is not None and abs(foot - last) > 5) or crown < foot:
                    break  # a cliff: nothing would carry the wall there
                last = foot
                crown = min(crown, foot + 7 - 0.7 * k)
                y, n = crown, 0
                while y > foot - 2.5 and n < 7:
                    h = pick((2.2, 2.8, 1.9), k, n, side)
                    chip(sh, (p[0], y - h / 2, p[2]), (3.6 + 0.25 * n, h, 3.2 + 0.4 * n), shade(pick(stone, k, n, side), pick((1, 0.92, 1.06), n, k)),
                         path.yaw(s) + side * d * 40 + pick((-9, 0, 7), k, n), roll=pick((-3, 2, 0), n, k), bevel=0.7)
                    y, n = y - h + 0.15, n + 1
    return sh


def frame_timber(sh, path, look, a, b, piers):
    a, b, wood = max(a, 3.5), min(b, path.length - 3.5), look["wood"]

    def across(w, s):
        return w * path.get("left" if w < 0 else "right", s)
    for w in (-0.86, -0.3, 0.3, 0.86):
        strip(path, sh, a, b, (lambda s, w=w: across(w, s) - 0.8, lambda s, w=w: across(w, s) + 0.8), (-4.3, -1.9), look["dark"] if abs(w) < 0.5 else wood[1], 10)
    for k in range(math.ceil(a / 6), math.floor(b / 6) + 1):
        s, out = k * 6, 0.9 + pick((0, 0.35, 0.7), k)
        path.block(sh, s - 0.5, s + 0.5, -path.get("left", s) - out, path.get("right", s) + 1.6 - out * 0.5, -3.0, -1.8, pick(wood, k))
        if k % 2 and a < s - 6 and s + 6 < b:  # diagonals under the boards
            for w in (-0.86, 0.3):
                sh.beam(path.at(s - 5.5, across(w, s), -3.7), path.at(s + 5.5, across(w + 0.56, s), -3.7), 0.7, wood[(k // 2) % 3])
    for s in piers:
        if a <= s < b:
            for w in (-0.86, -0.3, 0.3, 0.86):  # bolsters spread the load on each bent
                path.block(sh, max(a, s - 4), min(b, s + 4), across(w, s) - 0.65, across(w, s) + 0.65, -5.3, -4.2, wood[2])
            for d in (-1, 1):
                if path.get("y", s) - path.get("low", s) > 16 and a < s + d * 10 < b:
                    for w in (-0.86, 0.86):
                        sh.beam(path.at(s, across(w, s), -15), path.at(s + d * 10, across(w, s), -4), 1.2, wood[1])
                        path.block(sh, s + d * 10 - 0.9, s + d * 10 + 0.9, across(w, s) - 1, across(w, s) + 1, -4.7, -3.6, look["trim"])


def bent(look, width, tall, crooked=0.0):
    """Timber trestle bent, top at `tall`. Tall ones are towers: two frames braced to each other, so they stand alone."""
    sh, r, wood = Shape(), np.random.default_rng(int(tall)), look["wood"]
    w, rows = width * 0.43, (-4.6, 4.6) if tall > 50 else (0,)

    def leg(u, y):
        return u * (1 + (tall - y) * 0.075 / w * (abs(u) / w))

    def deep(z, y):
        return z * (1 + (tall - y) * 0.0012)
    levels = [*np.arange(tall - 3, 6, -24), 0]
    for z in rows:
        for u in (-w, -w * 0.35, w * 0.35, w):
            j = r.uniform(-1, 1, 2) * crooked
            top, foot = np.array((u, tall - 1.5, z)), np.array((leg(u, 0) + j[0] * 2, -2, deep(z, 0) + j[1] * 2))
            tube(sh, [foot, foot + (top - foot) * 0.5 + (j[1] * 0.8, 0, j[0] * 0.6), top], (1.2, 1.08, 0.95), lambda n, i, u=u: shade(pick(wood, u, z, n), 1.05 if i % 2 else 0.95), 6)
            sh.box((u, tall - 3.2, z), (2.4, 0.7, 2.4), look["trim"])
        for k, (hi, lo) in enumerate(zip(levels, levels[1:])):
            for d in (-1, 1):  # a pair of walings clamps the legs
                sh.beam((leg(-w, hi) - 1.8, hi + 0.25 * d, deep(z, hi) + d * 1.25), (leg(w, hi) + 1.8, hi - 0.25 * d, deep(z, hi) + d * 1.25), 1, wood[(k + (d > 0)) % 3])
                if hi - lo > 12:
                    sh.beam((leg(-w * d, hi), hi, deep(z, hi) - d * 0.9), (leg(w * d, lo), lo, deep(z, lo) - d * 0.9), 0.95, wood[1])
        chip(sh, (0, tall - 1, z), (width * 0.98, 2.1, 2.6), look["dark"], bevel=0.4)
    if len(rows) > 1:
        for k, (hi, lo) in enumerate(zip(levels, levels[1:])):
            for u in (-w, w):
                sh.beam((leg(u, hi), hi - 1.3, deep(-6, hi)), (leg(u, hi), hi - 1.3, deep(6, hi)), 1.1, wood[0])
                d = 1 if (k + (u > 0)) % 2 else -1
                if hi - lo > 12:
                    sh.beam((leg(u, hi), hi - 1, deep(4.6, hi) * d), (leg(u, lo), lo, -deep(4.6, lo) * d), 0.9, wood[2])
        for u in (-w, -w * 0.35, w * 0.35, w):
            sh.box((u, tall - 1.1, 0), (1.5, 1.6, 12), wood[2])
    return sh


def soffit(path, piers, rise, wide, kind):
    """Depth of the underside below the deck, as a function of s, and the places where it bends."""
    crown, marks = THICK + 1.4, []

    def depth(s):
        if len(piers) < 2 or s <= piers[0] or s >= piers[-1]:
            return max(3.2, path.get("y", s) - path.get("low", s) + 5)
        k = int(np.searchsorted(piers, s)) - 1
        half = max(2, (piers[k + 1] - piers[k] - wide) / 2)
        x = min(1, abs(s - (piers[k] + piers[k + 1]) / 2) / half)
        high = min(rise, half * (1.25 if kind == "pointed" else 1))
        if kind == "round":
            return crown + high * (1 - math.sqrt(1 - x * x))
        if kind == "pointed":
            return crown + high * (1 - max(0, math.sqrt(4 - (1 + x) ** 2)) / math.sqrt(3))
        steps = 5
        return crown + high * min(1, math.floor(x * steps + 1e-6) / (steps - 1) if x < 1 else 1) ** 1.2
    for p, q in zip(piers, piers[1:]):
        mid, half = (p + q) / 2, max(2, (q - p - wide) / 2)
        if kind == "stepped":
            marks += [mid + d * half * (k / 5 + e) for d in (-1, 1) for k in range(1, 6) for e in (-0.004, 0.004) if k / 5 + e < 1]
        else:
            marks += list(mid - half * np.cos(np.linspace(0, math.pi, 17)))
    return depth, marks


def frame_stone(sh, path, look, a, b, piers, rise, wide, kind, trim):
    """Arches between the piers, solid walls at the banks, ring stones, keystones, and a cornice on brackets."""
    stone = look["stone"]
    depth, marks = soffit(path, piers, rise, wide, kind)
    a, b = max(a, 3.5), min(b, path.length - 3.5)
    marks += [p + d * 0.05 for p in (piers[0], piers[-1]) for d in (-1, 1)] if len(piers) else []
    row = sorted({round(s, 3) for s in [a, b, *marks, *np.arange(math.ceil(a / 10) * 10, b, 10)] if a <= s <= b})
    row = [s for k, s in enumerate(row) if k == 0 or s - row[k - 1] > 0.04]
    shares = (0, 0.3, 0.64, 1)

    def ring(s):
        left, right, d = path.get("left", s) - 0.5, path.get("right", s) - 0.5, depth(s)
        v = [-THICK + 0.1 - (d - THICK) * k for k in shares]
        return [path.at(s, right, w) for w in v] + [path.at(s, -left, w) for w in v[::-1]]
    sweep(sh, [ring(s) for s in row], lambda k, i: pick(stone, (row[k] + (i % 2) * 5) // 10, i, 3) if i not in (3, 7) else shade(stone[1], 0.85))
    for side in (-1, 1):
        def edge(s, out, side=side):
            return side * (path.get("right" if side > 0 else "left", s) - 0.5 + out)
        strip(path, sh, a, b, (lambda s: edge(s, -0.4), lambda s: edge(s, 1.2)), (-1.7, -0.5), trim, 10)
        strip(path, sh, a, b, (lambda s: edge(s, -0.4), lambda s: edge(s, 0.7)), (-2.5, -1.6), stone[2], 10)
        for k in range(math.ceil((a + 1) / 5), math.floor((b - 1) / 5) + 1):  # brackets
            s = k * 5
            sh.hull([path.at(s + d, edge(s, w), v) for d in (-0.55, 0.55) for w, v in ((-0.3, -2.4), (1.05, -2.4), (0.9, -3.1), (-0.3, -4.3))], stone[1 + k % 2])
        for p, q in zip(piers, piers[1:]):
            cut = [s for s in row if p + wide / 2 - 0.1 <= s <= q - wide / 2 + 0.1]
            if kind == "stepped" or len(cut) < 3:
                continue
            for k, (s, t) in enumerate(zip(cut, cut[1:])):  # each ring stone stands out by its own amount
                out, high = (0.9, 1.9) if k % 2 else (0.6, 1.6)
                sh.hull([path.at(w, edge(w, o), -depth(w) + v) for w in (s, t) for o in (out, -0.3) for v in (-0.25, high)], stone[2] if k % 2 else shade(stone[1], 0.93))
            m = (p + q) / 2
            if a < m - 1.5 and m + 1.5 < b:
                sh.hull([path.at(m + d * k, edge(m, o), -depth(m) + v) for v, k in ((-0.7, 0.8), (2.7, 1.35)) for d in (-1, 1) for o in (1.35, -0.3)], trim)
        for p in piers[1:-1]:  # a shallow buttress over each pier
            if a < p - 2.5 and p + 2.5 < b:
                low = min(depth(p) - 0.5, 26)
                sh.hull([path.at(p + d, edge(p, o), v) for d, o in ((-2.4, -0.3), (2.4, -0.3), (1.4, 1), (-1.4, 1)) for v in (-2.6, -low)], stone[0])
                sh.hull([path.at(p + d, edge(p, o), v) for d, o in ((-2.8, -0.3), (2.8, -0.3), (1.7, 1.4), (-1.7, 1.4)) for v in (-low * 0.5, -low * 0.5 - 1)], trim)


def pier_stone(look, width, tall, wide, band):
    """Coursed pier with a pointed nose at both ends. band is the colour of the string course."""
    sh, stone, r = Shape(), look["stone"], np.random.default_rng(int(tall))

    def outline(y, inset, nose=0.9):
        grow = 1 + (tall - y) * 0.0022
        w, d = (width / 2 - 1.5) * grow - inset, wide / 2 * grow - inset
        return [(-w, -d), (w, -d), (w + d * nose, 0), (w, d), (-w, d), (-w - d * nose, 0)]
    y, k = tall - 2.4, 0
    while y > -2:  # from the top down, so every height shows the same courses
        h = min(y + 2, (7, 9, 6, 8)[k % 4])
        sh.hull([(x, v, z) for v, i in ((y - h, 0.3), (y - h + min(0.5, h / 4), 0), (y - min(0.5, h / 4), 0), (y, 0.3)) for x, z in outline(v, i + 0.2 * (k % 2))], pick(stone, k, 5))
        for side in (-1, 1):  # single blocks left proud of the face
            for x in r.uniform(-0.38, 0.38, 2 if h > 4 else 0) * width:
                d = abs(outline(y - h / 2, 0.2 * (k % 2))[0][1])
                sh.box((x, y - h * r.uniform(0.35, 0.65), side * d), (r.uniform(3, 5.5), min(h * 0.45, 3.4), 0.7), pick(stone, k, x, 2))
        y, k = y - h, k + 1
    for v, i, c in ((tall - 3, -0.8, band), (tall - 30, -0.5, stone[2])):
        if v > 4:
            sh.hull([(x, v + u, z) for u, e in ((0, 0.2), (0.4, 0), (1.3, 0), (1.6, 0.4)) for x, z in outline(v, i + e)], c)
    for side in (-1, 1):  # weathered caps on the noses
        w, d = width / 2 - 1.5, wide / 2
        sh.hull([(side * (w - 0.5), tall - 1.4, -d), (side * (w - 0.5), tall - 1.4, d), (side * (w + d * 0.95), tall - 1.4, 0), (side * (w - 0.5), tall + 1.6, 0), (side * (w - 0.5), tall + 1.4, d * 0.4), (side * (w - 0.5), tall + 1.4, -d * 0.4)], stone[1])
    return sh.hull([(x, v, z) for v, i in ((tall - 1.5, 0.3), (tall + 1.5, 0.8)) for x, z in outline(tall, i, 0.6)], stone[2])


def frame_iron(sh, path, look, a, b, piers):
    """Open iron truss on both sides under the slate deck."""
    iron, light_ = look["trim"], look["wood"][1]
    a, b = max(a, 3.5), min(b, path.length - 3.5)
    count = max(2, round(path.length / 10))
    node = [path.length * k / count for k in range(count + 1)]

    def deep(s):
        return float(np.clip((path.get("y", s) - path.get("mid", s)) * 0.7, 3.4, 13))
    for w in (-1, 1):
        def u(s, w=w):
            return w * (path.get("right" if w > 0 else "left", s) - 2)
        strip(path, sh, a, b, (lambda s: u(s) - 0.9, lambda s: u(s) + 0.9), (-3.6, -1.9), iron, 10)
        strip(path, sh, a, b, (lambda s: u(s) - 1.3, lambda s: u(s) + 1.3), (-2.3, -1.85), shade(iron, 1.25), 10)
        for k, (p, q) in enumerate(zip(node, node[1:])):
            if not (a <= p < b and q < path.length - 3.5) or min(deep(p), deep(q)) < 3.6:
                continue
            sh.beam(path.at(p, u(p), -deep(p)), path.at(q, u(q), -deep(q)), 1.4, iron)
            sh.beam(path.at(p, u(p), -3), path.at(p, u(p), -deep(p)), 1, light_)
            for d in (-1, 1):  # crossed ties, and a plate at each joint
                sh.beam(path.at(p, u(p) + d * 0.3, -3 if d > 0 else -deep(p)), path.at(q, u(q) + d * 0.3, -deep(q) if d > 0 else -3), 0.6, look["cap"] if k % 4 == 0 else light_)
            path.block(sh, p - 1.2, p + 1.2, u(p) - 0.95, u(p) + 0.95, -deep(p) - 0.7, -deep(p) + 1.3, shade(iron, 1.3))
    for p in node:
        if a <= p < b and deep(p) > 3.6:
            sh.beam(path.at(p, -path.get("left", p) + 2, -deep(p)), path.at(p, path.get("right", p) - 2, -deep(p)), 1, iron)
            sh.beam(path.at(p, -path.get("left", p) + 2, -deep(p)), path.at(p, path.get("right", p) - 2, -3), 0.7, light_)
    for k in range(math.ceil(a / 10), math.floor(b / 10) + 1):  # iron straps over the deck's edge
        for w in (-1, 1):
            edge = w * path.get("right" if w > 0 else "left", k * 10)
            path.block(sh, k * 10 - 0.7, k * 10 + 0.7, edge - 1.2, edge + 1.2, -2.4, 0.35, iron)


def pier_slate(look, width, tall):
    """Stacked, slightly turned slate blocks, tied with iron, widening to the foot."""
    sh, y, k, stone, iron = Shape(), tall - 2, 0, look["stone"], look["trim"]
    while y > -2:
        h, grow = min(y + 2, 14), 1 + (tall - y) * 0.004
        for side in (-1, 1):
            for n in (0, 1):
                chip(sh, (side * width * 0.27, y - h / 2 * (n + 0.5), 0), (width * 0.36 * grow, h / 2 - 0.05, (10 - 0.5 * n) * grow), pick(stone, k, side, n), yaw=side * (3 if (k + n) % 2 else -2), bevel=0.5)
        sh.box((0, y - h / 2, 0), (width * 0.4, h, 6 * grow), stone[1])
        sh.box((0, y - 0.6, 0), (width * 0.93 * grow, 1.4, 10.8 * grow), iron)
        if h > 9:
            for z in (-1, 1):
                for d in (-1, 1):
                    sh.beam((d * width * 0.42 * grow, y - 1.4, z * 5.6 * grow), (-d * width * 0.42 * grow, y - h, z * 5.6 * grow), 0.6, look["wood"][1])
        y, k = y - h, k + 1
    return chip(sh, (0, tall - 1, 0), (width * 0.98, 2.4, 11), stone[2], bevel=0.5)


def frame_basalt(sh, path, look, a, b, piers):
    """Hexagonal columns hanging under the deck, longer towards each pier, like a cooled lava front."""
    stone = look["stone"]
    a, b, r, pitch = max(a, 3.5), min(b, path.length - 3.5), np.random.default_rng(int(a) + 11), 7.4
    for k in range(math.ceil((a - 4) / pitch), math.floor((b - 4) / pitch) + 1):
        s = k * pitch + 4
        left, right = path.get("left", s), path.get("right", s)
        across = max(3, round((left + right - 6) / 7.2) + 1)
        gap = path.get("y", s) - path.get("low", s)
        for j, u in enumerate(np.linspace(-left + 3.2, right - 3.2, across)):
            outer = j in (0, across - 1)
            if len(piers) > 1 and piers[0] < s < piers[-1]:
                n = int(np.searchsorted(piers, s)) - 1
                x = abs(2 * (s - piers[n]) / (piers[n + 1] - piers[n]) - 1)
                hang_ = 4 + min(30, gap * 0.75) * x ** 2.6 + r.uniform(0, 3.4) + (0 if outer else 2)
            else:
                hang_ = gap + 5
            hang_, c = min(max(4, hang_), gap + 6), pick(stone, k, j)
            lathe(sh, path.at(s, u, -hang_), ((3.3, 0), (4.1, 0.6), (4.1, hang_ - 1.5)), 6, (shade(c, 1.15), c), path.yaw(s) + 30 * (j % 2))
            if outer and k % 2:  # thinner columns packed against the outside
                c = stone[(k + 1) % 3]
                lathe(sh, path.at(s + 3.1, u + (2.7 if j else -2.7), -hang_ * 0.62), ((1.3, 0), (1.7, 0.5), (1.7, hang_ * 0.62 - 1.6)), 5, (shade(c, 1.15), c), k * 11)
    for w in (-1, 1):
        def u(s, w=w):
            return w * (path.get("right" if w > 0 else "left", s) + 0.1)
        strip(path, sh, a, b, (lambda s: u(s) - 0.9, lambda s: u(s) + 0.9), (-3.0, -0.6), stone[1], 10)
        strip(path, sh, a, b, (lambda s: u(s) - 0.9, lambda s: u(s) + 1.2), (-1.6, -1), look["cap"], 10)


def pier_basalt(look, width, tall):
    """A bundle of basalt columns that step up into the arches, held by iron hoops. It spreads towards the foot."""
    sh, r, stone = Shape(), np.random.default_rng(int(tall) + 3), look["stone"]
    nx = max(3, round(width / 7.6))

    def column(x, z, h, w, grow, c, yaw):
        t = np.radians(yaw + 60 * np.arange(6))
        rows = [(-2, w, grow), (h * 0.55, w, 1 + (grow - 1) * 0.45), (h - 0.7, w, 1), (h, w * 0.8, 1)]
        sweep(sh, [[(x * f + math.cos(q) * v, y, z * f + math.sin(q) * v) for q in t] for y, v, f in rows], paint((shade(c, 0.93), c, shade(c, 1.2))))
    for i in range(nx):
        for j in range(-1, 2):
            x, z = (i - (nx - 1) / 2) * 7.4, j * 6.5 + (3.2 if i % 2 else 0) - 1.6
            column(x, z, tall + 4 - abs(j) * 5 - r.uniform(0, 4), 4.4, 1 + 0.1 * tall / 100, pick(stone, i, j, 9), 0)
    for k in range(10):  # slimmer columns round the outside, broken off at many heights
        a = k * 0.63
        column(math.cos(a) * (width / 2 + 3.4), math.sin(a) * 11.5, tall * r.uniform(0.25, 0.86), r.uniform(1.8, 2.8), 1 + 0.12 * tall / 100, pick(stone, k, 4), k * 17)
    for y, k in ((tall - 16, 1), (tall - 50, 1.05)):
        q = [(math.cos(t) * (width / 2 + 3.6) * k, y + 0.5 * math.sin(3 * t), math.sin(t) * 13.4 * k) for t in np.linspace(0, 2 * math.pi, 15)]
        tube(sh, q, 0.55, (look["trim"], shade(look["trim"], 1.3)), 4)
    return sh


def reef():
    """The rubble collar of a pier in the sea: wet rock heaped round one end of it, weed at the water line. Origin: sea level.
    It narrows again below, so in deep water it reads as growth on the pier."""
    sh, stone, weed = Shape(), (0x4F565C, 0x5D646A, 0x434A50), (0x4F6B45, 0x3F5A40)
    r = np.random.default_rng(17)
    w = r.uniform(0.85, 1.15, 10)
    sweep(sh, [[(math.cos(a) * q * g, y + 0.4 * math.sin(3 * a), math.sin(a) * q * g) for a, g in zip(np.arange(10) * math.pi / 5, w)] for q, y in ((3, -16), (6.5, -10), (8, -4), (7.4, -1), (6.6, 0.6), (4, 2.2))],
          lambda k, i: pick(weed, i, k) if k == 3 else pick(stone, k, i))
    for k in range(11):
        a, s = k * 2.4, 2.2 + 2.6 * ((k * 0.618) % 1)
        boulder(sh, (math.cos(a) * (5 + k % 3), -1.6 + 0.35 * (k % 4), math.sin(a) * (5 + k % 3)), (s * 1.2, s * 1.05, s), pick(stone, k, 3), k + 5, 6)
        if k % 2:
            boulder(sh, (math.cos(a) * (5.6 + k % 3), -1.1, math.sin(a) * (5.6 + k % 3)), (s * 1.3, 1.6, s * 1.1), weed[k % 4 // 2], k + 30, 7)
    return sh


# ---------------------------------------------------------------- features that belong to one place
def ice_drops(sh, points, color=0x9CC6DE):
    """points: (x, y, z, length)."""
    for k, (x, y, z, long) in enumerate(points):
        w = 0.35 + long * 0.07
        lathe(sh, (x, y, z), ((0.04, -long), (w * 0.55, -long * 0.45), (w, 0.2)), 4, (shade(color, 1.1), color), k * 31)


def cable_bridge(path, look, towers):
    """Frostveil's big ropes: from the ground, over both towers, with hangers down to the deck, and the ice on them."""
    sh, (s0, s1), rope = Shape(), towers, look["trim"]
    r = np.random.default_rng(8)
    for side in (-1, 1):
        def u(s, side=side):
            return side * (path.get("right", s) + 1.6)

        def high(s):
            w = (s - s0) / (s1 - s0)
            line = path.get("y", s0) * (1 - w) + path.get("y", s1) * w
            return line + 8 + 34 * (2 * w - 1) ** 2 - path.get("y", s)
        row = np.linspace(s0, s1, 25)
        for o in (-0.55, 0.55):  # two ropes laid together
            tube(sh, [path.at(s, u(s) + o, high(s)) for s in row], 0.62, (rope, shade(rope, 0.86)), 5)
        for k, s in enumerate(row[1:-1]):
            sh.beam(path.at(s, u(s), high(s)), path.at(s, u(s), -2.4), 0.5, shade(rope, 0.92), 5)
            lathe(sh, path.at(s, u(s), high(s) - 1), ((0.6, 0), (1.5, 0.5), (1.4, 1.5)), 6, shade(rope, 0.78))
            path.block(sh, s - 0.8, s + 0.8, u(s) * 1.05, u(s) * 0.85, -3.6, -1.9, look["wood"][k % 3])
            if k % 3 == 0:
                boulder(sh, path.at(s, u(s), high(s) + 0.4), (4.2, 1.5, 3.2), look["cap"], k, 6)
            ice_drops(sh, [(*path.at(s + d, u(s) * 0.93, -2), r.uniform(1.6, 6.5)) for d in (2.2, 4.2, 6.0)])
        for s, out in ((s0, -1), (s1, 1)):  # back stays to the banks
            end = min(max(s + out * 34, 2), path.length - 2)
            foot = path.at(end, u(end) + side * 5, 0)
            foot[1] = prop_tools.ground(foot[0], foot[2]) + 1
            for o in (-0.55, 0.55):
                tube(sh, [path.at(s, u(s) + o, high(s)), foot + (o, 1, 0)], 0.62, rope, 6)
            boulder(sh, foot - (0, 3, 0), (8, 6, 7), look["stone"][1], 3 + side)
            boulder(sh, foot + (1.5, -3, 3), (5, 4, 5), look["stone"][0], 7 + side)
            boulder(sh, foot + (0, 2.6, 0), (5.4, 1.4, 5), look["cap"], 3)
    return sh


def cable_tower(look, half, below, above=42):
    """Two raking legs of lashed logs under snow caps. The deck passes between them at height `below`."""
    sh, wood, tall, dark = Shape(), look["wood"], below + above, look["dark"]
    for side in (-1, 1):
        for z in (-1, 1):
            foot, top = np.array((side * (half + 8), -3, z * 8)), np.array((side * (half + 1.6), tall, z * 1.6))
            tube(sh, [foot + (top - foot) * k for k in (0, 0.3, 0.65, 1.03)], (1.9, 1.75, 1.55, 1.3), lambda k, i, z=z: pick(wood, k, i // 2, z), 8)
            sh.beam(foot + (top - foot) * 0.08 + (side * 1.8, 0, 0), foot + (top - foot) * 0.45 + (side * 1.6, 0, 0), 1.3, wood[2], 6)  # a splint
            for k in (0.12, 0.42, 0.72):
                coil(sh, foot + (top - foot) * k - (0, 0.8, 0), 1.85 - 0.3 * k, 3, 0.55, look["trim"], 8)
        for y in np.arange(below - 6, tall - 4, 15):
            k, j = 1 - y / tall, 1 - (y + 15) / tall
            x = side * (half + 1.6 + 6.4 * k)
            tube(sh, ((x, y, -3.4 - 6.4 * k), (x, y, 3.4 + 6.4 * k)), 0.95, dark, 6)
            if y + 15 < tall:
                sh.beam((x, y, -1.6 - 6.4 * k), (side * (half + 1.6 + 6.4 * j), y + 15, 1.6 + 6.4 * j), 0.9, wood[1], 5)
        coil(sh, (side * (half + 1.6), tall - 4.5, 0), 2.6, 5, 0.95, look["trim"], 9)
        boulder(sh, (side * (half + 1.6), tall + 0.8, 0), (8, 3.4, 7.4), look["cap"], 50 + side, 9)
    for y, t in ((tall - 6, 1.6), (below + 21, 1.3)):  # crossbeams with carved, upturned ends
        tube(sh, [(x, y + v, 0) for x, v in ((-half - 11, 3.4), (-half - 8, 0.6), (-half * 0.4, 0), (half * 0.4, 0), (half + 8, 0.6), (half + 11, 3.4))], (t * 0.45, t * 0.9, t, t, t * 0.9, t * 0.45), lambda k, i: pick(wood, k, i // 3), 8)
        for x, w in ((-half * 0.62, half * 0.7), (half * 0.1, half * 0.6), (half * 0.72, half * 0.5)):
            boulder(sh, (x, y + t * 0.75, 0), (w, 1.5, 3), look["cap"], int(x) + 60, 9)
    for side in (-1, 1):
        tusk(sh, [(side * (half + 9), tall - 5, 0), (side * (half + 14), tall - 3, 0), (side * (half + 17), tall + 3, 0), (side * (half + 15.5), tall + 11, 0), (side * (half + 11), tall + 16, 0)], 1.9, 0xB9AE98, 8)
        tusk(sh, [(side * (half + 8), below + 22, 0), (side * (half + 12), below + 22.6, 0), (side * (half + 14), below + 26, 0)], 1.1, 0xA99D86, 7)
        sh.beam((side * (half + 1), tall - 8, 0), (side * half * 0.35, below + 22, 0), 1.4, dark, 6)
        x = side * (half - 3)  # iron claws for the lights
        sh.beam((x, below + 20.4, 0), (x, below + 17.4, 0), 0.4, look["trim"], 5)
        for k in range(3):
            c, d = math.cos(2.1 * k), math.sin(2.1 * k)
            tube(sh, ((x, below + 17.6, 0), (x + c * 1.5, below + 16.4, d * 1.5), (x + c * 1.6, below + 13.8, d * 1.6)), (0.2, 0.18, 0.08), dark, 4)
    ice_drops(sh, [(x, below + 19.9, 0.3 * (-1) ** k, 1.6 + (x * 7 % 3)) for k, x in enumerate(np.linspace(-half + 6, half - 6, 9))])
    return sh


def bunting(colors, wide, drop, n, size):
    """A string of small cloth flags `wide` studs long, hung by its two ends at the origin's height."""
    sh, line = Shape(), sag((-wide / 2, 0, 0), (wide / 2, 0, 0), drop, n)
    tube(sh, line, 0.12, 0x6B5D4C, 3)
    for k, (a, b) in enumerate(zip(line, line[1:])):
        p, q = a + (b - a) * 0.12, a + (b - a) * 0.88
        m = (p + q) / 2 - (0, size, 0)
        sh.hull([v + (0, 0.05, z) for v in (p, q) for z in (-0.07, 0.07)] + [m + (d, 0.3 * (k % 2), z + 0.3 * (-1) ** k) for d in (-size * 0.3, size * 0.3) for z in (-0.07, 0.07)], colors[k % len(colors)])
    return sh


def shingles(sh, place, courses, long, tones, wide=3.2, thick=0.45):
    """Overlapping wooden courses with an uneven eave. place(t, w, up): t along the roof, w from eave (0) to ridge (1)."""
    n = max(2, round(long / wide))
    for c in range(courses):
        for k in range(-(c % 2), n):
            t0, t1 = (min(max((k + e + 0.5 * (c % 2)) * long / n, 0), long) for e in (0.02, 0.98))
            if t1 - t0 > 0.4:
                low, high = c / courses - pick((0, 0.03, 0.05), k, c), min(1, (c + 1.25) / courses)
                sh.hull([place(t, w, up) for t in (t0, t1) for w, up in ((low, thick + 0.35), (low, 0.3), (high, 0), (high, thick))], shade(pick(tones, k, c), pick((1, 0.94, 1.06), c, k, 1)))


def roofed(path, look, s0, s1):
    """A shingled roof on posts over part of a timber bridge."""
    sh, half, wood, dark = Shape(), path.get("left", s0), look["wood"], look["dark"]
    eave, ridge, cap = 13, 24, look["cap"]
    row = np.linspace(s0, s1, max(2, round((s1 - s0) / 11)) + 1)
    for s in row:
        for side in (-1, 1):
            x = side * (half - 1.2)
            tube(sh, [path.at(s, x, -2.6), path.at(s, x, 6), path.at(s, x, eave + 0.5)], (0.95, 0.82, 0.78), lambda k, i: shade(dark, 1 + 0.1 * (i % 2)), 8)
            sh.box(path.at(s, x, 0.7), (2.4, 1.4, 2.4), wood[1], path.yaw(s), top=0.85)
            tube(sh, [path.at(s, x, eave - 5.5), path.at(s, side * (half - 3.4), eave - 2.4), path.at(s, side * (half - 7.4), eave + 0.2)], 0.45, wood[1], 5)
            sh.beam(path.at(s, side * (half + 2.6), eave - 1.2), path.at(s, 0, ridge - 1.4), 1, wood[0])
            sh.beam(path.at(s, 0, eave + 2.4), path.at(s, side * half * 0.45, eave + 5.4), 0.7, wood[2])
        sh.beam(path.at(s, -half - 0.6, eave), path.at(s, half + 0.6, eave), 1.3, wood[1])
        sh.beam(path.at(s, 0, eave), path.at(s, 0, ridge - 2), 1, wood[2])
    long = s1 - s0 + 6
    for side in (-1, 1):
        x = side * (half - 1.2)
        for p, q in zip(row, row[1:]):
            sh.beam(path.at(p, x, eave), path.at(q, x, eave), 1.2, wood[0])
            for d, e in ((p, 1), (q, -1)):
                sh.beam(path.at(d, x, eave - 4), path.at(d + e * 3.6, x, eave), 0.6, wood[2])
        shingles(sh, lambda t, w, up, side=side: path.at(s0 - 3 + t, side * (half + 3.6) * (1 - w), eave - 1.2 + (ridge - eave + 1.2) * w + up), 5, long, (cap, shade(cap, 0.88), shade(cap, 1.1)), 4.4)
    bar(path, sh, np.linspace(s0 - 3.6, s1 + 3.6, max(2, round(long / 12)) + 1), lambda s: 0, ridge + 0.6, 2.6, 1.4, (dark, shade(dark, 1.14)))
    for s in (s0 - 3.4, s1 + 3.4):  # barge boards and a finial at each gable
        for side in (-1, 1):
            sh.beam(path.at(s, side * (half + 4), eave - 1), path.at(s, 0, ridge + 0.4), 1, dark)
        lathe(sh, path.at(s, 0, ridge), ((0.6, 0), (0.8, 1.2), (0.4, 2), (0.65, 2.7), (0.05, 4)), 8, look["flag"])
    return sh


def shelter(look, half):
    """Hollowfen's gate over the deck: two leaning posts, a crooked roof and the cages of its lamps. Returns it, its hanging
    moss, and where the lights go."""
    sh, moss, wood, dark, lights = Shape(), Shape(), look["wood"], look["dark"], []
    for side in (-1, 1):
        tube(sh, ((side * (half + 3.2), -14, 0), (side * (half + 1.8), -2, 0.6), (side * (half + 1.2), 8, -0.4), (side * (half - 0.6), 19, side * 0.8)), (1.6, 1.35, 1.15, 0.95), lambda k, i: pick(wood, k, i // 2), 8)
        tube(sh, ((side * (half + 1.6), 4, 0), (side * (half + 2.2), 4.6, 4), (side * (half + 1), 6.4, 7.4)), (0.6, 0.4, 0.12), dark, 5)
        for z in (-1, 1):
            tube(sh, ((side * (half + 1.4), -3, z * 9), (side * (half + 1.6), 6, z * 5.4), (side * half, 14, z)), (0.8, 0.66, 0.6), wood[1], 6)
        tube(sh, ((side * half, 10.5, 0), (side * half * 0.82, 15, 0), (side * half * 0.5, 18, 0)), 0.55, dark, 6)
        for x, d in ((half * 0.55, 3.4), (half * 0.2, 5)):
            at = (side * x, 15 - d, 0)
            lights.append(at)
            sh.beam((side * x, 17.6, 0), (side * x, 16.6 - d, 0), 0.24, dark, 5)
            reed_cage(sh, at, dark, 6)
        for x, d, z in ((half * 0.8, 4.5, 5.6), (half * 0.38, 3, 6), (half * 0.62, 3.8, -5.8), (half * 0.18, 3.4, -6.4), (half * 0.98, 2.6, 6.2)):
            for k in range(3):  # strands of three lengths side by side
                lathe(moss, (side * x + k - 1, 18.4 - 0.2 * k, z), ((0.05, -d * (1 - 0.22 * k)), (0.42, -d * 0.45), (0.6, 0.1)), 5, (look["cap"], shade(look["cap"], 0.84)), k * 40)
    tube(sh, ((-half - 3.4, 18.6, 0), (0, 17.8, 0), (half + 3.8, 17.6, 0)), (0.9, 1.05, 0.85), wood[2], 8)
    for z in (-6.6, 6.6):
        sh.beam((-half - 3.6, 18.6, z), (half + 4.4, 17.8, z), 0.8, wood[0], 6)
    for side in (-1, 1):  # crooked horns at both ends of the ridge
        x = side * (half + 4)
        tusk(sh, [(x, 25.6, 0), (x + side * 4, 27, 0.6), (x + side * 6.4, 30.6, 0.2), (x + side * 5, 34.6, -0.8)], 1.2, dark, 7)
        tusk(sh, [(x + side * 2.4, 26.4, 0), (x + side * 4, 25, 1.4), (x + side * 6.4, 25.4, 2.2)], 0.5, dark, 5)
    long = 2 * half + 9
    for side in (-1, 1):
        def place(t, w, up, side=side):
            lean = t / long
            return -half - 4 + t, 18.4 - 0.7 * lean + (7.4 - 1.3 * lean + 0.5 * math.sin(t * 0.5)) * w + up, side * (8.6 - 0.9 * lean) * (1 - w)
        shingles(sh, place, 4, long, (wood[0], wood[1], shade(wood[0], 0.85), shade(look["cap"], 0.8)), 3)
    tube(sh, [(x, 26.4 - 0.036 * (x + half + 4), 0) for x in np.linspace(-half - 4.4, half + 5.4, 6)], 0.95, lambda k, i: shade(look["cap"], 0.9 + 0.1 * ((k + i) % 2)), 7)
    return sh, moss, lights


BANNER_AT = {  # on the gate post's own axes: over the deck's edge, or on the outer side where something hangs already
    "Verdant Valley": (3.9, 14.6, 0.1), "Ethereal Scape": (-3.9, 12.9, 0), "Azure Coast": (4.4, 13.1, 0), "Stormreach": (4.2, 13.2, 0), "Emberfall": (4.3, 12.4, 0), "Sunscar": (4.6, 13.8, 0),
}


def gate_post(biome):
    """One post of a bridge gate, in the style of the biome's lamps. +X points at the deck. Returns the shape, where its light
    goes and at what scale."""
    look, sh = LOOK[biome], Shape()
    stone, trim, cap, dark, around = look["stone"], look["trim"], look["cap"], look["dark"], np.linspace(0, 2 * math.pi, 13)
    x, y, z = BANNER_AT[biome]
    d = 1 if x > 0 else -1
    if biome != "Verdant Valley":  # the arm that carries the banner, with a brace and a barbed end
        sh.beam((0, y + 0.25, z), (x + 1.2 * d, y + 0.25, z), 0.55, trim, 6)
        tusk(sh, [(x + 1 * d, y + 0.25, z), (x + 2.2 * d, y + 0.7, z), (x + 2.9 * d, y + 1.9, z)], 0.36, shade(trim, 1.25))
        sh.beam((1.2 * d, y - 3, z), (x * 0.62, y + 0.1, z), 0.34, trim, 5)
    if biome == "Verdant Valley":  # an oversized leaning post with a horned beam, bound in iron
        wood = look["wood"]
        for w, y0, h in ((5.6, -9, 10), (4.8, 1, 1.5)):
            chip(sh, (0, y0 + h / 2, 0), (w, h, w), stone[0 if h > 5 else 1], bevel=0.6)
        tube(sh, ((-0.3, 1, 0), (-0.5, 8, 0), (0, 16, 0), (0.9, 21.5, 0)), (2.1, 1.75, 1.6, 1.3), lambda k, i: shade(dark, 1.06 + 0.14 * (i % 2)), 8)
        for q, w in ((2.6, 2.3), (8.4, 2), (13, 1.95)):
            lathe(sh, (-0.35, q, 0), ((w - 0.4, 0), (w, 0.15), (w, 1), (w - 0.4, 1.15)), 8, trim)
            for a in np.arange(4) * math.pi / 2 + 0.4:
                tusk(sh, [(-0.35 + math.cos(a) * (w - 0.1), q + 0.6, math.sin(a) * (w - 0.1)), (-0.35 + math.cos(a) * (w + 1), q + 0.8, math.sin(a) * (w + 1))], 0.3, shade(trim, 1.4), 4)
        tube(sh, ((-5, 16.6, 0), (-2.6, 15.7, 0), (2, 15.6, 0), (6.4, 16.2, 0)), (1, 1.15, 1.1, 0.8), lambda k, i: pick(wood, k, i // 2), 8)
        for a, b in ((-4.6, -1), (6.2, 1)):  # the beam ends in tusks
            tusk(sh, [(a, 16.4, 0), (a + 1.8 * b, 17, 0), (a + 3 * b, 18.8, 0), (a + 2.8 * b, 21, 0)], 0.85, 0xBFB08E, 7)
        tube(sh, ((0, 10.4, 0), (1.6, 13, 0), (4, 15.2, 0)), (0.7, 0.6, 0.5), wood[1], 6)
        for z0 in (-1, 1):  # a steep shingled hood
            sh.hull([(-3.4, 20.3, z0 * 3), (4.6, 21.1, z0 * 3), (-3.1, 20.8, z0 * 3), (4.3, 21.6, z0 * 3), (-2.6, 24.2, 0), (4.4, 26, 0), (-2.4, 23.6, 0), (4, 25.2, 0)], shade(cap, 1 if z0 > 0 else 0.86))
        tusk(sh, [(3.6, 25.4, 0), (5.4, 26.6, 0), (6.4, 28.8, 0)], 0.6, look["flag"], 6)
        cage(sh, (-3.4, 11.7, 0), look)
        return sh, (-3.4, 11.7, 0), 1
    if biome == "Ethereal Scape":
        for w, y, h in ((5.2, -8, 9), (4.6, 1, 1.4), (4, 2.4, 1)):
            chip(sh, (0, y + h / 2, 0), (w, h, w), stone[1 if h > 5 else 2], bevel=0.35)
        for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):  # a cluster of shafts
            lathe(sh, (x * 0.85, 0, z * 0.85), ((0.85, 3.2), (0.62, 4.2), (0.58, 13), (0.9, 14)), 8, (stone[2], stone[0], stone[2]))
            lathe(sh, (x * 1.5, 15, z * 1.5), ((0.5, 0), (0.42, 0.7), (0.04, 2.4)), 6, (stone[1], trim))
        lathe(sh, (0, 0, 0), ((0.9, 3), (0.9, 14)), 6, stone[1])
        for y in (5.2, 9.4, 13.4):
            lathe(sh, (0, y, 0), ((1.7, 0), (1.95, 0.15), (1.95, 0.55), (1.7, 0.7)), 8, trim, 22.5)
        chip(sh, (0, 14.6, 0), (4, 1, 4), stone[2], bevel=0.3)
        lathe(sh, (0, 15, 0), ((1.5, 0), (1.7, 0.5), (0.8, 3), (0.06, 8)), 8, (trim, stone[0], stone[2]), 22.5)
        tube(sh, [(1, 11.6, 0), (2.6, 14.6, 0), (5, 16.6, 0), (7.6, 16.6, 0), (9.2, 15.2, 0), (9, 13.8, 0), (8.1, 13.7, 0)], (0.55, 0.5, 0.44, 0.38, 0.3, 0.2, 0.1), (trim, shade(trim, 1.2)), 6)
        tube(sh, ((1.4, 10, 0), (3.4, 11.6, 0), (4.6, 13.8, 0), (4.2, 15.8, 0)), (0.3, 0.3, 0.24, 0.16), trim, 5)
        return sh, (7.6, 16.4, 0), 1
    if biome == "Azure Coast":
        lathe(sh, (0, 0, 0), ((3.6, -10), (3.5, 3), (3.1, 3.6), (2.5, 3.8)), 10, (stone[1], stone[2], stone[1]))
        lathe(sh, (0, 0, 0), ((2.5, 3.6), (2.3, 7), (2.24, 8.4), (2.1, 11), (1.95, 13.4), (2.5, 14)), 12, lambda k, i: trim if k == 1 else shade(stone[0], 0.95 + 0.06 * ((i + k) % 2)))
        chip(sh, (2.25, 5.4, 0), (0.5, 3.2, 1.6), cap, bevel=0.15)
        chip(sh, (2.35, 7.2, 0), (0.6, 0.5, 2.2), stone[1], bevel=0.12)
        lathe(sh, (0, 13.8, 0), ((2.4, 0), (3.2, 0.3), (3.2, 0.8), (2, 0.9)), 12, (stone[1], stone[2], stone[1]))
        for k, t in enumerate(around[:-1]):
            c, d = math.cos(t), math.sin(t)
            sh.beam((c * 2.95, 14.5, d * 2.95), (c * 2.95, 15.7, d * 2.95), 0.2, trim)
            if k % 2:
                sh.beam((c * 2, 14.5, d * 2), (c * 2, 19, d * 2), 0.32, trim)
        tube(sh, [(math.cos(t) * 2.95, 15.7, math.sin(t) * 2.95) for t in around], 0.14, trim, 4)
        lathe(sh, (0, 18.8, 0), ((2.3, 0), (3.2, 0.1), (3.2, 0.5), (2, 1.9), (0.8, 2.8), (0.25, 3.1)), 12, lambda k, i: cap if (i // 2 + k) % 2 else shade(cap, 1.14))
        sh.beam((0, 21.6, 0), (0, 28, 0), 0.32, trim, 6)
        for a in np.radians((45, 135, 225, 315)):  # harpoon barbs under the gallery
            c, d = math.cos(a), math.sin(a)
            tusk(sh, [(c * 2.2, 12.6, d * 2.2), (c * 3.8, 13, d * 3.8), (c * 4.6, 14.6, d * 4.6)], 0.42, trim, 5)
        lathe(sh, (0, 27.8, 0), ((0.1, 0), (0.45, 0.4), (0.1, 0.9)), 6, look["flag"])
        return sh, (0, 16.7, 0), 1.7
    if biome == "Stormreach":
        for k, (w, y, h) in enumerate(((5.6, -9, 10), (5, 0.8, 4), (4.4, 4.6, 3.4), (3.7, 7.8, 3))):
            chip(sh, (0, y + h / 2, 0), (w, h, w + 0.8), pick(stone, k, 2), (3, -4, 5, -2)[k], bevel=0.45, top=0.92)
        for y, w in ((3.9, 5.2), (10.2, 4)):
            chip(sh, (0, y, 0), (w, 0.9, w + 0.8), trim, bevel=0.12)
            for z in (-1.3, 0, 1.3):
                sh.cylinder((w / 2, y, z), 0.22, 0.25, shade(trim, 1.4), 6, 0.14, roll=-90)
        lathe(sh, (0, 0, 0), ((0.95, 10.4), (0.75, 12), (0.6, 17.6)), 8, (trim, shade(trim, 1.12)))
        for y, r in ((13, 1.7), (14.1, 1.5), (15.2, 1.3), (16.3, 1.1)):
            lathe(sh, (0, y, 0), ((0.6, 0), (r, 0.2), (r * 0.84, 0.55), (0.6, 0.7)), 10, cap)
        for t in np.radians((45, 135, 225, 315)):
            c, d = math.cos(t), math.sin(t)
            tube(sh, ((0, 17.2, 0), (c * 2.3, 18.4, d * 2.3), (c * 2.8, 21, d * 2.8), (c * 2, 23.8, d * 2), (c * 0.7, 25.4, d * 0.7)), (0.4, 0.38, 0.32, 0.24, 0.1), trim, 5)
        tube(sh, [(math.cos(t) * 2.75, 21, math.sin(t) * 2.75) for t in around], 0.18, cap, 4)
        tusk(sh, [(0, 24, 0), (0.3, 27, 0), (-0.3, 28.6, 0), (0.2, 32, 0)], 0.42, cap, 6)
        for a, k in ((0, 1), (math.pi, 1), (math.pi / 2, 0.7), (-math.pi / 2, 0.7)):  # raked fins of slate
            c, e = math.cos(a), math.sin(a)
            sh.hull([(c * u + e * w, v, e * u - c * w) for u, v in ((1.5, -4), (3.6, -4), (3.8, 1), (4.8, 9 * k), (1.6, 5.5 * k)) for w in (-0.4, 0.4)], stone[1])
        tube(sh, ((1.9, 8.6, 1.4), (1.2, 11.6, 0.9), (0.8, 15, 0.4)), 0.16, cap, 5)
        return sh, (0, 21.2, 0), 1.7
    if biome == "Emberfall":
        for k, (x, z, r, h) in enumerate(((0, 0, 2.4, 14), (0.4, 4, 2.1, 10), (0.2, -4, 2.1, 12.4), (-3.4, 1.8, 1.9, 6), (-3.2, -2, 1.9, 8.2), (-1.4, 6.2, 1.5, 4.4), (-1.6, -6, 1.5, 5.6), (2.3, 2.4, 1.1, 6.6))):
            c = stone[k % 3]
            lathe(sh, (x, 0, z), ((r, -10), (r * 0.98, h * 0.4), (r * 0.95, h - 0.4), (r * 0.76, h)), 6, (c, shade(c, 1.08), shade(c, 1.22)), 30 * (k % 2))
        for y in (4, 9.4):
            tube(sh, [(math.cos(t) * 3.2 - 0.6, y, math.sin(t) * 5.6) for t in np.linspace(-1.35, 1.35, 7)], 0.42, cap, 4)
        for t in np.radians((45, 135, 225, 315)):
            c, d = math.cos(t), math.sin(t)
            tube(sh, ((c * 1.5, 13.4, d * 1.5), (c * 2.9, 14.6, d * 2.9), (c * 3.2, 16.8, d * 3.2), (c * 4.4, 18.8, d * 4.4), (c * 4, 19.8, d * 4)), (0.45, 0.42, 0.36, 0.28, 0.1), trim, 5)
        lathe(sh, (0, 0, 0), ((1, 13.6), (1.6, 14.6), (2.6, 15.6), (3.7, 17), (4.1, 18.2), (4.3, 18.3), (4.3, 18.8), (3.7, 18.8), (3.2, 17.6), (0.5, 17.2)), 12,
              (trim, trim, shade(trim, 1.3), trim, trim, shade(trim, 1.4), shade(trim, 1.4), look["dark"], look["dark"]))
        for a in np.radians((0, 60, 120, 180, 240, 300)):  # fangs round the brazier
            c, d = math.cos(a), math.sin(a)
            tusk(sh, [(c * 2.6, 13.6, d * 2.6), (c * 4.6, 14.2, d * 4.6), (c * 5.8, 16.4, d * 5.8), (c * 5.9, 19.6, d * 5.9)], 0.62, shade(trim, 1.15), 5)
        for k in range(9):
            stone_at(sh, (math.cos(k * 0.7) * 2.1, 17.9, math.sin(k * 0.7) * 2.1), (1.7, 1.4, 1.6), (0x2B2222, 0x5A2A1C)[k % 2], k)
        return sh, (0, 18.2, 0), 1.6
    for k, (w, y, h) in enumerate(((6.8, -9, 12), (6, 3, 1.4), (5.2, 4.4, 3), (4.9, 7.4, 3))):  # Sunscar
        chip(sh, (0, y + h / 2, 0), (w, h, w + 0.8), stone[(k + 1) % 3], bevel=0.3, top=0.96)
    chip(sh, (0, 10.7, 0), (5.6, 0.7, 6.4), trim, bevel=0.15)
    chip(sh, (2.45, 6.8, 0), (0.6, 4, 2.4), look["dark"], bevel=0.1)
    lathe(sh, (2.6, 8.6, 0), ((0.3, 0), (1.3, 0.1), (0.9, 0.8), (0.1, 1.3)), 8, cap)
    for z in (-1.5, 1.5):
        lathe(sh, (2.75, 4.6, z), ((0.5, 0), (0.34, 0.5), (0.32, 3.4), (0.55, 4)), 8, stone[2])
    for x, z in ((-1.9, -2.2), (1.9, -2.2), (1.9, 2.2), (-1.9, 2.2)):
        lathe(sh, (x, 11, z), ((0.55, 0), (0.38, 0.5), (0.38, 3.3), (0.6, 4)), 8, stone[2])
    chip(sh, (0, 15.4, 0), (5.8, 0.9, 6.6), stone[1], bevel=0.22)
    for k in range(5):
        for x in (-2.95, 2.95):
            sh.box((x, 15.4, -2.4 + 1.2 * k), (0.3, 0.6, 0.6), trim if k % 2 else cap)
    lathe(sh, (0, 15.8, 0), ((2.3, 0), (2.5, 0.5), (2.1, 1.7), (1.2, 2.7), (0.4, 3.3), (0.16, 3.5)), 12, lambda k, i: cap if (i + k) % 2 else shade(cap, 0.88))
    lathe(sh, (0, 19.1, 0), ((0.12, 0), (0.45, 0.4), (0.3, 0.9), (0.05, 3.4)), 6, look["flag"])
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):  # crescent blades at the corners of the roof
        tusk(sh, [(x * 2.5, 15.8, z * 2.9), (x * 3.8, 16.6, z * 4.2), (x * 4.1, 18.6, z * 4.5), (x * 3.1, 20.6, z * 3.5)], 0.55, trim, 5)
    return sh, (0, 12.8, 0), 1.6


def awning(look):
    """Shade over one side of a long pier: the poles and ropes, and the striped cloth. +X points at the deck's middle."""
    sh, cloth, n, m = Shape(), Shape(), 7, 6
    for x, high in ((0.4, 11.6), (11, 14.6)):
        for z in (-6, 6):
            tube(sh, ((x, -3.6, z), (x + 0.15, 5, z), (x, high + 0.8, z)), (0.46, 0.4, 0.34), lambda k, i: shade(look["dark"], 1 + 0.12 * (i % 2)), 7)
            lathe(sh, (x, high + 0.7, z), ((0.3, 0), (0.5, 0.35), (0.06, 1.3)), 6, look["trim"])
            coil(sh, (x, high - 1, z), 0.4, 3, 0.26, look["cap"], 7)
        sh.beam((x, high, -6.6), (x, high, 6.6), 0.5, look["wood"][1], 6)
    line = [(0.4 + 10.6 * w / m, 11.7 + 3 * w / m - 1.1 * math.sin(math.pi * w / m)) for w in range(m + 1)]
    for k in range(n):
        z0, z1 = -6.6 + 13.2 * k / n, -6.6 + 13.2 * (k + 1) / n
        c = 0xD9C49A if k % 2 else look["flag"]
        sweep(cloth, [[(x, y + 0.3, z0), (x, y + 0.3, z1), (x, y + 0.12, z1), (x, y + 0.12, z0)] for x, y in line], lambda q, i, c=c: shade(c, 1 if q % 2 else 0.95))
        x, y = line[0]  # scalloped fringe
        cloth.hull([(x + d, y + 0.3, z) for d in (-0.1, 0.06) for z in (z0, z1)] + [(x + d, y - 1.1, (z0 + z1) / 2 + e) for d in (-0.1, 0.06) for e in (-0.5, 0.5)], shade(c, 0.9))
    return sh, cloth


# ---------------------------------------------------------------- crossings
STYLE = {  # what holds it up, pier spacing, rail, paving
    "Verdant Valley": ("timber", 30, rail_timber, False),
    "Hollowfen": ("timber", 34, lambda p, k, a, b: rail_timber(p, k, a, b, 0.55), False),
    "Frostveil": ("rope", 0, rail_rope, False),
    "Ethereal Scape": ("pointed", 36, lambda p, k, a, b: rail_baluster(p, k, a, b, True), True),
    "Azure Coast": ("round", 48, lambda p, k, a, b: rail_baluster(p, k, a, b, False), True),
    "Stormreach": ("iron", 54, rail_iron, True),
    "Emberfall": ("basalt", 66, rail_basalt, True),
    "Sunscar": ("stepped", 40, rail_sandstone, True),
}
RISE = {"pointed": 22, "round": 26, "stepped": 24}
# Pier heights made for each biome. A pier looks the same from its top down whatever its height, so few are needed.
SIZES = dict(VV=(44, 240), HF=(140, 290), FV=(26, 44, 68), ES=(44, 100), AC=(100,), SS=(140,), SR=(235,), EF=(185,))


def crossings(survey, land, only=()):
    """(name, biome, Path) for every run of bridge points the land leaves open."""
    out, filled = [], []
    roads = {k: np.array([(p[0] * SCALE, p[2] * SCALE, -p[1] * SCALE) for p in r["points"]]) for k, r in survey.places["roads"].items()}
    for key, road in survey.places["roads"].items():
        flags, i, found = [p[3] for p in road["points"]], 0, []
        while i < len(flags):
            j = i
            while flags[i] and j + 1 < len(flags) and flags[j + 1]:
                j += 1
            if flags[i]:
                j = JOIN.get((key, i), j)
                if j - i < 2:
                    filled.append((key, i, j))
                else:
                    found.append((i, j))
            i = j + 1
        for n, (i, j) in enumerate(found):
            name = f"{key}{n + 1 if len(found) > 1 else ''}"
            if only and name not in only:
                continue
            beside = BESIDE.get((key, i))
            path = Path(land, roads[key], i, j, road["width"] / 2 - 2, (roads[beside[0]], beside[1]) if beside else None, CLIMB_FROM.get((key, i)))
            u, v = ((np.round((w + build_land.HALF) / build_land.CELL)).astype(int) for w in (path.x, path.z))
            biome = build_land.BIOMES[int(np.bincount(survey.biome[v, u]).argmax())]
            out.append((name, biome, path))
    return out, filled


class Builder:
    def __init__(self, kit, land):
        self.kit, self.land = kit, land

    def put(self, name, shape, path, walls=None, **how):
        """A mesh made in world positions: stored round its own centre, so nothing is far from its origin."""
        v = np.array(shape.verts)
        o = np.round([(v[:, 0].min() + v[:, 0].max()) / 2, v[:, 1].min(), (v[:, 2].min() + v[:, 2].max()) / 2])
        shape.verts = [tuple(p) for p in v - o]
        if walls:
            how["solid"] = False
        self.kit.mesh(name, shape, seat="free", **how)
        if walls:
            self.kit.meshes[name]["walls"] = [np.round([*(p - o), *(q - o)], 2).tolist() for p, q in walls]
        self.kit.place(name, o[0], o[2], y=o[1])

    def shared(self, name, make, x, z, y, yaw, **how):
        if name not in self.kit.meshes:
            self.kit.mesh(name, make(), seat="free", **how)
        self.kit.place(name, x, z, yaw, y=y)

    def pier(self, prefix, make, path, s, top, width, code):
        """The shortest shared pier that reaches the ground, or DEEP under the sea."""
        need = path.get("y", s) + top - max(path.get("low", s), DEEP) + 5
        tall = next((h for h in SIZES[code] if h >= need), SIZES[code][-1])
        if tall < need - 5:
            print("PIER TOO SHORT", prefix, round(s), round(need), tall)
        x, y, z = path.at(s, (path.get("right", s) - path.get("left", s)) / 2, top)
        self.shared(f"{prefix}_{round(width)}_{tall}", lambda: make(width, tall), x, z, y - tall, path.yaw(s))

    def rubble(self, biome, x, z, scale):
        """Half-buried stones, drift and growth. None on steep ground, where they would hang. In the sea, a reef instead."""
        y, yaw = self.land.height(x, z), pick(range(0, 360, 24), x, z)
        if y < -1:
            self.shared("BR_REEF", reef, x, z, 0, yaw)
        elif y - min(self.land.lowest(x, z, 3.6 * scale), self.land.lowest(x, z, 2.2 * scale)) < min(1.7, 1.1 * scale):
            self.kit.place(footing(self.kit, biome), x, z, yaw, y=y - 0.15 * scale, scale=scale)

    def settle(self, biome, path, piers=(), open_end=False, wet=True):
        """Stones and growth where the deck's corners meet the road and where the piers enter the ground or the water."""
        for end, d in ((0, 1), (path.length, -1))[:1 if open_end else 2]:
            for side in (-1, 1):
                for q, scale in ((4, 0.9), (15, 1.25), (26, 1.05)):
                    s = end + d * q
                    if path.get("y", s) - path.get("low", s) < 12:
                        x, _, z = path.at(s, side * (path.get("right" if side > 0 else "left", s) + 1.5))
                        self.rubble(biome, x, z, scale)
        for s in piers:
            for side in (-1, 1):
                x, _, z = path.at(s, side * path.get("right" if side > 0 else "left", s) * 0.92)
                y = self.land.height(x, z)
                if path.get("y", s) - max(y, 0) > 9 and (wet or y > -1):
                    self.rubble(biome, x, z, 2.1)

    def bank(self, path, end, d):
        """The place nearest the gap, on this side, where the ground on both sides is still close under a gate post's foot."""
        for q in range(OVER, 5, -2):
            s = end + d * q
            feet = [path.at(s, side * (path.get("right" if side > 0 else "left", s) + 1.9)) for side in (-1, 1)]
            if all(p[1] - self.land.lowest(p[0], p[2], 2.5) < 8.5 for p in feet):
                return s
        return end + d * OVER

    def crossing(self, name, biome, path):
        look, (kind, want, rail, slabs) = LOOK[biome], STYLE[biome]
        code, width = look["code"], float(np.median(path.left + path.right))
        piers = np.array([]) if kind == "rope" else spans(path, want, 5 if kind == "timber" else 9)
        n, a = max(1, math.ceil(path.length / LONGEST - 0.02)), 0
        cut = np.linspace(0, path.length, n + 1)
        for k in range(n):
            sh, a, b = deck(path, look, a, cut[k + 1], slabs)
            if kind in ("timber", "rope"):
                frame_timber(sh, path, look, a, b, piers)
            elif kind == "iron":
                frame_iron(sh, path, look, a, b, piers)
            elif kind == "basalt":
                frame_basalt(sh, path, look, a, b, piers)
            else:
                frame_stone(sh, path, look, a, b, piers, RISE[kind], 9, kind, look["trim"] if kind != "stepped" else look["stone"][2])
            wings(sh, path, look, self.land, a, b)
            self.put(f"BR_{name}_DECK_{k + 1}", sh, path)
            self.put(f"BR_{name}_RAIL_{k + 1}", rail(path, look, a, b), path, guard(path, a, b))
            a = b
        stood = []
        for k, s in enumerate(piers):
            inner, tall = 0 < k < len(piers) - 1, path.get("y", s) - path.get("low", s)
            if kind == "timber":
                make, top = lambda w, h: bent(look, w, h, 0.6 if biome == "Hollowfen" else 0), -5
                if tall < 7:
                    continue  # its top would be under the ground
            elif not inner:
                continue
            elif kind == "iron":
                deep = float(np.clip((path.get("y", s) - path.get("mid", s)) * 0.7, 3.4, 13))
                make, top = lambda w, h: pier_slate(look, w, h), -deep - 0.4
            elif kind == "basalt":
                make, top = lambda w, h: pier_basalt(look, w, h), -4 - min(20, tall * 0.4)
            else:
                rise = min(RISE[kind], (piers[1] - piers[0] - 9) / 2 * (1.25 if kind == "pointed" else 1))
                if tall <= rise + 3:
                    continue
                make, top = lambda w, h: pier_stone(look, w, h, 9, look["trim"]), -THICK - 1.4 - rise
            self.pier(f"BR_{code}_{'BENT' if kind == 'timber' else 'PIER'}", make, path, s, top, width, code)
            stood.append(s)
        self.settle(biome, path, stood, wet=kind != "timber")
        self.extras(name, biome, path, piers, width / 2)

    def extras(self, name, biome, path, piers, half):
        look, code, kit = LOOK[biome], LOOK[biome]["code"], self.kit
        if biome in ("Verdant Valley", "Hollowfen"):
            count = max(1, round(path.length / 74))
            for k in range(count + 1):
                s, side = 6 + (path.length - 12) * k / count, 1 if k % 2 else -1
                x, y, z = path.at(s, side * (path.get("right" if side > 0 else "left", s) + 0.4), -3)
                kit.place(lamp(kit, biome, foot=False), x, z, path.yaw(s) + 90 * side, y=y)
        if biome not in ("Hollowfen", "Frostveil") and path.gap > 60 and not path.shared:
            post = f"BR_{code}_GATE"
            if post not in kit.meshes:
                shape, at, scale = gate_post(biome)
                kit.mesh(post, shape, seat="free")
                kit.fit(post, banner(kit, biome), BANNER_AT[biome])
                kit.fit(post, bell(kit) if biome == "Ethereal Scape" else light(kit, biome), at, scale=scale)
                if biome == "Azure Coast":
                    kit.mesh("BR_AC_PENNANT", pennant(look["flag"]), solid=False, anim="Sway")
                    kit.fit(post, "BR_AC_PENNANT", (0, 26.6, 0.2), 90)
            for s in (self.bank(path, 0, 1), *[path.length / 2] * int(path.gap > 300), self.bank(path, path.length, -1)):
                for side in (-1, 1):
                    x, y, z = path.at(s, side * (path.get("right" if side > 0 else "left", s) + 1.9))
                    kit.place(post, x, z, path.yaw(s) + (0 if side > 0 else 180), y=y)
        if name == "HK":
            s0, s1 = piers[len(piers) // 2 - 2], piers[len(piers) // 2 + 2]
            self.put("BR_HK_ROOF", roofed(path, look, s0, s1), path)
        if biome == "Hollowfen":
            if "BR_HF_SHELTER" not in kit.meshes:
                shape, moss, lights = shelter(look, half)
                kit.mesh("BR_HF_SHELTER", shape, seat="free")
                kit.mesh("BR_HF_SHELTER_MOSS", moss, solid=False, anim="Sway", pivot=(0, 18.2, 0))
                kit.fit("BR_HF_SHELTER", "BR_HF_SHELTER_MOSS")
                for side in (-1, 1):
                    kit.fit("BR_HF_SHELTER", banner(kit, biome), (side * (half - 2.4), 16.6, -9.2))
                for at in lights:
                    kit.fit("BR_HF_SHELTER", light(kit, biome), at)
            for s in np.linspace(path.length * 0.11, path.length * 0.9, 7):
                s = piers[np.argmin(np.abs(piers - s))]
                x, y, z = path.at(s)
                kit.place("BR_HF_SHELTER", x, z, path.yaw(s), y=y)
        if biome == "Frostveil":
            towers = (OVER + 14, path.length - OVER - 14)
            self.put(f"BR_{name}_ROPES", cable_bridge(path, look, towers), path, solid=False)
            for s in towers:
                feet = [path.at(s + d, w * (half + 8)) for d in (-8, 8) for w in (-1, 1)]
                need = max(path.get("y", s) - prop_tools.ground(q[0], q[2]) for q in feet) + 4
                tall = next(h for h in SIZES["FV"] if h >= need)
                tower = f"BR_FV_TOWER_{tall}"
                if tower not in kit.meshes:
                    kit.mesh(tower, cable_tower(look, half, tall), seat="free")
                    if "BR_FV_FLAGS" not in kit.meshes:
                        kit.mesh("BR_FV_FLAGS", bunting((0x3F6FA8, 0xB4553F, 0xC9A24E, 0x5E8A74, 0xA9A08C), 2 * half - 4, 3.4, 13, 2), solid=False, anim="Sway")
                    kit.fit(tower, "BR_FV_FLAGS", (0, tall + 33.6, 0.6))
                    for side in (-1, 1):
                        kit.fit(tower, banner(kit, biome), (side * half * 0.42, tall + 19.6, 0.9), scale=1.15)
                    for side in (-1, 1):
                        kit.fit(tower, light(kit, biome), (side * (half - 3), tall + 15.2, 0), side * 40, 1.15)
                x, y, z = path.at(s)
                kit.place(tower, x, z, path.yaw(s), y=y - tall)
                for q in feet:
                    self.rubble(biome, q[0], q[2], 1.7)
        if biome == "Sunscar" and len(piers) > 4 and path.gap > 200:
            if "BR_SS_POLES" not in kit.meshes:
                poles, cloth = awning(look)
                kit.mesh("BR_SS_POLES", poles, seat="free")
                kit.mesh("BR_SS_POLES_CLOTH", cloth, solid=False, anim="Sway", pivot=(5.7, 13.6, 0))
                kit.fit("BR_SS_POLES", "BR_SS_POLES_CLOTH")
            for k, s in enumerate(piers[2:-1:3]):
                side = 1 if k % 2 else -1
                x, y, z = path.at(s, side * (path.get("right" if side > 0 else "left", s) - 2.6))
                kit.place("BR_SS_POLES", x, z, path.yaw(s) + (0 if side > 0 else 180), y=y)


# ---------------------------------------------------------------- check and pictures
def solids(kit, name="BR_"):
    """The decks as they stand, for asking where a player's feet are."""
    out = []
    for p in kit.placements:
        if p["mesh"].startswith(name) and "_DECK_" in p["mesh"]:
            me, at = kit.meshes[p["mesh"]]["object"].data, p["at"]
            out.append((p["mesh"], BVHTree.FromPolygons([(v.co.x + at[0], v.co.y - at[2], v.co.z + at[1]) for v in me.vertices], [f.vertices for f in me.polygons])))
    return out


def network(land, kit, survey):
    """Proof that no road stops at a gap: walks three lanes of every road on the land and the decks, two studs at a time, and
    prints the greatest change of height in one step and how far under the surveyed road the ground ever is."""
    decks = solids(kit)

    def top(x, z):
        hits = [(land.height(x, z), "land")] + [(h.z, name) for name, t in decks if (h := t.ray_cast(Vector((x, -z, 3000)), Vector((0, 0, -1)))[0])]
        return max(hits)
    for key, road in survey.places["roads"].items():
        p = np.array([(q[0] * SCALE, q[2] * SCALE, -q[1] * SCALE) for q in road["points"]])
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))])
        s = np.arange(0, run[-1], 2.0)
        x, y, z = (np.interp(s, run, p[:, k]) for k in range(3))
        t, worst, under = np.arctan2(np.gradient(x), np.gradient(z)), (0,), 0
        for u in (3 - road["width"] / 2, 0, road["width"] / 2 - 3):
            got = [top(a - u * math.cos(w), b + u * math.sin(w)) for a, b, w in zip(x, z, t)]
            h = np.array([g[0] for g in got])
            k = int(np.abs(np.diff(h)).argmax())
            worst = max(worst, (round(float(abs(h[k + 1] - h[k])), 1), round(x[k]), round(h[k]), round(z[k]), got[k][1], got[k + 1][1]))
            under = max(under, float((y - h).max()))
        print(f"ROAD {key} {run[-1]:.0f} studs  greatest step in 2 studs {worst[0]} at {worst[1:]}  never more than {under:.1f} under the survey", flush=True)


def walk(land, kit, name, path, beyond=14):
    """Walks nine lines from the road, over the deck, to the road: samples with nothing underfoot, the largest change in
    half a stud and where (studs along, share of the half width), and the most the land stands above the deck."""
    decks = [t for _, t in solids(kit, f"{name}_DECK")]
    holes, worst, under, where = 0, 0, 0, None
    for lane in np.linspace(-0.95, 0.95, 9):
        last = None
        for s in np.arange(-14, path.length + beyond, 0.5):
            q = min(max(s, 0), path.length)
            a = path.get("turn", q)
            x, _, z = path.at(q, lane * path.get("right" if lane > 0 else "left", q)) + np.array([math.sin(a), 0, math.cos(a)]) * (s - q)
            ground = land.height(x, z)
            hits = [t.ray_cast(Vector((x, -z, 3000)), Vector((0, 0, -1)))[0] for t in decks]
            top = max((h.z for h in hits if h), default=-1e9)
            now = max(ground, top)
            holes += now < -1e8 or (0 < s < path.length and top < -1e8)
            if 3 < s < path.length - 3:
                under = max(under, ground - top)
            if last is not None and abs(now - last) > worst:
                worst, where = abs(now - last), (round(s), round(float(lane), 1))
            last = now
    return holes, worst, where, under


def views(kit, name, path):
    """From the side, from the bank, and from a player on the deck."""
    n, m = path.length, path.length / 2
    c = path.at(m)

    def rise(side, far):
        return max((prop_tools.ground(*path.at(m, side * n * far * k)[[0, 2]]) + 12 - c[1] * (1 - k)) / k for k in (0.4, 0.6, 0.8, 1))
    for far, tag in ((0.6, "side"), (0.3, "near")):
        side = min((1, -1), key=lambda w: rise(w, far))
        eye = path.at(m, side * n * far)
        eye[1] = max(rise(side, far), 12, c[1] - 25)
        kit.view(f"{name}_{tag}", eye, c - (0, 14, 0))
    kit.view(f"{name}_deck", path.at(max(n * 0.28, 4), 4, 8.5), path.at(min(n * 0.28 + 60, n), 0, 4))
    end = path.at(0, 0, 9) - np.array([math.sin(math.radians(path.yaw(0))), 0, math.cos(math.radians(path.yaw(0)))]) * 26
    kit.view(f"{name}_end", end, path.at(min(40, n), 0, 3))
    kit.view(f"{name}_under", path.at(m, path.get("right", m) + 30, -30), path.at(m - 30, 0, -6))


def main():
    argv, only, check = sys.argv, [], False
    if "--check" in argv:
        argv.remove("--check")
        check = True
    if "--only" in argv:
        k = argv.index("--only")
        while k + 1 < len(argv) and not argv[k + 1].startswith("--"):
            only.append(argv.pop(k + 1))
        argv[k] = "--no-export"
    kit = Set("bridges")
    survey = prop_tools._survey = build_land.Survey()
    land = Land(survey)
    build = Builder(kit, land)
    found, filled = crossings(survey, land, only)
    for name, biome, path in found:
        build.crossing(name, biome, path)
        if only:
            views(kit, name, path)
        line = f"CROSSING {name:4} {biome:15} gap {path.gap:5.0f}  width {path.left.mean() + path.right.mean():4.1f}  grade {path.grade:.2f}  off survey {np.abs(path.y - path.road)[2:-2].max():4.1f}  drop {(path.y - path.low).max():4.0f}"
        if check:
            line += "  holes {}  step in half a stud {:.2f} at {} of {:.0f}  land over deck {:.2f}".format(*(w := walk(land, kit, f"BR_{name}", path))[:3], path.length, w[3])
        print(line, flush=True)
    print("LAND IS UNBROKEN AT", filled)
    if check and not only:
        network(land, kit, survey)
    for name, m in kit.meshes.items():
        print("MESH", name, m["triangles"], sum(p["mesh"] == name for p in kit.placements))
    kit.finish()


if __name__ == "__main__":
    main()
