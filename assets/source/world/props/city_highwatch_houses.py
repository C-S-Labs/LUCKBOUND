"""Highwatch's houses: every lot of the fortress in Stormreach. Homes, guard houses, barracks, armouries, shops, crafts, stores, two inns
and two shrines.

The town lives under lightning. Every house is split: a heavy foot, a dark gap with stone brackets, and an upper storey that sits out over it
under a roof like a blade. Copper brings the strike down from the rods, dead and cold; light shows only where a smith or a shrine uses it. What
stands between two houses joins them into one line of defence: joints() at the end. All of it is flat facets with cut corners; nothing here is round but the
insulators.

One plan fits all, 28 wide and 18 deep, so that any top can stand on any foot. Closed homes are a foot with a porch at the level of the
street, however far that is below the floor. Everything else is a room of separate walls. In the room z = 0 is the front, inside is
negative and y = 0 the floor. Tops are drawn round their own middle. Places come from continent/highwatch.json.
"""
import json, math, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from palettes import TOWNS, WARM
import fittings as fit
from build_land import paving  # noqa: E402
from prop_tools import ROOT, Set, Shape, ground, turn
from city_wayhaven_trades import cut_box, plate, slab, stock
from town_wayhaven import lathe, shade

T = TOWNS["highwatch"]
PALE, FOOT, STONE, COPPER, DEEP, WOOD, LIGHT = (T[k] for k in ("PALE", "FOOT", "STONE", "METAL", "DEEP", "WOOD", "LIGHT"))
SLATE, BONE, STEEL, MIST = T["WALLS"]
NAVY, TEAL, VIOLET, VERDI = T["ROOFS"]
AMBER, FLAME = T["ACCENT"]
EDGE = shade(STONE, 0.9)  # dressed stone of frames and corners; PALE is only for blades that meet the sky
PANE, NIGHT, STRAW, HIDE = 0xB57B3A, 0x26303F, 0xC9A866, 0x9A6B48
LIME, LEAF = shade(BONE, 0.97), (shade(COPPER, 0.78), shade(COPPER, 0.66))  # pale walls; the leaves of doors
EARTH = (0x6E6048, 0x61543F)  # bare soil
TIMBER, IRON = shade(WOOD, 1.6), 0x3A3F4C  # furniture and tools
WALL, GAP, DEPTH, HALF = 16.2, 1.4, 18.0, 12.4  # a room's height, the gap over it, its depth and half its width
FOOT_A, FOOT_B = 10.0, 13.6  # heights of the two closed feet
EAVE = 7.5  # height of a hanging storey
SLITS = (-10, -7, 7, 10)  # where every front has its windows, so that one mesh of light fits them all
DOWN = -24
rng = np.random.default_rng(71)


def tone(color, spread=0.05):
    return shade(color, rng.uniform(1 - spread, 1 + spread))


# ---------------------------------------------------------------- small builders
def plates(s, quad, cols, rows, color, lift=0.35, gap=0.12, skew=0.0, spread=0.06):
    """Raised, bevelled plates over a flat four-sided face: bottom left, bottom right, top right, top left as seen from outside. skew leans
    the seams between them. color: one, or a list used in turn. Each is worn differently. They have no upper edge face: it hardly ever shows, and there are many."""
    a, b, c, d = (np.array(p, float) for p in quad)
    n = np.cross(b - a, d - a)
    n = n / np.linalg.norm(n)
    colors = [color] if isinstance(color, int) else color

    def at(u, v):
        return (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v

    def cut(i, v):
        return i / cols + (skew * (v - 0.5) if 0 < i < cols else 0)
    for j in range(rows):
        v0, v1 = j / rows, (j + 1) / rows
        high = np.linalg.norm(at(0.5, v1) - at(0.5, v0))
        for i in range(cols):
            back, front, out = [], [], lift * rng.uniform(0.6, 1) * rng.uniform(0.75, 1.12, 4)
            for v, k, inner in ((v0, i, 1), (v0, i + 1, -1), (v1, i + 1, -1), (v1, i, 1)):
                wide = max(np.linalg.norm(at(1, v) - at(0, v)), 0.3)
                up = 1 if v == v0 else -1
                for ring, g in ((back, gap), (front, gap + 0.22)):
                    e = min(g * rng.uniform(0.7, 1.5) / wide, 0.3 / cols)
                    ring.append(at(cut(k, v) + inner * e, v + up * min(g / high, 0.2) / rows))
            q = tone(colors[(i + j) % len(colors)], spread)
            s.poly([*back, *(p + n * h for p, h in zip(front, out))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], [q, shade(q, 0.86), shade(q, 0.95), shade(q, 0.95)])
    return s


def shards(s, foot, tip, color, lift=0.4, spread=0.07):
    """Long three-sided plates from the points along a foot, left to right as seen from outside, to one tip."""
    tip, colors = np.array(tip, float), [color] if isinstance(color, int) else color
    for k, (a, b) in enumerate(zip(foot, foot[1:])):
        a, b = np.array(a, float), np.array(b, float)
        n = np.cross(b - a, tip - a)
        n = n / np.linalg.norm(n) * lift * rng.uniform(0.6, 1)
        m, q = (a + b + tip) / 3, tone(colors[k % len(colors)], spread)
        back = [p + (m - p) * 0.03 for p in (a, b, tip)]
        s.poly([*back, *(p + (m - p) * 0.09 + n for p in back)], [(3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], [q, shade(q, 0.86), shade(q, 1.08), shade(q, 0.94)])
    return s


def along(a, b, n):
    return [tuple(np.array(a, float) + (np.array(b, float) - np.array(a, float)) * k / n) for k in range(n + 1)]


def cut_ring(half, y, c, at=(0, 0)):
    """A level rectangle with cut corners, from its front left corner round by the right."""
    x, z = half
    return [(p + at[0], y, q + at[1]) for p, q in ((c - x, z), (x - c, z), (x, z - c), (x, c - z), (x - c, -z), (c - x, -z), (-x, c - z), (-x, z - c))]


def mass(s, y0, y1, lo, hi, color, front=(4, 2), side=(3, 2), back=None, c=1.4, trim=EDGE, at=(0, 0), over=(0, 0), lift=0.35, skew=0.05, bare=0.0, caps=True):
    """A block of wall that may lean: a dark core whose cut corners show as trims between the plates on its faces. back defaults to
    fewer plates than the front. bare leaves the lowest part, which is under the ground, without plates. caps are its two level faces, left out where nothing shows them."""
    ring = [cut_ring(lo, y0, c, at), cut_ring(hi, y1, c, (at[0] + over[0], at[1] + over[1]))]
    core, back = shade(color if isinstance(color, int) else color[0], 0.74), back or (max(1, front[0] // 2), front[1])
    s.poly(ring[0] + ring[1], [(k, (k + 1) % 8, (k + 1) % 8 + 8, k + 8) for k in range(8)] + ([tuple(range(7, -1, -1)), tuple(range(8, 16))] if caps else []), [core, trim] * 4 + [core] * (2 * caps))
    low = [tuple(np.array(p) + (np.array(q) - np.array(p)) * bare) for p, q in zip(*ring)]
    for k, grid in ((0, front), (2, side), (4, back), (6, side)):
        if grid[0]:
            j = (k + 1) % 8
            plates(s, (low[k], low[j], ring[1][j], ring[1][k]), *grid, color, lift, skew=skew if k % 4 else -skew)
    return s


def belt(s, half, y, color, c=1.4, at=(0, 0), caps=False):
    """A flat course round a block; y is its two heights. caps close it, where someone can stand on it."""
    return s.poly(cut_ring(half, y[0], c, at) + cut_ring(half, y[1], c, at), [(k, (k + 1) % 8, (k + 1) % 8 + 8, k + 8) for k in range(8)] + ([tuple(range(7, -1, -1)), tuple(range(8, 16))] if caps else []), color)


def port(s, x, y, wide, high, z, frame=EDGE, glass=None, out=0.8, rim=0.4, lean=None):
    """A narrow window with a slanting head in a deep frame, facing +Z. z is the wall; the pane stands 0.4 before it, with its bars. Without a glass
    given, one room in three has a lamp burning."""
    glass = glass or (PANE if rng.random() < 0.34 else NIGHT)
    w, lean = wide / 2, (1 if x > 0 else -1) if lean is None else lean
    head = (high - wide * 0.45, high + wide * 0.45)[:: 1 if lean > 0 else -1]
    inner = [(x - w, y), (x + w, y), (x + w, y + head[1]), (x - w, y + head[0])]
    outer = [(x - w - rim, y - rim), (x + w + rim, y - rim), (x + w + rim, y + head[1] + rim * 1.5), (x - w - rim, y + head[0] + rim * 1.1)]
    pts = [(p, q, d) for ring, d in ((outer, z - 0.1), (outer, z + out), (inner, z + out), (inner, z + 0.4)) for p, q in ring]
    faces, colors = [], []
    for k in range(4):
        j = (k + 1) % 4
        for i, c in ((0, 0.85), (4, 1), (8, 0.6)):
            if (i, k) != (0, 2):  # the edge that only shows from straight above
                faces.append((k + i, j + i, j + i + 4, k + i + 4))
                colors.append(shade(frame, c))
    s.poly(pts, faces + [(12, 13, 14, 15)], colors + [glass])
    b, m, d = 0.07 + wide * 0.02, y + high * 0.52, z + 0.62  # the bars: one stem, one crosspiece that leans like the head
    s.poly([(x - b, y, d), (x + b, y, d), (x + b, y + high, d), (x - b, y + high, d)], [(0, 1, 2, 3)], IRON)
    return s.poly([(x - w, m - lean * 0.2, d), (x + w, m + lean * 0.2, d), (x + w, m + 2 * b + lean * 0.2, d), (x - w, m + 2 * b - lean * 0.2, d)], [(0, 1, 2, 3)], IRON)


def turned(s, one, yaw, at=(0, 0, 0)):
    return s.add(one, at, yaw)


def fin(s, x, z, yaw, y0, y1, r0, r1, thick=0.8, color=EDGE):
    """A buttress like an axe blade that sweeps out to its foot: its edge looks along +Z before it is turned, r0 out at the foot, r1 at the top."""
    one, n = Shape(), 3
    pts = [(a, y0 + (y1 - y0) * k / n, b) for k in range(n + 1) for a, b in ((-thick, 0), (0, r1 + (r0 - r1) * (1 - k / n) ** 2.4), (thick, 0))]
    faces, colors = [(2, 1, 0), (3 * n, 3 * n + 1, 3 * n + 2)], [color, color]
    for k in range(n):
        faces += [(3 * k, 3 * k + 1, 3 * k + 4, 3 * k + 3), (3 * k + 1, 3 * k + 2, 3 * k + 5, 3 * k + 4)]
        colors += [shade(color, 0.92 + 0.03 * k), shade(color, 1.02 - 0.03 * (k % 2))]
    return s.add(one.poly(pts, faces, colors), (x, 0, z), yaw)


def rod(s, x, y, z, high, lean=(0, 0)):
    """A copper rod with two bell insulators, where the lightning is let in."""
    foot, tip = np.array((x, y, z), float), np.array((x + lean[0], y + high, z + lean[1]))
    s.hull([foot + (a, 0, b) for a in (-0.4, 0.4) for b in (-0.4, 0.4)] + [tip], COPPER)
    for t, r in ((0.1, 1.3), (0.3, 1.0)):
        lathe(s, foot + (tip - foot) * t, [(r, 0), (r * 0.8, r * 0.42), (r * 0.3, r * 0.8)], lambda i, k: (PALE, VERDI)[i], 7)
    return s


def tube(s, pts, thick, color, sides=3):
    """A thin line bent through points: wires, ropes, curls of light."""
    pts, n = [np.array(p, float) for p in pts], len(pts)
    thick = [thick] * n if isinstance(thick, (int, float)) else thick
    verts = []
    for k, p in enumerate(pts):
        d = pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]
        d = d / np.linalg.norm(d)
        a = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
        a = a / np.linalg.norm(a)
        b = np.cross(a, d)
        verts += [p + (a * math.cos(q) + b * math.sin(q)) * thick[k] for q in np.linspace(0, 2 * math.pi, sides + 1)[:-1]]
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i)[::-1] for k in range(n - 1) for i in range(sides)]
    return s.poly(verts, faces + [tuple(range(sides)), tuple(range(n * sides - 1, (n - 1) * sides - 1, -1))], color)


def spiral(at, r, high, turns, n=16, squeeze=1.0):
    """Points of a coil that climbs from a point; squeeze is its width at the top."""
    return [(at[0] + math.sin(a) * w, at[1] + high * k / n, at[2] + math.cos(a) * w) for k in range(n + 1) for a, w in ((2 * math.pi * turns * k / n, r * (1 + (squeeze - 1) * k / n)),)]


def cask(s, at, r, high, color=WOOD, tilt=None, sides=12):
    """A round, bellied cask with two hoops. tilt lays it over: (pitch, roll)."""
    one = Shape()
    rings = [(0.78, 0), (0.93, 0.18), (1.03, 0.2), (1.03, 0.33), (1.03, 0.67), (1.03, 0.8), (0.93, 0.82), (0.78, 1)]
    lathe(one, (0, 0, 0), [(q * r, h * high) for q, h in rings], lambda i, k: COPPER if i in (2, 4) else shade(color, 0.92 + 0.16 * (k * 7 % 5) / 4), sides)
    if tilt:
        one.verts = [tuple(v) for v in Shape._set(one.verts, (0, 0, 0), 0, *tilt)]
    return s.add(one, at)


def ribbon(s, pts, wide, colors, across=(1, 0, 0), thick=0.14):
    """Cloth or a shaving that runs through points."""
    w = np.array(across, float) * wide / 2
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = np.array(a, float), np.array(b, float)
        n = np.cross(b - a, w)
        n = n / np.linalg.norm(n) * thick / 2
        s.hull([p + i * w + j * n for p in (a, b) for i in (-1, 1) for j in (-1, 1)], colors[k % len(colors)])
    return s


def strap(s, x, y0, y1, z, clamps=2, wide=0.5):
    """A copper conductor down a wall that faces +Z, held off it by insulators."""
    slab(s, (x - wide / 2, x + wide / 2), (y0, y1), (z + 0.55, z + 0.85), COPPER)
    for k in range(clamps):
        y = y0 + (y1 - y0) * (k + 0.5) / clamps
        s.hull([(x + a, y + b, z + d) for a, b in ((-0.75, 0), (0.75, 0), (0, 0.55), (0, -0.55)) for d in (0, 1.15)], PALE)
    return s


def rafter(s, a, b, high, wide, color=EDGE):
    """The bright edge of a roof: a strip on edge from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    side = np.cross(b - a, (0, 1, 0))
    side = side / np.linalg.norm(side) * wide / 2
    return s.hull([p + q * side + (0, y, 0) for p in (a, b) for q in (-1, 1) for y in (-high * 0.4, high * 0.6)], color)


def brackets(s, half, y, color=EDGE, step=3.05):
    """What carries a storey that sits out over the one below: a dark recess, and stone brackets in a row as under a battlement. y is the top of the
    foot and the underside of the storey. The recess shows from inside a room too."""
    (y0, y1), (x, z) = y, half
    for r, way in ((0.95, 1), (1.25, -1)):
        s.poly(cut_ring((x - r, z - r), y0, 1) + cut_ring((x - r, z - r), y1, 1), [(k, (k + 1) % 8, (k + 1) % 8 + 8, k + 8)[::way] for k in range(8)], shade(DEEP, 0.7))
    s.poly(cut_ring((x - 1.25, z - 1.25), y0 + 0.04, 1) + cut_ring((x + 0.1, z + 0.1), y0 + 0.04, 1), [f for k in range(8) for f in ((k, k + 8, (k + 1) % 8 + 8, (k + 1) % 8), (k, (k + 1) % 8, (k + 1) % 8 + 8, k + 8))], shade(DEEP, 0.8))  # its floor, seen from above and below
    for f in range(4):
        one, (w, d) = Shape(), ((x, z), (z, x))[f % 2]
        n = round((2 * w - 1.6) / step)
        for k in range(n):
            m, a = (k + 0.5 - n / 2) * (2 * w - 1.6) / n, 0.62
            side = [(y1, d - 1), (y1, d + 0.12), (y1 - 0.5, d + 0.12), (y0, d - 0.62), (y0, d - 1)]
            one.poly([(m + q, *p) for q in (-a, a) for p in side], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), (2, 7, 6, 1), (3, 8, 7, 2)], [shade(color, 0.8), shade(color, 0.9), tone(color, 0.06), shade(color, 0.7)])
        turned(s, one, 90 * f)
    return s


def ribs(s, xs, y, z, out=0.55, wide=0.9, color=EDGE):
    """Blades of stone on a wall that faces +Z: broad and deep at the foot, running out to a point under the eave."""
    for x in xs:
        s.hull([(x + a * wide, b, z + c) for a, b, c in ((-0.75, y[0], -0.05), (0.75, y[0], -0.05), (-0.7, y[0], out * 1.5), (0.7, y[0], out * 1.5), (0, y[1], -0.05), (0, y[1] - 0.4, out * 0.5), (0, y[0] + (y[1] - y[0]) * 0.45, out * 1.25))], color)
    return s


# ---------------------------------------------------------------- closed feet, porch
def footing(s, plated=STONE):
    """The dark foot of a house, worked as far down as a steep lot shows it."""
    mass(s, DOWN, -0.6, (13.9, 10.9), (13.1, 10), (shade(plated, 0.78), shade(plated, 0.66), shade(FOOT, 1.35)), (4, 2), (2, 2), (0, 0), 1.8, shade(plated, 0.95), lift=0.45, bare=0.4, skew=0.08, caps=False)
    return belt(s, (13.3, 10.2), (-0.6, 0.35), shade(EDGE, 0.94), 1.8, caps=True)


def foot_low():
    """A broad low foot with wind blades at its corners."""
    s = Shape()
    footing(s)
    mass(s, 0.35, FOOT_A, (12.9, 9.7), (12.2, 9), (SLATE, shade(SLATE, 0.92)), (6, 2), (4, 2), (3, 1), caps=False)
    belt(s, (12.5, 9.3), (FOOT_A - 0.9, FOOT_A), COPPER, caps=True)
    for x in (-9.4, 9.4):
        port(s, x, 2.4, 1.5, 4.6, 9.45)
    one = Shape()
    for x in (-6, 6):
        port(one, x, 2.4, 1.6, 4.6, 9.45)
    strap(one, 0, -8, FOOT_A - 1, 9.5, 2)
    turned(s, one, 180)
    for x, yaw in ((1, 90), (-1, -90)):
        for z in (-5.2, 5.2):
            fin(s, x * 12.2, z, yaw, -15, 8.6, 2.2, 0.5, 0.9)
        one = Shape()
        port(one, 0, 3, 1.6, 4.4, 12.55)
        slab(one, (-1.5, 1.5), (2.1, 2.6), (12.5, 13.7), EDGE)
        slab(one, (-8.6, 8.6), (0.4, 1.5), (12.5, 13.6), shade(STONE, 0.86))
        slab(one, (-8.3, 8.3), (FOOT_A - 2.3, FOOT_A - 1.7), (12.2, 13.1), shade(EDGE, 0.9))
        strap(one, 2.7, -6, FOOT_A - 0.6, 12.5, 2, 0.36)
        turned(s, one, yaw)
    return s


def foot_high():
    """A taller foot in two courses, the upper set out over the lower on blades."""
    s = Shape()
    footing(s, shade(STONE, 0.95))
    mass(s, 0.35, 5.4, (12.6, 9.4), (11.7, 8.5), (shade(STEEL, 0.86), shade(STEEL, 0.76)), (4, 1), (2, 1), caps=False)
    belt(s, (12.7, 9.5), (5.4, 6.2), COPPER)
    mass(s, 6.2, FOOT_B, (12.4, 9.1), (12.4, 9), (LIME, shade(LIME, 0.93)), (5, 2), (4, 2), (3, 1))
    for x in (-9.2, 9.2):
        port(s, x, 7.7, 1.4, 4, 9.15)
        fin(s, x * 0.9, 8.4, 0, 1, 5.4, 0.2, 1.4, 0.6)
    strap(s, 7.1, -8, FOOT_B - 0.4, 9.4, 2)
    for yaw in (90, -90, 180):
        one, q = Shape(), 9.15 if yaw == 180 else 12.4
        port(one, 4 if yaw < 180 else 0, 7.7, 1.4, 4, q)
        if yaw < 180:
            fin(one, -1.5, 12, 0, -14, FOOT_B - 1.4, 2.3, 0.6, 1)
            slab(one, (3, 5), (6.7, 7.2), (12.4, 13.5), EDGE)
            slab(one, (-8.6, 8.6), (0.4, 1.7), (12.4, 13.5), shade(STONE, 0.86))
            ribs(one, (-7.2, 6.9), (6.2, FOOT_B - 1.5), 12.35)
        turned(s, one, yaw)
    return s


def porch():
    """A door in its own blade of stone. y = 0 is its threshold, set at the height of the street: the house's floor may be far above it."""
    s = Shape()
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y, z in ((4.1, -6, 7), (5.9, -6, 7), (4.1, -6, 12.6), (5.3, -6, 12.6), (4.1, 14, 7), (5.2, 14, 7), (4.1, 14, 11.4), (4.6, 14, 11.4))], shade(EDGE, 0.93))
        plates(s, [(q * 4.25 - 0.55, 0.6, 12.35), (q * 4.25 + 0.55, 0.6, 12.35), (q * 4.25 + 0.5, 11.4, 11.6), (q * 4.25 - 0.5, 11.4, 11.6)], 1, 3, COPPER, 0.3)
    s.hull([(x, y, z) for x, y, z in ((-5.8, 12.3, 7), (5.8, 12.3, 7), (-5.8, 12.3, 12.6), (5.8, 12.3, 12.6), (-5.8, 13.6, 7), (5.8, 15.2, 7), (-5.8, 13.4, 12.9), (5.8, 15, 12.9))], NAVY)
    s.hull([(x, y, z) for x, y, z in ((-6.2, 13.7, 7), (6.2, 15.4, 7), (-6.2, 13.5, 13.2), (6.2, 15.2, 13.2), (-6.2, 14.4, 7), (6.2, 16.6, 7), (-6.2, 14.1, 13.6), (6.2, 16.3, 13.6))], EDGE)
    slab(s, (-4.2, 4.2), (-0.4, 12.4), (8, 10), DEEP)
    for q in (-1, 1):  # two leaves of a person's height, bound with iron
        a, b = sorted((q * 0.08, q * 3.3))
        plates(s, [(a, 0.15, 10), (b, 0.15, 10), (b, 8.3, 10), (a, 8.3, 10)], 1, 3, LEAF, 0.35, 0.08)
        for y in (1.5, 6.6):
            slab(s, sorted((q * 0.4, q * 3.5)), (y, y + 0.36), (10.2, 10.5), IRON)
        slab(s, sorted((q * 0.35, q * 0.62)), (3.2, 4.6), (10.3, 10.75), AMBER)
        s.hull([(q * x, y, z) for x in (3.3, 4.3) for y in (0, 9.4) for z in (9.8, 10.9 + (x > 4) * 0.4)], shade(EDGE, 0.84))  # the inner jamb
        lathe(s, (q * 7.3, 0, 12), [(1.15, -5), (1.15, 0.5), (0.85, 0.8), (0.7, 2.6), (0.95, 2.8), (0.8, 3.3), (0.1, 3.7)], lambda i, k: (shade(STONE, 0.8), STONE, SLATE, COPPER, STONE, STONE)[i], 8)  # a stone to turn a cart
    s.hull([(x, y, z) for x, y, z in ((-4.4, 8.4, 9.8), (4.4, 8.4, 9.8), (-4.4, 8.4, 11.2), (4.4, 8.4, 11.2), (-4.4, 10, 9.8), (4.4, 10.4, 9.8), (-4.4, 10, 11.5), (4.4, 10.4, 11.5))], EDGE)
    for x in (-2.6, 0, 2.6):  # slots over it
        s.hull([(x + a, y, z) for a in (-0.32, 0.32) for y in (10.5, 12) for z in (9.9, 10.5)], (NIGHT, PANE)[x == 0])
        for q in (-0.7, 0.7):
            slab(s, (x + q - 0.2, x + q + 0.2), (10.3, 12.3), (9.9, 10.9), shade(EDGE, 0.88))
    slab(s, (-5.6, 5.6), (-6, 0), (7, 12.95), shade(STONE, 0.9))
    slab(s, (-5, 5), (-6, -0.95), (12.9, 14.2), shade(STONE, 1.08))
    return s


