"""Cinder Quay, Emberfall: a cliff-top harbour town of fieldstone, muted plaster and tarred timber, in grassland that is on fire.

The surveyed town pad stands 355 studs above the inland sea, so its quay is the cliff's edge: the Great Crane lifts cargo and
whole boats up from the water. The fire has reached the north road: one house is gutted, the warehouse is scorched and patched,
and the fire cart stands ready by the pump (docs/biomes/EMBERFALL.md: burning grassland, nothing volcanic). The shop is the Ashglass Kiln, a bottle kiln with a glass front.

Build and Town below are also used by town_saffron_wells.py, town_tideharbor.py and town_reedwick.py. Buildings face +Z, stand
on y = 0 and carry their walls down below it, so they meet a slope without a gap.
"""
import contextlib, json, math, pathlib, sys
import bmesh
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import ROOT, Set, Shape, ground, turn  # noqa: E402


class Build(Shape):
    """Shape with a movable frame and the parts every town's buildings share."""

    def __init__(self):
        super().__init__()
        self.frame = (np.zeros(3), 0.0)

    @contextlib.contextmanager
    def at(self, x=0, y=0, z=0, yaw=0):
        """Everything added inside is relative to this point and turn."""
        old = self.frame
        self.frame = (old[0] + turn((x, y, z), old[1]), old[1] + yaw)
        yield self
        self.frame = old

    def poly(self, points, faces, color):
        o, yaw = self.frame
        # Every piece is a shade lighter or darker than the next, so boards, stones and tiles do not look moulded in one go.
        k = 1 + (math.sin(len(self.faces) * 12.9898 + 4.1) * 43758.5453 % 1 - 0.5) * 0.13
        tone = lambda c: sum(min(255, round((c >> b & 255) * k)) << b for b in (0, 8, 16))  # noqa: E731
        return super().poly([turn(p, yaw) + o for p in points], faces, tone(color) if isinstance(color, int) else [tone(c) for c in color])

    def solid(self, points, faces, color):
        """Closed solid of any form; the winding is worked out here."""
        bm = bmesh.new()
        vs = [bm.verts.new((p[0], -p[2], p[1])) for p in points]
        fs = [bm.faces.new([vs[i] for i in f]) for f in faces]
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        bm.verts.index_update()
        out = [[v.index for v in f.verts] for f in fs]
        bm.free()
        return self.poly(points, out, color)

    def lathe(self, profile, color, sides=12, at=(0, 0, 0), squash=1.0, twist=0.0):
        """Turned solid from (radius, height) rows, bottom to top. color is one value or one per band."""
        pts = [(at[0] + math.cos(a) * r, at[1] + y, at[2] + math.sin(a) * r * squash) for k, (r, y) in enumerate(profile)
               for a in (2 * math.pi * j / sides + twist * k for j in range(sides))]
        faces, shades, n = [list(range(sides))], [color if isinstance(color, int) else color[0]], len(profile)
        for k in range(n - 1):
            for j in range(sides):
                i = (j + 1) % sides
                faces.append([k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i, k * sides + i])
                shades.append(color if isinstance(color, int) else color[k])
        faces.append([(n - 1) * sides + j for j in reversed(range(sides))])
        return self.poly(pts, faces, shades + [shades[-1]])

    def ring(self, centre, radius, thick, color, sides=12, axis="y", arc=(0, 360), wide=None):
        """Hoop, or part of one, of box segments. axis is the way it faces; wide is its size along the axis."""
        w = (wide or thick) / 2
        a = [math.radians(arc[0] + (arc[1] - arc[0]) * k / sides) for k in range(sides + 1)]

        def p(t, r, s):
            c, d = math.cos(t) * r, math.sin(t) * r
            q = {"y": (c, s, d), "z": (c, d, s), "x": (s, d, c)}[axis]
            return tuple(np.array(centre) + q)
        for u, v in zip(a, a[1:]):
            self.hull([p(t, r, s) for t in (u, v) for r in (radius - thick / 2, radius + thick / 2) for s in (-w, w)], color)
        return self

    def arch(self, w, spring, rise, thick, deep, color, fill=None, point=None, n=4):
        """Round arch standing on y = 0 against the wall plane z = 0; pointed when point is set (about 1.8). fill closes the opening."""
        def curve(half, up):
            right = [(half * math.cos(t * math.pi / 2), spring + up * math.sin(t * math.pi / 2)) if point is None else (half * (1 - t ** point), spring + up * t)
                     for t in np.linspace(0, 1, n + 1)]
            return [(half, 0)] + right + [(-x, y) for x, y in reversed(right[:-1])] + [(-half, 0)]
        inner, outer = curve(w / 2, rise), curve(w / 2 + thick, rise + thick * 1.1)
        for k in range(len(inner) - 1):
            self.hull([(x, y, z) for x, y in (inner[k], inner[k + 1], outer[k], outer[k + 1]) for z in (-0.2, deep)], color)
        if fill is not None:
            self.hull([(x, y, z) for x, y in inner for z in (-0.2, 0.25)], fill)
        return self

    def door(self, leaf, frame, w=5, h=8, step=None):
        """Closed door on the wall plane z = 0, sill at y = 0."""
        for s in (-1, 1):
            self.box((s * (w / 2 + 0.5), h / 2, 0.3), (1, h, 1.3), frame)
        self.box((0, h + 0.6, 0.4), (w + 3.2, 1.3, 1.7), frame)
        self.box((0, h / 2, 0.1), (w, h, 0.7), leaf)
        for y in (0.22, 0.78):
            self.box((0, h * y, 0.5), (w - 0.5, 0.6, 0.3), frame)
        self.box((w * 0.32, h * 0.47, 0.6), (0.5, 0.9, 0.6), 0xC98A3A)
        if step is not None:
            self.box((0, 0.1, 1.9), (w + 3, 1.0, 3.6), step)
        return self

    def window(self, w, h, frame, glass, shutter=None, sill=True):
        """Centred on the frame's origin, on the wall plane z = 0."""
        self.box((0, 0, 0.1), (w + 1.2, h + 1.2, 0.7), frame)
        self.box((0, 0, 0.3), (w, h, 0.6), glass)
        self.box((0, 0, 0.45), (0.35, h, 0.6), frame)
        self.box((0, h * 0.12, 0.42), (w, 0.35, 0.6), frame)
        if sill:
            self.box((0, -h / 2 - 0.7, 0.6), (w + 2, 0.6, 1.6), frame)
        if shutter is not None:
            for s in (-1, 1):
                self.box((s * (w * 0.75 + 0.7), 0, 0.3), (w / 2, h + 0.4, 0.6), shutter)
        return self

    def worn(self, spots, stones, seed=1):
        """Masonry showing where limewash has fallen off the wall plane z = 0. spots are (x, y) middles."""
        r = np.random.default_rng(seed)
        for x, y in spots:
            for row in range(3):
                left = x - r.uniform(1.2, 2.6)
                for _ in range(r.integers(1, 4) if row != 1 else 3):
                    w = r.uniform(1.0, 1.9)
                    self.box((left + w / 2, y + row * 0.95 - 0.95, 0.02), (w - 0.14, 0.82, 0.34), stones[r.integers(len(stones))])
                    left += w
        return self

    def roof(self, w, d, rise, colors, wall, trim, over=1.8, ends=1.6, courses=3, thick=0.9, y=0):
        """Pitched roof in lapped courses, ridge along X, standing on walls w by d. wall fills the gable ends."""
        half = d / 2 + over
        slope = rise / (d / 2)
        self.hull([(sx * (w / 2 - 0.05), y + h, z) for sx in (-1, 1) for h, z in ((-0.4, -d / 2 + 0.05), (-0.4, d / 2 - 0.05), (rise - 0.2, 0))], wall)
        x = w / 2 + ends
        for side in (-1, 1):
            for k in range(courses):
                a, b = half * k / courses, half * (k + 1) / courses
                top = [(a, 0.25 if k else thick * 0.6), (b, thick)]
                self.hull([(sx * x, y + rise - slope * z + up, side * z) for sx in (-1, 1) for z, t in top for up in (-0.35, t)], colors[k % len(colors)])
            for sx in (-1, 1):  # barge boards
                self.hull([(sx * x + e, y + rise - slope * z + up, side * z) for e in (-0.35, 0.35) for z in (0, half + 0.25) for up in (-1.0, thick + 0.25)], trim)
        self.box((0, y + rise + thick * 0.75, 0), (2 * x + 0.9, 0.9, 1.3), trim)
        return self

    def hip(self, w, d, rise, color, over=2.0, top=0.35, y=0, lip=None):
        """Four-sided roof, flat-topped when top is above 0."""
        a, b = w / 2 + over, d / 2 + over
        self.hull([(sx * a * k, y + h, sz * b * k) for k, h in ((1, 0), (top, rise)) for sx in (-1, 1) for sz in (-1, 1)], color)
        self.box((0, y - 0.3, 0), (2 * a + 0.5, 0.8, 2 * b + 0.5), color if lip is None else lip)
        return self

    def boat(self, length, beam, depth, colors, inside, rise=1.7, stern=0.55, thick=0.5, flip=False, at=(0, 0, 0)):
        """Open hull, bow at +X, keel at y = 0. flip turns it over, gunwale at y = 0. colors run from gunwale to keel."""
        rows, inner = [], []
        for t in np.linspace(0, 1, 9):
            fat = min(1, (stern + (1 - stern) * math.sin(min(1, t * 2.2) * math.pi / 2))) * (1 - max(0, (t - 0.5) / 0.5) ** 2.2 * 0.97)
            sheer = depth * (1 + (rise - 1) * abs(t - 0.4) ** 2 * 2.6)
            keel = depth * max(0, (t - 0.8) / 0.2) ** 2 * 0.55
            half, x = beam / 2 * fat, (t - 0.5) * length
            sect = [(half, sheer), (half * 0.93, keel + (sheer - keel) * 0.52), (half * 0.6, keel + (sheer - keel) * 0.16), (0, keel)]
            rows.append([(x, y, -z) for z, y in sect] + [(x, y, z) for z, y in reversed(sect[:-1])])
            keep = max(0.02, 1 - thick / max(half, 0.6))
            tx = x * (1 - 1.6 * thick / length)
            inner.append([(tx, sheer - (sheer - y) * (1 - thick / depth) if y < sheer else y, z * keep) for _, y, z in rows[-1]])
        n, m = len(rows), len(rows[0])
        pts = [p for r in rows for p in r] + [p for r in inner for p in r]
        if flip:
            level = depth
            pts = [(x, level - y, z) for x, y, z in pts]
        pts = [tuple(np.array(p) + at) for p in pts]
        faces, shades = [], []
        for i in range(n - 1):
            for j in range(m - 1):
                a = i * m + j
                faces += [[a, a + 1, a + m + 1, a + m], [n * m + a, n * m + a + m, n * m + a + m + 1, n * m + a + 1]]
                shades += [colors[min(j, m - 2 - j) % len(colors)], inside]
            for j in (0, m - 1):
                a = i * m + j
                faces.append([a, a + m, n * m + a + m, n * m + a])
                shades.append(inside)
        for i in (0, n - 1):
            for j in range(m - 1):
                a = i * m + j
                faces.append([a, a + 1, n * m + a + 1, n * m + a])
                shades.append(colors[0])
        return self.solid(pts, faces, shades)

    def barrel(self, at, r, h, wood, hoop, sides=8):
        self.lathe([(r * 0.8, 0), (r, h * 0.3), (r, h * 0.7), (r * 0.8, h)], wood, sides, at)
        for y in (0.2, 0.72):
            self.lathe([(r * 1.04, h * y), (r * 1.04, h * (y + 0.09))], hoop, sides, at)
        return self

    def crate(self, at, s, wood, trim, yaw=0):
        with self.at(*at, yaw):
            self.box((0, s / 2, 0), (s * 0.92, s * 0.94, s * 0.92), wood)
            for y in (0.09, 0.91):
                self.box((0, s * y, 0), (s, s * 0.16, s), trim)
            for x in (-1, 1):
                for z in (-1, 1):
                    self.box((x * s * 0.43, s / 2, z * s * 0.43), (s * 0.15, s * 0.8, s * 0.15), trim)
        return self


def paving(radius, colors, joint, seed=1, stone=9.0, gaps=0.4, flat=0.5):
    """Round floor of rough slabs over a flat bed."""
    r, s = np.random.default_rng(seed), Build()
    s.lathe([(radius + 0.6, -3), (radius, flat * 0.6)], joint, 28)
    inner, k = 0.0, 0
    while inner < radius - 1:
        outer = min(radius, inner + stone * r.uniform(0.85, 1.15))
        n = max(5, round(math.pi * (inner + outer) / stone / 1.25))
        cut = np.sort((np.arange(n) + r.uniform(-0.22, 0.22, n)) / n * 2 * math.pi + k * 0.7)
        for a, b in zip(cut, np.append(cut[1:], cut[0] + 2 * math.pi)):
            g0, g1 = gaps / max(inner, 1.5), gaps / outer
            top = flat * r.uniform(0.85, 1.15)
            arc = np.linspace(a + g1, b - g1, 3)
            ends = [(outer - gaps * 0.5, t) for t in arc] + [(inner + gaps * 0.5, a + g0), (inner + gaps * 0.5, b - g0)]
            s.hull([(q * math.cos(t), y, q * math.sin(t)) for q, t in ends for y in (0, top)], colors[r.integers(len(colors))])
        inner, k = outer, k + 1
    return s


class Town:
    """A Set placed in studs from the town's surveyed centre, with checks on roads, square, overlaps and footing."""

    def __init__(self, key, name, square=46):
        self.kit = Set(name)
        places = json.loads((ROOT / "assets/source/world/continent/places.json").read_text(encoding="utf-8"))
        town = next(t for t in places["towns"] if t["key"] == key)
        self.x, self.z, self.y = town["x"] * 16, -town["y"] * 16, town["z"] * 16
        self.sites = [(s["x"] * 16 - self.x, -s["y"] * 16 - self.z, s["radius"]) for s in places["sites"]]
        self.square, self.outlines = square, []

    def mesh(self, name, shape, solid=True, **moving):
        self.kit.mesh(name, shape, solid, **moving)
        v = np.array(shape.verts)
        low = v[(v[:, 1] < 9) & (v[:, 1] > -0.8)]
        low = low if len(low) else v
        self.kit.meshes[name]["box"] = (*low.min(0)[[0, 2]], *low.max(0)[[0, 2]])

    def put(self, mesh, u, v, face=(0, 0), yaw=None, sink=0.0, scale=1.0, y=None, check=True, level=None):
        """Front faces the point `face`, unless yaw is given. check: True for a building, tested against
        roads, the square and its neighbours; False for street furniture, moved off the road if it stands on one; None to leave alone."""
        yaw = math.degrees(math.atan2(face[0] - u, face[1] - v)) if yaw is None else yaw
        for _ in range(40 if check is False else 0):
            p = np.array([[u, v], [u + 1, v], [u, v + 1]])
            past = np.array([self.road(*q) for q in p])
            if past[0] >= 4:
                break
            step = past[1:] - past[0]
            u, v = np.array((u, v)) + step / max(np.linalg.norm(step), 1e-6) * min(1, 4.1 - past[0])
        x, z = self.x + u, self.z + v
        a, b, c, d = np.array(self.kit.meshes[mesh]["box"]) * scale
        if check:
            grid = [turn((p, 0, q), yaw) + (u, 0, v) for p in np.linspace(a, c, 6) for q in np.linspace(b, d, 6)]
            h = [ground(self.x + p[0], self.z + p[2]) for p in grid]
            front = turn(((a + c) / 2, 0, d), yaw) + (u, 0, v)
            y = ground(self.x + front[0], self.z + front[2]) if y is None else y
            road = min(self.road(p[0], p[2]) for p in grid)
            near = min(math.hypot(p[0], p[2]) for p in grid)
            site = min(math.hypot(p[0] - s[0], p[2] - s[1]) - s[2] for p in grid for s in self.sites)
            notes = [t for bad, t in ((road < 1.5, f"road {road:.0f}"), (near < self.square, f"square {near:.0f}"), (site < 4, f"site {site:.0f}"),
                                      (y - min(h) > 9, f"drop {y - min(h):.0f}"), (max(h) - y > 5, f"buried {max(h) - y:.0f}")) if bad]
            mine = np.array([(p[0], p[2]) for p in grid])
            for other, pts in self.outlines:
                gap = np.hypot(*(mine[:, None] - pts[None]).transpose(2, 0, 1)).min()
                if gap < 5:
                    notes.append(f"near {other} {gap:.0f}")
            self.outlines.append((mesh, mine))
            print("PUT", mesh, round(u), round(v), f"yaw {yaw:.0f} road {road:.0f} ground {min(h) - y:.1f}..{max(h) - y:.1f}", "CHECK " + ", ".join(notes) if notes else "")
        self.kit.place(mesh, x, z, yaw, y=y, sink=sink, scale=scale)

    def road(self, u, v):
        """Studs past the nearest road's edge."""
        ground(self.x, self.z)  # loads the survey
        return prop_tools._survey.road(np.array([self.x + u]), np.array([self.z + v]))[0][0]

    def on(self, u, v, up):
        """A camera point: studs from the centre, up from the ground there."""
        return self.x + u, ground(self.x + u, self.z + v) + up, self.z + v

    def view(self, name, eye, target):
        """Both are (u, v, studs above the ground there)."""
        self.kit.view(name, self.on(*eye), self.on(*target))


# ---------------------------------------------------------------- Cinder Quay
STONE, STONE_DARK, ASHLAR, PLASTER, PLASTER_DARK = 0x857B6E, 0x635A50, 0x9F9585, 0xC6B594, 0xAA9574
TIMBER, TIMBER_LIGHT, COPPER, COPPER_DARK, SLATE, SLATE_DARK = 0x43322A, 0x7F5A3C, 0x64877A, 0x56776B, 0x4E433D, 0x443A35
BRASS, GLOW, EMBER, GLASS, GLASS_AMBER, ROPE = 0xC98A3A, 0xF0B050, 0xE8702F, 0x7FAE9D, 0xD0943F, 0xB79A68
CHAR, CHAR_GREY, ASH, IRON, PANE, WATER = 0x2A2422, 0x4A423E, 0x8E857D, 0x46403D, 0x4C625D, 0x4E8287
BASALT, BRICK = (0x544C4C, 0x625957, 0x4B4445, 0x5B5250), (0x8E4B39, 0x7E4234, 0x985541)
SOIL, DUST = (0x6B4F3B, 0x74573F, 0x624836), (0x625650, 0x5A4C44)
ROCKS = (0x8D8375, 0x7B7164, 0x958B7B, 0x82786A, 0x746A5E)
FLAME = (0xFFC04E, 0xFB9430, 0xF06C28, 0xD84A20)


class Quay(Build):
    """Build with Cinder Quay's finer joinery. Lit panes collect in .lit, a shape of its own; everything that opens, swings or
    burns in .parts, as (mesh, at, yaw, scale); steps, drifts and things left about in .yard, outside the footprint the land is
    levelled for. raise_on() below fits them all to the building."""

    def __init__(self, yard=True):
        super().__init__()
        self.lit, self.parts, self.holes, self.faced, self.feet = Build(), [], [], [], []
        self._yard = Quay(False) if yard else self

    @property
    def yard(self):
        self._yard.frame = self.frame
        return self._yard

    def part(self, mesh, at=(0, 0, 0), yaw=0, scale=1.0):
        self.parts.append((mesh, tuple(turn(at, self.frame[1]) + self.frame[0]), self.frame[1] + yaw, scale))
        return self

    def hole(self, w, h, y=0.0):
        """An opening on the wall plane here: no facing stone is laid over it."""
        self.holes.append((turn((0, y, 0), self.frame[1]) + self.frame[0], w / 2, h / 2))

    def pane(self, w, h, lit, at=(0, 0, 0)):
        x, y, z = at
        self.box((x, y, z + 0.05), (w, h, 0.5), PANE)
        if lit:
            self.lit.frame = self.frame
            self.lit.box((x, y, z + 0.27), (w - 0.06, h - 0.06, 0.5), GLOW)

    def window(self, w, h, frame, glass, shutter=None, sill=True):
        self.hole(w + 2.4 + (w if shutter else 0), h + 2.6)
        self.pane(w, h, glass == GLOW)
        for s in (-1, 1):
            self.box((s * (w / 2 + 0.3), 0, 0.3), (0.62, h + 0.5, 1.1), frame)
        self.hull([(x, y, z) for x in (-w / 2 - 1, w / 2 + 1) for y, z in ((h / 2 + 0.1, -0.2), (h / 2 + 1.05, -0.2), (h / 2 + 0.1, 0.95), (h / 2 + 0.75, 1.15))], frame)
        for x in ((0,) if w < 4.4 else (-w / 6, w / 6)):
            self.box((x, 0, 0.45), (0.26, h, 0.5), frame)
        for y in ((h * 0.1,) if h < 5 else (-h / 6, h / 6)):
            self.box((0, y, 0.42), (w, 0.26, 0.5), frame)
        if sill:
            self.box((0, -h / 2 - 0.45, 0.55), (w + 2.1, 0.5, 1.7), frame)
            for s in (-1, 1):
                self.hull([(s * w * 0.36 + e, y, z) for e in (-0.22, 0.22) for y, z in ((-h / 2 - 0.6, 0), (-h / 2 - 0.6, 1.1), (-h / 2 - 1.5, 0))], frame)
        else:
            self.box((0, -h / 2 - 0.3, 0.3), (w + 1.3, 0.6, 1.0), frame)
        if shutter is not None:
            for s in (-1, 1):
                with self.at(s * (w / 2 + 0.75), 0, 0.35, -s * 9):
                    n, leaf = 3, w / 2
                    for k in range(n):
                        self.box((s * leaf * (k + 0.5) / n, 0.1 * (k % 2), 0.1), (leaf / n - 0.07, h + 0.5 - 0.15 * (k % 2), 0.32), shutter)
                    for y in (-0.32, 0.32):
                        self.box((s * leaf / 2, h * y, 0.36), (leaf - 0.1, 0.42, 0.22), shutter)
        return self

    def door(self, leaf, frame, w=5, h=8, step=None):
        """Frame, threshold and a dark opening; the leaf itself hangs on its left edge and is a part."""
        self.hole(w + 4.6, h + 3, h / 2)
        self.box((0, h / 2, -0.1), (w + 0.4, h, 0.5), CHAR)
        self.part("CQ_DOOR_GREEN" if leaf in (COPPER_DARK, COPPER) else "CQ_DOOR", (-w / 2, 0.1, 0.2))
        for s in (-1, 1):
            self.box((s * (w / 2 + 0.55), h / 2, 0.35), (1.05, h, 1.5), frame)
            self.box((s * (w / 2 + 0.55), 0.5, 0.45), (1.4, 1.1, 1.8), STONE_DARK)
            self.hull([(s * (w / 2 + q), y, z) for q in (0.2, 0.9) for y, z in ((h - 1.4, 0.4), (h, 0.4), (h, 1.9))], frame)
        self.box((0, h + 0.55, 0.45), (w + 3.4, 1.1, 1.9), frame)
        self.hull([(x, y, z) for x in (-w / 2 - 2.1, w / 2 + 2.1) for y, z in ((h + 1.1, -0.2), (h + 1.9, -0.2), (h + 1.1, 2.0), (h + 1.35, 2.1))], frame)
        if step is not None:  # worn steps down to the real ground, in two slabs each
            for k, (y, z, wide) in enumerate(((-0.1, 2.4, 1.4), (-0.75, 4.2, 2.8))):
                for e, c in ((-1, step), (1, 0x71675B if k else 0x6B6156)):
                    self.yard.hull([(e * x, y + q, u) for x in (0.05, w / 2 + wide / 2) for q, u in ((-3, 0), (-3, z), (0, 0), (-0.06, z - 0.25), (-0.3, z))], c)
        return self

    def roof(self, w, d, rise, colors, wall, trim, over=1.8, ends=1.6, courses=3, thick=0.9, y=0):
        """Build's roof, laid piece by piece: small slates with a ragged eave, or copper sheets with standing seams."""
        r = np.random.default_rng(int(w * 7 + d * 13 + rise))
        half, slope, x, metal = d / 2 + over, rise / (d / 2), w / 2 + ends, colors[0] == COPPER
        self.hull([(sx * (w / 2 - 0.05), y + h, z) for sx in (-1, 1) for h, z in ((-0.4, -d / 2 + 0.05), (-0.4, d / 2 - 0.05), (rise - 0.2, 0))], wall)
        rows = courses if metal else courses + 2
        bays = max(3, round(2 * x / 3.4)) if metal else max(4, round(2 * x / 2.9))
        tones = (COPPER, COPPER_DARK, 0x5D8073, 0x6D8C7C) if metal else (SLATE, SLATE_DARK, 0x564A43, 0x4A3F3B)
        up = lambda z: y + rise - slope * z  # noqa: E731
        for side in (-1, 1):
            self.hull([(sx * (x - 0.1), up(z) + t, side * z) for sx in (-1, 1) for z in (0, half - 0.15) for t in (-0.35, 0.22)], colors[1])
            for k in range(rows):
                a, b = half * k / rows, half * (k + 1) / rows
                cut = np.linspace(-x, x, bays + 1)
                if not metal:
                    cut[1:-1] += r.uniform(-0.45, 0.45, bays - 1) + (0.6 if k % 2 else -0.6)
                for u, v in zip(cut, cut[1:]):
                    low = b + (0 if metal else r.uniform(-0.1, 0.42))
                    tall = thick * (0.8 if metal else r.uniform(0.75, 1.15))
                    self.hull([(q, up(z) + t, side * z) for q in (u + 0.04, v - 0.04) for z, h in ((a, 0.24), (low, tall)) for t in (h - 0.5, h)], tones[r.choice(4, p=(0.4, 0.3, 0.2, 0.1))])
            if metal:
                for q in np.linspace(-x, x, bays + 1)[1:-1]:
                    self.hull([(q + e, up(z) + t, side * z) for e in (-0.13, 0.13) for z in (0.3, half + 0.05) for t in (0.3, thick + 0.42)], COPPER_DARK)
                self.beam((-x, up(half) + 0.1, side * (half + 0.35)), (x, up(half) + 0.1, side * (half + 0.35)), 0.8, COPPER_DARK, 6)  # gutter
            for q in np.linspace(-w / 2 + 0.6, w / 2 - 0.6, max(3, round(w / 3.2))):  # rafter ends
                self.hull([(q + e, up(z) + t, side * z) for e in (-0.28, 0.28) for z in (d / 2 - 0.4, half - 0.35) for t in (-1.15, -0.3)], trim)
            for sx in (-1, 1):  # barge boards, cut to a tail
                self.hull([(sx * x + e, up(z) + t, side * z) for e in (-0.35, 0.35) for z, t in ((0, -1.1), (0, thick + 0.3), (half + 0.2, thick + 0.3), (half - 0.7, -1.0), (half + 0.3, -0.1))], trim)
        for sx in (-1, 1) if d > 8 else ():  # framing in the gables
            for a, b in (((0.05, 0), (0.86, 0)), ((0.42, -0.56), (0.42, 0.56)), ((0.05, -0.5), (0.42, -0.24)), ((0.05, 0.5), (0.42, 0.24))):
                self.beam(*((sx * (w / 2 + 0.05), y + rise * t, q * d / 2) for t, q in (a, b)), 0.62, trim)
        n = max(3, round(2 * x / 3))
        for k in range(n):
            q = 2 * x / n
            self.hull([(-x + q * (k + e), y + rise + t, z) for e in (0.02, 0.98) for t, z in ((thick * 0.35, -0.95), (thick * 0.35, 0.95), (thick + 0.55 + 0.1 * (k % 2), 0.0), (thick + 0.35, -0.5), (thick + 0.35, 0.5))], COPPER_DARK if metal else trim)
        for sx in (-1, 1):  # finials
            self.cylinder((sx * x, y + rise - 1.2, 0), 0.42, thick + 3.2, trim, 6, 0.12)
        return self

    def face(self, w, h, seed, full=0.62):
        """Uneven fieldstones standing a little proud of the wall plane here, laid by finish() once the openings are known."""
        self.faced.append((self.frame, w, h, seed, full))

    def footing(self, w, d, seed=1, low=0.7, high=1.9):
        """The building's foot: uneven basalt blocks and the odd brick, sunk deep, laid by finish()."""
        for a in (0, 90, 180, 270):
            with self.at(0, 0, 0, a), self.at(0, 0, (d if a % 180 == 0 else w) / 2):
                self.feet.append((self.frame, w if a % 180 == 0 else d, seed + a, low, high))

    def _shut(self, frame, x, y, half, tall):
        """True where an opening lies over this piece of the wall plane."""
        here = turn((x, y, 0), frame[1]) + frame[0]
        return any(abs(p[1]) < hh + tall and abs(p[0]) < hw + half and abs(p[2]) < 1.6
                   for c, hw, hh in self.holes for p in (turn(c - here, -frame[1]),))

    def finish(self):
        for frame, w, h, seed, full in self.faced:
            r, self.frame, y = np.random.default_rng(seed), frame, 0.0
            while y < h - 1.0:
                tall, x = min(h - y, r.uniform(1.5, 2.3)), -w / 2 + r.uniform(0, 1.2)
                while x < w / 2 - 1.2:
                    long = min(w / 2 - x, r.uniform(1.8, 3.6))
                    if not self._shut(frame, x + long / 2, y + tall / 2, long / 2, tall / 2) and r.random() < full:
                        o = r.uniform(0.22, 0.42)
                        pts = [(x + (0.08 if e < 0 else long - 0.08) + r.uniform(-0.12, 0.12) - e * 0.16 * f, y + (0.08 if q < 0 else tall - 0.08) + r.uniform(-0.12, 0.12) - q * 0.14 * f,
                                o if f else -0.3) for e in (-1, 1) for q in (-1, 1) for f in (0, 1)]
                        self.hull(pts, ROCKS[r.integers(5)])
                    x += long
                y += tall
        for frame, w, seed, low, high in self.feet:
            r, self.frame, x = np.random.default_rng(seed), frame, -w / 2 - 0.5
            while x < w / 2 + 0.4:
                long = min(w / 2 + 0.5 - x, r.uniform(1.9, 3.9))
                brick = r.random() < 0.22
                long = min(long, 1.7) if brick else long
                if not self._shut(frame, x + long / 2, 0.5, long / 2, 0.5):
                    top, o, tone = r.uniform(low, high) * (0.75 if brick else 1), r.uniform(0.35, 0.85), (BRICK[r.integers(3)] if brick else BASALT[r.integers(4)])
                    self.hull([(x + (0.05 if e < 0 else long - 0.05), y, z) for e in (-1, 1) for y, z in ((-4, -0.3), (-4, o + 0.5), (0, o + 0.25), (top - 0.25, o), (top + r.uniform(-0.1, 0.12), o - 0.28), (top, -0.3))], tone)
                x += long
        self.frame, self.faced, self.feet = (np.zeros(3), 0.0), [], []
        return self

    def drift(self, x, z, w, d, h, seed=1, tones=SOIL):
        """Low uneven mound of earth and ash that runs out under the ground on every side."""
        r, n = np.random.default_rng(seed), 11
        a = np.arange(n) * 2 * math.pi / n
        rows = [[(x + math.cos(t) * w / 2 * q * k, y * (1 + u) - 0.45 * (y > 0), z + math.sin(t) * d / 2 * q * k) for t, k, u in zip(a, wob, r.uniform(-0.2, 0.2, n))]
                for wob in (r.uniform(0.8, 1.15, n),) for q, y in ((1.0, -1.3), (0.72, h * 0.55), (0.36, h * 0.92))]
        pts = [p for row in rows for p in row] + [(x, h - 0.45, z)]
        faces = [list(range(n))] + [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(2) for j in range(n)] + [[2 * n + j, 2 * n + (j + 1) % n, 3 * n] for j in range(n)]
        return self.solid(pts, faces, [tones[int(r.integers(len(tones)))] for _ in faces])

    def weeds(self, x, z, h=1.8, count=6, seed=1, tones=(0x9C8450, 0x8A7446, 0x77683F)):
        r = np.random.default_rng(seed)
        for k in range(count):
            a, q, t = r.uniform(0, 6.3), r.uniform(0.1, 0.8), h * r.uniform(0.6, 1.1)
            c, s_, u, v = math.cos(a), math.sin(a), x + math.cos(a) * q, z + math.sin(a) * q
            self.hull([(u - s_ * 0.16, -0.9, v + c * 0.16), (u + s_ * 0.16, -0.9, v - c * 0.16), (u + c * 0.22, -0.9, v + s_ * 0.22), (u + c * t * 0.4, t - 0.3, v + s_ * t * 0.4)], tones[k % len(tones)])
        return self

    def nestle(self, w, d, seed=1, count=8):
        """Break the line where wall meets ground: drifts, half-sunk stones, weeds, fallen brick and slate, most at the corners."""
        r, yard = np.random.default_rng(seed), self.yard
        for k in range(count):
            a = (180, 90, 270, 0, 180, 90, 270, 180)[k % 8]
            run, half = (w, d) if a % 180 == 0 else (d, w)
            x = (r.choice((-1, 1)) * r.uniform(0.36, 0.5) if k % 3 else r.uniform(-0.3, 0.3)) * run
            with self.at(0, 0, 0, a), self.at(0, 0, half / 2):
                if self._shut(self.frame, x, 0.6, 2.4, 0.8):
                    continue
                yard = self.yard
                if k % 2 == 0:
                    yard.drift(x, 0.9, r.uniform(6, 10), r.uniform(4.5, 6.5), r.uniform(0.9, 1.6), seed * 9 + k, SOIL if k % 4 else DUST)
                    yard.weeds(x + r.uniform(-2, 2), 2.4, r.uniform(1.4, 2.2), 5, seed + k)
                if k % 3 != 1:
                    q = r.uniform(1.6, 3.0)
                    yard.rock((x + r.uniform(1.5, 3.5) * r.choice((-1, 1)), -0.1, r.uniform(1.4, 2.6)), (q * 1.3, q * 0.95, q), BASALT[k % 4], seed * 5 + k, 16)
                else:
                    for j in range(5):
                        yard.box((x + r.uniform(-2, 2), 0.0 + 0.45 * (j == 4), 1.6 + r.uniform(-0.6, 1.2)), (1.3, 0.55, 0.75), BRICK[j % 3] if k % 2 else SLATE, r.uniform(0, 180), r.uniform(-14, 14), r.uniform(-14, 14))
        return self

    def chimney(self, x, z, y0, y1, w=3.6, d=3.6, pots=1, seed=1, top=1.0):
        """Stack in uneven courses with a two-step cap; the pots are parts, and smoke."""
        r, y = np.random.default_rng(seed), y0
        while y < y1 - 0.2:
            h, k = min(y1 - y, r.uniform(1.3, 1.9)), 1 + (top - 1) * (y - y0) / (y1 - y0)
            self.box((x + r.uniform(-0.05, 0.05), y + h / 2, z), (w * k + r.uniform(-0.14, 0.22), h + 0.04, d * k + r.uniform(-0.14, 0.22)), ROCKS[r.integers(5)])
            y += h
        w, d = w * top, d * top
        self.box((x, y1 + 0.35, z), (w + 0.9, 0.7, d + 0.9), STONE_DARK).box((x, y1 + 0.95, z), (w + 0.3, 0.5, d + 0.3), ASHLAR)
        for k in range(pots):
            self.part("CQ_CHIMNEY_POT", (x + (k - (pots - 1) / 2) * 1.7, y1 + 1.1, z), k * 25, 1 - 0.12 * (k % 2))
        return self

    def lantern(self, at, scale=1.0):
        """Copper cage hung from the point `at`; its light is a part."""
        x, y, z = at
        k = scale
        self.beam((x, y + 0.1, z), (x, y - 0.6 * k, z), 0.2 * k, IRON)
        self.lathe([(1.25 * k, -1.35 * k), (1.35 * k, -1.2 * k), (0.8 * k, -0.75 * k), (0.25 * k, -0.45 * k)], (COPPER_DARK, COPPER, COPPER), 8, at)
        self.lathe([(0.45 * k, -4.1 * k), (1.0 * k, -3.75 * k), (1.05 * k, -3.5 * k)], (BRASS, COPPER_DARK), 8, at)
        for j in range(4):
            a = math.pi / 4 + j * math.pi / 2
            self.beam((x + math.cos(a) * 0.98 * k, y - 3.6 * k, z + math.sin(a) * 0.98 * k), (x + math.cos(a) * 1.08 * k, y - 1.25 * k, z + math.sin(a) * 1.08 * k), 0.2 * k, COPPER_DARK)
        return self.part("CQ_LAMP_GLOW", (x, y - 3.5 * k, z), 0, k)

    # Things people have left about
    def barrel(self, at, r, h, wood, hoop, sides=10):
        self.lathe([(r * 0.82, 0), (r * 0.97, h * 0.3), (r, h * 0.5), (r * 0.97, h * 0.7), (r * 0.82, h), (r * 0.72, h), (r * 0.72, h - 0.3)], wood, sides, at)
        for y in (0.06, 0.27, 0.66, 0.87):
            q = r * (0.9 if y in (0.06, 0.87) else 1.03)
            self.lathe([(q, h * y), (q, h * (y + 0.07))], hoop, sides, at)
        return self

    def crate(self, at, s, wood, trim, yaw=0):
        with self.at(*at, yaw):
            self.box((0, s / 2, 0), (s * 0.86, s * 0.9, s * 0.86), CHAR_GREY)
            n = 3 if s > 3.6 else 2
            for k in range(n):  # boards with a gap between
                y = s * (0.12 + 0.76 * (k + 0.5) / n)
                self.box((0, y, 0), (s * 0.95, s * 0.76 / n - 0.09, s * 0.95), wood)
            for y in (0.06, 0.94):
                self.box((0, s * y, 0), (s, s * 0.12, s), trim)
            for x in (-1, 1):
                for z in (-1, 1):
                    self.box((x * s * 0.45, s / 2, z * s * 0.45), (s * 0.12, s * 0.8, s * 0.12), trim)
            for a in (0, 90, 180, 270):
                with self.at(0, 0, 0, a):
                    self.beam((-s * 0.38, s * 0.14, s * 0.475), (s * 0.38, s * 0.86, s * 0.475), s * 0.085, trim)
        return self

    def sack(self, at, h=2.2, color=ROPE, yaw=0):
        with self.at(*at, yaw):
            self.lathe([(h * 0.4, -0.1), (h * 0.5, h * 0.2), (h * 0.44, h * 0.62), (h * 0.16, h * 0.86), (h * 0.27, h * 1.04)], color, 8, squash=0.8, twist=0.25)
        return self.lathe([(h * 0.2, h * 0.8), (h * 0.2, h * 0.88)], TIMBER_LIGHT, 6, at)

    def bucket(self, at, color=TIMBER_LIGHT, sand=ROPE):
        self.lathe([(0.65, 0), (0.92, 1.5), (0.78, 1.5), (0.74, 1.25)], color, 8, at)
        self.lathe([(0.74, 1.1), (0.72, 1.3)], sand, 8, at)
        self.lathe([(0.8, 0.9), (0.86, 1.15)], IRON, 8, at)
        return self.ring((at[0], at[1] + 1.4, at[2]), 0.85, 0.12, IRON, 6, "z", (0, 180))

    def bench(self, at, long=7, yaw=0):
        with self.at(*at, yaw):
            for z in (-0.5, 0.5):
                self.box((0, 2.0, z), (long, 0.35, 0.9), TIMBER_LIGHT)
            for x in (-long * 0.36, long * 0.36):
                self.box((x, 0.8, 0), (0.5, 2.1, 1.7), TIMBER)
            self.box((0, 1.1, 0), (long * 0.7, 0.4, 0.3), TIMBER)
        return self

    def coil(self, at, r=1.5):
        for k in range(3):
            self.ring((at[0], at[1] + 0.2 + k * 0.42, at[2]), r - 0.12 * k, 0.45, ROPE, 10)
        return self

    def logs(self, at, yaw=0, rows=4, long=4):
        with self.at(*at, yaw):
            for j in range(rows):
                for k in range(rows + 2 - j):
                    x, y = (k - (rows + 1 - j) / 2) * 1.15, 0.5 + j * 0.98
                    self.beam((x, y, -long / 2 + 0.2 * (k % 2)), (x, y, long / 2 + 0.25 * (j % 2)), 1.0, (TIMBER, 0x5A4334)[(j + k) % 2], 6)
        return self

    def ladder(self, a, b, wide=1.9, rungs=8):
        a, b = np.array(a, float), np.array(b, float)
        side = np.cross(b - a, (0, 1, 0)) if np.hypot(*(b - a)[[0, 2]]) > 1e-6 else np.array((1.0, 0, 0))
        side *= wide / 2 / np.linalg.norm(side)
        for e in (-1, 1):
            self.beam(a + side * e, b + side * e, 0.38, TIMBER_LIGHT)
        for k in range(rungs):
            p = a + (b - a) * (k + 0.6) / rungs
            self.beam(p - side * 1.15, p + side * 1.15, 0.3, TIMBER_LIGHT)
        return self

    def dress(self, length, beam, depth, rise=1.7, stern=0.55, at=(0, 0, 0), color=TIMBER):
        """Rails, keel, stem, ribs and thwarts for a boat() of the same measures."""
        rows = []
        for t in np.linspace(0, 1, 9):
            fat = min(1, (stern + (1 - stern) * math.sin(min(1, t * 2.2) * math.pi / 2))) * (1 - max(0, (t - 0.5) / 0.5) ** 2.2 * 0.97)
            rows.append((at[0] + (t - 0.5) * length, at[1] + depth * (1 + (rise - 1) * abs(t - 0.4) ** 2 * 2.6), beam / 2 * fat))
        for (x, y, h), (u, v, g) in zip(rows, rows[1:]):
            for e in (-1, 1):
                self.beam((x, y, at[2] + e * h), (u, v, at[2] + e * g), 0.5, color)
                self.beam((x, y - depth * 0.3, at[2] + e * (h * 0.985 + 0.03)), (u, v - depth * 0.3, at[2] + e * (g * 0.985 + 0.03)), 0.3, color)
        self.beam((rows[0][0], at[1] - 0.1, at[2]), (rows[6][0], at[1] - 0.1, at[2]), 0.6, color)
        self.beam((rows[7][0] - 0.3, at[1] + depth * 0.2, at[2]), (rows[8][0] + 0.2, rows[8][1] + 0.8, at[2]), 0.7, color)
        for k in (2, 4, 5):
            x, y, h = rows[k]
            self.box((x, y - depth * 0.24, at[2]), (1.3, 0.35, h * 1.9), TIMBER_LIGHT)
        x, y, h = rows[0]
        self.box((x - 0.35, y - depth * 0.55, at[2]), (0.35, depth * 1.0, 1.5), color)  # rudder
        return self


