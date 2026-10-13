"""Blender side of the control-rig pipeline (host: tools/combat_rig.py). Two modes:

    build SETUP.json        build the R15 control rig + sword + one action per authored clip; save the .blend
    export BLEND WORKDIR    dump every action's deform-bone world matrices (+ actions.json) for the retarget

Space: Roblox character space (x right, y up, z back) <-> Blender (x left, y forward... see C) via C, which is its own
inverse: a point p_b = C p_r, a rotation R_b = C R_r C. Deform bones are named like the Mixamo skeleton so
tools/mocap_retarget.py reads both (`--rig r15`: no rest alignment, studs as metres).

Controls the owner animates: `root`, `Hips`, `Spine2`, `Head` (FK rotate), `Weapon` (the sword; the right hand is
parented to it at the real grip, so the hilt never leaves the hand), `IK_Hand.L`, `IK_Foot.L/R`, and the elbow /
knee pole targets `Pole.*`. Arms and legs are two-bone IK."""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))

DEFORM = {  # name: (R15 part, parent, head joint part, tail spec)
    "Hips": ("LowerTorso", "root"),
    "Spine2": ("UpperTorso", "Hips"),
    "Head": ("Head", "Spine2"),
    "RightArm": ("RightUpperArm", "Spine2"),
    "RightForeArm": ("RightLowerArm", "RightArm"),
    "RightHand": ("RightHand", "RightForeArm"),
    "LeftArm": ("LeftUpperArm", "Spine2"),
    "LeftForeArm": ("LeftLowerArm", "LeftArm"),
    "LeftHand": ("LeftHand", "LeftForeArm"),
    "RightUpLeg": ("RightUpperLeg", "Hips"),
    "RightLeg": ("RightLowerLeg", "RightUpLeg"),
    "RightFoot": ("RightFoot", "RightLeg"),
    "LeftUpLeg": ("LeftUpperLeg", "Hips"),
    "LeftLeg": ("LeftLowerLeg", "LeftUpLeg"),
    "LeftFoot": ("LeftFoot", "LeftLeg"),
}
TAIL_OF = {  # the joint the bone points at (or an offset from its head, roblox space)
    "Hips": "UpperTorso", "Spine2": "Head", "Head": (0, 1.0, 0),
    "RightArm": "RightLowerArm", "RightForeArm": "RightHand", "RightHand": (0, -0.3, 0),
    "LeftArm": "LeftLowerArm", "LeftForeArm": "LeftHand", "LeftHand": (0, -0.3, 0),
    "RightUpLeg": "RightLowerLeg", "RightLeg": "RightFoot", "RightFoot": (0, -0.15, -0.45),
    "LeftUpLeg": "LeftLowerLeg", "LeftLeg": "LeftFoot", "LeftFoot": (0, -0.15, -0.45),
}


def vb(p):
    return C @ Vector(p)


def mb(r):
    return C @ Matrix(r) @ C


def mat4(r3, p):
    m = r3.to_4x4()
    m.translation = p
    return m


def yaw_pitch_roll(y, p, r):
    """Roblox-space rotation Ry(yaw) Rx(pitch) Rz(roll), degrees, as a 3x3 Matrix."""
    return Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(p), 3, "X") @ Matrix.Rotation(math.radians(r), 3, "Z")


