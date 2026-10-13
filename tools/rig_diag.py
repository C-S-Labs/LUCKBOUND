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
    rw, root = G.weapon_world(fr, grip)
    gp = root + rw @ np.array(grip["g"], float)
    return rw, gp, root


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


def geometry(weapon, grip, length=None):
    """Content part bounds/radii; hilt means furniture or the butt-to-front-hand shaft section.

    Block radii conservatively circumscribe their cross sections; the ball radius is exact.
    length overrides the forward root-local tip bound, while retaining content butt geometry.
    """
    model = grip_table.parse_models()[weapon]
    parts = model["parts"]
    bounds = [(p["offset"][1] - p["size"][1] / 2, p["offset"][1] + p["size"][1] / 2) for p in parts]
    lo, hi = min(a for a, b in bounds), max(b for a, b in bounds)
    if length is not None:
        hi = length
    if hi <= lo:
        raise ValueError("Forward tip bound must exceed the content butt bound")
    pole = any(p["name"].lower() == "shaft" for p in parts)
    front_hand = max(grip["g"][1], grip.get("left") if grip.get("left") is not None else grip["g"][1])
    profile, hilt = [], []
    for p, (a, b) in zip(parts, bounds):
        sx, sy, sz = p["size"]
        radius = sx / 2 if p["shape"] == "Ball" else math.hypot(sx, sz) / 2
        row = dict(lo=a, hi=min(b, hi), radius=radius, offset=p["offset"], name=p["name"])
        profile.append(row)
        if pole:
            if a <= front_hand:
                hilt.append(dict(row, hi=min(row["hi"], front_hand)))
        elif p["name"].lower() not in ("blade", "head", "orb"):
            hilt.append(row)
    return dict(lo=lo, hi=hi, profile=profile, hilt=hilt)


def geometry_samples(fr, grip, geom, *, hilt=False):
    rw, gp, root = weapon_axis(fr, grip)
    points, radii = [], []
    for row in geom["hilt" if hilt else "profile"]:
        if row["hi"] < row["lo"]:
            continue
        n = max(1, math.ceil((row["hi"] - row["lo"]) / 0.3))
        for y in np.linspace(row["lo"], row["hi"], n + 1):
            points.append(root + rw @ np.array((row["offset"][0], y, row["offset"][2])))
            radii.append(row["radius"])
    return points, radii


def _clearance(fr, grip, geom, *, hilt=False):
    points, radii = geometry_samples(fr, grip, geom, hilt=hilt)
    prims = B.primitives_world(fr)
    palms = [(side, G.grip_point(fr, side)) for side in ("Right", "Left")]
    best = (math.inf, -1, "", np.zeros(3))
    for i, (point, radius) in enumerate(zip(points, radii)):
        # Ignore only gripping limb surfaces close to their palm; torso/head/legs remain checked there.
        skip = tuple(side + part for side, palm in palms if np.linalg.norm(point - palm) < G.HAND_ZONE + radius for part in ("Hand", "Forearm"))
        c = B.clearance([point], [radius], prims, skip=skip)
        if c[0] < best[0]:
            best = (c[0], i, c[2], c[3])
    return best


def cmd_blade(data, t0, t1, grip, geom):
    prev = None
    for t, pose, _ in data:
        fr = B.fk(pose)
        rw = weapon_axis(fr, grip)[0]
        turn = CC.joint_angle(prev, rw) if prev is not None else 0.0
        prev = rw
        if t0 - 1e-6 <= t <= t1 + 1e-6:
            c = _clearance(fr, grip, geom)
            print(f"{t:.3f}  turn {turn:5.0f}  clearance {c[0]:+.2f} {c[2]}")


def cmd_choppy(names, directory, grip, geom):
    for name in names:
        data = load(name, directory)
        jumps, speeds, prev = [], [], None
        for _, pose, _ in data:
            fr = B.fk(pose)
            rw, gp, root = weapon_axis(fr, grip)
            tip = root + rw[:, 1] * geom["hi"]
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


def cmd_hilt(names, directory, grip, geom):
    for name in names:
        worst = (math.inf, None, None)
        for t, pose, _ in load(name, directory):
            fr = B.fk(pose)
            c = _clearance(fr, grip, geom, hilt=True)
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
    ap.add_argument("--length", type=float, default=None, help="override forward root-local tip bound; default: content geometry")
    a = ap.parse_args(argv)
    grip = grip_table.GRIPS[(a.weapon, a.grip)]
    geom = geometry(a.weapon, grip, a.length)
    if a.mode in ("arms", "blade"):
        name = a.clips[0]
        t0 = float(a.clips[1]) if len(a.clips) > 1 else 0.0
        t1 = float(a.clips[2]) if len(a.clips) > 2 else 1e9
        data = load(name, a.dir)
        if a.mode == "arms":
            cmd_arms(data, t0, t1, grip)
        else:
            cmd_blade(data, t0, t1, grip, geom)
    elif a.mode == "choppy":
        cmd_choppy(a.clips, a.dir, grip, geom)
    else:
        cmd_hilt(a.clips, a.dir, grip, geom)


if __name__ == "__main__":
    main()
