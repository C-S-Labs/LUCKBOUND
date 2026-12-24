"""Sunscar: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

Canyon country. Every rock face, on canyon walls and mesas alike, steps at the same LEVELS and takes its colour from the
step it belongs to, so the strata line up across the whole desert. Between the rocks lie crescent dunes, hardpan cut by dry
washes, and wind-carved ridges.
"""
import pathlib
import numpy as np
from land_tools import crest, drift, noise, ramp, rgb

# Open ground (sand), its second tone, rock, lighter rock layer.
PALETTE = (0xC48A46, 0xCD9652, 0xA8683E, 0xC98F5C)
BEACH, ROAD, SUMMIT = 0xCBA06A, 0xC9A970, 0xEDF4FA
LEE, WASH, LEDGE, SCREE, SLAB = 0xAE7034, 0xD8B683, 0xC08E59, 0xAC7046, 0xB57A4A
PAN = (0xD0A66C, 0xC79A60, 0xD4AC74, 0xCBA067)  # hardpan, one tone for each low shelf

# The layers from the bottom up, then again: how thick each is and its colour (rust, orange, cream, brick, ochre). They are
# placed so the cream ones run mid-wall: most open ground lies between them, and a pale layer at a wall's foot looks broken.
LAYERS = ((58, 0x8E4529), (62, 0xBC7341), (38, 0xCFA470), (84, 0x98492B), (66, 0xBE7A47), (40, 0xD3A975), (100, 0xAA5933))
LEVELS = np.cumsum([-40] + [t for t, _ in LAYERS] * 3)
WIND = (0.82, 0.57)

# Standing rocks: x, z, half length, half width, turn in degrees, the lowest layer that shows, the level its top
# lies on, studs that each layer steps back.
ROCKS = (
    (1080, 3350, 270, 165, 80, 6, 7, 20), (1090, 3330, 170, 115, 80, 6, 8, 18), (1250, 3950, 92, 80, 0, 6, 7, 14),
    (820, 3000, 105, 84, 30, 3, 6, 16), (1340, 3040, 40, 36, 0, 4, 6, 11), (1900, 3308, 120, 27, 20, 6, 6, 10),
    (1930, 3400, 150, 31, 20, 6, 6, 10), (1880, 3488, 100, 26, 20, 6, 6, 10), (1900, 1650, 125, 76, 60, 3, 5, 17),
    (2830, 1870, 125, 96, 10, 6, 8, 16), (3080, 1960, 96, 84, 0, 6, 9, 14), (3290, 2070, 74, 64, 0, 6, 7, 14),
    (3200, 2300, 200, 110, 30, 6, 6, 22), (4100, 2250, 120, 80, 20, 3, 6, 17), (2340, 2620, 150, 88, 100, 6, 7, 18),
    (2430, 2850, 42, 37, 0, 6, 6, 11), (3380, 4020, 240, 140, 60, 3, 6, 20), (3360, 4000, 150, 100, 60, 3, 7, 17),
    (3660, 4150, 88, 76, 0, 3, 6, 14), (3300, 4430, 74, 62, 0, 3, 5, 14), (3560, 3700, 100, 32, 45, 3, 5, 10),
    (1650, 5560, 340, 180, 15, 6, 7, 22), (1600, 5550, 210, 122, 15, 6, 9, 18), (2350, 5480, 112, 98, 0, 4, 7, 16),
    (2590, 5750, 92, 78, 0, 3, 6, 14), (2050, 5900, 150, 32, -20, 3, 5, 10), (2090, 6005, 110, 28, -20, 3, 4, 10),
    (1100, 5500, 125, 90, 50, 4, 6, 17), (520, 4960, 150, 84, 50, 3, 6, 17), (2380, 5080, 125, 78, 90, 4, 6, 17),
    (6400, 3120, 240, 135, 110, 3, 6, 20), (6420, 3080, 140, 98, 110, 3, 7, 17), (6150, 3650, 108, 90, 0, 3, 6, 16),
    (6500, 3480, 74, 62, 0, 3, 5, 14), (5350, 2560, 108, 76, 0, 3, 5, 17), (5900, 3950, 130, 68, 120, 3, 5, 17),
    (4420, 5860, 160, 98, 20, 3, 5, 19), (4750, 6000, 92, 80, 0, 3, 6, 14), (260, 3560, 58, 50, 0, 3, 5, 13),
    (-450, 3500, 68, 58, 0, 3, 5, 14), (4900, 3250, 122, 74, -40, 3, 5, 17),
)

