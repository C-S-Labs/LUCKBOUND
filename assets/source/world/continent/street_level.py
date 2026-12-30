"""Where the towns are paved, and the one level each of their streets lies on.

A street is flat from side to side and grades gently along its length, whatever the hill under it does. build_land.py cuts the land to that level and
props/city_wayhaven_streets.py lays the paving on it, so no earth stands in a street and no slab dips before a door. Both read the rows in
wayhaven.json, the ways in castle_hill.py and the roads in places.json. Every other town has its Ways, made from its own <town>.json: there the land
itself is the paving, so build_land.py also colours it.
"""
import heapq, json, math, pathlib
import numpy as np
import castle_hill as hill

HERE = pathlib.Path(__file__).resolve().parent
UPPER_STREET = 391  # its middle line, round the hill
PLAN = json.loads((HERE / "wayhaven.json").read_text(encoding="utf-8"))
LOTS = [(np.array(r["at"]), math.radians(r["yaw"]), r["wide"] / 2, r["row"] == "lower rows") for r in PLAN["rows"]]
GATES = [np.array(g["at"]) for g in PLAN["gates"] if g["wall"] == "lower wall"]
ROADS = [(np.array((p[0] * 16, -p[1] * 16)), r["width"] / 2) for r in json.loads((HERE / "places.json").read_text(encoding="utf-8"))["roads"].values() for p in r["points"]]
ROADS = [(p, w) for p, w in ROADS if min(np.hypot(*(p - g)) for g in GATES) < 78 and np.hypot(*(p - hill.PLAZA)) > min(np.hypot(*(g - hill.PLAZA)) for g in GATES)]


def lanes():
    """Straight ways from the lower gates to the square. The two gates at the castle's sides open on the ring road instead."""
    return [(np.array(g["at"]), hill.PLAZA) for g in PLAN["gates"] if g["name"] == "Gate"]


def reach_of(mask, far=16):
    """Studs from every point of a grid of 1-stud steps to the nearest one that is set, up to far."""
    d = np.where(mask, 0.0, 1e6).astype("f4")
    for axis in (0, 1):
        out = d.copy()
        for k in range(1, far + 1):
            a, b = [slice(None)] * 2, [slice(None)] * 2
            a[axis], b[axis] = slice(k, None), slice(None, -k)
            out[tuple(a)] = np.minimum(out[tuple(a)], d[tuple(b)] + k * k)
            out[tuple(b)] = np.minimum(out[tuple(b)], d[tuple(a)] + k * k)
        d = out
    return np.minimum(np.sqrt(d), far)


def in_house(p, at, yaw):
    q = p - at
    return q[..., 0] * math.cos(yaw) - q[..., 1] * math.sin(yaw), q[..., 0] * math.sin(yaw) + q[..., 1] * math.cos(yaw)


GRID = (-1000, 360, 1460, 1420)  # west, north, and the size of the map below


