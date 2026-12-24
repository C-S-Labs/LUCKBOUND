"""Emberfall's trees and rocks: a countryside on fire. Green survivors on the outer edge, then dry and half-burned trees, then
black trunks and stubble towards the source (docs/biomes/EMBERFALL.md, 5.3 and 5.8). No lava, no basalt, no orange.
Shapes and scatter: cover_tools.py."""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cover_tools import Cover, Shape, blob, boulder, dapple, mix, np, patch, tube  # noqa: E402
from cover_verdant_valley import clump, limb, mass, stalk, stub, way  # noqa: E402

BARK, BARK_LOW, CHAR, CHAR_LOW, ASHEN = 0x6B5340, 0x4A3B30, 0x352F2D, 0x262221, 0x6E6862
GREEN, DRY, SINGED = (0x6F8443, 0x889A50, 0x4F6237), (0xA8904F, 0xBDA45C, 0x7C693C), (0x7A5E3C, 0x927045, 0x53422F)
kit = Cover("Emberfall", "OW_EF")


def burnt(x, z):
    """0 still green, about 0.4 dry, 0.6 and up black: the land's own burn line, so trees and ground tell one story."""
    return min(1, max(0, 0.62 - float(kit.land.burn(np.array([float(x)]), np.array([float(z)]))[0]) * 1.1))


def stage(middle, width):
    """Weight for something that belongs at one stage of the burn."""
    return lambda x, z, y, slope: 0.01 + math.exp(-((burnt(x, z) - middle) / width) ** 2)


def roots(s, turns, reach, thick, color, dark, seed=0, rise=2.6):
    """Root flares: they leave the bole knee high and dive into the ground."""
    for k, a in enumerate(turns):
        limb(s, [way(a) * r * reach + (0, y, 0) for r, y in ((0.2, rise), (0.5, rise * 0.4), (0.8, -0.5), (1.1, -3))], [thick, thick * 1.05, thick * 0.7, thick * 0.35], color, dark, 5, seed + k, 0.05)


def twigs(s, path, count, length, color, seed, thick=0.2, droop=0.5):
    """Bare twigs along the outer half of a bough."""
    r, p = np.random.default_rng(seed), [np.array(q, float) for q in path]
    for k in range(count):
        t = 0.45 + 0.5 * k / max(count - 1, 1)
        i = min(int(t * (len(p) - 1)), len(p) - 2)
        at, run = p[i] + (p[i + 1] - p[i]) * (t * (len(p) - 1) - i), p[i + 1] - p[i]
        out = np.cross(run, (0, 1, 0)) / max(np.linalg.norm(np.cross(run, (0, 1, 0))), 1e-6) * (-1) ** k + run / np.linalg.norm(run) * 0.6
        end = at + out * length * r.uniform(0.7, 1.2) + (0, length * droop * r.uniform(0.6, 1.3), 0)
        tube(s, [at, (at + end) / 2 + (0, -0.12 * length, 0), end], [thick, thick * 0.7, 0], color, 3)


def crusted(s, start, seed):
    """Burnt wood: plates of char, some gone to grey ash."""
    dapple(s, start, ASHEN, 0.45, seed, 0.3)
    return dapple(s, start, 0x453D3A, 0.4, seed + 1, -0.2)


