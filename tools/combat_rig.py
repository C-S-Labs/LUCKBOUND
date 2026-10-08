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
SWORD_PARTS = [((0.35, 1.1, 0.35), (0, 0, 0)), ((0.3, 0.26, 0.3), (0, 0.66, 0)), ((1.5, 0.25, 0.4), (0, 0.9, 0)), ((0.4, 4.0, 0.12), (0, 3.0, 0))]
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
    if kind == "strike":  # trapezoid speed: snap up to speed (first 22%), full speed through contact, long bleed-off (last 50%)
        a, d = 0.22, 0.5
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


LOCKED = {}  # clip name -> frames inside a strike segment (the edge must lead there); filled by weapon_track


def strike_frames(keys, length):
    n = round(length * FPS) + 1
    out = []
    for f in range(n):
        t = f / FPS
        for k0, k1 in zip(keys, keys[1:]):
            if k1.get("seg") == "strike" and k0["t"] <= t <= k1["t"]:
                out.append(f)
                break
    return out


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
            if prev is not None:
                seg_start = prev
            elif k0.get("r") is not None:  # a chained attack starts exactly where its predecessor was
                seg_start = np.array(k0["r"], float)
            else:
                seg_start = weapon_frame(k0["blade"], k0["edge"], None, grips[i])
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
                end = nearest_sign(weapon_frame(k1["blade"], k1["edge"]), seg_start)  # never turned over in the hand
            else:  # hold the roll: turn the segment's start orientation onto the new blade direction
                end = shortest_arc_m(seg_start[:, 1], unit(k1["blade"])) @ seg_start
            end = nearest_sign(end, seg_start) if not k1.get("exact") else weapon_frame(k1["blade"], k1["edge"], None, grips[i + 1])
            if k1.get("roll"):
                end = end @ B.ry(k1["roll"])  # the keyed wrist hold
            r = quat_slerp(seg_start, end, e)
        prev = r
        out.append((r, g, kind == "strike"))
    # Smooth the edge axis through strikes: where the path's segments meet, the travel direction kinks and the hand
    # would snap over for one frame. Two passes of a 3-frame average, re-orthogonalised to the blade.
    for _ in range(2):
        sm = []
        for i, (r, g, st) in enumerate(out):
            if not st or i == 0 or i == len(out) - 1:
                sm.append((r, g, st))
                continue
            x = sum(nearest_sign(out[j][0], r)[:, 0] for j in (i - 1, i, i + 1))
            sm.append((weapon_frame(r[:, 1], x), g, st))
        out = sm
    return [(r, g) for r, g, _ in out]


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


REACH_MIN, REACH_MAX = 0.9, 1.72  # shoulder joint to grip point, studs (the R15 arm reaches ~1.85)


