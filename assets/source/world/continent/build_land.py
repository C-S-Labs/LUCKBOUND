"""Model the continent's visible land as flat-shaded mesh tiles, one biome at a time.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/continent/build_land.py -- --biome Frostveil
    ... -- --biome Frostveil --render        (review pictures too)
    ... -- --tiles 7,3 8,3 --render --no-export      (x,z as in the tile names, 0 to 15)

    ... -- --all                             (every tile, one .blend)

Reads the survey beside this file and in ../entrances, and each biome's shape and colours from biomes/<biome>.py. Writes
<biome>_land.blend here, one FBX per tile in assets/export/world/land/ with report.json, and each tile's plain mesh in
tools/studio/world/land/ (not committed) for the Studio preview. Nothing is uploaded. Design: docs/world/OPEN_WORLD.md, "The continent".

1 Blender unit is 1 stud. Blender X, Y, Z are Roblox X, -Z, Y. Every function below works in Roblox axes.

A tile covers 1,024 studs. Its border points depend only on the world position, so any two tiles meet exactly, whichever
biome or session made them. Inside, points go where the shape needs them, up to MAX_TRIS.
"""
import argparse, copy, importlib, json, math, pathlib, sys, time
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "tools"), str(HERE)]
sys.dont_write_bytecode = True
import castle_hill  # noqa: E402
import grounds  # noqa: E402
import street_level  # noqa: E402
from build_world import freedom  # noqa: E402  the ground that must keep its surveyed height
from land_tools import Faces, Spot, noise, ramp, rgb  # noqa: E402

SCALE, GRID, CELL, HALF = 16, 513, 32, 8192
TILE, FINE, EDGE = 1024, 8, 16
STREET_ERR = 0.16  # studs the land may stray from a street's level
MAX_TRIS = 9000  # the project cap is 10,000 with the skirt
SKIRT = 30       # border walls going down, so no gap shows if Roblox simplifies two tiles differently
SERVES = 14  # studs from a street's edge to a house it still leads to
HILL_TOWNS = {"Bellmeadow": 330, "Cinder Quay": 390, "Saffron Wells": 390, "Tideharbor": 330}  # how far the hilltop reaches
LEDGE, BANK = 6, 0.7  # level ground kept round a building's walls, and how far soil is banked against them
YARDS = {"Bellmeadow": 0x5C7458, "Reedwick": 0x4C5F45, "Tideharbor": 0x6C8257, "Highwatch": 0x68715A}  # the trodden ground between a town's houses, duller than open country
WETLAND = {"Reedwick"}  # stands on stilts over a marsh: its boardwalks are its paths, and no house gets a level plot
DROP = -24       # faces wholly below this are left to the sea floor

BIOMES = ["Verdant Valley", "Ethereal Scape", "Frostveil", "Stormreach", "Emberfall", "Sunscar", "Azure Coast", "Hollowfen"]
SEABED = 0xC9BE94
LAND = [importlib.import_module(f"biomes.{name.lower().replace(' ', '_')}") for name in BIOMES]


# ---------------------------------------------------------------- survey
def straighten(p, most=1.2):
    """The same line with fewer points."""
    if len(p) < 3:
        return p
    d = p[-1] - p[0]
    off = np.abs((p[:, 0] - p[0, 0]) * d[1] - (p[:, 1] - p[0, 1]) * d[0]) / max(np.hypot(*d), 1e-6)
    k = int(np.argmax(off))
    return np.concatenate([straighten(p[:k + 1], most)[:-1], straighten(p[k:], most)]) if off[k] > most and 0 < k < len(p) - 1 else p[[0, -1]]


def blur(grid, cells):
    """Gaussian blur of a survey grid; cells is the spread."""
    n = math.ceil(cells * 3)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / cells) ** 2)
    out = np.pad(grid, n, mode="edge")
    out = np.apply_along_axis(np.convolve, 0, out, k / k.sum(), "valid")
    return np.apply_along_axis(np.convolve, 1, out, k / k.sum(), "valid")