# ---------------------------------------------------------------- the hanging storeys. y = 0 is their underside, the middle is the middle of the house
def storey(s, color, grid=(5, 1), sides=(2, 1), glass=DEEP, band=EDGE, trim=EDGE):
    """The walls of a hanging storey; the panes in its front are HH_TOP_GLOW."""
    mass(s, 0, EAVE, (12.4, 9.2), (13, 9.2), color, grid, sides, trim=trim)
    belt(s, (12.75, 9.45), (0.12, 0.9), band)
    brackets(s, (12.4, 9.1), (-GAP - 0.05, 0.12), shade(EDGE, 0.92))
    for x in (-6, 6):  # seen from the room below
        slab(s, (x - 0.5, x + 0.5), (-0.35, 0.05), (-8, 8), shade(EDGE, 0.8))
    for x in SLITS:
        port(s, x, 1.7, 1.2, 4.2, 9.2, glass=glass, lean=1)
    for yaw, z in ((90, 12.7), (-90, 12.7), (180, 9.2)):
        one = Shape()
        port(one, 0, 1.8, 1.8, 4, z)
        slab(one, (-1.7, 1.7), (0.95, 1.35), (z, z + 1.3), EDGE)
        ribs(one, (-4.7, 4.7), (0.9, EAVE - 0.1), z - 0.15)
        if yaw == 90:  # the strike comes down here from the roof
            strap(one, 2.7, 0.2, EAVE + 0.2, z - 0.15, 2, 0.36)
        turned(s, one, yaw)
    for q in (-1, 1):  # sills, with what the people of the house have put on them
        slab(s, (min(q * 5.9, q * 11.1), max(q * 5.9, q * 11.1)), (0.9, 1.3), (9.3, 10.5), EDGE)
        for x in (6.4, 8.5, 10.6):
            s.hull([(q * x + a, y, z_) for a in (-0.3, 0.3) for y, z_ in ((0.9, 9.3), (0.9, 10.3), (0.1, 9.4))], shade(EDGE, 0.8))
        for x in (-5.2, 5.2)[::q][:1]:  # brackets under the eave
            s.hull([(x + a, y, z_) for a in (-0.35, 0.35) for y, z_ in ((EAVE - 0.1, 9.3), (EAVE - 0.1, 10.5), (EAVE - 1.7, 9.4))], COPPER)
    return s


def top_glow():
    """The lamps behind the front windows of a storey."""
    s = Shape()
    for x in SLITS:
        s.poly([(x - 0.55, 1.75, 9.7), (x + 0.55, 1.75, 9.7), (x + 0.55, 6.35, 9.7), (x - 0.55, 5.35, 9.7)], [(0, 1, 2, 3)], shade(WARM, 0.8 if x in (-7, 10) else 0.62))
    return s


def top_blade():
    """The whole roof is sheared: eave and ridge climb together to a point at one end."""
    s, z, k, h, r = Shape(), 10.4, 0.3, 11.5, 2.6
    storey(s, (MIST, shade(MIST, 0.92)))

    def y(x, up=0.0):
        return EAVE + 0.7 + (x + 13.4) * k + up
    s.hull([(x, v, q) for q in (-9.1, 9.1) for x, v in ((-12.8, EAVE - 0.1), (12.8, EAVE - 0.1), (-12.8, y(-12.8)), (12.8, y(12.8)))], shade(MIST, 0.8))
    s.hull([(x, y(x, u), q) for x in (-13.6, 13.9) for u, q in ((0, z), (0.8, z), (0, -z), (0.8, -z), (h, r))], shade(NAVY, 0.7))
    for f in (1, -1):
        a = (-13.6, 13.9)[::f]
        plates(s, [(a[0], y(a[0], 0.8), f * z), (a[1], y(a[1], 0.8), f * z), (a[1], y(a[1], h), r), (a[0], y(a[0], h), r)], 6, 3 if f > 0 else 2, (NAVY, shade(NAVY, 1.25), shade(NAVY, 0.9)), 0.55, skew=0.09 * f)
        rafter(s, (13.6, y(13.6, 0.6), f * z), (13.6, y(13.6, h + 0.5), r), 1.5, 0.9)
        rafter(s, (-13.3, y(-13.3, 0.6), f * z), (-13.3, y(-13.3, h + 0.3), r), 1.2, 0.8)
    s.hull([(x, y(x, u), q) for x in (-13.8, 14) for u, q in ((-0.5, z - 0.3), (-0.5, z + 0.35), (0.75, z - 0.3), (0.75, z + 0.35))], PALE)
    for x in (-3.5, 3.2, 9.8):  # copper in the slanting strip under the eave
        plates(s, [(x - 1.4, EAVE + 0.4, 9.1), (x + 1.4, EAVE + 0.4, 9.1), (x + 1.4, y(x) - 1.1, 9.1), (x - 1.4, y(x) - 1.1, 9.1)], 1, 1, COPPER, 0.4)
    s.hull([(x, v, r + q) for x, v, w in ((-13.9, y(-13.9, h - 0.1), 0.35), (13, y(13, h - 0.1), 0.5), (-13.9, y(-13.9, h + 1.5), 0.2), (19, y(19, h + 2.6), 0.1)) for q in (-w, w)], PALE)
    one = Shape()  # the tall gable end
    port(one, -r, y(13), 2, 6.4, 13.9, out=0.6)
    turned(s, one, 90)
    return rod(s, 8.5, y(8.5, h + 0.6), r, 9, (1.6, 0))


def top_split():
    """Two halves that lean apart, and in the cleft between them the mast that takes the strike."""
    s = Shape()
    brackets(s, (12.4, 9.1), (-GAP - 0.05, 0.12), shade(EDGE, 0.92))
    slab(s, (-1.4, 1.4), (0, EAVE + 1), (-8.4, 8.3), DEEP)
    slab(s, (-0.35, 0.35), (0.3, EAVE + 5), (8.4, 9.1), COPPER)
    for y in (1.6, 4.2, 6.8):
        lathe(s, (0, y, 8.75), [(0.95, 0), (0.7, 0.45), (0.3, 0.5)], PALE, 8)
    for q, high, color, roof in ((-1, 17.5, LIME, TEAL), (1, 11, shade(LIME, 0.9), shade(TEAL, 1.15))):
        x = q * 6.9
        mass(s, 0, EAVE, (5.6, 9.2), (6, 9.2), color, (2, 1), (2, 1), c=1.0, at=(x, 0), over=(q * 0.1, 0))
        belt(s, (5.9, 9.45), (0.12, 0.9), EDGE, 1.0, (x, 0))
        slab(s, (x - 0.5, x + 0.5), (-0.35, 0.05), (-8, 8), shade(EDGE, 0.8))
        for a in (7, 10):
            port(s, a * q, 1.7, 1.2, 4.2, 9.2, glass=DEEP, lean=1)
        one = Shape()
        port(one, 0, 1.8, 1.8, 4, 12.75)
        turned(s, one, 90 * q)
        i, o, e = q * 1.1, q * 13.7, EAVE
        s.hull([(i, e + y, z) for y in (0, 1.6) for z in (-10.2, 10.2)] + [(o, e, z) for z in (-10.2, 10.2)] + [(o, e + high, z) for z in (-2, 9)], shade(roof, 0.62))
        for f in (1, -1):
            quad = [(i, e + 1.6, 10.2), (o, e + high, 9), (o, e + high, -2), (i, e + 1.6, -10.2)]
            face_ = [(i, e + 0.1, f * 10.2), (o, e + 0.1, f * 10.2)]
            shards(s, along(*face_[:: q * f], 2), (o, e + high - 0.2, 9 if f > 0 else -2), (roof, shade(roof, 0.85)), 0.45)
            rafter(s, (i, e + 1.5, f * 10.1), (o, e + high + 0.5, 9 if f > 0 else -2), 1.4, 0.9)
        plates(s, quad if q > 0 else [quad[1], quad[0], quad[3], quad[2]], 4, 3, (roof, shade(roof, 1.18), shade(roof, 0.9)), 0.5, skew=0.06)
        end = [(o, e + 0.1, 10), (o, e + 0.1, -10), (o, e + high - 0.3, -1.9), (o, e + high - 0.3, 8.9)]
        plates(s, end if q > 0 else [end[1], end[0], end[3], end[2]], 2, 1, (roof, shade(roof, 1.12)), 0.4)
        s.hull([(o + a, e + high + h, z) for h, z, w in ((-0.6, -3, 0.5), (0.7, -2.6, 0.4), (-0.6, 9.6, 0.5), (3.4, 13.5, 0.1)) for a in (-w, w)], PALE)
    slab(s, (-1.2, 1.2), (0.6, 1.4), (-7, 7), COPPER)
    slab(s, (-1.2, 1.2), (5.4, 6.2), (-7, 7), COPPER)
    s.beam((0, 1, 0), (0, 14, 0), 0.8, COPPER, 5)
    return rod(s, 0, 13.6, 0, 10)


def top_tower():
    """A second, smaller storey hangs over the first and carries a spire with its point thrown to one side."""
    s = Shape()
    storey(s, (STEEL, shade(STEEL, 1.1)), band=COPPER)
    e, k = EAVE, 0.7
    s.hull([(x * w, y, z * d) for x in (-1, 1) for z in (-1, 1) for w, d, y in ((13.6, 10.1, e), (13.6, 10.1, e + 0.8), (8.8, 6.4, e + 3.6))], shade(VERDI, 0.6))
    for f in range(4):
        one, (w, d) = Shape(), ((13.6, 10.1) if f % 2 == 0 else (10.1, 13.6))
        plates(one, [(-w, e + 0.8, d), (w, e + 0.8, d), (w - (4.8 if f % 2 == 0 else 3.7), e + 3.6, d - (3.7 if f % 2 == 0 else 4.8)), (-w + (4.8 if f % 2 == 0 else 3.7), e + 3.6, d - (3.7 if f % 2 == 0 else 4.8))], 4 if f % 2 == 0 else 2, 1, (VERDI, shade(VERDI, 0.88)), 0.45)
        slab(one, (-w - 0.15, w + 0.15), (e - 0.15, e + 0.75), (d - 0.4, d + 0.25), COPPER)
        turned(s, one, 90 * f)
    y = e + 3.6 + GAP * k  # the tower sits here; TOWER is where its lamps go
    brackets(s, (12.2 * k, 9 * k), (y - GAP * k - 0.1, y + 0.05), COPPER, 2.4)
    mass(s, y, y + EAVE * k + 1, (12.4 * k, 9.2 * k), (13 * k, 9.2 * k), (LIME, shade(LIME, 0.92)), (3, 1), (1, 1), c=1.1)
    belt(s, (12.75 * k, 9.45 * k), (y + 0.1, y + 0.7), EDGE, 1.1)
    for x in SLITS:
        port(s, x * k, y + 1.7 * k, 1.2 * k, 4.2 * k, 9.6 * k - 0.4, glass=DEEP, out=0.7, rim=0.32, lean=1)
    y += EAVE * k + 1
    n, tip, verts = 18, (5.2, y + 25, -1.8), []
    rings = ((1.1, 0), (1.1, 0.7), (0.84, 3), (0.62, 6.6), (0.44, 11), (0.27, 16), (0.11, 21.4), (0.01, 25))  # it flares at the eave and leans more the higher it goes
    for q, h in rings:
        for k in range(n):
            a, f = 2 * math.pi * (k + 0.5) / n, (h / 25) ** 1.7
            box = 1 / max(abs(math.sin(a)), abs(math.cos(a))) ** 0.45  # between a circle and the square tower under it
            verts.append((math.sin(a) * q * 9.4 * box + tip[0] * f, y + h, math.cos(a) * q * 7 * box + tip[2] * f))
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    s.poly(verts, faces + [tuple(range(n - 1, -1, -1))], [PALE if i == 0 else tone((VERDI, shade(VERDI, 1.2), shade(VERDI, 0.86))[(k + i) % 3], 0.05) for i in range(len(rings) - 1) for k in range(n)] + [shade(VERDI, 0.6)])
    for q, h in ((0.66, 6), (0.29, 15.6)):  # bands that hold it
        f = (h / 25) ** 1.7
        tube(s, [(math.sin(a) * q * 9.4 / max(abs(math.sin(a)), abs(math.cos(a))) ** 0.45 + tip[0] * f, y + h, math.cos(a) * q * 7 / max(abs(math.sin(a)), abs(math.cos(a))) ** 0.45 + tip[2] * f) for a in np.linspace(0, 2 * math.pi, n + 1) + math.pi / n], 0.38, COPPER)
    return rod(s, *(np.array(tip) - (0, 1.2, 0)), 8, (1, -0.5))


def top_fins():
    """Tall fins that cut the wind, rising to points over the street, with a low roof between them."""
    s, e = Shape(), EAVE
    storey(s, (SLATE, shade(SLATE, 1.08)), trim=shade(NAVY, 1.1))
    s.hull([(x, y, z) for x in (-13.4, 13.4) for y, z in ((e, 10.2), (e, -10.3), (e + 1, -10.3), (e + 6.4, 8.6), (e + 0.8, 10.2))], shade(VIOLET, 0.6))
    xs = (-13.2, -4.6, 4.4, 13.2)
    for a, b in zip(xs, xs[1:]):
        plates(s, [(b - 0.7, e + 1, -10.3), (a + 0.7, e + 1, -10.3), (a + 0.7, e + 6.4, 8.6), (b - 0.7, e + 6.4, 8.6)], 3, 2, (VIOLET, shade(VIOLET, 1.2), shade(VIOLET, 0.88)), 0.5, skew=0.08)
        plates(s, [(a + 0.7, e + 0.9, 10.2), (b - 0.7, e + 0.9, 10.2), (b - 0.7, e + 6.3, 8.6), (a + 0.7, e + 6.3, 8.6)], 2, 1, (shade(VIOLET, 1.1), shade(NAVY, 1.2)), 0.45, skew=0.1)
    slab(s, (-13.5, 13.5), (e - 0.2, e + 0.9), (9.9, 10.6), COPPER)
    for x, high in zip(xs, (13, 21, 11, 16.5)):
        s.hull([(x + q, e + y, z) for y, z, w in ((-3.4, 9.6, 0.5), (-0.4, -10.7, 0.5), (-2.6, 11.8, 0.2), (high * 0.55, 10.2, 0.3), (high * 0.55, 2, 0.5), (1.6, -11, 0.5)) for q in (-w, w)], shade(VIOLET, 0.8))
        s.hull([(x + q, e + y, z) for y, z, w in ((high * 0.53, 2.2, 0.5), (high * 0.53, 10.1, 0.3), (high, 11, 0.12), (high + 2.6, 14.5, 0.05)) for q in (-w, w)], shade(VIOLET, 1.05))
        for a, b in (((-2.8, 12.1, 0.8), (high * 0.55, 10.4, 1.15)), ((high * 0.55, 10.4, 1.15), (high + 2.8, 14.9, 0.15))):  # its bright cutting edge
            s.hull([(x + q, e + y, z - 0.5) for y, z, w in (a, b) for q in (-w, w)] + [(x, e + y, z + 0.9) for y, z, w in (a, b)], PALE)
    return rod(s, 0, e + 3.6, -4, 14)


def top_prow():
    """A ridge that climbs to the street and breaks out over it like the bow of a ship."""
    s, e = Shape(), EAVE
    storey(s, (LIME, shade(LIME, 0.93)))
    z0, z1 = -10.2, 10.6

    def y(z, up=0.0):
        return e + 0.6 + (z - z0) * 0.12 + up
    tip, tail = (0, y(z1) + 17, z1 + 4.5), (0, y(z0) + 8.5, z0)
    corner = [(-13.6, y(z1), z1), (13.6, y(z1), z1), (13.6, y(z0), z0), (-13.6, y(z0), z0)]
    s.hull([(x, e - 0.1, z) for x in (-13.2, 13.2) for z in (-9.4, 9.4)] + corner + [tip, tail], shade(NAVY, 0.62))
    for q in (1, -1):
        a, b = (corner[1], corner[2]) if q > 0 else (corner[3], corner[0])
        # The slope is bent: one long shard field to the tip, one to the tail.
        lo, hi = (a, b) if q > 0 else (b, a)
        if q > 0:
            shards(s, along(lo, hi, 6), tip, (shade(TEAL, 0.8), NAVY, shade(NAVY, 1.25)), 0.55)
            shards(s, [tail, tip], hi, NAVY, 0.4)
        else:
            shards(s, along(hi, lo, 6), tip, (NAVY, shade(NAVY, 1.25), shade(TEAL, 0.8)), 0.55)
            shards(s, [tip, tail], hi, NAVY, 0.4)
        rafter(s, lo, hi, 1.4, 0.9)
        rafter(s, lo, np.array(tip) + (0, 0.5, 0.3), 1.8, 1.2)
        rafter(s, hi, np.array(tail) + (0, 0.3, 0), 1.3, 0.9)
    shards(s, along(corner[0], corner[1], 4), tip, (LIME, shade(LIME, 0.9)), 0.4)
    shards(s, along(corner[2], corner[3], 3), tail, SLATE, 0.4)
    s.hull([(x, h, z) for h, z, w in ((tail[1], z0 - 0.6, 0.4), (tail[1] + 1.6, z0 - 0.6, 0.2), (tip[1] + 0.2, tip[2], 0.5), (tip[1] + 3, tip[2] + 3.4, 0.06)) for x in (-w, w)], PALE)
    lean = math.atan2(4.5, 17)
    one = Shape()  # its tall window lies in the leaning gable
    port(one, 0, 2.6, 2.4, 6.4, 0, out=0.9, rim=0.55)
    first = len(s.verts)
    s.add(one)
    for i in range(first, len(s.verts)):
        x, h, z = s.verts[i]
        z += 0.35
        s.verts[i] = (x, y(z1) + h * math.cos(lean) - z * math.sin(lean), z1 + h * math.sin(lean) + z * math.cos(lean))
    return rod(s, 0, tail[1] + 2.6, z0 + 5, 9)


# ---------------------------------------------------------------- tops of the guard buildings: each says what it is from afar
def top_watch():
    """Guard house: an open lookout under a hovering cap, with a storm eye that sees through the weather."""
    s, e = Shape(), EAVE
    storey(s, (STEEL, shade(STEEL, 0.9)), trim=DEEP)
    mass(s, e, e + 2.6, (13, 9.4), (13.9, 10.4), (shade(STONE, 1.05), STONE), (5, 1), (2, 1), lift=0.45)
    belt(s, (14, 10.5), (e + 2.6, e + 3.1), COPPER)
    s.hull(cut_ring((13.8, 10.3), e + 2.5, 1.4) + cut_ring((13.6, 10.1), e + 3.3, 1.4), shade(SLATE, 0.62))  # the deck
    y = e + 3.3
    for x, z, yaw in ((12.9, 9.4, 45), (-12.9, 9.4, -45), (12.9, -9.4, 135), (-12.9, -9.4, -135)):
        one = Shape()  # corner blades
        one.hull([(q * w, y + h, d) for h, d, w in ((0, -1.6, 1.1), (0, 1, 1.1), (6.4, -0.8, 0.5), (6.4, 1, 0.5), (10.5, 1.9, 0.06)) for q in (-1, 1)], PALE)
        s.add(one, (x * 0.96, 0, z * 0.95), yaw)
    for f in range(4):
        w, d, n = (13.9, 10.4, 4 if f == 0 else 2) if f % 2 == 0 else (10.4, 13.9, 2)
        one = Shape()
        for k in range(n):
            x = (k + 0.5) / n * 2 * (w - 2.6) - (w - 2.6)
            s_ = 1 if x > 0 else -1
            one.hull([(x + a, y + h, d - 1.3 + b) for a, h in ((-1.6, 0), (1.6, 0), (s_ * 1.6, 3.6), (-s_ * 1.6, 2.2)) for b in (0, 1)], tone(STONE, 0.08))
        turned(s, one, 90 * f)
    for x in (-6.5, 6.5):
        for z in (-5, 5):
            s.hull([(x + a, y + h, z + b) for h, r, o in ((0, 0.9, 0), (11, 0.45, 0)) for a in (-r, r) for b in (-r, r)], shade(EDGE, 0.86))
    y += 12.2  # the cap hangs clear of its posts
    for q in (-1, 1):
        s.hull([(x, y + h, z) for x, h, z in ((q * 0.5, 0, -8), (q * 0.5, 0, 9.5), (q * 10, 1.2, -6.5), (q * 10, 1.2, 6.5), (q * 0.5, 7.5, -5), (q * 0.5, 9, 6))], shade(NAVY, 0.7))
        a = [(q * 10, y + 1.2, 6.5), (q * 10, y + 1.2, -6.5), (q * 0.5, y + 7.5, -5), (q * 0.5, y + 9, 6)]
        for tri in ((a[0], a[1], a[3]), (a[1], a[2], a[3])):
            tri = tri if q > 0 else (tri[1], tri[0], tri[2])
            shards(s, along(tri[0], tri[1], 2), tri[2], (NAVY, shade(NAVY, 1.22)), 0.45)
        tri = ((q * 0.5, y, 9.5), (q * 10, y + 1.2, 6.5), (q * 0.5, y + 9, 6))
        shards(s, tri[:2] if q > 0 else tri[1::-1], tri[2], shade(NAVY, 1.1), 0.4)
        rafter(s, (q * 10.1, y + 1.2, 6.6), (q * 0.4, y + 9.2, 6.2), 1.3, 0.9)
        rafter(s, (q * 10.1, y + 1.2, 6.6), (q * 0.4, y, 9.7), 1.2, 0.8)
        rafter(s, (q * 10.1, y + 1.2, 6.6), (q * 10.1, y + 1.2, -6.6), 1.2, 0.9)
    return rod(s, 0, y + 7.6, 0, 9)


