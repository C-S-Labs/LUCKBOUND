"""Tideharbor, Azure Coast: a white and coral fishing port on the headland, roofed with its own old boats.

The Beacon Mast is the skyline: a galleon's mainmast on a stone drum, still under sail, with a fire in the crow's nest. The shop
is the Salvage Yard, the stern of a stranded ship with her bow out over the cliff. Build, Town and paving come from
town_cinder_quay.py; Port adds this coast's joinery and is also used by landmark_far_lantern.py.

Everything that moves or burns is a loose part: PARTS lists them, Port.loose() hangs one on a building. Each has its origin at the
point it turns about. A part hung on a moving part (a flame in a swinging lantern, a gull's wings) should ride with it.
"""
import json, math, pathlib, sys
import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import prop_tools  # noqa: E402
from prop_tools import lots, turn  # noqa: E402
from town_cinder_quay import Build, Town, paving  # noqa: E402

WHITE, SHELL, STONE, STONE_DARK, CORAL, CORAL_DARK, CORAL_LIGHT = 0xCBBE9F, 0xB3A688, 0x9C9785, 0x76766C, 0xB65C43, 0x9E4D39, 0xC46F52
NAVY, BLUE, TEAL, TEAL_DARK, SEA = 0x33495E, 0x4B738C, 0x4C877F, 0x40736D, 0x54808C
WOOD, WOOD_PALE, WOOD_DARK, ROPE, GOLD, GLOW, DARK = 0x7A5539, 0xA8835A, 0x4F382B, 0xBFA571, 0xBD8D3E, 0xF2B653, 0x2A3440
ICE, SILVER, LEAF, FIRE, FIRE_DEEP = 0xA3B5B2, 0x8FA3AB, 0x64904C, 0xFFC24E, 0xF0803A
STONES, TILES, SLATES, TEALS, DECK = (STONE, 0x8E8A79, 0xA8A28D, STONE_DARK), (CORAL, CORAL_DARK, CORAL_LIGHT, CORAL), (DARK, 0x36424F, 0x303B47), (TEAL, TEAL_DARK, 0x56918A), (WOOD_PALE, 0x9A7650, 0xB38F66)