# Field oak: still in leaf, its fire side brown.
oak, crown = Shape(), Shape()
limb(oak, [(0, -7, 0), (0.1, 0, 0), (0.4, 5, 0.1), (0.8, 11, 0.4), (1.1, 18, 0.5), (1.3, 27, 0.6)], [3.3, 2.6, 2.0, 1.8, 1.3, 0.6], BARK, BARK_LOW, 9, 1)
roots(oak, (0.4, 1.7, 3.0, 4.2, 5.4), 5.4, 0.85, BARK, BARK_LOW, 10)
limb(oak, [(0.7, 9.5, 0.4), (-3, 14, 1.8), (-6.5, 18.5, 3), (-9, 23, 4)], [1.1, 0.9, 0.7, 0.35], CHAR, CHAR_LOW, 6, 20, 0.08)
limb(oak, [(0.9, 12, 0.5), (5, 17, -1.8), (8, 21, -3), (11, 25, -4)], [1.1, 0.9, 0.65, 0.35], BARK, BARK_LOW, 6, 21, 0.08)
limb(oak, [(1.0, 15, 0.5), (2.4, 19, 5), (3.6, 23, 9)], [0.85, 0.65, 0.35], BARK, BARK_LOW, 6, 22, 0.08)
limb(oak, [(1.0, 16, 0.5), (0, 21, -4), (-1, 26, -8)], [0.8, 0.6, 0.3], BARK, BARK_LOW, 5, 23, 0.08)
stub(oak, (-1.0, 7.4, 1.0), (-2.0, 1.0, 1.3), 0.55, CHAR)
for k, (at, size, n, c) in enumerate((((2, 32, 0), (22, 17, 21), 15, GREEN), ((11, 28, -4), (17, 12, 16), 10, GREEN), ((4, 26.5, 10), (15, 10.5, 13), 9, DRY),
                                      ((-9, 26, 4), (14, 9.5, 13), 8, SINGED), ((-2, 28, -9), (15, 11, 13), 8, GREEN))):
    mass(crown, at, size, c, n, 10 + k)
oak = kit.tree("FIELD_OAK", oak, crown, room=15, foot=2.5, size=(0.75, 1.2), when=stage(0.0, 0.32))

# Half-burned ash: dry leaf hanging on one side, bare black limbs on the other.
ash, crown, wood = Shape(), Shape(), 0x544539
limb(ash, [(0, -7, 0), (0, 0, 0), (-0.5, 6, 0.2), (-1.2, 14, 0.4), (-0.4, 22, 0.2), (0.6, 30, 0), (1.4, 42, 0.6)], [2.6, 1.9, 1.5, 1.25, 1.0, 0.7, 0.12], wood, CHAR, 8, 2, 0.1)
roots(ash, (0.2, 1.8, 3.3, 4.9), 4.4, 0.7, wood, CHAR, 30, 2.2)
for k, (y, a, d, up) in enumerate(((13, 2.6, 11, 12), (18, 3.8, 10, 11), (24, 3.0, 7, 10), (15, 0.2, 10, 10), (22, 5.6, 8, 9), (19, 1.2, 8, 9))):
    x, z, c = math.cos(a), math.sin(a), CHAR if k < 3 else wood
    path = [(-0.8, y, 0.3), (x * d * 0.4, y + up * 0.22, z * d * 0.4), (x * d * 0.75, y + up * 0.55, z * d * 0.75), (x * d, y + up, z * d)]
    limb(ash, path, [0.8, 0.65, 0.45, 0.1], c, CHAR_LOW, 5, 40 + k, 0.06)
    twigs(ash, path, 5 if k < 3 else 2, 3.4, c, 60 + k)
stub(ash, (-1.0, 10, 0.4), (1.2, 1.0, 1.9), 0.45, CHAR)
for k, (at, size, n, c) in enumerate((((9.5, 27, 2), (13, 10, 12), 9, DRY), ((6, 34, -5), (12, 11, 11), 9, DRY), ((3, 27.5, 8), (10, 8, 9), 7, SINGED), ((2.5, 38.5, 1), (8, 8, 8), 6, DRY))):
    mass(crown, at, size, c, n, 30 + k, (0.38, 0.54))
ash = kit.tree("HALF_BURNED_ASH", ash, crown, room=12, foot=2, size=(0.7, 1.2), when=stage(0.42, 0.3))

