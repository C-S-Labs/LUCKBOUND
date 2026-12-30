"""Wayhaven's upper city, between the Upper gate and the chasm: the houses of its great families, the halls of its five guilds, and its shrines.

The same kit as the lower city (townhouse.py), at the same size for a 5-stud player; what sets it apart is breadth, a third floor, pillars at the
door and quieter colours. Three designs of noble house share two widths (36 and 42). Every guild hall can be entered, and tells its guild by its outline:
a clock tower for the Council, an observatory for the Explorers, a crown of gables for the Merchants, a loose top floor under a spire for the Mages, one
great gable ribbed with horn for the Hunters.

Four of the fifteen noble houses stand open (OPEN): a gate nine studs wide under a broader porch, one great room behind it with a use of its own (a map
room, a counting house, a trophy hall, a duelling salon) and a second gate in its back wall, from where steps go down both ways into the lane behind.
Their walls to the left and right of the gates, the footing and the floors above are separate meshes, so no gate can fill up in the game; what stands in
a room is drawn without collision over a few plain solids.

On the side of the bridge fort one row of houses stands alone, so the ground between its street and the chasm is the Muster, where the garrison forms up
when a bridge falls: two broken lines of battle walls to fight from, a stone of three blades on a stepped foot, and ribs in the castle's manner along the
drop. The other side has a shorter line of the same walls behind its last row. Nothing there moves (muster()).

A house faces +Z; local Y = 0 is its floor, set as in city_wayhaven_homes.py. Where things stand comes from continent/wayhaven.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground
import castle_hill as hill  # prop_tools puts the continent folder on the path
import city_wayhaven_homes as homes
import townhouse as th
from city_wayhaven import GOLD, INDIGO, SLAB, hoop
from city_wayhaven_homes import spot
from city_wayhaven_outside import notice_board
from city_wayhaven_trades import counter, open_front, plate, disc, sign_arm, sign_board
from fittings import (BRASS, EDGE, IRON, OAK, OAK_DARK, STEEL, arch_line, axe, bar, barrel, block, book, candle, chain, chair, chest, helmet, lantern, pieces, put, rug, shelves, shield, stack, stool,
                      sword, table, tone, tree_of, turned)
from town_wayhaven import shade, star
from townhouse import B, F, UPPER, House, look

WHITE, ROSE, TEAL, STRAW, GREEN = 0xF3EFE8, 0xB65C78, 0x3F8A92, 0xD9B96A, 0x5E8A5A  # on the guilds' boards
SMALL, LARGE, HALL = 36, 42, 40  # widths a noble house and a guild hall are drawn at
GROUND, ROOM = 12.0, 14.0  # their ground floors
rng = np.random.default_rng(23)


# ---------------------------------------------------------------- parts of a rich house
def pillar(s, x, z, y, high, r=0.62, color=th.STONE_PALE):
    """A round column on a square foot, a little fuller in the middle."""
    block(s, (x, y, z), (r * 3.0, 0.5, r * 3.0), color, 0.07)
    turned(s, (x, y + 0.5, z), [(r * 1.35, 0), (r * 1.4, 0.2), (r * 1.05, 0.45), (r, 0.7), (r * 1.03, high * 0.4), (r * 0.86, high - 1.6), (r * 1.0, high - 1.5), (r * 0.9, high - 1.35), (r * 1.3, high - 0.95)], color, 14)
    turned(s, (x, y + high - 0.5, z), [(r * 1.02, 0), (r * 1.02, 0.14)], th.BRASS, 14)
    return block(s, (x, y + high - 0.45, z), (r * 3.2, 0.45, r * 3.2), color, 0.06)


def portico(h, wide=13.0, out=4.0):
    """Four pillars, a gable over them, and a floor to stand on out of the rain."""
    s, k, top = h.skin, h.look, 9.6
    getattr(h, "foot", h.body).hull([(x, y, z) for x in (-wide / 2 - 0.6, wide / 2 + 0.6) for y in (-22, -0.02) for z in (F, F + out + 0.7)], th.PLINTH)
    th.stones(s, (-wide / 2 - 0.6, wide / 2 + 0.6), (-6, -0.6), F + out + 0.7, th.PLINTH, 1.6, 3.2)
    th.course(s, -wide / 2 - 0.7, wide / 2 + 0.7, -0.6, 0.6, F + out + 0.6, 0.4, k["stone"], 2.6)
    s.poly([(-wide / 2 - 0.6, 0.02, F), (-wide / 2 - 0.6, 0.02, F + out + 0.7), (wide / 2 + 0.6, 0.02, F + out + 0.7), (wide / 2 + 0.6, 0.02, F)], [(0, 1, 2, 3)], 0xB9B2C8)
    for x in (-wide / 2 + 0.6, -wide / 2 + 3.2, wide / 2 - 3.2, wide / 2 - 0.6):
        pillar(s, x, F + out - 0.5, 0, top)
    h.core((-wide / 2 - 0.5, wide / 2 + 0.5), (top, top + 1.2), (F, F + out + 0.4), k["trim"])
    th.course(s, -wide / 2 - 0.5, wide / 2 + 0.5, top + 0.05, 1.1, F + out + 0.4, 0.3, k["stone"], 3.0, gold=k["key"])
    for side in (-1, 1):
        th.lamp(s, h.glow, side * (wide / 2 - 1.9), 6.0, F + out - 1.5, 1.2, held=False)
    edge = th.gable_front(s, h.body, (-wide / 2 - 0.5, wide / 2 + 0.5), F + out + 0.3, F - 1, top + 1.2, top + 6.4, {**k, "patch": None}, 0.3, 0.6)
    th.plaster(s, (-wide / 2, wide / 2), (top + 1.2, top + 1.3), F + out + 0.34, k["wall"], 2.4, edge)
    th.tablet(s, [(math.sin(t) * 1.15, top + 3.2 + math.cos(t) * 1.15) for t in np.arange(8)[::-1] * math.pi / 4], F + out + 0.36, 0.2, k["key"], 0.12)
    h.porch = out + 0.7


def ground_floor(h, xs, open_=False):
    """Laid stone with tall arched windows, and the pillared way in. open_ makes it a room (open_floor())."""
    if open_:
        open_floor(h, spread(h.half - 0.8, 2 if h.wide > 38 else 1, 11.2) if xs else [])
        return h.band(h.y[1] + 0.05, proud=0.6, high=0.9)
    h.footing()
    h.low(0, [(x, 3.0, 4.6, 1.5, abs(x) > 12) for x in xs], lamps=False)
    portico(h)
    h.band(h.y[1] + 0.05, proud=0.6, high=0.9)


def spread(e, n, clear):
    """n places on each side of the middle, evenly spaced between the porch and the corner."""
    a = clear + (e - clear) * (np.arange(n) + 0.5) / n
    return [*(-a[::-1]), *a]


# ---------------------------------------------------------------- the great families
def manor(k, wide, open_=False):
    """Three floors, a front that steps forward in the middle under its own gable, and dormers to either side."""
    h = House(wide, k, (GROUND, UPPER, UPPER - 1))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    xs = spread(e - 0.8, 2 if wide > 38 else 1, 7.4)
    ground_floor(h, xs, open_)
    h.high(1, [(x, 3.0, 4.8, 1.3, True, False) for x in xs])
    h.high(2, [(x, 2.8, 3.8, 0, False, True) for x in xs])
    h.band(h.y[2] + 0.05, proud=0.36, high=0.55)
    y1, y, mid, w = h.y[1], h.y[3], F + 1.5, 6.6
    h.core((-w, w), (y1, y + 1.0), (F - 1, mid))
    th.plaster(s, (-w, w), (y1 + 0.1, y + 1.0), mid + 0.02, k["wall"], 2.8)
    for side in (-1, 1):
        th.quoins(s, side * w, (y1 + 0.1, y + 1.0), mid, k["corner"], side, 1.2)
    th.window(s, g, v, 0, y1 + 2.4, 4.2, 5.2, mid, k, 1.9, (2, 3))
    th.window(s, g, v, -4.6, y1 + 2.7, 1.6, 4.4, mid, k, 0.8, (1, 2)), th.window(s, g, v, 4.6, y1 + 2.7, 1.6, 4.4, mid, k, 0.8, (1, 2))
    for x in (-3.2, 3.2):
        th.window(s, g, v, x, h.y[2] + 2.6, 2.6, 3.8, mid, k, 1.0, (2, 2), box=True)
    h.band(y, proud=0.7, high=0.9)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 11.6, k, skip=lambda p: abs(p[0]) < 5.6 - (p[1] - y) * 0.5 and p[2] > 0)
    a = 0.5 - 7.6 / (2 * h.edge)
    down = (h.edge - e + 0.5) / (2 * h.edge * a)  # the pipes run down the corner stones
    th.eaves(s, f(0, 0), f(a, 0), k, down, y - 1), th.eaves(s, f(1 - a, 0), f(1, 0), k, 1 - down, y - 1)
    edge = th.gable_front(s, h.body, (-w - 0.4, w + 0.4), mid, -1, y + 1.0, y + 12.4, {**k, "patch": None}, 0.45, 0.9)
    th.plaster(s, (-w, w), (y + 1.0, y + 1.1), mid + 0.04, k["wall"], 2.6, edge)
    th.porthole(s, g, 0, y + 4.8, 1.6, mid, k)
    for x in (-(e + 7.0) / 2, (e + 7.0) / 2):
        th.dormer(s, g, h.body, x, y + 1.5, F - 0.8, 0, 4.8, 4.6, k)
    for x in (-e + 3.4, e - 3.4):
        th.chimney(s, g, x, -5, y + 5, 9, k)
    return h


def towers(k, wide, open_=False):
    """A tower at either end and a balcony along the whole front between them."""
    h = House(wide, k, (GROUND, UPPER))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    inner = e - 8.6
    ground_floor(h, [x for x in spread(inner, 1, 7.0) if wide > 38], open_)
    y = h.y[1]
    h.high(1, [(x, 3.0, 5.2, 1.4, False, False) for x in np.linspace(-inner + 2.4, inner - 2.4, 4 if wide > 38 else 3)], ends=False)
    th.balcony(s, v, h.body, 0, y, F, 2 * inner - 1.0, 2.2, k)
    y = h.y[2]
    h.band(y, proud=0.7, high=0.9)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 12.4, k)
    th.eaves(s, f(0.2, 0), f(0.8, 0), k)
    for x in ((-5.6, 5.6) if wide < 40 else (-8.4, 0, 8.4)):
        th.dormer(s, g, h.body, x, y + 1.6, F - 0.8, 0, 4.8, 4.8, k, round_=x == 0)
    for side in (-1, 1):
        marks = [(q, len(q.verts), len(q.faces)) for q in (h.body, s, g)]
        th.round_tower(h, (side * (e - 4.4), F - 2.4), 4.9, y + 7.6 + (side > 0) * 3.4, 15, 12, (3.4, 14.4, 23.6), GROUND - 0.7)
        if open_:  # its foot is a face on the front (house_walls()); behind it the corner belongs to the room
            for q, first, face in marks:
                low = [i >= face and all(q.verts[v][1] < GROUND + 0.6 and q.verts[v][2] < F - 0.3 for v in f) for i, f in enumerate(q.faces)]
                q.colors = [c for c, no in zip(q.colors, low) if not no]
                q.faces = [f for f, no in zip(q.faces, low) if not no]
            first = marks[0][1]
            h.body.verts[first:] = [(a, max(b, GROUND - 0.02) if b < 0 else b, c) for a, b, c in h.body.verts[first:]]
    th.chimney(s, g, -4.0, -6, y + 8, 8, k)
    return h


def loggia(k, wide, open_=False):
    """Its top floor is open to the street behind a row of pillars."""
    h = House(wide, k, (GROUND, UPPER))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    xs = spread(e - 0.8, 2 if wide > 38 else 1, 7.4)
    ground_floor(h, xs, open_)
    h.high(1, [(x, 3.0, 4.8, 1.3, abs(x) > 12, abs(x) < 12) for x in xs])
    th.oriel(s, g, v, h.body, 0, h.y[1] + 1.4, F, 8.2, 7.4, 2.4, k, h=4.0, w=2.6, cap=2.2)
    y, high, back = h.y[2], 8.2, F - 5.4
    h.band(y, proud=0.7, high=0.9)
    h.core((-e, e), (y, y + 0.3), (B, F + 0.3), k["wall_stone"])
    h.core((-e, e), (y + 0.3, y + high), (B, back))
    s.poly([(-e, y + 0.33, back), (-e, y + 0.33, F + 0.3), (e, y + 0.33, F + 0.3), (e, y + 0.33, back)], [(0, 1, 2, 3)], 0xA8839A)
    th.plaster(s, (-e, e), (y + 0.3, y + high), back + 0.03, k["wall"], 3)
    for x in np.linspace(-e + 4.6, e - 4.6, 5 if wide > 38 else 4):
        th.window(s, g, None, x, y + 0.6, 3.0, 5.4, back, k, 1.2, (2, 3))
    h.sides(y, y + high, front=back)
    n = 9 if wide > 38 else 8
    ps = np.linspace(-e + 0.8, e - 0.8, n)
    for x in ps:
        pillar(s, x, F - 0.6, y + 0.3, high - 0.9, 0.42)
    for a, b in zip(ps, ps[1:]):  # a balustrade between them
        for q in np.linspace(a + 0.8, b - 0.8, 4):
            turned(s, (q, y + 0.5, F - 0.6), [(0.14, 0), (0.26, 0.5), (0.12, 1.2), (0.2, 1.8)], k["stone"], 7)
        block(s, ((a + b) / 2, y + 2.3, F - 0.6), (b - a - 0.5, 0.3, 0.5), k["stone"], 0.05)
    h.core((-e, e), (y + high - 0.7, y + high), (back, F + 0.2), k["trim"])
    th.course(s, -e, e, y + high - 0.7, 0.8, F + 0.2, 0.3, k["stone"], 3.4, gold=k["key"])
    y += high
    th.hip(s, h.body, (-h.edge, h.edge), F + 1.6, B - 1, y, y + 9.4, k, 0.3)
    th.eaves(s, (-h.edge, y, F + 1.6), (h.edge, y, F + 1.6), k)
    for x in (-e + 7, e - 7):
        th.chimney(s, g, x, -5, y + 3, 8, k)
    return h


# ---------------------------------------------------------------- the guilds
def hall_front(h):
    open_front(h, [(0, 7.0, 7.0, 2.8)], [(x, 3.6, 4.8, 1.5, abs(x) > 12) for x in (-14.6, -8.4, 8.4, 14.6)])


def begin(k, floors=(ROOM, UPPER)):
    h = House(HALL, k, floors, hall_front)
    h.footing()
    h.low(None, [])
    h.band(h.y[1] + 0.05, proud=0.7, high=0.9)
    return h


def council(k):
    """A clock tower, square and pale, over the middle of a long roof. Its hours turn; its hands never have."""
    h = begin(k)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.high(1, [(x, 3.0, 5.0, 1.4, abs(x) < 13, False) for x in (-16, -11.2, 11.2, 16)])
    y1, y, w, mid = h.y[1], h.y[2], 7.0, F + 1.4
    top = y + 17
    h.core((-w, w), (y1, top), (-w + 3, mid))
    th.stones(s, (-w + 0.9, w - 0.9), (y1 + 0.1, top - 0.8), mid, k["wall_stone"], 1.7, 3.2, holes=[(-3.4, 3.4, y1 + 1.8, y1 + 10.6), (-3.6, 3.6, y + 6.6, y + 14.2)])
    for side in (-1, 1):
        th.quoins(s, side * w, (y1 + 0.1, top - 0.8), mid, k["corner"], side)
        one = Shape()
        th.stones(one, (-(mid + w - 3) / 2, (mid + w - 3) / 2), (y, top - 0.8), 0, k["wall_stone"], 2.0, 3.8)
        put(s, one, (side * w, 0, (mid - w + 3) / 2), 90 * side)
    th.window(s, g, v, 0, y1 + 2.4, 4.6, 5.4, mid, k, 2.0, (2, 3))
    c, r = y + 9.6, 5.4  # the clock: the hands stand still, and the hours go round them in the air
    th.tablet(s, [(math.sin(q) * 4.3, c + math.cos(q) * 4.3) for q in np.arange(24)[::-1] * math.pi / 12], mid, 0.3, th.DUSK, 0.1)
    for q, long, wide in ((0.9, 3.7, 0.2), (-1.9, 2.5, 0.28)):
        d, n = np.array((math.sin(q), math.cos(q))), np.array((math.cos(q), -math.sin(q)))
        th.tablet(s, [tuple(np.array((0, c)) + p) for p in (-n * wide - d * 0.7, n * wide - d * 0.7, d * long)], mid + 0.4, 0.12, BRASS, 0.03)
    turned(s, (0, c, mid + 0.3), [(0.55, 0), (0.4, 0.5), (0.05, 0.7)], BRASS, 8, pitch=90)
    at = (0, c, mid + 1.9)
    hours = h.loose("HOURS", "Strike", at)
    hours.add(hoop(r, 0.34, 0, BRASS, flat=False, sides=36), at)
    for q in range(12):
        v, w = q * math.pi / 6, (0.5, 0.32)[q % 3 > 0]
        d, n = np.array((math.sin(v), math.cos(v))), np.array((math.cos(v), -math.sin(v)))
        hours.hull([(at[0] + p[0], at[1] + p[1], at[2] + z) for p in (d * (r - 1.7), d * (r - 0.6) + n * w, d * (r - 0.6) - n * w, d * (r + 0.9)) for z in (-0.18, 0.18)], th.WHITE if q % 3 else th.GOLD)
    h.band(y, proud=0.7)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 11, k, skip=lambda p: abs(p[0]) < w - 0.4 and p[2] > -w + 3)
    th.eaves(s, f(0, 0), f(0.31, 0), k), th.eaves(s, f(0.69, 0), f(1, 0), k)
    for x in (-13.2, 13.2):
        th.dormer(s, g, h.body, x, y + 1.6, F - 0.8, 0, 5.0, 4.8, k)
    th.course(s, -w, w, top - 0.8, 0.9, mid, 0.7, k["stone"], 3.0, gold=k["key"])
    th.hip(s, h.body, (-w - 0.8, w + 0.8), mid + 0.9, -w + 2.2, top, top + 11, {**k, "patch": None}, 0.0)
    return h


def explorers(k):
    """A round tower with a dome that opens, and a brass sphere turning over it."""
    h = begin(k)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.high(1, [(x, 3.0, 5.0, 1.4, i % 2 == 0, False) for i, x in enumerate((-16, -10.6, -5.2, 0.2))])
    y = h.y[2]
    h.band(y, proud=0.7)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 11.4, k)
    th.eaves(s, f(0, 0), f(0.6, 0), k, (h.edge - e + 0.5) / (1.2 * h.edge), y - 1)
    for x in (-13, -4.4):
        th.dormer(s, g, h.body, x, y + 1.6, F - 0.8, 0, 5.0, 4.8, k, round_=True)
    c, r, high = (e - 7.0, F - 5.4), 7.6, y + 12.6
    th.round_tower(h, c, r, high, 0.6, 14, (17.6, 29.4), hung=ROOM + 0.4)
    turned(s, (c[0], high, c[1]), [(r + 1.0, 0), (r + 1.1, 0.5), (r + 0.5, 0.9), (r, 1.0)], k["stone"], 28)
    for i in range(14):  # a dome of brass ribs and tiles, with a slit for the glass
        a0, a1 = 2 * math.pi * i / 14, 2 * math.pi * (i + 1) / 14
        for j in range(6):
            t0, t1 = j * math.pi / 13, (j + 1) * math.pi / 13
            if i == 0 and j > 0:
                continue
            pts = [(c[0] + math.sin(a) * math.cos(t) * (r - 0.3), high + 0.9 + math.sin(t) * (r - 0.4), c[1] + math.cos(a) * math.cos(t) * (r - 0.3)) for a, t in ((a0, t0), (a1, t0), (a1, t1), (a0, t1))]
            s.poly(pts, [(0, 1, 2, 3)], tone(k["roof"][(i + j) % 3], 0.06))
        line = [(c[0] + math.sin(a0) * math.cos(t) * r, high + 0.9 + math.sin(t) * r, c[1] + math.cos(a0) * math.cos(t) * r) for t in np.linspace(0, 6 * math.pi / 13, 6)]
        for a, b in zip(line, line[1:]):
            th.pole(s, a, b, 0.13, th.BRASS, 4)
    turned(h.body, (c[0], high, c[1]), [(r - 1.0, 0), (r - 1.4, 3), (r - 3.4, 6), (0.4, r - 0.9)], 0x2C2A48, 14)
    turned(s, (c[0], high + r + 0.2, c[1]), [(1.4, 0), (1.5, 0.3), (0.7, 0.6), (0.4, 2.2)], th.BRASS, 14)
    turned(s, (c[0], high + 4.2, c[1] + 3.2), [(0.75, 0), (0.75, 3.4), (0.95, 3.5), (0.95, 5.4), (0.8, 5.5)], th.BRASS, 14, pitch=52)  # the great glass
    h.sphere = (c[0], high + r + 6.6, c[1])
    return h


def merchants(k):
    """Three gables in a row over a long bay: more house than anybody needs."""
    h = begin(k, (ROOM, UPPER, UPPER - 1))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.high(1, [(x, 3.0, 5.0, 1.4, True, False) for x in (-15.6, 15.6)])
    h.high(2, [(x, 2.8, 4.0, 0, False, True) for x in (-15.6, 15.6)])
    for x in (-7.4, 7.4):
        th.oriel(s, g, v, h.body, x, h.y[1] + 1.4, F, 8.4, 14.4, 2.5, k, h=4.2, w=2.6)
    th.window(s, g, v, 0, h.y[1] + 2.6, 3.2, 5.2, F, k, 1.5, (2, 3)), th.window(s, g, v, 0, h.y[2] + 2.6, 3.0, 4.0, F, k, 1.2, (2, 2), box=True)
    y = h.y[3]
    h.band(y, proud=0.7)
    th.gable_side(s, h.body, (-h.edge, h.edge), F - 1.0, B - 1, y, y + 10.6, {**k, "patch": None}, skip=lambda p: p[2] > 3 and p[1] < y + 5)
    for x, up in ((-12.7, 10.4), (0, 13.4), (12.7, 10.4)):
        w = 6.2
        edge = th.gable_front(s, h.body, (x - w, x + w), F + 0.6, -3, y, y + up, {**k, "patch": None}, 0.4, 0.9)
        th.plaster(s, (x - w + 0.4, x + w - 0.4), (y, y + 0.1), F + 0.64, k["wall"], 2.5, edge)
        th.window(s, g, v, x, y + 1.8, 3.0, 3.2, F + 0.6, k, 1.3, (2, 2), box=x == 0)
    for x in (-6.6, 6.6):
        th.chimney(s, g, x, -7, y + 5, 9, k)
    return h


def mages(k):
    """Its top floor let go of the rest, spire and all. They say it was on purpose."""
    h = begin(k)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.high(1, [(x, 2.6, 4.8, 1.3, False, False) for x in (-16, -11.2, -6.4, 6.4, 11.2, 16)] + [(0, 5.0, 4.6, 1.5, False, False)])
    y, q = h.y[2], np.random.default_rng(14)
    h.band(y, proud=0.7)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 7.4, k, skip=lambda p: abs(p[0]) < 8.4 and abs(p[2] + 0.6) < 9.4)
    th.eaves(s, f(0, 0), f(1, 0), k, 1 - (h.edge - e + 0.5) / (2 * h.edge), y - 1)
    c, n, r = (0, -0.6), 12, 8.6
    lo, up = y + 3.4, y + 12.4
    turned(h.body, (c[0], y - 1, c[1]), [(r, 0), (r, 4.4)], k["wall_stone"], n)
    turned(h.body, (c[0], up, c[1]), [(r - 0.1, 0), (r, 1.4), (r, 10.4)], k["wall"], n)
    turned(h.body, (c[0], up - 5.6, c[1]), [(0.3, 0), (r * 0.42, 1.9), (r * 0.8, 4.0), (r - 0.1, 5.6)], lambda i, _: shade(th.DUSK, 0.8 + 0.12 * i), n)  # drawn to a point below
    turned(s, (c[0], lo, c[1]), [(r + 0.3, 0), (r + 0.4, 0.5), (r * 0.6, 0.9), (0.4, 1.6)], lambda i, _: (BRASS, k["stone"], th.DUSK)[i], n)
    for j, (high, wide, thick) in enumerate(((lo + 3.2, r + 1.6, 0.5), (up - 1.0, r + 3.4, 0.4))):  # two hoops round the gap
        th.ring(h.loose(f"HOOP_{j}", None, None), (c[0], high, c[1]), wide, thick, sides=36, studs=8)
    face = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        yaw = 360 / n * i
        one, lit = Shape(), Shape()
        w = face / 2 * 0.985
        th.course(one, -w, w, up + 1.5, 0.8, 0, 0.4, k["stone"], 2.6)
        th.plaster(one, (-w, w), (up + 2.3, up + 9.6), 0.04, k["wall"], 2.6)
        th.course(one, -w, w, up + 9.6, 0.9, 0, 0.6, k["stone"], 2.6, gold=k["key"] if i % 2 else None)
        if i % 2 == 0:
            th.window(one, lit, None, 0, up + 3.6, 1.9, 3.8, 0, k, 1.6, (1, 3))
        for a, b in ((s, one), (g, lit)):
            put(a, b, (c[0] + math.sin(math.radians(yaw)) * r, 0, c[1] + math.cos(math.radians(yaw)) * r), yaw)
    th.cone(s, h.body, (c[0], up + 10.4, c[1]), r + 1.4, 25, k, 12)
    for x in (-14.4, 14.4):
        th.dormer(s, g, h.body, x, y + 1.3, F - 0.8, 0, 4.6, 4.2, k)
    return h


def hunters(k):
    """One great gable ribbed with horn, two antlers at its peak."""
    h = begin(k)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    front = F + 1.5
    h.jetty(h.y[1], front, 11)
    h.high(1, [(x, 3.2, 4.8, 0, False, True) for x in (-15.4, -9.2, 9.2, 15.4)] + [(0, 6.0, 5.0, 0, True, False)], front, ends=False)
    y1, y, horn_ = h.y[1], h.y[2], th.WHITE
    for x in (-19, -12.3, -5.6, 5.6, 12.3, 19):  # ribs that thin out as they rise
        th.tablet(s, [(x - 0.42, y1), (x + 0.42, y1), (x + 0.16, y - 0.4), (x - 0.16, y - 0.4)], front + 0.02, 0.36, horn_, 0.08)
    top = y + 21
    edge = th.gable_front(s, h.body, (-h.edge, h.edge), front, B, y, top, k, 0.32, 1.6)
    th.plaster(s, (-e, e), (y, y + 0.2), front + 0.03, k["wall"], 2.8, edge)
    th.slip(s, -e, e, y - 0.35, y + 0.35, front + 0.02, 0.4, k["stone"], 0.1)
    th.slip(s, -e, e, y - 0.08, y + 0.08, front + 0.4, 0.08, BRASS, 0.03)
    for x, h0 in ((-11.6, 5.2), (-6.6, 9.6), (0, 6.0), (6.6, 9.6), (11.6, 5.2)):
        th.tablet(s, [(x - 0.36, y + 0.3), (x + 0.36, y + 0.3), (x, y + h0)], front + 0.05, 0.34, horn_, 0.08)
    for x in (-3.4, 3.4):
        th.window(s, g, v, x, y + 1.4, 2.8, 3.6, front, k, 0, (2, 2), box=True)
    th.porthole(s, g, 0, y + 10.4, 1.8, front, k)
    for side in (-1, 1):  # antlers, carved
        line = [(side * 0.5, top - 3.2, front + 1.2), (side * 2.6, top - 0.6, front + 1.6), (side * 3.4, top + 3.0, front + 1.5), (side * 2.4, top + 6.4, front + 1.2)]
        for a, b, w in zip(line, line[1:], (0.4, 0.32, 0.22)):
            th.pole(s, a, b, w, th.WHITE, 7, w * 0.75)
        for a, d in ((line[1], (side * 2.6, 1.8, 0.4)), (line[2], (side * 2.2, 2.2, 0.3))):
            th.pole(s, a, tuple(np.add(a, d)), 0.24, th.WHITE, 6, 0.05)
    th.chimney(s, g, -11, -6, y + 5, 14, k), th.chimney(s, g, 11, -6, y + 5, 12, k)
    th.climber(v, -18.6, -0.5, F + 0.4, 13, 2.0)
    return h


# ---------------------------------------------------------------- what they hang out
def library(k):
    """One great window two floors high, and over the roof the leaves of a stone book that has never closed."""
    h = begin(k)
    s, g, v, e = h.skin, h.glow, h.green, h.half
    h.high(1, [(x, 2.2, 5.6, 1.1, False, False) for x in (-17, -13.6, -10.2, 10.2, 13.6, 17)])
    y1, y, w, mid = h.y[1], h.y[2], 7.6, F + 1.4
    top = y + 7.4
    h.core((-w, w), (y1, top), (-w + 3, mid))
    th.stones(s, (-w + 0.9, w - 0.9), (y1 + 0.1, top - 0.8), mid, k["wall_stone"], 1.7, 3.2, holes=[(-4.6, 4.6, y1 + 1.4, top - 1.6)])
    for side in (-1, 1):
        th.quoins(s, side * w, (y1 + 0.1, top - 0.8), mid, k["corner"], side)
        one = Shape()
        th.stones(one, (-(mid + w - 3) / 2, (mid + w - 3) / 2), (y, top - 0.8), 0, k["wall_stone"], 2.0, 3.8)
        put(s, one, (side * w, 0, (mid - w + 3) / 2), 90 * side)
        for x, up in ((5.6, 6.4), (w + 0.2, 3.6)):  # fins that run on past the roof's edge
            s.hull([(side * x + a, b, c) for a in (-0.42, 0.42) for b, c in ((y1 + 0.2, mid - 0.2), (y1 + 0.2, mid + 1.1), (top - 1, mid - 0.2), (top - 1, mid + 0.8))] + [(side * x, top + up, mid + 0.2)], shade(th.WHITE, 0.92))
    th.window(s, g, v, 0, y1 + 1.8, 8.0, top - y1 - 7.4, mid, k, 3.6, (4, 5))
    h.band(y, proud=0.7)
    f = th.gable_side(s, h.body, (-h.edge, h.edge), F + 1.3, B - 1, y, y + 11, k, skip=lambda p: abs(p[0]) < w - 0.4 and p[2] > -w + 3)
    th.eaves(s, f(0, 0), f(0.29, 0), k), th.eaves(s, f(0.71, 0), f(1, 0), k)
    for x in (-13.6, 13.6):
        th.dormer(s, g, h.body, x, y + 1.6, F - 0.8, 0, 4.6, 4.8, k)
    th.course(s, -w, w, top - 0.8, 0.9, mid, 0.7, k["stone"], 3.0, gold=k["key"])
    th.hip(s, h.body, (-w - 0.8, w + 0.8), mid + 0.9, -w + 2.2, top, top + 7, {**k, "patch": None}, 0.0)
    leaves, c = h.loose("LEAVES", None, None), np.array((0.0, top + 10.4))
    for j, a in enumerate(np.radians((-72, -50, -27, 0, 27, 50, 72))):  # hinged along one line, each a little further open
        d, n, long = np.array((math.sin(a), math.cos(a))), np.array((math.cos(a), -math.sin(a))), 9.0 - 0.5 * abs(j - 3)
        for lo, hi, thick, color in ((1.2, long, 0.2, tone(th.STONE_PALE, 0.04)), (long, long + 0.4, 0.26, BRASS)):
            leaves.hull([(*(c + d * t + n * q), z) for t in (lo, hi) for q in (-thick, thick) for z in (-3.4 + 0.12 * t, 3.4 - 0.12 * t)], color)
    leaves.box((0, c[1], 0), (1.3, 1.3, 7.6), BRASS)
    return h


def draw_scales(s, z):
    plate(s, [(-0.28, -2.7), (0.28, -2.7), (0.2, 2.9), (-0.2, 2.9)], (z, z + 0.5), GOLD)
    plate(s, [(-1.6, -3.1), (1.6, -3.1), (0.9, -2.5), (-0.9, -2.5)], (z, z + 0.5), GOLD)
    plate(s, [(-3, 1.7), (3, 1.7), (3, 2.1), (-3, 2.1)], (z + 0.1, z + 0.6), WHITE)
    s.add(star(1.1, (GOLD, WHITE), 4, 0.4, 0.4, flat=False), (0, 3.1, z + 0.2))
    for q in (-1, 1):
        for a in (-1, 1):
            s.beam((q * 2.7, 1.8, z + 0.3), (q * 2.7 + a * 0.95, -0.7, z + 0.3), 0.14, WHITE, 3)
        plate(s, [(q * 2.7 - 1.25, -0.7), (q * 2.7 + 1.25, -0.7), (q * 2.7 + 0.6, -1.5), (q * 2.7 - 0.6, -1.5)], (z, z + 0.6), GOLD)


def draw_compass(s, z):
    s.add(hoop(3.1, 0.4, 0, GOLD, False, 16), (0, 0, z + 0.2))
    one = Shape()
    for q, c in ((1, ROSE), (-1, WHITE)):
        plate(one, [(-0.85, 0), (0.85, 0), (0, q * 3.3)], (0.2, 0.7), c)
    a = math.radians(-35)
    one.verts = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), q) for x, y, q in one.verts]
    s.add(one, (0, 0, z)).add(star(1.6, (TEAL, shade(TEAL, 1.2)), 4, 0.3, 0.2, 45, flat=False), (0, 0, z))
    return plate(s, disc(0.5, sides=8), (z + 0.6, z + 1), GOLD)


def draw_coins(s, z):
    for x, y, r in ((-1.4, -1.1, 1.8), (1.5, -1.2, 1.7), (0.1, 1.3, 2)):
        plate(s, disc(r, (x, y), 12), (z + 0.15 * (y > 0), z + 0.4 + 0.2 * (y > 0)), GOLD)
        plate(s, disc(r * 0.76, (x, y), 12), (z + 0.4, z + 0.55 + 0.2 * (y > 0)), shade(GOLD, 1.2))
        plate(s, disc(r * 0.42, (x, y), 4), (z + 0.5, z + 0.72 + 0.2 * (y > 0)), shade(GOLD, 0.7))


def draw_moon(s, z):
    for k in range(8):
        a, b = (math.radians(50 + t * 32.5) for t in (k, k + 1))
        inner = [3 - 1.5 * math.sin(math.pi * t / 8) for t in (k, k + 1)]
        plate(s, [(math.cos(t) * r, math.sin(t) * r) for t, r in ((a, 3.1), (b, 3.1), (a, inner[0]), (b, inner[1]))], (z, z + 0.5), WHITE)
    s.add(star(1.9, (GOLD, shade(GOLD, 1.2)), 5, 0.42, 0.5, flat=False), (1.1, 0.1, z))


def draw_book(s, z):
    for e in (-1, 1):
        plate(s, [(e * x, y) for x, y in ((0.2, -1.7), (0.2, 1.9), (3.1, 2.5), (3.1, -1.1))], (z, z + 0.4), WHITE)
        for y in (0.9, 0.0, -0.9):
            plate(s, [(e * x, b) for x, b in ((0.8, y), (0.8, y + 0.24), (2.5, y + 0.6), (2.5, y + 0.36))], (z + 0.4, z + 0.52), GOLD)
    plate(s, [(-0.24, -2.1), (-0.24, 2.0), (0.24, 2.0), (0.24, -2.1)], (z, z + 0.6), GOLD)


def draw_bow(s, z):
    for k in range(8):
        a, b = (math.radians(-68 + t * 17) for t in (k, k + 1))
        plate(s, [(-1.4 + math.cos(t) * (r + 0.24 * math.cos(t * 1.2)), math.sin(t) * r) for t in (a, b) for r in (3, 3.5)], (z, z + 0.5), GOLD if k in (0, 7) else STRAW)
    s.beam((-0.2, -3.1, z + 0.2), (-0.2, 3.1, z + 0.2), 0.14, WHITE, 3)
    plate(s, [(-3.2, -0.18), (2.8, -0.18), (2.8, 0.18), (-3.2, 0.18)], (z + 0.4, z + 0.7), WHITE)
    plate(s, [(2.5, -0.8), (2.5, 0.8), (3.9, 0)], (z + 0.35, z + 0.75), SLAB)
    for q in (-1, 1):
        plate(s, [(-3.3, 0), (-2.1, 0), (-2.7, q * 0.8), (-3.7, q * 0.8)], (z + 0.35, z + 0.6), GREEN)


# ---------------------------------------------------------------- the kingdom's own stone
def cloth(s, wide, high, z, draw=None, k=0.5):
    """A hanging that is part of a wall: indigo in a gold hem, cut to a point, its top at y = 0. draw puts a guild's sign on it, or it bears the star."""
    w = wide / 2
    out = lambda e: [(-w + e, -e), (-w + e, -high + e * 0.6), (0, -high - w * 0.8 + e * 1.3), (w - e, -high + e * 0.6), (w - e, -e)]  # noqa: E731
    th.tablet(s, out(0), z, 0.14, GOLD, 0.05)
    th.tablet(s, out(wide * 0.07), z + 0.14, 0.08, INDIGO, 0.03)
    th.pole(s, (-w - 0.35, 0.05, z + 0.2), (w + 0.35, 0.05, z + 0.2), 0.17, GOLD, 6)
    one = Shape()
    if draw:
        draw(one, 0.0)
    else:
        one.add(star(3.0, (GOLD, shade(GOLD, 1.2)), 8, 0.36, 0.5, flat=False), (0, 0, 0))
    return put(s, one, (0, -high * 0.5, z + 0.2), k=k * wide / 6.4)


