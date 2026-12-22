# FIXTURE_THRUST (spear): authoring notes, round 3

> Historical author snapshot. The unified Codex repair and current XML measurements are recorded in
> [ROUND3_VALIDATION.md](ROUND3_VALIDATION.md). Numbers and proposed waivers below do not certify current clips.

Clips: `tools/motion_specs/spear.py` (solver specs) -> `assets/rbxm/animations/STANCE_POLEARM_*`, `STANCE_ATK_THRUST_*`.
Content: `src/shared/Content/Weapons/Spear.luau`. Previews: `docs/design/combat_motion/previews/spear/` (one sheet per clip,
side / top / front / iso, plus `*_closeup.png` hand and shaft close-ups of the attacks). Research: `SPEAR_STAFF.md`.

## Decisions as built

* Hand roles swapped: the RIGHT fist is the REAR hand, `Grip.Offset = (0, -2.6, 0)` (1.9 studs from the butt),
  `Grip.Rotation = (-40, 0, 0)`. The LEFT fist is the lead hand: key field `left_u` = the weapon-local y it holds
  (guard -0.3, so the hands are 2.3 apart; shaft slides through it). `tools/grip_table.py` row:
  `rot (-40,0,0) g (0,-2.6,0) lo -4.5 hi 6.5 left -0.3 left_slide True`. Rotation.Y stays 0: head flats up and down.
* Profile (fencer) body: torso yawed -58 degrees at the idle (left shoulder forward), pelvis 0 in the carries (a carry
  never touches the legs), the shaft passes right of the body and the tip aims at x about -0.2 at 8.7 forward.
* Attacks are full body (mask `full`, pelvis travel in the clip <= 0.86), carries upper body only (mask `carry`).
* Wrist is a primary actuator (`wrist_primary`), the lead fist grips a round shaft at a free roll and a slight tilt
  (`left_free_roll`), the right fist roll is a per-key value.
* Timings follow `TIMING_TRANSITIONS_FEEL.md` (table B) and are 30 fps aligned: L1 .20/.14/.40, L2 .17/.14/.46,
  L3 .24/.16/.36, H1 .40/.16/.43. Deviations: L3 recovery .36 (table .50) so the contact sits at 0.42 of the clip (G2);
  H1 startup .40 (table .30) and recovery .43 so the contact is at 0.49 (G2 owner guide 0.45 to 0.55); L2 startup .17
  (table .18) for 30 fps alignment. Roll windows: L1 .34-.62, L2 .34-.66, L3 .40-.74 (opens at Active end), H1 .58-.90.

## Attack table

| id | name | S / A / R | clip s | contact | tip or butt path (measured) | pelvis | deliveries: configured = measured |
|---|---|---|---|---|---|---|---|
| THRUST_L1 | Drive Thrust | .20 / .14 / .40 | 0.74 | 0.27 | tip fwd 9.1 -> 10.2 (peak 0.27) -> 8.4 by 0.37, lateral <= 0.2 | 0.51 | THRUST Reach 10.2, Radius 0.9, TipLength 2.5, TipStart 0.91, End 1; Step 18 x 0.10 at 0.12 |
| THRUST_L2 | Sweeping Beat | .17 / .14 / .46 | 0.77 | 0.24 | tip az +3 -> -29 over Active, radius 9.0 (arc 32 degrees, see limits) | 0.40 | SWEEP Reach 9, Start 3, End -29, width 12; Step 10 x 0.10 |
| THRUST_L3 | Shuttle Butt-Rise | .24 / .16 / .36 | 0.76 | 0.32 | butt az 88 -> 75, radius 2.1 to 2.5, rising 1.5 -> 1.7 | 0.51 | SWEEP (butt) Reach 3.4, Start 88, End 75, width 50; Step 8 x 0.10 |
| THRUST_H1 | Passing Lunge | .40 / .16 / .43 | 0.99 | 0.48 | tip fwd 9.4 -> 10.6 (0.46-0.53) -> 10.1, lateral <= 0.2 | 0.86 | THRUST Reach 10.6, Radius 1.0, TipLength 2.5, TipStart 0.89; Step 20 x 0.15 at 0.30 |

