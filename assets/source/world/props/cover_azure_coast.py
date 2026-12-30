"""Azure Coast's trees, rocks and grass: leaning palms by the water, umbrella pines above, sea-worn limestone in beds. Scatter: cover_tools.py."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Shape, blob, boulder, dapple, mix, patch, shade, solid, spread, tube, tuft  # noqa: E402

BARK, BARK_LOW, PALM, PALM_LOW, PINE, PINE_TOP, PINE_LOW = 0x94795B, 0x72604C, 0x6B9656, 0x456B45, 0x3F7F5C, 0x68A76C, 0x2C5B48
kit = Cover("Azure Coast", "OW_AC")
G, G2 = kit.land.PALETTE[:2]


def shore(low, high):
    """Weight that favours ground between two heights."""
    return lambda x, z, y, slope: 1.0 if low <= y <= high else 0.08


def clump(s, at, size, base, top, under, n=40, seed=0, flat=-0.5, rough=0.17):
    """Lumpy leaf mass: a round hull whose points are pushed in and out, so no two facets line up."""
    first, start, r = len(s.verts), len(s.faces), np.random.default_rng(seed + 3)
    s.hull(spread(n, seed), 0)
    for k in range(first, len(s.verts)):
        p = np.array(s.verts[k]) * (1 + rough * (1 if k % 2 else -1) * r.uniform(0.4, 1.2))
        p[1] = max(p[1], flat + r.uniform(0, 0.12))
        s.verts[k] = tuple(np.array(at) + p * np.array(size) / 2)
    return shade(s, start, base, top, under, seed, 0.5)


def plume(s, at, yaw, length, width, rise, fall, color, under, n=8, seed=0):
    """Palm leaf: a drooping rib with a row of pointed leaflets down each side."""
    r, a, start = np.random.default_rng(seed), math.radians(yaw), len(s.faces)
    out, side = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
    rib = [np.array(at) + out * length * t * (1 - 0.1 * t * t) + (0, rise * math.sin(math.pi * min(1, t * 1.15)) - fall * t * t, 0) for t in np.linspace(0, 1, n + 1)]
    for k, (p, q) in enumerate(zip(rib, rib[1:])):
        t = (k + 0.5) / n
        reach = width * (0.45 + 0.75 * math.sin(math.pi * min(1, t * 1.05 + 0.12))) * r.uniform(0.88, 1.12)
        for e in (-1, 1):
            root = q + (q - p) * 0.7 - (0, 0.12, 0)
            tip = q + out * length * 0.12 + side * e * reach - (0, reach * (0.42 + 0.35 * t), 0)
            solid(s, [p, root, tip, (p + root) / 2 - (0, 0.35, 0) + side * e * 0.1], [(0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)], color)
    solid(s, [rib[-1] + side * 0.35, rib[-1] - side * 0.35, rib[-1] - (0, 0.3, 0) - out * 0.4, rib[-1] + out * length * 0.1 - (0, fall * 0.16, 0)], [(0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)], color)
    return shade(s, start, color, None, under, seed)


def knots(s, at, size, count, big, colors, seed, low=0.0):
    """Small leaf clusters breaking the outline of a larger mass; colors are (side, top) pairs."""
    r, k = np.random.default_rng(seed), 0
    for d in spread(count * 2, seed):
        if d[1] < low or k >= count:
            continue
        w, (side, top) = big * r.uniform(0.7, 1.25), colors[k % len(colors)]
        clump(s, np.array(at) + d * np.array(size) * 0.47, (w, w * 0.62, w * 0.9), side, top, mix(side, 0x2C5B48, 0.4), 13, seed + 3 * k, -0.7, 0.2)
        k += 1
    return s


# Palm: long ringed curve swelling at the foot, feather leaves, a skirt of dead ones, nuts underneath.
palm, head = Shape(), Shape()
curve = lambda t: (14 * t ** 1.45, 40 * t, 1.0 * math.sin(t * 3))  # noqa: E731
rows = [(-0.2, -7, 0)] + [curve(t) for t in np.repeat(np.linspace(0, 1, 12), 2)]
rows = [p if k == 0 else (p[0], p[1] + (0.34 if k % 2 == 0 else -0.0), p[2]) for k, p in enumerate(rows)]
thick = [2.6] + [(1.75 * (1 - t) ** 3 + 1.05 - 0.2 * t) * (1.0 if k % 2 else 0.84) for k, t in enumerate(np.repeat(np.linspace(0, 1, 12), 2))]
tube(palm, rows, thick, BARK, 9, BARK_LOW)
for k in range(5):  # roots
    a = k * 1.26 + 0.3
    tube(palm, [(math.cos(a) * 1.2, 1.4, math.sin(a) * 1.2), (math.cos(a) * 2.8, 0.1, math.sin(a) * 2.8), (math.cos(a) * 4, -1.6, math.sin(a) * 4)], [0.7, 0.5, 0.2], BARK_LOW, 5)
TIP = (14, 39.8, 0.2)
for k in range(15):
    low = k % 3
    plume(head, TIP, 24 * k + 7 * (k % 4), 18 + 1.6 * (k % 4) - 2 * (low == 2), 4.6, 7.4 - 2.8 * low, 5.5 + 5.6 * low, (0x7FA55E, PALM, 0x5F8C52)[low], PALM_LOW, 8, k)
for k in range(4):
    plume(head, (13.9, 39, 0.2), 90 * k + 40, 10, 2.4, 0.6, 12, 0xA98F5E, 0x8A7450, 4, 60 + k)
for k in range(5):
    a = k * 1.3
    blob(head, (14 + math.cos(a) * 1.5, 38 - 0.5 * (k % 2), 0.2 + math.sin(a) * 1.5), (2.0, 2.3, 2.0), (0x7A5638, 0x8C9A4E)[k % 2], None, None, 10, 9 + k)
palm = kit.tree("PALM", palm, head, room=9, foot=1.5, size=(0.65, 1.2), when=shore(6, 230))

# Umbrella pine: tall leaning bole in plated bark, forked limbs, a flat crown in several layers.
pine, crown = Shape(), Shape()
RED, RED_LOW = 0x8A6247, 0x664735
path = [(0, -7, 0), (0, 0.4, 0), (-0.5, 4, 0.1), (-1.4, 11, 0.3), (-1.5, 18, 0.4), (-0.4, 25, 0.2), (0.6, 32, 0), (0.8, 40, 0)]
tube(pine, path, [3.6, 2.7, 1.85, 1.6, 1.45, 1.3, 1.0, 0.5], RED, 9, RED_LOW, 3)
for k in range(5):
    a = k * 1.26 + 0.5
    tube(pine, [(math.cos(a) * 1.3, 2.4, math.sin(a) * 1.3), (math.cos(a) * 3.2, 0.2, math.sin(a) * 3.2), (math.cos(a) * 5, -1.8, math.sin(a) * 5)], [0.9, 0.7, 0.25], RED_LOW, 5)
r = np.random.default_rng(5)
for k in range(26):  # bark plates
    t, a = r.uniform(1.2, 5.4), r.uniform(0, 6.3)
    i = int(t)
    mid = np.array(path[i]) + (np.array(path[i + 1]) - path[i]) * (t - i)
    q = np.interp(t, range(8), [3.6, 2.7, 1.85, 1.6, 1.45, 1.3, 1.0, 0.5]) + 0.02
    c, d, h = math.cos(a), math.sin(a), r.uniform(1.0, 1.9)
    pine.hull([(mid[0] + c * (q + o) - d * w * f, mid[1] + y * f2, mid[2] + d * (q + o) + c * w * f) for o, f in ((-0.35, 1), (0.16, 0.75)) for w in (-0.55, 0.55) for y, f2 in ((-h, 1), (h, 1))], (mix(RED, RED_LOW, 0.5), 0x9B7353, RED)[k % 3])
LIMBS = [((-1.2, 20, 0.4), (-7, 30, -3), (-12.5, 38, -5)), ((-0.6, 24, 0.3), (6, 32, 3.4), (12, 38.5, 6)), ((-0.2, 26, 0.2), (1.5, 33, -7), (3, 40, -11)), ((0, 28, 0.2), (-3, 35, 6.4), (-4.5, 40, 10)), ((-7, 30, -3), (-7.6, 36, -7), (-7, 40.5, -9.5)), ((6, 32, 3.4), (11, 36, -0.4), (14.5, 40.5, -2.4))]
for k, limb in enumerate(LIMBS):
    tube(pine, limb, [0.95, 0.65, 0.25] if k < 4 else [0.6, 0.4, 0.2], RED, 6, RED_LOW, k)
tube(pine, [(-1.3, 14, 0.3), (-4, 16.5, 1.6), (-4.8, 16.2, 2.2)], [0.5, 0.3, 0.12], RED_LOW, 5)  # a snag
for k, (at, size, n) in enumerate([((0, 43, 0), (24, 9, 22), 44), ((12.5, 40.5, 6), (16, 7.5, 14), 34), ((-12.5, 40.2, -4.6), (17, 8, 15), 36), ((3, 42, -11.6), (16, 7.6, 13), 34), ((-5, 42, 10.8), (16, 7.4, 13), 34),
                                   ((14.6, 42.4, -3), (12, 6.4, 11), 28), ((-9, 43.5, 3.4), (13, 7, 12), 28), ((2, 46.6, -1.6), (17, 7, 16), 34), ((8.4, 45, 3), (11, 6, 10), 26), ((-7.6, 45.4, -5), (12, 6, 11), 26)]):
    clump(crown, at, size, PINE, PINE_TOP, PINE_LOW, n, 20 + k, -0.42)
knots(crown, (0, 42.8, 0), (38, 10, 35), 20, 6.4, ((PINE, PINE_TOP), (0x4B8A5F, 0x7DB474)), 4)
pine = kit.tree("UMBRELLA_PINE", pine, crown, room=14, foot=2, size=(0.65, 1.2), when=shore(70, 9999))

# Tamarisk: many thin stems, feathery sprays, pink flower.
tama, crown = Shape(), Shape()
for k, (x, y, z) in enumerate([(6, 12, 1), (-5, 13, 3), (0.5, 14, -5), (2.6, 14.5, 5), (-4.4, 11.5, -3.6)]):
    tube(tama, [(x * 0.12, -5, z * 0.12), (x * 0.2, 1.5, z * 0.2), (x * 0.34, 5, z * 0.5), (x * 0.7, 9, z * 0.7), (x, y, z)], [1.0, 0.85, 0.7, 0.5, 0.25], BARK_LOW if k % 2 else BARK, 6, BARK_LOW, k)
    tube(tama, [(x * 0.5, 7, z * 0.55), (x * 0.9 + z * 0.25, 10, z * 0.6 - x * 0.25), (x * 1.05 + z * 0.4, 12.5, z * 0.8 - x * 0.4)], [0.4, 0.28, 0.1], BARK, 5)
LEAF, LEAF_TOP, LEAF_LOW = 0x7E9F78, 0x96B388, 0x587F62
for k, (at, size, n) in enumerate([((6, 14, 1), (10, 7, 9), 30), ((-5.5, 15, 3), (10, 8, 9), 30), ((0.5, 16.8, -4), (11, 8.4, 9), 32), ((2.8, 16.4, 5), (9, 7, 8), 28), ((-5, 13.2, -4), (8, 6, 7.6), 26), ((0, 18.6, 0.6), (8, 5, 8), 26)]):
    start = len(crown.faces)
    clump(crown, at, size, LEAF, LEAF_TOP, LEAF_LOW, n, 30 + k, -0.6, 0.2)
    dapple(crown, start, 0xB48E95, 0.18, 5 + k)
    knots(crown, at, size, 6, 3.6, ((LEAF, LEAF_TOP), (0xB08492, 0xCB9AA6)), 50 + 20 * k, -0.2)
tama = kit.tree("TAMARISK", tama, crown, room=9, weight=0.5, foot=2, size=(0.7, 1.3))

# Sea grape: low mounds shingled with round leaves.
shrub, r = Shape(), np.random.default_rng(9)
for k, (at, size, n) in enumerate([((0, 1.5, 0), (8, 5.2, 7), 26), ((4, 1.0, 2), (5.6, 3.8, 5), 20), ((-3.2, 0.9, 2.4), (5, 3.4, 4.6), 18)]):
    clump(shrub, at, size, 0x4F9068, 0x74AE76, 0x35664E, n, 41 + k, -0.55)
    for d in spread(26, 70 + k)[::2]:
        if d[1] > 0.05:
            c = np.array(at) + d * np.array(size) * 0.5
            u = np.cross(d, (0.2, 1, 0.1))
            u, v = u / np.linalg.norm(u), np.cross(d, u / np.linalg.norm(u))
            q = r.uniform(0.6, 0.95)
            shrub.hull([c + (u * math.cos(t) + v * math.sin(t)) * q for t in np.arange(6) * math.pi / 3] + [c + d * 0.28 - v * 0.1, c - d * 0.3], (0x7FB87A, 0x5E9F6C, 0x9AAE66)[int(r.integers(3))])
shrub = kit.plant("SEA_GRAPE", shrub, room=4, foot=3)
STRAW = (0xB9B777, 0x9CAB69, 0xC4BC85, 0x8FA263)
marram = tuft(tuft(Shape(), (0, 0, 0), 4.4, 3.6, 24, STRAW, 7, 0.3, fan=0.6), (0.3, 0, -0.2), 3.0, 4.6, 16, STRAW[1:], 8, 0.34, fan=0.9)
for k in range(5):  # seed heads
    a = k * 1.26
    x, z = math.cos(a) * 1.3, math.sin(a) * 1.3
    tube(marram, [(x * 0.4, -0.5, z * 0.4), (x, 4.4, z), (x * 1.5, 5.6, z * 1.5)], [0.08, 0.06, 0.04], 0xB4A66E, 3)
    tube(marram, [(x * 0.95, 4.2, z * 0.95), (x * 1.25, 5.1, z * 1.25), (x * 1.6, 6, z * 1.6)], [0.08, 0.17, 0], 0xC7B27C, 5)
grass = kit.plant("BEACH_GRASS", marram)

# Limestone lies in beds: every rock is a pile of worn slabs with a dark joint between, turf on top, chips and grass at the foot.
STONE, DARK, TURF = kit.stone, kit.dark, 0x93A468
PALE = mix(STONE, 0xD8CFB4, 0.25)


def crag(s, at, size, beds, seed, turf=True, yaw=0.0):
    """One stack of level beds with a shared ragged outline, each bed's edge worn and parted from the next by a dark groove."""
    r, n, start = np.random.default_rng(seed), 11, len(s.faces)
    a = np.arange(n) * 2 * math.pi / n + r.uniform(-0.2, 0.2, n) + math.radians(yaw)
    edge = r.uniform(0.86, 1.1, n) / (np.abs(np.cos(a)) ** 3.4 + np.abs(np.sin(a)) ** 3.4) ** (1 / 3.4)
    tall = r.uniform(0.45, 1.6, beds)
    tall, tip = tall / tall.sum() * size[1], r.choice((-1, 1), 2) * r.uniform(0.04, 0.11, 2)
    rows, tones, y, q = [(-size[1] * 0.35, 1.06, 0)], [], at[1], 1.0
    for k, h in enumerate(tall):
        worn = r.uniform(0.84, 1.08, n) * q
        rows += [(y + 0.02, worn, 0), (y + h * 0.82, worn * r.uniform(0.86, 1.0, n), 0)]
        tones += [DARK, (STONE, PALE, mix(STONE, DARK, 0.45))[(k + seed) % 3]]
        q *= r.uniform(0.76, 0.93)
        if k < beds - 1:
            rows.append((y + h * 0.88, worn * 0.9 * min(1, q + 0.12), 0))
            tones.append(PALE)
        y += h
    rows.append((y + size[1] * 0.02, worn * 0.66, 0))
    tones.append(PALE)
    pts = [(at[0] + math.cos(t) * e * w * size[0] / 2, v + tip[0] * math.cos(t) * size[0] + tip[1] * math.sin(t) * size[2], at[2] + math.sin(t) * e * w * size[2] / 2)
           for v, ws, _ in rows for t, e, w in zip(a, edge, np.broadcast_to(ws, n))]
    m = len(rows)
    faces = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    pts.append((at[0], y + size[1] * 0.05, at[2]))
    faces += [[(m - 1) * n + j, (m - 1) * n + (j + 1) % n, len(pts) - 1] for j in range(n)] + [list(range(n))]
    solid(s, pts, faces, [mix(c, DARK, r.uniform(0, 0.16)) for c in tones for _ in range(n)] + [TURF if turf else PALE] * n + [DARK])
    if turf:
        for f in range(start + (m - 2) * n, start + (m - 1) * n):
            if r.uniform() < 0.6:
                s.colors[f] = mix(TURF, G, 0.2)
    return s


