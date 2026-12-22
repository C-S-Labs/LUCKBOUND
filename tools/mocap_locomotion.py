"""Player locomotion from motion capture: Mixamo clips -> tuned R15 gait clips (owner, 2026-10-09).

The capture supplies the body's weight (pelvis, legs, heel-to-toe); this file adapts it to LUCKBOUND:

  * STRIDE WARP. An R15's legs are short (1.75 studs hip to ankle) and the game moves fast (expedition run 15
    studs/s), so a captured run covers a quarter of the ground the game needs. Each foot's path is stretched
    fore-aft about the hip by `stride` and the legs are re-solved with exact two-bone IK (the original knee plane
    and foot orientation are kept); where a stretched foot is out of reach the pelvis drops just enough.
  * POSTURE. Offsets on top of the capture: torso pitch, pelvis drop.
  * MIRROR. One captured turn / stop gives both sides.

Raw captures stay outside the repo (Mixamo licence); this reads the bone dumps made by
tools/mocap_extract_blender.py (default folder C:/Dev/luckbound_mocap/work/dump) and writes the finished clips
to assets/rbxm/animations plus their measured ground speeds to assets/source/animation/locomotion_speeds.json
(gen_player_anims.py folds those into GroundSpeeds.luau).

    python tools/mocap_locomotion.py                 # build every clip in CLIPS
    python tools/mocap_locomotion.py --only Idle,RunForward --out DIR   # some clips, to a scratch folder
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mocap_retarget as MR  # noqa: E402
import r15_body as B  # noqa: E402

DUMPS = os.environ.get("LUCKBOUND_MOCAP_DUMPS", "C:/Dev/luckbound_mocap/work/dump")
OUT = os.path.join(ROOT, "assets", "rbxm", "animations")
SPEEDS = os.path.join(ROOT, "assets", "source", "animation", "locomotion_speeds.json")
OWNED = os.path.join(ROOT, "assets", "source", "animation", "rig_clips.json")
FPS = 30.0
OFF = B.BODY_EXACT["offset"]
LEG_REACH = B.THIGH + B.SHIN - 0.01  # a hair short of straight, so the knee never locks

# === pose plumbing ================================================================================================


def load(name, trim=None):
    """Per-frame poses {part: (R, t)} of a captured clip, retargeted to R15."""
    with open(os.path.join(DUMPS, name + ".json"), encoding="utf-8") as fh:
        dump = json.load(fh)
    if trim:
        dump["frames"] = dump["frames"][trim[0] : trim[1] + 1]
    values, _ = MR.retarget(dump)
    return [B.pose_mats(v) for v in values]


def to_values(frames):
    """Back to generator values {part: (rx, ry, rz, tx, ty, tz)}, Euler angles continuous in time."""
    out, prev = [], {}
    for pose in frames:
        vals = {}
        for part, (r, t) in pose.items():
            e = B.euler_of(r, prev.get(part))
            prev[part] = e
            vals[part] = (e[0], e[1], e[2], float(t[0]), float(t[1]), float(t[2]))
        out.append(vals)
    return out


MIRROR = np.diag([-1.0, 1.0, 1.0])


def mirror(frames):
    """Left-right mirror: swap Left/Right parts and reflect across the character's YZ plane."""
    out = []
    for pose in frames:
        m = {}
        for part, (r, t) in pose.items():
            other = part.replace("Left", "@").replace("Right", "Left").replace("@", "Right")
            m[other] = (MIRROR @ r @ MIRROR, MIRROR @ t)
        out.append(m)
    return out


def world(pose):
    return B.fk(pose)


# === measurement ==================================================================================================


def ankles(frames):
    """Per frame {"L": p, "R": p}: ankle joint positions (character space)."""
    out = []
    for pose in frames:
        f = world(pose)
        out.append({"L": f["LeftFoot"][1], "R": f["RightFoot"][1]})
    return out


def ground_speed(frames, length):
    """Studs/s a PLANTED foot sweeps back relative to the body (ankle within 0.06 studs of its lowest): the body
    speed at which that foot does not slide. Flight and swing do not count (stance_warp changes only stance)."""
    a = ankles(frames)
    lo = {f: min(x[f][1] for x in a) for f in ("L", "R")}
    dt = length / max(1, len(a) - 1)
    travel, time = 0.0, 0.0
    for i in range(1, len(a)):
        for f in ("L", "R"):
            if a[i][f][1] < lo[f] + 0.06 and a[i - 1][f][1] < lo[f] + 0.06:
                d = a[i][f] - a[i - 1][f]
                travel += math.hypot(d[0], d[2])
                time += dt
    return travel / time if time > 0 else 0.0


# === stride warp + leg IK =========================================================================================


def _two_bone(h, a, k0, l1, l2):
    """Knee position for hip h, ankle target a (reachable), keeping the bend plane of the original knee k0."""
    d = a - h
    dist = float(np.linalg.norm(d))
    u = d / dist
    pole = (k0 - h) - np.dot(k0 - h, u) * u
    if np.linalg.norm(pole) < 1e-6:
        pole = np.array([0.0, 0.0, -1.0])  # straight leg: bend the knee forward
    pole = pole / np.linalg.norm(pole)
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    y = math.sqrt(max(0.0, l1 * l1 - x * x))
    return h + u * x + pole * y


