"""Frostveil: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

Over the surveyed ground: RANGES are the summit ridges; bank() lays a soft snow bank at the foot of every wall; GLACIERS,
FALLS, STREAMS and LAKE are the ice. The tables are Roblox X, Z, height. None may cross a road, town or site: build_land.py
would put the surveyed height back and leave a cut in it.
"""
import pathlib
import numpy as np
from mathutils.kdtree import KDTree
from land_tools import Spot, crest, drift, ledges, noise, ramp, rgb, roll
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0xCFDAE4, 0xBCCAD8, 0x7B88A3, 0x5F6B86)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xB9B4AC, 0xDBE4EB
SHADE = 0xA7B8CB  # snow on slopes and in hollows
ICE, DEEP = 0x9CC6DE, 0x6FA6C8

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((-900, 620, -2300), (700, 620, -5200)),
    "town": ((-770, 545, -4040), (300, 610, -4300)),
    "valley": ((900, 560, -3300), (-500, 640, -5200)),
    "above": ((-300, 4300, -900), (-300, 300, -4700)),
    "foot": ((-770, 545, -4040), (-500, 540, -4250)),
    "fall": ((-300, 492, -4330), (-430, 720, -4800)),
}

# Summit ridges: X, Z, height at each corner. High corners are peaks, low ones the passes between them.
RANGES = [
    [(-1950, -5740, 1060), (-1730, -5830, 1370), (-1600, -5960, 1270), (-1460, -6090, 1450), (-1290, -5970, 1340), (-1150, -5890, 1600),
     (-1000, -5790, 1380), (-900, -5700, 1470), (-820, -5530, 1330), (-740, -5380, 1500)],
    [(-1110, -4640, 1000), (-1050, -4730, 1290), (-900, -4830, 1170), (-650, -4990, 1430), (-440, -4950, 1130), (-290, -5010, 1340),
     (-160, -5130, 1700), (-60, -5350, 1440), (-40, -5600, 1290), (80, -5870, 1510), (220, -6030, 1370), (350, -6180, 1610)],
    [(350, -6180, 1610), (520, -5900, 1290), (690, -5530, 1420), (730, -5340, 1220), (790, -5190, 1330), (820, -5110, 1120)],
    [(-1950, -5740, 1060), (-1990, -5400, 1100), (-2200, -5230, 1310), (-2330, -5150, 1240), (-2450, -5080, 1400), (-2600, -4960, 1240)],
    [(-1420, -3560, 660), (-1380, -3420, 940), (-1330, -3290, 650)],
    [(-690, -3740, 830), (-700, -3560, 1130), (-740, -3400, 980), (-690, -3250, 830), (-560, -3180, 740), (-420, -3150, 800), (-180, -3110, 1020),
     (-20, -3080, 870), (150, -3060, 970), (310, -3020, 680), (420, -2930, 580), (510, -2840, 620), (610, -2780, 870), (710, -2740, 600)],
    # Side ridges: some join two ranges, the rest run down to the valley.
    [(-740, -5380, 1500), (-900, -5200, 1260), (-1000, -4980, 1150), (-1050, -4730, 1290)],
    [(-740, -5380, 1500), (-660, -5190, 1290), (-650, -4990, 1430)],
    [(80, -5870, 1510), (-150, -5900, 1230), (-400, -5790, 1110), (-650, -5680, 1230), (-900, -5700, 1470)],
    [(-1150, -5890, 1600), (-1190, -5650, 1250), (-1210, -5420, 1000), (-1240, -5250, 830)],
    [(-1730, -5830, 1370), (-1770, -5610, 1110), (-1790, -5420, 890)],
    [(-160, -5130, 1700), (-250, -4940, 1210), (-280, -4790, 850), (-250, -4680, 580)],
    [(-160, -5130, 1700), (-20, -5010, 1260), (50, -4890, 850), (90, -4780, 540)],
    [(790, -5190, 1330), (900, -5150, 990), (1000, -5080, 560)],
    [(-2450, -5080, 1400), (-2390, -4920, 1090), (-2290, -4780, 760)],
    [(-2200, -5230, 1310), (-2130, -5050, 1010), (-2070, -4920, 700)],
    [(-1050, -4730, 1290), (-1160, -4570, 880), (-1200, -4490, 640)],
    [(-1050, -4730, 1290), (-920, -4610, 960), (-880, -4500, 690)],
    [(-650, -4990, 1430), (-600, -4800, 1080), (-610, -4650, 780)],
    [(-1380, -3420, 940), (-1520, -3480, 640)],
    [(-1380, -3420, 940), (-1260, -3440, 660)],
    [(-700, -3560, 1130), (-840, -3610, 820), (-900, -3700, 560)],
    [(-180, -3110, 1020), (-230, -2980, 720)],
]

