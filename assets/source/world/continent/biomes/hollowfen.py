"""Hollowfen: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

Peat shelves step down the slopes, black channels wind between grass hummocks, and here and there the peat has sunk into a
hollow with a mud floor and one easy side to walk out by. Slate knuckles break through. No water stands above sea level:
the wet is shape and colour only.
"""
import math
import numpy as np
from land_tools import crest, ledges, noise, ramp, rgb, roll

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x497C58, 0x527F58, 0x586860, 0x475048)
BEACH, ROAD = 0x7D7A5E, 0xA8946A
TUFT, DAMP, SEDGE, MOSS = 0x658D57, 0x365F48, 0x77824F, 0x4A6B4C  # hummock tops, low ground, dry reeds, moss on slate
PEAT, LIP, MUD, SHEEN = 0x33302A, 0x4A4234, 0x1F2725, 0x2C3B3A    # cut banks, their upper edge, hollow floors, wettest mud

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((-4600, 620, 700), (-5300, 180, -1300)),
    "road": ((-3700, 323, -960), (-3976, 345, -1200)),
    "open": ((-4760, 266, -1250), (-4936, 296, -1332)),
    "hollow": ((-5420, 252, -1090), (-5560, 200, -1210)),
    "above": ((-5100, 2300, -300), (-5100, 200, -1000)),
}


def cells(x, z, size, seed):
    """The nine scattered centres around each point: offset x, offset z, then three random numbers 0 to 1."""
    i, j = np.floor(x / size), np.floor(z / size)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            a, b = i + di, j + dj
            r = [np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7 + k * 19.19) * 43758.5453))[0] for k in range(5)]
            yield x - (a + 0.15 + r[0] * 0.7) * size, z - (b + 0.15 + r[1] * 0.7) * size, r[2], r[3], r[4]


def wet(x, z):
    """0 on drier heath, 1 in the wettest fen: broad regions, so the country changes as you cross it."""
    return ramp(0.72 + noise(x, z, 640, 7.7) * 1.9)


def cut(x, z, size, seed, width):
    """A winding cut: 1 on its floor, 0 on the ground above. Its banks are sheer in some places and easy in others."""
    def line(x, z):
        return noise(x + noise(x, z, 270, 3.9) * 150 + noise(x, z, 95, 1.9) * 40, z + noise(x, z, 270, 8.3) * 150 + noise(x, z, 95, 7.1) * 40, size, seed)
    n = line(x, z)
    steep = np.hypot(line(x + 6, z) - n, line(x, z + 6) - n) / 6
    past = np.abs(n) / np.maximum(steep, 0.45 / size) - width * (1 + noise(x, z, 210, seed + 2) * 1.3)
    return 1 - ramp(past / (9 + 50 * ramp(noise(x, z, 150, seed + 5) * 2.4 + 0.1)))


def channels(x, z):
    """Two families of narrow peat cuts. They cross, so they join and part."""
    return np.maximum(cut(x, z, 330, 6.1, 11), cut(x, z, 430, 17.3, 17)) * ramp(wet(x, z) * 1.6 - 0.5)


def mire(x, z):
    """The black mire: one broad cut that can be followed across the fen, with tussocks standing in it."""
    return cut(x, z, 1300, 29.3, 52)


def hollows(x, z):
    """Sunken pits: 1 on the floor, 0 outside. One side of each is a long ramp."""
    out = np.zeros(x.shape)
    for dx, dz, a, b, c in cells(x + noise(x, z, 70, 2.9) * 22, z + noise(x, z, 70, 5.2) * 22, 520, 3):
        easy = ramp(np.cos(np.arctan2(dz, dx) - a * 2 * math.pi) * 1.5 - 0.3)
        out = np.maximum(out, (1 - ramp((np.hypot(dx, dz) - 38 - b * 40) / (13 + easy * 75))) * (c > 0.3))
    return out


def hummocks(x, z):
    """Grass domes, crowded in some places and sparse in others. Height in studs."""
    out = np.zeros(x.shape)
    for dx, dz, a, b, c in cells(x, z, 66, 5):
        crowd = 0.70 + noise(x - dx, z - dz, 300, 9.1) * 1.1
        out = np.maximum(out, np.clip(1 - (dx * dx + dz * dz) / (19 + a * 17) ** 2, 0, 1) ** 0.8 * (5 + b * 7) * (c < crowd))
    return out


