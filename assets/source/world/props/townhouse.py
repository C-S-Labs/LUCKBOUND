"""Houses at player size, light enough to fill a street: walls, windows, doors, bays, balconies and roofs, each drawn as a face with cut edges.

The smithy (city_wayhaven_smithy.py) is the bar for finish; a whole house from this kit costs about what one of its walls does, because only
what a street can see is drawn. fittings.py holds the sizes and everything that stands in a room.

Axes: x along the front, the street at +Z, y = 0 the floor. Builders add to a skin `s` (stones, plaster, tiles: not solid), a glow `g` (light) and a
green `v` (leaves and blossom). Plain solid cores are the caller's, so collision stays simple. Outlines are drawn counter-clockwise, seen from outside.
"""
import colorsys
import math

import numpy as np
from fittings import BRASS, OAK, OAK_DARK, SIZE, arch_line, block, put, settle, shade, spans, tone, turned
from prop_tools import Shape
from sculpt_tools import mix

GOLD, WHITE = 0xD8A93F, 0xE9E6F2
WARM, DIM, SOFT = 0x7A6038, 0x2B4560, 0x39687A  # lamplight and a dark room behind glass; the light Fate leaves in a gap, kept low so that a street does not shout
GROUND, UPPER = SIZE["storey"], 9.6  # a ground floor and the floors above, floor to floor
rng = np.random.default_rng(640)


def reseed(n):
    global rng
    rng = np.random.default_rng(n)


# ---------------------------------------------------------------- faces
def tablet(s, pts, z, proud, color, cut=0.07, back=False):
    """A flat piece standing `proud` of the wall at z, its edge cut all round. pts are (x, y). back closes it behind, where it stands free."""
    p, n = np.array(pts, float), len(pts)
    mid = p.mean(0)
    far = np.maximum(np.linalg.norm(p - mid, axis=1), 0.01)[:, None]
    q = p + (mid - p) / far * np.minimum(cut * 1.35, far * 0.4)
    sides = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        up = -(b - a)[0] / max(np.linalg.norm(b - a), 1e-6)
        sides.append(shade(color, 1.0 + (0.22 if up > 0 else 0.26) * up))
    return s.poly([(x, y, z - 0.02) for x, y in p] + [(x, y, z + proud) for x, y in q],
                  [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1]] * back, [color, *sides] + [shade(color, 0.8)] * back)


def slip(s, x0, x1, y0, y1, z, proud, color, cut=0.07):
    return tablet(s, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, proud, color, cut)


def stones(s, x, y, z, color, high=1.3, long=2.7, holes=(), proud=0.2, spread=0.1, mossy=None):
    """Tall panels cut to fit, their joints in line: nobody laid these by hand. holes are (x0, x1, y0, y1); holes that overlap count as one."""
    high, long = min(max(high * 3.4, 3.0), y[1] - y[0]), long * 1.6
    joined = []
    for h in sorted(holes):
        if joined and h[0] < joined[-1][1] - 0.05:
            a = joined[-1]
            joined[-1] = (a[0], max(a[1], h[1]), min(a[2], h[2]), max(a[3], h[3]))
        else:
            joined.append(tuple(h))
    ys = np.linspace(*y, max(1, round((y[1] - y[0]) / high)) + 1)

    def panel(a, b, c, d):
        if b - a > 0.3 and d - c > 0.3:
            slip(s, a + 0.05, b - 0.05, c + 0.05, d - 0.05, z, proud, tone(color, spread * 0.4), 0.12)
    for a, b in spans(*x, [(h[0], h[1]) for h in joined]):
        cuts = np.linspace(a, b, max(1, round((b - a) / long)) + 1)
        for l, r in zip(cuts, cuts[1:]):
            for c, d in zip(ys, ys[1:]):
                panel(l, r, c, d)
    for h in joined:  # under and over an opening, one panel each
        l, r = max(x[0], h[0]), min(x[1], h[1])
        panel(l, r, y[0], min(h[2], y[1])), panel(l, r, max(h[3], y[0]), y[1])
    return s


def plaster(s, x, y, z, color, cell=3.0, top=None, stain=None):
    """Hand-laid plaster in soft patches. top(x) bends the upper edge, for a gable."""
    nx, ny = max(1, round((x[1] - x[0]) / cell)), max(1, round((y[1] - y[0]) / cell))
    gx, t = np.linspace(*x, nx + 1), np.linspace(0, 1, ny + 1)
    if top is not None and nx % 2:
        gx = np.linspace(*x, nx + 2)
    ends = [top(v) if top else y[1] for v in gx]
    p = [[(v, y[0] + (e - y[0]) * k, z + (rng.uniform(0, 0.1) if 0 < i < len(gx) - 1 else 0)) for k in t] for i, (v, e) in enumerate(zip(gx, ends))]
    for i in range(len(gx) - 1):
        for j in range(ny):
            c = shade(color, rng.uniform(0.95, 1.03) * (0.93 + 0.07 * t[j]))
            c = mix(c, stain, 0.25 * rng.uniform(0, 1)) if stain and j == 0 else c
            quad = [p[i][j], p[i + 1][j], p[i + 1][j + 1], p[i][j + 1]]
            s.poly(quad, [(0, 1, 2), (0, 2, 3)], [c, shade(c, 1.012)])
    return s


def quoins(s, x, y, z, color, side, wide=1.5, high=1.45):
    """A slim fin up the edge of a front, drawn to a point past its brass cuffs; side is -1 where the wall goes on to the right of it."""
    a, b = (x, x + wide * 0.6) if side < 0 else (x - wide * 0.6, x)
    m = (a + b) / 2
    tablet(s, [(a, y[0] + 0.03), (b, y[0] + 0.03), (b, y[1] - 0.9), (m, y[1] - 0.05), (a, y[1] - 0.9)], z, 0.44, color, 0.2)
    for q in (y[0] + 0.8, y[1] - 1.7):
        slip(s, a - 0.04, b + 0.04, q, q + 0.26, z, 0.54, BRASS, 0.07)
    return s


def course(s, x0, x1, y, high, z, proud, color, long=3.2, gold=None):
    """One smooth band along a wall, with a line of brass let into it where it is broad enough."""
    slip(s, x0, x1, y, y + high, z, proud, color, min(0.14, high * 0.3))
    if gold or 0.5 < high < 1.05:
        slip(s, x0 + 0.1, x1 - 0.1, y + high * 0.42, y + high * 0.42 + 0.13, z + proud - 0.02, 0.07, BRASS, 0.03)
    return s


def corbel(s, x, y, z, out=1.2, high=2.0, wide=0.55, color=WHITE):
    """A blade that sweeps out from the wall under something that stands out; y is its top."""
    line = [(0, -high * 1.25), (out * 0.1, -high * 0.8), (out * 0.36, -high * 0.36), (out * 1.02, 0)]
    for k, ((a, b), (c, d)) in enumerate(zip(line, line[1:])):
        w0, w1 = wide * (0.16, 0.3, 0.42)[k], wide * (0.3, 0.42, 0.5)[k]
        s.hull([(x + w * f, y + h, z + q) for w, q, h in ((w0, -0.05, b), (w0, a, b), (w1, -0.05, d), (w1, c, d)) for f in (-1, 1)], color)
    return s


def pole(s, a, b, r, color, sides=5, end=None):
    """A thin round bar without its ends."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    t = [2 * math.pi * k / sides for k in range(sides)]
    pts = [tuple(p + (u * math.cos(k) + w * math.sin(k)) * q) for p, q in ((a, r), (b, r if end is None else end)) for k in t]
    return s.poly(pts, [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)],
                  [shade(color, 1.12 if k % 2 else 0.94) for k in range(sides)])


def rail(s, line, wide, high, color, tip=None, sharp=0.15):
    """A blade that follows a line of points, drawn to a point at its last one: barge boards, hips, horns. wide goes across, high up."""
    p = np.array(line, float)
    n = len(p)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    across = np.cross(d, (0, 1, 0))
    size = np.linalg.norm(across, axis=1)
    across = np.where(size[:, None] > 0.15, across / np.maximum(size, 0.01)[:, None], (1, 0, 0))
    up = np.cross(across, d)
    k = np.ones(n)
    k[-1] = sharp
    ring = np.stack([p - across * wide / 2 * k[:, None], p + across * wide / 2 * k[:, None], p + across * wide / 2 * k[:, None] + up * high * k[:, None], p - across * wide / 2 * k[:, None] + up * high * k[:, None]], 1)
    faces, cols = [], []
    for i in range(n - 1):
        c = tip if tip and i >= n - 2 else color
        for j in range(4):
            faces.append((4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j))
            cols.append(shade(c, (0.75, 0.95, 1.1, 0.95)[j]))
    a, b = np.array(ring[0]), p[1] - p[0]
    if np.dot(np.cross(a[1] - a[0], a[2] - a[1]), b) > 0:
        ends = [(3, 2, 1, 0), tuple(4 * n - 4 + q for q in range(4))]
    else:
        ends = [(0, 1, 2, 3), tuple(4 * n - 1 - q for q in range(4))]
        faces = [f[::-1] for f in faces]
    return s.poly(ring.reshape(-1, 3), faces + ends, cols + [color, tip or color])


# ---------------------------------------------------------------- openings
def outline(x, y, w, h, arch, grow=0.0, point=0.5, n=4):
    """An opening's edge, counter-clockwise from its lower left corner."""
    a, b = (x - w / 2 - grow, y - 0), (x + w / 2 + grow, y - 0)
    if not arch:
        return [a, b, (b[0], y + h + grow), (a[0], y + h + grow)]
    return [a, b, *[(x + p, q) for p, q in arch_line(w / 2 + grow, y + h, arch + grow, n, point)[::-1]]]


