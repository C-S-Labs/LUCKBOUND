"""The continent's ground as built: the survey (entrances/ground.npz) plus the changes in docs/world/WORLD_FRAMEWORK.md.

Everything that needs the ground reads load() here, never the survey file, so land, biomes and entrance checks agree.
No coastline, road, town middle or entrance contact moves. Needs numpy only. Roblox X, Z in studs; rows run north to south.

warp()      Frostveil's mountains stand further north, so there is a wide floor in front of them.
KNOLL       one round hill west of Rimeford is lowered to rolling ground.
entrances   every spot gets level ground for a whole passage, whichever dungeon of its list the game puts there.
"""

import functools
import json
import math
import pathlib
import re

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCALE, CELL, HALF, GRID = 16, 32, 8192, 513
AT = np.arange(GRID) * CELL - HALF
QUARTERS = (0.0, math.pi / 2, -math.pi / 2)

# Where Frostveil's northern mountains begin: X, Z. They move back PUSH studs, less where the coast is near.
FOOT = [(-2400, -4700), (-1900, -4650), (-1472, -4340), (-832, -4340), (-192, -4500), (192, -4790), (768, -4700), (1216, -4850)]
PUSH = 650
KNOLL = (-1350, -3450, 330)  # X, Z, radius
MARGIN, BANK = 30, 0.55  # level ground past a passage, then the slope down to the land


