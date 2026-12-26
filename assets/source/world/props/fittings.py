"""Tools, stores and furniture for every town, sized to one player: 5 studs tall (GameConfig.Scale.CharacterHeight; owner, 2026-12-25).

Everything a hand touches is made here once, so no two towns disagree about how high a table is. SIZE holds the heights to build to; the
builders below follow it. Each takes the Shape to add to and where the thing stands: `at` is the middle of its foot, +Z its front.
Colours are the caller's, so each town keeps its own. Nothing here may be scaled up to fill a room: put more things in it instead.

How detail is meant to read: every board, stave and stone is its own piece with a cut edge that catches the light (block), metal has bands and
rivets, and settle() darkens corners and undersides last, so that shapes sit together instead of looking like plastic.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from prop_tools import Shape, turn
from sculpt_tools import curve, mix, stone, tube

PLAYER = 5.0
SIZE = dict(
    door=(4.6, 8.0),  # clear width and height of an ordinary doorway; a shop's or a stable's is wider, never much higher
    storey=11.0,  # floor to ceiling: room for the camera, and still a room
    counter=2.9, bench=2.5, table=2.2, seat=1.35, rail=3.1, sill=3.0,
    step=(0.62, 1.0),  # rise and run
    bed=(3.0, 6.2), shelf=6.6, barrel=2.8, crate=2.0, anvil=2.3, sword=3.4,
)
IRON, STEEL, EDGE = 0x3E4250, 0x7E8798, 0xC9D0DC
OAK, OAK_DARK, OAK_LIGHT, BARK = 0x8A6440, 0x5A3E2A, 0xB58C5C, 0x4A372B
BRASS, LEATHER, ROPE, COAL = 0xC9973F, 0x6E3F2C, 0xBFA473, 0x26262E
rng = np.random.default_rng(500)


def shade(color, k):
    return sum(min(255, max(0, int((color >> n & 255) * k))) << n for n in (16, 8, 0))


def tone(color, spread=0.07):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


def put(s, one, at=(0, 0, 0), yaw=0, pitch=0, roll=0, k=1.0):
    """Add a shape turned any way; Shape.add only turns it about Y."""
    n = len(s.verts)
    s.verts += [tuple(p) for p in Shape._set([(x * k, y * k, z * k) for x, y, z in one.verts], at, yaw, pitch, roll)]
    s.faces += [tuple(n + i for i in f) for f in one.faces]
    s.colors += one.colors
    return s


# ---------------------------------------------------------------- how things are made
def block(s, at, size, color, c=0.06, yaw=0, pitch=0, roll=0, top=1.0, edge=1.24):
    """A piece of wood, stone or iron standing on `at`: its edges are cut, and the cuts are lighter, as if worn."""
    w, h, d = size
    c = min(c, w * 0.3, h * 0.3, d * 0.3)
    pts, faces, cols = [], [], []
    for a in (0, 1, 2):  # three corners at each corner, one on each of its faces
        for i in range(8):
            q = [(1 if i >> n & 1 else -1) for n in range(3)]
            half = [w / 2, h / 2, d / 2]
            p = [q[n] * (half[n] - (0 if n == a else c)) for n in range(3)]
            k = top if q[1] > 0 else 1
            pts.append((p[0] * k, p[1] + h / 2, p[2] * k))
    centre = np.array((0, h / 2, 0))

    def face(ids, color):
        v = [np.array(pts[i]) for i in ids]
        if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), sum(v) / len(v) - centre) < 0:
            ids = ids[::-1]
        faces.append(ids)
        cols.append(color)
    lit = shade(color, edge)
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        for q in (0, 1):
            ring = [q << a | i << b | j << e for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
            face([a * 8 + i for i in ring], color)
        for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)):  # the cut along axis a
            u, v = i << b | j << e, i << b | j << e | 1 << a
            face([b * 8 + u, b * 8 + v, e * 8 + v, e * 8 + u], lit)
    for i in range(8):
        face([i, 8 + i, 16 + i], lit)
    return put(s, Shape().poly(pts, faces, cols), at, yaw, pitch, roll)


def turned(s, at, rings, color, sides=12, yaw=0, pitch=0, roll=0, squash=1.0):
    """Turned on a lathe: rings are (radius, y) from the foot up. color is one, or a function of (ring, side)."""
    n, pts, faces, cols = len(rings), [], [], []
    pick = color if callable(color) else lambda i, k: color
    for r, y in rings:
        pts += [(math.sin(2 * math.pi * k / sides) * max(r, 0.004), y, math.cos(2 * math.pi * k / sides) * max(r, 0.004) * squash) for k in range(sides)]
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
            cols.append(pick(i, k))
    faces += [tuple(reversed(range(sides))), tuple((n - 1) * sides + k for k in range(sides))]
    cols += [pick(0, 0), pick(n - 2, 0)]
    return put(s, Shape().poly(pts, faces, cols), at, yaw, pitch, roll)


def stack(s, at, rows, color, yaw=0, pitch=0, roll=0, k=1.0):
    """A solid through eight-sided outlines: rows are (y, width, depth, cut[, x]) from the foot up."""
    pts, faces, cols = [], [], []
    for y, w, d, c, *x in rows:
        a, b, m = w / 2, d / 2, x[0] if x else 0
        pts += [(m + p, y, q) for p, q in ((a - c, b), (a, b - c), (a, c - b), (a - c, -b), (c - a, -b), (-a, c - b), (-a, b - c), (c - a, b))]
    for i in range(len(rows) - 1):
        for j in range(8):
            a, b = i * 8 + j, i * 8 + (j + 1) % 8
            faces.append((a, b, b + 8, a + 8))
            cols.append(shade(color, 1.14 if j % 2 == 0 else 1))
    n = len(rows)
    faces += [tuple(reversed(range(8))), tuple((n - 1) * 8 + j for j in range(8))]
    return put(s, Shape().poly(pts, faces, cols + [color, shade(color, 1.1)]), at, yaw, pitch, roll, k)


def bar(s, points, r, color, sides=7, flat=1.0, smooth=0):
    """A round rod, strap or handle through the points."""
    return s.add(tube(curve(points, smooth) if smooth else points, r, color, sides, flat))


def rivet(s, at, r=0.07, color=EDGE, way=(0, 0, 1)):
    """A small raised head on a face that looks `way`."""
    way = np.array(way, float) / np.linalg.norm(way)
    side = np.cross(way, (0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    up = np.cross(way, side)
    at = np.array(at, float)
    ring = [at + (side * math.cos(a) + up * math.sin(a)) * r for a in np.arange(5) * 2 * math.pi / 5]
    s.poly([*ring, at + way * r * 0.7], [(k, (k + 1) % 5, 5) for k in range(5)], color)


def hoop(s, at, r, thick, high, color, sides=14, yaw=0, pitch=0, roll=0, squash=1.0):
    """A flat iron ring round something, open in the middle."""
    a = np.arange(sides) * 2 * math.pi / sides
    pts = [(math.sin(t) * q, y, math.cos(t) * q * squash) for q, y in ((r, 0), (r + thick, 0), (r + thick, high), (r, high)) for t in a]
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) % 4 * sides + (k + 1) % sides, (i + 1) % 4 * sides + k) for i in range(4) for k in range(sides)]
    cols = [shade(color, (0.8, 1, 1.25, 0.7)[i]) for i in range(4) for _ in range(sides)]
    return put(s, Shape().poly(pts, faces, cols), at, yaw, pitch, roll)


def chain(s, a, b, size=0.2, color=IRON, sag=0.0):
    """Links from a to b, every second one turned."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, round(np.linalg.norm(b - a) / (size * 1.25)))
    pts = [a + (b - a) * t - np.array((0, 4 * sag * t * (1 - t), 0)) for t in np.linspace(0, 1, n + 1)]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        way = (q - p) / np.linalg.norm(q - p)
        side = np.cross(way, (0.3, 0.2, 1) if k % 2 else (1, 0.2, -0.3))
        side /= np.linalg.norm(side)
        m, h = (p + q) / 2, np.linalg.norm(q - p) * 0.72
        ring = [m + way * math.cos(t) * h + side * math.sin(t) * size * 0.42 for t in np.arange(7) * math.pi / 3]
        s.add(tube(ring[:6] + [ring[0] + (ring[1] - ring[0]) * 0.05], size * 0.13, tone(color), 4))


def tree_of(shapes, floor=None):
    """What settle() looks for round a mesh: the rooms and floors it stands among. Build it once for a whole building."""
    v, f = [], []
    for other in shapes:
        n = len(v)
        v += other.verts
        f += [tuple(n + i for i in q) for q in other.faces]
    if floor is not None:
        n = len(v)
        v += [(x, floor, z) for x, z in ((-90, -90), (-90, 90), (90, 90), (90, -90))]
        f.append((n, n + 1, n + 2, n + 3))
    return BVHTree.FromPolygons(v, f)


