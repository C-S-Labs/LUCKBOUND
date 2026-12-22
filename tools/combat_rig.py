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

WEAPON_GRIP = None
WEAPON_PARTS = []
BLADE_TIP = 0.0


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


R_REL = None  # selected by configure()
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


# === shared roll tuning ======================================================================================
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


GRIP_TWO = None  # selected by configure()


def two_hands(track, grip=None, *, left_offsets=None):
    """Per-frame hand targets for a two-handed hold, from the weapon track [(R, right grip point)]: the weapon root
    sits Grip.Offset below the right fist, the left hand at weapon-local y = grip["left"].
    left_offsets optionally slides the off hand along the shaft, with one local-Y value per frame."""
    grip = grip or GRIP_TWO
    if grip is None or grip.get("left") is None:
        raise ValueError("A two-hand grip needs a shaft/hilt left-hand offset")
    offsets = list(left_offsets) if left_offsets is not None else [grip["left"]] * len(track)
    if len(offsets) != len(track):
        raise ValueError("left_offsets must supply one weapon-local shaft position per frame")
    out = []
    for (r, gp), left in zip(track, offsets):
        r = np.asarray(r, float)
        root = np.asarray(gp, float) - r @ np.array(grip["g"], float)
        out.append(dict(R=r.tolist(), Right=[float(x) for x in gp], Left=[float(x) for x in root + r @ np.array([0.0, left, 0.0])]))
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


def twohand_clip(name, length, w, b, *, weapon_grip=None, idle=None, left_offsets=None, **extra):
    weapon_grip = weapon_grip or GRIP_TWO
    track = weapon_track(rolled(name, held(w, b)), length)
    c = dict(name=name, length=length, loop=False, mask="full", weapon=track, grip=weapon_grip, hands=two_hands(track, weapon_grip, left_offsets=left_offsets), body=b)
    if idle is not None:
        c["idle"] = idle
    c.update(extra)
    return c


ATTACK_SPEED = 1.067
AIR_STEP = (0.0, 1.0, 0.0)


def pose(t, hips, torso, hip_t, lhand, head=None):
    """A body key. The head keeps the eyes on the target: it undoes most of the body's turn and pitch."""
    if head is None:
        head = (-(hips[0] + torso[0]) * 0.85, -(hips[1] + torso[1]) * 0.7, 0)
    return dict(t=t, hips=tuple(hips), torso=tuple(torso), hip_t=tuple(hip_t), lhand=tuple(lhand), head=tuple(head))


def carry(name, length, grip, blade, edge, torso_pitch, swing, sword_swing, lhand=(-1.72, 0.35, -0.3), torso_yaw=-5, twist=4, *, bind_grip=False, weapon_grip=None):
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
    c = dict(name=name, length=length, loop=True, mask="carry", weapon=weapon_track(rolled(name, held(w, b)), length), body=b)
    if weapon_grip is not None:
        c["grip"] = weapon_grip
    if bind_grip:
        c["binding"] = rig_binding(weapon_grip)
    return c


def carry2h(name, length, grip, blade, edge, torso_pitch, sway, lift=0.05, torso_yaw=-30, twist=3, weapon_grip=None, idle=None, lhand=(0, 0, 0)):
    """A two-handed carry loop synced to the gait: no opposite arm swing (both hands are on the hilt); the hands sway
    together fore-aft with the steps and the shoulders turn a little with them."""
    h, q = length / 2, length / 4
    g = np.array(grip, float)

    def wk(t, z, dy):
        return dict(t=t, grip=tuple(g + np.array([0.0, dy, z])), blade=blade, edge=edge, free=True)

    w = [wk(0.0, -sway, lift), wk(q, 0.0, 0.0), wk(h, sway, lift), wk(3 * q, 0.0, 0.0), wk(length, -sway, lift)]

    def bk(t, yaw):
        return pose(t, (0, 0, 0), (torso_yaw + yaw, torso_pitch, 0), (0, 0, 0), lhand)

    b = [bk(0.0, twist), bk(q, 0.0), bk(h, -twist), bk(3 * q, 0.0), bk(length, twist)]
    return twohand_clip(name, length, w, b, weapon_grip=weapon_grip, idle=idle, loop=True, mask="carry")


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