def ramp(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def soft(line, cells):
    k = np.exp(-0.5 * (np.arange(-3 * cells, 3 * cells + 1) / cells) ** 2)
    return np.convolve(np.pad(line, 3 * cells, mode="edge"), k / k.sum(), "valid")


@functools.cache
def survey():
    return np.load(HERE.parent / "entrances/ground.npz", allow_pickle=False)["height_cm"][::-1] * (SCALE / 100)


@functools.cache
def _pushed():
    """For every survey column: the mountains' foot, the coast behind them and how far they move."""
    foot = soft(np.interp(AT, *np.array(FOOT, float).T), 4)
    coast = np.empty(GRID)
    for i in range(GRID):
        wet = np.nonzero((survey()[:, i] < 6) & (AT < foot[i]))[0]
        coast[i] = AT[wet[-1]] + CELL if len(wet) else -HALF
    near = np.max([np.roll(coast, k) for k in range(-6, 7)], 0)
    coast = np.minimum(np.maximum(soft(near, 4), coast), foot - 1)
    push = np.minimum(PUSH, 0.3 * (foot - coast)) * ramp((AT + 2350) / 700) * ramp((1250 - AT) / 350)
    return foot, coast, push


def warp(x, z):
    """The Z a point of the pushed-back mountains had in the survey. Unchanged south of their foot and at the coast."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    foot, coast, push = (np.interp(x, AT, line) for line in _pushed())
    deep, wide, soften = foot - z, np.maximum(foot - coast, 1), 90

    def bend(d):
        return soften * np.logaddexp(0, (d - push) / soften)
    moved = foot - wide * (bend(deep) - bend(0)) / (bend(wide) - bend(0))
    return np.where((deep > 0) & (deep < wide) & (push > 1), moved, z)


def sample(grid, x, z):
    u, v = np.clip((x + HALF) / CELL, 0, GRID - 1.001), np.clip((z + HALF) / CELL, 0, GRID - 1.001)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


# ---------------------------------------------------------------- dungeon entrances
def config(name):
    text = (ROOT / "src/shared/Core/GameConfig.luau").read_text(encoding="utf-8")
    return float(re.search(rf"\b{name} = ([\d.]+)", text[text.index("WorldEntrance = {"):]).group(1))


@functools.cache
def _passage():
    names = "LeadStuds CrossStuds ExitStuds WallThickness MouthWidth PathWidth ExitWidth"
    return tuple(config(k) for k in names.split())


def passage(yaw):
    """One walk-through passage: its low and high corner, its contact, and a map from studs east and north of the contact."""
    lead, cross, end, wall, mouth, path, wide = _passage()
    quarters = math.floor(yaw / (math.pi / 2) + 0.5)
    left = yaw - quarters * math.pi / 2
    side = -1 if left < 0 else 1
    contact = (math.sin(left) * lead, math.cos(left) * lead)
    pts = [(contact, mouth / 2), ((0, 0), path / 2), ((side * cross, 0), path / 2), ((side * cross, -end), wide / 2)]
    lo = [min(p[i] - (w + wall) for p, w in pts) for i in (0, 1)]
    hi = [max(p[i] + (w + wall) for p, w in pts) for i in (0, 1)]
    lo[1], hi[1] = -end, max(contact[1], path / 2 + wall)
    c, s = math.cos(quarters * math.pi / 2), math.sin(quarters * math.pi / 2)

    def local(dx, dn):
        return dx * c + dn * s + contact[0], dx * s - dn * c + contact[1]
    return lo, hi, contact, local


def past(yaw, dx, dn):
    """Distance outside a passage's footprint, 0 inside."""
    lo, hi, _, local = passage(yaw)
    u, v = local(dx, dn)
    return np.hypot(np.maximum(np.maximum(lo[0] - u, u - hi[0]), 0), np.maximum(np.maximum(lo[1] - v, v - hi[1]), 0))


def _roads():
    places = json.loads((HERE / "places.json").read_text(encoding="utf-8"))
    out = []
    for road in places["roads"].values():
        p = np.array(road["points"], float)
        out.append(np.column_stack([p[:, 0] * SCALE, -p[:, 1] * SCALE, p[:, 2] * SCALE, np.full(len(p), road["width"] / 2)])[p[:, 3] == 0])
    return np.concatenate(out)


def level_entrances(h):
    """Level ground under one passage at every land spot, facing as surveyed if it can, else a quarter turn. Returns the ground,
    how much each cell is held to it, and each spot's turn."""
    sites = json.loads((HERE.parent / "entrances/sites.json").read_text(encoding="utf-8"))["paths"]
    roads, out, hold, turns = _roads(), h.copy(), np.zeros(h.shape), {}
    X, Z = np.meshgrid(AT, AT)
    for name, s in sites.items():
        if name[0] == "L":
            continue  # moorings on the lake
        x, z, y = s["position"][0] * SCALE, -s["position"][1] * SCALE, s["position"][2] * SCALE
        i, j = np.nonzero(np.abs(AT - x) < 620)[0], np.nonzero(np.abs(AT - z) < 620)[0]
        cells = np.ix_(j, i)
        gx, gz, old = X[cells], Z[cells], out[cells]
        close = roads[np.hypot(roads[:, 0] - x, roads[:, 1] - z) < 800]

        def cost(turn, at=(x, z, s["yaw"], old, gx, gz, close, y)):
            x, z, yaw, old, gx, gz, close, y = at
            far = past(yaw + turn, gx - x, z - gz)
            inside = far < MARGIN
            crossed = (past(yaw + turn, close[:, 0] - x, z - close[:, 1]) < close[:, 3] + 4) & (np.hypot(close[:, 0] - x, close[:, 1] - z) > 24)
            return 1e4 * (old[inside] < 8).sum() + 1e5 * crossed.any() + max(y - old[inside].min(), 0) * (1 if turn else 0.25)
        turn = turns[name] = min(QUARTERS, key=cost)
        far = np.maximum(past(s["yaw"] + turn, gx - x, z - gz) - MARGIN, 0)
        low, high = y - far * BANK, y + 34 + far * 1.3
        new = np.clip(old, np.where(far > 0, low, y), np.where(far > 0, high, np.maximum(old, y)))
        new = np.where(far > 0, new, np.where(old > y + 4, np.minimum(old, y + 34), y))
        if len(close):  # a bank never spills over a road
            d = np.hypot(gx[..., None] - close[:, 0], gz[..., None] - close[:, 1]) - close[:, 3]
            k = d.argmin(-1)
            gap, road = np.take_along_axis(d, k[..., None], -1)[..., 0], close[k, 2]
            new = np.where((new > old) & (far > 0), np.maximum(old, np.minimum(new, road + np.maximum(gap - 26, 0) * 0.7)), new)
        new = np.where(old < 6, old, new)  # the coastline stays
        out[cells] = new
        hold[cells] = np.maximum(hold[cells], 1 - ramp((far - 6) / 50))
    return out, hold, turns


@functools.cache
def _shaped():
    X, Z = np.meshgrid(AT, AT)
    h = sample(survey(), X, warp(X, Z))
    x, z, radius = KNOLL
    far = np.hypot(X - x, Z - z)
    around = (far > radius + 60) & (far < radius + 160)
    # A plane through the ground round the hill takes its place.
    a = np.column_stack([X[around] - x, Z[around] - z, np.ones(around.sum())])
    fit = np.linalg.lstsq(a, np.minimum(h[around], np.percentile(h[around], 70)), rcond=None)[0]
    plain = fit[0] * (X - x) + fit[1] * (Z - z) + fit[2]
    h = h + np.minimum(plain + (h - plain) * 0.1 - h, 0) * (1 - ramp((far - radius) / 130))
    return level_entrances(h)


def load():
    """Ground height in studs, 513 by 513, north row first."""
    return _shaped()[0].copy()


def hold():
    """1 where the ground is levelled for an entrance and must be built exactly, 0 in open country."""
    return _shaped()[1].copy()


def turns():
    """How far each land spot's passage is turned from its surveyed facing, in radians. The ground is levelled for this facing only."""
    return dict(_shaped()[2])