class Port(Build):
    """Build with lapped tiles, boarded walls, planked boats and loose parts."""

    def __init__(self):
        super().__init__()
        self.riders, self.panes, self.rng = [], None, np.random.default_rng(7)

    def loose(self, part, at=(0, 0, 0), yaw=0, scale=1.0):
        """Hang one of PARTS here."""
        o, a = self.frame
        self.riders.append((part, tuple(turn(at, a) + o), a + yaw, scale))
        return self

    # ------------------------------------------------ joinery
    def door(self, leaf, frame, step=None, h=8.0):
        """Doorway on the wall plane z = 0 with its own leaf: a TH_DOOR_ part hinged on the left."""
        w = 5
        self.box((0, h / 2, 0.06), (w + 0.4, h, 0.3), 0x1F2830)
        for e in (-1, 1):
            self.box((e * (w / 2 + 0.5), h / 2, 0.45), (1, h, 1.3), frame).box((e * (w / 2 + 0.5), 0.5, 0.5), (1.4, 1.1, 1.6), frame)
        self.box((0, h + 0.55, 0.5), (w + 2.8, 1.1, 1.6), frame).box((0, h + 1.3, 0.7), (w + 3.8, 0.45, 2.2), frame)
        self.loose(f"TH_DOOR_{leaf}", (-w / 2, 0.05, 0.3), scale=h / 8)
        if step is not None:
            self.box((0, 0.05, 1.7), (w + 2.6, 0.9, 3.2), step).box((0.3, -0.7, 3.3), (w + 4.2, 0.9, 3.4), step, yaw=2)
        return self

    def window(self, w, h, frame, lit=False, shutter=None, sill=True, hood=True):
        """Centred on the frame's origin, on the wall plane z = 0. A lit one puts its glass in the _PANES_GLOW part."""
        if lit:
            self.panes = self.panes or Port()
            self.panes.frame = self.frame
            self.panes.box((0, 0, 0.18), (w, h, 0.26), GLOW)
            self.box((0, 0, 0.0), (w, h, 0.16), WOOD_DARK)
        else:
            self.box((0, 0, 0.16), (w, h, 0.3), SEA)
        for e in (-1, 1):
            self.box((e * (w / 2 + 0.3), 0, 0.28), (0.6, h + 1.2, 0.8), frame)
        self.box((0, h / 2 + 0.3, 0.28), (w, 0.6, 0.76), frame).box((0, -h / 2 - 0.3, 0.28), (w, 0.6, 0.76), frame)
        self.box((0, 0, 0.4), (0.3, h, 0.34), frame).box((0, h * 0.14, 0.38), (w, 0.3, 0.34), frame)
        if hood:
            self.box((0, h / 2 + 0.85, 0.45), (w + 1.9, 0.5, 1.2), frame)
        if sill:
            self.box((0, -h / 2 - 0.85, 0.65), (w + 2, 0.55, 1.7), frame)
        if shutter is not None:
            for e in (-1, 1):
                with self.at(e * (w * 0.75 + 0.75), 0, 0.12):
                    self.box((0, 0, 0.1), (w / 2, h + 0.5, 0.34), shutter)
                    for y in (-0.33, 0.33):
                        self.box((0, y * h, 0.32), (w / 2 - 0.1, 0.6, 0.34), DARK)
        return self

    def flowers(self, w, colors, seed=1):
        """Planted box under a window."""
        r = np.random.default_rng(seed)
        self.box((0, 0, 0.9), (w, 1.2, 1.5), WOOD_PALE).box((0, 0.5, 0.9), (w + 0.3, 0.3, 1.8), WOOD)
        for k in range(int(w / 1.4)):
            x = -w / 2 + 0.8 + k * 1.4
            self.rock((x, 1.0, 0.9 + r.uniform(-0.2, 0.3)), (2.0, 1.7, 1.6), (LEAF, 0x577F45)[k % 2], int(seed * 9 + k), 7)
            self.rock((x + 0.3, 1.8 + r.uniform(-0.3, 0.2), 1.3), (0.95, 0.85, 0.95), colors[k % len(colors)], int(seed * 7 + k), 5)
        return self

    def boards(self, w, h, d, colors, y=0, step=1.7, trim=WHITE):
        """Lapped boarding: each course is a shallow taper, so its lower edge throws a shadow."""
        n = max(1, round(h / step))
        for k in range(n):
            t = h / n
            self.box((0, y + (k + 0.5) * t, 0), (w + 0.55, t, d + 0.55), colors[int(self.rng.integers(len(colors)))], top=1 - 0.55 / max(w, d))
        for x in (-1, 1):
            for z in (-1, 1):
                self.box((x * w / 2, y + h / 2, z * d / 2), (1.5, h + 0.1, 1.5), trim)
        return self

    def course(self, w, d, y, h, colors=STONES, size=3.2, proud=0.45):
        """One ring of dressed stones round a w by d block."""
        for yaw, run, deep in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
            n = max(2, round(run / size))
            cut = (np.arange(n + 1) + np.r_[0, self.rng.uniform(-0.24, 0.24, n - 1), 0]) / n * (run + proud) - (run + proud) / 2
            with self.at(yaw=yaw):
                for a, b in zip(cut, cut[1:]):
                    out = proud * self.rng.uniform(0.6, 1.2)
                    self.box(((a + b) / 2, y + h / 2, deep / 2 - 0.5 + out / 2), (b - a - 0.12, h - 0.12, 1 + out), colors[int(self.rng.integers(len(colors)))])
        return self

    def base(self, w, d, h=1.6, deep=4):
        """Low rubble footing over a buried skirt: small stones above, larger uneven ones bedded in the ground."""
        self.box((0, h / 2 - deep / 2, 0), (w + 1.4, h + deep - 0.1, d + 1.4), STONE_DARK)
        self.course(w + 1.7, d + 1.7, -0.7, h + 0.6, size=4.6, proud=0.9)
        return self.box((0, h, 0), (w + 2.6, 0.4, d + 2.6), SHELL)

    def quoins(self, w, h, d, y=0, colors=STONES, step=2.5):
        """Corner stones, long and short in turn."""
        for x in (-1, 1):
            for z in (-1, 1):
                for k in range(int(h / step)):
                    a, b = (2.9, 1.7) if (k + (x > 0) + (z > 0)) % 2 else (1.7, 2.9)
                    self.box((x * (w / 2 - a / 2 + 0.22), y + (k + 0.5) * step, z * (d / 2 - b / 2 + 0.22)), (a, step - 0.14, b), colors[int(self.rng.integers(len(colors)))])
        return self

    def tiles(self, a, b, c, d, rows, size, colors, thick=0.5, ragged=0.3):
        """Lapped tiles on the slope from the eave a-b, left to right seen from outside, up to d-c."""
        a, b, c, d, r = *(np.array(p, float) for p in (a, b, c, d)), self.rng
        n = np.cross(b - a, d - a)
        n /= np.linalg.norm(n)
        for k in range(rows):
            lo, hi = k / rows, min(1, (k + 1.18) / rows)
            p, q, s, t = a + (d - a) * lo, b + (c - b) * lo, a + (d - a) * hi, b + (c - b) * hi
            m = max(1, round(np.linalg.norm(q - p) / size))
            cut = (np.arange(m + 1) + np.r_[0, r.uniform(-0.2, 0.2, m - 1), 0]) / m if m > 1 else np.array([0, 1])
            for u, v in zip(cut, cut[1:]):
                slip, up = (p - s) / max(np.linalg.norm(p - s), 1e-6) * r.uniform(-ragged * 0.3, ragged), thick * r.uniform(0.75, 1.3)
                low, top = (p + (q - p) * u + slip, p + (q - p) * v + slip), (s + (t - s) * u, s + (t - s) * v)
                self.hull([e + n * f for e in low for f in (-0.15, up)] + [e + n * f for e in top for f in (-0.15, 0.1)], colors[int(r.integers(len(colors)))])
        return self

    def roof(self, w, d, rise, colors, wall, trim, over=1.8, ends=1.6, courses=5, size=2.7, y=0, tails=True):
        """Pitched roof, ridge along X, on walls w by d. wall fills the gable ends."""
        half, slope, x = d / 2 + over, rise / (d / 2), w / 2 + ends
        eave = y + rise - slope * half
        self.hull([(e * (w / 2 - 0.05), y + h, z) for e in (-1, 1) for h, z in ((-0.4, -d / 2 + 0.05), (-0.4, d / 2 - 0.05), (rise - 0.2, 0))], wall)
        for side in (-1, 1):
            self.hull([(e * (x - 0.1), v + up, side * z) for e in (-1, 1) for v, z in ((y + rise, 0), (eave, half)) for up in (-0.5, 0.05)], WOOD_DARK)
            self.tiles((-side * x, eave, side * half), (side * x, eave, side * half), (side * x, y + rise, 0), (-side * x, y + rise, 0), courses, size, colors)
            for e in (-1, 1):  # barge boards
                self.hull([(e * x + q, y + rise - slope * z + up, side * z) for q in (-0.3, 0.45) for z in (0, half + 0.35) for up in (-1.1, 0.75)], trim)
            if tails:
                for k in range(int(w / 3.4)):  # rafter ends
                    self.box((-w / 2 + 1.7 + k * 3.4, eave + slope * 0.9 - 0.75, side * (half - 0.9)), (0.55, 0.8, 2), WOOD_DARK)
        n = max(2, round(2 * x / 2.4))
        for k in range(n):  # ridge tiles
            u = -x + 2 * x * k / n
            self.beam((u - 0.15, y + rise + 0.25, 0), (u + 2 * x / n + 0.1, y + rise + 0.42, 0), 1.5, colors[k % len(colors)], 6)
        return self

    def hip(self, w, d, rise, colors, trim, over=2.0, top=0.35, y=0, rows=5, size=3.0):
        """Four-sided tiled roof, flat-topped when top is above 0."""
        a, b = w / 2 + over, d / 2 + over
        self.hull([(e * a * k, y + h, f * b * k) for k, h in ((1, 0), (top, rise)) for e in (-1, 1) for f in (-1, 1)], colors[0])
        self.box((0, y - 0.25, 0), (2 * a - 0.2, 0.5, 2 * b - 0.2), WOOD_DARK)
        for e in (-1, 1):
            self.box((0, y - 0.35, e * b), (2 * a + 0.5, 0.9, 0.5), trim).box((e * a, y - 0.35, 0), (0.5, 0.9, 2 * b - 0.4), trim)
        ring = [(-a, b), (a, b), (a, -b), (-a, -b)]
        for (x, z), (u, v) in zip(ring, ring[1:] + ring[:1]):
            self.tiles((x, y, z), (u, y, v), (u * top, y + rise, v * top), (x * top, y + rise, z * top), rows, size, colors)
            self.beam((x * 1.015, y + 0.35, z * 1.015), (x * top, y + rise + 0.3, z * top), 1.1, colors[1], 6)
        return self

    def chimney(self, x, z, y0, y1, w=3.4, pots=1):
        """Stone stack with a pot on it for each fire below."""
        n = max(2, round((y1 - y0) / 1.5))
        for k in range(n):
            t = (y1 - y0) / n
            self.box((x, y0 + (k + 0.5) * t, z), (w - 0.25 * (k % 2), t, w - 0.25 * ((k + 1) % 2)), STONES[int(self.rng.integers(4))], yaw=(k % 3 - 1) * 1.5)
        self.box((x, y1 + 0.3, z), (w + 0.9, 0.7, w + 0.9), STONE_DARK).box((x, y1 + 0.85, z), (w + 0.2, 0.5, w + 0.2), STONE)
        for k in range(pots):
            self.loose("TH_CHIMNEY_POT", (x + (k - (pots - 1) / 2) * 1.8, y1 + 1.05, z))
        return self

    # ------------------------------------------------ rope, cloth, boats
    def rope(self, a, b, sag=0.0, thick=0.25, n=4, color=ROPE, sides=3):
        a, b = np.array(a, float), np.array(b, float)
        pts = [a + (b - a) * t - (0, sag * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, n + 1)]
        for p, q in zip(pts, pts[1:]):
            self.beam(p, q, thick, color, sides)
        return self

    def net(self, p, cols, rows, thick=0.14, color=ROPE):
        """Square-meshed net over the surface p(u, v), with a stouter rope round its edge."""
        at = [[np.array(p(i / cols, j / rows), float) for i in range(cols + 1)] for j in range(rows + 1)]
        for j in range(rows + 1):
            for i in range(cols):
                self.beam(at[j][i], at[j][i + 1], thick * (2 if j in (0, rows) else 1), color, 3)
        for i in range(cols + 1):
            for j in range(rows):
                self.beam(at[j][i], at[j + 1][i], thick * (2 if i in (0, cols) else 1), color, 3)
        return self

    def sheet(self, p, cols, rows, color, thick=(0, 0, 0.22)):
        """Closed cloth: p(u, v) is one face, color(i, j) the colour of each square."""
        pts = [np.array(p(i / cols, j / rows), float) + np.array(thick) * k for k in (0, 1) for j in range(rows + 1) for i in range(cols + 1)]
        n, m, faces, shades = (rows + 1) * (cols + 1), cols + 1, [], []
        for j in range(rows):
            for i in range(cols):
                a = j * m + i
                faces += [[k + a, k + a + 1, k + a + m + 1, k + a + m] for k in (0, n)]
                shades += [color(i, j)] * 2
        rim = [*range(m), *(j * m + cols for j in range(1, rows + 1)), *(rows * m + i for i in reversed(range(cols))), *(j * m for j in reversed(range(1, rows)))]
        faces += [[a, b, b + n, a + n] for a, b in zip(rim, rim[1:] + rim[:1])]
        return self.solid(pts, faces, shades + [color(0, 0)] * len(rim))

    @staticmethod
    def lines(length, beam, depth, rise=1.5, stern=0.6):
        """A hull's shape: section(t, q) is a point on its skin, t from stern 0 to bow 1, q from keel 0 to gunwale 1."""
        def section(t, q):
            fat = min(1, stern + (1 - stern) * math.sin(min(1, t * 2.2) * math.pi / 2)) * (1 - max(0, (t - 0.5) / 0.5) ** 2.3 * 0.97)
            sheer, keel = depth * (1 + (rise - 1) * abs(t - 0.4) ** 2 * 2.6), depth * max(0, (t - 0.78) / 0.22) ** 2 * 0.5
            a = q * math.pi / 2
            return (t - 0.5) * length, keel + (sheer - keel) * (1 - math.cos(a)) ** (1.05 - 0.3 * max(0, t - 0.6)), beam / 2 * fat * math.sin(a) ** 0.85
        return section

    def clinker(self, length, beam, depth, colors, inside, strakes=6, rows=12, rise=1.5, stern=0.6, thick=0.5, lap=0.16, rail=None, flip=False, at=(0, 0, 0)):
        """Hull of lapped planks, bow at +X, keel at y = 0; flip turns it over, gunwale at y = 0. colors run from gunwale to keel."""
        sec = self.lines(length, beam, depth, rise, stern)
        place = lambda p: tuple(np.array((p[0], depth - p[1] if flip else p[1], p[2])) + at)  # noqa: E731
        rings, tones, deep = [], [], 4
        for t in np.linspace(0, 1, rows + 1):
            side = []
            for k in range(strakes):
                (x, y, z), (_, v, w) = sec(t, k / strakes), sec(t, (k + 1) / strakes)
                side += [(x, y - lap * 0.5, z + lap), (x, v, w)]
            keep, top = max(0.03, 1 - thick / max(side[-1][2], 0.6)), side[-1][1]
            floor = [(x * (1 - 1.6 * thick / length), top - (top - y) * (1 - thick / depth), z * keep) for x, y, z in (sec(t, q) for q in np.linspace(1, 0, deep + 1))]
            rings.append(side[::-1] + [(x, y, -z) for x, y, z in side] + [(x, y, -z) for x, y, z in floor[:-1]] + floor[::-1])
        for k in range(strakes):
            tones += [colors[min(len(colors) - 1, (strakes - 1 - k) * len(colors) // strakes)], WOOD_DARK]
        tones = tones[:-1]
        tones = tones[::-1] + [colors[-1]] + tones + [inside] * (2 * deep + 2)
        n, pts = len(rings[0]), [place(p) for r in rings for p in r]
        faces = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(rows) for j in range(n)]
        self.solid(pts, faces + [list(range(n)), list(range(rows * n, rows * n + n))], [tones[j] for _ in range(rows) for j in range(n)] + [colors[0]] * 2)
        # Transom, keel and stem, rubbing strake.
        self.hull([place((x - e, y, s * z)) for x, y, z in (sec(0, q) for q in (0, 0.3, 0.55, 0.8, 1)) for s in (-1, 1) for e in (-0.12, 1.0)], colors[0])
        w, keel = max(0.35, beam * 0.03), [sec(t, 0)[:2] for t in np.linspace(0, 1, rows + 1)]
        keel = [(x, y - w * 0.9) for x, y in keel] + [(sec(1, 1)[0] + w * 0.2, sec(1, 1)[1] + w * 0.6)]
        for (x, y), (u, v) in zip(keel, keel[1:]):
            self.hull([place((p + ((e - 0.6) * w * 1.7 if x > length * 0.4 else 0), q + e * w * 1.6, s * w / 2)) for p, q in ((x, y), (u, v)) for e in (0, 1) for s in (-1, 1)], WOOD_DARK)
        if rail is not None:
            edge = [sec(t, 1) for t in np.linspace(0, 1, rows + 1)]
            for s in (-1, 1):
                for (x, y, z), (u, v, q) in zip(edge, edge[1:]):
                    self.beam(place((x, y - 0.1, s * (z + 0.1))), place((u, v - 0.1, s * (q + 0.1))), w * 1.5, rail)
        return self

    def barrel(self, at, r, h, wood, hoop, sides=12):
        """Stave cask, banded."""
        return self.lathe([(r * q, h * y) for q, y in ((0.82, 0), (0.94, 0.14), (0.98, 0.15), (1.0, 0.26), (0.98, 0.27), (1.02, 0.7), (1.02, 0.71), (0.96, 0.84), (0.92, 0.85), (0.8, 1), (0.66, 1), (0.64, 0.95))],
                          (wood, hoop, hoop, wood, wood, wood, hoop, hoop, wood, wood, WOOD_DARK), min(sides, 10), at)

    def crate(self, at, s, wood, trim, yaw=0, fill=None):
        """Slatted box; fill heaps something in it."""
        with self.at(*at, yaw):
            self.box((0, s * 0.42, 0), (s * 0.86, s * 0.8, s * 0.86), 0x3A2C22)
            for e in (-1, 1):
                for k in range(2):
                    y = s * (0.21 + 0.42 * k)
                    self.box((0, y, e * s * 0.46), (s, s * 0.34, s * 0.07), wood).box((e * s * 0.46, y, 0), (s * 0.07, s * 0.34, s * 0.94), wood)
                for f in (-1, 1):
                    self.box((e * s * 0.4, s * 0.45, f * s * 0.4), (s * 0.13, s * 0.92, s * 0.13), trim)
            if fill is not None:
                for k in range(7):
                    self.rock((s * 0.27 * math.cos(k * 1.05) * (k > 0), s * 0.84, s * 0.27 * math.sin(k * 1.05) * (k > 0)), (s * 0.42, s * 0.3, s * 0.42), fill, k, 9)
        return self

    def coil(self, x, y, z, r=1.4, turns=3):
        for k in range(turns):
            self.ring((x + 0.1 * (k % 2), y + 0.25 + 0.42 * k, z), r - 0.12 * k, 0.5, ROPE, 7)
        return self

    def fish(self, at, size, color, yaw=0, belly=ICE):
        """Lying on its side, nose at -X."""
        with self.at(*at, yaw):
            body = [(-1, 0.02), (-0.62, 0.24), (-0.1, 0.34), (0.35, 0.2), (0.62, 0.08)]
            self.hull([(x * size, 0.12 * size * s, y * size * f) for x, y in body for f in (-1, 1) for s in ((0,) if abs(x) == 1 else (-0.6, 0.8))], color)
            self.hull([(x * size, 0.1 * size, z * size) for x, z in ((-0.55, 0.16), (0.3, 0.2), (-0.1, 0.4))] + [(-0.1 * size, 0, 0.36 * size)], belly)
            self.hull([(x * size, y * size, z * size) for x, z in ((0.55, 0), (1, 0.32), (0.86, 0), (1, -0.32)) for y in (-0.02, 0.07)], color)
            self.box((-0.68 * size, 0.1 * size, -0.05 * size), (0.12 * size, 0.08 * size, 0.12 * size), DARK)
        return self


def add(kit, name, shape, mesh=None, emit=None, **kw):
    """One mesh and everything hung on it. Loose parts are made the first time something carries them."""
    (mesh or kit.mesh)(name, shape, **kw)
    for part, at, yaw, scale in getattr(shape, "riders", ()):
        mine = getattr(kit, "names", {}).get(part, part)  # another set gives its own names to the parts it borrows
        if mine not in kit.meshes:
            make, options = PARTS[part]
            add(kit, mine, make(), **options)
        kit.fit(name, mine, tuple(float(v) for v in at), yaw, scale)
    if getattr(shape, "panes", None):
        kit.mesh(f"{name}_PANES_GLOW", shape.panes, solid=False, effect="Lamp", emit=emit)
        kit.fit(name, f"{name}_PANES_GLOW")


# ---------------------------------------------------------------- loose parts: origin at the hinge, hook or axle
def leaf(color, pale=False):
    """Door five wide and eight high, hinged on the left at x = 0."""
    s = Port()
    for k in range(5):
        s.box((0.5 + k, 3.95, 0.24 + 0.05 * (k % 2)), (0.94, 7.8, 0.4), color)
    for y in (1.2, 6.6):
        s.box((2.5, y, 0.52), (4.7, 0.65, 0.26), color)
        s.box((1.4, y, 0.7), (2.8, 0.26, 0.18), DARK).hull([(2.7, y - 0.13, z) for z in (0.61, 0.79)] + [(2.7, y + 0.13, z) for z in (0.61, 0.79)] + [(3.4, y, 0.7)], DARK)
        s.beam((0.05, y - 0.4, 0.5), (0.05, y + 0.4, 0.5), 0.36, DARK, 6)
    s.beam((0.7, 1.6, 0.55), (4.3, 6.2, 0.55), 0.4, color)
    s.box((4.35, 4, 0.56), (0.5, 1.3, 0.22), GOLD).ring((4.35, 3.75, 0.8), 0.34, 0.15, GOLD, 8, "z")
    return s


def hatch():
    """Loft door: a pair of tarred leaves would open outward; one leaf, hinged on the left."""
    s = Port()
    for k in range(3):
        s.box((0.4 + 0.8 * k, 3, 0.2), (0.75, 6, 0.35), DECK[k])
    for y in (1, 5):
        s.box((1.2, y, 0.46), (2.3, 0.5, 0.22), WOOD).box((0.8, y, 0.6), (1.5, 0.22, 0.14), DARK)
    return s


def pot():
    s = Port()
    s.lathe([(0.75, 0), (0.62, 0.5), (0.72, 1.7), (0.95, 1.8), (0.95, 2.2), (0.6, 2.2), (0.55, 1.6)], (CORAL_DARK, CORAL, CORAL_LIGHT, CORAL_LIGHT, CORAL_DARK, 0x2B2522), 12)
    return s


def flame_glass(r=1.0, h=2.1):
    """The lit heart of a lamp, standing on its origin."""
    s = Port()
    return s.lathe([(r * 0.6, 0), (r, h * 0.2), (r, h * 0.7), (r * 0.45, h)], GLOW, 10)


def lantern():
    """Hanging lantern, hook at the origin."""
    s = Port()
    s.rope((0, 0.1, 0), (0, -1.2, 0), 0, 0.2, 1, DARK, 4).ring((0, -1.4, 0), 0.32, 0.14, DARK, 8, "z")
    s.lathe([(1.15, -2.3), (0.95, -2.0), (0.4, -1.65), (0.2, -1.6)], (DARK, GOLD, DARK), 10)
    s.lathe([(0.75, -4.7), (1.05, -4.5), (1.05, -4.25), (0.5, -4.2)], (DARK, GOLD, DARK), 10)
    for k in range(6):
        a = k * math.pi / 3
        s.beam((math.cos(a) * 0.95, -4.3, math.sin(a) * 0.95), (math.cos(a) * 0.95, -2.2, math.sin(a) * 0.95), 0.18, WOOD_DARK, 3)
    return s.loose("TH_LANTERN_LIGHT_GLOW", (0, -4.2, 0), scale=0.75)


def flames(size, tongues=5, seed=1, colors=(FIRE_DEEP, FIRE_DEEP, FIRE)):
    """Fire standing on its origin: a tall middle tongue, lower ones leaning out round it."""
    s, r = Port(), np.random.default_rng(seed)
    for k in range(tongues + 1):
        a, d = 2.4 * k, 0 if k == 0 else size * 0.24
        h, w = size * (1.0 if k == 0 else r.uniform(0.5, 0.75)), size * (0.23 if k == 0 else 0.15)
        x, z = math.cos(a) * d, math.sin(a) * d
        rows = [(0.55, 0), (1, 0.18), (0.82, 0.42), (0.42, 0.72), (0.04, 1)]
        n, pts, faces = 7, [], []
        for i, (q, y) in enumerate(rows):
            bend = math.sin(y * 4 + k) * size * 0.05
            pts += [(x * (1 + y * 0.3) + bend + math.cos(t + i * 0.3) * w * q, y * h, z * (1 + y * 0.3) + bend * 0.6 + math.sin(t + i * 0.3) * w * q) for t in np.arange(n) * 2 * math.pi / n]
        for i in range(len(rows) - 1):
            faces += [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n)]
        s.solid(pts, faces + [list(range(n)), list(range(4 * n, 5 * n))], colors[k % len(colors)])
    return s


def coals(r):
    s = Port()
    for k in range(11):
        a, d = k * 2.4, r * math.sqrt(k / 11)
        s.rock((math.cos(a) * d, 0.2, math.sin(a) * d), (r * 0.6, r * 0.42, r * 0.6), (FIRE_DEEP, 0xD9582C, FIRE)[k % 3], k, 9)
    return s


def gull_body():
    """In flight, nose at +X as the game's Bird motion wants; the wings hang on it."""
    s = Port()
    grey, pale = 0x9AA2A4, 0xC6C3B6
    s.solid([(x, y + math.sin(a) * r * 0.85, math.cos(a) * r) for x, y, r in ((-1.7, 0.1, 0.18), (-0.8, 0, 0.48), (0.3, 0, 0.55), (1.0, 0.18, 0.36), (1.45, 0.3, 0.34), (1.8, 0.28, 0.12)) for a in np.arange(8) * math.pi / 4],
            [[i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j] for i in range(5) for j in range(8)] + [list(range(8)), list(range(40, 48))], pale)
    s.hull([(x, y, z) for x, z in ((-1.5, 0.2), (-2.6, 0.55), (-1.5, -0.2), (-2.6, -0.55)) for y in (0.08, 0.18)], grey)
    s.hull([(1.75, 0.36, 0.08), (1.75, 0.36, -0.08), (1.75, 0.18, 0), (2.25, 0.2, 0)], 0xC9923A)
    for e in (-1, 1):
        s.box((1.58, 0.42, e * 0.24), (0.12, 0.12, 0.1), DARK)
    s.loose("TH_GULL_WING_R", (0.25, 0.22, 0.42)).loose("TH_GULL_WING_L", (0.25, 0.22, -0.42))
    return s


def gull_wing(e):
    """Shoulder at the origin, reaching along e * Z."""
    s, rows = Port(), ((0, 0, -0.75, 0.6), (1.3, 0.5, -0.65, 0.75), (2.7, 0.35, -0.75, 0.3), (3.6, 0.1, -1.0, -0.35))
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        s.hull([(x, y + t, e * z) for z, y, x0, x1 in (a, b) for x in (x0, x1) for t in ((0, 0.1) if x < x1 else (0, 0.18))], (0x9AA2A4, 0x8D9698, 0x33383C)[k])
    return s


def gull_perched():
    s = Port()
    grey, pale = 0x9AA2A4, 0xC6C3B6
    s.rock((0, 1.15, 0), (1.9, 1.0, 1.0), pale, 3, 20)
    s.hull([(x, y, z) for x, y, z in ((0.3, 1.75, 0.35), (0.3, 1.75, -0.35), (0.4, 1.2, 0.58), (0.4, 1.2, -0.58), (-0.7, 1.4, 0.4), (-0.7, 1.4, -0.4), (-1.6, 1.15, 0.1), (-1.6, 1.15, -0.1))], grey)
    s.rock((0.85, 1.95, 0), (0.75, 0.75, 0.68), pale, 5, 16).hull([(0.55, 1.4, z) for z in (-0.3, 0.3)] + [(1.0, 1.75, z) for z in (-0.24, 0.24)] + [(0.6, 1.9, 0), (1.0, 1.4, 0)], pale)
    s.hull([(1.15, 2.05, 0.08), (1.15, 2.05, -0.08), (1.15, 1.85, 0), (1.65, 1.85, 0)], 0xC9923A).hull([(x, 1.15 + 0.1 * k, z) for k, x in enumerate((-1.3, -1.9)) for z in (-0.12, 0.12)] + [(-1.3, 1.35, 0)], 0x33383C)
    for e in (-1, 1):
        s.beam((0.1, -0.1, e * 0.22), (0, 0.8, e * 0.2), 0.12, 0xC9923A, 3).box((0.98, 2.08, e * 0.3), (0.12, 0.12, 0.08), DARK)
    return s


def sign(emblem):
    """Board swinging from the rod along X at the origin."""
    s = Port()
    for x in (-1.6, 1.6):
        s.ring((x, 0, 0), 0.3, 0.14, DARK, 8, "x").beam((x, -0.3, 0), (x, -1.0, 0), 0.16, DARK)
    s.hull([(x, y, z) for x, y in ((-2.5, -1), (2.5, -1), (2.7, -3.6), (1.4, -4.7), (-1.4, -4.7), (-2.7, -3.6)) for z in (-0.18, 0.18)], NAVY if emblem == "fish" else WOOD)
    for (x, y), (u, v) in zip(((-2.5, -1), (2.5, -1), (2.7, -3.6), (1.4, -4.7), (-1.4, -4.7), (-2.7, -3.6)), ((2.5, -1), (2.7, -3.6), (1.4, -4.7), (-1.4, -4.7), (-2.7, -3.6), (-2.5, -1))):
        s.beam((x, y, 0), (u, v, 0), 0.52, GOLD)
    for e in (-1, 1):
        z = e * 0.24
        if emblem == "fish":  # over a mug
            s.hull([(x, y - 2.0, z + d) for x, y in ((-1.7, 0), (-0.6, 0.55), (0.6, 0.35), (1.2, 0), (0.6, -0.4), (-0.6, -0.55)) for d in (-0.08, 0.08)], GOLD).hull([(x, y - 2.0, z + d) for x, y in ((1.0, 0), (1.9, 0.6), (1.9, -0.6)) for d in (-0.08, 0.08)], GOLD)
            s.box((0, -3.6, z), (1.1, 1.3, 0.16), SHELL).box((0.8, -3.6, z), (0.25, 0.8, 0.16), SHELL).box((0, -2.95, z), (1.4, 0.35, 0.2), WHITE)
        else:  # wheel
            s.ring((0, -2.8, z), 1.1, 0.3, GOLD, 12, "z", wide=0.16)
            for k in range(4):
                a = k * math.pi / 4
                s.beam((1.65 * math.cos(a), -2.8 + 1.65 * math.sin(a), z), (-1.65 * math.cos(a), -2.8 - 1.65 * math.sin(a), z), 0.2, GOLD, 4)
    return s


def vane():
    """Gilt fish on a spindle: turns about its origin."""
    s = Port()
    s.beam((0, 0, 0), (0, 3.4, 0), 0.4, GOLD, 8).lathe([(0.2, 0.3), (0.55, 0.7), (0.2, 1.1)], GOLD, 8)
    body = [(-3.4, 0.1), (-2.2, 0.9), (-0.4, 1.3), (1.4, 0.8), (2.4, 0.25), (1.4, -0.5), (-0.4, -0.95), (-2.2, -0.65)]
    s.hull([(x * k, y * k + 3.6, z) for z, k in ((-0.36, 0.6), (0, 1), (0.36, 0.6)) for x, y in body], GOLD)
    s.hull([(x, y + 3.6, z) for x, y in ((2.1, 0.2), (3.9, 1.6), (3.4, 0.2), (3.9, -1.2)) for z in (-0.14, 0.14)], GOLD)
    s.hull([(x, y + 3.6, z) for x, y in ((-1.2, 1.0), (0.9, 0.9), (0.6, 2.1)) for z in (-0.12, 0.12)], GOLD)
    return s


def sail(half, drop, foot, bulge, cols=10, rows=8, tear=0.0):
    """Striped squaresail hung from its yard along X at the origin, belly toward +Z."""
    s, r = Port(), np.random.default_rng(int(half * 7))

    def p(u, v):
        wide = (half - 2) * (1 - v) + foot * v * 0.95
        ragged = tear * (0.5 + 0.5 * math.sin(u * 23)) * v
        return (u - 0.5) * 2 * wide, -1.1 - drop * v * (1 - ragged) + 2.6 * v * (1 - (2 * u - 1) ** 2), 0.7 + bulge * math.sin(math.pi * min(1, v * 0.8 + 0.1)) * (0.45 + 0.55 * math.sin(math.pi * u))
    pale = [[int(r.integers(3)) for _ in range(cols)] for _ in range(rows)]
    s.sheet(p, cols, rows, lambda i, j: (CORAL, CORAL_DARK, CORAL)[pale[j][i]] if (i // 2) % 2 else (WHITE, 0xC2B596, 0xD0C4A7)[pale[j][i]])
    for v in (0.3, 0.42):  # reef points
        for k in range(1, cols):
            x, y, z = p(k / cols, v)
            s.beam((x, y + 0.2, z + 0.4), (x + 0.15, y - 1.1, z + 0.55), 0.2, ROPE, 3)
    for k in range(cols + 1):  # lashings to the yard
        x, y, z = p(k / cols, 0)
        s.beam((x, y - 0.1, z + 0.1), (x * 0.99, 0.5, 0), 0.24, ROPE, 3)
    edge = [p(k / cols, 1) for k in range(cols + 1)]
    for a, b in zip(edge, edge[1:]):
        s.beam((a[0], a[1], a[2] + 0.1), (b[0], b[1], b[2] + 0.1), 0.36, ROPE, 4)
    return s


def pennant(length=16, high=5.0, colors=(CORAL, CORAL_DARK), forked=True):
    """Flies along +X from its staff at the origin."""
    s = Port()

    def p(u, v):
        h = high / 2 * (1 - 0.62 * u)
        return length * u - (length * 0.2 * u * (1 - abs(2 * v - 1)) if forked else 0), (0.5 - v) * 2 * h + math.sin(u * 5) * 0.35, math.sin(u * 6.5) * length * 0.05 * (0.3 + u)
    return s.sheet(p, 8, 4, lambda i, j: colors[(j in (1, 2) if len(colors) > 2 else i // 2) % len(colors)], (0, 0, 0.18))


def washing():
    """Clothes on a line along X at the origin."""
    s, r = Port(), np.random.default_rng(4)
    s.rope((-8, 0, 0), (8, 0, 0), 1.0, 0.16, 8, ROPE)
    drop = lambda x: -1.0 * (1 - (x / 8) ** 2)  # noqa: E731

    def cloth(x, w, h, color, wide=0.0):
        k = r.uniform(0, 6)
        s.sheet(lambda u, v: (x + (u - 0.5) * (w + wide * v), drop(x + (u - 0.5) * w) - h * v - 0.2 * math.sin(u * 7 + k) * v, 0.1 + 0.35 * v * math.sin(u * 6 + k)), 4, 3, lambda i, j: color, (0, 0, 0.16))
        for e in (-0.4, 0.4):
            s.box((x + e * w, drop(x + e * w) + 0.05, 0.05), (0.16, 0.6, 0.4), WOOD_PALE)
    cloth(-5.8, 2.6, 3.8, WHITE)
    cloth(-2.8, 2.2, 2.6, BLUE)
    for e in (-1, 1):  # shirt sleeves
        s.hull([(-2.8 + e * x, y, 0.15 + z) for x, y in ((0.9, -1.1), (0.9, -2.0), (2.0, -2.5), (2.2, -1.8)) for z in (-0.12, 0.12)], BLUE)
    cloth(0.1, 1.8, 3.2, CORAL, 0.6)
    for x in (2.6, 3.6):  # stockings
        s.hull([(x + a, drop(x) + b, 0.1 + z) for a, b in ((-0.3, 0), (0.3, 0), (0.3, -2.4), (0.9, -2.7), (0.8, -3.0), (-0.3, -2.9)) for z in (-0.12, 0.12)], SHELL)
    cloth(5.9, 2.8, 3.0, TEAL)
    return s


def catch():
    """Net full of fish on the hoist's rope; hook at the origin."""
    s = Port()
    s.beam((0, 0.2, 0), (0, -7.6, 0), 0.24, ROPE, 5)
    s.lathe([(0.25, -8.6), (0.5, -8.2), (0.5, -7.7), (0.25, -7.4)], DARK, 8)

    def p(u, v):
        a, r = u * 2 * math.pi, 2.3 * math.sin(math.pi * min(1, 0.06 + v * 0.8)) ** 0.8
        return math.cos(a) * r, -8.6 - 6.4 * v, math.sin(a) * r
    s.net(p, 6, 3, 0.2)
    for k in range(6):
        a, y = k * 2.4, -10.6 - (k % 4) * 1.05
        q = 1.0 if k % 4 else 1.2
        s.fish((math.cos(a) * q, y, math.sin(a) * q), 1.25, (SILVER, SEA, CORAL, 0x7F969E)[k % 4], k * 77)
    return s.rock((0, -12.4, 0), (3.2, 4.6, 3.2), SILVER, 3, 16)


def flank_net():
    """Net and floats hung to dry on a wall, hooks along X at the origin."""
    s = Port()
    p = lambda u, v: ((u - 0.5) * (12.5 - v), -0.4 - 12 * v - 1.1 * math.sin(math.pi * u) * v - 0.7 * abs(math.sin(u * math.pi * 3)) * (1 - v), 0.35 + 0.5 * v * abs(math.sin(u * 8)))  # noqa: E731
    s.net(p, 6, 5, 0.18, ROPE)
    for k in range(5):
        x, y, z = p(k / 4, 0.02)
        s.lathe([(0.2, -0.6), (0.6, 0), (0.2, 0.6)], (CORAL, WHITE)[k % 2], 8, (x, y - 0.2, z + 0.4))
    return s


def rack_net():
    """Nets over the drying rail along X at the origin."""
    s = Port()
    for c, x0, w, e, deep in ((TEAL, -4.2, 7.0, 1, 7.4), (ROPE, 3.9, 7.4, 1, 6.6), (0x9A7A55, 0.2, 5.4, -1, 5.6)):
        s.net(lambda u, v: (x0 + (u - 0.5) * w * (1 - 0.12 * v), 0.2 - deep * v - 0.6 * math.sin(math.pi * u) * v, e * (0.4 + 0.9 * math.sin(v * 2.4) + 0.3 * math.sin(u * 9) * v)), 3, 3, 0.2, c)  # noqa: B023
    for k in range(7):
        s.lathe([(0.2, -0.6), (0.55, 0), (0.2, 0.6)], (CORAL, WHITE, GOLD)[k % 3], 8, (-7 + k * 2.3, -0.5 - 0.3 * (k % 2), 0.75))
    return s


def awning(colors):
    """Striped cover with a scalloped edge, ridge along X at the origin."""
    s, n = Port(), 8
    for k in range(n):
        x0, x1, c = -6.8 + 13.6 * k / n, -6.8 + 13.6 * (k + 1) / n, colors[k % 2]
        for path in (((0, 0.2), (-0.9, 2.6), (-2.7, 4.8)), ((0, 0.2), (-0.8, -2), (-2.0, -4.2))):
            for (y, z), (v, w) in zip(path, path[1:]):
                s.hull([(x, a + e, b) for x in (x0, x1) for a, b in ((y, z), (v, w)) for e in (0, 0.28)], c)
            y, z = path[-1]
            s.hull([(x, y + d, z + e) for x, d in ((x0, 0.2), (x1, 0.2), (x0, -0.7), (x1, -0.7), ((x0 + x1) / 2, -1.35)) for e in (-0.12, 0.12)], c)
    return s


def wheel():
    """Ship's wheel, axle along Z at the origin."""
    s = Port()
    s.ring((0, 0, 0), 3.6, 0.7, WOOD, 16, "z", wide=0.8).ring((0, 0, 0), 3.6, 0.3, GOLD, 16, "z", wide=0.95).ring((0, 0, 0), 1.2, 0.5, WOOD, 10, "z", wide=0.9)
    for k in range(8):
        a = math.pi * k / 4
        c, d = math.cos(a), math.sin(a)
        s.beam((0.6 * c, 0.6 * d, 0), (3.4 * c, 3.4 * d, 0), 0.4, WOOD_PALE, 6).beam((3.8 * c, 3.8 * d, 0), (5.2 * c, 5.2 * d, 0), 0.55, WOOD_PALE, 6)
    return s.beam((0, 0, -0.9), (0, 0, 0.9), 1.4, GOLD, 10)


def torn_sail():
    """What is left of the galleon's course, hung from its yard along Z at the origin."""
    s = Port()
    p = lambda u, v: (0.5 + 1.9 * math.sin(v * 2.6) * (0.4 + math.sin(u * 3.1)), -0.6 - v * (9 + 8 * abs(math.sin(u * 5.3 + 0.7))), (u - 0.5) * 22 * (1 - 0.2 * v))  # noqa: E731
    s.sheet(p, 9, 5, lambda i, j: (SHELL, 0xA7997A, 0xBCAF91)[(i * 2 + j) % 3], (0.22, 0, 0))
    for k in range(10):
        x, y, z = p(k / 9, 0)
        s.beam((x, y - 0.1, z), (0, 0.4, z), 0.22, ROPE, 3)
    return s


def tunny():
    """The big catch, hung by the tail; hook at the origin."""
    s = Port()
    s.beam((0, 0.1, 0), (0, -1.6, 0), 0.22, ROPE, 5).ring((0, -1.7, 0), 0.35, 0.16, DARK, 8, "z")
    rows = ((-1.9, 0.22, 0.2), (-2.8, 0.55, 0.4), (-4.4, 1.2, 0.85), (-6, 1.35, 0.95), (-7.2, 0.95, 0.75), (-8.1, 0.25, 0.25))
    pts = [(math.cos(a) * w, y, math.sin(a) * d) for y, w, d in rows for a in np.arange(10) * math.pi / 5]
    s.solid(pts, [[i * 10 + j, i * 10 + (j + 1) % 10, i * 10 + 10 + (j + 1) % 10, i * 10 + 10 + j] for i in range(5) for j in range(10)] + [list(range(10)), list(range(50, 60))],
            [SILVER if j in (0, 1, 8, 9) else 0x456076 for _ in range(5) for j in range(10)] + [SILVER] * 2)
    s.hull([(x, y, z) for x, y in ((0, -2.1), (1.6, -0.9), (0, -1.6), (-1.6, -0.9)) for z in (-0.1, 0.1)], 0x456076)
    for x, y in ((-1.1, -4.4), (1.0, -4.0)):
        s.hull([(x, y, z) for z in (-0.12, 0.12)] + [(x * 1.1, y - 1.2, z) for z in (-0.12, 0.12)] + [(x * 2.1, y + 0.9, 0)], GOLD)
    return s


PARTS = {
    "TH_DOOR_BLUE": (lambda: leaf(BLUE), {}), "TH_DOOR_WHITE": (lambda: leaf(SHELL), {}), "TH_DOOR_CORAL": (lambda: leaf(CORAL), {}), "TH_DOOR_TEAL": (lambda: leaf(TEAL), {}),
    "TH_LOFT_HATCH": (hatch, {}),
    "TH_CHIMNEY_POT": (pot, dict(effect="Smoke", emit=(0, 2.4, 0))),
    "TH_LAMP_LIGHT_GLOW": (lambda: flame_glass(0.95, 2.3), dict(solid=False, anim="Flicker", effect="Lamp")),
    "TH_LANTERN": (lantern, dict(solid=False, anim="Sway")),
    "TH_LANTERN_LIGHT_GLOW": (flame_glass, dict(solid=False, anim="Flicker", effect="Lamp")),
    "TH_BEACON_FIRE_GLOW": (lambda: flames(12, 6, 3), dict(solid=False, anim="Flicker", effect="Fire", emit=(0, 4, 0))),
    "TH_BEACON_COALS_GLOW": (lambda: coals(3.4), dict(solid=False, anim="Pulse", effect="Embers", emit=(0, 1, 0))),
    "TH_BEACON_MAINSAIL": (lambda: sail(25, 27, 28, 6), dict(solid=False, anim="Sway")),
    "TH_BEACON_TOPSAIL": (lambda: sail(17, 16, 21, 4.4, 10, 6), dict(solid=False, anim="Sway")),
    "TH_BEACON_PENNANT": (pennant, dict(solid=False, anim="Sway")),
    "TH_GULL": (gull_body, dict(solid=False, anim="Bird")),
    "TH_GULL_WING_L": (lambda: gull_wing(-1), dict(solid=False, anim="Wing")), "TH_GULL_WING_R": (lambda: gull_wing(1), dict(solid=False, anim="Wing")),
    "TH_GULL_PERCHED": (gull_perched, dict(solid=False)),
    "TH_INN_SIGN": (lambda: sign("fish"), dict(solid=False, anim="Sway")), "TH_INN_VANE": (vane, dict(solid=False, anim="Spin")),
    "TH_INN_LOOKOUT_GLOW": (lambda: flame_glass(1.9, 4), dict(solid=False, anim="Pulse", effect="Lamp")),
    "TH_SALVAGE_SIGN": (lambda: sign("wheel"), dict(solid=False, anim="Sway")), "TH_SALVAGE_WHEEL": (wheel, dict(solid=False, anim="Roll")),
    "TH_SALVAGE_SAIL": (torn_sail, dict(solid=False, anim="Sway")),
    "TH_SALVAGE_ENSIGN": (lambda: pennant(9, 5, (NAVY, WHITE, CORAL), False), dict(solid=False, anim="Sway")),
    "TH_LOFT_CATCH": (catch, dict(solid=False, anim="Sway")), "TH_LOFT_NET": (flank_net, dict(solid=False, anim="Sway")),
    "TH_HALL_TUNNY": (tunny, dict(solid=False, anim="Sway")),
    "TH_NET_RACK_NETS": (rack_net, dict(solid=False, anim="Sway")),
    "TH_WASHING_CLOTHES": (washing, dict(solid=False, anim="Sway")),
    "TH_STALL_AWNING_BLUE": (lambda: awning((BLUE, WHITE)), dict(solid=False, anim="Sway")),
    "TH_STALL_AWNING_CORAL": (lambda: awning((CORAL, WHITE)), dict(solid=False, anim="Sway")),
}


def bracket_lamp(s, x, y, z, reach=2.4):
    """Iron arm out from a wall with a lantern on it."""
    s.box((x, y, z + 0.15), (0.7, 1.8, 0.4), DARK).beam((x, y + 0.5, z), (x, y + 0.7, z + reach + 0.4), 0.28, DARK).beam((x, y - 0.6, z), (x, y + 0.6, z + reach * 0.7), 0.22, DARK)
    s.loose("TH_LANTERN", (x, y + 0.6, z + reach), scale=0.85)


# ---------------------------------------------------------------- buildings
def hull_house():
    """Whitewashed house under an upturned boat."""
    s, w, d = Port(), 30, 17
    s.base(w, d)
    s.box((0, 6.2, 0), (w, 9.6, d), WHITE, top=0.985)
    s.quoins(w, 9.4, d, 1.8)
    s.box((0, 11.3, 0), (w + 2.6, 0.9, d + 2.8), WOOD_DARK)
    for k in range(9):  # joist ends carrying the boat
        for z in (-1, 1):
            s.box((-13.2 + k * 3.3, 10.6, z * (d / 2 + 1.2)), (0.9, 0.9, 2.2), WOOD)
    s.clinker(43, 23, 13, (NAVY, 0x2B4054, 0x3B5268, WHITE, CORAL, CORAL_DARK, CORAL), WOOD, strakes=7, rows=11, rise=1.35, stern=0.72, thick=0.8, lap=0.24, rail=WOOD_PALE, flip=True, at=(1.5, 11.6, 0))
    # Gable walls close the hull's open ends.
    s.hull([(-14.8, 11, z) for z in (-7, 7)] + [(-14.8, 21, z) for z in (-4, 4)] + [(-13, 11, z) for z in (-7, 7)] + [(-13, 21, z) for z in (-4, 4)], WHITE)
    # The rudder still hangs at her stern, and her name board.
    s.hull([(x, y, z) for x, y in ((-20.4, 24.6), (-20.4, 13), (-23.6, 13.6), (-23, 19), (-21.4, 24.6)) for z in (-0.4, 0.4)], WOOD)
    for y in (15, 19, 23):
        s.box((-21, y, 0), (2, 0.5, 1.2), DARK)
    with s.at(-20.9, 14.6, 0, -90):
        s.box((-4.4, 0, 0.1), (5.4, 1.4, 0.5), GOLD).box((4.4, 0, 0.1), (5.4, 1.4, 0.5), GOLD)
    with s.at(0, 1.8, d / 2):
        s.door("BLUE", WOOD_DARK, step=STONE)
    for x in (-9.5, 9.5):
        with s.at(x, 6.5, d / 2):
            s.window(4.2, 4.2, WOOD_DARK, x < 0, BLUE)
            with s.at(0, -3.5):
                s.flowers(5, (CORAL_LIGHT, GOLD, 0xC48A93), 3 if x < 0 else 4)
    for side in (90, 270):
        with s.at(0, 6.5, 0, side), s.at(0, 0, w / 2):
            s.window(4.2, 4.2, WOOD_DARK, side == 270)
    with s.at(yaw=180):
        for x in (-9, 0, 9):
            with s.at(x, 6.5, d / 2):
                s.window(3.8, 4.2, WOOD_DARK, not x, BLUE)
    with s.at(-3, 15.6, 10.4):  # hatch dormer
        s.box((0, 0.6, -2.2), (6.2, 6.2, 8), WHITE)
        s.hull([(e, y, z) for e in (-4, 4) for y, z in ((3.0, 2.8), (3.5, 2.8), (6.3, -7), (5.6, -7))], WOOD_DARK)
        s.tiles((-4.2, 3.5, 3.2), (4.2, 3.5, 3.2), (4.2, 6.3, -7), (-4.2, 6.3, -7), 4, 2.1, TILES, 0.4)
        with s.at(0, 0.3, 1.8):
            s.window(3.2, 3.2, WOOD_DARK, True, hood=False)
    with s.at(0, 0, d / 2):
        s.worn(((-13, 3.6), (4.4, 9.6), (13.2, 8.6)), (STONE, STONE_DARK), 3)
    with s.at(0, 0, -d / 2, 180):
        s.worn(((-13.4, 3.4), (4.6, 9.4)), (STONE, STONE_DARK), 4)
    for e in (-1, 1):  # crossed oars over the door
        s.beam((e * 3.6, 10.6, d / 2 + 1.9 + e * 0.2), (-e * 3.4, 13.6, d / 2 + 1.9 + e * 0.2), 0.42, WOOD_PALE, 6)
        s.hull([(e * 3.4 + e * a, 10.7 - a * 0.43 + b, d / 2 + 1.9 + e * 0.2 + c) for a in (0, 2.2) for b in (-0.55, 0.55) for c in (-0.12, 0.12)], CORAL)
    bracket_lamp(s, 4.9, 8.6, d / 2)
    s.chimney(9, -4, 19, 28.4, 3.2)
    # Left by the wall: water butt, lobster pot, bench, floats on a peg.
    s.barrel((-13.6, 0.1, d / 2 + 2.9), 1.5, 3.9, WOOD_PALE, DARK)
    s.box((9.6, 1.5, d / 2 + 2.7), (6, 0.5, 1.9), WOOD_PALE)
    for x in (7.4, 11.8):
        s.box((x, 0.2, d / 2 + 2.7), (0.7, 2.4, 1.7), WOOD)
    for k, y in enumerate((8.4, 7.2, 6.1)):
        s.rock((-4.4 + 0.25 * (k % 2), y, d / 2 + 0.6), (1.1, 1.2, 1.1), (CORAL, WHITE, TEAL)[k], k, 14)
    s.rope((-4.4, 9.6, d / 2 + 0.5), (-4.4, 6, d / 2 + 0.6), 0, 0.2, 1)
    for x, yaw in ((-8, 20), (4, 200)):
        s.loose("TH_GULL_PERCHED", (x, 25.1, 0), yaw)
    return s


def net_loft(colors):
    """Tall, narrow and tarred to the weather: four floors of nets with a door on each."""
    s, w, d = Port(), 15, 18
    s.base(w, d)
    s.box((0, 17.6, 0), (w - 0.6, 32, d - 0.6), colors[1])
    s.boards(w - 0.3, 31.8, d - 0.3, colors, 1.8, 1.55)
    for y in (12.2, 22.8):  # storey bands
        s.box((0, y, 0), (w + 1.1, 0.7, d + 1.1), WHITE)
    with s.at(yaw=90):
        s.roof(d, w, 11, SLATES, colors[0], WHITE, over=1.6, ends=1.6, courses=6, size=2.3, y=33.6)
    with s.at(-2, 1.9, d / 2 + 0.2):
        s.door("WHITE", WOOD_DARK, step=STONE)
    with s.at(4.9, 6.2, d / 2 + 0.1):
        s.window(2.2, 3.4, WHITE, True, hood=False)
    for y in (13.6, 23.8):
        with s.at(0, y, d / 2 + 0.2):
            s.box((0, 3, 0.05), (5.2, 6.2, 0.3), 0x1F2830)
            for e in (-1, 1):
                s.box((e * 2.95, 3, 0.35), (0.7, 7, 0.9), WOOD_DARK)
                s.loose("TH_LOFT_HATCH", (e * 2.55, 0, 0.55), 0 if e < 0 else 180)
            s.box((0, 6.7, 0.4), (7.2, 0.8, 1.2), WOOD_DARK)
            for k in range(5):  # landing boards
                s.box((-3.2 + k * 1.6, -0.7, 1.9), (1.5, 0.5, 4 + 0.3 * (k % 2)), DECK[k % 3])
            for e in (-1, 1):
                s.beam((e * 3.2, -4, 0.2), (e * 3.2, -1.1, 3.2), 0.6, WOOD_DARK).box((e * 3.2, -1.2, 1.7), (0.7, 0.6, 3.6), WOOD_DARK)
                s.box((e * 3.7, 0.9, 3.5), (0.4, 3, 0.4), WOOD)
            s.rope((-3.7, 2.1, 3.5), (3.7, 2.1, 3.5), 0.5, 0.22)
    with s.at(0, 36, d / 2 + 0.1):
        s.window(3.2, 3.6, WHITE, True)
    # Hoist beam under its own little roof
    s.box((0, 41.4, d / 2 + 3), (1.1, 1.2, 7.4), WOOD_DARK).beam((0, 38.4, d / 2), (0, 41, d / 2 + 4.4), 0.7, WOOD_DARK)
    s.ring((0, 40.1, d / 2 + 5.6), 0.7, 0.35, DARK, 10, "x", wide=0.5)
    s.loose("TH_LOFT_CATCH", (0, 39.4, d / 2 + 5.6), scale=0.9)
    for side in (90, 270):
        with s.at(yaw=side):
            for y in (8, 17.6, 28):
                if side == 270 or y != 17.6:
                    with s.at(-3 if y < 20 else 3, y, w / 2 + 0.1):
                        s.window(2.9, 3.4, WHITE, y == 17.6 or side == 90 and y == 28)
    with s.at(yaw=180):
        for y in (7, 17.6, 28, 37):
            with s.at(0, y, d / 2 + 0.1):
                s.window(3.2, 3.6, WHITE, y in (17.6, 37))
    # Drying net on the flank, its rail and hooks
    s.box((w / 2 + 0.6, 22, 0), (0.7, 0.7, 14), WOOD)
    s.loose("TH_LOFT_NET", (w / 2 + 0.9, 21.7, 0), 90)
    s.crate((5.6, 0, d / 2 + 3), 2.8, WOOD_PALE, WOOD, 14, SILVER)
    s.coil(-6.4, 0, d / 2 + 3, 1.3)
    s.loose("TH_GULL_PERCHED", (0, 45.3, -5), 70)
    return s


def cottage():
    """Fisher's cottage: coral tiles, blue shutters, a net shed on the side."""
    s, w, d = Port(), 25, 18
    s.base(w, d)
    s.box((0, 6.7, 0), (w, 10.8, d), WHITE, top=0.985)
    s.quoins(w, 10.2, d, 1.8)
    s.box((0, 11.9, 0), (w + 0.7, 0.6, d + 0.7), SHELL)
    s.roof(w, d, 11, TILES, WHITE, SHELL, over=1.8, ends=1.4, courses=5, size=3.7, y=12)
    with s.at(-3, 1.8, d / 2):
        s.door("BLUE", SHELL, step=STONE)
        s.box((0, -0.2, 2.4), (9, 0.8, 4.8), STONE)
    with s.at(-3, 11.5, d / 2 + 0.6, 90):  # gabled porch, ridge toward the street
        s.roof(7, 7.4, 3, TEALS, WHITE, SHELL, over=0.7, ends=0.5, courses=3, size=2, tails=False)
        for e in (-1, 1):
            s.box((-3, -5.6, e * 3.4), (0.7, 11.2, 0.7), WOOD).box((-0.2, -0.3, e * 3.4), (6.6, 0.7, 0.7), WOOD_DARK).beam((-3, -3, e * 3.4), (-0.8, -0.6, e * 3.4), 0.45, WOOD_DARK)
        s.box((-3, -0.3, 0), (0.7, 0.7, 7.4), WOOD_DARK)
    for x in (-9.6, 6.6):
        with s.at(x, 7, d / 2):
            s.window(3.6 if x < 0 else 5, 4.2, SHELL, x > 0, BLUE)
            with s.at(0, -3.5):
                s.flowers(4.6 if x < 0 else 6, (CORAL, GOLD, 0xC48A93), 1 if x < 0 else 2)
    with s.at(0, 0, d / 2):
        s.worn(((-6.9, 3.2), (11, 9.6), (2, 9.9)), (STONE, STONE_DARK), 5)
    with s.at(0, 0, -d / 2, 180):
        s.worn(((-10.4, 3.2), (4.6, 9.8)), (STONE, STONE_DARK), 6)
    for x in (-6, 5):  # dormers
        with s.at(x, 14.7, 5.4):
            s.box((0, 1.4, 0), (4.8, 5.6, 6), WHITE)
            with s.at(yaw=90):
                s.roof(6, 5, 2.8, TILES, WHITE, SHELL, over=0.9, ends=0.8, courses=3, size=2.0, y=4.2, tails=False)
            with s.at(0, 1.2, 3):
                s.window(2.6, 3, SHELL, x < 0, sill=True, hood=False)
    with s.at(w / 2 + 4, 0, -2):  # lean-to
        s.box((0, -0.8, 0), (8.6, 4.8, 13), STONE_DARK).course(8.6, 13, 0.1, 1.4)
        s.box((0, 5, 0), (7.6, 6.8, 11.6), TEAL_DARK).boards(7.8, 6.8, 11.8, TEALS, 1.5, 1.4, SHELL)
        s.hull([(x, y, z) for z in (-6.8, 6.8) for x, y in ((-4.2, 12), (-4.2, 12.4), (5.2, 8), (5.2, 8.4))], WOOD_DARK)
        s.tiles((5.6, 8.2, 7), (5.6, 8.2, -7), (-4.2, 12.4, -7), (-4.2, 12.4, 7), 4, 2.3, SLATES)
        with s.at(0, 1.6, 6.1):
            s.box((0, 3, 0.05), (4.2, 6, 0.3), 0x1F2830)
            for e in (-1, 1):
                s.box((e * 2.5, 3, 0.35), (0.6, 6.4, 0.8), WOOD_DARK)
            s.box((0, 6.4, 0.4), (6, 0.7, 1), WOOD_DARK)
            s.loose("TH_LOFT_HATCH", (-2.2, 0, 0.35), scale=0.9).box((1.05, 2.9, 0.5), (2.1, 5.6, 0.4), WOOD_PALE)
        with s.at(4.1, 5, 0, 90):
            s.window(3, 2.6, SHELL)
        s.box((4.6, 3.4, 4.4), (0.4, 0.4, 2.8), WOOD)  # oars and a gaff lean on the shed
        for k in range(3):
            s.beam((6.4 - 0.3 * k, -0.2, 3.6 + k), (4.6, 8.4 - k, 3.8 + k * 0.6), 0.36, DECK[k], 6)
            s.box((4.75, 7.6 - k, 3.8 + k * 0.6), (0.2, 2, 0.9), (CORAL, BLUE, WOOD)[k])
    with s.at(yaw=180):
        for x in (-7, 1, 8):
            with s.at(x, 7, d / 2):
                s.window(3.4, 4.2, SHELL, x == 1, BLUE if x != 1 else None)
    with s.at(0, 0, 0, 270):
        with s.at(0, 7, w / 2):
            s.window(3.8, 4.2, SHELL, False, BLUE)
        with s.at(0, 16, w / 2 - 0.05):  # round gable light
            s.ring((0, 0, 0.3), 1.5, 0.6, SHELL, 12, "z").lathe([(0.01, 0), (0.01, 0.1)], SHELL, 3)
            s.box((0, 0, 0.1), (2.2, 2.2, 0.4), SEA)
    s.chimney(-8, -4, 15, 28, 3.6, 2)
    bracket_lamp(s, 3.1, 8.2, d / 2, 1.8)
    s.barrel((-11.4, 0.1, d / 2 + 2.6), 1.4, 3.6, WOOD_PALE, DARK)
    s.loose("TH_GULL_PERCHED", (6, 23.6, 0), 150)
    return s


def inn_roof():
    """Tiles, eave brackets, chimney and the open lantern room."""
    s, w, d = Port(), 34, 22
    s.hip(w, d, 11, TILES, WHITE, 2.6, 0.32, 23.2, 6, 2.9)
    for k in range(12):  # eave brackets
        for z in (-1, 1):
            s.box((-15.4 + k * 2.8, 22.3, z * (d / 2 + 1.5)), (0.6, 0.9, 2.2), WHITE)
    # Lookout: an open lantern room on the roof
    s.box((0, 34.6, 0), (9.4, 1.6, 8), WHITE).box((0, 35.6, 0), (10.2, 0.5, 8.8), SHELL)
    for x in (-1, 1):
        for z in (-1, 1):
            s.box((x * 4, 38.9, z * 3.3), (0.8, 6.8, 0.8), WHITE)
        s.box((x * 4, 36.9, 0), (0.4, 0.4, 6), WHITE).box((0, 36.9, x * 3.3), (7.6, 0.4, 0.4), WHITE)
        for k in range(4):
            s.box((-2.4 + 1.6 * k, 36.2, x * 3.3), (0.3, 1.4, 0.3), WHITE)
    s.hip(8.6, 7.2, 4, TEALS, WHITE, 1.0, 0.08, 42.6, 3, 2.2)
    s.lathe([(1.1, 35.8), (0.7, 36.2), (0.7, 37.4), (1.5, 37.7)], GOLD, 10).loose("TH_INN_LOOKOUT_GLOW", (0, 37.7, 0))
    s.lathe([(0.8, 46.4), (0.5, 47), (0.3, 47.6)], GOLD, 8).loose("TH_INN_VANE", (0, 47.4, 0))
    s.chimney(-11.5, -5, 25, 37, 3.6, 2)
    for x, yaw in ((-3, 30), (13, 220)):
        s.loose("TH_GULL_PERCHED", (x, 34.8 if x < 0 else 23.8, -3.4 if x < 0 else 12.9), yaw)
    return s


def inn():
    """The harbour inn: verandah, boarded upper floor, lookout lantern on the roof."""
    s, w, d = Port(), 34, 22
    s.base(w, d)
    s.box((0, 7, 0), (w, 11, d), 0xBE9A7C)
    s.quoins(w, 10.6, d, 1.8)
    navy = (NAVY, 0x3A5268, 0x2E4357)
    s.box((0, 17.8, 0), (w + 0.4, 10, d + 0.4), NAVY).boards(w + 0.6, 10, d + 0.6, navy, 12.8, 1.45)
    s.box((0, 12.7, 0), (w + 1.8, 0.8, d + 1.8), WHITE).box((0, 22.6, 0), (w + 1.8, 0.7, d + 1.8), WHITE)
    s.loose("TH_INN_ROOF")
    # Verandah
    s.box((0, -1.6, d / 2 + 3.6), (w, 3.4, 6.6), STONE_DARK)
    for k in range(17):
        s.box((-w / 2 + 1 + k * 2, 0.35, d / 2 + 3.9), (1.9, 1.2, 7.8 + 0.25 * (k % 2)), DECK[k % 3])
    s.box((0, -0.3, d / 2 + 8.7), (9, 0.8, 2.4), WOOD).box((0, -1.1, d / 2 + 10.4), (10, 0.8, 2.6), WOOD)
    s.hull([(x, y, z) for x in (-w / 2 - 1, w / 2 + 1) for y, z in ((13.2, d / 2), (13.7, d / 2), (10.7, d / 2 + 8), (11.2, d / 2 + 8))], WOOD_DARK)
    s.tiles((-w / 2 - 1.2, 11.1, d / 2 + 8.4), (w / 2 + 1.2, 11.1, d / 2 + 8.4), (w / 2 + 1.2, 13.7, d / 2), (-w / 2 - 1.2, 13.7, d / 2), 4, 2.8, TEALS)
    for k in range(6):
        x = (k / 5 - 0.5) * (w - 1)
        with s.at(x, 0, d / 2 + 7):
            s.box((0, 1.5, 0), (1.3, 1.4, 1.3), WHITE).lathe([(0.45, 2.1), (0.55, 3), (0.38, 6), (0.5, 9.4)], WHITE, 8).box((0, 10, 0), (1.3, 1.2, 1.3), WHITE)
            for e in (-1, 1):
                if abs(x + e * 3) < w / 2:
                    s.beam((e * 0.4, 8.6, 0), (e * 2.2, 10.5, 0), 0.4, WHITE)
        if k not in (2, 5):
            run, mid = (w - 1) / 5 - 1.1, x + (w - 1) / 10
            s.box((mid, 4.3, d / 2 + 7), (run, 0.45, 0.7), WHITE).box((mid, 1.7, d / 2 + 7), (run, 0.35, 0.4), WHITE)
            for j in range(5):
                s.box((mid + (j - 2) * run / 5, 3, d / 2 + 7), (0.35, 2.3, 0.35), WHITE)
    with s.at(0, 1.0, d / 2):
        s.door("CORAL", WHITE)
    for x in (-11.5, 11.5):
        with s.at(x, 6.8, d / 2):
            s.window(5.6, 4.8, WHITE, True, CORAL)
    for x in (-12, -4, 4, 12):
        with s.at(x, 18.4, d / 2 + 0.6):
            s.window(3.2, 4.4, WHITE, x in (-12, 4), CORAL)
    with s.at(yaw=180):
        for x in (-12, -4, 4, 12):
            for y in (6.8, 18.4):
                with s.at(x, y, d / 2 + (0.6 if y > 10 else 0)):
                    s.window(3.2, 4.4, WHITE, (x + y) % 3 < 1.5)
    for side in (90, 270):
        with s.at(yaw=side):
            for x in (-5, 5):
                for y in (6.8, 18.4):
                    with s.at(x, y, w / 2 + (0.6 if y > 10 else 0)):
                        s.window(3.4, 4.4, WHITE, x > 0)
    # Sign on the corner, lamps by the door, a table and casks on the boards
    with s.at(w / 2 + 0.4, 17, d / 2 - 1.5, 90):
        s.box((0, 0.6, 0.2), (0.9, 2.6, 0.5), DARK).beam((0, 0.6, 0), (0, 0.6, 5.8), 0.36, DARK).beam((0, 2.6, 0), (0, 0.8, 4.6), 0.24, DARK)
        s.ring((0, 0.6, 5.9), 0.4, 0.2, DARK, 8, "x").loose("TH_INN_SIGN", (0, 0.4, 3.4), 90)
    for x in (-4.9, 4.9):
        bracket_lamp(s, x, 8.4, d / 2, 2)
    s.lathe([(1.6, 0.9), (0.4, 1.2), (0.4, 3.3), (2.1, 3.4), (2.1, 3.75)], (WOOD, WOOD, WOOD, WOOD_PALE), 12, (-11, 0, d / 2 + 4.4))
    for e in (-1, 1):
        s.lathe([(0.7, 0.9), (0.55, 2.4), (0.95, 2.5), (0.95, 2.8)], WOOD, 10, (-11 + e * 2.9, 0, d / 2 + 4.8))
    s.lathe([(0.3, 3.7), (0.35, 4.5)], SHELL, 8, (-11.8, 0, d / 2 + 4.2)).lathe([(0.3, 3.7), (0.35, 4.5)], SHELL, 8, (-10.4, 0, d / 2 + 5))
    for x, z in ((10, 2.4), (13.2, 2.6)):
        s.barrel((x, 0.9, d / 2 + z), 1.35, 3.4, WOOD, DARK)
    return s


def hall_roof():
    s, w, d = Port(), 46, 25
    s.hip(w, d, 7.4, TEALS, SHELL, 3, 0.55, 14.6, 5, 3.2)
    s.box((0, 23.2, 0), (w * 0.52, 4, d * 0.4), WHITE)
    for k in range(6):
        for a in (0, 180):
            with s.at(yaw=a), s.at((k - 2.5) * 3.8, 23.4, d * 0.2):
                s.window(2.3, 2, WHITE, bool(k % 2), sill=False, hood=False)
    s.roof(w * 0.52, d * 0.4, 6, TILES, WHITE, SHELL, over=2.2, ends=2, courses=4, size=2.7, y=25.2)
    for x, y, z, yaw in ((-6, 32, 0, 40), (20, 16.2, 13, 160), (-21, 16.2, 13, 100)):
        s.loose("TH_GULL_PERCHED", (x, y, z), yaw)
    return s


def fish_hall():
    """Open market hall: two-stage roof on posts, slabs of the morning's catch."""
    s, w, d = Port(), 46, 25
    s.box((0, -1.6, 0), (w + 3, 5, d + 3), STONE_DARK).course(w + 3, d + 3, -0.6, 1.5, size=4.2, proud=0.8)
    s.box((0, 0.9, 0), (w + 2, 0.8, d + 2), SHELL)
    for i in range(8):  # flags of the floor
        for j in range(4):
            s.box((-21 + i * 6, 1.32, -10.2 + j * 6.8), (5.8, 0.16, 6.6), STONES[(i * 3 + j) % 3])
    s.box((0, 0, d / 2 + 2.6), (12, 1.2, 3), STONE).box((0, -0.8, d / 2 + 4.4), (13.4, 1.2, 3.2), STONE)
    for i in range(5):
        for z in (-1, 1):
            x = (i / 4 - 0.5) * (w - 2)
            with s.at(x, 0, z * (d / 2 - 1)):
                s.box((0, 1.9, 0), (2.8, 1.2, 2.8), STONE_DARK).box((0, 2.9, 0), (2.1, 1.2, 2.1), STONE)
                s.box((0, 8.2, 0), (1.3, 10, 1.3), WOOD).box((0, 12.6, 0), (2.6, 0.7, 2), WOOD_DARK)
                for e in (-1, 1):
                    if abs(x + e) < w / 2 - 1:
                        s.beam((0, 8.8, 0), (e * 3.8, 12.7, 0), 0.75, WOOD)
                s.beam((0, 8.8, 0), (0, 12.7, -z * 3.8), 0.75, WOOD)
        s.box((x, 13.5, 0), (1.1, 1.1, d - 1), WOOD_DARK)
    for z in (-1, 1):
        s.box((0, 13.4, z * (d / 2 - 1)), (w, 1.2, 1.4), WOOD_DARK)
    s.box((0, 14.1, 0), (w - 1, 0.5, d - 1), WOOD_DARK)
    s.loose("TH_FISH_HALL_ROOF")
    for i in range(4):
        x = (i - 1.5) * 10.6
        for z in (5.4, -5.4):
            with s.at(x, 0, z):
                s.box((0, 2.2, 0), (6.8, 1.9, 2.8), WOOD).box((0, 3.4, 0), (7.8, 0.5, 4.2), WOOD_PALE)
                for e in (-1, 1):
                    s.box((e * 3.2, 2.2, 1.5), (0.6, 2.2, 0.5), WOOD_DARK).box((e * 3.8, 4, 0), (0.3, 0.8, 4.2), WOOD_PALE)
                    s.box((0, 4, e * 2), (7.4, 0.7, 0.3), WOOD_PALE)
                s.loose(("TH_FISH_SLAB", "TH_TRAYS")[i == 3], (0, 3.65, 0))
        s.loose("TH_LANTERN", (x, 13, 0))
    for x in (-19.5, 19.5):
        s.barrel((x, 1.3, 3), 1.7, 4, WOOD_PALE, DARK).crate((x, 1.3, -4.4), 3.4, WOOD_PALE, WOOD, 12, SILVER).crate((x + 0.3, 1.3, -8), 3, WOOD_PALE, WOOD, -8)
    s.loose("TH_HALL_TUNNY", (10.6, 13, -d / 2 + 2.4), 20).loose("TH_HALL_TUNNY", (-0.4, 13, -d / 2 + 2.4), -15, 0.85)
    return s


SHIP = dict(length=68, beam=25, depth=16, rise=1.5, stern=0.82)


def ship():
    """The stranded galleon behind the shop: bow at +X, keel at y = 0."""
    s, sec = Port(), Port.lines(**SHIP)
    s.clinker(**SHIP, colors=(NAVY, WOOD, WOOD, NAVY, WOOD, WOOD, 0x6B4A34, 0x5C6B58, 0x55624F), inside=WOOD_PALE, strakes=9, rows=17, thick=0.9, lap=0.32, rail=GOLD)
    half = lambda t, y: next((sec(t, q)[2] for q in np.linspace(0, 1, 30) if sec(t, q)[1] >= y), sec(t, 1)[2])  # noqa: E731
    for k in range(18):  # deck, cut to the hull
        t = 0.06 + k * 0.045
        s.box(((t - 0.5) * 68, 13.6, 0), (3.0, 0.8, 2 * min(half(t - 0.02, 13.4), half(min(1, t + 0.022), 13.4)) - 1.1), DECK[k % 3])
    for t in np.linspace(0.1, 0.86, 14):  # ribs showing above the deck
        x, y, z = sec(t, 1)
        for e in (-1, 1):
            s.beam((x, 13.6, e * (half(t, 14) - 1.2)), (x, y + 0.5, e * (z - 1.1)), 0.7, WOOD_DARK)
    # Sprung planks: dark gaps with a rib across, and pale patches nailed over others.
    for t, q, e, wide, patched in ((0.3, 0.55, 1, 7, 0), (0.62, 0.45, 1, 6, 1), (0.45, 0.72, -1, 8, 0), (0.7, 0.6, -1, 6, 1), (0.2, 0.4, -1, 6, 1), (0.5, 0.3, 1, 8, 0)):
        a, b = np.array(sec(t, q)), np.array(sec(t, q + 0.12))
        n = np.array((0, a[1] - b[1], b[2] - a[2])) * -1
        n = np.array((0, -(b[2] - a[2]), b[1] - a[1])) / np.linalg.norm(b - a)
        mid, up = (a + b) / 2 + n * 0.55, (b - a) / np.linalg.norm(b - a)
        for k in range(3 if patched else 1):
            c = mid + up * (k - 1) * 1.15 * patched
            s.hull([((c[0] + f * wide / 2 * (1 - 0.13 * k)), c[1] + up[1] * g + n[1] * h, e * (c[2] + up[2] * g + n[2] * h)) for f in (-1, 1) for g in ((-0.5, 0.5) if patched else (-1.3, 1.3)) for h in (-0.5, 0.15 if patched else -0.05)], DECK[k] if patched else 0x231A16)
        if not patched:
            for f in (-0.25, 0.25):
                s.beam(*[(c[0] + f * wide, c[1], e * c[2]) for c in (mid - up * 1.5 - n * 0.1, mid + up * 1.5 - n * 0.1)], 0.6, WOOD_DARK)
    for x in (-14, 2, 16):  # shores and blocks
        t = x / 68 + 0.5
        for e in (-1, 1):
            y = 9.4
            s.beam((x, -12, e * 17), (x, y, e * (half(t, y) + 0.6)), 1.3, WOOD_DARK).box((x, y, e * (half(t, y) + 0.7)), (3, 1.4, 1), WOOD)
            s.box((x, -3.6, e * 17), (3, 3, 3), STONE).box((x, -2, e * 17), (3.6, 0.6, 3.6), STONE_DARK)
        for k in range(3):
            s.box((x, -11.3 + k * 4.4, 0), (4 - 0.5 * k, 4.4, 9 - k), WOOD_DARK if k % 2 else WOOD, yaw=4 - 4 * k)
    # Bow: head timbers, bowsprit, figurehead, cathead and anchor
    s.beam((28, 23, 0), (50, 36, 0), 1.6, WOOD, 8).beam((44, 32.4, 0), (55, 39, 0), 0.9, WOOD_PALE, 8)
    for x in (33, 38):
        s.ring((x, 23 + (x - 28) * 0.59, 0), 1.1, 0.4, ROPE, 8, "x")
    s.hull([(36.4, 18, z) for z in (-0.9, 0.9)] + [(35, 21.5, z) for z in (-1, 1)] + [(39.6, 24.6, z) for z in (-0.7, 0.7)] + [(38.2, 25.6, 0)], TEAL)
    s.rock((40, 25.8, 0), (2.2, 2.6, 2.1), GOLD, 5, 16).hull([(38.6, 24.2, z) for z in (-1.4, 1.4)] + [(39.6, 26.8, z) for z in (-0.8, 0.8)] + [(37.4, 23, z) for z in (-1.2, 1.2)], CORAL_DARK)
    s.beam((26, 21.6, 6), (27, 22.4, 12.4), 1, WOOD_DARK).rope((27, 22, 12), (27, 11, 11.5), 0, 0.35, 2, DARK)
    with s.at(27, 1.8, 11.6, 90):
        anchor(s, 9)
    # Deck: hatch, capstan, casks, coils
    s.box((6, 14.4, 0), (7, 1.2, 6), WOOD_DARK)
    for k in range(5):
        s.box((6, 15.1, -2.2 + k * 1.1), (6.4, 0.3, 0.4), WOOD_PALE).box((3.4 + k * 1.3, 15.15, 0), (0.4, 0.3, 5.4), WOOD_PALE)
    s.lathe([(1.4, 14), (1, 15), (0.9, 16.4), (1.7, 16.8), (1.7, 17.8), (1.2, 18)], WOOD, 12, (21, 0, 0))
    for k in range(3):
        s.beam((21 + 3.4 * math.cos(k * 1.05), 17.3, 3.4 * math.sin(k * 1.05)), (21 - 3.4 * math.cos(k * 1.05), 17.3, -3.4 * math.sin(k * 1.05)), 0.4, WOOD_PALE)
    s.barrel((-9, 14, 6), 1.6, 4, WOOD, DARK).barrel((-12.4, 14, 6.6), 1.5, 3.8, WOOD_PALE, DARK).coil(12, 14, -5, 1.7, 4)
    # Masts
    s.lathe([(1.5, 13), (1.35, 20), (1.6, 20.1), (1.6, 21), (1.3, 21.1), (1.15, 38), (1.7, 38.6), (1.5, 39), (0.9, 41), (0.3, 42.4)], (WOOD, GOLD, GOLD, WOOD, WOOD, WOOD, GOLD, 0x5B3C28, WOOD_PALE), 12, (-2, 0, 0))
    s.beam((-2, 39.4, 0), (6, 47, 3), 1.5, WOOD, 8).beam((6, 47, 3), (8.4, 47.4, 4), 0.9, WOOD_PALE, 5)
    s.beam((-2, 33, -13), (-2, 34.6, 13), 1.1, WOOD, 8).loose("TH_SALVAGE_SAIL", (-1.2, 33.6, 0))
    s.lathe([(1.2, 13), (1, 22), (1.2, 22.1), (1.2, 23), (0.9, 23.1), (0.6, 30)], (WOOD, GOLD, GOLD, WOOD, WOOD), 10, (17, 0, 0))
    s.rope((17, 29, 0), (50, 36, 0), 1.2, 0.35, 6).rope((-2, 38, 0), (17, 24, 0), 1.5, 0.35, 5).rope((-2, 38, 0), (-28, 26, 0), 1.5, 0.3, 5)
    for e in (-1, 1):  # shrouds
        feet = [(x, 17.6, e * 11.4) for x in (-7, -4, -1)]
        for f in feet:
            s.beam(f, (-2, 37.6, e * 1.2), 0.36, DARK, 3)
        for k in range(1, 9):
            p, q = [tuple(np.array(f) + (np.array((-2, 37.6, e * 1.2)) - f) * k / 10) for f in (feet[0], feet[2])]
            s.beam(p, q, 0.26, ROPE, 3)
    s.loose("TH_GULL_PERCHED", (48, 35.6, 0), 0).loose("TH_GULL_PERCHED", (-2, 35, 9), 200)
    return s


def salvage():
    """The Salvage Yard: the galleon is entered through her stern, which is the shopfront."""
    s = Port()
    s.box((0, -1.6, 1), (23, 5, 14), STONE_DARK).course(23, 16, -0.6, 1.4, proud=0.8)
    s.hull([(x * k, y, z) for x in (-1, 1) for k, y in ((10.4, 0.6), (12.6, 13)) for z in (-6, 7)], WOOD)
    s.hull([(x * k, y, z) for x in (-1, 1) for k, y, f in ((12.6, 13, 7), (12.2, 24, 8.4)) for z in (-6, f)], NAVY)
    s.hull([(x * k, y, z) for x in (-1, 1) for k, y, f in ((12.2, 24, 8.4), (10, 33, 9.4)) for z in (-5, f)], CORAL_DARK)
    for k in range(7):  # planking of the lower stern
        y = 1.3 + k * 1.7
        e = 10.4 + (y - 0.6) * 0.177
        for f in (-1, 1):
            s.hull([(f * x, y + a, z) for x in (4.4, e + 0.15) for a in (0, 1.55) for z in (6.8, 7.3 if a == 0 else 7.12)], (WOOD, 0x6E4B32, 0x83603F)[k % 3])
            s.hull([(f * (e + b), y + a, z) for a, b in ((0, 0.45), (1.55, 0.3), (0, -0.4), (1.55, -0.4)) for z in (-6, 6.9)], (0x6E4B32, WOOD, 0x83603F)[k % 3])

    def ledge(y, w, h, z=0.8):
        s.box((0, y, z), (w, h, 14.6), GOLD).box((0, y + h * 0.5 + 0.15, z), (w + 0.8, 0.35, 15.2), GOLD)
        for k in range(int(w / 1.7)):  # carved blocks under it
            s.box((-w / 2 + 0.9 + k * 1.7, y - h * 0.5 - 0.35, z + 7.1), (0.8, 0.7, 0.7), GOLD)
    ledge(13, 26.6, 1.0)
    ledge(23.8, 26, 1.0, 1.8)
    s.hull([(x, y, z) for x, y in ((-10.8, 32.8), (10.8, 32.8), (-7, 36.4), (7, 36.4), (0, 39)) for z in (-1, 10.2)], WOOD)
    for (x, y), (u, v) in zip(((-11, 33), (-7.2, 36.7), (0, 39.3), (7.2, 36.7)), ((-7.2, 36.7), (0, 39.3), (7.2, 36.7), (11, 33))):
        s.hull([(a, b + c, z) for a, b in ((x, y), (u, v)) for c in (-0.5, 0.45) for z in (9.6, 11)], GOLD)
        s.tiles(*(((x, y, 9.8), (x, y, -1.4), (u, v, -1.4), (u, v, 9.8)) if x > u else ((x, y, -1.4), (x, y, 9.8), (u, v, 9.8), (u, v, -1.4)) if x < 0 else ((u, v, 9.8), (u, v, -1.4), (x, y, -1.4), (x, y, 9.8))), 2, 2.4, (WOOD, 0x6E4B32, WOOD_DARK), 0.4)
    s.box((0, 33, 3.4), (22, 1.0, 14), GOLD)
    s.hull([(x, y, z) for x, y in ((-5, 34), (5, 34), (3.6, 36), (0, 37.4), (-3.6, 36)) for z in (10, 10.7)], NAVY)  # crest: a rising sun
    s.lathe([(1.4, 0), (1.4, 0.5)], GOLD, 12, (0, 34.2, 10.6))
    for k in range(5):
        a = math.pi * (k + 1) / 6
        s.beam((1.7 * math.cos(a), 34.4 + 1.7 * math.sin(a), 10.8), (3 * math.cos(a), 34.4 + 2.6 * math.sin(a), 10.8), 0.4, GOLD)
    for k in range(3):  # stern lanterns
        x, y = (k - 1) * 8.4, 34.4 if k != 1 else 39.4
        s.beam((x, y - 0.6, 8), (x, y + 2.2, 10), 0.6, GOLD, 6).lathe([(0.4, 1.8), (1.5, 2.6), (1.5, 2.9), (0.5, 3)], GOLD, 10, (x, y, 10))
        s.lathe([(1.7, 6.1), (1.2, 6.8), (0.5, 7.4), (0.25, 8.4)], GOLD, 10, (x, y, 10))
        for j in range(6):
            a = j * math.pi / 3
            s.beam((x + 1.25 * math.cos(a), y + 2.8, 10 + 1.25 * math.sin(a)), (x + 1.5 * math.cos(a), y + 6.2, 10 + 1.5 * math.sin(a)), 0.2, GOLD)
        s.loose("TH_LAMP_LIGHT_GLOW", (x, y + 3, 10), scale=1.3)
    for k in range(5):  # gallery windows, leaning with the stern
        with s.at((k - 2) * 4.7, 18.6, 7.95):
            s.window(2.9, 5.6, GOLD, bool(k % 2), sill=False)
        if k < 4:
            s.box(((k - 1.5) * 4.7, 18.6, 8.1), (0.7, 9, 0.9), GOLD)
    for k in range(4):
        with s.at((k - 1.5) * 4.7, 28.4, 9.15):
            s.window(2.8, 4.6, GOLD, not k % 2, sill=False)
    for k in range(13):  # gallery floor and rail
        s.box((-12 + k * 2, 14.5, 8.9), (1.92, 0.5, 4), DECK[k % 3])
        s.lathe([(0.3, 14.7), (0.42, 15.6), (0.2, 16.2), (0.3, 17.4)], WHITE, 6, (-12 + k * 2, 0, 10.4))
    s.box((0, 17.6, 10.4), (25.4, 0.5, 0.9), GOLD)
    for x in (-9, -3, 3, 9):
        s.hull([(x + e, y, z) for e in (-0.4, 0.4) for y, z in ((14.2, 7), (14.2, 10.4), (11.6, 7))], GOLD)
    with s.at(0, 0.8, 7.2):
        s.arch(8, 7.4, 4, 1.4, 1.6, WOOD_DARK, fill=DARK, n=6)
        s.door("TEAL", GOLD)
        for k in range(6):  # gangplank
            s.box((0, -0.3 - 0.13 * k, 1.4 + k * 1.3), (11 - 0.3 * (k % 2), 0.6, 1.2), DECK[k % 3])
    for e in (-1, 1):  # portholes
        with s.at(e * 8.4, 7.6, 7.3):
            s.ring((0, 0, 0.4), 2, 0.8, GOLD, 14, "z")
            s.window(2.6, 2.6, GOLD, True, sill=False, hood=False)
    with s.at(12.4, 11, 4, 90):
        s.beam((0, 0.4, 0), (0, 0.4, 6), 0.4, DARK).beam((0, 2.6, 0), (0, 0.6, 4.6), 0.26, DARK).loose("TH_SALVAGE_SIGN", (0, 0.2, 3.6), 90)
    s.beam((0, 33, -0.4), (0, 49, -2), 0.7, WOOD_PALE, 8).lathe([(0.7, 49), (0.2, 50.2)], GOLD, 8, (0, 0, -2)).loose("TH_SALVAGE_ENSIGN", (0.3, 46, -1.7), 0)
    # Finds stacked on either hand: anchor, wheel, figurehead, casks
    with s.at(16.4, 0, 10, 20):
        anchor(s, 12)
    with s.at(-16.6, 0, 11, -24):
        s.box((0, 0.4, 0), (6, 1.4, 4), WOOD_DARK).box((0, 1.5, 0), (4.6, 1, 3), WOOD)
        for z in (-1.5, 1.5):
            s.beam((-1.6, 1.6, z), (0, 7, z), 0.7, WOOD).beam((1.6, 1.6, z), (0, 7, z), 0.7, WOOD)
        s.beam((0, 6.8, -2), (0, 6.8, 2), 0.7, DARK, 8).loose("TH_SALVAGE_WHEEL", (0, 6.8, 0))
    s.crate((19, -0.4, 0), 4.4, WOOD_PALE, WOOD_DARK, 20).crate((18.6, 3.6, 0.4), 2.8, WOOD_PALE, WOOD, 48, GOLD).crate((-19, -0.4, 1), 3.8, WOOD_PALE, WOOD_DARK, -16, ROPE)
    s.barrel((-20, -0.4, 6), 1.7, 4.4, WOOD, DARK).barrel((21.6, -0.4, 5), 1.6, 4.2, WOOD_PALE, DARK).coil(-14, -0.2, 16, 1.6, 3)
    for k in range(4):  # spars and oars leaning
        s.beam((13.6 + k * 0.8, -0.6, 7.6 + 0.3 * k), (12.6 + 0.3 * k, 10.6 - k, 5.6 + 0.4 * k), 0.42, DECK[k % 3], 6)
    with s.at(0, 3.4, -33, 90):
        s.loose("TH_SALVAGE_SHIP")
    return s


def anchor(s, h):
    """Standing anchor h studs tall."""
    s.beam((0, 0.6, 0), (0, h, 0), h * 0.085, DARK, 8)
    s.beam((-h * 0.3, h * 0.84, 0), (h * 0.3, h * 0.84, 0), h * 0.08, WOOD_DARK, 6)
    for x in (-0.2, 0.2):
        s.box((h * x, h * 0.84, 0), (h * 0.025, h * 0.1, h * 0.1), DARK)
    s.ring((0, h * 1.05, 0), h * 0.09, h * 0.035, DARK, 12, "z")
    s.ring((0, h * 0.42, 0), h * 0.4, h * 0.08, DARK, 14, "z", (200, 340))
    for e in (-1, 1):
        s.hull([(e * h * x, h * y, z) for x, y in ((0.31, 0.36), (0.46, 0.3), (0.42, 0.48)) for z in (-h * 0.07, h * 0.07)], DARK)


def beacon():
    """The Beacon Mast."""
    s = Port()
    s.lathe([(14.4, -5), (14, 1), (12.4, 1.2), (11.7, 11), (12.8, 11.4), (12.8, 13.2), (11.4, 13.2)], (STONE_DARK, STONE_DARK, WHITE, SHELL, SHELL, WOOD_PALE), 24)
    r = s.rng
    for y, h, rad, n in ((-2.6, 1.8, 14.2, 20), (-0.8, 1.8, 14, 22), (1, 1.6, 12.6, 20)):  # footing stones
        for k in range(n):
            with s.at(yaw=360 * k / n + y * 9 + r.uniform(-1.5, 1.5)):
                s.box((0, y + h / 2, rad - 0.6), (2 * math.pi * rad / n - 0.15, h - 0.12, 1.6 + r.uniform(0, 0.35)), STONES[int(r.integers(4))])
    s.lathe([(12.45, 4.8), (12.25, 7.6)], CORAL, 24)
    for k in range(16):  # corbels under the walk
        with s.at(yaw=22.5 * k):
            s.box((0, 10.7, 12.2), (0.9, 1.4, 1.4), SHELL)
    with s.at(yaw=0), s.at(0, 1.2, 12.2):
        s.arch(5.4, 6.2, 2.8, 1.2, 1.2, SHELL, fill=DARK, n=5)
        s.door("BLUE", SHELL, h=6.6)
        s.box((0, -0.7, 2), (9, 1.4, 4), STONE).box((0, -1.5, 4.4), (10.4, 1.2, 3), STONE_DARK)
    for a in (75, 180, 285):
        with s.at(yaw=a), s.at(0, 7.4, 12.1):
            s.window(2.4, 3, SHELL, a != 180)
    for k in range(24):
        a = math.radians(15 * k + 7.5)
        s.lathe([(0.45, 13.1), (0.55, 14), (0.3, 14.8), (0.42, 16.2)], WHITE, 6, (11.8 * math.cos(a), 0, 11.8 * math.sin(a)))
    s.ring((0, 16.4, 0), 11.8, 0.6, WHITE, 24)
    for k in range(20):  # planked walk
        a = 2 * math.pi * k / 20
        s.hull([(math.cos(a + b) * q, y, math.sin(a + b) * q) for b in (0.012, 0.3) for q in (3.6, 11.2) for y in (13, 13.45)], DECK[k % 3])
    s.lathe([(4, 13), (3.2, 16), (2.5, 16.4), (2.3, 34), (2.7, 34.1), (2.7, 35.4), (2.25, 35.5), (2.0, 58), (2.9, 58.4), (2.9, 60), (1.7, 60.2), (1.6, 70), (1.9, 70.1), (1.9, 71), (1.5, 71.1), (1.3, 84), (0.6, 104)],
            (WOOD_DARK, GOLD, WOOD, GOLD, ROPE, GOLD, WOOD, GOLD, GOLD, GOLD, WOOD, GOLD, ROPE, GOLD, WOOD, WHITE), 14)
    for k in range(6):  # wedges at the foot
        with s.at(yaw=60 * k):
            s.hull([(e, y, z) for e in (-0.7, 0.7) for y, z in ((13.3, 5.6), (13.3, 2.6), (18, 2.4))], WOOD)
    # Main top: a small platform where the lower mast ends
    s.lathe([(2.4, 57.4), (5.2, 59.6), (5.2, 60.2), (2, 60.3)], (WOOD_DARK, WOOD, WOOD_PALE), 12)
    # Yards; the sails hang on them, square to the front
    for y, half, drop, foot, bulge, cloth in ((54, 25, 27, 28, 6, "MAINSAIL"), (79, 17, 16, 21, 4.4, "TOPSAIL")):
        for e in (-1, 1):
            s.hull([(x * e, y + math.cos(a) * q, 2.4 + math.sin(a) * q) for x, q in ((0, 0.95), (half, 0.45)) for a in np.arange(8) * math.pi / 4], WOOD)
            s.rope((e * half, y, 2.4), (0, y + 13, 0.8), 0.4, 0.3, 3).rope((e * half, y, 2.4), (e * 9, y - 1.2, 2.6), 1.2, 0.2, 4)
            for x in (0.15, 0.55):
                s.ring((e * x * half, y, 2.4), 0.95 - 0.4 * x, 0.3, ROPE, 8, "x")
            u = foot * 0.95
            s.rope((e * u, y - 1.1 - drop, 2.4 + 0.7 + bulge * 0.35), (e * 11, 14, 4), 1.4, 0.32, 4)
        s.box((0, y, 1.6), (2.4, 2.2, 1.8), DARK)
        s.loose(f"TH_BEACON_{cloth}", (0, y, 2.4))
    # Shrouds with rungs
    for e in (-1, 1):
        legs = [((e * 11.4, 13, z), (e * 1.8, 58.6, z * 0.16)) for z in (-7, -2.4, 2.2)]
        for a, b in legs:
            s.beam(a, b, 0.42, DARK, 4).box((a[0], 14.2, a[2]), (0.9, 1.4, 0.9), WOOD_DARK)
        for k in range(1, 17):
            t = k / 18
            p, q = [tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) for a, b in (legs[0], legs[2])]
            s.beam(p, q, 0.3, ROPE, 3)
        for z in (-3.4, 3.4):  # topmast stays
            s.beam((e * 4.9, 60, z), (e * 1, 83, z * 0.2), 0.28, DARK, 3)
    # Crow's nest: staves, hoops, an iron basket holding the fire
    s.lathe([(1.6, 84), (3.8, 86.2), (4, 86.6), (1.4, 86.7)], (WOOD_DARK, WOOD, WOOD_PALE), 14)
    for k in range(14):
        a = 2 * math.pi * k / 14
        s.hull([(math.cos(a + b) * q, y, math.sin(a + b) * q) for b in (-0.2, 0.2) for y, r0 in ((86, 4.0), (91 + 0.35 * (k % 2), 5)) for q in (r0 - 0.5, r0)], DECK[k % 3])
    s.ring((0, 87.4, 0), 4.35, 0.4, GOLD, 14).ring((0, 90, 0), 4.85, 0.4, GOLD, 14)
    for k in range(8):
        a = math.pi * k / 4 + 0.2
        s.beam((math.cos(a) * 2.2, 86.8, math.sin(a) * 2.2), (math.cos(a) * 3.9, 93.6, math.sin(a) * 3.9), 0.34, DARK)
    s.ring((0, 92.6, 0), 3.65, 0.32, DARK, 14).lathe([(2.2, 86.7), (3.0, 89.6), (1.2, 89.7)], DARK, 12)
    s.loose("TH_BEACON_COALS_GLOW", (0, 89.8, 0)).loose("TH_BEACON_FIRE_GLOW", (0, 90, 0))
    s.loose("TH_BEACON_PENNANT", (0.3, 102.4, 0), 0, 0.95).lathe([(0.55, 103.6), (1.0, 104.2), (0.55, 104.8), (0.15, 105.8)], GOLD, 10)
    # Gulls round the masthead, clear of the yards, each on its own circle and height
    for k, (r0, y, a) in enumerate(((33, 70, 20), (38, 98, 100), (42, 86, 160), (46, 108, 215), (51, 76, 290), (56, 92, 335))):
        x, z = r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))
        s.loose("TH_GULL", (x, y, z), math.degrees(math.atan2(x, z)), 1.25)
    return s


# ---------------------------------------------------------------- quayside things
def dory():
    s = Port()
    s.clinker(17, 6.4, 3, (BLUE, WHITE, WHITE, CORAL), WOOD_PALE, strakes=4, rows=7, thick=0.35, lap=0.12, rail=WOOD, at=(0, 0.3, 0))
    for x, w in ((-4.6, 4.2), (-0.8, 5.4), (3.2, 4.6)):
        s.box((x, 2.4, 0), (1.3, 0.28, w), WOOD)
    for e in (-1, 1):  # oars, rowlocks, ribs
        s.beam((-6, 2.8, e * 1.2), (5.4, 3.2, e * 1.9), 0.3, WOOD_PALE, 6).box((-6.8, 2.8, e * 1.2), (2.4, 0.16, 0.8), CORAL, roll=-2)
        s.box((0.6, 3.5, e * 3.0), (0.6, 0.7, 0.3), DARK)
        for x in (-5, -2.6, 1.2, 4.4):
            s.beam((x, 0.7, e * 0.6), (x, 2.7, e * (2.6 - abs(x) * 0.12)), 0.22, WOOD, 3)
    s.box((-1, 0.2, 0), (3, 1.2, 4.4), WOOD_DARK).box((3.4, 0.1, 0), (1.4, 0.9, 3.6), WOOD_DARK)  # chocks
    s.coil(5.4, 1.4, 0, 0.8, 2)
    return s.rock((-3.2, 1.2, 0.6), (1.3, 0.9, 1.3), CORAL, 2, 12)


def dory_up():
    """Turned over on trestles for scraping."""
    s = Port()
    s.clinker(18, 7, 3.4, (TEAL, TEAL, WHITE, NAVY), WOOD, strakes=4, rows=7, thick=0.4, lap=0.13, rail=WOOD_PALE, flip=True, at=(0, 3.4, 0))
    for x in (-5, 4.6):
        s.box((x, 2.9, 0), (0.8, 0.8, 8), WOOD_DARK)
        for e in (-1, 1):
            s.beam((x - 1.1, -0.6, e * 3.6), (x, 3, e * 3), 0.55, WOOD).beam((x + 1.1, -0.6, e * 3.6), (x, 3, e * 3), 0.55, WOOD)
            s.box((x, 1.2, e * 3.35), (1.6, 0.35, 0.4), WOOD_DARK)
    s.lathe([(0.9, 0), (0.75, 0.3), (0.85, 1.5), (0.95, 1.6)], (DARK, 0x55595A, DARK), 10, (0.4, -0.1, 5.2)).beam((0.2, 1.4, 5.2), (1.4, 2.6, 5.8), 0.2, WOOD_PALE, 5)  # tar pot
    s.ring((0.4, 1.7, 5.2), 0.8, 0.12, DARK, 8, "z", (0, 180))
    return s


def smack():
    """Fishing boat afloat, waterline at y = 0: hull, tan sail and gear rock as one."""
    s = Port()
    s.clinker(34, 11.5, 6.4, (WHITE, NAVY, NAVY, NAVY, CORAL_DARK), WOOD_PALE, strakes=7, rows=13, rise=1.55, thick=0.5, lap=0.18, rail=WOOD, at=(0, -2.2, 0))
    sec = Port.lines(34, 11.5, 6.4, 1.55)
    for k in range(9):
        t = 0.08 + k * 0.095
        s.box(((t - 0.5) * 34, 1.7, 0), (3.1, 0.4, 2 * sec(t + 0.04, 0.72)[2] - 0.7), DECK[k % 3])
    s.box((-9, 3.6, 0), (6, 3.6, 5.4), WHITE).box((-9, 5.6, 0), (7, 0.5, 6.4), CORAL_DARK).box((-5.9, 3.6, 0), (0.3, 2.6, 2), WOOD_DARK)
    s.lathe([(0.55, 1.5), (0.5, 14), (0.25, 27)], WOOD, 10, (3, 0, 0)).beam((2.6, 7.6, 0), (-13, 8.6, 0), 0.5, WOOD, 6).beam((2.6, 17, 0), (-9, 26, 0), 0.45, WOOD, 6)
    s.beam((14, 5.4, 0), (23, 7.6, 0), 0.6, WOOD, 6).rope((23, 7.6, 0), (3, 26.4, 0), 0, 0.2, 1)
    s.sheet(lambda u, v: (2.4 - u * (11 + 4.4 * v), 17 + 9 * u - v * (9 + 8.4 * u), 0.2 + 2.0 * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + v * 0.7))), 6, 5, lambda i, j: (0xA0573D, 0x93503A, 0xAA6245)[(i + 2 * j) % 3], (0, 0, 0.18))
    s.sheet(lambda u, v: (3.8 + (18.4 * v) * (1 - u) + 0.6 * u, 24.6 - 17 * v + 1.2 * u * v, 0.2 + 1.5 * math.sin(math.pi * u) * v), 4, 5, lambda i, j: (WHITE, 0xC2B596)[(i + j) % 2], (0, 0, 0.16))
    for e in (-1, 1):
        s.rope((3, 25, 0), (0.5, 4.4, e * 5.3), 0, 0.2, 1, DARK)
        for x in (-4, 5):
            s.ring((x, 2.4, e * 6.1), 0.9, 0.5, DARK, 10, "z")
    s.crate((-1.4, 1.9, 2), 2.2, WOOD_PALE, WOOD, 8, SILVER).crate((0.6, 1.9, -2.2), 2.4, WOOD_PALE, WOOD, -12).coil(9.6, 1.9, 0, 1, 2)
    return s


def net_rack():
    s = Port()
    for x in (-8, 0, 8):
        s.box((x, 4.4, 0), (0.9, 10.8, 0.9), WOOD_DARK).box((x, 10.1, 0), (1.3, 0.5, 1.3), WOOD)
        for e in (-1, 1):
            s.beam((x, 4.6, 0), (x, -0.6, e * 3), 0.5, WOOD_DARK)
        if x:
            s.beam((x, 6.6, 0), (x * 0.6, 9.4, 0), 0.5, WOOD)
    s.beam((-9.4, 9.6, 0), (9.4, 9.6, 0), 0.6, WOOD, 6)
    s.crate((4.6, -0.1, 3.4), 2.6, WOOD_PALE, WOOD, 22, ROPE)
    return s.loose("TH_NET_RACK_NETS", (0, 9.7, 0))


def pots():
    """Stacked crab pots, floats and a coil."""
    s = Port()
    for x, y, z, yaw in ((0, 0, 0, 8), (4.6, 0, 0.6, -10), (2.2, 2.75, 0.2, 4)):
        with s.at(x, y - 0.1, z, yaw):
            for k in range(4):
                s.box((-1.65 + k * 1.1, 0.15, 0), (0.6, 0.3, 3.1), WOOD)
            for a in (-1.9, 0, 1.9):  # bent hoops
                s.ring((a, 0.3, 0), 1.4, 0.3, WOOD_DARK, 4, "x", (0, 180), wide=0.32)
            hoop = lambda u, v: (-1.9 + 3.8 * u, 0.3 + 1.32 * math.sin(math.pi * v), 1.32 * math.cos(math.pi * v))  # noqa: E731
            s.net(hoop, 2, 2, 0.17)
    for x, z, c in ((-2.8, 0.4, CORAL), (-3.4, 2.4, WHITE), (4.6, 3.4, CORAL)):
        s.lathe([(0.3, 0), (1, 0.7), (1.05, 1.1), (1, 1.6), (0.3, 2.3)], (c, WHITE, WHITE, c), 10, (x, -0.1, z)).beam((x, 2, z), (x, 3.4, z), 0.2, WOOD_PALE, 5)
    return s.coil(7.6, -0.1, 2.6, 1.5, 2)


def lamp():
    s = Port()
    s.lathe([(1.9, -1), (1.8, 0.7), (1.4, 0.8), (1.3, 1.7), (0.75, 2)], (STONE_DARK, STONE, STONE, STONE), 8)
    s.lathe([(0.7, 1.8), (0.55, 3), (0.5, 10.2), (0.75, 10.6), (0.4, 11.2)], WHITE, 8)
    s.lathe([(0.62, 4.4), (0.68, 4.5), (0.68, 5.6), (0.6, 5.8)], CORAL, 8)
    s.beam((-1.4, 10, 0), (1.4, 10, 0), 0.26, DARK, 6)
    s.lathe([(0.5, 11.1), (1.35, 11.7), (1.35, 12), (0.7, 12.05)], NAVY, 8).lathe([(2.2, 14.3), (1.8, 14.9), (0.75, 16.1), (0.4, 16.4), (0.1, 18)], (NAVY, NAVY, GOLD, GOLD), 8)
    for k in range(6):
        a = k * math.pi / 3
        s.beam((math.cos(a) * 1.15, 11.9, math.sin(a) * 1.15), (math.cos(a) * 1.5, 14.7, math.sin(a) * 1.5), 0.2, NAVY)
    return s.loose("TH_LAMP_LIGHT_GLOW", (0, 12.05, 0))


def fence():
    """Eight studs of rope and post, short enough to follow the ground."""
    s = Port()
    for x in (-4, 4):
        s.lathe([(0.75, -2.4), (0.65, 0.5), (0.5, 0.7), (0.48, 3.4), (0.8, 3.7), (0.8, 4.1), (0.3, 4.6)], (STONE, STONE, WHITE, WHITE, CORAL, CORAL), 6, (x, 0, 0))
    for h in (3.0, 1.6):
        s.rope((-3.6, h, 0), (3.6, h, 0), 0.95, 0.4, 4)
    return s


def rubble():
    """Fallen stones and weeds that gather at the foot of a wall; the wall is on -Z."""
    s = Port()
    for k, (x, z, w, h) in enumerate(((-2.3, 0.1, 2.9, 2.0), (0.4, 0.5, 2.1, 1.3), (2.3, -0.1, 2.5, 1.7), (3.9, 0.9, 1.3, 0.8), (-0.9, 1.6, 1.2, 0.7), (-4.0, 1.0, 1.1, 0.8))):
        s.rock((x, h * 0.12, z), (w, h * 1.7, w * 0.85), STONES[k % 4], 40 + k, 9)
    weeds(s, ((-0.9, 0.4), (1.5, 0.9), (3.4, 0.1), (-3.6, 0.2)), 5)
    return s


def weeds(s, spots, seed):
    r = np.random.default_rng(seed)
    for x, z in spots:
        for k in range(5):
            a, h = k * 1.26 + r.uniform(0, 0.5), r.uniform(1.1, 2.1)
            c, d = math.cos(a), math.sin(a)
            s.hull([(x + c * 0.15 - d * 0.32, -0.5, z + d * 0.15 + c * 0.32), (x + c * 0.15 + d * 0.32, -0.5, z + d * 0.15 - c * 0.32), (x + c * 0.4, -0.5, z + d * 0.4), (x + c * h * 0.55, h, z + d * h * 0.55)], (0x8DA05E, 0x7C9854, 0xA3A768)[k % 3])


def driftwood():
    """Bleached timber washed up and stacked against a wall on -Z."""
    s = Port()
    for k, (a, b, w) in enumerate((((-4.4, 0.4, 0.6), (3.2, 0.7, 0.1), 1.1), ((-3, 0.3, 1.8), (4.6, 0.2, 1.3), 0.9), ((-3.8, 1.3, 0.8), (2.4, 1.6, 0.9), 0.8), ((0.6, -0.3, 2.9), (3.6, 3.7, -0.2), 0.55))):
        s.beam(a, b, w, (0xA1917A, 0x8F806B, 0xB0A189, 0x978672)[k], 7)
    s.beam((1.4, 0.8, 0.6), (2.5, 2.5, 1.0), 0.45, 0xA1917A, 5).rock((-4.6, 0, 1.9), (1.8, 1.7, 1.6), STONE, 3, 12).rock((4.9, 0, 0.3), (2.2, 2, 1.8), STONES[1], 4, 12)
    weeds(s, ((-2.2, 2.3), (4.2, 1.9)), 8)
    return s


def drift():
    """Blown sand with beach grass, heaped to a wall on -Z and fading into the ground."""
    s, r, n = Port(), np.random.default_rng(3), 11
    rim = [(math.cos(a) * 6.2 * q, -0.9, math.sin(a) * 3.4 * q + 0.8) for a, q in zip(np.arange(n) * 2 * math.pi / n, r.uniform(0.8, 1.1, n))]
    mid = [(x * 0.62 + r.uniform(-0.3, 0.3), 0.42 + r.uniform(-0.1, 0.2), z * 0.6) for x, _, z in rim]
    pts = rim + mid + [(-0.9, 1.15, -0.5)]
    s.solid(pts, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)] + [list(range(n))], [(0xB3A871, 0xABA36C)[i % 2] for i in range(n)] + [(0xB9AD78, 0xB3A871)[i % 2] for i in range(n)] + [0xABA36C])
    weeds(s, ((-2.4, 0.2), (1.6, 0.4), (3.4, -0.2)), 9)
    return s.rock((3.6, 0.1, 1.2), (1.8, 1.5, 1.5), STONE, 6, 12)


