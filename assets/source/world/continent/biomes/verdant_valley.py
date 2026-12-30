"""Verdant Valley: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, noise, ramp, rgb, rock

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x8EB356, 0x84AA50, 0xB3A68A, 0x988B72)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xC9A970, 0xEDF4FA
SUNLIT, LUSH, SHADED, HAY, EARTH, PALE = 0xA3C15E, 0x759F4A, 0x6A9446, 0xBDBB66, 0xB3925F, 0xC8BC9E

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((900, 620, 2700), (-900, 180, 300)),
    "road": ((-519, 194, -443), (-560, 200, -700)),
    "open": ((-1500, 203, 650), (-1720, 226, 420)),
    "cliff": ((-2590, 34, 1090), (-2450, 90, 700)),
    "above": ((-600, 1700, 2100), (-700, 200, 900)),
}


def hills(x, z):
    """Broad round hills with a smaller swell on their backs."""
    return noise(x, z, 560, 18.6) * 62 + noise(x, z, 230, 14.2) * 20 + noise(x, z, 90, 3.3) * 4


def scars(x, z):
    """Where limestone breaks through the turf: height of the knoll (0 to 1), and how bare its steps are (0 to 1). Few and
    large, so each one is a place, and bare on some sides only."""
    n = noise(x, z, 330, 51.0) + noise(x, z, 90, 52.0) * 0.15
    return ramp((n - 0.08) / 0.34), ramp((n - 0.20) / 0.08) * ramp((noise(x, z, 170, 53.0) + 0.10) / 0.12)


def track(x, z):
    """Studs from the middle of the nearest footpath. Paths fade in and out."""
    wx, wz = x + noise(x, z, 130, 62.0) * 46, z + noise(x, z, 130, 63.0) * 46

    def line(a, b):
        return noise(a, b, 620, 61.0)
    n = line(wx, wz)
    lean = np.hypot(line(wx + 4, wz) - n, line(wx, wz + 4) - n) / 4
    return np.abs(n) / np.maximum(lean, 0.0006) + 40 * ramp((noise(x, z, 480, 64.0) - 0.12) / 0.1)


def terrace(h, x, z, slope, bare, band=17, amount=1):
    """Meadow steps: level treads and grass banks of one steepness, or a low limestone face where there is a scar."""
    bend = noise(x, z, 340, 71.0) * 34
    f = (h + bend) / band
    low = np.floor(f)
    f = f - low
    soft = np.clip(1.2 / (0.5 / np.maximum(slope, 0.02) - 0.2), 0.16, 1)
    soft = soft + (0.09 - soft) * bare
    return (low + f + 0.84 * amount * (ramp((f - 1 + soft) / soft) - f)) * band - bend


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    d = 6
    up = hills(g.x, g.z)
    lean = np.hypot(hills(g.x + d, g.z) - up, hills(g.x, g.z + d) - up) / d
    # Round-shouldered dells run down the slopes to the water.
    dell = ramp(1 - np.abs(noise(g.wx, g.wz, 340, 81.0)) * 4.2) * 40 * ramp((g.slope - 0.12) / 0.3)
    knoll, bare = scars(g.x, g.z)
    h = g.base + up * (1 - g.steep * 0.6) - dell + knoll * 34
    # Whole hillsides are stepped, others are left smooth.
    stepped = np.maximum(bare, ramp((noise(g.x, g.z, 520, 95.0) + 0.16) / 0.2))
    meadow = terrace(h, g.x, g.z, np.hypot(g.slope, lean), bare, 17, stepped)
    # Tussocks, so no level field is a plain sheet; then the footpaths, worn a little into the ground.
    meadow = meadow + noise(g.x, g.z, 54, 97.0) * 5.5 * (1 - np.maximum(bare, ramp((g.slope - 0.12) / 0.25)))
    meadow = meadow - 2.6 * ramp((11 - track(g.x, g.z)) / 5)
    # River banks: taller, softer steps with buttresses, and bare limestone where a scar meets them.
    bank = terrace(h + (crest(g.wx, g.wz, 165, 4.9) - 0.5) * 34, g.x, g.z, g.slope * 0.5, bare, 44)
    high = ramp((g.base - 520) / 200)
    return (meadow + (bank - meadow) * g.steep) * (1 - high) + rock(g) * high


def paint(f):
    x, z = f.x, f.z
    f.rock = f.up < 0.76
    c = np.tile(rgb(PALETTE[0]), (len(x), 1))
    # Meadow patches, each a few dozen paces across: fresh grass, clover, sunlit turf, hay on the level.
    field = noise(x, z, 240, 5.5) + noise(x, z, 60, 5.9) * 0.3
    c[field > 0.08] = rgb(PALETTE[1])
    c[field > 0.30] = rgb(LUSH)
    c[field < -0.16] = rgb(SUNLIT)
    c[(noise(x, z, 210, 91.0) + noise(x, z, 60, 92.0) * 0.2 > 0.27) & (f.up > 0.955)] = rgb(HAY)
    c[f.up < 0.93] = rgb(LUSH)
    c[f.up < 0.885] = rgb(SHADED)
    c[(track(x, z) < 7.5) & (f.up > 0.85)] = rgb(EARTH)
    layer = np.floor((f.h + noise(x, z, 340, 71.0) * 34) / 20) % 3
    c[f.rock] = np.array([rgb(PALETTE[2]), rgb(PALE), rgb(PALETTE[3])])[layer[f.rock].astype(int)]
    c[~f.rock & (f.h > 860 + noise(x, z, 60, 3.1) * 180)] = rgb(SUMMIT)
    return c