def settle(shape, deep=0.62, reach=1.6, rays=16, among=None):
    """Darken what is tucked away: corners, undersides, the gap between two boards. Call it last, on a finished mesh. among is a tree_of() what
    stands round it, in the same axes."""
    trees = [BVHTree.FromPolygons(shape.verts, shape.faces)] + ([among] if among else [])
    r = np.random.default_rng(1)
    d = r.normal(size=(rays, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    pts = np.array(shape.verts)
    out = []
    for q, color in zip(shape.faces, shape.colors):
        p = pts[list(q)]
        n = np.cross(p[1] - p[0], p[2] - p[0]) if len(p) == 3 else np.cross(p[2] - p[0], p[3 % len(p)] - p[1])
        size = np.linalg.norm(n)
        if size < 1e-9:
            out.append(color)
            continue
        n = n / size
        at, hit = Vector(p.mean(0) + n * 0.015), 0.0
        ways = d + n * 1.02  # more rays straight out than along the face
        for w in ways.tolist():
            w = Vector(w).normalized()
            far = min((found for tree in trees if (found := tree.ray_cast(at, w, reach)[3]) is not None), default=None)
            if far is not None:
                hit += 1 - far / reach * 0.6
        out.append(shade(color, 1.05 - deep * hit / rays))
    shape.colors = out
    return shape


def pieces(kit, name, shape, limit=9000, **how):
    """Make one mesh, or as many as it takes: a mesh may hold no more than 10,000 triangles. Cut from left to right. Returns their names."""
    size = [len(f) - 2 for f in shape.faces]
    n = -(-sum(size) // limit)
    if n == 1:
        kit.mesh(name, shape, **how)
        return [name]
    order = sorted(range(len(shape.faces)), key=lambda k: sum(shape.verts[i][0] for i in shape.faces[k]) / len(shape.faces[k]))
    groups, full = [[] for _ in range(n)], 0
    for k in order:
        groups[min(n - 1, full * n // sum(size))].append(k)
        full += size[k]
    names = []
    for g, group in enumerate(groups):
        used = sorted({i for k in group for i in shape.faces[k]})
        new = {i: j for j, i in enumerate(used)}
        names.append(f"{name}_{g + 1}")
        kit.mesh(names[-1], Shape().poly([shape.verts[i] for i in used], [tuple(new[i] for i in shape.faces[k]) for k in group], [shape.colors[k] for k in group]), **how)
    return names


# ---------------------------------------------------------------- walls and roofs
def spans(a, b, holes):
    """What is left of a to b once the holes are taken out."""
    left = [(a, b)]
    for p, q in holes:
        left = [w for l, r in left for w in ((l, min(r, p)), (max(l, q), r)) if w[1] - w[0] > 0.12]
    return left


def masonry(s, x, y, z, color, high=1.1, long=2.2, holes=(), proud=0.16, spread=0.1, gap=0.05, mossy=None):
    """Laid stones on a wall that faces +Z at z, no two alike. holes are (x0, x1, y0, y1). Stones near the foot are darker."""
    n = max(1, round((y[1] - y[0]) / high))
    tall = (y[1] - y[0]) / n
    for row in range(n):
        y0, y1 = y[0] + row * tall, y[0] + (row + 1) * tall
        for a, b in spans(*x, [(h[0], h[1]) for h in holes if h[2] < y1 - 0.02 and h[3] > y0 + 0.02]):
            count = max(1, round((b - a) / long + rng.uniform(-0.35, 0.35)))
            cuts = np.linspace(a, b, count + 1)
            cuts[1:-1] += rng.uniform(-0.3, 0.3, count - 1) * (b - a) / count + (0.16 if row % 2 else -0.16) * (b - a) / count
            for l, r in zip(cuts, cuts[1:]):
                c = tone(color, spread)
                if mossy and row < 2 and rng.random() < 0.3:
                    c = mix(c, mossy, rng.uniform(0.3, 0.7))
                e, q = min(0.09, (r - l) * 0.2), z + proud * rng.uniform(0.45, 1.1)
                l, r, u, v = l + gap, r - gap, y0 + gap, y1 - gap
                k = rng.uniform(0, 0.06, 4)
                back = [(l, u, z - 0.02), (r, u, z - 0.02), (r, v, z - 0.02), (l, v, z - 0.02)]
                front = [(l + e + k[0], u + e, q), (r - e - k[1], u + e + k[2] * 0.5, q), (r - e, v - e, q + k[3] * 0.4), (l + e, v - e - k[1] * 0.5, q)]
                s.poly(back + front, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [c, shade(c, 0.74), shade(c, 0.94), shade(c, 1.24), shade(c, 1.05)])
    return s


def arch_line(half, spring, rise, n=9, point=0.55):
    """The inside edge of an arch from its left foot, over, to its right. point 0 is round, 1 a sharp gothic one."""
    out = []
    for t in np.linspace(-1, 1, 2 * n + 1):
        x = abs(t)
        round_, sharp = math.sqrt(max(0, 1 - x * x)), 1 - x ** 1.7
        out.append((t * half, spring + rise * (round_ * (1 - point) + sharp * point)))
    return out


def arched(s, x, half, foot, spring, rise, z, thick, color, key, point=0.55, jamb=True):
    """Cut stones round an arched opening, between the two z. The one at the top is larger, in the colour `key`."""
    n = 5
    line = arch_line(half, spring, rise, n, point)
    mid = np.array((0, spring))
    for k, (a, b) in enumerate(zip(line, line[1:])):
        out = []
        for p in (a, b):
            d = np.array(p) - mid
            d = d / max(np.linalg.norm(d), 0.01)
            out.append(np.array(p) + d * thick)
        c = tone(color, 0.06)
        g = 0.03
        pts = [(x + a[0], a[1]), (x + b[0], b[1]), (x + out[1][0], out[1][1]), (x + out[0][0], out[0][1])]
        m = np.mean(pts, 0)
        front = [m + (np.array(p) - m) * 0.9 for p in pts]
        back = [m + (np.array(p) - m) * (1 - g) for p in pts]
        s.hull([(*p, q) for p in back for q in (z[0] + 0.1, z[1] - 0.1)] + [(*p, q) for p in front for q in z], c)
    top = spring + rise
    s.hull([(x + p, h, q) for p, h in ((-0.42, top - 0.25), (0.42, top - 0.25), (-0.68, top + thick + 0.45), (0.68, top + thick + 0.45)) for q in (z[0] - 0.16, z[1] + 0.16)], key)
    if jamb:
        tall = max(1, round((spring - foot) / 1.25))
        for side in (-1, 1):
            for k in range(tall):
                h = (spring - foot) / tall
                w = thick * (1.0 if k % 2 else 1.35)
                block(s, (x + side * (half + w / 2), foot + k * h + 0.02, (z[0] + z[1]) / 2), (w, h - 0.04, z[1] - z[0]), tone(color, 0.06), 0.09)
    return s


def over_arch(s, x, half, spring, rise, top, z, color, point=0.55, thick=0.0):
    """The wall between an arch and a level line over it: one solid slice for every step of the arch."""
    line = arch_line(half + thick * 0.4, spring, rise + thick * 0.4, 5, point)
    for (a, h), (b, i) in zip(line, line[1:]):
        s.hull([(x + p, y, q) for p, y in ((a, h), (b, i), (a, top), (b, top)) for q in z], color)
    return s


def shingles(s, line, x, colors, rows=9, wide=1.25, thick=0.13, patch=None, skip=None):
    """A slope of separate tiles. line is the slope from eave to ridge as (z, y); x its two ends; colors are mixed at random. patch is a rare odd
    colour: a tile that was replaced. skip(x, z) leaves tiles out, where another roof runs into this one."""
    p = np.array(curve([(0, y, z) for z, y in line], 10))
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]

    def on(t):
        return np.array([np.interp(t * far[-1], far, p[:, k]) for k in range(3)])
    count = max(2, round((x[1] - x[0]) / wide))
    side = 1 if line[0][0] > line[-1][0] else -1
    for row in range(rows):
        t0, t1 = row / rows, min(1, (row + 1.3) / rows)
        a, b = on(t0), on(t1)
        way = (b - a) / np.linalg.norm(b - a)
        out = np.cross(way, (1, 0, 0)) * side
        out *= 1 if out[1] > 0 else -1
        shift = 0.5 if row % 2 else 0
        for k in range(count + (1 if shift else 0)):
            l, r = max(0, k - shift) / count, min(count, k + 1 - shift) / count
            l, r = x[0] + (x[1] - x[0]) * l + 0.025, x[0] + (x[1] - x[0]) * r - 0.025
            c = patch if patch and rng.random() < 0.035 else tone(colors[rng.integers(len(colors))], 0.09)
            m, w, drop, lift = (l + r) / 2, (r - l) / 2, rng.uniform(-0.06, 0.08), rng.uniform(0.75, 1.35)
            low, up = a - way * drop, b
            if skip and skip(m, (low[2] + up[2]) / 2):
                continue
            rim = [(l, 0.24), (l + w * 0.42, 0.03), (r - w * 0.42, 0.0), (r, 0.22)]
            face = [np.array((px, 0, 0)) + low + (up - low) * q + out * thick * 1.9 * lift * (1 - q) for px, q in rim]
            head = [np.array((r, 0, 0)) + up + out * 0.02, np.array((l, 0, 0)) + up + out * 0.02]
            under = [f - out * thick for f in face]
            ids = [(0, 1, 2, 3, 4, 5), (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2)]
            ids = ids if side > 0 else [i[::-1] for i in ids]
            s.poly([*face, *head, *under], ids, [c, shade(c, 0.66), shade(c, 0.7), shade(c, 0.66)])
    return s


def boards(s, x, y, z, color, count, along="z", c=0.05, gap=0.04, spread=0.1):
    """A deck or ceiling of planks between limits; along says which way they run. Each is cut in two somewhere."""
    a, b = (x, z) if along == "z" else (z, x)
    w = (a[1] - a[0]) / count
    for k in range(count):
        m, cut = a[0] + (k + 0.5) * w, b[0] + (b[1] - b[0]) * rng.uniform(0.3, 0.7)
        for p, q in ((b[0], cut), (cut, b[1])) if b[1] - b[0] > 6 else ((b[0], b[1]),):
            size, at = (w - gap, y[1] - y[0], q - p - gap), (m, y[0], (p + q) / 2)
            if along == "x":
                size, at = size[::-1], at[::-1]
            block(s, at, size, tone(color, spread), c, edge=1.16)
    return s


def pane(s, g, at, size, frame, glow, bars=(2, 3), yaw=0, arch=0.0, stone_=None, sill=None, deep=0.5):
    """A window: stones round it, a sill, glazing bars, and in g one pane of light for each opening. at is the middle of its sill, on the wall."""
    one, lit, (w, h) = Shape(), Shape(), size
    for k in range(bars[0] + 1):
        x = -w / 2 + w * k / bars[0]
        block(one, (x, 0, 0), (0.2 if k in (0, bars[0]) else 0.11, h, 0.26), frame, 0.03)
    for k in range(bars[1] + 1):
        block(one, (0, h * k / bars[1] - 0.06, 0), (w, 0.12, 0.22), frame, 0.03)
    for i in range(bars[0]):
        for j in range(bars[1]):
            x, y = -w / 2 + w * (i + 0.5) / bars[0], h * (j + 0.5) / bars[1]
            lit.box((x, y, -0.02), (w / bars[0] - 0.1, h / bars[1] - 0.1, 0.06), shade(glow, rng.uniform(0.72, 1.08)))
    if stone_:
        n = max(2, round(h / 1.0))
        for side in (-1, 1):
            for k in range(n):
                t = 0.42 if k % 2 else 0.62
                block(one, (side * (w / 2 + t / 2), h * k / n + 0.02, deep * 0.2), (t, h / n - 0.04, deep), tone(stone_), 0.06)
        if arch:
            arched(one, 0, w / 2, 0, h, arch, (-0.05, deep * 0.72), 0.5, stone_, shade(stone_, 1.1), 0.6, jamb=False)
            lit.hull([(px, py, q) for px, py in arch_line(w / 2 - 0.05, h, arch - 0.05, 5, 0.6) for q in (-0.05, 0.02)], shade(glow, 0.9))
            block(one, (0, h, 0), (0.11, arch * 0.95, 0.2), frame, 0.03)
        else:
            for k in range(3):
                block(one, ((k - 1) * (w + 1.2) / 3, h, deep * 0.24), ((w + 1.2) / 3 - 0.03, 0.62, deep * 1.05), tone(stone_), 0.07)
    if sill:
        block(one, (0, -0.34, deep * 0.45), (w + 1.5, 0.34, deep + 0.7), sill, 0.08)
    put(s, one, at, yaw)
    put(g, lit, at, yaw)


# ---------------------------------------------------------------- a smith's things
def anvil(s, at, yaw=0, k=1.0):
    """A London anvil: four feet, a narrow waist, a heel, a step and a horn that lifts a little. 1.15 high; set it on a stump."""
    one, dark, lit = Shape(), shade(IRON, 0.95), 0x5C6374
    stack(one, (-0.15, 0, 0), [(0, 1.55, 1.05, 0.1), (0.16, 1.55, 1.05, 0.1), (0.26, 1.3, 0.84, 0.16), (0.42, 0.86, 0.52, 0.12), (0.58, 0.82, 0.5, 0.12), (0.74, 1.1, 0.6, 0.08), (0.8, 1.2, 0.62, 0.06)], dark)
    one.hull([(-0.15 + x, y, z) for x, y in ((-0.44, 0), (0.44, 0), (0, 0.17)) for z in (0.45, 0.54)], shade(COAL, 0.9))  # the arch between its feet
    one.hull([(-0.15 + x, y, -z) for x, y in ((-0.44, 0), (0.44, 0), (0, 0.17)) for z in (0.45, 0.54)], shade(COAL, 0.9))
    one.hull([(x, y, z) for x, y in ((-1.3, 1.1), (-1.3, 0.96), (-0.72, 0.76), (0.44, 0.76), (0.5, 1.1)) for z in (-0.3, 0.3)], IRON)  # body and heel
    block(one, (-0.42, 1.06, 0), (1.82, 0.12, 0.66), lit, 0.035, edge=1.7)  # the hard face, bright where it is struck
    block(one, (0.62, 0.86, 0), (0.3, 0.2, 0.58), shade(IRON, 1.25), 0.03, edge=1.4)
    horn = [(0.7, 0.84, 0.3), (0.95, 0.9, 0.29), (1.2, 0.97, 0.24), (1.42, 1.04, 0.17), (1.62, 1.1, 0.09), (1.74, 1.14, 0.03)]
    one.add(tube([p[:2] + (0,) for p in horn], [p[2] for p in horn], shade(IRON, 1.3), 12, 0.92))
    block(one, (-1.0, 1.165, 0.06), (0.17, 0.02, 0.17), COAL, 0)  # hardy hole
    turned(one, (-1.0, 1.165, -0.2), [(0.055, 0), (0.055, 0.02)], COAL, 8)
    r = np.random.default_rng(4)
    for x, z in r.uniform((-0.75, -0.24), (0.36, 0.24), (9, 2)):  # dings
        block(one, (x, 1.17, z), (r.uniform(0.05, 0.16), 0.012, 0.03), shade(lit, r.choice((0.7, 1.4))), 0, yaw=r.uniform(0, 180))
    return put(s, one, at, yaw, k=k)


def stump(s, at, r=0.95, high=1.15, yaw=0):
    """A log set on end: bark in plates, growth rings, an iron band and a crack or two."""
    one, q = Shape(), np.random.default_rng(int(abs(at[0] * 31 + at[2] * 17)) + 3)
    sides = 18
    out = r * (1 + 0.05 * np.sin(np.arange(sides) * 2.1) + q.uniform(-0.03, 0.03, sides))
    pts = [(math.sin(2 * math.pi * k / sides) * out[k] * f, y, math.cos(2 * math.pi * k / sides) * out[k] * f) for f, y in ((1.16, 0), (1.05, 0.2), (1.0, high * 0.55), (0.99, high - 0.05), (0.9, high)) for k in range(sides)]
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(4) for k in range(sides)]
    one.poly(pts, faces, [tone((BARK, shade(BARK, 1.25))[k % 2], 0.12) if i < 3 else shade(OAK_LIGHT, 0.85) for i in range(4) for k in range(sides)])
    for f, y, c in ((0.9, high, OAK_LIGHT), (0.72, high + 0.004, shade(OAK, 1.05)), (0.62, high + 0.008, OAK_LIGHT), (0.42, high + 0.012, shade(OAK, 1.05)), (0.32, high + 0.016, OAK_LIGHT), (0.1, high + 0.02, OAK_DARK)):
        one.poly([(math.sin(2 * math.pi * k / sides) * out[k] * f, y, math.cos(2 * math.pi * k / sides) * out[k] * f) for k in range(sides)], [tuple(range(sides))], c)
    for a, w in ((0.5, 0.7), (2.9, 0.5), (4.4, 0.62)):  # cracks from the edge inwards
        x, z = math.sin(a), math.cos(a)
        one.poly([(x * r * 0.9 + z * 0.05, high + 0.03, z * r * 0.9 - x * 0.05), (x * r * 0.9 - z * 0.05, high + 0.03, z * r * 0.9 + x * 0.05), (x * r * (0.9 - w), high + 0.03, z * r * (0.9 - w))], [(0, 1, 2), (2, 1, 0)], OAK_DARK)
    hoop(one, (0, high * 0.68, 0), r * 0.98, 0.07, 0.2, IRON, 18)
    for k in range(6):
        a = k * math.pi / 3
        rivet(one, (math.sin(a) * (r * 0.98 + 0.07), high * 0.68 + 0.1, math.cos(a) * (r * 0.98 + 0.07)), 0.05, EDGE, (math.sin(a), 0, math.cos(a)))
    return put(s, one, at, yaw)


def anvil_on_stump(s, at, yaw=0, k=1.0):
    stump(s, at, 1.0, SIZE["anvil"] - 1.17 * k)
    r = math.radians(yaw)
    top = at[1] + SIZE["anvil"] - 1.17 * k
    for side in (-1, 1):  # straps that hold its feet down
        x, z = side * 0.72, 0
        block(s, (at[0] + x * math.cos(r), top + 0.12, at[2] - x * math.sin(r) + z), (0.16, 0.12, 1.3), shade(IRON, 1.3), 0.03, yaw)
    return anvil(s, (at[0], top, at[2]), yaw, k)


def hammer(s, at, yaw=0, pitch=0, roll=0, kind=0, long=1.45):
    """Lies along X on its side, the head at +X. kind: 0 cross-peen, 1 ball-peen, 2 square sledge."""
    one, c = Shape(), tone(OAK_LIGHT, 0.12)
    bar(one, [(-long / 2, 0.09, 0), (-long / 4, 0.09, 0), (long / 4, 0.09, 0), (long / 2, 0.09, 0)], [0.09, 0.075, 0.06, 0.065], c, 7, 0.8)
    turned(one, (-long / 2 - 0.02, 0.09, 0), [(0.06, -0.02), (0.1, 0.02), (0.09, 0.14)], shade(c, 0.8), 7, roll=-90)
    x, big = long / 2, (1, 0.95, 1.6)[kind]
    head = Shape()
    if kind == 2:
        stack(head, (0, 0, 0), [(-0.42, 0.34, 0.34, 0.07), (-0.34, 0.4, 0.4, 0.07), (0.34, 0.4, 0.4, 0.07), (0.42, 0.34, 0.34, 0.07)], IRON)
    else:
        stack(head, (0, 0, 0), [(-0.36, 0.24, 0.24, 0.06), (-0.3, 0.29, 0.29, 0.06), (-0.12, 0.2, 0.2, 0.05), (0.1, 0.24, 0.24, 0.05)] + ([(0.42, 0.24, 0.05, 0.01)] if kind == 0 else [(0.16, 0.14, 0.14, 0.04)]), shade(IRON, 1.15))
        if kind == 1:
            turned(head, (0, 0.14, 0), [(0.07, 0), (0.15, 0.1), (0.15, 0.2), (0.06, 0.29)], shade(IRON, 1.2), 9)
        turned(head, (0, -0.375, 0), [(0.1, 0), (0.1, 0.02)], EDGE, 8)
    put(one, head, (x, 0.09, 0), pitch=90)
    return put(s, one, at, yaw, pitch, roll)


def tongs(s, at, yaw=0, pitch=0, roll=0, long=1.9, color=IRON):
    """Lie flat along X with the jaws at +X."""
    one = Shape()
    for side in (-1, 1):
        bar(one, [(-long * 0.62, 0.05, side * 0.2), (-long * 0.3, 0.05, side * 0.15), (0, 0.05 + side * 0.02, side * 0.05), (long * 0.12, 0.05 + side * 0.02, -side * 0.05), (long * 0.22, 0.05, -side * 0.15), (long * 0.38, 0.05, -side * 0.04)], [0.045, 0.045, 0.055, 0.075, 0.065, 0.05], tone(color, 0.1), 6)
    turned(one, (long * 0.06, 0.0, 0), [(0.08, 0), (0.08, 0.13), (0.04, 0.17)], EDGE, 8)
    return put(s, one, at, yaw, pitch, roll)


def horseshoe(s, at, yaw=0, pitch=0, roll=0, color=STEEL):
    ring = [(math.sin(a) * 0.3, 0.04, math.cos(a) * 0.36 * (1 if abs(a) < 2 else 0.96)) for a in np.linspace(-2.55, 2.55, 11)]
    one = Shape().add(tube(ring, 0.075, color, 6, 0.6))
    return put(s, one, at, yaw, pitch, roll)


def bellows(s, at, yaw=0, long=4.0, wide=2.2, open_=1.15, color=LEATHER):
    """Great bellows lying level, the nozzle at +Z, on an oak frame, with the pole that works them. The frame lifts them to the fire."""
    one = Shape()

    def outline(k, y):  # a teardrop, broad behind
        out = []
        for t in np.linspace(0, 2 * math.pi, 18, endpoint=False):
            z = -math.cos(t)
            w = (0.5 + 0.5 * math.sqrt(max(0, 1 - ((z + 0.35) / 1.35) ** 2))) if z > -0.35 else math.sqrt(max(0, 1 - ((z + 0.35) / 0.65) ** 2))
            out.append((math.sin(t) / max(abs(math.sin(t)), 0.3) * w * wide / 2 * k * min(1, abs(math.sin(t)) * 2.2), y(z), z * long / 2 * (0.92 + 0.08 * k)))
        return out
    lean = lambda f: (lambda z: 1.55 + f * open_ * (0.55 - 0.45 * z))  # noqa: E731
    rows = [outline(0.98 if j % 2 == 0 else 0.84, lean(j / 8)) for j in range(9)]
    pts = [p for row in rows for p in row]
    faces = [(j * 18 + (k + 1) % 18, j * 18 + k, (j + 1) * 18 + k, (j + 1) * 18 + (k + 1) % 18) for j in range(8) for k in range(18)]
    one.poly(pts, faces, [shade(color, (1.12 if j % 2 else 0.7)) for j in range(8) for _ in range(18)])
    for f, low, high in ((0, -0.2, 0.02), (0.5, -0.07, 0.07), (1, -0.02, 0.2)):  # the three boards
        a, b = outline(1.06, lambda z: lean(f)(z) + low), outline(1.06, lambda z: lean(f)(z) + high)
        faces = [(k, (k + 1) % 18, 18 + (k + 1) % 18, 18 + k)[::-1] for k in range(18)] + [tuple(range(18)), tuple(range(35, 17, -1))]
        one.poly(a + b, faces, [shade(OAK, 0.86)] * 18 + [shade(OAK_DARK, 0.9), OAK])
        if f != 0.5:
            for k in range(0, 18):
                p = np.array(b[k] if f else a[k])
                rivet(one, p * (0.95, 1, 0.95) + (0, 0.005 if f else -0.005, 0), 0.055, BRASS, (0, 1 if f else -1, 0))
    for x in (-0.55, 0, 0.55):  # battens on the lid
        block(one, (x, lean(1)(-0.3) + 0.2, -0.45), (0.2, 0.12, long * 0.55), OAK_DARK, 0.03, pitch=math.degrees(math.atan2(0.45 * open_, long / 2)) * 1.0)
    turned(one, (0, 1.72, long / 2 - 0.15), [(0.34, 0), (0.3, 0.3), (0.17, 0.5), (0.13, 1.15), (0.17, 1.2), (0.17, 1.3)], lambda i, k: (BRASS, IRON, IRON, BRASS, BRASS)[i], 12, pitch=90)
    for x in (-1, 1):  # the frame
        for z in (-long * 0.3, long * 0.28):
            block(one, (x * wide * 0.56, 0, z), (0.32, 1.5 if z > 0 else 4.4, 0.32), tone(OAK_DARK), 0.05)
        block(one, (x * wide * 0.56, 1.2, 0), (0.26, 0.26, long * 0.75), tone(OAK), 0.05)
        block(one, (x * wide * 0.56, 0.3, 0), (0.2, 0.2, long * 0.6), tone(OAK), 0.04)
    block(one, (0, 4.4, -long * 0.3), (wide * 1.12 + 0.7, 0.34, 0.36), OAK_DARK, 0.06)
    bar(one, [(0, 4.95, -long * 0.72), (0, 4.9, -long * 0.3), (0, 4.6, long * 0.3), (0, 4.2, long * 0.62)], [0.12, 0.13, 0.11, 0.09], tone(OAK_LIGHT), 8)
    chain(one, (0, 4.85, -long * 0.46), (0, lean(1)(-0.92) + 0.2, -long * 0.46), 0.2)
    turned(one, (0, 4.2, long * 0.62), [(0.03, -1.1), (0.05, -0.2), (0.03, 0)], ROPE, 6)
    turned(one, (0, 3.0, long * 0.62), [(0.05, 0), (0.13, 0.05), (0.13, 0.12), (0.05, 0.18)], OAK, 8)
    return put(s, one, at, yaw)


def grindstone(s, at, yaw=0):
    """A treadle wheel over its trough, with a plank to sit on. The wheel turns about X; it is left out, for a mesh of its own (wheel)."""
    one = Shape()
    for x in (-0.55, 0.55):
        for z, lean in ((-0.95, 14), (0.95, -14)):
            block(one, (x, 0, z), (0.24, 2.15, 0.28), tone(OAK_DARK), 0.04, pitch=lean)
        block(one, (x, 1.8, 0), (0.28, 0.3, 1.9), tone(OAK), 0.05)
        block(one, (x, 0.45, 0), (0.18, 0.2, 1.9), tone(OAK), 0.04)
        turned(one, (x, 2.1, 0), [(0.16, 0), (0.16, 0.2), (0.08, 0.26)], IRON, 8)
    stack(one, (0, 0.72, 0), [(0, 0.62, 1.5, 0.05), (0.55, 0.8, 1.9, 0.05), (0.6, 0.8, 1.9, 0.05)], shade(OAK, 0.9))
    block(one, (0, 1.24, 0), (0.6, 0.05, 1.7), 0x4E7C8C, 0)
    bar(one, [(0.7, 2.12, 0), (1.0, 2.12, 0), (1.0, 1.7, 0.1), (1.32, 1.7, 0.1)], 0.055, IRON, 6)
    bar(one, [(1.12, 1.7, 0.1), (1.12, 0.9, 0.3), (0.95, 0.22, 0.6)], 0.045, IRON, 6)
    block(one, (0.7, 0.12, 0.5), (0.6, 0.1, 1.7), OAK, 0.03, pitch=-5)
    block(one, (0, 1.4, 1.75), (1.3, 0.16, 0.85), tone(OAK), 0.05)
    for x in (-0.45, 0.45):
        block(one, (x, 0, 1.8), (0.16, 1.42, 0.5), tone(OAK_DARK), 0.03)
    return put(s, one, at, yaw)


def wheel(r=1.05, thick=0.34):
    """The stone of grindstone(), about its own middle; it turns about its Z."""
    s = Shape()
    q = np.random.default_rng(6)
    sides = 26
    out = r * (1 + q.uniform(-0.018, 0.008, sides))
    pts = [(math.sin(2 * math.pi * k / sides) * out[k] * f, math.cos(2 * math.pi * k / sides) * out[k] * f, z) for f, z in ((0.93, -thick / 2), (1, -thick / 3), (1, thick / 3), (0.93, thick / 2)) for k in range(sides)]
    faces = [(i * sides + k, (i + 1) * sides + k, (i + 1) * sides + (k + 1) % sides, i * sides + (k + 1) % sides) for i in range(3) for k in range(sides)]
    faces += [tuple(range(sides)), tuple(3 * sides + k for k in reversed(range(sides)))]
    s.poly(pts, faces, [tone(0x9A948C, 0.08) if i == 1 else 0xB4AEA4 for i in range(3) for _ in range(sides)] + [0x8E887F] * 2)
    for z, w in ((thick / 2, 1), (-thick / 2, -1)):
        put(s, Shape().box((0, 0.04, 0), (0.5, 0.08, 0.5), IRON), (0, 0, z), pitch=90 * w)
        for k in range(4):
            rivet(s, (math.sin(k * math.pi / 2 + 0.78) * 0.24, math.cos(k * math.pi / 2 + 0.78) * 0.24, z + w * 0.085), 0.04, EDGE, (0, 0, w))
    s.beam((0, 0, -0.7), (0, 0, 0.78), 0.18, STEEL, 8)
    return s


def ingots(s, at, yaw=0, color=0x8C93A3, rows=3):
    for j in range(rows):
        n = rows + 1 - j
        for k in range(n):
            one = Shape()
            stack(one, (0, 0, 0), [(0, 0.36, 1.1, 0.03), (0.25, 0.26, 0.98, 0.03)], tone(color, 0.08))
            p = turn(((k - (n - 1) / 2) * 0.4, 0, rng.uniform(-0.05, 0.05)), yaw)
            put(s, one, (at[0] + p[0], at[1] + j * 0.26, at[2] + p[2]), yaw + rng.uniform(-3, 3))
    return s


# ---------------------------------------------------------------- stores
def barrel(s, at, r=1.0, high=None, color=OAK, inside=None, yaw=0, tilt=0, metal=IRON):
    """Staves with a belly, four hoops. inside fills it to near the brim with that colour; otherwise it has a lid with a bung."""
    one, high, n = Shape(), high or SIZE["barrel"], 14
    rows = [(0.84, 0), (0.93, 0.14), (1.0, 0.36), (1.02, 0.5), (1.0, 0.64), (0.93, 0.86), (0.84, 1)]
    for k in range(n):
        a, b, c = 2 * math.pi * (k + 0.045) / n, 2 * math.pi * (k + 0.955) / n, tone(color, 0.13)
        pts = [(math.sin(t) * r * f, y * high, math.cos(t) * r * f) for f, y in rows for t in (a, b)]
        faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(6)]
        one.poly(pts, faces, [shade(c, (0.8, 0.94, 1, 1, 1.02, 1.08)[i]) for i in range(6)])
        rim = [(math.sin(t) * r * f, high * y, math.cos(t) * r * f) for f, y in ((0.84, 1), (0.74, 1), (0.74, 0.9)) for t in (a, b)]
        one.poly(rim, [(0, 1, 3, 2), (2, 3, 5, 4)], [shade(c, 1.3), shade(c, 0.6)])
    turned(one, (0, 0.02, 0), [(r * 0.82, 0), (r * 0.92, high * 0.15), (r * 0.98, high * 0.5), (r * 0.92, high * 0.85), (r * 0.8, high * 0.9)], shade(color, 0.35), n)
    for y, f in ((0.06, 0.885), (0.25, 0.975), (0.7, 0.985), (0.9, 0.9)):
        hoop(one, (0, y * high, 0), r * f, 0.05, 0.15 if 0.1 < y < 0.8 else 0.12, tone(metal), n * 2)
    for y, f in ((0.25, 0.975), (0.7, 0.985)):
        rivet(one, (0, y * high + 0.075, r * f + 0.05), 0.045)
    if inside is None:
        boards(one, (-r * 0.5, r * 0.5), (high * 0.92, high * 0.95), (-r * 0.5, r * 0.5), shade(color, 1.05), 3, c=0.02)
        turned(one, (0, high * 0.9, 0), [(r * 0.75, 0), (r * 0.75, high * 0.03)], shade(color, 0.9), n)
        turned(one, (r * 0.36, high * 0.95, 0.1), [(0.1, 0), (0.08, 0.12)], OAK_DARK, 8)
    else:
        turned(one, (0, high * 0.86, 0), [(r * 0.76, 0), (r * 0.76, 0.05)], inside, n)
    return put(s, one, at, yaw, tilt)


def bucket(s, at, r=0.5, high=0.95, color=OAK, inside=None, yaw=0, up=True):
    one, n = Shape(), 10
    for k in range(n):
        a, b, c = 2 * math.pi * (k + 0.05) / n, 2 * math.pi * (k + 0.95) / n, tone(color, 0.12)
        one.poly([(math.sin(t) * r * f, y, math.cos(t) * r * f) for f, y in ((0.8, 0), (1, high), (0.88, high), (0.74, 0.12)) for t in (a, b)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], [c, shade(c, 1.3), shade(c, 0.6)])
    turned(one, (0, 0.02, 0), [(r * 0.8, 0), (r * 0.8, 0.1)], shade(color, 0.5), n)
    for y, f in ((0.16, 0.83), (0.68, 0.94)):
        hoop(one, (0, y * high, 0), r * f, 0.035, 0.09, IRON, n * 2)
    if inside:
        turned(one, (0, high * 0.72, 0), [(r * 0.88, 0), (r * 0.9, 0.04)], inside, n)
    y = 0.72 if up else 0.2
    bar(one, [(-r, high * 0.94, 0), (-r * 0.8, high + y * 0.6, (1 - up) * r * 0.7), (0, high + y * 0.8, (1 - up) * r), (r * 0.8, high + y * 0.6, (1 - up) * r * 0.7), (r, high * 0.94, 0)], 0.035, IRON, 5, smooth=3)
    return put(s, one, at, yaw)


def crate(s, at, w=None, yaw=0, color=OAK_LIGHT, lid=True):
    """Boards between corner posts, with a brace across each side."""
    one, w = Shape(), w or SIZE["crate"]
    h = w / 2
    one.box((0, h, 0), (w * 0.9, w * 0.94, w * 0.9), shade(color, 0.35))
    for f in range(4):
        wall = Shape()
        for k in range(4):
            block(wall, (0, 0.03 + k * w / 4, h - 0.08), (w - 0.1, w / 4 - 0.05, 0.12), tone(color, 0.12), 0.025)
        for x in (-1, 1):
            block(wall, (x * (h - 0.12), 0, h - 0.02), (0.26, w, 0.12), tone(shade(color, 0.8)), 0.03)
        for y in (0, w - 0.24):
            block(wall, (0, y, h - 0.02), (w - 0.5, 0.24, 0.1), tone(shade(color, 0.86)), 0.03)
        put(wall, block(Shape(), (0, -w * 0.42, 0), (0.24, w * 0.84, 0.08), shade(color, 0.92), 0.02), (0, h, h), roll=40 if f % 2 else -40)
        for x in (-1, 1):
            for y in (0.12, w - 0.12):
                rivet(wall, (x * (h - 0.12), y, h + 0.04), 0.035, IRON)
        put(one, wall, yaw=90 * f)
    if lid:
        boards(one, (-h, h), (w, w + 0.1), (-h, h), color, 4, c=0.025)
    return put(s, one, at, yaw)


def sack(s, at, r=0.72, color=0xC7AF7F, yaw=0, tilt=0, open_=None):
    """A filled sack, slumped, with a tied neck; open_ shows what is in it instead."""
    one, q, sides = Shape(), np.random.default_rng(int(abs(at[0] * 13 + at[2] * 7) * 10)), 12
    rows = [(0.75, 0), (1.05, 0.22), (1.12, 0.55), (1.0, 1.0), (0.78, 1.35), (0.34, 1.62), (0.24, 1.72), (0.42, 1.95), (0.36, 1.98)]
    rows = rows[:5] + [(0.86, 1.46), (0.92, 1.4), (0.8, 1.3)] if open_ else rows
    lump = 1 + 0.07 * np.sin(np.arange(sides) * 2.6 + q.uniform(0, 6)) + q.uniform(-0.04, 0.04, sides)
    pts = [(math.sin(2 * math.pi * k / sides + i * 0.05) * r * f * lump[k], y * r, math.cos(2 * math.pi * k / sides + i * 0.05) * r * f * lump[k] * 0.86) for i, (f, y) in enumerate(rows) for k in range(sides)]
    faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(rows) - 1) for k in range(sides)]
    cols = [shade(color, (0.9 if k % 2 else 1.04) * (1.12 if i == 5 and open_ else 1)) for i in range(len(rows) - 1) for k in range(sides)]
    faces += [tuple((len(rows) - 1) * sides + k for k in range(sides))]
    one.poly(pts, faces, cols + [open_ or shade(color, 0.7)])
    if open_:
        for _ in range(16):
            a, d = q.uniform(0, 6.28), q.uniform(0, 0.62) * r
            one.rock((math.sin(a) * d, 1.33 * r + 0.05, math.cos(a) * d * 0.86), (0.3 * r, 0.28 * r, 0.3 * r), tone(open_, 0.2), int(q.integers(999)), 8)
    else:
        hoop(one, (0, 1.6 * r, 0), 0.25 * r, 0.05, 0.1, ROPE, 9)
    return put(s, one, at, yaw, tilt)