def chain_of(s, cuts, colors):
    """Convex pieces from one cut to the next; each cut is a list of points."""
    for (a, b), c in zip(zip(cuts, cuts[1:]), colors):
        s.hull(list(a) + list(b), c)
    return s


def faced(s, long, y, half, color, high=1.35):
    """A wall along X with laid stone on both faces."""
    s.hull([(x, h, z) for x in (-long / 2, long / 2) for h in y for z in (-half, half)], shade(color, 0.72))
    for yaw in (0, 180):
        th.stones(one := Shape(), (-long / 2, long / 2), y, half, color, high, 3.0)
        put(s, one, (0, 0, 0), yaw)
    return s


def capping(s, long, y, half, gold=True):
    s.hull([(x, y + h, z) for x in (-long / 2, long / 2) for h, d in ((0, half), (0.42, half), (0.72, half - 0.45)) for z in (-d, d)], th.STONE_PALE)
    if gold:
        for q in (-1, 1):
            s.hull([(x, y - h, q * (half - 0.3 + d)) for x in (-long / 2, long / 2) for h in (0.1, 0.32) for d in (-0.2, 0.12)], GOLD)
    return s


def battle_wall(long=16.0):
    """Something to fight from: chest high in the middle, over a head at its ends. The same from both sides."""
    s, w = Shape(), long / 2 - 1.3
    s.hull([(x, y, z) for x in (-w, w) for y, d in ((-9, 2.3), (0.35, 2.3), (0.8, 1.7)) for z in (-d, d)], th.PLINTH)
    faced(s, w * 2, (0.8, 3.9), 1.35, 0x9A93B2)
    capping(s, w * 2, 3.9, 1.75)
    for q in (-1, 1):
        x = q * (long / 2 - 1.3)
        block(s, (x, -9, 0), (3.2, 9.9, 5.4), th.PLINTH, 0.2)
        block(s, (x, 0.9, 0), (2.5, 4.9, 3.7), 0xA9A2BE, 0.16)
        block(s, (x, 5.8, 0), (2.9, 0.5, 4.1), GOLD, 0.1)
        for z, tall in ((-1.15, 3.0), (0.05, 4.6), (1.2, 2.6)):  # a crest of three blades, hooked outwards
            chain_of(s, [[(x + a * w + q * lean, 6.25 + tall * t, z + b * d) for a in (-1, 1) for b in (-1, 1)] for w, d, t, lean in ((0.95, 0.42, 0, 0), (0.72, 0.4, 0.45, -0.12), (0.4, 0.26, 0.8, 0.3), (0.03, 0.03, 1, 1.0))],
                     (0xA9A2BE, th.STONE_PALE, GOLD if z == 0.05 else th.STONE_PALE))
    for yaw in (0, 180):
        th.tablet(one := Shape(), [(-1.5, 0.95), (-1.9, 3.2), (0, 4.9), (1.9, 3.2), (1.5, 0.95), (0, 0.35)][::-1], 1.5, 0.45, GOLD, 0.1)
        th.tablet(one, [(-1.15, 1.2), (-1.5, 3.05), (0, 4.4), (1.5, 3.05), (1.15, 1.2), (0, 0.75)][::-1], 1.95, 0.1, INDIGO, 0.04)
        one.add(star(1.15, (GOLD, shade(GOLD, 1.2)), 8, 0.36, 0.2, flat=False), (0, 2.5, 2.04))
        put(s, one, (0, 0, 0), yaw)
    return s