def monument():
    """Anchor on a stone step: the square's meeting point."""
    s = Port()
    s.lathe([(6, -3), (5.8, 1), (4.6, 1.05), (4.4, 2.4), (3.2, 2.45), (3, 4), (2.6, 4.2)], (STONE_DARK, STONE, SHELL, STONE, WHITE, SHELL), 16)
    r = s.rng
    for y, h, rad, n in ((-0.4, 1.3, 5.9, 13), (1.1, 1.2, 4.55, 10), (2.5, 1.4, 3.1, 8)):
        for k in range(n):
            with s.at(yaw=360 * (k + 0.5 * (n % 2)) / n):
                s.box((0, y + h / 2, rad - 0.5), (2 * math.pi * rad / n - 0.14, h - 0.1, 1.2 + r.uniform(0, 0.25)), STONES[int(r.integers(3))])
    with s.at(0, 0, 3.2):
        s.box((0, 3.2, 0.35), (3, 1.1, 0.25), GOLD)
    with s.at(0, 3.6, 0):
        anchor(s, 13)
    links = [(0, 17.6, 0.4), (1.2, 14, 1.6), (0.8, 10, 1.4), (-0.6, 7, 1.7), (1.4, 5, 2.2), (3.4, 2.6, 3.4), (5.2, 0.9, 3.6)]
    for a, b in zip(links, links[1:]):  # chain wound down the shank
        s.rope(a, b, 0.2, 0.42, 2, 0x3B4650, 4)
    return s.loose("TH_GULL_PERCHED", (-3.4, 15.1, 0), 180)


