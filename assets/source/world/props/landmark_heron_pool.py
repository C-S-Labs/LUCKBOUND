"""Heron Pool, Hollowfen: a heron of moss-grown stone, tall as a tower, fishing in a reed pool below the trail.

The neck with its head, each wing, the eyes and the moss are meshes of their own, turning about the joint they grow from; the
body is whole without them. Boat, lamps, reeds, lilies and thatch come from town_reedwick.py. Nothing here wants a levelled
plot: the hide and the stair stand on legs cut to the real ground under each. Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, ground, turn  # noqa: E402
from town_reedwick import Host, add, basket, bough, drift_log, fenlight, footing, gourd_lamp, lilies, loft, punt, reeds, rope, thatch  # noqa: E402

X, Z, FACING, LEVEL, SIZE = -4480, -352, -14, 5.0, 1.2  # middle of the hollow; the trail runs along the ridge to the east. LEVEL is the water above the bed
SLATE, SLATE2, SLATE3, PALE, PALE2, MOSS, MOSS2 = 0x7D949B, 0x6A828B, 0x566C75, 0xA8B1A2, 0x959F90, 0x5F7F4A, 0x506F43
CREST, BEAK, BEAK2, EYE, WOOD, WOOD2, WOOD3, THATCH = 0x3F5660, 0xC4934A, 0xA87A3C, 0xF2BC55, 0x75604A, 0x8C7355, 0x55443A, 0xB39C5A
WATER, WATER2, LEAF, LEAF2, LEAF3, STONE, ROPE, IRON = 0x3B746B, 0x2F5F5A, 0x64904C, 0x537C41, 0x769E55, 0x586860, 0xBBA36F, 0x4A4744
NECK, WING = (0, 84, -17), (13, 86, -11)  # the joints; the left wing's has its X turned over


def smooth(stations, n):
    """n stations on a curve through the given (centre, half width, half height) ones."""
    p = np.array([(*c, w, h) for c, w, h in stations], float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(stations) - 1, n):
        i = min(int(t), len(stations) - 2)
        f, (a, b, c, d) = t - i, p[i:i + 4]
        v = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
        out.append((v[:3], max(v[3], 0.1), max(v[4], 0.1)))
    return out


def shell(s, stations, color, sides=14):
    """Body or limb through (centre, half width, half height) stations, squashed ovals square to the path.
    Returns skin(i, bearing): the point there, which way is out, and which way runs on along the path."""
    path = [np.array(p[0], float) for p in stations]
    rings, axes = [], []
    for i, (c, w, h) in enumerate(stations):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        f = np.cross((1.0, 0, 0), t)
        f /= np.linalg.norm(f)
        axes.append((t, f))
        rings.append([np.array(c) + np.array((1.0, 0, 0)) * math.cos(a) * w + f * math.sin(a) * h for a in (np.arange(sides) + 0.5) * 2 * math.pi / sides])
    loft(s, rings, color)

    def skin(i, a):
        (c, w, h), (t, f) = stations[i], axes[i]
        out = np.array((1.0, 0, 0)) * math.cos(a) * h + f * math.sin(a) * w
        return np.array(c) + np.array((1.0, 0, 0)) * math.cos(a) * w + f * math.sin(a) * h, out / np.linalg.norm(out), t
    return skin


def scale(s, at, along, out, w, long, color):
    """One round-ended carved feather lying on a surface."""
    at, side = np.array(at, float), np.cross(along, out)
    s.hull([at - out * 0.6 + along * long * 0.3] + [at + along * long * u + side * w * v + out * h for u, v, h in
            ((0, -0.6, 0.1), (0, 0.6, 0.1), (0.55, -1, 0.45), (0.55, 1, 0.45), (0.92, -0.55, 0.55), (0.92, 0.55, 0.55), (1.02, 0, 0.6), (0.35, 0, 0.9), (0.85, 0, -0.2))], color)


def plume(s, path, wide, color, out=(0, 0, 1), thick=0.35):
    """Long feather or strand through points, widest where wide says, with a raised quill and a rounded end."""
    path, rings = [np.array(p, float) for p in path], []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        e = np.cross(t, out)
        e /= np.linalg.norm(e)
        f = np.cross(e, t)
        rings.append([p + e * wide[i], p + f * wide[i] * thick, p - e * wide[i], p - f * wide[i] * thick * 0.6])
    return loft(s, rings, color)


def moss(s, limit, start=0):
    """Moss settles in drifts on whatever faces the sky."""
    for i in range(start, len(s.faces)):
        p = [np.array(s.verts[k]) for k in s.faces[i][:3]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        x, y, z = p[0]
        if n[1] / max(np.linalg.norm(n), 1e-9) > limit + 0.22 * math.sin(x * 0.35 + 1) * math.sin(z * 0.23 + 0.6) and not (y > 135 and z < 0):
            s.colors[i] = MOSS if i % 5 else MOSS2


def limb(s, points, radii, color, seed, sides=10, ridge=0.06):
    return bough(s, points, radii, color, sides, seed, ridge)


def heron():
    """Body and legs. Neck, wings, eyes and hanging moss are parts."""
    s = Host()
    grey, dark = (SLATE, SLATE2, SLATE, 0x748C94), (SLATE3, 0x4E646D, 0x5E747C)
    skin = shell(s, smooth([((0, 60, 44), 2.5, 1.5), ((0, 64, 34), 7.5, 5), ((0, 70, 21), 12.5, 10.5), ((0, 75, 7), 15, 14), ((0, 79, -7), 13.5, 13.5), ((0, 83, -17), 9, 9.5), ((0, 87, -21), 5.6, 5.6)], 13),
                 lambda i, k: PALE2 if k in (9, 10, 11) and i > 2 else grey[(i * 2 + k) % 4], 14)
    for i in range(11, 1, -1):  # carved feathers from breast to tail, each row over the next
        n = (15, 13)[i % 2] if 3 < i < 10 else 9
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (i % 2)) / n
            p, out, t = skin(i, a)
            low = math.sin(a) < -0.45
            scale(s, p, -t + out * 0.05, out, 3.1 if n > 9 else 2.3, 8.2 if n > 9 else 6.2, (PALE, PALE2)[k % 2] if low else grey[(i + k * 3) % 4])
    for k in range(7):  # tail
        d = k - 3
        plume(s, [(d * 1.2, 66, 32), (d * 1.7, 62, 42), (d * 2.1, 57.5 - abs(d) * 0.3, 51), (d * 2.2, 54.6, 55.5 - abs(d))], (1.6, 1.9, 1.7, 0.5), dark[k % 3], (0, 1, 0.3))
    moss(s, 0.86)
    # Standing leg, ringed like a bird's, and the other folded up under the body.
    limb(s, [(-5, 68, 7), (-5, 60, 8.4), (-5, 48, 11), (-5, 38, 13)], [6.2, 5.2, 3.4, 2.7], grey, 1)
    limb(s, [(-5, 38, 13), (-5, 22, 10), (-5, 6, 6.4), (-5, -7, 4.6)], [2.6, 2.2, 2.3, 2.6], dark, 2)
    s.rock((-5, 36.5, 13.4), (6.8, 8, 7), SLATE2, 8, 26)
    for y in np.arange(5, 33, 3.1):
        c, d = np.array((-5, y, 6.2 + (y - 6) * 0.225)), np.array((0, 1, 0.2))
        s.beam(c - d * 0.5, c + d * 0.6, 5.1, dark[int(y) % 3], 10)
    for a, long in ((-34, 17), (0, 18.5), (34, 17), (180, 10)):
        way = turn((0, 0, -1), a)
        limb(s, [np.array((-5, 2.2, 5)), np.array((-5, 2.6, 5)) + way * long * 0.4, np.array((-5, 0.9, 5)) + way * long * 0.85, np.array((-5, -0.9, 5)) + way * long * 1.08], [2.2, 1.7, 1.25, 0.3], dark, int(a) + 40, 8)
        s.rock(np.array((-5, 2.5, 5)) + way * long * 0.45, (3.7, 3.4, 3.7), SLATE2, int(a) + 41, 16)
    limb(s, [(6, 68, 5), (6.5, 57, 12), (7, 46, 20)], [6, 4.2, 2.7], grey, 3)
    limb(s, [(7, 46, 20), (7, 47, 6), (7, 47.4, -9)], [2.4, 2.0, 1.9], dark, 4)
    s.rock((7, 45, 20.5), (6.8, 7, 7), SLATE2, 9, 26)
    for z in (15, 11.4, 7.8, 4.2, 0.6, -3):
        s.beam((7, 46.7 - z * 0.03, z + 0.5), (7, 46.7 - z * 0.03, z - 0.6), 4.5, dark[int(z) % 3], 9)
    s.rock((7, 47, -9), (4.6, 4.4, 4.4), SLATE2, 11, 20)
    for x in (-2.6, 0, 2.6):
        limb(s, [(7 + x * 0.3, 46.8, -9.4), (7 + x * 0.9, 42.4, -14), (7 + x * 1.25, 37, -13.6), (7 + x * 1.2, 34.4, -11.6)], [1.5, 1.15, 0.85, 0.2], dark, int(x) + 20, 7)
    for k, (x, z, w) in enumerate(((-12, 1, 8), (2.5, 7, 6.4), (-9, 13.5, 7), (3, -5, 5), (-15, 10, 5), (-3, 17, 4.6))):  # what the foot has settled among
        s.rock((x, 2.6, z), (w * 1.35, w * 1.15, w), (STONE, 0x64746A, 0x4F5E57)[k % 3], 60 + k, 24)
        s.rock((x - 0.4, 2.6 + w * 0.42, z), (w * 0.95, w * 0.34, w * 0.75), MOSS if k % 2 else MOSS2, 70 + k, 16)
    m = s.part("MOSS", anim="Foliage", pivot=(0, 66, 6))
    for k in range(15):  # moss trailing off breast, belly and tail
        z, d = -14 + 3.7 * k, (k * 7 % 5 - 2) * 2.6 * (1 - 0.6 * (k / 14))
        top, long = np.interp(z, (-14, -7, 7, 21, 34, 44), (71, 66.5, 62.5, 61, 60, 59)) + abs(d) * 0.25, 6 + (k * 5) % 8
        plume(m, [(d, top + 3, z), (d + 0.2, top, z), (d + 0.5, top - long * 0.5, z + 0.3), (d + 0.3, top - long, z + 0.6)], (0.9, 1.5, 1.1, 0.3), (MOSS, MOSS2, 0x6E8C52)[k % 3], (1, 0, 0.4), 0.5)
    return s


def heron_neck():
    """Neck, head, crest and beak, folding back on itself and forward to the head."""
    s = Host()
    tones = (PALE, PALE2, 0x9FA89A)
    skin = shell(s, smooth([((0, 81, -14.5), 8.2, 8), ((0, 91, -24), 6, 6.4), ((0, 101, -24), 4.8, 5.2), ((0, 111, -16), 4.2, 4.6), ((0, 121, -9), 3.9, 4.3), ((0, 131, -9), 3.8, 4.2), ((0, 140, -13.5), 4.0, 4.2)], 19), lambda i, k: tones[(i * 2 + k) % 3], 12)
    for i in range(1, 17):  # short feathers all the way up, a dark streak down the throat
        n = 9 if i < 7 else 7
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (i % 2)) / n
            p, out, t = skin(i, a)
            throat = out[2] < -0.82 or (out[2] < -0.5 and abs(out[0]) < 0.3)
            scale(s, p, -t + out * 0.04, out, 2.3 if i < 5 else 1.7, 6.4 if i < 5 else 5.0, CREST if throat and i > 3 else tones[(i + k * 2) % 3])
    for d in (-1, 1):  # breast plumes hanging in front of the legs
        for k in range(5):
            x, z = d * (1.2 + 2.2 * k), -23 + 1.9 * k
            plume(s, [(x * 0.8, 84 - k * 0.6, z + 3), (x, 78, z - 1.2), (x * 1.05, 68, z - 1.4), (x, 58 + 2.6 * k, z + 0.4), (x * 0.95, 54.5 + 2.6 * k, z + 1.6)], (1.7, 2.1, 1.8, 1.1, 0.25), (PALE, PALE2)[k % 2], (0, 0, -1))
    head = smooth([((0, 140.6, -7.4), 1.8, 1.9), ((0, 142.2, -12), 4.5, 4.4), ((0, 142.6, -19), 5.0, 4.7), ((0, 141.6, -26), 3.6, 3.6), ((0, 140.7, -31), 2.3, 2.4)], 9)
    shell(s, head, lambda i, k: CREST if k in (1, 2, 3, 4) and i < 7 else tones[(i + k) % 3], 14)
    # Beak, slightly open, with a ridge along it and a slot for the nostril
    for up, tone in ((1, BEAK), (-1, BEAK2)):
        path = [(0, 141.2 + up * 0.6, -28), (0, 141.0 + up * 0.75, -36), (0, 140.0 + up * 0.55, -46), (0, 138.9 + up * 0.5, -55), (0, 138.4 + up * 0.35, -59.5 if up > 0 else -57)]
        loft(s, [[np.array(p) + (x * w, up * y * w, 0) for x, y in ((-1, -0.12), (-0.8, 0.42), (-0.25, 0.8), (0.25, 0.8), (0.8, 0.42), (1, -0.12))] for p, w in zip(path, (2.3, 1.9, 1.35, 0.7, 0.12))], lambda i, k, tone=tone: tone if k != 2 else 0xD0A35C)
    for d in (-1, 1):
        s.hull([(d * x, y, z) for x, y, z in ((1.5, 142.8, -33), (1.75, 142.4, -33), (1.2, 142.6, -39), (1.5, 142.25, -39), (0.9, 142.4, -36))], 0x6E5230)
        for a in np.arange(10) * math.pi / 5:  # stone lids round the eye
            b = a + math.pi / 5
            s.beam((d * 4.75, 143.4 + 1.6 * math.sin(a), -21.5 + 1.75 * math.cos(a)), (d * 4.75, 143.4 + 1.6 * math.sin(b), -21.5 + 1.75 * math.cos(b)), 0.75, SLATE3, 5)
        s.part("EYES_GLOW", anim="Pulse", effect="Glow", emit=(0, 143.4, -21.5)).rock((d * 4.55, 143.4, -21.5), (1.7, 2.7, 3.0), EYE, 4, 26)
        plume(s, [(d * 3.7, 142.9, -28), (d * 4.6, 145.2, -23), (d * 4.4, 146.0, -17), (d * 3.2, 145.4, -9.5)], (0.7, 1.5, 1.5, 0.4), CREST, (d, 0.5, 0))
    for x, tip, w in ((0, (0, 145, 23), 1.7), (-1.6, (-5, 139.5, 17), 1.4), (1.6, (5, 139.5, 17), 1.4), (0.8, (2.4, 146.5, 13), 1.1), (-0.8, (-2.4, 146.5, 13), 1.1)):  # crest plumes
        a, b = np.array((x, 145.6, -12)), np.array(tip, float)
        plume(s, [a, a * 0.7 + b * 0.3 + (0, 2.4, 0), a * 0.35 + b * 0.65 + (0, 2.0, 0), b], (w * 0.8, w, w * 0.7, 0.15), CREST if abs(x) != 0.8 else SLATE3, (0, 1, 0))
    moss(s, 0.93)
    return s


def heron_wing(d):
    """One folded wing, d the side it is on: shoulder scales, then rows of long stone feathers, the last drooping past the tail."""
    s = Host()
    rows = ((9, 25, 64, 9, (SLATE3, 0x4E646D, SLATE3)), (8, 21, 70, 3, (SLATE3, SLATE2, 0x5E747C)), (8, 17, 76, -3, (SLATE2, SLATE, 0x748C94)), (7, 12, 82, -8, (SLATE, 0x8CA1A6, 0x748C94)))
    for row, (count, long, y0, z0, tones) in enumerate(rows):
        for k in range(count):
            t = k / (count - 1)
            root = np.array((d * (15.0 - 2.4 * abs(t - 0.35) * 2 + 0.5 * (3 - row) - row * 1.7), y0 + 5 - 4.5 * t, z0 - 12 + 27 * t))
            along = np.array((-d * 0.10, -0.40 - 0.09 * row, 0.9))
            along /= np.linalg.norm(along)
            out = np.array((d * 0.95, 0.3, 0.05))
            root = root + out * (0.4 * (k % 2))
            w = 2.75 - row * 0.2
            plume(s, [root, root + along * long * 0.3 + out * 0.4, root + along * long * 0.72 + out * 0.2, root + along * long * 0.94 - (0, 0.5, 0), root + along * long - (0, 1.0, 0)], (w * 0.9, w, w * 0.95, w * 0.6, w * 0.15), tones[k % 3], out, 0.4)
    for k in range(14):  # shoulder
        a = k * 2.4
        q = 1.15 * math.sqrt(k)
        p = np.array((d * (13.4 - 0.12 * q * q), 84 + q * math.sin(a) * 1.35, -11 + q * math.cos(a) * 2.0))
        out = np.array((d, 0.35, 0.0)) / math.hypot(1, 0.35)
        scale(s, p, np.array((-d * 0.12, -0.35, 0.93)), out, 2.4, 6.6, (SLATE, 0x8CA1A6, SLATE2)[k % 3])
    s.rock((d * 11.6, 84.5, -10), (7, 9, 15), SLATE2, 5, 22)
    moss(s, 0.8)
    return s


def shore(level):
    """How far the water runs before the bank, at 36 bearings."""
    reach = []
    for a in np.arange(36) * math.pi / 18:
        d = 14
        while d < 112 and ground(X + math.cos(a) * d, Z + math.sin(a) * d) < level:
            d += 4
        reach.append(d)
    return reach


def pool(reach):
    """Flat water, its edge pushed just inside the bank."""
    n, y = len(reach), LEVEL
    angles = np.arange(n) * 2 * math.pi / n
    rings = [[(math.cos(a + 0.06 * (i % 2)) * (r + 3) * f, h + 0.02 * ((k * 7 + i * 3) % 4), math.sin(a + 0.06 * (i % 2)) * (r + 3) * f) for k, (a, r) in enumerate(zip(angles, reach))]
             for i, (f, h) in enumerate(((1, y - 5), (1, y), (0.86, y + 0.02), (0.7, y + 0.03), (0.53, y + 0.04), (0.36, y + 0.05), (0.2, y + 0.05), (0.06, y + 0.06)))]
    tones = ((WATER, WATER), (0x427E72, WATER), (WATER, 0x376D65), (0x376D65, WATER), (0x33665F, 0x376D65), (0x33665F, WATER2), (WATER2, 0x33665F))
    return loft(Host(), rings, lambda i, k: tones[i][(k * 5 + i) % 3 == 0])


def ripples():
    """Rings spreading from the standing leg, a hair above the water."""
    s = Host()
    for r, w in ((7, 0.5), (12.5, 0.42), (19, 0.34)):
        loft(s, [[(math.cos(a) * (r + d), h, math.sin(a) * (r + d)) for d, h in ((-w, -0.3), (-w * 0.6, 0.16), (w * 0.6, 0.16), (w, -0.3))] for a in np.arange(28) * math.pi / 14], 0x6A9688, closed=True)
    return s


def willow():
    """Leaning trunk on roots that grip the bank. Its crown is a part."""
    s, r, bark = Host(), np.random.default_rng(31), (WOOD, WOOD3, 0x685541, WOOD)
    bough(s, [(0, -8, 0), (-0.6, 0, 0.3), (-2, 8, 1), (-1.2, 16, 0.8), (1, 24, 0), (4.4, 32, -1.4), (6, 40, -2.4), (6, 50, -3)], [8, 6.6, 5.2, 4.6, 4.3, 3.9, 3.3, 1.8], bark, 14, 1, 0.12)
    for k in range(7):
        a = k * 0.898
        u = np.array((math.cos(a), 0, math.sin(a)))
        bough(s, [u * 2 + (0, 4.6, 0), u * 6.4 + (0, 1.6, 0), u * 10.5 + (0, 0.2, 0), u * (13 + 2 * (k % 3)) + (0, -4, 0)], [2.7, 2.0, 1.3, 0.5], bark, 8, k + 2, 0.12)
    s.rock((-6.2, 12, 1.4), (4.4, 5, 4.4), WOOD3, 5, 20).rock((-6.9, 12, 1.6), (3.4, 2.9, 2.9), 0x2E2722, 6, 18)  # a rotted hollow
    for k in range(4):
        s.cylinder((-3.4 + 0.5 * k, 17 + 2.4 * k, 4.2 - 0.6 * k), 2.0 - 0.3 * k, 0.5, 0xA9794C, 10, 1.2 - 0.2 * k)
    crown, leaf = np.array((6, 46, -3)), s.part("LEAVES", anim="Foliage", pivot=(6, 46, -3))
    for k in range(9):
        a = k * 0.698 + 0.2
        u = np.array((math.cos(a), 0, math.sin(a)))
        q, h = r.uniform(11, 20), (6, 15, 10)[k % 3] + r.uniform(-2, 2)
        bough(s, [crown - (0, 7, 0), crown + u * q * 0.3 + (0, h * 0.45, 0), crown + u * q * 0.65 + (0, h * 0.8, 0), crown + u * q + (0, h * 0.6, 0)], [1.9, 1.4, 0.9, 0.3], bark, 7, k + 10, 0.1)
        for j, (f, size) in enumerate(((0.55, 13), (0.95, 11), (0.75, 9))):  # overlapping leaf masses, lighter on top
            c = crown + u * q * f + (np.array((-u[2], 0, u[0])) * (j - 1) * 5) + (0, h * (0.85 - 0.12 * j) + 1.5 * (j == 2), 0)
            leaf.rock(c, (size * 1.1, size * 0.72, size), (LEAF, LEAF2, LEAF)[j], 40 + k * 3 + j, 24)
            leaf.rock(c + (0, size * 0.17, 0), (size * 0.86, size * 0.5, size * 0.8), LEAF3, 80 + k * 3 + j, 20)
        for j in range(7):  # curtains of leaf falling almost to the water
            b = a + (j - 3) * 0.105
            v = np.array((math.cos(b), 0, math.sin(b)))
            top, drop = crown + v * (q + r.uniform(-3, 4)) + (0, h * 0.8, 0), (24, 41, 33, 46, 28, 37, 20)[(j + k * 2) % 7] * r.uniform(0.85, 1.05)
            w = r.uniform(1.2, 1.7)
            path = [top + v * d - (0, drop * f, 0) for f, d in ((0, -1), (0.2, 1.8), (0.42, 2.9), (0.63, 3.2), (0.82, 3.5), (1, 3.3))]
            plume(leaf, path, (w * 0.7, w * 1.15, w * 0.85, w * 1.1, w * 0.75, w * 0.15), (LEAF, LEAF2, LEAF3, 0x5B8646)[(k + j) % 4], v, 0.55)
    leaf.rock(crown + (0, 14, 0), (19, 13, 18), LEAF, 77, 28).rock(crown + (1, 17, 0), (15, 9, 14), LEAF3, 78, 22)
    return s


def small_heron(s, at, k=1.0, yaw=0):
    """Carved heron, about nine studs at k = 1, on one leg."""
    c = Host()
    shell(c, smooth([((0, 4.5, 3.6), 0.2, 0.15), ((0, 5.1, 1.6), 1.0, 0.8), ((0, 5.6, 0), 1.2, 1.1), ((0, 6.1, -1.3), 0.7, 0.75)], 6), lambda i, k: (SLATE, SLATE2, 0x748C94)[(i + k) % 3], 9)
    shell(c, smooth([((0, 5.9, -1.0), 0.66, 0.66), ((0, 7, -1.9), 0.42, 0.45), ((0, 8, -1.1), 0.36, 0.36), ((0, 9, -1.0), 0.36, 0.36), ((0, 9.5, -1.6), 0.46, 0.44), ((0, 9.5, -2.1), 0.22, 0.24)], 8), PALE, 8)
    c.hull([(-0.22, 9.55, -2.0), (0.22, 9.55, -2.0), (0, 9.75, -2.0), (0, 9.3, -2.0), (0, 9.42, -4.4)], BEAK)
    for d in (-1, 1):
        for j in range(3):
            plume(c, [(d * (1.12 - 0.1 * j), 5.4 + 0.42 * j, -0.9), (d * (1.2 - 0.12 * j), 5.1 + 0.42 * j, 0.6), (d * (0.75 - 0.1 * j), 4.6 + 0.4 * j, 2.6 - 0.4 * j)], (0.34, 0.42, 0.08), (SLATE3, SLATE2, SLATE)[j], (d, 0.3, 0))
        c.hull([(d * 0.3, 9.7, -1.9), (d * 0.42, 9.75, -1.4), (0, 9.98, -1.6), (d * 0.2, 9.9, -0.9), (d * 0.1, 9.75, 1.2)], CREST)
    c.beam((0, 5.2, 0.4), (0, 2.6, 0.55), 0.46, SLATE3, 6).beam((0, 2.7, 0.55), (0, -0.4, 0.4), 0.34, SLATE3, 6).rock((0, 2.65, 0.55), (0.6, 0.6, 0.6), SLATE2, 2, 12)
    c.beam((0.5, 5, 0.4), (0.5, 3.4, 1.2), 0.36, SLATE3, 6).beam((0.5, 3.45, 1.15), (0.5, 3.5, -0.6), 0.28, SLATE3, 5)
    return s.add(c, at=at, yaw=yaw, scale=k)


def hide(depth):
    """Timber hide on the bank: slot window at eye level towards the pool (-Z), bench, thatched cone. It enters from +Z.
    depth(x, z) is the real ground below the floor: every leg is cut to it, and the long ones are braced."""
    s, legs = Host(), [(x, z) for x in (-7, 0, 7) for z in (-6, 6)]
    foot = {p: min(-0.5, depth(*p)) for p in legs}
    for k, (x, z) in enumerate(legs):
        s.beam((x * 1.0, foot[x, z] - 4, z), (x, 13 if x else 0, z), 1.35, WOOD3 if k % 2 else 0x4C3D34, 8)
        s.beam((x, -1.6, z), (x, -0.8, z), 1.7, ROPE, 8)
        for j in range(3):
            a = j * 2.2 + k
            s.rock((x + 1.3 * math.cos(a), foot[x, z] + 0.2, z + 1.3 * math.sin(a)), (2.4 - 0.3 * j, 1.8, 2.0), (STONE, 0x64746A, MOSS2)[j], k * 3 + j, 15)
    for a, b in (((-7, -6), (0, -6)), ((0, -6), (7, -6)), ((-7, -6), (-7, 6)), ((7, -6), (7, 6)), ((0, -6), (0, 6))):
        top, low = -1.2, max(foot[a], foot[b])
        while top - low > 3.5:  # crossed braces and a rail, storey by storey
            under = max(low + 0.6, top - 9)
            s.beam((a[0], top, a[1]), (b[0], under, b[1]), 0.55, WOOD, 6)
            s.beam((a[0], under, a[1]), (b[0], top, b[1]), 0.55, WOOD3, 6)
            s.beam((a[0], under, a[1]), (b[0], under, b[1]), 0.7, WOOD3, 6)
            top = under
    for z in (-6, 0, 6):
        s.beam((-8.6, -0.6, z), (8.6, -0.6, z), 1.0, WOOD3, 7)
    for k in range(11):
        s.box((-8 + 1.6 * k, 0.42 - 0.04 * (k % 2), 0.1 * (k % 3)), (1.5, 0.8, 15.2 - 0.3 * (k * 3 % 4)), (WOOD, WOOD2, 0x695642)[k * 2 % 3])
    for k in range(11):  # front: boards below and above the slot
        x = -7.4 + 1.48 * k
        s.box((x, 2.6, -6.6), (1.46, 3.9 + 0.25 * (k % 3), 0.55 + 0.12 * (k % 2)), (WOOD, WOOD2, 0x695642)[k % 3]).box((x, 10.2, -6.6), (1.46, 3.4, 0.55 + 0.12 * (k % 2)), (WOOD2, 0x695642, WOOD)[k % 3])
    for y in (1.6, 8.8, 11.4):
        s.beam((-8.4, y, -7.0), (8.4, y, -7.0), 0.55, WOOD3, 6)
    for d in (-1, 1):
        for k in range(8):
            s.box((d * 7.8, 6.2, -5.5 + 1.52 * k), (0.55 + 0.12 * (k % 2), 11.2 - 0.3 * (k * 3 % 4), 1.5), (WOOD, WOOD2, 0x695642)[k % 3])
        for y in (2.2, 9.8):
            s.beam((d * 8.25, y, -6.4), (d * 8.25, y, 6.6), 0.5, WOOD3, 6)
        s.beam((d * 8.2, 2.4, -6), (d * 8.2, 9.6, 6), 0.45, WOOD3, 5)
    s.box((0, 4.7, -7.0), (16.6, 0.6, 2.4), WOOD2)
    for x in (-6, 0, 6):
        s.beam((x, 2.9, -6.9), (x, 4.5, -7.9), 0.45, WOOD3, 5)
    s.box((0, 2.4, -1.6), (10, 0.5, 1.2), WOOD2).box((0, 2.4, -2.9), (10, 0.5, 1.2), WOOD)
    for x in (-3.8, 3.8):
        for z in (-3.0, -1.5):
            s.beam((x * 1.08, 0.7, z), (x, 2.3, z), 0.5, WOOD3, 6)
    thatch(s, 13.4, 13.5, 11.8, 5, 30, ((THATCH, 0xA68F52, 0x9A8549), (0x9A8549, 0x8F7A45, 0xA68F52)), curve=1.15, seed=17, moss=(-0.2, -0.5, -0.8))
    s.beam((0, 24.4, 0), (0, 28.6, 0), 0.7, WOOD3, 8)
    small_heron(s, (0, 28.2, 0), 0.42)
    run = max(2.0, min(9.0, -depth(0, 11) * 1.2 + 2))  # a ramp in from the trail
    for k in range(4):
        s.beam((-2.7 + 1.8 * k, 0.2, 7), (-2.7 + 1.8 * k, min(0.3, depth(0, 7.5 + run)) - 0.4, 7.5 + run), 1.7, (WOOD2, WOOD)[k % 2], 7)
    # Left behind on the sill: a carved bird and a cup. A basket under the bench, a lamp overhead.
    small_heron(s, (5.4, 5.0, -7.3), 0.16, 30)
    s.lathe([(0.34, 5.0), (0.46, 5.9), (0.38, 5.9), (0.3, 5.3)], (0xA5694A, 0xA5694A, 0x2E2722), 9, (-4.4, 0, -7.1))
    basket(s, (2.2, 0.82, -2.2), 0.8, 1.0, 0xB4563F)
    s.beam((-7, 11.8, 2.5), (7, 11.8, 2.5), 0.5, WOOD3, 6)
    s.hang("RW_GOURD", (4.4, 11.8, 2.5), scale=0.75)
    s.hang("RW_HIDE_SHUTTER", (0, 8.4, -7.0))
    s.lathe([(0.55, 5.0), (0.3, 5.3), (0.16, 6.2)], IRON, 8, (-1.2, 0, -7.2))
    s.hang("RW_HIDE_SPYGLASS", (-1.2, 6.3, -7.2), 12)
    return s


def shutter():
    """Board propped open over the slot; the origin is its hinge line, so it drops shut by turning about its own X."""
    s, tilt = Host(), 86
    for k in range(8):
        x = -5.6 + 1.6 * k
        s.box((x, -1.7 * math.cos(math.radians(tilt)), -1.7 * math.sin(math.radians(tilt))), (1.52, 3.4, 0.3), (WOOD2, WOOD)[k % 2], pitch=tilt)
    for f in (0.6, 2.8):
        s.beam((-6.3, -f * math.cos(math.radians(tilt)) + 0.2, -f * math.sin(math.radians(tilt)) - 0.12), (6.3, -f * math.cos(math.radians(tilt)) + 0.2, -f * math.sin(math.radians(tilt)) - 0.12), 0.32, WOOD3, 5)
    for x in (-5.4, 5.4):
        s.beam((x, 0.1, 0.1), (x, -1.2, -2.3), 0.4, IRON, 5)
    return s


def spyglass():
    """Brass glass on a pin, looking down at the heron's foot. Turns about the pin at the origin."""
    s, way = Host(), np.array((0, -0.1, -1)) / math.hypot(0.1, 1)
    for a, b, w, c in ((-1.7, -1.4, 0.62, 0x8A5533), (-1.45, -0.4, 0.46, 0xB98A45), (-0.5, 0.9, 0.62, 0x6B4630), (0.8, 2.1, 0.8, 0xB98A45), (2.0, 2.4, 0.98, 0x8A5533)):
        s.beam(way * a, way * b, w, c, 10)
    return s.beam(way * 2.36, way * 2.44, 0.78, 0x7FA7A0, 10).beam((0, -0.4, 0), (0, 0, 0), 0.4, IRON, 7)