def surround(s, x, y, w, h, arch, z, color, key, thick=0.55, proud=0.42, point=0.5, course_=1.5):
    """A smooth frame in one piece round an opening: over it the two sides meet in a point, with a brass line on the inside edge."""
    def ribbon(inner, outer, deep, c):
        n = len(inner)
        pts = [(x + a, b, z + d) for a, b, d in [*[(*q, -0.02) for q in outer], *[(*q, deep) for q in outer], *[(*q, deep) for q in inner], *[(*q, 0.0) for q in inner]]]
        faces = [(r * n + n + i, r * n + n + i + 1, r * n + i + 1, r * n + i) for r in range(3) for i in range(n - 1)]
        s.poly(pts, faces, [shade(c, k) for k in (1.12, 1.0, 0.8) for _ in range(n - 1)])
    if arch:
        n, top = 4, y + h
        inner, outer = arch_line(w / 2, top, arch, n, point), arch_line(w / 2 + thick, top, arch + thick * 1.1, n, point)
        outer[n] = (0, outer[n][1] + thick * 2.6)  # the tip runs on, like the horns of the roofs
        rim = arch_line(w / 2 - 0.13, top, arch - 0.13, n, point)
        ribbon([(-w / 2, y), *inner, (w / 2, y)], [(-w / 2 - thick * 0.8, y), *outer, (w / 2 + thick * 0.8, y)], proud, color)
        ribbon([(0.13 - w / 2, y), *rim, (w / 2 - 0.13, y)], [(-w / 2, y), *inner, (w / 2, y)], proud * 0.6, BRASS)
    else:
        box_ = lambda g: [(-w / 2 - g, y), (-w / 2 - g, y + h + g), (w / 2 + g, y + h + g), (w / 2 + g, y)]  # noqa: E731
        ribbon(box_(0), box_(thick), proud, color)
        ribbon(box_(-0.13), box_(0), proud * 0.6, BRASS)
    return s


def glass(g, x, y, w, h, arch, z, light=WARM, grid=(2, 2), point=0.5, lit=0.35):
    """One clear sheet behind a window, lighter where the sky slides across it. By day only some rooms have a lamp burning."""
    light = light if rng.random() < lit * 0.6 else DIM
    a, b, c, d = x - w / 2, x + w / 2, y, y + h
    m, e = c + h * 0.62, c + h * 0.2
    g.poly([(a, c, z), (b, c, z), (b, e, z), (b, d, z), (a, d, z), (a, m, z)], [(0, 1, 2, 5), (5, 2, 3, 4)], [shade(light, 0.86), shade(light, 1.12)])
    if arch:
        line = arch_line(w / 2, y + h, arch, 3, point)[::-1]
        g.poly([(x + p, q, z) for p, q in line], [tuple(range(len(line)))], shade(light, 1.12))
    return g


def bars(s, x, y, w, h, arch, z, color, grid=(2, 2), proud=0.2, edge=0.17):
    """What holds the glass: one slim stem that forks towards the top, so that no window looks through a grid."""
    slip(s, x - w / 2, x + w / 2, y, y + 0.14, z, proud, color, 0.03)
    if grid[0] < 2:
        return s
    top = y + h
    fork = top - min(1.2, h * 0.3)
    slip(s, x - 0.07, x + 0.07, y, fork, z, proud, BRASS, 0.03)
    for side in (-1, 1):
        q = [(x - 0.07, fork - 0.05), (x + 0.07, fork - 0.05), (x + side * w * 0.3 + 0.06, top + arch * 0.5), (x + side * w * 0.3 - 0.06, top + arch * 0.5)]
        tablet(s, q, z, proud * 0.95, BRASS, 0.03)
    return s


def flowers(s, v, x, y, z, wide, box=OAK_DARK, thick=1.0):
    """A row of iron teeth on a sill, leaning out: nobody climbs in here. (Planted troughs stood here until the owner asked for a harder city.)"""
    slip(s, x - wide / 2, x + wide / 2, y, y + 0.34, z, 0.42, shade(box, 0.7), 0.06)
    n = max(3, round(wide / 0.95))
    for k in range(n):
        m, tall = x + wide * ((k + 0.5) / n - 0.5), 1.15 + 0.5 * (k % 2 == n // 2 % 2)
        s.hull([(m - 0.17, y + 0.1, z + 0.12), (m + 0.17, y + 0.1, z + 0.12), (m - 0.17, y + 0.1, z + 0.5), (m + 0.17, y + 0.1, z + 0.5), (m, y + tall, z + 0.95)], WHITE)
    return s


BLOOMS = (0xD98FA6, 0xEFE6F0, 0xA58AD0, 0xE4BE68)


def greens(v, line, leaves, blooms, reach=0.6, size=0.5, colors=(0x3F7041, 0x8AA653)):
    """Leaves and blossom along a line, each a leaf that faces out and up and is seen from both sides."""
    p = np.array(line, float)
    for k in range(leaves + blooms):
        i = rng.integers(len(p) - 1)
        o = p[i] + (p[i + 1] - p[i]) * rng.random() + rng.normal(0, reach * 0.42, 3)
        n = np.array((rng.normal(0, 0.5), rng.uniform(0.1, 1.0), rng.uniform(0.5, 1.2)))
        n /= np.linalg.norm(n)
        a = np.cross(n, rng.normal(size=3))
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        r = size * rng.uniform(0.7, 1.2)
        if k < leaves:
            c = mix(*colors, rng.random())
            v.poly([o - a * r, o - b * r * 0.42 + n * 0.08, o + a * r, o + b * r * 0.42 + n * 0.08], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.86), shade(c, 0.8), shade(c, 0.74)])
        else:
            c = BLOOMS[rng.integers(4)]
            o = o + n * 0.18
            r *= 0.62
            v.poly([o, *[o + (a * math.cos(t) + b * math.sin(t)) * r + n * 0.09 for t in np.arange(5) * 1.2566]], [(0, k, k % 5 + 1) for k in range(1, 6)] + [(0, k % 5 + 1, k) for k in range(1, 6)], [c, shade(c, 0.93)] * 2 + [shade(c, 0.97)] + [shade(c, 0.84)] * 5)
    return v