def tongue(s, at, h, w, lean=(0.0, 0.0), phase=0.0, colors=FLAME, sides=6):
    """One lick of flame: slim, bent, ending in a point; the colours run into each other in teeth, yellow low down."""
    rows, pts, faces, cols = ((0.0, 0.30), (0.1, 0.46), (0.27, 0.47), (0.48, 0.33), (0.72, 0.17), (1.0, 0)), [], [], []
    for t, r in rows:
        cx, cz = lean[0] * h * t ** 1.5 + math.sin(phase + t * 6) * 0.09 * h * t, lean[1] * h * t ** 1.5 + math.cos(phase + t * 5) * 0.09 * h * t
        pts += [(at[0] + cx + math.cos(a) * r * w, at[1] + t * h + (0.07 * h * (-1) ** k if 0 < t < 0.9 else 0), at[2] + cz + math.sin(a) * r * w)
                for k, a in enumerate(np.arange(sides if r else 1) * 2 * math.pi / sides + phase + t * 1.2)]
    faces.append(list(range(sides)))
    cols.append(colors[0])
    for k in range(5):
        for j in range(sides):
            a, b = k * sides + j, k * sides + (j + 1) % sides
            for f, up in (([a, b, a + sides], j % 2), ([b, b + sides, a + sides], 1 - j % 2)) if k < 4 else (([a, b, 5 * sides], 0),):
                faces.append(f)
                cols.append(colors[min(3, max(0, k - 1 + up))])
    return s.solid(pts, faces, cols)


def flames(count, spread, height, seed=1, lean=(0, 0), long=1.0):
    """A fire: tall licks in the middle, short ones round the edge. long stretches it along X."""
    s, r = Build(), np.random.default_rng(seed)
    for k in range(count):
        q = 0 if k == 0 else math.sqrt((k + 0.3) / count)
        a = k * 2.4 + r.uniform(-0.3, 0.3)
        h = height * (1.05 - 0.62 * q) * r.uniform(0.85, 1.1)
        tongue(s, (math.cos(a) * q * spread * long, 0, math.sin(a) * q * spread), h, height * (0.34 - 0.1 * q), (lean[0] - math.cos(a) * q * 0.12, lean[1] - math.sin(a) * q * 0.12), k * 1.7)
    return s


def sparks(count, spread, height, seed=1, size=0.16):
    """Embers in the air, each a tiny eight-sided grain."""
    s, r = Build(), np.random.default_rng(seed)
    for k in range(count):
        c, q = np.array((r.uniform(-spread, spread), height * r.uniform(0.25, 1), r.uniform(-spread, spread))), size * r.uniform(0.6, 1.3)
        s.hull([c + np.array(d) * q for d in ((1, 0, 0), (-1, 0, 0), (0, 1.5, 0), (0, -1.5, 0), (0, 0, 1), (0, 0, -1))], FLAME[1 + k % 2])
    return s


def coals(w, d, count, seed=1, colors=(EMBER, 0xF08A34, 0xD4551F)):
    """Bed of live coals."""
    s, r = Build(), np.random.default_rng(seed)
    for k in range(count):
        q = r.uniform(0.7, 1.3)
        s.rock((r.uniform(-w / 2, w / 2), r.uniform(0, 0.25), r.uniform(-d / 2, d / 2)), (q * 1.2, q * 0.8, q), colors[k % 3], seed * 40 + k, 9)
    return s


