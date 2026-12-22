"""The forward RUN and SPRINT, unarmed and with the one-handed sword (owner, 2026-12-22: the captured run read as a
stiff, bouncing gallop with no stride).

Why the captured loops were replaced: the left and right feet landed 54/46 instead of 50/50 (a gallop's rhythm), the
front foot landed only 0.4 studs ahead of the body while the back one trailed 1.4, and the sword's tip pumped up and
down with every step. Here both legs follow ONE authored ankle path half a cycle apart (two-bone IK), so the steps
are even by construction and the planted foot moves at a constant speed (no sliding). The sword FOLLOWS the arm: once
per stride it rises as the arm comes forward and dips as it goes back, a beat late, so it has weight (owner,
2026-12-22: a blade that kept one direction read as anchored to an axis). The walk's sword carry is built here too.

    python tools/run_gait.py            # writes the clips and their measured speeds
    python tools/run_gait.py --out DIR  # writes the clips to DIR only

Phase 0 of every table is that foot's own ground contact. The leg clips keep the LEFT-foot strike phases of the
captures (locomotion_speeds.json "contacts"), so stop clips and the other weapons' carries stay in step.
"""

import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_player_anims as G  # noqa: E402
import r15_body as B  # noqa: E402

ROOT = os.path.dirname(HERE)
FPS = 30
THIGH, SHIN = 0.822, 0.926
GRIP = (-15.0, 90.0, 0.0)  # Sword.luau grip ONE
RA = B.rx(-90) @ B.euler(*GRIP)

# ankle: (phase, z, y, foot pitch); -z is ahead of the body. The first two rows are the planted foot.
GAITS = {
    "RunForward": dict(
        frames=21, strike=0.375, stance=0.25, carry="STANCE_ONEHAND_RUN",
        ankle=[(0.0, -0.86, 0.27, 6), (0.25, 1.10, 0.52, -34), (0.38, 1.36, 1.0, -62), (0.56, 0.5, 1.12, -46),
               (0.75, -0.55, 0.86, -10), (0.9, -1.0, 0.45, 10)],
        hip=1.75, bob=0.07, lean=-16, hip_yaw=9, chest_yaw=13, roll=2.5,
        arm=34, elbow=78, sword_arm=19, sword_elbow=19, sword_bend=10, blade=(-9, 9, 1.5),
    ),
    "Sprint": dict(
        frames=17, strike=0.412, stance=0.21, carry="STANCE_ONEHAND_SPRINT",
        ankle=[(0.0, -0.9, 0.27, 6), (0.21, 1.22, 0.6, -40), (0.34, 1.5, 1.1, -74), (0.53, 0.55, 1.3, -52),
               (0.74, -0.75, 1.02, -8), (0.9, -1.12, 0.5, 12)],
        hip=1.71, bob=0.08, lean=-27, hip_yaw=11, chest_yaw=15, roll=3,
        arm=46, elbow=88, sword_arm=23, sword_elbow=20, sword_bend=11, blade=(-8, 10, 1.5),
    ),
}  # fmt: skip
# The captured walk keeps its legs; only the chest and arms of its sword carry come from here.
WALK = dict(
    frames=31, strike=0.195, stance=0.6, carry="STANCE_ONEHAND_WALK", ankle=GAITS["RunForward"]["ankle"],
    hip=1.9, bob=0.03, lean=-5, hip_yaw=4, chest_yaw=6, roll=1.5,
    arm=18, elbow=24, sword_arm=11, sword_elbow=15, sword_bend=6, blade=(-9, 7, 1),
)  # fmt: skip
# Sideways and backward: the captured legs swing the hips their own way, so the body on top stays quiet and square.
STRAFE = dict(
    frames=21, strike=0.4, stance=0.25, carry="STANCE_ONEHAND_STRAFE", ankle=GAITS["RunForward"]["ankle"],
    hip=1.85, bob=0.0, lean=-3, hip_yaw=0, chest_yaw=3, roll=0,
    arm=10, elbow=42, sword_arm=6, sword_elbow=22, sword_bend=4, blade=(-13, 4, 1),
)  # fmt: skip
SPREAD = 4.5  # degrees each leg opens outward in the captured sideways gaits (owner: legs spread out a little)
WIDTH = 0.55  # studs from the centre line to each foot in the authored run and sprint


def unit(v):
    return v / np.linalg.norm(v)


