"""The ground outside Wayhaven's lower wall: what a city leaves round itself.

A planted bank lies against the foot of the wall, a path that the watch has worn goes round it, and every gate has a proper approach with lamps, a
sentry's box and somewhere to tie a horse. Beside the gates people grow and store things: a kitchen garden, an orchard, a hay meadow, and a camp of
traders who came too late to be let in. Positions follow continent/wayhaven.json; the four plots (PLOTS) stand on the flattest ground there is.

A ring of called stones stands outside the path, all the way round. Somebody drew them up out of the ground: they keep one distance, they lean one way,
they grow towards every gate, and here and there the head of one has not come down again.

Everything is sized for a 5-stud player.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape, ground, turn
import castle_hill as hill  # prop_tools puts the continent folder on the path
import city_wayhaven_streets as streets
import city_wayhaven_walls as walls
import townhouse as th
from fittings import (BRASS, IRON, OAK, OAK_DARK, OAK_LIGHT, barrel, basket, block, bucket, crate, logs, pieces, put, sack, shade,
                      stool, tone, turned)
from sculpt_tools import mix
from city_wayhaven_trades import wheel_of_wood

EARTH, GRASS, GRASS_DRY, MOSS, FIELD_STONE = 0x7A6450, 0x5C7A3F, 0x8A8F55, 0x66794A, 0x99929F
STRAW, CLOTHS = 0xCDAF66, (0x9C4A5E, 0x3F7480, 0x5C4A84)
BANK = (6.6, 13.4)  # studs out from the middle of the wall
PATH, PATH_HALF = 22.0, 2.9
CALLED_STONE = (0x8E8798, 0x9A93A3)
CALLED, CALLED_STEP = 34.0, 11  # the ring of stones: studs out from the wall, and a stone at every so many points of line_of_wall()
def _field(angle, r=372):
    """A field inside the wall, at the castle's side: its place, and the yaw that turns its front to the ring road."""
    p = hill.spot(hill.HILL, r, angle)
    return tuple(p), math.degrees(math.atan2(*(p - hill.HILL)))


PLOTS = dict(garden=((-676, 1128), 70), grove=((-755, 923), 110), orchard=_field(-84), meadow=_field(84), camp=((-751, 424), -120))
rng = np.random.default_rng(58)
# How plants look where the castle has got into the ground, a concept the owner has not decided: leaf, leaf in the light, heart of a bush, fruit, bark.
# TOUCHED = False takes all of it away again: green trees and beds everywhere, no blades.
TOUCHED = True
LOOKS = dict(green=(0x44683A, 0x9DB35E, 0x3C5A34, 0xB5443A, 0x6B574A), turning=(0x4A5F52, 0x98A48C, 0x3F5048, None, 0x64554D),
             dusk=(0x544B78, 0xADA2CC, 0x3F3960, 0xDDD4EA, 0x5A5060))


# ---------------------------------------------------------------- against the wall
def line_of_wall():
    """(place, way out, is there a wall) along the middle of the wall that goes round everything, every 3 studs."""
    ring = np.r_[hill.OUTLINE, hill.OUTLINE[:1]]
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(ring, axis=0).T))]
    line = np.array([[np.interp(t, far, ring[:, k]) for k in (0, 1)] for t in np.arange(0, far[-1] - 1.5, 3.0)])
    along = np.roll(line, -4, 0) - np.roll(line, 4, 0)
    out = np.c_[along[:, 1], -along[:, 0]] / np.hypot(*along.T)[:, None]
    out *= -1 if hill.in_town(*(line[0] + out[0] * 5)) > 0 else 1
    known = np.array([w["at"] for w in streets.PLAN["walls"] if w["wall"] == "lower wall"])
    return [(p, n, np.hypot(*(known - p).T).min() < 14) for p, n in zip(line, out)]


def built(p):
    """Studs from each point to the nearest thing that is built: house, wall, tower, the bridge fort with its stair, a stair out of the chasm."""
    def along(a, b, half):
        a, b = np.array(a, float), np.array(b, float)
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        return np.hypot(*(p - a - t[:, None] * (b - a)).T) - half
    out = np.minimum(np.hypot(*(p - hill.FORT).T) - hill.FORT_R - 14, along(hill.STAIR + (hill.STAIR - hill.FORT) * 0.08, hill.FORT, 27))
    for a, b in (((92, 1081), (157, 1121)), ((-298, 1413), (-268, 1483)), ((-268, 1483), (-298, 1492)), ((157, 1121), (143, 1074))):  # WD_CHASM_STAIR_WEST and _EAST
        out = np.minimum(out, along(a, b, 11))
    for r in streets.PLAN["rows"]:
        t, d = math.radians(r["yaw"]), p - np.array(r["at"])
        a, b = np.abs(d[:, 0] * math.cos(t) - d[:, 1] * math.sin(t)) - r["wide"] / 2, np.abs(d[:, 0] * math.sin(t) + d[:, 1] * math.cos(t)) - r["deep"] / 2 - 10  # and its steps, front and back
        out = np.minimum(out, np.hypot(np.maximum(a, 0), np.maximum(b, 0)))
    for w in streets.PLAN["walls"]:
        t = math.radians(w["yaw"])
        half = np.array((math.cos(t), -math.sin(t))) * w["long"] / 2
        out = np.minimum(out, along(w["at"] - half, w["at"] + half, 4.6))
    for w in [*streets.PLAN["towers"], *(dict(at=np.array(g["at"]) + np.array((math.cos(math.radians(g["yaw"])), -math.sin(math.radians(g["yaw"])))) * side * (g["wide"] / 2 + 6))
                                          for g in streets.PLAN["gates"] if g["name"] != "Upper gate" for side in (-1, 1))]:
        out = np.minimum(out, np.hypot(*(p - np.array(w["at"])).T) - 17)
    return out


def strips(inner, outer, rows, rise, color, line, keep, wobble=0.0):
    """A band that follows the wall, in runs of joined quads. rise(t, x) is its height over the land across it (t from 0 to 1)."""
    cells = {}
    q = np.random.default_rng(3)
    phase = q.uniform(0, 6.28, 3)
    grid = []
    for k, (o, out, ok) in enumerate(line):
        side = wobble * (math.sin(k * 0.19 + phase[0]) + 0.6 * math.sin(k * 0.071 + phase[1]))
        wide = 1 + 0.16 * math.sin(k * 0.33 + phase[2]) + q.uniform(-0.05, 0.05)
        mid, half = (inner + outer) / 2, (outer - inner) / 2 * wide
        row = []
        for t in np.linspace(0, 1, rows + 1):
            p = o + out * (side + mid + (t * 2 - 1) * half)
            row.append((p[0], ground(*p) + rise(t, k * 3) if ok else 0, p[1]))
        grid.append((row, ok and keep(o + out * (side + mid))))
    n = len(grid)
    for k in range(n):
        (a, ok), (b, ok2) = grid[k], grid[(k + 1) % n]
        if not (ok and ok2):
            continue
        s = cells.setdefault((int(a[0][0] // 96), int(a[0][2] // 96)), Shape())
        for i in range(rows):
            pts = [a[i], b[i], b[i + 1], a[i + 1]]
            u, v = np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])
            c = color(i / max(rows - 1, 1), k)
            s.poly(pts, [(0, 1, 2), (0, 2, 3)] if np.cross(u, v)[1] > 0 else [(2, 1, 0), (3, 2, 0)], [c, shade(c, 0.97)])
    return cells


def clump(seed, high=2.0, wide=2.6, blooms=8):
    """A bush of modelled leaves, for the foot of a wall."""
    v, q = Shape(), np.random.default_rng(seed)
    v.rock((0, high * 0.38, 0), (wide * 0.95, high * 0.85, wide * 0.85), 0x3B5232, seed, 16)
    for k in range(90 + blooms):
        n = q.normal(size=3)
        n[1] = abs(n[1])
        n /= np.linalg.norm(n)
        o = n * (wide / 2, high * 0.92, wide / 2) * q.uniform(0.82, 1.08)
        a = np.cross(n, q.normal(size=3))
        a /= np.linalg.norm(a)
        b = np.cross(n, a) + n * q.uniform(0, 0.8)
        r = q.uniform(0.24, 0.4)
        if k < 90:
            c = mix(0x46663A, 0x8FA65A, np.clip(0.2 + 0.7 * n[1] + q.uniform(-0.2, 0.2), 0, 1))
            v.poly([o - a * r, o - b * r * 0.45, o + a * r, o + b * r * 0.45], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.9), shade(c, 0.75), shade(c, 0.7)])
        else:
            c = (0xD9CBE4, 0xC790B4, 0xE2C98A)[seed % 3]
            o = o + n * 0.12
            v.poly([o, *[o + (a * math.cos(t) + b * math.sin(t)) * r * 0.55 for t in np.arange(5) * 1.2566]], [(0, i, i % 5 + 1) for i in range(1, 6)] + [(0, i % 5 + 1, i) for i in range(1, 6)], c)
    return v


