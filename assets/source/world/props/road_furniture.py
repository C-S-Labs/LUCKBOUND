"""Lamps, waystones and signposts along the open roads, one design of each per biome.

Run: python tools/run_blender.py -b --factory-startup --python assets/source/world/props/road_furniture.py -- [--render FOLDER] [--no-export]

A signpost stands where a road meets a site, with a lamp or a waystone about every 400 studs. None stands on a road, near a
bridge or inside a site. Every light, rune, bell, flag and hanging plate is a mesh of its own. bridges.py and docks.py hang
the same lamps and lights, under the same names: a mesh called RD_* is the same in every set.
"""
import math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import Set, Shape  # noqa: E402
import build_land  # noqa: E402

EVERY, CLEAR = 400, 8  # studs between pieces, and from the road's edge
SIZE = {"LAMP": 1.25, "STONE": 1.3, "SIGN": 1.2}  # made to be read from afar

# wood and stone come in two or three tones; trim is metal, cap and rope; glow is the lamp.
LOOK = {
    "Verdant Valley": dict(code="VV", wood=(0x8A5F3C, 0x7A5234, 0x99704A), dark=0x5B3D28, stone=(0x9A9484, 0x858072), trim=0x4A4038, cap=0x6E9444, glow=0xFFD27A, flag=0xD9A441),
    "Ethereal Scape": dict(code="ES", wood=(0xB9A9C9, 0xA897BC, 0xC7B8D4), dark=0x6E6786, stone=(0xB5ADC6, 0xA097B5, 0xC3BCD1), trim=0xC49C48, cap=0x8FA9C9, glow=0xBFF3EA, flag=0x9B7FC4),
    "Frostveil": dict(code="FV", wood=(0x75604F, 0x665343, 0x836D5B), dark=0x4A3D34, stone=(0x7B88A3, 0x5F6B86), trim=0xAE9A78, cap=0xC6D3DE, glow=0x86C9E6, flag=0x3F6FA8),
    "Stormreach": dict(code="SR", wood=(0x646C7C, 0x586070, 0x707889), dark=0x2F3541, stone=(0x6A7180, 0x555C6B, 0x7A8190), trim=0x3B4352, cap=0x9A6B45, glow=0x8FE8FF, flag=0xD8B23C),
    "Emberfall": dict(code="EF", wood=(0x5A5560, 0x4E4954, 0x676170), dark=0x35313B, stone=(0x5A5560, 0x46424C, 0x67616D), trim=0x2F2B33, cap=0x7A3A2C, glow=0xFF8A3C, flag=0xC8452B),
    "Sunscar": dict(code="SS", wood=(0xD9AE72, 0xCB9C60, 0xE4BD84), dark=0x8A5A36, stone=(0xD3A265, 0xC08C50, 0xE0B67C), trim=0x2F8C8A, cap=0x3BA39C, glow=0xFFE09A, flag=0xB8432F),
    "Azure Coast": dict(code="AC", wood=(0xB79C78, 0xA58B69, 0xC6AD8A), dark=0x6E5A45, stone=(0xCDC1A4, 0xB6A98B, 0xD9CEB3), trim=0x4A7391, cap=0x3B6D94, glow=0xFFE9A8, flag=0xE0674A),
    "Hollowfen": dict(code="HF", wood=(0x75664F, 0x665943, 0x84745B), dark=0x453C2F, stone=(0x66736A, 0x55605A), trim=0x2F3A35, cap=0x5E8A4E, glow=0xD8F07A, flag=0x8C6FA0),
}


# ---------------------------------------------------------------- shared tools
def pick(tones, *key):
    """The same tone for the same key every time."""
    n = 2166136261
    for k in key:
        n = ((n ^ (int(k) & 0xFFFF)) * 16777619) & 0xFFFFFFFF
    return tones[(n >> 9) % len(tones)]


def shade(c, k):
    return sum(min(255, int((c >> b & 255) * k)) << b for b in (16, 8, 0))


def sweep(shape, rings, color):
    """Closed solid through a row of outlines with equal point counts. color(row, side) gives each face."""
    m, n = len(rings), len(rings[0])
    pts = [p for ring in rings for p in ring]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
    shades = [color(k, i) for k in range(m - 1) for i in range(n)] + [color(0, -1), color(m - 2, -1)]
    faces += [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
    p, middle = np.array(pts), np.mean(pts, axis=0)
    volume = sum(np.dot(p[f[0]] - middle, np.cross(p[f[k]] - middle, p[f[k + 1]] - middle)) for f in faces for k in range(1, len(f) - 1))
    return shape.poly(pts, faces if volume > 0 else [f[::-1] for f in faces], shades)


def paint(color):
    """One colour, a list going up the rows, or a function of (row, side), as a function."""
    if callable(color):
        return color
    return (lambda k, i: color) if isinstance(color, int) else (lambda k, i: color[k % len(color)])


def lathe(sh, at, profile, sides, color, yaw=0, lying=False):
    """Turned solid. profile is (radius, height) going up; coming back down inside makes it hollow, as a bell. lying: along X."""
    ring = [math.radians(yaw) + 2 * math.pi * k / sides for k in range(sides)]
    rings = [[(math.cos(a) * r, y, math.sin(a) * r) for a in ring] for r, y in profile]
    return sweep(sh, [[(at[0] + (y if lying else x), at[1] + (x if lying else y), at[2] + z) for x, y, z in ring] for ring in rings], paint(color))


def tube(sh, points, radius, color, sides=6):
    """Bent pole, rope or branch. radius is one number or one per point."""
    p = np.array(points, float)
    r = np.broadcast_to(radius, len(p))
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t[0], (0, 1, 0) if abs(t[0][1]) < 0.9 else (1, 0, 0))
    rings = []
    for q, d, k in zip(p, t, r):
        side = side - d * np.dot(side, d)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        rings.append([q + (side * math.cos(a) + up * math.sin(a)) * k for a in np.arange(sides) * 2 * math.pi / sides + math.pi / sides])
    return sweep(sh, rings, paint(color))


def chip(sh, centre, size, color, yaw=0, pitch=0, roll=0, bevel=0.2, top=1.0):
    """A block or board with its edges worn off."""
    w, h, d = (v / 2 for v in size)
    b = min(bevel, w * 0.6, h * 0.6, d * 0.6)
    pts = [(x * k, y, z * k) for a, c, e, k in ((w - b, h, d - b, top), (w, h - b, d, top), (w, b - h, d, 1), (w - b, -h, d - b, 1))
           for x, z in ((-a, -e), (a, -e), (a, e), (-a, e)) for y in (c,)]
    return sh.hull(sh._set(pts, centre, yaw, pitch, roll), color)


def sag(a, b, drop, n=6):
    """Points of a slack rope between a and b."""
    a, b = np.array(a, float), np.array(b, float)
    return [a + (b - a) * t - (0, drop * (1 - (2 * t - 1) ** 2), 0) for t in np.linspace(0, 1, n + 1)]


def coil(sh, at, radius, turns, thick, color, sides=10):
    """Rope wound round a post."""
    for k in range(turns):
        lathe(sh, (at[0], at[1] + k * thick * 0.92, at[2]), ((radius, 0), (radius + thick * 0.5, thick * 0.25), (radius + thick * 0.5, thick * 0.7), (radius, thick * 0.95)),
              sides, shade(color, 1 - 0.09 * (k % 2)), k * 9)


def stone_at(sh, middle, size, color, seed=0):
    """A boulder given by its middle."""
    return boulder(sh, (middle[0], middle[1] - size[1] / 2, middle[2]), size, color, seed)


def boulder(sh, at, size, color, seed=0, sides=7):
    """A full round stone standing on at; flat and wide it is a cushion of moss or snow."""
    r, (w, h, d) = np.random.default_rng(seed), size
    grow = r.uniform(0.84, 1.1, sides)
    rings = [[(at[0] + math.cos(2 * math.pi * (k + 0.4 * n) / sides) * w / 2 * q * grow[k], at[1] + h * (y + r.uniform(-0.05, 0.05) * (0 < n < 3)), at[2] + math.sin(2 * math.pi * (k + 0.4 * n) / sides) * d / 2 * q * grow[k])
              for k in range(sides)] for n, (q, y) in enumerate(((0.78, 0), (1, 0.32), (0.84, 0.76), (0.4, 1)))]
    return sweep(sh, rings, lambda k, i: shade(color, (0.9, 1, 1.06)[k] if i >= 0 else 1.06))