def stride_warp(frames, stride, lift=1.0, drop_smooth=1.5, axis=2, bob=1.0, min_half_width=0.0, level=False):
    """Stretch each ankle's path about its hip by `stride` along `axis` (2 fore-aft; 0 sideways, for strafes), scale
    its height above the lowest point by `lift` (less lift = a lower swing and less knee bend), scale the pelvis's
    vertical bob about its mean by `bob`, re-solve both legs with two-bone IK, and lower the pelvis where a stretched
    foot would be out of reach (smoothed over neighbouring frames)."""
    if abs(stride - 1.0) < 1e-6 and abs(lift - 1.0) < 1e-6 and abs(bob - 1.0) < 1e-6 and not level:
        return frames
    # level (owner 2026-10-13: running with a weapon leaned to the side): the capture's pelvis holds a constant
    # sideways tilt (the sprint ~11 deg) that the unarmed chest cancels; a weapon carry replaces the chest and showed
    # it. The mean tilt is taken off the pelvis (its sway kept), the chest keeps its world angle, the legs re-solve.
    tilt = 0.0
    if level:
        tilt = float(np.mean([math.degrees(math.atan2(world(p)["LowerTorso"][0][0, 1], world(p)["LowerTorso"][0][1, 1])) for p in frames]))
    base = [world(p) for p in frames]
    pel_y = np.array([p["LowerTorso"][1][1] for p in frames])
    settle = (pel_y.mean() - pel_y) * (1.0 - bob)  # added to each frame's pelvis height
    floor = {s: min(f[f"{s}Foot"][1][1] for f in base) for s in ("Left", "Right")}
    targets, drops = [], []
    for f in base:
        t, need = {}, 0.0
        for s in ("Left", "Right"):
            h = f[f"{s}UpperLeg"][1]
            a = f[f"{s}Foot"][1].copy()
            a[axis] = h[axis] + (a[axis] - h[axis]) * stride
            if min_half_width:  # strafes: the feet never squeeze together or cross under the body
                side = -1.0 if s == "Left" else 1.0
                a[0] = side * max(side * a[0], min_half_width)
            a[1] = floor[s] + (a[1] - floor[s]) * lift
            t[s] = a
            horiz = math.hypot(a[0] - h[0], a[2] - h[2])
            if horiz < LEG_REACH:
                vert_max = math.sqrt(LEG_REACH * LEG_REACH - horiz * horiz)
                need = max(need, (h[1] - a[1]) - vert_max)
            else:
                need = max(need, h[1] - a[1])
        targets.append(t)
        drops.append(max(0.0, need))
    drops = np.maximum(np.array(drops), _gauss(np.array(drops), drop_smooth))
    out = []
    for pose, f, t, drop, rise in zip(frames, base, targets, drops, settle):
        new = {k: (np.array(v[0]), np.array(v[1])) for k, v in pose.items()}
        r_pel, t_pel = new["LowerTorso"]
        if tilt:
            leveled = B.rz(tilt) @ r_pel
            ru_t, tu_t = new["UpperTorso"]
            new["UpperTorso"] = (leveled.T @ r_pel @ ru_t, tu_t)  # the chest keeps its world orientation
            r_pel = leveled
        new["LowerTorso"] = (r_pel, t_pel + np.array([0.0, min(rise, 0.0) - drop if rise < 0 else rise - drop, 0.0]))
        fw = world(new)
        for s in ("Left", "Right"):
            h = fw[f"{s}UpperLeg"][1]
            a = t[s]
            d = a - h
            if np.linalg.norm(d) > LEG_REACH:  # still out of reach after the drop: take the nearest reachable point
                a = h + d / np.linalg.norm(d) * LEG_REACH
            k = _two_bone(h, a, f[f"{s}LowerLeg"][1] - f[f"{s}UpperLeg"][1] + h, B.THIGH, B.SHIN)
            ru0, rl0, rf0 = f[f"{s}UpperLeg"][0], f[f"{s}LowerLeg"][0], f[f"{s}Foot"][0]
            thigh0 = ru0 @ np.array(OFF[f"{s}LowerLeg"])
            shin0 = rl0 @ np.array(OFF[f"{s}Foot"])
            ru = B.rot_between(thigh0, k - h) @ ru0
            rl = B.rot_between(shin0, a - k) @ rl0
            parent = fw["LowerTorso"][0]
            new[f"{s}UpperLeg"] = (parent.T @ ru, np.zeros(3))
            new[f"{s}LowerLeg"] = (ru.T @ rl, np.zeros(3))
            new[f"{s}Foot"] = (rl.T @ rf0, np.zeros(3))  # the foot keeps its captured world orientation
        out.append(new)
    return out


def _gauss(v, sigma):
    if sigma <= 0 or len(v) < 3:
        return v
    r = int(math.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.concatenate([np.full(r, v[0]), v, np.full(r, v[-1])]), k, mode="valid")


# === stance timing ================================================================================================