def knuckles(x, z):
    """Slabs of slate, tipped up in short rows. Height in studs, 0 where there are none."""
    out = np.zeros(x.shape)
    for dx, dz, a, b, c in cells(x, z, 370, 8):
        turn, r = a * 0.9 + 0.3, 30 + b * 24 + (c > 0.78) * 16
        u, v = dx * math.cos(1) + dz * math.sin(1), dz * math.cos(1) - dx * math.sin(1)
        u, v = u * np.cos(turn) + v * np.sin(turn), v * np.cos(turn) - u * np.sin(turn)
        f = (u / 34 + b * 7) % 1
        slab = np.minimum(f / 0.72, (1 - f) / 0.28)
        body = np.clip((1 - np.hypot(u / (r * 1.25), v / r)) * 2.4, 0, 1)
        out = np.maximum(out, body * (5 + slab * (10 + b * 9)) * np.where(c > 0.78, 2.1, c > 0.42))  # a few stand tall
    return out


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    # Cliffs: buttresses, then thin slate beds that dip steeply.
    ridge = (crest(g.wx, g.wz, 300, 11.3) - 0.5) * 95 + (crest(g.wx, g.wz, 120, 4.9) - 0.5) * 62 + (crest(g.x, g.z, 60, 8.1) - 0.5) * 18
    cliff = g.base + g.steep * g.tall * ridge
    cliff = cliff + ledges(cliff, g.x, g.z, 27, 0.4, g.x * 0.34 - g.z * 0.22 + noise(g.x, g.z, 300, 12.4) * 90)
    # Fen: shelves with cut edges, then channels, hollows, hummocks and slate.
    w, open_ = wet(g.x, g.z), 1 - g.steep
    land = g.base + roll(g.x, g.z) * 0.9
    edge = ramp(0.45 + noise(g.x, g.z, 170, 23.0) * 2.4)
    land = land + ledges(land, g.x, g.z, 15, 0.42, 0) * edge * (0.35 + 0.65 * w)
    low, broad, pit = channels(g.x, g.z), mire(g.x, g.z), hollows(g.x, g.z) * ramp((0.34 - g.slope) / 0.14)
    bump = hummocks(g.x, g.z) * (1 - low) * (1 - np.maximum(pit, broad) * 0.4)  # tussocks stand in the hollows too
    fen = land - np.maximum(np.maximum(low * 12, broad * 15), pit * 24) + np.maximum(bump, knuckles(g.x, g.z) * (1 - pit))
    return cliff * g.steep + fen * open_


def paint(f):
    x, z = f.x, f.z
    low, tuft, slate = channels(x, z), hummocks(x, z), (knuckles(x, z) > 2) & (f.up < 0.985)
    c = np.array([rgb(k) for k in PALETTE[:2]])[(noise(x, z, 170, 5.5) > 0.1).astype(int)]
    damp = wet(x, z) + noise(x, z, 90, 4.4) * 0.8
    c[(damp > 0.75) & (tuft < 1.5)] = rgb(DAMP)
    c[(damp < 0.5) & (noise(x, z, 150, 6.8) > 0.16)] = rgb(SEDGE)
    floor = np.maximum(np.maximum(low, mire(x, z)), hollows(x, z))
    c[floor > 0.72] = rgb(MUD)
    c[(floor > 0.95) & (noise(x, z, 46, 2.7) > 0.02)] = rgb(SHEEN)
    c[(tuft > 4) & (low < 0.5) & ((f.up < 0.994) | (floor > 0.72))] = rgb(TUFT)
    # Cut banks show peat, cliffs show slate.
    f.rock = f.up < 0.80
    bed = np.floor((f.h + x * 0.34 - z * 0.22 + noise(x, z, 300, 12.4) * 90) / 27) % 3 == 0
    c[f.rock] = np.where(bed[f.rock, None], rgb(PALETTE[3]), rgb(PALETTE[2]))
    c[~f.rock & (f.up < 0.88)] = rgb(DAMP)
    bank = (f.up < 0.88) & ~slate & ((floor > 0.05) | (tuft > 0.5) & (f.up > 0.5) | (f.up > 0.64) & (noise(x, z, 130, 35.0) > -0.08))
    c[bank] = np.where((floor[bank] < 0.4)[:, None], rgb(LIP), rgb(PEAT))
    c[slate] = np.where((f.up[slate] > 0.86)[:, None], rgb(MOSS), np.where(bed[slate, None], rgb(PALETTE[3]), rgb(PALETTE[2])))
    f.rock = f.rock | bank | slate
    return c
