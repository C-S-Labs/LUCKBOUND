"""Dev probe: fit two-handed stance poses so the hands share one grip.

    python tools/probe_stance.py

Used while tuning tools/stance_clips.py. For each target carry it searches the
arm angles (up, yaw, out, elbow) of both arms for hands about `sep` apart whose
weapon line has the wanted pitch (degrees above horizontal, + = up) and lean
(dz: + = tip BEHIND the character, - = forward), then prints the best pose.
"""

from __future__ import annotations

import itertools
import math

import gen_player_anims as gen
import render_stance_refs as ref
import stance_clips as sc


def hands(r, l, t):
    p = sc.pose(r, l, t)
    values = {part: (0, 0, 0, 0, 0, 0) for part in gen.PARTS}
    for part, v in p.items():
        values[part] = tuple(list(v) + [0] * (6 - len(v)))
    pos = ref.fk(values)
    return pos["RightHand"], pos["LeftHand"]


def line(rh, lh, mode):
    if mode == "rl":  # right hand = butt, left hand leads to the tip
        return ref.unit(ref.sub(lh, rh))
    if mode == "rl":  # tip beyond the higher hand (a shouldered blade)
        low, high = (rh, lh) if rh[1] < lh[1] else (lh, rh)
        d = ref.unit(ref.sub(high, low))
    else:  # "rl": tip beyond the more forward hand (a shaft)
        front, rear = (rh, lh) if rh[2] < lh[2] else (lh, rh)
        d = ref.unit(ref.sub(front, rear))
    return d


def fit(name, mode, pitch, dz, torso, sep=1.2, hand_y=(0.2, 2.6)):
    best = None
    ups = range(10, 111, 25)
    elbows = range(30, 131, 25)
    outs = (-40, -20, 0)
    yaws = (-30, 0, 30)
    for ru, re, lu, le, ro, lo, ry, ly in itertools.product(ups, elbows, ups, elbows, outs, outs, yaws, yaws):
        rh, lh = hands((ru, ry, ro, re), (lu, ly, lo, le), torso)
        s = math.dist(rh, lh)
        if s > sep + 0.9:
            continue
        d = line(rh, lh, mode)
        p = math.degrees(math.asin(d[1]))
        yavg = (rh[1] + lh[1]) / 2
        penalty = 0 if hand_y[0] <= yavg <= hand_y[1] else 3 + abs(yavg - sum(hand_y) / 2)
        score = abs(p - pitch) / 30 + abs(d[2] - dz) * 1.5 + abs(s - sep) + penalty
        if best is None or score < best[0]:
            best = (score, (ru, ry, ro, re), (lu, ly, lo, le), round(p), round(d[2], 2), round(s, 2))
    print(name, "->", f"r={best[1]} l={best[2]} pitch={best[3]} dz={best[4]} sep={best[5]}")


if __name__ == "__main__":
    # greatsword: blade up and back over the shoulder
    fit("HEAVY idle", "rl", 55, 0.55, (5, 10, 0))
    fit("HEAVY run", "rl", 50, 0.6, (8, 6, 0))
    fit("HEAVY sprint", "rl", 35, 0.8, (-12, 6, 0))
    fit("HEAVY lockon", "rl", 20, -0.85, (-7, -4, 0), sep=1.4, hand_y=(-0.5, 1.8))
    # spear: level shaft, tip forward
    fit("POLE idle", "rl", 0, -0.98, (-4, -8, 0), sep=1.8, hand_y=(-0.2, 1.8))
    fit("POLE run", "rl", -8, -0.95, (-9, -6, 0), sep=1.8, hand_y=(-0.2, 1.8))
    fit("POLE sprint", "rl", -18, -0.9, (-16, -4, 0), sep=1.8, hand_y=(-0.2, 1.8))
    fit("POLE lockon", "rl", 10, -0.95, (-6, -14, 0), sep=2.2, hand_y=(0.2, 2.2))
    # staff, two-handed carries
    fit("CAST run", "rl", 40, -0.5, (-6, 0, 0), sep=1.2)
    fit("CAST sprint", "rl", 45, -0.4, (-12, 0, 0), sep=1.2)