def blades(seed):
    """Grass the castle has got into: broad, sharp blades in a tight clump, dark at the foot and pale at the tip."""
    v, q = Shape(), np.random.default_rng(seed)
    for k in range(15):
        a = k * 2.4 + q.uniform(-0.3, 0.3)
        r, tall = 0.16 + 0.12 * math.sqrt(k), 3.3 * (1 - k / 15) ** 0.7 * q.uniform(0.85, 1.1) + 0.9
        d, lean, w = np.array((math.sin(a), 0, math.cos(a))), (0.12 + 0.05 * k) * tall * 0.55, q.uniform(0.13, 0.2)
        s_ = np.array((d[2], 0, -d[0]))
        cut = [d * (r + lean * t ** 1.7) + np.array((0, tall * t, 0)) for t in (0, 0.45, 0.78, 1)]
        for (p, a_), (o, b), (low, high) in zip(zip(cut, (0.7, 1, 0.62)), zip(cut[1:], (1, 0.62, 0)), ((0x2B2347, 0x43366F), (0x43366F, 0x6A53A6), (0x6A53A6, 0xB39BE0))):
            c = tone(mix(low, high, 0.5), 0.06)
            for side in (-1, 1):  # two halves with a fold between them, seen from both sides
                e = [p + d * 0.07, p + s_ * w * a_ * side, o + s_ * w * b * side, o + d * 0.07 * (b > 0)]
                f = shade(c, 1.08 if side > 0 else 0.84)
                v.poly(e, [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [f] * 4)
    return v


def turf(seed, tones=(0x4A4470, 0x8A80B2)):
    """A low mat of short grass, 7 studs across and hardly over the ankle, thinning out at its edge. One leaf is one triangle."""
    v, q = Shape(), np.random.default_rng(seed)
    knots = q.normal(0, 1.25, (9, 2))
    for k in range(46):
        x, z = knots[k % 9] + q.normal(0, 0.42, 2)
        tall, a = q.uniform(0.45, 1.05) * (1.15 - 0.12 * math.hypot(x, z)), q.uniform(0, math.pi)
        s_, lean = np.array((math.cos(a), math.sin(a))) * q.uniform(0.09, 0.15), q.normal(0, 0.22, 2)
        c = mix(*tones, q.random())
        v.poly([(x - s_[0], 0, z - s_[1]), (x + s_[0], 0, z + s_[1]), (x + lean[0], tall, z + lean[1])], [(0, 1, 2), (2, 1, 0)], [c, shade(c, 0.86)])
    return v


def tuft(seed, low=GRASS, high=GRASS_DRY):
    """Long grass that nobody cuts."""
    v, q = Shape(), np.random.default_rng(seed)
    for k in range(26):
        a, r = q.uniform(0, 6.28), 0.7 * math.sqrt(q.random())
        x, z, tall, lean = math.sin(a) * r, math.cos(a) * r, q.uniform(0.9, 2.1), q.uniform(0.15, 0.7)
        w, d = q.uniform(0.05, 0.09), np.array((math.sin(a), math.cos(a)))
        s_ = np.array((d[1], -d[0])) * w
        c = mix(low, high, q.random())
        p = [(x - s_[0], 0, z - s_[1]), (x + s_[0], 0, z + s_[1]), (x + d[0] * lean * 0.4 + s_[0] * 0.8, tall * 0.6, z + d[1] * lean * 0.4 + s_[1] * 0.8), (x + d[0] * lean * 0.4 - s_[0] * 0.8, tall * 0.6, z + d[1] * lean * 0.4 - s_[1] * 0.8), (x + d[0] * lean, tall, z + d[1] * lean)]
        v.poly(p, [(0, 1, 2, 3), (3, 2, 4), (3, 2, 1, 0), (4, 2, 3)], [shade(c, 0.85), c, shade(c, 0.8), shade(c, 0.9)])
    return v


def called(tall, wide, seed, free=False):
    """A stone drawn up out of the ground: it bends towards +x and turns as it rises, and the ground it broke stands open round its foot like a
    crown. When free its head hangs over the rest, and what holds it shows in the gap (the second shape)."""
    s, g, q = Shape(), Shape(), np.random.default_rng(seed)
    beds = 5
    cut = [-3.0, *(tall * t for t in (0.17, 0.36, 0.56, 0.76))]

    def rim(y, grow=1.0):
        t = max(y, 0) / tall
        r, turn_, x = wide / 2 * (1.1 - 0.5 * t) * grow, 0.5 + 0.8 * t, 0.36 * tall * t ** 1.8
        return [(x + math.cos(a + turn_) * r, y + 0.26 * math.cos(a + turn_) * r * min(t * 3, 1), math.sin(a + turn_) * r * 0.72) for a in np.arange(5) * 2 * math.pi / 5]
    for n in range(beds):
        up = 1.5 if free and n == beds - 1 else 0
        color = shade(CALLED_STONE[n % 2], q.uniform(0.94, 1.04) + 0.05 * n)
        low = [(x, y + up, z) for x, y, z in rim(cut[n] + 0.05, 1.05 if n else 1)]
        if n < beds - 1:
            s.hull(low + rim(cut[n + 1] - 0.05, 0.97), color)
        else:
            s.hull(low + [(0.36 * tall + 0.5, tall + up, 0)], color)
    if free:
        x, y, _ = np.mean(rim(cut[-1]), 0)
        g.hull([(x + math.cos(a) * wide * 0.17, y + 0.8, math.sin(a) * wide * 0.17) for a in np.arange(5) * 1.2566] + [(x, y + 0.02, 0), (x + 0.2, y + 1.7, 0)], walls.LIGHT)
    for n in range(8):  # the broken ground, pushed up and out
        a = n * math.pi / 4 + 0.2
        d, w = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        r0, r1, high = wide * 0.5, wide * (0.98 + 0.12 * (n % 2)), (0.95 + 0.5 * (n % 2)) * wide / 4
        pts = lambda dy: [(*(d * r + w * b)[[0]], y + dy, *(d * r + w * b)[[1]]) for r, b, y in ((r0, -0.2 * wide, high), (r0, 0.2 * wide, high * 0.86), (r1, -0.33 * wide, -0.25), (r1, 0.33 * wide, -0.25))]  # noqa: E731, B023
        s.hull(pts(0) + pts(-0.7), tone(EARTH, 0.07)), s.hull(pts(0.1) + pts(-0.06), tone(mix(GRASS, MOSS, 0.5), 0.06))
    return s, g


def follower():
    """A small stone in the pull of a great one: the same bend, the same broken foot."""
    s = Shape()
    s.hull([(x, -0.8, z) for x in (-0.6, 0.6) for z in (-0.45, 0.45)] + [(0.05, 0.9, -0.4), (0.75, 1.0, 0), (0.0, 0.9, 0.4), (0.95, 2.1, 0)], CALLED_STONE[0])
    return s


def ivy(seed):
    """Goes up the outer face of one wall piece; z = 0 is the face, y = 0 the foot of the coping."""
    th.reseed(seed)
    v = Shape()
    for x, high in ((-2.6, 6.5), (0.4, 8.6), (2.8, 5.4)):
        th.climber(v, x, 0, 0.1, high, 2.4, 95)
    return v


# ---------------------------------------------------------------- at the gates
def sentry_box():
    """Just wide enough for one of the watch, with a tiled hat."""
    s, k = Shape(), walls.LOW_LOOK
    block(s, (0, -1.6, 0), (4.3, 1.85, 4.3), th.PLINTH, 0.1)
    for x, z, w, d in ((-1.75, 0, 0.35, 3.6), (1.75, 0, 0.35, 3.6), (0, -1.75, 3.6, 0.35)):
        for i in range(6 if d > 1 or w > 1 else 1):
            n = 5
            for j in range(n):
                q = -1.6 + 3.2 * (j + 0.5) / n
                if i == 0:
                    block(s, (x if d > 1 else q, 0.25, q if d > 1 else z), (w if d > 1 else 0.62, 7.2, 0.62 if d > 1 else d), tone(0x4A5578, 0.07), 0.04)
    for x in (-1.75, 1.75):
        for z in (-1.75, 1.75):
            block(s, (x, 0.25, z), (0.5, 7.5, 0.5), OAK_DARK, 0.06)
    for y in (0.3, 7.3):
        block(s, (0, y, -1.95), (4.0, 0.4, 0.16), BRASS, 0.04)
    block(s, (0, 7.45, 0), (4.5, 0.4, 4.5), OAK_DARK, 0.06)
    body = Shape()
    th.cone(s, body, (0, 7.85, 0), 3.5, 4.6, k, 8, 0.3, 0.8)
    block(s, (0, 2.1, -1.35), (2.8, 0.25, 0.9), OAK, 0.04)
    return s.add(body)


def notice_board():
    s = Shape()
    for x in (-2.5, 2.5):
        block(s, (x, -1.2, 0), (0.42, 8.0, 0.42), OAK_DARK, 0.07)
    for k in range(6):
        block(s, (0, 2.6 + k * 0.62, 0), (4.8, 0.6, 0.2), tone(OAK, 0.08), 0.03)
    for side in (-1, 1):  # a little roof
        for k in range(8):
            block(s, (-2.8 + 0.8 * k, 6.75 - 0.0, side * 0.62), (0.78, 0.12, 1.5), tone(th.INDIGOS[k % len(th.INDIGOS)], 0.06), 0.03, 0, side * 34)
    q = np.random.default_rng(6)
    for side in (1, -1):
        one = Shape()
        for x, y, w, h in ((-1.6, 4.3, 1.1, 1.5), (-0.3, 3.4, 1.0, 1.3), (0.2, 4.9, 1.2, 0.9), (1.5, 3.6, 1.2, 1.7), (1.4, 5.4, 0.8, 0.6), (-1.5, 3.1, 0.9, 0.8)):
            t = q.uniform(-0.12, 0.12)
            pts = [(x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t)) for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            th.tablet(one, pts, 0.1, 0.05, tone(0xE6DCC0, 0.06), 0.02)
            for j in range(3):
                th.slip(one, x - w * 0.32, x + w * (0.3 - 0.1 * (j == 2)), y + h * (0.22 - 0.2 * j) - 0.03, y + h * (0.22 - 0.2 * j) + 0.03, 0.15, 0.02, 0x6B5A4A, 0.005)
        put(s, one, (0, 0, 0), 0 if side > 0 else 180)
    return s


def hitching():
    """A rail to tie a horse to, and the stone trough in front of it."""
    s = Shape()
    for x in (-4, 0, 4):
        block(s, (x, -1.2, 0), (0.5, 4.8, 0.5), OAK_DARK, 0.08)
    th.pole(s, (-4.7, 3.3, 0), (4.7, 3.3, 0), 0.2, OAK, 8, 0.17)
    for x in (-2.2, 1.7, 2.6):  # rope ends
        turned(s, (x, 3.12, 0), [(0.27, 0), (0.3, 0.2), (0.27, 0.4)], STRAW, 8, roll=90)
        th.pole(s, (x, 3.1, 0.24), (x + 0.1, 1.9, 0.3), 0.06, STRAW, 5)
    for x, z, w, d in ((0, 1.6, 6.4, 0.45), (0, 3.4, 6.4, 0.45), (-3.0, 2.5, 0.45, 1.6), (3.0, 2.5, 0.45, 1.6)):
        block(s, (x, -0.7, z), (w, 2.4, d), tone(walls.LAID, 0.05), 0.12)
    block(s, (0, 0.2, 2.5), (5.8, 1.05, 1.5), 0x4F86A0, 0.02)
    return s


def waystone():
    """The distance to everywhere, by somebody's reckoning."""
    s = Shape()
    block(s, (0, -1.4, 0), (3.0, 1.8, 2.4), th.PLINTH, 0.14)
    s.hull([(x, y, z) for x, y, z in ((-1.1, 0.3, -0.7), (1.1, 0.3, -0.7), (-1.1, 0.3, 0.7), (1.1, 0.3, 0.7), (-0.95, 5.6, -0.5), (0.95, 5.4, -0.5), (-0.95, 5.6, 0.5), (0.95, 5.4, 0.5), (0.1, 6.7, 0))], walls.LAID)
    s.add(walls.star(1.5, (BRASS, shade(BRASS, 0.8)), 8, 0.4, 0.12, flat=False), (0, 4.6, 0.55))
    for k in range(4):
        th.slip(s, -0.7, 0.7 - 0.2 * (k % 2), 2.9 - 0.55 * k, 3.05 - 0.55 * k, 0.6, 0.05, shade(walls.LAID, 0.6), 0.02)
    return s


# ---------------------------------------------------------------- on the plots
def hurdle(long=8.0):
    """A length of split-rail fence; a post at its left end."""
    s = Shape()
    block(s, (-long / 2, -1.2, 0), (0.5, 5.0, 0.5), tone(OAK_DARK), 0.09)
    block(s, (0, -1.2, 0), (0.42, 4.5, 0.42), tone(OAK_DARK), 0.09)
    for y, tip in ((1.1, 0.12), (2.15, -0.1), (3.1, 0.06)):
        th.pole(s, (-long / 2, y + tip, 0.06), (long / 2, y - tip, -0.04), 0.19, tone(OAK_LIGHT, 0.08), 6, 0.15)
    return s


def dry_wall(long=8.0):
    """Field stones, laid without mortar, with a row set on edge along the top."""
    s, q = Shape(), np.random.default_rng(12)
    block(s, (0, -1.4, 0), (long, 3.6, 0.6), shade(FIELD_STONE, 0.55), 0.1)
    for row in range(4):
        x = -long / 2 + (0.0 if row % 2 else -0.3)
        while x < long / 2 - 0.2:
            w = q.uniform(0.9, 1.7)
            s.rock((min(x + w / 2, long / 2 - 0.3), 0.15 + row * 0.62, 0), (w * 1.3, 1.02, 2.0 - row * 0.14), tone(mix(FIELD_STONE, MOSS, q.choice((0, 0, 0.3))), 0.07), int(q.integers(999)), 26)
            x += w
    for k in range(round(long / 0.62)):
        x = -long / 2 + 0.31 + k * 0.62
        block(s, (x, 2.3, 0), (0.44, q.uniform(0.7, 1.0), 1.15), tone(FIELD_STONE, 0.08), 0.1, q.uniform(-6, 6), 0, q.uniform(4, 16))
    return s


def bed_row(kind, long=9.0):
    """One raised row of a kitchen garden: earth, and what grows in it."""
    s, v, q = Shape(), Shape(), np.random.default_rng(20 + kind)
    n = 9
    for k in range(n):
        x0, x1 = -long / 2 + long * k / n, -long / 2 + long * (k + 1) / n
        s.hull([(x, y, z) for x in (x0, x1) for y, z in ((-0.6, -0.95), (-0.6, 0.95), (0.42, -0.5), (0.5, 0.0), (0.42, 0.5))], tone(0x5D4838, 0.08))
    for k in range(6 if kind == 0 else 8 if kind == 1 else 5):
        x = -long / 2 + long * (k + 0.5) / (6 if kind == 0 else 8 if kind == 1 else 5)
        if kind == 0:  # cabbages
            v.rock((x, 0.85, 0), (0.75, 0.7, 0.75), 0xA9C08A, k, 20)
            for j in range(11):
                a, up = j * 2.4, 0.25 + 0.05 * j
                d = np.array((math.sin(a), 0, math.cos(a)))
                e = np.array((d[2], 0, -d[0]))
                o = np.array((x, 0.5, 0))
                pts = [o + d * 0.2, o + d * 0.55 + e * 0.36 + (0, up * 0.7, 0), o + d * (0.85 - 0.03 * j) + (0, up, 0), o + d * 0.55 - e * 0.36 + (0, up * 0.7, 0)]
                c = tone(mix(0x5F8A58, 0xA9C08A, j / 11), 0.05)
                v.poly(pts, [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.93), shade(c, 0.8), shade(c, 0.8)])
        elif kind == 1:  # carrots, a fan of thin leaves
            for j in range(9):
                a = q.uniform(0, 6.28)
                t = np.array((math.sin(a) * 0.5, q.uniform(0.9, 1.5), math.cos(a) * 0.5))
                th.pole(v, (x, 0.45, 0), (x + t[0], 0.45 + t[1], t[2]), 0.05, tone(0x6E9A4A, 0.08), 3, 0.09)
            turned(s, (x, 0.42, 0), [(0.13, 0), (0.15, 0.12), (0.05, 0.2)], 0xC9743A, 7)
        else:  # beans on poles
            for z in (-0.45, 0.45):
                th.pole(s, (x, 0, z), (x, 5.4, -z * 0.35), 0.07, OAK_LIGHT, 5)
            th.greens(v, [(x, 0.5, 0.45), (x, 2.5, 0.2), (x, 4.6, 0)], 60, 9, 0.75, 0.36)
    return s, v


