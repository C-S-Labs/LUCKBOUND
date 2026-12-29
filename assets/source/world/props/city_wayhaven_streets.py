"""Wayhaven's paving: the square, the ring streets of the lower city, the ways to its gates, the King's road, the parade ground and the streets
of the upper city.

Two layers follow the land. The bed is one thin joined surface in the colour of packed earth and mortar (WP_BED_*, seen from far off); on it lie single
flagstones with worn edges (WP_STONES_*, only worth showing near). Courses curve round whatever a street curves round: the plaza below, the castle
above. Nobody stands on either: the land under them carries people, and the stones are a hand's breadth higher.

Where it is paved comes from continent/wayhaven.json (in front of every house), castle_hill.py (the ways) and the gates. One mesh per 96-stud square.
"""
import math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import Set, Shape, ground
import build_land
import castle_hill as hill  # prop_tools puts the continent folder on the path
import townhouse as th
from sculpt_tools import mix
from street_level import GATES, GRID, LOTS, PLAN, _map, lanes, paved, street_map  # noqa: F401  lanes too: the other sets of the city ask for these here
from town_wayhaven import shade

BED, FLAG, WARM, DARK, MOSS, INDIGO = 0x6E6872, 0xA39DB0, 0xB4A79C, 0x7F7990, 0x6F7F4E, 0x5A548C
CELL = 96
BED_UP, STONE_UP = 0.07, 0.19  # over the land
MOST_LIFT = 0.4  # how far paving outside the city may rise over a crease in the land
NEAR = 470  # up to here the courses of stone run round the plaza, past it round the castle
COMPASS = 57.5  # the star in the plaza fills its middle (city_wayhaven_walls.py)
rng = np.random.default_rng(41)


def slots():
    """Both ends of every slot between rows that stand back to back, for a gate: place, which way out is, and whether it is in the upper city."""
    if not _map:
        _map.append(street_map())
    slot, out = _map[0][1], []
    pairs = {}
    for r in PLAN["rows"]:
        at = np.array(r["at"])
        pairs.setdefault(min((0, 1), key=lambda k: abs(np.hypot(*(at - (hill.PLAZA, hill.HILL)[k])) - r["radius"])), set()).add(r["radius"])
    for k, radii in pairs.items():
        middle, radii = (hill.PLAZA, hill.HILL)[k], sorted(radii)
        for a, b in [(a, b) for a in radii for b in radii if 26 < b - a < 30]:
            m, n = (a + b) / 2, round(math.pi * (a + b) * 2)
            t = np.arange(n) * 2 * math.pi / n
            p = middle + m * np.c_[np.sin(t), np.cos(t)]
            i = np.clip(np.round(p - GRID[:2]).astype(int), 0, (GRID[2] - 1, GRID[3] - 1))
            on = slot[i[:, 0], i[:, 1]]
            for d in range(1, 13):  # the wedge between two fronts of a curved row does not end a slot
                on = on | np.roll(on, d) & np.roll(on, d - 13)
            first = np.flatnonzero(on & ~np.roll(on, 1))
            last = np.flatnonzero(on & ~np.roll(on, -1))
            for f in first:
                e = f + min((x - f) % n for x in last)
                if (e - f) / 2 > 14:  # points are half a stud apart
                    for q, w in ((f + 4, -1), (e - 4, 1)):
                        q %= n
                        out.append((p[q], np.array((math.cos(t[q]), -math.sin(t[q]))) * w, k == 1 and m < 450 and hill.above(*p[q]) > 0))
    return out


def to_edge(p, reach=2.6):
    """Points near the edge of the paving, moved onto it, so that a street ends in a clean line and not in steps."""
    d = paved(p)
    e = 0.4
    slope = np.c_[paved(p + (e, 0)) - paved(p - (e, 0)), paved(p + (0, e)) - paved(p - (0, e))] / (2 * e)
    long = np.maximum((slope ** 2).sum(1), 0.25)
    move = -(d / long)[:, None] * slope
    far = np.hypot(*move.T)
    return np.where((far < reach)[:, None], p + move, p)