def logs(s, at, across=5, long=3.0, r=0.32, yaw=0):
    """A stack of cut wood, its ends to +Z."""
    one, q = Shape(), np.random.default_rng(12)
    for j in range(across):
        for k in range(across - j):
            w = r * q.uniform(0.85, 1.05)
            x, y, z = (k - (across - j - 1) / 2) * r * 2.02, r + j * r * 1.76, q.uniform(-0.15, 0.15)
            turned(one, (x, y, z - long / 2), [(w * 0.96, 0), (w, 0.1), (w, long - 0.1), (w * 0.94, long)], lambda i, k_: shade(BARK, 1.35 if k_ % 2 else 1.05), 9, pitch=90)
            for f, c in ((0.86, OAK_LIGHT), (0.55, OAK), (0.42, OAK_LIGHT)):
                turned(one, (x, y, z + long / 2 - 0.01), [(w * f, 0), (w * f, 0.03 + (1 - f) * 0.02)], c, 9, pitch=90)
    return put(s, one, at, yaw)


def heap(s, at, wide, high, deep, color, count=60, size=0.5, seed=0):
    """A pile of coal, ore or rubble."""
    q = np.random.default_rng(seed)
    s.rock((at[0], at[1] + high * 0.2, at[2]), (wide * 0.95, high * 1.5, deep * 0.95), shade(color, 0.8), seed, 26)
    for _ in range(count):
        a, d = q.uniform(0, 6.28), math.sqrt(q.uniform(0, 1))
        y = high * (1 - d ** 1.5) * 0.92
        w = size * q.uniform(0.6, 1.35)
        s.rock((at[0] + math.cos(a) * d * wide / 2, at[1] + y + w * 0.15, at[2] + math.sin(a) * d * deep / 2), (w, w * 0.8, w), shade(color, q.uniform(0.75, 1.5)), int(q.integers(9999)), 8)
    return s


