"""Rounded, sculpted shapes for the open world's props: clay-like bodies melted together from simple lumps, swept tubes, worn stones, leaves,
and sheets laid over the land. They return prop_tools.Shape, so a set uses them beside box() and hull(). Give the mesh smooth=60 or so.
"""
import math

import bpy
import numpy as np
from prop_tools import Shape, ground, turn


def mix(a, b, t):
    """From colour a to colour b."""
    t = min(max(t, 0.0), 1.0)
    return sum(int(round((a >> s & 255) * (1 - t) + (b >> s & 255) * t)) << s for s in (16, 8, 0))


def ball(at, radii, yaw=0, pitch=0, roll=0, sides=24):
    """An egg: radii along its own X, Y and Z. A lump for sculpt()."""
    s, rows = Shape(), sides // 2
    pts = [(0, -radii[1], 0)] + [(math.cos(2 * math.pi * k / sides) * math.sin(math.pi * j / rows) * radii[0], -math.cos(math.pi * j / rows) * radii[1],
                                  math.sin(2 * math.pi * k / sides) * math.sin(math.pi * j / rows) * radii[2]) for j in range(1, rows) for k in range(sides)] + [(0, radii[1], 0)]
    def n(j, k):
        return 0 if j == 0 else len(pts) - 1 if j == rows else 1 + (j - 1) * sides + k % sides
    faces = [[q for i, q in enumerate(f) if q not in f[:i]] for j in range(rows) for k in range(sides) for f in [[n(j, k), n(j + 1, k), n(j + 1, k + 1), n(j, k + 1)]]]
    return s.poly(Shape._set(pts, at, yaw, pitch, roll), faces, 0)


def tube(path, radii, color=0, sides=12, flat=1.0):
    """A round bar swept along points, its radius given at each. flat squashes it across; it is closed at both ends."""
    p = np.array(path, float)
    radii = np.broadcast_to(radii, len(p))
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way[0], (0, 1, 0) if abs(way[0][1]) < 0.9 else (1, 0, 0))
    pts = []
    for q, w, r in zip(p, way, radii):  # the frame is carried along, so the bar never twists
        side = side - w * (side @ w)
        side /= np.linalg.norm(side)
        up = np.cross(w, side)
        pts += [q + (side * math.cos(a) + up * math.sin(a) * flat) * r for a in np.arange(sides) * 2 * math.pi / sides]
    n = len(p)
    faces = [(j * sides + k, j * sides + (k + 1) % sides, (j + 1) * sides + (k + 1) % sides, (j + 1) * sides + k) for j in range(n - 1) for k in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple((n - 1) * sides + k for k in range(sides))]
    return Shape().poly(pts, faces, color)


