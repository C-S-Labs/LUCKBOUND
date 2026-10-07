# Sword authoring notes (FIXTURE_SWEEP, round 3)

> Historical author snapshot. The unified Codex repair and current XML measurements are recorded in
> [ROUND3_VALIDATION.md](ROUND3_VALIDATION.md). Numbers and proposed waivers below do not certify current clips.

Specs: `tools/motion_specs/sword.py` (19 clips). Content: `src/shared/Content/Weapons/Sword.luau`. Previews:
`docs/design/combat_motion/previews/sword/` (one sheet per clip, plus `*_HAND_CLOSEUP.png` for the fist). Numbers below are
read from the baked clips in `assets/rbxm/animations` (`tools/clip_check.py --wrist-limits --twist-limits --edge-first`).

**Honest status: 6 of 19 clips pass every check.** The one-hand carries (idle, walk, lock-on, run, sprint) and the one-hand
thrust finisher pass. The one-hand L1, L2, heavy and equip miss by small margins (listed per clip). **The two-hand set (6 carries,
3 attacks) does not meet the checker**: with the R15 arm reach (1.57 stud) and a left hand that must sit on the blade axis,
no pose in a large grid search satisfied left-hand gap, wrist, twist and body clearance together except a high vertical guard
(`SWORD2H_IDLE`: hilt at face height, blade near vertical). Those clips are delivered as best effort and need an owner decision
(see "Open issues").

## Decisions and the changes they forced

* **Grip.** `Grip.Rotation` of the one-hand grip changed from (-25, 105, 0) to (-45, 40, 0) (grip table and `Sword.luau` agree;
  `python tools/grip_table.py` passes). Reason: with the old rotation the blade is 65 degrees off the forearm, so the wrist could
  not carry a diagonal cut within +-75 / +-35. The two-hand grip keeps (-25, 75, 0) with `g.y` 0.4; its **left hand point moved from
  -0.5 to -0.3** (`tools/grip_table.py` `left`; not in the Luau, it is a tool-side constant) so the left hand can reach.
* **Idle.** Arm relaxed at the side, hilt (1.23, 0.39, -0.47), blade up 18 degrees (the carry edge check allows 25 because the edge axis cannot be
  more vertical than the blade is level), edges at head and feet.
* **Run / sprint** carry the blade behind and out to the right (yaw 172 / 182, pitch -10 / -5), edges up and down.
* **Attack set** (1H): L1 diagonal down-cut (Zornhau), L2 rising return cut (Unterhau, chained from L1 at 0.40), L3 lunging thrust (chained from L2
  at 0.38; THRUST delivery, authored lunge Step), heavy lunging overhead chop. (2H): L1 diagonal, L2 rising (chained at 0.54), heavy wide horizontal.
  **No 2H L3**: it did not fit the reach limits (kept out of Sword.luau; the spec was deleted, not parked).
* **Wrist is the primary actuator.** New solver flags `forearm_twist` (the forearm twist goes on the LowerArm joint, the Hand keeps only
  flexion/extension and deviation) and `wrist_primary` (the elbow search stops preferring a straight wrist). The solver now also moves the **hilt**
  (`refit`, never the blade direction) and, inside `refit_roll` ranges, the edge roll, wherever a key would break the wrist, reach, forearm clearance or
  twist limits. Measured blade turn carried by the wrist over Active is printed by the harness (`active_wrist_turn`); e.g. L1: blade 133 deg, wrist 53-68, forearm 59-77.
* **Timings** follow `TIMING_TRANSITIONS_FEEL.md` (L1 .17/.13/.30, L2 .13/.15/.33, L3 .22/.16/.40, H .30/.18/.42; 2H .22/.16/.40, .20/.16/.44, .34/.20/.48),
  quantised to 1/30 within 0.01 s. Combo OpenAt/TransitionAt: L1 .18/.40, L2 .16/.38, 2H L1 .28/.54. Roll cancels late in recovery.
* Fades are data: entry 0.05 to 0.07, chain 0.05 to 0.06, out 0.16 to 0.22.

## Attack table (S/A/R, measured against configured)

