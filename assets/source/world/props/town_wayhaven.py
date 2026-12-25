"""Wayhaven, Verdant Valley: the first town players see. Cream plaster and dark timber under red tile, round a compass-rose
square. Skyline: the Waytower, with a compass dial on each side. Shop: the Surveyors Guild, the one blue roof.

This file also holds the building parts the other north towns import (town_bellmeadow, town_rimeford, town_highwatch).
Buildings face +Z. Local Y = 0 is the ground at the door; every stone footing runs well below that so nothing floats.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import prop_tools
from prop_tools import ROOT, Set, Shape, ground, turn
from cover_tools import frond
from cover_verdant_valley import bloom, clump, limb, mass, oak


# ---------------------------------------------------------------- parts
def shade(color, k):
    return sum(min(255, int((color >> n & 255) * k)) << n for n in (16, 8, 0))


def lathe(s, at, rings, color, sides=8, yaw=0, step=None):
    """Closed solid turned round Y. rings are (radius, y) from bottom to top. color: one, or a function of (ring, side).
    step alternates the radius of every second point, for petals and fluting."""
    n, pts, faces, cols = len(rings), [], [], []
    for r, y in rings:
        for k in range(sides):
            a = math.radians(yaw) + 2 * math.pi * (k + 0.5) / sides
            q = max(r, 0.02) * (step if step and k % 2 else 1)
            pts.append((at[0] + math.sin(a) * q, at[1] + y, at[2] + math.cos(a) * q))
    pick = color if callable(color) else lambda i, k: color
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces += [(a, b, b + sides), (a, b + sides, a + sides)] if step else [(a, b, b + sides, a + sides)]
            cols += [pick(i, k)] * (2 if step else 1)
    for i, up in ((0, False), (n - 1, True)):  # ends as fans: a petalled outline is not convex
        pts.append((at[0], at[1] + rings[i][1], at[2]))
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, len(pts) - 1) if up else (b, a, len(pts) - 1))
            cols.append(pick(max(i - 1, 0) if up else 0, k))
    return s.poly(pts, faces, cols)


def tiled(r, length, profile, colors, trim, thick, wide, course, sides=(1, -1)):
    """roof() in single tiles: every one a little askew, so the eave and each course end unevenly."""
    rng, half = np.random.default_rng(int(length * 10)), length / 2
    for side in sides:
        for i, ((z0, y0), (z1, y1)) in enumerate(zip(profile, profile[1:])):
            run = math.hypot(z1 - z0, y1 - y0)
            uz, uy, nz, ny = (z1 - z0) / run, (y1 - y0) / run, (y1 - y0) / run, (z0 - z1) / run  # up the slope, and out of it

            def at(t, o):
                return z0 + uz * t + nz * o, y0 + uy * t + ny * o
            rows, n = max(1, round(run / course)), max(2, round(length / wide))
            for j in range(rows):
                edge = np.concatenate([[-half], -half + (np.arange(n) + (0.5 if j % 2 else 1)) * length / n, [half]])
                for x0, x1 in zip(edge, edge[1:]):
                    if x1 - x0 < 0.05:
                        continue
                    low, lift = j * run / rows - rng.uniform(0, 0.4), rng.uniform(0, 0.16)
                    cut = [at(low, 0), at((j + 1) * run / rows, 0), at((j + 1) * run / rows, thick * 0.35), at(low, thick + lift)]
                    tone = shade(colors[int(rng.integers(len(colors)))], 0.87 if rng.uniform() < 0.07 else rng.uniform(0.96, 1.04))
                    r.hull([(x, y, z * side) for x in (x0, x1) for z, y in cut], tone)
            for x in (-half, half):
                r.hull([(x + e, y, z * side) for e in (-0.35, 0.35) for z, y in (at(0, -0.45), at(0, thick + 0.3), at(run, -0.45), at(run, thick + 0.3))], trim)
            if i == 0:
                for x in np.linspace(-half + 1.4, half - 1.4, max(2, round(length / max(3, wide * 0.9)))):
                    r.hull([(x + e, y, z * side) for e in (-0.28, 0.28) for z, y in (at(0.3, 0), at(0.55, -0.6), at(min(run, 4), -0.6), at(min(run, 4), 0))], shade(trim, 0.9))
    if 1 not in sides:
        return r
    top, n = profile[-1][1] + thick * 0.55, max(3, round((length + 1.2) / max(2, wide * 0.6)))
    for k in range(n):
        x, w, up = -half - 0.6 + (k + 0.5) * (length + 1.2) / n, (length + 1.2) / n / 2 + 0.08, k % 2 * 0.12
        r.hull([(x + e, top + y + up, z) for e in (-w, w) for z, y in ((-1.0, -0.55), (1.0, -0.55), (0.5, 0.5), (-0.5, 0.5))], shade(colors[k % len(colors)], 0.88))
    return r


def roof(s, at, length, profile, colors, trim, thick=0.7, rows=2, yaw=0, ridge=1.1, tile=0, course=2.5, sides=(1, -1)):
    """Lapped tile courses with bargeboards. profile: (out, up) pairs from eave to ridge, mirrored; the ridge runs along X.
    tile above 0 lays single tiles about that wide, in courses about that deep, with rafter ends and ridge caps; rows is then unused.
    sides=(1,) or (-1,) then lays only the front or the back slope, for roofs that differ."""
    r = Shape()
    if tile:
        return s.add(tiled(r, length, profile, colors, trim, thick, tile, course, sides), at, yaw)
    for side in (1, -1):
        k = 0
        for (z0, y0), (z1, y1) in zip(profile, profile[1:]):
            run = math.hypot(z1 - z0, y1 - y0)
            nz, ny = (y1 - y0) / run, (z0 - z1) / run
            for j in range(rows):
                a, b = ((z0 + (z1 - z0) * t, y0 + (y1 - y0) * t) for t in (j / rows, (j + 1) / rows))
                cut = [a, b, (b[0] + nz * thick * 0.35, b[1] + ny * thick * 0.35), (a[0] + nz * thick, a[1] + ny * thick)]
                r.hull([(x, y, z * side) for x in (-length / 2, length / 2) for z, y in cut], colors[k % len(colors)])
                k += 1
            lift = [(p[0] + nz * o, p[1] + ny * o) for p in ((z0, y0), (z1, y1)) for o in (-0.45, thick + 0.3)]
            for x in (-length / 2, length / 2):
                r.hull([(x + e, y, z * side) for e in (-0.35, 0.35) for z, y in lift], trim)
    if ridge:
        r.box((0, profile[-1][1] + thick * 0.8, 0), (length + 1.4, ridge, ridge), trim)
    return s.add(r, at, yaw)


def under(profile, z):
    """Height of the roof's underside above a wall z out from the ridge."""
    return float(np.interp(z, [p[0] for p in profile[::-1]], [p[1] for p in profile[::-1]])) - 0.1


def gable_wall(s, at, width, depth, profile, color, yaw=0):
    """Wall from the eaves up to the ridge, filling both gable ends."""
    r, half = Shape(), depth / 2
    steps = [(half, under(profile, half))] + [(z, y - 0.1) for z, y in profile if z < half]
    for (z0, y0), (z1, y1) in zip(steps, steps[1:]):
        r.hull([(x, y, z) for x in (-width / 2, width / 2) for z, y in ((z0, y0), (-z0, y0), (z1, y1), (-z1, y1))], color)
    return s.add(r, at, yaw)


def footing(s, w, d, color, top=2.4, down=10, at=(0, 0), seed=1, stones=5):
    """Stone base that runs into the slope, with odd stones standing proud."""
    s.box((at[0], (top - down) / 2, at[1]), (w, top + down, d), color)
    s.box((at[0], top + 0.1, at[1]), (w + 0.7, 0.7, d + 0.7), shade(color, 1.12))
    rng = np.random.default_rng(seed)
    for face in range(4):
        wide, deep = (w, d) if face % 2 == 0 else (d, w)
        r = Shape()
        for k in range(stones):
            x = (k + rng.uniform(0.25, 0.75)) / stones * (wide - 3) - (wide - 3) / 2
            r.box((x, rng.uniform(0.2, top - 0.9), deep / 2), (rng.uniform(1.6, 3), rng.uniform(0.9, 1.5), rng.uniform(0.3, 0.6)),
                  shade(color, rng.choice([0.86, 0.93, 1.07])))
        s.add(r, (at[0], 0, at[1]), face * 90)
    return s


def corners(s, w, d, y0, y1, color, size=1.4, at=(0, 0)):
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((at[0] + x * (w / 2 - size / 2 + 0.35), (y0 + y1) / 2, at[1] + z * (d / 2 - size / 2 + 0.35)), (size, y1 - y0, size), color)
    return s


def plank(s, a, b, wide, deep, color, z=0.0):
    """Flat board between two (x, y) points on a wall that faces +Z."""
    return s.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (math.dist(a, b), wide, deep), color, roll=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


def timber(w, h, color, posts=(), braces=(), rails=()):
    """Timber frame on a wall w by h that faces +Z, foot at the origin."""
    r = Shape()
    for y in (0.4, h - 0.5, *rails):
        r.box((0, y, 0), (w, 1.1, 0.76), color)
    for x in posts:
        r.box((x, h / 2, 0), (1.15, h - 1.4, 0.64), color)
    for x0, y0, x1, y1 in braces:
        plank(r, (x0, y0), (x1, y1), 0.95, 0.5, color)
    return r


def window(w, h, frame, glass, shutters=None, flowers=(), bars=(1, 1), arch=0.0):
    """Centred on the origin, facing +Z, on a wall at Z = 0."""
    r = Shape().box((0, 0, 0), (w, h, 0.3), glass)
    for x in (-1, 1):
        r.box((x * (w / 2 + 0.2), 0, 0.1), (0.5, h + 0.4, 0.9), frame)
        if shutters:
            r.box((x * (w * 0.75 + 0.55), 0, 0.05), (w / 2, h + 0.2, 0.84), shutters)
            for y in (-0.3, 0.3):
                r.box((x * (w * 0.75 + 0.55), y * h, 0.1), (w / 2 - 0.3, 0.35, 0.98), shade(shutters, 0.8))
    r.box((0, h / 2 + 0.3, 0.12), (w + 1.1, 0.6, 1.0), frame)
    r.box((0, -h / 2 - 0.25, 0.25), (w + 1.3, 0.5, 1.3), shade(frame, 1.15))
    if arch:
        r.hull([(x, y, z) for x, y in ((-w / 2 - 0.45, h / 2 + 0.5), (w / 2 + 0.45, h / 2 + 0.5), (0, h / 2 + 0.5 + arch)) for z in (-0.2, 0.5)], frame)
    for k in range(bars[0]):
        r.box(((k + 1) * w / (bars[0] + 1) - w / 2, 0, 0.05), (0.28, h, 0.55), frame)
    for k in range(bars[1]):
        r.box((0, (k + 1) * h / (bars[1] + 1) - h / 2, 0.04), (w, 0.28, 0.5), frame)
    if flowers:
        r.box((0, -h / 2 - 1.0, 0.75), (w + 0.6, 1.0, 1.3), shade(frame, 0.85))
        r.box((0, -h / 2 - 0.35, 0.8), (w + 0.2, 0.7, 1.2), 0x5E8A3C, top=0.85)
        for k in range(5):
            r.box((-w / 2 + (k + 0.5) * w / 5, -h / 2 + 0.15 + k % 2 * 0.2, 0.9 + k % 3 * 0.12), (0.62, 0.62, 0.62), flowers[k % len(flowers)], yaw=30 * k, top=0.6)
    return r


def door(color, frame, metal, w=5.0, h=8.0, round_top=False, step=None):
    """Foot at the origin, facing +Z. step adds one stone step in front."""
    r = Shape()
    for k in range(4):
        r.box(((k - 1.5) * w / 4, h / 2, 0.1), (w / 4 - 0.06, h, 0.6 + k % 2 * 0.12), shade(color, 1 - k % 2 * 0.09))
    r.box((0, h / 2, 0), (w, h, 0.5), shade(color, 0.6))
    for y in (1.5, h - 1.7):
        r.box((-0.1, y, 0.2), (w - 0.5, 0.45, 0.75), metal)
    r.box((w / 2 - 0.8, h * 0.47, 0.55), (0.45, 0.45, 0.7), metal)
    for x in (-1, 1):
        r.box((x * (w / 2 + 0.45), h / 2, 0.2), (0.9, h + 0.2, 1.4), frame)
    if round_top:
        for k in range(5):
            a, b = math.pi * k / 5, math.pi * (k + 1) / 5
            q = w / 2 + 0.45
            r.hull([(math.cos(t) * (q + o), h + math.sin(t) * (q * 0.55 + o), z) for t in (a, b) for o in (-0.5, 0.75) for z in (-0.4, 0.95)], shade(frame, 1 + k % 2 * 0.08))
        r.hull([(math.cos(math.pi * k / 5) * q, h + math.sin(math.pi * k / 5) * q * 0.55, z) for k in range(6) for z in (-0.3, 0.3)], shade(color, 0.8))
    else:
        r.box((0, h + 0.55, 0.25), (w + 2.8, 1.1, 1.7), frame)
    if step:
        r.box((0, -1.6, 2.0), (w + 2.6, 3.2, 3.2), step)
        r.box((0, -2.5, 3.9), (w + 4.2, 4.0, 2.6), shade(step, 0.92))
    return r


def star(r, colors, points=4, inner=0.2, thick=0.5, yaw=0.0, flat=True):
    """Compass rose, each ray split into a light and a dark half. flat lies on the ground; otherwise it faces +Z."""
    s = Shape()

    def at(a, q, h):
        x, y = math.sin(a) * q, math.cos(a) * q
        return (x, h, -y) if flat else (x, y, h)
    for k in range(points):
        a = math.radians(yaw) + 2 * math.pi * k / points
        for side, c in zip((-1, 1), colors):
            b = a + side * math.pi / points
            s.hull([at(0, 0, h) for h in (0, thick)] + [at(a, r, h) for h in (0, thick)] + [at(b, r * inner, h) for h in (0, thick)], c)
    return s


def paving(rings, sides=16, top=0.6, down=4):
    """Round square of flat pavers. rings are (outer radius, (tone, tone)); tones alternate. One surface, so nothing flickers."""
    s, inner = Shape(), 0
    for n, (r, tones) in enumerate(rings):
        def ring(q):
            return [(math.sin(2 * math.pi * k / sides) * q, top, math.cos(2 * math.pi * k / sides) * q) for k in range(sides)]
        if inner == 0:
            s.poly([(0, top, 0)] + ring(r), [(0, k + 1, (k + 1) % sides + 1) for k in range(sides)], [tones[k % len(tones)] for k in range(sides)])
        else:
            s.poly(ring(inner) + ring(r), [(k, k + sides, (k + 1) % sides + sides, (k + 1) % sides) for k in range(sides)],
                   [tones[(k + n) % len(tones)] for k in range(sides)])
        inner = r
    rim = shade(rings[-1][1][0], 0.85)
    edge = [(math.sin(2 * math.pi * k / sides) * q, y, math.cos(2 * math.pi * k / sides) * q) for q, y in ((inner, top), (inner + 2.5, -0.4), (inner + 2.5, -down)) for k in range(sides)]
    s.poly(edge, [(a + k, a + sides + k, a + sides + (k + 1) % sides, a + (k + 1) % sides) for a in (0, sides) for k in range(sides)], rim)
    return s