def scarecrow():
    s = Shape()
    th.pole(s, (0, -1, 0), (0, 5.0, 0), 0.16, OAK, 6)
    th.pole(s, (-2.0, 3.7, 0), (2.0, 3.9, 0), 0.13, OAK, 6)
    walls.lathe(s, (0, 0, 0), [(1.0, 1.5), (0.8, 2.6), (0.62, 3.6), (0.45, 4.2)], lambda i, k: tone(0x5C4A84 if k % 3 else 0x7E5E8E, 0.06), 12, step=0.9)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y, z in ((0.4, 4.2, 0.3), (0.4, 4.2, -0.3), (0.4, 3.3, 0.35), (0.4, 3.3, -0.35), (1.8, 4.05, 0.22), (1.8, 4.05, -0.22), (1.75, 3.1, 0.3), (1.75, 3.1, -0.3))], tone(0x5C4A84))
        for j in range(6):
            th.pole(s, (q * 1.75, 3.75, 0.05 * (j - 3)), (q * 2.35, 3.4 + 0.12 * j, 0.14 * (j - 3)), 0.05, STRAW, 4, 0.02)
    turned(s, (0, 4.2, 0), [(0.3, 0), (0.55, 0.3), (0.6, 0.7), (0.4, 1.1), (0.05, 1.2)], 0xD6C39A, 12)
    for x in (-0.22, 0.22):
        turned(s, (x, 4.85, 0.52), [(0.09, 0), (0.05, 0.09)], 0x2D2947, 6, pitch=90)
    return s


