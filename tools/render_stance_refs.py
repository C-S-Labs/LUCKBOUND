"""Reference images for the weapon stance fixture clips.

    python tools/render_stance_refs.py [out_dir]

Renders posed stick figures straight from the clip data in tools/stance_clips.py
(the same keys the generator bakes), using the generator's own R15 joint table
and forward kinematics. Front and side views; the weapon is drawn through the
hands. These are POSE REFERENCES, not Studio screenshots: the legs are the
neutral standing pose because stance clips never drive them (the shared run /
sprint clips do, in game). Writes PNGs to docs/design/stance_refs/ by default.
"""

from __future__ import annotations

import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import gen_player_anims as gen  # noqa: E402
import stance_clips  # noqa: E402

ROOT = gen.ROOT
DEFAULT_OUT = os.path.join(ROOT, "docs", "design", "stance_refs")

BODY = "#3a3f4a"
RIGHT = "#2f7fd1"
LEFT = "#d98a2b"
WEAPON = {"ONEHAND": "#b9c2cc", "HEAVY": "#8fa0b3", "POLEARM": "#a58259", "CASTER": "#7e57c2"}
TITLE = {
    "ONEHAND": "FIXTURE_SWEEP  (one-hand, sword-like)",
    "HEAVY": "FIXTURE_HEAVY  (two-hand, greatsword-like)",
    "POLEARM": "FIXTURE_THRUST  (polearm, spear-like)",
    "CASTER": "FIXTURE_CAST  (staff-like)",
}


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


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v] if n > 1e-9 else [0.0, 1.0, 0.0]


def sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def add(a, b, s=1.0):
    return [a[i] + b[i] * s for i in range(3)]


def weapon_line(kind, pos, attack):
    """Two end points of the weapon, from where the hands are."""
    rh, lh = pos["RightHand"], pos["LeftHand"]
    two_handed = math.dist(rh, lh) < 2.4
    if kind == "ONEHAND":
        d = unit(sub(pos["RightHand_tip"], pos["RightLowerArm"]))
        return add(rh, d, -0.6), add(rh, d, 4.6)
    if two_handed:
        # One rule for every two-handed grip: the right hand holds the butt and
        # the left hand leads toward the tip (a real grip, whatever the heights).
        d = unit(sub(lh, rh))
        butt, reach = {"HEAVY": (1.2, 5.5), "POLEARM": (2.6, 6.0)}.get(kind, (1.0, 3.2))
        return add(rh, d, -butt), add(lh, d, reach)
    if kind == "POLEARM":
        d = unit(sub(pos["RightHand_tip"], pos["RightLowerArm"]))
        return add(rh, d, -2.6), add(rh, d, 6.0)
    # caster, one hand: planted upright unless the arm is raised to cast.
    forearm = unit(sub(pos["RightHand_tip"], pos["RightLowerArm"]))
    raised = forearm[2] < -0.45 and forearm[1] > 0.1
    d = forearm if raised else [0.0, 1.0, 0.0]
    return add(rh, d, -3.2), add(rh, d, 3.8)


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
    """One posed figure. view 'front': x = right, y = up. view 'side': the
    character faces RIGHT of the image (forward is -Z)."""
    pos = fk(frame_values(clip, u))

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
    w0, w1 = weapon_line(kind, pos, "ATK" in kind)
    (x0, y0), (x1, y1) = project(w0), project(w1)
    ax.plot([x0, x1], [y0, y1], color=WEAPON[kind], lw=5, solid_capstyle="round", alpha=0.95)
    ax.plot([x0, x1], [y0, y1], color="black", lw=0.8, alpha=0.5)
    if view == "front":
        ax.set_xlim(-7.5, 7.5)
        ax.set_ylim(-3.4, 8.4)
        ax.axhline(-2.85, color="#bbbbbb", lw=1)
    elif view == "top":
        ax.set_xlim(-8.5, 8.5)
        ax.set_ylim(-5.5, 9.5)
        ax.plot([0], [0], marker="+", color="#999999")
    else:
        ax.set_xlim(-6.0, 9.0)
        ax.set_ylim(-3.4, 8.4)
        ax.axhline(-2.85, color="#bbbbbb", lw=1)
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
    ("EQUIP", 0.55, "Equip (mid draw)"),
]

