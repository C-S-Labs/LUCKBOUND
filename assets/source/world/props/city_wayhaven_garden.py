"""A public garden in Wayhaven: the sample for the owner's bar of 2026-12-24, "go for this level of detail and pizzazz".

A hedge that was clipped into a bear has got bored and gone fishing. The watering can that tends it works on its own, and a stretch of garden wall is
still putting itself together. Unlike the rest of the city it has rounded shapes and Roblox's own surfaces (leaf, slate, wood, earth), so that both ways
can be compared in one place. Stands on level ground west of the plaza, in the wedge between two lanes, and faces it. The bear, the can and the wall are the town's own ideas.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import WARM
import city_wayhaven_streets as streets
import townhouse as th
import water
from city_wayhaven_outside import PLOTS
from prop_tools import Set, Shape, ground, turn
from sculpt_tools import ball, curve, leaf, mix, scatter, sculpt, sheet, stone, tube

AT, YAW = np.array(PLOTS["grove"][0], float), PLOTS["grove"][1]  # the front, +Z, looks at the plaza
LIGHT = 0x2C9FD6
HEDGE, HEDGE_DARK, HEDGE_TIP, MOSS = 0x4C8F35, 0x24552A, 0x86BE4C, 0x9CB25A
WOOD, WOOD_DARK, STONE, IRON, GOLD = 0x8A5A36, 0x5E3B26, 0x9C9AA6, 0x4B5A78, 0xD9A23C
POND = np.array([9.0, 15.0])
POND_R = 9.0
PATH = [(-34, 50), (-20, 51), (-8, 50), (0, 46), (-1, 37), (-8, 29), (-12, 18), (-7, 7), (4, 2), (16, 3), (24, 11), (25, 22), (15, 30), (4, 31), (-6, 29)]


LANES = [(np.array(a, float), np.array(b, float)) for a, b in streets.lanes()]


def calm(color, name=""):
    """The outer town's scheme, with the greens taken down to the grass of the country round it."""
    r, g, b = color >> 16, color >> 8 & 255, color & 255
    if g > r and g > b * 1.15:
        mean = (r + g + b) / 3
        return sum(int(max(0, min(255, (mean + (v - mean) * 0.74) * 0.84))) << s for v, s in ((r, 16), (g, 8), (b, 0)))
    return th.outer(color, name)


def wobble(x, z, seed=0.0):
    """A gentle uneven number round 0, to break straight edges."""
    return math.sin(x * 0.31 + seed) * 0.6 + math.sin(z * 0.27 - seed * 2) * 0.6 + math.sin((x + z) * 0.11 + seed) * 0.8


def spot(x, z):
    """A point of the garden as a place in the world, with the ground there."""
    w = turn((x, 0, z), YAW)
    return AT[0] + w[0], AT[1] + w[2], ground(AT[0] + w[0], AT[1] + w[2])


def leafy(point, normal, dark=HEDGE_DARK, base=HEDGE, tip=HEDGE_TIP):
    """Light where the sun reaches, dark in the folds, uneven everywhere."""
    x, y, z = point
    n = 0.5 + 0.5 * math.sin(x * 1.7 + math.sin(z * 1.3) * 1.5) * math.sin(y * 1.9 + z * 0.7)
    t = normal[1] * 0.5 + 0.5
    return mix(mix(dark, base, 0.25 + t * 0.95 + n * 0.2), tip, max(0, t - 0.6) * 1.1 * n)


def tufts(shape, body, count, seed, size=0.8, keep=lambda p, n: True):
    """Loose leaves standing off a clipped body, so its outline is never a clean line."""
    r = np.random.default_rng(seed)
    for p, n in scatter(body, count, seed, keep):
        leaf(shape, p, n, size * r.uniform(0.7, 1.35), mix(HEDGE, HEDGE_TIP, r.uniform(0.0, 0.9)), r)


