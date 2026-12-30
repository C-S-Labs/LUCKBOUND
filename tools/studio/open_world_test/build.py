"""Build the open world test place: the valley study with the game's own movement, camera and dev panel in it.

    python tools/studio/open_world_test/build.py <valley place folder> [--built <valley .rbxl>] [--keep] [--out <name>]

<valley place folder> holds valley.project.json, src/ and data/. It is only read. One snapshot is taken into
build/open_world/valley (about 200 MB, replacing the last one); --keep reuses the snapshot already there.
--online makes the smaller map that Roblox will take (open_world_online.rbxl): Wayhaven and the land round it.
--built names a place file already made from that folder: the build stops if any source is newer than it.
Output: build/open_world/open_world_test.rbxl. Nothing here ships; see README.md.
"""
import argparse, base64, json, math, os, pathlib, re, shutil, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "build" / "open_world"
SNAP = OUT / "valley"
PARTS = ("valley.project.json", "src", "data")
# The online map. Roblox takes places up to 100 MB, and nearly half of ours is close-up land nobody would reach. An unseen
# wall stands ROUND studs from MIDDLE (the start, the road and all of Wayhaven are inside); close-up land is kept as far
# as the best computers draw it from there. Everything beyond is still seen in its distant form.
MIDDLE, ROUND = (-450, 1200), 1000  # studs
SEEN = 290  # Valley.client.luau, LEVELS: near 230, 40 more before it is dropped, and a margin
TOWN_SEEN = 400  # the same for a town's own pieces: town 330 and 40
SQUARE, QUARTER = 128, 192  # studs across a square of close-up land and a quarter of a town
FREE_GB = 2  # what must stay free on the disk after the copy


def listing(place):
    """Every source file with its size and time: two equal listings mean nothing moved in between."""
    found = {}
    for part in PARTS:
        top = place / part
        if not top.exists():
            sys.exit(f"missing: {top}")
        files = [top] if top.is_file() else [p for p in top.rglob("*") if p.is_file()]
        for f in files:
            s = f.stat()
            found[f.relative_to(place).as_posix()] = (s.st_size, s.st_mtime_ns)
    return found


def paths(node):
    for key, value in node.items():
        if key == "$path":
            yield value
        elif isinstance(value, dict):
            yield from paths(value)


def check(place):
    """The project file, the scripts and the data must agree with each other."""
    tree = json.loads((place / "valley.project.json").read_text("utf-8"))["tree"]
    absent = [p for p in paths(tree) if not (place / p).exists()]
    if absent:
        sys.exit(f"the project names files that are not there: {absent}")
    storage = set(tree["ReplicatedStorage"])
    wanted = set()
    for script in (place / "src").glob("*.luau"):
        wanted |= set(re.findall(r'ReplicatedStorage:WaitForChild\("(\w+)"\)', script.read_text("utf-8")))
    if wanted - storage:
        sys.exit(f"the scripts wait for things the project does not hold: {sorted(wanted - storage)}")
    data = place / "data" / "walk"
    client = (place / "src" / "Valley.client.luau").read_text("utf-8")
    for name in set(re.findall(r'store:WaitForChild\("(\w+)"\)', client)):
        if not (data / name).exists():
            sys.exit(f"the scripts wait for data that is not there: walk/{name}")


def snapshot(place, built):
    before = listing(place)
    if built:
        newest = max(t for _, t in before.values())
        if newest > built.stat().st_mtime_ns:
            sys.exit(f"the valley folder has changed since {built.name} was built; it may be mid-change. Try again later.")
    check(place)
    size = sum(s for s, _ in before.values())
    if SNAP.exists():
        shutil.rmtree(SNAP)
    OUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT).free < size + FREE_GB * 2**30:
        sys.exit("not enough free disk space for the snapshot")
    SNAP.mkdir()
    for part in PARTS:
        src = place / part
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, SNAP / part)
    if listing(place) != before:
        shutil.rmtree(SNAP)
        sys.exit("the valley folder changed while it was being copied; run this again")
    (OUT / "SNAPSHOT.json").write_text(json.dumps({"from": str(place), "files": len(before), "bytes": size,
        "newest": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(max(t for _, t in before.values()) / 1e9)),
        "taken": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), "utf-8")
    print(f"snapshot: {len(before)} files, {size / 2**20:.0f} MB from {place}")


