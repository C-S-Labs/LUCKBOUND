"""The sword's opening swings begun ON THE RUN: STANCE_ATK_<attack>_RUN, light and heavy, both grips (owner, 2026-12-22: more emphasis on the
body when running into a lunge; he steps further).

The arms, the blade's path and every timing stay the standing attack's own. The body is rebuilt under them: the right foot
plants and drives, the left knee comes up high, then a long lunge lands with the strike, lower and further forward
than the standing one. Planted feet move back at exactly the speed the game carries the body forward (the same
glide and step as LocomotionCore.lock, read from GameConfig and Sword.luau), so they grip at a run.

    python tools/run_lunge.py [--out DIR]
"""

import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_player_anims as G  # noqa: E402
import r15_body as B  # noqa: E402
import run_gait as R  # noqa: E402
import windup as W  # noqa: E402

FPS = 30
RUN = 13.0  # studs/s this is authored for: the hub run
SOLE = 0.27  # ankle height of a flat foot
PLANT, LAND = 0.17, 0.555  # right foot down; the lunge lands: SWEEP_L1's, the others run the same steps later
# hold / home: seconds the lunge starts to rise, and is back in the standing attack's feet
ATTACKS = {
    "SWEEP_L1": dict(hold=0.74, home=0.98),
    "SWEEP_H1": dict(hold=1.0, home=1.25),
    "SWEEP2H_L1": dict(hold=0.77, home=1.0),
    "SWEEP2H_H1": dict(hold=1.03, home=1.27),
}
BACK = 1.02  # how far behind the body the rear foot may trail before its toe drags


def number(path, name, after=""):
    with open(os.path.join(R.ROOT, "src", "shared", *path), encoding="utf-8") as fh:
        text = fh.read()
    return float(re.search(rf"\b{name} = ([\d.]+)", text[text.index(after) :]).group(1))


def travel(attack):
    """Seconds -> studs covered since the click, coming in at RUN."""
    cfg, sword, l1 = ("Core", "GameConfig.luau"), ("Content", "Weapons", "Sword.luau"), attack + " = {"
    start, seconds = number(sword, "StepStartAt", l1), number(sword, "StepSeconds", l1)
    kept = RUN * number(cfg, "GlideShare")
    lunge = min(kept * number(cfg, "GlideLungeShare"), number(cfg, "GlideLungeMaxSpeed"))
    step = max(number(sword, "StepSpeed", l1), lunge)
    end = min(kept, step * number(cfg, "GlideIntoStepShare"))
    t = np.linspace(0, 1.5, 1501)
    v = np.where(t < start, end + (kept - end) * np.clip(1 - t / start, 0, 1) ** 1.5, np.where(t < start + seconds, step, 0))
    s = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))])
    return (lambda x: float(np.interp(x, t, s))), start + seconds - 0.023