# Charred tree: every limb still there, nothing on it.
dead = Shape()
limb(dead, [(0, -7, 0), (0, 0, 0), (-0.7, 6, 0.3), (-1.4, 12, 0.5), (-0.3, 18, 0.2), (0.8, 24, 0), (0.6, 30, 0.4), (0.2, 36, 1)], [2.8, 2.0, 1.6, 1.35, 1.1, 0.85, 0.5, 0.08], CHAR, CHAR_LOW, 8, 3, 0.13)
roots(dead, (0.9, 2.3, 3.9, 5.3), 4.6, 0.75, CHAR, CHAR_LOW, 50, 2.3)
for k, (y, a, d, up) in enumerate(((11, 0.3, 12, 11), (15, 2.5, 11, 12), (19, 4.4, 10, 10), (23, 1.3, 7, 9), (26, 3.4, 5, 7), (17, 5.6, 8, 8))):
    x, z = math.cos(a), math.sin(a)
    path = [(-0.4, y, 0.3), (x * d * 0.35, y + up * 0.16, z * d * 0.35), (x * d * 0.68, y + up * 0.5, z * d * 0.68), (x * d, y + up, z * d)]
    limb(dead, path, [0.9, 0.7, 0.45, 0.08], CHAR, CHAR_LOW, 5, 60 + k, 0.07)
    twigs(dead, path, 6 if k < 3 else 4, 4.2 if k < 3 else 3.0, CHAR, 80 + k, 0.22)
stub(dead, (-1.2, 9, 0.5), (-1.6, 0.8, -1.5), 0.55, CHAR)
crusted(dead, 0, 3)
dead = kit.tree("CHARRED_TREE", dead, room=10, foot=2, size=(0.65, 1.2), when=stage(0.95, 0.42))

# Down wood: a charred log with its stump, lying in its own ash.
log = Shape()
limb(log, [(-9.4, 1.0, 1.1), (-5, 1.35, 0.4), (0, 1.3, 0), (6, 1.1, -0.9), (12, 0.8, -2)], [1.55, 1.75, 1.6, 1.3, 0.8], CHAR, CHAR_LOW, 9, 4, 0.12)
tube(log, [(-9.3, 1.0, 1.1), (-9.6, 1.0, 1.15)], [1.15, 0.95], 0x5B4838, 7)
limb(log, [(2, 1.6, -0.3), (3.6, 3.4, 1.0), (5, 5.0, 2.4)], [0.55, 0.42, 0.08], CHAR, CHAR_LOW, 5, 5, 0.06)
limb(log, [(6, 1.2, -0.9), (7.6, 1.7, -3.2), (9.4, 1.0, -5.4)], [0.5, 0.36, 0.06], CHAR, CHAR_LOW, 5, 6, 0.06)
tube(log, [(-3, 2.2, 0.4), (-3.5, 3.4, 1.1)], [0.42, 0.28], CHAR, 5, CHAR_LOW)
limb(log, [(-13, -3, 2), (-13, 0, 2), (-13, 1.6, 2), (-12.8, 2.9, 2)], [2.7, 2.1, 1.75, 1.6], CHAR, CHAR_LOW, 9, 7, 0.12)
tube(log, [(-12.8, 2.85, 2), (-12.8, 3.02, 2)], [1.25, 1.1], 0x5B4838, 7)
for k in range(5):  # splinters left standing where it broke
    a = 0.4 + k * 0.62
    log.hull([(-12.8 + math.cos(a + d) * q, y, 2 + math.sin(a + d) * q) for d, q, y in ((-0.22, 1.5, 2.6), (0.22, 1.5, 2.6), (0, 1.0, 2.6), (0, 1.3, 3.6 + 0.8 * (k % 3)))], CHAR)
for k, a in enumerate((0.5, 2.0, 3.4, 5.0)):
    limb(log, [way(a) * q + (-13, y, 2) for q, y in ((1.2, 1.2), (2.7, 0.1), (4.2, -1.8))], [0.75, 0.7, 0.3], CHAR, CHAR_LOW, 5, 70 + k, 0.05)
crusted(log, 0, 4)
log = kit.rock("CHARRED_LOG", log, room=9, foot=8, steep=0.4, size=(0.7, 1.2), when=stage(0.85, 0.4))

# Fire-damaged shrub: leaf on one side, black twigs on the other.
shrub = Shape()
mass(shrub, (1.7, 1.9, 0), (5.6, 4.6, 5.4), SINGED, 9, 61, (0.4, 0.56), -0.5)
for k in range(9):
    a, h = 1.5 + k * 0.42, 3.4 + 1.3 * (k % 3)
    path = [(-0.6 + math.cos(a) * 0.4, -0.7, math.sin(a) * 0.4), (-0.6 + math.cos(a) * h * 0.3, h * 0.55, math.sin(a) * h * 0.3), (-0.6 + math.cos(a) * h * 0.6, h, math.sin(a) * h * 0.6)]
    tube(shrub, path, [0.26, 0.18, 0], CHAR, 4, CHAR_LOW)
    twigs(shrub, path, 2, 1.3, CHAR, 90 + k, 0.1)
