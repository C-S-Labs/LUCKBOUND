"""All modelled water of the world: the pieces that run, how a set says where water runs, and the still version of both.

Running water is a band modelled along its own way: z counts steps of its journey, x lies across it and y stands out of it. The
band repeats every PERIOD steps. In the game each step hangs on a bone; the bones travel along the path of the fall and jump
back by one period, which cannot be seen, so the modelled strands themselves come down and stretch as they gain speed. Steps are
equal in time, not in length: that is where the weight comes from.

    water.fall(kit, "WL_FALLS", at=(0, 15, 8), yaw=0, out=8, drop=13, wide=3)  # two lines give a set running water
    water.mesh(kit, "WL_FALLS", effect="Fall")  # and its still version, seen from far and with effects off

Run as a set of its own this file exports the pieces themselves (WATER_*). The game side is Water.luau.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape
from sculpt_tools import mix

DEEP, MID, LIGHT, PALE, FOAM = 0x4593BE, 0x6DB9DA, 0xA2DDEE, 0xC9EDF4, 0xF6FDFD
PERIOD, SHOWN = 4, 8  # steps in one repeat; steps between the lip and the landing
PULL = 58.0  # studs a second, each second: a little less than the game's own, so eyes can follow
TAU = 2 * math.pi


# ---------------------------------------------------------------- the pieces
def strand(s, middle, radius, sides, sub, foam, steps=SHOWN + PERIOD, flat=0.75, seed=0):
    """One round strand in long clean stripes of colour. middle(z) gives x and y, radius(z) its thickness. foam lists the slivers of
    white that ride on it: where one starts, how long it is, the side it lies on, how far it winds round, its half width there."""
    r, n = np.random.default_rng(seed), steps * sub
    tint = r.uniform(-0.12, 0.12, sides)
    pts, faces, colors = [], [], []
    for k in range(n + 1):
        z = k / sub
        (x, y), q = middle(z), radius(z)
        pts += [(x + math.cos(TAU * i / sides) * q, y + math.sin(TAU * i / sides) * q * flat, z) for i in range(sides)]
    for k in range(n):
        for i in range(sides):
            j, a = (i + 1) % sides, TAU * (i + 0.5) / sides
            faces.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
            up = min(max(math.sin(a) * 0.5 + 0.5 + tint[i], 0), 1)
            colors.append(mix(DEEP, MID, up * 2) if up < 0.5 else mix(MID, LIGHT, up * 2 - 1))
    s.poly(pts, faces, colors)
    for z0, long, a0, wind, half, color in foam:
        for first in range(0, steps, PERIOD):
            pts, m = [], max(3, round(long * sub))
            for j in range(m + 1):
                t = j / m
                z, w = z0 + first + t * long, half * math.sin(math.pi * t ** 0.7) ** 0.8  # broad at the head, long and thin behind
                if z > steps:
                    break
                (x, y), q = middle(z), radius(z) * 1.05 + 0.004
                pts += [(x + math.cos(a) * q, y + math.sin(a) * q * flat, z) for a in (a0 + wind * t - w, a0 + wind * t, a0 + wind * t + w)]
            rows = len(pts) // 3
            if rows > 1:
                s.poly(pts, [(j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3) for j in range(rows - 1) for i in (0, 1)], color)
    return s


def turnwise(k, phase, much):
    """A wander that comes back to where it began after one period."""
    return lambda z: much * math.sin(TAU * k * z / PERIOD + phase)


def bead(s, x, y, z, size, long, color=PALE):
    """A drop pulled long by its speed."""
    ring = [(math.cos(a) * size, math.sin(a) * size) for a in np.arange(3) * TAU / 3]
    pts = [(x, y, z + long * 0.35)] + [(x + a, y + b, z) for a, b in ring] + [(x, y, z - long * 0.65)]
    return s.poly(pts, [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], color)


def band(ropes, sub, web=True, beads=0, seed=1, sides=6):
    """Several strands side by side with a thin skin of water between them. x runs from -0.5 to 0.5."""
    s, r = Shape(), np.random.default_rng(seed)
    if sub == 1:  # the still version, seen from far
        sides, beads = sides - 1, beads // 6
    if web:
        n, cols = (SHOWN + PERIOD) * sub, (-0.42, -0.21, 0, 0.21, 0.42)
        lean = [r.uniform(0, TAU) for _ in cols]
        edge = lambda z, i: (0.86 + 0.14 * math.sin(TAU * z / PERIOD + lean[i])) if i in (0, 4) else 1  # noqa: E731
        for y, back in ((0.0, False), (-0.05, True))[: 1 if sub == 1 else 2]:
            pts = [(x * edge(k / sub, i), y + (0 if back else 0.03 * math.sin(TAU * k / sub / PERIOD * 2 + lean[i])), k / sub) for k in range(n + 1) for i, x in enumerate(cols)]
            faces = [(k * 5 + i, (k + 1) * 5 + i, (k + 1) * 5 + i + 1, k * 5 + i + 1) for k in range(n) for i in range(4)]
            tone = r.uniform(0, 0.8, 4)
            s.poly(pts, [f[::-1] for f in faces] if back else faces, [mix(DEEP, MID, tone[i]) for k in range(n) for i in range(4)])
    for x, thick, wander, k in ropes:
        p, q = r.uniform(0, TAU), r.uniform(0, TAU)
        sway, swell = turnwise(k, p, wander), turnwise(1 if k > 1 else 2, q, 0.3)
        foam = [(r.uniform(0, PERIOD), r.uniform(1.3, 2.4), r.uniform(0.7, 2.4), r.uniform(-0.8, 0.8), r.uniform(0.3, 0.55), FOAM),
                (r.uniform(0, PERIOD), r.uniform(0.8, 1.5), r.uniform(0.2, 2.9), r.uniform(-0.8, 0.8), r.uniform(0.16, 0.3), FOAM),
                (r.uniform(0, PERIOD), r.uniform(1.2, 2.2), r.uniform(3.6, 5.6), 0.5, 0.4, PALE)]
        strand(s, lambda z: (x + sway(z), 0.03 + 0.02 * math.sin(TAU * z / PERIOD + q)), lambda z: thick * (1 + swell(z)), sides, sub, foam[:1] if sub == 1 else foam, seed=int(p * 1000))
    spots = [(r.uniform(-0.62, 0.62), r.uniform(0.05, 0.3), r.uniform(0, PERIOD), r.uniform(0.016, 0.034)) for _ in range(beads)]
    for turn_ in range((SHOWN + PERIOD) // PERIOD):
        for x, y, z, size in spots:
            bead(s, x, y, z + turn_ * PERIOD, size, 0.3)
    return s


PIECES = {
    "WATER_TONGUE": lambda sub=3: band([(-0.36, 0.085, 0.05, 1), (-0.12, 0.12, 0.05, 1), (0.13, 0.105, 0.06, 2), (0.37, 0.075, 0.05, 1)], sub, beads=7),
    "WATER_SHEET": lambda sub=3: band([(x, t, 0.025, k) for x, t, k in ((-0.44, 0.07, 1), (-0.3, 0.1, 1), (-0.14, 0.08, 2), (0.02, 0.105, 1), (0.17, 0.08, 1), (0.31, 0.095, 2), (0.45, 0.065, 1))], sub, beads=12, seed=5, sides=5),
    "WATER_ROPE": lambda sub=3: band([(0, 0.34, 0.12, 1)], sub, web=False, beads=3, seed=9),
}


def collar(n=11, seed=3):
    """Churned foam round the place where water lands: a wreath of round lumps, about one stud from the middle. Two of these turn
    against each other."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(n):
        a, far, size = TAU * (k + r.uniform(-0.25, 0.25)) / n, r.uniform(0.78, 1.08), r.uniform(0.2, 0.36)
        rings = [(1.0, 0.0), (0.86, 0.42), (0.5, 0.74)]
        pts = [(math.cos(t) * size * q, size * h, math.sin(t) * size * q) for q, h in rings for t in np.arange(7) * TAU / 7] + [(0, size * 0.86, 0)]
        faces = [(j * 7 + i, (j + 1) * 7 + i, (j + 1) * 7 + (i + 1) % 7, j * 7 + (i + 1) % 7) for j in range(2) for i in range(7)] + [(14 + i, 21, 14 + (i + 1) % 7) for i in range(7)]
        s.poly([(x + math.cos(a) * far, y, z + math.sin(a) * far) for x, y, z in pts], faces, [mix(PALE, FOAM, 0.2 + 0.4 * j) for j in range(2) for _ in range(7)] + [0xFFFFFF] * 7)
    return s


