"""Lays out streets and building lots round each town's hand-made middle: writes assets/source/world/continent/towns.json.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/town_plan.py

Streets grow out of the surveyed roads and the square, choose the easiest way along the hill, and stop at steep ground, water,
another biome, a dungeon entrance or a landmark. Lots line both sides and face their street. build_land.py eases the ground
under a town, colours its streets and keeps their edges clean; town_<name>.py puts a building on each lot (prop_tools.lots()).
The plan is stable: the same survey gives the same plan. Re-running it moves lots, so do that only on purpose.
"""
import heapq, json, math, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / "assets/source/world/continent")]
import build_land  # noqa: E402
import plots  # noqa: E402

REACH, STEP, FINE, SEED = 430, 12, 4, 4021
STREET, LANE = 11, 7             # half widths
STEEP = (0.40, 0.55)             # rise over run no street or lot may stand on: first choice, and for a town with little room
SIZES = ((52, 40), (44, 38), (38, 36), (34, 32), (28, 28))  # lot frontage and depth, biggest first
LIMIT = 58                       # lots per town


class Town:
    def __init__(self, s, place, kept, steep):
        self.s, self.name = s, place["name"]
        self.cx, self.cz = place["x"] * 16.0, -place["y"] * 16.0
        self.rng = np.random.default_rng(SEED + sum(map(ord, self.name)))
        self.kind = build_land.BIOMES.index(place["region"])
        self.shut = [(p["x"] * 16, -p["y"] * 16, max(p.get("radius", 11), 11) * 16 + 60) for p in s.places["sites"]
                     if math.hypot(p["x"] * 16 - self.cx, -p["y"] * 16 - self.cz) > 60]
        self.shut += [(p["x"] * 16, -p["y"] * 16, 230) for p in s.places["landmarks"]]
        self.streets, self.lots = [], []
        self.taken = [(p["x"], p["z"], math.radians(p["yaw"]), p["half"][0], p["half"][1]) for p in kept]
        self.heart = max([95] + [math.hypot(p["x"] - self.cx, p["z"] - self.cz) + max(p["half"]) for p in kept if math.hypot(p["x"] - self.cx, p["z"] - self.cz) < 170])

        # Everything is looked up from one survey of the town, FINE studs apart.
        self.axis = np.arange(-REACH - 40, REACH + 41, FINE, dtype=float)
        x, z = np.meshgrid(self.cx + self.axis, self.cz + self.axis)
        h = s.bilinear(s.eased, x, z)
        n = 20 // FINE
        self.gx, self.gz = np.zeros(h.shape), np.zeros(h.shape)
        self.gx[:, n:-n], self.gz[n:-n] = (h[:, 2 * n:] - h[:, :-2 * n]) / 40, (h[2 * n:] - h[:-2 * n]) / 40
        i, j = (np.clip(np.round((v + 8192) / 32).astype(int), 0, 512) for v in (x, z))
        self.open = (np.hypot(x - self.cx, z - self.cz) < REACH) & (h > 16) & (s.biome[j, i] == self.kind) & (np.hypot(self.gx, self.gz) < steep)
        for a, b, r in self.shut:
            self.open &= np.hypot(x - a, z - b) > r
        self.x, self.z = x, z
        self.street = s.road(x.ravel(), z.ravel())[0].reshape(x.shape)  # distance past the nearest street or road edge
        self.house = np.full(x.shape, 1e9)                              # distance past the nearest building
        for p in self.taken:
            self.build(*p)

    def at(self, grid, x, z):
        i, j = (np.clip(np.round((np.asarray(v) - c - self.axis[0]) / FINE).astype(int), 0, len(self.axis) - 1) for v, c in ((x, self.cx), (z, self.cz)))
        return grid[j, i]

    def build(self, px, pz, a, w, d):
        u, v = (self.x - px) * math.cos(a) - (self.z - pz) * math.sin(a), (self.x - px) * math.sin(a) + (self.z - pz) * math.cos(a)
        self.house = np.minimum(self.house, np.hypot(np.maximum(np.abs(u) - w, 0), np.maximum(np.abs(v) - d, 0)))

    def pave(self, half, pts):
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            dx, dz = bx - ax, bz - az
            t = np.clip(((self.x - ax) * dx + (self.z - az) * dz) / max(dx * dx + dz * dz, 1e-6), 0, 1)
            self.street = np.minimum(self.street, np.hypot(self.x - ax - t * dx, self.z - az - t * dz) - half)

    def grow(self, x, z, heading, half, longest):
        """One street: keeps on, leans along the hill, ends at an edge or where it meets another street."""
        pts, begun = [(x, z)], heading
        while (len(pts) - 1) * STEP < longest:
            best = None
            for turn in np.radians((0, -9, 9, -18, 18, -28, 28)):
                a = heading + turn
                nx, nz = x + math.cos(a) * STEP, z + math.sin(a) * STEP
                side = [(nx + math.cos(a + q) * (half + 3), nz + math.sin(a + q) * (half + 3)) for q in (0, 1.571, -1.571)]
                if not self.at(self.open, *zip(*side)).all() or self.at(self.house, nx, nz) < half + 5:
                    continue
                climb = abs(self.at(self.gx, nx, nz) * math.cos(a) + self.at(self.gz, nx, nz) * math.sin(a))
                off = abs(math.remainder(a - begun, 2 * math.pi))
                if off > 1.2:
                    continue
                score = climb * 5 + abs(turn) * 0.9 + off * 0.5 + self.rng.uniform(0, 0.16)
                if best is None or score < best[0]:
                    best = (score, a, nx, nz)
            if not best:
                break
            _, heading, x, z = best
            pts.append((x, z))
            if len(pts) > 5 and self.at(self.street, x, z) < half:
                break
        if (len(pts) - 1) * STEP < 70:
            return None
        self.streets.append((half, pts))
        self.pave(half, pts)
        return pts

    def link(self):
        """Lead every street that stands alone to its neighbours by the shortest easy way between the houses."""
        joined = self.s.road(self.x.ravel(), self.z.ravel())[0].reshape(self.x.shape) < 0
        loose, n = list(self.streets), len(self.axis)
        self.streets, whole = [], self.street
        while loose:
            for k, (half, pts) in enumerate(loose):
                self.street = np.full(self.x.shape, 1e9)
                self.pave(half + FINE, pts)
                if (joined & (self.street < 0)).any():
                    break
            else:
                half, pts = loose[0]
                k, x, z = 0, *pts[0]
                here = tuple(int(np.clip(round((v - c - self.axis[0]) / FINE), 0, n - 1)) for v, c in ((z, self.cz), (x, self.cx)))
                cost, back, heap, end = {here: 0.0}, {}, [(0.0, here)], None
                while heap:
                    d, c = heapq.heappop(heap)
                    if d > 190:
                        break
                    if joined[c]:
                        end = c
                        break
                    if d > cost[c]:
                        continue
                    for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                        q = (c[0] + a, c[1] + b)
                        if min(q) < 5 or max(q) > n - 6 or self.house[q] < LANE + 2:
                            continue
                        slope = math.hypot(self.gx[q], self.gz[q])
                        e = d + FINE * math.hypot(a, b) * (1 + 3 * slope ** 2 / 0.16)
                        if slope < 0.62 and e < cost.get(q, 1e9):
                            cost[q], back[q] = e, c
                            heapq.heappush(heap, (e, q))
                if end is None:
                    loose.pop(0)
                    continue
                way = [end]
                while way[-1] in back:
                    way.append(back[way[-1]])
                way = [(float(self.x[c]), float(self.z[c])) for c in way]
                way = [way[0]] + way[3:-3:4] + [way[-1]]
                half, loose = LANE, [(LANE, way)] + loose
                pts = way
                self.street = np.full(self.x.shape, 1e9)
                self.pave(half + FINE, pts)
            joined |= self.street < 0
            self.streets.append(loose.pop(k))
        self.street = whole
        for half, pts in self.streets:
            self.pave(half, pts)

    def starts(self):
        """Points to leave from: round the middle, and along every road that crosses the town."""
        out = [(self.cx + math.cos(a) * (self.heart + 8), self.cz + math.sin(a) * (self.heart + 8), a) for a in np.radians(np.arange(0, 360, 30))]
        for ax, az, _, bx, bz, _, half in self.s.segs:
            run = math.hypot(bx - ax, bz - az)
            for t in np.arange(0, run, 24.0) / max(run, 1e-6):
                x, z, a = ax + (bx - ax) * t, az + (bz - az) * t, math.atan2(bz - az, bx - ax)
                if self.heart - 20 < math.hypot(x - self.cx, z - self.cz) < REACH - 60:
                    out += [(x + math.cos(a + q) * (half + 2), z + math.sin(a + q) * (half + 2), a + q) for q in (1.571, -1.571)]
        return out

    def plan(self):
        first = self.starts()
        self.rng.shuffle(first)
        for x, z, a in sorted(first, key=lambda p: round(math.hypot(p[0] - self.cx, p[1] - self.cz) / 60)):
            if sum(h == STREET for h, _ in self.streets) >= 6:
                break
            if all(min(math.hypot(x - p[0], z - p[1]) for p in pts) > 92 for _, pts in self.streets):
                self.grow(x, z, a, STREET, 330)
        for _ in range(2):  # lanes off the streets
            for half, pts in list(self.streets):
                for k in range(5, len(pts) - 2, 3):
                    (ax, az), (bx, bz) = pts[k - 1], pts[k]
                    a = math.atan2(bz - az, bx - ax)
                    for q in (1.571, -1.571):
                        x, z = bx + math.cos(a + q) * (half + 1), bz + math.sin(a + q) * (half + 1)
                        others = [p for _, r in self.streets if r is not pts for p in r]
                        ahead = (x + math.cos(a + q) * 60, z + math.sin(a + q) * 60)
                        if len(self.streets) < 17 and all(math.hypot(x - p[0], z - p[1]) > 78 and math.hypot(ahead[0] - p[0], ahead[1] - p[1]) > 62 for p in others):
                            self.grow(x, z, a + q, LANE, 210)
        self.link()
        lines = [(h, p) for h, p in self.streets]
        for ax, az, _, bx, bz, _, half in self.s.segs:  # houses line the old roads too
            if min(math.hypot(ax - self.cx, az - self.cz), math.hypot(bx - self.cx, bz - self.cz)) < REACH:
                lines.append((half, [(ax, az), (bx, bz)]))
        spots = []
        for half, pts in lines:
            for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                run = math.hypot(bx - ax, bz - az)
                for t in np.arange(0, run, 6.0) / max(run, 1e-6):
                    a = math.atan2(bz - az, bx - ax)
                    spots += [(ax + (bx - ax) * t, az + (bz - az) * t, a, side, half) for side in (1, -1)]
        spots.sort(key=lambda p: math.hypot(p[0] - self.cx, p[1] - self.cz) + self.rng.uniform(0, 70))
        for x, z, a, side, half in spots:
            if len(self.lots) >= LIMIT:
                break
            near = math.hypot(x - self.cx, z - self.cz)
            for w, d in SIZES[int(self.rng.integers(0, 3 if near < 230 else 4)):]:
                back = half + 6 + d / 2 + self.rng.uniform(0, 5)
                px, pz = x - math.sin(a) * back * side, z + math.cos(a) * back * side
                yaw = math.atan2(x - px, z - pz)  # its +Z side looks at the street
                u, v = (g.ravel() for g in np.meshgrid(np.linspace(-0.5, 0.5, 5) * (w + 4), np.linspace(-0.5, 0.5, 5) * (d + 4)))
                gx, gz = px + u * math.cos(yaw) + v * math.sin(yaw), pz - u * math.sin(yaw) + v * math.cos(yaw)
                if not self.at(self.open, gx, gz).all() or self.at(self.street, gx, gz).min() < 2.5 or self.at(self.house, gx, gz).min() < 5:
                    continue
                self.build(px, pz, yaw, w / 2, d / 2)
                self.lots.append({"x": round(px, 1), "z": round(pz, 1), "yaw": round(math.degrees(yaw) % 360, 1), "wide": w, "deep": d, "from_middle": round(near)})
                break
        # A street nobody lives on is only a scar on the hill.
        dead = [(h, p) for h, p in self.streets if h == STREET and sum(min(math.hypot(q["x"] - a, q["z"] - b) for a, b in p) < 48 for q in self.lots) < 2]
        self.streets = [r for r in self.streets if r not in dead]
        return {"name": self.name, "x": self.cx, "z": self.cz, "heart": round(self.heart), "lots": self.lots,
                "streets": [{"half": h, "points": [[round(a, 1), round(b, 1)] for a, b in p]} for h, p in self.streets]}


def main():
    s = build_land.Survey()
    s.segs = s.segs[:s.old_roads]  # plan from the surveyed roads, not from the last plan's streets
    plans = []
    for t in s.places["towns"]:
        slug = "town_" + t["name"].lower().replace(" ", "_")
        # The hand-made middle stays: only its own buildings, not ones already standing on lots.
        kept = [p for p in plots.footprints(s, ROOT / "assets/export/world/props" / slug / "placements.json", True) if math.hypot(p["x"] - t["x"] * 16, p["z"] + t["y"] * 16) < 175]
        for steep in STEEP:
            town = Town(s, t, kept, steep)
            plan = town.plan()
            if len(town.lots) >= 45:
                break
        plans.append(plan)
        far = [q["from_middle"] for q in town.lots] or [0]
        print("TOWN", t["name"], "kept", len(kept), "streets", len(town.streets), "lots", len(town.lots), "reaches", max(far), flush=True)
    out = ROOT / "assets/source/world/continent/towns.json"
    out.write_text("[\n" + ",\n".join(json.dumps(p) for p in plans) + "\n]\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