# ---------------------------------------------------------------- furniture
def workbench(s, at, wide=6.0, yaw=0, deep=1.9, color=OAK, vise=True, drawers=True):
    one, h = Shape(), SIZE["bench"]
    boards(one, (-wide / 2, wide / 2), (h - 0.24, h), (-deep / 2, deep / 2), color, 4, "x", 0.05, 0.03)
    for x in (-1, 1):
        for z in (-1, 1):
            block(one, (x * (wide / 2 - 0.4), 0, z * (deep / 2 - 0.25)), (0.36, h - 0.24, 0.36), tone(shade(color, 0.7)), 0.05)
        block(one, (x * (wide / 2 - 0.4), 0.45, 0), (0.24, 0.24, deep - 0.7), tone(shade(color, 0.75)), 0.04)
    block(one, (0, h - 0.6, deep / 2 - 0.2), (wide - 0.9, 0.34, 0.16), tone(shade(color, 0.8)), 0.04)
    boards(one, (-wide / 2 + 0.5, wide / 2 - 0.5), (0.68, 0.8), (-deep / 2 + 0.2, deep / 2 - 0.2), shade(color, 0.85), 3, "x", 0.03)
    if drawers:
        block(one, (wide * 0.22, h - 1.25, 0.05), (1.7, 1.0, deep - 0.4), shade(color, 0.62), 0.04)
        for y in (h - 1.2, h - 0.72):
            block(one, (wide * 0.22, y, deep / 2 - 0.13), (1.5, 0.4, 0.1), tone(color), 0.04)
            turned(one, (wide * 0.22, y + 0.2, deep / 2 - 0.08), [(0.05, 0), (0.09, 0.05), (0.04, 0.1)], BRASS, 8, pitch=90)
    if vise:
        x = -wide * 0.3
        block(one, (x, h - 0.5, deep / 2 + 0.06), (0.75, 0.62, 0.2), IRON, 0.04)
        block(one, (x, h - 0.5, deep / 2 + 0.5), (0.75, 0.66, 0.2), shade(IRON, 1.2), 0.05)
        bar(one, [(x, h - 0.24, deep / 2 + 0.1), (x, h - 0.24, deep / 2 + 0.95)], 0.08, STEEL, 8)
        bar(one, [(x - 0.36, h - 0.24, deep / 2 + 0.9), (x + 0.36, h - 0.24, deep / 2 + 0.9)], 0.04, STEEL, 6)
        for d in (-0.38, 0.38):
            turned(one, (x + d, h - 0.3, deep / 2 + 0.9), [(0.05, 0), (0.07, 0.06), (0.05, 0.12)], STEEL, 6)
    return put(s, one, at, yaw)