def street_map():
    """How far inside the paving every square stud is, and which studs lie in the slot between two rows that stand back to back.

    A street is one even band that follows the curve of its row, not a patch before each door. It runs on until it meets the lane, the avenue or
    the next street. Alleys, and bare earth less than 20 studs wide between streets and houses, are paved too; what is left is broad enough for a lawn."""
    x0, z0, nx, nz = GRID
    x, z = np.meshgrid(np.arange(nx) + x0, np.arange(nz) + z0, indexing="ij")
    p = np.stack([x, z], -1).astype(float)
    c = p[::3, ::3].reshape(-1, 2)

    def spread(v):
        """From every third stud to every one."""
        v = v.reshape(p[::3, ::3].shape[:2])
        v = np.stack([np.interp(np.arange(nx), np.arange(v.shape[0]) * 3, v[:, k]) for k in range(v.shape[1])], 1)
        return np.stack([np.interp(np.arange(nz), np.arange(v.shape[1]) * 3, v[k]) for k in range(nx)])
    way, town, scar, above = (spread(f(*c.T)) for f in (hill.off_way, hill.in_town, hill.scar, hill.above))
    far, up = np.hypot(x - hill.PLAZA[0], z - hill.PLAZA[1]), np.hypot(x - hill.HILL[0], z - hill.HILL[1])
    base = (far < 91.5) | (way < 1)
    for a, b in lanes():
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        base |= np.hypot(*np.moveaxis(p - a - t[..., None] * (b - a), -1, 0)) < 9.5
    houses, behind = np.zeros(x.shape, bool), np.zeros(x.shape, "i1")
    front = np.zeros(x.shape, bool)
    for at, yaw, half, lower in LOTS:
        i, j = int(at[0]) - x0, int(at[1]) - z0
        s = np.s_[max(i - 50, 0):i + 50, max(j - 50, 0):j + 50]
        a, b = in_house(p[s], at, yaw)
        houses[s] |= (np.abs(a) < half - 0.4) & (b > -12) & (b < 9.8)
        behind[s] += (np.abs(a) < half + 0.6) & (b <= -12) & (b > -17)
        front[s] |= (np.abs(a) < half + 1.2) & (b >= 9) & (b < 21)
    slot = behind > 1
    open_ = (scar < -1) & (np.abs(above) > 3) & (up > hill.BANK + 4) & (np.hypot(x - hill.FORT[0], z - hill.FORT[1]) > hill.FORT_GAP + 3) & (town > 5)
    streets = np.zeros(x.shape, bool)
    groups = {}
    for r in PLAN["rows"]:
        at, a = np.array(r["at"]), math.radians(r["yaw"])
        middle = min((hill.PLAZA, hill.HILL), key=lambda m: abs(np.hypot(*(at - m)) - r["radius"]))
        side = 1 if np.array((math.sin(a), math.cos(a))) @ (at - middle) > 0 else -1
        groups.setdefault((middle is hill.HILL, r["radius"], side), []).append((math.atan2(*(at - middle)), r["wide"] / 2))
    for (castle, radius, side), row in groups.items():
        middle, dist = (hill.HILL, up) if castle else (hill.PLAZA, far)
        great = castle and 350 < radius < 450  # the street of the great houses is paved from side to side
        inner, outer = (UPPER_STREET - 17, UPPER_STREET + 17) if great else sorted((radius + side * 9, radius + side * (28.5 if not castle or radius > 337 else 21)))
        line, angle = (inner + outer) / 2, np.arctan2(x - middle[0], z - middle[1])
        row.sort()
        runs = [[row[0][0] - row[0][1] / radius, row[0][0] + row[0][1] / radius]]
        for a, half in row[1:]:
            if (a - half / radius - runs[-1][1]) * radius < 34:
                runs[-1][1] = a + half / radius
            else:
                runs.append([a - half / radius, a + half / radius])
        if len(runs) > 1 and (runs[0][0] + 2 * math.pi - runs[-1][1]) * radius < 34:
            runs[-1][1] = runs.pop(0)[1] + 2 * math.pi
        for a0, a1 in runs:
            ends = []
            for a, w in ((a0, -1), (a1, 1)):
                end = a + w * 7 / radius
                for step in range(2, 64, 2):  # on to the next way, if there is one near
                    t = a + w * step / line
                    i, j = int(middle[0] + math.sin(t) * line - x0), int(middle[1] + math.cos(t) * line - z0)
                    if not open_[i, j] or houses[i, j]:
                        break
                    if base[i, j]:
                        end = t + w * 3 / line
                        break
                ends.append(end)
            turn_ = (angle - ends[0]) % (2 * math.pi)
            streets |= (dist > inner) & (dist < outer) & (turn_ < ends[1] - ends[0])
    lower = above < 0
    solid = ((base | streets | front) & open_) | (way < 1) & (town > 5) & (up > hill.BANK + 4) & (np.hypot(x - hill.FORT[0], z - hill.FORT[1]) > hill.FORT_GAP + 3)
    full = solid | houses
    closed = np.where(lower, reach_of(~(reach_of(full) <= 10)) > 10, reach_of(~(reach_of(full) <= 8)) > 8)
    made = (closed & open_ | solid) & ~houses & ~slot
    left = ~made & ~houses & ~slot & (town > 5)
    for i, j in np.argwhere(left[::4, ::4]) * 4:  # a scrap of earth that streets close in on all sides
        if left[i, j]:
            scrap, todo = [(i, j)], [(i, j)]
            left[i, j] = False
            while todo:
                a, b = todo.pop()
                for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= q[0] < nx and 0 <= q[1] < nz and left[q]:
                        left[q] = False
                        scrap.append(q)
                        todo.append(q)
            if len(scrap) < (1900 if np.hypot(i + x0 - hill.PLAZA[0], j + z0 - hill.PLAZA[1]) < 175 else 650):  # the market is one floor
                made[tuple(np.array(scrap).T)] = True
    made = reach_of(~made) > 1.8  # slivers go
    made = reach_of(made) <= 1.8
    for q, half in ROADS:  # the approach to each gate, narrowing as it leaves the city
        near = min(np.hypot(*(q - g)) for g in GATES)
        i, j = int(q[0]) - x0, int(q[1]) - z0
        s = np.s_[max(i - 40, 0):max(i + 40, 0), max(j - 40, 0):max(j + 40, 0)]
        made[s] |= np.hypot(*np.moveaxis(p[s] - q, -1, 0)) < half + 3.5 - near * 0.05
    made &= ~houses & ~slot
    deep = np.where(made, reach_of(~made) - 0.5, 0.5 - reach_of(made))
    for _ in range(2):  # an even edge, not one in steps
        for axis in (0, 1):
            deep = (np.roll(deep, 1, axis) + 2 * deep + np.roll(deep, -1, axis)) / 4
    return deep, slot