def climber(v, x, y, z, high, wide=2.6, leaves=90):
    """Bramble that has gone up the wall: more thorn than leaf."""
    line = [(x, y, z)]
    while line[-1][1] < y + high:
        line.append((x + rng.uniform(-wide, wide) / 2, line[-1][1] + rng.uniform(1.2, 2.4), z + 0.15))
    for a, b in zip(line, line[1:]):
        pole(v, a, b, 0.13, 0x3A2E2A, 5, 0.09)
        for t in (0.25, 0.6, 0.9):
            p = np.array(a) + (np.array(b) - a) * t
            pole(v, p, p + (rng.choice((-1, 1)) * rng.uniform(0.5, 0.9), rng.uniform(0.2, 0.7), 0.35), 0.07, 0x3A2E2A, 4, 0.005)
    return greens(v, line, leaves // 4, 0, 0.6, 0.4, ((0x34452F), (0x54603A)))


def window(s, g, v, x, y, w, h, z, look, arch=0.0, grid=(2, 2), shutters=False, box=False, light=WARM):
    """y is the sill. look has stone, trim, key and frame colours. Every window ends in a point; shutters are fins that turn with the sun."""
    if not arch:
        h, arch = h - 0.6, 0.95
    glass(g, x, y, w, h, arch, z + 0.16, light, grid)
    bars(s, x, y, w, h, arch, z + 0.12, look["frame"], grid)
    surround(s, x, y, w, h, arch, z, look["stone"], shade(look["stone"], 0.9))
    tablet(s, [(x - w / 2 - 0.3, y - 0.5), (x + w / 2 + 0.3, y - 0.5), (x + w / 2 + 0.95, y), (x - w / 2 - 0.95, y)], z, 0.7, look["stone"], 0.1)
    if shutters:
        for side in (-1, 1):
            for k in range(3):
                m, q = x + side * (w / 2 + 0.95 + k * 0.42), h * (0.94 - 0.2 * k)
                foot = y + (h - q) * 0.5
                s.hull([(m + a, b, z + c) for a, c in ((-0.05, 0.0), (0.05, 0.0), (side * 0.16 - 0.05, 0.62), (side * 0.16 + 0.05, 0.62)) for b in (foot + c * 0.4, foot + q - c * 0.4)], shade(look["trim"], 1.1 + 0.1 * k))
            slip(s, *sorted((x + side * (w / 2 + 0.7), x + side * (w / 2 + 2.0))), y + h * 0.48, y + h * 0.48 + 0.14, z, 0.3, BRASS, 0.03)
    if box:
        flowers(s, v, x, y - 0.1, z + 0.42, w + 0.7, look["trim"])
    return (x - w / 2 - 0.2, x + w / 2 + 0.2, y - 0.1, y + h + arch * 0.7)


def porthole(s, g, x, y, r, z, look, light=WARM):
    """A round window: a smooth ring, a brass one inside it, and a stem that leans like the hand of a clock."""
    ring = [(math.cos(k), math.sin(k)) for k in np.arange(16) * math.pi / 8]
    for near, far, deep, c in ((r, r + 0.55, 0.4, look["stone"]), (r - 0.13, r, 0.28, BRASS)):
        pts = [(x + p * q, y + w * q, z + d) for q, d in ((far, -0.02), (far, deep), (near, deep), (near, 0)) for p, w in ring]
        s.poly(pts, [(k * 16 + i, k * 16 + (i + 1) % 16, k * 16 + 16 + (i + 1) % 16, k * 16 + 16 + i) for k in range(3) for i in range(16)], [shade(c, k) for k in (1.1, 1.0, 0.8) for _ in range(16)])
    light = light if rng.random() < 0.25 else DIM
    g.poly([(x + p * r, y + q * r, z + 0.06) for p, q in ring], [tuple(range(9)), (0, 8, *range(9, 16))], [shade(light, 1.12), shade(light, 0.86)])
    u, v = math.cos(1.1), math.sin(1.1)
    tablet(s, [(x + u * r - v * 0.07, y + v * r + u * 0.07), (x - u * r - v * 0.07, y - v * r + u * 0.07), (x - u * r + v * 0.07, y - v * r - u * 0.07), (x + u * r + v * 0.07, y + v * r - u * 0.07)], z + 0.06, 0.14, BRASS, 0.03)


DOOR = (4.4, 6.5, 1.5)  # a leaf's width and height, and the light over it


def doorway(s, g, x, z, look, y=0.0, light=WARM):
    """Everything round a door but the leaf, which opens and so is its own mesh (leaf_)."""
    w, h, arch = DOOR
    surround(s, x, y, w, h, arch, z, look["stone"], look["key"], 0.85, 0.55)
    glass(g, x, y + h + 0.16, w, 0.01, arch - 0.16, z + 0.06, light, (1, 1), lit=1.6)
    slip(s, x - w / 2, x + w / 2, y + h - 0.05, y + h + 0.24, z, 0.36, BRASS, 0.06)
    return (x - w / 2 - 0.3, x + w / 2 + 0.3, y - 0.1, y + h + arch * 0.8)


def leaf_(color, metal=BRASS):
    """A door: one smooth leaf, a round window low enough to look through, and brass let into it that runs down from the ring like
    the hand of a dial. Its hinge is x = 0; it closes towards +x, facing +Z."""
    s, (w, h, _) = Shape(), DOOR
    for face in (0, 180):
        one, m, eye = Shape(), w / 2, h * 0.7
        slip(one, 0.04, w - 0.04, 0.05, h - 0.05, 0.1, 0.07, color, 0.06)
        for side in (-1, 1):  # two raised fields with their inner edge cut round the ring
            a, b = m + side * 0.2, m + side * (w / 2 - 0.36)
            field = [(a, 0.5), (b, 0.5), (b, h - 0.5), (m + side * 1.35, h - 0.5), (m + side * 1.35, eye - 0.7), (a, eye - 1.65)]
            tablet(one, field if side > 0 else field[::-1], 0.17, 0.08, shade(color, 1.22), 0.09)
        ring = [(math.cos(k), math.sin(k)) for k in np.arange(12) * math.pi / 6]
        tablet(one, [(m + a * 1.12, eye + b * 1.12) for a, b in ring], 0.17, 0.16, metal, 0.12)
        tablet(one, [(m + a * 0.8, eye + b * 0.8) for a, b in ring], 0.33, 0.03, 0x2B4058, 0.05)
        tablet(one, [(m, 0.7), (m + 0.11, eye - 1.2), (m - 0.11, eye - 1.2)], 0.17, 0.1, metal, 0.03)
        slip(one, w - 0.52, w - 0.32, h * 0.3, h * 0.52, 0.25, 0.22, metal, 0.05)
        if face:
            one.verts = [(w - x, y, -z) for x, y, z in one.verts]
            one.verts = [(w - x, y, z) for x, y, z in one.verts]
            one.faces = [f[::-1] for f in one.faces]
        s.add(one)
    s.box((w / 2, h / 2, 0), (w - 0.02, h - 0.06, 0.2), shade(color, 0.7))
    return s


def lamp(s, g, x, y, z, k=1.0, held=True):
    """A light beside a door: a globe that hangs in the air inside a crescent of brass, touching nothing."""
    if held:
        slip(s, x - 0.18, x + 0.18, y - 0.7, y + 1.3, z, 0.12, BRASS, 0.08)
        pole(s, (x, y - 0.5, z + 0.1), (x, y - 0.62, z + 0.62), 0.08, BRASS, 5)
    a = np.array((x, y, z + 1.0))
    one, lit = Shape(), Shape()
    arc = [np.array((0, math.sin(q) * 0.74 * k, math.cos(q) * 0.74 * k)) for q in np.radians((-205, -165, -125, -90, -55, -15, 25))]
    for i, (p, q) in enumerate(zip(arc, arc[1:])):
        pole(one, p, q, (0.05, 0.09, 0.12, 0.12, 0.09, 0.05)[i] * k, BRASS, 5, (0.09, 0.12, 0.12, 0.09, 0.05, 0.01)[i] * k)
    turned(lit, (0, 0, 0), [(0.05 * k, -0.42 * k), (0.34 * k, -0.24 * k), (0.44 * k, 0.02 * k), (0.34 * k, 0.28 * k), (0.05 * k, 0.44 * k)], lambda i, j: shade(0xC8842E, 0.9 + 0.08 * i), 8)
    s.add(one, a)
    g.add(lit, a)


def flight(s, x, z, wide, count, color, rise=SIZE["step"][0], run=SIZE["step"][1], y=0.0):
    """Steps down from a door into whatever ground there is; solid."""
    for k in range(count):
        s.hull([(x + a, b, c) for a in (-wide / 2 - k * 0.1, wide / 2 + k * 0.1) for b in (y - (k + 1) * rise, y - k * rise - rise * (k == 0) * 0.0) for c in (z - 0.4, z + 1.6 + k * run)], tone(color, 0.05))
    return s


def treads(s, wide, count, color, rise=SIZE["step"][0], run=SIZE["step"][1]):
    """The same steps with nothing under them: each a slab in the air, drawn to an edge below."""
    for k in range(count):
        a, b, y = 0.7 + k * run if k else -0.4, 1.6 + k * run, -k * rise
        s.hull([(e * wide / 2 * f, y - d, c) for e in (-1, 1) for f, d, p, q in ((1, 0, a, b), (1, 0.14, a, b), (0.86, 0.4, a + 0.25, b - 0.3)) for c in (p, q)], tone(color, 0.05))
    return s


def stair(s, wide, count, color, rise=SIZE["step"][0], run=SIZE["step"][1]):
    """The same steps as part of a foundation: closed underneath, between two raked cheeks with a line of brass. It runs on into the ground."""
    end = count * run + 0.6
    for k in range(count):
        a, b, y = (k * run + 0.4 if k else -0.4), (k + 1) * run + 0.6, -k * rise
        s.hull([(e * wide / 2, y - d, c) for e in (-1, 1) for d, p, q in ((0, a, b - 0.1), (0.12, a, b), (0.34, a, b), (1.5, a, b - 0.12)) for c in (p, q)], tone(color, 0.04))
        s.hull([(e * wide / 2, y - d, z) for e in (-1, 1) for d, z in ((-0.02, b - 0.2), (-0.02, b - 0.03), (0.12, b + 0.03), (0.12, b - 0.2))], shade(color, 1.5))  # a worn, paler edge
    for e in (-1, 1):
        x0, x1 = e * wide / 2, e * (wide / 2 + 0.55)
        top = lambda z: 0.22 - z * rise / run  # noqa: E731
        s.hull([(x, top(z) + d, z) for x in (x0, x1) for z in (-0.4, end) for d in (0, -2.6)], shade(color, 0.72))
        s.hull([(x + e * p, top(z) + d, z) for x, p in ((x0, 0), (x1, 0.1)) for z in (-0.4, end) for d in (0.0, 0.16)], shade(color, 1.1))
        s.hull([(x1 + e * p, top(z) - d, z) for p in (-0.05, 0.05) for z in (-0.4, end) for d in (0.3, 0.42)], BRASS)
    return s


def landing(s, x, z, wide, color):
    """The slab before a door. way_down() leads on from it."""
    return s.hull([(x + a, b, c) for a in (-wide / 2, wide / 2) for b in (-1.7, 0) for c in (z - 0.4, z + 1.6)], tone(color, 0.05))


def way_down(kit, name, down, make, slab=False):
    """A flight that ends flush on the street; down is (drop, risers) below the floor: every riser the same, the lowest tread one riser over the paving, so no
    flagstone cuts into it. make(count, rise) draws one with its first tread at y = 0; each height is made once and shared. slab: it begins with a
    slab level with the floor. Gives (mesh, y to place it at, treads), or None where the floor is a single step up."""
    drop, risers = round(max(down[0], 0.2) * 5) / 5, down[1]
    count, each = risers - (not slab), drop / risers
    if not count:
        return None
    mesh = f"{name}_{count}_{round(each * 100)}"
    if mesh not in kit.meshes:
        kit.mesh(mesh, make(count, each))
    return mesh, 0 if slab else -each, count


def hood(s, x, y, z, wide, look, out=2.4):
    """A thin wing over a door that leans out from the wall with nothing under it."""
    n = 6
    line = [((q - 0.5) * wide, y + 0.75 * math.sin(math.pi * q) + 0.1, z + out * (0.55 + 0.45 * math.sin(math.pi * q))) for q in np.linspace(0, 1, n + 1)]
    for (a, b, c), (d, e, f) in zip(line, line[1:]):
        s.hull([(x + p, h + q, r) for p, h, r in ((a, b, c), (d, e, f), (a, b + 0.9, z - 0.02), (d, e + 0.9, z - 0.02)) for q in (0, 0.2)], look["roof"][0])
        pole(s, (x + a, b + 0.1, c), (x + d, e + 0.1, f), 0.13, BRASS, 5)


def balcony(s, v, body, x, y, z, wide, out, look, posts=None, plants=True):
    """A stone shelf with a slender rail. It hangs a hand's breadth off the wall, and nothing carries it. The shelf goes to body, which is solid."""
    z, out = z + 0.5, out + 0.1
    body.hull([(x + a * wide / 2 * k, y + b, z + c * out) for b, k in ((0, 1), (-0.5, 1), (-1.3, 0.6)) for a in (-1, 1) for c in ((0, 1) if k == 1 else (0.25, 0.7))], look["stone"])
    course(s, x - wide / 2 - 0.1, x + wide / 2 + 0.1, y - 0.6, 0.62, z + out, 0.16, look["stone"], 3.0)
    top = y + SIZE["rail"]
    ways = (((x - wide / 2 + 0.2, z + 0.1), (x - wide / 2 + 0.2, z + out - 0.2)), ((x - wide / 2 + 0.2, z + out - 0.2), (x + wide / 2 - 0.2, z + out - 0.2)), ((x + wide / 2 - 0.2, z + out - 0.2), (x + wide / 2 - 0.2, z + 0.1)))
    for (a, b), (c, d) in ways:
        rail(s, [(a, top - 0.2, b), (c, top - 0.2, d)], 0.34, 0.22, look["trim"], sharp=1)
        n = max(2, round(math.hypot(c - a, d - b) / 0.85))
        for k in range(n + 1):
            p, q = a + (c - a) * k / n, b + (d - b) * k / n
            pole(s, (p, y, q), (p, top - 0.2, q), 0.16 if k in (0, n) else 0.075, look["key"] if k in (0, n) else look["frame"], 4)
    for a in (-1, 1):
        turned(s, (x + a * (wide / 2 - 0.2), top, z + out - 0.2), [(0.12, 0), (0.24, 0.16), (0.1, 0.42), (0, 0.5)], look["key"], 6)
    if plants:
        flowers(s, v, x, y + 0.9, z + out + 0.12, wide * 0.62, look["trim"])


def oriel(s, g, v, body, x, y, z, wide, high, out, look, light=WARM, loose=0.0, cap=2.4, w=2.0, h=4.4, under=None):
    """A bay that stands out over the street: three faces, a window in each, a stepped foot and a tiled cap. loose is the gap Fate leaves under it."""
    half, inner = wide / 2, wide / 2 - out * 0.62
    plan = [(-half, 0), (-inner, out), (inner, out), (half, 0)]
    body.hull([(x + a, b, z + q) for a, q in [*plan, (-half, -0.6), (half, -0.6)] for b in (y, y + high)], look["wall"])
    for (a, p), (b, q) in zip(plan, plan[1:]):
        one, lit, green = Shape(), Shape(), Shape()
        long, yaw = math.hypot(b - a, q - p), math.degrees(math.atan2(-(q - p), b - a))
        plaster(one, (-long / 2, long / 2), (0.7, high - 0.6), 0.02, look["wall"], 2.6)
        course(one, -long / 2, long / 2, 0, 0.7, 0, 0.3, look["stone"], 2.6)
        course(one, -long / 2, long / 2, high - 0.6, 0.6, 0, 0.38, look["stone"], 2.6)
        for e in (-1, 1):
            slip(one, *sorted((e * long / 2, e * (long / 2 - 0.34))), 0.7, high - 0.6, 0, 0.24, look["stone"], 0.06)
        narrow = min(w if yaw == 0 else long - 1.9, long - 1.5)
        if narrow > 0.7:
            for m in (2.0, 2.0 + high / 2) if high > 12 else (2.0,):  # a bay two floors high has two rows of windows
                glass(lit, 0, m, narrow, h, 0.9, 0.17, light, (2 if narrow > 1.6 else 1, 2))
                bars(one, 0, m, narrow, h, 0.9, 0.15, look["frame"], (2 if narrow > 1.6 else 1, 2))
                slip(one, -narrow / 2 - 0.3, narrow / 2 + 0.3, m - 0.35, m, 0, 0.5, look["stone"], 0.08)
            if high > 12:
                course(one, -long / 2, long / 2, high / 2 + 0.1, 0.5, 0, 0.3, look["stone"], 2.6)
        at = (x + (a + b) / 2, y, z + (p + q) / 2)
        put(s, one, at, yaw)
        put(g, lit, at, yaw)
        put(v, green, at, yaw)
    foot = y - loose
    for k, (a, b, c) in enumerate(((1.0, 0.72, 1.1), (0.72, 0.36, 1.2), (0.36, 0.05, 1.3))):
        top, low = foot - sum((1.1, 1.2, 1.3)[:k]), foot - sum((1.1, 1.2, 1.3)[:k + 1])
        s.hull([(x + p * f, h_, z + q * f) for f, h_ in ((a * 0.98, top), (b, low)) for p, q in [*plan, (-half, -0.1), (half, -0.1)]], tone(under or look["stone"], 0.05))
    if loose:
        g.hull([(x + p * 0.86, h_, z + q * 0.86) for h_ in (foot + loose * 0.3, y - loose * 0.3) for p, q in plan], SOFT)
    if cap:
        edge = [(a * 1.12, q * 1.12 + (0.25 if q else 0)) for a, q in plan]
        ridge = [(-inner * 0.5, 0), (-inner * 0.5, out * 0.1), (inner * 0.5, out * 0.1), (inner * 0.5, 0)]
        for k in range(3):
            (a, p), (b, q), (c, r), (d, t) = edge[k], edge[k + 1], ridge[k], ridge[k + 1]
            slope(s, None, (x + a, y + high, z + p), (x + b, y + high, z + q), (x + c, y + high + cap, z + r), (x + d, y + high + cap, z + t), look["roof"], 0.4, 0.9, 1.1)
        s.poly([(x + a, y + high - 0.02, z + q) for a, q in edge], [(3, 2, 1, 0)], shade(OAK_DARK, 0.9))
        s.poly([(x + a, y + high + b, z - 0.02) for a, b in ((edge[0][0], 0), (ridge[0][0], cap), (ridge[3][0], cap), (edge[3][0], 0))], [(0, 1, 2, 3)], look["roof"][2])


# ---------------------------------------------------------------- roofs
def bell(sag):
    """How a roof rises from eave to ridge: flat at the foot, steep at the top."""
    return lambda t: t - sag * t * (1 - t)


def slope(s, core, a0, a1, b0, b1, colors, sag=0.45, row=1.45, wide=1.7, patch=None, thick=0.13, skip=None, under=OAK_DARK):
    """A tiled slope from the eave a0-a1 to the ridge b0-b1 (left and right seen from outside). core, if given, gets the plain solid shape."""
    a0, a1, b0, b1 = (np.array(p, float) for p in (a0, a1, b0, b1))
    rise = bell(sag)

    def on(u, t):
        a, b = a0 + (a1 - a0) * u, b0 + (b1 - b0) * u
        p = a + (b - a) * t
        p[1] = a[1] + (b[1] - a[1]) * rise(t)
        return p
    path = np.array([on(0.5, t) for t in np.linspace(0, 1, 25)])
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    rows = max(2, round(far[-1] / row))
    at = [float(np.interp(far[-1] * k / rows, far, np.linspace(0, 1, 25))) for k in range(rows + 1)]
    for k in range(rows):
        t0, t1 = at[k], min(1, at[k + 1] + 0.3 * (at[k + 1] - at[k]))
        l0, r0, l1, r1 = on(0, t0), on(1, t0), on(0, t1), on(1, t1)
        long = np.linalg.norm(r0 - l0)
        n = np.cross(r0 - l0, (l1 + r1 - l0 - r0) / 2)
        n /= np.linalg.norm(n)
        count = max(1, round(long / wide))
        cuts = np.clip((np.arange(count + 1 + k % 2) - 0.5 * (k % 2)) / count, 0, 1)
        for u0, u1 in zip(cuts, cuts[1:]):
            if u1 - u0 < 0.02 / count:
                continue
            mid = (u0 + u1) / 2
            c = patch if patch and rng.random() < 0.03 else tone(colors[rng.integers(len(colors))], 0.08)
            g = min(0.03 / max(long, 0.1), (u1 - u0) * 0.1)
            u0, u1 = u0 + g, u1 - g
            p, q, p1, q1 = l0 + (r0 - l0) * u0, l0 + (r0 - l0) * u1, l1 + (r1 - l1) * u0, l1 + (r1 - l1) * u1
            if skip and skip((p + q + p1 + q1) / 4):
                continue
            down = (p + q - p1 - q1) / 2
            down = down / np.linalg.norm(down) * min(0.34, np.linalg.norm(q - p) * 0.25)
            lift = n * thick * rng.uniform(1.5, 2.4)
            drop = down * rng.uniform(-0.3, 0.35)
            m = (p + q) / 2 + down * 0.55
            face = [p + lift + drop, m + lift + drop, q + lift + drop, q1 + n * 0.04, p1 + n * 0.04]
            low = [f - n * thick * 1.5 for f in face[:3]]
            s.poly([*face, *low], [(0, 1, 2, 3, 4), (5, 6, 1, 0), (6, 7, 2, 1)], [c, shade(c, 0.64), shade(c, 0.7)])
    ts = [0, 0.3, 0.65, 1]
    for to, d in ((core, 0.0), (s, -0.34)):
        if to is None:
            continue
        pts = [on(u, t) + (0, d, 0) for t in ts for u in (0, 1)]
        faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(3)]
        if d:  # closed along the eave, and at both ends where the roof stands out past its walls
            pts += [on(u, t) for t in ts for u in (0, 1)]
            ends = [(0, 1, 9, 8)] + [f for k in (0, 2, 4) for f in ((k + 2, k, k + 8, k + 10), (k + 1, k + 3, k + 11, k + 9))] * (core is not None)
            faces = [f[::-1] for f in faces] + ends
        to.poly(pts, faces, colors[0] if d == 0 else under)
    return on