def ring(n=40, wide=0.05, high=0.035):
    """One ripple: a low rounded wave round a circle of radius 1, pale on its crest."""
    s = Shape()
    prof = [(1 - wide * 1.6, 0), (1 - wide * 0.3, high), (1 + wide * 0.5, high * 0.8), (1 + wide, 0)]
    pts = [(math.cos(TAU * k / n) * q, h, math.sin(TAU * k / n) * q) for k in range(n) for q, h in prof]
    faces, colors = [], []
    for k in range(n):
        for i in range(3):
            faces.append((k * 4 + i, k * 4 + i + 1, (k + 1) % n * 4 + i + 1, (k + 1) % n * 4 + i)[::-1])
            colors.append((LIGHT, FOAM, MID)[i])
    return s.poly(pts, faces, colors)


def crest(seed=2):
    """One wave of open water, 1 long in x, running towards +z: a smooth back, a steeper face, and foam that breaks along part of it."""
    s, r, n = Shape(), np.random.default_rng(seed), 14
    prof = [(-0.34, -0.03), (-0.17, 0.34), (-0.03, 0.86), (0.05, 1.0), (0.11, 0.8), (0.17, 0.3), (0.24, -0.03)]
    pts = []
    for k in range(n + 1):
        x = k / n - 0.5
        tall = math.cos(math.pi * x) ** 1.4 * (0.85 + 0.2 * math.sin(9 * x + 1))
        pts += [(x, h * tall if h > 0 else h, z * (0.55 + 0.45 * tall) + 0.16 * math.cos(math.pi * x) - 0.1) for z, h in prof]
    m = len(prof)
    faces, colors = [], []
    for k in range(n):
        foam = 1 < k < 12
        for i in range(m - 1):
            faces.append((k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i))
            colors.append(FOAM if foam and i == 3 else mix(0x2E86BE, 0x9AD6E8, (0, 0.2, 0.6, 1, 0.8, 0.3)[i]))
    return s.poly(pts, faces, colors)