SKIRT = 34  # studs of debris around a rock's foot

# The cliff road climbs this line. Its walls keep their surveyed shape, so they have no ledges to end a colour on.
CLIFF_ROAD = ((332, 3154), (609, 3378), (548, 3737), (450, 4131), (649, 4445), (1053, 4697), (1412, 4615), (1803, 4529), (2182, 4406),
              (2397, 4170), (2404, 3806), (2304, 3376))

# The survey, so paint() can tell how high a face stands above the open ground. Rows run north to south, 32 studs apart.
GROUND = np.load(pathlib.Path(__file__).parents[2] / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * 0.16

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((5000, 560, 5000), (2300, 120, 2900)),
    "road": ((4480, 196, 2240), (4100, 241, 2250)),
    "dunes": ((1450, 216, 3000), (1040, 176, 2650)),
    "canyon": ((2980, 174, 4500), (3000, 60, 3400)),
    "above": ((2300, 2700, 5900), (2300, 100, 3700)),
}


def pick(i, j, n):
    """A steady random number, 0 to 1, for grid square i, j."""
    v = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + n * 1274126177) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((v ^ (v >> 16)) & 0xFFFF) / 65536


def scatter(x, z, size, reach, n):
    """For each grid square near the points: distance downwind and crosswind from its one feature, and its pick()."""
    along, across = x * WIND[0] + z * WIND[1], z * WIND[0] - x * WIND[1]
    ci, cj = np.floor(along / size), np.floor(across / size)
    for a in range(-reach, reach + 1):
        for b in range(-reach, reach + 1):
            i, j = ci + a, cj + b
            u, v = (i + pick(i, j, n)) * size, (j + pick(i, j, n + 1)) * size
            yield along - u, across - v, lambda m, i=i, j=j: pick(i, j, n + 2 + m)


def sand(x, z):
    """1 in the dune seas, 0 on the hardpan."""
    return ramp((noise(x, z, 1500, 5.1) + noise(x, z, 420, 8.8) * 0.3 + 0.02) / 0.16)


def wash(x, z):
    """1 on the bed of a dry stream, 0 above its banks."""
    return 1 - ramp((np.abs(noise(x, z, 700, 17.3) + noise(x, z, 210, 6.2) * 0.14) - 0.02) / 0.016)


def shelf(x, z):
    """Which low sandstone shelf of the hardpan this is, counted in steps."""
    return noise(x, z, 210, 14.2) * 5


def bend(x, z):
    """The layers are level but for a slow swell."""
    return noise(x, z, 1500, 12.4) * 18


def dunes(x, z, deep, size, seed):
    """Crescent dunes: a long back into the wind, a sharp curved crest, a short steep lee, horns pointing downwind."""
    h, sway, ragged = np.zeros(x.shape), noise(x, z, size * 0.8, 7.7) * size * 0.14, noise(x, z, size * 0.5, 2.9) * size * 0.09
    for u, v, some in scatter(x, z, size, 1, seed):
        half = size * (0.4 + 0.32 * some(0))
        tall = half * (0.21 + 0.07 * some(1)) * deep
        side = np.minimum(1, ((v + sway) / half) ** 2)
        top = tall * (1 - side)
        past = u - half * (0.75 * side - 0.2) - ragged
        back = np.clip(1 + past / (half * 1.1), 0, 1)
        h = np.maximum(h, np.where(some(2) > 0.2, np.where(past < 0, top * back, top - past * 0.6), 0))
    return h


