"""Hollowfen's three action spots: bog oak, peat, moss, thatch and old bone, lit marsh green, with violet cloth as the accent.

ring   The Stag King: a corduroy fighting floor in the peat. A giant of roots with an elk's skull leans over it, one claw on the
       lip, a cage swinging from its crook.
climb  The Hanging Oak: a hollow, twisted dead tree climbed by shelf fungi, gibbets and cartwheels to a thatched nest in its claws.
run    The Hag's Mouth: over rolling logs, lily pads and stakes, and in between the teeth of a wicker hag.

Each piece a game rule would touch is its own mesh, and show() marks its kind: trigger, hazard, launch, prize or spawn.
Tools come from arena_emberfall.py and arena_azure_coast.py. Heights are above the levelled ground.
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
from prop_tools import Set  # noqa: E402
from arena_emberfall import Spot, blade, block, chain, floor, hoop, sheaf, unit  # noqa: E402
from arena_azure_coast import limb, mark, pose, rocks, smooth, spike  # noqa: E402
from town_saffron_wells import Work, drape, tube  # noqa: E402
from town_reedwick import thatch  # noqa: E402

OAK, OAK_DARK, OAK_LIGHT, PLANK, PLANK_PALE, PEAT, PEAT_LIGHT = 0x695040, 0x4B3B31, 0x80654C, 0x7D6248, 0x967A58, 0x3A342B, 0x514737
MOSS, MOSS_DARK, MOSS_LIGHT, REED, REED_DARK, ROPE = 0x5E7F48, 0x44633F, 0x7C9850, 0xA98F5C, 0x7F6942, 0xB09765
SLATE, SLATE_DARK, SLATE_LIGHT, IRON, IRON_LIGHT, RUST = 0x5E6D66, 0x48544F, 0x72807A, 0x37383A, 0x55575A, 0x8A4B34
BONE, BONE_DARK, BONE_DEEP, VIOLET, VIOLET_DARK = 0xB8A97F, 0x958660, 0x6E6146, 0x8B4BA3, 0x633676
GLOW, AMBER, WATER, CAP, CAP_DARK, GILL = 0xA9DB5E, 0xF0B445, 0x2E4F4B, 0xB8793E, 0x8A4F2F, 0xCDB588
OAKS, SLATES, MOSSES = (OAK, OAK_DARK, 0x54402F), (SLATE, SLATE_DARK, SLATE_LIGHT), (MOSS, MOSS_DARK, MOSS_LIGHT)
bark = lambda i, k: (OAK, OAK_DARK, OAK_LIGHT, OAK_DARK)[k % 4] if (i + k) % 7 else MOSS_DARK  # noqa: E731
old = lambda i, k: (BONE, BONE_DARK, 0xA99A71)[(i * 2 + k) % 3]  # noqa: E731


def claw(s, path, r, tone=bark, sides=7, tip=BONE_DARK, seed=0):
    """Branch or finger that ends in a point."""
    path = smooth(path, 2)
    return limb(s, path, [r * (1 - k / (len(path) - 0.6)) ** 0.75 for k in range(len(path))], lambda i, k: tip if i >= len(path) - 3 and tip else tone(i, k), sides, ridge=0.1, seed=seed)


def tuft(s, at, h=2.6, n=5, colors=(MOSS, REED_DARK), seed=0):
    r = np.random.default_rng(seed)
    for k in range(n):
        a = 2.4 * k
        x, z = at[0] + math.cos(a) * 0.5, at[2] + math.sin(a) * 0.5
        s.hull([(x + 0.28, at[1] - 0.4, z), (x - 0.2, at[1] - 0.4, z + 0.24), (x - 0.2, at[1] - 0.4, z - 0.24), (x + math.cos(a) * h * 0.4, at[1] + h * r.uniform(0.7, 1.1), z + math.sin(a) * h * 0.4)], colors[k % len(colors)])


def skull(s, at, k=1.0, yaw=0, pitch=0, horns=True):
    """Small horned skull, nose at +Z."""
    b = Work()
    b.strip([[(x * w, y * h + c, z) for x, y in ((-0.7, -0.6), (-1, 0.1), (-0.6, 0.9), (0.6, 0.9), (1, 0.1), (0.7, -0.6))] for w, h, c, z in ((0.7, 0.7, 0, -1), (1.0, 0.9, 0.1, 0), (0.8, 0.8, 0, 0.8), (0.45, 0.5, -0.25, 1.9), (0.35, 0.3, -0.4, 2.5))], BONE)
    for e in (-1, 1):
        b.rock((e * 0.72, 0.25, 0.75), (0.7, 0.6, 0.6), PEAT, 1, 9)
        if horns:
            tube(b, [(e * 0.6, 0.6, -0.3), (e * 1.7, 1.0, -0.5), (e * 2.2, 2.0, -0.2), (e * 1.9, 3.0, 0.2)], [0.34, 0.3, 0.2, 0], BONE_DARK, 5)
    b.verts = [tuple(np.array(v) * k) for v in b.verts]
    return pose(s, b, at, yaw, pitch)


# ---------------------------------------------------------------- pieces all three spots share
def shared(kit):
    s = Work()  # the light in a gourd, hung by its top
    s.lathe([(0.45, -3.6), (1.05, -3.0), (1.1, -2.2), (0.5, -1.4)], (GLOW, 0xC5E67C, GLOW), 8)
    kit.mesh("AH_GOURD_GLOW", s, solid=False, anim="Flicker", effect="Lamp")
    s = Work()
    s.beam((0, 0.2, 0), (0, -1.2, 0), 0.24, ROPE, 4)
    s.lathe([(1.15, -1.6), (0.7, -1.15), (0.15, -0.8)], (REED_DARK, REED), 8).lathe([(0.15, -4.3), (0.6, -3.55)], OAK, 7)
    for k in range(5):
        a = k * 1.2566
        tube(s, [(math.cos(a) * r, y, math.sin(a) * r) for r, y in ((0.5, -3.7), (1.2, -3.0), (1.24, -2.2), (0.7, -1.4))], [0.13] * 4, OAK_DARK, 3)
    for e in (-1, 1):
        s.hull([(e * 0.2, -4.1, 0), (e * 0.5, -4.1, 0.1), (e * 0.3, -6.2 - e * 0.5, 0.2), (e * 0.2, -5, 0.3)], VIOLET)
    kit.mesh("AH_GOURD", s, solid=False, anim="Sway")
    kit.fit("AH_GOURD", "AH_GOURD_GLOW")

    s, r = Work(), np.random.default_rng(1)  # marsh fire: cold flames
    for k in range(8):
        a, d, h = k * 2.4, 0 if k == 0 else r.uniform(0.8, 1.6), 7.5 if k == 0 else r.uniform(3, 5.2)
        c, q = math.cos(a) * d, math.sin(a) * d
        tube(s, [(c * 0.8, 0, q * 0.8), (c * 1.1 + 0.2, h * 0.25, q), (c - 0.3, h * 0.55, q + 0.3), (c + 0.3, h * 0.8, q - 0.1), (c + 0.1, h, q)], [0.6, 0.95, 0.7, 0.36, 0], (GLOW, 0x7DBE4E, 0xD3EE8E)[k % 3], 6)
    kit.mesh("AH_MARSHFIRE_GLOW", s, solid=False, anim="Flicker", effect="Fire")
    s = Work()  # its bowl: a skull-hung cauldron in a root's grip
    for k in range(4):
        a = k * 1.571 + 0.5
        c, d = math.cos(a), math.sin(a)
        claw(s, [(c * 3.8, -1.6, d * 3.8), (c * 2.2, 1.6, d * 2.2), (c * 2.4, 4.4, d * 2.4), (c * 3.2, 7.2, d * 3.2), (c * 2.2, 9.6, d * 2.2)], 0.75, sides=6, seed=k)
    s.lathe([(0.8, 2.2), (2.0, 2.9), (2.5, 4.3), (2.1, 5.2), (2.5, 5.6), (2.0, 5.7), (1.8, 4.6)], (IRON, IRON_LIGHT, IRON, RUST, IRON, PEAT), 12)
    skull(s, (0, 4.4, 2.6), 0.8, 0, 12)
    kit.mesh("AH_FIREBOWL", s, seat="free")
    kit.fit("AH_FIREBOWL", "AH_MARSHFIRE_GLOW", (0, 4.7, 0))

    s = Work()  # banner: one plain field
    drape(s, (-2.6, 0, 0), (2.6, 0, 0), (2.1, -12, 0), (-2.1, -12, 0), lambda i, j: REED if j == 0 else VIOLET_DARK if i in (0, 5) or j == 6 else VIOLET, 6, 7, 0.5, 0.3, (0, 0, 1), 0.16)
    for k, x in enumerate((-1.5, 0, 1.5)):
        s.hull([(x + e, -11.8, z) for e in (-0.72, 0.72) for z in (0, 0.18)] + [(x * 1.1, -14 - k % 2 * 1.6, 0.1)], VIOLET_DARK)
    kit.mesh("AH_BANNER", s, solid=False, anim="Sway")
    mark(kit, "AH_BANNER", "EMBLEM", (0, -8, 0.7), (3.6, 4, 0.3), "emblem")
    s = Work()  # charm string
    s.beam((0, 0, 0), (0, -9, 0), 0.22, ROPE, 4)
    skull(s, (0, -4.4, 0), 0.9, 20)
    for k in range(4):
        s.hull([(0, -7 - k * 0.6, 0), (0.2, -7 - k * 0.6, 0.2), (math.cos(k * 1.7) * 1.1, -9.6 - k * 0.8, math.sin(k * 1.7) * 1.1), (math.cos(k * 1.7 + 0.5), -9 - k * 0.7, math.sin(k * 1.7 + 0.5))], (VIOLET, BONE, VIOLET_DARK, MOSS)[k])
    s.lathe([(0.6, -2.2), (0.8, -1.8), (0.4, -1.3)], REED, 7)
    kit.mesh("AH_CHARM", s, solid=False, anim="Sway")

    s = Work()  # stand-ins
    s.box((0, 0.7, 0), (3.6, 0.35, 0.8), 0x85887F).hull([(1.8, 0.55, -0.4), (1.8, 0.85, 0.4), (1.8, 0.55, 0.4), (1.8, 0.85, -0.4), (2.5, 0.7, 0)], 0x85887F).box((-2, 0.7, 0), (0.9, 0.4, 0.9), 0x6E6250)
    kit.mesh("AH_STAND_LONG", s, solid=False)
    s = Work()
    s.box((0, 1.1, 0), (2.4, 2.2, 1.9), 0x7E725B).box((0, 2.6, 0), (2.5, 0.8, 2.0), 0x6E6250)
    kit.mesh("AH_STAND_HERO", s, solid=False)

    s = Work()  # tussock: peat hummock, slate and reeds
    s.lathe([(4.6, -1.4), (4.0, -0.1), (2.6, 0.8), (1.0, 1.1)], (PEAT_LIGHT, MOSS_DARK, MOSS), 9)
    rocks(s, (((3.4, 0, 1.6), 2.4), ((-3.2, -0.2, -1.4), 2.8), ((1, -0.2, -3.8), 1.8)), SLATES, 5)
    for k in range(4):
        tuft(s, (math.cos(k * 1.7) * 1.9, 0.6, math.sin(k * 1.7) * 1.9), 3.4 + k % 2, 4, (MOSS_LIGHT, REED, MOSS), k)
    kit.mesh("AH_TUSSOCK", s, seat="free")
    s = Work()  # stakes driven in at a slant
    for k in range(5):
        x = -4 + k * 2
        limb(s, [(x, -1.6, -0.6), (x * 1.05, 2.6, 1.2 + k % 2), (x * 1.1, 6.4 + k * 3 % 4, 3.4 + k % 2 * 1.4)], [0.62, 0.55, 0], lambda i, _: OAKS[k % 3] if i == 0 else PLANK_PALE, 6)
    s.beam((-5, 1.0, 0.4), (5, 1.2, 0.4), 0.7, OAK_DARK, 6)
    kit.mesh("AH_STAKES", s, seat="free")
    mark(kit, "AH_STAKES", "SPIKES", (0, 0, 2), (11, 8, 6), "hazard")

    s = Work()  # bog vent
    for k in range(8):
        a = k * 0.785
        s.rock((math.cos(a) * 3.3, 0, math.sin(a) * 3.3), (2.4, 1.7, 2.4), (PEAT, SLATE_DARK, MOSS_DARK, PEAT_LIGHT)[k % 4], k, 11)
    s.cylinder((0, -0.5, 0), 3, 0.7, WATER, 10)
    kit.mesh("AH_VENT", s, seat="free")
    s = Work()
    for k, (x, y, z, q) in enumerate(((0, 0.7, 0, 2.6), (1.3, 0.6, 0.8, 1.5), (-1.2, 0.6, 0.5, 1.7), (0.2, 3.4, 0.2, 1.7), (-0.7, 5.6, -0.4, 1.2), (0.8, 7.6, 0.3, 0.9), (0, 9.4, 0, 0.6))):
        s.rock((x, y, z), (q, q, q), (GLOW, 0x7DBE4E)[k % 2], 6, 24)
    kit.mesh("AH_VENT_GAS_GLOW", s, solid=False, anim="Float", effect="Mist", emit=(0, 3, 0))
    kit.fit("AH_VENT", "AH_VENT_GAS_GLOW")
    mark(kit, "AH_VENT", "GAS", (0, 0.4, 0), (7, 10, 7), "hazard")
    s = Work()  # crow, circling
    s.hull([(0, 0, 1.6), (0.35, 0.1, 0.4), (-0.35, 0.1, 0.4), (0, 0.4, 0.3), (0, -0.3, 0.2), (0, 0.05, -1.4)], 0x25262B).hull([(0, 0.1, 1.5), (0.12, 0, 1.4), (-0.12, 0, 1.4), (0, 0, 2.1)], BONE_DARK)
    for e in (-1, 1):
        s.hull([(e * 0.2, 0.2, 0.6), (e * 0.2, 0.2, -0.5), (e * 1.9, 0.9, 0.5), (e * 1.9, 0.9, -0.7), (e * 3.4, 0.5, -0.6), (e * 1.8, 0.75, -0.2)], 0x2E3037)
    s.hull([(0, 0.1, -1), (0.6, 0.1, -2.3), (-0.6, 0.1, -2.3), (0, 0.25, -2)], 0x25262B)
    kit.mesh("AH_CROW", s, solid=False, anim="Bird")


# ---------------------------------------------------------------- the ring
def stag(kit):
    """The Stag King facing +Z, its ground at y = 0; the ring's middle is at z = 72."""
    s = Work()
    limb(s, [(0, -8, -7), (0, 4, -6), (0, 14, -4), (0, 24, -2), (0, 33, 1), (0, 40, 6), (0, 44, 11)], [22, 17, 14.5, 15, 14, 9, 5], bark, 16, (0, 0, 1), 0.09, seed=2)
    for k in range(9):  # roots wound up the body
        a = math.radians(-150 + k * 37.5)
        b, c, d = a + 0.5, a + 0.95, a + 1.2
        limb(s, smooth([(math.sin(a) * 28, -4, math.cos(a) * 26 - 5), (math.sin(a) * 20, 3, math.cos(a) * 19 - 5), (math.sin(b) * 15.6, 14, math.cos(b) * 15.6 - 3), (math.sin(c) * 15.4, 25, math.cos(c) * 14.6 - 1), (math.sin(d) * 12, 34, math.cos(d) * 11 + 1)]),
             [2.6, 2.7, 2.6, 2.4, 2.2, 2.0, 1.8, 1.5, 1.0], lambda i, j, k=k: OAKS[(k + (j + i) // 3) % 3] if (i + j + k) % 6 else MOSS_DARK, 7, ridge=0.1, seed=k)
    limb(s, smooth([(-25, 33, 1), (-13, 38, 1), (0, 38, 1), (13, 38, 1), (25, 35, 1)]), [6, 7, 7.6, 7.6, 7.6, 7.6, 7.6, 7, 6], bark, 11, ridge=0.1, seed=4)
    s.rock((0, 23, 9.6), (15, 17, 10), PEAT, 3, 24)
    for e in (-1, 1):  # ribs over the lit hollow
        for k in range(4):
            y = 16 + k * 4.4
            claw(s, [(e * 11, y + 3, 6), (e * 10.4, y + 2.6, 13), (e * 6, y + 1, 17.4), (e * 0.9, y - 1.4, 17.6 - k * 0.4)], 1.35, old, 7, None, k)
    kit.mesh("AH_STAG_BODY", s, seat="free")
    s = Work()
    for k, (x, y, z, q) in enumerate(((0, 23, 13, 6.4), (2.6, 27.5, 12.4, 3.4), (-2.8, 18.6, 12.4, 3.8))):
        s.rock((x, y, z), (q, q * 1.2, q * 0.8), (GLOW, 0x7DBE4E, 0x8CC957)[k], k, 26)
    kit.mesh("AH_STAG_HEART_GLOW", s, solid=False, anim="Pulse", effect="Motes")
    kit.fit("AH_STAG_BODY", "AH_STAG_HEART_GLOW")

    s = Work()  # cloak of moss and rag, hung in rows
    for e in (-1, 1):
        sheaf(s, (e * 21, 38, 0), (e * 0.15, -1, 0), 5.5, 9.5, 17, 15, MOSSES, 3 + e, 1.0)
        sheaf(s, (e * 21, 41, 0), (e * 0.1, -1, 0), 4.2, 8.6, 10, 13, (MOSS_LIGHT, MOSS, REED_DARK), 7 + e, 0.9)
    sheaf(s, (0, 41, -2), (0, -1, -0.12), 9, 17, 24, 14, MOSSES, 5, 1.1, (150, 390))
    sheaf(s, (0, 43, 2), (0, -1, 0), 7, 13, 12, 18, (VIOLET, VIOLET_DARK, MOSS_DARK), 6, 0.9)
    kit.mesh("AH_STAG_CLOAK", s, solid=False, anim="Sway", pivot=(0, 40, 0))
    kit.fit("AH_STAG_BODY", "AH_STAG_CLOAK")

    head, jaw, eyes = Work(), Work(), Work()
    ring8 = ((0, -0.8), (-0.62, -0.75), (-1, -0.05), (-0.78, 0.62), (0, 1), (0.78, 0.62), (1, -0.05), (0.62, -0.75))
    rows = ((-8, 4.5, 4.5, 1.5), (-4, 8.2, 6.8, 1.4), (2, 8.8, 7.2, 1.6), (6.5, 8.4, 6.4, 1.0), (10.5, 6.0, 5.4, 0.2), (16, 4.4, 4.6, -1.0), (23, 3.7, 3.6, -2.2), (28, 3.2, 2.2, -3.0), (30, 1.8, 1.0, -3.6))
    head.strip([[(x * w, y * h + c, z) for x, y in ring8] for z, w, h, c in rows], [(BONE, 0xAE9F76, BONE_DARK)[(i * 3 + k * 2) % 5 % 3] for i in range(8) for k in range(8)] + [BONE_DARK] * 2)
    for e in (-1, 1):
        head.rock((e * 6.9, 2.4, 6.6), (5.4, 6.0, 7.6), PEAT, 4, 24)
        eyes.rock((e * 8.1, 2.2, 7.2), (3.0, 3.4, 4.2), GLOW, 5, 24)
        limb(head, [(e * 2, 7.4, 9.5), (e * 6, 7.4, 9.4), (e * 9.6, 5.8, 6), (e * 9.8, 3, 1.6)], [0.8, 1.6, 1.7, 0.7], old, 7, ridge=0.08)
        limb(head, [(e * 8.4, -1.4, 0), (e * 9.0, -2.0, 6), (e * 6.4, -2.4, 12), (e * 4.4, -2.6, 17)], [1.2, 1.5, 1.2, 0.5], old, 7, ridge=0.08)
        head.hull([(e * 0.5, 2.6, 19), (e * 2.3, 1.7, 20), (e * 0.5, 0.9, 27.6), (e * 1.9, 0.1, 27), (e * 1.2, -1, 23)], PEAT)
        for k in range(7):
            z = 9.5 + k * 2.4
            w = float(np.interp(z, [q[0] for q in rows], [q[1] for q in rows])) * 0.68
            head.hull([(e * w + x, float(np.interp(z, [q[0] for q in rows], [q[3] - q[2] * 0.6 for q in rows])), z + f) for x in (-0.6, 0.6) for f in (-1.05, 1.05)] + [(e * w, -5.8 - k * 0.22, z)], 0xC2B48C)
            jaw.hull([(e * w * 0.9 + x, -1.0, z - 9 + f) for x in (-0.5, 0.5) for f in (-0.9, 0.9)] + [(e * w * 0.86, 1.6, z - 9 + 0.3)], 0xC2B48C)
        tube(head, [(e * 2.4, -4.2, 26.8), (e * 2.9, -8, 27.8), (e * 2.5, -11.4, 26.4)], [1.1, 0.75, 0], 0xC2B48C, 6)
        limb(jaw, [(e * 6.8, 2.4, -7.6), (e * 6.6, -2.4, -4), (e * 4.6, -2.8, 4), (e * 3.0, -2.6, 12), (e * 1.2, -2, 18.4)], [1.4, 2.0, 1.7, 1.5, 1.0], old, 7, ridge=0.08, seed=5)
    limb(jaw, [(-1.6, -2.2, 16.6), (0, -2.2, 18.6), (1.6, -2.2, 16.6)], [1.1, 1.3, 1.1], old, 7)
    neck, down = np.array((0, 47, 15)), 24
    s = pose(Work(), head, neck, pitch=down)
    for k in range(3):  # cracks and moss on the crown
        s.rock(neck + (-4 + k * 4, 7.6 - k % 2, -3), (5.5, 1.6, 5), MOSSES[k], k, 12)
    kit.mesh("AH_STAG_SKULL", s, seat="free")
    kit.mesh("AH_STAG_EYES_GLOW", pose(Work(), eyes, neck, pitch=down), solid=False, anim="Pulse", effect="Glow")
    hinge = neck + (0, -5.6, 5)
    kit.mesh("AH_STAG_JAW", pose(Work(), jaw, (0, 0, 0), pitch=down + 24), anim="Sway", pivot=(0, 2, -7), seat="free")
    kit.fit("AH_STAG_SKULL", "AH_STAG_EYES_GLOW")
    kit.fit("AH_STAG_SKULL", "AH_STAG_JAW", hinge + (0, -3, 1))

    s = Work()
    for e in (-1, 1):
        main = [(e * 4.5, 52, 11), (e * 13, 58, 5), (e * 26, 61, 2), (e * 37, 68, 6), (e * 43, 80, 13), (e * 41, 93, 19)]
        claw(s, main, 3.6, old, 9, BONE, 3)
        for at, mid, end, r in (((9, 56, 7), (10, 63, 16), (7, 71, 22), 1.5), ((17, 59.4, 3.6), (19, 68, 8), (17, 79, 11), 1.7), ((26, 61, 2), (29, 72, 0), (28, 86, 3), 1.8), ((33, 65, 4), (41, 68, -3), (51, 76, -5), 1.5), ((40, 74, 10), (49, 79, 14), (56, 88, 15), 1.3), ((22, 60, 2.4), (26, 57, 12), (28, 60, 20), 1.2)):
            if e < 0 and end[0] == 28 and end[1] == 86:
                end = (30, 77, 0.5)  # a broken tine
            claw(s, [(e * p[0], p[1], p[2]) for p in (at, mid, end)], r * 1.35, old, 7, BONE, 6)
    kit.mesh("AH_STAG_ANTLERS", s, seat="free")
    kit.fit("AH_STAG_SKULL", "AH_STAG_ANTLERS")
    for x, y, z in ((-34, 66, 4.4), (30, 63, 3), (-21, 59.4, 3)):
        kit.fit("AH_STAG_SKULL", "AH_CHARM", (x, y, z), x * 7, 1.3)
    for x, y, z in ((45, 78, 13), (-41, 74, 9.5), (17, 58, 3)):
        kit.fit("AH_STAG_SKULL", "AH_GOURD", (x, y, z), 0, 1.4)

    s = Work()  # the arm that holds the ring
    limb(s, smooth([(-22, 35, 1), (-35, 37, 7), (-41, 27, 19), (-35, 13, 28), (-30, 7.5, 33)]), [5.6, 5.4, 5.0, 5.2, 4.8, 4.0, 3.4, 3.0, 3.2], bark, 10, ridge=0.12, seed=8)
    claw(s, [(-40, 31, 15), (-47, 34, 13), (-54, 41, 15)], 1.6, bark, 6, seed=1)
    claw(s, [(-39, 20, 24), (-47, 20, 26), (-52, 25, 31)], 1.3, bark, 6, seed=2)
    s.rock((-29, 7, 35), (9, 6.4, 8), OAK, 5, 20)
    for k, (x, z) in enumerate(((-7.5, 4.5), (-2.4, 7.6), (3, 8.2), (7.6, 5))):
        claw(s, [(-29 + x * 0.35, 7.5, 36), (-29 + x * 0.8, 9.2, 36 + z * 0.6), (-29 + x, 6.4, 37.5 + z), (-29 + x * 1.05, 0.7, 38.6 + z)], 1.7, bark, 7, BONE_DARK, 12 + k)
    kit.mesh("AH_STAG_ARM_LEFT", s, seat="free")
    s = Work()  # the arm that lifts the crook
    limb(s, smooth([(22, 36, 1), (35, 38, 0), (43, 46, 7), (39, 58, 17), (33, 64, 24)]), [5.6, 5.4, 5.0, 5.0, 4.6, 4.0, 3.5, 3.2, 3.2], bark, 10, ridge=0.12, seed=9)
    claw(s, [(43, 47, 7), (52, 48, 2), (58, 55, -1)], 1.5, bark, 6, seed=3)
    crook = smooth([(39, 30, 20), (35, 46, 23), (31, 65, 26), (30, 83, 32), (29, 94, 43), (27, 94, 55), (25, 86, 61), (26, 80, 58)])
    limb(s, crook, [1.7 + 0.5 * math.sin(k * 0.8) * 0.4 for k in range(len(crook) - 1)] + [0.5], lambda i, k: (OAK_LIGHT, OAK, PLANK)[(i + k) % 3], 8, ridge=0.1, seed=10)
    s.rock((33, 65, 25), (8, 8, 8), OAK, 6, 20)
    for k in range(4):
        y = 61 + k * 2.3
        claw(s, [(35.5, y, 22.5), (30, y + 0.4, 22), (27.4, y + 0.6, 26), (30.4, y + 0.8, 30), (34, y + 0.8, 29.6)], 1.25, bark, 6, BONE_DARK, 20 + k)
    for y, p in ((50, crook[3]), (76, crook[5]), (88, crook[7])):
        hoop(s, p, (-0.2, 1, 0.3), 1.7, 1.6, 0.45, RUST, 8)
    kit.mesh("AH_STAG_ARM_RIGHT", s, seat="free")

    s, lit = Work(), Work()  # iron cage swinging from the crook
    chain(s, (0, 0, 0), (0, -42, 0), 2.6, IRON)
    s.lathe([(5.2, -47), (4.6, -46.2), (1.4, -43), (0.6, -41.6)], (IRON, RUST, IRON_LIGHT), 10)
    s.lathe([(2, -61), (5.4, -60), (5.6, -59)], (IRON, RUST), 10)
    for k in range(10):
        a = k * math.pi / 5
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * 4.7, -46.6, d * 4.7), (c * 5.7, -52, d * 5.7), (c * 5.2, -59.6, d * 5.2)], [0.36] * 3, IRON, 5)
        if k % 2:
            spike(s, (c * 5.2, -59.4, d * 5.2), (c * 9, -61.4, d * 9), 0.9, IRON_LIGHT)
    hoop(s, (0, -53, 0), (0, 1, 0), 5.6, 0.9, 0.35, RUST, 12)
    spike(s, (0, -60.5, 0), (0, -67, 0), 1.6, IRON_LIGHT, 6)
    kit.mesh("AH_CROOK_CAGE", s, anim="Sway", seat="free")
    mark(kit, "AH_CROOK_CAGE", "SWING", (0, -66, 0), (16, 24, 16), "hazard")
    for k in range(5):
        lit.rock((math.cos(k * 1.3) * 1.5, -57 + k * 1.7, math.sin(k * 1.3) * 1.5), (4.2 - k * 0.5,) * 3, (GLOW, 0x7DBE4E)[k % 2], k, 20)
    kit.mesh("AH_CROOK_CAGE_GLOW", lit, solid=False, anim="Flicker", effect="Lamp", emit=(0, -53, 0))
    kit.fit("AH_CROOK_CAGE", "AH_CROOK_CAGE_GLOW")
    kit.fit("AH_STAG_ARM_RIGHT", "AH_CROOK_CAGE", tuple(crook[12] - (0, 1.2, 0)))


