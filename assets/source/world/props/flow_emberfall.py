"""Emberfall's moving fire: the lava on the volcano, and the grass burning along the edge of the fire (docs/biomes/EMBERFALL.md, 5.3,
5.4 and 5.10).

The land only has the lava painted on it (biomes/emberfall.py), so the surfaces that move are made here from the finished land
mesh itself, a stud above it: the lake, the run through the break in the rim and down the cone, and a loose raft over every raft
of crust in the lake. Run this again after any change to that land. The other two tongues have set hard, so nothing moves on them.

A grass fire is a few burning clumps set side by side along the line the land's own colours give the fire, char behind and dry
grass in front, never near a road, town, landmark or entrance. Run as prop_tools.py says.
"""
import json, math, pathlib, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import prop_tools  # noqa: E402
from prop_tools import ROOT, Set, ground  # noqa: E402
from town_cinder_quay import CHAR, CHAR_GREY, Build, Quay, coals, flames, sparks, tongue  # noqa: E402
import build_land  # noqa: E402

LAND = build_land.LAND[build_land.BIOMES.index("Emberfall")]
CX, CZ, LAKE = LAND.CX, LAND.CZ, LAND.LAKE
TILES = ((4, -1), (5, -1), (4, 0), (5, 0))
MELT, CRUST = (0xFF6E2B, 0xFF6424, 0xFF7B32), (0x2F2A2E, 0x373136, 0x282429, 0x423A3C)
STRAW, SINGED = (0xAA9252, 0x957848, 0xB59C5C), (0x75553A, 0x553F35)
FRONTS, APART = 7, 520  # how many grass fires, and studs between them