# Ice: X, Z, height of its surface, half its width. The first corner is the top.
GLACIERS = [
    [(350, -5760, 900, 60), (351, -5600, 868, 95), (354, -5400, 660, 110), (356, -5180, 560, 105), (358, -5010, 425, 110), (380, -4880, 345, 95), (410, -4810, 306, 50)],
    [(-1410, -5620, 905, 70), (-1450, -5380, 868, 100), (-1680, -5110, 800, 110), (-1770, -4950, 640, 100), (-1800, -4800, 415, 95), (-1770, -4640, 350, 70)],
]
FALLS = [
    [(-440, -5010, 1140, 46), (-425, -4830, 1075, 42), (-420, -4745, 850, 42), (-416, -4715, 835, 52), (-410, -4625, 580, 50), (-405, -4560, 500, 74), (-400, -4490, 474, 82)],
    [(-690, -3480, 1010, 18), (-640, -3510, 900, 22), (-585, -3545, 690, 24), (-540, -3580, 560, 32), (-480, -3620, 478, 40)],
]
STREAMS = [
    [(410, -4820, 300, 26), (500, -4748, 280, 24), (584, -4702, 262, 30), (690, -4672, 240, 26), (800, -4690, 213, 34), (904, -4672, 184, 26), (1032, -4660, 156, 28),
     (1130, -4680, 144, 36), (1224, -4704, 122, 26), (1300, -4745, 78, 24), (1352, -4790, 26, 30), (1416, -4836, 0, 40)],
    [(-480, -3620, 474, 24), (-400, -3690, 432, 18), (-300, -3665, 401, 20), (-190, -3690, 380, 20), (-90, -3650, 366, 24), (30, -3690, 349, 40)],
    [(-1100, -3720, 326, 40), (-1075, -3600, 312, 24), (-1060, -3440, 278, 22), (-1070, -3300, 226, 26), (-1066, -3150, 176, 24), (-1100, -2996, 138, 30), (-1164, -2868, 90, 26), (-1200, -2772, 5, 34)],
]
LAKE = (165, -3685, 346, 215, 108)  # X, Z, level, half length, half width

_ground = np.load(pathlib.Path(__file__).resolve().parents[2] / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * 0.16


def _soften(h, size):
    w = np.exp(-0.5 * (np.arange(-3 * size, 3 * size + 1) / size) ** 2)
    for axis in (0, 1):
        h = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 3 * size, mode="edge"), w / w.sum(), "valid"), axis, h)
    return h


_broad = _soften(np.maximum(_ground, 0), 4)  # the survey with its cliffs melted into long flanks


def sample(grid, x, z, west=-8192, north=-8192, step=32):
    u, v = np.clip((x - west) / step, 0, grid.shape[1] - 1.01), np.clip((z - north) / step, 0, grid.shape[0] - 1.01)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


def ranges(x, z):
    """Height of the summit ridges, as roofs with folded sides, and the crest height each side falls from."""
    top, peak = np.full(x.shape, -1e4), np.zeros(x.shape)
    bx, bz = x + noise(x, z, 130, 51.0) * 46, z + noise(x, z, 130, 53.0) * 46
    fall = 2.75 + noise(x, z, 210, 55.0) * 0.8
    lump = noise(x, z, 175, 57.0) * 120 - 20 + noise(x, z, 82, 59.0) * 60  # uneven shoulders and notches
    for line in RANGES:
        for (ax, az, ay), (cx, cz, cy) in zip(line, line[1:]):
            dx, dz = cx - ax, cz - az
            t = np.clip(((bx - ax) * dx + (bz - az) * dz) / (dx * dx + dz * dz), 0, 1)
            ox, oz = bx - ax - t * dx, bz - az - t * dz
            d, y = np.hypot(ox, oz), ay + t * (cy - ay)
            # Long backs to the south-west and steep faces to the north-east put every top off centre.
            side = y - fall * (d + 0.26 * (ox * 0.8 - oz * 0.6)) + lump * ramp(d / 130)
            peak, top = np.where(side > top, y, peak), np.maximum(top, side)
    return top, peak


def flow(x, z, lines, wander=14):
    """Nearest ice line: distance from its middle over its half width, its half width, its height, and distance along it."""
    bx, bz = x + noise(x, z, 60, 61.0) * wander, z + noise(x, z, 60, 63.0) * wander
    out = [np.full(x.shape, 1e3), np.ones(x.shape), np.zeros(x.shape), np.zeros(x.shape)]
    for line in lines:
        run = 0
        for (ax, az, ay, aw), (cx, cz, cy, cw) in zip(line, line[1:]):
            dx, dz = cx - ax, cz - az
            size = np.hypot(dx, dz)
            t = np.clip(((bx - ax) * dx + (bz - az) * dz) / size ** 2, 0, 1)
            wide = aw + t * (cw - aw)
            off = np.hypot(bx - ax - t * dx, bz - az - t * dz) / wide
            near = off < out[0]
            out = [np.where(near, new, old) for new, old in zip((off, wide, ay + t * (cy - ay), run + t * size), out)]
            run += size
    return out


