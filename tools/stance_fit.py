"""Numeric fitter for the weapon stance poses (build spec 7.9).

    python tools/stance_fit.py [name-filter]

Each KEY (see tools/stance_specs.py) names targets for the weapon, not joint
angles: a direction (yaw, pitch), weapon-local points that must sit at a place
(a tip position, an orb at the cast origin), a hand position, a butt height.
The fitter searches the arm angles (up, yaw, out, elbow) of the right arm and, on
a two-handed grip, the left arm too, using the REAL grip transform of
tools/grip_fk.py, so the left hand meets the weapon and nothing goes below the
floor. Results are written as literals to tools/stance_poses.py, which
tools/stance_clips.py reads (the generator never runs the fit).
"""

from __future__ import annotations

import math
import random
import sys
import zlib

import grip_fk as fk
import stance_specs as specs

LO = [-70, -100, -70, 0.0]
HI = [175, 100, 70, 140.0]
STEP0 = 24.0
FLOOR_OK = fk.FLOOR + fk.MIN_CLEAR + 0.05

W_POS = 1 / 0.30  # studs
W_DIR = 1 / 7.0  # degrees
W_LEFT = 1 / 0.10
W_REG = 1 / 90.0
W_SOFT = 1 / 0.6


def pose_of(x, key):
    r = tuple(x[0:4])
    left = tuple(x[4:8]) if key["two"] else key["left"]
    return specs.pose(r, left, key["torso"])


def angle_between(a, b):
    d = max(-1.0, min(1.0, sum(a[i] * b[i] for i in range(3))))
    return math.degrees(math.acos(d))


def cost(x, key, prev, detail=None):
    pose = pose_of(x, key)
    grip = key["grip"]
    frame = fk.weapon_frame(pose, grip)
    c = 0.0
    parts = {}
    ax = fk.axis(frame)
    if key.get("dir") is not None:
        e = angle_between(ax, fk.dir_from(*key["dir"][:2])) * W_DIR * key["dir"][2]
        c += e * e
        parts["dir"] = angle_between(ax, fk.dir_from(*key["dir"][:2]))
    for (y, want, w) in key.get("pts", []):
        p = fk.wpoint(frame, y)
        for axis_i, name in enumerate("xyz"):
            if name in want:
                e = (p[axis_i] - want[name]) * W_POS * w
                c += e * e
        if "r" in want:  # horizontal distance from the root
            e = (math.hypot(p[0], p[2]) - want["r"]) * W_POS * w
            c += e * e
        if "az" in want:  # azimuth, degrees, + toward the right
            e = (fk.azimuth(p) - want["az"]) * (W_DIR * 2.8) * w
            c += e * e
    hand = key.get("hand")
    if hand:
        gp, _ = fk.palm(pose, "Right")
        for axis_i, name in enumerate("xyz"):
            if name in hand:
                e = (gp[axis_i] - hand[name]) * W_POS * hand.get("w", 0.5)
                c += e * e
    # the weapon's ends stay off the floor
    tip = fk.wpoint(frame, grip["hi"])
    butt = fk.wpoint(frame, grip["lo"])
    low = min(tip[1], butt[1])
    if "butty" in key:
        e = (butt[1] - key["butty"]) * W_POS * 0.5
        c += e * e
    if low < FLOOR_OK:
        c += ((FLOOR_OK - low) * 12) ** 2
    parts["low"] = low
    if key["two"]:
        lp, _ = fk.palm(pose, "Left")
        want = fk.wpoint(frame, grip["left"])
        gap = math.dist(lp, want)
        c += (gap * W_LEFT) ** 2
        parts["gap"] = gap
    # hands and elbows stay out of the torso
    for side in ("Right", "Left"):
        p, _ = fk.palm(pose, side)
        wr, _, el, _ = fk.chain(pose, side)
        for q in (p, el):
            inside = (0.95 - abs(q[0])) if (q[2] > -0.75 and q[2] < 0.75 and -0.4 < q[1] < 2.4) else 0.0
            if inside > 0:
                c += (inside * 6) ** 2
    # stay near the previous / neutral solution (smooth poses, no contortions)
    for i in range(8 if key["two"] else 4):
        c += ((x[i] - prev[i]) * W_REG) ** 2
    # arm limits specific to this key
    lo, hi = key.get("lo"), key.get("hi")
    for i in range(4):
        if lo and x[i] < lo[i]:
            c += ((lo[i] - x[i]) * 0.2) ** 2
        if hi and x[i] > hi[i]:
            c += ((x[i] - hi[i]) * 0.2) ** 2
    if detail is not None:
        detail.update(parts)
    return c


