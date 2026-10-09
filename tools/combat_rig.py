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


def ease(kind, u, decel=0.5):
    if kind == "in":  # accelerate (a strike gathering speed)
        return u * u
    if kind == "out":  # decelerate (follow-through bleeding off)
        return 1 - (1 - u) ** 2
    if kind == "inout":
        return u * u * (3 - 2 * u)
    if kind == "strike":  # trapezoid speed: snap up to speed (first 22%), full speed through contact, long bleed-off (last 50%)
        a, d = 0.22, decel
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
        decel = float(k1.get("decel", 0.5))  # a strike's deceleration share (shorter = full speed further round)
        e = ease(kind, u, decel)

        def grip_at(ee):
            return catmull(grips[max(i - 1, 0)], grips[i], grips[i + 1], grips[min(i + 2, len(keys) - 1)], ee)

        g = grip_at(e)
        if i != cur:  # entering a new segment: it starts from where the weapon actually is
            cur = i
            if k0.get("r") is not None:  # a chained attack starts exactly where its predecessor was (or an exact pose key)
                seg_start = np.array(k0["r"], float)
            elif prev is not None:
                seg_start = prev
            else:
                seg_start = weapon_frame(k0["blade"], k0["edge"], None, grips[i])
        if kind == "strike":
            path = [k0] + list(k1.get("via", ())) + [k1]
            span = k1["t"] - k0["t"]
            ea, eb = ease("strike", max(0.0, u - 0.5 / FPS / span), decel), ease("strike", min(1.0, u + 0.5 / FPS / span), decel)
            g, blade = strike_point(path, e)
            vel = sum(strike_point(path, eb)) - sum(strike_point(path, ea))  # (grip + tip) travel ~ the cutting band
            vel = strike_tip(path, eb) - strike_tip(path, ea)
            r = weapon_frame(blade, vel)
            r = nearest_sign(r, prev if prev is not None else seg_start)
        elif k1.get("r") is not None:  # an exact keyed orientation: the attack ends in another attack's pose
            r = quat_slerp(seg_start, np.array(k1["r"], float), e)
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


REACH_MIN, REACH_MAX = 0.9, 1.8  # shoulder joint to grip point, studs (the R15 arm reaches ~1.85)


def shoulder_at(body, t):
    """The right shoulder joint at time t (character space), from the body keys interpolated linearly: the pelvis
    offset and the hips' and torso's yaw / pitch / roll (Roblox Ry Rx Rz, as the rig applies them)."""
    ks = sorted(body, key=lambda k: k["t"])
    a, b = ks[0], ks[-1]
    for k0, k1 in zip(ks, ks[1:]):
        if k0["t"] <= t <= k1["t"]:
            a, b = k0, k1
            break
    u = 0.0 if b["t"] == a["t"] else min(1.0, max(0.0, (t - a["t"]) / (b["t"] - a["t"])))

    def lerp(x, y):
        return np.array(x, float) * (1 - u) + np.array(y, float) * u

    hips, torso, hip_t = lerp(a["hips"], b["hips"]), lerp(a["torso"], b["torso"]), lerp(a["hip_t"], b["hip_t"])
    off = B.BODY_EXACT["offset"]
    rh = B.ry(hips[0]) @ B.rx(hips[1]) @ B.rz(hips[2])
    rt = rh @ B.ry(torso[0]) @ B.rx(torso[1]) @ B.rz(torso[2])
    return hip_t + rh @ np.array(off["UpperTorso"], float) + rt @ np.array(off["RightUpperArm"], float)


HOLD_MIN, HOLD_MAX = 70.0, 125.0  # blade-to-forearm angle a hammer grip can hold (wrist deviation range)


def hold_rule(key, t, body):
    """A hammer grip holds the blade roughly at right angles to the forearm (70-125 degrees with wrist deviation).
    The authored hand position is kept (it places the arc) and the blade is tilted, least first, into that range.
    The forearm is approximated by the line from the (turned) shoulder to the grip. Keys with `free` are left alone."""
    if key.get("free") or key.get("r") is not None:
        return key
    sh = shoulder_at(body, t)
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


GRIP_TWO = dict(rot=(-25, 75, 0), g=(0.0, 0.4, 0.0), left=-0.3)  # Sword.luau AltGrips.TWO (grip_table FIXTURE_SWEEP TWO)


def two_hands(track, grip=GRIP_TWO):
    """Per-frame hand targets for a two-handed hold, from the weapon track [(R, right grip point)]: the weapon root
    sits Grip.Offset below the right fist, the left hand at weapon-local y = grip["left"]."""
    out = []
    for r, gp in track:
        r = np.asarray(r, float)
        root = np.asarray(gp, float) - r @ np.array(grip["g"], float)
        out.append(dict(R=r.tolist(), Right=[float(x) for x in gp], Left=[float(x) for x in root + r @ np.array([0.0, grip["left"], 0.0])]))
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


# === the one-hand sword moveset ===============================================================================
# Owner reference (2026-10-09 frame study of Elden Ring straight-sword animations): loose, wide and power-driven. At
# rest the sword hangs low and away from the body, tip down and forward, the off arm hanging free, feet apart. Attacks
# wind up big, then LUNGE deep (front knee bent, rear leg near straight, pelvis dropped ~0.6, torso pitched ~35
# degrees over the front knee), the sword arm reaches full extension at contact and the off arm flings back for
# balance; the recovery draws back up into the loose stance. Forehand cuts lunge on the LEFT foot.
# Character space: x right, y up, forward -z, origin the Root joint; yaw positive turns LEFT.

STANCE_X = 0.65
ATTACK_SPEED = 1.067  # baked attack clips play this much faster than their authored key times (game data is divided by it)
IDLE_FEET = {"L": (-STANCE_X, REST_FEET["L"][1], -0.3), "R": (STANCE_X, REST_FEET["R"][1], 0.22)}  # staggered: off-hand foot leads
IDLE_GRIP = (1.72, 0.4, -0.45)  # arm flared out from the thigh (R15 rest wrist is at x 1.5), nearly straight
IDLE_BLADE = (0.12, -0.38, -0.92)  # hanging low, tip down and forward, angled a little outward
IDLE_EDGE = (0.0, 0.92, -0.38)
IDLE_HIPS, IDLE_TORSO, IDLE_HIP_T, IDLE_LHAND = (-3, 0, 0), (-5, -1.5, 0), (0, -0.08, 0), (-1.7, 0.42, -0.5)  # near upright (owner)

# Locomotion step per attack (start, seconds, distance): the clip's footwork and Sword.luau's Movement agree on these.
STEPS = {"SWEEP_L1": (0.36, 0.14, 1.0), "SWEEP_L2": (0.16, 0.14, 0.5), "SWEEP_L3": (0.34, 0.16, 1.2), "SWEEP_H1": (0.62, 0.16, 1.0)}
STEPS.update({"SWEEP2H_L1": (0.36, 0.16, 0.8), "SWEEP2H_L2": (0.16, 0.18, 0.5), "SWEEP2H_H1": (0.62, 0.2, 1.0)})
STEPS.update({"SWEEP_L4": (0.14, 0.24, 1.0), "SWEEP_L1R": (0.02, 0.14, 1.0), "SWEEP_H2": (0.5, 0.16, 1.0)})
STEPS.update({"SWEEP2H_L3": (0.16, 0.18, 0.4), "SWEEP2H_H2": (0.5, 0.2, 0.8)})


def pose(t, hips, torso, hip_t, lhand, head=None):
    """A body key. The head keeps the eyes on the target: it undoes most of the body's turn and pitch."""
    if head is None:
        head = (-(hips[0] + torso[0]) * 0.85, -(hips[1] + torso[1]) * 0.7, 0)
    return dict(t=t, hips=tuple(hips), torso=tuple(torso), hip_t=tuple(hip_t), lhand=tuple(lhand), head=tuple(head))


def idle_pose(t):
    return pose(t, IDLE_HIPS, IDLE_TORSO, IDLE_HIP_T, IDLE_LHAND)


IDLE_BODY = {k: v for k, v in idle_pose(0.0).items() if k != "t"}


def idle_key(t, **w):
    return dict(t=t, grip=IDLE_GRIP, blade=IDLE_BLADE, edge=IDLE_EDGE, exact=True, free=True, **w)


def sword_idle():
    """Loose but ready: weight low, feet apart, sword hanging away from the thigh, off arm free; a slow breath."""
    length = 2.0
    w = [idle_key(0.0), dict(t=1.0, grip=(1.72, 0.36, -0.45), blade=IDLE_BLADE, edge=IDLE_EDGE, free=True), idle_key(2.0)]
    b = [idle_pose(0.0), pose(1.0, IDLE_HIPS, (-5, -2.5, 0), (0, -0.11, 0), (-1.7, 0.39, -0.5)), idle_pose(2.0)]
    feet = feet_track(length, (0.0, 1.0, 0.0), [], start=IDLE_FEET)
    return dict(name="STANCE_ONEHAND_IDLE", length=length, loop=True, mask="full", weapon=weapon_track(rolled("STANCE_ONEHAND_IDLE", held(w, b)), length), body=b, feet=feet)


