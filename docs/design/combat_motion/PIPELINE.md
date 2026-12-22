# Motion pipeline: spec, solver, preview, checker

Offline Python tools that turn a description of what a weapon does into a baked full-body R15 clip, draw it on the
real body, and check it. Nothing here runs in the game; the output is the same `.rbxmx` KeyframeSequence the
generator already writes (`tools/gen_player_anims.py`). The existing fitter pipeline (`stance_specs.py` ->
`stance_fit.py` -> `stance_poses.py` -> `stance_clips.py`) remains the fallback for clips without a loaded spec.
Current content requires 55 fixture clips plus 20 locomotion clips; the latter are compared with git HEAD.

| tool | role |
|---|---|
| `tools/r15_body.py` | the body: exact joint offsets, part boxes, collision primitives, FK, rotation helpers |
| `tools/grip_fk.py` | weapon frame `W = A * R * T(-g)` on the exact body, edge axis / flat normal, left-hand contact, weapon sample points, clearance report (old fitter API kept) |
| `tools/motion_solver.py` | spec in, baked clip out |
| `tools/preview_render.py` | baked `.rbxmx` in, PNG contact sheet or filmstrip out |
| `tools/clip_check.py` | baked `.rbxmx` in, pass/fail table out |
| `tools/motion_specs/demo_*.py` | the worked examples |
| `tools/test_motion_pipeline.py` | the tests |

## The body (`r15_body.py`)

Character space = the generator's root space: x = character right, y up, z BACK (forward is -z), origin = the rest
position of the Root joint (bottom of the LowerTorso), studs. Joint offsets were read from a live R15 rig in Studio
on 2026-10-06 (the RigAttachments; `Humanoid.HipHeight` 2): Waist (0, 0.4), Neck (0, 1.6 from the waist), shoulders
(+-1.0, 1.363 from the waist), elbow (+-0.5, -0.728) from the shoulder (the upper-arm part hangs 0.5 outboard of its
joint), wrist 0.76 below the elbow, hips (+-0.5, 0), knee 0.822 and ankle 0.926 below, floor 2.0 below the origin. The
grip point is the documented `RightGripAttachment` (0, -0.158) in the hand, 0.283 below the wrist (the live rig read
-0.15; 0.008 stud is below any threshold here).

| | old generator approximation | real |
|---|---|---|
| upper arm + forearm | 1.1 + 1.0, straight | 0.728 + 0.76, elbow 0.5 outboard, reach 1.57 (cannot straighten) |
| waist above the root | 0.5 | 0.4 |
| shoulder above the waist | 1.3 | 1.363 |
| thigh / shin / foot | 1.25 / 1.25 / 0.2 | 0.822 / 0.926 / 0.252 |
| floor below the root | 2.8 (`grip_fk.FLOOR`) | 2.0 (`r15_body.FLOOR_Y`) |

`BODY_LEGACY` reproduces the old numbers so the new FK can be tested against the old `grip_fk.chain`.

Collision primitives (all in `PRIMS`): torso box 1.8 x 1.6 x 1.0, pelvis box 1.7 x 0.4 x 1.0, head sphere 0.6, thigh
capsules 0.42, shins 0.36, upper arms 0.4, forearms 0.32. They are a little tighter than the part boxes because the
meshes are rounded.

## The spec (a Python dict; a file may define `SPEC` or a list `SPECS`)