def ring(kit):
    s = floor(((0, 6, 1, 2), (6, 13, 9, 0), (13, 16, 18, 2), (16, 27, 16, 0), (27, 29.5, 22, 2), (29.5, 40.5, 54, 1)), 0.6,
              ((PEAT_LIGHT, 0x5C503E, 0x4B4234), (OAK, OAK_LIGHT, PLANK, OAK_DARK), (SLATE, SLATE_LIGHT, SLATE_DARK)), PEAT, 6, 0.14)
    kit.mesh("AH_RING_FLOOR", s, seat="free")
    for k, a in enumerate((45, 135, 225, 315)):
        mark(kit, "AH_RING_FLOOR", f"SPAWN_{k + 1}", (math.sin(math.radians(a)) * 30, 0.7, math.cos(math.radians(a)) * 30), (5, 7, 5), "spawn")
    mark(kit, "AH_RING_FLOOR", "SPAWN_BOSS", (0, 0.9, 0), (9, 12, 9), "spawn")
    s = Work()  # runes let into the slate rings
    for k in range(12):
        with s.at(yaw=k * 30):
            for (x, z), (u, v) in (((-0.9, 27.6), (0.9, 28.9)), ((0.9, 28.9), (0.2, 27.5)), ((-0.9, 29), (-0.3, 28.2))) if k % 2 else (((-1, 28.2), (1, 28.2)), ((0, 27.5), (0, 29))):
                d = unit((u - x, 0, v - z)) * 0.17
                s.hull([(p[0] + e * d[2], y, p[1] - e * d[0]) for p in ((x, z), (u, v)) for e in (-1, 1) for y in (0.4, 0.78)], GLOW)
    s.ring((0, 0.62, 0), 3.2, 0.4, GLOW, 14, wide=0.36)
    for k in range(3):  # three claws in the middle
        with s.at(yaw=k * 120):
            s.hull([(x, y, z) for x, z in ((-0.9, 1.0), (0.9, 1.0), (0.5, 3.6), (-0.5, 3.6), (0, 6.6)) for y in (0.5, 0.8)], GLOW)
    kit.mesh("AH_RING_RUNES_GLOW", s, solid=False, anim="Pulse", effect="Glow")
    kit.fit("AH_RING_FLOOR", "AH_RING_RUNES_GLOW")

    s, r = Work(), np.random.default_rng(3)  # a quarter of the lip, middle at +Z
    for k in range(7):
        a0, a1 = math.radians(-35 + k * 10), math.radians(-35 + (k + 1) * 10)
        for q, y, w in ((41.6, 1.2, 2.4), (44.2, 1.5, 2.8), (43.0, 3.2, 1.9)):
            s.beam((math.sin(a0 - 0.01) * q, y, math.cos(a0 - 0.01) * q), (math.sin(a1 + 0.012) * q, y + 0.12 * (k % 2), math.cos(a1 + 0.012) * q), w, (*OAKS, OAK_LIGHT)[r.integers(4)], 8)
        m = (a0 + a1) / 2
        if k % 2 == 0:
            for q in (41.6, 43.6):  # rope lashings
                s.beam((math.sin(m) * (q - 1.6), 2.5, math.cos(m) * (q - 1.6)), (math.sin(m) * (q + 1.4), 3.9, math.cos(m) * (q + 1.4)), 0.7, ROPE, 5)
        s.rock((math.sin(m) * 46.4, 0.2, math.cos(m) * 46.4), (5.4, 4.0, 3.6), (SLATE, MOSS_DARK, SLATE_DARK, PEAT_LIGHT)[k % 4], k, 14)
    for k, deg in enumerate(np.linspace(-34, 34, 10)):  # palisade leaning out
        with s.at(yaw=deg + (k % 3 - 1)):
            tall = 9.5 + k * 5 % 7
            limb(s, [(0, -2, 45), (0, 3, 46.6), (0, tall * 0.7, 48.6), (0, tall, 50.4)], [1.35, 1.3, 1.05, 0], lambda i, j, k=k: (OAKS[(k + j) % 3], OAKS[(k + j) % 3], PLANK_PALE)[i], 7, (0, 0, -1), 0.08, seed=k)
    for k in range(9):  # withies woven between them
        a, b = math.radians(-34 + k * 7.55), math.radians(-26.45 + k * 7.55)
        for j in range(3):
            q0, q1 = (46.0, 48.2) if (k + j) % 2 else (48.2, 46.0)
            s.beam((math.sin(a) * q0, 3.8 + j * 0.8, math.cos(a) * q0), (math.sin(b) * q1, 3.9 + j * 0.8, math.cos(b) * q1), 0.55, (REED, REED_DARK)[(k + j) % 2], 4)
    skull(s, (0, 6.6, 46.6), 1.4, 180, -8)
    for deg in (-20, 9, 27):
        tuft(s, (math.sin(math.radians(deg)) * 47, 1.4, math.cos(math.radians(deg)) * 47), 4, 5, (MOSS_LIGHT, MOSS, REED), int(deg + 40))
    kit.mesh("AH_RING_LIP", s, seat="free")

    s = Work()  # gate of two crooked oaks bent together
    for k in range(5):
        block(s, (0.2 * (k % 2), 0.25 - k * 0.12, 40.9 + k * 1.9), (13 - k % 2, 1.4, 1.8), (PLANK, OAK_LIGHT, PLANK_PALE)[k % 3], 0.25, k % 3 - 1)
    for e in (-1, 1):
        top = [(e * 8.8, -2, 45), (e * 9.8, 6, 45), (e * 9.2, 14, 45.6), (e * 6.2, 20.5, 46), (e * (1.2 if e > 0 else -0.6), 24.4, 46.4)]
        limb(s, smooth(top), [2.6, 2.3, 2.1, 2.0, 1.8, 1.6, 1.3, 1.0, 0.6], bark, 9, ridge=0.12, seed=e + 4)
        for p, q, u, r0 in (((9.6, 10, 45.2), (13, 13, 46), (15.4, 18, 45), 1.0), ((8.4, 17, 45.8), (12, 22, 46), (12.6, 28, 44.6), 1.2), ((4.6, 22.2, 46.2), (6.4, 26.6, 46), (5.6, 32, 45), 1.0)):
            claw(s, [(e * p[0], *p[1:]), (e * q[0], *q[1:]), (e * u[0], *u[1:])], r0, bark, 6, BONE_DARK, int(u[1]))
        for a in range(4):
            t = a * 1.571 + 0.6
            claw(s, [(e * 8.8, 1.6, 45), (e * 8.8 + math.cos(t) * 3, 1.2, 45 + math.sin(t) * 3), (e * 8.8 + math.cos(t) * 5.4, -1.4, 45 + math.sin(t) * 5.4)], 1.3, bark, 6, None, a)
        hoop(s, (e * 9.8, 6.4, 45), (0, 1, 0), 2.2, 1.3, 0.35, VIOLET_DARK, 9)
    skull(s, (0, 21.4, 47.2), 2.3, 0, 14)
    kit.mesh("AH_RING_GATE", s, seat="free")
    for e in (-1, 1):
        kit.fit("AH_RING_GATE", "AH_GOURD", (e * 6.6, 19.2, 45.8), 0, 1.1)
        kit.fit("AH_RING_GATE", "AH_BANNER", (e * 13.8, 14, 46.4), e * 6, 0.78)
    s = Work()  # hurdle that shuts it, hinged at the left post
    for y in (1.0, 4.6, 8.2):
        s.beam((0, y, 0), (11.4, y + 0.4, 0), 0.9, OAK_DARK, 6)
    for k in range(7):
        x = 1 + k * 1.65
        limb(s, [(x, -0.4, 0), (x + 0.1, 6, 0.1), (x, 10.6 + k * 3 % 4, 0.4)], [0.62, 0.55, 0], lambda i, _, k=k: OAKS[k % 3] if i == 0 else PLANK_PALE, 6)
    s.beam((0, -0.4, 0), (0, 9.6, 0), 1.1, IRON, 7)
    kit.mesh("AH_RING_HURDLE", s, anim="Sway", seat="free")
    mark(kit, "AH_RING_HURDLE", "GATE", (6, 0, 0), (12, 11, 2), "trigger")
    kit.fit("AH_RING_GATE", "AH_RING_HURDLE", (-6.6, 0.8, 47.6), -100)

    s = Work()  # war drum
    for k in range(4):
        a = k * 1.571 + 0.785
        claw(s, [(math.cos(a) * 5.4, -1.4, math.sin(a) * 5.4), (math.cos(a) * 3.8, 2, math.sin(a) * 3.8), (math.cos(a) * 4.4, 6, math.sin(a) * 4.4), (math.cos(a) * 6, 9.6, math.sin(a) * 6)], 0.95, bark, 6, seed=k)
    s.lathe([(2.2, 1.6), (3.6, 3), (4.0, 5.4), (3.8, 7.2)], (OAK, OAK_LIGHT, OAK), 14)
    for k in range(9):
        a, b = k * 0.698, k * 0.698 + 0.35
        s.beam((math.cos(a) * 3.9, 7, math.sin(a) * 3.9), (math.cos(b) * 3.2, 2.4, math.sin(b) * 3.2), 0.24, ROPE, 3)
    hoop(s, (0, 7.0, 0), (0, 1, 0), 3.8, 0.8, 0.45, VIOLET, 14)
    kit.mesh("AH_DRUM", s, seat="free")
    s = Work()
    s.lathe([(3.85, 0), (3.85, 0.3), (1.6, 0.42)], (BONE_DARK, BONE), 14).lathe([(1.5, 0.3), (1.5, 0.46)], VIOLET, 10)
    kit.mesh("AH_DRUM_SKIN", s, anim="Pulse", seat="free")
    mark(kit, "AH_DRUM_SKIN", "START", (0, 0.4, 0), (8, 4, 8), "trigger")
    kit.fit("AH_DRUM", "AH_DRUM_SKIN", (0, 7.2, 0))

    s = Work()  # spear rack: a forked trunk
    for e in (-1, 1):
        limb(s, smooth([(e * 3.6, -1.4, 0), (e * 3.9, 3, 0), (e * 3.4, 7, 0), (e * 4.4, 10, -0.6)]), [0.95, 0.9, 0.8, 0.75, 0.7, 0.4, 0.1], bark, 7, ridge=0.1, seed=e + 1)
        for y in (2.4, 4.6, 6.8):
            claw(s, [(e * 3.6, y - 0.4, 0.2), (e * 2.2, y - 0.5, 1.2), (e * 1.9, y + 0.7, 2.0)], 0.42, bark, 5, BONE_DARK)
    for y in (2.0, 6.4):
        s.beam((-4, y, -0.3), (4, y + 0.2, -0.3), 0.8, OAK_LIGHT, 6)
    skull(s, (0, 7.6, 0.2), 1.1)
    kit.mesh("AH_WEAPON_RACK", s, seat="free")
    for k, y in enumerate((2.0, 4.2, 6.4)):
        kit.show("AH_WEAPON_RACK", f"RACK_{k + 1}", (0, y, 1.3), (5, 1.2, 1.4), "AH_STAND_LONG")
    cover(kit)


