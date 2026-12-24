"""Ethereal Scape's three action spots: the Court of the Hanging Blade, the Broken Skystair and the Eye. Spots: prop_tools.arenas().

Ring: an ivory court in a crown of claws, under a hundred-stud sword that hangs in the air on golden chains.
Climb: floating isles, slabs and turning discs in a spiral round a bell tower snapped in two, its upper half adrift.
Run: slabs over nothing, crescent pendulums, a halo of knives, a bladed hoop, and out through the pupil of a giant eye.
Whatever moves, glows, triggers or can be won is its own mesh or a show() spot. No game rules here. Run as prop_tools.py says."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, arenas, turn  # noqa: E402
from cover_tools import boulder, mix, solid, tuft  # noqa: E402
from arena_verdant_valley import around, block, both, chain, curve, frames, hoop, loft, pose, rim, rot, taper  # noqa: E402

IVORY, IVORY2, IVORY3, SHADE = 0xC6C2A2, 0xB3AE8E, 0xD0CCAE, 0x8E8A72
GOLD, GOLD2, GOLD3 = 0xCBA13C, 0xA4752A, 0x74501F
VIOLET, VIOLET2, DEEP, INDIGO = 0x8A4FE0, 0x5E2EB2, 0x3B2470, 0x232C5C
ROCK, ROCK2, ROCK3 = 0x6B7A8C, 0x5A687B, 0x7A8899
MINT, MINT2, MINT3, STEEL, STEEL2 = 0x4F9473, 0x5CA180, 0x448468, 0xA3ADB8, 0x7C8898
CRYSTAL, CRYSTAL2 = 0x3E93C9, 0x2C6F9F


# ---------------------------------------------------------------- shapes
def blade(s, path, wide, thick, flat, light=STEEL, dark=STEEL2, back=0.6, spine=None):
    """Curved blade: a sharp outer edge, a ridge on each face, a blunter back. flat is the way its faces look."""
    rows, flat = [], np.array(flat, float) / np.linalg.norm(flat)
    for (p, t, _, _), w, h in zip(frames(path), wide, [thick] * len(path) if isinstance(thick, (int, float)) else thick):
        out = np.cross(flat, t)
        out /= np.linalg.norm(out)
        n = np.cross(t, out)
        rows.append([p + out * w, p + n * h / 2, p - out * w * back, p - n * h / 2])
    return loft(s, rows, lambda i, k: (light, spine or dark, dark, spine or light)[k] if spine else (light, dark, mix(dark, 0, 0.15), mix(light, dark, 0.4))[k])


def crescent(s, at, m, radius, wide, thick, span, n=12, light=STEEL, dark=STEEL2):
    """Moon blade in the XY plane of m, its horns up; sharp along the outside."""
    rows = []
    for u in np.linspace(0, 1, n):
        a, w = math.radians(-90 - span / 2 + span * u), max(0.05, math.sin(math.pi * u) ** 0.75)
        d = np.array((math.cos(a), math.sin(a), 0))
        rows.append([np.array(at) + m @ q for q in (d * (radius + wide * 0.4 * w), d * (radius - wide * 0.05) + (0, 0, thick / 2 * w), d * (radius - wide * 0.6 * w), d * (radius - wide * 0.05) - (0, 0, thick / 2 * w))])
    return loft(s, rows, lambda i, k: (light, dark, dark, light)[k])


def shard(s, base, tip, r, tones=(VIOLET2, DEEP), sides=6, belly=0.6):
    """Crystal: widest part way up, faces in turn light and dark."""
    base, tip = np.array(base, float), np.array(tip, float)
    return loft(s, around([base, base + (tip - base) * belly, tip], (r * 0.62, r, r * 0.04), sides, 0.3), lambda i, k: mix(tones[k % 2], tones[0], 0.35 * i))


def swept(s, profile, a0, a1, n, color):
    """Turn a (radius, height) outline round Y from one compass angle to another. color(gap, side)."""
    return loft(s, [[rim(a, r, y) for r, y in profile] for a in np.linspace(a0, a1, n)], color)


def drum_(s, at, rings, sides, color, m=None, flute=0.0):
    """Turned stone: (radius, height) rings about Y, fluted or not, set down by a matrix."""
    m = np.eye(3) if m is None else m
    return loft(s, [[np.array(at) + m @ rim(360 * k / sides, r * (1 - flute * (k % 2)), y) for k in range(sides)] for r, y in rings], color)


def isle(r, depth, seed, crystals=3, grass=True):
    """Floating isle: meadow top at Y 0, gold rim, three broken tiers of rock, crystals out of the tip."""
    s, rng, n = Shape(), np.random.default_rng(seed), 13
    k = rng.uniform(0.86, 1.1, n) * (1 + 0.07 * np.sin(np.arange(n) * 2.1 + seed))
    rows, tones = [], []
    for y, w, c in ((0.0, 0.9, 0), (-0.45, 1.0, 1), (-0.8, 1.05, 2), (-1.9, 1.02, 3), (-2.3, 0.9, 4), (-0.26 * depth - 2, 0.86, 5), (-0.3 * depth - 2, 0.66, 4), (-0.58 * depth - 1.6, 0.56, 5), (-0.62 * depth - 1.6, 0.38, 4), (-depth, 0.1, 4)):
        q = k * (rng.uniform(0.9, 1.1, n) if c > 3 else 1)
        rows.append([rim(360 * j / n, r * w * q[j], y + (rng.uniform(-0.6, 0.6) if c > 4 else 0)) for j in range(n)])
        tones.append((MINT3, GOLD, GOLD2, ROCK2, ROCK, ROCK2)[c])
    top = MINT if grass else IVORY2
    start = len(s.faces)
    loft(s, rows, lambda i, j: mix(tones[i], (ROCK3 if i > 3 else GOLD3), rng.uniform(0, 0.35)))
    for f in range(start, len(s.faces)):
        if all(abs(s.verts[v][1]) < 0.01 for v in s.faces[f]):
            s.colors[f] = (top, MINT2 if grass else IVORY, mix(top, MINT3 if grass else SHADE, 0.6))[f % 3]
    for j in range(crystals):
        a, q = 360 * j / crystals + 40 * seed, 0.0 if j == 0 else r * 0.28
        p = rim(a, q, -depth * (0.9 if j == 0 else 0.62))
        shard(s, p + (0, 1.5, 0), p + rim(a, q * 0.3, -depth * rng.uniform(0.32, 0.5)), r * 0.1, (CRYSTAL, CRYSTAL2), 5)
    for j in range(4):  # roots
        a = 90 * j + 30 * seed
        path = curve([rim(a, r * 0.8, -2.2), rim(a + 6, r * 0.76, -depth * 0.3), rim(a - 5, r * 0.5, -depth * rng.uniform(0.45, 0.6))], 5)
        loft(s, around(path, taper(0.45, 0.06, 5), 4), 0x5A4227)
    if grass:
        for j in range(5):
            a, q = 72 * j + 17 * seed, r * rng.uniform(0.66, 0.8)
            tuft(s, rim(a, q), 1.7, 1.6, 4, (MINT2, MINT3, 0x74B08E), seed * 9 + j, 0.5, dig=0.4)
    return s


def horn(path, radii, bands=(), sides=9, gem=True):
    """Ivory horn with growth rings, gold collars and a gold tip."""
    s = Shape()
    n = len(path)
    loft(s, around(path, [r * (1.05 if i % 2 else 0.97) for i, r in enumerate(radii)], sides, 0.2), lambda i, k: mix((IVORY, IVORY2, IVORY3)[k % 3], SHADE, 0.42 * (i % 2) + 0.06 * (k % 2)))
    for i in bands:
        p, t = frames(path)[i][:2]
        hoop(s, p, t, radii[i] * 0.98, radii[i] * 0.22 + 0.15, radii[i] * 0.8, GOLD2, sides)
        hoop(s, p, t, radii[i] * 1.0, radii[i] * 0.32 + 0.2, radii[i] * 0.34, GOLD, sides)
    p, q = np.array(path[-1]), np.array(path[-2])
    d = (p - q) / np.linalg.norm(p - q)
    r = max(radii[-1], 0.25)
    return loft(s, around([p - d * r * 2.4, p - d * r * 1.6, p + d * r * 1.2, p + d * r * 8], (r * 1.1, r * 1.7, r * 1.4, r * 0.06), 7), lambda i, k: GOLD if k % 2 else GOLD2)


# ---------------------------------------------------------------- the ring
def court():
    """Ivory court: rings of flagstones, a gold sun let into it, a violet seal in the middle, a few slabs heaved and lost."""
    s, rng, n = Shape(), np.random.default_rng(4), 40
    radii = (4.5, 11, 12.2, 19, 26.4, 27.6, 33.6, 39.6)
    pts, faces, cols = [(0, 0.5, 0)], [], []
    for r in radii:
        pts += [tuple(rim(360 * k / n, r, 0.5)) for k in range(n)]
    pts += [tuple(rim(360 * k / n, 40.4, -4)) for k in range(n)]
    for i in range(-1, len(radii)):
        a, b = 1 + i * n, 1 + (i + 1) * n
        for k in range(n):
            j = (k + 1) % n
            faces.append((0, 1 + k, 1 + j) if i < 0 else (a + k, b + k, b + j, a + j))
            slab = np.random.default_rng((i + 2) * 97 + k // (5 if i < 1 else 2 if i < 4 else 1)).uniform(0, 1)
            cols.append(DEEP if i < 0 else GOLD2 if i in (1, 4) else mix((IVORY2, SHADE, 0xA39F84)[int(slab * 3)], ROCK, 0.22 * slab))
    s.poly(pts, faces, cols)
    for k in range(16):  # sun: long and short rays
        a, r = 22.5 * k, 25.6 if k % 2 == 0 else 19.5
        for e, c in ((-1, GOLD), (1, GOLD2)):
            s.hull([p + (0, y, 0) for p in (rim(a, 12.4), rim(a + e * 8.4, 12.6), rim(a, r)) for y in (0.1, 0.66)], c)
    for k in range(8):
        a = 45 * k
        s.hull([p + (0, y, 0) for p in (rim(a, 10.4), rim(a + 7, 7.6), rim(a - 7, 7.6), rim(a, 4.9)) for y in (0.1, 0.68)], VIOLET2 if k % 2 else GOLD)
    hoop(s, (0, 0.35, 0), (0, 1, 0), 4.2, 0.7, 0.7, GOLD, 20)
    for k in range(20):  # heaved slabs, their edges showing
        a, r = k * 137.5, rng.uniform(28.6, 36.5) if k % 3 else rng.uniform(14, 24)
        block(s, rim(a, r, 0.42), (rng.uniform(3.6, 5.6), 1.0, rng.uniform(3.2, 4.8)), mix(IVORY, SHADE, rng.uniform(0, 0.5)), rot(a, rng.uniform(-4, 4), rng.uniform(-4, 4)), 0.25)
    for k in range(9):  # grass where slabs are gone
        a, r = k * 41 + 9, rng.uniform(30, 37)
        s.hull([rim(a + d, r + q, y) for d, q, y in ((-3.4, -1.8, 0.2), (3, -2, 0.2), (3.6, 1.7, 0.2), (-3, 2, 0.2), (0, 0, 0.95))], MINT3)
        tuft(s, rim(a, r, 0.6), 2.2, 2.6, 6, (MINT, MINT2, 0x74B08E), k, 0.5)
    return s


def court_wall():
    """A quarter of the court's edge, its middle at +Z: gold-lipped wall to stand on, and five great claws that close over it."""
    s, rng = Shape(), np.random.default_rng(2)
    profile = ((39.4, -4), (39.4, 1.9), (39.9, 2.3), (39.9, 3.1), (39.3, 3.5), (39.3, 4.3), (43.7, 4.3), (43.7, 3.5), (43.1, 3.1), (43.1, 1.6), (44.8, 1.0), (44.8, -4))
    tone = rng.uniform(0, 0.6, (12, 12))
    swept(s, profile, -35, 35, 12, lambda i, k: GOLD if k in (4, 6) else GOLD2 if k in (3, 7) else mix(IVORY if k in (5, 0) else IVORY2, SHADE, tone[i, k]))
    for a in np.linspace(-35, 35, 6):  # piers that carry the claws
        m, end = rot(a), abs(a) > 34
        block(s, rim(a, 41.8, 1.2 if not end else 2.2), (3.4 if not end else 4.6, 9.6 if not end else 11.6, 6.9), mix(IVORY3, SHADE, rng.uniform(0, 0.25)), m, 0.6, 0.94)
        for z in (-3.3, 3.3):
            s.hull([rim(a, 41.8) + m @ np.array(p) for p in ((0, 4.6, z * 1.12), (1.0, 3.0, z * 1.12), (0, 1.4, z * 1.12), (-1.0, 3.0, z * 1.12), (0, 3, z * 0.7))], VIOLET2)
        block(s, rim(a, 41.8, 6.2 if not end else 8.3), (4.2 if not end else 5.4, 0.9, 7.6), GOLD2, m, 0.3)
        if end:
            s.hull([rim(a, 41.8, 8.6) + m @ np.array(p) for p in ((-2.2, 0, -3.2), (2.2, 0, -3.2), (2.2, 0, 3.2), (-2.2, 0, 3.2), (0, 5.4, 0))], IVORY)
        else:
            path = curve([rim(a, 45, -2), rim(a, 48.0, 5), rim(a, 49.0, 11), rim(a, 47.2, 17), rim(a, 42.6, 21.4)], 11)
            pose(s, horn(path, taper(1.9, 0.14, 11, 1.3), (3, 6), 7))
            blade(s, path[3:], taper(3.0, 0.3, 8), 0.9, rim(a + 90, 1), IVORY, IVORY2, 0.1)
    for k in range(7):
        a = -31 + k * 10.4
        boulder(s, rim(a, 46 + rng.uniform(0, 2), 0), (2.6, 1.9, 2.4), IVORY2, IVORY3 if k % 2 else MINT, SHADE, 10, k)
    return s


