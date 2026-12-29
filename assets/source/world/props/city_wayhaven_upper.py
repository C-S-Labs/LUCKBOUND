"""Wayhaven's upper city, between the Upper gate and the chasm: the houses of its great families, the halls of its five guilds, and its shrines.

The same kit as the lower city (townhouse.py), at the same size for a 5-stud player; what sets it apart is breadth, a third floor, pillars at the
door and quieter colours. Three designs of noble house share two widths (36 and 42). Every guild hall can be entered, and tells its guild by its outline:
a clock tower for the Council, an observatory for the Explorers, a crown of gables for the Merchants, a loose top floor under a spire for the Mages, one
great gable ribbed with horn for the Hunters.

A house faces +Z; local Y = 0 is its floor, set as in city_wayhaven_homes.py. Where things stand comes from continent/wayhaven.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from prop_tools import ROOT, Set, Shape, ground
import city_wayhaven_homes as homes
import townhouse as th
from city_wayhaven import GOLD, SLAB, hoop
from city_wayhaven_homes import spot
from city_wayhaven_outside import notice_board
from city_wayhaven_trades import counter, open_front, plate, disc, sign_arm, sign_board
from fittings import (BRASS, IRON, OAK_DARK, axe, barrel, block, book, candle, chain, chair, chest, lantern, pieces, put, rug, shelves, shield, stool,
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
    h.core((-wide / 2 - 0.6, wide / 2 + 0.6), (-22, -0.02), (F, F + out + 0.7), th.PLINTH)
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


def ground_floor(h, xs):
    """Laid stone with tall arched windows, and the pillared way in."""
    h.footing()
    h.low(0, [(x, 3.0, 4.6, 1.5, abs(x) > 12) for x in xs], lamps=False)
    portico(h)
    h.band(h.y[1] + 0.05, proud=0.6, high=0.9)


def spread(e, n, clear):
    """n places on each side of the middle, evenly spaced between the porch and the corner."""
    a = clear + (e - clear) * (np.arange(n) + 0.5) / n
    return [*(-a[::-1]), *a]


# ---------------------------------------------------------------- the great families
def manor(k, wide):
    """Three floors, a front that steps forward in the middle under its own gable, and dormers to either side."""
    h = House(wide, k, (GROUND, UPPER, UPPER - 1))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    xs = spread(e - 0.8, 2 if wide > 38 else 1, 7.4)
    ground_floor(h, xs)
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


def towers(k, wide):
    """A tower at either end and a balcony along the whole front between them."""
    h = House(wide, k, (GROUND, UPPER))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    inner = e - 8.6
    ground_floor(h, [x for x in spread(inner, 1, 7.0) if wide > 38])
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
        th.round_tower(h, (side * (e - 4.4), F - 2.4), 4.9, y + 7.6 + (side > 0) * 3.4, 15, 12, (3.4, 14.4, 23.6), GROUND - 0.7)
    th.chimney(s, g, -4.0, -6, y + 8, 8, k)
    return h


def loggia(k, wide):
    """Its top floor is open to the street behind a row of pillars, with plants and a view."""
    h = House(wide, k, (GROUND, UPPER))
    s, g, v, e = h.skin, h.glow, h.green, h.half
    xs = spread(e - 0.8, 2 if wide > 38 else 1, 7.4)
    ground_floor(h, xs)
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
        if rng.random() < 0.55:
            th.greens(v, [(a + 0.6, y + 2.8, F - 0.5), (b - 0.6, y + 2.8, F - 0.5)], 26, 7, 0.8, 0.45)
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


def guild_room(name, k):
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
        for x in (-1.6, 1.6):  # the scales on the wall behind
            turned(s, (x, 7.2, -9.9), [(0.1, 0), (0.75, 0.25), (0.8, 0.32)], BRASS, 14), th.pole(s, (x, 7.4, -9.9), (x, 9.6, -9.9), 0.04, IRON, 4)
        th.pole(s, (-1.9, 9.6, -9.9), (1.9, 9.6, -9.9), 0.1, BRASS, 6), th.pole(s, (0, 9.4, -10.4), (0, 10.6, -9.9), 0.16, BRASS, 6)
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
    kit.mesh("WU_STEPS", th.treads(Shape(), 12.4, 9, th.STONE_PALE))

    def keep(key, h, room=None):
        th.taper([x for x in (h.body, h.skin, h.glow, h.green, h.room, h.inner_glow, *(q for q, *_ in h.adrift.values()))], F, B, 0.06)
        made = th.adrift(kit, key, h) + pieces(kit, f"{key}_WALLS", h.body) + pieces(kit, f"{key}_SKIN", th.settle_(h.skin, tree_of([h.body], -3)), solid=False) + pieces(kit, f"{key}_GLOW", h.glow, solid=False)
        if h.green.verts:
            made += pieces(kit, f"{key}_GREEN", h.green, solid=False)
        if h.room.verts:
            made += pieces(kit, f"{key}_INSIDE", h.room, solid=False) + pieces(kit, f"{key}_INSIDE_GLOW", h.inner_glow, solid=False)
        if room:
            s, body, g, fire = room
            made += pieces(kit, f"{key}_INSIDE_ROOM", th.settle_(s, tree_of([body])))
            for tag, shape, how in (("INSIDE_HEARTH", body, {}), ("INSIDE_LAMPS_GLOW", g, dict(solid=False, effect="Lamp")), ("INSIDE_FIRE_GLOW", fire, dict(solid=False, anim="Flicker", effect="Fire", pivot=(-17.2, 0.4, -0.6)))):
                if shape.verts:
                    kit.mesh(f"{key}_{tag}", shape, **how)
                    made.append(f"{key}_{tag}")
        return made

    s, g, v = homes.end_wall(FAIR)
    kit.mesh("WU_END", th.settle_(s), solid=False)
    kit.mesh("WU_END_GLOW", g, solid=False)
    kit.mesh("WU_END_GREEN", v, solid=False)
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

    n, ends, drops = 0, 0, []
    for r in sorted(every, key=lambda r: (r["radius"], r["outward"], r["yaw"])):
        if r["kind"] == "faith":
            floor = r["high"] + 0.35
            put_("WU_SHRINE_FLOOR", r, floor), put_("WU_SHRINE_SPIRE", r, floor, at=(0, 35.5, 0))
            continue
        floor, porch = homes.front_ground(r), 0.0
        if r["kind"] == "guild":
            key, build, draw, k = GUILDS[r["name"]]
            wide, floor = HALL, max(floor, r["high"]) + 0.35
            scale = r["wide"] / wide
            if key not in parts:
                th.reseed(200 + len(parts))
                h = build(k)
                parts[key] = keep(f"WU_{key}", h, guild_room(key, k)), h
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
            key = f"{name}_{wide}_{'AB'[n // 3 % 2]}"
            floor += 0.35
            if key not in parts:
                th.reseed(100 + len(parts))
                h = NOBLES[name][0](NOBLES[name][1][n // 3 % 2], wide)
                parts[key] = keep(f"WU_{key}", h), h
            made, h = parts[key]
            porch = h.porch
            put_(f"WU_DOOR_{n % 2 + 1}", r, floor, scale, (-th.DOOR[0] / 2 + 0.03, 0.05, F + 0.02))
            n += 1
        for m in made:
            put_(m, r, floor, scale)
        low = min(ground(*spot(r, x * scale, (F + porch + z) * scale)) for x in (-5, 0, 5) for z in (3, 6, 9))
        first = 2 if not porch else 0
        for i in range(max(0, math.ceil((floor - low - first * 0.55) / 5.6))):
            put_("WU_STEPS", r, floor, scale, (0, -(first + 9 * i) * th.SIZE["step"][0], F + porch + first + 9 * i))
            drops.append(round(floor - low, 1))
        for side in (-1, 1):
            if not r["next"][side]:
                half = (wide / 2 - 0.5) * 0.97
                for m in ("WU_END", "WU_END_GLOW", "WU_END_GREEN"):
                    put_(m, r, floor, scale, (side * (half + 0.03), 0, (F + B) / 2), side * (90 + math.degrees(math.atan(wide / 2 * 0.06 / (F - B)))))
                ends += 1
    print("ENDS", ends, "UPPER", sorted(parts), "LONGEST WAY DOWN", max(drops, default=0))
    kit.free(*kit.meshes)  # they stand at the heights worked out here
    kit.finish()


if __name__ == "__main__":
    main()