def curve(points, steps=8):
    """A smooth line through the points."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(steps) / steps]
    return [*out, p[-2]]


def tine(path, radii, body, tip, sides=6, flat=1.0, steps=3, worn=0.2):
    """A prong of cast metal: a smooth curve through the points that ends in a sharp edge, worn bright over its last share. Each face has its own tone."""
    p = curve(path, steps)
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(radii)), radii)
    one, n = tube(p, r, 0, sides, flat), len(p) - 1
    look = [mix(body, 0x000000, 0.34 * (0.5 + 0.5 * math.cos(2 * math.pi * k / sides + 0.7))) for k in range(sides)]
    one.colors = [mix(look[k], tip, 0.85) if j >= n * (1 - worn) else look[k] for j in range(n) for k in range(sides)] + [body, tip]
    return one


def sculpt(lumps, color, grain=0.5, soften=8, triangles=6000, bumps=0.0, seed=0):
    """Melts overlapping closed shapes into one skin. grain is the size of the finest detail kept; soften rounds the joints; bumps roughens the skin by
    that many studs. color(point, normal) gives each face its colour, both in the shape's own axes."""
    clay = Shape()
    for lump in lumps:
        clay.add(lump)
    me = bpy.data.meshes.new("clay")
    me.from_pydata([(x, -z, y) for x, y, z in clay.verts], [], clay.faces)
    obj = bpy.data.objects.new("clay", me)
    bpy.context.scene.collection.objects.link(obj)
    remesh = obj.modifiers.new("melt", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", grain
    smooth = obj.modifiers.new("soften", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, soften
    if bumps:
        texture = bpy.data.textures.new("bumps", "CLOUDS")
        texture.noise_scale, texture.noise_depth = 1.1, 1
        push = obj.modifiers.new("bumps", "DISPLACE")
        push.texture, push.strength, push.mid_level = texture, bumps * 2, 0.5
    made = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    count = sum(len(p.vertices) - 2 for p in made.data.polygons)
    if count > triangles:
        thin = obj.modifiers.new("thin", "DECIMATE")
        thin.ratio, thin.use_collapse_triangulate = triangles / count, True
        made = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    got = made.to_mesh()
    pts = [(v.co.x, v.co.z, -v.co.y) for v in got.vertices]
    faces = [tuple(f.vertices) for f in got.polygons]
    tones = [color((f.center.x, f.center.z, -f.center.y), (f.normal.x, f.normal.z, -f.normal.y)) for f in got.polygons]
    made.to_mesh_clear()
    bpy.data.objects.remove(obj)
    return Shape().poly(pts, faces, tones)


def scatter(shape, count, seed=0, keep=lambda point, normal: True):
    """Random points on a shape's skin with the way each looks out, evenly by area."""
    r, v = np.random.default_rng(seed), np.array(shape.verts, float)
    tri = np.array([(f[0], f[k], f[k + 1]) for f in shape.faces for k in range(1, len(f) - 1)])
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    out = []
    for i in r.choice(len(tri), count * 3, p=size / size.sum()):
        u, w = sorted(r.uniform(0, 1, 2))
        p, look = a[i] * u + b[i] * (w - u) + c[i] * (1 - w), n[i] / max(size[i], 1e-9)
        if keep(p, look):
            out.append((p, look))
        if len(out) == count:
            break
    return out


def leaf(shape, at, look, size, color, r):
    """One folded leaf standing off a skin; two triangles a side, seen from both."""
    look = np.array(look) + r.normal(0, 0.55, 3)
    look /= np.linalg.norm(look)
    side = np.cross(look, r.normal(size=3))
    side /= np.linalg.norm(side)
    lift = np.cross(side, look)
    at = np.array(at) - look * size * 0.15
    pts = [at, at + look * size * 0.55 + side * size * 0.32, at + look * size * 1.15, at + look * size * 0.55 - side * size * 0.32, at + look * size * 0.55 + lift * size * 0.14]
    shape.poly(pts, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)], color)


def stone(shape, at, size, color, r, sides=9, yaw=0.0, bulge=0.72):
    """A worn block or flagstone: rounded corners, a pillowed top. size is wide, high, deep; it stands on `at`."""
    a = np.arange(sides) * 2 * math.pi / sides + r.uniform(-0.18, 0.18, sides)
    rim = np.column_stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** bulge, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** bulge]) * r.uniform(0.86, 1.04, (sides, 1))
    pts = []
    for k, y in ((0.94, 0.0), (1.0, 0.3), (0.97, 0.72), (0.84, 0.94)):
        pts += [(p[0] * k * size[0] / 2, y * size[1], p[1] * k * size[2] / 2) for p in rim]
    pts.append((r.uniform(-0.1, 0.1) * size[0], size[1], r.uniform(-0.1, 0.1) * size[2]))
    faces = [(j * sides + (k + 1) % sides, j * sides + k, (j + 1) * sides + k, (j + 1) * sides + (k + 1) % sides) for j in range(3) for k in range(sides)]
    faces += [(3 * sides + (k + 1) % sides, 3 * sides + k, 4 * sides) for k in range(sides)] + [tuple(range(sides))]
    tone = mix(color, 0xFFFFFF if r.random() < 0.5 else 0x202028, r.uniform(0, 0.14))
    shape.poly([turn(p, yaw) + np.array(at) for p in pts], faces, tone)


def sheet(inside, reach, at, yaw, color, step=3.0, lift=0.25, mound=None):
    """Ground cover laid over the land: a grid within `reach` of the middle, kept where inside(x, z) is at least 0 and sinking away at that edge.
    inside, mound (extra height) and color take the shape's own x and z. at is where the shape will be placed, and yaw how it is turned."""
    n = int(reach / step)
    grid, pts, faces, tones = {}, [], [], []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = i * step, j * step
            depth = inside(x, z)
            if depth < -step * 1.5:
                continue
            w = turn((x, 0, z), yaw)
            y = ground(at[0] + w[0], at[2] + w[2]) - at[1]
            grid[i, j] = len(pts)
            pts.append((x, y + lift * min(max(depth / 1.5, -2), 1) + (mound(x, z) if mound else 0), z))
    for (i, j), a in grid.items():
        if all(k in grid for k in ((i + 1, j), (i, j + 1), (i + 1, j + 1))):
            b, c, d = grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]
            for f in ((a, c, b), (a, d, c)):
                faces.append(f)
                tones.append(color(*np.mean([(pts[q][0], pts[q][2]) for q in f], 0)))
    return Shape().poly(pts, faces, tones)
