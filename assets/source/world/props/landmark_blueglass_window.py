"""Blueglass Window, Frostveil: a natural arch of old ice with leaded blue glass still standing in its frame.

The glass is one mesh to a tone, so each can pulse or change colour as a whole; the lead between the panes stays still.
Run as prop_tools.py says. Shared snow, ropes and lanterns: town_rimeford.py.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, ground, turn  # noqa: E402
from town_rimeford import SNOW, SNOW_DEEP, SNOW_LOW, drift_, lantern, loft, mound, pipe, shade, timber  # noqa: E402

X, Z, FACING, SIZE = 192, -4416, 30, 1.2  # the frame faces the road to the south west and the snowfields to the north east
ICE, ICE2, ICE3, DEEP = 0xA3C2D6, 0x8FB3CB, 0x779FBE, 0x5882A8
GLASS = {"BLUE": 0x2F74B8, "DEEP": 0x2A5D9C, "PALE": 0x4A92C6, "VIOLET": 0x5C63AE}
GROUND = 0xBFCCDA
STONE, STONE2, STONE3, LEAD, WOOD, FUR = 0x7B88A3, 0x5F6B86, 0x6D7A95, 0x39435A, 0x6B4E38, 0xA8705A


def frame_point(t, grow=0.0):
    """Middle line of the frame. t runs 0 to 1 from the right foot, over the top, to the left foot."""
    a = math.radians(-34 + 248 * t)
    sharp = 1 + 0.17 * max(0, math.sin(a)) ** 6  # a slightly pointed crown, off centre
    return np.array((math.cos(a) * (55 + grow) + 7 * math.sin(a), 66 + math.sin(a) * (72 + grow) * sharp, 0))


def along(t):
    """At t: the point, the way the frame runs there, and outwards."""
    u = frame_point(min(1, t + 0.01)) - frame_point(max(0, t - 0.01))
    u /= np.linalg.norm(u)
    return frame_point(t), u, np.array((u[1], -u[0], 0))


def girth(t):
    return 11 + 9 * abs(2 * t - 1) ** 2


def arch():
    """Blocks of old ice, each worn at its edges, with splinters and darker seams between."""
    s, r, n = Shape(), np.random.default_rng(8), 19
    for k in range(n):
        t = (k + 0.5) / n
        c, u, o = along(t)
        fat, length, side = girth(t) + r.uniform(-1.8, 2.8), 10.6 + r.uniform(0, 3.4), np.array((0, 0, 1.0))
        spin, rings, bend = r.uniform(0, 1), [], r.uniform(-1.6, 1.6)
        wob = r.uniform(0.82, 1.14, 8)
        for f, m in ((-1, 0.78), (-0.82, 0.96), (r.uniform(-0.3, 0.3), 1.04), (0.84, 0.92), (1, 0.7)):
            lean = o * r.uniform(-1.2, 1.2) + side * bend * f
            rings.append([c + lean + u * (f * length + 2.6 * math.sin(k * 2 + 3 * f + 1.2 * math.cos(a + spin * 6)) * (abs(f) < 0.9)) + (o * math.cos(a) * (1.15 if math.cos(a) > 0 else 0.8) + side * math.sin(a) * 1.05) * fat * m * w * (0.9 + 0.2 * (j % 2))
                          for j, (a, w) in enumerate(zip(2 * math.pi * (np.arange(8) + spin) / 8, wob))])
        tone = (ICE, ICE2, ICE3, ICE2)[k % 4]
        loft(s, rings, lambda i, j, tone=tone: shade(tone, (0.9, 1.0, 1.05, 0.92)[i] * (0.97 + 0.03 * ((i + j) % 3))))
        # Dark old ice in the seam, and a splinter or two leaning out of it.
        e, u2, o2 = along((k + 1) / n)
        loft(s, [[e + u2 * f + (o2 * math.cos(a) + side * math.sin(a)) * girth(t) * 0.78 for a in np.arange(8) * math.pi / 4] for f in (-1.6, 1.6)], DEEP)
        for _ in range(int(r.integers(1, 3)) if 0.06 < t < 0.94 else 0):
            a, long = r.uniform(-1.0, 1.0) + (math.pi if r.uniform() < 0.3 else 0) + (1.2 if r.uniform() < 0.5 else -1.2), r.uniform(5, 11)
            d = o2 * math.cos(a) + side * math.sin(a) + u2 * r.uniform(-0.5, 0.5)
            root = e + d * fat * 0.6
            pipe(s, [root, root + d * long * 0.6, root + d * long], [r.uniform(1.8, 2.8), r.uniform(1.2, 1.8), 0.2], (ICE, ICE2)[k % 2], 6)
    return s


def arch_snow():
    """One soft cap along the back of the arch, thick on the crown and thinning down both shoulders."""
    s, rings, n = Shape(), [], 34
    for k in range(n + 1):
        t = 0.2 + 0.6 * k / n
        c, u, o = along(t)
        up = max(0, o[1]) ** 0.8 * min(1, (0.3 + 0.5 * min(k, n - k)))
        fat = girth(t) * 1.13
        wide = fat * (0.62 + 0.12 * math.sin(k * 1.3)) * (0.5 + 0.5 * up)
        rings.append([c + o * (fat * f + up * h) + np.array((0, 0, wide * z)) for z, f, h in
                      ((-1.0, 0.72, -1), (-1.12, 0.84, 1.2), (-0.72, 1.0, 3.6), (0, 1.05, 5.0), (0.74, 1.0, 3.8), (1.12, 0.84, 1.4), (1.0, 0.72, -1), (0, 0.7, -2))])
    return loft(s, rings, lambda i, k: shade((SNOW_DEEP, SNOW_LOW, SNOW, SNOW, SNOW_LOW, SNOW_DEEP, SNOW_DEEP, SNOW_DEEP)[k], 1 - 0.01 * ((i * 3 + k) % 3)))


def icicles():
    s, r = Shape(), np.random.default_rng(11)
    for k in range(26):
        t = 0.29 + 0.42 * (k + r.uniform(0.1, 0.9)) / 26
        c, u, o = along(t)
        q, h, w = c - o * girth(t) * 0.62 + np.array((0, 0, r.uniform(-7, 7))), r.uniform(6, 19) * (0.6 + 0.4 * math.sin(math.pi * (t - 0.25) / 0.5)), r.uniform(0.9, 1.7)
        pipe(s, [q + (0, 2.5, 0), q - (0, h * 0.3, 0), q - (r.uniform(-0.3, 0.3), h * 0.7, 0), q - (0, h, 0)], [w, w * 0.8, w * 0.4, 0], (ICE, ICE2, 0xAFCBDC)[k % 3], 7)
    return s


def feet():
    """The ice grows out of split slate, stepped back in ledges, snow on every ledge."""
    s, r = Shape(), np.random.default_rng(18)
    for d in (-1, 1):
        foot = frame_point(0 if d > 0 else 1)
        for k in range(9):
            a, w, h = k * 0.7 + d, r.uniform(11, 16), r.uniform(13, 30)
            c = np.array((foot[0] + math.cos(a) * 15 + d * 5, 0, math.sin(a) * 16))
            b, wob = np.arange(9) * 2 * math.pi / 9 + r.uniform(0, 1), r.uniform(0.86, 1.12, 9)
            lean = np.array((d * 2.5, 0, 0)) * r.uniform(0.4, 1.2)
            cut = r.uniform(0.42, 0.62)
            rings = [[c + lean * f + (math.cos(q) * w * m * g, y + (h * 0.16 * math.sin(q * 2 + k * 1.7) + h * 0.07 * math.sin(q * 5 + k)) * (0.1 < f < 0.9) + 1.8 * math.sin(q + k) * (f > 0.9), math.sin(q) * w * m * g) for q, g in zip(b, wob)]
                     for y, m, f in ((-12, 1.04, 0), (h * cut - 1, 0.92, cut), (h * cut, 0.8, cut), (h - 1.5, 0.66, 0.95), (h, 0.56, 1))]
            tone = (STONE, STONE2, STONE3)[k % 3]
            loft(s, rings, lambda i, j, tone=tone: shade(tone, (0.94, 1.12, 1.0, 1.1)[i] * (0.95 + 0.05 * ((i + j) % 3))))
            if k % 3 != 1:
                m = sum(rings[4]) / 9
                loft(s, [[m + (p - m) * f + (0, y, 0) for p in rings[4]] for f, y in ((1.02, -0.9), (1.1, 0.5), (0.86, 1.8), (0.4, 2.5))], lambda i, j: (SNOW_DEEP, SNOW_LOW, SNOW)[i])
        for x, z, turned, k in ((26, -26, 200, 1.9), (34, 10, 95, 2.1), (8, 30, -10, 1.8), (-7, -28, 170, 1.6), (18, 30, 20, 1.5)):  # drifts run off into the ground
            s.add(mound(9, 6.2, 2.6, int(turned) + 40 * (d + 2), GROUND), (foot[0] + d * x, 0, z), turned * d, k)
    return s


def glass():
    """Leaded panes in four rings from the frame inwards. The two outer rings are whole, the inner ones broken away unevenly.
    Returns one Shape a tone, and the lead."""
    tones, lead, r = {k: Shape() for k in GLASS}, Shape(), np.random.default_rng(3)
    centre, n = np.array((6, 60, 0)), 32
    fade = (0.0, 0.17, 0.36, 0.55, 0.72)
    reach = [2.35 + 0.75 * math.sin(k * 0.62 + 0.6) + 0.35 * math.sin(k * 1.55) + 0.5 * abs(2 * k / n - 1) for k in range(n)]  # rings that still stand here

    def point(k, f):
        edge = frame_point(0.03 + 0.94 * k / n, -5)
        return edge + (centre - edge) * f
    for k in range(n):
        for j in range(4):
            held = min(1, reach[k] - j)
            if held < 0.35:
                break
            f0, f1 = fade[j], fade[j] + (fade[j + 1] - fade[j]) * held
            skew = 0.05 * (r.uniform(-1, 1) if held < 1 else 0)
            pane = [point(k, f0), point(k + 1, f0), point(k + 1, f1 + skew), point(k, f1 - skew)]
            mid, z = sum(pane) / 4, 0.12 * ((k + j) % 3)
            inner = [mid + (p - mid) * 0.955 for p in pane]
            tone = (("BLUE", "DEEP"), ("PALE", "BLUE"), ("VIOLET", "DEEP"), ("PALE", "VIOLET"))[j][(k + j // 2) % 2]
            tones[tone].hull([p + np.array((0, 0, z + d)) for p in inner for d in (-0.7, 0.7)] + [mid + np.array((0, 0, z + d)) for d in (-1.15, 1.15)], GLASS[tone])
            lead.beam(point(k, f0), point(k, f1 - skew), 1.5 - 0.2 * j, LEAD)
            if k == n - 1 or reach[k + 1] - j < held:
                lead.beam(point(k + 1, f0), point(k + 1, f1 + skew), 1.5 - 0.2 * j, LEAD)
            lead.beam(point(k, f0), point(k + 1, f0), 1.6 - 0.2 * j, shade(LEAD, 1.15))
    return tones, lead


def sill():
    """Worn steps through the window, with a seat where someone keeps watch."""
    s, r = Shape(), np.random.default_rng(5)
    for z, w, y, deep in ((-19, 44, 0.6, 5.4), (-14, 41, 1.9, 5.4), (-9.4, 38, 3.2, 5.4), (0, 36, 4.5, 14.4), (9.4, 38, 3.2, 5.4), (14, 41, 1.9, 5.4), (19, 44, 0.6, 5.4)):
        n = 5 if deep < 10 else 4
        cut = np.linspace(-w / 2, w / 2, n + 1)
        cut[1:-1] += r.uniform(-1.6, 1.6, n - 1)
        for row in range(1 if deep < 10 else 3):
            for a, b in zip(cut + (0 if row % 2 == 0 else 1.3) * np.array([0] + [1] * (n - 1) + [0]), (cut + (0 if row % 2 == 0 else 1.3) * np.array([0] + [1] * (n - 1) + [0]))[1:]):
                q = deep / (1 if deep < 10 else 3)
                mid, top = z + (0 if deep < 10 else (row - 1) * q), y + r.uniform(-0.09, 0.09)
                s.hull([(4 + x, h, mid + d * (q / 2 - e)) for x0, h, e in ((0.05, -4.5, 0.04), (0.05, top - 0.35, 0.04), (0.35, top, 0.32)) for x in (a + x0, b - x0) for d in (-1, 1)],
                       shade((ICE2, 0xB3C6D5, ICE)[int(r.integers(3))], r.uniform(0.93, 1.02)))
    s.box((-9, 6.0, 1), (3.4, 3.4, 8.6), STONE2, top=0.94).box((-9, 5.0, -2.6), (4, 1.6, 2), STONE3, yaw=12)
    for z, q in ((-2.6, 3.6), (1.1, 3.7), (4.8, 3.6)):
        s.box((-9, 8.1, z), (5.4 + 0.2 * (z > 0), 1, q), shade(STONE, 1.04 - 0.02 * z), top=0.96)
    n = 7  # fur over the bench, hanging unevenly
    loft(s, [[(-9 + x * (1 + 0.04 * (k % 2)), y - 0.25 * (k % 2) * (y < 8), -4.2 + k * 1.05) for x, y in ((-2.7, 8.6), (-3.0, 7.0), (-3.35, 7.0), (-3.0, 8.9), (0, 9.15), (3.0, 8.9), (3.35, 6.6), (3.0, 6.6), (2.7, 8.6))] for k in range(n)],
         lambda i, k: shade(FUR, (0.8, 0.7, 0.92, 1.08, 1.12, 0.96, 0.7, 0.8, 0.8)[k] * (0.95 + 0.07 * (i % 2))))
    s.cylinder((-9.2, 8.6, 4.4), 0.8, 1.5, 0x8E5B48, 10, 0.95).cylinder((-9.2, 8.6, 5.9), 0.4, 0.6, STONE2, 8, 0.25)  # someone's flask
    timber(s, (-14, 3, -6), (-14, 17.4, -6), 0.95, WOOD)
    timber(s, (-15, 16.4, -6), (-9.6, 16.6, -6), 0.75, WOOD)
    s.beam((-13.8, 13.4, -6), (-11.4, 16.3, -6), 0.5, shade(WOOD, 1.2))
    s.hull([(-12.4 + x * q, 16.8 + y, -6 + z * q) for y, q in ((0, 1), (0.35, 1.05), (0.7, 0.6)) for x in (-2.4, 2.4) for z in (-0.5, 0.5)], SNOW_LOW)
    for x, z, turned in ((-15, 15, 150), (22, -15, 20)):
        s.add(mound(5.5, 2.6, 0.55, 60 + turned, GROUND), (x, 1.75, z), turned)
    return s


def cairn(seed):
    """Slate cairn holding one whole pane of the blue glass up to the light, in an iron hoop. They lead in from the road.
    Returns the cairn and its pane."""
    s, r, pane_ = Shape(), np.random.default_rng(seed), Shape()
    for k, (y, n, out, q) in enumerate(((-0.6, 6, 3.4, 4.6), (1.2, 5, 2.5, 4.0), (2.8, 4, 1.7, 3.5), (4.2, 3, 1.0, 3.0), (5.4, 1, 0, 3.8))):
        for j in range(n):
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / n + r.uniform(-0.2, 0.2)
            s.rock((math.cos(a) * out, y, math.sin(a) * out * 0.85), (q * 1.1, 2.3, q * 0.9), shade((STONE, STONE2, STONE3)[(k + j + seed) % 3], r.uniform(0.92, 1.08)), seed * 100 + k * 10 + j, 16)
    s.rock((0.3, 6.3, -0.1), (4.4, 1.0, 3.6), SNOW_LOW, seed + 5, 20)
    for x, z in ((-3.9, 1.4), (3.6, -1.8)):
        s.rock((x, 0.35, z), (2.6, 1.0, 2.2), SNOW_LOW, seed + int(abs(x)), 18)
    rim = [(-2.1, 5.8), (2.1, 5.8), (2.9, 9.2), (2.3, 12.4), (0, 14.4), (-2.3, 12.4), (-2.9, 9.2)]
    mid = (0.3 * seed - 0.4, 9.6)
    for k in range(7):
        a, b = rim[k], rim[(k + 1) % 7]
        s.beam((*a, 0), (*b, 0), 0.62, LEAD, 6).beam((*a, 0), (*mid, 0), 0.34, shade(LEAD, 1.15))
        c = ((a[0] + b[0] + mid[0]) / 3, (a[1] + b[1] + mid[1]) / 3)
        pane_.hull([(c[0] + (p[0] - c[0]) * 0.96, c[1] + (p[1] - c[1]) * 0.96, z) for p in (a, b) for z in (-0.16, 0.16)] + [(c[0] + (mid[0] - c[0]) * 0.96, c[1] + (mid[1] - c[1]) * 0.96, z) for z in (-0.38, 0.38)],
                   shade(GLASS[("BLUE", "PALE")[seed % 2]], (1.0, 1.1, 0.92)[k % 3]))
    return s, pane_


def boulder(seed):
    """Slate outcrop in split ledges with snow lying on its back."""
    s, r = Shape(), np.random.default_rng(seed)
    for k, (x, z, w, h) in enumerate(((0, 0, 17, 21), (12, 4, 12, 12), (-11, 5, 13, 9), (3, 13, 8, 5))):
        b, wob = np.arange(10) * math.pi / 5 + r.uniform(0, 1), r.uniform(0.86, 1.12, 10)
        rings = [[np.array((x + 2 * f + math.cos(q) * w * m * g, y + h * (0.1 * math.sin(q + seed) if f > 0.8 else 0.09 * math.sin(q * 2 + f * 5 + k) * (f > 0.1)), z + math.sin(q) * w * 0.8 * m * g)) for q, g in zip(b, wob)]
                 for y, m, f in ((-10, 1.06, 0), (h * 0.35, 0.95, 0.2), (h * 0.38, 0.84, 0.2), (h * 0.8, 0.7, 0.7), (h * 0.83, 0.62, 0.7), (h, 0.5, 1))]
        tone = STONE if k % 2 else STONE2
        loft(s, rings, lambda i, j, tone=tone: shade(tone, (0.95, 1.14, 1.0, 1.14, 1.04)[i] * (0.95 + 0.05 * ((i + j) % 3))))
        m = sum(rings[5]) / 10
        loft(s, [[m + (p - m) * f + (0, y, 0) for p in rings[5]] for f, y in ((1.02, -0.9), (1.1, 0.5), (0.88, 1.9), (0.42, 2.7))], lambda i, j: (SNOW_DEEP, SNOW_LOW, SNOW)[i])
    for x, z, turned, k in ((-4, -14, 180, 1.5), (18, -4, 100, 1.2), (-22, 8, -80, 1.2)):
        s.add(mound(9, 5.6, 2.2, turned + 300, GROUND), (x, 0, z), turned, k)
    return s


def meshes(kit):
    kit.mesh("BW_ARCH", arch(), seat="free")
    kit.mesh("BW_ARCH_SNOW", arch_snow(), effect="Snow", emit=(10, 154, 0))
    kit.mesh("BW_ICICLES", icicles(), solid=False)
    kit.mesh("BW_FEET", feet(), seat="free")
    tones, lead = glass()
    for name, shape in tones.items():
        kit.mesh(f"BW_GLASS_{name}", shape, anim="Pulse", effect={"BLUE": "Glow", "PALE": "Motes"}.get(name), pivot=(6, 60, 0), emit=(6, 60, 0))
        kit.fit("BW_ARCH", f"BW_GLASS_{name}")
    kit.mesh("BW_GLASS_LEAD", lead)
    for part in ("BW_ARCH_SNOW", "BW_ICICLES", "BW_FEET", "BW_GLASS_LEAD"):
        kit.fit("BW_ARCH", part)
    kit.mesh("BW_SILL", sill(), seat="plot")
    cage, flame = lantern()
    kit.mesh("BW_LANTERN", cage, solid=False)
    kit.mesh("BW_LANTERN_GLOW", flame, solid=False, anim="Flicker", effect="Lamp", emit=(0, -2.4, 0))
    kit.fit("BW_LANTERN", "BW_LANTERN_GLOW")
    kit.fit("BW_SILL", "BW_LANTERN", (-10.2, 16.2, -6))
    for k, name in enumerate("AB"):
        stones, pane = cairn(k + 1)
        kit.mesh(f"BW_CAIRN_{name}", stones, seat="free")
        kit.mesh(f"BW_CAIRN_{name}_GLASS", pane, solid=False, anim="Pulse", effect="Glow", emit=(0, 9.6, 0))
        kit.fit(f"BW_CAIRN_{name}", f"BW_CAIRN_{name}_GLASS")
    kit.mesh("BW_BOULDER", boulder(4), seat="free")
    print("TRIANGLES", {k: m["triangles"] for k, m in kit.meshes.items()}, flush=True)


def main():
    kit = Set("landmark_blueglass_window")
    meshes(kit)
    _, floor, _ = kit.place("BW_ARCH", X, Z, FACING, scale=SIZE)
    kit.place("BW_SILL", X, Z, FACING, y=floor)
    side, off = turn((1, 0, 0), FACING), turn((0, 0, 1), FACING)
    for a, o, yaw, scale in ((102, 14, 0, 1.2), (-104, -16, 110, 1.1), (-82, 52, 200, 0.7), (88, -48, 60, 0.75)):
        kit.place("BW_BOULDER", X + side[0] * a + off[0] * o, Z + side[2] * a + off[2] * o, yaw, sink=1, scale=scale)
    # Cairns lead in from the road, in pairs, to the sill.
    for k, (x, z) in enumerate(((104, -4206), (132, -4222), (122, -4262), (156, -4274), (146, -4312), (188, -4318), (178, -4354), (222, -4350))):
        kit.place(f"BW_CAIRN_{'AB'[k % 2]}", x, z, 30 + k * 25, sink=0.4, scale=round(0.85 + 0.04 * k, 2))
    kit.view("far", (X + 1364, ground(X + 1364, Z + 570) + 9, Z + 570), (X, floor + 80, Z))
    kit.view("near", (X - 66, ground(X - 66, Z + 267) + 7, Z + 267), (X, floor + 70, Z))
    kit.view("side", (X + 96, ground(X + 96, Z + 128) + 7, Z + 128), (X, floor + 76, Z))
    kit.view("close", (X + 26, floor + 8, Z + 44), (X - 6, floor + 22, Z))
    kit.view("foot", (X + 60, ground(X + 60, Z + 70) + 7, Z + 70), (X + 48, floor + 18, Z - 20))
    kit.view("cairn", (128, ground(128, -4242) + 6, -4242), (122, ground(122, -4262) + 6, -4262))
    kit.view("uphill", (X - 60, ground(X - 60, Z - 130) + 8, Z - 130), (X, floor + 50, Z))
    kit.finish()


if __name__ == "__main__":
    main()
