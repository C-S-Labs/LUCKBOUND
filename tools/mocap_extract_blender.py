"""Blender side of the mocap pipeline: import one Mixamo FBX and dump the world transforms of the bones the R15
retarget needs, per frame, as JSON. Pure data out; tools/mocap_retarget.py does the maths.

    python tools/run_blender.py -b --factory-startup --python tools/mocap_extract_blender.py -- IN.fbx OUT.json

Blender space is Z up with the character facing -Y; the retarget converts to Roblox space. Raw Mixamo files stay
outside the repo (licence: no redistribution of the raw files)."""

import json
import sys

import bpy

BONES = (
    "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
    "RightArm", "RightForeArm", "RightHand", "LeftArm", "LeftForeArm", "LeftHand",
    "RightUpLeg", "RightLeg", "RightFoot", "LeftUpLeg", "LeftLeg", "LeftFoot",
)


def mat(m):
    return [[float(m[i][j]) for j in range(4)] for i in range(4)]


def main():
    src, out = sys.argv[sys.argv.index("--") + 1 :][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    names = {}
    for b in arm.data.bones:
        short = b.name.split(":")[-1]
        if short in BONES:
            names[short] = b.name
    missing = [b for b in BONES if b not in names]
    if missing:
        raise SystemExit(f"missing bones: {missing}")
    action = arm.animation_data.action
    f0, f1 = (int(round(v)) for v in action.frame_range)
    scene = bpy.context.scene
    rest = {s: mat(arm.matrix_world @ arm.data.bones[n].matrix_local) for s, n in names.items()}
    frames = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        frames.append({s: mat(arm.matrix_world @ arm.pose.bones[n].matrix) for s, n in names.items()})
    fps = scene.render.fps / scene.render.fps_base
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(dict(source=src, fps=fps, rest=rest, frames=frames), fh)
    print(f"mocap_extract: {len(frames)} frames at {fps:g} fps -> {out}")


main()