def streak(seed=4):
    """A long flat mark of foam that lies along a current: 1 long in z, about 0.3 wide."""
    s, r = Shape(), np.random.default_rng(seed)
    for x, z, long, wide in ((0, 0, 1, 0.1), (-0.12, -0.12, 0.5, 0.06), (0.13, 0.2, 0.42, 0.055)):
        half = [(-0.5, 0), (-0.28, 0.75), (0.05, 1), (0.3, 0.6), (0.5, 0)]
        side = [(x + 0.05 * math.sin(7 * (z + t * long)) + wide * w, 0, z + t * long) for t, w in half] + [(x + 0.05 * math.sin(7 * (z + t * long)) - wide * w, 0, z + t * long) for t, w in half[3:0:-1]]
        s.poly(side, [tuple(range(len(side)))], FOAM)
    return s


PIECES.update(WATER_COLLAR=lambda sub=0: collar(), WATER_RING=lambda sub=0: ring(), WATER_CREST=lambda sub=0: crest(), WATER_STREAK=lambda sub=0: streak())


# ---------------------------------------------------------------- where it runs
def flight(out, up, drop):
    """Seconds from the lip to the landing."""
    return (up + math.sqrt(up * up + 2 * PULL * drop)) / PULL


def bend(shape, w, shift=0.0):
    """A band laid along the path of the fall w, in the axes of the mesh that carries it."""
    s, T = Shape(), flight(w["out"], w["up"], w["drop"])
    a = math.radians(w["yaw"])
    pts = []
    for x, y, z in shape.verts:
        t = min(max((z - PERIOD + shift) / SHOWN, 0), 1) * T
        vy = w["up"] - PULL * t
        v = np.array([vy, w["out"]]) / math.hypot(vy, w["out"])  # along the way, as up and out
        q, h = w["out"] * t + v[0] * -y * w["thick"], w["up"] * t - PULL * t * t / 2 + v[1] * y * w["thick"]
        px, pz = x * w["wide"], q
        pts.append((w["at"][0] + px * math.cos(a) + pz * math.sin(a), w["at"][1] + h, w["at"][2] - px * math.sin(a) + pz * math.cos(a)))
    # What has not left the lip yet, or has landed, is folded up at one end: leave it out.
    z = [min(max(v[2] - PERIOD + shift, 0), SHOWN) for v in shape.verts]
    seen = [i for i, f in enumerate(shape.faces) if len({z[c] for c in f}) > 1]
    return s.poly(pts, [shape.faces[i] for i in seen], [shape.colors[i] for i in seen])