def hat():
    """It hovers a hand above the scarecrow, whatever the wind does."""
    s = turned(Shape(), (0, 0, 0), [(1.25, 0), (1.3, 0.08), (0.62, 0.2), (0.56, 0.7), (0.4, 1.3), (0.12, 1.9), (0.02, 2.0)], STRAW, 14)
    return turned(s, (0, 0.18, 0), [(0.64, 0), (0.62, 0.22)], 0x9C4A5E, 14)


def hive():
    s = Shape()
    for x in (-0.7, 0.7):
        for z in (-0.6, 0.6):
            block(s, (x, -0.8, z), (0.2, 2.3, 0.2), OAK_DARK, 0.04)
    block(s, (0, 1.45, 0), (2.2, 0.2, 1.9), OAK, 0.05)
    for k in range(7):  # coils of straw
        r = 0.98 * math.cos(k * 0.2) ** 0.7
        turned(s, (0, 1.65 + 0.24 * k, 0), [(r * 0.95, 0), (r, 0.12), (r * 0.93, 0.24)], tone(STRAW, 0.06), 14)
    turned(s, (0, 3.3, 0), [(0.3, 0), (0.16, 0.25), (0.04, 0.5)], STRAW, 8)
    return turned(s, (0, 1.72, 0.93), [(0.22, 0), (0.2, 0.08)], 0x3A2B22, 8, pitch=90)


def hayrick():
    """Dry hay round a pole, combed down so that the rain runs off."""
    s, q = Shape(), np.random.default_rng(4)
    th.pole(s, (0, -1, 0), (0, 10.4, 0), 0.16, OAK_DARK, 6, 0.09)
    walls.lathe(s, (0, 0, 0), [(2.7, -0.6), (3.0, 1.0), (3.25, 3.0), (3.1, 4.4), (2.2, 6.6), (1.1, 8.4), (0.25, 9.6)], shade(STRAW, 0.72), 18)
    for _ in range(420):
        y = q.uniform(0.2, 9.2)
        r = np.interp(y, (0, 1.6, 3.6, 5.0, 7.2, 9.0, 9.8), (2.75, 3.0, 3.25, 3.1, 2.2, 1.1, 0.3)) + 0.02
        a, w, h = q.uniform(0, 6.28), q.uniform(0.09, 0.17), q.uniform(0.9, 1.7)
        d, e = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        lo = np.interp(max(y - h, 0), (0, 1.6, 3.6, 5.0, 7.2, 9.0, 9.8), (2.75, 3.0, 3.25, 3.1, 2.2, 1.1, 0.3)) + q.uniform(0.14, 0.34)
        lean = e * q.uniform(-0.3, 0.3)
        c = tone(mix(STRAW, 0xE2CD8C, q.random()), 0.06)
        s.poly([d * r + e * w + (0, y, 0), d * r - e * w + (0, y, 0), d * lo - e * w + lean + (0, max(y - h, 0), 0), d * lo + e * w + lean + (0, max(y - h, 0), 0)], [(0, 1, 2, 3), (0, 3, 2, 1)], [c, c])
    for y, r in ((3.6, 3.42), (6.0, 2.75)):  # ropes
        turned(s, (0, y, 0), [(r, -0.09), (r + 0.09, 0), (r, 0.09)], 0x8E6A4A, 18)
    return s


APPLE = [((0.1, 4.4, 0.2), (3.6, 7.4, 1.2)), ((0.0, 4.1, 0.2), (-3.4, 7.0, 1.5)), ((0.2, 4.9, 0.1), (0.8, 8.0, -3.4)), ((0.2, 5.6, 0.1), (-1.6, 10.0, -1.2)), ((0.2, 5.6, 0.1), (1.8, 10.4, 0.8)), ((0.1, 4.6, 0.3), (0.3, 7.4, 3.6))]


def apple_tree(look="green"):
    leaf_, light, heart, fruit, bark = LOOKS[look]
    s, v, q = Shape(), Shape(), np.random.default_rng(15)
    walls.tube(s, [(0, -1, 0, 0.85), (0.25, 1.6, 0.05, 0.56), (0.0, 3.6, 0.25, 0.48), (0.25, 5.9, 0.1, 0.4)], bark, 9, steps=3)
    for (a, b) in APPLE:
        m = (np.array(a) + b) / 2 + (0, 0.5, 0)
        walls.tube(s, [(*a, 0.3), (*m, 0.2), (*b, 0.08)], bark, 6, steps=3)
    for k, (_, b) in enumerate(APPLE):
        c0 = np.array(b) + (0, 0.3, 0)
        r = (2.3, 2.2, 2.2, 2.0, 2.1, 2.2)[k]
        v.rock(c0, (r * 1.2, r * 0.9, r * 1.2), heart, 70 + k, 14)
        for j in range(200):
            n = q.normal(size=3)
            n /= np.linalg.norm(n)
            o = c0 + n * r * np.array((1, 0.74, 1)) * q.uniform(0.7, 1.06)
            a = np.cross(n, q.normal(size=3))
            a /= np.linalg.norm(a)
            e = np.cross(n, a) + n * q.uniform(-0.4, 0.7)
            w = q.uniform(0.24, 0.38)
            c = mix(leaf_, light, np.clip(0.45 + 0.45 * n[1] + q.uniform(-0.18, 0.18), 0, 1))
            v.poly([o - a * w, o - e * w * 0.5, o + a * w, o + e * w * 0.5], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], [c, shade(c, 0.93), shade(c, 0.78), shade(c, 0.74)])
        for j in range(4 if fruit else 0):
            n = q.normal(size=3)
            n[1] = -abs(n[1]) * 0.5
            n /= np.linalg.norm(n)
            v.rock(c0 + n * r * np.array((1.02, 0.8, 1.02)), (0.42, 0.42, 0.42), fruit, j, 14)
    return s, v