def sword_l1():
    """Forehand diagonal cut: sword high over the right shoulder (weight back, hips and torso coiled right), then a deep
    LEFT-foot lunge drives it down across the front at full stretch to low left; off arm flung back; draw back up."""
    length = 1.0
    w, b, steps = l1_keys()
    feet = feet_track(length, STEPS["SWEEP_L1"], steps, start=IDLE_FEET)
    return dict(name="STANCE_ATK_SWEEP_L1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=feet)


L1_WIND_T = 0.34  # L1's loaded wind-up key: L4 ends in it and L1R (L1 re-entered after L4) starts from it


def l1_keys():
    """L1's weapon keys, body keys and foot steps (shared with L1R, which replays them from the wind-up on)."""
    w = [
        idle_key(0.0),
        dict(t=0.14, grip=(1.7, 1.55, -0.45), blade=(0.35, 0.93, 0.1), edge=None),  # rises OUT to the right, not across the head
        dict(t=0.28, grip=(1.05, 2.85, 1.05), blade=(-0.1, -0.57, 0.815), edge=(0.0, 0.815, 0.57), free=True),  # loaded: grip above / behind the shoulder, blade hanging down the back
        dict(t=0.34, grip=(1.0, 2.9, 1.12), blade=(-0.1, -0.52, 0.85), edge=(0.0, 0.85, 0.52), free=True),
        dict(
            t=0.6,
            grip=(-0.35, -0.35, -2.5),
            blade=(-0.2, -0.22, -0.955),
            free=True,
            seg="strike",
            via=[
                dict(grip=(1.1, 3.0, -0.3), blade=(-0.05, 0.2, 0.98), free=True),  # comes over the top, blade still cocked back
                dict(grip=(0.8, 2.1, -2.05), blade=(-0.08, 0.98, -0.15), free=True),  # blade upright, driving down
                dict(grip=(0.4, 1.0, -2.8), blade=(-0.1, 0.55, -0.83), free=True),  # contact: full stretch, tip still forward-up
            ],
        ),
        dict(t=0.7, grip=(-0.42, -0.3, -2.35), blade=(-0.22, -0.18, -0.96), edge=None, seg="out", free=True),  # finishes low in front
        dict(t=0.86, grip=(1.4, 0.62, -1.5), blade=(-0.1, 0.12, -0.99), edge=None, free=True),
        idle_key(1.0),
    ]
    b = [
        idle_pose(0.0),
        pose(0.14, (-12.5, 2, 0), (-13.5, 1, -2), (0.06, -0.15, 0.11), (-1.14, 0.68, -1.39)),
        pose(0.28, (-25, 4, 0), (-22, 11, -4), (0.12, -0.18, 0.22), (-0.61, 1.35, -1.71)),
        pose(0.34, (-27, 5, 0), (-24, 12, -4), (0.14, -0.2, 0.25), (-0.42, 1.49, -1.72)),
        pose(0.4, (-9.5, -3.5, 0), (-6, -3.5, -0.5), (0.07, -0.35, 0.035), (-1.66, 0.31, -1.15)),
        pose(0.46, (7, -15, 0), (10, -21, 2), (0, -0.52, -0.2), (-1.73, -0.03, 0.42)),
        pose(0.53, (13, -18, 0), (13, -25, 3), (-0.022, -0.58, -0.24), (-1.17, 0.92, 1.2)),
        pose(0.62, (21, -20, 0), (18, -26, 4), (-0.05, -0.63, -0.28), (-0.87, 1.36, 1.35)),
        pose(0.71, (15, -14, 0), (13, -17, 3), (-0.025, -0.47, -0.19), (-1.17, 0.91, 1.32)),
        pose(0.8, (10, -6, 0), (8, -7, 2), (0, -0.3, -0.1), (-1.51, 0.25, 0.75)),
        pose(0.9, (5, -3, 0), (1.5, -6.5, 1), (0, -0.21, -0.05), (-1.7, 0.17, -0.26)),
        idle_pose(1.0),
    ]
    steps = [("L", 0.34, 0.48, (-0.6, -2.3), 0.35), ("L", 0.7, 0.84, (-STANCE_X, -1.0 + IDLE_FEET["L"][2]), 0.25), ("R", 0.84, 0.96, (STANCE_X, -1.0 + IDLE_FEET["R"][2]), 0.18)]
    return w, b, steps


def l1_wind_r():
    """The exact weapon orientation of L1's wind-up key (as L1's own track resolves it: the sign nearest its frame)."""
    k = next(x for x in l1_keys()[0] if abs(x["t"] - L1_WIND_T) < 1e-9)
    ref = sword_l1()["weapon"][int(L1_WIND_T * FPS)][0]
    return k, nearest_sign(weapon_frame(k["blade"], k["edge"]), ref)


def sword_l2():
    """Backhand: from the low-left lunge the sword comes up to the left shoulder and sweeps left to right at shoulder
    height with the arm at full stretch, the body unwinding to the right as the rear foot steps through; the blade
    finishes extended out to the right (a second cut, not a slap across the body)."""
    length = 0.95
    w0, b0, f0 = chain_start(sword_l1, 0.62)
    w = [
        w0,
        dict(t=0.2, grip=(-1.12, 1.3, -2.12), blade=(-0.3, 0.25, 0.92), edge=(-0.94, 0.0, -0.33)),  # up past the left shoulder, cocked
        dict(
            t=0.5,
            grip=(2.25, 0.93, 0.3),
            blade=(0.96, 0.05, -0.08),
            free=True,
            seg="strike",
            decel=0.3,  # owner: the slice finishes THEN the arm retracts: full speed far round, a short brake at the end
            via=[
                dict(grip=(-0.4, 1.15, -2.45), blade=(-0.62, 0.25, 0.74)),
                dict(grip=(1.2, 0.85, -2.05), blade=(-0.55, 0.1, -0.83), free=True),  # contact: chest height, full stretch
                dict(grip=(2.2, 0.88, -1.15), blade=(0.02, 0.1, -0.995), free=True),  # past contact: arm still forward, tip still travelling out
                dict(grip=(2.4, 0.92, -0.25), blade=(0.55, 0.08, -0.83), free=True),  # still cutting, swinging round to the right
            ],
        ),
        dict(t=0.58, grip=(2.2, 0.95, 0.4), blade=(0.97, 0.05, 0.02), edge=None, seg="out", free=True),  # slice complete, held out right (L3's draw-back takes over)
        dict(t=0.78, grip=(1.5, 0.7, -0.95), blade=(-0.1, 0.1, -0.99), edge=None, free=True),
        idle_key(0.95),
    ]
    b = [
        b0,
        pose(0.16, (32, -10, 0), (26, -12, 3), (-0.05, -0.5, -0.2), (-0.66, 0.17, 1.43)),
        pose(0.32, (0, -8, 0), (-2, -9, 0), (0, -0.45, -0.1), (-1.66, 0.1, -1.36)),
        pose(0.36, (-13.5, -6, 0), (-15.5, -6, 2), (0.09, -0.47, -0.075), (-1.63, 0.27, -1.41)),
        pose(0.42, (-24, -6, 0), (-26, -5, 4), (0.18, -0.48, -0.05), (-1.54, 1.08, -1.57)),
        pose(0.5, (-31, -6, 0), (-32, -5, 3), (0.215, -0.45, -0.05), (-1.49, 1.35, -1.7)),
        pose(0.6, (-33, -6, 0), (-33, -6, 1), (0.25, -0.4, -0.05), (-1.3, 1.04, -1.72)),
        pose(0.69, (-21, -4, 0), (-20, -5, -1.5), (0.145, -0.26, -0.025), (-1.65, 0.58, -0.97)),
        pose(0.78, (-10, -3, 0), (-8, -4, 0), (0.04, -0.2, 0), (-1.57, 0.22, -0.44)),
        idle_pose(0.95),
    ]
    step = STEPS["SWEEP_L2"]
    feet = feet_track(length, step, [("R", 0.12, 0.3, (0.75, -1.0), 0.3), ("L", 0.62, 0.76, (-STANCE_X, -0.5 + IDLE_FEET["L"][2]), 0.22), ("R", 0.78, 0.9, (STANCE_X, -0.5 + IDLE_FEET["R"][2]), 0.18)], start=f0)
    return dict(name="STANCE_ATK_SWEEP_L2", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L2", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L1", 0.62), feet=feet)


def sword_l3():
    """Finisher: the sword is drawn far back to the right, then a deep LEFT-foot lunge sweeps it right to left at
    waist-to-chest height, arm at full stretch, the whole body turning through; the light string loops back into L1."""
    length = 1.05
    w0, b0, f0 = chain_start(sword_l2, 0.6)
    w = [
        w0,
        dict(t=0.26, grip=(2.55, 1.25, 1.5), blade=(-0.1, 0.2, 0.98), edge=(-0.42, 0.87, -0.26)),  # drawn far back to the right (edge keyed: the roll no longer depends on where L2 ended)
        dict(t=0.32, grip=(2.5, 1.22, 1.62), blade=(-0.1, 0.2, 0.98), edge=None),
        dict(
            t=0.64,
            grip=(-0.9, 0.85, -1.85),
            blade=(-0.97, 0.0, 0.18),
            free=True,
            seg="strike",
            decel=0.3,  # owner: like L2, the finishing slice carries round at speed, THEN the arm retracts
            via=[
                dict(grip=(2.57, 0.99, -1.32), blade=(0.54, 0.0, 0.84)),
                dict(grip=(0.45, 0.63, -3.2), blade=(0.84, -0.11, -0.53), free=True),  # contact: centre line, full stretch
                dict(grip=(-1.0, 0.65, -2.2), blade=(-0.6, 0.0, -0.8), free=True),  # still cutting, round to the left
            ],
        ),
        dict(t=0.76, grip=(-0.85, 0.9, -1.72), blade=(-0.96, 0.02, 0.26), edge=None, seg="out", free=True),  # slice complete, held out left
        dict(t=0.9, grip=(1.2, 0.62, -1.74), blade=(-0.15, 0.13, -0.98), edge=None, free=True),
        idle_key(1.05),
    ]
    b = [
        b0,
        pose(0.13, (-31, -1.5, 0), (-27.5, -1, -3), (0.335, -0.285, 0.05), (-0.54, 0.34, -1.71)),
        pose(0.26, (-30, 2, 0), (-23, 4, -3), (0.42, -0.25, 0.15), (-0.03, 1.14, -1.95)),
        pose(0.32, (-31, 3, 0), (-24, 5, -3), (0.43, -0.27, 0.17), (0.1, 1.27, -1.95)),
        pose(0.39, (-11.5, -5.5, 0), (-7, -5.5, -0.5), (0.215, -0.41, -0.04), (-1.44, 0.19, -1.34)),
        pose(0.46, (8, -14, 0), (10, -16, 2), (0, -0.55, -0.25), (-1.76, -0.06, 0.26)),
        pose(0.56, (22, -14, 0), (20.5, -16, 3), (-0.06, -0.585, -0.275), (-0.92, 0.94, 1.32)),
        pose(0.66, (36, -14, 0), (31, -16, 4), (-0.12, -0.62, -0.3), (-0.2, 1.33, 1.52)),
        pose(0.75, (24.632, -9.737, 0), (21.053, -11.263, 3.053), (-0.063, -0.468, -0.205), (-0.8, 0.86, 1.55)),
        pose(0.85, (12, -5, 0), (10, -6, 2), (0, -0.3, -0.1), (-1.44, 0.24, 0.86)),
        pose(0.95, (6, -2.5, 0), (2.5, -6, 1), (0, -0.21, -0.05), (-1.71, 0.18, -0.2)),
        idle_pose(1.05),
    ]
    step = STEPS["SWEEP_L3"]
    feet = feet_track(length, step, [("L", 0.32, 0.46, (-0.6, -2.5), 0.38), ("L", 0.72, 0.86, (-STANCE_X, -1.2 + IDLE_FEET["L"][2]), 0.25), ("R", 0.88, 1.0, (STANCE_X, -1.2 + IDLE_FEET["R"][2]), 0.18)], start=f0)
    return dict(name="STANCE_ATK_SWEEP_L3", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L3", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L2", 0.6), feet=feet)


def long_turn(ra, rb):
    """The midpoint of the LONG way round from orientation ra to rb (the hand turns the other way)."""
    q = np.asarray(ra, float).T @ np.asarray(rb, float)
    ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(q) - 1) / 2))))
    axis = unit([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]])
    return np.asarray(ra, float) @ B.axis_angle(axis, ang / 2 - 180.0)


L4_WIND_T = 19 / FPS  # L4 arrives in L1's wind-up exactly on a frame (the chain into L1R reads frame 19, t 0.62)


def sword_l4():
    """Rising diagonal (rule 14: L3 ends low left, L1 begins high right): from L3's finish the blade drops back low on
    the left, then the body unwinds to the right and rises out of the lunge as the rear foot steps up, the blade
    cutting UP from low left to high right at full stretch; the cut carries on over the right shoulder into L1's
    loaded wind-up (so L4 -> L1R is one motion). If nothing follows, the sword comes back down to the idle."""
    length = 1.0
    w0, b0, f0 = chain_start(sword_l3, 0.66)
    wk, wr = l1_wind_r()
    wind_body = next(k for k in l1_keys()[1] if abs(k["t"] - L1_WIND_T) < 1e-9)
    low = weapon_frame((-0.88, -0.33, 0.35), (0.35, 0.1, 0.93))  # the hand turns over so the back edge leads the rise
    w = [
        w0,
        dict(t=0.08, grip=(-1.15, 0.55, -1.85), blade=(-0.9, -0.2, 0.4), r=long_turn(w0["r"], low), free=True),
        dict(t=0.16, grip=(-1.0, 0.5, -1.65), blade=(-0.88, -0.33, 0.35), r=low, free=True),  # dropped back low on the left, tip low behind; the hand turns so the back edge leads the rise
        dict(
            t=L4_WIND_T,
            grip=wk["grip"],
            blade=wk["blade"],
            r=wr,
            free=True,
            seg="strike",
            decel=0.4,  # the cut carries on at speed over the right shoulder and settles into L1's wind-up
            via=[
                dict(grip=(-0.65, 0.75, -2.1), blade=(-0.65, -0.3, -0.7), free=True),  # coming forward low on the left
                dict(grip=(0.25, 1.2, -2.35), blade=(-0.1, 0.3, -0.95), free=True),  # contact: centre line, chest height, full stretch, rising
                dict(grip=(1.2, 2.2, -1.5), blade=(0.4, 0.88, -0.25), free=True),  # still cutting, up to the right
                dict(grip=(1.25, 3.0, -0.35), blade=(0.2, 0.95, 0.24), free=True),  # finishing high over the right shoulder
            ],
        ),
        dict(t=0.82, grip=(1.7, 1.55, -0.45), blade=(0.35, 0.93, 0.1), edge=None, seg="linear"),  # (stopping after L4) back down the way L1 rises
        idle_key(1.0, seg="out"),
    ]
    wb = {k: v for k, v in wind_body.items() if k != "t"}
    b = [
        b0,
        pose(0.16, (33, -12, 0), (30, -14, 3), (-0.1, -0.58, -0.25), (-0.9, 1.2, 1.4)),  # the off arm stays back
        pose(0.3, (6, -12, 0), (3, -15, 0), (0.0, -0.5, -0.25), (-1.55, 0.9, 1.05)),  # counter-swinging back as the cut rises
        pose(0.46, (-20, 1, 0), (-18, 7, -3), (0.1, -0.24, 0.17), (-1.75, 0.75, -0.6)),  # then forward as the sword loads over the shoulder
        dict(wb, t=0.62),
        pose(0.82, (-12.5, 2, 0), (-13.5, 1, -2), (0.06, -0.15, 0.11), (-1.14, 0.68, -1.39)),
        idle_pose(1.0),
    ]
    step = STEPS["SWEEP_L4"]
    d = step[2]
    feet = feet_track(length, step, [("R", 0.14, 0.4, (STANCE_X, IDLE_FEET["R"][2] - d), 0.3), ("L", 0.36, 0.5, (-STANCE_X, IDLE_FEET["L"][2] - d), 0.12)], start=f0)
    return dict(name="STANCE_ATK_SWEEP_L4", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L4", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L3", 0.66), feet=feet)


