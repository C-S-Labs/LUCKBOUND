"""Dev probe: fit two-handed key poses (greatsword, spear, staff cast).

    python tools/probe_attacks.py

For each key it searches both arms so the hands share one grip (about `sep`
apart), the weapon line (right hand = butt, left hand leads to the tip) points
along a TARGET direction (world x = right, y = up, z = back; forward is -z), the
hands sit at a believable height, and the lead hand is `front_z` studs forward
of the spine (a thrust draws back, then drives out). Prints Python pose
literals for tools/stance_clips.py.
"""

from __future__ import annotations

import itertools
import math

import probe_stance as ps
import render_stance_refs as ref

CHEST = (0.2, 2.6)
SPEAR = (0.0, 1.7)
OVER = (1.5, 6.0)
LOW = (-0.8, 1.6)

# (label, direction, torso, sep, front_z, hand_y)
KEYS = [
    ("HEAVY_L1 windup", (0, 0.75, 0.65), (2, 0, 0), 1.2, None, CHEST),
    ("HEAVY_L1 apex", (0, 0.97, 0.25), (10, 0, 0), 1.2, None, OVER),
    ("HEAVY_L1 slam", (0, -0.75, -0.65), (-42, 0, 0), 1.2, None, LOW),
    ("HEAVY_L1 recover", (0, 0.55, 0.85), (-34, 0, 0), 1.2, None, CHEST),
    ("HEAVY_H1 wind", (0.85, 0.2, 0.5), (4, -42, 0), 1.2, None, CHEST),
    ("HEAVY_H1 peak", (0.95, 0.15, 0.3), (6, -78, 0), 1.2, None, CHEST),
    ("HEAVY_H1 through", (-0.9, 0.0, -0.45), (-10, 82, 0), 1.2, None, CHEST),
    ("HEAVY_H1 settle", (-0.3, 0.5, 0.8), (0, 46, 0), 1.2, None, CHEST),
    ("THRUST_L1 draw", (0, 0.05, -1), (-2, -20, 0), 1.8, -0.5, SPEAR),
    ("THRUST_L1 thrust", (0, 0.0, -1), (-14, 12, 0), 1.8, -3.4, SPEAR),
    ("THRUST_L1 retract", (0, 0.05, -1), (-5, -4, 0), 1.8, -1.4, SPEAR),
    ("THRUST_L2 draw", (0, -0.1, -1), (0, -22, 0), 1.8, -0.5, SPEAR),
    ("THRUST_L2 thrust", (0, -0.2, -1), (-18, 14, 0), 1.8, -3.4, (0.0, 1.8)),
    ("CAST_H1 raise", (0, 0.9, 0.3), (4, 0, 0), 1.2, None, OVER),
    ("CAST_H1 apex", (0, 0.98, 0.1), (10, 0, 0), 1.2, None, OVER),
    ("CAST_H1 slam", (0, 0.1, -1), (-30, 0, 0), 1.2, None, CHEST),
    ("CAST_H1 settle", (0, 0.6, -0.5), (-16, 0, 0), 1.2, None, CHEST),
]


def fit(name, direction, torso, sep, front_z, hand_y):
    want = ref.unit(list(direction))
    best = None
    ups = range(0, 171, 30)
    elbows = range(10, 131, 30)
    outs = (-40, -20, 0)
    yaws = (-30, 0, 30)
    for ru, re, lu, le, ro, lo, ry, ly in itertools.product(ups, elbows, ups, elbows, outs, outs, yaws, yaws):
        rh, lh = ps.hands((ru, ry, ro, re), (lu, ly, lo, le), torso)
        s = math.dist(rh, lh)
        if s > sep + 1.0:
            continue
        d = ps.line(rh, lh, "rl")
        dot = sum(d[i] * want[i] for i in range(3))
        score = (1 - dot) * 4 + abs(s - sep)
        if front_z is not None:
            score += abs(lh[2] - front_z) * 0.6
        yavg = (rh[1] + lh[1]) / 2
        if not hand_y[0] <= yavg <= hand_y[1]:
            score += 3 + abs(yavg - sum(hand_y) / 2)
        if best is None or score < best[0]:
            best = (score, (ru, ry, ro, re), (lu, ly, lo, le), round(dot, 2), round(s, 2), round(yavg, 1))
    print(f"{name}: dot={best[3]} sep={best[4]} hand_y={best[5]}\n    pose({best[1]}, {best[2]}, {torso}),", flush=True)


if __name__ == "__main__":
    import sys

    only = sys.argv[1] if len(sys.argv) > 1 else ""
    for label, direction, torso, sep, front_z, hand_y in KEYS:
        if only and only not in label:
            continue
        fit(label, direction, torso, sep, front_z, hand_y)
