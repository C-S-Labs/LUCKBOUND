"""Per-frame diagnostics of baked weapon clips (the checks used to finish the sword, 2026-10-08..10).

    python tools/rig_diag.py arms   CLIP [t0 t1] [--weapon FIXTURE_SWEEP --grip ONE]
    python tools/rig_diag.py blade  CLIP [t0 t1] [--weapon ... --grip ...]
    python tools/rig_diag.py choppy CLIP [CLIP ...] [--weapon ... --grip ...]
    python tools/rig_diag.py hilt   CLIP [CLIP ...] [--weapon ... --grip ...]

CLIP is a name in assets/rbxm/animations (or a path to an .rbxmx; --dir DIR reads another folder).

  arms    per frame, both arms: shoulder twist, upper-arm elevation from hanging, forearm pronation, wrist flex /
          deviation, the largest joint step from the previous frame (degrees). Elevation should stay <= ~95 (R15
          shoulders deform above it); steps > ~25 deg read as pops.
  blade   per frame: the blade's turn from the previous frame (deg; > ~45 is a spin) and its clearance from the body
          (studs, negative = inside a part, with the part's name), the hilt included.
  choppy  per clip: the worst arm joint step, frames over 15 / 25 deg, and blade stop-starts (speed dips).
  hilt    per clip: the worst clearance of the HILT (pommel to guard) from the body over the whole clip (carries and
          idles push it into the torso first).
"""

import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import clip_check as CC  # noqa: E402
import grip_fk as G  # noqa: E402
import grip_table  # noqa: E402
import preview_render as PR  # noqa: E402
import r15_body as B  # noqa: E402

ANIMS = os.path.join(ROOT, "assets", "rbxm", "animations")
ARMS = ("RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand")


def load(name, directory):
    path = name if name.endswith(".rbxmx") else os.path.join(directory, name + ".rbxmx")
    return PR.parse_clip(path)[2]


def weapon_axis(fr, grip):
    """(R, grip point, root) of the weapon: R's column 1 is the blade, the root sits Grip.Offset below the fist."""
    rw, pw = G.weapon_world(fr, grip)
    root = pw - rw @ np.array(grip["g"], float)
    return rw, pw, root


def cmd_arms(data, t0, t1, grip):
    prev = None
    for t, pose, _ in data:
        if not (t0 - 1e-6 <= t <= t1 + 1e-6):
            prev = pose
            continue
        out = [f"{t:.3f}"]
        for side in ("Right", "Left"):
            ua, la, hd = pose[f"{side}UpperArm"][0], pose[f"{side}LowerArm"][0], pose[f"{side}Hand"][0]
            sh_tw = CC._twist_about_y(ua)
            elev = math.degrees(math.acos(max(-1, min(1, -(ua @ np.array([0, -1.0, 0]))[1]))))
            tw, fl, dv = CC._wrist_angles(hd)
            pron = CC._twist_about_y(la) + tw
            step = max(CC.joint_angle(prev[p][0], pose[p][0]) for p in (f"{side}UpperArm", f"{side}LowerArm", f"{side}Hand")) if prev else 0
            out.append(f"{side[0]}: shTw {sh_tw:5.0f} elev {elev:4.0f} pron {pron:5.0f} wrist {fl:4.0f}/{dv:4.0f} step {step:4.0f}")
        print("  ".join(out))
        prev = pose


def _clearance(fr, grip, length):
    rw, pw, root = weapon_axis(fr, grip)
    pts = [root + rw @ np.array([0, y, 0]) for y in np.arange(-0.55, length + 0.01, 0.3)]
    return B.clearance(pts, [0.15] * len(pts), B.primitives_world(fr), skip=("RightForearm", "RightHand"))


def cmd_blade(data, t0, t1, grip, length):
    prev = None
    for t, pose, _ in data:
        fr = B.fk(pose)
        rw = weapon_axis(fr, grip)[0]
        turn = CC.joint_angle(prev, rw) if prev is not None else 0.0
        prev = rw
        if t0 - 1e-6 <= t <= t1 + 1e-6:
            c = _clearance(fr, grip, length)
            print(f"{t:.3f}  turn {turn:5.0f}  clearance {c[0]:+.2f} {c[2]}")


def cmd_choppy(names, directory, grip):
    for name in names:
        data = load(name, directory)
        jumps, speeds, prev = [], [], None
        for _, pose, _ in data:
            fr = B.fk(pose)
            rw, pw, _ = weapon_axis(fr, grip)
            tip = pw + rw[:, 1] * 5
            if prev is not None:
                jumps.append(max(CC.joint_angle(prev[0][p][0], pose[p][0]) for p in ARMS if p in pose and p in prev[0]))
                speeds.append(float(np.linalg.norm(tip - prev[1]) * 30))
            prev = (pose, tip)
        v, stops = np.array(speeds), 0
        for i in range(3, len(v) - 3):
            before, after = v[i - 3 : i].max(), v[i + 1 : i + 4].max()
            if v[i] < 0.35 * min(before, after) and min(before, after) > 40:
                stops += 1
        j = np.array(jumps)
        print(f"{name:32s} arm step max {j.max():5.1f}  >25: {int((j > 25).sum()):2d}  >15: {int((j > 15).sum()):2d}  blade stutters {stops}")


def cmd_hilt(names, directory, grip):
    for name in names:
        worst = (9.0, None, None)
        for t, pose, _ in load(name, directory):
            fr = B.fk(pose)
            rw, pw, root = weapon_axis(fr, grip)
            pts = [root + rw @ np.array([0, y, 0]) for y in (-0.55, -0.3, 0.0)]
            c = B.clearance(pts, [0.17] * 3, B.primitives_world(fr), skip=("RightForearm", "LeftForearm", "RightHand", "LeftHand"))
            if c[0] < worst[0]:
                worst = (c[0], t, c[2])
        print(f"{name:32s} hilt clearance {worst[0]:+.2f} at {worst[1]:.2f}s ({worst[2]})")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=("arms", "blade", "choppy", "hilt"))
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--weapon", default="FIXTURE_SWEEP")
    ap.add_argument("--grip", default="ONE")
    ap.add_argument("--dir", default=ANIMS)
    ap.add_argument("--length", type=float, default=5.0, help="blade length past the weapon root, studs")
    a = ap.parse_args(argv)
    grip = grip_table.GRIPS[(a.weapon, a.grip)]
    if a.mode in ("arms", "blade"):
        name = a.clips[0]
        t0 = float(a.clips[1]) if len(a.clips) > 1 else 0.0
        t1 = float(a.clips[2]) if len(a.clips) > 2 else 1e9
        data = load(name, a.dir)
        if a.mode == "arms":
            cmd_arms(data, t0, t1, grip)
        else:
            cmd_blade(data, t0, t1, grip, a.length)
    elif a.mode == "choppy":
        cmd_choppy(a.clips, a.dir, grip)
    else:
        cmd_hilt(a.clips, a.dir, grip)


if __name__ == "__main__":
    main()