def stone_floor(s, w, d, h, y=0, deep=4, faces=(0, 90, 180, 270), full=0.62):
    """Fieldstone ground storey on an uneven basalt foot, with corner stones and proud facing."""
    s.box((0, (h - deep) / 2 + y, 0), (w, h + deep, d), STONE)
    s.footing(w, d, int(w + d))
    for x in (-1, 1):
        for z in (-1, 1):
            for k in range(int(h // 2.1)):
                e = 3.2 if k % 2 else 2.0
                s.box((x * (w / 2 - e / 2 + 0.42), y + 2.55 + k * 2.1, z * (d / 2 - (5.2 - e) / 2 + 0.42)), (e, 1.95, 5.2 - e), ASHLAR if k % 3 else 0x928878, top=0.97)
    for a in faces:
        with s.at(0, y + 1.6, 0, a), s.at(0, 0, (d if a % 180 == 0 else w) / 2):
            s.face((w if a % 180 == 0 else d) - 4.4, h - 1.8, int(w * 3 + d + a), full)


def timbers(s, w, h, posts, y=0, z=0, brace=True):
    """Dark framing on the wall plane z: posts, rails, bent braces and pegs."""
    wide = (w - 0.9) / posts
    for k in range(posts + 1):
        edge = k in (0, posts)
        s.box(((k / posts - 0.5) * (w - 0.9), y + h / 2, z + 0.12), (1.05 if edge else 0.72, h, 0.85 if edge else 0.7), TIMBER)
    for v in (0.4, h - 0.4):
        s.box((0, y + v, z + 0.18), (w + 0.3, 0.85, 0.9), TIMBER)
    for k in range(posts):
        if k % 2 == 0 or posts < 4:
            s.box(((k + 0.5) / posts * (w - 0.9) - (w - 0.9) / 2, y + h * 0.36, z + 0.08), (wide, 0.5, 0.6), 0x4B382E)
    if brace:
        for e in (-1, 1):
            a, b, m = (e * (w / 2 - 0.9), y + 0.9), (e * (w / 2 - wide + 0.2), y + h - 0.9), (e * (w / 2 - wide * 0.32), y + h * 0.42)
            for p, q in ((a, m), (m, b)):
                s.beam((*p, z + 0.14), (*q, z + 0.14), 0.6, 0x4B382E)


def joists(s, w, y, z, step=2.3):
    """Beam ends carrying an overhanging storey."""
    n = max(2, round((w - 1.5) / step))
    for k in range(n + 1):
        s.box(((k / n - 0.5) * (w - 1.5), y, z), (0.8, 0.85, 1.7), TIMBER_LIGHT, top=0.9)


def door_leaf(w, h, color, trim, wagon=False):
    """Plank door, hinge side at x = 0, sill at y = 0, showing the same work on both sides."""
    s, n = Build(), 6 if wagon else 5
    for k in range(n):
        s.box((w * (k + 0.5) / n, h / 2 - 0.03 * (k % 2), 0.0), (w / n - 0.06, h - 0.1 - 0.08 * (k % 2), 0.42), color)
    for f in (-1, 1):
        for y in (0.16, 0.8):
            s.box((w / 2, h * y, f * 0.28), (w - 0.35, 0.62, 0.22), trim)
            s.hull([(x, h * y + e, f * z) for x, t in ((0.05, 0.24), (w * 0.62, 0.17), (w * 0.72, 0.0)) for e in (-t, t) for z in (0.34, 0.5)], IRON)
        if wagon:
            s.beam((0.5, h * 0.2, f * 0.28), (w - 0.4, h * 0.76, f * 0.28), 0.5, trim)
        s.box((w - 0.75, h * 0.47, f * 0.3), (0.62, 1.2, 0.24), IRON)
        s.ring((w - 0.75, h * 0.45, f * 0.5), 0.36, 0.14, BRASS, 8, "z")
    return s


def tall_house():
    """Merchant's house: narrow, three storeys, stepped gable and a hoist to the street."""
    s, w, d = Quay(), 20, 25
    stone_floor(s, w, d, 11)
    s.box((0, 11 + 9.5, 0.5), (w + 0.6, 19, d + 1), PLASTER)
    s.box((0, 11.2, 0.6), (w + 1.8, 1, d + 2.4), TIMBER)
    joists(s, w, 10.4, d / 2 + 0.8)
    joists(s, w, 10.4, -d / 2 - 0.1)
    s.box((0, 20.75, 0.6), (w + 1.5, 0.7, d + 2.0), 0x4B382E)
    for y in (11.6, 21):
        timbers(s, w + 0.6, 9, 4, y, d / 2 + 1, brace=y < 20)
        for side in (90, 270):
            with s.at(yaw=side):
                timbers(s, d, 9, 5, y, w / 2 + 0.3, brace=y > 20)
    # The gable wall steps up in front of the roof.
    with s.at(0, 30, 0, 90):
        s.roof(d - 1, w, 15, (SLATE, SLATE_DARK), PLASTER, TIMBER, over=1.5, ends=0.2, courses=4)
    r = np.random.default_rng(3)
    for k in range(5):
        run, z = w + 1.4 - k * 4.4, d / 2 + 0.6
        s.box((0, 30 + k * 3.6 + 1.8, z), (run - 0.3, 3.8, 1.8), STONE)
        for row in range(2):
            x = -run / 2
            while x < run / 2 - 0.4:
                e = min(run / 2 - x, r.uniform(2.0, 3.8))
                if not (abs(x + e / 2) < 3.4 + e / 2 and 30.4 < 30.9 + k * 3.6 + row * 1.75 < 38.2):
                    s.box((x + e / 2, 30.95 + k * 3.6 + row * 1.72, z), (e - 0.12, 1.6, 2.15 + r.uniform(-0.1, 0.15)), ROCKS[r.integers(5)])
                x += e
        for e in (-1, 1):  # coping on each step
            if k < 4:
                s.box((e * (run / 2 - 0.9), 30 + k * 3.6 + 3.9, z), (2.9, 0.65, 2.9), STONE_DARK, top=0.92)
    s.box((0, 48.3, d / 2 + 0.6), (3.6, 0.7, 2.9), STONE_DARK)
    s.lathe([(0.9, 48.6), (0.6, 49.4), (1.0, 50.2), (0.7, 51.2), (0.1, 53)], BRASS, 8, (0, 0, d / 2 + 0.6))
    s.box((0, 43, d / 2 + 4), (1.1, 1.3, 8), TIMBER)  # hoist beam, its brace and wheel; the load is a part
    s.beam((0, 39.6, d / 2 + 1.6), (0, 42.6, d / 2 + 5), 0.7, TIMBER)
    s.ring((0, 42.2, d / 2 + 7), 0.7, 0.4, IRON, 8, "x")
    s.part("CQ_HOIST_CRATE", (0, 41.6, d / 2 + 7))
    with s.at(-3.6, 0.6, d / 2):
        s.door(COPPER_DARK, TIMBER, step=STONE_DARK)
    with s.at(5.4, 5.6, d / 2):
        s.window(4.6, 4.6, TIMBER, GLOW)
    s.beam((0.9, 9.4, d / 2), (0.9, 9.4, d / 2 + 1.7), 0.35, IRON)
    s.lantern((0.9, 9.2, d / 2 + 1.5), 0.62)
    for y, xs in ((16.4, (-5, 5)), (25.6, (-5, 5))):
        for x in xs:
            with s.at(x, y, d / 2 + 1):
                s.window(3.6, 4.8, TIMBER, GLOW if (x > 0) == (y > 20) else GLASS, COPPER_DARK)
    with s.at(0, 34.6, d / 2 + 1.5):
        s.window(4, 5, TIMBER, GLOW)
    for side in (90, 270):
        with s.at(yaw=side):
            for y in (16.4, 25.6):
                with s.at(0, y, w / 2 + 0.3):
                    s.window(3.4, 4.4, TIMBER, GLASS)
    with s.at(yaw=180):
        for y in (5.6, 16.4, 25.6):
            for x in (-5, 5):
                with s.at(x, y, d / 2):
                    s.window(3.6, 4.4, TIMBER, GLASS if y < 20 else GLOW)
        timbers(s, w + 0.6, 9, 4, 11.6, d / 2 - 0.1)
        timbers(s, w + 0.6, 9, 4, 21, d / 2 - 0.1, brace=False)
    s.chimney(w / 2 - 3, -6, 33, 48, pots=2, seed=5)
    # On the step and beside it: fire buckets, sacks, a barrel.
    for k in range(3):
        s.yard.bucket((3.4 + k * 2.0, -0.3, d / 2 + 1.9 + 0.3 * (k % 2)), (TIMBER_LIGHT, 0x9C4A34)[k % 2])
    s.yard.barrel((-8.6, -0.2, d / 2 + 2.2), 1.5, 3.8, TIMBER_LIGHT, IRON)
    s.nestle(w, d, 3)
    return s.finish()


def warehouse():
    """Long cargo hall: copper roof, wide wagon doors, lifting dormer."""
    s, w, d = Quay(), 44, 27
    stone_floor(s, w, d, 15, full=0.5)
    s.box((0, 15.2, 0), (w + 1.4, 1.2, d + 1.4), TIMBER)
    s.roof(w, d, 15, (COPPER, COPPER_DARK), PLASTER_DARK, TIMBER, over=2.6, ends=2, courses=5, y=15.6)
    for x in (-1, 1):
        for sz in (-1, 1):
            for k in (0.98, 0.42):
                s.holes.append((np.array((x * w / 2 * k, 5.0, sz * d / 2)), 1.6, 8))
                for y0, y1, z0, z1 in ((-4, 1.2, 4.1, 3.9), (1.2, 5.6, 3.3, 2.5), (5.6, 9.6, 2.1, 1.3), (9.6, 12.6, 1.1, 0.4)):  # stepped buttress
                    s.hull([(x * w / 2 * k + e, y, sz * (d / 2 + z)) for e in (-1.3, 1.3) for y, z in ((y0, -0.2), (y1, -0.2), (y0, z0), (y1 - 0.5, z0 - 0.1), (y1, z1 - 0.3))], STONE_DARK if y0 < 2 else 0x71675B)
    with s.at(0, 0.4, d / 2):
        s.hole(15, 15, 7)
        s.arch(11, 7.5, 4.4, 1.6, 1.4, ASHLAR, fill=CHAR, n=6)
        s.hull([(e, y, z) for e in (-0.8, 0.8) for y in (11.6, 14.2) for z in (0.2, 1.9)], STONE_DARK)  # keystone
        s.box((0, 8.9, 0.5), (11, 0.7, 0.9), TIMBER)
        for k in range(7):
            s.box((-4.5 + k * 1.5, 9 + (4.0 - abs(k - 3) ** 1.6 * 0.42) / 2, 0.4), (1.4, 3.8 - abs(k - 3) ** 1.6 * 0.42, 0.4), TIMBER_LIGHT)
        s.part("CQ_WAGON_DOOR", (-5.4, 0.15, 0.6)).part("CQ_WAGON_DOOR", (5.4, 0.15, 0.6), 180)
        for x in (-1, 1):
            s.yard.cylinder((x * 6.6, -0.9, 2.2), 0.8, 3.4, STONE_DARK, 8, 0.6)  # wheel guards
        for k in range(5):  # ramp of worn setts
            s.yard.hull([(-6.6 + 2.64 * (k + e), y, z) for e in (0.03, 0.97) for y, z in ((-3, 0), (-0.05, 0), (-0.95 - 0.1 * (k % 2), 6 + k % 3 * 0.4), (-3, 6))], (BASALT[k % 4], 0x71675B)[k % 2])
    with s.at(15, 0.4, d / 2):
        s.door(COPPER_DARK, TIMBER, step=STONE_DARK)
    s.beam((11.2, 10.4, d / 2), (11.2, 10.4, d / 2 + 2), 0.4, IRON)
    s.lantern((11.2, 10.2, d / 2 + 1.8), 0.7)
    for x in (-15, 15):
        with s.at(x, 6 if x < 0 else 12.4, d / 2):
            s.window(5, 4.6 if x < 0 else 2.0, TIMBER, GLOW if x < 0 else GLASS)
    # Dormer with a hoist over the wagon doors.
    with s.at(0, 15, d / 2 - 5):
        s.box((0, 6, 0), (11, 12, 11), PLASTER)
        timbers(s, 11, 10.5, 2, 1.2, 5.5)
        with s.at(yaw=90):
            s.roof(11, 11, 6.5, (COPPER, COPPER_DARK), PLASTER, TIMBER, over=1.4, ends=1.4, courses=3, y=12)
        with s.at(0, 6, 5.6):
            s.window(5, 6, TIMBER, GLOW, sill=False)
        s.box((0, 16, 8.5), (1.1, 1.3, 8), TIMBER)
        s.beam((0, 13.6, 5.6), (0, 15.6, 9), 0.7, TIMBER)
        s.ring((0, 15, 11.6), 0.7, 0.4, IRON, 8, "x")
        s.part("CQ_HOIST_BALES", (0, 14.4, 11.6))
    for side in (90, 270):
        with s.at(0, 0, 0, side):
            for x in (-7, 7):
                with s.at(x, 9, w / 2):
                    s.window(4, 5, TIMBER, GLASS)
            with s.at(0, 21.5, w / 2):
                s.window(4, 4, TIMBER, GLOW)
            timbers(s, d - 1, 1.0, 5, 15.8, w / 2, brace=False)
    with s.at(yaw=180):
        for x in (-14, -5, 5, 14):
            with s.at(x, 8, d / 2):
                s.window(4, 5, TIMBER, GLASS if x > 0 else GLOW)
    for x in (-13, 13):
        s.chimney(x, -5, 23, 31.5, 3, 3, pots=1, seed=int(x) + 20)
    # Scorched on the left, where sparks came over: soot above the openings, a roof patch in raw planks.
    for x, y, z in ((-7, 12, 0), (7, 12, 0), (0, 24, 0)):
        with s.at(0, 0, 0, 270), s.at(x, y, w / 2):
            s.hull([(a, b, c) for a, b in ((-2.4, 0.4), (2.4, 0.4), (3, 2), (0.8, 5.0 if y < 20 else 3.4), (-1.6, 4 if y < 20 else 2.6)) for c in (-0.1, 0.5)], CHAR_GREY)
    slope, rise = 15 / (d / 2), 15.6 + 15
    for k in range(6):
        u, z = -19.8 + k * 1.75, 4.2 + k % 2 * 0.9 + (k == 3) * 0.7
        s.hull([(u + e, rise - slope * q + up, q) for e in (0.08, 1.62) for q in (z, z + 7.6 - k % 3 * 0.6) for up in (0.6, 1.62)], (TIMBER_LIGHT, 0x946E4C, 0x866143)[k % 3])
    for q in (6, 10.4):
        s.hull([(u, rise - slope * (q + e) + up, q + e) for u in (-20, -9.2) for e in (-0.3, 0.3) for up in (1.2, 1.95)], 0x6B4A33)
    s.yard.ladder((-19.5, -0.4, d / 2 + 6.4), (-17.6, 16.2, d / 2 + 2.9), rungs=11)
    # Goods waiting by the wagon doors.
    s.yard.crate((9.2, -0.2, d / 2 + 3.4), 3.6, TIMBER_LIGHT, TIMBER, 12)
    s.yard.barrel((-8.8, -0.2, d / 2 + 3), 1.7, 4.4, 0x8A6A48, IRON)
    s.yard.sack((-11.4, -0.1, d / 2 + 3.2)).sack((-12.8, -0.1, d / 2 + 4.4), 2.0, PLASTER_DARK, 40)
    s.nestle(w, d, 8, 11)
    return s.finish()


def burnt_house():
    """Gutted by the fire: ragged stone walls, one gable with its chimney, charred rafters. Live embers and smoke are parts."""
    s, w, d = Quay(), 26, 20
    s.box((0, -1.8, 0), (w, 4.6, d), STONE_DARK)
    s.holes.append((np.array((0, 0.0, d / 2)), 2.6, 4))
    s.footing(w, d, 77, 0.5, 1.6)
    s.box((0, 0.7, 0), (w - 3, 0.6, d - 3), CHAR_GREY)
    r = np.random.default_rng(12)

    def wall(run, tops, z, skip=()):  # laid stone by stone and broken off at different heights
        n = len(tops)
        for k, h in enumerate(tops):
            if k in skip:
                continue
            x0, y = ((k + 0.5) / n - 0.5) * run, 0.0
            while y < h - 0.3:
                tall = min(h - y, r.uniform(1.4, 2.0))
                sooty = y > h * 0.5 and h > 5
                cut = r.uniform(-0.25, 0.25) * run / n
                for a, b in ((-run / n / 2, cut), (cut, run / n / 2)):
                    if y + tall < h - 0.2 or r.random() < 0.7:
                        tone = (CHAR_GREY, 0x5A514A)[r.integers(2)] if sooty and r.random() < 0.7 else ROCKS[r.integers(5)]
                        o = r.uniform(-0.12, 0.16)
                        s.hull([(x0 + x + r.uniform(-0.08, 0.08), y + v + r.uniform(-0.1, 0.1), z + e * (1 + o)) for x in (a, b) for v in (0, tall) for e in (-1, 1)], tone)
                y += tall
    wall(w, (10.5, 9.4, 7, 0, 6.2, 4.4, 7.6), d / 2 - 1, skip=(3,))
    wall(w, (11, 10.4, 10.8, 8, 5, 3, 5.4), -d / 2 + 1)
    with s.at(yaw=90):
        wall(d - 2, (7.4, 5, 3.2, 4.6, 5.2), w / 2 - 1)
    with s.at(yaw=270):  # the standing gable
        s.hull([(x, y, w / 2 + z) for x, y in ((-d / 2, 0), (d / 2, 0), (d / 2, 11), (0.6, 22), (-d / 2, 11)) for z in (-2, 0)], PLASTER_DARK)
        s.box((0, 5.6, w / 2 - 0.9), (d + 0.6, 11.2, 2.6), STONE)
        with s.at(0, 0.4, w / 2 + 0.4):
            s.hole(5.4, 30, 14)
            s.face(d - 1, 10.6, 8, 0.7)
        timbers(s, d - 0.4, 1.2, 4, 10.8, w / 2, brace=False)
        for e in (-1, 1):
            s.beam((e * 9.4, 11.6, w / 2 + 0.1), (0.6 * e, 21.4, w / 2 + 0.1), 0.8, CHAR)
        s.hull([(x, y, w / 2 + 0.15 - z) for x, y in ((-5, 11.9), (6, 11.9), (3.4, 18), (0, 21)) for z in (0, 0.45)], CHAR_GREY)
    s.chimney(-w / 2 - 1.4, 0, 0, 27.6, 3.6, 5.2, pots=0, seed=9, top=0.8)
    for x, keep in ((-8.4, 1.0), (-4.2, 1.0), (0, 0.74), (4.4, 0.42)):  # rafters, fewer and shorter toward the burn
        for e in (-1, 1):
            t = keep if e > 0 else min(1, keep + 0.2)
            y0 = 10.6 if x < 4 else 7
            a, b = np.array((x, y0, e * (d / 2 - 0.6))), np.array((x, y0 + 10.8 * t, e * (d / 2 - 0.6) * (1 - t)))
            s.beam(a, a + (b - a) * 0.55, 1.0, CHAR)
            s.hull([a + (b - a) * q + (u * k, v * k, 0) for q, k in ((0.53, 0.42), (0.8, 0.33), (1.0, 0.1 if t < 1 else 0.3)) for u, v in ((-1, 0), (1, 0), (0, 1), (0, -1))], 0x342D2A)
    s.beam((-12, 21.6, 0), (-3, 21.4, 0), 1.2, CHAR)
    for q in (0.3, 0.62):  # two battens still nailed across
        s.beam((-9.6, 10.6 + 10.8 * q + 0.7, (d / 2 - 0.6) * (1 - q)), (-3.2 + 3 * q, 10.6 + 10.8 * q + 0.7, (d / 2 - 0.6) * (1 - q)), 0.5, 0x342D2A)
    for a, b in (((8, 0.8, 5), (-1, 7, -4)), ((9.6, 1, -5), (2, 1.6, 6)), ((-2, 1, 6), (6, 5.4, 2)), ((12, 6, 3), (4, 0.8, -7))):
        s.beam(a, b, 1.1, CHAR, 6)
    for x, y, z, k in ((3, 1.2, 0, 7), (-5, 1, -3, 6), (8, 1, 1, 5), (9.4, 0.8, -4.6, 4)):
        s.rock((x, y, z), (k, k * 0.55, k * 0.8), (CHAR_GREY, 0x6B625C, CHAR)[int(k) % 3], int(k * 3), 16)
    for k in range(26):  # fallen slates and stone
        x, z = r.uniform(-11, 11), r.uniform(-7.5, 7.5)
        s.box((x, 1.2, z), (r.uniform(1, 1.9), r.uniform(0.25, 0.7), r.uniform(0.9, 1.5)), (SLATE, CHAR_GREY, 0x6B625C, SLATE_DARK)[k % 4], r.uniform(0, 180), r.uniform(-25, 25), r.uniform(-20, 20))
    for e in (-1, 1):  # door posts still upright, the lintel dropped at one end
        s.beam((e * 2.9, 0, d / 2 - 0.9), (e * 2.7, 8.8 if e < 0 else 7.4, d / 2 - 0.9), 1.1, CHAR, 6)
    s.beam((-3.6, 9.2, d / 2 - 0.9), (3.4, 7.8, d / 2 - 0.9), 1.1, CHAR, 6)
    s.box((-7.4, 2.6, -5.6), (5.4, 0.4, 3.4), IRON).box((-10, 3.6, -5.6), (0.3, 3.4, 3.4), IRON)  # iron bed
    for x, z, yaw, k in ((3.4, 0.8, 0, 1.0), (8.2, 1.6, 70, 0.75), (-4.4, -2.8, 200, 0.85)):
        s.part("CQ_EMBERS_GLOW", (x, 1.9, z), yaw, k)
    s.part("CQ_LAST_FIRE_GLOW", (6.4, 1.9, -3.4)).part("CQ_SMOULDER", (0.6, 1.0, -5.2)).part("CQ_SMOULDER", (9.4, 1.0, 5.6), 100, 0.7)
    for k in range(9):  # slates and stone thrown clear
        s.yard.box((r.uniform(-11, 13), -0.2, r.uniform(11, 14.5)), (r.uniform(1, 1.9), 0.6, r.uniform(0.9, 1.5)), (SLATE, CHAR_GREY, STONE)[k % 3], r.uniform(0, 180), r.uniform(-20, 20))
    s.yard.hull([(x, y, z) for x in (-2.8, 2.8) for y, z in ((-3, 9), (0.6, 9), (-0.7, 12.6), (-3, 12.6))], STONE_DARK)
    s.nestle(w, d, 21, 10)
    return s.finish()


def fire_cart():
    """Hand pump on wheels, with buckets. Wheels and the pumping beam are parts."""
    s = Quay()
    for k in range(4):
        s.box((0, 2.9, -1.74 + k * 1.16), (9.2 - 0.15 * (k % 2), 0.5, 1.08), TIMBER_LIGHT)
    for e in (-1, 1):
        s.box((0, 2.5, e * 1.5), (9.6, 0.7, 0.6), TIMBER)
        s.box((0, 3.4, e * 2.2), (9.0, 0.7, 0.3), TIMBER)
        s.part("CQ_CART_WHEEL", (-0.4, 2.2, e * 2.9))
        s.beam((-4, 2.6, e * 1.5), (-10.8, 1.3, e * 1.1), 0.5, TIMBER)
        s.beam((-10.4, 1.36, e * 1.1), (-11.4, 1.2, e * 1.06), 0.7, ROPE, 6)
        s.beam((-3.6, 2.4, e * 1.3), (-3.8, -0.2, e * 1.3), 0.4, TIMBER)
    s.beam((-0.4, 2.2, -3.3), (-0.4, 2.2, 3.3), 0.5, IRON, 6)
    s.box((-10.6, 1.35, 0), (0.45, 0.45, 2.4), TIMBER)
    s.lathe([(2.45, 3.2), (2.8, 4.6), (2.85, 5.6), (2.5, 7.4), (2.2, 7.4), (2.2, 7.0)], TIMBER_LIGHT, 14, (-1.4, 0, 0))
    for y in (3.6, 6.6):
        s.lathe([(2.72, y), (2.78, y + 0.42)], BRASS, 14, (-1.4, 0, 0))
    s.part("CQ_CART_WATER", (-1.4, 7.05, 0))
    s.lathe([(1.0, 3.1), (0.95, 3.5), (0.62, 3.7), (0.62, 7.6), (0.85, 7.8), (0.85, 8.2), (0.4, 8.6), (0.22, 9.6)], (BRASS, 0xA9722F, BRASS, BRASS, 0xA9722F, BRASS, IRON), 10, (3, 0, 0))
    s.beam((3, 6.8, 0), (3.9, 7.1, 0), 0.9, BRASS, 8)
    s.beam((3.7, 7.1, 0), (6.9, 8.6, 0), 0.55, BRASS, 8)
    s.beam((6.7, 8.5, 0), (7.6, 8.9, 0), 0.85, 0xA9722F, 8)
    s.part("CQ_CART_HANDLE", (3, 9.5, 0))
    for k in range(3):  # leather hose, coiled
        s.ring((4.1, 3.4 + k * 0.42, 0), 1.35 - 0.1 * k, 0.42, 0x6B4632, 10)
    for k, (x, z) in enumerate(((5, 4), (6.8, 3), (6, 5.6), (7.6, 5))):
        s.bucket((x, -0.1, z), (TIMBER_LIGHT, 0x9C4A34)[k % 2], WATER)
    return s.finish()


def wheel(r=2.0, spokes=8, wide=0.55):
    """Cart wheel turning about its own Z."""
    s = Build()
    s.ring((0, 0, 0), r - 0.14, 0.5, TIMBER, 14, "z", wide=wide)
    s.ring((0, 0, 0), r + 0.12, 0.14, IRON, 14, "z", wide=wide + 0.1)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        s.beam((math.cos(a) * 0.3, math.sin(a) * 0.3, 0), (math.cos(a) * (r - 0.2), math.sin(a) * (r - 0.2), 0), 0.26, TIMBER_LIGHT)
    return s.cylinder((0, 0, -0.55), 0.46, 1.1, BRASS, 8, 0.36, pitch=90)


def smithy():
    """Low chain forge with an open front and a heavy stack. Fire, coals, bellows, grindstone and sign are parts."""
    s, w, d = Quay(), 30, 22
    with s.at(-6, 0, 0):
        stone_floor(s, 18, d, 12, faces=(0, 180, 270))
        s.roof(18, d, 9, (SLATE, SLATE_DARK), STONE, TIMBER, over=2, ends=1.6, courses=4, y=12)
        with s.at(-4, 0.4, d / 2):
            s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
        with s.at(4.4, 6.4, d / 2):
            s.window(4.4, 4, TIMBER, GLOW)
        with s.at(0, 0, 0, 270):
            for x in (-5, 5):
                with s.at(x, 6.8, 9):
                    s.window(3.8, 4, TIMBER, GLOW)
        with s.at(0, 6.4, -d / 2, 180):
            s.window(3.8, 4, TIMBER, GLOW)
    # Forge bay
    s.box((10, -1.7, 0), (15, 4.2, d), STONE_DARK)
    r = np.random.default_rng(4)
    for i in range(5):  # flagged floor
        for j in range(6):
            s.box((4.2 + i * 2.9, 0.42 + r.uniform(-0.05, 0.08), -8 + j * 3.4), (2.75, 0.3, 3.25), ROCKS[r.integers(5)])
    s.box((10, 5.6, -d / 2 + 1), (15, 12, 2), STONE)
    with s.at(10, 0.6, -d / 2 + 2):
        s.face(14, 10.6, 21, 0.75)
    with s.at(10, 0.6, -d / 2, 180):
        s.face(14, 10.6, 22, 0.6)
    s.box((10, 2.9, -5), (8.6, 5.4, 6.8), STONE)  # hearth: a rim of dressed stone round a sunken bed
    with s.at(10, 0.6, -1.6):
        s.hole(4.6, 3.4, 1.4)
        s.face(8.4, 4.8, 23, 0.8)
        s.arch(3, 1.6, 1.1, 0.7, 0.5, ASHLAR, fill=CHAR, n=3)
    for x in (6.0, 14.0):
        s.box((x, 6.2, -5), (1.2, 1.4, 7.4), ASHLAR)
    for z in (-8.1, -1.9):
        s.box((10, 6.15, z), (6.9, 1.3, 1.2), ASHLAR)
    s.box((10, 5.85, -5), (6.8, 0.5, 5.2), CHAR)
    s.part("CQ_FORGE_COALS_GLOW", (10, 6.2, -5)).part("CQ_FORGE_FIRE_GLOW", (10, 6.35, -5.4))
    for x in (6.0, 14.0):  # hood on two stone cheeks
        s.box((x, 8.6, -7.6), (1.3, 4.2, 2.6), 0x7B7164)
    s.hull([(10 + x, y, -5 + z) for x, y, z in [(a * 5, 10.5, b * 4) for a in (-1, 1) for b in (-1, 1)] + [(a * 5, 11.3, b * 4) for a in (-1, 1) for b in (-1, 1)] + [(a * 2.3, 17, b * 2.3) for a in (-1, 1) for b in (-1, 1)]], STONE_DARK)
    s.box((10, 10.7, -5), (10.6, 0.5, 8.6), IRON)
    s.chimney(10, -5, 16, 33.6, 4.6, 4.6, pots=2, seed=7, top=0.86)
    s.box((10, 22, -5), (5.4, 0.9, 5.4), BRASS)
    for x in (4.6, 16.6):
        s.box((x, 5.4, d / 2 - 1.4), (1.3, 11, 1.3), TIMBER).box((x, 0.6, d / 2 - 1.4), (2, 1.4, 2), STONE_DARK)
        for e in (-1, 1):
            if 3 < x + e * 2.6 < 18.4:
                s.beam((x, 7.4, d / 2 - 1.4), (x + e * 2.6, 10.4, d / 2 - 1.4), 0.7, TIMBER)
    s.box((10.6, 10.7, d / 2 - 1.4), (14.6, 1.0, 1.2), TIMBER)
    for n, (z0, y0, z1, y1) in enumerate(((-4, 14.6, d / 2 + 1, 10.6), (-4, 14.6, -d / 2 - 1, 11.6))):  # lean-to roof, in sheets
        for k in range(5):
            x = 3.2 + k * 3.04
            s.hull([(x + e, y + t, z) for e in (0.05, 3.0) for y, z in ((y0, z0), (y1, z1)) for t in (-0.1, 0.6)], (COPPER, 0x5D8073, COPPER_DARK, COPPER, 0x6D8C7C)[k])
            if k and n == 0:
                s.hull([(x + e, y + t, z) for e in (-0.14, 0.14) for y, z in ((y0, z0), (y1, z1)) for t in (0.4, 0.95)], COPPER_DARK)
        for x in (4.6, 10.6, 16.6):
            s.hull([(x + e, y + t, z) for e in (-0.35, 0.35) for y, z in ((y0, z0), (y1, z1 * 0.97)) for t in (-0.9, -0.05)], TIMBER)
    # Anvil on its stump, quench tub, grindstone, bellows, tools.
    s.lathe([(1.5, 0.4), (1.3, 1.2), (1.35, 2.9)], TIMBER, 10, (8, 0, 4))
    s.ring((8, 2.3, 4), 1.4, 0.25, IRON, 10)
    s.box((8, 3.2, 4), (2.2, 0.5, 1.5), SLATE_DARK).box((8, 3.75, 4), (1.2, 0.7, 0.9), SLATE_DARK)
    s.hull([(8 + x, y, 4 + z) for x, y, z in ((-3.0, 4.75, 0), (-1.4, 4.9, 0.75), (-1.4, 4.9, -0.75), (2, 4.9, 0.75), (2, 4.9, -0.75), (1.7, 4.0, 0.6), (1.7, 4.0, -0.6), (-1.2, 4.0, 0.5), (-1.2, 4.0, -0.5))], SLATE_DARK)
    s.beam((7.2, 5.1, 4.5), (9.8, 5.2, 3.6), 0.28, TIMBER_LIGHT).box((7.0, 5.2, 4.6), (0.7, 0.6, 1.3), IRON, yaw=-20)
    s.barrel((13.2, 0.4, 3.4), 1.7, 3.2, TIMBER, IRON, 12).part("CQ_QUENCH_WATER", (13.2, 3.35, 3.4))
    for x in (4.2, 5.8):
        s.beam((x, 0.4, 6.4), (x, 3.0, 7.4), 0.4, TIMBER).beam((x, 0.4, 8.4), (x, 3.0, 7.4), 0.4, TIMBER)
    s.part("CQ_GRINDSTONE", (5.0, 3.1, 7.4), 90).part("CQ_BELLOWS", (6.2, 6.6, -5.0), 90)
    s.box((5.0, 2.8, -5), (1.8, 5.0, 2.4), TIMBER)
    s.box((14.6, 8.4, -8.8), (4.4, 0.4, 0.4), IRON)
    for k in range(5):  # tongs and hammers on a rail
        x = 12.8 + k * 0.9
        s.beam((x, 8.3, -8.7), (x + 0.1, 5.6 + 0.5 * (k % 3), -8.7), 0.22, IRON if k % 2 else TIMBER_LIGHT)
        if k % 2 == 0:
            s.box((x, 8.1, -8.6), (0.55, 0.5, 1.0), IRON)
    for k in range(6):  # finished chain on the post
        s.ring((16.6, 9.6 - k * 1.3, d / 2 - 0.4), 0.82, 0.32, BRASS if k == 0 else SLATE, 8, "z" if k % 2 else "x")
    for k in range(4):
        s.beam((17.0, 0.6 + 0.32 * k, -3 + 0.2 * k), (17.0 - 0.3 * k, 0.6 + 0.32 * k, 4), 0.32, IRON)
    s.beam((-6, 9.6, d / 2), (-6, 9.6, d / 2 + 4.2), 0.45, IRON).beam((-6, 8.2, d / 2), (-6, 9.5, d / 2 + 2.4), 0.3, IRON)
    s.part("CQ_SMITH_SIGN", (-6, 9.4, d / 2 + 2.6), 90)
    s.yard.logs((-18.6, -0.2, -2), 0, 3, 4.4)
    s.yard.bucket((1.2, -0.4, d / 2 + 1.6)).bucket((-13.4, -0.4, d / 2 + 1.8), 0x9C4A34, WATER)
    for k in range(5):  # worn flags down to the road
        s.yard.hull([(3.2 + 2.9 * (k + e), y, z) for e in (0.03, 0.97) for y, z in ((-3, d / 2 - 0.2), (0.35, d / 2 - 0.2), (-0.6 - 0.12 * (k % 2), d / 2 + 4 + k % 3 * 0.5), (-3, d / 2 + 4))], (BASALT[k % 4], 0x71675B)[k % 2])
    s.nestle(w, d, 5)
    return s.finish()


def cottage():
    """Dock worker's cottage: cross gable, outside chimney."""
    s, w, d = Quay(), 24, 18
    stone_floor(s, w, d, 5, full=0.75)
    s.box((0, 8.6, 0), (w - 0.6, 8, d - 0.6), PLASTER)
    timbers(s, w - 0.6, 7.4, 6, 5, d / 2 - 0.3)
    for side, half in ((90, w / 2), (270, w / 2)):
        with s.at(yaw=side):
            timbers(s, d - 0.6, 7.4, 4, 5, half - 0.3)
            if side == 270:
                with s.at(0, 9, half - 0.2):
                    s.window(3.6, 3.8, TIMBER, GLOW)
                with s.at(0, 16.4, half - 0.2):
                    s.window(2.4, 2.6, TIMBER, GLASS)
    s.roof(w, d, 11, (COPPER, COPPER_DARK), PLASTER, TIMBER, over=2.2, ends=1.8, courses=4, y=12.6)
    with s.at(-5.5, 0, d / 2 + 1.5):  # porch gable
        s.box((0, 5.5, -1), (9.4, 13, 5), PLASTER)
        timbers(s, 9.4, 11.6, 2, 0.2, 1.5, brace=False)
        with s.at(yaw=90):
            s.roof(6, 9.4, 6.4, (COPPER, COPPER_DARK), PLASTER, TIMBER, over=1.3, ends=1, courses=3, y=12)
        s.box((0, -1.6, -1), (9.4, 4, 5), STONE)
        with s.at(0, 0.6, 1.5):
            s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
        s.lathe([(1.4, 0), (1.4, 0.5)], BRASS, 12, (0, 14, 1.4))  # round vent over the door
        s.beam((4.0, 9.8, 1.6), (4.0, 9.8, 3.6), 0.35, IRON)
        s.lantern((4.0, 9.6, 3.3), 0.62)
    with s.at(6, 8.6, d / 2 - 0.3):
        s.window(5.4, 4, TIMBER, GLOW, COPPER_DARK)
    with s.at(yaw=180):
        timbers(s, w - 0.6, 7.4, 5, 5, d / 2 - 0.3)
        for x in (-2.4, 7):
            with s.at(x, 8.8, d / 2 - 0.2):
                s.window(3.4, 3.8, TIMBER, GLOW)
    s.chimney(w / 2 + 1.2, -2, -3.5, 23.6, 4.2, 5.4, pots=1, seed=14, top=0.72)
    s.yard.logs((6.6, -0.1, d / 2 + 2.2), 90, 2, 3.4)
    s.yard.barrel((11, -0.3, d / 2 + 2), 1.4, 3.4, 0x8A6A48, IRON).bucket((2.2, -0.1, d / 2 + 2.4))
    s.ring((-10.4, 7.6, d / 2 + 0.6), 1.2, 0.5, 0x9C4A34, 10, "z")  # a net ring on the wall
    s.nestle(w, d, 11)
    return s.finish()


def tavern():
    """Corner house with a round stair tower under a copper cone."""
    s, w, d = Quay(), 32, 24
    stone_floor(s, w, d, 11, full=0.5)
    s.box((0, 16.4, 0.6), (w + 0.6, 11, d + 1.2), PLASTER_DARK)
    s.box((0, 11.1, 0.6), (w + 1.4, 0.8, d + 2.0), TIMBER)
    joists(s, w - 6, 10.4, d / 2 + 0.9, 2.6)
    timbers(s, w + 0.6, 10.4, 7, 11.3, d / 2 + 1.2)
    s.roof(w, d + 1, 13, (SLATE, SLATE_DARK), PLASTER_DARK, TIMBER, over=2.2, ends=1.8, courses=5, y=22)
    with s.at(w / 2 - 1, 0, d / 2 - 1):
        s.lathe([(7.4, -4), (7.0, 1.4), (6.3, 1.7), (6.0, 26)], (BASALT[0], BASALT[1], STONE), 16)
        s.hole(1, 1)
        for a in (-36, 36, 108):
            for y in (6.4, 18.6):
                with s.at(0, y, 0, a), s.at(0, 0, 6.0):
                    s.window(2.8, 4.4, TIMBER, GLOW)
        r = np.random.default_rng(31)
        for row in range(11):  # facing stones round the drum
            y = 2.4 + row * 2.05
            for k in range(14):
                a = (k + 0.5 * (row % 2)) * 360 / 14 + r.uniform(-4, 4)
                near = min(abs((a - b + 180) % 360 - 180) for b in (-36, 36, 108))
                if 140 < (a % 360) < 300 or (near < 27 and (abs(y - 6.4) < 4.0 or abs(y - 18.6) < 4.0)) or 10.4 < y < 13 or r.random() > 0.62:
                    continue
                with s.at(0, y, 0, a):
                    s.box((0, 0, 6.12 - row * 0.02), (r.uniform(1.6, 2.4), 1.7, 0.7), ROCKS[r.integers(5)], top=0.96)
        s.lathe([(6.7, 11), (6.7, 12.2)], TIMBER, 16)
        s.lathe([(6.3, 24.4), (7.6, 26.2), (7.4, 27)], (TIMBER, TIMBER), 16)
        for k, (r0, y0, r1, y1) in enumerate(((8.4, 26.8, 6.0, 31.4), (6.3, 30.9, 4.1, 36.2), (4.35, 35.7, 2.4, 41.6), (2.6, 41.1, 0.3, 48))):
            s.lathe([(r0, y0), (r0, y0 + 0.5), (r1, y1)], (COPPER, COPPER_DARK, 0x5D8073, COPPER_DARK)[k], 16)
        s.lathe([(0.3, 46.8), (0.7, 48.2), (0.25, 49), (0.18, 51.2)], BRASS, 8)
        s.part("CQ_VANE", (0, 51, 0), 30)
    with s.at(-2, 0.6, d / 2):
        s.door(COPPER_DARK, TIMBER, w=5, step=STONE_DARK)
        for k in range(4):  # copper awning on brackets
            s.hull([(-5 + 2.5 * (k + e), y, z) for e in (0.02, 0.98) for y, z in ((11.4, 0), (12.1, 0), (9.6, 6), (10.1, 6))], (COPPER, 0x5D8073, COPPER_DARK, COPPER)[k])
        for x in (-4.4, 4.4):
            s.beam((x, 6, 0.4), (x, 9.9, 5.2), 0.6, TIMBER).beam((x, 10.6, 0.2), (x, 9.6, 5.6), 0.5, TIMBER)
        s.lantern((0, 9.9, 4.4), 0.6)
    for x in (-10.5, 7):
        with s.at(x, 5.8, d / 2):
            s.window(4.6 if x < 0 else 3.4, 5, TIMBER, GLOW, None)
    for x in (-11, -2, 6):
        with s.at(x, 17, d / 2 + 1.2):
            s.window(3.6, 5, TIMBER, GLOW if x else GLASS, COPPER_DARK)
    with s.at(0, 0, 0, 270):
        timbers(s, d + 0.8, 10.4, 5, 11.3, w / 2 + 0.3, brace=False)
        for x, y in ((-5, 6), (5, 6), (-5, 17), (5, 17)):
            with s.at(x, y, w / 2 + 0.3):
                s.window(3.6, 4.6, TIMBER, GLOW if x < 0 else GLASS)
    with s.at(yaw=180):
        timbers(s, w + 0.6, 10.4, 7, 11.3, d / 2)
        for x in (-9.2, 0, 9.2):
            for y in (5.8, 17):
                with s.at(x, y, d / 2):
                    s.window(3.4, 4.6, TIMBER, GLOW if (x > 0) == (y > 9) else GLASS)
    s.chimney(-10, -5, 27, 41.2, 4, 4, pots=2, seed=17)
    s.box((-13.5, 13, d / 2 + 4), (0.8, 0.8, 7), TIMBER).beam((-13.5, 10.8, d / 2 + 1), (-13.5, 12.8, d / 2 + 4.6), 0.55, TIMBER)
    s.part("CQ_TAVERN_SIGN", (-13.5, 12.6, d / 2 + 5.8))
    # Outside table life: benches, a barrel to stand round, mugs.
    s.yard.bench((-10.6, -0.3, d / 2 + 2.2), 6)
    s.yard.barrel((-6.0, -0.2, d / 2 + 5), 1.6, 3.6, TIMBER_LIGHT, IRON)
    for x, z in ((-6.4, 0.3), (-5.4, -0.4)):
        s.yard.lathe([(0.32, 3.3), (0.36, 4.1), (0.28, 4.1), (0.26, 3.9)], BRASS, 7, (x, 0, d / 2 + 5 + z))
    s.yard.barrel((3.6, -0.2, d / 2 + 2), 1.5, 3.8, 0x8A6A48, IRON).barrel((4.6, -0.2, d / 2 + 4.8), 1.3, 3.2, TIMBER_LIGHT, IRON)
    s.nestle(w, d, 13, 9)
    return s.finish()


def kiln():
    """The Ashglass Kiln: a brick bottle kiln rising out of a glass-fronted showroom. Fires, glass, sign and smoke are parts."""
    s, brick = Quay(), (0x9C4A34, 0x8E4431, 0xA65640, 0x7E3A2E)
    prof = [(16, -4), (15.6, 1), (15, 1.2), (14.6, 9), (14.2, 11), (13.2, 19), (10.6, 28), (9.9, 30), (7.0, 40), (5.4, 50), (5.0, 56), (5.0, 58.6), (3.6, 58.6), (3.4, 56)]
    curve = lambda y: float(np.interp(y, [p[1] for p in prof[2:11]], [p[0] for p in prof[2:11]]))  # noqa: E731
    with s.at(0, 0, -8):
        s.lathe(prof, [STONE_DARK, STONE_DARK, *(brick[0], brick[1]) * 4, brick[3], IRON, CHAR], 18)
        for y, t in ((9.4, 1.6), (28.4, 1.6), (44, 1.0)):  # brass hoops, bolted
            s.lathe([(curve(y) + 0.25, y - t * 0.7), (curve(y) + 0.6, y - t / 2), (curve(y + t) + 0.75, y + t / 2), (curve(y + t) + 0.2, y + t * 0.7)], BRASS, 18)
        s.lathe([(5.2, 55.2), (6.2, 56.2), (6.2, 57.6), (5.2, 58.2)], (STONE_DARK, STONE_DARK, 0x71675B), 18)
        r, row, y = np.random.default_rng(2), 0, 1.8
        while y < 54:  # courses of brick standing proud, more of them low down
            tall = 1.15 if y < 28 else 1.0
            n = max(9, int(2 * math.pi * curve(y) / 3.0))
            for k in range(n):
                a = (k + 0.5 * (row % 2)) * 360 / n
                mouth = y < 12 and min(abs((a - b + 180) % 360 - 180) for b in (100, 260)) < 20
                if mouth or 7.6 < y < 11.6 or 26.6 < y < 30.4 or 42.6 < y < 45.6 or r.random() > (0.34 if y < 30 else 0.24) or (y < 16 and abs((a + 180) % 360 - 180) < 60):
                    continue
                with s.at(0, y + tall / 2, 0, a):
                    s.box((0, 0, curve(y + tall / 2) - 0.02), (2.3, tall, 0.62), brick[r.integers(4)], pitch=-math.degrees(math.atan2(curve(y) - curve(y + 4), 4)))
            y, row = y + tall + 0.12, row + 1
        for a in range(0, 360, 60):  # iron ribs
            t = math.radians(a + 12)
            for (r0, y0), (r1, y1) in zip([(15.1, 1), (13.5, 19), (10.4, 29), (7.4, 40)], [(13.5, 19), (10.4, 29), (7.4, 40), (5.3, 55)]):
                s.beam((r0 * math.cos(t), y0, r0 * math.sin(t)), (r1 * math.cos(t), y1, r1 * math.sin(t)), 0.85, SLATE_DARK)
        for a in (100, 260):  # fire mouths either side
            with s.at(yaw=a), s.at(0, 1, 14.2):
                s.box((0, 3, 0.6), (9.6, 9.4, 1.6), STONE_DARK)
                s.arch(5.5, 4, 3, 1.5, 2.6, STONE, fill=None, n=5)
                s.hull([(x, y, z) for x, y in ((-2.7, 0), (2.7, 0), (2.7, 4), (1.7, 6.3), (0, 7), (-1.7, 6.3), (-2.7, 4)) for z in (1.3, 1.45)], CHAR)
                s.box((0, 0.1, 2.4), (7.6, 0.8, 3.4), STONE_DARK)
                for x in (-1.6, 0, 1.6):
                    s.beam((x, 0.6, 2.9), (x, 3.0, 2.9), 0.26, IRON)
                s.beam((-2.6, 2.6, 2.9), (2.6, 2.6, 2.9), 0.3, IRON)
                s.part("CQ_KILN_FIRE_GLOW", (0, 0.5, 2.1))
        s.part("CQ_KILN_CROWN", (0, 57.2, 0))
    # Showroom
    w, d = 34, 14
    with s.at(0, 0, 10):
        s.box((0, -1.5, 0), (w, 5, d - 0.4), STONE)
        s.footing(w, d - 0.8, 60, 0.6, 1.5)
        s.box((0, 7, -0.4), (w, 14, d - 0.8), STONE)
        for x in (-1, 1):
            for k in range(7):
                s.box((x * (w / 2 - 0.4), 1.6 + k * 1.95, d / 2 - 0.9), (1.9 if k % 2 else 1.5, 1.85, 1.5), ASHLAR if k % 2 else 0x928878)
            with s.at(0, 1, 0, 90 * x), s.at(0, 0, w / 2):
                s.face(d - 2, 12.4, 40 + x, 0.7)
        s.box((0, 14.0, 0), (w + 1.2, 0.7, d + 1.2), 0xA9722F).box((0, 14.65, 0), (w + 2, 0.7, d + 2), BRASS)
        for k in range(17):  # dentils under the cornice
            s.box(((k - 8) * 2.02, 13.3, d / 2 - 0.5), (0.8, 0.8, 0.9), 0xA9722F)
        s.hull([(sx * x, y, z) for sx in (-1, 1) for x, y, z in ((w / 2 + 1.4, 15, d / 2 + 1.4), (w / 2 + 1.4, 15, -d / 2), (w / 2 - 3, 21, -d / 2), (w / 2 - 3, 21, -d / 2 + 3))], COPPER)
        for k in range(12):  # seams of the copper roof
            u = (k - 5.5) / 5.5
            s.beam((u * (w / 2 + 1.0), 15.15, d / 2 + 1.3), (u * (w / 2 - 3.2), 21.1, -d / 2 + 3), 0.42, COPPER_DARK)
        with s.at(0, 0.8, d / 2 - 0.8):
            s.arch(8.4, 7.6, 5, 1.6, 2.0, ASHLAR, fill=TIMBER, n=7)
            s.hull([(e, y, z) for e in (-0.7, 0.7) for y in (12.2, 14.6) for z in (0.2, 2.5)], BRASS)
            with s.at(0, 0, 0.2):
                s.door(COPPER_DARK, TIMBER, w=5, h=8, step=STONE_DARK)
                s.pane(4.6, 1.6, True, (0, 10.8, 0.2))
                s.box((0, 10.8, 0.55), (0.3, 1.7, 0.6), TIMBER)
        for e in (-1, 1):  # stained glass in lead, one tall bay each side; the panes are one part
            with s.at(e * 10.8, 7.6, d / 2 - 0.8):
                s.box((0, 0, 0.1), (10, 11, 0.8), CHAR_GREY)
                for x in range(5):
                    s.box((-4.8 + x * 2.4, 0, 0.55), (0.34 if x % 4 else 0.7, 11, 0.95), TIMBER)
                for y in range(5):
                    s.box((0, -5.2 + y * 2.6, 0.5), (10, 0.34 if y % 4 else 0.7, 0.95), TIMBER)
                s.box((0, -6.4, 1.8), (10.6, 0.6, 3.6), TIMBER_LIGHT)
                for x in (-4, 0, 4):
                    s.hull([(x + q, y, z) for q in (-0.3, 0.3) for y, z in ((-6.7, 0), (-6.7, 3.2), (-8.6, 0))], TIMBER)
                for i, c in enumerate((GLASS, GLASS_AMBER, 0x5C9196, 0xB9543A, 0x7F9A5E)):  # bottles on the ledge
                    k = 0.8 + 0.3 * (i * 7 % 3) / 2
                    s.lathe([(0.7 * k, 0), (0.92 * k, 0.4), (0.92 * k, 1.5 * k), (0.32, 2.1 * k), (0.3, 2.9 * k), (0.42, 3.0 * k), (0.42, 3.2 * k)], c, 8, (-4 + i * 2, -6.1, 2.2 + 0.3 * (i % 2)))
        s.part("CQ_SHOP_GLASS")
        for side in (90, 270):
            with s.at(0, 8, 0, side), s.at(0, 0, w / 2):
                s.window(6, 6, TIMBER, GLOW)
    for x in (18.6,):  # sign post; the blown-glass drop is a part
        s.box((x, 6.5, 22), (1.1, 17, 1.1), TIMBER).box((x, -0.2, 22), (2.2, 2, 2.2), STONE_DARK).cylinder((x, 15, 22), 0.8, 1.4, BRASS, 8, 0.1)
        s.beam((x, 14.4, 22), (13.2, 14.4, 22), 0.6, IRON).beam((x, 11.6, 22), (15.4, 14.2, 22), 0.4, IRON)
        s.ring((15.0, 13.4, 22), 0.7, 0.22, IRON, 8, "z", (0, 300))
    s.part("CQ_SHOP_SIGN", (14.2, 14.2, 22))
    s.yard.logs((-19.6, -0.3, -6), 90, 4, 4.6).crate((-20.4, -0.2, 3), 3.4, TIMBER_LIGHT, TIMBER, 10)  # fuel by the west mouth
    for k in range(3):  # crated bottles in straw
        s.yard.lathe([(0.55, 3.2), (0.6, 4.0), (0.22, 4.5), (0.24, 5.2)], (GLASS, GLASS_AMBER, 0x5C9196)[k], 7, (-21.2 + k * 0.85, 0, 2.6 + 0.5 * (k % 2)))
    with s.at(0, 0, 10):
        s.nestle(w, d, 17, 5)
    s.yard.drift(-12, -17, 9, 6, 1.5, 3).drift(11, -19, 8, 7, 1.7, 4, DUST).weeds(-13.4, -14.4, 2, 6, 8)
    return s.finish()


def shop_glass():
    s, panes = Build(), (GLASS, GLASS_AMBER, 0xC25A3C, 0x5C9196, 0xE0A64C)
    for e in (-1, 1):
        for i in range(4):
            for j in range(4):
                s.box((e * 10.8 - 3.6 + i * 2.4, 7.6 - 3.9 + j * 2.6, 6.2 + 0.55), (2.1, 2.3, 0.6), panes[(i * 3 + j * 2 + (e > 0)) % 5])
    return s


def crane():
    """The Great Crane: two fieldstone drums and a timber crane house. The jib points to -Z; arm, load, treadwheels and pennants are parts."""
    s = Quay()
    r = np.random.default_rng(8)
    for e in (-1, 1):
        with s.at(e * 13, 0, 0):
            s.lathe([(11.4, -8), (10.4, 1), (9.6, 1.4), (8.8, 30), (9.4, 31), (9.4, 34), (8.6, 34.2), (8.4, 38)],
                    (STONE_DARK, STONE_DARK, STONE, STONE_DARK, 0x71675B, STONE_DARK, STONE), 18)
            for a in (0, 180):
                for y in (9, 20):
                    with s.at(0, y, 0, a), s.at(0, 0, 9.3 - y * 0.03):
                        s.window(2.4, 4.6, TIMBER, GLOW)
            for row in range(13):  # facing stones round the drum
                y = 2.6 + row * 2.1
                for k in range(18):
                    a = (k + 0.5 * (row % 2)) * 20 + r.uniform(-3, 3)
                    if (min(abs((a + 180) % 360 - 180), abs(a % 360 - 180)) < 17 and (abs(y - 9) < 4 or abs(y - 20) < 4)) or abs((a - (270 if e > 0 else 90) + 180) % 360 - 180) < 45 or r.random() > 0.5:
                        continue
                    with s.at(0, y, 0, a):
                        s.box((0, 0, 9.6 - (y - 1.4) * 0.028 - 0.05), (r.uniform(2.0, 2.9), 1.8, 0.7), ROCKS[r.integers(5)], top=0.96)
            s.lathe([(9.7, 31.2), (9.9, 31.6), (9.9, 32.6), (9.6, 33)], BRASS, 18)
            for k in range(12):  # corbels
                with s.at(0, 30, 0, k * 30):
                    s.hull([(x, y, z) for x in (-0.6, 0.6) for y, z in ((-1.4, 8.6), (0.9, 8.6), (0.9, 9.9), (0.2, 9.9))], ASHLAR)
            for k, (r0, y0, r1, y1) in enumerate(((10.8, 37.6, 7.4, 42.8), (7.8, 42.2, 4.2, 48.4), (4.5, 47.8, 0.5, 56.4))):
                s.lathe([(r0, y0), (r0, y0 + 0.6), (r1, y1)], (COPPER, 0x5D8073, COPPER_DARK)[k], 18)
            s.lathe([(0.7, 55.6), (0.9, 56.6), (0.3, 57.4), (0.2, 64)], (BRASS, BRASS, IRON), 8)
            s.part("CQ_PENNANT", (0, 63.6, 0), 150)
    # Gate between the drums, big enough to swing a boat through.
    s.box((0, 27, 0), (12, 10, 13), STONE)
    for a in (0, 180):
        with s.at(0, 0, 0, a), s.at(0, 0, 6.3):
            s.arch(9, 12, 6, 1.8, 1.0, ASHLAR, fill=None, n=6)
            s.box((0, 27.6, 0.3), (4.4, 4.4, 1), TIMBER)
            s.ring((0, 27.6, 1), 1.7, 0.6, BRASS, 12, "z")
            s.beam((0, 26.6, 1), (0, 29, 1), 0.45, BRASS).beam((-0.9, 26.9, 1), (0.9, 26.9, 1), 0.4, BRASS)
            for x in (-1, 1):
                s.lantern((x * 4.0, 23.0, 2.1), 0.8)
                s.beam((x * 4.0, 23.0, 0.2), (x * 4.0, 23.0, 2.4), 0.4, IRON)
    s.box((0, -2.2, 0), (14, 5, 16), STONE_DARK)
    s.part("CQ_CRANE_HOUSE")
    s.yard.coil((5.4, -0.3, 11.4)).crate((-6.4, -0.4, 11.6), 3.6, TIMBER_LIGHT, TIMBER, 20)
    s.yard.drift(-22, 4, 10, 7, 1.7, 5).drift(20, -7, 9, 8, 1.6, 6, DUST).drift(21, 6, 7, 6, 1.3, 7).weeds(-21, 7, 2, 7, 2).weeds(23, 1, 1.8, 6, 3).rock((-24, 0, -3), (4, 3, 3.4), BASALT[1], 5, 16).rock((23.6, 0, -4), (3, 2.4, 3), BASALT[0], 6, 16)
    return s.finish()


def crane_house():
    """The Great Crane's timber house, stepping out toward the sea. Its origin is the crane's own."""
    s = Quay()
    for y, h, z0, z1, w in ((32, 13, 9, -13, 15), (45, 12, 8, -19, 13.5), (57, 11, 6, -26, 12)):
        z, d = (z0 + z1) / 2, z0 - z1
        s.box((0, y + h / 2, z), (w, h, d), 0x6E4E36)
        s.box((0, y, z), (w + 1.4, 1.3, d + 1.4), TIMBER)
        for e in (-1, 1):
            with s.at(0, 0, z, 90 * e):
                n = int(d // 5)
                m = n * 3
                for k in range(m):  # weatherboards
                    s.box(((k + 0.5) / m * (d - 0.4) - (d - 0.4) / 2, y + h / 2, w / 2 + 0.02), ((d - 0.4) / m - 0.1, h - 0.9, 0.36), (TIMBER_LIGHT, 0x765338, 0x885F40)[(k * 5 + int(y)) % 3])
                for k in range(n + 1):
                    s.box(((k / n - 0.5) * (d - 1), y + h / 2, w / 2 + 0.2), (0.9, h, 0.7), TIMBER)
                s.beam((-d / 2 + 1, y + 1, w / 2 + 0.24), (d / 2 - 1, y + h - 1, w / 2 + 0.24), 0.8, TIMBER)
        for zz, a in ((z0, 0), (z1, 180)):
            with s.at(0, y + h / 2, zz, a):
                for k in range(8):
                    x = (k + 0.5) / 8 * (w - 0.4) - (w - 0.4) / 2
                    s.box((x, 0, 0.02), ((w - 0.4) / 8 - 0.1, h - 0.9, 0.36), (TIMBER_LIGHT, 0x885F40, 0x765338)[(k + int(y)) % 3])
                s.window(4.6 if a == 0 else 4, 5 if a == 0 else 4.6, TIMBER, GLOW)
        for e in (-1, 1):
            s.beam((e * (w / 2 - 1), y - 7, z1 + 9), (e * (w / 2 - 1), y, z1 + 1), 1.2, TIMBER)
    with s.at(0, 68, -10, 90):
        s.roof(32, 12, 11, (COPPER, COPPER_DARK), TIMBER_LIGHT, TIMBER, over=1.8, ends=2.4, courses=4)
    for e in (-1, 1):  # axles of the treadwheels, and the shoe the arm turns on
        s.beam((e * 6.6, 51, -5), (e * 12, 51, -5), 1.4, IRON, 8)
        s.part("CQ_CRANE_TREADWHEEL", (e * 9.4, 51, -5), 90)
        s.box((e * 4, 59.6, -25.6), (2.6, 2.8, 2.6), IRON)
    s.beam((-5.6, 60, -27), (5.6, 60, -27), 1.2, IRON, 8)
    s.part("CQ_CRANE_ARM", (0, 60, -27)).part("CQ_CRANE_LOAD", (0, 86, -58))
    return s.finish()


def treadwheel():
    """Walked by two men, seven studs in radius; turns about its own Z."""
    s = Build()
    for e in (-1, 1):
        s.ring((0, 0, e * 1.35), 6.9, 1.1, TIMBER, 18, "z", wide=0.4)
        for k in range(4):
            a = math.pi * k / 4 + 0.2
            s.beam((6.6 * math.cos(a), 6.6 * math.sin(a), e * 1.35), (-6.6 * math.cos(a), -6.6 * math.sin(a), e * 1.35), 0.6, TIMBER_LIGHT)
    for k in range(18):
        a = 20 * k + 10
        t = math.radians(a)
        s.box((6.55 * math.cos(t), 6.55 * math.sin(t), 0), (0.35, 1.9, 2.6), (TIMBER_LIGHT, 0x885F40)[k % 2], roll=a)
    return s.cylinder((0, 0, -1.9), 1.25, 3.8, BRASS, 10, pitch=90)


def crane_arm():
    """The jib, hinged at its origin; it reaches to (0, 26, -31), where the load hangs."""
    s, tip = Build(), np.array((0, 26, -31.0))
    foot = [np.array((e * 4, 0, 0.0)) for e in (-1, 1)]
    ends = [tip + (e * 1.2, 0.4, -0.6) for e in (-1, 1)]
    for a, b in zip(foot, ends):
        s.beam(a, b, 1.7, TIMBER)
        for t in (0.08, 0.36, 0.64, 0.92):  # iron bands
            p, q = a + (b - a) * (t - 0.012), a + (b - a) * (t + 0.012)
            s.beam(p, q, 2.0, IRON)
        s.beam(a + (0, 18.6, 10), b + (0, 0.6, 0), 0.55, IRON, 6)  # stays, back to the ridge
    for k in range(9):
        t = (k + 0.6) / 9.5
        p, q = foot[0] + (ends[0] - foot[0]) * t, foot[1] + (ends[1] - foot[1]) * t
        s.beam(p, q, 0.8, TIMBER_LIGHT)
        if k < 8:
            v = foot[(k + 1) % 2] + (ends[(k + 1) % 2] - foot[(k + 1) % 2]) * (t + 1 / 9.5)
            s.beam((p, q)[k % 2], v, 0.5, 0x6E4E36)
    s.ring(tip, 1.9, 0.7, BRASS, 14, "x", wide=0.9)
    for k in range(3):
        a = math.pi * k / 3
        s.beam(tip + (0, 1.7 * math.cos(a), 1.7 * math.sin(a)), tip - (0, 1.7 * math.cos(a), 1.7 * math.sin(a)), 0.4, 0xA9722F)
    return s.beam(tip - (1.9, 0, 0), tip + (1.9, 0, 0), 0.7, IRON, 8)


def crane_load():
    """Rope, block, hook and the boat being lifted, hung from the wheel at the arm's end (the origin)."""
    s = Quay()
    for x in (-0.35, 0.35):
        s.beam((x, 0, -1.9), (x * 1.6, -36, -1.9), 0.32, ROPE, 6)
    with s.at(0, 0, -1.9):
        s.box((0, -37.6, 0), (0.9, 3.4, 2.4), TIMBER)
        for e in (-1, 1):
            s.box((e * 0.62, -37.6, 0), (0.24, 3.8, 1.2), IRON)
            s.cylinder((0, -37.4, 0), 0.9, 0.7, BRASS, 10, pitch=0, roll=-90 * e)
        s.ring((0, -40.3, 0), 0.95, 0.42, IRON, 10, "x", (-150, 150))
        for e in (-1, 1):
            for f in (-1, 1):
                s.beam((0, -41.0, 0), (e * 8, -50.4, f * 4.1), 0.34, ROPE, 5)
                s.hull([(e * 8 + u, y, f * z) for u in (-0.5, 0.5) for y, z in ((-50.2, 4.3), (-50.2, 4.55), (-54, 3.6), (-56.4, 0.4), (-56.7, 0.4), (-54.4, 4.0))], ROPE)
        s.boat(28, 8.6, 5, (COPPER, PLASTER, 0x9C4A34), TIMBER_LIGHT, at=(0, -56.4, 0))
        s.dress(28, 8.6, 5, at=(0, -56.4, 0))
        s.beam((-6, -51.0, 1.2), (7, -51.0, 0.6), 0.35, TIMBER_LIGHT, 6).beam((-6, -51.0, -1.0), (7, -51.0, -0.8), 0.35, TIMBER_LIGHT, 6)
    return s.finish()


def hoist(goods):
    """What hangs from a house hoist: rope, hook and goods. The origin is the wheel it hangs from."""
    s = Quay()
    s.beam((0, 0.5, 0), (0, -5.6, 0), 0.26, ROPE, 6)
    s.ring((0, -6.1, 0), 0.42, 0.2, IRON, 8, "x")
    if goods == "crate":
        s.crate((0, -11.4, 0), 3.4, TIMBER_LIGHT, TIMBER)
        for e in (-1, 1):
            for f in (-1, 1):
                s.beam((0, -6.4, 0), (e * 1.75, -8.0, f * 1.75), 0.2, ROPE)
            s.box((e * 1.76, -9.7, 0), (0.16, 3.4, 0.4), ROPE).box((0, -9.7, e * 1.76), (0.4, 3.4, 0.16), ROPE)
    else:
        s.beam((0, -6.4, 0), (0, -9.2, 0), 0.24, ROPE, 6)
        for k, c in enumerate((ROPE, PLASTER_DARK, 0xA88C5E)):
            y = -10.1 - k * 1.8
            s.hull([(x * a, y + b, z * c2) for x in (-1.9, 1.9) for z in (-1.4, 1.4) for a, b, c2 in ((0.9, -0.85, 0.9), (1, -0.4, 1), (1, 0.4, 1), (0.9, 0.85, 0.9))], c)
            s.box((0, y, 0), (0.4, 1.84, 3.0), TIMBER_LIGHT)
        s.box((0, -11.9, 0), (4.0, 5.6, 0.35), TIMBER_LIGHT)
    return s.finish()


def quay_wall():
    """Twenty studs of cliff-edge parapet with a bollard. Walked side is +Z."""
    s = Quay()
    s.box((0, -8, 0), (20.4, 20, 4.4), STONE_DARK)
    s.box((0, 3, -0.6), (20, 3, 2.4), STONE)
    r = np.random.default_rng(5)
    for a in (0, 180):
        with s.at(0, 1.9, -0.6, a), s.at(0, 0, 1.2):
            s.face(19.6, 2.6, 6 + a, 0.85)
    with s.at(0, -7.4, 0, 180), s.at(0, 0, 2.2):  # the seaward side goes down the cliff in rough courses
        s.face(20.2, 9.0, 30, 0.88)
    for k in range(6):
        s.box((-8.35 + k * 3.34, 4.9 + r.uniform(-0.06, 0.1), -0.6 + r.uniform(-0.1, 0.1)), (3.2, 1.2, 3.2), (ASHLAR, 0x928878, STONE)[k % 3], top=0.95)
    s.lathe([(1.25, 1.7), (1.1, 2.2), (0.85, 2.5), (0.85, 4.1), (1.55, 4.5), (1.5, 5.1), (0.9, 5.5)], SLATE_DARK, 12, (6, 0, 1.3))
    s.ring((6, 3.0, 1.3), 1.1, 0.38, ROPE, 10).ring((6, 3.4, 1.3), 1.1, 0.38, ROPE, 10)
    s.beam((6.9, 3.1, 1.9), (8.6, 4.4, -0.2), 0.36, ROPE, 6).beam((8.6, 4.4, -0.2), (8.6, 5.7, -0.8), 0.36, ROPE, 6).beam((8.6, 5.66, -0.8), (8.8, 5.6, -2.6), 0.36, ROPE, 6).beam((8.8, 5.7, -2.4), (8.9, 0.4, -2.7), 0.36, ROPE, 6)
    s.box((-5, 3.9, 0.7), (0.9, 0.9, 0.4), IRON).ring((-5, 3.1, 1.0), 0.85, 0.28, IRON, 12, "z")
    s.coil((1.4, 1.9, 1.4), 0.95)
    return s.finish()


def lamp():
    s = Quay()
    s.lathe([(2.2, -3), (2.0, 0.4), (1.5, 0.6), (1.35, 1.6), (0.9, 1.9)], (STONE_DARK, STONE, ASHLAR, STONE), 8)
    s.lathe([(0.62, 1.6), (0.5, 12.6), (0.75, 12.8), (0.1, 13.8)], (TIMBER, IRON, IRON), 8)
    for y in (2.2, 8.4):
        s.lathe([(0.68, y), (0.66, y + 0.45)], IRON, 8)
    s.beam((0, 12, 0), (0, 12.1, 3.8), 0.42, IRON)
    for (z0, y0), (z1, y1) in zip(((0.3, 9.2), (1.1, 10.8), (2.0, 11.6)), ((1.1, 10.8), (2.0, 11.6), (3.4, 12.0))):
        s.beam((0, y0, z0), (0, y1, z1), 0.32, IRON)
    s.lantern((0, 12, 3.4))
    s.ring((0, 6.4, 0.9), 0.4, 0.16, IRON, 8, "x")
    return s.finish()


def lamp_glow():
    """The lit glass inside a lantern() cage, standing on its floor."""
    s = Build()
    return s.lathe([(0.5, 0.02), (0.8, 0.4), (0.84, 1.5), (0.6, 2.1)], (0xF6A93E, GLOW, 0xF6A93E), 8)


def stall():
    """Market stand; the striped awning is a part."""
    s = Quay()
    for k in range(6):
        s.box((-4.7 + k * 1.88, 1.6, 2.1), (1.76, 3.3, 0.4), (TIMBER_LIGHT, 0x885F40, 0x765338)[k % 3])
        s.box((-4.7 + k * 1.88, 1.6, -2.1), (1.76, 3.3, 0.4), (0x765338, TIMBER_LIGHT)[k % 2])
    for e in (-1, 1):
        s.box((e * 5.45, 1.6, 0), (0.4, 3.3, 4.4), 0x765338)
    for k in range(4):
        s.box((0, 3.6, -1.95 + k * 1.5), (12, 0.5, 1.42), TIMBER_LIGHT if k % 2 else 0x885F40)
    s.box((0, 0.5, 2.35), (11.2, 0.5, 0.3), TIMBER)
    for x in (-5.6, 5.6):
        for z, h in ((-3, 11), (3.4, 9)):
            s.box((x, h / 2 - 0.5, z), (0.62, h + 1, 0.62), TIMBER)
        s.beam((x, 10.6, -3), (x, 8.6, 3.6), 0.45, TIMBER).beam((x, 7.0, 3.4), (x, 9.0, 1.8), 0.4, TIMBER)
    for y, z in ((10.7, -3), (8.7, 3.5)):
        s.beam((-6.2, y, z), (6.2, y, z), 0.45, TIMBER)
    s.part("CQ_STALL_AWNING", (0, 11, -3.3))
    shapes = ([(0.6, 0), (0.78, 0.3), (0.75, 1.1), (0.25, 1.6), (0.26, 2.3), (0.36, 2.4)], [(0.35, 0), (0.85, 0.7), (0.8, 1.2), (0.3, 1.7), (0.45, 2.1)], [(0.45, 0), (0.12, 0.3), (0.12, 0.8), (0.6, 1.3), (0.7, 2.0), (0.5, 2.0), (0.45, 1.5)])
    for k, c in enumerate((GLASS, GLASS_AMBER, 0x5C9196, 0xB9543A, GLASS, 0x7F9A5E, GLASS_AMBER)):
        s.lathe(shapes[k % 3], c, 8, (-4.8 + k * 1.45, 3.85, 0.2 + k % 2 * 1.4))
    s.box((3.6, 7.8, -2.8), (3, 1.6, 0.2), PLASTER_DARK)  # price board
    s.crate((8.4, 0, 0.5), 3, TIMBER_LIGHT, TIMBER, 14).sack((8.2, 0, -2.6), 2.4, PLASTER_DARK, 30).coil((-7.6, 0, 1), 1.0)
    s.lantern((-4.4, 9.2, -0.6), 0.55)
    s.beam((-4.4, 9.2, -0.6), (-5.6, 9.8, -0.6), 0.2, IRON)
    return s.finish()


def stall_awning():
    """Striped sailcloth, sagging, with a scalloped edge. The origin is its back rail."""
    s = Build()
    line = ((0, 0), (-0.85, 2.2), (-1.35, 4.4), (-1.95, 6.4), (-2.35, 8.1))
    for k in range(8):
        c, u = (0xAC4030, PLASTER)[k % 2], -6.6 + 1.65 * k
        for (y0, z0), (y1, z1) in zip(line, line[1:]):
            s.hull([(u + 1.65 * e, y + t, z) for e in (0, 1) for y, z in ((y0, z0), (y1, z1)) for t in (0, 0.22)], c)
        s.hull([(u + 1.65 * e, -2.35 + y, 8.1 + z) for e, y in ((0, 0.2), (1, 0.2), (0.95, -0.7), (0.72, -1.15), (0.28, -1.15), (0.05, -0.7)) for z in (-0.12, 0.12)], c)
    return s


def cargo():
    s = Quay()
    s.crate((0, -0.3, 0), 5, TIMBER_LIGHT, TIMBER, 8)
    s.crate((5.4, -0.3, 1), 4, 0x8A6A48, TIMBER, -14)
    s.crate((0.6, 4.7, 0.2), 3.4, 0x8A6A48, TIMBER, 34)
    s.barrel((-4.6, -0.3, 1.6), 1.8, 4.6, TIMBER_LIGHT, IRON)
    s.barrel((-3.6, -0.3, -2.6), 1.8, 4.6, 0x8A6A48, IRON)
    s.sack((5.0, 3.6, 1.6), 2.0, ROPE, 20).sack((6.4, 3.6, 0.2), 1.8, PLASTER_DARK, 80)
    s.sack((3.4, -0.2, 4.0), 2.3, 0xA88C5E, 10).coil((-1.6, -0.2, 4.0), 1.25)
    return s.finish()


def cradle():
    """Fishing boat up on blocks, with a ladder and its net over the rail. The furled sail is a part."""
    s = Quay()
    s.boat(34, 11, 7, (0x9C4A34, PLASTER, SLATE), TIMBER_LIGHT, at=(0, 3.4, 0))
    s.dress(34, 11, 7, at=(0, 3.4, 0))
    for x in (-10, 0, 8):
        for k in range(3):
            s.box((x, -0.4 + k * 1.35, 0), (2.2 if k % 2 else 1.6, 1.3, 5.2 - k * 0.9), TIMBER if k % 2 else 0x5A4334)
        for e in (-1, 1):
            s.beam((x, -0.6, e * 7), (x, 6.8, e * 4.9), 0.85, TIMBER)
            s.box((x, 6.9, e * 4.95), (1.6, 1.0, 0.5), 0x5A4334)
            s.box((x, -0.2, e * 7), (2, 1.4, 2), STONE_DARK)
    s.lathe([(0.55, 6), (0.5, 18), (0.32, 27)], TIMBER, 8, (3, 0, 0))
    s.lathe([(0.55, 26.6), (0.7, 27.2), (0.1, 28.2)], BRASS, 8, (3, 0, 0))
    s.beam((3.6, 23.4, 0), (-10.4, 21.6, 0), 0.5, TIMBER, 6)
    s.part("CQ_BOAT_SAIL", (3, 23.2, 0))
    for a, b in (((3, 26.4, 0), (16.2, 13.6, 0)), ((3, 26.4, 0), (-15.6, 11.2, 0)), ((3, 25, 0), (1, 10.4, 5.2)), ((3, 25, 0), (1, 10.4, -5.2))):
        s.beam(a, b, 0.18, ROPE)
    for k in range(6):  # net hung out over the side, with cork floats
        x = 5.0 + k * 1.3
        s.beam((x, 10.6, 5.2 - k * 0.08), (x + 0.3, 4.6 + 0.7 * (k % 2), 5.6 - k * 0.1), 0.16, 0x6D5B44)
        s.beam((4.8 + k * 0.2, 10.0 - k * 0.95, 5.3), (11.6, 9.8 - k * 0.95, 5.0), 0.16, 0x6D5B44)
        s.rock((x + 0.2, 4.5 + 0.7 * (k % 2), 5.6 - k * 0.1), (0.8, 0.7, 0.8), 0xB9543A, k, 10)
    s.ladder((-6, -0.3, 8.6), (-6, 10.8, 5.3), 1.9, 8)
    s.bucket((-3.2, -0.2, 7.6), IRON, CHAR).box((-1.2, 0.2, 7.8), (1.8, 0.8, 1.2), TIMBER_LIGHT, 20)
    return s.finish()


def boat_sail():
    """Brown sail furled along its yard, hung from the mast (the origin)."""
    s, r = Build(), np.random.default_rng(6)
    n = 9
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        p = [np.array((-0.6 - 12.6 * t, -0.55 - 1.65 * t, 0)) for t in (t0, t1)]
        fat = [1.0 * (0.55 + math.sin(math.pi * min(1, t * 0.9 + 0.1)) * 0.6) for t in (t0, t1)]
        s.hull([q + (0, math.sin(a) * f - f * 0.5, math.cos(a) * f * 0.8) for q, f in zip(p, fat) for a in np.arange(7) * 2 * math.pi / 7 + r.uniform(0, 0.4)], (0x9A6B45, 0x8C5F3D, 0xA37550)[k % 3])
        if k:
            s.ring(p[0] + (0, -fat[0] * 0.5, 0), fat[0] * 0.95, 0.2, ROPE, 8, "x")
    return s


def pump():
    """Town water: a basin under a copper hood, with a cast hand pump. Handle, spout water, pool and bucket are parts."""
    s = Quay()
    s.lathe([(6.8, -3), (6.6, 0.6), (5.3, 0.8), (5.2, 3.3), (5.7, 3.5), (5.7, 4.2), (4.4, 4.2), (4.4, 2.0)],
            (STONE_DARK, STONE_DARK, STONE, ASHLAR, ASHLAR, ASHLAR, STONE), 16)
    r = np.random.default_rng(3)
    for row in range(2):
        for k in range(12):
            if r.random() < 0.8:
                with s.at(0, 1.45 + row * 1.15, 0, (k + 0.5 * row) * 30):
                    s.box((0, 0, 5.2), (r.uniform(1.8, 2.5), 1.05, 0.6), ROCKS[r.integers(5)], top=0.96)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        c, q = math.cos(t), math.sin(t)
        s.beam((5.0 * c, 4, 5.0 * q), (4.5 * c, 12.4, 4.5 * q), 0.85, TIMBER)
        s.box((5.0 * c, 4.5, 5.0 * q), (1.5, 0.8, 1.5), STONE_DARK, yaw=45)
        u = math.radians(135 + 90 * k)
        for a, b in (((c, q), (math.cos(u), math.sin(u))), ((math.cos(u), math.sin(u)), (c, q))):
            s.beam((4.7 * a[0], 9.8, 4.7 * a[1]), (4.55 * (a[0] * 0.68 + b[0] * 0.32), 12.2, 4.55 * (a[1] * 0.68 + b[1] * 0.32)), 0.5, TIMBER)
    for k, (r0, y0, r1, y1) in enumerate(((7.0, 12, 4.6, 14.6), (4.9, 14.2, 2.4, 17.4), (2.7, 17, 0.4, 21))):
        s.lathe([(r0, y0), (r0, y0 + 0.4), (r1, y1)], (COPPER, 0x5D8073, COPPER_DARK)[k], 12)
    s.lathe([(0.3, 20.4), (0.6, 21.2), (0.1, 22.6)], BRASS, 8)
    s.beam((-4.6, 11.4, 0), (4.6, 11.4, 0), 0.8, TIMBER).ring((-1.6, 10.8, 0), 0.6, 0.3, IRON, 8, "z")
    s.part("CQ_PUMP_BUCKET", (-1.6, 10.3, 0)).part("CQ_PUMP_POOL", (0, 3.35, 0))
    # The pump stands on the rim and pours into the basin.
    with s.at(3.9, 3.9, 0):
        s.box((0.8, 0.2, 0), (2.6, 0.7, 2.4), IRON)
        s.lathe([(0.8, 0.4), (0.55, 0.8), (0.5, 3.4), (0.75, 3.6), (0.75, 4.1), (0.35, 4.6)], (IRON, COPPER_DARK, IRON, IRON, COPPER_DARK), 10, (0.8, 0, 0))
        s.beam((0.6, 2.7, 0), (-0.9, 2.5, 0), 0.6, COPPER_DARK, 8).beam((-0.75, 2.6, 0), (-0.95, 1.9, 0), 0.62, IRON, 8)
        s.beam((0.8, 4.3, 0), (1.5, 5.2, 0), 0.35, IRON)
        s.part("CQ_PUMP_HANDLE", (1.5, 5.1, 0)).part("CQ_PUMP_WATER", (-0.95, 1.95, 0))
    s.bucket((6.6, 0, 3.4), TIMBER_LIGHT, WATER).bucket((7.6, 0, -1.2), 0x9C4A34, WATER)
    return s.finish()


def washing():
    """Two posts and a line; the washing on it is a part."""
    s = Quay()
    for e in (-1, 1):
        s.beam((e * 7, -1.5, 0), (e * 7.4, 8.6, 0), 0.5, TIMBER, 6).beam((e * 7.3, 8.2, -1.0), (e * 7.3, 8.2, 1.0), 0.35, TIMBER)
        s.rock((e * 7, 0, 0), (2.2, 1.2, 2.0), STONE_DARK, 4 + e, 14)
    for (x0, y0), (x1, y1) in zip(((-7.3, 8.2), (-3.4, 7.55), (0, 7.4), (3.4, 7.55)), ((-3.4, 7.55), (0, 7.4), (3.4, 7.55), (7.3, 8.2))):
        s.beam((x0, y0, 0), (x1, y1, 0), 0.12, ROPE)
    s.part("CQ_WASHING", (0, 7.5, 0))
    s.lathe([(1.0, 0), (1.4, 1.5), (1.2, 1.5), (1.1, 1.1)], TIMBER_LIGHT, 10, (3, -0.1, 2.4))
    return s.finish()


def cloths():
    s = Build()
    for x, w, h, c in ((-5.2, 2.6, 3.6, 0xA9A08C), (-2.1, 2.2, 2.8, 0x8C4A3A), (1.0, 3.0, 4.2, 0xB5A88C), (4.6, 2.4, 3.0, 0x5E7C80)):
        y = 0.018 * x * x
        for k in range(4):  # folds
            u = -w / 2 + w * k / 4
            z = 0.16 * (-1) ** k
            s.hull([(x + u + w / 4 * e, y + t, (z if e else -z) * (0.4 if t == 0 else 1) + f) for e in (0, 1) for t in (0, -h + 0.18 * (k % 2)) for f in (-0.07, 0.07)], c)
        for e in (-1, 1):
            s.box((x + e * w * 0.4, y + 0.05, 0), (0.18, 0.6, 0.36), TIMBER_LIGHT)
    return s


def small_parts(t):
    """Every mesh that is fitted to a building or a piece of street furniture."""
    part = t.kit.mesh
    part("CQ_DOOR", door_leaf(5, 8, TIMBER_LIGHT, TIMBER))
    part("CQ_DOOR_GREEN", door_leaf(5, 8, COPPER_DARK, 0x43594F))
    part("CQ_WAGON_DOOR", door_leaf(5.35, 8.4, TIMBER_LIGHT, TIMBER, wagon=True))
    pot = Build().lathe([(0.78, -0.4), (0.7, 0.3), (0.52, 0.5), (0.58, 2.2), (0.78, 2.4), (0.78, 2.7), (0.5, 2.7), (0.45, 2.2)], (0x8C4A36, 0x9C5840, 0x8C4A36, 0x9C5840, 0x7E4030, CHAR_GREY, CHAR), 10)
    part("CQ_CHIMNEY_POT", pot, solid=False, effect="Smoke", emit=(0, 2.8, 0))
    part("CQ_LAMP_GLOW", lamp_glow(), solid=False, anim="Flicker", effect="Lamp")
    part("CQ_FORGE_COALS_GLOW", coals(5.6, 4.2, 18, 3), solid=False, anim="Pulse", effect="Embers", emit=(0, 0.6, 0))
    part("CQ_FORGE_FIRE_GLOW", flames(7, 1.7, 3.6, 4, long=1.25), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.6, 0))
    part("CQ_KILN_FIRE_GLOW", flames(6, 1.0, 4.0, 6, long=1.6), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.6, 0.4))
    crown = Build().lathe([(5.4, 0.4), (5.7, 1.0), (4.0, 2.4), (3.6, 4.4), (4.2, 4.8), (4.2, 5.4), (3.3, 5.4), (3.0, 3.6)], (IRON, COPPER_DARK, COPPER_DARK, IRON, IRON, IRON, CHAR), 16)
    part("CQ_KILN_CROWN", crown, solid=False, effect="Smoke", emit=(0, 5.6, 0))
    part("CQ_EMBERS_GLOW", coals(3.4, 2.6, 9, 5), solid=False, anim="Pulse", effect="Embers", emit=(0, 0.6, 0))
    part("CQ_LAST_FIRE_GLOW", flames(5, 0.9, 2.2, 9), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.3, 0))
    heap = Build()
    for k in range(7):
        heap.rock((math.cos(k * 2.4) * 1.3, 0.3 + 0.2 * (k % 2), math.sin(k * 2.4) * 1.1), (1.7, 1.0, 1.4), (CHAR, CHAR_GREY, 0x5A514A)[k % 3], k, 12)
    heap.beam((-1.8, 0.4, -0.8), (1.6, 1.5, 0.6), 0.55, CHAR, 6)
    part("CQ_SMOULDER", heap, solid=False, effect="Smoke", emit=(0, 1.2, 0))
    part("CQ_CART_WHEEL", wheel(), solid=False, anim="Roll")
    handle = Build().beam((0, 0, -4.4), (0, 0, 4.4), 0.45, TIMBER, 6).ring((0, 0, 0), 0.5, 0.26, IRON, 8, "x")
    for e in (-1, 1):
        handle.beam((0, 0, e * 4), (0, -1.5, e * 4.3), 0.26, IRON).beam((-1.4, -1.5, e * 4.3), (1.4, -1.5, e * 4.3), 0.36, TIMBER_LIGHT, 6)
    part("CQ_CART_HANDLE", handle, solid=False, anim="Sway")
    part("CQ_CART_WATER", Build().lathe([(2.24, -0.4), (2.24, 0)], WATER, 14), solid=False, effect="Water", emit=(0, 0, 0))
    part("CQ_QUENCH_WATER", Build().lathe([(1.26, -0.5), (1.26, 0)], WATER, 12), solid=False, effect="Steam", emit=(0, 0.1, 0))
    stone = Build().lathe([(1.7, -0.35), (1.85, -0.2), (1.85, 0.2), (1.7, 0.35)], 0x8A8478, 18)
    turned = Build()
    turned.poly([(x, z, -y) for x, y, z in stone.verts], stone.faces, stone.colors)
    turned.beam((0, 0, -1.3), (0, 0, 1.3), 0.3, IRON, 6).beam((0, 0, 1.2), (0.9, 0, 1.2), 0.24, IRON).beam((0.8, 0, 1.1), (0.8, 0, 1.9), 0.3, TIMBER_LIGHT, 6)
    part("CQ_GRINDSTONE", turned, solid=False, anim="Roll")
    air = Build()  # nozzle at the origin, body to -Z
    for k in range(4):
        z, w, h = -1.6 - k * 0.95, 1.3 + 0.35 * k, 0.9 + 0.42 * k
        air.hull([(x * a, y * a, q) for x in (-w, w) for y in (-h * 0.5, h * 0.5) for a, q in ((0.86, z), (1, z - 0.42), (0.86, z - 0.88))], 0x6B4632)
    for e in (-1, 1):
        air.hull([(x, e * (0.35 + 0.33 * (-z - 1.2) * 0.62) + q, z) for x, z in ((-0.7, -1.2), (0.7, -1.2), (-2.6, -5.2), (2.6, -5.2), (-1.4, -6.0), (1.4, -6.0)) for q in (0, e * 0.32)], TIMBER_LIGHT)
    air.beam((0, 0, 0.9), (0, 0, -1.4), 0.55, IRON, 8).beam((0, 1.6, -5.8), (0, 2.3, -8.2), 0.4, TIMBER, 6)
    part("CQ_BELLOWS", air, solid=False, anim="Sway")
    sign = Build().ring((-0.7, -0.45, 0), 0.22, 0.12, IRON, 6, "x").ring((0.7, -0.45, 0), 0.22, 0.12, IRON, 6, "x")
    sign.box((0, -2.2, 0), (3.6, 3.0, 0.3), TIMBER_LIGHT).box((0, -0.75, 0), (3.9, 0.35, 0.5), TIMBER).box((0, -3.65, 0), (3.9, 0.35, 0.5), TIMBER)
    for f in (-1, 1):  # an anvil on both faces
        sign.hull([(x, -2.2 + y, f * z) for x, y in ((-1.3, 0.75), (1.1, 0.75), (0.9, 0.2), (-0.7, 0.2)) for z in (0.1, 0.4)], IRON)
        sign.hull([(x, -2.2 + y, f * z) for x, y in ((-0.35, 0.3), (0.45, 0.3), (0.95, -0.8), (-0.85, -0.8)) for z in (0.1, 0.36)], IRON)
    part("CQ_SMITH_SIGN", sign, solid=False, anim="Sway")
    mug = Build().beam((0, 0, 0), (0, -1.5, 0), 0.22, IRON).lathe([(1.4, -5.0), (1.5, -4.7), (1.3, -4.4), (1.45, -1.9), (1.6, -1.7), (1.6, -1.4)], BRASS, 12)
    mug.lathe([(1.5, -1.5), (1.65, -1.1), (0.9, -0.7)], 0xD8C59C, 10).ring((0, -3.2, 1.9), 1.0, 0.4, BRASS, 10, "x", (-110, 110))
    part("CQ_TAVERN_SIGN", mug, solid=False, anim="Sway")
    drop = Build().beam((0, 0.2, 0), (0, -1.0, 0), 0.2, IRON).lathe([(0.4, -0.95), (0.25, -0.7)], BRASS, 8)
    drop.lathe([(0.3, -6.2), (1.5, -5.0), (1.75, -3.8), (1.0, -2.2), (0.35, -0.9)], (0xE39A3A, GLASS_AMBER, 0x9DAA6E, GLASS), 12)
    part("CQ_SHOP_SIGN", drop, solid=False, anim="Sway", effect="Lamp", emit=(0, -4, 0))
    part("CQ_SHOP_GLASS", shop_glass(), solid=False, effect="Glow", emit=(0, 7.6, 9))
    part("CQ_HOIST_CRATE", hoist("crate"), solid=False, anim="Sway")
    part("CQ_HOIST_BALES", hoist("bales"), solid=False, anim="Sway")
    part("CQ_CRANE_TREADWHEEL", treadwheel(), solid=False, anim="Roll")
    part("CQ_CRANE_ARM", crane_arm(), solid=False)  # its origin is the hinge, for when the arm is raised and lowered
    part("CQ_CRANE_LOAD", crane_load(), solid=False, anim="Sway")
    flag = Build()
    for k in range(6):
        z, y = 0.35 * math.sin(k * 1.3), 1.5 - 0.22 * k
        flag.hull([(0.2 + (k + e) * 1.15, -1.7 - 0.12 * (k + e) + v * (1.5 - 0.22 * (k + e)), 0.35 * math.sin((k + e) * 1.3) + f) for e in (0, 1) for v in (-1, 1) for f in (-0.07, 0.07)], (0xA8452F, 0x9A3D2A)[k % 2])
    part("CQ_PENNANT", flag, solid=False, anim="Sway")
    vane = Build().beam((-2.2, 0.7, 0), (2.0, 0.7, 0), 0.26, BRASS).hull([(x, y, z) for x, y in ((1.9, 1.3), (1.9, 0.1), (3.1, 0.7)) for z in (-0.1, 0.1)], BRASS)
    vane.hull([(x, y, z) for x, y in ((-2.2, 0.7), (-3.4, 1.7), (-1.6, 1.9), (-0.8, 0.8)) for z in (-0.1, 0.1)], 0xA8452F).cylinder((0, -0.2, 0), 0.3, 1.2, BRASS, 8, 0.2)
    part("CQ_VANE", vane, solid=False, anim="Spin")
    part("CQ_STALL_AWNING", stall_awning(), solid=False, anim="Sway")
    part("CQ_BOAT_SAIL", boat_sail(), solid=False, anim="Sway")
    lever = Build().beam((-0.8, -0.1, 0), (0.8, 0.1, 0), 0.4, IRON).beam((0.7, 0.1, 0), (2.4, -0.5, 0), 0.34, IRON).beam((2.3, -0.4, 0), (3.2, -2.0, 0), 0.32, IRON).beam((3.1, -1.8, 0), (3.5, -2.9, 0), 0.5, TIMBER_LIGHT, 6)
    part("CQ_PUMP_HANDLE", lever, solid=False, anim="Sway")
    part("CQ_PUMP_WATER", Build().lathe([(0.34, -2.6), (0.2, -2.0), (0.17, -0.8), (0.22, 0)], 0x6FA0A2, 8), solid=False, effect="Fall", emit=(0, -2.5, 0))
    part("CQ_PUMP_POOL", Build().lathe([(4.5, -0.7), (4.5, 0)], WATER, 16), solid=False, effect="Water", emit=(0, 0, 0))
    pail = Quay().beam((0, 0.5, 0), (0, -2.4, 0), 0.2, ROPE, 6)
    pail.bucket((0, -4.6, 0), TIMBER_LIGHT, WATER)
    part("CQ_PUMP_BUCKET", pail, solid=False, anim="Sway")
    part("CQ_WASHING", cloths(), solid=False, anim="Sway")