def pylon():
    """One of a pair at each way in: a horn that sweeps over the way (+X), its lantern hung from the tip."""
    s = horn(curve([(-2.4, -6, 0), (-2.8, 3, 0), (-4.4, 11, 0), (-3.4, 19, 0), (0.6, 25.6, 0), (5.6, 27.4, 0)], 15), taper(2.7, 0.3, 15, 1.4), (3, 6, 10), 10)
    drum_(s, (-2.6, 0, 0), ((4.6, -4), (4.6, 1.2), (4.0, 1.7), (3.5, 1.7), (3.3, 3.4), (3.8, 3.8), (3.8, 4.6), (2.6, 4.8)), 12, lambda i, k: GOLD if i in (4, 5) else mix(IVORY, SHADE, 0.3 * (k % 3) / 2))
    for d in (-1, 1):  # swept fins on the outside
        for k in range(3):
            blade(s, curve([(-4.2, 5 + k * 5.4, 0), (-7.4 - k * 0.3, 7.6 + k * 5.4, d * 1.0), (-8.8 - k * 0.6, 12.4 + k * 5.6, d * 1.6)], 6), taper(1.7, 0.08, 6), 0.8, (0.2, 0, 1), GOLD, GOLD2)
    return s


def lantern():
    """Hanging cage, origin at its ring. The light is a separate mesh at (0, -4.4, 0)."""
    s = chain(Shape(), (0, 0.6, 0), (0, -1.6, 0), 0.9, GOLD2, worn=GOLD)
    drum_(s, (0, -2.7, 0), ((1.7, 0), (1.5, 0.5), (0.5, 1.3)), 6, lambda i, k: GOLD if k % 2 else GOLD2)
    drum_(s, (0, -6.9, 0), ((0.1, -1.4), (0.8, 0), (1.5, 0.6), (1.5, 1.0)), 6, lambda i, k: GOLD2 if k % 2 else GOLD)
    for a in range(0, 360, 60):
        s.beam(rim(a, 1.45, -6.0), rim(a, 1.6, -2.6), 0.28, GOLD3)
    return s