def tool_board(s, at, wide=5.0, yaw=0, back=OAK_DARK):
    """A board on the wall with everything in reach: hammers, tongs, files, a saw, shears. at is the floor under its middle."""
    one = Shape()
    for k in range(4):
        block(one, (0, 3.3 + k * 0.78, 0.08), (wide, 0.74, 0.12), tone(back, 0.1), 0.03)
    for y in (3.25, 6.4):
        block(one, (0, y, 0.12), (wide + 0.3, 0.16, 0.24), shade(back, 1.35), 0.04)
    n = int(wide / 0.62)
    for k in range(n):
        x = -wide / 2 + (k + 0.5) * wide / n
        turned(one, (x, 6.12, 0.12), [(0.045, 0), (0.045, 0.24), (0.07, 0.3)], STEEL, 6, pitch=90)
        if k % 3 == 0:
            hammer(one, (x, 5.35, 0.2), roll=90, kind=k % 2, long=1.3)
        elif k % 3 == 1:
            put(one, tongs(Shape(), (0, 0, 0), long=1.6), (x, 5.35, 0.2), yaw=0, pitch=90, roll=90)
        else:
            block(one, (x, 4.7, 0.24), (0.15, 1.05, 0.05), STEEL, 0.02)
            turned(one, (x, 5.72, 0.24), [(0.05, 0), (0.09, 0.08), (0.08, 0.4), (0.05, 0.46)], tone(OAK_LIGHT), 7)
    for k in range(5):
        horseshoe(one, (-wide / 2 + 0.7 + k * (wide - 1.4) / 4, 3.95, 0.2), pitch=90)
    return put(s, one, at, yaw)