def _resample(frames, src_times, n_out):
    """Poses at n_out uniform times over [0, 1] from frames placed at src_times (0..1, increasing): rotations
    slerped, translations lerped."""
    out = []
    for i in range(n_out):
        u = i / (n_out - 1)
        k = max(0, min(len(src_times) - 2, int(np.searchsorted(src_times, u, side="right")) - 1))
        a, b = src_times[k], src_times[k + 1]
        w = 0.0 if b <= a else (u - a) / (b - a)
        pa, pb = frames[k], frames[k + 1]
        pose = {}
        for part in pa:
            ra, ta = pa[part]
            rb, tb = pb.get(part, pa[part])
            q = B.slerp(B.quat_of(np.asarray(ra)), B.quat_of(np.asarray(rb)), w)
            pose[part] = (B.mat_of(q), np.asarray(ta) * (1 - w) + np.asarray(tb) * w)
        out.append(pose)
    return out


def stance_warp(frames, quicken):
    """A loop's ground contacts made `quicken` times shorter and its flight correspondingly longer, the cycle
    length unchanged: while a foot is down it sweeps back `quicken` times faster, so the clip covers that much more
    ground at the same tempo (a sprinter's shorter contact). Contact = an ankle within 0.06 studs of its lowest."""
    if abs(quicken - 1.0) < 1e-6:
        return frames
    a = ankles(frames)
    lo = {f: min(x[f][1] for x in a) for f in ("L", "R")}
    down = np.array([any(x[f][1] < lo[f] + 0.06 for f in ("L", "R")) for x in a])
    n = len(frames)
    seg = np.array([1.0 / quicken if (down[i] and down[i + 1]) else 1.0 for i in range(n - 1)])
    grounded = seg < 1.0
    air = ~grounded
    if air.any():  # stretch the airborne steps so the total stays one cycle
        seg[air] = (1.0 - seg[grounded].sum() / (n - 1)) / air.sum() * (n - 1)
    seg = seg / seg.sum()
    times = np.concatenate([[0.0], np.cumsum(seg)])
    return _resample(frames, times, n)


# === arm carriage (Elden Ring frame study) =========================================================================
# Per gait: shoulder swing forward / back (deg from hanging), elbow bend at the forward / back extreme, abduction (the
# upper arm out from the side; small on R15, whose arms already hang outside a 2-stud torso). Fists close to the body,
# never crossing the midline. Study: walk +15 / -20, elbow 20-45; run +30 / -40, elbow ~90; sprint +-55, elbow ~90.
CARRIAGE = {
    "Idle": dict(fwd=4, back=4, elbow_f=26, elbow_b=24, abd=7),
    "WalkForward": dict(fwd=15, back=-20, elbow_f=40, elbow_b=22, abd=6),
    "RunForward": dict(fwd=32, back=-38, elbow_f=95, elbow_b=80, abd=8),
    "Sprint": dict(fwd=52, back=-50, elbow_f=100, elbow_b=85, abd=10),
    # Strafes and backpedals (owner 2026-10-13, Elden Ring lock-on movement): the arms stay relaxed and close, a
    # small swing; the run keeps its bent elbows.
    "WalkSide": dict(fwd=8, back=-8, elbow_f=30, elbow_b=24, abd=8),
    "RunSide": dict(fwd=14, back=-14, elbow_f=85, elbow_b=75, abd=10),
}


def carriage(frames, slot, left_contact):
    """Replace the arms with the study's carriage, swinging opposite the legs: the RIGHT arm is fully forward when
    the LEFT foot strikes (`left_contact`, a fraction of the cycle)."""
    c = CARRIAGE[slot]
    n = len(frames)
    out = []
    for i, pose in enumerate(frames):
        u = i / max(1, n - 1)
        s = math.cos(2 * math.pi * (u - left_contact))  # +1 right arm forward, -1 right arm back
        new = dict(pose)
        for side, sign in (("Right", 1.0), ("Left", -1.0)):
            k = s * sign
            mid, amp = (c["fwd"] + c["back"]) / 2, (c["fwd"] - c["back"]) / 2
            flex = mid + amp * k
            w = (k + 1) / 2  # 1 at this arm's forward extreme
            elbow = c["elbow_b"] + (c["elbow_f"] - c["elbow_b"]) * w
            abd = c["abd"] * (1 if side == "Right" else -1)
            new[f"{side}UpperArm"] = (B.rz(abd) @ B.rx(flex), np.zeros(3))
            new[f"{side}LowerArm"] = (B.rx(elbow), np.zeros(3))
            new[f"{side}Hand"] = (B.rx(-8), np.zeros(3))
        out.append(new)
    return out


# === facing =======================================================================================================


def pelvis_yaw(pose):
    r = pose["LowerTorso"][0]
    return math.degrees(math.atan2(r[0, 2], r[2, 2]))


