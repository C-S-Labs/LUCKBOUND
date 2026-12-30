"""Paving for the seven towns besides Wayhaven, called by each city_<town>_streets.py.

As in Wayhaven two layers follow the land: a thin joined bed in the colour of what lies between the stones (_BED_*), and on it single stones or planks
with worn edges (_STONES_*). Where it lies and how high comes from continent/street_level.py (Ways), so the paving ends where the ground was levelled.
Every town lays its own kind: flags of any shape, planks across a boardwalk, granite setts with cargo rails, tiles, basalt six-sided as it grew,
slabs set in arrowheads, stones half under snow. Nobody stands on it: the land under it carries people, and it is a hand's breadth higher.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS
from prop_tools import Set, Shape, ground
import build_land
from sculpt_tools import mix
from town_wayhaven import shade

CELL = 96  # one mesh of each layer per square this wide
BED_UP, STONE_UP = 0.07, 0.19  # over the land
MOST_LIFT = 0.4  # how far the paving may rise over a crease in the land
NET = 4.0  # width of the squares the bed is made of
PAST = 60  # studs a street's courses run on straight beyond its end
SNOW = 0xD9E2EC

# way: how the stones lie. deep and wide: one stone, along and across the street. hole: the round piece in the middle of the square that the town's works
# set already lays. gone: share of stones missing. bed: what shows between them. kerb: edge stones, None for none.
STYLES = {
    "bellmeadow": dict(tag="BP", way="flags", deep=5.2, wide=5.2, hole=33.0, gone=0.03, bed=0x55583F, tones=(0x8B8D80, 0x7F8480, 0x9C9682, 0x747A74), odd=0x64704A, kerb=0x8E8C7C),
    "reedwick": dict(tag="RP", way="planks", deep=1.55, wide=8.5, hole=32.5, gone=0.03, bed=0x231F19, tones=(0x5B4835, 0x66523D, 0x4C3D2F, 0x6B5E49), odd=0x4A5236, kerb=0x3F3226),
    "tideharbor": dict(tag="TP", way="courses", deep=2.9, wide=4.4, hole=0.0, gone=0.012, bed=0x333A40, tones=(0x7B8286, 0x6C757B, 0x8A8B84, 0x5F6A72), odd=0x54665F, kerb=0x8F928E, rail=0x3A3634),
    "saffron_wells": dict(tag="SP", way="courses", deep=3.7, wide=3.9, hole=32.0, gone=0.02, bed=0xB08A5A, tones=(0xCDB083, 0xBE9A6C, 0xD6BE90, 0xB98C62), odd=0xC9A15E, kerb=0xC9AC80, band=0x9A5A40),
    "cinder_quay": dict(tag="CP", way="six", deep=5.0, wide=5.0, hole=31.0, gone=0.012, bed=0x1E1B1C, tones=(0x4F4A4C, 0x5B5452, 0x454145, 0x625852), odd=0x6E4A3C, kerb=0x5E5654, rail=0x6A4A2E),
    "highwatch": dict(tag="HP", way="arrow", deep=4.4, wide=6.2, hole=33.0, gone=0.01, bed=0x33384A, tones=(0x6F788A, 0x7D8596, 0x636B80, 0x8A8E96), odd=0x5C6A62, kerb=0x8790A2, band=0x9A5C38),
    "rimeford": dict(tag="FP", way="flags", deep=6.0, wide=6.0, hole=33.5, gone=0.03, bed=0xB9C6D4, tones=(0x646B78, 0x737A86, 0x565D6B, 0x7E8288), odd=0x9FB0C2, kerb=0x5A6270, snow=0.2),
}


def cut(poly, value, over=0.0):
    """The part of a flat polygon where value, given at each corner, is more than over. Points and nothing else."""
    out, n = [], len(poly)
    for i in range(n):
        a, b, u, v = poly[i], poly[(i + 1) % n], value[i] - over, value[(i + 1) % n] - over
        if u > 0:
            out.append(a)
        if (u > 0) != (v > 0):
            out.append(a + (b - a) * (u / (u - v)))
    return out


def area(p):
    x, z = np.asarray(p).T
    return abs(x @ np.roll(z, -1) - z @ np.roll(x, -1)) / 2


def tidy(poly, short=0.3):
    """The same polygon without sides too short to see."""
    out = []
    for q in poly:
        if not out or np.hypot(*(q - out[-1])) > short:
            out.append(q)
    while len(out) > 2 and np.hypot(*(out[0] - out[-1])) <= short:
        out.pop()
    return out


def chains(segs, centre, far):
    """The streets near a town, each as one line of points, run on a little past both ends so courses reach the last houses; and half its width."""
    lines, halves = [], []
    for q in segs:
        a, b = np.array(q[:2]), np.array(q[3:5])
        d = b - a
        t = np.clip((centre - a) @ d / max(d @ d, 1e-6), 0, 1)
        if np.hypot(*(a + d * t - centre)) > far:
            continue
        if lines and np.hypot(*(lines[-1][-1] - a)) < 0.5 and abs(halves[-1] - q[6]) < 1e-6:
            lines[-1].append(b)
        else:
            lines.append([a, b])
            halves.append(q[6])
    out = []
    for line in lines:
        p = np.array(line)
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        t = np.linspace(0, run[-1], max(3, int(run[-1] / 9)))
        p = np.c_[np.interp(t, run, p[:, 0]), np.interp(t, run, p[:, 1])]
        for _ in range(3):  # bends, not corners
            p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        e, f = (p[0] - p[1]) / np.hypot(*(p[0] - p[1])), (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2]))
        out.append(np.concatenate([[p[0] + e * PAST], p, [p[-1] + f * PAST]]))
    return out, halves


class Line:
    """One street's own axes: u studs along it, v studs to its right."""

    def __init__(self, p):
        self.p, step = p, np.diff(p, axis=0)
        self.long = np.hypot(*step.T)
        self.run = np.r_[0, np.cumsum(self.long)]
        way = step / self.long[:, None]
        turn = np.concatenate([way[:1], way[:-1] + way[1:], way[-1:]])
        self.turn = turn / np.hypot(*turn.T)[:, None]

    def at(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        x, z, a, b = (np.interp(u, self.run, g) for g in (*self.p.T, *self.turn.T))
        n = np.hypot(a, b)
        return np.stack([x - b / n * v, z + a / n * v], -1)

    def off(self, q):
        """How far each point is from the street's middle line."""
        best = np.full(len(q), 1e9)
        for a, b in zip(self.p[:-1], self.p[1:]):
            d = b - a
            t = np.clip((q - a) @ d / (d @ d), 0, 1)
            best = np.minimum(best, np.hypot(*(q - a - t[:, None] * d).T))
        return best


def rows(style, line, reach, rng):
    """Stones in courses across one street: corners in world X, Z, and what each is ("stone", "band", "rail")."""
    deep, wide, way = style["deep"], style["wide"], style["way"]
    polys, kinds = [], []
    u, n = 0.0, 0
    while u < line.run[-1]:
        h = deep * rng.uniform(0.88, 1.12)
        band = "band" in style and n % (7 if way == "arrow" else 6) == 3
        if band:
            h = 1.1 if way == "arrow" else 1.9
        w = wide * (0.55 if band and way != "arrow" else 1.6 if band else 1)
        if way == "arrow":  # two flanks that meet in the middle
            m = int(reach / w) + 1
            edges = np.r_[0, np.cumsum(w * rng.uniform(0.8, 1.2, m))]
            spans = [(s * a, s * b) for s in (1, -1) for a, b in zip(edges, edges[1:])]
        else:
            m = int(2 * reach / w) + 1
            edges = np.cumsum(w * rng.uniform(0.78, 1.22, m)) - reach - rng.uniform(0, w)
            spans = list(zip(edges, edges[1:]))
        for a, b in spans:
            g = 0.1 + 0.05 * rng.random()
            a, b = min(a, b) + g, max(a, b) - g
            us, vs = np.array((u + g, u + h - g, u + h - g, u + g)), np.array((a, a, b, b))
            if way == "arrow":
                us = us - 0.5 * np.abs(vs)
            polys.append((us, vs))
            kinds.append("band" if band else "stone")
        u, n = u + h, n + 1
    if not polys:
        return [], []
    us, vs = (np.array([p[k] for p in polys]) for k in (0, 1))
    pts = line.at(us.ravel(), vs.ravel()).reshape(-1, 4, 2)
    if way != "planks":
        pts = pts + rng.uniform(-0.07, 0.07, pts.shape)
    return list(pts), kinds


def lattice(style, corner, size, rng):
    """Stones that follow no street: six-sided, or of any shape. Each is the ground nearer to its own point than to any other's."""
    s, any_ = style["deep"], style["way"] == "flags"
    up = s * math.sqrt(0.75)
    ni, nj = int(size / s) + 1, int(size / up) + 1
    i, j = np.meshgrid(np.arange(ni), np.arange(nj), indexing="ij")
    at = np.stack([(i + 0.5 * (j % 2)) * s, j * up], -1) + corner
    at += rng.uniform(-1, 1, at.shape) * s * (0.36 if any_ else 0.035)
    big = s * 1.4
    square = np.array([(-big, -big), (-big, big), (big, big), (big, -big)])

    def stone(i, j):
        c, gap = at[i, j], rng.uniform(0.1, 0.2)
        poly = list(square + c)
        for a in range(max(i - 2, 0), min(i + 3, ni)):
            for b in range(max(j - 2, 0), min(j + 3, nj)):
                d = at[a, b] - c
                far = math.hypot(*d)
                if far < 1e-6 or far > 2 * big or not poly:
                    continue
                d = d / far
                poly = cut(poly, [far / 2 - gap - (q - c) @ d for q in poly])
        return poly
    return at, stone


def main(town):
    style, C = STYLES[town], TOWNS[town]
    kit, rng = Set(f"city_{town}_streets"), np.random.default_rng(53)
    survey = build_land.Survey()
    name = next(n for n in survey.plans if n.lower().replace(" ", "_") == town)
    plan = survey.plans[name]
    centre = np.array(plan["centre"][0], float)
    ways = next(w for n, w in survey.near_ways(centre[:1], centre[1:]) if n == name)
    size = len(ways.deep)
    far = size / 2 * 0.97

    def deep(q):
        """How far inside the ground to be paved each point is."""
        q = np.asarray(q, float).reshape(-1, 2)
        return np.minimum(ways.inside(*q.T), np.hypot(*(q - centre).T) - style["hole"])

    # The land has creases that would show through a flat stone: lift the paving there by as much as the land stands above a straight line across it.
    x_, z_ = (np.arange(c, c + size, 2.0) for c in ways.corner)
    grid = np.stack(np.meshgrid(x_, z_, indexing="ij"), -1)
    want = deep(grid).reshape(grid.shape[:2]) > -5
    land = np.full(want.shape, np.nan)
    for i, j in np.argwhere(want):
        land[i, j] = ground(x_[i], z_[j])
    lift = np.zeros(want.shape)
    for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
        lift = np.fmax(lift, np.nan_to_num(land - (np.roll(land, (a, b), (0, 1)) + np.roll(land, (-a, -b), (0, 1))) / 2))
    lift = np.max([np.roll(lift, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0).clip(0, MOST_LIFT)
    seen = {}

    def tall(x, z):
        key = (round(float(x), 2), round(float(z), 2))
        if key not in seen:
            here = ground(*key)
            level, much = (float(g[0]) for g in ways.at(np.array(key[:1]), np.array(key[1:])))
            i, j = (int(np.clip(round((k - c) / 2), 0, len(lift) - 1)) for k, c in zip(key, ways.corner))
            seen[key] = max(level, here) if much > 0.5 and level - here < MOST_LIFT else here + lift[i, j]
        return seen[key]

    beds, stones, edges = {}, {}, []

    def cell(p):
        return int(p[0] // CELL), int(p[1] // CELL)

    # The bed.
    n = int(size / NET)
    corner = ways.corner
    net = np.stack(np.meshgrid(np.arange(n + 1) * NET + corner[0], np.arange(n + 1) * NET + corner[1], indexing="ij"), -1)
    inside = deep(net).reshape(n + 1, n + 1)
    paved = 0
    for i, j in np.argwhere(np.max([inside[:-1, :-1], inside[1:, :-1], inside[:-1, 1:], inside[1:, 1:]], 0) > 0):
        pick = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
        poly = cut([net[q] for q in pick], [inside[q] for q in pick])
        if len(poly) < 3 or area(poly) < 0.05:
            continue
        paved += area(poly)
        c = shade(style["bed"], 0.94 + 0.12 * rng.random())
        beds.setdefault(cell(net[i, j] + NET / 2), Shape()).poly([(q[0], tall(*q) + BED_UP, q[1]) for q in poly], [(0, k, k + 1) for k in range(1, len(poly) - 1)], [c] * (len(poly) - 2))
        on = [min(inside[q] for q in pick) < 0 and abs(v) < 0.02 for v in deep(poly)]
        edges += [(poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly)) if on[k] and on[(k + 1) % len(poly)]]

    # The stones.
    lines, halves = chains(survey.segs, centre, far)
    lines = [Line(p) for p in lines]
    for path in ways.links:  # the ways to houses no road reaches
        seg = np.concatenate([[(*a, 0, *b, 0, 5.5) for a, b in zip(path[:-1], path[1:])]])
        more, half = chains(seg, centre, far)
        lines, halves = lines + [Line(p) for p in more], halves + half
    count, laid = 0, []

    def lay(poly, kind, tint, up=0.0):
        nonlocal count
        poly = tidy(poly)
        if len(poly) < 3 or area(poly) < (0.7 if style["way"] == "planks" else 1.4):
            return
        q = np.array(poly)
        middle, m = q.mean(0), len(q)
        x, z = q.T
        if x @ np.roll(z, -1) - z @ np.roll(x, -1) > 0:  # the top must look up
            q = q[::-1]
        laid.append(q)
        top = STONE_UP + rng.uniform(-0.05, 0.03) + up
        inner = [p + (middle - p) * min(0.4, 0.15 / max(0.4, np.hypot(*(middle - p)))) for p in q]
        high = [tall(*p) for p in q]
        p3 = [(p[0], h, p[1]) for p, h in zip(q, high)] + [(p[0], h + top, p[1]) for p, h in zip(inner, high)]
        stones.setdefault(cell(middle), Shape()).poly(p3, [tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], [tint] + [shade(tint, 0.78)] * m)
        count += 1

    def colour(kind, at, edge):
        if kind == "band":
            return shade(style["band"], rng.uniform(0.9, 1.1))
        c = mix(style["tones"][int(rng.integers(4))], style["tones"][0], rng.uniform(0, 0.6))
        if edge < 2.4 or rng.random() < 0.05:
            c = mix(c, style["odd"], rng.uniform(0.15, 0.6))
        return shade(c, rng.uniform(0.92, 1.08))

    def missing(at, edge):
        """Fewer stones towards the end of the town, and none in a drift."""
        out = np.hypot(*(at - centre)) / far
        chance = style["gone"] + 0.75 * np.clip((out - 0.8) / 0.17, 0, 1) ** 2
        if "snow" in style:
            wave = math.sin(at[0] / 19 + 2 * math.sin(at[1] / 31)) + math.sin(at[1] / 23 + 1.7 * math.sin(at[0] / 27))
            chance += 0.95 if wave > 1.15 else style["snow"] * (edge < 3)
        return rng.random() < chance

    if style["way"] in ("flags", "six"):
        at, stone = lattice(style, corner, size, rng)
        far_in = deep(at).reshape(at.shape[:2])
        for i, j in np.argwhere(far_in > -style["deep"] * 0.6):
            edge = far_in[i, j]
            if missing(at[i, j], edge):
                continue
            poly = stone(i, j)
            if edge < style["deep"] * 1.2 and len(poly) > 2:
                poly = cut(poly, deep(poly), 0.12)
            lay(poly, "stone", colour("stone", at[i, j], edge))
    else:
        for k, line in enumerate(lines):
            polys, kinds = rows(style, line, 110, rng)
            if not polys:
                continue
            pts = np.array(polys)
            mids = pts.mean(1)
            near = np.flatnonzero((np.hypot(*(mids - centre).T) < far + 8) & (deep(mids) > -4))
            if not len(near):
                continue
            pts, kinds = pts[near], [kinds[i] for i in near]
            q = pts.reshape(-1, 2)
            mine = line.off(q)
            other = np.min([o.off(q) for i, o in enumerate(lines) if i != k], 0) if len(lines) > 1 else np.full(len(q), 1e9)
            room, inn = (other - mine).reshape(-1, 4), deep(q).reshape(-1, 4)
            for poly, kind, r, e in zip(pts, kinds, room, inn):
                mid = poly.mean(0)
                if r.max() < 0.1 or e.max() < 0.1 or area(poly) > 3 * style["deep"] * style["wide"] or missing(mid, e.min()):
                    continue
                poly = list(poly)
                if r.min() < 0.12:
                    d = np.array([line.off(np.array(poly))]) * -1 + np.min([o.off(np.array(poly)) for i, o in enumerate(lines) if i != k], 0)
                    poly = cut(poly, d[0], 0.12)
                if len(poly) > 2:
                    e_ = deep(poly)
                    if e_.min() < 0.12:
                        poly = cut(poly, e_, 0.12)
                if len(poly) > 2:
                    lay(poly, kind, colour(kind, mid, e.min()), 0.05 if kind == "band" else 0)
        # Courts and corners past the end of every street get straight courses of their own.
        bare = (inside > 0.4) & (np.hypot(*(net - centre).transpose(2, 0, 1)) < far * 0.84)
        for ground_ in laid:
            low, high = (np.floor((ground_.min(0) - corner) / NET).astype(int) - 1, np.ceil((ground_.max(0) - corner) / NET).astype(int) + 2)
            part = tuple(slice(max(q, 0), max(w, 0)) for q, w in zip(low, high))
            spots = net[part]
            hit = np.ones(spots.shape[:2], bool)
            for m in range(len(ground_)):
                q, w = ground_[m], ground_[(m + 1) % len(ground_)]
                hit &= (w[0] - q[0]) * (spots[..., 1] - q[1]) - (w[1] - q[1]) * (spots[..., 0] - q[0]) < 0.35 * np.hypot(*(w - q))
            bare[part] &= ~hit
        visited, courts = np.zeros(bare.shape, bool), 0
        for i, j in np.argwhere(bare):
            if visited[i, j]:
                continue
            todo, court = [(i, j)], []
            visited[i, j] = True
            while todo:
                q = todo.pop()
                court.append(q)
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    w = q[0] + d[0], q[1] + d[1]
                    if 0 <= w[0] < bare.shape[0] and 0 <= w[1] < bare.shape[1] and bare[w] and not visited[w]:
                        visited[w] = True
                        todo.append(w)
            if len(court) * NET * NET < 40:
                continue
            courts += 1
            spots = np.array([net[q] for q in court])
            middle = spots.mean(0)
            along = np.linalg.svd(spots - middle, full_matrices=False)[2][0]
            reach_ = float(np.abs(spots - middle).max()) * 1.5 + 6
            taken = {tuple(q) for q in court}
            polys, kinds = rows(style, Line(np.array([middle - along * reach_, middle, middle + along * reach_])), reach_, rng)
            for poly, kind in zip(polys, kinds):
                spot = tuple(np.round((poly.mean(0) - corner) / NET).astype(int))
                if spot not in taken:
                    continue
                poly, e = list(poly), deep(np.array(poly))
                if e.min() < 0.12:
                    poly = cut(poly, e, 0.12)
                if len(poly) > 2:
                    lay(poly, kind, colour(kind, np.mean(poly, 0), e.min()), -0.06)
        print("COURTS", town, courts)
    # Rails for heavy sleds, sunk in the widest streets.
    if "rail" in style:
        wide = max(halves)
        for line, half in zip(lines, halves):
            if half < wide - 0.1:
                continue
            for u in np.arange(PAST, line.run[-1] - PAST, 5.0):
                for v in (-3.1, 3.1):
                    poly = line.at([u, u + 4.9, u + 4.9, u], [v - 0.32, v - 0.32, v + 0.32, v + 0.32])
                    if deep(poly).min() > 0.4 and np.hypot(*(poly.mean(0) - centre)) < far * 0.86:
                        lay(list(poly), "rail", shade(style["rail"], rng.uniform(0.9, 1.1)), 0.1)
    # The edge.
    kerbs = 0
    fronts = [(np.array(r["at"]), math.radians(r["yaw"]), r["wide"] / 2, r["deep"] / 2) for r in plan["lots"] + plan["landmark"]]
    for a, b in edges if style["kerb"] else ():
        mid, long = (a + b) / 2, np.hypot(*(b - a))
        if long < 0.8 or np.hypot(*(mid - centre)) > far * 0.84 or np.hypot(*(mid - centre)) < style["hole"] + 3 or min(o.off(mid[None])[0] - h for o, h in zip(lines, halves)) < 0.5:
            continue
        along = (b - a) / long
        out = np.array((-along[1], along[0]))
        if deep(mid + out)[0] > deep(mid - out)[0]:
            out = -out
        blocked = False
        for at, yaw, w, d in fronts:
            q = mid - at
            u, v = q[0] * math.cos(yaw) - q[1] * math.sin(yaw), q[0] * math.sin(yaw) + q[1] * math.cos(yaw)
            blocked |= abs(u) < w + 1 and -d - 1.5 < v < d + 9
        if blocked:
            continue
        for n in range(k := max(1, round(long / 2.7))):
            p = [a + along * long * (n + e) / k for e in (0.02, 0.98)]
            c = shade(mix(style["kerb"], style["odd"], 0 if rng.random() < 0.6 else 0.35), rng.uniform(0.9, 1.08))
            v3 = []
            for w, h in ((-0.42, -0.5), (0.42, -0.5), (0.34, 0.38), (-0.34, 0.38)):
                v3 += [(*(q := t + out * w)[:1], tall(*q) + h, q[1]) for t in p]
            quads = [(6, 7, 5, 4), (0, 1, 7, 6), (4, 5, 3, 2), (0, 6, 4, 2), (1, 3, 5, 7)]
            v_ = np.array(v3)
            f = quads[0]
            if np.cross(v_[f[1]] - v_[f[0]], v_[f[2]] - v_[f[0]])[1] < 0:
                quads = [g[::-1] for g in quads]
            stones.setdefault(cell(mid), Shape()).poly(v3, quads, [c] + [shade(c, 0.84)] * 4)
            kerbs += 1
    for kind, table in (("BED", beds), ("STONES", stones)):
        for (i, j), s in sorted(table.items()):
            v = np.array(s.verts)
            up = np.array([np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])[1] for f in s.faces]) if kind == "BED" else None
            if kind == "BED":
                s.faces = [f[::-1] if u < 0 else f for f, u in zip(s.faces, up)]
            home = np.array([(i + 0.5) * CELL, round(float(v[:, 1].mean())), (j + 0.5) * CELL])
            v = v - home
            mids = np.array([v[list(f)].mean(0)[[0, 2]] for f in s.faces])
            tris = np.array([len(f) - 2 for f in s.faces])
            parts = max(1, math.ceil(tris.sum() / 9000))  # over the limit of one mesh: strips from north to south
            order = np.argsort(mids[:, 1], kind="stable")
            share = np.minimum((np.cumsum(tris[order]) - 1) * parts // tris.sum(), parts - 1)
            for part in range(parts):
                keep = order[share == part]
                used = sorted({a for f in keep for a in s.faces[f]})
                new = {a: b for b, a in enumerate(used)}
                name_ = f"{style['tag']}_{kind}_{i + 90:03}_{j + 90:03}{'ABCDEF'[part] if parts > 1 else ''}"
                kit.mesh(name_, Shape().poly(v[used], [tuple(new[a] for a in s.faces[f]) for f in keep], [s.colors[f] for f in keep]), solid=False)
                kit.place(name_, home[0], home[2], 0, y=float(home[1]))
    kit.free(*kit.meshes)
    print("STREETS", town, round(paved), "square studs", count, "stones", kerbs, "kerbs")
    kit.finish()