def top_barracks():
    """Barracks: two rows of bunk windows, a roof like a saw, and a plain banner with one mark."""
    s, e = Shape(), EAVE
    storey(s, (SLATE, shade(SLATE, 0.9)))
    belt(s, (13.4, 9.8), (e, e + 0.8), COPPER)
    mass(s, e + 0.8, e + 6.4, (12.9, 9.3), (13.1, 9.3), (shade(SLATE, 0.8), shade(SLATE, 0.88)), (5, 1), (2, 1))
    for x in (-10.8, -7.6, -4.4, 4.4, 7.6, 10.8):
        port(s, x, e + 2.2, 1.1, 2.6, 9.3, lean=1)
    y = e + 6.4
    for k, x in enumerate((-13.7, -4.6, 4.5)):  # three teeth, their glass to the lee side
        a, b, high = x, x + 9.1, (9.5, 11.5, 13.5)[k]
        s.hull([(p, y + h, z) for p, h in ((a, 0), (b, 0), (a, 0.7), (b, high)) for z in (-10, 10)], shade(TEAL, 0.62))
        plates(s, [(a, y + 0.7, 10), (b, y + high, 10), (b, y + high, -10), (a, y + 0.7, -10)], 3, 3, (TEAL, shade(TEAL, 1.15), shade(TEAL, 0.88)), 0.5)
        for f in (1, -1):
            shards(s, [(a, y + 0.1, f * 10), (b, y + 0.1, f * 10)][::f], (b, y + high - 0.3, f * 10), shade(SLATE, 0.8), 0.35)
            rafter(s, (a, y + 0.8, f * 10.1), (b + 0.2, y + high + 0.5, f * 10.1), 1.3, 0.9)
        plates(s, [(b, y + 1 if k == 2 else y + 1.6, 9), (b, y + 1 if k == 2 else y + 1.6, -9), (b, y + high - 0.6, -9), (b, y + high - 0.6, 9)], 2, 1, PANE, 0.2, 0.35, spread=0.04)
        rafter(s, (b + 0.1, y + high + 0.3, 10.8), (b + 0.1, y + high + 0.3, -10.8), 1.2, 0.8)
    slab(s, (-3.3, 3.3), (y - 0.9, y - 0.3), (9.6, 11.2), COPPER)
    s.hull([(x, h, z) for x, h in ((-2.9, y - 0.9), (2.9, y - 0.9), (-2.9, 1.2), (2.9, 1.2), (0, -1.6)) for z in (10.6, 10.85)], shade(VIOLET, 0.95))
    for h in (5,):
        for q in (-1, 1):
            plate(s, [(q * 2.2, h + 1.7), (q * 2.2, h + 0.5), (0, h - 0.8), (0, h + 0.4)], (10.8, 11.05), AMBER)
    return rod(s, 13, y + 13, -6, 8)


def top_armoury():
    """Armoury: a vault bound with copper, with a shield and two crossed blades standing over the door."""
    s, e = Shape(), EAVE
    storey(s, (STEEL, shade(STEEL, 0.88)), trim=COPPER)
    side = [(10.2, 0.0), *((math.cos(a) * 10.2, 0.9 + math.sin(a) * 9.4) for a in np.linspace(0, math.pi, 8)), (-10.2, 0.0)]
    s.hull([(x, e + h, z) for x in (-13.5, 13.5) for z, h in side], shade(VERDI, 0.6))
    for k, ((z0, h0), (z1, h1)) in enumerate(zip(side[1:], side[2:-1])):
        plates(s, [(-13.5, e + h0, z0), (13.5, e + h0, z0), (13.5, e + h1, z1), (-13.5, e + h1, z1)], 3, 1, (shade(VERDI, 0.8), shade(VERDI, 0.92), shade(VERDI, 0.7)), 0.4, 0.2)
        for x in (-13.6, 13.6):
            rafter(s, (x, e + h0 + 0.2, z0 * 1.03), (x, e + h1 + 0.2, z1 * 1.03), 1.4, 1.3, COPPER)
    for q in (-1, 1):
        end = [(q * 13.5, e + h, z * 0.86) for z, h in side[1:-1]][:: q]
        for a, b in ((0, 1), (1, 3)):
            plates(s, [end[a], end[-1 - a], end[-1 - b], end[b]], 3 - a, 1, (STONE, shade(STONE, 0.88)), 0.4)
        fin(s, q * 13.2, 0, 90 * q, e, e + 14, 1.4, 0.4, 0.9)
    slab(s, (-13.6, 13.6), (e - 0.2, e + 0.8), (9.9, 10.7), EDGE)
    z = 10.9
    for q in (-1, 1):  # the blades
        one = Shape()
        one.hull([(x, y, d) for x, y in ((-0.9, 3), (0.9, 3), (-0.8, 15), (0.8, 15), (0, 18)) for d in (-0.05, 0.05)] + [(0, 3, 0.45), (0, 15, 0.4)], PALE)
        cut_box(one, (-2.8, 2.8), (2, 3), (-0.4, 0.6), COPPER, 0.2)
        one.box((0, 0.2, 0), (0.9, 3.8, 0.7), DEEP)
        one.hull([(a, -2 + b, c) for a, b, c in ((-0.9, 0, 0), (0.9, 0, 0), (0, 0.9, 0), (0, -0.9, 0), (0, 0, 0.7), (0, 0, -0.5))], AMBER)
        p, r = len(s.verts), math.radians(33 * q)
        s.add(one)
        for i in range(p, len(s.verts)):
            x, y, d = s.verts[i]
            y -= 7.5
            s.verts[i] = (x * math.cos(r) - y * math.sin(r), 9.6 + x * math.sin(r) + y * math.cos(r), z + 0.4 + d + 0.9 * (q > 0))
    edge = [(-3.6, 13.6), (3.6, 13.6), (3.8, 8.4), (0, 4.4), (-3.8, 8.4)]
    plate(s, edge, (z + 1.4, z + 2.1), COPPER)
    s.hull([(x * 0.84, 9.3 + (y - 9.3) * 0.84, z + 1.9) for x, y in edge] + [(0, 9.6, z + 3.2)], AMBER)
    slab(s, (-1, 1), (e, e + 1.2), (9.8, z + 1.5), DEEP)
    return s


# ---------------------------------------------------------------- tops of trades and stores
def top_trade():
    """Over a shop or a workshop: a hipped roof with a ridge light and a flue bound with insulators."""
    s, e = Shape(), EAVE
    storey(s, (MIST, shade(MIST, 0.9), BONE), trim=COPPER, band=COPPER)
    lo, hi, h = (13.6, 10.3), (8.5, 2.4), 9.6
    s.hull([(x * w, y, z * d) for x in (-1, 1) for z in (-1, 1) for (w, d), y in ((lo, e), (lo, e + 0.8), (hi, e + h))], shade(VIOLET, 0.6))
    for f in range(4):
        one, (w, d), (p, q) = Shape(), lo[:: 1 if f % 2 == 0 else -1], hi[:: 1 if f % 2 == 0 else -1]
        plates(one, [(-w, e + 0.8, d), (w, e + 0.8, d), (p, e + h, q), (-p, e + h, q)], 6 if f == 0 else 4 if f == 2 else 3, 2, (VIOLET, shade(VIOLET, 1.2), shade(NAVY, 1.1)), 0.5, skew=0.05)
        slab(one, (-w - 0.15, w + 0.15), (e - 0.2, e + 0.75), (d - 0.4, d + 0.3), COPPER)
        one.beam((-w, e + 0.9, d), (-p, e + h + 0.3, q), 0.9, EDGE)
        turned(s, one, 90 * f)
    for f in (0, 180):  # the ridge light: panes on the slant under a blade
        one = Shape()
        plates(one, [(-7.8, e + h, 2), (7.8, e + h, 2), (7.8, e + h + 3, 1.2), (-7.8, e + h + 3, 1.2)], 3, 1, PANE, 0.25, 0.25, spread=0.04)
        turned(s, one, f)
    s.hull([(x, e + h + y, z) for x, y, z in ((-8, 0, 1.9), (8, 0, 1.9), (-8, 0, -1.9), (8, 0, -1.9), (-8, 3, 1.1), (8, 3, 1.1), (-8, 3, -1.1), (8, 3, -1.1))], COPPER)
    s.hull([(x, e + h + y, z) for x, y, w in ((-9.6, 3, 2), (9.6, 3.6, 2), (-9.2, 4.2, 0.4), (13.6, 7.8, 0.1)) for z in (-w, w)], PALE)
    lathe(s, (-9.4, e, -5.6), [(2.7, 1), (2, 6), (1.8, 9.4), (2.5, 9.9), (2.5, 10.7), (1.7, 11.2), (1.6, 16), (2.5, 17), (2.3, 18.2), (1.5, 18.3)],
          lambda i, k: COPPER if i in (2, 3, 7) else DEEP if i == 8 else shade(STONE, 0.82 + 0.05 * ((k * 5 + i * 3) % 7)), 12)
    return s


def top_store():
    """Over a store: one steep roof with its loading gable and hoist to the street."""
    s, e = Shape(), EAVE
    storey(s, (shade(BONE, 0.88), shade(STONE, 1.15)), trim=DEEP, band=DEEP)
    s.hull([(x, y, z) for x in (-13.5, 13.5) for y, z in ((e, 10.2), (e, -10.2), (e + 1, -10.2), (e + 11, 7.6), (e + 1.4, 10.2))], shade(TEAL, 0.6))
    plates(s, [(13.5, e + 1, -10.2), (-13.5, e + 1, -10.2), (-13.5, e + 11, 7.6), (13.5, e + 11, 7.6)], 5, 3, (TEAL, shade(TEAL, 0.86), shade(NAVY, 1.15)), 0.5, skew=0.05)
    front = [(-13.5, e + 1.4, 10.2), (13.5, e + 1.4, 10.2), (13.5, e + 11, 7.6), (-13.5, e + 11, 7.6)]
    plates(s, front, 5, 1, (shade(STONE, 1.1), shade(BONE, 0.9)), 0.45)
    slab(s, (-13.7, 13.7), (e - 0.2, e + 1.2), (9.9, 10.8), COPPER)
    rafter(s, (-14, e + 11.2, 8), (14, e + 11.2, 8), 1.8, 1.4)
    for x in (-13.5, 13.5):
        rafter(s, (x, e + 1.2, -10.3), (x, e + 11.5, 7.8), 1.3, 0.9)
        rafter(s, (x, e + 1.2, 10.4), (x, e + 11.4, 7.9), 1.3, 0.9)
        q = 1 if x > 0 else -1
        quad = [(x, e + 0.4, 9.6), (x, e + 0.4, -9), (x, e + 3.4, -5.4), (x, e + 10, 7.2)]
        shards(s, [quad[0], quad[1]] if q > 0 else [quad[1], quad[0]], quad[3], shade(STONE, 1.1), 0.35)
    slab(s, (-3.6, 3.6), (e + 1.4, e + 8.6), (8.6, 10.75), COPPER)  # the loading hatch
    for q in (-1, 1):
        plates(s, [(min(0.1 * q, 3.1 * q), e + 1.8, 10.75), (max(0.1 * q, 3.1 * q), e + 1.8, 10.75), (max(0.1 * q, 3.1 * q), e + 8.2, 10.75), (min(0.1 * q, 3.1 * q), e + 8.2, 10.75)], 1, 2, (AMBER, shade(AMBER, 0.85)), 0.35)
    s.hull([(x, e + y, z) for x in (-0.6, 0.6) for y, z in ((9.6, 6), (11, 6), (10.2, 16.4), (11, 16.4))], DEEP)
    s.beam((0, e + 10, 15.4), (0, e + 4.4, 15.4), 0.25, COPPER, 4)
    cask(s, (0, e + 0.7, 15.4), 1.6, 3.9)  # on its way up by itself
    return s


# ---------------------------------------------------------------- the room: separate pieces, so that its openings stay open
def room_base():
    s = Shape()
    one = Shape()
    footing(one)
    s.add(one, (0, -0.52, -9))  # the belt round the foot ends just under the floor plates
    for i in range(2):
        for j in range(2):
            x, z = -12.8 + i * 12.8, -18.8 + j * 9.75
            slab(s, (x + 0.08, x + 12.72), (-0.3, 0), (z + 0.08, z + 9.67), tone((shade(STONE, 1.15), shade(STONE, 1.02))[(i + j) % 2], 0.03))
    return s


def room_back():
    s = Shape()
    slab(s, (-12.4, 12.4), (0.03, WALL), (-18, -17.3), shade(STONE, 0.9))
    plates(s, [(-11.6, 1.6, -17.3), (11.6, 1.6, -17.3), (11.6, WALL - 1.6, -17.3), (-11.6, WALL - 1.6, -17.3)], 3, 1, (shade(BONE, 0.94), shade(BONE, 0.86)), 0.25, skew=0.06)
    slab(s, (-11.7, 11.7), (0.04, 1.4), (-17.35, -16.9), DEEP)
    slab(s, (-11.7, 11.7), (WALL - 1.5, WALL - 0.9), (-17.35, -16.8), COPPER)
    ribs(s, (-11, -5.5, 0, 5.5, 11), (0.1, WALL - 1.5), -17.3, 0.28, 1.1, shade(STONE, 1.05))
    one = Shape()
    plates(one, [(-12.2, 0.2, 18), (12.2, 0.2, 18), (12.2, WALL - 1, 18), (-12.2, WALL - 1, 18)], 3, 2, (SLATE, shade(SLATE, 0.9), shade(BONE, 0.9), shade(SLATE, 1.05)), 0.4, skew=0.05)
    slab(one, (-12.45, 12.45), (WALL - 0.9, WALL), (17.6, 18.7), EDGE)
    for x in (-7.6, 7.6):
        port(one, x, 5, 1.6, 6, 18)
    fin(one, 0, 18, 0, -10, 13, 2.4, 0.5, 1)
    slab(one, (-12.3, 12.3), (0.1, 1.7), (17.9, 19), shade(STONE, 0.86))
    slab(one, (-12.3, 12.3), (WALL - 3, WALL - 2.4), (17.9, 18.8), shade(EDGE, 0.9))
    for x in (-7.6, 7.6):
        slab(one, (x - 1.5, x + 1.5), (4, 4.5), (18, 19.2), EDGE)
    ribs(one, (-11.6, -4, 4, 11.6), (1.6, WALL - 0.9), 18.1, 0.6)
    strap(one, 1.9, -8, WALL - 0.6, 18.1, 3, 0.4)
    return turned(s, one, 180)


def room_side(color):
    """An end wall with wind blades on its outer face, +X. It is the same end for end, so turned about it serves the other side."""
    s = Shape()
    slab(s, (-0.4, 0.3), (0.03, WALL), (-8.95, 8.95), shade(color, 0.75))
    inner = Shape()
    plates(inner, [(-8.3, 1.6, 0.4), (8.3, 1.6, 0.4), (8.3, WALL - 1.6, 0.4), (-8.3, WALL - 1.6, 0.4)], 2, 1, (shade(BONE, 0.96), shade(BONE, 0.88)), 0.22)
    slab(inner, (-8.4, 8.4), (0.04, 1.4), (0.35, 0.8), DEEP)
    slab(inner, (-8.4, 8.4), (WALL - 1.5, WALL - 0.9), (0.35, 0.85), COPPER)
    ribs(inner, (-5, 0, 5), (0.1, WALL - 1.5), 0.4, 0.45, 1.1, shade(STONE, 1.05))
    turned(s, inner, -90)
    one = Shape()
    plates(one, [(-8.8, 0.2, 0.3), (8.8, 0.2, 0.3), (8.8, WALL - 1, 0.3), (-8.8, WALL - 1, 0.3)], 2, 2, (color, shade(color, 0.9), shade(BONE, 0.94), shade(color, 1.08), shade(color, 0.96)), 0.4, skew=0.05)
    slab(one, (-9.1, 9.1), (WALL - 0.9, WALL), (-0.3, 0.9), EDGE)
    port(one, 0, 5, 1.6, 5.4, 0.3)
    slab(one, (-1.6, 1.6), (4, 4.5), (0.3, 1.5), EDGE)
    s_ = shade(STONE, 0.86)
    one.hull([(x, y, z) for x in (-8.9, 8.9) for y, z in ((0.1, 0), (2.1, 0), (0.1, 1.5), (1.5, 1.3), (2.1, 0.7))], s_)
    slab(one, (-8.7, 8.7), (WALL - 3.4, WALL - 2.7), (0.2, 1.15), shade(EDGE, 0.9))
    ribs(one, (-8.3, 8.3), (2, WALL - 2.8), 0.35, 0.6)
    strap(one, 2.8, -8, WALL - 1.2, 0.25, 3, 0.4)
    for x in (-5.4, 5.4):
        fin(one, x, 0.2, 0, -14, 12.6, 2.2, 0.7, 0.9)
    return turned(s, one, 90)


def room_jamb():
    """The wall beside the door. The same both ways, so it serves either side."""
    s = Shape()
    slab(s, (-3.85, 3.85), (0.03, 12.7), (-0.4, 0.4), shade(STEEL, 0.75))
    for f in (0, 180):
        one = Shape()
        plates(one, [(-3.8, 0.2, 0.4), (3.8, 0.2, 0.4), (3.8, 12.6, 0.4), (-3.8, 12.6, 0.4)], 1, 2, (STEEL, shade(STEEL, 1.1)), 0.3)
        port(one, 0, 3.6, 1.5, 5.4, 0.4, lean=1)
        turned(s, one, f)
    for x in (-3.7, 3.7):
        s.hull([(x + a, y, b) for y, r in ((0.03, 0.85), (12.7, 0.6)) for a, b in ((-r * 0.6, 0), (r * 0.6, 0), (0, -r * 1.5), (0, r * 1.5))], EDGE)
    return s


def room_lintel():
    """Over a door: a visor of two blades."""
    s = Shape()
    slab(s, (-12.4, 12.4), (12.75, WALL), (-1.1, -0.2), shade(STEEL, 0.75))
    plates(s, [(-12.3, 12.9, -0.2), (12.3, 12.9, -0.2), (12.3, WALL - 0.7, -0.2), (-12.3, WALL - 0.7, -0.2)], 4, 1, (STEEL, shade(STEEL, 1.1)), 0.3)
    slab(s, (-12.5, 12.5), (WALL - 0.7, WALL), (-1.2, 0.5), EDGE)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x, y, z in ((0.1, 13.8, -0.2), (0.1, 15.3, -0.2), (6.6, 12.9, -0.2), (6.6, 14, -0.2), (0.1, 13.3, 3.6), (0.1, 14, 3.8), (6, 12.7, 1.6))], NAVY if q < 0 else shade(NAVY, 1.2))
        s.beam((0, 14.1, 3.8), (q * 6.7, 13.1, 1.7), 0.5, COPPER)
        strap(s, q * 9.6, 12.8, WALL - 0.8, 0.1, 1)
    slab(s, (-4.75, 4.75), (9.5, 12.8), (-1.0, -0.62), DEEP)  # the head of the doorway, so that the door itself is of a person's height
    for f in (0, 180):
        one, z = Shape(), -0.62 if f == 0 else 1.0
        plates(one, [(-4.7, 9.5, z), (4.7, 9.5, z), (4.7, 10.7, z), (-4.7, 10.7, z)], 3, 1, EDGE, 0.35)
        for x in (-3.1, 0, 3.1):
            port(one, x, 11.05, 1.7, 1.3, z - 0.3, out=0.6, rim=0.2, lean=1, glass=PANE)
        turned(s, one, f)
    return s


def room_open():
    """Over an open front: a sun and storm visor of slats, and the plate that a trade's sign stands on."""
    s = Shape()
    slab(s, (-12.4, 12.4), (13.4, WALL), (-1.1, -0.2), shade(SLATE, 0.75))
    slab(s, (-12.5, 12.5), (WALL - 0.7, WALL), (-1.2, 0.5), EDGE)
    plates(s, [(-12.3, 13.5, -0.2), (12.3, 13.5, -0.2), (12.3, WALL - 0.7, -0.2), (-12.3, WALL - 0.7, -0.2)], 1, 1, (SLATE, shade(SLATE, 0.9)), 0.3)
    for k in range(5):  # slats, tipped
        x = -10.4 + k * 5.2
        s.hull([(x + a, y, z) for a, y, z in ((-2.1, 14.1, 0.1), (2.1, 14.9, 0.1), (-2.1, 14.4, 0.1), (2.1, 15.2, 0.1), (-2.1, 11.8, 5.4), (2.1, 12.6, 5.4), (-2.1, 12.1, 5.4), (2.1, 12.9, 5.4))], tone(shade(WOOD, 1.35), 0.12))
    s.beam((-12.6, 11.9, 5.1), (12.6, 12.0, 5.1), 0.4, DEEP)
    for x in (-12.2, 12.2):
        s.beam((x, 14.3, 0), (x, 11.8, 5.4), 0.6, EDGE)
        s.hull([(x + a, y, z) for a in (-0.5, 0.5) for y, z in ((0.03, -0.9), (0.03, 1), (13.4, -0.9), (13.4, 0.2))], EDGE)  # the ends of the front
    edge = [(-2, 15.6), (2, 15.6), (4.2, 18.4), (3.4, 22.6), (-3.4, 23.6), (-4.2, 18.4)]
    s.hull([(x, y, z) for x, y in edge for z in (3, 3.5)], DEEP)
    for a, b in zip(edge, edge[1:] + edge[:1]):
        s.beam((*a, 3.4), (*b, 3.4), 0.7, EDGE, 3)
    for q in (-1, 1):
        s.beam((q * 2.4, WALL - 0.4, 0.2), (q * 2.4, 17.4, 3.1), 0.5, COPPER)
    return s


def door_leaf():
    """One leaf of a pair, hung at x = 0."""
    s = Shape()
    slab(s, (0.1, 4.4), (0.12, 9.2), (-0.2, 0.2), DEEP)
    slab(s, (3.7, 3.95), (3.2, 4.7), (-0.62, 0.62), AMBER)
    for f in (0, 180):
        one, a, b = Shape(), *((0.2, 4.3) if f == 0 else (-4.3, -0.2))
        plates(one, [(a, 0.2, 0.2), (b, 0.2, 0.2), (b, 9.1, 0.2), (a, 9.1, 0.2)], 1, 3, LEAF, 0.26)
        for y in (1.4, 7.2):
            slab(one, (a, b), (y, y + 0.4), (0.3, 0.55), IRON)
        turned(s, one, f)
    return s


def flight(wide, count=12, rise=1.15, run=1.4):
    """Steps down from y = 0 towards +Z between two stringers. They run on into the ground, so one mesh suits every height."""
    s, w, line = Shape(), wide / 2, []
    for k in range(count):
        line += [(-rise * (k + 1), 1 + run * k if k else 0), (-rise * (k + 1), 1 + run * (k + 1))]
    line += [(-rise * count - 5, 1 + run * count), (-rise - 5, 0)]
    n, colors = len(line), [shade(STONE, 1.2), shade(STONE, 0.92)] * count
    s.poly([(x, y, z) for x in (-w, w) for y, z in line], [(k, k + n, (k + 1) % n + n, (k + 1) % n)[::-1] for k in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))], colors + [STONE] * (n - 2 * count + 2))
    for q in (-1, 1):
        a, b = q * (w - 0.05), q * (w + 1)
        s.hull([(x, y, z) for x in (a, b) for y, z in ((0.5, 0.6), (-9, 0.6), (-rise * count + 0.5, run * count + 1), (-rise * count - 8, run * count + 1))], shade(EDGE, 0.8))
    return s


