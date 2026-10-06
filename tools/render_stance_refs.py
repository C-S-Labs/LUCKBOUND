"""Reference images for the weapon stance fixture clips.

    python tools/render_stance_refs.py [out_dir]

Renders posed stick figures straight from the clip data in tools/stance_clips.py
(the same keys the generator bakes), using the generator's own R15 joint table
and forward kinematics. The weapon is drawn from the TRUE grip transform of
tools/grip_fk.py (hand rotation, attachment, Grip.Rotation, Grip.Offset): red dot
= weapon tip, blue = the right fist, orange = the left palm. Attack sheets add the
configured sweep wedge (grey, parsed from Content/Weapons/Fixtures.luau) and the
measured tip path over the Active window (red) in the top view.

These are POSE REFERENCES, not Studio screenshots: the legs are the neutral
standing pose because stance clips never drive them (the shared run / sprint clips
do, in game). Writes PNGs to docs/design/stance_refs/ by default.
"""

from __future__ import annotations

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import gen_player_anims as gen  # noqa: E402
import grip_fk as fk_grip  # noqa: E402
import grip_table  # noqa: E402
import stance_clips  # noqa: E402
import stance_specs  # noqa: E402

ROOT = gen.ROOT
DEFAULT_OUT = os.path.join(ROOT, "docs", "design", "stance_refs")

BODY = "#3a3f4a"
RIGHT = "#2f7fd1"
LEFT = "#d98a2b"
WEAPON = {
    "ONEHAND": "#9aa6b2",
    "SWORD2H": "#7d8da0",
    "HEAVY": "#6f8097",
    "POLEARM": "#a58259",
    "CASTER": "#7e57c2",
    "CASTMELEE": "#9a7bd6",
}
TITLE = {
    "ONEHAND": "FIXTURE_SWEEP  (sword, one hand)",
    "SWORD2H": "FIXTURE_SWEEP  (sword, two hands)",
    "HEAVY": "FIXTURE_HEAVY  (greatsword)",
    "POLEARM": "FIXTURE_THRUST  (spear)",
    "CASTER": "FIXTURE_CAST  (staff, caster grip)",
    "CASTMELEE": "FIXTURE_CAST  (staff, melee grip)",
}
KINDS = ["ONEHAND", "SWORD2H", "HEAVY", "POLEARM", "CASTER", "CASTMELEE"]


def frame_values(clip, u):
    return {p: gen.sample(clip["keys"], p, u, clip["loop"]) for p in gen.PARTS}


def fk(values):
    """World (root space) joint positions and the hand / foot / head tips."""
    ident = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    world = {"HumanoidRootPart": (ident, [0.0, 0.0, 0.0])}
    pos = {}
    for part in gen.PARTS:
        rot0, pos0 = world[gen.PARENT[part]]
        rx, ry, rz, tx, ty, tz = values[part]
        offset = list(gen.JOINTS[part])
        if part != "LowerTorso":
            offset = [offset[0] + tx, offset[1] + ty, offset[2] + tz]
        p = [pos0[i] + d for i, d in enumerate(gen.matvec(rot0, offset))]
        rot = gen.matmul(rot0, gen.euler_xyz(rx, ry, rz))
        world[part] = (rot, p)
        pos[part] = p
        if part in gen.TIPS:
            tip = gen.matvec(rot, gen.TIPS[part])
            pos[part + "_tip"] = [p[i] + tip[i] for i in range(3)]
    return pos


def pose_dict(values):
    """A stance pose dict (tools/grip_fk.py format) from one frame's values."""
    return {
        "UpperTorso": tuple(values["UpperTorso"][:3]),
        "RightUpperArm": tuple(values["RightUpperArm"][:3]),
        "RightLowerArm": tuple(values["RightLowerArm"][:1]),
        "LeftUpperArm": tuple(values["LeftUpperArm"][:3]),
        "LeftLowerArm": tuple(values["LeftLowerArm"][:1]),
    }


def weapon_line(kind, values):
    """Butt and tip of the weapon from the TRUE grip transform, plus the fist and
    left palm points (root space)."""
    pose = pose_dict(values)
    grip = fk_grip.grip_for(kind)
    tip, butt, _ = fk_grip.tip_butt(pose, grip)
    fist, _ = fk_grip.palm(pose, "Right")
    lpalm, _ = fk_grip.palm(pose, "Left")
    return butt, tip, fist, lpalm