def face(frames, start=0.0, end=None):
    """Turn the whole body about the vertical so the pelvis faces `start` degrees on the first frame and `end` on
    the last (default: the same as start, i.e. no net turn), the correction spread linearly between: removes a
    capture's standing offset and its drift. A turn clip passes its real end (e.g. 180 for a pivot)."""
    n = len(frames)
    y0, y1 = pelvis_yaw(frames[0]), pelvis_yaw(frames[-1])
    want1 = start if end is None else end
    turned = (((y1 - y0) + 180.0) % 360.0) - 180.0
    if end is not None and abs(abs(end - start) - 180.0) < 1e-6:
        turned = y1 - y0  # a half turn: keep the captured direction of rotation
    out = []
    for i, pose in enumerate(frames):
        u = i / max(1, n - 1)
        corr = (start - y0) + u * ((want1 - start) - turned)
        r, t = pose["LowerTorso"]
        new = dict(pose)
        rot = B.ry(corr)
        new["LowerTorso"] = (rot @ r, rot @ t)
        out.append(new)
    return out


def loop_face(frames):
    """A loop's pelvis faces forward on average (its yaw sway is kept)."""
    mean = float(np.mean([pelvis_yaw(p) for p in frames]))
    out = []
    for pose in frames:
        r, t = pose["LowerTorso"]
        new = dict(pose)
        rot = B.ry(-mean)
        new["LowerTorso"] = (rot @ r, rot @ t)
        out.append(new)
    return out


def in_place(frames, keep_y=True):
    """The pelvis held over the character's root (horizontal offset zero; the controller moves the character); its
    height kept. Owner 2026-10-10: a clip trimmed mid-capture kept the actor's travelled offset, so the body slid away
    from the root (and the camera) and snapped back when the clip ended."""
    t0 = frames[0]["LowerTorso"][1]
    out = []
    for pose in frames:
        r, t = pose["LowerTorso"]
        new = dict(pose)
        new["LowerTorso"] = (r, np.array([0.0, t[1] if keep_y else t0[1], 0.0]))
        out.append(new)
    return out


# === posture ======================================================================================================


def _stance(frames, side, margin):
    a = np.array([world(p)[f"{side}Foot"][1] for p in frames])
    lo = a[:, 1].min()
    return [i for i in range(len(a)) if a[i, 1] < lo + margin]


def _flat_toe_yaw(frames, side):
    """Mean heading (deg, + = toward the character's left) of a foot's toe on the frames it is flat on the ground."""
    vals = []
    rows = [(world(p)[f"{side}Foot"][1][1], world(p)[f"{side}Foot"][0] @ np.array([0.0, 0.0, -1.0])) for p in frames]
    lo = min(r[0] for r in rows)
    for y, t in rows:
        if y < lo + 0.08 and abs(t[1]) < 0.45:
            vals.append(math.degrees(math.atan2(-t[0], -t[2])))
    return float(np.mean(vals)) if vals else 0.0


def square_legs(frames, toe_out=6.0):
    """Point each leg straight ahead (owner 2026-10-09: the run and sprint read as running at an angle; the capture
    runs ~30 deg toe-out and its sprint feet point ~15 deg sideways with one foot sweeping diagonally). Per leg:
    (1) turn the whole leg about the vertical through the hip so the planted foot sweeps straight back; (2) turn the
    foot about the vertical through the ankle so, while flat on the ground, its toe points ahead with a natural
    `toe_out`. Contact timing and ground speed are unchanged."""
    fk = [world(p) for p in frames]
    turn = {}
    for side in ("Left", "Right"):
        idx = _stance(frames, side, 0.06)
        if len(idx) < 3:
            idx = _stance(frames, side, 0.12)
        sweeps = []
        for i in idx:
            if i - 1 in idx:
                v = fk[i][f"{side}Foot"][1] - fk[i - 1][f"{side}Foot"][1]
                if math.hypot(v[0], v[2]) > 1e-4:
                    sweeps.append(math.degrees(math.atan2(v[0], v[2])))  # 0 = straight back
        turn[side] = -float(np.mean(sweeps)) if sweeps else 0.0
    out = []
    for pose, f in zip(frames, fk):
        new = dict(pose)
        parent = f["LowerTorso"][0]
        for side in ("Left", "Right"):
            new[f"{side}UpperLeg"] = (parent.T @ B.ry(turn[side]) @ f[f"{side}UpperLeg"][0], np.zeros(3))
        out.append(new)
    fk = [world(p) for p in out]
    for side, out_sign in (("Left", 1.0), ("Right", -1.0)):
        yaw = out_sign * toe_out - _flat_toe_yaw(out, side)
        for pose, f in zip(out, fk):
            shin = f[f"{side}LowerLeg"][0]
            pose[f"{side}Foot"] = (shin.T @ B.ry(yaw) @ f[f"{side}Foot"][0], np.zeros(3))
    return out


def level_head(frames, pitch=0.0):
    """The head faces straight ahead and level in the CHARACTER's frame on every frame, whatever the torso does (owner
    2026-10-09: the capture's head turned to the side while running and looked down at idle). `pitch` tilts it."""
    out = []
    for pose in frames:
        new = dict(pose)
        chest = world(pose)["UpperTorso"][0]
        new["Head"] = (chest.T @ B.rx(pitch), np.zeros(3))
        out.append(new)
    return out


