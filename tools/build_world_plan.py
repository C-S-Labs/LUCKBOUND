"""Plain full-size outlines of the towns, outposts and dungeon mouths proposed in docs/world/WORLD_FRAMEWORK.md.

They are for walking: judging size, layout, walls and sight lines before anything is modelled. tools/build_world.py packs them
with the rest of the review place, where "/plan off" shows today's towns instead. Delete this file once every town is rebuilt.

python tools/build_world_plan.py      draws build/world_plan.png and reports each town (needs the exported land)
"""

import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTINENT = ROOT / "assets/source/world/continent"
sys.path[:0] = [str(CONTINENT), str(ROOT / "tools")]
import grounds  # noqa: E402

COLORS = {
    "wall": 0x6B6F78, "gate": 0xE8703A, "landmark": 0x8E6BD8, "shop": 0xF2C14E, "counter": 0xFFF3C4, "home": 0xE9E4DA, "craft": 0xB07A4A,
    "guard": 0xC94F4F, "faith": 0x7FC4E8, "store": 0x9AA08C, "water": 0x3F8FC4, "deck": 0xB99A6B, "path": 0xD8C38F, "mouth": 0x4FE0C0,
    "inn": 0xE58FB0, "door": 0x3A2A22, "floor": 0xC9BFD8, "throne": 0xFFD84A, "garden": 0x5FA65A,
    "field": 0x6FE3FF, "core": 0x3FB4FF, "ring": 0xFFC94A, "beam": 0x5FCBFF,
}
GLOW = {"field": 0.55, "core": 0.0, "beam": 0.45, "throne": 0.0}  # these shine; the number is how see-through they are
# Studs wide, high and deep.
SIZES = {"home": (28, 24, 24), "shop": (28, 20, 22), "craft": (38, 24, 30), "guard": (28, 30, 26), "faith": (34, 46, 42), "store": (36, 20, 26), "noble": (44, 36, 36), "inn": (40, 30, 32)}
USES = {
    "shop": ["Weapons", "Armour", "Potions", "Food", "Maps", "Trinkets", "General goods", "Clothes"],
    "craft": ["Smith", "Carpenter", "Mason", "Tanner", "Potter", "Weaver"],
    "guard": ["Guard house", "Barracks", "Armoury"], "faith": ["Shrine"], "store": ["Storehouse", "Stables", "Granary"],
    "inn": ["Inn", "Tavern", "Bath house", "School"],
}
# For the people who will live here: beds in a home, workers in each other kind. A town must house everyone who works in it.
BEDS = {"home": 4, "noble": 4, "inn": 2, "guard": 4}
WORKERS = {"shop": 1, "craft": 2, "guard": 4, "faith": 1, "store": 1, "inn": 2}
CLEAR_FRONT = 26  # nothing stands this far in front of a counter

# What each town is. Radius and landmark height are the framework's table; mix is how many of each building to aim for.
TOWNS = {
    "Wayhaven": dict(radius=560, clear=640, landmark=("Citadel", 340, 260), layout="rings", mix=dict(inn=5, noble=16, shop=24, craft=24, guard=9, faith=3, store=16, home=104)),
    "Bellmeadow": dict(radius=240, landmark=("Bell tower", 80, 26), layout="green", mix=dict(inn=1, shop=5, craft=3, faith=1, store=3, home=18)),
    "Reedwick": dict(radius=280, landmark=("Heron lantern", 90, 30), layout="islands", mix=dict(inn=1, shop=6, craft=5, guard=1, faith=1, store=4, home=20)),
    "Tideharbor": dict(radius=300, landmark=("Lighthouse", 110, 36), layout="terraces", mix=dict(inn=2, shop=8, craft=6, guard=2, faith=1, store=7, home=24)),
    "Saffron Wells": dict(radius=380, landmark=("Sun dome", 140, 70), layout="quarter", mix=dict(inn=3, shop=16, craft=8, guard=3, faith=2, store=7, home=32)),
    "Cinder Quay": dict(radius=380, landmark=("Great forge", 160, 70), layout="street", mix=dict(inn=2, shop=10, craft=18, guard=4, faith=1, store=10, home=26)),
    "Highwatch": dict(radius=400, landmark=("Keep", 200, 80), layout="tiers", mix=dict(inn=2, shop=10, craft=8, guard=14, faith=2, store=8, home=28)),
    "Rimeford": dict(radius=340, landmark=("Hearth hall", 220, 76), layout="hearth", mix=dict(inn=2, shop=8, craft=7, guard=6, faith=1, store=6, home=20)),
}
# Region, X, Z of its six to eight buildings.
OUTPOSTS = [("Ethereal Scape", -4832, -4576), ("Hollowfen", -5088, -1152), ("Azure Coast", -3296, 4768), ("Sunscar", 1728, 4064), ("Emberfall", 6336, -256), ("Stormreach", 5472, -4800)]


def facing(dx, dz):
    """Yaw in degrees that points a Roblox part's front along this direction."""
    return math.degrees(math.atan2(-dx, -dz))


