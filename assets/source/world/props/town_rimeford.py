"""Rimeford, Frostveil: black log houses under steep snow-loaded roofs, on two shelves either side of the climbing road.
Skyline: the Stave Beacon, five stacked gables with a fire at the top. Shop: the Icehouse, a dome of cut ice with a crown
of blue crystal. Town planning and a few plain parts: town_wayhaven.py.

A building is a House: its own solid, the lit panes (one mesh, <NAME>_GLOW), and the parts that hang on it (doors, chimney
pots, icicles, fish, banners, snow that blows off the ridge). All three go along when one House is added to another.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
import cover_frostveil
import prop_tools
from prop_tools import Shape, turn
from town_wayhaven import Town, gable_wall, lathe, plank, shade, star, under

LOG, STONE, TRIM, RED, IRON = 0x5C4640, 0x7B88A3, 0x8A5A3C, 0xBC3F2E, 0x3B4150
# Snow keeps to the biome's cooler tones; its edges and undersides are in shadow, never white.
SLATE, SNOW, SNOW_LOW, SNOW_DEEP = (0x4A5A78, 0x42516D, 0x526384, 0x475672), 0xCBD7E3, 0xB7C6D7, 0xA3B4C9
MELT = 0xBCC5CF  # thin snow over trodden ground
FIRE, CUT, OCHRE, HEMP, FUR, DARK = 0xFFC25E, 0xA8794F, 0xCB9444, 0xB39B6E, 0x9B7B5C, 0x2B2830
ICE = (0x8FBAD2, 0xA0C8DB, 0x7DAAC6, 0xAED0DE)
FISH = (0x8FA9BC, 0xA8957C, 0x7F9BB2)


class House(Shape):
    """A Shape that also carries lit panes and fitted parts, (mesh, at, yaw, scale), and slots for goods."""

    def __init__(self):
        super().__init__()
        self.glow, self.parts, self.slots = Shape(), [], []

    def add(self, other, at=(0, 0, 0), yaw=0, scale=1.0):
        super().add(other, at, yaw, scale)
        if isinstance(other, House):
            self.glow.add(other.glow, at, yaw, scale)
            self.parts += [(m, tuple(turn(np.array(p, float) * scale, yaw) + np.array(at, float)), y + yaw, q * scale) for m, p, y, q in other.parts]
            self.slots += [(n, tuple(turn(np.array(p, float) * scale, yaw) + np.array(at, float)), size, item, y + yaw, kind) for n, p, size, item, y, kind in other.slots]
        return self

    def part(self, mesh, at, yaw=0, scale=1.0):
        self.parts.append((mesh, at, yaw, scale))
        return self

    def show(self, slot, at, size, item=None, yaw=0, kind="goods"):
        """A place for something that can be swapped: see Set.show."""
        self.slots.append((slot, at, size, item, yaw, kind))
        return self


# ---------------------------------------------------------------- parts of a house
def solid(s, points, faces, color):
    """Closed shape; turns all faces outward together."""
    p = np.array(points, float)
    vol = sum(np.dot(p[f[0]], np.cross(p[f[i]], p[f[i + 1]])) for f in faces for i in range(1, len(f) - 1))
    return s.poly(points, faces if vol > 0 else [f[::-1] for f in faces], color)


def loft(s, rings, color):
    """Skin through rings of equal length, both ends closed. color: one, or a function of (gap, side)."""
    n, pick = len(rings[0]), color if callable(color) else lambda i, k: color
    faces, tones = [], []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
            tones += [pick(i, k)] * 2
    last = (len(rings) - 1) * n
    faces += [tuple(reversed(range(n))), tuple(range(last, last + n))]
    return solid(s, [p for r in rings for p in r], faces, tones + [pick(0, 0), pick(len(rings) - 2, 0)])


def pipe(s, path, radii, color, sides=6, flat=1.0):
    """Bent round bar, rope, limb or tongue of flame. flat squashes it."""
    path, rings, u = [np.array(p, float) for p in path], [], None
    for i, (p, r) in enumerate(zip(path, radii)):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        u = np.cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)) if u is None else u - t * np.dot(u, t)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        rings.append([p + (u * math.cos(a) + v * math.sin(a) * flat) * max(r, 0.03) for a in np.arange(sides) * 2 * math.pi / sides])
    return loft(s, rings, color)


def timber(s, a, b, thick, color=LOG, end=CUT, sides=8, seed=0):
    """Round log with pale sawn ends."""
    first, axis = len(s.faces), np.array(b, float) - np.array(a, float)
    axis /= np.linalg.norm(axis)
    s.beam(a, b, thick, color, sides)
    v = np.array(s.verts[-2 * sides:])
    low = len(s.verts) - 2 * sides
    for k in range(first, len(s.faces)):
        p = v[[i - low for i in s.faces[k]]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if abs(np.dot(n, axis)) > 0.95 * np.linalg.norm(n):
            s.colors[k] = shade(end, 0.92 + 0.05 * (seed % 4))
    return s


def logs(s, w, d, y0, y1, color=LOG, at=(0, 0), size=1.7):
    """Log walls: courses of round logs with sawn, crossing ends, over dark chinking."""
    s.box((at[0], (y0 + y1) / 2, at[1]), (w - 1.1, y1 - y0, d - 1.1), shade(color, 0.6))
    rng = np.random.default_rng(int(w * 10 + d))
    n = max(1, round((y1 - y0) / size))
    q = (y1 - y0) / n
    for k in range(n):
        y = y0 + (k + 0.5) * q
        for e in (-1, 1):
            long, deep = (w / 2 + rng.uniform(0.9, 1.7), d / 2 + rng.uniform(0.9, 1.7))
            timber(s, (at[0] - long, y, at[1] + e * (d / 2 - 0.4)), (at[0] + long, y, at[1] + e * (d / 2 - 0.4)), q * 1.02, shade(color, rng.uniform(0.92, 1.16)), seed=k)
            y_ = max(y - q * 0.5, y0 + q * 0.3)
            timber(s, (at[0] + e * (w / 2 - 0.4), y_, at[1] - deep), (at[0] + e * (w / 2 - 0.4), y_, at[1] + deep), q * 0.98, shade(color, rng.uniform(0.88, 1.12)), seed=k + 1)
    return s


def stones(s, w, d, top=2.4, down=10, at=(0, 0), seed=1, color=STONE, size=3.1, rows=2):
    """Footing that runs into the slope, faced with cut stones and a worn cap course."""
    s.box((at[0], (top - down) / 2, at[1]), (w - 0.5, top + down, d - 0.5), shade(color, 0.66))
    rng, q = np.random.default_rng(seed), (top + 1.2) / rows
    for face in range(4):
        r = Shape()
        wide, deep = (w, d) if face % 2 == 0 else (d, w)
        for row in range(rows + 1):  # the last row is the cap
            y0, y1 = (-1.2 + q * row, -1.2 + q * (row + 1)) if row < rows else (top, top + 0.55)
            n = max(2, round(wide / size / (1 if row < rows else 1.5)))
            cut = np.linspace(-wide / 2, wide / 2, n + 1)
            cut[1:-1] += rng.uniform(-0.55, 0.55, n - 1) + (0.7 if row % 2 else 0)
            for a, b in zip(cut, cut[1:]):
                out, tone = deep / 2 + rng.uniform(0, 0.28) + 0.3 * (row == rows), shade(color, rng.uniform(0.88, 1.1) * (1.08 if row == rows else 1))
                r.hull([(x, y, deep / 2 - 1.2) for x in (a + 0.05, b - 0.05) for y in (y0 + 0.05, y1 - 0.05)] +
                       [(x, y, out) for x in (a + 0.22, b - 0.22) for y in (y0 + 0.18, y1 - 0.18)], tone)
        s.add(r, (at[0], 0, at[1]), face * 90)
    return s


def course(s, a, b, up, run, seed=0, wide=2.7, thick=0.55, tones=SLATE):
    """One row of split shakes along a to b, each running up the slope and dropping a little more or less than the next."""
    a, b, up, rng = np.array(a, float), np.array(b, float), np.array(up, float), np.random.default_rng(seed)
    long = np.linalg.norm(b - a)
    along, up = (b - a) / long, up / np.linalg.norm(up)
    nrm = np.cross(along, up)
    nrm *= math.copysign(1, nrm[1])
    n = max(1, round(long / wide))
    cut = np.linspace(0, long, n + 1)
    cut[1:-1] += rng.uniform(-0.22, 0.22, n - 1) * long / n
    for p, q in zip(cut, cut[1:]):
        drop, tone = rng.uniform(-0.42, 0.3), shade(tones[rng.integers(len(tones))], rng.uniform(0.94, 1.06))
        s.hull([a + along * x + up * u + nrm * o for x in (p + 0.05, q - 0.05) for u, o in ((drop, 0), (drop + 0.08, thick), (run, 0.0), (run, 0.14))], tone)
    return s


def snow(length, profile, seed=1, deep=1.5, cover=(0.58, 0.8), base=0.7):
    """Snow lying on a roof of that profile, thick at the ridge, ends thinning out. The lower edge rolls gently and hangs over in
    a rounded, shadowed lip."""
    r, rng = Shape(), np.random.default_rng(seed)
    n = max(5, round(length / 2.3))
    (z0, y0), (z1, y1) = profile[-2:]
    run = math.hypot(z1 - z0, y1 - y0)
    dz, dy, nz, ny = (z0 - z1) / run, (y0 - y1) / run, (y1 - y0) / run, (z0 - z1) / run
    phase, wave = rng.uniform(0, 6.3, 4), rng.uniform(13, 18)
    rings = []
    for k in range(n + 1):
        x, end = length * (k / n - 0.5), min(1, 0.45 + 0.4 * min(k, n - k))
        half = []
        for side in (0, 1):
            c = cover[0] + (cover[1] - cover[0]) * (0.5 + 0.36 * math.sin(2 * math.pi * x / wave + phase[side]) + 0.14 * math.sin(2 * math.pi * x / wave * 2.6 + phase[side + 2]))
            c, t = (c * run - (1 - end) * 1.4), deep * end * (1 + 0.05 * math.sin(k * 1.9 + side))
            half.append([(z * dz + o * nz, y1 + z * dy + o * ny) for z, o in ((c - 1.4, base * 0.2), (c - 0.1, base * 0.7), (c + 0.45, base + t * 0.3), (c + 0.25, base + t * 0.78),
                                                                            (c - 0.7, base + t * 1.05), (c * 0.55, base + t * 0.95))])
        top = y1 + base + deep * end * 1.25 + 0.5
        rings.append([(x, y, z) for z, y in half[0]] + [(x, top, 0)] + [(x, y, -z) for z, y in reversed(half[1])] + [(x, y1 + 0.25, 0)])
    tone = [SNOW_DEEP, SNOW_DEEP, SNOW_LOW, shade(SNOW, 0.97), SNOW, SNOW]
    tone = tone + tone[::-1] + [SNOW_DEEP] * 2
    return loft(r, rings, lambda i, k: shade(tone[k], 1 - 0.008 * ((i * 5 + k * 3) % 4)))


def head(r, at, along, side, k=1.0):
    """Carved beast's head at the end of a gable board: the neck curls outward to a snout, with an ear and an ochre eye."""
    along = np.array(along, float)
    a0, p, w = math.atan2(along[1], along[2] * side), np.array(at, float), 1.25 * k
    ring = []
    for j in range(5):
        a = a0 - math.radians(17 * j)
        d = np.array((0, math.sin(a), math.cos(a) * side))
        u = np.array((0, math.cos(a), -math.sin(a) * side))
        ring.append([p + u * v * w + np.array((x, 0, 0)) for v in (-0.5, 0.5) for x in (-0.42 * k, 0.42 * k)])
        p, w = p + d * 1.15 * k, w * (0.9 if j < 3 else 1.5)
    for j in range(4):
        r.hull(ring[j] + ring[j + 1], shade(TRIM, 1.0 + 0.06 * j))
    m = sum(ring[4]) / 4
    r.hull([m + d * q * k + u * v * k + np.array((x * k, 0, 0)) for q, v, x in ((-0.5, 0.95, 0.5), (-0.5, 0.95, -0.5), (-0.4, -0.55, 0.5), (-0.4, -0.55, -0.5), (0.8, 0.6, 0.45), (0.8, 0.6, -0.45),
                                                                           (2.1, 0.15, 0.3), (2.1, 0.15, -0.3), (2.0, -0.35, 0.3), (2.0, -0.35, -0.3), (0.6, -0.55, 0.42), (0.6, -0.55, -0.42))], shade(TRIM, 1.22))
    r.hull([m + d * q * k + u * v * k + np.array((x * k, 0, 0)) for q, v, x in ((-0.7, 0.7, 0.3), (-0.7, 0.7, -0.3), (0.3, 0.8, 0.3), (0.3, 0.8, -0.3), (-1.1, 2.0, 0))], shade(TRIM, 1.05))
    r.box(m + d * 0.5 * k + u * 0.3 * k, (1.16 * k, 0.3 * k, 0.3 * k), OCHRE)


def roof(s, at, length, profile, yaw=0, seed=1, rows=2, cover=(0.58, 0.8), deep=1.5, thick=0.7, heads=(5.0, 5.0), wide=2.7, beams=True, blow=True, rafters=True, lap=2.9, tones=SLATE):
    """Shake courses showing below a load of snow, doubled gable boards crossing into beast heads, purlin and rafter ends.
    profile: (out, up) pairs from eave to ridge, mirrored; the ridge runs along X. heads: reach at the +X and the -X end, 0 for none."""
    r, seg = House(), list(zip(profile, profile[1:]))
    for side in (1, -1):
        for n, ((z0, y0), (z1, y1)) in enumerate(seg):
            run = math.hypot(z1 - z0, y1 - y0)
            uz, uy = (z1 - z0) / run, (y1 - y0) / run
            nz, ny = uy, -uz
            r.hull([(x, y0 + uy * u + ny * o, (z0 + uz * u + nz * o) * side) for x in (-length / 2, length / 2) for u, o in ((0, 0), (0, thick), (run, 0), (run, thick))], shade(tones[1], 0.72))
            last = n == len(seg) - 1
            bare = run * (1 - cover[0]) + 1.6 if last else run
            many = max(rows if last else 1, round(bare / lap))
            for j in range(many):
                u = bare * j / many - (0.35 if n == 0 and j == 0 else 0)
                p = [(x, y0 + uy * u + ny * thick, (z0 + uz * u + nz * thick) * side) for x in (-length / 2 + 0.45, length / 2 - 0.45)]
                course(r, *p, (0, uy, uz * side), bare / many * 1.12, seed * 50 + n * 9 + j + (side > 0) * 400, wide, tones=tones)
            for e in (-1, 1):  # gable boards: a broad one, and a narrow one lapped over its upper edge
                for w0, w1, x0, x1, c in ((-0.75, 0.75, 0, 0.7, TRIM), (0.55, 1.25, 0.1, 1.0, shade(TRIM, 1.18))):
                    r.hull([(e * (length / 2 + x), y0 + uy * u + ny * (thick * 0.4 + o), (z0 + uz * u + nz * (thick * 0.4 + o)) * side) for x in (x0, x1) for u in (-0.5 * (n == 0), run) for o in (w0, w1)], c)
                if beams and last:
                    for t in (0.12, 0.5):
                        timber(r, (e * (length / 2 + 0.95), y0 + uy * run * t - ny * 0.8, (z0 + uz * run * t - nz * 0.8) * side), (e * (length / 2 - 3.4), y0 + uy * run * t - ny * 0.8, (z0 + uz * run * t - nz * 0.8) * side), 1.05, shade(LOG, 1.1), sides=6)
        if rafters:
            (z0, y0), (z1, y1) = profile[:2]
            q = min(1, 2.6 / math.hypot(z1 - z0, y1 - y0))
            for k in range(max(2, round(length / 3.6))):
                x = -length / 2 + 2 + (length - 4) * k / (max(2, round(length / 3.6)) - 1)
                r.beam((x, y0 - 0.45, (z0 - 0.15) * side), (x, y0 + (y1 - y0) * q - 0.45, (z0 + (z1 - z0) * q) * side), 0.75, shade(TRIM, 0.86))
    (z0, y0), (z1, y1) = profile[-2:]
    run = math.hypot(z1 - z0, y1 - y0)
    along = np.array((0, (y1 - y0) / run, (z1 - z0) / run))
    timber(r, (-length / 2 - 0.9, y1 + thick * 0.4, 0), (length / 2 + 0.9, y1 + thick * 0.4, 0), 1.3, TRIM)
    for e, reach in ((1, heads[0]), (-1, heads[1])):
        for side in (1, -1) if reach else ():
            u, x = along * (1, 1, side), e * (length / 2 + (0.75 if side > 0 else 0.25))
            tip = np.array((x, y1 + 0.6, 0)) + u * reach * 0.55
            r.beam(np.array((x, y1 + 0.6, 0)) - u * 2.6, tip, 1.1, TRIM)
            head(r, tip, u, -side, reach / 5)
    r.add(snow(length - 1.2, profile, seed, deep, cover))
    if blow:
        r.part("RF_RIDGE_SNOW", (length / 2 - 2.4, y1 + thick + deep * 0.9, 0), 0, 0.8 + 0.2 * (deep > 1.2))
    return s.add(r, at, yaw)


def cladding(s, line, half, y0, z=0.0, color=LOG, wide=1.5, seed=0):
    """Upright boards on a gable that faces +Z, cut to the roof, their feet uneven, with cover strips over the joints."""
    rng, n = np.random.default_rng(seed), max(3, round(2 * half / wide))
    for k in range(n):
        x0, x1 = -half + 2 * half * k / n + 0.04, -half + 2 * half * (k + 1) / n - 0.04
        y, out = y0 - rng.uniform(0, 0.5), z + rng.uniform(0.16, 0.34)
        s.hull([(x, h, d) for x in (x0, x1) for h in (y, max(under(line, abs(x)) - 0.5, y + 0.4)) for d in (z - 0.2, out)], shade(color, rng.uniform(0.9, 1.14)))
        top = under(line, abs(x1)) - 0.9
        if k < n - 1 and top > y0 + 1:
            s.box((x1 + 0.04, (y0 + top) / 2, z + 0.32), (0.32, top - y0, 0.3), shade(color, 0.8))
    return s


def pane(w=3.0, h=3.2, bars=(1, 1), snowy=True, shutter=0, tone=TRIM, plain=False):
    """Window facing +Z on a wall at Z = 0: a dark opening, the lit panes on their own, a frame standing proud, a sill with snow on
    it. shutter: 1 for a pair, carved with an ochre lozenge. plain is for high or far walls."""
    r = House()
    r.box((0, 0, 0), (w, h, 0.3), DARK)
    for i in range(bars[0] + 1):
        for j in range(bars[1] + 1):
            pw, ph = w / (bars[0] + 1), h / (bars[1] + 1)
            r.glow.box((-w / 2 + pw * (i + 0.5), -h / 2 + ph * (j + 0.5), 0.17), (pw - 0.2, ph - 0.2, 0.14), FIRE)
    for x in (-1, 1):
        r.box((x * (w / 2 + 0.25), 0, 0.2), (0.6, h + 0.2, 1.0), tone)
    r.hull([(x, y, z) for z in (-0.3, 0.85) for x, y in ((-w / 2 - 0.85, h / 2), (w / 2 + 0.85, h / 2), (-w / 2 - 0.6, h / 2 + 0.7), (w / 2 + 0.6, h / 2 + 0.7), (0, h / 2 + 1.15))], shade(tone, 1.12))
    r.box((0, -h / 2 - 0.25, 0.4), (w + 1.5, 0.45, 1.6), shade(tone, 1.18))
    for x in () if plain else (-1, 1):
        r.box((x * (w / 2 + 0.1), -h / 2 - 0.75, 0.3), (0.5, 0.7, 0.8), shade(tone, 0.85), top=1)
    for k in range(bars[0]):
        r.box(((k + 1) * w / (bars[0] + 1) - w / 2, 0, 0.12), (0.24, h, 0.55), tone)
    for k in range(bars[1]):
        r.box((0, (k + 1) * h / (bars[1] + 1) - h / 2, 0.11), (w, 0.24, 0.5), tone)
    if snowy and not plain:
        r.hull([(x * (w / 2 + 0.6) * q, -h / 2 + y, 0.35 + z * q) for y, q in ((-0.05, 1), (0.22, 0.95), (0.42, 0.6)) for x in (-1, 1) for z in (-0.1, 0.75)], SNOW_LOW)
    if shutter:
        for x in (-1, 1):
            c = x * (w * 0.78 + 0.75)
            for j in (-1, 0, 1):
                r.box((c + j * w / 6, 0, 0.32 + 0.05 * (j == 0)), (w / 6 - 0.05, h + 0.3 - 0.2 * abs(j), 0.32), shade(RED, 0.9 + 0.07 * (j + 1)))
            for y in (-0.32, 0.32):
                r.box((c, y * h, 0.52), (w / 2 - 0.1, 0.32, 0.25), shade(RED, 0.72))
            r.hull([(c + a * 0.42, b * 0.6, z) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for z in (0.4, 0.62)], OCHRE)
    return r


def leaf(color, w=5.0, h=8.0):
    """Door leaf, hinged at the origin and reaching to +X, facing +Z: planks, strap hinges, studs and a ring."""
    r, n = Shape(), 5
    for k in range(n):
        r.box(((k + 0.5) * w / n, h / 2, 0.05 * (k % 2)), (w / n - 0.07, h - 0.12 * (k % 3), 0.5), shade(color, 1 - 0.07 * (k % 2) + 0.05 * (k % 3)))
    r.box((w / 2, h / 2, -0.1), (w - 0.2, h - 0.4, 0.4), shade(color, 0.55))
    for y in (h * 0.17, h * 0.8):
        r.hull([(x, y + q, z) for z in (0.2, 0.46) for x, q in ((0, -0.32), (0, 0.32), (w * 0.62, -0.2), (w * 0.62, 0.2), (w * 0.8, 0))], IRON)
        for x in (0.14, 0.4, 0.66):
            r.box((w * x, y, 0.48), (0.24, 0.24, 0.2), shade(IRON, 1.35), roll=45)
    r.cylinder((w - 0.8, h * 0.47, 0.25), 0.42, 0.22, IRON, 8, pitch=90)
    ring = [(w - 0.8 + math.sin(a) * 0.5, h * 0.47 - 0.5 + math.cos(a) * 0.5, 0.52) for a in np.arange(9) * math.pi / 4]
    for a, b in zip(ring, ring[1:]):
        r.beam(a, b, 0.17, shade(IRON, 1.4))
    return r


def doorway(part, w=5.0, h=8.0, scale=1.0, step=True, tone=TRIM, seed=0):
    """Frame, carved lintel, threshold and worn steps round a separate door leaf. Foot at the origin, facing +Z."""
    r, w, h = House(), w * scale, h * scale
    r.box((0, h / 2, -0.1), (w, h, 0.4), DARK)
    r.part(part, (-w / 2, 0.06, 0.35), 0, scale)
    for x in (-1, 1):
        r.box((x * (w / 2 + 0.55), h / 2, 0.35), (1.1, h, 1.5), tone)
        r.box((x * (w / 2 + 0.55), 0.7, 0.42), (1.4, 1.4, 1.75), shade(tone, 0.85))
        r.box((x * (w / 2 + 0.55), h - 0.5, 0.42), (1.35, 0.5, 1.7), OCHRE)
    r.hull([(x, y, z) for z in (-0.3, 1.35) for x, y in ((-w / 2 - 1.8, h), (w / 2 + 1.8, h), (-w / 2 - 1.4, h + 1.1), (w / 2 + 1.4, h + 1.1), (0, h + 1.9))], shade(tone, 1.12))
    for x in (-w * 0.32, 0, w * 0.32):
        q = 0.62 if x == 0 else 0.42
        r.hull([(x + a * q, h + 0.75 + b * q, z) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for z in (1.2, 1.5)], OCHRE if x == 0 else RED)
    if step:
        rng = np.random.default_rng(seed)
        r.box((0, -2.5, 0.9), (w + 2.2, 4.7, 4.4), shade(STONE, 0.66)).box((0, -3.6, 2.4), (w + 3.8, 4.6, 5), shade(STONE, 0.66))
        for y, z, wide, deep in ((-0.12, 1.6, w + 2.8, 3.4), (-1.25, 3.7, w + 4.4, 2.8)):
            cut = np.linspace(-wide / 2, wide / 2, 4) + (0, rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0)
            for a, b in zip(cut, cut[1:]):
                r.box(((a + b) / 2, y - 0.5, z), (b - a - 0.08, 1.2, deep), shade(STONE, rng.uniform(0.94, 1.12)), top=0.95)
    return r


def stack(s, x, z, y0, y1, size=3.4, seed=2):
    """Chimney of stone courses with a stepped cap. The pot on top is its own mesh: smoke rises from it."""
    rng, n = np.random.default_rng(seed), max(2, round((y1 - y0) / 2.6))
    for k in range(n):
        a, b = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        q = size + rng.uniform(-0.15, 0.2)
        s.box((x, (a + b) / 2, z), (q, b - a - 0.12, q), shade(STONE, rng.uniform(0.86, 1.1)), top=0.97)
    s.box((x, (y0 + y1) / 2, z), (size - 0.35, y1 - y0, size - 0.35), shade(STONE, 0.62))
    s.box((x, y1 + 0.35, z), (size + 1.1, 0.7, size + 1.1), shade(STONE, 1.12)).box((x, y1 + 1.0, z), (size + 0.2, 0.7, size + 0.2), STONE)
    s.hull([(x + a * (size / 2 + 0.4) * q, y1 + 0.7 + y, z + b * (size / 2 + 0.4) * q) for y, q in ((0, 1), (0.35, 0.95)) for a in (-1, 1) for b in (-1, 1)], SNOW_LOW)
    return s.part("RF_POT", (x, y1 + 1.3, z))