def rest_key(t, grip=None, *, legacy_root=False):
    """The (unseen) weapon held by the unarmed hanging hand: the rig's rest arm, so the sheathe ends and the draw
    starts exactly in the unarmed idle's arm. legacy_root retains the original sword route coordinates."""
    rw, pw = grip_fk.weapon_world(B.fk({}), dict(rot=(grip or WEAPON_GRIP)["rot"], g=(grip or WEAPON_GRIP)["g"]))
    if not legacy_root:
        pw = pw + rw @ np.array((grip or WEAPON_GRIP)["g"], float)
    return dict(t=t, grip=tuple(float(x) for x in pw), blade=tuple(float(x) for x in rw[:, 1]), edge=tuple(float(x) for x in rw[:, 0]), free=True, exact=True)


def holster_key(t, grip=None, *, holster, legacy_joint=False):
    """The weapon at a body-part-centered holster seat; the key position is its held palm.

    legacy_joint preserves existing routes authored against the joint frame instead of the Roblox part center.
    """
    r = B.rx(holster["rotation"][0]) @ B.ry(holster["rotation"][1]) @ B.rz(holster["rotation"][2])
    part = holster.get("part", "LowerTorso")
    # Roblox holsters sit at the part center, not its upstream joint; preserve old routes only explicitly.
    rest_r, rest_p = B.fk({})[part]
    centre = np.zeros(3) if legacy_joint else np.asarray(B.PART_BOX[part][1], float)
    root = np.asarray(rest_p) + rest_r @ (centre + np.array(holster["position"], float))
    r = rest_r @ r
    g = root + r @ np.array((grip or WEAPON_GRIP)["g"], float)
    # The hand takes the hilt rolled half a turn about the blade from the seat's own axes. The blade, guard and
    # handle are symmetric about it, so the seat looks identical, and the hand's roll then matches the solved guard:
    # with the seat's own roll, the hand had to flip half a turn on the way to the guard (owner: the draw spun ~180).
    return dict(t=t, grip=tuple(float(x) for x in g), blade=tuple(float(x) for x in r[:, 1]), edge=tuple(-float(x) for x in r[:, 0]), free=True, exact=True)


def reach_pose(t, grip=None, lhand=(-1.5, 0.3, -0.2), *, reach_torso):
    torso = reach_torso["TWO" if grip is not None else "ONE"]
    return pose(t, (0, 0, 0), torso, (0, 0, 0), lhand, head=(-torso[0] * 0.6, -torso[1] * 0.5, 0))


def rest_pose(t):
    return pose(t, (0, 0, 0), (0, 0, 0), (0, 0, 0), (-1.5, 0.0, 0.0), head=(0, 0, 0))


def rig_binding(grip=None):
    """Clip-specific weapon-root and wrist binding for authored palm-position tracks."""
    selected_grip = grip or WEAPON_GRIP
    return dict(r_rel=(grip_fk.RA_NP @ B.euler(*selected_grip["rot"])).tolist(), g=list(selected_grip["g"]))


def holster_clip(name, length, weapon_keys, body_keys, *, grip=None, anchor="end", legacy_bind=False):
    """Bake a class-authored holster route with its grip-specific control binding.

    legacy_bind is only for preserving previously authored routes built with the rig's global rest binding.
    """
    c = dict(name=name, length=length, loop=False, mask="carry",
             weapon=weapon_track(held(weapon_keys, body_keys), length), body=body_keys,
             anchor=(anchor,), fixed="all")
    if grip is not None:
        c["grip"] = grip
    if not legacy_bind:
        c["binding"] = rig_binding(grip)
    return c


