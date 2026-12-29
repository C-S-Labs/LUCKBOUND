"""Wayhaven's castle hill: where each layer stands and how the land is cut for it. build_land.py shapes the land with cut(),
tools/build_world_plan.py places the outline with the same numbers, so walls always stand on their own edge.

Layout agreed with the owner on 2026-12-24: docs/world/WORLD_FRAMEWORK.md, "The layered city". Roblox X, Z in studs.
Angles are in degrees: 0 faces the plaza, positive turns towards the side the bridge fort is on.
"""
import math

import numpy as np

from land_tools import noise, ramp

PLAZA, HILL = np.array([-496.0, 816.0]), np.array([-60.0, 1300.0])
UP = (HILL - PLAZA) / np.hypot(*(HILL - PLAZA))  # from the plaza to the castle
SIDE = np.array([-UP[1], UP[0]])
INNER, CROWN = HILL + UP * 34, HILL + UP * 56  # the upper wards step back from the town
BED, WATER = 246, 252
RAISE = 24  # how far the inner kingdom stands over the outer town: the upper city's ground and everything behind it
OUTER_Y, FORT_Y, INNER_Y, CROWN_Y = (y + RAISE for y in (312, 296, 346, 372))
WALL_R, ARM = 446, 62  # the upper wall: its radius, and the angle at which its two arms run back to the chasm
SCAR_R = 524  # the Scar: bare ground from the cliff out to here, where nothing may be built
ROCK, BANK = 224, 284  # radius of the castle's level top, and of the chasm's outer bank
INNER_R, CROWN_R = 146, 87  # radius of the wall that holds up each upper ward
FORT_AT, FORT_R, FORT_GAP = 30, 32, 74  # the bridge fort's angle, the radius of its top, and of the chasm round it


def spot(middle, radius, angle):
    a = math.radians(angle)
    return middle - UP * radius * math.cos(a) + SIDE * radius * math.sin(a)


FORT = spot(HILL, 286, FORT_AT)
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
    inner, crown = np.hypot(x - INNER[0], z - INNER[1]), np.hypot(x - CROWN[0], z - CROWN[1])
    rough = noise(x, z, 40, 211.0) * 7 + noise(x, z, 17, 223.0) * 3
    past = np.minimum(r - BANK, fort - FORT_GAP) + rough
    out = BED + (land - BED) * np.clip(1 + past / 10, 0, 1)
    out = np.maximum(out, BED + (OUTER_Y - BED) * np.clip((ROCK + 12 - r + rough * 0.5) / 12, 0, 1))
    out = np.maximum(out, BED + (FORT_Y - BED) * np.clip((FORT_R + 10 - fort) / 10, 0, 1))
    out = np.where(r < ROCK, OUTER_Y + (INNER_Y - OUTER_Y) * np.clip((INNER_R + 4 - inner) / 10, 0, 1), out)
    out = np.where(inner < INNER_R - 6, INNER_Y + (CROWN_Y - INNER_Y) * np.clip((CROWN_R + 5 - crown) / 10, 0, 1), out)
    return np.where(past < 0, out, land)


def edges():
    """Points along every edge above, so the land mesh follows them closely."""
    out = []
    for middle, radii in ((HILL, (ROCK, ROCK + 12, BANK - 10, BANK)), (INNER, (INNER_R - 6, INNER_R + 4)), (CROWN, (CROWN_R - 5, CROWN_R + 5)),
                          (FORT, (FORT_R, FORT_R + 10, FORT_GAP - 10, FORT_GAP))):
        for radius in radii:
            count = round(2 * math.pi * radius / 12)
            for k in range(count):
                p = middle + radius * np.array([math.cos(2 * math.pi * k / count), math.sin(2 * math.pi * k / count)])
                near, far = np.hypot(*(p - FORT)), np.hypot(*(p - HILL))
                if (middle is HILL and radius > ROCK + 12 and near < FORT_GAP) or (middle is FORT and radius > FORT_R + 10 and far < BANK):
                    continue
                out.append(tuple(p))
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