SEGMENTS = [
    ("LowerTorso", "UpperTorso", BODY),
    ("UpperTorso", "Head", BODY),
    ("Head", "Head_tip", BODY),
    ("UpperTorso", "RightUpperArm", RIGHT),
    ("RightUpperArm", "RightLowerArm", RIGHT),
    ("RightLowerArm", "RightHand", RIGHT),
    ("RightHand", "RightHand_tip", RIGHT),
    ("UpperTorso", "LeftUpperArm", LEFT),
    ("LeftUpperArm", "LeftLowerArm", LEFT),
    ("LeftLowerArm", "LeftHand", LEFT),
    ("LeftHand", "LeftHand_tip", LEFT),
    ("LowerTorso", "LeftUpperLeg", BODY),
    ("LeftUpperLeg", "LeftLowerLeg", BODY),
    ("LeftLowerLeg", "LeftFoot", BODY),
    ("LeftFoot", "LeftFoot_tip", BODY),
    ("LowerTorso", "RightUpperLeg", BODY),
    ("RightUpperLeg", "RightLowerLeg", BODY),
    ("RightLowerLeg", "RightFoot", BODY),
    ("RightFoot", "RightFoot_tip", BODY),
]


def draw(ax, kind, clip, u, view):
    """One posed figure. view 'front': x = right, y = up. 'side': the character
    faces RIGHT of the image (forward is -Z). 'top': facing UP of the image."""
    values = frame_values(clip, u)
    pos = fk(values)

    def project(p):
        if view == "front":
            return (p[0], p[1])
        if view == "top":
            return (p[0], -p[2])
        return (-p[2], p[1])

    for a, b, colour in SEGMENTS:
        (x0, y0), (x1, y1) = project(pos[a]), project(pos[b])
        ax.plot([x0, x1], [y0, y1], color=colour, lw=2.6, solid_capstyle="round")
    hx, hy = project(pos["Head"])
    ax.add_patch(plt.Circle((hx, hy + 0.55), 0.55, fill=False, color=BODY, lw=2))
    butt, tip, fist, lpalm = weapon_line(kind, values)
    (x0, y0), (x1, y1) = project(butt), project(tip)
    ax.plot([x0, x1], [y0, y1], color=WEAPON[kind], lw=5, solid_capstyle="round", alpha=0.95)
    ax.plot([x0, x1], [y0, y1], color="black", lw=0.8, alpha=0.5)
    ax.plot(*project(tip), marker="o", ms=3.5, color="#c0392b")
    ax.plot(*project(fist), marker="o", ms=4, color=RIGHT, mec="black", mew=0.6)
    if fk_grip.grip_for(kind)["left"] is not None:
        ax.plot(*project(lpalm), marker="o", ms=4, color=LEFT, mec="black", mew=0.6)
    if view == "front":
        ax.set_xlim(-9, 9)
        ax.set_ylim(-3.4, 9.6)
        ax.axhline(fk_grip.FLOOR, color="#bbbbbb", lw=1)
    elif view == "top":
        ax.set_xlim(-11, 11)
        ax.set_ylim(-8, 12)
        ax.plot([0], [0], marker="+", color="#999999")
    else:
        ax.set_xlim(-8.0, 11.0)
        ax.set_ylim(-3.4, 9.6)
        ax.axhline(fk_grip.FLOOR, color="#bbbbbb", lw=1)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#dddddd")


CARRY_ROWS = [
    ("IDLE", 0.0, "Idle"),
    ("WALK", 0.25, "Walk"),
    ("RUN", 0.25, "Run"),
    ("SPRINT", 0.25, "Sprint"),
    ("LOCKON", 0.0, "Lock-on"),
    ("EQUIP", 0.0, "Equip start"),
    ("EQUIP", 0.55, "Equip mid"),
]

ATTACKS = {k: [] for k in KINDS}
for _aid, _d in stance_specs.ATTACK_DEFS.items():
    ATTACKS[_d[0]].append(_aid)


def stance_sheet(kind, clips, out):
    fig, axes = plt.subplots(len(CARRY_ROWS), 3, figsize=(9.0, 3.0 * len(CARRY_ROWS)))
    fig.suptitle(f"{TITLE[kind]}\nstance carry poses (front | side facing right | top facing up)", fontsize=13)
    for row, (suffix, u, label) in enumerate(CARRY_ROWS):
        clip = clips[f"STANCE_{kind}_{suffix}"]
        for col, view in enumerate(("front", "side", "top")):
            ax = axes[row][col]
            draw(ax, kind, clip, u, view)
            if col == 0:
                ax.set_ylabel(label, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out, dpi=100)
    plt.close(fig)