# ---------------------------------------------------------------- fittings
def counter():
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-7, 0.03, -1), (7, 0.03, -1), (-6.4, 0.03, 1.1), (6.4, 0.03, 1.1), (-7, 2.45, -1), (7, 2.45, -1), (-7, 2.45, 1.6), (7, 2.45, 1.6))], shade(STEEL, 0.75))
    plates(s, [(-6.4, 0.1, 1.1), (6.4, 0.1, 1.1), (7, 2.3, 1.5), (-7, 2.3, 1.5)], 5, 1, (STEEL, NAVY), 0.25)
    cut_box(s, (-7.4, 7.4), (2.45, 2.9), (-1.4, 1.9), TIMBER, 0.12)
    slab(s, (-7.45, 7.45), (2.5, 2.75), (1.8, 2.0), COPPER)
    for x in (-4.7, 0, 4.7):
        slab(s, (x - 0.2, x + 0.2), (0.1, 2.45), (1.2, 1.95), IRON)
    for x in (-7.2, 7.2):
        fin(s, x, 1, 0, 0.03, 3.6, 1.4, 0.5, 0.45, COPPER)
    return s


def shelf():
    """A chest of drawers with a board over it, within reach. z = 0 is the wall behind it."""
    s = Shape()
    slab(s, (-3.7, 3.7), (0.05, 8), (0.05, 0.3), shade(WOOD, 0.9))
    cut_box(s, (-3.8, 3.8), (0.05, 2.8), (0.1, 2.3), shade(WOOD, 1.2), 0.12)
    plates(s, [(-3.6, 0.3, 2.3), (3.6, 0.3, 2.3), (3.6, 2.6, 2.3), (-3.6, 2.6, 2.3)], 3, 2, (TIMBER, shade(TIMBER, 0.88)), 0.18)
    for x in (-2.4, 0, 2.4):
        for y in (0.85, 2.05):
            slab(s, (x - 0.35, x + 0.35), (y - 0.07, y + 0.07), (2.4, 2.62), COPPER)
    slab(s, (-3.9, 3.9), (5.5, 5.8), (0.1, 2.2), TIMBER)
    for x in (-3.9, 3.9):
        s.hull([(x + a, y, z) for a in (-0.22, 0.22) for y, z in ((0.05, 0.1), (0.05, 2.6), (5.8, 2.4), (8, 0.1), (8.9, 0.5))], shade(EDGE, 0.9))
    return s


def rack():
    """Boards with two iron rails on pegs, for blades, shields and cloaks, over a chest for what is folded. z = 0 is the wall behind it."""
    s = Shape()
    for k in range(6):
        slab(s, (-5.9 + k * 2, -4.02 + k * 2), (2.4, 9.4 + 0.25 * (k % 3)), (0.05, 0.36), tone(shade(WOOD, 1.25), 0.1))
    for y in (4.6, 8.4):
        slab(s, (-6, 6), (y, y + 0.28), (0.5, 0.75), IRON)
        for x in (-5.4, 0, 5.4):
            slab(s, (x - 0.14, x + 0.14), (y - 0.1, y + 0.4), (0.3, 0.85), COPPER)
    cut_box(s, (-6, 6), (0.05, 2), (0.05, 1.9), shade(WOOD, 1.1), 0.12)
    slab(s, (-6.1, 6.1), (2, 2.3), (0.05, 2.05), TIMBER)
    for x in (-3.6, 0, 3.6):
        slab(s, (x - 0.3, x + 0.3), (0.05, 2.32), (1.8, 2.12), IRON)
    return s


def good_sword():
    """A long blade, hung point down; y = 0 is its point."""
    s, w = Shape(), 0.34
    for q in (-1, 1):  # two ground faces with a groove between them
        s.hull([(0, 0, 0), (q * w * 0.8, 0.7, 0), (q * w, 3.3, 0), (q * 0.1, 0.8, 0.1), (q * 0.1, 3.3, 0.12), (q * 0.1, 0.8, -0.1), (q * 0.1, 3.3, -0.12)], (0xC4CBD6, 0xDCE1E9)[q > 0])
    slab(s, (-0.12, 0.12), (0.9, 3.3), (-0.06, 0.06), 0x7E8798)
    for q in (-1, 1):
        s.hull([(0, 3.25, 0.2), (0, 3.65, 0.2), (0, 3.25, -0.2), (0, 3.65, -0.2), (q * 0.95, 3.5, 0.08), (q * 0.95, 3.75, 0.08), (q * 0.95, 3.5, -0.08), (q * 0.95, 3.75, -0.08)], COPPER)
    s.cylinder((0, 3.6, 0), 0.13, 1.0, HIDE, 6)
    return s.hull([(a, 4.75 + b, c) for a, b, c in ((-0.24, 0, 0), (0.24, 0, 0), (0, 0.26, 0), (0, -0.2, 0), (0, 0, 0.18), (0, 0, -0.18))], COPPER)


def good_shield():
    s, edge = Shape(), [(-1.25, 3.5), (1.25, 3.2), (1.35, 1.45), (0, 0), (-1.35, 1.45)]
    plate(s, edge, (0, 0.25), COPPER)
    s.hull([(x * 0.85, 1.85 + (y - 1.85) * 0.85, 0.2) for x, y in edge] + [(0, 2.05, 0.65)], TEAL)
    return plate(s, [(0.4, 3), (0.08, 2), (-0.55, 1.85), (0.4, 0.6), (0.24, 1.5), (0.7, 1.75)], (0.42, 0.78), PALE)


def good_flask():
    s = Shape()
    lathe(s, (0, 0, 0), [(0.5, 0), (0.95, 0.5), (0.35, 1.4), (0.35, 1.9)], lambda i, k: ((VERDI, shade(VERDI, 1.25))[k % 2], shade(VERDI, 1.4), PALE)[i], 8)
    return s.box((0, 2.1, 0), (0.6, 0.5, 0.6), COPPER)


def good_loaf():
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-1, 0, -0.5), (1, 0, -0.5), (-1, 0, 0.5), (1, 0, 0.5), (-0.7, 0.85, 0), (0.7, 0.85, 0), (-1.2, 0.35, 0), (1.2, 0.35, 0))], 0xB9763F)
    for x in (-0.45, 0.25):
        s.box((x, 0.8, 0), (0.18, 0.2, 0.7), 0xE8CD96, yaw=25)
    return s


def good_scroll():
    s = Shape()
    for x, z, c in ((0, 0, 0xE6D8B0), (0.1, 0.75, 0xD8C69A)):
        s.cylinder((x - 1.0, 0.36, z - 0.3), 0.35, 2, c, 6, roll=-90)
        s.cylinder((x - 0.2, 0.36, z - 0.3), 0.42, 0.35, COPPER, 6, roll=-90)
    return s


def good_trinket():
    """A bit of the storm in a copper claw."""
    s = Shape()
    s.hull([(x * w, y, z * w) for y, w in ((0, 0.75), (0.5, 0.5)) for x in (-1, 1) for z in (-1, 1)], DEEP)
    for k in range(3):
        a = 2 * math.pi * k / 3
        s.hull([(math.sin(a + d) * r, y, math.cos(a + d) * r) for d, r, y in ((-0.3, 0.45, 0.5), (0.3, 0.45, 0.5), (0, 0.95, 1.3), (0, 0.75, 1.3), (0, 0.35, 2.1))], COPPER)
    return s.hull([(x, y, z) for x, y, z in ((-0.45, 1.35, 0), (0.45, 1.35, 0), (0, 1.35, 0.45), (0, 1.35, -0.45), (0, 2.2, 0), (0, 0.6, 0))], shade(LIGHT, 1.3))


