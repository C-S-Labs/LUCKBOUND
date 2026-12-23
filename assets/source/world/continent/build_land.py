"""Model the continent's visible land as flat-shaded mesh tiles, one biome at a time.

    python tools/run_blender.py -b --factory-startup --python assets/source/world/continent/build_land.py -- --biome Frostveil
    ... -- --biome Frostveil --render        (review pictures too)
    ... -- --tiles 7,3 8,3 --render --no-export      (x,z as in the tile names, 0 to 15)

    ... -- --all                             (every tile, one .blend)

Reads the survey beside this file and in ../entrances, and each biome's shape and colours from biomes/<biome>.py. Writes
<biome>_land.blend here, one FBX per tile in assets/export/world/land/ with report.json, and each tile's plain mesh in
tools/studio/world/land/ (not committed) for the Studio preview. Nothing is uploaded. Design: docs/world/OPEN_WORLD.md, "The continent".

1 Blender unit is 1 stud. Blender X, Y, Z are Roblox X, -Z, Y. Every function below works in Roblox axes.

A tile covers 1,024 studs. Its border points depend only on the world position, so any two tiles meet exactly, whichever
biome or session made them. Inside, points go where the shape needs them, up to MAX_TRIS.
"""
import argparse, importlib, json, math, pathlib, sys, time
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "tools"), str(HERE)]
sys.dont_write_bytecode = True
from build_world import freedom  # noqa: E402  the ground that must keep its surveyed height
from land_tools import Faces, Spot, noise, ramp, rgb  # noqa: E402

SCALE, GRID, CELL, HALF = 16, 513, 32, 8192
TILE, FINE, EDGE = 1024, 8, 16
MAX_TRIS = 9000  # the project cap is 10,000 with the skirt
SKIRT = 30       # border walls going down, so no gap shows if Roblox simplifies two tiles differently
DROP = -24       # faces wholly below this are left to the sea floor

BIOMES = ["Verdant Valley", "Ethereal Scape", "Frostveil", "Stormreach", "Emberfall", "Sunscar", "Azure Coast", "Hollowfen"]
SEABED = 0xC9BE94
LAND = [importlib.import_module(f"biomes.{name.lower().replace(' ', '_')}") for name in BIOMES]


