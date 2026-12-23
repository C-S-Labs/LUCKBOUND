"""Frostveil: how its land is shaped and coloured. Read by build_land.py; tools are in land_tools.py."""
import numpy as np
from land_tools import crest, drift, ledges, noise, ramp, rgb, rock, roll, strata  # noqa: F401
from land_tools import paint as paint_standard

# Open ground, its second tone, rock, darker rock layer.
PALETTE = (0xE3EDF4, 0xC9DDEA, 0x7B88A3, 0x5F6B86)
BEACH, ROAD, SUMMIT = 0xD2B47C, 0xB9B4AC, 0xEDF4FA
ICE = 0x9CC6DE

# Review pictures: Roblox camera position, then target.
VIEWS = {
    "far": ((-900, 620, -2300), (700, 620, -5200)),
    "town": ((-770, 545, -4040), (300, 610, -4300)),
    "valley": ((900, 560, -3300), (-500, 640, -5200)),
    "above": ((-300, 4300, -900), (-300, 300, -4700)),
}


def relief(g):
    """Height of the ground at each point. Must depend only on position, so neighbouring tiles agree."""
    # Wind drifts, broken into fields.
    field = np.clip(0.55 + noise(g.x, g.z, 460, 9.9) * 1.3, 0, 1)
    snow = roll(g.x, g.z) * 0.55 + (drift(g.x, g.z) - 0.5) * 13 * field
    return rock(g) + snow * (1 - g.rocky)


def paint(f):
    # Snow clings to steeper faces the higher it lies, thins to blue ice where it steepens, and leaves old ice in gullies.
    c = paint_standard(f, PALETTE, 0.70 - 0.16 * ramp((f.h - 700) / 500))
    c[~f.rock & (f.up < 0.84)] = rgb(PALETTE[1])
    c[f.rock & (noise(f.x, f.z, 120, 27.0) > 0.30) & (f.up > 0.42)] = rgb(ICE)
    c[~f.rock & (f.h > 860 + noise(f.x, f.z, 60, 3.1) * 180)] = rgb(SUMMIT)
    return c