def raise_on(t, name, s, seat=None):
    """Make a building from its Quay: the body, its lit windows, its yard, and every part that hangs on it."""
    t.mesh(name, s, seat=seat)
    if s.lit.faces:
        z = np.array(s.lit.verts)
        t.kit.mesh(name + "_WINDOWS_GLOW", s.lit, solid=False, effect="Lamp", emit=(0, float(np.median(z[:, 1])), float(z[:, 2].max()) + 2))
        t.kit.fit(name, name + "_WINDOWS_GLOW")
    if s._yard is not s and s._yard.faces:
        t.kit.mesh(name + "_YARD", s._yard)
        t.kit.fit(name, name + "_YARD")
    for mesh, at, yaw, scale in s.parts:
        t.kit.fit(name, mesh, at, yaw, scale)


def square():
    """Paving with a star of pale stone let into its middle."""
    s = paving(44, (0x8E8475, 0x837969, 0x978C7C), 0x5E5144, 3, stone=6.4, gaps=0.26)
    s.lathe([(7.6, 0.3), (7.5, 0.68)], 0x6A5F52, 24).lathe([(6.7, 0.5), (6.6, 0.78)], 0x978C7C, 24)
    for k in range(8):
        a, long = k * math.pi / 4, 6.2 if k % 2 == 0 else 4.0
        for e, c in ((-1, 0xA8452F), (1, 0x7E3A2E)):
            s.hull([(q * math.cos(b), y, q * math.sin(b)) for q, b in ((0, 0), (long, a), (1.9, a + e * math.pi / 8)) for y in (0.6, 0.94)], c)
    return s