def kerbs(edges, tall):
    """Low edge stones along a street, wherever a street meets a lawn and not a wall. edges are ((a, b), square); gives (square, corners, colour)."""
    a, b = np.array([e[0][0] for e in edges]), np.array([e[0][1] for e in edges])
    where = [e[1] for e in edges]
    long = np.hypot(*(b - a).T)
    along = (b - a) / np.maximum(long, 0.01)[:, None]
    out = np.c_[-along[:, 1], along[:, 0]]
    mid = (a + b) / 2
    out *= np.where(paved(mid + out * 1.2) > paved(mid - out * 1.2), -1, 1)[:, None]
    m = mid + out * 1.4
    ok = (long > 0.8) & (paved(m) < -0.4) & (hill.off_way(*m.T) > 1.8) & (np.min([np.hypot(*(m - g).T) for g in GATES], 0) > 24)
    for at, yaw, half, _ in LOTS:
        q = m - at
        x, z = q[:, 0] * math.cos(yaw) - q[:, 1] * math.sin(yaw), q[:, 0] * math.sin(yaw) + q[:, 1] * math.cos(yaw)
        ok &= ~((np.abs(x) < half + 0.8) & (z > -13) & (z < 11))
    for i in np.flatnonzero(ok):
        k = max(1, round(long[i] / 2.6))
        for n in range(k):
            ends = [a[i] + along[i] * long[i] * (n + e) / k for e in (0.02, 0.98)]
            corners = []
            for w, h in ((-0.32, 0.36), (0.32, 0.36), (-0.4, 0.28), (0.4, 0.28), (-0.4, -0.5), (0.4, -0.5)):
                corners += [((q := t + out[i] * w)[0], tall(*q) + h, q[1]) for t in ends]
            yield where[i], corners, shade(th.tone(mix(th.STONE_PALE, MOSS, 0 if rng.random() < 0.7 else rng.uniform(0.15, 0.4)), 0.06), 0.84)


_level = []


def city_level():
    if not _level:
        survey = build_land.Survey()
        survey.street(np.array([hill.PLAZA[0]]), np.array([hill.PLAZA[1]]), np.zeros(1))  # works the levels out
        _level.append(survey.city_level)
    return _level[0]


def surface(x, z):
    """What a thing in the street stands on: the level the street was given, or the land where nothing is paved."""
    here = ground(x, z)
    if paved(np.array([[x, z]], float))[0] < 0:
        return here
    flat, much = city_level().one(float(x), float(z))
    return max(flat, here) if much > 0.5 else here


def course_rows(low, high):
    """Radii between rows of stones, no two rows quite the same depth."""
    out, r = [low], low
    while r < high:
        r += rng.uniform(2.7, 3.7) * (1.18 if r > 250 else 1)  # broader slabs away from the square
        out.append(r)
    return out