def stool(s, at, yaw=0, color=OAK, cover=None):
    one, h = Shape(), SIZE["seat"]
    turned(one, (0, h - 0.18, 0), [(0.56, 0), (0.62, 0.05), (0.62, 0.14), (0.56, 0.18)], tone(color), 14)
    if cover:
        turned(one, (0, h, 0), [(0.54, 0), (0.58, 0.07), (0.4, 0.15), (0.1, 0.17)], cover, 14)
    for k in range(3):
        a = k * 2.094 + 0.5
        bar(one, [(math.sin(a) * 0.62, 0, math.cos(a) * 0.62), (math.sin(a) * 0.32, h - 0.15, math.cos(a) * 0.32)], [0.07, 0.09], shade(color, 0.8), 7)
        b = a + 2.094
        bar(one, [(math.sin(a) * 0.5, 0.5, math.cos(a) * 0.5), (math.sin(b) * 0.5, 0.5, math.cos(b) * 0.5)], 0.045, shade(color, 0.9), 5)
    return put(s, one, at, yaw)


def chair(s, at, yaw=0, color=OAK, cover=None):
    one, h = Shape(), SIZE["seat"]
    for x in (-0.55, 0.55):
        block(one, (x, 0, 0.5), (0.15, h, 0.15), color, 0.03)
        block(one, (x, 0, -0.52), (0.15, 3.1, 0.15), color, 0.03, pitch=-3)
        turned(one, (x, 3.08, -0.68), [(0.06, 0), (0.1, 0.1), (0.03, 0.2)], shade(color, 1.2), 7)
        block(one, (x, 0.45, 0), (0.09, 0.1, 0.95), shade(color, 0.85), 0.02)
    boards(one, (-0.65, 0.65), (h - 0.1, h), (-0.6, 0.62), color, 3, c=0.03)
    for y in (1.9, 2.4, 2.85):
        block(one, (0, y, -0.62 - (y - 1.9) * 0.05), (1.05, 0.2, 0.09), tone(color), 0.03)
    if cover:
        block(one, (0, h, 0.02), (1.1, 0.16, 1.05), cover, 0.07)
    return put(s, one, at, yaw)


def table(s, at, wide=3.6, deep=2.2, yaw=0, color=OAK):
    one, h = Shape(), SIZE["table"]
    boards(one, (-wide / 2, wide / 2), (h - 0.17, h), (-deep / 2, deep / 2), color, 4, "x", 0.04, 0.025)
    for x in (-1, 1):
        for z in (-1, 1):
            turned(one, (x * (wide / 2 - 0.3), 0, z * (deep / 2 - 0.3)), [(0.1, 0), (0.13, 0.1), (0.08, 0.3), (0.13, 0.75), (0.09, 1.2), (0.14, 1.5), (0.14, h - 0.17)], tone(shade(color, 0.8)), 8)
        block(one, (x * (wide / 2 - 0.3), h - 0.45, 0), (0.1, 0.28, deep - 0.7), shade(color, 0.85), 0.02)
    for z in (-1, 1):
        block(one, (0, h - 0.45, z * (deep / 2 - 0.3)), (wide - 0.7, 0.28, 0.1), shade(color, 0.85), 0.02)
    return put(s, one, at, yaw)