def sheathe_clip(name, start_key, start_pose, grip=None, *, holster, reach_torso, length=0.7, weapon_keys=None, body_keys=None):
    """Build a sheathe from class-authored weapon/body keys; omitted keys retain the approved sword route.

    New holster seats supply both key lists, including swap holds and the empty-hand finish, with their own times.
    """
    if (weapon_keys is None) != (body_keys is None):
        raise ValueError("Supply both weapon_keys and body_keys for a custom holster route")
    if weapon_keys is not None:
        return holster_clip(name, length, weapon_keys, body_keys, grip=grip, anchor="start")
    hk = holster_key(holster["sheathe_swap"], grip, holster=holster, legacy_joint=True)
    w = [
        start_key,
        dict(t=0.18, grip=(0.0, 0.5, -1.25), blade=(-0.85, -0.35, -0.4), edge=None, free=True),  # across the front, tip swinging round the left side
        dict(hk, t=holster["sheathe_swap"] - 0.08, grip=tuple(np.array(hk["grip"]) + np.array((0.05, 0.25, -0.35))), edge=None, exact=False),  # lining up with the mouth
        hk,  # seated: the server moves the sword onto the hip here
        dict(hk, t=holster["sheathe_swap"] + 0.06),
        rest_key(0.7, grip, legacy_root=True),  # empty hand back to the side
    ]
    b = [start_pose, reach_pose(0.18, grip, reach_torso=reach_torso), reach_pose(holster["sheathe_swap"], grip, reach_torso=reach_torso), reach_pose(holster["sheathe_swap"] + 0.06, grip, reach_torso=reach_torso), rest_pose(0.7)]
    return holster_clip(name, length, w, b, grip=grip, anchor="start", legacy_bind=True)


def draw_clip(name, end_key, end_pose, length=0.72, grip=None, edges=((0.234, 0.513, 0.826), (0.554, -0.669, -0.494)), *, holster, reach_torso, weapon_keys=None, body_keys=None):
    """The draw: reach across, take the hilt at the hip (the server puts the weapon in the hand at the draw swap), pull it
    out along the sheath, then carry it round a set arc AWAY from the body (owner: a free turn spun it ~180 deg, then
    arcs up past the head cut through the body): the tip swings out to the left, sweeps round in front, then settles
    into the guard. The arc keys' edges are pinned (searched) so the
    roll spreads evenly instead of flipping on one frame. New seats supply weapon_keys/body_keys for their
    own path and timestamps; length controls the output duration."""
    if (weapon_keys is None) != (body_keys is None):
        raise ValueError("Supply both weapon_keys and body_keys for a custom holster route")
    if weapon_keys is not None:
        return holster_clip(name, length, weapon_keys, body_keys, grip=grip, anchor="end")
    hk = holster_key(holster["draw_swap"], grip, holster=holster, legacy_joint=True)
    two = grip is not None
    settle_grip, settle_blade = ((0.6, 1.4, -1.45), (0.12, 0.88, -0.46)) if two else ((1.1, 1.05, -1.25), (0.25, 0.4, -0.88))
    # two hands: the longer hilt behind the fist would sweep into the torso, so the blade points more to the left
    sweep_grip, sweep_blade = ((-0.3, 1.1, -1.7), (-0.85, 0.15, -0.5)) if two else ((-0.3, 1.05, -1.65), (-0.55, 0.15, -0.82))
    b_dir, e_end = unit(settle_blade), np.array(end_key["edge"], float)
    settle_edge = tuple(float(x) for x in unit(e_end - (e_end @ b_dir) * b_dir))
    w = [
        rest_key(0.0, grip, legacy_root=True),
        dict(hk, t=holster["draw_swap"] - 0.06),
        hk,  # hand on the hilt: the server puts the sword in the hand here
        dict(hk, t=holster["draw_swap"] + 0.08, grip=tuple(np.array(hk["grip"]) + np.array((0.1, 0.3, -0.45))), edge=None, exact=False),  # pulled out along the sheath
        dict(t=0.42, grip=(-0.8, 1.0, -1.45), blade=(-0.95, -0.05, 0.3), edge=edges[0], free=True, exact=True),  # tip swung OUT to the left, away from the body
        dict(t=0.51, grip=sweep_grip, blade=sweep_blade, edge=edges[1], free=True, exact=True),  # sweeping round in front, tip forward-left
        dict(t=0.61, grip=settle_grip, blade=settle_blade, edge=settle_edge, free=True, exact=True),  # edge pinned to the guard's
        end_key,
    ]
    back = (-1.55, 0.95, 0.85)  # the off arm drawn back and out, clear of the blade leaving the sheath
    b = [rest_pose(0.0), reach_pose(holster["draw_swap"] - 0.06, grip, reach_torso=reach_torso), reach_pose(holster["draw_swap"] + 0.08, grip, lhand=back, reach_torso=reach_torso), pose(0.5, (0, 0, 0), (12, -2, 0), (0, 0, 0), back), end_pose]
    return holster_clip(name, length, w, b, grip=grip, anchor="end", legacy_bind=True)