def bench():
    s = Port()
    for x in (-3, 3):
        s.box((x, 0.9, 0), (0.7, 2, 2), WOOD).box((x, 2.8, -1), (0.6, 3.2, 0.5), WOOD, pitch=-8)
    for z in (-0.6, 0.2, 1):
        s.box((0, 2, z), (7.6, 0.35, 0.7), DECK[int(z * 5) % 3])
    for y in (3, 4):
        s.box((0, y, -1.0 - (y - 3) * 0.14), (7.4, 0.7, 0.3), BLUE, pitch=-8)
    return s


def handcart():
    s = Port()
    for k in range(5):
        s.box((0, 2.6, -1.8 + k * 0.9), (8, 0.35, 0.85), DECK[k % 3])
    for e in (-1, 1):
        s.box((0, 3.3, e * 2.3), (8, 1, 0.3), BLUE).beam((-4, 2.5, e * 1.8), (-9, 3.6, e * 1.5), 0.42, WOOD, 6).box((3.4, 1.2, e * 1.8), (0.5, 2.6, 0.5), WOOD)
        with s.at(-1, 1.9, e * 2.9):
            s.ring((0, 0, 0), 1.9, 0.42, WOOD_DARK, 14, "z").beam((0, 0, -0.4), (0, 0, 0.4), 0.8, DARK, 8)
            for k in range(4):
                a = k * math.pi / 4
                s.beam((1.8 * math.cos(a), 1.8 * math.sin(a), 0), (-1.8 * math.cos(a), -1.8 * math.sin(a), 0), 0.24, WOOD_PALE)
    s.beam((-9, 3.6, -1.6), (-9, 3.6, 1.6), 0.4, WOOD, 6)
    return s