def tie(r, half, y, z=0.4, thick=1.1):
    """Cross beam on a gable with carved ends and pegs."""
    r.box((0, y, z), (half * 2, thick, 0.9), TRIM)
    for x in (-1, 1):
        r.hull([(x * (half + a), y + b, z + c) for a, b in ((-0.1, 0.55), (-0.1, -0.55), (1.0, 0.1), (0.7, -0.7)) for c in (-0.4, 0.4)], shade(TRIM, 1.15))
        r.box((x * (half - 0.9), y, z + 0.5), (0.4, 0.4, 0.3), CUT, roll=45)


# ---------------------------------------------------------------- buildings
def aframe():
    """Small house that is nearly all roof, gable to the street."""
    s, line = House(), [(15, 3.4), (11.5, 8.6), (0, 35)]
    stones(s, 21, 24, 2.4, 4, seed=1)
    logs(s, 19, 22, 2.4, 9)
    gable_wall(s, (0, 0, 0), 21.4, 19, line, shade(LOG, 0.8), 90)
    for z, turned in ((10.8, 0), (-10.8, 180)):
        g = House()
        cladding(g, line, 9.4, 9.6, 0, shade(LOG, 1.08), 1.6, 3 + turned)
        for y, half in ((9.8, 9.4), (18.8, 5.9), (26.4, 2.6)):
            tie(g, half, y)
        for x in (-1, 1):
            plank(g, (x * 7.4, 10.6), (x * 4.4, 18.2), 0.8, 0.5, TRIM, 0.45)
        g.add(pane(3.4, 4, shutter=1), (0, 14.5, 0.35))
        g.add(pane(2, 2.6, (1, 0)), (0, 22.7, 0.35))
        g.part("RF_ICICLES", (6.6, 17.9, 2.2), 0, 0.55)
        s.add(g, (0, 0, z), turned)
    roof(s, (0, 0, 0), 27, line, 90, 1)
    s.add(doorway("RF_DOOR"), (-3.6, 1.6, 11.2))
    s.add(pane(3.4, 3.4), (4.9, 5.9, 11.5))
    s.add(pane(3, 3), (0, 5.8, -11.5), 180)
    stack(s, 6, -5, 14, 36)
    # Left about: split logs stacked by the door, a broom, a snow shovel, a string of fish under the beam.
    for j in range(3):
        for k in range(3 - j):
            x, y = 6.6 + k * 1.35 + j * 0.68, 0.5 + j * 1.16
            timber(s, (x, y, 12.4), (x, y, 15.4 + 0.4 * ((j + 2 * k) % 3)), 1.3, shade(TRIM, 0.72 + 0.1 * ((j + k) % 3)), seed=j + k)
    pipe(s, [(1.7, 0.2, 13.8), (1.5, 7.4, 12.2)], [0.17, 0.17], CUT, 5)
    s.hull([(1.7 + a, 0.1 + b, 13.8 + c) for a, b, c in ((-0.8, 0, -0.3), (0.8, 0, -0.3), (-0.8, 0, 0.4), (0.8, 0, 0.4), (-0.6, 1.8, -0.5), (0.6, 1.8, -0.5), (0, 2.2, -0.4))], shade(TRIM, 1.2))
    s.part("RF_FISH_STRING", (2.6, 9.2, 12.4), 10)
    return s


def longhouse_porch():
    s = House()
    porch = [(9.4, 7.4), (6.6, 11.2), (0, 23)]
    logs(s, 12, 7, 2.4, 10.4, at=(0, 13.2), size=2)
    gable_wall(s, (0, 0, 9), 15.4, 11.6, porch, shade(LOG, 0.8), 90)
    g = House()
    cladding(g, porch, 5.7, 11.4, 0, shade(LOG, 1.12), 1.5, 9)
    tie(g, 5.8, 11.4)
    g.add(pane(2.4, 2.8, snowy=False), (0, 14.8, 0.35))
    s.add(g, (0, 0, 16.7))
    roof(s, (0, 0, 9.4), 20, porch, 90, 4, deep=1.1, heads=(4, 0), blow=False, rafters=False, wide=3.6)
    s.add(doorway("RF_DOOR"), (0, 1.6, 16.9))
    for x in (-1, 1):
        s.part("RF_BANNER", (x * 8.1, 11.4, 17.3), 0, 0.62)
    return s


def longhouse():
    """Family hall lying along the street, with a steep porch (its own mesh) and a smoke lantern on the ridge."""
    s, w, d = House(), 46, 22
    line = [(15.6, 7.2), (11.6, 12.4), (0, 33)]
    stones(s, w, d, 2.4, 4, seed=2, size=4.4)
    stones(s, 13, 8, 2.4, 4, at=(0, 13), seed=3)  # under the porch, so the levelled plot reaches the door
    top = under(line, d / 2)
    logs(s, w, d, 2.4, top, size=1.95)
    gable_wall(s, (0, 0, 0), w - 1.2, d - 0.6, line, shade(LOG, 0.8))
    for e in (-1, 1):
        g = House()
        cladding(g, line, 10.4, top + 0.5, 0, shade(LOG, 1.08), 2.0, 5 + e)
        for y, half in ((top + 0.2, 10.4), (22.8, 5.2)):
            tie(g, half, y)
        g.add(pane(3.6, 4.2, shutter=1), (0, 17.8, 0.35))
        g.add(pane(3, 3.2), (-5, 7.4, 0.8))
        g.add(pane(3, 3.2), (5, 7.4, 0.8))
        s.add(g, (e * (w / 2 - 0.5), 0, 0), e * 90)
    roof(s, (0, 0, 0), w + 5, line, 0, 3, cover=(0.62, 0.82), heads=(6, 6), wide=4.6)
    for x in (-16.6, -10.6, 10.6, 16.6):
        s.add(pane(3.4, 3.2), (x, 6.6, d / 2 + 0.4))
    for x in (-15, -5, 5, 15):
        s.add(pane(3.4, 3.2, plain=True), (x, 6.6, -d / 2 - 0.4), 180)
    s.part("RF_ICICLES", (13.6, 6.9, 15.9)).part("RF_ICICLES", (-15, 6.9, 15.9), 0, 0.9)
    # Smoke lantern: louvred, lit, under its own little roof.
    s.box((-9, 32.6, 0), (6, 7.2, 4.4), shade(LOG, 1.1))
    for z in (-1, 1):
        for x in (-2.8, 2.8):
            s.box((-9 + x, 33.2, z * 2.2), (0.7, 6.6, 0.7), TRIM)
        s.add(pane(3.4, 1.8, (2, 0), snowy=False), (-9, 34.4, z * 2.2), 0 if z > 0 else 180)
    roof(s, (-9, 0, 0), 8.4, [(4.4, 36.4), (0, 41.4)], 0, 5, 1, deep=0.9, thick=0.5, heads=(0, 0), beams=False, blow=False, rafters=False)
    return s.part("RF_POT", (-9, 42.4, 0), 0, 0.9).part("RF_LONGHOUSE_PORCH", (0, 0, 0))


def storehouse():
    """Food store on legs: small below, wide above."""
    s, line = House(), [(11.4, 20.6), (8.4, 24), (0, 38)]
    for x in (-5.6, 5.6):
        for z in (-5.6, 5.6):
            for k in range(3):
                s.box((x, -2.6 + k * 1.75, z), (4.8 - 0.45 * k, 1.7, 4.8 - 0.45 * k), shade(STONE, (0.92, 1.04, 0.97)[(k + (x > 0)) % 3]), yaw=3 * k - 4 * (z > 0), top=0.93)
            s.cylinder((x, 1.6, z), 1.15, 1.7, TRIM, 8, 0.95).cylinder((x, 2.9, z), 2.3, 0.6, shade(STONE, 1.15), 10, 2.1)  # mushroom cap keeps the rats out
    for x in (-6, 0, 6):
        timber(s, (x, 4, -8.6), (x, 4, 8.6), 1.2, TRIM)
    s.box((0, 4.6, 0), (15, 0.5, 15), shade(TRIM, 0.9))
    logs(s, 13, 13, 4.8, 13)
    for z in (-6.6, -2.2, 2.2, 6.6):
        timber(s, (-10.3, 13.3, z), (10.3, 13.3, z), 1.1, TRIM, sides=6)
    top = under(line, 8.8)
    logs(s, 17.6, 17.6, 13.8, top, shade(LOG, 1.15), size=1.9)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 6.2, 9.4, z * 7), (x * 8.6, 13.2, z * 9), 0.8, TRIM)
    gable_wall(s, (0, 0, 0), 16.8, 17, line, shade(LOG, 0.8), 90)
    for z, turned in ((8.5, 0), (-8.5, 180)):
        g = House()
        cladding(g, line, 7.6, top + 0.2, 0, shade(LOG, 1.1), 1.7, 21 + turned)
        tie(g, 7.8, top + 0.2)
        s.add(g, (0, 0, z), turned)
    roof(s, (0, 0, 0), 23, line, 90, 7)
    s.part("RF_ICICLES", (11.5, 20.3, 3), 90).part("RF_ICICLES", (-11.5, 20.3, -3), -90, 0.9)
    s.add(doorway("RF_DOOR", scale=0.92, step=False), (0, 5, 6.8))
    s.add(doorway("RF_DOOR", scale=0.62, step=False), (0, 14.4, 9.2))
    for x in (-5.8, 5.8):
        s.add(pane(2.2, 2.4), (x, 17.8, 9.4))
    for e in (-1, 1):
        s.add(pane(2.6, 2.6), (e * 9.4, 17.8, 0), e * 90)
    s.add(pane(2.6, 2.6), (0, 17.8, -9.4), 180)
    for k in range(4):
        s.box((0, 0.5 + k * 1.15, 13.4 - k * 1.5), (6.6, 0.45, 1.9), shade(TRIM, 1.1 + 0.08 * (k % 2)), yaw=(-1) ** k)
        s.hull([(x * q, 0.72 + k * 1.15 + y, 13.4 - k * 1.5 + z * q) for y, q in ((0, 1), (0.22, 0.8)) for x in (1.2, 3) for z in (-0.7, 0.8)], SNOW_LOW)
    for x in (-3.2, 3.2):
        s.hull([(x + e, y, z) for e in (-0.3, 0.3) for y, z in ((-3, 15.4), (-3, 14), (4.9, 7.4), (3.6, 7.4), (0.2, 14.8))], shade(TRIM, 0.9))
        s.box((x, 4.4, 13.6), (0.6, 7.6, 0.6), TRIM)
        s.beam((x, 7.9, 13.8), (x, 10.6, 7.6), 0.55, shade(TRIM, 1.15))
    # Hoist under the gable: the crate swings on its own rope.
    timber(s, (0, 27.6, 7), (0, 27.6, 15), 1, TRIM)
    s.beam((0, 24.4, 9), (0, 27.2, 12.4), 0.6, TRIM).cylinder((-0.35, 27, 13.9), 0.7, 0.7, IRON, 10, roll=-90)
    s.part("RF_HOIST_CRATE", (0, 26.7, 13.9))
    s.part("RF_FISH_STRING", (-6.4, 12.7, 9.4)).part("RF_FISH_STRING", (7.4, 12.7, 9.6), 20)
    barrel(s, (4.6, -0.4, 9), 0.95)
    return s


def barrel(s, at, k=1.0, lid=None):
    lathe(s, at, [(1.25 * k, 0), (1.5 * k, 1.0 * k), (1.58 * k, 1.8 * k), (1.5 * k, 2.6 * k), (1.25 * k, 3.6 * k), (1.05 * k, 3.6 * k), (1.05 * k, 3.35 * k)],
          lambda i, j: shade(TRIM, (1.0, 1.14, 1.06, 0.92)[j % 4]) if i < 4 else lid or shade(CUT, 0.95), 12)
    for y, r in ((0.7, 1.47), (2.9, 1.47)):
        lathe(s, (at[0], at[1] + y * k, at[2]), [(r * k, -0.18), (r * k + 0.1, -0.16), (r * k + 0.1, 0.16), (r * k, 0.18)], IRON, 12)


def dome(s, r, h, y0, sides=20, rows=8, at=(0, 0), seed=4):
    """Cut ice blocks in broken joints, their edges worn, each a little proud or shy of the next."""
    rng = np.random.default_rng(seed)
    for k in range(rows):
        t0, t1 = (math.pi / 2 * j / rows * 0.96 for j in (k, k + 1))
        n = max(7, round(sides * math.cos(t0)))
        for j in range(n):
            a0, a1 = (2 * math.pi * (j + e + (k % 2) * 0.5) / n for e in (0.012, 0.988))
            out, pts = 1 + rng.uniform(-0.008, 0.018), []
            for q, e in ((out, 0.09), (out * 0.975, 0), (0.88, 0)):
                g, u = (a1 - a0) * e, (t1 - t0) * e
                pts += [(at[0] + math.sin(a) * math.cos(t) * r * q, y0 + math.sin(t) * h * q, at[1] + math.cos(a) * math.cos(t) * r * q) for a in (a0 + g, a1 - g) for t in (t0 + 0.006 + u, t1 - 0.006 - u)]
            s.hull(pts, shade(ICE[rng.integers(4)], rng.uniform(0.93, 1.03)))
    lathe(s, (at[0], y0, at[1]), [(r * 0.95 * math.cos(math.pi / 2 * k / 8), h * 0.95 * math.sin(math.pi / 2 * k / 8)) for k in range(9)], shade(ICE[2], 0.72), 16)


def crystal(s, foot, tip, r, tone):
    """Six-sided prism with a slanted point; alternate faces a shade apart."""
    foot, tip = np.array(foot, float), np.array(tip, float)
    axis = (tip - foot) / np.linalg.norm(tip - foot)
    u = np.cross(axis, (0, 0, 1))
    u /= np.linalg.norm(u)
    v, long = np.cross(u, axis), np.linalg.norm(tip - foot)
    ring = [[foot + axis * long * (t + 0.05 * math.sin(k * 1.05) * (t > 0.5)) + (u * math.cos(k * math.pi / 3) + v * math.sin(k * math.pi / 3)) * r * q for k in range(6)] for t, q in ((0, 0.8), (0.3, 1.1), (0.72, 1.0), (0.98, 0.12))]
    return loft(s, ring, lambda i, k: shade(tone, (1.05, 0.9, 1.0)[k % 3] * (1.1 if i == 2 else 1)))


def icehouse():
    """The shop."""
    s = House()
    lathe(s, (0, 0, -4), [(24.3, -4), (24.0, 1.9), (21, 2.3)], shade(STONE, 0.66), 24)
    rng = np.random.default_rng(15)
    for y0, y1, r1 in ((-1.4, 0.5, 24.9), (0.5, 2.1, 24.6)):  # dark stone ring under the ice
        for k in range(26):
            a0, a1 = (2 * math.pi * (k + e + 0.5 * (y0 > 0)) / 26 for e in (0.02, 0.98))
            q = r1 + rng.uniform(0, 0.35)
            s.hull([(math.sin(a) * d, y, math.cos(a) * d - 4) for a in (a0, a1) for d, y in ((q, y0 + 0.15), (q, y1 - 0.18), (23, y0 + 0.05), (23, y1))], shade(STONE, rng.uniform(0.86, 1.1)))
    dome(s, 22, 26, 2.4, 20, 8, (0, -4))
    lathe(s, (0, 24.0, -4), [(9.8, 0.2), (10, 1.1), (9.2, 2.4), (6.6, 4.0), (3, 5.0), (0.4, 5.2)], lambda i, k: (SNOW_DEEP, SNOW_LOW, SNOW, SNOW, SNOW)[i], 16, step=0.93)
    lathe(s, (0, 2.4, -4), [(24.4, 0.2), (24.2, 1.3), (22.9, 2.3), (21.4, 2.5)], lambda i, k: (SNOW_DEEP, SNOW_LOW, SNOW)[i], 24, step=0.98)
    s.part("RF_ICEHOUSE_CRYSTALS", (0, 26, -4))
    # Timber mouth.
    line = [(12.4, 8), (9, 11.8), (0, 24.5)]
    stones(s, 19, 16, 2.4, 4, at=(0, 14), seed=5)
    logs(s, 17.6, 15, 2.4, 11.4, at=(0, 14.4), size=1.8)
    gable_wall(s, (0, 0, 11.6), 20.6, 17.4, line, shade(LOG, 0.8), 90)
    g = House()
    cladding(g, line, 7.6, 13, 0, shade(LOG, 1.12), 1.5, 31)
    tie(g, 7.9, 12.6, 0.6, 1.3)
    s.add(g, (0, 0, 21.9))
    roof(s, (0, 0, 11.4), 27, line, 90, 9, heads=(6, 0))
    s.add(doorway("RF_DOOR_ICE", 6.0, 8.6), (0, 1.6, 22.1))
    for x in (-1, 1):
        s.box((x * 6.9, 7.2, 24), (1.4, 14.6, 1.4), TRIM).box((x * 6.9, 1.6, 24), (2.1, 3.4, 2.1), STONE, top=0.9).box((x * 6.9, 12.6, 24), (1.9, 0.5, 1.9), OCHRE)
        s.beam((x * 6.9, 14.4, 24), (x * 6.9, 14.4, 20), 0.9, TRIM).beam((x * 6.9, 10.6, 24), (x * 4.2, 14, 23.4), 0.7, shade(TRIM, 1.12))
        s.beam((x * 6.9, 12, 24.4), (x * 6.9, 12, 26.4), 0.4, IRON).beam((x * 6.9, 10.6, 24.6), (x * 6.9, 11.8, 26), 0.3, IRON)
        s.part("RF_LANTERN", (x * 6.9, 11.9, 26.1))
        s.part("RF_ICICLES", (x * 11.6, 7.7, 14), 90 * x, 0.85)
    s.part("RF_ICEHOUSE_SIGN", (0, 20.6, 23.6)).part("RF_ICE_COUNTER", (-17.4, 0.2, 21.6), -12)
    s.beam((0, 21, 20), (0, 21, 24.6), 0.6, IRON)
    return s


def ice_yard():
    """Gantry with a block on the hook, and sawn blocks stacked beside it. Its own piece, so it finds level ground."""
    s = House()
    for z in (-6, 6):
        for x in (-1, 1):
            timber(s, (x * 6, -5, z), (x * 0.45, 21.6, z), 1.4, TRIM)
        timber(s, (-3.7, 8, z), (3.7, 8, z), 0.9, shade(TRIM, 1.15), sides=6)
        s.cylinder((0, 19.9, z - 0.8), 1.0, 1.6, HEMP, 8, pitch=90)
    timber(s, (0, 21, -9.6), (0, 21, 10.6), 1.6, TRIM)
    s.hull([(x * q, 21.6 + y, 0.5 + z * q) for y, q in ((0, 1), (0.5, 0.96), (1, 0.7)) for x in (-0.8, 0.8) for z in (-9, 9)], SNOW_LOW)
    s.cylinder((-0.4, 20, 0), 1, 0.8, IRON, 10, roll=-90)
    s.part("RF_ICE_HOOK", (0, 19.4, 0))
    for k, (x, y, z) in enumerate(((9.4, 0.2, -2.6), (9.8, -0.1, 2.6), (14.2, 0.3, -1.2), (10.4, 4.2, 0.1), (13.6, -0.2, 4.6), (0.4, 0.4, 0.2))):
        block(s, (x, y + 1.6, z), (4.1, 4.2, 4.6), shade(ICE[k % 2 * 2], 1 - k * 0.012), k * 7 - 12)
    s.box((10, 7.6, 0.4), (0.12, 5, 1.3), shade(IRON, 1.7), pitch=12, yaw=30).box((10, 10.4, 1.0), (0.5, 0.5, 2.2), TRIM, yaw=30)  # saw left standing in a block
    s.hull([(x * q, y, z * q) for y, q in ((-0.4, 1), (0.5, 0.95)) for x in (-2.8, 2.8) for z in (-3.2, 3.2)], shade(LOG, 1.2))
    return s


def block(s, at, size, color, yaw=0):
    """Sawn ice block with worn edges."""
    r, half = Shape(), np.array(size) / 2
    r.hull([half * (a, b, c) * (1 if i == 0 else 0.86, 1 if i == 1 else 0.86, 1 if i == 2 else 0.86) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1) for i in range(3)], color)
    return s.add(r, at, yaw)


def tier_(s, size, y0, eave, rise, seed, wide):
    """One storey of the beacon: post-and-board walls under two crossing gables."""
    s.box((0, (y0 + eave) / 2, 0), (size, eave - y0, size), shade(LOG, 0.78))
    half = size / 2
    line = [(half + 3.4, eave - 2.6), (half * 0.72, eave + 1.6), (0, eave + rise)]
    n = 5 if size > 20 else 3
    for face in range(4):
        r = House()
        for k in range(n + 1):
            r.box((-half + size * k / n, (y0 + eave) / 2, half), (1.1 if k in (0, n) else 0.7, eave - y0, 1.1), TRIM if k in (0, n) else shade(LOG, 0.9))
        for k in range(n):
            r.box((-half + size * (k + 0.5) / n, (y0 + eave) / 2, half), (size / n - 0.9, eave - y0, 0.4), shade(LOG, 1.05 + 0.08 * (k % 2)))
        tie(r, half - 0.4, y0 + 5.6, half + 0.2, 0.9)
        for x in ((-half / 2, half / 2) if size > 20 else (0,)):
            r.add(pane(2.6, 3.4, (1, 0), plain=True), (x, eave - 4.8, half + 0.3))
        r.add(pane(2.2, 3, (0, 1), plain=True), (0, eave + 3.6, half + 0.3))
        s.add(r, yaw=face * 90)
    for turned in (0, 90):
        gable_wall(s, (0, 0, 0), size + 0.4, size, line, shade(LOG, 1.05), turned)
        roof(s, (0, 0, 0), size + 5, line, turned, seed + turned, 1, (0.42, 0.66), 1.2, 0.6, (4.2, 4.2) if size > 16 else (3.4, 3.4), wide, False, False, False, 4.6)
    return s


def beacon():
    """Skyline landmark, 132 studs: a stave tower of stacked cross gables with a fire at the top. This is its foot and porch."""
    s = House()
    stones(s, 47, 47, 2.8, 4, seed=8, size=5.2, rows=2)
    logs(s, 38, 38, 3, 12, size=2.2)
    for a, b, y0, y1, seed in ((23.6, 19.8, 10.8, 16.4, 1), (20.3, 16, 15.6, 23, 2)):  # skirt roof
        s.hull([(x * q, y, z * q) for q, y in ((a, y0), (a - 0.2, y0 + 0.8), (b, y1), (b, y1 - 1)) for x in (-1, 1) for z in (-1, 1)], shade(SLATE[1], 0.72))
        for face in range(4):
            r, up = Shape(), np.array((0, y1 - y0 - 0.8, b - a + 0.2))
            course(r, (-a, y0 + 0.8, a - 0.2), (a, y0 + 0.8, a - 0.2), up, np.linalg.norm(up) * 0.62, seed * 10 + face, 5)
            q = a - (a - b) * 0.5
            course(r, (-q, (y0 + y1) / 2 + 0.4, q - 0.1), (q, (y0 + y1) / 2 + 0.4, q - 0.1), up, np.linalg.norm(up) * 0.5, seed * 10 + face + 5, 5)
            s.add(r, yaw=face * 90)
    for face in range(4):
        r = Shape()
        for x in (-20, -10, 10, 20):
            r.beam((x, 10.4, 23.2), (x, 8.2, 19.6), 0.8, TRIM)
        n = 9  # snow against the first storey, its edge rolling
        rings = []
        for k in range(n + 1):
            x, c = -1 + 2 * k / n, 0.5 + 0.5 * math.sin(k * 1.7 + face)
            y, z = 19.6 - 1.1 * c, 18.2 + 0.9 * c
            rings.append([(x * z, y - 0.4, z - 0.6), (x * z, y + 0.3, z + 0.25), (x * z, y + 1.2, z), (x * 15.8, 24.6, 15.6), (x * 15.8, 24.6, 14), (x * 15.8, 19, 14)])
        loft(r, rings, lambda i, k: (SNOW_DEEP, SNOW_LOW, SNOW, SNOW, SNOW, SNOW)[k])
        s.add(r, yaw=face * 90)
    for x in (-1, 1):
        s.add(pane(3.2, 3.6, shutter=1), (x * 13.2, 7.6, 19.5))
    for face in (1, 2, 3):
        for x in (-9, 9):
            r = House()
            s.add(r.add(pane(3.2, 3.6), (x, 7.6, 19.5)), yaw=face * 90)
    # Doors.
    porch = [(10, 9.4), (7, 13.2), (0, 27)]
    s.box((0, -0.6, 25), (15, 7.2, 9), shade(STONE, 0.95))
    logs(s, 13, 9, 3, 12.6, at=(0, 22.4), size=1.9)
    gable_wall(s, (0, 0, 19), 17, 12.6, porch, shade(LOG, 0.8), 90)
    g = House()
    cladding(g, porch, 6, 13.6, 0, shade(LOG, 1.12), 1.5, 41)
    tie(g, 6, 13.4)
    g.add(pane(2.2, 2.8, snowy=False), (0, 18.4, 0.35))
    s.add(g, (0, 0, 27.4))
    roof(s, (0, 0, 19), 21, porch, 90, 14, deep=1.1, heads=(5, 0), rafters=False, wide=3.2)
    s.add(doorway("RF_DOOR", scale=1.1, step=False), (0, 3.4, 27.3))
    rng = np.random.default_rng(7)
    for y, z, wide in ((2.7, 30.4, 11.6), (1.65, 32.6, 13), (0.6, 34.8, 14.6)):  # worn steps down to the ground
        for k in range(4):
            s.box((-wide / 2 + wide * (k + 0.5) / 4, y - 1.6, z), (wide / 4 - 0.08, 3.2 + rng.uniform(-0.08, 0.08), 2.9), shade(STONE, rng.uniform(0.95, 1.13)), top=0.96)
    for x in (-1, 1):
        s.part("RF_BANNER", (x * 9.2, 12.6, 24.6)).beam((x * 8.2, 12.7, 24.6), (x * 11, 12.7, 24.6), 0.5, IRON)
        s.beam((x * 8, 12.7, 24.6), (x * 6.4, 12.7, 24.6), 0.5, IRON)
        s.part("RF_LANTERN", (x * 5.2, 11.4, 30.2), 0, 1.1).beam((x * 5.2, 11.6, 27), (x * 5.2, 11.6, 30.6), 0.45, IRON)
    s.part("RF_BEACON_BELL", (0, 22.6, 30.4)).beam((0, 22.8, 27), (0, 22.8, 31.6), 0.7, TRIM)
    return s