def three_blades():
    """The Muster's stone: three blades that lean together over a dark heart, on a foot of steps that is itself high ground."""
    s = Shape()
    ring = lambda r, y, turn_=22.5: [(math.sin(math.radians(k * 45 + turn_)) * r, y, math.cos(math.radians(k * 45 + turn_)) * r) for k in range(8)]  # noqa: E731
    for r, low, high, c in ((11.2, -9, 0.9, th.PLINTH), (9.0, 0.5, 1.8, 0x9A93B2), (6.9, 1.5, 2.7, th.STONE_PALE)):
        s.hull(ring(r, low) + ring(r, high - 0.22) + ring(r - 0.2, high), c)
    s.hull(ring(7.02, 1.98) + ring(7.02, 2.2), GOLD)
    s.hull(ring(2.6, 2.6, 0) + ring(1.9, 14, 0) + ring(0.1, 25, 0), 0x2B2550)
    for k in range(3):
        one = Shape()
        path = ((4.5, 2.6, 2.3, 1.5), (5.3, 9, 2.1, 1.35), (4.6, 17, 1.6, 1.05), (2.9, 26, 1.0, 0.75), (0.9, 35, 0.1, 0.1))  # out from the middle, height, half its width, half its depth
        cuts = [[(-w, y, z), (w, y, z), (0, y, z + d * 1.5), (0, y, z - d)] for z, y, w, d in path]  # an edge outside and in
        chain_of(one, cuts, (0xA9A2BE, th.STONE_PALE, shade(th.STONE_PALE, 0.95), GOLD))
        for y, z, w in ((8.4, 5.25, 2.2), (17.4, 4.5, 1.65)):
            one.hull([(x, y + h, z + q) for h in (0, 0.7) for x, q in ((-w - 0.12, 0), (w + 0.12, 0), (0, 2.25 * w / 2.2), (0, -1.6 * w / 2.2))], GOLD)
        put(s, one, (0, 0, 0), k * 120)
    for k in range(8):  # shields on the foot
        th.tablet(one := Shape(), [(-1.1, -0.1), (1.1, -0.1), (1.1, -0.95), (0, -1.5), (-1.1, -0.95)][::-1], 0, 0.14, INDIGO, 0.05)
        a = math.radians(k * 45)
        put(s, one, (math.sin(a) * 11.2 * math.cos(math.pi / 8), 0.75, math.cos(a) * 11.2 * math.cos(math.pi / 8)), k * 45)
    return s


def watch_rib(s, x=0.0, y=0.0):
    """One rib of the watch over the chasm. +Z looks at the city; it leans out over the drop and its tip turns up."""
    path = ((0.2, -13, 1.9, 2.6), (0.2, 1.4, 1.9, 2.6), (0.5, 9, 1.5, 2.0), (-0.4, 17, 1.2, 1.6), (-2.8, 24.5, 0.8, 1.1), (-3.6, 30, 0.1, 0.12))
    chain_of(s, [[(x + a * w, y + h, z + b * d) for a in (-1, 1) for b in (-1, 1)] for z, h, w, d in path], (th.PLINTH, 0xA9A2BE, th.STONE_PALE, th.STONE_PALE, GOLD))
    block(s, (x, y - 13, 0.2), (5.0, 13.9, 6.4), th.PLINTH, 0.22)
    for h, w, d, z in ((1.3, 4.1, 5.5, 0.2), (12.4, 3.2, 4.2, 0.1)):
        block(s, (x, y + h, z), (w, 0.6, d), GOLD, 0.12)


def watch(span, rise, last=False):
    """A bay: its rib, a pointed arch to the next one, which stands `rise` higher, and a breast wall below."""
    s = Shape()
    watch_rib(s)
    if last:
        watch_rib(s, span, rise)
    top = lambda t: 12.8 + rise * t + 7.6 * (1 - abs(2 * t - 1) ** 1.7)  # noqa: E731
    ts = np.linspace(0, 1, 9)
    for a, b in zip(ts, ts[1:]):
        s.hull([(span * t, top(t) + h, z) for t in (a, b) for h in (0, 1.5) for z in (-0.9, 0.9)], th.STONE_PALE)
        for q in (-1, 1):
            s.hull([(span * t, top(t) + h, q * 0.9 + e) for t in (a, b) for h in (0.5, 0.85) for e in (-0.1, 0.1)], GOLD)
    s.hull([(span / 2 + x, max(top(0.5), top(0.5)) + h, 0) for x, h in ((-0.9, 1), (0.9, 1), (0, 6.6))] + [(span / 2, top(0.5) + 1.4, z) for z in (-0.8, 0.8)], GOLD)
    for a, b in ((0.0, 0.5), (0.5, 1.0)):  # the breast wall steps once with the slope
        y, one = rise * (a + b) / 2, Shape()
        long = span / 2
        one.hull([(x, h, z) for x in (-long / 2, long / 2) for h, d in ((-11, 1.7), (0.4, 1.7), (0.8, 1.3)) for z in (-d, d)], th.PLINTH)
        capping(faced(one, long, (0.8, 3.0), 1.0, 0x9A93B2), long, 3.0, 1.35)
        put(s, one, (span * (a + b) / 2, y, 0))
    return s


def round_the_hill(radius, angle):
    """A place on the second level and the yaw that looks from it at the city."""
    p = hill.spot(hill.HILL, radius, angle)
    return p, math.degrees(math.atan2(*(p - hill.HILL)))


BATTLE_WALLS = [(364, 42.8), (364, 47.3), (364, 51.8), (364, 56.3), (332, 45.6), (332, 56.6), (415, 57.0), (303, -25), (303, -34), (303, -43), (303, -52)]  # (radius, angle)
WARDENS = [(416, 53.6), (416, 60.0), (303, -20.5), (303, -29.5), (303, -38.5), (303, -47.5)]
STONE_AT, WATCH_AT = (337, 51), (306, 46.2, 3.3, 4)  # the three blades; the watch: radius, first rib, degrees to the next, bays


def muster(kit):
    kit.mesh("WU_BATTLE_WALL", battle_wall())
    for kind in ("SWORD", "SHIELD"):
        kit.mesh(f"WU_WARDEN_{kind}", th.settle_(warden(kind)))
    kit.mesh("WU_THREE_BLADES", three_blades())

    def level(p, yaw, half, deep=1.5):
        """The ground under a long piece: just over its middle, so it never drowns at the high end."""
        a = math.radians(yaw)
        y = [ground(p[0] + math.cos(a) * u + math.sin(a) * v, p[1] - math.sin(a) * u + math.cos(a) * v) for u in (-half, 0, half) for v in (-deep, deep)]
        return max(np.mean(y), max(y) - 0.9)
    for name, spots, half in (("WU_BATTLE_WALL", BATTLE_WALLS, 7), ("WU_WARDEN_{}", WARDENS, 2)):
        for i, (radius, angle) in enumerate(spots):
            p, yaw = round_the_hill(radius, angle)
            kit.place(name.format(("SWORD", "SHIELD")[i % 2]), *p, yaw, y=round(level(p, yaw, half), 2))
    p, yaw = round_the_hill(*STONE_AT)
    kit.place("WU_THREE_BLADES", *p, yaw, y=round(level(p, yaw, 8, 8), 2))
    radius, first, step, bays = WATCH_AT
    ribs = [round_the_hill(radius, first + step * k)[0] for k in range(bays + 1)]
    tall = [ground(*q) for q in ribs]
    for k, (a, b) in enumerate(zip(ribs, ribs[1:])):
        way = b - a
        yaw = math.degrees(math.atan2(-way[1], way[0]))  # +X runs to the next rib
        turned_ = 1 if np.array((math.sin(math.radians(yaw)), math.cos(math.radians(yaw)))) @ (a - hill.HILL) > 0 else -1
        span, rise = float(np.hypot(*way)), tall[k + 1] - tall[k]
        if turned_ < 0:  # start from the other rib, so +Z looks at the city
            a, yaw, rise = b, yaw + 180, -rise
        kit.mesh(f"WU_WATCH_{k + 1}", watch(span, rise, last=k == (bays - 1 if turned_ > 0 else 0)))
        kit.place(f"WU_WATCH_{k + 1}", *a, yaw, y=round(tall[k] if turned_ > 0 else tall[k + 1], 2))


def end_hung(k):
    """The other side wall for a row's end: a great hanging between tall windows. Drawn as homes.end_wall() is."""
    s, g, v = Shape(), Shape(), Shape()
    e = (F - B) / 2 - 0.05
    holes = [th.window(s, g, v, x, 3.0, 2.3, 4.6, 0, k, 1.0, box=False) for x in (-6.7, 6.7)]
    th.stones(s, (-e + 0.9, e - 0.9), (0, homes.GROUND - 0.7), 0, k["wall_stone"], holes=holes)
    for side in (-1, 1):
        th.quoins(s, side * e, (0, homes.GROUND - 0.7), 0, k["corner"], side)
    th.course(s, -e, e, homes.GROUND - 0.7, 0.75, 0, 0.45, k["stone"])
    for x in (-6.7, 6.7):
        th.window(s, g, v, x, homes.GROUND + 2.7, 2.3, 4.4, 0.06, k)
    th.course(s, -e, e, -1.1, 1.1, 0.1, 0.3, th.PLINTH, 3.4)
    th.stones(s, (-e, e), (-9.5, -1.1), 0.1, shade(th.PLINTH, 0.8), 1.7, 3.6)
    put(s, cloth(Shape(), 6.4, 13.0, 0.5), (0, homes.GROUND + 8.2, 0))
    for x in (-2.6, 2.6):
        block(s, (x, homes.GROUND + 7.9, 0.4), (0.4, 0.5, 0.9), GOLD, 0.05)
    return s, g, v


# ---------------------------------------------------------------- inside the halls: x from -18.6 to 18.6, z from -10.5 to 8.7
def globe(s, at, r=1.5):
    """The known world, and a good deal of guessing."""
    turned(s, at, [(1.1, 0), (1.15, 0.2), (0.4, 0.5), (0.25, 1.3)], OAK_DARK, 12)
    c = np.array(at) + (0, 1.5 + r, 0)
    for i in range(16):
        for j in range(8):
            a0, a1, t0, t1 = (i * math.pi / 8, (i + 1) * math.pi / 8, -math.pi / 2 + j * math.pi / 8, -math.pi / 2 + (j + 1) * math.pi / 8)
            land = math.sin(i * 0.9 + j * 1.7) + math.cos(i * 0.6 - j * 1.1) > 0.35
            s.poly([c + np.array((math.sin(a) * math.cos(t), math.sin(t), math.cos(a) * math.cos(t))) * r for a, t in ((a0, t0), (a1, t0), (a1, t1), (a0, t1))], [(0, 1, 2, 3)], tone(0x8E8A54 if land else 0x3F6F8A, 0.06))
    ring = [c + np.array((math.sin(t) * (r + 0.2), math.cos(t) * (r + 0.2), 0)) for t in np.linspace(0, 2 * math.pi, 21)]
    for a, b in zip(ring, ring[1:]):
        th.pole(s, a, b, 0.07, BRASS, 4)
    return s


def round_shield_wall(s, z=-10.4):
    for k, x in enumerate((-6.4, -3.2, 3.2, 6.4)):
        put(s, shield(Shape(), (0, 0, 0), field=(0x7B3F4E, 0x3F7F86, 0x4B467F, 0x5E8450)[k]), (x, 8.2, z + 0.25))
        put(s, sword(Shape()) if k % 2 else axe(Shape()), (x + 1.6, 7.0, z + 0.3), 0, 0, 0)


def guild_room(name, k, draw_):
    """What all six halls share stands along the walls; the middle is the guild's own."""
    s, body, g, fire = Shape(), Shape(), Shape(), Shape()
    one, two, three, four = Shape(), Shape(), Shape(), Shape()
    homes.hearth(one, two, three, four, 0, 0, k)
    for a, b in ((s, one), (body, two), (g, three), (fire, four)):
        put(a, b, (-18.7, 0, -0.6), 90)
    put(s, counter(10.0), (12.6, 0, -4.4), -90)  # somebody will sit here one day
    chair(s, (15.6, 0, -4.4), -90, cover=0x7B3F4E)
    candle(s, g, (12.6, 2.9, -7.6)), book(s, (12.6, 2.92, -3.0), (0.9, 0.2, 1.2), 0x7B3F4E)
    shelves(s, (17.9, 0, -8.2), 4.2, 8.4, 1.2, -90), shelves(s, (17.9, 0, 0.4), 4.2, 8.4, 1.2, -90)
    put(s, notice_board(), (13.8, 0.6, 6.6), -152, k=0.86)
    chest(s, (-16.6, 0, 6.8), 90), stool(s, (-14.6, 0, 3.2)), stool(s, (-15.0, 0, -4.4))
    rug(s, (0, 0.07, 1.6), 8.6, 12.0, (0x4B467F, 0x7B3F4E, 0xC79C54))
    for x, y, z in ((-9.6, 9.6, 2.4), (9.0, 9.4, 3.0), (0, 10.0, -4.4)):
        lantern(s, g, (x, y, z), 1.25), chain(s, (x, y - 0.1, z), (x, ROOM - 0.7, z), 0.26)
    th.surround(s, -7.0, 0, 4.4, 6.6, 1.2, -10.56, OAK_DARK, BRASS, 0.5, 0.34, course_=9)  # the way to the rooms behind
    for q in range(4):
        th.slip(s, -9.2 + 1.1 * q + 0.03, -8.1 + 1.1 * q - 0.03, 0.05, 6.6, -10.55, 0.14, tone(0x6B3F52, 0.06), 0.05)
    put(s, cloth(Shape(), 4.2, 7.4, 0, draw_, 0.62), (-13.4, 11.4, -10.5))  # the guild's own colours
    if name == "COUNCIL":
        for x in (-4.2, 0, 4.2):
            table(s, (x, 0, 0.6), 4.2, 3.0)
        for x in (-4.6, -1.6, 1.6, 4.6):
            chair(s, (x, 0, 3.4), 180, cover=0x4B467F), chair(s, (x, 0, -2.2), 0, cover=0x4B467F)
        chair(s, (-7.6, 0, 0.6), 90, cover=0x7B3F4E)
        for x in (-4.4, 0.2, 4.0):
            candle(s, g, (x, 2.2, 0.6))
        for x in (-2.4, 2.2):
            book(s, (x, 2.24, 0.9), (0.9, 0.16, 1.2), (0x3F7F86, 0x7B3F4E)[x > 0])
        draw_scales(one := Shape(), 0.0)  # the scales on the wall behind, between two of the city's hangings
        put(s, one, (3.6, 7.6, -10.5), k=0.9)
        for x in (-1.6, 8.8):
            put(s, cloth(Shape(), 3.6, 7.0, 0), (x, 11.4, -10.5))
    elif name == "EXPLORERS":
        table(s, (0, 0, 0.4), 6.4, 4.2)
        th.tablet(one := Shape(), [(-2.7, -1.6), (2.7, -1.7), (2.8, 1.6), (-2.6, 1.7)], 0, 0.05, 0xE2D3A8, 0.03)
        for a, b in (((-1.8, -0.6), (0.2, 0.7)), ((0.2, 0.7), (1.7, -0.3))):
            th.pole(one, (*a, 0.07), (*b, 0.07), 0.05, 0x9C4A5E, 4)
        put(s, one, (0, 2.24, 0.4), 0, -90)
        globe(s, (-6.6, 0, 4.6)), candle(s, g, (2.6, 2.24, -1.0)), book(s, (-2.4, 2.3, 1.4), (1.0, 0.24, 1.3), 0x3F7F86)
        for x, z, yaw in ((-1.6, 3.4, 180), (1.6, 3.4, 172), (0, -2.6, 0)):
            chair(s, (x, 0, z), yaw)
        shelves(s, (1.4, 0, -9.9), 8.0, 8.4, 1.2, 0)
    elif name == "MERCHANTS":
        put(s, counter(8.0), (-0.6, 0, -4.2), 0)
        chair(s, (-0.6, 0, -7.2), 0, cover=0x7B3F4E)
        for x, yaw in ((-4.0, 14), (3.2, -10)):
            chest(s, (x, 0, 3.4), yaw)
        barrel(s, (6.4, 0, -8.6)), barrel(s, (4.4, 0, -9.0), 0.85), barrel(s, (6.0, 0, -6.4), 0.8)
        for x in (-2.6, -1.8, 1.4):  # coins, in stacks
            for q in range(4):
                turned(s, (x, 2.92 + 0.12 * q, -4.0 + 0.1 * (q % 2)), [(0.3, 0), (0.3, 0.1)], 0xD8A93F, 10)
        candle(s, g, (2.4, 2.92, -4.4))
    elif name == "LIBRARY":
        for x in (-2.6, 2.6, 7.2):
            shelves(s, (x, 0, -9.9), 4.4, 10.4, 1.2, 0)
        for z in (-1.4, 3.6):
            table(s, (0, 0, z), 7.4, 2.4), candle(s, g, (0.3, 2.24, z))
            for x in (-2.4, 2.4):
                chair(s, (x, 0, z - 2.3), 0, cover=0x4B467F), chair(s, (x, 0, z + 2.3), 180, cover=0x4B467F)
                book(s, (x, 2.24, z - 0.2), (1.0, 0.2, 1.3), (0x3F7F86, 0x7B3F4E)[x > 0])
    elif name == "MAGES":
        for x in (-1.0, 4.4):
            shelves(s, (x, 0, -9.9), 5.0, 9.6, 1.2, 0)
        table(s, (-0.6, 0, 1.2), 4.4, 2.6)
        for q in range(7):  # books that put themselves back
            a = q * 0.9
            put(s, book(Shape(), (0, 0, 0), (1.0, 0.24, 1.3), (0x7B3F4E, 0x3F7F86, 0x4B467F, 0x9C7A3A)[q % 4]), (-0.6 + math.sin(a) * 3.6, 4.0 + 0.55 * q, 0.6 + math.cos(a) * 3.2), 50 * q, 14, 20 * (q % 3) - 20)
        candle(s, g, (0.8, 2.24, 1.2)), stool(s, (-0.6, 0, 4.0))
        turned(g, (-0.8, 3.2, 1.0), [(0.03, 0), (0.42, 0.6), (0.03, 1.4)], th.SOFT, 6)
    else:
        for z in (-0.6, 3.4):
            table(s, (0, 0, z), 7.0, 2.4)
        for x in (-2.4, 0, 2.4):
            stool(s, (x, 0, 5.4)), stool(s, (x, 0, -2.6)), stool(s, (x, 0, 1.4))
        candle(s, g, (-1.6, 2.24, -0.6)), candle(s, g, (1.8, 2.24, 3.4))
        round_shield_wall(s)
        barrel(s, (6.6, 0, -8.8)), barrel(s, (4.6, 0, -9.2), 0.9)
    return s, body, g, fire