def drying_line():
    s = Port()
    for x in (-8.2, 8.2):
        s.lathe([(0.4, -1.4), (0.32, 8.4)], WOOD, 8, (x, 0, 0)).box((x, 7.9, 0), (0.4, 0.4, 2.6), WOOD).beam((x, 4.4, 0), (x + math.copysign(2.2, x), -0.4, 0), 0.24, ROPE, 3)
    s.lathe([(1.2, 0), (1.5, 1.5)], WOOD_PALE, 10, (3, -0.1, 2)).rock((3, 1.5, 2), (2.3, 1.1, 2.3), WHITE, 3, 12)
    return s.loose("TH_WASHING_CLOTHES", (0, 7.9, 0))


def stand(t, mesh, u, v, face=(0, 0)):
    """A building at the level ground under its middle, with things gathered along its walls, fewest by the door."""
    t.put(mesh, u, v, face, y=t.on(u, v, 0)[1])
    yaw, r = math.degrees(math.atan2(face[0] - u, face[1] - v)), np.random.default_rng(abs(int(u * 31 + v)))
    if mesh in ("TH_FISH_HALL", "TH_INN"):  # open-sided or porched in front
        sides = ((180, 0.3), (90, -0.4), (180, -0.6), (270, 0.5))
    elif mesh == "TH_BEACON_MAST":
        sides = ()
        for k, a in enumerate((52, 118, 150, 228, 300)):
            p = turn((0, 0, 14.6), a + yaw)
            t.put(("TH_RUBBLE", "TH_DRIFT")[k % 2], u + p[0], v + p[2], yaw=a + yaw, check=None)
    else:
        sides = ((180, -0.7), (180, 0.45), (90, 0.75), (90, -0.5), (270, 0.1), (0, 0.86 if mesh != "TH_SALVAGE_YARD" else 3))
    a, b, c, d = PLAN[mesh]
    for k, (side, along) in enumerate(sides):
        if along > 1:
            continue
        along += r.uniform(-0.12, 0.12)
        x, z = {0: ((a + c) / 2 + along * (c - a) / 2, d), 180: ((a + c) / 2 + along * (c - a) / 2, b), 90: (c, (b + d) / 2 + along * (d - b) / 2), 270: (a, (b + d) / 2 + along * (d - b) / 2)}[side]
        out = turn((x, 0, z), yaw) + turn((0, 0, 1.0), yaw + side)
        t.put(("TH_RUBBLE", "TH_DRIFT", "TH_DRIFTWOOD")[int(r.integers(3)) if k else 0], u + out[0], v + out[2], yaw=yaw + side + r.uniform(-8, 8), check=None, scale=r.uniform(0.8, 1.1))


# Wall lines of each building, x0 z0 x1 z1.
PLAN = {"TH_HULL_HOUSE": (-15.7, -9.2, 15.7, 9.2), "TH_NET_LOFT_TEAL": (-8.2, -9.7, 8.2, 9.7), "TH_NET_LOFT_CORAL": (-8.2, -9.7, 8.2, 9.7), "TH_COTTAGE": (-13.2, -9.7, 20.8, 9.7),
        "TH_INN": (-17.7, -11.7, 17.7, 18), "TH_FISH_HALL": (-24.5, -14, 24.5, 14), "TH_SALVAGE_YARD": (-11.6, -6, 11.6, 9), "TH_BEACON_MAST": (-14, -14, 14, 14)}
PARTS.update(TH_SALVAGE_SHIP=(ship, {}), TH_INN_ROOF=(inn_roof, {}), TH_FISH_HALL_ROOF=(hall_roof, {}))


# ---------------------------------------------------------------- the outer town: fat timbers, swept roofs, horns and chains
SMALL, TALL, LONG, WIDE, HERO = (1.4, 1.4, 1.4), (1.4, 3.2, 1.4), (5, 1.2, 1.4), (3, 2, 2), (3, 4, 3)  # the sizes of display slots
MUTE, MUTE_DARK, MUTE_COOL, BONE, TARRED = 0x9A8F76, 0x716C5E, 0x6C7B80, 0xBDAE8A, (0x35424D, 0x2D3943, 0x3D4B56)


def light(s, w, h, lit=False, hood=CORAL, frame=WOOD_DARK):
    """Bold window: fat frame, one bar, a hood like a beak."""
    if lit:
        s.panes = s.panes or Port()
        s.panes.frame = s.frame
        s.panes.box((0, 0, 0.24), (w, h, 0.3), GLOW)
    else:
        s.box((0, 0, 0.2), (w, h, 0.3), 0x44697B)
    for e in (-1, 1):
        s.box((e * (w / 2 + 0.4), 0.1, 0.3), (0.9, h + 1.4, 1.1), frame)
    s.box((0, -h / 2 - 0.5, 0.6), (w + 2.8, 0.9, 1.9), frame).box((0, 0, 0.42), (0.45, h, 0.4), frame)
    return s.hull([(x, h / 2 + y, z) for x, y, z in ((-w / 2 - 1.5, 0.1, 0), (w / 2 + 1.5, 0.1, 0), (-w / 2 - 1.5, 0.1, 1.2), (w / 2 + 1.5, 0.1, 1.2), (0, 2.5, 0), (0, 1.7, 2.4), (0, 0.5, 2.0))], hood)


def footing(s, w, d, y=1.6):
    s.box((0, y / 2 - 2, 0), (w + 1.4, y + 3.9, d + 1.4), STONE_DARK).course(w + 1.9, d + 1.9, -0.7, y + 0.7, size=5.4, proud=1.0)
    return s.box((0, y, 0), (w + 2.4, 0.5, d + 2.4), SHELL)


def storey(s, w, d, y, h, colors, stone=False, beam=True):
    """One floor: limewashed stone, or lapped boards, between battered corner posts and under a crossed beam."""
    if stone:
        s.box((0, y + h / 2, 0), (w, h, d), colors[0], top=0.97).quoins(w, h - 0.2, d, y, step=2.7)
    else:
        s.box((0, y + h / 2, 0), (w - 0.6, h, d - 0.6), colors[0])
        for k in range(round(h / 2.1)):
            q = h / round(h / 2.1)
            s.box((0, y + (k + 0.5) * q, 0), (w + 0.5, q, d + 0.5), colors[k % len(colors)], top=1 - 0.8 / w)
        for x in (-1, 1):
            for z in (-1, 1):
                s.hull([(x * (w / 2 + a * q), y + v, z * (d / 2 + b * q)) for v, q in ((-1.2, 1.25), (h, 0.7)) for a in (-1, 1) for b in (-1, 1)], WOOD_DARK)
    if beam:
        for e in (-1, 1):
            s.box((0, y + h, e * (d / 2 + 0.3)), (w + 4.4, 1.5, 1.4), WOOD).box((e * (w / 2 + 0.3), y + h - 0.1, 0), (1.4, 1.5, d + 4.4), WOOD_DARK)
    return s


def sweep(w, d, rise, colors, trim=WOOD_DARK, horn=GOLD, lift=2.6, over=2.2, ends=1.8, rows=5, size=3.6, wall=WHITE, prow=0.14):
    """A roof by itself, origin at the middle of the wall tops, ridge along X: the eaves kick out and the ridge climbs to a horn at
    either gable, as a hull rises to stem and stern."""
    s, half, reach = Port(), d / 2 + over, w / 2 + ends
    f = lambda v: 0.42 * v + 0.58 * v * v  # noqa: E731
    low = f(over / half)

    def at(u, v, side, up=0.0):
        return np.array((u * reach * (1 + prow * v * abs(u)), rise * (f(v) - low) / (1 - low) + lift * abs(u) ** 3 * (0.2 + 0.8 * v) + up, side * half * (1 - v)))
    for side in (-1, 1):
        s.sheet(lambda u, v: at(2 * u - 1, v, side, -0.55), 6, 4, lambda i, j: WOOD_DARK, (0, 0.5, 0))  # noqa: B023
        for k in range(rows):
            n = max(3, round(2 * reach / size)) + k % 2
            cut = np.r_[-1, -1 + 2 * (np.arange(1, n) + s.rng.uniform(-0.16, 0.16, n - 1)) / n, 1]
            for a, b in zip(cut, cut[1:]):
                slip, up = s.rng.uniform(-0.03, 0.03), 0.6 * s.rng.uniform(0.8, 1.3)
                s.hull([at(u, max(0, k / rows + slip) - (0.03 if not k else 0), side, h) for u in (a, b) for h in (-0.1, up)] + [at(u, min(1, (k + 1.2) / rows), side, h) for u in (a, b) for h in (-0.1, 0.12)],
                       colors[int(s.rng.integers(len(colors)))])
        for e in (-1, 1):  # barge boards, and the wall under them
            for a, b in ((-0.05, 0.3), (0.3, 0.65), (0.65, 1.0)):
                s.hull([at(e, v, side, h) + (e * x, 0, 0) for v in (a, b) for h in (-1.3, 0.9) for x in (-0.4, 0.5)], trim)
            q = (w / 2 - 0.1) / reach
            for a, b in ((over / half, 0.45), (0.45, 0.72), (0.72, 1.0)):
                s.hull([(e * (w / 2 - x), y, p[2]) for v in (a, b) for p in (at(q, v, side, -0.3),) for y in (-0.6, max(p[1], -0.5)) for x in (0.05, 0.9)], wall)
    ridge = [at(u, 1, 1, 0.35) for u in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
    for a, b in zip(ridge, ridge[1:]):
        s.beam(a, b, 1.7, colors[0], 6)
    for e in (-1, 1):  # horns
        a = at(e, 1, 1, 0.2)
        p, q, tip = a + (e * 2.6, 2.0, 0), a + (e * 3.6, 4.8, 0), a + (e * 2.6, 7.4, 0)
        s.beam(a - (e * 1.5, 0.6, 0), p, 1.9, trim, 6).beam(p, q, 1.3, horn, 6).hull([q + d for d in ((-0.6, -0.2, 0.5), (0.6, -0.2, 0.5), (0.6, -0.2, -0.5), (-0.6, -0.2, -0.5))] + [tip], horn)
    return s


def keel_house(upper, low=WHITE):
    """Townhouse, 17 by 16: stone below, a boarded floor leaning out over the street."""
    s, w, d = Port(), 17, 16
    footing(s, w, d)
    storey(s, w, d, 1.7, 8.2, (low,), True)
    for x in (-7, -2.3, 2.3, 7):
        s.hull([(x + e, y, z) for e in (-0.7, 0.7) for y, z in ((10.8, d / 2 - 1), (10.8, d / 2 + 2.6), (9.5, d / 2 + 2.4), (6.6, d / 2 - 0.2))], WOOD)
    storey(s, w + 2, d + 2.4, 11, 8, upper)
    with s.at(-3.6, 1.8, d / 2):
        s.door("CORAL", WOOD_DARK, step=STONE)
    with s.at(4.6, 6, d / 2 + 0.1):
        light(s, 3.6, 3.6, True, hood=SLATES[1])
    with s.at(0, 14.8, d / 2 + 1.5):
        light(s, 5, 3.8, False)
    for yaw, x, y, lit in ((90, 0, 14.6, True), (270, 2, 14.6, False), (90, 3, 5.8, False), (180, -3, 14.6, False), (180, 3, 5.8, True)):
        with s.at(yaw=yaw), s.at(x, y, (w / 2 if yaw != 180 else d / 2) + (1.3 if y > 9 else 0)):
            light(s, 3, 3.2, lit, hood=SLATES[1])
    bracket_lamp(s, 0.4, 8.0, d / 2, 2.2)
    return s


def shop_house(upper, shut=False):
    """Corner house, 22 by 17. The ground floor is one open bay for a shop, or shut up with a double door for a dwelling."""
    s, w, d, f = Port(), 22, 17, 8.5
    footing(s, w, d, 1.2)
    if shut:
        storey(s, w, d, 1.3, 8.8, (WHITE,), True)
        with s.at(-4.2, 1.4, f):
            s.door("CORAL", WOOD_DARK, step=STONE)
        for x, lit in ((5, True),):
            with s.at(x, 5.9, f):
                light(s, 5.4, 3.8, lit, hood=SLATES[1])
    else:
        s.box((0, 5.7, -f + 0.7), (w, 8.8, 1.4), WHITE).box((0, 1.3, 0), (w - 0.6, 0.5, d - 0.6), WOOD_PALE).box((0, 9.6, 0), (w - 1, 0.5, d - 1), WOOD_DARK)
        s.box((0, 5.4, -f + 1.5), (w - 2.6, 8, 0.3), WOOD_DARK)
        for e in (-1, 1):
            s.box((e * (w / 2 - 0.7), 5.7, 0), (1.4, 8.8, d), WHITE).box((e * (w / 2 - 1.5), 5.4, -0.6), (0.3, 8, d - 3), WOOD)
            s.box((e * 9.2, 5.7, f - 0.8), (3.6, 8.8, 1.8), STONE).box((e * 9.2, 2.2, f - 0.6), (4.4, 2, 2.4), STONE_DARK)
            s.hull([(e * x, y, z) for x, y in ((7.4, 9.6), (3.4, 9.6), (7.4, 5.6)) for z in (f - 1.4, f - 0.2)], WOOD)
        s.box((0, 9.4, f - 0.6), (w, 1.8, 1.6), WOOD_DARK).box((0, 0.7, f + 1.9), (13.4, 1.0, 3.4), STONE).box((0.3, 0, f + 3.4), (15, 1.0, 3), STONE_DARK)
        for e in (-1, 1):
            s.box((0, 10.1, e * (f + 0.3)), (w + 4.4, 1.5, 1.4), WOOD).box((e * (w / 2 + 0.3), 10, 0), (1.4, 1.5, d + 4.4), WOOD_DARK)
    storey(s, w + 1.6, d + 2, 11, 8, upper)
    for x, lit in ((-5.4, True), (5.4, False)):
        with s.at(x, 15.2, f + 1.3):
            light(s, 3.8, 3.8, lit)
    for yaw, x, y, z in ((90, -3, 15, w / 2 + 1), (270, 3, 15, w / 2 + 1), (180, -5, 15, f + 1.2), (180, 5, 15, f + 1.2)):
        with s.at(yaw=yaw), s.at(x, y, z):
            light(s, 3, 3.4, yaw == 270, hood=SLATES[1])
    with s.at(10.9, 8.6, f + 0.2):  # iron arm for the sign
        s.beam((0, 0, 0), (0, 0.6, 5.6), 0.5, DARK).beam((0, -2.4, 0), (0, 0.3, 4), 0.36, DARK)
    bracket_lamp(s, -10.4, 8.4, f + 0.2, 2.2)
    return s


def captain():
    """Shipmaster's house, 28 by 19: raised door behind a double stair, a round tower on the corner."""
    s, w, d = Port(), 28, 19
    footing(s, w, d, 2)
    storey(s, w, d, 2, 11.4, (WHITE,), True)
    storey(s, w + 1.4, d + 1.4, 14.4, 9, (TEAL, TEAL_DARK, 0x56918A))
    f = d / 2
    s.box((-2, 2.2, f + 2.6), (12, 5.4, 5.4), STONE).box((-2, 5, f + 2.7), (13, 0.7, 6), SHELL)  # landing and stairs
    for e in (-1, 1):
        for k in range(5):
            s.box((-2 + e * (6.9 + 1.5 * k), 2.0 - 0.5 * k, f + 2.7), (1.6, 5 - 1.0 * k, 4.8), STONES[k % 4])
        s.lathe([(1.0, 5.3), (0.75, 6.2), (0.7, 13), (1.2, 13.8)], BONE, 8, (-2 + e * 5, 0, f + 4.4))
        s.hull([(-2 + e * x, y, f + 4.4 + z) for x, y in ((5, 9.6), (5, 13.8), (1.4, 13.8)) for z in (-0.5, 0.5)], WOOD_DARK)
    s.box((-2, 14.2, f + 2.7), (14.4, 1.1, 6.6), WOOD)  # balcony over it
    for k in range(7):
        s.hull([(-8.4 + k * 2.13 + a, 14.7, f + 5.7 + b) for a in (-0.45, 0.45) for b in (-0.3, 0.3)] + [(-8.4 + k * 2.13, 18, f + 5.9)], CORAL)
    s.box((-2, 16.6, f + 5.7), (13.6, 0.5, 0.5), GOLD)
    with s.at(-2, 5.3, f):
        s.door("CORAL", GOLD, h=7.4)
    with s.at(-2, 18.4, f + 0.9):
        light(s, 5.4, 4.6, True, GOLD)
    for x, y, lit in ((-10.4, 8, True), (-10.4, 18.6, False)):
        with s.at(x, y, f + (0.9 if y > 12 else 0.1)):
            light(s, 3.2, 4.4, lit)
    s.lathe([(5.6, -3), (5.3, 1.8), (4.7, 2), (4.5, 13.6), (5.6, 14.6), (5.3, 28), (6.2, 28.8)], (STONE_DARK, STONE, WHITE, WOOD_DARK, WHITE, WOOD_DARK), 10, (11.6, 0, f - 1.4))
    s.lathe([(7.6, 28.2), (5.2, 31), (3, 36), (1.1, 43), (0.5, 44), (0.8, 45), (0.1, 48.5)], (CORAL, CORAL_DARK, CORAL, GOLD, GOLD, GOLD), 10, (11.6, 0, f - 1.4))
    for a, y in ((0, 21.4), (62, 21.4), (15, 8), (84, 8)):
        with s.at(11.6, y, f - 1.4, a), s.at(0, 0, 5.2 if y > 12 else 4.5):
            light(s, 2.6, 4.6, a < 60, GOLD if y > 12 else CORAL)
    for yaw, x, y, z in ((270, -3, 8, w / 2), (270, 3, 18.6, w / 2 + 0.7), (180, -8, 8, f), (180, 6, 18.6, f + 0.7), (90, -4, 18.6, w / 2 + 0.7)):
        with s.at(yaw=yaw), s.at(x, y, z):
            light(s, 3.2, 4.2, yaw == 180)
    bracket_lamp(s, 2.4, 11, f)
    return s


def boat_shed():
    """Shipwrights' shed, 26 by 32, open at both ends: whale-rib frames, a gallery to run along, a slip down the middle."""
    s = Port()
    for z in (-14, -7, 0, 7, 14):
        for e in (-1, 1):
            path = [(14.6, -3), (13.8, 6), (11.2, 13.4), (6, 20), (0, 24)]
            for k, (a, b) in enumerate(zip(path, path[1:])):
                s.beam((e * a[0], a[1], z), (e * b[0], b[1], z), 2.2 - 0.25 * k, WOOD_DARK, 5)
            s.rock((e * 14.4, 0, z), (4.4, 3.4, 3.8), STONES[int(abs(z)) % 4], int(z + 20), 9)
        s.box((0, 14.6, z), (22, 1.3, 1.2), WOOD)
    for e in (-1, 1):
        for k in range(4):  # low boarded sides
            s.box((e * (13.9 - 0.18 * k), 1.0 + 1.7 * k, 0), (0.6, 1.6, 29.6), DECK[k % 3], roll=e * 5)
        s.box((e * 14, 7.6, 0), (1.4, 0.9, 31), WOOD)
    for k in range(8):  # gallery on the left, brackets under it
        s.box((-9.8, 9.2, -13.1 + 3.75 * k), (4.6, 0.5, 3.6), DECK[k % 3])
    s.box((-7.6, 11.6, 0), (0.5, 0.5, 29), WOOD)
    for z in (-14, -7, 0, 7, 14):
        s.box((-7.6, 10.4, z), (0.6, 3, 0.6), WOOD)
    for k in range(9):  # slip timbers
        s.box((1.6, -0.1, -15.4 + 3.9 * k), (13, 1.1, 1.3), WOOD if k % 2 else WOOD_DARK)
    for x in (-1.4, 4.6):
        s.box((x, 0.7, 0.4), (0.9, 0.7, 33), WOOD_PALE)
    for k in range(5):  # ladder to the gallery
        s.box((-9.8, 1.6 + 1.7 * k, 16 - 0.35 * k), (3, 0.4, 0.8), WOOD_PALE)
    for x in (-11.2, -8.4):
        s.beam((x, -0.6, 16.6), (x, 10.4, 14.4), 0.5, WOOD)
    return s


def shed_hull():
    """The boat on the slip: ribs up, planking half way, bow at +X."""
    s, sec = Port(), Port.lines(25, 11, 7, 1.5)
    s.beam((-12.4, 1.2, 0), (9, 1.2, 0), 1.1, WOOD_DARK).beam((9, 1.2, 0), (13.6, 10.8, 0), 1.1, WOOD_DARK)
    for t in np.linspace(0.03, 0.88, 8):
        for e in (-1, 1):
            rib = [np.array(sec(t, q)) * (1, 1, e) + (0, 1.6, 0) for q in (0.05, 0.45, 0.75, 1)]
            rib.append(rib[-1] + (0, 1.8, 0))
            for a, b in zip(rib, rib[1:]):
                s.beam(a, b, 0.6, WOOD_PALE)
    for e in (-1, 1):
        for j in range(3):
            for i in range(5):
                c = [np.array(sec(0.02 + 0.19 * (i + a), 0.12 + 0.2 * (j + b))) * (1, 1, e) + (0, 1.6, 0) for a in (0, 1) for b in (0, 1.05)]
                s.hull([p + (0, 0, e * k) for p in c for k in (0.2, 0.62)], (WOOD, 0x8A6240, 0x6E4B32)[(i + j) % 3])
    for x in (-8, 0, 7):
        s.box((x, 0.6, 0), (1.4, 1.4, 3.6), WOOD_DARK)
        for e in (-1, 1):
            s.beam((x, -0.3, e * 7), (x, 6, e * 4.4), 0.7, WOOD)
    return s


def rope_walk():
    """Rope and sail makers, 36 by 14: an open arcade with three strands always on the stretch."""
    s, w, d = Port(), 36, 14
    footing(s, w, d, 1.2)
    s.box((0, 6.6, -5.9), (w, 10.4, 1.6), WHITE).box((0, 1.4, 0), (w - 0.4, 0.4, d - 0.4), WOOD_PALE)
    for x in (-17.2, 17.2):
        s.box((x, 6.6, 0), (1.6, 10.4, d), WHITE)
    s.quoins(w, 10.2, d, 1.4)
    for k in range(5):
        x = -17 + 8.5 * k
        s.box((x, 6.4, 6.2), (1.9, 10.6, 1.9), WOOD_DARK).box((x, 1.8, 6.2), (2.9, 1.8, 2.9), STONE)
        for e in (-1, 1):
            if abs(x + e * 3) < 17:
                s.hull([(x + e * a, y, 6.2 + z) for a, y in ((0.8, 11.6), (0.8, 7.4), (4, 11.6)) for z in (-0.6, 0.6)], WOOD)
    for z in (-6.4, 6.4):
        s.box((0, 12.2, z), (w + 4, 1.6, 1.6), WOOD)
    for k in range(3):
        s.rope((-11, 4.6 + 0.9 * k, 2.2 - k), (13.4, 5.4, 1.4), 0.7, 0.5, 5, ROPE, 5)
    s.box((14, 3.4, 1.4), (1.6, 4.4, 2.4), WOOD).beam((13, 5.4, 1.4), (15.4, 5.4, 1.4), 1.4, DARK, 6)
    s.box((-12, 3.4, 1.2), (1.4, 4.6, 5), WOOD_DARK).loose("TH_ROPE_WHEEL", (-12.9, 5.6, 1.2), 90)
    for x, yaw in ((-6, 0), (6, 1)):
        with s.at(x, 7, -6.7, 180):
            light(s, 3.4, 4, bool(yaw))
    for k in range(3):  # tarred coils along the wall
        s.coil(-3 + 5 * k, 1.5, -2.9, 1.7, 3)
    bracket_lamp(s, 17, 9.6, 7.2, 2.2)
    return s


def smokehouse():
    """Round stone tower that smokes the catch, with drying arms on hooks."""
    s = Port()
    s.lathe([(10, -4), (9.6, 0.8), (8.8, 1), (7.2, 15), (8.2, 16), (8.2, 17)], (STONE_DARK, STONE, WHITE, WOOD_DARK, WOOD_DARK), 12)
    r = s.rng
    for y, rad in ((-0.8, 9.8), (4.6, 8.3), (9.8, 7.8)):
        for k in range(12):
            if r.uniform() < (1 if y < 0 else 0.45):
                with s.at(yaw=30 * k + 15 + r.uniform(-4, 4)):
                    s.box((0, y + 0.9, rad - 0.7), (3.6, 1.9, 1.8), STONES[int(r.integers(4))])
    s.lathe([(11.4, 15.2), (8, 18), (5, 22.4), (3.4, 26.4)], (CORAL, CORAL_DARK, CORAL), 12)
    for k in range(12):
        with s.at(yaw=30 * k):
            s.hull([(e, y, z) for e in (-0.35, 0.35) for y, z in ((15.1, 11.4), (16.1, 11.8), (18.6, 8.1), (26.4, 3.2), (26.4, 2.4), (17, 7))], CORAL_DARK if k % 2 else WOOD_DARK)
    s.lathe([(2.6, 26), (2.4, 30)], WOOD_DARK, 6).lathe([(4.8, 29.6), (2.6, 31.4), (0.8, 35), (0.1, 37.4)], (WOOD_DARK, CORAL, GOLD), 6)
    s.loose("TH_SMOKE_VENT", (0, 28.6, 0))
    with s.at(0, 0.9, 8.4):
        s.door("CORAL", WOOD_DARK, step=STONE, h=7.4)
    for a in (70, 180, 290):
        with s.at(yaw=a), s.at(0, 8.4, 7.9):
            light(s, 2.6, 3, a == 180)
    for a in (40, 320):  # arms for the fish rails
        with s.at(yaw=a), s.at(0, 12.4, 7):
            s.beam((0, 0, 0), (0, 1.2, 6.4), 0.9, WOOD_DARK).beam((0, -4, 0.4), (0, 0.8, 5), 0.6, WOOD)
            s.loose("TH_HOOK_RAIL", (0, 0.4, 5.2), scale=0.8)
    return s


def shack():
    """Poor edge of town: tarred, crooked, up on posts, patched with whatever washed in."""
    s, w, d = Port(), 15, 13
    lean = lambda y: 0.09 * (y - 4)  # noqa: E731
    for x in (-6.4, 6.4):
        for z in (-5.4, 0, 5.4):
            s.beam((x * 1.12, -3.6, z * 1.1), (x, 4.6, z), 1.5, WOOD_DARK, 5)
    s.box((0, 4.4, 1.6), (w + 2, 0.9, d + 6), WOOD)
    for k in range(8):
        s.box((-7.7 + 2.2 * k, 5, 1.6), (2.1, 0.4, d + 6.2 + 0.6 * (k % 2)), DECK[k % 3])
    r = s.rng
    s.hull([(x + lean(y), y, z) for x in (-w / 2 + 0.4, w / 2 - 0.4) for z in (-d / 2 + 0.4, d / 2 - 1.4) for y in (5, 13.6)], TARRED[1])
    for k in range(8):  # upright boards, no two alike
        for z, e in ((-d / 2 + 0.2, -1), (d / 2 - 1.2, 1)):
            x, h = -w / 2 + 0.95 + k * 1.87, 13.4 + r.uniform(-0.3, 0.5)
            if not (e > 0 and k in (2, 3)):
                s.hull([(x + a + lean(y), y, z + b) for a in (-0.88, 0.88) for y in (4.8, h) for b in (-0.25, 0.25)], (*TARRED, WOOD)[int(r.integers(4))])
    for e in (-1, 1):
        for k in range(4):
            y = 6 + 2.05 * k
            s.box((e * w / 2 + lean(y), y, -0.5), (0.6, 1.95, d - 0.8), (*TARRED, 0x4B5C60)[int(r.integers(4))])
    with s.at(-3.2, 5.1, d / 2 - 1.1):
        s.door("TEAL", WOOD, h=7)
    with s.at(3.6, 9.4, d / 2 - 0.9):
        light(s, 3.2, 2.8, True)
    with s.at(0, 9.4, -d / 2, 180):
        light(s, 3, 2.6)
    for z0, z1, y0, y1 in ((-8, 0, 13.4, 18.4), (0, 8.6, 18.4, 12.2)):  # sagging roof of driftwood and one coral shutter
        for k in range(8):
            x = -8.6 + 2.45 * k
            s.hull([(x + a, y + b + 0.25 * math.sin(k * 2.1), z) for a in (-0.1, 2.5) for z, y in ((z0, y0), (z1, y1)) for b in (0, 0.6)], (WOOD, 0x8F806B, 0x6E6250, CORAL_DARK)[(k * 5 + (z0 < 0)) % 7 % 4])
    s.beam((-9.8, 18.9, 0), (11, 18.5, 0), 1.0, WOOD_DARK, 5)
    for k in range(4):  # steps
        s.box((-3.2, 4.0 - 1.15 * k, 9 + 1.5 * k), (5, 0.6, 1.7), DECK[k % 3])
    for x in (-5.6, -0.8):
        s.beam((x, 4.6, 8.4), (x, -0.9, 15), 0.6, WOOD)
    for x in (-8.2, 0.6, 8.2):
        s.box((x, 6.8, 10.4), (0.6, 4, 0.6), WOOD_DARK)
    s.rope((0.6, 8.4, 10.4), (8.2, 8.4, 10.4), 0.8, 0.35, 4)
    s.lathe([(0.8, 14), (0.8, 21), (1.3, 21.4), (0.3, 22.6)], DARK, 6, (5, 0, -3.4)).loose("TH_SMOKE_VENT", (5, 21.8, -3.4))
    return s


def tube(s, path, radii, colors, sides=8, flat=1.0):
    """Closed tapering limb along a path in the X, Y plane, one colour per side strip."""
    path, pts = [np.array((*p, 0), float) for p in path], []
    for k, p in enumerate(path):
        way = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        way /= np.linalg.norm(way)
        up = np.cross((0, 0, 1.0), way)
        pts += [p + up * math.cos(a) * radii[k] + np.array((0, 0, 1.0)) * math.sin(a) * radii[k] * flat for a in np.arange(sides) * 2 * math.pi / sides]
    n = len(path)
    faces = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j] for i in range(n - 1) for j in range(sides)]
    return s.solid(pts, faces + [list(range(sides)), list(range((n - 1) * sides, n * sides))], [colors[j % len(colors)] for _ in range(n - 1) for j in range(sides)] + [colors[0]] * 2)