def bed(s, at, yaw=0, wide=None, color=OAK_DARK, cover=0x5A4FA8, fold=0xE9E0CF):
    """The head at -Z. A quilt of patches, a rumpled fold and two pillows."""
    one, w, l = Shape(), wide or SIZE["bed"][0], SIZE["bed"][1]
    for z, h in ((-l / 2, 3.0), (l / 2, 1.9)):
        for x in (-1, 1):
            block(one, (x * w / 2, 0, z), (0.24, h, 0.24), color, 0.05)
            turned(one, (x * w / 2, h, z), [(0.08, 0), (0.16, 0.1), (0.14, 0.24), (0.03, 0.34)], shade(color, 1.4), 8)
        for k in range(5):
            block(one, (-w / 2 + (k + 0.5) * w / 5, 0.7, z), (w / 5 - 0.05, h - 1.1, 0.1), tone(shade(color, 1.2)), 0.03)
        block(one, (0, h - 0.45, z), (w - 0.1, 0.24, 0.18), shade(color, 1.1), 0.05)
    for x in (-1, 1):
        block(one, (x * w / 2, 0.6, 0), (0.16, 0.42, l - 0.2), shade(color, 1.1), 0.04)
    block(one, (0, 0.8, 0), (w - 0.2, 0.55, l - 0.25), fold, 0.14)
    n, m = 4, 6
    for i in range(n):
        for j in range(m):
            c = shade(cover, (1.0, 1.25, 0.82)[(i + j * 2) % 3])
            block(one, (-w / 2 + (i + 0.5) * w / n, 1.26 + rng.uniform(0, 0.05), -0.9 + (j + 0.5) * (l / 2 + 0.85) / m), (w / n + 0.02, 0.2, (l / 2 + 0.85) / m + 0.02), c, 0.07)
    for x in (-1, 1):  # the quilt hangs over the sides
        for j in range(m):
            block(one, (x * (w / 2 + 0.06), 0.62 + 0.08 * (j % 2), -0.9 + (j + 0.5) * (l / 2 + 0.85) / m), (0.14, 0.8, (l / 2 + 0.85) / m), shade(cover, (0.9, 1.1)[j % 2]), 0.05)
    block(one, (0, 1.36, -1.05), (w + 0.1, 0.22, 0.75), fold, 0.1, pitch=3)
    for x in (-1, 1):
        stone(one, (x * w * 0.23, 1.3, -l / 2 + 0.85), (w * 0.43, 0.42, 0.95), 0xF1EADC, np.random.default_rng(5), 10)
    return put(s, one, at, yaw)


def chest(s, at, yaw=0, wide=2.4, color=OAK, metal=BRASS):
    one, d, h = Shape(), wide * 0.55, wide * 0.4
    for k in range(3):
        block(one, (0, 0.08 + k * h / 3, 0), (wide, h / 3 - 0.02, d), tone(color, 0.09), 0.04)
    pts = [(math.cos(a) * d / 2 * 1.02, h + 0.1 + math.sin(a) * d * 0.34) for a in np.linspace(0, math.pi, 8)]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        one.hull([(x, y, z) for x in (-wide / 2, wide / 2) for y, z in ((y0, z0), (y1, z1), (h + 0.1, z0 * 0.5), (h + 0.1, z1 * 0.5))], tone(color, 0.1))
    for x in (-wide * 0.36, wide * 0.36):
        block(one, (x, 0.05, 0), (0.2, h + 0.06, d + 0.08), metal, 0.03)
        for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
            one.hull([(x + q, y + 0.05 * (y > h + 0.12), z * 1.03) for q in (-0.1, 0.1) for y, z in ((y0, z0), (y1, z1), (y0 - 0.08, z0 * 0.92), (y1 - 0.08, z1 * 0.92))], metal)
    block(one, (0, h - 0.24, d / 2 + 0.03), (0.42, 0.5, 0.12), metal, 0.04)
    block(one, (0, h - 0.1, d / 2 + 0.09), (0.08, 0.16, 0.03), COAL, 0)
    return put(s, one, at, yaw)


def shelves(s, at, wide=4.0, high=None, deep=1.0, yaw=0, color=OAK, rows=4, fill=True):
    """A standing shelf, its back to -Z. Rows of small things unless fill is off."""
    one, high = Shape(), high or SIZE["shelf"]
    for x in (-1, 1):
        block(one, (x * (wide / 2 - 0.08), 0, 0), (0.18, high, deep), tone(shade(color, 0.8)), 0.04)
    for k in range(5):
        block(one, (-wide / 2 + (k + 0.5) * wide / 5, 0.1, -deep / 2 + 0.05), (wide / 5 - 0.03, high - 0.2, 0.08), tone(shade(color, 0.7), 0.1), 0.02)
    one.box((0, high / 2, -deep / 2 + 0.01), (wide - 0.2, high - 0.2, 0.05), shade(color, 0.5))  # no wall shows through the joints
    block(one, (0, high - 0.05, 0), (wide + 0.3, 0.2, deep + 0.2), tone(color), 0.06)
    for k in range(rows):
        y = 0.35 + k * (high - 0.9) / (rows - 0.4)
        block(one, (0, y, 0), (wide - 0.2, 0.14, deep - 0.06), tone(color), 0.03)
        if fill:
            things(one, (-wide / 2 + 0.3, wide / 2 - 0.3), y + 0.14, 0.05, (high - 0.9) / (rows - 0.4) - 0.35, k)
    return put(s, one, at, yaw)


GLAZE = (0x8E4F3C, 0x3F7F86, 0x5A4FA8, 0xC79A4B, 0x6E8C5A, 0xB8506E)


def things(s, x, y, z, room, seed=0):
    """A row of small household things along X at height y: jars, bottles, books, boxes, a stack of plates."""
    q, at = np.random.default_rng(seed + 40), x[0]
    while at < x[1] - 0.25:
        kind, c = int(q.integers(6)), GLAZE[int(q.integers(len(GLAZE)))]
        if kind == 0:
            w = jar(s, (at + 0.28, y, z), 0.26, min(room, 0.72), c)
        elif kind == 1:
            w = bottle(s, (at + 0.18, y, z), min(room, 0.95), c)
        elif kind in (2, 3):
            w = 0.0
            for _ in range(int(q.integers(3, 6))):
                t, h = q.uniform(0.11, 0.2), min(room, q.uniform(0.62, 0.9))
                book(s, (at + w + t / 2, y, z), (t, h, 0.6), GLAZE[int(q.integers(len(GLAZE)))], q.uniform(-2, 5))
                w += t + 0.015
        elif kind == 4:
            for k in range(4):
                turned(s, (at + 0.35, y + k * 0.07, z), [(0.16, 0), (0.34, 0.06), (0.32, 0.075)], shade(0xDCCFB6, 1 - 0.06 * (k % 2)), 12)
            w = 0.7
        else:
            block(s, (at + 0.32, y, z), (0.6, min(room, 0.42), 0.5), tone(OAK_LIGHT), 0.04)
            block(s, (at + 0.32, y + min(room, 0.42), z), (0.64, 0.07, 0.54), BRASS, 0.02)
            w = 0.64
        at += w + q.uniform(0.06, 0.24)
    return s


def jar(s, at, r, high, color, cork=True):
    turned(s, at, [(r * 0.62, 0), (r, high * 0.3), (r, high * 0.55), (r * 0.6, high * 0.82), (r * 0.72, high * 0.88), (r * 0.7, high * 0.92)], lambda i, k: shade(color, (0.85, 1, 1.12, 1.25, 0.8)[i]), 11)
    if cork:
        turned(s, (at[0], at[1] + high * 0.9, at[2]), [(r * 0.55, 0), (r * 0.6, high * 0.1)], 0xB08A5E, 9)
    return r * 2


def bottle(s, at, high, color):
    r = high * 0.19
    turned(s, at, [(r * 0.9, 0), (r, 0.05), (r, high * 0.5), (r * 0.4, high * 0.68), (r * 0.36, high * 0.9), (r * 0.5, high * 0.91), (r * 0.5, high * 0.95)], lambda i, k: shade(color, 1.3 if k == 1 else (0.9, 1, 1.05, 1.1, 1.3, 1.3)[i]), 9)
    turned(s, (at[0], at[1] + high * 0.94, at[2]), [(r * 0.3, 0), (r * 0.34, high * 0.07)], 0xB08A5E, 7)
    return r * 2


def book(s, at, size, color, lean=0):
    w, h, d = size
    one = Shape()
    for x in (-1, 1):
        one.box((x * (w / 2 - 0.012), h / 2, 0), (0.024, h, d), color)
    one.box((0, h / 2, d / 2 - 0.012), (w, h, 0.03), shade(color, 1.15)).box((0, h / 2, -0.02), (w * 0.8, h * 0.94, d * 0.94), 0xE9DFC8)
    for y in (0.2, 0.78):
        one.box((0, h * y, d / 2 + 0.006), (w * 1.02, 0.05, 0.02), BRASS)
    return put(s, one, at, roll=lean)


def mug(s, at, color=0x8E6A48, yaw=0):
    turned(s, at, [(0.17, 0), (0.19, 0.04), (0.17, 0.36), (0.19, 0.4), (0.14, 0.4)], lambda i, k: shade(color, (0.8, 1, 1.25, 0.9)[i]), 10)
    turned(s, (at[0], at[1] + 0.33, at[2]), [(0.14, 0), (0.14, 0.02)], 0xE8D7A8, 10)
    p = [turn((0, y, z), yaw) + np.array(at) for y, z in ((0.34, 0.17), (0.32, 0.31), (0.12, 0.3), (0.08, 0.18))]
    return bar(s, p, 0.03, shade(color, 0.9), 5)


def loaf(s, at, yaw=0, color=0xBE8146):
    one = Shape()
    turned(one, (-0.42, 0.16, 0), [(0.06, 0), (0.18, 0.1), (0.23, 0.3), (0.23, 0.54), (0.18, 0.74), (0.06, 0.84)], lambda i, k: shade(color, 1.1 if k in (2, 3, 4) else 0.92), 9, roll=-90, squash=1.15)
    for x in (-0.2, 0, 0.2):
        one.box((x, 0.375, 0), (0.05, 0.05, 0.3), 0xF0DCA8, 28)
    return put(s, one, at, yaw)


def plate(s, at, color=0xE4D9C4):
    return turned(s, at, [(0.18, 0), (0.36, 0.05), (0.38, 0.08), (0.3, 0.05)], lambda i, k: shade(color, (0.8, 1.06, 0.95)[i]), 14)


