"""Rebuild every open-world model from its script, in the order they depend on each other. About ten minutes.

python tools/export_world.py [plots] [land] [props] [flow] [cover] [check]     (no names: all six)

plots  measures the ground under each building; a town or landmark with no export yet keeps its committed plots
land   the 188 tiles, four runs side by side
props  towns, landmarks, bridges, docks and roadside pieces, which stand on the exported land
flow   lava and the burn line, which keep clear of the props
cover  trees, rocks, plants and grass clumps, which keep clear of everything exported before them
check  looks for anything floating, hanging, buried or in a road; "stopped at check" means it has findings to read, not that the export failed

Results go to assets/export/world and tools/studio/world, both ignored by git: they are large and come out the same each
time. Logs go to build/export_world. The town plan is never remade here, because that moves every lot.
"""

import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROPS = "assets/source/world/props"
LOGS = ROOT / "build/export_world"
TOOLS = {"cover_tools", "town_plan"}  # match the names below but build nothing


def blender(script: str, *args: str) -> bool:
    name = "_".join([pathlib.Path(script).stem, *args]).replace("/", "of").replace("--", "")
    with open(LOGS / f"{name}.log", "w", encoding="utf-8") as log:
        code = subprocess.run(
            [sys.executable, "tools/run_blender.py", "-b", "--factory-startup", "--python", script, "--", *args],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False).returncode
    print(f"{name}: {'ok' if code == 0 else f'FAILED ({code}), see {LOGS / name}.log'}", flush=True)
    return code == 0


def together(jobs: list[tuple[str, ...]], workers: int = 4) -> bool:
    with ThreadPoolExecutor(workers) as pool:
        return all(list(pool.map(lambda job: blender(*job), jobs)))


def scripts(*patterns: str) -> list[tuple[str, ...]]:
    found = [p for pattern in patterns for p in sorted((ROOT / PROPS).glob(pattern)) if p.stem not in TOOLS]
    return [(f"{PROPS}/{p.name}",) for p in found]


STEPS = {
    "plots": lambda: blender(f"{PROPS}/plots.py"),
    "land": lambda: together([("assets/source/world/continent/build_land.py", "--all", "--part", f"{k}/4") for k in range(4)]),
    "props": lambda: together(scripts("town_*.py", "city_*.py", "landmark_*.py", "bridges.py", "docks.py", "road_furniture.py")),
    "flow": lambda: together(scripts("flow_*.py")),
    "cover": lambda: together(scripts("cover_*.py")),
    "check": lambda: blender(f"{PROPS}/check_world.py"),
}

if __name__ == "__main__":
    chosen = sys.argv[1:] or list(STEPS)
    if unknown := set(chosen) - set(STEPS):
        sys.exit(f"unknown step {sorted(unknown)}; choose from {list(STEPS)}")
    LOGS.mkdir(parents=True, exist_ok=True)
    for step in STEPS:
        if step in chosen and not STEPS[step]():
            sys.exit(f"stopped at {step}")  # check also stops here while it still has findings