class Flow(Set):
    def _render(self, folder):
        """Only the land the pictures look at: the set reaches across the whole biome."""
        folder.mkdir(parents=True, exist_ok=True)
        tiles = {(int((x + a) // 1024), int((z + b) // 1024)) for _, (x, _, z) in self.views.values() for a in (-300, 300) for b in (-300, 300)}
        for key in sorted(tiles):
            build_land.add_mesh(f"ground_{key[0]}_{key[1]}", prop_tools._survey, *build_land.build_tile(prop_tools._survey, *key)[:4])
        build_land.render_views(self.views, folder)


# ---------------------------------------------------------------- lava
def lava():
    """The finished land round the crater: points, faces, and which faces are painted molten."""
    s, pts, faces, hot, n = prop_tools._survey, [], [], [], 0
    for key in TILES:
        p, y, tri, _, _ = build_land.build_tile(s, *key)
        col = build_land.paint(s, p, y, tri)
        pts.append(np.stack([p[:, 0] - CX, y - LAKE, p[:, 1] - CZ], 1))
        faces.append(tri + n)
        hot.append((col[:, 0] > 0.45) & (col[:, 0] > 2 * col[:, 1]))
        n += len(p)
    v, tri, hot = np.concatenate(pts), np.concatenate(faces), np.concatenate(hot)
    _, first, back = np.unique(np.round(v, 2), axis=0, return_index=True, return_inverse=True)  # tiles share their border points
    tri = back.reshape(-1)[tri]
    up = np.cross(v[first][tri[:, 1]] - v[first][tri[:, 0]], v[first][tri[:, 2]] - v[first][tri[:, 0]])[:, 1]
    tri[up < 0] = tri[up < 0][:, ::-1]
    return v[first], tri, hot


def joined(tri):
    """A number per face, the same for all faces that hang together."""
    group, at = np.arange(len(tri)), {}
    def root(k):
        while group[k] != k:
            group[k] = group[group[k]]
            k = group[k]
        return k
    for f, t in enumerate(tri):
        for p in t:
            group[root(f)] = root(at.setdefault(int(p), f))
    return np.array([root(k) for k in range(len(tri))])


def sheet(v, tri, lift, edge, skirt, split=False, level=None):
    """The given faces again, raised by lift along the ground's own normal (by edge at the rim), with a wall going down into the
    land all round and a floor to close it. split halves every edge first. level holds everything at one height or lower."""
    v = v.copy()
    if level is not None:
        v[:, 1] = np.minimum(v[:, 1], level)
    if split:
        mid, pts, cut = {}, v.tolist(), []
        def half(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(pts)
                pts.append(((v[a] + v[b]) / 2).tolist())
            return mid[k]
        for a, b, c in tri.tolist():
            d, e, f = half(a, b), half(b, c), half(c, a)
            cut += [(a, d, f), (d, b, e), (f, e, c), (d, e, f)]
        v, tri = np.array(pts), np.array(cut)
    used, tri = np.unique(tri, return_inverse=True)
    v, tri = v[used], tri.reshape(-1, 3)
    face = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    nrm = np.zeros_like(v)
    for k in range(3):
        np.add.at(nrm, tri[:, k], face)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    ways = {(int(t[k]), int(t[(k + 1) % 3])) for t in tri for k in range(3)}
    rim = [(a, b) for a, b in ways if (b, a) not in ways]
    outer = np.zeros(len(v), bool)
    outer[[p for e in rim for p in e]] = True
    ripple = 0.35 * np.sin(v[:, 0] * 0.31 + v[:, 1] * 0.17) * np.cos(v[:, 2] * 0.27 - v[:, 1] * 0.13)
    top = v + nrm * np.where(outer, edge, lift + ripple)[:, None]
    low = v - nrm * skirt
    s, n = Build(), len(v)
    tone = np.random.default_rng(3).choice(3, len(tri), p=(0.6, 0.25, 0.15))
    s.poly(np.concatenate([top, low]), tri.tolist() + [f for a, b in rim for f in ((b, a, n + a), (b, n + a, n + b))] + (tri[:, ::-1] + n).tolist(),
           [MELT[k] for k in tone] + [0xF0561C] * (2 * len(rim) + len(tri)))
    return s


def outline(p, grow=1.0):
    """Convex outline of points in plan, counter-clockwise, pushed outward by grow studs."""
    p = np.unique(np.round(p, 2), axis=0)
    def side(q):
        out = []
        for a in q:
            while len(out) > 1 and (out[-1] - out[-2])[0] * (a - out[-2])[1] <= (out[-1] - out[-2])[1] * (a - out[-2])[0]:
                out.pop()
            out.append(a)
        return out[:-1]
    ring = np.array(side(p) + side(p[::-1]))
    mid = ring.mean(0)
    far = np.linalg.norm(ring - mid, axis=1, keepdims=True)
    return mid + (ring - mid) * (1 + grow / np.maximum(far, 1))


def raft(ring, top, seed):
    """A plate of crust over one of the land's own: broken into two or three pieces that ride a little apart, with raised lips."""
    s, r, mid = Build(), np.random.default_rng(seed), ring.mean(0)
    fine = np.array([a + (b - a) * t for a, b in zip(ring, np.roll(ring, -1, 0)) for t in np.arange(0, 1, max(0.2, 9 / max(np.linalg.norm(b - a), 9)))])
    n = len(fine)
    cuts = sorted(r.choice(n, size=3 if n > 9 else 2, replace=False))
    heart = mid + (fine[cuts[0]] - mid) * 0.12
    for k, a in enumerate(cuts):
        b = cuts[(k + 1) % len(cuts)]
        arc = [fine[i % n] for i in range(a, b + (n if b <= a else 0) + 1)]
        if len(arc) < 2:
            continue
        piece = np.array([heart, *arc])
        own = piece.mean(0)
        piece = own + (piece - own) * (1 - 1.1 / max(np.linalg.norm(piece - own, axis=1).mean(), 4))
        up, tilt = top + r.uniform(-0.2, 0.7), r.uniform(-0.02, 0.02, 2)
        pts = []
        for q, y in ((1.05, -2.6), (1.05, up * 0.45), (0.97, up), (0.72, up + 0.5)):
            pts += [(own[0] + (x - own[0]) * q, y + ((x - own[0]) * tilt[0] + (z - own[1]) * tilt[1]) * (y > 0), own[1] + (z - own[1]) * q) for x, z in piece]
        s.hull(pts, CRUST[k % 3])
        for j in range(2):  # blocks frozen on top
            p = own + (piece[int(r.integers(1, len(piece)))] - own) * r.uniform(0.1, 0.6)
            w = r.uniform(3, 7)
            s.rock((p[0], up + 0.5, p[1]), (w * 1.3, w * 0.5, w), CRUST[int(r.integers(4))], seed * 7 + j + k, 13)
    return s


def volcano(kit):
    v, tri, hot = lava()
    mid = v[tri].mean(1)
    r = np.hypot(mid[:, 0], mid[:, 2])
    way = np.degrees(np.arctan2(mid[:, 2], mid[:, 0]))
    mouth = (np.abs(way - LAND.BREACH) < 40) & (r > 205)
    # The lake: every face of its bed and the first ring of the wall round it, held flat, so its edge runs into the rock.
    pool = (r < 330) & ~mouth & (v[tri][:, :, 1].min(1) < 1.2)
    main = joined(tri[pool])
    big = np.bincount(main).argmax()
    kit.mesh("EF_LAVA_LAKE_GLOW", sheet(v, tri[pool][main == big], 1.0, 1.0, 4, level=0.0), solid=False, anim="Pulse", effect="Glow", emit=(0, 6, 0), seat="free")
    # What runs out through the break and down the cone.
    run = hot & mouth & (r > 205)
    parts = joined(tri[run])
    sizes = np.bincount(parts)
    keep = sizes[parts] >= 2
    faces, there = tri[run][keep], r[run][keep]
    for name, near in (("EF_LAVA_MOUTH_GLOW", there < 430), ("EF_LAVA_TONGUE_GLOW", there >= 430)):
        at = v[faces[near]].reshape(-1, 3)
        kit.mesh(name, sheet(v, faces[near], 1.5, 0.6, 5, split=True), solid=False, effect="Flow", emit=at[at[:, 1].argmin()] + (0, 3, 0), seat="free")
    kit.place("EF_LAVA_LAKE_GLOW", CX, CZ, y=LAKE)
    kit.place("EF_LAVA_MOUTH_GLOW", CX, CZ, y=LAKE)
    kit.place("EF_LAVA_TONGUE_GLOW", CX, CZ, y=LAKE)
    # Rafts: one over each raft in the land, each its own mesh about its own middle.
    dark = np.nonzero(~hot & (r < 300) & (mid[:, 1] > 2.2) & (mid[:, 1] < 9))[0]
    group, count = joined(tri[dark]), 0
    for g in np.unique(group):
        p = v[np.unique(tri[dark[group == g]])]
        if np.hypot(p[:, 0], p[:, 2]).max() > 262 or len(p) < 4 or p[:, 1].max() > 11:
            continue  # part of the shore
        ring = outline(p[:, [0, 2]], 2.6)
        c = ring.mean(0)
        if np.linalg.norm(ring - c, axis=1).max() < 6:
            continue
        count += 1
        kit.mesh(f"EF_RAFT_{count:02}", raft(ring - c, p[:, 1].max() + 1.1, count), solid=False, anim="Moored", seat="free")
        kit.place(f"EF_RAFT_{count:02}", CX + c[0], CZ + c[1], y=LAKE)
    print("LAVA", len(tri[pool]), "faces of lake", len(faces), "of the run,", count, "rafts")


# ---------------------------------------------------------------- grass fires
def stalks(s, x0, x1, z0, z1, count, height, colors, seed, lean=(0.0, 0.0), width=0.15):
    """Standing grass in tussocks of eight blades, each a closed slim point, all leaning much the same way."""
    r = np.random.default_rng(seed)
    for k in range(math.ceil(count / 7)):
        x, z, tall, tone = r.uniform(x0, x1), r.uniform(z0, z1), height * r.uniform(0.75, 1.15), int(r.integers(len(colors)))
        for j in range(8):
            a = j * 2.4 + r.uniform(-0.3, 0.3)
            c, q, w, h = math.cos(a), math.sin(a), width * r.uniform(0.85, 1.35), tall * r.uniform(0.5, 1.1)
            o = 0.12 + 0.07 * j
            u, v = x + c * o, z + q * o
            s.hull([(u - q * w - c * 0.4, -1.2, v + c * w - q * 0.4), (u + q * w - c * 0.4, -1.2, v - c * w - q * 0.4), (u + c * w * 0.7, -1.2, v + q * w * 0.7), (u + (c * (0.2 + 0.07 * j) + lean[0]) * h, h, v + (q * (0.2 + 0.07 * j) + lean[1]) * h)], colors[(tone + (j == 2)) % len(colors)])
    return s


def bed(s, w, d, tones, seed, z=0.0, h=0.4):
    """Low uneven patch of burnt ground that runs out under the grass."""
    return s.drift(0, z, w, d, h + 0.45, seed, tones)


def clump():
    """Ten studs of the fire's edge: black stubble behind (-Z), the burning line, straw still standing in front (+Z)."""
    s = Quay()
    bed(s, 13, 9, (CHAR, 0x332C2A, CHAR_GREY), 3, -1.6)
    stalks(s, -5.5, 5.5, -5, -0.5, 60, 0.7, (CHAR, 0x3A322F, 0x4F4540), 4)
    stalks(s, -5.4, 5.4, -0.6, 1.4, 48, 1.6, (0x3F332C, *SINGED), 5, (0, 0.25))
    stalks(s, -5.6, 5.6, 1.4, 4.6, 78, 2.2, STRAW, 6, (0, 0.2))
    for k in range(5):
        s.rock((-4 + 2 * k, 0.0, -2.8 + (k * 7 % 3)), (1.0, 0.5, 0.8), (0x6E6862, CHAR_GREY)[k % 2], k, 10)
    return s


def bush():
    """A shrub going up: bare black limbs, a few brown leaves on the side the fire has not reached."""
    s = Quay()
    bed(s, 9, 8, (CHAR, CHAR_GREY, 0x332C2A), 8, -0.6, 0.5)
    r = np.random.default_rng(5)
    for k in range(9):
        a, h = k * 2.4, r.uniform(3.4, 5.6)
        c, q = math.cos(a), math.sin(a)
        knee = (c * h * 0.24, h * 0.5, q * h * 0.24)
        s.beam((c * 0.3, -0.8, q * 0.3), knee, 0.34, CHAR, 5)
        s.hull([np.array(knee) + d for d in ((0.15, 0, 0), (-0.15, 0, 0.1), (0, 0, -0.15))] + [(c * h * 0.52, h, q * h * 0.52)], 0x3A322F)
        s.hull([np.array(knee) + d for d in ((0.1, 0, 0), (-0.1, 0, 0.1), (0, 0, -0.1))] + [(c * h * 0.3 - q * 1.4, h * 0.82, q * h * 0.3 + c * 1.4)], CHAR)
        if q > 0.1:
            s.rock((c * h * 0.42, h * 0.8, q * h * 0.42), (1.7, 1.2, 1.6), (0x6A4A33, 0x7A5E3C)[k % 2], k, 12)
    stalks(s, -4, 4, 1.8, 4.2, 42, 2.0, (*STRAW, SINGED[0]), 9, (0, 0.2))
    return s


def fence():
    """The end of a field fence: two rails down and burning, one post still sound."""
    s = Quay()
    bed(s, 14, 7, (CHAR, 0x332C2A, CHAR_GREY), 12, -0.8, 0.35)
    for x, h, c in ((-5.4, 4.4, 0x6B5340), (0, 3.6, 0x3A322F), (5.2, 1.9, CHAR)):
        s.beam((x, -1.6, 0), (x + 0.15, h, 0.1), 0.75, c, 6)
        s.hull([(x + 0.15 + a, h + b, 0.1 + d) for a, b, d in ((-0.3, -0.1, -0.3), (0.3, -0.1, 0.3), (-0.3, -0.1, 0.3), (0.3, -0.1, -0.3), (0.05, 0.4, 0))], c)
    s.beam((-6.8, 3.4, 0.45), (0.3, 2.9, 0.4), 0.5, 0x5A4636, 5).beam((-6.6, 1.8, 0.45), (0.8, 0.5, 0.9), 0.5, 0x3F332C, 5)
    s.beam((0.2, 2.6, 0.3), (6.4, 0.3, 1.4), 0.5, CHAR, 5).beam((1.4, 0.2, -1.0), (6.8, 0.35, 0.2), 0.48, CHAR, 5)
    stalks(s, -6, 6, 1.4, 3.8, 60, 2.1, (*STRAW, SINGED[0]), 13, (0, 0.2))
    stalks(s, -6, 6, -3.4, -0.6, 42, 0.7, (CHAR, 0x4F4540), 14)
    return s


def line_of_fire(seed, long=9.0):
    """Low flames in a row along X, all leaning the way the fire runs (+Z), with a few taller licks."""
    s, r = Build(), np.random.default_rng(seed)
    for k in range(15):
        x = (k / 14 - 0.5) * long
        h = r.uniform(1.3, 2.5) * (1.8 if k in (4, 9) else 1) * (1 - 0.4 * abs(k / 7 - 1))
        tongue(s, (x, -0.2, r.uniform(-0.6, 0.6)), h, h * 0.3 + 0.38, (r.uniform(-0.12, 0.12), 0.34), k * 1.9 + seed)
    return s


def rank(x, z):
    """How far the ground at each point has burnt: see biomes/emberfall.py."""
    return LAND.burn(np.asarray(x, float), np.asarray(z, float))


def keep_out():
    """(x, z, clear) for every town, landmark, entrance, approach path, dock, and everything another set has already put down."""
    p, out = prop_tools._survey.places, []
    out += [(t["x"] * 16, -t["y"] * 16, r) for group, r in (("towns", 330), ("landmarks", 300)) for t in p[group]]
    out += [(t["pad"][0] * 16, -t["pad"][1] * 16, 200) for t in p["landmarks"] if "pad" in t]
    out += [(t["x"] * 16, -t["y"] * 16, t["radius"] * 16 + 60) for t in p["sites"]]
    paths = json.loads((build_land.HERE.parent / "entrances/sites.json").read_text(encoding="utf-8"))["paths"]
    out += [(q[0] * 16, -q[1] * 16, 70) for v in paths.values() for q in v["path"]] + [(q[0] * 16, -q[1] * 16, 60) for d in p["docks"] for q in d]
    for table in sorted((ROOT / "assets/export/world/props").glob("*/placements.json")):
        if not table.parent.name.startswith(("cover_", "flow_")):
            out += [(q["at"][0], q["at"][2], 45) for q in json.loads(table.read_text(encoding="utf-8"))["placements"]]
    return np.array(out)


def fronts(kit):
    """Pick the places, then lay clumps side by side along the burn line, each turned the way the fire is going."""
    s, r, shut = prop_tools._survey, np.random.default_rng(29), keep_out()
    x, z = r.uniform(1500, 6800, 60000), r.uniform(-2600, 2600, 60000)
    near = np.abs(rank(x, z) - 0.03) < 0.02
    x, z = x[near], z[near]
    i, j = ((q + 8192) / 32 for q in (x, z))
    ok = s.biome[np.round(j).astype(int), np.round(i).astype(int)] == build_land.BIOMES.index("Emberfall")
    ok &= np.min(np.hypot(x[:, None] - shut[None, :, 0], z[:, None] - shut[None, :, 1]) - shut[None, :, 2], 1) > 20
    x, z = x[ok], z[ok]

    def tiled(work, x, z):  # the survey looks at roads near the batch it is given, so ask tile by tile
        out, tile = np.zeros(len(x)), np.floor(x / 1024) * 100 + np.floor(z / 1024)
        for t in np.unique(tile):
            out[tile == t] = work(x[tile == t], z[tile == t])
        return out
    past = tiled(lambda a, b: s.road(a, b)[0], x, z)
    high = lambda a, b: tiled(lambda c, d: build_land.shape(s, c, d), a, b)  # noqa: E731
    slope = np.hypot(high(x + 9, z) - high(x - 9, z), high(x, z + 9) - high(x, z - 9)) / 18
    ok = (past > 48) & (slope < 0.3) & (high(x, z) > 20)
    x, z, past, slope = x[ok], z[ok], past[ok], slope[ok]
    order, chosen = np.argsort(np.abs(past - 85) + slope * 200), []
    for k in order:  # best seen from a road, but well clear of it
        if len(chosen) < FRONTS and all(math.hypot(x[k] - a, z[k] - b) > APART for a, b in chosen):
            chosen.append((x[k], z[k]))
    kinds = ("EF_BURNING_GRASS", "EF_BURNING_GRASS", "EF_BURNING_BUSH", "EF_BURNING_GRASS", "EF_BURNING_FENCE", "EF_BURNING_GRASS", "EF_BURNING_BUSH")
    total = 0
    for n, (x0, z0) in enumerate(chosen):
        for side in (1, -1):
            a, b = x0, z0
            for k in range(4 + n % 2):
                g = np.array([rank([a + 14], [b])[0] - rank([a - 14], [b])[0], rank([a], [b + 14])[0] - rank([a], [b - 14])[0]])
                g /= max(np.linalg.norm(g), 1e-9)
                if k or side > 0:
                    road = s.road(np.array([a]), np.array([b]))[0][0]
                    clear = np.min(np.hypot(shut[:, 0] - a, shut[:, 1] - b) - shut[:, 2])
                    tilt = abs(ground(a + g[1] * 5, b - g[0] * 5) - ground(a - g[1] * 5, b + g[0] * 5)) / 10
                    if road > 32 and clear > 8 and tilt < 0.32 and (k * 3 + n) % 7 != 6:
                        kind = kinds[(k * 2 + n + (side < 0)) % len(kinds)]
                        kit.place(kind, a, b, math.degrees(math.atan2(g[0], g[1])) + r.uniform(-12, 12), sink=0.15 + tilt * 2, scale=round(r.uniform(0.85, 1.15), 2))
                        total += 1
                step = 10.5
                a, b = a + g[1] * step * side, b - g[0] * step * side
                back = (0.03 - rank([a], [b])[0]) * 300  # stay on the line
                a, b = a + g[0] * np.clip(back, -5, 5), b + g[1] * np.clip(back, -5, 5)
    print("FIRES", len(chosen), "fronts", total, "clumps", [(round(a), round(b)) for a, b in chosen])
    return chosen


def main():
    kit = Flow("flow_emberfall")
    ground(CX, CZ)  # loads the survey
    volcano(kit)
    part = kit.mesh
    part("EF_FLAME_LINE_A_GLOW", line_of_fire(1), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.6, 0))
    part("EF_FLAME_LINE_B_GLOW", line_of_fire(5, 10), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.6, 0))
    part("EF_FLAME_TALL_GLOW", flames(13, 2.1, 6.2, 11, (0.05, 0.2)), solid=False, anim="Flicker", effect="Fire", emit=(0, 1, 0))
    part("EF_EMBER_BED_GLOW", coals(8.5, 2.6, 12, 8, (0xD4551F, 0xB9431A, 0xE8702F)), solid=False, anim="Pulse", effect="Embers", emit=(0, 0.8, 0))
    part("EF_SPARKS_GLOW", sparks(9, 2.6, 7.5, 2, 0.09), solid=False, anim="Float", effect="Embers", emit=(0, 2, 0))
    stub = Quay()
    for k in range(6):
        stub.rock((math.cos(k * 2.4) * 1.1, 0.2, math.sin(k * 2.4) * 0.9), (1.5, 0.9, 1.2), (CHAR, CHAR_GREY)[k % 2], k, 11)
    stub.beam((-1.4, 0.3, 0.3), (1.6, 0.9, -0.5), 0.6, CHAR, 6)
    part("EF_SMOKING_STUB", stub, solid=False, effect="Smoke", emit=(0, 1.2, 0))
    part("EF_BURNING_GRASS", clump(), solid=False)
    part("EF_BURNING_BUSH", bush(), solid=False)
    part("EF_BURNING_FENCE", fence())
    for host, flame, at in (("GRASS", "LINE_A", (0, 0.2, 0.7)), ("BUSH", "TALL", (0, 0.2, 0.2)), ("FENCE", "LINE_B", (0.8, 0.2, 0.7))):
        host = "EF_BURNING_" + host
        kit.fit(host, f"EF_FLAME_{flame}_GLOW", at)
        kit.fit(host, "EF_EMBER_BED_GLOW", (0, 0.05, -1.0), 0, 0.7 if "BUSH" in host else 1)
        kit.fit(host, "EF_SPARKS_GLOW", (0, 0.5, 0.6))
        kit.fit(host, "EF_SMOKING_STUB", (2.6, 0.0, -3.0), 40)
    places = fronts(kit)
    kit.view("crater", (5620, 1900, 260), (4980, 1180, -460))
    kit.view("lake", (CX + 150, LAKE + 60, CZ + 130), (CX - 60, LAKE, CZ - 60))
    kit.view("rim", (CX + 40, LAKE + 9, CZ + 60), (CX - 90, LAKE + 2, CZ - 90))
    kit.view("tongue", (CX + 780, 1080, CZ + 330), (CX + 420, 960, CZ + 325))
    for n, (x, z) in enumerate(places[:4]):
        g = np.array([rank([x + 14], [z])[0] - rank([x - 14], [z])[0], rank([x], [z + 14])[0] - rank([x], [z - 14])[0]])
        g /= np.linalg.norm(g)
        far = 22 if n != 1 else 70
        eye = (x + g[0] * far + g[1] * 9, z + g[1] * far - g[0] * 9)
        kit.view(f"fire_{n}", (eye[0], ground(*eye) + 5.5, eye[1]), (x, ground(x, z) + 2.5, z))
    kit.finish()


if __name__ == "__main__":
    main()