def sword():
    """The hanging blade, point at the origin, ninety studs to the pommel; it faces Z."""
    s, rows, notch = Shape(), [], np.random.default_rng(6)
    cut = ((0, 0.1, 0.1), (6, 3.6, 1.0), (14, 6.0, 1.5), (26, 7.0, 1.8), (27, 5.9, 1.8), (29, 7.0, 1.8), (42, 6.0, 1.9), (54, 5.4, 2.0), (60, 6.6, 2.1), (63, 8.2, 2.1))
    for y, w, t in cut:
        rows.append([(x * w, y, z * t) for x, z in ((1, 0), (0.62, 0.62), (0.24, 1), (0.2, 0.7), (-0.2, 0.7), (-0.24, 1), (-0.62, 0.62), (-1, 0), (-0.62, -0.62), (-0.24, -1), (-0.2, -0.7), (0.2, -0.7), (0.24, -1), (0.62, -0.62))])
    shades = (STEEL, STEEL2, GOLD3, INDIGO, GOLD3, STEEL2, STEEL)
    loft(s, rows, lambda i, k: mix(shades[k % 7], IVORY if k % 7 in (0, 6) else ROCK2, 0.25 + notch.uniform(-0.12, 0.12)))
    for d in (-1, 1):  # guard: two swept wings of gold, each of three knives
        for k, (reach, rise, w) in enumerate(((25, 15, 3.4), (20, 5, 2.7), (14, -5, 2.0))):
            blade(s, curve([(d * 3, 65.5 - k * 1.8, 0), (d * reach * 0.55, 65 - k * 3 - 1.5, 0), (d * reach, 65 - k * 3 + rise, 0)], 8), taper(w * d, 0.12 * d, 8), 3.6 - k * 0.8, (0, 0, 1), GOLD, GOLD2)
    block(s, (0, 66, 0), (10.5, 6.5, 6.4), GOLD2, None, 1.6)
    s.hull([(x, 66 + y, z) for x, y, z in ((3.6, 0, 3.4), (-3.6, 0, 3.4), (0, 4.4, 3.4), (0, -4.4, 3.4), (3.6, 0, -3.4), (-3.6, 0, -3.4), (0, 4.4, -3.4), (0, -4.4, -3.4))], GOLD3)
    drum_(s, (0, 69, 0), [(1.9 + 0.35 * (k % 2), k * 1.5) for k in range(11)], 10, lambda i, k: INDIGO if i % 2 else DEEP)
    for y in (69.6, 76.4, 83.4):
        hoop(s, (0, y, 0), (0, 1, 0), 1.9, 0.9, 1.3, GOLD, 10)
    for a in range(0, 360, 90):  # claws round the pommel stone
        blade(s, curve([rim(a, 1.6, 84), rim(a, 4.6, 87.5), rim(a, 3.8, 92), rim(a, 1.4, 95.5)], 7), taper(1.0, 0.1, 7), 0.9, rim(a + 90, 1), GOLD, GOLD2)
    return s


def sword_lights():
    s = Shape()
    for z in (-1, 1):
        for k in range(8):  # runes down the groove
            y, h = 13 + k * 5.7, 1.7 - 0.5 * (k % 2)
            s.hull([(x, y + q, z * w) for x, q in ((0, h), (0.95, 0.1), (0, -h), (-0.95, -0.1)) for w in (1.0, 1.52)], VIOLET)
        s.hull([(x, 66 + y, z * w) for x, y in ((2.2, 0), (-2.2, 0), (0, 3), (0, -3)) for w in (3.0, 4.2)], VIOLET)
    return shard(s, (0, 85.4, 0), (0, 96, 0), 2.5, (VIOLET, VIOLET2), 6, 0.45)


def halo(r=27.0, points=16):
    """Knife-toothed ring behind the sword's guard. Turns about Z."""
    s = Shape()
    hoop(s, (0, 0, 0), (0, 0, 1), r - 1.4, 2.4, 2.2, GOLD2, 40)
    hoop(s, (0, 0, 0), (0, 0, 1), r - 2.0, 0.9, 3.0, GOLD, 40)
    for k in range(points):
        a, long = 2 * math.pi * k / points, 11 if k % 4 == 0 else 6 if k % 2 == 0 else 3.6
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        blade(s, curve([d * (r + 0.4) - e * 0.4, d * (r + long * 0.55) + e * 0.4, d * (r + long) + e * long * 0.3], 5), taper(1.6 if long > 4 else 1.1, 0.06, 5), 1.4, (0, 0, 1), GOLD if k % 2 else IVORY, GOLD2 if k % 2 else IVORY2)
        if k % 4 == 2:
            s.hull([d * (r - 0.2) + d * x + e * y + (0, 0, z) for x, y, z in ((1.6, 0, 0), (-1.6, 0, 0), (0, 1.3, 0), (0, -1.3, 0), (0, 0, 2.1), (0, 0, -2.1))], VIOLET2)
    return s


def wound():
    """Where the point hangs: broken paving round a pit, crystals thrown up out of it."""
    s, rng = Shape(), np.random.default_rng(5)
    for k in range(13):
        a = 360 / 13 * k + rng.uniform(-6, 6)
        r, w = 9.6 + rng.uniform(-1, 1.5), rng.uniform(3.6, 5.6)
        block(s, rim(a, r, 0.8), (w, rng.uniform(1.6, 2.6), 6.4), mix((IVORY, IVORY2)[k % 2], SHADE, rng.uniform(0, 0.5)), rot(a, rng.uniform(-34, -14), rng.uniform(-10, 10)), 0.4)
    s.cylinder((0, -2, 0), 8.4, 2.9, DEEP, 12, 7.2)
    for k in range(11):
        a, r, h = k * 137.5, 2.4 + (k % 4) * 1.6, rng.uniform(3.6, 8.5)
        shard(s, rim(a, r, -1), rim(a + 14, r + h * 0.62, h), rng.uniform(0.7, 1.3), (VIOLET2, DEEP) if k % 3 else (CRYSTAL, CRYSTAL2), 5)
    return s


def post():
    """Ground post for the golden chains. The chain leaves along +Z at 6 studs."""
    s = Shape()
    drum_(s, (0, 0, 0), ((4.4, -5), (4.2, 0.8), (3.4, 1.4), (3.0, 1.6), (2.5, 6.4), (3.2, 7.2), (3.2, 8.2), (2.2, 8.4), (0.1, 13.6)), 8, lambda i, k: GOLD if i in (5, 6) else GOLD2 if i > 6 and k % 2 else mix(IVORY, SHADE, 0.4 * (k % 2)))
    hoop(s, (0, 5.4, 2.6), (1, 0, 0), 1.5, 0.7, 0.9, GOLD2, 10)
    for k, a in enumerate((35, 140, 250)):
        boulder(s, rim(a, 5.2), (3.2, 2.4, 3), IVORY2, MINT if k else IVORY, SHADE, 10, 20 + k)
    return s


def mask():
    """Colossal fallen face, tilted into the court: brow, blade of a nose, gold-cut eyes. Cover to climb on."""
    s, half = Shape(), Shape()
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((5.6, 11, -2), (7, 6, -2.6), (6, -3, -2.6), (3, -7, -2), (5, 9, 1.6), (6, 4, 1.6), (3.4, -5, 2))], IVORY2)
    s.hull([(x * w, y, z) for x in (-1, 1) for w, y, z in ((0.9, 9, 3.0), (1.1, 5, 3.6), (1.6, -0.4, 5.6), (1.3, -1.2, 4.2), (1.6, 6, 1.2), (1.4, -1, 1))], IVORY3)
    half.hull([(0.8, 6.6, 3.7), (6.2, 8.4, 2.0), (6.6, 6.8, 1.6), (1.2, 5.2, 3.9), (3.6, 9.4, 2.2), (4, 6, 1)], IVORY3)
    half.hull([(1.4, 4.9, 2.9), (6.0, 5.7, 1.8), (5.4, 4.2, 2.0), (1.8, 3.8, 3.0), (3, 4.6, 0.6)], INDIGO)
    half.hull([(1.7, 3.8, 3.15), (5.6, 4.3, 2.1), (5.2, 3.6, 2.2), (2.0, 3.1, 3.2), (3, 3.6, 0.8)], GOLD)
    half.hull([(1.7, 2.8, 2.8), (6.4, 3.6, 1.4), (5.4, -2.4, 1.8), (2.4, -4, 3.2), (3.4, 0.4, 3.7), (4, 0, 0)], IVORY)
    half.hull([(0, -2.8, 4.2), (2.4, -2.4, 3.2), (2.6, -3.4, 3.2), (0, -3.6, 4.3), (0, -3, 2), (2, -3, 1.8)], INDIGO)
    half.hull([(0, -3.9, 4.2), (2.6, -3.6, 3.2), (1.8, -6.6, 3.0), (0, -7.4, 3.6), (0, -5, 1)], IVORY)
    for k in range(3):  # crown of rays, one side snapped short
        blade(half, [(1.4 + k * 2.2, 9.6 - k * 0.7, 0), (2.2 + k * 3.0, 14 - k * 1.3, -0.4), (2.8 + k * 3.7, 18 - k * 2.4, -0.4)], (0.95, 0.7, 0.05), 0.9, (0, 0, 1), GOLD, GOLD2)
    both(s, half)
    s.hull([(-1.2, 11.4, 1.9), (0.2, 10.8, 2.2), (-3.4, 3.8, 4.4), (-4.0, 4.6, 3.6), (-2.0, 8, 4.1)], SHADE)  # crack
    t = pose(Shape(), s, (0, 3.2, 0), rot(0, -38, 13))
    for k, (x, z, w) in enumerate(((-7, 2, 3.4), (6.6, 3.4, 2.8), (2, 6, 2.2), (-5, -5.6, 3))):
        boulder(t, (x, 0, z), (w * 1.2, w, w), IVORY2, IVORY3, SHADE, 11, 40 + k)
    return t