Chain: L1 (Open .24, Trans .44) -> L2 (Open .24, Trans .46) -> L3 (terminal). H1 is an entry only. Every clip ends on the
idle pose (L2, L3 by `end_pose_from`), and L1 / H1 start on it (`start_pose_from`).

### Phases (percent of the clip) and body chain

* L1: anticipation 0-9% (rear knee flexes, pelvis -14 and back 0.1, right shoulder back, tip dips, shaft slides back
  through the lead hand), acceleration 9-27% (rear foot drives, pelvis +0.3 and unwinds -24, torso -38, left foot slides
  to z -0.7), contact 27-42% (pelvis +0.47, hip -30, torso -30, pitch 12, lead foot at z -1.0, shaft slid 1.2 through the lead
  hand so the hands are 1.4 apart; hold 0.04 s), pluck-back 42-59% (tip back to 8.4, rear hand returns, lands in the
  coil that loads L2), recovery to idle by 100%. Lead foot LEFT, rear foot RIGHT (heel up).
* L2: starts on L1's 0.44 pose. Beat key anticipation 0.06, Active 0.17-0.31: the lead fist PIVOTS (anchor
  (0.8..0.3, 1.4, -2.0) moving left with the torso), the rear fist swings right/back as the tip goes left, pelvis leads
  (hip takes 45 percent of the waist yaw), roll of the rear foot (ryaw -30..-45). Handoff at 0.46 with the tip at az -35.
* L3: starts on L2's 0.46 pose. Lead fist pivots at (0..-0.6, 1.3..1.35, -1.9..-1.6) (left of the chest, outside the body),
  tip points left-forward and drops (pitch +8 -> -6), butt rises behind-right (1.2 -> 2.1 up), pelvis +0.4, knees drop,
  roll -60 keeps the right wrist inside human range. Recovery swings the tip back across the front slowly (0.49-0.60).
* H1: coil (weight on the rear leg, pelvis -16, torso -56, tip raised to y 2.9: the tell), fake-hold 0.14-0.30, lead hand
  releases between 0.30 and 0.35 (left weight 1 -> 0.35 -> 0, free arm swings back: up 50, out 35), rear foot passes to
  z -1.2 at contact, pelvis +0.8, right arm alone drives, lead hand re-grips 0.56-0.62, step back, idle.

### Cancel windows and next compatible

L1: roll 0.34-0.62, next L2 from Trans .44. L2: roll .34-.66, next L3 from .46. L3: roll .40-.74, ends the chain. H1: roll
.58-.90, no chain. Next compatible animations: any L1 / H1 entry (from the idle), L1 -> L2 -> L3 only.

### Recovery endpoints
Every attack's last frame equals `STANCE_POLEARM_IDLE` frame 0 (0.08 degrees worst joint for L1 / H1; L2 / L3 last frame
vs idle 0.07 / 0.08 degrees). Chain starts: L2 first pose vs L1@0.44 0.07 degrees, L3 vs L2@0.46 0.08 degrees.

## Carries (loops are upper body only)

IDLE 2.0 s (breath: torso pitch 4 -> 5.5, hands +0.04), WALK 1.0 s (torso -46 with a +-5 sway, tip sways 0.25, lead hand
counter-bobs), RUN 0.7 s and SPRINT 0.55 s (spear LOW: right fist at the right hip (1.3, 0.6), tip low-forward and off the
floor, left arm swings free; the lead hand is off), LOCKON 2.0 s (levelled guard, torso -54), EQUIP 0.6 s (bring-up from the run carry
pose, lead hand joins at 0.34, ends exactly on the idle). Tip and butt floor margins: 1.34 run, 0.30 sprint (limit 0.05).