def sword_l1r():
    """L1 re-entered from L4: L1 itself from its loaded wind-up on (the same keys shifted to start at 0), starting from
    L4's pose and feet at its chain point; L2 chains from it at 0.28 (L1's 0.62)."""
    length = 1.0 - L1_WIND_T
    w0, b0, f0 = chain_start(sword_l4, 0.62)
    lw, lb, steps = l1_keys()

    def shift(k):
        k = dict(k, t=round(k["t"] - L1_WIND_T, 6))
        return k

    w = [w0] + [shift(k) for k in lw if k["t"] > L1_WIND_T + 1e-9]
    b = [b0] + [shift(k) for k in lb if k["t"] > L1_WIND_T + 1e-9]
    steps = [(ft, round(t0 - L1_WIND_T, 6), round(t1 - L1_WIND_T, 6), land, lift) for ft, t0, t1, land, lift in steps]
    feet = feet_track(length, STEPS["SWEEP_L1R"], steps, start=f0)
    return dict(name="STANCE_ATK_SWEEP_L1R", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_L1R", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_L4", 0.62), feet=feet)


def heavy_feet(length):
    # a deep LEFT-foot lunge into the chop, then the stance draws back up in two steps
    return feet_track(length, STEPS["SWEEP_H1"], [("L", 0.6, 0.76, (-0.6, -2.3), 0.4), ("L", 1.08, 1.22, (-STANCE_X, -1.0 + IDLE_FEET["L"][2]), 0.25), ("R", 1.24, 1.36, (STANCE_X, -1.0 + IDLE_FEET["R"][2]), 0.18)], start=IDLE_FEET)


def sword_h1():
    """Heavy, vertical: the sword swings out and up behind the head (weight back, leaning away), a held beat, then it
    comes over the right shoulder line and drives straight down the centre with a deep lunge, the body dropping low
    into the cut, and the impact is held before the stance draws back up."""
    if os.environ.get("LUCKBOUND_HEAVY") == "sweep":
        return sword_h1_sweep()
    length = 1.4
    w = [
        idle_key(0.0),
        dict(t=0.24, grip=(1.6, 1.5, -0.1), blade=(0.3, 0.75, 0.58), edge=(0.0, 0.6, -0.8)),
        dict(t=0.5, grip=(1.0, 2.75, 0.45), blade=(0.05, -0.4, 0.92), edge=(0.0, 0.92, 0.4)),
        dict(t=0.62, grip=(1.0, 2.85, 0.55), blade=(0.0, -0.32, 0.95), edge=(0.0, 0.95, 0.32)),
        dict(
            t=0.84,
            grip=(0.85, -0.45, -2.61),
            blade=(0.0, 0.01, -1.0),
            free=True,
            seg="strike",
            via=[
                dict(grip=(1.14, 3.04, -0.62), blade=(0.0, 0.0, 1.0)),  # over the top, blade cocked back
                dict(grip=(0.86, 1.2, -3.05), blade=(0.0, 0.95, -0.32), free=True),  # contact: arm at full stretch
            ],
        ),
        dict(t=1.02, grip=(0.8, -0.52, -2.65), blade=(0.0, -0.02, -1.0), edge=None, seg="out", free=True),  # impact hold
        dict(t=1.2, grip=(1.4, 0.5, -1.6), blade=(-0.1, 0.12, -0.99), edge=None, free=True),
        idle_key(1.4),
    ]
    b = [
        idle_pose(0.0),
        pose(0.24, (-10, 2, 0), (-8, 4, 0), (0.05, -0.15, 0.1), (-1.09, 1.11, -1.52)),
        pose(0.5, (-12, 8, 0), (-6, 12, 0), (0.08, -0.1, 0.3), (-1.09, 1.96, -1.04)),
        pose(0.62, (-13, 9, 0), (-7, 13, 0), (0.08, -0.08, 0.33), (-1.01, 2.13, -0.97)),
        pose(0.69, (-3.5, -3.5, 0), (-1.5, -2.5, 0), (0.04, -0.37, 0.04), (-1.71, 0.14, -0.73)),
        pose(0.76, (6, -16, 0), (4, -18, 0), (0, -0.65, -0.25), (-1.76, 0.35, 0.35)),
        pose(0.84, (6.615, -16.615, 0), (4.308, -18.615, 0), (0, -0.659, -0.256), (-1.84, 0.87, 0.45)),
        pose(0.92, (7.231, -17.231, 0), (4.615, -19.231, 0), (0, -0.668, -0.262), (-1.89, 1.09, 0.43)),
        pose(1.02, (8, -18, 0), (5, -20, 0), (0, -0.68, -0.27), (-1.65, 1.06, 0.45)),
        pose(1.2, (4, -8, 0), (2, -8, 0), (0, -0.35, -0.12), (-1.66, 0.26, 0.36)),
        pose(1.3, (2, -4, 0), (-1.5, -7, 0), (0, -0.235, -0.06), (-1.67, 0.16, -0.46)),
        idle_pose(1.4),
    ]
    return dict(name="STANCE_ATK_SWEEP_H1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_H1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=heavy_feet(length))


def sword_h2():
    """Second heavy (a second press after H1): from the chop's low-front impact the sword is drawn up and back out to
    the right (no crossing: it stays on the sword side), the body coiling right and rising as the rear foot steps up,
    a held beat, then a deep LEFT-foot lunge drives a wide horizontal sweep right to left at chest height, arm at full
    stretch; the sweep carries round and is held out left, then the stance draws back up."""
    length = 1.4
    w0, b0, f0 = chain_start(sword_h1, 1.02)
    w = [
        w0,
        dict(t=0.2, grip=(1.75, 0.75, -1.2), blade=(0.75, 0.2, -0.63), edge=(0.0, 1.0, 0.3), seg="in", free=True),  # up out to the right, passing through
        dict(t=0.4, grip=(1.8, 1.45, 0.05), blade=(0.7, 0.25, 0.67), edge=(0.0, 0.0, -1.0), seg="out"),  # drawn back behind the right shoulder, chest height
        dict(t=0.52, grip=(1.82, 1.47, 0.1), blade=(0.7, 0.23, 0.68), edge=(0.0, 0.0, -1.0)),  # the held beat of a heavy
        dict(
            t=0.84,
            grip=(-1.4, 0.55, -1.5),
            blade=(-0.97, 0.0, 0.2),
            free=True,
            seg="strike",
            decel=0.3,
            via=[
                dict(grip=(1.7, 1.35, -1.1), blade=(0.8, 0.1, -0.55), free=True),
                dict(grip=(0.3, 1.2, -3.0), blade=(-0.3, 0.0, -1.0), free=True),  # contact: centre line, chest height, full stretch
                dict(grip=(-1.25, 0.95, -2.35), blade=(-0.8, 0.0, -0.6), free=True),  # still cutting, round to the left
            ],
        ),
        dict(t=1.0, grip=(-1.4, 0.4, -1.4), blade=(-0.95, -0.02, 0.3), edge=None, seg="out", free=True),  # sweep complete, held out left
        dict(t=1.12, grip=(-0.6, 0.45, -1.9), blade=(-0.65, 0.05, -0.76), edge=None, seg="in", free=True),  # coming back round, the blade turning ahead
        dict(t=1.24, grip=(1.05, 0.47, -1.55), blade=(-0.05, -0.12, -0.99), edge=(0.0, 0.99, -0.12), seg="lin", free=True),  # back to the right, blade pointing ahead (not across)
        idle_key(1.4, seg="out"),
    ]
    b = [
        b0,
        pose(0.2, (-14, -5, 0), (-12, -6, -2), (0.06, -0.42, 0.05), (-1.4, 0.8, -1.2)),
        pose(0.4, (-34, 3, 0), (-28, 5, -3), (0.14, -0.3, 0.2), (-0.9, 1.05, -1.1)),
        pose(0.52, (-35, 3, 0), (-29, 5, -3), (0.15, -0.32, 0.22), (-0.85, 1.1, -1.15)),
        pose(0.64, (6, -15, 0), (8, -17, 2), (0.0, -0.62, -0.25), (-1.4, 0.55, 0.4)),
        pose(0.84, (32, -16, 0), (28, -13, 4), (-0.05, -0.68, -0.28), (-1.5, 0.35, 0.8)),
        pose(1.0, (34, -14, 0), (30, -12, 4), (-0.05, -0.66, -0.28), (-1.45, 0.35, 0.85)),
        pose(1.2, (12, -5, 0), (10, -6, 2), (0.0, -0.3, -0.1), (-1.55, 0.25, 0.55)),
        pose(1.3, (5, -2.5, 0), (2, -6, 1), (0, -0.21, -0.05), (-1.71, 0.18, -0.2)),
        idle_pose(1.4),
    ]
    step = STEPS["SWEEP_H2"]
    d = step[2]
    lz = f0["L"][2]  # H1 left the lead foot planted out in front
    steps = [("R", 0.1, 0.36, (STANCE_X, lz + 1.4), 0.2), ("L", 0.5, 0.66, (-0.6, lz - d), 0.4)]
    steps += [("L", 1.06, 1.2, (-STANCE_X, IDLE_FEET["L"][2] - d), 0.25), ("R", 1.22, 1.34, (STANCE_X, IDLE_FEET["R"][2] - d), 0.18)]
    feet = feet_track(length, step, steps, start=f0)
    return dict(name="STANCE_ATK_SWEEP_H2", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_H2", held(w, b)), length), body=b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP_H1", 1.02), feet=feet)


def sword_h1_sweep():
    """Alternative heavy (owner comparison): a wide horizontal heavy sweep, right to left, deep lunge."""
    length = 1.4
    w = [
        idle_key(0.0),
        dict(t=0.5, grip=(1.7, 1.55, 0.45), blade=(0.55, 0.3, 0.78), edge=(0.0, 0.0, -1.0)),
        dict(t=0.62, grip=(1.72, 1.55, 0.5), blade=(0.55, 0.28, 0.79), edge=(0.0, 0.0, -1.0)),
        dict(
            t=0.86,
            grip=(-1.7, 1.1, -1.2),
            blade=(-0.95, -0.1, 0.3),
            seg="strike",
            via=[dict(grip=(1.3, 1.4, -1.6), blade=(0.45, 0.1, -0.9)), dict(grip=(0.4, 1.25, -2.5), blade=(-0.3, 0.0, -1.0))],
        ),
        dict(t=1.02, grip=(-1.75, 1.0, -0.95), blade=(-0.85, -0.15, 0.5), edge=None, seg="out"),
        dict(t=1.2, grip=(0.4, 0.45, -1.4), blade=(-0.25, -0.35, -0.9), edge=None),
        idle_key(1.4),
    ]
    b = [
        idle_pose(0.0),
        pose(0.5, (-34, 3, 0), (-28, 5, -3), (0.14, -0.3, 0.2), (-0.9, 1.05, -1.1)),
        pose(0.62, (-35, 3, 0), (-29, 5, -3), (0.15, -0.32, 0.22), (-0.9, 1.05, -1.1)),
        pose(0.76, (8, -14, 0), (10, -16, 2), (0.0, -0.6, -0.25), (-1.3, 0.8, 0.4)),
        pose(1.02, (34, -14, 0), (30, -16, 4), (-0.05, -0.66, -0.27), (-1.45, 0.85, 1.0)),
        pose(1.2, (12, -5, 0), (10, -6, 2), (0.0, -0.3, -0.1), (-1.25, 0.45, 0.1)),
        idle_pose(1.4),
    ]
    return dict(name="STANCE_ATK_SWEEP_H1", length=length, loop=False, mask="full", weapon=weapon_track(rolled("STANCE_ATK_SWEEP_H1", held(w, b)), length), body=b, locked=strike_frames(w, length), feet=heavy_feet(length))


