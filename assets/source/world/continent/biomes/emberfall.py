"""Emberfall: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py.

Temperate farmland that is burning down now (docs/biomes/EMBERFALL.md). The fire comes from the one far landmark, a broad
cone with a lava lake, and runs outwards: char near it, then scorch, dry grass, and the last green in the hollows and at the
edges. Nothing out here glows: the burn is told by the ground alone.
"""
import json, pathlib
import numpy as np
from land_tools import Spot, crest, noise, ramp, rgb, rock

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x9C8450, 0x40383A, 0x6A605C, 0x544C4C)
BEACH, ROAD = 0x6E5F50, 0x75593F
GREEN, GREEN_LOW, FADED, STRAW, TAN = 0x728746, 0x627A40, 0x8E894C, 0xAA9252, 0x957848
SINGED, SCORCH, SOIL = 0x75553A, 0x553F35, 0x674A38
STUBBLE, CHAR, OLD_CHAR, DUST = 0x302C2D, 0x40383A, 0x4F4644, 0x625650
CRUST, FLOW, OXIDE, COLUMN_TOP = 0x2B272D, 0x3A353C, 0x5F3F38, 0x645D5B
MOLTEN, COOLING = 0xFF6A2A, 0xB5391D

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((2500, 640, 1500), (4900, 620, -380)),
    "road": ((2760, 438, 609), (3440, 421, 480)),
    "open": ((2850, 384, 760), (3300, 411, 350)),
    "crater": ((5620, 1900, 260), (4980, 1180, -460)),
    "above": ((4000, 2300, 1900), (4000, 300, -100)),
}