def beacon_mid():
    """First and second storeys."""
    return tier_(tier_(House(), 29, 20, 36, 21, 11, 6.4), 21, 42, 57, 17, 12, 5.8)


def beacon_top():
    """Third storey, the fire basket and the spire."""
    s = House()
    tier_(s, 14.6, 62, 74, 13, 13, 3.8)
    s.box((0, 85, 0), (9, 5, 9), shade(LOG, 1.1))
    for k in range(6):
        s.box((-5.25 + k * 2.1, 87.8, 0), (2, 0.8, 12.8 - 0.3 * (k % 2)), shade(TRIM, 1 + 0.07 * (k % 2)))
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 4.9, 93.4, z * 4.9), (1.2, 10.6, 1.2), TRIM)
            s.beam((x * 4.9, 94.6, z * 4.9), (x * 2.6, 97.8, z * 4.9), 0.6, shade(TRIM, 1.15)).beam((x * 4.9, 94.6, z * 4.9), (x * 4.9, 97.8, z * 2.6), 0.6, shade(TRIM, 1.15))
    for face in range(4):
        r = Shape().box((0, 91.4, 4.9), (9.6, 0.5, 0.5), TRIM)
        for x in (-2.8, 0, 2.8):
            r.box((x, 89.8, 4.9), (0.5, 3, 0.4), shade(TRIM, 0.9))
        s.add(r, yaw=face * 90)
    lathe(s, (0, 88.2, 0), [(1.6, 0), (2.4, 0.5), (3.9, 2.2), (4.1, 2.3), (4.1, 2.7), (3.5, 2.7), (2.2, 1.6)], lambda i, k: shade(IRON, 1.15 if i > 2 else 0.95 + 0.1 * (k % 2)), 12)
    timber_fire(s, (0, 90.1, 0), 2.6)
    lathe(s, (0, 0, 0), [(10.8, 97.6), (10.6, 98.8), (6.4, 104), (6, 105), (3.2, 116), (0.3, 131)], lambda i, k: TRIM if i == 0 else shade(SLATE[1], 0.75), 4)
    for r0, y0, r1, y1, many in ((10.6, 98.8, 6.4, 104, 2), (6, 105, 3.2, 116, 4)):
        for face in range(4):
            q, r = math.sqrt(0.5), Shape()
            up = np.array((0, y1 - y0, (r1 - r0) * q))
            for j in range(many):
                t = j / many
                h = (r0 + (r1 - r0) * t) * q
                course(r, (-h, y0 + (y1 - y0) * t, h), (h, y0 + (y1 - y0) * t, h), up, np.linalg.norm(up) / many, face * 7 + j, 3, 0.4)
            s.add(r, yaw=face * 90)
    lathe(s, (0, 0, 0), [(4.7, 110.4), (5.0, 111.2), (4.7, 112.8), (2.6, 121), (0.5, 127)], lambda i, k: (SNOW_DEEP, SNOW_LOW, SNOW, SNOW)[i], 8, step=0.9)
    s.beam((0, 126, 0), (0, 137, 0), 0.6, IRON, 6)
    lathe(s, (0, 0, 0), [(0.3, 128.6), (0.9, 129.4), (0.3, 130.2)], OCHRE, 8)
    s.part("RF_BEACON_STAR", (0, 135, 0))
    s.part("RF_FLAMES_GLOW", (0, 90.6, 0), 0, 1.25).part("RF_FLAME_HEART_GLOW", (0, 90.8, 0), 30, 1.25).part("RF_EMBERS_GLOW", (0, 90.5, 0), 50, 1.05)
    return s


def timber_fire(s, at, long):
    """Charred logs leaning together over a fire bed."""
    for k in range(6):
        a, q = 1.05 * k + 0.2, long * (1 + 0.12 * (k % 2))
        timber(s, (at[0] + math.sin(a) * q, at[1] + 0.1, at[2] + math.cos(a) * q), (at[0] - math.sin(a) * 0.5, at[1] + long * 0.8 + 0.3 * (k % 3), at[2] - math.cos(a) * 0.5), 0.8, shade(LOG, 0.62 + 0.08 * (k % 2)), DARK, 6)


# ---------------------------------------------------------------- moving parts
def tongue(s, x, z, h, r, lean, tone, seed=0):
    """One flame: a fat foot twisting to a point."""
    a = seed * 2.4
    pipe(s, [(x, 0, z), (x + math.cos(a) * 0.2, h * 0.2, z + math.sin(a) * 0.2), (x - math.cos(a) * 0.15 + lean[0] * 0.4, h * 0.48, z - math.sin(a) * 0.15 + lean[1] * 0.4),
             (x + math.cos(a) * 0.35 + lean[0], h * 0.76, z + math.sin(a) * 0.35 + lean[1]), (x + lean[0] * 1.3, h, z + lean[1] * 1.3)], [r * 0.7, r, r * 0.78, r * 0.42, 0], tone, 6)


def fish(s, at, k=1.0, tone=0, yaw=0):
    """Split and hung by the tail, nose down."""
    r, c = Shape(), FISH[tone % 3]
    pts = [[(math.cos(a) * w, y, math.sin(a) * d) for a in np.arange(6) * math.pi / 3] for y, w, d in ((-0.55, 0.12, 0.08), (-1.1, 0.38, 0.2), (-1.9, 0.52, 0.27), (-2.7, 0.4, 0.24), (-3.2, 0.12, 0.1))]
    loft(r, pts, lambda i, j: shade(c, (1.0, 1.14, 1.14, 1.0, 0.8, 0.8)[j] * (0.86 if i == 3 else 1)))
    r.hull([(x, y, z) for z in (-0.05, 0.05) for x, y in ((0, -0.8), (-0.5, 0.05), (0.5, 0.05), (0, -0.25))], shade(c, 0.75))
    r.hull([(x, y, z) for z in (-0.05, 0.05) for x, y in ((-0.4, -1.5), (-0.85, -1.9), (-0.45, -2.3))], shade(c, 0.8))
    return s.add(r, at, yaw, k)


def lantern():
    """Hung from the origin: the iron cage, and the flame inside it on its own."""
    s = Shape()
    pipe(s, [(0, 0.1, 0), (0.28, -0.2, 0), (0, -0.55, 0)], [0.07, 0.07, 0.07], IRON, 4).beam((0, 0.1, 0), (0, -0.7, 0), 0.14, IRON)
    lathe(s, (0, -0.55, 0), [(1.15, -0.95), (1.2, -0.8), (0.55, -0.25), (0.25, 0.1)], lambda i, k: shade(IRON, 1.1 + 0.12 * (k % 2)), 8)
    lathe(s, (0, -3.75, 0), [(0.7, 0), (1.0, 0.2), (1.0, 0.45), (0.5, 0.5)], shade(IRON, 1.1), 8)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        s.beam((math.sin(a) * 0.86, -3.5, math.cos(a) * 0.86), (math.sin(a) * 0.96, -1.4, math.cos(a) * 0.96), 0.18, IRON)
    lathe(s, (0, -3.75, 0), [(1.0, 1.35), (1.06, 1.42), (1.0, 1.5)], IRON, 8)
    return s, lathe(Shape(), (0, 0, 0), [(0.62, -3.3), (0.74, -2.9), (0.74, -1.9), (0.5, -1.45)], FIRE, 8)


def moving(kit):
    """Everything that burns, glows, swings, smokes or blows. Origins are where the part is hung or stands."""
    s = Shape()
    lathe(s, (0, 0, 0), [(0.95, 0), (1.1, 0.4), (0.85, 0.8), (0.8, 2.2), (1.05, 2.4), (1.05, 2.75), (0.6, 2.75), (0.55, 1.8)], lambda i, k: shade(0x8E5B48, (1.12 if i in (0, 4, 5) else 1) * (0.94 + 0.06 * (k % 2))) if i < 6 else DARK, 10)
    kit.mesh("RF_POT", s, effect="Smoke", emit=(0, 3, 0))
    s = Shape()
    loft(s, [[(x, y * q, z * q) for y, z in ((-0.6, 1.4), (0.3, 1.5), (1.0, 0.7), (1.15, 0), (1.0, -0.7), (0.3, -1.5), (-0.6, -1.4))] for x, q in ((-1.9, 0.45), (-1.0, 0.9), (0.4, 1.05), (1.6, 0.95), (2.4, 0.5))],
         lambda i, k: (SNOW_LOW, SNOW, SNOW, SNOW, SNOW, SNOW_LOW, SNOW_DEEP)[k])
    kit.mesh("RF_RIDGE_SNOW", s, solid=False, effect="Snow", emit=(2.2, 0.8, 0))
    s, rng = Shape(), np.random.default_rng(6)
    x = -5.4
    while x < 5.4:  # rooted in a thin lip of ice, so none hangs loose
        w, h = rng.uniform(0.3, 0.52), rng.uniform(0.9, 3.4)
        pipe(s, [(x, 0.3, 0), (x, -h * 0.3, rng.uniform(-0.05, 0.05)), (x + rng.uniform(-0.07, 0.07), -h, 0)], [w, w * 0.6, 0], ICE[rng.integers(4)], 5)
        x += rng.uniform(0.7, 1.15)
    s.hull([(x, y, z) for x in (-6, 6) for y, z in ((0.5, -0.3), (0.5, 0.35), (-0.05, 0.3), (-0.05, -0.25))], ICE[3])
    kit.mesh("RF_ICICLES", s, solid=False)
    s = Shape()
    for k, (x, z, h, r) in enumerate(((0, 0, 7.2, 1.35), (1.3, 0.5, 5.2, 0.95), (-1.1, 0.9, 4.6, 0.9), (0.2, -1.4, 5.6, 0.95), (-1.0, -0.8, 3.7, 0.8), (0.9, 1.6, 3.4, 0.7))):
        tongue(s, x, z, h, r, (x * 0.18, z * 0.18), 0xFF8A30, k)
    kit.mesh("RF_FLAMES_GLOW", s, solid=False, anim="Flicker", effect="Fire", emit=(0, 1.5, 0))
    s = Shape()
    for k, (x, z, h, r) in enumerate(((0.35, 1.35, 4.2, 0.72), (1.4, -0.5, 3.6, 0.66), (-1.45, 0.1, 3.8, 0.7), (-0.3, -1.6, 3.2, 0.6))):
        tongue(s, x, z, h, r, (x * 0.12, z * 0.12), 0xFFD56E, k + 3)
    kit.mesh("RF_FLAME_HEART_GLOW", s, solid=False, anim="Flicker")
    s, rng = Shape(), np.random.default_rng(4)
    for k in range(15):
        a, q = k * 2.4, 0.62 * math.sqrt(k)
        s.rock((math.cos(a) * q, 0.12, math.sin(a) * q), (1.15, 0.7, 1.0), (0xE8571F, 0xF27A2C, 0xC94420)[k % 3], k, 9)
    kit.mesh("RF_EMBERS_GLOW", s, solid=False, anim="Pulse", effect="Embers", emit=(0, 1, 0))
    cage, flame = lantern()
    kit.mesh("RF_LANTERN", cage, solid=False)
    kit.mesh("RF_LANTERN_GLOW", flame, solid=False, anim="Flicker", effect="Lamp", emit=(0, -2.4, 0))
    kit.fit("RF_LANTERN", "RF_LANTERN_GLOW")
    for name, color, w, h in (("RF_DOOR", RED, 5, 8), ("RF_DOOR_ICE", 0x3F7FB0, 6, 8.6)):
        kit.mesh(name, leaf(color, w, h))
    # A string of three fish, swinging from its knot.
    s = Shape().beam((0, 0.2, 0), (0, -0.9, 0), 0.16, HEMP).beam((-0.95, -0.95, 0), (0.95, -0.95, 0), 0.2, TRIM)
    s.beam((0, -0.1, 0), (-0.85, -0.95, 0), 0.12, HEMP).beam((0, -0.1, 0), (0.85, -0.95, 0), 0.12, HEMP)
    for k, x in enumerate((-0.8, 0.02, 0.84)):
        fish(s, (x, -0.95, 0.06 * (k - 1)), 0.92 + 0.08 * (k == 1), k, (k - 1) * 28)
    kit.mesh("RF_FISH_STRING", s, solid=False, anim="Sway")
    s = Shape()  # banner: red wool, ochre hem and a snow star
    rings = [[(x * w, y, z + 0.35 * math.sin(k * 1.1)) for x, z in ((-1.5, -0.08), (0, -0.3), (1.5, -0.08), (1.5, 0.08), (0, -0.1), (-1.5, 0.08))] for k, (y, w) in enumerate(((0, 1), (-2, 0.98), (-4, 1.0), (-6, 0.96), (-7.4, 1.0)))]
    loft(s, rings, lambda i, k: OCHRE if i == 3 else shade(RED, (1, 0.9, 1, 1.06, 0.94, 1)[k]))
    for x in (-1.1, 0, 1.1):
        s.hull([(x + a, -7.3 + b, 0.35 * math.sin(4.4) + c) for c in (-0.1, 0.1) for a, b in ((-0.5, 0), (0.5, 0), (0, -1.2))], shade(RED, 0.85))
    s.beam((-1.8, 0, 0), (1.8, 0, 0), 0.4, TRIM, 6)
    s.add(star(1.05, (0xC7D3DE, 0xAFC0D0), 6, 0.4, 0.2, flat=False), (0, -3, 0.26))
    kit.mesh("RF_BANNER", s, solid=False, anim="Sway")
    s = Shape()  # snowflake of ice on a dark round, on two short chains
    for x in (-1.9, 1.9):
        s.beam((x * 0.35, 0.3, 0), (x, -1.4, 0), 0.22, IRON)
    s.cylinder((0, -4.3, -0.4), 3.4, 0.8, shade(IRON, 0.95), 16, pitch=90)
    ring = [(math.sin(a) * 3.35, -4.3 + math.cos(a) * 3.35, 0.1) for a in np.arange(17) * math.pi / 8]
    for a, b in zip(ring, ring[1:]):
        s.beam(a, b, 0.6, OCHRE)
    for z, turned in ((0.4, 0), (-0.4, 180)):
        s.add(star(2.8, (ICE[3], ICE[0]), 6, 0.36, 0.35, flat=False), (0, -4.3, z), turned)
    kit.mesh("RF_ICEHOUSE_SIGN", s, solid=False, anim="Sway")
    s = Shape()
    for a, lean, h, r in ((0, 0, 22, 2.6), (40, 6, 14, 1.8), (100, 6.6, 8, 1.3), (160, 7, 12, 1.7), (205, 5.6, 8.6, 1.2), (250, 7, 15, 1.9), (310, 4, 10, 1.4), (345, 7.4, 7, 1.1)):
        t = math.radians(a)
        crystal(s, (math.sin(t) * lean * 0.6, 0, math.cos(t) * lean * 0.6), (math.sin(t) * lean * 1.6, 1 + h, math.cos(t) * lean * 1.6), r, 0x62A9D6)
    kit.mesh("RF_ICEHOUSE_CRYSTALS", s, anim="Pulse", effect="Glow", emit=(0, 10, 0))
    s = Shape()  # block of ice in the tongs, below its pulley
    s.beam((0, 0.6, 0), (0, -7.6, 0), 0.3, HEMP, 6).box((0, -7.4, 0), (0.9, 0.9, 0.7), IRON)
    for x in (-1, 1):
        pipe(s, [(0, -7.6, 0), (x * 1.8, -8.6, 0), (x * 2.7, -10, 0), (x * 2.0, -11.8, 0)], [0.24, 0.24, 0.24, 0.12], IRON, 5)
    block(s, (0, -12.8, 0), (4, 4, 4), ICE[1], 8)
    kit.mesh("RF_ICE_HOOK", s, anim="Sway")
    s = Shape()  # crate on the storehouse hoist
    s.beam((0, 0.6, 0), (0, -2.9, 0), 0.25, HEMP, 6)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((0, -2.8, 0), (x * 1.2, -4.4, z * 1.2), 0.18, HEMP)
            s.box((x * 1.15, -5.5, z * 1.15), (0.4, 2.3, 0.4), shade(TRIM, 1.25))
    s.box((0, -5.5, 0), (2.2, 2.0, 2.2), shade(TRIM, 0.8))
    for y in (-6.3, -5.5, -4.7):
        s.box((0, y, 0), (2.5, 0.62, 2.35), shade(TRIM, 1.3 + 0.06 * (y == -5.5)))
    kit.mesh("RF_HOIST_CRATE", s, solid=False, anim="Sway")
    s = Shape()
    s.beam((0, 0.3, 0), (0, -0.9, 0), 0.4, IRON)
    lathe(s, (0, -3.9, 0), [(1.75, 0), (1.7, 0.35), (1.25, 0.9), (1.05, 2.0), (0.75, 2.8), (0.2, 3.1)], lambda i, k: shade(0xB98A3E, (1.12, 1, 0.94, 1.02, 1.1)[i] * (0.96 + 0.05 * (k % 2))), 12)
    s.beam((0, -3.2, 0), (0, -4.7, 0), 0.24, IRON, 6).rock((0, -4.6, 0), (0.7, 0.7, 0.7), IRON, 1)
    kit.mesh("RF_BEACON_BELL", s, solid=False, anim="Sway")
    s = Shape()
    s.add(star(3, (0xE0AE54, 0xC08A3A), 8, 0.36, 0.45, flat=False), (0, 0, 0)).add(star(3, (0xE0AE54, 0xC08A3A), 8, 0.36, 0.45, flat=False), (0, 0, 0), 180)
    kit.mesh("RF_BEACON_STAR", s, solid=False, anim="Spin")


def house(kit, name, h, seat=None):
    """A House as meshes: the solid, its lit panes, and everything that goes along with it."""
    kit.mesh(name, h, seat=seat)
    if h.glow.faces:
        kit.mesh(name + "_GLOW", h.glow, solid=False, anim="Flicker")
        kit.fit(name, name + "_GLOW")
    for mesh, at, yaw, scale in h.parts:
        kit.fit(name, mesh, at, yaw, scale)
    for slot, at, size, item, yaw, kind in h.slots:
        kit.show(name, slot, at, size, item, yaw, kind)