def candle(s, g, at, high=0.5, wax=0xEFE6D0, metal=BRASS):
    """The flame goes into g."""
    turned(s, at, [(0.22, 0), (0.24, 0.04), (0.08, 0.07), (0.08, 0.14)], metal, 10)
    turned(s, (at[0], at[1] + 0.1, at[2]), [(0.085, 0), (0.08, high - 0.02), (0.05, high)], wax, 8)
    turned(g, (at[0], at[1] + 0.1 + high, at[2]), [(0.02, 0), (0.06, 0.08), (0.035, 0.18), (0.005, 0.28)], 0xC98A2E, 6)


def lantern(s, g, at, k=1.0, metal=IRON, light=0xA2651F):
    """Hangs from `at`, 1.5 high: a ring, a cap, six bars and a light."""
    one, lit = Shape(), Shape()
    hoop(one, (0, -0.18, 0), 0.09, 0.03, 0.05, metal, 8, pitch=90)
    turned(one, (0, -0.55, 0), [(0.42, 0), (0.44, 0.05), (0.2, 0.22), (0.07, 0.34)], metal, 6)
    turned(one, (0, -1.45, 0), [(0.2, 0), (0.36, 0.08), (0.36, 0.14)], metal, 6)
    for a in np.arange(6) * math.pi / 3:
        bar(one, [(math.sin(a) * 0.35, -1.35, math.cos(a) * 0.35), (math.sin(a) * 0.38, -0.52, math.cos(a) * 0.38)], 0.03, metal, 4)
    turned(lit, (0, -1.31, 0), [(0.27, 0), (0.3, 0.1), (0.3, 0.7), (0.27, 0.76)], light, 6, yaw=30)
    put(s, one, at, k=k)
    put(g, lit, at, k=k)


def rug(s, at, wide, deep, colors, yaw=0):
    """Woven bands with a fringe; it lies 0.06 high."""
    one = Shape()
    for k, (f, y) in enumerate(((1, 0.03), (0.86, 0.045), (0.74, 0.06), (0.5, 0.075))):
        w, d, c = wide - (1 - f) * min(wide, deep), deep - (1 - f) * min(wide, deep), colors[k % len(colors)]
        one.box((0, y / 2, 0), (w, y, d), c)
    n = int(wide / 0.3)
    for k in range(n):
        for z in (-1, 1):
            one.box((-wide / 2 + (k + 0.5) * wide / n, 0.015, z * (deep / 2 + 0.12)), (0.1, 0.03, 0.26), 0xE4D9C4)
    for x in np.linspace(-wide * 0.3, wide * 0.3, 3):
        one.box((x, 0.045, 0), (0.5, 0.09, 0.5), colors[0], 45)
    return put(s, one, at, yaw)


def basket(s, at, r=0.7, high=0.8, color=0xB08A54, inside=None):
    n = 16
    for j in range(5):
        f = 0.8 + 0.05 * j
        turned(s, (at[0], at[1] + j * high / 5, at[2]), [(r * f, 0), (r * (f + 0.05), high / 10), (r * (f + 0.03), high / 5)], lambda i, k, j=j: shade(color, 1.15 if (k + j) % 2 else 0.8), n)
    hoop(s, (at[0], at[1] + high - 0.04, at[2]), r * 0.96, 0.09, 0.1, shade(color, 1.1), n)
    if inside:
        q = np.random.default_rng(3)
        for _ in range(14):
            a, d = q.uniform(0, 6.28), math.sqrt(q.uniform(0, 1)) * r * 0.75
            s.rock((at[0] + math.sin(a) * d, at[1] + high + 0.03, at[2] + math.cos(a) * d), (0.34,) * 3, tone(inside, 0.14), int(q.integers(999)), 10)
    return s


# ---------------------------------------------------------------- stand-ins for goods, at the size a player carries them
def sword(s, at=(0, 0, 0), yaw=0, pitch=0, roll=0, grip=0x6B2F3F, long=None, metal=BRASS):
    """Point down at y = 0, the pommel at the top: 3.4 long. A fuller, a guard that curls, a wound grip."""
    one, long = Shape(), long or SIZE["sword"]
    b = long - 0.95
    for z in (-1, 1):
        rows = [(0, 0), (0.12, 0.5), (0.15, b)]
        pts = [(x * w, y, 0) for w, y in rows[1:] for x in (-1, 1)] + [(x * 0.045, y, z * 0.045) for _, y in rows[1:] for x in (-1, 1)] + [(0, 0, 0)]
        faces = [(0, 4, 6, 2), (4, 5, 7, 6), (5, 1, 3, 7), (8, 4, 0), (8, 5, 4), (8, 1, 5)]
        one.poly(pts, faces if z > 0 else [f[::-1] for f in faces], [EDGE, shade(STEEL, 0.9), shade(EDGE, 0.88), EDGE, STEEL, shade(EDGE, 0.88)])
    bar(one, [(-0.46, b + 0.12, 0), (-0.3, b + 0.02, 0), (0, b, 0), (0.3, b + 0.02, 0), (0.46, b + 0.12, 0)], [0.05, 0.07, 0.09, 0.07, 0.05], metal, 7)
    for k in range(6):
        turned(one, (0, b + 0.08 + k * 0.1, 0), [(0.06, 0), (0.078, 0.04), (0.06, 0.1)], shade(grip, 1.15 if k % 2 else 0.9), 8)
    turned(one, (0, b + 0.68, 0), [(0.05, 0), (0.12, 0.08), (0.12, 0.16), (0.05, 0.25)], metal, 9)
    return put(s, one, at, yaw, pitch, roll)


def shield(s, at=(0, 0, 0), yaw=0, pitch=0, roll=0, field=0x3F7F86, metal=BRASS, k=1.0):
    """Stands on its point, 2.7 high, its face to +Z."""
    one = Shape()
    edge = [(-0.95, 2.45), (0, 2.65), (0.95, 2.45), (1.0, 1.5), (0.72, 0.7), (0, 0), (-0.72, 0.7), (-1.0, 1.5)]
    mid = np.array((0, 1.5))
    rings = [[(*(mid + (np.array(p) - mid) * f), z) for p in edge] for f, z in ((1, 0), (1, 0.1), (0.9, 0.16), (0.88, 0.12), (0.45, 0.3))]
    pts = [p for ring in rings for p in ring] + [(0, 1.5, 0.36)]
    faces = [(i * 8 + (j + 1) % 8, i * 8 + j, (i + 1) * 8 + j, (i + 1) * 8 + (j + 1) % 8) for i in range(4) for j in range(8)] + [(32 + (j + 1) % 8, 32 + j, 40) for j in range(8)] + [tuple(range(8))]
    one.poly(pts, faces, [shade(metal, 0.8)] * 8 + [shade(metal, 1.15)] * 8 + [shade(metal, 0.6)] * 8 + [shade(field, 1.12 if j % 2 else 0.95) for j in range(8)] + [shade(field, 1.3 if j % 2 else 1.1) for j in range(8)] + [OAK_DARK])
    turned(one, (0, 1.5, 0.3), [(0.3, 0), (0.28, 0.08), (0.12, 0.2), (0.02, 0.24)], metal, 10, pitch=90)
    for p in edge:
        q = mid + (np.array(p) - mid) * 0.95
        rivet(one, (*q, 0.13), 0.045, EDGE)
    return put(s, one, at, yaw, pitch, roll, k)


def axe(s, at=(0, 0, 0), yaw=0, pitch=0, roll=0, long=2.9):
    """Head up."""
    one = Shape()
    bar(one, [(0, 0, 0), (0.05, long * 0.3, 0), (0, long * 0.7, 0), (0.03, long, 0)], [0.09, 0.07, 0.07, 0.08], tone(OAK_LIGHT), 8)
    for y in (0.4, 0.55, 0.7):
        hoop(one, (0.02, y, 0), 0.07, 0.025, 0.09, LEATHER, 8)
    y = long - 0.35
    one.hull([(x, y + h, z) for x, h, z in ((-0.12, 0.16, 0.1), (-0.12, -0.16, 0.1), (-0.12, 0.16, -0.1), (-0.12, -0.16, -0.1), (0.45, 0.26, 0.05), (0.45, -0.26, 0.05), (0.45, 0.26, -0.05), (0.45, -0.26, -0.05))], IRON)
    one.hull([(x, y + h, z) for x, h, z in ((0.44, 0.26, 0.05), (0.44, -0.26, 0.05), (0.44, 0.26, -0.05), (0.44, -0.26, -0.05), (0.72, 0.5, 0), (0.8, 0.2, 0), (0.8, -0.24, 0), (0.7, -0.56, 0))], EDGE)
    return put(s, one, at, yaw, pitch, roll)


def helmet(s, at=(0, 0, 0), yaw=0, metal=STEEL, trim=BRASS):
    one = Shape()
    turned(one, (0, 0, 0), [(0.5, 0), (0.52, 0.12), (0.5, 0.45), (0.4, 0.75), (0.2, 0.93), (0.02, 1.0)], lambda i, k: shade(metal, 1.12 if k % 2 else 0.95) if i else trim, 14)
    block(one, (0, 0.36, 0.49), (0.62, 0.12, 0.06), COAL, 0.01)
    block(one, (0, 0.02, 0.5), (0.12, 0.5, 0.08), trim, 0.03)
    bar(one, [(0, 0.5, 0.52), (0, 0.95, 0.22), (0, 1.05, -0.1), (0, 0.7, -0.5)], 0.06, trim, 6, smooth=3)
    return put(s, one, at, yaw)
