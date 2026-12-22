"""WIND-UP INERTIA: re-times how an attack's sword lifts (owner, 2026-12-22: "it starts slow, gets a little faster,
and comes down quickly").

A wind-up keyed as several poses eases to a stop at each one, so the tip lurches (L1 hit 92 studs/s in its second
frame, sank to 45, hit 98, then stalled). This keeps every pose, the blade's path and its edge exactly as authored
and only changes WHEN they happen: the tip's travel over the wind-up follows one slow-in curve that builds, then
hangs for a moment at the top. Everything after the wind-up is shifted, never re-timed.

    python tools/windup.py        # rebuild the clips in SPECS from their archived originals

combat_rig.py export calls apply() on the same clips, so a rig re-bake keeps the inertia. When a spec's `add`
changes, move the attack's timings in Content/Weapons/Sword.luau by the same amount.
"""

import os
import sys
import xml.etree.ElementTree as ET

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r15_body as B  # noqa: E402

ROOT = os.path.dirname(HERE)
FPS = 30
HISTORY = os.path.join(ROOT, "assets", "source", "animation", "history")
BEFORE = {
    False: os.path.join(HISTORY, "sword_onehand", "19_windup_stride_draw", "before"),
    True: os.path.join(HISTORY, "sword_twohand", "05_inertia_living_carry_run_lunge", "before"),
}  # by two-handed
OUT = os.path.join(ROOT, "assets", "rbxm", "animations")
TIP_STUDS = 4.0
RA = {
    False: B.rx(-90) @ B.euler(-15.0, 90.0, 0.0),  # Sword.luau grip ONE
    True: B.rx(-90) @ B.euler(-25.0, 75.0, 0.0),  # grip TWO
}

# end: the top of the wind-up in the original clip (s); add: seconds the wind-up gains; slow / settle: how late the
# lift gathers speed and how softly it arrives (1 = constant speed at that end).
SPECS = {
    "STANCE_ATK_SWEEP_L1": dict(end=0.32, add=0.11, slow=2.7, settle=1.7),
    "STANCE_ATK_SWEEP_L1R": dict(end=0.1, add=0.05, slow=2.2, settle=1.0),
    "STANCE_ATK_SWEEP_H1": dict(end=0.5, add=0.0, slow=2.4, settle=1.6),
    "STANCE_ATK_SWEEP2H_L1": dict(end=0.31, add=0.11, slow=2.6, settle=1.7),
    "STANCE_ATK_SWEEP2H_H1": dict(end=0.5, add=0.0, slow=2.2, settle=1.6),
}


def read(path):
    frames = []
    for kf in ET.parse(path).getroot().iter("Item"):
        if kf.get("class") != "Keyframe":
            continue
        t = next(float(p.text) for p in kf.find("Properties") if p.get("name") == "Time")
        pose = {}
        for item in kf.iter("Item"):
            if item.get("class") != "Pose":
                continue
            props = item.find("Properties")
            name = next(p.text for p in props if p.get("name") == "Name")
            cf = next(p for p in props if p.get("name") == "CFrame")
            r = np.array([[float(cf.find(f"R{i}{j}").text) for j in range(3)] for i in range(3)])
            pose[name] = (r, np.array([float(cf.find(a).text) for a in "XYZ"]))
        frames.append((t, pose))
    return sorted(frames, key=lambda f: f[0])


def at(frames, t):
    for (t0, a), (t1, b) in zip(frames, frames[1:]):
        if t <= t1 + 1e-9:
            u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
            return {n: (B.mat_of(B.slerp(B.quat_of(a[n][0]), B.quat_of(b[n][0]), u)), a[n][1] * (1 - u) + b[n][1] * u) for n in a}
    return frames[-1][1]


def two_handed(name):
    return "2H" in name


def tip(pose, two=False):
    values = {n: rt for n, rt in pose.items() if n != "HumanoidRootPart"}
    r, joint = B.fk(values)["RightHand"][:2]
    return np.asarray(joint) + np.asarray(r) @ (np.array([0.0, -0.283, 0.0]) + RA[two][:, 1] * TIP_STUDS)


def clock(frames, spec, two=False):
    """new seconds -> original seconds."""
    fine = np.linspace(0.0, spec["end"], 241)
    points = np.array([tip(at(frames, t), two) for t in fine])
    travel = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    travel = travel / travel[-1] + np.linspace(0, 1e-6, len(fine))  # strictly rising
    new_end = spec["end"] + spec["add"]
    u = np.linspace(0.0, 1.0, 2001)
    density = u ** (spec["slow"] - 1) * (1 - u) ** (spec["settle"] - 1)
    share = np.concatenate([[0.0], np.cumsum((density[1:] + density[:-1]) / 2)])
    share /= share[-1]

    def original(t):
        if t >= new_end:
            return t - spec["add"]
        return float(np.interp(np.interp(t / new_end, u, share), travel / travel[-1], fine))

    return original


def apply(src, dst, name):
    import gen_player_anims as G

    spec, frames = SPECS[name], read(src)
    original, length = clock(frames, spec, two_handed(name)), frames[-1][0] + spec["add"]
    n = round(length * FPS)
    times = [i * length / n for i in range(n + 1)]
    keys, prev = [], {}
    for t in times:
        pose = {}
        for part, (r, p) in at(frames, original(t)).items():
            if part == "HumanoidRootPart":
                continue
            prev[part] = B.euler_of(r, prev.get(part))
            pose[part] = (*prev[part], *p)
        keys.append(dict(t=t / length, pose=pose))
    data = G.build(name, dict(keys=keys, length=length, loop=False, mask="full", preserve_keys=True, free_root=True))
    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data)
    print(f"{name}: wind-up {spec['end']:.2f} -> {spec['end'] + spec['add']:.2f} s, clip {length:.3f} s")


if __name__ == "__main__":
    for clip in SPECS:
        apply(os.path.join(BEFORE[two_handed(clip)], clip + ".rbxmx"), os.path.join(OUT, clip + ".rbxmx"), clip)
