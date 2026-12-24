"""Stormreach: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

One wind made this place. Everything leans down it: slate slabs with long backs and broken lee edges, the rock layers in
the cliffs, the teeth on the ridges. Scree fans pile up below the walls, and one trail climbs the mountain to the Sky Citadel.
"""
import pathlib
import numpy as np
from land_tools import crest, noise, ramp, rgb, roll

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x838F5F, 0x737F53, 0x6B7079, 0x595E67)
BEACH, ROAD = 0xD2B47C, 0xC9A970
SLAB, LICHEN, SCREE, GRAVEL, HEATH, STRAW, TRAIL = 0x767B82, 0x71765F, 0x4A4E56, 0x565A62, 0x656D4C, 0x8F9163, 0x9C9682

WIND = (0.94, 0.34)  # the way it blows, X and Z
LEAN = 0.40          # how steeply the rock layers climb down the wind

# The way up: X, Y, Z from the road, between the two courts, to the terrace between the twin horns. Never over 27 degrees.
ASCENT = np.array([
    (3370, 419, -3290), (3372, 396, -3420), (3385, 400, -3560), (3395, 405, -3700), (3450, 404, -3810), (3580, 400, -3895), (3600, 402, -3925),
    (3480, 452, -3995), (3300, 520, -4085), (3225, 548, -4160), (3300, 575, -4215), (3560, 690, -4235), (3850, 822, -4275),
    (3925, 850, -4335), (3860, 878, -4395), (3700, 950, -4430), (3640, 995, -4497), (3630, 995, -4590)], float)
TERRACE, HALF = 95, 20

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((1900, 900, -1700), (3900, 620, -4500)),
    "road": ((2181, 395, -3451), (3300, 650, -4400)),
    "open": ((3200, 449, -3143), (3640, 720, -4500)),
    "foot": ((2700, 397, -4020), (3300, 560, -4350)),
    "cliff": ((3320, 700, -3480), (3640, 790, -4500)),
    "above": ((3600, 3400, -1900), (3700, 300, -4200)),
}

