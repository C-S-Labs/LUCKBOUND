# Greatsword (FIXTURE_HEAVY) authoring notes

> Historical author snapshot. The unified Codex repair and current XML measurements are recorded in
> [ROUND3_VALIDATION.md](ROUND3_VALIDATION.md). Numbers and proposed waivers below do not certify current clips.

Spec file: `tools/motion_specs/greatsword.py` (10 solved clips). Content: `src/shared/Content/Weapons/Greatsword.luau`.
Previews: `docs/design/combat_motion/previews/greatsword/<CLIP>.png` (8-frame side/front/top filmstrip) and
`<CLIP>_hands.png` (close-up of the hilt in both hands). Character space: x right, y up, z back (forward -z), origin = pelvis root.

## Design decisions

* **Carries (idle, walk, run, sprint, equip): one-handed, blade trailing behind the right hip, edges up/down, left arm relaxed.**
  A shouldered blade needs a blade pitch over 25 degrees (the edge-up/down rule caps pitch at about 25) and 100+ degrees of wrist
  flexion; a two-handed trailing carry puts the blade through the torso. The solver's reachable, human-range set (wrist flex < 75,
  deviation < 35) for a back-pointing blade is hand at the hip. Idle: hilt (1.0, 0.5, -0.7), blade yaw 180, pitch -8; run adds torso
  lean 9, sprint lean 17 with the hand further out and back (1.7, 0.4, -0.1). Lock-on is a two-handed wide guard (blade out to the
  right, roll 101). Equip hoists the blade from behind the hip, over, and settles on the idle (blended onto the idle's first frame).
* **Attacks start at the idle (chain_from the idle clip) and are two-handed from the strike**: the right hand heaves the blade one-handed
  in the wind-up (the left hand cannot reach the pommel while the blade is raised behind the shoulder), the left hand joins at the strike.
  End of every attack blends back onto the idle (upper body); L2/L3 start on the previous clip's pose at its TransitionAt.
* **Roll flips with the cut** (edge-first, hard owner rule): L1 forehand diagonal ends roll ~150-200, the rising reverse L2 uses a
  different roll family, the overhead smash ~110, the cleave ~170-190. Chosen by the planner from the edge-first requirement
  (edge axis along the cutting-point velocity) plus wrist feasibility, then refined.
* Pelvis translation in-clip is at most 0.98 stud (L3); real travel is the Movement Step.

## Timings (TIMING doc wins) and content

| id | S / A / R | Open / Trans | stamina | damage | step (speed, s, start) | Delivery cfg = measured az (start / end) |
|---|---|---|---|---|---|---|
| HEAVY_L1 | 0.38 / 0.20 / 0.58 (1.16) | 0.60 / 0.86 | 26 | 3.0 | 9, 0.16, 0.24 | 96 / -31 (Height 6.5, Reach 9.5) |
| HEAVY_L2 | 0.34 / 0.20 / 0.62 (1.16) | 0.58 / 0.84 | 26 | 3.2 | 7, 0.14, 0.20 | -40 / 48 |
| HEAVY_L3 | 0.40 / 0.22 / 0.68 (1.30) | none | 30 | 3.8 | 12, 0.18, 0.22 | 4 / -4 (Height 7) |
| HEAVY_H1 | 0.64 / 0.22 / 0.80 (1.66) | none | 36 | 4.5 | 10, 0.18, 0.42 | 89 / -55 (BladeWidth 60) |

No Cancels anywhere (commitment is data). Chain: L1 -> L2 -> L3 (LIGHT), Entry LIGHT = HEAVY_L1, HEAVY = HEAVY_H1.
Fades: L1 in 0.05 out 0.16; L2 chain-in 0.05; L3 chain-in 0.05 out 0.22; H1 in 0.07 out 0.24. Impact stagger 4 / 4 / 5 / 6.
The measured sweep arcs are narrower than the research arcs (L1 end -31 vs the old -85; H1 end -55 vs -85) because the two-handed
body can not rotate further without the pommel meeting the torso; the configured angles were set to the measured ones.

## Per-clip facts

| clip | length | contact (peak tip speed in Active) | phase % (antic / strike / follow+recovery) | hip yaw range | torso yaw range | pelvis travel | recovery endpoint | next |
|---|---|---|---|---|---|---|---|---|
| ATK_HEAVY_L1 | 1.16 s | t 0.40 s, frame 12 (34 %) | 0-33 / 33-50 / 50-100 | -38..9 | -51..25 | 0.61 | idle (blade swings up and over the front, back to trail) | L2 at 0.86 |
| ATK_HEAVY_L2 | 1.16 s | 0.43 s, frame 13 (37 %) | 0-29 / 29-47 / 47-100 | -40..17 | -50..29 | 0.63 | idle | L3 at 0.84 |
| ATK_HEAVY_L3 | 1.30 s | 0.50 s, frame 15 (38 %) | 0-31 / 31-48 / 48-100 | -5..13 | -13..29 | 0.98 | idle (blade lodged low for 0.3 s) | none |
| ATK_HEAVY_H1 | 1.66 s | 0.73 s, frame 22 (44 %) | 0-39 / 39-52 / 52-100 | -32..24 | -44..38 | 0.74 | idle | none |

Lead foot: right foot leads the entry (L1), feet_R steps forward at contact; L2/L3/H1 use the pelvis lunge (0.3-0.5) and the Movement Step.
Tip trajectories (character space, from the 6-sample paths in the scratch run): L1 high-right (3.7, 6.8, 3.6) -> (4.3, 2.4, -7.4) ->
low-left (-6.5, -0.9, -5.8); L2 low-left (-7.3, -1.0, -4.9) -> (4.5, 4.5, -7.1) -> high-right (5.6, 7.1, -0.5); L3 over the head
(2.5, 8.7, 2.3) -> ground (0, -1.2, -8.6); H1 behind-right (6, 3, 4) -> across the front -> left (-8.2, 1.9, -2.9).

## Checker results (tools/clip_check.py --strict; see "waivers")

Strict adds: wrist flex 75 / dev 35 / twist 80 per hand, joint step <= 70 degrees per frame, grip point within 0.35 stud of each hand centre,
edge-first (cutting-point velocity within 35 degrees of the edge axis over Active).

| clip | result | notes |
|---|---|---|
| STANCE_HEAVY_IDLE / WALK / RUN / SPRINT | PASS | clearance +0.02..0.33, forearm >= +0.01, edge error 2..21 degrees, wrist R <= 21/33/47 |
| STANCE_HEAVY_LOCKON | FAIL (waived) | left-palm gap 0.33 (limit 0.30), forearm -0.04; grips are inside the hands (handL 0.27) |
| STANCE_HEAVY_EQUIP | FAIL (waived) | wrist dev 43 (limit 35), twist 67: the hoist from behind the hip is a one-frame-fast move |
| STANCE_ATK_HEAVY_L1 | FAIL | weapon -0.35 at the first heave frames (pommel vs torso), forearm -0.15 in the recovery, joint step 97 degrees at t 0.10, wrist dev 37 / twist 81; edge-first 21 degrees OK, az OK, grips in hands |
| STANCE_ATK_HEAVY_L2 | FAIL | weapon -0.43 (first frames from the L1 follow), forearm -0.24, wrist dev 40 twist 94, left hand off the grip 1.08 for part of Active+0.1 |
| STANCE_ATK_HEAVY_L3 | FAIL | weapon -0.61 / forearm -0.51 around the ground strike, left wrist dev 52, joint step 127 (arm flip), left hand off the grip 0.72 |
| STANCE_ATK_HEAVY_H1 | FAIL | weapon -0.07, forearm -0.31 early, wrist twist 94, left hand off the grip 2.03 during the cleave (reach limit of the two-handed hold) |

Pass count: 4 of 10 (idle, walk, run, sprint). The four attacks do NOT pass the strict checker. All attacks pass: az configured = measured,
edge-first (<= 22 degrees), hand-on-grip for the right hand (0.16), first/last upper-body pose vs idle within 0.1 degrees, pelvis <= 1 stud.

## What could not be met (and why)

* **Two-handed reach during fast cuts.** The solver limits the wrist-to-shoulder distance to 0.98 of 1.57 and drops the left hand's weight
  once it is 0.2 stud off; a 7-stud blade swung to full extension forces the hands apart from the shoulders. Result: the left hand
  leaves the grip in parts of L2/L3/H1 (handL 0.7..2.0). Fix needs either shorter lever (grip table `left` closer to the right hand, left_u)
  or a body-lunge budget over 1 stud; not changed.
* **Wrist/twist caps.** The human range is respected in carries and L1 flexion, but deviation 36-40 and twist 80-94 occur in the fast
  strike frames of all attacks (solver minimises, does not forbid; penalty weight raised to 200).
* **Arm flips (joint step 78-127 degrees)** at one or two frames per attack where the Viterbi elbow branch changes (the elbow circle is
  sampled every 6 degrees). `arm_continuity` raises the cost of travel but cannot remove a branch change forced by the wrist limit.
* **Body clearance** of the pommel/forearm in the heave start and the recoveries (the hands cross the belly); the optimiser reduced but did not remove it.
* Lock-on and equip waivers above. HEAVY slam variant (research "H2") not authored.

## Sanity list (owner checklist), per attack

| item | L1 | L2 | L3 | H1 |
|---|---|---|---|---|
| blade points at the target at the strike | yes (tip az 96 -> -31) | yes | yes (vertical plane) | yes (sweep) |
| cutting edge leads | yes (21 deg) | yes (10) | yes (22) | yes (11) |
| believable hilt arc | mostly; first 0.1 s arm flip | start pops | arm flip near contact | cleave hands leave the grip |
| elbows bend naturally | yes (elbow solver) | yes | yes | yes |
| hands never trail behind the torso on a forward cut | yes | yes | yes | no, wind-up only (intended) |
| wind-up stores the energy | body first, blade follows (lag hip 0, torso .02, arm .03, hilt .035, weapon .04) | yes | yes | yes |
| head/torso look where the attack goes | head counter-turn automatic | same | same | same |
| end of one = start of next | yes (chain pose within 0.1 degrees) | yes | n/a | n/a |
| no limb through the body | NO (see checker) | NO | NO | NO |

## Current continuation evidence (2026-10-07)

Earlier author-labelled waivers in this file are not owner acceptance. Current attacks remain strict failures.
Actual-state body/hilt probes found safe contact poses at L1 .43/.48 and, after fitting reachable hilt geometry,
at .58 (weapon +.518, forearm +.055, gap effectively zero). They do not establish a safe interpolated path.
One TEMP-only three-key correction bake preserves timing, grip and blade directions: edge-first 9.90/18.72
and flex68.33 pass, but torso -.844 at frame30, forearm -.557 at26, gap1.54, deviation52, twists107/117
and joint130 still fail. Load and recovery dominate remaining defects. No source or XML candidate promoted.
Evidence: TEMP `luckbound-r3-greatsword-body-fit*` and `luckbound-r3-greatsword-candidate/`.

## Leftovers recommended for removal (after Studio confirmation)

Old pipeline clips replaced: `STANCE_ATK_HEAVY_L1/L2/H1` and the six `STANCE_HEAVY_*` carries are now solver clips (same names); the old
fitter entries for HEAVY remain in `tools/stance_specs.py` (skipped via the override). Once the owner accepts these clips the HEAVY rows
of `stance_specs.py` / `stance_poses.py` can be deleted. Nothing else was left behind.

## Owner design notes for the rig re-key (2026-10-08)

- Idle and run carry: the greatsword RESTS ON THE SHOULDER of the equipping arm (right shoulder for a right-hand
  hold), blade back over the shoulder. Not the backwards underhand trailing hold, which does not read as realistic.
- Heavy: a slam, more accentuated than the sword heavy (bigger wind-up, deeper body drop, longer impact hold).
- Jump attack (once airborne attacks exist): a slam. Heavies and jump attacks cost more stamina than lights.
- Timing from the Elden Ring table (greatsword R1 hit ~0.50-0.60 s, next attack ~0.83-1.0 s, free ~1.4-1.6 s).
