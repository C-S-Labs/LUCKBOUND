"""Trees, plants and rocks for the continent: shared shapes and the scatter that plants them. Used by cover_<biome>.py.

    kit = Cover("Verdant Valley", "OW_VV")
    oak = kit.tree("OAK", trunk, leaves, room=17)       # two meshes: solid trunk, leaves you walk through
    kit.grow(trees=[oak], rocks=[...], plants=[...], special=[...], count=(900, 300, 500, 6))
    kit.finish()

Extra flags, before prop_tools' own: --sheet draws every mesh in a row beside a player-sized figure and stops.

Where things may stand: survey cells marked 2 in surface.npz, inside this biome, at least CLEAR studs from roads and docks,
outside towns, landmarks, entrance sites and their approach paths, clear of what the biome's own file builds (columns, stacks,
sinkholes, streams, footpaths), above Y 6 and under 45 degrees. Only plants may stray a
little past the marked cells. Anything another set has already exported is avoided too, so run these after the towns,
landmarks and bridges, and again after any change to the land.

Every piece is set down on the real land mesh, so an export models each tile it plants (a minute or so per biome). With
--no-export only the tiles in the pictures are modelled and everything else is left out of them.
"""
import json, math, pathlib, sys
from dataclasses import dataclass
import numpy as np
from prop_tools import ROOT, Set, Shape, bpy

import build_land
from land_tools import noise

SEED = 8161
CLEAR = 14                     # past a road's edge, plus the item's own footprint
TOWN, LANDMARK, PAD, PATH = 250, 180, 130, 44  # studs kept open round each
CELL, HALF, GRID = build_land.CELL, build_land.HALF, build_land.GRID


# ---------------------------------------------------------------- shapes
def spread(n, seed, jitter=0.35):
    """n directions, evenly spread, a little uneven."""
    r = np.random.default_rng(seed)
    k = np.arange(n) + 0.5
    y, a = 1 - 2 * k / n, k * math.pi * (3 - math.sqrt(5)) + r.uniform(0, 6.3)
    d = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1) + r.normal(size=(n, 3)) * jitter / math.sqrt(n)
    return d / np.linalg.norm(d, axis=1, keepdims=True)


def shade(s, start, base, top=None, under=None, seed=0, steep=0.55):
    """Colour every face from index start by where it points, with a small change from face to face."""
    r = np.random.default_rng(seed)
    v = np.array(s.verts)
    for k in range(start, len(s.faces)):
        p = v[list(s.faces[k])]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        up = n[1] / max(np.linalg.norm(n), 1e-9)
        c = top if top is not None and up > steep else under if under is not None and up < -0.25 else base
        f = r.uniform(0.95, 1.05)
        s.colors[k] = sum(min(255, int((c >> b & 255) * f)) << b for b in (16, 8, 0))
    return s


def mix(a, b, t):
    """Colour part of the way from a to b."""
    return sum(round((a >> k & 255) * (1 - t) + (b >> k & 255) * t) << k for k in (16, 8, 0))


def dapple(s, start, color, share, seed, above=0.35):
    """Recolour some of the faces that point up: blossom, snow, dry leaf."""
    r, v = np.random.default_rng(seed), np.array(s.verts)
    for k in range(start, len(s.faces)):
        p = v[list(s.faces[k])]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if n[1] > above * np.linalg.norm(n) and r.uniform() < share:
            s.colors[k] = color
    return s


def solid(s, points, faces, color):
    """Closed shape; turns all faces outward together."""
    p = np.array(points, float)
    vol = sum(np.dot(p[f[0]], np.cross(p[f[i]], p[f[i + 1]])) for f in faces for i in range(1, len(f) - 1))
    return s.poly(points, faces if vol > 0 else [f[::-1] for f in faces], color)


def blob(s, at, size, base, top=None, under=None, n=17, seed=0, flat=-1.0):
    """Leaf mass. flat above -1 cuts the underside level."""
    start = len(s.faces)
    d = spread(n, seed) * np.random.default_rng(seed + 1).uniform(0.88, 1.08, (n, 1))
    d[:, 1] = np.maximum(d[:, 1], flat)
    s.hull(np.array(at) + d * np.array(size) / 2, 0)
    return shade(s, start, base, top, under, seed)


def boulder(s, at, size, base, top=None, dark=None, n=18, seed=0, block=3.2, yaw=0.0):
    """Squarish weathered stone; its lower part is buried."""
    start = len(s.faces)
    d = spread(n, seed, 0.5)
    d /= (np.abs(d) ** block).sum(1, keepdims=True) ** (1 / block)
    d *= np.random.default_rng(seed + 5).uniform(0.86, 1.06, (n, 1))
    c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    d = d * np.array(size) / 2
    d = np.stack([d[:, 0] * c + d[:, 2] * q, d[:, 1], -d[:, 0] * q + d[:, 2] * c], 1)
    s.hull(np.array(at) + d + (0, size[1] * 0.08, 0), 0)
    return shade(s, start, base, top, dark, seed, 0.62)


