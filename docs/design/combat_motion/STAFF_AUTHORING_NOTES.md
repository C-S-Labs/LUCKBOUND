# Staff (FIXTURE_CAST) authoring notes, round 3: PARTIAL

> Historical author snapshot. The unified Codex repair and current XML measurements are recorded in
> [ROUND3_VALIDATION.md](ROUND3_VALIDATION.md). Numbers and proposed waivers below do not certify current clips.

Status: the staff run was interrupted twice and the melee moveset does NOT yet pass the checker. Only the clips below are
solver-owned and shipped; every other staff clip is still the old fitter clip. Do not treat this as a finished staff.

## Shipped (solver-owned, `tools/motion_specs/staff.py`)

| clip | grip | checker | notes |
|---|---|---|---|
| STANCE_CASTER_IDLE | ONE | pass | planted upright beside the body, orb up; wrist flex/twist/dev 4/4/5 with Grip.Rotation X = 30 (kept: it is near-neutral for the planted hold, so the research worry about X = 30 vs 60 is settled for the hold) |
| STANCE_CASTER_WALK | ONE | pass | stick-like carry, wrist 3/11/4 |
| STANCE_CASTMELEE_IDLE | TWO | pass | diagonal guard, head up-left, left hand 1.3 up the shaft; right wrist 8/35/23, left wrist 70/75/37 (left flex near the +-75 limit) |
| STANCE_ATK_CAST_L1 | ONE | pass | planted cast |

CAST_L1: Timeline .30 / .04 / .40 (total 0.74, contact fraction 0.43). Phases: anticipation 0-0.15 (staff lifts, head draws back
over the right shoulder, torso winds -20), acceleration 0.15-0.30 (hips lead, head swings through vertical to point at the aim),
release 0.30 (Active open), follow-through to 0.50, recovery to the idle at 0.74. Pelvis travel 0.34 (root travel belongs to
the Movement step). Release orb position (clip FK, root-local) (1.53, 3.20, -5.19) -> `OriginOffset {1.5, 3.2, -5.2}` in
Staff.luau. Roll cancel 0.5 to 0.72. Weapon tip: starts (1.3, 5.1, -0.7), release azimuth +15 deg, 6.0 studs out, 3.5 up. Next
compatible: none (a cast ends at the idle). Measured wrist at its worst: flex 49, twist 73, dev 34 (inside the limits).

## NOT shipped (kept in `tools/motion_specs/_staff_draft.py`, which the generator skips)

CAST_H1 (ground-stamp), CAST_S1, CAST_S2, CAST_S3, CAST_SH and the carries CASTER RUN / SPRINT / LOCKON / EQUIP,
CASTMELEE WALK / RUN / SPRINT / LOCKON / EQUIP. Reasons, from the last solves:

* Melee attacks: the left hand cannot stay on the shaft through the wind-ups and low finishes (left gap 1 to 4 studs), the
  right arm is reach-clamped on the high wind-ups, forearms clip the torso, and the unwrapped right wrist reaches 400+ degrees
  (a long-way-round twist). A random per-key fitter (hilt, blade, left hand position) did not converge on S2, S3, SH.
* S1 delivery azimuth measured 90 -> -50 against configured 90 -> -70 only before the last fit; S2's butt-led strike is measured
  with the TIP by the checker (needs `--strike-end butt`, added), so S2 fails az otherwise.
* Carries: CASTER_RUN wrist flex 86 (over 75), CASTER_SPRINT forearm clearance -0.19, CASTMELEE gaits forearm clearance -0.01
  to -0.12.

The old ids stay in Staff.luau (CAST_H1, and TWO: CAST_S1 light, CAST_S2 heavy) so the game data and clips still agree; the
replacement design (S1 -> S2 -> S3 chain, SH heavy, Entry HEAVY = CAST_SH) is NOT applied.

## Design that is ready to resume (from the draft)

* Melee guard: right hand rear (u -0.5, welded), left hand slides along the shaft (`left_u`, new solver field). The wind-ups
  need both hands close together near the right shoulder (left_u 0.1 to 0.9); a fixed left_u of 1.8 is only reachable in the guard.
* Hand contact must be allowed to release at the finish of S1 (left hand free, re-grips in S2's anticipation): the solver
  already fades the left weight when the gap is unreachable.
* The right hand cannot slide along the shaft (the weapon is welded to it); the visible re-grip is the LEFT hand sliding.
  A right-hand slide needs a different Grip.Offset per attack, which the data model does not have.

## Sanity list (owner list) and rules A/B

Not completed. For the four shipped clips only: striking end leads (L1: the head rises and points at the aim, yes); hand path
arc believable (yes in the preview); elbows bend correctly (yes); staff never through the body (checker clearance +0.03 or
better); planted hold reads as a person holding a staff (yes in the preview). Rule A (striking-surface velocity alignment),
rule B (twist caps) and the grip-point-in-hand assertion were NOT added to clip_check.py; the wrist flex/dev/twist limits ARE
enforced in the solver through the new `wrist_limits` flag, but the owner's request to make the wrist a PRIMARY actuator (reverse
the minimise-swing objective) is NOT done.