def main():
    kit = Set("city_wayhaven_streets")
    kit.grade = th.outer  # the outer town has its own colours
    beds, stones = {}, {}
    count, edge_of = [0, 0], {}

    def cell(p):
        return int(p[0] // CELL), int(p[1] // CELL)

    seen = {}

    # Where the land has a crease between two corners of a stone it would show through. So the paving is lifted there by as much
    # as the land stands above a straight line laid across it.
    x_, z_ = np.arange(-1000, 460, 2.0), np.arange(360, 1760, 2.0)
    grid = np.stack(np.meshgrid(x_, z_, indexing="ij"), -1)
    want = paved(grid.reshape(-1, 2)).reshape(grid.shape[:2]) > -5
    land = np.full(want.shape, np.nan)
    for i, j in np.argwhere(want):
        land[i, j] = ground(x_[i], z_[j])
    lift = np.zeros(want.shape)
    for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
        over = land - (np.roll(land, (a, b), (0, 1)) + np.roll(land, (-a, -b), (0, 1))) / 2
        lift = np.fmax(lift, np.nan_to_num(over))
    lift = np.max([np.roll(lift, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0).clip(0, MOST_LIFT)

    level = city_level()

    def tall(x, z):
        key = (round(x, 2), round(z, 2))
        if key not in seen:
            a, b = (key[0] - x_[0]) / 2, (key[1] - z_[0]) / 2
            i, j = int(a), int(b)
            a, b = a - i, b - j
            up = (lift[i, j] * (1 - a) + lift[i + 1, j] * a) * (1 - b) + (lift[i, j + 1] * (1 - a) + lift[i + 1, j + 1] * a) * b
            here = ground(*key)
            flat, much = level.one(*key)
            seen[key] = max(flat, here) if much > 0.5 else here + up  # on the level the street was given, not on whatever the land's triangles make of it
        return seen[key]

    for middle, low, high, part in ((hill.PLAZA, 4, 640, "town"), (hill.HILL, hill.BANK, hill.WALL_R + 8, "upper"), (hill.HILL, hill.BANK, 580, "back")):
        lower = part == "town"

        def on(r, t):
            return np.array([middle[0] + math.sin(t) * r, middle[1] + math.cos(t) * r])

        def ours(q):
            """Each part's courses run up to where the next one's begin."""
            upper, near = hill.above(*q.T) > 0, (np.hypot(*(q - hill.PLAZA).T) < NEAR) | (np.hypot(*(q - hill.HILL).T) > 578)
            return upper if part == "upper" else ~upper & (near if lower else ~near)
        # The bed: a joined net, finer than the land's own triangles.
        for r0 in np.arange(low, high, 4.0):
            n = max(8, round(2 * math.pi * (r0 + 2) / 4.0 / 24) * 24) if r0 > 60 else 96
            n = 96 * max(1, round(n / 96))
            t = np.arange(n + 1) * 2 * math.pi / n
            mid = np.array([on(r0 + 2, a + math.pi / n) for a in t[:-1]])
            low_, top_ = (to_edge(np.array([on(r, a) for a in t])) for r in (r0, r0 + 4))
            ok = (paved(mid) > 0.4) & ours(mid)
            for k in np.flatnonzero(ok):
                quad = [low_[k], top_[k], top_[k + 1], low_[k + 1]]
                for a, b in zip(quad, quad[1:] + quad[:1]):
                    key = tuple(sorted((tuple(np.round(a, 2)), tuple(np.round(b, 2)))))
                    edge_of[key] = None if key in edge_of else cell(mid[k])
                s = beds.setdefault(cell(mid[k]), Shape())
                c = shade(BED, 0.95 + 0.1 * rng.random())
                s.poly([(q[0], tall(*q) + BED_UP, q[1]) for q in quad], [(0, 1, 2), (0, 2, 3)], [c, c])
        # The stones.
        rows = course_rows(low, high)
        for row, (r0, r1) in enumerate(zip(rows, rows[1:])):
            m = (r0 + r1) / 2
            n = max(6, round(2 * math.pi * m / (rng.uniform(4.1, 5.0) * (1.15 if m > 250 else 1))))
            t = (np.arange(n) + rng.uniform(-0.2, 0.2, n) + 0.5 * (row % 2)) * 2 * math.pi / n
            t = np.r_[t, t[0] + 2 * math.pi]
            mids = np.array([on(m, (a + b) / 2) for a, b in zip(t, t[1:])])
            deep = np.where(ours(mids), paved(mids), -15)  # never a stone on the next part's street: it lays its own
            far = np.hypot(*(mids - hill.PLAZA).T)
            band = lower and 60 < m < 91 and row % 5 == 2  # quiet dark rings round the star
            for k in np.flatnonzero(deep > -1.4):
                star = far[k] < COMPASS  # under the star the stones lie lower, and none is missing
                if far[k] < 18.6:
                    continue
                worn = deep[k] < 2.4 and not star
                if not star and rng.random() < (0.02 if worn else 0.008):  # gone, or sunk under the earth
                    continue
                edge = 0.09 + 0.05 * rng.random()
                g = edge / m
                pts = [on(r, a) + rng.uniform(-0.07, 0.07, 2) for r, a in ((r0 + edge, t[k] + g), (r1 - edge, t[k] + g), (r1 - edge, t[k + 1] - g), (r0 + edge, t[k + 1] - g))]
                if worn:  # cut to the edge of the street, so its paving fills it from side to side
                    d_ = paved(np.array(pts))
                    if (d_ > 0.5).sum() < 2 and deep[k] < 0.3:
                        continue
                    cut = to_edge(np.array(pts), 4.5)
                    pts = [q if d > 0.12 else c_ for q, c_, d in zip(pts, cut, d_)]
                    x4, z4 = np.array(pts).T
                    if abs(x4 @ np.roll(z4, -1) - z4 @ np.roll(x4, -1)) / 2 < 1.2 or min(np.hypot(*(a - b)) for a, b in zip(pts, pts[1:] + pts[:1])) < 0.25:
                        continue
                middle_ = np.mean(pts, 0)
                top = 0.16 + rng.uniform(-0.02, 0.02) if star else STONE_UP + rng.uniform(-0.05, 0.03)
                inner = [q + (middle_ - q) * min(0.4, 0.16 / max(0.4, np.hypot(*(middle_ - q)))) for q in pts]
                p3 = [(q[0], tall(*q) + 0.0, q[1]) for q in pts] + [(q[0], tall(*q) + top, q[1]) for q in inner]
                c = INDIGO if band else mix(FLAG, (WARM, DARK, FLAG)[int(rng.integers(3))], rng.uniform(0, 0.75))
                if worn or rng.random() < 0.05:
                    c = mix(c, MOSS, rng.uniform(0.1, 0.45))
                c = shade(c, rng.uniform(0.93, 1.07))
                s = stones.setdefault(cell(middle_), Shape())
                s.poly(p3, [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], [c] + [shade(c, 0.8)] * 4)
                count[0] += 1
    for where, corners, c in kerbs([e for e in edge_of.items() if e[1]], tall):
        stones.setdefault(where, Shape()).hull(corners, c)
        count[1] += 1
    for kind, table in (("BED", beds), ("STONES", stones)):
        for (i, j), s in sorted(table.items()):
            v = np.array(s.verts)
            n_ = np.array([np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]) for f in s.faces[:4000]])
            if kind == "BED" and (n_[:, 1] < 0).mean() > 0.5 or kind == "STONES" and n_[0, 1] < 0:
                s.faces = [f[::-1] for f in s.faces]
            at = np.array([(i + 0.5) * CELL, round(float(v[:, 1].mean())), (j + 0.5) * CELL])
            s.verts = [tuple(p) for p in v - at]
            size = sum(len(f) - 2 for f in s.faces)
            parts = [s]
            if size > 9500:  # over the limit of one mesh: north half and south half
                parts = []
                for side in (0, 1):
                    keep = [k for k, f in enumerate(s.faces) if (np.mean([s.verts[q][2] for q in f[:4]]) > 0) == bool(side)]
                    parts.append(Shape().poly(s.verts, [s.faces[k] for k in keep], [s.colors[k] for k in keep]))
            for q, part in enumerate(parts):
                used = sorted({a for f in part.faces for a in f})
                new = {a: b for b, a in enumerate(used)}
                name = f"WP_{kind}_{i + 20:02}_{j + 20:02}{'AB'[q] if len(parts) > 1 else ''}"
                kit.mesh(name, Shape().poly([part.verts[a] for a in used], [tuple(new[a] for a in f) for f in part.faces], part.colors), solid=False)
                kit.place(name, at[0], at[2], 0, y=float(at[1]))
    kit.free(*kit.meshes)
    print("STREETS", len(beds), "squares", count[0], "stones", count[1], "kerbs")
    kit.finish()


if __name__ == "__main__":
    main()
