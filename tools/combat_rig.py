"""Blender-rig animation pipeline, host side (option 2: keyframed on an R15 control rig, no solver).

    python tools/combat_rig.py build     # rig geometry + authored keys -> scratch JSON, then Blender builds the .blend
    python tools/combat_rig.py export    # Blender dumps every action of the .blend, retarget -> .rbxmx clips

The rig (tools/combat_rig_blender.py) is the exact R15 skeleton (r15_body.py) with IK arms and legs, elbow / knee
pole targets, and a WEAPON control the right hand is parented to at the real grip (grip_fk.py), so the hilt cannot
leave the hand. Keys here are authored in character space (x right, y up, forward -z, origin the Root joint); the
owner then adjusts them in Blender's viewport and re-exports. Timing follows the Elden Ring frame-data table
(docs/design/combat_motion/), not the old fixture timelines.

Weapon keys give the grip point and the blade direction; the EDGE axis is derived: inside a strike segment it is
the tip's direction of travel (the sharp edge leads by construction), elsewhere it is interpolated between keyed
edges. Strike segments are sampled every frame; body keys are sparse and eased in Blender."""

import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import grip_fk  # noqa: E402
import r15_body as B  # noqa: E402

BLEND = os.path.join(ROOT, "assets", "source", "animation", "combat_rig_sword.blend")
WORK = os.path.join(os.environ.get("TEMP", "/tmp"), "luckbound_combat_rig")
FPS = 30
PY = sys.executable

# Sword fixture (Content/Weapons/Sword.luau, grip ONE) and its model parts (size, offset), weapon-local.
SWORD_GRIP = dict(rot=(-15, 90, 0), g=(0, 0, 0))  # natural hammer grip: edges in line with the knuckles
SWORD_PARTS = [((0.35, 1.6, 0.35), (0, 0, 0)), ((1.5, 0.25, 0.4), (0, 0.9, 0)), ((0.4, 4.0, 0.12), (0, 3.0, 0))]
BLADE_TIP = 5.0


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def slerp_dir(a, b, u):
    a, b = unit(a), unit(b)
    d = max(-1.0, min(1.0, float(a @ b)))
    w = math.acos(d)
    if w < 1e-6:
        return a
    return unit((math.sin((1 - u) * w) * a + math.sin(u * w) * b) / math.sin(w))


def catmull(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3)


def ease(kind, u):
    if kind == "in":  # accelerate (a strike gathering speed)
        return u * u
    if kind == "out":  # decelerate (follow-through bleeding off)
        return 1 - (1 - u) ** 2
    if kind == "inout":
        return u * u * (3 - 2 * u)
    if kind == "strike":  # trapezoid speed: accelerate (first 35%), full speed through contact, decelerate (last 35%)
        a, d = 0.35, 0.35
        v = 1.0 / (1.0 - a / 2 - d / 2)
        if u < a:
            return 0.5 * v * u * u / a
        if u <= 1 - d:
            return 0.5 * v * a + v * (u - a)
        return 1.0 - 0.5 * v * (1 - u) ** 2 / d
    return u


R_REL = grip_fk.RA_NP @ B.euler(*SWORD_GRIP["rot"])
SHOULDER_R = np.array(B.fk({})["RightUpperArm"][1], float)


def weapon_frame(blade, edge_hint, prev_edge=None, grip=None):
    """A double-edged blade can lead with either edge: of the two signs, take the one whose implied hand points
    its wrist toward the shoulder (the natural hold); fall back to continuity when that is ambiguous."""
    y = unit(blade)
    x = np.asarray(edge_hint, float) - (np.asarray(edge_hint, float) @ y) * y
    x = unit(x)
    r = np.column_stack([x, y, np.cross(x, y)])
    if grip is not None and prev_edge is None:
        hand_up = (r @ R_REL.T)[:, 1]
        pull = float(hand_up @ unit(SHOULDER_R - np.asarray(grip, float)))
        if abs(pull) > 0.15:
            return r if pull > 0 else np.column_stack([-x, y, np.cross(-x, y)])
    if prev_edge is not None and x @ prev_edge < 0:
        x = -x
    return np.column_stack([x, y, np.cross(x, y)])