def current(inner, outer, count, long, wide, color, high=0.0, seed=4):
    """Long marks on a ring of water, each along the way the water runs. With high they are low waves instead of flat foam. The ring
    turns about its middle (turning()), so the current is seen to run."""
    s, r = Shape(), np.random.default_rng(seed)
    for k in range(count):
        a, q, size, w = TAU * (k + r.uniform(-0.4, 0.4)) / count, r.uniform(inner, outer), r.uniform(*long), r.uniform(*wide)
        bow = r.uniform(-0.04, 0.04) * size
        rows, pts = 13, []
        for j in range(rows):
            t = j / (rows - 1)
            half = w * math.sin(math.pi * t ** 0.75) ** 0.8 if 0 < j < rows - 1 else 0
            b, m = a + (t - 0.5) * size / q, q + bow * math.sin(math.pi * t) * 2
            pts += [(math.sin(b) * e, high * half / w if i == 1 else 0.0, math.cos(b) * e) for i, e in enumerate((m - half, m + half * 0.2, m + half))]
        s.poly(pts, [(j * 3 + i, (j + 1) * 3 + i, (j + 1) * 3 + i + 1, j * 3 + i + 1)[::-1] for j in range(rows - 1) for i in (0, 1)],
               [c for _ in range(rows - 1) for c in (color if isinstance(color, tuple) else (color, color))])
    return s


def _note(kit, mesh, row):
    if not hasattr(kit, "waters"):
        kit.waters = {}
    kit.waters.setdefault(mesh, []).append(row)
    if mesh in kit.meshes:
        kit.meshes[mesh]["water"] = kit.waters[mesh]
    return row


def fall(kit, mesh, at, yaw=0, out=8, up=0, drop=10, wide=3, thick=None, piece="TONGUE", land=1.0, phase=0.0, light=False):
    """Water that leaves `at` in the direction yaw. land is the size of the foam where it lands, 0 for none; light: it turns to
    light on the way instead of landing."""
    return _note(kit, mesh, dict(k="fall", at=[round(float(v), 3) for v in at], yaw=yaw % 360, out=out, up=up, drop=round(float(drop), 3), wide=wide,
                                 thick=thick or wide, piece="WATER_" + piece, land=land, phase=phase, **({"light": True} if light else {})))


def rings(kit, mesh, at, inner, outer, count=3, every=2.6):
    """Ripples that widen from one radius to another."""
    return _note(kit, mesh, dict(k="rings", at=[round(float(v), 3) for v in at], inner=inner, outer=outer, count=count, every=every))


def glints(kit, mesh, at, radius):
    """Sparks of sunlight here and there on a round surface."""
    return _note(kit, mesh, dict(k="glints", at=[round(float(v), 3) for v in at], r=radius))


def splash(kit, mesh, at, wide=1.0, fast=20, foam=True):
    """Something keeps breaking the surface here: foam, drops, spray and ripples. fast is how hard it strikes, in studs a second."""
    return _note(kit, mesh, dict(k="splash", at=[round(float(v), 3) for v in at], wide=wide, fast=fast, **({"foam": True} if foam else {})))


def afloat(kit, mesh, rise=0.08, period=4.0):
    """The whole mesh rises and sinks on the water, as lilies do."""
    return _note(kit, mesh, dict(k="afloat", rise=rise, period=period))


def plain(kit, mesh):
    """No drawn shapes on this one: its neighbours meet it at an angle and the drawing would break off at the seam."""
    return _note(kit, mesh, dict(k="plain"))


def turning(kit, mesh, period):
    """The whole mesh turns about its own middle once in so many seconds (negative: the other way): a current round a circle."""
    return _note(kit, mesh, dict(k="turn", period=period))


def still(kit, mesh, sub=1):
    """Everything said about this mesh so far, modelled as it stands at one moment. Give this to kit.mesh under the same name."""
    s = Shape()
    for w in kit.waters[mesh]:
        if w["k"] == "fall":
            s.add(bend(PIECES[w["piece"]](sub), w, w["phase"] * PERIOD))
            if w["land"]:
                T, a = flight(w["out"], w["up"], w["drop"]), math.radians(w["yaw"])
                s.add(collar(), (w["at"][0] + math.sin(a) * w["out"] * T, w["at"][1] - w["drop"], w["at"][2] + math.cos(a) * w["out"] * T), scale=w["land"])
    return s


def mesh(kit, name, shape=None, **how):
    """kit.mesh for water: it keeps its own colours, whatever the scheme of the set, and carries what was said about it. Without a
    shape it is the still version."""
    grade, kit.grade = kit.grade, None
    kit.mesh(name, still(kit, name) if shape is None else shape, solid=False, **how)
    kit.grade = grade
    if name in getattr(kit, "waters", {}):
        kit.meshes[name]["water"] = kit.waters[name]


def carried(kit, name):
    """For a mesh made with kit.mesh in the colours of its set: call right after it."""
    kit.meshes[name]["water"] = kit.waters[name]


def build():
    kit = Set("water")
    for name, make in PIECES.items():
        kit.mesh(name, make(), solid=False, smooth=70)
        kit.free(name)
    kit.finish()


if __name__ == "__main__":
    build()
