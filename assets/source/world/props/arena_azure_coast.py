"""Azure Coast's three action spots: wrecks, pale limestone, tarred timber and black iron, with hot coral as the accent.

ring   The Kraken's Catch: a limestone fighting floor on the headland. The beast has burst up beside it and holds a ship's bow
       over the fighters' heads.
climb  Wrecker's Fang: a hooked limestone stack climbed by ledges, slung boats and turning wheels to the crow's nest on its tip.
run    The Slipway Dash: a wrecker's pier down the hill, past anchors, barrel rollers and a capstan, out through a shark's jaws.

Each piece a game rule would touch is its own mesh, and show() marks its kind: trigger, hazard, launch, prize or spawn.
The tools are those of arena_emberfall.py; arena_hollowfen.py uses limb() and curl(). Heights are above the levelled ground.
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
from prop_tools import Set, Shape  # noqa: E402
from arena_emberfall import Spot, block, chain, fire, floor, hoop, unit  # noqa: E402
from town_saffron_wells import Work, drape, tube  # noqa: E402
from town_tideharbor import Port, anchor  # noqa: E402

STONE, STONE_DARK, PALE, WARM, BED, SHADE = 0x9C9785, 0x76766C, 0xC6B790, 0xB9A67C, 0x94835F, 0x5F6059
TURF, TURF_DARK, WEED = 0x6FA358, 0x568A4A, 0x4E6B45
WOOD, WOOD_PALE, WOOD_DARK, TAR = 0x73503A, 0x9C7850, 0x4A3529, 0x2E2A2B
IRON, IRON_LIGHT, STEEL, ROPE, GOLD, NAVY = 0x33393F, 0x4F575C, 0x7D868A, 0xB59B69, 0xBD8D3E, 0x2F4459
CORAL, CORAL_DARK, SAIL, BONE, BONE_DARK = 0xCB4C33, 0x9C3527, 0xBCAF92, 0xC2B490, 0x9A8B6A
HIDE, HIDE_DARK, HIDE_DEEP, BELLY, SUCKER = 0x9A3A3C, 0x742B34, 0x51222C, 0xBC7F68, 0xD0A184
SEA, FOAM, GLOW, LAMP = 0x3F7C86, 0x8DB5B4, 0xF7B93E, 0xF2B653
TIMBERS, STONES = (WOOD, 0x684733, 0x7D593E), (STONE, 0x8E8A79, STONE_DARK, 0xA49E8A)


class Reef(Port, Work):
    """The port's joinery and boats on the lighter closed hoops."""


# ---------------------------------------------------------------- tools
def limb(s, path, radii, color, sides=10, under=(0, -1, 0), ridge=0.0, squash=1.0, seed=0):
    """Tapering limb through points; side 0 looks towards under. color is one value or color(ring, side).
    Returns every ring's middle, direction, under and sideways vectors, and radius."""
    path, r, u = [np.array(p, float) for p in path], np.random.default_rng(seed), np.array(under, float)
    rough, pts, rows = 1 + r.uniform(-ridge, ridge, sides) + ridge * (np.arange(sides) % 2 - 0.5), [], []
    for i, p in enumerate(path):
        t = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        u = u - t * np.dot(u, t)
        u = unit(u if np.linalg.norm(u) > 1e-6 else np.cross(t, (1, 0, 0)))  # a limb straight up has no underside
        v, w = np.cross(t, u), rough * (1 + r.uniform(-ridge, ridge, sides) * 0.4)
        rows.append((p, t, u, v, radii[i]))
        pts += [p + (u * math.cos(a) + v * math.sin(a) * squash) * max(radii[i], 0.03) * w[k] for k, a in enumerate(np.arange(sides) * 2 * math.pi / sides)]
    pick, n, m = color if callable(color) else lambda i, k: color, sides, len(path)
    faces = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(m - 1) for k in range(n)]
    s.solid(pts, faces + [list(range(n)), list(range((m - 1) * n, m * n))], [pick(i, k) for i in range(m - 1) for k in range(n)] + [pick(0, 0), pick(m - 2, 0)])
    return rows


def curl(start, heading, turns, step):
    """Points (0, y, z) of a curve in the plane that faces +Z: heading in degrees from flat, then a turn at every step."""
    p, a, out = np.array(start, float), math.radians(heading), [np.array(start, float)]
    for k, t in enumerate(turns):
        d = step[k] if isinstance(step, (list, tuple, np.ndarray)) else step
        p = p + (0, math.sin(a) * d, math.cos(a) * d)
        out.append(p)
        a += math.radians(t)
    return out


def smooth(path, n=2):
    """The same curve through its points with n pieces between each pair."""
    p = [np.array(q, float) for q in path]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p, p[1:], p[2:], p[3:]) for t in np.arange(n) / n]
    return [*out, p[-2]]


def arm(s, path, radii, under=(0, 0, 1), sides=11, first=1, cups=True):
    """Kraken arm: dark back, pale belly and two rows of suckers on the inside of the curl."""
    def tone(i, k):
        k = min(k, sides - 1 - k)
        return BELLY if k < 1 else HIDE if k < 3 else HIDE_DEEP if i % 3 == 1 or k == sides // 2 else HIDE_DARK
    rows = limb(s, path, radii, tone, sides, under, 0.05)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        if not cups or i < first or a[4] < 0.45:
            continue
        for e in (-1, 1):
            f = 0.3 if e > 0 else 0.75
            r, p = a[4] + (b[4] - a[4]) * f, a[0] + (b[0] - a[0]) * f
            d = unit(a[2] * math.cos(0.46) + a[3] * math.sin(0.46) * e)
            s.beam(p + d * r * 0.8, p + d * r * 1.1, r * 0.62, SUCKER, 7)
            if r > 1.2:
                s.beam(p + d * r * 0.9, p + d * r * 1.13, r * 0.3, HIDE_DEEP, 6)
    return rows


def pose(s, other, at=(0, 0, 0), yaw=0, pitch=0, roll=0):
    """Adds another shape, tilted."""
    return s.poly(Shape._set(other.verts, at, yaw, pitch, roll), other.faces, other.colors)


def spike(s, a, b, r, color=IRON_LIGHT, sides=5):
    a, b = np.array(a, float), np.array(b, float)
    return tube(s, [a, a + (b - a) * 0.45, b], [r, r * 0.62, 0], color, sides)


def rocks(s, spots, colors, seed=0, points=13):
    r = np.random.default_rng(seed)
    for k, (at, size) in enumerate(spots):
        s.rock(at, np.array((size, size * 0.8, size)) * r.uniform(0.85, 1.2, 3), colors[k % len(colors)], seed * 31 + k, points)
    return s


def mark(kit, host, slot, at, size, kind):
    kit.show(host, slot, at, size, kind=kind)


# ---------------------------------------------------------------- pieces all three spots share
def shared(kit):
    kit.mesh("AZ_FIRE_GLOW", fire(1.9, 6.4, 4, 7), solid=False, anim="Flicker", effect="Fire")
    s = Reef()
    s.lathe([(0.6, 0), (1.0, 0.45), (1.0, 1.5), (0.45, 2.1)], LAMP, 8)
    kit.mesh("AZ_LAMP_GLOW", s, solid=False, anim="Flicker", effect="Lamp")

    s = Reef()  # brazier: a buoy cage on three harpoons
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * 3.1, -1.4, d * 3.1), (c * 1.8, 3.2, d * 1.8), (c * 1.9, 6.0, d * 1.9), (c * 3.2, 8.6, d * 3.2)], [0.42, 0.42, 0.4, 0.26], IRON, 6)
        s.hull([(c * 3.2 + x, 8.2, d * 3.2 + z) for x, z in ((0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9))] + [(c * 3.9, 11, d * 3.9)], IRON_LIGHT)
    s.lathe([(0.6, 3.4), (1.5, 3.9), (2.5, 5.7), (2.7, 6.2), (2.3, 6.2), (1.6, 5.0)], (IRON, CORAL_DARK, IRON, IRON_LIGHT, TAR), 12)
    hoop(s, (0, 2.6, 0), (0, 1, 0), 1.8, 0.5, 0.35, IRON_LIGHT, 10)
    for k in range(4):
        s.beam((math.cos(k * 1.6) * 1.6, 5.3, math.sin(k * 1.6) * 1.6), (-math.cos(k * 1.6), 6.2, -math.sin(k * 1.6) * 1.3), 0.7, TAR, 6)
    kit.mesh("AZ_BRAZIER", s, seat="free")
    kit.fit("AZ_BRAZIER", "AZ_FIRE_GLOW", (0, 5.4, 0))

    s = Reef()  # blowhole: a cracked limestone lip and a grate
    for k in range(9):
        a = 2 * math.pi * k / 9
        s.hull([(math.cos(a + e) * q, y, math.sin(a + e) * q) for e in (-0.32, 0.32) for q, y in ((2.6, -0.5), (4.6 + 0.4 * (k % 3), -0.5), (2.8, 0.75), (3.9, 0.55 + 0.2 * (k % 2)))], STONES[k % 4])
    s.cylinder((0, -0.4, 0), 2.7, 0.55, 0x23393F, 12)
    for x in (-1.5, -0.5, 0.5, 1.5):
        s.box((x, 0.35, 0), (0.34, 0.4, 2 * math.sqrt(7.6 - x * x)), IRON)
    kit.mesh("AZ_BLOWHOLE", s, seat="free")
    s, r = Reef(), np.random.default_rng(2)  # the jet: a ragged column, drops thrown off its head
    s.lathe([(1.7, 0), (1.2, 1.4), (1.0, 3.6), (1.25, 5.4), (1.05, 7.2), (1.7, 8.8), (1.2, 10.2), (0.3, 11)], (0x6FA2A8, 0x5F969E, 0x6FA2A8, 0x7FAEB0, FOAM, 0x9FC0BE, FOAM), 9, twist=0.3)
    for k in range(9):
        a, q = k * 0.698, r.uniform(0.7, 1.2)
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * f * q, 9.4 + g * q, d * f * q) for f, g in ((0.8, 0), (1.9, 1.3), (3.0, 0.9), (3.7, -0.6))], [0.5, 0.42, 0.28, 0.08], (FOAM, 0x9FC0BE)[k % 2], 5)
        s.rock((c * (3.4 + q), 9.6 - 2.6 * q + k % 3, d * (3.4 + q)), (0.55, 0.75, 0.55), FOAM, k, 8)
    s.lathe([(2.7, 0), (2.3, 0.7), (1.4, 0.9)], FOAM, 10)
    kit.mesh("AZ_BLOWHOLE_JET", s, solid=False, anim="Pulse", effect="Steam", emit=(0, 8, 0))
    kit.fit("AZ_BLOWHOLE", "AZ_BLOWHOLE_JET", (0, 0.3, 0))
    mark(kit, "AZ_BLOWHOLE", "JET", (0, 0.6, 0), (6, 12, 6), "hazard")

    s = Reef()  # banner of one plain field, hung from its top edge
    drape(s, (-2.4, 0, 0), (2.4, 0, 0), (1.9, -11, 0), (-1.9, -11, 0), lambda i, j: GOLD if j == 0 else CORAL_DARK if i in (0, 5) or j == 6 else CORAL, 6, 7, 0.5, 0.25, (0, 0, 1), 0.16)
    for x in (-1.3, 1.3):
        s.hull([(x + e, -10.8, z) for e in (-1.05, 1.05) for z in (0, 0.18)] + [(x * 1.1, -13.6, 0.1)], CORAL_DARK)
    kit.mesh("AZ_BANNER", s, solid=False, anim="Sway")
    mark(kit, "AZ_BANNER", "EMBLEM", (0, -7.5, 0.7), (3.4, 4, 0.3), "emblem")

    s = Reef()  # stand-ins
    s.box((0, 0.7, 0), (3.6, 0.35, 0.8), 0x8D8E88).hull([(1.8, 0.55, -0.4), (1.8, 0.85, 0.4), (1.8, 0.55, 0.4), (1.8, 0.85, -0.4), (2.5, 0.7, 0)], 0x8D8E88).box((-1.8, 0.7, 0), (0.4, 0.4, 1.2), 0x75664F).box((-2.2, 0.7, 0), (0.8, 0.35, 0.35), 0x75664F)
    kit.mesh("AZ_STAND_LONG", s, solid=False)
    s = Reef()
    s.box((0, 1.1, 0), (2.6, 2.2, 1.9), 0x86765B).box((0, 2.6, 0), (2.7, 0.8, 2.0), 0x75664F)
    kit.mesh("AZ_STAND_HERO", s, solid=False)

    s = Reef()  # broken limestone round the foot of anything heavy
    rocks(s, (((0, 0.2, 0), 3.6), ((2.8, -0.1, 1.2), 2.4), ((-2.6, 0, 1.0), 2.8), ((0.8, -0.3, 2.9), 1.9), ((-4.6, -0.2, -0.4), 1.7), ((4.7, -0.3, -0.4), 1.5)), STONES, 3)
    for k in range(5):
        with s.at(-3.4 + k * 1.8, -0.2, 2.4 - k % 2):
            for e in range(3):
                s.hull([(e * 0.4 - 0.5, 0, 0), (e * 0.4 - 0.2, 0, 0.3), (e * 0.4 - 0.2, 0, -0.3), (e * 0.7 - 0.7, 1.6 + e % 2 * 0.7, 0.2)], (TURF, WEED)[e % 2])
    kit.mesh("AZ_RUBBLE", s, seat="free")


