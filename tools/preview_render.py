"""Offline 3D preview of a BAKED animation clip on the exact R15 body (tools/r15_body.py).

    python tools/preview_render.py assets/rbxm/animations/STANCE_ATK_SWEEP_L1.rbxmx \
        --weapon FIXTURE_SWEEP --grip ONE --frames 8 --out sheet.png [--views side,front,top,iso] [--times 0.1,0.3]

The input is the clip's .rbxmx (the KeyframeSequence Poses are exactly what the game plays), so the picture
is ground truth rather than the fitter's intent. Parts are drawn as boxes with their true joint transforms; the
weapon is built from Content/Weapons/Fixtures.luau: blades show a FLAT face (steel) and EDGE faces (orange), a
spear shows its head, a staff its orb; the grip point is the red dot. Faces are back-face culled and
painter-sorted by depth so occlusion order is right for judging clipping. A parts with Weight 0 in the clip is
drawn at rest (a stance clip is upper-body only). Importable: render_clip(...).

Views: front (camera ahead of the character), side (from the character's right), top, iso (three-quarter).
Rows = views, columns = frames (a filmstrip at N evenly spaced times, or a contact sheet at --times seconds).
"""

from __future__ import annotations

import math
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import grip_fk as gfk  # noqa: E402
import r15_body as B  # noqa: E402
from grip_table import GRIPS, parse_models  # noqa: E402

COLORS = {
    "STEEL": (0.78, 0.8, 0.84),
    "DARK": (0.22, 0.18, 0.16),
    "WOOD": (0.45, 0.31, 0.18),
    "ARCANE": (0.45, 0.7, 1.0),
}
EDGE_COLOR = (1.0, 0.55, 0.1)
BODY_COLOR = {
    "LowerTorso": (0.25, 0.33, 0.5),
    "UpperTorso": (0.3, 0.48, 0.72),
    "Head": (0.93, 0.76, 0.6),
    "RightUpperArm": (0.9, 0.72, 0.58),
    "RightLowerArm": (0.93, 0.76, 0.62),
    "RightHand": (0.97, 0.82, 0.68),
    "LeftUpperArm": (0.78, 0.64, 0.55),
    "LeftLowerArm": (0.8, 0.67, 0.58),
    "LeftHand": (0.84, 0.72, 0.62),
}
LEG_COLOR = (0.22, 0.26, 0.4)
VIEWS = {
    "front": ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "side": ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    "top": ((0.0, -1.0, 0.0), (0.0, 0.0, -1.0)),
    "iso": ((-0.62, -0.42, 0.66), (0.0, 1.0, 0.0)),
}
LIGHT = np.array([-0.35, 0.8, -0.5])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

_CUBE = [
    ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], "x"),
    ((-1, 0, 0), [(-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)], "x"),
    ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)], "y"),
    ((0, -1, 0), [(-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)], "y"),
    ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], "z"),
    ((0, 0, -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)], "z"),
]


# === reading a baked clip ======================================================


def parse_clip(path):
    """(name, loop, [(time, {part: (R, t)}, driven set)]) from a .rbxmx KeyframeSequence."""
    root = ET.parse(path).getroot()
    seq = root.find("Item")
    name = seq.find("Properties/string[@name='Name']").text
    loop = seq.find("Properties/bool[@name='Loop']").text == "true"
    frames = []
    for kf in seq.findall("Item"):
        time = float(kf.find("Properties/float[@name='Time']").text)
        pose, driven = {}, set()

        def walk(item):
            for it in item.findall("Item"):
                if it.get("class") != "Pose":
                    continue
                props = it.find("Properties")
                pname = props.find("string[@name='Name']").text
                weight = float(props.find("float[@name='Weight']").text)
                cf = props.find("CoordinateFrame[@name='CFrame']")
                v = {c.tag: float(c.text) for c in cf}
                r = np.array([[v[f"R{i}{j}"] for j in range(3)] for i in range(3)])
                t = np.array([v["X"], v["Y"], v["Z"]])
                if pname != "HumanoidRootPart" and weight > 0:
                    pose[pname] = (r, t)
                    driven.add(pname)
                walk(it)

        walk(kf)
        frames.append((time, pose, driven))
    return name, loop, frames


