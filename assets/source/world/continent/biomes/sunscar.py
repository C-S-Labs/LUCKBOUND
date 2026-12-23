"""Sunscar: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, drift, ledges, noise, ramp, rgb, rock, roll, strata  # noqa: F401
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0xC48A46, 0xCD9652, 0xA8683E, 0xC98F5C)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xC9A970, 0xEDF4FA

# Review pictures: Roblox camera position, then target.
VIEWS = {
}


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    field = np.clip(0.55 + noise(g.x, g.z, 460, 9.9) * 1.3, 0, 1)
    dune = roll(g.x, g.z) * 0.5 + (drift(g.x, g.z) - 0.5) * 22 * field
    return rock(g) + dune * (1 - g.rocky)


def paint(f):
    c = paint_standard(f, PALETTE)
    c[~f.rock & (f.h > 860 + noise(f.x, f.z, 60, 3.1) * 180)] = rgb(SUMMIT)
    return c