def dissolve_clip(name, draw, carry_key, carry_pose, grip, idle, *, length, held_until, left_offset=None, two=True):
    """A DISSOLVE holster's clip (Weapon.Holster.Style, owner 2026-10-13: the weapon evaporates instead of sheathing).
    Sheathe (draw=False): the carry holds still while the server fades the weapon tip to pommel, then from held_until
    the empty hands ease down to the rest. Draw: the hands come up from the rest into the carry by held_until, where
    the weapon re-forms pommel to tip. The off hand joins / leaves the hilt with the main hand (LeftWeight eases its
    hold, so its wrist never wrings round a grip it is not holding)."""
    if draw:
        w = [rest_key(0.0, grip), dict(carry_key, t=held_until), dict(carry_key, t=length)]
        b = [rest_pose(0.0), dict(carry_pose, t=held_until), dict(carry_pose, t=length)]
    else:
        w = [dict(carry_key, t=0.0), dict(carry_key, t=held_until), rest_key(length, grip)]
        b = [dict(carry_pose, t=0.0), dict(carry_pose, t=held_until), rest_pose(length)]
    c = holster_clip(name, length, w, b, grip=grip, anchor="end" if draw else "start")
    c["idle"] = idle
    if not two:  # one-handed: the off hand keeps the body keys' hang
        return c
    n = len(c["weapon"])
    hands = two_hands(c["weapon"], grip, left_offsets=None if left_offset is None else [left_offset] * n)
    rest_left = grip_fk.grip_point(B.fk({}), "Left")
    for i, h in enumerate(hands):
        t = i / FPS
        u = min(1.0, t / held_until) if draw else max(0.0, min(1.0, 1.0 - (t - held_until) / (length - held_until)))
        u = u * u * (3 - 2 * u)
        h["Left"] = [float(v) for v in rest_left * (1 - u) + np.array(h["Left"]) * u]
        h["LeftWeight"] = float(u)
    c["hands"] = hands
    return c


RIG_OWNED = os.path.join(ROOT, "assets", "source", "animation", "rig_clips.json")