def cover(kit):
    s, r = Work(), np.random.default_rng(12)  # leaning standing stones on a mound
    for x, z, w, h, d, yaw, roll in ((-3.4, 0, 4.6, 15, 3.2, 8, 7), (2.6, 0.8, 5.2, 10.5, 3.4, -12, -9), (7.2, -0.4, 3.6, 5.6, 3.4, 20, 4)):
        pts = [(e * w / 2 * k, y, f * d / 2 * k) for y, k in ((-2, 1.05), (h * 0.5, 1.0), (h * 0.86, 0.86)) for e in (-1, 1) for f in (-1, 1)] + [(w * 0.18, h, 0.3), (-w * 0.26, h * 0.96, -0.4)]
        s.hull(s._set([np.array(p) + r.uniform(-0.3, 0.3, 3) for p in pts], (x, 0, z), yaw, 0, roll), SLATES[int(h) % 3])
        s.rock((x + roll * -0.1, h * 0.93, z), (w * 0.8, 1.7, d * 0.9), MOSS, int(h), 13)
        s.rock((x, 0.4, z + 1.4), (w * 1.3, 2.2, d), MOSS_DARK, int(h) + 1, 13)
    kit.mesh("AH_STONES", s, seat="free")
    s = Work()
    for x, y, k in ((-3.9, 7.5, 1.0), (2.9, 5.2, 0.9)):
        for a in range(3):
            t = 2.094 * a + 0.5
            s.beam((x, y, 2.05), (x + math.cos(t) * 1.7 * k, y + math.sin(t) * 1.7 * k, 2.05), 0.34, GLOW, 4)
        s.ring((x, y, 2.05), 1.25 * k, 0.3, GLOW, 8, "z")
    kit.mesh("AH_STONES_GLOW", s, solid=False, anim="Pulse", effect="Glow")
    kit.fit("AH_STONES", "AH_STONES_GLOW")

    s = Work()  # hollow log to run through or over
    rows, n = [], 14
    for i, x in enumerate(np.linspace(-10.5, 10.5, 6)):
        k = 1 + 0.06 * math.sin(i * 2.1)
        for q in (5.2,):
            rows.append([(x + (0.9 * math.sin(j * 2.3) if i in (0, 5) else 0), 4.3 + math.sin(j * 2 * math.pi / n) * q * k * (1.05 if j % 2 else 0.97), math.cos(j * 2 * math.pi / n) * q * k * (1.05 if j % 2 else 0.97)) for j in range(n)])
    inner = [[(x, 4.3 + (y - 4.3) * 0.8, z * 0.8) for x, y, z in row] for row in reversed(rows)]
    s.strip(rows + inner, [(OAK, OAK_DARK, OAK_LIGHT, OAK_DARK)[j % 4] if i < 5 and not 1 < j < 5 else MOSS if i < 5 else PLANK_PALE if i in (5, 11) else PEAT for i in range(12) for j in range(n)], True)
    claw(s, [(-4, 8.6, 1), (-5, 13, 3), (-9, 17, 4)], 1.5, bark, 7, None, 2)
    claw(s, [(4.5, 7.4, -3.4), (6, 10.4, -7), (9, 11, -10)], 1.3, bark, 7, None, 3)
    for k in range(4):
        s.hull([(1 + k * 1.9 + math.cos(t) * 1.5, 7.2 - k * 0.7 + y, 4.2 + k * 0.35 + math.sin(t) * 1.7) for t in np.linspace(0, math.pi, 6) for y in (0, 0.55)], (CAP, CAP_DARK)[k % 2])
    kit.mesh("AH_HOLLOW_LOG", s, seat="free")

    s = Work()  # wicker mantlet: a wall on sledge runners
    for e in (-1, 1):
        limb(s, [(e * 6.6, 0.4, 6), (e * 6.8, 0, 0), (e * 6.6, 0.6, -4), (e * 6.4, 3, -6)], [0.9, 0.9, 0.8, 0.4], bark, 6, (1, 0, 0), 0.08)
        s.beam((e * 6.4, 0.4, 5), (e * 6, 8, -0.6), 0.8, OAK_LIGHT, 6)
    for k in range(9):
        x = -8 + k * 2
        limb(s, [(x, -0.8, 0), (x, 5, -0.5), (x * 1.04, 9.5 + k * 5 % 4, -1.6)], [0.75, 0.7, 0], lambda i, _, k=k: OAKS[k % 3] if i == 0 else PLANK_PALE, 6)
    for j in range(5):
        for k in range(8):
            z0, z1 = (0.8, -0.8) if (k + j) % 2 else (-0.8, 0.8)
            s.beam((-8 + k * 2, 1.2 + j * 1.35, z0 - 0.1 * j), (-6 + k * 2, 1.3 + j * 1.35, z1 - 0.1 * j), 1.0, (REED, REED_DARK, 0x94794A)[(k + j) % 3], 4)
    s.ring((0, 4.6, -1.5), 2.6, 0.7, RUST, 10, "z")
    skull(s, (0, 4.6, -1.7), 1.7, 180)
    kit.mesh("AH_MANTLET", s, seat="free")

    s = Work()  # upturned punt on logs
    rows = [[(x, y * h, z * w) for y, z in ((0, -1), (0.75, -0.86), (1, -0.4), (1, 0.4), (0.75, 0.86), (0, 1), (0.12, 0.8), (0.68, 0.68), (0.68, -0.68), (0.12, -0.8))] for x, w, h in ((-11, 2.2, 1.2), (-8, 3.6, 2.8), (0, 4.0, 3.2), (8, 3.6, 2.8), (11, 2.2, 1.2))]
    b = Work().strip(rows, [(OAK_LIGHT, PLANK, MOSS_DARK, PLANK, OAK_LIGHT, OAK, PEAT, PEAT, PEAT, OAK)[k] for _ in range(4) for k in range(10)] + [OAK] * 2)
    pose(s, b, (0, 3.4, 0), 0, 0, 5)
    for x in (-6, 5.4):
        s.beam((x, 1.4, -5), (x + 0.6, 1.6, 5), 2.8, OAKS[x > 0], 9)
    s.beam((-7, 7, 1), (9, 8.2, 2.4), 0.45, PLANK_PALE, 5)
    chain(s, (-10.6, 4, 0), (-11.6, 0, 3), 1.1, IRON)
    kit.mesh("AH_PUNT", s, seat="free")