def column():
    """Broken column: a stump to stand behind, two drums rolled off it."""
    s = Shape()

    def tone(i, k):
        return GOLD if i in (2, 3) else mix(IVORY if k % 2 else SHADE, IVORY2, 0.4)
    drum_(s, (0, 0, 0), ((4.2, -3), (4.2, 1.0), (3.7, 1.5), (3.7, 2.3), (3.1, 2.5), (3.0, 7.6)), 18, tone, None, 0.08)
    s.hull([rim(a, 2.7, y) for a, y in ((0, 7.4), (60, 7.4), (120, 7.4), (180, 7.4), (240, 7.4), (300, 7.4), (20, 11), (80, 9.6), (330, 10))], IVORY)
    for at, m, h in (((7.4, 2.6, 1.6), rot(24, 90), 5.4), ((9.8, 2.5, -6), rot(-52, 90, 0), 3.8)):
        drum_(s, np.array(at) - m @ np.array((0, h / 2, 0)), ((2.6, 0), (3.0, 0.3), (3.0, h - 0.3), (2.6, h)), 18, lambda i, k: IVORY if i != 1 else mix(IVORY2 if k % 2 else SHADE, IVORY, 0.35), m, 0.08)
    for k, (x, z, w) in enumerate(((-4.6, 2, 2.6), (3.6, 4.6, 2.2), (4, -4.2, 2.4))):
        boulder(s, (x, 0, z), (w * 1.2, w * 0.9, w), IVORY2, MINT if k == 1 else IVORY3, SHADE, 10, 50 + k)
    return s


def outcrop():
    """Leaning crystals in broken paving."""
    s, rng = Shape(), np.random.default_rng(8)
    for k, (x, z, h, dx, dz, r) in enumerate(((0, 0, 13, 3.4, 0.8, 2.6), (-3.2, 1, 9, -3.4, 1.4, 1.9), (2.4, -2.6, 8, 3.6, -3, 1.7), (1.2, 3.2, 6.6, 1.2, 3.6, 1.5), (-2.4, -3, 6, -3.4, -2.8, 1.4), (4.6, 1.2, 4.6, 3, 1.2, 1.1))):
        shard(s, (x, -2.5, z), (x + dx, h, z + dz), r, (CRYSTAL, CRYSTAL2) if k % 2 else (VIOLET2, DEEP), 6, 0.55)
    for k in range(8):
        a = 45 * k + rng.uniform(-8, 8)
        block(s, rim(a, 6.0, 0.4), (3.8, 1.3, 3.0), mix(IVORY2, SHADE, rng.uniform(0, 0.6)), rot(a, rng.uniform(-26, -10), rng.uniform(-8, 8)), 0.3)
    return s


def rune_trap():
    """Marked slab the crystals burst from."""
    s = Shape()
    drum_(s, (0, 0, 0), ((5.2, -2), (5.2, 0.3), (4.8, 0.55), (4.2, 0.55), (4.0, 0.3), (0.4, 0.3)), 14, lambda i, k: GOLD2 if i < 3 else DEEP)
    for k in range(7):
        a = 360 / 7 * k
        s.hull([p + (0, y, 0) for p in (rim(a, 3.8), rim(a + 13, 2.6), rim(a, 1.2), rim(a - 13, 2.6)) for y in (0.2, 0.5)], VIOLET2 if k % 2 else GOLD)
    return s


def burst():
    """Crystals driven up out of the slab. As modelled they are out; sunk 10 studs they are gone."""
    s, rng = Shape(), np.random.default_rng(3)
    for k in range(9):
        a, r = k * 45, 0 if k == 8 else 2.5
        h = 10.5 if k == 8 else rng.uniform(5, 8)
        shard(s, rim(a, r, -2), rim(a + 10, r + (0 if k == 8 else 2.4), h), 1.3 if k == 8 else 0.9, (VIOLET, VIOLET2), 5, 0.5)
    return s


def gong_stand():
    """Two horns that cross over the gong. The disc hangs at (0, 11.4, 0)."""
    s = Shape()
    for d in (-1, 1):
        pose(s, horn(curve([(d * 6.4, -4, 0), (d * 7.2, 4, 0), (d * 4.6, 10.4, 0), (-d * 1.6, 14.6, d * 0.5)], 11), taper(1.35, 0.25, 11, 1.3), (3, 7), 8))
        drum_(s, (d * 6.6, 0, 0), ((2.6, -3), (2.5, 0.9), (1.9, 1.3), (1.7, 2.6)), 8, lambda i, k: GOLD2 if i == 1 else IVORY2 if k % 2 else IVORY)
    s.beam((-4.6, 11.9, 0), (4.6, 11.9, 0), 0.7, GOLD2, 6)
    return s


def gong():
    s = Shape()
    for x in (-2.2, 2.2):
        chain(s, (x, 0.3, 0), (x, -2.0, 0), 0.7, GOLD2, worn=GOLD)
    m = rot(0, 90)
    drum_(s, (0, -5.4, -0.45), ((3.9, 0), (4.1, 0.2), (4.1, 0.6), (3.5, 0.9), (2.0, 0.75), (1.5, 1.3), (0.7, 1.5)), 18, lambda i, k: (GOLD2, GOLD2, GOLD, GOLD2, GOLD, VIOLET2)[min(i, 5)] if k % 6 else GOLD3, m)
    return s


def prize_stand():
    """Ivory pedestal in four gold leaves."""
    s = Shape()
    drum_(s, (0, 0, 0), ((5.6, -3), (5.6, 0.8), (4.6, 1.2), (4.4, 1.2), (3.0, 1.9), (2.4, 3.2), (3.4, 4.2), (3.4, 4.8)), 12, lambda i, k: GOLD if i in (5, 6) else mix(IVORY, SHADE, 0.35 * (k % 2)))
    for a in range(45, 360, 90):
        blade(s, curve([rim(a, 4.8, 0.6), rim(a, 5.4, 4), rim(a, 4.4, 7.4), rim(a, 5.6, 10.8)], 8), taper(1.5, 0.08, 8), 0.8, rim(a + 90, 1), GOLD, GOLD2)
    return s


def common(kit):
    kit.mesh("ESA_STAND_IN_PRIZE", Shape().box((0, 1.1, 0), (2.6, 2.2, 2.0), 0x8F8A74).box((0, 2.5, 0), (2.6, 0.6, 2.0), 0x7B7662).box((0, 1.9, 1.05), (0.7, 0.8, 0.3), 0xA08A52))
    kit.mesh("ESA_PRIZE_STAND", prize_stand(), seat="free")
    kit.show("ESA_PRIZE_STAND", "PRIZE", (0, 4.85, 0), (3, 4, 3), "ESA_STAND_IN_PRIZE", kind="prize")
    kit.mesh("ESA_LANTERN", lantern(), solid=False, anim="Sway")
    kit.mesh("ESA_LANTERN_GLOW", shard(Shape(), (0, -6.0, 0), (0, -2.9, 0), 0.9, (VIOLET, 0xA678F0), 6, 0.5), solid=False, anim="Pulse", effect="Lamp")
    kit.mesh("ESA_PYLON", pylon(), seat="free")
    for part in ("LANTERN", "LANTERN_GLOW"):
        kit.fit("ESA_PYLON", "ESA_" + part, (5.0, 26.4, 0))
    kit.show("ESA_PYLON", "WAY_IN", (8, 0, 0), (14, 12, 4), kind="trigger")
    kit.mesh("ESA_GONG_STAND", gong_stand())
    kit.mesh("ESA_GONG", gong(), anim="Sway")
    kit.fit("ESA_GONG_STAND", "ESA_GONG", (0, 11.4, 0))
    kit.show("ESA_GONG_STAND", "START", (0, 1, 3), (9, 9, 4), kind="trigger")