def foot(s, spots, seed):
    """Chips and grass where a rock meets the ground."""
    for k, (x, z, w) in enumerate(spots):
        boulder(s, (x, w * 0.12, z), (w * 1.2, w * 0.9, w), (DARK, STONE, PALE)[k % 3], None, DARK, 10, seed + k, 3, k * 50)
        tuft(s, (x * 1.04 + 0.7, 0, z * 1.04 - 0.6), 1.9, 1.6, 6, (0x8FA865, 0x7C9A5A, 0xAFAF72), seed + 20 + k, 0.36, dig=1.2, fan=0.6)
    return s


big, low, tooth = Shape(), Shape(), Shape()
crag(big, (0, 0, 0), (13.5, 9.4, 10.6), 4, 4)
foot(big, ((6.8, 2.4, 2.4), (-6, -3.6, 1.8), (1.6, 5.8, 1.6), (-5.4, 3.8, 2.0)), 80)
crag(low, (0, 0, 0), (17, 4, 12), 2, 11, True, 20)
crag(low, (-5, 0, 3.4), (8, 2.2, 7), 1, 13, False, -10)
foot(low, ((8.2, -3.4, 2), (3, 6.4, 1.6), (-9, 0, 1.8)), 90)
crag(tooth, (0, 0, 0), (9, 10, 8), 4, 17)
crag(tooth, (7, 0, 2.8), (7.6, 5.6, 6.6), 3, 18, True, 30)
foot(tooth, ((-5.4, 1.6, 2), (3.4, 6, 1.7), (10.8, -1, 1.8)), 100)
rocks = [kit.rock("BOULDER", big, foot=5), kit.rock("SHELF", low, room=9, foot=6), kit.rock("PAIR", tooth, room=8, foot=8, steep=0.6, weight=0.7)]