def lay_ring(kit):
    p = Spot(kit, "Hollowfen", "ring")
    p.put("AH_RING_FLOOR", yaw=-90)
    for k in range(4):
        p.put("AH_RING_LIP", yaw=90 * k)
        p.put("AH_RING_GATE", yaw=45 + 90 * k)
    for m in ("BODY", "SKULL", "ARM_LEFT", "ARM_RIGHT"):
        p.put(f"AH_STAG_{m}", 72, 0, 0, -90)
    for x, z in ((-52, 14), (-52, -14)):
        p.drop("AH_FIREBOWL", x, z, 270)
    for x, z in ((18, 16), (-14, -20), (-20, 22)):
        p.put("AH_VENT", x, 0.6, z, x * 9)
    p.put("AH_STONES", 6, 0.4, 27, 160)
    p.put("AH_HOLLOW_LOG", -2, 0.5, -27, 14)
    p.put("AH_MANTLET", -24, 0.6, 2, 95)
    p.put("AH_PUNT", 22, 0.5, -8, 70)
    p.drop("AH_DRUM", -48, 40)
    p.drop("AH_WEAPON_RACK", -56, 27, 120)
    p.drop("AH_WEAPON_RACK", -56, -27, 60)
    for k in range(10):
        a = math.radians(110 + k * 33)
        q = 53 + k * 7 % 8
        p.drop("AH_TUSSOCK", math.sin(a) * q, math.cos(a) * q, k * 71, 0.9 + k % 3 * 0.25)
    for k in range(3):
        p.put("AH_CROW", 50 - k * 9, 100 + k * 6, 8 - k * 9, k * 120)
    p.view("ring_far", (-230, 60, 150), (30, 40, 0))
    p.view("ring_eye", (-34, 6.2, 12), (66, 38, 0))
    p.view("ring_gate", (-70, 7, 66), (0, 22, 0))
    p.view("ring_top", (-80, 95, 50), (20, 12, 0))
    p.view("ring_head", (8, 34, 26), (62, 46, 0))
    p.view("ring_cover", (34, 6.2, 22), (-18, 4, -6))


# ---------------------------------------------------------------- the climb
def oak(h):
    """Middle x, z and radius of the dead oak at a height; it writhes as it goes up."""
    h = min(max(h, 0), 80)
    return 5 * math.sin(h / 17) - h * 0.05, 4.5 * math.sin(h / 23 + 1) - 3, 14.5 * (1 - h / 118) ** 0.9 + 7 * math.exp(-h / 5)


def foothold(a, h, out):
    x, z, r = oak(h)
    return np.array((x + math.sin(math.radians(a)) * (r + out), h, z + math.cos(math.radians(a)) * (r + out)))


