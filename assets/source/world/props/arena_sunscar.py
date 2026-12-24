"""Sunscar's three action spots: carved canyon stone in the desert's own layers, turquoise tile, dark bronze and saffron cloth.

ring   The Sting: a sun court in the grip of a colossal stone scorpion, its tail arched over the floor.
climb  The Twin Needles: two layered spires joined by hanging carpets, a turning bronze sun on the taller one.
run    The Wyrm's Gullet: a broken causeway through the ribs of a giant serpent and out between its jaws.

Tools and the Spot frame come from arena_emberfall.py, colours from town_saffron_wells.py. Every hazard, launcher, trigger and
prize is its own mesh and is marked with show(). Heights are above the levelled ground.
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
from prop_tools import Set, ground, turn  # noqa: E402
from arena_emberfall import Spot, blade, block, chain, fire, floor, hoop, unit  # noqa: E402
from town_saffron_wells import (BRASS, BRONZE, CLAY, CREAM, CRIMSON, DARK, EARTH, EMBER, FIRE, ROSE, SAFFRON, SAFFRON_DARK, SHADE, STONES,  # noqa: E402
                                TURQUOISE, TURQUOISE_DARK, WOOD, WOOD_LIGHT, Work, drape, rug, tile, tube, wedge)

LAYERS = (0x8E4529, 0xBC7341, 0xCFA470, 0x98492B, 0xBE7A47, 0xD3A975, 0xAA5933)  # the canyon's own, from the bottom up
BONE, BONE_DARK, EDGE, PLUM = 0xC9B48C, 0x9C8460, 0xC0A878, 0x43221F
SAND, RUST, FLAME_STONE = (0xC4944E, 0xC99A56, 0xBE8D49), 0x8A3E24, 0xB9682F
TONES = (EMBER, *FIRE)


def shell(s, z0, z1, a, b, color, y=0.0, sides=9, sink=18):
    """Arched plate between two rounded cross-sections, each (half width, height)."""
    pts = []
    for z, (w, h) in ((z0, a), (z1, b)):
        pts += [(math.cos(t) * w, y + math.sin(t) * h, z) for t in np.radians(np.linspace(-sink, 180 + sink, sides))]
    return s.hull(pts, color)


def joint(s, a, b, r0, r1, color, trim=None, sides=8):
    """One bead of a tail, leg or claw: pinched at both ends, a metal collar where it starts."""
    a, b = np.array(a, float), np.array(b, float)
    tube(s, [a + (b - a) * t for t in (0, 0.14, 0.5, 0.86, 1)], [r0 * 0.72, r0, (r0 + r1) * 0.56, r1, r1 * 0.72], color, sides)
    if trim is not None:
        hoop(s, a + (b - a) * 0.05, b - a, r0 * 0.8, r0 * 0.34, r0 * 0.16, trim, sides)
    return s


def drift(kit):
    s = Work()  # blown sand: a long curved tail with one sharp crest, blunt end at -X
    rows, n = [], 9
    for t in np.linspace(0, 1, n):
        x, wide, high = -9 + 20 * t, 5.4 * math.sin(math.pi * min(t * 0.72 + 0.2, 1)) + 0.4, 1.9 * math.sin(math.pi * min(t * 0.8 + 0.14, 1)) ** 1.3
        bow = 2.6 * math.sin(math.pi * t) + 0.5 * math.sin(t * 9)
        rows.append([(x, -1.4, bow - wide), (x, -0.1, bow - wide * 0.9), (x + 0.6, high, bow + wide * 0.18), (x, -0.1, bow + wide * 0.8), (x, -1.4, bow + wide * 0.95)])
    s.strip(rows, SAND[0])
    s.colors = [SAND[k % 3] for k in range(len(s.colors))]
    kit.mesh("AS_DRIFT", s, solid=False, seat="free")


def shared(kit):
    kit.mesh("AS_FIRE_M_GLOW", fire(1.7, 5.4, 2, 6, tones=TONES), solid=False, anim="Flicker", effect="Fire")
    kit.mesh("AS_FIRE_S_GLOW", fire(0.95, 3, 3, 5, tones=TONES), solid=False, anim="Flicker", effect="Fire")
    drift(kit)
    s = Work()  # fire bowl held up by three scorpion tails
    s.lathe([(2.6, -1.5), (2.4, 0.5), (1.7, 0.9), (1.7, 1.5)], (CLAY, ROSE, CLAY), 9)
    for k in range(3):
        with s.at(yaw=120 * k):
            tube(s, [(0, 1.0, 1.0), (0, 3.4, 2.7), (0, 6.0, 2.6), (0, 7.8, 1.7)], [0.85, 0.7, 0.55, 0.4], BRONZE, 6)
            tube(s, [(0, 5.4, 2.7), (0, 7.4, 4.4), (0, 9.4, 3.9)], [0.5, 0.36, 0], BRASS, 5)
    s.lathe([(0.6, 6.4), (2.0, 7.2), (2.8, 8.6), (2.4, 8.65), (1.4, 7.6)], (BRONZE, TURQUOISE_DARK, BRASS, DARK), 12)
    kit.mesh("AS_BRAZIER", s, seat="free")
    kit.fit("AS_BRAZIER", "AS_FIRE_M_GLOW", (0, 7.9, 0))

    s = Work()  # stand-in prize: a plain idol
    s.lathe([(1.0, 0), (0.9, 0.5), (0.6, 0.8), (0.9, 2.0), (0.5, 2.8), (0.7, 3.5), (0.3, 4.0)], 0xA58A55, 8)
    kit.mesh("AS_PRIZE", s, solid=False)
    s = Work()
    block(s, (0, 0.2, 0), (7, 2.4, 7), CLAY, 0.5)
    block(s, (0, 1.9, 0), (5.4, 1.4, 5.4), ROSE, 0.4)
    s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for w, y in ((2.2, 2.4), (1.5, 4.6))], CREAM)
    block(s, (0, 5.0, 0), (4.4, 1.0, 4.4), CLAY, 0.3)
    for k in range(4):
        with s.at(yaw=90 * k):
            tile(s, 0, 3.5, 1.75, 0.8, TURQUOISE, 0.4)
            tube(s, [(2.3, 5.2, 2.3), (2.8, 6.4, 2.8), (2.3, 7.8, 2.3)], [0.45, 0.4, 0], BRASS, 5)
    kit.mesh("AS_PLINTH", s, seat="free")
    kit.show("AS_PLINTH", "PRIZE", (0, 5.5, 0), (3, 4, 3), "AS_PRIZE", kind="prize")

    s = Work()  # scarab plate to stand on
    s.lathe([(3.2, -0.2), (3.2, 0.35), (2.8, 0.6)], (BRONZE, BRASS), 10)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.7, 0.55, 2.0), (1.6, 0.55, 0.7), (1.5, 0.55, -1.0), (0.4, 0.55, -2.0), (0.7, 1.0, 0.9), (0.7, 1.0, -0.9))], TURQUOISE)
    for x in (-1, 1):
        for z in (-1.1, 0.1, 1.3):
            s.beam((x * 1.2, 0.6, z), (x * 2.5, 0.6, z + 0.5 * np.sign(z + 0.2)), 0.3, SAFFRON)
    kit.mesh("AS_PLATE", s, anim="Pulse", effect="Glow", seat="free")
    kit.show("AS_PLATE", "TRIGGER", (0, 0.7, 0), (6, 6, 6), kind="trigger")

    s = Work()  # banner spear, planted; its cloth has a blank field
    s.lathe([(2.0, -1), (1.7, 1.0), (0.9, 1.8)], (CLAY, ROSE), 8)
    tube(s, [(0, 0, 0), (0, 12, 0), (0.4, 23, 0)], [0.6, 0.5, 0.42], WOOD, 6)
    s.hull([(0.4 + x, y, z) for x, y, z in ((-1.3, 24.4, 0), (1.3, 24.4, 0), (0, 22.4, 0.4), (0, 22.4, -0.4), (0, 29, 0), (0, 25, 0.5), (0, 25, -0.5))], BRASS)
    s.beam((-0.4, 21.4, 0), (6.6, 22.2, 0), 0.55, BRONZE, 5)
    kit.mesh("AS_SPEAR", s, seat="free")
    s = Work()
    tone = lambda i, j: TURQUOISE_DARK if j in (0, 8) else CREAM if 3 <= j <= 4 and i in (1, 2) else (SAFFRON, SAFFRON_DARK)[i % 2]  # noqa: E731
    drape(s, (0, 0, 0), (6, 0.7, 0), (5.2, -13.4, 0.5), (0.8, -15, 0.5), tone, 4, 9, 0.7, 0.45, (0, 0, 1), 0.25)
    s.hull([(x, y, 0.6 + d) for x, y in ((0.8, -14.8), (5.2, -13.3), (2.6, -19)) for d in (-0.1, 0.2)], TURQUOISE_DARK)
    kit.mesh("AS_SPEAR_CLOTH", s, solid=False, anim="Sway")
    kit.fit("AS_SPEAR", "AS_SPEAR_CLOTH", (0.4, 21.3, 0))

    s = Work()  # spike trap: a slotted slab; the spikes slide on their own
    block(s, (0, -0.7, 0), (9, 2.2, 9), CLAY, 0.35)
    for x in (-2.8, 0, 2.8):
        for z in (-2.8, 0, 2.8):
            s.cylinder((x, 0.35, z), 0.95, 0.12, DARK, 6)
    kit.mesh("AS_SPIKE_TRAP", s, seat="free")
    s = Work()
    for x in (-2.8, 0, 2.8):
        for z in (-2.8, 0, 2.8):
            tube(s, [(x, -1, z), (x, 1.6, z), (x, 4.4, z)], [0.6, 0.55, 0], (BRONZE, BRASS)[(x + z) == 0], 5)
    kit.mesh("AS_SPIKES", s, solid=False, anim="Float", seat="free")
    kit.fit("AS_SPIKE_TRAP", "AS_SPIKES")
    kit.show("AS_SPIKE_TRAP", "SPIKES", (0, 0.4, 0), (8, 5, 8), kind="hazard")


# ---------------------------------------------------------------- the ring
def scorpion(kit):
    """Faces +Z, middle of the body at the origin. The body carries tail, claws and eyes."""
    s = Work()
    shell(s, -30, 22, (9, 8), (12, 9), PLUM, 3, 7)
    size = [(15.6, 15.5), (17, 18), (17.4, 19.5), (16.6, 19.4), (15, 18), (12.6, 15.6), (9.8, 12.6)]  # back plates, front to tail
    for k in range(6):
        z, (a, b) = 9 - k * 6.6, (size[k], size[k + 1])
        shell(s, z, z - 7.4, a, (b[0] * 0.93, b[1] * 0.92), (RUST, FLAME_STONE)[k % 2], 2)
        shell(s, z + 0.7, z - 0.9, (a[0] + 0.5, a[1] + 0.5), (a[0] + 0.7, a[1] + 0.7), (SHADE, CREAM)[k % 2], 2)
        for t in (28, 62, 118, 152):  # raised scutes
            c, d = math.cos(math.radians(t)), math.sin(math.radians(t))
            mid, out = np.array((c * a[0] * 0.97, 2 + d * a[1] * 0.97, z - 3.6)), unit((c, d, 0))
            e = np.cross(out, (0, 0, 1))
            s.hull([mid + e * u + np.array((0, 0, w)) + out * h for u, w, h in ((-2.2, 1.8, -1), (2.2, 1.8, -1), (0, -3, -1), (-1.4, 1.2, 0.7), (1.4, 1.2, 0.7), (0, -1.6, 1.0))], (TURQUOISE_DARK, RUST)[(k + (t > 60 and t < 120)) % 2] if k % 2 else PLUM)
        tube(s, [(0, a[1] + 1, z - 1), (0, a[1] + 5.4, z - 3), (0, a[1] + 7.4, z - 7)], [1.7, 1.1, 0], BRONZE, 6)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((14.8, 3, 9), (14, 14, 9), (6, 18, 9), (12.6, 4, 21), (11.4, 12, 21), (5, 15, 20), (7, 5, 27), (6, 10, 27))], FLAME_STONE)  # head shield
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.2, 17.6, 10), (2.6, 15.6, 20), (1.4, 11, 28), (1.6, 18.8, 11), (1.2, 16.6, 20))], CREAM)
    for x in (-1, 1):
        s.hull([(x * w, y, z) for w, y, z in ((3, 14, 22), (12.4, 14.4, 19.4), (12.8, 11.8, 20), (3, 11.8, 25), (3, 16, 21), (12, 16, 18))], RUST)  # brow
        tube(s, [(x * 10.6, 13.6, 16), (x * 14.6, 19, 17), (x * 15, 25, 21)], [2.0, 1.4, 0], BRONZE, 7)
        joint(s, (x * 4, 7, 24), (x * 4.8, 4.6, 31), 3.0, 2.6, RUST, BRASS)
        tube(s, [(x * 5, 4.8, 30), (x * 4.6, 2.2, 34), (x * 1.6, 0.8, 36)], [1.7, 1.2, 0], BRONZE, 7)
        for k in range(4):  # legs
            z, foot = 11 - k * 8, 17 - k * 14
            knee, shin, toe = (x * (27 - k), 21 + k * 1.2, z + (foot - z) * 0.45), (x * (37 + k), 10, foot), (x * (42 + k), -3, foot + 1 - k)
            joint(s, (x * 11, 6, z), knee, 2.9, 2.5, (FLAME_STONE, RUST)[k % 2], BRASS, 7)
            joint(s, knee, shin, 2.5, 1.9, (RUST, FLAME_STONE)[k % 2], BRASS, 7)
            tube(s, [shin, np.array(shin) * 0.4 + np.array(toe) * 0.6, toe], [1.7, 1.1, 0.25], BRONZE, 6)
            tube(s, [np.array(knee) + (0, 1, 0), np.array(knee) + (x * 2.4, 5.6, 0)], [1.3, 0], BRONZE, 5)
    kit.mesh("AS_SCORPION_BODY", s, seat="free")
    s = Work()
    for x in (-1, 1):
        s.hull([(x * w, y, z) for w, y, z in ((4.2, 12.2, 24.4), (10.4, 12.4, 20.8), (8.6, 9.4, 23.2), (5.6, 9.0, 25.2), (7, 11.2, 25.6))], SAFFRON)
        s.rock((x * 11.6, 8.4, 19.8), (2.2, 2.2, 2.2), SAFFRON, 4, 9)
    kit.mesh("AS_SCORPION_EYES_GLOW", s, solid=False, anim="Pulse", effect="Glow")

    path = [(0, 9, -29), (0, 17, -43), (0, 35, -53), (0, 56, -52), (0, 73, -39), (0, 81, -20), (0, 80, 1)]
    s = Work()
    for k in range(5):
        a, b, r = np.array(path[k], float), np.array(path[k + 1], float), 7.2 - k * 0.42
        joint(s, a, b, r, r * 0.92, (FLAME_STONE, RUST)[k % 2], BRASS, 9)
        back = unit(np.cross(b - a, (1, 0, 0)))
        back = back if np.dot(back, (a + b) / 2 - (0, 40, -10)) > 0 else -back
        for t, h in ((0.3, 5.4), (0.72, 4.4)):
            p = a + (b - a) * t + back * r * 0.92
            tube(s, [p, p + back * h * 0.6 - unit(b - a) * 1.0, p + back * h - unit(b - a) * 3.4], [1.7, 1.0, 0], BRONZE, 6)
        for x in (-1, 1):
            p = (a + b) / 2 + np.array((x * r * 1.02, 0, 0))
            s.hull([p + unit(b - a) * u + back * w + (x * h, 0, 0) for u, w, h in ((-4, 0, -0.5), (4, 0, -0.5), (0, 2.6, -0.8), (0, -2.6, -0.8), (0, 0, 0.7))], TURQUOISE)
    kit.mesh("AS_SCORPION_TAIL", s, seat="free")
    root, s = np.array(path[5], float), Work()  # last joint and the sting, hung from the joint before
    pts = [np.array(p, float) - root for p in ((0, 81, -20), (0, 79, 1), (0, 70, 17), (0, 56, 26))]
    joint(s, pts[0], pts[1], 5.1, 4.7, FLAME_STONE, BRASS, 9)
    joint(s, pts[1], pts[2], 4.9, 4.6, RUST, BRASS, 9)
    tube(s, [pts[2], pts[2] + (0, -2.6, 3), pts[2] + (0, -7, 6.4), pts[2] + (0, -12, 8.6), pts[2] + (0, -16, 9)], [3.4, 6.0, 7.0, 5.2, 2.2], FLAME_STONE, 10)
    hoop(s, pts[2] + (0, -13.2, 8.8), (0, -1, 0.3), 4.2, 1.8, 0.9, BRASS, 10)
    for x in (-1, 1):
        s.hull([pts[2] + (x * w, y, z) for w, y, z in ((6.0, -3, 6), (6.2, -10, 7), (6.0, -6.5, 10), (6.0, -6.5, 3), (7.6, -6.5, 6.4))], TURQUOISE)
    tube(s, [pts[2] + (0, -14, 9), pts[2] + (0, -21, 9.6), pts[2] + (0, -28, 7), pts[2] + (0, -34, 1)], [2.7, 2.1, 1.3, 0], BRONZE, 8)
    for y, z in ((-17, 11.6), (-22, 11.6)):
        tube(s, [pts[2] + (0, y, z - 1.6), pts[2] + (0, y - 2.4, z + 3.4)], [1.1, 0], BRASS, 5)
    kit.mesh("AS_SCORPION_STING", s, solid=False, anim="Sway")
    s = Work()
    s.lathe([(0.02, 2.6), (0.9, 0.8), (1.2, 0), (0.7, -1.0), (0.02, -1.4)][::-1], 0x6FBFA6, 7)
    kit.mesh("AS_SCORPION_VENOM_GLOW", s, solid=False, anim="Pulse", effect="Motes")
    kit.fit("AS_SCORPION_STING", "AS_SCORPION_VENOM_GLOW", tuple(pts[2] + (0, -36.4, 0.4)))

    for name, x in (("LEFT", -1), ("RIGHT", 1)):  # origin at the shoulder
        s, sh = Work(), np.array((x * 12, 9, 17.0))
        elbow, wrist, tip = np.array((x * 36, 17, 14)) - sh, np.array((x * 46, 13.5, 35)) - sh, np.array((x * 38, 15, 68)) - sh
        joint(s, (0, 0, 0), elbow, 3.6, 3.4, RUST, BRASS, 8)
        joint(s, elbow, wrist, 3.7, 3.2, FLAME_STONE, BRASS, 8)
        tube(s, [elbow + (0, 2, 0), elbow + (x * 2, 6, -2), elbow + (x * 3, 9, -6)], [2.0, 1.3, 0], BRONZE, 6)
        tube(s, [wrist, wrist + (0, 0.4, 3.6), wrist + (x * -0.6, 0.6, 9.5), wrist + (x * -0.8, 0.4, 15.5)], [2.8, 5.4, 6.6, 4.6], RUST, 9)
        hoop(s, wrist + (0, 0.2, 2), (0, 0.1, 1), 3.6, 1.6, 0.8, BRASS, 9)
        s.hull([wrist + (x * u, v, w) for u, v, w in ((6.0, 0.6, 4), (5.6, 0.6, 14), (5.4, 4.4, 9), (5.6, -3.4, 9), (7.4, 0.6, 9))], TURQUOISE)
        tube(s, [wrist + (x * 1.4, 0.2, 13), wrist + (x * 2.8, 0.4, 20), wrist + (x * 0.6, 0.6, 27), tip + (x * -1.5, -0.6, 1.5)], [4.2, 3.2, 2.2, 0], FLAME_STONE, 8)
        for t in (17, 21, 25):
            tube(s, [wrist + (x * 1.4, 0.4, t), wrist + (x * -2.0, 0.4, t + 0.6)], [1.0, 0], BRONZE, 5)
        for t in (5, 10):
            tube(s, [wrist + (0, 5.6, t), wrist + (x * 0.6, 10, t - 2.6)], [1.5, 0], BRONZE, 6)
        kit.mesh(f"AS_CLAW_{name}", s, anim="Sway", seat="free")
        s = Work()  # the finger that snaps, origin at its hinge
        s.rock((0, 0, 0), (5, 5.4, 5), BRONZE, 3, 14)
        tube(s, [(0, 0, 0), (x * -3.6, 0.6, 6), (x * -3.4, 0.8, 13), (x * 0.2, 0.4, 18.5)], [2.7, 2.7, 1.9, 0], RUST, 8)
        for t in (6, 10, 14):
            tube(s, [(x * -2.2, 0.6, t), (x * 1.0, 0.6, t + 0.6)], [0.95, 0], BRONZE, 5)
        kit.mesh(f"AS_PINCER_{name}", s, anim="Sway", seat="free")
        kit.fit(f"AS_CLAW_{name}", f"AS_PINCER_{name}", tuple(wrist + (x * -4.4, 0.6, 12.5)))
        kit.show(f"AS_CLAW_{name}", "SNAP", tuple(wrist + (0, -7, 17)), (14, 14, 26), kind="hazard")
        kit.fit("AS_SCORPION_BODY", f"AS_CLAW_{name}", tuple(sh))
    kit.fit("AS_SCORPION_BODY", "AS_SCORPION_EYES_GLOW")
    kit.fit("AS_SCORPION_BODY", "AS_SCORPION_TAIL")
    kit.fit("AS_SCORPION_BODY", "AS_SCORPION_STING", path[5])
    kit.show("AS_SCORPION_BODY", "STRIKE", (0, 1, 50), (16, 40, 24), kind="hazard")


def ring(kit):
    pale, red, mid = (STONES[2], CREAM, SHADE), (CLAY, 0x98492B, ROSE), STONES[:3]
    s = floor(((5.2, 7.6, 12, 1), (7.6, 18, 16, 0), (18, 20.4, 26, 1), (20.4, 29, 22, 2), (29, 38.4, 28, 0)), 1.6, (pale, red, mid), EARTH, 8, 0.14)
    s.lathe([(5.1, 0), (5.1, 1.55), (4.6, 1.85)], (BRONZE, BRASS), 16)
    for k in range(16):  # a sun let into the paving
        a, far = 2 * math.pi * k / 16, (17.4, 13.6)[k % 2]
        d, e = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        s.hull([d * r + e * w + (0, y, 0) for r, w in ((7.8, -1.2), (7.8, 1.2), (far, 0)) for y in (1.3, 1.74)], (TURQUOISE, SAFFRON_DARK)[k % 2])
    kit.mesh("AS_RING_FLOOR", s, seat="free")

    s, rnd = Work(), np.random.default_rng(16)  # a quarter of the lip, middle on +Z: battered adobe, tile band, sawtooth crest
    for k in range(7):
        a0, a1 = (math.radians(90 + 31.5 - 63 * (k + e) / 7) for e in (0.99, 0.01))
        wedge(s, 38.2, 43.4, a0, a1, -2.5, 3.0 + rnd.uniform(-0.1, 0.1), (CLAY, RUST, 0x98492B)[k % 3], 0.4)
        wedge(s, 38.9, 42.8, a0 + 0.004, a1 - 0.004, 2.8, 5.0 + rnd.uniform(-0.15, 0.2), (CREAM, SHADE, STONES[2])[rnd.integers(3)], 0.4)
        wedge(s, 43.0, 45.6, a0 + 0.01, a1 - 0.01, -2.5, 1.5 + rnd.uniform(-0.5, 0.8), STONES[k % 4], 0.5)
        with s.at(math.cos((a0 + a1) / 2) * 38.95, 3.9, math.sin((a0 + a1) / 2) * 38.95, -math.degrees((a0 + a1) / 2) - 90):
            for x in (-2, 0, 2):
                tile(s, x, 0, 0.0, 0.8, (TURQUOISE, TURQUOISE_DARK)[x == 0], 0.3)
        a, tall = (a0 + a1) / 2, (5.5, 7.5, 6, 9.5, 6, 7.5, 5.5)[k]
        d, e = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        s.hull([d * r + e * w + (0, y, 0) for r, w, y in ((41.0, -2.6, 4.8), (41.0, 2.6, 4.8), (42.9, -2.6, 4.8), (42.9, 2.6, 4.8), (43.2, -0.9, 4.8 + tall * 0.6), (43.2, 0.9, 4.8 + tall * 0.6), (45.0, 0, 4.8 + tall))], (FLAME_STONE, RUST)[k % 2])
    for k in range(6):  # bronze points between the fins
        a = math.radians(90 + 27 - 54 * k / 5)
        d = np.array((math.cos(a), 0, math.sin(a)))
        tube(s, [d * 43.4 + (0, 1.4, 0), d * 46.2 + (0, 4.6, 0), d * 50.6 + (0, 6.6, 0)], [1.2, 0.95, 0], BRONZE, 6)
        hoop(s, d * 45.2 + (0, 3.4, 0), d * 2.8 + (0, 3.2, 0), 1.05, 0.8, 0.35, BRASS, 7)
    kit.mesh("AS_RING_LIP", s, seat="free")

    def grid(half, tall):
        g = Work()
        for x in np.linspace(-half, half, 5):
            tube(g, [(x, 0.4, 0), (x, -tall, 0), (x, -tall - 2.6, 0)], [0.5, 0.5, 0], BRONZE, 5)
        for y in (-0.6, -tall * 0.5, -tall * 0.94):
            block(g, (0, y, 0), (half * 2 + 1.6, 0.9, 1.3), BRASS, 0.2)
        return g
    s = Work()  # gate: horseshoe arch between two horned pylons, facing out along +Z
    block(s, (0, -0.2, 1), (15, 3.6, 8.8), CLAY, 0.3)
    block(s, (0, -0.9, 6.8), (12.6, 3.2, 4), ROSE, 0.3)
    for x in (-1, 1):
        s.hull([(x * u, y, z * w) for z in (-1, 1) for u, y, w in ((5.9, -2.5, 4.4), (13.6, -2.5, 4.4), (6.6, 19, 3.0), (11.8, 19, 3.0))], CREAM)
        s.hull([(x * u, y, z * w) for z in (-1, 1) for u, y, w in ((5.6, 0, 4.7), (13.8, 0, 4.7), (5.9, 4, 4.4), (13.4, 4, 4.4))], CLAY)
        block(s, (x * 9.2, 19.6, 0), (7.4, 1.8, 7.6), ROSE, 0.5)
        for k, y in enumerate((8.6, 12, 15.4)):
            for z in (-1, 1):
                with s.at(x * (9.6 - k * 0.15), y, z * (4.0 - k * 0.26), 0 if z > 0 else 180):
                    tile(s, 0, 0, 0, 1.5 - k * 0.15, (TURQUOISE, SAFFRON, TURQUOISE)[k], 0.5)
        tube(s, [(x * 9.4, 20, 0), (x * 13.4, 24, 0), (x * 14, 30, 0), (x * 10.4, 35.5, 0)], [2.6, 2.2, 1.4, 0], BRONZE, 8)
        hoop(s, (x * 12.4, 23, 0), (x * 0.7, 0.7, 0), 2.4, 1.3, 0.5, BRASS, 9)
    with s.at(0, 1.6, 1.6):
        s.arch(11.6, 8.4, 5.4, 2.2, 1.6, TURQUOISE, point=1.6, n=5)
    s.hull([(x * w, y, z) for x in (-1, 1) for z in (-2.4, 1.8) for w, y in ((7.2, 15.4), (7.2, 18.4), (3, 21))], ROSE)
    kit.mesh("AS_GATE", s, seat="free")
    kit.mesh("AS_GATE_GRID", grid(5, 9), anim="Float", seat="free")
    kit.fit("AS_GATE", "AS_GATE_GRID", (0, 16.6, -3.4))
    kit.show("AS_GATE", "GATE", (0, 1.6, 0), (12, 13, 3), kind="trigger")
    s = Work()  # low gate, for the ways in under the scorpion's arms
    block(s, (0, -0.2, 1), (15, 3.6, 8.8), CLAY, 0.3)
    block(s, (0, -0.9, 6.8), (12.6, 3.2, 4), ROSE, 0.3)
    for x in (-1, 1):
        s.hull([(x * u, y, z * w) for z in (-1, 1) for u, y, w in ((6.4, -2.5, 3.8), (12.6, -2.5, 3.8), (7, 6.4, 2.6), (11, 6.4, 2.6))], CREAM)
        block(s, (x * 9, 6.8, 0), (5.6, 1.4, 6.2), CLAY, 0.4)
        with s.at(x * 9.2, 3.4, 3.1):
            tile(s, 0, 0, 0, 1.4, TURQUOISE, 0.5)
    kit.mesh("AS_GATE_LOW", s, seat="free")
    kit.mesh("AS_GATE_LOW_GRID", grid(5, 3.4), anim="Float", seat="free")
    kit.fit("AS_GATE_LOW", "AS_GATE_LOW_GRID", (0, 1.4, 0))
    kit.show("AS_GATE_LOW", "GATE", (0, 1.6, 0), (12, 13, 3), kind="trigger")
    for x in (-1, 1):
        kit.fit("AS_GATE_LOW", "AS_FIRE_S_GLOW", (x * 9, 7.3, 0), 40 * x)
        kit.fit("AS_GATE", "AS_FIRE_S_GLOW", (x * 9.2, 20.4, 0), 40 * x)

    # cover
    s = Work()  # fallen obelisk in two lengths, its stump still standing
    s.hull([(x * w, y, z * w) for x in (-1, 1) for z in (-1, 1) for w, y in ((3.6, -1), (3.0, 5.6))] + [(1.2, 8.4, 0.6), (-1.4, 7.0, -1)], ROSE)
    block(s, (0, 0.3, 0), (10, 2.6, 10), CLAY, 0.5)
    for at, L, w0, w1, yaw in (((9.4, 2.4, 3.2), 11, 2.9, 2.5, -16), ((20.2, 2.0, 5.4), 8.4, 2.4, 2.0, -34)):
        with s.at(*at, yaw):
            s.hull([(e * L / 2, y * w, z * w) for e, w in ((-1, w0), (1, w1)) for y in (-1, 1) for z in (-1, 1)], (CREAM, ROSE)[L < 9])
            for e in (-0.28, 0.1, 0.42):
                with s.at(e * L, 0, (w0 + w1) / 2 - e * 0.4):
                    tile(s, 0, 0, 0, 1.1, TURQUOISE, 0.35)
                    s.box((1.8, 0, 0.05), (0.5, 3.2, 0.4), CLAY)
            if L < 9:
                s.hull([(L / 2, y * w1, z * w1) for y in (-1, 1) for z in (-1, 1)] + [(L / 2 + 4.4, 0, 0)], BRASS)
    kit.mesh("AS_OBELISK", s, seat="free")
    s = Work()  # a giant's broken khopesh, driven into the floor
    pts = [(-1, -3, 0), (-0.6, 3, 0), (0.6, 7, 0), (3.6, 10.4, 0), (7.4, 13.6, 0), (9.6, 18, 0), (8.6, 22.4, 0)]
    blade(s, pts, (1, -0.4, 0), [5.0, 5.0, 5.2, 5.8, 6.2, 5.2, 2.6], 1.8, BRONZE, BRASS, DARK)
    for k in range(7):
        a = k * 0.9
        s.rock((math.cos(a) * 4.4, 0.2, math.sin(a) * 3.6), (3.4, 3.0 + k % 3, 3.2), (STONES[k % 4], CLAY)[k % 2], 30 + k, 11)
    block(s, (-5.6, 1.2, 2.6), (6, 3.6, 5), SHADE, 0.6, 24, 0, 9)
    kit.mesh("AS_KHOPESH", s, seat="free")
    s = Work()  # great jars, one split
    for (x, z, r, h, c) in ((0, 0, 4.4, 10, CLAY), (7.6, 2.4, 3.2, 7, ROSE), (-1.6, 7.8, 2.8, 5, CLAY)):
        s.lathe([(r * 0.5, -0.4), (r * 0.94, h * 0.26), (r, h * 0.52), (r * 0.72, h * 0.8), (r * 0.46, h * 0.88), (r * 0.62, h), (r * 0.46, h * 0.99)], (c, c, (TURQUOISE, SAFFRON_DARK, TURQUOISE_DARK)[int(r) % 3], c, CREAM, DARK), 12, (x, 0, z))
        for e in (-1, 1):
            tube(s, [(x + e * r * 0.55, h * 0.9, z), (x + e * r * 1.15, h * 0.84, z), (x + e * r * 0.92, h * 0.62, z)], [0.5, 0.5, 0.5], c, 5)
    for k in range(6):
        s.hull([np.array((-6 + k * 0.9, 0.4, -1 + (k * 7) % 5)) + p for p in ((0, -0.6, 0), (2.2, -0.4, 0.4), (1.2, 1.2 + k % 2, 0.2), (0.8, 0, 1.4))], (CLAY, TURQUOISE_DARK, ROSE)[k % 3])
    block(s, (4.2, 0.6, -5.2), (7, 4.2, 4.2), WOOD_LIGHT, 0.3, 14)
    kit.mesh("AS_JARS", s, seat="free")
    s = Work()  # stepped altar block with a lion's worn face
    for w, h, d, y, c in ((13, 4.6, 9, 1.4, CLAY), (9.6, 4.4, 7, 5.6, ROSE), (6, 3.6, 5.4, 9.4, CREAM)):
        block(s, (0, y, 0), (w, h, d), c, 0.6)
    with s.at(0, 5.8, 3.6):
        s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((2.6, 2, 0), (2.8, -1.6, 0), (1.6, 1.2, 1.2), (1.4, -1.6, 1.6))], CREAM)
        for x in (-1, 1):
            tile(s, x * 1.2, 0.6, 1.0, 0.6, DARK, 0.3)
            s.hull([(x * w, y, z) for w, y, z in ((2.2, 1.4, 0), (3.4, 3.4, 0), (3.6, 1.4, 0), (2.8, 2, 0.9))], ROSE)
    for x in (-1, 1):
        tube(s, [(x * 5.2, 3.6, 3), (x * 6.4, 7, 3.6), (x * 5.4, 10, 3.4)], [0.9, 0.7, 0], BRONZE, 6)
    kit.mesh("AS_ALTAR", s, seat="free")
    s = Work()  # saw slot; the blade runs along it
    block(s, (0, -0.55, 0), (15, 2.0, 3.6), CLAY, 0.3)
    s.box((0, 0.42, 0), (13.4, 0.2, 1.1), DARK)
    for x in (-7, 7):
        block(s, (x, 0.5, 0), (1.6, 1.2, 4.0), BRASS, 0.3)
    kit.mesh("AS_SAW", s, seat="free")
    s = Work()
    s.cylinder((0, 0, -0.3), 3.0, 0.6, BRONZE, 14, pitch=90)
    s.cylinder((0, 0, -0.5), 1.1, 1.0, BRASS, 8, pitch=90)
    for k in range(10):
        a = 2 * math.pi * k / 10
        s.hull([(math.cos(a + t) * r, math.sin(a + t) * r, z) for t, r in ((-0.2, 2.9), (0.25, 2.9), (0.36, 4.3)) for z in (-0.28, 0.28)], EDGE)
    kit.mesh("AS_SAW_BLADE", s, solid=False, anim="Roll")
    kit.fit("AS_SAW", "AS_SAW_BLADE", (-3.4, 0.8, 0))
    kit.show("AS_SAW", "SAW", (0, 0.5, 0), (15, 5, 3), kind="hazard")
    scorpion(kit)

    a = Spot(kit, "Sunscar", "ring", -73)  # faces the road
    kit.show("AS_RING_FLOOR", "PRIZE_DROP", (0, 1.9, 0), (4, 4, 4), kind="prize")
    for k in range(6):
        t = math.radians(30 + 60 * k)
        kit.show("AS_RING_FLOOR", f"SPAWN_{k + 1}", (math.cos(t) * 32, 1.6, math.sin(t) * 32), (4, 6, 4), kind="spawn", yaw=(270 - math.degrees(t)) % 360)
    a.put("AS_RING_FLOOR")
    a.put("AS_SCORPION_BODY", 0, 1, -64)
    for k in range(4):
        a.put("AS_RING_LIP", yaw=90 * k)
        p = turn((0, 0, 40.6), 45 + 90 * k)
        a.put("AS_GATE_LOW" if k in (1, 2) else "AS_GATE", p[0], 0, p[2], 45 + 90 * k)
    a.put("AS_PLATE", 0, 1.8, 0)
    a.put("AS_OBELISK", -29, 1.6, -9, 60)
    a.put("AS_KHOPESH", 15, 1.6, -25, 25)
    a.put("AS_JARS", 26, 1.6, 2, -20)
    a.put("AS_ALTAR", -2, 1.6, 27)
    for x, z, yaw in ((14, 14, 45), (-14, 14, -45)):
        a.put("AS_SAW", x, 1.75, z, yaw)
    for x, z in ((9, -16), (-10, -16)):
        a.put("AS_SPIKE_TRAP", x, 1.3, z, 20)
    for x, z, yaw in ((-13, 52, 0), (13, 52, 180), (-55, 14, 40), (55, 14, 130)):
        a.drop("AS_SPEAR", x, z, yaw)
    for x, z in ((-22, 50), (22, 50)):
        a.drop("AS_BRAZIER", x, z)
    for x, z, yaw, size in ((-49, 8, 80, 1.2), (49, 6, 100, 1.2), (0, 49, 8, 1.1), (-22, -54, 20, 1.5), (22, -56, 160, 1.5), (-44, -66, 60, 1.3), (45, -70, 110, 1.4), (4, -96, 0, 1.6)):
        a.drop("AS_DRIFT", x, z, yaw, size)
    a.view("ring_far", (95, 48, 215), (0, 34, -20))
    a.view("ring_road", (4, 12, 112), (0, 34, 0))
    a.view("ring_gate", (50, 7, 60), (0, 28, -40))
    a.view("ring_in", (5, 7, 33), (0, 30, -40))
    a.view("ring_close", (4, 7.4, 8), (-22, 5, -16))
    a.view("ring_body", (40, 34, -98), (0, 14, -62))
    a.view("ring_head", (-10, 11, 2), (0, 17, -44))
    a.view("ring_top", (75, 100, 65), (0, 8, -16))
    a.view("ring_back", (-90, 34, -130), (0, 36, -50))


# ---------------------------------------------------------------- the climb
def strata(s, rows, seed, at=(0, 0)):
    """Standing rock in lying layers. rows are (bottom, top, radius, colour); hard ones overhang the soft."""
    rnd = np.random.default_rng(seed)
    for k, (y0, y1, r, color) in enumerate(rows):
        n = 11
        a, q = (np.arange(n) + rnd.uniform(-0.25, 0.25, n)) * 2 * math.pi / n, r * rnd.uniform(0.88, 1.08, n)
        ox, oz = at[0] + rnd.uniform(-0.5, 0.5), at[1] + rnd.uniform(-0.5, 0.5)
        cut = min(0.8, (y1 - y0) * 0.2)
        s.hull([(ox + math.cos(t) * v * e, y, oz + math.sin(t) * v * e) for t, v in zip(a, q) for y, e in ((y0, 0.93), (y0 + cut, 1), (y1 - cut, 1), (y1, 0.93))], color)
        for j in range(6 if y1 - y0 > 3.4 else 2):  # split-off slabs standing against it
            t, w = rnd.uniform(0, 6.28), r * rnd.uniform(0.3, 0.42)
            c, d = np.array((math.cos(t), 0, math.sin(t))), np.array((-math.sin(t), 0, math.cos(t)))
            m = np.array((ox, 0, oz)) + c * r * 0.88
            top = y1 - rnd.uniform(0.1, 0.35) * (y1 - y0)
            s.hull([m + d * u * w + c * v + (0, y, 0) for u, v, y in ((-1, 0, y0), (1, 0, y0), (-0.8, r * 0.17, y0), (0.8, r * 0.2, y0), (-0.7, r * 0.14, top), (0.8, r * 0.16, top - 0.7), (-0.8, -0.5, top), (0.9, -0.5, top))], color)
    return s


def layered(low, high, girth, seed):
    """Rows for strata(): the canyon's colours in uneven layers from low to high."""
    rnd, y, k, out = np.random.default_rng(seed), low, 0, []
    while y < high - 0.5:
        thick = (5.6, 2.0, 4.4, 6.4, 1.8, 3.6)[k % 6] * rnd.uniform(0.9, 1.15)
        top = high if high - y - thick < 1.4 else y + thick
        out.append((y, top + 0.15, girth((y + top) / 2) * (1.08 if thick < 2.6 else 0.97), LAYERS[k * 3 % 7]))
        y, k = top, k + 1
    return out