# Rare: an arch the sea left behind, tall enough to run through, in level beds like the cliffs.
arch, r = Shape(), np.random.default_rng(50)
ring = [(-17.4, -7, 0), (-17, 0, 0), (-16, 5, 0.8), (-14, 10.5, 1), (-11, 15.5, 0.6), (-6.4, 20, 0.2), (-0.6, 22.4, -0.4), (5.4, 21.4, -0.4), (10, 18, 0), (13, 12.6, 0.5), (14.6, 6.6, 0.6), (15.8, 0.6, 0.2), (16.6, -7, 0)]
fine = np.linspace(0, len(ring) - 1, 27)
ring, wide = np.stack([np.interp(fine, range(len(ring)), np.array(ring)[:, k]) for k in range(3)], 1), np.interp(fine, range(13), [8.4, 6.4, 6.0, 5.0, 5.4, 4.7, 5.1, 4.5, 5.3, 5.0, 6.0, 6.2, 8.8])
tube(arch, ring, wide, STONE, 12, DARK, 50)
ledge = r.uniform(-0.13, 0.11, 20)
for k in range(len(arch.verts)):  # every bed stands out or is worn back all the way through
    p, mid = np.array(arch.verts[k]), ring[k // 12]
    bed = ledge[int((p[1] + 10) // 2.7)]
    arch.verts[k] = tuple(mid + (p - mid) * (1 + bed + r.normal() * 0.035) * (1, 1, 1.12))
for k, f in enumerate(arch.faces):
    p = np.array([arch.verts[i] for i in f])
    y, n = p[:, 1].mean(), np.cross(p[1] - p[0], p[2] - p[0])
    if n[1] > 0.55 * np.linalg.norm(n) and y > 20:
        arch.colors[k] = TURF
    elif n[1] > -0.3 * np.linalg.norm(n):
        arch.colors[k] = mix((STONE, PALE, mix(STONE, DARK, 0.6))[int((y + 10) // 2.7) % 3], DARK, r.uniform(0, 0.2))
for at, size, beds, seed in (((-24, 0, 5), (10, 6.5, 9), 3, 51), ((22.5, 0, -6), (8.4, 4.6, 9), 2, 52), ((-10, 0, -9), (6, 2.6, 5), 1, 53)):
    crag(arch, at, size, beds, seed)
for x, y, z, w in ((-7, 24.4, 1.4, 6.4), (3, 26.2, -0.6, 7.4), (9.6, 22.4, 0.6, 5)):  # ledges and grass along the top
    boulder(arch, (x, y, z), (w, 1.8, w * 0.8), TURF, 0x9DAE70, STONE, 14, int(60 + x), 3.4, x * 9)
    tuft(arch, (x, y + 0.6, z), 2.0, 4, 9, (0x8FA865, 0xAFAF72, 0x7C9A5A), int(70 + x), 0.36, fan=0.6)
foot(arch, ((-10.6, 4, 1.8), (9.4, -4.4, 1.6), (18, 7, 2.2)), 110)
arch = kit.rock("SEA_ARCH", arch, room=24, foot=8, size=(0.9, 1.3), steep=0.35)

# Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
BLADE, WORN = (mix(G, 0x4F8248, 0.55), mix(G, 0xB9B66E, 0.5), mix(G, 0x3F7048, 0.35)), (mix(G, 0x57894C, 0.45), mix(G, 0xBFAE74, 0.5))
carpet = [kit.carpet("TURF", patch(3, 12, BLADE, 2.3, WORN[:1], (), (0xC58A9A, 0xD0B862, 0xC58A9A), tufts=16,
                             shrubs=((0x4F8A60, 0x74A870), (0x5E9458, 0x8AB06A), (0x4A7E5A, 0x6C9C68)))),
          kit.carpet("SAND_STONES", patch(8, 12, BLADE, 2.0, WORN[1:], (STONE, DARK, PALE), (), tufts=12, shrubs=((0x5E9458, 0x8AB06A),)), weight=0.8),
          kit.carpet("GRASS", patch(12, 6.5, BLADE, 2.8, (), (), (), tufts=9, shrubs=((0x4F8A60, 0x74A870),)), room=4.5, foot=4, steep=0.45)]


# ---------------------------------------------------------------- clumps the game spreads round each player
def sward(count, reach, height, colors, seed, fan=(0.25, 1.0), width=0.42, dig=0.5):
    """Full soft tuft: upright in the middle, leaning further and shorter toward the rim."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(count):
        t = math.sqrt((k + 0.5) / count)
        a, h = k * 2.4 + r.uniform(-0.4, 0.4), height * (1.08 - 0.5 * t) * r.uniform(0.8, 1.15)
        c, q, lean = math.cos(a), math.sin(a), h * (fan[0] + (fan[1] - fan[0]) * t)
        x, z, w = c * reach * 0.5 * t, q * reach * 0.5 * t, width * r.uniform(0.8, 1.2)
        solid(s, [(x - q * w, -dig, z + c * w), (x + q * w, -dig, z - c * w), (x + c * w * 0.7, -dig, z + q * w * 0.7), (x + c * lean - q * r.uniform(-0.3, 0.3), h, z + q * lean)], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], colors[int(r.integers(len(colors)))])
    return s


GREEN = (mix(G, G2, 0.5), mix(G, 0x5F9A4E, 0.6), mix(G, 0x9DB968, 0.45), mix(G2, 0x4F8A48, 0.4))
kit.blades("TURF", sward(22, 4.0, 1.9, GREEN, 1, (0.3, 1.15), 0.42))
kit.blades("MEADOW", sward(21, 4.8, 3.0, (*GREEN[:3], mix(G, 0xBDB873, 0.6)), 2, (0.22, 0.95), 0.38))
kit.blades("MARRAM", sward(22, 2.7, 3.3, (0xB4B273, 0xA0AC6A, 0xC3BC88, 0x93A364), 3, (0.3, 1.25), 0.3))
thrift = sward(10, 3.6, 1.0, (0x6FA05A, 0x5F9553, 0x82AC64), 4, (0.3, 1.0), 0.6)
for k in range(3):  # sea thrift: pink heads over a green cushion
    a = k * 2.2 + 0.4
    x, z, h = math.cos(a) * 1.05, math.sin(a) * 1.05, 1.5 + 0.3 * (k % 3)
    thrift.hull([(x * 0.6 - 0.09, -0.3, z * 0.6), (x * 0.6 + 0.09, -0.3, z * 0.6), (x * 0.6, -0.3, z * 0.6 + 0.12), (x, h, z)], 0x7E9A5A)
    thrift.hull([(x + math.cos(t) * 0.36, h, z + math.sin(t) * 0.36) for t in np.arange(6) * math.pi / 3] + [(x, h + 0.34, z), (x, h - 0.2, z)], (0xC98D9E, 0xBB7D92)[k % 2])
kit.blades("THRIFT", thrift)
shells, r = Shape(), np.random.default_rng(6)
for x, z, w, a, c in ((-1.5, 0.5, 0.75, 0.6, 0xD2B296), (1.3, -1.1, 0.6, 2.4, 0xC99A86)):  # scallops lying open side down
    fan = [(x + math.cos(a + t) * w, 0.02, z + math.sin(a + t) * w) for t in (-1.2, -0.6, 0, 0.6, 1.2)]
    shells.hull(fan + [(x - math.cos(a) * w * 0.5, 0.05, z - math.sin(a) * w * 0.5), (x + math.cos(a) * w * 0.2, 0.42, z + math.sin(a) * w * 0.2)], c)
shells.hull([(0.5 + math.cos(t) * 0.34, 0.3 + math.sin(t) * 0.34, 1.5) for t in np.arange(5) * 1.257] + [(1.7, 0.12, 1.9), (0.2, 0.25, 1.2)], 0xBFA07E)  # whelk
for k, (x, z, w) in enumerate(((-0.2, -0.5, 0.95), (2.2, 0.5, 0.6), (-2.3, -1.2, 0.7))):
    shells.rock((x, 0.08, z), (w * 1.2, w * 0.7, w), (0xA79C85, 0x8F8674, 0xB7AA8C)[k], k + 2, 8)
shells.beam((-2.6, 0.12, 1.9), (0.4, 0.3, 2.7), 0.3, 0xA08E74, 3).beam((-1.5, 0.15, 2.2), (-1.9, 0.85, 2.9), 0.2, 0x937F65, 3)
kit.blades("SHELLS", shells)

kit.grow([palm, pine, tama], rocks, [shrub, grass], [arch], (580, 240, 220, 6), carpet, (360, 200, 360))
kit.finish()