# === geometry =================================================================


def _box_faces(centre, rot, size, colors, tags=None):
    """[(corners (4,3), normal (3,), color)] of an oriented box. colors: dict axis -> rgb or a single rgb."""
    half = np.array(size) / 2.0
    out = []
    for normal, corners, axis in _CUBE:
        c = np.array([centre + rot @ (half * np.array(p)) for p in corners])
        n = rot @ np.array(normal, float)
        col = colors[axis] if isinstance(colors, dict) else colors
        out.append((c, n, col))
    return out


def _sphere_faces(centre, radius, color, seg=8, rings=5):
    out = []
    for i in range(rings):
        a0, a1 = math.pi * i / rings, math.pi * (i + 1) / rings
        for j in range(seg):
            b0, b1 = 2 * math.pi * j / seg, 2 * math.pi * (j + 1) / seg
            pts = [
                (math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b))
                for a, b in ((a0, b0), (a0, b1), (a1, b1), (a1, b0))
            ]
            c = np.array([centre + radius * np.array(p) for p in pts])
            n = np.cross(c[1] - c[0], c[3] - c[0])
            if np.linalg.norm(n) < 1e-9:
                n = np.cross(c[2] - c[1], c[3] - c[1])
            n = n / (np.linalg.norm(n) + 1e-12)
            if np.dot(n, c.mean(axis=0) - centre) < 0:
                n = -n
            out.append((c, n, color))
    return out


def weapon_faces(frames, weapon, grip):
    w = gfk.weapon_world(frames, grip)
    faces = []
    for part in parse_models()[weapon]["parts"]:
        centre = gfk.weapon_point(w, part["offset"][1])
        base = COLORS.get(part["color"], (0.7, 0.7, 0.7))
        if part["shape"] == "Ball":
            faces += _sphere_faces(centre, part["size"][0] / 2, base)
            continue
        steel = part["color"] == "STEEL"
        cols = {
            "x": EDGE_COLOR if steel else tuple(0.8 * c for c in base),  # EDGE faces
            "z": base,  # FLAT faces
            "y": tuple(0.6 * c for c in base),
        }
        faces += _box_faces(centre, w[0], part["size"], cols)
    return faces, w


def body_faces(frames):
    faces = []
    for part in B.ORDER:
        centre, rot, size = B.part_box_world(frames, part)
        color = BODY_COLOR.get(part, LEG_COLOR)
        faces += _box_faces(centre, rot, size, color)
    return faces


def floor_faces(extent=6.0):
    n = 6
    out = []
    step = 2 * extent / n
    for i in range(n):
        for j in range(n):
            x0, z0 = -extent + i * step, -extent + j * step
            c = np.array([[x0, B.FLOOR_Y, z0], [x0 + step, B.FLOOR_Y, z0], [x0 + step, B.FLOOR_Y, z0 + step], [x0, B.FLOOR_Y, z0 + step]])
            shade = 0.82 if (i + j) % 2 == 0 else 0.9
            out.append((c, np.array([0.0, 1.0, 0.0]), (shade, shade, shade)))
    return out


def camera(view):
    fwd, up = VIEWS[view]
    fwd = np.array(fwd, float)
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array(up, float))
    right /= np.linalg.norm(right)
    upv = np.cross(right, fwd)
    return fwd, right, upv