def good_pack():
    """A traveller's pack with its roll and lantern."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.9, 0, -0.5), (0.9, 0, -0.5), (-0.9, 0, 0.5), (0.9, 0, 0.5), (-0.7, 1.6, -0.4), (0.7, 1.6, -0.4), (-0.7, 1.4, 0.5), (0.7, 1.4, 0.5))], HIDE)
    s.cylinder((-1.1, 1.8, 0), 0.38, 2.2, VERDI, 6, roll=-90)
    slab(s, (-0.6, 0.6), (0.3, 0.9), (0.45, 0.75), shade(HIDE, 1.25))
    return s.box((1.15, 0.6, 0.1), (0.4, 0.8, 0.4), AMBER)


def good_cloak():
    """Hangs from its shoulders; y = 0 is its hem."""
    s = Shape()
    for q, c in ((-1, VIOLET), (1, shade(VIOLET, 1.22))):
        s.hull([(q * x, y, z) for x, y, z in ((0, 0.2, 0.55), (1.6, 0, 0.1), (1.6, 0, -0.1), (0, 0.2, 0.2), (0, 5.2, 0.4), (1.2, 4.8, 0), (0, 5.2, -0.1), (0.4, 5.9, 0))], c)
    return s.hull([(x, y, z) for x, y, z in ((-0.6, 5.2, 0.35), (0.6, 5.2, 0.35), (0, 4.8, 0.7), (0, 5.6, 0.5), (0, 5.2, 0.2))], AMBER)


# ---------------------------------------------------------------- crafts: tools in the room, and the trade's figure on the plate over it
SIGN = (0, 19.4, 3.9)  # where a sign's figure stands, in the room's own axes


def figure(s, *pieces):
    """Convex outlines for the sign plate, each (points, colour, how far it stands out)."""
    for pts, color, out in pieces:
        plate(s, [(x, y + SIGN[1]) for x, y in pts], (SIGN[2] - 0.3, SIGN[2] + out), color)
    return s


def board_of(s, at, wide, tools=True):
    """A tool board on the wall, over a bench: at is the floor under its middle."""
    return fit.tool_board(s, at, wide, 0, shade(WOOD, 1.1))


def smith():
    """The one craft that works with the strike itself: a crucible between two horns of copper. All else is iron, oak and hard use."""
    s = Shape()
    mass(s, 0.05, 2.5, (3.7, 2.7), (3.4, 2.4), (shade(STONE, 0.8), STONE), (3, 2), (2, 2), c=0.8, trim=EDGE, at=(-7, -13.6), lift=0.25)
    s.hull([(-7 + x, y, -13.6 + z) for y, k in ((2.4, 1), (3, 1.04)) for x in (-3.4 * k, 3.4 * k) for z in (-2.4 * k, 2.4 * k)], shade(EDGE, 0.8))
    lathe(s, (-7, 3, -13.4), [(1.7, 0), (1.9, 0.5), (1.5, 0.6), (1.2, 0.15)], lambda i, k: (IRON, IRON, FLAME)[i], 12)
    for q in (-1, 1):
        s.beam((-7 + q * 2.9, 3, -13.4), (-7 + q * 2.6, 6.2, -13.4), 0.7, COPPER, 6)
        s.beam((-7 + q * 2.65, 6, -13.4), (-7 + q * 0.7, 5, -13.4), 0.55, COPPER, 6)
        lathe(s, (-7 + q * 2.85, 3.4, -13.4), [(0.95, 0), (0.7, 0.4), (0.9, 0.5), (0.6, 0.9)], PALE, 10)
    for z in (-15.8,):
        s.hull([(-7 + x, y, -13.6 + c) for x, y, c in ((-3.5, 8, -2.6), (3.5, 8, -2.6), (-3.5, 8, 2.7), (3.5, 8, 2.7), (-3.5, 8.7, -2.6), (3.5, 8.7, -2.6), (-3.5, 8.7, 2.7), (3.5, 8.7, 2.7), (-1.2, 12.4, -2.4), (1.2, 12.4, -2.4), (-1.2, 12.4, 0), (1.2, 12.4, 0))], NAVY)
        slab(s, (-10.6, -3.4), (7.8, 8.4), (-11, -10.7), COPPER)
        for x in (-10.2, -3.8):  # chains hold the hood
            fit.chain(s, (x, 8.6, -11.2), (x, WALL - 1.2, -12.6), 0.5, IRON)
    slab(s, (-8.1, -5.9), (12.2, WALL - 0.4), (-15.9, -13.7), IRON)
    fit.anvil_on_stump(s, (0.6, 0.02, -6.4), 12)
    fit.hammer(s, (0.5, 2.36, -6.4), 60, long=1.7)
    fit.tongs(s, (-4.6, 3.06, -11.7), 20)
    desk(s, (6.2, 0.02, -15.4), 6.4, 2.5)
    fit.hammer(s, (4.6, 2.52, -15.2), -30, kind=1)
    fit.sword(s, (8.6, 2.6, -15.4), 90, 90)
    board_of(s, (6.2, 0.4, -16.9), 6)
    fit.grindstone(s, (8.8, 0.02, -5.6), -80)
    put_wheel(s, (8.8, 2.1, -5.6), 10)
    fit.ingots(s, (-9.6, 0.05, -8), 80, rows=4)
    slab(s, (2.8, 6.2), (0.05, 1.5), (-11.4, -9.9), shade(STONE, 0.9))  # the quenching trough
    slab(s, (3.1, 5.9), (1.45, 1.56), (-11.1, -10.2), 0x33505C)
    for k in range(4):  # blades that wait for a grip, in a rack
        s.hull([(9.6 + k * 0.55 + a, y, z) for a in (-0.16, 0.16) for y, z in ((0.1, -10.8), (3.4, -11.4))] + [(9.6 + k * 0.55, 4.1, -11.55)], (0xAEB6C2, 0x8B94A3)[k % 2])
    slab(s, (9.1, 11.7), (1.8, 2.1), (-11.7, -11.3), TIMBER)
    slab(s, (9.1, 11.7), (0.05, 0.5), (-11.6, -10.4), TIMBER)
    return figure(s, ([(-0.45, -3), (0.45, -3), (0.45, 1), (-0.45, 1)], WOOD, 0.4), ([(-2.3, 0.9), (1.5, 0.9), (2.7, 1.9), (1.5, 2.9), (-2.3, 2.9)], STEEL, 0.8))


def put_wheel(s, at, yaw):
    """The stone of a grindstone; it stands still here."""
    return fit.put(s, fit.wheel(), at, yaw)


def carpenter():
    s = Shape()
    fit.workbench(s, (-6.4, 0.02, -15.4), 8, 0, 2.3, TIMBER)
    board_of(s, (-6.4, 0.4, -16.9), 7)
    for x in (-5, 0.6):  # two trestles, a beam on them, and the saw left in its cut
        for z in (-7.9, -6.1):
            s.hull([(x + a, y, z + c) for a in (-0.14, 0.14) for y, c in ((0.05, (z + 7) * 0.55 - 0.15), (0.05, (z + 7) * 0.55 + 0.15), (2, -(z + 7) * 0.45 - 0.15), (2, -(z + 7) * 0.45 + 0.15))], TIMBER)
        slab(s, (x - 0.22, x + 0.22), (1.9, 2.3), (-8.4, -5.6), shade(TIMBER, 1.1))
    s.box((-2.2, 2.75, -7), (9.4, 0.9, 1.1), 0xA9845A)
    slab(s, (-6.95, -6.88), (2.29, 3.22), (-7.57, -6.43), WOOD)
    s.hull([(1.9, y, z) for y, z in ((2.6, -8.9), (3.1, -8.9), (3.2, -5.6), (3.9, -5.6))] + [(1.96, y, z) for y, z in ((2.6, -8.9), (3.1, -8.9), (3.2, -5.6), (3.9, -5.6))], STEEL)
    s.hull([(1.93 + a, y, z) for a in (-0.12, 0.12) for y, z in ((3, -5.7), (4.1, -5.7), (3.3, -4.8), (4.2, -5))], TIMBER)
    cut_box(s, (-9, -7.6), (2.52, 2.95), (-15.6, -15.05), shade(TIMBER, 1.2), 0.08)  # a plane, and what it took off
    slab(s, (-8.5, -8.2), (2.95, 3.4), (-15.5, -15.15), STEEL)
    for k in range(6):
        ribbon(s, spiral((-3.6 + k * 1.1, 0.1, -4.9 + 0.7 * (k % 2)), 0.32, 0.3, 1.2, 6), 0.3, (STRAW,), (0, 0, 1), 0.05)
    for i in range(3):  # timber in its rack
        for k in range(4 - i):
            s.box((6.8 + k * 1.2 + i * 0.6, 0.75 + i * 1.05, -11.6), (1.05, 0.95, 9.6), tone((0x8A6A48, 0xA9845A)[(i + k) % 2], 0.08))
    for x in (5.9, 11.3):
        for z in (-14.4, -8.6):
            slab(s, (x - 0.2, x + 0.2), (0.05, 4.4), (z - 0.2, z + 0.2), IRON)
    for k in range(4):  # planks leaning on the wall
        s.hull([(x + 0.1 * k, y, z) for x in (0.2 + k * 1.2, 1.2 + k * 1.2) for y, z in ((0.05, -15.2), (0.05, -15.5), (7 + k % 3, -16.6), (7 + k % 3, -16.9))], tone((WOOD, 0xA9845A, 0x8A6A48)[k % 3], 0.08))
    fit.stool(s, (3.6, 0.02, -7.8), 30, TIMBER)
    return figure(s, ([(-3, -0.8), (1.4, -1.4), (1.4, 1.5), (-3, 0.6)], STEEL, 0.5), ([(1.2, -1.8), (3.2, -1.4), (3.2, 1.8), (1.2, 1.9)], WOOD, 0.8), ([(-2.8, -0.8), (-1.4, -1), (-2.1, -2)], STEEL, 0.4), ([(-1.2, -1), (0.2, -1.2), (-0.5, -2.2)], STEEL, 0.4))


def mason():
    s, middle = Shape(), -9.5
    for k in range(3):  # three legs, a wheel block, and a dressed stone on its chain
        a = math.radians(30 + 120 * k)
        x, z = math.sin(a), math.cos(a)
        s.beam((x * 5, 0.1, middle + z * 5), (x * 0.5, 9.6, middle + z * 0.5), 0.7, TIMBER, 6)
        s.hull([(x * 5 + b, y, middle + z * 5 + c) for b in (-0.7, 0.7) for c in (-0.7, 0.7) for y in (0.05, 0.5)], IRON)
    lathe(s, (0, 8.8, middle), [(1, 0), (1.1, 0.4), (0.5, 1.1)], IRON, 8)
    for x in (-0.3, 0.3):
        fit.chain(s, (x, 8.8, middle), (x, 5.4, middle), 0.42, IRON)
    s.hull([(x, y, middle) for x, y in ((-0.9, 5.6), (0.9, 5.6), (-1.5, 4.3), (1.5, 4.3))] + [(x, y, middle + 0.3) for x, y in ((-0.9, 5.6), (0.9, 5.6), (-1.5, 4.3), (1.5, 4.3))], IRON)
    cut_box(s, (-2, 2), (2.2, 4.5), (middle - 1.3, middle + 1.3), BONE, 0.2)
    for x in (-1.7, 1.7):
        slab(s, (x - 0.15, x + 0.15), (2.9, 4.8), (middle - 1.36, middle + 1.36), IRON)
    for x, z, w, h in ((-9.4, -14.6, 3.2, 2.2), (-9.8, -10.4, 2.8, 1.7), (-6, -15.2, 2.4, 1.6), (-9.5, -14.4, 2.2, 3.9)):
        cut_box(s, (x - w / 2, x + w / 2), (0.05 if h < 3 else 2.25, h), (z - w / 2, z + w / 2), tone(STONE, 0.1), 0.2)
    cut_box(s, (6.4, 10.4), (0.05, 1.7), (-15.8, -11.8), shade(STONE, 0.85), 0.25)  # a roof blade half cut from its stone
    s.hull([(8.4 + x, y, -13.8 + z) for y, w in ((1.7, 1.4), (5, 1)) for x in (-w, w) for z in (-w, w)] + [(9.2, 8.2, -13.8)], shade(PALE, 0.9))
    s.hull([(8.4 + x, y, -13.8 + z) for x, y, z in ((-1.7, 1.7, -1.7), (-1.7, 1.7, 1), (-0.4, 1.7, -1.7), (-1.7, 5, -1.7), (-1.2, 4.2, 0.4))], shade(STONE, 0.85))
    fit.workbench(s, (8, 0.02, -5.6), 5.6, 0, 1.9, TIMBER, vise=False)
    fit.hammer(s, (7, 2.52, -5.5), 25, kind=2)
    for k in range(4):
        s.beam((8.4 + k * 0.5, 2.6, -6), (8.5 + k * 0.5, 2.6, -5 + 0.15 * (k % 2)), 0.14, STEEL, 6)
    fit.heap(s, (-3.6, 0, -5.4), 2.6, 0.7, 1.8, shade(BONE, 0.9), 30, 0.42)
    return figure(s, ([(-0.4, -3), (0.4, -3), (0.4, 2.2), (-0.4, 2.2)], WOOD, 0.4), ([(-3.2, 0.6), (-0.9, 2.9), (0, 2.9), (0, 1.7)], STEEL, 0.7), ([(3.2, 0.6), (0.9, 2.9), (0, 2.9), (0, 1.7)], STEEL, 0.7))


def tanner():
    s = Shape()
    hide = [(-1.7, 2.4), (1.7, 2.4), (2.4, 0.9), (1.6, -1.6), (0.7, -2.7), (-0.7, -2.7), (-1.6, -1.6), (-2.4, 0.9)]
    for x, z, c, yaw in ((-6.2, -8, HIDE, 20), (0.4, -11, shade(HIDE, 0.75), 0), (6.8, -8, 0xB88A5E, -20)):
        one = Shape()  # stretched in a frame that leans back
        for q in (-1, 1):
            one.beam((q * 3, 0.1, 0.6), (q * 2.6, 9.4, -0.6), 0.5, TIMBER)
        for y in (1.6, 8.6):
            slab(one, (-3.3, 3.3), (y, y + 0.55), (-0.5 + (y < 3) * 0.6, 0.1 + (y < 3) * 0.6), EDGE)
        plate(one, [(p, q + 5) for p, q in hide], (-0.1, 0.15), c)
        plate(one, [(p * 0.55, q * 0.6 + 5) for p, q in hide], (0.1, 0.32), shade(c, 1.2))
        s.add(one, (x, 0, z), yaw)
    for x, c in ((-9.4, shade(AMBER, 0.6)), (-5.8, shade(TEAL, 0.7)), (3.6, shade(HIDE, 0.6))):  # vats
        cask(s, (x, 0.05, -14.9), 1.5, 2.5, TIMBER, sides=14)
        s.cylinder((x, 2.4, -14.9), 1.25, 0.2, c, 14)
    fit.bucket(s, (-2.6, 0.02, -14), color=TIMBER, inside=0x3A4A52)
    s.hull([(-1 + x, y, -5.6 + z) for x in (-0.9, 0.9) for y, z in ((0.7, 1.4), (1.1, 1.4), (2.8, -1.4), (3.2, -1.4))], TIMBER)  # the beam a hide is scraped on
    s.hull([(-1 + x, y, -5.6 + z) for x in (-1.3, 1.3) for y, z in ((1.05, 1.5), (1.2, 1.5), (3.15, -1.35), (3.3, -1.35))], shade(HIDE, 1.1))
    for x in (-1.6, -0.4):
        slab(s, (x - 0.14, x + 0.14), (0.05, 2.7), (-6.8, -6.5), TIMBER)
    s.hull([(-1 + x, y, z) for x in (-0.9, 0.9) for y, z in ((2.55, -5.3), (2.75, -5.3), (2.4, -5.05))], STEEL)
    s.beam((6.6, 9, -16.4), (11.6, 9, -16.4), 0.3, IRON)
    for k in range(3):
        s.hull([(7 + k * 1.6 + a, y, z) for a in (0, 1.3) for y, z in ((9, -16.2), (9, -16.6), (3.6 + k % 2 * 1.2, -16.1), (3.6 + k % 2 * 1.2, -16.3))], (HIDE, 0xB88A5E, shade(HIDE, 0.7))[k])
    return figure(s, ([(p * 1.1, q) for p, q in hide], HIDE, 0.4), ([(-2.2, 2.2), (-1.2, 2.2), (-3.2, 3.1)], HIDE, 0.4), ([(2.2, 2.2), (1.2, 2.2), (3.2, 3.1)], HIDE, 0.4), ([(-1.1, 1.2), (1.1, 1.2), (0.6, -1.4), (-0.6, -1.4)], shade(HIDE, 1.3), 0.7))


def pot(s, at, r, c):
    lathe(s, at, [(0.45 * r, 0), (r, 0.9 * r), (0.5 * r, 1.9 * r), (0.65 * r, 2.2 * r)], lambda i, k: (c, shade(c, 1.15), COPPER)[i], 12)


def potter():
    s = Shape()
    lathe(s, (-6.6, 0, -12), [(4.6, 0.05), (5, 2.6), (4.5, 5.6), (3.2, 8.4), (1.4, 10), (1.2, WALL - 0.4)], lambda i, k: (tone(0xA8685A, 0.08), tone(0xA8685A, 0.08), tone(0x9A5F54, 0.08), NAVY, COPPER)[i], 16)
    for k in (0, 1, 2, 5, 6, 7):
        a = math.pi * (k + 0.5) / 4 + math.pi / 8
        s.beam((-6.6 + math.sin(a) * 5, 0.1, -12 + math.cos(a) * 5), (-6.6 + math.sin(a) * 3.6, 8, -12 + math.cos(a) * 3.6), 0.6, EDGE)
    for q in (-1, 1):  # the stoke hole
        s.hull([(-6.6 + q * x, y, z) for x, y in ((1, 0.1), (2, 0.1), (1, 2.9), (1.8, 3.1)) for z in (-8.4, -6.7)], shade(STONE, 0.9))
    s.hull([(-6.6 + x, y, z) for x, y in ((-2, 2.8), (2, 2.8), (-1.2, 4.2), (1.2, 4.2)) for z in (-8.6, -6.5)], STONE)
    slab(s, (-7.7, -5.5), (0.1, 2.9), (-8.2, -7.2), DEEP)
    s.hull([(-6.6 + x, y, -7.15 + z) for x, y in ((-0.9, 0.2), (0.9, 0.2), (0.4, 1.7), (-0.5, 1.3)) for z in (0, 0.1)], FLAME)
    lathe(s, (3.4, 0, -7), [(1.8, 0.05), (1.8, 0.45), (0.3, 0.5), (0.3, 1.9), (1.05, 2), (1.05, 2.2)], lambda i, k: (STONE, STONE, IRON, STONE, STONE)[i], 16)  # the wheel, kicked from below
    pot(s, (3.4, 2.2, -7), 0.7, 0x8F5B49)
    fit.stool(s, (3.4, 0.02, -9.1), 0, TIMBER)
    fit.bucket(s, (5.4, 0.02, -6.2), color=TIMBER, inside=0x6A5548)
    fit.table(s, (8.6, 0.02, -8.2), 3.6, 2.2, 90, TIMBER)
    for k in range(3):
        pot(s, (8.4 + 0.3 * (k % 2), 2.24, -9.3 + k * 1.1), 0.42, (0x8F5B49, 0x7A5044)[k % 2])
    fit.heap(s, (0.4, 0, -14.8), 2.4, 1.1, 2, 0x5C4A40, 30, 0.5)
    for y in (0.4, 2.9, 5.4):
        slab(s, (2.4, 11.2), (y, y + 0.26), (-16.6, -14.6), TIMBER)
        for k in range(5):
            pot(s, (3.3 + k * 1.75, y + 0.26, -15.6), 0.78 - 0.1 * ((k + round(y)) % 3), (0x8F5B49, 0x7A5044, shade(TEAL, 0.8), 0xA08C78)[(k * 3 + round(y)) % 4])
    for x in (2.2, 11.4):
        slab(s, (x - 0.2, x + 0.2), (0.05, 7.4), (-16.7, -14.5), IRON)
    return figure(s, ([(-1.2, -2.8), (1.2, -2.8), (2.3, -0.4), (0.9, 1.6), (-0.9, 1.6), (-2.3, -0.4)], 0xB9745C, 0.6), ([(-0.9, 1.5), (0.9, 1.5), (1.5, 2.7), (-1.5, 2.7)], COPPER, 0.7), ([(-2.1, -0.7), (2.1, -0.7), (2.1, 0), (-2.1, 0)], PALE, 0.8))


def weaver():
    s = Shape()
    for x in (-3.6, 3.6):  # the loom, as tall as a weaver can reach
        s.hull([(x + a, y, z) for a in (-0.28, 0.28) for y, z in ((0.05, -11), (0.05, -10.3), (7.4, -10.2), (7.4, -9.5))], TIMBER)
        slab(s, (x - 0.24, x + 0.24), (1.9, 2.4), (-10.6, -7.4), TIMBER)
        slab(s, (x - 0.24, x + 0.24), (0.05, 2.4), (-7.9, -7.4), TIMBER)
        slab(s, (x - 0.5, x + 0.5), (6.2, 6.5), (-10.3, -9.4), COPPER)
    for y, z, r in ((7.1, -9.9, 0.5), (2.6, -7.7, 0.6), (5.2, -9.8, 0.24)):
        s.beam((-4, y, z), (4, y, z), r, shade(TIMBER, 1.15), 8)
    s.hull([(x, y, z) for x in (-3.1, 3.1) for y, z in ((2.9, -7.7), (3, -7.7), (5, -9.05), (5.1, -9.0))], NAVY)  # cloth for the wall's banners
    for k in range(3):
        s.hull([(x, y, z) for x in (-3.1, 3.1) for y, z in ((3.2 + k * 0.6, -7.85 - k * 0.4), (3.4 + k * 0.6, -7.98 - k * 0.4), (3.26 + k * 0.6, -7.75 - k * 0.4))], (AMBER, shade(NAVY, 1.4))[k % 2])
    for k in range(13):
        slab(s, (-3.03 + k * 0.5, -2.97 + k * 0.5), (5, 7.1), (-9.6, -9.5), PALE)
    fit.stool(s, (0, 0.02, -5.8), 0, TIMBER)
    for i in range(3):  # bolts of cloth
        slab(s, (-11.4, -2.4), (0.5 + i * 2.2, 0.76 + i * 2.2), (-16.6, -14.4), TIMBER)
        for k in range(4):
            s.cylinder((-10.4 + k * 2.15, 1.5 + i * 2.2, -16.5), 0.72, 2.3, tone((shade(VIOLET, 1.1), shade(AMBER, 0.75), TEAL, NAVY, VERDI)[(k + i * 2) % 5]), 9, pitch=90)
    for x in (-11.6, -2.2):
        slab(s, (x - 0.2, x + 0.2), (0.05, 7.4), (-16.7, -14.3), IRON)
    fit.table(s, (7.6, 0.02, -8.4), 5, 2.4, 90, TIMBER)
    ribbon(s, [(7.6, 2.3, -10.4), (7.6, 2.34, -8), (7.6, 2.3, -5.9), (7.6, 1.7, -5.7), (7.6, 0.5, -5.6)], 1.9, (shade(VIOLET, 1.1), VIOLET))
    for k, c in enumerate((shade(AMBER, 0.75), TEAL, VIOLET)):  # thread on its reels
        lathe(s, (3.4 + k * 2.3, 0, -15), [(0.75, 0.05), (0.75, 0.3), (0.5, 0.35), (0.7, 1.2), (0.5, 2), (0.75, 2.05), (0.75, 2.3)], lambda i, j, c=c: (TIMBER, TIMBER, c, c, TIMBER, TIMBER)[i], 10)
    fit.basket(s, (3.4, 0.02, -11.6), 0.9, 1, HIDE, shade(BONE, 1.1))
    return figure(s, *(([(-2, -2.6 + k * 1.3), (2, -2.2 + k * 1.3), (2, -1.2 + k * 1.3), (-2, -1.6 + k * 1.3)], (shade(VIOLET, 1.2), VIOLET)[k % 2], 0.5) for k in range(4)), ([(-2.6, -3.2), (2.6, -3.2), (2.2, -2.5), (-2.2, -2.5)], TIMBER, 0.8), ([(-2.2, 2.4), (2.2, 2.4), (2.6, 3.1), (-2.6, 3.1)], TIMBER, 0.8))


# ---------------------------------------------------------------- stores
def crate(s, x, y, z, w, c, yaw=0):
    one = Shape()
    cut_box(one, (-w / 2, w / 2), (0, w), (-w / 2, w / 2), c, 0.12)
    for f in (0, 90, 180, 270):
        side = Shape()
        side.hull([(a, b, d) for a, b in ((-w * 0.4, 0.3), (-w * 0.2, 0.3), (w * 0.2, w - 0.3), (w * 0.4, w - 0.3)) for d in (w / 2 - 0.05, w / 2 + 0.14)], COPPER)
        turned(one, side, f)
    s.add(one, (x, y, z), yaw)


def sack(s, x, z, r, y=0.05):
    lathe(s, (x, y, z), [(0.8 * r, 0), (1.1 * r, 0.6 * r), (0.8 * r, 1.6 * r), (0.35 * r, 1.9 * r), (0.5 * r, 2.3 * r)], tone(STRAW, 0.08), 10)


def stores():
    """The storehouse: crates, casks and the sling of the hoist."""
    s = Shape()
    for x, y, z, w, c, yaw in ((-10, 0.05, -15.2, 2.8, WOOD, 4), (-6.9, 0.05, -15.3, 2.6, shade(WOOD, 1.3), -6), (-8.6, 2.85, -15.2, 2.4, HIDE, 12), (-10.2, 0.05, -11.8, 2.4, HIDE, 20), (-3.9, 0.05, -15.4, 2.6, WOOD, 3),
                               (10, 0.05, -15.2, 2.8, shade(WOOD, 1.2), -5), (10.2, 2.85, -15.1, 2.4, WOOD, 14), (7, 0.05, -15.4, 2.4, NAVY, 8), (4.2, 0.05, -15.5, 2.4, shade(WOOD, 1.15), -4), (5.6, 2.45, -15.4, 2.2, HIDE, 9)):
        crate(s, x, y, z, w, c, yaw)
    for x, z in ((10.2, -11.2), (10.4, -8.8)):
        cask(s, (x, 0.05, z), 1.05, 2.8, TIMBER)
    for x, y, z, yaw in ((-0.6, 0.02, -15.6, 10), (0.9, 0.02, -15.4, 70), (0.2, 1.0, -15.5, 40), (-10.2, 0.02, -8.6, 30), (-8.8, 0.02, -9.4, 80)):
        fit.sack(s, (x, y, z), 0.85, STRAW, yaw)
    desk(s, (0, 0.02, -8.2), 5, 2.4)  # where the count is kept, and the scale
    s.beam((0, 2.5, -8.2), (0, 4.6, -8.2), 0.22, COPPER, 6)
    s.beam((-1.4, 4.3, -8.2), (1.4, 4.6, -8.2), 0.18, COPPER, 5)
    for q, y in ((-1.35, 3.1), (1.35, 3.4)):
        lathe(s, (q, y, -8.2), [(0.2, 0), (0.6, 0.16)], COPPER, 10)
        s.beam((q, y + 0.1, -8.2), (q, y + 1.2, -8.2), 0.06, IRON, 3)
    return figure(s, ([(-2.6, -2.6), (2.6, -2.6), (2.6, 2.2), (-2.6, 2.2)], WOOD, 0.4), ([(-2.6, -2.6), (-1.6, -2.6), (2.6, 2.2), (1.6, 2.2)], COPPER, 0.8), ([(-2.9, 2), (2.9, 2), (2.9, 2.8), (-2.9, 2.8)], PALE, 0.8))


def stalls():
    """Three open stalls along the back, each with a trough and straw. Beasts later stand here."""
    s = Shape()
    for x in (-11.2, -3.8, 3.8, 11.2):
        s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((0.05, -16.8), (7.6, -16.8), (0.05, -8), (3.8, -7.4))], NAVY)
        s.hull([(x + a, y, z) for a in (-0.5, 0.5) for y, z in ((7.5, -16.8), (8.1, -16.8), (3.7, -7.3), (4.3, -7.3))], COPPER)
        fin(s, x, -7.8, 0, 0.05, 6.4, 1.2, 0.3, 0.6)
    for x in (-7.5, 0, 7.5):
        s.hull([(x + a, y, z) for a, z, y in ((-2.8, -16.7, 3), (2.8, -16.7, 3), (-2.8, -14.6, 3), (2.8, -14.6, 3), (-2.4, -16.7, 0.8), (2.4, -16.7, 0.8), (-2.4, -15.2, 0.8), (2.4, -15.2, 0.8))], STONE)
        s.rock((x, 3.1, -15.7), (4.6, 1.5, 1.7), STRAW, 3)
        s.rock((x + 1, 0.4, -12), (3.8, 1.2, 3), shade(STRAW, 0.9), 9)
    shoe = [(-2.2, 2.6), (-2.5, 0.2), (-1.5, -2.2), (0, -2.9), (1.5, -2.2), (2.5, 0.2), (2.2, 2.6)]
    return figure(s, *(([a, b, (b[0] * 0.55, b[1] * 0.55 + 0.35), (a[0] * 0.55, a[1] * 0.55 + 0.35)], (PALE, shade(PALE, 0.88))[k % 2], 0.6) for k, (a, b) in enumerate(zip(shoe, shoe[1:]))))


def silo():
    """The granary's drum is held up by its insulators and lets grain down onto the heap."""
    s = Shape()
    lathe(s, (0, 0, -9.6), [(0.8, 5.6), (4.6, 8.4), (4.9, 9), (4.9, 13), (3.6, 14.4)], lambda i, k: (shade(STONE, 0.95), COPPER, shade(STEEL, 0.9 + 0.05 * (k * 5 % 3)), NAVY)[i], 18)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, z = math.sin(a), math.cos(a)
        s.beam((x * 7, 0.1, -9.6 + z * 7), (x * 5, 13.4, -9.6 + z * 5), 0.9, shade(EDGE, 0.9))
        s.hull([(x * 5.9 + p, 7.2 + b, -9.6 + z * 5.9 + d) for p, b, d in ((-1.2, 0, 0), (1.2, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, 1.2), (0, 0, -1.2))], COPPER)
    lathe(s, (0, 0, -9.6), [(4, 0.05), (2.8, 1), (1.5, 2.1), (0.35, 3.2), (0.3, 5.8)], lambda i, k: tone(STRAW, 0.08), 14)
    for x, z, r in ((-10, -5, 1.3), (-10.2, -8, 1.2), (10, -5.2, 1.3), (10.2, -14.6, 1.4), (-9.6, -14.8, 1.4), (7.6, -15.2, 1.1)):
        sack(s, x, z, r)
    stalk = ([(-0.2, -3), (0.2, -3), (0.2, 2.6), (-0.2, 2.6)], STRAW, 0.4)
    ears = [([(q * 0.2, y), (q * 1.9, y + 1.3), (q * 1.6, y + 2.2), (q * 0.2, y + 1)], STRAW, 0.6) for k, y in enumerate((-1.6, 0, 1.4)) for q in (-1, 1)]
    return figure(s, stalk, *ears)


# ---------------------------------------------------------------- rooms: what people live with
def desk(s, at, wide, high):
    """A plain heavy table: four boards on two trestles, with a rail between them."""
    x, y, z = at
    for k in range(4):
        slab(s, (x - wide / 2, x + wide / 2), (y + high - 0.22, y + high), (z - 1.12 + k * 0.57, z - 0.58 + k * 0.57), tone(TIMBER, 0.08))
    for q in (-1, 1):
        s.hull([(x + q * (wide / 2 - 0.5) + a, y + b, z + c) for a in (-0.14, 0.14) for b, c in ((0, -0.85), (0, 0.85), (high - 0.2, -0.55), (high - 0.2, 0.55))], shade(TIMBER, 0.85))
        slab(s, (x + q * (wide / 2 - 0.5) - 0.2, x + q * (wide / 2 - 0.5) + 0.2), (y, y + 0.25), (z - 1.05, z + 1.05), shade(TIMBER, 0.75))
    slab(s, (x - wide / 2 + 0.4, x + wide / 2 - 0.4), (y + 0.7, y + 0.95), (z - 0.12, z + 0.12), shade(TIMBER, 0.9))
    return s


def hearth():
    """A storm stove against the wall, z = 0, and a table with stools before it."""
    s = Shape()
    mass(s, 0.05, 1.4, (3.4, 1.9), (3.2, 1.7), shade(STONE, 0.8), (2, 1), (1, 1), c=0.6, trim=COPPER, at=(0, 2), lift=0.2)
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x in (2.1, 3) for y, z in ((1.4, 0.1), (1.4, 3.2), (6.2, 0.1), (6.2, 2.9))], STEEL)
    slab(s, (-2.2, 2.2), (1.4, 6.2), (0.1, 0.5), DEEP)
    s.hull([(x, y, z) for x, y, z in ((-3.6, 6.2, 0.1), (3.6, 6.2, 0.1), (-3.6, 6.2, 3.6), (3.6, 6.2, 3.6), (-3.6, 7, 0.1), (3.6, 7, 0.1), (-3.6, 7, 3.6), (3.6, 7, 3.6), (-1.1, 10, 0.1), (1.1, 10, 0.1), (-1.1, 10, 1.9), (1.1, 10, 1.9))], NAVY)
    slab(s, (-0.8, 0.8), (10, WALL - 0.4), (0.1, 1.6), COPPER)
    desk(s, (0, 0.02, 8.6), 3.8, 2.2)
    for x, z in ((-0.9, 6.6), (0.9, 10.6)):
        lathe(s, (x, 0, z), [(0.62, 0.05), (0.4, 0.4), (0.62, 1.15), (0.68, 1.35)], TIMBER, 9)
    lathe(s, (0.8, 2.2, 8.4), [(0.18, 0), (0.24, 0.42)], COPPER, 6)
    return lathe(s, (-0.7, 2.2, 8.8), [(0.25, 0), (0.55, 0.2)], PALE, 8)


def fire():
    s = Shape()
    for x, z, h in ((-1.2, 1.7, 2.4), (-0.3, 2.1, 3.8), (0.6, 1.6, 3.2), (1.3, 2.1, 2.1)):
        s.hull([(x + a * 0.6, 1.5 + b * h, z + c * 0.5) for a, b, c in ((-1, 0.25, 0), (1, 0.25, 0), (0, 0.25, 1), (0, 0.25, -1), (0, 0, 0), (0.3, 1, 0))], WARM)
    return s


def bunks():
    """Two beds, one over the other, hung between blades. z = 0 is the wall; the beds lie along it."""
    s = Shape()
    for y, c in ((1.1, NAVY), (5.3, shade(VERDI, 0.8))):
        slab(s, (-4, 4), (y, y + 0.5), (0.2, 3.9), shade(WOOD, 1.2))
        slab(s, (-3.8, 3.8), (y + 0.5, y + 0.95), (0.4, 3.7), shade(BONE, 1.1))
        slab(s, (-1.6, 3.9), (y + 0.9, y + 1.35), (0.3, 3.85), c)
        slab(s, (-3.6, -2.1), (y + 1.05, y + 1.6), (0.7, 3.3), 0xCDD2DA)
    for x in (-4.3, 4.3):
        s.hull([(x + a, y, z) for a in (-0.3, 0.3) for y, z in ((0.05, 0.1), (0.05, 4.2), (7.4, 3.9), (8.4, 0.1))], shade(STEEL, 0.7))
    for y in (2.6, 3.9):
        slab(s, (2.4, 4.2), (y, y + 0.3), (3.9, 4.25), COPPER)
    return s


def bar():
    """The long counter of an inn, with casks hung in the wall behind it. z = 0 is that wall; the keeper stands between."""
    s = Shape()
    s.hull([(x, y, z) for x in (-7, 7) for y, z in ((0.05, 5), (0.05, 6.4), (3.1, 4.8), (3.1, 7))], shade(STEEL, 0.75))
    plates(s, [(-6.9, 0.1, 6.4), (6.9, 0.1, 6.4), (6.9, 2.9, 6.9), (-6.9, 2.9, 6.9)], 5, 1, (NAVY, STEEL), 0.2)
    cut_box(s, (-7.4, 7.4), (3.1, 3.55), (4.6, 7.3), TIMBER, 0.15)
    slab(s, (-7, 7), (0.05, 3), (0.1, 1.8), shade(WOOD, 1.1))
    slab(s, (-7, 7), (8.4, 8.8), (0.1, 1.8), EDGE)
    for x in (-4.6, 0, 4.6):
        cask(s, (x, 5.4, 0.1), 1.8, 2.6, tilt=(90, 0), sides=14)
    for k in range(6):
        lathe(s, (-5.5 + k * 2.2, 8.8, 1), [(0.45, 0), (0.45, 0.9), (0.15, 1.8)], (VERDI, AMBER, VIOLET)[k % 3], 5)
    lathe(s, (3.6, 3.55, 5.4), [(0.6, 0), (0.7, 1), (0.5, 1.02)], COPPER, 10)
    for k in range(4):
        x = -5.1 + k * 3.4
        lathe(s, (x, 0, 9), [(0.7, 0.05), (0.4, 0.4), (0.4, 1.5), (0.8, 1.7), (0.8, 2), (0.6, 2.1)], shade(WOOD, 1.25 + 0.15 * (k % 2)), 10)
    return s


def lamp():
    """A cut lamp held in the air by its own current; its origin is its middle."""
    return lathe(Shape(), (0, 0, 0), [(0.05, -1.7), (0.95, 0.2), (0.05, 1.3)], lambda i, k: shade(WARM, (1, 0.82)[k % 2]), 5)