| id | S / A / R | contact (peak tip speed) | Delivery configured | measured tip azimuth at Active start / end | pelvis travel | Step (movement lock) |
|---|---|---|---|---|---|---|
| SWEEP_L1 | .17 / .13 / .30 | 0.235 s | SWEEP 58 -> -42, reach 7, height 6 | 62 / -42 | 0.61 | 12 x .14 s from .10 |
| SWEEP_L2 | .13 / .15 / .33 | 0.205 s | SWEEP -34 -> 56 | -32 / 62 | 0.58 | 9 x .12 s from .08 |
| SWEEP_L3 | .22 / .16 / .40 | 0.30 s | THRUST reach 7.5, tip 3 | reach 7.5 measured | 0.72 | 20 x .14 s from .16 (lunge) |
| SWEEP_H1 | .30 / .18 / .42 | 0.39 s | SWEEP 15 -> 5, height 6 | 15 / 16 (end misses by 11, within 25) | 0.78 | 14 x .16 s from .26 |
| SWEEP2H_L1 | .22 / .16 / .40 | 0.30 s | SWEEP 45 -> -40 | 57 / **61 (fails, sweep goes the wrong way at the end)** | 0.74 | 10 x .14 s from .14 |
| SWEEP2H_L2 | .20 / .16 / .44 | 0.28 s | SWEEP -40 -> 45 | -41 / 39 | 0.73 | 8 x .12 s from .12 |
| SWEEP2H_H1 | .34 / .20 / .48 | 0.44 s | SWEEP 75 -> -75 | **104** / -75 | 0.68 | 12 x .16 s from .26 |

Per attack (first key = stance idle for entries; chained ones start on the predecessor pose at its TransitionAt, first pose within 2 degrees, the
checker `chain` column): hips lead, torso 0.02 s behind, hilt 0.04, blade 0.05 (the `lag` block; blade last). Phases (fractions of the clip):

* L1: anticipation 0 to .15 (raise over the right shoulder, hips and torso wind -14/-26), strike .15 to .40, contact .39, follow-through .40 to .63, recovery .63 to 1;
  hips -14 -> +24, torso -26 -> +36; lead foot right (forward 0.8); weapon tip path: behind the head (high, az 100+), over the right shoulder to az 60, across the front low
  (y -1), ending low left (az -50). Recovery endpoint: the stance idle (end pose eased onto it for 4 frames). Next: L2 (Open .18, Trans .40), heavy (entry only), roll .30 to .58.
* L2: from L1 low-left finish; tip rises left (-32) to right-up (62), ends in the high-right guard; Next L3 (Open .16, Trans .38); roll .28 to .58.
* L3: draws to the ear, lunges (hips +8, torso +10, pitch +16, right foot forward 0.95, pelvis -0.38), thrust along the blade axis; ends low-forward then recovers; roll .40 to .74. Terminal.
* H1: raise to the apex (hold 0.05 s at .25), overhead chop, torso pitch +24 -> +32, right foot forward 0.9; roll .62 to .90. Terminal.
* 2H L1/L2/H1: same shapes with more hip and torso yaw (L1 -14 -> +16 hips, H1 -46 -> +48 hips and -66 -> +70 torso). Cancels roll .50-.78 / .50-.80 / .70-.98.

## Checker results (final assets)

`edge` = carries: worst edge-axis angle from vertical (limit 25); attacks: mean edge vs blade motion (limit 45). `wrist` = max flex / max deviation (limit 75 / 35, +1.5 tolerance).
`twist` = max forearm / max shoulder / largest frame step (limits 80 / 90 / 75). `lead` = mean / max angle between the cutting point velocity and the leading edge axis (30 / 45; for the thrust: the blade axis).