# ---------------------------------------------------------------- the wider town: bolder shapes, built from swappable pieces
# Every new building is a host (its uneven foot, which gets the plot) carrying a body, a roof, a chimney and extras, each a mesh of
# its own, so one body makes several houses. Shops and stalls carry their fixtures the same way; goods stand in slots.
ACCENT, ACCENT_DARK = 0xC4452A, 0x9C3724
COPPERS, SLATES, EMBERS = (COPPER, COPPER_DARK, 0x5D8073, 0x6D8C7C), (SLATE, SLATE_DARK, 0x564A43, 0x4A3F3B), (0x8E4433, 0x7E3A2E, 0x9A4E3A, 0x84402F)
TONES = {"COPPER": COPPERS, "SLATE": SLATES, "EMBER": EMBERS}
SMALL, TALL, LONG, WIDE, HERO = (1.4, 1.4, 1.4), (1.4, 3.2, 1.4), (5, 1.2, 1.4), (3, 2, 2), (3, 4, 3)
STAND = (2, 5.5, 2)


def spike(s, at, h, r, color=IRON, lean=(0, 0), sides=5):
    """A horn or spike, bent the way it leans."""
    x, y, z = at
    knee = (x + lean[0] * 0.35, y + h * 0.5, z + lean[1] * 0.35)
    ring = [(math.cos(a) * r, math.sin(a) * r) for a in np.arange(sides) * 2 * math.pi / sides]
    s.hull([(x + a, y, z + b) for a, b in ring] + [(knee[0] + a * 0.7, knee[1], knee[2] + b * 0.7) for a, b in ring], color)
    return s.hull([(knee[0] + a * 0.7, knee[1] - 0.02, knee[2] + b * 0.7) for a, b in ring] + [(x + lean[0], y + h, z + lean[1])], color)


def swept(w, d, rise, tones, wall, trim=TIMBER, over=2.6, ends=2.2, rows=4, lift=1.8, horn=4.2, seed=1):
    """Roof that falls steeply from the ridge and kicks out at the eave, its ridge rising to a horn at either end. Ridge along X;
    y = 0 is the top of the walls, w by d."""
    s, r = Quay(), np.random.default_rng(seed)
    half, x, metal = d / 2 + over, w / 2 + ends, tones[0] == COPPER
    t = np.linspace(0, 1, rows + 1) ** 0.9
    fall = lambda q: rise * max(1 - q, 0) ** 1.45 - 0.9 * q  # noqa: E731  (tiles run a little past the eave)
    up = lambda q, u: fall(q) + lift * (u / x) ** 2 * (1 - 0.6 * q)  # noqa: E731
    bays = max(4, round(2 * x / (3.8 if metal else 3.4)))
    line = [(min(half * q, d / 2), fall(min(q, d / 2 / half)) - 0.5) for q in t]
    for (za, ya), (zb, yb) in zip(line, line[1:]):  # gable walls, following the curve
        if zb - za > 0.05:
            s.hull([(e * w / 2, y, f * z) for e in (-1, 1) for f in (-1, 1) for y, z in ((ya, za), (yb, zb))], wall)
    s.box((0, line[-1][1] / 2 - 0.3, 0), (w, line[-1][1] + 0.62, d), wall)
    for side in (-1, 1):
        for k, (a, b) in enumerate(zip(t, t[1:])):
            for e in (-1, 1):
                s.hull([(u, up(q, u) + g, side * half * q) for u in (0, e * (x - 0.15)) for q in (a, b) for g in (-0.75, 0.0)], tones[1])
                s.hull([(e * x + g, up(q, x) + v, side * half * (q + (0.02 if q == 1 else 0))) for g in (-0.45, 0.45) for q in (a, b) for v in (-1.25, 1.15)], trim)
            cut = np.linspace(-x, x, bays + 1)
            if not metal:
                cut[1:-1] += r.uniform(-0.4, 0.4, bays - 1) + (0.6 if k % 2 else -0.6)
            for u, v in zip(cut, cut[1:]):
                thick = 0.75 if metal else r.uniform(0.65, 1.1)
                s.hull([(q, up(c, q) + g, side * half * c) for q in (u + 0.06, v - 0.06) for c, h in ((a, 0.15), (min(1.02, b + (0 if metal else r.uniform(0, 0.03))), thick)) for g in (h - 0.6, h)], tones[r.choice(4, p=(0.4, 0.3, 0.2, 0.1))])
        if metal:
            for u in cut[1:-1:2]:
                for a, b in zip(t, t[1:]):
                    s.hull([(u + e, up(q, u) + g, side * half * q) for e in (-0.16, 0.16) for q in (a, b) for g in (0.3, 1.15)], tones[1])
    for k in range(6):
        u, v = -x + 2 * x * k / 6, -x + 2 * x * (k + 1) / 6
        s.hull([(q, up(0, q) + g, z) for q in (u, v) for g, z in ((-0.6, -1.0), (-0.6, 1.0), (1.3, 0))], trim if not metal else tones[1])
    for e in (-1, 1):
        spike(s, (e * (x - 0.3), up(0, x) - 0.4, 0), horn, 0.85, trim, (e * horn * 0.5, 0))
    return s


def pointed(s, w, h, lit=True, sill=True, frame=TIMBER):
    """Window with fat jambs under a pointed head."""
    s.hole(w + 2.4, h + 3)
    s.pane(w, h, lit)
    for e in (-1, 1):
        s.box((e * (w / 2 + 0.45), 0, 0.35), (0.95, h + 0.4, 1.3), frame)
    s.hull([(x, h / 2 + y, z) for x, y in ((-w / 2 - 1.3, 0), (w / 2 + 1.3, 0), (w / 2 + 1.3, 0.7), (0, 1.9), (-w / 2 - 1.3, 0.7)) for z in (-0.2, 1.35)], frame)
    s.box((0, 0, 0.45), (0.36, h, 0.5), frame).box((0, h * 0.12, 0.42), (w, 0.36, 0.5), frame)
    if sill:
        s.hull([(x, -h / 2 + y, z) for x in (-w / 2 - 1.2, w / 2 + 1.2) for y, z in ((0, -0.2), (0, 1.7), (-0.5, 1.7), (-1.2, -0.2))], frame)
    return s


