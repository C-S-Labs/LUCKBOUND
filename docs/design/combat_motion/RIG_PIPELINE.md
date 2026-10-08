# Control-rig animation pipeline (option 2, proof stage)

Replaces the IK motion solver as the way combat clips are authored: keys are posed on an R15 control rig in
Blender, then exported to the game's `.rbxmx` clips. Owner decision 2026-10-08 (keyframe in Blender; Mixamo
dropped as a style source; Elden Ring frame data is the timing reference).

## Files

| File | Role |
|---|---|
| `tools/combat_rig.py` | host side: authored keys (character space) + `build` / `export` commands |
| `tools/combat_rig_blender.py` | Blender side: builds the rig and actions, dumps bone matrices on export |
| `tools/mocap_retarget.py` | bone dump -> R15 clip (`--rig r15` for this rig, default `mixamo`) |
| `tools/arm_model.py` | keeps each authored hand, re-chooses the arms anatomically (elbow hinge, pronation, shoulder twist) |
| `tools/mocap_extract_blender.py` | dumps a Mixamo FBX the same way (kept for reference clips) |
| `assets/source/animation/combat_rig_sword.blend` | the rig + the proof actions |

## Rig

Exact R15 skeleton (`r15_body.py`), studs as Blender metres. Animate these controls:

- `Weapon`: the sword. The right hand is parented to it at the real grip, so the hilt cannot leave the hand.
- `Hips`, `Spine2`, `Head`: rotate (FK). `root`: the whole character.
- `IK_Hand.L`, `IK_Foot.L/R`: left hand and feet. `Pole.*`, `Pole_Knee.*`: elbow / knee direction.

## Commands

```
python tools/combat_rig.py build     # rebuild the .blend from the keys in combat_rig.py (overwrites owner edits!)
python tools/combat_rig.py export    # .blend -> %TEMP%/luckbound_combat_rig/clips/*.rbxmx (check, then copy in)
python tools/clip_check.py <clip> --weapon FIXTURE_SWEEP --grip ONE --strict
```

After editing the .blend in Blender, save it and run `export` only.

## State (proof)

- Sword grip ONE changed to a natural hammer grip, Rotation (-15, 90, 0): edges in line with the knuckles.
- `STANCE_ONEHAND_IDLE` and `STANCE_ATK_SWEEP_L1` are rig-made and installed; SWEEP_L1 retimed to the Elden Ring
  straight-sword table (hit 0.47 s, next attack 0.62 s, roll from 0.65 s, 1.0 s total).
- Known open numbers on L1: wrist deviation ~52 (limit 35), pronation ~97 (limit 80), pommel near the torso and
  the tip at the floor in the follow-through. Fix by eye in the viewport.
- `tools/gen_player_anims.py` still solves `tools/motion_specs/sword.py` and would OVERWRITE the two installed
  clips; do not run it until those specs yield to rig-owned clips.
- The other one-hand sword clips were baked for the old grip and now hold the sword at the wrong angle.
