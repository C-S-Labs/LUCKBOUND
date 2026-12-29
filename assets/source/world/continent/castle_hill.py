"""Wayhaven's castle hill: where each layer stands and how the land is cut for it. build_land.py shapes the land with cut(),
tools/build_world_plan.py places the outline with the same numbers, so walls always stand on their own edge.

Layout agreed with the owner on 2026-12-24, the castle's own on 2026-12-28: docs/world/WORLD_FRAMEWORK.md, "The layered city".
Roblox X, Z in studs. Angles are in degrees: 0 faces the plaza, positive turns towards the side the bridge fort is on.

The castle is stacked: three levels in front, each held up by the wall of the next, and a high plateau behind that ends in a sheer
drop. A blade of rock, the prow, splits the front. The way up crosses under it twice, so it runs the whole front for every level.
Places in the castle are (across, along) from the middle of the hill: across towards SIDE, along towards UP, away from the plaza.
"""
import math

import numpy as np

from land_tools import noise, ramp

PLAZA, HILL = np.array([-496.0, 816.0]), np.array([-60.0, 1300.0])
UP = (HILL - PLAZA) / np.hypot(*(HILL - PLAZA))  # from the plaza to the castle
SIDE = np.array([-UP[1], UP[0]])
CROWN = HILL + UP * 100  # the keep stands at the back of the hill
BED, WATER = 246, 252
RAISE = 24  # how far the inner kingdom stands over the outer town: the upper city's ground and everything behind it
LIFT = 44  # from one level of the castle to the next
OUTER_Y, FORT_Y = 312 + RAISE, 296 + RAISE
INNER_Y, ROYAL_Y, CROWN_Y = (OUTER_Y + LIFT * k for k in (1, 2, 3))
WALL_R, ARM = 446, 62  # the upper wall: its radius, and the angle at which its two arms run back to the chasm
SCAR_R = 524  # the Scar: bare ground from the cliff out to here, where nothing may be built
ROCK, BANK = 224, 284  # radius of the castle's level top, and of the chasm's outer bank
CROWN_R = 87  # radius of the keep's own base
WALL = 214  # radius of the outer wall's middle, on whichever level it stands
# Edges of the second and third level. Behind the hill's middle they run out past the rock, so there the rock's own edge is theirs.
INNER_EDGE = [(-14, -160), (-104, -112), (-166, 20), (-240, 26), (-240, 240), (240, 240), (240, 44), (156, 30), (150, -10), (100, -127), (14, -160)]
ROYAL_EDGE = [(-20, -94), (-64, -72), (-118, 10), (-122, 32), (-240, 40), (-240, 240), (240, 240), (240, 58), (134, 44), (126, 30), (38, -98), (20, -106)]
INNER_WALLS, ROYAL_WALLS = (0, 1, 2, 6, 7, 8, 9), (0, 1, 2, 3, 7, 8, 9, 10)  # the edges above that need a wall of their own: edge k runs from corner k to k + 1
# The prow's plan, from the keep to its tip, as (along, half its width). It stands on the levels it crosses; its top is a court level with the keep.
PROW = [(-4, 44), (-82, 44), (-110, 22), (-162, 17), (-206, 13), (-226, 9), (-262, 0.4)]
TUNNELS = [(-187, OUTER_Y), (-137, INNER_Y)]  # where the way up goes through it: along, and the floor it is on
# The ramps: foot and top on their middle line, their half width, the two heights.
RAMP_LOW = ((-120.3, -114.7), (-169.3, -7.5), 10, OUTER_Y, INNER_Y)
RAMP_HIGH = ((52.6, -100.5), (119.4, -3.3), 10, INNER_Y, ROYAL_Y)
GATE_LOW, GATE_HIGH = ((-160.8, 8.6), (-0.905, -0.425)), ((117.5, 17.6), (0.824, -0.567))  # each: where it stands in the wall, which way it faces
# What stands on each level: kind, name, (across, along), the way its door faces, floor, size.
WARDS = [("craft", "Royal armoury", (-73.3, -152.2), (-0.471, -0.882), OUTER_Y, (46, 26, 24)), ("guard", "Barracks", (134.9, -103.9), (0.92, -0.393), OUTER_Y, (52, 30, 24)),
         ("guard", "Wardens' hall", (154.9, -57.0), (0.92, -0.393), OUTER_Y, (46, 34, 24)), ("store", "Mounts and skiffs", (177.0, -4.0), (1.0, 0.0), OUTER_Y, (56, 24, 24)),
         ("craft", "Royal smith", (-62.9, -94.9), (-0.447, -0.894), INNER_Y, (46, 26, 24)), ("faith", "Fate shrine", (-78.0, 4.0), (-0.8, -0.6), ROYAL_Y, (40, 54, 26)),
         ("home", "Guest rooms", (-169.9, 75.7), (0.914, -0.407), ROYAL_Y, (46, 32, 24)), ("home", "Royal rooms", (-133.8, 129.2), (0.719, -0.695), ROYAL_Y, (52, 36, 24)),
         ("store", "Granary", (164.2, 87.3), (-0.883, -0.469), ROYAL_Y, (46, 26, 24)), ("store", "Storehouse", (124.5, 138.2), (-0.669, -0.743), ROYAL_Y, (46, 24, 24))]