PREFIX = {"ONEHAND": "ONEHAND", "HEAVY": "HEAVY", "POLEARM": "POLEARM", "CASTER": "CASTER"}
ATTACKS = {
    "ONEHAND": ["SWEEP_L1", "SWEEP_L2", "SWEEP_H1"],
    "HEAVY": ["HEAVY_L1", "HEAVY_H1"],
    "POLEARM": ["THRUST_L1", "THRUST_L2"],
    "CASTER": ["CAST_L1", "CAST_H1"],
}


def stance_sheet(kind, clips, out):
    fig, axes = plt.subplots(len(CARRY_ROWS), 2, figsize=(6.4, 3.0 * len(CARRY_ROWS)))
    fig.suptitle(f"{TITLE[kind]}\nstance carry poses (front | side; facing right)", fontsize=13)
    for row, (suffix, u, label) in enumerate(CARRY_ROWS):
        clip = clips[f"STANCE_{PREFIX[kind]}_{suffix}"]
        for col, view in enumerate(("front", "side")):
            ax = axes[row][col]
            draw(ax, kind, clip, u, view)
            if col == 0:
                ax.set_ylabel(label, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(out, dpi=110)
    plt.close(fig)


def attack_sheet(kind, clips, out):
    names = ATTACKS[kind]
    cols = 6
    fig, axes = plt.subplots(2 * len(names), cols, figsize=(2.6 * cols, 6.0 * len(names)))

    fig.suptitle(f"{TITLE[kind]}\nattack key poses (rows: side view facing right, then top view facing up; left to right = time)", fontsize=13)
    for row, name in enumerate(names):
        clip = clips[f"STANCE_ATK_{name}"]
        times = sorted({k["t"] for k in clip["keys"]})
        picks = [times[0]] + [t for t in times[1:-1]][: cols - 2] + [times[-1]]
        for col, u in enumerate(picks[:cols]):
            ax = axes[2 * row][col]
            draw(ax, kind, clip, u, "side")
            ax.set_title(f"{name} t={u:.2f}", fontsize=8)
            top = axes[2 * row + 1][col]
            draw(top, kind, clip, u, "top")
            if col == 0:
                top.set_ylabel("top view", fontsize=9)
        for col in range(len(picks[:cols]), cols):
            axes[2 * row][col].axis("off")
            axes[2 * row + 1][col].axis("off")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, dpi=110)
    plt.close(fig)


def compare_sheet(clips, out):
    kinds = ["ONEHAND", "HEAVY", "POLEARM", "CASTER"]
    rows = [("IDLE", 0.0, "Idle"), ("RUN", 0.25, "Run"), ("SPRINT", 0.25, "Sprint"), ("LOCKON", 0.0, "Lock-on")]
    fig, axes = plt.subplots(len(rows), 4, figsize=(11, 3.0 * len(rows)))
    fig.suptitle("Same locomotion, four carries (side view; legs are the shared neutral)", fontsize=14)
    for r, (suffix, u, label) in enumerate(rows):
        for c, kind in enumerate(kinds):
            ax = axes[r][c]
            draw(ax, kind, clips[f"STANCE_{PREFIX[kind]}_{suffix}"], u, "side")
            if r == 0:
                ax.set_title(TITLE[kind].split("  ")[0], fontsize=10)
            if c == 0:
                ax.set_ylabel(label, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    os.makedirs(out_dir, exist_ok=True)
    clips = stance_clips.clips()
    written = []
    for kind in ("ONEHAND", "HEAVY", "POLEARM", "CASTER"):
        a = os.path.join(out_dir, f"{kind}_carry.png")
        b = os.path.join(out_dir, f"{kind}_attacks.png")
        stance_sheet(kind, clips, a)
        attack_sheet(kind, clips, b)
        written += [a, b]
    c = os.path.join(out_dir, "COMPARE_carries.png")
    compare_sheet(clips, c)
    written.append(c)
    for w in written:
        print("wrote", os.path.relpath(w, ROOT))


if __name__ == "__main__":
    main()