# ---------------------------------------------------------------- town planning
class Town(Set):
    """A Set with places measured from the town's surveyed middle, and buildings laid along the real roads."""

    def __init__(self, name, town):
        super().__init__(name)
        places = json.loads((ROOT / "assets/source/world/continent/places.json").read_text(encoding="utf-8"))
        t = next(t for t in places["towns"] if t["name"] == town)
        self.x, self.z, self.y, self.roads = t["x"] * 16, -t["y"] * 16, t["z"] * 16, {}
        self.feet, self.taken, self.homes = {}, [], []
        for key, road in places["roads"].items():
            pts = np.array([(p[0] * 16 - self.x, -p[1] * 16 - self.z, p[2] * 16) for p in road["points"]])
            far = np.hypot(pts[:, 0], pts[:, 1])
            if far.min() < 40:  # a road that passes through becomes two arms: "FN" onward, "FN-" back the way it came
                for name_, arm in ((key, pts[far.argmin():]), (key + "-", pts[:far.argmin() + 1][::-1])):
                    if len(arm) > 9:
                        self.roads[name_] = (arm, road["width"] / 2)
                if key not in self.roads:
                    self.roads[key] = self.roads.pop(key + "-")

    def spot(self, road, run, side, gap):
        """Point beside a road: run studs out from the middle, gap studs past its edge. side is 1 or -1. Returns x, z, yaw to face the road."""
        pts, half = self.roads[road]
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))])
        here, ahead = (np.array([np.interp(run + e, far, pts[:, k]) for k in (0, 1)]) for e in (-4, 4))
        d = (ahead - here) / np.linalg.norm(ahead - here)
        n = np.array([-d[1], d[0]]) * side
        p = (here + ahead) / 2 + n * (half + gap)
        return float(p[0]), float(p[1]), math.degrees(math.atan2(-n[0], -n[1]))

    def height(self, x, z):
        return ground(self.x + x, self.z + z)

    def foot(self, mesh, x, z, yaw, grow=0.0):
        """Corners of a mesh's footprint at a town position."""
        if mesh not in self.feet:
            v = np.array([(q.co.x, q.co.y * -1) for q in self.meshes[mesh]["object"].data.vertices if -3 < q.co.z < 6])
            self.feet[mesh] = (*v.min(0), *v.max(0))
        x0, z0, x1, z1 = self.feet[mesh]
        a = math.radians(yaw)
        return np.array([(x + p * math.cos(a) + q * math.sin(a), z - p * math.sin(a) + q * math.cos(a))
                         for p, q in ((x0 - grow, z0 - grow), (x1 + grow, z0 - grow), (x1 + grow, z1 + grow), (x0 - grow, z1 + grow))])

    def blocked(self, mesh, x, z, yaw, grow=0.0, road=1.5):
        """What stands in the way here: a road, another piece, or None."""
        c = self.foot(mesh, x, z, yaw, grow)
        edge = np.concatenate([c + (np.roll(c, -1, 0) - c) * t for t in (0, 0.25, 0.5, 0.75)] + [[(x, z)]])
        self.height(x, z)
        if prop_tools._survey.road(edge[:, 0] + self.x, edge[:, 1] + self.z)[0].min() < road:
            return "road"
        for name, other in self.taken:
            for p in (c, other):
                n = [(p[k + 1][1] - p[k][1], p[k][0] - p[k + 1][0]) for k in (0, 1)]
                if any((c @ m).max() < (other @ m).min() or (other @ m).max() < (c @ m).min() for m in n):
                    break
            else:
                return name
        return None

    def build(self, mesh, x, z, yaw, front):
        """Building at a town position, on the plot the land levels for it (plots.py). front is how far out its door is."""
        hit = self.blocked(mesh, x, z, yaw)
        if hit:
            print("BLOCKED", mesh, round(x), round(z), "by", hit)
        self.taken.append((mesh, self.foot(mesh, x, z, yaw)))
        self.homes.append((mesh, x, z, yaw))
        return self.place(mesh, self.x + x, self.z + z, yaw)

    def along(self, mesh, road, run, side, front, gap=7):
        """Building beside a road with its door towards it."""
        x, z, yaw = self.spot(road, run, side, gap + front)
        return self.build(mesh, x, z, yaw, front)

    def put(self, mesh, x, z, yaw=0, sink=0.15, grow=-0.45):
        """Furniture. Left out where it would stand on a road, in something else, or on ground too steep for it."""
        if self.blocked(mesh, x, z, yaw, grow):
            return False
        level = self.height(x, z)
        if max(abs(self.height(*c) - level) for c in self.foot(mesh, x, z, yaw)) > 1.3:
            return False
        self.taken.append((mesh, self.foot(mesh, x, z, yaw, grow)))
        self.place(mesh, self.x + x, self.z + z, yaw, sink=sink)
        return True

    def beside(self, home, items):
        """Furniture (mesh, x, z, yaw) in the axes of one building: an entry of self.homes."""
        _, x0, z0, yaw = home
        a = math.radians(yaw)
        for mesh, x, z, turned in items:
            self.put(mesh, x0 + x * math.cos(a) + z * math.sin(a), z0 - x * math.sin(a) + z * math.cos(a), yaw + turned)

    def lamps(self, mesh, road, runs, gap=2.5):
        for k, run in enumerate(runs):
            self.put(mesh, *self.spot(road, run, 1 if k % 2 else -1, gap), grow=0)

    def ring(self, items, radius, step, start=0.0, at=(0, 0)):
        """Take turns placing items round the square, facing in, wherever no road enters."""
        k, a = 0, start
        while a < start + 360 - step / 2:
            r = math.radians(a)
            k += self.put(items[k % len(items)], at[0] + math.sin(r) * radius, at[1] + math.cos(r) * radius, a + 180, grow=0.4)
            a += step

    def on_lot(self, k, mesh, forward=0.0, side=0.0, turned=0.0):
        """Building on lot k of the town plan, facing its street. Returns its place in self.placements, for wear()."""
        self.plan = getattr(self, "plan", None) or prop_tools.lots(self.name.removeprefix("town_"))
        lot, first = self.plan[k], len(self.placements)
        p = turn((side, 0, forward), lot["yaw"])
        self.build(mesh, lot["x"] - self.x + p[0], lot["z"] - self.z + p[2], lot["yaw"] + turned, lot["deep"] / 2)
        return first

    def wear(self, host, mesh, at=(0, 0, 0), yaw=0, scale=1.0, slot=None, goods=None):
        """Add a mesh to one placed piece only, as fit() does for every one: a roof colour, a porch, a shop's shelf. host is a
        place in self.placements. goods (size name to stand-in name) also puts a stand-in on each goods slot of the mesh."""
        p, first = self.placements[host], len(self.placements)
        q = turn(np.array(at, float) * p["scale"], p["yaw"]) + np.array(p["at"])
        self.place(mesh, q[0], q[2], p["yaw"] + yaw, y=q[1], scale=round(p["scale"] * scale, 4))
        self.placements[first]["of"] = host
        if slot:
            self.placements[first]["slot"] = slot
        if goods is not None:
            sizes = {tuple(v): k for k, v in SLOT.items()}
            for name, row in self.meshes[mesh].get("slots", {}).items():
                if row["kind"] in ("goods", "hang", "paper"):
                    size = "HANG" if row["kind"] == "hang" else sizes[tuple(row["size"])]
                    self.wear(first, f"WH_STAND_IN_{goods.get(size, GOODS[size])}", row["at"], row["yaw"], slot=name)
        return first

    def verge(self, step, gap, start=0.0, reach=360.0):
        """Points beside every road and street of the town, step studs apart on alternate sides: x, z, yaw to face the road."""
        plans = json.loads((ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8"))
        plan = next(t for t in plans if t["name"].lower().replace(" ", "_") == self.name.removeprefix("town_"))
        lines = [(arm[:, :2], half) for arm, half in self.roads.values()] + [(np.array(q["points"]) - (self.x, self.z), q["half"]) for q in plan["streets"]]
        out = []
        for pts, half in lines:
            far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            for k, run in enumerate(np.arange(step / 2, far[-1], step)):
                a, b = (np.array([np.interp(run + e, far, pts[:, j]) for j in (0, 1)]) for e in (-4, 4))
                d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
                n = np.array([-d[1], d[0]]) * (1 if k % 2 else -1)
                p = (a + b) / 2 + n * (half + gap)
                if start < math.hypot(*p) < reach:
                    out.append((float(p[0]), float(p[1]), math.degrees(math.atan2(-n[0], -n[1]))))
        return out

    def look(self, name, eye, to):
        """View from (x, z, studs above ground) to (x, z, studs above the town's middle)."""
        self.view(name, (self.x + eye[0], self.height(eye[0], eye[1]) + eye[2], self.z + eye[1]), (self.x + to[0], self.y + to[2], self.z + to[1]))


# ---------------------------------------------------------------- Wayhaven
STONE, PLASTER, TIMBER, BRASS, GLASS, IRON = 0x9A9284, 0xE0CFA8, 0x5E3D2B, 0xD0993D, 0x6E9AA8, 0x3E3A36
TILE = (0xBC5638, 0xB04D32, 0xC4603F)
BLUE = (0x3F7393, 0x386886, 0x477D9E)
GREEN, RED, HAY, LINEN, CLAY, LIT = 0x3F7A5B, 0x8A3B2C, 0xD8B25A, 0xD8C7A0, 0xB98A66, 0xF2BF62
BLOOM, LEAVES = (0xD9594F, 0xE3BC52, 0xDCC5A8), (0x5E8F3E, 0x86B04E, 0x44702F)
TURF = (0x97B95A, 0x84AA50, 0x789F4C)
SHUTTER = 4.4  # height the shutter meshes are made at


def casement(w, h, frame=TIMBER, bars=(1, 1), flowers=False, arch=0.0):
    """Window facing +Z on a wall at Z = 0: glass set back behind a sash, curtains, a lintel, and a sill on brackets."""
    r = Shape().box((0, 0, 0), (w, h, 0.3), GLASS)
    for x in (-1, 1):
        r.box((x * w * 0.4, 0, 0.13), (w * 0.2, h, 0.16), LINEN)
        r.box((x * (w / 2 + 0.2), 0, 0.1), (0.5, h + 0.4, 0.9), frame)
        r.box((x * (w / 2 - 0.13), 0, 0.1), (0.26, h, 0.6), shade(frame, 1.35))
        r.box((0, x * (h / 2 - 0.13), 0.1), (w, 0.26, 0.6), shade(frame, 1.35))
        r.box((x * w * 0.36, -h / 2 - 0.75, 0.35), (0.35, 0.6, 0.8), frame)
    r.box((0, h / 2 + 0.35, 0.16), (w + 1.5, 0.7, 1.15), frame)
    r.box((0, -h / 2 - 0.28, 0.35), (w + 1.5, 0.45, 1.5), shade(frame, 1.2))
    if arch:
        r.hull([(x, y, z) for x, y in ((-w / 2 - 0.45, h / 2 + 0.6), (w / 2 + 0.45, h / 2 + 0.6), (0, h / 2 + 0.6 + arch)) for z in (-0.2, 0.5)], frame)
    for k in range(bars[0]):
        r.box(((k + 1) * w / (bars[0] + 1) - w / 2, 0, 0.07), (0.24, h, 0.56), shade(frame, 1.35))
    for k in range(bars[1]):
        r.box((0, (k + 1) * h / (bars[1] + 1) - h / 2, 0.06), (w, 0.24, 0.52), shade(frame, 1.35))
    if flowers:
        rng = np.random.default_rng(int(w * 100 + h))
        r.box((0, -h / 2 - 1.05, 0.95), (w + 0.7, 1.1, 1.3), shade(frame, 0.85))
        r.box((0, -h / 2 - 0.62, 0.95), (w + 0.95, 0.28, 1.55), shade(frame, 1.1))
        n = round(w * 2)
        for k in range(n):
            x = (k + 0.5) / n * w - w / 2
            r.rock((x, -h / 2 - 0.2, 1.0 + rng.uniform(-0.25, 0.3)), (1.0, 0.95, 1.0), LEAVES[k % 3], k, 9)
            r.cylinder((x + rng.uniform(-0.15, 0.15), -h / 2 + 0.05 + rng.uniform(0, 0.3), 1.0 + rng.uniform(-0.2, 0.45)), 0.14, 0.36, BLOOM[k % 3], 5, 0.36)
    return r


def leaf(color, metal, w=5.0, h=8.0):
    """Door leaf, hung at the origin and reaching towards +X, front to +Z: planks, strap hinges, studs and a ring."""
    r, n = Shape(), round(w / 1.05)
    for k in range(n):
        r.box(((k + 0.5) * w / n, h / 2, k % 2 * 0.07), (w / n - 0.05, h, 0.44), shade(color, (1, 0.9, 1.06)[k % 3]))
    r.box((w / 2, h / 2, -0.05), (w - 0.1, h - 0.1, 0.36), shade(color, 0.6))
    for y in (h * 0.17, h * 0.8):
        r.hull([(x, y + q, z) for x, q in ((0, -0.26), (0, 0.26), (w * 0.72, -0.14), (w * 0.72, 0.14), (w * 0.8, 0)) for z in (0.2, 0.42)], metal)
        for x in (0.14, 0.4, 0.64):
            r.box((x * w, y, 0.45), (0.2, 0.2, 0.14), shade(metal, 1.35))
    r.box((w - 0.75, h * 0.46, 0.34), (0.5, 0.9, 0.2), metal)
    for k in range(6):
        a, b = k * math.pi / 3, (k + 1) * math.pi / 3
        r.beam((w - 0.75 + math.sin(a) * 0.3, h * 0.44 + math.cos(a) * 0.3, 0.52), (w - 0.75 + math.sin(b) * 0.3, h * 0.44 + math.cos(b) * 0.3, 0.52), 0.12, shade(metal, 1.35))
    return r


def shutter(color, h=SHUTTER, w=2.1):
    """Hung at the origin, reaching towards +X. The same from both sides, so one mesh serves left and right."""
    r = Shape()
    for x in (0.18, w - 0.18):
        r.box((x, 0, 0), (0.36, h, 0.34), color)
    for y in (-h / 2 + 0.2, 0, h / 2 - 0.2):
        r.box((w / 2, y, 0), (w, 0.4, 0.34), color)
    for k in range(4):
        y = (k - 1.5) * h / 4.3
        r.box((w / 2, y, 0), (w - 0.6, h / 5.2, 0.2), shade(color, 0.88 if k % 2 else 0.8))
    return r


def lantern(s, at, metal=IRON):
    """Cage only. The lit part is WH_LAMP_LIGHT_GLOW, at the same point."""
    x, y, z = at
    s.cylinder((x, y - 1.05, z), 0.5, 0.2, metal, 6, 0.72)
    for k in range(4):
        a = k * math.pi / 2
        s.beam((x + math.cos(a) * 0.62, y - 0.86, z + math.sin(a) * 0.62), (x + math.cos(a) * 0.72, y + 0.72, z + math.sin(a) * 0.72), 0.13, metal)
    s.cylinder((x, y + 0.68, z), 1.02, 0.2, metal, 6).cylinder((x, y + 0.86, z), 0.92, 0.62, shade(metal, 1.25), 6, 0.2)
    return s


class House(Shape):
    """A building, with what comes off it kept apart: lit panes, roof, porch and footing when it is large, and other meshes fitted to it."""

    def __init__(self):
        super().__init__()
        self.glow, self.top, self.porch, self.foot, self.parts, self.holes = Shape(), Shape(), Shape(), Shape(), [], []

    def part(self, mesh, at, yaw=0, scale=1.0):
        self.parts.append((mesh, tuple(map(float, at)), yaw, scale))
        return self

    def win(self, at, w, h, yaw=0, lit=False, shutters=None, bars=(1, 1), **kw):
        self.add(casement(w, h, bars=bars, **kw), at, yaw)
        self.holes.append((at, yaw, w + 1.6, h + 1.8))
        if lit:
            self.glow.add(Shape().box((0, 0, 0.18), (w * 0.6, h - 0.5, 0.14), LIT), at, yaw)
        for side in (-1, 1) if shutters else ():
            self.part(shutters, turn((side * (w / 2 + 0.5), 0, 0.32), yaw) + np.array(at), yaw + 90 - 90 * side, (h + 0.2) / SHUTTER)
        return self

    def entry(self, mesh, at, w=5.0, h=8.0, yaw=0, frame=TIMBER, round_top=False, step=None):
        """Doorway: a dark opening in a frame, with the leaf hung in it as its own mesh."""
        r = Shape().box((0, h / 2, 0), (w, h, 0.5), 0x2C231C)
        for x in (-1, 1):
            r.box((x * (w / 2 + 0.45), h / 2, 0.3), (0.9, h + 0.2, 1.6), frame)
            r.box((x * (w / 2 + 0.45), 0.5, 0.42), (1.15, 1.0, 1.75), shade(frame, 0.9))
        if round_top:
            q = w / 2 + 0.45
            for k in range(7):
                a, b = math.pi * k / 7 + 0.015, math.pi * (k + 1) / 7 - 0.015
                r.hull([(math.cos(t) * (q + o), h + math.sin(t) * (q * 0.55 + o), z) for t in (a, b) for o in (-0.5, 0.8) for z in (-0.4, 1.0 + 0.15 * (k == 3))], shade(frame, 1 + k % 2 * 0.08))
            r.hull([(math.cos(math.pi * k / 8) * q, h + math.sin(math.pi * k / 8) * q * 0.55, z) for k in range(9) for z in (-0.3, 0.3)], shade(frame, 0.7))
        else:
            r.box((0, h + 0.55, 0.35), (w + 2.8, 1.1, 1.9), frame).box((0, h + 1.2, 0.5), (w + 3.4, 0.35, 2.3), shade(frame, 1.2))
        if step:
            r.box((0, -1.6, 2.0), (w + 2.6, 3.2, 3.2), step).box((0, 0.02, 2.0), (w + 2.8, 0.3, 3.4), shade(step, 1.1))
            r.box((0, -2.5, 3.9), (w + 4.2, 4.0, 2.6), shade(step, 0.92)).box((0, -0.48, 3.95), (w + 4.4, 0.26, 2.8), step)
        self.add(r, at, yaw)
        self.holes.append(((at[0], at[1] + h / 2, at[2]), yaw, w + 2.6, h + 3))
        return self.part(mesh, turn((-w / 2, 0, 0.42), yaw) + np.array(at), yaw)

    def stones(self, w, d, y0, y1, color, at=(0, 0), seed=0, share=0.6, long=2.7, course=1.3, proud=0.24, into=None):
        """Laid stones standing a little proud of the four sides of a block, left out round doors and windows."""
        rng = np.random.default_rng(seed)
        for face in range(4):
            wide, deep, r = (w, d)[face % 2], (d, w)[face % 2], Shape()
            for row in range(int((y1 - y0) / course)):
                x, y = -wide / 2 + 0.5 - rng.uniform(0, 0.4), y0 + (row + 0.5) * course
                while x < wide / 2 - 1.2:
                    long_ = min(rng.uniform(0.65, 1.3) * long, wide / 2 - 0.4 - x)
                    p = turn((x + long_ / 2, y, deep / 2), face * 90) + (at[0], 0, at[1])
                    clear = True
                    for q, yaw, hw, hh in self.holes:
                        o = turn(p - np.array(q), -yaw)
                        clear &= abs(o[0]) > (hw + long_) / 2 or abs(o[1]) > (hh + course) / 2 or abs(o[2]) > 2
                    if clear and rng.uniform() < share:
                        r.box((x + long_ / 2, y, deep / 2), (long_ - 0.16, course - 0.16, proud * 2 * rng.uniform(0.7, 1.2)), shade(color, rng.choice([0.88, 0.95, 1.0, 1.06])))
                    x += long_
            (into or self).add(r, (at[0], 0, at[1]), face * 90)
        return self

    def base(self, w, d, top=2.4, at=(0, 0), seed=1, into=None):
        """Fieldstone footing: uneven stones two courses high under a ledge, and a skirt 4 studs into the ground."""
        rng, s = np.random.default_rng(seed + 50), into or self
        s.box((at[0], (top - 4) / 2, at[1]), (w - 0.5, top + 4, d - 0.5), shade(STONE, 0.78))
        self.stones(w - 0.5, d - 0.5, -1.0, top - 0.25, STONE, at, seed, 1.0, 3.0, 1.55, 0.36, s)
        for face in range(4):
            wide, deep, r, x = (w, d)[face % 2], (d, w)[face % 2], Shape(), 0
            while x < wide - 0.5:
                long = min(rng.uniform(2.6, 5), wide - x) if wide - x > 6 else wide - x
                r.box((x + long / 2 - wide / 2, top + 0.05, deep / 2 - 0.5), (long - 0.1, rng.uniform(0.5, 0.75), 1.6 + rng.uniform(0, 0.5)), shade(STONE, rng.uniform(1.0, 1.14)))
                x += long
            s.add(r, (at[0], 0, at[1]), face * 90)
        return self

    def settle(self, *items):
        """What gathers at the foot of a wall: (mesh, x, z, yaw) or with a scale. The land is banked 0.7 against the wall."""
        for mesh, x, z, yaw, *scale in items:
            self.part(f"WH_{mesh}", (x, 0.15, z), yaw, *scale)
        return self

    def butt(self, x, z, yaw):
        """A rain butt against the wall, with its water."""
        return self.part("WH_RAIN_BUTT", (x, 0.15, z), yaw).part("WH_BUTT_WATER", turn((0, 3.4, 1.7), yaw) + (x, 0.15, z), yaw)

    def quoins(self, w, d, y0, y1, color, at=(0, 0), course=1.6):
        """Long and short corner stones."""
        for x in (-1, 1):
            for z in (-1, 1):
                for k in range(int((y1 - y0) / course)):
                    a, b = (3.0, 1.7) if k % 2 else (1.7, 3.0)
                    self.box((at[0] + x * (w / 2 - a / 2 + 0.35), y0 + (k + 0.5) * course, at[1] + z * (d / 2 - b / 2 + 0.35)), (a, course - 0.12, b), shade(color, (1, 1.08, 0.93)[k % 3]))
        return self

    def bare(self, at, yaw=0, seed=0):
        """Where the plaster has come away from the brick."""
        rng, r = np.random.default_rng(seed), Shape()
        rim = [(math.cos(a) * q * 2.5, 1.0 + math.sin(a) * q * 1.75) for a, q in zip(np.arange(9) * 2 * math.pi / 9, rng.uniform(0.82, 1.12, 9))]
        r.hull([(x, y, z) for x, y in rim for z in (-0.1, 0.07)], 0x9E8C6E)
        for row in range(4):
            for k in range((2, 3, 3, 1)[row]):
                r.box((k * 1.5 - (1.6, 2.1, 1.6, 0.3)[row] + rng.uniform(-0.15, 0.15), row * 0.72, 0), (1.36, 0.6, 0.24), shade(CLAY, rng.uniform(0.86, 1.04)))
        return self.add(r, at, yaw)

    def flue(self, x, z, y0, y1, size=3.0):
        """Chimney stack. One pot is baked in, the other is WH_CHIMNEY_POT, which smokes."""
        self.box((x, (y0 + y1) / 2, z), (size, y1 - y0, size), STONE)
        rng = np.random.default_rng(int(abs(x) * 10 + y1))
        for face in range(4):
            r = Shape()
            for row in range(int(min(y1 - y0, 7.8) / 2.6)):
                for k in (-1, 1):
                    if rng.uniform() < 0.62:
                        r.box((k * size * 0.24 + (row % 2 - 0.5) * 0.4, y1 - 1.6 - row * 2.6, size / 2), (size * 0.42, 2.0, 0.3), shade(STONE, rng.choice([0.86, 0.94, 1.08])))
            self.add(r, (x, 0, z), face * 90)
        self.box((x, y1 - 0.1, z), (size + 0.5, 0.6, size + 0.5), shade(STONE, 0.92)).box((x, y1 + 0.45, z), (size + 1.0, 0.6, size + 1.0), shade(STONE, 1.1))
        self.cylinder((x, y1 + 0.7, z + size * 0.24), 0.55, 1.5, CLAY, 8, 0.44).cylinder((x, y1 + 2.0, z + size * 0.24), 0.56, 0.3, shade(CLAY, 0.85), 8)
        return self.part("WH_CHIMNEY_POT", (x, y1 + 0.7, z - size * 0.24))

    def light(self, at, yaw=0):
        """Wall lantern on an iron arm; at is on the wall, which faces yaw."""
        r = Shape().box((0, 0, 0.1), (0.7, 1.6, 0.3), IRON).beam((0, 0.4, 0.1), (0, 0.55, 1.7), 0.2, IRON).beam((0, -0.5, 0.2), (0, 0.45, 1.2), 0.16, IRON)
        lantern(r, (0, -1.25, 1.55))
        self.add(r, at, yaw)
        return self.part("WH_LAMP_LIGHT_GLOW", turn((0, -1.25, 1.55), yaw) + np.array(at))


def dress(kit, name, house, lamp=None):
    """Make a House's meshes and fit them together. lamp: where the light of its windows comes from."""
    kit.mesh(name, house, seat="plot")
    for key, shape, kw in (("ROOF", house.top, {}), ("PORCH", house.porch, {}), ("FOOTING", house.foot, {}), ("WINDOWS_GLOW", house.glow, {"solid": False, "effect": "Lamp", "emit": lamp})):
        if shape.faces:
            kit.mesh(f"{name}_{key}", shape, **kw)
            kit.fit(name, f"{name}_{key}")
    for mesh, at, yaw, scale in house.parts:
        kit.fit(name, mesh, at, yaw, scale)


# ---------------------------------------------------------------- buildings
def cottage():
    s, w, d = House(), 26, 20
    roofline = [(13, 10.2), (8.5, 14.2), (0, 26)]
    plinth(s, w, d, 2.4, 1)
    top = under(roofline, d / 2)
    s.box((0, (2.4 + top) / 2, 0), (w - 0.6, top - 2.4, d - 0.6), PLASTER)
    gable_wall(s, (0, 0, 0), w - 0.6, d - 0.6, roofline, PLASTER)
    corners(s, w - 0.6, d - 0.6, 2.6, top, TIMBER)
    h = top - 2.8
    s.add(timber(w - 1, h, TIMBER, (-9.2, -1.4, 1.4, 9.8), ((9.8, 0.8, 12.2, h - 0.8),)), (0, 2.8, d / 2 - 0.3))
    s.add(timber(w - 1, h, TIMBER, (-8, 0, 8), ((-8, 0.8, -4, h - 0.8), (8, 0.8, 4, h - 0.8))), (0, 2.8, -d / 2 + 0.3), 180)
    for side in (1, -1):
        end = timber(d - 1, h, TIMBER, (-4.6, 4.6))
        end.box((0, h + 5.2, 0), (9.6, 0.7, 0.5), TIMBER)
        end.box((0, h + 2.6, 0), (0.8, 5.2, 0.45), TIMBER)
        plank(end, (-8.2, h), (-4.4, h + 5), 0.7, 0.42, TIMBER)
        plank(end, (8.2, h), (4.4, h + 5), 0.7, 0.42, TIMBER)
        s.add(end, (side * (w / 2 - 0.3), 2.8, 0), side * 90)
    s.win((-w / 2 + 0.3, 7.6, 0), 3.4, 3.8, -90, True)
    roof(s, (0, 0, 0), w + 3.4, roofline, TILE, TIMBER, tile=5, course=4.4)
    s.entry("WH_DOOR_BOLD", (-5.3, 1.2, d / 2 - 0.1), step=STONE)
    s.win((5.6, 7.7, d / 2 - 0.3), 4.4, 4.2, 0, True, "WH_SHUTTER_GREEN", flowers=True)
    s.win((0, 7.8, -d / 2 + 0.3), 4, 4, 180)
    s.bare((-w / 2 + 0.3, 4.2, 6.6), -90, 1).bare((-4, 4.4, -d / 2 + 0.3), 180, 2)
    # Dormer.
    s.box((5.6, 16.6, 5.6), (6.4, 6, 8), PLASTER)
    s.box((5.6, 13.6, 9.5), (6.9, 0.7, 0.8), TIMBER)
    corners(s, 6.4, 8, 13.8, 18.6, TIMBER, 0.8, at=(5.6, 5.6))
    s.win((5.6, 16.6, 9.6), 2.8, 2.8, 0, True)
    small = [(4.5, 18.4), (0, 23.2)]
    gable_wall(s, (5.6, 0, 5.4), 8, 6.4, small, PLASTER, 90)
    roof(s, (5.6, 0, 4.9), 11, small, TILE, TIMBER, 0.6, 2, 90, 0.8, 3.6, 3.4)
    # Hearth stack outside the gable.
    s.box((w / 2 + 1.2, 2, 0), (3.4, 24, 6), shade(STONE, 0.94), top=0.8)
    for k in range(0, 9, 2):
        q = 1 - (k * 1.4 + 10.5) / 24 * 0.2
        for z in (-1, 1):
            s.box((w / 2 + 1.2 + 1.7 * q, 0.8 + k * 1.4, z * (1.4 + k % 2 * 0.3)), (0.5, 2.4, 2.5), shade(STONE, (0.88, 1.03, 0.96)[(k + z) % 3]))
    s.flue(w / 2 + 1.2, 0, 12, 30)
    s.light((-9.2, 8.6, d / 2), 0)
    s.part("WH_CLIMBER", (-11.6, 0.6, d / 2 + 0.2))
    s.settle(("FOOT_WEEDS", 7.5, d / 2, 0), ("FOOT_STONES", 13.2, 8.4, 60, 0.9), ("LOG_PILE", -w / 2, -2, -90), ("FOOT_WEEDS", 2, -d / 2, 180), ("FOOT_STONES", -11, -d / 2, 200),
             ("FOOT_WEEDS", w / 2 + 2.6, 3.8, 90, 0.8), ("FOOT_STONES", w / 2, -7, 90, 0.8), ("FOOT_WEEDS", -w / 2, 6.6, -90, 0.7)).butt(10.6, -d / 2, 180)
    for x, k in ((-9.6, 0), (-10.9, 1)):  # pots by the step
        s.cylinder((x, -0.6, d / 2 + 2 - k), 0.65, 1.8 - 0.3 * k, CLAY, 8, 0.9).rock((x, 1.6 - 0.3 * k, d / 2 + 2 - k), (1.9, 1.7, 1.9), LEAVES[k], k, 12)
    return s


def jetty():
    """Tall narrow town house, gable to the street, upper floor hanging over the door."""
    s = House()
    roofline = [(12, 20.4), (7.6, 24.8), (0, 38)]
    plinth(s, 17, 20, 2.4, 2)
    s.box((0, 6.6, 0), (16.4, 8.6, 19.4), shade(STONE, 1.12))
    for k in range(7):
        s.box((-7.8 + k * 2.6, 10.7, 0.6), (0.9, 0.9, 25), TIMBER)
    for x in (-8, 8):
        s.hull([(x + e, y, z) for e in (-0.45, 0.45) for y, z in ((10.4, 9.6), (10.4, 12), (7, 9.9))], TIMBER)
    top = under(roofline, 9.7)
    s.box((0, (11.1 + top) / 2, 0.8), (19.4, top - 11.1, 22.4), PLASTER)
    gable_wall(s, (0, 0, 0.8), 22.4, 19.4, roofline, PLASTER, 90)
    corners(s, 19.4, 22.4, 11.1, top, TIMBER, at=(0, 0.8))
    h = top - 11.1
    front = timber(18.6, h, TIMBER, (-6.6, 0, 6.6), ((-9, 0.8, -7, h - 0.8), (9, 0.8, 7, h - 0.8)))
    front.box((0, h + 6.3, 0), (8.6, 0.7, 0.5), TIMBER)
    plank(front, (-8.2, h), (-5, h + 4.6), 0.7, 0.42, TIMBER)
    plank(front, (8.2, h), (5, h + 4.6), 0.7, 0.42, TIMBER)
    for z, yaw in ((12, 0), (-10.4, 180)):
        s.add(front, (0, 11.1, z), yaw)
        for x in (-3.3, 3.3):
            s.win((x, 11.1 + h / 2 + 0.4, z), 3.6, 4.4, yaw, yaw == 0 and x > 0, flowers=yaw == 0)
        s.win((0, 24.8, z), 2.6, 3.2, yaw, yaw == 0, bars=(1, 0))
    for side in (1, -1):
        s.add(timber(21.6, h, TIMBER, (-5.4, 0, 5.4), ((-10.2, 0.8, -6, h - 0.8), (10.2, 0.8, 6, h - 0.8))), (side * 9.7, 11.1, 0.8), side * 90)
    roof(s, (0, 0, 0.8), 26.4, roofline, TILE, TIMBER, yaw=90, tile=5, course=4.4)
    s.entry("WH_DOOR_BOLD", (-3.9, 1.2, 9.8), step=STONE)
    s.win((4.1, 6.3, 9.7), 5, 4.4, 0, True, bars=(2, 1))
    s.quoins(16.4, 19.4, 2.6, 10.4, STONE, course=2.6).stones(16.4, 19.4, 2.6, 10.4, shade(STONE, 1.08), seed=21, share=0.25, long=3.6, course=1.9)
    s.box((0, 33.5, 14.3), (0.8, 0.8, 4.6), TIMBER)
    s.part("WH_HOIST", (0, 33.2, 16.2))
    s.flue(-5.6, -4, 24, 38.5)
    s.light((-7.9, 8.2, 9.9), 0)
    s.settle(("FOOT_WEEDS", 5, 10, 0, 0.8), ("FOOT_STONES", 8.6, 9.2, 45, 0.8), ("LOG_PILE", 8.5, -1.5, 90, 0.9), ("FOOT_STONES", 8.5, -8.4, 110), ("FOOT_WEEDS", -2.6, -10, 180), ("FOOT_STONES", -8.4, -9, 230),
             ("FOOT_WEEDS", -8.5, 2.4, -90)).butt(-8.5, -4.6, -90)
    return s


def inn():
    """Two floors, a front wing and a gallery over the porch."""
    s, w, d = House(), 44, 20
    line = [(13.2, 20.2), (8.5, 24.4), (0, 36)]
    plinth(plinth(s.foot, w, d, 2.4, 3), 17, 14, 2.4, 4, (-11.5, 14))
    top = under(line, 9.7)
    pale = shade(STONE, 1.12)
    s.box((0, 7, 0), (w - 0.6, 9.4, d - 0.6), pale)
    s.box((0, (11.6 + top) / 2, 0), (w - 0.6, top - 11.6, d - 0.6), PLASTER)
    gable_wall(s, (0, 0, 0), w - 0.6, d - 0.6, line, PLASTER)
    corners(s, w - 0.6, d - 0.6, 11.6, top, TIMBER)
    h = top - 11.6
    s.add(timber(w - 1.4, h, TIMBER, (2, 8.7, 15.4), ()), (0, 11.6, d / 2 - 0.3))
    s.add(timber(w - 1.4, h, TIMBER, (-14, -7, 0, 7, 14), ((-20, 0.8, -15, h - 0.8), (20, 0.8, 15, h - 0.8))), (0, 11.6, -d / 2 + 0.3), 180)
    for x in (-10.5, 3.5, 17):
        s.win((x, 16.2, -d / 2 + 0.3), 3.8, 4.2, 180, x == 3.5)
    for side in (1, -1):
        s.add(timber(d - 1.4, h, TIMBER, (-5, 5), ((-9, 0.8, -5.6, h - 0.8), (9, 0.8, 5.6, h - 0.8))), (side * (w / 2 - 0.3), 11.6, 0), side * 90)
        s.win((side * (w / 2 - 0.3), 16.2, 0), 4, 4.4, side * 90, side > 0)
        s.win((side * (w / 2 - 0.3), 26, 0), 3, 3.2, side * 90)
    s.bare((21.7, 12.6, 7), 90, 8).bare((-17, 13.4, -d / 2 + 0.3), 180, 9)
    roof(s.top, (0, 0, 0), w + 3.4, line, TILE, TIMBER, tile=4.6, course=3.8)
    # Front wing.
    wing = [(10.8, 20.4), (7, 24.2), (0, 34.4)]
    peak = under(wing, 8.2)
    s.box((-11.5, 7, 13.6), (16.4, 9.4, 14.2), pale)
    s.box((-11.5, (11.6 + peak) / 2, 14.2), (17.6, peak - 11.6, 15.6), PLASTER)
    s.box((-11.5, 11.6, 14.2), (18.4, 0.9, 16.4), TIMBER)
    for k in range(6):
        s.box((-18.9 + k * 2.96, 10.8, 14.4), (0.8, 0.8, 16.6), TIMBER)
    gable_wall(s, (-11.5, 0, 11.4), 21.2, 17.6, wing, PLASTER, 90)
    corners(s, 17.6, 15.6, 12, peak, TIMBER, at=(-11.5, 14.2))
    face = timber(16.8, peak - 12, TIMBER, (-3.6, 3.6), ((-8, 0.8, -4.2, 7.4), (8, 0.8, 4.2, 7.4)))
    face.box((0, 14.4, 0), (8.4, 0.7, 0.5), TIMBER)
    s.add(face, (-11.5, 12, 22))
    s.win((-11.5, 16.6, 22), 5, 5, 0, True, flowers=True, bars=(2, 1))
    s.win((-11.5, 23.8, 22), 2.6, 2.6, 0)
    s.win((-11.5, 6.6, 20.7), 6.6, 4.8, 0, True, bars=(3, 1))
    roof(s.top, (-11.5, 0, 11.6), 24, wing, TILE, TIMBER, yaw=90, tile=4.6, course=3.8)
    # Porch and gallery.
    p = s.porch
    p.box((9.4, 0.2, 14.4), (24, 2.2, 9.6), STONE)
    for k in range(6):
        for j in range(3):
            p.box((-0.6 + k * 4 + j % 2 * 0.6, 1.3, 11.4 + j * 3), (3.7, 0.28, 2.8), shade(STONE, (1.02, 1.1, 0.95)[(k + j) % 3]))
    for k in range(16):
        p.box((-2 + k * 1.52, 11.4, 14.2), (1.46, 0.8, 9.4), shade(TIMBER, (1.12, 1.24, 1.04)[k % 3]))
    for x in (0, 7, 14, 20.6):
        p.box((x, 6.2, 18), (1, 9.8, 1), TIMBER).box((x, 1.9, 18), (1.5, 1.2, 1.5), TIMBER).box((x, 10.6, 18), (1.5, 0.7, 1.5), TIMBER)
        p.box((x, 13.4, 18.2), (0.7, 3.4, 0.7), TIMBER)
        for q in (-1, 1):
            if -1 < x + q < 21:
                plank(p, (x, 8.4), (x + q * 2.2, 10.9), 0.55, 0.6, TIMBER, 18)
    p.box((9.9, 14.9, 18.2), (22.6, 0.6, 1), shade(TIMBER, 1.2)).box((9.9, 12.3, 18.2), (22.6, 0.4, 0.6), shade(TIMBER, 1.1))
    for k in range(15):
        p.box((0.8 + k * 1.4, 13.6, 18.2), (0.4, 2.4, 0.35), shade(TIMBER, 1.2)).box((0.8 + k * 1.4, 13.6, 18.2), (0.6, 0.6, 0.5), shade(TIMBER, 1.3), pitch=45)
    s.entry("WH_DOOR_BOLD", (6.6, 1.3, d / 2 - 0.1), frame=shade(TIMBER, 1.05))
    s.win((15.4, 6.8, d / 2 - 0.3), 4.4, 4.4, 0, True, "WH_SHUTTER_RED")
    s.entry("WH_DOOR_BOLD", (5.4, 12, d / 2 - 0.2), 4.4, 7.04)
    s.parts[-1] = (*s.parts[-1][:3], 0.88)
    s.win((12, 16.4, d / 2 - 0.3), 3.6, 4, 0, True)
    s.box((3.2, 0, 21), (9, 1.6, 3.6), shade(STONE, 0.92))
    s.quoins(w - 0.6, d - 0.6, 2.6, 11.2, STONE).quoins(16.4, 14.2, 2.6, 10.4, STONE, (-11.5, 13.6))
    s.stones(w - 0.6, d - 0.6, 2.6, 11.4, pale, seed=31, share=0.42).stones(16.4, 14.2, 2.6, 10.4, pale, (-11.5, 13.6), 32, 0.5)
    s.flue(14, -4, 26, 41, 3.6).flue(-17.5, -3, 26, 39.5)
    s.light((2.2, 8.4, d / 2), 0).light((-19.7, 9, 18.6), -90)
    s.part("WH_CLIMBER", (20, 1.2, d / 2 + 0.2))
    for x, z, k in ((18.6, 15.6, 0), (19.4, 13, 1)):  # casks on the porch
        barrel(p, x, 1.3, z)
    s.settle(("FOOT_WEEDS", -16.4, 21, 0, 0.8), ("FOOT_STONES", -6.2, 21, 0, 0.9), ("FOOT_WEEDS", -20, 16, -90, 0.8), ("FOOT_STONES", -w / 2, 8, -90), ("LOG_PILE", -w / 2, -2.6, -90), ("FOOT_WEEDS", -14, -d / 2, 180), ("FOOT_STONES", -4, -d / 2, 180),
             ("FOOT_WEEDS", 17.5, -d / 2, 180, 1.1), ("FOOT_STONES", w / 2, -8, 100), ("FOOT_WEEDS", w / 2, 3, 90)).butt(9.6, -d / 2, 180)
    # Arm for the sign.
    s.box((-18.6, 11, 24.6), (0.5, 0.5, 5.6), IRON).beam((-18.6, 8.8, 22.1), (-18.6, 10.9, 24.6), 0.3, IRON).box((-18.6, 11, 27.4), (0.7, 0.9, 0.5), IRON)
    s.part("WH_INN_SIGN", (-18.6, 10.7, 25.2))
    return s


def stable():
    """Open cart shed with a hay loft."""
    s, w, d = House(), 34, 20
    line = [(12.6, 11), (0, 24)]
    wood = (0x8E6A48, 0x82603F, 0x99744F)
    plinth(s, w, d, 1.2, 5)
    s.box((0, 6.4, -d / 2 + 0.8), (w - 1, 10.4, 0.7), wood[1])
    for k in range(13):
        s.box((-15.2 + k * 2.53, 6.4 + k % 3 * 0.08, -d / 2 + 0.7), (2.44, 10.4, 0.9 + k % 2 * 0.14), wood[k % 3])
    for x in (-1, 1):
        for k in range(9):
            s.box((x * (w / 2 - 0.8), 6.6, -8.5 + k * 2.13), (0.75 + k % 2 * 0.2, 10.8 - k % 3 * 0.15, 2.05), wood[k % 3])
        s.box((x * (w / 2 - 0.3), 3.2, 0), (0.5, 0.8, 18.6), TIMBER).box((x * (w / 2 - 0.3), 10.4, 0), (0.5, 0.8, 18.6), TIMBER)
        s.hull([(x * (w / 2 - 0.6) + e, y, z) for e in (-0.4, 0.4) for y, z in ((12, 9.4), (12, -9.4), (22.4, 0))], wood[1])
        for k in range(-4, 5):
            s.box((x * (w / 2 - 0.4), 12 + (10.4 - abs(k) * 2.1) / 2, k * 2.0), (0.7, 10 - abs(k) * 2.1, 1.85), wood[k % 3])
    for x in (-16.2, -5.4, 5.4, 16.2):
        s.box((x, 6.6, d / 2 - 0.9), (1.2, 10.8, 1.2), TIMBER).box((x, 1.4, d / 2 - 0.9), (1.9, 1.6, 1.9), STONE)
        for q in (-1, 1):
            if abs(x + q) < 16:
                plank(s, (x, 8.6), (x + q * 2.6, 11.6), 0.7, 0.7, TIMBER, d / 2 - 0.9)
    s.box((0, 12.2, d / 2 - 0.9), (w, 1.1, 1.3), TIMBER)
    for k in range(4):
        s.box((0, 11, -7.7 + k * 2.5), (w - 2.5, 0.7, 2.4), wood[k % 3])
    for k, (x, z, y) in enumerate(((-11, -6, 1.2), (-11, -6, 4.4), (-7, -5, 1.2), (11.5, -5, 1.2), (-3, -4, 11.5), (4, -5, 11.5), (-12.6, 1, 1.2))):
        s.box((x, y + 1.6, z), (4.4, 3.1, 3), shade(HAY, 0.9 + k % 3 * 0.05), yaw=x * 3)
        for q in (-1.2, 1.2):
            s.box(turn((q, 0, 0), x * 3) + (x, y + 1.6, z), (0.22, 3.24, 3.14), shade(HAY, 0.68), yaw=x * 3)
        for j in range(3):
            s.box(turn((j * 1.4 - 1.4, 0, 1.55), x * 3) + (x, y + 0.5 + j % 2, z), (0.9, 0.14, 0.7), shade(HAY, 1.05), yaw=x * 3 + 40 * j)
    for k in range(3):
        s.box((5.4, 2.4 + k * 2, 0), (0.6, 1.7, 17), wood[k])
    trough = Shape().box((0, 0.3, 0), (6, 0.5, 2.4), wood[1])
    for z in (-1.05, 1.05):
        trough.box((0, 1.4, z), (6.2, 2, 0.4), wood[0])
    for x in (-3, 3):
        trough.box((x, 1.4, 0), (0.4, 2, 2), wood[1]).box((x * 0.8, 0.7, 0), (0.5, 1.9, 3), TIMBER)
    s.add(trough, (11, 0.8, 6))
    s.part("WH_TROUGH_WATER", (11, 2.7, 6))
    for x in (-15, -13.4):  # ladder to the loft
        s.beam((x, 1.2, 5.4), (x, 12.4, 2.2), 0.4, TIMBER)
    for k in range(7):
        s.beam((-15, 2.6 + k * 1.45, 5.0 - k * 0.414), (-13.4, 2.6 + k * 1.45, 5.0 - k * 0.414), 0.28, TIMBER)
    s.beam((5.9, 1.4, 7.6), (6.6, 8, 6.6), 0.24, wood[2]).box((5.85, 1.3, 7.7), (1.5, 0.22, 0.22), IRON)
    for x in (5.2, 5.85, 6.5):
        s.beam((x, 1.3, 7.7), (x - 0.1, -0.1, 7.9), 0.15, IRON)
    for k in range(6):  # horseshoe over the middle bay
        a, b = (math.pi * (0.1 + 0.8 * t / 6) + math.pi for t in (k, k + 1))
        s.beam((math.cos(a) * 0.9, 12.7 + math.sin(a) * 0.9, 9.9), (math.cos(b) * 0.9, 12.7 + math.sin(b) * 0.9, 9.9), 0.3, IRON)
    roof(s, (0, 0, 0), w + 3, line, (0x9A7650, 0x8D6A46, 0xA5815A), TIMBER, tile=4.6, course=4.2)
    s.box((8, 19.5, 6), (6, 5, 6), wood[0])
    roof(s, (8, 0, 5.5), 9, [(4.4, 21.4), (0, 25.6)], (0x9A7650, 0x8D6A46), TIMBER, 0.6, 2, 90, 0.8, 2.2, 2)
    s.box((8, 19.6, 9.0), (3.8, 4, 0.4), 0x2C231C).box((8, 21.8, 9.2), (5, 0.6, 0.8), TIMBER).box((8, 17.4, 9.2), (5, 0.6, 0.8), TIMBER)
    s.part("WH_LOFT_DOOR", (6.1, 17.7, 9.4))
    s.settle(("FOOT_WEEDS", w / 2, 3, 90), ("LOG_PILE", w / 2, -5, 90), ("FOOT_STONES", w / 2, 9, 60, 0.8), ("FOOT_WEEDS", -9, -d / 2, 180, 1.1), ("FOOT_STONES", 6, -d / 2, 180), ("FOOT_STONES", -w / 2, -8.6, -120), ("FOOT_WEEDS", -w / 2, 2, -90))
    s.light((5.4, 9.4, d / 2 - 0.3), 0)
    return s


def guild():
    """The shop. Blue roofs, a brass and glass dome with a surveying scope, and a compass rose over the door."""
    s, w, d = House(), 48, 26
    line = [(16.4, 23), (11, 28), (0, 42)]
    pale = shade(STONE, 1.14)
    plinth(s.foot, w, d, 2.4, 6)
    top = under(line, 12.7)
    s.box((0, 7.6, 0), (w - 0.6, 10.6, d - 0.6), pale)
    s.box((0, 13.2, 0), (w + 0.6, 1, d + 0.6), TIMBER)
    s.box((0, (13.6 + top) / 2, 0), (w - 0.4, top - 13.6, d - 0.4), PLASTER)
    gable_wall(s, (0, 0, 0), w - 0.4, d - 0.4, line, PLASTER)
    corners(s, w - 0.4, d - 0.4, 13.6, top, TIMBER, 1.6)
    h = top - 13.6
    for z, yaw in ((d / 2 - 0.2, 0), (-d / 2 + 0.2, 180)):
        s.add(timber(w - 1.6, h, TIMBER, (-20, -12, 12, 20), ((-23, 0.8, -20.4, h - 1), (23, 0.8, 20.4, h - 1))), (0, 13.6, z), yaw)
        for x in (-16, 16):
            s.win((x, 13.6 + h / 2, z), 4.6, 5.6, yaw, x < 0, "WH_SHUTTER_BLUE" if yaw == 0 else None, (1, 2))
            s.win((x, 7.4, z), 6, 5.2, yaw, yaw == 0, bars=(2, 1))
    for side in (1, -1):
        s.add(timber(d - 1.6, h, TIMBER, (-6, 6), ((-12, 0.8, -6.6, h - 1), (12, 0.8, 6.6, h - 1))), (side * (w / 2 - 0.2), 13.6, 0), side * 90)
        s.win((side * (w / 2 - 0.2), 13.6 + h / 2, 0), 4.6, 5.6, side * 90, side > 0, bars=(1, 2))
        s.win((side * (w / 2 - 0.2), 31, 0), 3.4, 4, side * 90)
        s.win((side * (w / 2 - 0.3), 7.4, 0), 5, 5, side * 90, True, bars=(2, 1))
    roof(s.top, (0, 0, 0), w + 3.8, line, BLUE, TIMBER, 0.8, tile=4.8, course=4)
    # Entrance bay with its own gable.
    bay = [(12.4, 24.4), (8, 28.8), (0, 41.5)]
    peak = under(bay, 9.6)
    plinth(s.foot, 20, 12, 2.4, 7, (0, 14))
    s.box((0, 7.6, 14), (19.4, 10.6, 11.4), pale)
    s.box((0, 13.2, 14.4), (21, 1.2, 13), TIMBER)
    for k in range(8):
        s.box((-9.1 + k * 2.6, 12.4, 20.4), (0.8, 0.8, 1.4), TIMBER)
    s.box((0, (13.7 + peak) / 2, 14.2), (19.2, peak - 13.7, 12), PLASTER)
    gable_wall(s, (0, 0, 10), 20.4, 19.2, bay, PLASTER, 90)
    corners(s, 19.2, 12, 13.7, peak, TIMBER, 1.6, at=(0, 14.2))
    roof(s.top, (0, 0, 10.6), 23.4, bay, BLUE, TIMBER, 0.8, yaw=90, tile=4.8, course=4)
    s.entry("WH_DOOR_GUILD", (0, 1.2, 19.8), 6.4, 8.6, 0, STONE, True, STONE)
    for x in (-1, 1):
        s.win((x * 6.9, 7.2, 19.7), 2.4, 4.6)
        s.light((x * 4.9, 10.4, 20.1), 0)
    s.cylinder((0, 21.8, 20), 6, 1.1, BRASS, 20, pitch=90)
    s.cylinder((0, 21.8, 20.4), 5.2, 1.1, 0xDCCDA4, 20, pitch=90)
    for k in range(16):
        a = k * math.pi / 8
        s.box((math.sin(a) * 4.75, 21.8 + math.cos(a) * 4.75, 21.5), (0.24, 0.8 if k % 4 else 0.5, 0.2), IRON, roll=-math.degrees(a))
    s.add(star(2.9, (0x9C3F2B, 0xC4603F), thick=0.25, yaw=45, flat=False), (0, 21.8, 21.5))
    s.part("WH_GUILD_ROSE", (0, 21.8, 21.6))
    s.win((0, 32, 20.2), 3, 3.4, 0, True)
    s.quoins(w - 0.6, d - 0.6, 2.6, 13, STONE).quoins(19.4, 11.4, 2.6, 12.8, STONE, (0, 14))
    s.stones(w - 0.6, d - 0.6, 2.6, 13, pale, seed=41, share=0.32, long=3.2, course=1.5).stones(19.4, 11.4, 2.6, 12.8, pale, (0, 14), 42, 0.4)
    # The drum under the survey dome.
    s.box((0, 42, 0), (13, 9, 13), PLASTER)
    corners(s, 13, 13, 38, 46.4, TIMBER)
    for face in range(4):
        s.add(timber(12, 6, TIMBER, (-3.4, 3.4)), turn((0, 40.4, 6.5), face * 90), face * 90)
    s.box((0, 46.8, 0), (15, 1.2, 15), TIMBER)
    s.part("WH_GUILD_DOME", (0, 47.4, 0))
    s.flue(-17, -5, 32, 47, 3.6)
    s.settle(("FOOT_WEEDS", 11.6, 13.6, 20, 0.7), ("FOOT_STONES", -10.8, 14, -10, 0.8), ("FOOT_STONES", w / 2, 10, 70), ("FOOT_WEEDS", w / 2, -2, 90), ("LOG_PILE", 12, -d / 2, 180), ("FOOT_WEEDS", 0, -d / 2, 180, 1.1), ("FOOT_STONES", -9, -d / 2, 180),
             ("FOOT_STONES", -w / 2, -9.6, -110), ("FOOT_WEEDS", -w / 2, 2, -90)).butt(-20, -d / 2, 180)
    # Map tables under the awnings.
    for x in (-1, 1):
        s.part("WH_GUILD_AWNING", (x * 16.8, 12.1, 12.7))
        for e in (-6, 6):
            s.box((x * 16.8 + e, 3.6, 18), (0.6, 12, 0.6), TIMBER).box((x * 16.8 + e, 0.4, 18), (1.1, 1, 1.1), STONE)
        s.box((x * 16.8, 9.5, 18), (12.6, 0.45, 0.45), TIMBER)
        s.part("WH_MAP_TABLE", (x * 16.8, 0.2, 15.6))
    return s


def awning(wide, drop, reach, cloth, trim, stripes=6, scallop=1.5):
    """Striped cloth sagging from a rail at the origin out to +Z, with a scalloped front edge."""
    s, cell, n = Shape(), wide / stripes, 4
    line = [(reach * t, -drop * t - 0.45 * math.sin(math.pi * t)) for t in np.linspace(0, 1, n + 1)]
    for k in range(stripes):
        x0, c = -wide / 2 + k * cell, (cloth, trim)[k % 2]
        for (z0, y0), (z1, y1) in zip(line, line[1:]):
            s.hull([(x, y + e, z) for x in (x0, x0 + cell) for z, y in ((z0, y0), (z1, y1)) for e in (0, -0.16)], c)
        z, y = line[-1]
        s.hull([(x0 + cell * (0.5 - 0.5 * math.cos(math.pi * t)), y - scallop * math.sin(math.pi * t), z + e) for t in np.linspace(0, 1, 6) for e in (-0.08, 0.08)] + [(x0 + q, y, z + e) for q in (0, cell) for e in (-0.08, 0.08)], shade(c, 0.93))
    s.beam((-wide / 2 - 0.2, 0, 0), (wide / 2 + 0.2, 0, 0), 0.35, TIMBER, 6)
    return s.beam((-wide / 2 - 0.2, line[-1][1], reach), (wide / 2 + 0.2, line[-1][1], reach), 0.26, TIMBER, 6)


def dome():
    """Glass dome on a brass ring, with the scope through it: the whole of it turns."""
    s = Shape()
    lathe(s, (0, 0, 0), [(6.9, 0), (6.9, 1.4), (6.4, 1.4), (6.2, 4), (5.4, 5.6), (4.1, 7.2), (2.4, 8.4), (0.6, 9)], lambda i, k: BRASS if i < 2 else (0x7FA9B6, 0x91B9C4)[(k + i) % 2], 16)
    for k in range(8):
        a = math.pi * k / 4 + math.pi / 16 * 2
        pts = [(math.sin(a) * r, y, math.cos(a) * r) for r, y in ((6.5, 1.2), (6.3, 4), (5.5, 5.7), (4.2, 7.3), (2.4, 8.5), (0.3, 9.1))]
        for p, q in zip(pts, pts[1:]):
            s.beam(p, q, 0.42, BRASS)
    for r, y in ((6.36, 4), (4.2, 7.25)):
        for k in range(16):
            a, b = math.pi * k / 8, math.pi * (k + 1) / 8
            s.beam((math.sin(a) * r, y, math.cos(a) * r), (math.sin(b) * r, y, math.cos(b) * r), 0.3, shade(BRASS, 0.85))
    s.cylinder((0, 8.8, 0), 0.9, 0.8, BRASS, 10, 0.4).cylinder((0, 9.4, 0), 0.4, 1.4, BRASS, 8, 0.05)
    way = np.array((0, 9.0, 13.0)) / math.hypot(9, 13)
    for a, b, q in ((0, 11.6, 2.2), (6.8, 7.3, 2.7), (10.4, 15.4, 2.7), (15.2, 15.9, 3.3)):
        s.beam(np.array((0, 3.1, 0)) + way * a, np.array((0, 3.1, 0)) + way * b, q, BRASS if q < 2.6 else shade(BRASS, 0.86), 12)
    s.beam(np.array((0, 3.1, 0)) + way * 15.8, np.array((0, 3.1, 0)) + way * 16, 2.5, 0x4C7F92, 12)
    return s.beam(np.array((0, 5.0, 0)) + way * 8.5, np.array((0, 5.0, 0)) + way * 13.5, 0.8, IRON, 8)


def spire(s, rings, colors, course, wide):
    """Tiles on a square flared roof. rings are (half width, y) from eave to tip."""
    rng = np.random.default_rng(3)
    for (h0, y0), (h1, y1) in zip(rings, rings[1:]):
        rows = max(1, round(math.hypot(h0 - h1, y1 - y0) / course))
        for j in range(rows):
            a, b = j / rows, (j + 1) / rows
            ha, hb, ya, yb = h0 + (h1 - h0) * a, h0 + (h1 - h0) * b, y0 + (y1 - y0) * a, y0 + (y1 - y0) * b
            n = max(1, round(2 * ha / wide))
            cut = [-1, *((np.arange(n) + (1 if j % 2 else 0.5)) * 2 / n - 1), 1]
            for face in range(4):
                for u, v in zip(cut, cut[1:]):
                    if v - u > 0.02:
                        low, out = ya - rng.uniform(0, 0.5), 0.55 + rng.uniform(0, 0.2)
                        pts = [(u * ha, low, ha + out), (v * ha, low, ha + out), (u * hb, yb, hb + 0.15), (v * hb, yb, hb + 0.15), (u * ha, low, ha - 0.3), (v * ha, low, ha - 0.3), (u * hb, yb, hb - 0.5), (v * hb, yb, hb - 0.5)]
                        s.hull([turn(p, face * 90) for p in pts], shade(colors[int(rng.integers(len(colors)))], rng.uniform(0.92, 1.04)))
        for x in (-1, 1):
            for z in (-1, 1):
                s.beam((x * (h0 + 0.3), y0, z * (h0 + 0.3)), (x * (h1 + 0.2), y1, z * (h1 + 0.2)), 1.1 if h0 > 6 else 0.8, shade(colors[0], 0.8), 6)
    return s


def waytower():
    """Skyline landmark, 128 studs."""
    s = House()
    pale = shade(STONE, 1.14)
    s.box((0, 0, 0), (31, 8, 31), STONE)
    s.base(32, 32, 2.2, seed=8, into=s.foot).stones(31, 31, 2.7, 4, STONE, seed=9, share=1, long=3.4, course=1.3, proud=0.4, into=s.foot)
    s.box((0, 4.3, 0), (31.6, 0.8, 31.6), shade(STONE, 1.12))
    s.box((0, 34, 0), (26, 60, 26), pale, top=0.8)
    for y, q in ((18, 25.2), (34, 24.2), (50, 23)):
        s.box((0, y, 0), (q, 1.1, q), STONE).box((0, y + 0.8, 0), (q + 0.7, 0.6, q + 0.7), shade(STONE, 1.1))
    rng = np.random.default_rng(9)
    for face in range(4):
        r = Shape()
        for k in range(18):
            y = 6.5 + k * 3.1
            half = 13 - (y - 4) / 60 * 2.6
            for x in (-1, 1):
                r.box((x * (half - 1.4 - k % 2 * 0.6), y, half - 0.1), (3 + k % 2 * 1.2, 2.2, 0.9), shade(STONE, 0.95 + k % 3 * 0.06))
        for k in range(46):
            y, x = 5.8 + k * 1.16, rng.uniform(-6.4, 6.4)
            long = rng.uniform(2, 3.8)
            if min(abs(y - q) for q in (18.5, 34.5, 50.5)) > 1.4 and (abs(x) > 2.6 + long / 2 or min(abs(y - q) for q in (26.6, 42.6, 56.6)) > 4.6) and not (face == 0 and y < 14):
                r.box((x, y, 13 - (y - 4) / 60 * 2.6), (long, 1.1, 0.55), shade(STONE, rng.choice([0.97, 1.05, 1.12])))
        for y in (26, 42, 56):
            r.add(window(2.6, 5.4, STONE, 0x3C5566, bars=(1, 2), arch=1.4), (0, y, 13 - (y - 4) / 60 * 2.6))
            if y == 42 or (y == 26 and face == 0):
                s.glow.add(Shape().box((0, 0, 0.2), (2.2, 5, 0.12), LIT), turn((0, y, 13 - (y - 4) / 60 * 2.6), face * 90), face * 90)
        s.add(r, yaw=face * 90)
    s.box((0, 3.6, 16), (12, 11, 6), pale).box((0, 9.4, 16), (13, 0.8, 6.8), STONE)
    s.entry("WH_DOOR_TOWER", (0, 1.2, 18.9), 5.4, 7.2, 0, STONE, True, STONE)
    for x in (-1, 1):
        s.light((x * 4.9, 7.6, 19), 0)
        s.beam((x * 9.4 - 2.4, 17.2, 13.6), (x * 9.4 + 2.4, 17.2, 13.6), 0.4, IRON, 6).box((x * 9.4, 17.2, 13), (0.5, 0.5, 1.4), IRON)
        s.part("WH_BANNER_HOT", (x * 9.4, 17.1, 13.8), 0, 0.72)
    # Dial room, jettied out on brackets.
    for face in range(4):
        r = Shape()
        for x in (-11, -5.5, 0, 5.5, 11):
            r.hull([(x + e, y, z) for e in (-0.6, 0.6) for y, z in ((64.4, 9), (64.4, 14.4), (58, 10.2))], TIMBER)
        r.add(timber(27, 19, TIMBER, (-11, 11), ((-10.6, 1, -7, 5), (10.6, 1, 7, 5), (-10.6, 18, -7, 14), (10.6, 18, 7, 14))), (0, 65, 14))
        r.cylinder((0, 74.6, 13.4), 8.4, 1.6, BRASS, 24, pitch=90)
        r.cylinder((0, 74.6, 14), 7.4, 1.4, 0xDCCDA4, 24, pitch=90)
        for k in range(16):
            a = k * math.pi / 8
            r.box((math.sin(a) * 6.8, 74.6 + math.cos(a) * 6.8, 15.45), (0.32, 1.1 if k % 4 else 0.5, 0.2), IRON, roll=-math.degrees(a))
        r.add(star(4.2, (0x9C3F2B, 0xC4603F), thick=0.3, yaw=45, flat=False), (0, 74.6, 15.4))
        s.add(r, yaw=face * 90)
        s.part("WH_TOWER_ROSE", turn((0, 74.6, 15.5), face * 90), face * 90)
        s.box(turn((0, 92, 14.5), face * 90), (6, 5.8, 6), PLASTER, yaw=face * 90)
        s.add(casement(3, 3.4), turn((0, 91.8, 17.5), face * 90), face * 90)
        s.glow.add(Shape().box((0, 0, 0.18), (2, 2.8, 0.14), LIT), turn((0, 91.8, 17.5), face * 90), face * 90)
        roof(s.top, turn((0, 0, 14), face * 90), 9.4, [(4.6, 93.8), (0, 100)], TILE, TIMBER, 0.6, 2, face * 90 + 90, 0.8, 2.4, 2.4)
        x, z = 15.4 * (1 if face < 2 else -1), 15.4 * (1 if face % 2 else -1)
        s.top.cylinder((x, 84.6, z), 0.9, 1.6, BRASS, 8, 0.4).beam((x, 85, z), (x, 95.4, z), 0.4, TIMBER, 6).cylinder((x, 95.3, z), 0.5, 1.1, BRASS, 8, 0.05)
        s.part("WH_FLAG", (x, 93.2, z), 40)
    s.box((0, 64.8, 0), (30, 1.2, 30), TIMBER)
    s.box((0, 74.5, 0), (28, 19, 28), PLASTER)
    corners(s, 28, 28, 65.4, 84, TIMBER, 2)
    s.box((0, 84.4, 0), (30, 1.4, 30), TIMBER)
    # Flared spire.
    rings = [(17.4, 83.6), (17.1, 85), (12.4, 90), (7.8, 101), (3.6, 116), (0.4, 130)]
    lathe(s.top, (0, 0, 0), [((r - 0.35) * math.sqrt(2), y) for r, y in rings], lambda i, k: TIMBER if i == 0 else 0x8A3E28, 4)
    spire(s.top, rings[1:], TILE, 4.6, 6)
    s.top.beam((0, 128, 0), (0, 140, 0), 0.7, BRASS, 6).rock((0, 131, 0), (2.6, 2.6, 2.6), BRASS, 3, 20)
    s.part("WH_TOWER_VANE", (0, 136, 0))
    s.part("WH_DOVES", (0, 104, 0))
    s.settle(("FOOT_WEEDS", -11.5, 16, 0, 0.9), ("FOOT_STONES", 12.5, 16, 10), ("FOOT_STONES", 16, 10, 80), ("FOOT_WEEDS", 16, -4, 90, 1.2), ("FOOT_WEEDS", 6, -16, 180, 1.1), ("FOOT_STONES", -5, -16, 180, 1.2), ("FOOT_STONES", -15, -15.4, 225, 1.1), ("FOOT_WEEDS", -16, 3, -90, 1.1))
    return s


# ---------------------------------------------------------------- moving parts shared by the buildings
def cloth(points, wide, thick, colors, side=(1, 0, 0)):
    """Hanging or flying strip through the points, in bands of colour. wide: one width, or one per point."""
    s, side = Shape(), np.array(side, float)
    wide = [wide] * len(points) if isinstance(wide, (int, float)) else wide
    for k, (p, q) in enumerate(zip(points, points[1:])):
        way = np.array(q, float) - p
        n = np.cross(way, side)
        n = n / np.linalg.norm(n) * thick / 2
        s.hull([np.array(a, float) + side * w * e + n * f for a, w in ((p, wide[k]), (q, wide[k + 1])) for e in (-0.5, 0.5) for f in (-1, 1)], colors[k % len(colors)])
    return s


def lamp_parts(kit):
    kit.mesh("WH_LAMP_LIGHT_GLOW", Shape().cylinder((0, -0.8, 0), 0.46, 1.45, LIT, 6, 0.54), solid=False, anim="Flicker", effect="Lamp")


def wall_foot(kit):
    """What gathers at the foot of a wall behind it (-Z): stones, weeds, logs, a rain butt."""
    s, r = Shape(), np.random.default_rng(12)
    for k, (x, z, w) in enumerate(((-1.9, 0.8, 1.9), (0.2, 1.3, 2.8), (2.0, 0.8, 1.6))):
        s.rock((x, 0.1, z), (w * 1.25, w * 0.95, w), shade(STONE, (0.92, 1.04, 0.86)[k]), 30 + k, 13)
    kit.mesh("WH_FOOT_STONES", s, solid=False)
    s = Shape()
    s.hull([(x, -0.8, z) for x, z in ((-3.8, 0.2), (-2.6, 2.0), (-0.6, 2.7), (1.7, 2.2), (3.6, 0.9), (3.9, -0.6), (-3.9, -0.6))] + [(-2.2, 0.55, 0), (0.2, 0.95, 0.1), (2.3, 0.5, -0.1), (-0.4, 0.55, 1.3), (1.6, 0.35, 1.2)], TURF[2])
    for k, (x, z, n, h) in enumerate(((-1.7, 0.8, 8, 2.3), (1.4, 0.8, 8, 2.8))):
        clump(s, n, 0.8, h, 0.85, 0.55, TURF, 40 + k, (x, 0.4, z))
    for k in range(2):  # dock leaves
        frond(s, (1.1, 0.5, 1.1), 140 * k + 20, 1.9, 0.95, 1.1, 0.5, (0x6C9A48, 0x7BA64C)[k % 2], 0x4C7836, 1)
    for x, z, h in ((-1.0, 1.0, 3.0),):  # yellow ragwort
        bloom(s, x, z, h, (0.12, 0.2), 0.3, 0xD8B64E, 0xB98A34, 0x5E8F3E)
    kit.mesh("WH_FOOT_WEEDS", s, solid=False, anim="Foliage")
    s = Shape()
    for row in range(3):
        for k in range(4 - row):
            x, q = (k - (3 - row) / 2) * 1.9, 0.95 * r.uniform(0.86, 1.02)
            z, y, tone = 0.15 + r.uniform(-0.15, 0.2), 0.6 + row * 1.6, r.uniform(0.85, 1.12)
            rim = [(x + math.cos(a) * q, y + math.sin(a) * q, e) for e in (z, z + 3.3) for a in np.arange(6) * math.pi / 3]
            s.poly(rim, [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11), *((i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6))], [shade(0xB99468, tone), shade(0xC49C6C, tone)] + [shade(0x6E5038, tone * (0.92 + i % 2 * 0.12)) for i in range(6)])
    for x in (-4.3, 4.3):
        s.box((x, 1.9, 1.7), (0.6, 5.2, 0.6), TIMBER, roll=x * -1.2)
    kit.mesh("WH_LOG_PILE", s)
    kit.mesh("WH_RAIN_BUTT", barrel(Shape(), 0, -0.3, 1.7, 1.15).rock((1.5, 0, 2.6), (1.5, 1.1, 1.3), STONE, 4).rock((-1.4, 0, 2.8), (1.1, 0.8, 1), shade(STONE, 0.88), 5))
    kit.mesh("WH_BUTT_WATER", Shape().cylinder((0, 0, 0), 1.05, 0.12, 0x3F7488, 12), solid=False, effect="Water")


def parts(kit):
    lamp_parts(kit)
    wall_foot(kit)
    for name, color, metal, w, h in (("GUILD", 0x2F5F7C, BRASS, 6.4, 8.6), ("TOWER", HOT, BRASS, 5.4, 7.2)):
        kit.mesh(f"WH_DOOR_{name}", leaf(color, metal, w, h))
    for name, color in (("GREEN", GREEN), ("RED", RED), ("BLUE", 0x2F5F7C)):
        kit.mesh(f"WH_SHUTTER_{name}", shutter(color), solid=False)
    kit.mesh("WH_LOFT_DOOR", leaf(0x82603F, IRON, 3.8, 3.8))

    s = Shape()
    lathe(s, (0, 0, 0), [(0.62, 0), (0.46, 1.7), (0.66, 1.8), (0.62, 2.2), (0.4, 1.4)], lambda i, k: 0x4A3A32 if i > 2 else CLAY, 6)
    kit.mesh("WH_CHIMNEY_POT", s, solid=False, effect="Smoke", emit=(0, 2.3, 0))

    s = Shape()  # inn sign: a board with a frothing mug on both faces, on two links
    for z in (-1.1, 1.1):
        s.beam((0, 0.1, z), (0, -0.7, z), 0.16, IRON)
    s.box((0, -2.6, 0), (0.34, 3.4, 3.5), shade(TIMBER, 1.3)).box((0, -0.85, 0), (0.6, 0.34, 4), TIMBER).box((0, -4.35, 0), (0.6, 0.34, 4), TIMBER)
    for z in (-1.8, 1.8):
        s.box((0, -2.6, z), (0.6, 3.6, 0.34), TIMBER)
    s.cylinder((0, -3.7, 0.2), 0.86, 1.9, BRASS, 12, 0.8).cylinder((0, -3.45, 0.2), 0.92, 0.22, shade(BRASS, 0.75), 12).cylinder((0, -2.35, 0.2), 0.88, 0.22, shade(BRASS, 0.75), 12)
    for k, (x, z) in enumerate(((0.3, 0.5), (-0.3, 0.1), (0.2, -0.3), (0, 0.3))):
        s.rock((x, -1.75 + 0.1 * (k == 3), z), (0.95, 0.7, 0.95), 0xE2D6BC, k, 10)
    for a, b in (((-2.1, -0.65), (-2.1, -1.2)), ((-2.1, -1.2), (-3.1, -1.2)), ((-3.1, -1.2), (-3.2, -0.6))):
        s.beam((0, *a), (0, *b), 0.34, BRASS)
    kit.mesh("WH_INN_SIGN", s, solid=False, anim="Sway")

    s = Shape()  # hoist: rope, hook and a sack
    s.beam((0, 0.2, 0), (0, -3.6, 0), 0.18, HAY, 6).cylinder((0, -0.5, 0), 0.5, 0.4, TIMBER, 10, pitch=90)
    for a, b in (((0, -3.6), (0.35, -3.95)), ((0.35, -3.95), (0.1, -4.4)), ((0.1, -4.4), (-0.3, -4.1))):
        s.beam((*a, 0), (*b, 0), 0.18, IRON)
    lathe(s, (0, -7.4, 0), [(0.8, 0), (1.15, 0.6), (1.1, 1.6), (0.75, 2.5), (0.25, 2.85), (0.45, 3.3)], lambda i, k: shade(LINEN, (0.84, 0.92)[k % 2]), 10)
    kit.mesh("WH_HOIST", s, solid=False, anim="Sway")

    kit.mesh("WH_GUILD_ROSE", star(4.9, (0x2F5F7C, 0x5C9CBC), thick=0.4, flat=False).cylinder((0, 0, 0.3), 0.7, 0.4, BRASS, 12, pitch=90), solid=False, anim="Roll")
    kit.mesh("WH_TOWER_ROSE", star(6.9, (0x2F5F7C, 0x5C9CBC), thick=0.5, flat=False).cylinder((0, 0, 0.4), 0.9, 0.5, BRASS, 12, pitch=90), solid=False, anim="Roll")
    kit.mesh("WH_GUILD_DOME", dome(), solid=False, anim="Spin")
    kit.mesh("WH_GUILD_AWNING", awning(13, 2.7, 5.9, 0x477D9E, 0xD9CAA4, 5, 1.1), solid=False, anim="Sway")
    kit.mesh("WH_TROUGH_WATER", Shape().box((0, 0, 0), (5.7, 0.2, 1.8), 0x3F7488), solid=False, effect="Water")

    s = Shape().beam((-6, 0, 0), (5, 0, 0), 0.6, BRASS, 6).cylinder((0, -0.6, 0), 0.8, 1.2, BRASS, 8, 0.6)
    s.hull([(5, 2, 0.3), (5, -2, 0.3), (9.4, 0, 0), (5, 2, -0.3), (5, -2, -0.3)], BRASS)
    s.hull([(x, y, z) for x, y in ((-8, 2.4), (-8, -2.4), (-4.6, 0)) for z in (-0.25, 0.25)], BRASS)
    s.hull([(x, y, z) for x, y in ((-2, 0.2), (1.6, 0.2), (2.6, 2), (-0.6, 1.8)) for z in (-0.3, 0.3)], shade(BRASS, 0.9)).hull([(x, y, z) for x, y in ((-0.6, 1.6), (1.2, 1.6), (0.4, 4.4)) for z in (-0.2, 0.2)], shade(BRASS, 1.1))  # a little ship
    kit.mesh("WH_TOWER_VANE", s, solid=False, anim="Spin")

    wave = [(x, 0.45 * math.sin(x * 0.9) - 0.03 * x * x, 0.5 * math.sin(x * 0.95 + 0.4)) for x in np.linspace(0.15, 7.6, 8)]
    s = cloth([(p[0], p[1], p[2]) for p in wave], [3.6, 3.4, 3.1, 2.8, 2.4, 1.9, 1.3, 0.5], 0.14, (HOT,), (0, 1, 0))
    s.add(cloth([(p[0], p[1], p[2]) for p in wave[:-1]], [0.9, 0.86, 0.8, 0.74, 0.66, 0.56, 0.4], 0.26, (0xD9CAA4,), (0, 1, 0)))
    for y in (-1.5, 1.5):
        s.box((0, y, 0), (0.6, 0.3, 0.6), IRON)
    kit.mesh("WH_FLAG", s, solid=False, anim="Sway")

    s = Shape()  # doves: they circle their own origin, nose along the way they fly
    for k, (r, y, a) in enumerate(((23, 0, 0), (26, 2.4, 0.2), (25, -2, 0.42), (29, 1, 0.62), (22, 4, 2.9), (27, 2.6, 3.15))):
        b = Shape().hull([(1.5, 0.1, 0), (0.7, 0.42, 0), (0.7, 0, 0.36), (0.7, 0, -0.36), (0.6, -0.36, 0), (-1.0, 0.12, 0.2), (-1.0, 0.12, -0.2), (-1.0, -0.1, 0)], 0xCFC8BA)
        b.hull([(-0.9, 0, 0), (-2.2, 0.15, 0.55), (-2.2, 0.15, -0.55), (-2.0, 0.02, 0)], 0xB5AEA2).hull([(1.4, 0.15, 0), (1.4, -0.02, 0.08), (1.4, -0.02, -0.08), (1.8, 0, 0)], BRASS)
        for z in (-1, 1):
            up = 0.9 if k % 2 else 0.2
            b.hull([(0.6, 0.12, z * 0.2), (-0.4, 0.1, z * 0.2), (0.75, up, z * 1.5), (-0.35, up, z * 1.5), (0.1, up + 0.12, z * 1.4)], 0xBEB7AA).hull([(0.75, up, z * 1.5), (-0.35, up, z * 1.5), (-0.5, up + 0.1, z * 2.9), (0.2, up + 0.14, z * 1.6)], 0xA29B90)
        s.add(b, turn((0, y, r), math.degrees(a)), math.degrees(a))
    kit.mesh("WH_DOVES", s, solid=False, anim="Bird")

    s, rng = Shape(), np.random.default_rng(8)  # climbing rose on a wall behind it
    for path in ([(0, -0.6, 0.35), (0.3, 3, 0.3), (-0.4, 6.4, 0.3), (0.4, 9.6, 0.3)], [(0.2, 2.4, 0.3), (1.4, 4.6, 0.3), (1.2, 7.4, 0.3)]):
        limb(s, path, [0.26, 0.2, 0.16, 0.08][:len(path)], 0x6A4C36, 0x4A372A, 4)
    for k, (x, y, q) in enumerate(((0, 1.6, 2.2), (0.6, 4.4, 2.8), (-0.4, 7.6, 3.0))):
        mass(s, (x, y, 0.55), (q, q, 1.5), LEAVES, 3, 60 + k, (0.45, 0.62))
    for k in range(8):
        s.rock((rng.uniform(-1.3, 1.6), 1.6 + k * 1.0, rng.uniform(1.0, 1.3)), (0.62, 0.62, 0.5), (0xC4555A, 0xD98A7E)[k % 2], k, 9)
    kit.mesh("WH_CLIMBER", s, solid=False, anim="Foliage")


# ---------------------------------------------------------------- the street
def barrel(s, x, y, z, q=1.0):
    lathe(s, (x, y, z), [(r * q, h * q) for r, h in ((1.1, 0), (1.36, 0.8), (1.45, 1.7), (1.36, 2.6), (1.1, 3.4), (0.95, 3.4), (0.95, 3.2))], lambda i, k: shade(TIMBER, (1.35, 1.55)[k % 2]), 8)
    for h, r in ((0.5, 1.36), (2.5, 1.38)):
        s.cylinder((x, y + h * q, z), r * q, 0.36 * q, IRON, 8)
    return s


def crate(s, x, y, z, w, h, yaw=0, color=0x9C7A52):
    r = Shape().box((0, h / 2, 0), (w - 0.3, h - 0.2, w - 0.3), shade(color, 0.6))
    for face in range(4):
        side, n = Shape(), max(2, round(h / 1.6))
        for k in range(n):
            side.box((0, (k + 0.5) * h / n, w / 2 - 0.12), (w - 0.1, h / n - 0.1, 0.18), shade(color, (1, 0.92, 1.06)[(k + face) % 3]))
        for x_ in (-1, 1):
            side.box((x_ * (w / 2 - 0.22), h / 2, w / 2), (0.36, h, 0.2), shade(color, 0.82))
        r.add(side, yaw=face * 90)
    return s.add(r, (x, y, z), yaw)


def sack(s, x, y, z, color=LINEN, q=1.0):
    return lathe(s, (x, y, z), [(r * q, h * q) for r, h in ((0.9, 0), (1.2, 0.5), (1.15, 1.5), (0.8, 2.3), (0.3, 2.6), (0.55, 3.0))], lambda i, k: shade(color, (0.86, 0.93)[k % 2]), 10)


def wheel(r, spokes=10):
    """Spoked wheel at the origin, turning about Z."""
    s, n = Shape(), spokes * 2
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        s.hull([(math.cos(t) * q, math.sin(t) * q, z) for t in (a, b) for q in (r * 0.82, r * 0.96) for z in (-0.24, 0.24)], shade(TIMBER, (1.25, 1.35)[k // 2 % 2]))
        s.hull([(math.cos(t) * q, math.sin(t) * q, z) for t in (a, b) for q in (r * 0.955, r) for z in (-0.27, 0.27)], IRON)
    for k in range(spokes):
        a = 2 * math.pi * (k + 0.5) / spokes
        s.beam((0, 0, 0), (math.cos(a) * r * 0.84, math.sin(a) * r * 0.84, 0), 0.26, shade(TIMBER, 1.4))
    return s.cylinder((0, 0, -0.5), r * 0.2, 1.0, shade(TIMBER, 1.1), 10, pitch=90).cylinder((0, 0, -0.62), r * 0.09, 1.24, IRON, 8, pitch=90)


def well():
    s = Shape()
    lathe(s, (0, 0, 0), [(4.5, -4), (4.5, 2.4), (4.9, 2.4), (4.9, 3.2), (3.5, 3.2), (3.5, 0.2)], lambda i, k: shade(STONE, (1.0, 0.92)[k % 2] if i < 2 else 1.1 - k % 3 * 0.05), 14)
    for row in range(3):
        for k in range(14):
            a, b = 2 * math.pi * (k + row % 2 / 2 + 0.03) / 14, 2 * math.pi * (k + row % 2 / 2 + 0.97) / 14
            if (k * 7 + row * 5) % 9:
                s.hull([(math.sin(t) * q, -0.7 + row * 1.05 + h, math.cos(t) * q) for t in (a, b) for q in (4.3, 4.78 + (k + row) % 3 * 0.06) for h in (0.06, 0.98)], shade(STONE, (0.9, 1.0, 1.08, 0.95)[(k + row * 3) % 4]))
    for x in (-1, 1):
        s.box((x * 4.2, 6.2, 0), (0.8, 7.6, 0.8), TIMBER).box((x * 4.2, 3.5, 0), (1.2, 0.7, 1.3), TIMBER)
        for z in (-1, 1):
            s.beam((x * 4.2, 7.4, 0), (x * 4.2, 9.4, z * 2.2), 0.45, TIMBER)
    s.beam((-4.9, 8.0, 0), (5.2, 8.0, 0), 0.5, IRON, 6).beam((-3, 8.0, 0), (3, 8.0, 0), 1.1, shade(TIMBER, 1.25), 8)
    for k in range(5):
        s.beam((0.35 + k * 0.24, 8.0, 0), (0.55 + k * 0.24, 8.0, 0), 1.35, HAY, 8)
    s.beam((5.1, 8.0, 0), (5.1, 6.6, 0.5), 0.3, IRON).beam((5.0, 6.6, 0.5), (6.1, 6.6, 0.5), 0.34, shade(TIMBER, 1.4), 6)
    gable_wall(s, (0, 0, 0), 8, 5.6, [(4, 9.6), (0, 14)], PLASTER)
    roof(s, (0, 0, 0), 11, [(4, 9.6), (0, 14)], TILE, TIMBER, 0.6, 2, ridge=0.8, tile=2.2, course=2)
    bucket(s, -5.4, 0, 3.4)
    return s


def bucket(s, x, y, z):
    lathe(s, (x, y, z), [(0.72, 0), (0.98, 1.5), (0.8, 1.5), (0.7, 0.9)], lambda i, k: shade(TIMBER, (1.3, 1.48)[k % 2]), 10)
    for h, r in ((0.25, 0.8), (1.1, 0.95)):
        s.cylinder((x, y + h, z), r, 0.18, IRON, 10)
    return s


def furniture(kit):
    kit.mesh("WH_WELL", well())
    kit.mesh("WH_WELL_WATER", Shape().cylinder((0, 0.9, 0), 3.45, 0.4, 0x3F7488, 14), solid=False, effect="Water", emit=(0, 1.3, 0))
    s = bucket(Shape(), 0, -4.6, 0).beam((0, 0, 0), (0, -2.3, 0), 0.2, HAY, 6)
    for x in (-0.9, 0.9):
        s.beam((0, -2.2, 0), (x, -3.2, 0), 0.13, IRON)
    kit.mesh("WH_WELL_BUCKET", s, solid=False, anim="Sway")
    kit.fit("WH_WELL", "WH_WELL_WATER")
    kit.fit("WH_WELL", "WH_WELL_BUCKET", (0.8, 7.6, 0))

    s, r = Shape(), np.random.default_rng(3)  # fence, 12 studs
    for k, x in enumerate((-6, -3, 0, 3, 6)):
        s.box((x, 0.9 + r.uniform(-0.15, 0.15), 0), (0.75, 5.4, 0.7), shade(TIMBER, 1.1 + k % 2 * 0.1), yaw=r.uniform(-9, 9), roll=r.uniform(-2, 2), top=0.6)
    for y in (1.2, 2.3, 3.2):
        for x in (-3, 3):
            s.box((x, y + r.uniform(-0.08, 0.08), 0.42), (6.3, 0.5, 0.26), shade(TIMBER, r.uniform(1.2, 1.42)), roll=r.uniform(-1.6, 1.6))
    kit.mesh("WH_FENCE", s)

    s = Shape()  # cart with hay
    for k in range(5):
        s.box((-2.16 + k * 1.08, 3, 0), (1.02, 0.45, 9), shade(TIMBER, (1.3, 1.42, 1.24)[k % 3]))
    s.beam((-3.3, 2.4, -0.8), (3.3, 2.4, -0.8), 0.5, TIMBER, 6)
    for x in (-1, 1):
        s.beam((x * 1.8, 2.7, 4), (x * 1.8, 1.1, 11), 0.5, TIMBER, 6).box((x * 1.8, 2.6, 0), (0.5, 0.5, 8.6), TIMBER)
        for y in (3.7, 4.7):
            s.box((x * 2.75, y, 0), (0.26, 0.75, 9.2), shade(TIMBER, 1.2 + (y > 4) * 0.12))
        for z in (-4.2, -1.4, 1.4, 4.2):
            s.box((x * 2.95, 4.1, z), (0.24, 2.4, 0.5), TIMBER)
    s.box((0, 4.2, -4.6), (5.4, 1.9, 0.3), shade(TIMBER, 1.2)).box((1.9, 1.3, 5.6), (0.4, 3.2, 0.4), TIMBER)
    s.hull([(-2.5, 3.2, -4.4), (2.5, 3.2, -4.4), (-2.5, 3.2, 4.2), (2.5, 3.2, 4.2), (-2.4, 5.2, -4), (2.4, 5.3, -3.6), (-2.3, 4.9, 3.6), (2.4, 4.8, 3.2)], shade(HAY, 0.84))
    r = np.random.default_rng(6)
    for k in range(15):
        x, z = r.uniform(-1.7, 1.7), r.uniform(-3.4, 2.8)
        s.rock((x, 5.7 - abs(x) * 0.35 - abs(z + 0.4) * 0.2 + r.uniform(0, 0.5), z), (r.uniform(1.6, 2.8), 1.5, r.uniform(1.6, 2.8)), shade(HAY, r.uniform(0.86, 1.04)), k, 11)
    kit.mesh("WH_CART", s)
    kit.mesh("WH_CART_WHEEL", wheel(2.4, 6))
    for x in (-1, 1):
        kit.fit("WH_CART", "WH_CART_WHEEL", (x * 3.35, 2.4, -0.8), 90)

    s = Shape()  # signpost: pointed boards, no words
    s.rock((0, 0.3, 0), (4, 2.6, 4), STONE, 4, 18).rock((1.7, 0.1, 1.2), (1.8, 1.4, 1.6), shade(STONE, 0.9), 5).rock((-1.6, 0, 1.3), (1.5, 1.2, 1.5), shade(STONE, 1.05), 6)
    s.box((0, 5.6, 0), (0.9, 12, 0.9), TIMBER).box((0, 1.7, 0), (1.3, 0.5, 1.3), IRON)
    for y, yaw, c in ((10.4, 14, 0xD0BA84), (8.7, -62, 0xC9AE74), (7, 118, 0xD0BA84)):
        b = Shape().hull([(x, q, z) for x, q in ((-0.8, 0.65), (-0.8, -0.65), (4.2, 0.65), (4.2, -0.65), (5.3, 0)) for z in (0.45, 0.75)], c)
        b.box((1.7, 0, 0.8), (3.6, 0.16, 0.08), TIMBER).hull([(x, q, z) for x, q in ((3.4, 0.36), (3.4, -0.36), (4.4, 0)) for z in (0.74, 0.86)], RED)
        for x in (-0.3, 0.3):
            b.box((x, 0.3, 0.8), (0.18, 0.18, 0.12), IRON)
        s.add(b, (0, y, 0), yaw)
    s.cylinder((0, 11.5, 0), 1.1, 0.3, TIMBER, 8).cylinder((0, 11.8, 0), 0.9, 1.1, BRASS, 8, 0.05)
    kit.mesh("WH_SIGNPOST", s)

    s = Shape()  # barrels, crates and sacks
    for x, z in ((-2.2, 0.4), (0.5, -1.4)):
        barrel(s, x, -0.4, z)
    crate(s, 3, -0.2, 0.6, 3.2, 3.2, 12)
    crate(s, 2.8, 3.0, 0.5, 2.3, 2.1, -20, 0xA5845C)
    sack(s, 2.2, -0.2, 3.4)
    sack(s, 4.1, -0.2, 3.0, 0xC9B48A, 0.85)
    kit.mesh("WH_GOODS", s)

    s, r = Shape(), np.random.default_rng(4)  # stone flower bed
    s.box((0, 0.3, 0), (8.4, 2.4, 2.6), 0x6E4E36)
    for z in (-1.5, 1.5):
        for k in range(5):
            s.box((-3.6 + k * 1.8, 0.4 + r.uniform(-0.1, 0.1), z), (1.72, 2.7, 0.8), shade(STONE, r.uniform(0.88, 1.08)), yaw=r.uniform(-4, 4), top=0.94)
    for x in (-4.3, 4.3):
        s.box((x, 0.5, 0), (0.9, 2.9, 3.6), shade(STONE, 1.04), top=0.94)
    kit.mesh("WH_FLOWERBED", s)
    s = Shape()
    for k in range(5):
        mass(s, (-3.2 + k * 1.6, 1.9, (k % 2 - 0.5) * 0.5), (2.3, 1.7, 2.2), LEAVES, 1, 20 + k, (0.42, 0.6))
    for k in range(12):
        x, z, y = r.uniform(-3.9, 3.9), r.uniform(-1.0, 1.0), r.uniform(2.7, 3.7)
        s.beam((x, 1.8, z), (x, y, z), 0.12, LEAVES[2], 3)
        s.cylinder((x, y - 0.1, z), 0.16, 0.42, BLOOM[k % 3], 6, 0.56)
    kit.mesh("WH_FLOWERBED_PLANTS", s, solid=False, anim="Foliage", effect="Motes", emit=(0, 4, 0))
    kit.fit("WH_FLOWERBED", "WH_FLOWERBED_PLANTS")

    s, r = Shape(), np.random.default_rng(5)  # low wall, a gentle arc 14 studs long
    for row in range(3):
        x = -6.6 + r.uniform(0, 0.8)
        while x < 6.2:
            w = min(r.uniform(1.6, 2.9), 6.8 - x)
            s.box((x + w / 2, -0.2 + row * 1.0, (x + w / 2) ** 2 * 0.01), (w - 0.1, 1.05, 1.8 - row * 0.12), shade(STONE, r.uniform(0.86, 1.1)), yaw=r.uniform(-3, 3), top=0.95)
            x += w
    for k in range(6):
        s.box((-5.5 + k * 2.2, 2.9, (-5.5 + k * 2.2) ** 2 * 0.01), (2.12, 0.5, 2.2), shade(STONE, r.uniform(1.0, 1.14)), yaw=r.uniform(-3, 3), top=0.93)
    for x in (-7.4, 7.4):
        for k in range(4):
            s.box((x, -0.3 + k * 1.15, 0.4), (2.1 - k % 2 * 0.16, 1.1, 2.5 - k % 2 * 0.16), shade(STONE, (1.05, 0.95, 1.1, 1.0)[k]))
        s.box((x, 4.1, 0.4), (2.7, 0.6, 3.1), shade(STONE, 0.94)).cylinder((x, 4.4, 0.4), 0.9, 0.5, STONE, 8, 0.6).rock((x, 5.4, 0.4), (1.5, 1.5, 1.5), shade(STONE, 1.08), 3, 22)
    kit.mesh("WH_WALL", s)

    s = Shape()  # bench
    for x in (-2.7, 2.7):
        s.box((x, 0.8, 0), (0.8, 2.6, 1.7), STONE, top=0.85).box((x, 2.0, 0), (1.0, 0.35, 2.1), shade(STONE, 1.1))
        s.box((x, 3.4, -1.0), (0.4, 2.8, 0.4), TIMBER, pitch=-8).box((x, 3.3, 0), (0.4, 0.35, 2.1), TIMBER).box((x, 2.7, 0.85), (0.35, 1.3, 0.35), TIMBER)
    for z in (-0.7, 0, 0.7):
        s.box((0, 2.35, z), (7, 0.32, 0.62), shade(TIMBER, 1.38 - z * 0.08))
    for y in (3.4, 4.3):
        s.box((0, y, -1.1 - (y - 3.4) * 0.14), (7, 0.7, 0.26), shade(TIMBER, 1.3), pitch=-8)
    kit.mesh("WH_BENCH", s)

    s = Shape()  # inn table with two benches
    for k in range(4):
        s.box((0, 2.95, -1.2 + k * 0.8), (6.2, 0.36, 0.76), shade(TIMBER, (1.4, 1.5, 1.34)[k % 3]))
    for x in (-2, 2):
        s.beam((x, -0.4, -1.3), (x, 2.8, 0.9), 0.5, TIMBER).beam((x, -0.4, 1.3), (x, 2.8, -0.9), 0.5, TIMBER).box((x, 2.65, 0), (0.45, 0.3, 2.9), TIMBER)
    s.box((0, 1.2, 0), (4, 0.4, 0.35), TIMBER)
    for z in (-2.7, 2.7):
        for q in (-0.3, 0.3):
            s.box((0, 1.7, z + q), (6, 0.34, 0.55), shade(TIMBER, 1.3 + q * 0.2))
        for x in (-2.2, 2.2):
            s.box((x, 0.5, z), (0.45, 2.1, 0.95), TIMBER, top=0.8)
    for x, z in ((-1.6, 0.6), (0.9, -0.7), (2.2, 0.5)):
        s.cylinder((x, 3.13, z), 0.34, 0.72, BRASS, 8, 0.3).cylinder((x, 3.8, z), 0.33, 0.14, 0xDCCFB2, 8, 0.24).box((x + 0.45, 3.5, z), (0.22, 0.45, 0.16), BRASS)
    lathe(s, (-0.3, 3.13, 0.1), [(0.34, 0), (0.6, 0.5), (0.52, 1.0), (0.28, 1.4), (0.38, 1.7), (0.26, 1.7), (0.22, 1.3)], CLAY, 10)
    s.cylinder((-2.2, 3.13, -0.7), 0.4, 0.12, 0xC9B48A, 10, 0.66).rock((-2.2, 3.4, -0.7), (0.8, 0.5, 0.6), 0xB98046, 2, 12)
    kit.mesh("WH_TABLE", s)

    s, r = Shape(), np.random.default_rng(7)  # vegetable plot: cabbages, carrots, beans on poles, a row of leeks
    s.box((0, 0, 0), (14.6, 1.0, 11.6), 0x74523A)
    for z in (-5.9, 5.9):
        s.box((0, 0.2, z), (15, 1.4, 0.35), shade(TIMBER, 1.3))
    for x in (-7.4, 7.4):
        s.box((x, 0.2, 0), (0.35, 1.4, 11.6), shade(TIMBER, 1.2))
    for row in range(4):
        z = -4.4 + row * 2.9
        for k in range(2):
            s.box((-3.5 + k * 7, 0.62 + r.uniform(-0.05, 0.08), z + r.uniform(-0.1, 0.1)), (6.9, 0.6, 1.6), shade(0x84603F, r.uniform(0.94, 1.06)), top=0.8)
        for k in range(5):
            x = -5.6 + k * 2.8 + r.uniform(-0.2, 0.2)
            if row == 0:
                s.rock((x, 1.3, z), (0.9, 0.9, 0.9), 0x9CBF66, k, 12)
                for j in range(4):
                    q = turn((0, 0, 0.62), j * 90 + k * 20)
                    s.hull([np.array((x, 0.85, z)) + q * 0.4, np.array((x, 1.15, z)) + turn((0.5, 0, 0.7), j * 72 + k * 20), np.array((x, 1.15, z)) + turn((-0.5, 0, 0.7), j * 72 + k * 20), np.array((x, 1.55, z)) + q * 1.7, np.array((x, 0.95, z)) + q * 1.3], (0x6FA046, 0x7DAA52)[j % 2])
            elif row == 1:
                clump(s, 5, 0.2, 1.7, 0.7, 0.42, (0x7BA64C, 0x6C9A48), k, (x, 0.9, z))
                s.cylinder((x, 0.7, z), 0.24, 0.35, 0xCF7C42, 6, 0.3)
            elif row == 2 and k % 2 == 0:
                for j in (-1, 1):
                    s.beam((x + j * 0.8, 0.6, z), (x, 6.2, z), 0.2, shade(TIMBER, 1.4))
                for j in range(5):
                    s.rock((x + (j % 2 - 0.5) * 0.7, 1.4 + j * 0.95, z + (j % 3 - 1) * 0.2), (1.4 - j * 0.1, 1.2, 1.2), LEAVES[j % 2], j, 7)
            elif row == 3:
                for j in range(3):
                    s.hull([(x - 0.1, 0.7, z), (x + 0.1, 0.7, z), (x, 0.7, z + 0.16), (x + (j - 1) * 0.55, 2.3 + (j == 1) * 0.5, z + 0.2 * (j - 1))], (0x5E8A3C, 0x7BA64C, 0x5E8A3C)[j])
    kit.mesh("WH_PLOT", s)

    s = Shape()  # washing line, with the cloths apart
    for x in (-6, 6):
        s.box((x, 3.6, 0), (0.5, 8.4, 0.5), TIMBER, top=0.85).box((x, 7.4, 0), (0.4, 0.4, 2.2), TIMBER).rock((x, -0.1, 0), (1.6, 1.1, 1.6), STONE, 3)
    line = [(x, 7.4 - 0.75 * (1 - (x / 6) ** 2), 0) for x in np.linspace(-6, 6, 7)]
    for a, b in zip(line, line[1:]):
        s.beam(a, b, 0.12, HAY)
    kit.mesh("WH_WASHING", s)
    s = Shape()
    for k, (x, w, h, c) in enumerate(((-4.1, 2.5, 3.0, LINEN), (-1.2, 2.1, 2.2, 0x9AB0B4), (1.3, 1.5, 2.7, 0xC98A6E), (3.9, 2.4, 3.2, 0xC9B48A))):
        y = 7.45 - 0.75 * (1 - (x / 6) ** 2)
        s.add(cloth([(x, y - h * t, 0.22 * math.sin(t * 4 + k)) for t in np.linspace(0, 1, 4)], w, 0.12, (c,)))
    s.verts = [(x, y - 7.2, z) for x, y, z in s.verts]
    kit.mesh("WH_WASHING_CLOTH", s, solid=False, anim="Sway")
    kit.fit("WH_WASHING", "WH_WASHING_CLOTH", (0, 7.2, 0))

    trunk, crown = (Shape().add(part, scale=0.6) for part in oak())  # street tree in a ring of kerb stones
    for k in range(12):
        a = k * math.pi / 6
        trunk.box((math.sin(a) * 4.3, 0, math.cos(a) * 4.3), (2.1, 1.5, 0.9), shade(STONE, (0.9, 1.05, 0.97)[k % 3]), yaw=k * 30, top=0.92)
    trunk.cylinder((0, -0.6, 0), 4.2, 0.85, 0x74523A, 12)
    kit.mesh("WH_TREE", trunk)
    kit.mesh("WH_TREE_LEAVES", crown, solid=False, anim="Foliage", pivot=(0, float(np.min(crown.verts, 0)[1]), 0))
    kit.fit("WH_TREE", "WH_TREE_LEAVES")
    kit.mesh("WH_SQUARE", square())


def square():
    """Round of setts laid in rings, joints left open, about a two-coloured compass rose."""
    s, rng = Shape(), np.random.default_rng(2)
    paler, warm, dark = (0xCDBC90, 0xC4B388, 0xD2C298), (0xBDAA80, 0xC6B48A), (0x9C8F74, 0xA3957A)
    s.cylinder((0, -4, 0), 52, 4.42, 0x8C7F66, 48).cylinder((0, -4, 0), 54.5, 3.7, shade(dark[0], 0.85), 48)
    r = 11.2
    while r < 51.5:
        edge = r < 12 or 23 < r < 26 or r > 49
        deep = 2.2 if edge else 3.9
        n, off = max(24, round(2 * math.pi * r / (4.2 if edge else 6.4))), rng.uniform()
        for k in range(n):
            a, b, lift = 2 * math.pi * (k + off) / n, 2 * math.pi * (k + off + 1) / n, rng.uniform(-0.05, 0.05)
            gap, q0, q1 = 0.075 / r, r + 0.07, min(r + deep, 52) - 0.07
            tone = shade((dark if edge else paler if int(r) // 4 % 2 else warm)[int(rng.integers(2))], rng.uniform(0.95, 1.04))
            ring = [(math.sin(t) * q, math.cos(t) * q) for q, t in ((q0, a + gap), (q1, a + gap), (q1, b - gap), (q0, b - gap))]
            mid = np.mean(ring, 0)
            s.hull([(x, 0.3, z) for x, z in ring] + [(x + (mid[0] - x) * 0.05, 0.6 + lift, z + (mid[1] - z) * 0.05) for x, z in ring], tone)
        r += deep
    s.cylinder((0, 0, 0), 11.2, 0.66, 0xD6C69C, 32)
    s.add(star(23, (0x2F5F7C, 0x6596AC), thick=0.95), (0, 0, 0))
    return s.add(star(14, (0x9C3F2B, 0xC46C4A), thick=0.8, yaw=45), (0, 0, 0))


# ---------------------------------------------------------------- shops: every piece apart, goods as stand-ins on marked slots
HOT, DARK, COPPER = 0xE8962A, 0x4A3126, 0xA9622F  # the town's accent, for doors, banners, awnings and signs; oversized beams; metal
SLOT = {"SMALL": (1.4, 1.4, 1.4), "TALL": (1.4, 3.2, 1.4), "LONG": (5, 1.2, 1.4), "WIDE": (3, 2, 2), "HERO": (3, 4, 3), "PAPER": (1.6, 2, 0.2)}
MUTED = 0xB3A488, 0x8F826B, 0x6E6455


def slots(kit, host, size, rows, kind="goods"):
    """rows: (name, at) or (name, at, yaw). Stand-ins go on per shop, with Town.wear(goods=...)."""
    for name, at, *yaw in rows:
        kit.show(host, name, at, SLOT[size], yaw=yaw[0] if yaw else 0, kind=kind)


def flat(shapes, thick=1.0, colors=(DARK,)):
    """Outlines of (z, y) points cut from a board that is seen from both sides, along X."""
    s = Shape()
    for k, points in enumerate(shapes):
        s.hull([(x, y, z) for z, y in points for x in (-thick / 2, thick / 2)], colors[k % len(colors)])
    return s


def disc(z, y, r, n=10, squash=1.0):
    return [(z + math.cos(2 * math.pi * k / n) * r, y + math.sin(2 * math.pi * k / n) * r * squash) for k in range(n)]


def stand_ins(kit):
    """Plain grey-brown shapes that hold a place until real items exist."""
    a, b, c = MUTED
    made = {
        "BOX": Shape().box((0, 0.6, 0), (1.2, 1.2, 1.2), a).box((0, 0.6, 0), (0.3, 1.26, 1.26), c),
        "FRUIT": Shape().rock((0, 0.6, 0), (1.3, 1.25, 1.3), a, 3, 16).beam((0, 1.1, 0), (0.1, 1.38, 0), 0.16, c, 4),
        "JAR": Shape().cylinder((0, 0, 0), 0.5, 0.95, b, 8, 0.62).cylinder((0, 0.95, 0), 0.6, 0.3, c, 8, 0.5),
        "RING": Shape().box((0, 0.3, 0), (1.1, 0.6, 1), c).box((0, 0.85, -0.42), (1.1, 0.8, 0.24), c, pitch=-15).cylinder((0, 0.55, 0.1), 0.2, 0.25, a, 6),
        "HELM": Shape().cylinder((0, 0, 0), 0.62, 0.7, b, 8, 0.66).cylinder((0, 0.7, 0), 0.66, 0.6, a, 8, 0.2).box((0, 0.5, 0.6), (0.9, 0.2, 0.16), c),
        "BOTTLE": lathe(Shape(), (0, 0, 0), [(0.5, 0), (0.62, 0.4), (0.6, 1.4), (0.22, 2.0), (0.22, 2.6), (0.32, 2.6), (0.32, 2.9)], lambda i, k: c if i > 3 else (a, b)[k % 2], 8),
        "BLADE": Shape().hull([(x, 0.6 + y, z) for x, y, z in ((-1.1, 0.42, 0), (-1.1, -0.42, 0), (1.7, 0.42, 0), (1.7, -0.42, 0), (2.45, 0, 0), (-1.1, 0, 0.14), (1.7, 0, 0.14), (-1.1, 0, -0.14), (1.7, 0, -0.14))], a)
        .box((-1.2, 0.6, 0), (0.3, 1.2, 0.4), c).beam((-1.2, 0.6, 0), (-2.4, 0.6, 0), 0.32, b, 6),
        "TOOL": Shape().beam((-2.4, 0.5, 0), (1.9, 0.5, 0), 0.32, b, 6).box((1.8, 0.6, 0), (0.8, 1.1, 1.2), a, top=0.8),
        "CLOTH": Shape().beam((-1.4, 0.5, 0.45), (1.4, 0.5, 0.45), 0.94, a, 8).beam((-1.4, 0.5, -0.5), (1.4, 0.5, -0.5), 0.94, b, 8).beam((-1.4, 1.32, 0), (1.4, 1.32, 0), 0.94, c, 8),
        "SHIELD": Shape().hull([(x, y, z) for x, y in ((-0.95, 1.95), (0.95, 1.95), (0.95, 0.9), (0, 0), (-0.95, 0.9)) for z in (-0.12, 0.14)], b).cylinder((0, 1.15, 0.1), 0.4, 0.3, a, 8, 0.2, pitch=90),
        "LOAF": Shape().hull([(math.cos(t) * 1.3 * q, y, math.sin(t) * 0.8 * q) for t in np.arange(8) * math.pi / 4 for y, q in ((0, 0.9), (0.5, 1), (1.0, 0.6))], a).box((0, 0.98, 0), (0.24, 0.2, 0.9), c),
        "MAP": Shape().beam((-1.4, 0.35, 0.3), (1.4, 0.35, 0.3), 0.66, a, 8).beam((-1.4, 0.35, -0.5), (1.4, 0.35, -0.5), 0.66, b, 8).box((0, 0.35, 0.3), (0.3, 0.74, 0.74), c),
        "HERO": Shape().box((0, 0.3, 0), (2, 0.6, 2), c).cylinder((0, 0.6, 0), 0.4, 1.0, b, 8).hull([(math.cos(t) * r, y, math.sin(t) * r) for t in np.arange(6) * math.pi / 3 for r, y in ((0.3, 1.5), (1.25, 2.5), (0.2, 3.8))], a),
        "BOLT": Shape().cylinder((0, 0, 0), 0.6, 2.7, a, 8).cylinder((0, 2.7, 0), 0.24, 0.35, c, 6).box((0.45, 1.3, 0.4), (0.5, 2.5, 0.2), b),
        "HANG": lathe(Shape(), (0, 0.2, 0), [(0.3, 0), (0.62, 0.6), (0.55, 1.6), (0.2, 2.3)], lambda i, k: (a, b)[k % 2], 7).beam((0, 2.4, 0), (0, 3.4, 0), 0.16, c),
        "PAPER": Shape().box((0, 1, 0), (1.4, 1.9, 0.08), a).box((0, 1.75, 0.06), (0.2, 0.2, 0.12), c),
    }
    for name, shape in made.items():
        kit.mesh(f"WH_STAND_IN_{name}", shape, solid=False)
        kit.meshes[f"WH_STAND_IN_{name}"]["stand_in"] = True


GOODS = {"SMALL": "BOX", "TALL": "BOTTLE", "LONG": "BLADE", "WIDE": "CLOTH", "HERO": "HERO", "PAPER": "PAPER", "HANG": "HANG"}
ICONS = {
    "SWORD": [[(-0.42, -3.1), (0.42, -3.1), (0.42, -1.6), (0, -0.95), (-0.42, -1.6)], [(-1.25, -3.1), (1.25, -3.1), (1.0, -3.55), (-1.0, -3.55)], [(-0.26, -3.5), (0.26, -3.5), (0.26, -4.4), (-0.26, -4.4)]],
    "SHIELD": [[(-1.35, -1.25), (1.35, -1.25), (1.35, -2.8), (0, -4.4), (-1.35, -2.8)], disc(0, -2.4, 0.55)],
    "FLASK": [[(-0.4, -1.1), (0.4, -1.1), (0.4, -2.5), (-0.4, -2.5)], disc(0, -3.3, 1.15), [(-0.62, -0.95), (0.62, -0.95), (0.62, -1.3), (-0.62, -1.3)]],
    "LOAF": [disc(0, -2.75, 1.6, 12, 0.72)] + [[(q - 0.14, -2.1), (q + 0.2, -2.1), (q - 0.05, -3.2), (q - 0.39, -3.2)] for q in (-0.75, 0.05, 0.85)],
    "CLOTH": [[(-1.2, -1.2), (1.2, -1.2), (1.2, -1.75), (-1.2, -1.75)], [(-0.8, -1.7), (0.8, -1.7), (0.8, -3.8), (-0.8, -3.8)], [(-1.2, -3.75), (1.2, -3.75), (1.2, -4.3), (-1.2, -4.3)]],
    "COMPASS": [[(0, -0.95), (0.42, -2.7), (0, -4.45), (-0.42, -2.7)], [(-1.6, -2.7), (0, -2.25), (1.6, -2.7), (0, -3.15)]],
    "HAMMER": [[(-1.35, -1.2), (1.0, -1.2), (1.35, -1.6), (1.0, -2.2), (-1.35, -2.2)], [(-0.3, -2.1), (0.3, -2.1), (0.3, -4.4), (-0.3, -4.4)]],
    "MUG": [[(-1.1, -1.5), (0.7, -1.5), (0.6, -4.1), (-1.0, -4.1)], [(0.6, -2.0), (1.5, -2.2), (1.5, -3.3), (0.6, -3.5)], [(-1.25, -1.0), (0.85, -1.0), (0.85, -1.6), (-1.25, -1.6)]],
}


def shop_parts(kit):
    stand_ins(kit)
    pale, wood = shade(DARK, 2.0), shade(DARK, 1.45)

    s = Shape()  # counter, 12 studs: a keeper stands behind (-Z), players in front
    for x in (-5.2, 0, 5.2):
        s.box((x, 1.9, 0), (1.5, 3.8, 2.6), DARK, top=0.86)
    for k in range(4):
        s.box((-3.9 + k * 2.6, 1.9, 0.9), (2.5, 3.0, 0.4), shade(wood, (1.0, 1.12)[k % 2]))
    s.hull([(x, y, z) for x, z, y in ((-6.3, -1.7, 3.7), (6.3, -1.7, 3.7), (6.3, 1.7, 3.7), (-6.3, 1.7, 3.7), (-6.0, -1.5, 4.5), (6.0, -1.5, 4.5), (6.0, 1.5, 4.5), (-6.0, 1.5, 4.5))], pale)
    s.box((0, 3.5, 1.5), (12, 0.5, 0.4), HOT)
    kit.mesh("WH_COUNTER", s)
    slots(kit, "WH_COUNTER", "WIDE", [("TOP_1", (-1.6, 4.5, 0)), ("TOP_2", (1.9, 4.5, 0))])
    slots(kit, "WH_COUNTER", "SMALL", [("TOP_3", (4.6, 4.5, 0.4))])
    kit.show("WH_COUNTER", "KEEPER", (0, 0, -3.6), (3, 6, 3), kind="stand")
    for k, x in enumerate((-4.8, -1.6, 1.6, 4.8)):
        kit.show("WH_COUNTER", f"CUSTOMER_{k + 1}", (x, 0, 4.2), (3, 6, 3), yaw=180, kind="stand")

    s = Shape()  # shelves, 10 studs, back to a wall
    for x in (-4.8, 4.8):
        s.box((x, 4.6, 0), (0.9, 9.2, 2.4), DARK).hull([(x + e, y, z) for e in (-0.45, 0.45) for y, z in ((9.2, -1.2), (9.2, 1.2), (10.6, 0))], DARK)
    s.box((0, 4.7, -1.05), (9.2, 9.0, 0.3), shade(DARK, 0.8))
    for y in (0.7, 3.6, 7.0):
        s.box((0, y, 0), (9.4, 0.5, 2.5), pale)
    kit.mesh("WH_SHELVES", s)
    slots(kit, "WH_SHELVES", "WIDE", [(f"LOW_{k + 1}", (-3 + k * 3, 0.95, 0)) for k in range(3)])
    slots(kit, "WH_SHELVES", "TALL", [(f"MID_{k + 1}", (-3.4 + k * 1.7, 3.85, 0)) for k in range(5)])
    slots(kit, "WH_SHELVES", "SMALL", [(f"TOP_{k + 1}", (-3.4 + k * 1.7, 7.25, 0)) for k in range(5)])

    s = Shape()  # weapon rack: horned posts, four pairs of iron arms
    for x in (-2, 2):
        s.box((x, 4.4, -0.5), (0.9, 8.8, 0.9), DARK).box((x, 0.3, 0), (1.3, 0.6, 2.4), DARK)
        s.hull([(x - 0.45, 8.6, -0.9), (x + 0.45, 8.6, -0.9), (x - 0.45, 8.6, 0), (x + 0.45, 8.6, 0), (x * 1.5, 10.6, -0.5)], HOT)
        for k in range(4):
            s.box((x, 1.6 + k * 1.75, 0.5), (0.35, 0.35, 1.5), IRON).box((x, 1.95 + k * 1.75, 1.15), (0.35, 0.6, 0.25), IRON)
    s.box((0, 8.3, -0.5), (5.6, 0.8, 0.7), pale).box((0, 0.9, -0.5), (5.0, 0.6, 0.7), pale)
    kit.mesh("WH_WEAPON_RACK", s)
    slots(kit, "WH_WEAPON_RACK", "LONG", [(f"ARM_{k + 1}", (0, 1.78 + k * 1.75, 0.45)) for k in range(4)])

    s = Shape().cylinder((0, 0, 0), 1.7, 0.6, DARK, 8, 1.4).box((0, 2.6, 0), (0.7, 4.6, 0.7), DARK).box((0, 4.6, 0), (3.2, 0.7, 0.8), pale)  # armour stand
    s.cylinder((0, 4.9, 0), 0.4, 0.8, pale, 8, 0.55).box((0, 2.3, 0.7), (2.4, 0.4, 1.4), IRON)
    kit.mesh("WH_ARMOUR_STAND", s)
    slots(kit, "WH_ARMOUR_STAND", "SMALL", [("HEAD", (0, 5.7, 0))])
    slots(kit, "WH_ARMOUR_STAND", "WIDE", [("BODY", (0, 2.6, 1.0))])

    s = Shape()  # pedestal for the best thing in the shop
    s.box((0, 0.5, 0), (5, 1, 5), STONE, top=0.94).box((0, 2.0, 0), (3.4, 2.2, 3.4), shade(STONE, 0.86), top=0.86).box((0, 3.4, 0), (4.4, 0.8, 4.4), shade(STONE, 1.12))
    for x in (-1, 1):
        for z in (-1, 1):
            s.hull([(x * a, y, z * b) for a, b, y in ((1.5, 1.5, 3.7), (2.2, 1.5, 3.7), (1.5, 2.2, 3.7), (2.2, 2.2, 3.7), (2.3, 2.3, 5.0))], HOT)
    kit.mesh("WH_PEDESTAL", s)
    slots(kit, "WH_PEDESTAL", "HERO", [("TOP", (0, 3.8, 0))])

    s = Shape().box((0, 0, -0.1), (10.4, 0.9, 0.7), DARK)  # hook rail: hung by its middle on a wall or beam, things hang 3.6 below
    for k in range(5):
        x = -4.2 + k * 2.1
        s.beam((x, -0.2, 0.2), (x, -0.2, 0.9), 0.24, IRON).beam((x, -0.3, 0.9), (x, 0.3, 1.1), 0.24, IRON)
    kit.mesh("WH_HOOK_RAIL", s)
    slots(kit, "WH_HOOK_RAIL", "TALL", [(f"HOOK_{k + 1}", (-4.2 + k * 2.1, -3.4, 0.9)) for k in range(5)], "hang")

    s = Shape()  # sloping bin for loose goods, front to +Z
    s.hull([(x, y, z) for x in (-5, 5) for y, z in ((0, -1.6), (0, 1.6), (3.2, -1.6), (1.8, 1.6))], shade(DARK, 1.2))
    for x in (-5, -1.7, 1.7, 5):
        s.hull([(x + e, y, z) for e in (-0.3, 0.3) for y, z in ((0, -1.8), (0, 1.9), (4.2, -1.8), (2.8, 1.9))], pale)
    s.box((0, 2.2, 1.8), (10, 1.0, 0.4), wood).box((0, 3.6, -1.7), (10, 1.0, 0.4), wood)
    kit.mesh("WH_BIN", s)
    slots(kit, "WH_BIN", "WIDE", [(f"BAY_{k + 1}", (-3.35 + k * 3.35, 2.5, 0)) for k in range(3)])

    s = Shape().box((0, 1.6, 0), (5.6, 3.2, 3), DARK, top=0.94).box((0, 3.3, 0), (6, 0.5, 3.4), pale)  # display case; its barred lid lifts at the back edge
    kit.mesh("WH_CASE", s)
    slots(kit, "WH_CASE", "SMALL", [(f"CUSHION_{k + 1}", (-1.8 + k * 1.8, 3.55, 0)) for k in range(3)])
    s = Shape()
    for x in (-2.85, -0.95, 0.95, 2.85):
        s.box((x, 0.9, 0.1), (0.25, 1.8, 0.25), COPPER).box((x, 0.9, 3.1), (0.25, 1.8, 0.25), COPPER).box((x, 1.8, 1.6), (0.25, 0.25, 3.2), COPPER)
    for y, z in ((1.8, 0.1), (1.8, 3.1), (0.1, 3.1)):
        s.box((0, y, z), (5.9, 0.3, 0.3), COPPER)
    kit.mesh("WH_CASE_LID", s, solid=False)
    kit.fit("WH_CASE", "WH_CASE_LID", (0, 3.55, -1.6))

    s = Shape().box((0, 1.1, 0), (4.6, 2.2, 3), shade(wood, 1.1)).box((0, 2.15, 0), (3.8, 0.12, 2.3), 0x2C231C)  # chest; the lid is hinged on its own origin
    for x in (-1.6, 1.6):
        s.box((x, 1.1, 0), (0.6, 2.3, 3.2), COPPER)
    kit.mesh("WH_CHEST", s)
    slots(kit, "WH_CHEST", "WIDE", [("INSIDE", (0, 0.6, 0))], "loot")
    s = Shape().hull([(x, y, z) for x in (-2.4, 2.4) for y, z in ((0, 0), (0, 3.1), (0.9, 3.0), (1.6, 2.2), (1.6, 0.9), (0.9, 0.1))], shade(wood, 1.2))
    for x in (-1.6, 1.6):
        s.hull([(x + e, y, z) for e in (-0.32, 0.32) for y, z in ((0, -0.1), (0, 3.25), (0.95, 3.15), (1.75, 2.3), (1.75, 0.8), (0.95, -0.05))], COPPER)
    s.box((0, 0.1, 3.2), (0.8, 1.0, 0.4), HOT)
    kit.mesh("WH_CHEST_LID", s)
    kit.fit("WH_CHEST", "WH_CHEST_LID", (0, 2.2, -1.5))

    s = Shape().box((0, 0.5, 0), (1.8, 1.0, 1.4), COPPER, top=0.9).box((0, 1.3, -0.3), (1.5, 0.9, 0.7), shade(COPPER, 1.2), pitch=-14).box((0, 0.35, 0.8), (1.3, 0.4, 0.3), DARK)
    kit.mesh("WH_TILL", s, solid=False)
    s = Shape().cylinder((0, 0, 0), 0.7, 0.3, COPPER, 8, 0.5).beam((0, 0.2, 0), (0, 2.6, 0), 0.24, COPPER, 6)
    kit.mesh("WH_SCALES", s, solid=False)
    s = Shape().beam((-1.3, 0, 0), (1.3, 0, 0), 0.18, BRASS)
    for x in (-1.3, 1.3):
        s.cylinder((x, -1.35, 0), 0.32, 0.22, BRASS, 8, 0.62)
        for z in (-0.35, 0.35):
            s.beam((x, 0, 0), (x, -1.2, z), 0.08, IRON, 3)
    kit.mesh("WH_SCALES_BEAM", s, solid=False, anim="Sway")
    kit.fit("WH_SCALES", "WH_SCALES_BEAM", (0, 2.6, 0))

    s = Shape().beam((0, 0, 0), (0, 0, 6.4), 0.7, IRON).beam((0, -3, 0.2), (0, -0.2, 4.4), 0.5, IRON).box((0, -1.2, 0.1), (1.2, 4.6, 0.5), IRON)  # sign arm, out from a wall
    s.hull([(x, y, z) for x, y, z in ((-0.35, -0.35, 6.2), (0.35, -0.35, 6.2), (-0.35, 0.35, 6.2), (0.35, 0.35, 6.2), (0, 0.5, 8))], HOT)
    kit.mesh("WH_SIGN_ARM", s)
    s = flat([[(-2.3, -0.7), (2.3, -0.7), (2.5, -3.2), (0, -5.6), (-2.5, -3.2)]], 0.5, (DARK,)).add(flat([[(-1.95, -1.0), (1.95, -1.0), (2.1, -3.05), (0, -5.1), (-2.1, -3.05)]], 0.72, (HOT,)))
    for z in (-1.7, 1.7):
        s.beam((0, 0.2, z), (0, -0.8, z), 0.24, IRON)
    kit.mesh("WH_SIGN_BOARD", s, solid=False, anim="Sway")  # blank: the icon is its own mesh, hung from the same point
    for name, shapes in ICONS.items():
        kit.mesh(f"WH_ICON_{name}", flat(shapes, 1.0, (0x33241D,) if name not in ("SHIELD", "LOAF") else (0x33241D,) + (HOT,) * 3), solid=False, anim="Sway")
        if name in ("SHIELD", "LOAF"):  # the inner marks stand a little prouder
            v = kit.meshes[f"WH_ICON_{name}"]["object"].data.vertices
            for q in list(v)[len(shapes[0]) * 2:]:
                q.co.x *= 1.25

    for name, c, d in (("GOLD", HOT, 0xE0CFA8), ("DARK", 0x8A3B2C, HOT)):
        kit.mesh(f"WH_AWNING_{name}", awning(25, 2.6, 7.4, c, d, 5, 1.7), anim="Sway")  # solid: it can be landed on
        kit.mesh(f"WH_AWNING_SMALL_{name}", awning(14, 2.2, 5.6, c, d, 4, 1.4), anim="Sway")
    for name, wide, high in (("", 25, 9.4), ("_SMALL", 14, 8.6)):  # spears that hold the awning's front rail
        s = Shape()
        for x in (-wide / 2, wide / 2):
            s.box((x, 0.2, 0), (1.8, 1.6, 1.8), STONE, top=0.8).box((x, high / 2, 0), (0.8, high, 0.8), DARK)
            s.hull([(x + a, high + y, b) for a, b, y in ((0.75, 0, 0.6), (-0.75, 0, 0.6), (0, 0.3, 0.6), (0, -0.3, 0.6), (0, 0, 3.0), (0, 0, -0.2))], HOT)
        kit.mesh(f"WH_AWNING_SPEARS{name}", s)

    s = lathe(Shape(), (0, 0.9, 0), [(1.0, 0), (2.1, 0.7), (2.4, 1.8), (2.0, 2.8), (2.5, 3.2), (2.0, 3.2), (1.7, 2.6)], lambda i, k: shade(IRON, (1.0, 1.25)[k % 2]), 10)  # cauldron
    for k in range(3):
        s.beam(turn((1.2, 1.4, 0), 120 * k), turn((2.2, -0.2, 0), 120 * k), 0.5, IRON)
    kit.mesh("WH_CAULDRON", s)
    kit.mesh("WH_CAULDRON_BREW_GLOW", Shape().cylinder((0, 0, 0), 1.75, 0.3, 0x74C266, 10).rock((0.6, 0.3, 0.3), (0.8, 0.5, 0.8), 0x93D67E, 1, 9).rock((-0.7, 0.3, -0.4), (0.6, 0.4, 0.6), 0x93D67E, 2, 9), solid=False, anim="Pulse", effect="Steam")
    kit.fit("WH_CAULDRON", "WH_CAULDRON_BREW_GLOW", (0, 3.4, 0))
    kit.show("WH_CAULDRON", "BREW", (0, 3.7, 0), SLOT["SMALL"], kind="cook")


def pane(s, at, w, h, yaw=0, lit=False, frame=DARK, point=0.0):
    """A bold window in few faces: deep frame, one cross, a fat sill. s is a House."""
    r = Shape().box((0, 0, 0), (w, h, 0.4), GLASS)
    for x in (-1, 1):
        r.box((x * (w / 2 + 0.4), 0, 0.3), (0.9, h + 0.6, 1.3), frame)
    r.box((0, h / 2 + 0.5, 0.4), (w + 2.4, 1.0, 1.6), frame).box((0, -h / 2 - 0.4, 0.5), (w + 2.6, 0.8, 1.9), shade(frame, 1.5))
    r.box((0, 0, 0.12), (0.4, h, 0.6), frame).box((0, h * 0.1, 0.12), (w, 0.4, 0.6), frame)
    if point:
        r.hull([(x, h / 2 + 0.8 + y, z) for x, y in ((-w / 2 - 1.2, 0), (w / 2 + 1.2, 0), (0, point)) for z in (-0.3, 1.0)], frame)
    s.add(r, at, yaw)
    s.holes.append((at, yaw, w + 1.6, h + 1.8))
    if lit:
        s.glow.add(Shape().box((0, 0, 0.12), (w - 0.5, h - 0.5, 0.3), LIT), at, yaw)
    return s


def plinth(s, w, d, top=2.4, seed=1, at=(0, 0), color=STONE):
    """Rough stone foot in big blocks, with a skirt 4 studs into the ground."""
    rng = np.random.default_rng(seed)
    s.box((at[0], (top - 4) / 2, at[1]), (w - 0.4, top + 4, d - 0.4), shade(color, 0.74))
    for face in range(4):
        wide, deep, r, x = (w, d)[face % 2], (d, w)[face % 2], Shape(), 0
        while x < wide - 0.5:
            long = rng.uniform(3.6, 7)
            long = wide - x if wide - x - long < 2.5 else long
            r.box((x + long / 2 - wide / 2, top / 2 - 0.5, deep / 2 - 0.5), (long - 0.16, top + 1.0 + rng.uniform(-0.2, 0.35), 1.5 + rng.uniform(0, 0.9)), shade(color, rng.choice([0.86, 0.96, 1.05])), top=0.95)
            x += long
        s.add(r, (at[0], 0, at[1]), face * 90)
    return s


def frame(w, h, bays=3, cross=(), thick=1.3, color=DARK):
    """Bold timber frame on a wall that faces +Z, foot at the origin. cross: the bays that carry an X."""
    r = Shape()
    for y in (thick / 2, h - thick / 2):
        r.box((0, y, 0), (w + 0.5, thick, 1.1), color)
    for k in range(bays + 1):
        r.box((-w / 2 + 0.4 + k * (w - 0.8) / bays, h / 2, 0), (thick, h - thick, 0.95), color)
    for k in cross:
        a, b = -w / 2 + 0.4 + k * (w - 0.8) / bays + thick / 2, -w / 2 + 0.4 + (k + 1) * (w - 0.8) / bays - thick / 2
        plank(r, (a, thick), (b, h - thick), thick * 0.75, 0.7, color)
        plank(r, (b, thick), (a, h - thick), thick * 0.75, 0.6, color)
    return r


def horns(s, y, z, size=5.0, yaw=0, at=(0, 0), color=DARK):
    """Crossed bargeboards that carry on past the ridge, with hot tips."""
    r = Shape()
    for x in (-1, 1):
        a, b, c = np.array((-x * size * 0.45, y - size * 0.62, 0)), np.array((x * size * 0.42, y + size * 0.62, 0)), np.array((x * size * 0.62, y + size * 1.02, 0))
        r.beam(a, b, 1.1, color).hull([b + q for q in ((-0.55, 0, -0.55), (0.55, 0, -0.55), (-0.55, 0, 0.55), (0.55, 0, 0.55))] + [c], HOT)
    return s.add(r, turn((0, 0, z), yaw) + (at[0], 0, at[1]), yaw)


ROOFS = {"RED": TILE, "OX": (0x8A3E2E, 0x7E3629, 0x964635), "MOSS": (0x7A7B42, 0x6B7040, 0x8B7F48), "THATCH": (0xC49A4E, 0xB58C45, 0xD0A85C)}
SHOP_LINE = [(20, 19.6), (15.6, 22.6), (8, 31), (0, 46)]


def shophouse():
    """32 by 22: an open shop below, 26 wide and 12 deep, and a steep gable over the street. Its goods and fittings are separate."""
    s, w, d, pale = House(), 32, 22, shade(STONE, 1.1)
    plinth(s, w, d, 1.0, 60)
    s.box((0, 0.7, 5), (w - 2, 1.0, 13), shade(DARK, 1.5))
    for k in range(6):
        s.box((-11.3 + k * 4.5, 0.9, 5), (4.3, 0.7, 12.6), shade(DARK, (1.75, 1.95, 1.6)[k % 3]))
    s.box((0, 7, -6), (w - 1, 12.4, 10), pale)
    for x in (-1, 1):
        s.box((x * (w / 2 - 1.5), 7, 4), (2.2, 12.4, 12), pale)
        s.box((x * (w / 2 - 1.6), 6.6, d / 2 - 1.4), (4.6, 13, 4.6), STONE, top=0.8).box((x * (w / 2 - 1.6), 1.6, d / 2 - 1.4), (5.4, 2.6, 5.4), shade(STONE, 0.86), top=0.9)
        s.hull([(x * a, y, d / 2 + z) for a, y in ((13, 12), (13, 7.6), (8.4, 12)) for z in (-1.4, 0.2)], DARK)
        s.hull([(x * (w / 2 + a), y, z) for a, y in ((-0.8, 13), (0.4, 13), (3.4, -0.5), (-0.8, -0.5)) for z in (-7.6, -5.4)], shade(STONE, 0.92))  # buttress
    s.box((0, 6.8, -0.85), (w - 5, 11, 0.4), PLASTER)
    s.holes.append(((0, 7, d / 2), 0, w, 14))
    s.stones(w - 1, d - 1.4, 2, 12.6, pale, seed=61, share=0.16, long=4.4, course=2.1)
    s.box((0, 13.2, 1), (w + 2.6, 2.0, d + 3), DARK)
    for k in range(7):
        s.box((-15 + k * 5, 12.2, d / 2 + 2.2), (1.4, 1.4, 1.8), shade(DARK, 1.4))
    top = under(SHOP_LINE, 16.4)
    s.box((0, (14 + top) / 2, 1), (w + 0.8, top - 14, d + 1.6), PLASTER)
    gable_wall(s, (0, 0, 1), d + 1.6, w + 0.8, SHOP_LINE, PLASTER, 90)
    for z, yaw in ((d / 2 + 1.8, 0), (-d / 2 + 0.2, 180)):
        face = frame(w + 0.8, top - 13.8, 5, (0, 4), 1.5).box((0, 16.4, 0), (17, 1.3, 1.0), DARK).box((0, 22.4, 0), (1.3, 11, 0.9), DARK)
        for x in (-1, 1):
            plank(face, (x * 13.4, 8), (x * 6.6, 16), 1.2, 0.8, DARK)
        s.add(face, (0, 13.8, z), yaw)
        for x in (-6.6, 6.6) if yaw else ():
            pane(s, (x, 24.4, z), 4, 4.6, yaw)
    pane(s, (0, 24.6, d / 2 + 2.1), 7.4, 7.2, 0, True, point=2.4)
    pane(s, (0, 35.4, d / 2 + 1.9), 2.6, 3.4, 0, True)
    for x in (-1, 1):
        s.add(frame(d + 1.4, top - 13.8, 3, (1,), 1.5), (x * (w / 2 + 0.4), 13.8, 1), x * 90)
    s.box((0, -0.6, d / 2 + 4.4), (w - 4, 2.0, 8.4), shade(STONE, 0.94), top=0.98)
    s.settle(("FOOT_WEEDS", -w / 2, 2, -90), ("FOOT_STONES", w / 2, 3, 90), ("FOOT_WEEDS", 6, -d / 2, 180), ("FOOT_STONES", -9, -d / 2, 180))
    return s


def shop_roof(colors):
    s = roof(Shape(), (0, 0, 1), 30, SHOP_LINE, colors, DARK, 1.1, yaw=90, tile=5.4, course=4.7)
    return horns(horns(s, 45.4, 16.2, 6), 45.4, -14.2, 6)


def stack():
    """Fat crooked chimney, 14 studs over its foot, which goes into a roof."""
    s = House()
    for k, (y, q, x) in enumerate(((-3, 4.6, 0), (3, 4.2, 0.3), (8, 3.8, -0.2))):
        s.box((x, y + 2.6, 0), (q, 6, q), shade(STONE, (0.94, 1.04, 0.98)[k]), yaw=(3, -4, 5)[k], top=0.95)
    s.box((-0.1, 13.6, 0), (5.2, 1.4, 5.2), shade(STONE, 0.82), yaw=4).box((-0.1, 14.8, 0), (4.4, 1.0, 4.4), shade(STONE, 1.08), yaw=-3)
    return s


# Fittings: (piece, x, y, z, yaw) in the shop's own axes; its floor is 1.25 up and its back wall at Z = -1.
SHOPS = {
    "WEAPONS": ("SWORD", {"WIDE": "SHIELD", "TALL": "BOTTLE", "SMALL": "HELM"}, (("WEAPON_RACK", -9.6, 1.25, 0.8, 0), ("WEAPON_RACK", -3.4, 1.25, 0.8, 0), ("WEAPON_RACK", 12, 1.25, 4, -90), ("PEDESTAL", 5.4, 1.25, 2.4, 0), ("CHEST", -10.5, 1.25, 6, 90))),
    "ARMOUR": ("SHIELD", {"WIDE": "SHIELD", "SMALL": "HELM"}, (("ARMOUR_STAND", -10.6, 1.25, 1.2, 0), ("ARMOUR_STAND", -6.4, 1.25, 1.2, 0), ("ARMOUR_STAND", -2.2, 1.25, 1.2, 0), ("SHELVES", 6.4, 1.25, 0.5, 0), ("PEDESTAL", 9.6, 1.25, 7, 0))),
    "CLOTH": ("CLOTH", {"TALL": "BOLT", "SMALL": "BOX", "HANG": "BOLT"}, (("SHELVES", -7.2, 1.25, 0.5, 0), ("SHELVES", 3.4, 1.25, 0.5, 0), ("HOOK_RAIL", 12.3, 9.6, 4, -90), ("BIN", 7.6, 1.25, 8.4, 0))),
    "FOOD": ("LOAF", {"WIDE": "LOAF", "TALL": "BOTTLE", "SMALL": "FRUIT"}, (("SHELVES", -6.6, 1.25, 0.5, 0), ("SHELVES", 4.4, 1.25, 0.5, 0), ("HOOK_RAIL", 0, 11.6, 7.2, 0), ("BIN", 8.2, 1.25, 8.6, 0), ("SCALES", -8.4, 5.75, 8.0, 0))),
    "CURIOS": ("COMPASS", {"WIDE": "MAP", "TALL": "BOTTLE", "SMALL": "RING"}, (("SHELVES", -7.4, 1.25, 0.5, 0), ("CASE", 10.6, 1.25, 4, -90), ("CASE", 5, 1.25, 8, 0), ("PEDESTAL", 2.6, 1.25, 2.2, 0), ("CHEST", -11, 1.25, 5.6, 90))),
    "TOOLS": ("HAMMER", {"LONG": "TOOL", "WIDE": "MAP", "TALL": "BOTTLE", "SMALL": "JAR"}, (("WEAPON_RACK", -9.6, 1.25, 0.8, 0), ("WEAPON_RACK", -3.4, 1.25, 0.8, 0), ("SHELVES", 6, 1.25, 0.5, 0), ("BIN", 8, 1.25, 8.4, 0), ("CHEST", -10.8, 1.25, 6, 90))),
    "POTIONS": ("FLASK", {"WIDE": "MAP", "TALL": "BOTTLE", "SMALL": "JAR"}, (("SHELVES", -7.2, 1.25, 0.5, 0), ("SHELVES", 3.4, 1.25, 0.5, 0), ("HOOK_RAIL", 12.3, 9.6, 4, -90), ("CAULDRON", 9.6, 1.25, 7.6, 0), ("CASE", 4.4, 1.25, 8.4, 0))),
}


def open_shop(kit, lot, kind, roof_, cloth_, chimney=(9, 34, -4)):
    """A shop on a lot: the house, then each fitting as its own piece on it, then a stand-in on every slot."""
    icon, goods, pieces = SHOPS[kind]
    host = kit.on_lot(lot, "WH_SHOPHOUSE", -4.4)
    kit.wear(host, f"WH_SHOPHOUSE_ROOF_{roof_}")
    kit.wear(host, "WH_STACK", chimney, 12)
    kit.wear(host, f"WH_AWNING_{cloth_}", (0, 12.3, 12.4))
    kit.wear(host, "WH_AWNING_SPEARS", (0, 0.4, 19.9))
    shop_sign(kit, host, icon, (12, 19.6, 13.4))
    for piece, x, y, z, yaw in (("COUNTER", -4.6, 1.25, 8.2, 0), ("TILL", -9.6, 5.75, 8.2, 0), *pieces):
        kit.wear(host, f"WH_{piece}", (x, y, z), yaw, goods=goods)
    for x in (-13.8, 13.8):
        kit.wear(host, "WH_LAMP_HOOK", (x, 10.4, 11.9))
    return host


def shop_sign(kit, host, icon, at, yaw=0):
    arm = kit.wear(host, "WH_SIGN_ARM", at, yaw)
    board = kit.wear(arm, "WH_SIGN_BOARD", (0, -0.4, 4.2))
    kit.wear(board, f"WH_ICON_{icon}")


def shop_meshes(kit):
    shop_parts(kit)
    kit.mesh("WH_LAMP_HOOK", House().light((0, 0, 0)))  # a wall lantern by itself
    kit.fit("WH_LAMP_HOOK", "WH_LAMP_LIGHT_GLOW", (0, -1.25, 1.55))
    kit.mesh("WH_STACK", stack())
    kit.fit("WH_STACK", "WH_CHIMNEY_POT", (0, 15.2, 0), 0, 1.6)
    dress(kit, "WH_SHOPHOUSE", shophouse(), (0, 24, 15))
    for name in ("RED", "OX", "MOSS"):
        kit.mesh(f"WH_SHOPHOUSE_ROOF_{name}", shop_roof(ROOFS[name]))


# ---------------------------------------------------------------- the wider town: bold houses, each worn with its own roof, porch and clutter
def bold_leaf(color=HOT, w=5.0, h=8.0):
    """Door leaf in few faces, hung at the origin and reaching towards +X."""
    r = Shape()
    for k in range(3):
        r.box(((k + 0.5) * w / 3, h / 2, k % 2 * 0.1), (w / 3 - 0.08, h, 0.6), shade(color, (1, 0.88, 1.05)[k]))
    for y in (h * 0.2, h * 0.78):
        r.hull([(x, y + q, z) for x, q in ((0, -0.5), (0, 0.5), (w * 0.85, 0)) for z in (0.2, 0.55)], IRON)
    return r.box((w - 0.8, h * 0.48, 0.5), (0.7, 0.9, 0.4), IRON)


def steps(s, x, z, wide=8, rise=1.2):
    s.box((x, rise / 2 - 1, z + 1.6), (wide, rise + 2, 3.4), shade(STONE, 1.06), top=0.96)
    return s.box((x, rise / 2 - 1.4, z + 3.9), (wide + 2, rise + 1.6, 2.8), shade(STONE, 0.92), top=0.96)


TALL_LINE = [(12.6, 31), (9.6, 34), (5, 41.6), (0, 56)]


def tall():
    """17 square and 56 high: three floors, each hung out past and turned on the one below."""
    s = House()
    plinth(s, 18, 18, 2.4, 71)
    s.box((0, 6.6, 0), (16.6, 9, 16.6), shade(STONE, 1.1), top=0.95)
    s.entry("WH_DOOR_BOLD", (-3.2, 1.2, 8.3), frame=DARK)
    steps(s, -3.2, 8.4)
    pane(s, (4.4, 6.6, 8.2), 3.6, 4, 0, True)
    s.stones(16.4, 16.4, 2.6, 10.4, shade(STONE, 1.06), seed=72, share=0.2, long=3.6, course=1.9)
    for y, q, tilt, z in ((11, 19, -1.5, 0.6), (20.6, 20.6, 2.0, 1.2)):
        h, floor = (9.6, 11.4)[y > 12], House()
        floor.box((0, 0.6, 0), (q + 1.4, 1.5, q + 1.4), DARK).box((0, h / 2 + 1, 0), (q - 0.6, h, q - 0.6), PLASTER)
        for face in range(4):
            floor.add(frame(q - 0.4, h - 0.2, 3, (0,) if (face + (y > 12)) % 2 else (2,), 1.35), turn((0, 1.2, q / 2 - 0.4), face * 90), face * 90)
        for x in (-3.1, 3.1) if y < 12 else (0,):
            pane(floor, (x, h / 2 + 1, q / 2 - 0.1), 3.6 if y < 12 else 6, 4.4, 0, x >= 0, point=0 if y < 12 else 1.8)
        pane(floor, (-q / 2 + 0.1, h / 2 + 1, 0), 3.4, 4.2, -90)
        s.add(floor, (0, y, z), tilt)
        s.glow.add(floor.glow, (0, y, z), tilt)
    gable_wall(s, (0, 0, 1.2), 20, 19.8, [(9.9, 32.4), *TALL_LINE[2:]], PLASTER, 90)
    for z, yaw in ((11.3, 0), (-8.9, 180)):
        r = Shape().box((0, 39, 0), (11, 1.2, 1), DARK).box((0, 44.5, 0), (1.2, 10, 0.9), DARK)
        s.add(r, (0, 0, z), yaw)
    pane(s, (0, 36.4, 11.2), 3, 3.4, 0, True)
    for x in (-7, 7):  # knees under the first floor
        s.hull([(x + e, y, z) for e in (-0.8, 0.8) for y, z in ((11, 8), (11, 11), (6.6, 8.2))], DARK)
    return s.settle(("FOOT_WEEDS", 4.6, 9, 0, 0.9), ("FOOT_STONES", 9, -4, 90), ("FOOT_WEEDS", -9, 3, -90))


def tall_roof(colors):
    s = roof(Shape(), (0, 0, 1.2), 24.6, TALL_LINE, colors, DARK, 1.0, yaw=90, tile=5.2, course=4.6)
    return horns(s, 55.4, 13.8, 5.4)


SLIDE_FRONT, SLIDE_BACK = [(12.4, 11.4), (8.6, 15), (0, 31)], [(17.6, 3.6), (11, 9.6), (5, 19.4), (0, 31)]


def catslide():
    """22 by 19: low in front, and a roof behind that comes down far enough to run up."""
    s = House()
    plinth(s, 22, 19, 2.4, 81)
    s.box((0, 7.4, 1.2), (21, 10, 15.8), PLASTER)
    s.hull([(x, y, z) for x in (-10.4, 10.4) for y, z in ((12, 9), (17, 7), (30.4, 0), (18.6, -5), (9, -10.6), (4, -10.6), (4, 9))], PLASTER)
    s.box((0, 4.6, -10.4), (21, 6, 5), shade(STONE, 1.05))
    s.add(frame(21.4, 9.8, 4, (3,), 1.4), (0, 2.5, 9.1))
    for x in (-1, 1):
        side = frame(17, 9.6, 3, (0,), 1.4).box((0, 15.2, 0), (13, 1.2, 1), DARK).box((0.6, 20.4, 0), (1.3, 14, 0.9), DARK)
        s.add(side, (x * 10.5, 2.5, 0.6), x * 90)
        pane(s, (x * 10.7, 21.6, 1.4), 3.4, 4, x * 90, x > 0)
    pane(s, (-10.6, 7.4, 4.6), 3.2, 4, -90, True)
    s.entry("WH_DOOR_BOLD", (-4.6, 1.2, 9.4), frame=DARK)
    steps(s, -4.6, 9.4)
    pane(s, (4.8, 7.4, 9.2), 5.2, 4.4, 0, True)
    return s.settle(("FOOT_WEEDS", 5, 9.6, 0), ("FOOT_STONES", 11, 6, 70), ("LOG_PILE", 11, -2, 90, 0.9), ("FOOT_WEEDS", -11, -3, -90), ("FOOT_STONES", -10, 9.6, -20))


def slide_roof(colors):
    s = roof(Shape(), (0, 0, 0), 25, SLIDE_FRONT, colors, DARK, 1.0, tile=5.4, course=4.6, sides=(1,))
    roof(s, (0, 0, 0), 25, SLIDE_BACK, colors, DARK, 1.0, tile=5.4, course=4.6, sides=(-1,))
    s.box((-4.6, 16.4, 9.6), (9, 1, 1), DARK)
    return horns(horns(s, 30.4, 12.2, 5, 90), 30.4, 12.2, 5, -90)


def cone(s, rings, colors, sides=10, lean=(0, 0), low=0):
    """Tiled cone in stepped courses; rings are (radius, y); lean moves the tip sideways."""
    top = rings[-1][1]
    for k, ((r0, y0), (r1, y1)) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            a, b = 2 * math.pi * (j + k % 2 / 2 + 0.02) / sides, 2 * math.pi * (j + k % 2 / 2 + 0.98) / sides
            pts = []
            for r, y in ((r0 + 0.7, y0 - 0.5), (r0 - 0.8, y0 - 0.2), (r1 + 0.1, y1 + 0.3), (max(r1 - 0.9, 0.05), y1)):
                t = max((y - rings[0][1]) / (top - rings[0][1]), 0) ** 2
                pts += [(math.sin(q) * r + lean[0] * t, y, math.cos(q) * r + lean[1] * t) for q in (a, b)]
            s.hull(pts, shade(colors[(j * 2 + k) % len(colors)], 0.94 + (j * 7 + k * 3) % 5 * 0.03))
    return s


def round_house():
    """Round corner house, 21 across, under a tall crooked cone."""
    s = House()
    lathe(s, (0, 0, 0), [(11.6, -4), (11.4, 1.6), (10.4, 1.8), (9.4, 11.6)], lambda i, k: shade(STONE, (0.9, 1.0)[k % 2] if i < 2 else (1.06, 1.14)[k % 2]), 10, 18)
    lathe(s, (0, 0, 0), [(10.4, 11.4), (11.4, 12.2), (11.4, 13.2), (10.6, 13.2), (10.9, 21.6)], lambda i, k: DARK if i < 3 else (PLASTER, shade(PLASTER, 0.95))[k % 2], 10, 18)
    for k in range(10):
        a = math.radians(36 * k + 18)
        s.beam((math.sin(a) * 10.9, 13, math.cos(a) * 10.9), (math.sin(a) * 11.2, 21.8, math.cos(a) * 11.2), 1.4, DARK)
        s.hull([(math.sin(a + e) * r, y, math.cos(a + e) * r) for e in (-0.07, 0.07) for r, y in ((9.6, 11.8), (12, 11.8), (9.7, 8))], DARK)
    s.entry("WH_DOOR_BOLD", (0, 1.2, 10.1), frame=DARK)
    steps(s, 0, 10)
    for k, (yaw, y) in enumerate(((72, 6.4), (-72, 6.4), (180, 6.4))):
        pane(s, turn((0, y, 9.6), yaw), 3, 3.8, yaw, k != 1)
    for k, yaw in enumerate((0, 108, -108, 180)):
        pane(s, turn((0, 17.4, 10.5), yaw), 3.8, 4.4, yaw, k < 2)
    s.box((0, 11, 11.6), (8, 0.9, 4), DARK, pitch=14)
    return s.settle(("FOOT_WEEDS", 7.4, 8.2, 40, 0.9), ("FOOT_STONES", -8, -7.6, 225), ("FOOT_WEEDS", 9.6, -5, 115, 0.8))


def round_roof(colors):
    rings = [(14.4, 19.8), (11.8, 23.4), (9.4, 28), (7, 33.6), (4.6, 40), (2.4, 47), (0.7, 55)]
    s = cone(Shape(), rings, colors, 10, (4.4, 0))
    return s.cylinder((4.6, 54, 0), 0.9, 1.2, DARK, 6).cylinder((4.8, 55, 0), 1.2, 5, HOT, 6, 0.05, roll=-12)


HALL_LINE, WING_LINE = [(14.6, 22), (11, 25), (5.4, 33), (0, 44)], [(12.4, 22), (9.4, 25), (4.8, 33), (0, 46)]


def hall():
    """Rich folk's house, 36 by 21, with a tall wing thrust at the street."""
    s, w, d = House(), 36, 21
    plinth(s, w, d, 2.4, 91)
    plinth(s, 17, 9, 2.4, 92, (-8, 13))
    pale = shade(STONE, 1.12)
    s.box((0, 7, 0), (w - 1, 10, d - 1), pale).box((-8, 7, 11), (15.8, 10, 13), pale)
    s.quoins(w - 1, d - 1, 2.6, 11.4, STONE, course=2.2)
    s.box((0, 12.4, 0), (w + 1.6, 1.6, d + 1.6), DARK).box((-8, 12.4, 12), (19, 1.6, 15), DARK)
    top = under(HALL_LINE, 10.8)
    s.box((0, (13 + top) / 2, 0), (w, top - 13, d), PLASTER).box((-8, 18.4, 11.8), (17.4, 11, 14), PLASTER)
    gable_wall(s, (0, 0, 0), w, d, HALL_LINE, PLASTER)
    gable_wall(s, (-8, 0, 9.4), 19, 17.4, WING_LINE, PLASTER, 90)
    h = top - 13
    s.add(frame(17.6, h, 3, (2,), 1.5), (8.8, 13, d / 2)).add(frame(w, h, 6, (0, 5), 1.5), (0, 13, -d / 2), 180)
    for x in (-1, 1):
        s.add(frame(d, h, 3, (1,), 1.5).box((0, 14.8, 0), (12, 1.3, 1), DARK).box((0, 19, 0), (1.3, 14, 0.9), DARK), (x * w / 2, 13, 0), x * 90)
        pane(s, (x * (w / 2 + 0.1), 29, 0), 3.4, 4, x * 90)
    face = frame(17.4, 11, 4, (0, 3), 1.5).box((0, 16.4, 0), (11, 1.3, 1), DARK).box((0, 24, 0), (1.3, 14, 0.9), DARK)
    s.add(face, (-8, 13, 18.9))
    pane(s, (-8, 19.4, 19.2), 6.2, 6, 0, True, point=2)
    pane(s, (-8, 32.6, 18.9), 3, 4, 0, True)
    pane(s, (-8, 7, 17.6), 8, 5.4, 0, True)
    for x in (5, 13):
        pane(s, (x, 18.4, d / 2 + 0.2), 4, 5, 0, x < 9)
        pane(s, (x - 9, 18.4, -d / 2 - 0.2), 4, 5, 180)
    s.entry("WH_DOOR_BOLD", (6.4, 1.2, 10.2), 5, 8, 0, STONE, True)
    steps(s, 6.4, 10.4, 9)
    pane(s, (13.6, 7, 10.2), 4, 4.8, 0, True)
    for x in (-15.2, -0.8):
        s.hull([(x + e, y, z) for e in (-0.8, 0.8) for y, z in ((12, 17.4), (12, 19.8), (7, 17.6))], DARK)
    s.light((2, 9.6, 10.2), 0)
    return s.settle(("FOOT_WEEDS", 13.4, 10.8, 0), ("FOOT_WEEDS", -8, 17.8, 0, 1.1), ("FOOT_STONES", 18, -4, 90), ("FOOT_WEEDS", -18, 2, -90), ("FOOT_STONES", -12, -10.4, 180), ("FOOT_WEEDS", 6, -10.4, 180))


def hall_roof(colors):
    s = roof(Shape(), (0, 0, 0), 40, HALL_LINE, colors, DARK, 1.1, tile=5.6, course=5)
    roof(s, (-8, 0, 10.4), 22, WING_LINE, colors, DARK, 1.1, yaw=90, tile=5.4, course=5)
    horns(s, 45.4, 21.6, 6, at=(-8, 0))
    return horns(horns(s, 43.4, 19.8, 5.4, 90), 43.4, 19.8, 5.4, -90)


GREAT_LINE = [(17.8, 11.4), (13.4, 17), (7, 29), (0, 50)]


def great():
    """Work hall, 44 by 26: a barn of a roof on great bent timbers, wide doors, and a hoist beam. Brewers, millers and founders use it."""
    s, w, d = House(), 44, 26
    plinth(s, w, d, 2.4, 95)
    s.box((0, 8, 0), (w - 1, 12, d - 1), shade(STONE, 1.08))
    s.stones(w - 1, d - 1, 3, 13, shade(STONE, 1.04), seed=96, share=0.16, long=4.6, course=2.3)
    s.box((0, 14.2, 0), (w + 0.4, 1.8, d + 0.2), DARK)
    gable_wall(s, (0, 0, 0), w - 1, d - 1, GREAT_LINE, shade(DARK, 1.9))
    for x in (-1, 1):
        for k in range(5):
            z = -9 + k * 4.5
            s.box((x * (w / 2 - 0.4), 15 + (under(GREAT_LINE, abs(z)) - 16) / 2, z), (0.7, under(GREAT_LINE, abs(z)) - 17, 0.9), DARK)
        s.box((x * (w / 2 - 0.3), 26, 0), (0.8, 1.6, 14), DARK)
        pane(s, (x * (w / 2 - 0.2), 21, 0), 6, 6, x * 90, True)
        pane(s, (x * (w / 2 - 0.2), 32, 0), 3.6, 4, x * 90)
        for z in (-1, 1):  # the bent timbers, outside the wall
            for a, b, q in (((14.4, -1), (15.2, 8), 2.6), ((15.2, 8), (12.8, 17.4), 2.3)):
                s.beam((x * 14.5, a[1], z * a[0]), (x * 14.5, b[1], z * b[0]), q, DARK)
    bay = [(9.6, 17.4), (0, 34)]
    s.box((0, 9.4, 12.4), (17, 17, 5), shade(STONE, 1.12))
    gable_wall(s, (0, 0, 8), 13.6, 16.6, bay, PLASTER, 90)
    s.add(Shape().box((0, 0, 0), (17.8, 1.6, 1.2), DARK).box((0, 7.4, 0), (1.4, 14, 1), DARK).box((0, 5.6, 0), (10, 1.2, 1), DARK), (0, 18, 15))
    s.entry("WH_DOOR_GREAT", (-2.75, 1.2, 14.9), 5.5, 11, 0, DARK)
    s.entry("WH_DOOR_GREAT", (2.75, 1.2, 14.9), 5.5, 11, 0, DARK)
    s.box((0, 0, 17), (15, 2.2, 5), shade(STONE, 1.04), top=0.96)
    s.box((0, 32, 15.4), (1.4, 1.4, 9), DARK)
    s.part("WH_HOIST", (0, 31.4, 18.6), 0, 1.4)
    for x in (-1, 1):
        pane(s, (x * 14.6, 8.4, 12.7), 5.6, 5, 0, True)
        pane(s, (x * 9, 8.4, -12.7), 5, 5, 180)
        s.part("WH_LAMP_HOOK", (x * 7.6, 12, 15))
    return s.settle(("FOOT_STONES", -20, 13, -10), ("FOOT_WEEDS", 17, 13, 0, 1.1), ("LOG_PILE", 22, 4, 90), ("FOOT_WEEDS", -22, 3, -90, 1.1), ("FOOT_STONES", 6, -13, 180), ("FOOT_WEEDS", -14, -13, 180, 1.2))


def great_roof(colors):
    s = roof(Shape(), (0, 0, 0), 48, GREAT_LINE, colors, DARK, 1.2, tile=6.4, course=5.6)
    roof(s, (0, 0, 9.6), 14.6, [(11.4, 15.4), (0, 35)], colors, DARK, 1.0, yaw=90, tile=5, course=5)
    horns(s, 34.4, 17, 4.6)
    return horns(horns(s, 49.4, 23.8, 7, 90), 49.4, 23.8, 7, -90)


def smithy():
    """Open forge, 30 by 20, round one great battered stack."""
    s, w, d = House(), 30, 20
    plinth(s, w, d, 1.0, 101)
    s.box((0, 0.7, 0), (w - 1.4, 1.0, d - 1.4), shade(STONE, 0.8))
    s.box((0, 7, -8.4), (w - 1, 12.4, 2.6), STONE).box((-13.4, 7, -3), (2.6, 12.4, 13), STONE)
    s.stones(w - 1, d - 0.8, 2, 12, shade(STONE, 1.05), seed=102, share=0.0)
    s.hull([(x, y, z) for x, z, y in ((-9.6, -9.6, 0), (3.6, -9.6, 0), (-9.6, 0, 0), (3.6, 0, 0), (-9.6, 0, 5), (3.6, 0, 5), (-9.6, -9.6, 5), (3.6, -9.6, 5))], shade(STONE, 0.86))  # hearth
    s.hull([(x, y, z) for x, z, y in ((-10, -9.6, 11), (4, -9.6, 11), (-10, 0.4, 11), (4, 0.4, 11), (-6.4, -9, 22), (0.4, -9, 22), (-6.4, -3, 22), (0.4, -3, 22))], shade(STONE, 0.94))  # hood
    s.box((-3, 32, -6), (6.6, 24, 6.2), shade(STONE, 1.02), top=0.82).box((-3, 44.4, -6), (7, 1.8, 6.6), shade(STONE, 0.8))
    for x in (-9.4, 3.4):
        s.box((x, 8, -1), (1.2, 6.4, 1.4), shade(STONE, 0.8))
    for x in (-13, 0.4, 13):
        s.box((x, 7.2, 8), (2.2, 13, 2.2), DARK, top=0.9).box((x, 1.4, 8), (3.4, 2.2, 3.4), STONE, top=0.9)
        for q in (-1, 1):
            if abs(x + q * 5) < 14:
                plank(s, (x, 8.6), (x + q * 4.6, 13), 1.2, 1.1, DARK, 8)
    s.box((0, 13.6, 8), (w + 2, 1.8, 2), DARK).box((13.6, 13.6, 0), (2, 1.8, 18), DARK).box((-13.6, 13.6, 0), (2, 1.8, 18), DARK)
    for x in (-13.4, 13.4):
        s.hull([(x + e, y, z) for e in (-0.5, 0.5) for y, z in ((14, 8.6), (14, -8.6), (27.4, 0))], shade(DARK, 1.8))
    s.part("WH_FORGE_FIRE_GLOW", (-3, 4.9, -4)).part("WH_CHIMNEY_POT", (-3, 45, -6), 0, 2.2)
    s.part("WH_ANVIL", (-3, 1.2, 4)).part("WH_GRINDSTONE", (8.4, 1.2, -4), 90).part("WH_BELLOWS", (-12, 5, -4.6), 90)
    s.part("WH_WEAPON_RACK", (8.6, 1.2, -6.4)).part("WH_LAMP_HOOK", (13, 10.4, 9.2)).part("WH_RAIN_BUTT", (5.6, 1.4, -4.4)).part("WH_BUTT_WATER", (5.6, 4.8, -2.7))
    return s.settle(("FOOT_STONES", 15, -4, 90), ("LOG_PILE", -15, 2, -90), ("FOOT_WEEDS", 4, -10, 180))


def smithy_roof(colors):
    s = roof(Shape(), (0, 0, 0), 33, [(13.6, 11.4), (8, 17.4), (0, 29.6)], colors, DARK, 1.0, tile=5.6, course=4.8)
    return horns(horns(s, 29.2, 16.4, 5.4, 90), 29.2, 16.4, 5.4, -90)


def smith_parts(kit):
    s, r = Shape(), np.random.default_rng(5)
    for k in range(9):
        a, q = k * 2.4, 0.5 + k * 0.33
        x, z, h = math.sin(a) * q * 1.4, math.cos(a) * q * 0.8, r.uniform(1.6, 4.2) - q * 0.4
        s.hull([(x - 0.8, 0, z - 0.6), (x + 0.8, 0, z - 0.6), (x, 0, z + 0.9), (x + r.uniform(-0.4, 0.4), h, z), (x + 0.7, h * 0.4, z), (x - 0.7, h * 0.4, z)], (0xF08A2C, 0xF5B73E, 0xE2602A)[k % 3])
    kit.mesh("WH_FORGE_FIRE_GLOW", s, solid=False, anim="Flicker", effect="Fire", emit=(0, 1.5, 0))
    s = Shape().cylinder((0, 0, 0), 1.9, 2.4, shade(DARK, 1.6), 8, 1.7).cylinder((0, 1.6, 0), 1.95, 0.4, IRON, 8)
    s.hull([(x, y, z) for x, y, z in ((-1.2, 2.4, -0.8), (1.2, 2.4, -0.8), (-1.2, 2.4, 0.8), (1.2, 2.4, 0.8), (-0.8, 3.2, -0.5), (0.8, 3.2, 0.5), (-0.8, 3.2, 0.5), (0.8, 3.2, -0.5))], IRON)
    s.hull([(x, y, z) for x, y, z in ((-1.7, 4.2, -0.9), (1.8, 4.2, -0.9), (-1.7, 4.2, 0.9), (1.8, 4.2, 0.9), (-3.4, 4.1, 0), (-1.2, 3.1, 0.5), (1.4, 3.1, 0.5), (-1.2, 3.1, -0.5), (1.4, 3.1, -0.5))], shade(IRON, 1.3))
    kit.mesh("WH_ANVIL", s)
    slots(kit, "WH_ANVIL", "LONG", [("WORK", (0, 4.2, 0))], "craft")
    s = Shape()
    for z in (-1.1, 1.1):
        for x in (-1.7, 1.7):
            s.beam((x, -0.2, z), (0, 3.2, z), 0.6, DARK)
    s.box((0, 0.9, 0), (4.2, 1.2, 1.4), shade(DARK, 1.6))
    kit.mesh("WH_GRINDSTONE", s)
    kit.mesh("WH_GRINDSTONE_WHEEL", Shape().cylinder((0, 0, -0.55), 2.1, 1.1, shade(STONE, 1.1), 14, pitch=90).beam((0, 0, -1.6), (0, 0, 1.9), 0.4, IRON).beam((0, 0, 1.8), (0.9, 0.9, 1.8), 0.35, IRON).beam((0.9, 0.9, 1.7), (0.9, 0.9, 2.7), 0.4, HOT, 6), solid=False, anim="Roll")
    kit.fit("WH_GRINDSTONE", "WH_GRINDSTONE_WHEEL", (0, 3.2, 0))
    s = Shape().hull([(x, y, z) for x, y, z in ((-1.9, 0, -2), (1.9, 0, -2), (-0.6, 0, 2.6), (0.6, 0, 2.6), (-1.9, 2.4, -2), (1.9, 2.4, -2), (-0.6, 0.7, 2.6), (0.6, 0.7, 2.6))], 0x7A4A36)
    s.hull([(x, y, z) for x, y, z in ((-2.1, 2.3, -2.2), (2.1, 2.3, -2.2), (-0.7, 0.7, 2.7), (0.7, 0.7, 2.7), (-2.1, 2.9, -2.2), (2.1, 2.9, -2.2), (-0.7, 1.2, 2.7), (0.7, 1.2, 2.7))], shade(DARK, 1.6)).beam((0, 2.8, -2.2), (0, 3.4, -4.6), 0.5, HOT, 6)
    kit.mesh("WH_BELLOWS", s, solid=False, anim="Pulse", effect="Embers", emit=(0, 0.5, 3))


# ---------------------------------------------------------------- gates and towers
def gate():
    """Arch over a road, 28 clear: two battered towers and a fighting walk between them."""
    s = Shape()
    for x in (-1, 1):
        s.box((x * 20, 1, 0), (13, 14, 13), shade(STONE, 0.86), top=0.92).box((x * 20, 20, 0), (11.4, 28, 11.4), STONE, top=0.82)
        s.box((x * 20, 34.6, 0), (12.4, 2.2, 12.4), DARK).box((x * 20, 39, 0), (11.4, 7, 11.4), PLASTER)
        for face in range(4):
            s.add(frame(11.6, 7, 2, (face % 2,), 1.3), turn((0, 35.6, 5.7), face * 90) + (x * 20, 0, 0), face * 90)
            for k in range(5):
                y = 5 + k * 5.4
                s.box(turn(((k % 2 - 0.5) * 4, y, 5.75 - (y - 6) * 0.036), face * 90) + (x * 20, 0, 0), (4.4, 2.2, 0.7), shade(STONE, (0.88, 1.1)[k % 2]), yaw=face * 90)
        s.hull([(x * a, y, z) for a, y in ((14.6, 27), (14.6, 14), (7, 27)) for z in (-2.4, 2.4)], DARK)
        for k in range(3):  # ledges up the outer side
            s.box((x * 26.4, 6 + k * 6, -3 + k * 3), (3.6, 1.2, 4), DARK)
        cap = cone(Shape(), [(9.4, 41.6), (6.6, 46.4), (3.8, 53), (0.8, 62)], TILE, 8).cylinder((0, 61, 0), 0.9, 5, HOT, 6, 0.05)
        s.add(cap, (x * 20, 0, 0), 22.5)
    s.box((0, 27.6, 0), (29, 2.2, 7), DARK).box((0, 25.4, 0), (29, 2.4, 4), shade(DARK, 1.5))
    for z in (-3.4, 3.4):
        for k in range(5):
            s.box((-11.6 + k * 5.8, 30.4, z), (3.4, 3.6, 0.9), shade(DARK, (1.7, 1.9)[k % 2]))
    for k in range(9):  # teeth over the road
        s.hull([(-12.4 + k * 3.1 + a, y, b) for a, b, y in ((-0.7, -0.7, 24.4), (0.7, -0.7, 24.4), (-0.7, 0.7, 24.4), (0.7, 0.7, 24.4), (0, 0, 21))], IRON)
    return s


def beacon():
    """Guard tower, 92 high: ledges wind up the outside to a fire that shows for miles."""
    s = House()
    plinth(s, 24, 24, 3, 111)
    s.box((0, 28, 0), (21, 52, 21), STONE, top=0.74)
    rng = np.random.default_rng(12)
    for face in range(4):
        r = Shape()
        for k in range(15):
            y, half = 5 + k * 3.2, 10.5 * (1 - (k * 3.2 + 3) / 52 * 0.26)
            for x in (-1, 1):
                r.box((x * (half - 1.5 - k % 2 * 0.8), y, half - 0.1), (3.4 + k % 2 * 1.6, 2.6, 1.1), shade(STONE, (0.86, 1.08, 0.97)[k % 3]))
        for y in (24, 42):
            if (face + (y > 30)) % 2:
                r.box((0, y, 10.5 * (1 - (y - 2) / 52 * 0.26)), (2, 6, 0.9), 0x2C231C)
        for k in range(3):  # winding ledges, 4 studs up each time
            y = 5 + (face + k * 4) * 4.0
            half = 10.5 * (1 - (y - 2) / 52 * 0.26)
            r.box((half * 0.9 - 2 - k % 2, y, half + 1.8), (6.4, 1.1, 4.4), DARK).hull([(half * 0.9 - 2 - k % 2 + e, y + q, half + z) for e in (-0.6, 0.6) for q, z in ((-0.4, 3.4), (-0.4, 0), (-3.6, 0))], DARK)
        s.add(r, yaw=face * 90)
        for x in (-7.4, 0, 7.4):
            s.hull([turn((x + e, y, z), face * 90) for e in (-0.8, 0.8) for y, z in ((54, 7), (54, 12.4), (46, 7.8))], DARK)
        for x in (-10.4, -3.4, 3.6):
            s.box(turn((x + 1.4, 58.2, 12), face * 90), (4.4, 5, 1.2), shade(DARK, (1.6, 1.85)[int(x) % 2]), yaw=face * 90)
        s.beam(turn((11.4, 55, 11.4), face * 90), turn((10, 72, 10), face * 90), 1.7, DARK)
    s.box((0, 54.8, 0), (26, 1.8, 26), DARK)
    s.cylinder((0, 55, 0), 4.6, 4.2, shade(STONE, 0.86), 8, 5.4).cylinder((0, 59, 0), 5.8, 1.4, IRON, 8)
    s.box((0, 72.4, 0), (24, 1.8, 24), DARK)
    ring = [(17, 72.6), (11.6, 76.4), (6, 84), (0.8, 96)]
    s.top.add(cone(Shape(), ring, TILE, 8).cylinder((0, 94, 0), 1.1, 8, HOT, 6, 0.05), yaw=22.5)
    s.entry("WH_DOOR_BOLD", (0, 1.2, 10.8), 5, 8, 0, STONE, True)
    steps(s, 0, 11.2)
    s.light((4.6, 9.6, 10.4), 0)
    s.part("WH_BEACON_FIRE_GLOW", (0, 60, 0))
    for face in range(4):
        s.part("WH_BANNER_HOT", turn((0, 52, 13.4), face * 90), face * 90)
    return s.settle(("FOOT_STONES", 9, 12, 20, 1.2), ("FOOT_WEEDS", -12, 4, -90, 1.2), ("FOOT_WEEDS", 12, -5, 90, 1.2), ("FOOT_STONES", -7, -12, 180, 1.2))


def belltower():
    """Leaning open tower, 74 high, on four splayed legs, with a shrine at its foot and floors to climb."""
    s = House()
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 10.6, -3, z * 10.6), (x * 4.6 + 1.6, 58, z * 4.6), 2.4, DARK).box((x * 10.3, 0.4, z * 10.3), (4.6, 3.4, 4.6), STONE, top=0.85)
    for k, y in enumerate((14, 28, 42)):
        q, lean = 10.4 - y * 0.1, y / 58 * 1.6
        s.box((lean, y, 0), (2 * q + 2.4, 1.4, 2 * q + 2.4) if k % 2 else (2 * q + 2.4, 1.4, q + 3), shade(DARK, 1.6))
        for face in range(4):
            a, b = turn((-q, y - 11.6, q), face * 90), turn((q - 0.8, y - 0.8, q - 0.8), face * 90)
            s.beam(a + (lean * 0.5, 0, 0), b + (lean, 0, 0), 1.1, DARK)
            s.box(turn((0, y - 0.2, q), face * 90) + (lean, 0, 0), (2 * q + 3, 1.6, 1.4), DARK, yaw=face * 90)
        s.box((lean + (-1) ** k * 7, y - 7, 0), (4, 1.0, 4.4), shade(DARK, 1.9))
    s.box((1.6, 57.6, 0), (15, 2, 15), DARK)
    s.part("WH_BELL", (1.5, 56.4, 0))
    ring = [(12, 57.8), (7.6, 62), (3.6, 68), (0.6, 78)]
    s.top.add(cone(Shape(), ring, ROOFS["OX"], 8, (1.4, 0)).cylinder((1.5, 76.4, 0), 0.9, 6, HOT, 6, 0.05), (1.6, 0, 0), 22.5)
    s.box((0, 1.2, 0), (7, 3.4, 5), STONE, top=0.9).box((0, 3.2, 0), (8, 0.9, 6), shade(STONE, 1.12))
    s.box((0, 9, -2.4), (0.9, 11, 0.9), HOT).add(star(3, (HOT, shade(HOT, 0.8)), thick=0.6, flat=False), (0, 11, -2.1))
    return s


def tower_parts(kit):
    s = Shape()
    r = np.random.default_rng(15)
    for k in range(12):
        a, q = k * 2.4, 0.6 + k * 0.33
        x, z, h = math.sin(a) * q, math.cos(a) * q, r.uniform(5, 9) - q * 0.9
        s.hull([(x - 1.3, 0, z - 1), (x + 1.3, 0, z - 1), (x, 0, z + 1.5), (x + r.uniform(-0.8, 0.8), h, z), (x + 1.2, h * 0.4, z), (x - 1.2, h * 0.4, z)], (0xF08A2C, 0xF5B73E, 0xE2602A)[k % 3])
    kit.mesh("WH_BEACON_FIRE_GLOW", s, solid=False, anim="Flicker", effect="Fire", emit=(0, 3, 0))
    s = lathe(Shape().beam((0, 0.4, 0), (0, -1.4, 0), 0.7, IRON), (0, -7.6, 0), [(3.4, 0), (3.1, 0.9), (2.2, 3), (2.0, 5), (1.1, 6.3), (0.5, 6.4)], lambda i, k: (COPPER, shade(COPPER, 1.18))[k % 2], 12)
    kit.mesh("WH_BELL", s.beam((0, -5, 0), (0, -8.4, 0), 0.6, IRON, 6), solid=False, anim="Sway")
    wave = [(0, -y, 0.24 * math.sin(y * 0.7)) for y in np.linspace(0, 13, 6)]
    s = cloth(wave, 5.2, 0.24, (HOT, shade(HOT, 0.93))).hull([(x, y, z) for x, y in ((-2.6, -13), (0, -13), (-2.6, -16.4)) for z in (-0.3, 0)], HOT).hull([(x, y, z) for x, y in ((2.6, -13), (0, -13), (2.6, -16.4)) for z in (-0.3, 0)], HOT)
    kit.mesh("WH_BANNER_HOT", s.beam((-3.4, 0.2, 0), (3.4, 0.2, 0), 0.6, DARK, 6), solid=False, anim="Sway")  # plain field: an emblem hangs from the same point
    kit.mesh("WH_EMBLEM_ROSE", star(1.9, (0x33241D, 0x4F382B), thick=0.6, flat=False), solid=False, anim="Sway", pivot=(0, 5, 0))
    for host in ("WH_BANNER_HOT",):
        kit.show(host, "EMBLEM", (0, -7, 0.2), (4, 4, 0.4), kind="emblem")
        kit.fit(host, "WH_EMBLEM_ROSE", (0, -5, -0.1))
    kit.mesh("WH_GATE", gate(), seat="free")
    for x in (-1, 1):
        for z, yaw in ((6.6, 0), (-6.6, 180)):
            kit.fit("WH_GATE", "WH_BANNER_HOT", (x * 20, 31.4, z), yaw)
        kit.fit("WH_GATE", "WH_LAMP_HOOK", (x * 14.6, 12, 5.4))
        kit.fit("WH_GATE", "WH_LAMP_HOOK", (x * 14.6, 12, -5.4), 180)
    s = Shape()  # portcullis, drawn up; it drops 19 studs
    for k in range(9):
        s.box((-11.2 + k * 2.8, 9.5, 0), (0.7, 19, 0.7), IRON).hull([(-11.2 + k * 2.8 + a, y, b) for a, b, y in ((-0.5, -0.5, 0), (0.5, -0.5, 0), (0, 0.5, 0), (0, 0, -1.8))], IRON)
    for y in (2, 7, 12, 17):
        s.box((0, y, 0), (23.4, 0.7, 0.9), IRON)
    kit.mesh("WH_GATE_PORTCULLIS", s)
    dress(kit, "WH_BEACON", beacon())
    dress(kit, "WH_BELLTOWER", belltower())


# ---------------------------------------------------------------- what houses wear, and what fills yards and streets
def wear_parts(kit):
    kit.mesh("WH_DOOR_BOLD", bold_leaf())
    s = Shape()  # porch: a pointed hood on two fat posts, over a door at the origin
    for x in (-4.4, 4.4):
        s.box((x, 4.6, 5.2), (1.4, 10.6, 1.4), DARK).box((x, 0.2, 5.2), (2.2, 2, 2.2), STONE)
        s.beam((x, 7, 5.2), (x, 9.8, 1.4), 0.9, DARK).box((x, 10, 2.6), (1.3, 1.2, 6.8), DARK)
    for x in (-1, 1):
        for k in range(3):
            a, b = (6.6 - k * 2.2, 10 + k * 2.3), (4.4 - k * 2.2, 12.6 + k * 2.3)
            s.hull([(x * p[0], p[1] + q, z) for p in (a, b) for q in (0, 0.9) for z in (-0.4, 7.4)], shade(TILE[k % 3], 0.94))
    s.hull([(x, y, 6.2 + e) for x, y in ((-4.6, 10.6), (4.6, 10.6), (0, 15.4)) for e in (0, 0.6)], PLASTER)
    kit.mesh("WH_PORCH", horns(s, 15.8, 7.2, 3.2))
    s = Shape()  # lean-to shed, back to a wall at Z = 0
    s.box((0, 4, 4), (11, 8.6, 0.8), shade(DARK, 1.9))
    for x in (-5.4, 5.4):
        s.box((x, 4.4, 2), (0.9, 9.4, 4.4), shade(DARK, 1.7)).box((x, 4.2, 4.2), (1.5, 9, 1.5), DARK)
    for k in range(3):
        s.hull([(-6.6 + k * 4.4 + e, y, z) for e in (0.08, 4.3) for y, z in ((12, -0.2), (12.9, -0.2), (7.4, 6.4), (8.4, 6.4))], shade(0x8D6A46, (1, 1.12, 0.92)[k]))
    s.box((-1.6, 3.6, 4.5), (4, 7, 0.5), DARK)
    kit.mesh("WH_LEAN_TO", s)
    s = Shape().box((0, 0, 1.8), (10, 1.1, 4), DARK)  # balcony; its floor is at the origin
    for x in (-4.6, 0, 4.6):
        s.box((x, 2.2, 3.4), (0.9, 4.4, 0.9), DARK).hull([(x + e, y, z) for e in (-0.5, 0.5) for y, z in ((-0.4, 3.4), (-0.4, 0), (-4, 0))], DARK)
    s.box((0, 4, 3.4), (10.6, 0.9, 1.1), shade(DARK, 1.5)).box((0, 2.4, 3.4), (9.4, 1.4, 0.5), HOT)
    kit.mesh("WH_BALCONY", s)
    s, r = Shape(), np.random.default_rng(23)  # flags from a door to the street, laid from the origin towards +Z
    for k in range(4):
        x, w = r.uniform(-0.5, 0.5), r.uniform(4.2, 5.6)
        s.hull([(x + a * w / 2 + r.uniform(-0.3, 0.3), y, 1.3 + k * 2.6 + b * 1.18 + r.uniform(-0.12, 0.12)) for a in (-1, 1) for b in (-1, 1) for y in (-1.4, 0.22)], shade(STONE, r.uniform(0.94, 1.1)))
    kit.mesh("WH_PATH", s)
    kit.mesh("WH_BANNER_POLE", Shape().beam((0, 0, 0), (0, 1.2, 5.4), 0.7, DARK, 6).hull([(a, 1.2 + b, z) for a, b, z in ((-0.5, 0, 5.3), (0.5, 0, 5.3), (0, 0.5, 5.4), (0, -0.5, 5.3), (0, 0.4, 7.2))], HOT))


def yard_parts(kit):
    s = Shape()  # notice board
    for x in (-4, 4):
        s.box((x, 4, 0), (1.2, 10, 1.2), DARK, top=0.9).hull([(x + a, 8.8, b) for a in (-0.6, 0.6) for b in (-0.6, 0.6)] + [(x * 1.5, 11.6, 0)], HOT)
    s.box((0, 5.4, 0), (7, 5.4, 0.7), shade(DARK, 1.9)).box((0, 8.6, 0.2), (8.8, 1, 1.8), DARK).box((0, 2.5, 0.2), (8, 0.8, 1.2), DARK)
    kit.mesh("WH_NOTICE_BOARD", s)
    slots(kit, "WH_NOTICE_BOARD", "PAPER", [(f"NOTICE_{k + 1}", (-2.2 + k % 3 * 2.2, 5.3 - k // 3 * 2.3, 0.45)) for k in range(6)], "paper")
    kit.show("WH_NOTICE_BOARD", "READER", (0, 0, 5), (6, 6, 3), yaw=180, kind="stand")

    kit.mesh("WH_DUMMY_POST", Shape().cylinder((0, -0.4, 0), 1.7, 1.2, STONE, 8, 1.4).box((0, 2, 0), (0.8, 4, 0.8), DARK))
    s = Shape().cylinder((0, 0, 0), 1.0, 2.8, shade(HAY, 0.9), 8, 1.35).cylinder((0, 2.8, 0), 0.75, 1.5, shade(HAY, 1.05), 8, 0.6).beam((-3, 2.2, 0), (3, 2.2, 0), 0.8, DARK, 6)
    s.cylinder((0, 0.9, 0), 1.3, 0.5, 0x8A3B2C, 8).cylinder((0, 4.1, 0), 0.85, 0.9, IRON, 8, 0.3)
    kit.mesh("WH_DUMMY", s, anim="Sway")
    kit.fit("WH_DUMMY_POST", "WH_DUMMY", (0, 3, 0))
    kit.show("WH_DUMMY_POST", "TARGET", (0, 3, 0), (3, 5, 3), kind="target")
    s = Shape().beam((-2, -0.4, -0.6), (-0.6, 7.6, 0), 0.7, DARK).beam((2, -0.4, -0.6), (0.6, 7.6, 0), 0.7, DARK).beam((0, -0.4, -3), (0, 7, -0.2), 0.7, DARK)
    for q, z, c in ((2.8, 0.2, shade(HAY, 0.9)), (2.1, 0.7, 0xE0CFA8), (1.4, 0.95, 0x8A3B2C), (0.6, 1.2, HOT)):
        s.cylinder((0, 4.6, z), q, 0.7, c, 12, pitch=90)
    kit.mesh("WH_TARGET", s)
    kit.show("WH_TARGET", "TARGET", (0, 1.8, 1.6), (5.6, 5.6, 0.6), kind="target")

    s, r = Shape(), np.random.default_rng(33)  # three old stones and a fallen one
    for x, h, lean in ((-5, 5, 6), (0, 6.4, -4), (5, 4.4, 9)):
        s.hull(Shape._set([(a, y, z) for a, y in ((-1.6, -1), (1.6, -1), (1.6, h - 1.4), (0, h), (-1.6, h - 1.4)) for z in (-0.5, 0.5)], (x, 0, 0), r.uniform(-9, 9), 0, lean), shade(STONE, r.uniform(0.84, 1.04)))
        s.box((x, 0.1, 2.6), (3.6, 0.9, 5), 0x7E9A55, yaw=r.uniform(-4, 4), top=0.8)
    s.rock((2.4, 0.2, -2), (3, 1.4, 2), shade(STONE, 0.9), 4)
    kit.mesh("WH_GRAVES", s)

    s = Shape()  # drying frame: cloths hang from it as meshes of their own
    for x in (-13, 0, 13):
        for z in (-1, 1):
            s.beam((x, -6, z * 5.6), (x, 27, z * 1.2), 1.5, DARK)
        s.box((x, 14, 0), (1.2, 1.2, 6.6), DARK)
    s.box((0, 26, 0), (32, 1.4, 1.4), DARK).box((0, 14.6, 3.1), (30, 1.0, 1.0), DARK).box((0, 14.6, -3.1), (30, 1.0, 1.0), DARK)
    for x in (-1, 1):
        s.hull([(x * 15.6, y, z) for y in (25.4, 26.6) for z in (-0.6, 0.6)] + [(x * 19.4, 29, 0)], HOT)
    kit.mesh("WH_DRYING_FRAME", s, seat="free")
    for name, c in (("GOLD", HOT), ("RED", 0x9C3F2B), ("GREEN", 0x5E8A5A)):
        kit.mesh(f"WH_DYED_CLOTH_{name}", cloth([(0, -y, 0.5 * math.sin(y * 0.4)) for y in np.linspace(0, 19, 8)], 4.6, 0.2, (c, shade(c, 0.92))), solid=False, anim="Sway")
    for k in range(5):
        kit.fit("WH_DRYING_FRAME", f"WH_DYED_CLOTH_{('GOLD', 'RED', 'GREEN')[k % 3]}", (-10.4 + k * 5.2, 25.4, 0))

    for name, c in (("GOLD", HOT), ("RED", 0x9C3F2B), ("GREEN", 0x5E8A5A)):  # dye vats
        s = lathe(Shape(), (0, -0.3, 0), [(2.9, 0), (3.3, 3.4), (2.7, 3.4), (2.6, 2.6)], lambda i, k: shade(DARK, (1.7, 1.9)[k % 2]), 10).cylinder((0, 0.6, 0), 3.15, 0.5, IRON, 10).cylinder((0, 2.2, 0), 3.35, 0.5, IRON, 10)
        kit.mesh(f"WH_VAT_{name}", s)
        kit.mesh(f"WH_VAT_DYE_{name}", Shape().cylinder((0, 0, 0), 2.6, 0.2, c, 10), solid=False, effect="Water")
        kit.fit(f"WH_VAT_{name}", f"WH_VAT_DYE_{name}", (0, 2.6, 0))

    s = Shape()  # the first surveyor, 27 high, blade up
    s.box((0, 1.2, 0), (13, 4.4, 13), shade(STONE, 0.84), top=0.95).box((0, 4.6, 0), (9.4, 3.4, 9.4), STONE, top=0.92).box((0, 6.6, 0), (10.4, 1, 10.4), shade(STONE, 1.12))
    kit.mesh("WH_STATUE_PLINTH", s, seat="free")
    kit.show("WH_STATUE_PLINTH", "PLAQUE", (0, 3.6, 5), (4, 2, 0.4), kind="emblem")
    kit.show("WH_STATUE_PLINTH", "STATUE", (0, 7.1, 0), (8, 24, 8), kind="statue")
    a, b = 0x8C7A4C, 0xA08C58
    s = Shape().box((0, 0.4, 0), (6, 0.8, 5), shade(a, 0.8))
    for x, z in ((-1.7, -0.6), (1.7, 1.0)):
        s.hull([(x + q, y, z + w) for q, w, y in ((-0.9, -1.2, 0.6), (0.9, -1.2, 0.6), (-0.9, 1.6, 0.6), (0.9, 1.6, 0.6), (-1.2, -1, 4), (1.2, -1, 4), (-1.2, 1, 4), (1.2, 1, 4))], a)
        s.hull([(x * (1 if y < 6 else 0.7) + q * 1.3, y, z * (1 if y < 6 else 0.4) + w * 1.3) for q in (-1, 1) for w in (-1, 1) for y in (4, 8.6)], b)
    s.hull([(x, y, z) for x, y, z in ((-2.2, 8, -1.4), (2.2, 8, -1.4), (-2.2, 8, 1.4), (2.2, 8, 1.4), (-3.4, 14, -1.6), (3.4, 14, -1.6), (-3.4, 14, 2), (3.4, 14, 2), (0, 15.2, 0))], b)
    s.hull([(x, y, z) for x, y, z in ((-3, 13.8, -1.6), (3, 13.8, -1.6), (-3.8, 1.6, -4.4), (3.8, 1.6, -4.4), (-3, 13.8, -2.2), (3, 13.8, -2.2), (-3.4, 1.6, -5.2), (3.4, 1.6, -5.2))], shade(a, 0.86))
    s.box((0, 16.8, 0.3), (2.4, 3, 2.6), b, top=0.8).hull([(x, y, z) for x, y, z in ((-1.5, 17.4, -1.5), (1.5, 17.4, -1.5), (-1.5, 17.4, 1.9), (1.5, 17.4, 1.9), (0, 19.6, -0.4), (0, 18, 2.4))], a)
    for x in (-4, 4):
        s.rock((x, 14, 0), (3.6, 3, 3.8), a, int(x + 9), 16)
    s.beam((4.2, 13.6, 0.4), (6, 17.4, 1.2), 1.7, b, 6).beam((6, 17.4, 1.2), (5.4, 21.4, 1.8), 1.4, b, 6)
    s.hull([(5.4 + x, y, 1.8 + z) for x, y, z in ((-0.7, 22.4, 0), (0.7, 22.4, 0), (0, 22.4, 0.3), (0, 22.4, -0.3), (-0.6, 31, 0), (0.6, 31, 0), (0, 34, 0))], HOT).box((5.4, 22, 1.8), (3.6, 0.8, 1), a)
    s.beam((-4.2, 13.6, 0.6), (-4.6, 9.6, 2.6), 1.7, b, 6)
    s.add(star(3.6, (HOT, shade(HOT, 0.78)), thick=0.6, flat=False).cylinder((0, 0, -0.3), 3, 0.5, a, 10, pitch=90), (-4.4, 9, 3.6))
    kit.mesh("WH_STATUE", s)
    kit.fit("WH_STATUE_PLINTH", "WH_STATUE", (0, 7.1, 0))

    s = Shape()  # planter: a halved cask of flowers
    lathe(s, (0, -0.2, 0), [(1.7, 0), (2.1, 1.9), (1.8, 1.9), (1.7, 1.4)], lambda i, k: shade(DARK, (1.7, 1.95)[k % 2]), 8).cylinder((0, 0.7, 0), 2.0, 0.4, IRON, 8)
    kit.mesh("WH_PLANTER", s)
    s = Shape()
    for k in range(4):
        s.rock(turn((0.8, 2.2, 0), 90 * k), (2.1, 1.7, 2.1), LEAVES[k % 3], k, 10)
        s.cylinder(turn((1.0, 2.8, 0.3), 90 * k + 30), 0.2, 0.6, (HOT, BLOOM[0])[k % 2], 5, 0.62)
    kit.mesh("WH_PLANTER_FLOWERS", s, solid=False, anim="Foliage")
    kit.fit("WH_PLANTER", "WH_PLANTER_FLOWERS")

    s = Shape()  # street torch-lamp: a raked spear of a post
    s.box((0, 0.2, 0), (2.6, 2, 2.6), STONE, top=0.75).beam((0, 0.6, 0), (0, 12, 0), 1.0, DARK).box((0, 10.4, 1), (0.8, 0.8, 4), DARK).beam((0, 8, 0.2), (0, 10.2, 2.4), 0.6, DARK)
    s.hull([(a, 12, b) for a in (-0.6, 0.6) for b in (-0.6, 0.6)] + [(0, 14.8, 0)], HOT).beam((0, 10.2, 2.5), (0, 9.4, 2.5), 0.2, IRON)
    for x in (-0.8, 0.8):
        for z in (-0.8, 0.8):
            s.beam((x * 0.8, 6.8, 2.5 + z * 0.8), (x, 8.8, 2.5 + z), 0.24, IRON)
    s.box((0, 6.6, 2.5), (1.6, 0.4, 1.6), IRON).hull([(x, 8.8, 2.5 + z) for x in (-1.2, 1.2) for z in (-1.2, 1.2)] + [(0, 10, 2.5)], IRON)
    kit.mesh("WH_STREET_LAMP", s)
    kit.fit("WH_STREET_LAMP", "WH_LAMP_LIGHT_GLOW", (0, 7.7, 2.5), 0, 1.3)

    s, r = Shape(), np.random.default_rng(44)  # low lot wall, 12 studs
    for k in range(4):
        s.box((-4.5 + k * 3, 0.9, 0), (2.92, 3.2 + r.uniform(-0.3, 0.3), 1.9), shade(STONE, r.uniform(0.86, 1.06)), yaw=r.uniform(-3, 3), top=0.9)
    s.box((-6, 1.5, 0), (1.9, 4.6, 2.5), shade(STONE, 0.92), top=0.85).hull([(-6 + a, 3.7, b) for a in (-0.7, 0.7) for b in (-0.9, 0.9)] + [(-6, 5.4, 0)], DARK)
    kit.mesh("WH_LOT_WALL", s)
    s = Shape()  # spiked fence, 12 studs
    for k in range(5):
        s.hull([(-4.8 + k * 2.4 + a, y, b) for a in (-0.62, 0.62) for b in (-0.28, 0.28) for y in (-1.4, 3.4 + k % 2 * 0.5)] + [(-4.8 + k * 2.4, 4.7 + k % 2 * 0.5, 0)], shade(DARK, (1.7, 1.95, 1.55)[k % 3]))
    for y in (1.0, 2.7):
        s.box((0, y, 0.35), (12.4, 0.6, 0.4), DARK)
    kit.mesh("WH_SPIKE_FENCE", s)


def house_meshes(kit):
    kit.mesh("WH_DOOR_GREAT", bold_leaf(HOT, 5.5, 11))
    wear_parts(kit)
    smith_parts(kit)
    for name, body, top_, colors, lamp in (("TALL", tall, tall_roof, ("RED", "OX", "THATCH"), (0, 24, 13)), ("CATSLIDE", catslide, slide_roof, ("RED", "MOSS", "THATCH"), (5, 8, 11)), ("ROUND", round_house, round_roof, ("RED", "OX"), (0, 17, 13)),
                                           ("HALL", hall, hall_roof, ("RED", "OX"), (-8, 14, 21)), ("GREAT", great, great_roof, ("OX", "THATCH"), (0, 10, 16)), ("SMITHY", smithy, smithy_roof, ("OX",), None)):
        dress(kit, f"WH_{name}", body(), lamp)
        for c in colors:
            kit.mesh(f"WH_{name}_ROOF_{c}", top_(ROOFS[c]))
    tower_parts(kit)
    yard_parts(kit)


# ---------------------------------------------------------------- who lives where
WORN = {  # what a house can wear: letter to (piece, place, yaw, scale)
    "TALL": {"L": ("LEAN_TO", (9, 0, -2), 90, 1), "S": ("STACK", (5.4, 37, -4), 8, 1), "B": ("BALCONY", (0, 21.6, 11.4), 0, 1), "F": ("BANNER_POLE", (-9.4, 28, 10.4), 0, 1)},
    "CATSLIDE": {"P": ("PORCH", (-4.6, 0.6, 9.6), 0, 1), "S": ("STACK", (6, 20, -4), -10, 1), "L": ("LEAN_TO", (-10.8, 0, -1), -90, 0.9), "F": ("BANNER_POLE", (9.8, 11.6, 9.8), 0, 0.8)},
    "ROUND": {"F": ("BANNER_POLE", (6.6, 18, 8.6), 36, 1), "L": ("LEAN_TO", (8.6, 0, -4.6), 118, 0.9), "S": ("STACK", (-6, 24, -5), 20, 0.8)},
    "HALL": {"B": ("BALCONY", (9, 14.2, 10.8), 0, 1), "S": ("STACK", (11, 30, -4), 6, 1), "L": ("LEAN_TO", (18, 0, -3), 90, 1), "F": ("BANNER_POLE", (-16.4, 21, 18.6), 0, 1.1)},
    "GREAT": {"S": ("STACK", (-13, 34, -4), 5, 1.2), "L": ("LEAN_TO", (-22, 0, -2), -90, 1.1), "F": ("BANNER_POLE", (18, 13, 13.4), 0, 1.1), "K": ("KILN", (14, 0, -4), 0, 1)},
    "SMITHY": {"F": ("BANNER_POLE", (13, 13, 9), 0, 1)},
    "COTTAGE": {"L": ("LEAN_TO", (-13, 0, -2), -90, 1)}, "JETTY": {"L": ("LEAN_TO", (8.4, 0, -4), 90, 0.9)}, "STABLE": {},
}
SHOP_ROW = {5: ("WEAPONS", "RED", "GOLD"), 15: ("ARMOUR", "OX", "DARK"), 7: ("FOOD", "MOSS", "GOLD"), 2: ("CURIOS", "RED", "DARK"), 24: ("CLOTH", "OX", "GOLD"), 25: ("TOOLS", "MOSS", "DARK"), 33: ("POTIONS", "OX", "GOLD")}
DOORSTEP = {"TALL": (-3.2, 0, 13.6), "CATSLIDE": (-4.6, 0, 14.6), "ROUND": (0, 0, 15.2), "HALL": (6.4, 0, 15.6), "GREAT": (0, 0, 19.4), "COTTAGE": (-5.3, 0, 15.2), "BEACON": (0, 0, 16.6)}
HOMES = {  # lot: (house, roof, worn, district)
    1: ("TALL", "RED", "BF", "farm"), 3: ("ROUND", "OX", "F", "farm"), 4: ("HALL", "RED", "BS", "rich"), 6: ("TALL", "OX", "LF", "weavers"), 8: ("COTTAGE", None, "L", "farm"), 9: ("TALL", "RED", "S", "guard"),
    10: ("GREAT", "OX", "SFK", "brewers"), 11: ("HALL", "OX", "SF", "rich"), 12: ("GREAT", "OX", "SL", "smiths"), 13: ("COTTAGE", None, "", "farm"), 14: ("ROUND", "RED", "L", "smiths"), 16: ("CATSLIDE", "RED", "PS", "rich"),
    17: ("HALL", "RED", "LSF", "brewers"), 19: ("GREAT", "THATCH", "LK", "farm"), 20: ("TALL", "RED", "BS", "weavers"), 21: ("CATSLIDE", "MOSS", "SL", "farm"), 22: ("TALL", "OX", "L", "brewers"), 26: ("ROUND", "RED", "F", "rich"),
    27: ("SMITHY", "OX", "F", "smiths"), 28: ("CATSLIDE", "RED", "P", "brewers"), 29: ("CATSLIDE", "THATCH", "PL", "farm"), 30: ("COTTAGE", None, "L", "brewers"), 31: ("HALL", "RED", "B", "rich"), 32: ("TALL", "THATCH", "S", "smiths"),
    34: ("CATSLIDE", "RED", "F", "guard"), 35: ("CATSLIDE", "MOSS", "S", "poor"), 37: ("STABLE", None, "", "farm"), 38: ("TALL", "RED", "F", "farm"), 39: ("BEACON", None, "", "guard"), 41: ("CATSLIDE", "THATCH", "PS", "smiths"),
    42: ("JETTY", None, "L", "weavers"), 43: ("ROUND", "OX", "", "poor"), 44: ("CATSLIDE", "RED", "PS", "rich"), 45: ("HALL", "OX", "BSL", "weavers"), 47: ("CATSLIDE", "THATCH", "L", "poor"), 48: ("CATSLIDE", "THATCH", "P", "farm"),
    49: ("COTTAGE", None, "L", "smiths"), 50: ("CATSLIDE", "RED", "SF", "weavers"), 51: ("TALL", "RED", "L", "smiths"), 52: ("GUARD_HALL", "RED", "F", "guard"), 53: ("TALL", "OX", "BS", "rich"), 54: ("ROUND", "RED", "LS", "farm"),
    55: ("CATSLIDE", "MOSS", "PL", "smiths"), 56: ("TALL", "THATCH", "S", "farm"), 57: ("TALL", "RED", "BL", "weavers"),
}
DISTRICT = {  # what stands about a house: by the door, along the side, behind
    "farm": (("PLANTER", "CASKS"), "SPIKE_FENCE", ("PLOT", "LOG_PILE", "WASHING")), "rich": (("PLANTER", "PLANTER"), "LOT_WALL", ("FLOWERBED", "BENCH", "TREE")), "weavers": (("PLANTER", "VAT_GOLD"), "LOT_WALL", ("WASHING", "VAT_RED", "VAT_GREEN")),
    "brewers": (("CASKS", "PLANTER"), "LOT_WALL", ("CASKS", "GOODS", "PLOT")), "smiths": (("CASKS", "GOODS"), "SPIKE_FENCE", ("LOG_PILE", "GOODS", "CASKS")), "guard": (("CASKS", "DUMMY_POST"), "SPIKE_FENCE", ("TARGET", "WEAPON_RACK", "GOODS")),
    "poor": (("CASKS", "WASHING"), "SPIKE_FENCE", ("PLOT", "WASHING", "LOG_PILE")),
}


def town_parts(kit):
    """Kiln, casks, logs and the market stall's frame."""
    s = House()  # malt or grain kiln, 60 high, with a cowl that turns to the wind
    lathe(s, (0, 0, 0), [(9.6, -4), (9.2, 2), (8.4, 2.2), (7.6, 26)], lambda i, k: shade(STONE, (0.86, 0.95)[k % 2] if i < 2 else (1.04, 1.12)[k % 2]), 10)
    s.cylinder((0, 24.6, 0), 8.6, 1.6, DARK, 10)
    s.add(cone(Shape(), [(9.4, 26), (7, 32), (4.6, 41), (2.4, 51)], ROOFS["OX"], 10))
    kit.mesh("WH_KILN", s)
    s = lathe(Shape(), (0, 0, 0), [(2.6, 0), (2.8, 1), (2.2, 5), (0.5, 9)], lambda i, k: shade(PLASTER, (0.96, 0.88)[k % 2]), 8).box((0, 3, 2.6), (2.6, 3.6, 1.2), 0x2C231C).beam((0, 5, -1.6), (0, 6, -8), 0.6, HOT)
    kit.mesh("WH_KILN_COWL", s.hull([(x, y, z) for x in (-0.2, 0.2) for y, z in ((7.8, -8), (4.2, -8), (5.6, -5))], HOT), solid=False, anim="Spin", effect="Steam", emit=(0, 4, 3))
    kit.fit("WH_KILN", "WH_KILN_COWL", (0, 50.4, 0))
    kit.mesh("WH_CASKS", barrel(barrel(Shape(), -1.6, -0.3, 0), 1.5, -0.3, 0.7))
    s = Shape()  # stall frame: four raked posts with horned tips
    for x in (-1, 1):
        for z, h in ((3.8, 8.6), (-4.6, 11.6)):
            s.box((x * 7, h / 2, z), (1.0, h, 1.0), DARK, top=0.9).box((x * 7, 0.2, z), (1.9, 1.6, 1.9), STONE, top=0.85)
            s.hull([(x * 7 + a, h, z + b) for a in (-0.45, 0.45) for b in (-0.45, 0.45)] + [(x * 8.2, h + 2.2, z)], HOT)
        s.box((x * 7, 7.4, -0.4), (0.8, 0.8, 9), DARK).beam((x * 7, 4.6, -4.4), (x * 7, 7.2, -1.4), 0.7, DARK)
    s.box((0, 11, -4.6), (15, 0.9, 0.9), DARK).box((0, 0.1, -0.4), (13, 0.8, 8), shade(DARK, 1.7))
    kit.mesh("WH_STALL", s)
    kit.mesh("WH_MAP_TABLE", Shape().box((0, 3.4, 0), (10.4, 0.7, 3.8), shade(DARK, 2.0)).box((-4, 1.4, 0), (1.2, 3.6, 3), DARK).box((4, 1.4, 0), (1.2, 3.6, 3), DARK).box((0, 1.4, 0), (7, 0.7, 0.7), DARK))
    slots(kit, "WH_MAP_TABLE", "WIDE", [("MAP_1", (-3, 3.75, 0)), ("MAP_2", (0.6, 3.75, 0))])
    slots(kit, "WH_MAP_TABLE", "SMALL", [("TOOL_1", (3.4, 3.75, 0.5))])
    kit.show("WH_MAP_TABLE", "CUSTOMER_1", (0, 0, 4), (3, 6, 3), yaw=180, kind="stand")
    for slot, stand in (("MAP_1", "MAP"), ("MAP_2", "MAP"), ("TOOL_1", "RING")):
        kit.fit("WH_MAP_TABLE", f"WH_STAND_IN_{stand}", kit.meshes["WH_MAP_TABLE"]["slots"][slot]["at"])
        kit.fitted["WH_MAP_TABLE"][-1] += (slot,)


def market_stall(kit, angle, cloth_, goods, back="SHELVES", extra=()):
    """A stall by the square, facing it, as near this compass angle as there is room. It is a frame; its awning, counter, shelves
    and goods are pieces of their own."""
    host = len(kit.placements)
    for turned, far in ((k // 2 * (4 if k % 2 else -4), far) for k in range(1, 30) for far in (64, 70, 77)):
        a = math.radians(angle + turned)
        if kit.put("WH_STALL", math.sin(a) * far, math.cos(a) * far, angle + turned + 180):
            break
    else:
        return print("STALL left out", angle)
    for piece, at, turned in ((f"AWNING_SMALL_{cloth_}", (0, 11.2, -1.6), 0), ("COUNTER", (0, 0.2, 2.6), 0), (back, (0, 0.2, -3.6), 0), ("TILL", (-5, 4.7, 2.4), 0), *extra):
        kit.wear(host, f"WH_{piece}", at, turned, goods=goods)


def raise_home(kit, k, house, roof_, worn, district):
    lot = kit.plan[k]
    if house == "GUARD_HALL":
        house = "HALL"
    push = {"TALL": -1.4, "CATSLIDE": 1.4, "ROUND": -0.6, "HALL": -3.4, "GREAT": -3, "COTTAGE": 0, "JETTY": -1, "STABLE": 0, "SMITHY": 0, "BEACON": 0}[house]
    host = kit.on_lot(k, f"WH_{house}", push)
    if roof_:
        kit.wear(host, f"WH_{house}_ROOF_{roof_}")
    for w in worn:
        piece, at, yaw, scale = WORN[house][w]
        part = kit.wear(host, f"WH_{piece}", at, yaw, scale)
        if piece == "BANNER_POLE":
            kit.wear(part, "WH_BANNER_HOT", (0, 0.5, 4.3), 0, 0.72)
    if house in DOORSTEP:
        kit.wear(host, "WH_PATH", DOORSTEP[house])
    if district == "brewers" and house == "GREAT":
        shop_sign(kit, host, "MUG", (-10, 17, 15.4))
    door, side, back = DISTRICT[district]
    wide, deep, home = lot["wide"] / 2, lot["deep"] / 2, kit.homes[-1]
    out, mid = deep - push, -push
    items = [(f"WH_{door[0]}", 1.6 + k % 3 * 0.6, out - 2.4, 0), (f"WH_{door[1]}", -wide + 3.4, out - 3.2, 20 * k)]
    items += [(f"WH_{side}", e * (wide + 0.6), mid + z, 90) for e in (-1, 1) for z in (-deep + 5, -deep + 17)]
    items += [(f"WH_{back[(k + j) % 3]}", x, mid - deep - 7, 0) for j, x in enumerate((-8, 9))] + [(f"WH_{side}", x, mid - deep - 14, 0) for x in (-6.2, 6.2)]
    return home, items


def yards(kit):
    """The lots without a house: statue, training yard, well garden, paddock, bell tower and graves, drying yard."""
    def lot(k):
        q = kit.plan[k]
        return ("", q["x"] - kit.x, q["z"] - kit.z, q["yaw"])
    kit.beside(lot(0), [("WH_STATUE_PLINTH", 0, 0, 180)])
    kit.beside(lot(18), [("WH_DUMMY_POST", x, -8 + abs(x) * 0.3, 0) for x in (-14, -5, 5, 14)] + [("WH_TARGET", x, -17, 0) for x in (-9, 9)] + [("WH_WEAPON_RACK", -18, 4, 90), ("WH_WEAPON_RACK", -18, -4, 90), ("WH_ARMOUR_STAND", 18, 3, -90), ("WH_ARMOUR_STAND", 18, -3, -90), ("WH_CHEST", 17, 10, -90), ("WH_NOTICE_BOARD", -11, 15, 0)]
               + [("WH_SPIKE_FENCE", x, -21, 0) for x in (-18, -6, 6, 18)] + [("WH_SPIKE_FENCE", e * 22.6, z, 90) for e in (-1, 1) for z in (-14, -2, 10)])
    kit.beside(lot(23), [("WH_WELL", 0, 0, 30), ("WH_TREE", -10, -9, 0), ("WH_BENCH", 10, -4, -90), ("WH_BENCH", -10, 6, 90), ("WH_FLOWERBED", 8, -12, 0), ("WH_PLANTER", 8, 8, 0), ("WH_PLANTER", -4, 11, 0)] + [("WH_LOT_WALL", x, -16, 0) for x in (-6.2, 6.2)])
    kit.on_lot(36, "WH_STABLE", -8)
    kit.beside(lot(36), [("WH_CART", 14, 11, 80), ("WH_CASKS", -18, 6, 0)] + [("WH_SPIKE_FENCE", e * 21, z, 90) for e in (-1, 1) for z in (-10, 2, 14)] + [("WH_SPIKE_FENCE", x, 19, 0) for x in (-15, 15)])
    kit.on_lot(40, "WH_BELLTOWER", -5, -6)
    kit.beside(lot(40), [("WH_GRAVES", 14, -10, 0), ("WH_GRAVES", 14, 2, 0), ("WH_BENCH", 12, 14, 180), ("WH_PLANTER", -6, 12, 0)] + [("WH_LOT_WALL", e * 22.5, z, 90) for e in (-1, 1) for z in (-12, 0, 12)] + [("WH_LOT_WALL", x, -19, 0) for x in (-16, -4, 8)])
    _, x, z, yaw = lot(46)  # its legs reach down 6 studs, so it stands on a slope
    p = turn((0, 0, -8), yaw)
    kit.feet["WH_DRYING_FRAME"] = (-14, -5, 14, 5)
    kit.taken.append(("WH_DRYING_FRAME", kit.foot("WH_DRYING_FRAME", x + p[0], z + p[2], yaw)))
    kit.place("WH_DRYING_FRAME", kit.x + x + p[0], kit.z + z + p[2], yaw, sink=0.8)
    kit.beside(lot(46), [("WH_VAT_GOLD", -11, 5, 0), ("WH_VAT_RED", -3, 7, 0), ("WH_VAT_GREEN", 5, 5, 0), ("WH_GOODS", 13, 6, 30)] + [("WH_SPIKE_FENCE", x, -17, 0) for x in (-12, 0, 12)])


def gates(kit):
    for road, run in (("HU", 372), ("HK", 392), ("JH", 372), ("HG", 392), ("HV", 384)):
        pts, half = kit.roads[road]
        x, z, yaw = kit.spot(road, run, 1, -half)
        host = len(kit.placements)
        kit.place("WH_GATE", kit.x + x, kit.z + z, yaw + 90)
        kit.wear(host, "WH_GATE_PORTCULLIS", (0, 21.4, 0))
        kit.taken.append(("WH_GATE", kit.foot("WH_GATE", x, z, yaw + 90)))


def dress_streets(kit):
    count = {}
    for k, (x, z, yaw) in enumerate(kit.verge(27, 5, 60, 372)):
        mesh = ("WH_STREET_LAMP", "WH_PLANTER", "WH_STREET_LAMP", "WH_CASKS", "WH_STREET_LAMP", "WH_BENCH", "WH_STREET_LAMP", "WH_LOT_WALL")[k % 8]
        count[mesh] = count.get(mesh, 0) + kit.put(mesh, x, z, yaw, grow=0.2)
    trees = []
    for x, z, yaw in kit.verge(31, 10.5, 84, 372):
        if len(trees) < 7 and all(math.hypot(x - q[0], z - q[1]) > 95 for q in trees) and kit.put("WH_TREE", x, z, 77 * len(trees), grow=4):
            trees.append((x, z))
    print("STREETS", count, "TREES", len(trees))


def meshes(kit):
    parts(kit)
    shop_meshes(kit)
    house_meshes(kit)
    town_parts(kit)
    for name, build, lamp in (("WH_COTTAGE", cottage, (5.6, 7.7, 12)), ("WH_JETTY", jetty, (4, 7, 13)), ("WH_INN", inn, (-4, 8, 25)), ("WH_STABLE", stable, None),
                              ("WH_GUILD", guild, (0, 10, 25)), ("WH_WAYTOWER", waytower, (0, 91, 20))):
        dress(kit, name, build(), lamp)
    furniture(kit)


def main():
    kit = Town("town_wayhaven", "Wayhaven")
    meshes(kit)
    kit.place("WH_SQUARE", kit.x, kit.z)
    kit.build("WH_WAYTOWER", 12, 86, 188, 19)
    kit.build("WH_GUILD", -9, -92, 5, 20)
    kit.build("WH_INN", 84, 46, -118, 20)
    kit.beside(kit.homes[-1], [("WH_TABLE", 5, 27, 10), ("WH_TABLE", 17, 26, -20), ("WH_GOODS", 28, 6, 30), ("WH_CART", -30, 6, 25)])
    kit.build("WH_JETTY", 76, -80, -44, 11)
    kit.build("WH_JETTY", -90, -40, 66, 11)
    kit.build("WH_STABLE", 134, 22, -160, 10)
    for mesh, road, run, side, front in (
            ("WH_COTTAGE", "HK", 142, 1, 10), ("WH_COTTAGE", "HK", 144, -1, 10), ("WH_JETTY", "HK", 171, -1, 11),
            ("WH_COTTAGE", "JH", 98, -1, 10), ("WH_JETTY", "JH", 130, -1, 11), ("WH_COTTAGE", "JH", 164, -1, 10),
            ("WH_COTTAGE", "HU", 140, 1, 10), ("WH_COTTAGE", "HG", 160, 1, 10), ("WH_STABLE", "HV", 150, 1, 10)):
        kit.along(mesh, road, run, side, front, 10)
    middle = kit.homes[:]
    kit.plan = prop_tools.lots("wayhaven")
    for k, (kind, roof_, cloth_) in SHOP_ROW.items():
        open_shop(kit, k, kind, roof_, cloth_)
    about = [raise_home(kit, k, *home) for k, home in HOMES.items()]
    gates(kit)
    yards(kit)
    kit.put("WH_NOTICE_BOARD", -52, 44, 130)
    kit.put("WH_WELL", -21, 58, 40)
    food, pots_ = {"WIDE": "LOAF", "SMALL": "FRUIT", "TALL": "JAR"}, {"WIDE": "CLOTH", "SMALL": "JAR"}
    market_stall(kit, 30, "GOLD", food, "BIN", (("SCALES", (5, 4.7, 2.4), 0),))
    market_stall(kit, 60, "DARK", pots_)
    market_stall(kit, -22, "GOLD", food, "SHELVES", (("BIN", (0, 0.2, 6.6), 0),))
    kit.put("WH_SIGNPOST", 46, 6, 0)
    kit.ring(("WH_WALL", "WH_FLOWERBED", "WH_WALL", "WH_BENCH"), 57, 5, 95)
    for mesh, x, z, yaw in middle:  # beds in front, fenced plots behind
        if mesh in ("WH_COTTAGE", "WH_JETTY"):
            wide = 17 if mesh == "WH_COTTAGE" else 13
            kit.beside((mesh, x, z, yaw), [("WH_FLOWERBED", 5.6, 13.6, 0)][: wide == 17] + [("WH_PLOT", 0, -24, 90 * (wide == 13))]
                       + [("WH_FENCE", e * wide, q, 90) for e in (-1, 1) for q in (-17, -29)] + [("WH_FENCE", e, -35, 0) for e in (-6.2, 6.2)])
    for x, z, yaw in ((62, 72, 60), (-38, -84, -20), (150, 44, 10)):
        kit.put("WH_GOODS", x, z, yaw)
    kit.put("WH_CART", 112, 18, 30)
    lines = sum(any(kit.put("WH_WASHING", x + 26 * math.cos(math.radians(yaw)) * e, z - 26 * math.sin(math.radians(yaw)) * e, yaw + 90) for e in (1, -1)) for mesh, x, z, yaw in middle[::2] if mesh in ("WH_COTTAGE", "WH_JETTY"))
    for home, items in about:
        kit.beside(home, items)
    dress_streets(kit)
    print("LOTS", len(SHOP_ROW), len(HOMES), "WASHING", lines, "SLOTS", sum(1 for p in kit.placements if "slot" in p))
    kit.look("approach_west", (-300, 65, 6), (0, 20, 45))
    kit.look("approach_east", (260, -114, 6), (0, 20, 45))
    kit.look("square_north", (10, 50, 6), (-10, -100, 22))
    kit.look("square_south", (-20, -48, 6), (24, 100, 40))
    kit.look("above", (150, 210, 180), (0, 0, 0))
    kit.look("town", (330, 330, 520), (-60, -30, 0))
    kit.look("town_west", (-420, 260, 420), (-40, -20, 0))
    for name, k, side, dist, eye, aim in (("shop_row", 5, 30, 40, 6, 14), ("shop_close", 5, 5, 17, 6, 5), ("brewers", 10, 30, 60, 8, 18), ("smiths", 27, 18, 40, 7, 10), ("yard", 18, 26, 34, 8, 4), ("bells", 40, 30, 60, 8, 30), ("weavers", 46, 26, 44, 7, 12)):
        q = kit.plan[k]
        p, a = turn((side, 0, dist), q["yaw"]), (q["x"] - kit.x, q["z"] - kit.z)
        kit.look(name, (a[0] + p[0], a[1] + p[2], eye), (*a, aim + kit.height(*a) - kit.y))
    x, z, _ = kit.spot("HU", 440, 1, -8)
    kit.look("gate", (x, z, 6), (kit.roads["HU"][0][30][0], kit.roads["HU"][0][30][1], 24 + kit.height(x, z) - kit.y))
    kit.look("guild", (-30, -52, 6), (-9, -104, 20))
    kit.look("street", (-150, 58, 6), (-60, 60, 10))
    kit.look("inn", (40, 28, 6), (88, 48, 14))
    kit.finish()


if __name__ == "__main__":
    main()