# ---------------------------------------------------------------- furniture
def furniture(kit):
    s = House()  # lamp
    for k in range(5):
        a = k * 1.26
        s.rock((math.sin(a) * 0.95, 0.2, math.cos(a) * 0.95), (1.5, 1.3, 1.4), shade(STONE, 0.9 + 0.06 * (k % 3)), k + 2, 12)
    pipe(s, [(0, -1.6, 0), (0.06, 5, 0), (-0.05, 11.6, 0)], [0.55, 0.46, 0.4], LOG, 8)
    timber(s, (-0.9, 10.6, 0), (3.5, 10.9, 0), 0.62, LOG)
    pipe(s, [(0.2, 7.6, 0), (1.5, 8.5, 0), (2.3, 10.6, 0)], [0.26, 0.26, 0.24], shade(LOG, 1.25), 6)
    for y in (10.2, 11.0):
        lathe(s, (0, y, 0), [(0.5, -0.12), (0.62, 0), (0.5, 0.12)], HEMP, 8)
    s.hull([(1.0 + x * q, 11.05 + y, z * q) for y, q in ((0, 1), (0.3, 1.05), (0.62, 0.6)) for x in (-1.9, 1.9) for z in (-0.45, 0.45)], SNOW_LOW)
    s.beam((2.8, 10.9, 0), (2.8, 10.1, 0), 0.2, IRON).part("RF_LANTERN", (2.8, 10.2, 0))
    house(kit, "RF_LAMP", s)

    s = Shape()  # split-pole fence, 12 studs
    for k, x in enumerate((-5.6, 0, 5.6)):
        pipe(s, [(x, -3, 0), (x + 0.1, 4 + 0.3 * (k == 1), 0.05)], [0.46, 0.42], LOG, 7)
        s.hull([(x + 0.1 + math.cos(a) * r, 3.95 + 0.3 * (k == 1) + y, math.sin(a) * r) for y, r in ((0, 0.62), (0.3, 0.68), (0.65, 0.35)) for a in np.arange(7) * 0.9], SNOW_LOW)
        for y in (1.55, 3.05):
            lathe(s, (x, y, 0.05), [(0.52, -0.3), (0.6, -0.1), (0.6, 0.1), (0.52, 0.3)], HEMP, 7)
    for y, tilt in ((1.5, 0.12), (3, -0.1)):
        timber(s, (-6.1, y - tilt, 0.42), (6.1, y + tilt, 0.42), 0.55, shade(LOG, 1.3), sides=6)
    for k in range(5):
        x = -4.6 + k * 2.3 + 0.2 * (k % 2)
        s.hull([(x + a, y, z) for a, y in ((-1.15, -0.6), (-0.65, -0.6), (0.75, 4.0), (1.15, 3.8 + 0.25 * (k % 3))) for z in (-0.5, -0.18)], shade(LOG, 1.12 + 0.1 * (k % 3)))
    kit.mesh("RF_FENCE", s)

    s = House()  # sled with sacks under a hide
    for x in (-1.7, 1.7):
        pipe(s, [(x, 0.4, -5.2), (x, 0.36, 3.4), (x, 0.8, 4.9), (x, 1.9, 6), (x, 3.2, 6), (x, 3.7, 5.2)], [0.24, 0.26, 0.26, 0.24, 0.22, 0.16], TRIM, 6)
        s.box((x, 0.14, -0.8), (0.3, 0.16, 8.6), IRON)
        for z in (-3.6, 0, 3):
            s.box((x, 1.25, z), (0.42, 1.5, 0.5), TRIM, top=0.8)
            s.box((x, 1.95, z), (0.6, 0.35, 0.65), HEMP)
        pipe(s, [(x, 2, -4.6), (x, 4.6, -5.4), (x * 0.9, 5.3, -5.6)], [0.22, 0.2, 0.18], TRIM, 5)
    s.beam((-1.7, 5.2, -5.6), (1.7, 5.2, -5.6), 0.36, shade(TRIM, 1.2), 6).beam((-1.7, 3.2, 6), (1.7, 3.2, 6), 0.32, shade(TRIM, 1.2), 6)
    for z in (-3.6, 0, 3):
        s.box((0, 1.8, z), (3.8, 0.35, 0.5), shade(TRIM, 0.9))
    for k in range(4):
        s.box((-1.5 + k, 2.12, -0.6), (0.85, 0.3, 9 + 0.4 * (k % 2)), shade(TRIM, 1.3 - 0.1 * (k % 2)))
    for x, y, z, q, c in ((-0.6, 3.2, -2.9, 2.5, FUR), (0.6, 3.1, -0.4, 2.4, 0xB79A78), (-0.5, 3.1, 1.8, 2.2, 0xA48A66), (0.3, 4.5, -1.8, 2.2, 0x8C4A3E)):
        lathe(s, (x, y - 1, z), [(0.75 * q / 2.2, 0), (1.12 * q / 2.2, 0.5), (1.1 * q / 2.2, 1.3), (0.45, 1.9), (0.26, 2.1), (0.5, 2.5)], lambda i, k, c=c: HEMP if i == 3 else shade(c, 0.94 + 0.06 * ((i + k) % 3)), 8)
    pipe(s, [(-1.9, 2.3, -1), (-1.2, 4.6, -1.2), (0.3, 5.9, -1.5), (1.4, 4.4, -1.2), (1.9, 2.3, -1)], [0.09] * 5, HEMP, 4)
    pipe(s, [(-1.6, 3.2, 6.1), (0, 1.0, 7.4), (1.6, 3.2, 6.1)], [0.1] * 3, HEMP, 4)
    s.beam((1.7, 5, -5.6), (1.75, 10, -5.9), 0.2, TRIM, 5).part("RF_PENNANT", (1.75, 9.8, -5.9), 90)
    s.part("RF_LANTERN", (-1.75, 5.1, -6.1), 0, 0.55)
    p = Shape()
    loft(p, [[(x, y * q - 0.55, z + 0.22 * math.sin(x * 1.6)) for y, z in ((0.6, -0.05), (0.6, 0.05), (-0.6, 0.05), (-0.6, -0.05))] for x, q in ((0, 1), (1, 0.85), (2, 0.6), (3.1, 0.12))], lambda i, k: shade(RED, (1, 0.9, 1.05)[i]))
    kit.mesh("RF_PENNANT", p, solid=False, anim="Sway")
    house(kit, "RF_SLED", s)

    s, rng = Shape(), np.random.default_rng(3)  # woodpile under snow, with the chopping block beside it
    for r_ in range(4):
        for k in range(7 - r_):
            x, y, r = -4.8 + k * 1.6 + r_ * 0.8, 0.6 + r_ * 1.36, rng.uniform(1.45, 1.66)
            if (k + r_) % 4 == 1:  # split billet: a half round
                s.hull([(x + math.cos(a) * r / 2, y + math.sin(a) * r / 2, z) for a in np.arange(6) * math.pi / 5 + 0.3 * k for z in (-2.1, 1.9)], shade(CUT, 0.95))
            else:
                timber(s, (x, y, -2.1 + rng.uniform(-0.3, 0.2)), (x, y, 2.0 + rng.uniform(-0.2, 0.4)), r, shade(TRIM, rng.uniform(0.75, 1.02)), sides=8, seed=k)
    s.add(snow(4.6, [(4.2, 4.0), (0, 5.4)], 4, 0.8, (0.7, 0.9), 0.3), (-0.2, 0.3, 0), 90)
    for x in (-6.2, 6.2):
        for z in (-1.4, 1.4):
            pipe(s, [(x, -2, z), (x, 4.6, z)], [0.36, 0.32], LOG, 6)
    lathe(s, (9.4, 0, 0.4), [(1.6, -1), (1.45, 0.6), (1.4, 2.2)], lambda i, k: shade(LOG, 1 + 0.1 * (k % 2)), 10)
    s.cylinder((9.4, 2.15, 0.4), 1.25, 0.12, CUT, 10)
    pipe(s, [(9.5, 2.9, 0.2), (10.4, 4.2, 1.2), (11.1, 5.6, 1.8)], [0.15, 0.17, 0.2], shade(CUT, 1.1), 5)
    s.hull([(9.5 + a, 2.75 + b, 0.2 + c) for a, b, c in ((-0.2, 0.55, -0.2), (0.3, 0.55, 0.1), (-0.2, 0, -0.3), (0.2, 0, 0.1), (-0.75, -0.6, -0.5), (-0.6, 0.65, -0.55), (-0.2, -0.55, 0.0))], shade(IRON, 1.5))
    kit.mesh("RF_WOODPILE", s)

    s = House()  # rack of drying fish: the strings swing
    for x in (-5, 5):
        for z in (-1, 1):
            pipe(s, [(x, -2.4, z * 2.5), (x + 0.1, 5, z * 0.75), (x, 9.6, z * -0.35)], [0.36, 0.32, 0.26], LOG, 6)
        lathe(s, (x, 8.5, 0), [(0.62, -0.35), (0.75, 0), (0.62, 0.35)], HEMP, 6)
        s.beam((x, 4.7, -1.4), (x, 4.7, 1.4), 0.4, LOG)
    for y, z in ((8.8, 0), (4.95, 1.15), (4.95, -1.15)):
        timber(s, (-6.2, y, z), (6.2, y, z), 0.42, shade(LOG, 1.2), sides=6)
    s.hull([(x * q, 9.0 + y, z * q) for y, q in ((0, 1), (0.25, 1), (0.5, 0.8)) for x in (-5, 4) for z in (-0.35, 0.35)], SNOW_LOW)
    for k, x in enumerate((-3.4, -0.2, 3.1)):
        s.part("RF_FISH_STRING", (x, 8.6, 0), 14 * (k - 1), 1.0)
    for x, z in ((-1.8, 1.15), (1.6, 1.15), (-3.6, -1.15), (0.4, -1.15), (3.4, -1.15)):
        s.part("RF_FISH_STRING", (x, 4.8, z), 9 * x, 0.92)
    house(kit, "RF_FISHRACK", s)

    s = House()  # covered well
    rng = np.random.default_rng(9)
    lathe(s, (0, 0, 0), [(4.5, -6), (4.5, 2.4), (3.45, 2.4), (3.45, 0.2)], shade(STONE, 0.62), 12)
    for row in range(3):
        for k in range(12):
            a0, a1 = (2 * math.pi * (k + e + 0.5 * (row % 2)) / 12 for e in (0.02, 0.98))
            y0, y1, r1 = -0.8 + row * 1.25, 0.4 + row * 1.25, (4.85 if row < 2 else 5.05) + rng.uniform(0, 0.16)
            s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a in (a0, a1) for r, y in ((r1, y0 + 0.1), (r1, y1 - 0.1), (3.4 if row == 2 else 4.2, y0), (3.4 if row == 2 else 4.2, y1))], shade(STONE, rng.uniform(0.88, 1.08) + 0.06 * (row == 2)))
    for x in (-1, 1):
        s.box((x * 4.2, 6.4, 0), (1, 8.6, 1), LOG).beam((x * 4.2, 8, 0.4), (x * 4.2, 10.4, 2.8), 0.6, TRIM).beam((x * 4.2, 8, -0.4), (x * 4.2, 10.4, -2.8), 0.6, TRIM)
    line = [(5, 9.4), (0, 17)]
    gable_wall(s, (0, 0, 0), 8.6, 7, line, shade(LOG, 1.1))
    roof(s, (0, 0, 0), 12, line, 0, 3, 2, (0.55, 0.78), 0.9, 0.5, (2.6, 2.6), 2, False, False, False)
    s.part("RF_WELL_WATER", (0, 1.1, 0)).part("RF_WELL_CRANK", (0, 8, 0)).part("RF_WELL_BUCKET", (0.4, 7.8, 0))
    w = Shape()
    lathe(w, (0, 0, 0), [(3.5, -0.4), (3.5, 0), (2.2, 0.06), (0.9, 0)], lambda i, k: (0x5E93B4, 0x6FA6C8, 0x7DB2CF)[i], 12)
    kit.mesh("RF_WELL_WATER", w, solid=False, effect="Water")
    w = Shape()  # turns on its axle: the origin is the middle of it, along X
    timber(w, (-3.7, 0, 0), (3.7, 0, 0), 0.8, TRIM)
    for x in (-0.5, 0, 0.5, 0.95):
        w.cylinder((x, 0, 0), 0.55, 0.34, HEMP, 8, roll=-90)
    pipe(w, [(4, 0, 0), (5.3, 0, 0), (5.5, -0.5, 0.2), (5.5, -1.5, 0.5), (5.7, -1.7, 0.5), (6.6, -1.7, 0.5)], [0.15] * 6, IRON, 5)
    kit.mesh("RF_WELL_CRANK", w, solid=False)
    w = Shape().beam((0, 0, 0), (0, -2.6, 0), 0.16, HEMP, 5)
    pipe(w, [(-0.85, -3.7, 0), (-0.6, -2.8, 0), (0, -2.5, 0), (0.6, -2.8, 0), (0.85, -3.7, 0)], [0.09] * 5, IRON, 4)
    lathe(w, (0, -5.2, 0), [(0.75, 0), (0.95, 1.7), (0.78, 1.7), (0.7, 1.2)], lambda i, k: shade(TRIM, 1.1 + 0.12 * (k % 2)) if i < 2 else 0x5E93B4, 10)
    lathe(w, (0, -4.0, 0), [(0.9, -0.14), (1.0, 0), (0.93, 0.14)], IRON, 10)
    kit.mesh("RF_WELL_BUCKET", w, solid=False, anim="Sway")
    house(kit, "RF_WELL", s)

    s = House()  # fire pit: stones, ash and logs stay; the fire is separate
    rng = np.random.default_rng(2)
    for k in range(11):
        a = 2 * math.pi * k / 11
        s.rock((math.sin(a) * 4.1, 0.7, math.cos(a) * 4.1), (2.7, rng.uniform(2.2, 2.9), 2.3), shade(STONE, 0.86 + 0.07 * (k % 3)), k, 16)
        if k % 4 == 1:
            s.rock((math.sin(a) * 4.3, 1.75, math.cos(a) * 4.3), (2.1, 0.8, 1.7), SNOW_LOW, k + 20, 14)
    lathe(s, (0, 0, 0), [(3.9, -0.8), (3.7, 0.35), (2.2, 0.6), (0.3, 0.5)], lambda i, k: (0x565560, 0x4A4852, 0x3C3840)[i], 11)
    timber_fire(s, (0, 0.3, 0), 2.9)
    pipe(s, [(-5.6, -1.4, -0.4), (-5.4, 7.6, -0.3)], [0.3, 0.26], IRON, 6)  # iron arm with a kettle on its hook
    pipe(s, [(-5.4, 7.2, -0.3), (-4.4, 8, -0.2), (-2.9, 7.9, 0)], [0.2, 0.2, 0.17], IRON, 6)
    s.part("RF_FLAMES_GLOW", (0, 0.6, 0)).part("RF_FLAME_HEART_GLOW", (0, 0.7, 0)).part("RF_EMBERS_GLOW", (0, 0.65, 0)).part("RF_KETTLE", (-3, 7.7, 0))
    w = Shape().beam((0, 0.2, 0), (0, -1.0, 0), 0.16, IRON)
    pipe(w, [(-1.0, -2.0, 0), (-0.75, -1.2, 0), (0, -0.9, 0), (0.75, -1.2, 0), (1.0, -2.0, 0)], [0.1] * 5, IRON, 4)
    lathe(w, (0, -3.6, 0), [(0.6, 0), (1.15, 0.4), (1.25, 1.0), (1.0, 1.55), (1.12, 1.7), (0.95, 1.75), (0.8, 1.45)], lambda i, k: shade(IRON, 1.05 + 0.1 * (k % 2)) if i < 5 else 0x7A5638, 10)
    kit.mesh("RF_KETTLE", w, solid=False, anim="Sway", effect="Steam", emit=(0, -1.6, 0))
    house(kit, "RF_FIREPIT", s)

    s = Shape()  # split log seat with a fur thrown over it
    s.hull([(x, 1.55 + math.sin(a) * 0.95, math.cos(a) * 1.15) for x in (-4, 4) for a in -np.arange(8) * math.pi / 7], shade(LOG, 1.12))
    s.hull([(x, y, z) for x in (-3.95, 3.95) for y, z in ((1.5, -1.1), (1.5, 1.1), (1.72, 1.05), (1.72, -1.05))], CUT)
    for x in (-2.6, 2.6):
        timber(s, (x, -0.6, 0), (x, 0.95, 0), 1.5, LOG, sides=8)
    n = 6
    rings = [[(0.4 + k * 0.62, y + 0.06 * (k % 2), z * (1 + 0.05 * (k % 2))) for y, z in ((1.7, -1.0), (0.9 - 0.2 * (k % 2), -1.32), (0.95, -1.5), (1.95, -1.2), (2.05, 0), (1.95, 1.2), (0.85 - 0.3 * (k % 2), 1.5), (0.85, 1.32), (1.7, 1.0))] for k in range(n)]
    loft(s, rings, lambda i, k: shade(FUR, (0.8, 0.8, 0.95, 1.1, 1.15, 1.0, 0.8, 0.8, 0.8)[k] * (0.96 + 0.06 * (i % 2))))
    kit.mesh("RF_SEAT", s)

    kit.mesh("RF_SNOWBANK", mound(8.4, 4.6, 1.5, 3))
    kit.mesh("RF_DRIFT", drift_(13.5, 6.2, 1.9, 5))
    kit.mesh("RF_DRIFT_SMALL", drift_(7.5, 4.2, 1.15, 8))

    s, rng = Shape(), np.random.default_rng(21)  # stones half sunk by a wall, dead grass between them, snow on their backs
    for k, (x, z, q) in enumerate(((-2.2, 0.2, 2.6), (0.4, 0.8, 1.9), (2.5, 0.0, 2.2), (-0.6, 2.1, 1.1), (3.9, 1.5, 0.9))):
        s.rock((x, q * 0.12, z), (q * 1.25, q * 0.95, q), shade(STONE, rng.uniform(0.82, 1.05)), k + 40, 18)
        if q > 1.5:
            s.rock((x - 0.1, q * 0.5, z), (q * 0.85, q * 0.3, q * 0.7), SNOW_LOW, k + 60, 16)
    for k in range(12):
        x, z, a = rng.uniform(-3.4, 3.8), rng.uniform(1.0, 2.4), rng.uniform(0, 6.3)
        h = rng.uniform(0.9, 1.9)
        s.hull([(x - 0.12, -0.4, z), (x + 0.12, -0.4, z), (x, -0.4, z + 0.14), (x + math.cos(a) * h * 0.4, h, z + math.sin(a) * h * 0.4)], (0x8C8066, 0x75694F, 0xA3967A)[k % 3])
    kit.mesh("RF_STONES", s)

    s = Shape()  # stores: barrels, a crate, a basket of fish, coiled rope
    barrel(s, (-2.2, -0.2, 0), 1.0)
    barrel(s, (1.0, -0.2, -1.2), 1.1, SNOW_LOW)
    s.box((3.9, 1.0, 0.8), (2.4, 2.2, 2.4), shade(TRIM, 0.8), yaw=18)
    for y in (0.35, 1.1, 1.85):
        s.box((3.9, y, 0.8), (2.8, 0.62, 2.65), shade(TRIM, 1.24 + 0.08 * (y == 1.1)), yaw=18)
    s.hull([(3.9 + a * q, 2.15 + y, 0.8 + b * q) for y, q in ((0, 1.25), (0.3, 1.3), (0.6, 0.8)) for a in (-1, 1) for b in (-1, 1)], SNOW_LOW)
    lathe(s, (0.9, -0.2, 2.4), [(1.0, 0), (1.35, 1.3), (1.42, 1.5), (1.2, 1.5), (1.05, 0.9)], lambda i, k: shade(HEMP, (0.9, 1.05)[(i + k) % 2]), 10)
    for k in range(4):
        r = Shape()
        fish(r, (0, 1.6, 0), 0.8, k)
        s.add(_lay(r), (0.4 + 0.42 * k, 1.05 + 0.12 * (k % 2), 1.3 + 0.1 * k), 14 * k - 20)
    for y, r in ((0.15, 1.1), (0.5, 1.0), (0.82, 0.85)):
        lathe(s, (-2.2, y - 0.1, 3.2), [(r, 0), (r + 0.24, 0.17), (r, 0.36), (r - 0.4, 0.3)], shade(HEMP, 1 - 0.05 * (y > 0.3)), 10)
    kit.mesh("RF_STORES", s)

    s = House()  # wool pennants strung between two poles, 22 studs
    for x in (-11, 11):
        pipe(s, [(x, -2, 0), (x * 1.01, 12.4, 0)], [0.5, 0.34], LOG, 7)
        for k in range(4):
            s.rock((x + math.sin(k * 1.6) * 0.9, 0.1, math.cos(k * 1.6) * 0.9), (1.5, 1.2, 1.4), shade(STONE, 0.9 + 0.06 * k), k + 5, 12)
        lathe(s, (x * 1.01, 12.3, 0), [(0.3, 0), (0.62, 0.45), (0.12, 1.3)], OCHRE, 8)
    s.part("RF_PENNANTS_LINE", (0, 12, 0))
    w = Shape()
    line = [(x, -2.4 * (1 - (x / 11) ** 2), 0) for x in np.linspace(-11, 11, 11)]
    pipe(w, line, [0.09] * 11, HEMP, 4)
    for k in range(10):
        a, b = np.array(line[k]), np.array(line[k + 1])
        m, z = (a + b) / 2, 0.35 * math.sin(k * 1.7)
        w.hull([p + np.array((0, y, d)) for p in (a * 0.86 + b * 0.14, a * 0.14 + b * 0.86) for y, d in ((0.05, -0.06), (0.05, 0.06))] + [m + np.array((0, -2.3 - 0.2 * (k % 3), z + d)) for d in (-0.05, 0.05)], (RED, OCHRE, 0x4C7FA6, 0xB9A98E)[k % 4])
    kit.mesh("RF_PENNANTS_LINE", w, solid=False, anim="Sway")
    house(kit, "RF_PENNANTS", s)

    kit.mesh("RF_SQUARE_STAR", Shape().add(star(12.8, (0x9CC2D6, 0x7DAAC6), 6, 0.36, 0.34)).add(star(8.2, (0x86B2CC, 0x6F9DBB), 6, 0.5, 0.26, 30)), solid=False, anim="Pulse")
    house(kit, "RF_SQUARE", square(), "plot")


def mound(rx, rz, high, seed, rim=MELT):
    """Low uneven heap of snow. Its rim runs under the ground, and its skirt takes the tone of the trodden ground there."""
    rng, s, n = np.random.default_rng(seed), Shape(), 16
    f = rng.uniform(0, 6.3, 4)
    rings = []
    for j, (q, y) in enumerate(((1.12, -0.9), (1.0, 0.02), (0.8, 0.34), (0.56, 0.72), (0.3, 0.95), (0.08, 1.0))):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            out = q * (1 + 0.16 * math.sin(a * 2 + f[0]) + 0.09 * math.sin(a * 3 + f[1]) + 0.05 * math.sin(a * 5 + f[2]))
            lump = 1 + (0.2 * math.sin(a * 2 + f[3]) + 0.12 * math.sin(a * 4 + f[1] + j)) * (0 < j < 5)
            ring.append((math.sin(a) * rx * out + (1 - q) * rx * 0.2, y * high * lump if y > 0 else y, math.cos(a) * rz * out - (1 - q) * rz * 0.15))
        rings.append(ring)
    return loft(s, rings, lambda i, k: shade((rim, rim, SNOW_LOW, 0xC1CEDB, SNOW)[i], 1 - 0.02 * ((i * 3 + k * 5) % 3)))


def drift_(long, deep, high, seed):
    """Snow blown against a wall: the wall stands at Z = 0 and the drift runs out along +Z, highest a little off its middle,
    thinning to nothing at both ends and along the front."""
    rng, s, n = np.random.default_rng(seed), Shape(), 12
    f, rings = rng.uniform(0, 6.3, 3), []
    for k in range(n + 1):
        t = k / n
        x = (t - 0.5) * long
        rise = math.sin(math.pi * min(1, max(0, t)) ** 0.85) ** 0.8 * (0.82 + 0.18 * math.sin(t * 9 + f[0]))
        h, d = high * rise, deep * (0.35 + 0.65 * rise) * (1 + 0.14 * math.sin(t * 11 + f[1]))
        x += 0.35 * math.sin(k * 2.1 + f[2]) * (0 < k < n)
        rings.append([(x, y, z) for z, y in ((-1.6, -0.9), (-1.6, h * 0.95 - 0.05), (0.2, h), (d * 0.24, h * 0.86), (d * 0.5, h * 0.5), (d * 0.76, h * 0.2), (d, 0.02 - 0.1 * (1 - rise)), (d * 1.12 + 0.3, -0.9))])
    return loft(s, rings, lambda i, k: shade((SNOW_DEEP, SNOW, SNOW, 0xC1CEDB, SNOW_LOW, MELT, MELT, MELT)[k], 1 - 0.02 * ((i * 5 + k * 3) % 3)))


def _lay(r):
    """A hanging thing laid down flat: down becomes +Z."""
    r.verts = [(x, z, -y) for x, y, z in r.verts]
    return r


def square():
    """Round square of separate worn pavers over a dark bed: five rings, two of them banded in darker slate."""
    s, rng, sides = House(), np.random.default_rng(12), 32
    lathe(s, (0, 0, 0), [(31.6, -4), (31.6, -0.3), (29.6, 0.3), (0.3, 0.34)], lambda i, k: 0x5F6B86 if i < 2 else 0x66728C, sides)
    band = ((13.5, 16, 0x5F6B86), (16, 19.4, 0x8E9BB3), (19.4, 22.8, 0x99A6BB), (22.8, 26.2, 0x8E9BB3), (26.2, 29.6, 0x5F6B86))
    for j, (r0, r1, tone) in enumerate(band):
        n = round(2 * math.pi * r1 / 4.6)
        for k in range(n):
            a0, a1 = (2 * math.pi * (k + e + 0.5 * (j % 2)) / n for e in (0.02, 0.98))
            q, top = 0.12, 0.6 + rng.uniform(-0.05, 0.05)
            s.hull([(math.sin(a) * r, y, math.cos(a) * r) for a, r, y in ((a0, r0 + 0.07, 0.2), (a1, r0 + 0.07, 0.2), (a0, r1 - 0.07, 0.2), (a1, r1 - 0.07, 0.2), (a0 + q / r0, r0 + 0.2, top), (a1 - q / r0, r0 + 0.2, top),
                                                                         (a0 + q / r1, r1 - 0.2, top), (a1 - q / r1, r1 - 0.2, top))], shade(tone, rng.uniform(0.93, 1.07)))
    lathe(s, (0, 0, 0), [(13.3, 0.2), (13.2, 0.6), (0.3, 0.62)], lambda i, k: shade(0xA2AFC2, 0.95 + 0.05 * (k % 3)), sides)
    return s.part("RF_SQUARE_STAR", (0, 0.5, 0))


# ---------------------------------------------------------------- goods, shop fittings and other things whose contents change
SMALL, TALL, LONG, WIDE, HERO = (1.4, 1.4, 1.4), (1.4, 3.2, 1.4), (5, 1.2, 1.4), (3, 2, 2), (3, 4, 3)
BONE, BARKS, PLAIN = 0xB9A98C, (0x5E4B49, 0x4F4041, 0x6A5550, 0x564546), (0x8A8F9A, 0x9C8466, 0x6C7683)


def horn(s, path, r, color=BONE, sides=7):
    """Tusk or horn: thick at the root, its rings darker towards it, ending in a point."""
    n = len(path)
    return pipe(s, path, [r * (1 - (k / (n - 1)) ** 1.5) for k in range(n)], lambda i, k: shade(color, (0.78 + 0.3 * i / n) * (0.97 + 0.03 * (k % 2))), sides)


def goods(kit):
    """Plain stand-ins until real items exist, one for each size of slot. They stand on their origin."""
    a, b, c = PLAIN
    kit.mesh("RF_ITEM_BOX", Shape().box((0, 0.55, 0), (1.2, 1.1, 1.1), b, top=0.94).box((0, 0.62, 0), (1.26, 0.22, 1.16), c), solid=False)
    kit.mesh("RF_ITEM_ROUND", lathe(Shape(), (0, 0, 0), [(0.3, 0), (0.62, 0.35), (0.6, 0.8), (0.25, 1.1)], b, 7), solid=False)
    kit.mesh("RF_ITEM_BOTTLE", lathe(Shape(), (0, 0, 0), [(0.5, 0), (0.62, 0.4), (0.6, 1.3), (0.24, 1.9), (0.24, 2.5), (0.34, 2.55), (0.34, 2.8)], lambda i, k: c if i < 3 else b, 8), solid=False)
    s = Shape().box((-1.75, 0.4, 0), (1.3, 0.34, 0.34), b).box((-1.05, 0.4, 0), (0.3, 0.4, 1.3), c)
    kit.mesh("RF_ITEM_BLADE", s.hull([(x, 0.4 + y, z) for x, z in ((-0.9, 0.36), (-0.9, -0.36), (1.7, 0.3), (1.7, -0.3), (2.4, 0)) for y in (-0.1, 0.1)], a), solid=False)
    kit.mesh("RF_ITEM_ROLL", Shape().cylinder((-1.35, 0.75, 0), 0.75, 2.7, b, 8, roll=-90).cylinder((-0.3, 0.75, 0), 0.8, 0.5, c, 8, roll=-90), solid=False)
    s = lathe(Shape(), (0, 0, 0), [(0.9, 0), (0.35, 0.3), (0.35, 1.5), (1.15, 1.7), (1.35, 2.5), (1.1, 3.2), (0.3, 3.6)], lambda i, k: c if i < 3 else a, 8)
    kit.mesh("RF_ITEM_HERO", s, solid=False)
    kit.mesh("RF_ITEM_FISH", loft(Shape(), [[(x, 0.4 + math.sin(t) * h, math.cos(t) * w) for t in np.arange(6) * math.pi / 3] for x, h, w in ((-2.1, 0.06, 0.5), (-1.5, 0.12, 0.14), (0.2, 0.38, 0.5), (1.4, 0.3, 0.38), (2.1, 0.08, 0.1))], a), solid=False)
    kit.mesh("RF_ITEM_PAPER", Shape().box((0, 0.75, 0.05), (1.15, 1.5, 0.08), 0xB3A78C).box((0, 1.35, 0.12), (0.2, 0.2, 0.12), RED), solid=False)


def frame_board(s, at, w, h, color=TRIM, face=None):
    """Thick plank panel facing +Z with a chamfered frame."""
    x, y, z = at
    s.box(at, (w, h, 0.4), face or shade(LOG, 0.8))
    for e in (-1, 1):
        s.box((x + e * w / 2, y, z + 0.1), (0.7, h + 0.7, 0.9), color, top=0.96).box((x, y + e * h / 2, z + 0.1), (w + 1.5, 0.7, 0.8), shade(color, 1.12))
    return s


