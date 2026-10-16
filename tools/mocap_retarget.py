"""Mocap pipeline, retarget side: a Mixamo bone dump (tools/mocap_extract_blender.py) -> an R15 clip -> .rbxmx.

    python tools/mocap_retarget.py IN.json OUT.rbxmx --name STANCE_ATK_SWEEP_L1 [--loop] [--mask full|upper]
        [--trim a,b] [--speed s] [--hip-scale k]

Method (world-space deltas): R15 joints rest axis-aligned (r15_body.py), so a part's world rotation W and its
Motor6D Transform relate by Transform = W_parent^T W. Each R15 part follows one Mixamo bone: W(t) = D(t) A where
D(t) = M(t) M_rest^-1 is the bone's world rotation since its rest, and A is a constant rest alignment: identity for
the torso, head, legs and feet (both rigs rest upright there), and for the arms the shortest-arc rotation taking
the R15 rest arm (straight down) onto the Mixamo rest arm (a T-pose arm out to the side). The LowerTorso also takes
the hips' translation since rest, scaled from Mixamo hip height to the R15 hip height (2 studs)."""

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r15_body as B  # noqa: E402

# Blender (x, y, z), Z up, facing -Y  ->  Roblox (x right, y up, z back): character right is Blender -X.
C = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
R15_HIP_HEIGHT = 2.0

PARENT = {
    "LowerTorso": None, "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
}
SOURCE = {
    "LowerTorso": "Hips", "UpperTorso": "Spine2", "Head": "Head",
    "RightUpperArm": "RightArm", "RightLowerArm": "RightForeArm", "RightHand": "RightHand",
    "LeftUpperArm": "LeftArm", "LeftLowerArm": "LeftForeArm", "LeftHand": "LeftHand",
    "RightUpperLeg": "RightUpLeg", "RightLowerLeg": "RightLeg", "RightFoot": "RightFoot",
    "LeftUpperLeg": "LeftUpLeg", "LeftLowerLeg": "LeftLeg", "LeftFoot": "LeftFoot",
}
ARM_PARTS = {p for p in SOURCE if "Arm" in p or "Hand" in p}
# The next joint down each arm bone (the hand has none extracted: it continues its forearm's direction).
ARM_CHILD = {"RightArm": "RightForeArm", "RightForeArm": "RightHand", "RightHand": None, "LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand", "LeftHand": None}
ARM_PARENT = {"RightHand": "RightForeArm", "LeftHand": "LeftForeArm"}
# Torso and leg parts: (from joint, to joint, the R15 rest axis that segment runs along).
BODY_AXIS = {
    "LowerTorso": ("Hips", "Spine", (0.0, 1.0, 0.0)),
    "UpperTorso": ("Spine1", "Neck", (0.0, 1.0, 0.0)),
    "Head": ("Neck", "Head", (0.0, 1.0, 0.0)),
    "RightUpperLeg": ("RightUpLeg", "RightLeg", (0.0, -1.0, 0.0)),
    "RightLowerLeg": ("RightLeg", "RightFoot", (0.0, -1.0, 0.0)),
    "LeftUpperLeg": ("LeftUpLeg", "LeftLeg", (0.0, -1.0, 0.0)),
    "LeftLowerLeg": ("LeftLeg", "LeftFoot", (0.0, -1.0, 0.0)),
}


def rot_pos(m):
    m = np.array(m, float)
    r = m[:3, :3]
    r = r / np.linalg.norm(r, axis=0)  # drop the FBX armature scale
    u, _, vt = np.linalg.svd(r)
    r = u @ vt
    return C @ r @ C.T, C @ m[:3, 3]


def shortest_arc(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if c < -0.999999:
        return B.axis_angle(np.array([0.0, 0.0, 1.0]), 180.0)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1.0 + c)


def untwist_legs(poses):
    """Turn each leg about its hip-to-ankle line until the knee hinge faces the pelvis's forward (owner 2026-10-13:
    the legs 'rotate 90 degrees' whenever the body moves). The rig's leg IK could settle a thigh twisted ~90 degrees
    about its own axis; a square R15 leg hides that standing still, and every blend to another clip unwound it on
    screen. The turn keeps the hip, knee plane shape and ankle exactly; the foot keeps its world orientation."""
    out = []
    prev = {}
    for values in poses:
        mats = B.pose_mats(values)
        fr = B.fk(mats)
        pel = fr["LowerTorso"][0]
        new = dict(values)
        for s in ("Left", "Right"):
            ru, hip = fr[f"{s}UpperLeg"]
            rl = fr[f"{s}LowerLeg"][0]
            rf, ankle = fr[f"{s}Foot"]
            axis = ankle - hip
            if np.linalg.norm(axis) < 1e-6:
                continue
            axis = axis / np.linalg.norm(axis)
            a = ru[:, 0] - (ru[:, 0] @ axis) * axis
            b = pel[:, 0] - (pel[:, 0] @ axis) * axis
            if np.linalg.norm(a) < 1e-6 or np.linalg.norm(b) < 1e-6:
                continue
            phi = math.degrees(math.atan2(float(np.cross(a, b) @ axis), float(a @ b)))
            if abs(phi) < 0.5:
                continue
            turn = B.axis_angle(axis, phi)
            nu, nl = turn @ ru, turn @ rl
            for part, local in ((f"{s}UpperLeg", pel.T @ nu), (f"{s}LowerLeg", nu.T @ nl), (f"{s}Foot", nl.T @ rf)):
                v = list(values.get(part, (0, 0, 0)))
                ang = B.euler_of(local, prev.get(part))
                prev[part] = ang
                new[part] = (float(ang[0]), float(ang[1]), float(ang[2]), *[float(x) for x in v[3:6]])
        out.append(new)
    return out


