"""Bellmeadow, Ethereal Scape: weavers who live under giant bellflowers. Round ivory houses with petalled indigo bell roofs.
Skyline: the Bell Stalk, a tower whose arching stems hang brass bells. Shop: the Cloudloom, teal roofs, a great spinning
wheel and a loom four storeys high with cloud-cloth running off it. Town planning: town_wayhaven.py. Bells: landmark_hanging_bells.py.

A Home collects one building's walls, its lit panes and whatever is fitted on it. Doors, bells, clappers, lamps, the wheel, the
cloth, awnings, washing, flowers, water and clouds are meshes of their own. A door's origin is its hinge, a bell's its hanger.
"""
import json, math, pathlib, sys
import numpy as np
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools
from prop_tools import Shape, turn
from town_wayhaven import Town, gable_wall, lathe, shade, under
from landmark_hanging_bells import bell, clapper, loft, mix, nook, pavers, tube
from cover_tools import blob, tuft

IVORY, STONE, STONE2, BRASS, BRASS2, STEM, WOOD = 0xCDC6A6, 0x76848F, 0x65727F, 0xC9A54E, 0xA47C30, 0x4F8373, 0x7A6242
FOOTING = 0x969B8C  # pale cut stone that every building stands on
BELL, TEAL = (0x56628F, 0x4C5783, 0x626E9A), (0x3F8780, 0x377A74, 0x4A938B)
GLOW, LAMP, DARK, SOIL, MINT = 0xFFD890, 0xFFD58A, 0x39434E, 0xA5945A, (0x4F9473, 0x69AB88, 0x37705A)
INK, INK2 = 0x2C3150, 0x40486C  # fat timbers and iron, the deep darks
ACCENT = (0xD9512E, 0xBE4326, 0xE8744A)  # hot coral: doors, banners, awnings and signs, nothing else
CLOUD, CLOTH = 0xAEBAC0, (0xC9C6AC, 0x6C7DA6, 0x7FAF9C, 0xBCA05A)


# ---------------------------------------------------------------- parts
def arch(w, h, rise, n=6):
    """Outline of an arched opening, foot at Y = 0, h to the spring of the arch."""
    return [(-w / 2, 0), (w / 2, 0)] + [(math.cos(math.pi * k / n) * w / 2, h + math.sin(math.pi * k / n) * rise) for k in range(n + 1)]


def slab(s, outline, z0, z1, color):
    return s.hull([(x, y, z) for x, y in outline for z in (z0, z1)], color)


def surround(s, w, h, rise, thick, color, key=BRASS, n=7, z=(-0.4, 0.75)):
    """Voussoirs round an arch, every other one proud, and a keystone."""
    for k in range(n):
        a, b = math.pi * k / n + 0.02, math.pi * (k + 1) / n - 0.02
        o = thick * (1.0 if k % 2 else 0.82)
        s.hull([(math.cos(t) * (w / 2 + e), h + math.sin(t) * (rise + e), q) for t in (a, b) for e in (-0.05, o) for q in (z[0], z[1] + 0.12 * (k % 2))], shade(color, 1.0 if k % 2 else 0.93))
    if key:
        s.hull([(x * q, h + rise + y, e) for x, y in ((0.28, -0.25), (0.46, thick * 1.25)) for q in (-1, 1) for e in (z[0], z[1] + 0.3)], key)


def window(w, h, style=0):
    """Arched window centred on the origin on a wall at Z = 0: the frame, and the lit pane that is laid in it.
    style 0 plain, 1 with shutters, 2 with a box of flowers, 3 small and light."""
    s, lit, rise, y = Shape(), Shape(), w * 0.42, -h / 2
    slab(s, [(p, q + y) for p, q in arch(w, h, rise)], -0.3, 0.05, DARK)
    slab(lit, [(p * 0.98, q + y) for p, q in arch(w, h, rise)], 0.0, 0.16, GLOW)
    part = Shape()
    surround(part, w, h, rise, 0.62, shade(IVORY, 0.86), None if style == 3 else BRASS, 5 if style in (1, 2) else 3)
    for x in (-1, 1):
        part.box((x * (w / 2 + 0.27), h / 2, 0.1), (0.54, h, 1.0), shade(IVORY, 0.9))
        if style in (1, 2):
            part.box((x * (w / 2 + 0.27), h - 0.1, 0.14), (0.78, 0.35, 1.25), BRASS2)
    part.box((0, -0.22, 0.32), (w + 1.7, 0.45, 1.5), shade(IVORY, 1.02)).box((0, -0.55, 0.15), (w + 0.9, 0.3, 0.9), shade(IVORY, 0.8))
    part.box((0, (h + rise) / 2, 0.16), (0.22, h + rise, 0.34), WOOD).box((0, h * 0.55, 0.17), (w, 0.22, 0.32), WOOD)
    if style != 3:
        part.box((0, h, 0.17), (w, 0.2, 0.3), WOOD)
    if style == 1:  # louvred shutters
        for x in (-1, 1):
            c = x * (w * 0.75 + 0.62)
            part.box((c, h / 2, 0.3), (w / 2, h + 0.1, 0.24), TEAL[1])
            for e in (-1, 1):
                part.box((c + e * (w / 4 - 0.13), h / 2, 0.38), (0.26, h + 0.3, 0.36), TEAL[0])
            for k in range(3):
                part.box((c, (k + 0.6) * h / 3.2, 0.44), (w / 2 - 0.4, 0.2, 0.4), TEAL[2], pitch=28)
    if style == 2:
        part.box((0, -0.95, 0.95), (w + 0.9, 0.9, 1.2), WOOD).box((0, -0.62, 0.95), (w + 1.2, 0.25, 1.45), BRASS2)
        for k in range(4):
            x = (k - 1.5) * w / 3.7
            blob(part, (x, -0.2, 1.0 + 0.2 * (k % 2)), (1.7, 1.0 + 0.3 * (k % 3), 1.3), MINT[0], MINT[1], MINT[2], 8, k)
            if k != 1:
                part.cylinder((x + 0.2, 0.15, 1.5), 0.4, 0.65, BELL[2], 5, 0.12)
    return s.add(part, (0, y, 0)), lit


def doorway(w, h, rise, steps=True):
    """Arched frame, dark behind, for a door leaf fitted in it. Foot at the origin."""
    s = Shape()
    slab(s, arch(w, h, rise), -0.35, 0.04, DARK)
    surround(s, w, h, rise, 1.05, shade(IVORY, 0.94), BRASS, 9, (-0.4, 1.0))
    for x in (-1, 1):
        s.box((x * (w / 2 + 0.5), 0.45, 0.3), (1.3, 0.9, 1.8), STONE).box((x * (w / 2 + 0.5), h / 2 + 0.4, 0.25), (0.95, h - 1, 1.4), IVORY)
        s.box((x * (w / 2 + 0.5), h - 0.15, 0.3), (1.35, 0.5, 1.8), BRASS2)
    if steps:
        s.box((0, -1.6, 1.9), (w + 2.6, 3.2, 3.2), shade(FOOTING, 1.08), top=0.985).box((0, -2.5, 3.9), (w + 4.2, 4.0, 2.6), FOOTING, top=0.985)
        s.box((0, 0.02, 2.0), (w - 1.6, 0.14, 2), CLOTH[2]).box((0, 0.05, 2.0), (w - 2.2, 0.14, 1.4), TEAL[0])
    return s


def leaf(w, h, rise, color, half=False):
    """Door leaf hung on its edge: X runs from the hinge at 0 to w. Both faces are finished. half is one of a pair."""
    s, n, wide = Shape(), 5, w * (2 if half else 1)
    top = lambda x: h + rise * math.sqrt(max(0, 1 - ((x - wide / 2) / (wide / 2)) ** 2))  # noqa: E731
    for k in range(n):
        a, b, z = k * w / n + 0.03, (k + 1) * w / n - 0.03, 0.17 + 0.05 * (k % 2)
        s.hull([(x, y, q) for q in (-z, z) for x, y in ((a, 0.1), (b, 0.1), (a, top(a) - 0.08), (b, top(b) - 0.08), ((a + b) / 2, top((a + b) / 2) - 0.08))], shade(color, (1, 0.9, 1.06, 0.94, 1.02)[k]))
    for y in (1.3, h * 0.55, h - 0.5):
        s.box((w * 0.4, y, 0), (w * 0.78, 0.34, 0.62), BRASS2)
        s.hull([(w * 0.79, y - 0.3, z) for z in (-0.3, 0.3)] + [(w * 0.79, y + 0.3, z) for z in (-0.3, 0.3)] + [(w * 0.93, y, z) for z in (-0.3, 0.3)], BRASS2)
        s.cylinder((0, y - 0.35, 0), 0.28, 0.7, BRASS, 8)
    for z in (-1, 1):
        s.cylinder((w * 0.88, h * 0.45, z * 0.2), 0.3, 0.3, BRASS, 8, pitch=90 * z)
        s.box((w * 0.88, h * 0.45 - 0.35, z * 0.5), (0.5, 0.5, 0.16), BRASS)
    return s