_map = []


def paved(p):
    """How far inside the paving each point is, in studs (0 or less: not paved). Known up to 15 studs each way."""
    if not _map:
        _map.append(street_map())
    deep = _map[0][0]
    a, b = p[:, 0] - GRID[0], p[:, 1] - GRID[1]
    inside = (a >= 0) & (b >= 0) & (a < GRID[2] - 1) & (b < GRID[3] - 1)
    a, b = np.where(inside, a, 0), np.where(inside, b, 0)
    i, j = a.astype(int), b.astype(int)
    a, b = a - i, b - j
    v = (deep[i, j] * (1 - a) + deep[i + 1, j] * a) * (1 - b) + (deep[i, j + 1] * (1 - a) + deep[i + 1, j + 1] * a) * b
    return np.where(inside, v, -15.0)


APRON = (16, 48)  # the levels of a town end this far outside its wall or its outermost buildings
UNDER_FLOOR = 3  # a bank between a street and a house rises this far inside its walls, where its floor hides it
STEP = 2  # studs between the points the level is worked out on
UNDER = 0.35  # a street lies at least this far below the floors along it
ACROSS, ALONG = 30.0, 1.0  # how hard a street is held flat from side to side, and how hard its bumps are ironed out along it
BLEND = 13  # studs over which the open ground beside a street runs up or down to it


def across():
    """For every point of the level's grid the direction (as an angle) in which its street is to be flat, and how sure that is, from 0 to 1."""
    x, z = np.meshgrid(np.arange(0, GRID[2], STEP) + GRID[0], np.arange(0, GRID[3], STEP) + GRID[1], indexing="ij")
    town, castle = (np.arctan2(z - m[1], x - m[0]) for m in (hill.PLAZA, hill.HILL))
    round_town = (np.hypot(x - hill.PLAZA[0], z - hill.PLAZA[1]) < 400) & (hill.above(x, z) < 0)
    angle, sure = np.where(round_town, town, castle), np.full(x.shape, 1.0)
    ways = [(*q, w) for q, w in zip(zip(hill.KINGS_ROAD[:-1], hill.KINGS_ROAD[1:]), hill.KINGS_HALF)] + [(p, q, hill.RING_HALF) for p, q in hill.SPURS] + [(a, b, 9.5) for a, b in lanes()]
    for a, b, half in ways:  # a straight way crosses the rings: flat the other way
        d = b - a
        t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d), 0, 1)
        on = np.hypot(x - a[0] - t * d[0], z - a[1] - t * d[1]) < half + 1
        angle = np.where(on, math.atan2(d[0], -d[1]), angle)
    return x, z, angle, np.where(gate_square(x, z), 0.0, sure)