def fang(s, base, tip, w, color=BONE):
    base, tip = np.array(base, float), np.array(tip, float)
    return s.hull([base + d for d in ((w, 0, 0), (-w, 0, 0), (0, 0, w), (0, 0, -w), (0, w * 0.3, 0))] + [tip], color)


def serpent_head(s, x, y, k=1.0):
    """Carved head looking along +X, back of the skull at x, y."""
    p = lambda a, b, c: (x + a * k, y + b * k, c * k)  # noqa: E731
    s.hull([p(*q) for e in (-1, 1) for q in ((-1.6, 2.2, 1.6 * e), (-1.6, -1.2, 1.9 * e), (3, 2.4, 1.7 * e), (4, -0.4, 1.9 * e), (9, 0.8, 0.9 * e), (9.4, -0.6, 0.9 * e))], TEAL)
    s.hull([p(*q) for e in (-1, 1) for q in ((-1.4, -1.4, 1.5 * e), (0, -3.4, 1.3 * e), (3, -2.6, 1.5 * e), (7.6, -4.4, 0.8 * e), (7.8, -3.4, 0.8 * e))], TEAL_DARK)
    s.hull([p(*q) for e in (-1, 1) for q in ((0.6, -1.4, 1.1 * e), (6.6, -2.8, 0.6 * e), (6.8, -1.2, 0.6 * e))], CORAL_DARK)
    for e in (-1, 1):
        for i in range(4):
            fang(s, p(4 + i * 1.5, -0.5, 1.6 * e - 0.2 * i * e), p(4.3 + i * 1.5, -2.2 + 0.2 * i, 1.6 * e - 0.2 * i * e), 0.42 * k)
        for i in range(2):
            fang(s, p(5 + i * 2, -3.2 - 0.4 * i, 1.0 * e), p(5.2 + i * 2, -1.6 - 0.4 * i, 1.0 * e), 0.36 * k)
        s.hull([p(*q) for q in ((1.6, 2.2, 1.0 * e), (4.6, 1.7, 1.2 * e), (1.6, 1.4, 2.3 * e), (4.4, 1.0, 2.1 * e), (2.2, 3.2, 1.9 * e))], TEAL_DARK)
        s.rock(p(3.2, 1.0, 1.9 * e), (1.2 * k, 1.0 * k, 0.7 * k), FIRE, 3, 10)
        s.hull([p(*q) for q in ((-1, 1.6, 0.8 * e), (0.8, 2.4, 0.7 * e), (0, 1.2, 1.9 * e), (-6.4, 6, 3.2 * e))], GOLD)
        s.hull([p(*q) for q in ((-1.4, 0.8, 1.5 * e), (-1.4, -1.6, 1.5 * e), (-0.4, -0.4, 1.7 * e), (-5, 0, 4.6 * e))], CORAL)
    return s


def gate_serpent():
    """One of the pair that guards a road: rises from a plinth and leans in over it, toward +X."""
    s = Port()
    s.box((0, -1, 0), (13, 8, 11), STONE_DARK, top=0.94).course(12.6, 10.6, 0, 3, size=4.4, proud=0.9).box((0, 3.2, 0), (13.4, 0.8, 11.4), SHELL).box((0, 5, 0), (10, 3, 8), STONE, top=0.86)
    path = [(-1, 5), (-3.4, 10), (-4.4, 16), (-3, 22), (0.4, 27), (3.4, 31.4), (4.6, 35.4), (7, 38.2)]
    radii = [3.8, 3.4, 3.0, 2.7, 2.4, 2.1, 1.9, 1.9]
    tube(s, path, radii, (TEAL, 0x56918A, SHELL, BONE, SHELL, 0x56918A, TEAL, TEAL_DARK), 8)
    for k, ((x, y), (u, v)) in enumerate(zip(path, path[1:])):  # spines down the back
        way = np.array((u - x, v - y)) / math.hypot(u - x, v - y)
        out, q = np.array((-way[1], way[0])), radii[k]
        m = np.array((x + u, y + v)) / 2 + out * (q - 0.5)
        s.hull([(*(m + way * a), z) for a in (-1.8, 1.8) for z in (-0.5, 0.5)] + [(*(m + out * (4.6 - 0.3 * k) + way * 1.8), 0)], CORAL)
    s.ring((-3.9, 13, 0), 3.5, 1.0, DARK, 10, "y", wide=1.2)
    serpent_head(s, 8, 38.6, 1.25)
    for x, z in ((-4.4, 5.8), (4.4, 5.8), (4.4, -5.8), (-4.4, -5.8)):
        s.lathe([(1.2, 3), (1, 5.4), (0.1, 8.6)], (WOOD_DARK, GOLD), 6, (x, 0, z * 0.8))
    return s.loose("TH_LANTERN", (15.2, 33.2, 0), scale=1.5)


def watchtower():
    """Guard tower, 60 studs to the spike: a battered stone foot, crooked legs with landings, a jaw of teeth round the top."""
    s = Port()
    s.box((0, -1.4, 0), (19, 5, 19), STONE_DARK).course(18.6, 18.6, -0.6, 2.2, size=5, proud=1)
    s.box((0, 8, 0), (17, 13.4, 17), WHITE, top=0.84).quoins(16.2, 12.6, 16.2, 1.4, step=3)
    s.box((0, 15, 0), (16.6, 1.4, 16.6), WOOD_DARK)
    with s.at(0, 1.4, 8.3):
        s.door("CORAL", WOOD_DARK, step=STONE)
    for a in (90, 180, 270):
        with s.at(yaw=a), s.at(0, 9, 7.8):
            light(s, 2.2, 4, a == 90)
    for x in (-1, 1):
        for z in (-1, 1):
            s.beam((x * 6.6, 14, z * 6.6), (x * 5, 42, z * 5), 2.0, WOOD_DARK)
    for y0, y1 in ((16, 28), (28, 40)):
        a, b = 6.5 - (y0 - 14) * 0.057, 6.5 - (y1 - 14) * 0.057
        for yaw in (0, 90, 180, 270):
            with s.at(yaw=yaw):
                s.beam((-a, y0, a), (b, y1, b), 0.9, WOOD)
        s.box((0, y1, 0), (2 * b + 2.6, 0.9, 2 * b + 2.6), WOOD)
    for k, (y, yaw) in enumerate(((20.4, 0), (25.2, 90), (30, 180), (34.8, 270))):  # landings to climb by
        with s.at(yaw=yaw):
            s.box((0, y, 8.4), (8.4, 0.8, 5), DECK[k % 3]).box((0, y - 1.2, 7), (1, 1.6, 4), WOOD_DARK)
            for x in (-3.4, 3.4):
                s.beam((x, y - 4.4, 5.6), (x, y, 10), 0.7, WOOD_DARK)
    s.box((0, 41, 0), (18, 1.6, 18), WOOD).box((0, 42, 0), (17, 0.5, 17), WOOD_PALE)
    for yaw in (0, 90, 180, 270):
        with s.at(yaw=yaw):
            for k in range(6):  # palisade like a jaw
                x = -7.5 + 3 * k
                s.hull([(x + a, 41.4, 8.7 + b) for a in (-1.2, 1.2) for b in (-0.5, 0.5)] + [(x + a, 45.4 + (k % 2), 9.4 + b) for a in (-0.9, 0.9) for b in (-0.35, 0.35)] + [(x, 47.6 + (k % 2), 10)], BONE if k % 2 else CORAL_DARK)
            s.box((0, 43.6, 9.3), (18, 0.7, 0.5), WOOD_DARK)
            s.beam((-7.4, 41, 7.4), (-6, 52, 6), 1.2, WOOD_DARK)
    with s.at(yaw=45):
        s.lathe([(14.4, 50.6), (9.6, 53.4), (5.6, 58.6), (2.4, 66), (0.8, 68), (1.2, 69.2), (0.1, 75)], (CORAL, CORAL_DARK, CORAL, GOLD, GOLD, GOLD), 4)
        s.lathe([(12.6, 50.2), (13.9, 50.7)], WOOD_DARK, 4)
    s.box((0, 51, 0), (3, 1.2, 12), WOOD_DARK)
    return s.loose("TH_BELL", (0, 50.6, 0))


def gibbet():
    """The Trophy Crane: whatever the harpooners last hauled in hangs here for the whole town to see."""
    s = Port()
    s.box((0, -1.4, 0), (18, 5, 16), STONE_DARK).course(17.6, 15.6, -0.6, 2.2, size=5, proud=1).box((0, 1.4, 0), (18, 0.7, 16), SHELL)
    for z in (-6, 6):
        s.beam((-7.4, 0.6, z), (-2, 46, z * 0.16), 2.4, WOOD_DARK, 5).beam((6, 0.6, z), (-1.4, 40, z * 0.2), 2.0, WOOD, 5)
        for y in (3.2, 3.9):
            s.box((-7.2, y, z), (3.4, 0.5, 3.4), DARK)
    for k, y in enumerate((11, 21, 31)):
        q = 1 - y / 54
        s.box((-3.6 + 0.02 * y, y, 0), (13 * q, 1.1, 13.6 * q), WOOD)
    s.beam((-14, 41, 0), (17, 47, 0), 2.6, WOOD_DARK, 6).beam((-3, 30, 0), (10, 45, 0), 1.6, WOOD, 5)
    s.box((-13, 38.4, 0), (5, 4.6, 5), STONE_DARK, top=0.85).ring((-13, 41, 0), 2.6, 0.8, DARK, 8, "z")
    s.lathe([(1.8, -1.6), (2.2, -1.2), (2.2, 1.2), (1.8, 1.6)], DARK, 10, (13.6, 47.6, 0))
    s.rope((13.6, 46, 0), (13.6, 40.4, 0), 0, 0.7, 1, DARK, 5).rope((12, 47.8, 0), (-6.4, 4, 0), 1.4, 0.5, 5, DARK, 4)
    with s.at(-8, 3.4, 0, 90):
        s.beam((-3.4, 0, 0), (3.4, 0, 0), 2.6, WOOD, 8)
    serpent_head(s, 18, 46.6, 0.6)
    return s


def shark():
    """Trophy hung by the tail, jaws open at the bottom. Hook at the origin."""
    s, grey, pale = Port(), 0x4E606B, 0xAFA78F
    s.ring((0, -0.6, 0), 1, 0.4, DARK, 8, "z")
    rows = [(0, -1.4), (0.1, -5), (0.3, -10), (0.5, -16), (0.5, -21), (0.2, -25)]
    tube(s, rows, [0.6, 1.4, 3.0, 4.0, 3.7, 2.9], (pale, grey, grey, grey, grey, grey, grey, pale), 8, 0.86)
    s.hull([(x, y, z) for x, y in ((-2.7, -25), (0.6, -25), (-2.6, -31.4), (-1.2, -32)) for z in (-1.9, 1.9)], grey)
    s.hull([(x, y, z) for x, y in ((3, -24.4), (1.2, -25), (4.6, -29.4), (3.7, -29.9)) for z in (-1.5, 1.5)], pale)
    s.hull([(x, y, z) for x, y in ((-0.8, -25), (1.6, -25), (-1, -29), (2.6, -28)) for z in (-1.2, 1.2)], CORAL_DARK)
    for e in (-1, 1):
        for k in range(4):
            fang(s, (-1.0, -26.4 - 1.3 * k, 1.6 * e), (0.9, -27 - 1.3 * k, 1.5 * e), 0.5, BONE)
            fang(s, (3.0 + 0.3 * k, -25.8 - 1.0 * k, 1.2 * e), (1.6 + 0.3 * k, -26.4 - 1.0 * k, 1.1 * e), 0.4, BONE)
        s.hull([(x, y, e * z) for x, y, z in ((-1, -15, 3), (1.6, -15.4, 3), (-0.4, -19, 3), (1.2, -19, 3), (1.4, -13, 10.4), (1.7, -13.4, 10.2))], grey)
        s.rock((-1.4, -24.6, 2.4 * e), (1, 1, 0.7), DARK, 2, 9)
        for k in range(3):
            s.box((0.6, -20.6 - 0.9 * k, e * 3.25), (2.2, 0.3, 0.4), DARK)
    s.hull([(x, y, z) for x, y, w in ((-3.2, -12, 0.5), (-3.6, -17.6, 0.6), (-9.4, -11.4, 0.1)) for z in (-w, w)], grey)
    for e in (-1, 1):
        s.hull([(x, y, z) for x, y in ((-0.3 * e, -2.4), (0.6 * e, -1), (e * 5.6, 3.4 if e < 0 else 1.6), (e * 1.4, -3.4)) for z in (-0.3, 0.3)], grey)
    s.beam((-6, -13.6, 5), (3.4, -18.4, 2), 0.5, WOOD_PALE, 5).rope((-6, -13.6, 5), (-3, -4, 1), 1.6, 0.25, 3)  # the harpoon that did it
    return s