def eaves(s, a, b, look, pipe=None, down=0.0):
    """A smooth cornice and a brass gutter along an eave; pipe is where along it (0 to 1) the water comes down, down how far."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    long = np.linalg.norm(d)
    d /= long
    back = np.cross((0, 1, 0), d)  # towards the house, for an eave that runs left to right as the street sees it
    s.hull([p + back * q + (0, h, 0) for p in (a, b) for q, h in ((0.2, -0.1), (0.2, -0.42), (1.4, -0.1), (1.4, -0.75))], look["stone"])
    pole(s, a - back * 0.12 - (0, 0.1, 0), b - back * 0.12 - (0, 0.1, 0), 0.2, BRASS, 6)
    if pipe is not None:
        p = a + d * long * pipe - back * 0.05
        q = p + back * 0.7 - (0, 1.3, 0)
        pole(s, p - (0, 0.2, 0), q, 0.16, BRASS, 5)
        pole(s, q, q - (0, down, 0), 0.16, BRASS, 5)
        for k in (0.2, 0.55, 0.9):
            turned(s, q - (0, down * k, 0), [(0.24, 0), (0.24, 0.22)], shade(BRASS, 0.8), 6)


def ridge(s, a, b, color, gold=GOLD, ends=True, size=0.42):
    """Capping stones along a ridge, now and then one of gold."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(1, round(np.linalg.norm(b - a) / 1.7))
    d = (b - a) / np.linalg.norm(b - a)
    w = np.cross(d, (0, 1, 0))
    for k in range(n):
        p, q = a + (b - a) * (k + 0.03) / n, a + (b - a) * (k + 0.97) / n
        s.hull([e + w * x + (0, y, 0) for e in (p, q) for x, y in ((-size, -0.25), (size, -0.25), (-size * 0.55, 0.32), (size * 0.55, 0.32))], tone(gold if k % 5 == 2 else color, 0.04))
        if k % 2 == 0 and n > 3:  # a spine of fins
            s.hull([p + (q - p) * t + w * x + (0, y, 0) for t, x, y in ((0.1, -0.13, 0.2), (0.1, 0.13, 0.2), (0.9, -0.13, 0.2), (0.9, 0.13, 0.2), (0.95, 0, 1.7))], color)
    if ends:
        for e, way in ((a, -1), (b, 1)):
            finial(s, e + d * way * 0.1, color, gold)


def finial(s, at, color=WHITE, gold=GOLD, k=1.0):
    """A spear with a leaf-shaped blade, set in a brass collar."""
    at = np.array(at, float)
    turned(s, at, [(0.42 * k, 0), (0.3 * k, 0.4 * k), (0.16 * k, 1.5 * k)], color, 6)
    turned(s, at + (0, 0.9 * k, 0), [(0.26 * k, 0), (0.42 * k, 0.16 * k), (0.26 * k, 0.34 * k)], gold, 6)
    for a, b in ((0.52, 0.13), (0.13, 0.52)):
        s.hull([at + (x * k, y * k, z * k) for x, y, z in ((0, 1.4, 0), (a, 2.3, 0), (-a, 2.3, 0), (0, 2.3, b), (0, 2.3, -b), (0, 5.4, 0))], color)