def arc():
    """A thin bolt that never ends, from y = 0 to 8, with a finer line that curls round it."""
    s = Shape()
    pts = [(0, 0, 0), (0.7, 1.3, 0.2), (-0.5, 2.2, -0.2), (0.5, 3.8, 0.3), (-0.8, 4.9, 0), (0.3, 6.4, -0.3), (0, 8, 0)]
    tube(s, pts, 0.15, LIGHT)
    tube(s, [pts[2], (-1.6, 1.4, 0.4), (-1.9, 0.4, 0.2)], (0.1, 0.08, 0.02), LIGHT)
    tube(s, [pts[4], (-1.9, 5.9, -0.4), (-1.7, 7, -0.6)], (0.1, 0.08, 0.02), LIGHT)
    return tube(s, spiral((0, 0.6, 0), 1.7, 6.6, 2.2, 16, 0.55), 0.07, shade(LIGHT, 1.15))


def sentry():
    """A suit of armour on watch with nobody in it: there is nothing behind the visor. It stands on its own block; y = 0 is the ground."""
    s = Shape()
    cut_box(s, (-2.2, 2.2), (-4, 0.7), (-1.9, 1.9), shade(STONE, 0.9), 0.3)
    for q in (-1, 1):
        lathe(s, (q * 0.85, 0.7, 0), [(0.75, 0), (0.6, 0.6), (0.42, 1), (0.62, 1.9), (0.5, 2.4), (0.72, 2.8), (0.75, 4)], lambda i, k: shade(STEEL, (0.6, 0.8, 0.9, 0.8, 0.7, 0.84)[i]), 10)
        s.hull([(q * 0.85 + a, y, z) for a, y, z in ((-0.55, 0.7, 0), (0.55, 0.7, 0), (-0.4, 0.7, 1.4), (0.4, 0.7, 1.4), (0, 1.3, 0.4), (0, 0.9, 1.7))], DEEP)
    lathe(s, (0, 0, 0), [(1.75, 4.1), (1.5, 5), (1.15, 5.5), (1.75, 6.9), (1.7, 7.9), (1.2, 8.5), (0.85, 8.6), (0.8, 9), (0.6, 8.95), (0.55, 8.2)], lambda i, k: (shade(STEEL, 0.8), shade(HIDE, 0.7), shade(STEEL, 0.86), shade(STEEL, 0.94), shade(STEEL, 0.86), shade(STEEL, 0.7), COPPER, DEEP, DEEP)[i], 14)
    for q in (-1, 1):
        lathe(s, (q * 2.1, 6.9, 0), [(1.1, 0), (1.15, 0.5), (0.8, 1.1), (0.2, 1.4)], lambda i, k: shade(STEEL, (0.7, 0.84, 0.94)[i]), 12)
    s.beam((-2.3, 7.2, 0), (-2.6, 5.4, 0.5), 0.9, STEEL, 8)
    s.beam((-2.6, 5.5, 0.4), (-1.5, 4.7, 1.5), 0.85, shade(STEEL, 0.8), 8)
    s.beam((2.3, 7.2, 0), (3.1, 5.9, 0.7), 0.9, STEEL, 8)
    s.beam((3.1, 6, 0.6), (3.1, 6.6, 2), 0.85, shade(STEEL, 0.8), 8)
    s.beam((3.1, 0.7, 2.1), (3.1, 13, 2.1), 0.36, WOOD, 6)  # its halberd
    s.hull([(3.1 + a, y, 2.1 + b) for a, y, b in ((0.1, 10, 0), (0.1, 12.4, 0), (1.9, 9.6, 0), (2.4, 11.4, 0), (1.9, 13, 0), (0.6, 11.2, 0.14), (0.6, 11.2, -0.14))], PALE)
    s.hull([(3.1 + a, y, 2.1 + b) for a, y, b in ((-0.35, 13, 0), (0.35, 13, 0), (0, 13, 0.25), (0, 13, -0.25), (0, 15.6, 0))], PALE)
    y = 9.1  # the helm, turned to look round
    lathe(s, (0, y, 0), [(0.95, 0), (1.1, 0.6), (1.1, 1.5), (0.75, 2.2), (0.1, 2.6)], lambda i, k: DEEP if i == 1 and k in (0, 1, 17) else shade(STEEL, (0.7, 0.84, 0.9, 0.94)[i]), 18, 35)
    s.hull([(math.sin(0.6) * r + math.cos(0.6) * a, y + h, math.cos(0.6) * r - math.sin(0.6) * a) for r, h, a in ((1.05, 0.2, 0.3), (1.05, 0.2, -0.3), (1.05, 1.6, 0.12), (1.7, 0.6, 0))], shade(STEEL, 0.94))
    for k in range(5):
        r = -0.2 - 0.5 * k
        s.hull([(math.sin(0.6) * (r + d) + math.cos(0.6) * a, y + h, math.cos(0.6) * (r + d) - math.sin(0.6) * a) for d, h, a in ((0.4, 2.5 - 0.2 * k, 0.16), (0.4, 2.5 - 0.2 * k, -0.16), (-0.3, 2.3 - 0.4 * k, 0), (-0.1, 3.8 - 0.45 * k, 0))], shade(NAVY, 0.8))
    return s


# ---------------------------------------------------------------- the two inns
def top_inn():
    """The inn: two storeys of windows under a pair of raised wings, with a moon between them."""
    s, e, k = Shape(), EAVE, 0.92
    storey(s, (BONE, shade(BONE, 0.92)))
    belt(s, (13.7, 10.4), (e, e + 0.8), NAVY, caps=True)
    for f in (0, 180):  # a gallery rail
        one = Shape()
        for a in (-9.8, 0, 9.8):
            slab(one, (a - 0.3, a + 0.3), (e + 0.8, e + 2.8), (9.7, 10.2), EDGE)
        slab(one, (-13, 13), (e + 2.6, e + 3), (9.6, 10.3), COPPER)
        turned(s, one, f)
    y = e + 0.8 + GAP * k
    brackets(s, (12.4 * k, 9.2 * k), (y - GAP * k - 0.05, y + 0.05), COPPER)
    mass(s, y, y + 7, (12.4 * k, 9.2 * k), (13 * k, 9.2 * k), (MIST, BONE), (5, 1), (3, 1))
    for f in (0, 180):
        one = Shape()
        for x in SLITS:
            port(one, x * k, y + 1.7 * k, 1.2 * k, 4.2 * k, 9.6 * k - 0.4, glass=DEEP, lean=1)
        port(one, 0, y + 1.4, 3.4, 4, 9.2 * k, lean=1)
        turned(s, one, f)
    y += 7
    for q in (-1, 1):
        def at(x, up):
            return y + 0.2 + x * 0.42 + up  # noqa: B023
        s.hull([(q * x, h, z) for z in (-8.2, 8.2) for x, h in ((0, y - 0.1), (11.8, y - 0.1), (0, at(0, 0)), (11.8, at(11.8, 0)))], shade(MIST, 0.8))
        s.hull([(q * x, at(x, u), z) for x in (0.2, 13.2) for u, z in ((0, 9.6), (0.8, 9.6), (0, -9.6), (0.8, -9.6), (8, 0))], shade(VIOLET, 0.65))
        for f in (1, -1):
            quad = [(q * 0.2, at(0.2, 0.8), f * 9.6), (q * 13.2, at(13.2, 0.8), f * 9.6), (q * 13.2, at(13.2, 8), 0), (q * 0.2, at(0.2, 8), 0)]
            plates(s, quad if q * f > 0 else [quad[1], quad[0], quad[3], quad[2]], 3, 2, (VIOLET, shade(NAVY, 1.15), shade(VIOLET, 1.2)), 0.5, skew=0.06)
            rafter(s, (q * 0.2, at(0.2, 0.2), f * 9.7), (q * 13.5, at(13.5, 0.2), f * 9.7), 1.3, 0.8)
            rafter(s, (q * 13.2, at(13.2, 0.5), f * 9.7), (q * 13.2, at(13.2, 8.5), 0), 1.5, 0.9)
        s.hull([(q * x, at(x, u), z) for x, u, w in ((0.2, 7.9, 0.5), (13, 7.9, 0.5), (0.2, 9, 0.3), (15.2, 10.8, 0.08)) for z in (-w, w)], PALE)
        one = Shape()
        port(one, 0, at(12, 0), 1.8, 4.4, 13.2, out=0.6)
        turned(s, one, 90 * q)
    ring = [math.radians(35 + 41.7 * n) for n in range(8)]  # the moon
    for n, (a, b) in enumerate(zip(ring, ring[1:])):
        def r(t, i):
            return 4.4 - 2.6 * math.sin(math.pi * i / 7)
        s.hull([(math.cos(t) * p + 0.4, y + 9.4 + math.sin(t) * p, z) for t, i in ((a, n), (b, n + 1)) for p in (4.5, r(t, i)) for z in (9.4, 10.2)], shade(AMBER, 0.85))
    s.beam((0, y + 0.6, 9.8), (0, y + 5.6, 9.8), 0.6, COPPER)
    return s


def top_tavern():
    """The tavern: one long slope down to the street with lit dormers, a great flue, and a tankard on the sign."""
    s, e = Shape(), EAVE
    storey(s, (SLATE, shade(BONE, 0.9)))
    s.hull([(x, e + y, z) for x in (-13.6, 13.6) for y, z in ((-0.1, 11), (0.9, 11), (12.5, -5), (0.9, -10.4), (-0.1, -10.4))], shade(TEAL, 0.62))
    plates(s, [(-13.6, e + 0.9, 11), (13.6, e + 0.9, 11), (13.6, e + 12.5, -5), (-13.6, e + 12.5, -5)], 8, 4, (TEAL, shade(TEAL, 1.15), shade(VERDI, 0.9)), 0.5, skew=0.07)
    plates(s, [(13.6, e + 0.9, -10.4), (-13.6, e + 0.9, -10.4), (-13.6, e + 12.5, -5), (13.6, e + 12.5, -5)], 5, 1, (TEAL, shade(TEAL, 0.88)), 0.5)
    slab(s, (-13.8, 13.8), (e - 0.3, e + 0.8), (10.7, 11.4), EDGE)
    s.hull([(x, e + y, z) for x, y, w in ((-14, 12.3, 0.6), (14, 12.3, 0.6), (-14.9, 14.6, 0.1), (14.4, 13.6, 0.3)) for z in (-5 - w, -5 + w)], PALE)
    for q in (-1, 1):
        rafter(s, (q * 13.6, e + 0.9, 11.1), (q * 13.6, e + 12.7, -5), 1.4, 0.9)
        rafter(s, (q * 13.6, e + 0.9, -10.5), (q * 13.6, e + 12.7, -5), 1.4, 0.9)
        tri = [(q * 13.6, e, 10.6), (q * 13.6, e, -10)]
        shards(s, along(*tri[:: q], 3), (q * 13.6, e + 12, -5), (SLATE, shade(SLATE, 0.88)), 0.35)
        one = Shape()  # dormers: a blade each
        x = 7.4 * q
        one.hull([(x + a, e + y, z) for a, y in ((-2.4, 2), (2.4, 2), (-2.4, 5), (2.4, 6.6)) for z in (8.6, 0)], shade(BONE, 0.95))
        one.hull([(x + a, e + y, z) for a, y in ((-3.2, 4.8), (3.2, 7), (-3.2, 5.7), (3.2, 8.1)) for z in (9.6, -0.5)], NAVY)
        port(one, x, e + 2.4, 2.6, 2.4, 8.6, lean=1, out=0.6)
        s.add(one)
    lathe(s, (0, e, -3), [(3.6, 4), (3.1, 8), (2.3, 13), (2.2, 14.6), (3.1, 15.2), (3.1, 16.4), (2, 17), (2.1, 20.4), (3.2, 21.6), (2.9, 23), (1.9, 23.1), (1.8, 21)],
          lambda i, k: COPPER if i in (3, 4, 8, 9) else DEEP if i == 10 else shade(STONE, 0.82 + 0.05 * ((k * 5 + i * 3) % 7)), 16)
    x, y, z = SIGN[0], SIGN[1] - WALL - GAP, SIGN[2] + DEPTH / 2
    for pts, c, d in (([(-1.9, -2.8), (0.9, -2.8), (1.1, 1), (-2.1, 1)], AMBER, 0.6), ([(-2.3, 0.8), (1.3, 0.8), (0.9, 2.4), (-0.5, 2.9), (-1.9, 2.2)], 0xEEF0F4, 0.8),
                      ([(1, -0.2), (2.5, -0.2), (2.5, 0.5), (1, 0.5)], COPPER, 0.4), ([(1, -2.1), (2.5, -2.1), (2.5, -1.4), (1, -1.4)], COPPER, 0.4), ([(1.9, -1.6), (2.6, -1.6), (2.6, 0), (1.9, 0)], COPPER, 0.5)):
        plate(s, [(x + a, y + b) for a, b in pts], (z - 0.3, z + d), c)
    return s


# ---------------------------------------------------------------- the shrine: nobody rules the storm here, they only give it a place to come down
SHRINE_Z = 7.0  # its front edge, from the middle of the lot


def shrine_base():
    s = Shape()
    one = Shape()
    mass(one, DOWN, -0.9, (17, 14.6), (16.2, 13.6), (shade(STONE, 0.78), shade(STONE, 0.66), shade(FOOT, 1.35)), (5, 2), (3, 2), (0, 0), 2.2, STONE, lift=0.5, bare=0.4, skew=0.08, caps=False)
    belt(one, (16.4, 13.8), (-0.9, -0.15), EDGE, 2.2, caps=True)
    s.add(one, (0, 0, -13.6))
    for i in range(4):
        for j in range(3):
            x, z = -15 + i * 7.5, -26 + j * 8.6
            slab(s, (x + 0.08, x + 7.42), (-0.3, 0), (z + 0.08, z + 8.52), tone((shade(STONE, 1.2), shade(SLATE, 0.8))[(i + j) % 2], 0.03))
    for k, (w, d) in enumerate(((6, 5), (4.6, 3.6))):
        s.hull(cut_ring((w, d), k * 0.9 - 0.02, 1.2, (0, -17)) + cut_ring((w - 0.3, d - 0.3), k * 0.9 + 0.9, 1.2, (0, -17)), (NAVY, PALE)[k])
    lathe(s, (0, 1.75, -17), [(1.8, 0), (1.1, 1.4), (1.3, 2.4), (3, 3.6), (3.2, 4.2), (2.4, 4.3), (0.6, 3.4)], lambda i, k: (COPPER, DEEP, COPPER, COPPER, PALE, DEEP)[i], 18)
    for q in (-1, 1):  # benches, and conductors that rise beside the bowl
        for z in (-9.6, -5.4):
            slab(s, (q * 8.6 - 3, q * 8.6 + 3), (1.5, 2), (z - 0.8, z + 0.8), shade(WOOD, 1.3))
            for x in (-2.3, 2.3):
                slab(s, (q * 8.6 + x - 0.3, q * 8.6 + x + 0.3), (0.02, 1.5), (z - 0.6, z + 0.6), DEEP)
        s.beam((q * 9.6, 0, -19.6), (q * 8.4, 15, -19.6), 0.9, COPPER, 5)
        for y in (4, 7, 10):
            s.hull([(q * (9.6 - 0.08 * y) + a, y + b, -19.6 + c) for a, b, c in ((-1.4, 0, 0), (1.4, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, 1.4), (0, 0, -1.4))], PALE)
    return s


def shrine_wall():
    """Three slabs like axe heads with light between them; +X is outside. The same end for end."""
    s = Shape()
    for z, w, high, c in ((-8.7, 3.7, 17, SLATE), (0, 4.2, 23, STEEL), (8.7, 3.7, 17, SLATE)):
        for x0, x1, h0, h1, col in ((-0.9, 0.7, 0.02, high, shade(c, 0.72)),):
            s.hull([(x, y, z + q * r) for x, y, r in ((x0, h0, w), (x1 + 0.8, h0, w), (x0, h1 - 2.6, w * 0.92), (x1, h1 - 2.6, w * 0.92), (-0.4, h1, w * 0.5), (0.2, h1, w * 0.5)) for q in (-1, 1)], col)
        for f in (90, -90):
            one, out = Shape(), 1.5 if f == 90 else 0.9
            m = z if f == -90 else -z
            top = (0.7 if f == 90 else 0.9)
            plates(one, [(m - w * 0.96, 0.4, out), (m + w * 0.96, 0.4, out), (m + w * 0.88, high - 2.8, top), (m - w * 0.88, high - 2.8, top)], 2, 2, (c, shade(c, 1.12), shade(c, 0.9)), 0.3, skew=0.12)
            turned(s, one, f)
        s.hull([(x, y, z + q * r) for x, y, r in ((-1.2, high - 2.8, w * 0.95), (1.1, high - 2.8, w * 0.95), (-0.5, high + 0.5, w * 0.5), (0.4, high + 0.5, w * 0.5)) for q in (-1, 1)], PALE)
        fin(s, 0.9, z, 90, -12, high - 5, 2, 0.4, 0.9)
    for z in (-4.6, 4.6):
        for y in (4, 9, 14):
            slab(s, (-0.3, 0.3), (y, y + 0.6), (z - 0.8, z + 0.8), COPPER)
    return s


def shrine_roof():
    """Four great blades lean together over the bowl without touching; the bolt comes down between them. y = 0 is the shrine's floor."""
    s, y = Shape(), 24.6
    w, d = 15.6, 13.4
    ring = [(-w, d), (w, d), (w, -d), (-w, -d)]
    for k in range(4):  # the frame they stand on
        a, b = np.array(ring[k]), np.array(ring[(k + 1) % 4])
        s.hull([(p[0] * t, y + h, p[1] * t) for p in (a, b) for t, h in ((1, 0), (1.05, 0.9), (0.84, 0), (0.84, 0.9))], (EDGE, shade(EDGE, 0.94))[k % 2])
    high = (25, 18, 31, 21)
    for k in range(4):
        a, b = np.array(ring[k]) * 0.98, np.array(ring[(k + 1) % 4]) * 0.98
        m = (a + b) / 2
        a, b = m + (a - m) * 0.93, m + (b - m) * 0.93
        mid, tip = m * 0.52, m * 0.2 + (b - m) * 0.16
        P = [(*a, y + 1), (*b, y + 1), (*(mid + (a - m) * 0.62), y + 9), (*(mid + (b - m) * 0.62), y + 9), (*tip, y + high[k])]
        P = [(p[0], p[2], p[1]) for p in P]
        inner = [(q[0] * 0.84, q[1], q[2] * 0.84) for q in P]
        c = (NAVY, VIOLET)[k % 2]
        s.hull(P[:4] + inner[:4], shade(c, 0.62))
        s.hull(P[2:] + inner[2:], shade(c, 0.62))
        plates(s, [P[0], P[1], P[3], P[2]], 4, 1, (c, shade(c, 1.2)), 0.55, skew=0.08)
        shards(s, along(P[2], P[3], 3), P[4], (shade(c, 1.2), c, shade(c, 1.35)), 0.5)
        for p, q in ((P[0], P[2]), (P[1], P[3]), (P[2], P[4]), (P[3], P[4])):
            s.beam(p, q, 0.95, EDGE)
        s.beam(np.array(P[4]) - (0, 1.5, 0), np.array(P[4]) + (0, 4.5, 0), 0.5, COPPER)
    return s


# ---------------------------------------------------------------- the set
# ---------------------------------------------------------------- what stands between two houses: x across the gap, +Z the street, y = 0 its highest ground
NARROW, WIDE = 10.0, 20.0  # the two widths of gap the plan makes; a piece is scaled a little to fit


def curtain(s, x, high, z=0.0, thick=1.1, deep=16, color=(SLATE, STEEL, shade(SLATE, 0.9)), live=True):
    """A length of battlement: battered foot, armoured faces, a course, raked merlons, and one dead copper bar held off it."""
    a, b = x
    w, m = b - a, (a + b) / 2
    slab(s, (a, b), (-deep, high), (z - thick, z + thick), shade(STONE, 0.66))
    s.hull([(p, y, z + q * (thick + d)) for p in (a, b) for y, d in ((-deep, 1.9), (0.9, 0.95), (1.5, 0.3)) for q in (-1, 1)], shade(STONE, 0.84))
    for f in (0, 180):
        one = Shape()
        plates(one, [(-w / 2, 1.6, thick), (w / 2, 1.6, thick), (w / 2, high - 1.4, thick), (-w / 2, high - 1.4, thick)], max(2, round(w / 3.4)), 2, color, 0.34, skew=0.07)
        turned(s, one, f, (m, 0, z))
    slab(s, (a, b), (high - 1.3, high - 0.6), (z - thick - 0.55, z + thick + 0.55), EDGE)
    n = max(2, round(w / 2.7))
    for k in range(n):  # the merlons rake out like the wall's blades
        c = a + (k + 0.5) * w / n
        s.hull([(c + q * r, y, z + d) for q in (-1, 1) for r, y, d in ((0.92, high - 0.6, -0.8), (0.92, high - 0.6, 1.25), (0.8, high + 1.6, -0.5), (0.8, high + 2.5, 1.55), (0.8, high + 1.4, 1.5))], tone(shade(STEEL, 0.94), 0.07))
    if live:
        slab(s, (a, b), (high - 2.3, high - 1.9), (z + thick + 0.8, z + thick + 1.05), COPPER)
        for k in range(2):
            c = a + (k + 0.5) * w / 2
            s.hull([(c + p, high - 2.1 + q, z + d) for p, q in ((-0.6, 0), (0.6, 0), (0, 0.5), (0, -0.5)) for d in (thick, thick + 1.3)], PALE)
    return s


def buttress(s, x, z, high, wide=1.5, out=2.4, deep=16):
    """Two steps of cut stone against a wall, looking to +Z."""
    s.hull([(x + q * wide / 2, y, z + d) for q in (-1, 1) for y, d in ((-deep, 0), (-deep, out + 1.2), (high * 0.42, out), (high * 0.56, out * 0.62), (high * 0.56, 0))], shade(EDGE, 0.86))
    return s.hull([(x + q * wide * 0.42, y, z + d) for q in (-1, 1) for y, d in ((high * 0.4, 0), (high * 0.4, out * 0.6), (high * 0.84, out * 0.5), (high, 0))], shade(EDGE, 0.95))


def joint_wall():
    s = curtain(Shape(), (-5, 5), 8.4)
    for x in (-2.9, 2.9):
        buttress(s, x, 1.1, 6)
    one = Shape()  # an arrow slot with a lamp niche's depth
    port(one, 0, 2.4, 0.9, 3, 1.4, lean=1, glass=NIGHT)
    return s.add(one)


def joint_long():
    s = curtain(Shape(), (-10, 10), 9, deep=29)
    for x in (-7.6, 0, 7.6):
        buttress(s, x, 1.1, 7, 1.8, 3, 29)
    for x in (-3.8, 3.8):
        port(s, x, 2.6, 1, 3.2, 1.4, lean=1, glass=NIGHT)
    return s