def perch():
    """Trail post with a carved heron looking at the next one."""
    s = Host()
    bough(s, [(0, -6, 0), (0.1, 0, 0), (0, 2.4, 0.1), (0, 4.5, 0)], [1.7, 1.5, 1.2, 1.25], (WOOD, WOOD3, 0x685541), 10, 3, 0.08)
    s.lathe([(1.7, 4.3), (1.85, 4.7), (1.6, 5.1)], WOOD3, 10)
    for y in (3.0, 3.45, 3.9):
        s.lathe([(1.32, y - 0.2), (1.42, y), (1.32, y + 0.2)], ROPE, 10)
    s.beam((1.35, 3.2, 0.3), (1.6, 1.9, 0.5), 0.2, 0x8A5C9E, 3).beam((1.3, 3.2, 0.6), (1.45, 1.5, 0.9), 0.2, ROPE, 3)
    small_heron(s, (0, 5.2, 0), 0.8)
    for k in range(6):
        a = k * 1.1
        s.rock((1.7 * math.cos(a), 0.05, 1.7 * math.sin(a)), (2.3 - 0.2 * (k % 3), 1.7, 1.9), (STONE, MOSS2, 0x64746A)[k % 3], 3 + k, 15)
    return s


def stair(run, drop, depth):
    """Log stair from the ridge (origin, top) down along -X to the water, with a landing out over it. Its posts are cut to the real ground."""
    s, n = Host(), int(drop / 1.45)
    for k in range(n):
        x, y = -run * (k + 0.5) / n, -drop * (k + 0.5) / n
        s.box((x + 0.2, y - 0.42, 0), (run / n + 0.5, 0.85, 9 - 0.25 * (k * 2 % 3)), (WOOD2, WOOD, 0x695642)[k % 3])
        s.box((x - run / n / 2 - 0.12, y - 0.42, 0), (0.42, 1.0, 9.3 + 0.2 * (k % 2)), WOOD3)
        if k % 6 == 0:
            for d in (-1, 1):
                low = min(y - 3, depth(x, d * 4.8))
                s.beam((x, low - 3, d * 4.8), (x, y + 5, d * 4.8), 0.9, WOOD3, 7)
                s.beam((x, y + 4.2, d * 4.8), (x, y + 4.8, d * 4.8), 1.25, ROPE, 7)
                for j in range(2):
                    s.rock((x + 1.0 - 1.9 * j, low + 0.2, d * (5.0 + 0.5 * j)), (2.1, 1.5, 1.8), (STONE, MOSS2)[j], k + j, 13)
                if k + 6 < n:
                    q = np.array((x - run * 6 / n, y - drop * 6 / n, d * 4.8))
                    for up, thick in ((4.4, 0.38), (2.5, 0.28)):
                        rope(s, (x, y + up, d * 4.8), q + (0, up, 0), 0.45, thick, 4)
            if y - min(depth(x, 4.8), depth(x, -4.8)) > 6:
                s.beam((x, y - 1.6, -4.8), (x, min(depth(x, 4.8), y - 6) + 1, 4.8), 0.5, WOOD, 6)
    for d in (-1, 1):
        s.beam((0, -1.8, d * 4), (-run, -drop - 1.8, d * 4), 1.3, WOOD3, 7)
    for k in range(14):
        s.box((-run - 1.0 - 1.62 * k, -drop - 0.6 - 0.04 * (k % 2), 0.1 * (k % 3)), (1.54, 0.8, 13 - 0.35 * (k * 2 % 3)), (WOOD, WOOD2, 0x695642)[k * 2 % 3])
    for z in (-5, 5):
        s.beam((-run + 0.4, -drop - 1.4, z), (-run - 23.6, -drop - 1.4, z), 1.0, WOOD3, 7)
    for j, x in enumerate((-run - 2, -run - 12, -run - 22)):
        for d in (-1, 1):
            s.beam((x, -drop - 10, d * 6), (x, -drop + (4 if j != 1 else 0.6), d * 6), 1.15, WOOD3, 8)
            s.beam((x, -drop - 2.2, d * 6), (x, -drop - 1.2, d * 6), 1.5, ROPE, 8)
            s.cylinder((x, -drop + (4 if j != 1 else 0.6), d * 6), 0.62, 0.45, WOOD2, 8, 0.2)
    for d in (-1, 1):
        rope(s, (-run - 2, -drop + 3.4, d * 6), (-run - 22, -drop + 3.4, d * 6), 1.1, 0.34, 6)
    for x, z, y in ((-run - 22, 6, -drop + 4), (0.4, -4.8, 5)):  # a lamp at each end
        if y > 4:
            s.beam((x, -3, z), (x, y + 3.4, z), 0.9, WOOD3, 7)
        else:
            s.beam((x, y, z), (x, y + 4.6, z), 0.8, WOOD3, 7)
        top = y + (3.2 if y > 4 else 4.4)
        s.beam((x, top, z), (x, top + 0.3, z - 2.2 * np.sign(z)), 0.42, WOOD3, 6)
        s.hang("RW_GOURD", (x, top + 0.1, z - 1.9 * np.sign(z)), scale=0.9)
    basket(s, (-run - 19.5, -drop - 0.2, -4.2), 1.1, 1.4, 0x8E9690)
    s.beam((-run - 21.4, -drop - 0.3, -3.2), (-run - 25, -drop + 6.8, -1.5), 0.24, WOOD2, 5)  # a rod left out over the water
    s.beam((-run - 25, -drop + 6.8, -1.5), (-run - 25.4, -drop + 0.4, -1.5), 0.08, ROPE, 3)
    return s