def round_seat():
    """A bench round the trunk of a tree, on a ring of stone."""
    s = Shape()
    for k in range(10):
        a, w = k * math.pi / 5, math.pi / 5
        for i, (r0, r1, y0, y1, c) in enumerate(((1.7, 3.5, -1.2, 0.16, 0xA39DB4), (1.95, 2.5, 1.18, 1.36, OAK), (2.56, 3.1, 1.18, 1.36, OAK))):
            s.hull([(math.sin(a + e * w * 0.485) * r, y, math.cos(a + e * w * 0.485) * r) for e in (-1, 1) for r in (r0, r1) for y in (y0, y1)], tone(c, 0.07))
        turned(s, (math.sin(a) * 2.5, 0.1, math.cos(a) * 2.5), [(0.2, 0), (0.12, 0.3), (0.12, 0.8), (0.3, 1.08)], IRON, 7)
    return s


def flower_bed(look="green"):
    """An oval of laid stone with low flowers in drifts."""
    low, high_, blooms = ((0x46683A, 0x7E9A50, (0xE4DCEC, 0x8C6FB4, 0xC98BA6, 0x6F79B8)) if look == "green" else
                          (0x4C4668, 0x8880AC, (0xDAD2E8, 0x8478B0, 0xB3A6CF, 0x6A6CA6)))
    s, v, q = Shape(), Shape(), np.random.default_rng(23)
    n = 22
    for k in range(n):
        a, w = 2 * math.pi * k / n, math.pi / n
        s.hull([(math.sin(a + e * w * 0.94) * r * 1.5, y, math.cos(a + e * w * 0.94) * r) for e in (-1, 1) for r in (3.0, 3.6) for y in (-1.2, 0.62 + 0.05 * (k % 2))], tone(0xB9B2C8, 0.07))
    s.hull([(math.sin(a) * r * 1.5, y, math.cos(a) * r) for a in np.arange(16) * math.pi / 8 for r, y in ((3.0, 0.3), (2.0, 0.62))], 0x4A3A30)
    for k in range(230):
        a, r = q.uniform(0, 2 * math.pi), 2.85 * math.sqrt(q.uniform(0, 1))
        x, z = math.sin(a) * r * 1.5, math.cos(a) * r
        y, high, c = 0.62 - 0.1 * r, q.uniform(0.35, 0.95), blooms[int((math.sin(x * 0.9) + math.cos(z * 1.1 + x * 0.3) + 2) * 0.99)]
        d = q.uniform(0, math.pi)
        for e in (d, d + 1.9):
            o, w = np.array((x, y, z)), np.array((math.cos(e), 0, math.sin(e))) * 0.13
            g = mix(low, high_, q.uniform(0, 1))
            v.poly([o - w * 2, o + w * 2, o + (w[2] * 2, high * 0.8, -w[0] * 2)], [(0, 1, 2), (2, 1, 0)], [g, shade(g, 0.85)])
        if k % 2:
            v.rock((x, y + high, z), (0.3, 0.22, 0.3), tone(c, 0.08), k, 7)
    return s, v


def ladder():
    s = Shape()
    for x in (-0.75, 0.75):
        th.pole(s, (x, 0, 0), (x * 0.72, 8.6, -2.6), 0.13, OAK_LIGHT, 6)
    for k in range(8):
        t = (k + 0.7) / 8.4
        w = 0.75 * (1 - 0.28 * t)
        th.pole(s, (-w, 8.6 * t, -2.6 * t), (w, 8.6 * t, -2.6 * t), 0.09, tone(OAK), 5)
    return s


def cart(load=None):
    """Two wheels and a bed of planks, tipped onto its shafts."""
    s = Shape()
    for x in (-2.35, 2.35):
        put(s, wheel_of_wood(1.75), (x, 1.75, 0), 90)
    th.pole(s, (-2.5, 1.75, 0), (2.5, 1.75, 0), 0.16, IRON, 6)
    one = Shape()
    for k in range(6):
        block(one, (-1.5 + 0.6 * k, 0, 0), (0.57, 0.2, 6.4), tone(OAK, 0.08), 0.03)
    for x in (-1.95, 1.95):
        for k in range(3):
            block(one, (x, 0.15 + 0.62 * k, 0), (0.18, 0.56, 6.4), tone(OAK, 0.08), 0.03)
        for z in (-2.9, 0, 2.9):
            block(one, (x * 1.06, -0.3, z), (0.22, 2.5, 0.3), OAK_DARK, 0.04)
        th.pole(one, (x * 0.8, -0.1, 2.8), (x * 0.62, -0.1, 7.6), 0.15, OAK_DARK, 6, 0.11)
    for k in range(3):
        block(one, (0, 0.15 + 0.62 * k, -3.2), (3.9, 0.56, 0.18), tone(OAK, 0.08), 0.03)
    if load == "hay":
        q = np.random.default_rng(9)
        one.rock((0, 1.5, -0.2), (4.6, 3.6, 6.6), shade(STRAW, 0.8), 3, 30)
        for _ in range(200):
            p = np.array((q.uniform(-2.1, 2.1), 0, q.uniform(-3.2, 2.9)))
            p[1] = 3.1 - 0.28 * p[0] ** 2 - 0.12 * p[2] ** 2 + q.uniform(-0.1, 0.2)
            d = q.normal(size=3) * (1, 0.35, 1)
            d /= np.linalg.norm(d)
            e = np.cross(d, (0, 1, 0)) * 0.12
            one.poly([p - d * 0.7 + e, p - d * 0.7 - e, p + d * 0.7 - e, p + d * 0.7 + e], [(0, 1, 2, 3), (0, 3, 2, 1)], tone(STRAW, 0.1))
    elif load:
        crate(one, (-0.7, 0.2, -1.8), 1.9), crate(one, (0.9, 0.2, 0.4), 1.8, 12), sack(one, (-0.8, 0.2, 0.6), 0.9), sack(one, (0.8, 0.2, -1.9), 0.8, yaw=40), barrel(one, (-0.6, 0.2, 2.2), 0.85, 2.0)
    put(s, one, (0, 1.95, 0), 0, 13)
    return s


def tent(color):
    """Striped cloth over a ridge pole, open at the front."""
    s, half, high, deep = Shape(), 4.2, 7.0, 5.0
    for z in (-deep, deep):
        for q in (-1, 1):
            th.pole(s, (q * (half + 0.2), -0.6, z), (-q * 0.35, high + 0.7, z), 0.15, OAK, 6)
    th.pole(s, (0, high + 0.05, -deep - 0.8), (0, high + 0.05, deep + 0.8), 0.15, OAK_DARK, 6)
    for q in (-1, 1):
        for k in range(10):
            z0, z1 = -deep + 1.0 * k, -deep + 1.0 * (k + 1)
            c = tone(color if k % 2 else 0xE2D9C6, 0.03)
            line = [(0, high + 0.22), (q * half * 0.36, high * 0.6), (q * half * 0.72, high * 0.25), (q * half * 1.02, 0.05)]
            for (x0, y0), (x1, y1) in zip(line, line[1:]):
                pts = [(x0, y0, z0), (x0, y0, z1), (x1, y1, z1), (x1, y1, z0)]
                s.poly(pts + [(x * 0.97, y - 0.1, z) for x, y, z in pts], [(0, 1, 2, 3), (7, 6, 5, 4)] if q > 0 else [(3, 2, 1, 0), (4, 5, 6, 7)], [c, shade(c, 0.72)])
        for z in (-deep, 0, deep):  # guy lines and pegs
            th.pole(s, (q * half * 0.72, high * 0.25, z), (q * (half + 2.2), 0, z), 0.04, STRAW, 4)
            th.pole(s, (q * (half + 2.15), -0.5, z), (q * (half + 2.35), 0.55, z), 0.1, OAK_DARK, 5)
    for k in range(6):  # the back is closed
        x0, x1 = -half * 0.98 + half * 1.96 * k / 6, -half * 0.98 + half * 1.96 * (k + 1) / 6
        y0, y1 = (max(0.05, (high - 0.1) * (1 - abs(x) / half) ** 1.15) for x in (x0, x1))
        s.poly([(x0, 0, -deep + 0.1), (x1, 0, -deep + 0.1), (x1, y1, -deep + 0.1), (x0, y0, -deep + 0.1)], [(0, 1, 2, 3), (0, 3, 2, 1)], tone(shade(color, 0.8), 0.04))
    block(s, (0, 0.02, 0.4), (6.2, 0.1, 7.8), shade(color, 0.7), 0.03)
    for x in (-1.9, 1.9):  # bedrolls
        block(s, (x, 0.1, -0.6), (1.9, 0.35, 5.6), tone(0xB9A98A), 0.12)
        turned(s, (x - 0.9, 0.75, -2.9), [(0.42, 0), (0.46, 0.4), (0.46, 1.4), (0.42, 1.8)], tone(0x8E6A7A), 10, roll=-90)
    return s