def yardangs(x, z):
    """Low ridges the wind has carved: blunt nose, long tail."""
    h, sway = np.zeros(x.shape), noise(x, z, 60, 4.4) * 14
    for u, v, some in scatter(x, z, 150, 1, 200):
        long, wide = 45 + 45 * some(0), 13 + 9 * some(1)
        d = wide * (1 - ramp((u - long * 0.1) / long) * 0.6) - np.hypot(np.maximum(np.abs(u) - long, 0), v + sway)
        h = np.maximum(h, np.where(some(2) < 0.6, np.clip(d * 1.5, 0, (8 + 10 * some(3)) * (1 - 0.6 * ramp((u + long) / (2 * long)))), 0))
    return h


def knobs(x, z):
    """Small sheer outcrops, one or two steps high."""
    h, ragged = np.zeros(x.shape), noise(x, z, 46, 6.8) * 16
    for u, v, some in scatter(x, z, 210, 1, 300):
        wide, tall = 13 + 17 * some(0), 9 + 15 * some(1)
        d = wide + ragged - np.hypot(u * (0.55 + 0.45 * some(2)), v)
        h = np.maximum(h, np.where(some(3) < 0.6, np.clip(d * 2.4, 0, tall * 0.55) + np.clip((d - tall * 0.4 - 4) * 2.4, 0, tall * 0.45), 0))
    return h


def ground(x, z):
    """Surveyed height, straight between survey points."""
    u, v = np.clip((x + 8192) / 32, 0, 511.99), np.clip((z + 8192) / 32, 0, 511.99)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (GROUND[j, i] * (1 - a) + GROUND[j, i + 1] * a) * (1 - b) + (GROUND[j + 1, i] * (1 - a) + GROUND[j + 1, i + 1] * a) * b


def outlines(x, z):
    """For each standing rock near the points: its row, which points, and how far each lies inside its edge."""
    rough = noise(x, z, 110, 3.6) * 30 + (crest(x, z, 60, 9.2) - 0.5) * 11
    for row in ROCKS:
        rx, rz, long, wide, turn = row[:5]
        near = np.hypot(x - rx, z - rz) < long + 60
        if near.any():
            c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
            u, v = (x[near] - rx) * c + (z[near] - rz) * s, (z[near] - rz) * c - (x[near] - rx) * s
            yield row, near, wide - np.hypot(np.maximum(np.abs(u) - (long - wide), 0), v) + rough[near] * min(1, wide / 60)


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    x, z = g.x, g.z
    swell, steep = bend(x, z), ramp((g.slope - 0.22) / 0.3)
    # Canyon walls: buttresses and side gullies, before the layers are cut.
    floor = g.base + swell
    h = floor + steep * (1 - 0.6 * ramp(g.slope - 0.9)) * ((crest(g.wx, g.wz, 330, 11.3) - 0.5) * 90 + (crest(g.wx, g.wz, 140, 4.9) - 0.5) * 34)
    scree, count = np.zeros(x.shape), np.arange(len(LEVELS))
    layer = np.interp(floor, LEVELS, count)
    for (*_, top, back), near, d in outlines(x, z):
        h[near] = np.maximum(h[near], np.interp(np.minimum(top + 0.02, layer[near] + np.maximum(d, 0) / back), count, LEVELS))
        scree[near] = np.maximum(scree[near], np.clip((d + SKIRT) * 0.6, 0, 26))
    up = np.maximum(h - floor, 0)
    # Cut the layers: a nearly level shelf, then a wall about 5 studs deep. Points then sit on the shelf
    # edges, so every wall face spans one whole layer.
    k = np.clip(np.searchsorted(LEVELS, h, "right") - 1, 0, len(LEVELS) - 2)
    thick = LEVELS[k + 1] - LEVELS[k]
    f, wall = (h - LEVELS[k]) / thick, np.clip(np.maximum(5 * g.slope / thick, 0.33 * ramp(up / 14)), 0.04, 0.5)
    cut = LEVELS[k] + thick * np.where(f < 1 - wall, 0.08 * f / (1 - wall), 0.08 + 0.92 * (f - 1 + wall) / wall)
    worn = np.maximum(ramp(1.15 + noise(x, z, 240, 21.0) * 2.2) * steep, ramp(up / 14))
    h += (cut - h) * worn
    h = np.maximum(h, floor + scree)
    # Open ground.
    open_, deep = 1 - np.maximum(steep, ramp(np.maximum(up, scree) / 10)), sand(x, z)
    pan = 1 - deep
    low = shelf(x, z)
    step = np.floor(low) * 6 + ramp((low % 1 - 0.72) / 0.28) * 6
    low = low * 6
    low += (step - low) * ramp(0.5 + noise(x, z, 330, 2.1) * 3) * pan
    carved = yardangs(x, z) * pan * ramp((noise(x, z, 700, 26.0) + 0.05) / 0.1)
    low = low * (0.3 + 0.7 * pan) - 8 * wash(x, z) * pan + drift(x, z, 74, 150, 0.7) * 5 * deep  # and sand waves
    return h - swell + (low + np.maximum(carved + dunes(x, z, deep, 270, 100), knobs(x, z))) * open_


