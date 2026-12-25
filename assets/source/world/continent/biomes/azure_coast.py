"""Azure Coast: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

White limestone headlands with turf on top, dropping straight to a wave-cut shelf; between them, wide bays with dunes. Inland the
same limestone steps up in low scars with turf between, fading to turf ramps on the gentler ground."""
import numpy as np
from land_tools import crest, noise, ramp, rgb

# Turf, its second tone, limestone, darker bed.
PALETTE = (0x7DB362, 0x6CA558, 0xC8B793, 0xAD9C7C)
BEACH, ROAD = 0xE6CF98, 0xD0B27A
STEEP, SAND, WET, SHELF, TIDE, DUNE, STRAW, HEATH = 0x5C9650, 0xDDC48B, 0xC9B283, 0xCFC6AC, 0x8C8B70, 0xA9B26C, 0xC6BC7C, 0x9ABB66
BAND, SHORE = 54, 11  # height of one inland step; height of the ground at the foot of a sea cliff

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "sea": ((-6060, 24, 4120), (-6480, 42, 4380)),
    "road": ((-4539, 370, 2028), (-4000, 200, 1500)),
    "beach": ((-1960, 11, 5110), (-2400, 34, 5040)),
    "cliff": ((-3950, 45, 6000), (-3950, 62, 5600)),
    "above": ((-4300, 2300, 6900), (-3900, 0, 4300)),
}

# Beaches put where people arrive or look: x, z, radius. The rest of the coast alternates by noise.
BAYS = ((-1950, 3950, 620), (-2250, 5080, 480), (-3650, 1250, 420), (-4560, 4020, 420), (-6420, 3700, 300), (-3000, 5750, 330),
        (-1250, 6500, 330), (-6900, 2500, 330))

# Sinkholes in the high turf: x, z, radius, and the side with the way down in radians (0 is +X, a quarter turn is +Z).
PITS = ((-4060, 5240, 78, 2.4), (-3560, 5560, 56, 4.0), (-1530, 5930, 60, 1.6), (-5950, 2420, 64, 0.6), (-3520, 4560, 60, 5.2),
        (-1960, 3110, 58, 1.2))
# Stacks left standing on the widest beaches: x, z, radius, height.
STACKS = ((-2330, 5060, 30, 74), (-2262, 5096, 20, 46), (-2120, 5085, 24, 58), (-6490, 4200, 28, 66), (-6455, 4262, 19, 42),
          (-1500, 6640, 30, 70), (-1440, 6675, 20, 44), (-3010, 5800, 28, 64), (-1700, 3830, 27, 62), (-6750, 2380, 28, 68))


def headland(x, z):
    """1 where the coast is a cliff, 0 in a bay."""
    m = noise(x, z, 560, 7.7) + 0.24
    for bx, bz, r in BAYS:
        m = m - 1.2 * ramp((r - np.hypot(x - bx, z - bz)) / 160 + 0.5)
    return ramp(m / 0.16)


def cliff_top(x, z):
    return 82 + noise(x, z, 540, 23.1) * 52


def scar(x, z):
    """1 where an inland step is a rock face, 0 where it is a turf ramp."""
    return ramp((noise(x, z, 330, 19.3) + 0.10) / 0.22)


def pavement(x, z):
    """1 on the bare limestone slabs that break the turf, a low step above it."""
    return ramp((noise(x, z, 150, 31.7) - 0.36) / 0.05)


def riser(u, height):
    """0 to height as u goes 0 to 1: a lower face, a ledge, an upper face."""
    return height * np.interp(u, (0, 0.32, 0.66, 1), (0, 0.50, 0.56, 1))