def retarget(dump, hip_scale=None, rig="mixamo"):
    rest = {k: rot_pos(v) for k, v in dump["rest"].items()}
    align = {}
    for part, bone in SOURCE.items():
        if part in ARM_PARTS and rig == "mixamo":
            # The R15 arm hangs along -Y; the source arm's rest direction is taken from its JOINT POSITIONS (this
            # joint to the next), not the bone's local +Y: some Mixamo exports (X Bot, 2026-10-09) do not orient
            # bones along their length, and the +Y assumption folded the arms across the chest.
            child = ARM_CHILD[bone]
            d = rest[child][1] - rest[bone][1] if child else rest[bone][1] - rest[ARM_PARENT[bone]][1]
            align[part] = shortest_arc(np.array([0.0, -1.0, 0.0]), d)
        elif part in BODY_AXIS and rig == "mixamo":
            # Torso and legs: the same joint-position rest direction (X Bot's rest spine leans back ~6 deg, which an
            # identity alignment turned into a 6 deg forward lean on every clip). Feet keep the identity.
            a_bone, b_bone, axis = BODY_AXIS[part]
            align[part] = shortest_arc(np.array(axis), rest[b_bone][1] - rest[a_bone][1])
        else:
            align[part] = np.eye(3)
    hips0 = rest["Hips"][1]
    foot_y = min(rest["LeftFoot"][1][1], rest["RightFoot"][1][1])
    if rig == "r15":  # the LUCKBOUND control rig is built in studs on the exact R15 rest skeleton
        hip_scale = 1.0
    scale = hip_scale or R15_HIP_HEIGHT / max(1e-6, hips0[1] - foot_y)
    out, prev = [], {}
    for fr in dump["frames"]:
        world = {}
        for part, bone in SOURCE.items():
            m, _ = rot_pos(fr[bone])
            world[part] = m @ rest[bone][0].T @ align[part]
        pose = {}
        for part in SOURCE:
            par = PARENT[part]
            local = world[part] if par is None else world[par].T @ world[part]
            e = B.euler_of(local, prev.get(part))
            prev[part] = e
            t = (rot_pos(fr["Hips"])[1] - hips0) * scale if part == "LowerTorso" else np.zeros(3)
            pose[part] = (e[0], e[1], e[2], float(t[0]), float(t[1]), float(t[2]))
        out.append(pose)
    return out, scale


