"""Finds shops a player cannot see into or walk up to. For every spot marked KEEPER it stands in the open ground in front, puts
the eye where the game's camera is, and asks how much of the keeper and the goods is in plain view and what hides the rest.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/check_shops.py -- [town ...]

Run on fresh exports. Prints every shop, worst first, and writes tools/studio/world/shops.json; exits 1 if a shop fails.
"""
import json, math, pathlib, sys
from collections import Counter
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / "assets/source/world/continent")]
import build_land  # noqa: E402
from prop_tools import Ground  # noqa: E402

SETS, PROPS = ROOT / "assets/export/world/props", ROOT / "tools/studio/world/props"
NEAR, FAR, SIDE = 14, 44, 50  # studs in front of the counter, and degrees to either side of straight ahead
EYE, CAMERA = 5, 9  # studs up: a person's eyes, and the camera behind a player
ENOUGH = 0.6  # share of the views of keeper and goods that must be clear
CLEAR = 5  # studs of open ground needed in front of the counter


def turn(p, yaw):
    a = math.radians(yaw)
    return np.array([p[0] * math.cos(a) + p[2] * math.sin(a), p[1], p[2] * math.cos(a) - p[0] * math.sin(a)])


def main():
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    survey, ground = build_land.Survey(), Ground()
    tables = {t.parent.name: json.loads(t.read_text(encoding="utf-8")) for t in sorted(SETS.glob("*/placements.json"))}
    found, bad = [], 0
    for town in [n for n in tables if n.startswith("town_") and (not want or n[5:] in want)]:
        data = tables[town]
        spots = np.array([p["at"] for p in data["placements"]])
        low, high = spots.min(0) - 60, spots.max(0) + 60
        verts, faces, owner, names, shapes = [], [], [], [], {}
        count = 0
        for name, table in tables.items():
            for k, p in enumerate(table["placements"]):
                x, y, z = p["at"]
                if not (low[0] < x < high[0] and low[2] < z < high[2]) or p["mesh"].endswith("_STAND") or table["meshes"][p["mesh"]].get("stand_in"):
                    continue
                if (name, p["mesh"]) not in shapes:
                    d = np.load(PROPS / name / f"{p['mesh']}.npz")
                    shapes[name, p["mesh"]] = d["vertices"].astype(float), d["faces"]
                v, f = shapes[name, p["mesh"]]
                a, s = math.radians(p["yaw"]), p["scale"]
                w = np.stack([v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a), v[:, 1], v[:, 2] * math.cos(a) - v[:, 0] * math.sin(a)], 1) * s + p["at"]
                verts.append(w)
                faces.append(f + count)
                count += len(w)
                owner.append(np.full(len(f), len(names)))
                root = k
                while name == town and "of" in table["placements"][root]:
                    root = table["placements"][root]["of"]
                names.append((p["mesh"], root if name == town else -1))
        tree = BVHTree.FromPolygons(np.concatenate(verts).tolist(), np.concatenate(faces).tolist())
        owner = np.concatenate(owner)

        def sees(a, b):
            a, b = Vector(a), Vector(b)
            way = b - a
            hit = tree.ray_cast(a, way.normalized(), way.length - 0.6)
            if hit[0] is None:
                mid = [ground.height(*(np.array(a) + (np.array(b) - np.array(a)) * t)[[0, 2]]) - (a.y + (b.y - a.y) * t) for t in (0.25, 0.5, 0.75)]
                return "LAND" if max(mid) > 0 else None
            return names[owner[hit[2]]]

        for k, p in enumerate(data["placements"]):
            slots = data["meshes"][p["mesh"]].get("slots") or {}
            if "KEEPER" not in slots:
                continue
            def world(slot, up=0):
                return np.array(p["at"]) + turn(np.array(slots[slot]["at"]) * p["scale"], p["yaw"]) + (0, up, 0)
            keeper = world("KEEPER", EYE)
            customers = [world(s, EYE) for s in slots if s.startswith("CUSTOMER")]
            front = (np.mean(customers, 0) if customers else keeper + turn((0, 0, 8), p["yaw"])) - keeper
            front = front[[0, 2]] / max(np.linalg.norm(front[[0, 2]]), 0.1)
            counter = customers[len(customers) // 2] if customers else keeper
            goods = [world(s) for s in slots if not s.startswith(("CUSTOMER", "KEEPER", "SIGN")) and slots[s].get("kind", "goods") == "goods"]
            goods += [np.array(q["at"]) + (0, 1, 0) for q in data["placements"] if q.get("of") == k and data["meshes"][q["mesh"]].get("stand_in")]
            goods = goods[:: max(1, len(goods) // 8)][:9]
            ahead = math.degrees(math.atan2(front[0], front[1]))
            seen, block, total = 0, Counter(), 0
            for r in range(NEAR, FAR + 1, 6):
                for a in range(-SIDE, SIDE + 1, 10):
                    way = math.radians(ahead + a)
                    px, pz = counter[0] + r * math.sin(way), counter[2] + r * math.cos(way)
                    y = ground.height(px, pz)
                    if y is None or abs(y + EYE - counter[1]) > 12:
                        continue
                    eye = np.array([px, y + CAMERA, pz])
                    if tree.ray_cast(Vector(eye), Vector((0, 1, 0)), 40)[0] is not None or tree.ray_cast(Vector(eye), Vector((0, -1, 0)), CAMERA - 1)[0] is not None:
                        continue  # under or on something
                    for t in [keeper, *goods]:
                        total += 1
                        n = sees(eye, t)
                        if n is None:
                            seen += 1
                        else:
                            block["LAND" if n == "LAND" else ("own " if n[1] == k else "") + n[0]] += 1
            # Room to stand at the counter, and a way on from it.
            tight = [n for c in customers for q in range(8) if (n := sees(c - (0, 1.5, 0), c - (0, 1.5, 0) + (CLEAR * math.cos(q * 0.785), 0, CLEAR * math.sin(q * 0.785)))) and n != "LAND" and n[1] != k]
            drop = max((abs(c[1] - EYE - ground.height(c[0], c[2])) for c in customers), default=0)
            share = seen / total if total else 0
            fails = share < ENOUGH
            bad += fails
            found.append(dict(town=town[5:], shop=p["mesh"], at=[round(c) for c in p["at"]], yaw=p["yaw"], front=[round(float(c), 2) for c in front],
                              share=round(share, 2), places=total, block=block.most_common(4), tight=Counter(n[0] for n in tight).most_common(3), drop=round(float(drop), 1)))
    found.sort(key=lambda f: f["share"])
    (ROOT / "tools/studio/world/shops.json").write_text(json.dumps(found, indent=1))
    for f in found:
        print(f"SHOP {f['share']:4.0%} of {f['places']:3} {f['town']:13} {f['shop']:24} {f['at']} yaw {f['yaw']:.0f} blocked by {f['block']} tight {f['tight']} drop {f['drop']}")
    print(f"SHOPS {bad} of {len(found)} hard to see")
    sys.exit(1 if bad else 0)


main()