| clip | clear | fore | edge | lgap | wrist | twist | lead | result |
|---|---|---|---|---|---|---|---|---|
| ONEHAND_IDLE / WALK / LOCKON | .07 / .06 / .09 | .13 / .08 / .19 | 21 / 20 / 25 | - | 49/9, 54/12, 46/8 | 23, 21, 28 | - | pass |
| ONEHAND_RUN / SPRINT | .21 / .48 | .14 / .28 | 14 / 9 | - | 67/28, 62/26 | 69/76, 68/76 | - | pass |
| ONEHAND_EQUIP | -.07 | -.23 | 30 | - | 51/31 | 95/95/15 | - | **fail** (blade passes the torso at 0.2 s, edge 30, twist 95) |
| SWEEP_L1 | .04 | .00 | 25 | - | 68/39 | 71/64/**108** | 23/44 | **fail**: twist step 108 deg in one frame at 0.40 to 0.43 (the recovery turns the forearm quickly), wrist dev 39 (limit 35) |
| SWEEP_L2 | .04 | -.02 | 11 | - | 69/37 | 71/64/52 | 13/20 | **fail**: forearm clearance -0.02 at 0.17 s, dev 37 |
| SWEEP_L3 | .07 | .02 | 43 | - | 49/36 | 63/82/44 | 9/13 (axis) | pass |
| SWEEP_H1 | -.30 | .10 | 36 | - | 73/38 | 67/71/63 | 33/60 | **fail**: blade touches the head at 0.37 s, edge-lead max 60, dev 38 |
| SWORD2H_IDLE / WALK / LOCKON | .17 / .26 / .21 | -.25 / .01 / -.29 | 79 / 79 / 74 | .12 / .13 / .19 | 8/3, 17/6, 6/2 | 102/75, 62/87, 100/69 | - | fail: edge (blade near vertical), forearm, left forearm twist |
| SWORD2H_RUN / SPRINT / EQUIP | -.01 / -.27 / .03 | -.42 / -.11 / -.40 | 72 / 68 / 79 | .06 / .00 / .12 | 40/31, 77/36, 36/13 | 102/76, 61/102, 103/76 | - | fail |
| SWEEP2H_L1 / L2 / H1 | -.58 / -.72 / -.54 | -.68 / -.77 / -.80 | 35 / 45 / 20 | .29 / .98 / 2.20 | 71/153, 28/107, 84/143 | 126/130, 168/88, 145/150 | 34-65 / 37-40 / 20 | **fail** (left hand, body clearance, wrist, twist) |

Hilt in the fist: `grip` column of the checker (max distance weapon grip point to hand centre) is 0.16 on every clip (limit 0.35); close-ups:
`previews/sword/STANCE_ATK_SWEEP_L1_HAND_CLOSEUP.png`, `STANCE_ONEHAND_IDLE_HAND_CLOSEUP.png`, `STANCE_SWORD2H_IDLE_HAND_CLOSEUP.png` (the red dot is the grip point; it sits in the fist).

## Sanity list (visual review of the sheets; 1H clips only, 2H not reviewed to the same level)

| clip | blade to target | edge leads | believable hilt arc | elbow | hand not behind torso | wind-up stores | head/torso look | free hand | chains | no limb through body |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | yes | yes (23/44) | yes | yes | yes | yes (raise, hips -14/-26) | torso turns with the cut | swings back for balance | end = L2 start | yes (fore .00) |
| L2 | yes | yes (13/20) | yes (low left to high right) | yes | yes | cross-load key 0.05 | yes | counter-swings | start = L1 at .40 | forearm touches (-.02) |
| L3 | yes | thrust along the axis (9/13) | yes | yes, extends | yes | draw to the ear 0.09 s | yes | back for balance | start = L2 at .38 | yes |
| H1 | forward chop, the blade ends pointing forward not down (the fit flattened it) | 33/60 | arc is flatter than an overhead | yes | yes | raise + hold 0.05 | yes | rises with the raise | terminal | blade crosses the head at 0.37 s (-.30) |
| carries 1H | blade forward/up (idle) or behind (run, sprint) | edges up/down | - | relaxed | - | - | - | counter-swing | - | yes |

## Tool changes (all additive; see the handoff)

`tools/motion_solver.py`: spec fields `forearm_twist`, `wrist_primary`, `refit`, `refit_roll`, `push_cap`, `start_pose_from`; report keys `flex_max`, `dev_max`,
`ftwist_max`, `stwist_max`, `active_*_turn`. `tools/clip_check.py`: wrist, twist, grip-in-hand, edge-first checks (flags `--wrist-limits`, `--twist-limits`, `--edge-first`,
`--idle-end-only`; grip-in-hand always on), `attack_stance` (new attack ids resolve), `_pose_diff` compares only joints both clips drive.
`tools/preview_render.py`: `panel`, `dpi`, `half`, `focus="hand"`.

## Open issues

* The two-hand clips need a decision: keep them as the high vertical guard (the only feasible hold), or change the 2H grip (left hand point, `Grip.Rotation`) or
  reduce the two-hand motion to a one-handed-style swing with the left hand released. A bigger R15 left reach is not available.
* L1/L2/H1/equip residuals above; the fitted keys are numeric optima, a hand-tuned pass on L1 (0.40 to 0.43 recovery) and H1 (contact, head) would close them.
* Generated clips of the other weapons show as modified in `git status` (line endings only: identical with `--ignore-cr-at-eol`).
* Leftovers: none of the old fitter clips for these ids remain (they are overwritten by the solved ones); `demo_sword_*.py` are untouched.


## Codex continuation — 2026-10-07 (base 5811ac5)

The retained content repair changes only the one-hand overhead chop's contact-end roll from 74 to 105 degrees and restricts its Active-window refit roll to 10 degrees instead of 35. Its timing, blade direction, hilt path, body keys, grip and movement baseline are unchanged. The sharp edge continues to lead the authored overhead cut instead of letting wrist fitting rotate the flat into the stroke.

Current strict baked XML: **7/10 one-hand clips pass** (five locomotion carries, `SWEEP_L3` and now `SWEEP_H1`). H1 measures clearance +0.043 stud, forearm +0.120, edge-leading mean/max 17.16/36.21 degrees, wrist flex/deviation 71.26/34.46, maximum joint step 74.61 degrees and entry/recovery mismatch 0.06 degree. The checker and all thresholds are unchanged. Numeric passing is still subject to owner visual acceptance.

Two scoped correction rounds also explored equip draw, L1 recovery/edge alignment and L2 cross-load geometry. Those attempts did not pass all constraints and were **not retained in the source**. Their source snapshots, generated XML and strict JSON are preserved separately in the temporary `luckbound-r3-sword-one-round1` and `luckbound-r3-sword-one-round2` evidence, with matching `*-source.py` files. Final evidence is `luckbound-r3-sword-one-final/results.json`; source SHA256 `762dfea20c4bf94d078620b95569017e21d8f11578b2161f4dbec4f2f635c99b`, H1 XML SHA256 `f4c9062347a123f718a359eb8a3382effd53349c616b2d025b03a30c34b6337c`. No unrelated clips, shared solver/checker, runtime, tests or private settings were edited.

Remaining one-hand failures under the unchanged design:

| Clip | Current strict failures |
|---|---|
| ONEHAND_EQUIP | torso clearance -0.06 at frame 6, forearm -0.13 at frame 3, carry edge 30 degrees, joint step 146 degrees, twist step 148 degrees |
| SWEEP_L1 | torso clearance -0.09 at frame 14, forearm -0.08 at frame 13, edge-first 38/53 degrees, joint step 163 degrees, twist step 86 degrees |
| SWEEP_L2 | floor -0.19 at frame 2, wrist deviation 39 degrees, joint step 97 degrees |

A targeted before/after blend diagnostic distinguishes mechanisms: equip's 146.34-degree RightLowerArm jump at frame 3 (0.100 s) already exists before blending. L1's RightUpperArm jump at frame 13 (0.433 s) grows from 139.36 to 162.55 degrees after recovery blending. L2 begins with a 147.50-degree unblended RightUpperArm jump at frame 1; entry blending reduces/relocates the largest jump to 97.28 degrees at frame 4 (0.136 s). These are measured continuity/content constraints, not proof that the documented attack roles need redesign. Further work should address the feasible pose path and endpoint constraints rather than repeat blind key tuning. Passing L3 and H1 controls must remain intact.

The owner keeps the current two-hand high guard for review and may change it after the Studio walkthrough. The high blade pitch mathematically conflicts with the carry edge-up/down check: an edge axis perpendicular to a blade at 77 degrees above horizontal cannot lie within 25 degrees of vertical. No two-hand content was changed here, and no attack failure waiver is accepted. **Studio gate remains closed** while current attacks fail.

Keep legacy stance sources, demo specs, historical sheets and these correction snapshots until replacement CI and owner Studio acceptance establish safe cleanup. No files were deleted.