def periodic(rows, p):
    """Smooth closed curve through (phase, values...) rows; the stance stretch (row 0 to 1) is linear in z."""
    p %= 1.0
    n = len(rows)
    i = max(k for k in range(n) if rows[k][0] <= p + 1e-12)
    t0, t1 = rows[i][0], rows[i + 1][0] if i + 1 < n else 1.0

    def at(k):
        return rows[k % n][0] + (k // n), np.array(rows[k % n][1:], float)

    def slope(k):  # planted at both of its ends the ankle already moves at the ground's speed
        (ta, a), (_, _), (tb, b) = at(k - 1), at(k), at(k + 1)
        m = (b - a) / (tb - ta)
        if k % n in (0, 1):
            m[0] = (rows[1][1] - rows[0][1]) / (rows[1][0] - rows[0][0])
        return m

    h, u = t1 - t0, (p - t0) / (t1 - t0)
    a, b = at(i)[1], at(i + 1)[1]
    return ((1 + 2 * u) * (1 - u) ** 2 * a + u * (1 - u) ** 2 * h * slope(i)
            + u * u * (3 - 2 * u) * b + u * u * (u - 1) * h * slope(i + 1))  # fmt: skip


def leg(hip_r, hip_p, ankle, foot_pitch):
    """World rotations (thigh, shin, foot) reaching the ankle, knee forward."""
    d = ankle - hip_p
    reach = min(np.linalg.norm(d), THIGH + SHIN - 0.004)
    down = unit(d)
    a = math.acos(np.clip((THIGH**2 + reach**2 - SHIN**2) / (2 * THIGH * reach), -1, 1))
    fwd = -hip_r[:, 2]
    fwd = unit(fwd - down * (fwd @ down))
    knee = hip_p + (down * math.cos(a) + fwd * math.sin(a)) * THIGH
    side = unit(np.cross(down, fwd))

    def frame(axis):
        y = -unit(axis)
        x = unit(-side - y * (-side @ y))
        x = x if x @ hip_r[:, 0] > 0 else -x
        return np.stack([x, y, np.cross(x, y)], 1)

    thigh, shin = frame(knee - hip_p), frame(hip_p + down * reach - knee)
    return thigh, shin, B.rx(foot_pitch), np.linalg.norm(d) - reach


def frame(g, p, sword):
    """One pose at the clip phase p: {part: world rotation}, plus the pelvis height."""
    # The left foot's own phase. A weapon carry starts ON the left strike: that is how the game lines its phase up
    # with the legs (CharacterAnimator, AnimationCore.carrySync with GaitContacts).
    left = p if sword else p - g["strike"]
    c = 2 * math.pi
    mid = g["stance"] / 2
    swing = math.cos(c * left)  # 1 = left foot ahead
    hips = B.ry(-g["hip_yaw"] * swing) @ B.rx(g["lean"] * 0.35) @ B.rz(g["roll"] * math.sin(c * (left - mid)))
    chest = B.ry(g["chest_yaw"] * math.cos(c * (left - 0.03))) @ B.rx(g["lean"] - 1.5 * math.cos(2 * c * (left - mid)))
    height = g["hip"] - g["bob"] * math.cos(2 * c * (left - mid))  # lowest at mid-stance, highest in flight
    world = {"LowerTorso": hips, "UpperTorso": chest, "Head": B.ry(2.5 * swing)}
    over = 0.0
    for s, n, ph in ((-1, "Left", left), (1, "Right", left + 0.5)):
        z, y, pitch = periodic(g["ankle"], ph)
        hip_p = np.array([0, height, 0]) + hips @ np.array([s * 0.5, 0, 0])
        t, k, f, miss = leg(hips, hip_p, np.array([s * WIDTH, y, z]), pitch)
        world[n + "UpperLeg"], world[n + "LowerLeg"], world[n + "Foot"] = t, k, f
        over = max(over, miss)
        arm = -math.cos(c * (ph - 0.04))  # an arm swings against its own leg
        lag = -math.cos(c * (ph - 0.09))
        if sword and n == "Right":
            upper = chest @ B.rz(9) @ B.rx(-3 + g["sword_arm"] * arm - g["lean"] * 0.8)
            lower = upper @ B.rx(g["sword_elbow"] + g["sword_bend"] * lag)
            level, sweep, jolt = g["blade"]
            late = -math.cos(c * (ph - 0.12))  # the blade trails the hand
            pitch = math.radians(level + sweep * late - jolt * math.cos(2 * c * (left - mid - 0.05)))
            yaw = math.radians(7 - 6 * late)  # crosses in front as it rises, opens out as it falls
            blade = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
            edge = unit(np.cross(np.cross(blade, [0, 1.0, 0]), blade))  # cutting edge up / down
            m = np.stack([edge, blade, np.cross(edge, blade)], 1)
            hands = [m @ B.ry(turn) @ RA.T for turn in (0, 180)]
            hand = max(hands, key=lambda r: np.trace(lower.T @ r))
        else:
            upper = chest @ B.rz(8 * s) @ B.rx(-4 + g["arm"] * arm - g["lean"] * 0.5) @ B.ry(-s * -6)
            lower = upper @ B.rx(g["elbow"] + 14 * lag)
            hand = lower @ B.rx(6 * lag)
        world[n + "UpperArm"], world[n + "LowerArm"], world[n + "Hand"] = upper, lower, hand
    return world, height, over


# The two-hand sword's carries: both arms from its guard, the weapon riding on the body with its own weight.
# tilt: degrees tipped forward from the guard; nod / heave: its once-per-stride pitch (degrees) and rise (studs).
TWO = {
    "STANCE_SWORD2H_WALK": dict(gait=WALK, tilt=4, nod=4, heave=0.07, yaw=5),
    "STANCE_SWORD2H_RUN": dict(gait=GAITS["RunForward"], tilt=12, nod=7, heave=0.12, yaw=8),
    "STANCE_SWORD2H_SPRINT": dict(gait=GAITS["Sprint"], tilt=24, nod=8, heave=0.13, yaw=9),
    "STANCE_SWORD2H_STRAFE": dict(gait=STRAFE, tilt=8, nod=3, heave=0.05, yaw=3),
}


def swing_to(r, old, new):
    """Rotation r carried by the smallest turn that takes direction old to new."""
    old, new = unit(old), unit(new)
    axis, c = np.cross(old, new), float(old @ new)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return (np.eye(3) + k + k @ k / (1 + c)) @ r


def two_hand_frame(g, carry, guard, p):
    """The gait's body with both hands on the hilt: the guard's arms, re-reached to a weapon that swings a beat late."""
    c = 2 * math.pi
    world, height, _ = frame(dict(g, chest_yaw=carry["yaw"]), p, True)
    late = math.cos(c * (p - 0.12))  # the left foot leads, so the right side (and the hilt) comes forward half a cycle on
    chest = world["UpperTorso"] @ B.ry(-8)  # the left shoulder turned in, so its hand reaches the hilt
    g0 = {n: np.asarray(v[0]) for n, v in guard.items()}
    at = {n: np.asarray(v[1]) for n, v in guard.items()}
    turn = chest @ g0["UpperTorso"].T  # guard space -> this frame
    tip = B.rx(-carry["tilt"] - world_pitch(chest) + carry["nod"] * -late) @ B.rz(3 * math.cos(c * (p - 0.2)))
    lift = np.array([0.0, -carry["heave"] * late, 0.05 * late])
    over = 0.0
    for n in ("Left", "Right"):
        shoulder, elbow, wrist = at[n + "UpperArm"], at[n + "LowerArm"], at[n + "Hand"]
        s = turn @ (shoulder - at["RightUpperArm"])  # all measured from the right shoulder
        pivot = turn @ (at["RightHand"] - at["RightUpperArm"]) + lift
        goal = pivot + tip @ turn @ (wrist - at["RightHand"])
        a, b = np.linalg.norm(elbow - shoulder), np.linalg.norm(wrist - elbow)
        d = goal - s
        reach = min(np.linalg.norm(d), a + b - 0.004)
        over = max(over, np.linalg.norm(d) - reach)
        line = unit(d)
        bend = turn @ (elbow - shoulder)
        bend = unit(bend - line * (bend @ line))
        x = (a * a + reach * reach - b * b) / (2 * reach)
        knee = line * x + bend * math.sqrt(max(0.0, a * a - x * x))
        world[n + "UpperArm"] = swing_to(turn @ g0[n + "UpperArm"], turn @ (elbow - shoulder), knee)
        world[n + "LowerArm"] = swing_to(turn @ g0[n + "LowerArm"], turn @ (wrist - elbow), line * reach - knee)
        world[n + "Hand"] = tip @ turn @ g0[n + "Hand"]
    world["UpperTorso"] = chest
    return world, height, over


def world_pitch(r):
    """Degrees the torso leans forward (negative is forward): taken out of the weapon so it stays up."""
    return math.degrees(math.atan2(r[2, 1], r[1, 1])) * 0.8


PARENT = {"UpperTorso": "LowerTorso", "Head": "UpperTorso"}
for _s in ("Left", "Right"):
    PARENT.update({_s + "UpperArm": "UpperTorso", _s + "LowerArm": _s + "UpperArm", _s + "Hand": _s + "LowerArm",
                   _s + "UpperLeg": "LowerTorso", _s + "LowerLeg": _s + "UpperLeg", _s + "Foot": _s + "LowerLeg"})  # fmt: skip


def clip(g, sword, pose_at=None):
    keys, worst = [], 0.0
    for f in range(g["frames"]):
        p = f / (g["frames"] - 1)
        world, height, over = pose_at(p) if pose_at else frame(g, p, sword)
        worst = max(worst, over)
        pose = {}
        for part, r in world.items():
            local = world[PARENT[part]].T @ r if part in PARENT else r
            pose[part] = (*B.euler_of(local), 0.0, height - 2.0 if part == "LowerTorso" else 0.0, 0.0)
        keys.append(dict(t=p, pose=pose))
    return dict(keys=keys, length=(g["frames"] - 1) / FPS, loop=True, mask="carry" if sword else "full",
                preserve_keys=True, free_root=True), worst  # fmt: skip


def spread(name, folder):
    """A captured sideways gait with each leg opened outward by SPREAD at the hip, the feet kept flat. Always from the
    archived capture; re-run this after tools/mocap_locomotion.py (and refresh the archive from its output)."""
    import windup

    source = os.path.join(windup.HISTORY, "sword_onehand", "21_calm_carry_strafe", "before", name + ".rbxmx")
    frames = windup.read(source)
    length, keys, prev = frames[-1][0], [], {}
    for t, pose in frames:
        out = {}
        for part, (r, p) in pose.items():
            if part == "HumanoidRootPart":
                continue
            side = -1 if part.startswith("Left") else 1
            if part.endswith("UpperLeg"):
                hips = pose["LowerTorso"][0]
                r = hips.T @ B.rz(side * SPREAD) @ hips @ r
            elif part.endswith("Foot"):
                above = pose["LowerTorso"][0] @ pose[part[:-4] + "UpperLeg"][0] @ pose[part[:-4] + "LowerLeg"][0]
                r = above.T @ B.rz(-side * SPREAD) @ above @ r
            prev[part] = B.euler_of(r, prev.get(part))
            out[part] = (*prev[part], *p)
        keys.append(dict(t=t / length, pose=out))
    data = dict(keys=keys, length=length, loop=True, mask="full", preserve_keys=True, free_root=True)
    with open(os.path.join(folder, name + ".rbxmx"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(G.build(name, data))
    print(f"{name}: legs opened {SPREAD} degrees each")


def speed(g):
    """Ground covered per second at the clip's own pace: the planted foot's sweep over its time down."""
    return (g["ankle"][1][1] - g["ankle"][0][1]) / (g["stance"] * (g["frames"] - 1) / FPS)


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    folder = out or os.path.join(ROOT, "assets", "rbxm", "animations")
    os.makedirs(folder, exist_ok=True)
    for name, g in GAITS.items():
        for target, sword in ((name, False), (g["carry"], True)):
            data, worst = clip(g, sword)
            with open(os.path.join(folder, target + ".rbxmx"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(G.build(target, data))
            print(f"{target}: {data['length']:.2f} s, {speed(g):.2f} studs/s, worst leg overreach {worst:.3f}")
    for g in (WALK, STRAFE):
        data, _ = clip(g, True)
        with open(os.path.join(folder, g["carry"] + ".rbxmx"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(G.build(g["carry"], data))
        print(f"{g['carry']}: {data['length']:.2f} s")
    for name in ("RunLeft", "RunRight", "WalkLeft", "WalkRight"):
        spread(name, folder)
    import windup

    source = os.path.join(windup.BEFORE[True], "STANCE_SWORD2H_RUN.rbxmx")
    pose = {n: rt for n, rt in windup.read(source)[0][1].items() if n != "HumanoidRootPart"}
    guard = B.fk(pose)
    for name, carry in TWO.items():
        data, worst = clip(carry["gait"], True, lambda p, c=carry: two_hand_frame(c["gait"], c, guard, p))
        with open(os.path.join(folder, name + ".rbxmx"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(G.build(name, data))
        print(f"{name}: {data['length']:.2f} s, worst arm overreach {worst:.3f}")
    if out:
        return
    path = os.path.join(ROOT, "assets", "source", "animation", "locomotion_speeds.json")
    with open(path, encoding="utf-8") as fh:
        loco = json.load(fh)
    luau = os.path.join(ROOT, "src", "shared", "Content", "Animations", "GroundSpeeds.luau")
    with open(luau, encoding="utf-8") as fh:
        text = fh.read()
    for name, g in GAITS.items():
        loco["speeds"][name] = round(speed(g), 2)
        text = re.sub(rf"(\t{name} = )[\d.]+", rf"\g<1>{speed(g):.2f}", text)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(loco, fh, indent=1, sort_keys=True)
        fh.write("\n")
    with open(luau, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