def carry(name, length, grip, blade, edge, torso_pitch, swing, sword_swing, lhand=(-1.72, 0.35, -0.3), torso_yaw=-5, twist=4):
    """A looping upper-body carry synced to the gait (CharacterAnimator locks its phase to the leg cycle): at phase 0
    the sword arm is forward and the off arm back, at half phase the reverse; hands rise slightly at the ends of the
    swing; the shoulders turn with the arms (`twist` degrees)."""
    h, q = length / 2, length / 4
    g = np.array(grip, float)
    lh = np.array(lhand, float)

    def wk(t, z, lift):
        return dict(t=t, grip=tuple(g + np.array([0.0, lift, z])), blade=blade, edge=edge)

    w = [wk(0.0, -sword_swing, 0.06), wk(q, 0.0, 0.0), wk(h, sword_swing, 0.06), wk(3 * q, 0.0, 0.0), wk(length, -sword_swing, 0.06)]

    def bk(t, z, lift, yaw):
        return pose(t, (0, 0, 0), (torso_yaw + yaw, torso_pitch, 0), (0, 0, 0), tuple(lh + np.array([0.0, lift, z])))

    b = [bk(0.0, swing, 0.08, twist), bk(q, 0.0, 0.0, 0.0), bk(h, -swing, 0.08, -twist), bk(3 * q, 0.0, 0.0, 0.0), bk(length, swing, 0.08, twist)]
    return dict(name=name, length=length, loop=True, mask="carry", weapon=weapon_track(rolled(name, held(w, b)), length), body=b)


def sword_walk():
    return carry("STANCE_ONEHAND_WALK", 1.0, IDLE_GRIP, IDLE_BLADE, IDLE_EDGE, -6, 0.45, 0.35)


def sword_run():
    """Running (owner 2026-10-09, replacing the trailing-blade run): the sword held low at the side like the walk and
    idle, tip FORWARD and down, the arm bent and swinging with the stride opposite the legs, the tip rising a little as
    the arm comes forward. Same blade direction as the walk, so the walk-to-run blend never turns the blade through
    the body; the off arm pumps at ~90 deg like the unarmed run (Elden Ring study)."""
    length, h, q = 0.7, 0.35, 0.175
    lh = np.array((-1.55, 0.62, -0.5))

    def wk(t, z, lift, tilt):
        return dict(t=t, grip=(1.6, 0.6 + lift, -0.62 + z), blade=tuple(unit((0.12, -0.38 + tilt, -0.92))), edge=IDLE_EDGE)

    w = [wk(0.0, -0.38, 0.1, 0.1), wk(q, 0.0, 0.0, 0.0), wk(h, 0.36, 0.06, -0.06), wk(3 * q, 0.0, 0.0, 0.0), wk(length, -0.38, 0.1, 0.1)]

    def bk(t, z, lift, yaw):
        return pose(t, (0, 0, 0), (-5 + yaw, -12, 0), (0, 0, 0), tuple(lh + np.array([0.0, lift, z])))

    b = [bk(0.0, 0.55, 0.08, 6), bk(q, 0.0, 0.0, 0.0), bk(h, -0.55, 0.12, -6), bk(3 * q, 0.0, 0.0, 0.0), bk(length, 0.55, 0.08, 6)]
    return dict(name="STANCE_ONEHAND_RUN", length=length, loop=True, mask="carry", weapon=weapon_track(rolled("STANCE_ONEHAND_RUN", held(w, b)), length), body=b)


def sword_sprint():
    """Sprint tuck (owner design 2026-10-08): the right hand brings the sword across to the front-left of the waist,
    the blade angled down and back past the left hip, the left hand cupping the hilt from underneath."""
    length = 0.55
    h = length / 2
    blade = (-0.9, -0.4, 0.35)

    def wkey(t, dy):
        return dict(t=t, grip=(-0.2, 0.7 + dy, -1.05), blade=blade, edge=(0.0, 1.0, 0.0))

    def lhand(g):
        hilt = np.array(g, float) + unit(blade) * -0.5
        return tuple(hilt + np.array([0.0, -0.18, 0.05]))

    w = held([wkey(0.0, 0.0), wkey(h, -0.05), wkey(length, 0.0)], [pose(0.0, (0, 0, 0), (14, -15, 0), (0, 0, 0), (0, 0, 0))])
    b = []
    for t, dy in ((0.0, 0.0), (h, -0.05), (length, 0.0)):
        g = [k for k in w if abs(k["t"] - t) < 1e-9][0]["grip"]
        b.append(pose(t, (0, 0, 0), (14 + (2 if dy else -2), -15, 0), (0, 0, 0), lhand(g), head=(-14, 9, 0)))
    return dict(name="STANCE_ONEHAND_SPRINT", length=length, loop=True, mask="carry", weapon=weapon_track(rolled("STANCE_ONEHAND_SPRINT", w), length), body=b)


def sword_lockon():
    return carry("STANCE_ONEHAND_LOCKON", 1.6, (1.35, 0.68, -1.0), (-0.25, 0.2, -0.95), (0.0, 0.98, 0.2), -8, 0.04, 0.02, lhand=(-1.45, 0.55, -0.7), torso_yaw=-10, twist=1)




# === the two-hand sword moveset ===============================================================================
# Frame study "Two-handed" (SWORD_FRAME_STUDY.md): an UPRIGHT guard in front of the right side, both hands on the hilt
# at waist to low-chest height, the body turned right so the left shoulder can reach; wider, deeper stance than one
# hand. Lights: raise and drive DOWN diagonally to low left out of a very wide low lunge, then a wide low sweep back
# across to the right, then back to the guard. Heavy: crouch drawn back, a big lunging two-handed drive at full
# stretch, held, rise to the guard. The weapon keys place the right fist; two_hands() puts the left hand 0.7 lower on
# the hilt (the body keys' lhand is ignored for these clips).

SW2_IDLE = "STANCE_SWORD2H_IDLE"
SW2_FEET = {"L": (-0.85, REST_FEET["L"][1], -0.55), "R": (0.85, REST_FEET["R"][1], 0.45)}  # wide, off-hand foot leads
SW2_GRIP = (0.55, 1.1, -1.2)  # right fist in front of the right hip, chest height, far enough out that the hilt clears the body
SW2_BLADE = (0.1, 0.9, -0.42)  # upright, tip forward
SW2_EDGE = (0.0, 0.42, 0.9)
SW2_HIPS, SW2_TORSO, SW2_HIP_T = (-15, 0, 0), (-20, -3.5, 0), (0.05, -0.22, 0.05)  # turned right so the left arm reaches the hilt
SW2_LHAND = (0.3, 0.3, -0.9)  # required by pose() but unused: two_hands() puts the left hand on the hilt


def sw2_pose(t):
    return pose(t, SW2_HIPS, SW2_TORSO, SW2_HIP_T, SW2_LHAND)


def sw2_key(t, **w):
    return dict(t=t, grip=SW2_GRIP, blade=SW2_BLADE, edge=SW2_EDGE, exact=True, free=True, **w)


def sw2_clip(name, length, w, b, **extra):
    track = weapon_track(rolled(name, held(w, b)), length)
    c = dict(name=name, length=length, loop=False, mask="full", weapon=track, grip=GRIP_TWO, idle=SW2_IDLE, hands=two_hands(track), body=b)
    c.update(extra)
    return c


def sword2h_idle():
    """Upright two-handed guard, wide staggered stance, knees soft; a slow breath."""
    length = 2.0
    w = [sw2_key(0.0), dict(t=1.0, grip=(0.55, 1.05, -1.22), blade=SW2_BLADE, edge=SW2_EDGE, free=True), sw2_key(2.0)]
    b = [sw2_pose(0.0), pose(1.0, SW2_HIPS, (-20, -4.5, 0), (0.05, -0.25, 0.05), SW2_LHAND), sw2_pose(2.0)]
    feet = feet_track(length, (0.0, 1.0, 0.0), [], start=SW2_FEET)
    return sw2_clip(SW2_IDLE, length, w, b, loop=True, feet=feet)


def sword2h_l1():
    """Raise over the right shoulder (body coiled right, weight back), then a very wide low LEFT-foot lunge drives the
    blade DOWN diagonally across the front to low left with both hands, the body turning through; draw back up."""
    name, length = "STANCE_ATK_SWEEP2H_L1", 1.0
    w, b = sw2_l1_keys()
    step = STEPS["SWEEP2H_L1"]
    d = step[2]
    feet = feet_track(length, step, [("L", 0.34, 0.5, (-0.95, -2.1), 0.35), ("L", 0.72, 0.86, (SW2_FEET["L"][0], -d + SW2_FEET["L"][2]), 0.25), ("R", 0.86, 0.98, (SW2_FEET["R"][0], -d + SW2_FEET["R"][2]), 0.18)], start=SW2_FEET)
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), feet=feet)


SW2_WIND_T = 0.34  # 2H L1's loaded wind-up key: 2H L3 ends in it


def sw2_l1_keys():
    """2H L1's weapon and body keys (2H L3 reads its wind-up from them)."""
    w = [
        sw2_key(0.0),
        dict(t=0.14, grip=(0.75, 1.75, -0.75), blade=(0.35, 0.93, 0.05), edge=None, free=True),
        dict(t=0.28, grip=(0.9, 2.05, -0.15), blade=(0.4, -0.12, 0.91), edge=(0.0, 0.99, 0.13), free=True),  # loaded: high over the right shoulder, blade back
        dict(t=0.34, grip=(0.9, 2.1, -0.1), blade=(0.4, -0.17, 0.9), edge=(0.0, 0.98, 0.18), free=True),
        dict(
            t=0.6,
            grip=(-0.75, -0.2, -1.75),
            blade=(-0.7, -0.22, -0.68),
            free=True,
            seg="strike",
            decel=0.35,
            via=[
                dict(grip=(1.0, 2.25, -0.85), blade=(0.4, 0.7, 0.6), free=True),  # comes over, blade still cocked back
                dict(grip=(0.4, 1.65, -1.75), blade=(0.25, 0.95, -0.2), free=True),  # blade upright, driving down
                dict(grip=(-0.15, 0.75, -2.2), blade=(-0.3, 0.3, -0.9), free=True),  # contact: full stretch, chest height
            ],
        ),
        dict(t=0.7, grip=(-0.8, -0.25, -1.65), blade=(-0.72, -0.25, -0.65), edge=None, seg="out", free=True),  # finished low left
        dict(t=0.78, grip=(-0.3, 0.3, -1.6), blade=(-0.45, 0.3, -0.84), edge=None, free=True),
        dict(t=0.88, grip=(0.3, 0.8, -1.35), blade=(0.03, 0.85, -0.53), edge=None, free=True),
        sw2_key(1.0),
    ]
    b = [
        sw2_pose(0.0),
        pose(0.14, (-22, 2, 0), (-20, 0, -2), (0.08, -0.3, 0.08), SW2_LHAND),
        pose(0.28, (-26, 2, 0), (-18, 0, -4), (0.1, -0.3, 0.08), SW2_LHAND),
        pose(0.34, (-27, 2, 0), (-19, 1, -4), (0.11, -0.31, 0.09), SW2_LHAND),
        pose(0.42, (-14, -8, 0), (-10, -10, -1), (0.05, -0.5, 0.05), SW2_LHAND),
        pose(0.5, (8, -18, 0), (8, -24, 3), (-0.05, -0.68, -0.12), SW2_LHAND),
        pose(0.6, (22, -20, 0), (18, -28, 4), (-0.1, -0.74, -0.08), SW2_LHAND),
        pose(0.62, (23, -20, 0), (19, -28, 4), (-0.1, -0.74, -0.08), SW2_LHAND),
        pose(0.7, (18, -17, 0), (14, -23, 3), (-0.08, -0.68, -0.06), SW2_LHAND),
        pose(0.84, (-2, -8, 0), (-10, -12, 1), (0.0, -0.42, 0.0), SW2_LHAND),
        sw2_pose(1.0),
    ]
    return w, b


