"""Ethereal Scape: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

One shape makes the whole biome: puffs(), a pile of round domes that meet in sharp creases. Large puffs under the terraces
give every rim a cloud's outline; small ones standing in a cliff become its fluted columns.
"""
import pathlib
import numpy as np
from land_tools import noise, ramp, rgb

# From the owner's palette in docs/biomes/ETHEREAL_SCAPE.md: AetherMintGrass, a lighter mint, Cloudstone, a darker Cloudstone.
PALETTE = (0x4F9473, 0x5CA180, 0x6B7A8C, 0x5A687B)
BEACH, ROAD = 0xC4B88C, 0xB8A468
DEEP, POOL = 0x448468, 0x86B59C            # grass in the creases between puffs, large pools of cloud-pale mint
SOIL, GOLD, TURF, LILAC = 0xA5964E, 0xAD8C42, 0x67905E, 0x70718A  # rises, their richest stretches, half grown over; hollows in rock
IVORY = 0xB9B595                           # standing stones, weathered

STEP = 28     # height of one cloud terrace
TREAD = 0.2   # share of a terrace's height that its flat top climbs
BENCH, LIP = 56, 0.76  # height of a bench in low cliffs, and where its lip starts
PIPE = 190    # height of the columns in tall cliffs

# Middles of the standing-column rings, X and Z: open, nearly level ground well away from roads, towns and entrance sites.
RINGS = ((-4828, -4028), (-6316, -5180), (-5308, -5036), (-5404, -4364), (-4636, -2924), (-4588, -5324), (-3916, -3596),
         (-2620, -3356), (-2524, -2348), (-4300, -6524), (-3244, -4172))


def columns():
    """X, Z, radius and height of every standing column: a broken ring of about eight round each middle."""
    pick, out = np.random.default_rng(11), []
    for x, z in RINGS:
        turn, big = pick.uniform(0, 6.28), pick.uniform(0.75, 1.15)
        for k in range(10):
            a, far, size, keep = turn + (k + pick.uniform(-0.25, 0.25)) * 0.628, pick.uniform(95, 140), pick.uniform(0, 1), pick.random()
            if keep > 0.2:
                out.append((x + np.cos(a) * far, z + np.sin(a) * far, 16 + size * 9, (50 + size * 55 + pick.uniform(0, 30)) * big))
    return out


COLUMNS = columns()

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((-6500, 850, -2500), (-3700, 100, -4600)),
    "road": ((-4128, 290, -2844), (-3909, 277, -3118)),
    "open": ((-4400, 199, -2750), (-4720, 177, -2980)),
    "cliff": ((-2900, 416, -4000), (-2700, 700, -4900)),
    "above": ((-3600, 2640, -1700), (-3600, 200, -3100)),
}


def puffs(x, z, size, seed, spread=0.45):
    """Domes of mixed heights packed side by side: about 1 on the tallest crowns, 0 or less in the creases. Also gives each
    dome's own random number, 0 to 1."""
    u, v = x / size + seed * 5.7, z / size - seed * 3.3
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    top, own = np.full(np.shape(x), -9.0), np.zeros(np.shape(x))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            n = ((i + a) * 73856093 ^ (j + b) * 19349663 ^ int(seed * 1000) * 83492791) & 0xFFFFFFFF
            n = ((n ^ (n >> 15)) * 2246822519) & 0xFFFFFFFF
            n = ((n ^ (n >> 13)) * 3266489917) & 0xFFFFFFFF
            dx, dz = u - i - a - 0.15 - (n & 1023) / 1023 * 0.7, v - j - b - 0.15 - (n >> 10 & 1023) / 1023 * 0.7
            dome = 1 - spread * (n >> 20 & 1023) / 1023 - (dx * dx + dz * dz) * 1.4
            own = np.where(dome > top, (n >> 7 & 1023) / 1023, own)
            top = np.maximum(top, dome)
    return top, own


def pools(x, z):
    """0 to 1: shallow hollows of lighter ground."""
    return ramp((noise(x, z, 460, 27.3) - 0.27) / 0.08)


def soft(x, z):
    """0 to 1. Where it is 1 the terraces melt into plain slopes, so there is always a way up."""
    return ramp((noise(x, z, 330, 18.4) - 0.06) / 0.2)


def steps(h, band, tread, flat=0.6):
    """Turn a slope into terraces: flat tops climbing `tread` of the height, then a straight rise with a crisp rim."""
    n, f = np.floor(h / band), (h / band) % 1
    return (n + np.where(f < flat, f / flat * tread, tread + (1 - tread) * (f - flat) / (1 - flat))) * band


def bend(x, z):
    """Where a cliff's columns stand: a little off the straight, so they never line up."""
    return x + noise(x, z, 260, 2.2) * 110, z + noise(x, z, 260, 6.6) * 110