# The way up: piece, height of its top, studs out from the bark to its middle, distance from the one before.
ROUTE = [("SHELF", 5, 2.0, 0), ("SHELF", 9.5, 2.4, 14), ("PLANK", 14, 4.2, 15.5), ("CAGE", 18, 6.0, 16.5), ("SHELF", 23, 2.4, 15), ("WHEEL", 27.5, 6.6, 16), ("SHELF", 32, 2.4, 15.5), ("ROTTEN", 36.5, 4.4, 15),
         ("PLANK", 41, 4.4, 15), ("CAGE", 45, 6.0, 16.5), ("SHELF", 49.5, 2.6, 14.5), ("WHEEL", 54, 6.6, 16), ("ROTTEN", 58.5, 4.6, 15.5), ("SHELF", 63, 2.6, 14), ("PLANK", 67, 5.2, 14)]


def way():
    out, a = [], 48.0
    for piece, h, off, gap in ROUTE:
        while out and math.hypot(*(foothold(a, h, off) - out[-1][2])[[0, 2]]) < gap:
            a += 1
        out.append((piece, a, foothold(a, h, off)))
    return out


def tree(kit):
    s, r = Work(), np.random.default_rng(21)
    n, rows = 20, []
    wild = r.uniform(-0.05, 0.05, n)
    heights = [-5, 0, 3, 7, 12, 17, 22, 27, 32, 37, 42, 47, 52, 57, 62, 67, 72]
    for i, h in enumerate(heights):
        x, z, q = oak(h)
        rows.append([(x + math.sin(t + h * 0.016) * q * k, h, z + math.cos(t + h * 0.016) * q * k) for t, k in ((2 * math.pi * j / n, 1 + (0.1 if j % 2 else -0.05) + 0.07 * math.sin(3 * j + i * 0.5) + wild[j] + r.uniform(-0.03, 0.03)) for j in range(n))])
    s.strip(rows, [MOSS_DARK if i < 5 and (i * 3 + j) % 6 == 0 else (OAK, OAK_DARK, OAK_LIGHT, OAK_DARK)[j % 4] for i in range(len(rows) - 1) for j in range(n)] + [PEAT, PEAT])
    for k in range(10):  # buttress roots, clawing outwards
        a = k * 0.628 + 0.32
        c, d = math.sin(a), math.cos(a)
        x, z, _ = oak(0)
        long = 30 + k * 5 % 9
        claw(s, [(x + c * 10, 14 - k % 3 * 3, z + d * 10), (x + c * 17, 5, z + d * 17), (x + c * 23 + d * 2, 2.6, z + d * 23 - c * 2), (x + c * long, -1.5, z + d * long)], 4.2, bark, 8, None, 30 + k)
    for a, h, long in ((200, 40, 17), (20, 30, 14), (300, 58, 15)):  # dead stubs
        p, x = foothold(a, h, -3), foothold(a, h, long)
        claw(s, [p, (p + x) / 2 + (0, 3, 0), x + (0, 9, 0)], 2.4, bark, 7, None, h)
    kit.mesh("AH_OAK", s, seat="free")

    s = Work()  # crown: five claws closing over the nest
    x, z, _ = oak(70)
    for k in range(5):
        a = math.radians(k * 72 + 20)
        c, d = math.sin(a), math.cos(a)
        up = 1 + 0.16 * (k * 2 % 5 - 2) / 2
        main = [(x + c * 3, 64, z + d * 3), (x + c * 15, 72, z + d * 15), (x + c * 25, 84 * up ** 0.3, z + d * 25), (x + c * 23, 99 * up, z + d * 23), (x + c * 11, 111 * up, z + d * 11)]
        claw(s, main, 4.0, bark, 9, BONE_DARK, k)
        for t, reach, rise, bend, thick in ((0.36, 13, 5, 0.5, 1.9), (0.62, 14, 12, -0.45, 1.6), (0.85, 9, 13, 0.4, 1.1)):
            path = smooth(main, 4)
            p = path[int(t * (len(path) - 1))]
            e = np.array((math.sin(a + bend), 0, math.cos(a + bend)))
            claw(s, [p, p + e * reach * 0.6 + (0, rise * 0.25, 0), p + e * reach + (0, rise, 0)], thick, bark, 6, BONE_DARK, k)
    kit.mesh("AH_OAK_CROWN", s, seat="free")

    s, lit = Work(), Work()  # the hollow at the foot: a mouth with root teeth
    x, z, q = oak(6)
    with s.at(x, 0, z + q * 0.93 + 1.4):
        s.hull([(e * w, y, f) for e in (-1, 1) for w, y in ((5.2, -1), (6, 4), (4.6, 10), (1.6, 15)) for f in (-2.4, 0.2)], PEAT)
        limb(s, smooth([(-7, -2, 0.6), (-7.4, 5, 0.8), (-5.4, 12, 0), (0, 17.4, -1), (5.4, 12, 0), (7.4, 5, 0.8), (7, -2, 0.6)]), [1.9] * 13, bark, 8, ridge=0.12, seed=3)
        for k in range(7):
            w = -4.6 + k * 1.53
            y = 15.6 - abs(w) ** 1.75 * 0.42
            spike(s, (w, y, 0.2), (w * 0.9, y - 4.4 - k % 2 * 1.6, 1.2), 0.85, OAK_LIGHT, 6)
            if abs(w) > 1.6:
                spike(s, (w * 1.1, -0.4, 0.6), (w, 2.6 + k % 2, 1.4), 0.7, OAK_LIGHT, 6)
    with lit.at(x, 0, z + q * 0.93 + 1.4):
        lit.hull([(e * w, y, f) for e in (-1, 1) for w, y in ((4, 0.4), (4.6, 4), (3.4, 9), (1, 12.6)) for f in (0.2, 0.5)], 0x5E9A45)
        lit.hull([(e * w, y, f) for e in (-1, 1) for w, y in ((2.4, 0.4), (2.9, 3.4), (1.8, 7.4), (0.4, 9.6)) for f in (0.4, 0.8)], GLOW)
    kit.mesh("AH_OAK_MOUTH", s, seat="free")
    kit.mesh("AH_OAK_MOUTH_GLOW", lit, solid=False, anim="Pulse", effect="Mist")
    kit.fit("AH_OAK_MOUTH", "AH_OAK_MOUTH_GLOW")
    footholds(kit)