def flower_roof(home, at, r, h, colors=BELL, petals=8, stem=6.0, courses=8, hang=True):
    """A bellflower turned over: overlapping courses of petals with a scalloped, curling lip, sepals and a bent stem with a bell."""
    s, (x, y, z), n = home.body, at, petals * 6
    form = np.array([(0.98, -0.02), (0.84, 0.13), (0.75, 0.3), (0.68, 0.5), (0.54, 0.7), (0.32, 0.87), (0.1, 1.0)])
    pick, rings, tag = np.random.default_rng(petals + int(r * 7)), [], []

    def round_(q, up, dip, out, rough):
        pts = []
        for k in range(n):
            a, u = 2 * math.pi * k / n, abs((k % 6 if k % 6 < 4 else k % 6 - 6) / 3)
            m = r * q * (1 - 0.15 * u ** 2.4) + out + pick.uniform(-rough, rough)
            pts.append((x + math.sin(a) * m, y + h * up - dip * (1 - u ** 1.5) + pick.uniform(-rough, rough), z + math.cos(a) * m))
        return pts
    grid = np.linspace(0, 1, courses + 1) ** 0.9
    line = [(float(np.interp(t, np.linspace(0, 1, 7), form[:, 0])), float(np.interp(t, np.linspace(0, 1, 7), form[:, 1]))) for t in grid]
    rings.append(round_(0.80, 0.05, 0, 0, 0))
    tag.append(("under", 0))
    for c in range(courses):
        (q, up), (q2, up2) = line[c], line[c + 1]
        big = r * (0.075 if c == 0 else 0.03)
        rings.append(round_(q, up, r * (0.085 if c == 0 else 0.05), big, 0.07))
        tag.append(("face", c))
        rings.append(round_(q2, up2, r * 0.02, 0, 0))
        tag.append(("lip", c))
    tones = pick.uniform(0.95, 1.05, (len(rings), n))

    def color(i, k):
        kind, c = tag[i]
        base = colors[((k + 3) // 6) % petals % len(colors)]
        rib = (k % 6) in (0, 5)
        if kind == "under":
            return shade(colors[1], 0.62)
        if kind == "lip":
            return shade(base, 0.72)
        return shade(mix(base, 0x9FB0CC, 0.22 if c == 0 else 0.10 if rib else 0), tones[i, k] * (1.04 if c % 2 else 0.95) * (0.9 if k % 6 in (2, 3) else 1))
    loft(s, rings, color)
    top = y + h
    for k in range(6):  # sepals
        a = k * math.pi / 3 + 0.3
        p = [(math.sin(a + e) * r * q, top + dy, math.cos(a + e) * r * q) for q, dy, e in ((0.05, 0.5, 0), (0.17, -0.02 * h, 0.42), (0.17, -0.02 * h, -0.42), (0.24, -0.05 * h, 0), (0.36, -0.16 * h, 0), (0.12, -0.12 * h, 0))]
        s.hull([(x + u, v, z + w) for u, v, w in p], shade(STEM, (0.9, 1.05)[k % 2]))
    path = [(0, -0.06), (0.03, 0.18), (0.10, 0.37), (0.24, 0.55), (0.42, 0.62), (0.57, 0.55), (0.64, 0.42), (0.65, 0.33)]
    tube(s, [(x + stem * u, top + stem * v, z) for u, v in path], [max(0.5, r * 0.055) * q for q in (1.5, 1.05, 0.9, 0.8, 0.72, 0.64, 0.6, 0.5)], lambda i, k: shade(STEM, 0.92 + 0.08 * (k % 3)), 8)
    s.hull([(x + stem * u, top + stem * v, z + w * stem) for u, v, w in ((0.1, 0.36, 0), (0.02, 0.5, 0.05), (0.02, 0.5, -0.05), (-0.18, 0.55, 0), (-0.02, 0.46, 0))], MINT[1])
    if hang:
        home.fits.append(("BM_DROP_BELL", (x + stem * 0.65, top + stem * 0.33, z), 0, r * 0.095))


def drum(s, r, y0, y1, at=(0, 0), down=0.0, sides=8, seed=1, top=1.0):
    """Eight-sided plaster wall with pilasters and a cornice, a flat side facing +Z. down adds a stone base that far into the ground."""
    (x, z), pick = at, np.random.default_rng(seed)
    if down:
        lathe(s, (x, 0, z), [(r + 1.3, -down), (r + 1.1, 1.7), (r + 1.5, 1.8), (r + 1.5, 2.4), (r, 2.5)], lambda i, k: shade(FOOTING, 1.1 if i > 1 else 0.96 - 0.05 * ((k + seed) % 3)), sides)
        base_stones(s, r + 1.15, at, sides, pick)
        y0 = 2.0
    lathe(s, (x, 0, z), [(r * 0.97, y0), (r * 0.985, (y0 + y1) / 2), (r, y1)], lambda i, k: shade(IVORY, 0.97 + 0.05 * ((k * 3 + i) % 3) / 2 - 0.05 * (i == 0)), sides)
    for k in range(sides):
        a = 2 * math.pi * (k + 0.5) / sides
        p = lambda q, y: (x + math.sin(a) * q, y, z + math.cos(a) * q)  # noqa: B023, E731
        s.beam(p(r * 0.985, y0), p(r * 1.01, y1), 1.15, shade(IVORY, 1.04), 8)
        s.cylinder(p(r * 0.985, y0 + 0.3), 0.95, 0.9, BRASS2, 8, 0.75)
        s.cylinder(p(r * 1.0, y1 - 2.3), 0.62, 1.0, BRASS, 8, 1.05)
        q = 2 * math.pi * k / sides  # petal corbels under the eaves
        for e in (-0.24, 0.24):
            b = q + e
            s.hull([(x + math.sin(b + w) * (r * f), y, z + math.cos(b + w) * (r * f)) for w in (-0.03, 0.03) for f, y in ((0.93, y1 - 2.6), (0.93, y1), (1.16, y1 - 0.2), (1.16, y1))], WOOD)
    lathe(s, (x, 0, z), [(r + 0.2, y1 - 1.2), (r + 0.6, y1 - 0.95), (r + 0.6, y1 - 0.5), (r + 0.9, y1 - 0.4), (r + 0.9, y1)], lambda i, k: BRASS2 if i < 2 else shade(IVORY, 0.9), sides)


def base_stones(s, r, at, sides, pick, low=-1.7, high=1.6, course=1.6, keep=0.6):
    """Dressed blocks standing proud of a round or eight-sided base, course by course."""
    flat, wide = r * math.cos(math.pi / sides), 2 * r * math.sin(math.pi / sides)
    for k in range(sides):
        face = Shape()
        for j, y in enumerate(np.arange(high - course / 2, low, -course)):
            n = max(1, round(wide / 3.4))
            for i in range(n + j % 2):
                x = (i + 0.5 - j % 2 * 0.5) / n * wide - wide / 2
                w = wide / n * pick.uniform(0.78, 0.94)
                if abs(x) + w / 2 < wide / 2 + 0.3 and pick.uniform() < keep:
                    face.box((x, y, flat), (w, course * 0.86, pick.uniform(0.35, 0.75)), mix(shade(FOOTING, pick.choice([0.86, 0.95, 1.08])), MINT[0], 0.35 if y < 1 and pick.uniform() < 0.4 else 0), top=0.96)
        s.add(face, (at[0], 0, at[1]), k * 360 / sides)


class Home:
    def __init__(self):
        self.body, self.frames, self.lit, self.fits = Shape(), Shape(), Shape(), []

    def pane(self, at, yaw, w=3.4, h=5.0, style=0):
        s, lit = window(w, h, style)
        self.frames.add(s, at, yaw)
        self.lit.add(lit, at, yaw)

    def side(self, turned, r, y, at=(0, 0), sides=8, out=0.0):
        """Point on one side of a drum."""
        a, q = math.radians(turned), r * math.cos(math.pi / sides) * 0.985 + out
        return at[0] + math.sin(a) * q, y, at[1] + math.cos(a) * q

    def door(self, at, yaw=0, name="BM_DOOR", steps=True):
        """The arched doorway and its leaf, or a pair of them, on hinges."""
        pair = name.endswith("PAIR")
        w, h, rise = (6.2, 8.4, 2.6) if pair else (4.6, 7.6, 1.9)
        self.body.add(doorway(w, h, rise, steps), at, yaw)
        for x, flip in ((-w / 2, 0), (w / 2, 180)) if pair else ((-w / 2, 0),):
            self.fits.append((name, tuple(np.array(at) + turn((x, 0, 0.36), yaw)), yaw + flip, 1))

    def lantern(self, at, yaw=0, scale=1.0):
        for part in ("BM_LANTERN", "BM_LANTERN_GLOW"):
            self.fits.append((part, at, yaw, scale))

    def porch(self, x, z, y=11.4, color=BELL[0]):
        """Three curled petals over a door on brass brackets."""
        s = self.body
        for k in (-1, 0, 1):
            mid, tone = k * 0.66, shade(color, 1.08 - 0.09 * abs(k))
            line = ((0.3, 1.7, 0.30), (2.8, 1.5, 0.34), (5.2, 0.6, 0.31), (6.9, -0.6, 0.17), (7.7, -0.7, 0.02))
            for (q0, h0, a0), (q1, h1, a1) in zip(line, line[1:]):
                s.hull([(x + math.sin(mid + e * a) * q, y + v + d - 0.35 * abs(e), z + math.cos(mid + e * a) * q) for q, v, a in ((q0, h0, a0), (q1, h1, a1)) for e in (-1, 0, 1) for d in (0, 0.38)], tone)
                tone = shade(tone, 0.96)
            rib = [(x + math.sin(mid) * q, y + v + 0.45, z + math.cos(mid) * q) for q, v, _ in line]
            tube(s, rib, [0.3, 0.26, 0.22, 0.18, 0.1], shade(color, 1.25), 5)
        for e in (-1, 1):
            tube(s, [(x + e * 3.9, y - 2.8, z + 0.1), (x + e * 3.9, y - 1.9, z + 1.4), (x + e * 3.6, y - 0.5, z + 2.6), (x + e * 3.2, y + 0.7, z + 3.0)], [0.34, 0.3, 0.26, 0.2], BRASS2, 6)

    def chimney(self, x, z, y0, y1, size=2.8):
        """Stone stack; its pot is a mesh of its own and smokes."""
        s = self.body
        s.box((x, (y0 + y1) / 2, z), (size, y1 - y0, size), STONE)
        pick = np.random.default_rng(int(abs(x * 7)))
        for k in range(int((y1 - y0) / 1.3)):
            for yaw in (0, 90, 180, 270):
                p = turn((pick.uniform(-0.6, 0.6), 0, size / 2), yaw)
                s.box((x + p[0], y0 + 0.8 + k * 1.3, z + p[2]), (size * pick.uniform(0.4, 0.7), 1.05, 0.4), shade(STONE, pick.choice([0.86, 0.95, 1.1])), yaw=yaw)
        s.box((x, y1 - 0.4, z), (size + 0.6, 0.5, size + 0.6), STONE2).box((x, y1 + 0.1, z), (size + 1.1, 0.6, size + 1.1), shade(STONE, 1.12))
        self.fits.append(("BM_CHIMNEY_POT", (x, y1 + 0.4, z), 0, 1))

    def mesh(self, kit, name, emit):
        if sum(len(f) - 2 for f in self.body.faces + self.frames.faces) < 9800:
            self.body.add(self.frames)
        else:  # too much for one mesh: the window frames go apart
            kit.mesh(f"{name}_FRAMES", self.frames)
            self.fits.append((f"{name}_FRAMES", (0, 0, 0), 0, 1))
        kit.mesh(name, self.body)
        kit.mesh(f"{name}_WINDOWS_GLOW", self.lit, solid=False, effect="Lamp", emit=emit)
        kit.fit(name, f"{name}_WINDOWS_GLOW")
        for part in self.fits:
            kit.fit(name, *part)


# ---------------------------------------------------------------- houses
def bellhouse():
    b = Home()
    drum(b.body, 12, 0, 13, down=4)
    b.door(b.side(0, 12.3, 1.2))
    for a, style in ((45, 2), (90, 1), (135, 0), (180, 2), (225, 0), (270, 1), (315, 2)):
        b.pane(b.side(a, 12, 7.2), a, 3.2, 4.4, style)
    b.porch(0, 10.6)
    b.lantern((4.3, 8.2, 11.1))
    flower_roof(b, (0, 12.4, 0), 17, 22)
    for a in (60, -60, 180):  # eyelid lights in the roof, each under its own petal
        t, p = math.radians(a), Shape()
        p.box((0, 0.1, -1.0), (3.6, 3.6, 4.4), IVORY)
        for k in range(6):
            u, v = math.pi * k / 6, math.pi * (k + 1) / 6
            p.hull([(math.cos(q) * o * 2.2, 1.2 + math.sin(q) * o * 1.9, z) for q in (u, v) for o, z in ((1, -4), (1.22, -4), (1, 1.7 + math.sin((u + v) / 2)), (1.22, 1.9 + math.sin((u + v) / 2)))], shade(BELL[k % 3], 1.05))
        b.body.add(p, (math.sin(t) * 11.4, 21, math.cos(t) * 11.4), a)
        b.pane((math.sin(t) * 12.6, 21, math.cos(t) * 12.6), a, 1.9, 1.9, 3)
    return b


def twinbell():
    """Two storeys, with a lower bell for the workroom."""
    b = Home()
    drum(b.body, 11, 0, 23, at=(-6, 0), down=4)
    drum(b.body, 8.4, 0, 11, at=(11, 2.5), down=4, seed=2)
    lathe(b.body, (-6, 0, 0), [(11.1, 11.4), (11.8, 11.8), (11.8, 12.3), (12.3, 12.5), (12.3, 12.9), (11, 13.2)], lambda i, k: BRASS2 if i < 2 else shade(BELL[2], 1.0 + 0.05 * (k % 2)), 8)
    b.door(b.side(0, 11.3, 1.2, (-6, 0)))
    b.porch(-6, 9.7)
    b.lantern((-1.8, 8.0, 10.2))
    for a, style in ((45, 2), (135, 0), (180, 1), (225, 0), (270, 1), (315, 2)):
        b.pane(b.side(a, 11, 7, (-6, 0)), a, 3, 4.2, style)
    for k, a in enumerate(range(0, 360, 45)):
        if a != 90:
            b.pane(b.side(a, 11, 17.4, (-6, 0)), a, 2.8, 4, (2, 0, 1, 0)[k % 4])
    for a, style in ((0, 2), (45, 0), (90, 1), (135, 0), (180, 0)):
        b.pane(b.side(a, 8.4, 6.2, (11, 2.5)), a, 2.7, 3.4, style if style != 1 else 0)
    flower_roof(b, (-6, 22.4, 0), 15.6, 21)
    flower_roof(b, (11, 10.4, 2.5), 12, 14, (BELL[2], BELL[0], BELL[2]), 6, 4, 7)
    b.chimney(3.4, -6.4, 16, 29)
    return b


def stalkhouse():
    """Tall and thin: three rooms one over another, a ring balcony, a bell on top."""
    b = Home()
    s, line = b.body, ((9, 2), (7.9, 14), (7.6, 26), (8.6, 36))
    lathe(s, (0, 0, 0), [(10.4, -4), (10.1, 1.8), (10.5, 1.9), (10.5, 2.6), (9, 2.7)], lambda i, k: shade(FOOTING, 1.12 if i > 1 else 0.96 - 0.05 * (k % 3)), 8)
    base_stones(s, 10.2, (0, 0), 8, np.random.default_rng(5))
    lathe(s, (0, 0, 0), line, lambda i, k: shade(IVORY, 0.96 + 0.03 * ((k + i) % 3)), 8)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        tube(s, [(math.sin(a) * r, y, math.cos(a) * r) for r, y in line], [0.62, 0.56, 0.54, 0.6], shade(IVORY, 1.04), 7)
        s.cylinder((math.sin(a) * 8.95, 2.5, math.cos(a) * 8.95), 1.0, 0.9, BRASS2, 8, 0.75)
    for y, r in ((14, 7.9), (34.6, 8.5)):
        lathe(s, (0, 0, 0), [(r, y - 0.6), (r + 0.65, y - 0.3), (r + 0.65, y + 0.3), (r, y + 0.6)], BRASS2, 8)
    # Ring balcony on petal brackets, boarded, with turned rails.
    lathe(s, (0, 0, 0), [(7.7, 23.2), (12.2, 24.7), (12.6, 25.2), (12.6, 25.6), (7.6, 25.7)], lambda i, k: shade(WOOD, 1.1 if i == 3 else 0.8 + 0.06 * (k % 2)), 16)
    for k in range(8):
        a = math.pi * k / 4
        tube(s, [(math.sin(a) * q, y, math.cos(a) * q) for q, y in ((7.2, 19.6), (8.8, 21.0), (10.6, 23.0), (12, 24.8))], [0.5, 0.45, 0.4, 0.34], BELL[k % 2], 6)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        s.cylinder((math.sin(a) * 11.9, 25.6, math.cos(a) * 11.9), 0.2 if k % 2 else 0.34, 1.5, BRASS2 if k % 2 else IVORY, 5, 0.13 if k % 2 else 0.3).cylinder((math.sin(a) * 11.9, 27.1, math.cos(a) * 11.9), 0.13 if k % 2 else 0.3, 1.3, BRASS2 if k % 2 else IVORY, 5, 0.2 if k % 2 else 0.34)
    loft(s, [[(math.sin(2 * math.pi * k / 24) * (11.9 + o), y, math.cos(2 * math.pi * k / 24) * (11.9 + o)) for k in range(24)] for o, y in ((-0.35, 28.3), (-0.35, 28.8), (0.35, 28.8), (0.35, 28.3))], BRASS, closed=True)
    b.door((0, 1.2, 8.7))
    b.porch(0, 7.6, color=TEAL[0])
    b.lantern((4.0, 8, 7.4))
    for a, y, r, style in ((90, 8, 8.4, 2), (180, 8, 8.4, 0), (270, 8, 8.4, 2), (0, 18.2, 7.8, 0), (90, 18.2, 7.8, 0), (180, 18.2, 7.8, 0), (270, 18.2, 7.8, 0), (45, 31, 8.1, 0), (135, 31, 8.1, 0), (225, 31, 8.1, 0), (315, 31, 8.1, 0)):
        b.pane(b.side(a, r, y), a, 2.6, 3.6, style)
    b.door((0, 25.7, 7.1), steps=False)
    flower_roof(b, (0, 35, 0), 14, 21)
    return b


def longhall(colors=BELL, w=40, d=22):
    """Weavers' hall under one long curved roof like an upturned petal, laid in scalloped slates with an uneven eave."""
    b, trim, pick = Home(), shade(IVORY, 0.88), np.random.default_rng(3)
    s, line = b.body, [(14.6, 10.2), (12.6, 14.4), (10.4, 20), (6, 25), (0, 31)]
    s.box((0, -0.8, 0), (w, 6.4, d), FOOTING).box((0, 2.45, 0), (w + 0.8, 0.6, d + 0.8), shade(FOOTING, 1.1))
    for face in range(4):
        wide, deep, r = (w, d, Shape()) if face % 2 == 0 else (d, w, Shape())
        for j, y in enumerate((1.4, 0.0, -1.4)):
            for x in np.arange(-wide / 2 + 1.8 + j % 2 * 1.6, wide / 2 - 1.5, 3.3):
                if pick.uniform() < 0.62:
                    r.box((x, y, deep / 2), (pick.uniform(2.3, 3.1), 1.2, pick.uniform(0.35, 0.8)), mix(shade(FOOTING, pick.choice([0.86, 0.95, 1.09])), MINT[0], 0.35 if y < 1 and pick.uniform() < 0.4 else 0), top=0.95)
        s.add(r, yaw=face * 90)
    top = under(line, d / 2 - 0.3)
    s.box((0, (2.4 + top) / 2, 0), (w - 0.8, top - 2.4, d - 0.6), IVORY)
    gable_wall(s, (0, 0, 0), w - 0.8, d - 0.6, line, IVORY)
    for x in (-19.2, -10, 10, 19.2):
        for z in (-1, 1):
            q = z * (d / 2 - 0.1)
            s.box((x, 7.3, q), (1.3, 9.2, 1.1), trim).box((x, 3.3, q), (1.8, 1.1, 1.6), BRASS2).box((x, 11.0, q), (1.9, 0.7, 1.7), BRASS)
            tube(s, [(x, 8.8, z * (d / 2 + 0.3)), (x, 10.0, z * (d / 2 + 1.5)), (x, 10.4, z * (d / 2 + 2.9))], [0.4, 0.36, 0.3], WOOD, 6)
    for e in (-1, 1):
        end = Shape()
        for x in (-9, 9):
            end.box((x, (2.8 + top) / 2, 0), (1.3, top - 2.8, 1.0), trim).box((x, 3.3, 0), (1.8, 1.1, 1.5), BRASS2)
        end.box((0, top - 0.4, 0.1), (d - 1, 0.9, 1.2), WOOD)
        for x, y in ((-6.5, 21), (6.5, 21)):  # curved braces in the gable
            tube(end, [(x * 1.25, top, 0.2), (x * 1.05, 17, 0.2), (x * 0.6, 22, 0.2), (0, 27.5, 0.2)], [0.45] * 4, WOOD, 6)
        end.cylinder((0, 26.2, 0), 1.5, 0.7, BRASS, 12, pitch=90)
        s.add(end, (e * (w / 2 - 0.4), 0, 0), e * 90)
        for x, y, ww, hh in ((0, top + 4.2, 4.6, 5.2), (-4.4, 7.2, 3.2, 4.2), (4.4, 7.2, 3.2, 4.2)):
            p = turn((x, y, w / 2 - 0.4), e * 90)
            b.pane(tuple(p), e * 90, ww, hh)
    # Roof: a solid petal-curved shell with slates lapped over it.
    long = w + 4
    for side in (1, -1):
        for (z0, y0), (z1, y1) in zip(line, line[1:]):
            run = math.hypot(z1 - z0, y1 - y0)
            nz, ny = (y1 - y0) / run, (z0 - z1) / run
            s.hull([(x, y + ny * o, (z + nz * o) * side) for x in (-long / 2 + 0.4, long / 2 - 0.4) for z, y in ((z0, y0), (z1, y1)) for o in (-0.25, 0.35)], shade(colors[1], 0.7))
            rows = max(2, round(run / 2.5))
            for j in range(rows):
                n = 12 + j % 2
                for i in range(n):
                    a, c = max(-long / 2, (i - j % 2 * 0.5) / 12 * long - long / 2), min(long / 2, (i + 1 - j % 2 * 0.5) / 12 * long - long / 2)
                    lap, tip = pick.uniform(-0.22, 0.12), 0.45 / run
                    t0, t1 = (j - 0.12) / rows + lap / run, (j + 1.0) / rows
                    pt = lambda x, t, o: (x, y0 + (y1 - y0) * t + ny * o, (z0 + (z1 - z0) * t + nz * o) * side)  # noqa: B023, E731
                    s.hull([pt(a + 0.05, t0 + tip, 0.62), pt(c - 0.05, t0 + tip, 0.62), pt((a + c) / 2, t0 - tip * 0.6, 0.7), pt(a + 0.05, t0 + tip, 0.3), pt(c - 0.05, t0 + tip, 0.3), pt(a + 0.05, t1, 0.38), pt(c - 0.05, t1, 0.38)],
                           shade(colors[pick.integers(3)], pick.uniform(0.93, 1.06) * (0.93 + 0.07 * (j % 2))))
        for x in (-long / 2, long / 2):  # bargeboards
            for (z0, y0), (z1, y1) in zip(line, line[1:]):
                run = math.hypot(z1 - z0, y1 - y0)
                nz, ny = (y1 - y0) / run, (z0 - z1) / run
                s.hull([(x + e, y + ny * o, (z + nz * o) * side) for e in (-0.35, 0.35) for z, y in ((z0, y0), (z1, y1)) for o in (-0.6, 1.05)], shade(trim, 0.97))
            s.cylinder((x - 0.4, 10.0, side * 14.9), 0.85, 0.8, BRASS2, 10, roll=-90)
    for k in range(12):
        s.box((-long / 2 + (k + 0.5) * long / 12, 31.5, 0), (long / 12 - 0.12, 1.1, 1.9), shade(colors[0], 0.92 + 0.07 * (k % 3)), top=0.72)
    for x in (-1, 1):  # curled ridge ends, each with a bell
        tube(s, [(x * 21, 31.6, 0), (x * 23.6, 32.6, 0), (x * 25.6, 34.2, 0), (x * 27, 34.2, 0), (x * 27.6, 33, 0)], [0.85, 0.7, 0.55, 0.42, 0.32], lambda i, k: shade(STEM, 0.92 + 0.08 * (k % 2)), 8)
        b.fits.append(("BM_DROP_BELL", (x * 27.6, 33.1, 0), 0, 1.5))
    for x in (-15, 15, -5, 5):
        b.pane((x, 7.4, -d / 2 + 0.3), 180, 3.6, 4.4)
        if abs(x) > 6:
            b.pane((x, 7.4, d / 2 - 0.3), 0, 3.6, 4.4, 2)
    return b


def weavehall():
    b = longhall()
    b.door((0, 1.2, 10.8), name="BM_LEAF_PAIR")
    b.porch(0, 11.4, 12.6)
    for x in (-1, 1):
        b.lantern((x * 5.2, 8.2, 11), 0)
        b.fits.append(("BM_BANNER", (x * 7.7, 12.4, 11.6), 0, 1))
        b.body.beam((x * 7.7, 12.6, 10), (x * 7.7, 12.6, 12.4), 0.35, BRASS2, 6)
    b.chimney(-12, -6, 20, 34)
    return b


def cloudloom():
    """The shop: teal hall, spinning wheel on the left, tall loom on the right with cloud-cloth coming down."""
    b = longhall(TEAL)
    s = b.body
    b.door((0, 1.2, 10.8), name="BM_LEAF_PAIR")
    b.porch(0, 11.4, 12.8, TEAL[2])
    for x in (-1, 1):
        b.lantern((x * 5.2, 8.2, 11), 0)
    s.beam((7.6, 13, 10), (7.6, 13, 14.6), 0.4, BRASS2, 6).beam((7.6, 11, 10.7), (7.6, 12.9, 13), 0.3, BRASS2, 6)
    b.fits += [("BM_BOARD", (7.6, 12.8, 14.3), 0, 1), ("BM_ICON_SPOOL", (7.6, 10.0, 14.75), 0, 1)]
    # Stand of the spinning wheel; the wheel is BM_WHEEL.
    wood = shade(IVORY, 0.84)
    for z in (3, 9):
        for x in (-37, -25):
            s.beam((x, -10, z), (-31, 15, z), 1.35, wood, 8)
        s.beam((-35, 5, z), (-27, 5, z), 0.9, WOOD, 6)
        s.cylinder((-31, 15, z - 0.9), 2.0, 1.8, BRASS2, 12, pitch=90)
    s.box((-31, -1.6, 6), (18, 5, 11), FOOTING, top=0.985)
    pick = np.random.default_rng(6)
    for x0, z0, nx, nz in ((-31, 6, 6, 4), (32, 6, 7, 5)):
        for i in range(nx):
            for j in range(nz):
                s.box((x0 + (i - nx / 2 + 0.5) * 3.02, 0.9, z0 + (j - nz / 2 + 0.5) * 2.85), (2.8, 0.5 + pick.uniform(-0.1, 0.1), 2.65), shade(FOOTING, pick.uniform(0.88, 1.1)))
    b.fits += [("BM_WHEEL", (-31, 15, 6), 0, 1), ("BM_CLOUD", (-31, 31, 6), 0, 0.8), ("BM_CLOUD", (32, 48.5, 2), 90, 1)]
    # Loom: posts, beams and pulleys. Rollers, heddle and cloth are fitted.
    for x in (24, 40):
        s.box((x, 17, 2), (1.9, 54, 1.9), wood, top=0.7)
        for y in (6, 22, 36):
            s.box((x, y, 2), (2.1, 0.8, 2.1), BRASS2)
        s.beam((x, -10, 12), (x, 20, 2), 1.3, wood, 8).beam((x, 30, 2), (x, 40.4, 5.6), 0.8, WOOD, 6)
        s.cylinder((x, 43.6, 2), 1.3, 1.0, BRASS2, 8, 0.9).rock((x, 45.6, 2), (2.6, 3.2, 2.6), BRASS, 5, 16)
        s.box((x, 3.2, 10.6), (1.6, 6.4, 1.8), wood)
    s.box((32, -1.6, 6), (20, 5, 14), FOOTING, top=0.985).beam((24, 33, 0.8), (40, 33, 0.8), 0.9, WOOD, 6).beam((24, 14, 0.8), (40, 14, 0.8), 0.9, WOOD, 6)
    b.fits += [("BM_ROLLER", (32, 41, 2), 90, 1), ("BM_ROLLER", (32, 5, 10.6), 90, 0.78), ("BM_HEDDLE", (32, 24, 3.6), 0, 1), ("BM_LOOM_CLOTH", (32, 43, 2.6), 0, 1)]
    return b


def stalk_windows(b, line):
    for y in (14, 29, 48, 67):
        r = float(np.interp(y, [p[1] for p in line], [p[0] for p in line]))
        for a in ((90, 180, 270) if y < 20 else (0, 90, 180, 270)):
            b.pane(b.side(a, r, y), a, 2.6, 4.2, 0)


def bellstalk():
    """Skyline landmark, 140 studs: a fluted stalk with a vine up it, an open bell room (BM_BELLROOM), three stems that arch out and hang bells."""
    b, line = Home(), [(12.6, 5), (10.2, 18), (8.6, 36), (7.8, 56), (8.6, 72), (11, 82)]
    s, pick = b.body, np.random.default_rng(8)
    lathe(s, (0, 0, 0), [(19, -5), (18.4, 2), (19, 2.2), (19, 3.1), (14, 3.3), (14, 5.8), (14.5, 5.9), (14.5, 6.4), (12, 6.5)], lambda i, k: shade(FOOTING, 1.1 if i in (1, 2, 4, 6) else 0.97 - 0.05 * (k % 3)), 8)
    base_stones(s, 18.6, (0, 0), 8, pick, keep=0.6)
    fine = [(float(np.interp(y, [p[1] for p in line], [p[0] for p in line])), y) for y in np.linspace(5, 82, 23)]
    lathe(s, (0, 0, 0), fine, lambda i, k: shade(IVORY, 0.93 + 0.035 * ((i * 5 + k * 3) % 4)), 8)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        tube(s, [(math.sin(a) * r, y, math.cos(a) * r) for r, y in line], [0.95, 0.85, 0.78, 0.74, 0.78, 0.9], shade(IVORY, 1.05), 7)
        s.cylinder((math.sin(a) * 12.5, 6.2, math.cos(a) * 12.5), 1.5, 1.2, BRASS2, 8, 1.1)
    for y, r in ((20, 10.0), (38, 8.6), (58, 8.0)):
        lathe(s, (0, 0, 0), [(r, y - 1), (r + 1.2, y - 0.6), (r + 1.2, y), (r + 1.6, y + 0.2), (r + 1.6, y + 0.8), (r, y + 1.1)], lambda i, k: BRASS if i in (2, 3) else BRASS2, 8)
    b.door((0, 3.2, 12.3), name="BM_LEAF_PAIR", steps=False)
    s.box((0, 0.2, 18.8), (10, 3.6, 5), shade(FOOTING, 1.08), top=0.985).box((0, -1, 22.2), (12, 4.2, 4), FOOTING, top=0.985)
    b.porch(0, 11.6, 14.6)
    for x in (-1, 1):
        b.lantern((x * 5.3, 9.6, 11.9), 0)
    stalk_windows(b, line)
    # A bellflower vine winding up between the windows.
    turns = np.linspace(0, 1, 46)
    vine = [(math.sin(0.6 + t * 9.6) * (float(np.interp(3 + t * 74, [p[1] for p in line], [p[0] for p in line])) + 0.55), 3 + t * 74, math.cos(0.6 + t * 9.6) * (float(np.interp(3 + t * 74, [p[1] for p in line], [p[0] for p in line])) + 0.55)) for t in turns]
    tube(s, vine, [0.75 - 0.5 * t for t in turns], lambda i, k: shade(STEM, 0.88 + 0.1 * (k % 2)), 5)
    for k in range(3, 45, 1):
        p, out = np.array(vine[k]), np.array((vine[k][0], 0, vine[k][2])) / math.hypot(vine[k][0], vine[k][2])
        across, q = np.cross(out, (0, 1, 0)), 1.7 - 0.016 * k
        lift = 1 if k % 2 else -0.7
        s.hull([p + out * 0.2, p + out * 0.9 * q + across * 0.55 * q + (0, lift * q, 0), p + out * 0.9 * q - across * 0.55 * q + (0, lift * q, 0), p + out * 0.7 * q + (0, 2.0 * lift * q, 0), p + out * 1.25 * q + (0, lift * q, 0)], MINT[k % 3])
        if k % 5 == 0:
            s.cylinder(tuple(p + out * 1.5 - (0, 0.9, 0)), 0.95, 1.5, BELL[2], 6, 0.2)
    # Arching stems, a flower cap over each bell.
    for turned, y, reach, size in ((90, 60, 25, 5.4), (-90, 47, 21, 4.6), (180, 34, 19, 4)):
        t = math.radians(turned)
        path = [(7, 0), (reach * 0.25, 7.6), (reach * 0.42, 13), (reach * 0.56, 16.4), (reach * 0.70, 18), (reach * 0.84, 17.4), (reach * 0.95, 14.8), (reach, 11)]
        tube(s, [(math.sin(t) * q, y + h, math.cos(t) * q) for q, h in path], [1.5, 1.3, 1.16, 1.04, 0.92, 0.8, 0.7, 0.6], lambda i, k: shade(STEM, 0.88 + 0.07 * (k % 3)), 9)
        x, h, z = math.sin(t) * reach, y + 11, math.cos(t) * reach
        lathe(s, (x, h - 3.4, z), [(size * 0.9, -0.2), (size * 1.28, -1.1), (size * 1.12, 0.6), (size * 0.86, 1.6), (size * 0.5, 2.7), (0.5, 3.8)], lambda i, k: shade(BELL[k // 2 % 3], 0.7 if i == 0 else 1.0 + 0.05 * (i % 2)), 16, step=0.86)
        for part in ("BM_BELL", "BM_CLAPPER"):
            b.fits.append((part, (x, h - 2.4, z), turned, size / 5))
        b.fits.append(("BM_BANNER", (math.sin(t) * reach * 0.5, y + 13.6, math.cos(t) * reach * 0.5), turned + 90, 1.5))
    b.fits.append(("BM_BELLROOM", (0, 0, 0), 0, 1))
    for part in ("BM_BELL", "BM_CLAPPER"):
        b.fits.append((part, (0, 104, 0), 0, 1.4))
    b.fits.append(("BM_DROP_BELL", (11 * 0.65, 132 + 11 * 0.33, 0), 0, 2.0))
    return b


def bellroom():
    """Top of the Bell Stalk: gallery, columns and the great flower."""
    b = Home()
    s = b.body
    lathe(s, (0, 0, 0), [(8.4, 78.6), (11, 81), (15.2, 84), (15.8, 84.4), (15.8, 85.2), (8, 85.5)], lambda i, k: shade(BELL[k // 2 % 2], 1.0 + 0.06 * (i % 2)) if i < 2 else BRASS2 if i == 2 else shade(IVORY, 0.94), 16)
    for k in range(8):
        a, c = math.pi * (k + 0.5) / 4, math.pi * (k + 1.5) / 4
        p = lambda q, y, t: (math.sin(t) * q, y, math.cos(t) * q)  # noqa: E731
        tube(s, [p(12, 85, a), p(12, 88, a), p(12, 96, a), p(12, 105, a)], [0.95, 0.9, 0.82, 0.78], lambda i, j: shade(IVORY, 1.02 - 0.05 * (j % 2)), 10)
        s.cylinder(p(12, 85.2, a), 1.4, 1.3, BRASS2, 10, 1.05).cylinder(p(12, 101.8, a), 0.85, 1.4, BRASS, 10, 1.5)
        tube(s, [p(12, 99.4, a), p(11.4, 101.6, a + 0.22), p(11.15, 102.6, (a + c) / 2), p(11.4, 101.6, c - 0.22), p(12, 99.4, c)], [0.42] * 5, BRASS2, 6)
        s.beam(p(14.4, 88.7, a), p(14.4, 88.7, c), 0.6, BRASS, 6).beam(p(14.4, 86.1, a), p(14.4, 86.1, c), 0.35, BRASS2, 4)
        for e in range(6):
            q = (np.array(p(14.4, 0, a)) * (1 - e / 6) + np.array(p(14.4, 0, c)) * e / 6)
            s.cylinder((q[0], 85, q[2]), 0.45 if e == 0 else 0.2, 3.7, BRASS2 if e else IVORY, 6 if e == 0 else 4)
    s.beam((-11.5, 104.4, 0), (11.5, 104.4, 0), 1.5, WOOD, 8).beam((0, 104.6, -11.5), (0, 104.6, 11.5), 1.3, WOOD, 8).cylinder((0, 103.4, 0), 1.2, 2, BRASS2, 8)
    flower_roof(b, (0, 103, 0), 21, 29, petals=8, stem=11, courses=11, hang=False)
    return s


# ---------------------------------------------------------------- the bolder town: ink timbers, swept roofs with horned corners
def skin(s, at, courses, across, colors, middle, seed=0, thick=0.5, tip=0.35):
    """Pointed slates lapped over a curved surface. at(u, t) is a point of it, u along and t up; across(t) slates to a course."""
    pick = np.random.default_rng(seed)
    for j in range(courses):
        t0, t1 = j / courses, (j + 1) / courses
        n = max(1, across(t0))
        for i in range(n):
            a, c = i / n + 0.006, (i + 1) / n - 0.006
            low, high = max(0.0, t0 - 0.03 - pick.uniform(0, 0.025)), t1
            p = [np.array(at(u, t), float) for u, t in ((a, low), (c, low), (c, high), (a, high))]
            out = np.cross(p[1] - p[0], (p[2] + p[3]) / 2 - p[0])
            out /= np.linalg.norm(out)
            out = out if out @ (p[0] - np.array(middle)) > 0 else -out
            down = (p[0] + p[1] - p[2] - p[3]) / 2
            nose = (p[0] + p[1]) / 2 + down * tip * 0.5 / max(np.linalg.norm(down), 0.1)
            s.hull([p[0] + out * thick, p[1] + out * thick, nose + out * (thick + 0.1), p[0], p[1], p[2] + out * thick * 0.3, p[3] + out * thick * 0.3, p[2] - out * 0.1, p[3] - out * 0.1],
                   shade(colors[pick.integers(len(colors))], pick.uniform(0.93, 1.07) * (0.92 + 0.08 * (j % 2))))


def horn(s, a, out, size, color, tipped=BRASS, sides=5):
    """Curling horn that leaves point a along out and turns upward."""
    a, out = np.array(a, float), np.array(out, float) / np.linalg.norm(out)
    path = [a - out * 0.35 * size, a + (out * 0.32 + (0, 0.05, 0)) * size, a + (out * 0.62 + (0, 0.3, 0)) * size, a + (out * 0.72 + (0, 0.68, 0)) * size, a + (out * 0.62 + (0, 1.05, 0)) * size]
    tube(s, path, [0.17 * size, 0.15 * size, 0.115 * size, 0.07 * size, 0.01 * size], lambda i, k: tipped if i > 1 else shade(color, 0.92 + 0.08 * (k % 2)), sides)


def horn_roof(n, r, h, colors, trim=INK, courses=6, lean=(0, 0), horns=4.0, seed=3, broad=3.6):
    """Swept roof on n sides standing at Y = 0: its corners ride up into horns and the top is drawn out to a hook."""
    s = Shape()

    def at(k, u, t):
        q = r * (0.05 + 0.95 * (1 - t) ** 1.55)
        a, b = (np.array((math.sin(2 * math.pi * (k + e) / n), 0, math.cos(2 * math.pi * (k + e) / n))) * q for e in (-0.5, 0.5))
        e = (1 - t) ** 3 * abs(2 * u - 1) ** 2.4
        p = (a + (b - a) * u) * (1 + 0.13 * e)
        return p[0] + lean[0] * t ** 1.4, h * t + 0.13 * h * e, p[2] + lean[1] * t ** 1.4
    grid = (0, 0.12, 0.3, 0.55, 0.8, 1)
    core = [[np.array(at(k, u, t)) * (0.97, 1, 0.97) + (0, -0.25, 0) for k in range(n) for u in (0, 0.25, 0.5, 0.75)] for t in grid]
    loft(s, [[p * (0.7, 1, 0.7) + (0, 0.7, 0) for p in core[0]]] + core, lambda i, k: shade(trim, 0.8) if i == 0 else shade(colors[1], 0.55))
    side = 2 * r * math.sin(math.pi / n)
    for k in range(n):
        skin(s, lambda u, t, k=k: at(k, u, t), courses, lambda t: round(side * (0.05 + 0.95 * (1 - t) ** 1.55) / broad), colors, (0, h * 0.3, 0), seed + k)
        edge = [np.array(at(k, 0, t)) for t in (1, 0.8, 0.6, 0.4, 0.22, 0.1, 0)]
        tube(s, edge, [0.35, 0.42, 0.5, 0.56, 0.62, 0.66, 0.7], lambda i, j: shade(trim, 1.1 + 0.12 * (j % 2)), 5)
        out = edge[-1] * (1, 0, 1)
        horn(s, edge[-1], out, horns, trim)
        a, b = edge[-1], np.array(at(k, 1, 0))
        low = [np.array(at(k, u, 0)) + (0, -0.35, 0) for u in (0, 0.25, 0.5, 0.75, 1)]
        tube(s, low, [0.5] * 5, shade(trim, 1.25), 4)
    x, z = lean
    lathe(s, (x, h - 1.4, z), [(0.95, 0), (1.35, 0.5), (0.9, 1.1), (0.6, 1.9)], lambda i, k: BRASS if i == 1 else BRASS2, 8)
    tube(s, [(x, h, z), (x + 0.2, h + 2.4, z), (x + 1.2, h + 4.6, z), (x + 2.6, h + 5.6, z), (x + 3.4, h + 5.2, z)], [0.6, 0.48, 0.34, 0.2, 0.03], lambda i, k: trim if i < 2 else BRASS, 6)
    return s


def prow_roof(w, d, h, colors, trim=INK, courses=6, rise=5.0, n=7, seed=5, reach=3.5):
    """Swept two-sided roof, ridge along Z, eaves at Y = 0 and X = +-w/2. The ridge climbs and juts forward like a ship's prow."""
    s = Shape()

    def at(e, u, t):
        k, z = 2 * u - 1, (u - 0.5) * d
        up = rise * max(0, k) ** 2.2 + rise * 0.45 * max(0, -k) ** 2.2
        return e * w / 2 * ((1 - t) ** 1.45) * (1 + 0.05 * abs(k) ** 3), h * t + up * (0.25 + 0.75 * t), z + reach * t ** 1.3 * max(0, k) ** 2 - reach * 0.4 * t * max(0, -k) ** 2
    us, ts = np.linspace(0, 1, 7), (0, 0.2, 0.45, 0.7, 1)
    for i in range(6):
        for j in range(4):
            for e in (-1, 1):
                s.hull([np.array(at(e, u, t)) + (0, o, 0) for u in us[i:i + 2] for t in ts[j:j + 2] for o in (-0.75, 0.05)], shade(trim, 0.85))
    for e in (-1, 1):
        skin(s, lambda u, t, e=e: at(e, u, t), courses, lambda t: n + (round(t * courses) % 2), colors, (0, h * 0.2, 0), seed + e)
        for u, z in ((0, -1), (1, 1)):  # tusks up the gables, crossing over the ridge
            edge = [np.array(at(e, u, t)) + (0, 0.3, z * 0.3) for t in (0, 0.2, 0.45, 0.7, 0.92)]
            past = edge[-1] + np.array((-e * 2.0, 2.6, z * 0.6)), edge[-1] + np.array((-e * 3.4, 5.6, z * 1.4)), edge[-1] + np.array((-e * 3.5, 8.0, z * 2.6))
            tube(s, [edge[0] + (e * 1.6, 1.7, 0), edge[0] + (e * 1.0, 0.3, 0)] + edge + list(past), [0.05, 0.5, 0.75, 0.8, 0.78, 0.74, 0.7, 0.55, 0.36, 0.04], lambda i, k: BRASS if i > 7 or i < 1 else shade(trim, 1.15 + 0.12 * (k % 2)), 6)
    top = [np.array(at(1, u, 1)) + (0, 0.35, 0) for u in us]
    tube(s, top, [0.75] * 7, shade(trim, 1.2), 6)
    return s


def pointed(w, h, shutters=None, boxed=False):
    """Bold window: a pointed light in fat ink-dark jambs under a horned brow. Origin at the middle, wall at Z = 0. Frame, lit pane."""
    s, lit, rise = Shape(), Shape(), w * 0.8
    out = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (w * 0.3, h / 2 + rise * 0.6), (0, h / 2 + rise), (-w * 0.3, h / 2 + rise * 0.6), (-w / 2, h / 2)]
    slab(lit, out, 0.02, 0.2, GLOW)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((w / 2, -h / 2 - 0.2), (w / 2 + 0.8, -h / 2 - 0.2), (w / 2 + 0.65, h / 2), (w / 2, h / 2)) for z in (-0.3, 0.75)], INK2)
        s.hull([(e * x, y, z) for x, y in ((w / 2 - 0.05, h / 2 - 0.1), (w / 2 + 0.95, h / 2 - 0.1), (0, h / 2 + rise + 1.3), (0, h / 2 + rise - 0.1), (w * 0.3, h / 2 + rise * 0.58)) for z in (-0.3, 0.95)], INK)
        if shutters:
            s.box((e * (w / 2 + 0.95 + w * 0.22), 0, 0.35), (w * 0.44, h, 0.35), shutters).box((e * (w / 2 + 0.95 + w * 0.22), h * 0.2, 0.55), (w * 0.44, 0.35, 0.25), BRASS2).box((e * (w / 2 + 0.95 + w * 0.22), -h * 0.25, 0.55), (w * 0.44, 0.35, 0.25), BRASS2)
    s.box((0, -h / 2 - 0.35, 0.45), (w + 2.1, 0.6, 1.7), shade(IVORY, 0.92)).box((0, 0, 0.22), (0.26, h * 1.35, 0.3), INK).box((0, -h * 0.08, 0.22), (w, 0.26, 0.28), INK)
    s.cylinder((0, h / 2 + rise + 0.6, 0.35), 0.35, 1.7, BRASS, 5, 0)
    if boxed:
        s.box((0, -h / 2 - 1.05, 1.1), (w + 1.2, 0.9, 1.3), WOOD)
        for k in range(3):
            blob(s, ((k - 1) * w * 0.4, -h / 2 - 0.45, 1.15), (1.6, 1.1, 1.3), MINT[0], MINT[1], MINT[2], 8, k)
        s.cylinder((0.6, -h / 2 - 0.1, 1.6), 0.38, 0.6, ACCENT[2], 5, 0.1).cylinder((-0.7, -h / 2 - 0.05, 1.6), 0.38, 0.6, ACCENT[0], 5, 0.1)
    return s, lit


def storey(s, r0, r1, y0, y1, n=6, at=(0, 0), yaw=0, braces=(), seed=1, tone=IVORY):
    """Plaster walls that widen upward between fat ink timbers. A flat side faces +Z at yaw 0. braces: sides that get a crossed pair."""
    w = Shape()
    lathe(w, (0, 0, 0), [(r0, y0), ((r0 + r1) / 2 * 0.99, (y0 + y1) / 2), (r1, y1)], lambda i, k: shade(tone, 0.95 + 0.045 * ((k * 2 + i + seed) % 3)), n)
    lathe(w, (0, 0, 0), [(r0 + 0.1, y0 - 0.1), (r0 + 1.0, y0 + 0.1), (r0 + 1.0, y0 + 1.0), (r0 + 0.1, y0 + 1.3)], lambda i, k: INK2 if i else INK, n)
    lathe(w, (0, 0, 0), [(r1 + 0.1, y1 - 1.5), (r1 + 1.0, y1 - 1.1), (r1 + 1.3, y1), (r1, y1 + 0.1)], lambda i, k: INK2 if i == 1 else INK, n)
    for k in range(n):
        a, b = 2 * math.pi * (k + 0.5) / n, 2 * math.pi * k / n
        p = lambda q, y, a=a: (math.sin(a) * q, y, math.cos(a) * q)  # noqa: E731
        w.beam(p(r0 + 0.15, y0 - 0.3), p(r1 + 0.25, y1), 1.75, shade(INK, 1.0 + 0.1 * (k % 2)), 6)
        w.cylinder(p(r0 + 0.2, y0 + 1.0), 1.25, 0.8, BRASS2, 6, 1.0)
        if k in braces:
            face, half = r0 * math.cos(math.pi / n) + 0.15, r0 * math.sin(math.pi / n) - 0.6
            grow = (r1 - r0) * math.cos(math.pi / n)
            for e in (-1, 1):
                lo, hi = (np.array((math.sin(b) * q + math.cos(b) * x, y, math.cos(b) * q - math.sin(b) * x)) for q, x, y in ((face, -e * half, y0 + 1.2), (face + grow, e * half, y1 - 1.2)))
                w.beam(lo, hi, 0.85, INK, 4)
    s.add(w, (at[0], 0, at[1]), yaw)


def plinth(s, r, n=6, at=(0, 0), yaw=0, seed=1, deep=4.0):
    """Pale footing of a many-sided building, its blocks proud."""
    w = Shape()
    lathe(w, (0, 0, 0), [(r + 0.5, -deep), (r + 0.2, 1.7), (r + 0.7, 1.8), (r + 0.7, 2.5), (r - 0.6, 2.6)], lambda i, k: shade(FOOTING, 1.1 if i > 1 else 0.94 - 0.05 * ((k + seed) % 3)), n)
    base_stones(w, r + 0.3, (0, 0), n, np.random.default_rng(seed), keep=0.5)
    s.add(w, (at[0], 0, at[1]), yaw)


def bold(home, at, yaw, w=2.6, h=4.2, shutters=None, boxed=False):
    s, lit = pointed(w, h, shutters, boxed)
    home.frames.add(s, at, yaw)
    home.lit.add(lit, at, yaw)


def cot():
    """Six-sided cottage under a horned hat. The roof, hood and chimney are parts, chosen for each lot."""
    b = Home()
    plinth(b.body, 11.6)
    storey(b.body, 10.6, 12.0, 2.4, 13, braces=(2, 4))
    b.door(b.side(0, 11.0, 1.2, sides=6))
    for a in (60, 120, 180, 240, 300):
        bold(b, b.side(a, 11.5, 7.6, sides=6), a, 2.6, 3.8, ACCENT[1] if a in (120, 240) else None, a in (60, 300))
    b.lantern((4.2, 8.4, 9.9))
    return b


def spire():
    """Crooked tower house: three square rooms, each wider than the last and turned on it, leaning over the street."""
    b, s = Home(), None
    s = b.body
    plinth(s, 12.0, 4, seed=2)
    rooms = ((10.4, 11.2, 2.4, 13.5, 0, 0, 0), (11.6, 12.3, 14.2, 25.5, 0.8, 0.4, 7), (12.8, 13.8, 26.2, 36.5, 2.0, 1.2, -5))
    for k, (r0, r1, y0, y1, x, z, yaw) in enumerate(rooms):
        storey(s, r0, r1, y0, y1, 4, (x, z), yaw, braces=((3,), (1, 3), (2,))[k], seed=k)
        if k:
            for c in range(4):  # brackets under the jetty
                a = math.radians(45 + 90 * c + yaw)
                q = rooms[k - 1][1]
                s.beam((rooms[k - 1][4] + math.sin(a) * (q - 0.6), y0 - 5, rooms[k - 1][5] + math.cos(a) * (q - 0.6)), (x + math.sin(a) * (r0 + 0.9), y0 - 0.2, z + math.cos(a) * (r0 + 0.9)), 1.2, INK2, 5)
    b.door(b.side(0, 10.9, 1.2, sides=4))
    for k, (r0, r1, y0, y1, x, z, yaw) in enumerate(rooms):
        for a in ((90, 180) if k == 0 else (0, 90, 270) if k == 1 else (0, 90, 180, 270)):
            y = y0 + 5.0
            p = turn(b.side(a, r0 + (r1 - r0) * 0.45, y, sides=4), yaw)
            if not (k == 1 and a == 270 or k == 2 and a == 180):
                bold(b, (p[0] + x, y, p[2] + z), a + yaw, 2.8 if k else 2.4, 4.0, ACCENT[1] if k == 1 and a == 0 else None, k == 2 and a == 0)
    b.lantern((4.0, 8.4, 7.9))
    return b


def prow():
    """Two-storey house end on to the street, its gable leaning out like a ship's bow. The roof is a part."""
    b, w, d = Home(), 19, 21
    s = b.body
    s.box((0, -0.9, 0), (w + 1.6, 6.4, d + 1.6), shade(FOOTING, 0.94)).box((0, 2.4, 0), (w + 2.4, 0.7, d + 2.4), shade(FOOTING, 1.1))
    pick = np.random.default_rng(4)
    for yaw, wide, deep in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
        for x in np.arange(-wide / 2 + 1, wide / 2, 3.5):
            for y in (1.2, -0.4):
                if pick.uniform() < 0.6:
                    s.box(tuple(turn((x + (y < 0) * 1.4, y, deep / 2 + 0.8), yaw)), (pick.uniform(2.3, 3.2), 1.35, 0.8), shade(FOOTING, pick.choice([0.85, 0.96, 1.08])), yaw, top=0.95)
    s.hull([(x * w / 2, 2.7, z * d / 2) for x in (-1, 1) for z in (-1, 1)] + [(x * w / 2, 13, z * d / 2) for x in (-1, 1) for z in (-1, 1)], IVORY)
    s.hull([(x * (w / 2 + 0.8), 13.6, z) for x in (-1, 1) for z in (-d / 2 - 0.5, d / 2 + 1.4)] + [(x * (w / 2 + 1.1), 21.5, z) for x in (-1, 1) for z in (-d / 2 - 0.7, d / 2 + 2.6)], shade(IVORY, 0.97))
    ww, hh = (w + 9) / 2, 17.0  # gable filling, set inside the swept roof (eaves at 19)
    for t0, t1 in ((0.12, 0.3), (0.3, 0.5), (0.5, 0.75), (0.75, 0.95)):
        s.hull([(e * max(0.1, ww * (1 - t) ** 1.45 - 0.7), 19 + hh * t, z) for e in (-1, 1) for t in (t0, t1) for z in (-d / 2 - 0.6, d / 2 + 2.6 + t * 2)], shade(IVORY, 1.0 - 0.03 * (t0 > 0.4)))
    for y, o, front in ((3.2, 0.5, 0.3), (13.2, 1.1, 1.2), (21.2, 1.4, 2.9)):  # ring beams
        for z in (-d / 2 - 0.4, d / 2 + front):
            s.box((0, y, z), (w + 2 * o, 1.3, 1.3), INK if y > 5 else INK2)
        for e in (-1, 1):
            s.box((e * (w / 2 + o - 0.4), y, front / 2 - 0.1), (1.3, 1.3, d + front + 0.6), INK if y > 5 else INK2)
    for x in (-1, 1):
        for z, lean in ((-1, 0), (1, 1.4)):
            s.beam((x * w / 2, 2.6, z * d / 2), (x * w / 2, 13, z * d / 2), 2.1, INK, 6).beam((x * (w / 2 + 0.8), 13, z * d / 2 + lean), (x * (w / 2 + 1.1), 21.5, z * d / 2 + lean * 1.8), 2.0, INK, 6)
            s.cylinder((x * w / 2, 2.7, z * d / 2), 1.6, 1.0, BRASS2, 6, 1.2)
        s.beam((x * w / 2, 8.4, d / 2 + 0.2), (x * (w / 2 + 0.7), 12.8, d / 2 + 1.8), 1.0, INK2, 5)
        s.beam((x * 7.6, 14.2, d / 2 + 1.6), (x * 2.6, 20.6, d / 2 + 2.5), 0.9, INK, 4).beam((x * 9.6, 22, d / 2 + 3.0), (x * 1.0, 33.5, d / 2 + 4.8), 0.9, INK, 4)
        for z in (-6, 5):
            s.beam((x * (w / 2 + 1.05), 14.0, z - 2.6), (x * (w / 2 + 1.3), 20.8, z + 2.6), 0.85, INK, 4)
    b.door((0, 1.2, d / 2 + 0.05))
    bold(b, (0, 17.2, d / 2 + 2.05), 0, 3.6, 4.4, ACCENT[1], True)
    bold(b, (0, 26.0, d / 2 + 3.4), 0, 2.2, 3.0)
    for x in (-1, 1):
        for z in (-5.5, 5):
            bold(b, (x * w / 2, 8, z), x * 90, 2.6, 4)
        bold(b, (x * 6.6, 8, d / 2), 0, 2.0, 3.6)
    bold(b, (-4, 17.4, -d / 2 - 0.6), 180, 2.6, 4)
    bold(b, (4, 8, -d / 2), 180, 2.6, 4)
    b.lantern((3.9, 8.6, d / 2 + 0.2))
    return b


def forge():
    """Bell foundry: an open hall on fat pillars with a furnace at the back and a crowned stack. Fire, ladle and bellows are parts."""
    b, w, d = Home(), 32, 23
    s, pick = b.body, np.random.default_rng(6)
    s.box((0, -1.4, 0), (w + 1, 6.0, d + 1), shade(FOOTING, 0.94)).box((0, 1.7, 0), (w + 1.8, 0.7, d + 1.8), shade(FOOTING, 1.08))
    s.box((0, -1.2, d / 2 + 2.4), (13, 4.0, 4.6), shade(FOOTING, 1.02), top=0.98).box((0, -1.9, d / 2 + 5.0), (15, 3.8, 4), FOOTING, top=0.98)
    for x in range(8):  # floor flags
        for z in range(4):
            s.box(((x - 3.5) * 3.9, 2.05, (z - 0.9) * 4.6), (3.7, 0.3 + pick.uniform(0, 0.12), 4.3), shade(STONE2, pick.uniform(0.72, 0.95)))
    s.box((0, 8, -d / 2 + 1.2), (w - 1, 12.4, 2.4), shade(STONE, 0.9))
    for x in (-1, 1):
        s.box((x * (w / 2 - 1.1), 8, -4.5), (2.2, 12.4, 13), shade(STONE, 0.94))
    for k in range(26):  # rough courses on the walls
        y, side_ = 3.2 + pick.integers(0, 6) * 1.8, pick.integers(0, 3)
        q = pick.uniform(-1, 1)
        e = side_ * 2 - 3
        p, yaw = ((e * (w / 2 + 0.05), y, -4.5 + q * 5), 90) if side_ else ((q * 14, y, -d / 2 - 0.05), 0)
        s.box(p, (pick.uniform(2.4, 3.6), 1.6, 0.8), shade(STONE, pick.choice([0.8, 0.98, 1.1])), yaw, top=0.95)
    for x in (-15, -7.4, 7.4, 15):  # pillars, spiked collars, brackets
        s.beam((x, 1.6, d / 2 - 1), (x, 14.4, d / 2 - 1), 2.7, INK, 6).cylinder((x, 1.9, d / 2 - 1), 2.1, 1.6, BRASS2, 6, 1.7).cylinder((x, 10.4, d / 2 - 1), 1.5, 0.9, BRASS, 6, 1.8)
        for e in (-1, 1):
            if abs(x + e * 3.4) < 16:
                s.beam((x, 9.6, d / 2 - 1), (x + e * 3.4, 13.6, d / 2 - 1), 1.1, INK2, 5)
        s.beam((x, 10.8, d / 2 - 0.4), (x, 11.6, d / 2 + 2.4), 0.7, BRASS, 5)
    for z in (d / 2 - 1, -d / 2 + 1.4):
        s.box((0, 14.4, z), (w + 1, 1.9, 2.2), INK)
    for x in (-1, 1):
        s.box((x * (w / 2 - 0.9), 14.4, 0), (2.0, 1.9, d), INK)
    s.box((-8, 7.4, -d / 2 + 4.4), (13, 11, 6.5), shade(STONE2, 0.8), top=0.86)  # furnace
    for k in range(7):
        a, c = (math.pi * (k + e) / 7 for e in (0.03, 0.97))
        s.hull([(-8 + math.cos(t) * q, 6.6 + math.sin(t) * q * 1.15, z) for t in (a, c) for q in (2.9, 4.3) for z in (-d / 2 + 6, -d / 2 + 8.4)], shade(FOOTING, 0.9 + 0.1 * (k % 2)))
    s.box((-8, 4.6, -d / 2 + 7.8), (5.8, 0.6, 1.0), INK).box((-8, 7, -d / 2 + 7.5), (5.6, 5.4, 0.7), 0x2A1E1C)
    for x in (-12, -4):
        s.box((x, 4.3, -d / 2 + 7.2), (1.6, 4.6, 2.0), shade(FOOTING, 0.85))
    stack = [(4.6, 12), (4.0, 24), (3.3, 38), (3.1, 40), (4.6, 42), (4.6, 43.5), (3.4, 43.7)]
    lathe(s, (-8, 0, -d / 2 + 4), stack, lambda i, k: INK if i in (3, 4) else shade(STONE, 0.84 + 0.08 * ((i + k) % 3)), 6)
    for y in (19, 30):
        q = float(np.interp(y, [p[1] for p in stack], [p[0] for p in stack]))
        lathe(s, (-8, y, -d / 2 + 4), [(q, 0), (q + 0.5, 0.1), (q + 0.5, 1.1), (q, 1.2)], BRASS2, 6)
    for k in range(6):
        a = math.pi * k / 3 + math.pi / 6
        horn(s, (-8 + math.sin(a) * 4.0, 43.2, -d / 2 + 4 + math.cos(a) * 4.0), (math.sin(a), 0, math.cos(a)), 2.8, INK)
    s.box((-8, 43.6, -d / 2 + 4), (4.4, 0.4, 4.4), 0x241E22)
    s.beam((13, 2, 9.4), (13, 22, 9.4), 1.7, INK, 6).beam((13, 20.4, 9.4), (13, 20.4, 18), 1.3, INK, 6).beam((13, 14, 9.6), (13, 20, 15), 0.9, INK2, 5)  # crane over the yard
    b.fits += [("BM_HOOK", (13, 19.8, 17.2), 0, 1), ("BM_FORGE_FIRE_GLOW", (-8, 4.9, -d / 2 + 8.0), 0, 1), ("BM_BELLOWS", (-15 + 4.0, 2.2, 1.6), 25, 1), ("BM_ANVIL", (1.5, 2.2, 3.5), 15, 1), ("BM_LADLE", (4, 13.2, 1.0), 0, 1), ("BM_FORGE_SMOKE", (-8, 43.8, -d / 2 + 4), 0, 1)]
    for x in (3, 10):
        bold(b, (x, 8.6, -d / 2 - 0.1), 180, 2.8, 4)
    b.lantern((-7.4, 8.8, d / 2 + 0.4))
    b.lantern((7.4, 8.8, d / 2 + 0.4))
    return b


def brewhouse():
    """Dew brewery: a great copper still squats on a six-sided hall, its swan neck running down to a cooling tank."""
    b = Home()
    s = b.body
    plinth(s, 13.6, at=(-5, 0), seed=5)
    storey(s, 12.6, 13.8, 2.4, 13, at=(-5, 0), braces=(5, 1), seed=2)
    lathe(s, (-5, 0, 0), [(13, 12.6), (16.4, 13.6), (16.9, 14.2), (16.9, 15), (9, 15.1)], lambda i, k: shade(WOOD, 0.95 + 0.07 * (k % 2)) if i == 3 else INK2 if i else INK, 6)
    for k in range(6):  # spiked rail, open over the door
        a, c = (math.radians(60 * (k + e)) for e in (-0.5, 0.5))
        p, q = (np.array((-5 + math.sin(t) * 16.1, 15, math.cos(t) * 16.1)) for t in (a, c))
        horn(s, p + (0, 0.4, 0), (math.sin(a), 0, math.cos(a)), 3.6, INK)
        s.beam(p + (0, 1.9, 0), q + (0, 1.9, 0), 0.6, INK2, 5)
        for e in (0.2, 0.4, 0.6, 0.8):
            s.cylinder(tuple(p + (q - p) * e), 0.32, 3.2, INK, 4, 0.05)
    b.door(b.side(0, 13.0, 1.2, (-5, 0), 6), name="BM_DOOR")
    for a in (60, 120, 180, 240, 300):
        bold(b, b.side(a, 13.2, 7.6, (-5, 0), 6), a, 3.0, 4.2, None, a == 300)
    b.lantern((-0.8, 8.4, 11.6))
    lathe(s, (14.5, 0, -2), [(6.0, -4), (5.6, 1.4), (6.1, 1.5), (6.1, 2.2), (5, 2.3)], lambda i, k: shade(FOOTING, 0.95 + 0.06 * (k % 2)), 8)
    lathe(s, (14.5, 0, -2), [(4.4, 2.2), (5.2, 5), (5.2, 8), (4.5, 11.4), (4.8, 11.6), (4.8, 12.2), (4, 12.3)], lambda i, k: INK2 if i > 3 else shade(WOOD, 1.0 + 0.1 * (k % 2)), 12)
    for y, q in ((3.6, 4.9), (9.4, 5.0)):
        lathe(s, (14.5, y, -2), [(q, 0), (q + 0.3, 0.1), (q + 0.3, 0.9), (q, 1.0)], BRASS2, 12)
    s.beam((14.5, 3.6, 2.8), (14.5, 3.6, 5.0), 0.7, BRASS, 6).beam((14.5, 3.9, 4.6), (14.5, 2.8, 4.6), 0.5, BRASS, 6)
    b.fits += [("BM_STILL", (-5, 15, 0), 0, 1), ("BM_STILL_GLOW", (-5, 15, 0), 0, 1)]
    return b


def still():
    """The copper still, its neck and hoops. Origin on the deck; the tank's mouth is 19.5 east, 2 north and 2.7 below."""
    s, copper = Shape(), (0xB2683C, 0xA35A33, 0xC07A4A)
    body = [(6.6, 0), (9.8, 3), (10.6, 7), (9.6, 11.5), (6.4, 15.5), (3.4, 18), (2.4, 21)]
    lathe(s, (0, 0, 0), body, lambda i, k: shade(copper[(k + i) % 3], 0.8 if i == 0 else 1 + 0.03 * i), 16)
    for y in (2.4, 7, 12.6):
        q = float(np.interp(y, [p[1] for p in body], [p[0] for p in body]))
        lathe(s, (0, y, 0), [(q - 0.2, -0.6), (q + 0.6, -0.4), (q + 0.6, 0.4), (q - 0.4, 0.7)], lambda i, k: BRASS if i == 1 else BRASS2, 16)
        for k in range(8):
            a = math.pi * k / 4 + 0.2
            s.cylinder((math.sin(a) * (q + 0.5), y, math.cos(a) * (q + 0.5)), 0.34, 0.4, BRASS, 5, 0.1, yaw=math.degrees(a), pitch=90)
    path = [(0, 20, 0), (0.3, 24, 0), (3, 27.6, 0), (7.6, 28.4, -0.3), (12.6, 25.6, -0.9), (16.4, 18, -1.6), (18.6, 8, -1.9), (19.5, -3, -2)]
    tube(s, path, [2.5, 2.2, 2.0, 1.8, 1.55, 1.3, 1.15, 1.1], lambda i, k: shade(copper[(k + i) % 3], 1.05), 9)
    for i in (1, 3, 5):
        p, q = np.array(path[i]), np.array(path[i + 1])
        u = (q - p) / np.linalg.norm(q - p)
        s.beam(p - u * 0.5, p + u * 0.5, 5.0 - i * 0.35, BRASS, 9)
    for k in range(4):
        a = math.pi * k / 2 + 0.785
        s.beam((math.sin(a) * 9.8, 0, math.cos(a) * 9.8), (math.sin(a) * 8.6, 4.6, math.cos(a) * 8.6), 1.4, INK, 5)
    s.cylinder((-3.4, 17, 0), 0.9, 4.4, BRASS, 8, 0.7).cylinder((-3.4, 21.2, 0), 1.3, 0.7, INK, 8, 0.5)
    s.cylinder((0, 6.4, 10.1), 2.7, 0.9, INK, 10, pitch=90)
    return s


def leanto():
    """Side store: a flat deck a jump off the ground, open at the front. Good for climbing to a roof."""
    s = Shape().box((0, -1.4, 0), (9, 4, 7), FOOTING)
    for x in (-3.8, 3.8):
        for z in (-2.8, 2.8):
            s.beam((x, 0, z), (x, 6.2, z), 1.3, INK, 5)
    s.box((0, 3.6, -3), (8, 5.4, 0.5), shade(WOOD, 0.8))
    for x in (-4.1, 4.1):
        s.box((x, 3.2, 0), (0.5, 4.4, 5.6), shade(WOOD, 0.9))
    for k in range(5):
        s.box((-4.2 + k * 2.1, 6.5, 0), (2.0, 0.8, 9.2 + 0.5 * (k % 2)), shade(WOOD, 1.05 + 0.1 * (k % 3)))
    s.beam((-5.4, 5.8, 3.6), (5.4, 5.8, 3.6), 0.8, INK, 5)
    s.cylinder((-1.8, 0.4, 0), 1.5, 3.4, shade(WOOD, 1.2), 9, 1.3).cylinder((-1.8, 1.2, 0), 1.62, 0.4, BRASS2, 9).box((1.8, 1.7, -0.6), (2.8, 2.6, 2.6), shade(WOOD, 1.1), yaw=12)
    return s


def hood(color=ACCENT):
    """Horned timber hood over a door; its back is on the wall at Z = 0 and its foot at the door sill."""
    s = Shape()
    for x in (-1, 1):
        s.beam((x * 3.7, 6.4, 0.4), (x * 3.7, 9.8, 4.6), 0.9, INK, 5).beam((x * 3.7, 9.9, -0.2), (x * 3.7, 10.2, 5.4), 0.9, INK, 5)
        horn(s, (x * 3.9, 10.4, 5.2), (x * 0.5, 0, 1), 2.6, INK)
        for z0, z1 in ((0, 2.0), (2.0, 4.0), (4.0, 6.2)):
            s.hull([(x * u, y, z) for u, y in ((0, 13.6), (2.4, 11.8), (4.9, 11.0)) for z in (z0 + 0.03, z1 - 0.03)] + [(x * u, y - 0.6, z) for u, y in ((0, 13.6), (4.9, 11.0)) for z in (z0 + 0.03, z1 - 0.03)], shade(color[(int(z0) // 2 + (x > 0)) % 3], 1.0))
    s.beam((0, 13.7, -0.2), (0, 14.3, 7.4), 0.8, INK, 5).cylinder((0, 14.2, 7.2), 0.5, 2.0, BRASS, 5, 0, pitch=60)
    return s


def canopy(color=ACCENT):
    """Striped cloth over a door on two poles."""
    s = Shape()
    for k in range(6):
        x0, x1 = -4.8 + k * 1.6, -3.2 + k * 1.6
        line = [(11.6, 0), (10.6, 2.6), (9.9, 5.2), (9.6, 7.0), (8.4, 7.2)]
        loft(s, [[(x0, y, z), (x1, y, z), (x1, y + 0.22, z + 0.05), (x0, y + 0.22, z + 0.05)] for y, z in line], shade(color[0] if k % 2 else IVORY, 0.95))
        if k in (0, 5):
            s.beam((x0 + (k > 0) * 1.6, 7.4, 0), (x0 + (k > 0) * 1.6, 10.0, 5.4), 0.45, INK, 4)
        s.hull([(x0, 8.45, 7.15), (x1, 8.45, 7.15), (x0, 8.45, 7.35), (x1, 8.45, 7.35), ((x0 + x1) / 2, 7.4, 7.25)], color[0] if k % 2 else shade(IVORY, 0.95))
    return s


def stack():
    """Leaning stone chimney, foot at Y = 0, with a horned cap."""
    s, pick = Shape(), np.random.default_rng(3)
    s.hull([(x, y, z) for x, z in ((-1.7, -1.7), (1.7, -1.7), (1.7, 1.7), (-1.7, 1.7)) for y in (-8, 0)] + [(x * 0.8 + 1.0, 13, z * 0.8) for x, z in ((-1.7, -1.7), (1.7, -1.7), (1.7, 1.7), (-1.7, 1.7))], shade(STONE, 0.9))
    for j in range(8):
        for yaw in (0, 90, 180, 270):
            p = turn((pick.uniform(-0.6, 0.6), 0, 1.65 - j * 0.03), yaw)
            s.box((p[0] + max(0, j - 0.5) * 0.12, j * 1.6 + 0.6, p[2]), (pick.uniform(1.4, 2.4), 1.3, 0.55), shade(STONE, pick.choice([0.82, 0.96, 1.1])), yaw)
    s.box((1.0, 13.2, 0), (4.2, 1.0, 4.2), INK, top=1.1)
    for x in (-1, 1):
        for z in (-1, 1):
            horn(s, (1.0 + x * 1.7, 13.8, z * 1.7), (x, 0, z), 1.8, INK, BRASS2, 4)
    return s


# ---------------------------------------------------------------- tall pieces and gates
def watchtower():
    """Guard tower on four splayed trunks, 72 studs: ledges wind up it five studs apart to a horned lookout."""
    s = Shape()
    wide = lambda y: 9.4 - 4.0 * y / 44  # noqa: E731
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * wide(-5), -5, z * wide(-5)), (x * wide(46), 46, z * wide(46)), 2.3, shade(INK, 1.0 + 0.12 * (x == z)), 6)
            lathe(s, (x * 9.2, 0, z * 9.2), [(2.9, -5), (2.6, 1.6), (2.9, 1.7), (2.9, 2.5), (1.6, 2.6)], lambda i, k: shade(FOOTING, 0.92 + 0.07 * (k % 2)), 6)
    for j, y in enumerate((8, 20, 32)):
        w0, w1 = wide(y), wide(y + 11)
        for yaw in (0, 90, 180, 270):
            for e in (-1, 1):
                s.beam(turn((-e * w0, y, w0), yaw), turn((e * w1, y + 11, w1), yaw), 0.8, INK2, 4)
            s.beam(turn((-w0 - 1.4, y, w0), yaw), turn((w0 + 1.4, y, w0), yaw), 1.3, INK, 5)
    for k in range(8):  # ledges: a step up, a quarter turn on
        y, yaw = 4.8 + k * 4.9, 90 * (k % 4)
        w = wide(y)
        s.box(tuple(turn((1.5, y, w + 2.0), yaw)), (7.5, 0.9, 4.4), shade(WOOD, 1.0 + 0.1 * (k % 2)), yaw)
        for x in (-1, 4):
            s.beam(turn((x, y - 3.2, w), yaw), turn((x, y - 0.3, w + 3.4), yaw), 0.6, INK2, 4)
    s.box((0, 45.4, 0), (18, 1.6, 18), INK).box((0, 46.5, 0), (17, 0.7, 17), shade(WOOD, 1.1))
    for yaw in (0, 90, 180, 270):
        for x in (-7, -3.6, 0, 3.6, 7):
            s.box(tuple(turn((x, 48.6, 8.4), yaw)), (2.6, 4.2 + 0.8 * (x == 0), 0.7), ACCENT[1] if x == 0 else shade(WOOD, 0.9 + 0.1 * (x > 0)), yaw, top=0.8)
        s.beam(turn((-9, 47.8, 8.9), yaw), turn((9, 47.8, 8.9), yaw), 0.7, INK, 4)
        p = turn((7.4, 0, 7.4), yaw)
        s.beam((p[0], 46, p[2]), (p[0], 58, p[2]), 1.5, INK, 6)
        horn(s, (p[0] * 1.15, 46, p[2] * 1.15), (p[0], 0, p[2]), 4.6, INK)
    s.add(horn_roof(4, 14.5, 15, BELL, INK, 5, horns=5, seed=9), (0, 57.4, 0))
    s.beam((0, 57.6, -7), (0, 57.6, 7), 0.9, INK2, 5)
    return s


def dyetower():
    """Drying tower, 84 studs: crossed yards on four leaning masts. The long cloths are parts."""
    s = Shape()
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 10, -5, z * 10), (x * 1.6, 72, z * 1.6), 2.1, shade(INK, 1.0 + 0.12 * (x == z)), 6)
            lathe(s, (x * 9.6, 0, z * 9.6), [(2.7, -5), (2.4, 1.4), (2.7, 1.5), (2.7, 2.2), (1.4, 2.3)], lambda i, k: shade(FOOTING, 0.92 + 0.07 * (k % 2)), 6)
    for y, w, reach in ((22, 7.2, 14), (42, 5.1, 12.5), (62, 2.9, 10)):
        s.box((0, y, 0), (w * 2 + 3, 1.1, w * 2 + 3), INK2).box((0, y + 0.8, 0), (w * 2 + 1.6, 0.6, w * 2 + 1.6), shade(WOOD, 1.1))
        for yaw in (0, 90, 180, 270):
            s.beam(turn((0, y - 0.4, 0), yaw), turn((0, y + 1.6, reach + 2), yaw), 1.3, INK, 5)
            s.beam(turn((-4.6, y + 1.0, reach - 0.4), yaw), turn((4.6, y + 1.0, reach - 0.4), yaw), 0.8, WOOD, 5)
            tip = turn((0, y + 1.7, reach + 1.6), yaw)
            horn(s, tip, turn((0, 0, 1), yaw), 3.2, INK)
    for k in range(4):
        y, yaw = 4.8 + k * 4.6, k * 90 + 45
        s.box(tuple(turn((0, y, 11 - k * 0.5), yaw)), (6, 0.9, 4), shade(WOOD, 1.0 + 0.1 * (k % 2)), yaw)
    lathe(s, (0, 71, 0), [(2.8, 0), (3.6, 1), (3.2, 2), (1.6, 3.4), (1.0, 7)], lambda i, k: BRASS if i == 1 else INK2, 8)
    tube(s, [(0, 77, 0), (0.4, 81, 0), (2, 84, 0), (4.4, 85, 0), (6, 83.6, 0)], [1.0, 0.8, 0.55, 0.3, 0.04], lambda i, k: INK if i < 2 else BRASS, 6)
    return s


def chimespire():
    """Wind shrine: a twisted ivory blade 88 studs tall, hooked at the top. Two brass rings turn round it and chimes hang from its horns."""
    s, n = Shape(), 6
    lathe(s, (0, 0, 0), [(11.5, -5), (11, 1.0), (11.4, 1.1), (11.4, 1.8), (8.4, 1.9), (8.4, 4.4), (8.8, 4.5), (8.8, 5.2), (5, 5.3)], lambda i, k: shade(FOOTING, 1.08 if i % 2 == 0 and i else 0.93 + 0.05 * (k % 2)), n)
    rings = []
    for t in np.linspace(0, 1, 15):
        r, a = 5.4 * (1 - t) ** 0.75 + 0.25, t * 2.6
        x, y = 1.0 * math.sin(t * 5.0) + 7.0 * max(0, t - 0.72) ** 1.4 * 4, 5 + 83 * t - 14 * max(0, t - 0.85)
        rings.append([(x + math.sin(a + 2 * math.pi * k / n) * r * (1.25 if k % 3 == 0 else 0.85), y, math.cos(a + 2 * math.pi * k / n) * r * (1.25 if k % 3 == 0 else 0.85)) for k in range(n)])
    loft(s, rings, lambda i, k: BRASS if i > 11 else BRASS2 if i in (4, 8) else shade(IVORY, 0.88 + 0.06 * ((k + i) % 3)))
    for k in range(3):
        a = 2 * math.pi * k / 3
        for y, q in ((14, 5.0),):
            u = np.array((math.sin(a), 0, math.cos(a)))
            tube(s, [u * 2 + (0, y, 0), u * 8 + (0, y + 6, 0), u * 13 + (0, y + 15, 0), u * 14.5 + (0, y + 24, 0), u * 13.6 + (0, y + 29, 0)], [2.0, 1.7, 1.25, 0.7, 0.05], lambda i, j: BRASS if i > 2 else shade(INK, 1 + 0.12 * (j % 2)), 7)
    for k in range(6):
        a = math.radians(60 * k)
        s.box((math.sin(a) * 8.8, 3.2, math.cos(a) * 8.8), (3.4, 2.4, 1.0), (INK2, ACCENT[1])[k % 2], yaw=60 * k, top=0.8)
    return s


def gate():
    """Town gate: two tusks 58 studs tall spring from spiked bastions and cross over the road. Clear width 46."""
    s, pick = Shape(), np.random.default_rng(2)
    for x in (-1, 1):
        w = Shape()
        lathe(w, (0, 0, 0), [(7.4, -9), (6.8, 5), (7.2, 5.2), (7.2, 6.6), (5.6, 6.8), (5.0, 15), (6.0, 15.6), (6.2, 17.4), (4, 17.6)], lambda i, k: INK if i in (5, 6) else shade(FOOTING, 1.05 if i in (1, 2, 3) else 0.86 + 0.07 * ((k + i) % 3)), 6)
        for k in range(26):
            a, y = 60 * pick.integers(0, 6), pick.uniform(-1, 13.5)
            q = float(np.interp(y, [-9, 5, 6.8, 15], [7.4, 6.8, 5.6, 5.0])) * 0.866
            p = turn((pick.uniform(-2, 2), y, q), a)
            w.box(tuple(p), (pick.uniform(2, 3.2), 1.7, 0.8), shade(FOOTING, pick.choice([0.8, 0.94, 1.08])), a, top=0.94)
        for k in range(6):
            a = math.radians(60 * k + 30)
            horn(w, (math.sin(a) * 5.4, 16.6, math.cos(a) * 5.4), (math.sin(a), 0, math.cos(a)), 4.4, INK)
        w.cylinder((0, 17, 0), 3.4, 2.4, BRASS2, 8, 3.0)
        s.add(w, (x * 30.5, 0, 0))
        z = x * 1.2
        path = [(30.5, 16, 0), (31.5, 25, 0), (29, 35, 0), (22.5, 43.5, 0), (13, 49, z), (3, 51.5, z), (-6, 54, z), (-12, 59, z)]
        tube(s, [(x * u, v, q) for u, v, q in path], [3.3, 3.1, 2.8, 2.5, 2.1, 1.7, 1.1, 0.06], lambda i, k: BRASS if i > 5 else shade(IVORY, 0.84 + 0.06 * ((i + k) % 3)), 9)
        for i, r in ((1, 3.5), (3, 2.9), (4, 2.5)):
            p, q = (np.array((x * path[j][0], path[j][1], path[j][2])) for j in (i, i + 1))
            u = (q - p) / np.linalg.norm(q - p)
            s.beam(p - u * 0.8, p + u * 0.8, r * 2, INK if i != 3 else BRASS2, 9)
            up = np.cross(u, (0, 0, 1)) * (1 if x < 0 else -1)
            up = up if up[1] > 0 or abs(up[1]) < 0.3 else -up
            s.hull([p + u * a + np.array((0, 0, b)) + up * c for a, b, c in ((-1.4, 0, r * 0.8), (1.4, 0, r * 0.8), (0, 0.6, r * 0.8), (0, -0.6, r * 0.8), (0.6, 0, r * 0.8 + 4.2))], INK)
    s.beam((-19, 38, 0), (19, 38, 0), 1.6, INK, 6)
    for x in (-19, 19):
        s.beam((x, 38, 0), (x * 1.3, 40.4, 0), 1.6, INK, 6)
    for x in (-12, -6, 6, 12):
        s.cylinder((x, 38, 0), 0.8, 4.0, INK2, 5, 0.05)
    return s


# ---------------------------------------------------------------- moving parts
def wheel():
    """Spinning wheel, turning about its hub."""
    s, n = Shape(), 28
    at = lambda q, k, z: (math.sin(2 * math.pi * k / n) * q, math.cos(2 * math.pi * k / n) * q, z)  # noqa: E731
    loft(s, [[at(q, k, z) for k in range(n)] for q, z in ((11.2, -0.75), (11.2, 0.75), (12.3, 0.95), (12.7, 0.55), (12.4, 0), (12.7, -0.55), (12.3, -0.95))], lambda i, k: (BRASS2, BRASS, BRASS, WOOD, WOOD, BRASS, BRASS)[i] if k % 7 else BRASS2, closed=True)
    for k in range(12):
        a = math.pi * k / 6
        d = np.array((math.sin(a), math.cos(a), 0))
        tube(s, [d * 1.4, d * 4, d * 5, d * 6, d * 11.5], [0.42, 0.32, 0.52, 0.32, 0.38], lambda i, j, k=k: BRASS2 if i in (1, 2) else shade(IVORY, 0.9 + 0.05 * (k % 2)), 7)
    loft(s, [[at(q, k * 2, z) for k in range(14)] for q, z in ((1.0, -4.2), (1.0, -1.6), (2.0, -1.4), (2.3, 0), (2.0, 1.4), (1.0, 1.6), (1.0, 4.2))], lambda i, k: BRASS2 if i in (0, 5) else TEAL[k % 2])
    for k in range(4):  # wool caught on the rim
        a = 0.5 + k * math.pi / 2
        blob(s, (math.sin(a) * 12.4, math.cos(a) * 12.4, 0), (2.8, 2.2, 2.4), CLOUD, shade(CLOUD, 1.04), shade(CLOUD, 0.9), 16, k)
    return s


def roller():
    """Loom roller, 19 studs, lying along Z and turning about it."""
    s, n = Shape(), 16
    loft(s, [[(math.sin(2 * math.pi * k / n) * r, math.cos(2 * math.pi * k / n) * r, z) for k in range(n)] for r, z in ((0.9, -10.4), (0.9, -9.4), (2.7, -9.3), (2.7, -8.5), (2.1, -8.4), (2.1, 8.4), (2.7, 8.5), (2.7, 9.3), (0.9, 9.4), (0.9, 10.4))],
         lambda i, k: BRASS if i in (0, 8) else TEAL[1] if i in (1, 2, 3, 5, 6, 7) else TEAL[k // 2 % 3])
    for e in (-1, 1):
        for k in range(4):
            a = math.pi * k / 2
            s.beam((0, 0, e * 9.9), (math.sin(a) * 3.6, math.cos(a) * 3.6, e * 9.9), 0.45, WOOD, 6)
            s.rock((math.sin(a) * 3.7, math.cos(a) * 3.7, e * 9.9), (0.9, 0.9, 0.9), BRASS, k, 12)
    return s


def heddle():
    """Frame that rides up and down between the warp threads."""
    s = Shape()
    for y in (-2, 2):
        s.beam((-8.6, y, 0), (8.6, y, 0), 0.75, WOOD, 6)
    for x in (-8, 8):
        s.beam((x, -2.6, 0), (x, 2.6, 0), 0.8, BRASS2, 6).rock((x, 3, 0), (1.1, 1.1, 1.1), BRASS, 4, 12)
    for k in range(20):
        s.box((-6.9 + k * 0.727, 0, 0), (0.12, 4, 0.2), CLOTH[k % 4])
    return s


def loom_cloth():
    """The cloud-cloth from the top roller down and out over the grass. Origin at the top; woven stripes, a fringe at the foot."""
    fall = [(0, 0), (-0.8, 1.6), (-2.4, 2.3), (-7, 3.0), (-13, 3.4), (-19, 3.8), (-24, 4.5), (-28, 5.6), (-32, 7.4), (-35, 9.2), (-37.0, 9.9), (-39.6, 10.0), (-41.0, 11.6), (-41.3, 14), (-41.5, 17)]
    s, n = Shape(), 6
    pattern = (0, 2, 0, 1, 1, 3, 1, 0, 2, 0, 3, 2, 0, 1)
    for j in range(n):
        x0, x1 = -5.6 + j * 11.2 / n, -5.6 + (j + 1) * 11.2 / n
        rows = []
        for k, (y, z) in enumerate(fall):
            w = [0.28 * math.sin(k * 0.9 + (j + e) * 1.4) * (1 if 2 < k < 13 else 0) for e in (0, 1)]
            rows.append([(x0, y, z + w[0]), (x1, y, z + w[1]), (x1, y + 0.1, z + w[1] + 0.32), (x0, y + 0.1, z + w[0] + 0.32)])
        loft(s, rows, lambda i, k, j=j: shade(CLOTH[pattern[i] if j in (1, 4) else 0 if j in (0, 5) and i % 2 else pattern[(i + 3) % 14]], 1 - 0.035 * ((i + j) % 2)))
        for e in (0.25, 0.75):
            x = x0 + (x1 - x0) * e
            s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((-41.4, 16.9), (-41.1, 16.9))] + [(x, -41.6, 18.6)], CLOTH[3])
    return s


def hung_cloth(w, h, colors, seed, rows=6, folds=5, pegs=True):
    """Washing or a curtain on a line: hangs from the origin in soft folds."""
    s = Shape()
    grid = [[(-w / 2 + w * i / folds, -h * j / rows * (1 + 0.04 * math.sin(i * 2 + seed)), 0.32 * math.sin(i * 2.1 + seed) * (0.3 + j / rows) + 0.5 * math.sin(j * 0.8 + seed) * j / rows) for i in range(folds + 1)] for j in range(rows + 1)]
    loft(s, [[(x, y, z - 0.07) for x, y, z in row] + [(x, y, z + 0.07) for x, y, z in row[::-1]] for row in grid],
         lambda j, i: shade(colors[1] if j in (rows - 2,) else colors[0], (1, 0.93, 1.03, 0.95, 1)[(i if i <= folds else 2 * folds + 1 - i) % 5]))
    if pegs:
        for x in (-w / 2 + 0.4, 0, w / 2 - 0.4):
            s.box((x, -0.05, 0.1), (0.24, 0.8, 0.5), WOOD)
    return s


# ---------------------------------------------------------------- shops: every piece of one is a mesh of its own
SMALL, TALL, LONG, WIDE, HERO, PERSON = (1.4, 1.4, 1.4), (1.4, 3.2, 1.4), (5, 1.2, 1.4), (3, 2, 2), (3, 4, 3), (3, 6, 3)  # slot sizes, the same all over town


def stand_ins(kit):
    """Plain shapes in dull tones that hold a slot until there are real items."""
    a, b, c = 0x9A9C96, 0x6F7674, 0xB3AFA0
    kit.mesh("BM_STAND_BOX", Shape().box((0, 0.55, 0), (1.2, 1.1, 1.1), a).box((0, 1.15, 0), (1.25, 0.2, 1.15), b), solid=False)
    kit.mesh("BM_STAND_RING", Shape().box((0, 0.3, 0), (1.0, 0.6, 1.0), b, top=0.9).box((0, 0.8, -0.35), (1.0, 0.7, 0.25), b, pitch=-14).cylinder((0, 0.6, 0.05), 0.24, 0.25, c, 6), solid=False)
    kit.mesh("BM_STAND_FRUIT", Shape().rock((0, 0.6, 0), (1.3, 1.25, 1.3), c, 4, 20).cylinder((0, 1.1, 0), 0.1, 0.3, b, 4), solid=False)
    kit.mesh("BM_STAND_BOTTLE", lathe(Shape(), (0, 0, 0), [(0.5, 0), (0.62, 0.3), (0.6, 1.3), (0.24, 1.9), (0.24, 2.5), (0.34, 2.55), (0.3, 2.9)], lambda i, k: c if i > 3 else a, 8), solid=False)
    kit.mesh("BM_STAND_BLADE", Shape().hull([(x, 0.6 + y, z) for x, y in ((-1.0, 0.42), (-1.0, -0.42), (1.7, 0.36), (1.7, -0.36), (2.4, 0)) for z in (-0.1, 0.1)], a).box((-1.15, 0.6, 0), (0.3, 1.15, 0.5), b).beam((-2.4, 0.6, 0), (-1.2, 0.6, 0), 0.34, b, 6), solid=False)
    kit.mesh("BM_STAND_ROLL", Shape().beam((-1.45, 0.85, 0), (1.45, 0.85, 0), 1.6, c, 8).beam((-1.5, 0.85, 0), (1.5, 0.85, 0), 0.5, b, 6), solid=False)
    kit.mesh("BM_STAND_HERO", Shape().cylinder((0, 0, 0), 1.0, 0.5, b, 8, 0.8).hull([(x, y, z) for x, y, z in ((-0.7, 0.5, -0.5), (0.7, 0.5, -0.5), (0.7, 0.5, 0.5), (-0.7, 0.5, 0.5), (-1.2, 2.4, -0.6), (1.2, 2.4, -0.6), (1.2, 2.4, 0.6), (-1.2, 2.4, 0.6), (0, 3.0, 0))], a).rock((0, 3.3, 0), (1.1, 1.2, 1.1), c, 3, 16), solid=False)
    kit.mesh("BM_STAND_PAPER", Shape().box((0, 0.85, 0), (1.25, 1.6, 0.08), c), solid=False)


def booth():
    """Frame of a stall, 18 by 13: deck, four fat leaning posts and a horned ridge. Keeper inside, customers at +Z."""
    s = Shape().box((0, -1.3, 0), (18, 4.2, 12), shade(FOOTING, 0.92))
    for k in range(9):
        s.box((-8 + k * 2, 0.95, 0), (1.9, 0.4, 12.6), shade(WOOD, 0.95 + 0.08 * (k % 3)))
    s.box((0, -0.9, 7.6), (15, 2.6, 3), shade(FOOTING, 1.05), top=0.98)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 7.9, 0.9, z * 5.2), (x * 8.7, 11.6, z * 5.9), 1.5, INK, 6).cylinder((x * 7.95, 1.0, z * 5.2), 1.25, 1.1, BRASS2, 6, 0.95)
            s.beam((x * 8.4, 8.2, z * 5.6), (x * 5.4, 11.2, z * 5.8), 0.8, INK2, 4)
        s.beam((x * 8.65, 11.4, -8.0), (x * 8.65, 11.4, 8.4), 1.1, INK, 5).beam((x * 8.6, 11.4, 0), (x * 8.4, 16.2, 0), 1.1, INK, 5)
        s.beam((x * 8.6, 11.8, -5.6), (x * 8.5, 15.4, 0), 0.8, INK2, 4).beam((x * 8.6, 11.8, 5.6), (x * 8.5, 15.4, 0), 0.8, INK2, 4)
        horn(s, (x * 9.4, 16.4, 0), (x, 0, 0), 4.2, INK)
    s.beam((-9.6, 16.2, 0), (9.6, 16.2, 0), 1.1, INK, 5)
    for z in (-5.9, 5.9):
        s.beam((-8.8, 11.4, z), (8.8, 11.4, z), 1.1, INK, 5)
    return s


def awning(color):
    """Swept striped cloth over a booth, pointed along both eaves."""
    s, n = Shape(), 10
    for k in range(n):
        x0, x1 = (-9.4 + 18.8 * (k + e) / n for e in (0, 1))
        lift = lambda x: 2.0 * abs(x / 9.4) ** 2.4  # noqa: E731
        tone = color if k % 2 else shade(IVORY, 0.94)
        for i, ((y0, z0), (y1, z1)) in enumerate(zip(((16.95, 0), (13.6, 2.9), (12.15, 6.0), (11.3, 9.6)), ((13.6, 2.9), (12.15, 6.0), (11.3, 9.6), (9.9, 9.9)))):
            for e in (1, -0.92):
                pts = [(x, y + lift(x) + o, z * e) for x in (x0, x1) for y, z in ((y0, z0), (y1, z1)) for o in (0, 0.26)]
                if i == 3:
                    pts += [((x0 + x1) / 2, y1 - 1.3 + lift((x0 + x1) / 2), z1 * e)]
                s.hull(pts, shade(tone, (1.06, 1.0, 0.95, 0.86)[i]))
    return s


def shop_parts(kit):
    kit.mesh("BM_BOOTH", booth(), seat="free")
    kit.show("BM_BOOTH", "KEEPER", (0, 1.2, 0.2), PERSON, kind="stand", yaw=0)
    for k, x in enumerate((-6, -2, 2, 6)):
        kit.show("BM_BOOTH", f"CUSTOMER_{k + 1}", (x, 0, 11.5), PERSON, kind="stand", yaw=180)
    for name, color in (("CORAL", ACCENT[0]), ("TEAL", TEAL[0]), ("INDIGO", BELL[0])):
        kit.mesh(f"BM_AWNING_{name}", awning(color), solid=True, anim="Sway", pivot=(0, 16.2, 0))
    kit.mesh("BM_HOOD_CORAL", hood())
    kit.mesh("BM_HOOD_TEAL", hood(TEAL))
    kit.mesh("BM_CANOPY_CORAL", canopy(), anim="Sway", pivot=(0, 11.6, 0))
    kit.mesh("BM_CANOPY_TEAL", canopy(TEAL), anim="Sway", pivot=(0, 11.6, 0))

    s = Shape().box((0, 3.9, 0), (11, 0.6, 2.7), shade(WOOD, 1.2)).box((0, 3.45, 0), (10.4, 0.4, 2.3), INK)  # counter
    for k in range(7):
        s.box((-4.5 + k * 1.5, 1.75, 0.75), (1.42, 3.3, 0.45), shade(WOOD, 0.85 + 0.1 * (k % 3)))
    for x in (-4.9, 0, 4.9):
        s.hull([(x + a, y, z) for a, y, z in ((-0.6, 0, 1.0), (0.6, 0, 1.0), (-0.6, 0, -1.0), (0.6, 0, -1.0), (-0.45, 3.5, 1.35), (0.45, 3.5, 1.35), (-0.45, 3.5, -1.1), (0.45, 3.5, -1.1), (0, 1.8, 1.6))], INK)
    kit.mesh("BM_COUNTER", s)
    for name, slots, size, goods in (("SMALL", (-2.2, 0, 2.2), SMALL, "BM_STAND_BOX"), ("BLADE", (0,), LONG, "BM_STAND_BLADE"), ("CLOTH", (-1.8, 1.8), WIDE, "BM_STAND_ROLL")):  # mats to lay goods on
        kit.mesh(f"BM_COUNTER_{name}", Shape().box((0, 0.02, 0), (7.4, 0.2, 2.1), ACCENT[1]).box((0, 0.06, 0), (6.6, 0.2, 1.5), INK2), solid=False)
        for k, x in enumerate(slots):
            kit.show(f"BM_COUNTER_{name}", f"{('SMALL', 'LONG', 'WIDE')[('SMALL', 'BLADE', 'CLOTH').index(name)]}_{k + 1}", (x, 0.16, 0), size, goods)
    s = Shape().box((0, 0.55, 0), (1.8, 1.1, 1.3), INK2, top=0.86).box((0, 1.25, -0.2), (1.5, 0.5, 0.8), BRASS2, pitch=-16)  # till
    for k in range(6):
        s.cylinder((-0.5 + k % 3 * 0.5, 1.15 - 0.1 * (k // 3), 0.35 + 0.22 * (k // 3)), 0.13, 0.16, BRASS, 5)
    s.beam((0.95, 0.5, 0), (1.5, 0.9, 0), 0.16, BRASS, 5).cylinder((1.5, 0.75, 0), 0.2, 0.4, ACCENT[0], 6)
    kit.mesh("BM_TILL", s, solid=False)
    s = Shape().cylinder((0, 0, 0), 0.7, 0.3, BRASS2, 8, 0.5).beam((0, 0.2, 0), (0, 2.3, 0), 0.22, BRASS, 6).cylinder((0, 2.2, 0), 0.24, 0.5, BRASS2, 6, 0)
    kit.mesh("BM_SCALES", s, solid=False)
    s = Shape().beam((-1.2, 0, 0), (1.2, 0, 0), 0.17, BRASS2, 5)
    for x in (-1.15, 1.15):
        for z in (-0.35, 0.35):
            s.beam((x, 0, 0), (x + z * 0.9, -1.2, z), 0.06, BRASS2, 3)
        s.cylinder((x, -1.4, 0), 0.25, 0.22, BRASS, 8, 0.55)
    kit.mesh("BM_SCALES_ARM", s, solid=False, anim="Sway")
    kit.fit("BM_SCALES", "BM_SCALES_ARM", (0, 2.2, 0))

    def shelving(boards, wide=9.4, tall=9.4, back=True):
        s = Shape()
        for x in (-wide / 2, wide / 2):
            s.beam((x, 0, 0), (x * 1.04, tall, 0), 1.0, INK, 6)
            horn(s, (x * 1.05, tall, 0), (x, 0, 0), 1.7, INK, BRASS, 4)
        if back:
            for k in range(5):
                s.box((-wide * 0.4 + k * wide * 0.2, tall / 2, -0.75), (wide * 0.2 - 0.08, tall - 1, 0.25), shade(WOOD, 0.7 + 0.06 * (k % 2)))
        for y in boards:
            s.box((0, y, 0), (wide - 0.4, 0.4, 1.9), shade(WOOD, 1.15)).box((0, y - 0.05, 0.95), (wide - 0.4, 0.55, 0.2), BRASS2)
        return s
    kit.mesh("BM_SHELF_TALL", shelving((1.0, 5.0)))
    kit.mesh("BM_SHELF_SMALL", shelving((1.0, 3.6, 6.2)))
    for r, y in enumerate((1.2, 5.2)):
        for k in range(4):
            kit.show("BM_SHELF_TALL", f"TALL_{r * 4 + k + 1}", (-3.3 + k * 2.2, y, 0.05), TALL, "BM_STAND_BOTTLE")
    for r, y in enumerate((1.2, 3.8, 6.4)):
        for k in range(4):
            kit.show("BM_SHELF_SMALL", f"SMALL_{r * 4 + k + 1}", (-3.3 + k * 2.2, y, 0.05), SMALL, ("BM_STAND_BOX", "BM_STAND_RING")[(k + r) % 2])
    s = shelving((1.0, 4.2), 10.6, 7.6, False)
    for x in (0,):
        s.box((x, 3.9, -0.2), (0.5, 7, 1.4), INK2)
    kit.mesh("BM_ROLL_RACK", s)
    for r, y in enumerate((1.2, 4.4)):
        for k, x in enumerate((-2.6, 2.6)):
            kit.show("BM_ROLL_RACK", f"WIDE_{r * 2 + k + 1}", (x, y, 0), WIDE, "BM_STAND_ROLL")
    s = Shape()  # weapon rack: two horned uprights with pegs
    for x in (-1.7, 1.7):
        s.beam((x, 0, -0.7), (x, 8.6, -0.7), 0.9, INK, 6)
        horn(s, (x, 8.6, -0.7), (x, 0, 0), 1.8, INK, BRASS, 4)
        for k in range(4):
            s.beam((x, 0.9 + k * 1.9, -0.6), (x, 1.2 + k * 1.9, 0.9), 0.4, BRASS2, 5)
    s.box((0, 0.2, -0.3), (5.2, 0.6, 2.4), INK2).box((0, 7.6, -0.7), (5, 0.7, 0.5), INK2)
    kit.mesh("BM_WEAPON_RACK", s)
    for k in range(4):
        kit.show("BM_WEAPON_RACK", f"LONG_{k + 1}", (0, 1.15 + k * 1.9, 0.2), LONG, "BM_STAND_BLADE")
    s = Shape().cylinder((0, 0, 0), 1.7, 0.6, INK, 6, 1.3).beam((0, 0.4, 0), (0, 3.0, 0), 0.7, INK2, 6).beam((-1.5, 2.4, 0), (1.5, 2.4, 0), 0.5, BRASS2, 5)  # armour stand
    kit.mesh("BM_ARMOUR_STAND", s)
    kit.show("BM_ARMOUR_STAND", "HERO_1", (0, 2.6, 0), HERO, "BM_STAND_HERO", kind="armour")
    s = lathe(Shape(), (0, 0, 0), [(1.9, -1), (1.8, 0.9), (1.2, 1.1), (1.1, 2.6), (1.7, 3.0), (1.8, 3.5), (0.5, 3.55)], lambda i, k: BRASS2 if i in (1, 4) else INK if i in (0, 5) else shade(FOOTING, 0.9 + 0.08 * (k % 2)), 6)
    kit.mesh("BM_PEDESTAL", s)
    kit.show("BM_PEDESTAL", "HERO_1", (0, 3.55, 0), HERO, "BM_STAND_HERO")
    s = Shape().box((0, 1.4, 0), (6.2, 2.8, 2.5), INK2, top=0.94).box((0, 3.0, 0), (6.4, 0.4, 2.7), BRASS2)  # display case; its lid lifts at the back
    for x in (-3.0, 3.0):
        for z in (-1.15, 1.15):
            s.box((x, 4.1, z), (0.25, 1.9, 0.25), BRASS)
    s.box((0, 4.1, -1.2), (6, 1.8, 0.12), shade(TEAL[2], 1.1))
    kit.mesh("BM_CASE", s)
    s = Shape()
    for x in (-3.0, 0, 3.0):
        s.box((x, 0.1, 1.2), (0.22, 0.25, 2.6), BRASS)
    for z in (0.05, 2.45):
        s.box((0, 0.1, z), (6.2, 0.25, 0.22), BRASS)
    s.box((0, 0.1, 2.75), (1.0, 0.2, 0.4), ACCENT[0])
    kit.mesh("BM_CASE_LID", s, solid=False)  # origin on its hinge
    kit.fit("BM_CASE", "BM_CASE_LID", (0, 5.05, -1.25))
    for k, x in enumerate((-2, 0, 2)):
        kit.show("BM_CASE", f"SMALL_{k + 1}", (x, 3.2, 0), SMALL, "BM_STAND_RING")
    s = Shape().beam((-4.6, 0, 0), (-4.6, 8.6, 0), 0.9, INK, 6).beam((4.6, 0, 0), (4.6, 8.6, 0), 0.9, INK, 6).beam((-5.4, 7.8, 0), (5.4, 7.8, 0), 0.9, INK, 6).box((0, 0.3, 0), (9.6, 0.6, 1.8), INK2)  # hook rail
    for k in range(4):
        x = -3.3 + k * 2.2
        tube(s, [(x, 7.6, 0.3), (x, 7.0, 0.55), (x, 6.6, 0.4), (x, 6.6, 0.0)], [0.14, 0.13, 0.12, 0.08], BRASS, 5)
    kit.mesh("BM_HOOK_RAIL", s)
    for k in range(4):
        kit.show("BM_HOOK_RAIL", f"TALL_{k + 1}", (-3.3 + k * 2.2, 3.4, 0.2), TALL, "BM_STAND_BOTTLE", kind="hook")
    s = Shape()  # sloped bins for food
    s.hull([(x, y, z) for x in (-5.3, 5.3) for y, z in ((0, -1.4), (0, 1.2), (2.2, 1.6), (3.2, -1.4))], shade(WOOD, 0.8))
    for x in (-5.3, -1.77, 1.77, 5.3):
        s.hull([(x + e, y, z) for e in (-0.22, 0.22) for y, z in ((0, -1.6), (0, 1.7), (3.0, 2.0), (4.1, -1.6))], INK2)
    s.box((0, 2.5, 1.85), (10.6, 1.0, 0.3), shade(WOOD, 1.2)).box((0, 3.6, -1.5), (10.6, 1.0, 0.3), shade(WOOD, 1.1))
    kit.mesh("BM_BINS", s)
    for k in range(6):
        kit.show("BM_BINS", f"SMALL_{k + 1}", (-4.3 + k % 3 * 3.5 + 1.5 * (k // 3), 2.35 + 0.55 * (k // 3), 0.75 - 1.4 * (k // 3)), SMALL, "BM_STAND_FRUIT")

    s = Shape()  # sign board: a horned shield with a blank face, hung from Y = 0
    for x in (-1.5, 1.5):
        s.beam((x, 0.2, 0), (x, -1.0, 0), 0.18, BRASS2, 4)
    s.hull([(x, y, z) for x, y in ((-2.5, -0.9), (2.5, -0.9), (2.6, -3.4), (0, -5.2), (-2.6, -3.4)) for z in (-0.22, 0.22)], INK)
    s.hull([(x, y, z) for x, y in ((-2.0, -1.3), (2.0, -1.3), (2.1, -3.2), (0, -4.6), (-2.1, -3.2)) for z in (-0.32, 0.32)], ACCENT[0])
    for x in (-1, 1):
        horn(s, (x * 2.4, -1.1, 0), (x, 0, 0), 1.3, INK, BRASS, 4)
    kit.mesh("BM_BOARD", s, solid=False, anim="Sway")
    icon = {k: Shape() for k in ("BLADE", "SHIELD", "BOTTLE", "FRUIT", "SPOOL", "RING", "HAMMER")}
    icon["BLADE"].hull([(x, y, z) for x, y in ((-0.35, -0.8), (0.35, -0.8), (0.3, 0.9), (0, 1.5), (-0.3, 0.9)) for z in (-0.12, 0.12)], BRASS).box((0, -0.85, 0), (1.5, 0.28, 0.32), BRASS).box((0, -1.25, 0), (0.3, 0.7, 0.28), BRASS2)
    icon["SHIELD"].hull([(x, y, z) for x, y in ((-1, 1), (1, 1), (0.95, -0.2), (0, -1.4), (-0.95, -0.2)) for z in (-0.12, 0.12)], BRASS).box((0, 0, 0), (0.3, 2, 0.4), BRASS2)
    lathe(icon["BOTTLE"], (0, -1.3, 0), [(0.7, 0), (0.95, 0.6), (0.8, 1.3), (0.3, 1.8), (0.3, 2.4), (0.45, 2.5)], BRASS, 8)
    icon["FRUIT"].rock((0, -0.2, 0), (1.9, 1.8, 0.8), BRASS, 4, 20).hull([(0, 0.6, 0.1), (0, 0.6, -0.1), (0.9, 1.3, 0), (0.3, 1.3, 0), (0.7, 0.8, 0)], BRASS2)
    icon["SPOOL"].cylinder((0, -1.2, 0), 0.9, 0.35, BRASS, 8).cylinder((0, -0.85, 0), 0.6, 1.5, BRASS2, 8).cylinder((0, 0.65, 0), 0.9, 0.35, BRASS, 8)
    loft(icon["RING"], [[(math.sin(2 * math.pi * k / 12) * q, math.cos(2 * math.pi * k / 12) * q - 0.3, z) for k in range(12)] for q, z in ((0.7, -0.18), (1.05, -0.18), (1.05, 0.18), (0.7, 0.18))], BRASS, closed=True)
    icon["RING"].hull([(0, 0.6, 0), (-0.5, 1.1, 0), (0.5, 1.1, 0), (0, 1.1, 0.4), (0, 1.1, -0.4), (0, 1.5, 0)], BRASS2)
    icon["HAMMER"].box((0, 0.7, 0), (2.0, 0.9, 0.7), BRASS).box((0, -0.5, 0), (0.35, 2.0, 0.35), BRASS2)
    for k, s in icon.items():
        kit.mesh(f"BM_ICON_{k}", s, solid=False)

    s = lathe(Shape(), (0, 0, 0), [(1.0, 0.9), (1.9, 1.5), (2.2, 2.6), (1.8, 3.6), (2.1, 3.9), (1.75, 3.9), (1.5, 3.0), (0.6, 2.4)], lambda i, k: BRASS2 if i in (3, 4) else shade(INK, 1.1 + 0.1 * (k % 2)), 12)  # cooking pot over a fire
    for k in range(3):
        a = k * 2.094
        s.beam((math.sin(a) * 3.2, -0.6, math.cos(a) * 3.2), (0, 8.2, 0), 0.5, INK2, 5)
        s.rock((math.sin(a + 1) * 2.4, 0.2, math.cos(a + 1) * 2.4), (1.6, 1.1, 1.4), STONE, k, 12)
    for e in (-1, 1):
        s.beam((e * 1.9, 3.6, 0), (0, 7.4, 0), 0.14, BRASS2, 4)
    kit.mesh("BM_POT", s)
    kit.mesh("BM_POT_STEW", Shape().cylinder((0, 3.0, 0), 1.55, 0.35, 0xA8743C, 12), solid=False, anim="Pulse", effect="Steam", emit=(0, 3.6, 0))
    kit.mesh("BM_FIRE_GLOW", flames(), solid=False, anim="Flicker", effect="Fire")
    kit.fit("BM_POT", "BM_POT_STEW")
    kit.fit("BM_POT", "BM_FIRE_GLOW", (0, -0.2, 0), scale=0.62)
    kit.show("BM_POT", "MEAL", (0, 3.4, 0), SMALL, kind="cooking")


def flames():
    s = Shape()
    for k in range(6):
        a, q = k * 1.05, 0 if k == 5 else 0.75
        x, z, h = math.sin(a) * q, math.cos(a) * q, (2.2, 1.7, 2.5, 1.6, 2.0, 3.4)[k]
        s.hull([(x + math.sin(b) * 0.5, 0, z + math.cos(b) * 0.5) for b in (0, 1.57, 3.14, 4.71)] + [(x + math.sin(b) * 0.62, h * 0.35, z + math.cos(b) * 0.62) for b in (0.8, 2.4, 3.9, 5.5)] + [(x + 0.2, h, z)], (0xF08A34, 0xF6B04A, 0xE8662C)[k % 3])
    return s


# what stands on a booth, as (part, at, yaw): the counter, the back row and what is out in front
SHOPS = {
    "cloth": ("TEAL", "SPOOL", [("BM_COUNTER", (0, 1.15, 4.4), 0), ("BM_ROLL_RACK", (0, 1.15, -4.6), 0), ("BM_SCALES", (3.6, 5.35, 4.4), 0), ("BM_COUNTER_CLOTH", (-1, 5.35, 4.4), 0)]),
    "weapons": ("CORAL", "BLADE", [("BM_COUNTER", (0, 1.15, 4.4), 0), ("BM_WEAPON_RACK", (-4.2, 1.15, -4.4), 0), ("BM_WEAPON_RACK", (4.2, 1.15, -4.4), 0), ("BM_TILL", (4, 5.35, 4.3), 0), ("BM_COUNTER_BLADE", (-1, 5.35, 4.4), 0)]),
    "armour": ("INDIGO", "SHIELD", [("BM_COUNTER", (0, 1.15, 4.4), 0), ("BM_ARMOUR_STAND", (-5.2, 1.15, -4), 8), ("BM_ARMOUR_STAND", (0, 1.15, -4.2), 0), ("BM_ARMOUR_STAND", (5.2, 1.15, -4), -8), ("BM_TILL", (4, 5.35, 4.3), 0), ("BM_COUNTER_SMALL", (-1, 5.35, 4.4), 0)]),
    "potions": ("TEAL", "BOTTLE", [("BM_COUNTER", (0, 1.15, 4.4), 0), ("BM_SHELF_TALL", (0, 1.15, -4.6), 0), ("BM_SCALES", (3.8, 5.35, 4.4), 0), ("BM_COUNTER_SMALL", (-1, 5.35, 4.4), 0)]),
    "food": ("CORAL", "FRUIT", [("BM_BINS", (0, 1.15, 4.4), 0), ("BM_SHELF_SMALL", (0, 1.15, -4.6), 0)]),
    "curios": ("INDIGO", "RING", [("BM_CASE", (-2.6, 1.15, 4.3), 0), ("BM_SHELF_SMALL", (0, 1.15, -4.6), 0), ("BM_PEDESTAL", (4.4, 1.15, 4.2), 0)]),
    "tools": ("CORAL", "HAMMER", [("BM_COUNTER", (0, 1.15, 4.4), 0), ("BM_HOOK_RAIL", (0, 1.15, -4.6), 0), ("BM_TILL", (4, 5.35, 4.3), 0), ("BM_COUNTER_SMALL", (-1, 5.35, 4.4), 0)]),
}


def furniture(kit):
    stand_ins(kit)
    # Bells, clappers, doors, lantern, chimney pot, banner, cloud: shared by the buildings.
    kit.mesh("BM_BELL", bell(5, 9.2, 18, (BRASS, 0xB99242, 0x7C5C28), 0xDDBE6C), solid=False, anim="Sway")
    kit.mesh("BM_CLAPPER", clapper(5, 9.2, BRASS, CLOTH[2]), solid=False, anim="Sway", pivot=(0, -2, 0))
    s = lathe(Shape(), (0, 0, 0), [(0.86, -1.7), (1.05, -1.8), (0.98, -1.6), (0.74, -1.1), (0.6, -0.6), (0.4, -0.25), (0.1, -0.12)], lambda i, k: (0x5E4620, 0xDDBE6C, BRASS, 0xB99242, BRASS, 0xB99242)[i], 10)
    tube(s, [(0, -0.2, 0), (0.12, -0.08, 0), (0, 0.06, 0)], [0.09] * 3, BRASS2, 4)
    s.rock((0, -1.85, 0), (0.45, 0.5, 0.45), 0x5E4620, 3, 9)
    kit.mesh("BM_DROP_BELL", s, solid=False, anim="Sway")
    kit.mesh("BM_DOOR", leaf(4.6, 7.6, 1.9, ACCENT[0]))
    kit.mesh("BM_LEAF_PAIR", leaf(3.1, 8.4, 2.6, ACCENT[1], True))
    s = Shape().box((0, 0.3, 0.15), (0.9, 2.0, 0.3), BRASS2)  # wall lantern: bracket, hanging flower, lit heart
    tube(s, [(0, 0.2, 0.2), (0, 1.0, 1.0), (0, 1.3, 1.9), (0, 0.9, 2.5), (0, 0.5, 2.6)], [0.17, 0.15, 0.14, 0.12, 0.1], BRASS2, 6)
    lathe(s, (0, -1.4, 2.6), [(0.85, 0.05), (1.0, -0.1), (0.85, 0.5), (0.65, 1.1), (0.35, 1.6), (0.1, 2.0)], lambda i, k: shade(BELL[k // 2 % 3], 0.7 if i == 0 else 1.05), 12, step=0.84)
    for k in range(4):
        a = math.pi * (k + 0.5) / 2
        s.beam((math.sin(a) * 0.55, -1.3, 2.6 + math.cos(a) * 0.55), (math.sin(a) * 0.35, -2.7, 2.6 + math.cos(a) * 0.35), 0.1, BRASS2)
    s.cylinder((0, -2.95, 2.6), 0.2, 0.3, BRASS, 8, 0.45)
    kit.mesh("BM_LANTERN", s, solid=False)
    kit.mesh("BM_LANTERN_GLOW", lathe(Shape(), (0, -2.6, 2.6), [(0.16, 0), (0.4, 0.4), (0.4, 0.8), (0.18, 1.25)], LAMP, 8), solid=False, anim="Flicker", effect="Lamp")
    s = lathe(Shape(), (0, 0, 0), [(0.85, -0.3), (0.95, 0.3), (0.7, 0.6), (0.62, 2.2), (0.9, 2.5), (0.9, 2.9), (0.6, 2.9), (0.55, 2.3)], lambda i, k: 0x3A3630 if i > 5 else mix(0x9A6A48, STONE, 0.2 + 0.1 * (k % 2)), 10)
    kit.mesh("BM_CHIMNEY_POT", s, effect="Smoke", emit=(0, 3.0, 0))
    s = Shape().beam((-1.9, 0, 0), (1.9, 0, 0), 0.32, BRASS2, 6)
    s.add(hung_cloth(3.2, 10, (ACCENT[0], ACCENT[1]), 1, 8, 4, False), (0, 0, 0))
    kit.mesh("BM_BANNER", s, solid=False, anim="Sway")
    kit.show("BM_BANNER", "EMBLEM", (0, -6, 0.5), (2.4, 2.4, 0.2), kind="emblem")
    s = Shape()
    for k, (x, y, z, q) in enumerate(((0, 0, 0, 7), (-4, -0.4, 0.8, 5), (4.2, -0.3, -0.6, 5.4), (1.6, 1.5, 0.8, 4.6), (-1.9, 1.3, -0.9, 4.2), (6.8, -0.8, 0.4, 3), (-6.6, -0.9, 0.2, 2.8))):
        blob(s, (x, y, z), (q, q * 0.66, q * 0.8), CLOUD, shade(CLOUD, 1.06), mix(CLOUD, BELL[2], 0.25), 26, 30 + k, -0.6)
    kit.mesh("BM_CLOUD", s, solid=False, anim="Drift")
    kit.mesh("BM_WHEEL", wheel(), solid=False, anim="Roll")
    kit.mesh("BM_ROLLER", roller(), solid=False, anim="Roll")
    kit.mesh("BM_HEDDLE", heddle(), solid=False, anim="Float")
    kit.mesh("BM_LOOM_CLOTH", loom_cloth(), solid=False, anim="Sway")
    kit.mesh("BM_BELLROOM", bellroom())

    s = Shape()  # lamp: a drooping bellflower
    pavers(s, 0.1, 1.9, 6, (STONE, STONE2), -0.4, 0.7, 0.12, seed=2)
    s.cylinder((0, -2, 0), 1.15, 3.0, STONE, 10, 0.85).cylinder((0, 0.9, 0), 0.75, 0.4, BRASS2, 10, 0.6)
    path = [(0, 0.8), (-0.35, 4), (-0.4, 7), (-0.1, 9.2), (0.6, 10.9), (1.7, 11.7), (2.8, 11.4), (3.3, 10.4), (3.3, 9.9)]
    tube(s, [(x, y, 0) for x, y in path], [0.42, 0.36, 0.33, 0.31, 0.28, 0.25, 0.22, 0.2, 0.18], lambda i, k: shade(STEM, 0.9 + 0.08 * (k % 2)), 7)
    for y, q, yaw in ((2.2, 2.2, 20), (3.6, 1.9, 200), (6.4, 1.4, 110), (8.4, 1.1, 290)):
        p = Shape().hull([(0, 0, 0.2), (0.4, 0.7, 0.8), (-0.4, 0.7, 0.8), (0, 0.55, 1.0), (0, 1.5, 1.25)], MINT[int(y) % 3])
        s.add(p, (-0.35, y, 0), yaw, q)
    lathe(s, (3.3, 7.4, 0), [(1.25, 0.12), (1.65, -0.1), (1.42, 0.5), (1.15, 1.2), (0.95, 1.9), (0.5, 2.6), (0.15, 3.0)], lambda i, k: shade(BELL[k // 2 % 3], 0.7 if i == 0 else 1.0 + 0.05 * (i % 2)), 16, step=0.84)
    kit.mesh("BM_LAMP", s)
    kit.mesh("BM_LAMP_GLOW", lathe(Shape(), (3.3, 6.5, 0), [(0.2, 0), (0.6, 0.4), (0.7, 0.9), (0.45, 1.5), (0.15, 1.8)], LAMP, 10), solid=False, anim="Flicker", effect="Lamp")
    kit.fit("BM_LAMP", "BM_LAMP_GLOW")

    s = Shape()  # dew well: petal basin with a flower spout
    lathe(s, (0, 0, 0), [(6.2, -5), (5.9, 0.4), (6.1, 1.6), (6.9, 2.3), (6.7, 2.75), (5.5, 2.7), (4.9, 1.0), (4.4, 0.4)], lambda i, k: shade(IVORY if i in (3, 4) else STONE, (1.0 if i > 1 else 0.93) + 0.05 * (k // 2 % 2)), 24, step=0.93)
    for k in range(12):
        a = math.pi * k / 6
        s.hull([(math.sin(a + e) * q, y, math.cos(a + e) * q) for e in (-0.09, 0.09) for q, y in ((5.7, 0), (6.35, 0), (5.9, 2.1), (6.9, 2.0))], BRASS2 if k % 3 == 0 else STONE2)
    tube(s, [(0, 0.5, 0), (0.1, 3, 0), (-0.1, 5, 0), (0, 6.6, 0)], [0.95, 0.7, 0.55, 0.6], lambda i, k: shade(STEM, 0.9 + 0.07 * (k % 3)), 9)
    for k in range(5):
        a = k * 1.256
        s.hull([(math.sin(a) * q + math.cos(a) * w, y, math.cos(a) * q - math.sin(a) * w) for q, y, w in ((0.4, 2.0, 0), (1.3, 3.0, 0.4), (1.3, 3.0, -0.4), (1.5, 2.8, 0), (2.5, 3.2, 0))], MINT[k % 3])
    lathe(s, (0, 6.4, 0), [(0.5, 0), (1.3, 0.7), (1.9, 1.7), (2.7, 2.5), (3.2, 2.7), (2.4, 2.3), (0.8, 1.2)], lambda i, k: shade(BELL[k // 2 % 3], 1.0 + 0.06 * (i % 2)), 16, step=0.84)
    kit.mesh("BM_WELL", s)
    s = Shape()
    loft(s, [[(math.sin(2 * math.pi * k / 20) * q, y, math.cos(2 * math.pi * k / 20) * q) for k in range(20)] for q, y in ((4.7, 0.9), (4.95, 1.7), (3.2, 1.66), (1.2, 1.74))], lambda i, k: (0x5FA9B4, 0x5FA9B4, 0x72B9C0)[i])
    kit.mesh("BM_WELL_WATER", s, solid=False, effect="Water", emit=(0, 1.8, 0))
    s = Shape()
    for k in range(5):
        a = 0.6 + k * 1.256
        tube(s, [(math.sin(a) * q, y, math.cos(a) * q) for q, y in ((2.5, 8.95), (3.0, 8.6), (3.35, 7.2), (3.5, 4.6), (3.55, 1.7))], [0.1, 0.17, 0.15, 0.13, 0.2], 0x8CC8CE, 5)
    kit.mesh("BM_WELL_FALL", s, solid=False, anim="Pulse", effect="Fall", emit=(0, 1.9, 0))
    kit.mesh("BM_WELL_DEW_GLOW", blob(Shape(), (0, 0, 0), (1.5, 1.5, 1.5), 0x9FDDE2, 0xB6E8EA, 0x7FC6D0, 20, 3), solid=False, anim="Hover", effect="Motes")
    for part, at in (("BM_WELL_WATER", (0, 0, 0)), ("BM_WELL_FALL", (0, 0, 0)), ("BM_WELL_DEW_GLOW", (0, 10.4, 0))):
        kit.fit("BM_WELL", part, at)

    s = Shape()  # two bent stems and a line; the cloths swing one by one
    for x in (-1, 1):
        tube(s, [(x * 8.3, -3, 0), (x * 8.5, 3, 0), (x * 8.6, 8, 0), (x * 8.2, 11, 0), (x * 9.2, 12.2, 0), (x * 9.8, 11.4, 0)], [0.45, 0.4, 0.35, 0.3, 0.24, 0.15], lambda i, k: shade(STEM, 0.9 + 0.08 * (k % 2)), 7)
        lathe(s, (x * 9.8, 10.6, 0), [(0.55, 0), (0.4, 0.5), (0.1, 0.9)], BELL[2], 8, step=0.8)
        for k in range(5):
            s.rock((x * 8.3 + math.sin(k * 1.3) * 0.9, 0, math.cos(k * 1.3) * 0.9), (1.1, 0.9, 1.0), (STONE, STONE2)[k % 2], k, 10)
        s.beam((x * 8.5, 5, 0), (x * 10.4, -0.6, 0), 0.12, WOOD)
    tube(s, [(-8.3, 10.8, 0), (-4, 10.5, 0), (0, 10.4, 0), (4, 10.5, 0), (8.3, 10.8, 0)], [0.1] * 5, 0xA89C78, 5)
    s.cylinder((0.5, -0.3, 2.6), 1.0, 1.3, shade(WOOD, 1.15), 10, 1.25)
    blob(s, (0.5, 1.1, 2.6), (2, 1.2, 2), CLOTH[2], None, None, 14, 4)
    kit.mesh("BM_CLOTHLINE", s, solid=False)
    for name, w, h, c, x in (("A", 4.4, 7, (CLOTH[0], CLOTH[3]), -5.3), ("B", 4.6, 5.6, (CLOTH[1], CLOTH[0]), -0.3), ("C", 4.6, 7.8, (CLOTH[2], CLOTH[0]), 4.8)):
        kit.mesh(f"BM_WASHING_{name}", hung_cloth(w, h, c, ord(name)), solid=False, anim="Sway")
        kit.fit("BM_CLOTHLINE", f"BM_WASHING_{name}", (x, 10.6, 0))

    s = Shape()  # hoop fence, 12 studs
    for k in range(6):
        pts = [(-5 + k * 2 + 1.25 * math.cos(t * math.pi / 5), (3.1 + 0.2 * (k % 2)) * math.sin(t * math.pi / 5) - (t in (0, 5)) * 2, (k % 2 - 0.5) * 0.34) for t in range(6)]
        tube(s, pts, [0.26, 0.26, 0.23, 0.23, 0.26, 0.26], shade(STEM, 0.9 + 0.1 * (k % 2)), 4)
        s.hull([(-5 + k * 2 + a, 1.5 + b, c) for a, b, c in ((1.2, 0, 0.2), (1.6, 0.8, 0.5), (1.0, 0.8, 0.6), (1.5, 1.5, 0.8))], MINT[k % 3])
    s.beam((-6.1, 1.4, 0), (6.1, 1.5, 0), 0.24, BRASS2, 5)
    kit.mesh("BM_FENCE", s)

    s = Shape()  # cloud bales in rope, and thread spools
    for x, z, q, n in ((-2.4, 0, 5, 1), (1.6, -1.6, 4.4, 2), (-0.4, -0.8, 3.8, 3)):
        y = 1.5 + (n == 3) * 2.6
        blob(s, (x, y, z), (q, q * 0.76, q * 0.88), shade(CLOUD, 1 - n * 0.02), None, shade(CLOUD, 0.86), 44, n)
        for e in (-0.22, 0.22):
            loft(s, [[(x + e * q + o, y + math.cos(2 * math.pi * k / 12) * q * p * 0.375, z + math.sin(2 * math.pi * k / 12) * q * p * 0.43) for k in range(12)] for o, p in ((-0.14, 0.98), (-0.14, 1.07), (0.14, 1.07), (0.14, 0.98))], BELL[0], closed=True)
    for x, z, c, q in ((3.4, 2, BELL[1], 1), (0.8, 3.2, TEAL[0], 1), (4.6, 0.2, CLOTH[3], 0.7)):
        lathe(s, (x, -0.2, z), [(1.5 * q, 0), (1.5 * q, 0.5 * q), (1.05 * q, 0.7 * q), (1.15 * q, 1.3 * q), (1.05 * q, 2.0 * q), (1.5 * q, 2.2 * q), (1.5 * q, 2.6 * q), (0.4 * q, 2.7 * q)], lambda i, k, c=c: shade(c, 1 + 0.06 * (k % 2)) if i in (2, 3) else (BRASS, BRASS2)[i % 2], 12)
    kit.mesh("BM_BALES", s)

    s = Shape()  # raised bed; the flowers nod by themselves
    pavers(s, 3.6, 5.0, 12, (STONE, STONE2, shade(IVORY, 0.9)), 0.6, 0.7, 0.1, seed=6)
    lathe(s, (0, 0, 0), [(4.7, -2), (4.7, 0.9), (4.2, 1.0)], lambda i, k: shade(STONE, 0.95 + 0.06 * (k % 2)), 12)
    s.cylinder((0, 0.6, 0), 3.8, 0.8, mix(SOIL, MINT[2], 0.5), 12, 3.4)
    for k in range(9):
        a = k * 2.4
        blob(s, (math.sin(a) * (0.6 + 0.3 * k), 1.5, math.cos(a) * (0.6 + 0.3 * k)), (2.0, 1.2, 1.8), MINT[k % 2], MINT[1], MINT[2], 9, k)
    kit.mesh("BM_FLOWERBED", s)
    s = Shape()
    for k in range(11):
        a, r = k * 2.4, 0.5 + (k % 4) * 0.8
        x, z, h = math.sin(a) * r, math.cos(a) * r, 3.4 + k * 3 % 5 * 0.55
        u, v = math.sin(a) * 0.9, math.cos(a) * 0.9
        tube(s, [(x, 1.2, z), (x + u * 0.2, h * 0.7, z + v * 0.2), (x + u * 0.7, h, z + v * 0.7), (x + u * 1.2, h - 0.35, z + v * 1.2)], [0.13, 0.11, 0.09, 0.07], STEM, 3)
        lathe(s, (x + u * 1.2, h - 1.4, z + v * 1.2), [(0.8, 0), (0.5, 0.35), (0.42, 0.75), (0.12, 1.1)], (BELL[2], CLOTH[1], 0x8F9CC4)[k % 3], 6)
        s.hull([(x + u * 0.1, h * 0.45, z + v * 0.1), (x - v * 0.5, h * 0.6, z + u * 0.5), (x - v * 0.4 + u * 0.3, h * 0.55, z + u * 0.4 + v * 0.3), (x - v * 1.3, h * 0.72, z + u * 1.3)], MINT[1])
    kit.mesh("BM_FLOWERS", s, solid=False, anim="Foliage", pivot=(0, 1.3, 0))
    kit.fit("BM_FLOWERBED", "BM_FLOWERS")

    s = Shape()  # curved bench with a petal back
    for k in range(-3, 4):
        a, at = k * 0.145, lambda q, t: (math.sin(t) * (9 + q), 9 - math.cos(t) * (9 + q))
        for q in (-0.68, 0, 0.68):
            x, z = at(q, a)
            s.box((x, 2.1 + 0.03 * (k % 2), z), (1.28, 0.32, 0.6), shade(IVORY, (0.9, 0.97, 0.86)[(k + 3 + int(q)) % 3]), yaw=-math.degrees(a))
        x, z = at(1.15, a)
        h = 2.5 - 0.09 * k * k
        s.hull([(x + math.cos(a) * u, y, z + math.sin(a) * u - w - (y - 2) * 0.0) for u, y in ((-0.6, 2.2), (0.6, 2.2), (-0.55, 2.2 + h * 0.75), (0.55, 2.2 + h * 0.75), (0, 2.2 + h)) for w in (-0.13, 0.13)], (BELL[0], BELL[2])[k % 2])
    for a in (-0.4, 0, 0.4):
        x, z = at(0, a)
        s.box((x, 0.5, z), (0.7, 2.9, 1.7), STONE, yaw=-math.degrees(a), top=0.85).box((x, 0.1, z), (1.1, 0.5, 2.1), STONE2, yaw=-math.degrees(a))
    kit.mesh("BM_BENCH", s)

    s = Shape()  # hand cart of cloth rolls
    for k in range(6):
        s.box((-2.1 + k * 0.84, 2.6, 0), (0.78, 0.35, 7), shade(WOOD, 1.15 + 0.08 * (k % 2)))
    for z in (-2.6, 0.2, 2.8):
        s.box((0, 2.3, z), (5, 0.35, 0.5), WOOD)
    s.beam((-3.3, 2.2, -0.6), (3.3, 2.2, -0.6), 0.45, BRASS2, 6)
    for x in (-1, 1):
        tube(s, [(x * 1.8, 2.6, 3), (x * 1.8, 2.9, 5.6), (x * 1.8, 3.6, 7.6), (x * 1.8, 3.7, 8.8)], [0.22] * 4, WOOD, 6)
        for z in (-3.3, 0, 3.3):
            s.box((x * 2.35, 3.5, z), (0.35, 1.8, 0.4), WOOD)
        for y in (3.3, 4.1):
            s.box((x * 2.45, y, 0), (0.22, 0.5, 7), shade(IVORY, 0.86))
        s.beam((x * 1.6, 0, 2.6), (x * 1.6, 2.6, 2.6), 0.35, STEM, 6)
    s.beam((-1.9, 3.7, 8.5), (1.9, 3.7, 8.5), 0.4, WOOD, 6)
    kit.mesh("BM_CART", s)
    for k, (x, y) in enumerate(((-1.05, 2.8), (1.05, 2.8), (-1.05, 4.5))):
        kit.show("BM_CART", f"LOAD_{k + 1}", (x, y, -0.4), WIDE, "BM_STAND_ROLL", 90, "load")
    s = Shape()
    rim = lambda q, z: [(math.sin(2 * math.pi * k / 16) * q, math.cos(2 * math.pi * k / 16) * q, z) for k in range(16)]  # noqa: E731
    loft(s, [rim(q, z) for q, z in ((1.9, -0.3), (2.3, -0.3), (2.3, 0.3), (1.9, 0.3))], lambda i, k: BRASS2 if i == 1 else shade(WOOD, 1.2), closed=True)
    for k in range(8):
        a = math.pi * k / 4
        s.beam((0, 0, 0), (math.sin(a) * 2, math.cos(a) * 2, 0), 0.26, shade(WOOD, 1.3), 5)
    s.cylinder((0, 0, -0.5), 0.5, 1.0, BRASS, 10, pitch=90)
    kit.mesh("BM_CART_WHEEL", s, solid=False)
    for x in (-3, 3):
        kit.fit("BM_CART", "BM_CART_WHEEL", (x, 2.2, -0.6), 90)

    s = Shape()  # dye vats and a paddle; each colour can change by itself
    pavers(s, 0.2, 6.6, 9, (STONE, STONE2), -0.4, 0.55, seed=9)
    for x, z in ((-3, 0.4), (3, -0.4)):
        lathe(s, (x, 0, z), [(1.9, 0), (2.6, 1.2), (2.8, 2.6), (2.6, 3.4), (2.2, 3.4), (2.2, 2.2)], lambda i, k: BRASS2 if i in (1, 3) else shade(0x9A7A4A, 1 + 0.07 * (k % 2)), 14)
        for k in range(3):
            a = k * 2.09
            s.box((x + math.sin(a) * 2.1, 0.4, z + math.cos(a) * 2.1), (0.6, 1.2, 0.6), BRASS2, yaw=math.degrees(a))
    s.beam((-4.2, 2.6, 1.0), (-2.2, 7.2, -0.4), 0.28, WOOD, 6)
    kit.mesh("BM_DYE_VATS", s, seat="free")
    for name, c, at in (("BLUE", 0x4A5FA6, (-3, 0, 0.4)), ("GOLD", 0xC09A3E, (3, 0, -0.4))):
        kit.mesh(f"BM_DYE_{name}", Shape().cylinder((0, 2.3, 0), 2.25, 0.6, c, 14), solid=False, anim="Pulse", effect="Steam", emit=(0, 3.4, 0))
        kit.fit("BM_DYE_VATS", f"BM_DYE_{name}", at)

    kit.mesh("BM_NOOK_STONES", nook(1, 4, 2, 0, (FOOTING, STONE, shade(FOOTING, 0.9))))
    kit.mesh("BM_NOOK_TURF", nook(2, 1, 4, 3, (FOOTING, STONE), BELL[2]), solid=False)
    s, pick = Shape(), np.random.default_rng(14)  # length of dry-stone wall, leaning into the hill behind it, top at Y = 0
    s.hull([(x, y, z) for x in (-4.7, 4.7) for y, z in ((0.1, -1.6), (0.1, 0.5), (-7.5, 1.7), (-14, 0.8), (-14, -2.5))], shade(FOOTING, 0.62))
    for j in range(6):
        x = -4.9 + 0.5 * (j % 2)
        while x < 4.0:
            w = min(pick.uniform(1.7, 3.0), 5.0 - x)
            s.box((x + w / 2, -0.55 - j * 1.35, 0.3 + j * 0.2), (w - 0.12, 1.25, pick.uniform(0.9, 1.3)), mix(shade(FOOTING, pick.choice([0.84, 0.95, 1.06])), MINT[0], 0.3 * (pick.uniform() < 0.3)), top=0.94)
            x += w
    for k in range(4):
        s.box((-3.6 + k * 2.4, 0.3, -0.4), (2.3, 0.6, 2.5 + 0.2 * (k % 2)), shade(FOOTING, 1.05 - 0.05 * (k % 2)), roll=(k % 3 - 1) * 2, top=0.93)
    for x, z in ((-3, -1.5), (1.4, -1.6), (3.9, -1.3)):
        tuft(s, (x, 0.2, z), 1.6, 1.4, 5, MINT, int(x + 9), 0.35)
    kit.mesh("BM_RETAIN", s, seat="free")
    s = nook(3, 1, 1, 0, (FOOTING, STONE))  # things left by the wall: jars, a basket of wool, spools
    for x, z, q, c in ((-1.9, 0.9, 1.0, 0x9A6A48), (-0.5, 1.3, 0.72, TEAL[1])):
        lathe(s, (x, -0.2, z), [(0.6 * q, 0), (0.95 * q, 0.8 * q), (0.8 * q, 1.7 * q), (0.5 * q, 2.0 * q), (0.66 * q, 2.3 * q), (0.4 * q, 2.3 * q)], lambda i, k, c=c: shade(c, (0.92, 1, 1.08, 0.9, 1.1)[i]), 9)
    s.cylinder((1.3, -0.1, 0.9), 0.75, 1.1, shade(WOOD, 1.15), 10, 1.0)
    blob(s, (1.3, 1.2, 0.9), (1.7, 1.2, 1.7), CLOUD, None, None, 14, 4)
    s.cylinder((2.7, -0.1, 0.5), 0.7, 0.25, BRASS2, 9).cylinder((2.7, 0.1, 0.5), 0.5, 1.1, CLOTH[1], 9).cylinder((2.7, 1.15, 0.5), 0.7, 0.25, BRASS2, 9)
    kit.mesh("BM_NOOK_POTS", s)

    s, n = Shape(), 13  # islet: turf, gold seam, cloudstone and roots, adrift over the drop
    pick = np.random.default_rng(12)
    wob = pick.uniform(0.82, 1.14, (7, n))
    loft(s, [[(math.cos(2 * math.pi * k / n) * 8 * q * wob[i, k], y * 2.6, math.sin(2 * math.pi * k / n) * 6.6 * q * wob[i, k]) for k in range(n)] for i, (q, y) in enumerate(((0.5, 0.5), (0.95, 0.36), (1.0, 0.1), (0.9, -0.3), (0.62, -1.3), (0.34, -2.5), (0.06, -4)))],
         lambda i, k: (MINT[1], MINT[0], SOIL, STONE, STONE2, shade(STONE2, 0.85))[i] if (i + k) % 5 else (MINT[0], MINT[2], BRASS2, STONE2, STONE, STONE2)[i])
    for k in range(6):
        a = k * 1.05
        tube(s, [(math.cos(a) * 4.6, -2, math.sin(a) * 3.8), (math.cos(a) * 4.9, -6 - k % 3, math.sin(a) * 4.1), (math.cos(a) * 4, -9.5 - k % 3 * 2, math.sin(a) * 3.2)], [0.32, 0.22, 0.05], WOOD, 5)
    tube(s, [(1, 0.6, 0), (1.6, 5, 0.3), (0.6, 9, 0), (-1.6, 11, -0.2), (-3.4, 10, -0.2)], [0.5, 0.42, 0.34, 0.26, 0.18], lambda i, k: shade(STEM, 0.9 + 0.08 * (k % 2)), 7)
    lathe(s, (-3.4, 6.6, -0.2), [(1.6, 0.2), (2.2, -0.1), (1.7, 1.1), (1.3, 2.2), (0.7, 3.1), (0.15, 3.6)], lambda i, k: shade(BELL[k // 2 % 3], 0.7 if i == 0 else 1.05), 16, step=0.82)
    for k in range(7):
        a = k * 0.9 + 0.4
        tuft(s, (math.cos(a) * 5, 1.0, math.sin(a) * 4), 2.2, 1.6, 5, MINT, k, 0.4)
    kit.mesh("BM_ISLET", s, anim="Float", seat="free")

    s = Shape()  # flagstones of ivory and cloudstone bedded in gold soil, a bellflower laid in the middle
    lathe(s, (0, 0, 0), [(46.5, -4), (46.5, -0.4), (44.4, 0.34), (0.5, 0.34)], lambda i, k: STONE2 if i < 2 else SOIL, 48)
    old = (IVORY, shade(IVORY, 0.93), mix(IVORY, STONE, 0.3), mix(IVORY, SOIL, 0.25))
    for k, (a, b, n, c) in enumerate(((22.6, 24.4, 40, (BRASS, BRASS2)), (24.4, 28.4, 34, old), (28.4, 32.6, 40, old), (32.6, 36.6, 44, old), (36.6, 40.6, 50, old), (40.6, 44.3, 40, (STONE, STONE2, shade(STONE, 1.1))))):
        pavers(s, a, b, n, c, 0.1, 0.5, 0.26, k * 0.37, k, uneven=0.03 if k else 0.02)
    for k in range(8):  # petals, split along the rib, ivory between them
        a = math.pi * k / 4
        for e in (-1, 1):
            tone = shade(BELL[k % 2 * 2], 1.0 if e > 0 else 0.86)
            out = [(3.2, 0.06), (8.5, 0.30), (14.5, 0.33), (19, 0.2), (22.2, 0.02)]
            for (q0, w0), (q1, w1) in zip(out, out[1:]):
                s.hull([(math.sin(a + e * w) * q, y, math.cos(a + e * w) * q) for q, w0_ in ((q0, w0), (q1, w1)) for w in (0.012, w0_) for y in (0, 0.66)], tone)
            s.hull([(math.sin(a + e * w) * q, y, math.cos(a + e * w) * q) for q, w in ((14.8, 0.385), (19.2, 0.25), (22.2, 0.07), (22.2, 0.39)) for y in (0, 0.6)], (IVORY, shade(IVORY, 0.94))[k % 2])
    lathe(s, (0, 0, 0), [(3.1, 0), (3.1, 0.62), (2.2, 0.74), (0.3, 0.78)], lambda i, k: BRASS if (i + k) % 2 else BRASS2, 12)
    kit.mesh("BM_SQUARE", s)


def street_parts(kit):
    """Yard and street things, and the parts of the foundry and the brewery."""
    pick = np.random.default_rng(31)
    s = Shape().cylinder((0, -0.4, 0), 1.35, 1.9, shade(WOOD, 1.05), 10, 1.65).cylinder((0, 1.5, 0), 1.65, 1.9, shade(WOOD, 1.15), 10, 1.35)
    for y, q in ((0.2, 1.62), (2.5, 1.6)):
        s.cylinder((0, y, 0), q, 0.4, BRASS2, 10)
    s.cylinder((0, 3.35, 0), 1.1, 0.12, INK, 10)
    kit.mesh("BM_BARREL", s)
    s = Shape().box((0, 1.7, 0), (4.0, 4.0, 4.0), shade(WOOD, 0.85))  # crate: a step up. The lid is hinged at its back edge
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 1.9, 1.7, z * 1.9), (0.75, 4.3, 0.75), INK2)
    for yaw in (0, 90, 180, 270):
        s.beam(turn((-1.6, 0.2, 2.05), yaw), turn((1.6, 3.4, 2.05), yaw), 0.6, shade(WOOD, 1.25), 4)
    kit.mesh("BM_CRATE", s)
    kit.mesh("BM_CRATE_LID", Shape().box((0, 0.25, 2.2), (4.6, 0.5, 4.6), shade(WOOD, 1.2)).box((-1.4, 0.55, 2.2), (0.6, 0.2, 4.6), INK2).box((1.4, 0.55, 2.2), (0.6, 0.2, 4.6), INK2))
    kit.fit("BM_CRATE", "BM_CRATE_LID", (0, 3.7, -2.2))
    kit.show("BM_CRATE", "LOOT", (0, 0.5, 0), WIDE, kind="loot")
    s = Shape()  # strongbox
    s.box((0, 1.0, 0), (4, 2.0, 2.6), INK2)
    for x in (-1.6, 0, 1.6):
        s.box((x, 1.0, 0), (0.5, 2.1, 2.8), BRASS2)
    kit.mesh("BM_CHEST", s)
    s = Shape().hull([(x, y, z) for x in (-2, 2) for y, z in ((0, 0), (0, 2.6), (0.8, 0.2), (0.8, 2.4), (1.4, 0.8), (1.4, 1.8))], ACCENT[1])
    for x in (-1.6, 1.6):
        s.hull([(x + e, y, z) for e in (-0.28, 0.28) for y, z in ((0, -0.1), (0, 2.7), (0.9, 0.05), (0.9, 2.55), (1.55, 0.8), (1.55, 1.8))], BRASS2)
    s.box((0, 0.1, 2.7), (0.9, 1.0, 0.3), BRASS)
    kit.mesh("BM_CHEST_LID", s)
    kit.fit("BM_CHEST", "BM_CHEST_LID", (0, 2.0, -1.3))
    kit.show("BM_CHEST", "LOOT", (0, 0.4, 0), WIDE, kind="loot")
    s = Shape()  # stacked logs between posts
    for x in (-3.4, 3.4):
        s.beam((x, -1, 0), (x * 1.05, 4.6, 0), 0.7, INK, 5)
    for j in range(4):
        for k in range(5 - j % 2):
            s.beam((-2.9 + k * 1.4 + j % 2 * 0.7, 0.55 + j * 1.05, -1.7 - pick.uniform(0, 0.4)), (-2.9 + k * 1.4 + j % 2 * 0.7, 0.55 + j * 1.05, 1.7 + pick.uniform(0, 0.4)), 1.1, shade((WOOD, 0x8A6E48)[(k + j) % 2], pick.uniform(0.85, 1.1)), 6)
    kit.mesh("BM_WOODPILE", s)
    s = Shape()  # signpost: arms with blank faces
    s.beam((0, -3, 0), (0.3, 9.6, 0), 0.95, INK, 6).cylinder((0.3, 9.4, 0), 0.75, 1.9, BRASS, 6, 0)
    for y, yaw, c in ((8.2, 20, ACCENT[0]), (6.7, 150, IVORY), (5.2, 265, TEAL[0])):
        p = Shape().hull([(x, y + v, z) for x, v in ((0.3, 0.55), (0.3, -0.55), (3.6, 0.65), (3.6, -0.65), (4.8, 0)) for z in (-0.18, 0.18)], shade(c, 0.95))
        s.add(p, (0.2, 0, 0), yaw)
    for k in range(5):
        s.rock((math.sin(k * 1.26) * 1.1, 0.1, math.cos(k * 1.26) * 1.1), (1.4, 1.1, 1.3), (STONE, STONE2)[k % 2], k, 10)
    kit.mesh("BM_SIGNPOST", s)
    s = Shape().box((0, 5.2, 0), (7.6, 4.8, 0.5), shade(WOOD, 0.95))  # notice board
    for x in (-4, 4):
        s.beam((x, -3, 0), (x * 1.06, 9.4, 0), 1.0, INK, 6)
        horn(s, (x * 1.06, 9.2, 0), (x, 0, 0), 2.2, INK)
        s.hull([(e * x * 1.4 / 4 * u, y, z) for e in (1,) for u, y, z in ((0, 9.9, 0.1), (0, 9.4, 0.1), (3.9, 8.3, 1.4), (3.9, 7.9, 1.4), (3.9, 8.3, -1.4), (3.9, 7.9, -1.4), (0, 9.9, -0.1))], ACCENT[0])
    kit.mesh("BM_NOTICE_BOARD", s)
    for k in range(6):
        kit.show("BM_NOTICE_BOARD", f"PAPER_{k + 1}", (-2.4 + k % 3 * 2.4, 5.3 - k // 3 * 2.2, 0.32), (1.4, 1.8, 0.2), "BM_STAND_PAPER" if k != 4 else None, kind="notice")
    s = Shape()  # spiked garden wall, 12 studs
    s.box((0, -1.0, 0), (12, 5.0, 1.5), shade(FOOTING, 0.72))
    for j in range(2):
        x = -6.0
        while x < 5.4:
            w = min(pick.uniform(2.0, 3.4), 6 - x)
            s.box((x + w / 2, 0.35 + j * 1.5, 0), (w - 0.14, 1.4, 2.0 + pick.uniform(0, 0.3)), shade(FOOTING, pick.choice([0.84, 0.95, 1.07])), top=0.95)
            x += w
    s.box((0, 2.85, 0), (12.2, 0.5, 2.3), INK2)
    for x in (-5.4, 5.4):
        s.box((x, 0.6, 0), (1.9, 7.0, 2.7), shade(FOOTING, 1.02), top=0.86).cylinder((x, 4.0, 0), 1.1, 2.0, INK, 4, 0)
    for k in range(3):
        s.cylinder((-2.7 + k * 2.7, 3.0, 0), 0.4, 1.5, INK, 4, 0)
    kit.mesh("BM_WALL", s)
    s = Shape()  # street tree: a leaning trunk under heaps of leaf, bells of blossom hanging from it
    pavers(s, 2.6, 3.8, 9, (STONE, STONE2, FOOTING), -0.3, 0.7, 0.1, seed=8)
    s.cylinder((0, -0.6, 0), 2.6, 0.9, mix(SOIL, MINT[2], 0.5), 9, 2.4)
    tube(s, [(0, -2, 0), (0.3, 3, 0), (1.4, 7.5, 0.2), (1.2, 12, 0), (0.2, 15.5, -0.3)], [1.5, 1.05, 0.85, 0.7, 0.4], lambda i, k: shade(0x6A5A48, 0.85 + 0.12 * (k % 3)), 7)
    for a, y in ((0.4, 8), (2.6, 9.5), (4.4, 10.5)):
        tube(s, [(1.3, y, 0), (1.3 + math.sin(a) * 3, y + 2.6, math.cos(a) * 3), (1.3 + math.sin(a) * 5.2, y + 4, math.cos(a) * 5.2)], [0.55, 0.42, 0.2], 0x6A5A48, 5)
    kit.mesh("BM_TREE", s)
    s = Shape()
    for k, (x, y, z, q) in enumerate(((0.8, 17.5, 0, 9), (3.2, 13.8, 4.6, 7.5), (4.4, 14.8, -3.6, 7), (-3.8, 14.6, -2.6, 7.4), (-2.6, 13.4, 3.4, 6.2))):
        blob(s, (x, y, z), (q, q * 0.72, q), (MINT[0], MINT[2])[k % 2], MINT[1], MINT[2], 26, 40 + k)
    for k in range(7):
        a = k * 0.9
        x, z = 0.6 + math.sin(a) * 5.4, math.cos(a) * 5.4
        lathe(s, (x, 9.2 + k % 3 * 0.8, z), [(1.0, 0), (0.7, 0.5), (0.6, 1.1), (0.15, 1.7)], (ACCENT[2], BELL[2])[k % 2], 6)
    kit.mesh("BM_TREE_LEAVES", s, solid=False, anim="Foliage", pivot=(0.8, 10, 0))
    kit.fit("BM_TREE", "BM_TREE_LEAVES")
    s = Shape().box((0, -0.2, 0), (9, 2.8, 5), INK2).box((0, 1.05, 0), (8, 0.4, 4), mix(SOIL, 0x4A3B2A, 0.5))  # garden bed
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 4.4, 0.4, z * 2.4), (0.8, 3.0, 0.8), INK)
    for z in (-1.1, 1.1):
        s.box((0, 1.3, z), (7.6, 0.35, 1.0), mix(SOIL, 0x4A3B2A, 0.25), top=0.8)
    kit.mesh("BM_GARDEN_BED", s)
    s = Shape()
    for k in range(6):
        x, z = -2.6 + k % 3 * 2.6, -1.1 + k // 3 * 2.2
        tuft(s, (x, 0, z), 1.7 + 0.4 * (k % 2), 1.2, 6, MINT, k, 0.42)
        s.rock((x, 0.35, z), (0.9, 0.8, 0.9), (ACCENT[2], CLOTH[3])[k % 2], k, 10)
    kit.mesh("BM_CROP", s, solid=False, anim="Foliage")
    kit.show("BM_GARDEN_BED", "CROP", (0, 1.4, 0), (7.6, 3, 4), "BM_CROP", kind="crop")
    s = Shape().beam((0, -3, 0), (0, 5.4, 0), 0.9, INK, 6).beam((-2.9, 4.4, 0), (2.9, 4.4, 0), 0.7, INK2, 5)  # training dummy
    kit.mesh("BM_DUMMY", s)
    s = lathe(Shape(), (0, 0, 0), [(0.9, 2.0), (1.35, 2.6), (1.55, 4.4), (1.0, 5.1), (0.5, 5.3)], lambda i, k: shade(0xB09A68, 0.9 + 0.08 * (k % 2)), 8).rock((0, 6.2, 0), (1.9, 2.0, 1.9), 0xB09A68, 2, 18)
    s.cylinder((0, 3.0, 0), 1.56, 0.5, ACCENT[0], 8).cylinder((0, 5.0, 0), 0.8, 0.3, BRASS2, 8)
    for x in (-1, 1):
        s.cylinder((x * 2.1, 4.4, 0), 0.62, 1.3, 0xB09A68, 6, 0.5, roll=-90 * x)
    kit.mesh("BM_DUMMY_BODY", s, anim="Sway", pivot=(0, 2, 0))
    kit.fit("BM_DUMMY", "BM_DUMMY_BODY")
    kit.show("BM_DUMMY", "HIT", (0, 2, 0), (4, 5, 2.4), kind="target")
    s = Shape()  # butt with a painted face
    for x in (-1, 1):
        s.beam((x * 2.4, -1.5, 1.4), (x * 0.5, 7.4, -0.6), 0.7, INK, 5)
    s.beam((0, -1.5, -3.4), (0, 7, -0.6), 0.7, INK, 5)
    kit.mesh("BM_TARGET", s)
    s = Shape()
    for q, z, c in ((2.7, 0, 0xB09A68), (2.2, 0.3, INK2), (1.6, 0.42, shade(IVORY, 0.95)), (0.95, 0.54, ACCENT[0]), (0.35, 0.66, BRASS)):
        s.cylinder((0, 0, z), q, 0.7 if z == 0 else 0.35, c, 12, pitch=90)
    kit.mesh("BM_TARGET_FACE", s, anim="Sway")
    kit.fit("BM_TARGET", "BM_TARGET_FACE", (0, 4.6, 0.7))
    kit.show("BM_TARGET", "HIT", (0, 1.9, 1.4), (5.4, 5.4, 1), kind="target")
    s = Shape()  # grave: a leaning slab with a bell niche
    s.hull([(x, y, z) for x, y in ((-1.7, -1.5), (1.7, -1.5), (1.8, 3.4), (0, 5.4), (-1.6, 3.6)) for z in (-0.5, 0.5)], shade(STONE, 0.95))
    s.hull([(x, y, z) for x, y in ((-0.8, 1.0), (0.8, 1.0), (0.8, 2.9), (0, 3.9), (-0.8, 2.9)) for z in (0.4, 0.62)], STONE2).box((0, -0.3, 2.6), (3.4, 1.2, 5), shade(FOOTING, 0.9), top=0.94).cylinder((0, 5.0, 0), 0.4, 1.1, BRASS, 5, 0)
    tuft(s, (1.6, 0.1, 1.0), 1.7, 1.2, 5, MINT, 3, 0.36)
    kit.mesh("BM_GRAVE", s)
    s = Shape()  # paddock rail, 12 studs
    for x in (-5.6, 5.6):
        s.beam((x, -3, 0), (x, 5.2, 0), 1.2, INK, 6).cylinder((x, 5.0, 0), 0.7, 1.2, BRASS2, 6, 0)
    for y in (1.6, 3.7):
        s.beam((-6, y + 0.2, 0.3), (6, y - 0.1, 0.3), 0.7, shade(WOOD, 1.1), 5)
    kit.mesh("BM_RAIL", s)
    s = Shape().box((0, 0.7, 0), (8, 2.4, 3), shade(WOOD, 0.9))  # trough
    for x in (-3.6, 3.6):
        s.box((x, 0.8, 0), (0.7, 3, 3.6), INK2)
    kit.mesh("BM_TROUGH", s)
    kit.mesh("BM_TROUGH_WATER", Shape().box((0, 1.95, 0), (6.6, 0.2, 2.2), 0x5FA9B4), solid=False, effect="Water")
    kit.fit("BM_TROUGH", "BM_TROUGH_WATER")
    s = Shape()  # open stable: three bays under a swept shed roof
    for x in (-13, -4.4, 4.4, 13):
        s.beam((x, -3, 5.6), (x * 1.03, 11, 6.4), 1.7, INK, 6).beam((x, -3, -5.6), (x, 9, -5.6), 1.5, INK, 6)
        s.beam((x, 10.6, 7.6), (x, 13.4, -1.5), 1.0, INK2, 5).beam((x, 13.4, -1.5), (x, 8.8, -7), 1.0, INK2, 5)
        s.box((x, 2.6, 0), (0.7, 5.6, 10.6), shade(WOOD, 0.85))
        horn(s, (x, 11.4, 8.4), (0, 0, 1), 2.6, INK)
    s.box((0, 4.2, -5.6), (26, 8.4, 0.7), shade(WOOD, 0.75)).box((0, -1.4, 0), (28, 3.4, 12.5), shade(FOOTING, 0.9))
    skin(s, lambda u, t: ((u - 0.5) * 30, 11.2 + 3.4 * t ** 1.5, 9 - 10.6 * t), 4, lambda t: 9, BELL, (0, 8, 0), 11, 0.55)
    skin(s, lambda u, t: ((u - 0.5) * 30, 8.6 + 6.0 * t ** 1.3, -8.4 + 6.8 * t), 3, lambda t: 9, BELL, (0, 6, 0), 12, 0.55)
    s.hull([(x, y, z) for x in (-14.6, 14.6) for y, z in ((11.0, 8.8), (10.6, 8.8), (14.3, -1.6), (12.6, -1.6))], INK2).hull([(x, y, z) for x in (-14.6, 14.6) for y, z in ((8.5, -8.2), (8.1, -8.2), (14.3, -1.6), (12.6, -1.6))], INK2)
    kit.mesh("BM_STABLE", s)
    kit.mesh("BM_HAY", Shape().box((0, 1.1, 0), (4.6, 2.6, 3), 0xB99A50).box((0.4, 3.3, 0.2), (4.2, 2.2, 2.8), 0xC7A85C, yaw=14).box((0, 1.1, 0), (0.4, 2.7, 3.1), INK2))
    s = Shape().box((0, -2.2, 0), (26, 4.8, 26), shade(FOOTING, 0.8))  # flagged yard
    for x in range(6):
        for z in range(6):
            s.box(((x - 2.5) * 4.3, 0.15, (z - 2.5) * 4.3), (4.1, 0.5 + pick.uniform(0, 0.1), 4.1), mix(shade(FOOTING, pick.uniform(0.86, 1.04)), SOIL, 0.25 * (pick.uniform() < 0.3)))
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 12.6, 0.8, z * 12.6), (1.8, 2.6, 1.8), INK2, top=0.7)
    kit.mesh("BM_YARD", s, seat="plot")
    s = Shape()  # terrace of the big house, with stairs down the front
    s.box((0, -1.6, 0), (49, 7.2, 28), shade(FOOTING, 0.92)).box((0, 2.3, 0), (50, 0.8, 29), shade(FOOTING, 1.08))
    for k in range(4):
        s.box((0, 1.6 - k * 0.75, 15.2 + k * 1.5), (15 + k, 0.8, 2.2), shade(FOOTING, 1.06 - 0.04 * (k % 2))).box((0, -0.9 - k * 0.75, 15.2 + k * 1.5), (14.6 + k, 4.2, 2.0), shade(FOOTING, 0.8))
    for x in (-1, 1):
        s.box((x * 9.4, 1.6, 17), (2.6, 6.4, 6.4), shade(FOOTING, 0.98), top=0.92)
        horn(s, (x * 9.4, 4.8, 19), (0, 0, 1), 3.4, INK)
        for k in range(5):
            s.box((x * (12.4 + k * 2.8), 4.2, 13.8), (1.0, 3.2, 1.0), INK, top=0.7)
        s.box((x * 18, 5.9, 13.8), (13.4, 0.7, 1.3), INK2)
    for k in range(20):
        s.box((-23 + k * 2.42, pick.uniform(-0.4, 1.0), 14.2), (2.2, 1.5, 0.7), shade(FOOTING, pick.choice([0.84, 0.95, 1.05])), top=0.95) if abs(-23 + k * 2.42) > 9 else None
    kit.mesh("BM_TERRACE", s)

    # Parts of the foundry.
    kit.mesh("BM_FORGE_FIRE_GLOW", Shape().add(flames(), (-1.2, 0, 0), 0, 1.0).add(flames(), (1.3, 0, 0.2), 70, 0.85), solid=False, anim="Flicker", effect="Embers")
    kit.mesh("BM_FORGE_SMOKE", Shape().cylinder((0, 0, 0), 1.7, 0.3, 0x2A2228, 6), solid=False, effect="Smoke", emit=(0, 1, 0))
    s = Shape().hull([(x, y, z) for x, y, z in ((-0.9, 0, -1.6), (0.9, 0, -1.6), (0.9, 3.4, -1.9), (-0.9, 3.4, -1.9), (-0.25, 1.4, 3.2), (0.25, 1.4, 3.2), (0.25, 2.0, 3.2), (-0.25, 2.0, 3.2))], ACCENT[1]).box((0, 3.6, -0.6), (2.6, 0.5, 3.6), INK, pitch=14).box((0, 0.4, -0.5), (2.6, 0.8, 3.4), INK).beam((0, 1.7, 2.8), (0, 1.7, 4.6), 0.6, BRASS2, 6)
    kit.mesh("BM_BELLOWS", s, anim="Pulse")
    s = Shape().cylinder((0, 0, 0), 1.5, 1.7, shade(WOOD, 0.8), 8, 1.35).box((0, 2.1, 0), (1.5, 0.9, 1.2), INK).box((0, 2.9, 0), (3.0, 0.9, 1.5), INK2).hull([(1.4, 3.3, 0.7), (1.4, 3.3, -0.7), (1.4, 2.5, 0.5), (1.4, 2.5, -0.5), (3.4, 3.25, 0)], INK2)
    kit.mesh("BM_ANVIL", s)
    kit.show("BM_ANVIL", "WORK", (0, 3.35, 0), LONG, "BM_STAND_BLADE", kind="craft")
    s = Shape().beam((0, 0, 0), (0, -3.6, 0), 0.35, INK2, 5)
    lathe(s, (0, -7.4, 0), [(0.9, 0), (1.7, 0.8), (1.9, 2.2), (2.1, 2.6), (1.7, 2.6), (1.5, 1.4)], lambda i, k: shade(INK, 1.2) if i < 3 else BRASS2, 10)
    for e in (-1, 1):
        s.beam((e * 1.9, -5.2, 0), (0, -3.4, 0), 0.3, INK2, 4)
    kit.mesh("BM_LADLE", s, solid=False, anim="Sway")
    kit.mesh("BM_LADLE_GLOW", Shape().cylinder((0, -5.4, 0), 1.6, 0.3, 0xF6A043, 10), solid=False, anim="Pulse", effect="Glow")
    kit.fit("BM_LADLE", "BM_LADLE_GLOW")
    s = Shape()  # chain and hook on the crane
    for k in range(5):
        s.beam((0, -k * 1.1, 0), (0, -k * 1.1 - 1.3, 0), 0.55 if k % 2 else 0.35, (INK2, BRASS2)[k % 2], 4)
    tube(s, [(0, -5.6, 0), (0.7, -6.6, 0), (0.5, -7.6, 0), (-0.4, -7.7, 0), (-0.8, -7.0, 0)], [0.35, 0.32, 0.28, 0.22, 0.05], BRASS2, 5)
    kit.mesh("BM_HOOK", s, solid=False, anim="Sway")
    kit.show("BM_HOOK", "HUNG", (0, -11.6, 0), HERO, kind="hook")
    s = Shape().cylinder((0, -0.4, 0), 6.0, 0.9, STONE2, 10, 5.6)  # a cast bell cooling in the yard, mouth down on blocks
    for k in range(4):
        s.box((math.sin(k * 1.57) * 3.4, 1.0, math.cos(k * 1.57) * 3.4), (1.6, 1.4, 1.6), WOOD, yaw=k * 90)
    s.add(bell(4.3, 7.6, 14, (BRASS2, 0x8E6A30, 0x6A4C22), BRASS), (0, 9.4, 0))
    kit.mesh("BM_CAST_BELL", s)
    # Parts of the brewery.
    kit.mesh("BM_STILL", still(), effect="Steam", emit=(-3.4, 22.4, 0))
    kit.mesh("BM_STILL_GLOW", Shape().cylinder((0, 6.4, 10.75), 2.1, 0.35, 0xF6A043, 10, pitch=90), solid=False, anim="Pulse", effect="Glow")
    # Moving parts of the tall pieces.
    for name, c in (("CORAL", (ACCENT[0], ACCENT[1])), ("TEAL", (TEAL[0], CLOTH[0])), ("IVORY", (CLOTH[0], BELL[2]))):
        kit.mesh(f"BM_LONG_CLOTH_{name}", hung_cloth(7, 17, c, len(name), 8, 4, False), solid=False, anim="Sway")
    for name, r in (("WIDE", 8.6), ("SLIM", 6.2)):
        s, n = Shape(), 18
        loft(s, [[(math.sin(2 * math.pi * k / n) * q, y, math.cos(2 * math.pi * k / n) * q) for k in range(n)] for q, y in ((r - 0.5, -0.5), (r + 0.5, -0.4), (r + 0.7, 0.4), (r - 0.5, 0.5))], lambda i, k: BRASS if k % 3 else BRASS2, closed=True)
        for k in range(6):
            a = math.pi * k / 3
            s.hull([(math.sin(a + w) * q, y, math.cos(a + w) * q) for w, q, y in ((-0.09, r + 0.5, 0), (0.09, r + 0.5, 0), (0, r + 0.5, 0.8), (0, r + 0.5, -0.8), (0.05, r + 3.2, 0))], INK)
        kit.mesh(f"BM_CHIME_RING_{name}", s, solid=False, anim="Spin")
    s = Shape()
    for k in range(5):
        a = k * 1.257
        s.beam((math.sin(a) * 1.4, -1, math.cos(a) * 1.4), (math.sin(a) * 1.4, -5 - 1.1 * (k * 2 % 5), math.cos(a) * 1.4), 0.55, (BRASS, 0xB99242)[k % 2], 6)
    s.cylinder((0, -1.1, 0), 2.0, 0.5, INK, 8).beam((0, -0.8, 0), (0, 0.6, 0), 0.25, BRASS2, 4)
    kit.mesh("BM_CHIMES", s, solid=False, anim="Sway")
    s = lathe(Shape(), (0, 0, 0), [(0.5, 0), (1.9, 1.0), (2.5, 2.2), (2.7, 2.4), (2.2, 2.4), (1.6, 1.4)], lambda i, k: BRASS2 if i > 2 else INK, 8)  # fire bowl
    kit.mesh("BM_BRAZIER", s)
    kit.fit("BM_BRAZIER", "BM_FIRE_GLOW", (0, 1.5, 0))
    s = Shape().cylinder((0, 0, -0.35), 3.4, 0.7, BRASS2, 14, pitch=90).cylinder((0, 0, 0.3), 1.1, 0.5, BRASS, 10, 0.6, pitch=90)
    for x in (-1.6, 1.6):
        s.beam((x, 2.8, 0), (x, 5.0, 0), 0.2, INK2, 4)
    kit.mesh("BM_GONG", s, solid=False, anim="Sway", pivot=(0, 5, 0))
    s = hung_cloth(6.4, 17, (ACCENT[0], ACCENT[1]), 4, 8, 4, False)  # big flag: a plain field to take an emblem
    s.beam((-3.6, 0.1, 0), (3.6, 0.1, 0), 0.55, INK, 5)
    kit.mesh("BM_FLAG", s, solid=False, anim="Sway")
    kit.show("BM_FLAG", "EMBLEM", (0, -9, 0.7), (4, 4, 0.2), kind="emblem")
    for name, colors, trim in (("INDIGO", BELL, INK), ("TEAL", TEAL, INK), ("TURF", (MINT[0], MINT[2], mix(MINT[0], SOIL, 0.35)), 0x4A4038)):
        kit.mesh(f"BM_COT_ROOF_{name}", horn_roof(6, 16.2, 17, colors, trim, lean=(1.5, -1.0), horns=4.2))
    for name, colors in (("INDIGO", BELL), ("TEAL", TEAL)):
        kit.mesh(f"BM_SPIRE_ROOF_{name}", horn_roof(4, 18.6, 25, colors, INK, 7, lean=(3.4, 1.0), horns=5.4, seed=6))
        kit.mesh(f"BM_PROW_ROOF_{name}", prow_roof(30, 31, 17, colors))
        kit.mesh(f"BM_FORGE_ROOF_{name}", prow_roof(31, 41, 15, colors, rise=4.0, n=8, reach=2.0, seed=8))
    kit.mesh("BM_STACK", stack())
    kit.fit("BM_STACK", "BM_CHIMNEY_POT", (1.0, 13.9, 0))
    kit.mesh("BM_LEANTO", leanto())
    kit.mesh("BM_WATCHTOWER", watchtower(), seat="plot")
    kit.fit("BM_WATCHTOWER", "BM_GONG", (0, 52.6, 0))
    for x in (-1, 1):
        kit.fit("BM_WATCHTOWER", "BM_BRAZIER", (x * 5.6, 46.8, 5.6), scale=0.8)
        kit.fit("BM_WATCHTOWER", "BM_FLAG", (x * 9.7, 44.4, 0), 90)
    kit.show("BM_WATCHTOWER", "LOOKOUT", (0, 46.9, 3), PERSON, kind="stand")
    kit.mesh("BM_DYETOWER", dyetower(), seat="plot")
    for y, reach, turns in ((22, 14, (0, 90, 180, 270)), (42, 12.5, (0, 90, 180, 270)), (62, 10, (45,))):
        for k, yaw in enumerate(turns):
            if yaw != 45:
                kit.fit("BM_DYETOWER", "BM_LONG_CLOTH_" + ("CORAL", "TEAL", "IVORY")[(k + (y == 42)) % 3], tuple(turn((0, y + 0.8, reach - 0.4), yaw)), yaw)
    kit.mesh("BM_CHIMESPIRE", chimespire(), seat="plot")
    kit.fit("BM_CHIMESPIRE", "BM_CHIME_RING_WIDE", (1.0, 34, 0))
    kit.fit("BM_CHIMESPIRE", "BM_CHIME_RING_SLIM", (0, 52, 0))
    for k in range(3):
        a = 2 * math.pi * k / 3
        kit.fit("BM_CHIMESPIRE", "BM_CHIMES", (math.sin(a) * 13.4, 28.6, math.cos(a) * 13.4))
    kit.show("BM_CHIMESPIRE", "OFFERING", (0, 5.3, 6.6), SMALL, "BM_STAND_BOX", kind="offering")
    kit.mesh("BM_GATE", gate(), seat="free")
    for part, at in (("BM_BELL", (0, 37.0, 0)), ("BM_CLAPPER", (0, 37.0, 0)), ("BM_FLAG", (-24, 38.6, 1.4)), ("BM_FLAG", (24, 38.6, 1.4)), ("BM_BRAZIER", (-30.5, 19.4, 0)), ("BM_BRAZIER", (30.5, 19.4, 0))):
        kit.fit("BM_GATE", part, at)


class Meadow(Town):
    """The town with its side streets and lots (town_plan.py), and houses dressed one by one with parts."""

    def __init__(self, name, town):
        super().__init__(name, town)
        plan = next(t for t in json.loads((prop_tools.ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8")) if t["name"] == town)
        self.streets = [(np.array(s["points"]) - (self.x, self.z), s["half"]) for s in plan["streets"]]
        self.lots = [{**r, "x": r["x"] - self.x, "z": r["z"] - self.z} for r in prop_tools.lots(self.name[5:])]

    def blocked(self, mesh, x, z, yaw, grow=0.0, road=1.5):
        c = self.foot(mesh, x, z, yaw, grow)
        edge = np.concatenate([c + (np.roll(c, -1, 0) - c) * t for t in (0, 0.33, 0.66)] + [[(x, z)]])
        for pts, half in self.streets:
            a, d = pts[:-1], np.diff(pts, axis=0)
            t = np.clip(((edge[:, None] - a) * d).sum(2) / (d ** 2).sum(1), 0, 1)
            if np.hypot(*(edge[:, None] - a - d * t[..., None]).transpose(2, 0, 1)).min() < half + 0.4:
                return "street"
        return super().blocked(mesh, x, z, yaw, grow, road)

    def build(self, mesh, x, z, yaw, front=0):
        self.host = len(self.placements)
        return super().build(mesh, x, z, yaw, front)

    def dress(self, part, at=(0, 0, 0), yaw=0, scale=1.0):
        """Add a part to the building placed last, in its own axes, as fit() would for every one of its kind."""
        host = self.placements[self.host]
        p, first = turn(at, host["yaw"]) + np.array(host["at"]), len(self.placements)
        self.place(part, p[0], p[2], host["yaw"] + yaw, y=p[1], scale=scale)
        self.placements[first]["of"] = self.host

    def on(self, lot, x, z):
        """Point of a lot, from its middle, +z towards its street."""
        r = self.lots[lot]
        p = turn((x, 0, z), r["yaw"])
        return r["x"] + p[0], r["z"] + p[2], r["yaw"]

    def house(self, lot, mesh, x=0.0, z=None, yaw=0):
        """Building on a lot, its footprint in the middle of it."""
        r = self.lots[lot]
        c = self.foot(mesh, 0, 0, yaw)
        low, high = c.min(0), c.max(0)
        z = -(low[1] + high[1]) / 2 if z is None else z
        x = x - (low[0] + high[0]) / 2 if mesh == "BM_BREWHOUSE" else x
        if high[0] - low[0] > r["wide"] or high[1] - low[1] > r["deep"] + 0.5:
            print("TOO BIG", lot, mesh, np.round(high - low, 1), r["wide"], r["deep"])
        u, v, turned = self.on(lot, x, z)
        self.build(mesh, u, v, turned + yaw)
        if mesh == "BM_YARD":
            self.taken.pop()  # things are meant to stand on it

    def yard(self, lot, items):
        """Furniture on a lot: (mesh, x, z, yaw)."""
        for mesh, x, z, yaw in items:
            u, v, turned = self.on(lot, x, z)
            self.put(mesh, u, v, turned + yaw)

    def shop(self, kind, x, z, yaw):
        """A booth with everything one kind of shop needs, each piece its own."""
        color, icon, goods = SHOPS[kind]
        self.build("BM_BOOTH", x, z, yaw)
        self.dress(f"BM_AWNING_{color}")
        for part, at, turned in goods:
            self.dress(part, at, turned)
        self.dress("BM_BOARD", (-5.6, 11.0, 7.9))
        self.dress(f"BM_ICON_{icon}", (-5.6, 8.2, 8.35))
        for q in ("BM_LANTERN", "BM_LANTERN_GLOW"):
            self.dress(q, (5.8, 10.4, 5.4))


GATE = {"WB": 292, "BE": 292}  # studs out from the middle
HOODS = {"BM_COT": (0, 0.5, 10.0), "BM_SPIRE": (0, 0.3, 7.7), "BM_PROW": (0, 0.3, 10.5)}
ROOFS = {"BM_COT": (0, 15.5, 0), "BM_SPIRE": (2.0, 36.6, 1.2), "BM_PROW": (0, 19, 1.2)}
STACKS = {"BM_COT": (-6.0, 23.0, -4.6, 200), "BM_SPIRE": (-4.0, 45.0, -4.5, 180), "BM_PROW": (6.2, 26.5, -5.5, 0)}
# lot: house, roof, hood, chimney. The rich live west above the cliff, smiths north, brewers and merchants east, dyers and weavers
# south, and the poor on the outer rim.
HOUSES = {
    0: ("BM_SPIRE", "INDIGO", "HOOD_CORAL", 0), 1: ("BM_PROW", "INDIGO", "HOOD_CORAL", 1), 2: ("BM_PROW", "TEAL", "HOOD_CORAL", 0), 4: ("BM_COT", "TEAL", "CANOPY_CORAL", 1),
    7: ("BM_SPIRE", "TEAL", "CANOPY_CORAL", 1), 9: ("BM_COT", "INDIGO", "HOOD_CORAL", 1), 11: ("BM_SPIRE", "INDIGO", "CANOPY_TEAL", 0), 15: ("BM_COT", "INDIGO", "CANOPY_CORAL", 0),
    23: ("BM_SPIRE", "TEAL", "HOOD_CORAL", 1), 25: ("BM_PROW", "INDIGO", "HOOD_TEAL", 1), 27: ("BM_SPIRE", "INDIGO", "HOOD_CORAL", 1), 28: ("BM_PROW", "TEAL", "CANOPY_CORAL", 1),
    30: ("BM_COT", "TURF", "", 1), 32: ("BM_COT", "INDIGO", "CANOPY_TEAL", 1), 33: ("BM_COT", "TURF", "", 0), 34: ("BM_SPIRE", "INDIGO", "HOOD_CORAL", 0), 35: ("BM_PROW", "INDIGO", "CANOPY_CORAL", 0),
    36: ("BM_PROW", "TEAL", "HOOD_CORAL", 1), 37: ("BM_COT", "TEAL", "HOOD_CORAL", 1), 40: ("BM_COT", "TURF", "", 1), 41: ("BM_PROW", "INDIGO", "HOOD_CORAL", 0), 42: ("BM_COT", "TURF", "CANOPY_TEAL", 0),
}


def settle(kit):
    """Houses, shops, yards and tall pieces on the 46 lots."""
    for lot, (mesh, roof, over, smoke) in HOUSES.items():
        kit.house(lot, mesh)
        kit.dress(f"{mesh}_ROOF_{roof}", ROOFS[mesh])
        if over:
            kit.dress(f"BM_{over}", HOODS[mesh])
        if smoke:
            *at, yaw = STACKS[mesh]
            kit.dress("BM_STACK", at, yaw)
        if mesh == "BM_PROW":
            kit.dress("BM_LEANTO", (13.6 if lot % 2 else -13.6, 0.2, -3), 90 if lot % 2 else -90)
    for lot, mesh in ((5, "BM_TWINBELL"), (6, "BM_BELLHOUSE"), (16, "BM_TWINBELL"), (19, "BM_BELLHOUSE"), (29, "BM_BELLHOUSE"), (38, "BM_TWINBELL"), (43, "BM_BELLHOUSE")):
        kit.house(lot, mesh)
    for lot, roof in ((8, "INDIGO"), (17, "TEAL")):  # foundries
        kit.house(lot, "BM_FORGE", z=-4)
        kit.dress(f"BM_FORGE_ROOF_{roof}", (0, 15.4, 0), 90)
        kit.yard(lot, (("BM_CAST_BELL", 13, 13.5, 0), ("BM_WOODPILE", -14, 14, 90), ("BM_WEAPON_RACK", -9.5, 14, 150), ("BM_BARREL", -19, 6, 0), ("BM_CRATE", 19.5, 4, 10)))
    for lot in (18, 21, 24):  # breweries
        kit.house(lot, "BM_BREWHOUSE")
        kit.yard(lot, (("BM_BARREL", 12, 9, 0), ("BM_BARREL", 15.2, 10, 40), ("BM_BARREL", 13.4, 12.6, 10), ("BM_CART", 14.5, 15, 100), ("BM_CRATE", -17, 14, 20)))
    # The big house: a gabled hall between two crooked towers on a terrace.
    kit.house(10, "BM_TERRACE")
    for mesh, x, z, roof, yaw in (("BM_PROW", 0, 0, "INDIGO", 0), ("BM_SPIRE", -17, -4.5, "TEAL", 4), ("BM_SPIRE", 17, -4.5, "TEAL", -4)):
        kit.dress(mesh, (x, 2.6, z), yaw)
        up = turn(ROOFS[mesh], yaw)
        kit.dress(f"{mesh}_ROOF_{roof}", (x + up[0], 2.6 + up[1], z + up[2]), yaw)
        up = turn(HOODS[mesh], yaw)
        kit.dress("BM_HOOD_CORAL", (x + up[0], 2.6 + up[1], z + up[2]), yaw)
    for x in (-1, 1):
        kit.dress("BM_BRAZIER", (x * 9.4, 4.8, 15.6))
        kit.dress("BM_FLAG", (x * 7.2, 25.4 + 2.6, 15.6), scale=0.5)
    # Dyers: hall, drying yard and tower.
    kit.house(13, "BM_WEAVEHALL", z=-7)
    kit.yard(13, (("BM_DYE_VATS", -14, 14, 0), ("BM_CLOTHLINE", 13, 13, 0), ("BM_BALES", 0, 14.5, 40), ("BM_BARREL", -23, 8, 0)))
    kit.house(20, "BM_DYETOWER")
    # Smiths' shops, each on its own flagged yard.
    for lot, kind, items in ((3, "weapons", (("BM_DUMMY", -9.5, 9.5, 20), ("BM_ANVIL", 10, 8, 0))), (14, "armour", (("BM_WEAPON_RACK", 10, 8.5, -60), ("BM_CHEST", -10, 9, 20)))):
        kit.house(lot, "BM_YARD")
        kit.shop(kind, *kit.on(lot, 0, -6))
        kit.yard(lot, items)
    # Market between the two roads.
    for x in (-13, 13):
        kit.house(12, "BM_YARD", x=x, z=-5)
    for kind, x, z, yaw in (("food", -12, -12, 0), ("potions", 12, -12, 0), ("tools", -18.5, 8.6, 90), ("curios", 18.5, 8.6, -90)):
        u, v, turned = kit.on(12, x, z)
        kit.shop(kind, u, v, turned + yaw)
    kit.yard(12, (("BM_POT", 0, -2, 0), ("BM_NOTICE_BOARD", 0, 17, 0), ("BM_CRATE", 0, -15, 20), ("BM_BARREL", -23.5, -6, 0), ("BM_BARREL", 23.5, -6, 0)))
    # Training yard, watch post, garden, graveyard, wind shrine and stable.
    kit.house(26, "BM_YARD", z=0)
    kit.yard(26, (("BM_DUMMY", -8, -6, 0), ("BM_DUMMY", 0, -8, 0), ("BM_DUMMY", 8, -6, 0), ("BM_TARGET", -14.5, -12, 0), ("BM_TARGET", 14.5, -12, 0), ("BM_WEAPON_RACK", -15, 4, 90), ("BM_WEAPON_RACK", 15, 4, -90), ("BM_ARMOUR_STAND", 15, -4, -90), ("BM_CHEST", -14.5, -3, 90)))
    kit.house(44, "BM_WATCHTOWER")
    kit.yard(22, [("BM_GARDEN_BED", x, z, 0) for x in (-6, 6) for z in (-9, -1, 7)] + [("BM_BENCH", 0, 12, 180), ("BM_BARREL", 12.4, -11, 0), ("BM_BARREL", 0, -11.5, 0)])
    kit.yard(31, [("BM_GRAVE", x, z, (x * 7 + z * 3) % 11 - 5) for z in (-9, 1) for x in (-9.5, -3.4, 3.4, 9.5)] + [("BM_TREE", 0, 10, 0), ("BM_LAMP", -11, 10, 0)])
    kit.house(39, "BM_CHIMESPIRE")
    kit.yard(39, (("BM_BENCH", -11, 9, 140), ("BM_BENCH", 11, 9, 220)))
    kit.house(45, "BM_STABLE", z=-9)
    kit.yard(45, (("BM_TROUGH", 7, 3, 0), ("BM_HAY", -9, 3, 20), ("BM_CART", 0, 9, 80), ("BM_HAY", -15, 4, 80)) + tuple(("BM_RAIL", x, 16.5, 0) for x in (-12, 12)))


def dress_streets(kit):
    """Lamps, trees, posts and benches along every street, then walls and yard clutter round the lots."""
    along = []
    for n, (pts, half) in enumerate(kit.streets):
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        for k, run in enumerate(np.arange(9, far[-1] - 4, 12.5)):
            p, q = (np.array([np.interp(run + e, far, pts[:, i]) for i in (0, 1)]) for e in (-2, 2))
            d = (q - p) / max(np.linalg.norm(q - p), 0.1)
            for side_ in (1, -1):
                m = np.array((-d[1], d[0])) * side_
                along.append((k + (side_ < 0) * 2 + n, (p + q) / 2, m, half))
    for k, at, m, half in along:  # every spot takes the first thing on its list that fits
        item, gap = {0: ("BM_LAMP", 3.0), 2: ("BM_TREE", 5.6), 5: ("BM_BENCH", 3.2), 7: ("BM_BARREL", 3.2)}.get(k % 8, (None, 0))
        if item == "BM_TREE" and k % 16 > 7:
            item, gap = "BM_FLOWERBED", 7.0
        if item:
            u, v = at + m * (half + gap)
            kit.put(item, u, v, math.degrees(math.atan2(-m[0], -m[1])) + (90 if item == "BM_LAMP" else 0) - (180 if item == "BM_BENCH" else 0), grow=0)
    for road in kit.roads:
        for run in (62, 98, 170, 250, 300):
            kit.put("BM_SIGNPOST" if run in (62, 300) else "BM_TREE", *kit.spot(road, run, 1 if run % 4 else -1, 6.4), grow=0)
    pick = np.random.default_rng(17)
    for i, r in enumerate(kit.lots):
        w, d = r["wide"] / 2, r["deep"] / 2
        rim = math.hypot(r["x"], r["z"]) > 226
        mesh = "BM_RAIL" if rim or i in (45, 26) else ("BM_WALL", "BM_FENCE", "BM_WALL")[i % 3]
        for x in (-1, 1):
            for z in np.arange(-d + 7, d - 8, 12.3):
                kit.yard(i, ((mesh, x * (w + 0.4), z, 90),))
        for x in np.arange(-w + 7, w - 5, 12.3):
            if pick.uniform() < 0.6:
                kit.yard(i, ((mesh, x, -d - 0.6, 0),))
        clutter = [("BM_CRATE", 8), ("BM_BARREL", 0), ("BM_WOODPILE", 0), ("BM_BARREL", 30), ("BM_BALES", 40), ("BM_CRATE", -15), ("BM_GARDEN_BED", 90), ("BM_CLOTHLINE", 0)]
        for k in range(5):
            name, yaw = clutter[(i * 3 + k * (1 + i % 3)) % 8]
            for _ in range(3):
                side_ = 1 if (k + i) % 2 else -1
                x, z = side_ * (w - pick.uniform(2.2, 5)), pick.uniform(-d + 3, d - 3)
                u, v, turned = kit.on(i, x, z)
                if kit.put(name, u, v, turned + yaw, grow=0.2):
                    break


def nestle(kit):
    """Set stones, turf and pots against every building: more where the hill comes down to it, none before the door."""
    pick = np.random.default_rng(21)
    skip = ("BM_BOOTH", "BM_YARD", "BM_WATCHTOWER", "BM_DYETOWER", "BM_CHIMESPIRE")
    halls = {"BM_SPIRE": (8.9, 9.0), "BM_PROW": (10.9, 11.9), "BM_FORGE": (16.8, 12.2), "BM_TERRACE": (25, 14.4), "BM_STABLE": (14.4, 6.6)}
    rounds = {"BM_COT": [(0, 0, 12.2)], "BM_BREWHOUSE": [(-5, 0, 14.3), (14.5, -2, 5.8)], "BM_BELLHOUSE": [(0, 0, 13.4)], "BM_TWINBELL": [(-6, 0, 12.4), (11, 2.5, 9.8)], "BM_STALKHOUSE": [(0, 0, 10.6)], "BM_BELLSTALK": [(0, 0, 18.6)]}
    for mesh, x0, z0, yaw in kit.homes:
        if mesh in skip:
            continue
        spots, (hx, hz) = [], halls.get(mesh, (20.6, 11.2))
        for cx, cz, r in rounds.get(mesh, ()):
            for k in range(8):
                for a in (22.5 + 45 * k, 45 * k):  # a corner, then the middle of a side
                    t, q = math.radians(a), r if a % 45 else r * 0.93
                    x, z = cx + math.sin(t) * q, cz + math.cos(t) * q
                    if all(math.hypot(x - u, z - v) > w - 0.6 for u, v, w in rounds[mesh]):
                        spots.append((x, z, a, a % 45 > 0))
        if mesh not in rounds:
            spots = [(x * hx, z * hz, 0 if z > 0 else 180, abs(x) > 0.9) for x in (-0.97, -0.64, -0.34, 0.34, 0.64, 0.97) for z in (-1, 1)] + [(x * hx, z * hz, x * 90, False) for z in (-0.7, 0, 0.7) for x in (-1, 1)]
        door, chosen = {"BM_TWINBELL": -6, "BM_BREWHOUSE": -5}.get(mesh, 0), []
        for x, z, a, corner in spots:
            if z > 0 and abs(x - door) < 6.5 or mesh == "BM_CLOUDLOOM" and abs(x) > 19 and z > -4:
                continue
            p, out = turn((x, 0, z), yaw), turn((math.sin(math.radians(a)), 0, math.cos(math.radians(a))), yaw)
            u, v = x0 + p[0], z0 + p[2]
            rise = kit.height(u + out[0] * 9, v + out[2] * 9) - kit.height(u, v)
            chosen.append((rise * 0.25 + 0.5 * corner + pick.uniform(0, 1.3), u, v, yaw + a, z > 0))
        for k, (_, u, v, a, front) in enumerate(sorted(chosen, reverse=True)[:7 if hx > 14 and mesh not in rounds or len(rounds.get(mesh, "")) > 1 else 4]):
            name = "BM_NOOK_POTS" if front and k % 2 == 0 else ("BM_NOOK_STONES", "BM_NOOK_TURF")[k % 2]
            kit.place(name, kit.x + u, kit.z + v, a + pick.uniform(-14, 14), sink=0.12, scale=round(float(pick.uniform(0.8, 1.2)), 2) if name != "BM_NOOK_POTS" else 1)

    # Where the ground falls away close by, a dry-stone wall holds it.
    for mesh, x0, z0, yaw in kit.homes:
        if mesh in ("BM_BOOTH",):
            continue
        reach = max(kit.foot(mesh, 0, 0, 0).max(0)) + 7.5
        for a in np.arange(0, 360, math.degrees(8.6 / reach)):
            out = np.array((math.sin(math.radians(a)), math.cos(math.radians(a))))
            top, foot = (kit.height(*(np.array((x0, z0)) + out * (reach + d))) for d in (-2, 8))
            u, v = np.array((x0, z0)) + out * reach
            if foot < top - 4 and not kit.blocked("BM_RETAIN", u, v, a, -1.5, road=5):
                kit.place("BM_RETAIN", kit.x + u, kit.z + v, a, y=top + 0.35 * math.sin(a))


def main():
    kit = Meadow("town_bellmeadow", "Bellmeadow")
    furniture(kit)
    shop_parts(kit)
    street_parts(kit)
    for name, home, emit in (("BM_BELLHOUSE", bellhouse, (0, 7, 15)), ("BM_TWINBELL", twinbell, (-6, 9, 15)), ("BM_STALKHOUSE", stalkhouse, (0, 9, 13)), ("BM_WEAVEHALL", weavehall, (0, 8, 16)),
                             ("BM_CLOUDLOOM", cloudloom, (0, 8, 16)), ("BM_BELLSTALK", bellstalk, (0, 48, 12)), ("BM_COT", cot, (0, 8, 14)), ("BM_SPIRE", spire, (0, 20, 14)),
                             ("BM_PROW", prow, (0, 17, 16)), ("BM_FORGE", forge, (-8, 8, 6)), ("BM_BREWHOUSE", brewhouse, (-5, 8, 16))):
        home().mesh(kit, name, emit)
    # The Cloudloom sells from a counter by its door.
    for part, *at in (("BM_COUNTER", (-14, 0.4, 19.5), 0), ("BM_ROLL_RACK", (-14, 0.4, 12.8), 0), ("BM_COUNTER_CLOTH", (-14, 4.6, 19.5), 0), ("BM_CANOPY_CORAL", (-14, 1.6, 11.2), 0, 1.2), ("BM_PEDESTAL", (11.6, 0.2, 15.6), 0), ("BM_PEDESTAL", (17, 0.2, 15.6), 0)):
        kit.fit("BM_CLOUDLOOM", part, *at)
    kit.show("BM_CLOUDLOOM", "KEEPER", (-14, 0.4, 16.2), PERSON, kind="stand")
    for k, x in enumerate((-18, -14, -10)):
        kit.show("BM_CLOUDLOOM", f"CUSTOMER_{k + 1}", (x, 0.2, 24), PERSON, yaw=180, kind="stand")

    kit.place("BM_SQUARE", kit.x, kit.z)
    kit.build("BM_BELLSTALK", -78, 0, 90, 24)
    kit.build("BM_CLOUDLOOM", 0, -80, 4, 13)
    kit.build("BM_WEAVEHALL", -10, 74, 174, 13)
    kit.build("BM_TWINBELL", -76, -58, 52, 12)
    kit.build("BM_STALKHOUSE", -62, 52, 128, 10)
    kit.build("BM_BELLHOUSE", 86, 0, -90, 13)
    for mesh, road, run, side_, front in (("BM_BELLHOUSE", "BE", 112, -1, 13), ("BM_STALKHOUSE", "WB", 88, 1, 10), ("BM_BELLHOUSE", "WB", 126, 1, 13),
                                          ("BM_STALKHOUSE", "BE", 142, 1, 10), ("BM_TWINBELL", "WB", 116, -1, 12)):
        kit.along(mesh, road, run, side_, front, 8)
    for kind, x, z, yaw in (("cloth", -47, -30, 58), ("food", 24, 57, 203), ("curios", -38, 51, 146)):
        kit.shop(kind, x, z, yaw)
    settle(kit)
    for road in kit.roads:  # gates where the roads come in
        x, z, yaw = kit.spot(road, GATE[road], 1, -kit.roads[road][1])
        kit.place("BM_GATE", kit.x + x, kit.z + z, yaw + 90 + 180)
        for e in (-1, 1):
            p = turn((e * 30.5, 0, 0), yaw + 90)
            kit.taken.append(("BM_GATE", kit.foot("BM_PEDESTAL", x + p[0], z + p[2], yaw, 6)))
    kit.put("BM_WELL", -34, 24)
    kit.ring(("BM_FLOWERBED", "BM_BENCH", "BM_FLOWERBED", "BM_LAMP"), 48, 6, 60)
    for road in kit.roads:
        kit.lamps("BM_LAMP", road, (54, 82, 114, 150, 190, 235, 285, 330), 4.6)
    for x, z, yaw in ((-100, -56, 20), (-34, 104, 10), (24, 104, -12), (-30, -106, 0)):
        kit.put("BM_CLOTHLINE", x, z, yaw)
    for x, z, yaw in ((32, -62, 30), (-34, 58, 0), (-46, -74, 0)):
        kit.put("BM_BALES", x, z, yaw)
    kit.put("BM_CART", 34, -76, 60)
    kit.put("BM_CART", 22, 84, -40)
    for x, z, yaw in ((30, 66, 60), (-40, 84, 0), (24, 90, 0)):  # one or two of these find room by the Weave Hall
        kit.put("BM_DYE_VATS", x, z, yaw)
    dress_streets(kit)
    nestle(kit)
    for x, z, y, yaw, scale in ((-122, -34, 58, 30, 1.0), (-128, 30, 84, 160, 0.75), (-104, 66, 72, 250, 0.6), (-108, -78, 96, 80, 0.55), (182, -22, 70, 0, 0.9)):
        kit.place("BM_ISLET", kit.x + x, kit.z + z, yaw, y=kit.y + y, scale=scale)
    from collections import Counter
    print("BUILT", dict(Counter(m for m, *_ in kit.homes)), "SLOTS", sum(len(kit.meshes[p["mesh"]].get("slots", ())) for p in kit.placements), flush=True)

    kit.look("approach_ne", (330, -262, 8), (60, -60, 40))
    kit.look("approach_se", (330, 262, 8), (60, 60, 40))
    kit.look("above", (300, 330, 330), (0, 0, 0))
    kit.look("above_north", (120, -420, 260), (0, 0, 0))
    kit.look("far", (620, 480, 60), (0, 0, 40))
    kit.look("square_west", (36, 6, 6), (-78, 0, 44))
    kit.look("square_north", (0, 34, 6), (-6, -78, 22))
    kit.look("cloudloom", (-22, -36, 7), (-8, -80, 12))
    for name, lot, eye, to in (("market", 12, (0, 30, 9), (0, -8, 6)), ("forge", 8, (6, 34, 7), (-2, 0, 14)), ("brewery", 24, (16, 40, 8), (0, 0, 16)), ("manor", 10, (12, 48, 8), (0, 0, 22)), ("training", 26, (12, 26, 9), (0, -6, 4)),
                               ("weapons", 3, (5, 14, 6.5), (0, -8, 6)), ("tower", 44, (26, 40, 8), (0, 0, 32)), ("dyers", 20, (30, 40, 8), (0, 0, 34)), ("shrine", 39, (24, 44, 8), (0, 0, 34)), ("poor", 33, (24, 36, 7), (0, 0, 8)),
                               ("garden", 22, (10, 26, 9), (0, -4, 2)), ("graves", 31, (8, 26, 9), (0, -4, 2)), ("stable", 45, (14, 36, 9), (0, -6, 4)), ("house_spire", 0, (14, 34, 7), (0, 0, 24)), ("house_prow", 1, (14, 34, 7), (0, 0, 18)), ("house_cot", 4, (12, 32, 7), (0, 0, 14))):
        a, b = kit.on(lot, *eye[:2]), kit.on(lot, *to[:2])
        kit.look(name, (a[0], a[1], eye[2]), (b[0], b[1], kit.height(b[0], b[1]) - kit.y + to[2]))
    for name, n, run, ahead in (("street_a", 0, 20, 90), ("street_b", 1, 20, 90)):
        pts, _ = kit.streets[n]
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        a, b = (tuple(np.interp(q, far, pts[:, i]) for i in (0, 1)) for q in (run, run + ahead))
        kit.look(name, (*a, 6), (*b, kit.height(*b) - kit.y + 12))
    kit.finish()


if __name__ == "__main__":
    main()
