"""Animated previews of baked clips: a real-time GIF and an MP4 (phones play MP4 reliably; many viewers show only a
GIF's first frame). Owner (2026-10-09): every animation pass, for every weapon class, ships motion previews.

    python tools/preview_motion.py OUT_NAME SEGMENT [SEGMENT ...] [--weapon FIXTURE_SWEEP] [--grip ONE]
        [--views iso,side] [--compare DIR] [--title TEXT] [--slow 2]

SEGMENT = CLIP[:T0[:T1]][*LOOPS], CLIP a baked clip name (assets/rbxm/animations/CLIP.rbxmx), times in seconds of
that clip. Chain attacks as the game does: each until its Combo.TransitionAt, the last one whole, e.g.
    STANCE_ATK_SWEEP_L1:0:0.581 STANCE_ATK_SWEEP_L2:0:0.562 STANCE_ATK_SWEEP_L3
--compare DIR renders the same segments from DIR (a saved baseline) beside the current clips (left = baseline).
--slow N also writes a N-times slower MP4. Output: docs/design/combat_motion/previews/motion/OUT_NAME.(gif|mp4).
The MP4 is encoded by Blender's built-in FFmpeg (tools/run_blender.py), so nothing extra is installed."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import grip_table  # noqa: E402
import preview_render as PR  # noqa: E402

ANIMS = os.path.join(ROOT, "assets", "rbxm", "animations")
OUT_DIR = os.path.join(ROOT, "docs", "design", "combat_motion", "previews", "motion")

ENCODE = '''
import os, sys, bpy
a = sys.argv[sys.argv.index("--") + 1:]
frames_dir, out, fps = a[0], a[1], int(a[2])
files = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
se = sc.sequence_editor_create()
first = os.path.join(frames_dir, files[0])
w, h = bpy.data.images.load(first).size
coll = se.strips if hasattr(se, "strips") else se.sequences
strip = coll.new_image(name="f", filepath=first, channel=1, frame_start=1)
for f in files[1:]:
    strip.elements.append(f)
sc.frame_start, sc.frame_end = 1, len(files)
sc.render.fps = fps
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w - w % 2, h - h % 2, 100
if hasattr(sc.render.image_settings, "media_type"):  # Blender 5.x: choose video output before the format
    sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
sc.render.ffmpeg.format, sc.render.ffmpeg.codec, sc.render.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
sc.render.filepath = out
bpy.ops.render.render(animation=True)
'''


def parse_segment(seg):
    loops = 1
    if "*" in seg:
        seg, n = seg.rsplit("*", 1)
        loops = int(n)
    parts = seg.split(":")
    t0 = float(parts[1]) if len(parts) > 1 else 0.0
    t1 = float(parts[2]) if len(parts) > 2 else None
    return parts[0], t0, t1, loops


def segment_frames(directory, seg):
    name, t0, t1, loops = parse_segment(seg)
    _, _, data = PR.parse_clip(os.path.join(directory, name + ".rbxmx"))
    t1 = data[-1][0] if t1 is None else t1
    frames = [(t, pose) for t, pose, _ in data if t0 - 1e-6 <= t <= t1 + 1e-6]
    short = name.replace("STANCE_ATK_", "").replace("STANCE_", "")
    return [(short, t, pose) for t, pose in frames] * loops


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("segments", nargs="+")
    ap.add_argument("--weapon", default="FIXTURE_SWEEP", help="a weapon id, or NONE for unarmed clips")
    ap.add_argument("--grip", default="ONE")
    ap.add_argument("--views", default="iso,side")
    ap.add_argument("--compare", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--slow", type=float, default=0.0)
    ap.add_argument("--dir", default=None, help="read the clips from this folder instead of assets/rbxm/animations")
    ap.add_argument("--out-dir", default=None, help="write the previews here instead of previews/motion")
    a = ap.parse_args(argv)
    from PIL import Image

    weapon = None if a.weapon == "NONE" else a.weapon  # NONE: unarmed clips
    grip = grip_table.GRIPS[(weapon, a.grip)] if weapon else None
    views = tuple(a.views.split(","))
    cur = [f for s in a.segments for f in segment_frames(a.dir or ANIMS, s)]
    out_dir = a.out_dir or OUT_DIR
    base = [f for s in a.segments for f in segment_frames(a.compare, s)] if a.compare else None
    tmp = tempfile.mkdtemp(prefix="lb_motion_")
    imgs = []
    for i in range(len(cur) if base is None else max(len(cur), len(base))):
        poses = []
        if base is not None:
            b = base[min(i, len(base) - 1)]
            poses.append((f"BASELINE {b[0]} {b[1]:.2f}s", b[2]))
        c = cur[min(i, len(cur) - 1)]
        poses.append((f"{c[0]} {c[1]:.2f}s", c[2]))
        path = os.path.join(tmp, f"{i:05d}.png")
        PR.render_frames(poses, weapon, grip, path, views=views, title=a.title or a.out, panel=2.6, dpi=70)
        imgs.append(path)
    os.makedirs(out_dir, exist_ok=True)
    frames = [Image.open(p).convert("P", palette=Image.ADAPTIVE) for p in imgs]
    gif = os.path.join(out_dir, a.out + ".gif")
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=33, loop=0, optimize=True)
    py = sys.executable
    script = os.path.join(tmp, "encode.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(ENCODE)
    outs = [gif]
    for suffix, fps in [("", 30)] + ([(f"_slow{a.slow:g}x", max(1, round(30 / a.slow)))] if a.slow else []):
        mp4 = os.path.join(out_dir, a.out + suffix + ".mp4")
        subprocess.run([py, os.path.join(HERE, "run_blender.py"), "-b", "--factory-startup", "--python", script, "--", tmp, mp4, str(fps)],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        outs.append(mp4)
    shutil.rmtree(tmp, ignore_errors=True)
    for o in outs:
        print("wrote", os.path.relpath(o, ROOT))


if __name__ == "__main__":
    main()
