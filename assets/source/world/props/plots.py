"""Finds the plot every building stands on, so the land can meet it: writes assets/source/world/continent/plots.json.

Run after exporting any town or landmark set, then rebuild the land and export the sets again:
    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/plots.py

A plot is the building's footprint, turned as it stands, with the level its floor should have: halfway between the highest and
lowest untouched ground under it, so the hill is cut about as much as it is filled, and nearer the road's height if it stands beside one. build_land.py does the rest.
Which meshes get one: mesh(seat="plot"), or in a town any solid piece at least 14 studs each way and 9 tall that is not part of
another. seat="free" is for what meets a slope by itself: stilts, stairs, columns, boulders.
"""
import json, math, os, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "assets/source/world/continent")]
import build_land  # noqa: E402

FOOT = 5  # the lowest studs above the ground line that count as footprint


def footprints(survey, table, every=False):
    """every counts buildings that refuse a plot too."""
    name, out = table.parent.name, []
    data = json.loads(table.read_text(encoding="utf-8"))
    for p in data["placements"]:
        mesh = data["meshes"][p["mesh"]]
        seat = mesh.get("seat")
        if "of" in p or (seat == "free" and not every) or not mesh["solid"]:
            continue
        v = np.load(ROOT / "tools/studio/world/props" / name / f"{p['mesh']}.npz")["vertices"] * p["scale"]
        low = v[(v[:, 1] < FOOT) & (v[:, 1] > -1)] if ((v[:, 1] < FOOT) & (v[:, 1] > -1)).any() else v
        (x0, _, z0), (x1, _, z1) = low.min(0), low.max(0)
        if seat != "plot" and (not name.startswith("town_") or min(x1 - x0, z1 - z0) < 14 or v[:, 1].max() < 9):
            continue
        a, mx, mz = math.radians(p["yaw"]), (x0 + x1) / 2, (z0 + z1) / 2
        x, z = p["at"][0] + mx * math.cos(a) + mz * math.sin(a), p["at"][2] - mx * math.sin(a) + mz * math.cos(a)
        u, w = (g.ravel() for g in np.meshgrid(np.linspace(-0.5, 0.5, 7) * (x1 - x0), np.linspace(-0.5, 0.5, 7) * (z1 - z0)))
        y = build_land.shape(survey, x + u * math.cos(a) + w * math.sin(a), z - u * math.sin(a) + w * math.cos(a))
        level = float(y.min() + y.max()) / 2
        past, road = survey.road(np.array([x]), np.array([z]))
        past = float(past[0]) - float(min(x1 - x0, z1 - z0)) / 2
        if past < 30:  # a house beside the road stands at the road's height, not above or below it
            level += (float(road[0]) - level) * 0.7 * (1 - max(past, 0) / 30)
        out.append({"set": name, "mesh": p["mesh"], "x": round(float(x), 2), "z": round(float(z), 2), "yaw": p["yaw"],
                     "half": [round(float(x1 - x0) / 2, 2), round(float(z1 - z0) / 2, 2)],
                     "level": round(level, 2), "drop": round(float(np.ptp(y)), 1)})
    return out


def main():
    survey = build_land.Survey()
    survey.plots = []  # judge the ground as it was before any plot
    target = ROOT / "assets/source/world/continent/plots.json"
    known, rows = json.loads(target.read_text(encoding="utf-8")) if target.exists() else [], []
    exports = ROOT / "assets/export/world/props"
    if not any(p.parent.name.startswith(("town_", "landmark_")) for p in exports.glob("*/placements.json")):
        print("PLOTS unchanged: nothing is exported yet, so the committed file stands")
        return
    for name in sorted({r["set"] for r in known} | {p.parent.name for p in exports.glob("*/placements.json") if p.parent.name.startswith(("town_", "landmark_"))}):
        table = exports / name / "placements.json"
        if not table.exists():  # not exported here: keep what was known
            rows += [r for r in known if r["set"] == name and (HERE / f"{name}.py").exists()]
            continue
        try:
            rows += footprints(survey, table)
        except (OSError, ValueError, KeyError) as fault:  # someone is exporting it at this moment: keep what was known
            print("PLOTS kept as before:", name, repr(fault))
            rows += [r for r in known if r["set"] == name]
    # Close neighbours at nearly the same level share one, so no odd step runs between them.
    for _ in range(4):
        for p in rows:
            near = [q["level"] for q in rows if math.hypot(p["x"] - q["x"], p["z"] - q["z"]) < max(p["half"]) + max(q["half"]) + 12 and abs(p["level"] - q["level"]) < 3]
            p["level"] = round(sum(near) / len(near), 2)
    fresh = target.with_suffix(f".{os.getpid()}")
    fresh.write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n", encoding="utf-8", newline="\n")
    fresh.replace(target)  # in one step, as others may be reading it
    print("PLOTS", len(rows), "steepest", sorted(((r["drop"], r["mesh"]) for r in rows), reverse=True)[:8])


if __name__ == "__main__":
    main()