def make(kit, level, stairs=(75, 60, lambda x, z: -99), below=lambda x, z: -12):
    """Every mesh, shared pieces first."""
    add(kit, "HP_GOURD", gourd_lamp(), False, anim="Sway")
    kit.mesh("HP_HIDE_SHUTTER", shutter())
    kit.mesh("HP_HIDE_SPYGLASS", spyglass(), False)
    add(kit, "HP_HERON_NECK", heron_neck(), anim="Sway", pivot=NECK)
    for d, name in ((-1, "HP_HERON_WING_L"), (1, "HP_HERON_WING_R")):
        kit.mesh(name, heron_wing(d), anim="Sway", pivot=(d * WING[0], *WING[1:]))
    add(kit, "HP_HERON", heron(), seat="free")
    for name in ("HP_HERON_NECK", "HP_HERON_WING_L", "HP_HERON_WING_R"):
        kit.fit("HP_HERON", name)
    kit.mesh("HP_WATER", pool(shore(level)), False, effect="Water", emit=(0, LEVEL, 0))
    kit.mesh("HP_RIPPLES", ripples(), False, anim="Pulse")
    kit.mesh("HP_REEDS_A", reeds(4), False, anim="Foliage")
    kit.mesh("HP_REEDS_B", reeds(9), False, anim="Foliage")
    kit.mesh("HP_LILIES", lilies(), False, anim="Moored")
    add(kit, "HP_WILLOW", willow(), seat="free")
    add(kit, "HP_HIDE", hide(below), seat="free")
    add(kit, "HP_PERCH", perch(), seat="free")
    add(kit, "HP_STAIR", stair(*stairs), seat="free")
    add(kit, "HP_PUNT", punt(), anim="Moored", pivot=(0, 0.6, 0))
    kit.mesh("HP_DRIFT_LOG", drift_log(), effect="Mist", emit=(0, 1, 0))
    add(kit, "HP_FENLIGHT", fenlight(), seat="free")
    for k in (1, 2):
        kit.mesh(f"HP_FOOTING_{' AB'[k]}", footing(k), k == 1, seat="free")