# ---------------------------------------------------------------- the houses that stand open
GATE = (9.0, 6.2, 2.4)  # the front gate: width, spring and rise of its arch
BACK_GATE = (9.2, 8.0)  # the house narrows towards the back, and a lot may be 3% under the drawn width: still over 8 studs
WALL, CEILING = 0.8, GROUND - 0.75
IRON_DARK, PARCHMENT, IVORY = 0x34323E, 0xE2D3A8, 0xDDD3BE
OPEN = {1: "MAPS", 5: "TROPHIES", 9: "COUNTING", 11: "SALON"}  # which of the noble houses, in the order main() builds them
GATES_BACK = {SMALL: -7.4, LARGE: -9.8}  # the middle of the back gate: off to one side, so nobody shoots through the whole house


def solid(p, x, y, z, color=OAK_DARK):
    """A plain convex block players bump into, a little inside what is drawn round it."""
    return p.hull([(a, b, c) for a in x for b in y for c in z], color)


def house_walls(wide):
    """The footing and the walls left and right of the gates: every open house of one width shares them."""
    foot, sides, h, back = Shape(), (Shape(), Shape()), wide / 2 - 0.5, GATES_BACK[wide]
    solid(foot, (-h - 0.15, h + 0.15), (-22, 0.0), (B - 0.15, F + 0.15), 0x2B2A3C)
    solid(foot, (-9.6, 9.6), (-22, -0.02), (F, F + 4.7), th.PLINTH)
    for s, e in zip(sides, (-1, 1)):
        g, b = e * GATE[0] / 2, back + e * BACK_GATE[0] / 2
        for x, z in (((e * h, e * (h - WALL)), (B, F)), ((e * h, g), (F - WALL, F)), ((e * h, b), (B, B + WALL))):
            solid(s, x, (0, GROUND - 0.02), z, 0x9A93B2)
        if wide == SMALL:  # the front halves of the two towers of the one narrow house that opens
            c, r = (e * (h - 4.4), F - 2.4), 4.9 * math.cos(math.pi / 12) - 0.1
            t = np.linspace(-1, 1, 7) * math.acos(2.2 / r)
            s.hull([(c[0] + math.sin(a) * r, y, c[1] + math.cos(a) * r) for a in t for y in (-22, GROUND - 0.02)], 0x9A93B2)
    th.taper([foot, *sides], F, B, 0.06)
    return foot, *sides


def open_floor(h, xs):
    """A ground floor with a gate at the front and one at the back. Its solid walls are house_walls(); here is what shows, and the wall over the gates."""
    s, g, k, e, top = h.skin, h.glow, h.look, h.half, h.y[1]
    bx = GATES_BACK[h.wide]
    h.open, h.foot, w, (bw, bh) = True, Shape(), GATE[0], BACK_GATE
    th.course(s, -e - 0.15, e + 0.15, -1.1, 1.1, F + 0.14, 0.3, th.PLINTH, 3.4)
    th.stones(s, (-e, e), (-6.5, -1.1), F + 0.14, shade(th.PLINTH, 0.8), 1.8, 3.6)
    high = GATE[1] + GATE[2]
    h.core((-w / 2, w / 2), (high, top), (F - WALL, F), k["wall_stone"])
    h.core((bx - bw / 2, bx + bw / 2), (bh, top), (B, B + WALL), k["wall_stone"])
    line = arch_line(w / 2, GATE[1], GATE[2], 3, 0.5)
    for (a, b), (c, d) in zip(line, line[1:]):
        h.body.hull([(x, y, z) for x, y in ((a, b), (c, d), (a, high + 0.05), (c, high + 0.05)) for z in (F - WALL, F)], k["wall_stone"])
    holes = [th.window(s, g, h.green, x, 3.0, 3.0, 4.6, F, k, 1.5, (2, 2), box=abs(x) > 15) for x in xs]
    th.surround(s, 0, 0, w, GATE[1], GATE[2], F, k["stone"], k["key"], 0.8, 0.5, course_=1.3)
    holes.append((-w / 2 - 0.3, w / 2 + 0.3, -1, GATE[1] + 0.2))
    for i in range(4):  # the stones follow the arch
        a, b = i / 4, (i + 1) / 4
        holes.append((-w / 2 * (1 - a ** 2.2) - 0.35, w / 2 * (1 - a ** 2.2) + 0.35, GATE[1] + GATE[2] * a, GATE[1] + GATE[2] * b + 0.3))
    th.stones(s, (-e + 0.95, e - 0.95), (0, top - 0.7), F, k["wall_stone"], holes=holes)
    for side in (-1, 1):
        th.quoins(s, side * e, (0, top - 0.7), F, k["corner"], side)
    h.sides(0, top, back=False)
    th.stones(one := Shape(), (-e + 0.1, e - 0.1), (0, top - 0.1), 0, k["wall_stone"], 1.5, 3.4, holes=[(-bx - bw / 2 - 0.3, -bx + bw / 2 + 0.3, -1, bh + 0.3)])
    th.surround(one, -bx, 0, bw, bh, 0, 0, k["stone"], k["key"], 0.7, 0.42, course_=2.6)
    th.hood(one, -bx, bh + 1.3, 0.2, bw + 2.4, k, 1.7)
    put(s, one, (0, 0, B), 180)
    portico(h, 18.0)
    chamber(h, xs, bx)


def chamber(h, xs, bx):
    """Its one room from inside: a floor in two stones, panels to the height of a hand, pale plaster, and a ceiling in coffers."""
    k, i, g, a = h.look, h.room, h.inner_glow, h.half - WALL
    z0, z1, deep, lime = B + WALL, F - WALL, (F - B) / 2 - WALL, 0xCFC8D6
    flat = lambda x, y, z, c, up=True: i.poly([(x[0], y, z[1]), (x[1], y, z[1]), (x[1], y, z[0]), (x[0], y, z[0])], [(0, 1, 2, 3) if up else (3, 2, 1, 0)], c)  # noqa: E731
    n, m = round(2 * a / 2.8), 7
    for p in range(n):
        for q in range(m):
            flat((-a + 2 * a * p / n, -a + 2 * a * (p + 1) / n), 0.05, (z0 + (z1 - z0) * q / m, z0 + (z1 - z0) * (q + 1) / m), tone((0x8D86A2, 0x5E5876)[(p + q) % 2], 0.05))
    flat((-GATE[0] / 2, GATE[0] / 2), 0.05, (z1, F), th.STONE_PALE), flat((bx - BACK_GATE[0] / 2, bx + BACK_GATE[0] / 2), 0.05, (B, z0), th.STONE_PALE)
    flat((-a, a), CEILING, (z0, z1), 0x4B466E, up=False)
    for q in range(4):
        z = z0 + (z1 - z0) * (q + 0.5) / 4
        i.hull([(x, y, z + d) for x in (-a, a) for y, w in ((CEILING - 0.75, 0.22), (CEILING - 0.5, 0.34), (CEILING + 0.05, 0.34)) for d in (-w, w)], tone(OAK_DARK))
    for q in range(5):
        x = -a + 2 * a * (q + 0.5) / 5
        i.hull([(x + d, y, z) for z in (z0, z1) for y, w in ((CEILING - 0.52, 0.2), (CEILING + 0.05, 0.3)) for d in (-w, w)], tone(OAK_DARK))
    for yaw, at, long, gaps, glazed in ((0, (0, 0, z0), a, [(bx, BACK_GATE[0], BACK_GATE[1])], ()), (90, (-a, 0, (z0 + z1) / 2), deep, (), ()), (-90, (a, 0, (z0 + z1) / 2), deep, (), ()),
                                        (180, (0, 0, z1), a, [(0, GATE[0], GATE[1] + GATE[2])], xs)):
        one, lit = Shape(), Shape()
        for x0, x1 in ([(-long, gaps[0][0] - gaps[0][1] / 2), (gaps[0][0] + gaps[0][1] / 2, long)] if gaps else [(-long, long)]):
            th.plaster(one, (x0, x1), (3.3, CEILING - 0.6), 0.0, lime, 4.4)
            th.slip(one, x0, x1, 0.0, 3.3, 0, 0.1, shade(k["trim"], 1.5), 0.04)
            th.slip(one, x0, x1, 0.0, 0.6, 0.1, 0.14, OAK_DARK, 0.05), th.slip(one, x0, x1, 3.1, 3.4, 0.1, 0.16, OAK_DARK, 0.06)
            th.slip(one, x0, x1, CEILING - 0.62, CEILING, 0, 0.3, OAK_DARK, 0.1), th.slip(one, x0, x1, CEILING - 0.86, CEILING - 0.7, 0, 0.12, BRASS, 0.04)
            count = max(1, round((x1 - x0) / 2.9))
            for q in range(count):
                u0, u1 = x0 + (x1 - x0) * q / count, x0 + (x1 - x0) * (q + 1) / count
                th.slip(one, u0 + 0.25, u1 - 0.25, 0.85, 2.9, 0.1, 0.12, tone(0x5A4E86, 0.06), 0.09)
        for x, w, up in gaps:
            th.plaster(one, (x - w / 2, x + w / 2), (up, CEILING - 0.6), 0.0, lime, 4.4)
            th.surround(one, x, 0, w, up, 0, 0, OAK_DARK, BRASS, 0.42, 0.3, course_=9)
        for x in glazed:
            th.glass(lit, -x, 3.4, 3.0, 4.4, 1.0, 0.14, th.DIM, (2, 2))
            th.surround(one, -x, 3.4, 3.0, 4.4, 1.0, 0, OAK_DARK, BRASS, 0.36, 0.26, course_=9)
            th.bars(one, -x, 3.4, 3.0, 4.4, 1.0, 0.16, OAK_DARK, (2, 2))
        put(i, one, at, yaw)
        put(g, lit, at, yaw)
    for side in (-1, 1):  # the leaves of both gates, folded back against the wall
        w = GATE[0] / 2 - 0.12
        edge = [(0, 0.12), (w, 0.12), (w, GATE[1] + GATE[2] - 0.2), (w * 0.62, GATE[1] + GATE[2] * 0.72), (w * 0.24, GATE[1] + GATE[2] * 0.36), (0, GATE[1] - 0.1)]
        leaf(i, edge, (side * (GATE[0] / 2 + 0.46), 0, z1 - 0.5), side, w)
        w = BACK_GATE[0] / 2 - 0.12
        leaf(i, [(0, 0.12), (w, 0.12), (w, BACK_GATE[1] - 0.1), (0, BACK_GATE[1] - 0.1)], (bx + side * (BACK_GATE[0] / 2 + 0.46), 0, z0 + 0.4), side, w)


def leaf(s, edge, at, side, w):
    """Half a gate, seen from the room: hinged at u = 0 and swung away to `side`."""
    pts = [(side * x, y) for x, y in edge]
    for turn_ in (0, 180):
        th.tablet(one := Shape(), ([(x, y) for x, y in pts] if (side > 0) == (turn_ == 0) else pts[::-1]) if turn_ == 0 else [(-x, y) for x, y in (pts if side > 0 else pts[::-1])], 0, 0.14, 0x3F3580, 0.05)
        for y in (1.1, 3.4, 5.5):
            a, b = sorted((side * 0.1, side * (w - 0.7)))
            a, b = (a, b) if turn_ == 0 else (-b, -a)
            th.slip(one, a, b, y, y + 0.3, 0.14, 0.06, BRASS, 0.03)
        a, b = sorted((side * (w - 0.55), side * (w - 0.3)))
        a, b = (a, b) if turn_ == 0 else (-b, -a)
        th.slip(one, a, b, 2.4, 3.9, 0.14, 0.12, GOLD, 0.04)
        put(s, one, at, turn_)
    return s


def back_steps(n):
    """Behind an open house: a landing before the back gate and a flight of n steps each way along the lane. The ground takes the lowest ones."""
    s, w, z0, z1 = Shape(), BACK_GATE[0] / 2 + 0.1, -0.05, -3.0
    solid(s, (-w, w), (-12, 0.03), (z0, z1), th.STONE_PALE)
    solid(s, (-w - 0.1, w + 0.1), (-12, 0.5), (z1, z1 - 0.4), 0xA9A2BE)
    solid(s, (-w - 0.1, w + 0.1), (0.26, 0.38), (z1 + 0.05, z1 - 0.45), GOLD)
    rise = 0.62
    for e in (-1, 1):
        for k in range(n):
            solid(s, (e * (w + k), e * (w + k + 1.0)), (-12, -(k + 1) * rise), (z0, z1), tone(th.STONE_PALE, 0.05))
        s.hull([(e * x, y, z) for x, y in ((w, -12), (w, 0.5), (w + n, -12), (w + n, 0.5 - n * rise)) for z in (z1, z1 - 0.4)], 0xA9A2BE)
        block(s, (e * (w + 0.0), -12, z1 - 0.2), (0.9, 13.3, 0.7), 0xA9A2BE, 0.12), block(s, (e * (w + 0.0), 1.3, z1 - 0.2), (1.05, 0.3, 0.8), GOLD, 0.1)
    return s


# What the four rooms share. Each room gives (what is drawn, the plain solids in it, where its lamps hang, where goods may stand).
def armour(s, at, yaw=0, tint=0x7E8798, tall=1.0):
    """A suit on a stand, sized to its owner: a player."""
    one = Shape()
    turned(one, (0, 0, 0), [(0.8, 0), (0.8, 0.16), (0.3, 0.3), (0.12, 0.45), (0.12, 1.2)], OAK_DARK, 10)
    for x in (-0.32, 0.32):  # greaves
        turned(one, (x, 0.3, 0.02), [(0.24, 0), (0.2, 0.5), (0.27, 0.95), (0.2, 1.1), (0.28, 1.7), (0.24, 1.9)], lambda i, k: shade(tint, 1.15 if k % 2 else 0.92), 8)
        block(one, (x, 0.3, 0.2), (0.4, 0.22, 0.72), tint, 0.07), block(one, (x, 1.25, 0.24), (0.34, 0.3, 0.16), BRASS, 0.05)
    stack(one, (0, 2.0, 0), [(0, 1.15, 0.8, 0.2), (0.55, 0.9, 0.66, 0.2), (0.75, 1.0, 0.72, 0.2), (1.6, 1.42, 0.94, 0.26), (1.95, 0.7, 0.6, 0.18)], tint)
    for q in range(5):  # the skirt of plates
        block(one, (-0.52 + 0.26 * q, 1.72, 0.36 - 0.04 * abs(q - 2)), (0.24, 0.5, 0.1), shade(tint, 0.85), 0.03)
    block(one, (0, 2.56, 0.02), (1.0, 0.14, 0.76), BRASS, 0.04)
    one.hull([(0, 3.7, 0.46), (-0.2, 3.1, 0.46), (0.2, 3.1, 0.46), (0, 2.75, 0.44), (0, 3.2, 0.58)], GOLD)
    for x in (-1, 1):
        for j in range(3):
            turned(one, (x * (0.86 + 0.05 * j), 3.42 - 0.26 * j, 0), [(0.4 - 0.04 * j, 0), (0.42 - 0.04 * j, 0.12), (0.1, 0.34)], shade(tint, 1.1 - 0.1 * j), 8)
        bar(one, [(x * 0.95, 3.3, 0), (x * 1.05, 2.6, 0.1), (x * 0.8, 1.95, 0.35)], [0.17, 0.2, 0.15], shade(tint, 0.95), 6)
    helmet(one, (0, 3.95, 0), 0, tint)
    return put(s, one, at, yaw, k=tall)