def joint_gate():
    """The way to the back of a row, barred."""
    s = Shape()
    for q in (-1, 1):
        s.hull([(q * x, y, z) for x in (3.5, 5) for y, z in ((-16, -2.6), (-16, 3.1), (1.4, -1.9), (1.4, 2.3), (9.2, -1.5), (9.2, 1.7))], shade(STONE, 0.92))
        plates(s, [(q * 4.25 - 0.7, 1.7, 2.24), (q * 4.25 + 0.7, 1.7, 2.24), (q * 4.25 + 0.7, 8.8, 1.73), (q * 4.25 - 0.7, 8.8, 1.73)], 1, 3, (SLATE, STEEL), 0.3)
        s.hull([(q * 4.25 + a, y, z) for a in (-0.95, 0.95) for y, z in ((9.1, -1.9), (9.1, 2.1), (9.8, 2.3), (9.8, -2.1))] + [(q * 4.25, 12.8, 0.9)], EDGE)
    slab(s, (-3.6, 3.6), (-16, 0.12), (-1.4, 1.5), shade(STONE, 0.8))
    s.hull([(x, y, z) for x in (-3.8, 3.8) for y, z in ((7.9, -1.3), (7.9, 1.6), (9.6, -1.2), (9.6, 1.4))] + [(0, 10.9, z) for z in (-1, 1.2)], shade(EDGE, 0.95))
    slab(s, (-3.5, 3.5), (0.1, 8), (-0.5, 0.2), DEEP)
    for f in (0, 180):
        one, z = Shape(), 0.2 if f == 0 else 0.5
        for q in (-1, 1):
            plates(one, [(min(q * 0.06, q * 3.45), 0.2, z), (max(q * 0.06, q * 3.45), 0.2, z), (max(q * 0.06, q * 3.45), 7.85, z), (min(q * 0.06, q * 3.45), 7.85, z)], 2, 1, (WOOD, shade(WOOD, 1.2)), 0.25, 0.06)
        for y in (1.3, 3.9, 6.5):
            slab(one, (-3.45, 3.45), (y, y + 0.4), (z + 0.2, z + 0.42), IRON)
        slab(one, (-1.6, 1.6), (4.6, 5.1), (z + 0.35, z + 0.75), COPPER)
        turned(s, one, f)
    return s


def arch_post():
    """One side of an open gateway, against a house to its left (-X). The street runs through."""
    s = Shape()
    s.hull([(x, y, z) for x in (-0.2, 0.8) for y, z in ((-16, -2.6), (-16, 2.6), (1.4, -2), (1.4, 2), (10, -1.6), (10, 1.6))], shade(STONE, 0.92))
    s.hull([(x, y, z) for x, y in ((-0.2, -16), (0.88, -16), (-0.2, 1.3), (0.88, 1.3)) for z in (-2.9, 2.9)], shade(FOOT, 1.35))
    for y in (3.6, 6.8):
        s.hull([(x, y + a, z) for a in (0, 0.55) for x in (-0.2, 0.88) for z in (-2.15, 2.15)], IRON)
    return s


def arch_head():
    """The beam of the gateway: teeth over the way, and a walk with cover from house to house."""
    s = Shape()
    slab(s, (-5.1, 5.1), (9.9, 11.6), (-2, 2), shade(EDGE, 0.95))
    for f in (0, 180):
        one = Shape()
        plates(one, [(-5, 11.7, 2), (5, 11.7, 2), (5, 14, 1.8), (-5, 14, 1.8)], 4, 1, (SLATE, STEEL), 0.35)
        turned(s, one, f)
    slab(s, (-5, 5), (11.6, 13.9), (-1.75, 1.75), shade(STONE, 0.7))
    for x in (-3.9, -1.3, 1.3, 3.9):
        s.hull([(x + a * w, y, z * w) for y, w in ((13.8, 0.85), (15.6, 0.8), (16.1, 0.5)) for a in (-1, 1) for z in (-2.2, 2.2)], shade(STEEL, 1.05))
    for x in (-3, -1, 1, 3):  # the ends of a grille drawn up into the beam
        s.hull([(x + a, 10, z) for a in (-0.22, 0.22) for z in (-0.22, 0.22)] + [(x, 8.9, 0)], IRON)
    return s


def joint_shed(kind):
    """A lean-to against a battlement: fuel for the forges, or a yard's stores."""
    s = curtain(Shape(), (-5, 5), 8.2, -3.4, 0.9, live=False)
    slab(s, (-5, 5), (-12, 0.2), (-2.6, 5.4), shade(STONE, 0.86))
    s.hull([(x, y, z) for x in (-5.1, 5.1) for y, z in ((7.5, -2.6), (7.8, -2.6), (5.6, 5.9), (5.9, 5.9))], shade(WOOD, 0.8))
    plates(s, [(-5.1, 5.9, 5.9), (5.1, 5.9, 5.9), (5.1, 7.8, -2.6), (-5.1, 7.8, -2.6)], 5, 3, (NAVY, shade(NAVY, 1.25), shade(NAVY, 0.85)) if kind == "WOOD" else (shade(TEAL, 0.8), shade(TEAL, 0.95)), 0.3, 0.05, 0.04)
    slab(s, (-5.1, 5.1), (5, 5.5), (4.9, 5.4), TIMBER)
    for x in (-4.6, 4.6):
        slab(s, (x - 0.3, x + 0.3), (0.2, 5), (4.8, 5.4), TIMBER)
        s.hull([(x * k, y, z) for k, y in ((1, 3.2), (1, 3.8), (0.7, 5), (0.82, 5)) for z in (4.95, 5.25)], TIMBER)
        slab(s, (x - 0.5, x + 0.5), (0.15, 0.7), (4.6, 5.6), IRON)
    if kind == "WOOD":
        for j in range(5):  # split logs, stacked with their ends to the street
            for k in range(8 - j % 2):
                x = -4 + (k + 0.5 * (j % 2)) * 0.92
                s.cylinder((x, 0.6 + j * 0.78, -2.3), 0.44, 3 + 0.4 * ((k * 3 + j) % 3), tone((0x6E5238, 0x7D6146, 0x5E4632)[(k + j) % 3], 0.08), 6, pitch=90)
        fit.stump(s, (3.9, 0.2, 2.4), 0.75, 1.1)
        fit.axe(s, (3.7, 1.25, 2.4), 60, 0, 155, 2.4)
    else:
        for x, y, z, w, yaw in ((-3.4, 0.2, -1.2, 2.3, 5), (-3.3, 2.5, -1.2, 1.9, -9), (-0.9, 0.2, -1.3, 2.1, -4)):
            crate(s, x, y, z, w, tone(shade(WOOD, 1.35), 0.1), yaw)
        cask(s, (1.6, 0.2, -1), 1.05, 2.7, shade(WOOD, 1.3))
        cask(s, (3.7, 0.2, -0.8), 1.05, 2.7, shade(WOOD, 1.2))
        coil_ = spiral((3.4, 0.3, 2.6), 0.95, 0.7, 4, 28)
        tube(s, coil_, 0.13, COPPER, 4)
    return s


def joint_stair():
    """Steps to a fighting platform behind a breastwork: height to hold, with one way up."""
    s = curtain(Shape(), (-5, 5), 8.8, -4.6, 0.9, live=False)
    slab(s, (-5, 5), (-14, 6.3), (-3.9, 0.2), shade(STONE, 0.8))
    slab(s, (-5, 5), (6.3, 6.6), (-3.7, 0.45), EDGE)
    plates(s, [(-5, 0.4, 0.2), (0.6, 0.4, 0.2), (0.6, 6, 0.2), (-5, 6, 0.2)], 2, 2, (SLATE, STEEL), 0.3)
    for k in range(6):  # the flight, 1.1 a step
        slab(s, (0.9, 4.7), (-14 if k == 0 else 5.5 - 1.1 * (k + 1), 5.5 - 1.1 * k), (0.3 + k * 1.35, 0.3 + (k + 1) * 1.35), tone(shade(STONE, 1.12), 0.05))
    s.hull([(x, y, z) for x in (0.2, 0.9) for y, z in ((-14, 0.2), (7.4, 0.2), (7.4, 0.9), (1.6, 8.3), (-14, 8.8))], shade(EDGE, 0.88))
    s.hull([(x, y, z) for x in (4.7, 5.1) for y, z in ((-14, 0.2), (5.8, 0.2), (0.3, 8.4), (-14, 8.6))], shade(EDGE, 0.8))
    for x in (-4.6, -2.4, -0.2):  # rail of the platform
        slab(s, (x - 0.16, x + 0.16), (6.6, 9.4), (-0.1, 0.22), IRON)
    slab(s, (-4.9, 0.4), (9.2, 9.5), (-0.15, 0.27), COPPER)
    cask(s, (-3.6, 0.2, 1.7), 1.0, 2.6, shade(WOOD, 1.3))
    crate(s, -1.4, 0.2, 1.8, 2, shade(WOOD, 1.3), 8)
    return s


def joint_yard():
    """A drill yard: posts that have been fought with for years, and arms along the wall."""
    s = curtain(Shape(), (-10, 10), 9, -5, 1.1, 18)
    slab(s, (-10, 10), (-10, 0.2), (-4, 5.6), shade(STONE, 0.8))
    for i in range(5):
        for j in range(2):
            slab(s, (-9.9 + i * 4, -6.02 + i * 4), (0.1, 0.36), (-3.9 + j * 4.75, 0.78 + j * 4.75), tone(shade(STONE, 1.05), 0.05))
    for x in (-5, 4.6):  # the posts: oak, iron and old cuts
        s.cylinder((x, 0.3, 1), 0.52, 5.6, tone(TIMBER, 0.06), 10)
        for y in (1.2, 5.1):
            s.cylinder((x, y, 1), 0.6, 0.4, IRON, 10)
        s.beam((x - 1.7, 4.2, 1), (x + 1.7, 4.4, 1), 0.36, TIMBER, 6)
        s.hull([(x + a, y, 1 + z) for a in (-0.75, 0.75) for y, z in ((2.2, 0.45), (3.6, 0.5), (2.2, 0.75), (3.6, 0.75))], STEEL)
        for k in range(4):
            s.beam((x - 0.5, 2 + k * 0.7, 1.42), (x + 0.4, 2.2 + k * 0.6, 1.5), 0.1, STRAW, 3)
        for a in (0, 90):
            s.box((x, 0.55, 1), (3, 0.45, 0.5), TIMBER, yaw=a)
    for y in (1.6, 4.6):  # spears along the wall
        slab(s, (-8, -0.6), (y, y + 0.25), (-3.6, -3.3), TIMBER)
    for k in range(6):
        x = -7.4 + k * 1.25
        s.beam((x, 0.3, -2.9), (x + 0.1, 7.4, -3.35), 0.17, shade(TIMBER, 1.1), 5)
        s.hull([(x + 0.1 + a, y, -3.36 + b) for a, y, b in ((-0.2, 7.6, 0), (0.2, 7.6, 0), (0, 7.3, 0.09), (0, 7.3, -0.09), (0, 8.5, 0))], 0xC4CBD6)
    for k, x in enumerate((2, 4.6, 7.2)):
        fit.shield(s, (x, 3.6, -3.55), 0, 0, 0, (TEAL, NAVY, VIOLET)[k], COPPER, 1.15)
    slab(s, (1.2, 8.2), (1.3, 1.6), (-3.4, -2), TIMBER)
    for x in (1.8, 7.6):
        slab(s, (x - 0.2, x + 0.2), (0.3, 1.3), (-3.2, -2.2), IRON)
    return s


def joint_frame():
    """A conductor frame, dead: where the bars of two houses meet and go into the ground, with the spares it is mended with."""
    s = curtain(Shape(), (-10, 10), 9, -5, 1.1, 18)
    slab(s, (-10, 10), (-10, 0.2), (-4, 5.6), shade(STONE, 0.8))
    for x in (-6.4, 6.4):  # two masts, each on a block, with a strut to the wall
        s.hull([(x + a * w, y, 0.6 + b * w) for y, w in ((0.1, 1.5), (1.6, 1.3), (2, 0.9)) for a in (-1, 1) for b in (-1, 1)], shade(STONE, 1.05))
        s.hull([(x + a * w, y, 0.6 + b * w) for y, w in ((1.9, 0.6), (15, 0.34)) for a in (-1, 1) for b in (-1, 1)], IRON)
        s.beam((x, 9.4, 0.6), (x, 7.4, -4.2), 0.5, IRON, 5)
        s.hull([(x + a, 15, 0.6 + b) for a in (-0.3, 0.3) for b in (-0.3, 0.3)] + [(x, 19.5, 0.6)], COPPER)
        for y in (10.2, 12.4):
            lathe(s, (x, y, 1.1), [(0.5, 0), (0.85, 0.15), (0.6, 0.6), (0.85, 0.75), (0.4, 1.2)], PALE, 9)
    for y in (10.8, 13):  # the bars
        s.beam((-10, y, 1.6), (10, y, 1.6), 0.42, COPPER, 6)
    for x in (-1.2, 0, 1.2):  # and what takes them down into the sump
        s.beam((x, 13, 1.6), (x, 1.4, 1.6), 0.3, COPPER, 6)
    slab(s, (-2.4, 2.4), (6, 6.5), (1.35, 1.85), IRON)
    s.poly(cut_ring((2.7, 2.2), 0.1, 0.7, (0, 1.6)) + cut_ring((2.4, 1.9), 1.5, 0.7, (0, 1.6)) + cut_ring((1.8, 1.3), 1.5, 0.6, (0, 1.6)) + cut_ring((1.8, 1.3), 0.9, 0.6, (0, 1.6)),
           [(r * 8 + k, r * 8 + (k + 1) % 8, r * 8 + 8 + (k + 1) % 8, r * 8 + 8 + k) for r in range(3) for k in range(8)] + [tuple(range(24, 32))], [STONE] * 8 + [EDGE] * 8 + [FOOT] * 8 + [0x1B222E])
    one = Shape()  # a drum of cable
    for y in (0, 2.2):
        lathe(one, (0, y, 0), [(1.5, 0), (1.5, 0.3)], TIMBER, 14)
    lathe(one, (0, 0.3, 0), [(1.1, 0), (1.2, 0.5), (1.1, 1), (1.2, 1.5), (1.1, 1.9)], COPPER, 14)
    fit.put(s, one, (7.6, 1.75, 3.6), 90, 90)
    for k in range(3):  # spare pots
        lathe(s, (-8.2 + k * 1.7, 0.2, 3.9 - 0.4 * (k % 2)), [(0.4, 0), (0.75, 0.2), (0.5, 0.8), (0.75, 1), (0.5, 1.6), (0.2, 1.9)], shade(PALE, 0.94), 10)
    return s


def bridge_pier():
    """One side of the way under a covered bridge, against a house to its left (-X)."""
    s = Shape()
    s.hull([(x, y, z) for x, y, z in ((-0.2, -21, -4.4), (4.6, -21, -4.4), (-0.2, -21, 4.4), (4.6, -21, 4.4), (-0.2, 1.6, -4), (3.9, 1.6, -4), (-0.2, 1.6, 4), (3.9, 1.6, 4))], shade(STONE, 0.84))
    slab(s, (-0.2, 3.3), (1.6, 12.6), (-3.4, 3.4), shade(STONE, 0.66))
    for f in (0, 180):
        one, a, b = Shape(), *((0, 3.2) if f == 0 else (-3.2, 0))
        plates(one, [(a, 1.7, 3.4), (b, 1.7, 3.4), (b, 12.4, 3.4), (a, 12.4, 3.4)], 1, 4, (SLATE, STEEL), 0.35)
        turned(s, one, f)
    one = Shape()
    plates(one, [(-3.3, 1.7, 3.3), (3.3, 1.7, 3.3), (3.3, 12.4, 3.3), (-3.3, 12.4, 3.3)], 2, 4, (STEEL, SLATE), 0.35, skew=0.05)
    turned(s, one, 90)
    for z in (-2.2, 2.2):  # brackets under the span
        s.hull([(x, y, z + q) for q in (-0.5, 0.5) for x, y in ((3.2, 8.4), (3.2, 12.6), (6.2, 12.6), (6.2, 11.8), (3.9, 9))], EDGE)
    return s


def bridge_span():
    """A closed passage from house to house, over the way: slots to both sides and a copper back."""
    s = Shape()
    slab(s, (-10.2, 10.2), (12.7, 13.8), (-3.9, 3.9), shade(EDGE, 0.86))
    mass(s, 13.8, 20.4, (10.2, 3.4), (10.2, 3.4), (STEEL, shade(STEEL, 0.9), SLATE), (6, 2), (0, 0), (6, 2), c=0.2, caps=False)
    for f in (0, 180):
        one = Shape()
        for x in (-6.4, -2.1, 2.1, 6.4):
            port(one, x, 15.4, 1, 3, 3.6, lean=1)
        for x in (-8.6, -4.3, 0, 4.3, 8.6):
            s_ = [(x + a, y, z) for a in (-0.45, 0.45) for y, z in ((12, 3.4), (13.8, 4.4), (20, 4.1), (20, 3.4), (12.6, 4.2))]
            one.hull(s_, EDGE)
        plates(one, [(-10.2, 20.8, 4.5), (10.2, 20.8, 4.5), (10.2, 24, 0.3), (-10.2, 24, 0.3)], 7, 2, (NAVY, shade(NAVY, 1.22), shade(NAVY, 0.86)), 0.4, skew=0.03)
        slab(one, (-10.2, 10.2), (20.3, 20.9), (3.4, 4.7), COPPER)
        turned(s, one, f)
    s.hull([(x, y, z) for x in (-10.2, 10.2) for y, z in ((20.4, 4.4), (20.4, -4.4), (23.9, 0.4), (23.9, -0.4))], shade(NAVY, 0.7))
    slab(s, (-10.2, 10.2), (23.8, 24.6), (-0.5, 0.5), COPPER)
    for x in (-5, 0, 5):
        s.hull([(x + a, y, b) for y, r in ((24.5, 0.45),) for a in (-r, r) for b in (-r, r)] + [(x, 28 + (x == 0) * 2, 0)], shade(COPPER, 0.9))
    return s


def joints(kit, lots):
    """Closes the gaps along every row. Each piece reaches from one house's side wall to the next, stands on the highest ground between them and goes
    down past the lowest. What it is depends on the gap, on how steep the ground is there, and on what stands on either side."""
    def side(r, way, z):
        wide = 12.95 * r["k"] if r["kind"] != "faith" else 15.6 * r["k"]
        p = turn((way * wide, 0, z), r["yaw"])
        return np.array((r["at"][0] + p[0], r["at"][1] + p[2]))
    n, made = 0, []
    order = {"home": ("WALL", "SHED_WOOD", "GATE", "STAIR", "SHED_GOODS"), "shop": ("GATE", "SHED_GOODS", "WALL"), "wide": ("FRAME", "BRIDGE", "YARD", "BRIDGE")}
    for i, a in enumerate(lots):
        for b in lots[i + 1:]:
            bend = (b["yaw"] - a["yaw"] + 180) % 360 - 180
            d = np.array(b["at"]) - a["at"]
            across, _, along_ = turn((d[0], 0, d[1]), -(a["yaw"] + bend / 2))
            if np.hypot(*d) > 56 or abs(bend) > 32 or abs(along_) > 18 or abs(across) < 20:
                continue
            left, right = (a, b) if across > 0 else (b, a)
            z = -1.5
            p, q = side(left, 1, z), side(right, -1, z)
            gap, middle = np.hypot(*(q - p)), (p + q) / 2
            if gap > 26:
                continue
            yaw = math.degrees(math.atan2(-(q - p)[1], (q - p)[0]))

            def spot(x, z):
                v = turn((x, 0, z), yaw)
                return ground(middle[0] + v[0], middle[1] + v[2])
            w = gap / 2 - 0.5
            line = [spot(x, z) for x in np.linspace(-w, w, 5) for z in (-2, 0, 2)]
            yard = [spot(x, z) for x in np.linspace(-w, w, 5) for z in (-5, 0, 5)]
            flat, wide = max(yard) - min(yard) < 3.2, gap > 15
            step = abs(a["floor"] - b["floor"])
            closed = "home" in (a["kind"], b["kind"])
            if wide:
                kind = "LONG" if not flat else order["wide"][n % 4] if step < 3 and not closed else "YARD"
            else:
                row = order["shop" if a["kind"] in ("shop", "inn") else "home"]
                kind = row[n % len(row)]
                if not flat and kind not in ("WALL", "GATE"):
                    kind = "WALL" if n % 2 else "GATE"
                if max(line) - min(line) > 4:
                    kind = "WALL"
            n += 1

            def laid(z):
                return max(paving(middle[0] + v[0], middle[1] + v[2]) for v in (turn((x, 0, z), yaw) for x in (-4, 0, 4)))
            if min(laid(z) for z in range(-15, 16, 3)) > 0.5:  # a street runs through here: it stays open
                kind = "BRIDGE" if wide else "ARCH"
            size = gap / (WIDE if wide else NARROW)
            level = max(yard if kind in ("YARD", "FRAME", "STAIR", "SHED_WOOD", "SHED_GOODS") else line) + 0.1
            if kind == "BRIDGE":  # its floor meets the two upper storeys
                level = (a["floor"] + b["floor"]) / 2 + WALL + 1.2 - 12.7 * size
                for f in (0, 180):
                    e = turn((-gap / 2, 0, 0), yaw + f)
                    kit.place("HJ_PIER", middle[0] + e[0], middle[1] + e[2], yaw + f, y=level, scale=round(size, 4))
                kit.place("HJ_SPAN", *middle, yaw, y=level, scale=round(size, 4))
            elif kind == "ARCH":
                for f in (0, 180):
                    e = turn((-gap / 2, 0, 0), yaw + f)
                    kit.place("HJ_ARCH_POST", middle[0] + e[0], middle[1] + e[2], yaw + f, y=level, scale=round(size, 4))
                kit.place("HJ_ARCH_HEAD", *middle, yaw, y=level, scale=round(size, 4))
            else:
                kit.place(f"HJ_{kind}", *middle, yaw, y=level, scale=round(size, 4))
            made.append((kind, round(float(size), 2), round(max(yard) - min(yard), 1), a["name"], b["name"], tuple(middle.round())))
    print("JOINTS", len(made), {k: sum(m[0] == k for m in made) for k in sorted({m[0] for m in made})}, "sizes", min(m[1] for m in made), max(m[1] for m in made), flush=True)
    for m in made:
        print("JOIN", *m, flush=True)