def tall(y):
    return 9.4 + 6.0 * max(0, 1 - y / 26) ** 1.5 + 2.6 * max(0, (y - 62) / 14)


def low(y):
    return 7.2 + 4.0 * max(0, 1 - y / 14) ** 1.5 + 1.6 * max(0, (y - 28) / 10)


def climb(kit):
    rows = layered(-4, 76, tall, 3)
    half = next(k for k, r in enumerate(rows) if r[0] > 34)
    def belt(s, y, r, n):
        """Bronze band with tiles and spikes, the mark of whoever climbed first."""
        hoop(s, (0, y, 0), (0, 1, 0), r, 2.2, 0.8, BRONZE, 18)
        for k in range(n):
            t = 2 * math.pi * k / n
            with s.at(math.cos(t) * (r + 0.7), y, math.sin(t) * (r + 0.7), 90 - math.degrees(t)):
                tile(s, 0, 0, 0, 1.0, (TURQUOISE, SAFFRON)[k % 2], 0.5) if k % 3 else tube(s, [(0, 0, 0), (0, 0.6, 3.4)], [1.0, 0], BRASS, 6)
        return s

    def rubble(s, r, n, seed):
        rnd = np.random.default_rng(seed)
        for k in range(n):
            t, q = 2 * math.pi * (k + rnd.uniform(0, 0.7)) / n, r * rnd.uniform(0.95, 1.25)
            s.rock((math.cos(t) * q, 0.1, math.sin(t) * q), rnd.uniform(2, 5.4, 3), LAYERS[k % 7], seed + k, 12)
        return s
    kit.mesh("AS_NEEDLE_FOOT", rubble(belt(strata(Work(), rows[:half], 1), 21.5, tall(21.5) * 1.08, 18), 15, 14, 60), seat="free")
    kit.mesh("AS_NEEDLE_TOP", belt(strata(Work(), rows[half:], 2), 70.5, tall(70.5) * 1.08, 18), seat="free")
    kit.mesh("AS_NEEDLE_SMALL", rubble(strata(Work(), layered(-4, 39, low, 9), 5), 11, 9, 90), seat="free")

    s, rnd = Work(), np.random.default_rng(7)  # shelf: a hard layer that juts out. Top middle at the origin, rock behind at -Z
    s.hull([(x, y, z) for x, z in ((-4.7, -5), (4.7, -5), (5.0, 0.6), (3.0, 3.9), (-2.2, 4.3), (-4.9, 1.4)) for y in (-1.5, -0.3)] + [(x * 0.95, 0, z * 0.95) for x, z in ((-4.7, -5), (4.7, -5), (5.0, 0.6), (3.0, 3.9), (-2.2, 4.3), (-4.9, 1.4))], 0xD3A975)
    s.hull([(x, y, z) for x, y, z in ((-4, -1.4, -5), (4, -1.4, -5), (3.8, -1.4, 0.4), (-3.4, -1.4, 1.6), (-2.6, -4.6, -5), (2.8, -4.2, -5), (2.4, -3.4, -2.4), (-2, -3.6, -2))], RUST)
    s.hull([(x, y, z) for x, y, z in ((-2.4, -4, -5), (2.2, -4, -5), (1.8, -4, -2.8), (-1.6, -4, -2.8), (0, -8.4, -5))], FLAME_STONE)
    for x in (-3.2, 2.6):
        tube(s, [(x, -1.0, 2.6), (x * 1.05, -0.6, 5.0), (x * 1.05, 1.2, 6.4)], [0.75, 0.6, 0], BRONZE, 5)
    s.box((0.2, 0.03, -0.6), (5.4, 0.12, 5), CRIMSON, 4)  # worn mat
    s.box((0.2, 0.06, -0.6), (4.2, 0.12, 3.8), SAFFRON_DARK, 4)
    kit.mesh("AS_SHELF", s, seat="free")
    s = Work()
    for x in (-2.8, 2.8):
        tube(s, [(x, -1.6, -5), (x, -2.0, 0), (x, -1.9, 3.2)], [1.0, 0.8, 0.5], BRONZE, 6)
    kit.mesh("AS_CRUMBLE", s, seat="free")
    s = Work()
    for pts, c in ((((-4.6, -4.2), (-0.8, -4.2), (0.3, 0.1), (-4.5, 0.9)), 0xCFA470), (((-0.6, -4.2), (4.5, -4.2), (4.8, 0.5), (0.5, 0.1)), 0xBE7A47), (((-4.4, 1.1), (0.2, 0.3), (0.8, 3.9), (-3.4, 4.0)), 0xBC7341), (((0.6, 0.3), (4.7, 0.8), (3.8, 3.9), (1.1, 4.1)), 0xD3A975)):
        s.hull([(x, y, z) for x, z in pts for y in (-1.3, -0.15)] + [(x * 0.96, 0, z * 0.96) for x, z in pts], c)
    kit.mesh("AS_CRUMBLE_SLAB", s, seat="free")
    kit.fit("AS_CRUMBLE", "AS_CRUMBLE_SLAB")
    kit.show("AS_CRUMBLE", "FALLS", (0, 0, 0), (9, 4, 8), kind="hazard")

    s = Work()  # hanging carpet to stand on, turning about the cable it hangs from
    for x in (-3.6, 3.6):
        for z in (-3, 3):
            tube(s, [(x * 0.18, 0, z * 0.1), (x, -9, z * 0.8), (x, -13.2, z)], [0.26, 0.24, 0.24], 0xB79A68, 4)
    block(s, (0, -13.7, 0), (8.6, 0.5, 7.4), WOOD, 0.15)
    for i in range(6):
        for j in range(5):
            e = abs(i - 2.5) / 2.5 + abs(j - 2) / 2
            s.box((-3.75 + i * 1.5, -13.35, -3.2 + j * 1.6), (1.5, 0.3, 1.6), CRIMSON if i in (0, 5) or j in (0, 4) else SAFFRON if e < 0.6 else TURQUOISE_DARK)
    for x in (-1, 1):
        for k in range(6):
            s.hull([(x * u, y, -3.6 + k * 1.44 + w) for u, y, w in ((4.5, -13.3, -0.4), (4.5, -13.3, 0.4), (4.8, -13.3, 0), (4.9, -15.2, 0))], SAFFRON)
    hoop(s, (0, 0, 0), (1, 0, 0), 0.7, 0.9, 0.4, BRONZE, 8)
    kit.mesh("AS_CARPET", s, anim="Sway", seat="free")
    kit.show("AS_CARPET", "SWINGS", (0, -13.2, 0), (9, 5, 8), kind="hazard")

    s = Work()  # awning that throws you: bronze arms, sprung cloth of its own
    for x in (-1, 1):
        tube(s, [(x * 4.4, -3.4, -5.4), (x * 5.4, -1.4, 0), (x * 5.0, 0.6, 5.2), (x * 4.6, 3.2, 6.6)], [1.0, 0.85, 0.65, 0], BRONZE, 6)
        s.beam((x * 4.6, -9, -5.4), (x * 5.2, -1.6, 0.4), 0.9, WOOD)
    s.beam((-5, 0.4, 5), (5, 0.4, 5), 0.8, BRASS, 6)
    s.beam((-5, 0.2, -4.4), (5, 0.2, -4.4), 0.8, BRASS, 6)
    kit.mesh("AS_AWNING", s, seat="free")
    s = Work()
    drape(s, (-4.8, 0.5, -4.4), (4.8, 0.5, -4.4), (4.8, 0.7, 5), (-4.8, 0.7, 5), (SAFFRON, CREAM), 7, 5, 1.0, 0.1, (0, -1, 0), 0.25, SAFFRON_DARK, 0)
    kit.mesh("AS_AWNING_CLOTH", s, anim="Float", seat="free")
    kit.fit("AS_AWNING", "AS_AWNING_CLOTH")
    kit.show("AS_AWNING", "LAUNCH", (0, 0.4, 0.3), (9, 6, 9), kind="launch")

    s = Work()  # turning collar round the needle: three wings to ride
    s.ring((0, -0.8, 0), 11.8, 1.6, BRONZE, 18, wide=2.0)
    s.ring((0, -0.8, 0), 12.9, 0.7, BRASS, 18, wide=1.0)
    for k in range(3):
        with s.at(yaw=120 * k):
            s.hull([(x * w, y, z) for x in (-1, 1) for y in (-1.0, 0) for w, z in ((4.4, 12.4), (5.4, 15), (4.6, 20), (2.0, 22))], (CREAM, 0xD3A975, SHADE)[k])
            s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((2.8, 0.14, 14), (3.2, 0.14, 18.6), (2.8, -0.1, 14), (3.2, -0.1, 18.6))], TURQUOISE)
            for x in (-1, 1):
                tube(s, [(x * 3.4, -1.2, 11.6), (x * 4.2, -1.6, 17), (x * 2.6, -0.6, 23.6)], [0.95, 0.8, 0], BRONZE, 6)
        with s.at(yaw=120 * k + 60):
            tube(s, [(0, -0.8, 12.6), (0, -0.4, 15.6), (0, 0.8, 18)], [1.3, 0.9, 0], BRONZE, 6)
    kit.mesh("AS_COLLAR", s, anim="Spin", seat="free")
    kit.show("AS_COLLAR", "TURNS", (0, 0, 0), (46, 4, 46), kind="hazard")

    s = Work()  # lion mask that spits sand
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.6, 3.2, -1.6), (3.8, -2.4, -1.6), (2.4, 3.0, 1.2), (2.6, -1.6, 1.4), (1.3, 1.4, 2.8), (1.6, -0.4, 3.0))], 0xCFA470)
    for k in range(9):
        t = math.radians(-20 + k * 27.5)
        c, d = math.cos(t), math.sin(t)
        s.hull([(c * 3 + d * e, d * 3 - c * e, z) for e in (-1.1, 1.1) for z in (-1.4, 0.8)] + [(c * 5.6, d * 5.4, 0.2)], (RUST, FLAME_STONE)[k % 2])
    for x in (-1, 1):
        tile(s, x * 1.5, 1.5, 1.95, 0.6, TURQUOISE, 0.4)
        tube(s, [(x * 1.2, -0.5, 2.6), (x * 1.1, -2.4, 3.2)], [0.45, 0], BONE, 5)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((1.5, -0.6, 2.0), (1.4, -2.2, 1.6), (1.4, -0.6, 3.1), (1.2, -2.2, 2.4))], DARK)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((1.7, -2.2, 0), (1.5, -3.4, 0), (1.4, -2.3, 3.0), (1.1, -3.1, 2.6))], 0xCFA470)
    kit.mesh("AS_LION", s, seat="free")
    s, rnd = Work(), np.random.default_rng(4)
    for k in range(5):
        t = k * 1.256
        tube(s, [(math.cos(t) * 0.5, -1.4 + math.sin(t) * 0.4, 2.4), (math.cos(t) * 0.9, -1.4 + math.sin(t) * 0.8, 6), (math.cos(t) * 1.6, -2.4 + math.sin(t) * 1.2, 9.5), (math.cos(t) * 2.2, -4.6 + math.sin(t), 12.5)], [0.5, 0.75, 0.8, 0], SAND[k % 3], 5)
    kit.mesh("AS_LION_SAND", s, solid=False, anim="Float", effect="Mist", emit=(0, -2, 8))
    kit.fit("AS_LION", "AS_LION_SAND")
    kit.show("AS_LION", "BLAST", (0, -5, 7), (5, 6, 10), kind="hazard")

    s = Work()  # kiosk on the summit, origin on its floor
    s.lathe([(13.4, -2.6), (13.8, -1.2), (13.2, 0)], (RUST, CREAM), 14)
    for k in range(12):
        a = 2 * math.pi * k / 12
        if k in (3, 4, 5):  # open where the awning throws you up
            continue
        s.hull([(math.cos(a + e * 0.17) * q, y, math.sin(a + e * 0.17) * q) for e in (-1, 1) for q in (11.8, 13) for y in (-0.2, 1.6)] + [(math.cos(a) * 12.8, 3.8, math.sin(a) * 12.8)], (FLAME_STONE, RUST)[k % 2])
    for x in (-1, 1):
        for z in (-1, 1):
            block(s, (x * 5, 0.6, z * 5), (2.8, 2, 2.8), CLAY, 0.4, 45)
            tube(s, [(x * 5, 1, z * 5), (x * 5.2, 5, z * 5.2), (x * 5, 10, z * 5)], [1.0, 0.8, 1.1], CREAM, 8)
            tube(s, [(x * 5.6, 11, z * 5.6), (x * 8, 12.6, z * 8), (x * 8.8, 15.6, z * 8.8)], [1.1, 0.8, 0], BRONZE, 6)
    s.lathe([(7.0, 9.8), (7.9, 10.4), (7.9, 11.8), (7.0, 12.4)], (CLAY, TURQUOISE_DARK, CREAM), 16)
    s.lathe([(6.4, 12.2), (7.0, 13.6), (6.8, 15.4), (5.4, 17.6), (3.2, 19.4), (1.2, 21), (0.5, 23)], (TURQUOISE, TURQUOISE_DARK, TURQUOISE, TURQUOISE_DARK, TURQUOISE, BRASS), 16)
    s.lathe([(0.9, 22.4), (1.2, 23.4), (0.4, 24.2), (0.02, 28)], BRASS, 7)
    for x in (-1, 1):  # cradle for the sun
        s.hull([(x * u, y, -9 + w) for w in (-1.4, 1.4) for u, y in ((1.6, -1), (7, -1), (1.6, 5), (3.4, 7))], RUST)
    kit.mesh("AS_SUMMIT", s, seat="free")
    s = Work()  # the turning sun, axle at the origin
    s.ring((0, 0, 0), 11, 2.2, BRONZE, 24, "z", wide=1.6)
    s.ring((0, 0, 0), 8.4, 0.8, BRASS, 20, "z", wide=1.2)
    s.lathe([(4.2, -0.9), (4.6, 0), (3.4, 0.9), (1.2, 1.7), (0.02, 2)], (BRONZE, BRASS, TURQUOISE, SAFFRON), 14)
    s.verts = [(x, -z, y) if i >= len(s.verts) - 70 else (x, y, z) for i, (x, y, z) in enumerate(s.verts)]
    for k in range(16):
        a, far, w = 2 * math.pi * k / 16, (18.5, 15)[k % 2], (0.13, 0.1)[k % 2]
        s.hull([(math.cos(a + e) * r, math.sin(a + e) * r, z) for e, r in ((-w, 11.8), (w, 11.8), (0, 12.6)) for z in (-0.6, 0.6)] + [(math.cos(a + 0.06) * far, math.sin(a + 0.06) * far, 0)], (BRASS, SAFFRON)[k % 2])
        if k % 2:
            s.beam((math.cos(a) * 4, math.sin(a) * 4, 0), (math.cos(a) * 10.4, math.sin(a) * 10.4, 0), 0.8, BRASS)
    kit.mesh("AS_SUN", s, anim="Roll", seat="free")
    kit.fit("AS_SUMMIT", "AS_SUN", (0, 17, -9))
    kit.fit("AS_SUMMIT", "AS_PLINTH")

    s = Work()  # cable between the needles, along +X from the origin
    chain(s, (0, 0, 0), (36, -6, 0), 2.2, BRONZE, 2.0)
    kit.mesh("AS_CABLE", s, solid=False, seat="free")
    s = Work()  # mast that holds its low end
    tube(s, [(0, -3, 0), (0.4, 9, 0), (0, 19, 0)], [1.3, 1.1, 0.8], WOOD, 7)
    s.lathe([(2.6, -0.8), (2.2, 0.6), (1.4, 1.0)], RUST, 8)
    for a in (40, 160, 280):
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube(s, [(c * 5.6, 0, d * 5.6), (0, 15, 0)], [0.24, 0.24], 0xB79A68, 4)
    tube(s, [(0, 18, 0), (0, 21, 0), (0, 25, 0)], [1.1, 0.8, 0], BRASS, 7)
    kit.mesh("AS_MAST", s, seat="free")
    s = Work()  # long hanging for the rock face, blank field; origin at its rod
    tone = lambda i, j: TURQUOISE_DARK if j in (0, 9) or i in (0, 4) else CREAM if 3 <= j <= 5 and i == 2 else (SAFFRON, SAFFRON_DARK)[j % 2]  # noqa: E731
    drape(s, (-4, 0, 0), (4, 0, 0), (3.6, -25, 1.0), (-3.6, -25, 1.0), tone, 5, 10, 0.8, 0.5, (0, 0, 1), 0.3)
    s.hull([(x, y, 1.0 + d) for x, y in ((-3.6, -24.8), (3.6, -24.8), (0, -30.5)) for d in (0, 0.35)], TURQUOISE_DARK)
    s.beam((-5, 0.2, 0.1), (5, 0.2, 0.1), 0.9, BRONZE, 6)
    kit.mesh("AS_HANGING", s, solid=False, anim="Sway")
    s = Work()  # first steps: fallen slabs
    for x, y, z, w, h, d, yaw, c in ((0, 0.6, 0, 9, 9, 8, 8, 0xBE7A47), (7.2, -0.8, 2.4, 7, 6, 7, -14, 0xCFA470), (12.4, -1.4, 5, 5.4, 4.4, 5, 20, RUST)):
        block(s, (x, y, z), (w, h, d), c, 1.0, yaw)
    for k in range(6):
        s.rock((-5 + k * 4, 0, 6.6 + k % 3), (3.2, 2.4, 2.8), LAYERS[k], 260 + k, 10)
    kit.mesh("AS_RUBBLE_STEPS", s, seat="free")
    for k in range(4):
        kit.show("AS_RUBBLE_STEPS", f"SPAWN_{k + 1}", (0 + k * 5, 0, 15), (4, 6, 4), kind="spawn", yaw=180)

    a = Spot(kit, "Sunscar", "climb", -104)  # faces the road
    big, small = np.array((-10, 0, -12.0)), np.array((24, 0, 14.0))

    def on(needle, mesh, h, angle, out, y=None):
        """Hang a piece on a needle: angle runs round it from +X towards +Z, out is studs past its girth."""
        t, r = math.radians(angle), (tall if needle is big else low)(h) + out
        a.put(mesh, needle[0] + math.cos(t) * r, h if y is None else y, needle[2] + math.sin(t) * r, 90 - angle)
    a.put("AS_NEEDLE_FOOT", *big)
    a.put("AS_NEEDLE_TOP", *big)
    a.put("AS_NEEDLE_SMALL", *small, 40)
    on(small, "AS_RUBBLE_STEPS", 0, 118, 4.6)
    for k, h in enumerate((10, 15, 20, 25, 30, 35)):
        on(small, ("AS_SHELF", "AS_SHELF", "AS_CRUMBLE", "AS_SHELF", "AS_SHELF", "AS_CRUMBLE")[k], h, 66 - 47 * k, 3.6)
    across = big - small
    way = math.degrees(math.atan2(across[2], across[0]))
    a.put("AS_MAST", small[0] + 2, 38.8, small[2] + 2)
    a.put("AS_CABLE", small[0] + 2, 57, small[2] + 2, -way)
    a.put("AS_SPEAR", *(small + (-2, 39.6, 4)), 30, 0.7)
    for t, y in ((14.5, 54), (24, 56)):
        p = small + (2, 0, 2) + unit(across) * t
        a.put("AS_CARPET", p[0], y, p[2], -way)
    back = way + 180
    for h, d in ((45, 0), (50, 45), (62, 72)):
        on(big, "AS_SHELF", h, back + d, 3.6)
    a.put("AS_COLLAR", big[0], 55.5, big[2], 20)
    on(big, "AS_AWNING", 66, back + 118, 4.6)
    for h, d in ((49.5, 22), (65.5, 94)):
        on(big, "AS_LION", h, back + d, 0.2)
    a.put("AS_SUMMIT", big[0], 77.5, big[2])
    for t in (48, 146):
        on(big, "AS_HANGING", 47, t, 1.2)
    a.put("AS_LION", big[0], 34, big[2] + tall(34) - 0.6, 0, 2.0)  # the great mask over the way in
    a.put("AS_PLATE", 12, 0.1, 40)
    for x, z, yaw in ((-26, 22, 20), (2, 38, 0), (42, 34, 160)):
        a.drop("AS_SPEAR", x, z, yaw)
    for x, z in ((20, 42), (2, 30)):
        a.drop("AS_BRAZIER", x, z)
    a.put("AS_JARS", -30, 0.2, 10, 30, 0.8)
    for x, z, yaw, size in ((-27, -10, 85, 1.1), (-6, -29, 10, 1.2), (34, 4, 120, 1.0)):
        a.drop("AS_DRIFT", x, z, yaw, size)
    a.view("climb_far", (60, 24, 250), (0, 46, 0))
    a.view("climb_front", (-22, 7, 62), (2, 46, 0))
    a.view("climb_back", (40, 46, -84), (4, 44, 0))
    a.view("climb_foot", (44, 7, 46), (20, 20, 10))
    a.view("climb_carpets", (34, 56, -14), (4, 44, -2))
    a.view("climb_route", (58, 30, -8), (22, 22, 14))
    a.view("climb_collar", (-40, 66, 20), (-10, 56, -12))
    a.view("climb_top", (-44, 92, 14), (-10, 74, -12))