def masonry(s, w, d, h, seed, tone=STONE, full=0.24, skip=()):
    """Ground storey: rough wall, big corner stones, some stones proud. Its foot is the host's."""
    s.box((0, h / 2 - 2, 0), (w, h + 4, d), tone, top=0.985)
    for x in (-1, 1):
        for z in (-1, 1):
            for k in range(int(h // 2.6)):
                e = 4.2 if k % 2 else 2.6
                s.box((x * (w / 2 - e / 2 + 0.5), 1.5 + k * 2.6, z * (d / 2 - (6.8 - e) / 2 + 0.5)), (e, 2.4, 6.8 - e), (ASHLAR, 0x8B8172, 0x7B7164)[(k + (x > 0)) % 3], top=0.94)
    for a in (0, 90, 180, 270):
        if a not in skip:
            with s.at(0, 0.8, 0, a), s.at(0, 0, (d if a % 180 == 0 else w) / 2):
                s.face((w if a % 180 == 0 else d) - 7, h - 1.4, seed + a, full)
    return s


def upper(s, w, d, h, y, color=PLASTER, posts=3, shift=0.0, struts=True, boards=False):
    """Overhanging storey in heavy crooked timber on struts."""
    with s.at(0, y, shift):
        s.box((0, h / 2, 0), (w, h, d), color)
        for a in (0, 90, 180, 270):
            run, half = (w, d / 2) if a % 180 == 0 else (d, w / 2)
            with s.at(0, 0, 0, a), s.at(0, 0, half):
                s.box((0, 0.35, 0.1), (run + 1.3, 1.5, 1.3), TIMBER).box((0, h - 0.45, 0.05), (run + 0.9, 1.1, 1.1), TIMBER)
                for k in range(posts + 1):
                    if k < posts:
                        s.box(((k / posts - 0.5) * (run - 1.0), h / 2, 0.08), (1.35 if k == 0 else 1.0, h, 1.1 if k == 0 else 0.8), TIMBER, roll=(0, 2.4, -2)[k % 3])
                if boards:
                    n = round(run / 2.4)
                    for k in range(n):
                        s.box(((k + 0.5) / n * run - run / 2, h / 2, 0.02), (run / n - 0.12, h - 1.6, 0.5), (TIMBER_LIGHT, 0x765338, 0x885F40)[(k * 5 + a // 90) % 3])
                elif a % 180 == 0:
                    for e in (-1, 1):
                        s.beam((e * (run / 2 - 0.8), 1.0, 0.1), (e * (run / 2 - run / posts + 0.4), h - 1, 0.1), 0.85, 0x4B382E)
                if struts and a == 0:
                    for e in (-1, 1):
                        s.hull([(e * (run / 2 - 1.6) + u, v, z) for u in (-0.6, 0.6) for v, z in ((0, 0.4), (0, -2.6), (-3.6, -2.0), (-3.6, -2.6))], TIMBER)
    return s


def house():
    """Townhouse with its gable to the street, each storey pushing further out."""
    s = Quay()
    masonry(s, 19, 18, 10, 31)
    upper(s, 20.4, 20, 9.4, 10, posts=3, shift=0.9)
    with s.at(-4.6, 0.3, 9):
        s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
    with s.at(4.6, 5.4, 9):
        pointed(s, 3.6, 4)
    for x, lit in ((-4.6, True), (4.6, False)):
        with s.at(x, 15, 10.9):
            pointed(s, 3.2, 4.2, lit)
    with s.at(0, 25.4, 11.0):
        pointed(s, 3.0, 4.0)
    with s.at(0, 0, 0, 180):
        with s.at(-4, 15, 9.1):
            pointed(s, 3.2, 4, True)
        with s.at(4, 5.6, 9):
            pointed(s, 3, 3.6, False)
    for a in (90, 270):
        with s.at(0, 0, 0, a), s.at(0 if a == 90 else 3, 15, 10.2):
            pointed(s, 3, 4, a == 270)
    return s


def hovel():
    """Poor man's house: planks, a roof that nearly reaches the ground, props against one wall."""
    s = Quay()
    s.box((0, 2.4, 0), (18, 12.8, 15), 0x6A4D38)
    for a in (0, 90, 180, 270):
        run, half = (18, 7.5) if a % 180 == 0 else (15, 9)
        with s.at(0, 0, 0, a), s.at(0, 0, half):
            n = round(run / 2.5)
            for k in range(n):
                x = (k + 0.5) / n * run - run / 2
                if a or abs(x + 3.6) > 3.4:
                    s.box((x, 4.2, 0.05), (run / n - 0.14, 8.6 - 0.5 * (k % 3), 0.55), (0x7A5A42, 0x68492F, 0x866246, 0x5C4433)[(k * 7 + a // 90) % 4], roll=(-1.2, 0.8, 0)[k % 3])
            s.box((-run / 2 + 0.4, 4, 0.1), (1.6, 9, 1.6), TIMBER)
    with s.at(-3.6, 0.2, 7.5):
        s.door(TIMBER_LIGHT, TIMBER, h=7.2, step=STONE_DARK)
    with s.at(4.4, 4.8, 7.7):
        pointed(s, 3.2, 3)
    with s.at(0, 0, 0, 90), s.at(0, 4.8, 9.2):
        pointed(s, 3, 3, False)
    for z in (-4, 3):
        s.beam((-13.4, -0.8, z), (-8.8, 7.4, z), 0.9, TIMBER, 5)
    s.yard.logs((6.4, -0.2, 9.4), 90, 2, 3.4).bucket((0.6, -0.2, 9.6))
    s.nestle(18, 15, 41, 5)
    return s


def netloft():
    """Fishers' loft: boat door below, a boarded loft thrust out over the lane, an outside stair up to it."""
    s = Quay()
    masonry(s, 22, 24, 11, 51, skip=(270,))
    upper(s, 22.6, 28, 9.6, 11, 0x6E4E36, posts=4, shift=1.6, boards=True)
    with s.at(-2.4, 0.2, 12):
        s.hole(13, 12, 5)
        s.box((0, 4.4, -0.1), (11.2, 8.8, 0.5), CHAR).box((0, 9.4, 0.5), (14, 1.5, 2.2), TIMBER)
        for e in (-1, 1):
            s.box((e * 6.2, 4.4, 0.4), (1.5, 9, 1.9), TIMBER)
        s.part("CQ_WAGON_DOOR", (-5.4, 0.1, 0.5)).part("CQ_WAGON_DOOR", (5.4, 0.1, 0.5), 180)
        s.yard.hull([(x, y, z) for x in (-6, 6) for y, z in ((-3, 0), (0, 0), (-0.9, 5), (-3, 5))], BASALT[1])
    for x in (-6, 6):
        with s.at(x, 16.4, 15.7):
            pointed(s, 3.4, 4, x < 0)
    s.box((0, 24, 17.6), (1.5, 1.7, 9), TIMBER).beam((0, 20.6, 15.6), (0, 23.4, 20), 0.95, TIMBER)
    s.part("CQ_HOIST_BALES", (0, 22.9, 20.6))
    for a, x in ((180, -5), (180, 5), (90, 0)):
        with s.at(0, 0, 0, a), s.at(x, 16.4, 12.5 if a == 180 else 11.4):
            pointed(s, 3.2, 3.8, x <= 0)
    # Stair on the left up to the loft door: a way onto the roofs.
    for k in range(9):
        s.box((-13.6, 0.7 + k * 1.2, 10.6 - k * 1.7), (4.4, 0.6, 1.9), TIMBER_LIGHT if k % 2 else 0x765338)
    s.box((-13.6, 11.1, -7.6), (4.8, 0.8, 6.4), TIMBER_LIGHT)
    s.beam((-15.6, -0.6, 12), (-15.6, 10.6, -4.2), 0.8, TIMBER).beam((-15.6, 3.6, 12), (-15.6, 14.6, -4.2), 0.6, TIMBER)
    for z, h in ((12, 4.4), (4, 9.4), (-4.4, 15.4), (-10.6, 15.4)):
        s.box((-15.6, h / 2 - 1.2, z), (1.0, h + 2.4, 1.0), TIMBER)
    s.beam((-15.6, 14.6, -4.2), (-15.6, 14.6, -10.6), 0.6, TIMBER)
    with s.at(0, 0, 0, 270), s.at(-7.6, 11.5, 11.4):
        s.door(COPPER_DARK, TIMBER, w=5, h=7.6)
    for k in range(5):  # net slung along the wall
        s.beam((11.6, 9.6 - 0.9 * k, -8), (11.9, 8.4 - 0.9 * k, 0), 0.2, 0x6D5B44).beam((11.9, 8.4 - 0.9 * k, 0), (11.6, 9.6 - 0.9 * k, 8), 0.2, 0x6D5B44)
        s.rock((12, 4.2 + 0.4 * (k % 2), -6 + 3 * k), (1.1, 1.0, 1.1), ACCENT, k, 10)
    s.nestle(22, 24, 52, 6)
    return s


def forge():
    """Master smith's hall: squat black stone, an open fire bay, twin stacks crowned with iron spikes."""
    s = Quay()
    with s.at(-7, 0, 0):
        masonry(s, 16, 23, 12, 61, 0x625957)
    s.box((8, 5, -7.5), (15, 14, 8), 0x625957).box((8, -1.6, 4), (15, 4.2, 15), STONE_DARK)
    with s.at(8, 0.6, -3.5):
        s.face(14, 9, 62, 0.4)
    for x in (1.6, 14.4):
        s.box((x, 5, 10.4), (2.4, 14, 2.4), TIMBER, top=0.9).box((x, 0.4, 10.4), (3.6, 2.6, 3.6), STONE_DARK, top=0.85)
        s.hull([(x + e, y, z) for e, y in ((0, 11.6), (4 if x < 8 else -4, 11.6), (0, 7.4)) for z in (9.8, 11)], TIMBER)
    s.box((8, 12.2, 10.4), (17.4, 1.8, 2.2), TIMBER)
    s.box((8, 2.6, -1.6), (9, 5.0, 5.6), 0x71675B).box((8, 5.2, -1.6), (10, 0.9, 6.4), STONE_DARK).box((8, 5.5, -1.6), (7, 0.6, 4.4), CHAR)
    s.part("CQ_FORGE_COALS_GLOW", (8, 5.8, -1.6)).part("CQ_FORGE_FIRE_GLOW", (8, 5.9, -2.2), 0, 1.25)
    s.hull([(8 + a * u, y, -2.2 + b * v) for y, u, v in ((11, 6, 4), (12, 6, 4), (17, 2.6, 2.4)) for a in (-1, 1) for b in (-1, 1)], IRON)
    for x, h in ((8, 38), (-10.6, 32)):
        z = -2.2 if x > 0 else -6
        s.chimney(x, z, 11 if x > 0 else 16, h, 5.4 if x > 0 else 4.4, 5.4 if x > 0 else 4.4, pots=1, seed=int(h), top=0.78)
        for e in (-1, 1):
            for f in (-1, 1):
                spike(s, (x + e * 2.2, h + 0.4, z + f * 2.2), 4.6, 0.6, IRON, (e * 1.2, f * 1.2), 4)
    s.lathe([(1.7, 0.4), (1.4, 1.2), (1.5, 2.9)], TIMBER, 9, (8, 0, 5.4))
    s.hull([(8 + x, y, 5.4 + z) for x, y, z in ((-3.4, 5.0, 0), (-1.4, 5.1, 0.85), (-1.4, 5.1, -0.85), (2.4, 5.1, 0.85), (2.4, 5.1, -0.85), (1.2, 2.9, 0.7), (1.2, 2.9, -0.7), (-0.9, 2.9, 0.7), (-0.9, 2.9, -0.7))], SLATE_DARK)
    s.barrel((13, 0.4, 4.4), 1.7, 3.2, TIMBER, IRON).part("CQ_QUENCH_WATER", (13, 3.35, 4.4)).part("CQ_BELLOWS", (3.4, 5.4, -1.6), 90)
    s.box((3.0, 2.2, -1.6), (1.8, 4.6, 2.4), TIMBER)
    for e, x in ((0, 1.6), (1, 14.4)):  # heavy chain down each post
        for k in range(5):
            s.ring((x, 10.6 - k * 1.5, 12.1), 0.95, 0.42, SLATE if k else BRASS, 6, "z" if k % 2 else "x")
    with s.at(-9.6, 0.3, 11.5):
        s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
    with s.at(-3.2, 6.4, 11.5):
        pointed(s, 3, 4)
    for x in (-5, 5):
        with s.at(0, 0, 0, 270), s.at(x, 6.6, 15):
            pointed(s, 3.4, 4)
    s.nestle(30, 23, 63, 6)
    return s


def glasshouse():
    """Glass works: a hall of tall pointed lights with a bottle kiln shouldering out of its side."""
    s = Quay()
    with s.at(5, 0, 0):
        masonry(s, 24, 23, 15, 71, 0x8B8172, 0.2)
        for x in (-7.4, 7.4):
            with s.at(x, 7.6, 11.5):
                pointed(s, 4.4, 8.4)
            with s.at(0, 0, 0, 180), s.at(x, 7.6, 11.5):
                pointed(s, 4.4, 8.4, x > 0)
        with s.at(0, 0.3, 11.5):
            s.door(COPPER_DARK, TIMBER, step=STONE_DARK)
            s.hull([(x, y, z) for x, y in ((-4.4, 10.2), (4.4, 10.2), (0, 14.4)) for z in (0, 1.6)], TIMBER)
        with s.at(0, 0, 0, 90), s.at(0, 8, 12):
            pointed(s, 5, 7)
        s.box((0, 15, 0), (25.4, 1.4, 24.4), TIMBER)
    prof = ((9.4, -4), (9.0, 1), (8.4, 9), (7.4, 17), (5.4, 25), (3.8, 32), (3.4, 38), (4.4, 39), (4.4, 40.6), (2.8, 40.6), (2.6, 38))
    with s.at(-10.6, 0, 0):
        s.lathe(prof, (BASALT[0], BRICK[0], BRICK[1], BRICK[0], BRICK[2], BRICK[1], IRON, IRON, IRON, CHAR), 14)
        for y, r0 in ((9, 8.4), (24, 5.7)):
            s.lathe([(r0 + 0.3, y - 1), (r0 + 0.75, y - 0.6), (r0 + 0.65, y + 0.6), (r0 + 0.1, y + 1)], BRASS, 14)
        r = np.random.default_rng(7)
        for k in range(34):
            y, a = r.uniform(2, 22), r.uniform(0, 360)
            if min(abs((a + 180) % 360 - 180), abs(a - 90)) > 34 and abs(y - 9) > 1.6:
                with s.at(0, y, 0, a):
                    s.box((0, 0, float(np.interp(y, [p[1] for p in prof[:7]], [p[0] for p in prof[:7]]))), (2.4, 1.2, 0.8), BRICK[k % 3], pitch=-8)
        with s.at(0, 0.4, 8.6):
            s.arch(5, 3.6, 3, 1.6, 1.6, STONE_DARK, fill=CHAR, n=3)
            s.part("CQ_KILN_FIRE_GLOW", (0, 0.4, 1.0)).box((0, 0, 1.6), (7, 0.9, 3), STONE_DARK)
        for k in range(6):
            with s.at(0, 40, 0, k * 60):
                spike(s, (0, 0, 3.8), 3.4, 0.5, IRON, (0, 1.4), 4)
    s.part("CQ_CHIMNEY_POT", (-10.6, 40.4, 0), 0, 1.5)
    s.yard.logs((-16.6, -0.2, 9.6), 0, 3, 4)
    s.nestle(34, 23, 72, 6)
    return s


def brewhouse():
    """Brewers' barn with a copper still as big as a cottage swelling through its flank."""
    s = Quay()
    with s.at(-4, 0, 0):
        masonry(s, 26, 26, 11, 81, full=0.2)
        upper(s, 27, 27.4, 6, 11, PLASTER_DARK, posts=4, shift=0.6)
        with s.at(-4, 0.2, 13):
            s.hole(13, 12, 5)
            s.arch(10.6, 5.4, 4.2, 1.7, 1.7, ASHLAR, fill=CHAR, n=4)
            s.part("CQ_WAGON_DOOR", (-5.2, 0.1, 0.6), 0, 0.97).part("CQ_WAGON_DOOR", (5.2, 0.1, 0.6), 180, 0.97)
        with s.at(7.6, 5.8, 13):
            pointed(s, 3.6, 4.4)
        for a, x in ((180, -7), (180, 7), (270, 0)):
            with s.at(0, 0, 0, a), s.at(x, 6, 13):
                pointed(s, 3.6, 4.4, x >= 0)
    with s.at(13, 0, 0):  # the still
        s.lathe([(8.2, -4), (7.8, 2.4), (7.0, 2.6)], (STONE_DARK, STONE_DARK), 14)
        s.lathe([(6.4, 2.4), (7.2, 4), (7.6, 9), (6.6, 13.4), (4.0, 17.4), (1.8, 20.4), (1.5, 26), (2.2, 26.6), (0.3, 30)], (0xA9722F, 0xB97C36, 0xA9722F, 0xB97C36, 0xA9722F, BRASS, IRON, BRASS), 14)
        for y, q in ((5.4, 7.45), (12.6, 6.95)):
            s.lathe([(q, y - 0.5), (q + 0.5, y - 0.3), (q + 0.4, y + 0.5), (q - 0.3, y + 0.7)], IRON, 14)
        s.beam((0, 21, 0), (-7, 24, 0), 1.7, 0xA9722F, 8).beam((-7, 24, 0), (-9, 18, 0), 1.6, 0xA9722F, 8)
        s.box((0, 2.0, 7.4), (4, 3.4, 2), STONE_DARK).part("CQ_EMBERS_GLOW", (0, 3.3, 7.6), 0, 0.8)
        s.part("CQ_STILL_VENT", (0, 29.4, 0))
    for k in range(3):
        s.yard.barrel((3.4 + k * 3.1, -0.2, 16), 1.5, 3.8, (TIMBER_LIGHT, 0x8A6A48)[k % 2], IRON)
    s.nestle(34, 26, 82, 6)
    return s


def weaver():
    """Weavers' long hall: an open gallery where dyed cloth hangs over the street, vats below."""
    s = Quay()
    masonry(s, 32, 18, 9, 91, full=0.18)
    s.box((0, 13, -2), (31, 9, 14), PLASTER)
    s.box((0, 9.3, 2.4), (34, 1.3, 23), TIMBER)
    for x in (-16, -5.4, 5.4, 16):
        s.box((x, 13.6, 13), (1.4, 9.4, 1.4), TIMBER)
        s.box((x, 4.2, 13), (1.7, 10.4, 1.7), TIMBER, top=0.9).box((x, 0, 13), (2.8, 2.2, 2.8), STONE_DARK, top=0.85)
        s.box((x, 13.6, 5.1), (1.2, 9.2, 0.8), TIMBER)
    s.box((0, 18.2, 13), (34.6, 1.4, 1.7), TIMBER).box((0, 12.4, 13), (33, 0.8, 0.9), TIMBER)
    for k, x in enumerate((-10.7, 0, 10.7)):
        s.part(("CQ_DRAPE_RED", "CQ_DRAPE_GOLD", "CQ_DRAPE_RED")[k], (x, 17.4, 14.3))
        with s.at(x, 14, 5.0):
            pointed(s, 3.4, 4.2, k != 1, False)
    with s.at(-11, 0.2, 9):
        s.door(COPPER_DARK, TIMBER, step=STONE_DARK)
    for x in (0, 10.6):
        with s.at(x, 5, 9):
            pointed(s, 3.8, 3.6)
    for x in (-10, 0, 10):
        with s.at(0, 0, 0, 180), s.at(x, 13.6 if x else 5, 9 if not x else 9.05):
            pointed(s, 3.4, 3.8, x > 0)
    for k, x in enumerate((-0.4, 5.6)):
        s.lathe([(2.5, -0.6), (2.7, 1.4), (2.4, 3.4), (2.0, 3.4), (2.0, 2.6)], TIMBER_LIGHT, 12, (x, 0, 16.6))
        s.lathe([(2.72, 1.2), (2.72, 1.7)], IRON, 12, (x, 0, 16.6)).part(("CQ_DYE_RED", "CQ_DYE_GOLD")[k], (x, 3.0, 16.6))
    s.nestle(32, 18, 92, 5)
    return s


def mansion():
    """Glass merchant's house: three storeys, each prouder than the last, and a corner turret with a needle roof."""
    s = Quay()
    masonry(s, 23, 21, 11, 101, ASHLAR, 0.16)
    upper(s, 24.6, 23, 10, 11, PLASTER, posts=4, shift=0.8)
    upper(s, 26, 25, 9, 21, PLASTER, posts=4, shift=1.4)
    with s.at(-3.6, 0.3, 10.5):
        s.door(COPPER_DARK, TIMBER, w=6, h=8.6, step=ASHLAR)
    for x, y, z, lit in ((5.6, 6, 10.5, True), (-7, 16.4, 12.3, False), (0.4, 16.4, 12.3, True), (-7.4, 25.8, 13.9, True), (0.4, 25.8, 13.9, False)):
        with s.at(x, y, z):
            pointed(s, 3.8, 5, lit)
    with s.at(10.6, 0, 10.4):  # turret, carried on a corbel
        s.lathe([(1.2, 5.6), (3.0, 8.4), (5.2, 11), (5.2, 32), (5.8, 32.6), (5.8, 33.6)], (STONE_DARK, STONE_DARK, STONE, PLASTER_DARK, TIMBER, TIMBER), 10)
        for y in (12, 21.4):
            s.lathe([(5.3, y), (5.7, y + 0.4), (5.3, y + 1.2)], TIMBER, 10)
        for a in (0, 60):
            for y in (16.6, 26.6):
                with s.at(0, y, 0, a), s.at(0, 0, 4.9):
                    pointed(s, 2.4, 4.6)
        for r0, y0, r1, y1, c in ((7.6, 32.8, 3.4, 40.4, 0), (3.6, 40, 1.5, 48.6, 1), (1.6, 48.2, 0.35, 59, 2)):
            s.lathe([(r0, y0), (r0, y0 + 0.5), (r1, y1)], COPPERS[c], 10)
        s.lathe([(0.7, 57.6), (1.0, 58.6), (0.15, 63)], BRASS, 6)
    for a, x in ((90, -3), (270, -4), (270, 5), (180, -6), (180, 6)):
        half = 12.3 if a != 180 else 10.7
        with s.at(0, 0, 0, a), s.at(x, 16.2, half):
            pointed(s, 3.4, 4.8, x < 0)
        with s.at(0, 0, 0, a), s.at(x, 25.6, 13 if a != 180 else 11.1):
            pointed(s, 3.2, 4.4, x > 0)
    s.nestle(23, 21, 102, 5)
    return s


def shophouse():
    """Shop: an open bay under the jetty for counter and fixtures, storeroom behind, rooms above. Everything inside is fitted."""
    s = Quay()
    s.box((0, 3.4, -6.5), (27, 14.8, 9), STONE).box((0, -1.8, 4.6), (27, 4.4, 14), STONE_DARK)
    for i in range(6):
        for j in range(3):
            s.box((-11.2 + i * 4.5, 0.46, -0.2 + j * 4.3), (4.3, 0.34, 4.1), ROCKS[(i * 3 + j * 2) % 5])
    for e in (-1, 1):
        s.box((e * 12.6, 5.4, 1.6), (1.8, 10.6, 9), STONE)
        s.box((e * 12.4, 5.4, 9.8), (2.7, 11.4, 2.7), TIMBER, top=0.88).box((e * 12.4, 0.2, 9.8), (4, 2.6, 4), STONE_DARK, top=0.85)
        s.hull([(e * x, y, z) for x, y in ((11.4, 6.6), (11.4, 10.8), (6.8, 10.8)) for z in (9.2, 10.6)], TIMBER)
        with s.at(0, 0.8, -2, 90 * e), s.at(0, 0, 13.5):
            s.face(15, 9, 111 + e, 0.25)
    s.box((0, 5.6, -1.9), (23, 9.8, 0.5), 0x6E4E36)
    for k in range(7):
        s.box((-9.9 + k * 3.3, 5.6, -1.6), (3.1, 9.6, 0.35), (TIMBER_LIGHT, 0x765338, 0x885F40)[k * 5 % 3])
    upper(s, 28, 23, 9.4, 10.8, PLASTER, posts=4, shift=0.6, struts=False)
    for x in (-8.4, 0, 8.4):
        with s.at(x, 16, 12.1):
            pointed(s, 3.4, 4.4, x != 0)
    for a, x in ((180, -7), (180, 7), (90, 0), (270, 0)):
        with s.at(0, 0, 0, a), s.at(x, 16, 10.9 if a == 180 else 14):
            pointed(s, 3.2, 4.2, x > 0 or a == 90)
    with s.at(0, 0, 0, 180), s.at(-6, 0.3, 11):
        s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
    s.beam((-8.6, 10.6, 5), (-8.6, 9.8, 5), 0.3, IRON).beam((8.6, 10.6, 5), (8.6, 9.8, 5), 0.3, IRON)
    s.lantern((-8.6, 9.9, 5), 0.62).lantern((8.6, 9.9, 5), 0.62)
    s.nestle(27, 22, 112, 4)
    return s


def guildhall():
    """The Glassmakers' Hall: a long nave of burning windows with a needle spire. Seen over every roof in town."""
    s = Quay()
    masonry(s, 40, 26, 17, 121, ASHLAR, 0.16)
    s.box((0, 17.2, 0), (42, 1.6, 28), TIMBER)
    for x in (-15.4, 15.4):
        for y0, y1, z in ((-4, 5, 5), (5, 11, 3.4), (11, 15.6, 1.8)):
            for e in (-1, 1):
                s.hull([(x * 0.99 + u, y, e * (13 + v)) for u in (-1.5, 1.5) for y, v in ((y0, -0.2), (y1, -0.2), (y0, z), (y1 - 1.4, z))], STONE_DARK if y0 < 0 else 0x71675B)
    for x in (-10, 10):
        for a in (0, 180):
            with s.at(0, 0, 0, a), s.at(x, 9.4, 13):
                pointed(s, 5, 10)
    for a in (90, 270):
        with s.at(0, 0, 0, a), s.at(0, 9.6, 20):
            pointed(s, 7, 10)
    with s.at(0, 0, 13):  # tower, half out of the front
        s.box((0, 16, 0), (13, 40, 9), 0x8B8172, top=0.94)
        for e in (-1, 1):
            for k in range(10):
                s.box((e * (6.1 - 0.04 * k), 1.2 + k * 3.5, 4.0), (3.0 if k % 2 else 2.2, 3.2, 2.4), ASHLAR if k % 2 else 0x7B7164)
        with s.at(0, 0.3, 4.5):
            s.arch(7, 7, 6, 1.9, 2.4, STONE_DARK, fill=CHAR, point=1.7, n=4)
            s.part("CQ_WAGON_DOOR", (-3.4, 0.1, 0.7), 0, 0.62).part("CQ_WAGON_DOOR", (3.4, 0.1, 0.7), 180, 0.62)
        for a, z in ((0, 4.3), (90, 6.2), (270, 6.2)):
            with s.at(0, 27, 0, a), s.at(0, 0, z):
                pointed(s, 4, 8)
        s.box((0, 36.4, 0), (15, 1.6, 11), STONE_DARK)
        for y0, y1, a0, b0, a1, b1, c in ((37, 47, 7.8, 6, 4.0, 3.2, 0), (46.6, 62, 4.3, 3.5, 1.7, 1.4, 1), (61.6, 84, 1.9, 1.6, 0.25, 0.2, 2)):
            s.hull([(e * u, y, f * v) for y, u, v in ((y0, a0, b0), (y0 + 0.6, a0, b0), (y1, a1, b1)) for e in (-1, 1) for f in (-1, 1)], COPPERS[c])
        for e in (-1, 1):
            for f in (-1, 1):
                spike(s, (e * 7, 37, f * 5), 9, 0.9, COPPER_DARK, (e * 1.6, f * 1.2), 4)
        s.part("CQ_GUILD_STAR_GLOW", (0, 86, 0))
        s.part("CQ_BANNER", (-9.6, 15.4, 2.8)).part("CQ_BANNER", (9.6, 15.4, 2.8))
    s.nestle(40, 26, 122, 6)
    return s


# ---------------------------------------------------------------- shops: every fixture its own mesh, goods only in slots
def counter():
    s = Quay()
    for k in range(6):
        s.box((-5.0 + k * 2.0, 1.6, 0.9), (1.86, 3.2, 0.5), (TIMBER_LIGHT, 0x765338, 0x885F40)[k % 3])
    s.box((0, 1.5, 0), (12, 2.8, 1.5), 0x5A4334).box((0, 3.35, 0.1), (13, 0.6, 3.2), TIMBER_LIGHT, top=0.97)
    for x in (-6, 6):
        s.box((x, 1.7, 0.3), (1.0, 3.6, 2.6), TIMBER, top=0.9)
    return s.box((0, 0.3, 1.1), (12.4, 0.7, 0.6), TIMBER)


def shelf():
    """Three boards, 9 wide: floors at 0.9, 4.5 and 8.1."""
    s = Quay()
    for x in (-4.7, 4.7):
        s.box((x, 5.2, 0), (0.7, 11, 2.2), TIMBER)
        spike(s, (x, 10.6, 0.4), 1.6, 0.4, IRON)
    for y in (0.6, 4.2, 7.8):
        s.box((0, y, 0), (9.2, 0.55, 2.4), TIMBER_LIGHT).box((0, y - 0.2, 1.15), (9.2, 0.5, 0.35), 0x5A4334)
    return s


def rack(outdoor=False):
    """Weapon rack: four pairs of iron horns, at 2.2, 4.4, 6.6 and 8.8 up."""
    s = Quay()
    for x in (-2, 2):
        s.box((x, 5, -0.4), (0.8, 11, 0.8), TIMBER, top=0.85).box((x, 0.2, 0), (1.3, 1.4, 2.8), TIMBER)
        spike(s, (x, 10.4, -0.4), 1.8, 0.42, IRON)
        for y in (2.0, 4.2, 6.4, 8.6):
            s.beam((x, y, -0.2), (x, y, 0.9), 0.35, IRON).beam((x, y - 0.1, 0.85), (x, y + 0.65, 1.05), 0.32, IRON)
    return s.box((0, 9.9, -0.4), (5.6, 0.8, 0.7), TIMBER).box((0, 1.2, -0.4), (4.6, 0.7, 0.6), TIMBER)


def hook_rail():
    s = Quay()
    s.box((0, 0, 0), (9.4, 0.9, 0.6), TIMBER)
    for k in range(4):
        x = -3.45 + k * 2.3
        s.beam((x, -0.1, 0.3), (x, -0.5, 1.0), 0.28, IRON).beam((x, -0.5, 0.95), (x, 0.1, 1.3), 0.26, IRON)
    return s


def pedestal():
    """Its top is 2.4 up and 3.4 wide: room for the biggest things."""
    s = Quay()
    s.lathe([(2.5, -0.6), (2.4, 0.5), (1.6, 0.8), (1.45, 1.6), (2.2, 2.0), (2.3, 2.4)], (STONE_DARK, STONE_DARK, BASALT[1], BASALT[1], BRASS), 8)
    return s


def scales():
    s = Quay()
    s.lathe([(0.8, 0), (0.7, 0.25), (0.2, 0.4), (0.16, 2.0), (0.28, 2.1)], BRASS, 8)
    return s


def scale_beam():
    s = Build()
    s.beam((-1.3, 0, 0), (1.3, 0, 0), 0.16, BRASS)
    for e in (-1, 1):
        for a in (0, 2.1, 4.2):
            s.beam((e * 1.25, 0, 0), (e * 1.25 + math.cos(a) * 0.45, -1.15, math.sin(a) * 0.45), 0.06, IRON)
        s.lathe([(0.2, -1.3), (0.55, -1.15), (0.5, -1.05)], BRASS, 7, (e * 1.25, 0, 0))
    return s


def sign_board():
    """Blank hanging board, hung from its origin; the trade's sign is a piece of its own on both faces."""
    s = Build()
    for x in (-1.5, 1.5):
        s.ring((x, -0.4, 0), 0.3, 0.16, IRON, 6, "x")
    s.hull([(x, y, z) for x, y in ((-2.6, -0.8), (2.6, -0.8), (2.6, -4.0), (0, -5.8), (-2.6, -4.0)) for z in (-0.25, 0.25)], TIMBER)
    return s.hull([(x, y, z) for x, y in ((-2.1, -1.2), (2.1, -1.2), (2.1, -3.8), (0, -5.2), (-2.1, -3.8)) for z in (-0.36, 0.36)], ACCENT)


def awning(w=26, stripes=9):
    """Stiff swept canopy, strong enough to land on. Origin: the middle of its back edge."""
    s, line = Build(), ((0, 0), (-1.5, 2.4), (-2.4, 4.9), (-2.8, 7.4))
    wide = w / stripes
    for k in range(stripes):
        u, c = -w / 2 + wide * k, (ACCENT, PLASTER_DARK)[k % 2]
        for (y0, z0), (y1, z1) in zip(line, line[1:]):
            s.hull([(u + wide * e, y + g, z) for e in (0.01, 0.99) for y, z in ((y0, z0), (y1, z1)) for g in (-0.15, 0.25)], c)
        s.hull([(u + wide * e, y, z) for e, y in ((0, -2.6), (1, -2.6), (0.98, -3.5), (0.5, -4.7), (0.02, -3.5)) for z in (7.35, 7.7)], c)
    for x in (-w / 2 + 0.3, w / 2 - 0.3):
        s.beam((x, -0.4, 0), (x, -3.1, 7.3), 0.55, TIMBER).beam((x, -4.6, 0), (x, -2.8, 5.4), 0.5, TIMBER)
    return s.beam((-w / 2, -3.0, 7.4), (w / 2, -3.0, 7.4), 0.5, TIMBER)


def icon(kind):
    """The trade's sign in brass, on both faces of the board, hung from the same point."""
    s = Build()

    def cut(points, color=BRASS, thick=0.3):
        for f in (-1, 1):
            s.hull([(x, y - 2.7, f * z) for x, y in points for z in (0.3, 0.36 + thick)], color)
    disc = lambda x, y, r, n=8, q=1.0: [(x + math.cos(a) * r, y + math.sin(a) * r * q) for a in np.arange(n) * 2 * math.pi / n]  # noqa: E731
    if kind == "WEAPONS":
        for e in (-1, 1):
            cut([(e * -1.2, -1.2), (e * -0.85, -1.45), (e * 1.2, 0.8), (e * 1.45, 1.3), (e * 0.95, 1.1)])
            cut([(e * -0.3, -1.1), (e * -0.1, -0.9), (e * -1.0, -0.1), (e * -1.2, -0.3)], IRON, 0.45)
    elif kind == "ARMOUR":
        cut([(-1.3, 1.1), (0, 1.35), (1.3, 1.1), (1.15, -0.4), (0, -1.7), (-1.15, -0.4)])
        cut(disc(0, 0.1, 0.5), IRON, 0.55)
    elif kind == "POTIONS":
        cut(disc(0, -0.5, 1.05), GLASS_AMBER)
        cut([(-0.35, 0.3), (0.35, 0.3), (0.35, 1.2), (-0.35, 1.2)], GLASS)
        cut([(-0.55, 1.1), (0.55, 1.1), (0.55, 1.4), (-0.55, 1.4)])
    elif kind == "FOOD":
        cut(disc(0, -0.2, 1.4, 10, 0.7), 0xC98F4A)
        for x in (-0.6, 0, 0.6):
            cut([(x - 0.3, -0.6), (x - 0.1, -0.7), (x + 0.3, 0.3), (x + 0.1, 0.4)], 0x8E5E30, 0.42)
    elif kind == "CLOTH":
        cut([(-1.2, 1.1), (1.2, 1.1), (1.2, 0.7), (-1.2, 0.7)])
        cut([(-0.7, 0.75), (0.7, 0.75), (0.7, -1.1), (-0.7, -1.1)], 0x5E7C80)
        cut([(-1.2, -1.0), (1.2, -1.0), (1.2, -1.4), (-1.2, -1.4)])
    elif kind == "CURIOS":
        cut([(-1.2, 0.5), (-0.6, 1.1), (0.6, 1.1), (1.2, 0.5), (0, -1.5)], GLASS)
        cut([(-1.3, 0.55), (1.3, 0.55), (1.3, 0.35), (-1.3, 0.35)], BRASS, 0.42)
    elif kind == "TOOLS":
        cut([(-0.25, -1.6), (0.25, -1.6), (0.2, 0.6), (-0.2, 0.6)], TIMBER_LIGHT)
        cut([(-1.2, 0.5), (1.0, 0.5), (1.4, 0.8), (1.0, 1.3), (-1.2, 1.3)])
    else:  # FISH
        cut([*disc(-0.2, -0.2, 1.05, 10, 0.55)], GLASS)
        cut([(0.6, -0.2), (1.5, 0.6), (1.3, -0.2), (1.5, -1.0)])
    return s


def stand_ins(t):
    """What fills the slots until there are real items: plain blocks in three quiet tones."""
    a, b, c = 0x8A8074, 0x6F665C, 0xA39680
    part = lambda name, s: t.kit.mesh(name, s, solid=False)  # noqa: E731
    part("CQ_ITEM_BOX", Build().box((0, 0.55, 0), (1.1, 1.1, 1.1), a).box((0, 0.55, 0), (0.3, 1.16, 1.16), b))
    part("CQ_ITEM_FRUIT", Build().rock((0, 0.55, 0), (1.3, 1.25, 1.3), c, 3, 16))
    part("CQ_ITEM_RING", Build().box((0, 0.25, 0), (1.0, 0.5, 0.8), b).box((0, 0.7, -0.35), (1.0, 0.8, 0.14), b, pitch=-15).ring((0, 0.7, 0.05), 0.24, 0.12, BRASS, 8, "z"))
    part("CQ_ITEM_BOTTLE", Build().lathe([(0.5, 0), (0.6, 0.4), (0.6, 1.4), (0.2, 2.0), (0.2, 2.7), (0.3, 2.8)], (a, a, c, b, b), 7))
    blade = Build().hull([(x, y, z) for x, y in ((-0.9, 0.35), (-0.9, 0.85), (1.9, 0.85), (2.4, 0.6), (1.9, 0.35)) for z in (-0.14, 0.14)], a)
    part("CQ_ITEM_BLADE", blade.box((-1.1, 0.6, 0), (0.3, 1.15, 0.6), b).box((-1.75, 0.6, 0), (1.1, 0.3, 0.35), b))
    part("CQ_ITEM_ROLL", Build().beam((-1.4, 0.75, 0), (1.4, 0.75, 0), 1.45, c, 7).beam((-1.45, 0.75, 0), (1.45, 0.75, 0), 0.5, b))
    part("CQ_ITEM_FISH", Build().hull([(-1.3, 0.5, 0), (-0.5, 0.95, 0), (-0.5, 0.1, 0), (0.6, 0.8, 0), (0.6, 0.25, 0), (0, 0.5, 0.35), (0, 0.5, -0.35), (1.1, 0.5, 0)], a).hull([(x, y, z) for x, y in ((0.9, 0.5), (1.5, 1.0), (1.5, 0.05)) for z in (-0.08, 0.08)], b))
    part("CQ_ITEM_BUST", Build().lathe([(0.9, 0), (1.1, 1.0), (1.3, 2.2), (0.5, 2.6), (0.7, 3.2), (0.4, 3.8)], (b, a, a, c, c), 8, squash=0.7))
    part("CQ_ITEM_PAPER", Build().box((0, 0.75, 0.05), (1.1, 1.4, 0.08), 0xB9A984))
    part("CQ_ITEM_SPROUT", Build().hull([(x, 0, z) for x, z in ((0.2, 0), (-0.1, 0.2), (-0.1, -0.2))] + [(0.1, 1.2, 0.1)], 0x6F8443).rock((0, 1.1, 0), (1.0, 0.8, 1.0), 0x728746, 4, 10))


SIZES = {"CQ_ITEM_BOX": SMALL, "CQ_ITEM_FRUIT": SMALL, "CQ_ITEM_RING": SMALL, "CQ_ITEM_BOTTLE": TALL, "CQ_ITEM_BLADE": LONG, "CQ_ITEM_ROLL": WIDE, "CQ_ITEM_FISH": WIDE, "CQ_ITEM_BUST": HERO,
         "CQ_ITEM_PAPER": (1.2, 1.6, 0.2), "CQ_ITEM_SPROUT": (1.4, 2, 1.4)}
# trade: goods on the counter, on the left and right fixtures, on the pedestals, and which fixtures those are
TRADES = {"WEAPONS": ("BLADE", "RACK", "RACK", "BLADE", "BLADE"), "ARMOUR": ("BOX", "SHELF", "RACK", "BUST", "BLADE"), "POTIONS": ("BOTTLE", "SHELF", "SHELF", "BOTTLE", "BOTTLE"),
          "FOOD": ("FRUIT", "SHELF", "HOOKS", "FRUIT", "BOTTLE"), "CLOTH": ("ROLL", "SHELF", "SHELF", "ROLL", "ROLL"), "CURIOS": ("RING", "SHELF", "HOOKS", "BUST", "BOTTLE"),
          "TOOLS": ("BLADE", "RACK", "SHELF", "BOX", "BOX"), "FISH": ("FISH", "HOOKS", "SHELF", "FISH", "FISH")}


def goods(t, host, slot, at, item, yaw=0, n=1, step=0.0):
    """n slots in a row along the fixture's own X."""
    for k in range(n):
        p = turn(((k - (n - 1) / 2) * step, 0, 0), yaw) + at
        t.kit.show(host, slot + (f"_{k + 1}" if n > 1 else ""), tuple(p), SIZES[item], item, yaw)


def fixture(t, host, kind, slot, at, item, yaw=0):
    """One shelf, rack or hook rail with its goods."""
    x, y, z = at
    if kind == "SHELF":
        t.kit.fit(host, "CQ_SHELF", at, yaw)
        wide = SIZES[item][0] > 2
        for k, up in enumerate((0.9, 4.5, 8.1)):
            goods(t, host, f"{slot}_SHELF_{k + 1}", (x, y + up, z), item if k != 2 or wide else "CQ_ITEM_BOX", yaw, 2 if wide else 4, 4.2 if wide else 2.2)
    elif kind == "RACK":
        t.kit.fit(host, "CQ_RACK", at, yaw)
        for k, up in enumerate((2.0, 4.2, 6.4, 8.6)):
            goods(t, host, f"{slot}_RACK_{k + 1}", tuple(turn((0, up, 0.5), yaw) + at), "CQ_ITEM_BLADE", yaw)
    else:
        t.kit.fit(host, "CQ_HOOK_RAIL", (x, y + 8.6, z), yaw)
        goods(t, host, f"{slot}_HOOK", tuple(turn((0, 4.8, 0.95), yaw) + at), "CQ_ITEM_BOTTLE", yaw, 4, 2.3)


def shop(t, trade, roof, wings=0):
    """A shophouse fitted out for one trade."""
    host, kit = "CQ_SHOP_" + trade, t.kit
    top, left, right, hero, back = TRADES[trade]
    top, hero, back = ("CQ_ITEM_" + q for q in (top, hero, back))
    foot(t, host, 27, 22, 140 + len(trade), (("CQ_SHOPHOUSE", (0, 0, 0), 0), (roof_mesh(t, "SHOP", 28, 23, 14, roof), (0, 20.2, 0.6), 0), ("CQ_AWNING", (0, 11.4, 11.2), 0),
                                             ("CQ_COUNTER", (-1.5, 0.6, 8.6), 0), ("CQ_SCALES", (3.6, 4.25, 8.6), 0), ("CQ_SIGN_ARM", (12.4, 13.2, 12.0), 0),
                                             ("CQ_SIGN_BOARD", (12.4, 12.8, 16.2), 90), ("CQ_ICON_" + trade, (12.4, 12.8, 16.2), 90), ("CQ_CHIMNEY_STACK", (-8, 21, -5), 0)))
    fixture(t, host, left, "LEFT", (-5.6, 0.6, -0.4), back if left != "RACK" else top)
    fixture(t, host, right, "RIGHT", (5.6, 0.6, -0.4), back if right != "RACK" else top)
    size = SIZES[top][0]
    goods(t, host, "COUNTER", (-3.0, 4.25, 8.6), top, 0, 2 if size > 2 else 3, 4.6 if size > 3 else 3.4 if size > 2 else 2.3)
    for k, x in enumerate((-9.4, 8.6)):
        kit.fit(host, "CQ_PEDESTAL", (x + (0.6 if k else 0), -0.2, 14.4))
        kit.show(host, f"PEDESTAL_{k + 1}", (x + (0.6 if k else 0), 2.2, 14.4), HERO, hero if SIZES[hero] == HERO or k == 0 else back)
    people(t, host, 0.6, 5.0, 14.0)


def people(t, host, y, keeper, front, x=-1.5, step=4.6):
    t.kit.show(host, "KEEPER", (x, y, keeper), STAND, None, 0, "stand")
    for k in range(4 if step < 4 else 3):
        t.kit.show(host, f"CUSTOMER_{k + 1}", (x + (k - 1) * step, -0.2, front + (k % 2) * 1.2), STAND, None, 180, "stand")


def stall_frame(roof=True):
    """Market stand: four horned posts and a floor rail. Counter, awning, sign and goods are fitted."""
    s = Quay()
    for x in (-6, 6):
        for z, h in ((-3, 12), (3.4, 9.6)):
            s.box((x, h / 2 - 0.8, z), (1.0, h + 1.6, 1.0), TIMBER, top=0.85)
            spike(s, (x, h - 0.2, z), 2.4, 0.5, IRON, (0.8 if x > 0 else -0.8, 0), 4)
        s.beam((x, 11.2, -3), (x, 9.0, 3.6), 0.6, TIMBER).beam((x, 6.6, 3.4), (x, 9.6, 0.6), 0.6, TIMBER).beam((x, 1.0, -3), (x, 1.0, 3.4), 0.7, TIMBER)
    for y, z in ((11.2, -3), (9.0, 3.5), (6.2, -3)):
        s.beam((-6.6, y, z), (6.6, y, z), 0.6, TIMBER)
    return s


def stall(t, trade):
    host, kit = "CQ_STALL_" + trade, t.kit
    top = "CQ_ITEM_" + TRADES[trade][0]
    t.mesh(host, stall_frame(), seat="free")
    kit.fit(host, "CQ_COUNTER", (0, 0, 2.6))
    kit.fit(host, "CQ_STALL_AWNING", (0, 11.5, -3.3))
    kit.fit(host, "CQ_SIGN_BOARD", (0, 9.0, 4.2), 0, 0.62)
    kit.fit(host, "CQ_ICON_" + trade, (0, 9.0, 4.2), 0, 0.62)
    kit.fit(host, "CQ_LAMP_CAGE", (-4.6, 9.4, -0.6), 0, 0.55)
    kit.fit(host, "CQ_SCALES", (4.9, 3.65, 2.6))
    wide = SIZES[top][0]
    goods(t, host, "COUNTER", (-0.8, 3.65, 2.6), top, 0, 2 if wide > 3 else 3 if wide > 2 else 4, 5.2 if wide > 3 else 3.4 if wide > 2 else 2.3)
    kit.fit(host, "CQ_HOOK_RAIL", (0, 7.9, -2.4))
    goods(t, host, "HOOK", (0, 4.1, -1.45), "CQ_ITEM_BOTTLE" if wide < 3 else "CQ_ITEM_BOX", 0, 4, 2.3)
    people(t, host, 0, -0.4, 8.0, 0)


# ---------------------------------------------------------------- things whose contents change, and what stands in the streets
def furniture(t):
    """Everything small, each with its moving parts."""
    part, kit = t.kit.mesh, t.kit
    part("CQ_COUNTER", counter()), part("CQ_SHELF", shelf()), part("CQ_RACK", rack()), part("CQ_HOOK_RAIL", hook_rail(), solid=False)
    part("CQ_PEDESTAL", pedestal()), part("CQ_SCALES", scales(), solid=False)
    part("CQ_SCALE_BEAM", scale_beam(), solid=False, anim="Sway")
    kit.fit("CQ_SCALES", "CQ_SCALE_BEAM", (0, 2.1, 0))
    part("CQ_SIGN_BOARD", sign_board(), solid=False, anim="Sway")
    for trade in TRADES:
        part("CQ_ICON_" + trade, icon(trade), solid=False, anim="Sway")
    part("CQ_AWNING", awning())
    part("CQ_SIGN_ARM", spike(Quay().beam((0, 0, -0.6), (0, 0, 6.6), 0.6, IRON).beam((0, -3, -0.4), (0, -0.2, 4.4), 0.45, IRON), (0, 0, 6.4), 0.1, 0.4, IRON).beam((0, 0, 4.2), (0, -0.6, 4.2), 0.3, IRON), solid=False)
    cage = Quay().lantern((0, 0, 0))
    part("CQ_LAMP_CAGE", cage, solid=False)
    kit.fit("CQ_LAMP_CAGE", "CQ_LAMP_GLOW", (0, -3.5, 0))
    part("CQ_STILL_VENT", Build().lathe([(0.7, 0), (0.9, 0.7), (0.5, 1.2), (0.55, 2.0)], IRON, 8), solid=False, effect="Steam", emit=(0, 2.2, 0))
    for name, c in (("RED", 0x9C3A2C), ("GOLD", 0xB98A3E)):
        cloth = Build()
        for k in range(5):
            u, z = -3.9 + 1.56 * k, 0.3 * (-1) ** k
            for j in range(2):
                cloth.hull([(u + 1.56 * e, -4.2 * (j + q) - (0.8 * (k % 2) if j + q == 2 else 0), (z if e else -z) * (0.3 + 0.7 * (j + q) / 2) + g) for e in (0, 1) for q in (0, 1) for g in (-0.1, 0.1)], c if k % 4 else mix_tone(c, 0.82))
        part("CQ_DRAPE_" + name, cloth, solid=False, anim="Sway")
        part("CQ_DYE_" + name, Build().lathe([(2.02, -0.5), (2.02, 0)], c, 12), solid=False, effect="Water", emit=(0, 0.1, 0))
    star = Build()
    for k in range(4):
        a = k * math.pi / 4
        star.hull([(math.cos(a) * 3.2, 1.8 + 0, math.sin(a) * 3.2), (-math.cos(a) * 3.2, 1.8, -math.sin(a) * 3.2), (0, 4.8 + k % 2, 0), (0, -1.2, 0), (math.sin(a) * 0.8, 1.8, -math.cos(a) * 0.8), (-math.sin(a) * 0.8, 1.8, math.cos(a) * 0.8)], (0xF4A640, 0xE8802F)[k % 2])
    part("CQ_GUILD_STAR_GLOW", star, solid=False, anim="Spin", effect="Glow", emit=(0, 1.8, 0))
    flag = Build().beam((-2.8, 0, 0), (2.8, 0, 0), 0.5, TIMBER, 6)
    for k in range(4):
        flag.hull([(u, y, 0.2 * (-1) ** k * f + g) for u, f in ((-2.4 + 1.2 * k, 1), (-1.2 + 1.2 * k, -1)) for y in (-0.1, -9.6 - 2.4 * (1 - abs((u) / 2.4))) for g in (-0.1, 0.1)], ACCENT if k % 3 else ACCENT_DARK)
    part("CQ_BANNER_CLOTH", flag, solid=False, anim="Sway")
    part("CQ_BANNER", Build().beam((0, 0, -1.6), (0, 0, 1.2), 0.6, IRON).hull([(-0.5, -1, -1.4), (0.5, -1, -1.4), (0, 0.8, -1.4), (0, 0, 0.8)], IRON), solid=False)
    kit.fit("CQ_BANNER", "CQ_BANNER_CLOTH", (0, 0, 1.0))
    kit.show("CQ_BANNER", "EMBLEM", (0, -6.6, 1.25), (3, 3, 0.3), None, 0, "emblem")
    raise_on(t, "CQ_CHIMNEY_STACK", Quay().chimney(0, 0, 0, 15, 4.2, 4.2, 2, 23, 0.82))
    pipe = Quay().beam((0, -3, 0), (0.5, 5.4, 0.2), 1.7, IRON, 7).beam((0.5, 5.2, 0.2), (0.1, 9.6, 0), 1.5, 0x5A4F49, 7)
    pipe.lathe([(1.5, 9.4), (1.7, 9.9), (0.3, 11.2)], IRON, 7).part("CQ_CHIMNEY_POT", (0.1, 8.2, 0), 0, 0.6)
    raise_on(t, "CQ_CHIMNEY_PIPE", pipe)
    porch = Quay()
    for x in (-3.8, 3.8):
        porch.box((x, 4.6, 4.4), (1.1, 10.6, 1.1), TIMBER, top=0.85).box((x, 0, 4.4), (2.0, 1.8, 2.0), STONE_DARK, top=0.85)
    for e in (-1, 1):
        for k in range(3):
            porch.hull([(e * x, y, z) for x, y in ((0, 13.4), (0, 12.6), (5.8, 8.9), (5.8, 9.6), (2.6, 11.2), (2.6, 10.5)) for z in (-0.2 + 2.1 * k, 1.84 + 2.1 * k)], EMBERS[k % 4])
    spike(porch, (0, 13, 5.8), 3.2, 0.5, TIMBER, (0, 1.8))
    part("CQ_PORCH", porch)
    box = Build().box((0, 0, 0.8), (5, 1.3, 1.5), TIMBER_LIGHT, top=1.08)
    for k in range(6):
        box.rock((-2 + 0.8 * k, 0.9, 0.8 + 0.25 * (-1) ** k), (1.2, 1.1, 1.1), (0x728746, ACCENT, 0x627A40, 0xC98A3A, 0x728746, ACCENT)[k], k, 10)
    part("CQ_FLOWER_BOX", box, solid=False)
    shed = Quay()
    shed.box((0, 3.4, 0), (8, 9, 6), 0x68492F)
    for k in range(4):
        shed.box((-3 + 2 * k, 3.8, 3.05), (1.86, 8, 0.4), (0x7A5A42, 0x866246, 0x5C4433, 0x765338)[k])
        shed.hull([(-4.8 + 2.4 * (k + e), y + g, z) for e in (0.02, 0.98) for y, z in ((10.6, -3.4), (7.4, 4.6)) for g in (-0.4, 0.4)], SLATES[k])
    part("CQ_LEAN_TO", shed)
    # Street furniture
    post = Quay()
    post.lathe([(2.0, -3), (1.8, 0.8), (1.0, 1.4)], (STONE_DARK, BASALT[1]), 7)
    post.box((0, 6.6, 0), (1.0, 12.4, 1.0), TIMBER, top=0.8, roll=2)
    spike(post, (-0.2, 12.4, 0), 3.4, 0.55, IRON, (0, -1.0), 4)
    post.beam((0, 11.6, 0), (0, 12.2, 3.6), 0.5, IRON).beam((0, 9.2, 0.3), (0, 11.9, 2.4), 0.4, IRON).lantern((0, 12.2, 3.3), 0.95)
    raise_on(t, "CQ_STREET_LAMP", post, "free")
    fence = Quay()
    for k in range(5):
        x = -4 + 2 * k
        fence.hull([(x + a * q, y, b * 0.25) for y, q in ((-2.4, 0.5), (3.4 + 0.5 * (k % 2), 0.42)) for a in (-1, 1) for b in (-1, 1)] + [(x, 4.9 + 0.5 * (k % 2), 0)], (TIMBER_LIGHT, 0x68492F, 0x765338)[k % 3])
    fence.beam((-4.7, 1.2, 0.35), (4.7, 1.3, 0.35), 0.5, TIMBER).beam((-4.7, 3.0, 0.35), (4.7, 2.9, 0.35), 0.5, TIMBER)
    part("CQ_FENCE", fence, seat="free")
    wall, r = Quay(), np.random.default_rng(3)
    for row in range(3):
        x = -5
        while x < 4.6:
            e = min(5 - x, r.uniform(1.8, 3.2))
            wall.box((x + e / 2, -1.2 + row * 1.6 + r.uniform(-0.1, 0.1), r.uniform(-0.12, 0.12)), (e - 0.08, 1.7, 1.9 - 0.2 * row), ROCKS[r.integers(5)] if row else BASALT[r.integers(4)], r.uniform(-3, 3), top=0.94)
            x += e
    for k in range(3):
        spike(wall, (-3.4 + 3.4 * k, 2.6, 0), 2.4, 0.36, IRON, (0, 0.6), 4)
    part("CQ_LOW_WALL", wall, seat="free")
    tree = Quay()
    tree.beam((0, -3, 0), (0.5, 6, 0.2), 2.0, 0x544539, 7).beam((0.5, 5.6, 0.2), (0, 12, 0), 1.5, 0x544539, 6).beam((0.4, 7, 0.2), (4, 12, 1.6), 0.9, 0x544539, 5).beam((0.4, 8, 0.2), (-3.4, 12.6, -1.6), 0.9, CHAR, 5)
    part("CQ_STREET_TREE", tree, seat="free")
    crown = Build()
    for k, (x, y, z, q) in enumerate(((0, 15.6, 0, 9), (4.4, 13.4, 1.8, 6.4), (-3.8, 14, -1.8, 6.6), (1.2, 13.4, -4, 6), (-1.4, 13, 3.8, 6), (1, 18.4, 0.6, 6))):
        crown.rock((x, y, z), (q, q * 0.72, q), (0x8E894C, 0xA8904F, 0x9A6A38, 0x728746, 0xA8904F, 0xB07A3C)[k], k + 5, 26)
    part("CQ_STREET_TREE_LEAVES", crown, solid=False, anim="Foliage", pivot=(0, 10, 0))
    kit.fit("CQ_STREET_TREE", "CQ_STREET_TREE_LEAVES")
    sign = Quay().box((0, 5, 0), (0.9, 13, 0.9), TIMBER, top=0.85)
    spike(sign, (0, 11.2, 0), 2, 0.45, IRON)
    for y, a, c in ((9.4, 20, ACCENT), (7.4, 160, TIMBER_LIGHT), (5.6, 80, TIMBER_LIGHT)):
        with sign.at(0, y, 0, a):
            sign.hull([(x, q, z) for x, q in ((-0.6, -0.7), (-0.6, 0.7), (4.4, 0.7), (5.6, 0), (4.4, -0.7)) for z in (0.4, 0.8)], c)
    part("CQ_SIGNPOST", sign, seat="free")
    part("CQ_BENCH", Quay().bench((0, 0, 0), 8), seat="free")
    # Chest with a lid on its hinge
    chest = Quay().box((0, 1.1, 0), (4, 2.6, 2.6), TIMBER_LIGHT)
    lid = Build()
    for x in (-1.7, 0, 1.7):
        chest.box((x, 1.15, 0), (0.5, 2.8, 2.8), IRON)
    lid.hull([(x, y, z) for x in (-2.1, 2.1) for y, z in ((0, 0), (0, 2.7), (0.7, 0.2), (0.7, 2.5))], TIMBER_LIGHT)
    lid.hull([(x, y, z) for x in (-2.1, 2.1) for y, z in ((0.6, 0.3), (0.6, 2.4), (1.2, 0.8), (1.2, 1.9))], 0x765338)
    lid.box((0, -0.1, 2.75), (0.9, 1.1, 0.35), BRASS)
    part("CQ_CHEST_LID", lid)
    part("CQ_CHEST", chest, seat="free")
    kit.fit("CQ_CHEST", "CQ_CHEST_LID", (0, 2.4, -1.35))
    kit.show("CQ_CHEST", "INSIDE", (0, 1.2, 0), WIDE, None, 0, "loot")
    # Training dummy and target
    part("CQ_DUMMY_POST", Quay().box((0, 2, 0), (0.9, 7, 0.9), TIMBER).box((0, 0, 0), (3.6, 0.8, 0.9), TIMBER).box((0, 0, 0), (0.9, 0.8, 3.6), TIMBER), seat="free")
    man = Build().lathe([(0.8, 0), (1.3, 0.8), (1.5, 3.0), (0.7, 3.6)], 0xB59C5C, 8).lathe([(0.5, 3.4), (0.95, 4.2), (0.9, 5.2), (0.4, 5.7)], 0xA8904F, 8).beam((-3, 2.7, 0), (3, 2.7, 0), 0.75, TIMBER_LIGHT, 6)
    man.ring((0, 1.6, 0), 1.45, 0.35, ROPE, 8).lathe([(1.0, 5.0), (1.1, 5.3), (0.2, 6.3)], IRON, 8)
    part("CQ_DUMMY", man, anim="Sway")
    kit.fit("CQ_DUMMY_POST", "CQ_DUMMY", (0, 5.0, 0))
    butt = Quay().beam((-2, -1, -1.6), (0, 7, 0), 0.7, TIMBER).beam((2, -1, -1.6), (0, 7, 0), 0.7, TIMBER).beam((0, -1, -4), (0, 6.6, -0.2), 0.7, TIMBER)
    part("CQ_TARGET_STAND", butt, seat="free")
    disc = Build()
    for r0, z, c in ((2.6, 0.4, 0xB59C5C), (1.8, 0.55, ACCENT), (1.0, 0.7, 0xB59C5C), (0.4, 0.85, CHAR)):
        disc.hull([(math.cos(a) * r0, math.sin(a) * r0, q) for a in np.arange(12) * math.pi / 6 for q in (0, z)], c)
    part("CQ_TARGET", disc)
    kit.fit("CQ_TARGET_STAND", "CQ_TARGET", (0, 4.6, 0.3))
    for name, make in (("CQ_WEAPON_RACK", rack()), ("CQ_NOTICE_BOARD", notice()), ("CQ_FISH_RACK", fish_rack()), ("CQ_GARDEN_BED", garden_bed()), ("CQ_PLINTH", plinth()), ("CQ_COOK_POT", cook_frame())):
        t.mesh(name, make, seat="free")
    for k, up in enumerate((2.0, 4.2, 6.4, 8.6)):
        goods(t, "CQ_WEAPON_RACK", f"RACK_{k + 1}", (0, up, 0.5), "CQ_ITEM_BLADE")
    for k in range(6):
        kit.show("CQ_NOTICE_BOARD", f"PAPER_{k + 1}", (-2.4 + 2.4 * (k % 3), 3.7 + 2.0 * (k // 3), 0.35), SIZES["CQ_ITEM_PAPER"], "CQ_ITEM_PAPER" if k != 4 else None, 0, "paper")
    goods(t, "CQ_FISH_RACK", "HANG", (0, 5.4, 0), "CQ_ITEM_FISH", 0, 3, 3.4)
    for k in range(8):
        kit.show("CQ_GARDEN_BED", f"PLANT_{k + 1}", (-3.6 + 2.4 * (k % 4), 0.9, -0.9 + 1.8 * (k // 4)), SIZES["CQ_ITEM_SPROUT"], "CQ_ITEM_SPROUT", 40 * k, "plant")
    kit.show("CQ_PLINTH", "STATUE", (0, 4.6, 0), HERO, "CQ_ITEM_BUST", 0, "statue")
    pot = Build().beam((0, 0, 0), (0, -2.6, 0), 0.25, IRON).lathe([(1.1, -5.4), (1.9, -4.6), (2.0, -3.4), (1.6, -2.6), (1.9, -2.4), (1.4, -2.4), (1.4, -3.0)], CHAR_GREY, 10).ring((0, -2.5, 0), 1.7, 0.2, IRON, 8, "z", (0, 180))
    part("CQ_POT", pot, solid=False, anim="Sway", effect="Steam", emit=(0, -2.2, 0))
    kit.fit("CQ_COOK_POT", "CQ_POT", (0, 8.6, 0))
    kit.fit("CQ_COOK_POT", "CQ_EMBERS_GLOW", (0, 0.3, 0), 0, 0.8)
    kit.fit("CQ_COOK_POT", "CQ_LAST_FIRE_GLOW", (0, 0.5, 0), 0, 0.9)
    kit.show("CQ_COOK_POT", "STEW", (0, 5.2, 0), SMALL, None, 0, "food")
    # Wagon with room for a changing load
    cart = Quay()
    for k in range(4):
        cart.box((0, 3.3, -2.1 + 1.4 * k), (12, 0.5, 1.32), (TIMBER_LIGHT, 0x765338)[k % 2])
    for e in (-1, 1):
        cart.box((0, 4.7, e * 3.1), (12.4, 0.9, 0.4), TIMBER).box((0, 2.8, e * 1.8), (13, 0.8, 0.7), TIMBER).beam((6, 2.8, e * 1.7), (13.4, 0.2, e * 1.5), 0.6, TIMBER)
        for x in (-5.8, 0, 5.8):
            cart.box((x, 4.4, e * 3.1), (0.6, 2.6, 0.6), TIMBER, top=0.8)
        for x in (-3.6, 3.6):
            cart.part("CQ_CART_WHEEL", (x, 2.1, e * 3.9), 0, 1.05)
    for x in (-3.6, 3.6):
        cart.beam((x, 2.1, -3.9), (x, 2.1, 3.9), 0.5, IRON, 6)
    raise_on(t, "CQ_WAGON", cart, "free")
    goods(t, "CQ_WAGON", "LOAD", (0, 3.55, 0), "CQ_ITEM_ROLL", 90, 1)
    goods(t, "CQ_WAGON", "LOAD_FRONT", (4, 3.55, 0), "CQ_ITEM_ROLL", 90, 1)
    goods(t, "CQ_WAGON", "LOAD_BACK", (-4, 3.55, 0), "CQ_ITEM_ROLL", 90, 1)
    # Scaffold: three decks, five studs apart, a way up to the eaves
    deck = Quay()
    for x in (-7, 0, 7):
        for z in (-2.4, 2.4):
            top = 16.5 if x < 0 else 11.5 if x == 0 else 6.5
            deck.box((x, top / 2 - 0.8, z), (0.8, top + 1.6, 0.8), TIMBER_LIGHT, roll=1)
    for x0, x1, y in ((3.4, 7.6, 5), (-3.6, 3.4, 10), (-7.6, -3.6, 15), (-7.6, 0, 5)):
        for k in range(3):
            deck.box(((x0 + x1) / 2, y, -1.7 + 1.7 * k), (x1 - x0, 0.45, 1.6), (0x866246, TIMBER_LIGHT, 0x765338)[k])
        deck.beam((x0, y - 0.5, 2.5), (x1, y - 0.5, 2.5), 0.5, TIMBER).beam((x0, y - 0.5, -2.5), (x1, y - 0.5, -2.5), 0.5, TIMBER)
    deck.beam((-7, 0.5, 2.6), (0, 9.5, 2.6), 0.4, TIMBER).beam((7, 0.5, -2.6), (0, 9.5, -2.6), 0.4, TIMBER)
    deck.ladder((9.6, -0.6, 0), (7.6, 5.6, 0), 2.2, 6)
    part("CQ_SCAFFOLD", deck, seat="free")
    stone = Quay()
    stone.hull([(x, y, z) for x, y in ((-1.3, -1.2), (1.3, -1.2), (1.4, 2.8), (0.8, 4.2), (-0.9, 4.0), (-1.3, 2.6)) for z in (-0.4, 0.4)], 0x7B7164).drift(0, 2.6, 4, 6, 1.0, 5)
    part("CQ_GRAVE", stone, seat="free")


def mix_tone(c, k):
    return sum(min(255, round((c >> b & 255) * k)) << b for b in (0, 8, 16))


def notice():
    s = Quay()
    for x in (-4.2, 4.2):
        s.box((x, 4.4, 0), (1.0, 12, 1.0), TIMBER, top=0.85)
        spike(s, (x, 9.9, 0), 2, 0.45, IRON)
    for k in range(4):
        s.box((0, 3.6 + 1.3 * k, 0), (8, 1.24, 0.5), (TIMBER_LIGHT, 0x765338)[k % 2])
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((0, 11.6), (0, 10.8), (5.6, 8.8), (5.6, 9.5)) for z in (-1.2, 1.8)], ACCENT_DARK)
    return s


def fish_rack():
    s = Quay()
    for x in (-6, 6):
        s.beam((x, -1, -2.4), (x * 0.96, 10, 0.4), 0.8, TIMBER, 5).beam((x, -1, 2.4), (x * 0.96, 10, -0.4), 0.8, TIMBER, 5)
    s.beam((-7, 8.8, 0), (7, 8.8, 0), 0.7, TIMBER, 5)
    for k in range(3):
        s.beam((-3.4 + 3.4 * k, 8.8, 0), (-3.4 + 3.4 * k, 6.4, 0), 0.14, ROPE)
    return s


def garden_bed():
    s = Quay().box((0, 0, 0), (9.6, 1.6, 4.4), 0x4F3A2C)
    for e in (-1, 1):
        s.box((0, 0, e * 2.4), (10.6, 2.4, 0.7), TIMBER).box((e * 5, 0, 0), (0.7, 2.4, 5.2), TIMBER)
    return s


def plinth():
    s = Quay().box((0, 0, 0), (7, 2.4, 7), BASALT[1], top=0.94).box((0, 2.5, 0), (4.6, 3.4, 4.6), STONE_DARK, top=0.9).box((0, 4.3, 0), (5.4, 0.7, 5.4), ASHLAR)
    for e in (-1, 1):
        for f in (-1, 1):
            spike(s, (e * 2.9, 1.0, f * 2.9), 3, 0.5, IRON, (e * 0.8, f * 0.8), 4)
    return s


def cook_frame():
    s = Quay()
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        s.beam((math.cos(a) * 3.6, -0.8, math.sin(a) * 3.6), (math.cos(a) * -0.3, 9.4, math.sin(a) * -0.3), 0.6, IRON, 5)
    for k in range(9):
        a = k * 2 * math.pi / 9
        s.rock((math.cos(a) * 2.6, 0.1, math.sin(a) * 2.6), (1.7, 1.3, 1.5), BASALT[k % 4], k, 12)
    return s


# ---------------------------------------------------------------- tall pieces and gates
def leaning(s, rows, colors, sides=12):
    """Turned solid whose axis wanders: rows of (radius, x, y, z)."""
    pts = [(x + math.cos(a) * r, y, z + math.sin(a) * r) for r, x, y, z in rows for a in np.arange(sides) * 2 * math.pi / sides]
    n, faces, tones = len(rows), [list(range(sides))], [colors[0]]
    for k in range(n - 1):
        for j in range(sides):
            i = (j + 1) % sides
            faces.append([k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i, k * sides + i])
            tones.append(colors[k % len(colors)])
    return s.poly(pts, faces + [[(n - 1) * sides + j for j in reversed(range(sides))]], tones + [colors[-1]])


def watchtower():
    """The Emberwatch: a spiked timber tower with a beacon that never goes out. Ladders and decks climb its outside."""
    s = Quay()
    masonry(s, 15, 15, 16, 131, 0x625957, 0.3)
    with s.at(0, 0.3, 7.5):
        s.door(TIMBER_LIGHT, TIMBER, step=STONE_DARK)
    s.box((0, 16.4, 0), (18, 1.4, 18), TIMBER)
    lift = lambda y: 5.6 - (y - 16) * 0.05  # noqa: E731
    for e in (-1, 1):
        for f in (-1, 1):
            s.beam((e * 6, 16, f * 6), (e * 4, 58, f * 4), 1.5, TIMBER)
            spike(s, (e * 8.2, 16.6, f * 8.2), 5, 0.7, IRON, (e * 1.4, f * 1.4), 4)
    for y in (17, 27, 37, 47):
        a, b = lift(y) + 0.2, lift(y + 9.6) + 0.2
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                s.beam((-a, y, a), (b, y + 9.6, b), 0.8, TIMBER_LIGHT)
                s.beam((-b - 0.6, y + 9.8, b), (b + 0.6, y + 9.8, b), 0.95, TIMBER)
    for k, y in enumerate((26.8, 36.6, 46.4)):  # decks turn about the shaft
        with s.at(0, y, 0, 90 * k + 90):
            s.box((0, 0, 8.4), (15, 0.7, 6), TIMBER_LIGHT)
            for x in (-6, 6):
                s.beam((x, -0.2, 11), (x * 0.7, -5.6, 5.2), 0.8, TIMBER)
        with s.at(0, y - 9.8, 0, 90 * k + 90):
            s.ladder((4.6, 0.4, 11.0), (4.6, 10.0, 11.0), 2.2, 8)
    s.box((0, 58, 0), (17, 1.4, 17), TIMBER)
    for k in range(4):
        with s.at(0, 58, 0, 90 * k):
            s.box((0, 2.4, 8.2), (16.6, 0.8, 0.8), TIMBER)
            for x in (-8, -2.7, 2.7):
                s.box((x, 2, 8.2), (0.9, 4, 0.9), TIMBER)
                spike(s, (x, 3.6, 8.2), 3.4, 0.5, IRON, (0, 1.6), 4)
            s.beam((-7.4, -0.4, 7.4), (-4.6, -7.4, 4.8), 1.1, TIMBER)
    s.lathe([(1.6, 58.4), (1.2, 61), (4.0, 64.4), (4.4, 66.6), (3.8, 66.6), (3.0, 64.8)], (IRON, IRON, 0x5A4F49, IRON, CHAR), 9)
    for k in range(6):
        with s.at(0, 0, 0, k * 60):
            spike(s, (0, 65.8, 4.2), 5.4, 0.55, IRON, (0, 1.8), 4)
    s.part("CQ_BEACON_COALS_GLOW", (0, 65.8, 0)).part("CQ_BEACON_FIRE_GLOW", (0, 66.2, 0))
    s.part("CQ_BANNER", (0, 55, 9.4), 0, 1.3).part("CQ_BANNER", (0, 55, -9.4), 180, 1.3)
    s.nestle(15, 15, 132, 5)
    return s


def great_stack():
    """The Black Stack: the smelter's leaning chimney, hooped in iron, with a stair of brackets winding up it."""
    s = Quay()
    masonry(s, 26, 20, 11, 133, 0x625957, 0.26)
    path = lambda y: (1.2 + 5.2 * (y / 96) ** 1.6, -1.2 * math.sin(y / 30))  # noqa: E731
    size = lambda y: float(np.interp(y, (-4, 12, 30, 60, 92), (10.4, 9.4, 7.6, 5.4, 4.0)))  # noqa: E731
    ys = (-4, 6, 12, 20, 30, 40, 50, 60, 70, 80, 90)
    leaning(s, [(size(y), path(y)[0], y, path(y)[1]) for y in ys] + [(5.4, path(91)[0], 91, path(91)[1]), (5.6, path(95)[0], 95, path(95)[1]), (3.4, path(95)[0], 95, path(95)[1]), (3.2, path(92)[0], 91.6, path(92)[1])],
            (BASALT[0], BASALT[1], BRICK[1], BRICK[0], BRICK[2], BRICK[0], BRICK[1], BRICK[0], BRICK[1], CHAR_GREY, IRON, IRON, IRON, CHAR), 14)
    for y in (15, 34, 53, 73):
        (x, z), r = path(y), size(y)
        s.lathe([(r + 0.1, y - 1.2), (r + 0.7, y - 0.8), (r + 0.6, y + 0.8), (r - 0.1, y + 1.2)], IRON, 14, (x, 0, z))
        for k in range(5):
            with s.at(x, y, z, k * 72 + y):
                spike(s, (0, 0, r + 0.2), 3.6, 0.6, IRON, (0, 2.6), 4)
    for k in range(17):  # bracket steps, five up and about nine along
        y, a = 13 + k * 4.4, k * 58 + 40
        (x, z), r = path(y), size(y)
        with s.at(x, y, z, a):
            s.box((0, 0, r + 1.5), (5.2, 0.8, 4), TIMBER_LIGHT if k % 2 else 0x765338)
            s.beam((0, -0.3, r + 3), (0, -3.4, r - 0.2), 0.8, IRON)
    r = np.random.default_rng(5)
    for k in range(60):
        y, a = r.uniform(17, 86), r.uniform(0, 360)
        (x, z), q = path(y), size(y)
        if min(abs(y - b) for b in (15, 34, 53, 73)) > 2:
            with s.at(x, y, z, a):
                s.box((0, 0, q - 0.05), (2.2, 1.1, 0.8), BRICK[k % 3])
    for e in (-1, 1):
        with s.at(e * 7.4, 0.4, 10):
            s.arch(6, 4.4, 3.4, 1.7, 1.8, STONE_DARK, fill=CHAR, n=3)
            s.box((0, 0, 1.6), (7.6, 1.0, 3.4), STONE_DARK).part("CQ_KILN_FIRE_GLOW", (0, 0.5, 1.2), 0, 1.15)
    s.part("CQ_STACK_SMOKE", (path(95)[0], 95, path(95)[1]))
    for x in (-10.5, 12):
        s.yard.logs((x, -0.2, 16), 90, 3, 4)
    s.nestle(26, 20, 134, 6)
    return s


def gate(half):
    """Town gate over the road: two spiked bastions, a fighting deck between them, raised portcullis, banners. Road along Z."""
    s, c = Quay(), half + 9.5
    for e in (-1, 1):
        with s.at(e * c, 0, 0):
            s.box((0, 8, 0), (14, 34, 14), 0x625957, top=0.86)
            for a in (0, 90, 180, 270):
                with s.at(0, 0.6, 0, a), s.at(0, 0, 6.8):
                    s.face(11, 16, 150 + a + e, 0.28)
                with s.at(0, 0, 0, a):
                    s.box((0, -1, 7.2), (15, 5, 1.6), BASALT[a // 90], top=0.95)
            for x in (-1, 1):
                for z in (-1, 1):
                    s.beam((x * 6.7, 0, z * 6.7), (x * 6.3, 25.6, z * 6.3), 1.7, TIMBER)
            s.box((0, 25.6, 0), (16.4, 1.4, 16.4), TIMBER)
            for a in (0, 90, 180, 270):
                with s.at(0, 26, 0, a):
                    for x in (-6.6, 0):
                        s.box((x, 2.2, 7.4), (3.6, 3.8, 1.4), 0x6E4E36, top=0.9)
                        spike(s, (x, 4.0, 7.4), 4.2, 0.6, IRON, (0, 1.8), 4)
            for z in (-1, 1):
                s.part("CQ_BANNER", (0, 22.6, z * 8.4), 0 if z > 0 else 180, 1.25)
            s.lathe([(0.9, 26), (0.7, 29), (2.4, 31.4), (2.6, 32.4), (2.1, 32.4)], (IRON, IRON, 0x5A4F49, IRON), 8).part("CQ_BRAZIER_GLOW", (0, 32, 0))
    s.box((0, 25.6, 0), (2 * c - 13, 1.5, 9), TIMBER).box((0, 21.4, 0), (2 * c - 12, 2.0, 2.2), TIMBER)
    for z in (-1, 1):
        s.box((0, 28.6, z * 4.2), (2 * c - 14, 0.8, 0.7), TIMBER)
        n = round((2 * c - 16) / 4)
        for k in range(n + 1):
            x = (k / n - 0.5) * (2 * c - 17)
            s.box((x, 27.4, z * 4.2), (0.9, 3.4, 0.9), TIMBER)
            if k % 2:
                spike(s, (x, 28.8, z * 4.2), 3.4, 0.5, IRON, (0, z * 1.8), 4)
        for e in (-1, 1):
            s.hull([(e * x, y, z * 4 + q) for x, y in ((c - 6.4, 13), (c - 6.4, 21), (c - 14, 21)) for q in (-0.8, 0.8)], TIMBER)
    s.part("CQ_PORTCULLIS", (0, 21, 0), 0, 1)
    for e in (-1, 1):
        s.part("CQ_LAMP_CAGE", (e * (half - 5), 20.4, 1.8), 0, 1.2)
    return s


def tall_parts(t, half):
    """What burns, hangs and slides on the tall pieces."""
    part = t.kit.mesh
    part("CQ_BEACON_COALS_GLOW", coals(5.4, 5.4, 16, 12), solid=False, anim="Pulse", effect="Embers", emit=(0, 1, 0))
    part("CQ_BEACON_FIRE_GLOW", flames(9, 2.7, 11, 14), solid=False, anim="Flicker", effect="Fire", emit=(0, 1, 0))
    part("CQ_BRAZIER_GLOW", flames(5, 1.4, 5, 15), solid=False, anim="Flicker", effect="Fire", emit=(0, 0.5, 0))
    part("CQ_STACK_SMOKE", Build().lathe([(3.3, -1), (3.2, 0.3), (2.6, 0.4), (2.5, -0.6)], CHAR, 12), solid=False, effect="Smoke", emit=(0, 1, 0))
    grille, w = Build(), 2 * half - 0.6
    n = round(w / 3.4)
    for k in range(n + 1):
        x = (k / n - 0.5) * w
        grille.box((x, -1.4, 0), (0.6, 7, 0.6), IRON).hull([(x + a, y, b) for a, b, y in ((-0.4, -0.4, -4.8), (0.4, -0.4, -4.8), (0.4, 0.4, -4.8), (-0.4, 0.4, -4.8), (0, 0, -7))], IRON)
    for y in (-0.4, -3.4):
        grille.box((0, y, 0), (w, 0.6, 0.75), IRON)
    part("CQ_PORTCULLIS", grille)


# ---------------------------------------------------------------- the lots
# body: maker, foot (x, z, wide, deep), openings along its front (x, wide), roof (length along the ridge, span, rise), where the roof sits, its turn
BODIES = {"HOUSE": (house, (0, 0, 19, 18), ((-4.6, 5),), (20, 20.4, 16), (0, 19.4, 0.9), 90), "HOVEL": (hovel, (0, 0, 18, 15), ((-3.6, 5),), (18, 15, 13), (0, 8.4, 0), 0),
          "NETLOFT": (netloft, (0, 0, 22, 24), ((-2.4, 13),), (28, 22.6, 14), (0, 20.6, 1.6), 90), "FORGE": (forge, (0, 0, 30, 23), ((8, 14), (-9.6, 5)), (31, 24, 12), (0.5, 12.8, 0), 0),
          "GLASS": (glasshouse, (5, 0, 24, 23), ((5, 5),), (25, 24, 16), (5, 15.4, 0), 0), "BREW": (brewhouse, (-4, 0, 26, 26), ((-8, 13),), (27, 27.4, 17), (-4, 17, 0.6), 0),
          "WEAVER": (weaver, (0, 0, 32, 18), ((-11, 5),), (33, 23.6, 13), (0, 18.8, 2.4), 0), "MANSION": (mansion, (0, 0, 23, 21), ((-3.6, 6),), (25, 26, 18), (0, 30, 1.4), 90),
          "GUILDHALL": (guildhall, (0, 0, 40, 26), ((0, 14),), (41, 27, 19), (0, 17.8, 0), 0), "SHOPHOUSE": (shophouse, (0, 0, 27, 22), ((0, 25),), (28, 23, 14), (0, 20.2, 0.6), 0)}
WIDEST = {"GLASS": (-20, 17), "BREW": (-17, 21)}  # how far the building's ground runs where it is more than the foot
STACK, PIPE, PORCH, BOX, FLAG = "CQ_CHIMNEY_STACK", "CQ_CHIMNEY_PIPE", "CQ_PORCH", "CQ_FLOWER_BOX", "CQ_BANNER"
# host: body, roof, extras as (mesh, at, yaw)
HOUSES = {"CQ_HOUSE_A": ("HOUSE", "SLATE", ((STACK, (5.4, 21, -4), 0), (PORCH, (-4.6, 0, 9), 0), (BOX, (4.6, 12.0, 11.2), 0))),
          "CQ_HOUSE_B": ("HOUSE", "EMBER", ((PIPE, (-5.4, 25, -3), 0), (BOX, (4.6, 12.0, 11.2), 0), (BOX, (-4.6, 12.0, 11.2), 0))),
          "CQ_HOUSE_C": ("HOUSE", "COPPER", ((STACK, (-5.4, 21, -5), 90), (FLAG, (0, 19.4, 11.6), 0), (PORCH, (-4.6, 0, 9), 0))),
          "CQ_HOVEL_A": ("HOVEL", "EMBER", ((PIPE, (4.6, 13, -3), 0),)), "CQ_HOVEL_B": ("HOVEL", "SLATE", ((PIPE, (-4.6, 13, -3), 0), ("CQ_LEAN_TO", (13.2, 0, -2), 0))),
          "CQ_NETLOFT_A": ("NETLOFT", "SLATE", ((PIPE, (6, 26, -6), 0),)), "CQ_NETLOFT_B": ("NETLOFT", "COPPER", ((STACK, (6, 22, -7), 0), (FLAG, (-7.6, 20, 16.4), 0))),
          "CQ_FORGE_A": ("FORGE", "SLATE", (("CQ_SMITH_SIGN", (-9.6, 12.4, 14.6), 90),)), "CQ_FORGE_B": ("FORGE", "EMBER", ((FLAG, (-3.2, 13.6, 13), 0),)),
          "CQ_GLASS_A": ("GLASS", "COPPER", ((FLAG, (5, 15.4, 13), 0),)), "CQ_GLASS_B": ("GLASS", "EMBER", ((STACK, (12, 20, -5), 0),)),
          "CQ_BREW_A": ("BREW", "SLATE", ((STACK, (-12, 24, -6), 0),)), "CQ_BREW_B": ("BREW", "EMBER", ((PIPE, (-10, 27, -5), 0), ("CQ_TAVERN_SIGN", (3.6, 13, 17), 0))),
          "CQ_WEAVER_A": ("WEAVER", "EMBER", ((STACK, (11, 22, -4), 0),)), "CQ_WEAVER_B": ("WEAVER", "COPPER", ((PIPE, (-10, 26, -4), 0),)),
          "CQ_MANSION_A": ("MANSION", "COPPER", ((STACK, (-8, 34, -6), 0), (FLAG, (-3.6, 20.4, 12.6), 0))),
          "CQ_MANSION_B": ("MANSION", "SLATE", ((STACK, (7, 34, -7), 0), (PORCH, (-3.6, 0, 10.5), 0), (BOX, (0.4, 22.2, 14.2), 0), (BOX, (-7.4, 22.2, 14.2), 0))),
          "CQ_GUILDHALL_A": ("GUILDHALL", "COPPER", ())}
# Which lot gets what: smiths north, glass and money east, brewers and weavers south, fishers west, the poor along the south-east edge.
LOTS = ("MARKET", "CQ_WEAVER_A", "CQ_SHOP_CLOTH", "CQ_FORGE_B", "CQ_FORGE_A", "CQ_SHOP_FISH", "CQ_SHOP_ARMOUR", "CQ_MANSION_A", "CQ_SHOP_CURIOS", "CQ_NETLOFT_A", "CQ_WEAVER_B", "CQ_GUILDHALL_A",
        "CQ_NETLOFT_B", "CQ_SHOP_FOOD", "CQ_MANSION_B", "CQ_HOUSE_A", "CQ_GLASS_A", "TRAINING", "CQ_SHOP_TOOLS", "CQ_NETLOFT_A", "CQ_SHOP_WEAPONS", "CQ_WEAVER_A", "CQ_GLASS_B", "CQ_HOUSE_B",
        "CQ_NETLOFT_A", "CQ_BREW_A", "WELL", "CQ_HOUSE_C", "CQ_FORGE_A", "CQ_MANSION_A", "CQ_HOUSE_A", "CQ_HOUSE_C", "CQ_HOVEL_B", "CQ_HOUSE_B", "CQ_HOUSE_A", "CQ_HOUSE_B", "CQ_HOUSE_C",
        "FISHYARD", "CQ_HOUSE_A", "CQ_GREAT_STACK", "CQ_SHOP_POTIONS", "CQ_HOUSE_C", "CQ_EMBERWATCH", "CQ_HOUSE_A", "CQ_MANSION_B", "CQ_HOVEL_A", "GRAVES", "CQ_HOVEL_A", "CQ_BREW_B", "CQ_HOUSE_B",
        "PADDOCK", "CQ_HOVEL_A", "CQ_HOVEL_B", "CQ_BREW_A", "CQ_HOVEL_A")
SHOP_ROOFS = {"WEAPONS": "SLATE", "ARMOUR": "EMBER", "POTIONS": "COPPER", "FOOD": "EMBER", "CLOTH": "COPPER", "CURIOS": "SLATE", "TOOLS": "SLATE", "FISH": "COPPER"}
# Open lots: (mesh, across, towards the street, turn)
YARDS = {"MARKET": (("CQ_STALL_FISH", -4, 2, 0), ("CQ_NOTICE_BOARD", 9, 0, -20), ("CQ_CHEST", -11.6, -6, 40)),
         "TRAINING": (("CQ_DUMMY_POST", -10, 4, 20), ("CQ_DUMMY_POST", -3, 7, -10), ("CQ_DUMMY_POST", -7, -3, 5), ("CQ_TARGET_STAND", 6, -12, 0), ("CQ_TARGET_STAND", 13, -12, -8), ("CQ_WEAPON_RACK", -14.6, -9, 60),
                      ("CQ_WEAPON_RACK", -9, -13.4, 15), ("CQ_SCAFFOLD", 9, 2, 90), ("CQ_LOW_WALL", -12, 16, 0), ("CQ_LOW_WALL", 12, 16, 0), ("CQ_LOW_WALL", -18, 8, 90), ("CQ_LOW_WALL", 18, 8, 90), ("CQ_LOW_WALL", 18, -4, 90)),
         "WELL": (("CQ_PUMP", 0, 0, 0), ("CQ_PLINTH", 0, -13, 0), ("CQ_BENCH", -10, -4, 70), ("CQ_BENCH", 10, -4, -70), ("CQ_STREET_TREE", -13, 9, 0), ("CQ_STREET_TREE", 13, 9, 140), ("CQ_GARDEN_BED", -12, -14, 0), ("CQ_GARDEN_BED", 12, -14, 0)),
         "FISHYARD": (("CQ_FISH_RACK", -9, 6, 0), ("CQ_FISH_RACK", 8, 6, 8), ("CQ_FISH_RACK", -8, -4, -5), ("CQ_COOK_POT", 7, -4, 0), ("CQ_BENCH", 12, -8, -60), ("CQ_CARGO", -10, -13, 30), ("CQ_FENCE", 12, -16, 0), ("CQ_FENCE", 2, -16, 0)),
         "GRAVES": (("CQ_PLINTH", 0, -10, 0), ("CQ_STREET_TREE", 13, -11, 60), *(("CQ_GRAVE", -12 + 6 * k, -1 + 7 * j, 6 * (-1) ** k) for k in range(5) for j in range(2) if k != 2),
                    ("CQ_LOW_WALL", -11, 15.6, 0), ("CQ_LOW_WALL", 11, 15.6, 0), ("CQ_LOW_WALL", -17.6, 8, 90), ("CQ_LOW_WALL", 17.6, 8, 90)),
         "PADDOCK": (("CQ_LEAN_TO", -11, -12, 0), ("CQ_LEAN_TO", -2, -12.4, 0), ("CQ_WAGON", 9, -8, 90), *(("CQ_FENCE", x, 16, 0) for x in (-13, 13)), *(("CQ_FENCE", x, z, 90) for x in (-17.6, 17.6) for z in (10, 0)),
                     ("CQ_COOK_POT", -6, 3, 0), ("CQ_GARDEN_BED", 11, 6, 90))}


def roof_mesh(t, body, w, d, rise, tone):
    name = f"CQ_ROOF_{body}_{tone}"
    if name not in t.kit.meshes:
        t.mesh(name, swept(w, d, rise, TONES[tone], PLASTER_DARK, over=4.2 if body == "HOVEL" else 2.8, rows=4, lift=2.6 if body == "HOVEL" else 1.8, seed=len(name) + int(w)))
    return name


def foot(t, host, w, d, seed, fits, x=0, z=0, openings=(), run=None):
    """The host of a building: its stones in the ground and a slab under them, on which the land is levelled."""
    s = Quay()
    x0, x1 = run or (x - w / 2, x + w / 2)
    s.box(((x0 + x1) / 2, -2.3, z), (x1 - x0, 4, d), BASALT[2])
    with s.at(x, 0, z):
        for u, wide in openings:
            s.holes.append((np.array((u, 0.5, z + d / 2)), wide / 2 - 0.4, 3))
        s.footing(w, d, seed, 0.7, 1.9)
    t.mesh(host, s.finish(), seat="plot")
    for mesh, at, yaw in fits:
        t.kit.fit(host, mesh, at, yaw)


def build(t, host):
    """One house from its row in HOUSES."""
    body, tone, extras = HOUSES[host]
    _, (x, z, w, d), openings, (length, span, rise), at, yaw = BODIES[body]
    fits = [("CQ_" + body, (0, 0, 0), 0), (roof_mesh(t, body, length, span, rise, tone), at, yaw), *extras]
    foot(t, host, w, d, 200 + len(t.kit.meshes), fits, x, z, [(u - x, wide) for u, wide in openings], WIDEST.get(body))


class Room:
    """Remembers what ground is taken, as turned rectangles, so small things keep clear of it."""

    def __init__(self, t):
        self.t, self.rows, self.size = t, [], {}
        for p in t.kit.placements:
            if "of" not in p and p["mesh"] != "CQ_PAVING":
                self.take(p)

    def reach(self, mesh):
        """Ground a mesh and everything fitted to it covers, in its own axes."""
        if mesh not in self.size:
            v = np.array([(q.co.x, q.co.z, -q.co.y) for q in self.t.kit.meshes[mesh]["object"].data.vertices])
            v = v[v[:, 1] < 9] if (v[:, 1] < 9).any() else v
            boxes = [(*v.min(0)[[0, 2]], *v.max(0)[[0, 2]])]
            for part, at, yaw, k, *_ in self.t.kit.fitted.get(mesh, ()):
                if at[1] < 6:
                    a, b, c, d = self.reach(part)
                    q = np.array([turn((x * k, 0, z * k), yaw) + at for x in (a, c) for z in (b, d)])
                    boxes.append((*q.min(0)[[0, 2]], *q.max(0)[[0, 2]]))
            b = np.array(boxes)
            self.size[mesh] = (*b[:, :2].min(0), *b[:, 2:].max(0))
        return self.size[mesh]

    def take(self, p):
        a, b, c, d = np.array(self.reach(p["mesh"])) * p["scale"]
        mid = turn(((a + c) / 2, 0, (b + d) / 2), p["yaw"])
        self.rows.append((p["at"][0] - self.t.x + mid[0], p["at"][2] - self.t.z + mid[2], p["yaw"], (c - a) / 2, (d - b) / 2))

    def free(self, u, v, r):
        for x, z, yaw, w, d in self.rows:
            q = turn((u - x, 0, v - z), -yaw)
            if math.hypot(max(abs(q[0]) - w, 0), max(abs(q[2]) - d, 0)) < r:
                return False
        return True

    def put(self, mesh, u, v, yaw, scale=1.0, sink=0.1, force=False, margin=1.0):
        """Place something that is not a building, if there is room and it stands clear of every street."""
        a, b, c, d = np.array(self.reach(mesh)) * scale
        r = max(c - a, d - b) / 2
        mid = turn(((a + c) / 2, 0, (b + d) / 2), yaw)
        if not force:
            edge = min(self.t.road(u + turn((x, 0, z), yaw)[0], v + turn((x, 0, z), yaw)[2]) for x in (a, c) for z in (b, d))
            if edge < 0.6 or not self.free(u + mid[0], v + mid[2], min(r, 3.5) + margin):
                return False
        first = len(self.t.kit.placements)
        self.t.kit.place(mesh, self.t.x + u, self.t.z + v, yaw, sink=sink, scale=scale)
        self.take(self.t.kit.placements[first])
        return True


def grow_parts(t):
    """Meshes of the wider town."""
    stand_ins(t)
    furniture(t)
    ground(t.x, t.z)
    half = float(np.max(prop_tools._survey.segs[:, 6]))
    tall_parts(t, half)
    for body, (make, *_) in BODIES.items():
        raise_on(t, "CQ_" + body, make().finish())
    for host in HOUSES:
        build(t, host)
    for trade, roof in SHOP_ROOFS.items():
        shop(t, trade, roof)
    for trade in ("FISH", "POTIONS", "FOOD", "CURIOS"):
        stall(t, trade)
    for host, make, w, d, seed in (("CQ_EMBERWATCH", watchtower, 15, 15, 171), ("CQ_GREAT_STACK", great_stack, 26, 20, 172)):
        raise_on(t, host + "_BODY", make().finish())
        foot(t, host, w, d, seed, ((host + "_BODY", (0, 0, 0), 0),), openings=((0, 5),) if w < 20 else ((-7.4, 9), (7.4, 9)))
    raise_on(t, "CQ_TOWN_GATE", gate(half).finish(), "free")
    return half


def grow_town(t, half):
    """Fill the lots, close the roads with gates, then dress the streets."""
    kit, room = t.kit, Room(t)
    lots = prop_tools.lots("cinder_quay")
    assert len(lots) == len(LOTS), (len(lots), len(LOTS))
    r = np.random.default_rng(17)
    fronts = []
    for k, (lot, what) in enumerate(zip(lots, LOTS)):
        u, v, yaw = lot["x"] - t.x, lot["z"] - t.z, lot["yaw"]
        if what in YARDS:
            for mesh, x, z, a in YARDS[what]:
                p = turn((x, 0, z), yaw)
                room.put(mesh, u + p[0], v + p[2], yaw + a, force=True)
            continue
        a, b, c, d = room.reach(what)
        z = lot["deep"] / 2 - 1.5 - d if d - b < lot["deep"] - 2 else -(b + d) / 2
        p = turn((-(a + c) / 2, 0, z), yaw)
        if c - a > lot["wide"] + 1 or d - b > lot["deep"] + 1:
            print("LOT", k, what, "is", round(c - a), "by", round(d - b), "on", lot["wide"], lot["deep"])
        first = len(kit.placements)
        kit.place(what, t.x + u + p[0], t.z + v + p[2], yaw)
        room.take(kit.placements[first])
        fronts.append((u, v, yaw, lot, what, p))
    segs = prop_tools._survey.segs
    way = segs[segs[:, 6] > half - 0.5]
    for angle in (225, 135):  # the two great roads: where each crosses a ring about the town
        best = None
        for s_ in way:
            m = np.array(((s_[0] + s_[3]) / 2 - t.x, (s_[1] + s_[4]) / 2 - t.z))
            off = abs(math.hypot(*m) - 285) + (0 if (m[1] < 0) == (angle == 225) else 900)
            if best is None or off < best[0]:
                best = (off, m, math.degrees(math.atan2(s_[3] - s_[0], s_[4] - s_[1])))
        _, m, yaw = best
        ys = [ground(t.x + m[0] + q[0], t.z + m[1] + q[2]) for q in (turn((e * (half + 9.5), 0, 0), yaw) for e in (-1, 1))]
        first = len(kit.placements)
        kit.place("CQ_TOWN_GATE", t.x + m[0], t.z + m[1], yaw, y=sum(ys) / 2 - 0.4)
        a, b, c, d = room.reach("CQ_TOWN_GATE")
        for e in (-1, 1):
            q = turn((e * (half + 9.5), 0, 0), yaw)
            room.rows.append((m[0] + q[0], m[1] + q[2], yaw, 8, 8))
        print("GATE", np.round(m), round(yaw), "feet", np.round(ys, 1), kit.placements[first]["at"][1])
    # Fences and walls along the front of each lot, either side of the way in.
    for u, v, yaw, lot, what, p in fronts:
        if what.startswith("CQ_SHOP") or what in ("CQ_GUILDHALL_A", "CQ_GREAT_STACK"):
            continue
        kind = "CQ_LOW_WALL" if "MANSION" in what or "FORGE" in what or "GLASS" in what else "CQ_FENCE"
        for x in (-lot["wide"] / 2 + 5, lot["wide"] / 2 - 5):
            for z, a in ((lot["deep"] / 2 + 0.2, 0),):
                q = turn((x, 0, z), yaw)
                room.put(kind, u + q[0], v + q[2], yaw + a, margin=-1.5)
        for e in (-1, 1):
            q = turn((e * (lot["wide"] / 2 - 0.4), 0, -lot["deep"] / 2 + 6), yaw)
            room.put(kind, u + q[0], v + q[2], yaw + 90, margin=-1.5)
    # Beside the houses: beds, benches, logs, scaffolds, washing, chests.
    extras = ("CQ_GARDEN_BED", "CQ_BENCH", "CQ_CARGO", "CQ_WASHING_LINE", "CQ_SCAFFOLD", "CQ_CHEST", "CQ_GARDEN_BED", "CQ_WEAPON_RACK", "CQ_COOK_POT", "CQ_FISH_RACK")
    for k, (u, v, yaw, lot, what, p) in enumerate(fronts):
        done = 0
        for j in range(26):
            x, z = r.uniform(-0.46, 0.46) * lot["wide"], r.uniform(-0.46, 0.4) * lot["deep"]
            q = turn((x, 0, z), yaw)
            done += room.put(extras[(k * 3 + done) % len(extras)], u + q[0], v + q[2], yaw + (0, 90, 180, 270)[j % 4], margin=0.6)
            if done > 1:
                break
    # Lamps every fifty studs or so, alternating sides; trees, benches, wagons and signposts between them.
    plans = json.loads((ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8"))
    plan = next(q for q in plans if q["name"] == "Cinder Quay")
    lines = [(q["half"], np.array(q["points"]) - (t.x, t.z)) for q in plan["streets"]]
    for sign in (-1, 1):
        run = [((s_[0] + s_[3]) / 2 - t.x, (s_[1] + s_[4]) / 2 - t.z) for s_ in way]
        run = sorted((q for q in run if math.hypot(*q) < 330 and q[1] * sign > 0 and math.hypot(*q) > 50), key=lambda q: math.hypot(*q))
        lines.append((half, np.array(run)))
    lamps = others = 0
    between = ("CQ_STREET_TREE", "CQ_BENCH", "CQ_CARGO", "CQ_STREET_TREE", "CQ_SIGNPOST", "CQ_WAGON", "CQ_STREET_TREE", "CQ_GARDEN_BED")
    for half_, line in lines:
        if len(line) < 2:
            continue
        gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        for k, far in enumerate(np.arange(10, gone[-1], 26)):
            m = np.array([np.interp(far, gone, line[:, i]) for i in (0, 1)])
            ahead = np.array([np.interp(min(far + 6, gone[-1]), gone, line[:, i]) for i in (0, 1)]) - np.array([np.interp(max(far - 6, 0), gone, line[:, i]) for i in (0, 1)])
            ahead /= max(np.linalg.norm(ahead), 1e-6)
            side = np.array((-ahead[1], ahead[0])) * (1 if (k // 2) % 2 else -1)
            for turn_ in (1, -1):
                facing = math.degrees(math.atan2(-side[0] * turn_, -side[1] * turn_))
                if k % 2 == 0:
                    q = m + side * turn_ * (half_ + 3.0)
                    if room.put("CQ_STREET_LAMP", *q, facing, margin=0.4):
                        lamps += 1
                        break
                else:
                    mesh = between[others % len(between)]
                    a, b, c, d = room.reach(mesh)
                    q = m + side * turn_ * (half_ + 1.4 + (c - a if mesh == "CQ_WAGON" else d - b) / 2)
                    if room.put(mesh, *q, facing + (90 if mesh == "CQ_WAGON" else 0), margin=0.4):
                        others += 1
                        break
    print("GREW", len(fronts), "buildings", sum(w.startswith("CQ_SHOP") for w in LOTS), "shops", lamps, "lamps", others, "between them",
          sum(len(kit.meshes[p["mesh"]].get("slots", ())) for p in kit.placements), "slots")


def main():
    t = Town("A", "town_cinder_quay")
    small_parts(t)
    for name, make in (("CQ_TALL_HOUSE", tall_house), ("CQ_WAREHOUSE", warehouse), ("CQ_SMITHY", smithy), ("CQ_COTTAGE", cottage), ("CQ_TAVERN", tavern),
                       ("CQ_KILN_SHOP", kiln), ("CQ_CRANE_HOUSE", crane_house), ("CQ_GREAT_CRANE", crane), ("CQ_QUAY_WALL", quay_wall), ("CQ_LAMP", lamp),
                       ("CQ_CARGO", cargo), ("CQ_BOAT_CRADLE", cradle), ("CQ_PUMP", pump), ("CQ_BURNT_HOUSE", burnt_house), ("CQ_FIRE_CART", fire_cart),
                       ("CQ_WASHING_LINE", washing)):
        raise_on(t, name, make(), "free" if name in ("CQ_BOAT_CRADLE", "CQ_QUAY_WALL") else None)
    t.mesh("CQ_PAVING", square())
    half = grow_parts(t)
    print("TRIS", {k: m["triangles"] for k, m in t.kit.meshes.items()})
    t.put("CQ_PAVING", 0, 0, yaw=0, y=t.y, check=None)
    # Round the square, clockwise from the north
    t.put("CQ_TAVERN", 9, -75)
    t.put("CQ_TALL_HOUSE", 49, -60)
    t.put("CQ_KILN_SHOP", 78, -14)
    t.put("CQ_TALL_HOUSE", 68, 32)
    t.put("CQ_WAREHOUSE", 40, 72)
    t.put("CQ_COTTAGE", -11, 82)
    # Along the roads
    t.put("CQ_SMITHY", -33, -119, face=(-86, -112))
    t.put("CQ_BURNT_HOUSE", -101, -59, face=(-70, -92))
    t.put("CQ_TALL_HOUSE", -49, 104, face=(-83, 76))
    t.put("CQ_COTTAGE", -115, 47, face=(-83, 76))
    t.put("CQ_WASHING_LINE", -11, 104, yaw=8, check=None)
    t.put("CQ_GREAT_CRANE", -124, -4, yaw=62)
    # The quay: boats ashore, cargo and a parapet along the cliff
    t.put("CQ_BOAT_CRADLE", -80, -28, yaw=20, check=False)
    t.put("CQ_BOAT_CRADLE", -84, 22, yaw=-28, check=False)
    for v, yaw in ((-54, 80), (-35, 80), (22, 100)):
        u = next(u for u in range(-100, -170, -1) if ground(t.x + u, t.z + v) < t.y - 2.5) + 3
        t.put("CQ_QUAY_WALL", u, v, yaw=yaw, y=t.y, check=None)
    for u, v, yaw in ((-106, -22, 10), (-108, 22, 60), (-64, -6, 130), (56, 53, 200), (28, -58, 20), (-22, -98, 75), (-61, 88, 230), (62, -36, 100), (14, 92, 40)):
        t.put("CQ_CARGO", u, v, yaw=yaw, check=False)
    t.put("CQ_PUMP", 27, 27, check=False)
    t.put("CQ_FIRE_CART", 40, 36, yaw=140, check=False)
    t.put("CQ_FIRE_CART", -79, -57, yaw=200, check=False)
    for trade, u, v in (("POTIONS", 40, 6), ("CURIOS", 20, -39), ("FOOD", 8, 45)):
        t.put("CQ_STALL_" + trade, u, v, check=False)
    for u, v in ((-15, -48), (-49, -8), (-46, 14), (-10, 47), (34, -32), (47, 20), (-59, -115), (-96, -90), (-52, 82), (-100, 63), (-108, 2)):
        t.put("CQ_LAMP", u, v, check=False)
    grow_town(t, half)
    t.view("wide", (330, 330, 330), (0, 0, 0))
    t.view("wide_w", (-400, 300, -260), (0, 0, 0))
    t.view("above", (110, 190, 200), (-20, 0, 0))
    t.view("road_north", (-128, -176, 7), (-20, -20, 14))
    t.view("square_west", (30, 6, 7), (-110, 0, 40))
    t.view("square_east", (-30, 8, 7), (78, -10, 18))
    t.view("road_south", (-140, 130, 7), (-20, 0, 18))
    t.view("shop", (34, -6, 7), (78, -14, 16))
    t.view("quay", (-56, 4, 8), (-124, -4, 22))
    t.view("burnt", (-62, -84, 8), (-101, -57, 8))
    t.view("warehouse", (-8, 40, 9), (44, 76, 16))
    t.view("back", (120, 78, 40), (44, 30, 16))
    # Close, at eye height
    t.view("c_smithy", (-66, -112, 5.5), (-38, -124, 6))
    t.view("c_cottage", (-86, 62, 5.5), (-113, 50, 8))
    t.view("c_cottage_low", (-158, 82, 24), (-117, 47, 4))
    t.view("c_washing", (20, 122, 9), (-11, 98, 5))
    t.view("c_kiln_back", (150, -30, 16), (92, -8, 6))
    t.view("c_ware_back", (96, 128, 16), (50, 78, 6))
    t.view("c_burnt_low", (-138, -92, 26), (-103, -58, 2))
    t.view("c_burnt_in", (-86, -72, 5.5), (-104, -57, 3))
    t.view("c_house_low", (-22, 146, 24), (-49, 104, 6))
    t.view("c_crane", (-104, 20, 5.5), (-126, -8, 10))
    t.view("c_crane_sea", (-176, -60, 90), (-124, -4, 14))
    t.view("c_tavern", (-2, -46, 5.5), (4, -76, 7))
    t.view("c_pump", (14, 34, 5.5), (28, 27, 4))
    t.view("c_kiln_mouth", (92, -44, 5.5), (88, -20, 6))
    t.view("c_warehouse", (22, 50, 5.5), (42, 72, 6))
    t.view("far", (-620, 300, 160), (0, 0, 30))
    t.kit.finish()


if __name__ == "__main__":
    main()