def sw2_wind():
    """(weapon key, exact orientation, body key) of 2H L1's wind-up, as L1's own track resolves the orientation."""
    w, b = sw2_l1_keys()
    k = next(x for x in w if abs(x["t"] - SW2_WIND_T) < 1e-9)
    ref = sword2h_l1()["weapon"][int(SW2_WIND_T * FPS)][0]
    body = next(x for x in b if abs(x["t"] - SW2_WIND_T) < 1e-9)
    return k, nearest_sign(weapon_frame(k["blade"], k["edge"]), ref), body


def sword2h_l2():
    """From the low-left finish the blade is cocked back to the left, then a wide LOW sweep carries it across to the
    right at full stretch as the body unwinds and the rear foot steps wide; held extended, THEN back to the guard."""
    name, length = "STANCE_ATK_SWEEP2H_L2", 1.0
    w0, b0, f0 = chain_start(sword2h_l1, 0.62)
    w = [
        w0,
        dict(t=0.2, grip=(-0.8, 0.0, -1.8), blade=(-0.92, -0.15, -0.36), edge=(-0.36, 0.0, 0.93), free=True),  # cocked back to the left, low
        dict(
            t=0.52,
            grip=(1.25, 0.25, -0.85),
            blade=(0.95, -0.12, 0.28),
            free=True,
            seg="strike",
            decel=0.3,
            via=[
                dict(grip=(-0.75, 0.15, -1.85), blade=(-0.8, -0.18, -0.57), free=True),
                dict(grip=(0.2, 0.2, -2.2), blade=(-0.05, -0.2, -0.98), free=True),  # contact: centre line, thigh height, full stretch
                dict(grip=(1.05, 0.25, -1.75), blade=(0.65, -0.15, -0.74), free=True),  # still cutting, round to the right
            ],
        ),
        dict(t=0.62, grip=(1.2, 0.3, -0.8), blade=(0.96, -0.08, 0.27), edge=None, seg="out", free=True),  # slice complete, held out right
        dict(t=0.82, grip=(0.45, 0.75, -1.2), blade=(0.15, 0.75, -0.64), edge=None, free=True),
        sw2_key(1.0),
    ]
    b = [
        b0,
        pose(0.2, (18, -16, 0), (14, -20, 3), (-0.08, -0.7, -0.05), SW2_LHAND),
        pose(0.3, (14, -16, 0), (10, -20, 2), (-0.05, -0.72, -0.05), SW2_LHAND),
        pose(0.4, (-10, -16, 0), (-14, -20, 0), (0.05, -0.72, -0.05), SW2_LHAND),
        pose(0.52, (-32, -14, 0), (-34, -16, -2), (0.15, -0.68, -0.02), SW2_LHAND),
        pose(0.62, (-35, -13, 0), (-36, -15, -2), (0.16, -0.64, 0.0), SW2_LHAND),
        pose(0.8, (-12, -6, 0), (-14, -10, -1), (0.06, -0.38, 0.03), SW2_LHAND),
        sw2_pose(1.0),
    ]
    step = STEPS["SWEEP2H_L2"]
    d = step[2]
    feet = feet_track(length, step, [("R", 0.14, 0.34, (1.1, -0.95), 0.3), ("L", 0.66, 0.8, (SW2_FEET["L"][0], -d + SW2_FEET["L"][2]), 0.22), ("R", 0.8, 0.94, (SW2_FEET["R"][0], -d + SW2_FEET["R"][2]), 0.18)], start=f0)
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP2H_L1", 0.62), feet=feet)


def sword2h_l3():
    """Rising cut on the sword side (rule 14: L2 ends low right and L1 winds up high right, so L3 never crosses back):
    from L2's low-right finish the blade dips and scoops forward to the centre line low, then a rising two-handed cut
    drives it up through the front and on over the right shoulder, the body turning back to the front and rising out
    of the lunge; the cut carries straight into the pose 2H L1 winds up through, and (if nothing follows) the sword
    comes down into the upright guard."""
    name, length = "STANCE_ATK_SWEEP2H_L3", 1.05
    w0, b0, f0 = chain_start(sword2h_l2, 0.62)
    wk, _, wb = sw2_wind()  # the blade arrives just outside L1's wind-up and settles into it (same roll, see note)
    w = [
        w0,
        dict(t=0.1, grip=(1.25, 0.15, -0.85), blade=(0.9, -0.3, 0.3), edge=None, free=True),  # tip lowered, gathering  # tip lowered, the wrists turning the blade over
        dict(
            t=SW2_L3_WIND_T,
            grip=(1.0, 2.15, -0.15),
            blade=(0.58, -0.12, 0.8),  # out wide of the right upper arm (the blade cleared it by -0.07 arriving at L1's own)
            free=True,
            seg="strike",
            decel=0.4,  # the cut carries on over the right shoulder and settles into L1's wind-up
            via=[
                dict(grip=(1.0, 0.25, -1.75), blade=(0.6, -0.4, -0.7), free=True),  # scooping forward low on the right
                dict(grip=(0.35, 0.85, -2.2), blade=(0.0, 0.15, -0.99), free=True),  # contact: centre line, rising, full stretch
                dict(grip=(0.85, 1.6, -1.6), blade=(0.45, 0.8, -0.4), free=True),  # still cutting, up to the right
                dict(grip=(1.15, 2.25, -0.7), blade=(0.7, 0.6, 0.38), free=True),  # over the right shoulder, carried out wide of it
                dict(grip=(1.1, 2.2, -0.3), blade=(0.75, 0.15, 0.65), free=True),  # still wide, settling back
            ],
        ),
        dict(t=0.6, grip=wk["grip"], blade=wk["blade"], edge=None, free=True),  # settled into L1's wind-up
        dict(t=0.82, grip=(0.75, 1.75, -0.75), blade=(0.35, 0.93, 0.05), edge=None, seg="in", free=True),  # (stopping after L3) down the way L1 rises
        sw2_key(1.05, seg="out"),
    ]
    wb = {k: v for k, v in wb.items() if k != "t"}
    b = [
        b0,
        pose(0.1, (-36, -14, 0), (-37, -16, -2), (0.16, -0.66, 0.0), SW2_LHAND),
        pose(0.28, (-8, -14, 0), (-6, -17, 0), (0.05, -0.6, -0.15), SW2_LHAND),
        dict(wb, t=0.5),
        dict(wb, t=0.6),
        pose(0.82, (-22, 2, 0), (-20, 0, -2), (0.08, -0.3, 0.08), SW2_LHAND),
        sw2_pose(1.05),
    ]
    step = STEPS["SWEEP2H_L3"]
    d = step[2]
    steps = [("R", 0.3, 0.5, (SW2_FEET["R"][0], SW2_FEET["R"][2] - d), 0.25), ("L", 0.44, 0.58, (SW2_FEET["L"][0], SW2_FEET["L"][2] - d), 0.15)]
    feet = feet_track(length, step, steps, start=f0)
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP2H_L2", 0.62), feet=feet)


SW2_L3_WIND_T = 15 / FPS  # 2H L3 arrives in L1's wind-up on a frame


def sword2h_h1():
    """Heavy: sink into a deep crouch with the blade drawn back low (weight on the rear leg), a held beat, then a big
    LEFT-foot lunge drives it forward with both hands at full stretch, rising to level; held, then up into the guard."""
    name, length = "STANCE_ATK_SWEEP2H_H1", 1.4
    w = [
        sw2_key(0.0),
        dict(t=0.3, grip=(0.3, 0.3, -1.3), blade=(0.4, -0.28, -0.87), edge=(0.0, 0.95, -0.31), free=True),  # drawn back low to the hips, tip forward and low
        dict(t=0.6, grip=(0.32, 0.25, -1.27), blade=(0.42, -0.3, -0.86), edge=(0.0, 0.94, -0.33), free=True),
        dict(
            t=0.8,
            grip=(0.05, 0.68, -2.8),
            blade=(-0.02, 0.06, -1.0),
            free=True,
            seg="strike",
            decel=0.35,
            via=[dict(grip=(0.25, 0.4, -2.1), blade=(0.18, -0.08, -0.98), free=True)],  # contact: driving through, rising to level
        ),
        dict(t=1.05, grip=(0.05, 0.66, -2.76), blade=(-0.02, 0.08, -1.0), edge=None, seg="out", free=True),  # held at full stretch
        dict(t=1.27, grip=(0.25, 0.75, -1.6), blade=(0.03, 0.6, -0.8), edge=None, free=True),
        sw2_key(1.4),
    ]
    b = [
        sw2_pose(0.0),
        pose(0.3, (-6, 3, 0), (-4, -26, -2), (0.06, -0.58, 0.12), SW2_LHAND),
        pose(0.6, (-7, 4, 0), (-5, -28, -2), (0.07, -0.62, 0.15), SW2_LHAND),
        pose(0.7, (-3, -10, 0), (-2, -20, 0), (0.03, -0.64, 0.0), SW2_LHAND),
        pose(0.8, (2, -18, 0), (0, -26, 0), (-0.04, -0.78, -0.3), SW2_LHAND),
        pose(1.05, (3, -19, 0), (1, -27, 0), (-0.05, -0.8, -0.32), SW2_LHAND),
        pose(1.27, (-8, -10, 0), (-14, -14, 0), (0.02, -0.45, -0.02), SW2_LHAND),
        sw2_pose(1.4),
    ]
    step = STEPS["SWEEP2H_H1"]
    d = step[2]
    feet = feet_track(
        length,
        step,
        [("L", 0.6, 0.78, (-0.95, -2.3), 0.4), ("R", 0.74, 0.92, (0.85, -0.3), 0.12), ("L", 1.1, 1.24, (SW2_FEET["L"][0], -d + SW2_FEET["L"][2]), 0.25), ("R", 1.24, 1.36, (SW2_FEET["R"][0], -d + SW2_FEET["R"][2]), 0.18)],
        start=SW2_FEET,
    )
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), feet=feet)


def sword2h_h2():
    """Second two-handed heavy (a second press after H1): from the held drive the blade is lifted up and back over the
    head as the body rises and leans back (the rear foot stepping up), a held beat with the sword loaded behind the
    head, then a deep LEFT-foot lunge brings it over the top in a big vertical chop down the centre line; the impact is
    held low in front before the stance rises back into the upright guard."""
    name, length = "STANCE_ATK_SWEEP2H_H2", 1.4
    w0, b0, f0 = chain_start(sword2h_h1, 1.05)
    w = [
        w0,
        dict(t=0.24, grip=(0.85, 1.9, -1.2), blade=(0.35, 0.92, -0.2), edge=(0.0, 0.3, 0.95), seg="in", free=True),  # lifting: the tip rises past upright
        dict(t=0.42, grip=(0.85, 2.05, -0.15), blade=(0.4, -0.12, 0.91), edge=(0.0, 0.99, 0.13), seg="out", free=True),  # loaded: high over the right shoulder, blade back (as 2H L1 winds up)
        dict(t=0.54, grip=(0.9, 2.1, -0.1), blade=(0.4, -0.17, 0.9), edge=(0.0, 0.98, 0.18), free=True),  # the held beat of a heavy
        dict(
            t=0.8,
            grip=(0.15, -0.35, -2.3),
            blade=(0.0, -0.25, -0.97),
            free=True,
            seg="strike",
            decel=0.35,
            via=[
                dict(grip=(0.55, 2.85, -0.7), blade=(0.05, 0.1, 0.99), free=True),  # over the top, blade still cocked back
                dict(grip=(0.2, 1.45, -2.25), blade=(0.0, 0.9, -0.43), free=True),  # contact: driving down, full stretch
            ],
        ),
        dict(t=1.0, grip=(0.15, -0.4, -2.25), blade=(0.0, -0.27, -0.96), edge=None, seg="out", free=True),  # impact held
        dict(t=1.12, grip=(0.3, 0.4, -1.75), blade=(0.04, 0.55, -0.83), edge=None, seg="in", free=True),
        sw2_key(1.28, seg="out"),  # in the guard early: the arms settle into it
        sw2_key(1.4),
    ]
    b = [
        b0,
        pose(0.24, (-12, -6, 0), (-12, -8, -2), (0.04, -0.5, -0.05), SW2_LHAND),
        pose(0.42, (-25, 4, 0), (-19, 5, -4), (0.1, -0.28, 0.15), SW2_LHAND),
        pose(0.54, (-26, 4, 0), (-20, 6, -4), (0.11, -0.27, 0.17), SW2_LHAND),
        pose(0.64, (-6, -6, 0), (-4, -6, 0), (0.03, -0.5, 0.0), SW2_LHAND),
        pose(0.8, (2, -20, 0), (0, -30, 0), (-0.04, -0.82, -0.32), SW2_LHAND),
        pose(1.0, (3, -21, 0), (1, -31, 0), (-0.05, -0.84, -0.34), SW2_LHAND),
        pose(1.2, (-8, -10, 0), (-14, -14, 0), (0.02, -0.45, -0.02), SW2_LHAND),
        sw2_pose(1.4),
    ]
    step = STEPS["SWEEP2H_H2"]
    d = step[2]
    lz = f0["L"][2]  # H1 left the lead foot planted out in front
    steps = [("R", 0.14, 0.4, (SW2_FEET["R"][0], lz + 1.6), 0.2), ("L", 0.5, 0.68, (-0.95, lz - d), 0.4)]
    steps += [("L", 1.04, 1.18, (SW2_FEET["L"][0], SW2_FEET["L"][2] - d), 0.25), ("R", 1.2, 1.32, (SW2_FEET["R"][0], SW2_FEET["R"][2] - d), 0.18)]
    feet = feet_track(length, step, steps, start=f0)
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), chain_from=("STANCE_ATK_SWEEP2H_H1", 1.05), feet=feet)