def lake(x, z):
    """Under 1 on the lake, 1 at its shore."""
    dx, dz = x - LAKE[0], z - LAKE[1]
    return np.hypot(dx / LAKE[3], dz / LAKE[4]) + noise(x, z, 90, 71.0) * 0.45


def shelter(x, z):
    """0 on bare windward walls, 1 where snow lies thick on shelves."""
    return ramp(0.5 + noise(x, z, 330, 21.0) * 2.4)


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    x, z = g.x, g.z
    base, add, inland, top, peak = massif(x, z, g.base)
    wall = np.maximum(g.steep, ramp(add / 100 + 1) * inland)
    snow, lean = bank(x, z)
    # Detail fades out towards the foot of a wall, so rock meets the snow bank in a clean line.
    fade = ramp((base - snow - 8) / 80) * ramp((lean - 0.5) / 0.6)
    folds = ((crest(g.wx, g.wz, 380, 11.3) - 0.5) * 90 + (crest(g.wx, g.wz, 165, 4.9) - 0.5) * 88) * (0.3 + 0.7 * fade) + (crest(x, z, 74, 8.1) - 0.5) * 18 * fade
    h = base + wall * g.tall * folds * (1 - 0.6 * ramp(1.4 - (peak - top) / 130) * ramp(add / 60 + 1))
    h += ledges(h, x, z, 118, 0.5) * wall * shelter(x, z) * 0.62 * fade
    # Where rock leaves the snow it rises at once, so the two meet in a crisp edge.
    h = np.maximum(h + 34 * ramp((h - snow) / 40) * ramp((lean - 0.5) / 0.4), snow)
    # Wind drifts, broken into fields.
    field = np.clip(0.55 + noise(x, z, 460, 9.9) * 1.3, 0, 1)
    h += (roll(x, z) * 0.55 + (drift(x, z) - 0.5) * 13 * field) * (1 - wall)
    # Ice last: it fills the gullies and cuts through what stands in its way.
    off, wide, y, run = flow(x, z, GLACIERS)
    step = (run / 74 + off * off * 0.5 + noise(x, z, 95, 65.0) * 1.3) % 1  # crevasses, bowed downhill
    ice = y + (1 - np.minimum(off, 1.2) ** 2) * 20 + (np.minimum(step * 1.25, (1 - step) * 5) - 0.5) * 24 * ramp((1.1 - off) * 3)
    h += (ice - h) * ramp((1.5 - off) / 0.5)
    off, wide, y, run = flow(x, z, FALLS, 8)
    ice = y + (1 - np.minimum(off, 1.2) ** 2) * 22 + (crest(x, z * 0.25, 30, 67.0) - 0.5) * 26
    h += (ice - h) * ramp((1.9 - off) / 0.9)
    off, wide, y, run = flow(x, z, STREAMS)
    h += (y - 3 - h) * ramp((off * wide - wide - 50) / -50)
    # Two pressure ridges cross the lake, where its plates have pushed together.
    off = lake(x, z)
    ridge = crest(x, z, 150, 75.0)
    return h + (LAKE[2] + ramp((ridge - 0.82) / 0.18) * (6 + noise(x, z, 24, 77.0) * 8) - h) * ramp((1.35 - off) / 0.3)


def massif(x, z, ground):
    """The mountains before any detail: the survey, softened, with the summit ridges on it."""
    wide = sample(_broad, x, z)
    base = ground + (wide - ground) * 0.38
    # The ridges stand on the survey's own mountains and never spill into its valleys. Between them its round tops sink.
    top, peak = ranges(x, z)
    add, inland = top - base, ramp((np.maximum(ground, wide) - 280) / 300)
    base = base + np.where(add > 0, add * inland, np.maximum(add, -250) * ramp((ground - 640) / 320))
    return base, add, inland, top, peak


# Snow banks. The floor is the lowest ground within 80 studs; where the mountains, blurred, stand well above it, a wall is
# near, and the snow curves up from the floor by BANK studs to meet it.
BANK = 66
WEST, NORTH, STEP = -4200, -8000, 16
_x, _z = np.meshgrid(np.arange(WEST, 3000, STEP, dtype=float), np.arange(NORTH, -1400, STEP, dtype=float))
_bank = massif(_x.ravel(), _z.ravel(), sample(_ground, _x.ravel(), _z.ravel()))[0].reshape(_x.shape)
_floor = _bank
for _axis in (0, 1):
    _floor = np.min([np.roll(_floor, k, _axis) for k in range(-5, 6)], 0)