def footholds(kit):
    """+Z is away from the bark, the top to stand on at y = 0."""
    s = Work()
    for w, d, y, c, g in ((5.4, 5.6, 0, CAP, GILL), (3.6, 3.6, -3.2, CAP_DARK, GILL), (2.4, 2.6, 2.6, CAP, CAP_DARK)):
        x = {0: 0, -3.2: -3.0, 2.6: 4.6}[y]
        arc = [(math.cos(t) * (1 + 0.05 * math.sin(k * 2.6)), math.sin(t) * (1 + 0.05 * math.cos(k * 1.9))) for k, t in enumerate(np.linspace(-0.1, math.pi + 0.1, 11))]
        back = -4.6 if y == 0 else -5.4
        for k, (q0, q1, y0, y1, tone) in enumerate(((1.0, 1.06, -0.75, -1.2, g), (1.06, 0.96, -0.2, -0.8, VIOLET if y == 0 else CAP_DARK), (0.95, 0.8, 0, -0.5, c))):
            s.hull([(x + u * w * q, y + h, v * d * q - 1.6) for u, v in arc for q, h in ((q0, y0), (q1, y1))] + [(x + e * w * 0.9, y + h, back) for e in (-1, 1) for h in (y0, y1 - 0.2)], tone)
        s.hull([(x + u * w * 0.9, y - 1.1, v * d * 0.9 - 1.6) for u, v in arc] + [(x + e * w * 0.5, y - 4.4 * w / 5, back) for e in (-1, 1)], 0xA8926C)
    for k in range(3):
        s.rock((-2.6 + k * 2.4, 0.03, 0.4 - k % 2 * 1.8), (1.5, 0.5, 1.3), GILL, k, 9)
    kit.mesh("AH_LEDGE_SHELF", s, seat="free")

    s = Work()
    for k in range(4):
        limb(s, [(-4.4, -0.62, -2.4 + k * 1.75), (0, -0.6, -2.5 + k * 1.75), (4.4 + k % 2 * 0.6, -0.62, -2.3 + k * 1.72)], [0.62, 0.66, 0.6], lambda i, j, k=k: (OAK_LIGHT, PLANK, OAK)[(k + i) % 3], 8, (0, 1, 0))
    for x in (-3, 3):
        s.beam((x, -1.7, -7), (x * 1.05, -1.6, 4.2), 0.9, OAK_DARK, 6)
        claw(s, [(x, -2, 2.6), (x * 0.9, -5, 0), (x * 0.7, -9, -6)], 0.9, bark, 6, None, 2)
        for z in (-2.4, 2.7):
            s.beam((x, -1.9, z), (x, 0.15, z + 0.3), 0.75, ROPE, 5)
        claw(s, [(x * 1.05, -1.6, 3.8), (x * 1.2, -0.6, 5.6), (x * 1.1, 1.8, 6.4)], 0.6, bark, 6)
    s.beam((4.6, -1, 2.6), (4.9, 6, 3), 0.42, OAK, 5)
    s.hull([(4.9, 5.9, 3), (4.85, 3.4, 3), (5, 4.6, 2.9), (8.4, 4.2, 3.4)], VIOLET)
    skull(s, (4.9, 6.4, 3.1), 0.8)
    kit.mesh("AH_LEDGE_PLANK", s, seat="free")

    s = Work()  # bough for a hanging cage; the hook is its origin
    limb(s, smooth([(0, -9, -13), (0, -2, -9), (0, 1.4, -4), (0, 1.2, 1), (0, 0.2, 3.6)]), [2.2, 2.0, 1.8, 1.5, 1.3, 1.1, 0.9, 0.5, 0], bark, 8, ridge=0.12, seed=4)
    claw(s, [(0, 1, -5), (3, 3.4, -4), (4.6, 7, -4)], 0.9, bark, 6, seed=5)
    for z in (-0.5, 0.5):
        hoop(s, (0, 1.2, z), (0, 0, 1), 1.25, 0.5, 0.3, ROPE, 8)
    kit.mesh("AH_CAGE_BOUGH", s, seat="free")
    s = Work()  # the cage, its lid a floor to stand on 8 below the hook
    chain(s, (0, 0.6, 0), (0, -4.4, 0), 1.3, IRON)
    for k in range(4):
        a = k * 1.571 + 0.785
        s.beam((0, -3.8, 0), (math.cos(a) * 4.3, -8.2, math.sin(a) * 4.3), 0.3, ROPE, 4)
    s.lathe([(4.9, -8.9), (5.0, -8.3), (4.7, -8)], (IRON, PLANK), 12)
    for k in range(6):
        s.box((-3.6 + k * 1.44, -7.97, 0), (1.36, 0.2, 2 * math.sqrt(max(21 - (3.6 - k * 1.44) ** 2, 1))), (PLANK, OAK_LIGHT, PLANK_PALE)[k % 3])
    for k in range(9):
        a = k * 0.698
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * 4.4, -8.6, d * 4.4), (c * 4.9, -12, d * 4.9), (c * 3.4, -16.4, d * 3.4), (0, -18, 0)], [0.3] * 4, IRON, 5)
        if k % 3 == 0:
            spike(s, (c * 4.8, -8.5, d * 4.8), (c * 7.2, -7.6, d * 7.2), 0.6, IRON_LIGHT)
    hoop(s, (0, -12, 0), (0, 1, 0), 4.8, 0.7, 0.3, RUST, 11)
    skull(s, (0.6, -15.6, 0.6), 1.5, 40)
    kit.mesh("AH_CAGE", s, anim="Moored", seat="free")
    kit.fit("AH_CAGE_BOUGH", "AH_CAGE")

    s = Work()  # cartwheel on a stump of axle
    limb(s, smooth([(0, -9, -10), (0, -6, -5), (0, -3.6, -1), (0, -1.4, 0)]), [2.2, 2.0, 1.8, 1.6, 1.4, 1.2, 0.9], bark, 8, ridge=0.12, seed=6)
    claw(s, [(0, -5, -4), (3.4, -4, -1), (5, -1.6, 1)], 0.9, bark, 6, seed=7)
    kit.mesh("AH_WHEEL_BOUGH", s, seat="free")
    s = Work()
    s.ring((0, -0.5, 0), 4.9, 1.0, PLANK, 14, wide=0.95).ring((0, -0.5, 0), 5.5, 0.3, RUST, 14, wide=1.2)
    for k in range(7):
        s.box((-3.7 + k * 1.24, -0.32, 0), (1.14, 0.55, 2 * math.sqrt(max(20.5 - (3.7 - k * 1.24) ** 2, 1))), (PLANK_PALE, OAK_LIGHT, PLANK)[k % 3])
    for k in range(6):
        a = k * 1.047
        spike(s, (math.cos(a) * 5.4, -0.5, math.sin(a) * 5.4), (math.cos(a) * 7.8, -0.3, math.sin(a) * 7.8), 0.6, IRON_LIGHT)
    s.lathe([(1.3, -1.9), (1.4, 0.1), (0.9, 0.4)], (IRON, VIOLET), 9)
    kit.mesh("AH_LEDGE_WHEEL", s, anim="Spin", seat="free")
    kit.fit("AH_WHEEL_BOUGH", "AH_LEDGE_WHEEL")

    s = Work()  # rotten boards on two pegs
    for x in (-2.6, 2.6):
        limb(s, [(x, -2.6, -7), (x, -1.8, -1), (x * 1.05, -1.6, 2.4)], [0.8, 0.65, 0.2], bark, 6, ridge=0.1)
    kit.mesh("AH_ROTTEN_PEGS", s, seat="free")
    s = Work()
    for k in range(4):
        z, w = -2.7 + k * 1.75, 7.6 - k * 3 % 4 * 0.5
        s.hull([(x, y, z + f * 0.78) for y in (-0.7, 0) for x, f in ((-w / 2, -1), (-w / 2 + 0.7, 1), (w / 2, -0.8), (w / 2 - 0.5, 1), (-0.2, 1.05), (0.4, -1.05))], (0x8A7D55, MOSS_DARK, 0x7A6D49, 0x93855C)[k])
    for x in (-1.6, 1.9):
        s.beam((x, -0.05, -3.2), (x + 0.4, -0.02, 3.0), 0.3, ROPE, 4)
    kit.mesh("AH_LEDGE_ROTTEN", s, anim="Tumble", seat="free")
    mark(kit, "AH_LEDGE_ROTTEN", "FALL", (0, 0, 0), (8, 3, 7), "trigger")
    kit.fit("AH_ROTTEN_PEGS", "AH_LEDGE_ROTTEN")

    s = Work()  # bough for a spiked log; the hook is its origin
    limb(s, smooth([(0, -8, -14), (0, -1, -8), (0, 1.4, -2), (0, 0.6, 2.4)]), [2.0, 1.9, 1.7, 1.4, 1.1, 0.7, 0], bark, 8, ridge=0.12, seed=8)
    for z in (-0.4, 0.5):
        hoop(s, (0, 1.2, z), (0, 0, 1), 1.0, 0.5, 0.3, ROPE, 8)
    kit.mesh("AH_LOG_BOUGH", s, seat="free")
    s = Work()  # spiked log swinging end on
    for x in (-1.6, 1.6):
        chain(s, (x * 0.2, 0.4, 0), (x, -11, 0), 1.1, IRON)
    limb(s, [(-4.6, -12.4, 0), (-4, -12.4, 0), (0, -12.6, 0), (4, -12.4, 0), (4.6, -12.4, 0)], [1.2, 1.8, 2.0, 1.8, 1.2], lambda i, k: PLANK_PALE if i in (0, 3) else OAKS[k % 3], 10)
    for x in (-3, 0, 3):
        hoop(s, (x, -12.5, 0), (1, 0, 0), 1.95, 0.7, 0.3, RUST if x else VIOLET_DARK, 10)
    for k in range(12):
        a, x = k * 1.571 + (k // 4) * 0.785, -3 + (k // 4) * 3
        spike(s, (x, -12.5 + math.sin(a) * 1.8, math.cos(a) * 1.8), (x, -12.5 + math.sin(a) * 4.1, math.cos(a) * 4.1), 0.55, IRON_LIGHT)
    kit.mesh("AH_SPIKED_LOG", s, anim="Sway", seat="free")
    mark(kit, "AH_SPIKED_LOG", "SWING", (0, -16, 0), (10, 8, 8), "hazard")
    kit.fit("AH_LOG_BOUGH", "AH_SPIKED_LOG")

    s = Work()  # puffball that throws you up
    s.lathe([(1.4, -0.8), (2.8, -0.1), (3.5, 1.0), (3.3, 2.0), (2.2, 2.7), (0.9, 2.9)], (GILL, 0xD0B98A, GILL, 0xC6AE7E, VIOLET), 11)
    for k in range(9):
        a = k * 0.698
        s.rock((math.cos(a) * 2.9, 1.9 - k % 2 * 0.8, math.sin(a) * 2.9), (0.9, 0.8, 0.9), VIOLET_DARK if k % 2 else VIOLET, k, 9)
    kit.mesh("AH_PUFFBALL", s, anim="Pulse", effect="Motes", emit=(0, 3, 0), seat="free")
    mark(kit, "AH_PUFFBALL", "PAD", (0, 2.8, 0), (7, 5, 7), "launch")


def nest(kit):
    """Thatched lookout in the crown; its floor is y = 0 and the open side +Z."""
    s = Work()
    s.lathe([(6, -4), (8.6, -1.4), (9.4, -0.9)], (OAK_DARK, OAK), 14)
    for k in range(10):
        x = -8.1 + k * 1.8
        block(s, (x, -0.4, 0), (1.7, 0.8, 2 * math.sqrt(92 - x * x)), (PLANK, OAK_LIGHT, PLANK_PALE)[k % 3], 0.14)
    for k in range(18):  # sticks of the old nest round the rim
        a = math.radians(35 + k * 17.1)
        b = a + 0.6 + 0.2 * (k % 3)
        if k < 16:
            s.beam((math.sin(a) * 9.2, 0.2 + k % 3 * 0.8, math.cos(a) * 9.2), (math.sin(b) * 9.4, 1.0 + (k + 1) % 3 * 0.8, math.cos(b) * 9.4), 0.7, (OAK, REED_DARK, OAK_LIGHT)[k % 3], 5)
        if k % 2:
            claw(s, [(math.sin(a) * 8.6, 0, math.cos(a) * 8.6), (math.sin(a) * 11, 2, math.cos(a) * 11), (math.sin(a) * 12, 5.4, math.cos(a) * 12)], 0.6, bark, 5, seed=k)
    for k in range(5):
        a = math.radians(36 + k * 72)
        limb(s, smooth([(math.sin(a) * 7.6, -1, math.cos(a) * 7.6), (math.sin(a) * 8.0, 5, math.cos(a) * 8.0), (math.sin(a) * 6.8, 10.6, math.cos(a) * 6.8)]), [0.9, 0.85, 0.8, 0.75, 0.7], bark, 7, ridge=0.1, seed=k)
    s.lathe([(2.0, 0), (1.5, 0.8), (1.3, 2.2), (2.0, 2.8), (2.0, 3.2)], (OAK_DARK, BONE_DARK, OAK, BONE), 9, (0, 0, -1.4))
    for k in range(4):
        a = k * 1.571 + 0.785
        claw(s, [(math.cos(a) * 1.5, 2.2, math.sin(a) * 1.5 - 1.4), (math.cos(a) * 2.8, 3.2, math.sin(a) * 2.8 - 1.4), (math.cos(a) * 2.5, 5, math.sin(a) * 2.5 - 1.4)], 0.45, old, 5)
    kit.mesh("AH_NEST", s, seat="free")
    kit.show("AH_NEST", "PRIZE", (0, 3.2, -1.4), (3, 4, 3), "AH_STAND_HERO", kind="prize")
    s = Work()  # a tall crooked hat of reed
    thatch(s, 12.5, 21, 9.8, 5, 26, lean=(4.5, -2), seed=9, moss=(-0.3, -0.6, -0.8))
    s.beam((4.0, 28, -1.8), (5.2, 36, -2.4), 0.8, OAK, 6)
    skull(s, (4.7, 32.2, -2), 1.6, 0, 10)
    kit.mesh("AH_NEST_ROOF", s, seat="free")
    kit.fit("AH_NEST", "AH_NEST_ROOF")
    for a in (-34, 34, 150, 210):
        kit.fit("AH_NEST", "AH_GOURD", (math.sin(math.radians(a)) * 9.4, 10, math.cos(math.radians(a)) * 9.4), 0, 0.9)


def start(kit):
    """Start of the climb and the run: two horned posts and a board. +Z is the way on."""
    s = Work()
    for e in (-1, 1):
        limb(s, smooth([(e * 7, -3, 0), (e * 7.6, 5, 0.3), (e * 7, 12, 0), (e * 7.8, 17, -0.6)]), [2.0, 1.9, 1.7, 1.6, 1.5, 1.4, 1.2], bark, 9, ridge=0.12, seed=e + 2)
        for x, z, h in ((3.6, 0.6, 25), (-1.6, -1, 23), (0.6, 2.6, 21)):
            claw(s, [(e * 7.6, 16, -0.4), (e * (7.8 + x * 0.7), 18.6, z * 0.6), (e * (7.8 + x), h, z)], 1.1, bark, 6, BONE_DARK, h)
        hoop(s, (e * 7.6, 5, 0.3), (0, 1, 0), 1.75, 1.2, 0.35, VIOLET, 9)
        for k in range(4):
            a = k * 1.571 + 0.6
            claw(s, [(e * 7, 1.2, 0), (e * 7 + math.cos(a) * 2.6, 0.9, math.sin(a) * 2.6), (e * 7 + math.cos(a) * 4.6, -1.4, math.sin(a) * 4.6)], 1.1, bark, 6, None, k)
    s.beam((-8.6, 13.6, 0), (8.8, 14.2, 0), 1.3, OAK_DARK, 8)
    for x in (-3.6, 3.6):
        chain(s, (x, 13.6, 0), (x, 11.4, 0), 0.8, IRON)
    block(s, (0, 9.7, 0), (10.4, 3.6, 0.7), PLANK, 0.25, roll=2)
    block(s, (0, 9.7, -0.42), (9, 2.4, 0.3), GILL, 0.1, roll=2)
    skull(s, (0, 14.2, -0.9), 1.9, 180)
    kit.mesh("AH_START", s, seat="free")
    kit.show("AH_START", "SIGN", (0, 8.5, -0.8), (8, 2.4, 0.3), yaw=180, kind="emblem")
    for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):
        mark(kit, "AH_START", f"SPAWN_{k + 1}", (x, 0, -5), (3, 7, 3), "spawn")
    for e in (-1, 1):
        kit.fit("AH_START", "AH_GOURD", (e * 5.4, 13.4, 0), 0, 1.0)


def lay_climb(kit):
    p = Spot(kit, "Hollowfen", "climb")
    for m in ("AH_OAK", "AH_OAK_CROWN", "AH_OAK_MOUTH"):
        p.put(m)
    steps = way()
    names = {"SHELF": ("AH_LEDGE_SHELF", 0), "PLANK": ("AH_LEDGE_PLANK", 0), "CAGE": ("AH_CAGE_BOUGH", 7.87), "WHEEL": ("AH_WHEEL_BOUGH", 0), "ROTTEN": ("AH_ROTTEN_PEGS", 0)}
    for piece, a, at in steps:
        p.put(names[piece][0], at[0], at[1] + names[piece][1], at[2], a)
    for k in (1, 6, 10):
        (_, a, u), (_, b, v) = steps[k], steps[k + 1]
        m = (u + v) / 2
        p.put("AH_LOG_BOUGH", m[0], m[1] + 17, m[2], (a + b) / 2)
    x, z, _ = oak(72)
    last = steps[-1][2]
    p.put("AH_NEST", x, 72.6, z, math.degrees(math.atan2(last[0] - x, last[2] - z)))
    p.drop("AH_START", 0, 44, 180)
    p.drop("AH_DRUM", 15, 44)
    p.drop("AH_FIREBOWL", -14, 42)
    q = steps[4][2]
    p.drop("AH_PUFFBALL", q[0] * 1.5, q[2] * 1.5, sink=0)
    for k, (x, z, w) in enumerate(((-30, 20, 1.2), (30, 28, 1.3), (-38, -16, 1.4), (36, -20, 1.1), (6, -42, 1.3), (-14, -40, 0.9), (44, 4, 1.0), (-44, 6, 0.9))):
        p.drop("AH_TUSSOCK", x, z, k * 67, w)
    p.drop("AH_STAKES", -34, 34, 150)
    p.drop("AH_STAKES", 36, 38, 210)
    p.drop("AH_WEAPON_RACK", -26, 40, 160)
    for k in range(3):
        p.put("AH_CROW", 26 - k * 12, 96 + k * 7, -k * 14, k * 120)
    p.view("climb_far", (-150, 50, 230), (0, 46, 0))
    p.view("climb_eye", (-20, 7, 70), (0, 46, 0))
    p.view("climb_back", (80, 60, -100), (0, 50, 0))
    p.view("climb_top", (last[0] * 3.4, 90, last[2] * 3.4), (0, 78, 0))
    p.view("climb_near", tuple(steps[3][2] + (0, 5.5, 0)), tuple(steps[4][2] + (0, 5, 0)))


