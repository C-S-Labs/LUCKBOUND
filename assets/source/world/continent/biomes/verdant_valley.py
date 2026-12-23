"""Verdant Valley: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, drift, ledges, noise, ramp, rgb, rock, roll, strata  # noqa: F401
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x8EB356, 0x84AA50, 0x8D877A, 0x746D62)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xC9A970, 0xEDF4FA

# Review pictures: Roblox camera position, then target.
VIEWS = {
}


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    return rock(g) + roll(g.x, g.z) * (1 - g.rocky)


def paint(f):
    c = paint_standard(f, PALETTE)
    c[~f.rock & (f.h > 860 + noise(f.x, f.z, 60, 3.1) * 180)] = rgb(SUMMIT)
    return c