def carry2h(name, length, grip, blade, edge, torso_pitch, sway, lift=0.05, torso_yaw=-30, twist=3):
    """A two-handed carry loop synced to the gait: no opposite arm swing (both hands are on the hilt); the hands sway
    together fore-aft with the steps and the shoulders turn a little with them."""
    h, q = length / 2, length / 4
    g = np.array(grip, float)

    def wk(t, z, dy):
        return dict(t=t, grip=tuple(g + np.array([0.0, dy, z])), blade=blade, edge=edge, free=True)

    w = [wk(0.0, -sway, lift), wk(q, 0.0, 0.0), wk(h, sway, lift), wk(3 * q, 0.0, 0.0), wk(length, -sway, lift)]

    def bk(t, yaw):
        return pose(t, (0, 0, 0), (torso_yaw + yaw, torso_pitch, 0), (0, 0, 0), SW2_LHAND)

    b = [bk(0.0, twist), bk(q, 0.0), bk(h, -twist), bk(3 * q, 0.0), bk(length, twist)]
    return sw2_clip(name, length, w, b, loop=True, mask="carry")


def sword2h_walk():
    return carry2h("STANCE_SWORD2H_WALK", 1.0, (0.5, 1.2, -1.25), (0.05, 0.97, -0.25), (0.0, 0.25, 0.97), -8, 0.1)


def sword2h_run():
    return carry2h("STANCE_SWORD2H_RUN", 0.7, (0.6, 1.25, -1.3), (0.05, 0.97, -0.25), (0.0, 0.25, 0.97), -12, 0.15, lift=0.08, twist=5)


def sword2h_sprint():
    """Sprint: the sword carried low with both hands, hilt in front of the right hip, the blade trailing down and back
    outside the right leg."""
    return carry2h("STANCE_SWORD2H_SPRINT", 0.55, (0.75, 0.75, -1.5), (0.81, -0.2, 0.55), (0.0, 0.94, 0.34), -16, 0.06, lift=0.06, torso_yaw=-20, twist=2)


def sword2h_lockon():
    return carry2h("STANCE_SWORD2H_LOCKON", 1.6, (0.5, 1.2, -1.35), (0.05, 0.97, -0.25), (0.0, 0.25, 0.97), -10, 0.03, lift=0.02, torso_yaw=-30, twist=1)




# === jump attacks (build spec §7.10) ============================================================================
# Started in the air: the legs are tucked under the body, the cut comes down as the character falls, and the feet
# land on the strike (a default jump is ~0.5 s in the air, so a press near the apex lands ~0.25-0.35 s later). The
# landing is absorbed in a deep crouch over the impact, then the stance draws back up. No locomotion step: the air
# drift is the attack's Movement.SpeedMultiplier, so STEPS has no entry and the feet never slide.

AIR_STEP = (0.0, 1.0, 0.0)


def air_feet(length, land_t, start, land, recover):
    """Per-frame ankle targets: tucked up under the body from t = 0, reaching down to the `land` positions ((x, z)
    per foot) at land_t, then the `recover` steps (feet_track steps) back to the stance."""
    tuck = {"L": (start["L"][0] * 0.7, start["L"][1] + 0.95, start["L"][2] - 0.35), "R": (start["R"][0] * 0.75, start["R"][1] + 0.7, start["R"][2] + 0.25)}
    touch = {f: (land[f][0], start[f][1], land[f][1]) for f in ("L", "R")}
    after = feet_track(length, AIR_STEP, recover, start=touch)
    reach = 0.1  # seconds the legs take to reach down for the ground
    out = []
    for i, frame in enumerate(after):
        t = i / FPS
        if t >= land_t:
            out.append(frame)
            continue
        u = min(1.0, t / 0.08)  # tuck in quickly from the take-off pose
        e = u * u * (3 - 2 * u)
        v = max(0.0, min(1.0, (t - (land_t - reach)) / reach))
        d = v * v * (3 - 2 * v)
        row = {}
        for f in ("L", "R"):
            a = np.array(start[f], float) + (np.array(tuck[f], float) - np.array(start[f], float)) * e
            row[f] = tuple(float(x) for x in a + (np.array(touch[f], float) - a) * d)
        out.append(row)
    return out


def sword_jl():
    """Jump light, one hand: in the air the sword whips up over the right shoulder (body arched, off arm forward),
    then cuts DOWN diagonally to low left as the character drops, landing on the left foot into a crouch."""
    name, length = "STANCE_ATK_SWEEP_JL", 0.85
    w = [
        idle_key(0.0),
        dict(t=0.1, grip=(1.7, 1.55, -0.45), blade=(0.35, 0.93, 0.1), edge=None, free=True),
        dict(t=0.2, grip=(1.0, 2.9, 1.12), blade=(-0.1, -0.52, 0.85), edge=(0.0, 0.85, 0.52), free=True),  # loaded behind the shoulder
        dict(
            t=0.38,
            grip=(-0.35, -0.55, -2.3),
            blade=(-0.2, -0.3, -0.93),
            free=True,
            seg="strike",
            via=[
                dict(grip=(1.1, 3.0, -0.3), blade=(-0.05, 0.2, 0.98), free=True),
                dict(grip=(0.8, 2.1, -2.05), blade=(-0.08, 0.98, -0.15), free=True),
                dict(grip=(0.4, 0.9, -2.75), blade=(-0.1, 0.55, -0.83), free=True),  # contact as the feet land
            ],
        ),
        dict(t=0.48, grip=(-0.42, -0.5, -2.2), blade=(-0.22, -0.26, -0.94), edge=None, seg="out", free=True),
        dict(t=0.66, grip=(1.4, 0.62, -1.5), blade=(-0.1, 0.12, -0.99), edge=None, free=True),
        idle_key(length),
    ]
    b = [
        pose(0.0, IDLE_HIPS, IDLE_TORSO, (0, 0.05, 0), IDLE_LHAND),
        pose(0.1, (-15, 6, 0), (-14, 6, -2), (0.05, 0.05, 0.1), (-1.2, 1.0, -1.2)),
        pose(0.2, (-24, 8, 0), (-22, 12, -4), (0.1, 0.05, 0.2), (-0.6, 1.4, -1.6)),
        pose(0.29, (-6, -6, 0), (-4, -6, 0), (0.05, -0.05, 0.05), (-1.6, 0.5, -1.0)),
        pose(0.36, (10, -18, 0), (12, -24, 2), (0, -0.45, -0.2), (-1.6, 0.4, 0.6)),
        pose(0.44, (14, -20, 0), (14, -27, 3), (-0.02, -0.64, -0.22), (-1.1, 1.0, 1.2)),
        pose(0.54, (12, -16, 0), (11, -20, 2), (-0.02, -0.55, -0.18), (-1.2, 0.9, 1.2)),
        pose(0.68, (6, -6, 0), (4, -7, 1), (0, -0.28, -0.08), (-1.5, 0.3, 0.5)),
        idle_pose(length),
    ]
    feet = air_feet(length, 0.32, IDLE_FEET, {"L": (-0.6, -1.0), "R": (0.65, 0.5)}, [("L", 0.6, 0.72, (IDLE_FEET["L"][0], IDLE_FEET["L"][2]), 0.2), ("R", 0.7, 0.8, (IDLE_FEET["R"][0], IDLE_FEET["R"][2]), 0.15)])
    return dict(name=name, length=length, loop=False, mask="full", weapon=weapon_track(rolled(name, held(w, b)), length), body=b, locked=strike_frames(w, length), feet=feet)


def sword_jh():
    """Jump heavy, one hand: the sword swings up and behind the head while the body arches back at the top of the
    jump, then it comes over and slams straight down the centre as the character lands in a deep crouch; held."""
    name, length = "STANCE_ATK_SWEEP_JH", 1.15
    w = [
        idle_key(0.0),
        dict(t=0.14, grip=(1.6, 1.5, -0.1), blade=(0.3, 0.75, 0.58), edge=(0.0, 0.6, -0.8)),
        dict(t=0.3, grip=(1.0, 2.85, 0.55), blade=(0.0, -0.32, 0.95), edge=(0.0, 0.95, 0.32), free=True),  # loaded overhead
        dict(
            t=0.48,
            grip=(0.85, -0.75, -2.5),
            blade=(0.0, -0.1, -1.0),
            free=True,
            seg="strike",
            via=[
                dict(grip=(1.14, 3.04, -0.62), blade=(0.0, 0.0, 1.0)),
                dict(grip=(0.86, 1.1, -3.0), blade=(0.0, 0.95, -0.32), free=True),  # contact as the feet land
            ],
        ),
        dict(t=0.66, grip=(0.8, -0.8, -2.5), blade=(0.0, -0.12, -0.99), edge=None, seg="out", free=True),  # impact held
        dict(t=0.92, grip=(1.4, 0.5, -1.6), blade=(-0.1, 0.12, -0.99), edge=None, free=True),
        idle_key(length),
    ]
    b = [
        pose(0.0, IDLE_HIPS, IDLE_TORSO, (0, 0.05, 0), IDLE_LHAND),
        pose(0.14, (-10, 4, 0), (-8, 8, 0), (0.05, 0.1, 0.1), (-1.1, 1.2, -1.5)),
        pose(0.3, (-13, 10, 0), (-7, 16, 0), (0.08, 0.15, 0.3), (-1.0, 2.1, -1.0)),
        pose(0.38, (-3, -4, 0), (-1.5, -4, 0), (0.04, 0.0, 0.04), (-1.7, 0.3, -0.7)),
        pose(0.46, (6, -18, 0), (4, -22, 0), (0, -0.6, -0.25), (-1.76, 0.35, 0.35)),
        pose(0.54, (8, -22, 0), (5, -26, 0), (0, -0.85, -0.3), (-1.85, 0.9, 0.45)),
        pose(0.66, (8, -21, 0), (5, -25, 0), (0, -0.82, -0.3), (-1.65, 1.0, 0.45)),
        pose(0.92, (4, -8, 0), (2, -8, 0), (0, -0.35, -0.12), (-1.66, 0.26, 0.36)),
        idle_pose(length),
    ]
    feet = air_feet(length, 0.42, IDLE_FEET, {"L": (-0.6, -1.6), "R": (0.7, 0.6)}, [("L", 0.86, 0.98, (IDLE_FEET["L"][0], IDLE_FEET["L"][2]), 0.22), ("R", 0.98, 1.08, (IDLE_FEET["R"][0], IDLE_FEET["R"][2]), 0.15)])
    return dict(name=name, length=length, loop=False, mask="full", weapon=weapon_track(rolled(name, held(w, b)), length), body=b, locked=strike_frames(w, length), feet=feet)