def bear(kit):
    lumps = [ball((0, 7.6, 0), (7.2, 7.9, 6.2)), ball((0, 6.8, 2.6), (5.7, 6.0, 4.7)), ball((0, 13.2, 0.2), (5.7, 4.6, 4.7)),
             ball((0, 18.7, 1.6), (4.9, 4.3, 4.3)), ball((0, 17.3, 5.0), (2.3, 1.8, 2.5)), ball((-2.6, 17.3, 3.4), (2.0, 1.8, 1.9)), ball((2.6, 17.3, 3.4), (2.0, 1.8, 1.9)),
             ball((-1.9, 20.7, 4.2), (1.5, 0.7, 1.0), roll=14), ball((1.9, 20.7, 4.2), (1.5, 0.7, 1.0), roll=-14), ball((0, 6, -6.2), (1.9, 1.9, 1.7))]
    for side in (-1, 1):
        lumps += [tube(curve([(side * 3.2, 21.0, 1.0), (side * 3.9, 22.6, 0.9), (side * 4.3, 23.8, 0.9)], 3), [1.6, 1.8, 1.9, 1.95, 1.8, 1.5, 1.0], flat=0.62),
                  tube(curve([(side * 4.0, 3.6, 1.5), (side * 6.4, 4.4, 6.0), (side * 6.6, 2.9, 10.0)], 5), np.linspace(3.5, 2.5, 11), sides=16),
                  ball((side * 6.7, 3.4, 11.3), (2.5, 3.2, 1.6), yaw=side * 8)]
    lumps.append(tube(curve([(-4.8, 14.6, 0.8), (-7.4, 11.0, 3.4), (-5.6, 8.6, 7.6)], 5), np.linspace(2.5, 1.9, 11), sides=16))
    lumps.append(tube(curve([(4.8, 14.6, 0.8), (7.8, 11.6, 4.4), (4.9, 10.6, 9.2)], 5), np.linspace(2.5, 1.9, 11), sides=16))
    lumps += [ball((-5.3, 8.5, 8.0), (2.2, 1.8, 2.0)), ball((4.6, 10.7, 9.6), (2.1, 1.9, 2.0))]

    def color(p, n):
        x, y, z = p
        belly = max(0, 1 - ((x / 4.6) ** 2 + ((y - 7.6) / 4.6) ** 2)) if n[2] > 0.3 and z > 4.5 else 0
        snout = 0.55 if z > 5.4 and 15.6 < y < 19.4 else 0
        ear = 0.7 if y > 21.8 and n[2] > 0.6 and abs(abs(x) - 4.05) < 1.0 else 0
        return mix(leafy(p, n), MOSS, max(min(belly * 1.6, 0.75), snout, ear))
    body = sculpt(lumps, color, grain=0.42, soften=7, triangles=9600, bumps=0.16)
    kit.mesh("WG_BEAR", body, surface="LeafyGrass", smooth=70, seat="free")
    pads = Shape()  # moss under its feet: one broad pad, three toes
    for side in (-1, 1):
        for d, h, w, tall in ((0, 2.5, 1.35, 1.2), (-1.35, 4.35, 0.5, 0.55), (0, 4.95, 0.55, 0.6), (1.35, 4.35, 0.5, 0.55)):
            deep = 11.3 + 1.6 * math.sqrt(max(0.05, 1 - (d / 2.5) ** 2 - ((h - 3.4) / 3.2) ** 2))
            pads.add(ball((side * 6.7 + d, h, deep - 0.1), (w, tall, 0.38), sides=18))
    pads.colors = [0xB9C26A] * len(pads.faces)
    kit.mesh("WG_BEAR_PADS", pads, solid=False, surface="LeafyGrass", smooth=70)
    loose = Shape()
    tufts(loose, body, 640, 3, 0.72, lambda p, n: not (p[1] > 16 and p[2] > 4.4) and p[1] > 1.2)
    kit.mesh("WG_BEAR_LEAVES", loose, solid=False, surface="LeafyGrass")
    face = Shape()
    for side in (-1, 1):
        face.add(ball((side * 1.95, 19.15, 5.35), (0.62, 0.78, 0.5), sides=14))
    face.add(ball((0, 18.2, 7.35), (0.95, 0.68, 0.6), sides=14))
    face.colors = [0x17171F] * len(face.faces)
    for side in (-1, 1):
        n = len(face.faces)
        face.add(ball((side * 1.95 + 0.2, 19.45, 5.78), (0.2, 0.22, 0.14), sides=8))
        face.colors[n:] = [0xF4F6FF] * (len(face.faces) - n)
    kit.mesh("WG_BEAR_FACE", face, solid=False, smooth=70)
    # A crown of flowers where the water lands on its head.
    crown = Shape()
    r = np.random.default_rng(8)
    for k in range(26):
        a, far = k * 2.4, 0.75 * math.sqrt(k)
        blossom(crown, (math.cos(a) * far * 0.95, 22.85 - far * far * 0.075, 1.2 + math.sin(a) * far * 0.85), r.uniform(0.62, 0.95), (0xF2F0FF, 0xE86FA6, 0xF2C14E, 0x9C7BE0)[r.integers(4)], r)
    kit.mesh("WG_CROWN", crown, solid=False, smooth=40)
    # The rod: a bent branch, a grip of cord, a reel, and a line of light.
    rod = tube(curve([(3.7, 9.6, 7.4), (6.0, 12.6, 12.6), (8.8, 17.6, 18.0), (10.8, 19.8, 23.4), (11.6, 19.6, 26.2)], 6), np.linspace(0.46, 0.13, 25), WOOD, 10)
    rod.add(tube([(4.7, 10.8, 9.4), (5.5, 12.0, 11.3)], 0.62, 0xB79A68, 10)).add(tube([(4.6, 12.3, 11.6), (6.9, 11.9, 11.7)], [0.75, 0.75], GOLD, 14))
    kit.mesh("WG_ROD", rod, solid=False, surface="Wood", smooth=50)
    kit.mesh("WG_LINE_GLOW", tube(curve([(11.6, 19.6, 26.2), (11.7, 12.0, 26.4), (11.5, 6.4, 26.0)], 5), 0.07, LIGHT, 5), solid=False)
    for name in ("WG_BEAR_PADS", "WG_BEAR_LEAVES", "WG_BEAR_FACE", "WG_CROWN", "WG_ROD", "WG_LINE_GLOW"):
        kit.fit("WG_BEAR", name)


def blossom(shape, at, size, color, r):
    """Five broad petals round a gold eye."""
    lean, spin, at = r.uniform(-0.35, 0.35, 2), r.uniform(0, 6.28), np.array(at)
    for k in range(5):
        a = spin + k * 1.2566
        def out(d, turned, up):
            x, z = math.cos(a + turned) * d, math.sin(a + turned) * d
            return at + np.array([x, up + x * lean[0] + z * lean[1], z]) * size
        pts = [out(0.08, 0, 0.1), out(0.75, 0.42, 0.28), out(1.0, 0, 0.12), out(0.75, -0.42, 0.28)]
        shape.poly(pts, [(0, 1, 2, 3), (3, 2, 1, 0)], mix(color, 0xFFFFFF, r.uniform(0, 0.25)))
    shape.add(ball(at + (0, 0.2 * size, 0), (0.24 * size,) * 3, sides=8))
    shape.colors[-32:] = [GOLD] * 32