def horn(s, line, look, wide=0.62, high=0.8, reach=1.7, up=3.5):
    """A barge board or hip: it follows the roof's edge down, past the eave, and rises in a tusk. line runs from the ridge to the eave."""
    p = [np.array(q, float) for q in line]
    d = p[-1] - p[-2]
    flat = np.array((d[0], 0, d[2])) / max(math.hypot(d[0], d[2]), 0.01)
    e = p[-1]
    p += [e + flat * reach * 0.6 + (0, up * 0.06, 0), e + flat * reach * 0.95 + (0, up * 0.34, 0), e + flat * reach * 0.8 + (0, up, 0)]
    rail(s, p, wide, high, look["horn"], look["key"], sharp=0.05)


def gable_side(s, body, x, front, back, y, top, look, sag=0.45, ends=(True, True), skip=None, wall=None, over=0.0):
    """A roof whose ridge runs along the street. x = (left, right); ends say which gable ends are seen. Closed at both ends."""
    mid = (front + back) / 2 + 0.4
    f = slope(s, body, (x[0], y, front), (x[1], y, front), (x[0], top, mid), (x[1], top, mid), look["roof"], sag, patch=look["patch"], skip=skip)
    b = slope(s, body, (x[1], y, back), (x[0], y, back), (x[1], top, mid), (x[0], top, mid), look["roof"], sag, 2.0, 2.6)
    ts = np.linspace(1, 0, 6)
    for side, seen in zip((0, 1), ends):
        e = x[side] + (-0.05 if side else 0.05) - (1 if side else -1) * over
        pts = [f(side, t) for t in ts[::-1]] + [b(1 - side, t) for t in ts[1:]]
        pts = [(e, max(p[1] - 0.3, y - 0.3), p[2]) for p in pts]
        body.poly(pts, [tuple(range(len(pts))) if side == 0 else tuple(range(len(pts)))[::-1]], shade(wall or look["wall"], 0.97))
        if seen:
            for one in (f, b):
                u = side if one is f else 1 - side
                horn(s, [one(u, t) + (0, 0.05, 0) for t in ts], look)
            finial(s, (x[side], top + 0.3, mid), look["horn"], look["key"])
    ridge(s, (x[0] + 0.3, top + 0.1, mid), (x[1] - 0.3, top + 0.1, mid), look["horn"], look["key"], ends=False)
    return f


def gable_front(s, body, x, front, back, y, top, look, sag=0.45, over=1.0, skip=None):
    """A roof whose gable faces the street, and the gable's wall. Returns the height of that wall's top edge at x."""
    mid, half = (x[0] + x[1]) / 2, (x[1] - x[0]) / 2
    z = front + over
    l = slope(s, body, (x[0], y, back), (x[0], y, z), (mid, top, back), (mid, top, z), look["roof"], sag, patch=look["patch"], skip=skip)
    r = slope(s, body, (x[1], y, z), (x[1], y, back), (mid, top, z), (mid, top, back), look["roof"], sag, patch=look["patch"], skip=skip)
    ts = np.linspace(1, 0, 6)
    horn(s, [l(1, t) + (0, 0.05, -0.1) for t in ts], look, 0.55, 0.7)
    horn(s, [r(0, t) + (0, 0.05, -0.1) for t in ts], look, 0.55, 0.7)
    ridge(s, (mid, top + 0.1, z - 0.2), (mid, top + 0.1, back), look["horn"], look["key"], ends=False)
    finial(s, (mid, top + 0.4, z - 0.1), look["horn"], look["key"], 1.15)
    rise = bell(sag)
    edge = lambda p: y + (top - y) * rise(max(0, 1 - abs(p - mid) / half)) - 0.2  # noqa: E731
    for q, way in ((front, 1), (back + 0.05, -1)):
        pts = [(mid + half * k, edge(mid + half * k), q) for k in np.linspace(1, -1, 13)]
        body.poly(pts, [tuple(range(13))[::way]], look["wall"])
    return edge


def hip(s, body, x, front, back, y, top, look, long=0.3, sag=0.5, under=True, skip=None):
    """A roof with four slopes; long is how much of the width its ridge keeps."""
    mid, q = (x[0] + x[1]) / 2, (front + back) / 2
    e = (x[1] - x[0]) / 2 * long
    A, B, C, D = (x[0], y, front), (x[1], y, front), (x[1], y, back), (x[0], y, back)
    L, R = (mid - e, top, q), (mid + e, top, q)
    ts = np.linspace(1, 0, 6)
    for a, b, c, d in ((A, B, L, R), (B, C, R, R), (C, D, R, L), (D, A, L, L)):
        f = slope(s, body, a, b, c, d, look["roof"], sag, *((1.45, 1.7) if a == A else (1.9, 2.3)), patch=look["patch"], skip=skip)
        horn(s, [f(0, t) + (0, 0.02, 0) for t in ts], look, 0.5, 0.5, 1.4, 1.6)
    if e > 0.6:
        ridge(s, L, R, look["horn"], look["key"])
    else:
        finial(s, (mid, top, q), look["horn"], look["key"], 1.4)
    if under:
        body.poly([A, B, C, D], [(3, 2, 1, 0)], shade(OAK_DARK, 0.85))


def cone(s, body, at, r, high, look, sides=10, sag=0.4, top=1.3):
    p = [np.array(at, float) + (math.sin(t) * r, 0, math.cos(t) * r) for t in (np.arange(sides) + 0.5) * 2 * math.pi / sides]
    tip = np.array(at, float) + (0, high, 0)
    for a, b in zip(p, np.roll(p, -1, 0)):
        slope(s, body, a, b, tip, tip, look["roof"], sag, 1.35, 1.5, patch=look["patch"])
    body.poly(p, [tuple(range(sides))[::-1]], shade(OAK_DARK, 0.85))
    finial(s, tip - (0, 0.5, 0), look["horn"], look["key"], top)


def dormer(s, g, body, x, y, front, back, wide, high, look, light=WARM, round_=False):
    """A window that stands up out of a roof. y is its foot, front its face."""
    half = wide / 2
    body.hull([(x + a, b, q) for a in (-half, half) for b in (y - 0.5, y + high) for q in (back, front)], look["wall"])
    plaster(s, (x - half, x + half), (y, y + high), front + 0.02, look["wall"], 3)
    if round_:
        porthole(s, g, x, y + high * 0.56, half * 0.46, front, look, light)
    else:
        window(s, g, None, x, y + 0.9, wide - 2.0, high - 1.9, front, look, 0.8, (2, 2), light=light)
    for e in (-1, 1):
        slip(s, *sorted((x + e * half, x + e * (half - 0.4))), y, y + high, front, 0.3, look["stone"], 0.07)
    small = {**look, "patch": None}
    edge = gable_front(s, body, (x - half - 0.55, x + half + 0.55), front, back, y + high, y + high + wide * 0.62, small, 0.35, 0.7)
    plaster(s, (x - half, x + half), (y + high, y + high + 0.1), front + 0.03, look["wall"], 2, edge)


def chimney(s, g, x, z, y, high, look, wide=2.4, loose=True):
    """A flue of smooth stone between four fins. The rings over it hold on to nothing, and the smoke goes up through them."""
    r = wide * 0.44
    turned(s, (x, y, z), [(r * 1.12, 0), (r, high * 0.5), (r * 0.8, high), (r * 0.62, high)], look["wall_stone"], 8, yaw=22.5)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, d = math.sin(a), math.cos(a)
        s.hull([(x + c * q + d * w, y + h, z + d * q - c * w) for q, h in ((r * 0.8, 0), (r * 1.6, 0), (r * 1.25, high * 0.7), (r * 0.7, high + 0.2), (r * 1.0, high + 1.5)) for w in (-0.12, 0.12)], look["stone"])
    turned(s, (x, y + high - 1.4, z), [(r * 1.0, 0), (r * 1.12, 0.14), (r * 1.0, 0.3)], BRASS, 8, yaw=22.5)
    for k in range(2 if loose else 0):
        q, h = r * (0.95 - 0.22 * k), y + high + 0.9 + 1.0 * k
        ring = [(math.sin(a), math.cos(a)) for a in np.arange(10) * math.pi / 5]
        s.poly([(x + a * q * f, h + b, z + c * q * f) for f, b in ((1.0, 0), (1.0, 0.3), (0.7, 0.3), (0.7, 0)) for a, c in ring],
               [(j * 10 + i, j * 10 + (i + 1) % 10, (j + 1) % 4 * 10 + (i + 1) % 10, (j + 1) % 4 * 10 + i) for j in range(4) for i in range(10)], BRASS)


def settle_(shape, among=None, rays=10):
    """fittings.settle, but broad patches of plaster keep their colour: one shade for so large a face would show as a stain."""
    before, p = list(shape.colors), np.array(shape.verts)
    settle(shape, rays=rays, among=among)
    shape.colors = [a if np.linalg.norm(np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]])) > 4 else b for f, a, b in zip(shape.faces, before, shape.colors)]
    return shape


def taper(shapes, near, far, by):
    """Narrow a house towards the back, so that a curved row closes up. by is the share its width loses between z = near and z = far."""
    for s in shapes:
        s.verts = [(x * (1 - by * (near - z) / (near - far)), y, z) for x, y, z in s.verts]


# ---------------------------------------------------------------- a whole house
F, B = 9.6, -11.4  # front and back walls; bays, balconies and eaves use the rest of the 24 studs
NARROW, BROAD = 26, 32  # the two widths a house is drawn at
STONE_PALE, NIGHT, PLINTH = 0xD9D3E4, 0x3C3552, 0x6B6580
DUSK = 0x443A6B  # the underside of everything that floats: dark, so that the gap shows against the sky
INDIGOS, VIOLETS, SEAS = (0x453F96, 0x524AA8, 0x3B377F), (0x6A4F9C, 0x7A5CAB, 0x5B4388), (0x35707C, 0x437F88, 0x2C6069)
MOSS = 0x6F8A4E


# The town outside the hill wall. It is the castle's indigo gone dark and red: plum and dusk, one step round the colour wheel, with amber for its light.
OUTER = dict(stone=0x6F6779, roof=0x64304F, slate=0x3A3549, bone=0xCDBFB4, ember=0xD9822B, dark=0x15111C)