## Checker results (final, `python tools/clip_check.py` logic, baked files in assets/)

| clip | frames | weapon clear | forearm | floor | left gap | wrist flex / dev | forearm twist | shoulder twist | max joint step | grip in hand |
|---|---|---|---|---|---|---|---|---|---|---|
| IDLE | 61 | +0.15 | +0.07 | 2.85 | 0.00 | 42 / 18 | 42 | 53 | 0 | 0.00 |
| WALK | 31 | +0.07 | +0.06 | 2.80 | 0.22 | 41 / 25 | 41 | 57 | 6 | 0.00 |
| RUN | 22 | +0.06 | +0.27 | 1.34 | - | 8 / 9 | 13 | 24 | 7 | 0.00 |
| SPRINT | 17 | +0.21 | +0.27 | 0.30 | - | 39 / 10 | 3 | 19 | 13 | 0.00 |
| LOCKON | 61 | +0.09 | +0.07 | 2.94 | 0.00 | 37 / 30 | 30 | 54 | 0 | 0.00 |
| EQUIP | 19 | +0.06 | +0.07 | 1.35 | 0.17 | 36 / 15 | 41 | 56 | 29 | 0.00 |
| THRUST_L1 | 23 | +0.03 | +0.04 | 2.76 | 0.04 | 47 / 36 | 77 | 81 | 65 | 0.00 |
| THRUST_L2 | 24 | +0.13 | +0.01 | 2.68 | 0.24 | 43 / 37 | 82 | 69 | 41 | 0.00 |
| THRUST_L3 | 24 | +0.09 | **-0.07** | 2.27 | 0.14 | 78 / 34 | 80 | **93** | 49 | 0.00 |
| THRUST_H1 | 31 | +0.03 | +0.07 | 2.44 | 0.03 (released 0.26-0.74) | 61 / 35 | 48 | 64 | 74 | 0.00 |

Weapon clearance is measured at EVERY baked frame (the 30 fps frames in the .rbxmx, not the key times) against the exact
body primitives, hand zones 0.35 around each grip point only; minimum clearance per clip is the column above.
Why the first THRUST_L2 passed with the shaft through the torso: the old clip was solved before the
checker had the human-limit assertions and the clearance push (cap 0.6 stud) could not fix a pose whose lead hand was
across the chest (it reported the residual -0.15 at frame 8 / -0.13 at frame 7, i.e. 0.23-0.27 s); the same checker run
now prints the clip, and the clip is re-authored as a lead-hand pivot beat that keeps the torso in profile. The checker
itself was not missing the penetration. New assertions in `tools/clip_check.py`: wrist flex 78, deviation 38, forearm
twist 82, shoulder twist 92, per-frame joint step 75 degrees (no long-way spin), grip point to hand 0.35, edge-first angle
(spec `check=dict(edge_first=True)`, mean <= 30 degrees; not used: no spear attack is an edge-led slash, see limits).

## Sanity list per clip (frame-by-frame review of the previews, side / top / front / iso)

| rule | L1 | L2 | L3 | H1 |
|---|---|---|---|---|
| tip toward the target at the strike | yes (az -1) | sweeps +3 -> -29 | n/a (butt) | yes (az 0) |
| hand path a believable arc | yes | yes | yes, but short | yes |
| elbows bend the natural way | yes | yes | yes | yes |
| shaft never through torso / pelvis | yes (+0.03) | yes (+0.13) | yes (+0.09) | yes (+0.03) |
| no limb through the body | yes | yes | left forearm -0.07 at 0.33 s (waiver) | yes |
| wind-up visibly stores what the strike releases | coil -> drive | coil -> beat | shuttle drop -> rise | tip raise + coil |
| head and torso look where the attack goes | torso follows the shaft | yes | yes | yes |
| end of one attack = start of the next | L2 starts on L1@.44 | L3 starts on L2@.46 | ends on idle | ends on idle |
| shaft retracted after contact | yes (pluck back) | yes | yes | yes (step back, re-grip) |