def quat_slerp(ra, rb, u):
    qa, qb = B.quat_of(ra), B.quat_of(rb)
    if float(qa @ qb) < 0:
        qb = -qb
    d = min(1.0, float(qa @ qb))
    w = math.acos(d)
    q = qa if w < 1e-6 else (math.sin((1 - u) * w) * qa + math.sin(u * w) * qb) / math.sin(w)
    q = q / np.linalg.norm(q)
    w_, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w_), 2 * (x * z + y * w_)],
        [2 * (x * y + z * w_), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w_)],
        [2 * (x * z - y * w_), 2 * (y * z + x * w_), 1 - 2 * (x * x + y * y)],
    ])


def nearest_sign(r, ref):
    """r or r turned over about its blade (the other edge leading): whichever is the smaller turn from ref."""
    flip = np.column_stack([-r[:, 0], r[:, 1], -r[:, 2]])
    return r if B.angle_of(ref.T @ r) <= B.angle_of(ref.T @ flip) else flip


def weapon_track(keys, length):
    """keys: [dict(t, grip, blade, edge=None, seg='inout'|'strike'|'in'|'out')] -> per-frame [(R, grip)].
    `seg` is the easing of the segment that ENDS at this key. Whole orientations are slerped between keys (the hand
    never turns the sword over); a 'strike' segment takes its edge from the tip's travel, so the edge leads."""
    n = round(length * FPS) + 1
    grips = [np.array(k["grip"], float) for k in keys]
    out = []
    seg_start = None  # orientation at the start of the current segment
    prev = None
    cur = -1
    for f in range(n):
        t = f / FPS
        i = max(j for j in range(len(keys) - 1) if keys[j]["t"] <= t + 1e-9) if t < keys[-1]["t"] else len(keys) - 2
        k0, k1 = keys[i], keys[i + 1]
        u = min(1.0, max(0.0, (t - k0["t"]) / (k1["t"] - k0["t"])))
        kind = k1.get("seg", "inout")
        e = ease(kind, u)

        def grip_at(ee):
            return catmull(grips[max(i - 1, 0)], grips[i], grips[i + 1], grips[min(i + 2, len(keys) - 1)], ee)

        g = grip_at(e)
        if i != cur:  # entering a new segment: it starts from where the weapon actually is
            cur = i
            seg_start = prev if prev is not None else weapon_frame(k0["blade"], k0["edge"], None, grips[i])
        if kind == "strike":
            path = [k0] + list(k1.get("via", ())) + [k1]
            span = k1["t"] - k0["t"]
            ea, eb = ease("strike", max(0.0, u - 0.5 / FPS / span)), ease("strike", min(1.0, u + 0.5 / FPS / span))
            g, blade = strike_point(path, e)
            vel = sum(strike_point(path, eb)) - sum(strike_point(path, ea))  # (grip + tip) travel ~ the cutting band
            vel = strike_tip(path, eb) - strike_tip(path, ea)
            r = weapon_frame(blade, vel)
            r = nearest_sign(r, prev if prev is not None else seg_start)
        else:
            if k1.get("edge") is not None:
                end = weapon_frame(k1["blade"], k1["edge"], None, grips[i + 1])
            else:  # hold the roll: turn the segment's start orientation onto the new blade direction
                end = shortest_arc_m(seg_start[:, 1], unit(k1["blade"])) @ seg_start
            end = nearest_sign(end, seg_start) if k1.get("edge") is None else end
            r = quat_slerp(seg_start, end, e)
        prev = r
        out.append((r, g))
    return out