def outer(color, name=""):
    """The outer town's scheme over any colour drawn for the city: lavender stone turns to dusk and iron, indigo and violet to
    plum, white trim to old bone, Fate's cold light to amber. Wood, brass, leaves and goods keep their own."""
    r, g, b = (color >> 16) / 255, (color >> 8 & 255) / 255, (color & 255) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h *= 360
    if name.endswith("GLOW") or "_GLOW_" in name:
        if 150 < h < 320:
            return shade(OUTER["ember"], 0.8 + 0.4 * v) if v > 0.42 else shade(OUTER["dark"], 0.9 + v)
        return color
    if any(k in name for k in ("GOODS", "SIGN", "_SWORD", "_AXE", "_SHIELD", "_HELMET", "GREEN", "LEAVES")):
        return color
    if v > 0.82 and s < 0.12:  # what was white
        return shade(OUTER["bone"], v)
    if "BLOSSOM" in name and not 60 < h < 170:  # the trees on the plaza have turned
        return shade(0x84386A, 0.6 + 0.6 * v)
    if s < 0.45 and 8 < h < 50 and v < 0.6:
        return color  # already one of the town's own
    if 268 < h < 345 and v < 0.62 and (h > 298 or s < 0.22):
        return color  # so is this: town() picked it
    if s < 0.3 and v > 0.3:  # stone and plaster, whatever its tint; a little of the tint stays, so that houses differ
        lift = 0.62 * v
        warm = colorsys.hsv_to_rgb((h if h < 60 else 284) / 360, 0.08 + 0.3 * s, lift)
        return int(warm[0] * 255) << 16 | int(warm[1] * 255) << 8 | int(warm[2] * 255)
    if 175 < h < 215:
        return shade(OUTER["slate"], 0.7 + 0.7 * v)
    if 215 <= h < 345:
        return shade(OUTER["roof"] if s > 0.38 else OUTER["slate"], 0.45 + 0.95 * v)
    if v > 0.62 and s < 0.45:  # cream and blush
        return shade(color, 0.62)
    return color


def inner(color, name=""):
    """The inner kingdom's scheme, castle and upper city alike: no teal. Its light and its roofs keep to the blue and violet that the town's plum leads up to."""
    if any(k in name for k in ("GOODS", "SIGN", "_SWORD", "_AXE", "_SHIELD", "_HELMET", "GREEN", "LEAVES", "WATER", "POOL", "FALLS", "MOAT", "SPOUT")):
        return color
    r, g, b = (color >> 16) / 255, (color >> 8 & 255) / 255, (color & 255) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if not 160 < h * 360 < 226 or s < 0.12:
        return color
    glow = name.endswith("GLOW") or "_GLOW_" in name
    c = colorsys.hsv_to_rgb((238 if glow else 256) / 360, s * (0.66 if glow else 0.85), v)
    return int(c[0] * 255) << 16 | int(c[1] * 255) << 8 | int(c[2] * 255)


def look(wall, base, trim, roof, patch=None):
    return dict(wall=wall, wall_stone=base, trim=trim, roof=roof, patch=patch, stone=STONE_PALE, corner=mix(STONE_PALE, base, 0.5), key=GOLD, frame=0xE4DEEA, horn=WHITE)


def town(wall, base, trim, roof, patch=None):
    """look() for a house of the outer town: dusk and mauve walls, iron frames, roofs of plum, mulberry or black slate. The colours passed in only pick which."""
    k = (wall >> 16) + (wall >> 8 & 255) * 3 + (wall & 255) * 5
    walls = (0x5F5866, 0x84757E, 0x716878, 0x755E6D, 0x8C8088, 0x645C6C)
    tiles = {INDIGOS: ((0x64304F, 0x73395C, 0x512640), 0x8A4A70), VIOLETS: ((0x5A3460, 0x683E6E, 0x49294E), 0x7C4F82), SEAS: ((0x423B47, 0x4D4553, 0x36303B), 0x64304F)}
    roof, odd = tiles[roof]
    return dict(wall=walls[k % 6], wall_stone=(0x4A4350, 0x554C59, 0x413B47)[k % 3], trim=(0x562744, 0x332D39)[k % 2], roof=roof, patch=odd if patch else None,
                stone=0x3B3540, corner=0x3B3540, key=GOLD, frame=0x2F2A34, horn=OUTER["bone"])


class House:
    """A closed house while it is being drawn: solid body, skin, light, leaves."""
    lit_back = True  # False where the back is left plain, because back_wall() is laid over the ones that can be seen

    def __init__(self, wide, colours, floors, plan=None):
        """plan is "room" for a ground floor that can be entered, or a function that draws the ground floor instead of low()."""
        self.plan, self.room, self.inner_glow = plan, Shape(), Shape()
        self.door_z = F
        self.body, self.skin, self.glow, self.green = Shape(), Shape(), Shape(), Shape()
        self.wide, self.look, self.half, self.edge = wide, colours, wide / 2 - 0.5, wide / 2 - 0.04
        self.y = [0, *np.cumsum(floors)]
        self.door = None
        self.adrift = {}  # what has come loose: name -> (Shape, motion, the point it moves about)

    def loose(self, name, anim, pivot):
        """A part that hangs free. With an anim it moves on its own, and then it needs a reason to. A name ending in GLOW is light. Parts that belong together share motion and pivot."""
        if anim is None:
            return self.glow if name.endswith("GLOW") else self.skin
        self.adrift[name] = (Shape(), anim, pivot)
        return self.adrift[name][0]

    def mark(self):
        return [(s, len(s.verts)) for s in (self.body, self.skin, self.glow, self.green)]

    def carry(self, marks, yaw, k, at=(0, 0, 0)):
        """Turn, narrow and move everything drawn since mark(), about the middle of the house."""
        c, d, mid = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), (F + B) / 2
        for s, n in marks:
            s.verts[n:] = [((x * c + (z - mid) * d) * k + at[0], y + at[1], ((z - mid) * c - x * d) * k + mid + at[2]) for x, y, z in s.verts[n:]]

    def core(self, x, y, z, color=None):
        self.body.hull([(a, b, c) for a in x for b in y for c in z], self.look["wall"] if color is None else color)

    def footing(self):
        self.core((-self.half - 0.15, self.half + 0.15), (-22, 0.0), (B - 0.15, F + 0.15), NIGHT)
        course(self.skin, -self.half - 0.15, self.half + 0.15, -1.1, 1.1, F + 0.14, 0.3, PLINTH, 3.4)
        stones(self.skin, (-self.half, self.half), (-6.5, -1.1), F + 0.14, shade(PLINTH, 0.8), 1.8, 3.6)

    def sides(self, y0, y1, back=True, front=F, skip=()):
        """The walls between neighbours, mostly hidden, and the one behind."""
        long = front - B
        for side in (-1, 1):
            one = Shape()
            plaster(one, (-long / 2, long / 2), (y0, y1), 0.03, self.look["wall"], 5)
            put(self.skin, one, (side * self.half, 0, (front + B) / 2), 90 * side)
        if back:
            one, lit = Shape(), Shape()
            plaster(one, (-self.half, self.half), (y0, y1), 0.03, self.look["wall"], 4)
            for x in (-self.half * 0.55, self.half * 0.45) if self.lit_back else ():
                window(one, lit, None, x, y0 + 3.6, 2.6, 3.4, 0.03, self.look)
            put(self.skin, one, (0, 0, B), 180)
            put(self.glow, lit, (0, 0, B), 180)

    def low(self, door, windows, lamps=True, steps=8, ends=True):
        """The ground floor: laid stone, a door, windows (x, w, h, arch) on a sill at 3 studs."""
        s, g, v, k, top, h = self.skin, self.glow, self.green, self.look, self.y[1], self.half
        if callable(self.plan):
            self.plan(self)
            return self.sides(0, top)
        if self.plan:
            self.hollow([(door - DOOR[0] / 2, door + DOOR[0] / 2, DOOR[1] + 0.2)], [(x, w, q) for x, w, q, _, _ in windows])
        else:
            self.core((-h, h), (0, top), (B, F), k["wall_stone"])
        holes = [doorway(s, g, door, F, k)] if door is not None else []
        holes += [window(s, g, v, x, 3.0, w, q, F, k, a, (2, 2), box=box, shutters=not box and w < 3.2) for x, w, q, a, box in windows]
        stones(s, (-h + 0.95 * ends, h - 0.95 * ends), (0, top - 0.7), F, k["wall_stone"], holes=holes, mossy=MOSS)
        if ends:
            quoins(s, -h, (0, top - 0.7), F, k["corner"], -1)
            quoins(s, h, (0, top - 0.7), F, k["corner"], 1)
        if door is not None:
            self.door = door
            landing(self.body, door, F, 6.2, k["stone"])  # the rest of the way down is WM_STEPS
            if lamps:
                side = 1 if door <= 0 else -1
                lamp(s, g, door + side * 3.9, 6.2, F)
        self.sides(0, top)

    def hollow(self, doors, windows, wall=0.8, floor=None, sides=True):
        """Four walls round a real room in place of a solid ground floor. doors are (left, right, height); windows (middle, width, height) show inside."""
        k, h, top, i, g = self.look, self.half, self.y[1], self.room, self.inner_glow
        lime, z0, z1 = mix(k["wall"], 0xE9DFCC, 0.55), B + wall, F - wall
        for x in ((-h, -h + wall), (h - wall, h)):
            self.core(x, (0, top), (B, F), k["wall_stone"])
        self.core((-h, h), (0, top), (B, z0), k["wall_stone"])
        for a, b in spans(-h, h, [(d[0], d[1]) for d in doors]):
            self.core((a, b), (0, top), (z1, F), k["wall_stone"])
        for a, b, q in doors:
            self.core((a, b), (q, top), (z1, F), k["wall_stone"])
        a = h - wall
        boards_ = max(6, round(2 * a / 1.25))
        for n in range(boards_):
            x0, x1, cut = -a + 2 * a * n / boards_, -a + 2 * a * (n + 1) / boards_, rng.uniform(z0 + 5, z1 - 5)
            for p, q in ((z0, cut), (cut, z1)):
                c = tone(floor or 0x8E6A4A, 0.09)
                i.poly([(x0 + 0.02, 0.05, q - 0.02), (x1 - 0.02, 0.05, q - 0.02), (x1 - 0.02, 0.05, p + 0.02), (x0 + 0.02, 0.05, p + 0.02)], [(0, 1, 2, 3)], c)
            i.poly([(x0, top - 0.75, z0), (x1, top - 0.75, z0), (x1, top - 0.75, z1), (x0, top - 0.75, z1)], [(0, 1, 2, 3)], tone(shade(OAK, 0.82), 0.06))
        for n in range(4):
            z = z0 + (z1 - z0) * (n + 0.5) / 4
            i.hull([(x, y, z + q) for x in (-a, a) for y in (top - 1.35, top - 0.7) for q in (-0.3, 0.3)], tone(OAK_DARK))
        for yaw, at, long, holes, glazed in ((0, (0, 0, z0), a, [], []), (90, (-a, 0, (z0 + z1) / 2), (z1 - z0) / 2, [], []), (-90, (a, 0, (z0 + z1) / 2), (z1 - z0) / 2, [], []), (180, (0, 0, z1), a, doors, windows)):
            one, lit = Shape(), Shape()
            gaps = sorted((-d[1], -d[0]) for d in holes)
            for x0, x1 in spans(-long, long, gaps):
                plaster(one, (x0, x1), (0.9, top - 0.75), 0.0, lime, 3.2)
                course(one, x0, x1, 0.0, 0.9, 0.0, 0.16, k["trim"], 4)
            for d in holes:
                plaster(one, (-d[1], -d[0]), (d[2], top - 0.75), 0.0, lime, 3.2)
                surround(one, -(d[0] + d[1]) / 2, 0, d[1] - d[0], d[2], 0, 0, OAK_DARK, OAK_DARK, 0.4, 0.2, course_=9)
            for x, w, q in glazed:
                glass(lit, -x, 3.0, w, q, 0, 0.14, DIM, (2, 2))
                bars(one, -x, 3.0, w, q, 0, 0.12, OAK_DARK, (2, 2))
                slip(one, -x - w / 2 - 0.35, -x + w / 2 + 0.35, 2.7, 3.0, 0, 0.5, OAK, 0.06)
            put(i, one, at, yaw)
            put(g, lit, at, yaw)

    def band(self, y, z=F, proud=0.5, high=0.75):
        course(self.skin, -self.half, self.half, y - high, high, z, proud, self.look["stone"])

    def high(self, n, items, front=F, x=None, ends=True, stone=False):
        """An upper floor. items are windows (x, w, h, arch, box, shutters) on a sill 2.7 up."""
        s, k, h = self.skin, self.look, self.half
        x = x or (-h, h)
        y0, y1 = self.y[n], self.y[n + 1]
        self.core(x, (y0, y1), (B, front))
        plaster(s, x, (y0, y1), front + 0.02, k["wall"], 2.9)
        for c, w, q, a, box, shut in items:
            window(s, self.glow, self.green, c, y0 + 2.7, w, q, front, k, a, (2, 2), shut, box)
        if ends:
            quoins(s, x[0], (y0, y1), front, k["corner"], -1, 1.2)
            quoins(s, x[1], (y0, y1), front, k["corner"], 1, 1.2)
        self.sides(y0, y1, front=front)

    def jetty(self, y, front, n=6):
        """The floor above stands out over the street."""
        k = self.look
        self.core((-self.half, self.half), (y - 0.7, y + 0.02), (B, front + 0.1), k["trim"])
        course(self.skin, -self.half, self.half, y - 0.7, 0.75, front + 0.06, 0.24, k["trim"], 4.2)
        for i in range(n):
            corbel(self.skin, -self.half + 0.7 + (2 * self.half - 1.4) * i / (n - 1), y - 0.68, F, front - F + 0.1, 1.9, 0.55, k["stone"])