def sword2h_jl():
    """Jump light, two hands: raised high over the right shoulder in the air, then driven down diagonally to low
    left with both hands as the character lands wide and low."""
    name, length = "STANCE_ATK_SWEEP2H_JL", 0.95
    w = [
        sw2_key(0.0),
        dict(t=0.1, grip=(0.75, 1.75, -0.75), blade=(0.35, 0.93, 0.05), edge=None, free=True),
        dict(t=0.2, grip=(0.9, 2.1, -0.1), blade=(0.4, -0.17, 0.9), edge=(0.0, 0.98, 0.18), free=True),
        dict(
            t=0.4,
            grip=(-0.75, -0.4, -1.7),
            blade=(-0.7, -0.3, -0.65),
            free=True,
            seg="strike",
            decel=0.35,
            via=[
                dict(grip=(1.0, 2.25, -0.85), blade=(0.4, 0.7, 0.6), free=True),
                dict(grip=(0.4, 1.65, -1.75), blade=(0.25, 0.95, -0.2), free=True),
                dict(grip=(-0.15, 0.6, -2.2), blade=(-0.3, 0.3, -0.9), free=True),  # contact as the feet land
            ],
        ),
        dict(t=0.5, grip=(-0.8, -0.45, -1.6), blade=(-0.72, -0.3, -0.62), edge=None, seg="out", free=True),
        dict(t=0.6, grip=(-0.3, 0.2, -1.6), blade=(-0.45, 0.3, -0.84), edge=None, free=True),
        dict(t=0.78, grip=(0.3, 0.8, -1.35), blade=(0.03, 0.85, -0.53), edge=None, free=True),
        sw2_key(length),
    ]
    b = [
        pose(0.0, SW2_HIPS, SW2_TORSO, (0.05, 0.0, 0.05), SW2_LHAND),
        pose(0.1, (-22, 4, 0), (-20, 2, -2), (0.08, 0.0, 0.08), SW2_LHAND),
        pose(0.2, (-27, 4, 0), (-19, 4, -4), (0.11, 0.0, 0.09), SW2_LHAND),
        pose(0.3, (-12, -8, 0), (-9, -10, -1), (0.05, -0.1, 0.05), SW2_LHAND),
        pose(0.4, (20, -18, 0), (16, -26, 4), (-0.08, -0.6, -0.08), SW2_LHAND),
        pose(0.46, (23, -20, 0), (19, -28, 4), (-0.1, -0.78, -0.08), SW2_LHAND),
        pose(0.54, (18, -17, 0), (14, -23, 3), (-0.08, -0.7, -0.06), SW2_LHAND),
        pose(0.7, (-2, -8, 0), (-10, -12, 1), (0.0, -0.42, 0.0), SW2_LHAND),
        sw2_pose(length),
    ]
    feet = air_feet(length, 0.34, SW2_FEET, {"L": (-0.95, -1.2), "R": (0.85, 0.45)}, [("L", 0.66, 0.78, (SW2_FEET["L"][0], SW2_FEET["L"][2]), 0.2), ("R", 0.78, 0.9, (SW2_FEET["R"][0], SW2_FEET["R"][2]), 0.15)])
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), feet=feet)


def sword2h_jh():
    """Jump heavy, two hands: both hands lift the sword high behind the head as the body arches at the top of the
    jump, a held beat, then it slams straight down the centre into the ground as the character lands very low."""
    name, length = "STANCE_ATK_SWEEP2H_JH", 1.25
    w = [
        sw2_key(0.0),
        dict(t=0.16, grip=(0.35, 2.3, -0.75), blade=(0.08, 0.95, 0.3), edge=None, free=True),
        dict(t=0.34, grip=(0.1, 2.95, -0.5), blade=(0.03, 0.55, 0.83), edge=(0.0, 0.83, -0.55), free=True),  # loaded: hands above the forehead, blade up and back
        dict(t=0.4, grip=(0.1, 2.98, -0.47), blade=(0.03, 0.5, 0.87), edge=(0.0, 0.87, -0.5), free=True),
        dict(
            t=0.56,
            grip=(0.1, -0.45, -2.2),
            blade=(0.0, -0.15, -0.99),
            free=True,
            seg="strike",
            decel=0.35,
            via=[
                dict(grip=(0.12, 2.95, -0.8), blade=(0.02, 0.75, 0.66), free=True),  # over the top, blade rising
                dict(grip=(0.15, 1.25, -2.5), blade=(0.0, 0.95, -0.32), free=True),  # contact as the feet land
            ],
        ),
        dict(t=0.8, grip=(0.1, -0.5, -2.2), blade=(0.0, -0.17, -0.99), edge=None, seg="out", free=True),  # into the ground, held
        dict(t=1.05, grip=(0.25, 0.6, -1.5), blade=(0.03, 0.6, -0.8), edge=None, free=True),
        sw2_key(length),
    ]
    b = [
        pose(0.0, SW2_HIPS, SW2_TORSO, (0.05, 0.0, 0.05), SW2_LHAND),
        pose(0.16, (-8, 6, 0), (-6, 8, 0), (0.05, 0.1, 0.08), SW2_LHAND),
        pose(0.34, (-4, 8, 0), (-2, 12, 0), (0.05, 0.15, 0.15), SW2_LHAND),
        pose(0.4, (-4, 9, 0), (-2, 13, 0), (0.05, 0.15, 0.16), SW2_LHAND),
        pose(0.47, (0, -4, 0), (0, -6, 0), (0.0, 0.0, 0.0), SW2_LHAND),
        pose(0.54, (3, -20, 0), (1, -28, 0), (-0.03, -0.66, -0.3), SW2_LHAND),
        pose(0.62, (4, -23, 0), (1, -31, 0), (-0.05, -0.82, -0.35), SW2_LHAND),
        pose(0.8, (3, -22, 0), (1, -30, 0), (-0.05, -0.8, -0.34), SW2_LHAND),
        pose(1.05, (-8, -10, 0), (-14, -14, 0), (0.02, -0.45, -0.02), SW2_LHAND),
        sw2_pose(length),
    ]
    feet = air_feet(length, 0.5, SW2_FEET, {"L": (-0.9, -1.0), "R": (0.9, 0.6)}, [("L", 1.0, 1.12, (SW2_FEET["L"][0], SW2_FEET["L"][2]), 0.2), ("R", 1.12, 1.22, (SW2_FEET["R"][0], SW2_FEET["R"][2]), 0.15)])
    return sw2_clip(name, length, w, b, locked=strike_frames(w, length), feet=feet)


# Running jump stab (owner 2026-10-09): taken off at running pace, the sword is drawn back point-first beside the
# right hip in the air, then driven straight forward and down as the character lands, keeping its momentum (the
# attack's Movement.KeepMomentum); a long lunge landing, then the stance draws back up.


def sword_js():
    name, length = "STANCE_ATK_SWEEP_JS", 0.9
    w = [
        idle_key(0.0),
        dict(t=0.16, grip=(1.45, 0.95, 0.15), blade=(-0.2, 0.08, -0.98), edge=(0.0, 1.0, 0.08), free=True),  # cocked: point forward by the hip
        dict(t=0.2, grip=(1.45, 0.95, 0.2), blade=(-0.2, 0.06, -0.98), edge=(0.0, 1.0, 0.06), free=True),
        dict(t=0.34, grip=(0.35, 0.3, -2.65), blade=(-0.06, -0.24, -0.97), free=True, seg="strike", decel=0.4),  # driven through
        dict(t=0.46, grip=(0.32, 0.25, -2.6), blade=(-0.06, -0.26, -0.96), edge=None, seg="out", free=True),  # held
        dict(t=0.68, grip=(1.35, 0.55, -1.4), blade=(0.0, -0.1, -0.99), edge=None, free=True),
        idle_key(length),
    ]
    b = [
        pose(0.0, IDLE_HIPS, IDLE_TORSO, (0, 0.05, 0), IDLE_LHAND),
        pose(0.16, (-28, 4, 0), (-24, 4, -3), (0.1, 0.05, 0.2), (-1.3, 0.9, -1.1)),
        pose(0.2, (-29, 4, 0), (-25, 4, -3), (0.1, 0.05, 0.2), (-1.25, 0.95, -1.0)),
        pose(0.3, (2, -14, 0), (6, -20, 2), (0, -0.35, -0.2), (-1.6, 0.6, 0.6)),
        pose(0.38, (12, -20, 0), (14, -26, 3), (-0.02, -0.66, -0.3), (-1.5, 0.95, 1.1)),
        pose(0.46, (12, -20, 0), (14, -26, 3), (-0.02, -0.66, -0.3), (-1.45, 0.95, 1.1)),
        pose(0.68, (5, -7, 0), (3, -8, 1), (0, -0.28, -0.08), (-1.55, 0.3, 0.4)),
        idle_pose(length),
    ]
    feet = air_feet(length, 0.32, IDLE_FEET, {"L": (-0.55, -1.9), "R": (0.65, 0.9)}, [("R", 0.62, 0.74, (IDLE_FEET["R"][0], IDLE_FEET["R"][2] - 0.6), 0.2), ("L", 0.72, 0.84, (IDLE_FEET["L"][0], IDLE_FEET["L"][2]), 0.18), ("R", 0.8, 0.88, (IDLE_FEET["R"][0], IDLE_FEET["R"][2]), 0.12)])
    return dict(name=name, length=length, loop=False, mask="full", weapon=weapon_track(rolled(name, held(w, b)), length), body=b, locked=strike_frames(w, length), feet=feet)


def sword2h_js():
    name, length = "STANCE_ATK_SWEEP2H_JS", 1.0
    w = [
        sw2_key(0.0),
        dict(t=0.09, grip=(0.65, 1.0, -1.25), blade=(-0.2, 0.6, -0.77), edge=(0.0, 0.79, 0.61), free=True),  # hands stay out front while the point comes down
        dict(t=0.18, grip=(0.6, 0.85, -1.0), blade=(-0.15, 0.1, -0.98), edge=(0.0, 1.0, 0.1), free=True),  # both hands by the right hip, point forward
        dict(t=0.22, grip=(0.6, 0.85, -0.97), blade=(-0.15, 0.08, -0.99), edge=(0.0, 1.0, 0.08), free=True),
        dict(t=0.38, grip=(0.15, 0.45, -2.35), blade=(-0.04, -0.2, -0.98), edge=(0.0, 0.98, -0.2), free=True, seg="in"),  # driven through (a thrust: no edge leads, so no strike segment)
        dict(t=0.52, grip=(0.13, 0.4, -2.3), blade=(-0.04, -0.22, -0.97), edge=(0.0, 0.97, -0.22), seg="out", free=True),
        dict(t=0.76, grip=(0.35, 0.85, -1.5), blade=(0.05, 0.7, -0.71), edge=None, free=True),
        sw2_key(length),
    ]
    b = [
        pose(0.0, SW2_HIPS, SW2_TORSO, (0.05, 0.0, 0.05), SW2_LHAND),
        pose(0.18, (-18, 3, 0), (-14, 3, -2), (0.08, 0.0, 0.12), SW2_LHAND),
        pose(0.22, (-19, 3, 0), (-15, 3, -2), (0.08, 0.0, 0.13), SW2_LHAND),
        pose(0.32, (-4, -14, 0), (-2, -18, 0), (0.0, -0.4, -0.15), SW2_LHAND),
        pose(0.42, (6, -20, 0), (4, -26, 0), (-0.04, -0.72, -0.3), SW2_LHAND),
        pose(0.52, (6, -20, 0), (4, -26, 0), (-0.04, -0.72, -0.3), SW2_LHAND),
        pose(0.76, (-8, -9, 0), (-14, -12, 0), (0.02, -0.42, -0.04), SW2_LHAND),
        sw2_pose(length),
    ]
    feet = air_feet(length, 0.36, SW2_FEET, {"L": (-0.9, -1.8), "R": (0.85, 0.9)}, [("R", 0.7, 0.82, (SW2_FEET["R"][0], SW2_FEET["R"][2] - 0.6), 0.2), ("L", 0.8, 0.92, (SW2_FEET["L"][0], SW2_FEET["L"][2]), 0.18), ("R", 0.9, 0.98, (SW2_FEET["R"][0], SW2_FEET["R"][2]), 0.12)])
    return sw2_clip(name, length, w, b, feet=feet)