_floor, _bank = _soften(_floor, 4), _soften(_bank, 4)
_lean = np.hypot(*np.gradient(_bank, STEP))
_bank = _floor - 3 + BANK * np.clip((_bank - _floor) / 70, 0, 1) ** 1.5


def bank(x, z):
    """Top of the snow bank here, and how steep the mountain is when seen broadly."""
    return sample(_bank, x, z, WEST, NORTH, STEP), sample(_lean, x, z, WEST, NORTH, STEP)


def lie(x, z, reach):
    """How flat the ground lies here over a few steps: 1 level, 0 upright. Keeps snow in whole patches, not single faces."""
    def height(x, z):
        base = sample(_ground, x, z)
        slope = np.hypot(sample(_ground, x + 28, z) - sample(_ground, x - 28, z), sample(_ground, x, z + 28) - sample(_ground, x, z - 28)) / 56
        return relief(Spot(x, z, base, slope))
    dx, dz = height(x + reach, z) - height(x - reach, z), height(x, z + reach) - height(x, z - reach)
    return 1 / np.sqrt(1 + (dx * dx + dz * dz) / (4 * reach * reach))


def settle(mask, f, small=36):
    """Even out a snow mask by its neighbours' majority, then drop every island of snow or rock under this many faces."""
    tree = KDTree(len(mask))
    for k, p in enumerate(zip(f.x, f.z, f.h)):
        tree.insert(p, k)
    tree.balance()
    close = [[hit[1] for hit in tree.find_n(p, 9)] for p in zip(f.x, f.z, f.h)]
    mask = np.array([mask[n].mean() > 0.5 for n in close])
    mask = np.where(f.up < 0.64, mask & f.cap, mask)  # a steep face beside a bank belongs to the wall
    seen = np.zeros(len(mask), bool)
    for k in range(len(mask)):
        if seen[k]:
            continue
        seen[k], island = True, [k]
        for a in island:
            for b in close[a][:6]:
                if not seen[b] and mask[b] == mask[k]:
                    seen[b] = True
                    island.append(b)
        if len(island) < small:
            mask[island] = not mask[k]
    return mask


def paint(f):
    c = paint_standard(f, PALETTE, 0.70)
    x, z = f.x, f.z
    flat = f.up * 0.3 + lie(x, z, 13) * 0.7
    top, peak = ranges(x, z)
    snow, lean = bank(x, z)
    # Snow lies on open ground, on the banks at the foot of the walls, and massed on the summits. Walls are bare.
    deep = 200 + noise(x, z, 300, 3.1) * 130 + (1 - crest(x, z, 110, 29.0)) * 220
    cap = (f.h > peak - deep * ramp((peak - 700) / 650)) & (top > f.h - 160) & (f.h > 700)
    white = np.where(cap, flat > 0.08, ((flat > 0.70) & (lean < 1.0) | (f.h < snow + 9)) & (f.up > 0.68))
    f.cap = cap
    f.rock = ~settle(white, f)
    c[f.rock] = np.where((noise(x, z, 230, 33.0) > 0.12)[:, None], rgb(PALETTE[3]), rgb(PALETTE[2]))[f.rock]
    # Lightest on open tops, cooler and darker in the lee of drifts and as the ground steepens.
    c[~f.rock & (drift(x, z) > 0.72)] = rgb(PALETTE[1])
    c[~f.rock & (flat < 0.93)] = rgb(PALETTE[1])
    c[~f.rock & (flat < 0.84)] = rgb(SHADE)
    c[~f.rock & cap] = np.where((flat < 0.42)[:, None], rgb(PALETTE[0]), rgb(SUMMIT))[~f.rock & cap]
    streak = noise(x, z * 0.25, 34, 69.0)[:, None]
    for lines, wander, edge in ((GLACIERS, 14, 1.0), (FALLS, 8, 1.1), (STREAMS, 14, 1.05)):
        off, *_ = flow(x, z, lines, wander)
        on = off < edge
        body = np.where((f.up < 0.8)[:, None], rgb(DEEP), rgb(ICE))
        if lines is FALLS:
            body = np.where(streak > 0.16, rgb(PALETTE[1]), np.where(streak < -0.12, rgb(DEEP), rgb(ICE)))
        elif lines is GLACIERS:
            body[(flat > 0.86) & (noise(x, z, 85, 79.0) > -0.05)] = rgb(PALETTE[0])
        c[on] = body[on]
        f.rock &= ~on
    on = lake(x, z) < 1.02
    c[on] = np.where((crest(x, z, 150, 75.0) > 0.86)[:, None], rgb(PALETTE[1]), np.where((noise(x, z, 60, 73.0) > 0.12)[:, None], rgb(DEEP), rgb(ICE)))[on]
    return c