```python
SPEC = dict(
    id="DEMO_SWORD_CUT",            # clip name (also the .rbxmx file name; real clips use the PreviewKey)
    kind="attack",                  # "attack" | "carry"
    weapon="FIXTURE_SWEEP", grip="ONE",   # key into grip_table.GRIPS; grip_override={"left": 0.4, ...} optional
    mask="full",                    # "full" | "carry" | "upper" | explicit parts list (default full for attacks, carry for carries)
    length=0.78,                    # seconds (attacks: S + A + R of the content Timeline)
    timeline=(0.20, 0.18, 0.40),    # S, A, R: documentation and checker input (the Active window)
    loop=False,                     # carries: True; first and last key must describe the same pose
    lag=dict(hip=0.0, torso=0.03, arm=0.05, hilt=0.07, weapon=0.09),   # seconds each chain level trails
    idle=dict(hilt=..., blade=..., roll=..., body=...),   # the stance idle pose, for keys that say ref="idle"
    chain_from=dict(spec="PREV_ID", at=0.42),   # optional: start pose = PREV's pose at its TransitionAt (seconds)
    end_pose_from="OTHER_ID",       # optional: the last frames ease onto another clip's first frame (transition -> loop)
    keys=[ ... ],
)
```

One key (at least a first key at t = 0; the last key at t = 1 / `sec = length`):

```python
dict(
    t=0.35,  # fraction of the clip, or sec=0.27 for seconds
    phase="strike",                 # label only (anticipation, strike, contact, follow, recovery, rest)
    ease="strike",                  # curve of the segment ARRIVING at this key: linear | anticipate | accelerate | strike | follow | recover
    hilt=[x, y, z],                 # the grip point, character space (pelvis origin, -z forward), studs
    blade=[yaw, pitch],             # blade direction in degrees (yaw 0 = forward, + toward the right, 180 = straight back;
                                    # pitch above horizontal), or a vector [x, y, z]
    roll=90,                        # edge roll about the blade axis, degrees: 0 = edge axis horizontal, 90 = edges at head and feet
    edge=[x, y, z] | "lead",        # instead of roll: the edge axis along a vector, or "lead" = along the blade's motion
    body=dict(                      # carried forward from the previous key; ref="idle" resets to defaults
        hip_yaw=-20, hip_pitch=0, hip_roll=0,        # pelvis, degrees (+yaw turns LEFT; pitch + leans forward)
        torso_yaw=-26, torso_pitch=-6, torso_roll=0, # UpperTorso relative to the pelvis
        head_yaw=0,                                  # added to the automatic counter-turn
        lunge=[right, forward],                      # pelvis translation, studs; total (with pelvis_y) must stay <= 1
        pelvis_y=-0.2,                               # negative sinks the pelvis
        feet_L=[x, z], feet_R=[x, z],                # ankle ground position, character space (z negative = forward)
        foot_L_lift=0.1, foot_R_lift=0.0,            # heel/foot height above the floor, studs
        foot_L_yaw=8, foot_R_yaw=-8,
    ),
    left_hand=True,                 # two-handed grip: the left hand takes the weapon (False: relaxed)
    left_free=[up, yaw, out, elbow],  # the relaxed left arm, degrees (same meaning as stance_specs.REST_LEFT)
    ref="idle",                     # take the idle dict, then override with this key's fields
)
```

Notes. `hilt` is the grip point in the fist (`W * g`), so it is the same number for every weapon; the solver derives the
hand from the grip table (`Rotation`, `Offset`). On a two-handed grip the left hand goes to the weapon-axis point
`grip["left"]` (any distance behind or in front of the right hand, so the right hand can be the rear hand on a spear), with the
mirrored hand orientation. The solver's unreachable fallback fades contact weight, but the strict checker still
rejects missing required contact. Only an authored release exempts contact checking.
The right hand always holds the weapon (the weld is on the right hand).

## The solver (`motion_solver.py`)

Per baked frame (30 fps), for the spec's `n` frames:

1. **Sample every channel** at its own time. Positions and body angles: Catmull-Rom through the keys, with the segment
   parameter first shaped by the arriving key's ease curve. The weapon rotation (blade direction + roll as a
   quaternion): slerp with the same ease. **Chain lag**: the blade (last link) is on the keyed timeline; each earlier
   link runs ahead of it by `max_lag - lag[level]` seconds (hip furthest ahead, then torso, arm, hilt), faded to zero at
   the clip's start and end so the clip still begins and ends on its keys. `chain_from`: key 0 is replaced by the previous
   spec's state at its TransitionAt (and its recent motion shapes the first Catmull segment), and the first frames are
   blended onto that previous frame's exact pose so `first pose == previous pose` to within the checker's 2 degrees.