# ---------------------------------------------------------------- the ring
def kraken(kit):
    """Head facing +Z with its middle at the origin, arms rising round it, and the ship they hold."""
    s, r = Reef(), np.random.default_rng(5)
    spots = lambda i, k: (HIDE_DARK, HIDE_DEEP)[i % 3 == 1] if 4 < k < 12 else HIDE_DARK if i % 3 == 1 else HIDE  # noqa: E731
    path = [(0, -8, 3), (0, 3, 4), (0, 12, 5), (0, 21, 4), (0, 30, -1), (0, 39, -9), (0, 48, -19), (0, 56, -30), (0, 62, -42)]
    limb(s, path, [21, 20.5, 18.5, 18.5, 19.5, 18, 13.5, 7.5, 0.8], spots, 16, (0, 0, 1), 0.035, seed=1)
    for e in (-1, 1):
        # brow, cheek and the socket the eye sits in
        limb(s, [(e * 2.5, 21, 22.5), (e * 8, 25.5, 22), (e * 14, 28.5, 17), (e * 20, 33, 8), (e * 25, 40, -2)], [1.4, 3.0, 3.4, 2.6, 0], lambda i, k: (HIDE_DEEP, HIDE_DARK)[(i + k) % 2], 8, ridge=0.1, seed=3)
        limb(s, [(e * 3, 13, 23), (e * 9, 12.5, 21.5), (e * 15.5, 15, 15.5), (e * 18, 21, 9)], [1.0, 2.4, 2.4, 0.6], HIDE_DARK, 8, ridge=0.1, seed=4)
        s.rock((e * 9.6, 19, 18.4), (11, 10, 7), HIDE_DEEP, 7, 26)
        for k, (y, z, h) in enumerate(((31, 15.5, 6), (37, 7, 8), (44, -3, 8), (50, -13, 7), (55, -23, 5))):  # horns down the crown
            x = e * (6.5 - k * 0.9)
            tube(s, [(x, y - 1.5, z), (x * 1.25, y + h * 0.55, z + 1.5), (x * 1.5, y + h, z - 1.5)], [1.7 - k * 0.15, 1.1, 0], (BONE, BONE_DARK)[k % 2], 7)
        for k in range(6):  # barnacles
            a = r.uniform(0.5, 1.3)
            y = r.uniform(5, 12)
            s.cylinder((e * math.sin(a) * 18.6, y, 4 + math.cos(a) * 18.6), 1.2, 1.2, BONE_DARK, 7, 0.6, yaw=math.degrees(a) * e, pitch=80)
    s.lathe([(7.5, -2), (8.2, 3), (6.6, 8.5), (3, 11.5)], (HIDE_DEEP, HIDE_DEEP, HIDE_DARK), 12, (0, 0, 18))
    kit.mesh("AZ_KRAKEN_HEAD", s, seat="free")

    for part, sign in (("UPPER", 1), ("LOWER", -1)):  # the beak, in two halves hinged at the back
        s = Reef()
        rows = [[(x * w, y, z) for x, y in ((-1, 0), (-0.72, 0.62 * h), (0, h), (0.72, 0.62 * h), (1, 0), (0, 0.12 * h))] for w, h, z in ((4.6, 5.6, 0), (4.4, 6.0, 4), (3.0, 5.0, 8), (1.3, 2.4, 11.2), (0.15, -1.2 if sign > 0 else 1.6, 13.2 if sign > 0 else 11))]
        s.strip([[(x, y * sign, z) for x, y, z in q] for q in rows], [c for q in range(4) for c in (TAR, 0x3C3233, 0x3C3233, TAR, HIDE_DEEP, HIDE_DEEP)] + [TAR] * 2)
        for k in range(5):
            for e in (-1, 1):
                w, z = 4.1 - k * 0.62, 1.6 + k * 1.9
                s.hull([(e * w, 0.4 * sign, z - 0.6), (e * w, 0.4 * sign, z + 0.6), (e * (w - 0.7), 0.4 * sign, z), (e * (w - 0.1), -1.5 * sign, z)], BONE)
        kit.mesh(f"AZ_KRAKEN_BEAK_{part}", s, anim="Sway", pivot=(0, 0, 0), seat="free")
    kit.fit("AZ_KRAKEN_HEAD", "AZ_KRAKEN_BEAK_UPPER", (0, 6.4, 21))
    kit.fit("AZ_KRAKEN_HEAD", "AZ_KRAKEN_BEAK_LOWER", (0, 2.4, 21))
    s, lid = Reef(), Reef()
    for e in (-1, 1):
        s.rock((e * 9.9, 19, 20.6), (7, 6.8, 5), GLOW, 5, 40)
    for e in (-1, 1):
        lid.hull([(e * 9.9 + x, 19 + y, 23.15 - abs(y) * 0.32) for x, y in ((0, 3), (-0.75, 0), (0.75, 0), (0, -3))] + [(e * 9.9, 19, 21.5)], TAR)
    kit.mesh("AZ_KRAKEN_EYES_GLOW", s, solid=False, anim="Pulse", effect="Glow")
    kit.mesh("AZ_KRAKEN_PUPILS", lid, solid=False)
    for n in ("AZ_KRAKEN_EYES_GLOW", "AZ_KRAKEN_PUPILS"):
        kit.fit("AZ_KRAKEN_HEAD", n)

    # An arm that rears and curls towards +Z. The lower half stands still, the rest sways from the joint.
    turns = [-1, -2, -3, 1, 3, 4, 2, -6, -11, -15, -18, -21, -25, -28, -31, -34, -37, -40, -42]
    path = curl((0, -5, 0), 97, turns, [6.2 - 0.19 * k for k in range(19)])
    radii = [5.2 * (1 - k / 20.5) ** 0.85 for k in range(20)]
    s = Reef()
    arm(s, path[:9], radii[:9], first=2)
    s.lathe([(7.4, -2.5), (6.6, 0.2), (5.2, 1.4)], (STONE_DARK, STONE_DARK), 11)
    for k in range(9):  # ground it broke through
        a = 2 * math.pi * k / 9
        with s.at(math.sin(a) * 7.6, 0, math.cos(a) * 7.6, math.degrees(a)):
            block(s, (0, 0.6, 0), (4.6 + k % 2, 2.4, 5.2), STONES[k % 4], 0.5, (k * 37) % 20 - 10, -28 - k % 3 * 8, k % 2 * 8 - 4)
            if k % 2:
                block(s, (0, 1.9, -0.4), (3.6, 0.7, 4), TURF_DARK, 0.3, (k * 37) % 20 - 10, -28 - k % 3 * 8, 4)
    kit.mesh("AZ_KRAKEN_ARM", s, seat="free")
    joint, s = path[8], Reef()
    arm(s, [p - joint for p in [path[7] * 0.4 + path[8] * 0.6, *path[8:]]], [radii[8] * 0.97, *(q * 1.02 for q in radii[8:])], first=1)
    kit.mesh("AZ_KRAKEN_ARM_TIP", s, anim="Sway", seat="free")
    kit.fit("AZ_KRAKEN_ARM", "AZ_KRAKEN_ARM_TIP", joint)

    s = Reef()  # an arm slapped over the ring's edge: jump it, or be under it
    path = curl((0, -4, -8), 84, [2, -12, -22, -28, -24, -14, -6, 0, 8, 16, 26, 34, 40, 44], [3.6, 3.6, 3.4, 3.4, 3.2, 3.2, 3, 3, 2.8, 2.6, 2.4, 2, 1.7, 1.3])
    arm(s, path, [3.4 * (1 - k / 15.5) ** 0.7 for k in range(15)], under=(0, 0, 1), first=1)
    kit.mesh("AZ_KRAKEN_SLAP", s, anim="Sway", pivot=(0, 0, -8), seat="free")
    mark(kit, "AZ_KRAKEN_SLAP", "SLAM", (0, 0, 8), (7, 6, 18), "hazard")

    # The ship's bow, its stem at +X in ship axes, tilted nose down over the ring.
    ship, at, tilt = Reef(), np.array((0, 73, 16)), dict(yaw=-90, roll=-24)
    ship.clinker(56, 22, 15, (NAVY, NAVY, SAIL, CORAL, CORAL_DARK, TAR), WOOD_DARK, strakes=9, rows=14, rise=1.75, stern=0.93, thick=0.9, lap=0.28, rail=GOLD)
    for k in range(9):  # deck planks and a broken stern
        ship.box((-27 + k * 5.4, 13.2, 0), (5.2, 0.8, 19.4 if k < 5 else 19.4 - (k - 4) ** 2 * 0.95), TIMBERS[k % 3])
    for k in range(17):
        z, y = -10 + k * 1.25, 1.5 + abs(k - 8) ** 1.55 * 0.5
        ship.hull([(-26, y + e, z + f) for e in (-1.1, 1.3) for f in (-0.55, 0.55)] + [(-31 - (k * 7 % 5) * 1.5, y + 0.4, z), (-30, y - 0.5, z + 0.4)], (WOOD_DARK, WOOD, TAR)[k % 3])
    for x in (-15, -5, 5):  # gun ports, lids up
        for e in (-1, 1):
            ship.box((x, 9.6, e * 10.4), (3.6, 3.2, 1.4), TAR).box((x, 12.0, e * 11.6), (4.0, 0.5, 3.0), CORAL, roll=0, pitch=e * 24)
            ship.beam((x, 9.4, e * 9), (x, 9.0, e * 13.4), 1.9, IRON, 8)
            ship.beam((x, 9.0, e * 13.0), (x, 8.95, e * 13.7), 2.3, IRON_LIGHT, 8)
    ship.beam((20, 19.5, 0), (47, 30, 0), 2.0, WOOD_PALE, 8).beam((26, 21.8, 0), (26, 18, 0), 1.0, WOOD_DARK)
    for x in (28, 34, 40):
        hoop(ship, (x, 19.5 + (x - 20) * 0.389, 0), (27, 10.5, 0), 1.0, 0.7, 0.25, IRON, 8)
    tube(ship, [(24, 13.5, 0), (30, 17, 0), (35, 18, 0), (39, 21.5, 0), (45, 20.5, 0)], [2.4, 2.1, 1.7, 1.5, 0], GOLD, 7)  # swordfish figurehead
    for e in (-1, 1):
        ship.hull([(34, 18.5, 0), (37, 20, 0), (31, 21, e * 4.5), (33, 18, e * 1.4)], GOLD)
        ship.rock((38, 21.6, e * 1.2), (1.1, 1.1, 0.7), TAR, 2, 9)
    ship.lathe([(1.7, 12), (1.6, 24), (1.45, 33)], WOOD, 10, (-6, 0, 0))  # broken foremast
    for k in range(6):
        a = k * 1.05
        spike(ship, (-6 + math.cos(a) * 1.0, 32, math.sin(a) * 1.0), (-6 + math.cos(a) * 1.3, 35 + k % 3 * 1.8, math.sin(a) * 1.3), 0.7, WOOD_PALE, 4)
    ship.beam((-6.4, 27.5, -15), (-6.2, 29.5, 13), 1.2, WOOD_DARK, 7)
    for e in (-1, 1):
        ship.rope((-6, 30, 0), (4, 15.5, e * 10), 0, 0.35, 2, ROPE, 4).rope((-6, 30, 0), (-14, 15.5, e * 10), 0, 0.35, 2, ROPE, 4)
    ship.rope((-6, 32, 0), (44, 29, 0), 1.5, 0.4, 5, ROPE, 4)
    s = Reef()
    place = lambda p: Shape._set([p], at, **tilt)[0]  # noqa: E731
    pose(s, ship, at, **tilt)
    kit.mesh("AZ_KRAKEN_SHIP", s, seat="free")
    s = Reef()  # torn foresail on the hanging yard
    a, b = place((-6.4, 27.5, -14)), place((-6.2, 29.5, 12.5))
    drape(s, a, b, b + (1, -15, 4), a + (-1, -12, 6), lambda i, j: CORAL if i % 4 < 2 else SAIL, 8, 5, 2.4, 0.5, (0, 0, 1), 0.2)
    for k in range(4):
        q = a + (b - a) * (k + 0.5) / 4
        s.hull([q + (e, -13, 5 + f) for e in (-1.7, 1.7) for f in (0, 0.2)] + [q + (0.8, -17 - k % 2 * 3, 7)], CORAL if k % 2 else SAIL)
    kit.mesh("AZ_KRAKEN_SAIL", s, solid=False, anim="Sway", pivot=(a + b) / 2)
    kit.fit("AZ_KRAKEN_SHIP", "AZ_KRAKEN_SAIL")
    for name, e, along in (("L", -1, -13.5), ("R", 1, 6.5)):  # arms wound round the hull
        s = Reef()
        path = [(e * 24, -6, 2), (e * 28, 10, -3), (e * 30, 26, -8), (e * 27, 43, -9), (e * 20, 56, -4)]
        for k in range(17):
            t = k / 16
            a = math.radians(-25 + 410 * t)
            path.append(place((along + 11 * t, 9 - math.sin(a) * (9.6 - 2 * t), e * math.cos(a) * (13.8 - 1.5 * t))))
        path.append(path[-1] + (e * 2, -4, 3))
        path = [*smooth(path[:6])[:-1], *path[5:]]
        arm(s, path, [5.2 - 0.1 * k if k < 10 else 4.2 - (k - 10) * 0.2 for k in range(len(path))], under=(-e, 0, 0), first=1)
        kit.mesh(f"AZ_KRAKEN_GRIP_{name}", s, seat="free")
    s = Reef()  # anchor swinging from the bow
    chain(s, (0, 0, 0), (0, -17, 0), 2.3, IRON)
    with s.at(0, -33, 0):
        anchor(s, 15)
        for e in (-1, 1):
            spike(s, (e * 5.6, 5.8, 0), (e * 8.2, 9.4, 0), 1.2)
    kit.mesh("AZ_SWING_ANCHOR", s, anim="Sway", seat="free")
    mark(kit, "AZ_SWING_ANCHOR", "SWING", (0, -33, 0), (16, 16, 4), "hazard")
    kit.fit("AZ_KRAKEN_SHIP", "AZ_SWING_ANCHOR", place((30, 19, 0)))
    s = Reef()
    s.rope((0, 0.3, 0), (0, -2.2, 0), 0, 0.3, 1, IRON, 4)
    s.lathe([(2.0, -3.5), (1.8, -3.0), (0.6, -2.2), (0.3, -1.9)], (GOLD, NAVY, GOLD), 8).lathe([(0.5, -8.0), (1.5, -7.4), (1.6, -6.9)], (GOLD, GOLD), 8)
    for k in range(6):
        a = k * math.pi / 3
        s.beam((math.cos(a) * 1.4, -7, math.sin(a) * 1.4), (math.cos(a) * 1.75, -3.3, math.sin(a) * 1.75), 0.28, GOLD)
    kit.mesh("AZ_SHIP_LANTERN", s, solid=False, anim="Sway")
    kit.fit("AZ_SHIP_LANTERN", "AZ_LAMP_GLOW", (0, -6.9, 0), scale=1.4)
    for e in (-1, 1):
        kit.fit("AZ_KRAKEN_SHIP", "AZ_SHIP_LANTERN", place((-6.3, 28.4 + e * 0.8, e * 12)))