def fittings(kit):
    s = Shape()  # counter, 16 long: fat slab on butts, iron straps, horned corners
    for x in (-6, -2, 2, 6):
        s.box((x, 1.5, 0), (3.8, 3.0, 2.0), shade(TRIM, 0.8 + 0.09 * (x in (-2, 6))), top=0.96)
    s.hull([(x * q, 3.0 + y, z * q ** 3) for y, q in ((0, 0.985), (0.25, 1), (0.6, 1), (0.8, 0.985)) for x in (-8.2, 8.2) for z in (-1.7, 1.7)], shade(TRIM, 1.25))
    for x in (-6.9, 0, 6.9):
        s.box((x, 2.0, 0), (0.6, 4.05, 3.6), IRON, top=0.97)
    for e in (-1, 1):
        horn(s, [(e * 7.9, 0.4, 1.3), (e * 9.0, 1.4, 1.9), (e * 9.2, 3, 2.2), (e * 8.6, 4.6, 2.2)], 0.5)
    kit.mesh("RF_COUNTER", s)
    s = Shape()  # shelves, 8 wide against a wall: boards at 0.8, 4.4 and 8
    for x in (-4, 4):
        s.box((x, 4.7, 0), (0.7, 9.8, 2.0), TRIM, top=0.92).hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((9.5, -1), (9.5, 0.9), (10.9, 1.5), (9.9, -1))], shade(TRIM, 1.2))
    for y in (0.6, 4.2, 7.8):
        s.box((0, y, 0), (7.5, 0.4, 1.9), shade(TRIM, 1.25)).box((0, y - 0.15, 0.95), (7.4, 0.55, 0.25), shade(TRIM, 0.9))
    s.box((0, 5, -0.9), (7.6, 9, 0.25), shade(LOG, 0.75))
    kit.mesh("RF_SHELF", s)
    s = Shape()  # rack for long things, 7 wide: arms at 1.6, 4 and 6.4
    for x in (-2.0, 2.0):
        s.box((x, 4.2, -0.3), (0.8, 8.6, 0.8), LOG, top=0.9)
        for y in (1.4, 3.8, 6.2):
            horn(s, [(x, y, 0), (x, y - 0.1, 1.1), (x, y + 0.5, 1.7)], 0.32, sides=5)
    s.box((0, 8.2, -0.3), (6.6, 0.9, 0.9), TRIM).box((0, 0.5, -0.2), (6, 0.8, 1.4), TRIM)
    for e in (-1, 1):
        horn(s, [(e * 3, 8.2, -0.3), (e * 4.4, 8.6, -0.3), (e * 4.8, 10.2, -0.3)], 0.5, sides=6)
    kit.mesh("RF_RACK", s)
    s = Shape().box((0, 0.3, 0), (4.4, 0.9, 4.4), shade(STONE, 0.8), top=0.92).box((0, 1.5, 0), (2.9, 1.8, 2.9), STONE, top=0.86, yaw=0).box((0, 2.55, 0), (3.9, 0.5, 3.9), shade(STONE, 1.14))
    for a in range(4):
        t = math.radians(45 + 90 * a)
        horn(s, [(math.sin(t) * 2.2, 0.4, math.cos(t) * 2.2), (math.sin(t) * 2.9, 1.4, math.cos(t) * 2.9), (math.sin(t) * 2.7, 3.2, math.cos(t) * 2.7)], 0.36, IRON, 5)
    kit.mesh("RF_PEDESTAL", s)  # top at 2.8
    s = Shape()  # stand for a suit of armour: slot at 1.4
    s.cylinder((0, 0, 0), 1.7, 0.6, shade(TRIM, 0.9), 8, 1.5).box((0, 3.4, -0.9), (0.7, 6.6, 0.7), LOG).box((0, 5.7, -0.8), (4.4, 0.7, 0.8), TRIM).box((0, 1.0, -0.2), (3, 0.5, 2.4), shade(TRIM, 1.2))
    kit.mesh("RF_STAND", s)
    s = Shape()  # rail with four hooks, hung on a wall: hooks at -4.5, -1.5, 1.5, 4.5
    timber(s, (-6.4, 0, 0), (6.4, 0, 0), 0.7, TRIM, sides=6)
    for x in (-4.5, -1.5, 1.5, 4.5):
        pipe(s, [(x, 0, 0.3), (x, -0.5, 0.8), (x, -0.2, 1.3)], [0.14, 0.14, 0.05], IRON, 5)
    kit.mesh("RF_HOOKS", s, solid=False)
    s = Shape()  # display case with an iron grille; its lid is apart, hinged at the back
    s.box((0, 1.3, 0), (6, 2.6, 3), shade(TRIM, 0.85), top=0.95).box((0, 2.7, 0), (6.4, 0.35, 3.4), shade(TRIM, 1.2))
    for x in (-3, -1, 1, 3):
        for z in (-1.5, 1.5):
            s.box((x, 3.7, z), (0.2, 1.9, 0.2), IRON)
    kit.mesh("RF_CASE", s)
    s = Shape().box((0, 0.1, 1.6), (6.4, 0.25, 0.3), IRON).box((0, 0.1, 0.05), (6.4, 0.25, 0.3), IRON).box((0, 0.1, 3.15), (6.4, 0.25, 0.3), IRON)
    for x in (-3.1, -1, 1, 3.1):
        s.box((x, 0.1, 1.6), (0.22, 0.2, 3.3), IRON)
    kit.mesh("RF_CASE_LID", s, solid=False)
    s = Shape().cylinder((0, 0, 0), 0.8, 0.3, shade(TRIM, 1.1), 8, 0.6).box((0, 1.4, 0), (0.24, 2.6, 0.24), OCHRE).rock((0, 2.8, 0), (0.6, 0.6, 0.6), OCHRE, 2)
    kit.mesh("RF_SCALES", s, solid=False)
    s = Shape().box((0, 0, 0), (3.4, 0.2, 0.24), OCHRE)
    for e in (-1, 1):
        s.beam((e * 1.6, 0, 0), (e * 1.6, -1.2, 0), 0.1, IRON)
        lathe(s, (e * 1.6, -1.45, 0), [(0.2, 0), (0.6, 0.12), (0.7, 0.3), (0.5, 0.26)], OCHRE, 8)
    kit.mesh("RF_SCALES_BEAM", s, solid=False, anim="Sway")
    kit.fit("RF_SCALES", "RF_SCALES_BEAM", (0, 2.6, 0))
    kit.mesh("RF_SIGN", frame_board(Shape(), (0, 0, 0), 7, 4.6, TRIM, 0x3E3436), solid=False)  # blank face; the emblem is its own piece
    icons = {k: Shape() for k in ("BLADES", "ARMOUR", "POTIONS", "FURS", "CURIOS", "TOOLS", "FISH", "FOOD", "ICE")}
    for e in (-1, 1):
        icons["BLADES"].box((0, 0, 0.1 * e), (4.6, 0.55, 0.2), PLAIN[0], roll=38 * e).box((-1.5, -1.15 * e, 0.12 * e + 0.1), (0.4, 1.3, 0.25), OCHRE, roll=38 * e)
        horn(icons["ARMOUR"], [(e * 0.9, 0.3, 0), (e * 1.9, 0.6, 0), (e * 2.1, 1.7, 0)], 0.36, sides=5)
        icons["CURIOS"].box((e * 0.75, 0, 0), (1.3, 1.3, 0.3), 0x5AA0C8, roll=45)
    icons["ARMOUR"].hull([(x, y, z) for x, y in ((-1.1, -1.4), (1.1, -1.4), (1.2, 0.3), (-1.2, 0.3), (0.6, 1.3), (-0.6, 1.3)) for z in (-0.15, 0.3)], PLAIN[0]).box((0, -0.4, 0.3), (0.35, 1.9, 0.3), IRON)
    icons["POTIONS"].hull([(x, y, z) for x, y in ((-1.2, -1.5), (1.2, -1.5), (1.5, -0.6), (-1.5, -0.6), (0.45, 0.5), (-0.45, 0.5)) for z in (-0.15, 0.3)], 0x3F8FB0).box((0, 0.95, 0.05), (0.8, 1.0, 0.4), CUT)
    icons["FURS"].hull([(x, y, z) for x, y in ((-1.9, 1.3), (1.9, 1.3), (1.1, 0), (1.7, -1.5), (-1.7, -1.5), (-1.1, 0)) for z in (-0.1, 0.25)], FUR)
    icons["TOOLS"].box((0, -0.4, 0), (0.45, 2.8, 0.35), CUT).box((0, 1.0, 0.05), (2.6, 1.1, 0.5), PLAIN[0], top=0.9)
    icons["FISH"].hull([(math.cos(t) * 1.5 - 0.3, math.sin(t) * 0.8, z) for t in np.arange(8) * math.pi / 4 for z in (-0.1, 0.25)], FISH[0]).hull([(x, y, z) for x, y in ((0.9, 0), (2.1, 1.0), (2.1, -1.0)) for z in (-0.1, 0.2)], FISH[2])
    lathe(icons["FOOD"], (0, -1.4, 0), [(0.9, 0), (1.05, 0.4), (1.05, 1.7), (1.15, 2.1), (0.9, 2.3)], lambda i, k: CUT if i < 3 else 0xC9B68E, 8).box((1.35, -0.4, 0), (0.7, 1.4, 0.35), CUT)
    icons["ICE"].add(star(1.7, (ICE[3], ICE[0]), 6, 0.36, 0.3, flat=False))
    for k, s in icons.items():
        kit.mesh(f"RF_ICON_{k}", s, solid=False)
    for name, a, b in (("RF_AWNING", RED, 0x3A3436), ("RF_AWNING_BLUE", 0x2F6F9E, 0xA99A80)):  # hung from a wall: 18 wide, 9 out, points along the edge
        rings, n = [], 9
        for k in range(n + 1):
            x, sag = -9 + 2 * k, 0.35 * (k % 2)
            up = [(0, 0), (-1.5 - sag, 4.5), (-3.9 - sag, 9), (-5.4 + 0.9 * (k % 2), 9.4)]
            rings.append([(x, y, z) for y, z in up] + [(x, y - 0.25, z - 0.15) for y, z in reversed(up)])
        kit.mesh(name, loft(Shape(), rings, lambda i, k, a=a, b=b: shade((a, b)[i % 2], (1.05, 0.98, 0.86, 0.8, 0.75, 0.75, 0.75, 0.9)[k])), solid=False, anim="Sway")
    # Things that open, with the lid apart and its origin on the hinge.
    for name, color, w, d, h in (("RF_CHEST", TRIM, 4, 2.6, 1.9), ("RF_CRATE", CUT, 3, 3, 2.6)):
        s = Shape().box((0, h / 2, 0), (w - 0.3, h - 0.1, d - 0.3), shade(color, 0.6))
        for y in np.arange(0.35, h, 0.75):
            s.box((0, y, 0), (w, 0.66, d), shade(color, 1.0 + 0.1 * (round(y * 4) % 2)))
        for x in (-1, 1):
            s.box((x * (w / 2 - 0.35), h / 2, 0), (0.5, h + 0.1, d + 0.25), IRON if name == "RF_CHEST" else shade(color, 0.8))
        kit.mesh(name, s)
        lid = Shape()
        if name == "RF_CHEST":
            lid.hull([(x, 0.02 + math.sin(t) * 1.1, d / 2 - math.cos(t) * d / 2) for x in (-w / 2, w / 2) for t in np.arange(5) * math.pi / 4], shade(color, 1.1))
            for x in (-1, 1):
                lid.hull([(x * (w / 2 - 0.35) + e, math.sin(t) * 1.22, d / 2 - math.cos(t) * (d / 2 + 0.12)) for e in (-0.25, 0.25) for t in np.arange(5) * math.pi / 4], IRON)
            lid.box((0, 0.1, d + 0.1), (0.8, 1.0, 0.3), OCHRE)
        else:
            lid.box((0, 0.15, d / 2), (w + 0.2, 0.3, d + 0.2), shade(color, 1.15)).box((0, 0.36, d / 2), (0.6, 0.2, d), shade(color, 0.85))
        kit.mesh(name + "_LID", lid)
        kit.fit(name, name + "_LID", (0, h, -d / 2))
        kit.show(name, "INSIDE", (0, 0.4, 0), WIDE)



# What each trade needs: fittings (mesh, x, y, z, yaw) and slots (name, x, y, z, size, stand-in, yaw), in the shop's own axes with
# the counter's middle at the origin of "counter" rows. Back wall fittings stand at Z = -8.4.
def shelf_slots(tag, x, z, size, item, n, rows=(0.8, 4.4)):
    return [(f"{tag}_{r}{k}", x + (k - (n - 1) / 2) * 6.6 / n, y, z, size, item, 0) for r, y in enumerate(rows) for k in range(n)]


def rack_slots(tag, x, z):
    return [(f"{tag}_{k}", x, y, z + 1.0, LONG, "RF_ITEM_BLADE", 0) for k, y in enumerate((1.6, 4.0, 6.4))]


TRADE = {
    "BLADES": ([("RF_RACK", -8, 0, -8.4, 0), ("RF_RACK", 8, 0, -8.4, 0), ("RF_STAND", 0, 0, -7.6, 0)],
               rack_slots("RACK_A", -8, -8.4) + rack_slots("RACK_B", 8, -8.4) + [("HERO", 0, 1.3, -7.3, HERO, "RF_ITEM_HERO", 0)], [("LONG", LONG, "RF_ITEM_BLADE")] * 2),
    "ARMOUR": ([("RF_STAND", -9, 0, -7.4, 0), ("RF_STAND", 9, 0, -7.4, 0), ("RF_SHELF", 0, 0, -8.4, 0)],
               [("HERO_A", -9, 1.3, -7.1, HERO, "RF_ITEM_HERO", 0), ("HERO_B", 9, 1.3, -7.1, HERO, "RF_ITEM_HERO", 0)] + shelf_slots("SHELF", 0, -8.3, WIDE, "RF_ITEM_BOX", 2), [("WIDE", WIDE, "RF_ITEM_ROLL")] * 2),
    "POTIONS": ([("RF_SHELF", x, 0, -8.4, 0) for x in (-8.6, 0, 8.6)],
                [q for k, x in enumerate((-8.6, 0, 8.6)) for q in shelf_slots(f"SHELF_{k}", x, -8.3, TALL, "RF_ITEM_BOTTLE", 4 if k == 1 else 3)], [("TALL", TALL, "RF_ITEM_BOTTLE"), ("SMALL", SMALL, "RF_ITEM_ROUND"), ("TALL", TALL, "RF_ITEM_BOTTLE")]),
    "FURS": ([("RF_SHELF", -8, 0, -8.4, 0), ("RF_SHELF", 8, 0, -8.4, 0), ("RF_STAND", 0, 0, -7.4, 0)],
             shelf_slots("SHELF_A", -8, -8.3, WIDE, "RF_ITEM_ROLL", 2) + shelf_slots("SHELF_B", 8, -8.3, WIDE, "RF_ITEM_ROLL", 2) + [("HERO", 0, 1.3, -7.1, HERO, "RF_ITEM_HERO", 0)], [("WIDE", WIDE, "RF_ITEM_ROLL")] * 2),
    "CURIOS": ([("RF_SHELF", -8, 0, -8.4, 0), ("RF_PEDESTAL", 0, 0, -6.8, 0), ("RF_CASE", 8, 0, -7, 0)],
               shelf_slots("SHELF", -8, -8.3, SMALL, "RF_ITEM_BOX", 3) + [("HERO", 0, 2.8, -6.8, HERO, "RF_ITEM_HERO", 0)] + [(f"CASE_{k}", 6 + 2 * k, 2.9, -7, SMALL, "RF_ITEM_BOX", 0) for k in range(3)], [("SMALL", SMALL, "RF_ITEM_BOX")] * 4),
}


def keep(s, x, z, y=0.0, front=0.0, away=4.5):
    """Where the keeper stands, and three places for customers facing the counter."""
    s.show("KEEPER", (x, y, z - 3.6), (3, 6, 3), None, 0, "stand")
    for k, e in enumerate((-5, 0, 5)):
        s.show(f"CUSTOMER_{k}", (x + e, front, z + away), (3, 6, 3), None, 180, "stand")


def counter(s, at, items):
    """The counter with scales on it and slots along its top (3.8 up)."""
    s.part("RF_COUNTER", at).part("RF_SCALES", (at[0] + 6.3, at[1] + 3.8, at[2] - 0.2), 0, 0.85)
    room = np.linspace(-5.4, 3.6, len(items))
    for k, ((_, size, item), x) in enumerate(zip(items, room)):
        s.show(f"COUNTER_{k}", (at[0] + x, at[1] + 3.8, at[2] + 0.2), size, item, 0)


# ---------------------------------------------------------------- houses of the new streets
def facet(s, a0, a1, b0, b1, rows, wide, tones, seed):
    """Shakes on one tapering roof face, a to b upwards."""
    a0, a1, b0, b1, rng = *(np.array(p, float) for p in (a0, a1, b0, b1)), np.random.default_rng(seed)
    nrm = np.cross(a1 - a0, (b0 + b1 - a0 - a1) / 2)
    nrm /= np.linalg.norm(nrm) * (1 if nrm[1] > 0 else -1)
    for j in range(rows):
        lo, hi = max(0, j / rows - 0.02), min(1, (j + 1.12) / rows)
        n = max(1, round(np.linalg.norm((a1 - a0) + ((b1 - b0) - (a1 - a0)) * lo) / wide))
        for k in range(n):
            drop = rng.uniform(-0.02, 0.03) * (j > 0)

            def p(u, t):
                return a0 + (a1 - a0) * u + ((b0 + (b1 - b0) * u) - (a0 + (a1 - a0) * u)) * t
            u0, u1 = (k + 0.02) / n, (k + 0.98) / n
            s.hull([p(u, lo + drop) + nrm * o for u in (u0, u1) for o in (0, 0.65)] + [p(u, hi) + nrm * o for u in (u0, u1) for o in (0, 0.12)], shade(tones[rng.integers(len(tones))], rng.uniform(0.92, 1.08)))
    return s


def footing(w, d, seed=1, door=(0.0, 0.0), scale=1.0, tone=TRIM, tusks=True):
    """What a variant of a house is built round: dark stone below, the door with its worn steps, tusks beside it."""
    s = House()
    stones(s, w, d, 2.4, 5, seed=seed, size=4.4, rows=1)
    s.add(doorway("RF_DOOR", scale=scale, tone=tone, seed=seed), (door[0], 1.6, door[1]))
    for e in (-1, 1) if tusks else ():
        x = door[0] + e * 4.4 * scale
        horn(s, [(x, 0.4, door[1] + 1.4), (x + e * 1.8, 3.4, door[1] + 2.0), (x + e * 1.9, 7.2, door[1] + 2.0), (x + e * 0.2, 11, door[1] + 1.8), (x - e * 1.9, 12.8, door[1] + 1.6)], 0.85)
    return s


def trim_gable(line, half, y, seed, windows=1, color=LOG, wide=2.4):
    g = House()
    cladding(g, line, half, y, 0, shade(color, 1.08), wide, seed)
    tie(g, half, y, 0.5, 1.4)
    if windows:
        g.add(pane(3.4, 4, shutter=1), (0, y + 5, 0.35))
    for x in (-1, 1):
        plank(g, (x * half * 0.8, y + 0.8), (x * half * 0.32, y + 9.4), 1.0, 0.6, TRIM, 0.5)
    return g


HUT = [(12.6, 4.6), (8.6, 10.4), (0, 35)]


def hut_walls():
    """Narrow house, nearly all roof, gable to the street."""
    s = House()
    logs(s, 16, 18, 2.4, 10, size=2.5)
    for z, turned in ((9, 0), (-9, 180)):
        gable_wall(s, (0, 0, z - 0.6 * np.sign(z)), 1, 16, HUT, shade(LOG, 0.8), 90)
        s.add(trim_gable(HUT, 7.6, 10.4, 3 + turned), (0, 0, z), turned)
    for x in (-1, 1):
        s.add(pane(2.8, 3, plain=True), (x * 8.4, 6.2, -2), 90 * x)
    s.add(pane(3, 3, plain=True), (0, 6.2, -9.3), 180)
    return s


def steep(length, line, yaw, seed, tones, k=5.0, **kw):
    s = House()
    roof(s, (0, 0, 0), length, line, yaw, seed, heads=(k, k * 0.8), wide=4.6, lap=4.4, rafters=False, tones=tones, thick=0.9, **kw)
    return s


def tower_walls():
    """Three floors, each leaning out over the one below."""
    s = House()
    logs(s, 14, 14, 2.4, 13, size=2.65)
    for y0, y1, w, tone in ((13, 24, 17, 1.1), (24, 34, 20, 0.95)):
        for e in (-1, 1):
            for q in (-1, 0, 1):
                s.beam((q * (w / 2 - 2), y0 - 3.4, e * (w / 2 - 1.9)), (q * (w / 2 - 1.2), y0 + 0.2, e * (w / 2 + 0.3)), 1.0, TRIM).beam((e * (w / 2 - 1.9), y0 - 3.4, q * (w / 2 - 2)), (e * (w / 2 + 0.3), y0 + 0.2, q * (w / 2 - 1.2)), 1.0, TRIM)
        s.box((0, (y0 + y1) / 2, 0), (w - 0.8, y1 - y0, w - 0.8), shade(LOG, 0.7)).box((0, y0 + 0.4, 0), (w + 1, 1.2, w + 1), TRIM)
        for a in range(4):
            g = House()
            for k in range(7):
                x = (k - 3) * (w - 1) / 7
                g.box((x, (y0 + y1) / 2 + 0.4, 0), ((w - 1) / 7 - 0.12, y1 - y0 - 0.9, 0.7 + 0.15 * (k % 2)), shade(LOG, tone * (0.94 + 0.08 * (k * 3 % 4))))
            if a % 2 == 0 or y0 < 20:
                g.add(pane(3.4, 4, shutter=1 if a == 0 else 0, plain=a > 0), (0, y0 + 5.6, 0.5))
            g.box((-w / 2 + 0.3, (y0 + y1) / 2, -0.1), (1.3, y1 - y0, 1.3), TRIM)
            t = math.radians(a * 90)
            s.add(g, (math.sin(t) * (w / 2 - 0.4), 0, math.cos(t) * (w / 2 - 0.4)), a * 90)
    s.add(pane(2.8, 3, plain=True), (7.3, 6.6, 0), 90)
    return s