def exact_join_keys(poses, length, joins):
    """Preserve solved source frames and hard local-pose joins before XML serialization (opt in only)."""
    keys = [dict(t=i / max(1, len(poses) - 1) * length, pose=dict(p)) for i, p in enumerate(poses)]
    for seconds in joins.get("retain_times", []):
        if seconds < -1e-6 or seconds > length + 1e-6:
            raise ValueError(f"Retained join time {seconds} is outside clip length {length}")
        if any(abs(k["t"] - seconds) < 1e-10 for k in keys):
            continue
        right = next(i for i, k in enumerate(keys) if k["t"] > seconds)
        a, b = keys[right - 1], keys[right]
        u = (seconds - a["t"]) / (b["t"] - a["t"])
        am, bm = B.pose_mats(a["pose"]), B.pose_mats(b["pose"])
        values = {}
        for part in am:
            r = B.mat_of(B.slerp(B.quat_of(am[part][0]), B.quat_of(bm[part][0]), u))
            t = am[part][1] + (bm[part][1] - am[part][1]) * u
            e = B.euler_of(r, a["pose"][part][:3])
            values[part] = (*e, *[float(x) for x in t])
        keys.append(dict(t=seconds, pose=values))
        keys.sort(key=lambda k: k["t"])
    for endpoint, anchor in joins.get("poses", {}).items():
        if endpoint not in ("start", "end"):
            raise ValueError(f"Unsupported exact join endpoint {endpoint}")
        key = keys[0 if endpoint == "start" else -1]
        for part, (rotation, translation) in anchor.items():
            e = B.euler_of(np.asarray(rotation, float), key["pose"][part][:3])
            key["pose"][part] = (*e, *[float(x) for x in translation])
        # Opt-in easing (joins["ease"] keys): the solved frames next to a pinned join blend smoothly into it, so the
        # last solved frame does not snap onto the baked pose (a 25-35 deg arm pop otherwise).
        ease = int(joins.get("ease", 0))
        for j in range(1, min(ease, len(keys) - 2) + 1):
            k = keys[j if endpoint == "start" else -1 - j]
            u = 1.0 - j / (ease + 1)
            u = u * u * (3 - 2 * u)
            mats = B.pose_mats(k["pose"])
            for part, (rotation, translation) in anchor.items():
                if part not in mats:
                    continue
                r = B.mat_of(B.slerp(B.quat_of(mats[part][0]), B.quat_of(np.asarray(rotation, float)), u))
                t = mats[part][1] + (np.asarray(translation, float) - mats[part][1]) * u
                k["pose"][part] = (*B.euler_of(r, k["pose"][part][:3]), *[float(x) for x in t])
    for key in keys:
        key["t"] /= length
    return keys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--name", required=True)
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--mask", default="full")
    ap.add_argument("--trim", default=None, help="first,last source frame to keep")
    ap.add_argument("--speed", type=float, default=1.0, help="playback rate multiplier (>1 faster)")
    ap.add_argument("--hip-scale", type=float, default=None)
    ap.add_argument("--rig", default="mixamo", choices=("mixamo", "r15"))
    ap.add_argument("--grip", default=None, help="the right-hand weapon's Grip.Rotation x,y,z (its roll becomes free)")
    ap.add_argument("--locked", default=None, help="frame indices where the authored roll is kept (edge leading)")
    ap.add_argument("--fixed", default=None, help="'all' or frame indices where the roll may not change at all")
    ap.add_argument("--anchors", default=None, help="JSON {frame: arms} poses the solved arms must meet")
    ap.add_argument("--arms-out", default=None, help="write the solved arm rotations per frame (JSON)")
    ap.add_argument("--hands", default=None, help="two-handed: JSON per frame {R, Right, Left} (weapon rotation, grip points)")
    ap.add_argument("--roll-mode", default="near", choices=("near", "free"), help="free: any roll (the tuning pass)")
    ap.add_argument("--arm-continuity", action="store_true", help="opt in to actual local-joint continuity; retain selected anatomical candidates")
    ap.add_argument("--joint-step-limit", type=float, default=25.0, help="opt-in continuity limit in degrees per source frame")
    ap.add_argument("--exact-joins", help="opt-in JSON full local-pose endpoint constraints and retained baked transition times")
    a = ap.parse_args(argv)
    with open(a.src, encoding="utf-8") as fh:
        dump = json.load(fh)
    if a.trim:
        f0, f1 = (int(x) for x in a.trim.split(","))
        dump["frames"] = dump["frames"][f0 : f1 + 1]
    poses, scale = retarget(dump, a.hip_scale, a.rig)
    if a.rig == "r15":  # keyframed rig: keep the authored hands, choose the arms anatomically (tools/arm_model.py)
        import arm_model

        weapon = None
        if a.grip:
            import grip_fk

            r_rel = grip_fk.RA_NP @ B.euler(*(float(x) for x in a.grip.split(",")))
            locked = {int(x) for x in a.locked.split(",") if x} if a.locked else set()
            weapon = dict(r_rel=r_rel, locked=locked, roll_mode=a.roll_mode, fixed=True if a.fixed == "all" else {int(x) for x in (a.fixed or "").split(",") if x})
            if a.anchors:
                with open(a.anchors, encoding="utf-8") as fh:
                    weapon["anchors"] = {int(k): v for k, v in json.load(fh).items()}
            if a.hands:  # two-handed: per-frame weapon rotation + each hand's grip point; the left hold is the right's half turn
                with open(a.hands, encoding="utf-8") as fh:
                    weapon["hands"] = json.load(fh)
                weapon["rel"] = {"Right": r_rel, "Left": r_rel @ B.ry(180.0)}
        poses = untwist_legs(poses)
        poses, report, arms = arm_model.solve(poses, a.loop, weapon, joint_continuity=a.arm_continuity, joint_step_limit=a.joint_step_limit)
        if a.arms_out:
            with open(a.arms_out, "w", encoding="utf-8") as fh:
                json.dump(arms, fh)
        print(f"arm_model worst (pronation p, shoulder twist sh, wrist flex fl / dev dv): {report}")
    if a.loop:
        poses[-1] = poses[0]
    n = len(poses)
    length = (n - 1) / dump["fps"] / a.speed
    clip = dict(
        keys=[dict(t=i / (n - 1), pose=p) for i, p in enumerate(poses)],
        length=length, loop=a.loop, mask=a.mask, free_root=True,
    )
    if a.exact_joins:
        with open(a.exact_joins, encoding="utf-8") as fh:
            clip["keys"] = exact_join_keys(poses, length, json.load(fh))
        clip["preserve_keys"] = True
    import gen_player_anims as G

    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(G.build(a.name, clip))
    print(f"mocap_retarget: {n} frames, {length:.2f}s, hip scale {scale:.2f} -> {a.out}")


if __name__ == "__main__":
    main()