# Towers: kind, (across, along), floor it rises from, size. GREAT and CLAW hold a crystal under a hanging roof, DRUM is blunt and toothed.
TOWERS = [("GREAT", (-210, 31), OUTER_Y, 1), ("GREAT", (210, 48), OUTER_Y, 1), ("GREAT", (-120, 12), INNER_Y, 0.88), ("CLAW", (-186.2, -107.5), OUTER_Y, 1), ("CLAW", (190.7, -99.2), OUTER_Y, 1),
          ("CLAW", (-151.3, 151.3), ROYAL_Y, 1), ("CLAW", (0, 214), ROYAL_Y, 1), ("CLAW", (151.3, 151.3), ROYAL_Y, 1), ("DRUM", (-104, -112), OUTER_Y, 1), ("DRUM", (94, -127), OUTER_Y, 0.85),
          ("DRUM", (156, 30), OUTER_Y, 0.9), ("DRUM", (-112, -182.5), OUTER_Y, 0.8), ("DRUM", (134, 46), INNER_Y, 0.9)]
FORT_AT, FORT_R, FORT_GAP = 30, 32, 74  # the bridge fort's angle, the radius of its top, and of the chasm round it


def spot(middle, radius, angle):
    a = math.radians(angle)
    return middle - UP * radius * math.cos(a) + SIDE * radius * math.sin(a)


def plan(p):
    """A place in the castle, (across, along) from the hill's middle, in the world."""
    return HILL + SIDE * p[0] + UP * p[1]


def local(x, z):
    """The other way round: across and along."""
    dx, dz = x - HILL[0], z - HILL[1]
    return dx * SIDE[0] + dz * SIDE[1], dx * UP[0] + dz * UP[1]


def within(edge, a, b):
    """How far inside an outline a place is, negative outside."""
    hit, far = np.zeros(np.shape(a), bool), np.full(np.shape(a), 1e9)
    for (p, q), (r, s) in zip(edge, edge[1:] + edge[:1]):
        t = np.clip(((a - p) * (r - p) + (b - q) * (s - q)) / ((r - p) ** 2 + (s - q) ** 2), 0, 1)
        far = np.minimum(far, np.hypot(a - p - t * (r - p), b - q - t * (s - q)))
        if q != s:
            hit ^= ((q > b) != (s > b)) & (a < (r - p) * (b - q) / (s - q) + p)
    return np.where(hit, far, -far)


FORT = spot(HILL, 286, FORT_AT)
LIFTS = spot(HILL, 384, 28), plan((117, -46))  # the two pads of light: in the bare ground outside, and on the second level
YARD = plan((88, -104)), (0.393, 0.92)  # the training yard's middle, and the way it runs
_out = (FORT - HILL) / np.hypot(*(FORT - HILL))
_along = np.array([_out[1], -_out[0]])
_along = _along if _along @ (spot(HILL, 286, 0) - FORT) > 0 else -_along
ENTRY = _out * math.cos(math.radians(62)) + _along * math.sin(math.radians(62))  # from the fort to where its first bridge starts