2. **Body**: LowerTorso rotation and translation (pelvis budget 1 stud), UpperTorso, head counter-turn, legs by
   two-bone IK to the foot targets (knee forward; the pelvis sinks, at most 0.5, when a foot cannot reach).
3. **Weapon -> hand**: `W = A * R * T(-g)` inverted: hand frame `= Rw * Rgrip^-1 * RA^-1`, wrist target = grip point
   minus the hand's grip offset.
4. **Right arm**: analytic two-bone IK to the wrist target, with the offset first bone of the real R15 arm
   (`two_bone`: the elbow angle follows from the distance, `D^2 = a^2 + b^2 + L2^2 + 2|b| L2 cos(theta)`), reach clamped
   to 0.98 of the maximum (reported). The elbow may sit anywhere on the circle round the shoulder-wrist axis: 60
   candidates per frame are scored (outward and down bias, wrist swing and twist relative to the forearm, forearm and
   upper arm against the torso/pelvis/head/thighs) and a **Viterbi pass over the whole clip** picks the cheapest
   consistent path (elbow travel and actual baked UpperArm/LowerArm/Hand rotations are penalised). When a frame has
   anatomically valid candidates, invalid candidates are excluded from the path search; continuity cannot buy a wrist-limit violation.
   Frames with no valid candidate retain their available choices and truthful failure diagnostics. Left-arm feasibility uses
   the actual emitted contact/free blend. The arm cannot be trapped on the
   wrong branch: a twist takes the short way, a transition meets the loop it leads into. The shoulder is a full 3-DOF
   rotation (yaw range +-180, never limited) written as Euler XYZ with the **shortest signed twist**, unwrapped against the
   previous frame (`r15_body.euler_of`). The shared anatomical model factors the hand-relative rotation exactly as
   `Ry(twist) * Rz(flex) * Rx(dev)`: axial twist is written on LowerArm, and Hand holds flexion and deviation.
   Solver and checker use these same axes; the former spear swing-log and greatsword swing-log models are removed.
5. **Left hand**: contact IK to the actual welded weapon axis on a two-handed grip, blended with the relaxed free pose by weight.
   If right reach clamps, the reachable right wrist defines the hilt used by left IK, refit and contact-gap reporting.
   The requested hilt is never treated as the shaft's actual location after a clamp.
6. **Bounded refit** defaults on, with explicit `refit=False` available. It scores both required hand contacts,
   wrist/shoulder limits, reach, arm clearance and weapon/body/floor clearance. Wrist-primary defaults on.
   Hilt displacement respects `push_cap` (default 0.6 stud); blade direction is fixed and roll adjustments are
   permitted only inside authored `refit_roll` ranges, including after smoothing.
7. **Clearance iteration** (up to 8 passes): weapon samples (every 0.25 stud, per-part radius, a block part counts as at
   most 0.3) must stay `radius + 0.05` clear of every body primitive outside a 0.35 stud hand zone round each grip point,
   and 0.1 above the floor. A violation moves the whole weapon out along the primitive's surface normal (smoothed over
   time, never more than 0.6 stud from the authored hilt) and the clip is re-solved; what cannot be fixed within the reach
   is reported. A final assembly/evaluation follows the last offset update, so baked poses and offsets agree.
8. **Endpoint blending** preserves the target and opposite endpoint. Its continuity trigger only measures the
   affected window plus its boundary; attack entry/recovery spans may expand only within Startup/Recovery.
   Interior faults remain visible to the strict checker. Solver reports precede these blends, so acceptance uses XML.