def pillars(x, z):
    """Height of the standing stones above the ground, and of the low grass apron round each."""
    up, apron = np.zeros(np.shape(x)), np.zeros(np.shape(x))
    for a, b, wide, tall in COLUMNS:
        off = wide - np.hypot(x - a, z - b)
        up = np.maximum(up, tall * np.clip(off / 6, 0, 1))
        apron = np.maximum(apron, ramp((off + 22) / 22))
    return up, apron


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    x, z = g.x, g.z
    melt = soft(x, z)
    puff = puffs(x, z, 150, 2.6)[0]
    hill = g.base + noise(x, z, 340, 14.2) * 24 + puff * 32 * (1 - melt * 0.6)
    flat = np.clip(1 - 19 * (g.slope + 0.22) / STEP, 0.4, 0.8)
    ground = steps(hill, STEP, TREAD, flat) * (1 - melt) + hill * melt
    stone, apron = pillars(x, z)
    ground = ground + puffs(x, z, 46, 3.9)[0] * 5.5 - pools(x, z) * 4 + np.maximum(stone, apron * 5)
    # Low cliffs and the feet of tall ones: broad benches that follow the slope, on a skirt of earth that eases the corner.
    skirt = g.base + puff * 26 + 14 * ramp((g.slope - 0.35) / 0.6)
    n, f = np.floor(skirt / BENCH), (skirt / BENCH) % 1
    bench = (n + np.interp(f, (0, 0.5, 0.75, 1), (0, 0.14, LIP, 1))) * BENCH  # top, stone rise, then the gold lip as a bevel
    # Tall cliffs: round columns side by side, each with its own ledges.
    column, own = puffs(*bend(x, z), 86, 7.9, 0.5)
    wall = g.base + (column - 0.45) * 34 * np.clip(g.slope, 0.5, 5)
    pipe = steps(wall + own * PIPE, PIPE, 0.05, 0.36) - own * PIPE
    face = bench + (pipe - bench) * ramp((g.slope - 1.5) / 1.1)
    return ground + (face - ground) * g.steep


GROUND = np.load(pathlib.Path(__file__).resolve().parents[2] / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * 0.16
SLOPE = np.hypot(*np.gradient(GROUND, 32))
NEAR = np.max([np.roll(SLOPE, (a, b), (0, 1)) for a in range(-2, 3) for b in range(-2, 3)], 0)  # steepest within about 70 studs


def survey(grid, x, z):
    """A survey grid at any point, so colours can tell a cliff from the ground at its foot."""
    u, v = np.clip((x + 8192) / 32, 0, 511.99), np.clip((z + 8192) / 32, 0, 511.99)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


def paint(f):
    f.rock = f.up < np.where(f.h < 42, 0.5, 0.7)  # low down, sand covers all but real cliffs
    x, z = f.x, f.z
    c = np.where((noise(x, z, 170, 5.5) > 0.1)[:, None], rgb(PALETTE[1]), rgb(PALETTE[0]))
    c[puffs(x, z, 150, 2.6)[0] < 0.36] = rgb(DEEP)
    c[pools(x, z) > 0.5] = rgb(POOL)
    # Each column keeps one tone all the way up; its deepest creases turn lilac.
    column, own = puffs(*bend(x, z), 86, 7.9, 0.5)
    stone = np.array([rgb(PALETTE[3]), rgb(PALETTE[2]), rgb(0x7A8899)])[(own * 2.99).astype(int)]
    stone[column < 0.34] = rgb(LILAC)
    # The gold rim. Terrace rises are long stretches of earth, then turf. Steeper benches are stone with a lip of
    # earth, except round the foot of a tall cliff, where they are its skirt of turf and earth.
    bare, lean = noise(x, z, 240, 6.3), survey(SLOPE, x, z)
    rise, lip = f.up < 0.9 - 0.08 * soft(x, z), (f.h / BENCH) % 1 > LIP + 0.04
    foot = survey(NEAR, x, z) > 1.7
    ledge = (lean > 0.5) & ~foot
    c[rise & (foot | (bare > -0.14))] = rgb(TURF)
    c[rise & (bare > np.where(foot, 0.3, 0.02))] = rgb(SOIL)
    c[rise & ~foot & (bare > 0.32)] = rgb(GOLD)
    cut = (f.up < 0.8) & ledge
    c[cut] = stone[cut]
    c[(f.up < 0.93) & (f.up > 0.66) & ledge & lip & (bare > -0.2)] = rgb(SOIL)
    # Cliffs are stone from top to foot, with a dusting of earth or moss on their ledges.
    wall = lean > 1.15 + noise(x, z, 130, 7.7) * 0.4
    c[wall] = np.where((f.up > 0.62)[:, None], stone * 0.55 + np.where((own > 0.4)[:, None], rgb(SOIL), rgb(DEEP)) * 0.45, stone)[wall]
    c[(f.up < 0.75) & (pillars(x, z)[1] > 0.6)] = rgb(IVORY)
    return c