def ring(kit):
    rose = floor(((0, 7, 1, 2), (7, 14, 10, 0), (14, 20, 15, 1), (20, 28, 18, 0), (28, 30.5, 26, 2), (30.5, 40.5, 24, 0)), 0.6,
                 ((STONE, 0x8F8A77, 0xA49C86, 0x99927E), (PALE, 0xB4A788, 0xBAAD8F), (NAVY, 0x3A5168, 0x354A5E)), SHADE, 4, 0.16)
    for k in range(8):  # compass rose let into the stone, a hair above it
        with rose.at(yaw=k * 45):
            w, tip = (2.8, 25) if k % 2 == 0 else (1.9, 17)
            for e in (-1, 1):
                rose.hull([(0, y, 6.2) for y in (0.3, 0.86)] + [(e * w, y, 9.5) for y in (0.3, 0.8)] + [(0, y, tip) for y in (0.3, 0.8)], (CORAL if e > 0 else CORAL_DARK) if k % 2 == 0 else (GOLD if e > 0 else 0x94702F))
    rose.lathe([(5.4, 0.3), (5.4, 0.82), (4.6, 0.95)], GOLD, 16).lathe([(4.2, 0.5), (4.2, 1.0)], NAVY, 12)
    kit.mesh("AZ_RING_FLOOR", rose, seat="free")
    for k, a in enumerate((45, 135, 225, 315)):
        mark(kit, "AZ_RING_FLOOR", f"SPAWN_{k + 1}", (math.sin(math.radians(a)) * 30, 0.7, math.cos(math.radians(a)) * 30), (5, 7, 5), "spawn")
    mark(kit, "AZ_RING_FLOOR", "SPAWN_BOSS", (0, 0.9, 0), (9, 12, 9), "spawn")

    s, r = Reef(), np.random.default_rng(8)  # a quarter of the raised lip, middle at +Z
    for k in range(9):
        a0, a1 = (math.radians(90 + e) for e in (-35.5 + k * 71 / 9, -35.5 + (k + 1) * 71 / 9 - 0.35))
        c = [(math.cos(a), math.sin(a)) for a in (a0, a1)]
        s.hull([(x * q, y, z * q) for x, z in c for q, y in ((40.7, -1.5), (46.6, -3), (46.2, 0.4), (40.7, 2.8), (44.8, 2.8))], STONES[r.integers(4)])
        s.hull([(x * q, y, z * q) for x, z in c for q, y in ((40.4, 2.7), (45.2, 2.7), (45.2, 3.5), (44.6, 3.9), (41, 3.9), (40.4, 3.5))], TIMBERS[k % 3])
        s.hull([(x * q, y, z * q) for x, z in c for q, y in ((40.2, 1.0), (40.8, 0.9), (40.8, 2.3), (40.2, 2.2))], CORAL if k % 2 else SAIL)
    for k, deg in enumerate(np.linspace(-33, 33, 7)):  # ship's ribs, sharpened, shod with iron
        with s.at(yaw=deg):
            tall = 9 + (k % 2) * 3.5
            limb(s, [(0, -2, 45.5), (0, 2.6, 47.6), (0, tall * 0.6, 48.2), (0, tall, 45.4)], [1.3, 1.25, 0.95, 0.12], lambda i, _: IRON if i == 0 else TIMBERS[k % 3] if i < 2 else IRON_LIGHT, 6, (0, 0, -1), 0.05)
            hoop(s, (0, 3.2, 47.7), (0, 1, 0.12), 1.12, 0.8, 0.3, IRON, 7)
    for k in range(6):
        a, b = math.radians(-33 + k * 11), math.radians(-22 + k * 11)
        chain(s, (math.sin(a) * 46.6, 4.8, math.cos(a) * 46.6), (math.sin(b) * 46.6, 4.8, math.cos(b) * 46.6), 1.0, IRON, 0.9) if k % 2 == 0 else None
    kit.mesh("AZ_RING_LIP", s, seat="free")

    s = Reef()  # gate: worn ramp between two leaning bollards
    for k, (z, y) in enumerate(((41.8, 0.55), (45.2, 0.35), (48.6, 0.05))):
        for x in (-3.4, 3.4):
            block(s, (x, y - 1, z), (6.5, 2, 3.2), STONES[(k * 2 + (x > 0)) % 4], 0.25, (k - 1) * 1.5)
    for e in (-1, 1):
        s.hull([(e * 9 + x, -2.5, 45 + z) for x in (-3, 3) for z in (-3.4, 3.4)] + [(e * 9 + x, 3.4, 45 + z) for x in (-2.4, 2.4) for z in (-2.8, 2.8)], STONE_DARK)
        s.hull([(e * 9 + x, y, 45 + z) for y in (3.3, 4.6) for x in (-2.8, 2.8) for z in (-3.2, 3.2)], STONE)
        top = (e * 12.2, 21, 46.5)
        limb(s, [(e * 9, 3, 45), (e * 9.6, 10, 45.2), (e * 10.8, 16, 45.8), top], [1.9, 1.75, 1.6, 1.5], lambda i, k: TIMBERS[(i + k) % 3], 9, (0, 0, -1), 0.05, seed=2)
        limb(s, [np.array(top) - (e * 0.4, 1, 0.3), (e * 13.2, 24, 47.2), (e * 13, 28.5, 46.4), (e * 11, 33, 44)], [1.9, 1.5, 1.0, 0], lambda i, k: (BONE, BONE_DARK)[(i + k) % 3 == 0], 7, (0, 0, -1), 0.05)
        for y, q in ((6, 1.85), (12.4, 1.72), (20, 1.6)):
            hoop(s, (e * (9.1 + (y - 4) ** 2 * 0.011), y, 45 + (y - 4) * 0.08), (e * 0.12, 1, 0.05), q, 1.0, 0.32, CORAL_DARK if y == 12.4 else IRON, 9)
        for k in range(4):
            a = k * 1.571 + 0.4
            spike(s, (e * 9.1 + math.cos(a) * 1.9, 6, 45 + math.sin(a) * 1.9), (e * 9.1 + math.cos(a) * 4, 6.8, 45 + math.sin(a) * 4), 0.55)
        s.beam((e * 11.0, 18.4, 45.8), (e * 17.8, 19.4, 45.6), 0.8, IRON, 6)
        spike(s, (e * 17.4, 19.3, 45.6), (e * 20, 20.1, 45.6), 0.7)
    chain(s, (-11.6, 19, 46), (11.6, 19, 46), 1.9, IRON, 3.4)
    kit.mesh("AZ_RING_GATE", s, seat="free")
    for e in (-1, 1):
        kit.fit("AZ_RING_GATE", "AZ_BANNER", (e * 14.9, 18.6, 45.7))
    s = Reef()  # the boom that shuts it: drawn up along the left post, hinged at its foot
    s.beam((0, -0.5, 0), (0, 15, 0), 1.3, WOOD_DARK, 7)
    for y in (2.5, 5.5, 8.5, 11.5, 14.2):
        hoop(s, (0, y, 0), (0, 1, 0), 0.7, 0.5, 0.18, IRON, 7)
        for e in (-1, 1):
            spike(s, (0, y, 0), (e * 0.3, y + 0.2, 3.4 * e), 0.42)
    s.beam((0, 0, -1.4), (0, 0, 1.4), 1.0, IRON_LIGHT, 8)
    kit.mesh("AZ_RING_BOOM", s, anim="Sway", seat="free")
    mark(kit, "AZ_RING_BOOM", "GATE", (0, 0, 0), (3, 15, 7), "trigger")
    kit.fit("AZ_RING_GATE", "AZ_RING_BOOM", (-6.4, 1.6, 45))

    s = Reef()  # start bell between two ship's knees
    for e in (-1, 1):
        limb(s, [(e * 5.4, -2, 0), (e * 5.8, 4, 0), (e * 5.2, 9, 0), (e * 2.8, 12.4, 0), (0, 13.6, 0)], [1.3, 1.1, 1.0, 0.95, 0.9], TIMBERS[e], 7, (0, 0, 1), 0.06)
        block(s, (e * 5.4, 0.2, 0), (4, 1.8, 4), STONE_DARK, 0.4)
        spike(s, (e * 5.4, 8.8, 0), (e * 8.4, 12.6, 0), 0.8)
    s.box((0, 13.2, 0), (2.2, 2, 2.2), IRON)
    kit.mesh("AZ_BELL_FRAME", s, seat="free")
    s = Reef()
    s.beam((0, 0.4, 0), (0, -1.3, 0), 0.7, IRON, 6)
    s.lathe([(2.7, -6.0), (2.75, -5.5), (2.05, -4.2), (1.65, -2.6), (1.2, -1.5), (0.5, -1.1)], (GOLD, 0xA37A34, GOLD, 0xA37A34, GOLD), 14)
    s.lathe([(2.4, -6.05), (2.3, -5.9)], TAR, 14).beam((0, -5, 0), (0, -7, 0), 0.4, IRON, 5).rock((0, -7, 0), (1.3, 1.3, 1.3), IRON_LIGHT, 1, 12).rope((0, -7.4, 0), (0.4, -10.4, 0), 0, 0.35, 2, ROPE, 4)
    kit.mesh("AZ_BELL", s, anim="Sway", seat="free")
    mark(kit, "AZ_BELL", "START", (0, -10, 0), (6, 10, 6), "trigger")
    kit.fit("AZ_BELL_FRAME", "AZ_BELL", (0, 12.4, 0))

    s = Reef()  # harpoon rack
    for x in (-3.4, 3.4):
        s.beam((x, -1.2, 0.9), (x, 7.6, -0.7), 0.8, WOOD_DARK, 6)
        s.box((x, 0.2, 0), (1.5, 1, 3.6), WOOD)
        spike(s, (x, 7.4, -0.65), (x, 9.6, -1.0), 0.6)
    for y, z in ((2.2, 0.35), (4.3, 0), (6.4, -0.4)):
        s.box((0, y, z), (7.6, 0.6, 0.5), WOOD)
        for x in (-1.9, 1.9):
            s.beam((x, y, z), (x, y + 0.1, z + 1.7), 0.35, IRON, 5).beam((x, y, z + 1.6), (x, y + 0.8, z + 1.8), 0.32, IRON, 5)
    kit.mesh("AZ_WEAPON_RACK", s, seat="free")
    for k, (y, z) in enumerate(((2.35, 1.2), (4.45, 0.85), (6.55, 0.45))):
        kit.show("AZ_WEAPON_RACK", f"RACK_{k + 1}", (0, y, z), (5, 1.2, 1.4), "AZ_STAND_LONG")
    cover(kit)
    stand(kit)


