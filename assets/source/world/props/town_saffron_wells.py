"""Saffron Wells, Sunscar: a walled bazaar town of cream and rose adobe, turquoise domes, saffron and red cloth.

The Spiral Well is the skyline: a ramped tower with a lantern of saffron cloth over the deepest well. The shop is the Caravan
Exchange, a tiled gate hall. Build, Town and paving come from town_cinder_quay.py. Cloth, lamps, panes, water, fire and door
leaves are their own meshes, hung on their hosts with Host.hang(); a door leaf's origin is its hinge, a wheel's its axle.
Shops are put together by stock() from counter, back fitting, till, sign and stand-ins, one slot for each thing that can be sold.
The middle is placed by hand; the quarters round it stand on prop_tools.lots(), one row of QUARTERS each.
landmark_the_three_wells.py uses the cloth, lantern, fire and date palm made here.
"""
import json, math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
from town_cinder_quay import Build, Town, paving  # noqa: E402
from prop_tools import ground, lots, turn  # noqa: E402

CREAM, ROSE, CLAY, EARTH, WHITE = 0xD6BE90, 0xC58F6B, 0xA66247, 0x80503A, 0xDDCBA4
TURQUOISE, TURQUOISE_DARK, BLUE, SAFFRON, SAFFRON_DARK, CRIMSON = 0x4C968B, 0x3D7D77, 0x37667A, 0xDD9C30, 0xC08227, 0xB23D27
WOOD, WOOD_LIGHT, DARK, BRASS, WATER, GLOW = 0x64412E, 0x9A6B44, 0x4B2F2A, 0xD39A3C, 0x4A93A0, 0xEDB65E
SHADE, STONES, ROPE, STRAW = 0xC0A679, (0xB98F63, 0xA87B55, 0xC7A377, 0x9A6B4C), 0xB79A68, 0xC2A05C
FOOT, BRONZE = 0xAD8259, 0x6E4B2C
SANDS = (0xCDA468, 0xC59B60, 0xD3AC73)
WATERS, LEAF, LEAF2, LEAF3, DRY = (0x4A93A0, 0x5CA3AB, 0x3F8494), 0x7F9A52, 0x6A8546, 0x97AC63, 0xA58A55
FIRE, EMBER = (0xE0702C, 0xEE9A3C, 0xF3C466), 0xD9572A


# ---------------------------------------------------------------- tools
class Work(Build):
    """Build whose hoops and arches are one closed strip each, a third lighter than separate blocks."""

    def strip(self, sections, color, loop=False):
        m, n, pts = len(sections), len(sections[0]), [p for q in sections for p in q]
        faces = [[i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k] for i in range(m if loop else m - 1) for k in range(n)]
        return self.solid(pts, faces if loop else faces + [list(range(n)), list(range((m - 1) * n, m * n))], color)

    def ring(self, centre, radius, thick, color, sides=12, axis="y", arc=(0, 360), wide=None):
        w, whole = (wide or thick) / 2, abs(arc[1] - arc[0]) >= 360
        rows = []
        for t in np.radians(np.linspace(arc[0], arc[1], sides + 1))[:-1 if whole else None]:
            c, d = math.cos(t), math.sin(t)
            rows.append([np.array(centre) + {"y": (c * r, u, d * r), "z": (c * r, d * r, u), "x": (u, d * r, c * r)}[axis]
                         for r, u in ((radius - thick / 2, -w), (radius + thick / 2, -w), (radius + thick / 2, w), (radius - thick / 2, w))])
        return self.strip(rows, color, whole)

    def arch(self, w, spring, rise, thick, deep, color, fill=None, point=1.8, n=4):
        def curve(half, up):
            right = [(half * (1 - t ** point), spring + up * t) for t in np.linspace(0, 1, n + 1)]
            return [(half, 0)] + right + [(-x, y) for x, y in reversed(right[:-1])] + [(-half, 0)]
        inner, outer = curve(w / 2, rise), curve(w / 2 + thick, rise + thick * 1.1)
        self.strip([[(*a, -0.2), (*b, -0.2), (*b, deep), (*a, deep)] for a, b in zip(inner, outer)], color)
        if fill is not None:
            self.hull([(x, y, z) for x, y in inner for z in (-0.2, 0.25)], fill)
        return self


class Host(Work):
    """Build that remembers what is hung on it, and collects its lit panes in a mesh of their own."""

    def __init__(self):
        super().__init__()
        self.panes, self.hung = Work(), []

    def hang(self, mesh, at=(0, 0, 0), yaw=0, scale=1.0):
        o, y = self.frame
        self.hung.append((mesh, tuple(turn(at, y) + o), y + yaw, scale))
        return self

    @property
    def lit(self):
        self.panes.frame = self.frame
        return self.panes


def turned(s, profile, pick, sides=16, at=(0, 0, 0)):
    """lathe() with a colour for every face: pick(row, side)."""
    pts = [(at[0] + math.cos(a) * r, at[1] + y, at[2] + math.sin(a) * r) for r, y in profile for a in np.arange(sides) * 2 * math.pi / sides]
    faces, colors, n = [list(range(sides))], [pick(0, 0)], len(profile)
    for k in range(n - 1):
        for j in range(sides):
            i = (j + 1) % sides
            faces.append([k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i, k * sides + i])
            colors.append(pick(k, j))
    faces.append([(n - 1) * sides + j for j in reversed(range(sides))])
    return s.poly(pts, faces, colors + [pick(n - 2, 0)])


