"""Does anything that moves in a set of props cut into what stands round it? Takes every moving mesh through its whole motion, and through the
set's neighbours that it is placed among, and names each pair that touches when moved but not at rest.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/check_motion.py -- [set ...]      default: every city_wayhaven set

It reads the exported placements and meshes in tools/studio/world/props, so run it after the props are exported. Motions are PropCore.luau's, the figures
GameConfig's. Wind on cloth and leaves is not checked: it is a lean of under two degrees.
"""
import json, math, pathlib, sys

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = pathlib.Path(__file__).resolve().parents[4]
HOME = ROOT / "tools/studio/world/props"
STEP, BACK, RING = math.pi / 6, 0.14, 0.12  # GameConfig, prop motion: Strike and Grind
HEIGHT = 2.2  # Slam
# mesh angle or lift, sampled finely enough that nothing thicker than half a stud is passed over
POSES = {
    "Strike": [("roll", STEP * v) for v in np.linspace(-BACK, 1 + RING, 40)], "Grind": [("turn", STEP * v) for v in np.linspace(-BACK, 1 + RING, 40)],
    "Slam": [("lift", v) for v in np.linspace(0.15, HEIGHT, 14)], "Float": [("lift", v) for v in np.linspace(-0.8, 0.8, 9)],
    "Spin": [("turn", v) for v in np.linspace(0, 2 * math.pi, 145)], "Roll": [("roll", v) for v in np.linspace(0, 2 * math.pi, 145)],
}
POSES["Hover"] = [("turn", v) for v in np.linspace(0, 2 * math.pi, 73)] + [("lift", v) for v in (-0.6, 0.6)]


def matrix(p):
    return Matrix.Translation(p["at"]) @ Matrix.Rotation(math.radians(p["yaw"]), 4, "Y") @ Matrix.Scale(p["scale"], 4)


def pose(kind, much):
    return Matrix.Translation((0, much, 0)) if kind == "lift" else Matrix.Rotation(much, 4, "Y" if kind == "turn" else "Z")


def main():
    given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = given or sorted(d.name for d in HOME.glob("city_wayhaven*"))
    parts, shapes = [], {}
    for name in names:
        table = json.loads((ROOT / "assets/export/world/props" / name / "placements.json").read_text(encoding="utf-8"))
        for mesh, about in table["meshes"].items():
            d = np.load(HOME / name / f"{mesh}.npz")
            v = d["vertices"].astype(float)
            shapes[mesh] = v, d["faces"].tolist(), about, (v.min(0), v.max(0))
        parts += table["placements"]
    boxes = []
    for p in parts:
        lo, hi = shapes[p["mesh"]][3]
        c = np.array([matrix(p) @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        boxes.append((c.min(0), c.max(0)))
    low, high = np.array([b[0] for b in boxes]), np.array([b[1] for b in boxes])
    seen, bad, moving = {}, 0, 0
    for i, p in enumerate(parts):
        v, faces, about, _ = shapes[p["mesh"]]
        if about.get("anim") not in POSES:
            continue
        moving += 1
        pivot, world = np.array(about.get("pivot", (0, 0, 0)), float), matrix(p)
        reach = np.linalg.norm(v - pivot, axis=1).max() * p["scale"] + HEIGHT
        middle = np.array(world @ Vector(pivot))
        near = [j for j in np.nonzero(((low < middle + reach) & (high > middle - reach)).all(1))[0] if j != i and shapes[parts[j]["mesh"]][2].get("anim") != about["anim"]]
        trees = {j: BVHTree.FromPolygons([matrix(parts[j]) @ Vector(a) for a in shapes[parts[j]["mesh"]][0]], shapes[parts[j]["mesh"]][1]) for j in near}

        def touching(turned):
            m = world @ Matrix.Translation(pivot) @ turned @ Matrix.Translation(-pivot)
            tree = BVHTree.FromPolygons([m @ Vector(a) for a in v], faces)
            return {j: len(tree.overlap(t)) for j, t in trees.items()}
        rest, worst = touching(Matrix.Identity(4)), {}
        for kind, much in POSES[about["anim"]]:
            for j, n in touching(pose(kind, much)).items():
                if n and not rest[j]:
                    worst.setdefault(parts[j]["mesh"], (kind, round(much, 2), n))
        for j, n in rest.items():
            if n:
                seen.setdefault((p["mesh"], "always touches", parts[j]["mesh"]), []).append(n)
        for other, how in worst.items():
            bad += 1
            seen.setdefault((p["mesh"], "CUTS INTO", other), []).append(how)
    for (mesh, what, other), how in sorted(seen.items(), key=lambda q: q[0][1]):
        print("MOTION", mesh, what, other, len(how), "times, first", how[0])
    print("MOTION", moving, "moving parts,", bad, "cuts")


main()