def body_yaw(body, t):
    """Total hips + torso yaw (degrees) and pelvis offset at time t, linearly between body keys."""
    ks = sorted(body, key=lambda k: k["t"])
    for a, b in zip(ks, ks[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / max(1e-9, b["t"] - a["t"])
            ya, yb = a["hips"][0] + a["torso"][0], b["hips"][0] + b["torso"][0]
            ha, hb = np.array(a["hip_t"], float), np.array(b["hip_t"], float)
            return ya + (yb - ya) * u, ha + (hb - ha) * u
    k = ks[-1] if t > ks[-1]["t"] else ks[0]
    return k["hips"][0] + k["torso"][0], np.array(k["hip_t"], float)


HOLD_MIN, HOLD_MAX = 70.0, 125.0  # blade-to-forearm angle a hammer grip can hold (wrist deviation range)


def hold_rule(key, t, body):
    """A hammer grip holds the blade roughly at right angles to the forearm (70-125 degrees with wrist deviation).
    The authored hand position is kept (it places the arc) and the blade is tilted, least first, into that range.
    The forearm is approximated by the line from the (turned) shoulder to the grip. Keys with `free` are left alone."""
    if key.get("free") or key.get("r") is not None:
        return key
    yaw, hip_t = body_yaw(body, t)
    sh = B.ry(yaw) @ SHOULDER_R + hip_t
    g = np.array(key["grip"], float)
    v = g - sh
    reach = float(np.linalg.norm(v))
    out = dict(key)
    if reach > REACH_MAX:
        g = sh + v / reach * REACH_MAX
        out["grip"] = tuple(g)
    u = unit(v)
    bl = unit(key["blade"])
    ang = math.degrees(math.acos(max(-1.0, min(1.0, float(u @ bl)))))
    target = min(max(ang, HOLD_MIN), HOLD_MAX)
    if abs(target - ang) > 1e-3:
        axis = np.cross(u, bl)
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(u, [0.0, 0.0, 1.0])
        out["blade"] = tuple(B.axis_angle(unit(axis), target - ang) @ bl)
    return out


def held(keys, body):
    """Apply the hold rule to every weapon key and strike via point."""
    out = []
    for k in keys:
        k2 = hold_rule(k, k["t"], body)
        if k.get("via"):
            n = len(k["via"]) + 1
            t0 = out[-1]["t"] if out else 0.0
            k2 = dict(k2, via=[hold_rule(v, t0 + (k["t"] - t0) * (i + 1) / n, body) for i, v in enumerate(k["via"])])
        out.append(k2)
    return out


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
    return dict(name="STANCE_ONEHAND_IDLE", length=length, loop=True, mask="carry", weapon=weapon_track(rolled("STANCE_ONEHAND_IDLE", held(w, b)), length), body=b, locked=strike_frames(w, length))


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
    step = STEPS["SWEEP_L1"]
    feet = feet_track(length, step, [("R", 0.36, 0.5, (0.5, -1.55), 0.3), ("L", 0.66, 0.82, (-0.5, -1.0), 0.22), ("R", 0.84, 0.96, (0.5, -1.0), 0.16)])
    return dict(name="STANCE_ATK_SWEEP_L1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=feet)


KEY_ROLLS_PATH = os.path.join(ROOT, "assets", "source", "animation", "rig_key_rolls.json")
try:
    with open(KEY_ROLLS_PATH, encoding="utf-8") as _fh:
        KEY_ROLLS = json.load(_fh)
except OSError:
    KEY_ROLLS = {}
ROLL_KEYS = {}  # clip name -> times of the keys a roll may be set on (filled by rolled())


def rolled(name, keys):
    """Attach each key's wrist roll (degrees about the blade, from rig_key_rolls.json) to the non-strike keys that
    are not pinned (chain start, idle return). The roll is a deliberate, keyed hold; tune finds it once."""
    out, times = [], []
    for k in keys:
        if k.get("seg") != "strike" and not k.get("exact") and k.get("r") is None:
            times.append(k["t"])
            k = dict(k, roll=KEY_ROLLS.get(name, {}).get(f"{k['t']:.3f}", 0.0))
        out.append(k)
    ROLL_KEYS[name] = times
    return out


REST_FEET = {"L": tuple(float(x) for x in B.fk({})["LeftFoot"][1]), "R": tuple(float(x) for x in B.fk({})["RightFoot"][1])}


def disp_at(t, step):
    """Forward root travel (studs) by time t of the attack's locomotion step (start, seconds, distance): linear, as
    CombatCore's Movement.Step drives it (StepSpeed = distance / seconds from StepStartAt)."""
    s0, dur, dist = step
    return dist * min(1.0, max(0.0, (t - s0) / dur))


def feet_track(length, step, steps, start=None):
    """Per-frame ankle targets in character space. The world frame is the character frame at t = 0; the root travels
    forward (-z) by disp_at(t), so a planted foot's character z grows by exactly that and never slides in the world.
    steps: [(foot 'L'|'R', t_lift, t_land, (x, z) world landing, lift height)]; between lift and land the foot travels
    on an eased path and arcs up by the lift height."""
    n = round(length * FPS) + 1
    start = start or REST_FEET
    out = []
    for f in range(n):
        t = f / FPS
        frame = {}
        for foot in ("L", "R"):
            pos = np.array(start[foot], float)
            for ft, t0, t1, land, lift in sorted((x for x in steps if x[0] == foot), key=lambda x: x[1]):
                target = np.array([land[0], pos[1], land[1]], float)
                if t <= t0:
                    break
                if t >= t1:
                    pos = target
                    continue
                u = (t - t0) / (t1 - t0)
                e = u * u * (3 - 2 * u)
                pos = pos + (target - pos) * e + np.array([0.0, lift * math.sin(math.pi * u), 0.0])
                break
            frame[foot] = (float(pos[0]), float(pos[1]), float(pos[2] + disp_at(t, step)))
        out.append(frame)
    return out


def chain_start(fn, t):
    """(weapon key, body key, feet) of clip `fn` at time t, as the t=0 state of the attack it chains into."""
    c = fn()
    f = round(t * FPS)
    r, g = c["weapon"][f]
    body = [k for k in c["body"] if abs(k["t"] - t) < 1e-6]
    if not body:
        raise ValueError(f"{c['name']} needs a body key at {t} to chain from")
    feet = c["feet"][f] if c.get("feet") else None
    return dict(t=0.0, grip=tuple(g), blade=tuple(r[:, 1]), edge=tuple(r[:, 0]), r=r), dict(body[0], t=0.0), feet


# Locomotion step per attack (start, seconds, distance): the clip's footwork and Sword.luau's Movement agree on these.
STEPS = {"SWEEP_L1": (0.38, 0.14, 1.0), "SWEEP_L2": (0.22, 0.14, 0.8), "SWEEP_L3": (0.36, 0.16, 1.2), "SWEEP_H1": (0.62, 0.16, 0.9)}

IDLE_BODY = dict(hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(-4, -3, 0), head=(4, 2, 0), lhand=(-0.95, 0.35, -0.35))


def idle_key(t, **w):
    return dict(t=t, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE, exact=True, free=True, **w)


def sword_l2():
    """Backhand cut, left to right, rising to shoulder height, from L1's low-left finish (chained at L1's 0.62).
    Elden Ring straight sword R1 2: hit ~0.43, next attack ~0.60, free ~0.93."""
    length = 0.95
    w0, b0, f0 = chain_start(sword_l1, 0.62)
    w = [
        w0,
        dict(t=0.2, grip=(-0.45, 1.05, -0.95), blade=(-0.9, 0.25, 0.35), edge=(0.0, 0.0, -1.0)),
        dict(
            t=0.5,
            grip=(1.2, 1.5, -0.6),
            blade=(0.95, 0.3, 0.1),
            seg="strike",
            via=[
                dict(grip=(-0.15, 1.25, -1.35), blade=(-0.45, 0.15, -1.0)),
                dict(grip=(0.5, 1.35, -1.45), blade=(0.3, 0.15, -1.0)),  # contact: in front, chest height
            ],
        ),
        dict(t=0.6, grip=(1.32, 1.55, -0.35), blade=(0.85, 0.38, 0.35), edge=None, seg="out"),
        dict(t=0.78, grip=(1.2, 0.9, -1.0), blade=(0.2, 0.3, -1.0), edge=None),
        idle_key(0.95),
    ]
    b = [
        b0,
        dict(t=0.2, hips=(22, -3, 0), hip_t=(-0.08, -0.1, -0.1), torso=(24, -4, 0), head=(-46, 4, 0), lhand=(-1.0, 0.45, 0.2)),
        dict(t=0.36, hips=(0, -4, 0), hip_t=(0.0, -0.14, -0.22), torso=(-2, -6, 0), head=(2, 5, 0), lhand=(-0.95, 0.45, -0.1)),
        dict(t=0.6, hips=(-14, -3, 0), hip_t=(0.06, -0.1, -0.15), torso=(-18, -4, 0), head=(32, 3, 0), lhand=(-0.9, 0.5, -0.5)),
        dict(t=0.95, **IDLE_BODY),
    ]
    step = STEPS["SWEEP_L2"]
    feet = feet_track(length, step, [("L", 0.16, 0.32, (-0.55, -0.6), 0.28), ("R", 0.62, 0.76, (0.5, -0.8), 0.2), ("L", 0.78, 0.9, (-0.5, -0.8), 0.16)], start=f0)
    return dict(name="STANCE_ATK_SWEEP_L2", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L2", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L1", 0.62), feet=feet)


def sword_l3():
    """Finisher: a stepping forehand horizontal cut, right to left at waist-to-chest height (replaces the old
    thrust, which read as a rapier). Chains from L2 at 0.60; chains back into L1 (the light string loops)."""
    length = 1.05
    w0, b0, f0 = chain_start(sword_l2, 0.6)
    w = [
        w0,
        dict(t=0.3, grip=(1.35, 1.35, 0.15), blade=(0.6, 0.25, 0.75), edge=(0.0, 0.0, -1.0)),
        dict(
            t=0.62,
            grip=(-0.75, 1.1, -1.25),
            blade=(-1.0, -0.1, -0.2),
            seg="strike",
            via=[
                dict(grip=(1.0, 1.25, -1.0), blade=(0.45, 0.05, -1.0)),
                dict(grip=(0.2, 1.2, -1.55), blade=(-0.4, 0.0, -1.0)),  # contact: centre line, a step forward
            ],
        ),
        dict(t=0.76, grip=(-0.9, 1.1, -1.1), blade=(-0.9, -0.12, 0.42), edge=None, seg="out"),
        dict(t=0.9, grip=(0.3, 0.8, -1.3), blade=(-0.3, 0.2, -1.0), edge=None),
        idle_key(1.05),
    ]
    b = [
        b0,
        dict(t=0.3, hips=(-20, 0, 0), hip_t=(0.05, -0.06, 0.15), torso=(-22, 2, 0), head=(42, 0, 0), lhand=(-0.85, 0.6, -0.8)),
        dict(t=0.48, hips=(2, -6, 0), hip_t=(0.0, -0.2, -0.4), torso=(2, -8, 0), head=(-4, 6, 0), lhand=(-1.0, 0.5, -0.2)),
        dict(t=0.68, hips=(22, -6, 0), hip_t=(-0.05, -0.22, -0.5), torso=(24, -8, 0), head=(-46, 6, 0), lhand=(-1.0, 0.45, 0.25)),
        dict(t=0.85, hips=(12, -3, 0), hip_t=(-0.03, -0.1, -0.25), torso=(12, -5, 0), head=(-24, 4, 0), lhand=(-1.0, 0.4, 0.0)),
        dict(t=1.05, **IDLE_BODY),
    ]
    step = STEPS["SWEEP_L3"]
    feet = feet_track(length, step, [("R", 0.34, 0.5, (0.5, -1.45), 0.32), ("L", 0.7, 0.86, (-0.5, -1.2), 0.22), ("R", 0.88, 1.0, (0.5, -1.2), 0.16)], start=f0)
    return dict(name="STANCE_ATK_SWEEP_L3", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L3", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L2", 0.6), feet=feet)


def heavy_feet(length):
    # the right foot drives a long step into the cut, then the stance squares up in two recovery steps
    return feet_track(length, STEPS["SWEEP_H1"], [("R", 0.6, 0.76, (0.6, -1.5), 0.34), ("L", 1.08, 1.22, (-0.5, -0.9), 0.22), ("R", 1.24, 1.36, (0.5, -0.9), 0.16)])


def sword_h1():
    """Heavy, vertical: the blade drops behind the back (wrist loaded), a held beat, then it comes over the right
    shoulder line straight down the centre, the right foot driving a long step, the body dropping into the cut, and the
    impact is held before the stance squares up."""
    if os.environ.get("LUCKBOUND_HEAVY") == "sweep":
        return sword_h1_sweep()
    length = 1.4
    w = [
        idle_key(0.0),
        dict(t=0.24, grip=(1.45, 1.55, -0.2), blade=(0.25, 0.75, 0.6), edge=(0.0, 0.62, -0.78)),  # wind-up arcs out to the side, hilt clear of the torso
        dict(t=0.5, grip=(0.75, 2.55, 0.45), blade=(0.05, -0.45, 0.9), edge=(0.0, 0.9, 0.45)),
        dict(t=0.62, grip=(0.8, 2.65, 0.55), blade=(0.0, -0.35, 0.94), edge=(0.0, 0.94, 0.35)),
        dict(
            t=0.84,
            grip=(0.78, 1.1, -2.0),
            blade=(0.0, -0.35, -0.94),
            free=True,  # the chop finishes with the blade in line ahead (the hold rule would drive the tip into the floor)
            seg="strike",
            via=[
                dict(grip=(0.8, 2.7, -0.35), blade=(0.0, 0.95, -0.3), free=True),  # over the top, out over the right shoulder
                dict(grip=(0.8, 1.85, -1.95), blade=(0.0, 0.12, -1.0), free=True),  # contact: head height, centre line, well forward
            ],
        ),
        dict(t=1.02, grip=(0.78, 1.05, -1.95), blade=(0.0, -0.38, -0.92), edge=None, seg="out", free=True),  # impact hold
        dict(t=1.2, grip=(1.0, 0.8, -1.55), blade=(-0.15, 0.25, -1.0), edge=None),
        idle_key(1.4),
    ]
    b = [
        dict(t=0.0, **IDLE_BODY),
        dict(t=0.5, hips=(-6, 8, 0), hip_t=(0.05, 0.03, 0.25), torso=(-4, 10, 0), head=(10, -8, 0), lhand=(-0.8, 1.1, -0.85)),
        dict(t=0.62, hips=(-7, 9, 0), hip_t=(0.05, 0.04, 0.28), torso=(-5, 11, 0), head=(12, -9, 0), lhand=(-0.8, 1.15, -0.85)),
        dict(t=0.76, hips=(2, -8, 0), hip_t=(0.0, -0.4, -0.2), torso=(0, -6, 0), head=(-2, 8, 0), lhand=(-1.0, 0.6, 0.15)),
        dict(t=1.02, hips=(3, -9, 0), hip_t=(0.0, -0.42, -0.22), torso=(0, -7, 0), head=(-3, 9, 0), lhand=(-1.0, 0.55, 0.2)),
        dict(t=1.4, **IDLE_BODY),
    ]
    return dict(name="STANCE_ATK_SWEEP_H1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_H1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=heavy_feet(length))


def sword_h1_sweep():
    """Heavy: a committed overhead chop. Long wind-up (blade back over the head, weight back), a held beat, then the
    whole body drops into the cut (knees bend, pelvis down and forward) and holds the impact before recovering."""
    length = 1.4
    w = [
        idle_key(0.0),
        dict(t=0.5, grip=(0.95, 2.5, 0.35), blade=(0.15, 0.2, 1.0), edge=(0.0, -1.0, 0.2)),
        dict(t=0.62, grip=(0.95, 2.6, 0.45), blade=(0.15, 0.15, 1.0), edge=(0.0, -1.0, 0.15)),
        dict(
            t=0.86,
            grip=(0.4, 0.75, -1.85),
            blade=(-0.1, -0.5, -0.85),
            seg="strike",
            via=[
                dict(grip=(0.95, 2.45, -0.6), blade=(0.1, 0.85, -0.5)),  # over the right shoulder line, clear of the head
                dict(grip=(0.6, 1.6, -1.7), blade=(-0.1, 0.15, -1.0)),  # contact: head height, straight ahead
            ],
        ),
        dict(t=1.02, grip=(0.4, 0.72, -1.82), blade=(-0.1, -0.52, -0.85), edge=None, seg="out"),  # impact hold
        dict(t=1.2, grip=(1.0, 0.8, -1.55), blade=(-0.15, 0.25, -1.0), edge=None),  # recovery out in front, hilt off the belly
        idle_key(1.4),
    ]
    b = [
        dict(t=0.0, **IDLE_BODY),
        dict(t=0.5, hips=(-8, 6, 0), hip_t=(0.05, 0.02, 0.22), torso=(-8, 8, 0), head=(14, -6, 0), lhand=(-0.8, 1.1, -0.85)),
        dict(t=0.62, hips=(-9, 7, 0), hip_t=(0.05, 0.03, 0.25), torso=(-9, 9, 0), head=(16, -7, 0), lhand=(-0.8, 1.15, -0.85)),
        dict(t=0.76, hips=(2, -12, 0), hip_t=(0.0, -0.32, -0.45), torso=(0, -14, 0), head=(-2, 12, 0), lhand=(-1.0, 0.6, 0.15)),
        dict(t=1.02, hips=(3, -14, 0), hip_t=(0.0, -0.38, -0.5), torso=(0, -15, 0), head=(-3, 14, 0), lhand=(-1.0, 0.55, 0.2)),
        dict(t=1.4, **IDLE_BODY),
    ]
    return dict(name="STANCE_ATK_SWEEP_H1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_H1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=heavy_feet(length))


def carry(name, length, grip_a, grip_b, blade, edge, torso_pitch, swing, lhand_y=0.35, lhand_z=-0.35, torso_yaw=-4):
    """A looping upper-body carry: the weapon bobs between two grips, the off arm swings `swing` studs fore/aft."""
    h = length / 2
    w = [
        dict(t=0.0, grip=grip_a, blade=blade, edge=edge),
        dict(t=h, grip=grip_b, blade=blade, edge=edge),
        dict(t=length, grip=grip_a, blade=blade, edge=edge),
    ]

    def bk(t, z, yaw):
        return dict(
            t=t, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(torso_yaw + yaw, torso_pitch, 0),
            head=(-torso_yaw - yaw, -torso_pitch * 0.6, 0), lhand=(-0.95, lhand_y, lhand_z + z),
        )

    b = [bk(0.0, -swing, 2), bk(h, swing, -2), bk(length, -swing, 2)]
    return dict(name=name, length=length, loop=True, mask="carry", weapon=weapon_track(held(w, b), length), body=b, locked=strike_frames(w, length))


def sword_walk():
    return carry("STANCE_ONEHAND_WALK", 1.0, IDLE_GRIP, (1.05, 0.5, -0.72), IDLE_BLADE, IDLE_EDGE, -4, 0.2)


def sword_run():
    return carry("STANCE_ONEHAND_RUN", 0.7, (0.95, 0.75, -0.65), (0.95, 0.68, -0.6), (-0.1, 0.8, -0.6), IDLE_EDGE, -9, 0.4, 0.55)


def sword_sprint():
    """Sprint tuck (owner design 2026-10-08): the right hand brings the sword across to the front-left of the waist,
    the blade angled down and back past the left hip, the left hand cupping the hilt from underneath. The sword
    never turns over in the hand, and nothing trails through the body."""
    length = 0.55
    h = length / 2
    blade = (-0.9, -0.4, 0.35)  # tip down and back, well out past the left hip (clear of the thigh)

    def wkey(t, dy):
        return dict(t=t, grip=(-0.2, 0.7 + dy, -1.05), blade=blade, edge=(0.0, 1.0, 0.0))

    def lhand(g, dy):
        hilt = np.array(g, float) + unit(blade) * -0.5  # under the right fist, nearer the pommel
        return tuple(hilt + np.array([0.0, -0.18 + dy, 0.05]))

    w = [wkey(0.0, 0.0), wkey(h, -0.05), wkey(length, 0.0)]
    w = held(w, [dict(t=0.0, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(14, -15, 0))])
    b = []
    for t, dy in ((0.0, 0.0), (h, -0.05), (length, 0.0)):
        g = [k for k in w if abs(k["t"] - t) < 1e-9][0]["grip"]
        b.append(dict(t=t, hips=(0, 0, 0), hip_t=(0, 0, 0), torso=(14 + (2 if dy else -2), -15, 0), head=(-14, 9, 0), lhand=lhand(g, 0.0)))
    return dict(name="STANCE_ONEHAND_SPRINT", length=length, loop=True, mask="carry", weapon=weapon_track(w, length), body=b)


def sword_lockon():
    return carry("STANCE_ONEHAND_LOCKON", 1.6, (0.8, 0.95, -1.0), (0.8, 0.92, -1.0), (-0.25, 0.55, -1.0), IDLE_EDGE, -6, 0.04, 0.6, -0.6, -8)


def sword_equip():
    length = 0.5
    w = [dict(t=0.0, grip=(1.15, 0.05, 0.1), blade=(0.1, -0.55, -0.8), edge=IDLE_EDGE), idle_key(length)]
    b = [dict(t=0.0, **IDLE_BODY), dict(t=length, **IDLE_BODY)]
    return dict(name="STANCE_ONEHAND_EQUIP", length=length, loop=False, mask="carry", weapon=weapon_track(rolled("STANCE_ONEHAND_EQUIP", held(w, b)), length), body=b, locked=strike_frames(w, length))


CLIPS = [sword_idle, sword_walk, sword_run, sword_sprint, sword_lockon, sword_equip, sword_l1, sword_l2, sword_l3, sword_h1]
RIG_OWNED = os.path.join(ROOT, "assets", "source", "animation", "rig_clips.json")


def setup():
    rest = B.fk({})
    joints = {p: [float(x) for x in rest[p][1]] for p in rest}
    r_rel = R_REL
    gfw = [float(x) for x in B.BODY_EXACT["grip_from_wrist"]]
    clips = []
    for fn in CLIPS:
        c = fn()
        c["weapon"] = [dict(r=r.tolist(), p=[float(x) for x in g]) for r, g in c["weapon"]]
        c["feet"] = [dict(l=list(f["L"]), r=list(f["R"])) for f in c["feet"]] if c.get("feet") else None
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
        clips = {c["name"]: c for c in (fn() for fn in CLIPS)}
        with open(os.path.join(WORK, "actions.json"), encoding="utf-8") as fh:
            actions = {x["name"]: x for x in json.load(fh)}
        arms = {}
        for name, c in clips.items():  # CLIPS order: the idle, then each chain predecessor, before its successors
            act = actions[name]
            n = round(c["length"] * FPS) + 1
            anchors = {}
            if not c["loop"] and "STANCE_ONEHAND_IDLE" in arms:
                idle0 = arms["STANCE_ONEHAND_IDLE"][0]
                anchors[n - 1] = idle0
                src = c.get("chain_from")
                anchors[0] = arms[src[0]][round(src[1] * FPS)] if src else idle0
            apath = os.path.join(WORK, f"{name}.anchors.json")
            with open(apath, "w", encoding="utf-8") as fh:
                json.dump({str(k): v for k, v in anchors.items()}, fh)
            arms_out = os.path.join(WORK, f"{name}.arms.json")
            args = [act["dump"], os.path.join(out_dir, f"{name}.rbxmx"), "--name", name, "--rig", "r15", "--mask", act["mask"]]
            args += ["--grip=" + ",".join(str(x) for x in SWORD_GRIP["rot"]), "--locked=" + ",".join(str(f) for f in c.get("locked", ()))]
            fixed = "all" if c["loop"] or c["mask"] == "carry" else (f"{n - 1}" if c.get("chain_from") else f"0,{n - 1}")
            args += ["--fixed=" + fixed, "--anchors", apath, "--arms-out", arms_out, "--roll-mode", "near" if "--near" in sys.argv else "free"]
            if act["loop"]:
                args.append("--loop")
            mocap_retarget.main(args)
            with open(arms_out, encoding="utf-8") as fh:
                arms[name] = json.load(fh)
        actions = list(actions.values())
        if "--tune" in sys.argv:  # bake the free pass's chosen roll at each key into rig_key_rolls.json
            for name, c in clips.items():
                times = ROLL_KEYS.get(name, [])
                if not times or c["loop"]:
                    continue
                cur = KEY_ROLLS.setdefault(name, {})
                for t in times:
                    psi = arms[name][round(t * FPS)].get("psi", 0.0)
                    psi = ((psi + 180.0) % 360.0) - 180.0
                    key = f"{t:.3f}"
                    cur[key] = round(((cur.get(key, 0.0) + psi + 180.0) % 360.0) - 180.0, 1)
            with open(KEY_ROLLS_PATH, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(KEY_ROLLS, fh, indent=1, sort_keys=True)
                fh.write("\n")
            print("tuned key rolls:", {n: v for n, v in KEY_ROLLS.items()})
        if "--install" in sys.argv:  # copy into the game's clip folder and record ownership for gen_player_anims
            import shutil

            dest = os.path.join(ROOT, "assets", "rbxm", "animations")
            names = sorted(a["name"] for a in actions)
            for n in names:
                shutil.copyfile(os.path.join(out_dir, f"{n}.rbxmx"), os.path.join(dest, f"{n}.rbxmx"))
            with open(RIG_OWNED, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(names, fh, indent=1)
                fh.write("\n")
            print(f"installed {len(names)} rig clips")


if __name__ == "__main__":
    main()
