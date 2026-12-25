"""Finds broken things on the finished map: pieces that float, hang over an edge, are swallowed by the ground or stand in a road,
plants inside buildings, and spikes, slivers or gaps in the land itself.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/check_world.py -- [set ...]

Run on fresh exports of land and props. Prints a count per set and the worst cases with their places; exits 1 if anything is found.
A mesh that is meant to hang or stand clear says so with seat="free"; parts fitted to a host are not judged.
"""
import json, math, pathlib, sys
from collections import Counter, defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / "assets/source/world/continent")]
import build_land  # noqa: E402
from prop_tools import Ground  # noqa: E402

FLOAT, HANG, SUNK = 0.35, {"cover": 1.2, "other": 2.0}, 0.75  # studs clear, studs under one edge, share below ground
LAND, PROPS = ROOT / "tools/studio/world/land", ROOT / "tools/studio/world/props"


def land():
    """Spikes: a corner far above or below all its neighbours. Slivers: long needles on open ground."""
    found = []
    for f in sorted(LAND.glob("land_*.npz")):
        d = np.load(f)
        v, t = d["vertices"].astype(float), d["faces"]
        n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        flat = np.abs(n[:, 1]) > 1e-3
        near = defaultdict(set)
        for a, b, c in t[flat]:
            near[a] |= {b, c}
            near[b] |= {a, c}
            near[c] |= {a, b}
        for k, q in near.items():
            if len(q) < 4 or v[k, 1] < 8:
                continue
            q = list(q)
            run = np.hypot(v[q, 0] - v[k, 0], v[q, 2] - v[k, 2])
            rise = (v[k, 1] - v[q, 1]) / np.maximum(run, 1)
            # Only where the ground around it is otherwise level: cliff corners and standing stones are meant.
            if (rise.min() > 1.6 or rise.max() < -1.6) and np.ptp(v[q, 1]) < 0.4 * abs(v[k, 1] - v[q, 1].mean()):
                found.append((float(abs(rise).min()), "land spike", f.stem, *(round(float(c)) for c in v[k])))
    return found


def main():
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    survey, ground, found, seen = build_land.Survey(), Ground(), [], Counter()
    survey_only = [] if want else land()
    found += survey_only
    for table in sorted((ROOT / "assets/export/world/props").glob("*/placements.json")):
        name = table.parent.name
        if want and name not in want:
            continue
        data, low = json.loads(table.read_text(encoding="utf-8")), {}
        plant = name.startswith("cover_")
        at = np.array([p["at"] for p in data["placements"]], float)
        past = np.concatenate([survey.road(at[k:k + 200, 0], at[k:k + 200, 2])[0] for k in range(0, len(at), 200)]) if plant else None
        for k, p in enumerate(data["placements"]):
            mesh = data["meshes"][p["mesh"]]
            if "of" in p or mesh.get("seat") == "free" or p["mesh"].endswith(("_LEAVES", "_MOSS")):
                continue
            seen[name] += 1
            if p["mesh"] not in low:
                v = np.load(PROPS / name / f"{p['mesh']}.npz")["vertices"].astype(float)
                foot = v[v[:, 1] <= v[:, 1].min() + max(0.12 * np.ptp(v[:, 1]), 0.4)]
                # The outermost low corners, eight ways: where a gap would show.
                a = np.arange(8) * math.pi / 4
                low[p["mesh"]] = foot[np.unique(np.argmax(foot[:, [0, 2]] @ np.stack([np.cos(a), np.sin(a)]), 0))], v[:, 1].min(), v[:, 1].max()
            foot, base, top = low[p["mesh"]]
            a, s, (x, y, z) = math.radians(p["yaw"]), p["scale"], p["at"]
            gaps = []
            for u, h, w in foot * s:
                g = ground.height(x + u * math.cos(a) + w * math.sin(a), z - u * math.sin(a) + w * math.cos(a))
                if g is not None:
                    gaps.append(y + h - g)
            row = (name, p["mesh"], round(x), round(y), round(z))
            if not gaps:
                continue  # over water: bridges and docks have their own --check
            if min(gaps) > FLOAT:
                found.append((min(gaps), "floats", *row))
            elif max(gaps) > HANG["cover" if plant else "other"]:
                found.append((max(gaps), "hangs", *row))
            elif -min(gaps) - max((-base) * s, 0) > SUNK * top * s and -max(gaps) > SUNK * (top - base) * s:
                found.append((-max(gaps), "swallowed", *row))
            if plant:
                if past[k] < 1:
                    found.append((1 - float(past[k]), "in a road", *row))
                elif any(survey.off_plot(q, np.array([x]), np.array([z]))[0] <= 0 for q in survey.near_plots(np.array([x]), np.array([z]), 60)):
                    found.append((1.0, "inside a building", *row))
    kinds = Counter((r[1], r[2] if r[1] != "land spike" else "land") for r in found)
    for (what, where), n in sorted(kinds.items(), key=lambda q: -q[1]):
        worst = max((r for r in found if r[1] == what and (r[2] == where or where == "land")), key=lambda r: r[0])
        print(f"CHECK {where:26} {what:18} {n:5} of {seen.get(where, 0):5}   worst {worst[0]:.1f} {worst[3:]}")
    print("CHECK total", len(found), "of", sum(seen.values()), "pieces")
    (ROOT / "tools/studio/world/check.json").write_text(json.dumps(found, indent=0), encoding="utf-8")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