def once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f"{what}: expected the line once, found it {n} times: {old!r}")
    return text.replace(old, new)


def patch():
    """A few one-line changes, made to copies in build/open_world/patched; the snapshot stays as it was."""
    to = OUT / "patched"
    to.mkdir(exist_ok=True)
    server = (SNAP / "src" / "Valley.server.luau").read_text("utf-8")
    server = once(server, "\t\tstature(character, HEIGHT)\n",
        '\t\tstature(character, HEIGHT)\n\t\tcharacter:SetAttribute("LuckboundSized", true) -- open world test place\n',
        "Valley.server.luau")
    server = once(server, "\t\tcharacter:PivotTo(START)\n",
        "\t\tcharacter:PivotTo(START * CFrame.new((#Players:GetPlayers() - 1) % 5 * 4, 0, 0)) -- open world test place: side by side\n",
        "Valley.server.luau")
    server = once(server, "\tplayer:LoadCharacterAsync()\n",
        '\trequire(game:GetService("ReplicatedStorage"):WaitForChild("Luckbound").Util.AvatarStandard).load(player) -- open world test place: weapons fit this body\n',
        "Valley.server.luau")
    (to / "Valley.server.luau").write_text(server, "utf-8", newline="\n")
    # The study keeps its first character's root for good, so after a respawn the land would load round the old body.
    client = (SNAP / "src" / "Valley.client.luau").read_text("utf-8")
    client = once(client, 'return if typeof(fixed) == "Vector3" then fixed else root.Position\n',
        'local body = Players.LocalPlayer.Character -- open world test place: a respawned player is followed too\n'
        '\tlocal now = body and body:FindFirstChild("HumanoidRootPart") :: BasePart?\n'
        '\tif now then\n\t\troot = now\n\tend\n'
        '\treturn if typeof(fixed) == "Vector3" then fixed else root.Position\n',
        "Valley.client.luau")
    (to / "Valley.client.luau").write_text(client, "utf-8", newline="\n")
    # The study gave up on a piece of land after 1,200 frames without room, about 20 seconds.
    parcel = (SNAP / "src" / "Parcel.luau").read_text("utf-8")
    parcel = once(parcel, "\tfor _ = 1, 1200 do -- Roblox allows only so much unfinished mesh at once\n",
        "\twhile true do -- open world test place: wait for room as long as it takes\n", "Parcel.luau")
    parcel = once(parcel, "\t\ttask.wait()\n\tend\n\terror(", "\t\ttask.wait(0.05) -- each try writes a warning\n\tend\n\terror(", "Parcel.luau")
    parcel = once(parcel, '\terror("no mesh to spare")\n', "", "Parcel.luau")
    (to / "Parcel.luau").write_text(parcel, "utf-8", newline="\n")


def gap(i, j, wide):
    """From MIDDLE to the nearest edge of a square, in studs."""
    x, z = MIDDLE
    return math.hypot(max(i * wide - x, x - (i + 1) * wide, 0), max(j * wide - z, z - (j + 1) * wide, 0))


def towns():
    """The study's list of town pieces: { set: { p: [[name, ..., quarter i, quarter j, ...]] } }."""
    try:
        import zstandard
    except ImportError:
        sys.exit("--online reads packed data: python -m pip install zstandard")
    text = b"".join(p.read_bytes() for p in sorted((SNAP / "data" / "walk" / "towns").rglob("*.txt")))
    return json.loads(zstandard.ZstdDecompressor().decompressobj().decompress(base64.b64decode(text)))


