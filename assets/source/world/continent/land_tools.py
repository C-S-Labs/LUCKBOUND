"""Shared shape tools for the continent land. Used by build_land.py and every file in biomes/. All arrays, Roblox axes."""
import math
import numpy as np


def noise(x, z, size, seed):
    """Gradient noise, about -0.7 to 0.7."""
    x, z = x / size + seed * 17.13, z / size - seed * 9.71
    i, j = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
    a, b = x - i, z - j

    def corner(di, dj):
        n = ((i + di) * 374761393 + (j + dj) * 668265263 + int(seed * 1000) * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
        angle = ((n ^ (n >> 16)) & 0xFFFF) / 65536 * 2 * math.pi
        return np.cos(angle) * (a - di) + np.sin(angle) * (b - dj)
    fa, fb = a ** 3 * (a * (a * 6 - 15) + 10), b ** 3 * (b * (b * 6 - 15) + 10)
    return (corner(0, 0) * (1 - fa) + corner(1, 0) * fa) * (1 - fb) + (corner(0, 1) * (1 - fa) + corner(1, 1) * fa) * fb


def ramp(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def crest(x, z, size, seed):
    """1 along a sharp ridge line, 0 in the gully between ridges."""
    return 1 - np.minimum(1, np.abs(noise(x, z, size, seed)) * 2.6)


def strata(x, z, tilt=(0.11, -0.07), bend=130):
    """How far the rock layers are tilted and bent here. Use the same call for ledges and for their colour bands."""
    return x * tilt[0] + z * tilt[1] + noise(x, z, 420, 12.4) * bend + noise(x, z, 120, 15.8) * bend * 0.2


def roll(x, z):
    """Gentle hills, about 10 studs either way."""
    return noise(x, z, 190, 14.2) * 15 + noise(x, z, 64, 3.3) * 5


def drift(x, z, spacing=150, wander=260, back=0.72):
    """0 to 1 wind ridges: a long back and a short lee side."""
    f = ((x * 0.62 + z * 0.78 + noise(x, z, 330, 5.1) * wander) / spacing) % 1
    return np.where(f < back, f / back, (1 - f) / (1 - back))


def ledges(h, x, z, band=46, sharp=0.46, bend=None):
    """Offset that turns a slope into rock faces and shelves, each band studs tall."""
    band = band + band * 0.3 * noise(x, z, 700, 3.7)
    f = ((h + (strata(x, z) if bend is None else bend)) / band) % 1
    return (ramp((f - sharp) / 0.5) - f) * band


class Spot:
    """The ground under a batch of points: x, z, base (surveyed height), steep (0 flat to 1 cliff), rocky (0 to 1, also
    high ground), tall (rock features grow with height), wx and wz (x and z, bent, so ridges are never straight)."""

    def __init__(self, x, z, base, slope):
        self.x, self.z, self.base, self.slope = x, z, base, slope
        self.steep = ramp((slope - 0.36) / 0.42)
        self.rocky = np.maximum(self.steep, ramp((base - 460) / 420) * 0.65)
        self.tall = 0.45 + 0.55 * ramp(base / 800)
        self.wx, self.wz = x + noise(x, z, 260, 2.2) * 110, z + noise(x, z, 260, 6.6) * 110


def rock(g, broad=165, middle=74, small=20, band=46, ledge=0.9):
    """The standard cliff: buttresses and gullies down the face, then ledges that fade in and out. Returns a height."""
    ridge = (crest(g.wx, g.wz, 380, 11.3) - 0.5) * broad + (crest(g.wx, g.wz, 165, 4.9) - 0.5) * middle + (crest(g.x, g.z, 74, 8.1) - 0.5) * small
    h = g.base + g.rocky * g.tall * ridge
    return h + ledges(h, g.x, g.z, band) * g.steep * ledge * ramp(0.6 + noise(g.x, g.z, 260, 21.0) * 2)


def rgb(c):
    return np.array([c >> 16, c >> 8 & 255, c & 255]) / 255


class Faces:
    """The faces a biome paints: x, z, h (centre), up (1 flat, 0 vertical), rock (mask)."""

    def __init__(self, x, z, h, up):
        self.x, self.z, self.h, self.up = x, z, h, up


def layers(f, thick=58):
    """Mask of the darker rock layers, following strata()."""
    return (np.floor((f.h + strata(f.x, f.z)) / thick) % 3 == 0) & (noise(f.x, f.z, 230, 33.0) > -0.18)


def paint(f, palette, steep=0.76):
    """Standard colouring: two ground tones, rock with darker layers. Sets f.rock. Returns colours to adjust."""
    f.rock = f.up < steep
    table = np.array([rgb(c) for c in palette[:4]])
    return table[np.where(f.rock, np.where(layers(f), 3, 2), np.where(noise(f.x, f.z, 170, 5.5) > 0.1, 1, 0))]