class Plan:
    def __init__(self, height):
        self.height, self.items, self.taken, self.fronts, self.group = height, [], [], [], ""
        self.people = {}  # beds and workers of each town
        places = json.loads((CONTINENT / "places.json").read_text(encoding="utf-8"))
        self.towns = {t["name"]: (t["x"] * 16.0, -t["y"] * 16.0) for t in places["towns"]}
        self.lines = [(np.array([[p[0] * 16, -p[1] * 16] for p in r["points"]], float), r["width"] / 2) for r in places["roads"].values()]
        self.roads = np.concatenate([np.column_stack([p, np.full(len(p), half)]) for p, half in self.lines])
        self.sites = json.loads((CONTINENT.parent / "entrances/sites.json").read_text(encoding="utf-8"))
        self.mouths = []

    def y(self, x, z):
        n = len(self.height)
        return float(self.height[min(max(int((z + 8192) // 4), 0), n - 1), min(max(int((x + 8192) // 4), 0), n - 1)])

    def off_road(self, x, z):
        return float((np.hypot(self.roads[:, 0] - x, self.roads[:, 1] - z) - self.roads[:, 2]).min())

    def add(self, kind, x, z, size, yaw, bottom, name="", see=0):
        self.items.append(dict(g=self.group, k=kind, n=name, at=[round(x, 1), round(bottom + size[1] / 2, 1), round(z, 1)], s=[round(v, 1) for v in size],
                               yaw=round(yaw, 1), see=see))

    def build(self, kind, x, z, yaw, size=None, name="", see=0, spread=14):
        """One building if its ground is dry, fairly level and free. A shop also keeps the space before its counter."""
        spread = min(spread, 7) if kind == "shop" else spread
        wide, tall, deep = size or SIZES[kind]
        a = math.radians(yaw)
        front, side = np.array([-math.sin(a), -math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        here = np.array([x, z])
        marks = [here + side * (u * wide / 2) + front * (v * deep / 2) for u in (-1, 0, 1) for v in (-1, 0, 1)]
        levels = [self.y(*m) for m in marks]
        reach = math.hypot(wide, deep) / 2
        if min(levels) < 8 or max(levels) - min(levels) > spread or min(self.off_road(*m) for m in marks) < 5:
            return False
        if any(math.hypot(x - p, z - q) < (reach + r) * 0.86 + 4 for p, q, r in self.taken) or any(math.hypot(x - p, z - q) < reach + r for p, q, r in self.fronts):
            return False
        door = here + front * (deep / 2 + CLEAR_FRONT / 2)
        if kind == "shop" and any(math.hypot(door[0] - p, door[1] - q) < r + CLEAR_FRONT / 2 for p, q, r in self.taken):
            return False
        if kind != "landmark" and any(math.hypot(*(here + front * (deep / 2 + 14) - (p, q))) < r * 0.86 for p, q, r in self.taken):
            return False  # someone has to get in at the door
        if any((grounds.past(yaw_, m[0] - sx, sz - m[1]) < 24) for sx, sz, yaw_ in self.mouths if math.hypot(sx - x, sz - z) < 400 for m in marks):
            return False
        self.taken.append((x, z, reach))
        self.add("home" if kind == "noble" else kind, x, z, (wide, tall + max(levels) - min(levels) + 1, deep), yaw, min(levels) - 1, name, see)
        count = self.people.setdefault(self.group, [0, 0])
        count[0] += BEDS.get(kind, 0)
        count[1] += WORKERS.get(kind, 0)
        if kind == "shop":
            self.fronts.append((*door, CLEAR_FRONT / 2))
            at = here + front * (deep / 2 + 1.5)
            self.add("counter", *at, (wide * 0.7, 4, 3), yaw, self.y(*at))
        elif kind != "landmark":
            at = here + front * (deep / 2 + 0.3)
            self.add("door", *at, (8, 12, 1), yaw, self.y(*at))
            self.fronts.append((*(here + front * (deep / 2 + 9)), 8))  # nothing later may close the way in
        return True

    def frame(self, x, z, yaw):
        """add() for a building with rooms: right and back from its middle, up from the ground given."""
        a = math.radians(yaw)

        def put(kind, right, back, up, size, name="", see=0, turn=0.0):
            self.add(kind, x + right * math.cos(a) + back * math.sin(a), z - right * math.sin(a) + back * math.cos(a), size, yaw + turn, up, name, see)
        return put

    @staticmethod
    def room(put, right, back, up, size, door=(14, 18), thick=6, kind="landmark", name="", see=0, roof=True, back_door=False):
        """Four walls with a doorway in front, a floor and a roof, so a player or an NPC can walk in."""
        wide, tall, deep = size
        gap, high = door
        put("floor", right, back, up - 1, (wide, 1.2, deep))
        for side in (-1, 1):
            put(kind, right + side * (wide - thick) / 2, back, up, (thick, tall, deep))
        for face, opened in ((-1, True), (1, back_door)):
            at = back + face * (deep - thick) / 2
            if opened:
                part = (wide - gap) / 2 - thick
                for side in (-1, 1):
                    put(kind, right + side * (gap + part) / 2, at, up, (part, tall, thick))
                put(kind, right, at, up + high, (gap, tall - high, thick), name if face < 0 else "", see if face < 0 else 0)
            else:
                put(kind, right, at, up, (wide - 2 * thick, tall, thick))
        if roof:
            put(kind, right, back, up + tall, (wide, 3, deep))

    @staticmethod
    def stairs(put, right, start, up, height, wide, step=1.25, run=2.5, back=1):
        """Steps a character walks up, rising away from the front (or towards it with back=-1)."""
        count = math.ceil(height / step)
        for k in range(count):
            put("floor", right, start + back * (k + 0.5) * run, up, (wide, height * (k + 1) / count, run))
        return count * run

    def citadel(self, name, height, x, z):
        """Wayhaven's citadel, a small walled city of its own on a stepped base, facing the plaza at (x, z). Players can walk from
        the plaza up the grand stair, through the gate and court, into the great hall, and up to the gallery over the throne."""
        wide, deep, best, ward = 250, 236, None, 212
        for far in range(ward + 60, 340, 6):
            for a in np.arange(0, 2 * math.pi, 0.05):
                u, v = x + math.cos(a) * far, z + math.sin(a) * far
                rim = [(u + math.cos(b) * (ward + 10), v + math.sin(b) * (ward + 10)) for b in np.arange(0, 2 * math.pi, 0.2)]
                if min(self.off_road(*m) for m in rim) < 4 or far + ward > 526:
                    continue
                yaw = facing(x - u, z - v)
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                levels = [self.y(u + p * c + q * s, v - p * s + q * c) for p in np.linspace(-wide / 2, wide / 2, 9) for q in np.linspace(-deep / 2 - 40, deep / 2, 9)]
                cost = max(levels) - min(levels) + far * 0.05
                if best is None or cost < best[0]:
                    best = cost, u, v, yaw, min(levels), max(levels)
        if best is None:
            raise SystemExit("no room for the citadel")
        _, u, v, yaw, low, high = best
        put, base = self.frame(u, v, yaw), high + 14
        front = -deep / 2
        put("wall", 0, 0, low - 2, (wide, base - low + 1, deep))
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        foot = self.y(u + (front - 44) * s, v + (front - 44) * c)
        # The grand stair, rising to the gate.
        climb = base - foot
        count = math.ceil(climb / 1.25)
        for k in range(count):
            put("floor", 0, front - (count - k - 0.5) * 2.5, foot - 6, (56, 6 + climb * (k + 1) / count, 2.5))
        # Outer wall, gate house, corner towers with spires.
        for side in (-1, 1):
            put("wall", side * (wide / 2 - 6), 0, base, (12, 46, deep))
            put("wall", side * (wide / 4 + 14), front + 6, base, (wide / 2 - 28, 46, 12))
            put("landmark", side * 30, front + 8, base, (28, 92, 34))
            put("core", side * 30, front + 8, base + 100, (10, 24, 10), turn=45)
            for end in (-1, 1):
                put("landmark", side * (wide / 2 - 12), end * (deep / 2 - 12), base, (38, 110, 38))
                put("core", side * (wide / 2 - 12), end * (deep / 2 - 12), base + 116, (12, 16, 12), turn=45)
                put("landmark", side * (wide / 2 - 12), end * (deep / 2 - 12), base + 138, (24, 40, 24))
        put("wall", 0, deep / 2 - 6, base, (wide, 46, 12))
        put("gate", 0, front + 8, base + 34, (32, 24, 26), "Citadel gate", 700)
        # Court with a fountain; a range of rooms down each side.
        put("water", 0, front + 62, base, (26, 5, 26), "Court: gathering place", 160)
        for side, rooms in ((-1, ("Royal guard", "Kitchens")), (1, ("Council", "Archive"))):
            for k, label in enumerate(rooms):
                turned = self.frame(u + side * 88 * c + (front + 62 + k * 74) * s, v - side * 88 * s + (front + 62 + k * 74) * c, yaw + side * 90)
                self.room(turned, 0, 0, base, (62, 40, 44), (12, 16), 5, "landmark", label, 160)
        # The great hall: pillars, a throne on a dais, stairs both sides to a gallery.
        hall = 44
        self.room(put, 0, hall, base, (118, 84, 128), (24, 32), 8, name="Great hall", see=300)
        for side in (-1, 1):
            for k in range(4):
                put("wall", side * 26, hall - 42 + k * 26, base, (7, 84, 7))
            self.stairs(put, side * 44, hall - 34, base, 34, 14)
            put("floor", side * 44, hall + 46, base + 32, (14, 2, 24))
        put("floor", 0, hall + 50, base + 32, (74, 2, 16), "Gallery", 120)
        put("floor", 0, hall + 40, base, (44, 3, 32))
        put("throne", 0, hall + 50, base + 3, (12, 18, 8), "Throne", 160)
        # Over the hall the spire hangs in pieces round a core of Fate light, with gold rings, and never touches the roof.
        put("landmark", 0, hall + 14, base + 87, (78, 34, 78))
        put("core", 0, hall + 14, base + 129, (24, 44, 24), turn=45)
        put("landmark", 0, hall + 14, base + 181, (56, 56, 56), turn=15)
        put("core", 0, hall + 14, base + 241, (12, 14, 12), turn=45)
        put("landmark", 0, hall + 14, base + 259, (32, 40, 32), turn=30)
        put("landmark", 0, hall + 14, base + 305, (13, height - 305, 13), f"{name}, {height} studs", 6000)
        sx, sz = u + (hall + 14) * s, v + (hall + 14) * c
        self.halo(sx, sz, 64, base + 149, 6, 36)
        self.halo(sx, sz, 46, base + 247, 5, 28)
        for side in (-1, 1):
            put("landmark", side * 48, hall + 14, base + 96, (24, 70, 24))
            put("landmark", side * 48, hall + 14, base + 174, (13, 44, 13))
        # Power runs from the core to the pylons of the outer wall, high over the streets.
        for k in range(6):
            a = k * math.pi / 3 + 0.35
            ex, ez = x + math.cos(a) * 548, z + math.sin(a) * 548
            top, end = np.array([sx, base + 150, sz]), np.array([ex, self.y(ex, ez) + 74, ez])
            self.pylon(ex, ez, facing(math.cos(a), math.sin(a)), self.y(ex, ez) - 4, 60, 26)
            for q in range(12):  # hung in short level steps, drawn as links
                p0, p1 = (top + (end - top) * w for w in (q / 12, (q + 1) / 12))
                mid, run = (p0 + p1) / 2, math.hypot(p1[0] - p0[0], p1[2] - p0[2])
                self.add("beam", mid[0], mid[2], (2, 2, run * 0.7), facing(p1[0] - p0[0], p1[2] - p0[2]), mid[1])
        # The inner wall with its own gate, and the castle grounds between it and the citadel.
        to_plaza = math.atan2(z - v, x - u)
        self.wall(u, v, ward, 40, 12, (math.degrees(to_plaza) + 180, 360), (math.degrees(to_plaza),), "field", [to_plaza], 5)

        def ground(right, back):
            return self.y(u + right * c + back * s, v - right * s + back * c)
        put("path", -164, 0, ground(-164, 0) - 3, (52, 4.5, 110), "Training yard", 260)
        for k in range(5):
            put("store", -164, -40 + k * 20, ground(-164, -40 + k * 20), (3, 9, 3))
        put("path", 164, 0, ground(164, 0) - 3, (52, 4.5, 130), "Royal gardens", 260)
        put("water", 164, 0, ground(164, 0), (16, 4, 16))
        for k in (-52, -30, 30, 52):
            put("garden", 164, k, ground(164, 0), (40, 7, 10))
        for kind, label, right, back, size, turn in (("faith", "Fate shrine", 0, 158, (44, 56, 40), 180), ("store", "Mounts and skiffs", -78, 152, (46, 22, 28), 180),
                                                     ("craft", "Royal armoury", 78, 152, (46, 26, 28), 180), ("guard", "Barracks", -88, -146, (44, 28, 26), 0), ("guard", "Wardens' hall", 88, -146, (44, 32, 26), 0)):
            level = min(ground(right + p * size[0] / 2, back + q * size[2] / 2) for p in (-1, 1) for q in (-1, 1))
            put(kind, right, back, level - 1, size, label, 160, turn)
            way = 1 if turn else -1
            put("door", right, back + way * (size[2] / 2 + 0.3), ground(right, back + way * size[2] / 2), (10, 14, 1))
        for far in range(0, ward + 15, 25):  # nothing of the town stands inside
            for a in np.arange(0, 2 * math.pi, 25 / max(far, 4)):
                self.taken.append((u + math.cos(a) * far, v + math.sin(a) * far, 20))
        print(f"  citadel at {u:.0f}, {v:.0f}, base {base:.0f}, ground {low:.0f} to {high:.0f}, stair {count} steps")

    def tower(self, name, height, wide, x, z, yaw=0.0):
        """The landmark: a broad foot, a body and a spire, at its full height. Tries spots near the one asked for."""
        for far in range(0, 260, 14):
            for turn in np.arange(0, 6.28, 0.5):
                u, v = x + math.cos(turn) * far, z + math.sin(turn) * far
                if self.build("landmark", u, v, yaw, (wide, height * 0.3, wide), "", 0, 26):
                    solid = self.items.pop()  # its place is taken; now the same thing with a door and a room inside
                    floor, foot = max(self.y(u + p, v + q) for p in (-wide / 2, 0, wide / 2) for q in (-wide / 2, 0, wide / 2)), solid["at"][1] + solid["s"][1] / 2
                    at = facing(*np.subtract(self.towns.get(self.group, (x, z)), (u, v)))
                    put = self.frame(u, v, at)
                    put("floor", 0, 0, solid["at"][1] - solid["s"][1] / 2, (wide, floor - solid["at"][1] + solid["s"][1] / 2, wide))
                    door = (min(16, wide * 0.4), min(20, (foot - floor) * 0.7))
                    self.room(put, 0, 0, floor, (wide, foot - floor, wide), door, 4, name=f"{name}, {height} studs", see=3000)
                    drop = floor - self.y(u - math.sin(math.radians(at)) * (wide / 2 + 12), v - math.cos(math.radians(at)) * (wide / 2 + 12))
                    for k in range(math.ceil(max(drop, 0) / 1.25)):
                        put("floor", 0, -wide / 2 - (k + 0.5) * 2.5, floor - (k + 1) * 1.25 - 8, (door[0] + 6, 8, 2.5))
                    self.add("landmark", u, v, (wide * 0.62, height * 0.4, wide * 0.62), at, foot)
                    self.add("core", u, v, (wide * 0.2, height * 0.06, wide * 0.2), at + 45, foot + height * 0.42)
                    self.add("landmark", u, v, (wide * 0.32, height * 0.2, wide * 0.32), at, foot + height * 0.5)
                    self.halo(u, v, wide * 0.5, foot + height * 0.44, max(wide * 0.05, 2), 20)
                    return u, v
        raise SystemExit(f"no room for {name}")

    def pylon(self, x, z, yaw, bottom, height, wide):
        """A leaning-in post that stops short of the crystal it holds up."""
        self.add("landmark", x, z, (wide, height * 0.55, wide), yaw, bottom)
        self.add("landmark", x, z, (wide * 0.62, height * 0.45, wide * 0.62), yaw, bottom + height * 0.55)
        self.add("core", x, z, (wide * 0.34, wide * 0.8, wide * 0.34), yaw + 45, bottom + height + 7)

    def halo(self, x, z, radius, up, thick=5, count=28, gap=()):
        """A gold ring hanging level in the air."""
        for k in range(count):
            if k in gap:
                continue
            a = 2 * math.pi * k / count
            self.add("ring", x + math.cos(a) * radius, z + math.sin(a) * radius, (2 * math.pi * radius / count + 1, thick, thick), facing(math.cos(a), math.sin(a)), up)

    def moat(self, x, z, radius, wide, main):
        """Water all the way round, with a bridge at every road. The one nearest the main gate is a drawbridge. The outline lies on
        the ground; the real one is cut into the land."""
        step = 2 * math.pi / round(2 * math.pi * radius / 26)
        for k in range(round(2 * math.pi / step)):
            u, v = x + math.cos(k * step) * radius, z + math.sin(k * step) * radius
            if self.off_road(u, v) > 16:
                low = min(self.y(x + math.cos(k * step) * r, z + math.sin(k * step) * r) for r in (radius - wide / 2, radius, radius + wide / 2))
                high = max(self.y(x + math.cos(k * step) * r, z + math.sin(k * step) * r) for r in (radius - wide / 2, radius, radius + wide / 2))
                self.add("water", u, v, (30, high - low + 1, wide), facing(math.cos(k * step), math.sin(k * step)), low - 0.4)
            self.taken.append((u, v, wide / 2 + 4))
        holes = self.crossings(x, z, radius)
        drawn = min(holes, key=lambda h: abs((h - math.radians(main) + math.pi) % (2 * math.pi) - math.pi))
        for a in holes:
            u, v = x + math.cos(a) * radius, z + math.sin(a) * radius
            near = self.roads[np.hypot(self.roads[:, 0] - u, self.roads[:, 1] - v).argsort()[:6], :2]
            dx, dz = near[np.hypot(*(near - near[0]).T).argmax()] - near[0]
            put, y = self.frame(near[0][0], near[0][1], facing(dx, dz)), self.y(u, v)
            for side in (-1, 1):
                put("gate" if a == drawn else "deck", side * 24, 0, y - 6, (4, 12, wide + 22))
                for end in (-1, 1):
                    put("gate" if a == drawn else "deck", side * 24, end * (wide / 2 + 9), y - 6, (8, 34 if a == drawn else 18, 8))
            if a == drawn:
                put("field", 0, 0, y - 0.6, (44, 1.2, wide + 6), "Light bridge: can be switched off", 700)

    def crossings(self, x, z, radius):
        """Angles at which a road crosses this circle."""
        out = []
        for p, _ in self.lines:
            far = np.hypot(p[:, 0] - x, p[:, 1] - z) - radius
            for i in np.nonzero(far[:-1] * far[1:] <= 0)[0]:
                a = math.atan2(p[i, 1] - z, p[i, 0] - x)
                if all(abs((a - b + math.pi) % (2 * math.pi) - math.pi) > 80 / radius for b in out):
                    out.append(a)
        return out

    def wall(self, x, z, radius, height, thick, arc=(0.0, 360.0), gates=(), kind="wall", holes=None, towers=0):
        """A wall round part of a circle, standing on the land. Roads pass through: at a gate house where gates says so."""
        half = math.radians(arc[1]) / 2
        step = 2 * half / round(2 * half * radius / 26)
        middle, count, holes = math.radians(arc[0]), round(half / step), self.crossings(x, z, radius) if holes is None else holes

        def off(a, b):
            return abs((a - b + math.pi) % (2 * math.pi) - math.pi)
        for k in range(-count, count):
            a = middle + (k + 0.5) * step
            if any(off(a, h) * radius < 36 for h in holes):
                continue
            u, v = x + math.cos(a) * radius, z + math.sin(a) * radius
            spots = [self.y(x + math.cos(a + d) * radius, z + math.sin(a + d) * radius) for d in (-step / 2, 0, step / 2)]
            if min(spots) < 6:
                continue
            solid = height * 0.35 if kind == "field" else height
            self.add("wall" if kind == "field" else kind, u, v, (28, solid + max(spots) - min(spots) + 4, thick), facing(math.cos(a), math.sin(a)), min(spots) - 4)
            if kind == "field":  # a low wall with a barrier of light standing on it
                self.add("field", u, v, (28, height - solid, 2), facing(math.cos(a), math.sin(a)), max(spots) + solid)
            self.taken.append((u, v, 14))
            if towers and k % towers == 0:
                self.pylon(u, v, facing(math.cos(a), math.sin(a)), min(spots) - 4, height * 1.3 + max(spots) - min(spots), 26)
                self.taken.append((u, v, 22))
        made = 0
        for a in sorted(holes, key=lambda h: min((off(h, math.radians(g)) for g in gates), default=9)):
            if off(a, middle) > half + 0.1 or made >= len(gates):
                continue
            made += 1
            for side in (-1, 1):
                b = a + side * 38 / radius
                u, v = x + math.cos(b) * radius, z + math.sin(b) * radius
                self.add("gate", u, v, (22, height * 1.5 + 6, 26), facing(math.cos(a), math.sin(a)), self.y(u, v) - 6)
                self.taken.append((u, v, 16))
            u, v = x + math.cos(a) * radius, z + math.sin(a) * radius
            self.add("gate", u, v, (44, 10, 20), facing(math.cos(a), math.sin(a)), self.y(u, v) + max(height, 26) + 6, "Gate", 700)  # a floating keystone
        return len(holes), made

    def fill(self, name, mix, spots, inward=None):
        """Hand out the town's buildings over these spots (x, z, yaw, kinds), in order, until each kind has its number."""
        left, count = dict(mix), {}
        for x, z, yaw, kinds in spots:
            for kind in kinds:
                if left.get(kind, 0) > 0:
                    n = count.get(kind, 0)
                    use = {"home": "Home", "noble": "Noble house"}.get(kind) or USES[kind][n % len(USES[kind])]
                    if self.build(kind, x, z, yaw, None, use, 70):
                        left[kind] -= 1
                        count[kind] = n + 1
                        break
        return sum(count.values()), {k: v for k, v in left.items() if v}

    def along_roads(self, x, z, low, high, kinds, step=9):
        """Spots on both sides of the roads, facing them."""
        out = []
        for p, half in self.lines:
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
            for s in np.arange(0, run[-1], step):
                u, v = np.interp(s, run, p[:, 0]), np.interp(s, run, p[:, 1])
                if not low <= math.hypot(u - x, v - z) <= high:
                    continue
                dx, dz = np.interp(s + 12, run, p[:, 0]) - np.interp(s - 12, run, p[:, 0]), np.interp(s + 12, run, p[:, 1]) - np.interp(s - 12, run, p[:, 1])
                size = math.hypot(dx, dz) or 1
                for side in (-1, 1):
                    nx, nz = -dz / size * side, dx / size * side
                    out.append((u + nx * (half + 24), v + nz * (half + 24), facing(-nx, -nz), kinds))
        out.sort(key=lambda q: math.hypot(q[0] - x, q[1] - z))
        return out

    @staticmethod
    def ring(x, z, radius, kinds, outward=False, step=9, spread=False):
        """Spots round a circle; spread hands them out all the way round instead of from one end."""
        out = []
        for a in np.arange(0, 2 * math.pi, step / radius):
            c, s = math.cos(a), math.sin(a)
            out.append((x + c * radius, z + s * radius, facing(c, s) if outward else facing(-c, -s), kinds))
        if spread:  # five goes round, each starting between the last
            out = [q for k in range(5) for q in out[k::5]]
        return out

    def sea_side(self, x, z):
        """Direction, in degrees, of the nearest open water."""
        for far in range(300, 4000, 60):
            for a in range(0, 360, 6):
                if self.y(x + math.cos(math.radians(a)) * far, z + math.sin(math.radians(a)) * far) < 0:
                    return a
        return 0

    def town(self, name):
        t, (x, z) = TOWNS[name], self.towns[name]
        self.group, r, layout, mix = name, t["radius"], t["layout"], t["mix"]
        rng, ring, walls = np.random.default_rng(sum(map(ord, name))), self.ring, None
        self.taken.append((x, z, 34))  # the open middle, where people arrive
        label, tall, wide = t["landmark"]
        if layout == "rings":  # a palace, then rings of nobles, market, homes and trades, all inside one wall
            walls = self.wall(x, z, r - 12, 44, 14, gates=(-20, 145, 218), kind="field", towers=8)
            self.moat(x, z, r + 34, 46, -20)
            self.citadel(label, tall, x, z)
            spots = self.along_roads(x, z, 60, 330, ["inn", "shop"]) + ring(x, z, 118, ["noble", "faith"]) + ring(x, z, 215, ["noble", "guard"]) + ring(x, z, 262, ["noble", "faith"], True)
            spots += ring(x, z, 322, ["shop", "home"]) + ring(x, z, 372, ["home"], True) + ring(x, z, 424, ["home"])
            spots += ring(x, z, 470, ["craft", "store"], True, 11, True) + ring(x, z, 516, ["guard", "store", "home"], False, 11, True)
        elif layout == "green":  # loose cottages round a green, with no wall at all
            self.tower(label, tall, wide, x + 70, z)
            spots = ring(x, z, 92, ["inn", "shop", "faith"], step=40)
            for _ in range(900):
                a, far = rng.uniform(0, 6.28), rng.uniform(120, r)
                spots.append((x + math.cos(a) * far, z + math.sin(a) * far, facing(-math.cos(a), -math.sin(a)) + rng.uniform(-40, 40), ["shop", "craft", "store", "home"] if far < 170 else ["home", "store", "craft"]))
        elif layout == "islands":  # clusters on decks in shallow water, joined by the roads; one drawbridge
            self.tower(label, tall, wide, x, z + 74)
            spots, holes = [], self.crossings(x, z, r - 30)
            for a in np.arange(0, 2 * math.pi, 26 / (r - 30)):
                u, v = x + math.cos(a) * (r - 30), z + math.sin(a) * (r - 30)
                if self.off_road(u, v) > 22:
                    self.add("water", u, v, (30, 1.2, 56), facing(math.cos(a), math.sin(a)), self.y(u, v) - 0.2)
                    self.taken.append((u, v, 26))
            for a in holes[:1]:
                u, v = x + math.cos(a) * (r - 30), z + math.sin(a) * (r - 30)
                self.add("gate", u, v, (44, 6, 14), facing(math.cos(a), math.sin(a)), self.y(u, v) + 30, "Drawbridge", 700)
            for k in range(6):
                a = k * math.pi / 3 + 0.4
                u, v = x + math.cos(a) * 158, z + math.sin(a) * 158
                spots += ring(u, v, 38, ["inn", "shop", "faith", "craft", "home", "guard", "store"], step=16) + ring(u, v, 74, ["home", "store", "craft", "shop"], step=16)
            spots += ring(x, z, 84, ["shop", "home"])
        elif layout == "terraces":  # rows that step down towards the sea, a parapet on that side only
            sea = self.sea_side(x, z)
            walls = self.wall(x, z, r - 10, 16, 10, (sea, 150))
            c, s = math.cos(math.radians(sea)), math.sin(math.radians(sea))
            self.tower(label, tall, wide, x + c * (r - 80), z + s * (r - 80))
            spots = self.along_roads(x, z, 50, 200, ["inn", "shop"])
            for row, kinds in zip((60, 120, 180, 235, -60, -120, -180), (["shop", "faith"], ["craft", "store"], ["store", "craft", "guard"], ["store", "guard"], ["home", "faith"], ["home", "guard"], ["home"])):
                for along in range(-250, 251, 9):
                    if math.hypot(row, along) < r - 24:
                        spots.append((x + c * row - s * along, z + s * row + c * along, facing(c, s), [*kinds, "home"]))
        elif layout == "quarter":  # an old walled half round the wells, an open camp beyond it
            holes = self.crossings(x, z, 210)
            old = math.degrees(holes[0]) if holes else 0
            walls = self.wall(x, z, 210, 30, 12, (old, 200), gates=(old,))
            c, s = math.cos(math.radians(old)), math.sin(math.radians(old))
            self.tower(label, tall, wide, x + c * 110 - s * 60, z + s * 110 + c * 60)
            spots = self.along_roads(x, z, 50, 190, ["inn", "shop"]) + ring(x, z, 90, ["faith", "shop"]) + ring(x, z, 140, ["craft", "guard", "home"]) + ring(x, z, 180, ["home", "store"])
            for k in range(7):  # caravan camps: tents round a fire
                a = math.radians(old) + math.pi + (k - 3) * 0.55
                u, v = x + math.cos(a) * 292, z + math.sin(a) * 292
                spots += ring(u, v, 46, ["shop", "store", "craft", "home"], step=18) + ring(u, v, 84, ["home", "store"], step=18)
        elif layout == "street":  # one long working street from the forge to the quay; a wall towards the volcano
            walls = self.wall(x, z, r - 12, 40, 20, (-20, 130), gates=(-20,))
            self.tower(label, tall, wide, x + 110, z)
            spots = self.along_roads(x, z, 50, 230, ["inn", "shop", "craft"]) + self.along_roads(x, z, 130, r - 20, ["craft", "store", "guard"])
            back = [(q[0] + math.sin(math.radians(q[2])) * 44, q[1] + math.cos(math.radians(q[2])) * 44, q[2], ["faith", "home", "store", "craft"]) for q in self.along_roads(x, z, 50, r - 30, [])]
            further = [(q[0] + math.sin(math.radians(q[2])) * 40, q[1] + math.cos(math.radians(q[2])) * 40, q[2], ["home", "guard", "store", "craft"]) for q in back]
            spots += back + further
        elif layout == "tiers":  # half rings climbing to a keep, with one gate where the pass comes in
            high = max(((self.y(x + math.cos(a) * 200, z + math.sin(a) * 200), a) for a in np.arange(0, 6.28, 0.15)))[1]
            c, s, deg = math.cos(high), math.sin(high), math.degrees(high)
            kx, kz = self.tower(label, tall, wide, x + c * 210, z + s * 210)
            walls = self.wall(x, z, r - 12, 48, 16, (deg + 180, 170), gates=(deg + 180,))
            spots = self.along_roads(x, z, 50, 220, ["inn", "shop"])
            for k, kinds in enumerate((["faith", "guard"], ["guard", "store"], ["craft", "guard"], ["home", "shop"], ["home", "craft"], ["home", "store"], ["home", "guard"])):
                spots += ring(kx, kz, 100 + k * 56, [*kinds, "home"], True)
            spots = [q for q in spots if math.hypot(q[0] - x, q[1] - z) < r - 34]
        else:  # great halls close round one hearth, a timber palisade and one tusk gate
            holes = self.crossings(x, z, r - 12)
            walls = self.wall(x, z, r - 12, 26, 6, gates=[math.degrees(a) for a in holes[:1]])
            self.tower(label, tall, wide, x, z - 90)
            spots = self.along_roads(x, z, 50, 180, ["inn", "shop"]) + ring(x, z, 96, ["faith", "shop"]) + ring(x, z, 160, ["guard", "craft", "home"]) + ring(x, z, 216, ["home", "store"], True) + ring(x, z, 270, ["home", "store", "craft"])
        made, short = self.fill(name, mix, spots)
        return made, short, walls

    def outpost(self, region, x, z):
        self.group = f"Outpost {region}"
        self.taken.append((x, z, 20))
        self.add("landmark", x, z, (6, 46, 6), 0, self.y(x, z) - 2, f"Outpost, {region}", 2500)
        kinds = dict(shop=2, guard=1, store=1, home=3)
        return self.fill(self.group, kinds, self.ring(x, z, 58, ["shop", "guard"], step=30) + self.ring(x, z, 104, ["home", "store"], step=24))

    def entrances(self):
        """At every land spot: the mouth of a passage and the ground any dungeon's passage would take."""
        self.group = "Entrances"
        for name, s in self.sites["paths"].items():
            if name[0] == "L":
                continue
            turn = grounds.turns()[name]
            x, z, yaw = s["position"][0] * 16, -s["position"][1] * 16, s["yaw"] + turn
            self.mouths.append((x, z, yaw))
            lo, hi, contact, _ = grounds.passage(yaw)
            q = math.floor(yaw / (math.pi / 2) + 0.5) * math.pi / 2
            c, sn = math.cos(q), math.sin(q)

            def world(u, v, x=x, z=z, contact=contact, c=c, sn=sn):
                u, v = u - contact[0], v - contact[1]
                return x + u * c + v * sn, z - (u * sn - v * c)
            size = math.hypot(*contact)
            ahead = np.subtract(world(0, 0), (x, z)) / size
            side, face, y = np.array([-ahead[1], ahead[0]]), facing(*-ahead), self.y(x, z)
            for k in (-1, 1):
                self.add("mouth", *(np.array([x, z]) + side * 19 * k), (8, 34, 10), face, y - 4)
            self.add("mouth", x, z, (46, 8, 10), face, y + 28)
            corners = [world(u, v) for u, v in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
            for u, v in corners:
                self.add("mouth", u, v, (4, 14, 4), 0, self.y(u, v) - 2)


def make(height):
    """Everything the review place needs, and a line of report for each town."""
    plan, notes = Plan(height), []
    plan.entrances()
    for name in TOWNS:
        made, short, walls = plan.town(name)
        notes.append(f"{name}: {made} buildings" + (f", no room for {short}" if short else "") + (f", {walls[0]} roads cross its wall line, {walls[1]} gates" if walls else ", no wall") + ", beds for {} and work for {}".format(*plan.people[name]))
    for where in OUTPOSTS:
        made, short = plan.outpost(*where)
        notes.append(f"outpost {where[0]}: {made} buildings" + (f", no room for {short}" if short else ""))
    towns = [dict(name=n, at=list(plan.towns[n]), radius=t.get("clear", t["radius"])) for n, t in TOWNS.items()]
    towns += [dict(name=f"Outpost {r}", at=[x, z], radius=120) for r, x, z in OUTPOSTS]
    return dict(glow=GLOW, colors={k: f"{v:06X}" for k, v in COLORS.items()}, towns=towns, items=plan.items), notes


def picture(plan, path):
    from PIL import Image, ImageDraw
    sheet = Image.new("RGB", (2000, 2000), (60, 90, 60))
    for n, t in enumerate(plan["towns"][:9]):
        view = Image.new("RGB", (660, 660), (86, 118, 80))
        draw, k = ImageDraw.Draw(view), 330 / (t["radius"] + 40)
        for road, half in Plan(np.zeros((4, 4))).lines:
            draw.line([(330 + (p[0] - t["at"][0]) * k, 330 + (p[1] - t["at"][1]) * k) for p in road], fill=(170, 150, 110), width=max(int(half * 2 * k), 1))
        for q in plan["items"]:
            if q["g"] not in (t["name"], "Entrances"):
                continue
            a, (w, _, d) = math.radians(q["yaw"]), q["s"]
            ring = [(330 + (q["at"][0] + u * w / 2 * math.cos(a) + v * d / 2 * math.sin(a) - t["at"][0]) * k,
                     330 + (q["at"][2] - u * w / 2 * math.sin(a) + v * d / 2 * math.cos(a) - t["at"][1]) * k) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            draw.polygon(ring, fill=f"#{plan['colors'][q['k']]}", outline=(30, 30, 30))
        draw.text((10, 10), t["name"], fill="white", font_size=30)
        sheet.paste(view, ((n % 3) * 670, (n // 3) * 670))
    sheet.save(path)


if __name__ == "__main__":
    import build_world

    tiles = {p.stem: build_world.load(p) for p in sorted((build_world.WORLD / "land").glob("land_*.npz"))}
    result, report = make(build_world.bake_heights(tiles, grounds.load())[0])
    print(*report, sep="\n")
    print(len(result["items"]), "pieces")
    picture(result, ROOT / "build/world_plan.png")
