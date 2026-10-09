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
    """Studs/s the planted (lower) foot slides back relative to the body: the speed the clip covers ground at."""
    a = ankles(frames)
    travel = 0.0
    for i in range(1, len(a)):
        foot = "L" if a[i]["L"][1] < a[i]["R"][1] else "R"
        if (a[i - 1]["L"][1] < a[i - 1]["R"][1]) == (foot == "L"):
            d = a[i][foot] - a[i - 1][foot]
            travel += math.hypot(d[0], d[2])
    return travel / length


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


def stride_warp(frames, stride, lift=1.0, drop_smooth=1.5):
    """Stretch each ankle's path fore-aft about its hip by `stride` (and its height above the lowest point by
    `lift`), re-solve both legs with two-bone IK, and lower the pelvis where a stretched foot would be out of
    reach (smoothed over neighbouring frames)."""
    if abs(stride - 1.0) < 1e-6 and abs(lift - 1.0) < 1e-6:
        return frames
    base = [world(p) for p in frames]
    floor = {s: min(f[f"{s}Foot"][1][1] for f in base) for s in ("Left", "Right")}
    targets, drops = [], []
    for f in base:
        t, need = {}, 0.0
        for s in ("Left", "Right"):
            h = f[f"{s}UpperLeg"][1]
            a = f[f"{s}Foot"][1].copy()
            a[2] = h[2] + (a[2] - h[2]) * stride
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
    for pose, f, t, drop in zip(frames, base, targets, drops):
        new = {k: (np.array(v[0]), np.array(v[1])) for k, v in pose.items()}
        r_pel, t_pel = new["LowerTorso"]
        new["LowerTorso"] = (r_pel, t_pel + np.array([0.0, -drop, 0.0]))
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
    """Remove the pelvis's horizontal travel (the controller moves the character); keep its height."""
    t0 = frames[0]["LowerTorso"][1]
    out = []
    for pose in frames:
        r, t = pose["LowerTorso"]
        new = dict(pose)
        new["LowerTorso"] = (r, np.array([t0[0], t[1] if keep_y else t0[1], t0[2]]))
        out.append(new)
    return out


# === posture ======================================================================================================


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


# === the player's set =============================================================================================
# GAIT tuning. STRIDE stretches each loop's foot path (stride_warp) as far as the pelvis drop stays invisible (measured
# 2026-10-09: walk/run x1.3, sprint x1.15); the measured ground speed it yields is what CharacterAnimator divides the
# body speed by. PITCH brings the capture's torso lean to the Elden Ring frame study (ELDEN_RING_LOCOMOTION_STUDY.md:
# walk ~5, run ~16, sprint ~30 deg; capture: 10 / 19.5 / 34).
STRIDE = {"WalkForward": 1.3, "RunForward": 1.3, "Sprint": 1.15}
LIFT = {"WalkForward": 1.0, "RunForward": 1.1, "Sprint": 1.1}
PITCH = {"WalkForward": -5.0, "RunForward": -3.5, "Sprint": -4.0}


def loop_clip(src, slot, pitch=0.0):
    fr = loop_face(load(src))
    fr = stride_warp(fr, STRIDE.get(slot, 1.0), LIFT.get(slot, 1.0))
    return posture(fr, torso_pitch=PITCH.get(slot, 0.0) + pitch)


def one_shot(src, trim=None, turn=False):
    fr = load(src, trim)
    fr = unturn(fr) if turn else face(fr)
    return in_place(fr)


def build_set():
    """{slot: (frames, loop)} for every slot this file owns."""
    clips = {
        "Idle": (loop_face(load("Unarmed_Idle")), True),
        "WalkForward": (loop_clip("Unarmed_Walk_Forward", "WalkForward"), True),
        "RunForward": (loop_clip("Unarmed_Run_Forward", "RunForward"), True),
        "Sprint": (loop_clip("Standing_Sprint_Forward", "Sprint"), True),
        "Fall": (loop_face(load("Falling_Idle")), True),
        "JumpStart": (strip_rise(one_shot("Unarmed_Jump", (22, 30))), False),
        "LandSoft": (one_shot("Unarmed_Jump", (45, 66)), False),
        "LandHard": (one_shot("Falling_To_Landing", (8, 30)), False),
        "WalkStart": (one_shot("Start_Walking", (9, 54)), False),
        "WalkPivot": (one_shot("Walking_Turn_180", turn=True), False),
        "RunPivot": (one_shot("Running_Turn_180", turn=True), False),
    }
    # Stops: one capture per gait, mirrored for the other foot; named by the foot planted as the stop begins.
    for gait, src, trim in (("Walk", "Stop_Walking", (30, 75)), ("Run", "Run_To_Stop", None)):
        fr = one_shot(src, trim)
        foot = planted_at(fr, 0)
        other = "Right" if foot == "Left" else "Left"
        clips[f"{gait}Stop{foot}"] = (fr, False)
        clips[f"{gait}Stop{other}"] = (mirror(fr), False)
    return clips


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    out_dir = argv[argv.index("--out") + 1] if "--out" in argv else OUT
    clips = build_set()
    speeds, contacts = {}, {}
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