def cover(kit):
    s = Reef()  # capstan: drum stays, head turns
    s.lathe([(5, -1), (5, 0.7), (4.4, 1.1), (3.2, 1.3), (2.6, 4.2)], (TAR, WOOD, IRON, WOOD_DARK), 14)
    for k in range(7):
        a = k * 2 * math.pi / 7
        with s.at(yaw=k * 360 / 7):
            s.hull([(x, y, z) for x in (-0.45, 0.45) for y, z in ((0.6, 4.7), (0.6, 2.8), (4.0, 2.5), (3.6, 3.1))], WOOD_PALE)
    for y in (2.0, 2.7, 3.4):
        hoop(s, (0, y, 0), (0, 1, 0), 3.1, 0.55, 0.45, ROPE, 14)
    kit.mesh("AZ_CAPSTAN", s, seat="free")
    s = Reef()
    s.lathe([(2.8, 0), (3.7, 0.5), (3.7, 2.2), (3.0, 3.0), (1.2, 3.4)], (IRON, CORAL, IRON, CORAL_DARK), 12)
    for k in range(6):
        a = k * math.pi / 3
        c, d = math.cos(a), math.sin(a)
        s.beam((c * 2, 1.35, d * 2), (c * 9.4, 1.5, d * 9.4), 1.0, WOOD_PALE, 6).beam((c * 8.6, 1.5, d * 8.6), (c * 9.8, 1.5, d * 9.8), 1.35, IRON, 6)
        spike(s, (c * 9.6, 1.5, d * 9.6), (c * 11.8, 1.5, d * 11.8), 0.6)
    kit.mesh("AZ_CAPSTAN_HEAD", s, anim="Spin", seat="free")
    mark(kit, "AZ_CAPSTAN_HEAD", "SWEEP", (0, 0.4, 0), (24, 2.4, 24), "hazard")
    kit.fit("AZ_CAPSTAN", "AZ_CAPSTAN_HEAD", (0, 4.2, 0))

    s = Reef()  # great gun on its truck: the barrel is loose
    for e in (-1, 1):
        s.hull([(e * 2.6 + x, y, z) for x in (-0.6, 0.6) for y, z in ((0.9, -6), (0.9, 5.4), (4.6, 4.6), (4.6, 1.6), (3.3, -1), (3.3, -3), (2.2, -6))], CORAL_DARK if e > 0 else CORAL)
        for z in (-4.2, 3.6):
            s.cylinder((e * 3.4 - 0.5, 0.95, z), 1.5, 1.0, WOOD_DARK, 12, roll=-90)
            s.cylinder((e * 3.4 - 0.65, 0.95, z), 0.5, 1.3, IRON_LIGHT, 7, roll=-90)
        s.ring((e * 3.3, 2.4, -2), 0.8, 0.25, IRON, 8, "x")
    s.box((0, 1.7, -0.6), (4.8, 1.1, 9), WOOD_DARK).box((0, 2.6, -4.6), (2.4, 1.4, 2.6), WOOD)
    for k, p in enumerate(((5.6, 0.3, -3), (6.9, 0.3, -1.2), (5.4, 0.3, -0.6), (6.0, 1.9, -1.6))):
        s.rock(p, (2.1, 2.1, 2.1), IRON, 1, 26)
    kit.mesh("AZ_CANNON", s, seat="free")
    s = Reef()
    with s.at():
        rows = [(0.5, -7.6), (1.0, -7.2), (0.7, -6.7), (2.2, -6.0), (2.3, -4.6), (2.05, -4.4), (1.95, -0.6), (2.15, -0.4), (2.1, 0.4), (1.75, 0.6), (1.5, 6.6), (1.95, 7.0), (2.0, 8.0), (1.5, 8.2), (1.05, 8.1), (1.0, 7.0)]
        g = Reef().lathe(rows, (IRON, IRON_LIGHT, IRON, IRON, IRON_LIGHT, IRON, IRON_LIGHT, GOLD, IRON_LIGHT, IRON, IRON_LIGHT, CORAL_DARK, IRON_LIGHT, TAR, TAR), 14)
        pose(s, g, (0, 0, 0), pitch=84)
        s.beam((-3.2, 0, 0), (3.2, 0, 0), 0.9, IRON_LIGHT, 8)
    kit.mesh("AZ_CANNON_BARREL", s, anim="Sway", effect="Smoke", emit=(0, 0.9, 8.6), seat="free")
    mark(kit, "AZ_CANNON_BARREL", "SHOT", (0, 0, 14), (4, 4, 10), "hazard")
    kit.fit("AZ_CANNON", "AZ_CANNON_BARREL", (0, 4.6, 2.6))

    s, r = Reef(), np.random.default_rng(4)  # broken mast to climb
    limb(s, [(0, -3, 0), (0.6, 6, 0), (1.6, 13, 0.4), (2.6, 18, 0.6)], [2.4, 2.2, 2.0, 1.9], lambda i, k: TIMBERS[k % 3], 11, ridge=0.04)
    for k in range(8):
        a = k * 0.785
        spike(s, (2.6 + math.cos(a) * 1.4, 17, 0.6 + math.sin(a) * 1.4), (3 + math.cos(a) * 1.7, 19.5 + k * 5 % 4 * 1.3, 0.6 + math.sin(a) * 1.7), 0.75, WOOD_PALE, 4)
    for y, q in ((2, 2.5), (9, 2.3), (15.6, 2.15)):
        hoop(s, (y * 0.1, y, 0.1), (0.1, 1, 0), q, 1.1, 0.35, IRON, 11)
    for k in range(5):
        a = 0.5 + k * 2 * math.pi / 5
        s.hull([(math.cos(a + e) * q, y, math.sin(a + e) * q) for e in (-0.4, 0.4) for q, y in ((2, -1), (6.2, -1), (2, 1.9), (5.0, 0.9))], STONES[k % 4])
    block(s, (-3.4, 5.0, 0), (7, 0.9, 6), WOOD, 0.2, 4)
    block(s, (4.6, 9.6, -0.6), (7, 0.9, 5.4), WOOD_PALE, 0.2, -6)
    s.beam((-6.2, -0.6, 2), (-5.6, 5, 2), 0.8, WOOD_DARK).beam((-6.2, -0.6, -2), (-5.6, 5, -2), 0.8, WOOD_DARK).beam((1.4, 5.2, -0.6), (6.8, 9.2, -0.6), 0.8, WOOD_DARK)
    s.beam((-4.6, 14, 3.2), (8.4, 12.2, -2), 1.1, WOOD_DARK, 7)
    kit.mesh("AZ_MAST_STUMP", s, seat="free")

    s = Reef()  # torn side of a hull stood up as a wall
    for k in range(6):
        x = -8 + k * 3.2
        limb(s, [(x, -2, 1.6), (x, 2, 0.6), (x, 6, 0.4), (x + 0.3, 8.6 + k * 7 % 4, 1.6)], [0.85, 0.8, 0.7, 0.3], WOOD_DARK, 6, (0, 0, 1), 0.05)
    for j in range(5):
        x0, x1 = -9.2 + (j * 5 % 3) * 0.7, (9.4, 9.0, 7.2, 5.0, 0.8)[j]
        y = 0.9 + j * 1.6
        n = 3
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n - 0.12
            s.hull([(q, y + e, -0.45 - 0.14 * (j % 2) + f + (0.5 if y < 2 else 0)) for q in (a, b + r.uniform(-0.3, 0.3)) for e in (-0.8, 0.78) for f in (0, 0.55)], ((NAVY, 0x3A5168), (NAVY, 0x3A5168), (SAIL, 0xAFA286), (CORAL, CORAL_DARK), (CORAL, CORAL))[j][i % 2])
    s.barrel((-5.4, -0.2, 4.4), 1.9, 4.6, WOOD, IRON).barrel((-1.6, -0.2, 4.8), 1.9, 4.6, WOOD_PALE, IRON).crate((3.4, -0.1, 4.4), 4.4, WOOD_PALE, WOOD_DARK, 12)
    kit.mesh("AZ_HULL_WALL", s, seat="free")


def stand(kit):
    """Watchers' stand: three ledges of wrecked deck under a torn awning, front at +Z... a climb of five studs at a time."""
    s = Reef()
    for j, (y, z) in enumerate(((4.2, 4), (8.6, -1.4), (13, -6.8))):
        for k in range(9):
            block(s, (-12 + k * 3, y - 0.4, z + (k * 5 % 3 - 1) * 0.25), (2.88, 0.8, 6.2), TIMBERS[(k + j) % 3], 0.15)
        s.box((0, y - 1.3, z + 2.5), (27, 1.1, 0.9), WOOD_DARK)
        for k, x in enumerate((-12.4, -4.2, 4.2, 12.4)):
            s.beam((x, -9, z + 2.2), (x, y - 1, z + 2.2), 1.25, WOOD_DARK if k % 2 else TAR, 7)
        s.box((0, y - 2.9, z + 3.0), (27.6, 1.5, 0.35), (NAVY, SAIL, CORAL)[j])
    for x in (-12.4, 12.4):
        s.beam((x, 13, -9.2), (x * 1.04, 25, -8.4), 1.2, WOOD, 7).beam((x, 4, 6.4), (x, 19, 5.4), 1.1, WOOD, 7).beam((x, 13.4, -9), (x, 18.4, 5.4), 0.7, WOOD_DARK, 6)
        spike(s, (x * 1.04, 24.6, -8.4), (x * 1.08, 29, -8), 0.9)
    s.beam((-13.6, 24.6, -8.4), (13.6, 24.6, -8.4), 1.0, WOOD, 7).beam((-13.4, 18.8, 5.4), (13.4, 18.8, 5.4), 0.9, WOOD, 7)
    kit.mesh("AZ_WATCH_STAND", s, seat="free")
    s = Reef()
    drape(s, (-13, 24.8, -8.4), (13, 24.8, -8.4), (13, 19, 5.6), (-13, 19, 5.6), (CORAL, CORAL, SAIL), 9, 5, 1.6, 0.3, (0, -1, 0), 0.22)
    for k in range(9):
        x = -11.5 + k * 2.9
        s.hull([(x + e, 19.1, 5.6 + f) for e in (-1.4, 1.4) for f in (0, 0.2)] + [(x, 16.6 - k % 2, 6)], CORAL_DARK if k % 3 else SAIL)
    kit.mesh("AZ_WATCH_AWNING", s, solid=False, anim="Sway", pivot=(0, 24.8, -8.4))
    kit.fit("AZ_WATCH_STAND", "AZ_WATCH_AWNING")


