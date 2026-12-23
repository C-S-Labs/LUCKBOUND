"""Emberfall: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, drift, ledges, noise, ramp, rgb, rock, roll, strata  # noqa: F401
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x814737, 0x74423A, 0x5A5560, 0x46424C)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xC9A970, 0xEDF4FA

# Review pictures: Roblox camera position, then target.
VIEWS = {
}


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    # Cooled lava: raised plates with cracks between them.
    plates = roll(g.x, g.z) * 0.6 - crest(g.wx, g.wz, 130, 7.2) ** 3 * 13
    return rock(g) + plates * (1 - g.rocky)


def paint(f):
    return paint_standard(f, PALETTE)