def campfire():
    s, g = Shape(), Shape()
    for k in range(11):
        a = k * 2 * math.pi / 11
        s.rock((math.sin(a) * 1.6, 0.18, math.cos(a) * 1.6), (0.8, 0.75, 0.75), tone(FIELD_STONE, 0.08), k, 16)
    s.cylinder((0, -0.3, 0), 1.45, 0.4, 0x3A3330, 14)
    for k in range(6):
        a = k * math.pi / 3 + 0.2
        th.pole(s, (math.sin(a) * 1.15, 0.12, math.cos(a) * 1.15), (-math.sin(a) * 0.1, 1.15, -math.cos(a) * 0.1), 0.17, 0x4A3A30, 6, 0.12)
    for q in (-1, 1):  # a pot on a bar
        th.pole(s, (q * 2.2, -0.4, 0.5), (q * 2.0, 4.0, 0), 0.11, IRON, 5), th.pole(s, (q * 2.2, -0.4, -0.5), (q * 2.0, 4.0, 0), 0.11, IRON, 5)
    th.pole(s, (-2.4, 3.9, 0), (2.4, 3.9, 0), 0.1, IRON, 6), th.pole(s, (0, 3.9, 0), (0, 3.1, 0), 0.05, IRON, 4)
    turned(s, (0, 1.9, 0), [(0.35, 0), (0.75, 0.25), (0.85, 0.7), (0.72, 1.1), (0.8, 1.2), (0.66, 1.2), (0.6, 0.95)], 0x3E4250, 14)
    for k in range(5):
        a = k * 1.2566
        x, z, h = math.sin(a) * 0.4, math.cos(a) * 0.4, 1.0 + 0.5 * (k % 2)
        g.hull([(x * 1.6, 0.25, z * 1.6), (x + 0.24, 0.6, z), (x - 0.24, 0.6, z), (x, 0.6, z + 0.24), (x, 0.6, z - 0.24), (x * 0.4, h + 0.5, z * 0.4)], (0xB5571E, 0xC8842E)[k % 2])
    return s, g