def lay_ring(kit):
    p = Spot(kit, "Azure Coast", "ring")
    p.put("AZ_RING_FLOOR")
    for k in range(4):
        p.put("AZ_RING_LIP", yaw=90 * k)
        p.put("AZ_RING_GATE", yaw=45 + 90 * k)
    for k in (0, 1, 2):  # the beast's side has none
        a = math.radians(90 * k)
        p.put("AZ_BRAZIER", math.sin(a) * 42.8, 3.8, math.cos(a) * 42.8, 90 * k)
    p.drop("AZ_KRAKEN_HEAD", -80, 0, 90, sink=6)
    p.put("AZ_KRAKEN_SHIP", -80, 0, 0, 90)
    p.put("AZ_KRAKEN_GRIP_L", -80, 0, 0, 90)
    p.put("AZ_KRAKEN_GRIP_R", -80, 0, 0, 90)
    for x, z, yaw, k in ((-50, -58, 45, 1.0), (-52, 56, 130, 0.92), (6, -66, 5, 0.72), (14, 65, 185, 0.78)):
        p.drop("AZ_KRAKEN_ARM", x, z, yaw, k)
    p.put("AZ_KRAKEN_SLAP", -47, 0, -16, 75)
    p.put("AZ_KRAKEN_SLAP", -46, 0, 18, 108, 0.85)
    for x, z in ((-16, -14), (12, 24), (22, -20)):
        p.put("AZ_BLOWHOLE", x, 0.55, z, x * 7)
    p.put("AZ_CAPSTAN", 20, 0.6, 6)
    p.put("AZ_CANNON", 4, 0.6, -28, 250)
    p.put("AZ_MAST_STUMP", -12, 0.6, 27, 200)
    p.put("AZ_HULL_WALL", -22, 0.6, 4, 80)
    p.drop("AZ_WATCH_STAND", 60, 0, -90, sink=0)
    p.drop("AZ_BELL_FRAME", 44, 44, 45)
    p.drop("AZ_WEAPON_RACK", 52, 30, -60)
    p.drop("AZ_WEAPON_RACK", 52, -30, -120)
    for k in range(9):
        a = math.radians(20 + k * 41)
        p.drop("AZ_RUBBLE", math.sin(a) * 50.5, math.cos(a) * 50.5, k * 77, 0.8 + k % 3 * 0.25)
    p.view("ring_far", (190, 62, 170), (-30, 30, 0))
    p.view("ring_eye", (30, 6.2, 30), (-50, 32, -6))
    p.view("ring_gate", (66, 7, 66), (0, 22, 0))
    p.view("ring_cover", (-34, 6.2, 26), (14, 5, -10))
    p.view("ring_stand", (28, 8, 14), (60, 10, 0))
    p.view("ring_ship", (-20, 40, 70), (-60, 58, 0))
    p.view("ring_top", (70, 95, 50), (-25, 10, 0))


# ---------------------------------------------------------------- the climb
def fang(h):
    """Middle x, z and radius of the stack at a height. It leans out over the falling ground at -X."""
    h = min(max(h, 0), 80)
    return 13 - 37 * (h / 80) ** 2.3, 3 * math.sin(h / 14), 22 * (1 - h / 100) ** 0.8 + 4 * math.exp(-h / 4)


def foothold(a, h, out):
    """A point off the stack's face: bearing in degrees (0 is +Z, 90 is +X), height, and studs out from it."""
    x, z, r = fang(h)
    return np.array((x + math.sin(math.radians(a)) * (r + out), h, z + math.cos(math.radians(a)) * (r + out)))


# The way up: piece, height of its top, studs out from the rock to its middle, distance from the one before.
ROUTE = [("ROCK", 5, 3.4, 0), ("PLANK", 10, 4.2, 15), ("PLANK", 15, 4.2, 16.5), ("BOAT", 19, 5.0, 17.5), ("ROCK", 24, 3.8, 16.5), ("WHEEL", 28.5, 6.4, 16.5), ("PLANK", 33, 4.4, 17.5), ("CRUMBLE", 38, 5.2, 15.5),
         ("ROCK", 43, 5.0, 15), ("BOAT", 47, 5.6, 17.5), ("WHEEL", 51.5, 6.4, 17), ("PLANK", 56, 4.4, 17), ("CRUMBLE", 60.5, 4.6, 15.5), ("PLANK", 65, 4.8, 15.5), ("BOAT", 69, 6.4, 16), ("ROCK", 73.5, 6.0, 13.5)]


def way():
    """Bearing and place of every foothold."""
    out, a = [], -20.0
    for piece, h, off, gap in ROUTE:
        while out and math.hypot(*(foothold(a, h, off) - out[-1][2])[[0, 2]]) < gap:
            a += 1
        out.append((piece, a, foothold(a, h, off)))
    return out