shrub = kit.plant("SCORCHED_SHRUB", shrub, room=4, foot=2.5, when=stage(0.5, 0.4))
green = clump(Shape(), 22, 1.7, 2.9, 1.5, 0.6, (0x879A50, 0x758B47, 0x7C9049, 0x647A3F), 7, dig=0.6)
for k in range(5):
    stalk(green, way(k * 2.4)[0] * 0.8, way(k * 2.4)[2] * 0.8, (way(k * 2.4)[0] * 1.6, 3.3 + 0.2 * (k % 3), way(k * 2.4)[2] * 1.6), 0xA8A458, 0.07, 0.5)
green = kit.plant("GREEN_GRASS", green, when=stage(0.0, 0.25))
dry = clump(Shape(), 22, 1.6, 3.3, 1.9, 0.5, (0xC2AE6C, 0xB59C5C, 0xAA9252, 0xA08A4E), 8, dig=0.6)
for k in range(6):  # oat heads gone over
    p, q = way(k * 2.4 + 0.5), 4.0 + 0.25 * (k % 3)
    stalk(dry, p[0] * 0.6, p[2] * 0.6, (p[0] * 1.9, q, p[2] * 1.9), 0xB59C5C, 0.07, 0.5)
    dry.hull([p * 1.9 + d for d in ((0, q - 0.75, 0), (0.17, q - 0.2, 0), (-0.09, q - 0.2, 0.15), (-0.09, q - 0.2, -0.15), p * 0.25 + (0, q + 0.25, 0))], 0xC9B679)
dry = kit.plant("DRY_GRASS", dry, weight=1.4, when=stage(0.38, 0.3))
stubble = clump(Shape(), 24, 2.1, 1.4, 0.6, 0.34, (0x4A433E, 0x37312E, 0x3D3633, 0x2B2725), 9, dig=0.5)
for k in range(3):
    boulder(stubble, way(k * 2.1) * 1.5 + (0, 0.05, 0), (0.9, 0.5, 0.7), 0x5C5450, 0x6E6862, None, 9, 20 + k, 2.8)
stubble = kit.plant("BLACK_STUBBLE", stubble, weight=1.6, when=stage(0.9, 0.35))

# Fieldstone, sooted underneath. Its own colours: it belongs to the old farmland, not to the cone.
STONE, SOOT, DUST = 0x77706A, 0x46413F, 0x8B8378


def stones(parts, tufts, blades, seed):
    """Weathered blocks with spalls at their feet and grass rooted against them. parts: (at, size, corners, squareness, yaw)."""
    s = Shape()
    for k, (at, size, n, block, yaw) in enumerate(parts):
        tone = (STONE, 0x716A64, 0x7E766F)[k % 3]
        boulder(s, at, size, tone, mix(tone, DUST, 0.75), SOOT, n, seed + k, block, yaw)
    for k, (x, z) in enumerate(tufts):
        clump(s, 7, 0.6, 1.5 + 0.35 * (k % 3), 0.8, 0.3, blades, seed + 40 + k, (x, 0, z), 1.6)
    return s


big = stones((((0, 2.0, 0), (12, 9, 10), 46, 3.0, 0), ((4.4, 0.9, 3.4), (6.2, 4.4, 5), 26, 3.0, 35), ((-5.0, 0.4, 2.8), (4, 2.8, 3.4), 18, 2.8, 70), ((-3.4, 0.2, -4.6), (3, 1.9, 2.6), 14, 2.8, 10),
              ((6.6, 0.0, 0.2), (1.9, 1.3, 1.6), 10, 2.8, 20), ((-1.2, 0.0, 5.6), (1.7, 1.1, 1.5), 10, 2.8, 50), ((1.0, 5.7, -0.8), (5.6, 1.9, 5.2), 20, 3.2, 14)),
             ((-6.0, 0.8), (1.4, 5.4), (6.0, -2.6), (-4.4, 4.6)), (0xA08A4E, 0x8C7844, 0x7F7A45), 4)