def ring(kit, put, level):
    kit.mesh("ESA_COURT", court())
    for k, a in enumerate((0, 60, 120, 180, 240, 300)):
        kit.show("ESA_COURT", f"SPAWN_{k + 1}", tuple(rim(a, 15, 0.6)), (4, 6, 4), yaw=a + 180, kind="spawn")
    kit.mesh("ESA_COURT_WALL", court_wall())
    kit.mesh("ESA_WOUND", wound(), seat="free")
    kit.mesh("ESA_SWORD", sword(), anim="Float")
    kit.mesh("ESA_SWORD_RUNES_GLOW", sword_lights(), solid=False, anim="Float", effect="Glow")
    kit.mesh("ESA_HALO", halo(), solid=False, anim="Roll")
    kit.show("ESA_WOUND", "FALLS", (0, 1, 0), (16, 12, 16), kind="hazard")
    kit.fit("ESA_WOUND", "ESA_SWORD", (0, 7, 0))
    kit.fit("ESA_WOUND", "ESA_SWORD_RUNES_GLOW", (0, 7, 0))
    kit.fit("ESA_WOUND", "ESA_HALO", (0, 74, -5))
    kit.mesh("ESA_CHAIN_POST", post())
    kit.mesh("ESA_FALLEN_MASK", mask(), seat="free")
    kit.mesh("ESA_BROKEN_COLUMN", column(), seat="free")
    kit.mesh("ESA_CRYSTAL_OUTCROP", outcrop(), seat="free")
    kit.mesh("ESA_RUNE_TRAP", rune_trap())
    kit.mesh("ESA_CRYSTAL_BURST", burst())
    kit.fit("ESA_RUNE_TRAP", "ESA_CRYSTAL_BURST")
    kit.show("ESA_RUNE_TRAP", "BURST", (0, 0, 0), (10, 10, 10), kind="hazard")

    put("ESA_COURT", 0, 0)
    for a in (0, 90, 180, 270):
        put("ESA_COURT_WALL", 0, 0, a)
    for a in (45, 135, 225, 315):
        for d in (-1, 1):
            p = rim(a, 47.5) + rim(a + 90, 10 * d)
            put("ESA_PYLON", p[0], p[2], a + (180 if d > 0 else 0))
    put("ESA_WOUND", 0, -59, y=None)
    for x, z, a in ((-24, 6, 60), (12, 26, 200)):
        put("ESA_BROKEN_COLUMN", x, z, a, y=0.4)
    for mesh, x, z, a in (("FALLEN_MASK", 23, -8, -50), ("CRYSTAL_OUTCROP", -13, -21, 20), ("RUNE_TRAP", 7, -6, 0), ("RUNE_TRAP", -8, 14, 90), ("RUNE_TRAP", 28, 14, 40), ("RUNE_TRAP", -26, -14, 10), ("PRIZE_STAND", 0, -31, 0)):
        put("ESA_" + mesh, x, z, a, y=0.4)
    put("ESA_GONG_STAND", 0, 52, 0, y=None)
    hub = np.array((0, 74, -59))
    for k, (x, z, y) in enumerate(((-46, -46, 62), (46, -46, 62), (-30, -86, 72), (30, -86, 72))):  # the chains that hold it back
        a = math.degrees(math.atan2(hub[0] - x, hub[2] - z))
        foot = np.array((x, put("ESA_CHAIN_POST", x, z, a, y=None)[1] - level + 5.4, z)) + rim(a, 3.4)
        kit.mesh(f"ESA_SWORD_CHAIN_{k + 1}", chain(Shape(), (math.copysign(4, x), y + 7, -59), foot, 3.4, GOLD2, 4, GOLD), solid=False, anim="Sway", pivot=(math.copysign(4, x), y + 7, -59), seat="free")
        put(f"ESA_SWORD_CHAIN_{k + 1}", 0, 0)


# ---------------------------------------------------------------- the climb
BREAK, HEAD, TOP = 40, 53, 82  # where the tower snapped, where its floating half begins, and the platform on it


def tower(low, high, r0, r1, jag, seed, m=None):
    """Ten-sided ivory shaft in uneven courses, ribbed, belted in gold. jag breaks its foot (-1) or its head (1)."""
    s, rng, n, m = Shape(), np.random.default_rng(seed), 10, np.eye(3) if m is None else m
    ys, rows = np.linspace(low, high, 9), []
    mid = np.array((0, (low + high) / 2, 0))
    broken = rng.uniform(0, 6.5, n) * np.where(np.arange(n) % 3 == 0, 0.2, 1)
    for i, y in enumerate(ys):
        lift = broken * jag * -1 if (i == 8 and jag > 0) or (i == 0 and jag < 0) else np.zeros(n)
        rows.append([mid + m @ (rim(36 * k, r0 + (r1 - r0) * i / 8, y + lift[k]) - mid) for k in range(n)])
    loft(s, rows, lambda i, k: mix((IVORY, IVORY2)[(i + k) % 2], SHADE, rng.uniform(0, 0.45)))
    for y in ys[1:-1:2]:
        q = r0 + (r1 - r0) * (y - low) / (high - low)
        hoop(s, mid + m @ (np.array((0, y, 0)) - mid), m @ np.array((0, 1, 0)), q * 0.94, 1.2, 1.5, GOLD2, 10)
        hoop(s, mid + m @ (np.array((0, y + 0.9, 0)) - mid), m @ np.array((0, 1, 0)), q * 0.94, 1.7, 0.5, GOLD, 10)
    for k in range(n):  # corner ribs, and stones missing between them
        a, b = (mid + m @ (rim(36 * k, r * 1.03, y) - mid) for r, y in ((r0, low + (7 if jag < 0 else 0)), (r1, high - (7 if jag > 0 else 0))))
        s.beam(a, b, 1.3, IVORY3, 4)
        y = rng.uniform(low + 6, high - 6)
        q = (r0 + (r1 - r0) * (y - low) / (high - low)) * 0.955
        block(s, mid + m @ (rim(36 * k + 18, q, y) - mid), (rng.uniform(2, 3.2), rng.uniform(1.2, 2), 0.8), mix(SHADE, ROCK2, 0.3 * (k % 2)), m @ rot(36 * k + 18), 0.2)
    return s


def tower_foot():
    """Fallen stones, a cracked bell, and turf creeping up the foot of the tower."""
    s, rng = Shape(), np.random.default_rng(14)
    drum_(s, (0, 0, 0), ((14.5, -4), (14.3, 0.7), (13.2, 1.3), (12.4, 1.3), (12.2, 2.6), (11.4, 3.2), (9, 3.4)), 20, lambda i, k: GOLD2 if i == 3 else mix(IVORY2, SHADE, 0.35 * (k % 2)))
    for k in range(15):
        a = 24 * k + rng.uniform(-8, 8)
        block(s, rim(a, rng.uniform(14.5, 18), 0.6), (rng.uniform(2.4, 5), rng.uniform(1.8, 3.2), rng.uniform(2.4, 4)), mix(IVORY, SHADE, rng.uniform(0, 0.6)), rot(rng.uniform(0, 90), rng.uniform(-25, 25), rng.uniform(-20, 20)), 0.4)
    drum_(s, (-16.5, 3.0, 8), ((4.6, -4.4), (4.8, -3.6), (3.6, -1.6), (2.9, 1.6), (2.2, 3.4), (0.5, 4.0)), 14, lambda i, k: GOLD if i in (0, 3) else INDIGO if k == 4 else mix(GOLD2, GOLD3, 0.4 * (k % 2)), rot(40, 66))
    return s


def tower_windows():
    """Lit slits of both halves, as one mesh."""
    s = Shape()
    for y, r in ((12, 9.35), (24, 8.95), (62, 8.2), (72, 8.8)):
        for a in (18, 90, 162, 234, 306):
            m = rot(a)
            s.hull([rim(a, r * 0.96, y) + m @ np.array(p) for x in (-0.8, 0.8) for p in ((x, -2.6, 0), (x, 1.6, 0), (0, 3, 0), (x, -2.6, 0.75), (x, 1.6, 0.75), (0, 3, 0.75))], VIOLET)
    return s