def strike_point(path, s):
    """(grip, blade direction) at fraction s of a strike path [key, via..., key], parametrised by the blade's
    turning angle so the swing turns at an even rate (the easing then shapes speed, not the key spacing)."""
    dirs = [unit(k["blade"]) for k in path]
    grips = [np.array(k["grip"], float) for k in path]
    ang = [0.0]
    for a, b in zip(dirs, dirs[1:]):
        ang.append(ang[-1] + math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b))))) + 1e-6)
    target = s * ang[-1]
    j = max(i for i in range(len(ang) - 1) if ang[i] <= target + 1e-9) if s < 1 else len(ang) - 2
    v = (target - ang[j]) / (ang[j + 1] - ang[j])
    g = catmull(grips[max(j - 1, 0)], grips[j], grips[j + 1], grips[min(j + 2, len(grips) - 1)], v)
    return g, slerp_dir(dirs[j], dirs[j + 1], v)


def strike_tip(path, s):
    g, d = strike_point(path, s)
    return g + BLADE_TIP * d


def shortest_arc_m(a, b):
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.999999:
        return B.axis_angle(np.array([1.0, 0.0, 0.0]), 180.0)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1.0 + c)


def body_track(keys, length):
    """keys: [dict(t, hips=(yaw,pitch,roll), hip_t=(x,y,z), torso=(yaw,pitch,roll), head=..., lhand=(x,y,z))]."""
    return [dict(k) for k in keys]


# === the authored clips ======================================================================================
# Character space; forward is -z; yaw positive turns LEFT (Roblox Y rotation). Elden Ring straight sword R1:
# hit at 0.43 s, active to 0.53, next attack from 0.57-0.63, free to move at 0.93-0.97 (frame-data table).

IDLE_GRIP = (1.05, 0.55, -0.75)
IDLE_BLADE = (-0.15, 0.45, -1.0)
IDLE_EDGE = (0.0, 1.0, 0.0)  # edges toward head and feet


def sword_idle():
    length = 2.0
    w = [
        dict(t=0.0, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE),
        dict(t=1.0, grip=(1.05, 0.51, -0.76), blade=(-0.15, 0.42, -1.0), edge=IDLE_EDGE),
        dict(t=2.0, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE),
    ]
    b = [
        dict(t=0.0, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(-4, -3, 0), head=(4, 2, 0), lhand=(-0.95, 0.35, -0.35)),
        dict(t=1.0, hips=(0, 0, 0), hip_t=(0, -0.03, 0), torso=(-4, -4.5, 0), head=(4, 3, 0), lhand=(-0.95, 0.32, -0.36)),
        dict(t=2.0, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(-4, -3, 0), head=(4, 2, 0), lhand=(-0.95, 0.35, -0.35)),
    ]
    return dict(name="STANCE_ONEHAND_IDLE", length=length, loop=True, mask="carry", weapon=weapon_track(w, length), body=b)