def center_torso(frames, twist=1.0):
    """Remove a loop's constant sideways tilt and chest twist at the waist (the sprint capture leaned 10-16 deg to one
    side with the chest turned ~15 deg: lopsided; owner: 'hunched'). The per-step sway around the mean is kept."""
    rolls, yaws = [], []
    for pose in frames:
        w = world(pose)
        v = w["Head"][1] - w["LowerTorso"][1]
        rolls.append(math.degrees(math.atan2(v[0], v[1])))
        r = w["LowerTorso"][0].T @ w["UpperTorso"][0]
        yaws.append(math.degrees(math.atan2(r[0, 2], r[2, 2])))
    roll, yaw = float(np.mean(rolls)), float(np.mean(yaws))
    out = []
    for pose, y in zip(frames, yaws):
        new = dict(pose)
        r, t = new["UpperTorso"]
        # `twist` scales the per-step chest counter-rotation about its mean (owner: a big chest swing on the blocky
        # R15 torso read as running at an angle)
        new["UpperTorso"] = (B.ry(-yaw - (y - yaw) * (1.0 - twist)) @ B.rz(roll) @ r, t)
        out.append(new)
    return out



def posture(frames, torso_pitch=0.0, pelvis_y=0.0):
    """Lean the upper body forward by `torso_pitch` degrees at the waist (+ = forward) and move the pelvis."""
    out = []
    for pose in frames:
        new = dict(pose)
        if torso_pitch:
            r, t = new["UpperTorso"]
            new["UpperTorso"] = (B.rx(-torso_pitch) @ r, t)
        if pelvis_y:
            r, t = new["LowerTorso"]
            new["LowerTorso"] = (r, t + np.array([0.0, pelvis_y, 0.0]))
        out.append(new)
    return out


# === export =======================================================================================================


def export(name, frames, loop, rate=1.0, out_dir=OUT, mask="full"):
    """Write the clip; returns (path, length, ground speed at that length)."""
    import gen_player_anims as G

    if loop:
        frames = list(frames)
        frames[-1] = frames[0]
    n = len(frames)
    length = (n - 1) / FPS / rate
    values = to_values(frames)
    clip = dict(keys=[dict(t=i / (n - 1), pose=v) for i, v in enumerate(values)], length=length, loop=loop, mask=mask, free_root=True)
    path = os.path.join(out_dir, f"{name}.rbxmx")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(G.build(name, clip))
    return path, length, ground_speed(frames, length)


def strip_rise(frames):
    """Keep the pelvis at or below standing height: the physics jump lifts the character, the clip must not."""
    out = []
    for pose in frames:
        r, t = pose["LowerTorso"]
        new = dict(pose)
        new["LowerTorso"] = (r, np.array([t[0], min(t[1], 0.0), t[2]]))
        out.append(new)
    return out


def unturn(frames):
    """Remove the pelvis's yaw on every frame (the controller turns the character; a turn or pivot clip keeps only
    its footwork, dip and weight shift)."""
    out = []
    for pose in frames:
        rot = B.ry(-pelvis_yaw(pose))
        r, t = pose["LowerTorso"]
        new = dict(pose)
        new["LowerTorso"] = (rot @ r, rot @ t)
        out.append(new)
    return out


def left_contact(frames):
    """Fraction of a loop's cycle at which the LEFT ankle strikes the ground (its lowest point after a swing)."""
    y = np.array([world(p)["LeftFoot"][1][1] for p in frames])
    lo = y.min()
    n = len(y)
    for i in range(n):
        if y[i] < lo + 0.04 and y[i - 1] >= lo + 0.04:
            return i / (n - 1)
    return float(np.argmin(y)) / (n - 1)


def planted_at(frames, i):
    """'Left' / 'Right': the lower ankle on frame i."""
    f = world(frames[i])
    return "Left" if f["LeftFoot"][1][1] < f["RightFoot"][1][1] else "Right"


# === air dash (keyed) =============================================================================================
# Owner 2026-10-10: the jump dash gets its own animation, "arms flaring backward". Keyed poses (no capture fits):
# launch at 0, full flare by 0.08 s, held through the dash, easing toward the fall pose so the Fall loop takes over.
# Authored at the dash's played length (AirDashDurationSeconds 0.32 + RollExitBlendSeconds 0.22).
DASH_SECONDS = 0.54


def _dash_pose(lean, arms, legs, lift=0.1):
    """lean: (pitch +forward, bank +left) deg; arms: per side (flex +forward, abduction +out, elbow); legs: per side
    (thigh flex +forward, knee bend)."""
    pose = {"LowerTorso": (B.rz(lean[1]) @ B.rx(-lean[0]), np.array([0.0, lift, 0.0])), "UpperTorso": (B.rx(-lean[0] * 0.3), np.zeros(3))}
    for side, sign in (("Right", 1.0), ("Left", -1.0)):
        flex, abd, elbow = arms[side]
        pose[f"{side}UpperArm"] = (B.rz(sign * abd) @ B.rx(flex), np.zeros(3))
        pose[f"{side}LowerArm"] = (B.rx(elbow), np.zeros(3))
        pose[f"{side}Hand"] = (B.rx(-10), np.zeros(3))
        thigh, knee = legs[side]
        pose[f"{side}UpperLeg"] = (B.rx(thigh), np.zeros(3))
        pose[f"{side}LowerLeg"] = (B.rx(-knee), np.zeros(3))
        pose[f"{side}Foot"] = (B.rx(knee * 0.25), np.zeros(3))
    pose["Head"] = (np.eye(3), np.zeros(3))
    return pose