def rolls(s, at, long, count, yaw=0, r=0.13):
    """Rolled charts in a small heap, each with its ribbon."""
    one = Shape()
    for q in range(count):
        row = 0 if q < (count + 1) // 2 else 1
        z = (q - (0 if row == 0 else (count + 1) // 2)) * r * 2.05 + row * r
        turned(one, (-long / 2 + 0.12 * (q % 3), r + row * r * 1.75, z), [(r, 0), (r, long * 0.5), (r * 1.08, long * 0.5), (r * 1.08, long * 0.56), (r, long * 0.56), (r, long), (r * 0.5, long)], lambda i, _: 0x9C3F52 if i == 2 else PARCHMENT, 8, roll=-90)
    return put(s, one, at, yaw)


def ledgers(s, p, at, wide, high, yaw=0, rows=5, colors=(0x7B3F4E, 0x4B467F, 0x6E5432, 0x3E4250), seed=0):
    """A wall of books on shelves of their own: account books, all of one make."""
    one, q, deep = Shape(), np.random.default_rng(seed), 1.1
    one.hull([(x, y, z) for x in (-wide / 2, wide / 2) for y in (0, high) for z in (-deep / 2, -deep / 2 + 0.12)], shade(OAK_DARK, 0.7))
    bays = max(1, round(wide / 3.2))
    for k in range(bays + 1):
        x = -wide / 2 + k * wide / bays
        block(one, (x, 0, 0), (0.26, high, deep), OAK_DARK, 0.05), block(one, (x, high - 1.0, deep / 2), (0.34, 0.5, 0.14), BRASS, 0.04)
    block(one, (0, high, 0), (wide + 0.5, 0.35, deep + 0.4), OAK_DARK, 0.1), block(one, (0, 0, 0.05), (wide + 0.1, 0.5, deep + 0.1), OAK_DARK, 0.08)
    step = (high - 0.6) / rows
    for j in range(rows):
        y = 0.5 + j * step
        block(one, (0, y - 0.1, 0), (wide - 0.1, 0.14, deep - 0.05), OAK, 0.03)
        for k in range(bays):
            x, end = -wide / 2 + k * wide / bays + 0.2, -wide / 2 + (k + 1) * wide / bays - 0.2
            while x < end - 0.3:
                if q.random() < 0.08:
                    x += q.uniform(0.3, 0.7)
                    continue
                w, t, c = q.uniform(0.28, 0.5), step * q.uniform(0.62, 0.8), tone(colors[int(q.integers(len(colors)))], 0.12)
                one.hull([(a, b, z) for a in (x, x + w - 0.03) for b in (y + 0.04, y + 0.04 + t) for z in (-0.4, 0.3)] + [(x + w / 2, b, 0.36) for b in (y + 0.04, y + 0.04 + t)], c)
                if q.random() < 0.22:
                    one.hull([(a, b, z) for a in (x, x + w - 0.03) for b in (y + t * 0.7, y + t * 0.78) for z in (0.2, 0.37)], BRASS)
                x += w
    solid(box := Shape(), (-wide / 2 + 0.1, wide / 2 - 0.1), (0.05, high - 0.05), (-deep / 2 + 0.02, -deep / 2 + 0.1))
    put(p, box, at, yaw)
    solid(box := Shape(), (-wide / 2 + 0.1, wide / 2 - 0.1), (0.05, 0.45), (-deep / 2 + 0.1, deep / 2))
    put(p, box, at, yaw)
    return put(s, one, at, yaw)


def cabinet(s, p, at, wide, yaw=0, rows=4, cols=3, high=2.9, deep=2.2, open_=None, color=OAK):
    """A chest of shallow drawers with a stone top to lay things on. open_ is the (row, column) of one left open."""
    one = Shape()
    block(one, (0, 0.3, -0.05), (wide - 0.1, high - 0.6, deep - 0.3), OAK_DARK, 0.05), block(one, (0, 0, 0), (wide - 0.3, 0.32, deep - 0.5), th.PLINTH, 0.05)
    block(one, (0, high - 0.32, 0), (wide + 0.3, 0.32, deep + 0.2), th.STONE_PALE, 0.1)
    w, t = (wide - 0.3) / cols, (high - 0.75) / rows
    for j in range(rows):
        for k in range(cols):
            x, y, out = -wide / 2 + 0.15 + w * (k + 0.5), 0.38 + j * t, 0.95 if (j, k) == open_ else 0.0
            block(one, (x, y, deep / 2 - 0.16 + out), (w - 0.1, t - 0.08, 0.16), tone(color, 0.08), 0.04)
            for e in (-0.28, 0.28):
                block(one, (x + e * w, y + t * 0.34, deep / 2 - 0.06 + out), (0.36, 0.13, 0.12), BRASS, 0.03)
            if out:
                block(one, (x, y, deep / 2 - 0.1 + out / 2), (w - 0.2, t * 0.4, out), color, 0.03)
                rolls(one, (x, y + t * 0.4, deep / 2 + 0.1), w - 0.8, 3)
    solid(box := Shape(), (-wide / 2, wide / 2), (0.05, high - 0.05), (-deep / 2 + 0.2, deep / 2 - 0.25))
    put(p, box, at, yaw)
    return put(s, one, at, yaw)


def hung_lamp(s, lamps, x, z, wide=1.5):
    """A brass wheel on one rod with three small lanterns: light enough for a room, and out of the way of a sword."""
    y = CEILING - 2.2
    th.pole(s, (x, y, z), (x, CEILING - 0.4, z), 0.09, IRON_DARK, 6)
    turned(s, (x, CEILING - 0.75, z), [(0.1, 0), (0.42, 0.2), (0.5, 0.3)], BRASS, 10), turned(s, (x, y - 0.3, z), [(0.02, 0), (0.24, 0.2), (0.16, 0.5), (0.09, 0.6)], BRASS, 8)
    s.add(hoop(wide, 0.13, 0, BRASS, sides=18), (x, y, z))
    for q in range(3):
        a = q * 2 * math.pi / 3 + 0.4
        p = (x + math.sin(a) * wide, y, z + math.cos(a) * wide)
        th.pole(s, (x, y, z), p, 0.07, BRASS, 5), lantern(s, Shape(), p, 0.8)
    lamps.append((x, y, z))


def lamp_light(wide=1.5):
    """The three lights of a hung_lamp(), about its middle."""
    g = Shape()
    for q in range(3):
        a = q * 2 * math.pi / 3 + 0.4
        lantern(Shape(), g, (math.sin(a) * wide, 0, math.cos(a) * wide), 0.8)
    return g


def lie_of_the_land(x, z):
    """The island on the war table, x and z from -1 to 1. Not the true coast: this one shows what the crown claims."""
    d = 1 - (x * 1.02) ** 4 - (z * 1.08) ** 4 - 0.32 * math.sin(3.1 * x + 1.3) * math.cos(2.7 * z) - 0.22 * math.sin(7 * x - 3 * z)
    peaks = sum(h * math.exp(-math.hypot(x - a, (z - b) * 0.6) / w) for a, b, h, w in ((-0.38, -0.32, 2.1, 0.07), (-0.27, -0.2, 1.6, 0.06), (-0.15, -0.1, 1.9, 0.05), (0.5, 0.35, 2.0, 0.06), (0.58, 0.12, 1.5, 0.05), (-0.7, 0.45, 1.3, 0.05), (0.12, 0.5, 1.0, 0.06)))
    return max(0.0, min(d, 0.42) * 0.5) + (peaks * 0.62 if d > 0.12 else 0)


def map_room(k):
    """Where one of the bridge families plans the next war: the whole island in relief on a table a dozen can stand round."""
    s, p, lamps, goods = Shape(), Shape(), [], []
    c, w, d, top = (3.6, -1.6), 6.4, 3.3, 2.2
    for x in (-1, 1):  # the table: four blade feet, a deep frame, a rim of brass
        for z in (-1, 1):
            s.hull([(c[0] + x * (w - 1.0) + a * q, y, c[1] + z * (d - 0.8) + b * q) for y, q in ((0, 0.62), (0.4, 0.5), (1.5, 0.34)) for a in (-1, 1) for b in (-1, 1)], OAK_DARK)
            block(s, (c[0] + x * (w - 1.0), 0, c[1] + z * (d - 0.8)), (1.5, 0.24, 1.5), BRASS, 0.07)
    block(s, (c[0], 1.35, c[1]), (w * 2 - 0.7, 0.6, d * 2 - 0.7), OAK, 0.1)
    for z in (-1, 1):
        block(s, (c[0], 1.75, c[1] + z * (d - 0.14)), (w * 2, 0.62, 0.34), OAK_DARK, 0.08), th.pole(s, (c[0] - w, 2.4, c[1] + z * (d - 0.14)), (c[0] + w, 2.4, c[1] + z * (d - 0.14)), 0.09, BRASS, 6)
    for x in (-1, 1):
        block(s, (c[0] + x * (w - 0.14), 1.75, c[1]), (0.34, 0.62, d * 2 - 0.3), OAK_DARK, 0.08), th.pole(s, (c[0] + x * (w - 0.14), 2.4, c[1] - d), (c[0] + x * (w - 0.14), 2.4, c[1] + d), 0.09, BRASS, 6)
    solid(p, (c[0] - w + 0.3, c[0] + w - 0.3), (1.4, 2.0), (c[1] - d + 0.3, c[1] + d - 0.3))
    solid(p, (c[0] - w + 0.8, c[0] + w - 0.8), (0.1, 1.4), (c[1] - 0.5, c[1] + 0.5), OAK_DARK)
    nx, nz = 40, 22
    grid = [[(c[0] + (w - 0.32) * (2 * a / nx - 1), 2.02 + 0.75 * lie_of_the_land(2 * a / nx - 1, 2 * b / nz - 1), c[1] + (d - 0.32) * (2 * b / nz - 1)) for a in range(nx + 1)] for b in range(nz + 1)]
    for b in range(nz):
        for a in range(nx):
            q = [grid[b + 1][a], grid[b + 1][a + 1], grid[b][a + 1], grid[b][a]]
            y = max(v[1] for v in q) - 2.02
            color = 0x44548E if y < 0.01 else 0xB9A67C if y < 0.09 else 0x7F7A56 if y < 0.19 else 0x5E5A66 if y < 0.62 else 0xE6E2EC
            s.poly(q, [(0, 1, 2), (0, 2, 3)], [tone(color, 0.06), tone(color, 0.06)])
    at = lambda x, z: (c[0] + (w - 0.32) * x, 2.0 + 0.75 * lie_of_the_land(x, z), c[1] + (d - 0.32) * z)  # noqa: E731
    for x, z, big in ((0.02, 0.02, 1.0), (-0.55, 0.1, 0.6), (0.3, -0.45, 0.6), (0.72, -0.3, 0.55), (-0.3, 0.58, 0.6), (0.36, 0.62, 0.55), (-0.72, -0.35, 0.5)):  # towns
        for u, v, h in ((0, 0, 0.62), (0.2, 0.1, 0.4), (-0.17, 0.14, 0.44), (0.05, -0.2, 0.36))[: 4 if big > 0.8 else 3]:
            o = np.array(at(x, z)) + (u * big, 0, v * big)
            turned(s, o, [(0.09 * big, 0), (0.08 * big, h * big), (0.13 * big, h * big), (0.01, h * big * 1.7)], lambda i, _: th.STONE_PALE if i < 2 else 0x443F9E, 6)
    for x, z, side in ((-0.12, 0.2, 0), (0.0, 0.26, 0), (0.12, 0.2, 0), (0.2, 0.05, 0), (-0.45, 0.28, 1), (-0.52, 0.36, 1), (-0.4, 0.4, 1), (0.55, -0.12, 1), (0.63, -0.18, 1)):  # two armies
        o, color = np.array(at(x, z)), (INDIGO, 0x8E2F3C)[side]
        s.hull([o + (a, y, b) for a in (-0.14, 0.14) for b in (-0.1, 0.1) for y in (0, 0.12)], color)
        th.pole(s, o + (0, 0.1, 0), o + (0, 0.62, 0), 0.02, BRASS, 4), s.hull([o + q for q in ((0.0, 0.62, -0.015), (0, 0.36, -0.015), (0.3, 0.49, -0.015), (0.0, 0.62, 0.015), (0, 0.36, 0.015), (0.3, 0.49, 0.015))], color)
    s.add(star(0.62, (GOLD, WHITE), 4, 0.3, 0.05), (c[0] + w - 1.2, 2.06, c[1] + d - 1.1))
    for e in (-1, 1):  # dividers, set down on the sea
        th.pole(s, (c[0] - w + 1.2, 2.75, c[1] + d - 1.0), (c[0] - w + 1.2 + e * 0.3, 2.06, c[1] + d - 0.9), 0.035, BRASS, 5, 0.012)
    cabinet(s, p, (-14.7, 0, 1.2), 9.6, 90, 4, 3, open_=(2, 0))
    rolls(s, (-14.8, 2.9, 4.4), 1.9, 5, 84), rolls(s, (-14.7, 2.9, 3.0), 1.7, 3, 96)
    goods += [("CHART_1", (-14.4, 2.9, 1.4), (1.8, 0.8, 1.2), "WU_GOODS_CHART", 90), ("CHART_2", (-14.4, 2.9, -0.4), (1.8, 0.8, 1.2), "WU_GOODS_CHART", 80), ("CHART_3", (-14.4, 2.9, -2.2), (1.8, 0.8, 1.2), "WU_GOODS_CHART", 97)]
    th.slip(one := Shape(), -4.9, 4.9, 3.9, 9.7, 0, 0.16, OAK_DARK, 0.1), th.slip(one, -4.6, 4.6, 4.2, 9.4, 0.16, 0.05, PARCHMENT, 0.02)  # the city and its bridges, on the wall
    for r, c_ in ((2.35, 0x8C83B8), (1.7, 0xCFC09A), (1.05, 0x8C83B8), (0.5, INDIGO)):
        th.tablet(one, [(math.cos(t) * r * 1.35, 6.8 + math.sin(t) * r) for t in np.arange(14) * math.pi / 7], 0.2 + 0.02 * (2.4 - r), 0.03, c_, 0.02)
    for t in np.arange(7) * 2 * math.pi / 7 + 0.3:
        th.pole(one, (math.cos(t) * 0.7, 6.8 + math.sin(t) * 0.5, 0.33), (math.cos(t) * 4.1, 6.8 + math.sin(t) * 2.4, 0.26), 0.05, 0x8E2F3C, 4), th.tablet(one, [(math.cos(t) * 3.7 + math.cos(u) * 0.2, 6.8 + math.sin(t) * 2.2 + math.sin(u) * 0.2) for u in np.arange(6) * math.pi / 3], 0.24, 0.08, GOLD, 0.03)
    put(s, one, (-16.5, 0, 1.2), 90)
    one = Shape()  # pigeonholes with a chart in nearly every one
    one.hull([(x, y, z) for x in (-5, 5) for y in (0, 8.6) for z in (-0.6, -0.5)], shade(OAK_DARK, 0.6))
    for q in range(9):
        block(one, (-5 + 1.25 * q, 0, 0), (0.14, 8.6, 1.2), OAK_DARK, 0.03)
    for q in range(7):
        block(one, (0, 0.35 + 1.33 * q, 0), (10, 0.14, 1.2), OAK, 0.03)
    block(one, (0, 8.6, 0), (10.6, 0.36, 1.6), OAK_DARK, 0.1), block(one, (0, 0, 0), (10.3, 0.4, 1.4), OAK_DARK, 0.08)
    q = np.random.default_rng(4)
    for a in range(8):
        for b in range(6):
            for n in range(int(q.integers(0, 4))):
                r = q.uniform(0.13, 0.2)
                turned(one, (-4.38 + 1.25 * a + (n - 1) * 0.36, 0.5 + 1.33 * b + r, -0.45), [(r, 0), (r, 1.0 + q.uniform(-0.1, 0.25)), (r * 0.45, 1.0), (r * 0.4, 0.9)], tone(PARCHMENT, 0.12), 7, pitch=90)
    put(s, one, (16.2, 0, -1.0), -90)
    solid(p, (15.7, 16.65), (0, 8.5), (-5.9, 3.9))
    cabinet(s, p, (5.2, 0, -9.4), 5.4, 0, 3, 2, 2.5, 1.9)
    book(s, (4.2, 2.5, -9.3), (1.2, 0.24, 1.5), 0x7B3F4E), candle(s, s, (6.9, 2.5, -9.5), 0.6), rolls(s, (5.6, 2.5, -9.6), 1.3, 3, 8)
    put(s, cloth(Shape(), 3.6, 5.6, 0), (1.0, 10.0, -10.4)), put(s, cloth(Shape(), 3.6, 5.6, 0), (9.4, 10.0, -10.4))
    globe(s, (12.4, 0, -8.0), 1.35), solid(p, (11.7, 13.1), (2.15, 3.55), (-8.7, -7.3)), solid(p, (12.2, 12.6), (0.1, 2.2), (-8.2, -7.8))
    for a in (0.3, 2.4, 4.5):  # a long glass at the window
        th.pole(s, (13.0, 3.3, 6.4), (13.0 + math.sin(a) * 1.3, 0.05, 6.4 + math.cos(a) * 1.3), 0.09, OAK, 5)
    turned(s, (12.95, 3.35, 5.3), [(0.17, 0), (0.17, 1.0), (0.22, 1.02), (0.22, 1.9), (0.3, 1.92), (0.3, 2.5), (0.24, 2.5)], BRASS, 12, pitch=76)
    solid(p, (12.92, 13.08), (0.4, 3.3), (6.32, 6.48))
    for q in range(3):
        stool(s, (c[0] - 3.6 + 3.7 * q, 0, 3.1), 0, OAK_DARK, 0x4B467F)
    chest(s, (-14.6, 0, -5.0), 90, 2.6, OAK_DARK), solid(p, (-15.2, -14.0), (0.05, 1.0), (-6.1, -3.9))
    hung_lamp(s, lamps, 0.6, -1.4), hung_lamp(s, lamps, 7.2, -1.4)
    return s, p, lamps, goods


def great_scales(s, p, at):
    """The balance on which this house weighs what it is owed: one pan holds gold, the other a helm somebody pledged."""
    x, z = at
    for r, y0, y1, c in ((2.0, 0, 0.45, th.PLINTH), (1.5, 0.45, 0.9, th.STONE_PALE)):
        s.hull([(x + math.sin(t) * q, y, z + math.cos(t) * q) for t in np.arange(8) * math.pi / 4 + math.pi / 8 for y, q in ((y0, r), (y1 - 0.1, r), (y1, r - 0.1))], c)
    turned(s, (x, 0.9, z), [(0.75, 0), (0.6, 0.3), (0.34, 0.7), (0.26, 3.0), (0.42, 3.15), (0.42, 3.45), (0.24, 3.6), (0.2, 6.6), (0.5, 6.8), (0.55, 7.2), (0.3, 7.5), (0.02, 8.4)], BRASS, 12)
    chain_of(s, [[(x + a, 7.62 - 0.115 * a + b, z + q) for b in (-h, h) for q in (-0.14, 0.14)] for a, h in ((-4.4, 0.1), (-2.2, 0.26), (0, 0.42), (2.2, 0.26), (4.4, 0.1))], (GOLD, BRASS, BRASS, GOLD))
    s.hull([(x + a, y, z + 0.3) for a, y in ((-0.12, 7.6), (0.12, 7.6), (0.1, 5.6))] + [(x + 0.05, 5.6, z + 0.24)], 0xB9C0CE)
    for e in (-1, 1):
        px, top, low = x + e * 4.3, 7.62 - 0.115 * e * 4.3 - 0.1, 2.9 - 0.115 * e * 4.3
        for q in range(3):
            a = q * 2 * math.pi / 3 + 0.5
            th.pole(s, (px, top, z), (px + math.sin(a) * 1.25, low + 0.3, z + math.cos(a) * 1.25), 0.05, BRASS, 5)
        turned(s, (px, low, z), [(0.1, -0.12), (0.7, 0), (1.35, 0.3), (1.42, 0.38), (1.3, 0.38), (0.6, 0.1), (0.05, 0.08)], lambda i, _: BRASS if i < 4 else GOLD, 16)
        solid(p, (px - 0.45, px + 0.45), (low + 0.02, low + 0.1), (z - 0.45, z + 0.45), BRASS)
    solid(p, (x - 1.0, x + 1.0), (0, 0.85), (z - 1.0, z + 1.0), th.PLINTH), solid(p, (x - 0.14, x + 0.14), (0.85, 7.4), (z - 0.14, z + 0.14), BRASS)
    return x - 4.3, 2.9 + 0.115 * 4.3 + 0.12, x + 4.3, 2.9 - 0.115 * 4.3 + 0.12


def bullion(s, at, across, rows, yaw=0, color=GOLD):
    """Bars of gold, laid crosswise as they are counted."""
    one = Shape()
    for j in range(rows):
        for q in range(across):
            u = (q - (across - 1) / 2) * 0.42
            one2 = [(a, y, b) for y, w, l in ((0, 0.19, 0.5), (0.22, 0.14, 0.43)) for a in (-w, w) for b in (-l, l)]
            one.hull([(u + a, 0.23 * j + y, b) if j % 2 == 0 else (b * 0.42 * across, 0.23 * j + y, (u + a) * 1.0 / 0.42 / across) for a, y, b in one2] if across > 1 else [(a, 0.23 * j + y, b) for a, y, b in one2], tone(color, 0.08))
    return put(s, one, at, yaw)


def coins(s, at, count, r=0.2):
    """A stack, two coins to a layer, so that it costs little and still leans."""
    for q in range(max(1, count // 2)):
        turned(s, (at[0] + 0.03 * ((q * 7) % 3 - 1), at[1] + 0.17 * q, at[2] + 0.03 * ((q * 5) % 3 - 1)), [(r, 0), (r, 0.155)], tone(GOLD, 0.09), 7)


def strongroom_door(s, p, at, yaw):
    """A round door of iron as tall as two players, left ajar an inch: the owner is in."""
    one, r, y = Shape(), 3.3, 4.3
    th.slip(one, -4.5, 4.5, 0, 8.9, 0, 0.5, 0x5B5A6E, 0.2)
    for x in (-4.1, 4.1):
        for h in (0.6, 2.4, 4.3, 6.2, 8.3):
            turned(one, (x, h, 0.5), [(0.2, 0), (0.16, 0.12), (0.03, 0.18)], STEEL, 7, pitch=90)
    turned(one, (0, y, 0.4), [(r + 0.55, 0), (r + 0.55, 0.35), (r + 0.35, 0.5), (r + 0.05, 0.5), (r + 0.05, 0.2)], lambda i, _: BRASS if i == 2 else STEEL, 22, pitch=90)
    turned(one, (0, y, 0.72), [(r, 0), (r, 0.5), (r - 0.2, 0.62), (r - 0.75, 0.62), (r - 0.85, 0.46), (0.9, 0.46), (0.9, 0.7), (0.5, 0.8), (0, 0.8)], lambda i, k: (IRON, STEEL, IRON, BRASS, 0x4C4F60, STEEL, BRASS, STEEL)[i], 22, pitch=90)
    for q in range(10):  # the bolts that go into the frame
        a = q * math.pi / 5 + 0.2
        th.pole(one, (math.cos(a) * 1.4, y + math.sin(a) * 1.4, 1.3), (math.cos(a) * (r - 0.35), y + math.sin(a) * (r - 0.35), 1.3), 0.13, EDGE, 6)
        turned(one, (math.cos(a) * (r - 0.42), y + math.sin(a) * (r - 0.42), 1.3), [(0.26, 0), (0.26, 0.2), (0.1, 0.26)], BRASS, 7, pitch=90)
    one.add(hoop(1.2, 0.16, 0, BRASS, False, 18), (0, y, 1.9))
    for q in range(5):
        a = q * 2 * math.pi / 5
        th.pole(one, (0, y, 1.85), (math.cos(a) * 1.75, y + math.sin(a) * 1.75, 1.95), 0.09, BRASS, 6), turned(one, (math.cos(a) * 1.75, y + math.sin(a) * 1.75, 1.85), [(0.17, 0), (0.17, 0.2), (0.05, 0.26)], EDGE, 7, pitch=90)
    for h in (2.2, 6.0):
        block(one, (-r - 0.2, h, 1.0), (1.5, 0.9, 0.7), STEEL, 0.12)
    put(s, one, at, yaw)
    solid(box := Shape(), (-4.4, 4.4), (0, 8.8), (0.02, 0.4), IRON), solid(box, (-2.2, 2.2), (2.1, 6.5), (0.4, 1.1), IRON)
    put(p, box, at, yaw)


def counting_house(k):
    """Money lent to the crown, to captains and to whoever has something to pledge. Its counter is a wall to fight across."""
    s, p, lamps, goods = Shape(), Shape(), [], []
    a_, low_a, b_, low_b = great_scales(s, p, (-3.4, -2.2))
    helmet(s, (a_ - 0.4, low_a, -2.0), 160)
    bullion(s, (b_, low_b, -2.2), 4, 3, 20)
    x, z0, z1, h = 7.4, -9.6, 3.6, 2.9  # the counter, seen from the hall at its left
    n = 6
    for q in range(n):
        z = z0 + (z1 - z0) * (q + 0.5) / n
        w = (z1 - z0) / n
        block(s, (x - 0.55, 0.4, z), (0.2, h - 0.8, w - 0.16), tone(OAK, 0.07), 0.05), block(s, (x - 0.68, 0.75, z), (0.12, h - 1.5, w - 0.6), 0x4B467F, 0.05)
        turned(s, (x - 0.74, 1.5, z), [(0.22, 0), (0.17, 0.08), (0.03, 0.14)], BRASS, 8, roll=90)
    block(s, (x, 0, (z0 + z1) / 2), (1.5, 0.4, z1 - z0 + 0.1), th.PLINTH, 0.08), block(s, (x + 0.1, 0.4, (z0 + z1) / 2), (1.1, h - 0.7, z1 - z0 - 0.1), OAK_DARK, 0.05), block(s, (x, h - 0.32, (z0 + z1) / 2), (2.0, 0.32, z1 - z0 + 0.3), th.STONE_PALE, 0.1)
    solid(p, (x - 0.5, x + 0.6), (0, h - 0.06), (z0 + 0.05, z1 - 0.05))
    posts = np.linspace(z0 + 0.15, z1 - 0.15, 4)
    for z in posts:  # the grille stands on it, with three gaps to pass money through
        block(s, (x + 0.25, h, z), (0.42, 4.7, 0.42), OAK_DARK, 0.06), block(s, (x + 0.25, h + 4.7, z), (0.6, 0.3, 0.6), BRASS, 0.08)
    block(s, (x + 0.25, h + 4.3, (z0 + z1) / 2), (0.5, 0.42, z1 - z0), OAK_DARK, 0.08), block(s, (x + 0.02, h + 4.42, (z0 + z1) / 2), (0.1, 0.16, z1 - z0 - 0.2), BRASS, 0.03)
    for a, b in zip(posts, posts[1:]):
        m, half = (a + b) / 2, 1.1
        for z in np.arange(a + 0.45, b - 0.3, 0.37):
            foot = h + (0 if abs(z - m) > half else 1.55 + 0.75 * math.sqrt(max(0, 1 - ((z - m) / half) ** 2)))
            th.pole(s, (x + 0.25, foot, z), (x + 0.25, h + 4.35, z), 0.055, BRASS, 5)
        arch = [(x + 0.25, h, m - half), (x + 0.25, h + 1.5, m - half)] + [(x + 0.25, h + 1.5 + 0.8 * math.sin(t), m - half * math.cos(t)) for t in np.linspace(0.3, math.pi - 0.3, 6)] + [(x + 0.25, h + 1.5, m + half), (x + 0.25, h, m + half)]
        for u, v in zip(arch, arch[1:]):
            th.pole(s, u, v, 0.1, BRASS, 6)
        th.pole(s, (x + 0.25, h + 2.9, a + 0.2), (x + 0.25, h + 2.9, b - 0.2), 0.07, BRASS, 5)
        stool(s, (x + 2.1, 0, m), 0, OAK_DARK, 0x7B3F4E)
        coins(s, (x + 0.55, h, m - 0.75), 6), coins(s, (x + 0.6, h, m - 0.25), 4), coins(s, (x + 0.15, h, m + 0.8), 3)
    solid(p, (x + 0.12, x + 0.38), (h + 0.02, h + 4.6), (z0 + 0.1, z0 + 0.2))
    for q, z in enumerate((posts[:-1] + posts[1:]) / 2):
        goods.append((f"PLEDGE_{q + 1}", (x - 0.55, h, float(z)), (1.0, 1.0, 1.6), ("WU_GOODS_RELIC", "WU_GOODS_CHART", "WU_GOODS_RELIC")[q], -90))
    strongroom_door(s, p, (19.65, 0, -2.4), -90)
    for (cx, cz, yaw), w in zip(((16.4, -9.2, 0), (13.4, -9.3, 4), (17.4, 4.4, -90)), (2.8, 2.4, 2.6)):
        chest(s, (cx, 0, cz), yaw, w, (0x4A4656, OAK_DARK, OAK_DARK)[w == 2.4]), solid(p, (cx - 0.6, cx + 0.6), (0.05, w * 0.38), (cz - 0.55, cz + 0.55))
    table(s, (13.0, 0, -2.2), 3.0, 5.0), solid(p, (11.6, 14.4), (2.0, 2.16), (-4.6, 0.2))
    bullion(s, (13.4, 2.2, -3.8), 4, 4), bullion(s, (12.2, 2.2, -3.6), 3, 2, 10), book(s, (12.6, 2.2, -1.4), (1.3, 0.24, 1.7), 0x7B3F4E), candle(s, s, (13.7, 2.2, -1.9), 0.6)
    for q in range(9):
        coins(s, (12.1 + 0.5 * (q % 4), 2.2, -0.35 + 0.42 * (q // 4) - 0.5), 2 + (q * 5) % 6)
    ledgers(s, p, (-19.1, 0, 0.6), 12.4, 8.6, 90, 4, seed=2)
    ledgers(s, p, (1.4, 0, -9.95), 9.6, 8.6, 0, 4, seed=5)
    one = Shape()  # a desk to stand at, and the book of debts chained to it
    for q in (-1.5, 1.5):
        block(one, (q, 0, 0), (0.3, 3.0, 1.5), OAK_DARK, 0.06)
    block(one, (0, 0.5, -0.3), (3.0, 0.22, 0.8), OAK, 0.05), block(one, (0, 2.95, 0.05), (3.5, 0.2, 2.0), OAK, 0.06, pitch=14), put(one, book(Shape(), (0, 0, 0), (2.0, 0.3, 1.5), 0x4A3A52), (0, 3.2, 0.05), 0, 14)
    chain(one, (1.0, 3.1, 0.4), (1.5, 1.2, 0.7), 0.17, IRON, 0.3)
    put(s, one, (-14.4, 0, 1.6), 90), solid(p, (-14.75, -14.45), (0.55, 2.9), (0.2, 3.0))
    rug(s, (-3.4, 0.07, 3.0), 9.0, 4.4, (0x4B467F, 0x7B3F4E, 0xC79C54))
    hung_lamp(s, lamps, -9.6, 0.8), hung_lamp(s, lamps, 12.6, -1.6)
    return s, p, lamps, goods


def skull(s, at, k=1.0, yaw=0, pitch=0, horns=2):
    """A beast's skull, long in the jaw, its nose to +Z."""
    one = Shape()
    for e in (-1, 1):  # drawn in halves, so the ridge between them catches the light
        one.hull([(e * x, y, z) for x, y, z in ((0, 1.0, -0.9), (0.75, 0.55, -0.8), (0.95, 0.2, -0.1), (0.7, 0.75, 0.35), (0, 0.95, 0.45), (0, 0, -0.9), (0.6, 0, 0.3), (0, 0, 0.6))], tone(IVORY, 0.04))
        one.hull([(e * x, y, z) for x, y, z in ((0, 0.86, 0.4), (0.62, 0.55, 0.45), (0.42, 0.4, 1.9), (0.3, 0.1, 2.35), (0, 0.42, 2.3), (0, 0, 0.5), (0.5, 0.05, 0.5), (0, 0, 2.3))], tone(IVORY, 0.04))
        one.hull([(e * x, y, z) for x, y, z in ((0.93, 0.42, 0.02), (0.86, 0.74, 0.1), (0.8, 0.62, 0.52), (0.78, 0.36, 0.42), (0.6, 0.55, 0.25))], 0x1E1B26)  # the eye
        one.hull([(e * x, y, z) for x, y, z in ((0.55, 0.62, -0.2), (1.02, 0.86, -0.1), (0.95, 0.7, 0.5), (0.5, 0.85, 0.5), (0.8, 0.95, 0.2))], tone(IVORY, 0.04))  # the brow
        one.hull([(e * x, y - 0.42, z) for x, y, z in ((0.72, 0.2, -0.5), (0.55, -0.1, -0.3), (0.3, -0.12, 2.0), (0.24, 0.16, 2.1), (0.66, 0.1, 0.2), (0.4, 0.1, 0.4))], tone(IVORY, 0.05))  # the lower jaw
        for q in range(6):
            z, h = 0.75 + 0.28 * q, 0.5 if q in (4,) else 0.24
            one.hull([(e * (0.46 - 0.035 * q) + a, y, z + b) for a, b, y in ((-0.06, -0.07, 0.08), (0.06, -0.07, 0.08), (0, 0.09, 0.08), (0, 0, 0.08 - h))], WHITE)
        lines = (((0.6, 0.85, -0.5), (1.5, 1.5, -1.0), (2.1, 2.5, -0.7), (2.0, 3.4, 0.1)), ((0.8, 0.5, -0.6), (1.5, 0.6, -1.4), (1.9, 0.3, -2.2)))[:horns]
        for line in lines:
            pts = [(e * x, y, z) for x, y, z in line]
            for i, (u, v) in enumerate(zip(pts, pts[1:])):
                r = 0.3 * (1 - i / len(pts))
                th.pole(one, u, v, r, (0x6B5A4A, 0x57483C, 0x3C322C)[i], 8, 0.3 * (1 - (i + 1) / len(pts)) if i < len(pts) - 2 else 0.02)
    return put(s, one, at, yaw, pitch, k=k)


def drake(s, p, at):
    """The bones of the drake that took the first bridge, wired up as it fell: reared, turning, over the heads of whoever comes in."""
    x0, z0 = at
    for r, y0, y1, c in ((0, 0, 0.5, th.PLINTH), (0.4, 0.5, 0.95, th.STONE_PALE)):
        s.hull([(x0 + e * (7.6 - r), y, z0 + f * (2.5 - r)) for e in (-1, 1) for f in (-1, 1) for y in (y0, y1 - 0.12)] + [(x0 + e * (8.3 - r), y, z0) for e in (-1, 1) for y in (y0, y1 - 0.12)] + [(x0 + e * (7.5 - r), y1, z0 + f * (2.4 - r)) for e in (-1, 1) for f in (-1, 1)], c)
    solid(p, (x0 - 7.0, x0 + 7.0), (0, 0.9), (z0 - 2.0, z0 + 2.0), th.PLINTH)
    spine = [(-7.2, 1.5, 0.8), (-5.4, 1.5, 1.2), (-3.6, 2.5, 0.8), (-1.8, 3.7, 0.2), (0.2, 4.5, 0), (2.2, 5.0, 0), (4.0, 5.6, 0.2), (5.2, 6.7, 0.3), (6.0, 7.5, 0.4)]
    t = np.linspace(0, len(spine) - 1, 30)
    q = np.array([[np.interp(v, range(len(spine)), [a[j] for a in spine]) for j in range(3)] for v in t]) + (x0, 0, z0)
    q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    for i in range(29):
        r = 0.12 + 0.24 * math.sin(math.pi * min(1, (i + 2) / 26)) ** 0.8
        th.pole(s, q[i], q[i + 1] * 0.86 + q[i] * 0.14, r, tone(IVORY, 0.05), 7)
        d = (q[i + 1] - q[i]) / np.linalg.norm(q[i + 1] - q[i])
        up = np.array((-d[1], abs(d[0]) + 0.2, 0))
        m = (q[i] + q[i + 1]) / 2
        s.hull([m + d * a + (0, 0, b) for a in (-0.12, 0.12) for b in (-0.06, 0.06)] + [m + up * (r + 0.3 + 0.5 * math.sin(math.pi * i / 29)) - d * 0.2], tone(IVORY, 0.05))
        if 11 <= i <= 22:  # ribs, one pair to a joint
            u = (i - 11) / 11
            wide, down = 1.0 + 0.75 * math.sin(math.pi * (0.25 + 0.65 * u)), 1.5 + 1.4 * math.sin(math.pi * (0.2 + 0.7 * u))
            for e in (-1, 1):
                line = [m + (0, 0, e * 0.15), m + (-0.1, 0.05, e * wide * 0.75), m + (-0.25, -down * 0.45, e * wide), m + (-0.2, -down * 0.85, e * wide * 0.72), m + (0.0, -down, e * wide * 0.3)]
                for n, (a, b) in enumerate(zip(line, line[1:])):
                    th.pole(s, a, b, 0.13 - 0.02 * n, tone(IVORY, 0.05), 5, 0.11 - 0.02 * n)
    for hip, knee, heel, toe in (((-2.4, 3.2), (-1.2, 2.3), (-2.6, 1.6), (-1.8, 1.0)), ((3.2, 5.1), (4.6, 4.0), (3.6, 2.5), (4.4, 1.0))):
        for e in (-1, 1):
            a, b, c, d = (np.array((x0 + u, v, z0 + e * w)) for (u, v), w in zip((hip, knee, heel, toe), (0.5, 1.5, 1.35, 1.5)))
            for u, v, r in ((a, b, 0.22), (b, c, 0.17), (c, d, 0.13)):
                th.pole(s, u, v, r, IVORY, 7, r * 0.85), turned(s, v - (0, 0.18, 0), [(0.05, 0), (r * 1.5, 0.1), (r * 1.5, 0.26), (0.05, 0.36)], tone(IVORY, 0.05), 7)
            for f in (-0.4, 0, 0.4):
                th.pole(s, d, d + (0.8, 0.12, f), 0.1, IVORY, 5, 0.06), th.pole(s, d + (0.8, 0.12, f), d + (1.15, -0.05, f * 1.2), 0.08, 0x3C322C, 5, 0.01)
    for a, h in ((-3.0, 2.6), (0.6, 4.3), (3.4, 5.1)):  # what holds it up
        th.pole(s, (x0 + a, 0.9, z0), (x0 + a, h, z0), 0.1, IRON_DARK, 6), s.add(hoop(0.34, 0.07, 0, IRON_DARK, False, 10), (x0 + a, h + 0.1, z0), 90)
        solid(p, (x0 + a - 0.12, x0 + a + 0.12), (0.9, h - 0.2), (z0 - 0.12, z0 + 0.12), IRON_DARK)
    skull(s, q[-1] + (0.5, -0.35, 0.1), 1.15, 74, -14)
    th.slip(one := Shape(), -1.7, 1.7, 0.12, 0.42, 0, 0.1, BRASS, 0.03)
    put(s, one, (x0, 0, z0 + 2.5))


def suit_core(p, x, z):
    """What stops a player at a suit of armour: the body in the breastplate and the pole under it."""
    solid(p, (x - 0.28, x + 0.28), (2.2, 3.8), (z - 0.28, z + 0.28)), solid(p, (x - 0.1, x + 0.1), (0.1, 2.2), (z - 0.1, z + 0.1))


def spear(s, a, b, metal=0xB9C0CE):
    """From butt to point."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    th.pole(s, a, b, 0.075, OAK, 6), th.pole(s, b - d * 0.5, b, 0.11, BRASS, 6)
    n = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    m = np.cross(d, n)
    s.hull([b, b + d * 1.3, *(b + d * 0.4 + n * e * 0.24 for e in (-1, 1)), *(b + d * 0.4 + m * e * 0.06 for e in (-1, 1))], metal)


def trophy_hall(k):
    """What this family killed, and what it was killed with."""
    s, p, lamps, goods = Shape(), Shape(), [], []
    drake(s, p, (3.6, -1.6))
    for q, (x, horns, big) in enumerate(((0.6, 2, 0.95), (7.4, 1, 1.15), (14.0, 2, 0.9))):  # heads on the wall behind
        th.tablet(one := Shape(), [(-1.5, 1.9), (-1.2, -0.6), (0, -1.9), (1.2, -0.6), (1.5, 1.9), (0, 2.4)], 0, 0.3, OAK_DARK, 0.12), th.tablet(one, [(-1.2, 1.6), (-1.0, -0.5), (0, -1.5), (1.0, -0.5), (1.2, 1.6), (0, 2.0)], 0.3, 0.06, (INDIGO, 0x7B3F4E, INDIGO)[q], 0.03)
        put(s, one, (x, 6.6, -10.5)), skull(s, (x, 6.4, -9.2), big, 0, -8, horns)
        th.slip(one := Shape(), -0.8, 0.8, 0, 0.36, 0, 0.1, BRASS, 0.03), put(s, one, (x, 3.75, -10.25))
    for q, z in enumerate((-7.2, -2.4, 2.4)):  # what they carried, on stone along the right wall
        turned(s, (17.4, 0, z), [(1.05, 0), (1.05, 0.3), (0.85, 0.45), (0.62, 0.7), (0.56, 2.1), (0.8, 2.35), (1.0, 2.5), (1.0, 2.75), (0.9, 2.85)], lambda i, _: (th.PLINTH, th.PLINTH, BRASS, th.STONE_PALE, th.STONE_PALE, BRASS, th.STONE_PALE, th.STONE_PALE)[i], 12)
        solid(p, (17.04, 17.76), (0, 2.8), (z - 0.36, z + 0.36), th.STONE_PALE)
        goods.append((f"RELIC_{q + 1}", (17.4, 2.85, z), (1.5, 1.8, 1.5), ("WU_GOODS_RELIC", "WU_GOODS_BLADE", "WU_GOODS_RELIC")[q], -90))
        for grow, deep, color in ((0.0, 0.0, OAK_DARK), (0.22, 0.12, 0x7B3F4E if q == 1 else INDIGO)):  # a niche of its own behind each
            th.tablet(one := Shape(), [(-1.4 + grow, 3.7 + grow), (1.4 - grow, 3.7 + grow), (1.4 - grow, 7.5), (0, 9.0 - grow * 1.4), (-1.4 + grow, 7.5)], deep, 0.12, color, 0.05)
            put(s, one, (19.68, 0, z), -90)
        for e in (-0.55, 0, 0.55):  # the marks of its claws, in brass
            th.tablet(one := Shape(), [(e - 0.16, 7.2), (e - 0.34, 5.6), (e - 0.12, 4.6), (e + 0.02, 5.7), (e + 0.02, 7.3)][::-1], 0.24, 0.07, BRASS, 0.03)
            put(s, one, (19.68, 0, z), -90)
    armour(s, (17.6, 0, 6.6), -120), suit_core(p, 17.6, 6.6)
    armour(s, (-17.6, 0, 7.0), 120, 0x5C6374), suit_core(p, -17.6, 7.0)
    one = Shape()  # the family's hunting spears
    for y in (0.7, 4.2):
        block(one, (0, y, 0.3), (8.6, 0.34, 0.5), OAK_DARK, 0.07)
    for q in range(4):
        block(one, (-3.2 + 2.13 * q, 0.5, 0.12), (2.05, 5.2, 0.16), tone(OAK_DARK, 0.1), 0.05)
    block(one, (0, 0, 0.45), (8.9, 0.4, 1.1), th.PLINTH, 0.07)
    for q in range(8):
        x = -3.7 + q * 1.06
        spear(one, (x, 0.4, 0.75), (x + 0.12 * (q % 3 - 1), 6.4 + 0.5 * ((q * 3) % 4), 0.4)), block(one, (x, 4.15, 0.62), (0.4, 0.44, 0.2), BRASS, 0.04)
    put(s, one, (-19.65, 0, 0.6), 90), solid(p, (-19.4, -19.2), (0.1, 4.9), (-3.8, 5.0)), solid(p, (-19.2, -18.45), (0.05, 0.36), (-3.7, 4.9))
    table(s, (-12.4, 0, 1.4), 2.6, 4.6, 0, OAK_DARK), solid(p, (-13.6, -11.2), (2.0, 2.15), (-0.8, 3.6))
    skull(s, (-12.4, 2.25, 0.4), 0.55, 40, 0, 1), book(s, (-12.1, 2.2, 2.4), (1.2, 0.22, 1.5), 0x5A3A34), candle(s, s, (-13.1, 2.2, 1.8), 0.6)
    chair(s, (-10.2, 0, 1.6), -94, OAK_DARK, 0x7B3F4E)
    chest(s, (12.6, 0, 7.6), 180, 2.6, OAK_DARK), solid(p, (11.6, 13.6), (0.05, 1.0), (7.1, 8.1))
    rug(s, (3.6, 0.07, 3.6), 13.0, 3.6, (0x5A3A4E, 0x4B467F, 0xC79C54))
    hung_lamp(s, lamps, -11.0, -1.6), hung_lamp(s, lamps, 13.6, -1.6)
    return s, p, lamps, goods


def duelling_salon(k):
    """A floor for settling things. The ring is one step up; around it hangs what a guest may borrow, and every meeting is on the board."""
    s, p, lamps, goods = Shape(), Shape(), [], []
    c, r = (3.4, -1.0), 6.4
    ring = lambda q, y: [(c[0] + math.sin(t) * q, y, c[1] + math.cos(t) * q) for t in np.arange(16) * math.pi / 8 + math.pi / 16]  # noqa: E731
    s.hull(ring(r + 0.25, 0.0) + ring(r + 0.25, 0.26) + ring(r + 0.05, 0.44), th.PLINTH)
    for lo, hi, color in ((5.75, 6.3, th.STONE_PALE), (5.5, 5.75, GOLD), (3.1, 5.5, 0x5C5478), (2.85, 3.1, GOLD), (0.0, 2.85, 0x8D86A2)):
        a, b = ring(lo, 0.46), ring(hi, 0.46)
        for j in range(16):
            n = (j + 1) % 16
            s.poly([b[j], b[n], a[n], a[j]] if lo else [b[j], b[n], a[0]], [(0, 1, 2, 3)] if lo else [(0, 1, 2)], tone(color, 0.05 if j % 2 else 0.09))
    s.add(star(2.7, (INDIGO, shade(INDIGO, 1.4)), 8, 0.36, 0.06), (c[0], 0.47, c[1]))
    solid(p, (c[0] - 4.4, c[0] + 4.4), (0, 0.42), (c[1] - 4.4, c[1] + 4.4), th.PLINTH), p.hull(ring(r - 0.1, 0.0) + ring(r - 0.1, 0.42), th.PLINTH)
    for q in range(4):  # low stones at its corners: seconds stand by them, and a loser gets behind one
        a = math.pi / 4 + q * math.pi / 2
        x, z = c[0] + math.sin(a) * (r + 1.05), c[1] + math.cos(a) * (r + 0.75)
        block(s, (x, 0, z), (1.7, 0.4, 1.7), th.PLINTH, 0.1), block(s, (x, 0.4, z), (1.3, 2.3, 1.3), 0xA9A2BE, 0.14), block(s, (x, 2.7, z), (1.65, 0.34, 1.65), GOLD, 0.1)
        s.hull([(x + u, y, z + v) for y, w in ((3.04, 0.5), (3.5, 0.36)) for u in (-w, w) for v in (-w, w)] + [(x, 4.3, z)], th.STONE_PALE)
        solid(p, (x - 0.65, x + 0.65), (0, 3.4), (z - 0.65, z + 0.65), 0xA9A2BE)
    for z, blades in ((-3.6, 5), (3.6, 4)):  # racks along the left wall
        one = Shape()
        for q in range(3):
            block(one, (0, 1.0 + 1.75 * q, 0.1), (5.8, 1.7, 0.16), tone(OAK_DARK, 0.1), 0.05)
        block(one, (0, 0, 0.5), (6.0, 0.5, 1.1), th.PLINTH, 0.08), block(one, (0, 4.6, 0.36), (5.9, 0.26, 0.5), BRASS, 0.05), block(one, (0, 6.2, 0.2), (6.2, 0.3, 0.4), OAK_DARK, 0.08)
        for q in range(blades):
            x = -2.2 + 4.4 * q / (blades - 1)
            sword(one, (x, 1.25, 0.62), 0, 0, 0, (0x6B2F3F, 0x3B3E7A)[q % 2])
        put(s, one, (-19.65, 0, z), 90), solid(p, (-19.3, -18.45), (0.05, 0.46), (z - 2.8, z + 2.8))
        for q in (-1, 1):
            put(s, shield(Shape(), field=(0x46508C, 0x7B3F4E)[q > 0], k=0.95), (-19.5, 6.8, z + q * 1.5), 90)
    one = Shape()  # the board of duels: a peg for every win
    th.slip(one, -4.2, 4.2, 3.9, 9.6, 0, 0.2, OAK_DARK, 0.1), th.slip(one, -3.9, 3.9, 8.6, 9.3, 0.2, 0.08, INDIGO, 0.03)
    q = np.random.default_rng(9)
    for j in range(7):
        y = 4.25 + 0.6 * j
        th.slip(one, -3.8, -1.7, y, y + 0.42, 0.2, 0.08, BRASS if j != 4 else 0x8E2F3C, 0.03)
        for n in range(int(q.integers(2, 13))):
            one.box((-1.3 + 0.42 * n, y + 0.21, 0.28), (0.2, 0.3, 0.22), GOLD if n % 5 == 4 else IVORY)
    put(s, one, (3.6, 0, -10.5))
    for x in (-2.6, 10.0):
        put(s, cloth(Shape(), 2.8, 5.4, 0), (x, 10.0, -10.4))
    for z, tint in ((-6.8, 0x7E8798), (-3.4, 0x5C6374), (0.0, 0x9A8A6A)):  # harness for guests
        armour(s, (17.6, 0, z), -90, tint), suit_core(p, 17.6, z)
    one = Shape()  # the house's own two blades, twice a man's, over the harness
    for e in (-1, 1):
        put(one, sword(Shape(), long=6.4), (e * 2.3, 5.4 - 0.4, 0.3 + 0.12 * e), 0, 0, e * 42)
    put(one, shield(Shape(), field=0x46508C), (0, 6.0, 0.5), k=0.9)
    put(s, one, (19.65, 0, -3.4), -90)
    cabinet(s, p, (18.4, 0, 4.6), 5.0, -90, 3, 2, 2.9, 1.9)
    goods += [("BLADE_1", (18.2, 2.9, 3.4), (1.6, 1.6, 1.0), "WU_GOODS_BLADE", -90), ("BLADE_2", (18.2, 2.9, 5.6), (1.6, 1.6, 1.0), "WU_GOODS_BLADE", -90)]
    turned(s, (14.0, 0, 7.2), [(0.95, 0), (0.95, 0.3), (0.45, 0.45), (0.42, 1.2), (0.36, 1.5), (0.42, 1.9), (0.34, 2.6), (0.4, 3.0), (0.4, 4.2), (0.2, 4.4)], lambda i, k_: (th.PLINTH, th.PLINTH, OAK, OAK, shade(OAK, 0.8), OAK, shade(OAK, 0.75), 0x7B3F4E, OAK)[i], 9)  # a post to practise on
    th.pole(s, (12.9, 3.0, 7.2), (15.1, 3.2, 7.2), 0.16, OAK, 6), solid(p, (13.8, 14.2), (0, 4.2), (7.0, 7.4))
    for x in (-13.0, -8.6):  # where witnesses sit
        block(s, (x, 1.15, 7.7), (3.8, 0.24, 1.3), OAK, 0.06), block(s, (x, 1.39, 7.7), (3.5, 0.14, 1.1), 0x7B3F4E, 0.05), solid(p, (x - 1.8, x + 1.8), (0.1, 1.3), (7.2, 8.2))
        for e in (-1.5, 1.5):
            block(s, (x + e, 0, 7.7), (0.4, 1.16, 1.1), OAK_DARK, 0.05)
    hung_lamp(s, lamps, -8.6, -0.6), hung_lamp(s, lamps, 12.6, -0.6)
    return s, p, lamps, goods


ROOMS = dict(MAPS=map_room, COUNTING=counting_house, TROPHIES=trophy_hall, SALON=duelling_salon)


def goods_chart():
    s = Shape()
    turned(s, (-0.7, 0.2, 0), [(0.2, 0), (0.2, 0.62), (0.22, 0.62), (0.22, 0.78), (0.2, 0.78), (0.2, 1.4), (0.1, 1.4)], lambda i, _: 0x9C3F52 if i == 2 else PARCHMENT, 10, roll=-90)
    for x in (-0.86, 0.66):
        turned(s, (x, 0.2, 0), [(0.07, 0), (0.12, 0.08), (0.07, 0.2)], BRASS, 8, roll=-90)
    return s


def goods_relic():
    """A casket, its lid up, with something dark in it."""
    s = Shape()
    block(s, (0, 0, 0), (1.1, 0.5, 0.75), 0x4A2F3A, 0.05), block(s, (0, 0.44, 0), (1.18, 0.12, 0.83), BRASS, 0.03), block(s, (0, 0.5, -0.42), (1.12, 0.62, 0.14), 0x4A2F3A, 0.05, pitch=-14)
    for x in (-0.42, 0.42):
        block(s, (x, 0, 0), (0.1, 0.53, 0.8), BRASS, 0.02)
    s.hull([(0, 1.05, 0.02), (0, 0.45, 0.02), *((math.sin(t) * 0.2, 0.72, 0.02 + math.cos(t) * 0.2) for t in np.arange(5) * 2 * math.pi / 5)], 0x4A3E8E)
    return s


def goods_blade():
    """A dagger on a small stand."""
    s = Shape()
    for x in (-0.4, 0.4):
        block(s, (x, 0, 0), (0.12, 0.62, 0.3), OAK_DARK, 0.03)
    block(s, (0, 0, 0), (1.1, 0.12, 0.5), OAK_DARK, 0.04)
    return put(s, sword(Shape(), long=1.6), (-0.72, 0.7, 0), 0, 0, -90)


# ---------------------------------------------------------------- along the street
def gatepost():
    """Beside every noble door: stone in three stages, a shield of the kingdom, and a crest that hooks towards the street."""
    s = Shape()
    block(s, (0, -6, 0), (2.5, 6.5, 2.5), th.PLINTH, 0.14), block(s, (0, 0.5, 0), (2.1, 0.4, 2.1), th.STONE_PALE, 0.1)
    chain_of(s, [[(a * w, y, b * w) for a in (-1, 1) for b in (-1, 1)] for y, w in ((0.9, 0.82), (4.6, 0.68))], (0xA9A2BE,))
    for yaw in (0, 90, 180, 270):
        th.tablet(one := Shape(), [(-0.5, 1.25), (0.5, 1.25), (0.42, 4.2), (-0.42, 4.2)], 0.76, 0.06, 0x9A93B2, 0.04)
        put(s, one, (0, 0, 0), yaw)
    th.tablet(s, [(-0.62, 3.9), (-0.55, 2.7), (0, 2.0), (0.55, 2.7), (0.62, 3.9), (0, 4.15)], 0.8, 0.14, GOLD, 0.05), th.tablet(s, [(-0.46, 3.72), (-0.42, 2.78), (0, 2.25), (0.42, 2.78), (0.46, 3.72), (0, 3.92)], 0.94, 0.05, INDIGO, 0.02)
    s.add(star(0.4, (GOLD, shade(GOLD, 1.2)), 8, 0.36, 0.1, flat=False), (0, 3.15, 0.98))
    block(s, (0, 4.6, 0), (1.8, 0.28, 1.8), GOLD, 0.08), block(s, (0, 4.88, 0), (2.2, 0.42, 2.2), th.STONE_PALE, 0.12)
    for x, tall, lean in ((-0.62, 1.5, -0.1), (0, 2.6, 0), (0.62, 1.5, 0.1)):
        chain_of(s, [[(x + lean * t + a * w, 5.3 + tall * t, z + b * d) for a in (-1, 1) for b in (-1, 1)] for t, w, d, z in ((0, 0.26, 0.6, -0.1), (0.4, 0.22, 0.5, -0.26), (0.75, 0.14, 0.3, -0.1), (1, 0.02, 0.03, 0.42))], (th.STONE_PALE, th.STONE_PALE, GOLD if x == 0 else th.STONE_PALE))
    return s


def warden(kind):
    """One of the founders, in stone, twice as tall as he was and armed for the bridges: "SWORD" leans on a great blade, "SHIELD" stands behind a wall of one."""
    s, pale, mid, dark = Shape(), th.STONE_PALE, 0xA9A2BE, 0x8F88A8
    block(s, (0, -8, 0), (6.2, 8.8, 5.6), th.PLINTH, 0.24), block(s, (0, 0.8, 0), (5.4, 0.5, 4.8), pale, 0.14)
    chain_of(s, [[(a * w, y, b * d) for a in (-1, 1) for b in (-1, 1)] for y, w, d in ((1.3, 2.3, 2.0), (4.4, 2.0, 1.7))], (mid,))
    block(s, (0, 4.4, 0), (4.8, 0.3, 4.2), GOLD, 0.08), block(s, (0, 4.7, 0), (4.4, 0.5, 3.8), pale, 0.14)
    for yaw in (0, 180):
        put(s, cloth(Shape(), 2.2, 1.6, 0), (0, 4.2, 2.02 if yaw == 0 else -2.02), yaw, -5, k=1.0)
    y0 = 5.2
    robe = [(0, 3.5, 2.7, 0.7), (0.5, 3.3, 2.5, 0.7), (3.0, 2.5, 1.9, 0.5), (5.0, 2.0, 1.5, 0.45), (5.5, 2.1, 1.6, 0.45), (7.6, 2.9, 1.9, 0.55), (8.5, 2.6, 1.6, 0.5), (8.9, 1.1, 1.1, 0.3), (9.5, 0.9, 0.95, 0.28)]
    stack(s, (0, y0, 0), robe, mid)
    for q in range(9):  # the fall of the cloth, each fold an edge
        t = -2.3 + 4.6 * q / 8
        out = lambda y, k_: (math.sin(t) * (1.95 - 0.155 * y) * k_, y0 + y, math.cos(t) * (1.5 - 0.12 * y) * k_)  # noqa: E731
        a = np.array((math.cos(t), 0, -math.sin(t)))
        s.hull([np.array(out(0.05, 0.9)) + a * 0.24, np.array(out(0.05, 0.9)) - a * 0.24, out(0.05, 1.16), np.array(out(4.6, 0.85)) + a * 0.1, np.array(out(4.6, 0.85)) - a * 0.1, out(4.4, 1.06)], (pale, mid)[q % 2])
    chain_of(s, [[(a * w, y0 + y, z) for a in (-1, 1) for z in (z0, z0 - d)] for y, w, z0, d in ((-0.3, 2.3, -1.5, 0.5), (3.5, 2.0, -1.1, 0.45), (7.4, 1.6, -0.75, 0.4), (8.7, 1.1, -0.45, 0.3))], (dark, dark, dark))  # the cloak
    for e in (-1, 1):
        s.hull([(e * x, y0 + y, z) for x, y, z in ((2.2, -0.4, -1.6), (2.8, -0.9, -1.8), (1.6, 7.6, -0.8), (1.9, 3.5, -1.2), (1.9, 3.5, -1.5), (1.4, 7.4, -1.1))], pale)
        s.hull([(e * x, y0 + y, 1.25) for x, y in ((0.12, 0.5), (1.0, 0.5), (0.75, 4.8), (0.12, 4.8))] + [(e * x, y0 + y, z) for x, y, z in ((0.5, 0.6, 1.5), (0.4, 4.6, 1.0))], pale)  # tassets
        for j in range(3):  # shoulders in three plates, the top one hooked up
            s.hull([(e * x, y0 + y - 0.62 * j, z * (1 - 0.08 * j)) for x, y, z in ((0.9, 8.75, -0.8), (0.9, 8.75, 0.8), (1.6 + 0.12 * j, 9.05, 0), (2.35 + 0.1 * j, 8.3, -0.75), (2.35 + 0.1 * j, 8.3, 0.75), (2.5 + 0.1 * j, 7.9, 0), (1.3, 8.0, -0.9), (1.3, 8.0, 0.9))], (pale, mid, dark)[j])
        s.hull([(e * x, y0 + y, z) for x, y, z in ((1.5, 9.0, -0.4), (1.5, 9.0, 0.4), (2.3, 8.6, -0.35), (2.3, 8.6, 0.35), (2.5, 10.3, 0))], GOLD)
    block(s, (0, y0 + 5.05, 0), (2.3, 0.42, 1.8), GOLD, 0.1), s.add(star(0.62, (GOLD, shade(GOLD, 1.2)), 8, 0.36, 0.3, flat=False), (0, y0 + 7.1, 1.0))
    stack(s, (0, y0 + 9.3, 0.05), [(0, 1.15, 1.2, 0.3), (0.35, 1.35, 1.45, 0.4), (1.2, 1.3, 1.45, 0.42), (1.75, 0.85, 0.95, 0.3), (1.95, 0.3, 0.4, 0.1)], mid)  # the helm
    s.hull([(x, y0 + y, z) for x, y, z in ((-0.5, 10.28, 0.7), (0.5, 10.28, 0.7), (-0.5, 10.5, 0.7), (0.5, 10.5, 0.7), (0, 10.3, 0.86), (0, 10.5, 0.86))], 0x1E1B30)
    s.hull([(x, y0 + y, z) for x, y, z in ((-0.09, 9.4, 0.7), (0.09, 9.4, 0.7), (0, 9.3, 1.05), (0, 10.25, 1.0), (-0.09, 10.25, 0.7), (0.09, 10.25, 0.7))], pale)
    for x, tall in ((-0.52, 1.7), (0, 2.9), (0.52, 1.7)):
        chain_of(s, [[(x * (1 + 0.5 * t) + a * w, y0 + 10.7 + tall * t, z + b * d) for a in (-1, 1) for b in (-1, 1)] for t, w, d, z in ((0, 0.12, 0.6, -0.1), (0.5, 0.1, 0.42, -0.35), (1, 0.02, 0.03, -0.1))], (GOLD, GOLD))
    arm = lambda pts, r: [th.pole(s, a, b, r * (1 - 0.1 * i), (mid, pale)[i % 2], 8, r * (0.85 - 0.1 * i)) for i, (a, b) in enumerate(zip(pts, pts[1:]))]  # noqa: E731
    hand = lambda at: block(s, (at[0], at[1] - 0.35, at[2]), (0.72, 0.72, 0.72), pale, 0.16)  # noqa: E731
    if kind == "SWORD":
        for e in (-1, 1):
            arm([(e * 2.0, y0 + 7.9, 0), (e * 2.15, y0 + 6.0, 0.7), (e * 0.45, y0 + 5.9 + 0.35 * e, 2.0)], 0.5), hand((e * 0.18, y0 + 5.9 + 0.4 * e, 2.1))
        chain_of(s, [[(-w, y0 + y, 2.1), (w, y0 + y, 2.1), (0, y0 + y, 2.1 - d), (0, y0 + y, 2.1 + d)] for y, w, d in ((0.0, 0.03, 0.03), (0.7, 0.42, 0.14), (4.6, 0.55, 0.18))], (pale, pale))
        s.hull([(e * x, y0 + y, 2.1 + z) for e in (-1, 1) for x, y in ((0.3, 4.5), (1.5, 4.9), (1.6, 5.25), (0.3, 5.0)) for z in (-0.2, 0.2)], GOLD)
        th.pole(s, (0, y0 + 4.9, 2.1), (0, y0 + 7.0, 2.1), 0.19, dark, 7), turned(s, (0, y0 + 6.9, 2.1), [(0.2, 0), (0.42, 0.25), (0.42, 0.5), (0.1, 0.8)], GOLD, 8)
    else:
        arm([(2.0, y0 + 7.9, 0), (2.5, y0 + 6.2, 0.6), (2.4, y0 + 6.6, 1.7)], 0.5), hand((2.4, y0 + 6.6, 1.9))
        th.pole(s, (2.4, y0 + 0.0, 1.9), (2.4, y0 + 12.6, 1.9), 0.17, GOLD, 7)
        s.hull([(2.4 + a, y0 + 12.4 + y, 1.9 + z) for a, y, z in ((0, 3.4, 0), (-0.55, 0.9, 0), (0.55, 0.9, 0), (0, 0.9, 0.18), (0, 0.9, -0.18), (0, 0, 0))], pale)
        arm([(-2.0, y0 + 7.9, 0), (-2.4, y0 + 6.2, 0.6), (-1.2, y0 + 5.6, 1.5)], 0.5)
        out = [(-1.5, 6.9), (-1.7, 3.0), (0, 0.1), (1.7, 3.0), (1.5, 6.9), (0, 7.7)]
        for grow, z, d, c_ in ((1.0, 1.75, 0.35, GOLD), (0.86, 2.1, 0.12, INDIGO)):
            th.tablet(s, [(-0.75 + x * grow, y0 + 3.9 + (y - 3.9) * grow) for x, y in out], z, d, c_, 0.1, back=True)
        s.hull([(-0.75 + x, y0 + y, 2.2 + z) for x, y, z in ((-0.16, 0.9, 0), (0.16, 0.9, 0), (-0.16, 7.1, 0), (0.16, 7.1, 0), (0, 1.0, 0.3), (0, 7.0, 0.3))], pale)
        s.add(star(1.25, (GOLD, shade(GOLD, 1.2)), 8, 0.36, 0.3, flat=False), (-0.75, y0 + 4.6, 2.25))
    return s


# ---------------------------------------------------------------- the set
# One scheme with the castle: pale stone, indigo, gold. Which house is whose shows in its shape, never in its colour.
ROOFS = (0x3B3784, 0x443F9E, 0x322E72)
PALE, FAIR, DUN = (look(w, b, 0x2F2B66, ROOFS, 0x5A50B4) for w, b in ((0xD6D0E2, 0xA9A2BE), (0xC6C0D8, 0x9A93B2), (0xDDD6DC, 0xB0A9C0)))
NOBLES = dict(MANOR=(manor, (PALE, FAIR)), TOWERS=(towers, (FAIR, DUN)), LOGGIA=(loggia, (DUN, PALE)))
GUILDS = {"Council hall": ("COUNCIL", council, draw_scales, PALE), "Explorers' guild": ("EXPLORERS", explorers, draw_compass, FAIR), "Merchants' guild": ("MERCHANTS", merchants, draw_coins, DUN),
          "Mages' guild": ("MAGES", mages, draw_moon, FAIR), "Hunters' guild": ("HUNTERS", hunters, draw_bow, DUN), "Library": ("LIBRARY", library, draw_book, PALE)}
DOORS = (0x2F2B66, 0x3F3580)


def main():
    kit, parts = Set("city_wayhaven_upper"), {}
    kit.grade = th.inner  # castle and upper city share one scheme
    for i, c in enumerate(DOORS):
        kit.mesh(f"WU_DOOR_{i + 1}", th.leaf_(c))

    def keep(key, h, room=None):
        th.taper([x for x in (h.body, h.skin, h.glow, h.green, h.room, h.inner_glow, *(q for q, *_ in h.adrift.values()))], F, B, 0.06)
        skin, count = th.settle_(h.skin, tree_of([h.body], -3)), lambda q: sum(len(f) - 2 for f in q.faces)
        if hasattr(h, "open"):  # the lining of its room goes along with the skin where that takes no extra mesh
            h.glow.add(h.inner_glow)
            h.inner_glow = Shape()
            if count(skin) + count(h.room) < 17900:
                skin.add(h.room)
                h.room = Shape()
        made = th.adrift(kit, key, h) + pieces(kit, f"{key}_WALLS", h.body) + pieces(kit, f"{key}_SKIN", skin, solid=False) + pieces(kit, f"{key}_GLOW", h.glow, solid=False)
        if h.green.verts:
            made += pieces(kit, f"{key}_GREEN", h.green, solid=False)
        if h.room.verts:
            made += pieces(kit, f"{key}_INSIDE", h.room, solid=False)
        if h.inner_glow.verts:
            made += pieces(kit, f"{key}_INSIDE_GLOW", h.inner_glow, solid=False)
        if room:
            s, body, g, fire = room
            made += pieces(kit, f"{key}_INSIDE_ROOM", th.settle_(s, tree_of([body])))
            for tag, shape, how in (("INSIDE_HEARTH", body, {}), ("INSIDE_LAMPS_GLOW", g, dict(solid=False, effect="Lamp")), ("INSIDE_FIRE_GLOW", fire, dict(solid=False, anim="Flicker", effect="Fire", pivot=(-17.2, 0.4, -0.6)))):
                if shape.verts:
                    kit.mesh(f"{key}_{tag}", shape, **how)
                    made.append(f"{key}_{tag}")
        return made

    def furnish(name, k):
        """A room's meshes: what is seen, the solids in it with the places for goods, and its lamps."""
        s, solids, lamps, goods = ROOMS[name](k)
        th.taper([s, solids], F, B, 0.06)  # the room narrows towards the back as its house does, so what hangs on a side wall must follow it
        narrow = lambda at: (at[0] * (1 - 0.06 * (F - at[2]) / (F - B)), at[1], at[2])  # noqa: E731
        made = pieces(kit, f"WU_{name}", th.settle_(s, tree_of([solids])), 9500, solid=False)
        kit.mesh(f"WU_{name}_BLOCKS", solids)
        for slot, at, size, stand_in, yaw in goods:
            kit.show(f"WU_{name}_BLOCKS", slot, narrow(at), size, stand_in, yaw)
        lamps = [narrow(at) for at in lamps]
        return [*made, f"WU_{name}_BLOCKS"], lamps

    for name, one in (("CHART", goods_chart()), ("RELIC", goods_relic()), ("BLADE", goods_blade())):
        kit.mesh(f"WU_GOODS_{name}", one, solid=False)
    for wide in (SMALL, LARGE):
        for part, one in zip(("FOOT", "LEFT", "RIGHT"), house_walls(wide)):
            kit.mesh(f"WU_OPEN_{wide}_{part}", one)
    for n in (7, 11):
        kit.mesh(f"WU_BACK_STEPS_{n}", back_steps(n))
    kit.mesh("WU_HUNG_LAMP_GLOW", lamp_light(), solid=False, effect="Lamp")
    kit.mesh("WU_GATEPOST", th.settle_(gatepost()))
    s, g, v = homes.end_wall(FAIR)
    kit.mesh("WU_END", th.settle_(s), solid=False)
    kit.mesh("WU_END_GLOW", g, solid=False)
    kit.mesh("WU_END_GREEN", v, solid=False)
    s, g, v = end_hung(FAIR)
    kit.mesh("WU_END_HUNG", th.settle_(s), solid=False)
    kit.mesh("WU_END_HUNG_GLOW", g, solid=False)
    th.stones(s := Shape(), (-HALL / 2 + 0.4, HALL / 2 - 0.4), (-9.5, -0.9), 0, shade(th.STONE_PALE, 0.8), 2.1, 4.4)
    th.course(s, -HALL / 2 + 0.3, HALL / 2 - 0.3, -0.9, 0.9, 0, 0.45, th.STONE_PALE, 4.0, gold=True)
    kit.mesh("WU_BACK", s, solid=False)
    kit.mesh("WU_SPHERE", star(1.1, (BRASS, shade(BRASS, 0.8)), 8, 0.5, 0.5, flat=False), solid=False)
    kit.mesh("WU_SPHERE_RING", hoop(3.6, 0.3, 6, BRASS, flat=False, sides=36), solid=False, smooth=40)
    kit.mesh("WU_SPHERE_LEVEL", hoop(3.0, 0.26, 4, BRASS, sides=36), solid=False, smooth=40)
    kit.mesh("WU_SIGN_ARM", sign_arm(), solid=False)

    every = [r for r in json.loads((ROOT / "assets/source/world/continent/wayhaven.json").read_text(encoding="utf-8"))["rows"] if r["row"] == "upper rows"]
    homes.neighbours(every)

    def put_(mesh, r, y, scale=1.0, at=(0, 0, 0), yaw=0):
        x, z = spot(r, at[0] * scale, at[2] * scale)
        kit.place(mesh, x, z, r["yaw"] + yaw, y=y + at[1] * scale, scale=round(scale, 4))

    # The shrines are those of the lower city.
    kit.mesh("WU_SHRINE_FLOOR", homes.shrine_floor())
    for side, name in ((-1, "LEFT"), (1, "RIGHT")):
        kit.mesh(f"WU_SHRINE_{name}", homes.shrine_side(side))
    kit.mesh("WU_SHRINE_BACK", homes.shrine_back())
    kit.mesh("WU_SHRINE_GLOW", homes.shrine_light(), solid=False)
    kit.mesh("WU_SHRINE_ROOF", homes.crown(homes.eaves(16.4, 15, 11.9), 9.5, (0.34, 0.3), (homes.INDIGO, homes.VIOLET), 2, 1.6, swoop=0.5, tips=False))
    o = [(math.sin(t) * 7, math.cos(t) * 7) for t in np.radians(np.arange(-180, 180, 30))]
    kit.mesh("WU_SHRINE_SPIRE", homes.crown(o, 13, (0.04, 0.04), (homes.VIOLET, homes.INDIGO), 3, 0, swoop=0.2), solid=False)
    kit.mesh("WU_SHRINE_RING", hoop(6.2, 0.7, 8, flat=False, sides=28), solid=False)
    kit.mesh("WU_SYMBOL", homes.symbol(), solid=False)
    kit.mesh("WU_BOWL", homes.bowl())
    for part, at in dict(WU_SHRINE_LEFT=(0, 0, 0), WU_SHRINE_RIGHT=(0, 0, 0), WU_SHRINE_BACK=(0, 0, 0), WU_SHRINE_GLOW=(0, 0, 0), WU_SHRINE_ROOF=(0, 22.9, 0), WU_SYMBOL=(0, 11.4, -7.4), WU_SHRINE_RING=(0, 11.4, -7.4), WU_BOWL=(0, 0, -1)).items():
        kit.fit("WU_SHRINE_FLOOR", part, at)

    th.foundations(kit, "WU_BASE", every, ground, True)
    # Where two houses of a row stand a little apart, a pier of the same stone closes the slit between them.
    block(s := Shape(), (0, -3, 0), (2.7, 15.4, 12.0), 0x9A93B2, 0.1)
    s.hull([(x, 12.4 + h, z) for h, w, d in ((0, 1.35, 6.2), (0.5, 1.35, 6.2), (1.7, 0.1, 5.0)) for x in (-w, w) for z in (-d, d)], th.STONE_PALE)
    kit.mesh("WU_JOINT", s)
    for r in every:
        b = r["next"][1]
        if b:
            p, q = np.array(spot(r, r["wide"] / 2, -1.6)), np.array(spot(b, -b["wide"] / 2, -1.6))
            turn_ = (b["yaw"] - r["yaw"] + 180) % 360 - 180
            kit.place("WU_JOINT", *((p + q) / 2), r["yaw"] + turn_ / 2, y=max(r["base"], b["base"]))
    n, ends, drops = 0, 0, []
    for r in sorted(every, key=lambda r: (r["radius"], r["outward"], r["yaw"])):
        if r["kind"] == "faith":
            floor = r["base"]
            put_("WU_SHRINE_FLOOR", r, floor), homes.shrine_steps(kit, "WU_SHRINE_STEPS", r, floor, put_), put_("WU_SHRINE_SPIRE", r, floor, at=(0, 35.5, 0))
            continue
        floor, porch = r["base"], 0.0
        if r["kind"] == "guild":
            key, build, draw, k = GUILDS[r["name"]]
            wide = HALL
            scale = r["wide"] / wide
            if key not in parts:
                th.reseed(200 + len(parts))
                h = build(k)
                parts[key] = keep(f"WU_{key}", h, guild_room(key, k, draw)), h
                kit.mesh(f"WU_SIGN_{key}", sign_board(draw), solid=False)
            made, h = parts[key]
            for side in (-1, 1):
                put_("WU_SIGN_ARM", r, floor, scale * 1.25, (side * 4.9 / 1.25, 11.6 / 1.25, F / 1.25)), put_(f"WU_SIGN_{key}", r, floor, scale * 1.25, (side * 4.9 / 1.25, 11.7 / 1.25, F / 1.25 + 2.3))
            if hasattr(h, "sphere"):
                for m in ("WU_SPHERE", "WU_SPHERE_RING", "WU_SPHERE_LEVEL"):
                    put_(m, r, floor, scale, h.sphere)
        else:
            wide = SMALL if r["wide"] <= 38 else LARGE
            scale, name = r["wide"] / wide, list(NOBLES)[n % 3]
            room = OPEN.get(n)
            key = f"{name}_{wide}_{'AB'[n // 3 % 2]}" + ("_OPEN" if room else "")
            if key not in parts:
                th.reseed(100 + len(parts))
                h = NOBLES[name][0](NOBLES[name][1][n // 3 % 2], wide, bool(room))
                parts[key] = keep(f"WU_{key}", h), h
            made, h = parts[key]
            porch = h.porch
            if room:
                inside, lamps = furnish(room, h.look)
                for at in lamps:
                    put_("WU_HUNG_LAMP_GLOW", r, floor, scale, at)
                made = [*made, *inside, *(f"WU_OPEN_{wide}_{part}" for part in ("FOOT", "LEFT", "RIGHT"))]
                bx = GATES_BACK[wide] * 0.94
                deep = max(floor - ground(*spot(r, (bx + q) * scale, (B - 2) * scale)) for q in (-12, -8, 8, 12)) / scale
                put_(f"WU_BACK_STEPS_{7 if deep < 7 * 0.62 else 11}", r, floor, scale, (bx, 0, B))
            else:
                put_(f"WU_DOOR_{n % 2 + 1}", r, floor, scale, (-th.DOOR[0] / 2 + 0.03, 0.05, F + 0.02))
            for side in (-1, 1):
                put_("WU_GATEPOST", r, floor, scale, (side * (11.4 if room else 8.9), 0, F + (4.3 if room and wide == SMALL else 3.2)))
            n += 1
        for m in made:
            put_(m, r, floor, scale)
        out = F + (porch or 1.6)
        down = homes.way_to_street(r, floor, 0, out, 1, scale, wide=5)
        drops.append(round(down[0], 1))
        way = th.way_down(kit, "WU_STEPS", down, lambda k_, rise: th.stair(Shape(), 12.4, k_, th.shade(th.STONE_PALE, 0.86), rise))
        if way:
            put_(way[0], r, floor, scale, (0, way[1], out))
        if min(ground(*spot(r, x, B - 3)) for x in (-12, 0, 12)) < floor - 2:  # its back stands clear of the slope: laid stone there too
            put_("WU_BACK", r, floor, r["wide"] / HALL, (0, 0, (B - 0.35) * HALL / r["wide"]), 180)
        for side in (-1, 1):
            if not r["next"][side]:
                half = (wide / 2 - 0.5) * 0.97
                for m in ("WU_END", "WU_END_GLOW", "WU_END_GREEN") if side < 0 else ("WU_END_HUNG", "WU_END_HUNG_GLOW"):  # so the two sides of an alley differ
                    put_(m, r, floor, scale, (side * (half + 0.03), 0, (F + B) / 2), side * (90 + math.degrees(math.atan(wide / 2 * 0.06 / (F - B)))))
                ends += 1
    print("ENDS", ends, "UPPER", sorted(parts), "LONGEST WAY DOWN", max(drops, default=0))
    muster(kit)
    kit.free(*kit.meshes)  # they stand at the heights worked out here
    kit.finish()


if __name__ == "__main__":
    main()
