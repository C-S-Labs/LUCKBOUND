"""Pack the continent for Studio.

    python tools/build_world.py
    rojo build world-review.project.json -o world-review.rbxl

Reads the modelled land (tools/studio/world/land/*.npz, from build_land.py), the props that exist so far
(tools/studio/world/props/<set>/*.npz with assets/export/world/props/<set>/placements.json, from prop_tools.py) and the survey
in assets/source/world/. Writes tools/studio/world/data/ (generated, not committed). The place is empty until
tools/studio/world/WorldBuilder.luau is run once in Studio's edit mode and the file is saved: docs/world/OPEN_WORLD.md.
Needs numpy.
"""
import base64, json, math, pathlib, re, shutil, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/source/world"
sys.path.insert(0, str(SRC / "continent"))
import castle_hill  # noqa: E402
import grounds  # noqa: E402

WORLD = ROOT / "tools/studio/world"
OUT = WORLD / "data"
SCALE = 16
CHUNK = 180_000  # a StringValue holds at most 200,000 characters
HALF, TILE, VOXEL = 8192, 1024, 4
SEA_FLOOR = -160  # open sea is this deep everywhere
BLOCK = 16  # studs between the stored sea floor heights
DRY = 0  # marks ground with no sea near it, which gets no terrain at all
PLOT = 8  # studs between the stored answers to "which biome's grass grows here"
STEEPEST = 40  # degrees; no grass on steeper faces


def write(folder, text, encoding="ascii"):
    folder.mkdir(parents=True)
    for i in range(0, len(text), CHUNK):
        (folder / f"{i // CHUNK + 1:02}.txt").write_text(text[i:i + CHUNK], encoding=encoding, newline="\n")
    return len(text)


def pack(folder, *arrays):
    return write(folder, base64.b64encode(b"".join(np.ascontiguousarray(a).tobytes() for a in arrays)).decode())


def pack_mesh(folder, vertices, faces, colors, step=None):
    """Header (centre, step, counts), then u16 corners, u16 faces, one RGB per face. WorldBuilder.mesh reads it."""
    low, high = vertices.min(0), vertices.max(0)
    if step is None:
        step = max(float((high - low).max()) / 65000, 1e-6)
    low = np.floor(low / step) * step  # a shared step keeps the border points of neighbouring tiles identical
    grid = np.round((vertices - low) / step)
    assert grid.max() < 65536 and len(vertices) < 65536 and len(faces) < 10000, folder
    size = grid.max(0) * step
    head = np.array([*(low + size / 2), *(size / 2), step], "<f4")
    return pack(folder, head, np.array([len(vertices), len(faces)], "<u4"), grid.astype("<u2"), faces.astype("<u2"), colors.astype("u1"))