low = stones((((0, 0.9, 0), (13, 5, 9), 40, 3.2, 25), ((8, 0.5, 3), (6, 3.6, 5), 24, 3.0, 60), ((-6.4, 0.3, 3.4), (4.6, 2.4, 3.8), 18, 2.8, 5), ((4.2, 0.1, -5.0), (3.2, 1.7, 2.6), 14, 2.8, 40),
              ((0.8, 2.6, 0.6), (7, 1.5, 5), 20, 3.4, 30), ((-2.0, 0.0, 6.0), (1.8, 1.1, 1.5), 10, 2.8, 0)),
             ((5.0, 1.6), (-6.8, 0.6), (1.6, -5.2)), (0xA08A4E, 0x8C7844, 0x7F7A45), 11)
rocks = [log, kit.rock("FIELDSTONE", big, foot=5, weight=0.5, size=(0.5, 1.2)), kit.rock("LOW_STONES", low, room=8, foot=8, steep=0.5, weight=0.5, size=(0.6, 1.2))]

# Rare: the lone great oak the fire took half of.
old, crown = Shape(), Shape()
limb(old, [(0, -7, 0), (0, 0, 0), (0.4, 6, 0), (1, 13, 0), (1.5, 20, 0.5), (2, 27, 1), (2.7, 38, 1), (3.4, 50, 1)], [6.8, 5.4, 4.2, 3.7, 3.2, 2.7, 1.9, 0.9], 0x4E4238, CHAR, 11, 1, 0.12)
roots(old, (0.2, 1.1, 2.2, 3.1, 4.1, 5.2), 11, 1.7, 0x4E4238, CHAR, 90, 4.6)
for k, (y, x, z, h) in enumerate(((16, -20, 6, 36), (22, -15, -11, 45), (28, -8, 8, 53), (17, 20, -7, 34), (22, 9, 15, 37), (30, 10, -3, 47))):
    c = CHAR if k < 3 else 0x5A4A3C
    path = [(1.6, y, 0.4), (x * 0.3, y + (h - y) * 0.22, z * 0.3), (x * 0.62, y + (h - y) * 0.55, z * 0.62), (x * 0.85, y + (h - y) * 0.8, z * 0.85), (x, h, z)]
    limb(old, path, [2.0, 1.75, 1.25, 0.75, 0.1 if k < 3 else 0.5], c, CHAR_LOW, 7, 100 + k, 0.09)
    if k < 3:
        side = [path[2], (x * 0.8 - z * 0.25, h - 9, z * 0.8 + x * 0.22), (x * 0.95 - z * 0.5, h - 5, z * 0.95 + x * 0.4)]
        limb(old, side, [0.9, 0.6, 0.08], CHAR, CHAR_LOW, 5, 110 + k, 0.07)
        twigs(old, path, 7, 5.5, CHAR, 120 + k, 0.3)
        twigs(old, side, 4, 3.6, CHAR, 130 + k, 0.2)
old.hull([(-3.6 + a, y, 3.0 + b) for a, b, y in ((-0.5, 0.2, 3), (1.6, 1.3, 3), (-0.3, 0.6, 9), (1.3, 1.5, 9.5), (0.4, 0.2, 11), (0.6, -0.8, 6))], CHAR_LOW)  # burnt hollow
stub(old, (3.6, 10, -1.6), (2.6, 1.3, -2.2), 1.0, 0x4E4238)
for k, (at, size, n, c) in enumerate((((20, 38, -8), (26, 16, 23), 14, GREEN), ((9, 42, 14), (23, 15, 20), 12, DRY), ((8, 52, -1), (24, 16, 22), 14, DRY), ((17, 45, 4), (18, 13, 17), 9, GREEN), ((12, 46, -11), (17, 12, 15), 8, SINGED))):
    mass(crown, at, size, c, n, 90 + k, (0.34, 0.5))
old = kit.tree("GREAT_OAK", old, crown, room=26, foot=6, size=(0.9, 1.1), steep=0.35, when=stage(0.4, 0.35))