def paint(f):
    f.rock = f.up < 0.74
    deep = sand(f.x, f.z) > 0.35
    c = np.array([rgb(v) for v in PAN])[np.floor(shelf(f.x, f.z) + 0.14).astype(int) % len(PAN)]
    c[~deep & (f.up < 0.93)] = rgb(LEDGE)
    c[~deep & (wash(f.x, f.z) > 0.5)] = rgb(WASH)
    c[deep] = np.array([rgb(v) for v in PALETTE[:2]])[(noise(f.x, f.z, 170, 5.5) > 0.05).astype(int)][deep]
    c[deep & (f.up < 0.93)] = rgb(LEE)
    # Full layer colours on sheer walls only: slopes that are not cut have no clean layer edges, so there they blend.
    height, shades = f.h + bend(f.x, f.z), np.array([rgb(v) for _, v in LAYERS] * 3)
    k = np.clip(np.searchsorted(LEVELS, height, "right") - 1, 0, len(LEVELS) - 2)
    near = np.full(f.x.shape, 1e9)
    for (ax, az), (bx, bz) in zip(CLIFF_ROAD, CLIFF_ROAD[1:]):
        s = np.clip(((f.x - ax) * (bx - ax) + (f.z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
        near = np.minimum(near, np.hypot(f.x - ax - s * (bx - ax), f.z - az - s * (bz - az)))
    middle, soft = (LEVELS[1:] + LEVELS[:-1]) / 2, np.where(near < 170, 1, ramp((f.up - 0.2) / 0.2))[:, None]
    blend = np.stack([np.interp(height, middle, shades[:, n]) for n in range(3)], 1)
    blend += (rgb(PALETTE[2]) - blend) * np.where(near < 170, 0.35, 0.15)[:, None]
    face = shades[k] * (1 - soft) + blend * soft
    face[f.h < 34] = rgb(PALETTE[3])
    c[f.rock] = face[f.rock]
    small = (knobs(f.x, f.z) > 2) & (f.up < 0.9) & ~f.rock
    c[small] = rgb(SCREE)
    # A standing rock is coloured by place and height, not by slope, so its foot is one clean ring of debris.
    inside, foot = np.full(f.x.shape, -1e9), np.zeros(f.x.shape, int)
    for (*_, low, _, _), here, d in outlines(f.x, f.z):
        foot[here] = np.where(d > inside[here], low, foot[here])
        inside[here] = np.maximum(inside[here], d)
    above = f.h - ground(f.x, f.z)
    high = (above > 28) | ((inside > 5) & (above > 21))
    c[(inside > -SKIRT - 4) & ~high] = rgb(SCREE)
    c[(inside > -8) & high] = rgb(SLAB)
    wall = (inside > -8) & high & (f.up < np.where(above < 75, 0.9, 0.74))  # f.up is shared with the scree beside, so allow more there
    c[wall] = shades[np.maximum(k, foot)][wall]
    return c