def air_dash(direction):
    """One air dash per direction relative to facing: Forward (arms swept back, body pitched into it, front knee driven
    up, back leg trailing), Backward (leaning back, arms thrown forward), Left / Right (banked into it, arms trailing
    to the outside, legs tucked)."""
    if direction == "Forward":
        full = _dash_pose((28, 0), {"Right": (-70, 22, 18), "Left": (-70, 22, 18)}, {"Right": (55, 95), "Left": (-22, 50)})
        start = _dash_pose((10, 0), {"Right": (-30, 12, 25), "Left": (-30, 12, 25)}, {"Right": (25, 50), "Left": (-8, 30)})
        settle = _dash_pose((12, 0), {"Right": (-35, 18, 30), "Left": (-35, 18, 30)}, {"Right": (35, 70), "Left": (5, 45)})
    elif direction == "Backward":
        full = _dash_pose((-18, 0), {"Right": (45, 30, 25), "Left": (45, 30, 25)}, {"Right": (45, 80), "Left": (40, 75)})
        start = _dash_pose((-6, 0), {"Right": (20, 15, 25), "Left": (20, 15, 25)}, {"Right": (20, 40), "Left": (18, 38)})
        settle = _dash_pose((-6, 0), {"Right": (20, 20, 30), "Left": (20, 20, 30)}, {"Right": (30, 60), "Left": (28, 58)})
    else:  # Left; Right is its mirror
        full = _dash_pose((8, 24), {"Right": (-45, 50, 20), "Left": (-40, 8, 30)}, {"Right": (35, 85), "Left": (25, 70)})
        start = _dash_pose((4, 10), {"Right": (-20, 25, 25), "Left": (-15, 8, 25)}, {"Right": (15, 40), "Left": (12, 35)})
        settle = _dash_pose((4, 8), {"Right": (-25, 25, 30), "Left": (-20, 10, 30)}, {"Right": (25, 60), "Left": (20, 50)})
    n = int(round(DASH_SECONDS * FPS)) + 1
    keys = [start, full, full, settle]
    times = np.array([0.0, 0.08, 0.36, DASH_SECONDS]) / DASH_SECONDS
    frames = _resample(keys, times, n)
    return mirror(frames) if direction == "Right" else frames


# === the player's set =============================================================================================
# GAIT tuning. STRIDE stretches each loop's foot path (stride_warp) as far as the pelvis drop stays invisible (measured
# 2026-10-09: walk/run x1.3, sprint x1.15); the measured ground speed it yields is what CharacterAnimator divides the
# body speed by. PITCH brings the capture's torso lean to the Elden Ring frame study (ELDEN_RING_LOCOMOTION_STUDY.md:
# walk ~5, run ~16, sprint ~30 deg; capture: 10 / 19.5 / 34).
# QUICKEN shortens ground contact (stance_warp) so a loop covers more ground at the same tempo (owner 2026-10-09:
# "the legs look like a roadrunner"). The sprint keeps its natural stride (owner: taller, not crouched).
STRIDE = {"WalkForward": 1.3, "RunForward": 1.2, "Sprint": 1.0}
LIFT = {"WalkForward": 0.7, "RunForward": 1.1, "Sprint": 1.05}
DIRECTION_WARP = {
    # cycle: seconds per stride cycle, resampled to the forward gait's cadence; the longer stride keeps the foot
    # speed, and the lead leg reaches out (owner: it stayed stiff under the body).
    "WalkSide": dict(stride=1.85, lift=0.75, bob=0.6, cycle=1.25),
    "RunSide": dict(stride=1.6, lift=0.8, bob=0.7, cycle=0.8),
    "WalkBack": dict(stride=1.2, lift=0.7, bob=0.4),
    "RunBack": dict(stride=1.15, lift=0.8, bob=0.4),
}
QUICKEN = {"RunForward": 1.6, "Sprint": 1.6}
PITCH = {"WalkForward": -5.0, "RunForward": -3.5, "Sprint": -4.0}
TWIST = {"RunForward": 0.5, "Sprint": 0.5}


def loop_clip(src, slot, pitch=0.0):
    fr = loop_face(load(src))
    fr = square_legs(stance_warp(fr, QUICKEN.get(slot, 1.0)))
    fr = stride_warp(fr, STRIDE.get(slot, 1.0), LIFT.get(slot, 1.0), level=True)
    fr = center_torso(posture(fr, torso_pitch=PITCH.get(slot, 0.0) + pitch), TWIST.get(slot, 1.0))
    return carriage(fr, slot, left_contact(fr))