def tube(s, path, radii, color, sides=5, dark=None, seed=0):
    """Bent trunk or branch through the path. A last radius of 0 makes a point."""
    path, start = [np.array(p, float) for p in path], len(s.faces)
    axis = [path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)] for i in range(len(path))]
    axis = [a / np.linalg.norm(a) for a in axis]
    u = np.cross(axis[0], (0, 0, 1) if abs(axis[0][2]) < 0.9 else (1, 0, 0))
    pts, faces, rings = [], [], []
    for p, a, r in zip(path, axis, radii):
        u = u - a * np.dot(u, a)
        u /= np.linalg.norm(u)
        v = np.cross(a, u)
        rings.append(list(range(len(pts), len(pts) + (sides if r else 1))))
        pts += [p + (u * math.cos(t) + v * math.sin(t)) * r for t in np.arange(sides) * 2 * math.pi / sides] if r else [p]
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((a[i], a[j], b[j], b[i]) if len(b) > 1 else (a[i], a[j], b[0]))
    faces.append(tuple(rings[0][::-1]))
    if len(rings[-1]) > 1:
        faces.append(tuple(rings[-1]))
    solid(s, pts, faces, color)
    return shade(s, start, color, None, dark, seed)


def tier(s, y, height, radius, base, under, points=7, droop=2.0, at=(0, 0), seed=0, top=None, sweep=(0, 0), notch=0.66):
    """One jagged skirt of a conifer: rim near y, tip at y + height. sweep shifts the rim sideways."""
    r, start, n = np.random.default_rng(seed), len(s.faces), points * 2
    pts = [(at[0], y + height, at[1]), (at[0], y + height * 0.24, at[1])]
    spin = r.uniform(0, 6.3)
    for i in range(n):
        a = spin + (i + r.uniform(-0.22, 0.22)) * 2 * math.pi / n
        k = radius * (r.uniform(0.9, 1.12) if i % 2 == 0 else notch * r.uniform(0.92, 1.08))
        pts.append((at[0] + sweep[0] + math.cos(a) * k, y - (droop if i % 2 == 0 else -droop * 0.35), at[1] + sweep[1] + math.sin(a) * k))
    faces = [(0, 2 + (i + 1) % n, 2 + i) for i in range(n)] + [(1, 2 + i, 2 + (i + 1) % n) for i in range(n)]
    s.poly(pts, faces, base)
    shade(s, start, base, top, under, seed, 0.5)
    for k in range(start + n, start + 2 * n):
        s.colors[k] = under
    return s


def frond(s, at, yaw, length, width, rise, fall, color, under, rings=2, thick=0.25):
    """Drooping leaf with a raised spine: goes up by rise, then down by fall."""
    a = math.radians(yaw)
    out, side = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
    pts, start = [np.array(at, float)], len(s.faces)
    for k in range(rings):
        t = (k + 1) / (rings + 1)
        mid = np.array(at) + out * length * t + (0, rise * math.sin(math.pi * min(1, t * 1.15)) - fall * t * t, 0)
        w = width / 2 * (1 - 0.35 * abs(t - 0.4))
        pts += [mid - side * w - (0, w * 0.45, 0), mid + (0, width * thick, 0), mid + side * w - (0, w * 0.45, 0)]
    pts.append(np.array(at) + out * length * 0.97 - (0, fall, 0))
    tip, faces = len(pts) - 1, [(0, 1, 2), (0, 2, 3), (0, 3, 1)]
    for k in range(rings - 1):
        p, q = 1 + 3 * k, 4 + 3 * k
        faces += [(p + i, q + i, q + (i + 1) % 3, p + (i + 1) % 3) for i in range(3)]
    e = tip - 3
    faces += [(tip, e + 1, e), (tip, e + 2, e + 1), (tip, e, e + 2)]
    solid(s, pts, faces, color)
    return shade(s, start, color, None, under, int(yaw))


def tuft(s, at, height, spreadout, count, colors, seed=0, width=0.5, lean=(0, 0), dig=0.6, fan=0.42):
    """Blades of grass or reed, each a slim point."""
    r = np.random.default_rng(seed)
    for i in range(count):
        a, d = r.uniform(0, 6.3), spreadout * math.sqrt(r.uniform(0.02, 1)) * 0.55
        x, z, h = at[0] + math.cos(a) * d, at[2] + math.sin(a) * d, height * r.uniform(0.6, 1.1)
        c, q = math.cos(a), math.sin(a)
        tip = (x + c * h * fan + lean[0] * h, at[1] + h, z + q * h * fan + lean[1] * h)
        root = dig * fan * 0.6  # the blade keeps its lean below ground, so it stays slim where it comes out
        base = [(x - c * root + c * u * width - q * v * width, at[1] - dig, z - q * root + q * u * width + c * v * width) for u, v in ((-0.35, -1), (-0.35, 1), (0.4, 0))]
        solid(s, [*base, tip], [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)], colors[i % len(colors)])
    return s