def can(kit):
    """The watering can: dented iron, brass bands, a long neck. Tilted as if a hand held it."""
    body = Shape()
    rows = [(0, 3.5), (0.35, 3.85), (0.8, 3.75), (3.6, 3.95), (6.0, 3.7), (6.5, 3.95), (6.9, 3.6), (6.9, 3.2), (1.0, 3.0)]
    sides, r = 28, np.random.default_rng(4)
    pts = [(math.cos(k * 2 * math.pi / sides) * q * (1 + 0.012 * math.sin(k * 3 + y)), y, math.sin(k * 2 * math.pi / sides) * q) for y, q in rows for k in range(sides)]
    faces, tones = [], []
    for j in range(len(rows) - 1):
        for k in range(sides):
            faces.append((j * sides + (k + 1) % sides, j * sides + k, (j + 1) * sides + k, (j + 1) * sides + (k + 1) % sides))
            tones.append(GOLD if j in (0, 1, 4, 5, 6) else mix(IRON, 0x7F93B8, 0.35 * (0.5 + 0.5 * math.sin(k * 0.9))) if j < 6 else 0x2B3550)
    faces += [tuple(range(sides)), tuple(reversed(range((len(rows) - 1) * sides, len(rows) * sides)))]
    body.poly(pts, faces, [*tones, IRON, 0x2B3550])
    body.add(tube(curve([(3.2, 1.6, 0), (6.4, 3.0, 0), (8.6, 6.2, 0), (10.6, 8.6, 0)], 6), np.linspace(1.15, 0.6, 19), IRON, 14))
    body.add(tube([(10.3, 8.25, 0), (11.1, 9.15, 0), (11.35, 9.4, 0)], [0.75, 1.75, 1.8], GOLD, 18))
    body.add(tube(curve([(-3.4, 1.4, 0), (-7.0, 3.0, 0), (-6.6, 7.6, 0), (-2.0, 9.6, 0), (2.6, 9.0, 0), (3.5, 6.6, 0)], 6), 0.42, WOOD, 10))
    for x, y in ((-3.6, 1.5), (3.5, 6.4)):
        body.add(tube([(x - 0.3, y - 0.6, 0), (x + 0.3, y + 0.6, 0)], 0.75, GOLD, 10))
    tilt = [tuple(p) for p in Shape._set(body.verts, (0, 0, 0), roll=-46)]
    body.verts = tilt
    kit.mesh("WG_CAN", body, solid=False, surface="Metal", smooth=45, seat="free")
    rose = np.array(Shape._set([(11.4, 9.45, 0)], (0, 0, 0), roll=-46)[0])
    down = Shape()
    for k in range(6):  # it falls in a fan of thin strands
        side = (k - 2.5) / 2.5
        water.fall(kit, "WG_DROPS", rose + (0.1, 0.1 - 0.5 * (k % 2), side * 0.9), yaw=90 - side * 28, out=1.7 + 1.1 * (k % 2), drop=8.4, wide=0.42, piece="ROPE", land=0, phase=k * 0.37 % 1)
    water.splash(kit, "WG_DROPS", rose + (1.3, -8.3, 0), 1.3, 20, foam=False)
    water.mesh(kit, "WG_DROPS", smooth=70)
    for name, turns, size, seat in (("WG_CURL_A_GLOW", 2.4, 2.1, -2), ("WG_CURL_B_GLOW", 1.7, 5.4, 2)):  # the hand that is not there
        line = [(math.cos(t) * size, (t / 6.28 - turns / 2) * 1.2, math.sin(t) * size) for t in np.linspace(0, 6.28 * turns, int(26 * turns))]
        down = tube(line, 0.02 + 0.13 * np.sin(np.linspace(0, math.pi, len(line))), LIGHT, 6)
        kit.mesh(name, down, solid=False)
        at = Shape._set([(-1.0, 9.4, 0) if seat < 0 else (0, 3.4, 0)], (0, 0, 0), roll=-46)[0]
        kit.fit("WG_CAN", name, tuple(at))
    kit.fit("WG_CAN", "WG_DROPS")
    return rose