# ---------------------------------------------------------------- the run
def course(kit):
    """All tops are at y = 0 and the way on is +Z."""
    s, r = Work(), np.random.default_rng(31)  # raft of split logs on crooked stilts
    for k in range(9):
        z = -6.2 + k * 1.55
        limb(s, [(-7.2 + r.uniform(-0.7, 0.7), -0.66, z), (0, -0.62, z + 0.1), (7.2 + r.uniform(-0.7, 0.7), -0.66, z)], [0.66, 0.72, 0.64], lambda i, j, k=k: (PLANK, OAK_LIGHT, OAK, PLANK_PALE)[(k * 3) % 4], 7, (0, 1, 0))
    for e in (-1, 1):
        s.beam((e * 5.4, -1.9, -7.2), (e * 5.4, -1.8, 7.2), 1.3, OAK_DARK, 7)
        for z in (-5.2, 5.2):
            limb(s, [(e * 7.6, -18, z * 1.15), (e * 6.0, -8, z), (e * 6.2, -1, z), (e * 6.6, 1.6, z), (e * 7.2, 3.6, z)], [1.3, 1.15, 1.1, 0.8, 0], bark, 8, ridge=0.1, seed=int(z + 9))
            s.beam((e * 5.4, -2.6, z), (e * 6.4, 0.2, z), 0.9, ROPE, 6)
        s.beam((e * 6.2, -3, -5.2), (e * 7, -11, 5.2), 0.8, OAK, 6)
        spike(s, (e * 6.8, -1.6, 0), (e * 10.6, 0.6, 0), 0.9, PLANK_PALE)
    s.box((0, -0.7, 7.3), (13, 1.0, 0.3), VIOLET).box((0, -0.7, -7.3), (13, 1.0, 0.3), VIOLET)
    for x, y in ((-6.6, -5), (6.4, -4)):
        s.rock((x, y, 5.2), (2.4, 1.7, 2.4), MOSS, int(9 + x), 11)
    kit.mesh("AH_RUN_DECK", s, seat="free")

    s = Work()  # ramp of logs, 14 long and 6 up
    for k in range(9):
        t = (k + 0.5) / 9
        limb(s, [(-5.8, -0.66 + 6 * t, -7 + 14 * t), (0, -0.62 + 6 * t, -7 + 14 * t), (5.8, -0.66 + 6 * t, -7 + 14 * t)], [0.72, 0.8, 0.7], lambda i, j, k=k: (PLANK, OAK_LIGHT, OAK, PLANK_PALE)[(k * 3) % 4], 7, (0, 1, 0))
    for e in (-1, 1):
        s.beam((e * 4.6, -1.9, -7.4), (e * 4.6, 4.3, 7.4), 1.3, OAK_DARK, 7)
        limb(s, [(e * 6.6, -16, 6), (e * 5.0, -4, 5.4), (e * 5.4, 5, 5.4), (e * 6, 9, 5.8)], [1.3, 1.2, 0.9, 0], bark, 8, ridge=0.1, seed=e + 3)
        s.beam((e * 5.8, -14, -5), (e * 4.8, -1.8, -5), 1.2, OAK, 7)
    kit.mesh("AH_RUN_RAMP", s, seat="free")

    s = Work()  # notched log up from the ground, 12 long and 8 up
    s.beam((0, -9.4, -12.6), (0, -1.2, 0.6), 3.0, OAK, 9)
    for k in range(6):
        block(s, (0, -0.7 - k * 1.4, -0.6 - k * 2.15), (5.0, 0.9, 1.7), (PLANK, PLANK_PALE, OAK_LIGHT)[k % 3], 0.2, k % 3 * 2 - 2)
    kit.mesh("AH_RUN_STEPS", s, seat="free")

    s = Work()  # rolling log in forked posts, top of the log at y = 0
    for e in (-1, 1):
        limb(s, [(e * 9, -18, 0), (e * 7.8, -6, 0), (e * 7.6, -3.6, 0)], [1.5, 1.3, 1.4], bark, 8, ridge=0.1, seed=e + 5)
        for f in (-1, 1):
            claw(s, [(e * 7.6, -4.4, 0), (e * 7.7, -2.6, f * 1.9), (e * 8.2, 0.8, f * 2.4)], 0.9, bark, 6, seed=f + 3)
    s.beam((-7.9, -9, 0), (7.9, -9, 0), 0.9, OAK_DARK, 6)
    kit.mesh("AH_ROLL_POSTS", s, seat="free")
    s = Work()
    limb(s, [(0, 0, -7.6), (0, 0, -6), (0, 0, 0), (0, 0, 6), (0, 0, 7.6)], [0.8, 2.6, 2.9, 2.6, 0.8], lambda i, k: PLANK_PALE if i in (0, 3) else (OAK, OAK_LIGHT, OAK_DARK, MOSS_DARK, OAK, OAK_DARK)[k % 6], 12, (0, 1, 0), 0.04)
    for z in (-4.4, 0, 4.4):
        hoop(s, (0, 0, z), (0, 0, 1), 2.8, 0.7, 0.28, RUST if z else VIOLET, 12)
        for k in range(3):
            a = k * 2.094 + z
            if z:
                claw(s, [(math.cos(a) * 2.4, math.sin(a) * 2.4, z), (math.cos(a) * 3.6, math.sin(a) * 3.6, z), (math.cos(a + 0.4) * 4.6, math.sin(a + 0.4) * 4.6, z)], 0.55, bark, 5)
    kit.mesh("AH_ROLL_LOG", s, anim="Roll", seat="free")
    mark(kit, "AH_ROLL_LOG", "ROLL", (0, 2.6, 0), (5, 3, 12), "hazard")
    kit.fit("AH_ROLL_POSTS", "AH_ROLL_LOG", (0, -2.9, 0), 90)

    s = Work()  # gallows oak over a gap
    for e in (-1, 1):
        limb(s, smooth([(e * 11, -14, 0), (e * 10, 0, 0), (e * 10.6, 10, 0.4), (e * 7, 19, 0), (e * 0.4, 21.4, 0)]), [2.4, 2.2, 2.0, 1.9, 1.8, 1.7, 1.5, 1.3, 1.1], bark, 9, ridge=0.12, seed=e + 7)
        claw(s, [(e * 9.8, 14, 0.2), (e * 13, 18, 0), (e * 14, 25, 1)], 1.3, bark, 6, seed=4)
        claw(s, [(e * 6, 19.6, 0), (e * 8, 25, -0.6), (e * 6.4, 30, -1)], 1.1, bark, 6, seed=5)
    s.lathe([(1.7, 20.2), (2.0, 21.4), (1.6, 22.6)], ROPE, 8)
    skull(s, (0, 22.8, -1.4), 1.7, 180)
    kit.mesh("AH_GALLOWS", s, seat="free")
    kit.fit("AH_GALLOWS", "AH_SPIKED_LOG", (0, 20.4, 0), 0, 1.12)
    for e in (-1, 1):
        kit.fit("AH_GALLOWS", "AH_CHARM", (e * 7.4, 17.8, 0.4), 20)

    s, r = Work(), np.random.default_rng(6)  # bog pool, its rim banked up
    n = 18
    rim = [(math.cos(k * 2 * math.pi / n) * 15 * (1 + 0.08 * math.sin(k * 2.3)), math.sin(k * 2 * math.pi / n) * 17 * (1 + 0.08 * math.cos(k * 1.7))) for k in range(n)]
    rows = [[(x * q, y, z * q) for q, y in ((1.24, -2.4), (1.2, 0.1), (1.08, 1.0), (0.98, 0.7), (0.92, -2.4))] for x, z in rim]
    s.strip(rows, [(MOSS_DARK, MOSS, PEAT_LIGHT, PEAT, PEAT)[k] for _ in range(n) for k in range(5)], True)
    for k in range(9):
        x, z = rim[k * 2]
        if abs(x) > 7:
            tuft(s, (x * 1.1, 0.6, z * 1.1), r.uniform(4, 6.4), 5, (REED, MOSS_LIGHT, REED_DARK), k)
        else:
            s.rock((x * 1.12, 0.6, z * 1.1), (3.4, 2, 2.8), SLATES[k % 3], k, 12)
    kit.mesh("AH_POOL", s, seat="free")
    s = Work()
    s.hull([(x, y, z) for x, z in rim for y in (-1.6, 0.35)], WATER)
    kit.mesh("AH_POOL_WATER", s, solid=False, anim="Pulse", effect="Mist", emit=(0, 1, 0))
    kit.fit("AH_POOL", "AH_POOL_WATER")
    s = Work()  # lily pad to hop on, afloat
    arc = np.linspace(0.25, 2 * math.pi - 0.25, 13)
    s.solid([(0, y, 0) for y in (-0.5, 0)] + [(math.sin(a) * q * (1 + 0.04 * (k % 2)), y, math.cos(a) * q * (1 + 0.04 * (k % 2))) for k, a in enumerate(arc) for q, y in ((3.6, -0.6), (4.2, 0.12))],
            [[1, 3 + 2 * k, 5 + 2 * k] for k in range(12)] + [[0, 4 + 2 * k, 2 + 2 * k] for k in range(12)] + [[2 + 2 * k, 4 + 2 * k, 5 + 2 * k, 3 + 2 * k] for k in range(12)] + [[0, 2, 3, 1], [0, 1, 27, 26]],
            [(MOSS_LIGHT, MOSS)[k % 2] for k in range(12)] + [MOSS_DARK] * 26)
    for k in range(6):
        a = 0.6 + k * 0.98
        s.hull([(math.sin(a) * 0.5, 0, math.cos(a) * 0.5), (math.sin(a - 0.04) * 3.6, 0.04, math.cos(a - 0.04) * 3.6), (math.sin(a + 0.04) * 3.6, 0.04, math.cos(a + 0.04) * 3.6), (math.sin(a) * 2, 0.16, math.cos(a) * 2)], MOSS_DARK)
    for k in range(6):  # its flower
        a = k * 1.047
        s.hull([(2.6, 0.1, -1.6), (2.6 + math.cos(a) * 0.9 - 0.2, 0.5, -1.6 + math.sin(a) * 0.9), (2.6 + math.cos(a) * 0.9 + 0.2, 0.5, -1.6 + math.sin(a) * 0.9 + 0.2), (2.6 + math.cos(a) * 1.2, 1.4, -1.6 + math.sin(a) * 1.2)], VIOLET if k % 2 else 0xA468B8)
    kit.mesh("AH_LILY_PAD", s, anim="Moored", seat="free")
    mark(kit, "AH_LILY_PAD", "SINK", (0, 0, 0), (7, 3, 7), "trigger")

    s = Work()  # turning scythes: post, then blades
    limb(s, [(0, -1, 0), (0, 1, 0), (0.2, 5, 0), (0, 8, 0)], [2.4, 1.7, 1.3, 1.6], bark, 9, ridge=0.1)
    skull(s, (0, 8.6, 0.2), 2.0)
    kit.mesh("AH_SCYTHE_POST", s, seat="free")
    s = Work()
    s.lathe([(2.0, 0), (2.1, 0.5), (2.0, 1.2)], (RUST, IRON), 9)
    for e in (-1, 1):
        s.beam((e * 1, 0.6, 0), (e * 6.4, 0.6, 0), 0.8, PLANK_PALE, 6)
        for q in (3, 5.6):
            hoop(s, (e * q, 0.6, 0), (1, 0, 0), 0.42, 0.6, 0.16, IRON, 7)
        blade(s, [(e * 5.8, 0.6, e * 0.4), (e * 7.4, 0.6, e * 0.2), (e * 8.6, 0.6, -e * 1.4), (e * 9.0, 0.6, -e * 3.6), (e * 8.4, 0.6, -e * 5.6)], (-e, 0, -e * 0.4), [1.0, 1.6, 1.7, 1.3, 0.2], 0.45, IRON_LIGHT, 0x969A94)
    kit.mesh("AH_SCYTHES", s, anim="Spin", seat="free")
    mark(kit, "AH_SCYTHES", "SWEEP", (0, 0, 0), (19, 1.6, 19), "hazard")
    kit.fit("AH_SCYTHE_POST", "AH_SCYTHES", (0, 1.1, 0))

    s = Work()  # toadstool to hop on
    limb(s, [(0.8, -16, 0.4), (0.3, -8, 0), (0, -1.4, 0)], [1.7, 1.2, 1.3], lambda i, k: GILL if k % 2 else 0xB39C73, 8, ridge=0.06)
    s.lathe([(1.2, -1.9), (3.3, -1.5), (3.6, -1.0), (3.1, -0.25), (2.2, 0)], (GILL, CAP_DARK, VIOLET, CAP), 12)
    for k in range(6):
        a = k * 1.047 + 0.3
        s.rock((math.cos(a) * 2.9, -0.35, math.sin(a) * 2.9), (1.0, 0.5, 1.0), GILL, k, 9)
    s.lathe([(1.8, -5.6), (2.2, -5.2), (1.3, -4.6)], GILL, 9)
    kit.mesh("AH_TOADSTOOL", s, seat="free")