GATE = spot(HILL, 446, 0)  # into the upper city, on the line from the plaza to the keep
STAIR = FORT + ENTRY * 142  # foot of the stair to the bridge fort
FOOT = spot(HILL, 446 + 82, 0)  # of the causeway: straight out from the gate
# Plaza, avenue, causeway and gate lie on one line that ends at the prow and the keep, so the way to the castle is seen from the first step.
KINGS_ROAD = [PLAZA, PLAZA + UP * 62, PLAZA + UP * 92, FOOT, GATE, spot(HILL, 408, 4), STAIR]
PARADE = spot(HILL, 372, 6)
ROAD_HALF, PARADE_HALF = 20, (70, 30)
KINGS_HALF = (34, 34, 34, ROAD_HALF, ROAD_HALF, ROAD_HALF)  # half the width of each leg: the avenue is wider than the causeway it leads to

# The lower town's wall goes round everything: the town, the upper city and the castle.
BREACH = np.array([-192.0, 1760.0])  # dungeon spot V2: the wall keeps 60 studs away from its mouth


def _outline():
    """The wall's middle line, closed, a point every 19 studs or so: round the town, and round the castle with fields at its sides."""
    town = PLAZA - UP * 60
    points = [town + (UP * math.cos(a) + SIDE * math.sin(a)) * (345 + 34 * math.sin(2 * a + math.radians(40)) + 22 * math.sin(3 * a)) for a in np.radians(np.arange(0, 360, 3))]
    for a in range(-180, 180, 3):
        t = min(max((abs(a) - 72) / 36, 0), 1)
        points.append(spot(HILL, 566 - (566 - 414) * t * t * (3 - 2 * t), a))
    points = sorted(map(tuple, points))
    hull = []
    for row in (points, points[::-1]):  # the string round all of them
        half = []
        for p in row:
            while len(half) > 1 and (half[-1][0] - half[-2][0]) * (p[1] - half[-2][1]) - (half[-1][1] - half[-2][1]) * (p[0] - half[-2][0]) <= 0:
                half.pop()
            half.append(p)
        hull += half[:-1]
    ring_ = np.array(hull + hull[:1])
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(ring_, axis=0).T))]
    out = np.array([[np.interp(t, far, ring_[:, k]) for k in (0, 1)] for t in np.linspace(0, far[-1], round(far[-1] / 19) + 1)[:-1]])
    out = sum(np.roll(out, k, 0) for k in range(-3, 4)) / 7  # no hard corner
    assert np.hypot(*(out - BREACH).T).min() > 60
    return out


OUTLINE = _outline()
# The ground the wall stands on, at even steps along it from OUTLINE[0]: the land there is graded, so no piece stands far above the next.
WALL_GROUND = [232, 233, 241, 244, 240, 237, 235, 236, 244, 253, 251, 242, 247, 256, 254, 246, 242, 234, 225, 221, 228, 237, 247, 255,
               262, 262, 256, 251, 250, 255, 262, 270, 280, 289, 294, 295, 296, 299, 293, 284, 276, 269, 263, 258, 253, 248, 248, 254,
               259, 257, 250, 240]
RING_HALF = 10
_half_ring = [(488, 66), (486, 78), (430, 90), (366, 102), (325, 115), *((312, a) for a in range(126, 181, 6))]
RING_ROAD = [spot(HILL, r, a) for r, a in _half_ring] + [spot(HILL, r, -a) for r, a in _half_ring[-2::-1]]  # from the Scar round the back of the chasm to the Scar
FIELD_GATES = [min(OUTLINE, key=lambda p, a=a: np.hypot(*(p - spot(HILL, 480, a)))) for a in (-101, 101)]  # out to the country at both sides


def _spurs():
    """From the ring road to the field gates: each comes in square to its wall. First the two legs that end in a gate, then the two that lead there."""
    line, last, first = np.array([p + (q - p) * t for p, q in zip(RING_ROAD[:-1], RING_ROAD[1:]) for t in np.arange(0, 1, 0.1)]), [], []
    for g in FIELD_GATES:
        k = int(np.hypot(*(OUTLINE - g).T).argmin())
        way = OUTLINE[(k + 2) % len(OUTLINE)] - OUTLINE[k - 2]
        n = np.array((way[1], -way[0])) / np.hypot(*way)
        n = n if n @ (g - HILL) < 0 else -n  # into the town
        inner = g + n * 34
        last.append((inner, g)), first.append((min(line, key=lambda p, i=inner: np.hypot(*(p - i))), inner))
    return last + first