## What could not be met (honest limits)

1. **THRUST_L3 butt strike does not reach forward.** With the profile body and two hands on a straight 11-stud shaft, a butt
   that strikes in front of the player needs the tip to swing back and left THROUGH the left upper arm, or the shaft
   through the torso (analysed with the solver: every forward-butt variant cut the arm or the torso by 0.2 to 0.7 stud).
   The built clip swings the butt up and round the RIGHT FLANK (az 88 -> 75, radius 2.1-2.5) with the tip dropping
   forward-left. The delivery is a short SWEEP at the butt (Reach 3.4, widened to 50 degrees); a flank / anti-hug move, not a
   frontal strike. Recommend a design decision: give the spear a short reversed-grip animation (needs a different carry
   family) or accept the flank shove. Residual: left forearm -0.07 stud into the torso at 0.33 s, shoulder twist 93 against 92;
   a waiver for these two numbers.
2. **THRUST_L2 arc is 32 degrees, not 95.** A sweep to az -85 needed the lead hand across the chest (forearm through the
   torso) or the shaft through the left arm; the solver result is a pivot beat az +3 -> -29. SWEEP Start / End are the measured values.
3. **Thrust travel is modest**: the tip advances 1.1 studs inside the clip (9.1 -> 10.2); the rest is the Movement Step.
4. Legs cannot be straight in a full-body clip (the solver caps leg reach at 98 percent, a 20-25 degree knee bend): the first /
   last pose is compared with the idle on the upper body only (the carry has no leg channels).
5. The wrist-twist and shoulder-twist maxima of L1 / L2 sit within a few degrees of the cap (77 / 82 forearm, 81 shoulder).
6. No edge-first slash exists in this moveset (the beat is horizontal with the flats up, so the leading direction is along the
   head edge axis by construction; asserted only if a spec sets `edge_first`).
7. Reach in the data (10-10.6 studs for the thrusts) is longer than the research (7.9-10.4) because the grip sits near the butt (owner decision).

## Tool changes (additive, for merging with the sibling authors)