# ---------------------------------------------------------------- the run
def run(kit):
    s = Work()  # one length of the serpent: a backbone and its two ribs, standing on the ground
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.4, 31, -6), (3.6, 34, -5), (4.4, 32, 0), (3.2, 31, 6), (3.4, 34, 5), (2.2, 28.6, -5), (2.2, 28.6, 5), (1.6, 36, 0))], BONE)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.9, 34, -4), (0.9, 34, 3), (0.5, 41, -6), (0.4, 41.5, -3))], BONE_DARK)
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u, y, z in ((3, 33.5, -3), (3, 33.5, 3), (3, 31, 0), (8.4, 35.4, -4.4), (8.0, 34.4, -2.6))], BONE_DARK)
        tube(s, [(x * 2.6, 31.4, 0), (x * 10.5, 32, 0.8), (x * 18, 26, 1.4), (x * 21, 15, 0.6), (x * 19.4, 5, -1.6), (x * 16, -4, -4)], [2.4, 2.2, 2.1, 1.9, 1.6, 1.0], BONE, 8)
        tube(s, [(x * 15, 30, 1.2), (x * 18.6, 33, 2.4), (x * 20.6, 38, 2)], [1.3, 0.9, 0], BONE_DARK, 6)
    kit.mesh("AS_RIBS", s, seat="free")
    s = Work()  # the same with one rib snapped short
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((3.4, 31, -6), (3.6, 34, -5), (4.4, 32, 0), (3.2, 31, 6), (3.4, 34, 5), (2.2, 28.6, -5), (2.2, 28.6, 5), (1.6, 36, 0))], BONE_DARK)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.9, 34, -4), (0.9, 34, 3), (0.5, 38, -5), (0.4, 37, -2))], BONE)
    tube(s, [(2.6, 31.4, 0), (10.5, 32, 0.8), (18, 26, 1.4), (21, 15, 0.6), (19.4, 5, -1.6), (16, -4, -4)], [2.4, 2.2, 2.1, 1.9, 1.6, 1.0], BONE, 8)
    tube(s, [(-2.6, 31.4, 0), (-10.5, 32, 0.8), (-16, 28, 1.3), (-17.6, 25, 0.6)], [2.4, 2.2, 1.9, 0.3], BONE, 8)
    tube(s, [(-20.4, 9, 1), (-19.4, 4, -0.6), (-16, -4, -4)], [0.4, 1.7, 1.0], BONE, 8)
    tube(s, [(-29, 0.2, 7), (-24, 1.6, 2), (-20.4, 0.8, -4)], [0.5, 1.8, 0.8], BONE_DARK, 7)
    kit.mesh("AS_RIBS_BROKEN", s, seat="free")
    s = Work()  # tail bone, origin at its middle
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((2.6, 0, -5), (2.8, 2.4, -4), (3.4, 1, 0), (2.6, 0, 5), (2.8, 2.4, 4), (1.6, -2.4, -4), (1.6, -2.4, 4))], BONE)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.8, 2, -3), (0.8, 2, 3), (0.4, 7.4, -5))], BONE_DARK)
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u, y, z in ((2.6, 1.8, -2), (2.6, 1.8, 2), (2.6, 0, 0), (8, 0.6, -3.4))], BONE_DARK)
    kit.mesh("AS_VERTEBRA", s, seat="free")

    s = Work()  # skull, jaws along +Z, open enough to run through. Origin on the ground under the back of the head
    s.hull([(x * u, y, z) for x in (-1, 1) for u, y, z in ((9, 19, -5), (10, 30, -5), (14.6, 19, 8), (12.4, 33.5, 5), (13, 18.4, 18), (10.4, 31.5, 17), (4, 36, 2), (3.4, 35, 14))], BONE)
    s.hull([(x * u, y, z) for x in (-1, 1) for u, y, z in ((12.6, 18.4, 17), (9.6, 30.5, 17), (11.4, 18, 30), (7.4, 25.5, 31), (8.6, 18.6, 40), (5.4, 22.8, 40.5), (2.4, 32.4, 18), (2, 27, 31))], BONE)
    s.hull([(x * u, y, z) for x in (-1, 1) for u, y, z in ((3, 34.4, 4), (2.6, 33.4, 16), (1.4, 28, 32), (1, 36.6, 6), (0.8, 34.6, 17), (0.6, 24.6, 40))], BONE_DARK)
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u, y, z in ((11.6, 31.5, 4), (9.8, 31, 20), (15.6, 30, 5), (13.8, 28, 21), (12, 34.6, 6), (10.4, 32.6, 19), (15, 33, 3))], BONE_DARK)  # brow
        s.rock((x * 12.6, 25.6, 13), (6.4, 6.6, 9), DARK, 5, 18)  # socket
        s.hull([(x * u, y, z) for u, y, z in ((15.6, 20.6, 3), (14.2, 19.4, 22), (16.2, 18, 6), (14.6, 17.4, 22), (13.6, 21.6, 22), (14.4, 23, 3))], BONE_DARK)  # cheek
        s.rock((x * 6.2, 23.4, 37.4), (2.4, 3, 4.6), DARK, 6, 12)
        tube(s, [(x * 11.5, 31, -1), (x * 18, 35, -7), (x * 23, 43, -10), (x * 23, 53, -8), (x * 19, 60, -3)], [3.4, 3.1, 2.4, 1.4, 0], BRONZE, 9)
        for t, r in (((x * 14.4, 32.8, -3.8), 3.5), ((x * 19.8, 38, -8.2), 3.0)):
            hoop(s, t, (x * 0.8, 0.62, -0.5), r, 1.6, 0.6, BRASS, 9)
        tube(s, [(x * 13.6, 26, -3), (x * 19, 24, -9), (x * 23, 25.6, -15)], [2.2, 1.5, 0], BONE_DARK, 7)
        for k, (z, u, h) in enumerate(((21, 11.8, 5), (25.4, 11.2, 6.5), (29.6, 10.6, 5.4), (33.8, 9.6, 8), (38, 7.8, 11))):  # upper teeth
            tube(s, [(x * u, 19, z), (x * (u + 0.7), 19 - h * 0.55, z + 0.8), (x * (u - 0.2), 19 - h, z - 0.4)], [1.6, 1.15, 0], (CREAM, BONE)[k % 2], 6)
    tube(s, [(0, 20, 38), (0, 17, 41), (0, 13.6, 41)], [1.6, 1.1, 0], CREAM, 6)
    kit.mesh("AS_SKULL", s, seat="free")
    s = Work()  # lower jaw: two blades of bone along the way out
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u, y, z in ((11.6, -4, -2), (15.4, -4, -2), (12, 12, -4), (14.6, 12, -4), (12.6, 17.6, 1), (14, 17.6, 1), (12, 6, 10), (15.2, 6, 10), (11.8, -4, 12), (15.6, -4, 12))], BONE)
        s.hull([(x * u, y, z) for u, y, z in ((11.8, -4, 9), (15.4, -4, 9), (12, 6, 9), (15, 6, 9), (10.4, -4, 34), (14, -4, 34), (10.8, 3.6, 34), (13.4, 3.6, 34))], BONE)
        s.hull([(x * u, y, z) for u, y, z in ((10.2, -4, 33), (14, -4, 33), (10.6, 3.8, 33), (13.4, 3.8, 33), (8.2, -4, 43), (10.4, -4, 43.6), (8.8, 4.8, 43), (9.8, 4.6, 43.4))], BONE_DARK)
        for k, (z, u, h) in enumerate(((15, 13.4, 5), (20, 13, 6), (25, 12.6, 5), (30, 12.2, 7), (35, 11.6, 6), (41, 9.6, 11))):
            tube(s, [(x * u, 2.6, z), (x * (u + 1), 3 + h * 0.55, z + 0.4), (x * (u + 0.2), 3.4 + h, z - 0.8)], [1.6, 1.15, 0], (BONE, CREAM)[k % 2], 6)
    kit.mesh("AS_JAW", s, anim="Static", seat="free")
    s = Work()
    for x in (-1, 1):
        s.rock((x * 15.0, 25.8, 13.6), (3.0, 3.6, 4.2), SAFFRON, 8, 12)
    kit.mesh("AS_SKULL_EYES_GLOW", s, solid=False, anim="Pulse", effect="Embers")
    kit.fit("AS_SKULL", "AS_JAW")
    kit.fit("AS_SKULL", "AS_SKULL_EYES_GLOW")
    kit.show("AS_SKULL", "FINISH", (0, 0, 40), (18, 16, 4), kind="trigger")

    s, rnd = Work(), np.random.default_rng(12)  # causeway block, 14 by 13, top middle at the origin
    for y0, y1, g, c in ((-14, -9, 0.9, RUST), (-9.1, -5.2, 0.4, CLAY), (-5.3, -1.3, 0, 0xBE7A47)):
        for x in (-1, 1):
            for z in (-1, 1):
                block(s, (x * 3.4, (y0 + y1) / 2, z * 3.2), (6.7 + g, y1 - y0, 6.3 + g), c if (x * z > 0) else ROSE, 0.45)
    for i in range(4):
        for j in range(4):
            if (i, j) in ((0, 3), (3, 0)):
                continue
            block(s, (-5.3 + i * 3.55, -0.65 + rnd.uniform(-0.06, 0), -4.9 + j * 3.25), (3.45, 1.3, 3.15), (CREAM, SHADE, STONES[2], STONES[0])[rnd.integers(4)], 0.22)
    for x in (-1, 1):
        for z in (-4, 0, 4):
            s.hull([(x * u, y, z + w) for u, y, w in ((6.6, -2.2, 0), (6.6, -4.6, 0), (6.6, -3.4, 1.4), (6.6, -3.4, -1.4), (7.4, -3.4, 0))], TURQUOISE)
        block(s, (x * 6.6, 0.3, -x * 4.4), (1.8, 2.8, 3.4), FLAME_STONE, 0.4)
    s.rock((-6.4, -12, 7.4), (5, 5, 5), RUST, 3, 12)
    s.rock((6.4, -12, -7.4), (6, 5, 4), CLAY, 4, 12)
    kit.mesh("AS_CAUSEWAY", s, seat="free")
    s = Work()  # steps, low edge at the origin, rising 6 over 12
    for k in range(6):
        block(s, (0, k + 0.5 - 2, 1 + k * 2 + 0.6), (13.6 - (k % 2) * 0.6, 5, 3.4), (CREAM, STONES[2], SHADE)[k % 3], 0.25)
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u in (6.6, 8.6) for y, z in ((-3, -0.6), (1.4, -0.6), (7.4, 12), (-3, 12.4))], RUST)
    kit.mesh("AS_STEPS", s, seat="free")

    s = Work()  # great swinging axe, origin where it hangs
    tube(s, [(0, 0.8, 0), (0, -8, 0), (0, -17, 0)], [0.8, 0.75, 0.9], BRONZE, 7)
    hoop(s, (0, 0, 0), (0, 0, 1), 1.0, 1.6, 0.6, BRASS, 9)
    for y in (-6, -13):
        hoop(s, (0, y, 0), (0, 1, 0), 0.8, 1.2, 0.5, BRASS, 8)
    block(s, (0, -17, 0), (3.6, 3.4, 2.6), BRONZE, 0.6)
    t = np.radians(np.linspace(-68, 68, 9))
    blade(s, [(math.sin(v) * 5.2, -13.2 - math.cos(v) * 4.6, 0) for v in t], [(math.sin(v), -math.cos(v), 0) for v in t], [0.4, 2.6, 4.0, 4.8, 5.0, 4.8, 4.0, 2.6, 0.4], 1.2, BRONZE, EDGE, DARK)
    for x in (-1, 1):
        tube(s, [(x * 1.4, -16.4, 0), (x * 4.4, -14.6, 0), (x * 5.4, -11.4, 0)], [1.0, 0.75, 0], BRASS, 6)
    kit.mesh("AS_AXE", s, solid=False, anim="Sway", seat="free")
    kit.show("AS_AXE", "SWING", (0, -24, 0), (22, 14, 4), kind="hazard")

    s = Work()  # pillar whose cap gives way, top at the origin
    for y0, y1, r, c in ((-16, -9, 3.6, RUST), (-9.2, -5.2, 2.9, 0xCFA470), (-5.4, -1.2, 2.6, FLAME_STONE)):
        s.lathe([(r * 0.95, y0), (r, y0 + 0.5), (r * 0.94, y1 - 0.5), (r * 0.86, y1)], c, 9, twist=0.15)
    s.lathe([(2.8, -3.6), (3.1, -3.2), (2.8, -2.8)], TURQUOISE, 9)
    for k in range(3):
        s.rock((math.cos(k * 2.1) * 4, -8.6, math.sin(k * 2.1) * 4), (3, 2.4, 2.6), (CLAY, ROSE)[k % 2], 20 + k, 10)
    kit.mesh("AS_PILLAR", s, seat="free")
    s = Work()
    for k in range(5):
        a0, a1 = 2 * math.pi * (k + 0.02) / 5, 2 * math.pi * (k + 0.98) / 5
        s.hull([(math.cos(a) * r, y, math.sin(a) * r) for a in (a0, (a0 + a1) / 2, a1) for r, y in ((0.15, -1.3), (0.15, 0), (3.5, -1.3), (3.9, -0.8), (3.6, 0))], (CREAM, SHADE, STONES[2])[k % 3])
    kit.mesh("AS_PILLAR_CAP", s, seat="free")
    kit.fit("AS_PILLAR", "AS_PILLAR_CAP")
    kit.show("AS_PILLAR", "FALLS", (0, 0, 0), (7.4, 4, 7.4), kind="hazard")

    s = Work()  # socket for a spiked drum
    s.lathe([(2.9, -0.4), (2.9, 0.4), (2.2, 0.8)], (RUST, BRASS), 10)
    kit.mesh("AS_SPINNER", s, seat="free")
    s = Work()
    s.lathe([(1.4, 0), (1.7, 0.6), (1.5, 1.2), (1.5, 6), (1.8, 6.6), (1.3, 7.4), (0.02, 10)], (BRONZE, BRASS, CLAY, BRASS, BRONZE, BRASS), 9)
    for j, y in enumerate((1.9, 3.6, 5.3)):
        for k in range(5):
            a = 2 * math.pi * (k + j * 0.33) / 5
            tube(s, [(math.cos(a) * 1.2, y, math.sin(a) * 1.2), (math.cos(a) * 4.0, y, math.sin(a) * 4.0)], [0.6, 0], BRONZE, 5)
    kit.mesh("AS_SPINNER_DRUM", s, anim="Spin", seat="free")
    kit.fit("AS_SPINNER", "AS_SPINNER_DRUM", (0, 0.6, 0))
    kit.show("AS_SPINNER", "SPIKES", (0, 0.6, 0), (8, 8, 8), kind="hazard")

    s = Work()  # scarab springboard; its wing cases are what throw you
    s.lathe([(5.8, -1.6), (6.0, -0.4), (5.2, 0.3)], (BRONZE, BRASS), 14)
    s.hull([(x * u, y, z) for x in (-1, 1) for u, y, z in ((2.6, 0, 5.6), (3.4, 0, 3.4), (2.0, 2.4, 4.0), (1.4, 0.4, 7.4))], TURQUOISE_DARK)
    for x in (-1, 1):
        tube(s, [(x * 1.4, 0.8, 6.6), (x * 2.8, 1.4, 9.0), (x * 1.0, 2.0, 10.4)], [0.8, 0.6, 0], BRONZE, 6)
        for z in (-3, 0, 3):
            tube(s, [(x * 4.4, 0.4, z), (x * 7.0, 1.6, z * 1.3), (x * 8.4, -1.4, z * 1.6)], [0.7, 0.55, 0.15], BRONZE, 5)
    kit.mesh("AS_SCARAB", s, seat="free")
    s = Work()
    for x in (-1, 1):
        s.hull([(x * u, y, z) for u, y, z in ((0.1, 0.2, 3.4), (3.6, 0.2, 3.0), (4.6, 0.2, 0), (3.4, 0.2, -3.6), (0.1, 0.2, -5.2), (0.1, 1.3, 2.8), (2.8, 1.3, 2.2), (3.4, 1.2, -0.4), (2.4, 1.1, -3), (0.1, 1.2, -4.2))], (TURQUOISE, 0x468C82)[x > 0])
        s.hull([(x * u, y, z) for u, z in ((0.7, 1.8), (2.4, 0.6), (0.7, -2.8)) for y in (1.1, 1.45)], SAFFRON)
    kit.mesh("AS_SCARAB_WINGS", s, anim="Float", seat="free")
    kit.fit("AS_SCARAB", "AS_SCARAB_WINGS", (0, 0.3, 0))
    kit.show("AS_SCARAB", "LAUNCH", (0, 1.6, -0.6), (9, 6, 9), kind="launch")

    s = Work()  # channel a boulder rolls across in, side to side
    for z in (-1, 1):
        block(s, (0, 0.2, z * 3.4), (20, 1.8, 1.4), RUST, 0.35)
    for x in (-1, 1):
        for z in (-1, 1):
            s.hull([(x * 11 + e, y, z * 4.8 + f * w) for e in (-1.6, 1.6) for f in (-1, 1) for y, w in ((-9, 1.8), (7, 1.0))], (CREAM, ROSE)[z > 0])
            tube(s, [(x * 11, 6.6, z * 4.8), (x * 12.4, 9.6, z * 5.2), (x * 11.6, 13, z * 4.4)], [1.2, 0.9, 0], BRONZE, 6)
        block(s, (x * 11, -0.4, 0), (3, 2.6, 8), CLAY, 0.4)
    kit.mesh("AS_CHANNEL", s, seat="free")
    s = Work()
    s.rock((0, 0, 0), (10.4, 10.4, 9), FLAME_STONE, 12, 44)
    s.ring((0, 0, 0), 4.7, 1.2, BRONZE, 14, "z", wide=1.6)
    for k in range(7):
        a = 2 * math.pi * k / 7
        tube(s, [(math.cos(a) * 4.8, math.sin(a) * 4.8, 0), (math.cos(a) * 6.4, math.sin(a) * 6.4, 0)], [0.8, 0], BRASS, 5)
    kit.mesh("AS_BOULDER", s, solid=False, anim="Roll")
    kit.fit("AS_CHANNEL", "AS_BOULDER", (-4.4, 5.8, 0))
    kit.show("AS_CHANNEL", "BOULDER", (0, 0, 0), (20, 12, 8), kind="hazard")

    s = Work()  # starting mat
    block(s, (0, -0.6, 0), (15, 1.6, 6), RUST, 0.4)
    s.box((0, 0.25, 0), (13.6, 0.2, 4.8), CRIMSON)
    for k in range(4):
        s.box((-5.1 + k * 3.4, 0.32, 0), (2.8, 0.2, 3.6), (SAFFRON, TURQUOISE)[k % 2])
    kit.mesh("AS_START_MAT", s, seat="free")
    for k in range(4):
        kit.show("AS_START_MAT", f"SPAWN_{k + 1}", (-5.1 + k * 3.4, 0.4, 0), (3, 6, 3), kind="spawn")

    a = Spot(kit, "Sunscar", "run", 150)  # +Z is the way to run: off the hillside, through the ribs, out of the mouth
    for z in (-73, -59.5, -36, 4):
        a.put("AS_CAUSEWAY", 0, 6, z, 180 if z in (-59.5, 4) else 0)
    a.put("AS_CAUSEWAY", 0, 14, 31)
    a.put("AS_CAUSEWAY", 0, 3.4, 31, 180)
    a.put("AS_PLATE", 0, 6, -74)
    a.drop("AS_START_MAT", 0, -84.5, sink=0)
    for k, (x, z, size) in enumerate(((0, -58, 0.84), (0, -44, 0.92), (0, -29.5, 1.0), (0, -15, 1.04), (0, 0, 1.06), (0, 15, 1.06), (0, 30, 1.04), (0, 44, 0.96))):
        a.put("AS_RIBS_BROKEN" if k in (3, 6) else "AS_RIBS", x, 0, z, 180 if k == 6 else 0, size)
    for x, y, z, yaw, size in ((-2, 21, -69, 12, 0.85), (-8, 17.4, -77, 34, 0.72), (-15, 12.6, -82.5, 60, 0.6), (-22.4, 8.6, -84.4, 84, 0.5), (-28.6, 5.6, -84, 100, 0.4)):
        a.put("AS_VERTEBRA", x, y, z, yaw, size)
    a.put("AS_AXE", 0, 31, -36.5)
    for x, z in ((-4.6, -48), (4.6, -48), (0, -24.5), (6, -9), (-6, -9), (0, 15.4), (9, 15.4), (-9, 15.4)):
        a.put("AS_SPIKE_TRAP", x, 0.1, z, 0)
    for x, y, z in ((2.8, 7, -22.6), (-3.4, 8, -13.2)):
        a.put("AS_PILLAR", x, y, z, z * 7)
    a.put("AS_SPINNER", -4.4, 6, 0.6)
    a.put("AS_SPINNER", 4.4, 6, 0.6, 36)
    a.put("AS_SCARAB", 0, 6.2, 6.6, 0, 0.72)
    a.put("AS_CHANNEL", 0, 14.2, 31)
    a.put("AS_STEPS", 0, 8, 49.5, 180)
    a.put("AS_STEPS", 0, 2, 61.5, 180)
    a.put("AS_SKULL", 0, 0, 52.5)
    a.put("AS_SAW", 0, 0.5, 72)
    a.put("AS_SAW", 0, 0.5, 80, 180)
    a.drop("AS_PLINTH", 0, 104)
    for x, z, yaw in ((-14, 100, 0), (14, 100, 180), (-12, -78, 0), (12, -78, 180)):
        a.drop("AS_SPEAR", x, z, yaw)
    for x in (-9, 9):
        a.drop("AS_BRAZIER", x, 101)
    for x, z, yaw, size in ((-17, -44, 80, 0.9), (20, -16, 95, 1.0), (-19, 10, 85, 1.0), (18, 34, 100, 1.0), (-17, 74, 88, 1.2), (17, 84, 95, 1.1)):
        a.drop("AS_DRIFT", x, z, yaw, size)
    a.view("run_far", (170, 66, 170), (0, 16, 10))
    a.view("run_side", (84, 26, 6), (0, 16, 4))
    a.view("run_start", (7, 13, -92), (0, 14, -30))
    a.view("run_mid", (10, 13, -30), (-1, 12, 20))
    a.view("run_jaws", (26, 14, 134), (0, 20, 70))
    a.view("run_inside", (3, 13, 62), (0, 8, 100))
    a.view("run_deck", (3, 13, -18), (-1, 14, 30))
    a.view("run_top", (-60, 90, 60), (0, 6, 10))


def main():
    kit = Set("arena_sunscar")
    shared(kit)
    ring(kit)
    climb(kit)
    run(kit)
    kit.free("AS_HANGING")
    kit.finish()


if __name__ == "__main__":
    main()
