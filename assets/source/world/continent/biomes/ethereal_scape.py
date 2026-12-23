"""Ethereal Scape: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, drift, ledges, noise, ramp, rgb, rock, roll, strata  # noqa: F401
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0x94B7A3, 0x9DBEAC, 0x928DA2, 0x77718C)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xC9A970, 0xEDF4FA

# Review pictures: Roblox camera position, then target.
VIEWS = {
}


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    h, r = rock(g), roll(g.x, g.z)
    f = ((h + r) / 16) % 1  # cloud terraces
    return h + (r + (ramp((f - 0.5) / 0.5) - f) * 13) * (1 - g.rocky)


def paint(f):
    c = paint_standard(f, PALETTE)
    c[~f.rock & (f.h > 860 + noise(f.x, f.z, 60, 3.1) * 180)] = rgb(SUMMIT)
    return c
