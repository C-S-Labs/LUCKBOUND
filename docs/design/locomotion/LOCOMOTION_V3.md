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

## Iteration 2 (owner Studio clip review, 2026-10-09)

Owner chose option 3 and: "the legs look like a roadrunner". Changes:
- **Speeds** (Movement V2 retune, owner-approved option 3): expedition run 15 -> 10, sprint 23.85 -> 17; hub run 24 ->
  13, sprint 38.6 -> 24 (the sprint now carries the hub traversal budget; test updated).
- **Stance warp** (`stance_warp`, QUICKEN 1.6 on run and sprint): ground contact 1.6x shorter, flight longer, same
  cycle. The planted foot sweeps faster, so each cycle covers more ground. `ground_speed` now measures the PLANTED
  foot only (the old average undercounted: the run was really 6.1 studs/s, not 4.8, so iteration 1 also slid).
  Result at expedition speeds: run x1.18 (0.68 s cycle, ER 0.67), sprint x1.07 (0.53 s, ER 0.58).
- **Arms**: the capture's arms (flung out wide and high on R15) replaced by the study's carriage (`CARRIAGE`:
  swing, elbow, small abduction per gait; idle elbows 25 deg, fists by the thighs), swinging opposite the legs.
- **Sprint**: natural stride (no stretch, no hip drop), constant sideways tilt and chest twist removed
  (`center_torso`), procedural sprint lean 5 -> 2 deg (the clip carries the study's ~30).
- **Pivot**: the body snaps round with the controller's reversal turn (up to 1200 deg/s); `RunPivot` is now only
  the run stop's braking plant (0.4 s); the walk pivot clip is gone.

## Iteration 3 (owner, 2026-10-09)

- **Head straight ahead**: every clip's head is set level and forward in the character's frame (`level_head`); the
  neck cancels the procedural lean / bank (`HeadCounterLean`); the camera no longer turns the head
  (`HeadLookCamera = false`; a lock-on target still does).
- **Sword walk "same arm"**: a weapon carry's swing is phase-locked to the gait from its LEFT-foot strike
  (`GaitContacts`), so the sword arm is forward when the opposite foot lands, whichever capture the gait is.

## Iteration 4 (owner, 2026-10-09)

- **Running at an angle** (armed and unarmed: the legs are shared): the capture runs ~30 deg toe-out and its sprint
  feet point ~15 deg sideways with one foot sweeping diagonally. `square_legs`: each leg turned about the hip so the
  planted foot sweeps straight back, each foot turned about the ankle to a natural 6 deg toe-out while flat. Chest
  counter-rotation halved on the run / sprint (`TWIST`): +-9 / +-4 deg.
- **Sword run**: re-keyed with the blade low and FORWARD like the walk (sword pass 18), so the walk-to-run blend no
  longer turns it through the body.

## Iteration 5 (owner, 2026-10-10)

- **Stops**: the owner's "walking" is the normal pace and "running" the sprint. Only a sprint (peak >= 14 studs/s,
  `TransitionRunSpeed`) gets the abrupt run stop; the normal pace gets the gentle walk stop (closing step, 1.0 s).
  One pivot plant at any pace.
- **Jump attacks keep their speed**: a KeepMomentum lock now HOLDS the take-off velocity in the air (as the air dash
  does); before, the air controller eased it to AirControl x speed and the running stab slowed hard mid-air.

## Iteration 6 (owner, 2026-10-10)

- **Stop sliding away**: the walk stop was trimmed mid-capture and `in_place` kept the actor's travelled offset, so
  the body sat 2 studs ahead of the root (away from the camera) and snapped back. `in_place` now holds the pelvis over
  the root; the walk stop is trimmed where the actor has nearly stopped (frames 45-78) so the feet barely skate.
- **Air dash clips** (`air_dash`, keyed): forward (arms swept back, body pitched in, knee driven up), backward
  (leaning back, arms forward), left / right (banked, arms trailing). The AirDash slots were never loaded by
  CharacterAnimator (only the procedural lean played); now they are.

## Iteration 7 (owner idle/stop screenshots, 2026-10-12)

The unarmed idle counter-bent the pelvis/chest, and the gentle stop closed the feet together. Only Idle and
WalkStopLeft/Right / RunStopLeft/Right are changed: a balanced upright rest, 1.40-stud ankle separation,
0.16-stud fore-aft stagger, 6-degree toe-out and roughly 18-degree knee softness. A 0.003-stud breathing
pulse and less than half a degree of chest motion keep it relaxed. The head remains level and forward.

Both stop variants retain their first captured pose and their existing durations (walk 1.10 s, run 0.90 s).
The initial planted foot stays fixed during early braking; the trailing foot steps outward first, then the
other foot makes a small settling adjustment. All four finish at the exact same neutral idle frame, with
pelvis translation centered over the root. No movement speeds, controls, gait loops, starts, pivots, jumps,
air dashes, falls or weapon clips are changed. All 13 other build_set frame arrays match the prechange hashes.

Cheap baked checks: final foot soles are on the floor within 0.000002 stud serialization error; final chest
and pelvis lean are zero; stop joint steps peak at 23.17 degrees/frame (walk 7.06). Retained entry brushes
remain: walk about -0.008 stud, run -0.046 stud, compared with the previous run minimum -0.232. They are
reported rather than changing the approved braking entry. Studio review with all equipped fixtures is pending.

Previews: `previews/idle_stop_upright.mp4`, `.gif`, `_slow2x.mp4`, and `.png` (front/side comparison sheet).
Five candidate XMLs and before/after measurements live in `build/idle_stop_owner_review/`; the lead installs
only those five after review. Keep existing production clips and before snapshots until owner Studio accepts
this replacement; disposable scratch outputs can then be removed once the evidence is retained.

## Iteration 8 (owner, 2026-12-22): RunForward and Sprint re-authored

Owner: the run is stiff, bouncy and gallops with no stride. Measured: steps 54/46, front foot 0.4 studs ahead and 1.4 behind. Both
loops now come from `tools/run_gait.py` (one ankle path, two-bone IK, half a cycle apart): feet about 1.0 ahead, 11.76 and 18.93
studs/s, 3.3 steps/s at the hub run (was 3.8). `mocap_locomotion.py` skips these two slots. The other gaits are unchanged.

## Not yet done

- Turn on the spot (slots `TurnLeft/Right` exist but are never played; procedural) and pivot body-turn sync with the
  controller's turn.
- Directional strafes (lock-on); a tucked Elden Ring fall pose (the capture's falling idle is pitched ~60 deg).
- Weapon carries re-fitted to the new gait.