SPURS = _spurs()
RING_GROUND = [261, 263, 266, 269, 272, 275, 278, 282, 285, 288, 291, 295, 297, 299, 300, 301, 301, 299, 297, 296, 294, 292, 289, 286,
               284, 280, 277, 275, 273, 271, 270, 270, 270, 270, 271, 272, 273, 273, 274, 274, 274, 275, 275, 275, 274, 272, 270, 267,
               264, 261, 258, 254, 251, 248, 244, 241, 238, 236, 236, 238, 241, 245, 247, 249]  # the same for the ring road, at even steps from its first point to its last


def above(x, z):
    """How far inside the cliff's edge a point is, negative outside. The edge runs under the upper wall, which hides it."""
    dx, dz = x - HILL[0], z - HILL[1]
    ahead, across = -(dx * UP[0] + dz * UP[1]), np.abs(dx * SIDE[0] + dz * SIDE[1])
    return np.minimum(WALL_R + 4 - np.hypot(dx, dz), ahead * math.sin(math.radians(ARM)) - across * math.cos(math.radians(ARM)) + 4)


def scar(x, z):
    """How far inside the Scar a point is, negative outside."""
    dx, dz = x - HILL[0], z - HILL[1]
    ahead, across = -(dx * UP[0] + dz * UP[1]), np.abs(dx * SIDE[0] + dz * SIDE[1])
    r = np.hypot(dx, dz)
    return np.minimum(np.minimum(np.minimum(SCAR_R - r, r - BANK), -above(x, z)), ahead * math.sin(math.radians(ARM + 6)) - across * math.cos(math.radians(ARM + 6)))


def in_town(x, z, where=False):
    """How far inside the lower town's wall a point is, negative outside. With where also how far along the wall the nearest spot is, from 0 to 1."""
    shape_, a, b = np.shape(x + z), *(np.ravel(v).astype(float) for v in np.broadcast_arrays(x, z))
    (p, q), (r, s) = OUTLINE.T, np.roll(OUTLINE, -1, 0).T
    out, spots = np.empty(len(a)), np.empty(len(a))
    for k in range(0, len(a), 4000):  # all edges at once, a few thousand points at a time
        u, v = a[k:k + 4000, None], b[k:k + 4000, None]
        t = np.clip(((u - p) * (r - p) + (v - q) * (s - q)) / ((r - p) ** 2 + (s - q) ** 2), 0, 1)
        gap = (u - p - t * (r - p)) ** 2 + (v - q - t * (s - q)) ** 2
        best = gap.argmin(1)
        far, spots[k:k + 4000] = np.sqrt(gap.min(1)), (best + t[np.arange(len(best)), best]) / len(p)
        cross = ((q > v) != (s > v)) & (u < (r - p) * (v - q) / np.where(s == q, 1, s - q) + p)
        out[k:k + 4000] = np.where(cross.sum(1) % 2 == 1, far, -far)
    if where:
        return out.reshape(shape_), spots.reshape(shape_)
    return out.reshape(shape_) if shape_ else float(out[0])


def off_way(x, z):
    """Distance past the edge of the King's road, the ring road, the plaza and the parade ground; negative on them."""
    out = np.hypot(x - PLAZA[0], z - PLAZA[1]) - 58
    legs = [*zip(KINGS_ROAD[:-1], KINGS_ROAD[1:], KINGS_HALF), *((p, q, RING_HALF) for p, q in [*zip(RING_ROAD[:-1], RING_ROAD[1:]), *SPURS])]
    for p, q, half in legs:
        d = q - p
        t = np.clip(((x - p[0]) * d[0] + (z - p[1]) * d[1]) / (d @ d), 0, 1)
        out = np.minimum(out, np.hypot(x - p[0] - t * d[0], z - p[1] - t * d[1]) - half)
    along, up = (x - PARADE[0]) * SIDE[0] + (z - PARADE[1]) * SIDE[1], (x - PARADE[0]) * UP[0] + (z - PARADE[1]) * UP[1]
    return np.minimum(out, np.maximum(np.abs(along) - PARADE_HALF[0], np.abs(up) - PARADE_HALF[1]))