# ---------------------------------------------------------------- where things meet the ground
SOIL = {  # the ground's own tone there, what grows out of it, how tall
    "Verdant Valley": (0x84AA50, 0x759F4A, 1.5), "Ethereal Scape": (0x5CA180, 0x67905E, 1.4), "Frostveil": (0xC6D3DE, 0x9C8B6C, 1.3),
    "Stormreach": (0x737F53, 0x8F9163, 1.5), "Emberfall": (0x625650, 0x957848, 1.1), "Sunscar": (0xCD9652, 0xB08A4C, 1.2),
    "Azure Coast": (0x7DB362, 0xA9B26C, 1.7), "Hollowfen": (0x4A6B4C, 0x77824F, 2.1),
}
FEET = {"Verdant Valley": 0.8, "Ethereal Scape": 1.3, "Frostveil": 1.6, "Stormreach": 1.15, "Emberfall": 1.35, "Sunscar": 1.25, "Azure Coast": 1.15, "Hollowfen": 0.95}


def settle(kit, host, biome, scale, yaw=0):
    """Stones, drift and weeds round the foot of a piece. The smallest stone lies towards +X when yaw is 245."""
    kit.fit(host, footing(kit, biome), (0, 0.25, 0), yaw, scale)


# ---------------------------------------------------------------- lamps: a post, and its light as a mesh of its own
LIGHT = {  # where the light sits on its post
    "Verdant Valley": (0, 9.6, 4.3), "Ethereal Scape": (0, 9.2, 2.6), "Frostveil": (0, 7.2, 0), "Stormreach": (0, 12.5, 0),
    "Emberfall": (0, 9.5, 0), "Sunscar": (0, 9.7, 0), "Azure Coast": (0, 10.4, 0), "Hollowfen": (0, 8.9, 4.7),
}


def cage(sh, at, look, size=2.2, sides=6):
    """The metal of a hanging lantern round its middle: foot, corner bars, vented cap and ring. The light goes inside."""
    x, y, z = at
    dark, lit = look["trim"], shade(look["trim"], 1.3)
    lathe(sh, at, [(r * size, h * size) for r, h in ((0.2, -0.98), (0.34, -0.9), (0.56, -0.84), (0.56, -0.7), (0.46, -0.66))], sides, (dark, dark, lit, dark))
    lathe(sh, at, [(r * size, h * size) for r, h in ((0.5, 0.58), (0.74, 0.62), (0.74, 0.7), (0.42, 0.98), (0.26, 1.02), (0.26, 1.12), (0.34, 1.16), (0.08, 1.34))], sides, (dark, lit, dark, dark, dark, lit, dark))
    for k in range(sides):
        a = 2 * math.pi * k / sides
        c, s = math.cos(a) * size * 0.49, math.sin(a) * size * 0.49
        sh.beam((x + c, y - size * 0.7, z + s), (x + c, y + size * 0.62, z + s), size * 0.08, dark)
    ring = [(x + math.sin(a) * size * 0.17, y + size * (1.47 - math.cos(a) * 0.17), z) for a in np.linspace(0, 2 * math.pi, 7)]
    tube(sh, ring, size * 0.035, lit, 4)