def trim(storage):
    """Names what stays one by one instead of whole folders. Nothing in the snapshot is touched."""
    folder = lambda: {"$className": "Folder"}
    path = lambda p: {"$path": p.relative_to(SNAP).as_posix()}
    walk, models = SNAP / "data" / "walk", SNAP / "data" / "models"
    keep = folder()
    for part in sorted(walk.iterdir()):
        if part.name != "near":
            keep[part.stem if part.is_file() else part.name] = path(part)
    near = keep["near"] = folder()
    for square in sorted((walk / "near").iterdir()):
        i, j = map(int, square.stem.split("_"))
        if gap(i, j, SQUARE) <= ROUND + SEEN:
            near[square.stem] = path(square)
    storage["Walk"] = keep
    town = storage["Models"] = folder()
    town["far"] = path(models / "far")
    for name, pieces in towns().items():
        wanted = {p[0] for p in pieces["p"] if gap(p[6], p[7], QUARTER) <= ROUND + TOWN_SEEN}
        if wanted:
            group = town[name] = folder()
            for piece in sorted((models / name).iterdir()):
                if piece.stem in wanted:
                    group[piece.stem] = path(piece)
            if len(group) - 1 != len(wanted):
                sys.exit(f"{name}: {len(wanted)} pieces wanted, {len(group) - 1} found")
    x, z = MIDDLE
    storage["OnlineEdge"] = {"$className": "Vector3Value", "$properties": {"Value": [x, ROUND, z]}}
    print(f"online map: {len(near) - 1} squares of close-up land, {len(town) - 2} sets of town pieces")


def project(online):
    p = json.loads((SNAP / "valley.project.json").read_text("utf-8"))
    p["name"] = "OpenWorldOnline" if online else "OpenWorldTest"
    if online:
        trim(p["tree"]["ReplicatedStorage"])

    def rebase(node):
        for key, value in node.items():
            if key == "$path":
                node[key] = "valley/" + value
            elif isinstance(value, dict):
                rebase(value)
    rebase(p["tree"])
    repo = lambda path: os.path.relpath(REPO / path, OUT).replace("\\", "/")
    boot = lambda name: repo(f"tools/studio/open_world_test/boot/{name}")
    storage = p["tree"]["ReplicatedStorage"]
    storage["Parcel"] = {"$path": "patched/Parcel.luau"}
    storage["Luckbound"] = {"$path": repo("src/shared")}
    first = p["tree"].setdefault("ReplicatedFirst", {"$className": "ReplicatedFirst"})
    first["Clips"] = {"$path": boot("Clips.client.luau"), "LuckboundAnimations": {"$path": repo("assets/rbxm/shared_place_animations.rbxm")}}
    scripts = p["tree"]["StarterPlayer"]["StarterPlayerScripts"]
    del scripts["WorldCamera"]  # the game's CameraController does this
    scripts["Valley"] = {"$path": "patched/Valley.client.luau"}
    scripts["LuckboundClient"] = {
        "$path": boot("OpenWorld.client.luau"),
        "KeyList": {"$path": boot("KeyList.luau")},
        "TryKeys": {"$path": boot("TryKeys.luau")},
        "SlowWalk": {"$path": boot("SlowWalk.luau")},
        "Controllers": {"$path": repo("src/client/Controllers")},
        "UI": {"$path": repo("src/client/UI")},
    }
    server = p["tree"]["ServerScriptService"]
    server["Valley"] = {"$path": "patched/Valley.server.luau"}
    server["LuckboundServer"] = {"$path": boot("OpenWorld.server.luau"), "Systems": {"$path": repo("src/server/Systems")}}
    to = OUT / ("open_world_online.project.json" if online else "open_world_test.project.json")
    to.write_text(json.dumps(p, indent=1), "utf-8")
    return to


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("place", type=pathlib.Path, nargs="?")
    a.add_argument("--built", type=pathlib.Path)
    a.add_argument("--keep", action="store_true")
    a.add_argument("--online", action="store_true", help="the smaller map, for a private test on Roblox")
    a.add_argument("--out", help="another file name, while Studio has the usual one open")
    a = a.parse_args()
    if a.keep:
        if not SNAP.exists():
            sys.exit("there is no snapshot to keep yet")
        check(SNAP)
    elif a.place:
        snapshot(a.place, a.built)
    else:
        sys.exit("give the valley place folder, or --keep")
    patch()
    began = time.time()
    place = OUT / (a.out or ("open_world_online.rbxl" if a.online else "open_world_test.rbxl"))
    subprocess.run(["rojo", "build", str(project(a.online)), "-o", str(place)], check=True)
    print(f"{place} {place.stat().st_size / 2**20:.0f} MB, rojo {time.time() - began:.0f} s")


main()
