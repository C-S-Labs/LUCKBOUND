"""Plain full-size outlines of the towns, outposts and dungeon mouths proposed in docs/world/WORLD_FRAMEWORK.md.

They are for walking: judging size, layout, walls and sight lines before anything is modelled. What has a real model is still planned here but no
longer drawn (MODELLED). Every place in a town goes to continent/<town>.json, which its models read. tools/build_world.py packs the outlines with the rest of the review place, where "/plan off" shows today's towns instead. Delete this file once every town is rebuilt.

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
import castle_hill as hill  # noqa: E402
import grounds  # noqa: E402

COLORS = {
    "wall": 0x6B6F78, "gate": 0xE8703A, "landmark": 0x8E6BD8, "shop": 0xF2C14E, "counter": 0xFFF3C4, "home": 0xE9E4DA, "craft": 0xB07A4A,
    "guard": 0xC94F4F, "faith": 0x7FC4E8, "store": 0x9AA08C, "water": 0x3F8FC4, "deck": 0xB99A6B, "path": 0xD8C38F, "mouth": 0x4FE0C0,
    "inn": 0xE58FB0, "door": 0x3A2A22, "floor": 0xC9BFD8, "throne": 0xFFD84A, "guild": 0x8FA8F0, "roof": 0x5B4FC0, "pale": 0xAAA4C0, "white": 0xE6E1F2, "lift": 0x9FF7FF, "garden": 0x5FA65A,
    "field": 0x6FE3FF, "core": 0x3FB4FF, "ring": 0xFFC94A, "beam": 0x5FCBFF,
}
GLOW = {"field": 0.55, "core": 0.0, "beam": 0.45, "throne": 0.0, "lift": 0.2}  # these shine; the number is how see-through they are
# Studs wide, high and deep.
SIZES = {"home": (28, 24, 24), "shop": (28, 20, 22), "craft": (38, 24, 30), "guard": (28, 30, 26), "faith": (34, 46, 42), "store": (36, 20, 26), "noble": (44, 40, 36), "guild": (40, 46, 36), "inn": (40, 30, 32)}
USES = {
    "shop": ["Weapons", "Armour", "Potions", "Food", "Maps", "Trinkets", "General goods", "Clothes"],
    "craft": ["Smith", "Carpenter", "Mason", "Tanner", "Potter", "Weaver"],
    "guard": ["Guard house", "Barracks", "Armoury"], "faith": ["Shrine"], "store": ["Storehouse", "Stables", "Granary"],
    "inn": ["Inn", "Tavern", "Bath house", "School"], "guild": ["Council hall", "Explorers' guild", "Merchants' guild", "Mages' guild", "Hunters' guild", "Library", "Bank", "Healers' guild"],
}
# For the people who will live here: beds in a home, workers in each other kind. A town must house everyone who works in it.
BEDS = {"home": 4, "noble": 4, "inn": 2, "guard": 4}
WORKERS = {"shop": 1, "craft": 2, "guard": 4, "faith": 1, "store": 1, "inn": 2, "guild": 3}
# Parts of Wayhaven whose real models stand in props/city_*.py: planned as before, so nothing else moves, but not drawn. The parts are "lower wall",
# "upper wall", "plaza", "lower rows", "upper rows", "chasm", "inner", "wards", "crown", "hall" and "power".
MODELLED = {"lower wall", "upper wall", "plaza", "lower rows", "upper rows", "chasm", "inner", "wards", "crown", "hall", "power"}
TOWNS_MODELLED = {"Bellmeadow", "Reedwick", "Tideharbor", "Saffron Wells", "Cinder Quay", "Highwatch", "Rimeford"}  # the other towns whose real models stand in props/city_<town>_*.py, by name
CLEAR_FRONT = 26  # nothing stands this far in front of a counter

# What each town is. Radius and landmark height are the framework's table; mix is how many of each building to aim for.
TOWNS = {
    "Wayhaven": dict(radius=400, clear=470, landmark=("Citadel", 340, 260), layout="layers", mix={}),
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
        self.tables = {}  # for each town but Wayhaven: lots, walls, gates, waters and its landmark, for the real models
        self.part, self.rows, self.runs, self.towers, self.gates, self.wards = "", [], [], [], [], []  # Wayhaven, for the real models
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
        if self.part in MODELLED:
            return
        self.items.append(dict(g=self.group, k=kind, n=name, at=[round(x, 1), round(bottom + size[1] / 2, 1), round(z, 1)], s=[round(v, 1) for v in size],
                               yaw=round(yaw, 1), see=see))

    def note(self, what, x, z, yaw, wide, deep, **more):
        """Keeps a place for the town's real models. The yaw is theirs: +Z faces the street, or away from what a wall protects."""
        a = math.radians(yaw + 180)
        front, side = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        under = [self.y(*(np.array([x, z]) + side * (u * wide / 2) + front * (v * deep / 2))) for u in (-1, -0.5, 0, 0.5, 1) for v in (-1, 0, 1)]
        table = self.tables.setdefault(self.group, dict(lots=[], walls=[], gates=[], waters=[], landmark=[]))
        table[what].append(dict(more, at=[round(float(x), 2), round(float(z), 2)], yaw=round((yaw + 360) % 360 - 180, 2), wide=round(wide, 1), deep=round(deep, 1),
                                low=round(min(under), 1), high=round(max(under), 1), door=round(self.y(*(np.array([x, z]) + front * (deep / 2 + 3))), 1)))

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
        if kind != "landmark":
            self.note("lots", x, z, yaw, wide, deep, kind=kind, name=name, tall=tall)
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

    # ------------------------------------------------------------ Wayhaven, the layered city
    def spire(self, x, z, yaw, bottom, wide, height):
        """A tower whose top hangs clear of it on a band of light."""
        self.add("landmark", x, z, (wide, height * 0.62, wide), yaw, bottom)
        self.add("core", x, z, (wide * 0.4, height * 0.08, wide * 0.4), yaw + 45, bottom + height * 0.65)
        self.add("landmark", x, z, (wide * 0.86, height * 0.1, wide * 0.86), yaw, bottom + height * 0.76)
        self.add("landmark", x, z, (wide * 0.5, height * 0.08, wide * 0.5), yaw + 45, bottom + height * 0.86)
        self.add("landmark", x, z, (wide * 0.22, height * 0.1, wide * 0.22), yaw, bottom + height * 0.94)

    def run_wall(self, points, height, thick, kind="wall", level=None, foot=4, gaps=(), towers=0, tall=0, stone="wall", inside=(0, 0)):
        """A wall along these points with a line of light on it, open for 40 studs at each gap. On the land unless level is given;
        foot is how far it reaches below. Kind "field" is a low wall with a barrier of light standing on it."""
        def out(at, p, q):  # the yaw that turns a model's +Z away from inside
            n = np.array([q[1] - p[1], p[0] - q[0]])
            n = n if n @ (at - np.array(inside)) > 0 else -n
            return round(math.degrees(math.atan2(*n)), 2)
        count = 0
        for p, q in zip(points[:-1], points[1:]):
            run, count = float(np.hypot(*(q - p))), count + 1
            parts = max(1, round(run / 14))
            for k in range(parts):
                m = p + (q - p) * (k + 0.5) / parts
                if any(np.hypot(*(m - g)) < 25 for g in gaps):
                    continue
                around = [self.y(*(m + (q - p) / run * d)) for d in (-run / parts / 2, 0, run / parts / 2)] if level is None else [level]
                if min(around) < 8:
                    continue
                yaw, long, low = facing(q[1] - p[1], p[0] - q[0]), run / parts + 1, min(around) - foot
                solid = height * 0.35 if kind == "field" else height
                self.runs.append(dict(wall=self.part, at=[round(float(v), 2) for v in m], long=round(run / parts, 2), yaw=out(m, p, q), low=round(min(around), 1), high=round(max(around), 1)))
                self.add(stone, *m, (long, max(around) + solid - low, thick), yaw, low)
                self.add("field", *m, (long, height - solid, 2) if kind == "field" else (long, 2.4, thick + 1.4), yaw, max(around) + (solid if kind == "field" else height - 8))
                self.taken.append((*m, 9))
            if towers and count % towers == 0 and not any(np.hypot(*(p - g)) < 60 for g in gaps):
                low = (self.y(*p) if level is None else level) - foot
                self.towers.append(dict(wall=self.part, at=[round(float(v), 2) for v in p], yaw=out(p, p, q), y=round(low + foot, 1)))
                self.spire(*p, facing(q[1] - p[1], p[0] - q[0]), low, thick + 11, tall + foot)
                self.taken.append((*p, 16))

    def gatehouse(self, at, out, y, height, wide=40, name="Gate"):
        """Two towers and a floating keystone; out is the direction the gate looks."""
        out = np.array(out) / np.hypot(*out)
        yaw, along = facing(*out), np.array([-out[1], out[0]])
        self.gates.append(dict(wall=self.part, name=name, at=[round(float(v), 2) for v in at], yaw=round(math.degrees(math.atan2(*out)), 2), y=round(float(y), 1), wide=wide))
        for side in (-1, 1):
            p = at + along * side * (wide / 2 + 10)
            self.spire(*p, yaw, min(self.y(*p), y) - 4, 22, height * 1.7)
            self.taken.append((*p, 17))
        self.add("gate", *at, (wide + 6, 9, 16), yaw, y + height * 0.72, name, 700)

    def way(self, points, wide, level):
        """A paved way along these points, on ground level at this height."""
        for p, q in zip(points[:-1], points[1:]):
            run = float(np.hypot(*(q - p)))
            parts = max(1, round(run / 12))
            for k in range(parts):
                m = p + (q - p) * (k + 0.5) / parts
                self.add("path", *m, (wide, 3, run / parts + 4), facing(*(q - p)), level - 2.4)
                self.taken.append((*m, wide / 2 + 2))

    def climb(self, start, end, low, high, wide, kind="floor", solid=0.0, name=""):
        """A straight stair from start to end. solid is how far down its steps reach; 0 makes thin steps that float."""
        count, run = math.ceil((high - low) / 1.25), float(np.hypot(*(end - start)))
        yaw = facing(*(end - start))
        for k in range(count):
            m, top = start + (end - start) * (k + 0.5) / count, low + (high - low) * (k + 1) / count
            bottom = solid or top - 1.6
            self.add(kind, *m, (wide, top - bottom, run / count + 0.2), yaw, bottom, name if k == count // 2 else "", 700 if name else 0)

    def terrace(self, middle, radius, kinds, outward, keep, spread=17):
        """Houses joined into a curved row round middle, with an alley after every sixth. kinds is (kind, width) in turn."""
        a, k, last, first, count = 0.0, 0, 0, None, self.people.setdefault(self.group, [0, 0])
        while a < 2 * math.pi:
            kind, wide = kinds[k % len(kinds)]
            tall, deep = SIZES[kind][1] + (k * 7 % 5 - 2) * 3, 24
            turn = wide / (radius - deep / 2 * (not outward))
            if first is not None and a + turn > first + 2 * math.pi:
                break  # round again to the first house
            out = np.array([math.cos(a + turn / 2), math.sin(a + turn / 2)])
            here, front = middle + out * radius, out * (1 if outward else -1)
            along = np.array([-out[1], out[0]])
            marks = [here + along * u * wide / 2 + front * v * deep / 2 for u in (-1, 0, 1) for v in (-1, 0, 1, 2)]
            levels = [self.y(*m) for m in marks]
            fits = min(levels) > 8 and max(levels) - min(levels) < spread and min(self.off_road(*m) for m in marks) > 5 and all(keep(m) for m in marks) \
                and all(math.hypot(m[0] - p, m[1] - q) > r + 1 for m in marks for p, q, r in self.solid(here))
            if not fits:
                a, last = a + 3 / radius, 0
                continue
            first = a if first is None else first
            if self.part == "lower rows" and np.hypot(*(here - hill.HILL)) < hill.SCAR_R + deep / 2:
                k, last = k + 1, last + 1  # the Scar stays bare; the houses beside it keep their places
                a += turn + (16 / radius if last % 6 == 0 else 0)
                continue
            count[0] += BEDS.get(kind, 0)
            count[1] += WORKERS.get(kind, 0)
            n = self.uses[kind] = self.uses.get(kind, 0) + 1
            name = {"home": "Home", "noble": "Noble house"}.get(kind) or USES[kind][(n - 1) % len(USES[kind])]
            yaw, low = facing(*front), min(levels) - 1
            self.rows.append(dict(row=self.part, radius=radius, outward=outward, kind=kind, name=name, at=[round(float(v), 2) for v in here], yaw=round(math.degrees(math.atan2(*front)), 2),
                                  wide=wide, deep=deep, tall=tall, low=round(min(levels), 1), high=round(max(levels), 1), door=round(self.y(*(here + front * (deep / 2 + 3))), 1)))
            self.add("home" if kind == "noble" else kind, *here, (wide, tall + max(levels) - low, deep), yaw, low, name, 70)
            self.add("field", *here, (wide * 0.86, 2.4, deep * 0.86), yaw, max(levels) + tall)  # the roof hovers over a band of light
            self.add("roof", *here, (wide + 1, 3.4, deep + 4), yaw, max(levels) + tall + 2.4)
            at = here + front * (deep / 2 + (1.5 if kind == "shop" else 0.3))
            self.add("counter" if kind == "shop" else "door", *at, (wide * 0.7, 4, 3) if kind == "shop" else (8, 12, 1), yaw, self.y(*at))
            k, last = k + 1, last + 1
            a += turn + (16 / radius if last % 6 == 0 else 0)
        return k

    def turn_to(self, square):
        """A workshop that no shop stands behind would show the square its back wall, so it faces the square instead."""
        for r in self.rows:
            if r["radius"] != 130 or not r["outward"]:
                continue
            at = np.array(r["at"])
            front = (square - at) / np.hypot(*(square - at))
            behind = at + front * 28
            if all(np.hypot(*(behind - q["at"])) > (q["wide"] + r["wide"]) / 2 for q in self.rows if q["radius"] == 102):
                r.update(yaw=round(math.degrees(math.atan2(*front)), 2), outward=False, door=round(self.y(*(at + front * (r["deep"] / 2 + 3))), 1))

    def solid(self, at):
        return [t for t in self.taken if math.hypot(t[0] - at[0], t[1] - at[1]) < t[2] + 60]

    def hall(self, name, height):
        """The great hall on the crown of the castle, its throne and gallery, and the spire hanging over it."""
        (u, v), base, yaw = hill.CROWN, hill.CROWN_Y, facing(*-hill.UP)
        put, c, s = self.frame(u, v, yaw), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.room(put, 0, 8, base, (100, 80, 100), (24, 32), 8, name="Great hall", see=300)
        for side in (-1, 1):
            for k in range(3):
                put("wall", side * 21, -25 + k * 22, base, (6, 80, 6))
            self.stairs(put, side * 35, -28, base, 28, 12)
            put("floor", side * 35, 40, base + 26, (12, 2, 22))
        put("floor", 0, 42, base + 26, (60, 2, 16), "Gallery", 120)
        put("floor", 0, 30, base, (40, 3, 26))
        put("throne", 0, 38, base + 3, (12, 18, 7), "Throne", 160)
        put("landmark", 0, 8, base + 85, (72, 34, 72))
        put("core", 0, 8, base + 127, (24, 44, 24), turn=45)
        put("landmark", 0, 8, base + 179, (54, 56, 54), turn=15)
        put("core", 0, 8, base + 239, (12, 14, 12), turn=45)
        put("landmark", 0, 8, base + 257, (32, 40, 32), turn=30)
        put("landmark", 0, 8, base + 303, (13, height - 303, 13), f"{name}, {height} studs", 6000)
        sx, sz = u + 8 * s, v + 8 * c
        self.halo(sx, sz, 64, base + 147, 6, 36)
        self.halo(sx, sz, 46, base + 245, 5, 28)
        for right, back in ((-66, 22), (66, 22), (-56, -48), (56, -48)):
            self.spire(u + right * c + back * s, v - right * s + back * c, yaw, base, 22, 128)
        return np.array([sx, base + 150, sz])

    def castle(self, name, height):
        """Outer ward, inner ward and citadel, each on its own level of castle_hill.cut()."""
        at, H = hill.spot, hill.HILL

        def circle(middle, radius, step):
            return [at(middle, radius, a) for a in np.arange(0, 360.1, step)]
        self.part = "chasm"
        # The water in the chasm, and two stairs out of it that lead outside the city.
        for r, wide in ((248, 26), (272, 26)):
            for k in range(72):
                self.add("water", *at(H, r, k * 5), (2 * math.pi * r / 72 + 3, 1, wide), facing(*(at(H, r, k * 5) - H)), hill.WATER - 1)
        for k in range(24):
            p = hill.FORT + (at(np.zeros(2), 1, k * 15)) * 56
            if np.hypot(*(p - H)) > 280:
                self.add("water", *p, (17, 1, 34), facing(*(p - hill.FORT)), hill.WATER - 1)
        for side in (-1, 1):
            top = at(H, 296, side * 86)
            foot, y = at(H, 268, side * 72), self.y(*top) + 0.5
            self.climb(foot, at(H, 272, side * 84), hill.BED, y, 14, solid=hill.BED - 4)
            self.add("floor", *at(H, 281, side * 86), (18, 4, 34), facing(*(top - H)), y - 4, "Stair out of the chasm", 200)
        # Modelled for real, so not outlined: the grand stair, bridge fort, bridges and outer wall (props/city_wayhaven.py).
        # Two more rings of wall. Each also holds up the ground it stands on.
        self.part = "inner"
        way_in = 138
        inner = at(hill.INNER, hill.INNER_R, way_in)
        lift = hill.INNER_Y - hill.OUTER_Y
        self.run_wall(circle(hill.INNER, hill.INNER_R, 7.5), 40, 16, level=hill.INNER_Y, foot=lift + 6, gaps=[inner], towers=8, tall=112, stone="white", inside=hill.INNER)
        self.gatehouse(inner, inner - hill.INNER, hill.INNER_Y, 46, 28, "Inner gate")
        self.add("floor", *at(hill.INNER, hill.INNER_R + 5, way_in), (40, lift + 6, 44), facing(*(inner - hill.INNER)), hill.OUTER_Y - 6)
        self.part = "crown"
        rise = hill.CROWN_Y - hill.INNER_Y
        front = at(hill.CROWN, hill.CROWN_R, 0)
        self.run_wall([at(hill.CROWN, hill.CROWN_R, a) for a in range(0, 361, 15)], 3, 14, level=hill.CROWN_Y, foot=rise + 6, gaps=[front], stone="white", inside=hill.CROWN)
        self.part = "inner"
        # The ramp that climbs round under the inner wall to its gate, then the last stair to the hall.
        turns = np.linspace(88, 131, 29)
        for k, (a, b) in enumerate(zip(turns[:-1], turns[1:])):
            p, q = at(hill.INNER, 163, a), at(hill.INNER, 163, b)
            self.add("floor", *((p + q) / 2), (18, lift * (k + 1) / 28 + 4, float(np.hypot(*(q - p))) + 1), facing(*(q - p)), hill.OUTER_Y - 4)
        self.part = "crown"
        self.climb(at(hill.CROWN, 134, 0), at(hill.CROWN, 81, 0), hill.INNER_Y, hill.CROWN_Y, 44, solid=hill.INNER_Y - 4)
        for side in (-1, 1):
            self.spire(*(at(hill.CROWN, 98, 0) + hill.SIDE * side * 31), facing(*-hill.UP), hill.INNER_Y - 2, 12, 78)
        self.part = "wards"
        # What stands on each ward. Doors face the way in. The angles keep each building between two towers of the outer wall.
        for middle, angle, r, y, kind, label, size in (
                (H, 62, 194, hill.OUTER_Y, "guard", "Barracks", (52, 30, 24)), (H, 77.5, 194, hill.OUTER_Y, "guard", "Wardens' hall", (46, 34, 24)),
                (H, -32.5, 194, hill.OUTER_Y, "craft", "Royal armoury", (46, 26, 24)), (H, -55.5, 194, hill.OUTER_Y, "craft", "Royal smith", (46, 26, 24)),
                (H, -72, 194, hill.OUTER_Y, "store", "Mounts and skiffs", (56, 24, 24)), (H, -101, 194, hill.OUTER_Y, "store", "Storehouse", (46, 24, 24)), (H, -116, 194, hill.OUTER_Y, "store", "Granary", (46, 26, 24)),
                (hill.INNER, -52, 122, hill.INNER_Y, "faith", "Fate shrine", (40, 54, 26)), (hill.INNER, -82, 124, hill.INNER_Y, "home", "Royal rooms", (52, 36, 24)), (hill.INNER, -110, 124, hill.INNER_Y, "home", "Guest rooms", (46, 32, 24))):
            p = at(middle, r, angle)
            d = (middle - p) / np.hypot(*(middle - p))
            self.add(kind, *p, size, facing(*d), y - 1, label, 160)
            self.wards.append(dict(kind=kind, name=label, at=[round(float(v), 2) for v in p], yaw=round(math.degrees(math.atan2(*d)), 2), y=y, size=size))
            self.add("field", *p, (size[0] * 0.86, 2.4, size[2] * 0.86), facing(*d), y - 1 + size[1])
            self.add("roof", *p, (size[0] + 1, 3.6, size[2] + 4), facing(*d), y + 1.4 + size[1])
            self.add("door", *(p + d * (size[2] / 2 + 0.3)), (10, 14, 1), facing(*d), y)
        self.add("path", *at(H, 162, -8), (76, 1.4, 48), facing(*(at(H, 1, -8) - H)), hill.OUTER_Y - 0.6, "Training yard", 260)
        for k in range(5):
            self.add("store", *at(H, 162, -18 + k * 5), (3, 9, 3), 0, hill.OUTER_Y)
        for angle in (28, 46, 64, 82, 100):
            p = at(hill.INNER, 129, angle)
            self.add("garden", *p, (26, 7, 9), facing(*(p - hill.INNER)), hill.INNER_Y, "Royal gardens" if angle == 64 else "", 260)
        self.way([at(H, 200, 30), at(H, 172, 44), at(H, 163, 60), at(hill.INNER, 163, 80), at(hill.INNER, 163, 88)], 22, hill.OUTER_Y)
        self.way([at(hill.INNER, 130, way_in)] + [at(hill.INNER, 114, a) for a in range(136, 10, -12)] + [at(hill.CROWN, 142, 0)], 20, hill.INNER_Y)
        self.part = "hall"
        core = self.hall(name, height)
        self.part = "power"
        for k in range(8):  # power runs from the spire's core to the outer wall, high over the wards
            top = at(H, 214, k * 45)
            end = np.array([top[0], hill.OUTER_Y + 69, top[1]])
            for q in range(10):
                p0, p1 = (core + (end - core) * w for w in (q / 10, (q + 1) / 10))
                mid, run = (p0 + p1) / 2, math.hypot(p1[0] - p0[0], p1[2] - p0[2])
                self.add("beam", mid[0], mid[2], (2, 2, run * 0.7), facing(p1[0] - p0[0], p1[2] - p0[2]), mid[1])
        self.part = ""
        self.solid_disc(H, 226)
        self.solid_disc(hill.FORT, 40)

    def solid_disc(self, middle, radius):
        for far in range(0, radius, 25):
            for a in np.arange(0, 2 * math.pi, 25 / max(far, 4)):
                self.taken.append((middle[0] + math.cos(a) * far, middle[1] + math.sin(a) * far, 20))

    def layered(self, label, tall):
        """Wayhaven: lower city, upper city, parade ground, bridge fort, outer ward, inner ward, citadel."""
        P, H, at, self.uses = hill.PLAZA, hill.HILL, hill.spot, {}
        middle = P - hill.UP * 60

        def rim(a):  # an uneven outline, a little wider on some sides
            return 345 + 34 * math.sin(math.radians(2 * a + 40)) + 22 * math.sin(math.radians(3 * a))

        def lower(a):
            return middle + (hill.UP * math.cos(math.radians(a)) + hill.SIDE * math.sin(math.radians(a))) * rim(a)

        def inside(m):
            d = m - middle
            return np.hypot(*d) < rim(math.degrees(math.atan2(d @ hill.SIDE, d @ hill.UP))) - 22 and np.hypot(*(m - H)) > 470
        main = hill.GATE
        edge = [lower(a) for a in np.arange(0, 361, 3) if np.hypot(*(lower(a) - H)) > 440]
        # The lower wall is open towards the hill, so its points run from one end of the upper wall round to the other.
        cut = int(np.argmax([np.hypot(*(b - a)) for a, b in zip(edge, edge[1:] + edge[:1])])) + 1
        edge = edge[cut:] + edge[:cut]
        doors = []
        for p, _ in self.lines:
            for a, b in zip(p[:-1], p[1:]):
                for c, d in zip(edge[:-1], edge[1:]):
                    m = np.array([b - a, c - d]).T
                    if abs(np.linalg.det(m)) > 1e-6:
                        s, t = np.linalg.solve(m, c - a)
                        if 0 <= s < 1 and 0 <= t < 1 and all(np.hypot(*(a + (b - a) * s - g[0])) > 60 for g in doors):
                            out = b - a if (a + (b - a) * 2 - middle) @ (b - a) > 0 else a - b
                            doors.append((a + (b - a) * s, out))
        self.part = "lower wall"
        self.run_wall(edge, 34, 10, "field", gaps=[g for g, _ in doors], towers=13, tall=74, inside=middle)
        for g, out in doors:
            self.gatehouse(g, out, self.y(*g), 40, 44)
        self.part = "upper wall"
        upper = [at(H, r, -62) for r in (290, 330, 370, 410)] + [at(H, 446, a) for a in np.arange(-62, 62.1, 4)] + [at(H, r, 62) for r in (410, 370, 330, 290)]
        self.run_wall(upper, 46, 12, gaps=[main], towers=5, tall=92, inside=at(H, 300, 0))
        self.gatehouse(main, main - H, self.y(*main), 54, 44, "Upper gate")
        self.castle(label, tall)
        # The King's road and the parade ground are paved in the land itself; the outline only keeps them clear.
        for p, q in zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:]):
            for t in np.arange(0, 1, 0.1):
                self.taken.append((*(p + (q - p) * t), hill.ROAD_HALF + 2))
        for right in (-48, 0, 48):
            self.taken.append((*(hill.PARADE + hill.SIDE * right), 46))
        self.part = "plaza"
        self.add("core", *(hill.PARADE - hill.UP * 34), (5, 16, 5), 0, self.y(*(hill.PARADE - hill.UP * 34)), "Parade ground", 400)
        # The plaza: a fountain under a floating crystal.
        self.taken.append((*P, 74))
        self.add("water", *P, (26, 4, 26), 45, self.y(*P))
        self.add("core", *P, (7, 22, 7), 0, self.y(*P) + 14)
        self.halo(*P, 16, self.y(*P) + 22, 2, 16)

        def low(m):
            return inside(m)

        def high(m):
            d = m - H
            r, a = np.hypot(*d), math.degrees(math.atan2(d @ hill.SIDE, -d @ hill.UP))
            return 296 < r < 436 and abs(a) < 59 - 400 / r and not (r < 396 and -20 < a < 48)
        made, self.part = 0, "lower rows"
        homes, trade = [("home", 28), ("home", 25), ("home", 32), ("home", 27)], [("craft", 34), ("store", 32), ("home", 28), ("home", 26), ("craft", 36), ("home", 30)]
        market = [("shop", 28), ("shop", 26), ("inn", 38), ("shop", 28), ("shop", 27), ("shop", 28)]
        for radius, kinds, outward in ((102, market, False), (130, trade, True), (184, [("home", 28), ("craft", 34), ("home", 26), ("store", 32)], False),
                                       (212, homes, True), (266, [*homes, ("guard", 28), ("home", 26)], False), (294, [*homes, ("store", 32), ("faith", 34)], True)):
            made += self.terrace(middle, radius, kinds, outward, low)
        self.turn_to(middle)
        self.part = "upper rows"
        for radius, kinds, outward in ((420, [("noble", 42), ("guild", 40), ("noble", 40), ("noble", 44), ("guild", 40), ("faith", 34)], False),
                                       (362, [("noble", 38), ("guild", 40), ("noble", 34)], True), (334, [("noble", 34), ("noble", 38), ("faith", 32)], False)):
            made += self.terrace(H, radius, kinds, outward, high, 26)
        self.part = "lifts"  # always here: the review place's prompts hang on these, inside the pads of the real models
        for name, p, y in (("Light lift: castle", at(H, 384, 28), None), ("Light lift: city", at(hill.INNER, 122, 17), hill.INNER_Y)):
            self.add("lift", *p, (10, 0.6, 10), 45, self.y(*p) if y is None else y, name, 300)
        self.part = ""
        # What the real models in props/city_*.py read. A model's +Z faces the street, or away from what a wall protects.
        table = dict(rows=self.rows, walls=self.runs, towers=self.towers, gates=self.gates, wards=self.wards)
        lines = ",\n".join(f' "{k}": [\n' + ",\n".join("  " + json.dumps(row) for row in v) + "\n ]" for k, v in table.items())
        (CONTINENT / "wayhaven.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8", newline="\n")
        return made, {}, (len(doors), len(doors))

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
                    self.note("landmark", u, v, at, wide, wide, name=name, tall=height, floor=round(floor, 1))
                    return u, v
        raise SystemExit(f"no room for {name}")

    def halo(self, x, z, radius, up, thick=5, count=28, gap=()):
        """A gold ring hanging level in the air."""
        for k in range(count):
            if k in gap:
                continue
            a = 2 * math.pi * k / count
            self.add("ring", x + math.cos(a) * radius, z + math.sin(a) * radius, (2 * math.pi * radius / count + 1, thick, thick), facing(math.cos(a), math.sin(a)), up)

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

    def wall(self, x, z, radius, height, thick, arc=(0.0, 360.0), gates=(), kind="wall"):
        """A wall round part of a circle, standing on the land. Roads pass through: at a gate house where gates says so."""
        half = math.radians(arc[1]) / 2
        step = 2 * half / round(2 * half * radius / 26)
        middle, count, holes = math.radians(arc[0]), round(half / step), self.crossings(x, z, radius)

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
            self.add(kind, u, v, (28, height + max(spots) - min(spots) + 4, thick), facing(math.cos(a), math.sin(a)), min(spots) - 4)
            self.taken.append((u, v, 14))
            self.note("walls", u, v, facing(math.cos(a), math.sin(a)), 28, thick, tall=height)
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
            self.note("gates", u, v, facing(math.cos(a), math.sin(a)), 54, 26, tall=height, name="Gate")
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
        if layout == "layers":  # the kingdom: see layered()
            return self.layered(label, tall)
        if layout == "green":  # loose cottages round a green, with no wall at all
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
                    self.note("waters", u, v, facing(math.cos(a), math.sin(a)), 30, 56)
            for a in holes[:1]:
                u, v = x + math.cos(a) * (r - 30), z + math.sin(a) * (r - 30)
                self.add("gate", u, v, (44, 6, 14), facing(math.cos(a), math.sin(a)), self.y(u, v) + 30, "Drawbridge", 700)
                self.note("gates", u, v, facing(math.cos(a), math.sin(a)), 44, 14, tall=30, name="Drawbridge")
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
    towns.append(dict(name="Wayhaven", at=list(hill.HILL), radius=470))  # its castle and upper city
    for name, table in plan.tables.items():
        if name in TOWNS:
            table = dict(centre=[[round(v, 1) for v in plan.towns[name]]], **table)
            lines = ",\n".join(f' "{k}": [\n' + ",\n".join("  " + json.dumps(row) for row in v) + "\n ]" for k, v in table.items())
            (CONTINENT / f"{name.lower().replace(' ', '_')}.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8", newline="\n")
    plan.items = [q for q in plan.items if q["g"] not in TOWNS_MODELLED]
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