def patch(seed, radius, blades, height, mats=(), stones=(), flowers=(), lean=(0, 0), tufts=5, shrubs=(), width=0.85):
    """Low ground cover, one mesh: a few uneven tufts, worn mats of a near ground colour, half-sunk stones, small flowers,
    low round shrubs. blades, mats, stones and flowers are colours; shrubs are (side, top) pairs. Everything is rooted deep, so it can lie on a gentle slope."""
    s, r = Shape(), np.random.default_rng(seed)
    knots = [(0, 0)] + [(math.cos(a) * radius * 0.6, math.sin(a) * radius * 0.6) for a in r.uniform(0, 6.3, 3 if radius > 10 else 1)]

    def spot(far=1.0):
        """Mostly gathered round a few knots, a few strays."""
        a, d = r.uniform(0, 6.3), radius * far * math.sqrt(r.uniform(0.01, 1))
        at = knots[r.integers(len(knots))] if r.uniform() < 0.7 else None
        return (at[0] + math.cos(a) * d * 0.36, at[1] + math.sin(a) * d * 0.36) if at else (math.cos(a) * d, math.sin(a) * d)
    for k, c in enumerate(mats):
        (x, z), w = spot(0.9), min(radius, 9) * r.uniform(0.6, 1.0)
        start, n = len(s.faces), 8
        rim = [(x + math.cos(a) * w * q, -3.4, z + math.sin(a) * w * q * 0.7) for a, q in zip(np.arange(n) * 2 * math.pi / n, r.uniform(0.62, 1.1, n))]
        top = [(x + (p[0] - x) * 0.8, 0.22 + 0.12 * k, z + (p[2] - z) * 0.8) for p in rim]
        s.hull(rim + top + [(x + w * 0.1, 0.62 + 0.12 * k, z)], c)
        shade(s, start, c, None, None, seed + k)
    for k in range(tufts):
        x, z = spot()
        tuft(s, (x, 0, z), height * r.uniform(0.6, 1.15), 2.2, int(r.integers(4, 7)), blades[k % len(blades):] + blades[:k % len(blades)], seed * 31 + k, width, lean, 3.2, 0.6)
    for k, (side, top) in enumerate(shrubs):
        (x, z), w, h = spot(), r.uniform(2.6, 5.4), r.uniform(1.2, 2.3)
        start, d = len(s.faces), spread(13, seed * 7 + k)
        dome = [(x + p[0] * w / 2, max(p[1], -0.1) * h, z + p[2] * w * 0.42) for p in d if p[1] > -0.35]
        s.hull(dome + [(x + a * w * 0.22, -3.4, z + b * w * 0.2) for a, b in ((-1, -1), (1, -1), (0, 1))], 0)
        shade(s, start, side, top, None, seed + k, 0.5)
    for k, c in enumerate(stones):
        (x, z), w = spot(), r.uniform(1.8, 3.4) * (1.0 if k else 1.25)
        boulder(s, (x, w * 0.1, z), (w * 1.25, w, w), c, None, None, 9, seed * 17 + k, 2.8, r.uniform(0, 180))
    for k, c in enumerate(flowers):
        (x, z), h = spot(0.8), height * r.uniform(0.7, 1.0)
        tuft(s, (x, 0, z), h, 0.1, 1, blades[:1], seed + 90 + k, 0.12, (0, 0), 2)
        s.hull([(x + math.cos(a) * 0.4, h * 0.8 + q, z + math.sin(a) * 0.4) for a in (0, 2.1, 4.2) for q in (0, 0.35)], c)
    return s


def wall(s, heights_, foot, outer, inner, floor, base, top, dark, gap=0.0, seed=0, dig=5):
    """Hollow stump or crater: a ragged ring of rim heights, open for gap radians when that is not 0."""
    r, start, n = np.random.default_rng(seed), len(s.faces), len(heights_)
    pts = []
    for k, h in enumerate(heights_):
        a = gap / 2 + (2 * math.pi - gap) * k / (n - 1 if gap else n)
        for d, y in ((foot * r.uniform(0.9, 1.1), -dig), (outer * r.uniform(0.95, 1.05), h), (inner, h - 1.2), (inner * 0.92, floor - 3)):
            pts.append((math.cos(a) * d, y, math.sin(a) * d))
    faces = [(4 * a + i, 4 * b + i, 4 * b + (i + 1) % 4, 4 * a + (i + 1) % 4) for a in range(n - 1 if gap else n) for b in ((a + 1) % n,) for i in range(4)]
    if gap:
        faces += [(3, 2, 1, 0)[::-1], tuple(4 * (n - 1) + i for i in (3, 2, 1, 0))]
    solid(s, pts, faces, base)
    return shade(s, start, base, top, dark, seed, 0.5)


# ---------------------------------------------------------------- the set
@dataclass
class Item:
    meshes: tuple          # placed together: trunk and leaves
    room: float            # studs it keeps to itself
    weight: float = 1
    size: tuple = (0.8, 1.2)
    foot: float = 2        # half width of what touches the ground
    steep: float = 0.75    # steepest ground, rise over run
    bury: float = 0.85     # how much of the drop across its foot it is sunk by
    yaw: tuple = None      # (heading, give) for things the wind points; any way round when unset
    when: object = None    # (x, z, height, slope) to a weight


def survey():
    import prop_tools
    prop_tools._survey = prop_tools._survey or build_land.Survey()
    return prop_tools._survey


def tiled(work, x, z):
    """work(x, z) one tile at a time: the survey only looks at roads near the batch it is given."""
    out, tile = np.zeros(len(x)), np.floor(x / 1024) * 100 + np.floor(z / 1024)
    for t in np.unique(tile):
        k = tile == t
        out[k] = work(x[k], z[k])
    return out


def heights(x, z):
    """Finished land."""
    return tiled(lambda a, b: build_land.shape(survey(), a, b), x, z)