# The survey, rows turned to run north to south (index order matches +Z), as build_land.Survey does.
_HERE = pathlib.Path(__file__).resolve().parents[1]
_H = np.load(_HERE.parent / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * 0.16
_LAVA = ((np.load(_HERE / "surface.npz", allow_pickle=False)["vol"][::-1] < 28) & (_H > 0)).astype(float)

CX, CZ = 5030, -430   # middle of the crater
RIM, LAKE = 1490, 1215  # the cone is worn lower than surveyed, so that its skirts have room to spread
BREACH = 38           # the side the rim broke on, degrees from east towards south
WILD = ((5030, -430, 450),)  # the crater: build_land.py must not iron it out
# Tongues of lava on the upper cone: direction, start and end distance from the crater, half width, how far down it is molten.
FLOWS = ((BREACH, 380, 800, 66, 600), (196, 360, 900, 80, 0), (287, 360, 960, 84, 0))
COLUMN = 40           # studs across a basalt column


def survey(grid, x, z):
    u, v = np.clip((x + 8192) / 32, 0, 511.999), np.clip((z + 8192) / 32, 0, 511.999)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


def _skirts():
    """For each degree round the cone: how far its skirt may run before a road or site, the ground there, the surveyed rim."""
    places = json.loads((_HERE / "places.json").read_text(encoding="utf-8"))
    keep = [(p[0] * 16, -p[1] * 16, r["width"] / 2) for r in places["roads"].values() for p in r["points"][::4]]
    keep = np.array(keep + [(s["x"] * 16, -s["y"] * 16, s["radius"] * 11) for s in places["sites"]])
    way = np.radians(np.arange(360))
    dx, dz = keep[:, 0] - CX, keep[:, 1] - CZ
    far = np.hypot(dx, dz)
    side = np.abs((np.arctan2(dz, dx)[None] - way[:, None] + np.pi) % (2 * np.pi) - np.pi) * far
    reach = np.where(side < keep[:, 2] + 60, far - keep[:, 2] - 45, 1650).min(1).clip(760, 1650)
    ring = np.arange(-60, 61)
    soft = np.exp(-(ring / 16.0) ** 2)

    def smooth(v):
        return sum(np.roll(v, k) * w for k, w in zip(ring, soft)) / soft.sum()
    reach = smooth(np.minimum(np.roll(reach, 6), np.roll(reach, -6)))
    at = np.minimum(reach + 40, 1050)
    ground = smooth(survey(_H, CX + np.cos(way) * at, CZ + np.sin(way) * at))
    top = np.max([survey(_H, CX + np.cos(way) * r, CZ + np.sin(way) * r) for r in range(280, 440, 20)], 0)
    return np.stack([reach, at, ground, smooth(top)])


_SKIRT = _skirts()


def chance(i, j, seed):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536


def cells(x, z, size, seed, loose=0.5):
    """Many-sided cells. Returns each point's cell centre, its distance to the cell's edge, and the cell's own 0 to 1."""
    j0 = np.floor(z / size).astype(int)
    near = []
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            j = j0 + dj
            i = np.floor(x / size - (j % 2) * 0.5).astype(int) + di
            near.append(((i + 0.5 + (j % 2) * 0.5 + (chance(i, j, seed) - 0.5) * loose) * size,
                         (j + 0.5 + (chance(i, j, seed + 1) - 0.5) * loose) * size, chance(i, j, seed + 2)))
    px, pz, own = (np.stack([c[k] for c in near]) for k in range(3))
    first = np.argmin((px - x) ** 2 + (pz - z) ** 2, 0)[None]
    cx, cz, own = (np.take_along_axis(v, first, 0)[0] for v in (px, pz, own))
    gap = np.hypot(px - cx, pz - cz)
    edge = (((px + cx) / 2 - x) * (px - cx) + ((pz + cz) / 2 - z) * (pz - cz)) / np.maximum(gap, 1e-6)
    return cx, cz, np.where(gap < 1e-3, 1e9, edge).min(0), own


# ---------------------------------------------------------------- the cone
def polar(x, z):
    """Distance from the crater, direction in radians, and a point on a ring that gives noise without a seam."""
    dx, dz = x - CX, z - CZ
    r = np.hypot(dx, dz) + 1e-6
    turn = np.arctan2(dz, dx) + noise(x, z, 340, 51.0) * 0.16
    return r, turn, np.cos(turn) * (430 + r * 0.16), np.sin(turn) * (430 + r * 0.16)


def across(turn, r, degrees):
    """Studs sideways from a line running straight out from the crater."""
    return ((turn - np.radians(degrees) + np.pi) % (2 * np.pi) - np.pi) * r


def skirt(x, z, base):
    """The cone's own profile, hollow like a real one. Returns the ground under it, the cone's height on top of that, the
    steepness of its side, and how far out we are (0 at the rim, 1 at the foot)."""
    r = np.hypot(x - CX, z - CZ)
    turn = np.degrees(np.arctan2(z - CZ, x - CX)) % 360
    reach, at, ground, _ = (np.interp(turn, np.arange(361), np.append(v, v[0])) for v in _SKIRT)
    under = ground + (base - ground) * ramp((r - at + 20) / 110)
    t = np.clip((r - 370) / (reach - 370), 0, 1)
    p = 1.3 + 1.0 * ramp((reach - 780) / 800)
    tall = np.maximum(RIM - under, 0)
    return under, tall * (1 - t) ** p, tall * p * (1 - t) ** (p - 1) / (reach - 370) * (t < 1), t


def flows(x, z):
    """The lava tongues here: thickness 0 to 1, molten (mask), how near the edge (0 middle, 1 edge)."""
    r, turn, _, _ = polar(x, z)
    thick, molten, side = np.zeros(x.shape), np.zeros(x.shape, bool), np.ones(x.shape)
    for k, (way, start, end, half, hot) in enumerate(FLOWS):
        d = across(turn, r, way)
        t = np.clip((r - start) / (end - start), 0, 1)
        s = r + 0.45 * d * d / half + noise(x, z, 120, 60.0 + k) * 40  # rounded fronts
        step = (s / 165 + k * 0.37) % 1
        lobe = np.where(step < 0.84, 0.35 + 0.65 * step / 0.84, 1 - 0.65 * (step - 0.84) / 0.16)
        e = np.abs(d) / (half * (0.6 + 0.6 * t) * (0.85 + 0.25 * lobe))
        body = np.sqrt(np.clip(1 - e ** 3, 0, 1)) * lobe * ramp((r - start) / 60) * ramp((end - s) / 90)
        body = body * (1 - 0.6 * ramp((0.5 - e) / 0.14) * (r < max(hot, end - 160)))
        better = body > thick
        molten = np.where(better, (e < 0.4) & (r < hot + noise(x, z, 60, 71.0) * 60), molten)
        side = np.where(better, e, side)
        thick = np.maximum(thick, body)
    return thick, molten, side


def gorge(x, z):
    """The break in the rim: how far a point is up its walls (0 on the lava in it), and the lava's height."""
    r, turn, _, _ = polar(x, z)
    d = np.abs(across(turn, r, BREACH)) + noise(x, z, 70, 77.0) * 22
    return np.maximum(0, d - 36), LAKE - 40 * ramp((r - 220) / 320)


def stand(x, z, base):
    """The volcano before columns are cut into its crater, and the open ground under it."""
    r, turn, rx, rz = polar(x, z)
    under, up, lean, t = skirt(x, z, base)
    # Ribs and ravines, bold near the top and easing out into the fields.
    ribs = (crest(rx, rz, 170, 52.0) - 0.55) * 46 * np.minimum(lean, 1.6) + (crest(rx, rz, 74, 53.0) - 0.5) * 12 * np.minimum(lean, 1.3)
    h = under + up + ribs * ramp((r - 340) / 90)
    way = np.degrees(np.arctan2(z - CZ, x - CX)) % 360
    inner = base - (np.interp(way, np.arange(361), np.append(_SKIRT[3], _SKIRT[3][0])) - RIM) - 90 * ramp((318 - r) / 60)
    h = inner + (h - inner) * ramp((r - 325) / 70)
    teeth = ramp((r - 235) / 60) * ramp((470 - r) / 110)
    h = h + teeth * ((crest(rx, rz, 210, 54.0) - 0.45) * 130 + noise(rx, rz, 70, 55.0) * 46)
    up, floor = gorge(x, z)
    cut = np.where((r > 120) & (r < 640) & (np.cos(turn - np.radians(BREACH)) > 0.5), floor + up * 2.2, 1e9)
    return np.minimum(h, cut)


# ---------------------------------------------------------------- the country
def hills(x, z):
    """Broad rolling downs with smaller swells on their backs."""
    return noise(x, z, 640, 18.6) * 66 + noise(x, z, 260, 14.2) * 24 + noise(x, z, 96, 3.3) * 5


def drain(x, z):
    """1 in the bottom of the shallow valleys the rain cuts, 0 on the downs between them."""
    wx, wz = x + noise(x, z, 260, 2.2) * 110, z + noise(x, z, 260, 6.6) * 110
    return ramp(1 - np.abs(noise(wx, wz, 420, 81.0)) * 5.5)


def fields(x, z):
    """Old farmland: 1 where fields were laid out, distance to the nearest field bank, and the field's own 0 to 1."""
    a, b = x + noise(x, z, 420, 24.0) * 90, z + noise(x, z, 420, 25.0) * 90
    u, v = a * 0.89 + b * 0.45, b * 0.89 - a * 0.45
    j = np.floor(v / 215).astype(int)
    wide = u / 330 + chance(j, j * 0, 26)
    i = np.floor(wide).astype(int)
    edge = np.minimum(np.minimum(wide - i, i + 1 - wide) * 330, np.minimum(v / 215 - j, j + 1 - v / 215) * 215)
    return ramp((noise(x, z, 700, 27.0) + 0.08) / 0.1) * ramp((np.hypot(x - CX, z - CZ) - 1250) / 150), edge, chance(i, j, 28)


def burn(x, z):
    """How far the fire has got. Below 0 it has passed; just above 0 the grass is singed, then dry, then green. It runs out
    from the cone in long fingers, crosses the crests first, spares wet hollows, and often stops at a field bank."""
    r, turn, _, _ = polar(x, z)
    rx, rz = np.cos(turn) * (1100 + r * 0.55), np.sin(turn) * (1100 + r * 0.55)
    farm, _, own = fields(x, z)
    s = (r - 2190) / 1500 + noise(rx, rz, 420, 66.0) * 1.05 + noise(x, z, 130, 72.0) * 0.16
    return s - hills(x, z) / 190 + drain(x, z) * 0.16 + farm * (own - 0.5) * 0.34


def columned(x, z, base):
    """Where a cliff is columns, 0 to 1: the high crag beside the cone, and a few stretches of coast."""
    crag = ramp((1750 - np.hypot(x - CX, z - CZ)) / 200) * ramp((base - 470) / 70)
    return np.maximum(crag, ramp((230 - base) / 60) * ramp((noise(x, z, 620, 29.0) - 0.16) / 0.06))


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    x, z = g.x, g.z
    r = np.hypot(x - CX, z - CZ)
    cone = stand(x, z, g.base)
    _, up, lean, _ = skirt(x, z, g.base)
    inside = ramp((1130 - r) / 90)  # within this the survey's own steepness is the old cone, not ours
    steep = np.maximum(g.steep * (1 - inside), ramp((lean - 0.5) / 0.4))
    # Downs, valleys, fields and turf.
    farm, edge, own = fields(x, z)
    s = burn(x, z)
    land = hills(x, z) - drain(x, z) * 20
    land = land + farm * ((own - 0.5) * 5 + 4.5 * ramp(1 - np.abs(edge) / 13) * ramp(noise(x, z, 150, 31.0) * 4 + 0.9))
    land = land + noise(x, z, 52, 97.0) * 6 + noise(x, z, 25, 98.0) * 3.4 + ramp(s / 0.03) * 2.4  # standing grass, and the bare edge the fire leaves
    h = cone + land * (1 - steep) * (1 - ramp((r - 300) / 100) * ramp((760 - r) / 260)) * (r > 330)
    # Cliffs away from the cone: weathered shoulders. Columns only close to it and on a few sea cliffs.
    crag = g.steep * (1 - inside)
    on = crag > 0
    if on.any():
        q = Spot(x[on], z[on], g.base[on], g.slope[on])
        h[on] += (rock(q, 80, 44, 12, 40, 0.75) + up[on] - h[on]) * crag[on]
    cut = np.maximum(ramp((400 - r) / 50) * ramp(gorge(x, z)[0] / 12),
                     crag * columned(x, z, g.base))
    on = cut > 0
    if on.any():
        cx, cz, _, own = cells(x[on], z[on], COLUMN, 81, 0.45)
        base = survey(_H, cx, cz)
        q = Spot(cx, cz, base, g.slope[on])
        top = np.where(r[on] < 700, stand(cx, cz, base), rock(q, 110, 56, 0, 40, 0) + skirt(cx, cz, base)[1])
        h[on] += (top + (own - 0.5) * 16 - h[on]) * cut[on]
    h = h + flows(x, z)[0] * (6 + 26 * np.sqrt(1 + lean ** 2))
    # The lake: flat lava with rafts of crust on it.
    pool = survey(_LAVA, x, z) > 0.02
    _, _, edge, own = cells(x + noise(x, z, 50, 91.0) * 18, z + noise(x, z, 50, 92.0) * 18, 72, 93, 0.9)
    return np.where(pool & (r < 330), np.maximum(h, LAKE + np.where(own > 0.35, 5, 0) * ramp((edge - 7) / 5)), h)


def pick(c, where, *steps):
    """Colour the masked faces: a first colour, then (mask, colour) pairs over it."""
    c[where] = rgb(steps[0])
    for mask, tone in steps[1:]:
        c[where & mask] = rgb(tone)


def paint(f):
    x, z, h, up = f.x, f.z, f.h, f.up
    r, turn, rx, rz = polar(x, z)
    base = survey(_H, x, z)
    _, _, lean, _ = skirt(x, z, base)
    steep = Spot(x, z, base, slope_at(x, z)).steep
    f.rock = (up < 0.76) & ((steep > 0.15) | (lean > 0.45))  # a lone tilted facet in a field is earth, not rock
    c = np.zeros((len(x), 3))
    s, wet = burn(x, z), drain(x, z)
    farm, edge, own = fields(x, z)
    patch = noise(x, z, 150, 5.5) * 0.9 + noise(x, z, 44, 5.9) * 0.5
    every = np.ones(len(x), bool)
    # Green, fading, dry, singed, then the ground the fire has crossed: fresh stubble, char, and older char going to dust.
    pick(c, every, GREEN, (patch > 0.12, GREEN_LOW), (up < 0.94, GREEN_LOW), (s < 0.50 + patch * 0.3, FADED))
    pick(c, s < 0.37 + patch * 0.3, STRAW, (patch > 0.16, TAN), (patch < -0.24, FADED), (up < 0.93, TAN))
    pick(c, s < 0.15 + patch * 0.10, SINGED, (patch > 0.1, TAN))
    pick(c, s < 0.065, SCORCH)  # colours narrower than two or three faces are cleaned away by build_land
    gone = s < 0
    pick(c, gone, STUBBLE, (patch > 0.18, SCORCH))
    pick(c, s < -0.16 + patch * 0.2, CHAR, (patch > 0.2, SCORCH), (patch < -0.26, STUBBLE))
    pick(c, s < -0.75 + patch * 0.6, OLD_CHAR, (patch > 0.14, DUST), (patch < -0.24, CHAR))
    # Wisps of dead grass the fire jumped over, and bare soil where valley sides and banks have lost their cover.
    c[gone & (noise(rx * 2.4, rz * 2.4, 120, 34.0) + noise(x, z, 60, 35.0) * 0.3 > 0.36) & (s > -0.9)] = rgb(SINGED)
    c[(gone & (up < 0.93) & (wet > 0.05)) | (up < 0.76)] = rgb(SOIL)
    c[(farm > 0.5) & (edge < 14) & (noise(x, z, 150, 31.0) > -0.12)] = rgb(SOIL)
    # Rock: weathered brown-grey, or columns with a shade each.
    _, _, _, col = cells(x, z, COLUMN, 81, 0.45)
    near = (r < 400) | (columned(x, z, base) > 0.4)
    layer = np.floor((h + noise(x, z, 340, 71.0) * 40) / 26) % 3
    pick(c, f.rock, PALETTE[2], (np.where(near, col < 0.36, layer == 0), PALETTE[3]), (np.where(near, col > 0.7, layer == 1), 0x5E5555),
         ((r < 1700) & ~near, 0x4F4746))
    c[~f.rock & near & (r < 400) | ~f.rock & near & (r > 1130) & (steep > 0.6)] = rgb(COLUMN_TOP)
    # The cone: bare dark rock on its upper sides, a little rust at the top.
    bare = (r > 330) & (lean > 0.8 + patch * 0.3) & (r < 1650)
    pick(c, bare, 0x4C4344, (crest(rx, rz, 170, 52.0) > 0.6, 0x5C504D), (h > 1330 + noise(rx, rz, 110, 57.0) * 420, OXIDE))
    thick, molten, side = flows(x, z)
    pick(c, thick > 0.12, FLOW, (side > 0.75, CRUST))
    pick(c, molten & (thick > 0.05), COOLING, (side < 0.29, MOLTEN))
    pool = (r < 330) & (survey(_LAVA, x, z) > 0.02) & (h < LAKE + 9)
    pick(c, pool, MOLTEN, (h > LAKE + 0.5, COOLING), (h > LAKE + 3.5, CRUST))
    wall, floor = gorge(x, z)
    c[(np.cos(turn - np.radians(BREACH)) > 0.5) & (r > 200) & (r < 480) & (wall < 6) & (h < floor + 25)] = rgb(MOLTEN)
    f.rock = f.rock | bare | pool
    return c


def slope_at(x, z):
    d = 28
    return np.hypot(survey(_H, x + d, z) - survey(_H, x - d, z), survey(_H, x, z + d) - survey(_H, x, z - d)) / (2 * d)
