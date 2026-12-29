"""Shared builders for the open world's flat-shaded models: towns, landmarks, bridges, trees and rocks.

A set is one script in this folder. It makes a Set, adds meshes built from Shape, places them, then calls finish():

    from prop_tools import Set, Shape
    kit = Set("rimeford")
    hut = Shape()
    hut.box((0, 5, 0), (16, 10, 12), 0x7B88A3)
    hut.gable((0, 10, 0), (18, 7, 14), 0x5F6B86)
    kit.mesh("RF_HUT", hut)                      # one MeshPart, under 10,000 triangles
    kit.place("RF_HUT", x, z, yaw=30)            # stands on the finished land there
    kit.finish()

Anything that will ever move, glow, burn, flow or change colour is its OWN mesh, never baked into the building:

    kit.mesh("RF_PIT", pit)
    kit.mesh("RF_PIT_FIRE_GLOW", flames, solid=False, anim="Flicker", effect="Fire")   # _GLOW makes it Neon
    kit.mesh("FM_SAILS", sails, solid=False, anim="Roll")                              # turns about its own Z, at pivot
    kit.fit("RF_PIT", "RF_PIT_FIRE_GLOW", at=(0, 1.5, 0))    # before place(): goes along with every RF_PIT placed

anim is one of the game's own motions (PropCore.ANIMS, src/shared/Core/PropCore.luau). pivot is the point it turns or rocks
about, in the mesh's own axes (default: its origin). effect names what plays on it (EFFECTS below), at the point `emit`
(default: the middle of the mesh). placements.json carries all of it; the game reads it and no model has to change.

Shops and anything else that shows goods are kept in pieces too: frame, counter, awning, sign, shelves and pedestals apart,
and each spot where an item can stand marked with show(), holding a plain stand-in until real items exist:

    kit.show("WH_STALL", "SHELF_1", at=(-2, 4, 0), size=(1.6, 1.6, 1.4), stand_in="STAND_IN_BOX")

The land is levelled under each building and banked against its walls: see plots.py for seat="plot" and seat="free".

Run: python tools/run_blender.py -b --factory-startup --python assets/source/world/props/<set>.py -- [--render FOLDER] [--no-export]

Everything here is in Roblox axes and studs: X, Y up, Z. Yaw is in degrees, as CFrame.Angles(0, yaw, 0). A shape's origin is
the middle of its footprint at ground level. Colours are per face; there are no textures and no smooth shading.
Writes assets/export/world/props/<set>/*.fbx and placements.json, assets/source/world/props/<set>.blend, and plain meshes in
tools/studio/world/props/<set>/ (not committed) for the Studio preview. Nothing is uploaded.
"""
import argparse, json, math, pathlib, re, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "assets/source/world/continent")]
_survey = _ground = None
ANIMS = set(re.findall(r"^\t(\w+) = true", (ROOT / "src/shared/Core/PropCore.luau").read_text(encoding="utf-8"), re.M))
EFFECTS = {
    "Fire": "flames and a warm flickering light", "Embers": "sparks drifting up", "Smoke": "a slow grey column",
    "Steam": "short white puffs", "Lamp": "a steady light, brighter at night", "Glow": "brightness rises and falls",
    "Water": "a still surface that shimmers", "Flow": "running water", "Fall": "falling water with spray at the foot",
    "Mist": "low drifting haze", "Motes": "fireflies, pollen or magic dust", "Snow": "powder blown off an edge",
    "Lightning": "a rare arc or flash",
}


# Roblox's own materials: nothing to upload. A sample for the owner (props/city_wayhaven_garden.py); the house style is still flat colour.
SURFACES = {"Brick", "Cobblestone", "Fabric", "Foil", "Glass", "Granite", "Grass", "Ground", "LeafyGrass", "Limestone", "Marble", "Metal", "Mud", "Pavement",
            "Plaster", "Rock", "RoofShingles", "Sand", "Sandstone", "Slate", "Wood", "WoodPlanks"}
LAND_TILES = ROOT / "tools/studio/world/land"