def configure(weapon="FIXTURE_SWEEP", *, blend=None, work=None, rolls=None):
    """Select content/grips and bind one class registry before generating any tracks."""
    import importlib
    from grip_table import GRIPS, parse_models
    from rig_clips import MODULES

    global WEAPON, WEAPON_GRIP, WEAPON_PARTS, BLADE_TIP, GRIP_TWO, R_REL, BLEND, WORK, CLIPS
    global KEY_ROLLS_PATH, KEY_ROLLS, DEFAULT_IDLE
    if weapon not in MODULES:
        raise ValueError(f"No rig registry for {weapon}")
    model = parse_models()[weapon]
    grips = {gid: g for (wid, gid), g in GRIPS.items() if wid == weapon}
    WEAPON = weapon
    WEAPON_GRIP = grips.get("ONE", grips.get("TWO"))
    GRIP_TWO = grips.get("TWO")
    R_REL = grip_fk.RA_NP @ B.euler(*WEAPON_GRIP["rot"])
    WEAPON_PARTS = [(p["size"], p["offset"]) for p in model["parts"]]
    BLADE_TIP = max(p["offset"][1] + p["size"][1] / 2 for p in model["parts"])
    BLEND = os.path.abspath(blend or os.path.join(ROOT, "assets", "source", "animation", f"combat_rig_{MODULES[weapon]}.blend"))
    WORK = os.path.abspath(work or os.path.join(os.environ.get("TEMP", "/tmp"), "luckbound_combat_rig" + ("" if weapon == "FIXTURE_SWEEP" else "_" + MODULES[weapon])))
    KEY_ROLLS_PATH = os.path.abspath(rolls or os.path.join(ROOT, "assets", "source", "animation", "rig_key_rolls.json"))
    try:
        with open(KEY_ROLLS_PATH, encoding="utf-8") as fh:
            KEY_ROLLS = json.load(fh)
    except FileNotFoundError:
        KEY_ROLLS = {}
    ROLL_KEYS.clear()
    CLIPS = importlib.import_module("rig_clips." + MODULES[weapon]).register(sys.modules[__name__])
    DEFAULT_IDLE = next((fn()["name"] for fn in CLIPS if fn()["loop"]), None)


def baked_pose(path, seconds=0.0):
    """Sample final baked local CFrames using runtime quaternion/translation interpolation."""
    import preview_render

    data = preview_render.parse_clip(path)[2]
    if seconds < -1e-6 or seconds > data[-1][0] + 1e-4:
        raise ValueError(f"Join time {seconds} is outside {path}")
    seconds = min(data[-1][0], max(0.0, seconds))
    right = next((i for i, row in enumerate(data) if row[0] >= seconds), len(data) - 1)
    if right == 0:
        return data[0][1]
    ta, a, _ = data[right - 1]
    tb, b, _ = data[right]
    u = (seconds - ta) / (tb - ta)
    return {part: (B.mat_of(B.slerp(B.quat_of(a[part][0]), B.quat_of(b[part][0]), u)),
                   a[part][1] + (b[part][1] - a[part][1]) * u) for part in a}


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
        fps=FPS, joints=joints, grip_from_wrist=gfw, r_rel=r_rel.tolist(), g=list(WEAPON_GRIP["g"]),
        parts=WEAPON_PARTS, clips=clips, blend=BLEND, work=WORK,
        boxes={p: dict(size=[float(x) for x in s], centre=[float(x) for x in c]) for p, (s, c) in B.PART_BOX.items()},
    )