def build(setup_path):
    S = json.load(open(setup_path, encoding="utf-8"))
    J = S["joints"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = S["fps"]
    arm_data = bpy.data.armatures.new("R15Rig")
    arm = bpy.data.objects.new("R15Rig", arm_data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def bone(name, head, tail, parent=None, deform=False, roll_up=None):
        b = eb.new(name)
        b.head, b.tail = head, tail
        if roll_up is not None:
            b.align_roll(roll_up)
        if parent:
            b.parent = eb[parent]
        b.use_deform = deform
        return b

    def matbone(name, m4, parent=None, length=0.4):
        b = eb.new(name)
        b.head = Vector((0, 0, 0))
        b.tail = Vector((0, length, 0))
        b.matrix = m4
        b.length = length
        if parent:
            b.parent = eb[parent]
        b.use_deform = False
        return b

    bone("root", vb((0, -2.0, 0)), vb((0, -2.0, -1.0)))  # on the floor, pointing forward
    for name, (part, parent) in DEFORM.items():
        head = vb(J[part])
        t = TAIL_OF[name]
        tail = vb(J[t]) if isinstance(t, str) else head + vb(t)
        bone(name, head, tail, parent, deform=True, roll_up=vb((0, 0, -1)))
    # the weapon at rest: in the resting right hand at the real grip
    r_rel = Matrix(S["r_rel"])
    wrist = Vector(J["RightHand"])
    p_w0 = wrist + Vector(S["grip_from_wrist"]) - r_rel @ Vector(S["g"])
    matbone("Weapon", mat4(mb(r_rel), vb(p_w0)), "root", 1.0)
    matbone("IK_Hand.R", mat4(Matrix.Identity(3), vb(J["RightHand"])), "Weapon", 0.3)
    matbone("IK_Hand.L", mat4(Matrix.Identity(3), vb(J["LeftHand"])), "root", 0.3)
    matbone("IK_Foot.R", mat4(Matrix.Identity(3), vb(J["RightFoot"])), "root", 0.3)
    matbone("IK_Foot.L", mat4(Matrix.Identity(3), vb(J["LeftFoot"])), "root", 0.3)
    for deform, ctrl in (("RightHand", "IK_Hand.R"), ("LeftHand", "IK_Hand.L"), ("RightFoot", "IK_Foot.R"), ("LeftFoot", "IK_Foot.L")):
        f = eb.new("Follow_" + deform)  # the deform bone's rest, carried by its control (Copy Transforms source)
        f.head, f.tail, f.roll = eb[deform].head.copy(), eb[deform].tail.copy(), eb[deform].roll
        f.parent = eb[ctrl]
        f.use_deform = False
    matbone("Pole.R", mat4(Matrix.Identity(3), vb((1.9, 1.0, 1.4))), "Spine2", 0.2)
    matbone("Pole.L", mat4(Matrix.Identity(3), vb((-1.9, 1.0, 1.4))), "Spine2", 0.2)
    matbone("Pole_Knee.R", mat4(Matrix.Identity(3), vb((0.5, -0.8, -2.5))), "root", 0.2)
    matbone("Pole_Knee.L", mat4(Matrix.Identity(3), vb((-0.5, -0.8, -2.5))), "root", 0.2)
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = "QUATERNION"

    def ik(limb, target, pole):
        c = pb[limb].constraints.new("IK")
        c.target, c.subtarget = arm, target
        c.pole_target, c.pole_subtarget = arm, pole
        c.chain_count = 2
        return c

    def follow(b):
        c = pb[b].constraints.new("COPY_TRANSFORMS")
        c.target, c.subtarget = arm, "Follow_" + b

    # IK targets are the Follow_* bones (the hand / foot rest, carried by the control): their axes run along the
    # limb like the forearm's, so the forearm's orientation match (pronation) never flips it.
    iks = [ik("RightForeArm", "Follow_RightHand", "Pole.R"), ik("LeftForeArm", "Follow_LeftHand", "Pole.L"),
           ik("RightLeg", "Follow_RightFoot", "Pole_Knee.R"), ik("LeftLeg", "Follow_LeftFoot", "Pole_Knee.L")]
    for b in ("RightHand", "LeftHand", "RightFoot", "LeftFoot"):
        follow(b)
    # pole angles: the one that keeps the rest pose exactly at rest
    for c in iks:
        limb = [b for b in pb if c in b.constraints.values()][0]
        up = limb.parent
        rest_tail = (arm_data.bones[up.name].tail_local).copy()
        best = None
        for deg in range(-180, 180, 2):
            c.pole_angle = math.radians(deg)
            bpy.context.view_layer.update()
            err = (up.tail - rest_tail).length + (limb.tail - arm_data.bones[limb.name].tail_local).length
            if best is None or err < best[0]:
                best = (err, deg)
        c.pole_angle = math.radians(best[1])
        print(f"pole {limb.name}: {best[1]} deg, rest error {best[0]:.4f}")
    bpy.context.view_layer.update()

    # visible body boxes and the sword, parented to their bones
    def box(name, bone_name, centre_world_r, rot_r, size, colour):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.active_object
        o.name = name
        o.scale = (size[0], size[2], size[1]) if rot_r is None else (size[0], size[2], size[1])
        o.rotation_mode = "QUATERNION"
        mat = mat4(mb(rot_r) if rot_r is not None else Matrix.Identity(3), vb(centre_world_r))
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = bone_name
        bpy.context.view_layer.update()
        o.matrix_world = mat @ Matrix.Diagonal((size[0], size[2], size[1], 1.0))
        m = bpy.data.materials.new(name + "_m")
        m.diffuse_color = colour
        o.data.materials.append(m)

    bpy.ops.object.mode_set(mode="OBJECT")
    for name, (part, _) in DEFORM.items():
        bx = S["boxes"].get(part)
        if bx:
            centre = [J[part][i] + bx["centre"][i] for i in range(3)]
            box("Body_" + part, name, centre, None, bx["size"], (0.25, 0.25, 0.3, 1))
    for i, (size, off) in enumerate(S["parts"]):
        centre = list(p_w0 + r_rel @ Vector(off))
        box(f"Sword_{i}", "Weapon", centre, [list(r) for r in r_rel], size, (0.8, 0.8, 0.85, 1))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    rest_m = {b.name: arm_data.bones[b.name].matrix_local.copy() for b in pb}

    def set_world(name, rot_b, head_b=None):
        b = pb[name]
        m = (rot_b @ rest_m[name].to_3x3()).to_4x4()
        if head_b is None:
            par = b.parent
            head_b = (par.matrix @ rest_m[par.name].inverted() @ rest_m[name]).translation if par else rest_m[name].translation
        m.translation = head_b
        b.matrix = m
        bpy.context.view_layer.update()

    def key(names, frame):
        for n in names:
            pb[n].keyframe_insert("location", frame=frame)
            pb[n].keyframe_insert("rotation_quaternion", frame=frame)

    mixed_bindings = any(c.get("binding") for c in S["clips"])
    for clip in S["clips"]:
        act = bpy.data.actions.new(clip["name"])
        act["mask"] = clip["mask"]
        act["loop"] = bool(clip["loop"])
        act.use_fake_user = True
        arm.animation_data_create()
        arm.animation_data.action = act
        for b in pb:  # every action starts from the rest pose (unkeyed controls, e.g. the feet in carries, stay there)
            b.location = (0, 0, 0)
            b.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        for k in clip["body"]:
            f = round(k["t"] * S["fps"])
            rh = yaw_pitch_roll(*k["hips"])
            rt = rh @ yaw_pitch_roll(*k["torso"])
            rhd = rt @ yaw_pitch_roll(*k["head"])
            set_world("Hips", C @ rh @ C, vb(k["hip_t"]))
            set_world("Spine2", C @ rt @ C)
            set_world("Head", C @ rhd @ C)
            set_world("IK_Hand.L", C @ rt @ C, vb(k["lhand"]))
            key(["Hips", "Spine2", "Head", "IK_Hand.L"], f)
        binding = clip.get("binding")
        if mixed_bindings and binding is None:
            # Other actions may animate this control; pin legacy rest channels so action switching cannot leak them.
            key(["IK_Hand.R"], 0)
        for f, w in enumerate(clip["weapon"]):
            if binding:
                weapon_r = Matrix(w["r"])
                palm = Vector(w["p"])
                hand_r = weapon_r @ Matrix(binding["r_rel"]).inverted()
                root = palm - weapon_r @ Vector(binding["g"])
                wrist = palm - hand_r @ Vector(S["grip_from_wrist"])
                set_world("Weapon", mb(w["r"]) @ rest_m["Weapon"].to_3x3().inverted(), vb(root))
                set_world("IK_Hand.R", mb(hand_r), vb(wrist))
                key(["Weapon", "IK_Hand.R"], f)
            else:
                set_world("Weapon", mb(w["r"]) @ rest_m["Weapon"].to_3x3().inverted(), vb(w["p"]))
                key(["Weapon"], f)
        for f, ft in enumerate(clip.get("feet") or ()):
            set_world("IK_Foot.L", Matrix.Identity(3), vb(ft["l"]))
            set_world("IK_Foot.R", Matrix.Identity(3), vb(ft["r"]))
            key(["IK_Foot.L", "IK_Foot.R"], f)
        scene.frame_start, scene.frame_end = 0, len(clip["weapon"]) - 1
    bpy.ops.object.mode_set(mode="OBJECT")
    os.makedirs(os.path.dirname(S["blend"]), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=S["blend"])
    print(f"combat_rig: saved {S['blend']} with {len(S['clips'])} actions")


def export(blend, work):
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    arm = bpy.data.objects["R15Rig"]
    names = list(DEFORM)
    rest = {n: [list(r) for r in (arm.matrix_world @ arm.data.bones[n].matrix_local)] for n in names}
    out = []
    for act in bpy.data.actions:
        arm.animation_data.action = act
        f0, f1 = (int(round(v)) for v in act.frame_range)
        frames = []
        for f in range(0, f1 + 1):
            scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = arm.evaluated_get(dg)
            frames.append({n: [list(r) for r in (ev.matrix_world @ ev.pose.bones[n].matrix)] for n in names})
        path = os.path.join(work, f"{act.name}.dump.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(dict(source=blend, fps=scene.render.fps, rest=rest, frames=frames), fh)
        out.append(dict(name=act.name, dump=path, mask=act.get("mask", "full"), loop=bool(act.get("loop", False))))
        print(f"combat_rig: {act.name} {len(frames)} frames")
    with open(os.path.join(work, "actions.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh)


args = sys.argv[sys.argv.index("--") + 1 :]
if args[0] == "build":
    build(args[1])
else:
    export(args[1], args[2])