def foundation(rows, land, pale=False, beside=lambda r, e: None):
    """One stepped foundation under the houses of one terrace (rows that share a block in wayhaven.json, in order along the street), in world directions
    about its origin: (Shape, (x, floor, z)). Broad courses follow the curve of the row, piers stand at both ends, and where the fronts of a row spread
    apart a party wall closes the wedge between them. beside(row, side) finds the house next to a row's end that stands on another foundation."""
    s, base = Shape(), rows[0]["base"]
    o = np.mean([r["at"] for r in rows], 0)
    stone, cap = (shade(STONE_PALE, 0.8), STONE_PALE) if pale else (shade(PLINTH, 0.9), shade(PLINTH, 1.22))
    face = [np.array((math.sin(math.radians(r["yaw"])), math.cos(math.radians(r["yaw"])))) for r in rows]
    side = [np.array((n[1], -n[0])) for n in face]  # +x of each house
    if len(rows) > 1 and (np.array(rows[1]["at"]) - rows[0]["at"]) @ side[0] < 0:
        rows, face, side = rows[::-1], face[::-1], side[::-1]
    spot = lambda i, x, z: np.array(rows[i]["at"]) + side[i] * x * rows[i]["wide"] / 2 + face[i] * z  # noqa: E731
    out = F * 1.1 + 1.1

    def panel(p, q, n, top=-1.9, fins=(False, False)):
        """A stretch of the outer face from p to q, looking along n, down into the ground. Where it stands high, raked fins brace its ends."""
        low = min(land(*(p + (q - p) * t + n * u)) for t in np.linspace(0, 1, 6) for u in (0.4, 2)) - base - 1.3
        long, mid, one = float(np.hypot(*(q - p))), (p + q) / 2, Shape()
        yaw = math.degrees(math.atan2(*n))
        if low < top - 0.3:
            stones(one, (-long / 2, long / 2), (low, top), 0, stone, 2.1, 4.4)
            one.hull([(x, y, z) for x in (-long / 2, long / 2) for y, z in ((low, -3), (low, 0.02), (top, -3), (top, 0.02))], shade(stone, 0.7))
        one.hull([(x, y, z) for x in (-long / 2 - 0.05, long / 2 + 0.05) for y, z in ((top, -4), (top, 0.42), (top + 0.42, 0.42), (top + 0.6, 0.2), (top + 0.6, -4))], tone(cap, 0.03))
        slip(one, -long / 2, long / 2, top - 0.34, top - 0.16, 0.24, 0.06, BRASS, 0.03)
        for e, wanted in zip((-1, 1), fins):
            deep = land(*(mid + np.array((n[1], -n[0])) * e * long / 2 + n)) - base
            if wanted and deep < top - 1.5:
                x, foot = e * long / 2, deep - 0.8
                one.hull([(x + a * w, y, z) for a in (-1, 1) for w, y, z in ((0.55, foot, 0), (0.55, foot, 1.7), (0.45, (foot + top) / 2, 1.0), (0.3, top - 0.05, 0.36), (0.3, top - 0.05, 0))], shade(stone, 1.12))
        put(s, one, (mid[0] - o[0], 0, mid[1] - o[1]), yaw)
        return low

    joints = [spot(0, -1, out) - side[0] * 0.5] + [(spot(i, 1, out) + spot(i + 1, -1, out)) / 2 for i in range(len(rows) - 1)] + [spot(len(rows) - 1, 1, out) + side[-1] * 0.5]
    for i, (p, q) in enumerate(zip(joints, joints[1:])):
        n = np.array((-(q - p)[1], (q - p)[0])) / np.hypot(*(q - p))
        n = n if n @ face[0] > 0 else -n
        inner = (i > 0, i < len(rows) - 1)
        panel(p, q, n, fins=inner if (q - p) @ np.array((n[1], -n[0])) > 0 else inner[::-1])
        if not all(rows[i].get("behind", (True,))):  # its back is seen: the same course goes on there, between the back steps and the wall
            a, b = spot(i, 1, B - 0.7) + side[i] * 0.6 * (i == len(rows) - 1), spot(i, -1, B - 0.7) - side[i] * 0.6 * (i == 0)
            panel(a, b, -face[i])
    for i, e in ((0, -1), (len(rows) - 1, 1)):
        a, b = joints[0 if e < 0 else -1], spot(i, e, B - 0.7) + side[i] * e * 0.5
        panel(a, b, side[i] * e)
        down = lambda c: min(land(c[0] + u, c[1] + v) for u in (-1.6, 0, 1.6) for v in (-1.6, 0, 1.6)) - base - 1.2  # noqa: E731
        low = down(a)
        one = Shape()  # the pier at the corner
        block(one, (0, low, 0), (2.3, -low - 0.9, 2.3), stone, 0.2)
        one.hull([(x, y, z) for w, y in ((1.35, -0.9), (1.35, -0.45), (1.0, -0.25)) for x in (-w, w) for z in (-w, w)], cap)
        one.hull([(x, -0.25, z) for x in (-0.8, 0.8) for z in (-0.8, 0.8)] + [(0, 3.4, 0)], cap)
        put(s, one, (a[0] - o[0], 0, a[1] - o[1]), rows[i]["yaw"])
        if not all(rows[i].get("behind", (True,))):  # and a plain one at the back
            one = Shape()
            low = down(b)
            block(one, (0, low, 0), (1.9, -low - 0.9, 1.9), stone, 0.2)
            one.hull([(x, y, z) for w, y in ((1.12, -0.9), (1.12, -0.5), (0.5, -0.1)) for x in (-w, w) for z in (-w, w)], cap)
            put(s, one, (b[0] - o[0], 0, b[1] - o[1]), rows[i]["yaw"])
    pairs = [(rows[i], rows[i + 1]) for i in range(len(rows) - 1)] + [(rows[-1], beside(rows[-1], 1))]
    for r, other in pairs:
        if other is None:
            continue
        rise, turned_ = other["base"] - base, (other["yaw"] - r["yaw"] + 180) % 360 - 180
        for z, back in ((F - 0.6, 0), (B + 0.6, 180)):
            p, q = (np.array(h["at"]) + np.array((math.cos(math.radians(h["yaw"])), -math.sin(math.radians(h["yaw"])))) * e * h["wide"] / 2
                    + np.array((math.sin(math.radians(h["yaw"])), math.cos(math.radians(h["yaw"])))) * z for h, e in ((r, 1), (other, -1)))
            wide = float(np.hypot(*(q - p)))
            if (q - p) @ np.array((math.cos(math.radians(r["yaw"])), -math.sin(math.radians(r["yaw"])))) < -0.9:
                continue  # they stand into one another there
            if wide < 9:  # no two houses quite touch: their walls lean in a little
                one, low, high, half = Shape(), min(rise, 0) - (2 if not back else 7), max(rise, 0) + GROUND + UPPER - 1.5, wide / 2 + 0.9 + 0.7 * any(h["kind"] in ("faith", "craft") for h in (r, other))
                one.hull([(x * half, y, c) for x in (-1, 1) for y, c in ((low, -0.3), (low, 0), (high, 0), (high, -0.3))] + [(0, high + half + 1.2, -1.0), (0, high + half + 1.2, -0.3)], shade(stone, 0.8))  # thin where it reaches into the front walls: deeper, it would show in the rooms
                one.hull([(x * (wide / 2 + 0.35), y, c) for x in (-1, 1) for y in (low, high) for c in (-4, -0.2)], shade(stone, 0.8))
                if wide > 1.5:
                    course(one, -half + 0.3, half - 0.3, GROUND - 0.9, 0.7, 0.0, 0.25, cap)
                put(s, one, ((p + q)[0] / 2 - o[0], 0, (p + q)[1] / 2 - o[1]), r["yaw"] + turned_ / 2 + back)
    return s, (float(o[0]), base, float(o[1]))