HOMES = ("BLADE", "PROW", "FINS", "SPLIT", "TOWER")
GOODS = dict(SWORD=good_sword, SHIELD=good_shield, FLASK=good_flask, LOAF=good_loaf, SCROLL=good_scroll, TRINKET=good_trinket, PACK=good_pack, CLOAK=good_cloak)
CRAFTS = dict(SMITH=smith, CARPENTER=carpenter, MASON=mason, TANNER=tanner, POTTER=potter, WEAVER=weaver)
ARCS = dict(SMITH=((-7, 3.6, -13.4, 0.3),))  # only the forge plays with lightning
SHOPS = {  # goods, what stands along the back as (mesh, x, goods), goods on the counter, and the sign: scale, height of its foot from the plate's middle
    "Weapons": ([("RACK", -6, "SWORD"), ("RACK", 6, "SWORD")], None, "SWORD", 1.4, -3.4),
    "Armour": ([("RACK", -6, "SHIELD"), ("RACK", 6, "SHIELD")], None, "SHIELD", 1.55, -2.8),
    "Potions": ([("SHELF", -7.8, "FLASK"), ("SHELF", 0, "FLASK"), ("SHELF", 7.8, "FLASK")], "FLASK", "FLASK", 2.3, -2.8),
    "Food": ([("SHELF", -7.8, "LOAF"), ("SHELF", 0, "LOAF"), ("SHELF", 7.8, "LOAF")], "LOAF", "LOAF", 2.6, -1.2),
    "Maps": ([("SHELF", -7.8, "SCROLL"), ("SHELF", 0, "SCROLL"), ("SHELF", 7.8, "SCROLL")], "SCROLL", "SCROLL", 2.4, -1.4),
    "Trinkets": ([("SHELF", -7.8, "TRINKET"), ("SHELF", 0, "TRINKET"), ("SHELF", 7.8, "TRINKET")], "TRINKET", "TRINKET", 2.5, -2.8),
    "General goods": ([("SHELF", -7.8, "PACK"), ("SHELF", 0, "FLASK"), ("SHELF", 7.8, "PACK")], "PACK", "PACK", 2.3, -2.4),
    "Clothes": ([("RACK", -6, "CLOAK"), ("RACK", 6, "CLOAK")], None, "CLOAK", 0.95, -2.9),
}


def meshes(kit):
    """Every mesh of the set, and what each always carries with it."""
    kit.mesh("HH_STEPS", flight(11))
    kit.mesh("HH_STEPS_WIDE", flight(23))
    kit.mesh("HH_STEPS_SHORT", flight(23, 7))
    kit.mesh("HH_FOOT_LOW", foot_low())
    kit.mesh("HH_FOOT_HIGH", foot_high())
    kit.mesh("HH_PORCH", porch())
    kit.mesh("HH_TOP_GLOW", top_glow(), solid=False)
    kit.mesh("HH_ARC_GLOW", arc(), solid=False, anim="Flicker", effect="Lightning")
    kit.mesh("HH_LAMP_GLOW", lamp(), solid=False, anim="Hover", effect="Lamp")
    tops = dict(BLADE=top_blade, PROW=top_prow, FINS=top_fins, SPLIT=top_split, TOWER=top_tower, WATCH=top_watch, BARRACKS=top_barracks, ARMOURY=top_armoury,
                TRADE=top_trade, STORE=top_store, INN=top_inn, TAVERN=top_tavern)
    for name, make in tops.items():
        kit.mesh(f"HH_TOP_{name}", make(), smooth=33 if name in ("TOWER", "TRADE", "TAVERN") else None)
        kit.fit(f"HH_TOP_{name}", "HH_TOP_GLOW")
    kit.fit("HH_TOP_TOWER", "HH_TOP_GLOW", (0, EAVE + 3.6 + GAP * 0.7, 0), scale=0.7)
    kit.fit("HH_TOP_INN", "HH_TOP_GLOW", (0, EAVE + 0.8 + GAP * 0.92, 0), scale=0.92)
    kit.fit("HH_TOP_WATCH", "HH_LAMP_GLOW", (0, 17.8, 0), scale=2.4)
    kit.mesh("HH_SENTRY", sentry(), smooth=33)

    kit.mesh("HH_ROOM_BASE", room_base())
    kit.mesh("HH_ROOM_BACK", room_back())
    kit.mesh("HH_ROOM_SIDE", room_side(STEEL))
    kit.mesh("HH_ROOM_JAMB", room_jamb())
    kit.mesh("HH_ROOM_LINTEL", room_lintel())
    kit.mesh("HH_ROOM_OPEN", room_open())
    kit.mesh("HH_DOOR", door_leaf())
    kit.fit("HH_ROOM_BASE", "HH_ROOM_BACK")

    kit.mesh("HH_COUNTER", counter())
    kit.mesh("HH_SHELF", shelf())
    kit.mesh("HH_RACK", rack())
    for name, make in GOODS.items():
        kit.mesh(f"HH_GOOD_{name}", make(), solid=False)
    for name, make in CRAFTS.items():
        kit.mesh(f"HH_{name}", make(), smooth=33)
        if name in ARCS:
            for *at, size in ARCS[name]:
                kit.fit(f"HH_{name}", "HH_ARC_GLOW", at, scale=size)
    kit.mesh("HH_STORES", stores(), smooth=33)
    kit.mesh("HH_STALLS", stalls())
    kit.mesh("HH_SILO", silo(), smooth=33)
    kit.mesh("HH_HEARTH", hearth())
    kit.mesh("HH_FIRE_GLOW", fire(), solid=False, anim="Flicker", effect="Fire")
    kit.fit("HH_HEARTH", "HH_FIRE_GLOW")
    kit.mesh("HH_BUNKS", bunks())
    kit.mesh("HH_BAR", bar(), smooth=33)
    kit.mesh("HH_SHRINE_BASE", shrine_base(), smooth=33)
    kit.mesh("HH_SHRINE_WALL", shrine_wall())
    kit.mesh("HH_SHRINE_ROOF", shrine_roof())
    kit.fit("HH_SHRINE_BASE", "HH_ARC_GLOW", (0, 5.6, -17), scale=2.6)

    for name, make in dict(WALL=joint_wall, LONG=joint_long, GATE=joint_gate, SHED_WOOD=lambda: joint_shed("WOOD"), SHED_GOODS=lambda: joint_shed("GOODS"), STAIR=joint_stair,
                           YARD=joint_yard, FRAME=joint_frame, PIER=bridge_pier, ARCH_POST=arch_post, ARCH_HEAD=arch_head, SPAN=bridge_span).items():
        kit.mesh(f"HJ_{name}", make(), smooth=33)

    # Where goods stand. What stands there depends on the shop, so stock() sets it out.
    for row, y in enumerate((2.86, 5.86)):
        for x in range(3):
            kit.show("HH_SHELF", f"SHELF_{row + 1}_{x + 1}", (x * 2.4 - 2.4, y, 1.3), (2.3, 2.5, 2))
    for x in range(3):
        kit.show("HH_RACK", f"HOOK_{x + 1}", (x * 4 - 4, 3.7, 1.0), (3.6, 5.6, 1.2), kind="wall")
    for x in range(3):
        kit.show("HH_COUNTER", f"COUNTER_{x + 1}", (x * 4.2 - 4.2, 2.95, 0.2), (3.2, 3, 2.4))
    kit.free(*kit.meshes)  # every floor is set over the highest ground of its lot, with a foot that goes below the lowest


def on_lot(kit, r):
    """Put a mesh on a lot: x along the front, z from the middle of the lot towards the street, up from its floor."""
    def put(mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        p = turn((x, 0, z), r["yaw"])
        return kit.place(mesh, r["at"][0] + p[0], r["at"][1] + p[2], r["yaw"] + yaw, y=r["floor"] + up, scale=round(scale, 4))
    return put


def lie(r, xs, zs):
    """Heights of the land at points of a lot."""
    return [ground(r["at"][0] + p[0], r["at"][1] + p[2]) for p in (turn((x, 0, z), r["yaw"]) for x in xs for z in zs)]


def ground_dressing(r):
    """Soil and broken stone banked at a house's walls where no paving reaches them, in the world's own axes. Each piece lies on the land where it
    is, so this is drawn for each lot and not placed."""
    s, k, shut = Shape(), r["k"], r["kind"] == "home" and "front" not in r

    def spot(x, z, up=0.0):
        p = turn((x, 0, z), r["yaw"])
        x, z = r["at"][0] + p[0], r["at"][1] + p[2]
        return np.array((x, ground(x, z) + up, z))

    def bank(a, b):
        """Soil heaped along a stretch of wall; it wanders."""
        a, b = np.array(a, float), np.array(b, float)
        if max(paving(p[0], p[2]) for p in (spot(*(a + (b - a) * t)) for t in (0, 0.5, 1))) > -2.5:
            return
        n = max(2, round(np.linalg.norm(b - a) / 5.5))
        out = np.array((b[1] - a[1], a[0] - b[0])) / np.linalg.norm(b - a) * -1
        rows_, color = [], [tone(c, 0.06) for c in (*EARTH, shade(STONE, 0.8), shade(EARTH[1], 0.85))]
        for i in range(n + 1):
            p, end = a + (b - a) * i / n, 0.35 if i in (0, n) else 1
            w = end * rng.uniform(1.2, 2.4)
            rows_ += [spot(*(p - out * 1.6), end * rng.uniform(0.9, 1.6)), spot(*(p + out * w * 0.45), end * rng.uniform(0.45, 0.8)), spot(*(p + out * w), -0.25)]
        faces = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(n) for j in (0, 1)]
        up = np.cross(rows_[1] - rows_[0], rows_[4] - rows_[0])[1]
        s.poly(rows_, [f if up > 0 else f[::-1] for f in faces], [color[(i + 2 * j) % 4] for i in range(n) for j in (0, 1)])
    w = 13.9 * k if r["kind"] != "faith" else 16.8 * k
    front = {"home": 10.2 * k}.get(r["kind"], 0) if shut else r["front"] + 0.9
    back = (-10.4 if shut else r["front"] - (19 if r["kind"] != "faith" else 28) * k)
    bank((w, front - 0.8), (w, back + 1))
    bank((-w, back + 1), (-w, front - 0.8))
    bank((w - 0.6, back + 0.4), (-w + 0.6, back + 0.4))
    wide = 24.0 if r["kind"] in ("shop", "craft", "store", "faith") or r["name"] == "Tavern" else 11.0
    if wide < 20:
        gap = 9.4 if shut else 7.2
        bank((-w + 0.6, front), (-gap, front))
        bank((gap, front), (w - 0.6, front))
    return s


def near(r, done, name):
    """What the closest finished neighbours have, closest first."""
    close = sorted((math.dist(r["at"], q["at"]), n) for n, q in enumerate(done) if name in q)
    return [done[n][name] for d, n in close[:4] if d < 75]


def pick(r, done, name, choices):
    """The choice that is least like the houses around."""
    seen = near(r, done, name)
    cost = {c: sum(4 - i for i, x in enumerate(seen) if x == c) * 100 + sum(q.get(name) == c for q in done) for c in choices}
    r[name] = min(choices, key=lambda c: cost[c])
    return r[name]


def closed_home(kit, r, done):
    put, k = on_lot(kit, r), min(r["wide"] / 28, r["deep"] / 24)
    top = pick(r, done, "top", HOMES)
    foot = "LOW" if top == "TOWER" else pick(r, done, "foot", ("HIGH", "LOW"))
    r["foot"] = foot
    z = -0.7 * k
    put(f"HH_FOOT_{foot}", z=z, scale=k)
    street = lie(r, (-3.5, 0, 3.5), (12.4 * k, 14 * k))  # on a street that slopes the door gives way to its higher side, but not all the way
    put("HH_PORCH", up=max(max(street) - 1.0, np.mean(street) + 0.2) - r["floor"], z=z, scale=k)
    r["k"] = k
    size = k * rng.uniform(0.95, 0.995)
    put(f"HH_TOP_{top}", up=((FOOT_A if foot == "LOW" else FOOT_B) + GAP) * k, z=z, scale=size)


def wide_steps(r, z):
    """The shorter flight wherever its fifth step is already in the ground, so that no flight runs on under a neighbour or the town wall."""
    for x in (-11, 0, 11):
        p = turn((x, 0, z + 7.3), r["yaw"])
        if ground(r["at"][0] + p[0], r["at"][1] + p[2]) < r["floor"] - 5 * 1.15:
            return "HH_STEPS_WIDE"
    return "HH_STEPS_SHORT"


def room(kit, r, done, k, top, wide_open=False, lights=1):
    """The shell of everything that can be entered. Returns a put() in the room's own axes and scale."""
    lot, z0 = on_lot(kit, r), -r["deep"] / 2 + DEPTH * k + 0.9 * k
    r.update(front=z0, k=k, top=top)

    def put(mesh, x=0.0, up=0.0, z=0.0, yaw=0.0, scale=1.0):
        return lot(mesh, x * k, up * k, z0 + z * k, yaw, scale * k)
    put("HH_ROOM_BASE")
    put("HH_ROOM_SIDE", 12.3, 0, -8.6)
    put("HH_ROOM_SIDE", -12.3, 0, -8.6, 180)
    if wide_open:
        put("HH_ROOM_OPEN")
        lot(wide_steps(r, z0 + 0.35 * k), 0, 0, z0 + 0.35 * k)
    else:
        put("HH_ROOM_LINTEL")
        lot("HH_STEPS", 0, 0, z0 + 0.35 * k)
        for x in (-1, 1):
            put("HH_ROOM_JAMB", 8.6 * x, 0, -0.65)
        put("HH_DOOR", -4.55, 0, -0.9, 96)
        put("HH_DOOR", 4.55, 0, -0.9, 84)
    for n in range(lights):
        put("HH_LAMP_GLOW", (n - (lights - 1) / 2) * 13, 12.4, -8.6)
    put(f"HH_TOP_{top}", 0, WALL + GAP, -DEPTH / 2, scale=0.99)
    return put


def open_home(kit, r, done):
    put = room(kit, r, done, min(r["wide"] / 28, (r["deep"] - 4) / DEPTH), pick(r, done, "top", HOMES[:4]))
    put("HH_HEARTH", -11.4, 0, -8.6, 90, 0.86)
    put("HH_BUNKS", 6.6, 0, -16.8)
    put("HH_SHELF", 11.4, 0, -6.6, -90, 0.8)


def guard(kit, r, done):
    top = {"Guard house": "WATCH", "Barracks": "BARRACKS", "Armoury": "ARMOURY"}[r["name"]]
    put = room(kit, r, done, min(r["wide"] / 28, (r["deep"] - 4) / DEPTH), top)
    if top == "WATCH":
        put("HH_HEARTH", -11.4, 0, -8.6, 90, 0.86)
        put("HH_BUNKS", 6.6, 0, -16.8)
        racks = [(11.3, -7, -90, "SWORD")]
        p = turn((10.8, 0, r["front"] + 4.4), r["yaw"])
        kit.place("HH_SENTRY", r["at"][0] + p[0], r["at"][1] + p[2], r["yaw"] - 12, y=ground(r["at"][0] + p[0], r["at"][1] + p[2]) + 0.4)
    elif top == "BARRACKS":
        for x, z, yaw in ((-6.4, -16.8, 0), (6.4, -16.8, 0), (-11.4, -7, 90)):
            put("HH_BUNKS", x, 0, z, yaw)
        racks = [(11.3, -7.4, -90, "SWORD")]
    else:
        racks = [(-6, -16.8, 0, "SWORD"), (6, -16.8, 0, "SHIELD"), (-11.3, -7.4, 90, "SHIELD"), (11.3, -7.4, -90, "SWORD")]
    for x, z, yaw, goods in racks:
        put("HH_RACK", x, 0, z, yaw)
        stock(kit, f"HH_GOOD_{goods}")


def shop(kit, r, done):
    fittings, on_top, sign, size, up = SHOPS[r["name"]]
    top = pick(r, done, "top", ("TRADE", "BLADE", "PROW", "FINS", "SPLIT"))
    put = room(kit, r, done, min(r["wide"] / 28, (r["deep"] - 4) / DEPTH), top, True)
    put("HH_COUNTER", 0, 0, -2.6)
    if on_top:
        stock(kit, f"HH_GOOD_{on_top}")
    for mesh, x, goods in fittings:
        put(f"HH_{mesh}", x, 0, -16.8)
        stock(kit, f"HH_GOOD_{goods}")
    put(f"HH_GOOD_{sign}", 0, SIGN[1] + up, SIGN[2] + 0.35, 0, size)


def craft(kit, r, done):
    put = room(kit, r, done, min(r["wide"] / 28, (r["deep"] - 4) / DEPTH, 1.25), pick(r, done, "top", ("TRADE", "BLADE", "PROW")), True)
    put(f"HH_{r['name'].upper()}")
    if r["name"] == "Potter":
        put("HH_FIRE_GLOW", -6.6, 0.6, -9.5, 0, 0.6)


def store(kit, r, done):
    put = room(kit, r, done, min(r["wide"] / 28, (r["deep"] - 4) / DEPTH), "STORE", True)
    put({"Stables": "HH_STALLS", "Granary": "HH_SILO"}.get(r["name"], "HH_STORES"))


def inn(kit, r, done):
    """The inn sleeps its guests under bunks and lamps behind a door; the tavern stands open to the street, all bar and tables."""
    k, tavern = min(r["wide"] / 28, (r["deep"] - 4) / DEPTH), r["name"] == "Tavern"
    put = room(kit, r, done, k, "TAVERN" if tavern else "INN", tavern, 2)
    if tavern:
        put("HH_BAR", 0, 0, -17, scale=0.8)
        put("HH_HEARTH", -11.4, 0, -6.4, 90, 0.66)
        put("HH_HEARTH", 11.4, 0, -6.4, -90, 0.66)
    else:
        put("HH_BAR", 6, 0, -17, scale=0.72)
        put("HH_HEARTH", -11.4, 0, -6, 90, 0.7)
        put("HH_BUNKS", -7.6, 0, -16.8, 0, 0.72)
        put("HH_BUNKS", 11.4, 0, -5, -90, 0.72)


def shrine(kit, r, done):
    lot, k = on_lot(kit, r), min(r["wide"] / 34, r["deep"] / 42)

    def put(mesh, x=0.0, up=0.0, z=0.0, yaw=0.0):
        return lot(mesh, x * k, up * k, (z + SHRINE_Z) * k, yaw, k)
    r.update(front=SHRINE_Z * k, k=k)
    put("HH_SHRINE_BASE")
    put("HH_SHRINE_WALL", 14.3, 0, -13.4)
    put("HH_SHRINE_WALL", -14.3, 0, -13.4, 180)
    put("HH_SHRINE_WALL", 0, 0, -25.4, 90)
    put("HH_SHRINE_ROOF", 0, 0, -13.4)
    lot(wide_steps(r, SHRINE_Z * k + 0.1), 0, 0, SHRINE_Z * k + 0.1)
    for x in (-1, 1):
        put("HH_LAMP_GLOW", 9 * x, 13, -5)


def look(kit, name, r, eye, to):
    """A review picture between two points of a lot, each (x along the front, height over the floor, z from its middle)."""
    pts = []
    for x, up, z in (eye, to):
        p = turn((x, 0, z), r["yaw"])
        pts.append((r["at"][0] + p[0], r["floor"] + up, r["at"][1] + p[2]))
    kit.view(name, *pts)


def views(kit, lots, entered):
    seen = {}
    for r in lots:
        seen.setdefault(r["name"], r)
    for r in lots:
        if "top" in r and r["kind"] == "home" and r not in entered:
            seen.setdefault("home_" + r["top"].lower(), r)
    for name, r in seen.items():
        if name == "Home":
            continue
        far = 1.35 if r["kind"] in ("inn", "faith") else 1
        low = r["door"] - r["floor"]
        look(kit, name.lower().replace(" ", "_"), r, (-9 * far, low + 6, 36 * far), (0, 16 * far, 0))
    look(kit, "shrine", seen["Shrine"], (-13, 5, seen["Shrine"]["front"] + 17), (0, 17, -6))
    look(kit, "in_home", entered[0], (3, 6, entered[0]["front"] - 1), (-4, 5, -8))
    for name in ("Guard house", "Barracks", "Armoury", "Inn", "Tavern", "Shrine"):
        r = seen[name]
        look(kit, "in_" + name.lower().replace(" ", "_"), r, (2, 7, r["front"] + (3 if name in ("Tavern", "Shrine") else -1.5)), (-1, 6, -8))
    r = seen["Potions"]
    look(kit, "over_counter", r, (2, 5, r["front"] + 9), (0, 6, -8))
    look(kit, "behind", seen["Barracks"], (-30, 26, -46), (0, 12, 0))
    x, z = np.mean([r["at"] for r in lots], 0)
    y = float(np.mean([r["floor"] for r in lots]))
    for name, k, eye, to in (("street_guards", "Armoury", (-34, 9, 40), (10, 14, 0)), ("street_homes", "home_split", (20, 4, 34), (-26, 14, 0)), ("street_shops", "Potions", (-44, 7, 36), (10, 13, 0))):
        look(kit, name, seen[k], eye, to)
    kit.view("air_west", (x - 270, y + 75, z + 40), (x - 60, y, z))
    kit.view("air_east", (x + 230, y + 110, z + 230), (x + 20, y, z))
    kit.view("top", (x, y + 520, z + 20), (x, y, z))


def main():
    kit = Set("city_highwatch_houses")
    meshes(kit)
    lots = json.loads((ROOT / "assets/source/world/continent/highwatch.json").read_text(encoding="utf-8"))["lots"]
    for r in lots:
        r["floor"] = max(r["high"], r["door"], *lie(r, np.linspace(-0.5, 0.5, 8) * r["wide"], np.linspace(-0.5, 0.5, 8) * r["deep"])) + 0.35
        # A bank may lie against the outer walls or rise inside their thickness; only the land under the rooms themselves lifts the floor, and
        # never past what the longest flight can climb.
        rooms = max(r["high"], r["door"], *lie(r, np.linspace(-1, 1, 14) * min(r["wide"] * 0.43, 15), np.linspace(1.2 - r["deep"] / 2, r["deep"] / 2 - 3, 12))) + 0.35
        lowest = max(r["high"], r["door"] + 11.5)
        if rooms > lowest:
            print("BANK in", r["name"], r["at"], "land under its rooms reaches", round(float(rooms), 1), "door", r["door"], "floor", round(float(lowest), 1))
        r["floor"] = min(r["floor"], rooms, lowest)
    entered = []  # one home in six is open: those a visitor can step into most easily, well apart
    homes = [r for r in lots if r["kind"] == "home"]
    for r in sorted(homes, key=lambda r: r["floor"] - r["door"]):
        if len(entered) < round(len(homes) / 6) and all(math.dist(r["at"], q["at"]) > 70 for q in entered):
            entered.append(r)
    done = []
    for r in lots:
        make = dict(home=closed_home, guard=guard, shop=shop, craft=craft, store=store, inn=inn, faith=shrine)[r["kind"]]
        (open_home if r in entered else make)(kit, r, done)
        done.append(r)
    joints(kit, lots)
    order = sorted(lots, key=lambda r: r["at"][0])  # the ground of the town in four parts, west to east
    for n in range(4):
        part, whole = order[n * len(order) // 4:(n + 1) * len(order) // 4], Shape()
        middle = np.mean([(r["at"][0], r["floor"], r["at"][1]) for r in part], 0).round()
        for r in part:
            whole.add(ground_dressing(r), -middle)
        kit.mesh(f"HH_GROUND_{n + 1}", whole, solid=False)
        kit.free(f"HH_GROUND_{n + 1}")
        kit.place(f"HH_GROUND_{n + 1}", middle[0], middle[2], y=middle[1])
    views(kit, lots, entered)
    guards = next(r for r in lots if r["name"] == "Guard house" and r["floor"] - r["door"] < 4)
    look(kit, "sentry", guards, (2, guards["door"] - guards["floor"] + 6, guards["front"] + 21), (8, guards["door"] - guards["floor"] + 6, guards["front"]))
    kit.finish()


if __name__ == "__main__":
    main()