def pond(kit):
    """A ring of worn stones, still water, lily pads, and the fish that got away."""
    level = max(spot(POND[0] + math.cos(a) * POND_R, POND[1] + math.sin(a) * POND_R)[2] for a in np.arange(0, 6.28, 0.3)) + 1.1
    x, z, _ = spot(*POND)
    r, rim = np.random.default_rng(5), Shape()
    a = 0.0
    while a < 6.1:
        size = r.uniform(2.0, 3.4)
        b = a + size / 2 / POND_R
        gx, gz = math.cos(b) * (POND_R + r.uniform(-0.2, 0.3)), math.sin(b) * (POND_R + r.uniform(-0.2, 0.3))
        low = spot(POND[0] + gx, POND[1] + gz)[2] - level - 1.2
        stone(rim, (gx, low, gz), (2.3 * r.uniform(0.9, 1.15), 0.55 + r.uniform(0, 0.55) - low, size), mix(STONE, 0x8C86A8, r.uniform(0, 0.5)), r, 10, yaw=-math.degrees(b))
        a = b + size / 2 / POND_R + 0.012
    for k in range(5):
        b = r.uniform(0, 6.28)
        gx, gz = math.cos(b) * POND_R * 1.27, math.sin(b) * POND_R * 1.27
        low = spot(POND[0] + gx, POND[1] + gz)[2] - level - 0.4
        stone(rim, (gx, low, gz), (r.uniform(1.4, 2.4), r.uniform(1.0, 1.7), r.uniform(1.3, 2.2)), STONE, r, 9, yaw=r.uniform(0, 90))
    kit.mesh("WG_RIM", rim, surface="Slate", smooth=50)
    n = 40
    rings = [(0, 0.0), (0.45, 0.05), (0.8, 0.0), (1.0, 0.0)]
    pts = [(0, 0, 0)] + [(math.cos(k * 2 * math.pi / n) * (POND_R - 0.5) * q, h * math.sin(k * 0.94), math.sin(k * 2 * math.pi / n) * (POND_R - 0.5) * q) for q, h in rings[1:] for k in range(n)]
    faces = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)] + [(1 + j * n + k, 1 + j * n + (k + 1) % n, 1 + (j + 1) * n + (k + 1) % n, 1 + (j + 1) * n + k) for j in range(2) for k in range(n)]
    water.glints(kit, "WG_WATER", (0, 0.1, 0), POND_R * 0.8)
    water.mesh(kit, "WG_WATER", Shape().poly(pts, faces, [0x4FA9CB] * n + [0x4199C0] * n + [0x3689B0] * n), smooth=80, clear=0.12, effect="Water")
    bed = Shape()
    pts = [(0, -1.1, 0)] + [(math.cos(k * 2 * math.pi / 20) * POND_R, -0.75, math.sin(k * 2 * math.pi / 20) * POND_R) for k in range(20)]
    bed.poly(pts, [(0, 1 + (k + 1) % 20, 1 + k) for k in range(20)], 0x2C5B62)
    kit.mesh("WG_BED", bed, surface="Mud", smooth=80)
    lily = Shape()
    for k, (px, pz, size) in enumerate(((-4.6, 3.4, 1.7), (-2.6, 5.0, 1.2), (-5.6, 0.6, 1.1), (4.8, -4.0, 1.6), (3.0, -5.6, 1.0))):
        rim_ = [(px + math.cos(t) * size, 0.16 + 0.12 * math.sin(t * 3), pz + math.sin(t) * size) for t in np.linspace(0.35 + k, 6.0 + k, 16)]
        lily.poly([(px, 0.1, pz), *rim_], [(0, i + 2, i + 1) for i in range(15)], [mix(0x3F8A4C, 0x86BE4C, 0.3 + 0.4 * (i % 2)) for i in range(15)])
        if k in (0, 3):
            for layer, up in ((1.0, 0.22), (0.66, 0.5)):
                blossom(lily, (px, up, pz), size * 0.62 * layer, 0xF6C9E0, r)
    water.afloat(kit, "WG_LILIES")
    kit.mesh("WG_LILIES", lily, solid=False, smooth=60)
    water.carried(kit, "WG_LILIES")
    # Upright fins are bars squashed the other way (flat above 1), so they are thin from the front and broad from the side.
    fish = [ball((0, 0, 0), (0.95, 1.4, 2.5)), ball((0, 0.05, 1.6), (0.78, 1.0, 1.3)), tube([(0, 0, -1.6), (0, 0, -3.2)], [0.62, 0.36]),
            tube(curve([(0, 0.1, -2.9), (0, 1.0, -4.0), (0, 2.3, -5.2)], 4), np.linspace(0.17, 0.2, 9), flat=3.6), tube(curve([(0, -0.1, -2.9), (0, -1.0, -4.0), (0, -2.2, -5.0)], 4), np.linspace(0.17, 0.2, 9), flat=3.6),
            tube(curve([(0, 1.2, 1.2), (0, 1.9, 0.0), (0, 1.5, -1.6)], 4), [0.14, 0.17, 0.19, 0.2, 0.2, 0.19, 0.18, 0.16, 0.14], flat=4.2), tube([(0, -1.0, -0.6), (0, -1.7, -1.5)], 0.17, flat=3.0),
            tube([(0.8, -0.3, 0.9), (2.1, -0.9, -0.3)], [0.4, 0.62], flat=0.28), tube([(-0.8, -0.3, 0.9), (-2.1, -0.9, -0.3)], [0.4, 0.62], flat=0.28),
            tube([(0, -0.15, 2.7), (0, -0.15, 3.05)], [0.42, 0.36], sides=14)]

    def scales(p, n):
        fin = p[2] < -3.3 or abs(p[1]) > 1.5 or abs(p[0]) > 1.05
        return mix(0xF08A3A, 0xFFD9A0, 0.55 + 0.35 * math.sin(p[2] * 5)) if fin else mix(0xE9662A, 0xFFE9C8, min(max((-p[1] - 0.1) * 1.6, 0), 1))
    got = sculpt(fish, scales, 0.15, 3, 5200)
    for side in (-1, 1):
        n0 = len(got.faces)
        got.add(ball((side * 0.66, 0.35, 2.15), (0.18, 0.3, 0.3), sides=8))
        got.colors[n0:] = [0x17171F] * (len(got.faces) - n0)
    got.verts = [tuple(p) for p in Shape._set(got.verts, (0, 0, 0), pitch=-52)]
    kit.mesh("WG_FISH", got, solid=False, smooth=60, seat="free")
    splash = Shape()
    for k in range(18):
        t = k * 2.4
        splash.add(ball((math.cos(t) * (0.9 + 0.07 * k), 0.5 + 0.17 * (k * 7 % 13), math.sin(t) * (0.9 + 0.07 * k)), (0.13, 0.24, 0.13), sides=8))
    splash.add(tube([(math.cos(t) * 1.7, 0.12, math.sin(t) * 1.7) for t in np.linspace(0, 6.2, 24)], 0.12, 0, 6)).add(tube([(math.cos(t) * 2.7, 0.08, math.sin(t) * 2.7) for t in np.linspace(0, 6.2, 30)], 0.08, 0, 6))
    splash.colors = [0xBFEFFF] * len(splash.faces)
    water.splash(kit, "WG_SPLASH", (0, 0.05, 0), 0.85, 24)
    water.rings(kit, "WG_SPLASH", (0, 0.05, 0), 1.2, 2.5, 2, 2.2)
    water.mesh(kit, "WG_SPLASH", splash, smooth=70)
    for name in ("WG_WATER", "WG_BED", "WG_LILIES"):
        kit.fit("WG_RIM", name)
    kit.place("WG_RIM", x, z, YAW, y=level)
    fx, fz, _ = spot(5.9, 21.2)  # under the end of the line
    kit.place("WG_FISH", fx, fz, YAW + 60, y=level + 4.6)
    kit.place("WG_SPLASH", fx, fz, YAW, y=level)
    kit.free("WG_WATER", "WG_BED", "WG_LILIES", "WG_SPLASH")