class Survey:
    def __init__(self):
        self.h = grounds.load()
        surface = np.load(HERE / "surface.npz", allow_pickle=False)
        biome = surface["biome"][::-1].copy()
        self.places = json.loads((HERE / "places.json").read_text(encoding="utf-8"))
        sites = json.loads((HERE.parent / "entrances/sites.json").read_text(encoding="utf-8"))
        self.free = np.minimum(freedom(self.places, sites["paths"])[::-1] / 255, 1 - grounds.hold())
        # A town or landmark near a border stands on its own biome's ground, not half on its neighbour's.
        at = np.arange(GRID) * CELL - HALF
        for place, reach in [(p, 280) for p in self.places["towns"]] + [(p, 180) for p in self.places["landmarks"]]:
            biome[np.hypot(at[None, :] - place["x"] * SCALE, at[:, None] + place["y"] * SCALE) < reach] = BIOMES.index(place["region"])
        self.biome = biome
        # Soft biome weights: the ground shape changes gradually across a border instead of stepping.
        hot = np.stack([(biome == k).astype(np.float64) for k in range(8)])
        pad = np.pad(hot, ((0, 0), (2, 2), (2, 2)), mode="edge")
        self.weight = sum(pad[:, 2 + a:2 + a + GRID, 2 + b:2 + b + GRID] for a in range(-2, 3) for b in range(-2, 3)) / 25
        segs = []
        for road in self.places["roads"].values():
            pts = road["points"]
            for p, q in zip(pts, pts[1:]):
                if p[3] == 0 or q[3] == 0:
                    segs.append([p[0] * SCALE, -p[1] * SCALE, p[2] * SCALE, q[0] * SCALE, -q[1] * SCALE, q[2] * SCALE, road["width"] / 2])
        self.segs = np.array(segs)
        self.old_roads = len(segs)  # the surveyed ones come first
        self.widen(at)
        # calm: the survey without bumps smaller than about 200 studs. easy: 1 where that is gentle, 0 where it is steep.
        self.calm = blur(self.h, 3)
        self.eased = blur(self.h, 1)  # close to the survey, only its sharp corners gone: what towns are laid out on
        gz, gx = np.gradient(self.calm, CELL)
        self.easy = blur(1 - ramp((np.hypot(gx, gz) - 0.28) / 0.3), 1.5) * ramp((self.calm - 8) / 30)
        for biome in LAND:  # places whose own shape must never be ironed out: X, Z, radius
            for x, z, r in getattr(biome, "WILD", ()):
                self.easy *= ramp((np.hypot(at[None, :] - x, at[:, None] - z) - r) / 250)
        plots = HERE / "plots.json"  # made by props/plots.py
        self.plots = json.loads(plots.read_text(encoding="utf-8")) if plots.exists() else []
        towns = HERE / "towns.json"  # made by props/town_plan.py
        self.towns = json.loads(towns.read_text(encoding="utf-8")) if towns.exists() else []
        # A town with a plan of its own (<town>.json) is built from that: the plots of the houses before it are void. Wayhaven has its own files.
        self.plans = {}
        for t in self.places["towns"]:
            plan = HERE / f"{t['name'].lower().replace(' ', '_')}.json"
            if t["name"] != "Wayhaven" and plan.exists():
                self.plans[t["name"]] = json.loads(plan.read_text(encoding="utf-8"))
        void = {f"town_{name.lower().replace(' ', '_')}" for name in self.plans}
        self.before = copy.copy(self)  # the land with no plan of its own for any town: what lies outside the towns
        self.before.plans, self.before.ways = {}, {}
        self.before.town = self.before.streets(at)
        self.outline = {name: outline(plan) for name, plan in self.plans.items()}
        self.plots = [p for p in self.plots if p["set"] not in void or self.outside(np.array([p["x"]]), np.array([p["z"]]))[0] > 60]
        self.ways = {}  # the paving of those towns, once a tile near one asks for it
        self.town = self.streets(at)
        rows = HERE / "wayhaven.json"  # made by tools/build_world_plan.py
        self.houses = json.loads(rows.read_text(encoding="utf-8"))["rows"] if rows.exists() else []
        self.lots = np.array([r["at"] for r in self.houses]) if self.houses else np.zeros((0, 2))
        self.even = None  # made by even_city() when a tile needs it
        self.city_level = None  # the level of every street of Wayhaven, once asked for

    def outside(self, x, z):
        """Studs from each point to the outline of the nearest town with a plan; less than 0 inside it."""
        off = np.full(x.shape, 1e9)
        for way, reach in self.outline.values():
            for part in np.array_split(np.arange(len(x)), len(x) // 20000 + 1):
                off[part] = np.minimum(off[part], (np.stack([x[part], z[part]], -1) @ way.T - reach).max(-1))
        return off

    def widen(self, at):
        """Four towns were surveyed on narrow ridges with no room to grow. Their hilltop is broadened: it falls gently from the
        road, then ends in cliffs. The middle, the roads and everything beyond stay as surveyed."""
        for t in self.places["towns"]:
            if t["name"] not in HILL_TOWNS:
                continue
            x, z = t["x"] * SCALE, -t["y"] * SCALE
            i, j = np.nonzero(np.abs(at - x) < 560)[0], np.nonzero(np.abs(at - z) < 560)[0]
            gx, gz = np.meshgrid(at[i], at[j])
            far, top = np.hypot(gx - x, gz - z), np.full(gx.shape, -1e9)
            for ax, az, ay, bx, bz, by, half in self.segs:
                if min(math.hypot(ax - x, az - z), math.hypot(bx - x, bz - z)) > 480:
                    continue
                dx, dz = bx - ax, bz - az
                k = np.clip(((gx - ax) * dx + (gz - az) * dz) / max(dx * dx + dz * dz, 1e-6), 0, 1)
                past = np.maximum(np.hypot(gx - ax - k * dx, gz - az - k * dz) - half - 10, 0)
                top = np.maximum(top, ay + k * (by - ay) - 0.2 * past)
            cells = np.ix_(j, i)
            old = self.h[cells]
            much = ramp((far - 70) / 50) * (1 - ramp((far - HILL_TOWNS[t["name"]] - 40 * noise(gx, gz, 170, 107.0)) / 80)) * ramp((old - 10) / 14)
            self.h[cells] = old + (top - old) * much

    def lead_somewhere(self, plan, ways):
        """The streets were drawn for the town before this plan. Every end that reaches no house, road or other street is cut back to where one does."""
        lots = plan["lots"] + plan["landmark"]
        fine = []
        for pts, half in ways:
            run = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
            u = np.linspace(0, run[-1], max(2, round(run[-1] / 6) + 1))
            fine.append([np.stack([np.interp(u, run, pts[:, k]) for k in (0, 1)], -1), half])

        def served(k, p):
            for r in lots:
                a, d = math.radians(r["yaw"]), p - r["at"]
                u, v = d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)
                if math.hypot(max(abs(u) - r["wide"] / 2, 0), max(abs(v) - r["deep"] / 2, 0)) < fine[k][1] + SERVES:
                    return True
            if self.road(p[:1], p[1:])[0][0] < 6:
                return True
            return any(len(q) and np.hypot(*(q - p).T).min() < half + 4 for j, (q, half) in enumerate(fine) if j != k)
        cut = True
        while cut:
            cut = False
            for k in range(len(fine)):
                for side in (1, -1):
                    pts, n = fine[k][0][::side], 0
                    while n < len(pts) and not served(k, pts[n]):
                        n += 1
                    if n:
                        fine[k][0], cut = pts[n:][::side], True
        return [(pts, half) for pts, half in fine if len(pts) > 2]

    def streets(self, at):
        """Add every town street to the roads, and return how much each survey cell belongs to a town's built-up part."""
        mask, extra = np.zeros((GRID, GRID)), []
        for t in self.towns:
            marks = [(q["x"], q["z"]) for q in t["lots"]]
            ways = []
            for street in t["streets"]:
                marks += [tuple(p) for p in np.array(street["points"], float)[::2]]
                ways += [(straighten(pts), street["half"]) for pts in self.clear(t["name"], np.array(street["points"], float).reshape(-1, 2), street["half"])]
            for pts, half in self.lead_somewhere(self.plans[t["name"]], ways) if t["name"] in self.plans else ways:
                x, z = pts.T
                past, road = self.road(x, z)
                # On the hill's own easy line, and at the road's height where it joins one.
                y = road + (self.bilinear(self.eased, x, z) - road) * ramp(past / 60)
                extra += [[x[k], z[k], y[k], x[k + 1], z[k + 1], y[k + 1], half] for k in range(len(x) - 1)]
            if not marks:
                continue
            m = np.array(marks)
            i, j = np.nonzero(np.abs(at - t["x"]) < 640)[0], np.nonzero(np.abs(at - t["z"]) < 640)[0]
            gx, gz = np.meshgrid(at[i], at[j])
            near = np.min(np.hypot(gx[..., None] - m[:, 0], gz[..., None] - m[:, 1]), -1)
            mask[np.ix_(j, i)] = np.maximum(mask[np.ix_(j, i)], (1 - ramp((near - 45) / 70)) * ramp((np.hypot(gx - t["x"], gz - t["z"]) - t["heart"] + 10) / 60))
        if extra:
            self.segs = np.concatenate([self.segs, extra])
        return mask

    def clear(self, name, line, half):
        """The stretches of a street that no building of the town's plan stands on."""
        if name not in self.plans:
            return [line]
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        t = np.linspace(0, run[-1], max(2, int(run[-1] / 4)))
        p = np.column_stack([np.interp(t, run, line[:, 0]), np.interp(t, run, line[:, 1])])
        free = np.ones(len(p), bool)
        for r in self.plans[name]["lots"] + self.plans[name]["landmark"]:
            free &= self.off_plot(dict(x=r["at"][0], z=r["at"][1], yaw=r["yaw"], half=(r["wide"] / 2, r["deep"] / 2)), *p.T) > half + 1
        ends = np.flatnonzero(np.diff(np.concatenate([[0], free, [0]])))
        return [p[a:b] for a, b in zip(ends[::2], ends[1::2]) if (b - a) * 4 > 60]

    def near_ways(self, x, z, more=0):
        """The Ways of every town these points are in or near (street_level.py), worked out the first time."""
        out = []
        for name, plan in self.plans.items():
            far = np.abs(np.array([r["at"] for r in plan["lots"]]) - plan["centre"][0]).max() + 100 + more
            u, v = plan["centre"][0]
            if x.max() < u - far or x.min() > u + far or z.max() < v - far or z.min() > v + far:
                continue
            if name not in self.ways:
                self.ways[name] = None  # the land it is worked out on has none
                self.ways[name] = street_level.Ways(plan, self.segs, self.old_roads, lambda a, b: shape(self, a, b), name in WETLAND)
            if self.ways[name]:
                out.append((name, self.ways[name]))
        return out

    def paved(self, x, z):
        """How far inside a town's paving each point is; less than 0 outside it."""
        deep = street_level.paved(np.stack([x, z], -1))
        for _, ways in self.near_ways(x, z):
            deep = np.maximum(deep, ways.inside(x, z))
        return deep

    def even_city(self, x, z, land):
        """Wayhaven's streets lie on one even slope: bumps smaller than a street are gone, so no paving humps up before a door."""
        lots, step, reach = self.lots, 12, 560
        if not len(lots) or x.max() < lots[:, 0].min() - 100 or x.min() > lots[:, 0].max() + 100 or z.max() < lots[:, 1].min() - 100 or z.min() > lots[:, 1].max() + 100:
            return land
        x0, z0 = lots.min(0) - reach / 2
        if self.even is None:
            gx, gz = np.meshgrid(np.arange(x0, lots[:, 0].max() + reach / 2, step), np.arange(z0, lots[:, 1].max() + reach / 2, step))
            near = np.sqrt(np.min((gx[..., None] - lots[:, 0]) ** 2 + (gz[..., None] - lots[:, 1]) ** 2, -1))
            self.even = blur(shape(self, gx, gz, city=False), 38 / step), 1 - ramp((near - 42) / 50)
        u, v = np.clip((x - x0) / step, 0, self.even[0].shape[1] - 1.001), np.clip((z - z0) / step, 0, self.even[0].shape[0] - 1.001)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        level, much = ((g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b for g in self.even)
        return land + (level - land) * much

    def street(self, x, z, land):
        """Wayhaven's streets, each flat from side to side (street_level.py), with the ground beside them brought to their level."""
        x0, z0, nx, nz = street_level.GRID
        if not self.houses or x.max() < x0 or z.max() < z0 or x.min() > x0 + nx or z.min() > z0 + nz:
            return land
        if self.city_level is None:
            self.city_level = street_level.Level(lambda u, v: shape(self, u, v, streets=False))
        level, much = self.city_level.at(x, z)
        return land + (level - land) * much

    def terraces(self, x, z, land):
        """Cut the ground back wherever it would stand higher than the floor of one of Wayhaven's houses, with a steep bank behind."""
        for r in self.houses:
            if "base" in r and x.min() - 40 < r["at"][0] < x.max() + 40 and z.min() - 40 < r["at"][1] < z.max() + 40:
                past = self.off_plot(dict(x=r["at"][0], z=r["at"][1], yaw=r["yaw"], half=(r["wide"] / 2, r["deep"] / 2)), x, z)
                a = math.radians(r["yaw"])
                front = np.clip(((x - r["at"][0]) * math.sin(a) + (z - r["at"][1]) * math.cos(a) - 2) / 4, 0, 1)  # 1 on the street and under the front rooms
                land = np.where(past < 30, np.minimum(land, r["base"] - 2.6 + 2.25 * front + np.maximum(past - 3, 0) * 0.9), land)
        return land

    def off_plot(self, p, x, z):
        """Distance past the edge of one building's footprint, 0 inside, with rounded corners."""
        a, dx, dz = math.radians(p["yaw"]), x - p["x"], z - p["z"]
        u, w = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
        return np.hypot(np.maximum(np.abs(u) - p["half"][0], 0), np.maximum(np.abs(w) - p["half"][1], 0))

    def near_plots(self, x, z, margin):
        plots = self.plots + [p for _, ways in self.near_ways(x, z, margin) for p in ways.plots]
        return [p for p in plots if x.min() - margin < p["x"] < x.max() + margin and z.min() - margin < p["z"] < z.max() + margin]

    def settle(self, x, z, land):
        """Lay the ground level under every building, bank it up a touch against the walls and slope it away into the hill."""
        total, pull, most = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
        for p in self.near_plots(x, z, 140):
            past = self.off_plot(p, x, z) + noise(x, z, 26, 97.0) * 2.5
            reach = min(max(10 + p["drop"] * 1.6, 14), 46)  # about a 25 degree bank, never a wall
            w = 1 - ramp((past - LEDGE) / reach)
            much = 1 / (1.0001 - w) - 1 / 1.0001  # where two plots meet, the nearer building wins
            total, pull, most = total + much, pull + much * (p["level"] + BANK * (1 - ramp(past / LEDGE))), np.maximum(most, w)
        return np.where(total > 0, land + (pull / np.maximum(total, 1e-9) - land) * most, land), most

    @staticmethod
    def cell(x, z):
        u = np.clip((x + HALF) / CELL, 0, GRID - 1.001)
        v = np.clip((z + HALF) / CELL, 0, GRID - 1.001)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        return i, j, u - i, v - j

    def bilinear(self, grid, x, z):
        i, j, a, b = self.cell(x, z)
        return (grid[..., j, i] * (1 - a) + grid[..., j, i + 1] * a) * (1 - b) + (grid[..., j + 1, i] * (1 - a) + grid[..., j + 1, i + 1] * a) * b

    def surveyed(self, x, z):
        """The two triangles per cell the entrance sites were surveyed on."""
        i, j, a, s = self.cell(x, z)
        b, h = 1 - s, self.h
        return (1 - np.maximum(a, b)) * h[j + 1, i] + np.minimum(a, b) * h[j, i + 1] + np.maximum(a - b, 0) * h[j + 1, i + 1] + np.maximum(b - a, 0) * h[j, i]

    def smooth(self, x, z):
        """Same heights at every survey point, curved between them, so the 32-stud grid never shows."""
        i, j, a, b = self.cell(x, z)

        def w(t):
            return (-t + 2 * t ** 2 - t ** 3) / 2, (2 - 5 * t ** 2 + 3 * t ** 3) / 2, (t + 4 * t ** 2 - 3 * t ** 3) / 2, (t ** 3 - t ** 2) / 2
        wa, wb, out = w(a), w(b), 0
        for m in range(4):
            jj = np.clip(j + m - 1, 0, GRID - 1)
            for n in range(4):
                out = out + self.h[jj, np.clip(i + n - 1, 0, GRID - 1)] * wa[n] * wb[m]
        return out

    def road(self, x, z):
        """Distance past the road edge (negative on the road), and the road's height there."""
        past, level = np.full(x.shape, 1e9), np.zeros(x.shape)
        s = self.segs
        near = (np.maximum(s[:, 0], s[:, 3]) > x.min() - 120) & (np.minimum(s[:, 0], s[:, 3]) < x.max() + 120) \
            & (np.maximum(s[:, 1], s[:, 4]) > z.min() - 120) & (np.minimum(s[:, 1], s[:, 4]) < z.max() + 120)
        for ax, az, ay, bx, bz, by, half in s[near]:
            dx, dz = bx - ax, bz - az
            t = np.clip(((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-6), 0, 1)
            d = np.hypot(x - ax - t * dx, z - az - t * dz) - half
            hit = d < past
            past = np.where(hit, d, past)
            level = np.where(hit, ay + t * (by - ay), level)
        return past, level


def outline(plan):
    """A town's outline, as how far its outermost walls and houses reach in every direction."""
    turn = np.linspace(0, 2 * math.pi, 180, endpoint=False)
    way = np.stack([np.cos(turn), np.sin(turn)], -1)
    corners = []
    for r in plan["lots"] + plan["walls"] + plan["gates"] + plan["landmark"]:
        a, w, d = math.radians(r["yaw"]), r["wide"] / 2, r["deep"] / 2
        corners += [(r["at"][0] + u * math.cos(a) + v * math.sin(a), r["at"][1] - u * math.sin(a) + v * math.cos(a)) for u in (-w, w) for v in (-d, d)]
    return way, (np.array(corners) @ way.T).max(0)


_survey = []


def paving(x, z):
    """How far inside a town's paving one point is; less than 0 outside it, never below -15. For what must not stand in people's way."""
    if not _survey:
        _survey.append(Survey())
    return float(_survey[0].paved(np.array([float(x)]), np.array([float(z)]))[0])


# ---------------------------------------------------------------- shape and colour: each biome's own file says how
def shape(s, x, z, city=True, streets=True):
    exact, base = s.surveyed(x, z), s.smooth(x, z)
    keep = np.clip(s.bilinear(s.free, x, z), 0, 1)
    free = keep * ramp((base - 6) / 34)
    d = 28
    gx, gz = (s.smooth(x + d, z) - s.smooth(x - d, z)) / (2 * d), (s.smooth(x, z + d) - s.smooth(x, z - d)) / (2 * d)
    slope = np.hypot(gx, gz)
    weight, h = s.bilinear(s.weight, x, z), np.zeros(x.shape)
    for k, biome in enumerate(LAND):
        here = weight[k] > 1e-6
        if here.any():
            h[here] += weight[k][here] * biome.relief(Spot(x[here], z[here], base[here], slope[here]))
    # Easy ground is for walking and fighting: its own bumps are ironed out and small relief is lowered. Anything tall
    # (a mesa, a standing stone, a wall) keeps its height, and so does all steep country.
    x0, z0 = s.bilinear(s.calm, x, z), s.bilinear(s.easy, x, z)
    lift = h - base
    size = np.abs(lift)
    lift = lift * (1 - z0 * (1 - (0.3 + 0.7 * ramp((size - 25) / 70))))
    ease = 16 * np.tanh((x0 - base) / 16)  # bumps go; a real hill or hollow of the survey stays
    h = base + ease * z0 + lift + z0 * (0.55 * noise(x, z, 34, 83.0) + 0.3 * noise(x, z, 17, 89.0))  # a slight roll underfoot
    land = np.where(base < 6, base, np.maximum(base + (h - base) * free, 4))
    land = exact + (land - exact) * keep
    land = land + (s.bilinear(s.eased, x, z) - land) * s.bilinear(s.town, x, z)  # a town's hill is an even one
    land, built = s.settle(x, z, land)
    past, level = s.road(x, z)
    land = level + (land - level) * ramp(past / (22 - 14 * built))
    for _, ways in s.near_ways(x, z):
        level, much = ways.at(x, z)
        land = land + (level - land) * much
    if s.plans:
        (start, end), off = street_level.APRON, s.outside(x, z)  # beyond a town the map stays as it was
        near = (off > start) & (off < 700)
        if near.any():
            land[near] += (shape(s.before, x[near], z[near], city=False) - land[near]) * ramp((off[near] - start) / (end - start))
    if not city:
        return land
    land = castle_hill.cut(x, z, s.even_city(x, z, land))
    return s.terraces(x, z, s.street(x, z, land)) if streets else land


# ---------------------------------------------------------------- tiles
def seam(along, fixed):
    """How far a tile border wanders at this point, so no straight line crosses the snow. Zero at the corners."""
    t = (along / TILE) % 1
    return noise(along, np.full_like(along, fixed * 1.7), 150, 31.0) * 70 * np.minimum(1, np.minimum(t, 1 - t) * 5)


def border(tx, tz):
    """Counter-clockwise ring in (x, -z)."""
    n = np.arange(0, TILE, EDGE, dtype=np.float64)
    x0, x1, z0, z1 = tx * TILE, (tx + 1) * TILE, tz * TILE, (tz + 1) * TILE
    ax, az = x0 + n, z0 + n
    bx, bz = x1 - n, z1 - n
    south = np.stack([ax, z1 + seam(ax, z1)], 1)
    east = np.stack([x1 + seam(bz, x1 + 0.5), bz], 1)
    north = np.stack([bx, z0 + seam(bx, z0)], 1)
    west = np.stack([x0 + seam(az, x0 + 0.5), az], 1)
    return np.concatenate([south, east, north, west])


def inside(p, ring, margin):
    """Points in the ring and at least margin from it."""
    x, z = p[:, 0], p[:, 1]
    a, b = ring, np.roll(ring, -1, 0)
    hit = np.zeros(len(p), bool)
    far = np.full(len(p), 1e9)
    for (ax, az), (bx, bz) in zip(a, b):
        cross = (az > z) != (bz > z)
        if az != bz:
            hit ^= cross & (x < (bx - ax) * (z - az) / (bz - az) + ax)
        far = np.minimum(far, np.hypot(x - ax, z - az))
    return hit & (far > margin)


def build_tile(s, tx, tz, close=2):
    ring = border(tx, tz)
    n = int(TILE / FINE) + 20
    gi, gj = np.meshgrid(np.arange(n) + int(tx * TILE / FINE) - 10, np.arange(n) + int(tz * TILE / FINE) - 10)
    fx, fz = gi.ravel() * float(FINE), gj.ravel() * float(FINE)
    fine = np.stack([fx + noise(fx + 3.3, fz + 1.1, 11, 41.0) * 5, fz + noise(fx + 7.7, fz + 5.5, 11, 43.0) * 5], 1)
    good = inside(fine, ring, 7)
    # Ground people walk on starts from smaller faces, so it never reads as a few huge plates.
    near = (gi.ravel() % close == 0) & ((gj + gi // close % 2).ravel() % 3 == 0) & (s.bilinear(s.easy, fx, fz) > 0.4)
    fine, start = fine[good], (near | ((gi.ravel() % 6 == 0) & (gj.ravel() % 6 == 0)))[good]
    # Points along both edges of every road, so its outline is clean.
    lines = []
    for ax, az, _, bx, bz, _, half in s.segs:
        if max(ax, bx) < tx * TILE - 90 or min(ax, bx) > (tx + 1) * TILE + 90 or max(az, bz) < tz * TILE - 90 or min(az, bz) > (tz + 1) * TILE + 90:
            continue
        run = math.hypot(bx - ax, bz - az)
        if run > 0.01:
            nx, nz = -(bz - az) / run, (bx - ax) / run
            for t in np.linspace(0, 1, max(1, math.ceil(run / 12)) + 1):
                lines += [(ax + (bx - ax) * t + nx * k, az + (bz - az) * t + nz * k) for k in (-half, half)]
    roads = len(lines)
    lines += [q for _, ways in s.near_ways(np.array([tx * TILE, (tx + 1) * TILE]), np.array([tz * TILE, (tz + 1) * TILE])) for q in ways.edges()]
    # Two rings round every building: the foot of the bank and the edge of the worn ground.
    for p in s.near_plots(np.array([tx * TILE, (tx + 1) * TILE]), np.array([tz * TILE, (tz + 1) * TILE]), 60):
        a = math.radians(p["yaw"])
        for out in (1.5, 8):
            w, d = p["half"][0] + out, p["half"][1] + out
            n = [max(2, round(2 * k / 11)) for k in (w, d)]
            edge = [(-w + 2 * w * k / n[0], e) for k in range(n[0]) for e in (-d, d)] + [(e, -d + 2 * d * k / n[1]) for k in range(n[1]) for e in (-w, w)]
            lines += [(p["x"] + u * math.cos(a) + v * math.sin(a), p["z"] - u * math.sin(a) + v * math.cos(a)) for u, v in edge]
    lines += [p for p in castle_hill.edges() if abs(p[0] / TILE - tx - 0.5) < 0.6 and abs(p[1] / TILE - tz - 0.5) < 0.6]
    chosen = [ring, fine[start]]
    if lines:
        lines = np.array(lines)
        good = inside(lines, ring, 5)
        lines, roads = lines[good], int(good[:roads].sum())
    if len(lines):
        # On a bend, one stretch's edge can fall inside the next stretch: only the outline of them all counts.
        past = s.road(lines[:, 0], lines[:, 1])[0]
        plot = np.arange(len(lines)) >= roads
        lines = lines[(np.abs(past) < 0.6) | (plot & (past > 8))]
        kept = []
        for p in lines:
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 81 for q in kept[-400:]):
                kept.append(p)
        steps = [q for _, ways in s.near_ways(ring[:, 0], ring[:, 1]) for q in ways.steps]
        if steps:  # a street and the floor of the house below it lie at two heights, close together
            steps = np.array(steps)
            steps = steps[inside(steps, ring, 5)]
            kept = [q for q in kept if not len(steps) or np.min(np.hypot(*(steps - q).T)) > 4.5] + list(steps)
        if kept:
            kept = np.array(kept)
            # Starting points too near a road edge would notch it.
            base = chosen[1]
            gap = np.min(np.hypot(base[:, None, 0] - kept[None, :, 0], base[:, None, 1] - kept[None, :, 1]), 1)
            chosen = [ring, kept, base[gap > 14]]
    pts = np.concatenate(chosen)
    target = shape(s, fine[:, 0], fine[:, 1])
    past, _ = s.road(fine[:, 0], fine[:, 1])
    ring_face = [list(range(len(ring)))]
    used = np.zeros(len(fine), bool)
    for step in range(24):
        y = shape(s, pts[:, 0], pts[:, 1])
        out = delaunay_2d_cdt([Vector((p[0], -p[1])) for p in pts], [], ring_face, 1, 1e-4)
        tri = np.array([f for f in out[2] if len(f) == 3])
        # The solver may reorder points: map its points back to ours.
        order = np.array([o[0] for o in out[3]])
        tri = order[tri]
        if len(tri) >= MAX_TRIS or step == 23:
            break
        tree = BVHTree.FromPolygons([(p[0], -p[1], v) for p, v in zip(pts, y)], tri.tolist(), all_triangles=True)
        err, face = np.zeros(len(fine)), np.full(len(fine), -1)
        for k in np.nonzero(~used)[0]:
            hit = tree.ray_cast(Vector((fine[k, 0], -fine[k, 1], 4000)), Vector((0, 0, -1)))
            if hit[0] is not None:
                err[k], face[k] = abs(hit[0].z - target[k]), hit[2]
        # Rock may stray further than ground people walk on. Nothing new goes on a road or under the sea.
        # Error is measured square to the face: measured straight down, cliffs would take every triangle.
        up = tree_normals(pts, y, tri)[face, 2]
        err *= up
        allow = np.where(up > 0.8, 1.1, 3.2)
        allow[s.paved(fine[:, 0], fine[:, 1]) > -1] = STREET_ERR  # paving lies on it: it has to be true
        score = np.where((face >= 0) & (past > 6) & (target > DROP) & (err > allow), err / allow, 0)
        ranked = np.argsort(-score)
        ranked = ranked[score[ranked] > 0]
        if not len(ranked):
            break
        _, first = np.unique(face[ranked], return_index=True)  # the worst point of each face
        room = max(1, (MAX_TRIS - len(tri)) // 2)
        add = ranked[np.sort(first)][:room]
        used[add] = True
        pts = np.concatenate([pts, fine[add]])
    y = shape(s, pts[:, 0], pts[:, 1])
    left = float(np.percentile(err[(target > 0)], 95)) if step else 0
    if left > 2.4 and close == 2:  # mostly cliffs: they need the triangles more than the ground does
        return build_tile(s, tx, tz, 3)
    return pts, y, tri, len(ring), left


def tree_normals(pts, y, tri):
    v = np.stack([pts[:, 0], -pts[:, 1], y], 1)
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def neighbours(tri):
    """Pairs of faces that share an edge."""
    edge = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1)
    face = np.tile(np.arange(len(tri)), 3)
    order = np.lexsort((edge[:, 1], edge[:, 0]))
    edge, face = edge[order], face[order]
    same = np.nonzero((edge[1:] == edge[:-1]).all(1))[0]
    return face[same], face[same + 1]


def tidy(col, a, b, fixed, least=6, near=0.1):
    """Clean the lines where two colours meet. A face mostly surrounded by another colour takes it, which removes teeth, and
    an area of fewer than `least` joined faces takes the colour beside it, which removes shards. Fixed faces (roads) stay."""
    n, col = len(col), col.copy()
    beside = [[] for _ in range(n)]
    for p, q in zip(a.tolist(), b.tolist()):
        beside[p].append(q)
        beside[q].append(p)

    def alike(p, q):
        return np.abs(col[p] - col[q]).max() < near

    for turn in range(6):
        for p in range(turn % 2, n, 2):
            if fixed[p]:
                continue
            other = [q for q in beside[p] if not fixed[q] and not alike(p, q)]
            if len(other) >= 2 and alike(other[0], other[1]):
                col[p] = col[other[0]]
    seen = np.zeros(n, bool)
    for p in range(n):
        if seen[p] or fixed[p]:
            continue
        area, edge, todo = [p], [], [p]
        seen[p] = True
        while todo:
            here = todo.pop()
            for q in beside[here]:
                if fixed[q]:
                    continue
                if not alike(here, q):
                    edge.append(q)
                elif not seen[q]:
                    seen[q] = True
                    area.append(q)
                    todo.append(q)
        if len(area) < least and edge:
            col[area] = col[max(edge, key=lambda q: sum(alike(q, r) for r in edge))]
    return col


def paint(s, pts, y, tri):
    n = tree_normals(pts, y, tri)
    # Steepness is shared with the faces around, so one odd facet does not turn to rock or snow alone.
    a, b = neighbours(tri)
    steep = n[:, 2].copy()
    for _ in range(2):
        total, count = steep * 2, np.full(len(tri), 2.0)
        np.add.at(total, a, steep[b])
        np.add.at(total, b, steep[a])
        np.add.at(count, a, 1)
        np.add.at(count, b, 1)
        steep = total / count
    x, z, h = pts[tri, 0].mean(1), pts[tri, 1].mean(1), y[tri].mean(1)
    i = np.clip(np.round((x + noise(x, z, 90, 1.3) * 110 + HALF) / CELL).astype(int), 0, GRID - 1)
    j = np.clip(np.round((z + noise(x, z, 90, 9.4) * 110 + HALF) / CELL).astype(int), 0, GRID - 1)
    kind, up, col = s.biome[j, i], steep, np.zeros((len(tri), 3))
    past, _ = s.road(x, z)
    town, dull, yard = np.zeros(len(x), bool), np.zeros(len(x)), np.zeros((len(x), 3))
    for name, ways in s.near_ways(x, z):
        deep, far = ways.inside(x, z), len(ways.deep) / 2
        out = np.hypot(x - ways.corner[0] - far, z - ways.corner[1] - far) / far
        here = out < 0.93
        if name in YARDS:
            dull, yard = np.where(here, 0.72 * ramp((0.95 - out) / 0.4), dull), np.where(here[:, None], rgb(YARDS[name]), yard)
        town |= here
        past = np.where(here, np.where(deep > 7, np.minimum(past, -1), 1), past if name in WETLAND else np.minimum(past, -deep))
        # In a town the paving is modelled (props/town_paving.py). Only the ground well under it has the road's colour, or a rim of sand shows beside it.
    for k, biome in enumerate(LAND):
        here = kind == k
        if not here.any():
            continue
        f = Faces(x[here], z[here], h[here], up[here])
        c = biome.paint(f)
        c[~f.rock & (f.h < 26 + noise(f.x, f.z, 50, 3.1) * 14)] = rgb(biome.BEACH)
        c[f.h < -14] = rgb(SEABED)
        c[past[here] < 0] = rgb(biome.ROAD)
        col[here] = c
    col = tidy(col, a, b, past < 0)
    # Ground worn by feet round every building, a mix of the road's colour and what grows there.
    for p in s.near_plots(x, z, 80):
        worn = (1 - ramp((s.off_plot(p, x, z) + noise(x, z, 18, 101.0) * 3 - 5) / 7)) * (past >= 0)
        soil = np.stack([rgb(LAND[k].ROAD) for k in range(8)])[kind]
        col = col + (soil - col) * (np.where(town, 0.25, 0.62) * worn)[:, None]
    col = col + (yard - col) * (dull * (past >= 0) * ramp((steep - 0.6) / 0.15))[:, None]
    # Soft patches of lighter, darker, warmer and cooler ground, so open country is not one flat colour.
    worn = 0.09 * noise(x, z, 44, 61.0) + 0.06 * noise(x, z, 150, 67.0)
    warm = 0.055 * noise(x, z, 95, 71.0)
    col = col * (1 + np.stack([worn + warm, worn, worn - warm], 1) * np.where(steep > 0.76, 1, 0.45)[:, None])
    light = np.array([0.3, 0.59, 0.11])
    # Bare pale rock lying flat in grass reads as broken plastic: let the ground's own colour grow over it.
    snowy = kind == next(k for k, b in enumerate(LAND) if b.__name__.endswith("frostveil"))
    pale = ramp((col @ light - 0.62) / 0.12) * ramp((0.24 - np.ptp(col, axis=1)) / 0.08) * ramp((steep - 0.66) / 0.1)
    pale *= ~snowy & (past >= 0) & (h > 30)
    grown = np.stack([rgb(b.PALETTE[1]) for b in LAND])[kind]
    col = col + (grown - col) * (0.72 * pale)[:, None]
    col = castle_hill.tint(x, z, steep, col)
    # Open ground is never near black: hollows and wet peat stay dark but readable.
    open_ground = ramp((steep - 0.62) / 0.12)
    col = col * (1 + open_ground * (np.maximum(0.27 / np.maximum(col @ light, 0.05), 1) - 1))[:, None]
    # Snow lies soft: small differences between neighbouring faces are evened out.
    drift = snowy & (steep > 0.6) & (past >= 0) & (np.ptp(col, axis=1) < 0.16)
    for _ in range(3):
        total, count = col.copy(), np.ones(len(tri))
        join = drift[a] & drift[b]
        np.add.at(total, a[join], col[b[join]])
        np.add.at(total, b[join], col[a[join]])
        np.add.at(count, a[join], 1)
        np.add.at(count, b[join], 1)
        col = total / count[:, None]
    # Bold colour: stronger hues, dark rock faces against bright open ground. Never brighter than a soft white, and pale
    # colours (snow, ice, sand) are left alone, or they turn to candy.
    grey = col @ light
    col = grey[:, None] + (col - grey[:, None]) * (1 + 0.2 * (1 - ramp((grey - 0.58) / 0.14)))[:, None]
    col = np.clip(col * (1.05 - 0.27 * ramp((0.8 - steep) / 0.4))[:, None], 0, 0.93)
    # A touch of variation per face keeps neighbouring facets apart. Much less on snow, where it reads as shards.
    spot = np.sin(x * 12.9898 + z * 78.233) * 43758.5453
    return np.clip(col * (1 + ((spot - np.floor(spot)) - 0.5)[:, None] * np.where(snowy & (steep > 0.6), 0.03, 0.13)[:, None]), 0, 1)


def add_mesh(name, s, pts, y, tri, rim):
    col = paint(s, pts, y, tri)
    keep = y[tri].max(1) > DROP
    tri, col = tri[keep], col[keep]
    # Skirt under every border edge that still carries land.
    owner = {}
    for f, t in enumerate(tri):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if t[a] < rim and t[b] < rim:
                owner[(int(t[a]), int(t[b]))] = f
    verts = np.stack([pts[:, 0], -pts[:, 1], y], 1)
    low, extra, faces, shades = {}, [], tri.tolist(), col.tolist()
    for (a, b), f in owner.items():
        if (b - a) % rim not in (1, rim - 1):
            continue
        for k in (a, b):
            if k not in low:
                low[k] = len(verts) + len(extra)
                extra.append(verts[k] - (0, 0, SKIRT))
        faces += [[b, a, low[a]], [b, low[a], low[b]]]
        shades += [shades[f]] * 2
    if extra:
        verts = np.concatenate([verts, np.array(extra)])
    faces, shades = np.array(faces), np.array(shades)
    used, faces = np.unique(faces, return_inverse=True)
    verts, faces = verts[used], faces.reshape(-1, 3)
    centre = np.array([(verts[:, k].min() + verts[:, k].max()) / 2 for k in range(3)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((verts - centre).tolist(), [], faces.tolist())
    layer = mesh.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    rgba = np.ones((len(faces) * 3, 4), np.float32)
    rgba[:, :3] = np.repeat(shades, 3, 0)
    layer.data.foreach_set("color_srgb", rgba.ravel())
    mesh.polygons.foreach_set("use_smooth", np.zeros(len(faces), bool))
    mesh.materials.append(material())
    obj = bpy.data.objects.new(name, mesh)
    obj.location = centre
    bpy.context.scene.collection.objects.link(obj)
    return obj


def material():
    mat = bpy.data.materials.get("Land")
    if not mat:
        mat = bpy.data.materials.new("Land")
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 1
        bsdf.inputs["Specular IOR Level"].default_value = 0
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------- output
def export(objs, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for obj in objs:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        place = obj.location.copy()
        obj.location = (0, 0, 0)
        bpy.ops.export_scene.fbx(
            filepath=str(folder / f"{obj.name}.fbx"), use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="FACE",
            colors_type="SRGB", add_leaf_bones=False, bake_anim=False)
        obj.location = place


def render_views(views, folder):
    """Views map a name to (Roblox camera position, target)."""
    scene = bpy.context.scene
    engines = {e.identifier for e in type(scene.render).bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.52, 0.80, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, 0.01
    sun.data.color = (1, 0.96, 0.88)
    sun.rotation_euler = (math.radians(48), 0, math.radians(38))
    scene.collection.objects.link(sun)
    sea = bpy.data.materials.new("Sea")
    sea.use_nodes = True
    sea.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.16, 0.26, 1)
    bpy.ops.mesh.primitive_plane_add(size=40000)
    bpy.context.object.name = "Sea"
    bpy.context.object.data.materials.append(sea)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.sensor_fit, cam.data.angle = "VERTICAL", math.radians(70)
    cam.data.clip_start, cam.data.clip_end = 1, 40000
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, (at, to) in views.items():
        a, b = Vector((at[0], -at[2], at[1])), Vector((to[0], -to[2], to[1]))
        cam.location, cam.rotation_euler = a, (b - a).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(folder / f"{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--biome", default="Frostveil", choices=BIOMES)
    ap.add_argument("--tiles", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--part", metavar="K/N", help="with --all: only every Nth tile, so several can run side by side (no .blend)")
    ap.add_argument("--render", metavar="FOLDER", nargs="?", const=str(HERE / "previews"))
    ap.add_argument("--no-export", action="store_true")
    ap.add_argument("--uncut", action="store_true", help="without the cuts for Wayhaven's houses: the land its plan is made on")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = Survey()
    if args.uncut:
        s.houses = []
    kind, slug = BIOMES.index(args.biome), "continent" if args.all else args.biome.lower().replace(" ", "_")
    if args.tiles:
        tiles = [tuple(int(v) - 8 for v in t.split(",")) for t in args.tiles]
    else:
        land = (args.all | (s.biome == kind)) & (s.h > 0)
        n = TILE // CELL
        tiles = [(i - 8, j - 8) for j in range(16) for i in range(16) if land[j * n:(j + 1) * n + 1, i * n:(i + 1) * n + 1].any()]
    if args.part:
        k, n = map(int, args.part.split("/"))
        tiles = tiles[k::n]
    objs, rows, began = [], [], time.time()
    for tx, tz in tiles:
        pts, y, tri, rim, left = build_tile(s, tx, tz)
        obj = add_mesh(f"land_x{tx + 8:02}_z{tz + 8:02}", s, pts, y, tri, rim)
        count = len(obj.data.polygons)
        assert 0 < count < 10000, (obj.name, count)
        objs.append(obj)
        rows.append({"tile": obj.name, "triangles": count, "center": [round(v, 3) for v in (obj.location.x, obj.location.z, -obj.location.y)],
                     "size": [round(v, 3) for v in (obj.dimensions.x, obj.dimensions.z, obj.dimensions.y)], "error95": round(left, 2)})
        print("LAND", rows[-1], f"{time.time() - began:.0f}s", flush=True)
    print("LAND total", len(rows), "tiles", sum(r["triangles"] for r in rows), "triangles")
    if not args.no_export:
        out = ROOT / "assets/export/world/land"
        export(objs, out)
        report, lock = out / "report.json", out / "report.lock"
        for _ in range(120):  # parts share one report; after a minute the lock is left over from a run that was stopped
            try:
                lock.touch(exist_ok=False)
                break
            except FileExistsError:
                time.sleep(0.5)
        known = {r["tile"]: r for r in json.loads(report.read_text(encoding="utf-8"))} if report.exists() else {}
        known.update({r["tile"]: r for r in rows})
        report.write_text("[\n" + ",\n".join(json.dumps(known[k]) for k in sorted(known)) + "\n]\n", encoding="utf-8", newline="\n")
        lock.unlink(missing_ok=True)
        cache = ROOT / "tools/studio/world/land"
        cache.mkdir(parents=True, exist_ok=True)
        for obj in objs:
            mesh = obj.data
            v, f, c = np.zeros(len(mesh.vertices) * 3), np.zeros(len(mesh.polygons) * 3, np.int32), np.zeros(len(mesh.polygons) * 12, np.float32)
            mesh.vertices.foreach_get("co", v)
            mesh.polygons.foreach_get("vertices", f)
            mesh.color_attributes["Col"].data.foreach_get("color_srgb", c)
            v = v.reshape(-1, 3) + np.array(obj.location)
            # Roblox axes. Faces stay counter-clockwise seen from outside.
            np.savez_compressed(cache / f"{obj.name}.npz", vertices=np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype(np.float32),
                                faces=f.reshape(-1, 3), colors=np.round(c.reshape(-1, 3, 4)[:, 0, :3] * 255).astype(np.uint8))
        if not args.part:
            bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"{slug}_land.blend"), compress=True)
    if args.render:
        pathlib.Path(args.render).mkdir(parents=True, exist_ok=True)
        # A camera given close to the ground stays above it when the land changes.
        eye = {n: float(shape(s, np.array([float(c[0])]), np.array([float(c[2])]))[0]) + 6 for n, (c, _) in LAND[kind].VIEWS.items()}
        render_views({n: ((c[0], max(c[1], eye[n]), c[2]), to) for n, (c, to) in LAND[kind].VIEWS.items()}, pathlib.Path(args.render))


if __name__ == "__main__":
    main()