def sea_cliff(u, top):
    """The wave-cut foot stands out as a low dark step; above it the face, broken by one ledge."""
    return np.interp(u, (0, 0.12, 0.34, 0.5, 0.82, 1), (0, 1.1, 1.4, 5.2, 5.7, 10)) * (top - SHORE) / 10 + SHORE


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    lean = np.clip(g.slope, 0.07, 2.5)
    # Points and coves: every step line wanders sideways, in studs, whatever the slope.
    wander = (crest(g.wx, g.wz, 300, 11.3) - 0.5) * 80 + (crest(g.x, g.z, 105, 4.9) - 0.5) * 30
    swell = noise(g.x, g.z, 360, 27.1) * 52 * ramp((g.base - 70) / 60) * (1 - g.steep)  # dry valleys and knolls
    b = g.base + swell + wander * lean * ramp((g.base - 8) / 26)
    head, rocky = headland(g.x, g.z), scar(g.x, g.z)
    turf = noise(g.x, g.z, 210, 14.2) * 12 + noise(g.x, g.z, 74, 3.3) * 8

    # Sea cliff: shelf, face, then a flat top that the survey catches up with at join.
    foot, top = 25 + noise(g.x, g.z, 500, 2.9) * 10, cliff_top(g.x, g.z)
    wide, join = 40 * lean, top + 46
    end = foot + wide
    cliff = np.where(b < foot, 6 + (b - 6) / (foot - 6) * (SHORE - 6), np.where(
        b < end, sea_cliff((b - foot) / wide, top), top + (b - end) * (join - top) / np.maximum(join - end, 20)))
    # Bay: a wide beach, a broken dune ridge along it, then rising turf.
    bay = np.interp(b, (0, 6, 10, 12, 26, 60, 90), (0, 6, 7.5, 10.5, 15, 50, 90))
    bay = bay + np.exp(-((b - 31) / (3 + 24 * lean)) ** 2) * (6 + 16 * noise(g.x, g.z, 62, 8.8))
    bay = bay + noise(g.x, g.z, 44, 17.7) * 7 * ramp((b - 8) / 6) * ramp((70 - b) / 30)  # hummocks
    low = bay + (cliff - bay) * head

    # Inland: treads and faces.
    rise = np.maximum(b - join, 0)
    n, f = np.floor(rise / BAND), rise % BAND
    share = 0.45 + 0.4 * g.steep
    width = np.minimum(22 * lean, BAND * 0.7)
    tread = BAND - width
    step = n * BAND + np.where(f < tread, f / tread * BAND * (1 - share), BAND * (1 - share) + riser((f - tread) / width, BAND * share))
    sharp = np.maximum(rocky, g.steep)
    high = join + rise + (step - rise) * sharp
    for px, pz, r, way in PITS:
        dx, dz = g.x - px, g.z - pz
        d = np.hypot(dx, dz) / (r * (1 + noise(g.x, g.z, 48, 5.7) * 0.4))
        easy = ramp((np.cos(np.arctan2(dz, dx) - way) - 0.45) / 0.4)  # the side to walk in by
        wall = np.clip((1 - d) / 0.2, 0, 1) * (1 - easy) + np.clip((1.25 - d) / 1.1, 0, 1) * easy
        high, low = high - wall * r * 0.52, low - wall * r * 0.52
    want = np.where(b < join, low, high) + turf * ramp((b - 50) / 40) * (1 - g.steep)
    want = want + pavement(g.x, g.z) * 4 * ramp((b - 80) / 20)
    for px, pz, r, tall in STACKS:
        d = np.hypot(g.x - px, g.z - pz) / (r * (1 + noise(g.x, g.z, 24, 6.3) * 0.7))
        want = np.maximum(want, np.interp(d, (0, 0.5, 1.05), (tall + 4, tall, 9)) * (d < 1.05))
    # build_land.py fades relief in between 6 and 40 studs up; undo that where it would melt the cliffs.
    return g.base + (want - g.base) / np.maximum(ramp((g.base - 6) / 34), 0.07)


def paint(f):
    head = headland(f.x, f.z)
    f.rock = f.up < 0.74
    table = np.array([rgb(c) for c in PALETTE])
    # Two courses of stone in a sea cliff, parted at its ledge; bands inland.
    top = cliff_top(f.x, f.z)
    bed = np.where(f.h < top, f.h < SHORE + (top - SHORE) * 0.5, np.floor((f.h + noise(f.x, f.z, 420, 12.4) * 34) / 21) % 3 == 0)
    c = table[np.where(f.rock, np.where(bed, 3, 2), np.where(noise(f.x, f.z, 260, 5.5) + noise(f.x, f.z, 64, 15.2) * 0.7 > 0.1, 1, 0))]
    c[~f.rock & (noise(f.x, f.z, 240, 24.6) + 0.2 * ramp((f.h - 60) / 200) > 0.36)] = rgb(HEATH)
    slab = (f.up > 0.82) & (f.h > 90) & (pavement(f.x, f.z) > 0.5)
    c[slab] = table[np.where(noise(f.x, f.z, 31, 4.4)[slab] > 0.05, 3, 2)] * 0.94
    c[(f.up >= 0.62) & (f.up < 0.8) & (f.h > 34)] = rgb(STEEP)
    c[f.rock & (f.h < 21)] = rgb(TIDE)
    low = (f.up > 0.74) & (f.h < 58 + noise(f.x, f.z, 60, 3.1) * 16) & (head < 0.5)
    c[low] = rgb(DUNE)
    c[low & (noise(f.x, f.z, 46, 6.1) > 0.12)] = rgb(STRAW)
    # Faces marked as rock keep these colours at beach height.
    shelf = ~f.rock & (f.h < 22) & (head > 0.6) & (noise(f.x, f.z, 60, 9.2) > -0.05)
    sand, wet = ~f.rock & (f.h < 21) & (noise(f.x, f.z, 70, 2.3) > 0.12), f.h < 5.5
    c[sand] = rgb(SAND)
    c[shelf] = rgb(SHELF)
    c[wet] = rgb(WET)
    f.rock = f.rock | shelf | sand | wet
    return c