def hedge(kit, name, points, high, thick, seed, extra=()):
    """A clipped hedge along points of the garden, standing on the land there, with small beasts and balls grown out of its top."""
    r, line = np.random.default_rng(seed), curve(points, 7)
    x, z, base = spot(*points[len(points) // 2])
    middle = np.array([*points[len(points) // 2]])
    lumps, foot = [], [spot(*q)[2] - base for q in line]
    for up, wide in ((0.12, 1.12), (0.42, 1.08), (0.72, 1.0)):
        lumps.append(tube([(q[0] - middle[0], h + high * up + 0.18 * wobble(*q), q[1] - middle[1]) for q, h in zip(line, foot)], [thick * wide * (1 + 0.05 * r.uniform(-1, 1)) for _ in line], sides=12, flat=0.95))
    for kind, along in extra:
        k = int(along * (len(line) - 1))
        ox, oy, oz = line[k][0] - middle[0], foot[k] + high * 0.72 + thick * 0.8, line[k][1] - middle[1]
        def put(p, radii, **more):
            lumps.append(ball((ox + p[0], oy + p[1], oz + p[2]), radii, **more))
        if kind == "ball":
            lumps.append(tube([(ox, oy - 0.8, oz), (ox, oy + 0.7, oz)], [1.1, 0.7]))
            put((0, 1.9, 0), (1.55, 1.55, 1.55))
        elif kind == "hare":  # ears up, watching the fish
            put((0, 1.1, 0), (1.5, 1.6, 1.9)), put((0, 3.3, 1.0), (1.1, 1.05, 1.25))
            for side in (-1, 1):
                lumps.append(tube(curve([(ox + side * 0.5, oy + 4.0, oz + 0.7), (ox + side * 0.8, oy + 5.4, oz + 0.3), (ox + side * (1.7 if side > 0 else 0.9), oy + (6.2 if side > 0 else 7.0), oz + 0.2)], 4), [0.35, 0.5, 0.58, 0.6, 0.6, 0.56, 0.5, 0.4, 0.25], flat=0.55))
        else:  # a cone cut in a spiral
            for t in np.linspace(0, 1, 60):
                a, w = t * 6.28 * 3.4, 2.1 * (1 - t) + 0.25
                put((math.cos(a) * w * 0.55, t * 7.6, math.sin(a) * w * 0.55), (0.85 * (1 - t * 0.55),) * 3, sides=10)
            lumps.append(tube([(ox, oy - 1, oz), (ox, oy + 7.8, oz)], [1.5, 0.2]))
    body = sculpt(lumps, leafy, 0.42, 5, 8200, 0.18)
    kit.mesh(name, body, surface="LeafyGrass", smooth=70, seat="free")
    loose = Shape()
    tufts(loose, body, 520, seed, 0.62, lambda p, n: n[1] > -0.2)
    kit.mesh(f"{name}_LEAVES", loose, solid=False, surface="LeafyGrass")
    kit.fit(name, f"{name}_LEAVES")
    kit.place(name, x, z, YAW, y=base)


def gateway(kit):
    """Two paws of hedge reach over the way in and touch."""
    mid = (0.5, 42.0)
    x, z, base = spot(*mid)
    lumps = []
    for side in (-1, 1):
        foot = spot(mid[0] + side * 9, mid[1])[2] - base
        lumps += [tube(curve([(side * 9, foot - 1.5, 0), (side * 9.4, foot + 6, 0), (side * 8.2, 13, 0), (side * 4.6, 17.2, 0), (side * 1.9, 17.4, 0)], 5), np.concatenate([np.linspace(2.7, 2.0, 12), np.linspace(2.0, 1.7, 9)]), sides=16),
                  ball((side * 2.0, 17.0, 0), (2.1, 2.3, 2.3))] + [ball((side * 0.75, 16.0, d), (0.95, 1.0, 0.8), sides=14) for d in (-1.5, 0, 1.5)]
        lumps.append(ball((side * 9, foot + 0.6, 0), (3.6, 2.2, 3.4)))
    for side, k in ((-1, "L"), (1, "R")):  # two bodies: the way between them stays open
        mine = [q for q in lumps if np.mean([v[0] for v in q.verts]) * side > 0]
        body = sculpt(mine, leafy, 0.42, 6, 6000, 0.16, 5)
        kit.mesh(f"WG_PAW_{k}", body, surface="LeafyGrass", smooth=70, seat="free")
        loose = Shape()
        tufts(loose, body, 340, 20 + side, 0.68)
        kit.mesh(f"WG_PAW_{k}_LEAVES", loose, solid=False, surface="LeafyGrass")
        kit.fit(f"WG_PAW_{k}", f"WG_PAW_{k}_LEAVES")
        kit.place(f"WG_PAW_{k}", x, z, YAW, y=base)
    lamp = tube([(0, 14.6, 0), (0, 13.6, 0)], 0.09, GOLD, 8)
    lamp.add(tube([(0, 13.7, 0), (0, 13.2, 0), (0, 12.9, 0)], [0.2, 0.9, 1.0], GOLD, 10)).add(tube([(0, 11.0, 0), (0, 10.7, 0), (0, 10.3, 0)], [0.95, 0.8, 0.15], GOLD, 10))
    for k in range(5):
        a = k * 1.2566
        lamp.add(tube([(math.cos(a) * 0.86, 13.0, math.sin(a) * 0.86), (math.cos(a) * 0.82, 10.9, math.sin(a) * 0.82)], 0.1, GOLD, 6))
    kit.mesh("WG_LAMP", lamp, solid=False, surface="Metal", smooth=40, seat="free")
    kit.mesh("WG_LAMP_FIRE_GLOW", ball((0, 11.9, 0), (0.55, 0.75, 0.55), sides=12), solid=False, effect="Lamp")
    kit.meshes["WG_LAMP_FIRE_GLOW"]["object"].data.color_attributes["Col"].data.foreach_set("color_srgb", [c for _ in range(sum(len(p.vertices) for p in kit.meshes["WG_LAMP_FIRE_GLOW"]["object"].data.polygons)) for c in ((WARM >> 16) / 255, (WARM >> 8 & 255) / 255, (WARM & 255) / 255, 1.0)])
    kit.fit("WG_LAMP", "WG_LAMP_FIRE_GLOW")
    kit.place("WG_LAMP", x, z, YAW, y=base)


def wall(kit):
    """An old garden wall that is building itself: laid blocks on the left, the last ones still on their way."""
    r, spots = np.random.default_rng(12), []
    x0, z0, base = spot(-29, 4)
    laid, flying = Shape(), Shape()
    for row in range(5):
        along = -13.0 + (row % 2) * 1.4
        while along < 13:
            wide = r.uniform(2.6, 4.2)
            top = 5.2 - 0.36 * max(0, along + 1)  # how many courses are finished at this place
            low = spot(-29, 4 - along)[2] - base - 0.9
            size, tone = (1.9 * r.uniform(0.94, 1.06), 1.52, wide * 0.97), mix(STONE, (0x8C86A8, 0xB8AE98, 0x7C8A84)[r.integers(3)], r.uniform(0.1, 0.6))
            y = low + row * 1.5
            if row < top:
                stone(laid, (0, y, -along - wide / 2), size, tone, r, 12, bulge=0.42)
            elif row < top + 1.7 and along < 11:
                spots.append((r.uniform(-1.6, 1.6), y + r.uniform(1.6, 5.0) + 0.16 * along, -along - wide / 2 - r.uniform(0, 2)))
                stone(flying, spots[-1], size, tone, r, 12, yaw=r.uniform(-28, 28), bulge=0.42)
            along += wide
    for k in range(9):
        a = r.uniform(-12, 12)
        stone(laid, (1.6 + r.uniform(0, 1.6), spot(-29 + 2.2, 4 + a)[2] - base - 0.3, a), (r.uniform(0.8, 1.7), r.uniform(0.6, 1.0), r.uniform(0.8, 1.6)), STONE, r, 8, yaw=r.uniform(0, 90))
    kit.mesh("WG_WALL", laid, surface="Slate", smooth=45, seat="free")
    kit.mesh("WG_BLOCKS", flying, solid=False, surface="Slate", smooth=45, seat="free")
    lines = Shape()
    spots.sort(key=lambda p: p[2])
    for shift in (0.0, 1.1):
        path = curve([(p[0] + math.sin(i * 2.1 + shift) * 1.8, p[1] + 0.8 + math.cos(i * 1.7 + shift), p[2]) for i, p in enumerate(spots)], 7)
        lines.add(tube(path, 0.02 + 0.11 * np.sin(np.linspace(0, math.pi, len(path))), LIGHT, 6))
    kit.mesh("WG_THREAD_GLOW", lines, solid=False, anim="Pulse")
    kit.fit("WG_WALL", "WG_BLOCKS")
    kit.fit("WG_WALL", "WG_THREAD_GLOW")
    kit.place("WG_WALL", x0, z0, YAW, y=base)


def tree(kit):
    """A leaning old tree: twisted trunk, roots that grip the lawn, heaped crown with loose leaves."""
    x, z, base = spot(27, -20)
    r = np.random.default_rng(31)
    trunk = [tube(curve([(0, -2, 0), (0.6, 5, 0.4), (-0.8, 10.5, 0.2), (0.6, 15.5, -0.8)], 6), np.linspace(2.0, 1.05, 19), sides=14)]
    for a in np.arange(0, 6.2, 1.05):
        trunk.append(tube(curve([(math.cos(a) * 0.8, 2.6, math.sin(a) * 0.8), (math.cos(a) * 2.3, 0.6, math.sin(a) * 2.3), (math.cos(a + 0.3) * 4.4, -0.7, math.sin(a + 0.3) * 4.4)], 4), np.linspace(1.0, 0.35, 9), sides=9))
    tips = [(-6.6, 16.8, 1.8), (6.4, 18.0, 1.0), (1.4, 18.6, -6.4), (-1.6, 21.6, 1.0), (2.4, 17.0, 6.0)]
    for t in tips:
        trunk.append(tube(curve([(-0.5, 10.5, 0), (t[0] * 0.5, 14.0, t[2] * 0.5), t], 4), np.linspace(0.95, 0.4, 9), sides=9))
    bark = sculpt(trunk, lambda p, n: mix(WOOD_DARK, 0xA07A52, 0.45 + 0.35 * math.sin(math.atan2(p[2], p[0]) * 7 + p[1] * 0.5) + 0.2 * n[1]), 0.3, 3, 5200, 0.12)
    kit.mesh("WG_TREE", bark, surface="Wood", smooth=60, seat="free")
    heaps = [ball((t[0] + r.uniform(-1.6, 1.6), t[1] + r.uniform(-0.6, 2.2), t[2] + r.uniform(-1.6, 1.6)), (r.uniform(2.6, 4.0), r.uniform(1.9, 2.7), r.uniform(2.6, 4.0)), sides=16) for t in tips for _ in range(4)]
    crown = sculpt(heaps, lambda p, n: leafy(p, n, 0x2A6130, 0x57A03A, 0xA9D457), 0.55, 3, 6200, 0.5, 3)
    kit.mesh("WG_TREE_CROWN", crown, solid=False, surface="LeafyGrass", smooth=60, anim="Foliage")
    loose = Shape()
    rr = np.random.default_rng(32)
    for p, n in scatter(crown, 1150, 33):
        leaf(loose, p, n, rr.uniform(0.9, 1.7), mix(0x3F8A34, 0xA9D457, rr.uniform(0, 1) * (0.5 + 0.5 * n[1])), rr)
    kit.mesh("WG_TREE_LEAVES", loose, solid=False, anim="Foliage")
    kit.fit("WG_TREE", "WG_TREE_CROWN")
    kit.fit("WG_TREE", "WG_TREE_LEAVES")
    kit.place("WG_TREE", x, z, YAW, y=base)


def bench(kit):
    """A slab of oak on two stones, with a cushion and somebody's lunch."""
    s, soft, r = Shape(), Shape(), np.random.default_rng(6)
    for k in range(3):
        s.add(tube(curve([(-4.3, 2.25 + 0.05 * k, -0.85 + 0.85 * k), (0, 2.1, -0.85 + 0.85 * k), (4.3, 2.3, -0.8 + 0.85 * k)], 5), 0.44, mix(WOOD, 0xB98A58, 0.3 * k), 8, 0.55))
    for y in (3.7, 4.7):
        s.add(tube(curve([(-4.2, y, -1.75), (0, y + 0.25, -1.95), (4.2, y, -1.75)], 5), 0.4, WOOD, 8, 0.5))
    for x in (-3.5, 3.5):
        s.add(tube(curve([(x, -1.5, 0.9), (x, 1.0, 0.8), (x, 1.9, 0.6)], 3), [0.55, 0.45, 0.42, 0.42, 0.42, 0.42, 0.4], WOOD_DARK, 8)).add(tube(curve([(x, -1.5, -1.2), (x, 2.0, -1.3), (x, 5.2, -1.95)], 4), 0.42, WOOD_DARK, 8))
    kit.mesh("WG_BENCH", s, surface="Wood", smooth=50)
    for x, tone in ((-2.4, 0xB4436C), (2.2, 0x3E5AA8)):
        soft.add(sculpt([ball((x, 3.55, -1.1), (1.15, 1.0, 0.5), pitch=-14), Shape().box((x, 3.55, -1.1), (1.9, 1.7, 0.45), 0, pitch=-14)], lambda p, n, tone=tone: tone if abs(math.sin(p[1] * 4)) > 0.25 else mix(tone, 0xFFFFFF, 0.55), 0.14, 5, 900))
    kit.mesh("WG_CUSHIONS", soft, solid=False, surface="Fabric", smooth=70)
    kit.fit("WG_BENCH", "WG_CUSHIONS")
    lunch = Shape().add(sculpt([Shape().box((0, 3.0, 0), (1.5, 0.8, 1.0), 0)], lambda p, n: 0xC89A5A if int((p[0] + 9) * 5) % 2 == int((p[1] + 9) * 5) % 2 else 0xA87A42, 0.12, 2, 700))
    lunch.add(ball((0.9, 2.95, 0.5), (0.34, 0.34, 0.34), sides=12))
    lunch.colors[-72:] = [0xD9402E] * 72
    kit.mesh("WG_LUNCH", lunch, solid=False, smooth=50)
    kit.fit("WG_BENCH", "WG_LUNCH", (0.2, 0, 0.1))
    x, z, y = spot(29.5, 14)
    kit.place("WG_BENCH", x, z, YAW - 90, y=y)


def floor(kit):
    """Lawn, trodden earth, and flat stones set into it."""
    x, z, base = spot(0, 0)
    at, way = (x, base, z), np.array(curve(PATH, 8))

    def to_path(px, pz):
        return float(np.hypot(way[:, 0] - px, way[:, 1] - pz).min())

    def lawn(px, pz):
        far = math.hypot(px * 1.02, pz - 1)
        return min(37 + 1.6 * wobble(px, pz, 2) - far, math.hypot(px - POND[0], pz - POND[1]) - POND_R + 0.6)

    def earth(px, pz):
        w = turn((px, 0, pz), YAW)  # the way in ends at the kerb of the lane
        p = AT + (w[0], w[2])
        lane = min(np.hypot(*(p - a - np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (b - a))) for a, b in LANES) - 9.3
        return min(lane, 3.6 + 0.7 * wobble(px * 2, pz * 2, 1) - to_path(px, pz), math.hypot(px - POND[0], pz - POND[1]) - POND_R + 0.4)
    grass = sheet(lawn, 45, at, YAW, lambda px, pz: mix(0x5DA83C, 0x86C24E, 0.5 + 0.22 * wobble(px, pz)), 1.75, 0.22)
    soil = sheet(earth, 58, at, YAW, lambda px, pz: mix(0xA67C50, 0xC79E6C, 0.5 + 0.25 * wobble(px * 1.5, pz * 1.5)), 1.45, 0.42)
    kit.mesh("WG_LAWN", grass, solid=False, surface="Grass", smooth=80)
    kit.mesh("WG_EARTH", soil, solid=False, surface="Ground", smooth=80)
    r, flags, n = np.random.default_rng(17), Shape(), 0
    taken = []
    for _ in range(4000):
        px, pz = r.uniform(-20, 32), r.uniform(-4, 47)
        far, size = to_path(px, pz), r.uniform(0.6, 2.7)
        if far > 3.4 + 0.5 * size or math.hypot(px - POND[0], pz - POND[1]) < POND_R + 2.4 or any(math.hypot(px - a, pz - b) < (size + c) * 0.56 for a, b, c in taken):
            continue
        taken.append((px, pz, size))
        y = spot(px, pz)[2] - base
        stone(flags, (px, y - 0.25, pz), (size, 0.78 + 0.05 * size, size * r.uniform(0.62, 0.95)), mix(0xA9A6AE, (0xC9BFA8, 0x8C8FA3)[r.integers(2)], r.uniform(0.1, 0.7)), r, 8, yaw=r.uniform(0, 180))
        n += 1
        if n == 120:
            break
    kit.mesh("WG_FLAGS", flags, solid=False, surface="Slate", smooth=45)
    for name in ("WG_LAWN", "WG_EARTH", "WG_FLAGS"):
        kit.place(name, x, z, YAW, y=base)
    kit.free("WG_LAWN", "WG_EARTH", "WG_FLAGS")
    # Flowers and grass in uneven clumps, thickest where nobody walks.
    bloom, blades = Shape(), Shape()
    for k in range(34):
        a, far = r.uniform(0, 6.28), 37 * math.sqrt(r.uniform(0.02, 1))
        cx, cz = math.cos(a) * far, math.sin(a) * far
        if to_path(cx, cz) < 5 or math.hypot(cx - POND[0], cz - POND[1]) < POND_R + 2 or math.hypot(cx + 8, cz + 8) < 13:
            continue
        tone = (0xF2F0FF, 0x9C7BE0, 0xE86FA6, 0xF2C14E)[r.integers(4)]
        for _ in range(int(r.integers(4, 10))):
            px, pz = cx + r.normal(0, 1.3), cz + r.normal(0, 1.3)
            y, tall = spot(px, pz)[2] - base, r.uniform(0.8, 1.9)
            blades.add(tube([(px, y, pz), (px + 0.1, y + tall, pz)], [0.07, 0.05], 0x4C8F35, 4))
            blossom(bloom, (px + 0.1, y + tall, pz), r.uniform(0.36, 0.6), tone, r)
        for _ in range(16):
            px, pz, b, tall = cx + r.normal(0, 1.7), cz + r.normal(0, 1.7), r.uniform(0, 6.28), r.uniform(0.7, 1.8)
            y, u, w = spot(px, pz)[2] - base, math.cos(b), math.sin(b)
            blades.poly([(px - u * 0.13, y, pz - w * 0.13), (px + u * 0.13, y, pz + w * 0.13), (px + w * tall * 0.35, y + tall, pz - u * tall * 0.35)], [(0, 1, 2), (1, 0, 2)], mix(0x4C8F35, 0x9BCB55, r.uniform(0, 1)))
    kit.mesh("WG_FLOWERS", bloom, solid=False)
    kit.mesh("WG_BLADES", blades, solid=False)
    for name in ("WG_FLOWERS", "WG_BLADES"):
        kit.place(name, x, z, YAW, y=base)
    kit.free("WG_FLOWERS", "WG_BLADES")


def main():
    kit = Set("city_wayhaven_garden")
    kit.grade = calm  # the outer town has its own colours
    floor(kit)
    pond(kit)
    bear(kit)
    x, z, y = spot(-6, -6)
    kit.place("WG_BEAR", x, z, YAW + 0, y=y - 0.7)
    rose = can(kit)
    head = np.array([-6 + 0.0, 0, -6 + 1.2])  # the can hangs so that its water meets the crown
    cx, cz, _ = spot(*(head + (-rose[0] - 1.3, 0, -rose[2]))[[0, 2]])
    kit.place("WG_CAN", cx, cz, YAW, y=y - 0.7 + 22.8 + 8.2 - rose[1])
    gateway(kit)
    hedge(kit, "WG_HEDGE_W", [(-11, 40), (-24, 34), (-33, 24)], 3.6, 1.5, 41, (("ball", 0.04), ("hare", 0.5), ("ball", 0.97)))
    hedge(kit, "WG_HEDGE_N", [(-33, -14), (-24, -28), (-8, -37), (6, -38)], 5.0, 1.8, 42, (("cone", 0.06), ("hare", 0.42), ("ball", 0.72), ("cone", 0.96)))
    hedge(kit, "WG_HEDGE_E", [(12, 40), (24, 35), (34, 25), (38, 12)], 3.6, 1.5, 43, (("ball", 0.04), ("cone", 0.48), ("ball", 0.97)))
    hedge(kit, "WG_HEDGE_S", [(38, -4), (38, -14), (34, -27)], 4.2, 1.6, 44, (("cone", 0.08), ("ball", 0.92)))
    wall(kit)
    tree(kit)
    bench(kit)
    kit.free("WG_BENCH")

    def eye(px, pz, up, tx, tz, tup):
        a, b, c = spot(px, pz)
        d, e, f = spot(tx, tz)
        return (a, c + up, b), (d, f + tup, e)
    kit.view("1_front", *eye(3, 62, 9, -3, 0, 11))
    kit.view("2_high", *eye(-46, 52, 36, 0, 0, 6))
    kit.view("3_bear", *eye(10, 34, 6, -4, 0, 13))
    kit.view("4_wall", *eye(-8, 24, 6, -28, 2, 4))
    kit.view("5_bench", *eye(6, 34, 6, 28, 4, 7))
    kit.view("6_top", *eye(0, 6, 105, 0, 5.9, 0))
    kit.finish()


main()