def gate_square(x, z):
    """The open ground behind the upper gate, up to the foot of the fort's stair, one level place. The way in through the gate climbs to it."""
    along, up = ((x - hill.PARADE[0]) * d[0] + (z - hill.PARADE[1]) * d[1] for d in (hill.SIDE, hill.UP))
    out = np.maximum(np.abs(along) - hill.PARADE_HALF[0], np.abs(up) - hill.PARADE_HALF[1])
    for p, q in zip(hill.KINGS_ROAD[4:-1], hill.KINGS_ROAD[5:]):
        d = q - p
        t = np.clip(((x - p[0]) * d[0] + (z - p[1]) * d[1]) / (d @ d), 0, 1)
        out = np.minimum(out, np.hypot(x - p[0] - t * d[0], z - p[1] - t * d[1]) - hill.ROAD_HALF - 2)
    return (out < 0) & (hill.above(x, z) > 0) & (np.hypot(x - hill.GATE[0], z - hill.GATE[1]) > 38)


def even(on, angle, sure, want, hold, most, part=0):
    """The level of every point that is on: as near to want as hold asks, never above most, and flat in the direction of angle. Also the same level a
    little way out, and where it is known. Points of different parts do not pull at each other."""
    x = angle
    who = np.full(x.shape, -1)
    who[on] = np.arange(on.sum())
    ties = []
    for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
        way = np.where(sure > 0, np.cos(angle - math.atan2(b, a)) ** 4, 0.4)  # an open place is held flat every way alike
        other = np.roll(who, (-a, -b), (0, 1))
        both = on & (other >= 0) & (np.roll(part, (-a, -b), (0, 1)) == part if np.ndim(part) else True)
        ties.append((who[both], other[both], ((ACROSS * way + ALONG) / (STEP * STEP * (a * a + b * b)))[both]))
    i, j, k = (np.concatenate(c) for c in zip(*ties))
    n = int(on.sum())

    def pull(t, w):
        flow = k * (t[i] - t[j])
        return w * t + np.bincount(i, flow, n) - np.bincount(j, flow, n)
    want_, hold_, most_ = want[on], hold[on], most[on]
    t, stuck = want_.copy(), np.zeros(n, bool)
    for _ in range(5):  # a street never stands above a floor: where it would, it is pinned there and worked out again
        w = np.where(stuck, 50.0, hold_)
        rest = w * np.where(stuck, np.where(np.isfinite(most_), most_, 0), want_) - pull(t, w)
        step, size = rest.copy(), float(rest @ rest)
        for _ in range(220):
            moved = pull(step, w)
            much = size / max(float(step @ moved), 1e-12)
            t, rest = t + much * step, rest - much * moved
            new = float(rest @ rest)
            step, size = rest + step * new / max(size, 1e-12), new
            if size < 1e-3:
                break
        over = (t > most_ + 0.02) & ~stuck
        if not over.any():
            break
        stuck |= over
    found = np.zeros(x.shape)
    found[on] = t
    t = found
    t = np.minimum(t, most)
    known, t = on.copy(), np.where(on, t, 0)
    for _ in range(BLEND // STEP + 2):  # the same level a little way out, for the ground beside the street
        total, count = np.zeros(x.shape), np.zeros(x.shape)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            total, count = total + np.roll(t * known, (a, b), (0, 1)), count + np.roll(known, (a, b), (0, 1))
        new = ~known & (count > 0)
        t[new] = total[new] / count[new]
        known |= new
    return t, known


class Level:
    """The level of every street: at(x, z) gives it, and how much of the ground there it decides (1 on the paving, less beside it)."""

    def __init__(self, land):
        """land(x, z) is the ground before the streets are cut into it."""
        x, z, angle, sure = across()
        flat = np.c_[x.ravel(), z.ravel()].astype(float)
        self.deep = paved(flat).reshape(x.shape)
        on = self.deep > -2.5
        raw = np.zeros(x.shape)
        raw[on] = land(x[on].astype(float), z[on].astype(float))
        hold = np.where(gate_square(x, z), 0.004, np.where(hill.off_way(x, z) < 1, 0.1, 0.02)) * on
        want, most = raw.copy(), np.full(x.shape, np.inf)
        gate = (hill.above(x, z) > 0) & (np.hypot(x - hill.GATE[0], z - hill.GATE[1]) < 14) & on  # the threshold keeps its height, or the gate loses headroom
        want[gate], hold[gate] = float(np.median(raw[gate])), 1.0
        for r in PLAN["rows"]:  # just below the floor before every front, so its steps are few and all alike
            i, j = int((r["at"][0] - GRID[0]) / STEP), int((r["at"][1] - GRID[1]) / STEP)
            s = np.s_[max(i - 20, 0):i + 20, max(j - 20, 0):j + 20]
            u, v = in_house(np.stack([x[s], z[s]], -1).astype(float), np.array(r["at"]), math.radians(r["yaw"]))
            front = (np.abs(u) < r["wide"] / 2 + 1) & (v > 7) & (v < 17)
            most[s] = np.where(front, np.minimum(most[s], r["base"] - UNDER), most[s])
            want[s], hold[s] = np.where(front, (want[s] + r["base"] - UNDER) / 2, want[s]), np.where(front & on[s], 0.06, hold[s])
        t, known = even(on, angle, sure, want, hold, most, hill.above(x, z) > 0)
        self.level = t
        beside = np.clip(1 + (self.deep + 1.5) / BLEND, 0, 1)
        beside = beside * beside * (3 - 2 * beside)
        cliff = np.clip((np.abs(hill.above(x, z)) - 3) / 3, 0, 1) * np.clip(-hill.scar(x, z) / 3, 0, 1) * np.clip((np.hypot(x - hill.HILL[0], z - hill.HILL[1]) - hill.BANK - 2) / 3, 0, 1)
        past = np.clip((-hill.in_town(x, z) - APRON[0]) / (APRON[1] - APRON[0]), 0, 1)  # outside the wall the roads keep the land they had
        self.much = beside * np.where(self.deep > 0, 1, cliff) * known * (1 - past * past * (3 - 2 * past))

    def one(self, x, z):
        """The same for a single point, without the cost of arrays."""
        u, v = (x - GRID[0]) / STEP, (z - GRID[1]) / STEP
        if not (0 <= u < self.level.shape[0] - 1 and 0 <= v < self.level.shape[1] - 1):
            return 0.0, 0.0
        i, j = int(u), int(v)
        a, b = u - i, v - j
        w = ((1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b)
        return tuple(float(g[i, j] * w[0] + g[i + 1, j] * w[1] + g[i, j + 1] * w[2] + g[i + 1, j + 1] * w[3]) for g in (self.level, self.much))

    def at(self, x, z):
        u, v = (np.asarray(x, float) - GRID[0]) / STEP, (np.asarray(z, float) - GRID[1]) / STEP
        inside = (u >= 0) & (v >= 0) & (u < self.level.shape[0] - 1) & (v < self.level.shape[1] - 1)
        u, v = np.where(inside, u, 0), np.where(inside, v, 0)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        level, much = ((g[i, j] * (1 - a) + g[i + 1, j] * a) * (1 - b) + (g[i, j + 1] * (1 - a) + g[i + 1, j + 1] * a) * b for g in (self.level, self.much))
        return level, np.where(inside, much, 0)


# ---------------------------------------------------------------- the other towns
FRONT = 12  # studs of paving kept before every house
PATH = 5.5  # half the width of a way that leads to houses off the road: two people pass each other easily
MIDDLE = 34  # the open place where people arrive


def fill(made, houses, most):
    """The paving with every scrap of earth smaller than most, closed in on all sides, paved too."""
    left, made = ~made & ~houses, made.copy()
    nx, nz = made.shape
    for i, j in np.argwhere(left[::4, ::4]) * 4:
        if left[i, j]:
            scrap = [(i, j)]
            left[i, j] = False
            for a, b in scrap:
                for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= q[0] < nx and 0 <= q[1] < nz and left[q]:
                        left[q] = False
                        scrap.append(q)
            if len(scrap) < most:
                made[tuple(np.array(scrap).T)] = True
    return made


class Ways:
    """Everything people walk on in one town, and its level: roads, a forecourt before each house, what lies between those, and a path to every row that
    no road reaches. inside(x, z) is how far inside the paving a point is; at(x, z) is as in Level; plots are the levels the houses stand on."""

    def __init__(self, plan, roads, old, land, stilts=False):
        """roads: rows of ax, az, ay, bx, bz, by, half, as in the survey; the first old of them lead out of the town. land(x, z): the ground before any
        of this. stilts: the houses stand clear of the ground and boardwalks lead to them, so they get no level of their own and no paths."""
        lots, centre = plan["lots"] + plan["landmark"], np.array(plan["centre"][0], float)
        far = max(np.hypot(*(np.array(r["at"]) - centre)) for r in lots) + 70
        self.corner, n = np.floor(centre - far), int(2 * far) // STEP * STEP
        gx, gz = np.meshgrid(np.arange(n) + self.corner[0], np.arange(n) + self.corner[1], indexing="ij")
        p = np.stack([gx, gz], -1)
        angle, sure, sort = np.zeros(gx.shape), np.zeros(gx.shape), np.zeros(gx.shape, "i1")  # sort: 1 forecourt, 2 path, 3 road, 4 street

        def near(at, reach):
            i, j = (np.asarray(at) - self.corner).astype(int)
            return np.s_[max(i - reach, 0):max(i + reach, 0), max(j - reach, 0):max(j + reach, 0)]

        def strip(a, b, half, what):
            """Marks a straight way from a to b."""
            a, b = np.array(a, float), np.array(b, float)
            s, d = near((a + b) / 2, int(np.hypot(*(b - a)) / 2 + half + 3)), b - a
            if not (d @ d) or not p[s].size:
                return
            t = np.clip((p[s] - a) @ d / (d @ d), 0, 1)
            on = np.hypot(*np.moveaxis(p[s] - a - t[..., None] * d, -1, 0)) < half
            angle[s], sure[s], sort[s] = np.where(on, math.atan2(d[0], -d[1]), angle[s]), np.where(on, 1, sure[s]), np.where(on, what, sort[s])
        houses, rooms = np.zeros(gx.shape, bool), np.zeros(gx.shape, bool)
        for r in lots:
            s = near(r["at"], 80)
            u, v = in_house(p[s], np.array(r["at"]), math.radians(r["yaw"]))
            houses[s] |= (np.abs(u) < r["wide"] / 2) & (np.abs(v) < r["deep"] / 2)
            rooms[s] |= (np.abs(u) < r["wide"] / 2 - UNDER_FLOOR) & (v > UNDER_FLOOR - r["deep"] / 2) & (v < r["deep"] / 2 - 3)
            on = (np.abs(u) < r["wide"] / 2 + 1) & (v >= r["deep"] / 2 - 1) & (v < r["deep"] / 2 + FRONT)
            sort[s] = np.where(on, 1, sort[s])
            on = (np.abs(u) < r["wide"] / 2 + 6) & (v >= r["deep"] / 2 - 1) & (v < r["deep"] / 2 + FRONT + 12)
            angle[s], sure[s] = np.where(on, math.pi / 2 - math.radians(r["yaw"]), angle[s]), np.where(on, 1, sure[s])
        for k, q in reversed(list(enumerate(roads))):
            if min(np.hypot(q[0] - centre[0], q[1] - centre[1]), np.hypot(q[3] - centre[0], q[4] - centre[1])) < far * 1.5:
                strip(q[:2], q[3:5], q[6], 3 if k < old else 4)
        self.links = self.link(plan, lots, sort, houses, land, centre, far) if not stilts else []
        for line in self.links:
            for a, b in zip(line[:-1], line[1:]):
                was = sort >= 3
                keep = angle[was].copy(), sort[was].copy()
                strip(a, b, PATH, 2)
                angle[was], sort[was] = keep
        middle = np.hypot(*np.moveaxis(p - centre, -1, 0)) < MIDDLE
        sure[middle & (sort != 3)] = 0
        made = (sort > 0) | middle
        made |= reach_of(~(reach_of(made | houses) <= 9)) > 9
        made &= ~houses
        made = reach_of(reach_of(~made) > 2.5) <= 2.5  # slivers go
        made = fill(made, houses, 700) & ~houses
        out = np.hypot(*np.moveaxis(p - centre, -1, 0)) / far
        made &= out < 0.97
        deep = np.where(made, reach_of(~made) - 0.5, 0.5 - reach_of(made))
        for _ in range(2):
            for axis in (0, 1):
                deep = (np.roll(deep, 1, axis) + 2 * deep + np.roll(deep, -1, axis)) / 4
        self.deep = deep
        # The level: a road keeps its own, and what lies beside it takes that.
        x, z, deep, sort = (g[::STEP, ::STEP] for g in (gx, gz, deep, sort))
        on = deep > -2.5
        raw = np.zeros(x.shape)
        raw[on] = land(x[on], z[on])
        t, known = even(on, angle[::STEP, ::STEP], sure[::STEP, ::STEP], raw, np.choose(sort, (0.012, 0.012, 0.012, 1.0, 0.2)) * on, np.full(x.shape, np.inf))
        beside = np.clip(1 + (deep + 1.5) / BLEND, 0, 1)
        clear = reach_of(rooms)[::STEP, ::STEP] > (1 if not stilts else -1)  # a street above ends at the back wall of the houses below it, and does not come in
        self.level, self.much = t, beside * beside * (3 - 2 * beside) * known * np.clip((0.97 - out[::STEP, ::STEP]) * far / 24, 0, 1) * clear
        self.plots, self.steps = [], []  # steps: pairs of points along the walls where the paving stands higher or lower than the house, for the land's mesh
        for r in plan["lots"] if not stilts else []:
            a = math.radians(r["yaw"])
            side, ahead = np.array((math.cos(a), -math.sin(a))), np.array((math.sin(a), math.cos(a)))
            q = np.array([np.array(r["at"]) + side * u * r["wide"] / 2 + ahead * (r["deep"] / 2 + v) for u in (-0.9, -0.45, 0, 0.45, 0.9) for v in (2, 6)])
            level = float(np.median(self.at(*q.T)[0]))
            under = np.array([np.array(r["at"]) + side * u * r["wide"] / 2 + ahead * v * r["deep"] / 2 for u in (-1, 0, 1) for v in (-1, 0, 1)])
            self.plots.append(dict(x=r["at"][0], z=r["at"][1], yaw=r["yaw"], half=[r["wide"] / 2, r["deep"] / 2], level=level,
                                   drop=float(np.abs(land(*under.T) - level).max())))
            w, d = r["wide"] / 2, r["deep"] / 2
            along = [(u, -d, 0, -1) for u in np.linspace(-w, w, round(w / 4.5) + 1)] + [(e * w, v, e, 0) for e in (-1, 1) for v in np.linspace(-d, d - 3, round(d / 4.5) + 1)[1:]] + [(e * w, -d, e * 0.8, -0.8) for e in (-1, 1)]
            for u, v, right, front in along:
                inner, outer = (np.array(r["at"]) + side * a + ahead * b for a, b in ((np.clip(u, UNDER_FLOOR + 0.5 - w, w - UNDER_FLOOR - 0.5), max(v, UNDER_FLOOR + 0.5 - d)), (u + right * 0.4, v + front * 0.4)))
                if self.inside(*outer[:, None])[0] > -3 and abs(self.at(*outer[:, None])[0][0] - level) > 1:
                    self.steps += [tuple(inner), tuple(outer)]

    def link(self, plan, lots, sort, houses, land, centre, far):
        """The easiest path from every forecourt no road touches to the nearest paving, round the houses and not straight up a bank."""
        cell, n = 4, sort.shape[0] // 4
        c = np.arange(n) * cell + cell / 2
        x, z = c[:, None] + self.corner[0] + np.zeros(n), c[None, :] + self.corner[1] + np.zeros((n, 1))
        high = land(x.ravel(), z.ravel()).reshape(n, n)
        near = np.stack([x, z], -1)
        shut, tight = (reach_of(houses)[2::cell, 2::cell][:n, :n] < PATH + e for e in (1.5, -2))
        wall = np.hypot(x - centre[0], z - centre[1]) > far * 0.95
        for r in plan["walls"]:
            u, v = in_house(near, np.array(r["at"]), math.radians(r["yaw"]))
            wall |= (np.abs(u) < r["wide"] / 2 + PATH) & (np.abs(v) < r["deep"] / 2 + PATH + 2)
        full = reach_of(~(reach_of((sort > 0) | houses) <= 9)) > 9
        paving = (full & ~houses)[2::cell, 2::cell][:n, :n]
        shut, tight = ((g | wall) & ~paving for g in (shut, tight))
        group = np.full((n, n), -1)

        def flood(seed):
            todo, found = [seed], [seed]
            group[seed] = len(parts)
            while todo:
                i, j = todo.pop()
                for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= q[0] < n and 0 <= q[1] < n and paving[q] and group[q] < 0:
                        group[q] = len(parts)
                        todo.append(q)
                        found.append(q)
            return found
        parts, road, court = [], *((sort == k)[2::cell, 2::cell][:n, :n] for k in (3, 1))
        for q in map(tuple, np.argwhere(paving)):
            if group[q] < 0:
                parts.append(flood(q))
        joined = np.zeros((n, n), bool)
        loose = []
        for part in parts:
            if any(road[q] for q in part):
                joined[tuple(np.array(part).T)] = True
            elif any(court[q] for q in part):
                loose.append(part)
        links = []
        while loose and joined.any():
            best, back, todo = {}, {}, []
            for q in map(tuple, np.argwhere(joined)):  # out from all that is joined until a loose forecourt is reached
                best[q] = 0.0
                todo.append((0.0, q))
            heapq.heapify(todo)
            goal = {q: k for k, part in enumerate(loose) for q in part}
            found = None
            while todo:
                d, q = heapq.heappop(todo)
                if d > best[q]:
                    continue
                if q in goal:
                    found = q
                    break
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    r = (q[0] + a, q[1] + b)
                    if not (0 <= r[0] < n and 0 <= r[1] < n) or shut[r]:
                        continue
                    run = cell * math.hypot(a, b)
                    new = d + run * (1 + 60 * (abs(high[r] - high[q]) / run) ** 2)
                    if new < best.get(r, 1e18):
                        best[r], back[r] = new, q
                        heapq.heappush(todo, (new, r))
            if not found and shut is not tight:
                shut = tight  # squeeze between two houses, then
                continue
            if not found:
                print("STREETS no way to", len(loose), "forecourts", flush=True)
                break
            line = [found]
            while line[-1] in back:
                line.append(back[line[-1]])
            line = np.array([near[q] for q in line])
            for _ in range(3):  # no corners of a grid
                line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
            if len(line) > 1:
                links.append(line)
                for q in line:
                    i, j = ((q - self.corner) // cell).astype(int)
                    joined[i, j] = True
            part = loose.pop(goal[found])
            joined[tuple(np.array(part).T)] = True
        return links

    def near(self, x, z, more=0):
        x0, z0 = self.corner
        return x.max() > x0 - more and z.max() > z0 - more and x.min() < x0 + len(self.deep) + more and z.min() < z0 + len(self.deep) + more

    def read(self, grids, x, z, step, beyond):
        u, v = (np.asarray(x, float) - self.corner[0]) / step, (np.asarray(z, float) - self.corner[1]) / step
        n = len(grids[0])
        ok = (u >= 0) & (v >= 0) & (u < n - 1) & (v < n - 1)
        u, v = np.where(ok, u, 0), np.where(ok, v, 0)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        return [np.where(ok, (g[i, j] * (1 - a) + g[i + 1, j] * a) * (1 - b) + (g[i, j + 1] * (1 - a) + g[i + 1, j + 1] * a) * b, beyond) for g in grids]

    def inside(self, x, z):
        return self.read([self.deep], x, z, 1, -15.0)[0]

    def at(self, x, z):
        return self.read([self.level, self.much], x, z, STEP, 0.0)

    def edges(self, apart=7):
        """Points along the outline of the paving, for the land's mesh."""
        d, out = self.deep, []
        for axis in (0, 1):
            e = np.roll(d, -1, axis)
            i, j = np.nonzero((d[1:-1, 1:-1] > 0) != (e[1:-1, 1:-1] > 0))
            i, j = i + 1, j + 1
            k = d[i, j] / (d[i, j] - e[i, j])
            out.append(np.c_[i + k * (axis == 0), j + k * (axis == 1)] + self.corner)
        out, kept, taken = np.concatenate(out), [], set()
        for q in out[np.lexsort(out.T)]:
            c = (int(q[0] // apart), int(q[1] // apart))
            if c not in taken:
                taken.add(c)
                kept.append(tuple(q))
        return kept