def blender(script, *args):
    cmd = [PY, os.path.join(HERE, "run_blender.py"), "-b", "--factory-startup", "--python", os.path.join(HERE, script), "--", *args]
    return subprocess.run(cmd, cwd=ROOT).returncode


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="build", choices=("build", "export"))
    parser.add_argument("--weapon", default="FIXTURE_SWEEP")
    parser.add_argument("--blend")
    parser.add_argument("--work")
    parser.add_argument("--rolls", help="Roll tuning JSON (default: shared authored source)")
    parser.add_argument("--only")
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--install-dir")
    parser.add_argument("--owned", help="Installed ownership JSON (default: shared rig_clips.json)")
    parser.add_argument("--tune", action="store_true")
    parser.add_argument("--near", action="store_true")
    options = parser.parse_args()
    configure(options.weapon, blend=options.blend, work=options.work, rolls=options.rolls)
    if not CLIPS:
        parser.error(f"{options.weapon} has no authored clips yet")
    os.makedirs(WORK, exist_ok=True)
    mode = options.mode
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
        only = set(options.only.split(",")) if options.only else None
        if only is not None and only - clips.keys():
            parser.error("Unknown clips: " + ", ".join(sorted(only - clips.keys())))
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
            idle_name = c.get("idle", DEFAULT_IDLE)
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
            args += ["--grip=" + ",".join(str(x) for x in c.get("grip", WEAPON_GRIP)["rot"]), "--locked=" + ",".join(str(f) for f in c.get("locked", ()))]
            fixed = "all" if c["loop"] or c["mask"] == "carry" else (f"{n - 1}" if c.get("chain_from") else f"0,{n - 1}")
            fixed = c.get("fixed", fixed)
            args += ["--fixed=" + fixed, "--anchors", apath, "--arms-out", arms_out, "--roll-mode", "near" if options.near else "free"]
            if c.get("exact_join"):
                pose_joins = {}
                pinned = c.get("anchor", ("start", "end"))
                idle_path = os.path.join(ROOT, "assets", "rbxm", "animations", idle_name + ".rbxmx")
                if "end" in pinned:
                    pose_joins["end"] = baked_pose(idle_path)
                if "start" in pinned:
                    src = c.get("chain_from")
                    pose_joins["start"] = baked_pose(os.path.join(out_dir, src[0] + ".rbxmx"), src[1] / ATTACK_SPEED) if src else baked_pose(idle_path)
                # Keep exact outgoing combo frames even when speeding the clip reduces the usual 30fps output grid.
                retain = sorted({other["chain_from"][1] / ATTACK_SPEED for other in clips.values()
                                 if other.get("chain_from", (None,))[0] == name})
                jpath = os.path.join(WORK, f"{name}.pose_joins.json")
                with open(jpath, "w", encoding="utf-8") as fh:
                    json.dump(dict(poses={key: {part: [r.tolist(), t.tolist()] for part, (r, t) in value.items()}
                                          for key, value in pose_joins.items()}, retain_times=retain,
                                   ease=int(c.get("ease_joins", 0))), fh)
                args += ["--exact-joins", jpath]
            if c.get("arm_continuity"):
                args.append("--arm-continuity")
            if "joint_step_limit" in c:
                args += ["--joint-step-limit", str(c["joint_step_limit"])]
            if "support_grip" in c and not c.get("hands"):
                raise ValueError("support_grip requires two-handed hand controls")
            if c.get("hands"):
                hpath = os.path.join(WORK, f"{name}.hands.json")
                controls = c["hands"]
                if "support_grip" in c:
                    import arm_model
                    controls = arm_model.support_hands(controls, c.get("grip", WEAPON_GRIP)["g"], c["support_grip"])
                with open(hpath, "w", encoding="utf-8") as fh:
                    json.dump(controls, fh)
                args += ["--hands", hpath]
            if act["loop"]:
                args.append("--loop")
            elif c["mask"] == "full":  # owner 2026-10-09: attacks play slightly faster than authored
                args += ["--speed", str(ATTACK_SPEED)]
            mocap_retarget.main(args)
            import windup

            if name in windup.SPECS:  # the lift builds momentum (owner 2026-12-22); arms and chains stay as solved
                baked = os.path.join(out_dir, f"{name}.rbxmx")
                windup.apply(baked, baked, name)
            with open(arms_out, encoding="utf-8") as fh:
                arms[name] = json.load(fh)
        actions = list(actions.values())
        if options.tune:  # bake the free pass's chosen roll at each key into rig_key_rolls.json
            for name, c in clips.items():
                times = ROLL_KEYS.get(name, [])
                if not times or c["loop"] or (only is not None and name not in only):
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
        if options.install:  # copy into the game's clip folder and record ownership for gen_player_anims
            import shutil

            dest = options.install_dir or os.path.join(ROOT, "assets", "rbxm", "animations")
            os.makedirs(dest, exist_ok=True)
            owned_path = options.owned or RIG_OWNED
            names = sorted(a["name"] for a in actions if only is None or a["name"] in only)
            for n in names:
                shutil.copyfile(os.path.join(out_dir, f"{n}.rbxmx"), os.path.join(dest, f"{n}.rbxmx"))
            owned = {a["name"] for a in actions}
            if os.path.isfile(owned_path):
                with open(owned_path, encoding="utf-8") as fh:
                    owned |= set(json.load(fh))
            with open(owned_path, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(sorted(owned), fh, indent=1)
                fh.write("\n")
            print(f"installed {len(names)} rig clips")


configure()


if __name__ == "__main__":
    main()