def decorate_top(ax, kind, clip, delivery, active):
    """The configured delivery wedge and the measured tip path, top view."""
    if delivery.get("Kind") == "SWEEP":
        r = delivery["Reach"]
        a0, a1 = delivery["StartAngle"], delivery["EndAngle"]
        bw = (delivery.get("BladeWidthDegrees") or 0) / 2
        lo, hi = min(a0, a1) - bw, max(a0, a1) + bw
        ts = [math.radians(lo + (hi - lo) * i / 40) for i in range(41)]
        ax.fill([0] + [r * math.sin(t) for t in ts], [0] + [r * math.cos(t) for t in ts], color="#999999", alpha=0.18)
        for a in (a0, a1):
            ax.plot([0, r * math.sin(math.radians(a))], [0, r * math.cos(math.radians(a))], color="#777777", lw=0.8)
    elif delivery.get("Kind") == "THRUST":
        ax.plot([0, 0], [0, delivery["Reach"]], color="#999999", lw=6, alpha=0.25)
    xs, ys = [], []
    for i in range(41):
        u = active[0] + (active[1] - active[0]) * i / 40
        _, tip, _, _ = weapon_line(kind, frame_values(clip, u))
        xs.append(tip[0])
        ys.append(-tip[2])
    ax.plot(xs, ys, color="#c0392b", lw=1.6)


def attack_sheet(kind, clips, out, luau):
    names = ATTACKS[kind]
    cols = 8
    fig, axes = plt.subplots(2 * len(names), cols, figsize=(2.3 * cols, 5.2 * len(names)))
    axes = axes.reshape(2 * len(names), cols)
    fig.suptitle(
        f"{TITLE[kind]}\nattack key poses (rows: side view facing right, then top view facing up; left to right = time;"
        " grey wedge = configured sweep, red = measured tip path in the Active window)",
        fontsize=11,
    )
    for row, name in enumerate(names):
        clip = clips[f"STANCE_ATK_{name}"]
        d = stance_specs.ATTACK_DEFS[name]
        times = stance_specs.phase_times(*d[1])
        active = (times["s"], times["e"])
        keyt = sorted({k["t"] for k in clip["keys"]})
        for col in range(cols):
            axes[2 * row][col].axis("off")
            axes[2 * row + 1][col].axis("off")
        for col, u in enumerate(keyt[:cols]):
            ax, top = axes[2 * row][col], axes[2 * row + 1][col]
            ax.axis("on")
            top.axis("on")
            draw(ax, kind, clip, u, "side")
            ax.set_title(f"{name} t={u:.2f}", fontsize=8)
            draw(top, kind, clip, u, "top")
            decorate_top(top, kind, clip, luau[name], active)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out, dpi=80)
    plt.close(fig)


def compare_sheet(clips, out):
    rows = [("IDLE", 0.0, "Idle"), ("RUN", 0.25, "Run"), ("SPRINT", 0.25, "Sprint"), ("LOCKON", 0.0, "Lock-on")]
    fig, axes = plt.subplots(len(rows), len(KINDS), figsize=(2.9 * len(KINDS), 3.0 * len(rows)))
    fig.suptitle("Same locomotion, six carries (side view facing right; legs are the shared neutral)", fontsize=14)
    for r, (suffix, u, label) in enumerate(rows):
        for c, kind in enumerate(KINDS):
            ax = axes[r][c]
            draw(ax, kind, clips[f"STANCE_{kind}_{suffix}"], u, "side")
            if r == 0:
                ax.set_title(TITLE[kind], fontsize=8)
            if c == 0:
                ax.set_ylabel(label, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out, dpi=90)
    plt.close(fig)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    os.makedirs(out_dir, exist_ok=True)
    clips = stance_clips.clips()
    luau = grip_table.parse_attacks()
    written = []
    for kind in KINDS:
        a = os.path.join(out_dir, f"{kind}_carry.png")
        b = os.path.join(out_dir, f"{kind}_attacks.png")
        stance_sheet(kind, clips, a)
        attack_sheet(kind, clips, b, luau)
        written += [a, b]
    c = os.path.join(out_dir, "COMPARE_carries.png")
    compare_sheet(clips, c)
    written.append(c)
    for w in written:
        print("wrote", os.path.relpath(w, ROOT))


if __name__ == "__main__":
    main()