def bake_heights(land, ground):
    """At every 4-stud voxel centre: height of the land mesh (the surveyed sea floor where there is no mesh), whether there is
    a mesh, its colour there, and how much its face points up."""
    n = 2 * HALF // VOXEL
    centre = np.arange(n) * VOXEL + VOXEL / 2  # studs from the north-west corner
    i = np.minimum(centre // 32, 511).astype(int)
    t = centre / 32 - i
    rows = ground[:, i] * (1 - t) + ground[:, i + 1] * t
    floor = rows[i] * (1 - t)[:, None] + rows[i + 1] * t[:, None]
    covered, color, up = np.zeros((n, n), bool), np.zeros((n, n, 3), "u1"), np.zeros((n, n), np.float32)
    for v, f, paint in land.values():
        a, b, c = (v[f[:, k]].astype(np.float64) for k in range(3))
        area = (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (b[:, 2] - a[:, 2])
        flat = np.abs(area) > 1e-3  # the border skirts hang straight down and have none
        a, b, c, area, paint = a[flat], b[flat], c[flat], area[flat], paint[flat]
        level = np.abs(area) / np.linalg.norm(np.cross(b - a, c - a), axis=1)
        corners = np.stack([a, b, c])
        first = np.ceil((corners.min(0)[:, [0, 2]] + HALF) / VOXEL - 0.5).astype(int)
        last = np.floor((corners.max(0)[:, [0, 2]] + HALF) / VOXEL - 0.5).astype(int)
        for dx in range((last - first)[:, 0].max() + 1):
            for dz in range((last - first)[:, 1].max() + 1):
                k = np.nonzero((first[:, 0] + dx <= last[:, 0]) & (first[:, 1] + dz <= last[:, 1]))[0]
                ix, iz = first[k, 0] + dx, first[k, 1] + dz
                x, z = ix * VOXEL + VOXEL / 2 - HALF, iz * VOXEL + VOXEL / 2 - HALF
                p, q, r = a[k], b[k], c[k]
                u = ((x - p[:, 0]) * (r[:, 2] - p[:, 2]) - (r[:, 0] - p[:, 0]) * (z - p[:, 2])) / area[k]
                w = ((q[:, 0] - p[:, 0]) * (z - p[:, 2]) - (x - p[:, 0]) * (q[:, 2] - p[:, 2])) / area[k]
                hit = (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
                y = p[:, 1] + u * (q[:, 1] - p[:, 1]) + w * (r[:, 1] - p[:, 1])
                floor[iz[hit], ix[hit]] = y[hit]
                covered[iz[hit], ix[hit]] = True
                color[iz[hit], ix[hit]], up[iz[hit], ix[hit]] = paint[k[hit]], level[k[hit]]
    return floor, covered, color, up


def sea_floor(height, covered):
    """Roblox terrain is only the sea bed. It stays well under the land mesh, because Roblox simplifies terrain a few hundred
    studs away and a surface close under the mesh then breaks through it."""
    n = len(height)
    axis = np.arange(n) * VOXEL + VOXEL / 2 - HALF
    inland = (axis > -600)[None, :] & (axis < 2000)[None, :] & (axis > -2016)[:, None] & (axis < -160)[:, None]
    # Only the inland sea keeps its real depth: buried entrances will use it.
    bed = np.maximum(height, np.where(inland, -512, SEA_FLOOR))
    bed = np.where(covered, np.minimum(bed - 10, -14), np.minimum(bed, -14))
    k = BLOCK // VOXEL
    low = bed.reshape(n // k, k, n // k, k).min((1, 3))
    wet = (height < 3).reshape(n // k, k, n // k, k).any((1, 3))
    pad = np.pad(wet, 3)
    near = np.zeros_like(wet)
    for dz in range(7):
        for dx in range(7):
            near |= pad[dz:dz + len(wet), dx:dx + len(wet)]
    return np.where(near, np.round(low), DRY).astype("<i2")


def grass(places, height, color, up, built):
    """Which biome's low growth belongs on each 8-stud plot: 1 to 8 in the order of places["zones"], 0 for none. None on steep,
    wet or bare rocky ground, on roads, or where something is built. Run-length pairs of bytes, value then count."""
    n = len(height)
    axis = np.arange(n) * VOXEL + VOXEL / 2 - HALF
    zone = np.load(SRC / "continent/surface.npz", allow_pickle=False)["biome"][::-1].copy()
    at = np.arange(len(zone)) * 32 - HALF
    for group, reach in (("towns", 280), ("landmarks", 180)):  # as in build_land.Survey
        for t in places[group]:
            zone[np.hypot(at[None, :] - t["x"] * SCALE, at[:, None] + t["y"] * SCALE) < reach] = places["zones"].index(t["region"])
    # Each point looks a little to one side, so two biomes mix along their border.
    r = np.random.default_rng(1)
    i, j = (np.clip(np.round((side + HALF + r.uniform(-28, 28, (n, n))) / 32), 0, len(zone) - 1).astype(int)
            for side in (np.broadcast_to(axis, (n, n)), np.broadcast_to(axis[:, None], (n, n))))
    zone = zone[j, i] + 1
    good = (up > math.cos(math.radians(STEEPEST))) & (height > 5)

    def tone(c):
        """Hue counts for more than brightness: every face is shaded a little differently."""
        c = np.asarray(c, np.float32)
        total = c.sum(-1, keepdims=True) + 1
        return np.concatenate([c / total * 6, total / 765], -1)
    for k, name in enumerate(places["zones"]):
        text = (SRC / "continent/biomes" / f"{name.lower().replace(' ', '_')}.py").read_text(encoding="utf-8")
        ground = [int(h, 16) for h in re.findall(r"0x[0-9A-Fa-f]{6}", re.search(r"^PALETTE = \((.*?)\)", text, re.M | re.S)[1])]
        looks = tone([[h >> 16, h >> 8 & 255, h & 255] for h in ground])
        if name == "Sunscar":
            continue  # its rock has the colour of its sand: only the slope tells them apart
        here = (zone == k + 1) & good
        far = np.linalg.norm(tone(color[here])[:, None] - looks[None], axis=2)
        good[here] = far[:, :2].min(1) <= far[:, 2:].min(1)  # open ground, not rock
    for road in places["roads"].values():
        for p in road["points"]:
            blot(good, axis, p[0] * SCALE, -p[1] * SCALE, road["width"] / 2 + 3)
    good &= ~castle_hill.paved(axis[None, :], axis[:, None])
    towns = SRC / "continent/towns.json"
    for town in json.loads(towns.read_text(encoding="utf-8")) if towns.exists() else []:
        for street in town["streets"]:
            points = np.array(street["points"], float).reshape(-1, 2)
            for p, q in zip(points, points[1:]):
                for t in np.arange(0, 1, 8 / max(np.hypot(*(q - p)), 8)):
                    blot(good, axis, *(p + (q - p) * t), street["half"] + 3)
    plots = SRC / "continent/plots.json"  # ground levelled for buildings
    if plots.exists():
        for p in json.loads(plots.read_text(encoding="utf-8")):
            half = np.array(p["half"]) + 5
            built = built + [(p["x"], p["z"], p["yaw"], -half, half, -1e9)]
    for x, z, yaw, low, high, bottom in built:
        a, reach = math.radians(yaw), float(np.hypot(*np.abs([low, high]).max(0))) + VOXEL
        i, j = (np.searchsorted(axis, [c - reach, c + reach]) for c in (x, z))
        area = np.s_[j[0]:j[1], i[0]:i[1]]
        dx, dz = axis[i[0]:i[1]][None, :] - x, axis[j[0]:j[1]][:, None] - z
        u, v = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
        inside = (u > low[0] - 1) & (u < high[0] + 1) & (v > low[1] - 1) & (v < high[1] + 1)
        good[area] &= ~(inside & (bottom < height[area] + 5))  # a sail or a bridge high above leaves the grass alone
    k = PLOT // VOXEL
    plots = np.where(good.reshape(n // k, k, n // k, k).all((1, 3)), zone[::k, ::k], 0).astype("u1").ravel()
    starts = np.concatenate([[0], np.nonzero(np.diff(plots))[0] + 1])
    runs = np.diff(np.append(starts, len(plots)))
    out = bytearray()
    for value, run in zip(plots[starts].tolist(), runs.tolist()):
        out += bytes((value, 255)) * (run // 255) + (bytes((value, run % 255)) if run % 255 else b"")
    return bytes(out), {name: round(float((plots == k + 1).mean()) * 268.4, 1) for k, name in enumerate(places["zones"])}


def blot(grid, axis, x, z, radius):
    i, j = (np.searchsorted(axis, [c - radius, c + radius]) for c in (x, z))
    area = np.s_[j[0]:j[1], i[0]:i[1]]
    grid[area] &= np.hypot(axis[i[0]:i[1]][None, :] - x, axis[j[0]:j[1]][:, None] - z) > radius


def freedom(places, paths):
    """0 where the surveyed height must be kept (roads, towns, sites, approaches), rising to 255 in open country."""
    axis = np.arange(-512, 513, 2, dtype=np.float32)
    out = np.full((513, 513), 1.0, dtype=np.float32)
    keep = [(p[0], p[1], 1.6, 5) for r in places["roads"].values() for p in r["points"][::3]]
    keep += [(p[0], p[1], 1.6, 5) for d in places["docks"] for p in d[::3]]
    keep += [(p[0], p[1], 2.0, 6) for s in paths.values() for p in s["path"]]
    keep += [(s["x"], s["y"], s["radius"] * 0.68, 6) for s in places["sites"]]
    keep += [(s["x"], s["y"], 9, 6) for s in places["landmarks"]]
    keep += [(*s["pad"], 6.5, 4) for s in places["landmarks"]]  # the flat ground a landmark stands on
    for x, y, radius, fade in keep:
        reach = int((radius + fade) // 2 + 2)
        i, j = int(round((x + 512) / 2)), int(round((y + 512) / 2))
        area = np.s_[max(0, j - reach):j + reach + 1, max(0, i - reach):i + reach + 1]
        far = np.hypot(axis[area[1]][None, :] - x, axis[area[0]][:, None] - y)
        out[area] = np.minimum(out[area], np.clip((far - radius) / fade, 0, 1))
    return np.round(out * 255)


def load(path):
    d = np.load(path, allow_pickle=False)
    return d["vertices"], d["faces"], d["colors"]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)  # generated by this script only
    ground = grounds.load()
    places = json.loads((SRC / "continent/places.json").read_text(encoding="utf-8"))
    assert ground.shape == (513, 513)
    land = {p.stem: load(p) for p in sorted((WORLD / "land").glob("land_*.npz"))}
    assert land, "no land: run assets/source/world/continent/build_land.py -- --all first"
    size = {"land": sum(pack_mesh(OUT / "Land" / name, *mesh, step=1 / 32) for name, mesh in land.items())}

    # Rows run north to south, so index order matches +Z.
    height, covered, color, up = bake_heights(land, ground)
    size["sea floor"] = pack(OUT / "Seabed", sea_floor(height, covered))

    # Props appear as their sets are finished: whatever is there is packed.
    size["props"], sets, built = 0, {}, []
    for table in sorted((ROOT / "assets/export/world/props").glob("*/placements.json")):
        name = table.parent.name
        try:
            data = json.loads(table.read_text(encoding="utf-8"))
        except ValueError:
            print("SKIPPED", name, "is half written")
            continue
        ready = {m: WORLD / "props" / name / f"{m}.npz" for m in data["meshes"]}
        lost = [m for m, path in ready.items() if not path.exists()]
        if lost:
            print("SKIPPED", name, "has no plain mesh for", lost)
            continue
        base = {}
        for mesh, path in ready.items():
            vertices, faces, colors = load(path)
            size["props"] += pack_mesh(OUT / "Props" / name / mesh, vertices, faces, colors)
            base[mesh] = vertices.min(0), vertices.max(0)
        if not name.startswith("cover_"):
            for p in data["placements"]:
                low, high = (b * p["scale"] for b in base[p["mesh"]])
                built.append((p["at"][0], p["at"][2], p["yaw"], low[[0, 2]], high[[0, 2]], p["at"][1] + low[1]))
        size["props"] += write(OUT / "Props" / name / "Placements", json.dumps(data, separators=(",", ":")), "utf-8")
        sets[name] = len(data["placements"])

    runs, acres = grass(places, height, color, up, built)
    size["grass"] = pack(OUT / "Grass", np.frombuffer(runs, "u1"))

    import build_world_plan  # it imports nothing from here
    plan, notes = build_world_plan.make(height)
    size["plan"] = write(OUT / "Plan", json.dumps(plan, separators=(",", ":")), "utf-8")
    print(*notes, sep="\n")

    def at(p):
        return [round(p[0] * SCALE, 1), round(p[2] * SCALE, 1), round(-p[1] * SCALE, 1)]

    game = {"zones": places["zones"], "roads": [{"id": k, "width": r["width"], "points": [at(p) + [p[3]] for p in r["points"]]} for k, r in places["roads"].items()],
            "docks": [[at(p) for p in d] for d in places["docks"]],
            "towns": [{"name": t["name"], "at": at((t["x"], t["y"], t["z"]))} for t in places["towns"]],
            "landmarks": [{"name": t["name"], "at": at((t["x"], t["y"], t["z"]))} for t in places["landmarks"]]}
    size["places"] = write(OUT / "Places", json.dumps(game, separators=(",", ":"), ensure_ascii=False), "utf-8")
    print({"characters": size, "land tiles": len(land), "props": sets, "grass, million square studs": acres})


if __name__ == "__main__":
    main()
