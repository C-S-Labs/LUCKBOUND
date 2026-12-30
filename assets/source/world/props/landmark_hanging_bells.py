"""Hanging Bells, Ethereal Scape: three great bronze bells hung under crossed ivory horns, the tallest framing the pass.

Every bell is its own mesh with the hanging point as origin, and so is every clapper, so code can swing them; the ram on
its ropes, the ribbons, the hovering stones, the rune bands and the motes are separate too. town_bellmeadow.py borrows the
bells, the paving and tube(). Run as prop_tools.py says.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prop_tools import Set, Shape, ground, turn  # noqa: E402

X, Z = -3456, -2720  # middle of the terrace; the trail arrives at (-3584, -2720) from the north
IVORY, IVORY2, SHADE, GOLD, GOLD2 = 0xC8C5A5, 0xB6B292, 0x9C987C, 0xC9AE55, 0xA87B2A
BRONZE, STONE, STONE2 = (0xB87C3C, 0xA36C31, 0x84552B), 0x6B7A8C, 0x5A687B
VIOLET, VIOLET2, WOOD, WOOD2, ROPE = 0x7646C4, 0x5E2EB2, 0x5A4227, 0x6B5030, 0xBFAE82
MINT, MINT2, SOIL, PATINA, LAMP = 0x4F9473, 0x69AB88, 0xA08D4C, 0x5F8F7E, 0xFFD58A


def mix(a, b, t):
    return sum(round((a >> k & 255) * (1 - t) + (b >> k & 255) * t) << k for k in (16, 8, 0))


def ring(r, y, n, start=0.0):
    return [(math.cos(2 * math.pi * (k + start) / n) * r, y, math.sin(2 * math.pi * (k + start) / n) * r) for k in range(n)]


def loft(s, rings, color, closed=False):
    """Skin through rings of equal length, capped, or joined end to end. color is one value or color(gap, side)."""
    n, m, pts = len(rings[0]), len(rings), [p for r in rings for p in r]
    pick = color if callable(color) else lambda i, k: color
    faces, cols = [], []
    for i in range(m if closed else m - 1):
        for k in range(n):
            a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + k, (i + 1) % m * n + (k + 1) % n
            faces += [(a, c, d), (a, d, b)]
            cols += [pick(i, k)] * 2
    if not closed:
        last = (m - 1) * n
        faces += [tuple(range(n)), tuple(reversed(range(last, last + n)))]
        cols += [pick(0, 0), pick(m - 2, 0)]
    p = np.array(pts, float)
    size = sum(np.dot(p[f[0]], np.cross(p[f[k]], p[f[k + 1]])) for f in faces for k in range(1, len(f) - 1))
    return s.poly(pts, faces if size > 0 else [f[::-1] for f in faces], cols)


def frames(path):
    """Point, tangent and two cross directions at each point of a path, carried along so nothing twists."""
    path, out = [np.array(p, float) for p in path], []
    e = None
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        e = np.cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)) if e is None else e - t * np.dot(e, t)
        e /= np.linalg.norm(e)
        out.append((p, t, e, np.cross(t, e)))
    return out


def tube(s, path, radii, color, sides=7, depth=1.0):
    """Horn, stem or rope through points. depth squashes it across the plane it bends in."""
    return loft(s, [[p + e * math.cos(a) * r + f * math.sin(a) * r * depth for a in np.arange(sides) * 2 * math.pi / sides + 0.2]
                    for (p, _, e, f), r in zip(frames(path), radii)], color)


def pavers(s, r0, r1, count, colors, y=0.0, thick=0.5, gap=0.22, start=0.0, seed=0, at=(0, 0), uneven=0.05):
    """One ring of separate flagstones, a little uneven, so the seams between them show what lies under."""
    pick = np.random.default_rng(seed)
    for k in range(count):
        a, b = (2 * math.pi * (k + start + e) / count for e in (0, 1))
        top, low = y + thick + pick.uniform(-uneven, uneven), y - 0.6
        pts = []
        for q, inset in ((r0 + gap / 2, gap / 2 / max(r0, 1)), (r1 - gap / 2, gap / 2 / r1)):
            for t in (a + inset, b - inset):
                pts += [(at[0] + math.sin(t) * q, h, at[1] + math.cos(t) * q) for h in (low, top)]
        s.hull(pts, mix(colors[pick.integers(len(colors))], 0x807C68, pick.uniform(0, 0.16)))
    return s


def horns(tall, wide, thick, hang):
    """Two curved horns that cross at the top and carry a bell beam at height hang. Opening faces Z. Also their rune bands."""
    s, runes, pick = Shape(), Shape(), np.random.default_rng(int(tall))
    for d in (-1, 1):
        path, radii = [], []
        for t in np.linspace(0, 1, 34):  # out from the foot, then in, crossing near the top
            x = wide * (1 + 0.24 * math.sin(math.pi * min(1, t * 1.7))) * (1 - t ** 2.3) - wide * 0.30 * t ** 5
            path.append((d * x, -13 + (tall + 13) * t, d * 2.6 * t * thick / 7))
            radii.append(thick * (1 - 0.80 * t ** 1.5) + 0.3)
        path[0] = (path[0][0], -30, 0)  # rooted deep, for the pair that stands at the brink
        tones = pick.uniform(0, 1, (34, 12))

        def bone(i, k):  # moss at the foot, growth rings all the way, old stain in the creases
            c = mix(IVORY, IVORY2, (0.15, 0.5, 0.85)[k % 3] + 0.15 * tones[i, 0])
            c = mix(c, SHADE, 0.45 if i % 3 == 0 else 0.0)
            return mix(c, MINT, max(0, 0.6 - i * 0.09 - 0.25 * tones[i, k]))
        tube(s, path, [r * (1.045 if i % 3 == 1 else 0.985) for i, r in enumerate(radii)], bone, 12, 0.85)
        for lo, hi in ((6, 8), (18, 20)):  # gold collars, a row of runes between their rims
            tube(s, path[lo:hi + 1], [r * 1.09 for r in radii[lo:hi + 1]], GOLD2, 12, 0.85)
            for c in (lo, hi):
                a, b = np.array(path[c]), np.array(path[c + 1])
                u = (b - a) / np.linalg.norm(b - a) * thick * 0.085
                tube(s, [a - u, a - u * 0.6, a + u * 0.6, a + u], [radii[c] * q for q in (1.1, 1.17, 1.17, 1.1)], lambda i, k: GOLD if i == 1 else GOLD2, 12, 0.85)
            for j, (p, t, e, f) in enumerate(frames(path[lo:hi + 1])[1:2]):
                for k in range(12):
                    a = 0.2 + math.pi / 12 + 2 * math.pi * k / 12
                    n = e * math.cos(a) + f * math.sin(a)
                    q = p + (e * math.cos(a) + f * math.sin(a) * 0.85) * radii[lo + 1] * 1.055
                    w, h = np.cross(t, n) * thick * 0.085, t * thick * (0.17, 0.1, 0.15)[k % 3]
                    form = ((-w, h), (w, h), (-w, -h), (w, -h)) if k % 3 == 1 else ((w * 0, h), (w, h * 0), (-w, h * 0), (w * 0, -h))
                    runes.hull([q + o + v + n * z for o, v in form for z in (-0.1, thick * 0.035)], VIOLET)
        # Gold tip in three pieces.
        a, b = np.array(path[-1]), np.array(path[-2])
        u = (a - b) / np.linalg.norm(a - b)
        tube(s, [a - u * 5, a - u * 4, a + u * 0.6, a + u * 1.5], [thick * q for q in (0.3, 0.36, 0.33, 0.24)], lambda i, k: GOLD if i % 2 else GOLD2, 10)
        tube(s, [a + u * 1.3, a + u * 2.6, a + u * 3.6, a + u * 9], [thick * q for q in (0.15, 0.25, 0.17, 0.03)], lambda i, k: GOLD2 if i == 1 else GOLD, 8)
    # The beam the bell hangs from, let into both horns: two timbers, straps, pegs and rope.
    f = lambda y: next(p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) for p, q in zip(path, path[1:]) if p[1] <= y <= q[1])  # noqa: E731
    half, k = abs(f(hang)) + thick * 0.3, thick
    for z, c in ((-0.21, WOOD), (0.21, WOOD2)):
        s.box((0, hang, z * k), (half * 2, k * 0.58, k * 0.39), c)
        for y in (-0.16, 0.13):
            s.box((0, hang + y * k, z * k * 1.9), (half * 1.9, k * 0.05, k * 0.05), mix(c, 0, 0.3))
    for e in (-1, 1):
        s.box((e * half * 0.5, hang, 0), (k * 0.42, k * 0.76, k * 0.98), GOLD2)
        s.box((e * half * 0.5, hang, 0), (k * 0.16, k * 0.84, k * 1.05), GOLD)
        for z in (-1, 1):
            s.cylinder((e * half * 0.5, hang, z * k * 0.48), k * 0.1, k * 0.12, GOLD, 8, k * 0.05, pitch=90 * z)
        for j in range(5):
            s.box((e * (half * 0.74 + j * k * 0.105), hang, 0), (k * 0.09, k * (0.7 + 0.03 * (j % 2)), k * (0.92 + 0.03 * (j % 2))), mix(ROPE, SHADE, 0.3 * (j % 2)), roll=(j % 3 - 1) * 5)
    s.box((0, hang, 0), (k * 0.95, k * 0.8, k * 1.02), GOLD2)
    for x in (-0.27, 0.27):  # cheeks and the pin the crown loops turn on
        s.hull([(x * k + e, hang + y * k, z * k) for e in (-k * 0.05, k * 0.05) for y, z in ((-0.3, -0.3), (-0.3, 0.3), (-0.62, 0.2), (-0.62, -0.2), (-0.72, 0))], GOLD)
    s.cylinder((-k * 0.4, hang - k * 0.56, 0), k * 0.07, k * 0.8, GOLD2, 8, roll=-90)
    return s, runes


def bell(r, h, n=20, tones=BRONZE, trim=GOLD, gem=None, seed=3, loops=2):
    """Origin at the hanging point. The mouth is hollow, so it can be stood in and looked up into. No clapper: see clapper()."""
    s, fine = Shape(), n > 12
    skin = [(0.16, -0.15), (0.34, -0.17), (0.48, -0.215), (0.56, -0.28), (0.60, -0.37), (0.625, -0.47), (0.655, -0.57), (0.69, -0.655), (0.75, -0.74), (0.83, -0.82), (0.93, -0.90), (1.01, -0.95), (1.03, -1.0)]
    skin = skin if fine else skin[1::2] + skin[-1:]
    lip = len(skin) - 1
    skin += [(0.95, -1.0), (0.86, -0.92), (0.70, -0.8), (0.60, -0.62), (0.52, -0.34), (0.1, -0.24)] if fine else [(0.93, -1.0), (0.66, -0.76), (0.5, -0.34), (0.1, -0.24)]
    worn = np.random.default_rng(seed).uniform(0, 1, (len(skin), n))

    def pick(i, k):
        if i >= lip:
            return mix(tones[2], 0x2C1E12, 0.1 if i in (lip, lip + 3) else 0.3 + 0.12 * (k % 2) + 0.1 * worn[i, k])
        c = trim if i == lip - 1 else tones[k % 2]
        return mix(c, PATINA, 0.5 if worn[i, k] > (0.8 if i > lip - 4 or i < 2 else 0.93) else 0.08 * worn[i, k])
    loft(s, [ring(a * r, b * h, n) for a, b in skin], pick)
    at = lambda y: float(np.interp(-y, [-b for _, b in skin[:lip + 1]], [a for a, _ in skin[:lip + 1]]))  # noqa: E731
    for y, thick in ((-0.33, 0.02), (-0.70, 0.022), (-0.755, 0.012)) if fine else ((-0.36, 0.03), (-0.72, 0.03)):
        w = at(y)
        loft(s, [ring((w + a) * r, (y + b) * h, n) for a, b in ((-0.05, thick), (0.035, thick * 0.6), (0.035, -thick * 0.6), (-0.02, -thick))], lambda i, k: trim if (i + k) % 3 else mix(trim, tones[1], 0.4), closed=True)
    if gem is not None:  # raised bellflowers round the waist: ornament, not writing
        for k in range(n // 2):
            a = 2 * math.pi * (2 * k + 0.5) / n
            c, u = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
            put = lambda x, y, o: c * r * (at(y) * math.cos(math.pi / n) + o) + u * r * x + (0, y * h, 0)  # noqa: B023, E731
            s.hull([put(0, -0.40, -0.02), put(0.045, -0.46, -0.02), put(-0.045, -0.46, -0.02), put(0.085, -0.6, -0.02), put(-0.085, -0.6, -0.02), put(0, -0.5, 0.05), put(0, -0.625, 0.03)], gem)
            s.hull([put(x, y, o) for x, y in ((-0.02, -0.36), (0.02, -0.36), (0.025, -0.42), (-0.025, -0.42)) for o in (-0.02, 0.03)], trim)
    for a in (0, math.pi / 2)[:loops if fine else 1]:  # crown loops
        u = np.array((math.cos(a), 0, math.sin(a))) * r * 0.24
        tube(s, [-u * (1 - 0.0) + (0, -0.2 * h, 0), -u * 1.05 + (0, -0.11 * h, 0), -u * 0.55 + (0, -0.03 * h, 0), u * 0.55 + (0, -0.03 * h, 0), u * 1.05 + (0, -0.11 * h, 0), u + (0, -0.2 * h, 0)], [r * 0.055] * 6, mix(trim, tones[2], 0.4), 6)
    return s


def clapper(r, h, trim=GOLD, tail=0x3F8276):
    """Swings inside bell(r, h); the same origin."""
    s = Shape()
    tube(s, [(0, -0.22 * h, 0), (0, -0.5 * h, 0), (0, -0.84 * h, 0)], [r * 0.045, r * 0.035, r * 0.05], mix(trim, WOOD, 0.5), 6)
    loft(s, [ring(a * r, b * h, 10) for a, b in ((0.05, -0.82), (0.15, -0.85), (0.21, -0.90), (0.21, -0.95), (0.13, -1.0), (0.05, -1.02))], lambda i, k: trim if i == 2 else mix(trim, WOOD, 0.35 + 0.1 * (k % 2)))
    for k in (-1, 0, 1):  # ribbon tails, for whoever can reach
        s.hull([(k * r * 0.05 + x * r * 0.035, y * h, z * r * 0.012 + k * r * 0.03) for x in (-1, 1) for y in (-1.01, -1.15 - 0.03 * k) for z in (-1, 1)], mix(tail, IVORY, 0.25 * (k == 0)))
    return s


def dais(r):
    """Worn round steps under a bell, laid in flagstones over gold soil. Also its seal: a thin violet ring and marks."""
    s, seal = Shape(), Shape()
    loft(s, [ring(a, y, 30) for a, y in ((r * 0.985, -7), (r * 0.985, 0.35), (r - 2.8, 0.35), (r - 2.8, 1.45), (0.5, 1.45))], lambda i, k: SOIL if i % 2 else STONE2)
    n = int(r * 1.1)
    pavers(s, r - 2.9, r + 0.2, n, (STONE, STONE2, mix(STONE, MINT, 0.3)), 0.2, 0.55, seed=1)
    old = (IVORY, IVORY2, mix(IVORY2, SHADE, 0.6))
    for k, (a, b, c) in enumerate(((0.70, 0, n - 4), (0.47, 0.64, n * 2 // 3), (0.13, 0.36, 10))):
        pavers(s, r * a, r * b if b else r - 2.6, c, old, 1.3, 0.5, start=k * 0.5, seed=2 + k)
    pavers(s, r * 0.645, r * 0.695, n, (GOLD, GOLD2), 1.3, 0.62, 0.12, seed=7, uneven=0.02)
    pavers(s, 0.3, r * 0.125, 6, (GOLD, GOLD2), 1.3, 0.6, 0.15, seed=8)
    for q in (0.385, 0.455):
        loft(seal, [ring(r * q + o, y, 40) for o, y in ((-0.16, 1.3), (-0.16, 1.92), (0.16, 1.92), (0.16, 1.3))], VIOLET, closed=True)
    for k in range(12):
        a = k * math.pi / 6
        pts = [(0, -0.026), (0.02, 0), (-0.02, 0), (0, 0.026)] if k % 2 else [(-0.012, -0.022), (0.012, -0.022), (-0.012, 0.022), (0.012, 0.022)]
        seal.hull([(math.sin(a) * r * (0.42 + v) + math.cos(a) * r * u, y, math.cos(a) * r * (0.42 + v) - math.sin(a) * r * u) for u, v in pts for y in (1.3, 1.92)], VIOLET)
    return s, seal


def striker():
    """Frame with a hand-rung bell at one end; the ram that rings it hangs in it on ropes, its own mesh. Eye level."""
    s, ram = Shape(), Shape()
    for x in (-8, 8, 17):
        for e in (-1, 1):
            tube(s, [(x, -2, e * 4.8), (x, 6, e * 2.7), (x, 13.8, e * 0.5)], [0.75, 0.62, 0.5], lambda i, k: WOOD if k % 2 else WOOD2, 6)
            s.rock((x, 0.1, e * 4.6), (2.6, 1.7, 2.4), STONE if e > 0 else STONE2, int(x) + 20 + e, 14)
        s.beam((x, 2.9, -3.7), (x, 2.9, 3.7), 0.6, WOOD2, 6) if x != 17 else None
        s.box((x, 13.6, 0), (1.7, 1.9, 2.6), GOLD2).box((x, 13.6, 0), (0.7, 2.2, 2.9), GOLD)
    s.beam((-10.4, 14.4, 0), (19.4, 14.4, 0), 1.35, WOOD, 8)
    for x in (-10.4, 19.4):
        s.cylinder((x - 0.5, 14.4, 0), 0.95, 1, GOLD2, 8, roll=-90)
    s.box((3.5, 15.2, 0), (24, 0.35, 2.8), WOOD2)
    for k in range(9):
        s.box((-8 + k * 2.9, 15.55, 0), (2.7, 0.3, 3.3), mix(0x3F8276, 0x2F6B62, k % 2), roll=(k % 3 - 1) * 1.5)
    for x in (-4.5, 4.5):  # the ropes end where the ram's begin
        s.box((x, 14, 0), (0.8, 1.7, 1.7), GOLD2)
    # Ram, about its own hanging point.
    for x in (-4.5, 4.5):
        for z in (-1, 1):
            tube(ram, [(x, -0.4, z * 0.35), (x, -4, z * 0.9), (x, -8, z * 1.45)], [0.17] * 3, ROPE, 6)
        ram.box((x, -8, 0), (1.1, 3.4, 3.4), GOLD2).box((x, -8, 0), (0.45, 3.7, 3.7), GOLD)
    tube(ram, [(-10, -8, 0), (-9.7, -8, 0), (0, -8, 0), (7.6, -8, 0)], [1.1, 1.3, 1.42, 1.36], lambda i, k: mix(0x86634A, WOOD, 0.2 + 0.25 * (k % 3)), 10)
    tube(ram, [(7.2, -8, 0), (7.6, -8, 0), (9, -8, 0), (9.6, -8, 0)], [1.5, 1.75, 1.75, 1.2], lambda i, k: GOLD if i == 1 else GOLD2, 10)
    tube(ram, [(-9.4, -8.9, 0), (-10.4, -11, 0.3), (-9.9, -13, 0.8)], [0.2, 0.2, 0.24], ROPE, 6)
    ram.rock((-9.9, -13.2, 0.8), (0.9, 1.1, 0.9), VIOLET, 3, 12)
    return s, ram


def chime():
    """Trail marker: a small horn for a hand bell, with gold collars and crystal at its foot."""
    s = Shape()
    knots = np.array([(0, -2, 0), (-1.2, 3, 0), (-1.4, 8, 0), (0, 12.4, 0), (3, 14.6, 0), (5.6, 14, 0)], float)
    t = np.linspace(0, 5, 16)
    path = [tuple(np.interp(v, range(6), knots[:, a]) for a in range(3)) for v in t]
    path = [path[0]] + [tuple(np.mean([path[k - 1], path[k], path[k + 1]], 0)) for k in range(1, 15)] + [path[-1]]
    radii = [1.55 - 1.25 * (v / 5) ** 1.2 for v in t]
    tube(s, path, [r * (1.06 if k % 2 else 0.97) for k, r in enumerate(radii)], lambda i, k: mix(IVORY if i % 2 else IVORY2, MINT, 0.4 if i < 4 and k % 3 == 0 else 0), 9)
    for i in (5, 11):
        tube(s, path[i:i + 2], [radii[i] * 1.22, radii[i + 1] * 1.22], GOLD if i == 5 else GOLD2, 9)
    s.cylinder((5.2, 13.5, 0), 0.16, 0.7, GOLD2, 6)
    for k in range(7):
        a, r = k * 2.4, 1.9 + 0.5 * (k % 3)
        s.rock((math.cos(a) * r, 0.1, math.sin(a) * r), (2.4 - k * 0.15, 2.0 - k * 0.12, 2.1), (STONE, STONE2, mix(STONE, IVORY2, 0.3))[k % 3], 5 + k, 13)
    for k, (x, z, h) in enumerate(((1.7, 1.5, 3.2), (2.5, 1.0, 2.1), (1.2, 2.3, 1.7))):
        tube(s, [(x, -0.6, z), (x + 0.2 * h, h * 0.72, z + 0.1 * h), (x + 0.27 * h, h, z + 0.13 * h)], [0.42 - k * 0.06, 0.38 - k * 0.06, 0.03], mix(VIOLET, STONE, 0.25 + 0.12 * k), 6)
    return s


def fallen():
    """An older bell, cracked and sunk in the turf. Also the crystal that grew through it, and its lit hearts."""
    s, b, gems, core = Shape(), bell(13, 25, 20, (0x94703F, 0x86633A, 0x5E4527), 0xA48F4C, None, 9, 1), Shape(), Shape()
    for a, y0, y1, w in ((0.5, -0.38, -1.0, 0.075), (0.72, -0.64, -0.86, 0.045), (2.6, -0.5, -1.0, 0.07)):  # cracks, dark wedges let into the skin
        for k in range(4):
            p = []
            for e in (0, 1):
                y = y0 + (y1 - y0) * (k + e) / 4
                q, t = float(np.interp(-y, (0.28, 0.47, 0.74, 0.9, 1.0), (0.56, 0.625, 0.75, 0.93, 1.03))) * 13, a + 0.07 * math.sin((k + e) * 2.6)
                for o in (-w, w):
                    p += [(math.cos(t + o * (0.3 + (k + e) / 5)) * (q + z), y * 25, math.sin(t + o * (0.3 + (k + e) / 5)) * (q + z)) for z in (-0.5, 0.14)]
            b.hull(p, 0x2A2018)
    b.verts = [tuple(p) for p in Shape._set(b.verts, (0, 13, 11), 25, 74, 0)]
    pick, v = np.random.default_rng(4), np.array(b.verts)
    for k, f in enumerate(b.faces):  # moss where rain sits
        n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
        if n[1] > 0.55 * np.linalg.norm(n) and pick.uniform() < 0.6 and b.colors[k] != 0x2A2018:
            b.colors[k] = MINT if pick.uniform() < 0.6 else MINT2
    s.add(b)
    for k, (x, z, h) in enumerate(((3, -14, 9), (6, -11, 13), (0, -11, 6), (9, -15, 6), (-9, -8, 5), (4.6, -16.5, 4), (-6.8, -10, 3.4))):
        lean, r = (k % 5 - 2) * 0.6, 1.5 - k * 0.12
        tip = (x + 1.6 * lean, h + 1.6, z - 1.7)
        tube(gems, [(x, -2, z), (x + 1.25 * lean, h * 0.8, z - 1.2), tip], [r * 0.85, r, 0.05], lambda i, q, k=k: mix((VIOLET, VIOLET2)[(q + k) % 2], STONE, 0.18 + 0.1 * (q % 3)), 6)
        if k < 5:
            core.hull([(tip[0] + a, tip[1] + 0.9 + y, tip[2] + c) for a, y, c in ((0.45, 0, 0), (-0.45, 0, 0), (0, 0, 0.45), (0, 0, -0.45), (0, 0.8, 0), (0, -0.8, 0))], 0x9A6BE0)
    for k in range(15):
        a, r = k * 2.4, 12 + 2.5 * (k % 3)
        s.rock((math.cos(a) * r, -0.2, math.sin(a) * r * 0.9 - 2), (5.4 - k % 4, 3.6 - k % 3 * 0.8, 4.8 - k % 4), (STONE, STONE2, mix(STONE2, MINT, 0.5), mix(STONE, SOIL, 0.4))[k % 4], 70 + k, 15)
    return s, gems, core


def lantern():
    """Squat waystone with a lit heart, open on four sides."""
    s, lit = Shape(), Shape()
    pavers(s, 0.2, 2.9, 7, (STONE, STONE2), -0.2, 0.7, seed=3)
    s.box((0, 2.2, 0), (3, 4, 3), IVORY2, top=0.84).box((0, 4.3, 0), (3.1, 0.5, 3.1), GOLD2).box((0, 1.0, 0), (3.3, 0.7, 3.3), STONE)
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 1.05, 5.6, z * 1.05), (0.55, 2.3, 0.55), IVORY)
        for yaw in (0, 90):
            part = Shape().hull([(q, y, x * 1.52) for q, y in ((0, 3.6), (0.5, 2.8), (-0.5, 2.8), (0, 1.8))] + [(0, 2.8, x * 1.2)], VIOLET2)
            s.add(part, yaw=yaw)
    loft(s, [ring(q, y, 8, 0.5) for q, y in ((2.5, 6.6), (2.7, 6.9), (1.7, 7.7), (0.9, 8.1), (0.5, 8.9))], lambda i, k: (GOLD2, 0x3F8276, 0x35705F, GOLD)[i] if k % 2 or i in (0, 3) else mix(0x3F8276, IVORY2, 0.12))
    s.rock((0, 9.2, 0), (0.9, 1.1, 0.9), GOLD, 3, 12)
    loft(lit, [ring(q, y, 8) for q, y in ((0.3, 4.6), (0.75, 5.1), (0.75, 5.8), (0.3, 6.5))], LAMP)
    return s, lit


def ribbon():
    """Long votive cloth tied to a beam. Origin at the knot."""
    s = Shape().box((0, -0.3, 0), (1.5, 0.9, 1.1), GOLD2)
    for k, (w, long, c) in enumerate(((1.5, 17, 0x3F8276), (1.1, 13, 0xB0964F), (0.9, 15, 0x4A5A94))):
        rows = [((k - 1) * 0.9 + 0.35 * math.sin(j * 1.1 + k), -0.5 - long * j / 8, 0.5 * math.sin(j * 0.9 + 2 * k)) for j in range(9)]
        loft(s, [[(x + a * w / 2 * (1 if j < 8 else 0.3), y, z + b * 0.09 + k * 0.2 - 0.2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for j, (x, y, z) in enumerate(rows)], lambda i, q, c=c: mix(c, IVORY, 0.35 if i in (1, 6) else 0.05 * (i % 2)))
    return s


def hover_stone(seed=0):
    """Broken cloudstone adrift: turf on top, a gold seam, roots under."""
    s, n = Shape(), 11
    pick = np.random.default_rng(seed)
    wob = pick.uniform(0.8, 1.15, (7, n))
    form = ((0.5, 1.15), (0.92, 0.9), (1.0, 0.45), (0.94, 0.05), (0.72, -0.9), (0.42, -2.0), (0.1, -3.1))
    loft(s, [[(math.cos(2 * math.pi * k / n) * 4 * q * wob[i, k], y * (1 + 0.14 * (wob[i, k] - 1) * 4) * 1.6, math.sin(2 * math.pi * k / n) * 3.4 * q * wob[i, k]) for k in range(n)] for i, (q, y) in enumerate(form)],
         lambda i, k: (MINT2, MINT, SOIL, STONE, STONE2, mix(STONE2, 0x303848, 0.3))[i] if (i + k) % 4 else (MINT, mix(MINT, SOIL, 0.4), GOLD2, mix(STONE, IVORY2, 0.2), STONE, STONE2)[i])
    for k in range(5):
        a, r = k * 1.3 + seed, 2.2
        x, z = math.cos(a) * r, math.sin(a) * r * 0.8
        tube(s, [(x, -0.6, z), (x * 1.05, -3.0 - k % 2, z * 1.1), (x * 0.8 + 0.4, -5.0 - k % 3, z * 0.7)], [0.2, 0.14, 0.03], 0x6B5A3A, 4)
    for k in range(9):
        a, r = k * 2.4 + 1, 0.8 + 0.28 * k
        x, z, h = math.cos(a) * r, math.sin(a) * r * 0.8, 1.3 + 0.4 * (k % 3)
        s.hull([(x - 0.2, 1.1, z), (x + 0.15, 1.1, z + 0.2), (x + 0.1, 1.1, z - 0.2), (x + math.cos(a) * 0.6, 1.5 + h, z + math.sin(a) * 0.5)], (MINT2, 0x86BE9C, MINT)[k % 3])
    return s


def nook(seed, stones, tufts, blooms=0, tones=(STONE, STONE2), bloom=0x626E9A):
    """Something for a wall or a step to stand behind: a low turf mound, half-sunk stones, grass, a few bellflowers. Faces +Z, 5-6 wide."""
    s, pick = Shape(), np.random.default_rng(seed)
    for k in range(2):  # mound, in the ground's own tone
        x, w = (k - 0.5) * 2.6, 4.6 - k
        s.hull([(x + math.cos(a) * w / 2 * q, y, 0.4 + math.sin(a) * w * 0.36 * q) for y, q in ((-1.4, 1.1), (0.05, 0.95), (0.5 - 0.15 * k, 0.45)) for a in np.arange(7) * 0.898 + k], mix(MINT, SOIL, 0.12 + 0.12 * k))
    for k in range(stones):
        x, z, w = (k - (stones - 1) / 2) * 1.7 + pick.uniform(-0.3, 0.3), pick.uniform(0.1, 1.3), pick.uniform(1.3, 2.5)
        s.rock((x, 0.15, z), (w * 1.2, w, w), mix(tones[k % len(tones)], MINT, 0.18 * (k % 2)), seed * 10 + k, 13)
    for k in range(tufts * 5):
        a, r = k * 2.4, (k % tufts - (tufts - 1) / 2) * 1.5
        x, z, h = r + math.cos(a) * 0.45, 1.0 + math.sin(a) * 0.45, pick.uniform(1.0, 2.1)
        c, d = math.cos(a) * h * 0.42, math.sin(a) * h * 0.42
        s.hull([(x - 0.17, -0.3, z - 0.1), (x + 0.17, -0.3, z - 0.1), (x, -0.3, z + 0.16), (x + c, h, z + d)], (MINT, MINT2, 0x5CA180, 0x37705A)[k % 4])
    for k in range(blooms):
        x, z, h = (k - (blooms - 1) / 2) * 1.5 + 0.4, 0.8 + 0.4 * (k % 2), 1.9 + 0.5 * (k % 2)
        tube(s, [(x, -0.3, z), (x + 0.1, h * 0.8, z + 0.2), (x + 0.3, h, z + 0.6)], [0.09, 0.08, 0.06], 0x4F8373, 3)
        s.cylinder((x + 0.3, h - 0.75, z + 0.7), 0.42, 0.8, bloom, 6, 0.14)
    return s


def motes(spread, tall, count, seed):
    """Loose specks of warm light, for code to drift; sparks come from the effect."""
    s, pick = Shape(), np.random.default_rng(seed)
    for k in range(count):
        a, r, q = pick.uniform(0, 6.28), spread * math.sqrt(pick.uniform(0.05, 1)), pick.uniform(0.14, 0.3)
        p = np.array((math.cos(a) * r, pick.uniform(0, tall), math.sin(a) * r))
        s.hull([p + np.array(o) * q for o in ((1, 0, 0), (-1, 0, 0), (0, 1.3, 0), (0, -1.3, 0), (0, 0, 1), (0, 0, -1))], (LAMP, 0xFFE4AE, 0xFFD58A)[k % 3])
    return s


def main():
    kit = Set("landmark_hanging_bells")
    # The pass runs west to east: the great horns stand across it, a lesser pair on either side and further on.
    for size, tall, wide, thick, hang, r, h, floor in (("GREAT", 172, 52, 11, 106, 25, 50, 30), ("SMALL", 108, 32, 7.5, 68, 15, 30, 19)):
        frame, runes = horns(tall, wide, thick, hang)
        kit.mesh(f"HB_HORNS_{size}", frame, seat="free")
        kit.mesh(f"HB_RUNES_{size}_GLOW", runes, solid=False, anim="Pulse", effect="Glow", emit=(0, hang * 0.5, 0))
        kit.mesh(f"HB_BELL_{size}", bell(r, h, 24 if size == "GREAT" else 20, gem=mix(VIOLET, STONE, 0.25)), solid=False, anim="Sway")
        kit.mesh(f"HB_CLAPPER_{size}", clapper(r, h), solid=False, anim="Sway", pivot=(0, -0.22 * h, 0))
        steps, seal = dais(floor)
        kit.mesh(f"HB_DAIS_{size}", steps, seat="plot")
        kit.mesh(f"HB_SEAL_{size}_GLOW", seal, solid=False, anim="Pulse", effect="Motes", emit=(0, 6, 0))
        kit.fit(f"HB_HORNS_{size}", f"HB_RUNES_{size}_GLOW")
        for part in ("BELL", "CLAPPER"):
            kit.fit(f"HB_HORNS_{size}", f"HB_{part}_{size}", (0, hang - thick * 0.6, 0))
        kit.fit(f"HB_DAIS_{size}", f"HB_SEAL_{size}_GLOW")
    kit.mesh("HB_RIBBON", ribbon(), solid=False, anim="Sway")
    for x, scale in ((-20.5, 1.2), (20.5, 1.0)):
        kit.fit("HB_HORNS_GREAT", "HB_RIBBON", (x, 102.6, 0), scale=scale)
    kit.fit("HB_HORNS_SMALL", "HB_RIBBON", (-12.5, 65.7, 0), scale=0.75)
    kit.mesh("HB_BELL_HAND", bell(1.7, 3.6, 12, gem=None), solid=False, anim="Sway")
    kit.mesh("HB_CLAPPER_HAND", clapper(1.7, 3.6), solid=False, anim="Sway", pivot=(0, -0.8, 0))
    frame, ram = striker()
    kit.mesh("HB_STRIKER", frame, seat="plot")
    kit.mesh("HB_STRIKER_RAM", ram, solid=False, anim="Sway")
    kit.fit("HB_STRIKER", "HB_STRIKER_RAM", (0, 14, 0))
    kit.mesh("HB_CHIME", chime())
    for part in ("BELL", "CLAPPER"):
        kit.fit("HB_STRIKER", f"HB_{part}_HAND", (13.4, 13.8, 0), scale=2.0)
        kit.fit("HB_CHIME", f"HB_{part}_HAND", (5.2, 13.6, 0))
    old, gems, core = fallen()
    kit.mesh("HB_FALLEN", old, seat="free")
    kit.mesh("HB_FALLEN_CRYSTAL", gems, anim="Pulse")
    kit.mesh("HB_FALLEN_HEARTS_GLOW", core, solid=False, anim="Float", effect="Motes")
    kit.fit("HB_FALLEN", "HB_FALLEN_CRYSTAL")
    kit.fit("HB_FALLEN", "HB_FALLEN_HEARTS_GLOW")
    kit.mesh("HB_NOOK_STONES", nook(4, 4, 2))
    kit.mesh("HB_NOOK_TURF", nook(5, 1, 4, 2), solid=False)
    for k, name in enumerate("ABC"):  # heaped round the horns' feet, each on the ground where it lies
        kit.mesh(f"HB_ROCK_{name}", Shape().rock((0, 0.8, 0), (9, 7.5 + k, 8), (STONE, mix(STONE, IVORY2, 0.25), mix(STONE2, MINT, 0.4))[k], 40 + k, 26).rock((4, 0, 2.4), (4.4, 3.6, 4), STONE2, 50 + k, 16), seat="free")
    stand, lit = lantern()
    kit.mesh("HB_LANTERN", stand)
    kit.mesh("HB_LANTERN_GLOW", lit, solid=False, anim="Flicker", effect="Lamp")
    kit.fit("HB_LANTERN", "HB_LANTERN_GLOW")
    kit.mesh("HB_HOVERSTONE_A", hover_stone(1), anim="Hover")
    kit.mesh("HB_HOVERSTONE_B", hover_stone(6), anim="Tumble")
    kit.mesh("HB_MOTES_GLOW", motes(26, 30, 26, 5), solid=False, anim="Drift", effect="Motes", emit=(0, 14, 0))
    for size, x, z, yaw, scale in (("GREAT", 0, 0, 90, 1.14), ("SMALL", 80, -66, 62, 1.1), ("SMALL", 96, 62, 118, 0.9)):
        floor = kit.place(f"HB_HORNS_{size}", X + x, Z + z, yaw, scale=scale)[1]
        kit.place(f"HB_DAIS_{size}", X + x, Z + z, yaw, sink=-0.5, scale=scale)
        wide, thick = (52, 11) if size == "GREAT" else (32, 7.5)
        for d in (-1, 1):
            foot = turn((d * wide * scale, 0, 0), yaw)
            for k in range(8):
                t, far, big = k * 2.4 + d, thick * scale * (1.12 + 0.3 * (k % 3)), thick / 9 * (1.0 - 0.22 * (k % 3))
                kit.place(f"HB_ROCK_{'ABC'[k % 3]}", X + x + foot[0] + math.cos(t) * far, Z + z + foot[2] + math.sin(t) * far, k * 73, sink=0.6, scale=round(big, 2))
        for k in range(7):  # the step is half lost in turf, except where the pass goes over it
            a, r = math.radians(yaw + 90 + (k - 3) * 21 + 180 * (k % 2)), (30 if size == "GREAT" else 19) * scale + 0.4
            u, v = X + x + math.sin(a) * r, Z + z + math.cos(a) * r
            kit.place(f"HB_NOOK_{('STONES', 'TURF')[k // 2 % 2]}", u, v, math.degrees(a), sink=0.1, scale=1.0 + 0.12 * (k % 3))
        kit.place("HB_MOTES_GLOW", X + x, Z + z, yaw, y=floor + 5, scale=scale if size == "GREAT" else scale * 0.7)
    kit.place("HB_STRIKER", X - 57, Z + 8, 0)
    kit.place("HB_FALLEN", X - 26, Z + 84, 40, sink=1)
    for k, (x, z, yaw) in enumerate(((-114, -300, 0), (-142, -232, 180), (-114, -168, 0), (-142, -104, 180), (-114, -44, 20), (-74, -30, -60), (-74, 30, 60))):
        kit.place("HB_CHIME", X + x, Z + z, yaw, sink=0.3, scale=1 if k < 5 else 1.25)
    for x, z in ((-40, -24), (-40, 26), (40, -22), (40, 22)):
        kit.place("HB_LANTERN", X + x, Z + z, 0 if z < 0 else 180, sink=0.2)
    floor = ground(X, Z)
    for k, (x, y, z, scale) in enumerate(((-16, 178, 34, 1.7), (10, 196, -30, 1.3), (-6, 212, 14, 0.9), (22, 150, 50, 1.1), (-24, 140, -56, 1.5), (74, 128, -30, 1.2), (102, 116, 34, 1.0), (30, 92, -78, 0.8))):
        kit.place(f"HB_HOVERSTONE_{'AB'[k % 2]}", X + x, Z + z, k * 77, y=floor + y, scale=scale)
    kit.view("far", (X - 620, ground(X - 620, Z + 300) + 9, Z + 300), (X, floor + 90, Z))
    kit.view("near", (X - 150, ground(X - 150, Z - 8) + 7, Z - 8), (X, floor + 80, Z))
    kit.view("side", (X - 80, ground(X - 80, Z - 96) + 22, Z - 96), (X + 20, floor + 66, Z))
    kit.view("close", (X - 64, floor + 8, Z + 44), (X - 6, floor + 34, Z))
    kit.view("under", (X - 38, floor + 6, Z - 6), (X + 6, floor + 34, Z + 4))
    kit.view("small_dais", (X + 128, ground(X + 128, Z - 104) + 6, Z - 104), (X + 80, ground(X + 80, Z - 66) + 8, Z - 66))
    kit.view("ram", (X - 62, ground(X - 62, Z + 30) + 6, Z + 30), (X - 52, floor + 8, Z + 6))
    kit.view("old", (X - 52, ground(X - 52, Z + 62) + 6, Z + 62), (X - 26, floor + 9, Z + 84))
    kit.free("HB_HOVERSTONE_A", "HB_HOVERSTONE_B", "HB_MOTES_GLOW")
    kit.finish()


if __name__ == "__main__":
    main()
