# Spear â€” iteration log

**Owner direction (2026-12-22, after trying the fixture in Studio; not started):** the thrust attack system needs an ENTIRE rework. Some positioning may be
kept; ask which before replacing a carry.

Read the rules and every owner verdict in `SWORD_ONEHAND.md`; `FIXTURE_HANDOFF.md` owns this pass contract.

| Pass | Commit | Change | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 00 | lead local commit pending | 11-stud two-hand stance carry family, new gait composition, diagonal back draw/sheathe draft | PENDING owner correction | Two unsuccessful clearance/roll correction rounds; stopped before promotion | Keyed long-shaft poses need a different support-hand/roll choice; carried shaft/forearm contact remains. |

Frozen draft: `assets/source/animation/history/spear/00_stance_draft/`.
All seven stance IDs are present. Idle 2.0 s; walk/lock-on 1.2 s; run 0.666667 s; sprint 0.533333 s;
draw 0.833333 s; sheathe 0.966667 s (30 Hz rounding). Draw swap 0.20 s, sheathe swap 0.70 s.
Rear hand root-local Y -2.6; front hand Y -0.3, fixed 2.3-stud spacing. No attacks keyed.

## Measurements and review stop

- Carries: shaft clearance -0.06118 at LeftForearm, hilt +0.08896 minimum, elevation <=60.07 deg,
  reach <=1.59063 studs, arm steps <=6.80 deg/frame, weapon turns <=0.119 deg/frame.
- Composed gait head tilt reaches 15.82 deg; forward facing error 28.00 deg. This also misses the level/forward head bar.
- Actual gait composed with walk-to-run/run-to-sprint carry blends: clearance -0.06422 at LeftForearm.
- Visible draw: -0.41835 at RightUpperArm at 0.666667 s; visible sheathe: -0.34313 at torso at 0.433333 s.
  Holstered windows use actual LowerTorso part centre and content seat; held windows use real hand FK.
- Raw all-frame rig_diag draw/sheathe: clearance -0.62964/-0.59566; hilt -0.58309/-0.55467;
  elevation 78.70/78.22 deg; reach 1.84022; arm steps 62.68/50.91 deg/frame; turns 44.01/40.45 deg/frame.
  Raw empty-hand geometry includes an invisible weapon inferred from the arm; visible-held failures above remain real.
- clip_check flags wrist deviation (carry47â€“61 deg; holster134 deg), left forearm, holster twist and grip gaps;
  full-body idle triggers the older upper-body stance-mask expectation. All failures remain in diagnostics.json.
- The prior carry correction had lower wrist deviation (39â€“43 deg) and the same residual forearm contact.
  Prior numeric measurements are retained in pass.json; its scratch XML was overwritten, so no prior XML hash is claimed.
- Preview/gait geometry is draft, not owner-approved; production animations and shared content are untouched.

## Previews

- C:/Dev/branch/fixture-rig-spear/docs/design/combat_motion/previews/motion/spear_stances_draft.mp4
- C:/Dev/branch/fixture-rig-spear/docs/design/combat_motion/previews/motion/spear_stances_draft_slow2x.mp4
- C:/Dev/branch/fixture-rig-spear/docs/design/combat_motion/previews/motion/spear_draw_sheathe_draft.mp4
- C:/Dev/branch/fixture-rig-spear/docs/design/combat_motion/previews/motion/spear_draw_sheathe_draft_slow2x.mp4

Matching GIFs and chronological motion sheet are beside the MP4s and archived.

## Next correction recommendation

Restore the prior edge roll, adjust the support-hand seat/elbow direction to clear the shaft, then author a
slower back-seat hand/weapon arc with deliberate intermediate rolls and no anchor snap. Verify seat transform
against the actual LowerTorso part-centre offset (0.2 stud above the rig joint). Owner authorization is required
before the third correction; no attack work until stance approval.

## Leftovers

Keep old production spear clips and the frozen draft archive until owner Studio/visual testing accepts a replacement.
Disposable `build/spear` can be removed after evidence is retained; no old production asset was deleted.