def direction_clip(src, gait):
    """A strafe or backpedal loop (owner 2026-10-13: sideways running splayed the forward run's legs). The capture's
    legs are kept as stepped (square_legs / stride_warp assume forward travel), the pelvis is held over the root, the
    run's ground contact is quickened like the forward run's, and the arms take the relaxed side carriage."""
    fr = in_place(loop_face(load(src)))
    if gait == "Run":
        fr = stance_warp(fr, QUICKEN["RunForward"])
    # Owner 2026-10-13: the strafes stepped too short, the backpedal bobbed, the walk swing knee folded ~90 deg
    # (the Elden Ring walk swings ~60-65). Strafes stretch sideways, backpedals forward-aft; lift lowers the swing.
    side = "Back" not in src
    w = DIRECTION_WARP[gait + ("Side" if side else "Back")]
    if w.get("cycle"):  # owner 2026-10-13: strafes stepped much faster than the forward gaits; slow to their cadence
        n_out = round(w["cycle"] * FPS) + 1
        fr = _resample(fr, np.linspace(0.0, 1.0, len(fr)), n_out)
    fr = stride_warp(fr, w["stride"], w["lift"], axis=0 if side else 2, bob=w["bob"], min_half_width=0.32 if side else 0.0, level=True)
    fr = center_torso(posture(fr, torso_pitch=PITCH.get(gait + "Forward", 0.0) * 0.5), TWIST.get("RunForward", 1.0))
    return carriage(fr, gait + "Side", left_contact(fr))


def one_shot(src, trim=None, turn=False):
    fr = load(src, trim)
    fr = unturn(fr) if turn else face(fr)
    return in_place(fr)


# Owner idle/stop correction: feet visibly apart, centered hips/chest and a little knee softness.
IDLE_HALF_WIDTH = 0.70
IDLE_STAGGER = 0.08
IDLE_PELVIS_Y = -0.035


def settled_legs(pose, targets, foot_rotations, knee_blend=1.0):
    """Keep authored ankle targets planted while resolving the exact R15 legs with the existing two-bone helper."""
    new = dict(pose)
    source = world(pose)
    need = 0.0
    for side, ankle in targets.items():
        h = source[f"{side}UpperLeg"][1]
        horizontal = float(np.linalg.norm((ankle - h)[[0, 2]]))
        vertical = math.sqrt(max(0.0, LEG_REACH * LEG_REACH - horizontal * horizontal))
        need = max(need, h[1] - ankle[1] - vertical)
    r, t = new["LowerTorso"]
    new["LowerTorso"] = (r, t - np.array([0.0, max(0.0, need), 0.0]))
    fk = world(new)
    for side, ankle in targets.items():
        h = fk[f"{side}UpperLeg"][1]
        original_knee = source[f"{side}LowerLeg"][1] - source[f"{side}UpperLeg"][1] + h
        pole = original_knee * (1.0 - knee_blend) + (h + np.array([0.0, -0.5, -0.25])) * knee_blend
        knee = _two_bone(h, ankle, pole, B.THIGH, B.SHIN)
        ru0, rl0 = source[f"{side}UpperLeg"][0], source[f"{side}LowerLeg"][0]
        ru = B.rot_between(ru0 @ np.array(OFF[f"{side}LowerLeg"]), knee - h) @ ru0
        rl = B.rot_between(rl0 @ np.array(OFF[f"{side}Foot"]), ankle - knee) @ rl0
        new[f"{side}UpperLeg"] = (fk["LowerTorso"][0].T @ ru, np.zeros(3))
        new[f"{side}LowerLeg"] = (ru.T @ rl, np.zeros(3))
        new[f"{side}Foot"] = (rl.T @ foot_rotations[side], np.zeros(3))
    return new


def balanced_idle(frames):
    """Subtle captured arm breathing over a centered, upright and softly planted resting stance."""
    out = []
    size, centre = B.PART_BOX["LeftFoot"]
    ankle_y = B.FLOOR_Y - centre[1] + size[1] / 2
    targets = {"Left": np.array([-IDLE_HALF_WIDTH, ankle_y, -IDLE_STAGGER]),
               "Right": np.array([IDLE_HALF_WIDTH, ankle_y, IDLE_STAGGER])}
    rotations = {"Left": B.ry(6.0), "Right": B.ry(-6.0)}
    for i, pose in enumerate(frames):
        breath = math.sin(2.0 * math.pi * i / max(1, len(frames) - 1))
        new = dict(pose)
        new["LowerTorso"] = (B.ry(0.15 * breath), np.array([0.0, IDLE_PELVIS_Y + 0.003 * breath, 0.0]))
        new["UpperTorso"] = (B.rx(0.45 * breath), np.zeros(3))
        out.append(settled_legs(new, targets, rotations))
    return out


def settle_stop(frames, planted, idle):
    """Preserve the braking entry, then step the trailing foot outward and settle into the shared idle pose."""
    start = [world(p) for p in frames]
    end = world(idle)
    n = len(frames)
    out = []
    for i, pose in enumerate(frames):
        phase = i / max(1, n - 1)
        u = min(1.0, max(0.0, (phase - 0.08) / 0.92))
        u = u * u * (3.0 - 2.0 * u)
        new = {part: (B.mat_of(B.slerp(B.quat_of(r), B.quat_of(idle[part][0]), u)), t + (idle[part][1] - t) * u)
               for part, (r, t) in pose.items()}
        targets, rotations = {}, {}
        for side in ("Left", "Right"):
            a, b, lift = (0.57, 0.96, 0.045) if side == planted else (0.12, 0.67, 0.09)
            j = 0 if side == planted else round(a * (n - 1))
            point, rot = start[j][f"{side}Foot"][1], start[j][f"{side}Foot"][0]
            v = min(1.0, max(0.0, (phase - a) / (b - a)))
            e = v * v * (3.0 - 2.0 * v)
            if phase < a and side != planted:
                point, rot = start[i][f"{side}Foot"][1], start[i][f"{side}Foot"][0]
            target = point + (end[f"{side}Foot"][1] - point) * e
            target = target + np.array([0.0, lift * math.sin(math.pi * v), 0.0])
            targets[side] = target
            rotations[side] = B.mat_of(B.slerp(B.quat_of(rot), B.quat_of(end[f"{side}Foot"][0]), e))
        out.append(settled_legs(new, targets, rotations, knee_blend=u))
    out[0] = dict(frames[0])
    out[-1] = dict(idle)
    return out


