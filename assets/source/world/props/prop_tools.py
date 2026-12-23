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

Run: python tools/run_blender.py -b --factory-startup --python assets/source/world/props/<set>.py -- [--render FOLDER] [--no-export]

Everything here is in Roblox axes and studs: X, Y up, Z. Yaw is in degrees, as CFrame.Angles(0, yaw, 0). A shape's origin is
the middle of its footprint at ground level. Colours are per face; there are no textures and no smooth shading.
Writes assets/export/world/props/<set>/*.fbx and placements.json, assets/source/world/props/<set>.blend, and plain meshes in
tools/studio/world/props/<set>/ (not committed) for the Studio preview. Nothing is uploaded.
"""
import argparse, json, math, pathlib, sys
import bpy
import numpy as np
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "assets/source/world/continent")]
_survey = None


def ground(x, z):
    """Finished land height at one point (the mesh may differ by about a stud)."""
    global _survey
    import build_land
    _survey = _survey or build_land.Survey()
    return float(build_land.shape(_survey, np.array([float(x)]), np.array([float(z)]))[0])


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
        self.name, self.meshes, self.placements, self.views = name, {}, [], {}
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def mesh(self, name, shape, solid=True):
        """solid is False for leaves, cloth and other things players pass through."""
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, -z, y) for x, y, z in shape.verts], [], shape.faces)
        layer = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        rgba = []
        for f, c in zip(shape.faces, shape.colors):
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
        return obj

    def place(self, mesh, x, z, yaw=0, y=None, sink=0.0, scale=1.0):
        """y defaults to the finished land. sink buries it a little so no edge floats on a slope."""
        at = [round(float(x), 2), round((ground(x, z) if y is None else float(y)) - sink, 2), round(float(z), 2)]
        self.placements.append({"mesh": mesh, "at": at, "yaw": round(float(yaw) % 360, 2), "scale": scale})
        src = self.meshes[mesh]["object"]
        o = bpy.data.objects.new(f"{mesh}_at_{len(self.placements)}", src.data)
        o.location, o.rotation_euler, o.scale = (at[0], -at[2], at[1]), (0, 0, math.radians(yaw)), (scale,) * 3
        bpy.context.scene.collection.objects.link(o)
        return at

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
        table = {"meshes": {k: {"solid": m["solid"], "triangles": m["triangles"]} for k, m in self.meshes.items()}, "placements": self.placements}
        (out / "placements.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"{self.name}.blend"), compress=True)

    def _render(self, folder):
        import build_land
        folder.mkdir(parents=True, exist_ok=True)
        # Real land under the set, so a picture shows what a player would see.
        if self.placements:
            at = np.array([p["at"] for p in self.placements])
            tiles = {(int(x // 1024), int(z // 1024)) for x, _, z in at}
            s = _survey or build_land.Survey()
            for tx, tz in sorted(tiles)[:12]:
                pts, y, tri, rim, _ = build_land.build_tile(s, tx, tz)
                build_land.add_mesh(f"ground_{tx}_{tz}", s, pts, y, tri, rim)
        build_land.render_views(self.views, folder)
