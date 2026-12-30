"""Build the open world test place: the valley study with the game's own movement, camera and dev panel in it.

    python tools/studio/open_world_test/build.py <valley place folder> [--built <valley .rbxl>] [--keep] [--out <name>]

<valley place folder> holds valley.project.json, src/ and data/. It is only read. One snapshot is taken into
build/open_world/valley (about 200 MB, replacing the last one); --keep reuses the snapshot already there.
--built names a place file already made from that folder: the build stops if any source is newer than it.
Output: build/open_world/open_world_test.rbxl. Nothing here ships; see README.md.
"""
import argparse, json, os, pathlib, re, shutil, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "build" / "open_world"
SNAP = OUT / "valley"
PARTS = ("valley.project.json", "src", "data")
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
    """Two one-line changes, made to copies in build/open_world/patched; the snapshot stays as it was."""
    to = OUT / "patched"
    to.mkdir(exist_ok=True)
    server = (SNAP / "src" / "Valley.server.luau").read_text("utf-8")
    server = once(server, "\t\tstature(character, HEIGHT)\n",
        '\t\tstature(character, HEIGHT)\n\t\tcharacter:SetAttribute("LuckboundSized", true) -- open world test place\n',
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


def project():
    p = json.loads((SNAP / "valley.project.json").read_text("utf-8"))
    p["name"] = "OpenWorldTest"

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
    storage["Luckbound"] = {"$path": repo("src/shared")}
    storage["LuckboundAnimations"] = {"$path": repo("assets/rbxm/animations")}
    scripts = p["tree"]["StarterPlayer"]["StarterPlayerScripts"]
    del scripts["WorldCamera"]  # the game's CameraController does this
    scripts["Valley"] = {"$path": "patched/Valley.client.luau"}
    scripts["LuckboundClient"] = {
        "$path": boot("OpenWorld.client.luau"),
        "KeyList": {"$path": boot("KeyList.luau")},
        "FeelChoices": {"$path": boot("FeelChoices.luau")},
        "PracticeSwing": {"$path": boot("PracticeSwing.luau")},
        "Controllers": {"$path": repo("src/client/Controllers")},
        "UI": {"$path": repo("src/client/UI")},
    }
    server = p["tree"]["ServerScriptService"]
    server["Valley"] = {"$path": "patched/Valley.server.luau"}
    server["LuckboundServer"] = {"$path": boot("OpenWorld.server.luau"), "Systems": {"$path": repo("src/server/Systems")}}
    to = OUT / "open_world_test.project.json"
    to.write_text(json.dumps(p, indent=1), "utf-8")
    return to


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("place", type=pathlib.Path, nargs="?")
    a.add_argument("--built", type=pathlib.Path)
    a.add_argument("--keep", action="store_true")
    a.add_argument("--out", default="open_world_test.rbxl", help="another file name, while Studio has the usual one open")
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
    place = OUT / a.out
    subprocess.run(["rojo", "build", str(project()), "-o", str(place)], check=True)
    print(f"{place} {place.stat().st_size / 2**20:.0f} MB, rojo {time.time() - began:.0f} s")


main()