def build_set():
    """{slot: (frames, loop)} for every slot this file owns."""
    clips = {
        "Idle": (balanced_idle(carriage(loop_face(load("Unarmed_Idle")), "Idle", 0.0)), True),
        "WalkForward": (loop_clip("Unarmed_Walk_Forward", "WalkForward"), True),
        "RunForward": (loop_clip("Unarmed_Run_Forward", "RunForward"), True),
        "Sprint": (loop_clip("Standing_Sprint_Forward", "Sprint"), True),
        # The directional set (CharacterAnimator plays it once all four directions of a gait exist).
        "WalkBackward": (direction_clip("Unarmed_Walk_Back", "Walk"), True),
        "WalkLeft": (direction_clip("Left_Strafe_Walk", "Walk"), True),
        "WalkRight": (direction_clip("Right_Strafe_Walk", "Walk"), True),
        "RunBackward": (direction_clip("Unarmed_Run_Back", "Run"), True),
        "RunLeft": (direction_clip("Left_Strafe", "Run"), True),
        "RunRight": (direction_clip("Right_Strafe", "Run"), True),
        "Fall": (loop_face(load("Falling_Idle")), True),
        "JumpStart": (strip_rise(one_shot("Unarmed_Jump", (22, 30))), False),
        "LandSoft": (one_shot("Unarmed_Jump", (45, 66)), False),
        "LandHard": (one_shot("Falling_To_Landing", (8, 30)), False),
        "WalkStart": (one_shot("Start_Walking", (9, 54)), False),
        **{f"AirDash{d}": (air_dash(d), False) for d in ("Forward", "Backward", "Left", "Right")},
        # Pivot (owner: the body snaps round with the controller's fast reversal turn; the clip only plants and
        # dips): the braking plant of the run stop. A walk reverses with the turn alone.
        "RunPivot": (one_shot("Run_To_Stop", (0, 12)), False),
    }
    # Stops: one capture per gait, mirrored for the other foot; named by the foot planted as the stop begins.
    # The walk's stop (the normal pace, owner 2026-10-09: "not as exaggerated"): a closing step and settle, ~1 s.
    # Trimmed where the actor is nearly stopped (frames 45-78), so the planted feet barely skate under a held pelvis.
    for gait, src, trim in (("Walk", "Stop_Walking", (45, 78)), ("Run", "Run_To_Stop", None)):
        fr = one_shot(src, trim)
        foot = planted_at(fr, 0)
        other = "Right" if foot == "Left" else "Left"
        clips[f"{gait}Stop{foot}"] = (settle_stop(fr, foot, clips["Idle"][0][0]), False)
        clips[f"{gait}Stop{other}"] = (settle_stop(mirror(fr), other, clips["Idle"][0][0]), False)
    return {slot: (level_head(frames), loop) for slot, (frames, loop) in clips.items()}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    out_dir = argv[argv.index("--out") + 1] if "--out" in argv else OUT
    import run_gait

    clips = {slot: clip for slot, clip in build_set().items() if slot not in run_gait.GAITS}  # run_gait.py owns those
    with open(SPEEDS, encoding="utf-8") as fh:
        kept = json.load(fh)
    speeds, contacts = ({slot: kept[key][slot] for slot in run_gait.GAITS} for key in ("speeds", "contacts"))
    for slot, (frames, loop) in clips.items():
        if only and slot not in only:
            continue
        path, length, gs = export(slot, frames, loop, out_dir=out_dir)
        line = f"{slot:14s} {length:5.2f}s"
        if loop and slot not in ("Idle", "Fall"):
            speeds[slot] = round(gs, 2)
            contacts[slot] = round(left_contact(frames), 3)
            line += f"  ground {gs:5.2f} studs/s  left contact {contacts[slot]:.3f}"
        print(line)
    if out_dir == OUT and only is None:
        with open(SPEEDS, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"speeds": speeds, "contacts": contacts}, fh, indent=1, sort_keys=True)
            fh.write("\n")
        owned = set()
        if os.path.isfile(OWNED):
            with open(OWNED, encoding="utf-8") as fh:
                owned = set(json.load(fh))
        owned |= set(clips)
        with open(OWNED, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(sorted(owned), fh, indent=1)
            fh.write("\n")
        print(f"wrote {len(clips)} clips, {SPEEDS}, {OWNED}")


if __name__ == "__main__":
    main()