def draw_panel(ax, faces, view, centre, half, label=None, grip_pt=None):
    from matplotlib.collections import PolyCollection

    fwd, right, upv = camera(view)
    polys, colors, depths = [], [], []
    for corners, normal, color in faces:
        if np.dot(normal, fwd) >= 0.0:
            continue
        c = corners.mean(axis=0)
        depth = float(np.dot(c, fwd))
        shade = 0.55 + 0.45 * max(0.0, float(np.dot(normal, LIGHT)))
        polys.append([(float(np.dot(p, right)), float(np.dot(p, upv))) for p in corners])
        colors.append(tuple(min(1.0, v * shade) for v in color))
        depths.append(depth)
    order = np.argsort(depths)[::-1]  # far first
    pc = PolyCollection([polys[i] for i in order], facecolors=[colors[i] for i in order], edgecolors=(0.1, 0.1, 0.1, 0.55), linewidths=0.4)
    ax.add_collection(pc)
    if grip_pt is not None:
        ax.plot([float(np.dot(grip_pt, right))], [float(np.dot(grip_pt, upv))], "o", color="red", markersize=3, zorder=5)
    if view in ("side", "front"):
        ax.axhline(B.FLOOR_Y, color=(0.35, 0.35, 0.35), linewidth=0.8, zorder=0)
    cx, cy = float(np.dot(centre, right)), float(np.dot(centre, upv))
    ax.set_xlim(cx - half, cx + half)
    ax.set_ylim(cy - half, cy + half)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_linewidth(0.4)
    if label:
        ax.set_title(label, fontsize=7, pad=2)


def frame_pose(frames_data, time):
    """The pose at `time` (nearest baked frame), as {part: (R, t)} for r15_body.fk."""
    best = min(frames_data, key=lambda f: abs(f[0] - time))
    return best[1], best[0]


def render_frames(poses, weapon, grip, out, views=("side", "front", "top", "iso"), title="", half=4.4, panel=2.3, dpi=80, focus=None):
    """poses = [(label, pose dict)]. Writes a PNG: rows = views, columns = poses."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cols, rows = len(poses), len(views)
    fig, axes = plt.subplots(rows, cols, figsize=(panel * cols, panel * rows + 0.3), squeeze=False)
    floor = floor_faces()
    for c, (label, pose) in enumerate(poses):
        frames = B.fk(pose)
        wf = weapon_faces(frames, weapon, grip)[0] if weapon else []  # weapon None: unarmed
        faces = floor + body_faces(frames) + wf
        gp = gfk.grip_point(frames, "Right") if weapon else None
        for r, view in enumerate(views):
            centre = np.array([0.0, 0.5, -1.6]) if view != "top" else np.array([0.0, 0.0, -1.5])
            h = half if view != "top" else half * 0.9
            if focus == "hand":  # a close-up of the right fist and the hilt
                centre, h = np.array(gp, float), 1.5
            draw_panel(axes[r][c], faces, view, centre, h, label=(label if r == 0 else None), grip_pt=gp)
            if c == 0:
                axes[r][c].set_ylabel(view, fontsize=7)
    if title:
        fig.suptitle(title, fontsize=8)
    fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.97))
    fig.savefig(out, dpi=dpi)
    plt.close(fig)
    return out


def render_clip(path, weapon, grip, out, frames=8, times=None, views=("side", "front", "top", "iso"), title=None, half=4.4, panel=2.3, dpi=80, focus=None):
    """Renders a baked clip. `grip` is 'ONE'/'TWO' (looked up in grip_table.GRIPS) or a grip dict;
    `frames` evenly spaced frames, or `times` (seconds)."""
    name, loop, data = parse_clip(path)
    g = None if not weapon else (GRIPS[(weapon, grip)] if isinstance(grip, str) else grip)
    length = data[-1][0]
    if times is None:
        times = [length * i / max(1, frames - 1) for i in range(frames)]
    poses = []
    for t in times:
        pose, tt = frame_pose(data, t)
        poses.append((f"{tt:.2f}s", pose))
    return render_frames(poses, weapon, g, out, views, title or f"{name}  ({weapon} {grip if isinstance(grip, str) else ''})", half=half, panel=panel, dpi=dpi, focus=focus)


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("clip")
    ap.add_argument("--weapon", required=True, help="a weapon id, or NONE for an unarmed clip")
    ap.add_argument("--grip", default="ONE")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--times", default="")
    ap.add_argument("--views", default="side,front,top,iso")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    times = [float(x) for x in a.times.split(",")] if a.times else None
    render_clip(a.clip, None if a.weapon == "NONE" else a.weapon, a.grip, a.out, a.frames, times, tuple(a.views.split(",")))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