* `tools/motion_solver.py`: key / body field `left_u` (weapon-local y of the left hand; default = the grip's `left`) with
  `Motion.left_default`; spec flags `wrist_primary` (True or dict(swing, dev, twist, shoulder); wrist and shoulder twist share
  the load, forearm penalty x10) and `left_free_roll` (per-frame roll and tilt of the lead hand about a round shaft chosen by a
  dynamic program, `Solver.pick_psis`); `wrist_decomp()`; spec `start_pose_from` (first frames ease onto another clip's first
  frame, via the existing `blend_from_pose`); `prepare(..., idx, psi, only_left)`.
* `tools/clip_check.py`: `spec_meta()` reads an optional `check` dict of the owning spec (`two`, `lgap_skip`, `sweep_point="butt"`,
  `edge_first`, `human_limits`); `stance_of_attack()` (attacks defined only in weapon files); lead-hand gap measured to the shaft when
  the grip row has `left_slide`; `_pose_diff` skips parts driven by only one of the two clips; the new human-limit, joint-step,
  grip-in-hand and edge-first assertions (limits apply to every `STANCE_` clip).
* `tools/grip_fk.py`: `left_axis_gap()`.
* `tools/grip_table.py`: FIXTURE_THRUST row only.

## Leftovers

The old fitter definitions of the three spear attacks and the POLEARM carries in `tools/stance_specs.py` / `stance_poses.py`
are now unused (the solved clips replace them, `motion_spec_ids`): remove them once the Studio check passes. Nothing else left.

## Codex partial-regrip repair boundary — 2026-10-07

The orchestrator independently verified a released-forearm collision that the solver incorrectly exempted: a measured equip pose reports -0.286 stud against the free forearm versus +0.154 when treated as held. The shared solver now uses the authored emitted support-hand weight (held only at >=0.999), matching strict baked checks. A geometry regression preserves this measured pose independently of future bakes. Shaft-roll transitions now wrap 180 to -150 as 30 degrees; the checker resolves inherited contact state through complete chains instead of isolated children. Python 38/38 passes; checker thresholds are unchanged.

Reviewed bounded worker source changes stage the walk torso in its idle profile with smaller sway; equip reaches its documented .30-second join and exact idle endpoint; heavy completes regrip at .62; L2 has a shorter early slide and idle-aligned recovery; L3 shifts its lead pivot forward while retaining butt-end intent. Obsolete contact-skip ranges were removed, strengthening checks. Redundant copied first-key contact constants were removed because the checker now resolves the same inherited chain state as the solver. Timings, runtime delivery, grip and passing L1 source are unchanged.

This is a source-development boundary, not clip acceptance. Fresh ten-clip scratch solve is running in TEMP/luckbound-r3-regrip-spear (log/script with the same prefix); live bakes remain the previous committed snapshot until strict replacement results are reviewed. Worker partial source remains preserved at C:/Dev/branch/r3-codex-spear-pass after its usage-limit failure. No worker restart authorized. Keep legacy sources, old bakes and historical evidence until replacement validation and owner Studio acceptance.

### 2026-10-07 — bounded content repair on b3f8c85 shared foundation

The refreshed shared solver wraps shaft roll, checks the released forearm, and the strict checker inherits the full authored chain. Two bounded equip corrections and one attack correction were evaluated without changing shared code, grips, timings, roles, checker thresholds, or waivers.

- L2 restores the original 2.0-stud early beat gap and SB recovery key. Its actual XML has safe shaft/forearm clearance (0.089 / 0.036 studs), and the inherited L3 now passes strict validation.
- H1 moves only its anticipation/release rear-fist and tip pair 0.2 studs right. H1 now passes strict validation with its existing release/regrip timing.
- EQUIP first delayed lead-hand acquisition until the shaft turn completed, then acquired at the passing idle shaft/body geometry. Both attempts still fail: final weapon clearance −0.27 studs at frame 10 against LeftForearm. Candidate-only repair is insufficient: baseline frame 7, using global psi and the actual clamped/refitted right hilt, has best anatomically feasible left-candidate clearance −0.25535 studs. No hand-zone exception was added.
- L2 retains two separate shared-mechanism blockers. Raw-only solved XML has contact gap at most 0.004818 studs, but endpoint/chain blending introduces 0.40989 studs at frame 1 (0.0334783 seconds). Raw XML also has a 111.3898-degree LeftHand jump at frame 16 (0.535652 seconds) and a 97.1796-degree LeftLowerArm jump at frame 10 (0.334783 seconds). These jumps are present before transition blending; source corrections must address candidate continuity/refit behavior rather than conceal the failures.

Current coherent ten spear XMLs: eight strict passes (IDLE, WALK, RUN, SPRINT, LOCKON, L1, L3, H1); EQUIP and L2 remain blocked. Strict flags were wrist limits, twist limits, and edge-first, with actual authored idle/chain references and sliding/butt intent. Five carry controls and L1 were copied byte-for-byte from the refreshed baseline. SB converts cumulative requested yaw into local hip (45%) plus local torso (55%); B itself stores local joint channels, so the draft cumulative-yaw issue does not apply to SB.

Evidence, retained in owner TEMP: `r3-spear-regrip-round1/results.json` and its coherent ten XMLs (attack correction), `r3-spear-regrip-equip1` / `r3-spear-regrip-equip2` (bounded equip attempts), `r3-spear-regrip-raw/results.json` and L2 XML (raw continuity evidence), and `r3-spear-final-evidence.json` (final source SHA-256 and all ten XML hashes/results). Studio gate remains closed. Keep these attempts, earlier preview exports, and legacy files until strict replacement validation and owner Studio acceptance; no cleanup is authorized yet.