class Ground:
    """The finished land as players see it, read from the exported tiles."""

    def __init__(self):
        self.trees = {}

    def tree(self, tx, tz):
        if (tx, tz) not in self.trees:
            f = LAND_TILES / f"land_x{tx + 8:02}_z{tz + 8:02}.npz"
            d = np.load(f) if f.exists() else None
            self.trees[tx, tz] = BVHTree.FromPolygons(d["vertices"].tolist(), d["faces"].tolist(), all_triangles=True) if d else None
        return self.trees[tx, tz]

    def height(self, x, z):
        tx, tz, best = int(x // 1024), int(z // 1024), None
        for a in {0, -1 if x % 1024 < 80 else 0, 1 if x % 1024 > 944 else 0}:  # tile borders wander
            for b in {0, -1 if z % 1024 < 80 else 0, 1 if z % 1024 > 944 else 0}:
                tree = self.tree(tx + a, tz + b)
                hit = tree.ray_cast(Vector((x, 4000, z)), Vector((0, -1, 0)))[0] if tree else None
                if hit is not None and (best is None or hit.y > best):
                    best = hit.y
        return best


def ground(x, z):
    """Land height at one point, on the exported land itself, so what stands there touches it. Under water, or before the land
    is built, it comes from the formula, which is about a stud off and slow. Export props after the land, never before."""
    global _survey, _ground
    import build_land
    _survey = _survey or build_land.Survey()
    _ground = _ground or Ground()
    found = _ground.height(float(x), float(z))
    if found is not None:
        return found
    return float(build_land.shape(_survey, np.array([float(x)]), np.array([float(z)]))[0])


def lots(town):
    """The building lots of one town, nearest the middle first: x, z, yaw, wide, deep, from_middle. A lot's +Z side faces its
    street. Made by town_plan.py."""
    plans = json.loads((ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8"))
    return next(t["lots"] for t in plans if t["name"].lower().replace(" ", "_") == town)


def turn(p, yaw):
    a = math.radians(yaw)
    return np.array([p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a)])


class Shape:
    def __init__(self):
        self.verts, self.faces, self.colors = [], [], []

    def poly(self, points, faces, color):
        """Points in Roblox axes; faces counter-clockwise seen from outside. color is one hex value or one per face."""
        n = len(self.verts)
        self.verts += [tuple(map(float, p)) for p in points]
        self.faces += [tuple(n + i for i in f) for f in faces]
        self.colors += [color] * len(faces) if isinstance(color, int) else list(color)
        return self

    def hull(self, points, color):
        """Closed convex solid round the points."""
        import bmesh
        bm = bmesh.new()
        for p in points:
            bm.verts.new((p[0], -p[2], p[1]))
        out = bmesh.ops.convex_hull(bm, input=list(bm.verts))
        bmesh.ops.delete(bm, geom=list({g for g in out["geom_interior"] + out["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.verts.index_update()
        self.poly([(v.co.x, v.co.z, -v.co.y) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], color)
        bm.free()
        return self

    def box(self, centre, size, color, yaw=0, pitch=0, roll=0, top=1.0):
        """top below 1 tapers the upper face."""
        pts = []
        for sy in (-1, 1):
            k = top if sy > 0 else 1
            for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                pts.append((sx * size[0] / 2 * k, sy * size[1] / 2, sz * size[2] / 2 * k))
        return self.hull(self._set(pts, centre, yaw, pitch, roll), color)

    def gable(self, base, size, color, yaw=0):
        """Roof prism standing on base, ridge along X."""
        w, h, d = size[0] / 2, size[1], size[2] / 2
        return self.hull(self._set([(-w, 0, -d), (w, 0, -d), (w, 0, d), (-w, 0, d), (-w, h, 0), (w, h, 0)], base, yaw), color)

    def cylinder(self, base, radius, height, color, sides=8, top=None, yaw=0, pitch=0, roll=0):
        """Stands on base. top is the upper radius: 0 makes a cone."""
        top = radius if top is None else top
        ring = [2 * math.pi * k / sides for k in range(sides)]
        pts = [(math.cos(a) * radius, 0, math.sin(a) * radius) for a in ring]
        pts += [(math.cos(a) * top, height, math.sin(a) * top) for a in ring] if top else [(0, height, 0)]
        return self.hull(self._set(pts, base, yaw, pitch, roll), color)

    def rock(self, centre, size, color, seed=0, points=14):
        """Irregular convex boulder."""
        r = np.random.default_rng(seed)
        d = r.normal(size=(points, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        return self.hull([np.array(centre) + p * np.array(size) / 2 * r.uniform(0.75, 1) for p in d], color)

    def beam(self, a, b, thick, color, sides=4):
        """Straight post or rail between two points."""
        a, b = np.array(a, float), np.array(b, float)
        axis = (b - a) / np.linalg.norm(b - a)
        side = np.cross(axis, (0, 1, 0) if abs(axis[1]) < 0.95 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, axis)
        ring = [math.pi / sides + 2 * math.pi * k / sides for k in range(sides)]
        r = thick / 2 / math.cos(math.pi / sides)
        return self.hull([p + side * math.cos(t) * r + up * math.sin(t) * r for p in (a, b) for t in ring], color)

    def add(self, other, at=(0, 0, 0), yaw=0, scale=1.0):
        n = len(self.verts)
        self.verts += [tuple(turn(np.array(v) * scale, yaw) + np.array(at)) for v in other.verts]
        self.faces += [tuple(n + i for i in f) for f in other.faces]
        self.colors += other.colors
        return self

    @staticmethod
    def _set(points, at, yaw=0, pitch=0, roll=0):
        p, r = math.radians(pitch), math.radians(roll)
        out = []
        for x, y, z in points:
            y, z = y * math.cos(p) - z * math.sin(p), y * math.sin(p) + z * math.cos(p)
            x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
            out.append(turn((x, y, z), yaw) + np.array(at, float))
        return out


class Set:
    def __init__(self, name):
        ap = argparse.ArgumentParser()
        ap.add_argument("--render")
        ap.add_argument("--no-export", action="store_true")
        self.args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
        self.grade = None  # grade(colour, mesh name) -> colour: one scheme over everything in a set
        self.name, self.meshes, self.placements, self.views, self.fitted = name, {}, [], {}, {}
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def mesh(self, name, shape, solid=True, anim=None, effect=None, pivot=(0, 0, 0), emit=None, seat=None, surface=None, smooth=None, clear=0):
        """solid is False for leaves, cloth and other things players pass through. The rest: see the top of this file.
        surface is one of SURFACES, for the whole mesh; its colours still show. smooth rounds off every edge flatter than that many degrees.
        clear is how see-through it is, from 0 to 1."""
        assert surface is None or surface in SURFACES, (name, surface, sorted(SURFACES))
        assert anim is None or anim in ANIMS, (name, anim, sorted(ANIMS))
        assert effect is None or effect in EFFECTS, (name, effect, sorted(EFFECTS))
        assert np.isfinite(np.array(shape.verts, float)).all(), (name, "a corner has no position")
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, -z, y) for x, y, z in shape.verts], [], shape.faces)
        layer = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        rgba = []
        for f, c in zip(shape.faces, shape.colors if self.grade is None else [self.grade(c, name) for c in shape.colors]):
            rgba += [(c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255, 1.0] * len(f)
        layer.data.foreach_set("color_srgb", rgba)
        me.materials.append(self._material())
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        obj.hide_render = True
        me.calc_loop_triangles()
        count = len(me.loop_triangles)
        assert 0 < count < 10000, (name, count)
        self.meshes[name] = {"object": obj, "solid": solid, "triangles": count}
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.set_sharp_from_angle(angle=math.radians(smooth))
        self.meshes[name].update({k: v for k, v in (("surface", surface), ("smooth", smooth), ("clear", clear)) if v})
        if seat:
            assert seat in ("plot", "free"), (name, seat)
            self.meshes[name]["seat"] = seat
        if anim and anim != "Static":
            self.meshes[name].update(anim=anim, pivot=[round(float(v), 3) for v in pivot])
        if effect:
            low, high = np.min(shape.verts, 0), np.max(shape.verts, 0)
            self.meshes[name].update(effect=effect, emit=[round(float(v), 3) for v in ((low + high) / 2 if emit is None else emit)])
        return obj

    def fit(self, host, mesh, at=(0, 0, 0), yaw=0, scale=1.0):
        """Every host placed from now on carries this mesh too, at a point in the host's own axes."""
        assert mesh in self.meshes and not any(p["mesh"] == host for p in self.placements), (host, mesh)
        self.fitted.setdefault(host, []).append((mesh, at, yaw, scale))

    def free(self, *names):
        """These meshes are meant to hang, fly, float on water or stand on something else, so check_world.py leaves them alone."""
        for name in names:
            self.meshes[name]["seat"] = "free"

    def place(self, mesh, x, z, yaw=0, y=None, sink=0.0, scale=1.0):
        """y defaults to the finished land. sink buries it a little so no edge floats on a slope; a small piece on a bank is
        let further in, up to a third of its height, until no side hangs more than 1.5 studs."""
        if y is None:
            me = self.meshes[mesh]["object"].data
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            v = v.reshape(-1, 3) * scale
            wide, high = np.hypot(v[:, 0], v[:, 1]).max(), np.ptp(v[:, 2])
            if wide < 12:
                low = v[v[:, 2] < v[:, 2].min() + 0.6]
                a = math.radians(yaw)
                px, pz = low[:, 0] * math.cos(a) - low[:, 1] * math.sin(a) + x, -low[:, 0] * math.sin(a) - low[:, 1] * math.cos(a) + z
                gap = ground(x, z) + v[:, 2].min() - min(ground(p, q) for p, q in zip(px[:: max(1, len(px) // 12)], pz[:: max(1, len(pz) // 12)]))
                sink = max(sink, min(gap - 1.5, high / 3))
        at = [round(float(x), 2), round(float(ground(x, z) if y is None else y) - float(sink), 2), round(float(z), 2)]
        self.placements.append({"mesh": mesh, "at": at, "yaw": round(float(yaw) % 360, 2), "scale": scale})
        src = self.meshes[mesh]["object"]
        o = bpy.data.objects.new(f"{mesh}_at_{len(self.placements)}", src.data)
        o.location, o.rotation_euler, o.scale = (at[0], -at[2], at[1]), (0, 0, math.radians(yaw)), (scale,) * 3
        bpy.context.scene.collection.objects.link(o)
        host = len(self.placements) - 1
        for part, offset, turned, size, *slot in self.fitted.get(mesh, ()):
            p = turn(np.array(offset, float) * scale, yaw) + np.array(at)
            first = len(self.placements)
            self.place(part, p[0], p[2], yaw + turned, y=p[1], scale=round(scale * size, 4))
            self.placements[first]["of"] = host  # the placement it belongs to
            if slot:
                self.placements[first]["slot"] = slot[0]
        return at

    def show(self, host, slot, at, size, stand_in=None, yaw=0, kind="goods"):
        """A place on a host where the game will display something that can be swapped: a shelf space, a pedestal top, a hook,
        a weapon rack arm. at is the middle of the bottom of the space and size the room there (width, height, depth), in the
        host's own axes. stand_in is a simple mesh standing there until real items exist. Call before place()."""
        rows = self.meshes[host].setdefault("slots", {})
        assert slot not in rows and not any(p["mesh"] == host for p in self.placements), (host, slot)
        rows[slot] = {"at": [round(float(v), 3) for v in at], "yaw": yaw, "size": list(size), "kind": kind}
        if stand_in:
            self.meshes[stand_in]["stand_in"] = True
            self.fit(host, stand_in, at, yaw)
            self.fitted[host][-1] += (slot,)

    def view(self, name, camera, target):
        """Review picture, Roblox axes."""
        self.views[name] = (camera, target)

    def _material(self):
        mat = bpy.data.materials.get("Flat")
        if not mat:
            mat = bpy.data.materials.new("Flat")
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
            nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
            attr = nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            mat.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
        return mat

    def finish(self):
        print("SET", self.name, len(self.meshes), "meshes", len(self.placements), "placements",
              sum(self.meshes[p["mesh"]]["triangles"] for p in self.placements), "triangles placed", flush=True)
        print("MOVING", self.name, {k: "/".join(m[w] for w in ("anim", "effect") if w in m) for k, m in self.meshes.items() if "anim" in m or "effect" in m}, flush=True)
        if not self.args.no_export:
            self._export()
        if self.args.render:
            self._render(pathlib.Path(self.args.render))

    def _export(self):
        out, cache = ROOT / "assets/export/world/props" / self.name, ROOT / "tools/studio/world/props" / self.name
        for folder in (out, cache):
            folder.mkdir(parents=True, exist_ok=True)
            for old in [*folder.glob("*.fbx"), *folder.glob("*.npz")]:
                old.unlink()  # only ever this set's own output
        for name, m in self.meshes.items():
            obj, me = m["object"], m["object"].data
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.ops.export_scene.fbx(
                filepath=str(out / f"{name}.fbx"), use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="FACE",
                colors_type="SRGB", add_leaf_bones=False, bake_anim=False)
            v = np.array([(p.co.x, p.co.z, -p.co.y) for p in me.vertices], np.float32)
            col = me.color_attributes["Col"].data
            np.savez_compressed(cache / f"{name}.npz", vertices=v, faces=np.array([t.vertices for t in me.loop_triangles], np.int32),
                                colors=np.array([[round(c * 255) for c in col[t.loops[0]].color_srgb[:3]] for t in me.loop_triangles], np.uint8))
        table = {"meshes": {k: {w: v for w, v in m.items() if w != "object"} for k, m in self.meshes.items()}, "placements": self.placements}
        (out / "placements.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"{self.name}.blend"), compress=True)

    def _render(self, folder):
        import build_land
        folder.mkdir(parents=True, exist_ok=True)
        # Real land under the set, so a picture shows what a player would see.
        if self.placements:
            at = np.array([p["at"] for p in self.placements])
            tiles = {(int((x + a) // 1024), int((z + b) // 1024)) for x, _, z in at for a in (-350, 350) for b in (-350, 350)}
            s = _survey or build_land.Survey()
            for tx, tz in sorted(tiles)[:12]:
                pts, y, tri, rim, _ = build_land.build_tile(s, tx, tz)
                build_land.add_mesh(f"ground_{tx}_{tz}", s, pts, y, tri, rim)
        build_land.render_views(self.views, folder)