def paved(x, z):
    """Where no grass grows: the ways above, the wards, the fort and the chasm."""
    return (off_way(x, z) < 2) | (scar(x, z) > 0) | (np.hypot(x - HILL[0], z - HILL[1]) < BANK) | (np.hypot(x - FORT[0], z - FORT[1]) < FORT_GAP)


def cut(x, z, land):
    """The land with the upper city lifted onto its cliff, the chasm, the castle rock with its three levels, and the fort's own rock."""
    (x0, z0), (x1, z1) = OUTLINE.min(0) - 60, OUTLINE.max(0) + 60
    if x.max() < x0 or x.min() > x1 or z.max() < z0 or z.min() > z1:
        return land
    past, spots = in_town(x, z, True)
    level = np.interp(spots * len(WALL_GROUND), np.arange(len(WALL_GROUND) + 1), WALL_GROUND + WALL_GROUND[:1])
    land = land + (level - land) * (1 - ramp((np.abs(past) - 12) / 42))
    far, level, along = np.full(np.shape(land), np.inf), np.zeros(np.shape(land)), 0.0
    whole = sum(np.hypot(*(q - p)) for p, q in zip(RING_ROAD[:-1], RING_ROAD[1:]))
    for p, q in zip(RING_ROAD[:-1], RING_ROAD[1:]):
        d, long = q - p, np.hypot(*(q - p))
        t = np.clip(((x - p[0]) * d[0] + (z - p[1]) * d[1]) / long ** 2, 0, 1)
        off = np.hypot(x - p[0] - t * d[0], z - p[1] - t * d[1])
        level = np.where(off < far, np.interp((along + t * long) / whole, np.linspace(0, 1, len(RING_GROUND)), RING_GROUND), level)
        far, along = np.minimum(far, off), along + long
    land = land + (level - land) * (1 - ramp((far - RING_HALF - 3) / 34))
    land = land + RAISE * np.clip(above(x, z) / 2 + 0.5, 0, 1)
    r, fort = np.hypot(x - HILL[0], z - HILL[1]), np.hypot(x - FORT[0], z - FORT[1])
    crown, place = np.hypot(x - CROWN[0], z - CROWN[1]), local(x, z)
    inner, royal = within(INNER_EDGE, *place), within(ROYAL_EDGE, *place)
    rough = noise(x, z, 40, 211.0) * 7 + noise(x, z, 17, 223.0) * 3
    past = np.minimum(r - BANK, fort - FORT_GAP) + rough
    out = BED + (land - BED) * np.clip(1 + past / 10, 0, 1)
    top = OUTER_Y + LIFT * (np.clip((inner + 1) / 5, 0, 1) + np.clip((royal + 1) / 5, 0, 1))  # each step lies behind the wall that hides it
    top = np.maximum(top, np.where(crown < CROWN_R + 5, ROYAL_Y + LIFT * np.clip((CROWN_R + 5 - crown) / 10, 0, 1), 0))
    out = np.maximum(out, BED + (top - BED) * np.clip((ROCK + 12 - r + rough * 0.5) / 12, 0, 1))
    out = np.maximum(out, BED + (FORT_Y - BED) * np.clip((FORT_R + 10 - fort) / 10, 0, 1))
    return np.where(past < 0, out, land)