## Pass 01 — 2026-10-12 — Combined original-checkout shoulder review

| Pass | Commit | Change | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 01 | lead local commit pending | Reachable high fixed spear seat; 2-second over-shoulder lifecycle; gradual offhand join; actual-joint continuity | PENDING combined Studio owner review; bars FAIL | Owner requires all three draw/sheathe paths OVER THE SHOULDER, without unnatural behind-back bending, in original checkout | Comfortable endpoint candidates do not prove the intervening empty-hand path; raise in front before reaching back. |

Prior failed-round count **2 remains recorded**; this resume used exactly one further owner-authorized pass.
No attacks authored, no shared files or runtime edited by the spear worker. Lead owns installation/combined tests.

High palm at swap: (1.65,2.55,0.45). Holster LowerTorso part-local position
(1.260057707,3.909769171,2.493297614), rotation(57.592260013,-29.626547199,9.935175219).
Draw/sheathe clips2.0 seconds; swap draw0.60/sheathe1.40. Fixed weapon grips retained (rightY-2.6,leftY-0.3),
11-stud content unchanged. Carry pose/axis family retained; a preflighted edge roll aligns the lifecycle endpoint.

Preflight seat had reachable candidate: elevation69.84deg, palm reach1.11551studs, wristflex30.81/dev-3.72deg,
clearance+0.00219. But actual DP path selected a worse intermediate anatomical branch. Both arm continuity
networks were feasible: largest local step25.000013deg (XML rounding); maxweaponturn15.90deg.

Actual failures (not waived): raw shaft/hilt-.40432/-.38134studs; visible seated spear-.50869 against
RightUpperArm at draw0.433333s / sheathe1.56667s; visible held spear-.10401 RightForearm at draw1.23333s.
Upper-arm elevation156.55deg at draw0.333333s; held-only118.80deg. Rest palm reaches1.84023studs.
The bad draw frame targets rightpalm(1.60380493,1.76222011,.31141480); weapon axis
(-.32694614,-.38122397,.86473956), while the actual weapon is still holstered. That interpolated proxy orientation
pulls the reaching arm into the unnatural fold; the arm is visible, so pre-swap status does not excuse it.

Right fixed-palm error at both swap frames0.000000508stud; maximumall-frame error.02050stud at the malformed
reach. Left targeterror.36596stud at1.03333s while ungripped; no support-hand contact claim during that interval.
Carries still miss forearm clearance-.06118; composed gait/blend-.06179; composed head tilt15.82deg and
facing28.00deg remain. clip_check also reports wristflex86/dev150, twist116, shoulder166, free-offhand gap5.31,
raw invisible weaponfloor-6.61, idle19.9deg and older full-body idle mask expectations. Detailed reports retained.

Source setup exactly matches current keys; source/blend/setup/content and every clip/media SHA256 are archived
in `assets/source/animation/history/spear/01_combined_shoulder/pass.json`. Saved current class blend exists.
Pythoncompile/targetedStyLua pass. Lead runs combinedtests/index/worklog/status.

Viewed own chronological actual GIF front/side/rear and closeups. Reaching arm still folds before reaching the
seat and after release; this pass is **not claimed natural or accepted**. Next authorized correction must lift
UP IN FRONT of the shoulder, then arc back; reverse via that front/high point after release. Unheld wrist keys
can stay comfortable because the real weapon remains seated. Preflight free-offhand wrist targets too.

Previews (absolute original-checkout paths):
- C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/spear_combined_shoulder_stances.mp4
- C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/spear_combined_shoulder_stances_slow2x.mp4
- C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/spear_combined_shoulder_draw_sheathe.mp4
- C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/spear_combined_shoulder_draw_sheathe_slow2x.mp4
Matching GIFs, closeupPNG and chronological motion sheet are present and archived.

Cleanup: keep prior draft00, this archive01, production solver-era clips and current classblend until Studio
acceptance. Scratch build/spear_shoulder_combined can be removed after retained evidence suffices. No deletion.