def spire(tones, lean=3.0):
    """Witch's hat of shakes, bent at the tip, horned at its corners."""
    s = House()
    ring = [(14.6, 31, 0), (10.6, 37, 0), (6.4, 50, 0.3), (2.6, 64, lean * 0.5), (0.35, 76, lean * 1.6)]

    def corners(h, y, x):
        return [np.array((x + a * h, y, b * h)) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    pts = [corners(*r) for r in ring]
    loft(s, pts, shade(tones[1], 0.75))
    for i in range(4):
        for k in range(4):
            facet(s, pts[i][k], pts[i][(k + 1) % 4], pts[i + 1][k], pts[i + 1][(k + 1) % 4], (2, 3, 3, 2)[i], (4.4, 4.2, 3.8, 3)[i], tones, i * 9 + k)
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        horn(s, [(a * 13.4, 31.4, b * 13.4), (a * 16, 31.6, b * 16), (a * 17.6, 33.4, b * 17.6), (a * 17.8, 36.4, b * 17.8)], 0.9)
    r2 = [[np.array((r[2] + math.sin(t) * r[0] * q, r[1] + dy, math.cos(t) * r[0] * q)) for t in np.arange(8) * math.pi / 4] for r, q, dy in ((ring[2], 1.22, -4.4), (ring[2], 1.36, -1.6), (ring[2], 1.12, 2.4), (ring[3], 1.3, 0), (ring[3], 0.5, 6))]
    loft(s, r2, lambda i, k: (SNOW_DEEP, SNOW_LOW, SNOW, SNOW)[i])
    s.beam((lean * 1.6, 74, 0), (lean * 1.6, 80, 0), 0.5, IRON)
    s.part("RF_VANE", (lean * 1.6, 79, 0))
    return s


def turf():
    """Long low house half in the hill: its back roof runs down to the ground, so it can be climbed."""
    s = House()
    stones(s, 30, 21, 1.6, 5, at=(0, 0.5), seed=6, size=5, rows=1)
    logs(s, 28, 10, 1.6, 9.2, at=(0, 5.5), size=2.5)
    rng, rings = np.random.default_rng(4), []
    for k, x in enumerate(np.linspace(-16.4, 16.4, 12)):
        j = lambda q: rng.uniform(-q, q)
        end = 0 if 0 < k < 11 else 0.9
        rings.append([(x, 8.0 + j(0.2), 14.6 + j(0.3)), (x, 10.2 - end + j(0.2), 14.2), (x, 15.4 - end + j(0.5), 8.2), (x, 19.6 - end + j(0.5), 1.0), (x, 16.4 - end + j(0.6), -6), (x, 8.6 - end + j(0.6), -12.4), (x, 0.6, -18.4 + j(0.6)), (x, -4, -18.6),
                      (x, -4, -9), (x, 9, -4), (x, 9.2, 10)])
    loft(s, rings, lambda i, k: (0x4E433C, SNOW_LOW, SNOW, SNOW, SNOW, SNOW_LOW, SNOW_DEEP, STONE, DARK, DARK, 0x43393A)[k])
    for e in (-1, 1):  # gable ends: stone below, boards crossing into horns above
        s.hull([(e * x, y, z) for x in (13.4, 15.6) for y, z in ((-3, -16), (-3, 11), (8.4, 11.4), (17.8, 1), (14.8, -6), (7, -12.4))], shade(STONE, 0.72))
        for z0, y0, z1, y1 in ((15.4, 8.2, -1.6, 22.4), (-13.6, 8.6, 3.4, 23.2)):
            s.beam((e * 16.8, y0, z0), (e * 16.8, y1, z1), 1.6, TRIM)
            out = np.sign(z1 - z0)
            horn(s, [(e * 16.8, y1, z1), (e * 16.8, y1 + 1.8, z1 + 1.2 * out), (e * 16.8, y1 + 4.4, z1 + 1.6 * out), (e * 16.8, y1 + 6.6, z1 + 0.6 * out)], 0.8)
        for k in range(5):
            s.rock((e * 15.6, 1.2 + 2.6 * (k % 3), 7 - 4.6 * k), (2.2, 3.4, 4.8), shade(STONE, 0.84 + 0.07 * (k % 3)), k + 9, 12)
        s.add(pane(3.4, 3, shutter=0), (e * 9.4, 5.6, 10.9))
    for x in (-12, -5.2, 5.2, 12):
        s.box((x, 5, 13.4), (1.5, 8.6, 1.5), LOG, top=0.9).box((x, 0.8, 13.4), (2.4, 2.4, 2.4), STONE, top=0.85)
    timber(s, (-17, 8.9, 13.4), (17, 8.9, 13.4), 1.5, TRIM)
    return stack(s, 7, -3, 13, 25, 3.8)


LODGE = [(15.4, 17), (11, 21.2), (0, 42)]


def lodge():
    """Stone below, timber above, a gallery all along the front and an outside stair up to it."""
    s = House()
    s.box((0, 6, -1), (25, 10, 15), shade(STONE, 0.62))
    rng = np.random.default_rng(8)
    for face, (w, d) in enumerate(((26, 8), (16, 13), (26, 8), (16, 13))):  # coursed stone, big and few
        r = Shape()
        for row in range(4):
            n = 6 if w > 20 else 4
            cut = np.linspace(-w / 2, w / 2, n + 1)
            cut[1:-1] += rng.uniform(-0.8, 0.8, n - 1) + (1 if row % 2 else -0.6)
            for a, b in zip(cut, cut[1:]):
                r.box(((a + b) / 2, 2.4 + row * 2.3, d - 0.1 + rng.uniform(0, 0.3)), (b - a - 0.16, 2.16, 1.1), shade(STONE, rng.uniform(0.86, 1.1)), top=0.97)
        s.add(r, (0, 0, -1), face * 90)
    s.box((0, 11.2, 0.6), (30, 1.2, 25), shade(TRIM, 0.9))
    logs(s, 26, 17, 11.8, 21, shade(LOG, 1.08), at=(0, -1.4), size=2.3)
    for e in (-1, 1):
        gable_wall(s, (e * 12.4, 0, 0), 1, 20, LODGE, shade(LOG, 0.8))
        s.add(trim_gable(LODGE, 9.8, 21.4, 12 + e), (e * 13, 0, 0), e * 90)
    for x in (-14, -5, 5, 14):  # gallery: fat posts, rail, braces
        s.box((x, 5, 12.2), (1.6, 12.6, 1.6), LOG, top=0.92).box((x, 15.6, 12.2), (1.2, 8, 1.2), TRIM)
        s.beam((x, 8, 12), (x, 11, 8.6), 0.8, TRIM)
    for a, b in ((-14, -5), (-5, 5), (5, 14)):
        s.box(((a + b) / 2, 15.2, 12.2), (b - a, 0.7, 0.9), shade(TRIM, 1.2))
        s.beam((a, 12, 12.2), (b, 15, 12.2), 0.55, TRIM).beam((a, 15, 12.2), (b, 12, 12.2), 0.55, TRIM)
    for x in (-8, 8):
        s.add(pane(3.6, 4, shutter=1), (x, 16.6, 7.4))
        s.add(pane(3.4, 3.4), (x, 6.6, 7.4))
        s.add(pane(3.4, 3.4, plain=True), (x, 16.4, -10.2), 180)
    s.add(doorway("RF_DOOR", scale=0.9, step=False), (0, 11.8, 7.2))
    for k in range(8):  # outside stair along the +X side, up to the gallery
        s.box((15.8, 0.7 + k * 1.42, -11.4 + k * 2.6), (4, 0.6, 2.9), shade(TRIM, 1.1 + 0.08 * (k % 2)), yaw=(k % 3) - 1)
    s.hull([(x, y, z) for x in (13.9, 14.5) for y, z in ((-3, -13), (0.6, -13), (11.4, 9), (9.6, 9))], TRIM).hull([(x, y, z) for x in (17.2, 17.8) for y, z in ((-3, -13), (0.6, -13), (11.4, 9), (9.6, 9))], TRIM)
    s.box((16, 11.2, 10.4), (4.6, 1.2, 5), TRIM)
    for y, z in ((3.4, -9), (7.4, -1.5), (14, 9)):
        s.box((17.5, y, z), (0.8, 6.4, 0.8), LOG)
    s.beam((17.5, 5.6, -10), (17.5, 16.4, 9.4), 0.7, shade(TRIM, 1.15))
    return s


SHOP = [(19.4, 9.6), (15, 13.6), (0, 41)]


def shop_walls():
    """Shop: the whole front stands open under a steep gable; inside, a floor, a dark back wall and lit side windows."""
    s = House()
    s.box((0, 0.1, 0.6), (28, 0.8, 21), shade(TRIM, 0.75))
    for k in range(6):
        s.box((-11.7 + 4.68 * k, 0.55, 0.8), (4.5, 0.3, 20), shade(TRIM, 0.95 + 0.08 * (k % 3)))
    for e in (-1, 1):
        for k in range(5):  # side walls of thick logs
            timber(s, (e * 13.8, 2 + k * 2.4, -11.4), (e * 13.8, 2 + k * 2.4, 10.6), 2.5, shade(LOG, 0.92 + 0.08 * (k % 3)), seed=k)
        s.box((e * 12.6, 7, 10.4), (3, 14, 2.4), LOG, top=0.9).box((e * 12.6, 1.2, 10.6), (4, 3, 3.4), STONE, top=0.85)
        s.beam((e * 11.4, 8, 10.6), (e * 6.6, 13.2, 10.6), 1.3, TRIM)
        s.add(pane(4, 3.6), (e * 15.2, 7.4, 0), e * 90)
    for k in range(5):
        timber(s, (-15, 2 + k * 2.4, -10.4), (15, 2 + k * 2.4, -10.4), 2.4, shade(LOG, 0.7 + 0.05 * (k % 2)), seed=k)
    s.box((0, 6.8, -9.6), (27, 13.6, 0.4), shade(LOG, 0.62)).box((0, 13.4, 0), (28.6, 1.2, 21.4), shade(LOG, 0.7)).box((0, 13.2, 10.8), (30, 2, 1.8), TRIM)
    for z, turned in ((10.4, 0), (-10.8, 180)):
        gable_wall(s, (0, 0, z), 1, 27, SHOP, shade(LOG, 0.8), 90)
        g = House()
        cladding(g, SHOP, 13, 14.6, 0, shade(LOG, 1.08), 3, 3 + turned)
        tie(g, 7.6, 27, 0.6, 1.4)
        if turned:
            g.add(pane(3.4, 4, plain=True), (0, 20, 0.4))
        s.add(g, (0, 0, z + 0.6 * np.sign(z)), turned)
    s.add(pane(3, 3.6), (0, 31, 11.4))
    return s


def shop(kind, awning="RF_AWNING", roof_="RF_SHOP_ROOF"):
    """One trade: its own stone footing, then everything else as parts."""
    s = House()
    stones(s, 31, 22, 0.1, 6, seed=len(kind), size=5, rows=1)
    s.box((0, -0.9, 13), (22, 2.2, 5), shade(STONE, 0.95), top=0.97).box((0, -1.6, 15.4), (24, 2.2, 4), shade(STONE, 0.86), top=0.97)
    s.part("RF_SHOP_WALLS", (0, 0, 0)).part(roof_, (0, 0, 0)).part(awning, (0, 13, 11.9)).part("RF_SIGN", (0, 21, 12.2), 0, 1.25).part(f"RF_ICON_{kind}", (0, 21, 12.6), 0, 1.2)
    fits, slots, top = TRADE[kind]
    for mesh, x, y, z, yaw in fits:
        s.part(mesh, (x, y + 0.7, z), yaw)
    for name, x, y, z, size, item, yaw in slots:
        s.show(name, (x, y + 0.7, z), size, item, yaw)
    counter(s, (0, 0.7, 7.4), top)
    keep(s, 0, 7.4, 0.7, -0.5, 9.5)
    for e in (-1, 1):
        s.part("RF_LANTERN", (e * 8.6, 11.4, 10.6), 0, 0.9)
    return s


HALL_LOW, HALL_TOP = [(19.4, 8.6), (14, 14.4), (11.4, 19.6)], [(14.4, 19), (10.6, 23), (0, 50)]


def hall_walls():
    s = House()
    logs(s, 42, 24, 2.4, 14.4, size=3)
    logs(s, 38, 19, 17, 24, shade(LOG, 1.1), size=2.4)
    for e in (-1, 1):
        gable_wall(s, (e * 18.6, 0, 0), 1, 19, HALL_TOP, shade(LOG, 0.8))
        s.add(trim_gable(HALL_TOP, 9.4, 24.4, 4 + e, wide=2.8), (e * 19.2, 0, 0), e * 90)
        for x in (-16, 16):
            s.add(pane(3.6, 4.4, plain=e < 0), (x, 8.8, e * 12.4), 0 if e > 0 else 180)
        s.add(pane(4, 4.4), (e * 21.4, 8.8, 0), e * 90)
        for x in (-11, -4, 4, 11):
            s.box((x, 21, e * 9.9), (2.4, 2.8, 0.3), DARK)
            s.glow.box((x, 21, e * 10.05), (1.9, 2.3, 0.3), FIRE)
    return s


def hall_roof(tones):
    s = House()
    roof(s, (0, 0, 0), 48, HALL_LOW, 0, 11, cover=(0.2, 0.42), heads=(0, 0), wide=5.4, lap=4.8, rafters=False, beams=False, blow=False, tones=tones, thick=0.9, deep=0.9)
    return s


def hall_top(tones):
    s = House()
    roof(s, (0, 0, 0), 44, HALL_TOP, 0, 13, cover=(0.5, 0.74), heads=(8, 8), wide=5.2, lap=5, rafters=False, tones=tones, thick=1.0, deep=1.8)
    for x in (-12, 0, 12):  # spines along the ridge
        horn(s, [(x, 51, 0), (x + 0.8, 54, 0), (x + 2.6, 57, 0), (x + 5.4, 59, 0)], 1.1)
    return s


def hall_porch():
    """Great door under a beast's skull: its tusks make the arch."""
    s, line = House(), [(10.6, 9), (8, 13), (0, 32)]
    logs(s, 14, 8, 1.6, 13, at=(0, 14), size=2.9)
    gable_wall(s, (0, 0, 17.6), 1, 13, line, shade(LOG, 0.8), 90)
    g = House()
    cladding(g, line, 6.4, 13.6, 0, shade(LOG, 1.1), 2.2, 6)
    s.add(g, (0, 0, 18.2))
    roof(s, (0, 0, 10), 21, line, 90, 14, heads=(6, 0), wide=4.4, lap=4.6, blow=False, rafters=False, deep=1.2)
    s.add(doorway("RF_DOOR", 6, 9, 1.1), (0, 1.6, 18.4))
    s.add(skull(1.0), (0, 20, 19.6))
    for e in (-1, 1):
        s.part("RF_BANNER", (e * 8.4, 13, 19), 0, 0.9)
        s.part("RF_LANTERN", (e * 5.6, 10.4, 20.4))
    return s


def skull(k=1.0):
    """Mammoth's skull facing +Z, tusks sweeping down and out."""
    s = Shape()
    s.hull([(x * q, y, z) for y, z, q in ((4, -1.4, 0.8), (4.4, 0.8, 0.9), (1, 2.2, 1.15), (-1.6, 1.9, 0.95), (-1.8, -1.2, 0.9), (1, -1.6, 1.1)) for x in (-2.6, -1, 1, 2.6)], BONE)
    s.hull([(x, y, z) for y, z, w in ((-1.0, 0.6, 1.8), (-1.2, 2.6, 1.7), (-4.6, 2.4, 1.0), (-4.6, 0.8, 1.0)) for x in (-w, w)], shade(BONE, 0.92))
    for e in (-1, 1):
        s.hull([(e * (1.5 + a), 0.9 + b, 2.0 + c) for a, b in ((-0.8, 0), (0.7, 0.5), (0.9, -0.5), (0, -0.9)) for c in (-0.6, 0.42)], DARK)
        horn(s, [(e * 1.9, -2, 1.4), (e * 3.2, -4.6, 2.8), (e * 5.8, -6.4, 4.4), (e * 8.2, -5.2, 5.6), (e * 9.0, -2.4, 5.8), (e * 8.4, 0.2, 5.4)], 1.0)
    r = Shape()
    return r.add(s, (0, 0, 0), 0, k)


def smithy():
    """Open forge under one sweeping roof on fat posts. Everything the smith uses is a part."""
    s, line = House(), [(21, 9.4), (15, 15), (0, 41)]
    stones(s, 40, 30, 0.2, 7, seed=9, size=6, rows=1)
    s.box((0, 0.1, 0), (38, 0.9, 28), shade(STONE, 0.8))
    for x in (-17, 0, 17):
        for z in (-12.4, 12.4):
            if x or z < 0:
                s.box((x, 7.6, z), (2.4, 15, 2.4), LOG, top=0.9).box((x, 1.4, z), (4, 2.6, 4), STONE, top=0.8)
                s.beam((x, 9.6, z), (x, 14.4, z * 0.62), 1.2, TRIM)
    for z in (-12.4, 12.4):
        timber(s, (-20, 15.2, z), (20, 15.2, z), 2, TRIM)
    for k in range(4):
        timber(s, (-17, 2 + 2.6 * k, -12.4), (17, 2 + 2.6 * k, -12.4), 2.6, shade(LOG, 0.8 + 0.07 * (k % 2)), seed=k)
    for e in (-1, 1):
        gable_wall(s, (e * 17.4, 0, 0), 1, 24, line, shade(LOG, 0.8))
        s.add(trim_gable(line, 11.6, 16, 7 + e, wide=3), (e * 18, 0, 0), e * 90)
    s.box((0, 3, -8), (9, 5, 6), shade(STONE, 0.9), top=0.94).box((0, 5.7, -8), (9.6, 0.7, 6.6), shade(STONE, 1.1)).box((0, 6.1, -8), (6.4, 0.5, 4), DARK)
    s.hull([(x * q, y, -8.6 + z * q) for y, q in ((10.4, 1), (12, 1.02), (17, 0.42)) for x in (-5.4, 5.4) for z in (-3.6, 3.6)], shade(STONE, 0.8))
    for e in (-1, 1):
        s.box((e * 4.6, 8, -10.6), (1.4, 5.4, 1.4), shade(STONE, 0.95))
    s.part("RF_EMBERS_GLOW", (0, 6.3, -8), 0, 1.1).part("RF_FLAMES_GLOW", (0, 6.3, -8), 30, 0.55).part("RF_FLAME_HEART_GLOW", (0, 6.3, -8), 0, 0.55)
    s.part("RF_ANVIL", (-1, 0.5, 0.6), 20).part("RF_BELLOWS", (8.6, 2.6, -8), 0).part("RF_TROUGH", (-8.6, 0.5, -6.4), 90).part("RF_HAMMER", (10, 0.5, 2), 0)
    s.part("RF_RACK", (-13, 0.5, -10.4)).part("RF_RACK", (13.4, 0.5, -10.4))
    for tag, x in (("RACK_A", -13), ("RACK_B", 13.4)):
        for name, a, y, z, size, item, yaw in rack_slots(tag, x, -10.4):
            s.show(name, (a, y + 0.5, z), size, item, yaw)
    counter(s, (-8, 0.5, 11), [("LONG", LONG, "RF_ITEM_BLADE"), ("SMALL", SMALL, "RF_ITEM_BOX")])
    keep(s, -8, 11, 0.5, -0.4, 6)
    s.part("RF_PEDESTAL", (9.6, 0.4, 11.6)).show("HERO", (9.6, 3.2, 11.6), HERO, "RF_ITEM_HERO")
    s.part("RF_SIGN", (-8, 20.6, 16.2), 0, 1.1).part("RF_ICON_TOOLS", (-8, 20.6, 16.6), 0, 1.1)
    s.beam((-8, 24, 13), (-8, 24, 16.6), 0.8, TRIM).beam((-10.6, 23, 16.2), (-10.6, 24.2, 16.2), 0.4, IRON).beam((-5.4, 23, 16.2), (-5.4, 24.2, 16.2), 0.4, IRON).beam((-11, 24.1, 16.2), (-5, 24.1, 16.2), 0.6, TRIM)
    return s.part("RF_LANTERN", (4, 14, 12.4)).part("RF_SMITHY_ROOF", (0, 0, 0))


def smithy_roof():
    s = steep(42, [(21, 9.4), (15, 15), (0, 41)], 0, 17, BARKS, 8, cover=(0.42, 0.66))
    stack(s, -0.4, -4.4, 28, 52, 6.4)
    for e in (-1, 1):
        horn(s, [(-0.4 + e * 3.6, 47, -4.4), (-0.4 + e * 6, 48, -4.4), (-0.4 + e * 7, 51, -4.4), (-0.4 + e * 5.6, 54.6, -4.4)], 0.9, IRON)
    return s


# ---------------------------------------------------------------- gates, towers and the things in the streets
def gate():
    """Two giant tusks over the road, a skull between them on chains, a spiked wall either side. Stands at the road's own height."""
    s = House()
    for e in (-1, 1):
        for k, (y, w) in enumerate(((-7, 13), (3.4, 11), (6.6, 8.6))):
            s.box((e * 28, y + 2 - (k == 0) * 1.0, 0), (w, 10 if k == 0 else 3.4, w * 0.9), shade(STONE, 0.8 + 0.1 * k), top=0.92, yaw=4 * k)
        horn(s, [(e * 28, 6, 0), (e * 32.6, 17, 0), (e * 32, 29, 0), (e * 26, 39.5, 0), (e * 16, 46, 0), (e * 5, 47.6, 0)], 4.0, sides=9)
        for y, x, r in ((9.4, 29.8, 4.1), (13, 31.4, 3.9), (30, 31.6, 2.9), (32.4, 30.8, 2.8)):  # iron bands
            s.cylinder((e * x, y, 0), r + 0.35, 1.3, IRON, 9, roll=-14 * e if y < 20 else 24 * e)
        for k in range(5):
            x, h = 36 + k * 3.1, 15 - 1.6 * k
            s.beam((e * x, -8, 0), (e * x, h, 0), 2.7, shade(LOG, 0.9 + 0.1 * (k % 2)), 7)
            s.cylinder((e * x, h - 0.1, 0), 1.45, 3.6, CUT, 7, 0)
        s.box((e * 42, 6.4, 1.7), (15.4, 1.3, 1), TRIM, roll=-7 * e)
        for k in range(3):
            s.beam((e * (37 + 4.6 * k), 0, 3), (e * (37 + 4.6 * k), 5.6 - k * 0.5, 9), 1.0, shade(LOG, 1.2), 5)
        s.part("RF_BANNER", (e * 28.6, 26, 3.4), 0, 1.5).part("RF_LANTERN", (e * 21, 41, 0), 0, 1.7)
        pipe(s, [(e * 9, 47, 0), (e * 6, 43.4, 0), (e * 3.4, 42, 0)], [0.3] * 3, IRON, 5)
        s.beam((e * 21, 43.4, 0), (e * 21, 40.8, 0), 0.4, IRON)
    s.add(skull(1.7), (0, 38.6, 0.6))
    return s


def watch():
    """Watchtower: splayed legs, a stair that winds up outside them in four flights, a fire and a great horn on top."""
    s = House()

    def leg(y):
        return 9.4 - 0.085 * y
    for a in (-1, 1):
        for b in (-1, 1):
            s.beam((a * leg(-7), -7, b * leg(-7)), (a * leg(46), 46, b * leg(46)), 1.9, LOG, 6)
            s.box((a * leg(0), 0.4, b * leg(0)), (3.8, 3, 3.8), shade(STONE, 0.9), top=0.84)
    for n, y in enumerate((11, 22, 33)):  # landings: 11 studs apart, one side each
        w = leg(y) + 1
        for q in (-1, 1):
            s.box((0, y, q * leg(y)), (2 * w, 1.1, 1.1), TRIM).box((q * leg(y), y, 0), (1.1, 1.1, 2 * w), TRIM)
    for n in range(4):  # flights
        w, y0, r = 10.6 - 0.9 * n, n * 11, Shape()
        for k in range(8):
            r.box((-w + 3 + k * (2 * w - 4) / 8, y0 + 0.9 + k * 1.375, w + 1.2), (2.5, 0.55, 4), shade(TRIM, 1.06 + 0.08 * (k % 2)))
        r.box((w - 0.2, y0 + 11, w + 0.4), (5.4, 0.9, 6), shade(TRIM, 1.1))
        for z in (w - 0.6, w + 3):
            r.hull([(x, y, z + e) for e in (-0.2, 0.2) for x, y in ((-w + 1.4, y0 - 1.6), (-w + 1.4, y0 + 0.4), (w - 1, y0 + 11), (w - 1, y0 + 9.4))], TRIM)
        r.beam((w + 1.8, y0 + 3, w + 2.8), (w + 1.8, y0 + 15, w + 2.8), 0.8, LOG).beam((-w + 2, y0 + 5, w + 3), (w + 1.8, y0 + 14.6, w + 3), 0.6, shade(TRIM, 1.2))
        s.add(r, (0, 0, 0), n * 90)
    s.box((0, 44.6, 0), (17, 1.6, 17), shade(TRIM, 0.85))
    for a in range(4):
        r = Shape()
        for k in range(5):
            if a or k:  # a gap where the stair arrives
                r.box((-7 + 3.5 * k, 47.6, 8), (3.2, 4.8 + (k % 2), 0.9), shade(LOG, 1.05 + 0.1 * (k % 2)))
        r.box((7.6, 51, 7.6), (1.4, 12, 1.4), TRIM)
        horn(r, [(7.6, 45, 8), (10, 45.4, 10), (11.6, 48, 11.6), (11.4, 51, 11.4)], 0.8)
        s.add(r, (0, 0, 0), a * 90)
    roof(s, (0, 0, 0), 19, [(11.4, 55), (7, 59.6), (0, 74)], 0, 5, heads=(5, 5), wide=4.4, lap=4.6, rafters=False, tones=BARKS, deep=1.0, cover=(0.5, 0.7))
    s.part("RF_BRAZIER", (0, 45.4, 0), 0, 0.8).part("RF_WARHORN", (0, 49.6, 8.4)).part("RF_BANNER", (0, 43.4, -9.4), 180, 1.3).part("RF_BANNER", (9.4, 43.4, 0), 90, 1.3)
    return s


def beast(s, y, k, tone, kind):
    """One head of a totem, facing +Z."""
    s.box((0, y + 2.6 * k, 0), (4.6 * k, 5.2 * k, 4.4 * k), tone, top=0.9)
    s.hull([(x * k, y + b * k, c * k) for x in (-1, 1) for b, c in ((0.8, 2), (2.9, 2), (1.0, 4.6 if kind else 3.4), (2.0, 4.2 if kind else 3.2))], shade(tone, 1.15))
    for e in (-1, 1):
        s.box((e * 1.4 * k, y + 3.6 * k, 2.2 * k), (0.9 * k, 0.6 * k, 0.5 * k), OCHRE, roll=-18 * e)
        if kind:
            s.hull([(e * (1.6 + a) * k, y + b * k, c * k) for a, b, c in ((-0.6, 4.9, 0.8), (0.7, 4.9, 0.8), (-0.6, 4.9, -0.6), (0.7, 4.9, -0.6), (0.5, 7.2, 0))], shade(tone, 0.85))
        s.hull([(e * 0.7 * k + a * k, y + b * k, c * k) for a, b, c in ((-0.25, 0.9, 3.4), (0.25, 0.9, 3.4), (0, 0.9, 3.0), (0, -0.4, 3.4))], BONE)
    return s


def totem():
    s = House()
    s.box((0, -1.6, 0), (9, 5, 9), shade(STONE, 0.8), top=0.86).box((0, 1.6, 0), (6.6, 1.6, 6.6), STONE, top=0.9)
    for k, (y, q, tone, kind) in enumerate(((2.2, 1.2, shade(LOG, 1.1), 1), (9, 1.05, RED, 0), (15, 0.98, shade(TRIM, 0.95), 1), (20.8, 0.86, 0x3F6F92, 1))):
        beast(s, y, q, tone, kind)
    for e in (-1, 1):
        horn(s, [(e * 1.4, 25.4, 0), (e * 5, 27, 0), (e * 7.4, 30.4, 0), (e * 7.2, 35, 0), (e * 5.4, 38.4, 0)], 0.95)
        horn(s, [(e * 6, 28.4, 0), (e * 9.4, 29.4, 0), (e * 11, 32, 0)], 0.6)
        horn(s, [(e * 2.6, 12, 0), (e * 5.6, 12.6, 0), (e * 7.4, 15.4, 0)], 0.8)
        s.part("RF_LANTERN", (e * 5.6, 12.1, 0.4))
    return s


def street(kit):
    """Small things, each used many times."""
    s = House()  # brazier: iron claws round a bowl
    lathe(s, (0, 3.4, 0), [(0.9, 0), (2.2, 0.9), (2.7, 1.9), (2.4, 2.0), (1.9, 1.3)], lambda i, k: shade(IRON, 1.0 + 0.14 * (k % 2)), 9)
    for k in range(3):
        a = 2.094 * k
        horn(s, [(math.sin(a) * 2.6, -1.2, math.cos(a) * 2.6), (math.sin(a) * 1.5, 2.4, math.cos(a) * 1.5), (math.sin(a) * 2.7, 4.6, math.cos(a) * 2.7), (math.sin(a) * 3.3, 7, math.cos(a) * 3.3)], 0.42, IRON, 5)
    s.part("RF_EMBERS_GLOW", (0, 4.8, 0), 0, 0.75).part("RF_FLAMES_GLOW", (0, 4.9, 0), 0, 0.62).part("RF_FLAME_HEART_GLOW", (0, 4.9, 0), 0, 0.62)
    house(kit, "RF_BRAZIER", s)
    s = Shape()
    pipe(s, [(-3.4, -0.4, 0), (-2, -0.9, 0.3), (0, -0.7, 0.7), (2, 0.4, 1.3), (3.4, 2, 1.8)], [0.28, 0.4, 0.62, 0.95, 1.5], lambda i, k: shade(BONE, 0.82 + 0.08 * i), 9)
    kit.mesh("RF_WARHORN", s.box((0, -0.7, 0.7), (0.6, 1.7, 1.7), IRON), solid=False)
    s = Shape().beam((0, -2, 0), (0, 0.6, 0), 0.3, IRON).box((0, 0.6, 0), (6, 0.35, 0.35), IRON).hull([(x, 0.6 + y, z) for x, y in ((3, 0.9), (3, -0.9), (4.8, 0)) for z in (-0.12, 0.12)], RED)
    kit.mesh("RF_VANE", s.hull([(x, 0.6 + y, z) for x, y in ((-3.4, 1.1), (-3.4, -1.1), (-1.6, 0)) for z in (-0.12, 0.12)], RED), solid=False, anim="Spin")

    s, rng = Shape(), np.random.default_rng(12)  # low dry-stone wall, 12 long
    for row, (y, n) in enumerate(((-1.6, 3), (0.6, 4), (2.2, 3))):
        for k in range(n):
            w = 12 / n
            s.box((-6 + w * (k + 0.5) + rng.uniform(-0.2, 0.2), y + (0 if row else -0.6), rng.uniform(-0.12, 0.12)), (w - 0.1, 3.4 if row == 0 else 1.7, 2.3 - 0.35 * row), shade(STONE, rng.uniform(0.8, 1.08)), top=0.92, yaw=rng.uniform(-3, 3))
    s.hull([(x * q, 2.95 + y, z * q) for y, q in ((0, 0.96), (0.35, 1), (0.8, 0.7)) for x in (-5.8, 5.4) for z in (-0.9, 0.95)], SNOW_LOW)
    kit.mesh("RF_WALL", s)
    s = Shape()  # barricade of sharpened stakes, 11 long
    timber(s, (-5.5, 2.2, 0), (5.5, 2.2, 0), 1.0, TRIM, sides=6)
    for k in range(6):
        x, e = -4.6 + 1.85 * k, 1 if k % 2 else -1
        a, b = np.array((x, -1.4, -2.4 * e)), np.array((x + 0.2, 5.4, 2.6 * e))
        s.beam(a, b, 0.8, shade(LOG, 1 + 0.1 * (k % 3)), 6)
        horn(s, [b - (b - a) * 0.02, b + (b - a) * 0.1, b + (b - a) * 0.22], 0.44, CUT, 6)
    kit.mesh("RF_SPIKES", s)
    s = House()  # signpost: blank arms
    s.box((0, 5, 0), (1.2, 13, 1.2), LOG, top=0.85).box((0, -0.2, 0), (2.8, 1.8, 2.8), STONE, top=0.8)
    for y, a in ((9.6, 20), (7.6, 200), (5.8, 110)):
        s.hull([turn((x, y + q, z), a) for z in (-0.25, 0.25) for x, q in ((-1.2, 0.75), (-1.2, -0.75), (4.4, 0.75), (4.4, -0.75), (5.6, 0))], shade(TRIM, 1.2 - 0.05 * (y > 7)))
    horn(s, [(0, 11.2, 0), (0.3, 12.6, 0), (1.2, 14, 0)], 0.6)
    s.part("RF_LANTERN", (-1.5, 9.6, 0.6), 0, 0.8).beam((0, 9.6, 0.6), (-1.7, 9.6, 0.6), 0.3, IRON)
    house(kit, "RF_SIGNPOST", s)
    s = House()  # washing: two forked poles, the cloths on their own line
    for x in (-7, 7):
        pipe(s, [(x, -2, 0), (x, 8, 0), (x + 0.8, 9.6, 0)], [0.42, 0.36, 0.2], LOG, 6)
        pipe(s, [(x, 7.4, 0), (x - 0.9, 9.4, 0)], [0.3, 0.18], LOG, 5)
    w = Shape()
    pipe(w, [(x, -0.9 * (1 - (x / 7) ** 2), 0) for x in np.linspace(-7, 7, 7)], [0.09] * 7, HEMP, 4)
    for k, (x, a, h, c) in enumerate(((-4.6, 2.6, 3.4, RED), (-1.6, 2.2, 4.2, 0xA99A80), (1.4, 2.8, 3.0, 0x3F6F92), (4.6, 2.2, 3.8, FUR))):
        y = -0.9 * (1 - (x / 7) ** 2)
        loft(w, [[(x + e * a / 2, y - h * t, z + 0.3 * math.sin(t * 3 + k)) for e, z in ((-1, -0.07), (1, -0.07), (1, 0.07), (-1, 0.07))] for t in (0, 0.5, 1)], lambda i, j, c=c: shade(c, 1 - 0.08 * i))
    kit.mesh("RF_WASHING_LINE", w, solid=False, anim="Sway")
    house(kit, "RF_WASHING", s.part("RF_WASHING_LINE", (0, 8, 0)))
    trunk, leaves = Shape(), Shape()  # street fir, its boughs apart from the trunk
    pipe(trunk, [(0, -3, 0), (0, 1, 0), (0.1, 10, 0), (0, 20, 0)], [1.3, 1.0, 0.75, 0.3], 0x5A4A46, 7)
    cover_frostveil.fir(leaves, (0, 0), 27, 6.6, 5, 6, 5, 0.16)
    kit.mesh("RF_FIR_LEAVES", leaves, solid=False, anim="Foliage")
    kit.mesh("RF_FIR", trunk)
    kit.fit("RF_FIR", "RF_FIR_LEAVES")

    s = House()  # sledge cart with room for a load
    for x in (-3, 3):
        pipe(s, [(x, 0.5, -6), (x, 0.45, 4.6), (x, 1.6, 6.8), (x, 3.6, 7.2)], [0.42, 0.42, 0.36, 0.2], TRIM, 6)
        for z in (-4, 1, 4):
            s.box((x, 1.7, z), (0.7, 2.2, 0.8), LOG)
        s.box((x * 1.15, 4, -0.6), (0.6, 1.8, 11), shade(TRIM, 1.1))
    s.box((0, 2.9, -0.6), (7.2, 0.6, 11.4), shade(TRIM, 0.9)).box((0, 4, -6), (7, 1.8, 0.6), shade(TRIM, 1.15))
    for k, (x, z, item) in enumerate(((-1.7, -3.6, "RF_ITEM_ROLL"), (1.7, -3.6, "RF_ITEM_BOX"), (-1.7, 0, "RF_ITEM_BOX"), (1.7, 0, "RF_ITEM_ROLL"))):
        s.show(f"LOAD_{k}", (x, 3.2, z), WIDE, item)
    house(kit, "RF_CART", s)

    s = House()  # training dummy on a post: the body swings
    s.box((0, 0.2, 0), (3.4, 1.4, 3.4), shade(TRIM, 0.8), top=0.85).beam((0, 0, 0), (0, 3.6, 0), 0.9, LOG, 6)
    b = Shape().beam((0, -0.2, 0), (0, 5.4, 0), 0.7, LOG, 6)
    lathe(b, (0, 1.2, 0), [(0.7, 0), (1.35, 0.7), (1.5, 2.2), (0.6, 3.1)], lambda i, k: shade(HEMP, 0.9 + 0.1 * (k % 2)), 8)
    lathe(b, (0, 4.4, 0), [(0.4, 0), (0.85, 0.5), (0.8, 1.2), (0.2, 1.6)], shade(HEMP, 1.08), 8).beam((-3.2, 3.4, 0), (3.2, 3.4, 0), 0.6, LOG, 6)
    for e in (-1, 1):
        horn(b, [(e * 0.6, 5.4, 0), (e * 1.7, 5.8, 0), (e * 1.9, 7, 0)], 0.32, sides=5)
    b.box((0, 2.5, 1.35), (1.5, 1.5, 0.3), RED, roll=45)
    kit.mesh("RF_DUMMY_BODY", b, anim="Sway")
    house(kit, "RF_DUMMY", s.part("RF_DUMMY_BODY", (0, 3.4, 0)))
    s = House()
    for x in (-2.4, 2.4):
        s.beam((x, -1.2, -1.6), (x * 0.5, 8.4, 0.2), 0.7, LOG, 6)
    s.beam((0, -1, -4.2), (0, 7.6, 0), 0.6, LOG, 6)
    t = Shape()
    for k, (r, c) in enumerate(((3.2, HEMP), (2.3, RED), (1.4, 0xB3A78C), (0.6, RED))):
        t.cylinder((0, 0, 0.1 + 0.12 * k), r, 0.5, c, 12, pitch=90)
    kit.mesh("RF_TARGET_FACE", t)
    house(kit, "RF_TARGET", s.part("RF_TARGET_FACE", (0, 5.4, 0.4)))
    s = House()  # notice board
    for x in (-4.4, 4.4):
        s.box((x, 4, 0), (1.1, 11, 1.1), LOG, top=0.9)
        horn(s, [(x, 9.2, 0), (x * 1.2, 10.4, 0), (x * 1.24, 12, 0)], 0.5, sides=5)
    frame_board(s, (0, 5.4, 0), 8, 5)
    s.hull([(x, y, z) for x in (-5.6, 5.6) for y, z in ((8.6, 1.8), (9.2, 1.8), (10.6, 0), (8.8, -1.8), (8.4, -1.6))], SLATE[0])
    for k in range(6):
        s.show(f"PAPER_{k}", (-2.6 + 2.6 * (k % 3), 5.6 - 2.3 * (k // 3), 0.25), (1.4, 1.8, 0.2), "RF_ITEM_PAPER" if k not in (2, 3) else None, 0, "paper")
    house(kit, "RF_NOTICE", s)
    for name, h in (("RF_RUNESTONE", 13), ("RF_GRAVE", 5.4)):
        s = Shape().hull([(x * w, y * h, z * d) for y, w, d in ((-0.3, 1.1, 1), (0.2, 1.1, 1), (0.8, 0.8, 0.7), (1.0, 0.25, 0.4)) for x in (-h * 0.24, h * 0.24) for z in (-h * 0.1, h * 0.1)], shade(STONE, 0.82))
        s.rock((h * 0.2, 0.2, h * 0.1), (h * 0.3, h * 0.2, h * 0.26), shade(STONE, 0.95), 3).rock((0, 0.1, h * 0.12), (h * 0.7, h * 0.12, h * 0.3), SNOW_LOW, 8)
        g = Shape()
        for k, (x, y, a) in enumerate(((-0.4, 0.66, 24), (0.35, 0.62, -20), (0, 0.46, 90), (-0.4, 0.32, -28), (0.4, 0.3, 14))):
            g.box((x * h * 0.2, y * h, h * 0.1 * (1 - 0.3 * y) + 0.02), (0.05 * h, 0.17 * h, 0.12), 0x5FB4DE, roll=a)
        if h > 9:
            kit.mesh("RF_RUNES_GLOW", g, solid=False, anim="Pulse", effect="Motes")
        kit.mesh(name, s, seat="free")
    kit.fit("RF_RUNESTONE", "RF_RUNES_GLOW")
    s = House()  # shrine: a block of old ice held in four horns, a place to lay gifts
    for y, w in ((-1, 13), (0.8, 10.4)):
        s.box((0, y, 0), (w, 2.4 if y < 0 else 1.4, w), shade(STONE, 0.8 + 0.1 * (y > 0)), top=0.94)
    for a in range(4):
        t = math.radians(45 + 90 * a)
        horn(s, [(math.sin(t) * 5, 1, math.cos(t) * 5), (math.sin(t) * 6.8, 6, math.cos(t) * 6.8), (math.sin(t) * 5.6, 12, math.cos(t) * 5.6), (math.sin(t) * 2.2, 15.6, math.cos(t) * 2.2)], 1.0)
    c = Shape()
    for k, (x, z, h, r) in enumerate(((0, 0, 11, 1.7), (1.7, 0.8, 6, 1.0), (-1.4, 1.1, 5, 0.9), (0.2, -1.8, 7, 1.0))):
        crystal(c, (x * 0.5, 0, z * 0.5), (x * 1.5, h, z * 1.5), r, 0x4E9CD0)
    kit.mesh("RF_SHRINE_ICE", c, anim="Pulse", effect="Glow", emit=(0, 5, 0))
    s.show("GIFT", (0, 1.5, 4.2), SMALL, "RF_ITEM_ROUND")
    house(kit, "RF_SHRINE", s.part("RF_SHRINE_ICE", (0, 1.5, 0)))
    s, n = Shape(), 10  # broad stair, 20 wide: falls 15 over 21 studs along +Z from its origin at the top
    for k in range(n):
        for j in range(3):
            s.box((-6.7 + 6.7 * j + 0.3 * ((k + j) % 2), -0.75 - 1.5 * k - 3, 1.2 + 2.1 * k), (6.6, 7.6, 2.5), shade(STONE, 0.88 + 0.07 * ((k * 2 + j) % 4)), top=0.985)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x in (10.2, 12.4) for y, z in ((1.2, -1.6), (1.2, 1), (-13.6, 22.4), (-24, 22.4), (-24, -1.6))], shade(STONE, 0.74))
        for y, z in ((1.6, -0.6), (-6.4, 11), (-13.4, 22)):
            s.box((e * 11.3, y, z), (3.4, 4.4, 3.4), shade(STONE, 1.0), top=0.86)
    kit.mesh("RF_STAIR", s, seat="free")
    s = Shape()  # short flight beside a street: 4 up over 7
    for k in range(4):
        s.box((0, 0.4 + k - 2.4, -1 - 1.8 * k), (7 - 0.2 * (k % 2), 5, 2.2), shade(STONE, 0.9 + 0.08 * (k % 3)), top=0.97)
    kit.mesh("RF_FLIGHT", s, seat="free")
    s = House()  # kennel for the sled dogs, a dogs' bowl outside
    logs(s, 7, 6, -0.4, 4, size=2.2)
    roof(s, (0, 0, 0), 9, [(5.4, 3), (0, 9)], 90, 3, heads=(2.6, 0), wide=4, lap=5, rafters=False, beams=False, blow=False, deep=0.8, tones=BARKS)
    for z in (-2.7, 2.7):
        gable_wall(s, (0, 0, z), 0.8, 6.6, [(5.4, 3), (0, 9)], shade(LOG, 0.85), 90)
    s.hull([(x, y, 3.55 + z) for z in (0, 0.2) for x, y in ((-1.4, 0), (1.4, 0), (1.4, 2.4), (0, 3.6), (-1.4, 2.4))], DARK)
    lathe(s, (3.6, 0, 5), [(0.8, -0.3), (1.0, 0.5), (0.8, 0.5), (0.6, 0.2)], IRON, 8)
    house(kit, "RF_KENNEL", s)
    s = House().part("RF_RACK", (0, 0, 0))  # the same rack standing in a yard, on a stone sill
    for name, x, y, z, size, item, yaw in rack_slots("ARM", 0, 0):
        s.show(name, (x, y, z), size, item, yaw)
    house(kit, "RF_ARMS", s.box((0, -0.6, -0.2), (7.4, 1.8, 2.2), shade(STONE, 0.85), top=0.95))
    # Forge gear.
    s = Shape().cylinder((0, -0.2, 0), 1.7, 2, LOG, 8, 1.5).box((0, 2.3, 0), (1.8, 1.0, 1.5), IRON, top=0.8).box((0, 3.3, 0), (3.6, 1.1, 1.6), shade(IRON, 1.25))
    kit.mesh("RF_ANVIL", s.hull([(1.7, 3.7, -0.7), (1.7, 3.7, 0.7), (1.7, 2.9, 0), (3.6, 3.65, 0)], shade(IRON, 1.15)))
    s = Shape()
    for x in (0, 1.2, 2.4):
        s.box((x, 0.6 + 0.2 * x, 0), (0.7, 2.6 + 0.6 * x, 3 + 0.5 * x), shade(0x6B4038, 1 + 0.1 * (x == 1.2)))
    s.box((3.4, 1.2, 0), (0.6, 4.6, 4.6), TRIM).box((-0.7, 0.5, 0), (0.5, 2.2, 2.6), TRIM).beam((-0.8, 0.5, 0), (-4.2, 1.6, 0), 0.7, IRON).box((1.4, -1.6, 0), (6, 0.8, 3), LOG)
    kit.mesh("RF_BELLOWS", s, anim="Pulse")
    s = House().box((0, 1, 0), (6, 2, 2.8), shade(LOG, 1.1), top=1.06)
    kit.mesh("RF_TROUGH_WATER", Shape().box((0, 0, 0), (5.4, 0.2, 2.2), 0x4F86A8), solid=False, effect="Steam")
    house(kit, "RF_TROUGH", s.part("RF_TROUGH_WATER", (0, 2.05, 0)))
    s = House()  # trip hammer; the beam rocks on its axle
    for z in (-1.6, 1.6):
        s.box((0, 2.8, z), (1.4, 6, 1), LOG, top=0.85)
    s.box((-5, 0.8, 0), (3, 2, 3), STONE, top=0.9)
    h = Shape().beam((-5.6, 0, 0), (4.4, 0, 0), 1.0, TRIM, 6).box((-5, -1.2, 0), (2, 3, 2), IRON)
    kit.mesh("RF_HAMMER_BEAM", h, anim="Sway")
    house(kit, "RF_HAMMER", s.part("RF_HAMMER_BEAM", (0, 5, 0)))
    s = House()  # ice counter beside the Icehouse door
    for x in (-4, 0, 4):
        block(s, (x, 1.7, 0), (3.9, 3.6, 2.8), ICE[1 + (x == 0)], 2 * x)
    s.box((0, 3.65, 0), (12.8, 0.4, 3.4), shade(TRIM, 1.1))
    for k, (x, size, item) in enumerate(((-4.6, SMALL, "RF_ITEM_ROUND"), (-2.2, TALL, "RF_ITEM_BOTTLE"), (1.2, LONG, "RF_ITEM_FISH"))):
        s.show(f"COUNTER_{k}", (x, 3.85, 0), size, item)
    keep(s, 0, 0, 0, 0)
    house(kit, "RF_ICE_COUNTER", s.part("RF_SCALES", (5, 3.85, 0), 0, 0.85))


def booth(kind, awning, items):
    """Market stand: fat crooked posts, a back board, counter, awning and sign all apart."""
    s = House()
    for x in (-8.2, 8.2):
        for z, h in ((-3.4, 13.4), (4.4, 9)):
            s.beam((x, -2.4, z), (x * 1.03, h, z * 1.05), 1.1, LOG, 6)
        s.beam((x, 9.4, 4.6), (x, 13.6, -4), 0.8, TRIM)
        horn(s, [(x * 1.03, 13, -3.5), (x * 1.14, 14.4, -3.5), (x * 1.16, 16.4, -3.5)], 0.6)
    timber(s, (-9.4, 13, -3.6), (9.4, 13, -3.6), 1.0, TRIM, sides=6)
    for k in range(5):
        s.box((-6.4 + 3.2 * k, 4.4, -3.8), (3.0, 9.6 - 0.5 * (k % 2), 0.5), shade(LOG, 1.0 + 0.1 * (k % 3)))
    s.part(awning, (0, 13.4, -3.4)).part("RF_SHELF", (-3.6, 0, -2.4), 0, 0.92)
    for name, x, y, z, size, item, yaw in shelf_slots("SHELF", -3.6, -2.3, *items[0], rows=(0.74, 4.05)):
        s.show(name, (x, y, z), size, item, yaw)
    counter(s, (0, 0, 3.4), items[1])
    keep(s, 1.5, 3.4)
    return s.part("RF_SIGN", (4.4, 10.2, -3.2), 0, 0.72).part(f"RF_ICON_{kind}", (4.4, 10.2, -2.9), 0, 0.72).part("RF_LANTERN", (-7.4, 9, 3.6), 0, 0.8)


def quarter(kit):
    """The buildings of the new streets. What differs between two of a kind is the piece the others hang on."""
    goods(kit)
    fittings(kit)
    for kind, awning, items in (("FISH", "RF_AWNING_BLUE", ((LONG, "RF_ITEM_FISH", 1), [("LONG", LONG, "RF_ITEM_FISH")] * 2)), ("FOOD", "RF_AWNING", ((SMALL, "RF_ITEM_ROUND", 4), [("SMALL", SMALL, "RF_ITEM_ROUND")] * 3 + [("TALL", TALL, "RF_ITEM_BOTTLE")])),
                                ("FURS", "RF_AWNING", ((WIDE, "RF_ITEM_ROLL", 2), [("WIDE", WIDE, "RF_ITEM_ROLL")] * 2))):
        house(kit, f"RF_STALL_{kind}", booth(kind, awning, items), "free")
    street(kit)
    for name, s in (("RF_HUT_WALLS", hut_walls()), ("RF_HUT_ROOF", steep(24, HUT, 90, 21, SLATE)), ("RF_HUT_ROOF_BARK", steep(24, HUT, 90, 24, BARKS)), ("RF_TOWER_WALLS", tower_walls()), ("RF_TOWER_SPIRE", spire(SLATE)),
                    ("RF_TOWER_SPIRE_BARK", spire(BARKS, -3.4)), ("RF_LODGE_WALLS", lodge()), ("RF_LODGE_ROOF", steep(32, LODGE, 0, 31, SLATE, 6)), ("RF_LODGE_ROOF_BARK", steep(32, LODGE, 0, 33, BARKS, 6)), ("RF_SHOP_WALLS", shop_walls()),
                    ("RF_SHOP_ROOF", steep(27, SHOP, 90, 41, SLATE, 7)), ("RF_SHOP_ROOF_BARK", steep(27, SHOP, 90, 43, BARKS, 7)), ("RF_HALL_WALLS", hall_walls()), ("RF_HALL_EAVES", hall_roof(SLATE)), ("RF_HALL_ROOF", hall_top(SLATE)),
                    ("RF_HALL_EAVES_BARK", hall_roof(BARKS)), ("RF_HALL_ROOF_BARK", hall_top(BARKS)), ("RF_HALL_PORCH", hall_porch()), ("RF_SMITHY_ROOF", smithy_roof())):
        house(kit, name, s)
    # Chimney and lean-to are shared: a variant has one, the other or both.
    s = House()
    house(kit, "RF_CHIMNEY", stack(s, 0, 0, 0, 20, 3.8))
    s = House()
    for x in (-4, 4):
        s.box((x, 3, 4.4), (1.1, 8, 1.1), LOG).beam((x, 7, 4.6), (x, 10.4, -0.4), 0.8, TRIM)
    facet(s, (-5.6, 6.8, 6.4), (5.6, 6.8, 6.4), (-5.6, 11, -0.6), (5.6, 11, -0.6), 2, 3.8, BARKS, 5)
    s.hull([(x, y, z) for x in (-5.6, 5.6) for y, z in ((6.3, 6.4), (6.8, 6.4), (11, -0.6), (10.4, -0.6))], shade(BARKS[1], 0.7))
    for j in range(3):
        for k in range(4 - j):
            timber(s, (-3 + k * 1.9 + j * 0.95, 0.8 + j * 1.6, 0.2), (-3 + k * 1.9 + j * 0.95, 0.8 + j * 1.6, 3.6), 1.8, shade(TRIM, 0.8 + 0.1 * ((j + k) % 3)), sides=7, seed=k + j)
    house(kit, "RF_LEANTO", s)
    for name, seed, roof_, more in (("RF_HUT_A", 1, "RF_HUT_ROOF", (("RF_CHIMNEY", (5, 14, -4), 0, 0.95), ("RF_LEANTO", (9, 0, -2), 90, 0.9))), ("RF_HUT_B", 2, "RF_HUT_ROOF_BARK", (("RF_CHIMNEY", (-5, 14, -3), 0, 0.95), ("RF_FISH_STRING", (6.4, 9.2, 10.6), 0, 1.0))),
                                    ("RF_HUT_C", 3, "RF_HUT_ROOF", (("RF_LEANTO", (-9, 0, 0), -90, 0.9), ("RF_BANNER", (5.6, 10.4, 10.4), 0, 0.7), ("RF_CHIMNEY", (4, 15, 2), 0, 0.95)))):
        s = footing(18, 20, seed, (-2.4 if seed == 2 else 0, 9.2), tusks=seed != 2)
        for p in ("RF_HUT_WALLS", roof_):
            s.part(p, (0, 0, 0))
        for p in more:
            s.part(*p)
        house(kit, name, s, "plot")
    for name, seed, roof_ in (("RF_TOWER_A", 4, "RF_TOWER_SPIRE"), ("RF_TOWER_B", 5, "RF_TOWER_SPIRE_BARK")):
        s = footing(16, 16, seed, (0, 7.2)).part("RF_TOWER_WALLS", (0, 0, 0)).part(roof_, (0, 0, 0))
        s.part("RF_LEANTO", (-8 if seed == 4 else 8, 0, 0), -90 if seed == 4 else 90, 0.9).part("RF_BANNER", (0, 23, 9.6), 0, 1.0)
        house(kit, name, s, "plot")
    for name, seed in (("RF_TURF_A", 6), ("RF_TURF_B", 7)):
        s = turf().add(doorway("RF_DOOR", tone=TRIM, seed=seed), (0, 0.8, 11))
        for x in (-6.8, 6.8) if seed == 6 else (2.8, 7.6, 11):
            s.part("RF_FISH_STRING" if seed == 7 else "RF_ICICLES", (x, 8.2, 14.4 if seed == 6 else 13.4), 0, 0.7 if seed == 6 else 1.0)
        house(kit, name, s, "plot")
    for name, seed, roof_, chimney in (("RF_LODGE_A", 8, "RF_LODGE_ROOF", -7), ("RF_LODGE_B", 9, "RF_LODGE_ROOF_BARK", 7), ("RF_LODGE_C", 10, "RF_LODGE_ROOF", 4)):
        s = footing(28, 18, seed, (0, 7.8), tusks=seed == 9).part("RF_LODGE_WALLS", (0, 0, 0)).part(roof_, (0, 0, 0)).part("RF_CHIMNEY", (chimney, 26, -5))
        if seed != 9:
            s.part("RF_BANNER", (-9.5, 21, 12.9), 0, 0.8).part("RF_BANNER", (9.5, 21, 12.9), 0, 0.8)
        house(kit, name, s, "plot")
    for kind, awning, roof_ in (("BLADES", "RF_AWNING", "RF_SHOP_ROOF"), ("ARMOUR", "RF_AWNING", "RF_SHOP_ROOF_BARK"), ("POTIONS", "RF_AWNING_BLUE", "RF_SHOP_ROOF_BARK"), ("FURS", "RF_AWNING", "RF_SHOP_ROOF"), ("CURIOS", "RF_AWNING_BLUE", "RF_SHOP_ROOF")):
        house(kit, f"RF_SHOP_{kind}", shop(kind, awning, roof_), "plot")
    for name, tag in (("RF_HALL_A", ""), ("RF_HALL_B", "_BARK")):
        s = House()
        stones(s, 45, 27, 2.4, 6, seed=11 + len(tag), size=6, rows=1)
        stones(s, 16, 8, 1.6, 6, at=(0, 15), seed=13, size=5, rows=1)
        for p in ("RF_HALL_WALLS", "RF_HALL_EAVES" + tag, "RF_HALL_ROOF" + tag, "RF_HALL_PORCH"):
            s.part(p, (0, 0, 0))
        house(kit, name, s.part("RF_CHIMNEY", (-10 if tag else 10, 34, -5), 0, 1.15), "plot")
    house(kit, "RF_SMITHY", smithy(), "plot")
    for name, s in (("RF_GATE", gate()), ("RF_WATCH", watch()), ("RF_TOTEM", totem())):
        house(kit, name, s, "free")


def meshes(kit):
    moving(kit)
    furniture(kit)
    quarter(kit)
    for name, shape in (("RF_AFRAME", aframe), ("RF_LONGHOUSE_PORCH", longhouse_porch), ("RF_LONGHOUSE", longhouse), ("RF_STOREHOUSE", storehouse), ("RF_ICEHOUSE", icehouse), ("RF_BEACON_MID", beacon_mid), ("RF_BEACON_TOP", beacon_top)):
        house(kit, name, shape(), None if name.startswith(("RF_BEACON_", "RF_LONGHOUSE_")) else "plot")
    house(kit, "RF_ICE_YARD", ice_yard(), "free")
    base = beacon()
    base.part("RF_BEACON_MID", (0, 0, 0)).part("RF_BEACON_TOP", (0, 0, 0))
    house(kit, "RF_BEACON", base, "plot")
    print("TRIANGLES", {k: m["triangles"] for k, m in kit.meshes.items()}, flush=True)


# Half width and half depth of the walls, how far the drifts lie out from them, and half the width kept clear for the door.
WALLS = {"RF_LONGHOUSE": (23, 11, 1.5, 9), "RF_AFRAME": (12.4, 12, 0.4, 7), "RF_ICEHOUSE": (24.4, 24.4, 0, 11), "RF_BEACON": (23.4, 23.4, 0, 9), "RF_STOREHOUSE": (7.6, 7.6, 0, 5),
         "RF_HUT": (9, 10, 0.4, 6), "RF_TOWER": (8, 8, 0.4, 6), "RF_TURF": (15.6, 16, 0.4, 6), "RF_LODGE": (14, 10, 0.4, 7), "RF_SHOP": (15.6, 11.4, 0.4, 16), "RF_HALL": (22.6, 13.6, 0.4, 12), "RF_SMITHY": (20, 15, 0.4, 20)}


class Rimeford(Town):
    def build(self, mesh, x, z, yaw, front):
        """Floor level with the ground levelled under its middle."""
        hit = self.blocked(mesh, x, z, yaw)
        if hit:
            print("BLOCKED", mesh, round(x), round(z), "by", hit)
        self.taken.append((mesh, self.foot(mesh, x, z, yaw)))
        self.homes.append((mesh, x, z, yaw))
        return self.place(mesh, self.x + x, self.z + z, yaw, y=self.height(x, z))

    def out(self, home, x, z):
        """Town position of a point in a building's own axes."""
        a = math.radians(home[3])
        return home[1] + x * math.cos(a) + z * math.sin(a), home[2] - x * math.sin(a) + z * math.cos(a)

    def against(self, home, mesh, x, z, turned, scale=1.0, give=1.5):
        """A drift, stone or pile set against one building, unless a road, another building or a steep bank is there."""
        u, w = self.out(home, x, z)
        c = self.foot(mesh, u, w, home[3] + turned)
        c = (u, w) + (c - (u, w)) * scale
        level = self.height(u, w)
        others = [f for name, f in self.taken if not np.allclose(f, self.foot(home[0], *home[1:]))]
        if survey().road(c[:, 0] + self.x, c[:, 1] + self.z)[0].min() < 1.5 or any(crossing(c, f) for f in others):
            return False
        if max(abs(self.height(*p) - level) for p in c) > give:
            return False
        self.taken.append((mesh, c))
        self.place(mesh, self.x + u, self.z + w, home[3] + turned, y=min(self.height(*p) for p in [*c, (u, w)]) + 0.06, scale=scale)
        return True

    def bed(self, home, seed):
        """Break the line where walls meet the ground: snow blown against them, most on the uphill side and at corners, stones, stores."""
        w, d, gap, door_ = next(v for k, v in WALLS.items() if home[0].startswith(k))
        rng, round_ = np.random.default_rng(seed), home[0] == "RF_ICEHOUSE"
        here, count = self.height(*home[1:3]), {}
        sides = []  # (turn, distance to the wall, half its length, how much higher the ground is 16 studs out)
        for turned, far, half in ((180, d, w), (90, w, d), (-90, w, d), (0, d, w)):
            a = math.radians(turned)
            sides.append((turned, far, half, self.height(*self.out(home, math.sin(a) * (far + 16), math.cos(a) * (far + 16))) - here))
        for turned, far, half, rise in sorted(sides, key=lambda q: -q[3]):
            a = math.radians(turned)

            def at(along, off):
                return math.sin(a) * off + math.cos(a) * along, math.cos(a) * off - math.sin(a) * along
            if turned == 0:  # the door side: only its two far corners
                spots = [(e * (half - 1.5), "RF_DRIFT_SMALL" if e > 0 else "RF_STONES", 0.85) for e in (-1, 1)] if half - 4 > door_ else []
            elif round_:
                spots = [(rng.uniform(-3, 3), "RF_DRIFT", 1.15), (-half * 0.62, "RF_STONES", 1.1), (half * 0.66, "RF_DRIFT_SMALL", 1.2)]
            else:
                spots = [(half * rng.uniform(-0.62, -0.38), "RF_DRIFT", 1.0 if half < 16 else 1.2), (half * rng.uniform(0.35, 0.6), "RF_DRIFT" if rise > 1 else "RF_STONES" if rise < -1 else "RF_DRIFT_SMALL", 0.95)]
                if half > 16:
                    spots.append((rng.uniform(-3, 3), "RF_STONES" if rise < 1 else "RF_DRIFT", 0.9))
            for along, mesh, scale in spots:
                off = far + gap
                if round_:  # a dome: follow its curve, 4 studs behind the middle
                    t = along / far
                    off = far * math.cos(math.asin(np.clip(t, -1, 1))) + 0.3
                    b = a + math.asin(np.clip(t, -1, 1))
                    x, z = math.sin(b) * (far + 0.3), math.cos(b) * (far + 0.3) - 4
                    ok = self.against(home, mesh, x, z, math.degrees(b), scale)
                else:
                    ok = self.against(home, mesh, *at(along, off), turned, scale * rng.uniform(0.9, 1.1))
                count[mesh] = count.get(mesh, 0) + ok
        print("BED", home[0], [round(q[3], 1) for q in sides], count, flush=True)

    def put(self, mesh, x, z, yaw=0, sink=0.15, grow=-0.45, give=1.3):
        """As the shared one, but give says how uneven the ground may be under this piece."""
        if self.blocked(mesh, x, z, yaw, grow):
            return False
        level = [self.height(*c) for c in [(x, z), *self.foot(mesh, x, z, yaw)]]
        if np.ptp(level) > give * 1.6:
            return False
        self.taken.append((mesh, self.foot(mesh, x, z, yaw, grow)))
        self.place(mesh, self.x + x, self.z + z, yaw, y=(level[0] + min(level)) / 2, sink=sink)
        return True

    def near(self, mesh, x, z, yaw=0, reach=34, give=1.3):
        """Furniture at the first level, empty spot at or round a point."""
        for d in np.arange(0, reach, 3):
            for k in range(1 if d == 0 else 10):
                if self.put(mesh, x + d * math.cos(k * 0.628), z + d * math.sin(k * 0.628), yaw, give=give):
                    return True
        print("NO ROOM", mesh, x, z)
        return False


    def settle(self, mesh, lot):
        """Building on a lot, its front near the street, and the ground before its door kept free."""
        self.foot(mesh, 0, 0, 0)
        x0, z0, x1, z1 = self.feet[mesh]
        a, dx = math.radians(lot["yaw"]), -(x0 + x1) / 2
        dz = (max(lot["deep"] / 2 - 1 - z1, 0) + -(z0 + z1) / 2) / 2 if z1 - z0 < lot["deep"] else -(z0 + z1) / 2
        x, z = lot["x"] - self.x + dx * math.cos(a) + dz * math.sin(a), lot["z"] - self.z - dx * math.sin(a) + dz * math.cos(a)
        self.build(mesh, x, z, lot["yaw"], z1)
        home = self.homes[-1]
        self.taken.append(("DOOR", np.array([self.out(home, *p) for p in ((-5, z1), (5, z1), (5, z1 + 10), (-5, z1 + 10))])))
        return home

    def dress(self, home, items):
        """What the people of a house keep round it: tried at its corners and sides, the first few that find room."""
        x0, z0, x1, z1 = self.feet[home[0]]
        spots = ((x0 - 4.5, z1 - 3, 0), (x1 + 4.5, z1 - 3, 0), (x1 + 4, z0 + 4, 90), (x0 - 4, z0 + 4, -90), (0, z0 - 4.5, 180), (x0 - 4, 0, -90), (x1 + 4, 0, 90))
        items = list(items)
        for x, z, turned in spots:
            if items and self.put(items[0], *self.out(home, x, z), home[3] + turned, give=1.9):
                items.pop(0)
        return items

    def yard(self, lot, items):
        """Loose pieces on a lot without a house: (mesh, x, z, yaw) in the lot's axes."""
        home = ("LOT", lot["x"] - self.x, lot["z"] - self.z, lot["yaw"])
        for mesh, x, z, turned in items:
            u, w = self.out(home, x, z)
            if not self.put(mesh, u, w, home[3] + turned, give=2.6):
                self.near(mesh, u, w, home[3] + turned, 16, 2.6)

    def line_streets(self, plan):
        """Lamps every 52 studs, and between them walls, firs, fences and stakes, on both sides of every street."""
        k = 0
        for street in plan["streets"]:
            pts = np.array(street["points"]) - (self.x, self.z)
            far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            for run in np.arange(9, far[-1] - 4, 13):
                p, q = (np.array([np.interp(run + e, far, pts[:, c]) for c in (0, 1)]) for e in (0, 3))
                d = (q - p) / max(np.linalg.norm(q - p), 1e-6)
                k += 1
                for side in (1, -1):
                    n = np.array((-d[1], d[0])) * side
                    x, z = p + n * (street["half"] + 3.4)
                    yaw = math.degrees(math.atan2(-n[0], -n[1]))
                    mesh = "RF_LAMP" if (k + 2 * (side > 0)) % 4 == 0 else ("RF_WALL", "RF_FIR", "RF_FENCE", "RF_WALL", "RF_CRATE", "RF_FIR", "RF_SPIKES")[(k * 2 + (side > 0) * 3) % 7]
                    self.put(mesh, x, z, yaw, give=1.9)


def crossing(c, f):
    """Whether two turned rectangles overlap."""
    for p in (c, f):
        for m in ((p[k + 1][1] - p[k][1], p[k][0] - p[k + 1][0]) for k in (0, 1)):
            if (c @ m).max() < (f @ m).min() or (f @ m).max() < (c @ m).min():
                return False
    return True


def survey():
    return prop_tools._survey


PLAN = next(t for t in json.loads((prop_tools.ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8")) if t["name"] == "Rimeford")
GATE = 425  # studs along the road from the middle to either gate
FISHERS, SMITHS, RICH, GUARD = ("RF_FISHRACK", "RF_SLED", "RF_WASHING", "RF_CRATE"), ("RF_WOODPILE", "RF_CRATE", "RF_CART", "RF_CRATE"), ("RF_FIR", "RF_SEAT", "RF_FIR", "RF_CHEST"), ("RF_ARMS", "RF_SPIKES", "RF_BRAZIER", "RF_CRATE")
# Lot: house and what its people keep outside. West and south west: fishers. South street: shops. East: smiths and brewers. North: the
# rich row, then the guard at the far end.
HOUSES = {0: ("RF_LODGE_A", RICH), 1: ("RF_SHOP_ARMOUR", GUARD), 2: ("RF_HUT_A", RICH), 3: ("RF_SHOP_BLADES", SMITHS), 4: ("RF_TOWER_A", GUARD), 5: ("RF_HUT_B", RICH), 7: ("RF_LODGE_B", RICH), 9: ("RF_TOWER_B", RICH),
          10: ("RF_SHOP_FURS", FISHERS), 11: ("RF_HUT_C", GUARD), 12: ("RF_HALL_A", RICH), 13: ("RF_SHOP_POTIONS", RICH), 14: ("RF_LODGE_C", RICH), 15: ("RF_HALL_B", RICH), 16: ("RF_HUT_A", SMITHS), 17: ("RF_SHOP_CURIOS", RICH),
          18: ("RF_TURF_A", SMITHS), 19: ("RF_SMITHY", SMITHS), 21: ("RF_HUT_B", FISHERS), 22: ("RF_TOWER_A", SMITHS), 23: ("RF_LODGE_B", SMITHS), 24: ("RF_AFRAME", SMITHS), 25: ("RF_TOWER_B", GUARD), 26: ("RF_HUT_C", SMITHS),
          27: ("RF_TURF_A", FISHERS), 28: ("RF_TURF_B", FISHERS), 29: ("RF_LODGE_A", SMITHS), 31: ("RF_TURF_B", SMITHS), 33: ("RF_AFRAME", FISHERS), 34: ("RF_TURF_A", FISHERS), 35: ("RF_LODGE_C", SMITHS), 38: ("RF_TURF_B", FISHERS),
          39: ("RF_AFRAME", SMITHS), 40: ("RF_HUT_A", SMITHS), 41: ("RF_LODGE_A", GUARD), 43: ("RF_HUT_B", FISHERS)}
YARDS = {6: (("RF_STALL_FOOD", -1, -7, 0), ("RF_CART", 9, 8, 60), ("RF_NOTICE", -9, 9, 20)),
         8: (("RF_DUMMY", -8, 2, 0), ("RF_DUMMY", 0, 0, 10), ("RF_DUMMY", 8, 2, -10), ("RF_TARGET", -11, -12, 0), ("RF_TARGET", 11, -12, 0), ("RF_ARMS", 0, -14, 0), ("RF_SPIKES", -13, 13, 0), ("RF_SPIKES", 13, 13, 0), ("RF_BRAZIER", -16, 0, 0)),
         20: (("RF_SHRINE", 0, -2, 0), ("RF_RUNESTONE", -15, 4, 50), ("RF_RUNESTONE", -13, -10, 110), ("RF_RUNESTONE", 0, -16, 180), ("RF_RUNESTONE", 13, -10, 250), ("RF_RUNESTONE", 15, 4, 310), ("RF_BRAZIER", -8, 12, 0), ("RF_BRAZIER", 8, 12, 0)),
         30: tuple(("RF_GRAVE", -11 + 5.6 * (k % 5), -10 + 8 * (k // 5), 7 * (k % 3) - 7) for k in range(13)) + (("RF_RUNESTONE", 14, 8, 0), ("RF_FIR", -15, 12, 0), ("RF_FIR", 15, -14, 0)),
         32: (("RF_FISHRACK", -12, -8, 0), ("RF_FISHRACK", 4, -8, 0), ("RF_FISHRACK", -4, 2, 0), ("RF_STALL_FISH", 10, 10, 0), ("RF_SLED", -14, 9, 40)),
         36: (("RF_KENNEL", -13, -9, 0), ("RF_KENNEL", -1, -10, 0), ("RF_KENNEL", 11, -9, 0), ("RF_SLED", -11, 7, 80), ("RF_CART", 6, 8, 100), ("RF_BRAZIER", 17, 4, 0)),
         37: (("RF_WATCH", 0, 0, 0),), 42: (("RF_WATCH", 0, 0, 0),)}


def main():
    kit = Rimeford("town_rimeford", "Rimeford")
    meshes(kit)
    # The lower shelf is a level strip about 70 studs wide: the square and its four neighbours are set where it is flattest.
    middle = (30, 54)
    kit.place("RF_SQUARE", kit.x + middle[0], kit.z + middle[1])
    kit.taken.append(("RF_SQUARE", kit.foot("RF_SQUARE", *middle, 0, -3)))
    top = kit.height(*middle)
    edge = next(z for z in range(86, 116) if kit.height(30, z) < top - 1.2)  # where the shelf breaks off, a stair goes down to the lower street
    kit.place("RF_STAIR", kit.x + 30, kit.z + edge - 2, y=top - 0.4)
    kit.taken.append(("RF_STAIR", kit.foot("RF_STAIR", 30, edge - 2, 0) + [(0, -6), (0, -6), (0, 8), (0, 8)]))
    for mesh, x, z, yaw, front in (
            ("RF_BEACON", -52, -58, 44, 32), ("RF_ICEHOUSE", 88, 30, -56, 24), ("RF_AFRAME", -15, 74, 122, 12), ("RF_AFRAME", 77, 79, -139, 12),
            ("RF_LONGHOUSE", -102, -16, 82, 18), ("RF_AFRAME", 2, -74, 16, 12), ("RF_STOREHOUSE", 28, -106, -10, 14), ("RF_AFRAME", -26, -118, 14, 12), ("RF_STOREHOUSE", 58, -132, -24, 14)):
        kit.build(mesh, x, z, yaw, front)
    lots = prop_tools.lots("rimeford")
    late = [(kit.settle(mesh, lots[k]), items) for k, (mesh, items) in HOUSES.items()]
    for road in ("FN", "FN-"):  # a gate where the road comes in at either end
        x, z, yaw = kit.spot(road, GATE, 1, -kit.roads[road][1])
        c = kit.foot("RF_GATE", x, z, yaw + 90)
        kit.taken.append(("RF_GATE", c))
        kit.place("RF_GATE", kit.x + x, kit.z + z, yaw + 90, y=kit.height(x, z))
        print("GATE", road, round(x), round(z), flush=True)
    for k, items in YARDS.items():
        kit.yard(lots[k], items)
    kit.near("RF_FIREPIT", -22, -40, 200)
    kit.near("RF_WELL", 4, 40, 20)
    kit.near("RF_ICE_YARD", 112, 56, 34, 60, 3.4)
    fire = next(f.mean(0) for m, f in kit.taken if m == "RF_FIREPIT")
    for a in (20, 140, 250):
        t = math.radians(a)
        kit.put("RF_SEAT", fire[0] + math.sin(t) * 9.5, fire[1] + math.cos(t) * 9.5, a)
    for k, home in enumerate(kit.homes):
        kit.bed(home, 70 + k)
    for mesh, x, z, yaw in (("RF_STALL_FISH", 50, 92, 200), ("RF_STALL_FOOD", -8, 40, 110), ("RF_NOTICE", 8, 92, 170), ("RF_TOTEM", 58, 14, 200), ("RF_TOTEM", -60, 104, 160), ("RF_TOTEM", 158, 118, 200), ("RF_BRAZIER", 14, 100, 0), ("RF_BRAZIER", 46, 100, 0)):
        kit.near(mesh, x, z, yaw, give=2)
    for home, items in late:
        kit.dress(home, items)
    for x, z, yaw in ((-6, 40, 60), (-40, -26, 0)):
        kit.near("RF_PENNANTS", x, z, yaw)
    kit.ring(("RF_LAMP", "RF_SEAT", "RF_LAMP"), 33.5, 24, 10, middle)
    for x, z, yaw in ((-60, -14, 0), (-32, -20, 0), (-2, -48, 90), (22, -62, 45), (-84, -8, 0), (-70, -92, 0)):
        kit.put("RF_LAMP", x, z, yaw)
    for road in ("FN", "FN-"):
        kit.lamps("RF_LAMP", road, range(80, GATE, 27))
    kit.line_streets(PLAN)
    for x, z, yaw in ((-70, 112, 30), (150, -30, 120), (-140, 98, 60), (86, -146, 20), (232, 60, 200)):
        kit.near("RF_SIGNPOST", x, z, yaw, give=2)
    for mesh, spots in (("RF_WOODPILE", ((96, 68, 30), (-34, 84, 122), (-104, -54, 80), (20, -92, 0))), ("RF_SLED", ((2, 112, 60), (62, 44, 120), (-72, -26, 30), (44, -110, 60))),
                        ("RF_FISHRACK", ((-84, 4, 20), (56, -104, 30), (56, 122, 60))), ("RF_STORES", ((64, 20, 210), (12, -100, 20), (-40, -96, 40), (62, 110, 240))),
                        ("RF_SNOWBANK", ((10, 14, 20), (126, 30, 70), (-128, -40, 10), (-4, -98, 40), (100, 92, 30)))):
        for x, z, yaw in spots:
            kit.near(mesh, x, z, yaw, give=3 if mesh == "RF_SNOWBANK" else 1.3)
    for a in range(0, 360, 9):  # pole fence where the lower shelf ends
        t = math.radians(a)
        if abs(kit.height(46 + math.cos(t) * 84, 60 + math.sin(t) * 74) - kit.y) < 3:
            kit.put("RF_FENCE", 46 + math.cos(t) * 84, 60 + math.sin(t) * 74, 90 - a)
    for name, eye, to in (("town", (60, 560, 330), (0, 40, -60)), ("town_east", (560, -60, 260), (120, 0, -40)), ("middle", (170, 190, 150), (10, 30, 0)), ("stair", (30, 140, 7), (30, 90, 10)), ("ice_below", (140, 62, 20), (88, 30, 6)),
                          ("ice_counter", (62, 44, 7), (70, 30, 5)), ("house_uphill", (-46, 92, 14), (-15, 74, 6)), ("house_below", (118, 122, 26), (77, 79, 0)), ("hall_side", (-70, 20, 14), (-102, -16, 8))):
        kit.look(name, eye, to)
    for name, k, eye, up in (("shop", 3, (8, 44, 6), 10), ("shop_close", 13, (3, 25, 6), 5), ("hall", 12, (-16, 60, 8), 16), ("smithy", 19, (14, 50, 8), 10), ("lodge", 7, (26, 40, 8), 14), ("tower", 4, (12, 60, 8), 30), ("turf", 38, (-26, 40, 10), 8), ("hut_below", 21, (-30, 50, 6), 14),
                             ("training", 8, (0, 34, 10), 4), ("shrine", 20, (6, 40, 10), 6), ("street", 10, (60, 26, 7), 12), ("market", 6, (0, 30, 7), 6)):
        q = lots[k]
        eye_, at = kit.out(("LOT", q["x"] - kit.x, q["z"] - kit.z, q["yaw"]), *eye[:2]), (q["x"] - kit.x, q["z"] - kit.z)
        kit.view(name, (kit.x + eye_[0], kit.height(*eye_) + eye[2], kit.z + eye_[1]), (q["x"], kit.height(*at) + up, q["z"]))
    x, z, yaw = kit.spot("FN", GATE - 90, 1, -14)
    gx, gz, _ = kit.spot("FN", GATE, 1, -20)
    kit.view("gate", (kit.x + x, kit.height(x, z) + 7, kit.z + z), (kit.x + gx, kit.height(gx, gz) + 22, kit.z + gz))
    kit.finish()


if __name__ == "__main__":
    main()