def edges():
    """Points along every edge above, so the land mesh follows them closely."""
    out = []
    for middle, radii in ((HILL, (ROCK, ROCK + 12, BANK - 10, BANK)), (CROWN, (CROWN_R - 5, CROWN_R + 5)),
                          (FORT, (FORT_R, FORT_R + 10, FORT_GAP - 10, FORT_GAP))):
        for radius in radii:
            count = round(2 * math.pi * radius / 12)
            for k in range(count):
                p = middle + radius * np.array([math.cos(2 * math.pi * k / count), math.sin(2 * math.pi * k / count)])
                near, far = np.hypot(*(p - FORT)), np.hypot(*(p - HILL))
                if (middle is HILL and radius > ROCK + 12 and near < FORT_GAP) or (middle is FORT and radius > FORT_R + 10 and far < BANK):
                    continue
                out.append(tuple(p))
    for edge, walls in ((INNER_EDGE, INNER_WALLS), (ROYAL_EDGE, ROYAL_WALLS)):  # both lips of every step in the castle
        for k in walls:
            a, b = np.array(edge[k], float), np.array(edge[(k + 1) % len(edge)], float)
            long, way = np.hypot(*(b - a)), (b - a) / np.hypot(*(b - a))
            for d in (-1, 4):
                out += [tuple(p) for p in (plan(a + way * t + np.array([-way[1], way[0]]) * d * (1 if within(edge, *((a + b) / 2 + np.array([-way[1], way[0]]))) > 0 else -1))
                                           for t in np.arange(0, long, 8)) if np.hypot(*(p - HILL)) < ROCK]
    for d in (2.6, 5.4):  # both lips of the cliff
        out += [tuple(spot(HILL, WALL_R + d, a)) for a in np.arange(-ARM, ARM + 0.1, 1.2)]
        for side in (-1, 1):
            turn_ = SIDE * math.cos(math.radians(ARM)) * side + UP * math.sin(math.radians(ARM))
            out += [tuple(spot(HILL, r, side * ARM) + turn_ * d) for r in np.arange(BANK - 6, WALL_R + 4, 8)]
    near = np.array([(x, z) for x in np.arange(-640, 500, 5.0) for z in np.arange(750, 1800, 5.0)])
    return out + [tuple(p) for p in near[np.abs(off_way(*near.T)) < 2.5]]


def touched(x, z):
    """How far the castle has got into the ground, from 0 to 1: nothing outside the lower wall, strongest at the moat, and in drifts rather than in rings."""
    near = ramp((860 - np.hypot(x - HILL[0], z - HILL[1])) / 480)
    drift = noise(x, z, 60, 307.0) * 0.55 + noise(x, z, 23, 311.0) * 0.25
    return np.clip(near * (1 + drift) + 0.12 * drift, 0, 1) * ramp(in_town(x, z) / 26)


def touch(x, z, col):
    """Grass where the castle has got into it: dusk green, then slate, then a deep violet. Bare soil inside the wall is
    dark too, like the stone of the houses on it."""
    t, green = touched(x, z), ramp((col[:, 1] - np.maximum(col[:, 0], col[:, 2]) + 0.01) / 0.07)
    light = np.clip(col.mean(1) / 0.36, 0.75, 1.25)[:, None]
    stops = np.array([[0.26, 0.34, 0.27], [0.25, 0.28, 0.30], [0.24, 0.24, 0.32], [0.28, 0.24, 0.37]])
    new = np.stack([np.interp(t, (0.1, 0.4, 0.7, 1.0), stops[:, k]) for k in range(3)], 1) * light
    col = col + (new - col) * (green * ramp(t / 0.3))[:, None]
    soil = (1 - green) * ramp(in_town(x, z) / 12) * 0.85
    dirt = np.array([0.40, 0.355, 0.385]) * (1 - t[:, None]) + np.array([0.31, 0.285, 0.355]) * t[:, None]  # cooler and darker near the castle
    return col + (dirt * light - col) * soil[:, None]


def tint(x, z, steep, col):
    """Pale paving on the wards, dusk stone on the ways, dark stone in the chasm."""
    r, fort = np.hypot(x - HILL[0], z - HILL[1]), np.hypot(x - FORT[0], z - FORT[1])
    level = ((r < ROCK + 2) | (fort < FORT_R + 2)) & (steep > 0.8)
    deep = ~level & (np.minimum(r - BANK, fort - FORT_GAP) < 2)
    bare = ramp(scar(x, z) / 14)[:, None]
    col = touch(x, z, col)
    col = col * (1 - bare) + np.array([0.29, 0.25, 0.24]) * bare
    col = np.where(((off_way(x, z) < 0) & (scar(x, z) < 0))[:, None], np.array([0.50, 0.455, 0.475]), col)
    col = np.where(level[:, None], np.array([0.70, 0.66, 0.76]), col)
    shade = ramp((steep - 0.3) / 0.6)[:, None]
    return np.where(deep[:, None], np.array([0.46, 0.42, 0.55]) * (1 - shade) + np.array([0.36, 0.40, 0.50]) * shade, col)