def small_things():
    """Everything a street or a shop is filled with: name -> (shape, options, slots). A slot is name: (at, size, stand-in, yaw, kind)."""
    row = lambda name, n, step, y, z, size, item, x0=0.0: {f"{name}_{k + 1}": ((x0 + (k - (n - 1) / 2) * step, y, z), size, item, 0, "goods") for k in range(n)}  # noqa: E731
    made = {}

    def new(name, slots=None, **options):
        made[name] = (Port(), options, slots or {})
        return made[name][0]
    # Stand-ins: plain, muted, plainly not the real thing.
    new("TH_STAND_IN_BOX").box((0, 0.6, 0), (1.2, 1.2, 1.2), MUTE).box((0, 0.6, 0), (1.26, 0.3, 1.26), MUTE_DARK)
    new("TH_STAND_IN_BOTTLE").lathe([(0.5, 0), (0.6, 0.3), (0.6, 1.6), (0.25, 2.2), (0.25, 2.9)], (MUTE_COOL, MUTE_COOL, MUTE_COOL, MUTE), 6)
    new("TH_STAND_IN_BLADE").hull([(x, 0.6 + y, z) for x, y, z in ((-0.8, 0, 0.42), (-0.8, 0, -0.42), (2.0, 0, 0.42), (2.0, 0, -0.42), (2.5, 0, 0), (0.6, 0.14, 0), (0.6, -0.14, 0))], MUTE_COOL).box((-0.95, 0.6, 0), (0.3, 0.3, 1.4), MUTE_DARK).box((-1.7, 0.6, 0), (1.4, 0.3, 0.3), MUTE)
    new("TH_STAND_IN_FRUIT").rock((0, 0.6, 0), (1.25, 1.2, 1.25), MUTE, 2, 14)
    new("TH_STAND_IN_CLOTH").beam((-1.45, 0.9, 0), (1.45, 0.9, 0), 1.7, MUTE, 7).box((0.4, 0.85, 0), (0.4, 1.9, 1.9), MUTE_DARK)
    new("TH_STAND_IN_RING").box((0, 0.4, 0), (1.1, 0.8, 0.9), MUTE_DARK).ring((0, 1.0, 0), 0.32, 0.14, MUTE, 6, "z")
    new("TH_STAND_IN_FISH").hull([(x, 0.5 + y, z) for x, y, z in ((-1.4, 0, 0), (-0.4, 0.45, 0.4), (-0.4, 0.45, -0.4), (-0.4, -0.45, 0.4), (-0.4, -0.45, -0.4), (0.9, 0, 0.1))], MUTE_COOL).hull([(x, 0.5 + y, z) for x, y in ((0.7, 0), (1.45, 0.5), (1.45, -0.5)) for z in (-0.1, 0.1)], MUTE_DARK)
    new("TH_STAND_IN_ARMOUR").hull([(x, y, z) for x, y in ((-0.9, 0.2), (0.9, 0.2), (1.35, 2.6), (-1.35, 2.6), (0, 3.1)) for z in (-0.6, 0.6)], MUTE_COOL).box((0, 3.4, 0), (1, 1, 1), MUTE_DARK)
    new("TH_STAND_IN_HERO").lathe([(1.2, 0), (1.2, 0.6), (0.5, 0.8), (0.5, 1.6)], (MUTE_DARK, MUTE_DARK, MUTE), 6).box((0, 2.7, 0), (1.7, 1.7, 1.7), MUTE, yaw=20, pitch=20)
    new("TH_STAND_IN_PAPER", solid=False).box((0, 0.75, 0), (1.1, 1.4, 0.08), 0xB3A68A)
    new("TH_STAND_IN_SPROUT", solid=False).hull([(0.2, 0, 0), (-0.2, 0, 0.2), (-0.2, 0, -0.2), (0.9, 1.2, 0.2)], LEAF).hull([(0.2, 0, 0.2), (-0.2, 0, 0), (0.2, 0, -0.2), (-0.8, 1.0, -0.3)], 0x577F45)
    # Signs: a blank board, and the picture on it apart.
    s = new("TH_SIGN_BOARD", {"ICON": ((0, -3.4, 0.3), (2.6, 2.6, 0.4), None, 0, "icon")}, solid=False, anim="Sway")
    for x in (-1.5, 1.5):
        s.beam((x, 0.1, 0), (x, -1, 0), 0.24, DARK)
    s.hull([(x, y, z) for x, y in ((-2.4, -0.9), (2.4, -0.9), (2.7, -3), (0, -5.4), (-2.7, -3)) for z in (-0.25, 0.25)], CORAL).box((0, -0.8, 0), (5.6, 0.7, 0.9), GOLD)
    for name, parts in dict(SWORD=((0, 1.6, 0.4, 2.4), (0, 0.4, 1.7, 0.4), (0, -0.1, 0.4, 0.8)), SHIELD=((0, 1.5, 1.9, 1.5), (0, 0.6, 1.1, 0.9)), BOTTLE=((0, 0.8, 1.6, 1.5), (0, 2.0, 0.6, 1.1)), FISH=((-0.3, 1.2, 1.9, 0.9), (1.0, 1.2, 0.5, 1.5)),
                            BREAD=((0, 0.9, 2.2, 1.1), (0, 1.6, 1.4, 0.6)), CLOTH=((0, 1.8, 2.2, 0.7), (0.3, 0.9, 1.4, 1.5)), RING=((-0.7, 1, 0.4, 1.4), (0.7, 1, 0.4, 1.4), (0, 0.4, 1.4, 0.4), (0, 1.8, 1.1, 0.7)), HAMMER=((0, 1.9, 1.9, 0.9), (0, 0.7, 0.4, 1.8))).items():
        s = new(f"TH_ICON_{name}", solid=False)
        for x, y, w, h in parts:
            s.box((x, y, 0.05), (w, h, 0.3), GOLD, roll=8 if name in ("SWORD", "HAMMER") else 0)
    # Shop fittings
    s = new("TH_COUNTER", row("TOP", 3, 2.0, 3.6, 0.2, SMALL, None, -1.8))
    s.box((0, 1.5, 0), (8.4, 3, 2), WOOD_DARK).box((0, 3.3, 0.1), (9.6, 0.6, 3.2), WOOD_PALE)
    for k in range(6):
        s.box((-3.55 + 1.42 * k, 1.5, 1.05), (1.3, 3 - 0.2 * (k % 2), 0.4), TEAL if k % 2 else TEAL_DARK)
    for e in (-1, 1):
        s.hull([(e * x, y, z) for x, y in ((4, 0), (4.9, 0), (4, 3), (5.3, 3)) for z in (-1.2, 1.4)], WOOD)
    new("TH_TILL").box((0, 0.6, 0), (1.8, 1.2, 1.5), WOOD).box((0, 1.4, -0.2), (1.8, 0.5, 1.1), GOLD).beam((1, 0.8, 0), (1.7, 0.8, 0), 0.3, DARK)
    s = new("TH_SCALES").lathe([(0.7, 0), (0.6, 0.3), (0.15, 0.4), (0.15, 2.5)], GOLD, 6).beam((-1.2, 2.5, 0), (1.2, 2.5, 0), 0.2, GOLD)
    for e in (-1.1, 1.1):
        s.lathe([(0.1, 2.4), (0.55, 1.2), (0.3, 1.0)], GOLD, 6, (e, 0, 0))
    s = new("TH_SHELF", {**row("LOW", 4, 1.9, 1.2, 0, SMALL, "TH_STAND_IN_BOX"), **row("MIDDLE", 4, 1.9, 3.7, 0, SMALL, "TH_STAND_IN_BOX")})
    for y in (0.9, 3.4, 6.0):
        s.box((0, y, 0), (8.2, 0.5, 1.8), WOOD_PALE)
    for x in (-4.1, 4.1):
        s.box((x, 3.2, 0), (0.7, 6.8, 2), WOOD).hull([(x + a, y, z) for a in (-0.35, 0.35) for y, z in ((6.4, -0.9), (6.4, 0.9), (8.2, -0.8))], WOOD)
    s = new("TH_BOTTLE_RACK", {**row("LOW", 4, 1.9, 1.0, 0, TALL, "TH_STAND_IN_BOTTLE"), **row("HIGH", 4, 1.9, 4.9, 0, TALL, "TH_STAND_IN_BOTTLE")})
    for y in (0.7, 4.6, 8.4):
        s.box((0, y, 0), (8.2, 0.5, 1.8), WOOD)
    for x in (-4.1, 4.1):
        s.box((x, 4.3, 0), (0.7, 8.8, 2), WOOD_DARK)
    for y in (2.4, 6.3):
        s.box((0, y, 0.85), (8, 0.3, 0.25), GOLD)
    s = new("TH_WEAPON_RACK", {f"ARM_{k + 1}": ((0, 1.4 + 1.8 * k, 0.6), LONG, "TH_STAND_IN_BLADE", 0, "weapon") for k in range(4)})
    for x in (-2.2, 2.2):
        s.box((x, 4.4, -0.3), (0.9, 9, 0.7), WOOD_DARK)
        for k in range(4):
            s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((1.2 + 1.8 * k, 0), (1.7 + 1.8 * k, 0), (1.4 + 1.8 * k, 1.4), (2.2 + 1.8 * k, 1.5))], GOLD)
    s.box((0, 8.6, -0.3), (6.4, 1, 0.9), WOOD)
    s = new("TH_PEDESTAL", {"HERO": ((0, 3.0, 0), HERO, "TH_STAND_IN_HERO", 0, "hero")})
    s.lathe([(2.6, -0.4), (2.4, 0.6), (1.5, 1), (1.4, 2), (2.2, 2.6), (2.2, 3)], (STONE_DARK, STONE, STONE, GOLD, STONE), 8)
    s = new("TH_ARMOUR_STAND", {"SUIT": ((0, 1.4, 0), HERO, "TH_STAND_IN_ARMOUR", 0, "armour")})
    s.lathe([(1.9, -0.3), (1.7, 0.5), (0.4, 0.7), (0.4, 1.4)], (WOOD_DARK, WOOD, WOOD), 6)
    s = new("TH_CLOTH_RACK", {f"BOLT_{k + 1}": ((-1.7 + 3.4 * (k % 2), 1.3 + 2.5 * (k // 2), 0), WIDE, "TH_STAND_IN_CLOTH", 0, "cloth") for k in range(4)})
    for y in (1.0, 3.5):
        s.box((0, y, 0), (7.4, 0.5, 2.4), WOOD_PALE)
    for x in (-3.8, 0, 3.8):
        s.box((x, 3, 0), (0.6, 6.4, 2.6), WOOD if x else WOOD_DARK)
    s = new("TH_TRAYS", {f"TRAY_{k + 1}": ((-2 + 2 * (k % 3), 0.75 + 0.8 * (k // 3), 0.9 - 1.8 * (k // 3)), SMALL, "TH_STAND_IN_FRUIT", 0, "food") for k in range(6)})
    s.box((0, 0.4, 0.9), (6.6, 0.8, 1.9), WOOD).box((0, 0.8, -0.9), (6.6, 1.6, 1.9), WOOD_DARK)
    for y, z in ((0.9, 1.9), (1.7, 0.05)):
        s.box((0, y, z), (6.8, 0.6, 0.25), WOOD_PALE)
    s = new("TH_FISH_SLAB", {f"SLAB_{k + 1}": ((-2.3 + 2.3 * k, 0.7, 0), WIDE, "TH_STAND_IN_FISH", 90, "fish") for k in range(3)})
    s.hull([(x, y, z) for x in (-3.6, 3.6) for y, z in ((0, -1.8), (0, 1.8), (0.9, -1.8), (0.4, 1.8))], ICE)
    s = new("TH_CURIO_CASE", {f"CASE_{k + 1}": ((-1.4 + 2.8 * (k % 2), 3.1, -0.7 + 1.5 * (k // 2)), SMALL, "TH_STAND_IN_RING", 0, "curio") for k in range(4)})
    s.box((0, 1.4, 0), (5.4, 2.8, 3), WOOD_DARK).box((0, 2.9, 0), (6.2, 0.5, 3.8), GOLD)
    s = new("TH_CURIO_LID", solid=False)  # hinged on its back edge
    for x in (-2.8, 0, 2.8):
        s.box((x, 1.8, 1.7), (0.25, 0.25, 3.4), GOLD)
    s.box((0, 0.9, 3.4), (5.9, 1.9, 0.2), 0x7FA0A3).box((0, 1.8, 0.1), (5.9, 0.3, 0.3), GOLD).box((0, 1.8, 3.4), (5.9, 0.3, 0.3), GOLD)
    s = new("TH_HOOK_RAIL", {f"HOOK_{k + 1}": ((-2.4 + 2.4 * k, -3.6, 0), TALL, "TH_STAND_IN_FISH", 0, "hang") for k in range(3)})
    s.beam((-4, 0, 0), (4, 0, 0), 0.6, WOOD, 6)
    for k in range(3):
        s.beam((-2.4 + 2.4 * k, 0, 0), (-2.4 + 2.4 * k, -2.4, 0), 0.24, DARK)
    s = new("TH_CHEST", {"INSIDE": ((0, 0.9, 0), WIDE, None, 0, "loot")}).box((0, 1.2, 0), (4.4, 2.4, 2.8), WOOD).box((0, 2.3, 0), (3.8, 0.24, 2.2), DARK)
    for x in (-1.6, 1.6):
        s.box((x, 1.2, 0), (0.6, 2.5, 3), GOLD)
    new("TH_CHEST_LID", pivot=(0, 0, 0)).hull([(x, y, z) for x in (-2.3, 2.3) for y, z in ((0, 0), (0, 2.9), (1.2, 0.4), (1.2, 2.5), (1.6, 1.45))], CORAL_DARK).box((0, 0.1, 2.95), (0.9, 1.2, 0.3), GOLD)
    s = new("TH_NOTICE_BOARD", {f"PAPER_{k + 1}": ((-2.6 + 2.6 * (k % 3), 5.6 - 2.1 * (k // 3), 0.5), (1.4, 1.6, 0.2), "TH_STAND_IN_PAPER", 0, "notice") for k in range(6)})
    s.box((0, 5.2, 0), (9, 5, 0.6), WOOD_PALE)
    for x in (-4.9, 4.9):
        s.hull([(x * q + a, y, b) for a in (-0.7, 0.7) for b in (-0.7, 0.7) for y, q in ((-1.6, 1.06), (9.4, 0.96))], WOOD_DARK)
    s.hull([(x, y, z) for x in (-6.6, 6.6) for y, z in ((8.4, -1.8), (8.4, 1.8), (9, 1.8), (9, -1.8), (11.4, 0))], CORAL)
    s = new("TH_DUMMY", {"ARMOUR": ((0, 3.2, 0), HERO, None, 0, "armour")}, anim="Sway")
    s.beam((0, -1, 0), (0, 4, 0), 0.8, WOOD_DARK).lathe([(0.9, 3), (1.5, 4.4), (1.2, 6.6), (0.6, 7)], (ROPE, 0xA48C5E, ROPE), 8).beam((-3.2, 5.8, 0), (3.2, 5.8, 0), 0.7, WOOD).rock((0, 7.9, 0), (1.8, 2, 1.8), ROPE, 3, 12).ring((0, 5.1, 0), 1.5, 0.3, CORAL, 8)
    s = new("TH_TARGET").ring((0, 5, 0), 2.9, 0.9, WHITE, 12, "z", wide=0.7).ring((0, 5, 0), 1.9, 1.1, CORAL, 10, "z", wide=0.8)
    s.beam((0, 5, -0.4), (0, 5, 0.5), 2.6, GOLD, 8)
    for x in (-2.6, 2.6):
        s.beam((x, -0.8, -0.2), (x * 0.4, 8.6, -0.6), 0.6, WOOD_DARK)
    s.beam((0, -0.8, -4.4), (0, 7, -0.6), 0.6, WOOD_DARK)
    s = new("TH_PLINTH", {"STATUE": ((0, 5.2, 0), (6, 12, 6), None, 0, "statue")}).box((0, 0, 0), (11, 3, 11), STONE_DARK).box((0, 1.9, 0), (9, 1.2, 9), STONE).box((0, 3.8, 0), (6.6, 2.8, 6.6), STONE, top=0.86).box((0, 5, 0), (7, 0.5, 7), SHELL)
    s.box((0, 3.6, 3.3), (3.4, 1.4, 0.4), GOLD)
    s = new("TH_BANNER_POLE").lathe([(1.4, -1.6), (1.1, 1), (0.45, 1.6), (0.36, 17)], (STONE, STONE, WOOD_DARK), 6).beam((-0.4, 16, 0), (5.6, 16.8, 0), 0.5, WOOD_DARK)
    fang(s, (0, 17, 0), (0, 20, 0), 0.7, GOLD)
    s = new("TH_BANNER", {"EMBLEM": ((0, -6.4, 0.5), (3, 3, 0.3), None, 0, "emblem")}, solid=False, anim="Sway")
    s.sheet(lambda u, v: ((u - 0.5) * 4.6, -0.2 - v * (9 + 2.4 * abs(2 * u - 1)), 0.25 * math.sin(v * 5)), 4, 4, lambda i, j: CORAL if i in (1, 2) else NAVY, (0, 0, 0.2))
    s = new("TH_COOK_POT", {"POT": ((0, 3.4, 0), WIDE, None, 0, "cooking")}).lathe([(1, 1.6), (1.9, 2.2), (2.1, 3.4), (1.7, 4.2), (2, 4.5), (1.6, 4.5), (1.5, 3.8)], DARK, 8)
    for k in range(3):
        a = k * 2.09
        s.beam((3.4 * math.cos(a), -0.4, 3.4 * math.sin(a)), (0, 8, 0), 0.4, WOOD_DARK)
    for k in range(6):
        s.rock((2.6 * math.cos(k * 1.05), 0.2, 2.6 * math.sin(k * 1.05)), (1.5, 1.2, 1.3), STONES[k % 4], k, 8)
    s.beam((0, 7.8, 0), (0, 4.4, 0), 0.2, DARK, 3)
    s = new("TH_GARDEN_BED", {f"PLOT_{k + 1}": ((-3 + 2 * (k % 4), 0.9, -0.9 + 1.8 * (k // 4)), SMALL, "TH_STAND_IN_SPROUT", 40 * k, "crop") for k in range(8)})
    s.box((0, 0.2, 0), (8.4, 1.4, 4.2), 0x5B4632)
    for e in (-1, 1):
        s.box((0, 0.4, e * 2.2), (9, 1.6, 0.6), WOOD).box((e * 4.3, 0.4, 0), (0.6, 1.6, 4.4), WOOD)
    s = new("TH_FISH_RACK", {f"HANG_{k + 1}": ((-3.6 + 2.4 * k, 4.2, 0), TALL, "TH_STAND_IN_FISH", 90, "hang") for k in range(4)})
    for x in (-5, 5):
        for z in (-1, 1):
            s.beam((x * 1.1, -0.8, z * 2.6), (x, 9, -z * 0.5), 0.7, WOOD_DARK)
    s.beam((-6.4, 8, 0), (6.4, 8, 0), 0.7, WOOD, 6)
    s = new("TH_WAGON", {f"LOAD_{k + 1}": ((-3.3 + 3.3 * k, 3.7, 0), WIDE, "TH_STAND_IN_CLOTH" if k == 1 else "TH_STAND_IN_BOX", 0, "cargo") for k in range(3)})
    s.box((0, 3.2, 0), (11, 0.8, 5), WOOD).beam((5, 2.8, 0), (11, 1.4, 0), 0.6, WOOD_DARK)
    for e in (-1, 1):
        s.box((0, 4.4, e * 2.6), (11.4, 1.5, 0.5), CORAL_DARK, roll=0)
        for x in (-3.4, 3.4):
            s.ring((x, 1.7, e * 3.2), 1.9, 0.6, WOOD_DARK, 10, "z").box((x, 1.7, e * 3.2), (3.4, 0.4, 0.4), WOOD_PALE).box((x, 1.7, e * 3.2), (0.4, 3.4, 0.4), WOOD_PALE)
    # Shop frame and covers
    s = new("TH_BOOTH", {"KEEPER": ((0, 0.5, -0.8), (3, 6, 3), None, 0, "stand"), **{f"CUSTOMER_{k + 1}": ((-4 + 4 * k, 0, 6.4), (3, 6, 3), None, 180, "stand") for k in range(3)}}, seat="free")
    s.box((0, 0.1, -0.4), (13, 0.9, 9), WOOD)
    for x in (-6, 6):
        for z, h in ((-4.2, 11), (3.6, 10.2)):
            s.hull([(x * q + a, y, z * q + b) for y, q, c in ((-1.4, 1.1, 0.9), (h, 0.98, 0.55)) for a in (-c, c) for b in (-c, c)], WOOD_DARK)
        s.beam((x, 10.4, -4.4), (x, 12, 0), 0.8, WOOD).beam((x, 12, 0), (x, 9.6, 4), 0.8, WOOD)
        fang(s, (x * 1.12, 11.8, 0), (x * 1.45, 15, 0), 0.7, GOLD)
    for k in range(3):
        s.box((0, 1.4 + 1.8 * k, -4.4), (12, 1.7, 0.5), TEAL if k % 2 else TEAL_DARK)
    s.beam((-5.6, 9.9, 3.6), (-11.4, 10.6, 3.6), 0.6, WOOD_DARK).beam((-6, 7, 3.6), (-9.4, 10.1, 3.6), 0.45, WOOD_DARK)
    s.beam((-7.4, 11.9, 0), (7.4, 11.9, 0), 0.9, WOOD, 6)
    for key, colour in (("CORAL", CORAL), ("BLUE", BLUE), ("TEAL", TEAL)):
        s = new(f"TH_SHOP_AWNING_{key}", solid=False, anim="Sway")
        for k in range(6):
            x0, x1, c = -8 + 16 * k / 6, -8 + 16 * (k + 1) / 6, WHITE if k % 2 else colour
            s.hull([(x, a + e, b) for x in (x0, x1) for a, b in ((0, 0), (-2.8, 6.4)) for e in (0, 0.35)], c)
            s.hull([(x, y, 6.3 + e) for x, y in ((x0, -2.4), (x1, -2.4), ((x0 + x1) / 2, -5)) for e in (-0.14, 0.14)], c)
    # Things on houses
    for key, colours in (("CORAL", TILES), ("SLATE", SLATES), ("TEAL", TEALS)):
        made[f"TH_KEEL_ROOF_{key}"] = (sweep(18.4, 19, 12.5, colours, CORAL_DARK if key == "SLATE" else WOOD_DARK), {}, {})
        made[f"TH_SHOP_ROOF_{key}"] = (sweep(19, 23.6, 13.5, colours, CORAL_DARK if key == "SLATE" else WOOD_DARK), {}, {})
    for key, colours in (("CORAL", TILES), ("SLATE", SLATES)):
        made[f"TH_CAPTAIN_ROOF_{key}"] = (sweep(29.4, 20.4, 13, colours, WOOD_DARK, lift=3.2, rows=5, size=4.4), {}, {})
    made["TH_SHED_ROOF"] = (sweep(30, 25, 15, (0x7D7060, 0x6E6250, 0x8F806B, CORAL_DARK), WOOD_DARK, lift=4, size=5, rows=4, wall=WOOD), {}, {})
    made["TH_ROPE_ROOF"] = (sweep(36, 14, 9.5, TEALS, WOOD_DARK, lift=3, size=5, rows=4), {}, {})
    s = new("TH_WIDOWS_WALK").box((0, 0, 0), (12, 1, 8), WOOD_DARK)
    for x in (-5.4, 0, 5.4):
        for z in (-3.6, 3.6):
            fang(s, (x, 0.4, z), (x, 4.6, z), 0.55, CORAL)
    for z in (-3.6, 3.6):
        s.box((0, 2.6, z), (11.4, 0.4, 0.4), GOLD)
    s = new("TH_BALCONY")
    for k in range(5):
        s.box((-5.2 + 2.6 * k, 0, 2.3), (2.5, 0.5, 4.8), DECK[k % 3])
    for e in (-1, 1):
        s.hull([(e * 5 + a, y, z) for a in (-0.5, 0.5) for y, z in ((-0.2, 0), (-0.2, 4.4), (-3.6, 0))], WOOD_DARK).rope((e * 6, 5.4, 0.2), (e * 6, 0.4, 4.4), 0, 0.4, 1, DARK, 4)
        s.box((e * 6.2, 1.9, 2.4), (0.4, 0.5, 4.6), WOOD)
    for k in range(5):
        fang(s, (-6 + 3 * k, 0.2, 4.6), (-6 + 3 * k, 3.6, 5), 0.5, CORAL_DARK)
    s.box((0, 1.9, 4.7), (12.4, 0.5, 0.4), WOOD)
    s = new("TH_SIDE_SHED").box((0, 3.4, 0), (7, 8.6, 11), WOOD_DARK)
    for k in range(4):
        s.box((0, 1 + 1.9 * k, 0), (7.6, 1.8, 11.6), TEALS[k % 3], top=0.96)
    s.hull([(x, y, z) for z in (-7, 7) for x, y in ((-4, 11.4), (-4, 12.2), (5.4, 6.8), (5.4, 7.6))], WOOD_DARK)
    for k in range(5):
        s.hull([(x, y + 0.12 * (k % 2), z) for z in (-7.2 + 2.88 * k, -4.4 + 2.88 * k) for x, y in ((-4, 12.1), (-4, 12.6), (5.8, 7.4), (5.8, 7.9))], SLATES[k % 3])
    s.box((0, 3.4, 5.9), (3.8, 6.8, 0.5), CORAL).box((0, 7.2, 6), (5, 0.8, 0.9), WOOD_DARK)
    s = new("TH_STACK")
    for k in range(6):
        s.box((0.25 * math.sin(k * 1.9), 1.5 + 2.9 * k, 0), (4.6 - 0.28 * k, 2.9, 4.2 - 0.24 * k), STONES[k % 4], yaw=(k % 3 - 1) * 3)
    s.box((0, 18.2, 0), (4.6, 1, 4.4), STONE_DARK).loose("TH_CHIMNEY_POT", (0, 18.6, 0), scale=1.4)
    s = new("TH_FIGUREHEAD")
    tube(s, [(-0.6, -5), (0.4, -2), (1.6, 0.6), (3.4, 2.2)], [0.5, 1.2, 1.3, 1.2], (TEAL, TEAL, SHELL, BONE, SHELL, TEAL), 6)
    serpent_head(s, 4, 2.4, 0.6)
    s = new("TH_VAT").lathe([(7.4, -3), (7.2, 1.2), (6.2, 1.6), (6.6, 4), (6.6, 4.9), (6.9, 9.6), (6.9, 10.6), (6.7, 16), (6.7, 17), (6.4, 19)], (STONE_DARK, STONE, WOOD, DARK, 0x8A6240, DARK, WOOD, DARK, WOOD_PALE), 14)
    s.lathe([(8.2, 18.6), (5, 21.6), (2, 27), (1.6, 27.4), (1.6, 29.6)], (0xA66A3A, 0x94592F, 0xA66A3A, DARK), 14).loose("TH_STEAM_VENT", (0, 29.4, 0))
    s.beam((0, 26, 0), (-9.6, 21, 0), 1.2, 0xA66A3A, 6).beam((6.4, 4, 0), (9, 3.4, 0), 0.9, GOLD, 6)
    s = new("TH_HEARTH").box((0, 1.4, 0), (7, 3.6, 5), STONE_DARK).course(7, 5, 0, 1.6).course(7, 5, 1.6, 1.6).box((0, 3.4, 0), (5.4, 0.3, 3.4), DARK)
    s.hull([(x, y, z) for x, y in ((-3.8, 6.8), (3.8, 6.8), (-1.6, 9.8), (1.6, 9.8)) for z in (-2.6, 2.6 if y < 7 else 1)], DARK).loose("TH_FORGE_COALS_GLOW", (0, 3.5, 0)).loose("TH_FORGE_FIRE_GLOW", (0, 3.5, 0))
    s = new("TH_ANVIL").lathe([(1.7, -0.4), (1.5, 1.8)], WOOD, 8).box((0, 2.4, 0), (1.6, 1.2, 1.4), DARK).box((0, 3.3, 0), (3.6, 0.8, 1.6), 0x46515A).hull([(1.8, 3.6, 0.6), (1.8, 3.6, -0.6), (1.8, 2.9, 0.4), (1.8, 2.9, -0.4), (3.6, 3.5, 0)], 0x46515A)
    s = new("TH_FORGE_STACK").box((0, 6, 0), (9, 18, 9), STONE_DARK, top=0.72)
    for y, q, n in ((-0.4, 9.4, 1), (4, 8.6, 2), (9, 7.8, 3), (13, 7.2, 4)):
        s.course(q, q, y, 2.2, size=4.4, proud=0.9)
    s.box((0, 23, 0), (5.6, 17, 5.6), STONE, top=0.86).box((0, 32, 0), (7, 1.6, 7), DARK).loose("TH_SMOKE_VENT", (0, 32.6, 0), scale=1.6)
    for x in (-2.8, 2.8):
        for z in (-2.8, 2.8):
            fang(s, (x, 32.6, z), (x * 1.3, 36.6, z * 1.3), 0.8, DARK)
    s = new("TH_BELL", solid=False, anim="Sway").beam((0, 0.2, 0), (0, -1, 0), 0.6, DARK).lathe([(2.6, -6.4), (2.2, -5.4), (1.6, -3), (1.2, -1.4), (0.4, -0.8)], (GOLD, GOLD, GOLD, DARK), 10)
    s.beam((0, -3, 0), (0, -6.9, 0), 0.4, DARK).rock((0, -7, 0), (1.1, 1.1, 1.1), DARK, 1, 10)
    # Street things
    s = new("TH_CASKS")
    for x, y, z, q in ((-1.9, -0.2, 0, 1.7), (1.9, -0.2, 0.5, 1.6), (0.2, -0.2, 3.2, 1.4)):
        s.barrel((x, y, z), q, q * 2.6, WOOD if x < 0 else WOOD_PALE, DARK, 8)
    s = new("TH_CRATES")  # a way up: four studs, then eight
    for x, y, z, q, yaw in ((-2.4, -0.3, 0, 4.6, 6), (2.8, -0.3, 0.6, 4.4, -9), (-2.2, 4.3, -0.1, 4.0, 18)):
        with s.at(x, y, z, yaw):
            s.box((0, q / 2, 0), (q - 0.3, q, q - 0.3), WOOD_PALE)
            for v in (0.12, 0.88):
                s.box((0, q * v, 0), (q + 0.1, q * 0.17, q + 0.1), WOOD)
            for e in (-1, 1):
                s.box((0, q / 2, e * q * 0.47), (q * 0.2, q * 0.7, 0.3), WOOD_DARK, roll=35)
    s = new("TH_WOODPILE")
    for k, (z, y) in enumerate(((-1.6, 0.7), (0, 0.6), (1.6, 0.7), (-0.8, 2.0), (0.8, 2.0), (0, 3.3))):
        s.beam((-3.4 + 0.3 * (k % 2), y, z), (3.4 + 0.3 * (k % 3), y, z), 1.6, (WOOD, 0x8A6240, 0x6E4B32)[k % 3], 6)
    for x in (-2.6, 2.6):
        s.beam((x, -1, 2.8), (x, 3.6, 2.4), 0.5, WOOD_DARK).beam((x, -1, -2.8), (x, 3.6, -2.4), 0.5, WOOD_DARK)
    s = new("TH_PLANTER").box((0, 0.8, 0), (5.6, 2.2, 2.6), STONE, top=1.06)
    for k in range(5):
        s.rock((-2 + k, 2.2, 0.3 * (-1) ** k), (1.7, 1.7, 1.8), (LEAF, 0x577F45)[k % 2], k, 9)
        s.rock((-2 + k, 3.0, 0.7 * (-1) ** k), (0.9, 0.8, 0.9), (CORAL_LIGHT, GOLD, 0xC48A93)[k % 3], k + 9, 6)
    s = new("TH_SIGNPOST").beam((0, -1.4, 0), (0.4, 11, 0), 1.0, WOOD_DARK, 5)
    for y, yaw, c in ((9.4, 20, CORAL), (7.4, -60, WOOD_PALE), (5.4, 100, TEAL)):
        with s.at(0.3, y, 0, yaw):
            s.hull([(x, h, z) for x, h in ((0.2, 0.7), (0.2, -0.7), (4, 0.7), (4, -0.7), (5.4, 0)) for z in (-0.2, 0.2)], c)
    s = new("TH_LOW_WALL")
    r = np.random.default_rng(8)
    for y, n in ((-1.2, 3), (0.5, 4), (2.0, 3)):
        cut = np.r_[0, np.sort(r.uniform(0.2, 0.8, n - 1)), 1] * 8.6 - 4.3
        for a, b in zip(cut, cut[1:]):
            s.box(((a + b) / 2, y + 0.8, r.uniform(-0.15, 0.15)), (max(b - a, 0.8) - 0.1, 1.6, 2.4 - 0.25 * y), STONES[int(r.integers(4))])
    s.box((0, 3.8, 0), (8.8, 0.6, 2.4), SHELL)
    s = new("TH_PALISADE")
    for k in range(6):
        h = 6.4 + 1.3 * math.sin(k * 2.3)
        s.hull([(-3.4 + 1.4 * k + a, y, b) for y in (-1.6, h) for a in (-0.62, 0.62) for b in (-0.45, 0.45)] + [(-3.4 + 1.4 * k, h + 1.8, 0)], (WOOD, 0x6E4B32, WOOD_DARK)[k % 3])
    s.box((0, 3.6, 0.6), (8.4, 0.7, 0.5), WOOD_PALE)
    s = new("TH_TREE")  # wind-bent pine
    tube(s, [(-0.4, -2), (0, 3), (1.2, 8), (3.2, 12.4)], [1.6, 1.1, 0.8, 0.45], (WOOD, 0x6E4B32), 6)
    s.beam((1, 7.4, 0), (-2.4, 11, 1.4), 0.7, WOOD).loose("TH_TREE_LEAVES")
    s = new("TH_TREE_LEAVES", solid=False, anim="Foliage", pivot=(0, 0, 0))
    for k, (x, y, z, w) in enumerate(((4.4, 13, 0.4, 9), (0.4, 14.6, -1.4, 8), (-2.8, 12.2, 1.8, 6.4), (7.4, 11.2, -1.2, 5.6), (2.6, 16.4, 1.2, 5.6))):
        s.rock((x, y, z), (w, w * 0.5, w * 0.86), (0x4F8A60, 0x5F9A66, 0x457A58)[k % 3], k + 3, 20)
    s = new("TH_GRAVE").hull([(x, y, z) for x, y in ((-1.7, -1), (1.7, -1), (1.9, 3), (0, 6.4), (-1.9, 3)) for z in (-0.6, 0.6)], TEAL_DARK).box((0, 3, 0.65), (0.6, 3.6, 0.3), WHITE).box((0, 3.6, 0.65), (2, 0.6, 0.3), WHITE)
    s.box((0, 0.1, 3), (3.4, 0.9, 5), 0x6D6B4B, top=0.7)
    s = new("TH_CHAIN", solid=False)
    link = lambda q: np.array((-14 + 28 * q, -17.6 * q * (1 - q), 0))  # noqa: E731
    for k in range(15):  # long links, each through the next
        a, b = link((k - 0.22) / 15), link((k + 1.22) / 15)
        way = (b - a) / np.linalg.norm(b - a)
        out = np.array((-way[1], way[0], 0)) if k % 2 else np.array((0, 0, 1.0))
        for e in (-1, 1):
            s.beam(a + way * 0.3 + out * e * 0.62, b - way * 0.3 + out * e * 0.62, 0.42, DARK)
        for p in (a, b):
            s.beam(p - out * 0.8, p + out * 0.8, 0.42, DARK)
    return made


LATE = {"TH_ROPE_WHEEL": (wheel, dict(solid=False, anim="Roll")), "TH_SHARK": (shark, dict(solid=False, anim="Sway")),
        "TH_SMOKE_VENT": (lambda: Port().lathe([(1.0, 0), (1.3, 0.5), (0.9, 0.9)], DARK, 6), dict(effect="Smoke", emit=(0, 1.4, 0))),
        "TH_STEAM_VENT": (lambda: Port().lathe([(1.5, 0), (1.9, 0.6), (1.4, 1.1)], DARK, 8), dict(effect="Steam", emit=(0, 1.6, 0))),
        "TH_FORGE_FIRE_GLOW": (lambda: flames(3.4, 4, 5), dict(solid=False, anim="Flicker", effect="Fire", emit=(0, 1.4, 0))),
        "TH_FORGE_COALS_GLOW": (lambda: coals(1.7), dict(solid=False, anim="Pulse", effect="Embers", emit=(0, 0.6, 0))),
        "TH_COOK_FIRE_GLOW": (lambda: flames(2.6, 4, 6), dict(solid=False, anim="Flicker", effect="Fire", emit=(0, 1, 0)))}


# What each trade keeps: sign, awning, then (fitting, x, y, z, yaw) in a shop bay 17 deep, and the same for a booth 9 deep.
def fittings(trade, booth=False):
    icon, back, side, top = {
        "weapons": ("SWORD", "TH_WEAPON_RACK", "TH_PEDESTAL", None), "armour": ("SHIELD", "TH_ARMOUR_STAND", "TH_ARMOUR_STAND", None),
        "potions": ("BOTTLE", "TH_BOTTLE_RACK", "TH_PEDESTAL", "TH_STAND_IN_BOTTLE"), "food": ("BREAD", "TH_SHELF", "TH_TRAYS", "TH_TRAYS"),
        "fish": ("FISH", "TH_SHELF", "TH_FISH_SLAB", "TH_FISH_SLAB"), "cloth": ("CLOTH", "TH_CLOTH_RACK", "TH_CLOTH_RACK", None),
        "curios": ("RING", "TH_SHELF", "TH_CURIO_CASE", None), "tools": ("HAMMER", "TH_SHELF", "TH_WEAPON_RACK", None)}[trade]
    if booth:
        rows = [("TH_COUNTER", 0, 0.5, 2.2, 0), (back, 0, 0.5, -3.3, 0)]
        rows += [(top, 0, 4.1, 2.2, 0)] if top else [("TH_TILL", 3.4, 4.1, 2.2, 0)]
        return icon, rows
    y = 1.55
    rows = [("TH_COUNTER", -2, y, 4.4, 0), ("TH_TILL", 1.6, y + 3.6, 4.2, 0), ("TH_SCALES", -5.6, y + 3.6, 4.4, 0)]
    rows += [(back, x, y, -5.9, 0) for x in ((-6, 0, 6) if back == "TH_ARMOUR_STAND" else (-4.6, 4.6))]
    if side == "TH_CURIO_CASE":
        rows += [(side, -7.4, y, -1, 90)]
    elif side == "TH_TRAYS":
        rows += [(side, 6.6, y, -1, -90)]
    else:
        rows += [(side, 7.6, y, -1.4, -90)]
    return icon, rows


class Outskirts:
    """Lays the outer town out: buildings on lots, their fittings, and the street furniture between them."""

    def __init__(self, t):
        self.t, self.kit, self.taken, self.rng = t, t.kit, [], np.random.default_rng(12)

    def make(self):
        things = small_things()
        for name in LATE:
            PARTS[name] = LATE[name]
        # Stand-ins first, then whatever holds them, then whatever carries that.
        for name, (shape, options, slots) in things.items():
            PARTS[name] = (lambda shape=shape: shape, options)
        for name, (shape, options, slots) in things.items():
            if name not in self.kit.meshes:
                add(self.kit, name, shape, self.t.mesh, **options)
            for slot, (at, size, item, yaw, kind) in slots.items():
                self.kit.show(name, slot, at, size, item, yaw, kind)

    def house(self, name, shape, emit=None, slots=()):
        add(self.kit, name, shape, self.t.mesh, emit)
        for slot, at, size, item, yaw, kind in slots:
            self.kit.show(name, slot, at, size, item, yaw, kind)

    def carry(self, host, parts):
        """Hang parts (name, x, y, z, yaw, scale) on one placement only, so houses of a kind differ."""
        h, made = self.kit.placements[host], []
        for name, x, y, z, yaw, *scale in parts:
            if name not in self.kit.meshes:
                add(self.kit, name, PARTS[name][0](), **PARTS[name][1])
            p = turn(np.array((x, y, z), float) * h["scale"], h["yaw"]) + np.array(h["at"])
            made.append(len(self.kit.placements))
            self.kit.place(name, p[0], p[2], h["yaw"] + yaw, y=p[1], scale=round(h["scale"] * (scale[0] if scale else 1), 4))
            self.kit.placements[made[-1]]["of"] = host
        return made

    def on(self, lot, mesh, parts=(), x=0.0, z=0.0, yaw=0.0, check=True, y=None, sink=0.0, scale=1.0):
        """Stand something on a lot, at x across and z toward the street from its middle."""
        p = turn((x, 0, z), lot["yaw"])
        u, v = lot["u"] + p[0], lot["v"] + p[2]
        host = len(self.kit.placements)
        self.t.put(mesh, u, v, yaw=lot["yaw"] + yaw, y=self.t.on(u, v, 0)[1] if y is None else y, check=check, sink=sink, scale=scale)
        self.carry(host, parts)
        a, b, c, d = self.kit.meshes[mesh]["box"]
        self.taken.append((u, v, max(c - a, d - b) * 0.5 * scale))
        for z0 in (3, 9, 15) if check else ():  # the way to the door stays open
            q = turn(((a + c) / 2, 0, d + z0), lot["yaw"] + yaw)
            self.taken.append((u + q[0], v + q[2], 5.5))
        for k, (px, pz, side) in enumerate(((a + 3, b, 180), (c - 4, b, 180), (c, b + 4, 90), (a, 0, 270)) if check else ()):  # stones and sand against the walls
            q = turn((px, 0, pz), lot["yaw"] + yaw) + turn((0, 0, 0.6), lot["yaw"] + yaw + side)
            self.t.put(("TH_RUBBLE", "TH_DRIFT", "TH_RUBBLE", "TH_DRIFTWOOD")[(k + len(self.taken)) % 4], u + q[0], v + q[2], yaw=lot["yaw"] + yaw + side + self.rng.uniform(-9, 9), check=None, scale=self.rng.uniform(0.8, 1.15))
        return host

    def free(self, u, v, r, road=1.0):
        if self.t.road(u, v) < r + road or any(math.hypot(u - a, v - b) < r + q * 0.8 for a, b, q in self.taken):
            return False
        return all(np.hypot(*(pts - (u, v)).T).min() > r + 2.6 for _, pts in self.t.outlines)

    def drop(self, mesh, u, v, yaw=0.0, r=2.0, road=1.0, scale=1.0, parts=()):
        """Street furniture: only where there is room."""
        if not self.free(u, v, r, road):
            return False
        host = len(self.kit.placements)
        self.t.put(mesh, u, v, yaw=yaw, check=None, scale=scale)
        self.carry(host, parts)
        self.taken.append((u, v, r))
        return True

    def shop(self, host, trade, booth=False):
        icon, rows = fittings(trade, booth)
        made = self.carry(host, [(n, x, y, z, a) for n, x, y, z, a in rows])
        for k, (n, *_) in zip(made, rows):
            if n == "TH_CURIO_CASE":
                self.carry(k, [("TH_CURIO_LID", 0, 3.1, -1.7, 0)])
        if booth:
            sign = self.carry(host, [("TH_SIGN_BOARD", -9, 10.2, 3.6, 0, 0.8), ("TH_LANTERN", 5, 11, 1, 0, 0.8)])[0]
        else:
            sign = self.carry(host, [("TH_SIGN_BOARD", 10.9, 9.0, 12.6, 90)])[0]
        self.carry(sign, [(f"TH_ICON_{icon}", 0, -3.9, 0.3, 0)])


def outer(t, town):
    """The forty-nine lots."""
    L = [dict(l, u=l["x"] - t.x, v=l["z"] - t.z) for l in lots("tideharbor")]
    KEEL = ("TH_KEEL_HOUSE_WHITE", "TH_KEEL_HOUSE_TAR", "TH_KEEL_HOUSE_TEAL")
    top = lambda kind, c: (f"TH_{kind}_ROOF_{c}", 0, 19.6, 0, 90)  # noqa: E731
    # Townhouses: body, roof, then a balcony, a shed, a figurehead or a chimney, never the same as next door.
    for k, i in enumerate((9, 12, 13, 19, 24, 25, 26, 29, 33, 35, 36, 37)):
        extra = [top("KEEL", ("CORAL", "SLATE", "TEAL")[(k + k // 3) % 3])]
        extra += [[("TH_BALCONY", 0, 10.9, 9.3, 0)], [("TH_FIGUREHEAD", 0, 21.4, 11.6, -90)], []][k % 3]
        extra += [[("TH_STACK", 9.2, 0, -3, 0, 1.25)], [("TH_SIDE_SHED", 12.4, 0, -1.5, 0)]][k // 2 % 2]
        town.on(L[i], KEEL[(k * 2 + k // 4) % 3], extra, x=-2, z=1)
    # Shops
    for i, body, c, a, trade, more in ((2, "WHITE", "CORAL", "BLUE", "weapons", [("TH_STACK", -12.6, 0, -3, 0, 1.25)]), (6, "TAR", "TEAL", "CORAL", "cloth", []), (16, "WHITE", "SLATE", "TEAL", "potions", [("TH_FIGUREHEAD", 0, 22.6, 12.4, -90)]),
                                      (22, "TAR", "CORAL", "CORAL", "tools", []), (23, "WHITE", "TEAL", "CORAL", "armour", [("TH_FIGUREHEAD", 0, 22.6, 12.4, -90)])):
        host = town.on(L[i], f"TH_SHOP_HOUSE_{body}", [top("SHOP", c), (f"TH_SHOP_AWNING_{a}", 0, 11.6, 9.8, 0), *more], z=-3 if i == 22 else -1)
        town.shop(host, trade)
    # The smiths' forge and the brewery are the same house put to other work.
    host = town.on(L[8], "TH_SHOP_HOUSE_TAR", [top("SHOP", "SLATE"), ("TH_FORGE_STACK", -14.6, 0, -3, 0), ("TH_HEARTH", -5.4, 1.5, -4.6, 0), ("TH_ANVIL", 1.6, 1.6, 0.6, 20), ("TH_WEAPON_RACK", 5, 1.5, -6.2, 0),
                                               ("TH_WEAPON_RACK", 8.6, 1.5, 0, -90), ("TH_COUNTER", -4.4, 1.55, 5.4, 0)], x=4, z=1)
    sign = town.carry(host, [("TH_SIGN_BOARD", 10.9, 9.0, 12.6, 90)])[0]
    town.carry(sign, [("TH_ICON_HAMMER", 0, -3.9, 0.3, 0)])
    for i, c, side in ((4, "CORAL", 1), (0, "TEAL", 1)):
        host = town.on(L[i], "TH_BIG_HOUSE", [top("SHOP", c), ("TH_VAT", 19 * side, 0, -2, 0) if i == 4 else ("TH_SIDE_SHED", 15.6, 0, -2, 0), ("TH_BALCONY", 0, 10.9, 9.6, 0), ("TH_STACK", -12.6, 0, -3, 0, 1.25)], x=-6)
    for i, c in ((1, "CORAL"), (5, "SLATE")):
        town.on(L[i], "TH_CAPTAIN_HOUSE", [(f"TH_CAPTAIN_ROOF_{c}", 0, 24.4, 0, 0), ("TH_WIDOWS_WALK", -2, 37.6, 0, 0) if i == 1 else ("TH_STACK", -10, 24, -4, 0), ("TH_FIGUREHEAD", -2, 12.6, 16, -90, 1.2)], z=-1.5)
    for i in (3, 11, 43):
        parts = [("TH_SHED_ROOF", 0, 13.6, 0, 90)] + ([("TH_SHED_HULL", 1.6, 0.6, 0, -90)] if i != 43 else [("TH_WAGON", 2, 0.4, 4, 90), ("TH_WAGON", 2, 0.4, -9, 80)])
        town.on(L[i], "TH_BOAT_SHED", parts)
    town.on(L[7], "TH_ROPE_WALK", [("TH_ROPE_ROOF", 0, 13, 0, 0), ("TH_CLOTH_RACK", 3, 1.6, -4, 0), ("TH_CLOTH_RACK", 11.4, 1.6, -4, 0)])
    for i in (10, 34, 48):
        town.on(L[i], "TH_SMOKEHOUSE", z=0)
    for i in (18, 20, 32, 40, 42):
        town.on(L[i], "TH_SHACK", z=-2, yaw=(i * 7) % 9 - 4)
    for i in (30, 31):
        town.on(L[i], "TH_HULL_HOUSE")
    for i in (21, 39, 41, 44):
        town.on(L[i], "TH_COTTAGE", x=-3.6)
    town.on(L[45], "TH_NET_LOFT_TEAL")
    for i in (17, 46):
        town.on(L[i], "TH_WATCHTOWER", [("TH_BANNER", -3.4, 40, 9.4, 0), ("TH_BANNER", 3.4, 40, 9.4, 0)])
    # Open lots
    host = town.on(L[28], "TH_GIBBET", yaw=0, z=-3)
    # Kitchen garden and well
    for k in range(4):
        town.on(L[14], "TH_GARDEN_BED", x=-6 + 12 * (k % 2), z=-7 + 8 * (k // 2), check=None)
    town.on(L[14], "TH_TREE", x=11, z=9, check=None)
    town.on(L[14], "TH_BENCH", x=-3, z=10.4, check=None)
    # Training yard of the guard
    for k, x in enumerate((-11, -4, 3)):
        town.on(L[15], "TH_DUMMY", x=x, z=-4 - 2 * (k % 2), check=None)
    for x in (9, 15):
        town.on(L[15], "TH_TARGET", x=x, z=-11, check=None)
    town.on(L[15], "TH_WEAPON_RACK", x=-15, z=4, yaw=90, check=None)
    town.on(L[15], "TH_CRATES", x=13, z=2, yaw=40, check=None)
    town.on(L[15], "TH_NOTICE_BOARD", x=-8, z=13, check=None)
    # Anchor yard
    for x, z, yaw in ((-8, -6, 30), (6, -7, -40)):
        town.on(L[27], "TH_ANCHOR", x=x, z=z, yaw=yaw, check=None, scale=0.8)
    for x, z in ((11, 6), (-11, 6)):
        town.on(L[27], "TH_CASKS", x=x, z=z, check=None)
    town.on(L[27], "TH_HANDCART", x=0, z=7, yaw=20, check=None)
    # Shrine of the drowned; graveyard of prows
    town.on(L[38], "TH_PLINTH", [("TH_FIGUREHEAD", 0, 9.6, 0, -90, 1.5)], z=-2, check=None)
    for x in (-8, 8):
        town.on(L[38], "TH_BANNER_POLE", [("TH_BANNER", 3.2, 16.2, 0, 0)] if x < 0 else [("TH_BANNER", 3.2, 16.2, 0, 0)], x=x, z=5, check=None)
    for k in range(8):
        town.on(L[47], "TH_GRAVE", x=-9 + 6 * (k % 4), z=-9 + 10 * (k // 4), yaw=(k * 37) % 13 - 6, check=None)
    # The road enters between two serpents at either end.
    for v0 in (292, -286):
        near = min(np.linspace(-70, 130, 201), key=lambda u: t.road(u, v0) + abs(u - 40) * 0.004)
        band = [u for u in np.linspace(near - 45, near + 45, 181) if t.road(u, v0) < 0]
        mid, half = (band[0] + band[-1]) / 2, (band[-1] - band[0]) / 2
        for e in (-1, 1):
            u = mid + e * (half + 8.6)
            t.put("TH_GATE_SERPENT", u, v0, yaw=0 if e < 0 else 180, y=t.on(u, v0, 0)[1], check=None)
            town.taken.append((u, v0, 9))
        y = max(t.on(mid - half - 8, v0, 0)[1], t.on(mid + half + 8, v0, 0)[1])
        host = len(t.kit.placements)
        t.put("TH_CHAIN", mid, v0, yaw=0, y=y + 30, check=None, scale=2 * (half + 9.4) / 28)
        print("GATE", round(mid), v0, round(half, 1))
    dress(t, town, L)


def dress(t, town, L):
    """Rubble against walls, a fence or wall round part of each lot, then lamps and clutter along every street."""
    r, kit = town.rng, t.kit
    poor = {18, 20, 32, 40, 42, 45, 10}
    for i, lot in enumerate(L):
        w, d = lot["wide"] / 2, lot["deep"] / 2

        def spot(x, z, lot=lot):
            p = turn((x, 0, z), lot["yaw"])
            return lot["u"] + p[0], lot["v"] + p[2]
        fence = "TH_PALISADE" if i in poor else ("TH_LOW_WALL", "TH_FENCE")[i % 2]
        runs = [(x, -d + 0.8, 0) for x in np.arange(-w + 4.6, w - 3, 8.8)] + [(-w + 0.8, z, 90) for z in np.arange(-d + 5.4, d - 5, 8.8)]
        keep = runs if i in (14, 15, 27, 38, 47) else runs[:2] + runs[-2:]
        for x, z, yaw in keep:
            u, v = spot(x, z)
            if t.road(u, v) > 5 and all(np.hypot(*(pts - (u, v)).T).min() > 2.4 for _, pts in t.outlines):
                t.put(fence, u, v, yaw=lot["yaw"] + yaw + (180 if fence == "TH_PALISADE" else 0), check=None)
                town.taken.append((u, v, 2.4))
        # Two or three things that belong to the house, by its front corners and down its open side.
        pool = (("TH_FISH_RACK", 6.5), ("TH_CRAB_POTS", 5), ("TH_DORY_UP", 9), ("TH_CASKS", 3.4), ("TH_WOODPILE", 4.4), ("TH_NET_RACK", 9)) if i in poor else \
            (("TH_CRATES", 4.8), ("TH_CASKS", 3.4), ("TH_WOODPILE", 4.4), ("TH_PLANTER", 3), ("TH_GARDEN_BED", 5), ("TH_TREE", 3), ("TH_WASHING", 9), ("TH_BENCH", 4))
        made = 0
        for _ in range(26):
            name, size = pool[int(r.integers(len(pool)))]
            u, v = spot(r.uniform(-w + 3, w - 3), r.uniform(-d + 3, d - 2))
            made += town.drop(name, u, v, lot["yaw"] + (90 if name == "TH_WASHING" else 0) + r.uniform(-14, 14), size)
            if made >= (3 if i not in (15, 27, 47) else 1):
                break
    # Lamps every 52 studs, either side in turn; something to look at between them.
    plan = next(p for p in json.loads((prop_tools.ROOT / "assets/source/world/continent/towns.json").read_text(encoding="utf-8")) if p["name"] == "Tideharbor")
    ways = [(s["half"], [(x - t.x, z - t.z) for x, z in s["points"]]) for s in plan["streets"]]
    lamps, clutter = 0, 0
    bits = (("TH_CASKS", 3.4), ("TH_CRATES", 4.8), ("TH_TREE", 2.6), ("TH_PLANTER", 3), ("TH_BENCH", 3.6), ("TH_HANDCART", 5), ("TH_SIGNPOST", 2), ("TH_BANNER_POLE", 2.2), ("TH_WAGON", 6.4), ("TH_DORY", 7), ("TH_TREE", 2.6))
    for n, (half, pts) in enumerate(ways):
        walk, side, last = 0.0, 1 if n % 2 else -1, None
        for p, q in zip(pts, pts[1:]):
            a, b = np.array(p), np.array(q)
            step = np.linalg.norm(b - a)
            along = (b - a) / step
            out = np.array((-along[1], along[0]))
            face = math.degrees(math.atan2(along[0], along[1]))
            walk += step
            if walk > 26 and last != "lamp" or last is None:
                for e in (side, -side):
                    u, v = a + out * e * (half + 3.4)
                    if town.drop("TH_LAMP", u, v, face, 1.6, 0.6):
                        lamps, side, walk, last = lamps + 1, -e, 0.0, "lamp"
                        break
            elif walk > 12:
                name, size = bits[int(r.integers(len(bits)))]
                for e in (side, -side):
                    u, v = a + out * e * (half + size + 2)
                    yaw = face + (0 if e < 0 else 180) + 90 if name in ("TH_BENCH", "TH_PLANTER") else face + 90 + r.uniform(-12, 12)
                    if town.drop(name, u, v, yaw, size, 0.8, parts=[("TH_BANNER", 3.2, 16.2, 0, 0)] if name == "TH_BANNER_POLE" else ()):
                        clutter, side, walk, last = clutter + 1, -e, 14.0, name
                        break
    print("STREETS lamps", lamps, "clutter", clutter)


def main():
    t = Town("L", "town_tideharbor")
    town = Outskirts(t)
    town.make()
    for name, shape, emit in (
            ("TH_HULL_HOUSE", hull_house(), (0, 6, 11)), ("TH_NET_LOFT_TEAL", net_loft(TEALS), (0, 20, 12)), ("TH_NET_LOFT_CORAL", net_loft(TILES), (0, 20, 12)),
            ("TH_COTTAGE", cottage(), (4, 7, 12)), ("TH_INN", inn(), (0, 8, 14)), ("TH_FISH_HALL", fish_hall(), (0, 24, 0)), ("TH_SALVAGE_YARD", salvage(), (0, 18, 13)),
            ("TH_BEACON_MAST", beacon(), (0, 8, 15)), ("TH_DORY", dory(), None), ("TH_DORY_UP", dory_up(), None), ("TH_CRAB_POTS", pots(), None), ("TH_LAMP", lamp(), None),
            ("TH_FENCE", fence(), None), ("TH_ANCHOR", monument(), None),
            ("TH_BENCH", bench(), None), ("TH_HANDCART", handcart(), None), ("TH_WASHING", drying_line(), None), ("TH_NET_RACK", net_rack(), None),
            ("TH_RUBBLE", rubble(), None), ("TH_DRIFTWOOD", driftwood(), None), ("TH_DRIFT", drift(), None),
            ("TH_PAVING", paving(44, (0xA89F89, 0x9B927D, 0x8D8572, 0xA89F89), 0x645F50, 7, stone=6), None)):
        add(t.kit, name, shape, t.mesh, emit)
    t.kit.meshes["TH_NET_RACK"]["seat"] = "free"  # stands on posts
    room = (3, 6, 3)
    bay = [("KEEPER", (-2, 1.55, 1), room, None, 0, "stand")] + [(f"CUSTOMER_{k + 1}", (-5.4 + 4 * k, 0.6, 12.4), room, None, 180, "stand") for k in range(4)]
    for name, shape, emit, slots in (
            ("TH_KEEL_HOUSE_WHITE", keel_house((SHELL, 0xBDB092, 0xA99C7F)), (0, 14, 12), ()), ("TH_KEEL_HOUSE_TAR", keel_house(TARRED, SHELL), (0, 14, 12), ()), ("TH_KEEL_HOUSE_TEAL", keel_house(TEALS), (0, 14, 12), ()),
            ("TH_SHOP_HOUSE_WHITE", shop_house((SHELL, 0xBDB092, 0xA99C7F)), (0, 14, 12), bay), ("TH_SHOP_HOUSE_TAR", shop_house(TARRED), (0, 14, 12), bay), ("TH_BIG_HOUSE", shop_house((BLUE, 0x446A82, 0x527B95), True), (0, 14, 12), ()),
            ("TH_CAPTAIN_HOUSE", captain(), (0, 18, 14), ()), ("TH_BOAT_SHED", boat_shed(), None, ()), ("TH_SHED_HULL", shed_hull(), None, ()), ("TH_ROPE_WALK", rope_walk(), None, ()), ("TH_SMOKEHOUSE", smokehouse(), (0, 8, 11), ()),
            ("TH_SHACK", shack(), (0, 9, 8), ()), ("TH_WATCHTOWER", watchtower(), None, ()), ("TH_GATE_SERPENT", gate_serpent(), None, ())):
        town.house(name, shape, emit, slots)
    add(t.kit, "TH_SHARK", shark(), **LATE["TH_SHARK"][1])
    town.house("TH_GIBBET", gibbet(), None, [("TROPHY", (13.6, 40, 0), (12, 34, 10), "TH_SHARK", 0, "trophy")])
    t.kit.show("TH_HANDCART", "LOAD", (0, 2.8, 0), WIDE, "TH_STAND_IN_BOX", 0, "cargo")
    for slot, x, z, yaw in (("KEEPER", 10, 14, 0), ("CUSTOMER_1", 8, 21, 180), ("CUSTOMER_2", 12, 21, 180), ("CUSTOMER_3", -9, 21, 180)):
        t.kit.show("TH_SALVAGE_YARD", slot, (x, 0, z), room, None, yaw, "stand")
    t.put("TH_PAVING", 0, 0, yaw=0, y=t.y, check=None)
    # East of the road: the ship, the mast, houses
    yard = len(t.kit.placements)
    stand(t, "TH_SALVAGE_YARD", 74, 2)
    town.carry(yard, [("TH_COUNTER", 10, -0.2, 17, 0), ("TH_TILL", 13.6, 3.4, 16.8, 0), ("TH_PEDESTAL", -9, 0, 17, 0), ("TH_PEDESTAL", -14.6, 0, 19, 20), ("TH_SHELF", 17, 0, 14.4, -20)])
    chest = town.carry(yard, [("TH_CHEST", -9.6, 0, 11.6, 25)])[0]
    town.carry(chest, [("TH_CHEST_LID", 0, 2.4, -1.4, 0)])
    stand(t, "TH_BEACON_MAST", 74, -74)
    stand(t, "TH_HULL_HOUSE", 62, 52)
    stand(t, "TH_COTTAGE", 55, 95, face=(16, 104))
    # West side
    stand(t, "TH_FISH_HALL", -72, 4)
    stand(t, "TH_NET_LOFT_TEAL", -60, -44)
    stand(t, "TH_NET_LOFT_CORAL", -40, -64)
    stand(t, "TH_INN", -48, 56)
    stand(t, "TH_COTTAGE", -24, 100, face=(15, 94))
    stand(t, "TH_HULL_HOUSE", -21, -104, face=(20, -98))
    stand(t, "TH_NET_LOFT_TEAL", -16, 134, face=(22, 128))
    stand(t, "TH_NET_LOFT_CORAL", 62, -118, face=(24, -124))
    for u, v, yaw in ((40, -66, 30), (-86, -34, 70), (34, 66, 100), (-34, -92, 10)):
        t.put("TH_DORY", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-80, 42, 20), (88, 34, 120), (-40, 84, 60)):
        t.put("TH_DORY_UP", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-76, -30, 40), (52, 74, 160), (-24, -76, 200), (88, -46, 100)):
        t.put("TH_NET_RACK", u, v, yaw=yaw, check=False)
    for u, v, yaw in ((-50, 28, 60), (48, 30, 10), (-30, -50, 90), (48, -44, 0), (30, 82, 200), (-70, 34, 0), (2, -92, 50)):
        t.put("TH_CRAB_POTS", u, v, yaw=yaw, check=False)
    t.put("TH_ANCHOR", 30, -30, face=(0, 0), check=False)
    for k, (u, v) in enumerate(((-34, 26), (36, 28), (-36, -24))):
        host = len(t.kit.placements)
        t.put("TH_BOOTH", u, v, check=False)
        town.carry(host, [("TH_STALL_AWNING_CORAL" if k == 1 else "TH_STALL_AWNING_BLUE", 0, 12.3, 0, 0)])
        town.shop(host, ("food", "curios", "fish")[k], True)
    for u, v in ((-22, -42), (32, -46), (-18, 46), (34, 44), (47, -18), (-48, -14), (-48, 22), (-6, 76), (38, 74), (-4, -82), (42, -92), (-4, 122)):
        t.put("TH_LAMP", u, v, check=False)
    for u, v, yaw in ((104, 30, 105), (100, 42, 105), (102, -40, 70), (98, -52, 70), (-92, 28, 80), (-94, -24, 100)):
        for e in (-4.9, 4.9):
            t.put("TH_FENCE", u + e * math.cos(math.radians(yaw)), v - e * math.sin(math.radians(yaw)), yaw=yaw, check=False)
    for u, v in ((20, 42), (-41, 4), (43, -6)):
        t.put("TH_BENCH", u, v, check=False)
    t.put("TH_HANDCART", -46, -34, yaw=-30, check=False)
    t.put("TH_WASHING", 78, 84, yaw=70, check=False)
    t.put("TH_WASHING", -48, 104, yaw=100, check=False)
    t.put("TH_NOTICE_BOARD", -30, -34, check=False)
    host = len(t.kit.placements)
    t.put("TH_COOK_POT", 44, 50, check=False)
    town.carry(host, [("TH_COOK_FIRE_GLOW", 0, 0.2, 0, 0)])
    for p in t.kit.placements:
        if "of" not in p and p["mesh"] not in ("TH_PAVING", "TH_RUBBLE", "TH_DRIFT", "TH_DRIFTWOOD"):
            a, b, c, d = t.kit.meshes[p["mesh"]]["box"]
            town.taken.append((p["at"][0] - t.x, p["at"][2] - t.z, max(c - a, d - b) / 2))
    outer(t, town)
    t.view("above", (-120, 190, 200), (14, 0, 0))
    t.view("town", (-330, 330, 420), (10, 20, 0))
    t.view("road_south", (38, 214, 7), (8, 20, 20))
    t.view("square_east", (-30, 4, 7), (74, 0, 22))
    t.view("square_west", (30, -4, 7), (-72, 4, 16))
    t.view("road_north", (40, -196, 7), (10, -20, 24))
    t.view("shop", (26, 6, 7), (74, 2, 18))
    t.view("ship", (170, 100, 190), (90, 0, 16))
    t.view("houses", (20, 60, 7), (66, 70, 11))
    t.view("lofts", (-22, -14, 7), (-58, -58, 18))
    t.view("inn", (-18, 26, 6), (-48, 56, 16))
    t.view("hall", (-40, 4, 6), (-72, 4, 9))
    t.view("mast", (48, -46, 6), (74, -74, 40))
    t.view("nest", (52, -46, 96), (74, -74, 92))
    t.view("back", (120, 78, 40), (44, 30, 16))
    t.view("far", (520, -460, 60), (30, 0, 40))
    t.kit.free("TH_CHAIN")
    t.kit.finish()


if __name__ == "__main__":
    main()