def tower_crown():
    """Platform on the floating half: gold-lipped court with six blades closing over it."""
    s = Shape()
    drum_(s, (0, 0, 0), ((2, -11), (7.6, -7.4), (8.4, -5.0), (11.4, -2.6), (12.4, -2.2), (12.4, -0.6), (11.6, -0.2), (11.2, 0), (6.6, 0.02), (6.2, 0.02)), 18, lambda i, k: GOLD if i in (4, 5) else GOLD2 if i in (2, 8) else mix(IVORY2, SHADE, 0.35 * (k % 2)))
    for a in range(30, 390, 60):
        path = curve([rim(a, 11, -4), rim(a, 14.4, 1), rim(a, 15.4, 8), rim(a, 12.6, 16), rim(a, 5.6, 22)], 10)
        pose(s, horn(path, taper(1.7, 0.16, 10, 1.3), (2, 5), 7))
        blade(s, path[3:], taper(2.8, 0.2, 7), 0.8, rim(a + 90, 1), GOLD, GOLD2, 0.1)
    return s


def slab(seed, wide=11.0, deep=10.0, worn=False):
    """Floating flagstone: gold-edged, broken off underneath. worn is cracked right through, ready to drop."""
    s, rng = Shape(), np.random.default_rng(seed)
    if worn:
        for at, pts in (((0, 0, 0), ((-5, -4.6), (0.4, -4.8), (-0.6, -0.2), (-4.8, 1.0))), ((0.15, -0.2, 0), ((0.8, -4.7), (4.9, -4.2), (4.6, 2.2), (-0.2, 0))), ((0, -0.1, 0.2), ((-4.7, 1.5), (-0.5, 0.3), (4.4, 2.6), (3.8, 4.7), (-3.8, 4.4)))):
            c = np.mean(pts, 0)
            s.hull([np.array(at) + (x, 0, z) for x, z in pts] + [np.array(at) + ((x - c[0]) * 1.03 + c[0], -1.0, (z - c[1]) * 1.03 + c[1]) for x, z in pts] + [np.array(at) + (c[0] + rng.uniform(-1, 1), -rng.uniform(2.6, 4.2), c[1])], mix(SHADE, IVORY2, rng.uniform(0.2, 0.6)))
        return s
    for x in (-1, 0, 1):
        for z in (-1, 1):
            block(s, (x * wide / 3, -0.55 + rng.uniform(-0.05, 0.05), z * deep / 4), (wide / 3 - 0.12, 1.1, deep / 2 - 0.12), mix((IVORY, IVORY2)[(x + z) % 2], SHADE, rng.uniform(0, 0.3)), None, 0.2)
    block(s, (0, -1.35, 0), (wide + 0.7, 0.9, deep + 0.7), GOLD2, None, 0.25)
    for k in range(5):
        a = 72 * k + 20
        p = rim(a, 2.7, -1.6) * (1.1, 1, 0.9)
        s.hull([p + rim(b, rng.uniform(1.8, 2.7)) for b in range(0, 360, 60)] + [p + (rng.uniform(-0.8, 0.8), -rng.uniform(3, 6.4), 0)], (ROCK, ROCK2)[k % 2])
    return s


def disc():
    """Turning gold-rimmed disc to ride, a crystal under it. Turns about Y, top at Y 0."""
    s = Shape()
    drum_(s, (0, 0, 0), ((1.0, -5.0), (3.4, -2.6), (5.6, -1.6), (6.2, -1.4), (6.2, -0.4), (5.9, 0), (4.9, 0), (4.7, -0.12), (2.0, -0.12)), 16, lambda i, k: (ROCK2, INDIGO, GOLD2, GOLD, GOLD, GOLD2, GOLD2, (IVORY, INDIGO)[k % 2])[i])
    for k in range(4):
        s.hull([p + (0, y, 0) for p in (rim(90 * k, 4.5), rim(90 * k + 38, 2.0), rim(90 * k - 38, 2.0)) for y in (-0.6, 0.02)], VIOLET2)
        blade(s, curve([rim(90 * k + 45, 5.8, -0.9), rim(90 * k + 60, 7.6, -0.6), rim(90 * k + 80, 8.4, 0.2)], 5), taper(1.0, 0.06, 5), 0.6, (0, 1, 0), GOLD, GOLD2)
    return shard(s, (0, -4.0, 0), (0, -9.5, 0), 1.3, (CRYSTAL, CRYSTAL2), 6, 0.35)


def scythes(reach, arms=3, thick=1.3):
    """Hub with long curved blades that sweep the steps. Turns about Y."""
    s, k = Shape(), reach / 28
    drum_(s, (0, 0, 0), ((2.4 * k + 0.4, -2.2 * k), (3.6 * k + 0.4, -1.2 * k), (3.6 * k + 0.4, 1.2 * k), (2.4 * k + 0.4, 2.2 * k)), 12, lambda i, j: GOLD if i == 1 else GOLD2)
    for j in range(arms):
        a = 360 / arms * j
        blade(s, curve([rim(a, 2 * k), rim(a + 5, reach * 0.45), rim(a + 16, reach * 0.8), rim(a + 34, reach)], 11), [q * k for q in taper(2.6, 0.1, 11)], thick, (0, 1, 0), STEEL, STEEL2, 0.5, GOLD2)
        hoop(s, rim(a + 1, 6 * k), rim(a + 1, 1), 1.0 * k, 0.9 * k, 1.6 * k, GOLD, 8)
    return s


def pad():
    """Launch pad: gold ring round a violet seal. Its lights are separate."""
    s = Shape()
    drum_(s, (0, 0, 0), ((4.3, -0.8), (4.3, 0.5), (3.8, 0.85), (3.2, 0.85), (3.0, 0.5), (0.4, 0.5)), 14, lambda i, k: DEEP if i == 4 else GOLD if k % 2 else GOLD2)
    for a in range(0, 360, 90):
        blade(s, curve([rim(a, 4.2, 0), rim(a, 5.4, 1.4), rim(a, 5.2, 3.6)], 5), taper(0.9, 0.06, 5), 0.7, rim(a + 90, 1), GOLD, GOLD2)
    return s


def pad_lights():
    s = Shape()
    for a in range(0, 360, 120):
        s.hull([p + (0, y, 0) for p in (rim(a, 2.7), rim(a + 22, 1.4), rim(a, 1.8), rim(a - 22, 1.4)) for y in (0.4, 0.75)], VIOLET)
    return s


def way_up():
    """Kind, compass angle and height of every step; each is one jump from the last."""
    a, y, out = 50.0, 4.6, []
    for kind in ("ISLE", "SLAB", "ISLE", "DISC", "PAD", "ISLE", "CRUMBLE", "SLAB", "DISC", "ISLE", "CRUMBLE", "PAD", "SLAB", "DISC", "ISLE"):
        out.append((kind, a % 360, y))
        a, y = a + 41, y + (9.0 if kind == "PAD" else 4.9)
    return out


def shared(kit):
    """Steps used by the climb and the run."""
    kit.mesh("ESA_ISLE", isle(6.6, 12, 1), seat="free")
    kit.mesh("ESA_SLAB", slab(2), seat="free")
    kit.mesh("ESA_CRUMBLE", slab(3, worn=True), anim="Float", seat="free")
    kit.show("ESA_CRUMBLE", "FALLS", (0, 0, 0), (10, 5, 10), kind="hazard")
    kit.mesh("ESA_DISC", disc(), anim="Spin", seat="free")
    kit.mesh("ESA_PAD_ISLE", isle(6.2, 10, 4, 2, False), seat="free")
    kit.mesh("ESA_PAD", pad())
    kit.mesh("ESA_PAD_GLOW", pad_lights(), solid=False, anim="Pulse", effect="Glow")
    for part in ("PAD", "PAD_GLOW"):
        kit.fit("ESA_PAD_ISLE", "ESA_" + part)
    kit.show("ESA_PAD_ISLE", "LAUNCH", (0, 0.8, 0), (7, 4, 7), kind="launch")