# ---------------------------------------------------------------- survey
class Survey:
    def __init__(self):
        ground = np.load(HERE.parent / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1]
        self.h = ground.astype(np.float64) * SCALE / 100
        surface = np.load(HERE / "surface.npz", allow_pickle=False)
        biome = surface["biome"][::-1]
        self.places = json.loads((HERE / "places.json").read_text(encoding="utf-8"))
        sites = json.loads((HERE.parent / "entrances/sites.json").read_text(encoding="utf-8"))
        self.free = freedom(self.places, sites["paths"])[::-1] / 255
        self.biome = biome
        # Soft biome weights: the ground shape changes gradually across a border instead of stepping.
        hot = np.stack([(biome == k).astype(np.float64) for k in range(8)])
        pad = np.pad(hot, ((0, 0), (2, 2), (2, 2)), mode="edge")
        self.weight = sum(pad[:, 2 + a:2 + a + GRID, 2 + b:2 + b + GRID] for a in range(-2, 3) for b in range(-2, 3)) / 25
        segs = []
        for road in self.places["roads"].values():
            pts = road["points"]
            for p, q in zip(pts, pts[1:]):
                if p[3] == 0 or q[3] == 0:
                    segs.append([p[0] * SCALE, -p[1] * SCALE, p[2] * SCALE, q[0] * SCALE, -q[1] * SCALE, q[2] * SCALE, road["width"] / 2])
        self.segs = np.array(segs)

    @staticmethod
    def cell(x, z):
        u = np.clip((x + HALF) / CELL, 0, GRID - 1.001)
        v = np.clip((z + HALF) / CELL, 0, GRID - 1.001)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        return i, j, u - i, v - j

    def bilinear(self, grid, x, z):
        i, j, a, b = self.cell(x, z)
        return (grid[..., j, i] * (1 - a) + grid[..., j, i + 1] * a) * (1 - b) + (grid[..., j + 1, i] * (1 - a) + grid[..., j + 1, i + 1] * a) * b

    def surveyed(self, x, z):
        """The two triangles per cell the entrance sites were surveyed on."""
        i, j, a, s = self.cell(x, z)
        b, h = 1 - s, self.h
        return (1 - np.maximum(a, b)) * h[j + 1, i] + np.minimum(a, b) * h[j, i + 1] + np.maximum(a - b, 0) * h[j + 1, i + 1] + np.maximum(b - a, 0) * h[j, i]

    def smooth(self, x, z):
        """Same heights at every survey point, curved between them, so the 32-stud grid never shows."""
        i, j, a, b = self.cell(x, z)

        def w(t):
            return (-t + 2 * t ** 2 - t ** 3) / 2, (2 - 5 * t ** 2 + 3 * t ** 3) / 2, (t + 4 * t ** 2 - 3 * t ** 3) / 2, (t ** 3 - t ** 2) / 2
        wa, wb, out = w(a), w(b), 0
        for m in range(4):
            jj = np.clip(j + m - 1, 0, GRID - 1)
            for n in range(4):
                out = out + self.h[jj, np.clip(i + n - 1, 0, GRID - 1)] * wa[n] * wb[m]
        return out

    def road(self, x, z):
        """Distance past the road edge (negative on the road), and the road's height there."""
        past, level = np.full(x.shape, 1e9), np.zeros(x.shape)
        s = self.segs
        near = (np.maximum(s[:, 0], s[:, 3]) > x.min() - 120) & (np.minimum(s[:, 0], s[:, 3]) < x.max() + 120) \
            & (np.maximum(s[:, 1], s[:, 4]) > z.min() - 120) & (np.minimum(s[:, 1], s[:, 4]) < z.max() + 120)
        for ax, az, ay, bx, bz, by, half in s[near]:
            dx, dz = bx - ax, bz - az
            t = np.clip(((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-6), 0, 1)
            d = np.hypot(x - ax - t * dx, z - az - t * dz) - half
            hit = d < past
            past = np.where(hit, d, past)
            level = np.where(hit, ay + t * (by - ay), level)
        return past, level


# ---------------------------------------------------------------- shape and colour: each biome's own file says how
def shape(s, x, z):
    exact, base = s.surveyed(x, z), s.smooth(x, z)
    keep = np.clip(s.bilinear(s.free, x, z), 0, 1)
    free = keep * ramp((base - 6) / 34)
    d = 28
    gx, gz = (s.smooth(x + d, z) - s.smooth(x - d, z)) / (2 * d), (s.smooth(x, z + d) - s.smooth(x, z - d)) / (2 * d)
    slope = np.hypot(gx, gz)
    weight, h = s.bilinear(s.weight, x, z), np.zeros(x.shape)
    for k, biome in enumerate(LAND):
        here = weight[k] > 1e-6
        if here.any():
            h[here] += weight[k][here] * biome.relief(Spot(x[here], z[here], base[here], slope[here]))
    land = np.where(base < 6, base, np.maximum(base + (h - base) * free, 4))
    land = exact + (land - exact) * keep
    past, level = s.road(x, z)
    return level + (land - level) * ramp(past / 22)


# ---------------------------------------------------------------- tiles
def seam(along, fixed):
    """How far a tile border wanders at this point, so no straight line crosses the snow. Zero at the corners."""
    t = (along / TILE) % 1
    return noise(along, np.full_like(along, fixed * 1.7), 150, 31.0) * 70 * np.minimum(1, np.minimum(t, 1 - t) * 5)


def border(tx, tz):
    """Counter-clockwise ring in (x, -z)."""
    n = np.arange(0, TILE, EDGE, dtype=np.float64)
    x0, x1, z0, z1 = tx * TILE, (tx + 1) * TILE, tz * TILE, (tz + 1) * TILE
    ax, az = x0 + n, z0 + n
    bx, bz = x1 - n, z1 - n
    south = np.stack([ax, z1 + seam(ax, z1)], 1)
    east = np.stack([x1 + seam(bz, x1 + 0.5), bz], 1)
    north = np.stack([bx, z0 + seam(bx, z0)], 1)
    west = np.stack([x0 + seam(az, x0 + 0.5), az], 1)
    return np.concatenate([south, east, north, west])


def inside(p, ring, margin):
    """Points in the ring and at least margin from it."""
    x, z = p[:, 0], p[:, 1]
    a, b = ring, np.roll(ring, -1, 0)
    hit = np.zeros(len(p), bool)
    far = np.full(len(p), 1e9)
    for (ax, az), (bx, bz) in zip(a, b):
        cross = (az > z) != (bz > z)
        if az != bz:
            hit ^= cross & (x < (bx - ax) * (z - az) / (bz - az) + ax)
        far = np.minimum(far, np.hypot(x - ax, z - az))
    return hit & (far > margin)


def build_tile(s, tx, tz):
    ring = border(tx, tz)
    n = int(TILE / FINE) + 20
    gi, gj = np.meshgrid(np.arange(n) + int(tx * TILE / FINE) - 10, np.arange(n) + int(tz * TILE / FINE) - 10)
    fx, fz = gi.ravel() * float(FINE), gj.ravel() * float(FINE)
    fine = np.stack([fx + noise(fx + 3.3, fz + 1.1, 11, 41.0) * 5, fz + noise(fx + 7.7, fz + 5.5, 11, 43.0) * 5], 1)
    good = inside(fine, ring, 7)
    fine, start = fine[good], ((gi.ravel() % 6 == 0) & (gj.ravel() % 6 == 0))[good]
    # Both edges and the middle of every road, so its outline is clean.
    lines = []
    for ax, az, _, bx, bz, _, half in s.segs:
        if max(ax, bx) < tx * TILE - 90 or min(ax, bx) > (tx + 1) * TILE + 90 or max(az, bz) < tz * TILE - 90 or min(az, bz) > (tz + 1) * TILE + 90:
            continue
        run = math.hypot(bx - ax, bz - az)
        if run > 0.01:
            nx, nz = -(bz - az) / run, (bx - ax) / run
            lines += [(ax + nx * k, az + nz * k) for k in (-half, half)]
    chosen = [ring, fine[start]]
    if lines:
        kept, seen = [], set()
        lines = np.array(lines)
        for p in lines[inside(lines, ring, 7)]:
            key = (round(p[0] / 13), round(p[1] / 13))
            if key not in seen:
                seen.add(key)
                kept.append(p)
        if kept:
            kept = np.array(kept)
            # Starting points too near a road edge would notch it.
            base = chosen[1]
            gap = np.min(np.hypot(base[:, None, 0] - kept[None, :, 0], base[:, None, 1] - kept[None, :, 1]), 1)
            chosen = [ring, kept, base[gap > 14]]
    pts = np.concatenate(chosen)
    target = shape(s, fine[:, 0], fine[:, 1])
    past, _ = s.road(fine[:, 0], fine[:, 1])
    ring_face = [list(range(len(ring)))]
    used = np.zeros(len(fine), bool)
    for step in range(24):
        y = shape(s, pts[:, 0], pts[:, 1])
        out = delaunay_2d_cdt([Vector((p[0], -p[1])) for p in pts], [], ring_face, 1, 1e-4)
        tri = np.array([f for f in out[2] if len(f) == 3])
        # The solver may reorder points: map its points back to ours.
        order = np.array([o[0] for o in out[3]])
        tri = order[tri]
        if len(tri) >= MAX_TRIS or step == 23:
            break
        tree = BVHTree.FromPolygons([(p[0], -p[1], v) for p, v in zip(pts, y)], tri.tolist(), all_triangles=True)
        err, face = np.zeros(len(fine)), np.full(len(fine), -1)
        for k in np.nonzero(~used)[0]:
            hit = tree.ray_cast(Vector((fine[k, 0], -fine[k, 1], 4000)), Vector((0, 0, -1)))
            if hit[0] is not None:
                err[k], face[k] = abs(hit[0].z - target[k]), hit[2]
        # Rock may stray further than ground people walk on. Nothing new goes on a road or under the sea.
        # Error is measured square to the face: measured straight down, cliffs would take every triangle.
        up = tree_normals(pts, y, tri)[face, 2]
        err *= up
        allow = np.where(up > 0.8, 1.1, 3.2)
        score = np.where((face >= 0) & (past > 6) & (target > DROP) & (err > allow), err / allow, 0)
        ranked = np.argsort(-score)
        ranked = ranked[score[ranked] > 0]
        if not len(ranked):
            break
        _, first = np.unique(face[ranked], return_index=True)  # the worst point of each face
        room = max(1, (MAX_TRIS - len(tri)) // 2)
        add = ranked[np.sort(first)][:room]
        used[add] = True
        pts = np.concatenate([pts, fine[add]])
    y = shape(s, pts[:, 0], pts[:, 1])
    left = float(np.percentile(err[(target > 0)], 95)) if step else 0
    return pts, y, tri, len(ring), left


def tree_normals(pts, y, tri):
    v = np.stack([pts[:, 0], -pts[:, 1], y], 1)
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def paint(s, pts, y, tri):
    n = tree_normals(pts, y, tri)
    x, z, h = pts[tri, 0].mean(1), pts[tri, 1].mean(1), y[tri].mean(1)
    i = np.clip(np.round((x + noise(x, z, 90, 1.3) * 110 + HALF) / CELL).astype(int), 0, GRID - 1)
    j = np.clip(np.round((z + noise(x, z, 90, 9.4) * 110 + HALF) / CELL).astype(int), 0, GRID - 1)
    kind, up, col = s.biome[j, i], n[:, 2], np.zeros((len(tri), 3))
    past, _ = s.road(x, z)
    for k, biome in enumerate(LAND):
        here = kind == k
        if not here.any():
            continue
        f = Faces(x[here], z[here], h[here], up[here])
        c = biome.paint(f)
        c[~f.rock & (f.h < 26 + noise(f.x, f.z, 50, 3.1) * 14)] = rgb(biome.BEACH)
        c[f.h < -4] = rgb(SEABED)
        c[past[here] < 0] = rgb(biome.ROAD)
        col[here] = c
    # A touch of variation per face keeps neighbouring facets apart.
    spot = np.sin(x * 12.9898 + z * 78.233) * 43758.5453
    return np.clip(col * (1 + ((spot - np.floor(spot)) - 0.5)[:, None] * 0.05), 0, 1)


def add_mesh(name, s, pts, y, tri, rim):
    col = paint(s, pts, y, tri)
    keep = y[tri].max(1) > DROP
    tri, col = tri[keep], col[keep]
    # Skirt under every border edge that still carries land.
    owner = {}
    for f, t in enumerate(tri):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if t[a] < rim and t[b] < rim:
                owner[(int(t[a]), int(t[b]))] = f
    verts = np.stack([pts[:, 0], -pts[:, 1], y], 1)
    low, extra, faces, shades = {}, [], tri.tolist(), col.tolist()
    for (a, b), f in owner.items():
        if (b - a) % rim not in (1, rim - 1):
            continue
        for k in (a, b):
            if k not in low:
                low[k] = len(verts) + len(extra)
                extra.append(verts[k] - (0, 0, SKIRT))
        faces += [[b, a, low[a]], [b, low[a], low[b]]]
        shades += [shades[f]] * 2
    if extra:
        verts = np.concatenate([verts, np.array(extra)])
    faces, shades = np.array(faces), np.array(shades)
    used, faces = np.unique(faces, return_inverse=True)
    verts, faces = verts[used], faces.reshape(-1, 3)
    centre = np.array([(verts[:, k].min() + verts[:, k].max()) / 2 for k in range(3)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((verts - centre).tolist(), [], faces.tolist())
    layer = mesh.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    rgba = np.ones((len(faces) * 3, 4), np.float32)
    rgba[:, :3] = np.repeat(shades, 3, 0)
    layer.data.foreach_set("color_srgb", rgba.ravel())
    mesh.polygons.foreach_set("use_smooth", np.zeros(len(faces), bool))
    mesh.materials.append(material())
    obj = bpy.data.objects.new(name, mesh)
    obj.location = centre
    bpy.context.scene.collection.objects.link(obj)
    return obj


def material():
    mat = bpy.data.materials.get("Land")
    if not mat:
        mat = bpy.data.materials.new("Land")
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 1
        bsdf.inputs["Specular IOR Level"].default_value = 0
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------- output
def export(objs, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for obj in objs:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        place = obj.location.copy()
        obj.location = (0, 0, 0)
        bpy.ops.export_scene.fbx(
            filepath=str(folder / f"{obj.name}.fbx"), use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="FACE",
            colors_type="SRGB", add_leaf_bones=False, bake_anim=False)
        obj.location = place


def render_views(views, folder):
    """Views map a name to (Roblox camera position, target)."""
    scene = bpy.context.scene
    engines = {e.identifier for e in type(scene.render).bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.52, 0.80, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, 0.01
    sun.data.color = (1, 0.96, 0.88)
    sun.rotation_euler = (math.radians(48), 0, math.radians(38))
    scene.collection.objects.link(sun)
    sea = bpy.data.materials.new("Sea")
    sea.use_nodes = True
    sea.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.16, 0.26, 1)
    bpy.ops.mesh.primitive_plane_add(size=40000)
    bpy.context.object.name = "Sea"
    bpy.context.object.data.materials.append(sea)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.sensor_fit, cam.data.angle = "VERTICAL", math.radians(70)
    cam.data.clip_start, cam.data.clip_end = 1, 40000
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, (at, to) in views.items():
        a, b = Vector((at[0], -at[2], at[1])), Vector((to[0], -to[2], to[1]))
        cam.location, cam.rotation_euler = a, (b - a).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(folder / f"{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--biome", default="Frostveil", choices=BIOMES)
    ap.add_argument("--tiles", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--render", metavar="FOLDER", nargs="?", const=str(HERE / "previews"))
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = Survey()
    kind, slug = BIOMES.index(args.biome), "continent" if args.all else args.biome.lower().replace(" ", "_")
    if args.tiles:
        tiles = [tuple(int(v) - 8 for v in t.split(",")) for t in args.tiles]
    else:
        land = (args.all | (s.biome == kind)) & (s.h > 0)
        n = TILE // CELL
        tiles = [(i - 8, j - 8) for j in range(16) for i in range(16) if land[j * n:(j + 1) * n + 1, i * n:(i + 1) * n + 1].any()]
    objs, rows, began = [], [], time.time()
    for tx, tz in tiles:
        pts, y, tri, rim, left = build_tile(s, tx, tz)
        obj = add_mesh(f"land_x{tx + 8:02}_z{tz + 8:02}", s, pts, y, tri, rim)
        count = len(obj.data.polygons)
        assert 0 < count < 10000, (obj.name, count)
        objs.append(obj)
        rows.append({"tile": obj.name, "triangles": count, "center": [round(v, 3) for v in (obj.location.x, obj.location.z, -obj.location.y)],
                     "size": [round(v, 3) for v in (obj.dimensions.x, obj.dimensions.z, obj.dimensions.y)], "error95": round(left, 2)})
        print("LAND", rows[-1], f"{time.time() - began:.0f}s", flush=True)
    print("LAND total", len(rows), "tiles", sum(r["triangles"] for r in rows), "triangles")
    if not args.no_export:
        out = ROOT / "assets/export/world/land"
        export(objs, out)
        report = out / "report.json"
        known = {r["tile"]: r for r in json.loads(report.read_text(encoding="utf-8"))} if report.exists() else {}
        known.update({r["tile"]: r for r in rows})
        report.write_text("[\n" + ",\n".join(json.dumps(known[k]) for k in sorted(known)) + "\n]\n", encoding="utf-8", newline="\n")
        cache = ROOT / "tools/studio/world/land"
        cache.mkdir(parents=True, exist_ok=True)
        for obj in objs:
            mesh = obj.data
            v, f, c = np.zeros(len(mesh.vertices) * 3), np.zeros(len(mesh.polygons) * 3, np.int32), np.zeros(len(mesh.polygons) * 12, np.float32)
            mesh.vertices.foreach_get("co", v)
            mesh.polygons.foreach_get("vertices", f)
            mesh.color_attributes["Col"].data.foreach_get("color_srgb", c)
            v = v.reshape(-1, 3) + np.array(obj.location)
            # Roblox axes. Faces stay counter-clockwise seen from outside.
            np.savez_compressed(cache / f"{obj.name}.npz", vertices=np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype(np.float32),
                                faces=f.reshape(-1, 3), colors=np.round(c.reshape(-1, 3, 4)[:, 0, :3] * 255).astype(np.uint8))
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"{slug}_land.blend"), compress=True)
    if args.render:
        pathlib.Path(args.render).mkdir(parents=True, exist_ok=True)
        render_views(LAND[kind].VIEWS, pathlib.Path(args.render))


if __name__ == "__main__":
    main()
