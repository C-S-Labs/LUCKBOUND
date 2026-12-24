"""Picks three open spots per biome for action set pieces: writes assets/source/world/continent/arenas.json.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/props/arena_plan.py

Each is gentle ground a short run off a road, clear of towns, landmarks, dungeon entrances and their paths, and far from the
others. build_land.py levels it; arena_<biome>.py builds on it. Re-running it moves them, so do that only on purpose.
"""
import json, math, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "assets/source/world/continent")]
import build_land  # noqa: E402

RADIUS, GAP, KINDS = 60, 800, ("ring", "climb", "run")


def main():
    s = build_land.Survey()
    s.plots = []
    at = np.arange(build_land.GRID) * build_land.CELL - build_land.HALF
    x, z = np.meshgrid(at, at)
    gz, gx = np.gradient(s.eased, build_land.CELL)
    good = (np.hypot(gx, gz) < 0.26) & (s.eased > 26)
    full = good.copy()
    for a in range(-3, 4):
        for b in range(-3, 4):
            if a * a + b * b <= 9:
                full &= np.roll(good, (a, b), (0, 1)) & (np.roll(s.biome, (a, b), (0, 1)) == s.biome)
    past = np.full(x.shape, 1e9)
    for ax, az, _, bx, bz, _, half in s.segs[:s.old_roads]:
        t = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max((bx - ax) ** 2 + (bz - az) ** 2, 1e-6), 0, 1)
        past = np.minimum(past, np.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)) - half)
    sites = json.loads((ROOT / "assets/source/world/entrances/sites.json").read_text(encoding="utf-8"))
    shut = [(p["x"] * 16, -p["y"] * 16, r) for ps, r in ((s.places["towns"], 640), (s.places["landmarks"], 380), (s.places["sites"], 340)) for p in ps]
    shut += [(p[0] * 16, -p[1] * 16, 130) for v in sites["paths"].values() for p in v["path"]]
    shut += [(f[0], f[1], f[2] + 90) for land in build_land.LAND for n in ("COLUMNS", "STACKS", "PITS", "WILD") for f in getattr(land, n, ())]
    for a, b, r in shut:
        full &= np.hypot(x - a, z - b) > r
    out = []
    for k, name in enumerate(build_land.BIOMES):
        for near, slack in ((420, 1), (900, 1), (1600, 0.7), (2600, 0.5)):  # wider only where a biome has little room
            mine = [r for r in out if r["biome"] == name]
            if len(mine) == 3:
                break
            ok = full & (s.biome == k) & (past > RADIUS + 25) & (past < near)
            j, i = np.nonzero(ok)
            for c in np.argsort(past[j, i] + np.hypot(gx, gz)[j, i] * 900):
                px, pz = float(at[i[c]]), float(at[j[c]])
                if len(mine) < 3 and all(math.hypot(px - r["x"], pz - r["z"]) > GAP * slack for r in out):
                    a = np.linspace(0, 6.283, 24, endpoint=False)
                    y = build_land.shape(s, px + np.outer((0.3, 0.7, 1), np.cos(a)).ravel() * RADIUS, pz + np.outer((0.3, 0.7, 1), np.sin(a)).ravel() * RADIUS)
                    mine.append({"set": "arena", "mesh": KINDS[len(mine)], "biome": name, "x": px, "z": pz, "yaw": 0, "half": [RADIUS * 0.75] * 2,
                                 "level": round(float(y.min() + y.max()) / 2, 2), "drop": round(float(np.ptp(y)), 1)})
                    out.append(mine[-1])
        print("ARENA", name, [(r["mesh"], round(r["x"]), round(r["z"]), r["level"], r["drop"]) for r in out if r["biome"] == name])
    target = ROOT / "assets/source/world/continent/arenas.json"
    target.write_text("[\n" + ",\n".join(json.dumps(r) for r in out) + "\n]\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