def hag(kit):
    """The finish: a wicker hag's head to run into. Origin on the deck in the middle of the mouth; it faces -Z."""
    skin = lambda i, k: (REED, REED_DARK, 0x94794A)[(i + k) % 3]  # noqa: E731
    s = Work()
    arch = [(-12, -16), (-13.6, -4), (-15.4, 8), (-14.6, 20), (-10.6, 30), (-4, 35.4), (4, 35.4), (10.6, 30), (14.6, 20), (15.4, 8), (13.6, -4), (12, -16)]
    for j, (z, k, r) in enumerate(((0.5, 1.0, 2.0), (4, 0.94, 1.7), (7.4, 0.84, 1.5))):  # hoops of the skull, front to back
        limb(s, smooth([(x * k, y * (k if y > 0 else 1), z) for x, y in arch]), [r] * 23, bark if j == 0 else skin, 8, (0, 0, -1), 0.1, seed=j)
    pts = lambda t, z, k: tuple(np.array((*np.array([np.interp(t, np.arange(12), [q[i] for q in arch]) for i in (0, 1)]) * k, z)))  # noqa: E731
    for j, t in enumerate(np.linspace(1.6, 9.4, 23)):  # withies over the crown and cheeks
        s.beam(pts(t, 0, 1.0), pts(t + (0.12 if j % 2 else -0.12), 8, 0.84), 1.35, (REED, REED_DARK, OAK_LIGHT)[j % 3], 5)
    for e in (-1, 1):
        # cheek boards either side of the mouth, brow, socket
        for k in range(5):
            x0, x1 = 8.4 + k * 0.1, 14.6 - abs(k - 2) * 0.3
            s.hull([(e * x, y, z) for x, y in ((x0, -2 + k * 3.7), (x1, -2 + k * 3.7), (x0 - (1.2 if k > 3 else 0), 1.6 + k * 3.7), (x1, 1.6 + k * 3.7)) for z in (-0.6 - (k % 2) * 0.4, 1.2)], (REED_DARK, REED, 0x94794A)[k % 3])
        limb(s, smooth([(e * 1.6, 24, -2.6), (e * 6, 26, -4.2), (e * 11, 30, -2.6), (e * 16, 35, 0.6)]), [1.4, 2.0, 2.2, 2.2, 1.8, 1.2, 0], bark, 8, ridge=0.12, seed=2)
        s.rock((e * 7, 22.6, -0.4), (8.4, 6.6, 4.6), PEAT, 4, 24)
        limb(s, smooth([(e * 2.4, 17.6, -2.2), (e * 8, 18.0, -2.6), (e * 13, 21.4, -1)]), [1.0, 1.5, 1.4, 1.2, 0.6], bark, 7, ridge=0.1, seed=3)
        for k, (a, b, c, q) in enumerate((((9, 31, 2), (17, 38, 1), (18, 50, -5), 2.6), ((13, 26, 2), (23, 29, 2), (29, 38, -3), 2.2), ((5, 34, 3), (8, 43, 4), (5, 53, 1), 2.0))):  # horns of oak
            claw(s, [(e * p[0], *p[1:]) for p in (a, b, c)], q, bark, 8, BONE, 10 + k)
        limb(s, [(e * 15, -20, 6), (e * 14.6, 0, 6), (e * 13.4, 18, 6)], [2.4, 2.0, 1.6], bark, 9, ridge=0.1, seed=6)
    limb(s, smooth([(0, 27, -1.6), (0, 22, -5), (-0.8, 17.6, -10.6), (0.8, 14.8, -11.4)]), [1.6, 2.0, 2.3, 2.4, 2.2, 1.6, 0.4], bark, 8, (0, 0, -1), 0.12, seed=7)  # crooked nose
    s.rock((1.6, 19.8, -7.2), (2, 2, 2), MOSS, 3, 12)
    limb(s, smooth([(-9.4, 3, -1.6), (-8.4, 11, -2), (-4, 15.2, -2.2), (4, 15.2, -2.2), (8.4, 11, -2), (9.4, 3, -1.6)]), [1.2] * 11, lambda i, k: VIOLET_DARK if k % 3 else VIOLET, 8, (0, 0, -1), 0.08)
    kit.mesh("AH_HAG", s, seat="free")
    mark(kit, "AH_HAG", "FINISH", (0, 0, 0), (15, 14, 4), "trigger")
    s = Work()  # upper teeth drop, lower teeth wait in the deck's edge
    for k in range(7):
        x = -6.6 + k * 2.2
        y = 14.6 - abs(x) ** 2 * 0.075
        limb(s, [(x, y + 0.6, -2), (x * 0.98, y - 2.4, -2.5), (x * 0.94, y - 4.8 - k % 2 * 1.4, -2.2)], [1.05, 0.85, 0], old, 7, (0, 0, -1), 0.06, seed=k)
    s.beam((-7.4, 11, -1.6), (-5.8, 12.8, -1.6), 0.6, OAK_DARK).beam((7.4, 11, -1.6), (5.8, 12.8, -1.6), 0.6, OAK_DARK)
    kit.mesh("AH_HAG_TEETH", s, anim="Sway", pivot=(0, 14.6, -2), seat="free")
    kit.fit("AH_HAG", "AH_HAG_TEETH")
    s = Work()
    for e in (-1, 1):
        s.rock((e * 7, 22.4, -2.0), (4.2, 3.6, 3.0), AMBER, 6, 26)
        s.rock((e * 7 - 0.3, 22.4, -3.4), (1.5, 2.4, 0.9), 0xFBDC88, 7, 16)
    kit.mesh("AH_HAG_EYES_GLOW", s, solid=False, anim="Flicker", effect="Lamp")
    kit.fit("AH_HAG", "AH_HAG_EYES_GLOW")
    s = Work()  # hair of moss and reed
    for e in (-1, 1):
        sheaf(s, (e * 13.4, 27, 4), (e * 0.25, -1, 0), 2.6, 6.4, 24, 13, (MOSS, MOSS_DARK, REED_DARK), 40 + e, 1.0)
        sheaf(s, (e * 8, 34, 4), (e * 0.5, -1, 0.1), 2.6, 5.4, 15, 10, (MOSS_LIGHT, MOSS, REED_DARK), 44 + e, 0.9)
    kit.mesh("AH_HAG_HAIR", s, solid=False, anim="Sway", pivot=(0, 32, 4))
    kit.fit("AH_HAG", "AH_HAG_HAIR")
    for e in (-1, 1):
        kit.fit("AH_HAG", "AH_GOURD", (e * 24, 30, 1.6), 0, 1.5)
        kit.fit("AH_HAG", "AH_CHARM", (e * 17.6, 40, 0), e * 30, 1.2)
    s = Work()  # prize post of roots
    for k in range(5):
        a = k * 1.257
        claw(s, [(math.cos(a) * 3, -0.8, math.sin(a) * 3), (math.cos(a) * 1.3, 1.6, math.sin(a) * 1.3), (math.cos(a) * 1.7, 3.6, math.sin(a) * 1.7), (math.cos(a) * 2.9, 5.6, math.sin(a) * 2.9)], 0.75, bark, 6, seed=k)
    s.lathe([(1.0, 0), (1.3, 3), (2.1, 3.7), (2.1, 4.1)], (OAK, OAK_DARK, BONE_DARK), 9)
    kit.mesh("AH_PRIZE_POST", s, seat="free")
    kit.show("AH_PRIZE_POST", "PRIZE", (0, 4.1, 0), (3, 4, 3), "AH_STAND_HERO", 180, kind="prize")


def lay_run(kit):
    p = Spot(kit, "Hollowfen", "run", 90)  # +Z runs east
    for z, y in ((-83, 9), (-56, 8), (2, 6), (45, 6), (86, 4)):
        p.put("AH_RUN_DECK", 0, y, z, 180 if z == 2 else 0)
    p.put("AH_START", 0, 9, -81, 0, 0.8)
    p.drop("AH_DRUM", 13, -84)
    p.put("AH_RUN_STEPS", -7, 9, -84, 90)
    p.put("AH_GALLOWS", 0, 7, -69.5)
    p.put("AH_POOL", 0, 0, -28)
    for x, z in ((-3.4, -43), (4, -34), (-3.6, -24.6), (3.4, -15.4)):
        p.put("AH_LILY_PAD", x, 1.7, z, x * 40)
    p.put("AH_RUN_STEPS", 0, 6, -5, 0)
    p.put("AH_SCYTHE_POST", 0, 6, 2)
    for z, y in ((14.4, 6), (23, 6), (31.6, 6)):
        p.put("AH_ROLL_POSTS", 0, y, z)
    p.put("AH_RUN_STEPS", 7, 6, 43, -90)
    p.put("AH_PUFFBALL", 0, 6, 48.4, 0, 0.9)
    p.drop("AH_STAKES", -3, 56, 180)
    p.drop("AH_STAKES", 4, 59, 160)
    for x, y, z in ((-3.4, 7, 60), (3.4, 6, 67), (-2.6, 5, 74)):
        p.put("AH_TOADSTOOL", x, y, z, z * 9)
    p.put("AH_HAG", 0, 4, 84.5)
    p.put("AH_PRIZE_POST", 0, 4, 90)
    for x, z in ((-16, -60), (15, 8), (-16, 40)):
        p.drop("AH_VENT", x, z)
    p.drop("AH_FIREBOWL", -15, -76)
    p.drop("AH_FIREBOWL", 16, 72)
    for k, (x, z) in enumerate(((17, -52), (-22, -24), (21, -14), (-17, 14), (18, 28), (-18, 58), (20, 50), (-24, 78), (24, 84))):
        p.drop("AH_TUSSOCK", x, z, k * 53, 0.9 + k % 3 * 0.3)
    p.view("run_far", (130, 60, 40), (0, 12, 10))
    p.view("run_start", (0, 15.6, -89), (0, 6, -10))
    p.view("run_finish", (6, 12, 50), (0, 18, 86))
    p.view("run_side", (48, 18, -62), (0, 6, -8))
    p.view("run_pool", (0, 13.6, -52), (0, 4, 10))
    p.view("run_hag", (-10, 12, 66), (0, 18, 86))


SPOTS = {"ring": lay_ring, "climb": lay_climb, "run": lay_run}


def main(kinds=("ring", "climb", "run")):
    kit = Set("arena_hollowfen")
    shared(kit), stag(kit), ring(kit), tree(kit), nest(kit), start(kit), course(kit), hag(kit)
    for kind in kinds:
        SPOTS[kind](kit)
    kit.free("AH_CROW")
    kit.finish()


if __name__ == "__main__":
    main()