def main():
    kit = Set("landmark_heron_pool")
    bed = ground(X, Z)
    level = bed + LEVEL
    top_x, stair_z = X + 128, Z - 34  # on the crest of the ridge
    top = ground(top_x, stair_z)
    foot_x = next(x for x in np.arange(top_x, X + 20, -2.0) if ground(x, stair_z) < level)
    hide_y = ground(X + 128.5, Z + 35) + 0.3  # its back edge meets the crest, so you walk straight in

    def below(x, z):
        p = turn((x, 0, z), 78)
        return ground(X + 121 + p[0], Z + 34 + p[2]) - hide_y
    make(kit, level, (top_x - foot_x, top - level - 1.6, lambda x, z: ground(top_x + x, stair_z + z) - top - 0.4), below)
    kit.place("HP_HERON", X, Z, FACING, y=bed, scale=SIZE)
    kit.place("HP_WATER", X, Z, y=bed)
    foot = turn((-5 * SIZE, 0, 5 * SIZE), FACING)
    kit.place("HP_RIPPLES", X + foot[0], Z + foot[2], y=level + 0.1)
    kit.place("HP_STAIR", top_x, stair_z, y=top + 0.4)
    kit.place("HP_HIDE", X + 121, Z + 34, 78, y=hide_y)
    r, reach = np.random.default_rng(14), shore(level)
    for k in range(36):  # reeds round the margin, open where the stair lands and before the hide
        if k in (0, 1, 2, 33, 34, 35) or k % 3 == 1:
            continue
        a, d = k * math.pi / 18, reach[k] - r.uniform(2, 9)
        if math.hypot(X + math.cos(a) * d - foot_x + 14, Z + math.sin(a) * d - stair_z) < 30:
            continue
        kit.place(f"HP_REEDS_{'AB'[k % 2]}", X + math.cos(a) * d, Z + math.sin(a) * d, k * 37, y=level - 0.7, scale=round(r.uniform(1.1, 1.6), 2))
    for x, z, size in ((38, 26, 2.2), (-34, 30, 2.4), (-40, -30, 2), (30, -58, 1.9), (4, 52, 2.2), (46, 30, 1.6), (-29, 38, 1.7), (-46, -24, 1.5), (24, -50, 1.4)):
        kit.place("HP_LILIES", X + x, Z + z, x * 5, y=level + 0.12, scale=size)
    a = 25
    kit.place("HP_WILLOW", X + math.cos(a * math.pi / 18) * (reach[a] + 9), Z + math.sin(a * math.pi / 18) * (reach[a] + 9), 40, sink=1, scale=1.25)
    for x, z, yaw in ((114, -330, 200), (142, -262, 150), (114, -194, 205), (142, -122, 140), (112, -62, 60)):
        kit.place("HP_PERCH", X + x, Z + z, yaw, sink=0.2)
    kit.place("HP_PUNT", foot_x - 13, stair_z + 10.5, 8, y=level - 0.75)
    for k, d, yaw in ((7, 3, 40), (13, 2, 110), (22, 4, 200), (29, 3, 300)):  # mist and fireflies along the edge
        x, z = X + math.cos(k * math.pi / 18) * (reach[k] - d), Z + math.sin(k * math.pi / 18) * (reach[k] - d)
        kit.place("HP_DRIFT_LOG", x, z, yaw, y=level + 0.1, scale=1.2)
        x, z = X + math.cos((k + 2) * math.pi / 18) * (reach[k + 2] + 7), Z + math.sin((k + 2) * math.pi / 18) * (reach[k + 2] + 7)
        kit.place("HP_FENLIGHT", x, z, yaw + 50, sink=0.4, scale=1.2)
    for k in range(3, 34, 4):  # stones and sedge where water meets bank
        x, z = X + math.cos(k * math.pi / 18) * (reach[k] + 1), Z + math.sin(k * math.pi / 18) * (reach[k] + 1)
        kit.place(f"HP_FOOTING_{'AB'[k // 4 % 2]}", x, z, k * 50, sink=0.2, scale=1.5)
    kit.view("far", (X - 26, ground(X - 26, Z - 1433) + 9, Z - 1433), (X, bed + 100, Z))
    kit.view("near", (X + 128, ground(X + 128, Z - 96) + 7, Z - 96), (X, bed + 100, Z))
    kit.view("side", (X + 124, ground(X + 124, Z + 8) + 8, Z + 8), (X, bed + 88, Z - 8))
    kit.view("close", (X + 126, hide_y + 6.4, Z + 35), (X, bed + 50, Z))
    kit.view("landing", (foot_x - 34, level + 8, stair_z + 26), (foot_x + 14, level + 20, stair_z))
    kit.view("under_hide", (X + 88, ground(X + 88, Z + 66) + 7, Z + 66), (X + 114, hide_y - 6, Z + 34))
    kit.view("hide_door", (X + 131, ground(X + 131, Z + 66) + 5.5, Z + 66), (X + 123, hide_y + 6, Z + 34))
    kit.view("stair_top", (top_x + 5, top + 8, stair_z + 13), (top_x - 14, top - 8, stair_z))
    kit.view("water", (X + 30, level + 6, Z + 58), (X - 8, level + 14, Z - 10))
    kit.view("head", (X + 62, bed + 178, Z - 70), (X, bed + 152, Z - 12))
    kit.free("HP_WATER", "HP_RIPPLES", "HP_LILIES", "HP_PUNT")
    kit.finish()


if __name__ == "__main__":
    main()