def stack(kit):
    s, r = Reef(), np.random.default_rng(11)
    sides, rows, tones, h = 22, [], [], -4.0
    a = np.arange(sides) * 2 * math.pi / sides
    form = 1 + 0.06 * np.sin(3 * a + 0.6) + 0.05 * np.sin(5 * a + 2) - 0.09 * (np.arange(sides) % 7 == 3)  # clefts run the whole way up
    wear = np.zeros(sides)

    def row(h, k, wild=0.02):
        x, z, q = fang(h)
        w = q * k * form * (1 + wear + r.uniform(-wild, wild, sides))
        rows.append([(x + math.sin(t) * w[j], h + r.uniform(-0.3, 0.3), z + math.cos(t) * w[j]) for j, t in enumerate(a)])
    n = 0
    while h < 77:
        thin = n % 3 == 2
        bed = min(r.uniform(2.0, 2.8) if thin else r.uniform(5.5, 9.5), 78.2 - h)
        blocks = np.repeat(r.uniform(-0.085, 0.06, sides // 2 + 1), 2)[n % 2:][:sides]  # each bed breaks away in blocks two faces wide
        wear = blocks * (0.4 if thin else 1)
        for f, k in ((0.03, 0.9 if thin else 1.0), (0.5, 0.9 if thin else 1.03), (0.88, 0.92 if thin else 1.05), (0.99, 0.9 if thin else 0.97)):
            row(h + bed * f, k)
        tones += [(BED, BED, BED, BED) if thin else (PALE, WARM, PALE, TURF if n % 2 else BED)][0]
        h, n = h + bed, n + 1
    s.strip(rows, [tones[i] if tones[i] != TURF or (k * 7 + i) % 5 < 3 else BED for i in range(len(rows) - 1) for k in range(sides)] + [TAR, TURF_DARK])
    for k in range(26):  # fallen blocks and turf caught on the beds, broken buttresses at the foot
        b, y = r.uniform(0, 360), r.uniform(3, 70)
        p, q = foothold(b, y, -0.6), r.uniform(1.6, 3.4)
        s.rock(p, (q * 1.4, q, q * 1.4), (BED, STONE, TURF_DARK, PALE)[k % 4], k, 12)
    for k in range(11):  # fallen beds banked round the foot
        b = k * 32.7 + 12
        q = r.uniform(5, 9)
        s.rock(foothold(b, q * 0.12, 1.2), (q * 1.25, q, q * 1.1), (WARM, BED, PALE, STONE)[k % 4], 40 + k, 15)
    kit.mesh("AZ_FANG", s, seat="free")

    s = Reef()  # plank ledge: +Z is away from the rock
    for k in range(5):
        block(s, (-3.2 + k * 1.6, -0.4, 0.1 * (k % 2)), (1.52, 0.8, 7.4 - k * 3 % 2), TIMBERS[k % 3], 0.14)
    for x in (-2.8, 2.8):
        s.beam((x, -1.2, -6), (x, -1.2, 3.6), 0.9, WOOD_DARK, 6).beam((x, -1.3, 2.8), (x, -7.2, -5), 0.75, WOOD_DARK, 6)
        spike(s, (x, -1.2, 3.4), (x, -0.8, 5.8), 0.55)
        hoop(s, (x, -1.2, 2.6), (0, 0, 1), 0.55, 0.7, 0.2, IRON, 6)
    s.box((0, -0.45, 3.9), (8, 1.1, 0.4), CORAL)
    s.beam((3.6, -1, 3.2), (4.0, 5.2, 3.6), 0.4, WOOD_PALE, 5)
    s.hull([(4.0, 5.1, 3.6), (4.0, 3.2, 3.55), (4.1, 4.2, 3.5), (7.4, 4.0, 3.9)], CORAL)
    kit.mesh("AZ_LEDGE_PLANK", s, seat="free")

    s = Reef()  # rock ledge with a cap of turf
    for k, (x, z, w, d, y) in enumerate(((0, -0.6, 9, 8, -1.5), (-2.4, -1, 5, 6.6, -3.4), (2.2, -1.6, 5, 6, -4), (0, -3, 5, 5, -6))):
        s.hull([(x + e * w * q / 2, y + u, z + f * d * g / 2) for e in (-1, 1) for f in (-1, 1) for u, q, g in ((1.0, 1, 0.8), (1.0, 0.8, 1), (-1.2, 0.7, 0.75))], (PALE, BED, STONE, BED)[k])
    s.hull([(4.3 * math.cos(t) + 0.2 * (k % 2), y, 3.7 * math.sin(t) - 0.5) for k, t in enumerate(np.arange(10) * 0.628) for y in (-0.7, 0)], TURF)
    s.rock((3.2, 0.3, -2.4), (2, 2.2, 1.8), STONE, 4, 13)
    kit.mesh("AZ_LEDGE_ROCK", s, seat="free")

    s = Reef()  # davit: the hook is its origin, its beam runs back into the rock
    for x in (-3.4, 3.4):
        s.beam((x, 0.8, 1.2), (x * 0.8, 0.8, -13), 1.2, WOOD_DARK, 7).beam((x, 0.6, -0.4), (x * 0.8, -6.5, -9), 0.8, WOOD, 6)
        hoop(s, (x, 0.8, 0.2), (0, 0, 1), 0.75, 0.9, 0.22, IRON, 7)
        spike(s, (x, 0.8, 1), (x, 1.2, 3.4), 0.7)
    s.beam((-4.4, 0.1, 0), (4.4, 0.1, 0), 0.8, IRON, 6)
    kit.mesh("AZ_DAVIT", s, seat="free")
    s = Reef()
    s.clinker(12.6, 6.4, 2.8, (CORAL, SAIL, NAVY), WOOD_DARK, strakes=3, rows=7, rise=1.5, stern=0.7, thick=0.35, rail=WOOD_PALE, at=(0, -12.6, 0))
    for k in range(5):
        s.box((-4.2 + k * 1.75, -10.15, 0), (1.66, 0.4, 4.9 - abs(k - 1.6) * 0.35), TIMBERS[k % 3])
    for x in (-3.4, 3.4):
        for e in (-1, 1):
            s.rope((x, 0, 0), (x * 1.1, -9.7, e * 2.5), 0, 0.34, 1, ROPE, 4)
        s.rock((x, -0.5, 0), (1, 1.3, 1), WOOD, 2, 10)
    kit.mesh("AZ_DAVIT_BOAT", s, anim="Moored", seat="free")  # its floor is 9.95 below the hook
    kit.fit("AZ_DAVIT", "AZ_DAVIT_BOAT")

    s = Reef()  # turning platform: bracket, then the wheel
    for x in (-1.5, 1.5):
        s.beam((x, -3.2, 1.4), (x, -3.2, -12), 1.1, WOOD_DARK, 7).beam((x, -3.4, 0), (x, -10.5, -8), 0.85, WOOD, 6)
    s.lathe([(1.8, -4.4), (1.8, -2.2), (0.9, -1.8), (0.9, -0.8)], (IRON, IRON, IRON_LIGHT), 10)
    kit.mesh("AZ_LEDGE_WHEEL", s, seat="free")
    s = Reef()
    for k in range(10):
        a = k * math.pi / 5
        s.hull([(math.cos(a + e) * q, y, math.sin(a + e) * q) for e in (0.02, math.pi / 5 - 0.02) for q in (1.2, 4.9) for y in (-0.8, 0)], TIMBERS[k % 3])
    hoop(s, (0, -0.45, 0), (0, 1, 0), 4.7, 1.2, 0.45, IRON, 14)
    s.lathe([(1.5, -1.6), (1.5, 0.05), (0.9, 0.35)], CORAL, 10)
    for k in range(8):
        a = k * math.pi / 4
        s.beam((math.cos(a) * 1.2, -1.2, math.sin(a) * 1.2), (math.cos(a) * 6.4, -0.7, math.sin(a) * 6.4), 0.65, WOOD_PALE, 6)
        s.rock((math.cos(a) * 6.5, -0.7, math.sin(a) * 6.5), (1.3, 1.1, 1.3), GOLD, 3, 10)
    kit.mesh("AZ_LEDGE_WHEEL_TOP", s, anim="Spin", seat="free")
    kit.fit("AZ_LEDGE_WHEEL", "AZ_LEDGE_WHEEL_TOP")

    s = Reef()  # crumbling ledge: iron pins stay, the cracked slab falls
    for x in (-2.4, 2.4):
        s.beam((x, -2.0, -6), (x, -1.7, 1.8), 0.8, IRON, 6).beam((x, -1.8, 1), (x, -5.4, -4.4), 0.6, IRON_LIGHT, 6)
    kit.mesh("AZ_LEDGE_PINS", s, seat="free")
    s = Reef()
    for pts, c in ((((-4.0, -3), (-0.6, -3.4), (-0.9, 0.4), (-3.7, 1)), BED), (((-0.4, -3.4), (3.9, -3), (3.5, -0.2), (-0.7, 0.3)), PALE), (((-3.7, 1.2), (-0.9, 0.6), (0.2, 3.4), (-2.8, 3.1)), PALE), (((-0.7, 0.5), (3.5, 0), (3.2, 2.7), (0.4, 3.4)), BED)):
        s.hull([(x, 0, z) for x, z in pts] + [(x * 0.88, -1.5, z * 0.88) for x, z in pts], c)
    kit.mesh("AZ_LEDGE_CRUMBLE", s, anim="Tumble", seat="free")
    mark(kit, "AZ_LEDGE_CRUMBLE", "FALL", (0, 0, 0), (8, 3, 7), "trigger")
    kit.fit("AZ_LEDGE_PINS", "AZ_LEDGE_CRUMBLE")

    s = Reef()  # arm an anchor swings from; the hook is the origin
    s.beam((0, 0.9, 1.6), (0, 0.9, -16), 1.5, TAR, 8).beam((0, 0.6, -1), (0, -7, -10), 0.9, WOOD_DARK, 6)
    for z in (0.2, -4):
        hoop(s, (0, 0.9, z), (0, 0, 1), 0.85, 0.9, 0.3, IRON, 8)
    spike(s, (0, 0.9, 1.4), (0, 1.5, 5), 1.0)
    kit.mesh("AZ_SWING_BEAM", s, seat="free")
    kit.fit("AZ_SWING_BEAM", "AZ_SWING_ANCHOR", scale=0.48)

    s = Reef()  # treadwheel hoist on a bracket: +Z out from the rock, axle at the origin
    for x in (-3.4, 3.4):
        s.beam((x, 0, 3), (x, 0, -14), 1.5, WOOD_DARK, 7).beam((x, -0.6, 1.4), (x, -10, -9), 1.1, WOOD, 6).beam((x, 0, 0), (x * 0.5, 11, 9), 1.1, WOOD, 6)
    s.beam((-4.6, 0, 0), (4.6, 0, 0), 1.3, IRON, 8).beam((-3.4, 11, 9), (3.4, 11, 9), 1.2, WOOD_DARK, 7)
    s.rope((0, 11, 9), (0, -14, 9), 0, 0.45, 1, ROPE, 5)
    s.crate((0, -18.6, 9), 4.4, WOOD_PALE, WOOD_DARK, 20)
    for e in (-1, 1):
        s.rope((0, -13.6, 9), (e * 1.8, -14.6, 9 + e * 1.2), 0, 0.3, 1, ROPE, 4)
    kit.mesh("AZ_HOIST", s, seat="free")
    s = Reef()  # the wheel itself, about its own Z
    for z in (-2.1, 2.1):
        s.ring((0, 0, z), 7.6, 1.0, WOOD, 16, "z", wide=0.6)
    for k in range(16):
        a = k * math.pi / 8
        s.box((math.cos(a) * 7.7, math.sin(a) * 7.7, 0), (0.45, 2.2, 4.4), TIMBERS[k % 3], roll=math.degrees(a))
        if k % 2:
            spike(s, (math.cos(a) * 7.6, math.sin(a) * 7.6, 0), (math.cos(a) * 10, math.sin(a) * 10, 0), 0.7)
    for k in range(4):
        a = k * math.pi / 4
        for z in (-2.1, 2.1):
            s.beam((math.cos(a) * 7.4, math.sin(a) * 7.4, z), (-math.cos(a) * 7.4, -math.sin(a) * 7.4, z), 0.7, WOOD_PALE)
    s.cylinder((0, 0, -2.9), 1.3, 5.8, CORAL_DARK, 10, pitch=90)
    kit.mesh("AZ_HOIST_WHEEL", s, anim="Roll", seat="free")
    kit.fit("AZ_HOIST", "AZ_HOIST_WHEEL", (0, 0, 0), 90)


def nest(kit):
    s = Reef()  # crow's nest on the tip, floor at y = 0
    s.lathe([(2.6, -5), (3.4, -3), (6.2, -0.9), (6.4, -0.5), (6.2, 0)], (TAR, WOOD_DARK, WOOD, WOOD_PALE), 14)
    for k in range(12):
        a = math.radians(99 + k * 26)  # open where the last ledge is
        c, d = math.cos(a), math.sin(a)
        s.beam((c * 5.9, -0.4, d * 5.9), (c * 6.8, 3.9, d * 6.8), 0.7, TIMBERS[k % 3], 6)
        if k % 3 == 0:
            spike(s, (c * 6.7, 3.6, d * 6.7), (c * 8.4, 7.4, d * 8.4), 0.7)
        if k < 11:
            b = math.radians(125 + k * 26)
            for q, y in ((6.7, 3.6), (6.25, 1.8)):
                s.beam((c * q, y, d * q), (math.cos(b) * q, y, math.sin(b) * q), 0.62, CORAL if y > 3 else ROPE, 6)
    limb(s, [(-4.6, -1, 0), (-4.7, 10, 0), (-4.9, 20, 0), (-5.1, 27, 0)], [0.95, 0.85, 0.7, 0.5], WOOD, 8)
    s.beam((-4.8, 15.6, -7.5), (-4.8, 16.2, 7.5), 0.8, WOOD_DARK, 7)
    spike(s, (-5.1, 26.6, 0), (-5.2, 31, 0), 0.8, GOLD)
    s.beam((-3, -1.6, 0), (-14.5, 1.2, 0), 1.2, WOOD_DARK, 7).beam((-13.4, 0.9, -5), (-13.4, 1.0, 5), 0.9, WOOD, 7)
    s.lathe([(1.9, 0), (1.5, 0.6), (1.2, 1.9), (1.8, 2.4), (1.8, 2.8)], (NAVY, GOLD, NAVY, GOLD), 10, (1.2, 0, 0))
    kit.mesh("AZ_CROWS_NEST", s, seat="free")
    kit.show("AZ_CROWS_NEST", "PRIZE", (1.2, 2.8, 0), (3, 4, 3), "AZ_STAND_HERO", -90, kind="prize")
    s = Reef()
    drape(s, (0, 4.6, 0), (0, -4.6, 0), (-22, -1.6, 0), (-22, 1.6, 0), lambda i, j: CORAL if i in (1, 2, 4) else SAIL if i == 3 else CORAL_DARK, 6, 8, 0.4, 1.3, (0, 0, 1), 0.18)
    kit.mesh("AZ_NEST_FLAG", s, solid=False, anim="Sway")
    kit.fit("AZ_CROWS_NEST", "AZ_NEST_FLAG", (-5.5, 21, 0))
    s = Reef()  # long sail hanging from the hook, a plain field for an emblem
    drape(s, (0, 0, -4.8), (0, 0, 4.8), (1.5, -34, 3.6), (1.5, -34, -3.6), lambda i, j: GOLD if j in (0, 9) else CORAL_DARK if i in (0, 5) else CORAL, 6, 11, 2.2, 0.3, (1, 0, 0), 0.2)
    for e in (-1, 1):
        s.hull([(1.5 + f, -33.8, e * 1.8 + q) for f in (0, 0.2) for q in (-1.8, 1.8)] + [(1.7, -40, e * 2.6)], CORAL_DARK)
    kit.mesh("AZ_FANG_SAIL", s, solid=False, anim="Sway")
    mark(kit, "AZ_FANG_SAIL", "EMBLEM", (-0.5, -20, 0), (0.5, 7, 7), "emblem")
    kit.fit("AZ_CROWS_NEST", "AZ_FANG_SAIL", (-13.4, 0.7, 0))
    kit.fit("AZ_CROWS_NEST", "AZ_SHIP_LANTERN", (-4.8, 15.4, 6.6), scale=0.8)
    kit.fit("AZ_CROWS_NEST", "AZ_SHIP_LANTERN", (-4.8, 15, -6.6), scale=0.8)


def start(kit):
    """Start post for the climb and the run: a ship's wheel to spin between two tusks. Origin on the ground, +Z the way on."""
    s = Reef()
    for e in (-1, 1):
        limb(s, [(e * 7, -2, 0), (e * 8.6, 6, -0.6), (e * 8.2, 13, 0), (e * 5, 19, 1.6), (e * 1.2, 21.4, 3)], [2.0, 1.8, 1.4, 0.9, 0], lambda i, k: (BONE, BONE_DARK)[(i + k) % 4 == 0], 9, (0, 0, 1), 0.04)
        for y, q in ((1, 2.1), (8, 1.9)):
            hoop(s, (e * (7 + y * 0.2), y, -0.3), (e * 0.2, 1, 0), q, 1.2, 0.35, IRON if y > 2 else CORAL_DARK, 9)
        block(s, (e * 7, 0, 0), (6, 2, 5.4), STONE_DARK, 0.6)
    chain(s, (-7.9, 13.6, 0.2), (7.9, 13.6, 0.2), 1.7, IRON, 1.5)
    for x in (-3.8, 3.8):
        s.beam((x, 12.4, 0.2), (x, 10.6, 0.3), 0.3, ROPE, 4)
    block(s, (0, 9.2, 0.3), (10.4, 3.4, 0.7), WOOD, 0.2, roll=-2)
    block(s, (0, 9.2, -0.15), (9.2, 2.4, 0.3), SAIL, 0.1, roll=-2)
    kit.mesh("AZ_START", s, seat="free")
    kit.show("AZ_START", "SIGN", (0, 8, -0.5), (8, 2.4, 0.3), yaw=180, kind="emblem")
    for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):
        mark(kit, "AZ_START", f"SPAWN_{k + 1}", (x, 0, -5), (3, 7, 3), "spawn")
    s = Reef()
    s.box((0, 1.6, 0), (2.2, 4.6, 1.6), NAVY, top=0.75).box((0, 0.2, 0), (3.2, 1, 2.8), WOOD_DARK)
    s.beam((0, 4.4, -1), (0, 4.4, 0.8), 0.9, GOLD, 8)
    kit.mesh("AZ_WHEEL_POST", s, seat="free")
    s = Reef()
    s.ring((0, 0, 0), 1.9, 0.5, WOOD, 12, "z", wide=0.5)
    s.ring((0, 0, 0), 1.9, 0.2, GOLD, 12, "z", wide=0.62)
    for k in range(4):
        a = k * math.pi / 4
        s.beam((math.cos(a) * 3, math.sin(a) * 3, 0), (-math.cos(a) * 3, -math.sin(a) * 3, 0), 0.32, WOOD_PALE, 5)
    s.cylinder((0, 0, -0.4), 0.6, 0.8, GOLD, 8, pitch=90)
    kit.mesh("AZ_WHEEL_POST_WHEEL", s, anim="Roll", seat="free")
    mark(kit, "AZ_WHEEL_POST_WHEEL", "START", (0, -3, 0), (6, 6, 3), "trigger")
    kit.fit("AZ_WHEEL_POST", "AZ_WHEEL_POST_WHEEL", (0, 4.4, 1.1))


def spout(kit):
    s = Reef()  # launch pad: planks lashed over a blowhole
    for k in range(5):
        block(s, (-2.8 + k * 1.4, 0.3, 0), (1.32, 0.55, 6.2 - abs(k - 2) * 0.8), CORAL if k == 2 else TIMBERS[k % 3], 0.12)
    for z in (-1.8, 1.8):
        s.beam((-3.4, 0.7, z), (3.4, 0.7, z), 0.35, ROPE, 5)
    for e in (-1, 1):
        s.hull([(e * 0.0, 0.8, 2.2), (-1.3, 0.8, 0.4), (1.3, 0.8, 0.4), (0, 0.85, 1.0), (0, 0.55, 1.2)], GOLD) if e > 0 else None
    kit.mesh("AZ_LAUNCH", s, anim="Float", effect="Steam", emit=(0, 0, 0), seat="free")
    mark(kit, "AZ_LAUNCH", "PAD", (0, 0.6, 0), (6, 5, 6), "launch")


def lay_climb(kit):
    p = Spot(kit, "Azure Coast", "climb")
    p.put("AZ_FANG")
    steps = way()
    for piece, a, at in steps:
        if piece == "BOAT":
            p.put("AZ_DAVIT", at[0], at[1] + 9.95, at[2], a)
        else:
            p.put({"PLANK": "AZ_LEDGE_PLANK", "ROCK": "AZ_LEDGE_ROCK", "WHEEL": "AZ_LEDGE_WHEEL", "CRUMBLE": "AZ_LEDGE_PINS"}[piece], *at, a)
    for k in (2, 6, 11):
        (_, a, u), (_, b, v) = steps[k], steps[k + 1]
        m = (u + v) / 2
        p.put("AZ_SWING_BEAM", m[0], m[1] + 18, m[2], (a + b) / 2)
    q = foothold(120, 37, 6.5)
    p.put("AZ_HOIST", *q, 120)
    x, z, _ = fang(78)
    p.put("AZ_CROWS_NEST", x, 79.6, z)
    p.drop("AZ_START", -2, 38, 180)
    p.drop("AZ_WHEEL_POST", 8.5, 40, 0)
    q = steps[4][2]
    p.drop("AZ_BLOWHOLE", q[0] * 1.45, q[2] * 1.45 + 2)
    p.put("AZ_LAUNCH", q[0] * 1.45, 1.6, q[2] * 1.45 + 2, 0)
    for k, (x, z, w) in enumerate(((-24, 16, 1.5), (-20, -14, 1.2), (38, 24, 1.6), (40, -18, 1.4), (8, -30, 1.3), (-34, -4, 1.0), (-12, 24, 0.9), (30, 34, 1.0))):
        p.drop("AZ_RUBBLE", x, z, k * 67, w)
    p.drop("AZ_BRAZIER", -14, 36)
    p.drop("AZ_BRAZIER", 20, 38)
    p.drop("AZ_HULL_WALL", -30, 26, 60)
    p.drop("AZ_WEAPON_RACK", 24, 34, 20)
    p.view("climb_far", (-150, 40, 190), (-5, 42, 0))
    p.view("climb_eye", (-26, 7, 62), (2, 40, 0))
    p.view("climb_back", (70, 60, -110), (0, 42, 0))
    p.view("climb_route", (-10, 30, 62), (4, 30, 0))
    p.view("climb_near", tuple(steps[2][2] + (0, 5.4, 0)), tuple(steps[3][2] + (0, 6, 0)))
    p.view("climb_down", (-24, 128, 1), (-3, 20, 0))
    p.view("climb_top", (18, 92, 44), (-22, 74, 0))


# ---------------------------------------------------------------- the run
def pier(kit):
    """All tops are at y = 0 and the way on is +Z."""
    def piles(s, spots, top=-0.8, thick=1.7):
        for k, (x, z) in enumerate(spots):
            s.beam((x * 1.1, -25, z), (x, top, z), thick, TAR if k % 2 else WOOD_DARK, 7)

    def boards(s, w, z0, z1, y=0.0, up=0.0, seed=0):
        r, n = np.random.default_rng(seed), round((z1 - z0) / 2.3)
        for k in range(n):
            t, d = (k + 0.5) / n, (z1 - z0) / n
            block(s, (r.uniform(-0.3, 0.3), y - 0.4 + up * t, z0 + (z1 - z0) * t), (w + r.uniform(-0.6, 0.6), 0.8, d - 0.12), TIMBERS[r.integers(3)], 0.14, r.uniform(-1, 1), -math.degrees(math.atan2(up, z1 - z0)))
    s = Reef()
    boards(s, 14, -7, 7, seed=1)
    piles(s, [(e * 6, z) for e in (-1, 1) for z in (-5.4, 5.4)])
    for e in (-1, 1):
        s.beam((e * 6, -1.5, -7.4), (e * 6, -1.5, 7.4), 1.2, WOOD_DARK, 6).beam((e * 6.4, -2.4, -5.4), (e * 6.4, -13, 5.4), 0.8, WOOD_DARK, 5)
        for z in (-5.4, 5.4):
            s.lathe([(1.2, -0.4), (1.1, 1.4), (1.5, 1.7), (1.4, 2.3)], (WOOD_DARK, IRON, CORAL), 8, (e * 6.6, 0, z))
        spike(s, (e * 7, -1.4, 0), (e * 10.4, 0.4, 0), 0.9, WOOD_PALE)
    for z in (-7.2, 7.2):
        s.box((0, -0.7, z), (14.4, 1.2, 0.4), CORAL).beam((-6, -2.6, z * 0.76), (6, -2.6, z * 0.76), 0.9, WOOD_DARK, 5)
    for x, y in ((-6.7, -6), (6.6, -4.4), (6.9, -9)):
        s.rock((x, y, 5.4), (2.0, 1.6, 2.0), WEED, int(9 + x), 10)
    kit.mesh("AZ_RUN_DECK", s, seat="free")
    s = Reef()
    drape(s, (0, 1.3, 0), (0, -1.3, 0), (0.6, -0.3, 8), (0.6, 0.1, 8), lambda i, j: CORAL if j < 3 else CORAL_DARK, 2, 6, 0.2, 0.7, (1, 0, 0), 0.14)
    kit.mesh("AZ_PENNANT", s, solid=False, anim="Sway")
    s = Reef()
    limb(s, [(0, -3, 0), (0.2, 6, 0), (0, 13, 0)], [0.6, 0.5, 0.35], WOOD, 7)
    spike(s, (0, 12.6, 0), (0, 15.6, 0), 0.6, GOLD)
    kit.mesh("AZ_FLAG_POLE", s, seat="free")
    kit.fit("AZ_FLAG_POLE", "AZ_PENNANT", (0, 11.4, 0.3))

    s = Reef()  # ramp, 14 long and 5 up
    boards(s, 12, -7, 7, 0, 5, 2)
    piles(s, [(-5, -5.4), (5, -5.4)])
    piles(s, [(-5, 5.4), (5, 5.4)], 3.6)
    for e in (-1, 1):
        s.beam((e * 5, -1.5, -7.2), (e * 5, 3.5, 7.2), 1.2, WOOD_DARK, 6).beam((e * 5.4, -2, 5.4), (e * 5.4, -12, -5.4), 0.8, WOOD_DARK, 5)
        s.beam((e * 5.9, 0.2, -7), (e * 5.9, 5.2, 7), 0.7, CORAL, 6)
    kit.mesh("AZ_RUN_RAMP", s, seat="free")

    s = Reef()  # stair or gangplank up from the ground: 14 long, 7 up
    for e in (-1, 1):
        s.beam((e * 2.6, -8.6, -14.4), (e * 2.6, -0.7, 0.4), 0.9, WOOD_DARK, 6)
    for k in range(8):
        block(s, (0, -0.5 - k * 0.93, -0.8 - k * 1.8), (6 - k % 2 * 0.4, 0.6, 1.7), TIMBERS[k % 3], 0.12, k % 3 - 1)
    kit.mesh("AZ_RUN_STEPS", s, seat="free")

    s = Reef()  # cradle for a barrel roller, top of the roller at y = 0
    for e in (-1, 1):
        for z in (-2.6, 2.6):
            s.beam((e * 7.4, -25, z * 2.4), (e * 7.4, -1.6, z * 0.2), 1.3, WOOD_DARK if z > 0 else TAR, 6)
        s.beam((e * 6.6, -2.8, 0), (e * 8.6, -2.8, 0), 1.6, IRON, 8)
        s.box((e * 7.4, -1.6, 0), (1.8, 2.4, 2.4), IRON)
        spike(s, (e * 8, -2.6, 0), (e * 10.8, -1.6, 0), 0.8)
    s.beam((-7.6, -9, 1.6), (7.6, -9, 1.6), 0.9, WOOD_DARK, 5)
    kit.mesh("AZ_ROLLER_FRAME", s, seat="free")
    g = Reef()
    g.lathe([(2.1, -6.2), (2.5, -4), (2.8, 0), (2.5, 4), (2.1, 6.2)], (WOOD, WOOD_PALE, WOOD_PALE, WOOD), 14)
    for y in (-5.6, -2.8, 2.8, 5.6):
        hoop(g, (0, y, 0), (0, 1, 0), 2.76 - abs(y) * 0.09, 0.8, 0.14, CORAL if abs(y) < 3 else IRON, 14)
    for k in range(4):
        g.box((math.cos(k * 1.571) * 2.7, 0, math.sin(k * 1.571) * 2.7), (0.5, 9.6, 0.5), WOOD_DARK, yaw=-90 * k)
    kit.mesh("AZ_ROLLER", pose(Reef(), g, pitch=90), anim="Roll", seat="free")
    mark(kit, "AZ_ROLLER", "ROLL", (0, 2.4, 0), (5, 3, 12), "hazard")
    kit.fit("AZ_ROLLER_FRAME", "AZ_ROLLER", (0, -2.8, 0), 90)

    s = Reef()  # gallows over a gap
    for e in (-1, 1):
        limb(s, [(e * 10.5, -24, 0), (e * 9.6, 0, 0), (e * 9.4, 16, 0), (e * 7.8, 22, 0)], [1.5, 1.3, 1.2, 0.9], TIMBERS[(e + 1) // 2], 8, ridge=0.05)
        s.beam((e * 9.4, 13, 0), (e * 4, 20.6, 0), 0.9, WOOD_DARK, 6)
        spike(s, (e * 8.2, 21, 0), (e * 10.6, 26.5, 0), 1.0)
        hoop(s, (e * 9.4, 8, 0), (0, 1, 0), 1.35, 1.1, 0.35, IRON, 9)
    s.beam((-10.4, 20.8, 0), (10.4, 20.8, 0), 1.7, WOOD_DARK, 8)
    for x in (-5, 5):
        hoop(s, (x, 20.8, 0), (1, 0, 0), 0.95, 1.2, 0.3, CORAL_DARK, 8)
    kit.mesh("AZ_GALLOWS", s, seat="free")
    kit.fit("AZ_GALLOWS", "AZ_SWING_ANCHOR", (0, 20, 0), 90, 0.56)

    s = Reef()  # sweeping bar: one to jump, one to duck
    s.lathe([(2.4, 0), (1.8, 0.9), (1.5, 1.4), (1.5, 6.4), (2.0, 7), (1.0, 8.2)], (IRON, NAVY, WOOD_DARK, GOLD, NAVY), 10)
    kit.mesh("AZ_SWEEP_POST", s, seat="free")
    s = Reef()
    s.lathe([(1.9, 0), (1.9, 1.4)], IRON, 10)
    for e in (-1, 1):
        s.beam((e * 1.2, 0.7, 0), (e * 7.4, 0.7, 0), 1.2, CORAL, 8)
        for x in (3.4, 5.2, 7):
            hoop(s, (e * x, 0.7, 0), (1, 0, 0), 0.62, 0.5, 0.18, IRON, 8)
            for f in (-1, 1):
                spike(s, (e * x, 0.7, 0), (e * x, 0.9, f * 1.9), 0.36)
        spike(s, (e * 7.2, 0.7, 0), (e * 9.4, 0.7, 0), 0.75)
    kit.mesh("AZ_SWEEP_BAR", s, anim="Spin", seat="free")
    mark(kit, "AZ_SWEEP_BAR", "SWEEP", (0, 0, 0), (19, 1.6, 19), "hazard")
    kit.fit("AZ_SWEEP_POST", "AZ_SWEEP_BAR", (0, 1.5, 0))

    s = Reef()  # mooring post to hop on, and one that gives way
    s.lathe([(2.0, -25), (1.7, -1.6), (2.2, -1.4), (2.7, -0.7), (2.7, 0)], (TAR, IRON, WOOD, WOOD_PALE), 10)
    s.lathe([(1.9, -0.05), (1.9, 0.06)], CORAL, 10).rock((0.6, -9, 1), (3, 2.4, 3), WEED, 4, 12)
    for y in (-3.4, -4.2, -5.0):
        hoop(s, (0, y, 0), (0, 1, 0), 1.75, 0.6, 0.35, ROPE, 9)
    kit.mesh("AZ_HOP_POST", s, seat="free")
    s = Reef()
    s.beam((0, -25, 0), (0, -4.4, 0), 2.0, TAR, 7).lathe([(1.4, -5), (2.0, -4.4), (1.0, -4)], IRON, 9)
    kit.mesh("AZ_HOP_SPRING", s, seat="free")
    s = Reef()
    s.barrel((0, -4, 0), 2.7, 4, CORAL, IRON, 12)
    kit.mesh("AZ_HOP_BARREL", s, anim="Float", seat="free")
    mark(kit, "AZ_HOP_BARREL", "SINK", (0, 0, 0), (5, 3, 5), "trigger")
    kit.fit("AZ_HOP_SPRING", "AZ_HOP_BARREL")


def jaws(kit):
    """A shark's jaws as the finish: run in through the teeth. Origin on the deck under the middle, teeth facing -Z."""
    bone = lambda i, k: (BONE_DARK, 0xA6966F, 0x8A7A5C)[(i * 3 + k) % 5 % 3]  # noqa: E731

    def teeth(s, path, n, size, into, skip=0.0):
        p = [np.array(q, float) for q in path]
        for k in range(n):
            t = (k + 0.5) / n * (len(p) - 1)
            i = min(int(t), len(p) - 2)
            at, along = p[i] + (p[i + 1] - p[i]) * (t - i), unit(p[i + 1] - p[i])
            if abs(at[0]) < skip:
                continue
            for row, (back, q) in enumerate(((0, 1.0), (2.4, 0.7))):
                h = size * q * (0.62 + 0.5 * math.sin(math.pi * (k + 0.5) / n)) * (1 - 0.12 * (k % 2))
                d = unit(np.array(into(at), float))
                b = at + (0, 0, back - 1.2) + d * 1.5
                w = along * h * 0.33
                s.hull([b - w - d * 0.8, b + w - d * 0.8, b - (0, 0, 1.0), b + (0, 0, 1.0), b + d * h * 0.55 - w * 0.62 - (0, 0, h * 0.13), b + d * h * 0.55 + w * 0.62 - (0, 0, h * 0.13), b + d * h - (0, 0, h * 0.2)], 0xCDC2A2 if row == 0 else BONE)
    s = Reef()
    path = smooth([(-11.4, 3.5, 3.5), (-13, 12, 1), (-11, 21, -2), (-5.6, 27, -4.6), (0, 28.6, -5.6), (5.6, 27, -4.6), (11, 21, -2), (13, 12, 1), (11.4, 3.5, 3.5)])
    limb(s, path, [2.6 + 1.3 * math.sin(math.pi * k / (len(path) - 1)) for k in range(len(path))], bone, 9, (0, 0, -1), 0.06)
    teeth(s, path, 11, 8.6, lambda q: (-q[0] * 0.9, 13 - q[1], 0))
    for e in (-1, 1):  # scars, straps and barbs
        for k in (3, 6):
            q, d = path[k if e < 0 else -k - 1], path[k + 1 if e < 0 else -k - 2] - path[k if e < 0 else -k - 1]
            hoop(s, q, d, 3.6, 1.4, 0.4, CORAL_DARK if k == 3 else IRON, 10)
        spike(s, (e * 9, 25, -3), (e * 13.5, 32, -1), 1.5, IRON_LIGHT, 6)
    kit.mesh("AZ_JAW_UPPER", s, anim="Sway", pivot=(0, 3.5, 3.5), seat="free")
    mark(kit, "AZ_JAW_UPPER", "FINISH", (0, 0, 0), (18, 20, 4), "trigger")
    s = Reef()
    path = smooth([(-11.4, 3, 3.5), (-12.4, -0.5, -2), (-10.6, -2.4, -7.6), (-5.6, -3.4, -11), (0, -3.8, -12.2), (5.6, -3.4, -11), (10.6, -2.4, -7.6), (12.4, -0.5, -2), (11.4, 3, 3.5)])
    limb(s, path, [2.2 + 0.9 * math.sin(math.pi * k / (len(path) - 1)) for k in range(len(path))], bone, 8, (0, 1, 0), 0.06)
    teeth(s, path, 13, 6.4, lambda q: (q[0] * 0.02, 1, -0.2), 5.6)
    kit.mesh("AZ_JAW_LOWER", s, seat="free")
    s = Reef()  # the frame it is chained in
    for e in (-1, 1):
        limb(s, [(e * 20, -24, 7), (e * 18.4, 0, 6), (e * 17, 18, 5), (e * 14.6, 34, 4)], [1.8, 1.6, 1.4, 1.0], TIMBERS[(e + 1) // 2], 8, ridge=0.05)
        s.beam((e * 18.2, 2, 6), (e * 18.8, -22, -6), 1.2, WOOD_DARK, 6)
        chain(s, (e * 15.8, 27, 4.6), (e * 10, 23.6, -1), 1.9, IRON)
        chain(s, (e * 18, 6, 6), (e * 13.6, 9, 2), 1.9, IRON)
        for y in (4, 20):
            hoop(s, (e * (18.2 - y * 0.06), y, 5.8), (0, 1, 0), 1.6, 1.2, 0.35, IRON, 9)
        spike(s, (e * 14.7, 33.4, 4), (e * 13.4, 41, 3), 1.2, GOLD)
    s.beam((-15.6, 32.6, 4.2), (15.6, 32.6, 4.2), 1.6, WOOD_DARK, 8)
    chain(s, (0, 32, 4), (0, 30, -3), 1.9, IRON)
    kit.mesh("AZ_JAW_FRAME", s, seat="free")
    kit.fit("AZ_JAW_FRAME", "AZ_JAW_UPPER")
    kit.fit("AZ_JAW_FRAME", "AZ_JAW_LOWER")
    for e in (-1, 1):
        kit.fit("AZ_JAW_FRAME", "AZ_BANNER", (e * 18.6, 27, 6.8), 0, 1.3)
    s = Reef()  # prize post
    s.lathe([(2.7, 0), (2.5, 0.8), (1.6, 1.4), (1.4, 3), (2.1, 3.6), (2.1, 4.1)], (STONE_DARK, STONE, NAVY, GOLD, NAVY), 10)
    for k in range(4):
        a = k * 1.571 + 0.785
        spike(s, (math.cos(a) * 1.9, 3.2, math.sin(a) * 1.9), (math.cos(a) * 3.2, 5.8, math.sin(a) * 3.2), 0.5)
    kit.mesh("AZ_PRIZE_POST", s, seat="free")
    kit.show("AZ_PRIZE_POST", "PRIZE", (0, 4.1, 0), (3, 4, 3), "AZ_STAND_HERO", 180, kind="prize")


def lay_run(kit):
    p = Spot(kit, "Azure Coast", "run", -90)  # +Z runs downhill to the west
    for z, y in ((-82, 15), (-58, 12), (-17, 10), (27, 7), (62, 3), (85, 0)):
        p.put("AZ_RUN_DECK", 0, y, z)
    p.put("AZ_START", 0, 15, -79, 0, 0.76)
    p.put("AZ_WHEEL_POST", 4.6, 15, -84.6, 180)
    p.put("AZ_RUN_STEPS", -7, 15, -84, 90)
    p.put("AZ_GALLOWS", 0, 13, -70)
    for z, y in ((-46.4, 11.6), (-38.2, 11.2), (-30, 10.8)):
        p.put("AZ_ROLLER_FRAME", 0, y, z)
    p.put("AZ_SWEEP_POST", 0, 10, -17)
    p.put("AZ_RUN_RAMP", 0, 10, -3)
    p.put("AZ_LAUNCH", 0, 15, 2.4)
    p.put("AZ_GALLOWS", 0, 12, 12)
    p.put("AZ_RUN_DECK", 24, 7, 27)
    p.put("AZ_CANNON", 25, 7, 27, -90)
    for (x, z, y), post in zip(((-4, 39, 6.2), (3.6, 46, 5.4), (-3.4, 52, 4.4)), ("AZ_HOP_POST", "AZ_HOP_SPRING", "AZ_HOP_POST")):
        p.put(post, x, y, z)
    p.put("AZ_RUN_DECK", -24, 3, 62)
    p.put("AZ_CANNON", -25, 3, 62, 90)
    p.put("AZ_SWEEP_POST", 0, 3, 62)
    p.put("AZ_JAW_FRAME", 0, 0, 86)
    p.put("AZ_PRIZE_POST", 0, 0, 89.5)
    p.put("AZ_RUN_STEPS", 7, 7, 24, -90)
    p.put("AZ_RUN_STEPS", -7, 10, -20, 90)
    for x, y, z in ((-7.6, 15, -88), (7.6, 15, -88), (-7.6, 12, -58), (7.6, 12, -58), (-7.6, 10, -17), (7.6, 10, -17), (-7.6, 7, 32), (7.6, 7, 21), (7.6, 3, 62)):
        p.put("AZ_FLAG_POLE", x, y, z)
    p.drop("AZ_BRAZIER", -14, -74)
    p.drop("AZ_BRAZIER", 14, -74)
    for k, (x, z) in enumerate(((-16, -40), (17, -30), (-15, 8), (16, 5), (-14, 40), (15, 46), (12, -62), (-20, 78), (21, 80), (-32, 58), (31, 32))):
        p.drop("AZ_RUBBLE", x, z, k * 53, 0.8 + k % 3 * 0.3)
    p.view("run_far", (-120, 60, 90), (0, 8, 5))
    p.view("run_start", (0, 21.5, -89), (0, 10, 0))
    p.view("run_finish", (4, 10, 50), (0, 14, 86))
    p.view("run_teeth", (-7, 9, 66), (0, 13, 86))
    p.view("run_mid", (0, 20.6, 2), (0, 8, 50))
    p.view("run_side", (52, 16, -52), (0, 8, -10))


SPOTS = {"ring": lay_ring, "climb": lay_climb, "run": lay_run}


def main(kinds=("ring", "climb", "run")):
    kit = Set("arena_azure_coast")
    shared(kit), kraken(kit), ring(kit), stack(kit), nest(kit), start(kit), spout(kit), pier(kit), jaws(kit)
    for kind in kinds:
        SPOTS[kind](kit)
    kit.finish()


if __name__ == "__main__":
    main()