def tube(s, path, radii, color, sides=6):
    """Bent rope, trunk, handle or flame through points."""
    path, pts, u = [np.array(p, float) for p in path], [], None
    for i, (p, r) in enumerate(zip(path, radii)):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        u = np.cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)) if u is None else u - t * np.dot(u, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        pts += [p + (u * math.cos(a) + v * math.sin(a)) * max(r, 0.02) for a in np.arange(sides) * 2 * math.pi / sides]
    faces = [[i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k] for i in range(len(path) - 1) for k in range(sides)]
    return s.solid(pts, faces + [list(range(sides)), list(range(len(pts) - sides, len(pts)))], color)


def drape(s, a, b, c, d, colors, nu=8, nv=4, sag=1.4, ripple=0.14, push=(0, -1, 0), thick=0.2, hem=None, scallop=0.0):
    """Cloth hung from the edge a-b; d-c is the far edge. Stripes run down it, or colors(i, j) picks every patch.
    push is the way it bellies; scallop adds a cut edge that long."""
    a, b, c, d, push = (np.array(p, float) for p in (a, b, c, d, push))

    def p(u, v):
        flat = (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
        return flat + push * (sag * math.sin(math.pi * u) * math.sin(math.pi * v) + ripple * v * math.sin(u * nu * 2.3 + v * 2.5))
    pick = colors if callable(colors) else lambda i, j: hem if hem is not None and (j in (0, nv - 1) and nv > 3 or i in (0, nu - 1)) else colors[i % len(colors)]
    top = [p(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    m, w = len(top), nu + 1
    faces, tones = [], []
    for j in range(nv):
        for i in range(nu):
            q = (j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i)
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                faces += [t, tuple(m + k for k in t)]
                tones += [pick(i, j)] * 2
    rim = [*range(w), *(j * w + nu for j in range(1, nv + 1)), *(nv * w + i for i in range(nu - 1, -1, -1)), *(j * w for j in range(nv - 1, 0, -1))]
    faces += [(i, k, m + k, m + i) for i, k in zip(rim, rim[1:] + rim[:1])]
    s.solid(top + [q + push * thick for q in top], faces, tones + [pick(0, 0) if hem is None else hem] * len(rim))
    if scallop:
        out = np.cross(b - a, (0, 1, 0))
        out /= np.linalg.norm(out)
        for i in range(nu):
            q, r = p(i / nu, 1), p((i + 1) / nu, 1)
            low = [q * (1 - k) + r * k - (0, scallop * h, 0) for k, h in ((0.06, 0.45), (0.3, 0.9), (0.5, 1), (0.7, 0.9), (0.94, 0.45))]
            s.hull([e + out * o for e in (q * 0.97 + r * 0.03, r * 0.97 + q * 0.03, *low) for o in (-0.1, 0.1)], pick(i, 1))
    return s


def rug(s, w, h, field, border, heart, z=0.0, x=0.0, y=0.0, wave=0.25, fringe=True):
    """Patterned cloth hanging from y down the plane z: border, field, a lozenge in the middle."""
    nu, nv = 7, max(7, round(h / 0.9))

    def pick(i, j):
        e = abs(i - 3) / 3 + abs(j - (nv - 1) / 2) / (nv / 2.6)
        return border if i in (0, 6) or j in (0, nv - 1) else heart if e < 0.55 else border if e < 0.9 else field
    drape(s, (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y - h, z), (x - w / 2, y - h, z), pick, nu, nv, 0.15, wave, (0, 0, 1), 0.22)
    for k in range(6 if fringe else 0):
        u = x + ((k + 0.5) / 6 - 0.5) * w * 0.94
        s.box((u, y - h - 0.3, z + 0.1), (w * 0.05, 0.8, 0.12), border)
    return s


def tile(s, x, y, z, r, color, up=0.22):
    """Lozenge tile standing proud of the plane z."""
    return s.hull([(x - r, y, z), (x + r, y, z), (x, y - r, z), (x, y + r, z), (x, y, z + up)], color)


def finial(s, at, k=1.0, moon=True):
    s.lathe([(0.28 * k, 0), (0.85 * k, 0.5 * k), (0.3 * k, 1.1 * k), (0.6 * k, 1.6 * k), (0.2 * k, 2.1 * k), (0.1 * k, 3.3 * k)], BRASS, 7, at)
    if moon:
        s.ring((at[0], at[1] + 3.9 * k, at[2]), 0.7 * k, 0.26 * k, BRASS, 7, "z", arc=(-235, 55))


def dome(s, r, h, color, y, neck=1.2, x=0, z=0, sides=16, ribs=8, dark=None):
    """Onion dome on a tiled drum, in alternate gores with raised ribs."""
    dark = dark or {TURQUOISE: TURQUOISE_DARK, SAFFRON: SAFFRON_DARK, WHITE: SHADE}.get(color, color)
    s.lathe([(r * 1.1, y - 0.4), (r * 1.1, y + neck * 0.6), (r * 1.03, y + neck)], (WHITE, SHADE), sides, (x, 0, z))
    rows = [(r * a, y + neck + h * b) for a, b in ((0.95, 0), (1.02, 0.12), (1.03, 0.26), (0.95, 0.42), (0.79, 0.58), (0.58, 0.73), (0.35, 0.87), (0.13, 1.0), (0.05, 1.08))]
    turned(s, rows, lambda k, j: dark if (j * ribs // sides) % 2 else color, sides, (x, 0, z))
    for k in range(ribs):
        a = 2 * math.pi * k / ribs
        tube(s, [(x + math.cos(a) * p, q, z + math.sin(a) * p) for p, q in rows[:-1]], [0.12 + r * 0.016] * (len(rows) - 1), WHITE if color != WHITE else TURQUOISE, 3)
    finial(s, (x, y + neck + h * 1.04, z), 0.5 + r * 0.08)


def wedge(s, r0, r1, a0, a1, y0, y1, color, cut=0.0):
    """One stone of a ring course."""
    return s.hull([(math.cos(a) * q, y, math.sin(a) * q) for a, k in ((a0, 1), (a1, 1)) for q, y in ((r0, y0), (r1, y0 + cut), (r1, y1 - cut), (r1 - cut, y1), (r0, y1), (r1 - cut, y0))], color)


def course(s, r0, r1, y, h, n, colors, seed=0, gap=0.012, turnby=0.0, wild=0.25):
    r = np.random.default_rng(seed)
    cut = [(k + turnby + r.uniform(-0.12, 0.12)) * 2 * math.pi / n for k in range(n)]
    for a, b in zip(cut, cut[1:] + [cut[0] + 2 * math.pi]):
        wedge(s, r0, r1 + r.uniform(-wild, wild), a + gap, b - gap, y, y + h, colors[r.integers(len(colors))], 0.16)


def jar(s, at, h, color, band=WHITE, sides=12, handles=True, lid=None):
    """Pottery jar with painted bands, a hollow neck and two handles."""
    sides = min(sides, 7 if h < 2.3 else 8)
    rows = [(0.26, 0), (0.47, 0.14), (0.56, 0.36), (0.53, 0.52), (0.4, 0.72), (0.21, 0.84), (0.22, 0.95), (0.33, 1.03), (0.19, 1.03), (0.17, 0.9)]
    s.lathe([(r * h * 0.9, y * h) for r, y in rows], (color, color, band, color, color, band, color, color, DARK), sides, at)
    for k in range(sides // 2 if h > 2.3 else 0):
        a = 2 * math.pi * (k + 0.25) / (sides // 2)
        c, u, q = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a))), np.array(at)
        s.hull([q + c * h * d * 0.9 + u * h * w + (0, h * y, 0) for d, w, y in ((0.52, 0, 0.23), (0.565, 0.06, 0.36), (0.565, -0.06, 0.36), (0.53, 0, 0.52), (0.4, 0, 0.36))], band)
    for e in (-1, 1) if handles else ():
        tube(s, [np.array(at) + (e * h * q, h * y, 0) for q, y in ((0.36, 0.68), (0.48, 0.86), (0.2, 0.9))], [h * 0.045] * 3, color, 4)
    if lid:
        s.lathe([(0.3 * h, h * 1.03), (0.26 * h, h * 1.09), (0.06 * h, h * 1.13), (0.08 * h, h * 1.18)], lid, 8, at)


def basket(s, at, r, h, fill=None, seed=1):
    """Woven basket: bands in turn, a rope rim, something heaped in it."""
    s.lathe([(r * 0.75, 0), (r * 0.92, h * 0.34), (r * 0.98, h * 0.66), (r, h * 0.9), (r * 1.12, h * 0.95), (r * 1.08, h * 1.08), (r * 0.86, h * 1.04), (r * 0.8, h * 0.8)],
            (STRAW, WOOD_LIGHT, DRY, ROPE, ROPE, ROPE, WOOD), 9, at)
    if fill:
        g = np.random.default_rng(seed)
        for k in range(7):
            a, q = k * 1.05, r * 0.55 * (k > 0)
            s.rock((at[0] + math.cos(a) * q, at[1] + h * (1.02 + 0.18 * (k == 0)), at[2] + math.sin(a) * q), (r * 0.72,) * 3, fill[g.integers(len(fill))], seed * 20 + k, 8)


def spice(s, at, r, color, bowl=WOOD_LIGHT):
    s.lathe([(r * 0.7, 0), (r, r * 0.35), (r * 1.06, r * 0.55), (r * 0.92, r * 0.55), (r * 0.62, r * 1.05), (r * 0.28, r * 1.55), (0.05, r * 1.8)], (bowl, WOOD, bowl, color, color, color), 9, at)


def sack(s, at, h, color=STRAW, yaw=0, fill=None):
    with s.at(*at, yaw):
        s.lathe([(0.42 * h, 0), (0.5 * h, 0.2 * h), (0.46 * h, 0.6 * h), (0.3 * h, 0.84 * h), (0.4 * h, h), (0.28 * h, h), (0.05 * h, h * 0.98 if not fill else h * 1.15)],
                (color, color, color, ROPE, color, fill or DARK), 8, (0, 0, 0), 0.8, 0.12)


def potted(s, at, r=1.0, color=CLAY):
    """Pot of aloe; the leaves move."""
    s.lathe([(r * 0.6, 0), (r * 0.9, r * 1.1), (r * 1.08, r * 1.1), (r * 1.08, r * 1.5), (r * 0.85, r * 1.5), (r * 0.8, r * 1.25)], (color, color, WHITE, color, EARTH), 9, at)
    s.hang("SW_ALOE", (at[0], at[1] + r * 1.3, at[2]), scale=round(r, 2))


def lantern(s, x, y, z, k=1.0, chain=0.0):
    """Brass cage hung at y on a chain; its flame is SW_LANTERN_GLOW."""
    if chain:
        s.beam((x, y - 0.1, z), (x, y + chain, z), 0.14, BRASS)
    s.lathe([(0.12, 0), (0.3 * k, -0.25 * k), (0.95 * k, -0.95 * k), (0.95 * k, -1.15 * k), (0.8 * k, -1.15 * k)][::-1], (BRONZE, BRONZE, TURQUOISE, BRONZE), 6, (x, y, z))
    s.lathe([(0.15 * k, -3.6 * k), (0.5 * k, -3.2 * k), (0.8 * k, -2.95 * k), (0.8 * k, -2.75 * k)], BRONZE, 6, (x, y, z))
    for j in range(4):
        a = math.pi * (j / 2 + 0.25)
        c, q = math.cos(a) * k, math.sin(a) * k
        tube(s, [(x + c * m, y - h * k, z + q * m) for m, h in ((0.72, 2.8), (0.95, 1.95), (0.76, 1.1))], [0.09 * k] * 3, BRONZE, 3)
    s.hang("SW_LANTERN_GLOW", (x, y - 2.0 * k, z), scale=k)


def wrap(s, x, y, z, r, h=0.5, color=ROPE):
    """Turns of rope round a pole."""
    s.lathe([(r, -h / 2), (r, h / 2)], color, 6, (x, y, z))


def flame(s, at, h, r, color, lean=(0.2, 0.0), sides=6):
    tube(s, [(at[0] + lean[0] * h * q * math.sin(q * 5), at[1] + h * y, at[2] + lean[1] * h * q * math.cos(q * 4)) for q, y in ((0, 0), (0.25, 0.16), (0.5, 0.38), (0.75, 0.68), (1, 1))],
         [r * 0.6, r, r * 0.86, r * 0.42, 0.02], color, sides)


def hearth():
    """Cooking fire: ring of stones, logs, an iron tripod. Flames, coals and the kettle are fitted."""
    s, r = Host(), np.random.default_rng(4)
    s.lathe([(2.5, -1), (2.4, 0.2), (0.4, 0.35)], (EARTH, DARK), 12)
    for k in range(11):
        a = 2 * math.pi * k / 11
        s.rock((math.cos(a) * 2.9, 0.35, math.sin(a) * 2.9), (1.5, 1.5 + r.uniform(0, 0.5), 1.3), STONES[k % 4], 60 + k, 13)
    for k in range(5):
        a = k * 1.26 + 0.3
        s.beam((math.cos(a) * 2.1, 0.35, math.sin(a) * 2.1), (-math.cos(a) * 0.5, 1.35, -math.sin(a) * 0.5), 0.55, DARK if k % 2 else WOOD, 6)
    for k in range(3):
        a = k * 2.094 + 0.5
        tube(s, [(math.cos(a) * 4, -0.6, math.sin(a) * 4), (math.cos(a) * 1.8, 4.2, math.sin(a) * 1.8), (-math.cos(a) * 0.35, 8.3, -math.sin(a) * 0.35)], [0.2, 0.17, 0.13], 0x54453C, 5)
    s.ring((0, 7.55, 0), 0.42, 0.22, ROPE, 8)
    for x, z, y in ((5.6, 1.4, 30), (-4.8, 3.4, 110)):  # stools and a jar to hand
        with s.at(x, 0, z, y):
            s.lathe([(1.0, 1.2), (1.1, 1.3), (1.1, 1.65), (0.9, 1.75)], (WOOD, WOOD_LIGHT, CRIMSON), 9)
            for k in range(3):
                s.beam((math.cos(k * 2.1) * 1.0, -0.3, math.sin(k * 2.1) * 1.0), (math.cos(k * 2.1) * 0.6, 1.3, math.sin(k * 2.1) * 0.6), 0.26, WOOD)
    jar(s, (3.6, -0.1, -3.9), 2.2, CLAY, WHITE, 10)
    for k in range(4):  # firewood
        s.beam((-5.6, 0.2 + 0.5 * (k > 1), -2.6 + 0.6 * (k % 2) + 0.3 * (k > 1)), (-2.8, 0.25 + 0.5 * (k > 1), -4.4 + 0.6 * (k % 2) + 0.3 * (k > 1)), 0.55, WOOD if k % 2 else WOOD_LIGHT, 6)
    return s.hang("SW_HEARTH_FIRE_GLOW").hang("SW_HEARTH_COALS_GLOW").hang("SW_HEARTH_KETTLE", (0, 7.5, 0))


def hearth_parts(t):
    fire, coals, pot = Work(), Work(), Work()
    for k in range(6):
        a = k * 1.05 + 0.2
        flame(fire, (math.cos(a) * 0.95, 0.5, math.sin(a) * 0.95), 1.7 + 0.5 * (k % 3), 0.5, FIRE[k % 2], (0.16, 0.14))
    flame(fire, (0.1, 0.8, 0), 3.0, 0.62, FIRE[1], (0.14, 0.1))
    flame(fire, (0.35, 0.8, 0.45), 2.2, 0.42, FIRE[2], (0.12, 0.16))
    flame(fire, (-0.4, 0.8, -0.2), 1.9, 0.4, FIRE[2], (-0.12, 0.1))
    for k in range(9):
        a, q = k * 2.4, 0.5 + 0.17 * k
        coals.rock((math.cos(a) * q, 0.42, math.sin(a) * q), (0.6, 0.5, 0.6), (EMBER, FIRE[0])[k % 2], k, 8)
    pot.beam((0, 0, 0), (0, -1.3, 0), 0.14, ROPE)
    tube(pot, [(math.cos(a) * 1.05, -2.6 + math.sin(a) * 1.35, 0) for a in np.linspace(0, math.pi, 7)], [0.09] * 7, BRASS, 4)
    pot.lathe([(0.5, -4.0), (1.05, -3.7), (1.25, -3.1), (1.1, -2.6), (1.25, -2.5), (1.25, -2.3), (1.0, -2.3), (0.95, -2.6)], (0x54453C, 0x54453C, 0x635247, BRASS, BRASS, BRASS, 0xB5713A), 12)
    t.mesh("SW_HEARTH_FIRE_GLOW", fire, solid=False, anim="Flicker", effect="Fire", emit=(0, 1.2, 0))
    t.mesh("SW_HEARTH_COALS_GLOW", coals, solid=False, anim="Pulse", effect="Embers", emit=(0, 0.8, 0))
    t.mesh("SW_HEARTH_KETTLE", pot, solid=False, anim="Sway", effect="Steam", emit=(0, -2.3, 0))


def lantern_glow():
    return Work().lathe([(0.28, -0.72), (0.5, -0.45), (0.58, 0.0), (0.42, 0.5), (0.2, 0.75)], (GLOW, 0xF3C97C, GLOW, GLOW), 5)


def frond(s, at, yaw, long, lift, fall, colors, wide=4.2, teeth=6):
    """Feather leaf: a blade folded along its rib, both edges cut into leaflets that point ahead."""
    a = math.radians(yaw)
    out, side = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))

    def p(t):
        return np.array(at) + out * long * t * (1 - 0.16 * t * t) + (0, lift * math.sin(math.pi * min(1, t * 1.1)) - fall * t * t, 0)
    pts, faces, tones = [], [], []
    for k in range(2 * teeth + 1):
        t = 0.14 + 0.86 * k / (2 * teeth)
        w = wide / 2 * (0.35 + 0.75 * math.sin(math.pi * (0.1 + 0.78 * t))) * (1.0 if k % 2 else 0.34) if 0 < k < 2 * teeth else 0.12
        edge = p(min(1.04, t + 0.05 * (k % 2))) - (0, w * 0.42, 0)
        pts += [edge + side * w, p(t) + (0, 0.16, 0), edge - side * w, p(t) - (0, 0.14, 0)]
    for k in range(2 * teeth):
        for j in range(4):
            faces.append([4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j])
            tones.append(colors[(k // 2 + j) % len(colors)])
    s.solid(pts, faces + [[0, 1, 2, 3], [8 * teeth + j for j in range(4)]], tones + [colors[0]] * 2)
    s.beam(np.array(at), p(0.16), 0.3, colors[-1], 3)


def palm(height, seed, fronds=12, teeth=6, bunches=3):
    """Date palm: ringed trunk, and its crown of fronds and fruit as a second mesh."""
    trunk, crown, r = Work(), Work(), np.random.default_rng(seed)
    bend, a0, n = height * r.uniform(0.14, 0.24), r.uniform(0, 6), max(6 if teeth < 6 else 9, round(height / 2.6))
    at = [np.array((math.cos(a0) * bend * t ** 1.8, -3 + (height + 3) * t, math.sin(a0) * bend * t ** 1.8)) for t in np.linspace(0, 1, n + 1)]
    k0 = height / 34
    for k, (p, q) in enumerate(zip(at, at[1:])):
        w = k0 * (1.3 - 0.45 * k / n + (0.45 if k < 2 else 0))
        tube(trunk, [p, p * 0.25 + q * 0.75, q], [w * 0.84, w * 1.0, w * 1.16], (0xA87C55, 0x9A6E4A, 0x8C6242)[k % 3], 8 if teeth > 5 else 6)
        for j in range((3 if k > n * 0.45 else 0) if teeth > 5 else k % 2):  # stubs of old leaves
            a = j * 2.1 + k * 1.1
            c = np.array((math.cos(a), 0, math.sin(a)))
            trunk.beam(q + c * w * 0.8 - (0, 0.5 * k0, 0), q + c * w * 1.75 + (0, 0.75 * k0, 0), 0.55 * k0, WOOD_LIGHT if j else 0x7A5236)
    for k in range(6):
        a = k * 1.05
        trunk.rock((math.cos(a) * 1.6 * k0, -0.1, math.sin(a) * 1.6 * k0), (2.2 * k0, 1.8 * k0, 2.0 * k0), EARTH, seed + k, 9)
    top, long = at[-1], height * 0.44
    for k in range(fronds):
        low = k % 3
        frond(crown, top + (0, 0.5 - 0.35 * low, 0), k * 137.5 + r.uniform(-8, 8), long * r.uniform(0.88, 1.08), long * (0.4, 0.3, 0.16)[low], long * (0.16, 0.42, 0.66)[low],
              ((LEAF, LEAF3), (LEAF, LEAF2), (LEAF2, LEAF))[low], long * 0.3, teeth)
    for k in range(bunches):
        frond(crown, top - (0, 1.0, 0), k * 120 + 40, long * 0.55, 0.2, long * 0.85, (DRY, 0x8F7446), long * 0.2, 4)
    for k in range(bunches):
        a = k * 2.1 + 0.7
        c = np.array((math.cos(a), 0, math.sin(a)))
        end = top + c * 2.6 * k0 - (0, 2.6 * k0, 0)
        tube(crown, [top - (0, 0.4, 0), top + c * 1.9 * k0 - (0, 0.5 * k0, 0), end], [0.2, 0.16, 0.12], SAFFRON_DARK, 4)
        for j, (dx, dy) in enumerate(((0, 0), (0.55, -0.7), (-0.5, -0.8), (0.05, -1.5))):
            crown.rock(end + np.array((dx, dy, 0.4 * (j % 2))) * k0, (1.3 * k0, 1.5 * k0, 1.3 * k0), (CLAY, SAFFRON_DARK, 0x8A4A2A)[(j + k) % 3], seed * 9 + k * 5 + j, 8)
    return trunk, crown


# ---------------------------------------------------------------- walls
def shell(w, h, d, y, lean, cut=1.1, grow=0.0):
    """Points of an adobe mass: leaning walls, worn corners."""
    pts = []
    for v, k in ((y, 1), (y + h, lean)):
        a, b = w / 2 * k + grow, d / 2 * k + grow
        pts += [(e * p, v, f * q) for e in (-1, 1) for f in (-1, 1) for p, q in ((a, b - cut), (a - cut, b))]
    return pts


def foot(s, w, d, deep=4, y=0, x=0, z=0, color=FOOT):
    """Mud-brick flare: wide where it goes into the ground, gone two studs up."""
    s.hull([(x + e * (w / 2 + g), y + v, z + f * (d / 2 + g)) for e in (-1, 1) for f in (-1, 1) for v, g in ((-deep, 1.7), (0.1, 1.15), (1.5, 0.05))], color)


def block(s, w, h, d, wall, y=0, deep=0, lean=0.95, trim=None, merlons=True, poles=0, gaps=(), seed=1):
    """Adobe storey with leaning walls, an uneven parapet and roof poles showing through the front. deep carries it into the
    ground on a stone foot; gaps are the (x, half width) of doorways that foot stops for, on the front."""
    r = np.random.default_rng(seed)
    if deep:
        foot(s, w, d, deep, y)
        for yaw, long, out in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
            with s.at(yaw=yaw):
                x = -long / 2 + 0.2
                while x < long / 2 - 0.6:
                    q = min(r.uniform(1.7, 3.6), long / 2 - 0.2 - x)
                    if yaw or not any(abs(x + q / 2 - g) < half + q / 2 for g, half in gaps):
                        s.box((x + q / 2, y + 0.9, out / 2 + 0.16), (q - 0.16, r.uniform(1.5, 2.7), 1.0), STONES[r.integers(4)], pitch=-9)
                    x += q
    s.hull(shell(w, h, d, y, lean), wall)
    a, b, t = w * lean, d * lean, trim or wall
    # The floor beam line and the parapet: short lengths, no two quite level.
    for yaw, long, out in ((0, a, b), (90, b, a), (180, a, b), (270, b, a)):
        with s.at(yaw=yaw):
            n = max(2, round(long / 7))
            for k in range(n):
                x, q, up = ((k + 0.5) / n - 0.5) * long, long / n, r.uniform(-0.16, 0.2)
                s.box((x, y + h + 0.55 + up / 2, out / 2 - 0.65), (q + 0.06, 2.0 + up, 1.6), t, top=0.96)
            s.box((0, y + h - 0.55, out / 2 + 0.02), (long - 1.4, 0.36, 0.5), t)
            if merlons and yaw in (0, 180):
                for e in (-1, 1):
                    s.box((e * (long / 2 - 0.9), y + h + 2.2, out / 2 - 0.8), (2.3, 1.2, 2.3), t)
                    s.box((e * (long / 2 - 0.9), y + h + 3.4, out / 2 - 0.8), (1.6, 1.5, 1.6), t, top=0.35)
    for k in range(poles):
        x = ((k + 0.5) / poles - 0.5) * (w - 4)
        for e in (-1, 1):
            q = b / 2 + r.uniform(1.2, 2.0)
            s.beam((x, y + h - 1.7, e * (b / 2 - 0.5)), (x, y + h - 1.8, e * q), 0.95, WOOD if k % 2 else WOOD_LIGHT, 6)
            if e > 0:
                s.box((x, y + h - 1.7, b / 2 + 0.2), (1.5, 1.5, 0.5), t)


def stain(s, x, w, h, color, seed=0):
    """Patch of older plaster standing a finger proud of the wall plane z = 0, sill at y = 0."""
    r = np.random.default_rng(seed)
    pts = [(x + math.cos(a) * w / 2 * r.uniform(0.75, 1.05), h / 2 + math.sin(a) * h / 2 * r.uniform(0.75, 1.05)) for a in np.arange(8) * math.pi / 4]
    s.hull([(p, q, z) for p, q in pts for z in (-0.3, 0.12)], color)


def doorway(s, leaf="SW_DOOR_BLUE", frame=WHITE, k=1.0, trim=TURQUOISE):
    """Pointed doorway 5.2 k wide: two leaves on their hinges before a dark hall, a moulded surround, two steps."""
    w, h, rise = 5.2 * k, 6 * k, 3.2 * k
    s.arch(w, h, rise, 1.2, 1.1, frame, fill=DARK, point=1.8, n=4)
    s.arch(w + 2.3, h, rise + 1.2, 0.55, 0.7, trim, point=1.8, n=3)
    s.box((0, h + rise + 1.0, 0.8), (1.3, 2.0, 1.3), trim, top=0.8)
    tile(s, 0, h + rise + 1.1, 1.45, 0.45, BRASS)
    for e in (-1, 1):
        s.box((e * (w / 2 + 0.7), 0.9, 0.7), (1.8, 1.8, 1.7), frame, top=0.9)
        s.box((e * (w / 2 + 0.65), h - 0.1, 0.65), (1.7, 0.6, 1.6), frame)
    s.box((0, 0, 1.6), (w + 3, 0.9, 3.4), EARTH)
    s.box((0, 0.42, 1.6), (w + 2.4, 0.3, 3.2), CLAY)
    s.box((0, -0.55, 2.6), (w + 4.4, 1.0, 4.4), CLAY)
    for e in (-1, 1):
        s.hang(leaf, (e * w / 2, 0.56, 0.6), 0 if e > 0 else 180, k)


def door_leaf(color):
    """Right-hand leaf, hinge at the origin; the same back and front, so turned about it is the left one."""
    s = Work()

    def top(q):
        return 5.4 + 3.2 * max(0, 1 - q / 2.6) ** (1 / 1.8)
    cuts = (0.05, 0.68, 1.32, 1.96, 2.52)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        s.hull([(q - 2.6, y, z) for q, y in ((a + 0.03, 0), (b - 0.03, 0), (a + 0.03, top(a) - 0.12), ((a + b) / 2, top((a + b) / 2) - 0.12), (b - 0.03, top(b) - 0.12)) for z in (-0.2, 0.2)], color)
    for y in (0.9, 3.0, 5.1):
        s.box((-1.3, y, 0), (2.4, 0.45, 0.62), BRASS if y != 3.0 else WOOD)
        for q in (0.35, 2.25) if y != 3.0 else (1.3,):
            for e in (-1, 1):
                s.hull([(-q + a, y + b, e * z) for a, b, z in ((-0.17, 0, 0.3), (0.17, 0, 0.3), (0, -0.17, 0.3), (0, 0.17, 0.3), (0, 0, 0.46))], BRASS if y == 3.0 else WOOD)
    for e in (-1, 1):
        s.ring((-2.15, 3.9, e * 0.32), 0.3, 0.14, BRASS, 5, "z")
    return s


def slot(s, w=2.4, h=3.4, rise=1.8, frame=WHITE, lit=False, glass=None, plain=False, shutters=False, k=1.0):
    """Small pointed window; the frame's origin is the sill. Lit panes go to the building's own glow mesh."""
    s.arch(w, h, rise, 0.7, 0.6, frame, fill=glass or DARK, n=2 if plain else 3)
    if lit:
        s.lit.hull([(x * (w / 2 - 0.06), y, z) for x, y in ((-1, 0.08), (1, 0.08), (-1, h), (1, h), (-0.72, h + rise * 0.5), (0.72, h + rise * 0.5), (0, h + rise * 0.93)) for z in (0.2, 0.31)], GLOW)
    s.box((0, -0.3, 0.5), (w + 2.2, 0.7, 1.3), frame)
    if plain:
        s.box((0, (h + rise) / 2, 0.36), (0.22, h + rise - 0.2, 0.24), WOOD)
        return
    s.box((0, (h + rise) / 2, 0.42), (0.18, h + rise - 0.3, 0.18), WOOD)
    for y in (h * 0.4, h * 0.95):
        s.box((0, y, 0.4), (w, 0.16, 0.2), WOOD)
    s.box((0, h + rise + 0.75, 0.5), (0.8, 1.1, 0.8), frame, top=0.8)
    if shutters:
        for e in (-1, 1):
            s.hang("SW_SHUTTER", (e * (w / 2 + 0.72), 0.1, 0.72), 0 if e > 0 else 180, round(h / 3.4, 3))


def shutter():
    """Louvred leaf standing open, hinge at the origin, the same back and front."""
    s = Work()
    for x in (0.12, 1.28):
        s.box((x, 1.9, 0), (0.24, 3.9, 0.3), TURQUOISE_DARK)
    for y in (0.12, 1.9, 3.72):
        s.box((0.7, y, 0), (1.0, 0.28, 0.28), TURQUOISE_DARK)
    for k in range(7):
        s.box((0.7, 0.5 + 0.46 * k + 0.16 * (k > 2), 0), (0.95, 0.3, 0.1), TURQUOISE, pitch=32)
    return s


def tile_band(s, w, y, z, n, h=1.7, colors=(SAFFRON, WHITE)):
    """Turquoise strip of lozenge tiles between two mouldings."""
    s.box((0, y, z), (w, h, 0.5), TURQUOISE)
    for e in (-1, 1):
        s.box((0, y + e * h / 2, z + 0.1), (w + 0.2, 0.3, 0.6), WHITE)
    for k in range(n):
        x = ((k + 0.5) / n - 0.5) * w
        tile(s, x, y, z + 0.24, h * 0.36, colors[k % len(colors)])
        if k:
            s.box((x - w / n / 2, y, z + 0.2), (0.28, h * 0.45, 0.26), TURQUOISE_DARK)


def awning(w, out, colors, drop=3.2):
    """Striped cloth hung from the wall at the origin, bellied and cut in scallops. Its poles belong to the wall."""
    return drape(Work(), (-w / 2, 0, 0.1), (w / 2, 0, 0.1), (w / 2, -drop, out), (-w / 2, -drop, out), colors, max(5, round(w / 1.5)), 4, 0.5, 0.1, scallop=1.5)


def awning_frame(s, w, out, y, drop=3.2):
    for e in (-1, 1):
        s.box((e * (w / 2 - 0.4), (y - drop) / 2 - 0.7, out - 0.3), (0.6, y - drop + 0.6, 0.6), WOOD)
        s.box((e * (w / 2 - 0.4), 0.3, out - 0.3), (1.1, 1.2, 1.1), CLAY, top=0.8)
        s.beam((e * (w / 2 - 0.3), y - 0.35, 0), (e * (w / 2 - 0.3), y - drop - 0.4, out), 0.3, WOOD_LIGHT)
    s.beam((-w / 2 - 0.4, y - drop - 0.42, out - 0.1), (w / 2 + 0.4, y - drop - 0.42, out - 0.1), 0.36, WOOD_LIGHT)
    s.box((0, y + 0.15, 0.15), (w + 0.6, 0.4, 0.5), WOOD)


# ---------------------------------------------------------------- buildings
def bench(s, x, z, w, color=ROSE):
    """Mud bench built against a wall, with a mat."""
    s.box((x, 0.8, z), (w, 2.6, 2.2), color, top=0.95)
    s.box((x, 2.15, z), (w - 0.6, 0.3, 2.0), CRIMSON)
    for k in (-1, 0, 1):
        s.box((x + k * w * 0.27, 2.2, z), (w * 0.09, 0.3, 2.04), SAFFRON)


def flat_house():
    """Two stepped cubes, an outside stair and a shaded roof terrace."""
    s = Host()
    block(s, 26, 13, 20, CREAM, deep=4, poles=6, trim=WHITE, gaps=((-5.5, 5),), seed=2)
    with s.at(-5, 13, -1.5):
        block(s, 14, 9.5, 14, ROSE, poles=3, seed=3)
        with s.at(0, 3.4, 6.9):
            slot(s, 3, 3.4, lit=True, shutters=True)
        with s.at(7, 0.4, 0, 90):  # way out to the terrace
            s.arch(3.4, 5, 2, 0.7, 0.6, WHITE, fill=DARK, point=1.8, n=4)
        s.hang("SW_CHIMNEY", (-4, 9.4, -4))
    with s.at(-5.5, 0.6, 9.9):
        doorway(s, k=1.0)
        lantern(s, 4.3, 9.4, 1.5, 0.75)
        s.beam((4.3, 9.5, -0.4), (4.3, 9.5, 1.8), 0.3, WOOD)
    for x in (3.4, 9):
        with s.at(x, 5, 9.7):
            slot(s, shutters=x > 5, lit=x < 5)
    bench(s, 5.6, 10.8, 9)
    for k in range(9):  # stair up the right side
        h = 1.4 * (k + 1)
        s.box((15.2, h / 2 - 2, 8.6 - k * 1.9), (4.6, h + 4, 2.0), CREAM if k % 3 else ROSE)
        s.box((15.3, h + 0.05, 8.7 - k * 1.9), (4.9, 0.3, 2.15), CLAY)
        if k % 2 == 0:
            s.box((17.3, h + 0.9, 8.6 - k * 1.9), (0.9, 1.9, 2.0), WHITE, top=0.7)
    with s.at(0, 0, 9.85):
        stain(s, 11.4, 3, 3.6, SHADE, 4)
        s.worn(((-11, 3.6), (6.2, 11), (11.4, 3)), (CLAY, EARTH, ROSE), 2)
    with s.at(0, 0, -9.85, 180):
        s.worn(((-11, 9.6), (3.6, 3)), (CLAY, EARTH, ROSE), 3)
    for z in (-8.4, 8):  # posts of the washing line, on the lower roof's edge
        s.beam((-12, 13, z * 0.9), (-12, 19.6, z * 0.9), 0.35, WOOD)
    s.hang("SW_FLAT_HOUSE_WASHING", (-12, 19.2, 0), 90, 1.45)
    for x, z in ((3.6, 7.6), (11.6, 7.6), (11.6, -7)):
        s.beam((x, 12.8, z), (x + 0.2, 22.6, z), 0.6, WOOD, 6)
        wrap(s, x + 0.15, 21.6, z, 0.5)
    s.hang("SW_FLAT_HOUSE_SHADE", (2.4, 21.9, 0)).hang("SW_VINE", (-11.6, 13.4, 9.6), 0, 1.1)
    s.box((7.6, 13.25, 1.5), (6.6, 0.3, 8), CRIMSON)  # terrace: rug, cushions, water jars
    s.box((7.6, 13.35, 1.5), (5, 0.3, 6.4), SAFFRON)
    for x, z, c in ((5.4, -1, BLUE), (9.8, 0.6, CLAY), (5.6, 4, SAFFRON_DARK)):
        s.box((x, 13.9, z), (1.8, 0.9, 1.7), c, yaw=x * 9, top=0.75)
    jar(s, (9.6, 13.1, -5.2), 3.2, CLAY)
    jar(s, (6.9, 13.1, -6), 2.4, TURQUOISE)
    with s.at(0, 0, 0, 270):
        for x in (-5, 4):
            with s.at(x, 5, 12.7):
                slot(s, plain=x > 0, lit=x < 0)
    with s.at(0, 0, 0, 180):
        for x in (-7, 0, 7):
            with s.at(x, 5.4, 9.7):
                slot(s, plain=x != 0, lit=x == 0)
    potted(s, (-10.6, 0.2, 11.4), 1.1)
    sack(s, (11.4, -0.1, 12.6), 2.4, STRAW, 20)
    return s


def dome_house():
    """Square hall under a turquoise dome with corner turrets."""
    s = Host()
    block(s, 25, 14, 23, ROSE, deep=4, trim=WHITE, merlons=False, gaps=((0, 7),), seed=5)
    s.lathe([(10, 14), (9.4, 18.4)], CREAM, 8, twist=0)
    for k in range(8):
        with s.at(0, 15, 0, 22.5 + 45 * k), s.at(0, 0, 8.7):
            slot(s, 1.7, 1.4, 1, plain=True, lit=k % 2 == 0)
            for e in (-1, 1):
                tile(s, e * 2.1, 1.6, 0.35, 0.55, TURQUOISE)
    dome(s, 9, 11, TURQUOISE, 18.4, sides=20, ribs=10)
    for x in (-1, 1):
        for z in (-1, 1):
            at = (x * 12.2, 0, z * 11.2)
            s.lathe([(2.8, -4), (2.3, 1.6), (2.0, 2.0), (1.9, 9.4), (2.15, 9.6), (2.15, 10.2), (1.85, 10.4), (1.85, 15.6), (2.4, 16.4), (2.4, 17.2), (1.7, 17.4), (1.7, 18.2)],
                    (FOOT, WHITE, CREAM, TURQUOISE, TURQUOISE, WHITE, CREAM, WHITE, WHITE, WHITE, WHITE), 8, at)
            s.lathe([(1.8, 18.2), (2.0, 19), (1.7, 20.2), (0.8, 21.6), (0.1, 22.6)], TURQUOISE, 8, at)
            finial(s, (at[0], 22.2, at[2]), 0.5, False)
    s.box((0, 7.6, 11.4), (12, 15.8, 1.6), CREAM)
    with s.at(0, 0, 12.1):
        tile_band(s, 11.4, 14.3, 0.1, 7)
    s.box((0, 15.8, 11.6), (13, 0.7, 2.4), WHITE)
    for k in range(5):
        s.box((-4.8 + 2.4 * k, 16.9, 11.6), (1.4, 1.6, 1.3), CREAM, top=0.45)
    with s.at(0, 0.6, 12.2):
        doorway(s, k=1.08)
        for e in (-1, 1):
            lantern(s, e * 5.1, 9.6, 1.5, 0.75)
            s.beam((e * 5.1, 9.7, -0.4), (e * 5.1, 9.7, 1.8), 0.3, WOOD)
    with s.at(yaw=180):
        s.box((0, 7.6, 11), (12, 15.6, 1.4), CREAM)
        s.box((0, 15.6, 11.2), (13, 1, 2), TURQUOISE)
        for x in (-8.6, -3, 3, 8.6):
            with s.at(x, 5, 11.6 if abs(x) < 5 else 11.2):
                slot(s, 2.4, 4, lit=x == 3, plain=abs(x) > 5)
    for e in (-1, 1):
        with s.at(e * 8.6, 5, 11.2):
            slot(s, 2, 3.4, shutters=False, lit=e > 0)
        with s.at(0, 0, 0, 90 * e):
            for x in (-5, 0, 5):
                with s.at(x, 5, 12.2):
                    slot(s, 2.4, 3.8, lit=x == 0, plain=x != 0)
            tile_band(s, 15, 12.3, 11.95, 9, 1.3)
        potted(s, (e * 6.9, 0, 13.7), 1.2, TURQUOISE_DARK)
    s.hang("SW_VINE", (9.4, 14.6, 11.2), 0, 1.15)
    with s.at(0, 0, 11.6):
        s.worn(((-10, 3.4),), (CLAY, EARTH, CREAM), 7)
    return s


def wind_house():
    """Long house with a tall wind-catcher tower."""
    s = Host()
    block(s, 30, 12, 20, CREAM, deep=4, poles=7, trim=ROSE, gaps=((-7.5, 5),), seed=8)
    with s.at(9, 0, -3):
        s.hull(shell(9.6, 42, 9.6, 0, 0.9, 0.8), ROSE)
        s.box((0, 25, 0), (10, 1.2, 10), WHITE)
        for a in range(0, 360, 90):
            with s.at(yaw=a):
                s.hull([(x, y, z) for x in (-3.55, 3.55) for y in (28.6, 40) for z in (4, 4.45 - (y - 28.6) * 0.012)], DARK)
                for x in (-3.6, -1.2, 1.2, 3.6):  # fins between the shafts
                    s.box((x, 34.4, 4.5), (0.55, 12, 0.7), WHITE)
                for x in (-2.4, 0, 2.4):
                    for e in (-1, 1):
                        s.hull([(x + e * p, y, z) for p, y in ((1.0, 38.4), (1.0, 40.2), (0, 40.2), (0, 39.9)) for z in (4.3, 4.8)], WHITE)
                s.box((0, 28.4, 4.7), (8.6, 0.7, 1.0), WHITE)
                for y, q in ((14.6, 6), (22, 6.4), (27, 6.4)):
                    for x in (-3, 3):
                        s.beam((x, y, 4), (x, y - 0.15, q), 0.7, WOOD, 6)
                tile_band(s, 7.6, 19, 4.6, 5, 1.4)
            s.hang("SW_WIND_HOUSE_LOUVRES", (0, 0, 0), a)
        s.box((0, 41.8, 0), (10.4, 1.2, 10.4), WHITE)
        s.box((0, 42.6, 0), (9.6, 0.6, 9.6), CLAY)
        s.box((0, 43.6, 0), (8.4, 1.6, 8.4), ROSE, top=0.7)
        for e in (-1, 1):
            for f in (-1, 1):
                s.box((e * 4.1, 43.6, f * 4.1), (1.6, 2.2, 1.6), WHITE, top=0.35)
        s.box((0, 45, 0), (3, 2.6, 3), TURQUOISE, top=0.2)
        s.hang("SW_WIND_HOUSE_VANE", (0, 46, 0))
    with s.at(-7, 12, -2):
        block(s, 13, 7.5, 13, CREAM, trim=ROSE, seed=9)
        with s.at(0, 2.2, 6.3):
            slot(s, 3, 2, lit=True, shutters=True)
        s.hang("SW_CHIMNEY", (3.4, 7.3, -3.4))
    with s.at(-7.5, 0.6, 9.9):
        doorway(s, "SW_DOOR_TEAL", trim=ROSE)
        with s.at(0, 0, 0.6):
            awning_frame(s, 9.6, 5, 13)
            s.hang("SW_WIND_HOUSE_AWNING", (0, 13, 0.15))
        lantern(s, 0, 11.4, 2.7, 0.7, 0.6)
    with s.at(0, 0, 9.8):
        stain(s, 9.4, 4, 4.4, SHADE, 6)
        s.worn(((-13.4, 3.4), (4, 3.4), (13, 9)), (CLAY, EARTH, ROSE), 4)
    for x in (1, 7, 12):
        with s.at(x, 5, 9.7):
            slot(s, lit=x == 7, shutters=x == 7)
    bench(s, 7, 10.8, 8, CREAM)
    with s.at(0, 0, 0, 270):
        for x in (-4, 5):
            with s.at(x, 5, 14.7):
                slot(s, plain=x > 0, lit=x < 0)
    with s.at(0, 0, 0, 180):
        for x in (-10, -3, 4, 10):
            with s.at(x, 5, 9.7):
                slot(s, plain=True, lit=x == 4)
    # On the long roof: drying racks of dates and peppers, jars by the tower's foot
    for x, c in ((2.2, CLAY), (13, SAFFRON_DARK)):
        s.box((x, 13.6, 5.2), (2.6, 0.3, 4.6), WOOD_LIGHT)
        for k in range(6):
            s.rock((x - 0.6 + 1.2 * (k % 2), 13.95, 3.8 + 1.4 * (k // 2)), (1.0, 0.7, 1.1), c, k, 8)
    jar(s, (7, 12.1, 4.6), 2.6, CLAY)
    jar(s, (9.4, 12.1, 5.2), 2.0, TURQUOISE)
    potted(s, (-13.6, 0, 11.7), 1.2)
    basket(s, (12.6, -0.1, 12), 1.2, 1.6, (SAFFRON, CLAY), 3)
    return s


def lattice(s, w, h, z, n, m, lit=()):
    """Turned-wood screen over dark, in n by m bays; bays listed in lit glow."""
    s.box((0, h / 2, z - 0.15), (w, h, 0.3), DARK)
    a, b = w / n, h / m
    for i in range(n):
        for j in range(m):
            x, y = (i + 0.5) * a - w / 2, (j + 0.5) * b
            if (i, j) in lit:
                s.lit.box((x, y, z + 0.05), (a - 0.4, b - 0.4, 0.14), GLOW)
            for e in (-1, 1):
                s.beam((x - a * 0.42, y - e * b * 0.42, z + 0.2), (x + a * 0.42, y + e * b * 0.42, z + 0.2), 0.16, WOOD)
    for i in range(n + 1):
        s.box((i * a - w / 2, h / 2, z + 0.2), (0.36, h, 0.5), WOOD)
    for j in range(m + 1):
        s.box((0, j * b, z + 0.22), (w + 0.4, 0.36, 0.5), WOOD)


def row_house():
    """Three storeys with a carved timber balcony over the door."""
    s = Host()
    block(s, 19, 26, 19, WHITE, deep=4, lean=0.93, trim=TURQUOISE, gaps=((-4, 5),), seed=11)
    s.box((0, 12.4, 0), (19.6, 0.8, 19.6), CLAY)
    s.box((0, 13.0, 0), (19.9, 0.4, 19.9), WOOD)
    for a in (0, 90, 270):
        with s.at(yaw=a):
            for k in range(8):
                s.box((-7.7 + 2.2 * k, 11.7, 9.55), (0.7, 0.8, 1.0), WOOD)
    with s.at(-4, 0.6, 9.4):
        doorway(s, "SW_DOOR_RED", frame=CLAY)
        lantern(s, 4.5, 9, 1.6, 0.75)
        s.beam((4.5, 9.1, -0.4), (4.5, 9.1, 1.9), 0.3, WOOD)
    with s.at(4.6, 4.6, 9.3):
        slot(s, 2.8, 3.8, frame=CLAY, lit=True)
    with s.at(0, 13.4, 8.6):  # balcony box
        for k in range(7):
            s.box((-5.7 + 1.9 * k, 0, 2.3), (1.8, 0.7, 5.8), WOOD if k % 2 else WOOD_LIGHT)
        s.box((0, -0.55, 4.6), (13.4, 0.6, 0.7), WOOD)
        s.box((0, 5, 2), (12, 9, 4.0), WOOD_LIGHT)
        with s.at(0, 1.2, 4.1):
            lattice(s, 11.4, 7.6, 0.1, 5, 3, ((1, 1), (2, 1), (3, 1), (1, 2), (3, 2)))
        for e in (-1, 1):
            with s.at(e * 6, 1.2, 2, 90 * e):
                lattice(s, 3.4, 7.6, 0.1, 2, 3)
        for k in range(4):  # lapped courses of its little roof
            q0, q1, y0, y1 = 5.9 - 1.5 * k, 5.9 - 1.5 * (k + 1), 9.2 + 0.75 * k, 9.2 + 0.75 * (k + 1)
            for j in range(7):
                w = 14.6 - k * 1.1
                x = ((j + 0.5) / 7 - 0.5) * w
                s.hull([(x + e * w / 14.6, y + u, z) for e in (-1.0, 1.0) for y, z in ((y0, q0 + 0.25), (y1 + 0.1, q1 - 0.2)) for u in (0, 0.45 if j % 2 else 0.35)], TURQUOISE if (j + k) % 2 else TURQUOISE_DARK)
        s.box((0, 9.2, 2), (12.6, 0.8, 5), WOOD)
        s.hull([(x, y, z) for x in (-6, 6) for y, z in ((9.4, 4.8), (9.4, -0.4), (12, 0.2), (12, -0.4))], WOOD)
        for x in (-5.4, 0, 5.4):
            s.beam((x, -4, 0.4), (x, -0.4, 4), 0.8, WOOD)
            s.box((x, -4.1, 0.6), (1.2, 1.4, 1.0), CLAY, top=1.2)
        s.hang("SW_ROW_HOUSE_RUG", (6.4, 0.5, 1.9), 90)
    for e in (-1, 1):
        with s.at(0, 0, 0, 90 * e):
            for y in (5, 15.5):
                for x in (-4, 4):
                    with s.at(x, y, 9.2 - y * 0.015):
                        up = y > 9
                        slot(s, 2.2, 3.4, frame=CLAY, lit=x * e > 0 and up, plain=not (up and x * e > 0), shutters=up and x * e > 0)
            s.worn(((7, 9 if e > 0 else 3.6),), (CLAY, ROSE, STONES[0]), 5 + e)
    with s.at(yaw=180):
        for x in (-4.4, 4.4):
            for y in (5, 16):
                with s.at(x, y, 9.2 - y * 0.015):
                    slot(s, 2.6, 3.8, frame=CLAY, plain=True, lit=x < 0 and y > 9)
    with s.at(3.5, 26, -3.5):
        s.hull(shell(8.6, 7, 8.6, 0, 0.94, 1.6), CREAM)
        for a in range(0, 360, 90):
            with s.at(0, 1.8, 0, a), s.at(0, 0, 4.1):
                slot(s, 1.8, 2, 1.2, frame=CLAY, plain=True, lit=a == 0)
        s.box((0, 6.7, 0), (8.9, 0.6, 8.9), TURQUOISE)
        dome(s, 4, 5.4, SAFFRON, 7, 0.8, sides=16)
    s.hang("SW_CHIMNEY", (-6, 25.8, -6)).hang("SW_VINE", (-7.4, 26.6, 8.6))
    jar(s, (-5, 26, 3), 2.8, CLAY)
    basket(s, (4.4, -0.1, 11.4), 1.3, 1.5, (CRIMSON, SAFFRON), 5)
    jar(s, (7.4, -0.1, 11.2), 2.8, TURQUOISE)
    return s


def arcade():
    """Market arcade: four pointed arches, cloth hung between, goods inside."""
    s, w, d = Host(), 50, 20
    foot(s, w, d)
    r = np.random.default_rng(6)
    for k in range(13):  # tiled floor, and one worn step along the front
        s.box((-24 + 4 * k, 0.35, d / 2 - 2.4), (3.86, r.uniform(0.75, 0.95), 7.6), (SHADE, CREAM, FOOT)[r.integers(3)])
        if k not in (0, 12):
            s.box((-24 + 4 * k + r.uniform(-0.1, 0.1), -0.35, d / 2 + 2.3), (3.8, r.uniform(1.0, 1.25), 2.3 + r.uniform(-0.3, 0.2)), STONES[r.integers(3)], top=0.95)
    s.box((0, 8.4, -d / 2 + 3.4), (w, 16, 6.8), CREAM)
    s.box((0, 14.8, 1.6), (w, 3.4, d - 3.4), CREAM)
    with s.at(0, 0, d / 2):
        tile_band(s, w - 0.4, 17, 0.0, 26, 1.6)
    s.box((0, 17, -0.4), (w + 0.6, 1.2, d - 0.8), TURQUOISE)
    s.box((0, 18.2, 0.6), (w, 1.0, d - 0.6), WHITE)
    for k in range(13):  # crenels
        s.box((-24 + 4 * k, 19.3, d / 2 - 0.6), (2.4, 1.5, 1.1), CREAM if k % 2 else WHITE, top=0.5)
    pitch = w / 4
    for k in range(5):
        x = (k - 2) * pitch * 0.965
        s.hull([(x + e * p, y, d / 2 - 2 + f * q) for e in (-1, 1) for f in (-1, 1) for p, q in ((1.5, 1.1), (0.95, 1.7)) for y in (0.5, 13.5)], CREAM)
        for y, h, a, c in ((0.9, 1.0, 4.4, STONES[0]), (1.8, 0.8, 3.9, ROSE), (8.4, 0.35, 3.6, CLAY), (9.0, 0.8, 4.0, WHITE), (9.6, 0.4, 4.3, WHITE)):
            s.box((x, y, d / 2 - 2), (a, h, a + 0.3), c, top=1 if y != 1.8 else 0.93)
        for q in (3.6, 5.6):
            tile(s, x, q, d / 2 - 0.32, 0.7, TURQUOISE if q < 5 else SAFFRON)
        s.box((x, 20, d / 2 - 1), (2.6, 3, 2.6), WHITE, top=0.4)
    for k in range(4):
        x = (k - 1.5) * pitch * 0.965
        with s.at(x, 0.6, d / 2 - 1.4):  # spandrels, and the voussoirs that give each opening its point
            curve = [(5.0 * (1 - t ** 1.8), 8.6 + 4.6 * t) for t in np.linspace(0, 1, 6)]
            for e in (-1, 1):
                for i, ((a, y), (b, q)) in enumerate(zip(curve, curve[1:])):
                    s.hull([(e * u, v, z) for u, v in ((a, y), (b, q), (a, 14.2), (b, 14.2)) for z in (-1.2, 0.6)], CREAM)
                    n = np.array((q - y, a - b)) / math.hypot(q - y, a - b)
                    s.hull([(e * u, v, z) for u, v in ((a, y), (b, q), (a + n[0] * 0.9, y + n[1] * 0.9), (b + n[0] * 0.9, q + n[1] * 0.9)) for z in (-1.3, 0.95)], (ROSE, WHITE)[i % 2])
            s.beam((0, 13, -0.4), (0, 12.2, -0.4), 0.3, BRASS)
            lantern(s, 0, 12.0, -0.4, 0.8)
        s.beam((x - 4.6, 12.3, -2.5), (x + 4.6, 12.3, -2.5), 0.35, WOOD)
        s.hang(f"SW_ARCADE_HANGING_{'AB'[k % 2]}", (x, 12.1, -2.3))
    with s.at(yaw=180):
        for k in range(5):
            with s.at((k - 2) * 10, 5, d / 2):
                slot(s, 3.4, 4.4, 2.6, lit=k in (0, 2, 4), plain=k % 2 == 1)
        s.worn(((-15, 3), (16, 11)), (CLAY, EARTH, ROSE), 8)
    for x in (-18, 6, 17):
        dome(s, 5.2, 5.4, WHITE if x != 6 else TURQUOISE, 18.6, 0.8, x, -1, 16)
    return s


def hall():
    """One wing of the Exchange, the same on both sides so it can stand either side of the gate."""
    s = Host()
    block(s, 22, 15, 22, CREAM, deep=4, poles=5, trim=ROSE, seed=14)
    for x in (-5, 5):
        with s.at(x, 5, 10.7):
            slot(s, 3.2, 4.4, 2.4, lit=True)
        for a in (90, 270, 180):
            with s.at(0, 0, 0, a), s.at(x, 5, 10.7):
                slot(s, 3, 4.4, plain=a == 180, lit=a != 180 and x > 0)
    with s.at(0, 0, 11):
        awning_frame(s, 17, 6, 13.6, 3.4)
        s.hang("SW_CARAVAN_EXCHANGE_AWNING", (0, 13.6, 0.15))
    s.lathe([(5.6, 15.4), (5.2, 18)], WHITE, 10, (0, 0, -2))
    for k in range(10):
        with s.at(0, 16.8, -2, 36 * k), s.at(0, 0, 5.15):
            tile(s, 0, 0, 0, 0.7, TURQUOISE if k % 2 else CRIMSON)
    dome(s, 5, 6, SAFFRON, 18, 0.8, 0, -2, 20, 10)
    s.worn(((9.2, 3.4),), (CLAY, EARTH, ROSE), 4)
    return s


def exchange():
    """The Caravan Exchange: a towering tiled gate between two halls, with a brass scale over the arch."""
    s = Host()
    for e in (-1, 1):
        s.hang("SW_EXCHANGE_HALL", (e * 21, 0, -1))
        s.hang("SW_BANNER", (e * 9, 31.4, 12.6))
        s.beam((e * 9, 31.7, 10), (e * 9, 31.7, 13), 0.35, BRASS)
    foot(s, 64.4, 23, z=-0.4)  # one footing under gate and halls, so the land is levelled for all three
    # Gate block with a deep pointed recess
    s.box((0, 19, -3), (22, 38, 15), ROSE)
    for e in (-1, 1):
        s.box((e * 9, 19, 7), (5, 38, 6), ROSE)
        s.box((e * 9, 19, 10.2), (3.2, 34, 0.8), TURQUOISE)
        for q in (-1.75, 1.75):
            s.box((e * 9 + q, 19, 10.3), (0.35, 34.4, 0.9), WHITE)
        for k in range(8):
            tile(s, e * 9, 4.6 + k * 4.2, 10.58, 1.15, WHITE if k % 2 else SAFFRON, 0.4)
            s.box((e * 9, 2.5 + k * 4.2, 10.6), (2.9, 0.3, 0.3), TURQUOISE_DARK)
        s.box((e * 9, 1.0, 10.2), (5.6, 2.0, 1.4), STONES[0])
        curve = [(6.6 * (1 - t ** 1.9), 19 + 9.6 * t) for t in np.linspace(0, 1, 7)]
        for i, ((a, y), (b, q)) in enumerate(zip(curve, curve[1:])):  # the recess comes to a point in three stepped orders
            s.hull([(e * u, v, z) for u, v in ((a, y), (b, q), (a, 32), (b, 32)) for z in (4, 9.7)], ROSE)
            n = np.array((q - y, a - b)) / math.hypot(q - y, a - b)
            s.hull([(e * (u + n[0] * k), v + n[1] * k, z) for u, v in ((a, y), (b, q)) for k in (-0.05, 0.9) for z in (9, 10.2)], (WHITE, TURQUOISE)[i % 2])
            s.hull([(e * (u - n[0] * k), v - n[1] * k, z) for u, v in ((a, y), (b, q)) for k in (-0.1, 0.55) for z in (6.2, 7.2)], WHITE)
    s.box((0, 35, 7), (23, 6.4, 6), ROSE)
    with s.at(0, 34.6, 10.0):
        tile_band(s, 19, 0, 0.2, 9, 4.0)
    s.box((0, 38.6, 3), (24, 0.9, 15), WHITE)
    s.box((0, 39.3, 3), (24.6, 0.5, 15.6), CLAY)
    for k in range(6):
        s.box((-10 + 4 * k, 40.6, 9), (2.6, 2.0, 2.4), ROSE)
        s.box((-10 + 4 * k, 42.3, 9), (1.8, 1.6, 1.7), WHITE, top=0.3)
    s.box((0, 19.6, 4.6), (12.6, 0.7, 0.9), WHITE)
    for k in range(5):
        tile(s, -4.6 + 2.3 * k, 18.3, 4.45, 0.75, (TURQUOISE, SAFFRON)[k % 2])
    with s.at(yaw=180):  # the caravan side: a wide loading arch and a tiled band
        with s.at(0, 0.6, 10.5):
            s.arch(10, 9, 6, 1.6, 1, WHITE, fill=DARK, point=1.8, n=5)
            for x in range(8):
                s.box((-4.35 + 1.24 * x, 4.6, 0.35), (1.16, 9, 0.4), WOOD_LIGHT if x % 2 else WOOD)
            for y in (1.4, 7.4):
                s.box((0, y, 0.65), (9.6, 0.6, 0.3), BRASS)
        for k in range(3):
            with s.at((k - 1) * 6, 22, 10.5):
                slot(s, 2.6, 4, 2.2, lit=k == 1, plain=k != 1)
        tile_band(s, 21.6, 33.6, 10.4, 9, 3.6)
    for k in range(3):
        with s.at(-3.8 + 3.8 * k, 21, 4.4):
            slot(s, 2, 2.4, 1.4, lit=True)
    with s.at(0, 0.6, 4.5):
        doorway(s, k=1.18)
        s.box((0, -0.1, 4), (13.6, 1, 7.4), WHITE)
        s.box((0, 0.42, 4.6), (4.4, 0.16, 6.4), CRIMSON)  # runner
        for e in (-1, 1):
            s.box((e * 1.9, 0.44, 4.6), (0.3, 0.18, 6.4), SAFFRON)
            lantern(s, e * 5.2, 12.6, 1.6, 0.9)
            s.beam((e * 5.2, 12.7, -0.4), (e * 5.2, 12.7, 1.9), 0.34, WOOD)
            potted(s, (e * 5.4, 0.4, 5.4), 1.2, TURQUOISE_DARK)
    for e in (-1, 1):  # slim corner towers
        s.lathe([(4.0, -4), (3.4, 2), (3.0, 2.4), (2.9, 17), (3.2, 17.2), (3.2, 18), (2.8, 18.2), (2.7, 33.4), (3.8, 35), (3.8, 36.6), (2.8, 37), (2.8, 41), (3.5, 41.4), (3.5, 42)],
                (FOOT, WHITE, CREAM, WHITE, TURQUOISE, WHITE, CREAM, WHITE, TURQUOISE, WHITE, WHITE, WHITE, WHITE), 12, (e * 12.6, 0, 6))
        turned(s, [(3.2, 42), (3.45, 43.2), (3.0, 45), (1.7, 47.6), (0.7, 49.6), (0.15, 51)], lambda k, j: TURQUOISE if j % 2 else TURQUOISE_DARK, 12, (e * 12.6, 0, 6))
        finial(s, (e * 12.6, 50.6, 6), 0.8)
        for a in range(0, 360, 90):
            with s.at(e * 12.6, 37.6, 6, a), s.at(0, 0, 2.55):
                s.arch(1.3, 1.6, 0.9, 0.35, 0.4, WHITE, fill=DARK, point=1.8, n=2)
    s.beam((0, 29, 8.4), (0, 24.9, 8.4), 0.35, BRASS)
    return s.hang("SW_CARAVAN_EXCHANGE_SCALE", (0, 24.9, 8.4))


def scale():
    """Brass balance, hung by its middle."""
    s = Work()
    s.lathe([(0.2, -1.5), (0.9, -0.9), (0.5, -0.4), (0.2, 0.3)], BRASS, 8)
    for e in (-1, 1):
        tube(s, [(0, -0.4, 0), (e * 2, -0.2, 0), (e * 3.6, -0.5, 0), (e * 4.5, -0.3, 0)], [0.45, 0.36, 0.3, 0.2], BRASS, 6)
        for k in range(3):
            a = k * 2.094 + 0.4
            s.beam((e * 4.2, -0.5, 0), (e * 4.2 + math.cos(a) * 1.7, -4.4, math.sin(a) * 1.7), 0.14, WOOD)
        s.lathe([(0.5, -5.6), (1.4, -5.1), (1.95, -4.4), (1.95, -4.2), (1.7, -4.2), (1.2, -4.8)], BRASS, 12, (e * 4.2, 0, 0))
        for k in range(4 if e < 0 else 3):
            s.rock((e * 4.2 + math.cos(k * 1.7) * 0.7, -4.2, math.sin(k * 1.7) * 0.7), (1.1, 1.1, 1.1), SAFFRON if e < 0 else TURQUOISE, k, 9)
    return s


def banner():
    """Narrow cloth on a cross-bar, cut in a swallow tail."""
    s = Work()
    s.beam((-1.6, 0, 0), (1.6, 0, 0), 0.28, BRASS, 6)

    def pick(i, j):
        return SAFFRON if i in (0, 5) or j == 0 else WHITE if abs(i - 2.5) + abs(j - 3.5) < 2.2 else CRIMSON
    drape(s, (-1.35, -0.1, 0), (1.35, -0.1, 0), (1.35, -10, 0), (-1.35, -10, 0), pick, 6, 9, 0.2, 0.22, (0, 0, 1), 0.16)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((1.35, -9.8), (0.05, -9.8), (1.3, -12.2)) for z in (-0.02, 0.2)], CRIMSON)
        s.rock((e * 1.6, 0, 0), (0.55, 0.55, 0.55), BRASS, 3, 8)
    return s


def spiral():
    """The Spiral Well. A ramp climbs four turns; the well runs down its middle."""
    s = Host()
    s.lathe([(26.6, -4), (25.9, 0), (24.9, 0.9)], FOOT, 24)
    course(s, 20, 25.2, 0.2, 1.4, 34, (CREAM, SHADE, WHITE), 3)
    s.lathe([(23.8, 1.4), (23.6, 3)], CREAM, 24)
    turns, per, height = 4, 20, 70

    def edge(y):
        return 20.5 - 13.0 * (y / height) ** 0.85
    core = [(edge(y) - 3.6, y) for y in (0, 12, 26, 40, 54, 66, height)]
    s.lathe([(core[0][0], 2)] + core[1:] + [(edge(height) - 0.4, height + 0.2), (edge(height) - 0.4, height + 1.2), (edge(height) - 0.9, height + 1.3), (edge(height) - 0.9, height + 2)], [ROSE, CREAM] * 3 + [WHITE] * 4, 20)
    n = turns * per
    for k in range(n):
        y0, y1 = 3 + (height - 3) * k / n, 3 + (height - 3) * (k + 1) / n
        a0, a1 = 2 * math.pi * k / per + math.pi / 2 + 0.6, 2 * math.pi * (k + 1) / per + math.pi / 2 + 0.6
        pts = []
        for a, y in ((a0, y0), (a1, y1)):
            r, inner = edge(y), edge(y) - 5
            low = max(1.5, y - 5.5)
            pts += [(q * math.cos(a), h, q * math.sin(a)) for q in (r, inner) for h in (y, low)]
        s.hull(pts, (CREAM, ROSE)[k // per % 2])
        s.hull([(q * math.cos(a), h + y, q * math.sin(a)) for a, y in ((a0, y0), (a1, y1)) for q in (edge(y) + 0.35, edge(y) - 0.7) for h in (-0.8, 1.3 + 0.35 * (k % 2))], WHITE)
        s.hull([(q * math.cos(a), h + y, q * math.sin(a)) for a, y in ((a0, y0), (a1, y1)) for q in (edge(y) + 0.22, edge(y) - 0.7) for h in (-5.3, -4.7)], CLAY)
        mid, y = (a0 + a1) / 2, (y0 + y1) / 2
        with s.at(edge(y) * math.cos(mid), y, edge(y) * math.sin(mid), 90 - math.degrees(mid)):
            if k % 5 == 2 and k > 4:  # deep windows look out from under the ramp
                with s.at(0, -4.0, -0.3):
                    slot(s, 1.7, 1.4, 1.1, plain=True, lit=k % 2 == 0)
            elif y > 5:
                tile(s, 0, -2.6, -0.04, 0.72, TURQUOISE if k % 2 else SAFFRON, 0.26)
    # Door at the foot
    with s.at(0, 3, 16.6):
        s.hull(shell(11, 13, 8, 0, 0.97, 0.8), ROSE)
        s.box((0, 13.4, 0), (12, 0.7, 9), WHITE)
        s.box((0, 14.0, 0), (11.4, 0.6, 8.4), CLAY)
        for x in (-4.6, 0, 4.6):
            s.box((x, 15.0, 3.2), (1.8, 1.7, 1.5), WHITE, top=0.4)
        with s.at(0, 0, 4):
            tile_band(s, 10.4, 11.9, -0.1, 7, 1.2)
            doorway(s, k=1.04)
            for e in (-1, 1):
                lantern(s, e * 4.7, 9.2, 1.4, 0.75)
                s.beam((e * 4.7, 9.3, -0.4), (e * 4.7, 9.3, 1.7), 0.3, WOOD)
        s.box((0, -1.2, 7.4), (12, 1.6, 4), CREAM)
        s.box((0, -2.2, 10.4), (14, 1.8, 4), CREAM)
        for e in (-1, 1):
            potted(s, (e * 5.2, -0.5, 7.4), 1.0)
    # Lantern over the well head
    s.lathe([(6.4, 72), (6.4, 72.5), (6.0, 73)], (TURQUOISE, WHITE), 16)
    for k in range(6):
        a = 2 * math.pi * k / 6
        c, q = math.cos(a), math.sin(a)
        s.beam((5.4 * c, 72, 5.4 * q), (5.0 * c, 84, 5.0 * q), 0.9, WHITE, 6)
        s.lathe([(0.95, 72.8), (0.8, 74)], TURQUOISE, 6, (5.35 * c, 0, 5.35 * q))
        s.lathe([(0.6, 81), (1.0, 82), (1.0, 82.8)], TURQUOISE, 6, (5.08 * c, 0, 5.08 * q))
        b = 2 * math.pi * (k + 1) / 6
        s.beam((5.3 * c, 75, 5.3 * q), (5.3 * math.cos(b), 75, 5.3 * math.sin(b)), 0.35, WOOD)
    s.lathe([(1.4, 72.8), (3.2, 73.6), (3.4, 74.4), (2.8, 74.6)], BRASS, 12)
    s.hang("SW_SPIRAL_WELL_BEACON_GLOW", (0, 74.4, 0)).hang("SW_SPIRAL_WELL_VALANCE", (0, 83.6, 0)).hang("SW_DOVES", (0, 77, 0))
    turned(s, [(8.4, 83.2), (8.3, 84), (7.2, 86), (5.8, 88.6), (4.0, 91.4), (2.4, 94), (1.2, 96.6), (0.5, 99)], lambda k, j: SAFFRON if j % 2 else SAFFRON_DARK, 16)
    for k in range(8):
        a = 2 * math.pi * k / 8
        for (p, y), (q, z) in zip(((8.45, 84), (5.95, 88.6), (2.5, 94)), ((5.95, 88.6), (2.5, 94), (0.6, 99))):
            s.beam((p * math.cos(a), y, p * math.sin(a)), (q * math.cos(a), z, q * math.sin(a)), 0.32, WHITE)
    finial(s, (0, 98.4, 0), 1.35)
    for e in (45, 135, 225, 315):  # basins the well feeds
        a = math.radians(e)
        s.hang("SW_BASIN", (21.5 * math.cos(a), 2.6, 21.5 * math.sin(a)), 90 - e)
    return s


def basin():
    """Tiled basin under a brass spout; its back is towards -Z."""
    s = Host()
    s.lathe([(3.3, 0), (3.6, 0.5), (3.4, 0.8), (3.5, 1.9), (3.8, 2.0), (3.8, 2.5), (3.0, 2.5), (2.9, 1.5)], (WHITE, WHITE, TURQUOISE, WHITE, WHITE, WHITE, TURQUOISE_DARK), 14)
    for k in range(7):
        with s.at(yaw=k * 360 / 7 + 12.9), s.at(0, 1.35, 3.38):
            tile(s, 0, 0, 0, 0.5, SAFFRON if k % 2 else WHITE, 0.16)
    s.box((0, 3, -3.2), (2.6, 6, 1.4), CREAM, top=0.85)
    s.box((0, 6.1, -3.2), (2.8, 0.6, 1.8), WHITE)
    tile(s, 0, 4.9, -2.58, 0.6, TURQUOISE)
    tube(s, [(0, 4.0, -2.8), (0, 4.1, -2.1), (0, 3.75, -1.6)], [0.28, 0.25, 0.3], BRASS, 7)
    return s.hang("SW_BASIN_WATER", (0, 2.0, 0)).hang("SW_BASIN_SPOUT", (0, 3.75, -1.6))


def pool(r, sides=14, seed=0, dome_=0.0):
    """Water surface in slightly tilted facets, three close tones; closed below."""
    s, g = Work(), np.random.default_rng(seed)
    rows = [(r, -0.35), (r, 0.0), (r * 0.66, 0.07), (r * 0.33, 0.02), (0.05, 0.08 + dome_)]
    return turned(s, rows, lambda k, j: WATERS[g.integers(3)], sides)


def spout(drop, r=0.26, out=0.8):
    """Thin stream leaving the origin towards +Z, with a ring of splash."""
    s = Work()
    tube(s, [(0, 0.05, -0.15), (0, -0.1, out * 0.5), (0, -drop * 0.4, out * 0.85), (0, -drop, out)], [r, r * 0.95, r * 0.8, r * 1.25], [WATERS[k % 3] for k in range(3 * 6 + 2)], 6)
    for k in range(5):
        a = k * 1.26
        s.rock((math.cos(a) * r * 1.9, -drop + 0.05, out + math.sin(a) * r * 1.9), (0.42, 0.34, 0.42), 0x8FBEBB, k, 8)
    return s


def doves():
    """Seven doves on a wide ring round the tower. Spin carries the ring from +X towards -Z, so they face that way."""
    s = Work()
    for k in range(7):
        a, r, y = 360 * k / 7 + 9 * (k % 3), 25 + 3.5 * (k % 3), (0, 5, -4, 2, 8, -2, 4)[k]
        with s.at(*turn((r, y, 0), a), a):  # nose along -Z of this frame
            c = (WHITE, SHADE)[k % 2]
            s.hull([(0, 0.05, -1.5), (0.38, 0, -0.3), (-0.38, 0, -0.3), (0, 0.4, -0.3), (0, -0.35, -0.2), (0, 0.05, 1.0)], c)
            s.hull([(0, 0.1, 0.7), (0.55, 0.05, 1.9), (-0.55, 0.05, 1.9), (0, -0.05, 0.8)], SHADE)
            up = (0.9, 0.35, 1.3)[k % 3]
            for e in (-1, 1):
                s.hull([(0.2 * e, 0.2, -0.6), (0.2 * e, 0.12, 0.5), (1.5 * e, 0.2 + up * 0.7, -0.6), (1.4 * e, 0.12 + up * 0.7, 0.3), (0.8 * e, 0.4 + up * 0.35, -0.2)], c)
                s.hull([(1.45 * e, 0.2 + up * 0.7, -0.6), (1.35 * e, 0.12 + up * 0.7, 0.3), (2.9 * e, 0.1 + up, 0.35), (1.5 * e, 0.3 + up * 0.7, -0.2)], SHADE)
    return s


# ---------------------------------------------------------------- street furniture
def well():
    s = Host()
    s.lathe([(5.4, -3), (5.3, 0.3), (4.4, 0.4)], EARTH, 14)
    course(s, 3.3, 5.0, 0.1, 1.0, 12, STONES, 1)
    course(s, 3.3, 4.75, 1.1, 1.0, 12, (CREAM, SHADE, WHITE, STONES[2]), 2, turnby=0.5)
    course(s, 3.3, 4.55, 2.1, 1.1, 14, (CREAM, SHADE, STONES[2]), 3, wild=0.15)
    course(s, 3.2, 4.95, 3.2, 0.9, 16, (TURQUOISE, WHITE, TURQUOISE_DARK, WHITE), 4, wild=0.06)
    s.lathe([(3.5, -2), (3.5, 2.2)], DARK, 14)
    for e in (-1, 1):
        s.box((e * 4, 7, 0), (1.3, 13, 1.5), CREAM, top=0.8)
        s.box((e * 4, 4.6, 0), (1.9, 1.0, 2.1), CLAY, top=0.85)
        s.box((e * 3.95, 9.4, 0), (1.55, 0.4, 1.75), CLAY)
        for z in (-4, 4):  # frame that carries the cloth
            s.beam((e * 3.9, 12.4, 0), (e * 6, 13.7, z), 0.4, WOOD)
        s.beam((e * 6, 13.75, -4.4), (e * 6, 13.75, 4.4), 0.34, WOOD_LIGHT)
        s.beam((e * 4.0, 13.2, 0), (0, 16.2, 0), 0.4, WOOD)
    s.beam((-5, 12, 0), (5, 12, 0), 0.7, WOOD, 6)
    s.beam((-4.4, 6.4, 0), (5.6, 6.4, 0), 0.6, WOOD, 6)  # windlass and its crank
    s.beam((-1.6, 6.4, 0), (1.2, 6.4, 0), 1.3, ROPE, 8)
    for x in (-1.7, 1.3):
        s.beam((x - 0.12, 6.4, 0), (x + 0.12, 6.4, 0), 1.9, WOOD_LIGHT, 8)
    tube(s, [(5.4, 6.4, 0), (5.6, 5.2, 0.5), (6.6, 5.1, 0.55)], [0.18, 0.18, 0.2], WOOD_LIGHT, 5)
    s.beam((-0.3, 6.9, 0.3), (-0.55, 11.6, 0.3), 0.14, ROPE)
    s.hang("SW_WELL_WATER", (0, 2.6, 0)).hang("SW_WELL_PULLEY", (0, 11.1, 0), 90).hang("SW_WELL_BUCKET", (0.55, 11.1, 0.0)).hang("SW_WELL_CLOTH", (0, 14, 0))
    s.box((0, 11.7, 0), (1.5, 0.5, 1.2), WOOD)
    jar(s, (-4.6, 0, 3.9), 2.6, CLAY)
    jar(s, (-6.4, 0, 2.1), 1.9, TURQUOISE)
    s.lathe([(0.8, 0), (1.1, 1.6), (1.15, 1.6), (0.95, 1.5), (0.7, 0.4)], (WOOD_LIGHT, WOOD, WOOD, DARK), 9, (4.4, 0, 4.2))
    return s


def well_cloth():
    """Four slopes from a middle ridge pole, with a scalloped edge."""
    s = Work()
    for e, c in ((-1, (SAFFRON, SAFFRON_DARK)), (1, (SAFFRON_DARK, SAFFRON))):
        drape(s, (-e * 6.1, 0, 0), (e * 0, 2.5, 0), (0, 0.1, e * 4.5), (-e * 6.1, 0, e * 4.5), c, 5, 4, 0.35, 0.05)
        drape(s, (0, 2.5, 0), (e * 6.1, 0, 0), (e * 6.1, 0, e * 4.5), (0, 0.1, e * 4.5), c, 5, 4, 0.35, 0.05)
        for k in range(8):
            x = -6.1 + 12.2 * (k + 0.5) / 8
            s.hull([(x + p, 0.25 - q, e * 4.45 + z) for p, q in ((-0.74, 0), (0.74, 0), (-0.5, 0.9), (0, 1.3), (0.5, 0.9)) for z in (-0.1, 0.1)], WHITE if k % 2 else SAFFRON)
    return s


def pulley():
    """Grooved wheel, axle along Z."""
    s = Work()
    s.ring((0, 0, 0), 0.62, 0.3, WOOD_LIGHT, 12, "z", wide=0.24)
    for z in (-0.2, 0.2):
        s.ring((0, 0, z), 0.76, 0.18, WOOD, 12, "z", wide=0.14)
    for k in range(3):
        a = k * math.pi / 3
        s.beam((0.6 * math.cos(a), 0.6 * math.sin(a), 0), (-0.6 * math.cos(a), -0.6 * math.sin(a), 0), 0.16, WOOD)
    return s.beam((0, 0, -0.5), (0, 0, 0.5), 0.26, BRASS, 6)


def bucket():
    """Rope and pail, hung from the pulley's rim."""
    s = Work()
    s.beam((0, 0.1, 0), (0, -3.1, 0), 0.15, ROPE)
    tube(s, [(math.cos(a) * 0.95, -4.2 + math.sin(a) * 1.1, 0) for a in np.linspace(0, math.pi, 7)], [0.09] * 7, BRASS, 4)
    s.lathe([(0.7, -6.0), (0.83, -5.4), (0.86, -5.4), (0.86, -5.15), (0.84, -5.15), (0.98, -4.4), (1.02, -4.4), (1.02, -4.1), (0.84, -4.1), (0.78, -4.6)],
            (WOOD_LIGHT, BRASS, BRASS, BRASS, WOOD_LIGHT, BRASS, BRASS, BRASS, WATER), 10)
    return s


STALL_POLES = ((-7, 11.6, -4), (7, 12.6, -4), (6.6, 9.4, 5), (-6.6, 10, 5))


def stall_cloth(colors, hem):
    a, b, c, d = ((x * 1.03, y - 12, z + 4 + 0.2 * (z > 0)) for x, y, z in STALL_POLES)
    s = drape(Work(), a, b, c, d, colors, 9, 5, 1.0, 0.08, hem=hem, scallop=1.1)
    for x, z, w in ((-2.6, 3.4, 1.7), (3.1, 5.4, 1.4)):  # patches
        u, v = x / 14 + 0.5, z / 9
        y = (a[1] * (1 - u) + b[1] * u) * (1 - v) + (d[1] * (1 - u) + c[1] * u) * v - 1.0 * math.sin(math.pi * u) * math.sin(math.pi * v)
        s.box((x, y - 0.0, z), (w, 0.36, w * 0.9), CLAY, yaw=14, pitch=13)
    return s


def shade_frame():
    """Poles, stays and ropes for three market sails strung high."""
    s = Host()
    for x, y, z in SHADE_POLES:
        s.beam((x, -1.5, z), (x * 1.02, y + 0.6, z * 1.03), 0.75, WOOD, 7)
        s.lathe([(1.0, -0.6), (0.85, 0.7), (0.5, 1.0)], (CLAY, STONES[0]), 7, (x, 0, z))
        for q in (0.5, 0.96):
            wrap(s, x * (1 + 0.02 * q), y * q, z * (1 + 0.03 * q), 0.6)
        s.lathe([(0.3, 0), (0.7, 0.6), (0.3, 1.1), (0.08, 1.9)], BRASS, 7, (x * 1.02, y + 0.5, z * 1.03))
        out = np.array((x * 0.16, 0, z * 0.42))
        if x:
            s.beam((x * 1.02, y - 0.6, z * 1.03), (x + out[0], -0.4, z + out[2]), 0.16, ROPE)
            s.beam((x + out[0], -0.9, z + out[2]), (x + out[0] * 1.1, 0.9, z + out[2] * 1.1), 0.35, WOOD_LIGHT)
    s.beam((0, 13.6, -8.1), (0, 16.5, 8.1), 0.22, ROPE)
    for z, y in ((-3, 14.3), (3.4, 15.4)):
        lantern(s, 0, y - 0.8, z, 0.75, 0.9)
    return s.hang("SW_SHADE_CLOTH_A", (-6, 15.5, 0)).hang("SW_SHADE_CLOTH_B", (6, 15.5, 0))


SHADE_POLES = ((-12, 17, -7), (0, 14, -8), (12, 17, -7), (-12, 14, 7), (0, 17, 8), (12, 14, 7))


def shade_cloth(k, colors, hem):
    P = [(x - (6 if k else -6), y - 15.5, z) for x, y, z in SHADE_POLES]
    a, b, c, d = (P[1], P[2], P[5], P[4]) if k else (P[0], P[1], P[4], P[3])
    s = drape(Work(), a, b, c, d, colors, 6, 5, 1.7, 0.06, hem=hem)
    for p, q in ((a, b), (d, c)):  # tassels
        for t in (0.3, 0.7):
            m = np.array(p) * (1 - t) + np.array(q) * t
            s.lathe([(0.05, -1.5), (0.26, -1.4), (0.14, -0.6), (0.2, -0.35), (0.06, 0.1)], hem, 5, tuple(m))
    return s


def bunting():
    """Posts for the pennants across a road, 17 studs up in the middle, each with a banner."""
    s, span = Host(), 54
    for e in (-1, 1):
        x = e * span / 2
        s.beam((x, -1.5, 0), (x, 22, 0), 0.95, WOOD, 8)
        with s.at(x):
            course(s, 0, 1.9, -0.4, 1.1, 6, STONES, 3)
            course(s, 0, 1.4, 0.7, 0.8, 6, STONES, 4, turnby=0.5)
        for y, c in ((8, SAFFRON), (8.7, CRIMSON), (9.4, SAFFRON), (21.4, ROPE)):
            s.lathe([(0.66, 0), (0.66, 0.55)], c, 8, (x, y, 0))
        finial(s, (x, 21.9, 0), 0.8)
        s.beam((x, 18.6, 0), (x - e * 0.2, 18.6, 2.6), 0.4, WOOD_LIGHT)
        s.beam((x, 16.6, 0), (x - e * 0.1, 18.5, 1.8), 0.3, WOOD_LIGHT)
        s.hang("SW_BANNER", (x - e * 0.2, 18.2, 2.3))
    return s.hang("SW_BUNTING_FLAGS", (0, 21.6, 0))


def flags():
    """The rope and its pennants, hung from its two ends."""
    s, span = Work(), 54
    pts = [(x, -4.6 + 4.6 * (x / (span / 2)) ** 2, 0) for x in [span * (k / 20 - 0.5) for k in range(21)]]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        s.beam(a, b, 0.2, ROPE)
        m, c = [(p + q) / 2 for p, q in zip(a, b)], (SAFFRON, WHITE, CRIMSON, TURQUOISE)[k % 4]
        curl = 0.45 * math.sin(k * 1.9)
        s.hull([(m[0] + x, m[1] + y, z) for x, y in ((-1.05, 0), (1.05, 0)) for z in (-0.1, 0.1)] + [(m[0] + x, m[1] - 1.7, curl * 0.4 + z) for x in (-0.55, 0.55) for z in (-0.08, 0.08)], c)
        s.hull([(m[0] + x, m[1] - 1.65, curl * 0.4 + z) for x in (-0.55, 0.55) for z in (-0.08, 0.08)] + [(m[0], m[1] - 3.4, curl + z) for z in (-0.06, 0.06)], c)
    return s


def pots():
    s = Host()
    for x, z, h, c, lid in ((0, 0, 4.4, CLAY, None), (3.3, 1.2, 3.3, TURQUOISE, WOOD_LIGHT), (-1.7, 3.1, 2.2, CREAM, None)):
        jar(s, (x, -0.15, z), h, c, WHITE if c != CREAM else CRIMSON, 12, h > 2.2, lid)
    sack(s, (2.6, -0.1, -2.6), 2.1, STRAW, 40)
    return s


def lamp():
    s = Host()
    s.box((0, 0.2, 0), (3.2, 1.4, 3.2), STONES[0], top=0.85).box((0, 1.4, 0), (2.0, 1.2, 2.0), CREAM, top=0.85)
    s.hull([(x * w, y, z * w) for y, w in ((1.8, 0.55), (14.6, 0.36)) for x in (-1, 1) for z in (-1, 1)], WOOD)
    for y in (3.0, 11.4):
        s.box((0, y + 0.3, 0), (1.5, 0.7, 1.5), BRASS)
    s.hull([(x, y, z) for x, y, z in ((-0.4, 14.4, -0.4), (-0.4, 14.4, 0.4), (0.4, 14.4, 0.4), (0.4, 14.4, -0.4), (-1.4, 17.4, 0))], CRIMSON)
    tube(s, [(0, 12, 0), (1.2, 13.4, 0), (2.2, 15.0, 0), (3.5, 14.5, 0)], [0.3, 0.26, 0.22, 0.14], WOOD_LIGHT, 4)
    lantern(s, 3.2, 14.2, 0, 1.15, 0.5)
    return s


def wheel():
    """Eight-spoked, axle along Z at the origin."""
    s = Work()
    s.ring((0, 0, 0), 2.62, 0.55, WOOD_LIGHT, 16, "z", wide=0.6)
    s.ring((0, 0, 0), 2.96, 0.16, 0x54453C, 16, "z", wide=0.66)
    for k in range(8):
        a = math.pi * k / 4 + 0.2
        s.beam((0.4 * math.cos(a), 0.4 * math.sin(a), 0), (2.5 * math.cos(a), 2.5 * math.sin(a), 0), 0.34, WOOD)
    s.beam((0, 0, -0.55), (0, 0, 0.55), 1.15, WOOD, 8)
    return s.beam((0, 0, -0.75), (0, 0, 0.75), 0.5, BRASS, 8)


def wagon():
    """Two-wheeled caravan cart with an open bed; its load stands in slots."""
    s = Host()
    for k in range(6):
        s.box((-4.55 + 1.82 * k, 3.6 + 0.04 * (k % 2), 0), (1.72, 0.45, 6), WOOD_LIGHT if k % 2 else WOOD)
    for z in (-2, 2):
        s.box((0, 3.1, z), (11.4, 0.6, 0.6), WOOD)
    for e in (-1, 1):
        for x in (-5, -1.7, 1.7, 5):
            s.box((x, 4.9, e * 2.95), (0.45, 2.6, 0.45), WOOD)
        for y in (4.5, 5.6):
            s.box((0, y, e * 2.95), (11.2, 0.62, 0.26), WOOD_LIGHT)
        s.hang("SW_WAGON_WHEEL", (-0.6, 2.95, e * 3.85))
        tube(s, [(4.6, 3.2, e * 1.9), (8.6, 2.5, e * 1.8), (13, 0.25, e * 1.4)], [0.34, 0.3, 0.24], WOOD, 6)
    s.beam((11.8, 0.7, -2), (11.8, 0.7, 2), 0.36, WOOD_LIGHT, 6)
    s.beam((-0.6, 2.95, -4.6), (-0.6, 2.95, 4.6), 0.5, WOOD, 6)
    lantern(s, 5.9, 4.6, 0, 0.55)
    jar(s, (-6.6, 3.0, 1.2), 1.8, CLAY, WHITE, 10)
    s.box((-6.6, 2.9, 0.6), (2.0, 0.3, 4.4), WOOD)
    return s


def rug_rail():
    s = Host()
    for e in (-1, 1):
        s.beam((e * 7, -1, 0), (e * 7.1, 9.9, 0), 0.7, WOOD, 7)
        s.beam((e * 7, 5.4, 0), (e * 7, 0, 2.6), 0.4, WOOD)
        s.beam((e * 7, 5.4, 0), (e * 7, 0, -2.6), 0.4, WOOD)
        wrap(s, e * 7.08, 9.0, 0, 0.56)
        finial(s, (e * 7.1, 9.8, 0), 0.55, False)
    s.beam((-7.8, 9.4, 0), (7.8, 9.4, 0), 0.5, WOOD_LIGHT, 7)
    for k, (z, c) in enumerate(((1.9, CRIMSON), (2.9, TURQUOISE_DARK), (2.4, SAFFRON))):  # rolls on the ground
        s.beam((-3.4, 0.45 + 0.8 * (k == 2), z), (1.4, 0.45 + 0.8 * (k == 2), z + 0.2), 0.95, c, 8)
    return s.hang("SW_RUGS_CLOTH", (0, 9.4, 0))


def rugs():
    s = Work()
    for x, w, c, d, m, h in ((-4.2, 4.6, CRIMSON, SAFFRON, BLUE, 7), (0.6, 4, BLUE, WHITE, SAFFRON, 6), (4.8, 3.4, SAFFRON, CRIMSON, TURQUOISE, 7.4)):
        rug(s, w, h, c, d, m, 0.32, x, 0.3)
        s.box((x, 0.38, 0), (w, 0.2, 0.9), d)
        s.box((x, -0.9, -0.42), (w, 2.6, 0.2), c)
    return s


def washing():
    """Line of cloths on a roof."""
    s = Work()
    pts = [(-5, 0, 0), (-1.8, -0.5, 0), (1.8, -0.5, 0), (5, 0, 0)]
    for a, b in zip(pts, pts[1:]):
        s.beam(a, b, 0.14, ROPE)
    for x, w, h, c, y in ((-3.3, 2, 3.2, WHITE, -0.2), (-0.7, 2.4, 2.6, TURQUOISE, -0.45), (2.2, 2.0, 3.4, CRIMSON, -0.4)):
        drape(s, (x - w / 2, y, 0.05), (x + w / 2, y, 0.05), (x + w / 2, y - h, 0.05), (x - w / 2, y - h, 0.05), (c, mixed(c)), 4, 3, 0.2, 0.2, (0, 0, 1), 0.14)
    return s


def mixed(c):
    return sum(round((c >> k & 255) * 0.88) << k for k in (0, 8, 16))


def chimney():
    """Clay smoke pot on a plastered stub."""
    s = Work()
    s.box((0, 1.1, 0), (2.4, 2.6, 2.4), CREAM, top=0.88)
    s.box((0, 2.5, 0), (2.7, 0.5, 2.7), CLAY)
    return s.lathe([(0.7, 2.7), (0.95, 3.3), (0.85, 4.4), (0.6, 5.0), (0.78, 5.2), (0.78, 5.45), (0.55, 5.45), (0.5, 4.7)], (CLAY, CLAY, CLAY, EARTH, EARTH, EARTH, DARK), 10)


def louvres():
    """Cloth strips in one side of the wind tower's three shafts, hung from the top; origin on the tower's axis."""
    s = Work()
    for x in (-2.4, 0, 2.4):
        drape(s, (x - 0.8, 39.0, 4.42), (x + 0.8, 39.0, 4.42), (x + 0.8, 30.4, 4.6), (x - 0.8, 30.4, 4.6), (SAFFRON, SAFFRON_DARK, SAFFRON), 3, 5, 0.12, 0.16, (0, 0, 1), 0.14)
    return s


def vane():
    """Brass wind arrow with a cloth tail."""
    s = Work()
    s.beam((0, -0.3, 0), (0, 4.6, 0), 0.26, BRASS, 6)
    s.lathe([(0.2, 0), (0.5, 0.35), (0.2, 0.7)], BRASS, 7, (0, 4.4, 0))
    s.beam((-3.0, 3.4, 0), (2.8, 3.4, 0), 0.2, BRASS, 6)
    s.hull([(2.6, 2.7, 0), (2.6, 4.1, 0), (4.4, 3.4, 0), (2.8, 3.4, 0.2), (2.8, 3.4, -0.2)], BRASS)
    return drape(s, (-1.0, 4.0, 0), (-1.0, 2.8, 0), (-4.6, 3.1, 0), (-4.6, 3.9, 0), (CRIMSON, SAFFRON, CRIMSON), 3, 6, 0.1, 0.3, (0, 0, 1), 0.14)


def aloe():
    s = Work()
    for k in range(11):
        a, low = k * 2.4, k % 3
        c = np.array((math.cos(a), 0, math.sin(a)))
        q, w, h = np.array((-c[2], 0, c[0])), 0.24, (2.3, 1.6, 1.0)[low]
        root, mid, tip = c * 0.12, c * (0.45 + 0.35 * low) + (0, h * 0.62, 0), c * (0.75 + 0.75 * low) + (0, h, 0)
        s.solid([root - q * w, root + q * w, root + c * 0.3, mid - q * w, mid + q * w, mid - c * 0.12 + (0, 0.1, 0), tip],
                [(0, 1, 2), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)], (LEAF2, LEAF, LEAF3)[low])
    return s


def vine():
    """Flowering creeper spilling over a parapet: leaf masses, blossom, trailing strands."""
    s, r = Work(), np.random.default_rng(12)
    for k, (x, y, z, w) in enumerate(((0, 1.3, -0.4, 3.4), (2.2, 1.0, -0.2, 2.8), (-2.0, 0.9, -0.2, 2.6), (0.9, -0.4, 0.5, 2.6), (-1.0, -0.9, 0.5, 2.4), (2.6, -1.0, 0.5, 2.0), (0.4, -2.6, 0.5, 1.9), (-1.6, -2.8, 0.5, 1.5), (2.4, -2.9, 0.4, 1.3), (0.7, -4.4, 0.4, 1.3), (-1.2, -4.6, 0.4, 0.9))):
        s.rock((x, y, z), (w, w * 0.95, w * 0.6), (LEAF2, LEAF, 0x64823F)[k % 3], 30 + k, 13)
    for k in range(20):
        x, y = r.uniform(-2.8, 3.2), 2.2 - 6.4 * r.uniform() ** 1.4
        s.rock((x * (1 if y > -2 else 0.55), y, 0.95 if y < 0.6 else 0.6), (0.85, 0.75, 0.7), (0xA8475F, 0xBC5F6E, 0x99412F)[k % 3], 60 + k, 7)
    return s


def beacon():
    """The light at the well head: nested tongues in a brass dish."""
    s = Work()
    for k in range(7):
        a = k * 0.9
        flame(s, (math.cos(a) * 1.5, 0, math.sin(a) * 1.5), 3.2 + 0.7 * (k % 3), 0.8, FIRE[k % 2], (0.12, 0.12))
    flame(s, (0, 0.2, 0), 6.4, 1.3, FIRE[1], (0.08, 0.06), 7)
    flame(s, (0.5, 0.3, 0.9), 4.6, 0.8, FIRE[2], (0.08, 0.1))
    return s


def valance():
    """Pennants and ribbons round the lantern's eave."""
    s = Work()
    for k in range(16):
        a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        p, q, m = (np.array((math.cos(t) * 8.35, 0, math.sin(t) * 8.35)) for t in (a, b, (a + b) / 2))
        out = m / 8.35
        s.hull([e + out * o + (0, y, 0) for e, y in ((p * 0.95 + q * 0.05, 0), (q * 0.95 + p * 0.05, 0), (p * 0.7 + q * 0.3, -1.3), (q * 0.7 + p * 0.3, -1.3), (m, -2.0)) for o in (-0.1, 0.1)], (CRIMSON, WHITE)[k % 2])
        if k % 4 == 0:
            side = np.cross(out, (0, 1, 0))
            drape(s, m * 1.01 - side * 0.5, m * 1.01 + side * 0.5, m * 1.06 + side * 0.35 - (0, 9, 0), m * 1.06 - side * 0.35 - (0, 9, 0), (SAFFRON, CRIMSON), 2, 7, 0.1, 0.7, tuple(out), 0.14)
    return s


# ---------------------------------------------------------------- shops, in pieces
SIZES = {"SMALL": (1.4, 1.4, 1.4), "TALL": (1.4, 3.2, 1.4), "LONG": (5, 1.2, 1.4), "WIDE": (3, 2, 2), "HERO": (3, 4, 3)}
# What each trade sells: back fitting, slots on the counter, slots on the back, goods on pedestals, colour of cloth.
SHOPS = {
    "WEAPONS": ("RACK", ("LONG:BLADE", "SMALL:BOX"), ("LONG:BLADE", "LONG:HAMMER", "LONG:BLADE"), "BUST", "RED"),
    "ARMOUR": ("SHELF", ("SMALL:BOX", "WIDE:BALE", "SMALL:BOX"), ("WIDE:BALE", "WIDE:BALE"), "BUST", "RED"),
    "POTIONS": ("SHELF", ("SMALL:FRUIT", "TALL:BOTTLE", "TALL:BOTTLE", "SMALL:FRUIT"), ("TALL:BOTTLE",) * 4, None, "TEAL"),
    "FOOD": ("HOOKS", ("WIDE:BALE", "SMALL:FRUIT", "SMALL:FRUIT"), ("TALL:BOTTLE",) * 4, None, "GOLD"),
    "CLOTH": ("SHELF", ("WIDE:ROLL", "WIDE:ROLL"), ("WIDE:ROLL", "WIDE:ROLL"), None, "TEAL"),
    "CURIOS": ("SHELF", ("SMALL:RING", "SMALL:RING", "SMALL:BOX"), ("SMALL:BOX", "SMALL:RING", "SMALL:BOX", "SMALL:RING"), "URN", "GOLD"),
    "TOOLS": ("RACK", ("SMALL:BOX", "LONG:HAMMER"), ("LONG:HAMMER",) * 3, None, "GOLD"),
    "HIDES": ("HOOKS", ("WIDE:BALE", "WIDE:BALE"), ("TALL:BOTTLE",) * 4, None, "RED"),
    "SPICE": ("SHELF", ("SMALL:FRUIT",) * 4, ("SMALL:FRUIT", "TALL:BOTTLE", "SMALL:FRUIT", "TALL:BOTTLE"), None, "GOLD"),
}


def stand_ins():
    """Plain shapes that hold a slot until real items exist."""
    out = {k: Work() for k in ("BOX", "FRUIT", "RING", "BOTTLE", "BLADE", "HAMMER", "ROLL", "BALE", "BUST", "URN")}
    a, b, c = 0x9A8870, 0x7C6C5A, 0xB3A184
    out["BOX"].box((0, 0.5, 0), (1.1, 1.0, 1.1), a).box((0, 1.05, 0), (1.25, 0.25, 1.25), b)
    out["FRUIT"].lathe([(0.3, 0), (0.6, 0.45), (0.5, 0.95), (0.12, 1.2)], c, 7)
    out["RING"].box((0, 0.3, 0), (1.1, 0.6, 1.0), b).ring((0, 0.9, 0), 0.32, 0.16, c, 7, "z")
    out["BOTTLE"].lathe([(0.45, 0), (0.55, 1.4), (0.2, 2.0), (0.2, 2.7), (0.3, 2.9)], (a, a, b, c), 5)
    out["BLADE"].hull([(x, y, z) for x, y in ((-0.8, 0.25), (-0.8, 0.85), (1.7, 0.9), (2.4, 0.55), (1.7, 0.2)) for z in (-0.12, 0.12)], c).box((-0.9, 0.55, 0), (0.3, 1.1, 0.6), b).box((-1.7, 0.55, 0), (1.4, 0.35, 0.35), a)
    out["HAMMER"].box((-0.5, 0.5, 0), (3.6, 0.35, 0.35), a).box((1.6, 0.55, 0), (1.0, 1.1, 1.2), b)
    out["ROLL"].beam((-1.4, 0.75, 0), (1.4, 0.75, 0), 1.5, a, 8).beam((-1.5, 0.75, 0), (1.5, 0.75, 0), 0.5, b, 6)
    out["BALE"].box((0, 0.75, 0), (2.7, 1.5, 1.7), c, top=0.92).box((0, 0.78, 0), (0.5, 1.6, 1.8), b)
    out["BUST"].lathe([(1.0, 0), (0.9, 0.3), (0.25, 0.4), (0.25, 1.1), (0.8, 1.3), (1.2, 2.7), (0.5, 3.1), (0.4, 3.3), (0.55, 3.6), (0.2, 3.9)], (b, b, b, a, a, a, b, c, c), 8, squash=0.75)
    out["URN"].lathe([(0.6, 0), (0.5, 0.4), (1.2, 1.7), (0.9, 2.7), (0.5, 3.0), (0.8, 3.5)], (b, a, a, b, c), 8)
    return out


def counter():
    """Bazaar counter 9.6 wide: fat splayed legs, plank front, a pointed lip."""
    s = Work()
    for e in (-1, 1):
        for z in (-0.8, 0.8):
            s.hull([(e * x + q, y, z * w + p) for x, y, w in ((4.6, -0.6, 1.1), (4.1, 3.3, 0.9)) for q in (-0.45, 0.45) for p in (-0.4, 0.4)], WOOD)
    for k in range(6):
        s.box((-3.25 + 1.3 * k, 1.75, 0.95), (1.2, 2.5 + 0.2 * (k % 2), 0.3), (WOOD, WOOD_LIGHT)[k % 2])
    for k in range(3):
        s.box((0, 3.4, -0.85 + 0.85 * k), (9.9 - 0.2 * (k % 2), 0.45, 0.82), WOOD_LIGHT if k != 1 else WOOD)
    s.box((0, 3.35, 1.42), (10.2, 0.75, 0.35), DARK)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((4.8, 3.0), (4.8, 3.8), (5.9, 4.1)) for z in (1.1, 1.6)], CRIMSON)
    return s


def shelf():
    s = Work()
    for e in (-1, 1):
        s.box((e * 4.5, 4.4, 0), (0.8, 9.8, 1.9), WOOD, top=0.8)
        s.hull([(e * x, y, z) for x, y in ((4.3, 9), (4.9, 9), (5.3, 11.2)) for z in (-0.3, 0.3)], CRIMSON)
    for k in range(5):
        s.box((-3.6 + 1.8 * k, 4.6, -0.8), (1.7, 8.2 + 0.3 * (k % 2), 0.25), (WOOD_LIGHT, WOOD)[k % 2])
    for y in (2.6, 6.0):
        s.box((0, y - 0.2, 0.1), (9.2, 0.42, 1.8), WOOD_LIGHT)
        s.box((0, y - 0.2, 1.05), (9.4, 0.6, 0.25), DARK)
    return s


def rack():
    """Three pairs of arms for long things; each pair carries one."""
    s = Work()
    for e in (-1, 1):
        s.box((e * 1.6, 4.2, -0.3), (0.75, 9.4, 0.8), WOOD, top=0.85)
        for y in (2.2, 4.6, 7.0):
            s.hull([(e * 1.6 + q, y + a, z) for q in (-0.25, 0.25) for a, z in ((-0.7, 0), (-0.1, 0), (0, 1.5), (0.7, 1.7), (-0.25, 1.75))], DARK)
        s.hull([(e * x, y, z) for x, y in ((1.3, 8.8), (1.95, 8.8), (2.6, 11)) for z in (-0.6, 0)], CRIMSON)
    s.box((0, 0.6, -0.3), (5.4, 0.8, 1.4), WOOD_LIGHT)
    s.box((0, 8.2, -0.3), (5.2, 0.7, 0.6), WOOD_LIGHT)
    return s


def hooks():
    s = Work()
    for e in (-1, 1):
        s.box((e * 4.6, 4.6, 0), (0.9, 10.4, 0.9), WOOD, top=0.8)
        s.beam((e * 4.6, 0.2, -1.4), (e * 4.6, 4.2, 0), 0.5, WOOD)
    s.box((0, 9.3, 0), (10.6, 0.8, 0.8), WOOD_LIGHT)
    for k in range(4):
        tube(s, [(-3.3 + 2.2 * k, 9.0, 0.3), (-3.3 + 2.2 * k, 8.2, 0.5), (-3.3 + 2.2 * k, 7.7, 1.0), (-3.3 + 2.2 * k, 8.1, 1.4)], [0.16, 0.16, 0.14, 0.05], BRONZE, 4)
    return s


def pedestal():
    s = Work()
    s.box((0, 0.2, 0), (4.4, 1.2, 4.4), STONES[1], top=0.94).box((0, 1.6, 0), (3.2, 1.8, 3.2), CREAM, top=0.9).box((0, 2.75, 0), (4.0, 0.6, 4.0), WHITE)
    for a in range(0, 360, 90):
        with s.at(yaw=a):
            tile(s, 0, 1.6, 1.5, 0.75, CRIMSON)
    return s


def till():
    """Brass scales on a coin box; the shop's own till."""
    s = Work()
    s.box((0, 0.35, 0), (1.5, 0.7, 1.1), WOOD).box((0, 0.75, 0), (1.7, 0.2, 1.3), BRASS)
    s.beam((0, 0.8, 0), (0, 2.5, 0), 0.18, BRASS)
    s.beam((-1.0, 2.2, 0), (1.0, 2.5, 0), 0.14, BRASS)
    for e, y in ((-1, 1.3), (1, 1.6)):
        s.lathe([(0.15, y - 0.25), (0.55, y), (0.45, y)], BRASS, 7, (e, 0, 0))
        s.beam((e, y, 0), (e, y + 0.9, 0), 0.07, DARK)
    return s


def sign():
    """Blank pointed board on two chains; its picture is a separate SW_ICON piece at (0, -2.1, 0.3)."""
    s = Work()
    for e in (-1, 1):
        s.beam((e * 1.5, -0.8, 0), (e * 1.5, 0.1, 0), 0.2, BRONZE)
        s.hull([(e * x, y, z) for x, y in ((2.2, -1.2), (2.2, -2.8), (3.5, -0.6)) for z in (-0.22, 0.22)], CRIMSON)
    s.hull([(x, y, z) for x, y in ((-2.4, -0.7), (2.4, -0.7), (2.4, -3.1), (0, -4.1), (-2.4, -3.1)) for z in (-0.25, 0.25)], WOOD)
    return s.hull([(x, y, z) for x, y in ((-2.0, -1.0), (2.0, -1.0), (2.0, -2.9), (0, -3.7), (-2.0, -2.9)) for z in (-0.33, 0.33)], CREAM)


def icon(kind):
    """Emblem for a sign, the same on both faces."""
    s = Work()

    def flat(pts, color, thick=0.55, at=(0, 0)):
        s.hull([(x + at[0], y + at[1], z) for x, y in pts for z in (-thick, thick)], color)

    def disc(x, y, r, color, n=8, thick=0.5):
        flat([(math.cos(a) * r, math.sin(a) * r) for a in np.arange(n) * 2 * math.pi / n], color, thick, (x, y))
    if kind == "WEAPONS":
        for e in (-1, 1):
            flat([(e * -1.3, -1.1), (e * -1.0, -1.35), (e * 1.1, 0.9), (e * 1.3, 1.3), (e * 0.85, 1.1)], CRIMSON if e > 0 else DARK, 0.5 + 0.06 * e)
            flat([(e * -1.2, -0.4), (e * -0.95, -0.2), (e * -0.3, -0.95), (e * -0.5, -1.15)], BRASS, 0.62)
    elif kind == "ARMOUR":
        flat([(-1.1, 1.0), (1.1, 1.0), (1.1, -0.2), (0, -1.4), (-1.1, -0.2)], BRONZE)
        flat([(0, 0.8), (0.7, 0), (0, -1.0), (-0.7, 0)], CRIMSON, 0.65)
    elif kind == "POTIONS":
        disc(0, -0.4, 0.95, TURQUOISE)
        flat([(-0.3, 0.2), (0.3, 0.2), (0.3, 1.1), (-0.3, 1.1)], TURQUOISE_DARK, 0.45)
        flat([(-0.5, 1.0), (0.5, 1.0), (0.4, 1.35), (-0.4, 1.35)], WOOD, 0.6)
    elif kind == "FOOD":
        flat([(-1.3, -0.5), (1.3, -0.5), (1.0, 0.5), (0, 0.85), (-1.0, 0.5)], SAFFRON_DARK)
        for x in (-0.6, 0.1, 0.8):
            flat([(-0.12, -0.2), (0.1, -0.25), (0.3, 0.45), (0.1, 0.5)], CREAM, 0.62, (x - 0.1, 0))
    elif kind == "CLOTH":
        disc(-0.5, 0.2, 0.85, TURQUOISE_DARK)
        flat([(-0.5, -0.65), (1.2, -0.65), (1.3, -1.0), (-0.5, -1.0)], TURQUOISE_DARK, 0.45)
        disc(-0.5, 0.2, 0.35, SAFFRON, 6, 0.6)
    elif kind == "CURIOS":
        flat([(-1.1, 0.4), (-0.6, 1.0), (0.6, 1.0), (1.1, 0.4), (0, -1.2)], CRIMSON)
        flat([(-0.5, 0.4), (0, 0.85), (0.5, 0.4), (0, -0.7)], SAFFRON, 0.65)
    elif kind == "TOOLS":
        flat([(-0.2, -1.4), (0.2, -1.4), (0.2, 0.6), (-0.2, 0.6)], WOOD, 0.45)
        flat([(-1.1, 0.3), (1.0, 0.3), (1.3, 0.7), (1.0, 1.1), (-1.1, 1.1)], DARK)
    elif kind == "HIDES":
        flat([(-0.7, 0.9), (0.7, 0.9), (0.55, -0.7), (-0.55, -0.7)], CLAY)
        for e in (-1, 1):
            flat([(e * 0.4, 0.9), (e * 1.3, 1.1), (e * 0.6, 0.3)], CLAY, 0.45)
            flat([(e * 0.3, -0.5), (e * 1.1, -1.2), (e * 0.55, 0.0)], CLAY, 0.45)
    else:  # SPICE
        flat([(-1.2, -0.4), (1.2, -0.4), (0.7, -1.1), (-0.7, -1.1)], BRONZE)
        flat([(-0.95, -0.4), (0.95, -0.4), (0, 1.2)], SAFFRON, 0.42)
    return s


def booth(form):
    """Frames a shop can be hung in, 13 wide. 0: horned posts and a pitched cloth. 1: crooked poles under a patched sail.
    2: bent ribs under a hood."""
    s = Host()
    if form == 1:
        for x, y, z in STALL_POLES:
            s.beam((x * 0.92, -1.5, z * 0.92), (x, y + 0.8, z), 0.85, WOOD, 6)
            wrap(s, x, y - 0.2, z, 0.62, 0.8)
            s.box((x * 0.92, 0.3, z * 0.92), (1.8, 1.4, 1.8), STONES[int(y) % 4], top=0.75)
        s.beam((-7.4, 11.3, -4), (7.4, 12.2, -4), 0.5, WOOD_LIGHT)
        s.beam((-7.2, 9.5, 5), (7.2, 9.0, 5), 0.5, WOOD_LIGHT)
    elif form == 0:
        for e in (-1, 1):
            for z, y in ((-4, 13.4), (4.4, 10.6)):
                s.hull([(e * (x + q), v, z + p) for x, v, w in ((6.0, -1.2, 0.85), (6.6, y, 0.6)) for q in (-w, w) for p in (-w, w)], WOOD)
                s.box((e * 6.0, 0.4, z), (2.5, 1.5, 2.5), STONES[1], top=0.8)
                s.box((e * 6.5, y - 2.0, z), (1.75, 0.7, 1.75), BRASS)
            with s.at(e * 6.6, 10.4, 4.6, 90 * e):
                tube(s, [(0, 0, 0), (0, 1.4, 1.4), (0, 3.2, 2.0), (0, 5.0, 1.2)], [0.75, 0.62, 0.4, 0.03], CREAM, 5)
            s.beam((e * 6.6, 13.2, -4.6), (e * 6.6, 10.2, 5.4), 0.7, WOOD_LIGHT)
            for k in range(3):
                s.box((e * 6.2, 1.0 + 1.1 * k, 0.1), (0.35, 1.0, 7.0), (WOOD_LIGHT, WOOD)[k % 2])
        s.beam((-8.2, 10.1, 4.8), (8.2, 10.1, 4.8), 0.9, WOOD)
        s.beam((-7.8, 13.0, -4.2), (7.8, 13.0, -4.2), 0.8, WOOD)
    else:
        for z in (-4.2, 0.2, 4.6):
            tube(s, [(-6.6, -1.2, z), (-6.7, 5, z), (-5.4, 9.8, z), (-2.4, 12.4, z), (0, 13.6, z), (2.4, 12.4, z), (5.4, 9.8, z), (6.7, 5, z), (6.6, -1.2, z)], [0.65, 0.5, 0.45, 0.42, 0.5, 0.42, 0.45, 0.5, 0.65], WOOD if z else WOOD_LIGHT, 5)
        s.beam((0, 13.4, -5.4), (0, 13.4, 6.6), 0.6, WOOD_LIGHT)
        s.hull([(x, y, z) for x, y, z in ((-0.5, 13, 6.2), (0.5, 13, 6.2), (0, 14.2, 6.0), (0, 15.6, 9.0))], BRASS)
        s.beam((-6.2, 9.0, 4.7), (6.2, 9.0, 4.7), 0.5, WOOD_LIGHT)
        for e in (-1, 1):
            s.box((e * 6.6, 0.5, 0.2), (1.7, 1.6, 10.6), STONES[0], top=0.9)
    for x in (-1.5, 1.5):  # arms that carry the sign clear of the cloth
        if form != 2:
            s.beam((x, 9.6, 4.8), (x, 12.8 - 0.4 * form, 7.0), 0.42, WOOD)
    lantern(s, -4.4, 8.9 if form else 9.6, 4.7, 0.7, 0.5)
    return s


def booth_cloth(colors, hem):
    """For frame 0: pitched, bellied, with deep cut points in front. Origin on the back beam."""
    return drape(Work(), (-7.6, 0.4, -0.8), (7.6, 0.4, -0.8), (7.6, -3.2, 10.6), (-7.6, -3.2, 10.6), colors, 8, 4, 0.8, 0.1, hem=hem, scallop=2.0)


def hood(colors, hem):
    """For frame 2: cloth over the ribs down to shoulder height. Origin at the ridge."""
    s = Work()
    path = [(-6.9, -8.4), (-5.9, -3.6), (-2.6, -0.8), (0, 0.5), (2.6, -0.8), (5.9, -3.6), (6.9, -8.4)]
    n, zs = len(path), (-4.8, -1.6, 1.8, 5.4)
    pts = [(x * k, y * k + up, z) for up, k in ((0, 1.0), (0.3, 1.02)) for z in zs for x, y in path]
    faces, tones, m = [], [], n * len(zs)
    for j in range(len(zs) - 1):
        for i in range(n - 1):
            q = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
            faces += [q, tuple(m + k for k in q)]
            tones += [colors[(j + (i in (2, 3))) % len(colors)] if j < 2 else hem] * 2
    rim = [*range(n), *(j * n + n - 1 for j in range(1, len(zs))), *((len(zs) - 1) * n + i for i in range(n - 2, -1, -1)), *(j * n for j in range(len(zs) - 2, 0, -1))]
    faces += [(a, b, m + b, m + a) for a, b in zip(rim, rim[1:] + rim[:1])]
    return s.solid(pts, faces, tones + [hem] * len(rim))


def stock(kit, host, kind, x=0, y=0, z=0, yaw=0, key="", back=-3.2, front=2.6, pedestal=None, sign=None, big=1.0, people=3):
    """Hang a whole shop on a host: counter, back fitting, till, sign, pedestal, stand-ins, and where people stand."""
    fitting, top, behind, hero, _ = SHOPS[kind]

    def at(p):
        return tuple(turn(p, yaw) + np.array((x, y, z), float))

    def row(items, prefix, p, height, use, wide):
        sizes = [i.split(":")[0] for i in items]
        free = (wide - sum(SIZES[i][0] for i in sizes)) / len(sizes)
        left = -wide / 2
        for k, (size, item) in enumerate(zip(sizes, items)):
            w = SIZES[size][0]
            kit.show(host, f"{key}{prefix}_{k + 1}", at((p[0] + left + free / 2 + w / 2, height, p[1])), SIZES[size], "SW_STAND_IN_" + item.split(":")[1], yaw, use)
            left += free + w
    kit.fit(host, "SW_COUNTER", at((0, 0, front)), yaw)
    kit.fit(host, "SW_TILL", at((-3.9, 3.62, front)), yaw)
    row(top, "COUNTER", (0.9, front), 3.62, "goods", 7.6)
    if fitting == "SHELF":
        kit.fit(host, "SW_SHELF", at((0, 0, back)), yaw)
        row(behind, "SHELF_LOW", (0, back + 0.15), 2.62, "goods", 8.2)
        row(behind, "SHELF_HIGH", (0, back + 0.15), 6.02, "goods", 8.2)
    elif fitting == "RACK":
        for e in (-1, 1) if back > -4 and len(top) else ():
            kit.fit(host, "SW_SHOP_RACK", at((e * 2.8, 0, back)), yaw)
            for k, item in enumerate(behind):
                kit.show(host, f"{key}RACK_{'LR'[e > 0]}{k + 1}", at((e * 2.8, 2.2 + 2.4 * k, back + 0.8)), SIZES["LONG"], "SW_STAND_IN_" + item.split(":")[1], yaw, "weapon")
    else:
        kit.fit(host, "SW_HOOKS", at((0, 0, back)), yaw)
        for k, item in enumerate(behind):
            kit.show(host, f"{key}HOOK_{k + 1}", at((-3.3 + 2.2 * k, 4.5, back + 1.0)), SIZES["TALL"], "SW_STAND_IN_" + item.split(":")[1], yaw, "hook")
    if hero and pedestal:
        kit.fit(host, "SW_PEDESTAL", at(pedestal), yaw)
        kit.show(host, key + "PEDESTAL", at((pedestal[0], pedestal[1] + 3.05, pedestal[2])), SIZES["HERO"], "SW_STAND_IN_" + hero, yaw)
    if sign:
        kit.fit(host, "SW_SIGN", at(sign), yaw, big)
        kit.fit(host, "SW_ICON_" + kind, at((sign[0], sign[1] - 2.1 * big, sign[2])), yaw, big)
    kit.show(host, key + "KEEPER", at((0, 0, (front + back) / 2)), (3, 6, 3), None, yaw, "stand")
    for k, (px, pz) in enumerate(((-3.4, 4.2), (0.2, 5.0), (3.8, 4.2))[:people]):
        kit.show(host, f"{key}CUSTOMER_{k + 1}", at((px, 0, front + pz)), (3, 6, 3), None, yaw + 180, "stand")


# ---------------------------------------------------------------- the grown town: bold adobe
def horn(s, x, y, z, yaw, h, color=WHITE):
    """Curved plaster horn, leaning out along yaw."""
    with s.at(x, y, z, yaw):
        tube(s, [(0, -0.3, -0.1 * h), (0, 0.42 * h, 0.12 * h), (0, 0.78 * h, 0.16 * h), (0, h, -0.06 * h)], [0.25 * h, 0.19 * h, 0.1 * h, 0.02], color, 5)


def mass(s, w, h, d, wall, trim, y=0, lean=0.86, deep=0, horns=4.0, points=2, gaps=(), seed=1):
    """Battered adobe block with worn corners, a heavy cap, stepped points and horned corners. deep carries it into the ground on
    a foot of big stones; gaps are (x, half width) kept clear on the front."""
    r = np.random.default_rng(seed)
    if deep:
        foot(s, w, d, deep, y)
        for yaw, long, out in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
            with s.at(yaw=yaw):
                x = -long / 2 + r.uniform(0, 2)
                while x < long / 2 - 2:
                    q = r.uniform(2.2, 3.8)
                    if x + q < long / 2 and (yaw or not any(abs(x + q / 2 - g) < half + q / 2 for g, half in gaps)):
                        s.box((x + q / 2, y + 1.0, out / 2 + 0.1), (q - 0.1, r.uniform(1.8, 3.6), 1.4), STONES[r.integers(4)], pitch=-9, top=0.9)
                    x += q + r.choice((0, 0, 2.5))
    s.hull(shell(w, h, d, y, lean, 1.5), wall)
    a, b = w * lean, d * lean
    for yaw, long, out in ((0, a, b), (90, b, a), (180, a, b), (270, b, a)):
        with s.at(yaw=yaw):
            s.box((0, y + h + 0.4, out / 2 - 0.5), (long + 0.5, 2.0, 2.0), trim, top=0.97)
            s.box((0, y + h - 1.2, out / 2 + 0.05), (long - 1.6, 0.5, 0.6), trim)
            for k in range(points):
                s.box((((k + 0.5) / points - 0.5) * (long - 4), y + h + 2.3, out / 2 - 0.55), (2.5, 2.0, 1.6), trim, top=0.3)
    for e in (-1, 1) if horns else ():
        for f in (-1, 1):
            horn(s, e * (a / 2 - 0.6), y + h + 1.2, f * (b / 2 - 0.6), math.degrees(math.atan2(e, f)), horns, trim)


def torons(s, spots, out=2.6, thick=1.3):
    """Fat beams standing out of the wall plane z = 0: holds to climb by. spots are (x, y)."""
    for k, (x, y) in enumerate(spots):
        s.box((x, y, out / 2 - 0.8), (thick, thick, out + 1.6), WOOD if k % 2 else WOOD_LIGHT)
        s.box((x, y, 0.1), (thick + 0.9, thick + 0.9, 0.7), CLAY)


def portal(s, half, spring, rise, top, z0, z1, wall, trims, wide=None, n=4):
    """Wall with a real pointed opening: spandrels up to top, and proud stones round the arch. wide is the wall's half width."""
    curve = [(half * (1 - t ** 1.8), spring + rise * t) for t in np.linspace(0, 1, n + 1)]
    for e in (-1, 1):
        for i, ((a, y), (b, q)) in enumerate(zip(curve, curve[1:])):
            s.hull([(e * u, v, z) for u, v in ((a, y), (b, q), (a, top), (b, top)) for z in (z0, z1)], wall)
            m = np.array((q - y, a - b)) / math.hypot(q - y, a - b) * 1.5
            s.hull([(e * u, v, z) for u, v in ((a, y), (b, q), (a + m[0], y + m[1]), (b + m[0], q + m[1])) for z in (z0 - 0.4, z1 + 0.5)], trims[i % len(trims)])
        if wide:
            s.hull([(e * x, y, z) for x in (half, wide) for y in (0, top) for z in (z0, z1)], wall)
            s.box((e * (half + 0.7), spring - 0.3, (z0 + z1) / 2), (2.2, 1.1, z1 - z0 + 1.2), trims[0])


def spire(s, x, y, z, r, h, color, dark, sides=10):
    """Sweeping pointed cap in alternate gores over a flared lip, with a brass spike."""
    s.lathe([(r * 1.0, y - 0.8), (r * 1.25, y), (r * 1.25, y + 0.7)], (WHITE, WHITE), sides, (x, 0, z))
    turned(s, [(r * a, y + 0.7 + h * b) for a, b in ((1.18, 0), (0.86, 0.14), (0.62, 0.32), (0.4, 0.55), (0.2, 0.8), (0.05, 1.0))], lambda k, j: dark if j % 2 else color, sides, (x, 0, z))
    s.lathe([(0.1 * r, y + h), (0.24 * r, y + h + 0.12 * r + 0.5), (0.02, y + h + r * 1.1)], BRASS, 6, (x, 0, z))


def tower_house(wall, trim, top, leaf, seed):
    """Leaning tower house on a small lot: beam ends climb its side to a ledge, then the roof."""
    s, r = Host(), np.random.default_rng(seed)
    mass(s, 18, 18, 18, wall, trim, deep=4, horns=0, points=0, gaps=((0, 5),), seed=seed)
    with s.at(-1.3, 18.8, -1.3, 0):
        mass(s, 11.4, 14, 11.4, wall if top != "LOFT" else CREAM, trim, lean=0.9, horns=4.6, points=1, seed=seed + 1)
        with s.at(0, 4, 5.5):
            slot(s, 2.6, 4, 2.4, frame=trim, lit=True)
        for a in (90, 180, 270):
            with s.at(yaw=a), s.at(0, 4, 5.5):
                slot(s, 2.0, 3.4, frame=trim, plain=True, lit=a == 90)
        s.hang("SW_LONG_BANNER", (0, 15.6, 6.2)) if top != "SHADE" else None
        if top == "DOME":
            dome(s, 4.2, 7.6, TURQUOISE, 14.6, 0.8, sides=12, ribs=6)
        elif top == "LOFT":
            s.hull(shell(6.6, 6, 6.6, 14.6, 0.92), ROSE)
            for a in range(0, 360, 90):
                with s.at(yaw=a):
                    for x in (-1.4, 1.4):
                        s.box((x, 17.8, 3.1), (1.3, 1.6, 0.5), DARK)
                    s.box((0, 16.4, 3.4), (5, 0.4, 1.4), WOOD)
            spire(s, 0, 21, 0, 3.7, 11, SAFFRON, SAFFRON_DARK, 8)
        else:
            for x, z in ((-4.4, -4.4), (4.4, -4.4), (4.4, 4.4), (-4.4, 4.4)):
                s.beam((x, 14.4, z), (x * 1.25, 22.5 + 1.5 * (x * z > 0), z * 1.25), 0.8, WOOD, 5)
            s.hang("SW_TOP_CLOTH", (0, 21.6, 0))
    with s.at(0, 0.6, 8.6):
        doorway(s, leaf, frame=trim, k=0.95, trim=CRIMSON)
        lantern(s, 4.6, 9.6, 1.7, 0.75)
        s.beam((4.6, 9.7, -0.6), (4.6, 9.7, 2.0), 0.45, WOOD)
    side = 1 if seed % 2 else -1
    with s.at(yaw=90 * side), s.at(0, 0, 8.4):
        torons(s, ((-5, 4.6), (-1.4, 8.8), (2.6, 13.0)))
        with s.at(4.6, 5.2, -0.1):
            slot(s, 2.2, 3.2, frame=trim, plain=True)
    with s.at(yaw=-90 * side), s.at(0, 8, 8.1):
        slot(s, 2.6, 3.6, frame=trim, plain=True, lit=True)
    with s.at(yaw=180):
        with s.at(-3, 7, 8.2):
            slot(s, 2.4, 3.4, frame=trim, plain=True)
        with s.at(0, 0, 8.9):
            s.worn(((4, 3.4), (-5, 13)), (CLAY, EARTH, ROSE), seed)
    with s.at(0, 0, 8.7):
        s.worn(((6.2, 4),), (CLAY, EARTH, ROSE), seed)
    return s


def riad(wall, trim, cap, dark, seed):
    """Rich house: horned terrace between two spired turrets, tall lit arches above."""
    s = Host()
    mass(s, 28, 14, 20, wall, trim, deep=4, horns=0, points=0, gaps=((0, 6), (-12, 4), (12, 4)), seed=seed)
    with s.at(0, 14.8, -3.6):
        mass(s, 21, 11, 11, wall, trim, lean=0.94, horns=4.2, points=3, seed=seed + 1)
        for x in (-6, 0, 6):
            with s.at(x, 0.6, 5.4):
                slot(s, 3.4, 5.4, 2.8, frame=trim, lit=True, plain=x != 0)
        with s.at(yaw=180):
            for x in (-5, 5):
                with s.at(x, 3, 5.4):
                    slot(s, 2.4, 3.6, frame=trim, plain=True, lit=x > 0)
        dome(s, 4.4, 7.4, cap, 11.4, 0.8, sides=12, ribs=6, dark=dark)
    with s.at(0, 11.4, 9.0):
        tile_band(s, 15, 0, 0.1, 7, 2.2, (SAFFRON, CRIMSON))
    for e in (-1, 1):
        s.lathe([(4.9, -4), (4.4, 1.8), (3.9, 2.4), (3.3, 15), (4.2, 16.6), (4.2, 18), (3.2, 18.2), (3.0, 24)], (FOOT, STONES[0], wall, trim, CRIMSON, trim, wall), 10, (e * 12.4, 0, 8.4))
        for a in (0, 90 * e):
            with s.at(e * 12.4, 19.4, 8.4, a), s.at(0, 0, 2.8):
                s.arch(1.7, 2, 1.2, 0.4, 0.5, trim, fill=DARK, point=1.8, n=2)
        spire(s, e * 12.4, 24, 8.4, 3.1, 9.5, cap, dark)
        with s.at(yaw=90 * e):
            for x in (-5, 3):
                with s.at(x, 5, 13.2):
                    slot(s, 2.6, 3.8, frame=trim, plain=True, lit=x < 0)
        s.hang("SW_LONG_BANNER", (e * 8.0, 14.0, 9.6), 0, 0.72)
    with s.at(0, 0.6, 9.5):
        doorway(s, "SW_DOOR_RED", frame=trim, k=1.12, trim=CRIMSON)
        for e in (-1, 1):
            lantern(s, e * 5.0, 9.2, 1.5, 0.7)
            s.beam((e * 5.0, 9.3, -0.5), (e * 5.0, 9.3, 1.8), 0.4, WOOD)
    for k, (h, q) in enumerate(((4.7, 0), (9.4, 5.2))):  # outside steps to the terrace
        s.box((16.2, h / 2 - 1.5, -4.4 + q), (5.2, h + 3, 5.2), wall, top=0.94)
        s.box((16.2, h + 0.1, -4.4 + q), (5.5, 0.6, 5.5), CLAY)
    with s.at(yaw=180):
        for x in (-8, 0, 8):
            with s.at(x, 5, 9.4):
                slot(s, 2.6, 3.8, frame=trim, plain=True, lit=x == 0)
        with s.at(0, 0, 9.5):
            s.worn(((4, 2.8), (-11, 10)), (CLAY, EARTH, ROSE), seed)
    return s


def shophouse(wall, trim, seed, top):
    """Shop open to the street through one wide arch, the family's rooms and a shaded roof over it. stock() fills it."""
    s = Host()
    foot(s, 25, 20, 4)
    s.box((0, 0.35, 4.6), (23, 0.8, 11), SHADE)
    s.box((0, -0.3, 10.8), (21, 1.0, 2.6), STONES[0], top=0.96)
    s.hull([(x * k, y, z) for y, k in ((0, 12.5), (14, 11.8)) for x in (-1, 1) for z in (-9.6, 0.2)], wall)
    portal(s, 8.6, 6.4, 5.2, 14, 8.0, 10.0, wall, (trim, CRIMSON), 11.9)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((12.5, 0), (10.6, 0), (11.8, 14), (10.6, 14)) for z in (0, 10)], wall)
        s.box((e * 11.2, 1.0, 9.6), (4.2, 3.4, 2.6), STONES[1], top=0.88)
        horn(s, e * 11.2, 15.4, 9.4, 45 * e, 5.0, trim)
        with s.at(yaw=90 * e), s.at(0, 5, 11.9):
            slot(s, 2.6, 3.6, frame=trim, plain=True, lit=e > 0)
    s.box((0, 13.6, 0.2), (23.8, 1.6, 20.0), trim)
    for z in (9.6, -9.2):
        s.box((0, 15.0, z), (23.8, 1.8, 1.4), trim, top=0.97)
    for e in (-1, 1):
        s.box((e * 11.3, 15.0, 0.2), (1.4, 1.8, 19), trim, top=0.97)
    x0 = -3.4 if seed % 2 else 3.4
    with s.at(x0, 14.4, -2.8):
        mass(s, 14.5, 9.5, 11, wall if top != "DOME" else CREAM, trim, lean=0.92, horns=3.8, points=1, seed=seed)
        for x in (-3.4, 3.4):
            with s.at(x, 2.8, 5.35):
                slot(s, 2.2, 3.4, frame=trim, lit=x > 0, plain=x > 0)
        with s.at(yaw=180), s.at(0, 2.8, 5.35):
            slot(s, 2.4, 3.4, frame=trim, plain=True, lit=True)
        if top == "DOME":
            dome(s, 4.2, 6.6, SAFFRON, 10, 0.7, sides=12, ribs=6)
        elif top == "TOWER":
            s.hull(shell(6, 11, 6, 9.6, 0.86), ROSE)
            for a in (0, 90, 180, 270):
                with s.at(yaw=a), s.at(0, 15.6, 2.7):
                    s.arch(1.6, 2, 1.2, 0.4, 0.5, trim, fill=DARK, point=1.8, n=2)
            spire(s, 0, 21, 0, 3.2, 9, TURQUOISE, TURQUOISE_DARK, 8)
        else:
            s.hang("SW_CHIMNEY", (4, 9.8, -2.6))
            for x, z in ((-5, -3.4), (5, -3.4), (5, 3.6), (-5, 3.6)):
                s.beam((x, 9.6, z), (x * 1.15, 17 + (z < 0), z * 1.15), 0.7, WOOD, 5)
            s.hang("SW_TOP_CLOTH", (0, 16.4, 0))
    with s.at(-x0 * 2.4, 14.4, 0):
        s.box((0, 2.2, -5.5), (4.6, 4.4, 4.6), WOOD_LIGHT).box((0, 4.5, -5.5), (4.9, 0.5, 4.9), WOOD)
        jar(s, (0.4, 0, 4), 3.0, CLAY, WHITE, 8)
    with s.at(yaw=180):
        for x in (-6, 6):
            with s.at(x, 5, 9.7):
                slot(s, 2.6, 3.6, frame=trim, plain=True)
        with s.at(0, 0, 9.6):
            s.worn(((0, 3), (9, 10)), (CLAY, EARTH, ROSE), seed)
    for x in (-2.1, 2.1):  # sign posts on the parapet
        s.beam((x, 14.6, 9.8), (x, 20.6, 10.4), 0.6, WOOD)
    return s


def beehive(seed, big):
    """Poor quarter: steep mud cones that swallow their own doors, inside a broken wall you can climb by."""
    s, r = Host(), np.random.default_rng(seed)
    cones = ((-4.5, -2, 7.4, 24), (6.6, -4.6, 5.8, 18), (4.8, 6.4, 4.4, 12)) if big else ((3.4, -2.4, 7.2, 21), (-7.4, 1.0, 5.2, 15))
    for n, (x, z, w, h) in enumerate(cones):
        wall, dark = ((CREAM, SHADE), (ROSE, 0xB27F5D), (SHADE, FOOT))[(n + seed) % 3]
        rows = [(w * 1.12, -4), (w * 1.08, 0.6), (w, 2.4), (w * 0.93, h * 0.3), (w * 0.99, h * 0.32), (w * 0.72, h * 0.56), (w * 0.78, h * 0.58), (w * 0.42, h * 0.8), (w * 0.47, h * 0.82), (w * 0.2, h * 0.96), (w * 0.06, h * 1.08)]
        turned(s, rows, lambda k, j, wall=wall, dark=dark: FOOT if k < 2 else dark if k in (3, 5, 7) or (j * 7 + k * 3 + seed) % 5 == 0 else wall, 12, (x, 0, z))
        for k in range(6):  # stones and stubs to climb by
            a = k * 1.05 + n
            s.rock((x + math.cos(a) * w * 1.1, 0.3, z + math.sin(a) * w * 1.1), (2.6, 2.6, 2.2), STONES[k % 4], seed * 9 + k + n * 7, 10)
            y = h * (0.2 + 0.11 * k)
            q = w * np.interp(y / h, (0.1, 0.3, 0.56, 0.8), (1, 0.93, 0.72, 0.42))
            s.beam((x + math.cos(a) * (q - 1), y, z + math.sin(a) * (q - 1)), (x + math.cos(a) * (q + 1.5), y + 0.3, z + math.sin(a) * (q + 1.5)), 0.8, WOOD if k % 2 else WOOD_LIGHT)
        face = 0 if n < 2 else 40
        with s.at(x, 0.2, z, face), s.at(0, 0, w * 0.93):
            s.box((0, 4.4, -1.0), (6.2, 9.6, 4.0), wall, top=0.62)
            with s.at(0, 0, 1.0):
                s.arch(3.8, 4.6, 2.2, 0.9, 0.7, CLAY, fill=DARK, point=1.8, n=3)
                s.box((0, 0.1, 1.2), (5.4, 0.9, 2.6), STONES[n], top=0.94)
                s.hang("SW_DOOR_CLOTH", (0, 5.6, 0.55))
        s.hang("SW_CHIMNEY", (x, h * 0.98, z), 0, 0.8) if n == 0 else None
    side = 12.4 if big else 11.6
    for x, z, yaw, long, h in ((-side, 3, 90, 13, 5.2), (side, 2, 90, 12, 4.4), (0, -11.4, 0, 20, 5)):  # yard wall
        with s.at(x, 0, z, yaw):
            s.hull([(e * long / 2 * k, y, f * w) for y, w, k in ((-3, 1.5, 1), (h, 0.8, 0.96)) for e in (-1, 1) for f in (-1, 1)], ROSE)
            for k in range(int(long / 4)):
                s.box((-long / 2 + 2.4 + 4 * k, h + 0.4, 0), (3.2, 1.0 + 0.8 * (k % 2), 2.2), FOOT, top=0.8)
    jar(s, (-side + 3.2, 0, 9.6), 2.6, CLAY, WHITE, 8)
    return s


def bastion(s, x, z, wall, trim, h=20, cap=None):
    s.lathe([(6.2, -4), (5.7, 1.8), (5.0, 2.4), (4.0, h - 2.4), (5.2, h), (5.2, h + 2)], (FOOT, STONES[0], wall, trim, trim), 10, (x, 0, z))
    if cap:
        spire(s, x, h + 2, z, 4.0, 11, *cap)
        return
    for k in range(5):
        a = k * 2 * math.pi / 5
        horn(s, x + math.sin(a) * 4.4, h + 1.6, z + math.cos(a) * 4.4, math.degrees(a), 3.6, trim)


def khan(wall, trim, cap, seed):
    """Caravanserai: four bastions, a spired gate you can ride through, a court with steps to a walk along the roofs."""
    s = Host()
    foot(s, 45, 33, 4)
    s.box((0, 0.3, 0), (31, 0.9, 32), SHADE)
    for k in range(10):
        s.box((-12 + 6 * (k % 5), 0.78, -5 + 7 * (k // 5)), (5.6, 0.2, 6.4), (CREAM, FOOT, STONES[0])[(k * 7 + seed) % 3])
    for x, z, w, d, h in ((-15.8, 12.4, 12, 8.4, 13), (15.8, 12.4, 12, 8.4, 13), (-18, -1, 8.4, 24, 13), (18, -1, 8.4, 24, 13), (0, -12.4, 40, 8.4, 19)):
        s.hull([(x + e * (w / 2 - q), y, z + f * (d / 2 - q)) for y, q in ((0, 0), (h, 0.7)) for e in (-1, 1) for f in (-1, 1)], wall)
        s.box((x, h + 0.2, z), (w - 0.4, 1.0, d - 0.4), CLAY)
        for f in (-1, 1):
            if w > d:
                s.box((x, h + 1.4, z + f * (d / 2 - 0.7)), (w - 0.6, 1.9, 1.3), trim, top=0.97)
            elif f * x > 0:
                s.box((x + f * (w / 2 - 0.7), h + 1.4, z), (1.3, 1.9, d - 0.6), trim, top=0.97)
    for x in range(5):
        s.box((-14 + 7 * x, 22.4, -16.0), (3, 2.2, 1.5), trim, top=0.3)
    for e in (-1, 1):
        s.box((e * 8.6, 11.5, 13.4), (5.6, 23, 9), ROSE, top=0.95)  # gatehouse
        s.box((e * 8.6, 9, 18), (2.8, 17, 0.8), CRIMSON)
        for k in range(4):
            tile(s, e * 8.6, 3.4 + 4 * k, 18.3, 1.0, (SAFFRON, WHITE)[k % 2], 0.4)
        s.box((e * 8.6, 0.9, 13.4), (7, 2.6, 10.2), STONES[1], top=0.92)
        horn(s, e * 9.6, 25.4, 16.4, 30 * e, 7.0, trim)
        bastion(s, e * 21, 15, wall, trim, 18, cap)
        bastion(s, e * 20.6, -14.6, wall, trim, 21)
        s.hang("SW_KHAN_GATE", (e * 5.6, 0.8, 13.0), 90 if e > 0 else 90, 1.0)
        with s.at(yaw=90 * e):
            for x in (-6, 6):
                with s.at(x, 6, 21.8):
                    slot(s, 2.4, 3.4, frame=trim, plain=True, lit=x > 0)
        with s.at(yaw=-90 * e), s.at(0, 0.8, -13.9):  # doors on the court
            for x in (-5, 4):
                with s.at(x, 0, 0):
                    s.arch(3.6, 5.4, 2.4, 0.8, 0.7, trim, fill=DARK, point=1.8, n=3)
    with s.at(0, 0.6, 0):
        portal(s, 5.8, 8.6, 6, 22.4, 9.4, 17.6, ROSE, (trim, CRIMSON))
    s.box((0, 23.4, 13.4), (24, 1.4, 10.4), trim)
    with s.at(0, 19.4, 17.7):
        tile_band(s, 11.6, 0, 0.0, 5, 2.6)
    for x in (-4.4, 0, 4.4):
        s.box((x, 25.2, 17.6), (2.8, 2.4, 1.6), trim, top=0.3)
    lantern(s, 0, 13.4, 13.4, 1.0, 1.0)
    with s.at(0, 0, -8.2):
        for x in (-10, 0, 10):
            for y in (0.8, 12):
                with s.at(x, y, 0):
                    s.arch(3.8, 4.6, 2.4, 0.8, 0.7, trim, fill=DARK, point=1.8, n=3)
    for k, (x, z, h) in enumerate(((-11.2, -5.6, 5.0), (-11.2, -0.4, 9.6))):  # steps to the roofs
        s.box((x, h / 2, z), (5, h, 5), ROSE, top=0.95)
        s.box((x, h + 0.15, z), (5.3, 0.5, 5.3), CLAY)
    with s.at(0, 0, -16.6, 180):
        for x in (-10, 0, 10):
            with s.at(x, 8, 0):
                slot(s, 2.6, 3.8, frame=trim, plain=True, lit=x == 0)
        s.worn(((-5, 3), (6, 14)), (CLAY, EARTH, ROSE), seed)
    return s.hang("SW_SHADE_CLOTH_A", (-3.4, 15.4, 0.6)).hang("SW_SHADE_CLOTH_B", (7.6, 15.4, 0.6))


def smithy(e, wall, trim):
    """Blade smiths: a squat dark shop with one great mouth, a leaning horned chimney and a forge at its foot."""
    s = Host()
    foot(s, 27, 21, 4)
    s.box((0, 0.35, 4.6), (25, 0.8, 11.4), STONES[3])
    s.hull([(x * k, y, z) for y, k in ((0, 13.4), (13, 12.2)) for x in (-1, 1) for z in (-10.2, -0.4)], wall)
    portal(s, 9.2, 5.6, 4.8, 13, 8.4, 10.6, wall, (DARK, CRIMSON), 12.6)
    for f in (-1, 1):
        s.hull([(f * x, y, z) for x, y in ((13.4, 0), (11.2, 0), (12.2, 13), (11.2, 13)) for z in (-1, 10.6)], wall)
        s.box((f * 12, 1.2, 10), (4.6, 4.0, 3.4), STONES[1], top=0.85)
        horn(s, f * 11.6, 14.4, 9.8, 35 * f, 6.4, trim)
        horn(s, f * 11.6, 14.4, -9.0, 180 - 35 * f, 5.0, trim)
    s.box((0, 13.6, 0.2), (26, 1.4, 21.6), trim)
    for k in range(5):
        s.hull([(-9 + 4.5 * k + p, y, z) for p, y, z in ((-0.7, 14, 10.4), (0.7, 14, 10.4), (-0.7, 15.4, 10.6), (0.7, 15.4, 10.6), (0, 16.2, 13.4))], DARK)  # spikes over the mouth
    with s.at(e * 7.6, 0, -4.4):  # forge stack
        s.lathe([(5.6, 0), (5.0, 9), (4.2, 15), (3.0, 22), (2.4, 31), (3.4, 33.4), (3.2, 35.4), (2.0, 35.4), (1.8, 33)], (CLAY, EARTH, CLAY, EARTH, DARK, DARK, DARK, DARK), 9)
        for y, q in ((17.6, 4.1), (24.4, 3.2)):
            s.ring((0, y, 0), q, 0.7, BRONZE, 9)
        for k in range(4):
            horn(s, math.sin(k * 1.571) * 2.7, 34.4, math.cos(k * 1.571) * 2.7, k * 90, 4.2, DARK)
    s.hang("SW_SMOKE", (e * 7.6, 35, -4.4))
    with s.at(e * 7.2, 0.8, 1.6):  # hearth under a hood
        s.box((0, 1.5, 0), (6, 3, 5), STONES[2], top=0.94)
        s.box((0, 3.1, 0.2), (4.4, 0.5, 3.6), DARK)
        s.hull([(p * w, y, q) for y, w, a, b in ((8, 3.4, -2.2, 2.9), (12.8, 1.6, -2.2, 0.6)) for p in (-1, 1) for q in (a, b)], BRONZE)
        s.hang("SW_FORGE_FIRE_GLOW", (0, 3.3, 0.3))
    with s.at(e * 1.8, 0.8, 5.0, 20 * e):  # anvil
        s.lathe([(1.5, 0), (1.2, 1.8)], WOOD, 8)
        s.hull([(x, y, z) for x, y, w in ((-1.5, 3.4, 0.7), (-1.5, 2.6, 0.7), (1.2, 2.6, 0.7), (1.2, 3.4, 0.7), (2.8, 3.3, 0.1)) for z in (-w, w)], 0x54453C)
        s.box((0, 2.2, 0), (1.4, 1.0, 1.1), 0x54453C)
    with s.at(-e * 6, 14.4, -4.5):  # roof store
        s.box((0, 2.3, 0), (5, 4.6, 5), WOOD_LIGHT).box((0, 4.7, 0), (5.3, 0.5, 5.3), WOOD)
    with s.at(yaw=-90 * e), s.at(0, 0, 12.8):
        torons(s, ((-4, 4.4), (1, 8.6)))
    for x in (-2.1, 2.1):
        s.beam((x - e * 5, 13.8, 9.8), (x - e * 5, 21.4, 10.6), 0.6, WOOD)
    with s.at(yaw=180):
        for x in (-6, 6):
            with s.at(x, 4.6, 10.0):
                slot(s, 2.6, 3.2, frame=trim, plain=True)
        with s.at(0, 0, 10):
            s.worn(((0, 3), (9, 9)), (CLAY, EARTH, ROSE), 5)
    return s


def vaults(wall, trim, seed):
    """Weavers and stores: three long pointed vaults side by side, drying frames across their backs."""
    s = Host()
    foot(s, 30, 24, 4)
    for k, (x, up) in enumerate(((-9.8, 0), (0, 3.4), (9.8, 0))):
        path = [(-4.9, 0), (-5.0, 7 + up), (-3.8, 11.4 + up), (-1.8, 14.4 + up), (0, 15.6 + up), (1.8, 14.4 + up), (3.8, 11.4 + up), (5.0, 7 + up), (4.9, 0)]
        z1 = 11.6 if k == 1 else 10.4
        n = len(path)
        pts = [(x + p, y, z) for z in (-11.6, z1) for p, y in path]
        s.solid(pts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], [wall, wall, ROSE, SHADE, SHADE, ROSE, wall, wall, FOOT, wall, wall])
        for z in (z1, -11.6):  # a proud pointed rib at each end, and one between
            for (a, b), (c, d) in zip(path[:-1], path[1:]):
                q = 1.12
                s.hull([(x + u * f, v * g, w) for u, v in ((a, b), (c, d)) for f, g in ((0.98, 0.99), (q, 1.05)) for w in (z - 0.8, z + 0.7)], trim)
        s.hull([(x + p, y + up, z1 + q) for p, y, q in ((-0.7, 15.6, -0.6), (0.7, 15.6, -0.6), (0, 17, 1.2), (0, 20.6, 2.6), (0, 15.4, 1.0))], CRIMSON)
        with s.at(x, 0.6, z1):
            if k == 1:
                doorway(s, "SW_DOOR_TEAL", frame=trim, k=1.05, trim=CRIMSON)
                with s.at(0, 12.6, 0):
                    slot(s, 1.6, 1.6, 1.0, frame=trim, plain=True, lit=True)
            else:
                with s.at(0, 3.6, 0):
                    slot(s, 3.2, 4, 2.4, frame=trim, lit=True)
        with s.at(x, 6, -11.6, 180):
            slot(s, 2.4, 3.4, frame=trim, plain=True)
    for e in (-1, 1):
        with s.at(yaw=90 * e), s.at(0, 0, 14.7):
            torons(s, ((-6, 4.4), (0, 4.4), (6, 4.4)), 2.2)
            for x in (-3, 3):
                s.box((x, 2, 0.6), (2.6, 7, 2.6), STONES[1], top=0.6)
    for z in (-7, 2):  # drying frames
        for x in (-10.4, 10.4):
            s.beam((x, 13, z), (x * 1.1, 26, z), 0.9, WOOD, 5)
            s.hull([(x * 1.1 + p, y, z + q) for p, y, q in ((-0.4, 25.6, -0.4), (0.4, 25.6, -0.4), (0, 25.6, 0.5), (0, 28.4, 0))], BRASS)
        s.beam((-12.6, 25, z), (12.6, 25, z), 0.6, WOOD_LIGHT)
    s.hang("SW_DYED_CLOTH_A", (-5.4, 24.8, -7)).hang("SW_DYED_CLOTH_B", (5.4, 24.8, -7)).hang("SW_DYED_CLOTH_B", (-5.4, 24.8, 2)).hang("SW_DYED_CLOTH_A", (5.4, 24.8, 2))
    return s


def shrine():
    """Four horned legs over an everlasting flame, under one great spire."""
    s = Host()
    s.box((0, -1.2, 0), (21, 4, 21), STONES[1], top=0.94).box((0, 1.2, 0), (17.6, 1.6, 17.6), STONES[0], top=0.96)
    for a in range(0, 360, 90):
        with s.at(yaw=a):
            s.box((0, 0.2, 10.4), (6, 1.6, 2.6), CLAY)
            with s.at(yaw=45), s.at(0, 0, 9.2):
                s.hull([(x * w, y, z) for y, w, p, q in ((1.4, 2.0, -2.4, 2.2), (17, 1.3, -5.2, -1.6)) for x in (-1, 1) for z in (p, q)], CREAM)
                s.box((0, 5, 1.0), (4.0, 1.0, 3.4), CRIMSON)
                horn(s, 0, 16.4, -2.2, 0, 8.0, WHITE)
            portal_ = [(4.6 * (1 - t ** 1.8), 10 + 5 * t) for t in np.linspace(0, 1, 4)]
            for e in (-1, 1):
                for (p, y), (q, v) in zip(portal_, portal_[1:]):
                    s.hull([(e * u, w, z) for u, w in ((p, y), (q, v), (p, 17.4), (q, 17.4)) for z in (3.8, 5.6)], ROSE)
            with s.at(0, 17.8, 5.5):
                tile_band(s, 9.6, 0, 0, 5, 2.0, (SAFFRON, CRIMSON))
    s.box((0, 18.6, 0), (12.4, 1.4, 12.4), WHITE)
    spire(s, 0, 20.4, 0, 5.4, 17, TURQUOISE, TURQUOISE_DARK, 12)
    s.lathe([(2.6, 2), (1.4, 3), (1.4, 4.4), (2.8, 5.8), (2.8, 6.2), (1.8, 6.2)], (BRONZE, BRONZE, BRASS, BRASS, DARK), 9)
    return s.hang("SW_FORGE_FIRE_GLOW", (0, 6, 0), 0, 1.15)


def watchtower():
    """Guard post: a splayed timber cage on a stone drum, spiked, with a brazier and a bell."""
    s = Host()
    s.lathe([(9.6, -4), (9.0, 1.5), (8.2, 2.2), (6.8, 14), (7.8, 15.4), (7.8, 16.6)], (FOOT, STONES[1], ROSE, WHITE, WHITE), 10)
    with s.at(0, 0.5, 7.9):
        s.box((0, 5, -2.4), (8, 10, 5), ROSE, top=0.9)
        doorway(s, "SW_DOOR_RED", frame=WHITE, k=0.85, trim=CRIMSON)
    for k in range(10):
        with s.at(yaw=36 * k):
            s.hull([(p, y, z) for p, y, z in ((-0.6, 16, 7), (0.6, 16, 7), (-0.6, 16.6, 7.6), (0.6, 16.6, 7.6), (0, 18.6, 10.2))], DARK)
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s.beam((x * 3.6, 16, z * 3.6), (x * 5.4, 34, z * 5.4), 1.4, WOOD, 5)
        s.beam((x * 3.8, 19, z * 3.8), (-x * 4.6, 27, z * 4.6), 0.6, WOOD_LIGHT)
    s.box((0, 27.4, 0), (12.6, 1.0, 12.6), WOOD)
    for a in range(0, 360, 90):
        with s.at(yaw=a):
            s.box((0, 29.6, 5.6), (10, 1.6, 0.5), CRIMSON)
            s.box((0, 24.6, 5.0), (3, 0.9, 0.9), WOOD)
    s.hip(11.4, 11.4, 10, CRIMSON, 2.6, 0.08, 34, WOOD)
    s.lathe([(0.9, 43.4), (0.3, 45), (0.04, 49)], BRASS, 6)
    for y in (4.5, 9, 13.5, 18.5, 23):  # rungs up the back
        s.box((0, y, -8.2 + y * 0.12 if y < 15 else -4.6), (4.4, 1.2, 3.0), WOOD if y != 9 else WOOD_LIGHT)
    s.hang("SW_BRAZIER_FIRE_GLOW", (0, 28.4, 0), 0, 0.8)
    s.lathe([(0.6, 27.8), (1.5, 28.6), (1.7, 29.2), (1.1, 29.2)], (DARK, BRONZE, DARK), 8)
    return s


def gate():
    """Town gate across the road, 44 clear: two horned towers, a pointed span with a walk on top, teeth drawn up in the arch."""
    s = Host()
    for e in (-1, 1):
        with s.at(e * 28.5):
            mass(s, 14, 34, 16, ROSE, WHITE, lean=0.76, deep=7, horns=0, points=1, seed=20 + e)
            s.box((0, 24, 0), (12.6, 1.4, 14.2), CRIMSON)
            for f in (-1, 1):
                horn(s, e * 1.4, 34.6, f * 4.2, 90 * e + 20 * f * e, 15, CREAM)
            with s.at(yaw=90 * e), s.at(0, 0, 6.6):
                torons(s, ((-3, 4.6), (2.6, 9.4), (-3, 14.2), (2.6, 19), (-2.4, 23.8), (2.2, 28.6)), 3.0, 1.5)
            for a in (0, 180):
                with s.at(yaw=a):
                    s.hang("SW_LONG_BANNER", (0, 22.6, 8.4), 0, 1.25)
                    with s.at(0, 26.6, 6.6):
                        slot(s, 2.4, 3.4, frame=WHITE, plain=True, lit=True)
            s.lathe([(0.9, 35), (2.4, 37), (2.7, 38), (1.8, 38)], (BRONZE, BRONZE, DARK), 9)
            s.hang("SW_BRAZIER_FIRE_GLOW", (0, 37, 0), 0, 1.4)
    portal(s, 22, 15, 12, 31, -4, 4, ROSE, (WHITE, CRIMSON), None, 7)
    s.box((0, 31.4, 0), (46, 1.2, 9.4), WHITE)
    for k in range(7):
        for f in (-1, 1):
            s.box((-18 + 6 * k, 33, f * 4), (3.4, 2.6, 1.4), CREAM, top=0.45)
    for f in (0, 180):
        with s.at(yaw=f), s.at(0, 0, 4.2):
            s.hull([(x, y, z) for x, y in ((-4, 34), (4, 34), (5, 38), (0, 43), (-5, 38)) for z in (-3.6, 0.2)], ROSE)
            tile(s, 0, 37.6, 0.1, 3.0, SAFFRON, 0.9)
            tile(s, 0, 37.6, 0.7, 1.4, CRIMSON, 0.7)
    return s.hang("SW_GATE_TEETH", (0, 27, 0))


def sunspire():
    """The Sun Spire: a leaning ribbon of steps winds up it to a horned gallery; a bladed sun turns on top."""
    s = Host()
    s.box((0, -1.4, 0), (26, 4.4, 26), STONES[1], top=0.93).box((0, 1.6, 0), (21, 2, 21), STONES[0], top=0.95)
    rows = [(9.2, 2), (8.0, 8), (7.2, 9), (6.2, 30), (6.8, 31), (6.8, 33), (5.8, 34), (5.0, 56), (5.6, 57), (5.6, 59), (4.7, 60), (4.2, 78), (7.2, 82), (7.2, 84)]
    turned(s, rows, lambda k, j: (STONES[0], WHITE, (CREAM, SHADE)[j % 2], WHITE, CRIMSON, WHITE, (CREAM, ROSE)[j % 2], WHITE, TURQUOISE, WHITE, (CREAM, SHADE)[j % 2], WHITE, CRIMSON)[k], 12)
    for k in range(22):
        a, y = math.radians(90 + 34 * k), 5 + 3.4 * k
        q = np.interp(y, [r[1] for r in rows], [r[0] for r in rows])
        with s.at(0, y, 0, math.degrees(a)):
            s.hull([(x * w, u, z) for x in (-1, 1) for u, w, z in ((0, 2.6, q - 0.8), (0, 2.9, q + 3.6), (-0.9, 2.6, q - 0.8), (-0.9, 2.9, q + 3.6), (-3.0, 1.0, q - 0.8))], (CLAY, ROSE)[k % 2])
    for k in range(6):
        a = k * math.pi / 3
        horn(s, math.sin(a) * 6.4, 83.6, math.cos(a) * 6.4, k * 60, 9.0, WHITE)
        s.beam((math.sin(a) * 3.6, 84, math.cos(a) * 3.6), (math.sin(a) * 3.6, 91, math.cos(a) * 3.6), 0.9, WOOD, 5)
    s.lathe([(4.6, 91), (4.9, 92), (3.0, 95), (1.4, 99), (0.9, 104)], (BRONZE, TURQUOISE, TURQUOISE_DARK, BRASS), 10)
    s.lathe([(1.2, 84), (2.0, 86), (1.4, 86)], BRONZE, 8)
    with s.at(0, 2.6, 8.6):
        s.box((0, 4.4, -1.4), (8, 9.4, 4.4), CREAM, top=0.85)
        with s.at(0, 0, 0.6):
            doorway(s, "SW_DOOR_RED", k=0.85, trim=CRIMSON)
    for k, a in enumerate((0, 120, 240)):
        with s.at(yaw=a):
            s.hang("SW_LONG_BANNER", (0, 55, 6.2), 0, 1.3)
    return s.hang("SW_BRAZIER_FIRE_GLOW", (0, 85.6, 0), 0, 1.1).hang("SW_SUN", (0, 107, 0))


def sun():
    """Bladed brass sun, 13 across the arms; turns about its own Z."""
    s = Work()
    s.lathe([(3.0, -0.8), (3.9, -0.3), (3.9, 0.3), (3.0, 0.8)], (SAFFRON, BRASS, SAFFRON), 12)
    s = Work().add(s)
    v = [(x, z, -y) for x, y, z in s.verts]
    s.verts = v
    for k in range(12):
        a, long = k * math.pi / 6, 7.4 if k % 2 == 0 else 5.4
        c, d, w = math.cos(a), math.sin(a), 0.95 if k % 2 == 0 else 0.6
        s.hull([(c * q - d * p, d * q + c * p, z) for q, p, z in ((3.5, -w, 0), (3.5, w, 0), (3.6, 0, 0.6), (3.6, 0, -0.6), (long, 0.9 * w, 0))], CRIMSON if k % 2 else BRASS)
    return s


def mast():
    """Hawk mast: a raked pole with fighting pennons and a tethered kite that circles above the potters."""
    s = Host()
    s.lathe([(4.4, -3), (3.8, 1.6), (2.4, 2.8), (1.6, 5)], (STONES[0], STONES[1], CLAY), 9)
    tube(s, [(0, 2, 0), (0.4, 22, 0), (0.2, 44, 0), (0, 62, 0)], [1.5, 1.2, 0.95, 0.6], WOOD, 7)
    for y, w in ((20, 7), (38, 5.4), (54, 3.8)):
        s.beam((-w, y + 1.4, 0), (w, y - 1.0, 0), 0.8, WOOD_LIGHT, 5)
        s.lathe([(1.7, y - 1.4), (1.7, y + 1.6)], BRASS, 8, (0.2, 0, 0))
        for e in (-1, 1):
            s.hang("SW_LONG_BANNER", (e * (w - 2), y + (1.4 if e < 0 else -1.0) - 0.6, 0.4), 0, round(w / 7, 2))
    for k in range(4):
        a = k * math.pi / 2 + 0.6
        s.beam((0.2, 40, 0), (math.cos(a) * 13, 0.6, math.sin(a) * 13), 0.22, ROPE)
        s.beam((math.cos(a) * 12.8, -1.4, math.sin(a) * 12.8), (math.cos(a) * 13.4, 2, math.sin(a) * 13.4), 0.8, WOOD_LIGHT)
    return s.hang("SW_HAWK_KITE", (0, 62.4, 0))


def hawk():
    """Kite like a stooping hawk, 24 across, on its line. Origin at the masthead it turns about."""
    s = Work()
    c = np.array((20.0, 14, 0))
    s.beam((0, 0, 0), tuple(c - (0, 0.4, 0)), 0.14, ROPE)
    for e in (-1, 1):  # wings, two cloths each with cut trailing edges
        s.hull([tuple(c + p) for x, y, z in ((2.4, 0, 1.0), (0.4, 1.6, 6.4), (-2.2, 0.4, 5.4), (-2.0, -0.4, 1.0)) for p in ((x, y, e * z), (x, y + 0.3, e * z))], CRIMSON)
        for k in range(4):
            s.hull([tuple(c + p) for x, y, z in ((1.0 - 0.9 * k, 1.5 - 0.2 * k, 6.0), (0.2 - 0.9 * k, 1.4 - 0.2 * k, 5.6), (-2.6 - 1.4 * k, 2.6 - 0.8 * k, 12.4 - 1.6 * k)) for p in ((x, y, e * z), (x, y + 0.25, e * z))], (SAFFRON, CRIMSON)[k % 2])
        s.hull([tuple(c + p) for x, y, z in ((-3.4, -0.4, 0.3), (-8.4, -0.8, 2.4), (-6.8, -0.6, 0.2)) for p in ((x, y, e * z), (x, y + 0.25, e * z))], SAFFRON)
    s.hull([tuple(c + p) for p in ((4.6, 0.2, 0), (2.6, 1.1, 0), (2.4, 0, 1.0), (2.4, 0, -1.0), (-3.6, 0.2, 0.4), (-3.6, 0.2, -0.4), (1.5, -1.0, 0))], CREAM)
    return s.hull([tuple(c + p) for p in ((4.4, 0.5, 0.35), (4.4, 0.5, -0.35), (4.5, 0.9, 0), (5.9, -0.7, 0))], BRASS)


def kiln():
    """Bottle kiln with a glowing mouth."""
    s = Host()
    turned(s, [(8.4, -3), (7.8, 1), (7.4, 2), (7.0, 9), (7.5, 10), (5.0, 15.5), (5.5, 16.4), (2.8, 22), (3.4, 23.4), (3.2, 25), (2.0, 25), (1.8, 22)], lambda k, j: (FOOT, FOOT, (CLAY, ROSE, EARTH)[(j * 5 + k) % 3], WHITE, (CLAY, EARTH)[(j + k) % 2], WHITE, (CLAY, EARTH)[j % 2], DARK, DARK, DARK, DARK)[k], 12)
    with s.at(0, 0, 7.2):
        s.box((0, 3.6, -1.6), (8.6, 8.4, 4), STONES[1], top=0.75)
        with s.at(0, 0.8, 0.2):
            s.arch(4, 3.4, 2.2, 1.0, 0.9, CLAY, fill=DARK, point=1.8, n=3)
            s.hang("SW_FORGE_FIRE_GLOW", (0, 0.2, 0.9), 0, 0.62)
    for k in range(5):
        s.box((math.cos(k * 1.2 + 2.0) * 8.6, 2.0 + 1.0 * k, -math.sin(k * 1.2 + 2.0) * 8.0), (2.0, 1.4, 2.0), STONES[k % 4], yaw=k * 40)
    return s.hang("SW_SMOKE", (0, 25, 0))


# ---------------------------------------------------------------- street pieces
def low_wall(seed):
    """Eight studs of thick mud wall with a slab to jump from."""
    s, r = Work(), np.random.default_rng(seed)
    s.hull([(e * x, y, f * z) for x, y, z in ((4.4, -3, 1.5), (4.1, 3.6, 0.95)) for e in (-1, 1) for f in (-1, 1)], (ROSE, CREAM)[seed % 2])
    for k in range(3):
        s.box((-2.8 + 2.8 * k, 3.9 + r.uniform(-0.2, 0.3), 0), (2.7, 0.9, 2.5), CLAY, yaw=r.uniform(-3, 3), top=0.93)
    for e in (-1, 1):
        s.box((e * 4.4, 1.6, 0), (2.2, 7.4, 2.6), WHITE, top=0.85)
        s.hull([(e * 4.4 + p, y, q) for p, y, q in ((-0.9, 5.2, -1.0), (0.9, 5.2, -1.0), (0.9, 5.2, 1.0), (-0.9, 5.2, 1.0), (0, 7.4, 0))], CRIMSON)
    return s.rock((1.6, 0.2, 1.7), (2.2, 1.6, 1.8), STONES[0], seed, 9)


def fence():
    s = Work()
    for x in (-4.6, 4.6):
        s.hull([(x + p, y, q) for p, y, q in [(a, v, b) for a in (-0.6, 0.6) for b in (-0.6, 0.6) for v in (-2, 5.4)] + [(0, 7.2, 0)]], WOOD)
    for y in (2.0, 4.3):
        s.beam((-5.6, y + 0.2, 0.2), (5.6, y - 0.2, 0.2), 0.75, WOOD_LIGHT)
    return s.beam((-4.4, 0.8, -0.3), (4.4, 4.8, -0.3), 0.55, WOOD)


def crates():
    """Climbing stack: 4.6, then 9.2."""
    s = Work()
    s.crate((-2.4, 0, 0), 4.6, WOOD_LIGHT, WOOD, 4).crate((2.6, 0, 0.6), 4.4, ROPE, WOOD, -9).crate((-1.8, 4.6, -0.2), 4.5, WOOD_LIGHT, DARK, 14)
    return s.barrel((3.4, 0, 4.6), 1.5, 3.4, WOOD, BRONZE)


def seat():
    s = Work()
    for e in (-1, 1):
        s.box((e * 2.8, 0.7, 0), (1.2, 2.6, 2.4), STONES[1], top=0.85)
    s.box((0, 2.1, 0), (7.6, 0.6, 2.6), WOOD_LIGHT)
    return s.box((0, 2.5, 0), (4.2, 0.3, 2.7), CRIMSON)


def signpost():
    s = Work()
    s.beam((0, -1.5, 0), (0.4, 11, 0), 1.1, WOOD, 6)
    s.box((0, 0.3, 0), (2.6, 1.4, 2.6), STONES[0], top=0.75)
    for y, a, c in ((9.4, 25, CRIMSON), (7.4, 200, CREAM), (5.4, 110, SAFFRON)):
        with s.at(0.2, y, 0, a):
            s.hull([(x, q, z) for x, q in ((-1, -0.75), (-1, 0.75), (4.2, 0.85), (5.6, 0), (4.2, -0.85)) for z in (0.45, 0.8)], c)
    return s


def board():
    """Notice board; papers are slots."""
    s = Host()
    for e in (-1, 1):
        s.box((e * 5, 4.2, 0), (1.3, 11, 1.3), WOOD, top=0.8)
        horn(s, e * 5, 9.4, 0, 90 * e, 3.4, CREAM)
    for k in range(4):
        s.box((0, 3.2 + 1.5 * k, 0), (9.4, 1.4, 0.5), (WOOD_LIGHT, WOOD)[k % 2])
    return s.hull([(x, y, z) for x, y, z in ((-6.2, 9, 1.8), (6.2, 9, 1.8), (-6.2, 9, -1.4), (6.2, 9, -1.4), (-5.4, 11, 0), (5.4, 11, 0))], CRIMSON)


def chest():
    s = Host()
    s.box((0, 1.1, 0), (4.2, 2.2, 2.8), WOOD_LIGHT, top=1.04)
    for x in (-1.6, 1.6):
        s.box((x, 1.1, 0), (0.6, 2.3, 3.0), BRONZE)
    return s.hang("SW_CHEST_LID", (0, 2.2, -1.4))


def chest_lid():
    """Hinge along X at the origin, at the back."""
    s = Work()
    s.hull([(x, y, z) for x in (-2.2, 2.2) for y, z in ((0, 0), (0, 2.9), (0.9, 2.5), (1.3, 1.45), (0.9, 0.3))], WOOD)
    for q in (-1.6, 1.6):
        s.hull([(q + x, y, z) for x in (-0.35, 0.35) for y, z in ((-0.02, -0.08), (-0.02, 3.0), (1.0, 2.6), (1.45, 1.45), (1.0, 0.2))], BRONZE)
    return s.box((0, 0.1, 3.0), (0.9, 1.1, 0.4), BRASS)


def plinth():
    s = Host()
    s.box((0, 0, 0), (9, 2.4, 9), STONES[1], top=0.94).box((0, 3.4, 0), (5.6, 4.8, 5.6), CREAM, top=0.86).box((0, 6.2, 0), (6.4, 1, 6.4), WHITE)
    for a in range(0, 360, 90):
        with s.at(yaw=a):
            tile(s, 0, 3.4, 2.55, 1.3, CRIMSON, 0.4)
            horn(s, 2.4, 6.4, 2.4, 45, 2.4, WHITE)
    return s


def bed():
    """Raised garden bed; what grows in it goes in the slots."""
    s = Host()
    s.box((0, 0.7, 0), (12, 3.2, 5), ROSE, top=0.96).box((0, 2.4, 0), (11, 0.4, 4), EARTH)
    for e in (-1, 1):
        s.box((e * 6, 0.9, 0), (1.4, 4.4, 5.6), WHITE, top=0.88)
    for k in range(3):
        s.hang("SW_ALOE", (-3.6 + 3.6 * k, 2.5, 0.2 * (k - 1)), 50 * k, 1.5)
    return s


def dummy():
    """Post for a training dummy; the body is its own piece and rocks."""
    s = Host()
    s.box((0, 0.3, 0), (4.4, 1.2, 4.4), WOOD, top=0.8)
    s.beam((0, 0.4, 0), (0, 3.6, 0), 0.9, WOOD, 6)
    return s.hang("SW_DUMMY_BODY", (0, 2.6, 0))


def dummy_body():
    s = Work()
    s.lathe([(0.9, 0.4), (1.5, 1.6), (1.7, 3.4), (0.7, 4.2)], (STRAW, ROPE, STRAW), 8)
    s.lathe([(0.6, 4.2), (1.1, 5.0), (0.9, 6.1), (0.2, 6.6)], STRAW, 8)
    s.beam((-3.2, 3.6, 0), (3.2, 3.4, 0), 0.8, WOOD_LIGHT, 6)
    s.hull([(x, y, z) for x, y in ((-1.1, 3.3), (1.1, 3.3), (0, 1.3)) for z in (1.2, 1.9)], CRIMSON)
    for e in (-1, 1):
        s.hull([(e * 0.6, 5.8, 0.3), (e * 1.0, 5.4, 0.3), (e * 0.9, 5.7, -0.3), (e * 1.9, 7.6, 0)], CREAM)
    return s


def vat(color):
    """Dye vat; the dye is its own surface."""
    s = Host()
    s.lathe([(3.4, -1), (3.8, 1), (3.6, 3.4), (4.0, 3.6), (4.0, 4.2), (3.1, 4.2), (3.0, 3.2)], (CLAY, ROSE, WHITE, WHITE, WHITE, EARTH), 11)
    s.beam((2.2, 3.4, 1.2), (4.6, 8.6, 2.6), 0.4, WOOD_LIGHT)
    return s.hang("SW_DYE_" + color, (0, 3.6, 0))


def hay():
    s = Work()
    s.lathe([(4.4, -0.5), (4.6, 1.6), (3.6, 4.2), (1.6, 6.4), (0.3, 7.2)], (STRAW, DRY, STRAW, DRY), 9)
    s.beam((0.4, 3, 0), (0.6, 10, 0.3), 0.4, WOOD)
    for k in range(7):
        a = k * 0.9
        s.hull([(math.cos(a) * 4.2 + p, y, math.sin(a) * 4.2 + q) for p, y, q in ((-0.5, 1.6, 0), (0.5, 1.5, 0.3), (0, 0.8, -0.5))] + [(math.cos(a) * 6.2, 0.1, math.sin(a) * 6.2)], STRAW)
    return s


def trough():
    s = Host()
    s.box((0, 1.0, 0), (10, 2.6, 3.6), STONES[0], top=1.05).box((0, 2.35, 0), (9.0, 0.2, 2.6), DARK)
    for e in (-1, 1):
        s.box((e * 4.8, 1.2, 0), (1.2, 3.4, 4.4), CLAY, top=0.9)
    return s.hang("SW_TROUGH_WATER", (0, 2.5, 0))


def grown_parts(t):
    """Pieces that move, open, hang or can be swapped in the grown town."""
    def cloth(name, shape, pivot=(0, 0, 0), anim="Sway"):
        t.mesh(name, shape, solid=False, anim=anim, pivot=pivot)
    for k, shape in stand_ins().items():
        t.mesh("SW_STAND_IN_" + k, shape, solid=False)
    for name, make in (("COUNTER", counter), ("SHELF", shelf), ("SHOP_RACK", rack), ("HOOKS", hooks), ("PEDESTAL", pedestal), ("CHEST_LID", chest_lid)):
        t.mesh("SW_" + name, make())
    t.mesh("SW_TILL", till(), solid=False)
    t.mesh("SW_SIGN", sign(), solid=False)
    for k in SHOPS:
        t.mesh("SW_ICON_" + k, icon(k), solid=False)
    for name, a, b, hem in (("RED", CRIMSON, WHITE, SAFFRON), ("GOLD", SAFFRON, SAFFRON_DARK, CRIMSON), ("TEAL", TURQUOISE_DARK, WHITE, CRIMSON)):
        cloth("SW_BOOTH_CLOTH_" + name, booth_cloth((a, b), hem))
        cloth("SW_HOOD_" + name, hood((a, b) if b != WHITE else (a, mixed(a)), hem))
        cloth("SW_SHOP_AWNING_" + name, awning(18, 5.4, (a, b), 3.0))
        t.mesh("SW_DYE_" + name, pool(3.05, 9, 3, 0.0).lathe([(3.05, -0.2), (3.0, 0.12)], (a, a), 11), solid=False, effect="Water", emit=(0, 0, 0))
    cloth("SW_LONG_BANNER", long_banner())
    cloth("SW_TOP_CLOTH", drape(Work(), (-6.4, 0.4, -6.2), (6.4, 1.8, -6.2), (6.4, 0.2, 6.2), (-6.4, 1.6, 6.2), (CRIMSON, CRIMSON, 0x8E3020), 6, 5, 1.6, 0.08, hem=SAFFRON, scallop=1.2))
    cloth("SW_DOOR_CLOTH", drape(Work(), (-1.9, 0, 0), (1.9, 0, 0), (2.0, -4.8, 0.3), (-1.9, -4.9, 0.2), lambda i, j: SAFFRON if j == 3 else CRIMSON if i % 2 else 0x8E3020, 4, 4, 0.1, 0.18, (0, 0, 1), 0.16))
    for k, c in (("A", (CRIMSON, SAFFRON)), ("B", (TURQUOISE, BLUE))):
        s = Work()
        for i, x in enumerate((-2.6, 2.4)):
            drape(s, (x - 2.2, 0, 0.1), (x + 2.2, 0, 0.1), (x + 2.2, -10 - 2 * i, 0.4), (x - 2.2, -10 - 2 * i, 0.4), (c[i], mixed(c[i])), 4, 5, 0.5, 0.3, (0, 0, 1), 0.16)
        cloth("SW_DYED_CLOTH_" + k, s)
    leaf = Work()
    for k in range(4):
        leaf.box((-0.65 - 1.25 * k, 4.6, 0), (1.2, 9.2 + 0.4 * (k % 2), 0.5), (WOOD, WOOD_LIGHT)[k % 2])
    for y in (1.8, 7.4):
        leaf.box((-2.5, y, 0), (5.1, 0.8, 0.8), BRONZE)
        for k in range(3):
            for e in (-1, 1):
                leaf.hull([(-0.9 - 1.6 * k + p, y + q, e * z) for p, q, z in ((-0.35, -0.3, 0.35), (0.35, -0.3, 0.35), (0, 0.4, 0.35), (0, 0, 1.3))], BRASS)
    t.mesh("SW_KHAN_GATE", leaf)
    teeth = Work()
    for k in range(9):
        x = -14 + 3.5 * k
        up = 11 * (1 - (abs(x) / 22) ** 0.56)
        teeth.hull([(x + p, y + up - 11, q) for p, q in ((-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)) for y in (4.2, -4)] + [(x, up - 17.6, 0)], BRONZE)
    teeth.beam((-15, -9.6, 0), (15, -9.6, 0), 0.9, BRONZE)
    t.mesh("SW_GATE_TEETH", teeth)
    cloth("SW_SUN", sun(), anim="Roll")
    cloth("SW_HAWK_KITE", hawk(), anim="Spin")
    fire = Work()
    for k in range(7):
        flame(fire, (math.cos(k * 0.9) * 1.3, 0, math.sin(k * 0.9) * 1.0), 2.6 + 0.8 * (k % 3), 0.75, FIRE[k % 2], (0.14, 0.12), 5)
    flame(fire, (0, 0.2, 0), 5.2, 0.95, FIRE[1], (0.12, 0.1), 5)
    flame(fire, (0.4, 0.2, 0.7), 3.6, 0.6, FIRE[2], (0.1, 0.14), 5)
    for name in ("SW_FORGE_FIRE_GLOW", "SW_BRAZIER_FIRE_GLOW"):
        t.mesh(name, fire, solid=False, anim="Flicker", effect="Fire", emit=(0, 1.6, 0))
    t.mesh("SW_SMOKE", Work().lathe([(1.5, -0.3), (1.6, 0.2), (0.3, 0.3)], DARK, 7), solid=False, effect="Smoke", emit=(0, 1, 0))
    cloth("SW_DUMMY_BODY", dummy_body())
    t.mesh("SW_TROUGH_WATER", Work().box((0, 0, 0), (8.8, 0.2, 2.5), WATERS[0]), solid=False, effect="Water", emit=(0, 0, 0))


def long_banner():
    """War banner with a plain field, hung by its top bar at the origin: 3.6 wide, 13 long, cut to a point."""
    s = Work()
    s.beam((-2.4, 0, 0), (2.4, 0, 0), 0.5, BRONZE, 5)
    for e in (-1, 1):
        s.hull([(e * 2.2, 0.3, 0.25), (e * 2.2, -0.3, 0.25), (e * 2.2, 0, -0.35), (e * 3.4, 0.7, 0)], BRASS)
    drape(s, (-1.9, -0.2, 0.1), (1.9, -0.2, 0.1), (1.9, -10.4, 0.3), (-1.9, -10.4, 0.3), lambda i, j: SAFFRON if j in (0, 6) else CRIMSON if i % 3 else 0x9C3522, 4, 7, 0.4, 0.24, (0, 0, 1), 0.2)
    return s.hull([(x, y, z) for x, y in ((-1.9, -10.3), (1.9, -10.3), (0, -13.6)) for z in (0.25, 0.5)], CRIMSON)


# ---------------------------------------------------------------- against the walls
def drift(seed, long, wide, high):
    """Sand blown against a wall that runs along X at z = 0: steep behind, a long uneven toe in front."""
    s, r, n = Work(), np.random.default_rng(seed), 9
    rows = [[], [], [], []]
    for k in range(n + 1):
        t = k / n
        up = math.sin(math.pi * t) ** 0.7 * r.uniform(0.75, 1.1)
        x = (t - 0.5) * long
        rows[0].append((x * 0.94, -1.6, -0.8))
        rows[1].append((x * 0.9, high * up - 0.25, -0.3))
        rows[2].append((x * 0.96, high * 0.5 * up * r.uniform(0.8, 1.1) - 0.25, wide * 0.42 * (0.5 + up / 2)))
        rows[3].append((x, -1.0, wide * (0.35 + 0.65 * up)))
    m = n + 1
    faces, tones = [], []
    for j in range(4):
        for k in range(n):
            a, b, c, d = j * m + k, j * m + k + 1, (j + 1) % 4 * m + k + 1, (j + 1) % 4 * m + k
            faces += [(a, b, c), (a, c, d)] if (j + k) % 2 else [(a, b, d), (b, c, d)]
            tones += [SANDS[r.integers(3)] for _ in (0, 1)]
    ends = [tuple(j * m for j in range(4)), tuple(j * m + n for j in range(4))]
    return s.solid([p for row in rows for p in row], faces + ends, tones + [SANDS[0]] * 2)


def rubble(seed):
    """Fallen bricks and field stones, half sunk, for a corner."""
    s, r = Work(), np.random.default_rng(seed)
    for k in range(5):
        a, q, w = r.uniform(0, 6.3), 2.9 * math.sqrt(r.uniform(0.02, 1)), r.uniform(0.9, 2.3) * (1.2 if k == 0 else 1)
        if k % 3 == 2:
            s.box((math.cos(a) * q, 0.12, math.sin(a) * q), (1.5, 0.8, 0.9), (CLAY, ROSE)[k % 2], yaw=r.uniform(0, 180), pitch=r.uniform(-16, 16), roll=r.uniform(-14, 14))
        else:
            s.rock((math.cos(a) * q, w * 0.12, math.sin(a) * q), (w * 1.2, w * 0.9, w), STONES[r.integers(4)], seed * 10 + k, 10)
    return s


def scrub(seed):
    """Dry grass and a low grey bush that grow in the lee of a wall."""
    s, r = Work(), np.random.default_rng(seed)
    for k in range(16):
        a, q = r.uniform(0, 6.3), 1.7 * math.sqrt(r.uniform(0.01, 1))
        c, d, h = math.cos(a), math.sin(a), r.uniform(1.1, 2.6)
        x, z, w = c * q, d * q, 0.17
        s.solid([(x - d * w, -0.5, z + c * w), (x + d * w, -0.5, z - c * w), (x + c * w, -0.5, z + d * w), (x + c * h * 0.4 + 0.2 * h, h, z + d * h * 0.4)], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], (DRY, STRAW, 0x93824F)[k % 3])
    for k, (x, z, w) in enumerate(((1.6, 0.5, 1.9), (2.4, -0.7, 1.4))):
        s.rock((x, w * 0.3, z), (w, w * 0.95, w), (0x8A8A5C, 0x7B7D52, 0x9A9667)[k], seed + k, 12)
    return s


def floor():
    """Square: smaller slabs round a tiled eight-pointed star."""
    s = paving(44, (0xCBAF7F, 0xBD9C6D, 0xBE8B66, 0xC6A676, 0xB4935F), 0x96683F, 5, stone=5.6, gaps=0.34)
    s.lathe([(11.8, 0), (11.7, 0.62), (11.2, 0.66)], (WHITE, SHADE), 32)
    r = np.random.default_rng(3)
    for k in range(32):
        a0, a1 = 2 * math.pi * k / 32 + 0.012, 2 * math.pi * (k + 1) / 32 - 0.012
        wedge(s, 9.5, 11.0, a0, a1, 0.3, 0.74, (TURQUOISE, SHADE, TURQUOISE_DARK, SHADE)[k % 4])
    for k in range(8):
        a, b = 2 * math.pi * k / 8, 2 * math.pi / 16
        for e in (-1, 1):  # each point is two halves in two tones
            s.hull([(q * math.cos(t), y, q * math.sin(t)) for q, t in ((9.0, a), (4.6, a + e * b), (3.0, a)) for y in (0.3, 0.77)], (SAFFRON_DARK, CLAY)[e > 0])
        s.hull([(q * math.cos(t), y, q * math.sin(t)) for q, t in ((9.2, a + 0.075), (9.2, a + 2 * b - 0.075), (4.85, a + b)) for y in (0.3, 0.73 + 0.02 * r.uniform())], TURQUOISE_DARK if k % 2 else TURQUOISE)
    return s.lathe([(2.8, 0.3), (2.8, 0.78), (1.6, 0.8)], (WHITE, BRASS), 16)


def parts(t):
    """Everything that hangs on something else. Leaves of doors and shutters and wheels stay still until the game turns them."""
    def cloth(name, shape, pivot=(0, 0, 0), anim="Sway"):
        t.mesh(name, shape, solid=False, anim=anim, pivot=pivot)
    for name, color in (("BLUE", BLUE), ("TEAL", TURQUOISE_DARK), ("RED", CRIMSON)):
        t.mesh(f"SW_DOOR_{name}", door_leaf(color))
    t.mesh("SW_SHUTTER", shutter(), solid=False)
    t.mesh("SW_WAGON_WHEEL", wheel())
    t.mesh("SW_LANTERN_GLOW", lantern_glow(), solid=False, anim="Flicker", effect="Lamp", emit=(0, 0, 0))
    t.mesh("SW_CHIMNEY", chimney(), effect="Smoke", emit=(0, 5.6, 0))
    cloth("SW_ALOE", aloe(), anim="Foliage")
    cloth("SW_VINE", vine(), (0, 1.5, 0), "Foliage")
    cloth("SW_BANNER", banner())
    cloth("SW_FLAT_HOUSE_SHADE", drape(Work(), (-0.6, -0.5, -7), (9.4, 0.7, -7.2), (9.4, -0.5, 7.8), (1.2, 0.5, 7.8), (SAFFRON, SAFFRON_DARK), 8, 6, 1.5, 0.08, hem=WHITE, scallop=0.9), (4.4, 0, -7))
    cloth("SW_FLAT_HOUSE_WASHING", washing())
    cloth("SW_ROW_HOUSE_RUG", rug(Work(), 3.6, 6.4, CRIMSON, SAFFRON, BLUE))
    cloth("SW_WIND_HOUSE_AWNING", awning(9.6, 5, (CRIMSON, WHITE)))
    cloth("SW_WIND_HOUSE_LOUVRES", louvres(), (0, 39, 4.42))
    cloth("SW_WIND_HOUSE_VANE", vane(), anim="Spin")
    for k, (a, b, c) in enumerate(((CRIMSON, SAFFRON, BLUE), (TURQUOISE_DARK, WHITE, SAFFRON))):
        cloth(f"SW_ARCADE_HANGING_{'AB'[k]}", rug(Work(), 8.4, 3.0, a, b, c, wave=0.18))
    cloth("SW_CARAVAN_EXCHANGE_AWNING", awning(17, 6, (SAFFRON, WHITE), 3.4))
    cloth("SW_CARAVAN_EXCHANGE_SCALE", scale())
    t.mesh("SW_SPIRAL_WELL_BEACON_GLOW", beacon(), solid=False, anim="Flicker", effect="Fire", emit=(0, 2, 0))
    cloth("SW_SPIRAL_WELL_VALANCE", valance())
    cloth("SW_DOVES", doves(), anim="Spin")
    t.mesh("SW_BASIN_WATER", pool(2.95, seed=2), solid=False, effect="Water", emit=(0, 0, 0))
    t.mesh("SW_BASIN_SPOUT", spout(1.7), solid=False, effect="Flow", emit=(0, -1.6, 0.8))
    t.mesh("SW_WELL_WATER", pool(3.4, seed=5), solid=False, effect="Water", emit=(0, 0, 0))
    cloth("SW_WELL_PULLEY", pulley(), anim="Roll")
    cloth("SW_WELL_BUCKET", bucket())
    cloth("SW_WELL_CLOTH", well_cloth(), (0, 2.5, 0))
    cloth("SW_STALL_CLOTH_A", stall_cloth((TURQUOISE, WHITE), CRIMSON))
    cloth("SW_STALL_CLOTH_B", stall_cloth((SAFFRON, SAFFRON, SAFFRON_DARK), WHITE))
    cloth("SW_SHADE_CLOTH_A", shade_cloth(0, (SAFFRON, SAFFRON, SAFFRON_DARK), WHITE))
    cloth("SW_SHADE_CLOTH_B", shade_cloth(1, (CRIMSON, CRIMSON, 0x8A3829), WHITE))
    cloth("SW_BUNTING_FLAGS", flags())
    cloth("SW_RUGS_CLOTH", rugs())
    hearth_parts(t)
    grown_parts(t)


def host(t, name, shape, solid=True, seat=None):
    """Adds the mesh, its lit panes, and everything hung on it."""
    if shape.panes.faces:
        t.mesh(name + "_WINDOWS_GLOW", shape.panes, solid=False, anim="Flicker", effect="Glow")
        shape.hung.append((name + "_WINDOWS_GLOW", (0, 0, 0), 0, 1.0))
    t.mesh(name, shape, solid, seat=seat)
    for h in shape.hung:
        t.fit(name, *h)


class Market(Town):
    """Town whose hosts carry their parts."""

    def host(self, name, shape, solid=True, seat=None):
        host(self.kit, name, shape, solid, seat)
        v = np.array(shape.verts)
        v = v[(v[:, 1] < 9) & (v[:, 1] > -0.8)]
        self.kit.meshes[name]["box"] = (*v.min(0)[[0, 2]].tolist(), *v.max(0)[[0, 2]].tolist())

    def house(self, mesh, u, v, face=(0, 0), seed=0, yaw=None, most=7):
        """A building on the level under its middle, with sand, stones and scrub gathered against its walls: more of it on the
        uphill side and at the corners, none before the door."""
        yaw, r = math.degrees(math.atan2(face[0] - u, face[1] - v)) if yaw is None else yaw, np.random.default_rng(seed)
        self.put(mesh, u, v, yaw=yaw, y=ground(self.x + u, self.z + v))
        a, b, c, d = self.kit.meshes[mesh]["box"]
        spots = []
        for side, (x, z, turned) in enumerate(((c, None, 90), (None, b, 180), (a, None, 270), (None, d, 0))):
            for t in (0.06, 0.3, 0.62, 0.94):
                if side == 3 and 0.1 < t < 0.9:
                    continue
                p = turn((x if x is not None else a + (c - a) * t, 0, z if z is not None else b + (d - b) * t), yaw)
                out = turn((0, 0, 1), yaw + turned)
                rise = ground(self.x + u + p[0] + out[0] * 13, self.z + v + p[2] + out[2] * 13) - ground(self.x + u, self.z + v)
                spots.append((rise + r.uniform(0, 1.5) + (0.8 if t in (0.06, 0.94) else 0), u + p[0], v + p[2], yaw + turned, out, t in (0.06, 0.94)))
        for k, (_, x, z, turned, out, corner) in enumerate(sorted(spots, key=lambda q: -q[0])[:most]):
            piece = ("SW_RUBBLE", "SW_SCRUB")[k % 2] if corner else ("SW_DRIFT_A", "SW_DRIFT_B")[k % 2]
            x, z = x + out[0] * (0.7 if corner else 0.3), z + out[2] * (0.7 if corner else 0.3)
            if self.road(x + out[0] * 3, z + out[2] * 3) > 1:
                self.put(piece, x, z, yaw=turned + (r.uniform(-40, 40) if corner else r.uniform(-4, 4)), check=None, scale=round(r.uniform(0.85, 1.25), 2), sink=0.1)

    def lot(self, k):
        q = self.plan[k]
        return q["x"] - self.x, q["z"] - self.z, q["yaw"], q["wide"], q["deep"]

    def within(self, k, x, z):
        """A point of lot k in the town's own studs; +Z is the street side."""
        u, v, yaw, _, _ = self.lot(k)
        p = turn((x, 0, z), yaw)
        return u + p[0], v + p[2]

    def add(self, k, mesh, x, z, yaw=0, scale=1.0, sink=0.0):
        self.put(mesh, *self.within(k, x, z), yaw=self.lot(k)[2] + yaw, check=None, scale=scale, sink=sink)
        self.taken.append((*self.within(k, x, z), 4))

    def clear(self, u, v, r):
        """Nothing built, planned or already standing within r, and off every street."""
        if self.road(u, v) < r + 0.6 or math.hypot(u, v) < 48:
            return False
        if any(np.hypot(p[:, 0] - u, p[:, 1] - v).min() < r + 3.5 for _, p in self.outlines) or any(math.hypot(a - u, b - v) < r + c for a, b, c in self.taken):
            return False
        return all(math.hypot(a - u, b - v) > r + 7 for a, b in self.doors)

    def quarter(self, k, mesh, extras, seed):
        """A house on lot k, set back to leave a forecourt, with walls along the street and what its people keep outside."""
        _, _, yaw, wide, deep = self.lot(k)
        a, b, c, d = self.kit.meshes[mesh]["box"]
        back = max(-deep / 2 - b, min(0.0, deep / 2 - 2.5 - d))
        u, v = self.within(k, -(a + c) / 2, back)
        self.doors.append(self.within(k, 0, deep / 2))
        self.house(mesh, u, v, yaw=yaw, seed=100 + k, most=4)
        side = wide / 2
        for e in (-1, 1):  # walls either side of the way in
            p = self.within(k, e * (side - 4.4), deep / 2 - 1)
            if side - 8.8 > 6 and self.road(*p) > 2.2 and back + d < deep / 2 - 3.4:
                self.put(f"SW_LOW_WALL_{'AB'[(k + e) % 2]}", *p, yaw=yaw, check=None)
                self.taken.append((*p, 5))
        r = np.random.default_rng(seed)
        room = (side + (c - a) / 2) / 2 + 1.2
        for n, piece in enumerate(extras):
            e = 1 if (n + k) % 2 else -1
            for z in (r.uniform(-4, 4), -deep / 2 + 4, deep / 2 - 7, r.uniform(-deep / 2, deep / 2)):
                p = self.within(k, e * max(room, (c - a) / 2 + 3.2), z)
                if self.clear(*p, 1.2):
                    self.put(piece, *p, yaw=yaw + 90 * e + r.uniform(-25, 25), check=None, sink=0.1)
                    self.taken.append((*p, 4))
                    break

    def streets(self, towns):
        """Lamps on alternate sides every 50 studs; between them benches, palms, jars, crates, posts and pennants."""
        between = ("SW_SEAT", "SW_PALM_C", "SW_POTS", "SW_CRATES", "SW_POLE", "SW_SIGNPOST", "SW_SEAT", "SW_PALM_C", "SW_POLE", "SW_CRATES")
        n = 0
        ways = [(s["half"], np.array(s["points"], float) - (self.x, self.z)) for s in towns["streets"]]
        ways += [(19.5, np.array(p, float)) for p in (((-62, -70), (-120, -131), (-176, -193), (-215, -238)), ((-79, 40), (-142, 72), (-212, 106), (-283, 139), (-346, 166)))]
        for half, pts in ways:
            step = np.hypot(*np.diff(pts, axis=0).T)
            total = np.concatenate([[0], np.cumsum(step)])
            for k, q in enumerate(np.arange(14, total[-1] - 6, 27)):
                for e in ((1, -1) if (k // 2) % 2 else (-1, 1)):
                    p = np.array([np.interp(q, total, pts[:, i]) for i in (0, 1)])
                    way = np.array([np.interp(q + 3, total, pts[:, i]) for i in (0, 1)]) - np.array([np.interp(q - 3, total, pts[:, i]) for i in (0, 1)])
                    way /= np.linalg.norm(way) + 1e-9
                    u, v = p + np.array((-way[1], way[0])) * e * (half + 3.4)
                    if not self.clear(u, v, 1.8):
                        continue
                    yaw = math.degrees(math.atan2(p[0] - u, p[1] - v))
                    piece = "SW_LAMP" if k % 2 == 0 else between[n % len(between)]
                    n += k % 2
                    self.put(piece, u, v, yaw=yaw - (90 if piece == "SW_LAMP" else 0), check=None, sink=0.1)
                    self.taken.append((u, v, 5))
                    break


# Lot, building, what stands beside it. Quarters: smiths in the north, caravans east, the rich row south-east, food street south,
# potters and the poor edge south-west, weavers west.
QUARTERS = (
    (2, "SW_SMITHY_A", ("SW_CRATES", "SW_POTS")), (4, "SW_SHOP_TOOLS", ("SW_CRATES",)), (16, "SW_SMITHY_B", ()), (23, "SW_TOWER_LOFT", ("SW_HAY",)), (24, "SW_SHOP_HIDES", ("SW_POTS",)), (38, "SW_BEEHIVE_B", ("SW_CRATES",)),
    (12, "SW_KHAN_A", ()), (5, "SW_KHAN_B", ()), (18, "SW_KHAN_A", ()), (14, "SW_VAULTS_A", ("SW_CRATES", "SW_HAY")), (21, "SW_VAULTS_B", ("SW_CRATES", "SW_POTS")), (37, "SW_TOWER_SHADE", ("SW_CRATES", "SW_HAY", "SW_POTS")),
    (0, "SW_RIAD_A", ("SW_PALM_C",)), (1, "SW_RIAD_B", ("SW_PALM_C",)), (8, "SW_TOWER_DOME", ("SW_POTS", "SW_PALM_C")), (10, "SW_SHOP_CURIOS", ()), (26, "SW_RIAD_A", ("SW_PALM_C",)), (29, "SW_TOWER_LOFT", ("SW_POTS",)), (32, "SW_RIAD_B", ("SW_PALM_C", "SW_BED", "SW_PALM_C")), (36, "SW_TOWER_DOME", ()),
    (28, "SW_SHOP_SPICE", ("SW_CRATES",)), (35, "SW_TOWER_LOFT", ("SW_POTS", "SW_HAY")), (39, "SW_SHOP_POTIONS", ()), (42, "SW_TOWER_SHADE", ("SW_CRATES",)),
    (19, "SW_SHOP_FOOD", ("SW_CRATES", "SW_PALM_C")), (6, "SW_TOWER_DOME", ("SW_PALM_C", "SW_HAY", "SW_POTS")), (30, "SW_BEEHIVE_A", ("SW_HAY",)), (34, "SW_BEEHIVE_A", ("SW_CRATES", "SW_HAY")), (43, "SW_TOWER_SHADE", ("SW_HAY", "SW_CRATES", "SW_POTS")), (44, "SW_BEEHIVE_A", ("SW_HAY", "SW_POTS")), (46, "SW_BEEHIVE_B", ("SW_HAY",)), (47, "SW_BEEHIVE_B", ("SW_CRATES", "SW_HAY")), (48, "SW_BEEHIVE_A", ("SW_POTS",)),
    (3, "SW_VAULTS_A", ("SW_CRATES", "SW_POTS")), (15, "SW_VAULTS_B", ("SW_POTS", "SW_CRATES")), (9, "SW_SHOP_CLOTH", ("SW_POTS",)), (17, "SW_TOWER_LOFT", ("SW_CRATES",)), (27, "SW_SHOP_ARMOUR", ("SW_CRATES", "SW_POTS")), (31, "SW_TOWER_SHADE", ()), (45, "SW_BEEHIVE_B", ("SW_POTS",)),
)
BOOTHS = ("WEAPONS", "CLOTH", "SPICE", "ARMOUR", "FOOD", "CURIOS", "HIDES", "TOOLS", "POTIONS")


def shops(t):
    """Every shop of the town: booths, shopfronts, smithies, the arcade and the Exchange."""
    kit = t.kit
    for k, kind in enumerate(BOOTHS):
        form, name, color = k % 3, "SW_BOOTH_" + kind, SHOPS[kind][4]
        t.host(name, booth(form), seat="free")
        kit.fit(name, *((f"SW_BOOTH_CLOTH_{color}", (0, 13.0, -4.2)), (f"SW_STALL_CLOTH_{'AB'[k % 2]}", (0, 12, -4)), (f"SW_HOOD_{color}", (0, 13.7, 0)))[form])
        stock(kit, name, kind, pedestal=(9.6, 0, 2.4), sign=((0, 12.9, 7.2), (0, 12.6, 7.2), (0, 14.4, 7.6))[form])
    looks = {"TOOLS": (ROSE, WHITE, "SHADE"), "HIDES": (CREAM, ROSE, "TOWER"), "CURIOS": (WHITE, ROSE, "DOME"), "SPICE": (CREAM, WHITE, "TOWER"), "FOOD": (ROSE, CREAM, "SHADE"), "POTIONS": (WHITE, CREAM, "TOWER"), "CLOTH": (CREAM, WHITE, "DOME"), "ARMOUR": (ROSE, WHITE, "TOWER")}
    for k, (kind, (wall, trim, top)) in enumerate(looks.items()):
        name = "SW_SHOP_" + kind
        t.host(name, shophouse(wall, trim, k + 1, top))
        kit.fit(name, "SW_SHOP_AWNING_" + SHOPS[kind][4], (0, 12.7, 10.3))
        stock(kit, name, kind, 0, 0.75, 5.0, back=-3.5, front=3.3, sign=(0, 19.8, 11.4), big=1.5)
    for name, kind, e in (("SW_SMITHY_A", "WEAPONS", 1), ("SW_SMITHY_B", "ARMOUR", -1)):
        t.host(name, smithy(e, (EARTH, CLAY)[e < 0], (CREAM, WHITE)[e < 0]))
        stock(kit, name, kind, -e * 4.4, 0.75, 4.6, back=-3.6, front=3.4, sign=(-e * 0.6, 20.6, 7.2), big=1.5)
    for k, kind in enumerate(("SPICE", "FOOD", "CLOTH", "POTIONS")):
        stock(kit, "SW_ARCADE", kind, (k - 1.5) * 12.06, 0.8, 1.6, key=f"BAY{k + 1}_", back=-3.4, front=3.0, sign=(0, 15.9, 9.8), big=0.9, people=2)
    for e, kind in ((-1, "ARMOUR"), (1, "CURIOS")):
        stock(kit, "SW_CARAVAN_EXCHANGE", kind, e * 21, 0.2, 13.2, key=("WEST_", "EAST_")[e > 0], back=-1.6, front=2.4, pedestal=(e * 8.6, 0, 1.4), people=2)
    kit.fit("SW_CARAVAN_EXCHANGE", "SW_SIGN", (0, 17.6, 9.4), 0, 1.3)
    kit.fit("SW_CARAVAN_EXCHANGE", "SW_ICON_CURIOS", (0, 14.9, 9.4), 0, 1.3)


def other_slots(kit):
    """Things besides shops whose contents will change."""
    for name in ("SW_LONG_BANNER", "SW_BANNER"):
        kit.show(name, "EMBLEM", (0, -7.4, 0.7), (2.6, 2.6, 0.3), kind="emblem")
    for k in range(3):
        kit.show("SW_BED", f"PLANT_{k + 1}", (-3.6 + 3.6 * k, 2.6, 0), (3, 4, 3), kind="plant")
        for j in range(2):
            kit.show("SW_BOARD", f"PAPER_{3 * j + k + 1}", (-3 + 3 * k, 2.9 + 2.9 * j, 0.35), (2.2, 2.6, 0.2), kind="paper")
    kit.show("SW_CHEST", "INSIDE", (0, 0.5, 0), (3, 2, 2), kind="loot")
    kit.show("SW_PLINTH", "STATUE", (0, 6.7, 0), (5, 9, 5), "SW_STAND_IN_BUST", kind="statue")
    kit.show("SW_ARMS", "KEEPER", (0, 0, 4), (3, 6, 3), kind="stand")
    for k in range(3):
        kit.show("SW_ARMS", f"ARM_{k + 1}", (0, 2.2 + 2.4 * k, 0.8), SIZES["LONG"], ("SW_STAND_IN_BLADE", "SW_STAND_IN_HAMMER")[k % 2], kind="weapon")
        for j, item in enumerate(("BALE", "ROLL")):
            kit.show("SW_WAGON", f"CARGO_{3 * j + k + 1}", (-3.3 + 3.3 * k, 3.9, 1.3 - 2.6 * j), SIZES["WIDE"], "SW_STAND_IN_" + item, kind="cargo")


def grown_meshes(t):
    for name, shape in (("SW_TOWER_SHADE", tower_house(CREAM, ROSE, "SHADE", "SW_DOOR_RED", 31)), ("SW_TOWER_DOME", tower_house(WHITE, ROSE, "DOME", "SW_DOOR_BLUE", 32)), ("SW_TOWER_LOFT", tower_house(ROSE, WHITE, "LOFT", "SW_DOOR_RED", 33)),
                        ("SW_RIAD_A", riad(WHITE, ROSE, TURQUOISE, TURQUOISE_DARK, 41)), ("SW_RIAD_B", riad(ROSE, WHITE, CRIMSON, 0x8E3020, 42)), ("SW_BEEHIVE_A", beehive(51, True)), ("SW_BEEHIVE_B", beehive(52, False)),
                        ("SW_KHAN_A", khan(CREAM, WHITE, (TURQUOISE, TURQUOISE_DARK), 61)), ("SW_KHAN_B", khan(ROSE, CREAM, (SAFFRON, SAFFRON_DARK), 62)), ("SW_VAULTS_A", vaults(CREAM, WHITE, 71)), ("SW_VAULTS_B", vaults(ROSE, CREAM, 72)),
                        ("SW_KILN", kiln()), ("SW_CHEST", chest()), ("SW_PLINTH", plinth()), ("SW_BED", bed()), ("SW_BOARD", board()), ("SW_DUMMY", dummy()), ("SW_TROUGH", trough()), ("SW_ARMS", Host().add(rack())),
                        ("SW_VAT_RED", vat("RED")), ("SW_VAT_GOLD", vat("GOLD")), ("SW_VAT_TEAL", vat("TEAL"))):
        t.host(name, shape)
    for name, shape in (("SW_SHRINE", shrine()), ("SW_WATCHTOWER", watchtower()), ("SW_SUN_SPIRE", sunspire())):
        t.host(name, shape, seat="plot")
    for name, shape in (("SW_GATE", gate()), ("SW_HAWK_MAST", mast())):
        t.host(name, shape, seat="free")
    pole = Host()
    pole.beam((0, -2, 0), (0.3, 20, 0), 1.0, WOOD, 6)
    pole.box((0, 0.3, 0), (2.8, 1.6, 2.8), STONES[0], top=0.75)
    horn(pole, 0.3, 19.6, 0, 90, 4.4, CREAM)
    horn(pole, 0.3, 19.6, 0, -90, 4.4, CREAM)
    t.host("SW_POLE", pole.hang("SW_LONG_BANNER", (0.25, 18.4, 0.9)))
    for name, shape in (("SW_LOW_WALL_A", low_wall(1)), ("SW_LOW_WALL_B", low_wall(2)), ("SW_FENCE", fence()), ("SW_CRATES", crates()), ("SW_SEAT", seat()), ("SW_SIGNPOST", signpost()), ("SW_HAY", hay())):
        t.mesh(name, shape)
    trunk, crown = palm(20, 12, 9, 4, 1)
    t.kit.mesh("SW_PALM_C_CROWN", crown, solid=False, anim="Foliage", pivot=(0, 0, 0))
    t.mesh("SW_PALM_C", trunk)
    t.kit.fit("SW_PALM_C", "SW_PALM_C_CROWN")


def open_lots(t):
    """The seven lots that are not houses."""
    for k, kinds in ((11, ("WEAPONS", "FOOD", "CLOTH", "CURIOS", "SPICE")), (13, ("ARMOUR", "POTIONS", "HIDES", "TOOLS", "SPICE"))):  # two market courts
        for kind, (x, z, yaw) in zip(kinds, ((-9.6, -12.4, 0), (9.6, -12.4, 0), (-16.4, 6, 90), (16.4, 6, 270), (0, 13, 180))):
            t.add(k, "SW_BOOTH_" + kind, x, z, yaw)
        t.add(k, "SW_LAMP", 8.4, 15.4, 200)
        t.add(k, "SW_CHEST", -9.4, 15.0, 30)
    k = 7  # caravan yard
    for x, z, yaw in ((-20.5, -18, 0), (-10, -18.6, 0), (0.6, -18.4, 0), (11, -18.6, 0), (21, -18, 0), (-25, -10, 90), (-25, 1, 90), (-25, 12, 90), (25, -10, 90), (25, 1, 90), (25, 12, 90), (-20, 18, 0), (20, 18, 0), (10, 18.4, 0)):
        t.add(k, "SW_FENCE", x, z, yaw)
    for piece, x, z, yaw in (("SW_SHADE", -10, -7, 0), ("SW_TROUGH", 12, -13, 4), ("SW_HAY", 20, -12, 0), ("SW_WAGON", 14, 2, 70), ("SW_WAGON", -14, 8, 10), ("SW_CRATES", 19, 12, 30), ("SW_SIGNPOST", 3, 18, 0)):
        t.add(k, piece, x, z, yaw)
    k = 20  # potters' yard under the hawk mast
    t.house("SW_KILN", *t.within(k, -12, -6), yaw=t.lot(k)[2], seed=220, most=4)
    t.house("SW_KILN", *t.within(k, 10, -9), yaw=t.lot(k)[2] - 20, seed=221, most=3)
    for piece, x, z, yaw in (("SW_HAWK_MAST", 1, 7, 0), ("SW_POTS", -14, 9, 0), ("SW_POTS", 13, 5, 120), ("SW_CRATES", 17, 13, 10), ("SW_SEAT", -8, 15, 180), ("SW_HAY", 0, -15, 0)):
        t.add(k, piece, x, z, yaw)
    k = 22  # shrine of the flame
    t.house("SW_SHRINE", *t.within(k, 0, -3), yaw=t.lot(k)[2], seed=222, most=4)
    for x, z in ((-15, 13), (15, 13), (-15, -14), (15, -14)):
        t.add(k, "SW_PALM_C", x, z, 40 * x)
    k = 25  # guard post
    t.house("SW_WATCHTOWER", *t.within(k, 0, -4), yaw=t.lot(k)[2], seed=225, most=3)
    t.add(k, "SW_DUMMY", -11, 8, 20), t.add(k, "SW_ARMS", 11, 6, -40), t.add(k, "SW_DUMMY", -12, -2, 60)
    k = 40  # drill yard beside the north gate
    for piece, x, z, yaw in (("SW_DUMMY", -8, -8, 10), ("SW_DUMMY", 0, -10, 0), ("SW_DUMMY", 8, -8, -10), ("SW_ARMS", -11, 3, 90), ("SW_ARMS", 11, 3, -90), ("SW_POLE", -11.5, 12, 0), ("SW_POLE", 11.5, 12, 0), ("SW_CRATES", 10, -2, 90), ("SW_FENCE", -5, -13, 0), ("SW_FENCE", 6, -13, 0)):
        t.add(k, piece, x, z, yaw)
    k = 33  # the Sun Spire on its well court
    t.house("SW_SUN_SPIRE", *t.within(k, 0, -4), yaw=t.lot(k)[2], seed=233, most=4)
    for piece, x, z, yaw in (("SW_PLINTH", -17, 10, 0), ("SW_PLINTH", 17, 10, 0), ("SW_BOARD", -17, -6, 60), ("SW_SEAT", 17.5, -4, 90), ("SW_PALM_C", -17, -15, 0), ("SW_PALM_C", 17, -15, 70)):
        t.add(k, piece, x, z, yaw)
    k = 41  # date garden of the rich row
    for piece, x, z, yaw in (("SW_WELL", 0, -2, 0), ("SW_BED", -13, -12, 0), ("SW_BED", 13, -12, 0), ("SW_BED", -14, 4, 90), ("SW_BED", 14, 4, 90), ("SW_PALM_A", -19, 13, 0), ("SW_PALM_C", 19, 13, 50), ("SW_PALM_C", -20, -14, 90), ("SW_PALM_A", 20, -14, 30), ("SW_SEAT", -6, 9, 0), ("SW_SEAT", 6, 9, 0), ("SW_PLINTH", 0, -14, 0),
                              ("SW_LOW_WALL_A", -16, 17.6, 0), ("SW_LOW_WALL_B", 16, 17.6, 0), ("SW_LOW_WALL_B", -7, 17.6, 0), ("SW_LOW_WALL_A", 7, 17.6, 0)):
        t.add(k, piece, x, z, yaw)


def main():
    t = Market("R", "town_saffron_wells")
    t.plan, t.taken, t.doors = lots("saffron_wells"), [], []
    parts(t.kit)
    for name, make in (("SW_BASIN", basin), ("SW_EXCHANGE_HALL", hall), ("SW_FLAT_HOUSE", flat_house), ("SW_DOME_HOUSE", dome_house), ("SW_WIND_HOUSE", wind_house), ("SW_ROW_HOUSE", row_house),
                       ("SW_ARCADE", arcade), ("SW_CARAVAN_EXCHANGE", exchange), ("SW_SPIRAL_WELL", spiral), ("SW_WELL", well), ("SW_LAMP", lamp), ("SW_WAGON", wagon), ("SW_POTS", pots),
                       ("SW_RUGS", rug_rail), ("SW_HEARTH", hearth)):
        t.host(name, make())
    t.host("SW_SHADE", shade_frame(), seat="free")
    t.host("SW_BUNTING", bunting(), seat="free")
    for name, high, seed in (("SW_PALM_A", 34, 5), ("SW_PALM_B", 26, 9)):
        trunk, crown = palm(high, seed)
        t.kit.mesh(name + "_CROWN", crown, solid=False, anim="Foliage", pivot=(0, 0, 0))
        t.mesh(name, trunk)
        t.kit.fit(name, name + "_CROWN")
    t.mesh("SW_PAVING", floor())
    for name, shape in (("SW_DRIFT_A", drift(1, 13, 5.5, 2.1)), ("SW_DRIFT_B", drift(2, 8.5, 4.2, 1.6)), ("SW_RUBBLE", rubble(3))):
        t.mesh(name, shape)
    t.kit.mesh("SW_SCRUB", scrub(4), solid=False, anim="Foliage")
    t.kit.meshes["SW_SCRUB"]["box"] = (-2, -2, 2, 2)
    grown_meshes(t)
    shops(t)
    other_slots(t.kit)
    t.put("SW_PAVING", 0, 0, yaw=0, y=t.y, check=None)
    # Round the square, clockwise from the north
    t.house("SW_WIND_HOUSE", 6, -74, seed=1)
    t.house("SW_ROW_HOUSE", 46, -62, seed=2)
    t.house("SW_CARAVAN_EXCHANGE", 84, -2, seed=3)
    t.house("SW_DOME_HOUSE", 62, 56, seed=4)
    t.house("SW_ARCADE", 14, 76, seed=5)
    t.house("SW_FLAT_HOUSE", -37, 73, seed=6)
    # Along the roads
    t.house("SW_FLAT_HOUSE", -34, -98, face=(-78, -82), seed=7)
    t.house("SW_ROW_HOUSE", -63, -126, face=(-104, -108), seed=8)
    t.house("SW_WIND_HOUSE", -83, 90, face=(-102, 52), seed=9)
    t.house("SW_DOME_HOUSE", -146, 22, face=(-134, 68), seed=10)
    t.house("SW_SPIRAL_WELL", -97, -18, face=(0, 0), seed=11)
    for u, v, yaw in ((44, -34, 60), (30, 34, 40), (-24, -84, 0)):
        t.put("SW_SHADE", u, v, yaw=yaw, check=False)
    for kind, u, v in (("SPICE", 40, -30), ("FOOD", 26, 40), ("CLOTH", -16, 48), ("CURIOS", 27, -47)):
        t.put("SW_BOOTH_" + kind, u, v, check=False)
    t.put("SW_WELL", 12, -36, check=False)
    t.put("SW_WELL", -56, 62, face=(-60, 30), check=False)
    for a, b in (((-62, -68), (0, 0)), ((-86, 43), (0, 0))):
        t.put("SW_BUNTING", *a, face=b, check=None)
    for u, v, yaw in ((58, 30, 200), (-40, -76, 45), (-112, 82, 60)):
        t.put("SW_WAGON", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-14, -58, 0), (57, 14, 30), (56, -20, 200), (44, 50, 60), (-62, -46, 10), (-124, 20, 0)):
        t.put("SW_POTS", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-18, 62, 170), (-52, -108, 140)):
        t.put("SW_RUGS", u, v, yaw=yaw, check=False)
    for u, v in ((-26, -40), (-46, 2), (-34, 40), (47, -12), (47, 10), (0, -47), (-52, -92), (-84, -62), (-72, 66), (-114, 28)):
        t.put("SW_LAMP", u, v, check=False)
    for u, v, yaw in ((-30, -52, 40), (-26, 50, 200), (-122, 36, 90)):
        t.put("SW_HEARTH", u, v, yaw=yaw, check=False)
    for k, (u, v, yaw) in enumerate(((-58, 46, 120), (-73, -44, 200), (56, -46, 300), (-126, -6, 30))):
        t.put(f"SW_PALM_{'AB'[k % 2]}", u, v, yaw=yaw, check=False)
    # The quarters round it
    t.taken += [(p["at"][0] - t.x, p["at"][2] - t.z, 6) for p in t.kit.placements if "of" not in p and math.hypot(p["at"][0] - t.x, p["at"][2] - t.z) > 20]
    for k, mesh, extras in QUARTERS:
        t.quarter(k, mesh, extras, 300 + k)
    open_lots(t)
    for k, colors in ((3, ("RED", "GOLD")), (15, ("TEAL", "RED"))):  # dye vats before the weavers
        for e, c in zip((-1, 1), colors):
            t.add(k, "SW_VAT_" + c, e * 13, 14)
    for u, v, yaw in ((-240, -267, 41), (-372, 176, 112)):  # a gate on each road
        t.put("SW_GATE", u, v, yaw=yaw, y=min(ground(t.x + u + a * math.cos(math.radians(yaw)), t.z + v - a * math.sin(math.radians(yaw))) for a in (-28, 0, 28)), check=None)
        t.taken.append((u, v, 34))
    t.streets(json.loads((pathlib.Path(__file__).resolve().parents[1] / "continent/towns.json").read_text(encoding="utf-8"))[5])
    t.view("above", (330, 330, 420), (-30, 0, 0))
    t.view("over", (10, 620, 60), (-20, 0, 10))
    t.view("market", (-10, -4, 7), (30, 60, 10))
    t.view("shop", (26, 4, 7), (84, -2, 18))
    t.view("gate_north", (-300, -338, 8), (-215, -238, 24))
    t.view("gate_south", (-436, 200, 8), (-350, 168, 24))
    t.view("street_south", (2, 150, 7), (-14, 290, 16))
    t.view("street_east", (105, -232, 7), (150, -85, 18))
    t.view("street_west", (-120, -84, 7), (-240, 25, 16))
    t.view("street_rich", (230, 20, 7), (222, 120, 18))
    t.view("street_poor", (-140, 162, 7), (-290, 235, 14))
    t.view("smiths", (-52, -150, 7), (4, -128, 14))
    t.view("booth", (*t.within(11, 3, 0), 6), (*t.within(11, -9.6, -12.4), 6))
    t.view("far", (-620, -300, 120), (0, 0, 30))
    t.kit.finish()


if __name__ == "__main__":
    main()