class Cover(Set):
    def __init__(self, biome, prefix):
        self.sheet = "--sheet" in sys.argv
        if self.sheet:
            sys.argv.remove("--sheet")
        self.kind, self.prefix = build_land.BIOMES.index(biome), prefix
        super().__init__("cover_" + biome.lower().replace(" ", "_"))
        self.rng = np.random.default_rng([SEED, self.kind])
        self.land = build_land.LAND[self.kind]
        # Boulders match the cliffs whatever those are repainted, but never so pale that they look like plastic on the grass.
        self.stone, self.dark = (mix(c, 0x7E7A6E, max(0, (max(c >> 16, c >> 8 & 255, c & 255) - 170) / 110)) for c in self.land.PALETTE[2:4])
        self.tiles = {}
        self.feet = {}

    # ------------------------------------------------ meshes
    def _part(self, name, shape, solid, **moving):
        import bmesh
        obj = self.mesh(f"{self.prefix}_{name}", shape, solid, **moving)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        assert all(e.is_manifold for e in bm.edges), (name, "open edge")
        assert bm.calc_volume(signed=True) > 0, (name, "inside out")
        bm.free()
        return obj.name

    def tree(self, name, trunk, leaves=None, **kw):
        meshes = (self._part(name, trunk, True),)
        if leaves:
            low = float(np.min(leaves.verts, 0)[1])  # crowns rock in the wind about the point where they leave the trunk
            meshes += (self._part(name + "_LEAVES", leaves, False, anim="Foliage", pivot=(0, low, 0)),)
        return Item(meshes, **{"room": 14, **kw})

    def rock(self, name, shape, **kw):
        return Item((self._part(name, shape, True),), **{"room": 7, "steep": 0.9, "foot": 4, "size": (0.6, 1.5), **kw})

    def plant(self, name, shape, **kw):
        return Item((self._part(name, shape, False),), **{"room": 3, "foot": 1.5, "steep": 0.9, "size": (0.7, 1.35), **kw})

    def blades(self, name, shape):
        """A clump of grass or other low growth for the game to spread thickly round each player. Never placed here."""
        name = self._part(f"BLADES_{name}", shape, False, anim="Foliage")
        self.meshes[name]["blades"] = True
        assert self.meshes[name]["triangles"] <= 90, (name, self.meshes[name]["triangles"])
        return name

    def carpet(self, name, shape, **kw):
        """Ground cover: see patch()."""
        return Item((self._part(name, shape, False),), **{"room": 9, "foot": 9, "steep": 0.28, "weight": 1.6, "size": (0.8, 1.2), "bury": 0.15, **kw})

    # ------------------------------------------------ where
    def _allowed(self, x, z, slack=0.0, anywhere=False):
        """slack lets small plants stand that far outside the marked cells; anywhere is for ground cover, which ignores them."""
        s, p = survey(), survey().places
        if not hasattr(self, "_marked"):
            surface = np.load(build_land.HERE / "surface.npz", allow_pickle=False)
            self._marked = (surface["cover"][::-1] == 2) & (s.biome == self.kind)
            self._soft = ~np.isin(surface["cover"][::-1], (3, 4)) & (s.biome == self.kind)  # not paving, not bare tracks
            self._keep = [(t["x"] * 16, -t["y"] * 16, r) for group, r in (("towns", TOWN), ("landmarks", LANDMARK)) for t in p[group]]
            self._keep += [(t["pad"][0] * 16, -t["pad"][1] * 16, PAD) for t in p["landmarks"] if "pad" in t]
            self._keep += [(t["x"] * 16, -t["y"] * 16, t["radius"] * 16) for t in p["sites"]]
            paths = json.loads((build_land.HERE.parent / "entrances/sites.json").read_text(encoding="utf-8"))["paths"]
            self._keep += [(q[0] * 16, -q[1] * 16, PATH) for v in paths.values() for q in v["path"]]
            self._keep += [(q[0] * 16, -q[1] * 16, 30) for d in p["docks"] for q in d]
            self._built = self._others()
            self._lines = self._features()

        def cell(a, b):
            i, j = np.round((a + HALF) / CELL).astype(int), np.round((b + HALF) / CELL).astype(int)
            return self._marked[np.clip(j, 0, GRID - 1), np.clip(i, 0, GRID - 1)]
        ok = cell(x, z)
        if anywhere:
            i, j = np.round((x + HALF) / CELL).astype(int), np.round((z + HALF) / CELL).astype(int)
            ok = self._soft[np.clip(j, 0, GRID - 1), np.clip(i, 0, GRID - 1)]
        elif slack:
            for a in np.arange(8) * math.pi / 4:
                ok |= cell(x + math.cos(a) * slack, z + math.sin(a) * slack)
            i, j = np.round((x + HALF) / CELL).astype(int), np.round((z + HALF) / CELL).astype(int)
            ok &= s.biome[np.clip(j, 0, GRID - 1), np.clip(i, 0, GRID - 1)] == self.kind
        for a, b, r in self._keep:
            ok &= np.hypot(x - a, z - b) > r * (0.85 if anywhere and r in (TOWN, LANDMARK) else 1)
        if hasattr(self.land, "outlines"):  # Sunscar's standing rocks: how far in from the foot each point lies
            for _, near, inside in self.land.outlines(x, z):
                ok[near] &= inside < -14
        for ax, az, ar, bx, bz, br in self._lines:
            t = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max((bx - ax) ** 2 + (bz - az) ** 2, 1e-6), 0, 1)
            ok &= np.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)) > ar + (br - ar) * t
        if ok.any() and hasattr(self.land, "track"):  # worn footpaths
            ok[ok] = self.land.track(x[ok], z[ok]) > 13
        for x0, z0, x1, z1 in self._built:
            ok &= (x < x0) | (x > x1) | (z < z0) | (z > z1)
        return ok

    def _features(self):
        """Things a biome's own file stands on its land or cuts into it, as (x, z, clear, x, z, clear) lines: standing columns,
        sea stacks, sinkholes, streams, falls, glaciers, a lake, a way up. Read by name, so new ones of these kinds are kept clear too."""
        out, land = [], self.land
        for name in ("COLUMNS", "STACKS", "PITS"):
            out += [(f[0], f[1], f[2] + 12) * 2 for f in getattr(land, name, ())]
        for name in ("STREAMS", "FALLS", "GLACIERS"):
            for line in getattr(land, name, ()):
                out += [(a[0], a[1], a[3] + 8, b[0], b[1], b[3] + 8) for a, b in zip(line, line[1:])]
        if hasattr(land, "ASCENT"):
            way = [(p[0], p[2], land.HALF + 8) for p in land.ASCENT]
            out += [a + b for a, b in zip(way, way[1:])] + [(way[-1][0], way[-1][1], land.TERRACE) * 2]
        if len(np.shape(getattr(land, "LAKE", 0))):
            x, z, _, long, wide = land.LAKE
            out.append((x - long + wide, z, wide + 12, x + long - wide, z, wide + 12))
        return out

    def _others(self, margin=10):
        """Ground already taken by exported towns, landmarks, bridges."""
        out = []
        for table in sorted((ROOT / "assets/export/world/props").glob("*/placements.json")):
            if table.parent.name.startswith("cover_"):
                continue
            size = {}
            for p in json.loads(table.read_text(encoding="utf-8"))["placements"]:
                if p["mesh"] not in size:
                    f = ROOT / "tools/studio/world/props" / table.parent.name / f"{p['mesh']}.npz"
                    v = np.load(f)["vertices"] if f.exists() else np.zeros((1, 3))
                    size[p["mesh"]] = v
                v, a = size[p["mesh"]] * p["scale"], math.radians(p["yaw"])
                x, z = v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a) + p["at"][0], v[:, 2] * math.cos(a) - v[:, 0] * math.sin(a) + p["at"][2]
                out.append((x.min() - margin, z.min() - margin, x.max() + margin, z.max() + margin))
        return out

    def _spots(self, per_cell, slack=0.0):
        """Every place something could stand: x, z, y, slope, heart (0 edge to 1 middle of a wood), past (road)."""
        r, s = self.rng, survey()
        self._allowed(np.zeros(1), np.zeros(1))
        j, i = np.nonzero(self._marked)
        spread_ = CELL / 2 + slack
        x = np.repeat(i * CELL - HALF, per_cell) + r.uniform(-spread_, spread_, len(i) * per_cell)
        z = np.repeat(j * CELL - HALF, per_cell) + r.uniform(-spread_, spread_, len(i) * per_cell)
        ok = self._allowed(x, z, slack)
        x, z = x[ok], z[ok]
        past = tiled(lambda a, b: s.road(a, b)[0], x, z)
        k = past > CLEAR
        x, z, past = x[k], z[k], past[k]
        y, d = heights(x, z), 5
        slope = np.hypot((heights(x + d, z) - heights(x - d, z)) / (2 * d), (heights(x, z + d) - heights(x, z - d)) / (2 * d))
        k = (y >= 6) & (slope < 1)
        pad = np.pad(self._marked.astype(float), 2)
        heart = sum(pad[2 + a:2 + a + GRID, 2 + b:2 + b + GRID] / (1 + a * a + b * b) for a in range(-2, 3) for b in range(-2, 3))
        heart = np.clip((s.bilinear(heart / heart.max(), x, z) - 0.15) / 0.5, 0, 1)
        return [v[k] for v in (x, z, y, slope, heart, past)]

    # ------------------------------------------------ planting
    def _free(self, x, z, room):
        for a in range(int((x - 40) // 40), int((x + 40) // 40) + 1):
            for b in range(int((z - 40) // 40), int((z + 40) // 40) + 1):
                for px, pz, pr in self._grid.get((a, b), ()):
                    if (px - x) ** 2 + (pz - z) ** 2 < (pr + room) ** 2:
                        return False
        return True

    def _choose(self, items, x, z, y, slope, order=0):
        """Neighbours tend to be the same kind, so a wood has a character."""
        w = [i.weight * math.exp(3.2 * float(noise(np.array([x]), np.array([z]), 330, 3.0 + 7.7 * k + order)[0])) * (slope < i.steep)
             * (i.when(x, z, y, slope) if i.when else 1) for k, i in enumerate(items)]
        return items[self.rng.choice(len(items), p=np.array(w) / sum(w))] if sum(w) > 0 else None

    def _plant(self, item, x, z, y, slope, heart, scale=None, tight=1.0):
        r = self.rng
        lo, hi = item.size
        scale = scale or lo + (hi - lo) * min(1, r.beta(2.0, 2.4) * (0.8 + 0.45 * heart))
        room = item.room * scale * tight
        if not self._free(x, z, room):
            return False
        self._grid.setdefault((int(x // 40), int(z // 40)), []).append((x, z, room))
        yaw = r.uniform(0, 360) if item.yaw is None else item.yaw[0] + r.normal() * item.yaw[1]
        self.chosen.append((item, x, z, yaw, scale))
        return True

    def _tile(self, key):
        """One modelled land tile: its parts, a tree to cast rays at, and its face colours."""
        if key not in self.tiles:
            from mathutils.bvhtree import BVHTree
            pts, y, tri, rim, _ = build_land.build_tile(survey(), *key)
            tree = BVHTree.FromPolygons([(p[0], -p[1], v) for p, v in zip(pts, y)], tri.tolist(), all_triangles=True)
            self.tiles[key] = pts, y, tri, rim, tree, build_land.paint(survey(), pts, y, tri)
        return self.tiles[key]

    def _drop(self, x, z):
        """Height, flatness and colour of the land mesh at a point, or None where no tile is modelled."""
        i, j = math.floor(x / 1024), math.floor(z / 1024)
        near = [(i, j)] + [(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b)
                           and abs(x - (i + (a > 0)) * 1024) < (75 if a else 9e9) and abs(z - (j + (b > 0)) * 1024) < (75 if b else 9e9)]
        for key in near:  # tile borders wander, so a point near one may belong next door
            if key in self.tiles or self.everywhere:
                hit = self._tile(key)[4].ray_cast((x, -z, 5000), (0, 0, -1))
                if hit[0] is not None:
                    return hit[0].z, hit[1].z, self.tiles[key][5][hit[2]]
        return None

    def _sits(self, mesh, x, z, yaw, y, scale):
        """Whether a mesh put there shows no gap under its foot and is not mostly under the land."""
        if mesh not in self.feet:
            v = np.array([(p.co.x, p.co.z, -p.co.y) for p in self.meshes[mesh]["object"].data.vertices])
            high = np.ptp(v[:, 1])
            foot, top = v[v[:, 1] <= v[:, 1].min() + max(0.12 * high, 0.6)], v[v[:, 1] >= v[:, 1].max() - 0.6]
            self.feet[mesh] = [q[np.argsort(np.arctan2(q[:, 2], q[:, 0]))][:: max(1, len(q) // 16)] for q in (foot, top)]
        a = math.radians(yaw)
        for row, side, limit in zip(self.feet[mesh], (1, -1), (1.6, 0.3)):
            gaps = []
            for px, py, pz in row * scale:
                hit = self._drop(x + px * math.cos(a) + pz * math.sin(a), z + pz * math.cos(a) - px * math.sin(a))
                if hit:
                    gaps.append(side * (y + py - hit[0]))
            if gaps and max(gaps) > limit:
                return False
        return True

    def _settle(self):
        """Put everything on the modelled land, low enough that no edge hangs over a slope."""
        hot = [build_land.rgb(getattr(self.land, n)) for n in ("MOLTEN", "HOT", "COOLING") if hasattr(self.land, n)]
        lost = 0
        for item, x, z, yaw, scale in self.chosen:
            mid = self._drop(x, z)
            if not mid:
                lost += self.everywhere
                continue
            y, up, color = mid
            # Nothing on lava, or on a facet that came out steeper than the ground was measured.
            if up < 0.64 or y < 6 or any(np.abs(color - c).max() < 0.04 for c in hot):
                lost += 1
                continue
            foot = item.foot * scale
            ring = [self._drop(x + math.cos(a) * foot, z + math.sin(a) * foot) for a in np.arange(6) * math.pi / 3]
            low = min([y] + [h[0] for h in ring if h])
            sink = (0.3 if item.bury > 0.5 else 0.05) + min((y - low) * item.bury, foot * 1.1)
            if not self._sits(item.meshes[0], x, z, yaw, y - sink, scale):
                lost += 1
                continue
            for m in item.meshes:
                self.place(m, x, z, yaw, y=y, sink=sink, scale=round(scale, 3))
            self.tally[item.meshes[0]] = self.tally.get(item.meshes[0], 0) + 1
        print("GREW", self.name, len(self.chosen), "chosen", lost, "dropped", {k[len(self.prefix) + 1:]: v for k, v in sorted(self.tally.items())}, flush=True)

    def _carpet(self, items, count):
        """Ground cover in uneven clumps: count is how many pieces beside the roads, on the floor of the woods, in open country."""
        r, s, spots = self.rng, survey(), []
        a, b, c, d, half = s.segs[:, 0], s.segs[:, 1], s.segs[:, 3], s.segs[:, 4], s.segs[:, 6]
        run = np.hypot(c - a, d - b)
        way = np.stack([a, b], 1)[run > 0][::6]
        # Beside the roads: thick at the edge, thinner further out.
        n = count[0] * 60
        k, t = r.choice(len(run), n, p=run / run.sum()), r.uniform(size=n)
        off = (half[k] + 4 + r.exponential(20, n)) * r.choice((-1, 1), n) / run[k]
        spots.append((a[k] + (c - a)[k] * t - (d - b)[k] * off, b[k] + (d - b)[k] * t + (c - a)[k] * off, count[0]))
        # Under the trees.
        if self.stood:
            k, n = r.integers(len(self.stood), size=count[1] * 6), count[1] * 6
            t, off, at = r.uniform(0, 6.3, n), 5 + r.exponential(14, n), np.array([p[:2] for p in self.stood])[k]
            spots.append((at[:, 0] + np.cos(t) * off, at[:, 1] + np.sin(t) * off, count[1]))
        # Open country, more of it where people pass.
        self._allowed(np.zeros(1), np.zeros(1))
        j, i = np.nonzero(self._soft & (s.h > 6))
        k = r.integers(len(i), size=count[2] * 12)
        x, z = i[k] * CELL - HALF + r.uniform(-16, 16, len(k)), j[k] * CELL - HALF + r.uniform(-16, 16, len(k))
        far = np.min(np.stack([np.hypot(x - p[0], z - p[1]) for p in way]), 0)
        k = r.uniform(size=len(x)) < 0.12 + np.exp(-far / 420)
        spots.append((x[k], z[k], count[2]))
        for order, (x, z, want) in enumerate(spots):
            # Each spot is the middle of a clump of one to four.
            many = r.integers(1, 5, len(x))
            x, z = np.repeat(x, many), np.repeat(z, many)
            t, off = r.uniform(0, 6.3, len(x)), r.uniform(0, 15, len(x))
            x, z = x + np.cos(t) * off, z + np.sin(t) * off
            ok = (np.abs(x) < HALF - 40) & (np.abs(z) < HALF - 40)
            x, z = x[ok], z[ok]
            ok = self._allowed(x, z, anywhere=True)
            x, z = x[ok][:want * 8], z[ok][:want * 8]
            past = tiled(lambda a, b: s.road(a, b)[0], x, z)
            ok = (past > 3) & (noise(x, z, 95, 91.0) > -0.3 + 0.1 * (order == 2))
            x, z, past = x[ok], z[ok], past[ok]
            y = heights(x, z)
            slope = np.hypot((heights(x + 5, z) - heights(x - 5, z)) / 10, (heights(x, z + 5) - heights(x, z - 5)) / 10)
            done = 0
            for k in np.nonzero((y > 6.5) & (slope < 0.5))[0]:
                if done >= want:
                    break
                item = self._choose(items, x[k], z[k], y[k], slope[k], 160)
                done += bool(item) and past[k] > item.foot * 1.1 and self._plant(item, x[k], z[k], y[k], slope[k], 0.5)
            print("CARPET", self.name, ("roads", "woods", "open")[order], done, "of", want, flush=True)

    def grow(self, trees, rocks, plants, special, count, carpet=(), spread_=(0, 0, 0), dense=(0.62, 1.25)):
        """carpet and spread_: see _carpet. count is how many trees, rocks, plants and rare pieces to aim for. dense is tree spacing in the heart and at the edge."""
        if self.sheet:
            return
        self._grid, self.tally, self.stood, self.chosen = {}, {}, [], []
        self.everywhere = not self.args.no_export
        r = self.rng
        x, z, y, slope, heart, past = self._spots(9)
        clump = np.clip(0.55 + noise(x, z, 210, 51.0) * 1.7, 0.04, 1)
        lure = (0.12 + 0.88 * heart ** 1.5) * clump
        # Rare pieces first, far apart, in the open edge of a wood.
        rare, chosen = np.argsort(-(r.uniform(size=len(x)) ** (1 / np.clip(1.2 - heart, 0.1, 1)))), []
        for k in rare:
            if len(chosen) >= count[3]:
                break
            item = special[len(chosen) % len(special)]
            suits = not item.when or item.when(x[k], z[k], y[k], slope[k]) > 0.5
            if suits and slope[k] < item.steep and past[k] > CLEAR + item.room and all(math.hypot(x[k] - a, z[k] - b) > 900 for a, b in chosen):
                if self._plant(item, x[k], z[k], y[k], slope[k], heart[k]):
                    chosen.append((x[k], z[k]))
        self.rare = chosen

        def run(items, want, pull, order, tight):
            done = 0
            for k in np.argsort(-(r.uniform(size=len(x)) ** (1 / np.maximum(pull, 1e-3)))):
                if done >= want:
                    break
                item = self._choose(items, x[k], z[k], y[k], slope[k], order)
                if item and past[k] > CLEAR + item.foot and self._plant(item, x[k], z[k], y[k], slope[k], heart[k], tight=tight(heart[k])):
                    done += 1
                    self.stood.append((x[k], z[k], y[k], heart[k], item.foot))
            return done
        # Rocks: some at wood edges and on slopes, each big one with chips beside it.
        rocky = np.clip(slope * 1.5, 0.15, 1) * (1.1 - heart * 0.6) * np.clip(0.4 + noise(x, z, 150, 77.0) * 2.2, 0.03, 1)
        n = run(rocks, int(count[1] * 0.45), rocky, 40, lambda h: 1.0)
        self._offspring(rocks, count[1] - n, (0.28, 0.6), self.stood[:], 1.0, 0)
        t = run(trees, count[0], lure, 0, lambda h: dense[1] + (dense[0] - dense[1]) * h)
        self._offspring(plants, count[2], None, self.stood[:], 1.7, 26)
        if carpet:
            self._carpet(carpet, spread_)
        print("GREW", self.name, "trees", t, "of", count[0], "rocks", n, flush=True)
        if self.args.render:
            self._auto_views()
            for key in self._view_tiles():
                self._tile(key)
        self._settle()

    def _offspring(self, items, want, shrink, parents, reach, slack):
        """Small things in uneven groups round bigger ones."""
        r, px, tries = self.rng, [], 0
        if not parents or want <= 0:
            return
        while len(px) < want * 6 and tries < want * 12:
            a = parents[r.integers(len(parents))]
            tries += 1
            for _ in range(int(r.integers(1, 5))):
                t, d = r.uniform(0, 6.3), a[4] * r.uniform(1.1, 2.0) * reach + r.exponential(5 if slack else 3)
                px.append((a[0] + math.cos(t) * d, a[1] + math.sin(t) * d, a[3]))
        x, z, heart = np.array(px).T
        ok = self._allowed(x, z, slack)
        x, z, heart = x[ok], z[ok], heart[ok]
        y = heights(x, z)
        slope = np.hypot((heights(x + 4, z) - heights(x - 4, z)) / 8, (heights(x, z + 4) - heights(x, z - 4)) / 8)
        past = tiled(lambda a, b: survey().road(a, b)[0], x, z)
        done = 0
        for k in range(len(x)):
            if done >= want:
                break
            if y[k] < 6 or slope[k] >= 1 or past[k] < CLEAR:
                continue
            item = self._choose(items, x[k], z[k], y[k], slope[k], 80 + slack)
            if item and self._plant(item, x[k], z[k], y[k], slope[k], heart[k], scale=r.uniform(*shrink) if shrink else None):
                done += 1

    # ------------------------------------------------ pictures
    def _auto_views(self):
        """Inside the densest wood at player height, the same wood from 800 studs, and a rare piece."""
        at = np.array([p[:4] for p in self.stood])
        ring = [np.hypot(at[:, 0] - a, at[:, 1] - b) < 150 for a, b in at[:, :2]]
        near = np.array([k.sum() - 0.7 * at[k, 2].std() for k in ring])
        best = at[np.argmax(near)]
        wood = at[np.hypot(at[:, 0] - best[0], at[:, 1] - best[1]) < 150]
        cx, cz = wood[:, 0].mean(), wood[:, 1].mean()
        cy = heights(np.array([cx]), np.array([cz]))[0]

        def look(dist, lift, aim, low, others, tx=cx, tz=cz, ty=cy):
            a = np.arange(48) * math.pi / 24
            x, z = tx + np.cos(a) * dist, tz + np.sin(a) * dist
            y = heights(x, z)
            gap = np.array([np.hypot(others[:, 0] - p, others[:, 1] - q).min() for p, q in zip(x, z)])
            eye, t = np.maximum(y, 0) + lift, np.linspace(0.05, 0.9, 14)
            line = heights(np.concatenate([x + (tx - x) * k for k in t]), np.concatenate([z + (tz - z) * k for k in t])).reshape(14, -1)
            block = np.max(line - (eye + (ty + aim - eye) * t[:, None]), 0)
            k = np.argmin(np.maximum(block, -4) * 6 + np.abs(y - ty) * low - np.minimum(gap, 24) * 1.5)
            return (x[k], eye[k], z[k]), (tx, ty + aim, tz)
        self.view("grove", *look(95, 7, 12, 3.0, at))
        self._road_view()
        self.view("grove_far", *look(800, 150, 0, 0.2, at))
        if self.rare:
            x, z = self.rare[0]
            self.view("rare", *look(70, 7, 10, 1.0, at, x, z, heights(np.array([x]), np.array([z]))[0]))

    def _road_view(self):
        """Standing on a road where the cover beside it is thickest, looking along it."""
        s, low = survey().segs, np.array([(x, z) for item, x, z, *_ in self.chosen])
        here = [k for k in range(0, len(s) - 14, 3) if np.hypot(s[k + 13, 0] - s[k, 0], s[k + 13, 1] - s[k, 1]) < 160 and
                survey().biome[int(round((s[k, 1] + HALF) / CELL)), int(round((s[k, 0] + HALF) / CELL))] == self.kind]
        full = [(np.hypot(low[:, 0] - s[k + 6, 0], low[:, 1] - s[k + 6, 1]) < 80).sum() for k in here]
        if here:
            k = here[int(np.argsort(full)[int(len(full) * 0.8)])]  # a good stretch, not the very best
            a, b = s[k], s[k + 13]
            self.view("road", (a[0], a[2] + 7, a[1]), (b[0], b[2] + 5, b[1]))

    def _view_tiles(self):
        tiles = set()
        for (a, b) in self.views.values():
            a, b = np.array(a), np.array(b)
            ahead = (b - a) / np.linalg.norm(b - a)
            for d in np.linspace(0, np.linalg.norm(b - a) + 250, 12):
                p = a + ahead * d
                tiles |= {(int((p[0] + u) // 1024), int((p[2] + v) // 1024)) for u in (-160, 160) for v in (-160, 160)}
        return sorted(tiles)

    def _render(self, folder):
        """Only the land the views need: the shared version starts from every placement on the continent."""
        for tx, tz in self._view_tiles():
            build_land.add_mesh(f"ground_{tx}_{tz}", survey(), *self._tile((tx, tz))[:4])
        seen = self._view_tiles()
        for o in bpy.data.objects:  # nothing hanging in the air where no land is drawn
            o.hide_render |= "_at_" in o.name and (math.floor(o.location.x / 1024), math.floor(-o.location.y / 1024)) not in seen
        folder.mkdir(parents=True, exist_ok=True)
        build_land.render_views({f"{self.name[6:]}_{k}": v for k, v in self.views.items()}, folder)

    def finish(self):
        if self.sheet:
            return self._sheet(pathlib.Path(self.args.render))
        super().finish()

    def _sheet(self, folder):
        x, groups = 0, {}
        for name in self.meshes:
            groups.setdefault(name.removesuffix("_LEAVES"), []).append(name)
        for g in groups.values():
            v = np.concatenate([np.array([p.co for p in self.meshes[n]["object"].data.vertices]) for n in g])
            for n in g:
                self.place(n, x - v[:, 0].min(), 0, y=1)
            print("SHEET", *(f"{n} {self.meshes[n]['triangles']}" for n in g), "tall", round(v[:, 2].max(), 1), "deep", round(v[:, 2].min(), 1), "wide", round(np.ptp(v[:, 0]), 1))
            x += np.ptp(v[:, 0]) + 6
        man = Shape().box((-6, 2.75, 0), (2, 5.5, 1.2), 0xD04030)
        self.mesh("FIGURE", man)
        self.place("FIGURE", 0, 0, y=1)
        floor = Shape().box((x / 2, 0, 0), (x * 6, 2, 2000), build_land.LAND[self.kind].PALETTE[0])
        self.mesh("FLOOR", floor)
        self.place("FLOOR", 0, 0, y=0)
        folder.mkdir(parents=True, exist_ok=True)
        d = x / 2 / math.tan(math.radians(35)) / 2 * 1.08
        build_land.render_views({f"{self.name[6:]}_sheet": ((x / 2 - 4, d * 0.32, d), (x / 2 - 4, d * 0.22, 0))}, folder)