def light(kit, biome):
    """The lit part alone, round its own middle. Gates, bridges and docks hang the same mesh, at any scale."""
    name = f"RD_{LOOK[biome]['code']}_LAMP_GLOW"
    if name in kit.meshes:
        return name
    glow, sh = LOOK[biome]["glow"], Shape()
    warm, pale = shade(glow, 0.86), shade(glow, 1.12)
    motion, effect = "Flicker", "Lamp"
    if biome == "Verdant Valley":
        lathe(sh, (0, 0, 0), ((0.55, -1.42), (0.86, -1.2), (0.92, 0), (0.86, 1.1), (0.5, 1.28)), 6, (warm, glow, glow, pale))
    elif biome == "Ethereal Scape":
        lathe(sh, (0, 0, 0), ((0.08, -1.3), (0.62, -0.5), (0.72, 0), (0.42, 0.62), (0.1, 1)), 8, (warm, glow, glow, pale))
        motion = "Pulse"
    elif biome == "Frostveil":
        for a, k in ((0, 1), (2.2, 0.62), (4.3, 0.5)):
            x, z = math.cos(a) * 0.62 * (k < 1), math.sin(a) * 0.62 * (k < 1)
            lathe(sh, (x, 0.5 - k * 0.5, z), ((0.05, -2.5 * k), (0.8 * k, -0.4 * k), (0.92 * k, 0.5 * k), (0.1, 1.8 * k)), 6, (warm, glow, pale), a * 20)
        motion = "Pulse"
    elif biome == "Stormreach":
        lathe(sh, (0, 0, 0), ((0.08, -1.6), (0.72, -0.5), (0.9, 0.15), (0.6, 0.8), (0.08, 1.5)), 6, (warm, glow, glow, pale))
        motion = "Pulse"
    elif biome == "Emberfall":
        for k, (x, z, r, h, c) in enumerate(((0, 0, 0.95, 5, 0xFFC25A), (1.05, 0.5, 0.72, 3.1, glow), (-1.05, -0.3, 0.78, 3.7, 0xFF7A30), (-0.3, 1.2, 0.66, 2.4, glow), (0.35, -1.15, 0.66, 2.7, 0xFF7A30), (1.5, -0.5, 0.42, 1.6, 0xFF7A30), (-1.2, 0.9, 0.4, 1.4, 0xFFC25A))):
            lean = (0.35 * (-1) ** k, 0.25 * (-1) ** (k // 2))
            tube(sh, [(x * 0.8, -0.1, z * 0.8), (x, h * 0.22, z), (x + lean[0], h * 0.55, z + lean[1]), (x + lean[0] * 0.2, h * 0.8, z), (x + lean[0] * 1.4, h, z + lean[1])],
                 (r * 0.7, r, r * 0.62, r * 0.3, 0.04), (shade(c, 0.9), c, c, pale), 6)
        effect = "Fire"
    elif biome == "Sunscar":
        lathe(sh, (0, 0, 0), ((0.7, -1), (0.98, -0.6), (0.98, 0.6), (0.7, 1)), 8, (warm, glow, pale), 22.5)
    elif biome == "Azure Coast":
        lathe(sh, (0, 0, 0), ((0.6, -1.15), (0.95, -0.9), (1.02, 0), (0.95, 0.9), (0.6, 1.15)), 8, (warm, glow, glow, pale), 22.5)
        motion = "Pulse"
    else:
        lathe(sh, (0, 0, 0), ((0.4, -1.3), (0.95, -1), (1.32, -0.35), (1.36, 0.1), (0.98, 0.85), (0.45, 1.2)), 9, (warm, glow, glow, pale, warm))
    kit.mesh(name, sh, solid=False, anim=motion, effect=effect)
    return name


def reed_cage(sh, at, dark, ribs=8):
    """Split reeds round Hollowfen's lights, with a lid and a foot."""
    x, y, z = at
    lathe(sh, at, ((0.5, 1.15), (0.78, 1.2), (0.6, 1.45), (0.2, 1.75)), 8, dark)
    lathe(sh, at, ((0.15, -1.75), (0.5, -1.45), (0.42, -1.25)), 8, dark)
    for a in np.arange(ribs) * 2 * math.pi / ribs:
        tube(sh, [(x + math.cos(a) * r, y + h, z + math.sin(a) * r) for r, h in ((0.62, 1.2), (1.08, 0.82), (1.44, 0.1), (1.4, -0.36), (1.02, -1.04), (0.35, -1.4))], 0.055, dark, 3)


def bell(kit):
    """Ethereal Scape's bell with its light, hung by the point it swings about."""
    name = "RD_ES_LAMP_BELL"
    if name in kit.meshes:
        return name
    look, glow = LOOK["Ethereal Scape"], light(kit, "Ethereal Scape")
    trim, dark, stone, bright = look["trim"], look["dark"], look["stone"], shade(look["trim"], 1.25)
    sh = Shape()
    sh.beam((0, 0.1, 0), (0, -2.3, 0), 0.16, trim, 5)
    lathe(sh, (0, 0, 0), ((0.12, -1.7), (0.55, -1.9), (0.8, -2.5), (0.98, -3.5), (1.42, -4.1), (1.42, -4.25), (1.16, -4.2), (0.78, -3.4), (0.5, -2.5), (0.1, -2.3)), 12,
          (bright, trim, trim, bright, trim, dark, dark, dark, dark))
    for k in range(6):
        a = k * math.pi / 3
        sh.hull([(math.cos(a + d) * r, y, math.sin(a + d) * r) for d, r, y in ((-0.16, 0.86, -3), (0.16, 0.86, -3), (0, 0.8, -2.6), (0, 1.12, -3.4), (0, 0.78, -3.2))], stone[2])
    kit.mesh(name, sh, solid=False, anim="Sway")
    kit.fit(name, glow, (0, -4.9, 0), scale=0.9)
    return name


def footing(kit, biome):
    """What makes a piece grow out of the ground: a broken ring of half-buried stones in a low uneven drift of the ground's own
    tone, with what grows there. The middle is open to whatever stands in it, at any scale."""
    look, sh = LOOK[biome], Shape()
    name = f"RD_{look['code']}_FOOT"
    if name in kit.meshes:
        return name
    drift, blade, tall = SOIL[biome]
    r = np.random.default_rng(len(biome))
    for k in range(6):
        a, w = k * 1.07 + r.uniform(-0.2, 0.2), (1.9, 1.1, 1.5, 2.2, 1, 1.7)[k]
        out = 2.1 + r.uniform(0, 0.7)
        boulder(sh, (math.cos(a) * out, -0.55 * w, math.sin(a) * out), (w * 1.15, w * r.uniform(0.95, 1.2), w), pick(look["stone"], k, 6), 11 + k, 5 + (w > 1.6))
    for k in range(3):  # three lobes run together
        a, w, q = 2.1 * k + 0.4, (2.9, 2.2, 2.5)[k], r.uniform(0.75, 1.15, 8)
        x, z = math.cos(a) * 1.4, math.sin(a) * 1.4
        sweep(sh, [[(x + math.cos(u) * w * f * g, h, z + math.sin(u) * w * f * g) for u, g in zip(np.arange(8) * math.pi / 4, q)] for f, h in ((1.35, -0.85), (0.72, -0.03), (0.3, 0.21 + 0.07 * k))],
              lambda n, i, k=k: shade(drift, 0.97 + 0.03 * ((n + k) % 3)))
    for k in range(13):
        a, out = k * 2.4, 1.3 + 1.9 * ((k * 0.618) % 1)
        x, z, h = math.cos(a) * out, math.sin(a) * out, tall * (0.6 + 0.5 * ((k * 0.37) % 1))
        for d in (-0.5, 0.45):
            lean = (math.cos(a + d) * h * 0.4, math.sin(a + d) * h * 0.4)
            sh.hull([(x + dx, -0.4, z + dz) for dx, dz in ((-0.13, -0.09), (0.13, -0.09), (0, 0.14))] + [(x + lean[0], h * (1 - 0.2 * (d > 0)) - 0.1, z + lean[1])], shade(blade, 0.9 + 0.1 * (k % 3)))
    kit.mesh(name, sh)
    return name


def tusk(sh, points, thick, color, sides=5):
    """A horn, spike or blade: fat at the root and drawn out to a point."""
    n = len(points)
    return tube(sh, points, [max(0.05, thick * (1 - (k / (n - 1)) ** 1.3)) for k in range(n)], color, sides)


TAIL = {  # how far a banner's hem is cut short on the left, runs on in the middle, and is cut short on the right
    "VV": (0, 1.5, 0), "ES": (1.6, 0.3, 1.6), "FV": (1.2, 0, 0.6), "SR": (0, 0.9, 1.9), "EF": (1.3, 0.2, 1), "SS": (0.4, 1.6, 0.4), "AC": (1.5, 0, 1.5), "HF": (1.4, 0.3, 0.8),
}


def banner(kit, biome):
    """A long war banner on its own spar, 3 wide and about 6 long, facing Z. Its field is plain: an emblem can go there later.
    Origin: the middle of the spar."""
    look, sh = LOOK[biome], Shape()
    name, hot, dark, trim = f"RD_{look['code']}_BANNER", look["flag"], look["dark"], look["trim"]
    if name in kit.meshes:
        return name
    lathe(sh, (0, 0, 0), ((0.04, -2.5), (0.3, -1.9), (0.17, -1.7), (0.17, 1.7), (0.3, 1.9), (0.04, 2.5)), 6, (shade(trim, 1.3), trim, dark, trim, shade(trim, 1.3)), lying=True)
    left, middle, right = TAIL[look["code"]]
    for k, (a, b) in enumerate(((-1.5, -1.15), (-1.15, 0), (0, 1.15), (1.15, 1.5))):  # two dark hems and a two-tone field
        rows = []
        for w in np.linspace(0, 1, 5):
            ring = []
            for x, d in ((a, 0.06), (b, 0.06), (b, -0.06), (a, -0.06)):
                low = float(np.interp(x, (-1.5, 0, 1.5), (-6.4 + left * 0.8, -5 - middle, -6.4 + right * 0.8)))
                ring.append((x * (1 - 0.1 * w), w * low, 0.32 * math.sin(w * 4.4) * w + d + 0.1 * x * w))
            rows.append(ring)
        sweep(sh, rows, lambda n, i, k=k: dark if k in (0, 3) else shade(hot, (1, 0.86)[k - 1] * (1 if n % 2 else 0.95)))
    kit.mesh(name, sh, solid=False, anim="Sway")
    return name


def pennant(color):
    """A narrow flag along +Z, hung by its pole edge."""
    sh = Shape()
    row = [(0.1 + t * 1.15, 0.12 * math.sin(t * 1.7), 0.9 - t * 0.17) for t in range(5)]
    return sweep(sh, [[(w + d, h, z) for d, h in ((-0.05, y), (0.05, y), (0.05, -y), (-0.05, -y))] for z, w, y in row], lambda k, i: (color, shade(color, 0.88))[k % 2])


def lamp(kit, biome, foot=True):
    """About 14 studs tall, with its light. The arm, where there is one, reaches along +Z. foot=False leaves out the ground
    stones. Returns the name of the post; placing it places everything."""
    look = LOOK[biome]
    name = f"RD_{look['code']}_LAMP"
    if name in kit.meshes:
        return name
    wood, stone, dark, trim, s = look["wood"], look["stone"], look["dark"], look["trim"], Shape()
    bright = shade(trim, 1.25)
    glow = light(kit, biome)
    if biome == "Verdant Valley":
        tube(s, ((0, -1, 0), (0.06, 1.4, 0), (-0.05, 6, 0), (0.03, 11, 0), (0, 13, 0)), (0.86, 0.78, 0.66, 0.62, 0.55), lambda k, i: pick(wood, k, i, 4), 8)
        lathe(s, (0, 13, 0), ((0.62, -0.1), (0.8, 0.1), (0.72, 0.4), (0.1, 1)), 8, (dark, wood[2], dark))
        for y, r in ((1.3, 0.9), (7.7, 0.76), (11.1, 0.74)):
            lathe(s, (0, y, 0), ((r - 0.12, 0), (r, 0.06), (r, 0.4), (r - 0.12, 0.46)), 8, trim)
        tube(s, ((0, 11.7, -1.7), (0, 12, 0), (0, 12.35, 2.6), (0, 12.6, 5.3)), (0.42, 0.45, 0.4, 0.3), wood[1])
        tube(s, ((0, 7.9, 0.5), (0, 9.2, 0.95), (0, 10.7, 2.2), (0, 12.1, 3.5)), (0.36, 0.34, 0.32, 0.3), dark)
        s.beam((-0.7, 12.05, 0.4), (0.7, 12.05, 0.4), 0.3, wood[2], 6)
        for side in (-1, 1):  # a little shingled roof over the arm
            for row in range(2):
                for k in range(6):
                    z = -1.6 + k * 1.32 + 0.3 * row
                    chip(s, (side * (0.95 - row * 0.62), 12.95 + z * 0.12 + row * 0.42, z), (1.05, 0.22, 1.24 + 0.1 * (k % 2)), pick((look["cap"], shade(look["cap"], 0.86), shade(look["cap"], 1.1)), k, row, side), roll=-side * 38, pitch=-7, bevel=0.07)
        s.beam((0, 13.25, -2.3), (0, 14.1, 6.1), 0.36, dark, 6)
        s.beam((0, 12.4, 4.3), (0, 12.9, 4.3), 0.24, trim)
        s.beam((0, 13, 4.3), (0, 12.8, 4.3), 0.4, trim)
        cage(s, LIGHT[biome], look)
    elif biome == "Ethereal Scape":
        lathe(s, (0, 0, 0), ((2.7, -1), (2.7, 0.35), (2.45, 0.55), (2.1, 0.6), (2.1, 1.1), (1.6, 1.35)), 8, (stone[1], stone[2], stone[1], stone[0], stone[2]), 22.5)
        lathe(s, (0, 0, 0), ((1.2, 1.3), (1.02, 1.9), (0.9, 5.5), (0.66, 10.2), (0.86, 10.6), (0.9, 11)), 8, lambda k, i: stone[2] if i % 2 else stone[0], 22.5)
        for y, r in ((2.4, 1.14), (6, 1.02), (10.1, 0.84)):
            lathe(s, (0, y, 0), ((r - 0.16, 0), (r, 0.12), (r, 0.34), (r - 0.16, 0.46)), 8, trim, 22.5)
        arc = [(0, 11 + 3.2 * math.sin(a), 2.6 - 3.2 * math.cos(a)) for a in np.radians(np.linspace(-18, 222, 15))]
        arc += [(0, 8.35, 4.3), (0, 8.7, 3.75), (0, 9.2, 4.05)]
        tube(s, arc, np.linspace(0.44, 0.16, len(arc)), (trim, bright), 6)
        for a, k in ((70, 1), (125, -1), (170, 1)):  # leaves on the crook
            t = math.radians(a)
            c = np.array((0, 11 + 3.2 * math.sin(t), 2.6 - 3.2 * math.cos(t)))
            out = np.array((0, math.sin(t), -math.cos(t)))
            on = np.array((0, math.cos(t), math.sin(t)))
            s.hull([c + out * u + on * v + (w, 0, 0) for u, v, w in ((0.1, 0, 0), (0.7, 0.5, 0.3), (0.7, 0.5, -0.3), (0.75, 0.9, 0), (0.5, 1.7, 0))], bright)
    elif biome == "Frostveil":
        for k in range(3):
            a = math.radians(90 + 120 * k)
            c, d = math.cos(a), math.sin(a)
            tube(s, ((c * 3.2, -1, d * 3.2), (c * 1.75, 5, d * 1.75), (c * 0.2, 11.6, d * 0.2), (-c * 0.9, 14.6 + k * 0.3, -d * 0.9)), (0.56, 0.5, 0.42, 0.34), lambda n, i, k=k: pick(wood, n, i, k), 7)
            b = math.radians(90 + 120 * (k + 1))
            p, q = (np.array((math.cos(t) * 2.15, 3.4 + 0.35 * k, math.sin(t) * 2.15)) for t in (a, b))
            s.beam(p + (p - q) * 0.14, q + (q - p) * 0.14, 0.42, wood[k], 6)
            coil(s, (c * 2.15, 3.2 + 0.35 * k, d * 2.15), 0.5, 2, 0.24, trim, 7)
            stone_at(s, (-c * 0.95, 14.8 + k * 0.3, -d * 0.95), (1.2, 0.8, 1.2), look["cap"], 4 + k)
        coil(s, (0, 10.9, 0), 0.95, 5, 0.3, trim, 9)
        stone_at(s, (0, 12.75, 0), (2.5, 1.2, 2.4), look["cap"], 4)
        for k in range(3):  # iron claws that hold the crystal
            a = math.radians(30 + 120 * k)
            c, d = math.cos(a), math.sin(a)
            tube(s, ((0, 10.4, 0), (c * 0.9, 9.6, d * 0.9), (c * 1.22, 8.3, d * 1.22), (c * 0.85, 7.1, d * 0.85)), (0.13, 0.13, 0.11, 0.06), dark, 5)
        s.beam((0, 11.4, 0), (0, 9.9, 0), 0.26, trim, 5)
        lathe(s, (0, 9.8, 0), ((0.3, 0), (0.5, 0.15), (0.5, 0.5), (0.2, 0.7)), 6, dark)
    elif biome == "Stormreach":
        for k, (w, y, h) in enumerate(((4.2, 0, 2.2), (3.4, 1.7, 1.4))):
            chip(s, (0, y, 0), (w, h, w), stone[k], 12 + k * 3, bevel=0.35, top=0.9)
        for k in range(4):
            a = math.radians(12 + 90 * k + 45)
            s.cylinder((math.cos(a) * 1.75, 2.1, math.sin(a) * 1.75), 0.26, 0.6, bright, 6)
            s.beam((math.cos(a) * 1.5, 2.3, math.sin(a) * 1.5), (math.cos(a) * 0.4, 5, math.sin(a) * 0.4), 0.34, trim)
        lathe(s, (0, 0, 0), ((0.62, 2.2), (0.5, 5), (0.42, 10.4)), 8, (trim, shade(trim, 1.1)))
        for y in (4.7, 7.4, 9.9):
            lathe(s, (0, y, 0), ((0.45, 0), (0.7, 0.08), (0.7, 0.45), (0.45, 0.52)), 8, bright)
        for y, r in ((8.1, 0.95), (8.7, 0.85), (9.3, 0.75)):  # insulators
            lathe(s, (0, y, 0), ((0.4, 0), (r, 0.12), (r * 0.86, 0.32), (0.4, 0.42)), 8, look["cap"])
        for k in range(4):
            a = math.radians(45 + 90 * k)
            c, d = math.cos(a), math.sin(a)
            tube(s, ((0, 10.2, 0), (c * 1.35, 10.8, d * 1.35), (c * 1.65, 12.2, d * 1.65), (c * 1.3, 13.8, d * 1.3), (c * 0.55, 14.8, d * 0.55)), (0.24, 0.23, 0.2, 0.16, 0.08), trim, 5)
        ring = [(math.cos(a) * 1.62, 12.3, math.sin(a) * 1.62) for a in np.linspace(0, 2 * math.pi, 13)]
        tube(s, ring, 0.12, look["cap"], 4)
        lathe(s, (0, 10.4, 0), ((0.3, 0), (0.55, 0.1), (0.2, 0.7)), 6, look["cap"])
        s.cylinder((0, 14, 0), 0.24, 3.2, look["cap"], 6, 0)
        tube(s, ((0.5, 3, 0.5), (0.8, 5.5, 0.6), (0.55, 8, 0.4)), 0.11, look["cap"], 5)
    elif biome == "Emberfall":
        for k, (x, z, r, h) in enumerate(((0, 0, 1.5, 6.6), (2.1, 0.9, 1.15, 4.6), (-1.5, 1.9, 1.1, 3.2), (-1.4, -1.9, 1.2, 5.4), (1.3, -1.9, 1, 2.5), (3.4, -0.6, 0.8, 1.6), (0.7, 2.7, 0.8, 1.5))):
            lathe(s, (x, 0, z), ((r, -1.5), (r * 0.97, h * 0.55), (r * 0.94, h - 0.2), (r * 0.78, h)), 6, (stone[k % 3], shade(stone[k % 3], 1.07), shade(stone[k % 3], 1.2)), k * 7)
        for k in range(3):
            a = math.radians(30 + 120 * k)
            c, d = math.cos(a), math.sin(a)
            tube(s, ((c * 0.9, 6.3, d * 0.9), (c * 1.7, 7.1, d * 1.7), (c * 1.95, 8.6, d * 1.95), (c * 2.7, 9.9, d * 2.7), (c * 2.45, 10.5, d * 2.45)), (0.3, 0.26, 0.24, 0.18, 0.08), trim, 5)
        lathe(s, (0, 0, 0), ((0.6, 6.5), (0.95, 7.1), (1.5, 7.6), (2.2, 8.5), (2.45, 9.4), (2.6, 9.45), (2.6, 9.75), (2.2, 9.75), (1.9, 9), (0.3, 8.7)), 12, (trim, trim, bright, trim, trim, bright, bright, dark, dark))
        for k in range(8):  # coals and split logs
            a = k * 0.8
            stone_at(s, (math.cos(a) * 1.25, 9.1, math.sin(a) * 1.25), (1.1, 0.9, 1), (0x2B2222, 0x5A2A1C)[k % 2], k)
        for a in (0.4, 2.5, 4.6):
            s.beam((math.cos(a) * 1.5, 9.1, math.sin(a) * 1.5), (math.cos(a) * -0.2, 10.4, math.sin(a) * -0.2), 0.42, 0x3A2A22, 6)
    elif biome == "Sunscar":
        for k, (w, y, h) in enumerate(((4.4, -0.3, 2.2), (3.7, 1.4, 1.4))):
            chip(s, (0, y, 0), (w, h, w), stone[1 - k], bevel=0.25)
        for k in range(3):
            chip(s, (0, 3.1 + 2 * k, 0), (3.0 - 0.22 * k, 2.02, 3.0 - 0.22 * k), pick(stone, k, 5), k, bevel=0.16, top=0.96)
        for a in range(4):  # a slit window on each side, tiled round
            c, d = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            s.box((c * 1.38, 5.2, d * 1.38), (0.3 + 0.5 * abs(d), 2.2, 0.3 + 0.5 * abs(c)), look["dark"])
            s.box((c * 1.42, 6.5, d * 1.42), (0.34 + 0.9 * abs(d), 0.35, 0.34 + 0.9 * abs(c)), trim)
            s.box((c * 1.46, 3.9, d * 1.46), (0.34 + 0.9 * abs(d), 0.3, 0.34 + 0.9 * abs(c)), stone[2])
        chip(s, (0, 8.25, 0), (3.5, 0.5, 3.5), trim, bevel=0.12)
        chip(s, (0, 8.6, 0), (3.1, 0.3, 3.1), stone[2], bevel=0.08)
        for x, z in ((-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2)):
            lathe(s, (x, 8.6, z), ((0.34, 0), (0.24, 0.3), (0.24, 1.7), (0.36, 2.1)), 6, stone[2])
        for k in range(4):  # pierced screens
            c, d = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
            for u in (-0.4, 0.4):
                s.beam((c * 1.24 - d * u, 8.7, d * 1.24 + c * u), (c * 1.24 - d * u, 10.7, d * 1.24 + c * u), 0.14, look["dark"])
            s.beam((c * 1.24 - d * 1.1, 9.7, d * 1.24 + c * 1.1), (c * 1.24 + d * 1.1, 9.7, d * 1.24 - c * 1.1), 0.14, look["dark"])
        chip(s, (0, 10.95, 0), (3.6, 0.6, 3.6), stone[1], bevel=0.15)
        cap = look["cap"]
        lathe(s, (0, 11.2, 0), ((1.5, 0), (1.62, 0.3), (1.35, 1), (0.8, 1.6), (0.25, 1.95), (0.12, 2.1)), 12, lambda k, i: cap if (i + k) % 2 else shade(cap, 0.88))
        lathe(s, (0, 13.2, 0), ((0.1, 0), (0.3, 0.25), (0.28, 0.45), (0.04, 1.2)), 6, look["flag"])
    elif biome == "Azure Coast":
        lathe(s, (0, 0, 0), ((2.3, -1), (2.3, 0.7), (2.05, 1), (1.75, 1), (1.7, 1.5)), 8, (stone[1], stone[2], stone[1], stone[1]), 22.5)
        lathe(s, (0, 0, 0), ((1.5, 1.4), (1.32, 3.1), (1.24, 4.3), (1.18, 5.3), (1.08, 6.5), (0.98, 8.2), (1.25, 8.6)), 12, lambda k, i: trim if k == 2 else shade(stone[0], 0.95 + 0.06 * ((i + k) % 2)))
        chip(s, (1.42, 2.4, 0), (0.3, 2, 0.95), look["cap"], bevel=0.1)
        chip(s, (1.46, 3.55, 0), (0.34, 0.3, 1.3), stone[1], bevel=0.08)
        s.box((1.12, 6.3, 0), (0.3, 0.8, 0.5), dark)
        lathe(s, (0, 8.5, 0), ((1.3, 0), (1.85, 0.25), (1.85, 0.55), (1.1, 0.6)), 12, (stone[1], stone[2], stone[1]))
        for k in range(8):
            a = math.radians(45 * k)
            c, d = math.cos(a), math.sin(a)
            s.beam((c * 1.72, 9, d * 1.72), (c * 1.72, 9.75, d * 1.72), 0.13, trim)
            if k % 2:
                s.beam((c * 1.16, 9, d * 1.16), (c * 1.16, 11.8, d * 1.16), 0.2, trim)
        tube(s, [(math.cos(a) * 1.72, 9.75, math.sin(a) * 1.72) for a in np.linspace(0, 2 * math.pi, 13)], 0.09, trim, 4)
        cap = look["cap"]
        lathe(s, (0, 11.6, 0), ((1.4, 0), (1.95, 0.05), (1.95, 0.3), (1.2, 1.1), (0.5, 1.6), (0.18, 1.8)), 12, lambda k, i: cap if (i // 2 + k) % 2 else shade(cap, 1.14))
        lathe(s, (0, 13.3, 0), ((0.1, 0), (0.32, 0.3), (0.1, 0.65), (0.04, 1.5)), 6, look["flag"])
    else:  # Hollowfen
        path = ((0, -1, 0), (0.55, 3, -0.45), (0.1, 6.4, -0.7), (-0.35, 9.4, -0.1), (0.3, 12, 1.2), (0.25, 13.3, 3), (0, 13.1, 4.5), (0, 12.3, 5.4), (0.2, 11.5, 5.3))
        tube(s, path, (0.95, 0.72, 0.64, 0.58, 0.5, 0.42, 0.34, 0.22, 0.1), lambda k, i: pick(wood, k, i // 2, 2), 8)
        for a, d in ((0.4, 2.6), (2.1, 2.3), (3.5, 2.7), (5.2, 2.2)):  # roots
            tube(s, ((0.1, 1.9, -0.1), (math.cos(a) * d * 0.45, 0.75, math.sin(a) * d * 0.45), (math.cos(a) * d, -0.7, math.sin(a) * d)), (0.42, 0.36, 0.12), wood[1], 5)
        tube(s, ((-0.3, 9.2, -0.2), (-1.4, 10.6, -0.9), (-1.7, 12, -0.7)), (0.32, 0.22, 0.07), wood[0], 5)
        tube(s, ((0.2, 12.4, 1.8), (0.9, 13.8, 2), (0.8, 14.8, 2.6)), (0.26, 0.18, 0.06), wood[2], 5)
        for y, z, k in ((4.4, -0.2, 0), (5.1, -0.2, 1), (5.7, -0.35, 2)):  # bracket mushrooms
            lathe(s, (0.75 + 0.15 * k, y, z + 0.35 * k), ((0.1, -0.12), (0.62 - 0.1 * k, 0), (0.45 - 0.08 * k, 0.24), (0.08, 0.32)), 8, (0xB9A483, 0xA5633F, 0xA5633F))
        for p, k in (((0.1, 13.8, 3), 3), ((-0.3, 9.7, 0.1), 5), ((0, 13.4, 4.4), 7)):
            stone_at(s, p, (1.4, 0.55, 1.5), look["cap"], k)
        s.beam((0, 12.7, 4.7), (0, 10.4, 4.7), 0.16, dark, 5)
        reed_cage(s, LIGHT[biome], dark)
    kit.mesh(name, s, seat=None if foot else "free")
    if biome == "Ethereal Scape":
        kit.fit(name, bell(kit), (0, 14.1, 2.6))
    else:
        kit.fit(name, glow, LIGHT[biome])
    if foot:
        settle(kit, name, biome, FEET[biome])
    return name


# ---------------------------------------------------------------- waystones: the runes are a mesh of their own
RUNES = {  # strokes in (across, up), each sign about one stud wide and two tall
    "VV": (((0, 0), (0, 2)), ((0, 1), (0.6, 1.6)), ((0, 0.8), (-0.6, 1.4)), ((0, 0.3), (0.5, 0.8))),
    "ES": (((-0.5, 0.3), (0, 1.1)), ((0, 1.1), (0.5, 0.3)), ((0, 1.1), (0, 2)), ((-0.4, 1.7), (0.4, 1.7))),
    "FV": (((0, 0), (0, 2)), ((-0.55, 0.5), (0.55, 1.5)), ((-0.55, 1.5), (0.55, 0.5))),
    "SR": (((0.4, 2), (-0.35, 1.1)), ((-0.35, 1.1), (0.35, 1)), ((0.35, 1), (-0.4, 0))),
    "EF": (((-0.5, 0), (0, 1)), ((0.5, 0), (0, 1)), ((0, 1), (0, 2)), ((-0.35, 0.65), (0.35, 0.65))),
    "SS": (((-0.5, 0.2), (0.5, 0.2)), ((-0.5, 0.2), (0, 1)), ((0.5, 0.2), (0, 1)), ((0, 1.2), (0, 2))),
    "AC": (((-0.55, 0.4), (-0.2, 0.9)), ((-0.2, 0.9), (0.2, 0.4)), ((0.2, 0.4), (0.55, 0.9)), ((0, 1.1), (0, 2))),
    "HF": (((0, 0), (0.4, 0.7)), ((0.4, 0.7), (-0.3, 1.3)), ((-0.3, 1.3), (0.1, 2)), ((-0.5, 0.5), (0, 0.6))),
}


def rune(sh, code, size, face, color, flip=1):
    """One sign cut in strokes that stand a little out of a face. face(across, up) is a point on it."""
    for a, b in RUNES[code]:
        sh.beam(face(a[0] * size * flip, a[1] * size), face(b[0] * size * flip, b[1] * size), 0.24 * size, color)


def waystone(kit, biome):
    """A marker about 8 studs tall, faced along +X, with lit runes."""
    look, s, r = LOOK[biome], Shape(), Shape()
    stone, code, glow = look["stone"], look["code"], look["glow"]
    dim = shade(glow, 0.92)
    if biome in ("Verdant Valley", "Hollowfen"):
        lean = 0.24 if biome == "Hollowfen" else 0.08
        fen = biome == "Hollowfen"

        def slab(y, x, z):
            return x + lean * y, y, z
        rows = [(-1.5, 1.35, 2.5), (1, 1.22, 2.42), (3.4, 1.12, 2.3), (5.6, 0.98, 2.1), (7.1, 0.8, 1.5), (7.9, 0.5, 0.7)]
        sweep(s, [[slab(y, x * w, z * d + 0.12 * math.sin(k * 2.1 + n)) for n, (x, z) in enumerate(((1, 0.8), (0.75, 1), (-0.75, 1), (-1, 0.75), (-1, -0.75), (-0.7, -1), (0.75, -1), (1, -0.8)))] for k, (y, w, d) in enumerate(rows)],
              lambda k, i: shade(pick(stone, k, i, 3), 1.04 if k > 3 else 1))
        for y, z, k in ((3.4, 0, 1), (0.9, 0, -1)):
            rune(r, code, 1.05, lambda a, u, y=y, z=z: slab(y + u, 1.22 - 0.05 * (y + u) + 0.02, z + a), glow if k > 0 else dim, k)
        for p, w, k in (((lean * 7.6, 7.75, 0), (1.7, 0.8, 2.2), 2), ((lean * 6.3 - 0.2, 6.5, -1.6), (1.7, 0.7, 1.5), 4), ((lean * 5, 5.5, 1.9), (1.5, 0.7, 1.2), 9)):
            stone_at(s, p, w, look["cap"], k)
        for k, (x, z, w) in enumerate(((-0.5, 2.9, 2.6), (1.5, -2.6, 2.4), (-1.5, -2.2, 2.2), (1.9, 1.9, 1.5), (-2.2, 0.8, 1.6))):
            stone_at(s, (x, 0.1, z), (w, w * 0.8, w * 0.9), look["cap"] if k in (1, 4) else stone[1], 8 + k)
        if fen:
            tube(s, ((-1.2, -0.4, 2.3), (-1, 2.4, 2.4), (0.6, 4.3, 2.3), (1.6, 5.4, 1), (1.4, 6.4, -0.4)), (0.3, 0.24, 0.2, 0.16, 0.06), look["wood"][1], 5)
        else:
            for k in range(5):  # poppies left at the stone
                a = -0.9 + k * 0.45
                s.beam((2 + 0.3 * (k % 2), -0.3, a * 1.6), (2.2 + 0.3 * (k % 2), 1.1 + 0.2 * (k % 3), a * 1.7), 0.09, look["cap"], 3)
                lathe(s, (2.2 + 0.3 * (k % 2), 1.05 + 0.2 * (k % 3), a * 1.7), ((0.06, 0), (0.3, 0.2), (0.1, 0.3)), 6, look["flag"])
    elif biome == "Ethereal Scape":
        lathe(s, (0, 0, 0), ((2.8, -1), (2.8, 0.2), (2.5, 0.45), (2, 0.45), (2, 0.9), (1.7, 1.1)), 10, (stone[1], stone[2], stone[1], stone[0], stone[2]))
        for sz in (-1, 1):
            rim = [(0, 3.9 + 4 * math.sin(a), sz * (0.5 + 2.5 * math.cos(a))) for a in np.radians(np.linspace(-72, 68, 11))]
            tube(s, rim, np.linspace(0.85, 0.28, 11), lambda k, i, sz=sz: stone[2] if (i + (sz > 0)) % 2 else stone[0], 6)
            for k in (3, 6):
                a, b = np.array(rim[k]), np.array(rim[k + 1])
                m = a + (b - a) * 0.35
                tube(s, [a, m], 0.86 - 0.055 * k, look["trim"], 6)
        r.hull([(0, 6.7, 0), *((math.cos(a) * 0.9, 4.7, math.sin(a) * 0.9) for a in np.arange(6) * math.pi / 3), (0, 2.6, 0)], glow)  # it floats between the horns
        for k in range(4):
            a = math.radians(45 + 90 * k)
            r.hull([(math.cos(a) * 1.5 + x, y, math.sin(a) * 1.5 + z) for x, y, z in ((0, 3.5, 0), (0.2, 3, 0), (-0.12, 3, 0.18), (-0.12, 3, -0.18), (0, 2.4, 0))], dim)
    elif biome == "Frostveil":
        y = -0.6
        for k, (w, h) in enumerate(((5.4, 2.4), (4.4, 1.9), (3.6, 1.7), (2.8, 1.5), (1.9, 1.2))):
            stone_at(s, (0.32 * (-1) ** k, y + h / 2, 0.24 * (-1) ** (k // 2)), (w, h * 1.12, w * 0.9), stone[k % 2], 20 + k)
            y += h * 0.94
        stone_at(s, (0, y + 0.2, 0), (1.9, 0.9, 1.8), look["cap"], 7)
        stone_at(s, (-0.6, 1.9, -1.6), (2.4, 0.7, 1.8), look["cap"], 17)
        chip(s, (2.1, 2, 0), (0.75, 4.6, 2.3), stone[1], 0, roll=8, bevel=0.3, top=0.85)
        rune(r, code, 1.25, lambda a, u: (2.62 - 0.17 * u, 1 + u, a), glow)
        for x, z, h, k in ((1.6, 2.4, 4.2, 0), (2.3, 1.9, 2.6, 1), (0.9, 3, 2.9, 2)):
            lathe(s, (x, 0, z), ((0.5, -1), (0.62 - 0.1 * k, h * 0.3), (0.45 - 0.08 * k, h * 0.75), (0.06, h)), 6, (0x7FB6D4, 0x93C6E0, 0xA9D3E6), k * 25)
        for k in range(3):
            stone_at(s, (-1.8 + k * 0.4, 0, 2.4 - k * 2.2), (1.7, 1, 1.5), look["cap"], 30 + k)
    elif biome == "Stormreach":
        chip(s, (0, 3.3, 0), (1.6, 9.4, 4), stone[0], roll=-7, bevel=0.4, top=0.78)
        chip(s, (1.4, 1.6, 2.1), (1.2, 5.6, 2.4), stone[1], 14, roll=9, bevel=0.35, top=0.72)
        chip(s, (-0.9, 1, -2), (1.4, 4, 1.8), stone[2], -20, roll=-14, bevel=0.3, top=0.7)
        for y in (1.6, 6.3):
            chip(s, (0.12 * y - 0.38, y, 0), (2, 0.55, 4.25 - y * 0.12), look["trim"], roll=-7, bevel=0.1)
            for z in (-1.2, 0, 1.2):
                s.cylinder((0.12 * y + 0.55, y, z), 0.17, 0.2, shade(look["trim"], 1.35), 6, 0.1, roll=-97)
        for z in (-0.95, 0.95):
            rune(r, code, 1.1, lambda a, u, z=z: (0.52 + 0.075 * (u + 2.8), 2.8 + u, z + a), glow, 1 if z > 0 else -1)
        tube(s, ((0.8, 7.4, 0), (1, 9, 0), (0.7, 9.8, 0.1), (1.3, 10.4, 0), (1.1, 12, 0)), (0.2, 0.17, 0.15, 0.13, 0.03), look["cap"], 5)
        tube(s, ((0.9, 7.9, 0), (1.6, 5, -1.9), (1.3, 0.2, -2.6)), 0.09, look["cap"], 4)
        for k in range(4):
            stone_at(s, (-1 + k * 0.9, 0, 2.8 - k * 1.9), (1.8, 1.1, 1.6), stone[k % 3], 40 + k)
    elif biome == "Emberfall":
        for k, (x, z, w, h) in enumerate(((0, 0, 1.5, 7.4), (0.4, 2.6, 1.35, 5), (-0.3, -2.5, 1.3, 3.6), (2, 1.4, 1.05, 2.2), (-2, -0.9, 1.15, 1.9), (1.9, -1.4, 0.95, 1.4), (-1.6, 1.9, 1.1, 3), (0.9, 4.4, 0.8, 1.1))):
            c = stone[k % 3]
            lathe(s, (x, 0, z), ((w, -1.5), (w * 0.98, h * 0.6), (w * 0.95, h - 0.22), (w * 0.8, h)), 6, (c, shade(c, 1.08), shade(c, 1.22)), 30)
        face = math.cos(math.pi / 6)
        rune(r, code, 1.05, lambda a, u: (1.5 * face * 0.985, 4.2 + u, a), glow)
        rune(r, code, 0.8, lambda a, u: (0.4 + 1.35 * face * 0.985, 2.5 + u, 2.6 + a), dim, -1)
        for x, z, h, k in ((0.9, 1.35, 2.2, 0), (-0.8, 1.3, 2.9, 1), (0.7, -1.5, 2.4, 2)):  # hot seams between the columns
            r.beam((x, 0.2, z), (x * 0.9, h, z), 0.22, dim, 3)
    elif biome == "Sunscar":
        for k, (w, h, y) in enumerate(((5.8, 1.1, -0.4), (5, 1.1, 0.7), (4, 3.5, 1.7), (4.5, 0.5, 5.1), (3.2, 1.7, 5.5))):
            chip(s, (0, y + h / 2, 0), (w * 0.62, h + 0.1, w), stone[(k * 2) % 3], bevel=0.18, top=0.95 if k == 2 else 1)
        for z in (-1.5, 1.5):
            lathe(s, (1.22, 1.8, z), ((0.36, 0), (0.26, 0.4), (0.25, 2.7), (0.4, 3.2)), 8, stone[2])
        for k in range(7):  # tile band
            s.box((1.02, 6.4, -1.2 + k * 0.4), (0.2, 0.42, 0.36), look["trim"] if k % 2 else look["cap"])
        chip(s, (1.12, 3.5, 0), (0.3, 3, 2), look["dark"], bevel=0.08)
        rune(r, code, 1.15, lambda a, u: (1.3, 2.35 + u, a), glow)
        lathe(s, (0, 7.2, 0), ((1.1, 0), (1.25, 0.25), (1.05, 0.9), (0.5, 1.4), (0.1, 1.6)), 10, lambda k, i: look["cap"] if (i + k) % 2 else shade(look["cap"], 0.88))
        lathe(s, (2.2, 0.1, 1.9), ((0.35, 0), (0.62, 0.4), (0.55, 0.9), (0.28, 1.15), (0.36, 1.35)), 8, (0xA4532F, 0xB9633A, 0xA4532F, 0xB9633A))
    else:  # Azure Coast
        lathe(s, (0, 0, 0), ((2.6, -1), (2.6, 0.5), (2.35, 0.8), (1.95, 0.8), (1.9, 1.2)), 10, (stone[1], stone[2], stone[1], stone[0]))
        lathe(s, (0, 0, 0), ((1.75, 1.1), (1.62, 3), (1.55, 4.4), (1.42, 5.6), (1.6, 5.8)), 10, lambda k, i: look["trim"] if k == 2 else shade(stone[0], 0.94 + 0.07 * ((i + k) % 2)), 18)
        chip(s, (1.5, 3, 0), (0.5, 3.6, 2), stone[2], bevel=0.14)
        rune(r, code, 1.2, lambda a, u: (1.78, 1.8 + u, a), glow)
        lathe(s, (0, 5.7, 0), ((1.6, 0), (1.95, 0.2), (1.95, 0.5), (1.3, 0.55)), 10, (stone[1], stone[2], stone[1]))
        cap = look["cap"]
        lathe(s, (0, 6.2, 0), ((1.35, 0), (1.45, 0.35), (1, 1.1), (0.4, 1.6), (0.12, 1.75)), 10, lambda k, i: cap if (i + k) % 2 else shade(cap, 1.14))
        lathe(s, (0, 7.8, 0), ((0.1, 0), (0.28, 0.25), (0.08, 0.55), (0.03, 1)), 6, look["flag"])
        lathe(s, (2.6, 0, 1.6), ((0.25, -0.3), (0.75, 0.05), (0.5, 0.45), (0.06, 0.7)), 8, (0xD8A48C, 0xE6BFA6, 0xD8A48C))  # a shell someone left
    name, dark, tip = f"RD_{code}_STONE", look["dark"], shade(look["trim"], 1.3)
    tube(s, ((-1.6, -1.4, -3), (-1.7, 6, -3.1), (-1.4, 14, -3)), (0.62, 0.5, 0.4), lambda k, i: shade(dark, 1 + 0.12 * (i % 2)), 6)
    tube(s, ((-1.5, 12.4, -4.2), (-1.5, 12.6, -2), (-1.5, 12.6, 2.2)), (0.24, 0.34, 0.24), dark, 6)
    s.beam((-1.5, 9.6, -3), (-1.5, 12.4, -0.2), 0.3, dark, 5)
    coil(s, (-1.5, 11.9, -3), 0.42, 3, 0.26, look["cap"], 8)
    for side in (-1, 1):  # horns over the spar
        tusk(s, [(-1.4, 13.6, -3), (-1.4, 14.4, -3 + side * 1.1), (-1.4, 15.8, -3 + side * 1.6), (-1.4, 17.2, -3 + side * 1.2)], 0.42, tip)
    tusk(s, [(-1.4, 13.6, -3), (-1.4, 15, -3), (-1.4, 16.2, -3)], 0.4, look["flag"])
    kit.mesh(name, s)
    kit.fit(name, banner(kit, biome), (-1.1, 12.1, 0), 90)
    kit.mesh(f"{name}_RUNES_GLOW", r, solid=False, anim="Pulse", effect="Motes" if biome == "Ethereal Scape" else "Glow")
    kit.fit(name, f"{name}_RUNES_GLOW")
    settle(kit, name, biome, 1.35, 245)


# ---------------------------------------------------------------- signposts: the lowest board hangs and swings
def board(sh, y, yaw, long, wood, look, out, seed=0, high=1.7):
    """A pointed board of two planks with battens, nails and a painted tip."""
    def at(t, v, d):
        a = math.radians(yaw)
        return (out + d) * math.cos(a) + t * math.sin(a), y + v + t * 0.03 * (-1) ** seed, (out + d) * -math.sin(a) + t * math.cos(a)

    def flat(pts, d0, d1, color):
        sh.hull([at(t, v, d) for t, v in pts for d in (d0, d1)], color)
    h = high / 2
    flat([(-1, 0.03), (long - 0.95 * h, 0.03), (long, 0.03), (long - 1.1 * h, h), (-0.8, h * 1.02)], -0.16, 0.16, wood)
    flat([(-1.15, -0.03), (long, -0.03), (long - 1.1 * h, -h), (-0.95, -h)], -0.14, 0.18, shade(wood, 0.91))
    flat([(long - 2.1, -h * 0.98), (long - 1.6, -h * 0.98), (long - 1.6, h * 0.98), (long - 2.1, h * 0.98)], -0.21, 0.23, look["flag"])
    for t in (-0.55, 1.3):
        flat([(t - 0.2, -h * 0.8), (t + 0.2, -h * 0.8), (t + 0.2, h * 0.8), (t - 0.2, h * 0.8)], 0.1, 0.3, shade(wood, 0.78))
        for v in (-0.4, 0.4):
            flat([(t - 0.08, v - 0.08), (t + 0.08, v - 0.08), (t + 0.08, v + 0.08), (t - 0.08, v + 0.08)], 0.25, 0.37, look["trim"])
    for k, t in enumerate(np.arange(1.9, long - 2.4, 0.62)):  # carved marks, no letters
        flat([(t, -0.3), (t + 0.16, -0.3), (t + 0.3, 0.3), (t + 0.14, 0.3)] if (k + seed) % 3 else [(t, -0.1), (t + 0.34, -0.1), (t + 0.34, 0.1), (t, 0.1)], 0.12, 0.24, look["dark"])


def signpost(kit, biome):
    """Two fixed arrow boards and one hanging from an arm. No writing on them. The road runs along Z."""
    look, s, code = LOOK[biome], Shape(), LOOK[biome]["code"]
    wood, stone, trim, dark = look["wood"], look["stone"], look["trim"], look["dark"]
    cap = look["cap"]
    if biome in ("Ethereal Scape", "Azure Coast"):
        lathe(s, (0, 0, 0), ((2.1, -1), (2.1, 0.4), (1.8, 0.7), (1.1, 0.8), (0.8, 1.4)), 8, (stone[1], stone[2], stone[1], stone[0]))
        lathe(s, (0, 0, 0), ((0.72, 1.2), (0.6, 5), (0.5, 11.4), (0.8, 11.8), (0.8, 12.1)), 8, lambda k, i: stone[0] if i % 2 else stone[2])
        for y in (2.2, 7, 11):
            lathe(s, (0, y, 0), ((0.55, 0), (0.8, 0.08), (0.8, 0.36), (0.55, 0.44)), 8, trim)
        top = trim if biome == "Ethereal Scape" else cap
        lathe(s, (0, 12, 0), ((0.7, 0), (0.95, 0.2), (0.55, 0.9), (0.1, 1.8)) if biome == "Azure Coast" else ((0.3, 0), (0.75, 0.6), (0.4, 1.2), (0.05, 2.6)), 8, (top, shade(top, 1.15), top))
    elif biome in ("Stormreach", "Emberfall"):
        if biome == "Emberfall":
            for k, (x, z, w, h) in enumerate(((0, 0, 1.3, 1.9), (1.7, 0.8, 0.95, 1.2), (-1.3, 1.2, 1, 0.8), (-0.8, -1.6, 1.05, 1.5), (1.1, -1.5, 0.8, 0.6))):
                lathe(s, (x, 0, z), ((w, -1.2), (w * 0.96, h - 0.2), (w * 0.8, h)), 6, (stone[k % 3], shade(stone[k % 3], 1.2)), 30)
        else:
            chip(s, (0, 0.2, 0), (3, 2.4, 3), stone[1], 12, bevel=0.35, top=0.85)
            chip(s, (0, 1.5, 0), (2, 0.6, 2), trim, 12, bevel=0.12)
        lathe(s, (0, 0, 0), ((0.62, 0.5), (0.5, 6), (0.44, 12)), 6, (trim, shade(trim, 1.14)))
        for y in (3.4, 7, 11.2):
            lathe(s, (0, y, 0), ((0.45, 0), (0.72, 0.08), (0.72, 0.4), (0.45, 0.48)), 6, shade(trim, 1.4))
        lathe(s, (0, 12, 0), ((0.4, 0), (0.7, 0.2), (0.35, 0.9), (0.03, 2.4)), 6, cap)
    else:
        tube(s, ((0, -1.2, 0), (0.08, 3, 0.05), (-0.06, 8, -0.04), (0.02, 12.2, 0)), (1.05, 0.72, 0.6, 0.5), lambda k, i: shade(dark, 1.0 + 0.14 * ((k + i) % 3)), 7)
        coil(s, (0, 6.9, 0), 0.6, 3, 0.26, 0xB39A6C, 8)
        if biome == "Sunscar":
            chip(s, (0, 0.2, 0), (3.4, 2, 3.4), stone[1], bevel=0.25, top=0.9)
            chip(s, (0, 1.4, 0), (2.4, 0.8, 2.4), stone[2], bevel=0.2)
            lathe(s, (0, 12, 0), ((0.3, 0), (0.5, 0.25), (0.42, 0.6), (0.2, 0.8), (0.16, 3.4)), 6, (trim, trim, trim, dark))
        elif biome == "Frostveil":
            stone_at(s, (0, 12.4, 0), (2.4, 1.2, 2.3), cap, 3)
        else:
            for r, y, k in ((1.6, 11.8, 0), (1.1, 12.4, 1)):  # a little hat of shingles
                lathe(s, (0, y, 0), ((r * 0.86, 0), (r, 0.06), (r * 0.5, 0.75), (0.12, 1.1)), 8, lambda n, i, k=k: shade(cap, 0.88 + 0.12 * ((i + k) % 3)), k * 20)
    out = 0.68
    board(s, 10.3, 8, 6.4, wood[2 % len(wood)], look, out, 0)
    board(s, 8.2, 171, 5.8, wood[0], look, out, 1)
    # The arm, and the plate that swings from it over the verge.
    arm = trim if biome in ("Ethereal Scape", "Azure Coast", "Stormreach", "Emberfall") else wood[1]
    tube(s, ((0.3, 5.9, 0), (2.4, 6.05, 0), (4.9, 6.1, 0), (5.4, 6.35, 0), (5.3, 6.7, 0)), (0.26, 0.24, 0.2, 0.15, 0.08), arm)
    tube(s, ((0.4, 4.3, 0), (1.4, 4.6, 0), (2.4, 5.9, 0)), (0.18, 0.17, 0.14), arm, 5)
    for x in (1.7, 4.3):
        tube(s, [(x, 6.05 + 0.26 * math.sin(a), 0.26 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 7)], 0.06, trim, 4)
    s_name = f"RD_{code}_SIGN"
    plate = Shape()  # its origin is the arm's underside, midway between the two hooks
    for x in (-1.3, 1.3):
        for k in range(3):
            plate.beam((x + 0.04 * (-1) ** k, -0.32 * k, 0), (x - 0.04 * (-1) ** k, -0.32 * k - 0.36, 0), 0.12 + 0.05 * (k % 2), trim)
        plate.box((x, -1.08, 0), (0.3, 0.4, 0.44), trim)
    chip(plate, (0, -1.6, 0), (3.5, 0.95, 0.28), wood[1], bevel=0.12)
    chip(plate, (0, -2.5, 0), (3.3, 0.88, 0.26), wood[0], bevel=0.12)
    for x in (-1.45, 1.45):
        plate.box((x, -2.05, 0), (0.26, 1.7, 0.4), dark)
    for side in (-1, 1):  # the biome's own sign, painted on both faces
        rune(plate, code, 0.62, lambda a, u, side=side: (a * side, -2.72 + u, side * 0.15), look["flag"])
    kit.mesh(s_name, s)
    kit.mesh(f"{s_name}_PLATE", plate, solid=False, anim="Sway")
    kit.fit(s_name, f"{s_name}_PLATE", (3, 5.82, 0))
    settle(kit, s_name, biome, 0.8 if biome in ("Verdant Valley", "Hollowfen", "Frostveil") else 1.15)
    if biome == "Sunscar":
        kit.mesh("RD_SS_FLAG", pennant(look["flag"]), solid=False, anim="Sway")
        kit.fit(s_name, "RD_SS_FLAG", (0, 14.3, 0.1))


def spots(survey, land):
    """Where pieces go: (biome, kind, x, z, yaw towards the road)."""
    scale, places, out, used = build_land.SCALE, survey.places, [], []
    turn = 0
    keep = [(p["x"] * scale, -p["y"] * scale, p["radius"] * scale) for p in places["sites"]]
    keep = np.array(keep + [(p["x"] * scale, -p["y"] * scale, 170) for p in places["landmarks"]])
    decks = [p for r in places["roads"].values() for p in r["points"] if p[3]] + [p for d in places["docks"] for p in d]
    decks = np.array([(p[0] * scale, -p[1] * scale) for p in decks])

    lots = [(q["x"], q["z"], math.hypot(q["wide"], q["deep"]) / 2 + 6) for town in survey.towns for q in town["lots"]]
    lots = np.array(lots + [(a["x"], a["z"], 75) for a in survey.plots if a.get("set") == "arena"])

    def built(x, z):
        """On a town's lot or in an action spot. Town streets are roads to the survey, so those are clear already."""
        return (np.hypot(x[:, None] - lots[:, 0], z[:, None] - lots[:, 1]) < lots[:, 2]).any(1)

    def flat(x, z):
        """Even ground right across the drift, on the finished land mesh."""
        return land.height(x, z) - min(land.lowest(x, z, reach) for reach in (2.5, 5)) < 1.5

    def far(x, z, room):
        return (np.hypot(keep[:, 0] - x, keep[:, 1] - z) > keep[:, 2] + room).all()
    for road in places["roads"].values():
        pts = np.array([(p[0] * scale, -p[1] * scale) for p in road["points"]])
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        # Both verges of every road point at once: on level dry ground, clear of roads, bridges and sites.
        side = np.array([1, -1])[:, None]
        px = pts[:, 0] - t[:, 1] * side * (road["width"] / 2 + CLEAR)
        pz = pts[:, 1] + t[:, 0] * side * (road["width"] / 2 + CLEAR)
        around = np.stack([build_land.shape(survey, (px + a).ravel(), (pz + b).ravel()) for a, b in ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3))])
        past, _ = survey.road(px.ravel(), pz.ravel())
        good = ((np.ptp(around, axis=0) < 2.6) & (around.min(0) > 8) & (past > CLEAR - 1.5) & ~built(px.ravel(), pz.ravel())).reshape(px.shape)
        clear = np.array([far(x, z, 14) for x, z in pts])

        def put(i, kind, turn):
            for k in ((0, 1) if turn % 2 else (1, 0)):
                x, z, s = px[k, i], pz[k, i], (1, -1)[k]
                if clear[i] and good[k, i] and flat(x, z) and np.hypot(*(decks - (x, z)).T).min() > 48 and far(x, z, 6) and all(math.dist((x, z), q) > 150 for q in used):
                    u, v = np.clip(np.round((np.array([x, z]) + build_land.HALF) / build_land.CELL).astype(int), 0, build_land.GRID - 1)
                    to_road = (t[i, 1] * s, -t[i, 0] * s)
                    # Signs keep the road along Z; lamps reach their arm and stones turn their face over it.
                    yaw = {"SIGN": math.atan2(t[i, 0], t[i, 1]), "LAMP": math.atan2(*to_road), "STONE": math.atan2(-to_road[1], to_road[0])}[kind]
                    out.append((build_land.BIOMES[int(survey.biome[v, u])], kind, x, z, math.degrees(yaw)))
                    used.append((x, z))
                    return True
            return False
        edges = np.nonzero(np.diff(clear.astype(int)))[0]
        for n, e in enumerate(edges):  # a sign within 160 studs of each place where the road leaves a site
            step = 1 if clear[e + 1] else -1
            for i in range(e, e + step * 20, step):
                if 0 <= i < len(pts) and put(i, "SIGN", n):
                    break
        since = 0
        for i in range(1, len(pts)):
            since += math.dist(pts[i], pts[i - 1])
            if any(math.dist(pts[i], q) < EVERY * 0.75 for q in used):
                since = min(since, EVERY * 0.6)
            if since >= EVERY and put(i, ("LAMP", "LAMP", "STONE")[turn % 3], turn):
                since, turn = 0, turn + 1
    return out


def main():
    from bridges import Land  # bridges.py itself needs this file first
    kit = Set("road_furniture")
    survey = prop_tools._survey = build_land.Survey()
    for biome in LOOK:
        for make in (lamp, waystone, signpost):
            make(kit, biome)
    for biome, kind, x, z, yaw in spots(survey, Land(survey)):
        kit.place(f"RD_{LOOK[biome]['code']}_{kind}", x, z, yaw, sink=0.4, scale=SIZE[kind])
    for name, m in kit.meshes.items():
        print("MESH", name, m["triangles"], sum(p["mesh"] == name for p in kit.placements))
    kit.finish()


if __name__ == "__main__":
    main()