def climb(kit, put):
    kit.mesh("ESA_TOWER_LOW", tower(-5, BREAK, 9.9, 8.4, 1, 3), seat="free")
    kit.mesh("ESA_TOWER_HIGH", tower(HEAD, TOP - 6, 7.6, 9.2, -1, 7, rot(0, 0, 5)), seat="free")
    kit.mesh("ESA_TOWER_FOOT", tower_foot(), seat="free")
    kit.mesh("ESA_TOWER_WINDOWS_GLOW", tower_windows(), solid=False, anim="Pulse", effect="Lamp", seat="free")
    kit.mesh("ESA_TOWER_CROWN", tower_crown(), seat="free")
    kit.fit("ESA_TOWER_CROWN", "ESA_PRIZE_STAND", (0, 0.1, 0))
    kit.mesh("ESA_CROWN_CRYSTAL", shard(Shape(), (0, -5, 0), (0, 7, 0), 3.0, (VIOLET2, DEEP), 6, 0.42), solid=False, anim="Hover", effect="Motes")
    kit.fit("ESA_TOWER_CROWN", "ESA_CROWN_CRYSTAL", (0, 27, 0))
    kit.mesh("ESA_TOWER_CORE_GLOW", shard(Shape(), (0, -8, 0), (0, 8, 0), 2.2, (VIOLET, VIOLET2), 6, 0.5), solid=False, anim="Hover", effect="Glow", seat="free")
    kit.mesh("ESA_GREAT_SCYTHES", scythes(30), anim="Spin", seat="free")
    kit.show("ESA_GREAT_SCYTHES", "SWEEP", (0, 0, 0), (60, 4, 60), kind="hazard")
    ties = Shape()
    for a in (40, 160, 280):
        chain(ties, rim(a, 8.6, BREAK - 9), rim(a + 14, 8.6, HEAD + 10), 1.9, GOLD2, worn=GOLD)
    kit.mesh("ESA_TOWER_CHAINS", ties, solid=False, anim="Sway", pivot=(0, HEAD + 10, 0), seat="free")

    for part in ("LOW", "HIGH", "FOOT", "WINDOWS_GLOW", "CHAINS"):
        put("ESA_TOWER_" + part, 0, 0)
    put("ESA_TOWER_CORE_GLOW", 0, 0, y=(BREAK + HEAD) / 2 - 1)
    put("ESA_TOWER_CROWN", 0, 0, y=TOP)
    put("ESA_GREAT_SCYTHES", 0, 0, y=BREAK + 5.5)
    for kind, a, y in way_up():
        p = rim(a, 24)
        put({"PAD": "ESA_PAD_ISLE"}.get(kind, "ESA_" + kind), p[0], p[2], a, y=y)
    for d in (-1, 1):
        p = rim(50, 43) + rim(140, 10 * d)
        put("ESA_PYLON", p[0], p[2], 50 + (180 if d > 0 else 0), y=None)
    for mesh, x, z, a in (("GONG_STAND", 12, 43, 20), ("BROKEN_COLUMN", -30, 26, 120), ("FALLEN_MASK", -28, -30, 225), ("CRYSTAL_OUTCROP", 33, -30, 0)):
        put("ESA_" + mesh, x, z, a, y=None)


# ---------------------------------------------------------------- the run
def span():
    """Length of floating causeway, 16 by 18: ivory flags on a gold frame, a keel of rock and ribs. Top at Y 0, along Z."""
    s, rng = Shape(), np.random.default_rng(21)
    for x in range(3):
        for z in range(4):
            block(s, (x * 5.1 - 5.1, -0.5 + rng.uniform(-0.05, 0.05), z * 4.5 - 6.75), (4.98, 1.0, 4.38), mix((IVORY, IVORY2)[(x + z) % 2], SHADE, rng.uniform(0, 0.35)), None, 0.2)
    for d in (-1, 1):
        block(s, (d * 8.1, -0.5, 0), (1.3, 1.9, 18.6), GOLD2, None, 0.35)
        block(s, (0, -1.3, d * 8.7), (15.4, 1.1, 1.0), GOLD2, None, 0.25)
        for z in (-6.5, 0, 6.5):
            blade(s, curve([(d * 8.2, -0.4, z), (d * 7.0, -4.6, z), (d * 2.4, -8.4, z), (0, -9.2, z)], 8), taper(1.4, 0.7, 8), 1.0, (0, 0, 1), GOLD, GOLD2)
    s.hull([(x * w, y, z * l) for x in (-1, 1) for z in (-1, 1) for w, y, l in ((7.4, -1.2, 8.4), (5.6, -4.4, 7.4), (1.4, -7.6, 4.4))], ROCK2)
    for k, z in enumerate((-5.6, -1.4, 2.6, 6)):
        s.hull([(rng.uniform(1.6, 3.6) * math.cos(a), -5.6, z + 2.2 * math.sin(a)) for a in np.arange(6)] + [(rng.uniform(-1, 1), -rng.uniform(9.5, 13), z)], (ROCK, ROCK3)[k % 2])
    return s


def stair():
    """Broad worn steps from the ground to the first span. Origin at the middle of the top edge, descending along +Z."""
    s = Shape()
    for k in range(6):
        block(s, (0, -k * 1.45 - 3.4, 1.7 + k * 3.1), (15 + k * 0.5, 7, 3.3), mix(IVORY, SHADE, 0.12 * (k % 3)), rot(0.6 * (-1) ** k), 0.3)
        block(s, (0, -k * 1.45 - 0.5, 3.1 + k * 3.1), (15.2 + k * 0.5, 0.5, 0.7), GOLD2, None, 0.15)
    return s


def horn_arch():
    """Two horns that meet over the way; what hangs from it turns on the pin at (0, 17, 0). Origin at the track's top."""
    s = Shape()
    for d in (-1, 1):
        pose(s, horn(curve([(d * 7.6, -7, 0), (d * 11.2, 0, 0), (d * 12.4, 9, 0), (d * 7.6, 17, 0), (-d * 2.2, 20.6, d * 0.8), (-d * 8, 25, d * 1.4)], 16), taper(1.9, 0.2, 16, 1.3), (4, 8, 11), 9))
        blade(s, curve([(d * 12.6, 5, 0), (d * 15.8, 9, 0), (d * 16.6, 15, 0)], 6), taper(1.7, 0.08, 6), 0.9, (0, 0, 1), GOLD, GOLD2)
    block(s, (0, 18.2, 0), (4.4, 3.6, 3.4), GOLD2, None, 0.9)
    return s


def pendulum():
    """Crescent on a gold rod. Hangs from its origin and swings along X."""
    s = Shape().cylinder((0, 0, -1), 0.9, 2, GOLD, 10, pitch=90)
    s.beam((0, -0.4, 0), (0, -11.4, 0), 0.9, GOLD3, 6)
    for y in (-3, -6.4):
        hoop(s, (0, y, 0), (0, 1, 0), 0.45, 0.45, 0.9, GOLD, 8)
    s.hull([(x, -11 + y, z) for x, y, z in ((2.0, 0, 0), (-2.0, 0, 0), (0, 1.9, 0), (0, -2.8, 0), (0, 0, 1.4), (0, 0, -1.4))], VIOLET2)
    return crescent(s, (0, -8.4, 0), np.eye(3), 6.2, 4.4, 1.5, 205, 16)


def knife_hoop():
    """Upright ring to dash through while its three knives turn. Turns about Z."""
    s = hoop(Shape(), (0, 0, 0), (0, 0, 1), 9.6, 1.6, 2.0, GOLD2, 28)
    hoop(s, (0, 0, 0), (0, 0, 1), 9.4, 0.7, 2.8, GOLD, 28)
    for k in range(12):
        a = math.radians(30 * k)
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        blade(s, curve([d * 10.8, d * 12.6 + e * 0.6, d * 14.2 + e * 2.2], 4), taper(1.2, 0.06, 4), 1.0, (0, 0, 1), IVORY, IVORY2)
        if k % 4 == 0:
            blade(s, curve([d * 9.8, d * 6.4 + e * 1.2, d * 2.4 + e * 4.2], 7), taper(2.0, 0.08, 7), 1.1, (0, 0, 1), STEEL, STEEL2, 0.6, GOLD2)
    return s


EYE = 10.0  # height of the pupil's middle


def lid(u, d):
    """Point on the edge of the eye: u from -1 to 1 across it, d is 1 for the upper lid."""
    return np.array((u * 31, EYE + 2 + (1 - abs(u) ** 1.7) * (19.5 if d > 0 else -14.5) + 3.5 * u * u, 0))