def sword_l1():
    """Diagonal down-cut, upper right to lower left. Wind-up 0-0.33 (hips and torso coil right, blade over the
    right shoulder), hang 0.33-0.38, strike 0.38-0.56 (contact 0.43-0.53), follow-through to 0.68, recover to 1.0."""
    length = 1.0
    w = [
        dict(t=0.0, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE),
        dict(t=0.33, grip=(1.15, 2.3, 0.1), blade=(-0.3, 0.6, 0.75), edge=(-0.4, -0.3, -1.0)),
        dict(t=0.36, grip=(1.12, 2.33, 0.14), blade=(-0.28, 0.62, 0.74), edge=(-0.4, -0.3, -1.0)),
        dict(
            t=0.58,
            grip=(0.2, 0.55, -1.55),
            blade=(-0.5, -0.5, -0.8),
            seg="strike",
            via=[
                dict(grip=(1.0, 2.0, -0.6), blade=(-0.2, 0.9, -0.45)),  # over the top, edge driving forward
                dict(grip=(0.55, 1.45, -1.35), blade=(-0.3, 0.35, -1.0)),  # contact line: shoulder height, in front
                dict(grip=(0.25, 0.9, -1.5), blade=(-0.5, -0.15, -0.95)),
            ],
        ),
        dict(t=0.7, grip=(0.12, 0.5, -1.5), blade=(-0.55, -0.48, -0.75), edge=None, seg="out"),
        dict(t=0.84, grip=(0.65, 0.55, -1.45), blade=(-0.35, 0.05, -1.0), edge=None),  # recovery arcs out in front
        dict(t=1.0, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE),
    ]
    b = [
        dict(t=0.0, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(-4, -3, 0), head=(4, 2, 0), lhand=(-0.95, 0.35, -0.35)),
        dict(t=0.33, hips=(-15, 0, 0), hip_t=(0.08, -0.05, 0.1), torso=(-20, 4, -3), head=(32, 0, 0), lhand=(-0.85, 0.6, -0.75)),
        dict(t=0.38, hips=(-16, 0, 0), hip_t=(0.08, -0.06, 0.1), torso=(-21, 4, -3), head=(34, 0, 0), lhand=(-0.85, 0.6, -0.75)),
        dict(t=0.5, hips=(9, -4, 0), hip_t=(-0.05, -0.15, -0.2), torso=(14, -8, 2), head=(-21, 6, 0), lhand=(-1.0, 0.5, -0.1)),
        dict(t=0.62, hips=(18, -6, 0), hip_t=(-0.12, -0.18, -0.28), torso=(20, -10, 3), head=(-36, 8, 0), lhand=(-1.0, 0.45, 0.15)),
        dict(t=0.75, hips=(15, -4, 0), hip_t=(-0.1, -0.12, -0.22), torso=(17, -7, 2), head=(-31, 5, 0), lhand=(-1.0, 0.4, 0.0)),
        dict(t=1.0, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(-4, -3, 0), head=(4, 2, 0), lhand=(-0.95, 0.35, -0.35)),
    ]
    return dict(name="STANCE_ATK_SWEEP_L1", length=length, loop=False, mask="full", weapon=weapon_track(w, length), body=b)


CLIPS = [sword_idle, sword_l1]


def setup():
    rest = B.fk({})
    joints = {p: [float(x) for x in rest[p][1]] for p in rest}
    r_rel = R_REL
    gfw = [float(x) for x in B.BODY_EXACT["grip_from_wrist"]]
    clips = []
    for fn in CLIPS:
        c = fn()
        c["weapon"] = [dict(r=r.tolist(), p=[float(x) for x in g]) for r, g in c["weapon"]]
        clips.append(c)
    return dict(
        fps=FPS, joints=joints, grip_from_wrist=gfw, r_rel=r_rel.tolist(), g=list(SWORD_GRIP["g"]),
        parts=SWORD_PARTS, clips=clips, blend=BLEND, work=WORK,
        boxes={p: dict(size=[float(x) for x in s], centre=[float(x) for x in c]) for p, (s, c) in B.PART_BOX.items()},
    )


def blender(script, *args):
    cmd = [PY, os.path.join(HERE, "run_blender.py"), "-b", "--factory-startup", "--python", os.path.join(HERE, script), "--", *args]
    return subprocess.run(cmd, cwd=ROOT).returncode


def main():
    os.makedirs(WORK, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "build":
        path = os.path.join(WORK, "rig_setup.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(setup(), fh)
        os.makedirs(os.path.dirname(BLEND), exist_ok=True)
        sys.exit(blender("combat_rig_blender.py", "build", path))
    if mode == "export":
        rc = blender("combat_rig_blender.py", "export", BLEND, WORK)
        if rc:
            sys.exit(rc)
        import mocap_retarget

        out_dir = os.path.join(WORK, "clips")
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(WORK, "actions.json"), encoding="utf-8") as fh:
            actions = json.load(fh)
        for a in actions:
            args = [a["dump"], os.path.join(out_dir, f"{a['name']}.rbxmx"), "--name", a["name"], "--rig", "r15", "--mask", a["mask"]]
            if a["loop"]:
                args.append("--loop")
            mocap_retarget.main(args)


if __name__ == "__main__":
    main()