def clamp(x, n):
    return [max(LO[i % 4], min(HI[i % 4], x[i])) for i in range(n)]


def compass(x0, key, prev):
    n = 8 if key["two"] else 4
    x = clamp(list(x0), n)
    best = cost(x, key, prev)
    step = STEP0
    while step > 0.2:
        improved = False
        for i in range(n):
            for s in (step, -step):
                y = list(x)
                y[i] += s
                y = clamp(y, n)
                c = cost(y, key, prev)
                if c < best - 1e-9:
                    x, best, improved = y, c, True
        if not improved:
            step *= 0.5
    return x, best


def fit(key, prev, tries=5):
    n = 8 if key["two"] else 4
    rng = random.Random(zlib.crc32(key["name"].encode()))
    starts = [list(prev[:n])]
    for _ in range(tries):
        starts.append([rng.uniform(LO[i % 4], min(HI[i % 4], 120)) for i in range(n)])
    best = None
    for s in starts:
        x, c = compass(s, key, prev)
        if best is None or c < best[1]:
            best = (x, c)
    detail = {}
    cost(best[0], key, prev, detail)
    return best[0], best[1], detail


def run(filter_text="", known=None):
    results = {}
    raw = {}
    known = known or {}
    for group in specs.GROUPS:
        src = group.get("init_from")
        if src and src in raw:
            prev = list(raw[src])
        elif src and src in known:
            r, l, _ = known[src]
            prev = list(r) + list(l)
        else:
            prev = list(group.get("init", (10, 0, 12, 30, 20, 0, 12, 40)))
        for key in group["keys"]:
            if filter_text and filter_text not in key["name"]:
                if key["name"] in known:
                    r, l, _ = known[key["name"]]
                    raw[key["name"]] = list(r) + list(l)
                    prev = raw[key["name"]]
                continue
            x, c, d = fit(key, prev)
            full = list(x) + list(prev[len(x) :]) if len(x) < 8 else list(x)
            raw[key["name"]] = full
            prev = full
            pose = pose_of(x, key)
            tip, butt, frame = fk.tip_butt(pose, key["grip"])
            print(
                f"{key['name']:30s} cost={c:6.2f} dirErr={d.get('dir', 0):5.1f} low={d['low']:5.2f}"
                f" gap={d.get('gap', 0):4.2f} tip=({tip[0]:5.1f},{tip[1]:5.1f},{tip[2]:5.1f}) az={fk.azimuth(tip):6.1f}"
                f" r={math.hypot(tip[0], tip[2]):4.1f}" + ("  TWISTED" if abs(x[1]) > 70 or (key["two"] and abs(x[5]) > 70) else ""),
                flush=True,
            )
            results[key["name"]] = (
                tuple(round(v, 1) for v in x[:4]),
                tuple(round(v, 1) for v in (x[4:8] if key["two"] else key["left"])),
                tuple(key["torso"]),
            )
    return results


def write(results, path):
    lines = [
        '"""GENERATED by tools/stance_fit.py from tools/stance_specs.py: do not edit.',
        "",
        "name -> (right arm (up, yaw, out, elbow), left arm, upper torso (rx, ry, rz)).",
        '"""',
        "",
        "POSES = {",
    ]
    for name in sorted(results):
        r, l, t = results[name]
        lines.append(f'    "{name}": ({tuple(r)}, {tuple(l)}, {tuple(t)}),')
    lines.append("}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    import os

    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stance_poses.py")
    known = {}
    if os.path.exists(out):
        import stance_poses

        known = dict(stance_poses.POSES)
    res = run(flt, known)
    if flt:
        merged = dict(known)
        merged.update(res)
        res = merged
    write(res, out)
    print("wrote", out)