# === sheathe and draw (build spec §7.10) =========================================================================
# The sword rides the LEFT hip (Sword.luau Holster: LowerTorso, Position, Rotation). Upper-body clips over the gait:
# the right hand carries the sword across to the hip and seats it (the server moves the weapon onto the holster at
# Holster.SheatheSwapSeconds), then the arm returns to the unarmed rest; the draw is the reverse (the hand reaches the
# hilt at DrawSwapSeconds and pulls the blade out forward and up into the guard). The hips are not driven, so the
# holster's frame is the LowerTorso at rest, and the torso turns left to bring the right shoulder within reach.

HOLSTER_POS = (-0.95, 0.55, -0.75)  # Sword.luau Holster.Position (LowerTorso frame)
HOLSTER_ROT = (35.0, 78.5, 90.0)  # Sword.luau Holster.Rotation, degrees (CFrame.Angles: Rx Ry Rz): blade down and back, flat against the thigh (owner: edges run with the body)
SHEATHE_SWAP, DRAW_SWAP = 0.35, 0.25  # Holster.SheatheSwapSeconds / DrawSwapSeconds


def rest_key(t, grip=None):
    """The (unseen) weapon held by the unarmed hanging hand: the rig's rest arm, so the sheathe ends and the draw
    starts exactly in the unarmed idle's arm."""
    rw, pw = grip_fk.weapon_world(B.fk({}), dict(rot=(grip or SWORD_GRIP)["rot"], g=(grip or SWORD_GRIP)["g"]))
    return dict(t=t, grip=tuple(float(x) for x in pw), blade=tuple(float(x) for x in rw[:, 1]), edge=tuple(float(x) for x in rw[:, 0]), free=True, exact=True)

REACH_TORSO = {"ONE": (50, -24, 0), "TWO": (57, -29, -5)}  # turned left and leaning so the right hand reaches the hip


def holster_key(t, grip=None):
    """The weapon exactly as it sits in the holster, as a key: the grip point is the hand on the hilt."""
    r = B.rx(HOLSTER_ROT[0]) @ B.ry(HOLSTER_ROT[1]) @ B.rz(HOLSTER_ROT[2])
    root = np.array(HOLSTER_POS, float)
    g = root + r @ np.array((grip or SWORD_GRIP)["g"], float)
    # The hand takes the hilt rolled half a turn about the blade from the seat's own axes. The blade, guard and
    # handle are symmetric about it, so the seat looks identical, and the hand's roll then matches the solved guard:
    # with the seat's own roll, the hand had to flip half a turn on the way to the guard (owner: the draw spun ~180).
    return dict(t=t, grip=tuple(float(x) for x in g), blade=tuple(float(x) for x in r[:, 1]), edge=tuple(-float(x) for x in r[:, 0]), free=True, exact=True)


def reach_pose(t, grip=None, lhand=(-1.5, 0.3, -0.2)):
    torso = REACH_TORSO["TWO" if grip is not None else "ONE"]
    return pose(t, (0, 0, 0), torso, (0, 0, 0), lhand, head=(-torso[0] * 0.6, -torso[1] * 0.5, 0))


def rest_pose(t):
    return pose(t, (0, 0, 0), (0, 0, 0), (0, 0, 0), (-1.5, 0.0, 0.0), head=(0, 0, 0))


def sheathe_clip(name, start_key, start_pose, grip=None):
    length = 0.7
    hk = holster_key(SHEATHE_SWAP, grip)
    w = [
        start_key,
        dict(t=0.18, grip=(0.0, 0.5, -1.25), blade=(-0.85, -0.35, -0.4), edge=None, free=True),  # across the front, tip swinging round the left side
        dict(hk, t=SHEATHE_SWAP - 0.08, grip=tuple(np.array(hk["grip"]) + np.array((0.05, 0.25, -0.35))), edge=None, exact=False),  # lining up with the mouth
        hk,  # seated: the server moves the sword onto the hip here
        dict(hk, t=SHEATHE_SWAP + 0.06),
        rest_key(0.7, grip),  # empty hand back to the side
    ]
    b = [start_pose, reach_pose(0.18, grip), reach_pose(SHEATHE_SWAP, grip), reach_pose(SHEATHE_SWAP + 0.06, grip), rest_pose(0.7)]
    c = dict(name=name, length=length, loop=False, mask="carry", weapon=weapon_track(held(w, b), length), body=b, anchor=("start",), fixed="all")
    if grip is not None:
        c["grip"] = grip
    return c


def draw_clip(name, end_key, end_pose, length=0.72, grip=None, edges=((0.234, 0.513, 0.826), (0.554, -0.669, -0.494))):
    """The draw: reach across, take the hilt at the hip (the server puts the sword in the hand at DRAW_SWAP), pull it
    out along the sheath, then carry it round a set arc AWAY from the body (owner: a free turn spun it ~180 deg, then
    arcs up past the head cut through the body): the tip swings out to the left, sweeps round in front, then settles
    into the guard. The arc keys' edges are pinned (searched) so the
    roll spreads evenly instead of flipping on one frame."""
    hk = holster_key(DRAW_SWAP, grip)
    two = grip is not None
    settle_grip, settle_blade = ((0.6, 1.4, -1.45), (0.12, 0.88, -0.46)) if two else ((1.1, 1.05, -1.25), (0.25, 0.4, -0.88))
    # two hands: the longer hilt behind the fist would sweep into the torso, so the blade points more to the left
    sweep_grip, sweep_blade = ((-0.3, 1.1, -1.7), (-0.85, 0.15, -0.5)) if two else ((-0.3, 1.05, -1.65), (-0.55, 0.15, -0.82))
    b_dir, e_end = unit(settle_blade), np.array(end_key["edge"], float)
    settle_edge = tuple(float(x) for x in unit(e_end - (e_end @ b_dir) * b_dir))
    w = [
        rest_key(0.0, grip),
        dict(hk, t=DRAW_SWAP - 0.06),
        hk,  # hand on the hilt: the server puts the sword in the hand here
        dict(hk, t=DRAW_SWAP + 0.08, grip=tuple(np.array(hk["grip"]) + np.array((0.1, 0.3, -0.45))), edge=None, exact=False),  # pulled out along the sheath
        dict(t=0.42, grip=(-0.8, 1.0, -1.45), blade=(-0.95, -0.05, 0.3), edge=edges[0], free=True, exact=True),  # tip swung OUT to the left, away from the body
        dict(t=0.51, grip=sweep_grip, blade=sweep_blade, edge=edges[1], free=True, exact=True),  # sweeping round in front, tip forward-left
        dict(t=0.61, grip=settle_grip, blade=settle_blade, edge=settle_edge, free=True, exact=True),  # edge pinned to the guard's
        end_key,
    ]
    back = (-1.55, 0.95, 0.85)  # the off arm drawn back and out, clear of the blade leaving the sheath
    b = [rest_pose(0.0), reach_pose(DRAW_SWAP - 0.06, grip), reach_pose(DRAW_SWAP + 0.08, grip, lhand=back), pose(0.5, (0, 0, 0), (12, -2, 0), (0, 0, 0), back), end_pose]
    c = dict(name=name, length=length, loop=False, mask="carry", weapon=weapon_track(held(w, b), length), body=b, anchor=("end",), fixed="all")
    if grip is not None:
        c["grip"] = grip
    return c


def sword_unequip():
    return sheathe_clip("STANCE_ONEHAND_UNEQUIP", idle_key(0.0), idle_pose(0.0))


def sword_draw():
    return draw_clip("STANCE_ONEHAND_EQUIP", idle_key(0.72), idle_pose(0.72))


def sword2h_unequip():
    c = sheathe_clip("STANCE_SWORD2H_UNEQUIP", sw2_key(0.0), sw2_pose(0.0), grip=GRIP_TWO)
    c["idle"] = SW2_IDLE
    return c


def sword2h_draw():
    c = draw_clip("STANCE_SWORD2H_EQUIP", sw2_key(0.72), sw2_pose(0.72), grip=GRIP_TWO, edges=((-0.234, -0.513, -0.826), (0.184, -0.81, -0.556)))
    c["idle"] = SW2_IDLE
    return c


CLIPS = [sword_idle, sword_walk, sword_run, sword_sprint, sword_lockon, sword_draw, sword_unequip, sword_l1, sword_l2, sword_l3, sword_l4, sword_l1r, sword_h1, sword_h2, sword_jl, sword_jh, sword_js]
CLIPS += [sword2h_idle, sword2h_walk, sword2h_run, sword2h_sprint, sword2h_lockon, sword2h_draw, sword2h_unequip]
CLIPS += [sword2h_l1, sword2h_l2, sword2h_l3, sword2h_h1, sword2h_h2, sword2h_jl, sword2h_jh, sword2h_js]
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
        # --only=NAME,NAME re-bakes just those clips (the slow part); every other clip keeps its last bake, and its
        # solved arms (WORK/<name>.arms.json) still anchor the chains and idle returns of the clips being re-baked.
        only = next((set(x.split("=", 1)[1].split(",")) for x in sys.argv if x.startswith("--only=")), None)
        arms = {}
        for name, c in clips.items():  # CLIPS order: the idle, then each chain predecessor, before its successors
            act = actions[name]
            n = round(c["length"] * FPS) + 1
            arms_out = os.path.join(WORK, f"{name}.arms.json")
            if only is not None and name not in only:
                if os.path.isfile(arms_out):
                    with open(arms_out, encoding="utf-8") as fh:
                        arms[name] = json.load(fh)
                continue
            anchors = {}
            idle_name = c.get("idle", "STANCE_ONEHAND_IDLE")
            if not c["loop"] and idle_name in arms:
                idle0 = arms[idle_name][0]
                pinned = c.get("anchor", ("start", "end"))
                if "end" in pinned:
                    anchors[n - 1] = idle0
                src = c.get("chain_from")
                if "start" in pinned:
                    anchors[0] = arms[src[0]][round(src[1] * FPS)] if src else idle0
            apath = os.path.join(WORK, f"{name}.anchors.json")
            with open(apath, "w", encoding="utf-8") as fh:
                json.dump({str(k): v for k, v in anchors.items()}, fh)
            args = [act["dump"], os.path.join(out_dir, f"{name}.rbxmx"), "--name", name, "--rig", "r15", "--mask", act["mask"]]
            args += ["--grip=" + ",".join(str(x) for x in c.get("grip", SWORD_GRIP)["rot"]), "--locked=" + ",".join(str(f) for f in c.get("locked", ()))]
            fixed = "all" if c["loop"] or c["mask"] == "carry" else (f"{n - 1}" if c.get("chain_from") else f"0,{n - 1}")
            fixed = c.get("fixed", fixed)
            args += ["--fixed=" + fixed, "--anchors", apath, "--arms-out", arms_out, "--roll-mode", "near" if "--near" in sys.argv else "free"]
            if c.get("hands"):
                hpath = os.path.join(WORK, f"{name}.hands.json")
                with open(hpath, "w", encoding="utf-8") as fh:
                    json.dump(c["hands"], fh)
                args += ["--hands", hpath]
            if act["loop"]:
                args.append("--loop")
            elif c["mask"] == "full":  # owner 2026-10-09: attacks play slightly faster than authored
                args += ["--speed", str(ATTACK_SPEED)]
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
            names = sorted(a["name"] for a in actions if only is None or a["name"] in only)
            for n in names:
                shutil.copyfile(os.path.join(out_dir, f"{n}.rbxmx"), os.path.join(dest, f"{n}.rbxmx"))
            owned = {a["name"] for a in actions}
            if os.path.isfile(RIG_OWNED):
                with open(RIG_OWNED, encoding="utf-8") as fh:
                    owned |= set(json.load(fh))
            with open(RIG_OWNED, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(sorted(owned), fh, indent=1)
                fh.write("\n")
            print(f"installed {len(names)} rig clips")


if __name__ == "__main__":
    main()