def eye():
    """The great eye that ends the run: horn lids, knife lashes, a fan of indigo plates round the open pupil."""
    s = Shape()
    for d in (-1, 1):
        path = [lid(u, d) for u in np.linspace(-1.05, 1.05, 24)]
        loft(s, around(path, [0.4 + 2.3 * math.sin(math.pi * (k + 0.6) / 24.2) ** 0.7 for k in range(24)], 9), lambda i, k: GOLD if i in (3, 11, 19) else mix((IVORY, IVORY2, IVORY3)[k % 3], SHADE, 0.35 * (i % 2)))
        for u in np.linspace(-0.86, 0.86, 9 if d > 0 else 6):  # lashes
            p, long = lid(u, d), (18 if d > 0 else 9) * (1 - 0.45 * abs(u))
            o = np.array((u * 0.9, d * (1 - 0.35 * abs(u)), 0))
            o /= np.linalg.norm(o)
            side = np.array((math.copysign(1, u) if u else 1, 0, 0))
            blade(s, curve([p, p + o * long * 0.55, p + o * long + side * long * 0.32], 7), [w * math.copysign(1, u or 1) for w in taper(2.4 if d > 0 else 1.7, 0.08, 7)], 1.5, (0, 0, 1), GOLD if d > 0 else IVORY, GOLD2 if d > 0 else IVORY2)
    c = np.array((0, EYE, 0))
    for k in range(28):  # plates between pupil and lids
        a, b = (2 * math.pi * (k + e) / 28 for e in (0.02, 0.98))
        pts = []
        for q in (a, b):
            o = np.array((math.sin(q), math.cos(q), 0))
            far = next((f for f in np.arange(12, 32, 0.5) if not lid(np.clip((c + o * f)[0] / 31, -1, 1), -1)[1] < (c + o * f)[1] < lid(np.clip((c + o * f)[0] / 31, -1, 1), 1)[1]), 32)
            pts += [c + o * f + (0, 0, z) for f, w in ((11.4, 1.5), (far, 0.5)) for z in (-w, w)]
        s.hull(pts, mix((INDIGO, DEEP)[k % 2], VIOLET2, 0.16 * (k % 3)))
    hoop(s, c, (0, 0, 1), 10.4, 1.5, 4.2, GOLD2, 28)
    hoop(s, c, (0, 0, 1), 10.2, 0.8, 5.2, GOLD, 28)
    for d in (-1, 1):  # corner tusks
        pose(s, horn(curve([(d * 30, EYE + 5, 0), (d * 36, EYE + 1, 0), (d * 40, EYE + 5, 0), (d * 41, EYE + 14, 0)], 9), taper(2.0, 0.2, 9, 1.2), (2,), 7))
    return s


def iris():
    """Ring of hooked teeth inside the pupil. Turns about Z round its own middle; the way through stays open."""
    s = Shape()
    for k in range(18):
        a = 2 * math.pi * k / 18
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        s.hull([d * 10.3 + e * x + (0, 0, z) for x in (-1.7, 1.7) for z in (-0.9, 0.9)] + [d * 9.4 + e * x + (0, 0, z) for x in (-1.5, 1.5) for z in (-0.7, 0.7)] + [d * 7.9 + e * 1.4], (VIOLET2, GOLD2)[k % 2])
    return s


def run(kit, put):
    kit.mesh("ESA_SPAN", span(), seat="free")
    kit.mesh("ESA_STAIR", stair(), seat="free")
    kit.show("ESA_STAIR", "GO", (0, 0, 1), (15, 8, 3), kind="trigger")
    kit.mesh("ESA_HORN_ARCH", horn_arch(), seat="free")
    kit.mesh("ESA_PENDULUM", pendulum(), anim="Sway")
    kit.show("ESA_PENDULUM", "HIT", (0, -17, 0), (15, 9, 2), kind="hazard")
    kit.fit("ESA_HORN_ARCH", "ESA_PENDULUM", (0, 17, 0))
    kit.mesh("ESA_ROUND_ISLE", isle(10.5, 15, 7, 4, False), seat="free")
    kit.mesh("ESA_SCYTHES", scythes(10.5, 2, 0.8), anim="Spin")
    kit.show("ESA_SCYTHES", "SWEEP", (0, -0.6, 0), (21, 2, 21), kind="hazard")
    kit.fit("ESA_ROUND_ISLE", "ESA_SCYTHES", (0, 1.7, 0))
    kit.mesh("ESA_KNIFE_HOOP", knife_hoop(), anim="Roll", seat="free")
    kit.show("ESA_KNIFE_HOOP", "KNIVES", (0, -9, 0), (18, 18, 2), kind="hazard")
    kit.mesh("ESA_EYE", eye(), seat="free")
    kit.mesh("ESA_EYE_IRIS", iris(), solid=False, anim="Roll")
    kit.mesh("ESA_EYE_RIM_GLOW", hoop(Shape(), (0, 0, 0), (0, 0, 1), 10.0, 0.35, 0.7, VIOLET, 28), solid=False, anim="Pulse", effect="Glow")
    kit.fit("ESA_EYE", "ESA_EYE_IRIS", (0, EYE, 0))
    for z in (-2.3, 2.3):
        kit.fit("ESA_EYE", "ESA_EYE_RIM_GLOW", (0, EYE, z))
    kit.show("ESA_EYE", "FINISH", (0, 0, 0), (15, 16, 3), kind="trigger")
    kit.mesh("ESA_END_ISLE", isle(15, 22, 9, 5), seat="free")
    kit.fit("ESA_END_ISLE", "ESA_PRIZE_STAND", (0, 0, -5))

    put("ESA_STAIR", 0, 61.5, y=8)
    put("ESA_SPAN", 0, 52, y=8)
    put("ESA_SPAN", 0, 26, 180, y=8)
    put("ESA_HORN_ARCH", 0, 26, y=8)
    put("ESA_CRUMBLE", -3.5, 9, y=9)
    put("ESA_CRUMBLE", 3.5, -3, 120, y=10)
    put("ESA_ROUND_ISLE", 0, -19.5, y=11)
    put("ESA_SLAB", 0, -39, y=12)
    put("ESA_KNIFE_HOOP", 0, -39, y=20.4)
    put("ESA_SPAN", 0, -57.5, y=13)
    for z, a in ((-53, 0), (-62, 180)):
        put("ESA_HORN_ARCH", 0, z, a, y=13)
    put("ESA_PAD_ISLE", 0, -75.5, y=13)
    put("ESA_EYE", 0, -90, y=20)
    put("ESA_END_ISLE", 0, -98, y=20)
    for k, (x, y) in enumerate(((-17, 14), (-27, 7), (-37, 0))):  # the way back down
        put(("ESA_SLAB", "ESA_ISLE", "ESA_SLAB")[k], x, -104 + k * 11, 40, y=y)
    for d in (-1, 1):
        put("ESA_PYLON", 11.5 * d, 84, 180 if d > 0 else 0, y=None)
    for mesh, x, z, a in (("GONG_STAND", 17, 72, 0), ("BROKEN_COLUMN", -24, 40, 60), ("CRYSTAL_OUTCROP", 25, 16, 30), ("CHAIN_POST", -20, 0, 90), ("CRYSTAL_OUTCROP", -22, -34, 140)):
        put("ESA_" + mesh, x, z, a, y=None)


# ---------------------------------------------------------------- set
def main():
    kit = Set("arena_ethereal_scape")
    spots = {a["kind"]: {**a, "level": a["level"] + 0.7} for a in arenas("Ethereal Scape")}  # the land mesh finishes 0.7 over the plot

    def at(kind, turned=0):
        o = spots[kind]

        def put(mesh, x, z, yaw=0, y=0.0, scale=1.0):
            p = turn((x, 0, z), turned)
            return kit.place(mesh, o["x"] + p[0], o["z"] + p[2], yaw + turned, None if y is None else o["level"] + y, scale=scale)
        return put

    def look(name, kind, eye, to):
        o = np.array((spots[kind]["x"], spots[kind]["level"], spots[kind]["z"]))
        kit.view(name, tuple(o + eye), tuple(o + to))
    common(kit)
    ring(kit, at("ring"), spots["ring"]["level"])
    look("ring_far", "ring", (110, 40, 250), (0, 42, 0))
    look("ring_gate", "ring", (38, 7, 64), (-6, 36, -40))
    look("ring_in", "ring", (-4, 6.5, 32), (0, 44, -55))
    look("ring_above", "ring", (75, 90, 95), (0, 20, -14))
    shared(kit)
    climb(kit, at("climb"))
    look("climb_far", "climb", (190, 60, 190), (0, 48, 0))
    look("climb_foot", "climb", (52, 8, 40), (0, 38, 0))
    look("climb_mid", "climb", (-46, 58, 38), (0, 46, 0))
    run(kit, at("run", 90))
    look("run_side", "run", (10, 42, 120), (-20, 14, 0))
    look("run_start", "run", (76, 15, 5), (0, 14, 0))
    look("run_eye", "run", (-52, 24, 26), (-90, 32, 0))
    kit.finish()


if __name__ == "__main__":
    main()