def foundations(kit, prefix, rows, land, pale=False):
    """Every foundation of these rows, each its own mesh."""
    blocks = {}
    for r in rows:
        blocks.setdefault(r["block"], []).append(r)

    def beside(r, e):
        """The house joined to r on its side e, if it stands on the next foundation."""
        end = lambda q, k: np.array(q["at"]) + np.array((math.cos(math.radians(q["yaw"])), -math.sin(math.radians(q["yaw"])))) * k * q["wide"] / 2  # noqa: E731
        near = [q for q in rows if q["block"] != r["block"] and q["radius"] == r["radius"] and np.hypot(*(end(q, -e) - end(r, e))) < 5]
        return near[0] if near else None
    for n, part in sorted(blocks.items()):
        s, (x, y, z) = foundation(part, land, pale, beside)
        kit.mesh(f"{prefix}_{n:03}", s, seat="free")
        kit.place(f"{prefix}_{n:03}", x, z, 0, y=y)
    print("FOUNDATIONS", len(blocks))


def back_wall(wide, floors, k, door=True):
    """The back of a closed house where it can be seen, drawn on z = 0 and as wide as the house is there: a yard door under a small
    roof, windows, and stone down to the ground. floors is how many it has; the wall itself is the house's own."""
    s, g, v, e = Shape(), Shape(), Shape(), (wide / 2 - 0.5) * 0.94
    y = [0, GROUND, GROUND + UPPER, GROUND + 2 * UPPER - 1]
    side = e * 0.56
    holes = [window(s, g, v, x, 3.0, 2.8, 4.0, 0, k, 1.0, box=x > 0, shutters=x < 0) for x in ((-side, side) if door else (-side, 0, side))]
    if door:
        holes.append(doorway(s, g, 0, 0, k))
        hood(s, 0, 9.0, 0.1, 6.4, k, 2.6)
        lamp(s, g, 3.9, 5.4, 0)
    stones(s, (-e + 0.9, e - 0.9), (0, GROUND - 0.7), 0, k["wall_stone"], holes=holes, mossy=MOSS)
    for q in (-1, 1):
        quoins(s, q * e, (0, GROUND - 0.7), 0, k["corner"], q)
    course(s, -e, e, GROUND - 0.7, 0.75, 0, 0.45, k["stone"])
    for n in range(1, floors):
        for i, x in enumerate((-side, 0, side) if n == 1 else (-side, side)):
            window(s, g, v, x, y[n] + 2.7 + (n > 1), 2.7, 4.0 - 0.6 * (n > 1), 0.06, k, shutters=i != 1 and n == 1)
    course(s, -e, e, -1.1, 1.1, 0.1, 0.3, PLINTH, 3.4)
    stones(s, (-e, e), (-9.5, -1.1), 0.1, shade(PLINTH, 0.8), 1.7, 3.6)
    climber(v, e - 1.9, -1.0, 0.3, 15, 2.8, 110)
    return s, g, v


def adrift(kit, key, h):
    """Meshes for the loose parts of a house, each with its own motion; returns their names."""
    names = []
    for tag, (s, anim, pivot) in h.adrift.items():
        kit.mesh(f"{key}_{tag}", s if tag.endswith("GLOW") else settle_(s), solid=False, anim=anim, pivot=tuple(map(float, pivot)))
        names.append(f"{key}_{tag}")
    return names


def ring(s, at, r, thick, color=BRASS, sides=24, studs=6):
    """A level brass hoop with a few studs on it, so that one can see it turn."""
    p = [(math.sin(a), math.cos(a)) for a in np.arange(sides) * 2 * math.pi / sides]
    s.poly([(at[0] + a * (r + q), at[1] + y, at[2] + c * (r + q)) for q, y in ((-thick, 0), (0, thick * 0.6), (thick, 0), (0, -thick * 0.6)) for a, c in p],
           [(j * sides + i, (j + 1) % 4 * sides + i, (j + 1) % 4 * sides + (i + 1) % sides, j * sides + (i + 1) % sides) for j in range(4) for i in range(sides)], color)
    for k in range(studs):
        a = 2 * math.pi * k / studs
        x, z = at[0] + math.sin(a) * r, at[2] + math.cos(a) * r
        s.hull([(x, at[1] + thick * 2.6, z), (x, at[1] - thick * 2.6, z), *[(x + b * thick * 1.5, at[1], z + c * thick * 1.5) for b, c in ((1, 0), (-1, 0), (0, 1), (0, -1))]], WHITE)
    return s


def keel(s, x, z, y, deep, color, share=0.12, steps=2):
    """The underside of something that floats: it draws in, step by step, to a blunt point. x and z are the edges of what it carries."""
    mx, mz = (x[0] + x[1]) / 2, (z[0] + z[1]) / 2
    for k in range(steps):
        a, b = 1 - (1 - share) * k / steps - 0.03 * k, 1 - (1 - share) * (k + 1) / steps
        s.hull([(mx + (p - mx) * f, y - deep * h, mz + (q - mz) * f) for f, h in ((a, k / steps), (b, (k + 1) / steps)) for p in x for q in z], shade(color, 1 - 0.1 * k))
    return s


def tiers(h, c, r, y, high, k, n=10):
    """A cap that has come apart into three, one hanging over the other."""
    cuts, lift = ((1.0, 0.60, 0.0, 0.34), (0.66, 0.32, 0.36, 0.68), (0.38, 0.0, 0.70, 1.0)), (0, 1.7, 3.4)
    for j, ((a, b, t0, t1), up) in enumerate(zip(cuts, lift)):
        s = h.skin if j == 0 else h.loose(f"TIER_{j}", None, None)
        y0, y1 = y + up + high * t0, y + up + high * t1
        p, q = ([(c[0] + math.sin(t) * w, e, c[1] + math.cos(t) * w) for t in (np.arange(n) + 0.5) * 2 * math.pi / n] for w, e in ((r * a, y0), (r * b, y1)))
        for i in range(n):
            slope(s, None, p[i], p[(i + 1) % n], q[i], q[(i + 1) % n], k["roof"], 0.18, 1.35, 1.5, patch=k["patch"], under=k["roof"][2])
        turned(s, (c[0], y0 - 0.34, c[1]), [(r * a * 0.5, -0.5 if j else 0), (r * a, 0.16), (r * a + 0.1, 0.34), (r * a * 0.9, 0.44)], (lambda i, _: (k["stone"], k["stone"], BRASS)[i]) if j == 0 else (lambda i, _: (DUSK, BRASS, BRASS)[i]), n, yaw=180 / n)
        if b:
            turned(s, (c[0], y1 - 0.1, c[1]), [(r * b + 0.1, 0), (r * b + 0.05, 0.3), (r * b * 0.4, 0.45)], k["stone"], n, yaw=180 / n)
        else:
            finial(s, (c[0], y1 - 0.5, c[1]), k["horn"], k["key"], 1.3)


def round_tower(h, c, r, high, roof, n=10, sills=(10.8, 19.6), band=7.4, hung=None, apart=False):
    """A tower on a house's front, from below the ground to a pointed roof; its back third is inside the house and not drawn.
    hung is the height it hangs from instead, on stones that step out of the wall, where a room must stay clear under it."""
    k, face = h.look, 2 * r * math.sin(math.pi / n)
    foot = -22 if hung is None else hung
    h.body.cylinder((c[0], foot, c[1]), r * math.cos(math.pi / n) - 0.08, high - foot, k["wall_stone"], n)  # its corners stay behind the plaster
    for j in range(5 if hung is not None else 0):
        q = r + 0.25 - (r + c[1] - F) * (j / 5) ** 1.4
        far = math.acos(max(-1, min(1, (F - 0.1 - c[1]) / q)))
        h.skin.hull([(c[0] + math.sin(t) * q, y, c[1] + math.cos(t) * q) for t in np.linspace(-far, far, 9) for y in (hung - 0.75 * j - 0.7, hung - 0.75 * j)], tone(k["stone"], 0.05))
    for i in range(n):
        yaw = 360 / n * i
        if 130 < yaw < 230:
            continue
        one, lit = Shape(), Shape()
        e = face / 2
        if hung is None:
            stones(one, (-e, e), (-4, band), 0, k["wall_stone"], 1.3, 2.4)
            course(one, -e, e, band, 0.7, 0, 0.36, k["stone"])
        plaster(one, (-e, e), (hung if hung is not None else band + 0.7, high - 0.8), 0.04, k["wall"], 3)
        course(one, -e, e, high - 0.8, 0.8, 0, 0.5, k["stone"], gold=k["key"])
        for m in sills:
            clear = c[1] + math.cos(math.radians(yaw)) * r > F + 0.4 or m > h.y[-1]  # not where the house's own wall runs
            if i % 2 == (n > 12) and clear:
                glass(lit, 0, m, 1.6, 3.4, 0.8, 0.17, grid=(1, 2))
                bars(one, 0, m, 1.6, 3.4, 0.8, 0.15, k["frame"], (1, 2))
                slip(one, -1.0, 1.0, m - 0.35, m, 0, 0.5, k["stone"])
        a, d = math.radians(yaw), r * math.cos(math.pi / n)
        put(h.skin, one, (c[0] + math.sin(a) * d, 0, c[1] + math.cos(a) * d), yaw)
        put(h.glow, lit, (c[0] + math.sin(a) * d, 0, c[1] + math.cos(a) * d), yaw)
    # The cap has lifted off its tower. A brass crown stands in the gap and does not reach it.
    turned(h.skin, (c[0], high - 0.02, c[1]), [(r + 0.1, 0), (r + 0.1, 0.2), (r * 0.55, 0.35)], k["stone"], n, yaw=180 / n)
    turned(h.skin, (c[0], high + 0.3, c[1]), [(r * 0.5, 0), (r * 0.62, 0.9), (r * 0.5, 0.95)], BRASS, n)
    if apart:
        return tiers(h, c, r + 0.9, high + 1.7, roof, k, n)
    cone(h.skin, h.body, (c[0], high + 1.7, c[1]), r + 0.9, roof, k)