For round-shaft specs (`left_free_roll`), the initial shaft-orientation search seeds refitting. After the final
hilt/roll geometry settles, a joint shaft-orientation/elbow search scores the actual emitted left joints.
Anatomical and forearm feasibility filter candidates before the bounded elbow shortlist; actual contact,
weapon, forearm and floor safety then constrain the path. Endpoint rotation costs anchor the existing poses.
`left_path_no_safe_retained_frames` reports frames without a safe retained candidate; this is a bounded-search
diagnostic, not proof that no physical pose exists. The repair does not certify endpoint blending or repair
independent right-arm hilt discontinuities; current baked XML still governs acceptance.

Output: `clip` (keys at every frame, so the generator's Catmull-Rom hits each baked frame exactly) and a report
(`clearance_min`, `forearm_min`, `floor_min`, `wrist_swing`, `twist`, `left_gap`, `reach_clamped`, `pelvis`, `push`).

Mask presets in `gen_player_anims.py` (`resolve_mask`): `"upper"` / `"carry"` = UpperTorso + both arm chains + both hands
(wrists), `"full"` = every part (LowerTorso, legs, feet, head); a list is an explicit parts list; a dict
`{"preset": ..., "add": [...], "remove": [...]}` edits a preset. A part outside the mask is written at Weight 0.
Attacks use `full`; carries (idle / walk / run / sprint / lockon / equip) use `carry` and never touch the legs.

## Running it

Round-3 specs use one field set: `wrist_primary` is a boolean; `wrist_limits` holds `flex`, `dev`, `twist`,
`shoulder` in degrees. These guide candidate costs; they do not certify that an infeasible key passed.
`wrist_limit_weight`, `arm_clear_weight` and `arm_continuity` tune the shared search.
`left_u` is the authored left contact coordinate along a shaft; `left_free_roll` permits round-shaft hand roll.
Shaft-roll continuity uses the shortest wrapped turn across ±180 degrees. During partial regrips the support
forearm remains a collision obstacle; solver and checker grant the held-shaft exclusion only at `left_w >= 0.999`.
The checker resolves inherited contact coordinates and hand weights through the complete authored attack chain,
matching the solver instead of checking each child as an isolated motion.
The right contact remains fixed by the weapon's real Grip. `refit`/`refit_roll` permit bounded hilt/edge-roll fitting,
never a different blade direction. `roll="auto"` is for round shafts. There is no alternate `forearm_twist` mode.

Use `--strict` for acceptance. It checks actual forearm axial twist as well as wrist hinges, joint steps, body/floor
clearance, authored left contact, hand placement and edge/axis velocity. An explicitly authored left release is
  exempt from contact only while released; the solver failing to reach a required contact is still a failure.
Carries may not drive pelvis or legs; sword/greatsword sprint blades must trail behind. Passing checks still requires
owner visual acceptance. Proposed author waivers have no authority until the owner accepts them.

```
python tools/motion_solver.py --demo --out OUT_DIR                  # solve all tools/motion_specs/demo_*.py to a scratch dir
python tools/motion_solver.py tools/motion_specs/x.py --out OUT_DIR
python tools/gen_player_anims.py --scratch OUT_DIR [--only A,B]     # bake existing generator clips to a scratch dir (touches nothing under assets/)

python tools/preview_render.py OUT_DIR/DEMO_SWORD_CUT.rbxmx --weapon FIXTURE_SWEEP --grip ONE --frames 8 --out cut.png
        [--views front,side,top,iso] [--times 0.1,0.3]               # rows = views, columns = frames; the blade's flat face is steel,
                                                                     # its edges orange; the red dot is the grip point

python tools/clip_check.py assets/rbxm/animations/STANCE_*.rbxmx --strict # all 55 current fixture clips
python tools/clip_check.py OUT_DIR/DEMO_SWORD_CUT.rbxmx --weapon FIXTURE_SWEEP --grip ONE --timeline 0.2,0.18,0.4 --azimuth 55,-35 --kind SWEEP
python tools/clip_check.py RUN.rbxmx --weapon FIXTURE_SWEEP --grip ONE --chain-from TRANSITION.rbxmx --at 0.5
python tools/test_motion_pipeline.py
```

Bounded fitting can dominate solve time. `render_clip(...)` (preview) and `check_clip(...)` (checker) are importable.

## Checker thresholds (`clip_check.py` constants)

| check | threshold | meaning |
|---|---|---|
| `CLEAR_MIN` | -0.01 | weapon clearance beyond radius + 0.05 |
| `FOREARM_MIN` | -0.01 | forearm (radius 0.32) clearance |
| `FLOOR_MIN` | 0.05 | lowest weapon point above the floor |
| `EDGE_CARRY_MAX` | 25 deg | sword carries: worst edge-axis angle from the vertical |
| `EDGE_ATTACK_MAX` | 45 deg | sword attacks: mean angle between the edge and the blade's motion over Active |
| `LEFT_GAP_MAX` | 0.30 | two-handed: left palm to the weapon-axis point |
| `PELVIS_MAX` | 1.0 | largest pelvis translation |
| `POSE_MATCH_MAX` | 2 deg | first/last pose vs the stance idle; first pose vs the previous attack (`--chain-from`) |
| `SWEEP_AZ_TOL` | 25 deg | tip azimuth at Active start/end vs the content StartAngle/EndAngle |
| `REACH_WARN_FRACTION` | 0.6 | spear tip reach vs the content Reach (warning only) |
| wrist flex / deviation | 75 / 35 deg (+1.5 tolerance) | actual Hand hinges under strict checking |
| forearm / shoulder twist | 80 / 90 deg (+2 tolerance) | actual local axial rotation |
| joint / axial step | 75 deg per baked frame | actual matrix continuity / wrapped twist |
| edge lead mean / maximum | 30 / 45 deg | fast Active-frame cutting velocity |
| grip in hand | 0.35 stud | fixed weapon grip to right hand centre |

Exit status is 1 if any clip fails. `BASELINE_CLIP_AUDIT.md` is historical round-2 evidence for 53 clips.

## The worked examples (demonstrations of the pipeline, not final content)

* `demo_sword_cut.py`: the SWEEP_L3 timeline (0.20 / 0.18 / 0.40): hilt rises over the right shoulder with the tip
  behind the head, hips lead (-20 degrees), then a diagonal cut from high right (az 55) to low left (az -35), follow-through,
  recovery to the idle; full body, weapon lag. Solved: weapon clearance +0.03, forearm +0.03, floor margin 0.10, edge
  error 5 degrees (edge leads), tip azimuth 53 / -34 against 55 / -35, pelvis travel 0.76.
* `demo_sword_carry.py`: `DEMO_SWORD_RUN` (loop, blade trailing behind and slightly down, hilt at the right hip, edges up
  and down; clearance +0.06, edge error 14 degrees) and `DEMO_SWORD_IDLE_TO_RUN` (the blade is routed out to the right,
  the arm twist is continuous, and the last frames meet the run's first frame exactly).

## Known limits and open points

* **Wrist range.** Candidate costs and bounded fitting cannot make every authored pose feasible. Strict baked checks
  remain authoritative; changing the grip or high guard/release choreography requires owner design agreement.
* The reach clamp can leave the hilt short of an authored target (reported as `reach_clamped` / `clamped` frames): author the
  hilt about 1.1 to 1.4 studs from the shoulder for an extended arm.
* The clearance iteration moves the weapon, not the body; a key that asks for a weapon through the torso is corrected by at most
  0.6 stud, beyond that the key must change (the solver reports the remaining clearance).
* Collision primitives are approximations of the meshes; the 0.05 margin is the tolerance for that.
* Leg poses are IK to authored foot positions; there is no foot-slide lock against the movement step (real travel comes from
  the movement lock step; the pelvis moves at most 1 stud inside the clip).