def ease(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def curve(rows, t):
    """Smooth (Catmull-Rom) values through (seconds, ...) rows."""
    x = np.array([r[0] for r in rows], float)
    y = np.array([r[1:] for r in rows], float)
    if t <= x[0]:
        return y[0]
    if t >= x[-1]:
        return y[-1]
    i = int(np.searchsorted(x, t, "right")) - 1
    m = np.gradient(y, x, axis=0)
    h, u = x[i + 1] - x[i], (t - x[i]) / (x[i + 1] - x[i])
    return ((1 + 2 * u) * (1 - u) ** 2 * y[i] + u * (1 - u) ** 2 * h * m[i]
            + u * u * (3 - 2 * u) * y[i + 1] + u * u * (u - 1) * h * m[i + 1])  # fmt: skip


def world_of(pose):
    fk = B.fk({n: rt for n, rt in pose.items() if n != "HumanoidRootPart"})
    return {n: np.asarray(v[0]) for n, v in fk.items()}


def build(out, attack):
    two = W.two_handed(attack)
    frames = W.read(os.path.join(W.OUT, f"STANCE_ATK_{attack}.rbxmx"))
    s, land = travel(attack)
    length, late = frames[-1][0], land - LAND  # how much later than SWEEP_L1 the same steps happen
    HOLD, HOME = ATTACKS[attack]["hold"] - late, ATTACKS[attack]["home"] - late
    n = round(length * FPS)
    keys, prev, over = [], {}, 0.0
    # ankle (seconds, z, y, foot pitch); -z is ahead. The right foot is given up to its plant, the left up to its landing.
    right = [(0.0, 0.75, 0.95, -45), (0.07, 0.05, 0.75, -20), (0.13, -0.62, 0.42, 4), (PLANT, -0.8, SOLE, 0)]
    left = [(0.0, 0.05, SOLE, 0), (0.07, 0.75, 0.36, -22), (0.16, 1.25, 0.72, -55), (0.27, 0.7, 1.0, -55),
            (0.38, -0.35, 1.12, -20), (0.47, -1.2, 0.92, 8), (LAND, -1.85, SOLE, 0)]  # fmt: skip
    #        seconds, hip y, hip z, lean added to the torso, twist added to it
    body = [(0.0, 1.85, 0.0, -9, 0), (0.17, 1.74, -0.02, -7, -3), (0.33, 1.86, -0.05, 1, -9), (0.45, 1.86, -0.16, 0, -9),
            (LAND, 1.5, -0.5, -8, 4), (0.63, 1.38, -0.58, -10, 7), (HOLD, 1.42, -0.55, -9, 6), (HOME, 1.95, -0.06, 0, 0)]  # fmt: skip
    for f in range(n + 1):
        t = f * length / n
        src = W.at(frames, t)
        was = world_of(src)
        step = t - late  # this attack's seconds on SWEEP_L1's step clock
        home = ease(step, HOLD, HOME)
        hy, hz, lean, twist = curve(body, step)
        if two:  # both arms ride on the chest, so its extra turn would drag the blade off its line
            lean, twist = lean * 0.4, twist * 0.3
        root = src["LowerTorso"][1]
        shift = np.array([root[0], (hy - 2.0) * (1 - home) + root[1] * home, hz * (1 - home) + root[2] * home])
        hips = was["LowerTorso"] @ B.ry(twist * 0.5) @ B.rx(lean * 0.35)
        chest = B.ry(twist) @ B.rx(lean) @ was["UpperTorso"]
        world = dict(was, LowerTorso=hips, UpperTorso=chest)
        world["Head"] = B.rx(lean * 0.25) @ was["Head"]  # eyes stay on the target
        off = chest @ was["UpperTorso"].T
        for part in [n + p for n in (("Left", "Right") if two else ("Left",)) for p in ("UpperArm", "LowerArm", "Hand")]:
            world[part] = off @ was[part]  # the off arm goes with the body; the sword arm keeps the blade's own line
        planted = {"Right": (-0.8, PLANT), "Left": (-1.85, LAND)}
        for side, sx, rows in (("Left", -1, left), ("Right", 1, right)):
            z0, down = planted[side]
            if step < 0 and side == "Left":  # a longer wind-up: still standing on the left from the last stride
                z = 0.05 - (s(late) - s(t))
                y, pitch = SOLE + 0.7 * max(0.0, -0.95 - z), 0.0
            elif step < 0:
                u = 1 + step / late
                z, y, pitch = 1.25 - 0.5 * u, 0.62 + 0.33 * u, -62 + 17 * u
            elif step < down:
                z, y, pitch = curve(rows, step)
            else:
                z, y, pitch = z0 + s(t) - s(down + late), SOLE, 0.0
                if side == "Right":
                    drag = max(0.0, z - (BACK - 0.35))
                    z = min(z, BACK - 0.35) + 0.35 * (1 - math.exp(-drag / 0.35))
                    heel = min(1.0, drag / 0.6)
                    y, pitch = SOLE + 0.3 * heel, -42 * heel  # up on the toe as it is left behind
            socket = shift + np.array([0, 2.0, 0]) + hips @ np.array([sx * 0.5, 0, 0])
            ankle = np.array([sx * 0.55, y, z])
            th, sh, ft, miss = R.leg(hips, socket, ankle, pitch)
            over = max(over, miss)
            for part, r in ((side + "UpperLeg", th), (side + "LowerLeg", sh), (side + "Foot", ft)):
                world[part] = B.mat_of(B.slerp(B.quat_of(r), B.quat_of(was[part]), home)) if home > 0 else r
        pose = {}
        for part, r in world.items():
            if part == "HumanoidRootPart":
                continue
            local = world[R.PARENT[part]].T @ r if part in R.PARENT else r
            prev[part] = B.euler_of(local, prev.get(part))
            pose[part] = (*prev[part], *(shift if part == "LowerTorso" else (0.0, 0.0, 0.0)))
        keys.append(dict(t=t / length, pose=pose))
    name = f"STANCE_ATK_{attack}_RUN"
    data = G.build(name, dict(keys=keys, length=length, loop=False, mask="full", preserve_keys=True, free_root=True))
    with open(os.path.join(out, name + ".rbxmx"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data)
    print(f"{name}: {length:.3f} s, carried {s(length):.2f} studs at a run, worst leg overreach {over:.2f}")


if __name__ == "__main__":
    for which in ATTACKS:
        build(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else W.OUT, which)
