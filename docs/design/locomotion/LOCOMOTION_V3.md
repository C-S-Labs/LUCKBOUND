# Player locomotion V3: motion capture + Elden Ring-style transitions

Owner request (2026-10-09): the unarmed walk / run / sprint "doesn't feel that great" next to the rig-made weapon
animations; reference = Elden Ring's unarmed movement set (frame study: `ELDEN_RING_LOCOMOTION_STUDY.md`).
Decision: stay on R15, use Mixamo motion capture as the base (owner downloaded the clips), tune on top.

## Pipeline

1. Raw Mixamo FBX (Y/X Bot, without skin, 30 fps) live OUTSIDE the repo (`C:/Dev/luckbound_mocap/mixamo`, licence).
2. `tools/mocap_extract_blender.py` dumps bone transforms per frame (via `tools/run_blender.py`).
3. `tools/mocap_retarget.py` maps them onto R15. Fixed 2026-10-09: each source segment's rest direction now comes from
   its JOINT POSITIONS, not the bone's local +Y. X Bot does not orient bones along their length: the old rule folded
   the arms across the chest, and its back-leaning rest spine added ~6 deg of forward lean to every clip.
4. `tools/mocap_locomotion.py` turns the retargeted capture into the player's slots:
   - facing correction (the capture actor stands ~12 deg rotated; transitions drift), in-place pelvis, mirror
     (one stop capture gives both feet);
   - **stride warp**: each ankle's path stretched fore-aft about its hip, legs re-solved with exact two-bone IK (knee
     plane and foot orientation kept); the pelvis drops only where a foot would be out of reach;
   - posture offsets (torso pitch, pelvis height);
   - measured ground speed and the left-foot strike phase of each loop go to
     `assets/source/animation/locomotion_speeds.json`; `tools/gen_player_anims.py` folds them into
     `Content/Animations/GroundSpeeds.luau` and `GaitContacts.luau`; the clips are listed in `rig_clips.json` so the
     generator leaves them alone.
5. Previews: `tools/preview_motion.py ... --weapon NONE`, `tools/preview_render.py --weapon NONE`.

## Runtime (CharacterAnimator / AnimationCore)

New slots (Content/Animations/Player.luau): `WalkStart`, `WalkStopLeft/Right`, `RunStopLeft/Right`, `WalkPivot`,
`RunPivot`. `AnimationCore.transition` decides each frame (pure, tested): **Stop** when input is released after moving
(`StopMinSpeed`, peak over `StopLookbackSeconds`; run tier from `TransitionRunSpeed`), **Pivot** when the held
direction turns `PivotMinDegrees`+ against the velocity, **Start** from standing. A stop begins on the foot that is down
(`AnimationCore.plantedFoot` with the gait's phase and `GaitContacts`). Transitions play at Movement priority; a
transition weight fades the gait loops under them, so a weapon stance's upper-body carry still sits on top. A stop
yields the moment input returns. `LocomotionController` passes `Held` (input direction) only: no movement rule changed.

## The speed constraint (decision for the owner)

An R15's legs are 1.75 studs hip to ankle (~38% of its height; a human's are ~51%). The game's speeds are high for that
leg: expedition run 15 / sprint 23.85 studs/s (8.6 / 13.6 leg lengths per second), hub 24 / 38.6. Measured on the
captured loops (stride warp limited to where the pelvis drop stays invisible):

| Loop | Natural cycle | Ground covered | Rate needed at expedition speed | Resulting cycle |
|---|---|---|---|---|
| Walk (x1.3) | 1.37 s | 2.3 studs/s | - | - |
| Run (x1.3) | 0.80 s | 4.8 studs/s | x3.1 (15 studs/s) | 0.26 s |
| Sprint (x1.15) | 0.57 s | 7.5 studs/s | x3.2 (23.85 studs/s) | 0.18 s |

At the current speeds the legs must cycle ~3x faster than the capture (and than Elden Ring's ~0.7 s run). Options:
keep the speeds (fast cadence), lower the speeds toward natural cadence (a Movement V2 retune: owner's call), let the
feet slide a little, or a longer-legged character. See the owner decision in WORKLOG.

## Not yet done

- Turn on the spot (slots `TurnLeft/Right` exist but are never played; procedural) and pivot body-turn sync with the
  controller's turn.
- Arm carriage re-key toward the frame study; directional strafes (lock-on).
- Weapon carries re-fitted to the new gait.
