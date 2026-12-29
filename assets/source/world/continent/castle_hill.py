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

GATE = spot(HILL, 446, -14)  # into the upper city
STAIR = FORT + ENTRY * 142  # foot of the stair to the bridge fort
FOOT = spot(HILL, 446 + 82, -14)  # of the causeway: straight out from the gate
# The road crosses the Scar in the open, along under the wall, then turns and climbs at the gate.
KINGS_ROAD = [PLAZA, PLAZA + UP * 70 + SIDE * 8, PLAZA + UP * 140 - SIDE * 22, FOOT, GATE, spot(HILL, 412, -11), STAIR]
PARADE = spot(HILL, 372, 6)
ROAD_HALF, PARADE_HALF = 20, (70, 30)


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


def off_way(x, z):
    """Distance past the edge of the King's road, the plaza and the parade ground; negative on them."""
    out = np.hypot(x - PLAZA[0], z - PLAZA[1]) - 58
    for p, q in zip(KINGS_ROAD[:-1], KINGS_ROAD[1:]):
        d = q - p
        t = np.clip(((x - p[0]) * d[0] + (z - p[1]) * d[1]) / (d @ d), 0, 1)
        out = np.minimum(out, np.hypot(x - p[0] - t * d[0], z - p[1] - t * d[1]) - ROAD_HALF)
    along, up = (x - PARADE[0]) * SIDE[0] + (z - PARADE[1]) * SIDE[1], (x - PARADE[0]) * UP[0] + (z - PARADE[1]) * UP[1]
    return np.minimum(out, np.maximum(np.abs(along) - PARADE_HALF[0], np.abs(up) - PARADE_HALF[1]))


def paved(x, z):
    """Where no grass grows: the ways above, the wards, the fort and the chasm."""
    return (off_way(x, z) < 2) | (scar(x, z) > 0) | (np.hypot(x - HILL[0], z - HILL[1]) < BANK) | (np.hypot(x - FORT[0], z - FORT[1]) < FORT_GAP)


def cut(x, z, land):
    """The land with the upper city lifted onto its cliff, the chasm, the castle rock with its three levels, and the fort's own rock."""
    if x.max() < HILL[0] - 420 or x.min() > HILL[0] + 420 or z.max() < HILL[1] - 420 or z.min() > HILL[1] + 420:
        return land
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
    near = np.array([(x, z) for x in np.arange(-580, -200, 5.0) for z in np.arange(750, 1110, 5.0)])
    return out + [tuple(p) for p in near[np.abs(off_way(*near.T)) < 2.5]]


def tint(x, z, steep, col):
    """Pale paving on the wards, warm paving on the ways, dark stone in the chasm."""
    r, fort = np.hypot(x - HILL[0], z - HILL[1]), np.hypot(x - FORT[0], z - FORT[1])
    level = ((r < ROCK + 2) | (fort < FORT_R + 2)) & (steep > 0.8)
    deep = ~level & (np.minimum(r - BANK, fort - FORT_GAP) < 2)
    bare = ramp(scar(x, z) / 14)[:, None]
    col = col * (1 - bare) + np.array([0.29, 0.25, 0.24]) * bare
    col = np.where(((off_way(x, z) < 0) & (scar(x, z) < 0))[:, None], np.array([0.80, 0.71, 0.54]), col)
    col = np.where(level[:, None], np.array([0.70, 0.66, 0.76]), col)
    shade = ramp((steep - 0.3) / 0.6)[:, None]
    return np.where(deep[:, None], np.array([0.46, 0.42, 0.55]) * (1 - shade) + np.array([0.36, 0.40, 0.50]) * shade, col)