# ---------------------------------------------------------------- the set
def main():
    kit, city, line = Set("city_wayhaven_outside"), walls.City(), line_of_wall()
    kit.grade = th.outer  # the outer town has its own colours
    clear = lambda p, r=0.0: streets.paved(np.array([p]))[0] < -0.6 - r  # noqa: E731

    def near_gate(p):
        return min(np.hypot(*(p - g)) for g in streets.GATES)

    for i, (kind, cells) in enumerate((
            ("BANK", strips(*BANK, 4, lambda t, k: 2.1 * (1 - t) ** 1.5 - 0.25 * t + 0.25 * math.sin(k * 0.21 + 3 * t), lambda t, k: tone(mix(EARTH, mix(MOSS, GRASS, t), 0.25 + 0.75 * t), 0.05), line, lambda p: near_gate(p) > 40)),
            ("PATH", strips(PATH - PATH_HALF, PATH + PATH_HALF, 4, lambda t, k: 0.24 - 0.38 * abs(2 * t - 1) ** 3, lambda t, k: tone(mix(EARTH, 0x9A8468, 1 - abs(2 * t - 1)), 0.05), line, lambda p: clear(p, -1), 1.3)))):
        for (a, b), s in sorted(cells.items()):
            o = np.array([(a + 0.5) * 96, round(float(np.mean([v[1] for v in s.verts]))), (b + 0.5) * 96])
            s.verts = [tuple(np.subtract(v, o)) for v in s.verts]
            kit.mesh(f"WO_{kind}_{a + 20:02}_{b + 20:02}", s, solid=kind == "BANK", smooth=60, seat="free")
            kit.place(f"WO_{kind}_{a + 20:02}_{b + 20:02}", o[0], o[2], 0, y=float(o[1]))

    for k in range(3):
        kit.mesh(f"WO_BUSH_{k}", clump(30 + k, (2.0, 2.7, 1.6)[k], (2.8, 3.2, 2.4)[k], (10, 0, 14)[k]), solid=False, anim="Sway")
        kit.mesh(f"WO_TUFT_{k}", tuft(50 + k), solid=False, anim="Sway")
    for k in range(2):
        kit.mesh(f"WO_IVY_{k}", ivy(60 + k), solid=False)
    # Along the bank: bushes and long grass in loose groups, with bare lengths between them.
    count = 0
    for k, (o, out, ok) in enumerate(line):
        p = o + out * rng.uniform(9, 13.5)
        thick = 0.5 + 0.5 * math.sin(k * 0.083) * math.sin(k * 0.031 + 1)
        if not ok or near_gate(p) < 44 or not clear(p, 2) or rng.random() > 0.62 * thick:
            continue
        what = rng.choice(("BUSH", "TUFT"), p=(0.4, 0.6))
        if built(p[None])[0] < (2.2 if what == "BUSH" else 0.9):
            continue
        kit.place(f"WO_{what}_{rng.integers(3)}", *p, rng.uniform(0, 360), sink=0.12, scale=round(rng.uniform(0.75, 1.2), 2))
        count += 1
    for k, (o, out, ok) in enumerate(line):  # grass beside the path
        p = o + out * (PATH + rng.choice((-1, 1)) * rng.uniform(3.8, 6.5))
        if ok and k % 3 == 0 and clear(p, 1.5) and rng.random() < 0.55:
            kit.place(f"WO_TUFT_{rng.integers(3)}", *p, rng.uniform(0, 360), sink=0.1, scale=round(rng.uniform(0.55, 0.95), 2))
    n = 0
    for run in walls.runs(city.part("lower wall", "walls")):
        for i, w in enumerate(run):
            if i % 5 in (1, 2) and near_gate(np.array(w["at"])) > 60:
                a = math.radians(w["yaw"])
                kit.place(f"WO_IVY_{i % 2}", w["at"][0] + math.sin(a) * 4.5, w["at"][1] + math.cos(a) * 4.5, w["yaw"], y=w["y"] + 2.0)
                n += 1

    # The approaches.
    kit.mesh("WO_SENTRY", sentry_box())
    kit.mesh("WO_NOTICES", notice_board())
    kit.mesh("WO_HITCHING", hitching())
    kit.mesh("WO_WAYSTONE", waystone(), smooth=30)
    kit.mesh("WO_LAMP", walls.lamp(), smooth=40)
    kit.mesh("WO_LAMP_GLOW", walls.lamp(True), solid=False, effect="Lamp")
    kit.fit("WO_LAMP", "WO_LAMP_GLOW")
    stood = []

    def stand(mesh, p, yaw, r):
        """Beside a road, never on it or in anything's way."""
        if not clear(p, r) or built(p[None])[0] < r + 4 or any(np.hypot(*(p - q)) < r + d for q, d in stood) or (np.hypot(city.roads[:, 0] - p[0], city.roads[:, 1] - p[1]) - city.roads[:, 2]).min() < r + 0.6:
            return False
        stood.append((p, r))
        kit.place(mesh, *p, yaw, sink=0.08)
        return True
    placed = {}
    for g in city.part("lower wall", "gates"):
        o, a = np.array(g["at"]), math.radians(g["yaw"])
        out, along = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        for mesh, r, turned_, spots in (("WO_SENTRY", 2.9, 0, ((1, 22), (-1, 22))), ("WO_LAMP", 1.2, None, ((1, 34), (-1, 34))), ("WO_LAMP", 1.2, None, ((1, 56), (-1, 56))), ("WO_NOTICES", 3, -90, ((1, 42), (1, 46))),
                                        ("WO_HITCHING", 5, 90, ((-1, 45), (-1, 49))), ("WO_WAYSTONE", 1.9, -60, ((-1, 63), (1, 66)))):
            for side, ahead in spots:
                for off in np.arange(14 if mesh == "WO_SENTRY" else 10, 40, 0.8):  # as near the road as there is room
                    p = o + out * ahead + along * side * off
                    yaw = g["yaw"] + ((-90 * side) if turned_ is None else turned_ if mesh != "WO_NOTICES" else -90 * side)
                    if stand(mesh, p, yaw, r):
                        placed[mesh] = placed.get(mesh, 0) + 1
                        break
                else:
                    continue
                if mesh != "WO_LAMP" and mesh != "WO_SENTRY":
                    break

    # The called stones. Every one bends the same way round the city; they are tallest where a road comes in.
    for k, (tall, wide, free) in enumerate(((6.5, 4.2, False), (10.5, 5.6, False), (15.5, 7.2, False), (15.5, 7.2, True))):
        s, g = called(tall, wide, 80 + k, free)
        kit.mesh(f"WO_CALLED_{'ABCD'[k]}", s)
        if free:
            kit.mesh("WO_CALLED_D_GLOW", g, solid=False, effect="Glow")
            kit.fit("WO_CALLED_D", "WO_CALLED_D_GLOW")
    kit.mesh("WO_CALLED_SMALL", follower(), solid=False)
    ring = [0, 0, 0]
    doors = [(np.array(g["at"]), np.array((math.cos(math.radians(g["yaw"])), -math.sin(math.radians(g["yaw"]))))) for g in city.part("lower wall", "gates")]
    plots = [np.array(PLOTS[n][0]) for n in ("garden", "camp")]
    step = len(line) / round(len(line) / CALLED_STEP)
    for j in range(round(len(line) / step)):
        near = near_gate(line[int(j * step)][0])
        size = 2 if near < 95 else 1 if near < 190 or j % 4 == 0 else 0
        for m in range(4):  # the stone, then three small ones that trail behind it, each less
            o, out, _ = line[int((j + m * 0.17) * step) % len(line)]
            ahead = line[(int((j + m * 0.17) * step) + 2) % len(line)][0] - o
            p, r = o + out * (CALLED + 0.9 * m), (3.4 + size) if m == 0 else 0.8
            if not clear(p, r) or built(p[None])[0] < r + 5 or any(np.hypot(*(p - g)) < 60 and abs((p - g) @ across) < 13 + r for g, across in doors) or (np.hypot(city.roads[:, 0] - p[0], city.roads[:, 1] - p[1]) - city.roads[:, 2]).min() < r + 1 or any(np.hypot(*(p - q)) < r + d for q, d in stood) or min(np.hypot(*(p - q)) for q in plots) < 30:
                if m == 0:
                    break
                continue
            yaw = math.degrees(math.atan2(-ahead[1], ahead[0]))
            if m == 0:
                free = size == 2 and j % 2 == 0 or size == 1 and j % 8 == 0
                ring[size] += 1
                kit.place(f"WO_CALLED_{'D' if free else 'ABC'[size]}", *p, yaw, sink=0.15)
            else:
                kit.place("WO_CALLED_SMALL", *p, yaw, sink=0.1, scale=round((1.5 - 0.36 * m) * (0.8 + 0.2 * size), 2))
    print("STANDING called stones, low, middle, tall:", ring)

    # The lawns inside the walls: a tree to sit under, a bed of flowers, and a good deal of grass left open.
    def look(p):
        """Which of LOOKS grows at a place."""
        t = float(hill.touched(*np.array([p]).T)[0]) if TOUCHED else 0
        return "dusk" if t > 0.6 else "turning" if t > 0.24 else "green"

    tree_ = {}
    for name in LOOKS:
        s, v = apple_tree(name)
        tree_[name] = "WO_SHADE" + ("" if name == "green" else f"_{name.upper()}")
        kit.mesh(tree_[name], s, smooth=50)
        for m in pieces(kit, f"{tree_[name]}_LEAVES", v, solid=False, anim="Foliage", pivot=(0.2, 6, 0.1)):
            kit.fit(tree_[name], m)
    kit.mesh("WO_SEAT", round_seat())
    for name, end in (("green", ""), ("dusk", "_DUSK")):
        s, v = flower_bed(name)
        kit.mesh(f"WO_FLOWERS{end}", s)
        for m in pieces(kit, f"WO_FLOWERS{end}_GREEN", v, solid=False, anim="Sway"):
            kit.fit(f"WO_FLOWERS{end}", m)
    lawn = {}
    lots = np.array([at_ for at_, *_ in streets.LOTS])
    spots = np.array([(x, z) for x in range(-900, 460, 9) for z in range(440, 1760, 9)], float)
    spots = rng.permutation(spots + rng.uniform(-3, 3, spots.shape))
    q = spots - hill.PLAZA
    angle = np.arctan2(*q.T)
    ok = (hill.in_town(*spots.T) > 17) & (hill.scar(*spots.T) < -6) & (hill.above(*spots.T) < -8) & (np.hypot(*(spots - hill.HILL).T) > hill.BANK + 16) & (streets.paved(spots) < -6.1)
    ok &= np.min([np.hypot(*(spots - PLOTS[n][0]).T) for n in ("garden", "orchard", "meadow")], 0) > 42
    ok &= np.hypot(*(spots - PLOTS["grove"][0]).T) > 52
    apart = built(spots)
    t = np.clip((spots - hill.PLAZA) @ (hill.GATE - hill.PLAZA) / ((hill.GATE - hill.PLAZA) @ (hill.GATE - hill.PLAZA)), 0, 1)
    avenue = np.hypot(*(spots - hill.PLAZA - t[:, None] * (hill.GATE - hill.PLAZA)).T)  # the way to the castle and what lines it stay clear
    ok &= (apart > 13) & (avenue > 58)
    ok &= np.min([np.hypot(*(spots - o).T) for o in lots], 0) > 21
    for r in streets.PLAN["rows"]:  # a shrine is seen from across its street, with no tree before it
        if r["kind"] == "faith":
            t, d = math.radians(r["yaw"]), spots - np.array(r["at"])
            ok &= (np.abs(d[:, 0] * math.cos(t) - d[:, 1] * math.sin(t)) > 22) | (np.abs(d[:, 0] * math.sin(t) + d[:, 1] * math.cos(t) - 35) > 35)
    for p, a in zip(spots[ok], angle[ok]):
        kind = "WO_FLOWERS" if len(stood) % 3 == 2 else "WO_SHADE"
        room = 33 if np.hypot(*(p - hill.PLAZA)) < 420 else 62  # the fields beside the castle stay open: people fight there
        if all(np.hypot(*(p - q)) > room + d for q, d in stood):
            stood.append((p, 5))
            grow = round(rng.uniform(1.25, 1.55), 2)
            grows = look(p)
            kit.place(tree_[grows] if kind == "WO_SHADE" else kind + ("_DUSK" if grows == "dusk" else ""), *p, math.degrees(a) + (90 if kind == "WO_FLOWERS" else rng.uniform(0, 360)), sink=0.05, scale=1.0 if kind == "WO_FLOWERS" else grow)
            if kind == "WO_SHADE" and rng.random() < 0.6:
                kit.place("WO_SEAT", *p, 0, sink=0.05)
            lawn[kind] = lawn.get(kind, 0) + 1
    print("LAWN TRADES", lawn)

    # What the castle does to the grass: sharp dark blades in loose drifts, few in the town and more the nearer the moat is.
    kit.grade = None  # in the castle's own violet, not in the outer town's colours
    for k in range(3):
        kit.mesh(f"WO_BLADES_{k}", blades(140 + k), solid=False, anim="Sway")
        kit.mesh(f"WO_TURF_{k}", turf(150 + k), solid=False)
    kit.grade = th.outer
    much = hill.touched(*spots.T)
    ok = (hill.in_town(*spots.T) > 14) & (hill.scar(*spots.T) < -4) & (np.hypot(*(spots - hill.HILL).T) > hill.BANK + 5) & (np.abs(hill.above(*spots.T)) > 9) & (streets.paved(spots) < -3)
    ok &= np.min([np.hypot(*(spots - o).T) for o in lots], 0) > 20
    ok &= np.min([np.hypot(*(spots - PLOTS[n][0]).T) for n in ("garden", "orchard", "meadow", "grove")], 0) > 40
    ok &= (much > 0.22) & (apart > 6) & (avenue > 74) & (hill.above(*spots.T) < -9) & TOUCHED  # the upper city is all stone

    def bare(o):
        """May grass stand here: on open ground, clear of every street and of what stands already."""
        q = np.array([o])
        return streets.paved(q)[0] < -2 and hill.scar(*q.T)[0] < -3 and hill.above(*q.T)[0] < -9 and built(q)[0] > 3 and np.hypot(*(o - hill.HILL)) > hill.BANK + 4 and all(np.hypot(*(o - p)) > d + 1.5 for p, d in stood)
    grown, drifts = [0, 0], []
    for p, t in zip(spots[ok], much[ok]):  # a drift is a long loose patch, tall in its heart and thin at its ends; between drifts the ground is bare
        if any(np.hypot(*(p - q)) < 104 - 30 * t + r for q, r in drifts) or rng.random() > 0.15 + 0.85 * t:
            continue
        long, way = 5 + 19 * t * rng.uniform(0.55, 1.1), rng.uniform(0, math.pi)
        drifts.append((p, long))
        for _ in range(int(3 + 1.3 * t * long)):  # short turf under the blades, reaching further out than they do
            o = p + rng.normal(0, 0.62, 2) * long
            if bare(o):
                kit.place(f"WO_TURF_{rng.integers(3)}", *o, rng.uniform(0, 360), sink=0.06, scale=round(rng.uniform(0.8, 1.35), 2))
                grown[1] += 1
        for _ in range(int(1 + 0.95 * t * long)):
            a, b = rng.normal(0, 0.42), rng.normal(0, 0.42)
            o = p + (a * math.sin(way) + b * 0.36 * math.cos(way), a * math.cos(way) - b * 0.36 * math.sin(way)) * np.array(long)
            heart = math.exp(-1.6 * (a * a + b * b))
            if bare(o):
                kit.place(f"WO_BLADES_{rng.integers(3)}", *o, rng.uniform(0, 360), sink=0.12, scale=round((0.22 + 0.62 * t * heart) * rng.uniform(0.85, 1.2), 2))
                grown[0] += 1
    print("STANDING touched grass, drifts, clumps, turf:", len(drifts), grown)

    # The four plots.
    kit.mesh("WO_HURDLE", hurdle())
    kit.mesh("WO_DRY_WALL", dry_wall())
    for k in range(3):
        s, v = bed_row(k)
        kit.mesh(f"WO_ROW_{k}", s)
        kit.mesh(f"WO_ROW_{k}_GREEN", v, solid=False, anim="Sway")
        kit.fit(f"WO_ROW_{k}", f"WO_ROW_{k}_GREEN")
    kit.mesh("WO_SCARECROW", scarecrow())
    kit.mesh("WO_HAT", hat(), solid=False)
    kit.fit("WO_SCARECROW", "WO_HAT", (0, 5.75, 0))
    kit.mesh("WO_HIVE", hive())
    pieces(kit, "WO_RICK", hayrick())
    s, v = apple_tree(look(PLOTS["orchard"][0]))
    kit.mesh("WO_APPLE", s, smooth=50)
    leaves = pieces(kit, "WO_APPLE_LEAVES", v, solid=False, anim="Foliage", pivot=(0.2, 6, 0.1))
    for m in leaves:
        kit.fit("WO_APPLE", m)
    kit.mesh("WO_LADDER", ladder())
    kit.mesh("WO_CART", cart("goods"))
    kit.mesh("WO_HAY_CART", cart("hay"))
    for k, c in enumerate(CLOTHS):
        kit.mesh(f"WO_TENT_{k}", tent(c))
    s, g = campfire()
    kit.mesh("WO_FIRE", s)
    kit.mesh("WO_FIRE_GLOW", g, solid=False, anim="Flicker", effect="Fire", pivot=(0, 0.3, 0))
    kit.fit("WO_FIRE", "WO_FIRE_GLOW")
    one = Shape()
    basket(one, (0, 0, 0), 0.8, 0.9, inside=0xB5443A), basket(one, (1.8, 0, 0.5), 0.7, 0.8, inside=0xB5443A), crate(one, (0.7, 0, -1.7), 1.7, 14)
    kit.mesh("WO_PICKED", one)
    one = Shape()
    barrel(one, (0, 0, 0)), crate(one, (2.2, 0, 0.3), 2.0, 8), sack(one, (0.6, 0, 1.9), 0.9), sack(one, (2.2, 0, 2.1), 0.8, yaw=50), bucket(one, (-1.6, 0, 1.2))
    kit.mesh("WO_STORES", one)
    one = Shape()
    logs(one, (0, 0, 0), 5, 4.0, 0.42)
    kit.mesh("WO_LOGS", one)
    kit.mesh("WO_STOOL", stool(Shape(), (0, 0, 0)))

    def plot(name):
        (x, z), yaw = PLOTS[name]

        def stand_(mesh, a, b, turn_=0, scale=1.0, sink=0.1):
            p = turn((a, 0, b), yaw)
            q = np.array((x + p[0], z + p[2]))
            if clear(q, 1):
                kit.place(mesh, *q, yaw + turn_, sink=sink, scale=scale)
        return stand_

    def fence(stand_, mesh, half, deep, gap):
        """Round a plot, open at the front between -gap and gap."""
        for a in np.arange(-half + 4, half, 8):
            stand_(mesh, a, -deep)
            if abs(a) > gap:
                stand_(mesh, a, deep, 180)
        for b in np.arange(-deep + 4, deep, 8):
            stand_(mesh, -half, b, 90), stand_(mesh, half, b, -90)

    t = plot("garden")
    fence(t, "WO_HURDLE", 20, 16, 3)
    for k, b in enumerate((-12.4, -8.4, -4.4, -0.4, 3.6, 7.6)):
        for a in (-13.6, -3.6, 6.4):
            t(f"WO_ROW_{(k + (a > 0)) % 3}", a, b, 180 * (k % 2))
    t("WO_SCARECROW", 1.4, -10.4, 14), t("WO_STORES", 14.6, 10.8, 20), t("WO_CART", -14.6, 12.0, 74)
    for k in range(3):
        t("WO_HIVE", 15.4, -11.4 + 4.2 * k, -90)
    t = plot("orchard")
    fence(t, "WO_DRY_WALL", 28, 20, 5)
    for i, a in enumerate((-21, -10.5, 0, 10.5, 21)):
        for j, b in enumerate((-13, -0.5, 11.5)):
            if (i, j) != (2, 2):
                t("WO_APPLE", a + rng.uniform(-1.2, 1.2), b + rng.uniform(-1.2, 1.2), rng.uniform(0, 360), round(rng.uniform(0.88, 1.15), 2), 0.3)
    t("WO_LADDER", -10.4, 3.4, 176), t("WO_PICKED", -7.0, 5.2, 30), t("WO_CART", 4.6, 13.4, -30)
    t = plot("meadow")
    fence(t, "WO_HURDLE", 28, 16, 5)
    for a, b, k in ((-19, -7.5, 1.05), (-8.6, -9.5, 0.95), (3.5, -7.6, 1.1), (15.5, -9, 0.9), (20.6, 3.4, 1.0)):
        t("WO_RICK", a, b, 47 * a, k, 0.3)
    t("WO_HAY_CART", -6.4, 4.6, 118), t("WO_STORES", 11.0, 9.6, -30)
    kit.mesh("WO_STUBBLE", tuft(53, 0x8E8566, 0xB7A36E), solid=False, anim="Sway")  # what the scythe left
    for k in range(26):
        t("WO_STUBBLE", rng.uniform(-26, 26), rng.uniform(-3, 14), rng.uniform(0, 360), 0.8)
    t = plot("camp")
    t("WO_TENT_0", -13.5, -5, 24), t("WO_TENT_1", 0, -10.5, 0), t("WO_TENT_2", 13.5, -5.4, -26)
    t("WO_FIRE", 0, 3.6, 12), t("WO_CART", -19, 9.4, 150), t("WO_CART", 19.4, 10.6, -140), t("WO_STORES", 8.4, 2.4, 10), t("WO_LOGS", -7.6, 1.6, 70), t("WO_HITCHING", 2, 16.4, 180)
    for a in (0.6, 2.2, 3.9, 5.4):
        t("WO_STOOL", math.sin(a) * 4.2, 3.6 + math.cos(a) * 4.2, 30 * a)
    kit.free(*[m for m in kit.meshes if m.startswith(("WO_BANK", "WO_PATH", "WO_IVY"))])
    print("STANDING", placed, "on the bank", count, "ivy", n)
    kit.finish()


if __name__ == "__main__":
    main()
