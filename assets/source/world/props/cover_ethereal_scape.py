"""Ethereal Scape's trees, rocks and grass: gem-cut crowns in deep teal and indigo hung with bellflowers, cloudstone, sky
crystal, soft mint grass. Colours are the palette table in docs/biomes/ETHEREAL_SCAPE.md. Shapes and scatter: cover_tools.py."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Item, Shape, blob, boulder, mix, patch, solid, spread, tube, tuft  # noqa: E402

WOOD, WOOD_LOW, MINT, MINT_TOP, MINT_LOW = 0x5C4527, 0x3F2E1A, 0x4F9473, 0x69AB88, 0x37705A
TEAL = (0x1F5247, 0x2F7060, 0x163A32)      # side, lit top, underside
INDIGO = (0x36426C, 0x4F5D8C, 0x272F56)
SPEAR = (0x245E55, 0x3A7F6F, 0x1B4C43)
GOLD, BELL, BELL2 = 0xB89B45, 0x6A70A8, 0x8088B8
kit = Cover("Ethereal Scape", "OW_ES")


def limb(s, path, radii, sides=8, seed=0):
    """Trunk or branch with bark ridges: raised strips of lighter and darker wood that follow its bends."""
    path = np.array(path, float)
    t = np.linspace(0, len(path) - 1, (len(path) - 1) * 2 + 1)
    fine = np.stack([np.interp(t, range(len(path)), path[:, k]) for k in range(3)], 1)
    fine[1:-1] = fine[1:-1] * 0.5 + (fine[:-2] + fine[2:]) * 0.25
    wide, pick = np.interp(t, range(len(path)), radii), np.random.default_rng(seed)
    start = len(s.faces)
    tube(s, fine, wide * np.where(np.arange(len(t)) % 2, 1.05, 0.96), WOOD, sides, WOOD_LOW, seed)
    for k in range(start, len(s.faces)):
        s.colors[k] = mix(s.colors[k], (WOOD_LOW, 0x7A603A, WOOD)[(k - start) % sides % 3], 0.4)
    if radii[0] > 1:
        for k in range(4):
            a, i = k * 1.7 + seed, int(pick.integers(1, max(2, len(t) - 3)))
            d = np.array((math.cos(a), 0, math.sin(a)))
            tube(s, [fine[j] + d * wide[j] * 0.9 for j in range(i, min(i + 3, len(t)))], [wide[i] * 0.2, wide[i] * 0.26, 0][:len(range(i, min(i + 3, len(t))))], 0x74593A, 4, WOOD_LOW, k)
    return s


def roots(s, r, reach, count, seed):
    pick = np.random.default_rng(seed)
    for k in range(count):
        a, q = 2 * math.pi * (k + pick.uniform(-0.25, 0.25)) / count, reach * pick.uniform(0.75, 1.2)
        c, d = math.cos(a), math.sin(a)
        tube(s, [(c * r * 0.4, r * 1.9, d * r * 0.4), (c * r * 1.1, r * 0.55, d * r * 1.1), (c * q, 0.0, d * q), (c * q * 1.35, -1.6, d * q * 1.35)], [r * 0.42, r * 0.44, r * 0.26, 0], WOOD, 5, WOOD_LOW, k)
    return s


def crown(s, at, size, tones, seed, n=30, flat=-0.45, buds=5, rim=6, over=2):
    """Leaf mass cut like a stone: one large gem, smaller ones pressed into its rim and top, bellflowers hanging under it."""
    at, size, pick = np.array(at, float), np.array(size, float), np.random.default_rng(seed)
    blob(s, at, size, *tones, n, seed, flat)
    for k in range(rim):
        a = 2 * math.pi * (k + pick.uniform(-0.3, 0.3)) / rim
        p = at + size * (math.cos(a) * 0.40, pick.uniform(-0.14, 0.1), math.sin(a) * 0.40)
        q = size * pick.uniform(0.34, 0.5) * (1, 1.15, 1)
        blob(s, p, q, *(mix(c, tones[(j + 1) % 2], 0.18 * (k % 3)) for j, c in enumerate(tones)), 13, seed * 7 + k, -0.6)
    for k in range(over):
        a = pick.uniform(0, 6.3)
        blob(s, at + size * (math.cos(a) * 0.17, 0.36, math.sin(a) * 0.17), size * (0.42, 0.42, 0.42), tones[0], mix(tones[1], MINT_TOP, 0.2), tones[2], 12, seed * 9 + k, -0.7)
    for k in range(buds):
        a, r = 2.4 * k + seed, 0.30 + 0.03 * (k % 4)
        x, y, z = at + size * (math.cos(a) * r, 0.5 * max(flat, -0.8) * 0.9, math.sin(a) * r)
        s.cylinder((x, y - 1.9, z), 0.62, 1.5, (BELL, BELL2)[k % 2], 6, 0.2).beam((x, y - 0.6, z), (x, y + 0.7, z), 0.16, MINT_LOW)
    return s


# Cloud pine: a winding trunk carrying flat gem-cut pads, like weather caught on branches.
tree, pads = Shape(), Shape()
limb(tree, [(0, -7, 0), (0, 1, 0), (3.2, 11, 1), (0.4, 23, -1), (3, 35, 0.4), (2.4, 43, 0)], [2.8, 1.9, 1.5, 1.2, 0.8, 0.4], 9, 1)
limb(tree, [(2.4, 14, 0.6), (-5, 19, 3), (-10, 23, 4)], [0.9, 0.7, 0.4], 6, 2)
limb(tree, [(0.6, 23, -1), (8, 28, -4), (12, 32, -5)], [0.9, 0.7, 0.4], 6, 3)
limb(tree, [(2, 30, 0), (-1, 33.5, 2), (-3.5, 35, 3)], [0.6, 0.5, 0.3], 5, 4)
tube(tree, [(2.9, 9, 1), (5.4, 11, 0.4), (6.6, 10.6, 0)], [0.6, 0.42, 0.34], WOOD, 6, WOOD_LOW)  # a branch the wind took
roots(tree, 1.9, 4.4, 6, 5)
for k, (at, size, n) in enumerate([((-10, 23.4, 4), (20, 7.5, 17), 28), ((12, 32.4, -5), (19, 7.5, 17), 28), ((-3.5, 36, 3), (15, 6, 13), 24), ((2.6, 45.5, 0), (21, 10, 19), 32)]):
    crown(pads, at, size, TEAL, 10 + k, n, -0.45, 4 + k % 2, 6)
cloud = kit.tree("CLOUD_PINE", tree, pads, room=13, foot=2, size=(0.7, 1.25))

# Gem oak: one great cut stone of leaf over a forked trunk, smaller ones under it.
tree, gems = Shape(), Shape()
limb(tree, [(0, -6, 0), (0, 1, 0), (-1.2, 10, 0.6), (0, 24, 0)], [3.0, 2.0, 1.5, 0.9], 9, 6)
limb(tree, [(-1, 10, 0.5), (7, 17, 3), (10, 22, 4)], [1.0, 0.8, 0.4], 6, 7)
limb(tree, [(-1, 12, 0.5), (-8, 18, -3), (-10, 23, -4)], [1.0, 0.8, 0.4], 6, 8)
limb(tree, [(-0.8, 15, 0.4), (-1, 20, 5), (1, 25, 8)], [0.8, 0.6, 0.3], 5, 9)
roots(tree, 2.0, 5.0, 7, 9)
for k, (at, size, n, rim) in enumerate([((0, 34, 0), (23, 21, 22), 38, 9), ((11, 26, 4.5), (15, 12, 14), 24, 5), ((-11, 27, -4.5), (16, 12, 15), 24, 5), ((1, 26.5, 9), (12, 9, 11), 18, 3)]):
    crown(gems, at, size, INDIGO, 21 + k, n, -0.75, 4, rim, 3 if k == 0 else 1)
gem_oak = kit.tree("GEM_OAK", tree, gems, room=14, weight=0.75, foot=2, size=(0.7, 1.25))

# Spear poplar: slim, cut crowns stacked and run together, each turned a little from the last.
tree, leafy = Shape(), Shape()
limb(tree, [(0, -6, 0), (0, 1, 0), (0.6, 14, 0)], [1.9, 1.2, 0.9], 8, 11)
roots(tree, 1.2, 3.0, 5, 12)
for x, z, k in ((3.4, 1, 0), (-3, -1.6, 1), (0.8, -3.4, 2)):
    tube(tree, [(0.4, 8 + k * 1.5, 0), (x * 0.6, 11 + k * 1.5, z * 0.6), (x, 15 + k, z)], [0.42, 0.34, 0.2], WOOD, 5, WOOD_LOW)
for k, (at, size, n, rim) in enumerate([((0, 18, 0), (12.5, 15, 12), 26, 6), ((0.4, 27, 0.2), (11, 15, 10.5), 24, 5), ((0.7, 36, 0.2), (9, 14, 8.5), 22, 4), ((0.9, 45, 0.3), (6, 13, 5.6), 18, 0)]):
    crown(leafy, at, size, SPEAR, 41 + k, n, -0.7, 4 if k == 0 else 0, rim, 0)
spear = kit.tree("SPEAR_POPLAR", tree, leafy, room=7, weight=0.7, foot=1.5, size=(0.7, 1.25))

# Mint cushions, and a stand of bellflowers in long grass.
bush = Shape()
for k, (at, size, n) in enumerate((((0, 1.5, 0), (7.4, 5, 6.6), 26), ((3.4, 0.9, 2), (5, 3.4, 5), 20), ((-3, 0.8, 1.6), (4.4, 3, 4), 16), ((0.6, 0.7, -2.8), (4.6, 2.8, 3.6), 14))):
    blob(bush, at, size, mix(MINT, MINT_LOW, 0.2 * (k % 3)), MINT_TOP, MINT_LOW, n, 61 + k, -0.6)
for k in range(7):
    a = k * 0.9
    x, y, z = math.cos(a) * 2.3, 3.2 + 0.4 * (k % 3), math.sin(a) * 2.1
    bush.cylinder((x, y - 0.4, z), 0.42, 0.75, (BELL, BELL2)[k % 2], 6, 0.12)
bush = kit.plant("MINT_CUSHION", bush, room=4, foot=3)
bloom = tuft(Shape(), (0, 0, 0), 3.2, 4.0, 18, (MINT, MINT_TOP, 0x5CA180, MINT_LOW), 7, 0.36, fan=0.5)
for k, (x, z, h) in enumerate(((0.8, 0.5, 4.0), (-1.0, 0.9, 3.1), (0.1, -1.3, 3.5), (1.7, -0.7, 2.6), (-1.5, -0.8, 2.4))):
    c, d = math.cos(k * 1.3), math.sin(k * 1.3)
    tube(bloom, [(x, -0.6, z), (x + c * 0.2, h * 0.7, z + d * 0.2), (x + c * 0.7, h, z + d * 0.7), (x + c * 1.1, h - 0.25, z + d * 1.1)], [0.12, 0.1, 0.08, 0.06], MINT_LOW, 3)
    bloom.cylinder((x + c * 1.1, h - 1.2, z + d * 1.1), 0.55, 1.0, (BELL, BELL2)[k % 2], 7, 0.16)
bloom = kit.plant("BLOSSOM", bloom, weight=0.45)

# Cloudstone, worn round, gold soil or turf caught on top of some, chips and grass at the foot.
STONE, DARK = kit.stone, kit.dark


def outcrop(blocks, chips, seed, turf=()):
    s, pick = Shape(), np.random.default_rng(seed)
    for k, (at, size, top, n, yaw) in enumerate(blocks):
        boulder(s, at, size, mix(STONE, DARK, 0.2 * (k % 2)), top, DARK, n, seed + k, 2.7, yaw)
    for k in range(chips):
        a, r = k * 2.4 + seed, blocks[0][1][0] * pick.uniform(0.5, 0.72)
        w = pick.uniform(1.4, 2.8)
        boulder(s, (math.cos(a) * r, w * 0.12, math.sin(a) * r * 0.85), (w * 1.3, w, w), (STONE, DARK)[k % 2], None, None, 11, seed * 3 + k, 2.8, k * 40)
    for x, y, z, w in turf:  # cushion of moss
        blob(s, (x, y, z), (w, w * 0.4, w * 0.8), MINT, MINT_TOP, MINT_LOW, 14, int(x * 3 + 50), -0.5)
    for k in range(3):
        a = k * 2.1 + seed
        tuft(s, (math.cos(a) * blocks[0][1][0] * 0.5, 0, math.sin(a) * blocks[0][1][2] * 0.5), 2.2, 1.6, 4, (MINT, MINT_TOP, MINT_LOW), seed + k, 0.4)
    return s


PALE = 0x7F8F9C
big = outcrop([((0, 2.2, 0), (12, 10, 11), PALE, 32, 0), ((4.2, 0.9, 3.4), (6, 5, 5.4), None, 18, 20)], 3, 3, ((-1.4, 6.6, 0.6, 5),))
pair = outcrop([((0, 2.6, 0), (9, 10.5, 9), PALE, 28, 0), ((6.2, 1.4, 2), (8, 6, 7), MINT, 24, 30)], 3, 8, ((0.4, 7.4, 0.2, 4),))
flat = outcrop([((0, 0.9, 0), (15, 5, 10), GOLD, 28, 30), ((-3, 2.9, 0.6), (8, 2.6, 6), GOLD, 20, 10)], 3, 12, ((3.4, 3.0, 1.2, 4),))
rocks = [kit.rock("BOULDER", big, foot=5), kit.rock("PAIR", pair, room=8, foot=8, steep=0.6, weight=0.7), kit.rock("SLAB", flat, room=8, foot=7, steep=0.6, weight=0.7)]

# Rare: a cluster of sky crystal grown through a split cloudstone, gold in the split. The crystal is a mesh by itself.
rock = outcrop([((-5, 2.2, 1), (13, 11, 15), PALE, 30, 0), ((6.5, 1.6, -1), (12, 9, 13), PALE, 28, 15)], 5, 33, ((-6.5, 7.2, 2, 5),))
boulder(rock, (0.6, 1.2, 0), (9, 8.5, 12), GOLD, GOLD, 0x8E6A28, 20, 35, 3)
gem = Shape()
for k, (x, z, r, h, tx, tz) in enumerate([(0.6, 0, 2.5, 21, 0.05, 0.04), (3.4, 2.6, 1.8, 15, 0.26, 0.16), (-2.4, 1.8, 1.8, 14, -0.24, 0.14), (0.8, -3.6, 1.7, 13, 0.08, -0.3), (1.4, 4.4, 1.4, 9.5, 0.1, 0.4),
                                          (3.8, -2.2, 1.1, 9, 0.42, -0.2), (-2.0, -2.4, 1.0, 8.4, -0.36, -0.3), (-1.2, 4.6, 0.8, 6.5, -0.2, 0.5)]):
    at = lambda t: (x + tx * h * t, 1 + (h - 1) * t, z + tz * h * t)  # noqa: B023, E731
    start = len(gem.faces)
    tube(gem, [at(0), at(0.45), at(0.76), at(0.9), at(1)], [r * 0.8, r, r * 0.92, r * 0.5, 0], 0x3A93C2, 7, 0x24688F, k)
    for f in range(start, len(gem.faces)):
        gem.colors[f] = mix(gem.colors[f], (0x24688F, 0x62B4D6, 0x3A93C2)[(f - start) % 7 % 3], 0.45)
gem = Item((kit._part("SKY_CRYSTAL", rock, True), kit._part("SKY_CRYSTAL_GEMS", gem, True, anim="Pulse", effect="Glow", emit=(1, 11, 0))), room=16, foot=9, size=(0.8, 1.2), steep=0.4)

# Low cover for road edges, wood floors and open ground, in tones a little off the land's own.
G, G2 = kit.land.PALETTE[:2]
BLADE, WORN = (mix(G, 0x2F6B55, 0.45), mix(G, 0x86BE9C, 0.35), mix(G, 0x37705A, 0.4), mix(G, G2, 0.7)), (mix(G, 0x37705A, 0.45), mix(G, GOLD, 0.5))
carpet = [kit.carpet("MINT", patch(3, 12, BLADE, 2.4, WORN[:1], (STONE,), (BELL, 0x86BE9C, BELL2, BELL), tufts=17,
                             shrubs=((MINT_LOW, MINT), (0x2B6B5C, 0x4F9473), (MINT, MINT_TOP), (MINT, 0x5CA180)))),
          kit.carpet("GOLD_SOIL", patch(8, 12, BLADE, 1.9, WORN[1:], (STONE, DARK, STONE, DARK), (GOLD,), tufts=13, shrubs=((MINT, MINT_TOP), (MINT_LOW, MINT))), weight=0.7),
          kit.carpet("GRASS", patch(12, 6.5, BLADE, 2.6, (), (), (BELL2,), tufts=10, shrubs=((MINT_LOW, MINT), (MINT, MINT_TOP))), room=4.5, foot=4, steep=0.45)]


# Clumps the game spreads round each player. Up to 90 triangles each.
def bend(s, x, z, a, h, reach, w, color):
    """One soft blade: rises, then leans over to its point. 8 triangles."""
    c, d = math.cos(a), math.sin(a)
    side, out = np.array((-d, 0, c)) * w, np.array((c, 0, d))
    foot, knee = np.array((x, -0.5, z)), np.array((x, h * 0.66, z)) + out * reach * 0.36
    pts = [foot - side, foot + side, foot - out * w * 0.7, knee - side * 0.8 + out * w * 0.3, knee + side * 0.8 + out * w * 0.3, np.array((x, h, z)) + out * reach]
    return solid(s, pts, [(0, 2, 1), (0, 1, 4), (0, 4, 3), (1, 2, 4), (2, 0, 3), (3, 4, 5), (4, 2, 5), (2, 3, 5)], color)


def clump(count, spread_, tall, reach, w, colors, seed, s=None):
    s, pick = s or Shape(), np.random.default_rng(seed)
    for k in range(count):
        a, r = k * 2.4 + pick.uniform(-0.3, 0.3), spread_ * math.sqrt((k + 0.4) / count)
        bend(s, math.cos(a) * r, math.sin(a) * r, a + pick.uniform(-0.8, 0.8), tall * pick.uniform(0.65, 1.1) * (1 - 0.25 * r / spread_), reach * pick.uniform(0.7, 1.2), w, colors[k % len(colors)])
    return s


SOFT = (mix(G, MINT_LOW, 0.3), mix(G, G2, 0.8), mix(G, 0x86BE9C, 0.22), G)
kit.blades("SOFT", clump(11, 1.7, 2.3, 1.5, 0.25, SOFT, 1))
kit.blades("LOW", clump(11, 2.4, 1.3, 1.2, 0.31, (G, mix(G, G2, 0.7), mix(G, MINT_LOW, 0.2)), 2))
tall = clump(7, 1.2, 3.2, 1.7, 0.17, (mix(G, GOLD, 0.25), mix(G, 0x86BE9C, 0.3), mix(G, GOLD, 0.4)), 3)
kit.blades("GOLDEN", tuft(tall, (0, 0, 0), 1.9, 4.2, 8, (mix(G, GOLD, 0.2), G), 5, 0.3, fan=0.55))
bells = clump(6, 1.6, 1.7, 1.3, 0.25, SOFT, 4)
for k, (x, z, h) in enumerate(((0.5, 0.3, 2.7), (-0.8, 0.5, 2.1))):
    tuft(bells, (x, 0, z), h, 0.01, 1, (MINT_LOW,), k, 0.14, fan=0.1)
    bells.cylinder((x + 0.15, h * 0.62, z), 0.42, 0.75, mix((BELL, BELL2)[k], G, 0.2), 5, 0.12)
kit.blades("BELLS", bells)
mat = Shape()
for k, (x, z, w) in enumerate(((0, 0, 2.6), (1.7, 0.9, 1.9), (-1.4, 1.2, 1.7))):
    pts = [(x + p[0] * w / 2, max(p[1], -0.3) * w * 0.34 + 0.1, z + p[2] * w / 2) for p in spread(9, 20 + k)]
    start = len(mat.faces)
    mat.hull(pts, 0)
    for f in range(start, len(mat.faces)):
        mat.colors[f] = mix(mix(G, MINT_LOW, 0.18 + 0.1 * k), G2, 0.35 * (f % 3 == 0))
kit.blades("CUSHION", clump(4, 2.2, 1.3, 1.0, 0.27, SOFT, 6, mat))

kit.grow([cloud, gem_oak, spear], rocks, [bush, bloom], [gem], (600, 230, 200, 6), carpet, (200, 210, 300))
kit.finish()