GROUND = np.load(pathlib.Path(__file__).resolve().parents[2] / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * 0.16
DZ, DX = np.gradient(GROUND, 32)


def survey(grid, x, z):
    """A survey grid read at any point."""
    u, v = np.clip((x + 8192) / 32, 0, 511.99), np.clip((z + 8192) / 32, 0, 511.99)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


def along(x, z):
    """Distance down the wind and across it."""
    return x * WIND[0] + z * WIND[1], z * WIND[0] - x * WIND[1]


def pick(i, j, seed):
    """A steady random number, 0 to 1, for each cell."""
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + int(seed * 1000) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536


def slabs(x, z, long, wide, tall, seed, chance, follow=0.0, fall=3.2):
    """Surface of the tilted slabs, far below ground where there is none. Each is one plane that rises down the wind to a
    broken lip. chance(x, z) is asked once per slab, at its middle, so none is cut in half. follow: how much of the
    hillside's own slope a slab lies back against. fall: how steep its broken sides are."""
    u, v = along(x, z)
    i0, j0, top = np.floor(u / long), np.floor(v / wide), np.full(x.shape, -1e3)
    for di in range(-2, 3):
        for dj in range(-2, 3):
            cells = np.stack([i0 + di, j0 + dj], 1)
            cells, which = np.unique(cells, axis=0, return_inverse=True)
            i, j = cells.T
            cu, cv = (i + 0.15 + 0.7 * pick(i, j, seed)) * long, (j + 0.15 + 0.7 * pick(i, j, seed + 1)) * wide
            cx, cz = cu * WIND[0] - cv * WIND[1], cu * WIND[1] + cv * WIND[0]
            size, turn = 0.5 + 0.8 * pick(i, j, seed + 2) ** 1.5, (pick(i, j, seed + 3) - 0.5) * 0.7
            gx, gz = survey(DX, cx, cz), survey(DZ, cx, cz)
            down, side = follow * np.maximum(gx * WIND[0] + gz * WIND[1], 0), follow * (gz * WIND[0] - gx * WIND[1])
            facts = np.stack([cu, cv, turn, long * 0.55 * size, wide * 0.5 * size, survey(GROUND, cx, cz), tall * size, down, side])
            near = (pick(i, j, seed + 4) < chance(cx, cz))[which.ravel()]
            cu, cv, turn, hl, hw, y, rise, down, side = facts[:, which.ravel()[near]]
            du, dv = u[near] - cu, v[near] - cv
            du, dv = du + dv * (turn + 0.25), dv - du * turn  # the lip is cut on the skew, so slabs end in a point
            pu, pv = np.clip(du, -hl, hl), np.clip(dv, -hw, hw)
            plane = y + (pu / hl + 0.7) * 0.6 * rise + pu * down + pv * side
            out = np.maximum(np.abs(du) - hl, np.abs(dv) - hw).clip(0)
            top[near] = np.maximum(top[near], plane - out * fall)
    return top


def gentle(x, z):
    """1 on ground people cross, 0 on walls."""
    return 1 - ramp((np.hypot(survey(DX, x, z), survey(DZ, x, z)) - 0.35) / 0.15)


def clear(x, z):
    """True away from the scree, so no slab pokes out of a fan as a lone shard."""
    return scree(x, z)[0] < survey(GROUND, x, z) - 25


def moor(x, z):
    """How far slabs and long broken ribs stand out of open ground. Then the same with the part below ground, to tell how
    near one is, and how bare the stone is (above 0, no grass)."""
    u, v = along(x, z)
    f = ((u + noise(x, z, 340, 44.1) * 210) / 430) % 1
    rib = np.where(f < 0.95, (f / 0.95) ** 2.6, (1 - f) / 0.05) * 32 * ramp(noise(v, u * 0.25, 170, 45.7) * 4)
    here = survey(GROUND, x, z)

    def field(a, b):
        return ramp((noise(a, b, 430, 40.2) - 0.05) * 5) * 0.6 * gentle(a, b) * clear(a, b)
    small = slabs(x, z, 120, 88, 38, 46.0, field, 1) - here
    large = slabs(x, z, 330, 260, 62, 47.0, lambda a, b: 0.30 * gentle(a, b) * clear(a, b), 1) - here
    near = np.maximum(np.maximum(np.where(rib > 1, rib, -1e3), small), large)
    # Grass climbs the long backs and gives out below the lip.
    bare = np.maximum(np.maximum(rib - 10, small - 6), large - 26) + noise(x, z, 95, 49.0) * 12
    # Low steps down the wind: cut turf in patches, split sheets on every bare slab.
    f = ((u + noise(x, z, 130, 54.0) * 90) / 74) % 1
    step = np.where(f < 0.86, f / 0.86, (1 - f) / 0.14) * 6
    step = step * np.maximum(ramp(noise(v, u * 0.4, 90, 55.0) * 4 + 0.2), ramp(bare / 8))
    return np.maximum(near, 0) + step, near, bare


def beds(h, x, z, band=92):
    """Offset that cuts a slope into leaning rock faces and shelves."""
    band = band + 44 * noise(x, z, 500, 3.7)
    f = ((h - along(x, z)[0] * LEAN + noise(x, z, 300, 12.4) * 60) / band) % 1
    return (ramp((f - 0.5) / 0.42) - f) * band


def find_fans():
    """Tops of the scree fans, X, Y, Z: part way up a wall, straight above the place where the ground eases."""
    steep, out, step = np.hypot(DX, DZ), [], 8
    for j in range(56, 220, step):
        for i in range(290, 495, step):
            a, b = np.unravel_index(np.argmax(steep[j:j + step, i:i + step]), (step, step))
            a, b = a + j, b + i
            line = [(b, a)]
            while steep[int(a), int(b)] > 0.45 and len(line) < 20:
                g = steep[int(a), int(b)]
                a, b = a - DZ[int(a), int(b)] / g, b - DX[int(a), int(b)] / g
                line.append((b, a))
            foot = GROUND[int(a), int(b)]
            drop = GROUND[int(line[0][1]), int(line[0][0])] - foot
            if len(line) < 20 and drop > 60 and foot > 30:
                up = foot + min(75 + 75 * ((i * 7 + j * 13) % 10) / 9, drop * 0.7)
                p = next(q for q in reversed(line) if GROUND[int(q[1]), int(q[0])] >= up)
                out.append((p[0] * 32 - 8192, up, p[1] * 32 - 8192))
    return np.array(out)


FANS = find_fans()


def scree(x, z):
    """Height of the highest scree fan here, far below ground where there is none, and its light and dark runs."""
    top, runs = np.full(x.shape, -1e3), np.zeros(x.shape)
    for px, py, pz in FANS:
        d = np.hypot(x - px, z - pz)
        near = d < 330
        if near.any():
            run = noise(np.arctan2(z[near] - pz, x[near] - px) * 3, np.full(near.sum(), px + pz), 1, 48.0)
            level = py - d[near] * 0.58 + run * np.minimum(d[near], 90) * 0.16
            runs[near] = np.where(level > top[near], run, runs[near])
            top[near] = np.maximum(top[near], level)
    return top, runs


def ascent(x, z):
    """Distance past the trail's edge, then the lowest and highest the ground may be, so the trail is a clean shelf."""
    past, tread = np.full(x.shape, 1e9), np.zeros(x.shape)
    low, high = np.full(x.shape, -1e9), np.full(x.shape, 1e9)
    rough = 1 + noise(x, z, 95, 57.0) * 0.5
    for (ax, ay, az), (bx, by, bz) in zip(ASCENT, ASCENT[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        d, level = np.hypot(x - ax - t * dx, z - az - t * dz) - HALF, ay + t * (by - ay)
        out = np.maximum(d, 0)
        tread, past, low = np.where(d < past, level, tread), np.minimum(past, d), np.maximum(low, level - out * 1.7)
        # The wall stands on the north side. The south side falls away, so the trail shows from the moor.
        open_side = level - np.minimum(out, 70) * 0.5 + np.maximum(out - 70, 0) * 3
        high = np.minimum(high, np.where((z > az + t * dz) & (d > 0), open_side, level + out * 1.9 * rough))
    ex, ey, ez = ASCENT[-1]
    d = np.hypot(x - ex, z - ez) - TERRACE
    out = np.maximum(d, 0)
    tread, past, low = np.where(d < past, ey, tread), np.minimum(past, d), np.maximum(low, ey - out * 1.7)
    # On the trail only the nearest stretch counts, so no step forms where two stretches meet.
    return past, np.minimum(low, tread + np.maximum(past, 0) * 1.9), np.minimum(high, ey + out * 1.2 * rough)


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    x, z = g.x, g.z
    wall = np.maximum(g.steep, ramp((g.base - 520) / 420) * 0.7)
    ridge = (crest(g.wx, g.wz, 340, 11.3) - 0.5) * 90 + (crest(g.wx, g.wz, 150, 4.9) - 0.5) * 40
    h = g.base + wall * g.tall * ridge
    h = h + beds(h, x, z) * g.steep * 0.9 * ramp(0.7 + noise(x, z, 260, 21.0) * 2.5)
    h = h + (moor(x, z)[0] + roll(x, z) * 0.55) * (1 - wall)
    # Great slabs stacked down the walls and standing up as teeth along the ridges, smaller ones on low cliffs.
    great = slabs(x, z, 250, 165, 190, 52.0, lambda a, b: 0.85 * ramp((survey(GROUND, a, b) - 480) / 200), 0.45, 3)
    middle = slabs(x, z, 135, 88, 105, 58.0, lambda a, b: 0.6 * ramp((survey(GROUND, a, b) - 430) / 120) * (1 - gentle(a, b)) * clear(a, b), 0.6, 3)
    lower = slabs(x, z, 130, 90, 66, 53.0, lambda a, b: 0.75 * (1 - gentle(a, b)) * clear(a, b), 0.5, 2.6)
    h = np.maximum(h, np.maximum(np.maximum(great, middle) - 250 * (1 - ramp(wall * 3)), lower - 90 * (1 - ramp(wall * 4))))
    h = np.maximum(h, scree(x, z)[0])
    past, low, high = ascent(x, z)
    return np.maximum(np.minimum(h, high), np.minimum(low, h + np.maximum(170 - past, 0)))


def paint(f):
    """Every edge runs grass, dark heath, stone or scree, so no pale piece ever sits straight on bright ground."""
    x, z = f.x, f.z
    u, v = along(x, z)
    _, near, bare = moor(x, z)
    fan, runs = scree(x, z)
    past, tread, _ = ascent(x, z)
    open_ground = (gentle(x, z) > 0.5) & (f.h < 780 + noise(x, z, 120, 3.1) * 160) & (past > 60)
    # Near roads and courts the land keeps its surveyed height, so slabs that did not rise there must not be coloured in.
    risen = f.h - survey(GROUND, x, z) > np.maximum(near, 0) * 0.45
    f.rock = (f.up < 0.76) & (~open_ground | ((near > -20) & risen) | (f.up < 0.62))
    # Grass combed by the wind: long streaks of straw and dark heath.
    comb = noise(u * 0.3, v, 110, 5.5)
    table = np.array([rgb(k) for k in PALETTE])
    c = table[np.where(comb > 0.05, 1, 0)]
    c[comb > 0.27] = rgb(HEATH)
    c[comb < -0.30] = rgb(STRAW)
    c[(f.up < 0.87) | ((near > -55) & (near < 3)) | (fan > f.h - 20)] = rgb(HEATH)
    c[(bare > -7) & risen] = rgb(LICHEN)
    c[(bare > 0) & risen] = rgb(SLAB)
    # Shelves on the walls: dull stone, never grass.
    c[~open_ground] = rgb(LICHEN)
    c[~open_ground & (f.h > 640 + noise(x, z, 160, 56.0) * 200)] = rgb(SLAB)
    bed = np.floor((f.h - u * LEAN + noise(x, z, 300, 12.4) * 60) / 100) % 3 == 0
    c[f.rock] = table[np.where(bed & (noise(x, z, 210, 33.0) > -0.12), 3, 2)][f.rock]
    c[np.abs(f.h - fan) < 6] = rgb(SCREE)
    c[(np.abs(f.h - fan) < 6) & (runs > 0.08)] = rgb(GRAVEL)
    c[(past < -1) & (np.abs(f.h - tread) < 4.5)] = rgb(TRAIL)
    return c