# Low cover for road edges, wood floors and open ground, one for each stage of the burn.
def ground_cover(seed, blades, height, tufts, **kw):
    """patch() without its spiky tufts, and full soft clumps instead, gathered round a few knots."""
    s, r = patch(seed, 12, blades, height, tufts=0, **kw), np.random.default_rng(seed + 400)
    knots = r.uniform(-6.5, 6.5, (4, 2))
    for k in range(tufts):
        x, z = knots[k % 4] + r.normal(size=2) * 2.6
        clump(s, int(r.integers(9, 13)), r.uniform(1.0, 1.6), height * r.uniform(0.6, 1), height * 0.5, 0.46, blades, seed * 31 + k, (x, 0, z), 1.8)
    return s


carpet = [kit.carpet("MEADOW", ground_cover(3, (0x8A9450, 0x6F8446, 0x5D7340), 2.6, 12, mats=(0x7C8646, 0x67793F), flowers=(0xC9AE58, 0xC9AE58, 0xB9A060),
                                            shrubs=((0x5E7340, 0x7E8E4C), (0x6F8446, 0x8E9A54))), when=stage(0.0, 0.24)),
          kit.carpet("STRAW", ground_cover(5, (0xC0AC6C, 0xB59C5C, 0x9C8450), 2.8, 13, mats=(0x8C7644, 0xA8915A), shrubs=((0x8C7844, 0xA8925A), (0x7F7A45, 0x9C9254))), when=stage(0.38, 0.24)),
          kit.carpet("SINGED", ground_cover(8, (0x9A8250, 0x7A5E3C, 0x4A3A30), 2.0, 11, mats=(0x5C4838, 0x6E543C), stones=(STONE,), shrubs=((0x6A4E38, 0x86663F),)), when=stage(0.6, 0.2)),
          kit.carpet("CHAR", ground_cover(12, (0x4F4742, 0x332E2C, 0x282423), 1.6, 12, mats=(0x4C4441, 0x615853), stones=(SOOT, 0x544E4B), shrubs=((0x3A3331, 0x57504C),)), when=stage(1.0, 0.36))]

# Clumps the game spreads round each player. Colours are a step off the land's own: GREEN, STRAW, SINGED and STUBBLE in biomes/emberfall.py.
land = kit.land
kit.blades("TURF", clump(Shape(), 22, 2.0, 1.9, 1.2, 0.62, (mix(land.GREEN, 0xA8B060, 0.25), land.GREEN, mix(land.GREEN, land.GREEN_LOW, 0.6), land.GREEN_LOW), 1))
kit.blades("DRY", clump(Shape(), 22, 1.8, 2.6, 1.6, 0.52, (mix(land.STRAW, 0xD0BC7C, 0.35), land.STRAW, mix(land.STRAW, land.FADED, 0.5), land.TAN), 2))
s = clump(Shape(), 18, 2.0, 1.5, 1.1, 0.5, (mix(land.SINGED, land.TAN, 0.5), land.SINGED, mix(land.SINGED, land.SCORCH, 0.6)), 3)
for k in range(4):  # stalks the fire only browned
    p = way(k * 2.4)
    stalk(s, p[0] * 0.9, p[2] * 0.9, (p[0] * 1.7, 2.3 + 0.25 * (k % 2), p[2] * 1.7), land.TAN, 0.06)
kit.blades("SINGED", s)
s = clump(Shape(), 17, 2.4, 0.9, 0.5, 0.36, (land.OLD_CHAR, mix(land.CHAR, land.STUBBLE, 0.5), land.STUBBLE), 4)
for k in range(2):  # flakes of ash
    p = way(1 + k * 2.6) * 1.7
    s.hull([p + (math.cos(a) * 0.55, y, math.sin(a) * 0.4) for a in (0, 2.1, 4.2) for y in (-0.2, 0.1)], mix(land.DUST, land.CHAR, 0.55))
kit.blades("STUBBLE", s)

kit.grow([oak, ash, dead], rocks, [shrub, green, dry, stubble], [old], (290, 120, 260, 5), carpet, (460, 140, 430))
kit.finish()
