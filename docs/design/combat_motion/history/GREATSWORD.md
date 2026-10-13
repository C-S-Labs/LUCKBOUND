# Greatsword — iteration log

Rules: follow [SWORD_ONEHAND.md](SWORD_ONEHAND.md), [FIXTURE_HANDOFF.md](../FIXTURE_HANDOFF.md) and
[GREATSWORD_FRAME_STUDY.md](../GREATSWORD_FRAME_STUDY.md). Rig keys only; keep fixed two-hand seats,
shoulder direction across carries, actual gait phase, head level, anatomical reaches and per-frame clearance.

## Passes

| Pass | Commit | Change | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 00 | lead local commit pending | Seven stance drafts, retained 8.2-stud dimensions, right-shoulder family, diagonal back seat, actual gait/transition and visible swap previews | NEEDS CORRECTION | Owner: blade clips through shoulder; edge should rest against shoulder, rotation slightly turned (GIF + screenshot) | Smooth carries alone do not certify guard clearance or holster arm anatomy |

| 01 | lead local commit pending | Projected-down sharpened edge, raised/forward-offset grip, softer sway, gait-preserving LockOn mask; no attacks | PENDING owner; NOT install-ready; two-failed stop | Owner shoulder target remains unfulfilled: exact blade OBB intersects shoulder | Correct edge roll does not establish shoulder contact or gait roll |

| 02 | original checkout; lead commit pending | High back-diagonal seat, shoulder arc and blade-edge contact adjustment; lifecycle arm-continuity opt-in | FAILED current pass; pending owner/Claude | Owner demands natural OVER THE SHOULDER, no behind-back bending; finish current iteration then hand off Claude | Reachable endpoints do not make the whole fixed wrist route natural; continuity fallback is failure |

## Pass 00 — 2026-10-11

Stance set only; no attack keys. First draft plus one draw/sheathe correction; lead froze all workers after the
spear hit its two-failed-correction gate. Further keying awaits owner direction. Original production clips stay.

Carry lengths: Idle/LockOn 2.0 s; Walk 1.2 s; Run baked 0.666667 s (authored 0.68); Sprint baked 0.533333 s
(authored 0.53). Draw baked 1.06667 s (authored 1.05); sheathe 1.1 s. Fixed TWO grip unchanged: right localY
0.35, left -0.75. Draw swap 0.30 s, sheathe swap 0.75 s, DrawSeconds 1.05. Holster LowerTorso root-local
Position (1.55768261, 0.55768261, 0.77970918), Rotation (33.85288788,-21.51455276,-36.20178217).
New class blend owns seven STANCE_HEAVY_* actions. Core model bounds support longer variants, which still
need their own clearance validation; no longer-variant acceptance is claimed.

Previews compose V3 gait from left-strike phases Walk .195 / Run .375 / Sprint .412; 0.35 s crossfades are a
preview illustration, not a replacement for Studio's live blend check. Draw/sheathe previews show the actual
seat before/after the swap rather than a weapon attached to an empty hand. The standard preview omits the
runtime neck counter-lean; Studio remains required for final head behavior. The back seat stays in the same
blade-direction family as the carry to avoid a near-opposite blade turn.

### Measured raw rig_diag / reach results

| Clip | Frames | Seconds | Arm step deg | Elevation deg | Reach R/L studs | Blade turn deg | Blade / hilt clearance studs |
|---|---:|---:|---:|---:|---:|---:|---:|
| STANCE_HEAVY_EQUIP | 33 | 1.066670 | 56.51 | 149.07 | 1.840/1.809 | 29.28 | -1.481/-1.481 |
| STANCE_HEAVY_IDLE | 61 | 2.000000 | 0.14 | 34.87 | 1.174/1.486 | 0.08 | -1.082/-1.082 |
| STANCE_HEAVY_LOCKON | 61 | 2.000000 | 0.14 | 34.87 | 1.174/1.486 | 0.08 | -1.082/-1.082 |
| STANCE_HEAVY_RUN | 21 | 0.666667 | 4.71 | 34.56 | 1.139/1.485 | 0.09 | -1.137/-1.137 |
| STANCE_HEAVY_SPRINT | 17 | 0.533333 | 5.21 | 35.12 | 1.109/1.458 | 0.09 | -1.153/-1.153 |
| STANCE_HEAVY_UNEQUIP | 34 | 1.100000 | 146.47 | 70.72 | 1.840/1.833 | 29.88 | -1.271/-1.271 |
| STANCE_HEAVY_WALK | 37 | 1.200000 | 2.30 | 34.60 | 1.164/1.520 | 0.06 | -1.106/-1.106 |

The guard's 2.2 x 0.55 cross section is conservatively circumscribed by a 1.134-stud radius; this overstates
flat-guard interference but does not waive negative clearance. clip_check also reports actual conservative
shaft/forearm overlaps, excessive wrist deviations and draw/sheathe twist. These remain unresolved.
Draw arm step/elevation/reach fail; sheathe arm step/reach fail. Carries pass arm-step/elevation/reach and every
blade turn stays below 45 degrees. `clip_check` reports 0/7 passing; all full results are archived.
Idle's full body is intentional to plant staggered feet; LockOn's full mask inherited from idle remains an issue
for the next pass (should retain gait legs). Empty-hand floor and off-hand seat-gap checks during holstered windows
are checker limitations; visible geometry is measured separately. No such exception explains the held-frame misses.

### Actual visible path and blend clearance

- STANCE_HEAVY_EQUIP: blade/hilt -1.481/-1.481 studs, turn 28.76 degrees; worst at [0.933333, 'RightUpperArm'].
- STANCE_HEAVY_UNEQUIP: blade/hilt -1.271/-1.271 studs, turn 29.88 degrees; worst at [0.233333, 'RightUpperArm'].
- HEAVY_CARRY_TRANSITIONS: blade/hilt -1.153/-1.153 studs, turn 13.45 degrees; worst at [3.8333333333333335, 'torso'].

### Preview MP4s

- [greatsword_stance_draft](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_stance_draft.mp4)
- [greatsword_draw_sheathe_draft](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_draw_sheathe_draft.mp4)
- [greatsword_draw_sheathe_draft_slow2x](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_draw_sheathe_draft_slow2x.mp4)
- [greatsword_gait_transitions_draft](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_gait_transitions_draft.mp4)
- [greatsword_gait_transitions_draft_slow2x](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_gait_transitions_draft_slow2x.mp4)

Matching GIFs and all five verified MP4s are archived with seven baked XML clips, key snapshot, raw/visible
JSON evidence, rig_diag / clip_check logs and the preview-composition script under
`assets/source/animation/history/greatsword/00_stance_draft/`. GIF frame samples were reviewed in
`current_preview_review.png`. Initial relative MP4 encoder printed success but produced no named MP4;
read-only launcher/location checks found no outside output. Re-encoding used absolute own-tree destinations.

### Validation / cleanup

Python syntax, class StyLua twice/check and diff whitespace pass. Required rig_diag modes ran on all seven
clips; numeric failures are above. Lead owns shared tests and integration. No Git lifecycle action by worker.
Keep solver-era production STANCE_HEAVY_* clips and source until corrected rig clips pass owner Studio/CI.
Keep this draft archive as verdict evidence; disposable `build/greatsword` and Blender `.blend1` generated backup
may be removed after the lead preserves useful evidence. No protected scene or runtime System was edited.


## Pass 01 — 2026-10-11 — shoulder review

Owner verdict for pass00: “great sword blade is clipping through the characters shoulder, and the blade edge
should be against the shoulder; the rotation of the great sword is slightly turned in the gif.” Screenshot and
matching baked frame1.37 were studied. One authorized pass changed common grip from (.45,1.65,-.75) to
(.55,2.03,-1), placed sharpened localX along projected world down, softened carry sway, and changed LockOn
to the carry mask so gait legs remain active. Idle midpoint is (.55,2.02,-1). Length8.2 and fixed TWO grip
seats remain unchanged. No content/seat/swap-time change: draw and sheathe inherit the changed carry endpoints.
Source and blend agree; this is an unsuccessful correction, preserved for owner review. Previous failed count1
plus this failed pass reaches two: **all further key edits frozen, no attacks, no promotion/install**.

### Raw required diagnostics

| Clip | Arm step deg | Elevation deg | Reach R/L studs | Blade turn deg | Blade/hilt clearance studs |
|---|---:|---:|---:|---:|---:|
| STANCE_HEAVY_EQUIP | 70.95 | 145.81 | 1.840/1.809 | 29.28 | -1.402/-1.402 |
| STANCE_HEAVY_IDLE | 0.11 | 54.62 | 1.403/1.608 | 0.06 | -0.699/-0.699 |
| STANCE_HEAVY_LOCKON | 0.11 | 54.62 | 1.403/1.608 | 0.06 | -0.710/-0.710 |
| STANCE_HEAVY_RUN | 2.40 | 54.00 | 1.400/1.636 | 0.07 | -0.722/-0.722 |
| STANCE_HEAVY_SPRINT | 3.29 | 53.88 | 1.394/1.630 | 0.08 | -0.740/-0.740 |
| STANCE_HEAVY_UNEQUIP | 59.49 | 148.75 | 1.840/1.833 | 29.88 | -1.465/-1.465 |
| STANCE_HEAVY_WALK | 1.56 | 54.24 | 1.407/1.640 | 0.10 | -0.703/-0.703 |

Carries pass arm-step25deg, elevation95deg and reach1.82; all blade turns pass45deg. Draw/sheathe fail
arm step, elevation and reach. Capsule blade/hilt clearance is negative on every clip: conservative broad
2.2stud guard radius overstates some overlaps, but exact blade geometry below proves real shoulder penetration.
Raw empty-hand inference during holstered windows is not visible geometry; visible swap paths also fail below.

### Exact blade versus actual right-shoulder OBB

15-axis separating-axis test: negative gap proves intersection. Lower-edge gap samples the actual sharpened
edge segment against the shoulder OBB; negative means embedded. This does not claim every weapon part clear.

| Clip | Shoulder SAT gap studs | Lower-edge gap studs | Projected-down edge error deg | Fixed offhand gap studs |
|---|---:|---:|---:|---:|
| STANCE_HEAVY_EQUIP | -0.501014 | -0.146741 | 85.643521 | 3.183928 |
| STANCE_HEAVY_IDLE | -0.150918 | -0.120002 | 0.077971 | 0.000003 |
| STANCE_HEAVY_LOCKON | -0.150918 | -0.120002 | 0.077971 | 0.000003 |
| STANCE_HEAVY_RUN | -0.172701 | -0.136529 | 0.048204 | 0.000003 |
| STANCE_HEAVY_SPRINT | -0.178566 | -0.139837 | 0.068589 | 0.000002 |
| STANCE_HEAVY_UNEQUIP | -0.578852 | -0.292252 | 75.061725 | 3.194377 |
| STANCE_HEAVY_WALK | -0.167122 | -0.133916 | 0.077160 | 0.000003 |

The edge roll is corrected in standalone carries (under0.078deg), but contact remains0.151–0.179studs inside
the actual shoulder. Close front/side/iso image shows the failure; no silhouette acceptance is claimed.

### Actual gait and blended carries

| Preview clip | Shoulder SAT gap studs | Lower-edge gap studs | Projected-down edge error deg | Offhand gap studs |
|---|---:|---:|---:|---:|
| HEAVY_RUN_GAIT | -0.172701 | -0.136529 | 13.757542 | 0.000003 |
| HEAVY_SPRINT_GAIT | -0.178566 | -0.139837 | 26.973805 | 0.000002 |
| HEAVY_WALK_GAIT | -0.167122 | -0.133916 | 9.922986 | 0.000003 |
| HEAVY_CARRY_TRANSITIONS | -0.178566 | -0.139837 | 26.973893 | 0.001941 |
| STANCE_HEAVY_LOCKON | -0.150918 | -0.120002 | 9.923015 | 0.000003 |

Actual gait introduces root pitch: projected-world-down angle reaches sprint27deg; this alone does not
establish an edge-on-shoulder violation because the body rotates too. Measured relative to UpperTorso down
(projected perpendicular to shaft): Walk1.570deg, Run2.090deg, Sprint2.607deg, blends2.607deg, LockOn2.074deg.
Direction family remains consistent. The real negative shoulder OBB and embedded lower-edge fail acceptance.
The0.35s blends are preview
illustrations; Studio live blending/head counter-lean still needs owner review.

### Actual visible swaps and conservative blend clearance

- STANCE_HEAVY_EQUIP: blade/hilt -1.402288/-1.402288studs; turn28.755deg; worst [0.833333, 'RightUpperArm'].
- STANCE_HEAVY_UNEQUIP: blade/hilt -1.410430/-1.410430studs; turn29.877deg; worst [0.166667, 'RightUpperArm'].
- HEAVY_CARRY_TRANSITIONS: blade/hilt -0.696084/-0.696084studs; turn13.446deg; worst [3.4, 'RightUpperArm'].

### clip_check failures — 0/7 pass

- STANCE_HEAVY_EQUIP: clear -0.32@32 (LeftForearm); fore -0.32@16; floor -0.69@0; edge 86deg; idle 3.9deg; wrist dev 161; twist 168; shoulder twist 166; twist step 83.
- STANCE_HEAVY_IDLE: clear -0.32@27 (LeftForearm); edge 33deg; wrist dev 50; stance drives LeftFoot, LeftLowerLeg, LeftUpperLeg, LowerTorso, RightFoot, RightLowerLeg, RightUpperLeg.
- STANCE_HEAVY_LOCKON: edge 33deg; wrist dev 50.
- STANCE_HEAVY_RUN: clear -0.32@19 (LeftForearm); edge 33deg; wrist dev 51.
- STANCE_HEAVY_SPRINT: clear -0.32@14 (LeftForearm); edge 33deg; wrist dev 51.
- STANCE_HEAVY_UNEQUIP: clear -0.24@26 (pelvis); fore -0.33@15; floor -0.69@33; lgap 3.19; edge 78deg; wrist dev 120; twist 109; shoulder twist 151; twist step 87.
- STANCE_HEAVY_WALK: clear -0.32@1 (LeftForearm); edge 33deg; wrist dev 52.

The33deg edge metric tests world-axis alignment rather than projection perpendicular to the sloped blade;
projected-down roll is separately measured, not waived. Wrist deviations50–52deg in carries remain failures.
Full-body idle intentionally plants feet; LockOn no longer drives legs. Empty-hand floor/offhand readings have
visibility limitations during holstered windows; held-frame arm/forearm/clearance misses remain real.
Old holster seat/times stay; changed endpoints leave draw step70.95/elevation145.81 and sheathe59.49/148.75,
reach up to1.840, visible clearance−1.402/−1.410. These cannot be accepted as old resolved results.

### Read-only next correction recommendation

Worst standalone Sprint at0.233333s: shoulder SAT−0.178566studs. Shallowest separating axis away from shoulder
is (−.478696,.824459,−.301857). At a frozen baked body, blade translation
(−.095053,+.163710,−.059939), magnitude.198566studs includes.02 clearance margin. This is a starting direction
for a future owner-authorized pass only. Moving the hand changes the shoulder pose; rebake and remeasure before
claiming clearance or edge contact. No new keys implement this recommendation.

### Review artifacts and consistency

- [greatsword_shoulder_pass01.mp4](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_pass01.mp4)
- [greatsword_shoulder_endpoints_pass01.mp4](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_endpoints_pass01.mp4)
- [greatsword_shoulder_endpoints_pass01_slow2x.mp4](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_endpoints_pass01_slow2x.mp4)
- [greatsword_shoulder_gait_pass01.mp4](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_gait_pass01.mp4)
- [greatsword_shoulder_gait_pass01_slow2x.mp4](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_gait_pass01_slow2x.mp4)
- [greatsword_shoulder_pass01_closeup.png](C:/Dev/branch/fixture-rig-greatsword/docs/design/combat_motion/previews/motion/greatsword_shoulder_pass01_closeup.png)

Three matching GIFs, all five MP4s, actual failed closeup, chronological GIF contact sheet, seven XML clips,
authored source snapshot, pre-build/baked setup, source hash, per-frame shoulder/composed evidence,
rig_diag/clip_check logs and recommendation are preserved in `greatsword/01_shoulder_review` with SHA256 manifest.
All MP4 output paths were absolute own-tree destinations. No relative cwd ambiguity or outside write this pass.
Current authored clips equal pre-build and baked setup clips; module SHA unchanged since before build.
The only full setup difference is the work-output path, recorded explicitly. Lead ran1555 tests, class Python,
content StyLua and diff checks; passed. Worker did not repeat broad testing, edit shared files or use Git lifecycle.

### Cleanup recommendation

Keep pass00 and pass01 evidence and existing production solver clips until owner Studio acceptance and final tests.
No production clips replaced or installed. After evidence is committed, disposable `build/greatsword_shoulder`
and Blender `.blend1` may be removed by lead; preserve archive verdicts and current source/blend. No protected
scene or runtime System changed.


## Pass 02 — 2026-10-12 — original-checkout combined shoulder draft

Owner latest direction: all changes in the ORIGINAL checkout; all three draw/sheathe OVER THE SHOULDER without
unnatural behind-back bending. Greatsword blade EDGE must rest against shoulder, not penetrate it. Owner then
requested finishing this current iteration and handing off to Claude; no additional refinements.
Prior failed count2 retained. This one authorized failed pass adds one; no reset, all keys now frozen.

Only class source/content/blend/history/media changed. Weapon length8.2 and TWO seats unchanged. Carry palm
(.46,2.22,-1), same blade family; small sway preserved, LockOn carries keep gait legs. High seat palm
(1.25,2.30,.65), shaft(-.75,-.55,.30), roll105deg places blade diagonally across back rather than chiefly depth.
Holster part UpperTorso; source/content position and rotation recorded in archived holster.json. Draw/sheathe
baked1.6s, actual sampled swap times.4/1.2s. arm_continuity=True ONLY on EQUIP/UNEQUIP.

Read-only preflight high-seat candidate: elevation94.483deg, wrist8.951/2.497, reach-to-wrist.734, pronation1.543,
shoulder twist-74.945. Complete route best-cost candidate elevations107.919/111.542 already missed95deg;9/11
samples had no candidate satisfying every anatomy constraint. Preflight reach was wrist distance; required
palm reach is separately measured below. Endpoints do not certify full interpolation/continuity.

### Actual raw diagnostics

| Clip | Seconds | Arm step deg | Elevation deg | Palm reach R/L studs | Matrix turn deg | Blade/hilt capsule clearance studs |
|---|---:|---:|---:|---:|---:|---:|
| STANCE_HEAVY_EQUIP | 1.600000 | 43.725 | 151.440 | 1.840229/1.803642 | 18.867 | -1.046707/-1.046707 |
| STANCE_HEAVY_IDLE | 2.000000 | 0.115 | 65.587 | 1.483776/1.535767 | 0.088 | -0.781690/-0.781690 |
| STANCE_HEAVY_LOCKON | 2.000000 | 0.115 | 65.587 | 1.483776/1.535767 | 0.088 | -0.793504/-0.793504 |
| STANCE_HEAVY_RUN | 0.666667 | 1.877 | 64.685 | 1.477234/1.561707 | 0.080 | -0.810742/-0.810742 |
| STANCE_HEAVY_SPRINT | 0.533333 | 2.617 | 64.581 | 1.471878/1.556075 | 0.092 | -0.830194/-0.830194 |
| STANCE_HEAVY_UNEQUIP | 1.600000 | 43.725 | 151.440 | 1.840229/1.803275 | 18.867 | -1.046703/-1.046703 |
| STANCE_HEAVY_WALK | 1.200000 | 1.418 | 65.573 | 1.483942/1.565623 | 0.128 | -0.791111/-0.791111 |

Lifecycle continuity graph disconnected under25deg: Right minimum peak32.459866 both; Left25.264913 draw,
25.422076 sheathe. Diagnostic fallback exported draft evidence, not a passing continuity result. Actual right-arm
elevation151.440 at draw.2s/sheathe1.4s (empty-hand reach/return while holstered); natural reach is still unfulfilled.
Carries pass step/elevation/reach. All negative capsule clearances remain reported; exact geometry below proves
real guard and blade collisions, so conservative proxies cannot dismiss them.

### Actual shoulder geometry and guard collision

| Clip | Blade/shoulder SAT studs | Lower-edge gap studs | Edge projected-world-down error deg |
|---|---:|---:|---:|
| STANCE_HEAVY_EQUIP | -0.207047 | -0.145693 | 83.698 |
| STANCE_HEAVY_IDLE | 0.014730 | 0.038676 | 0.080 |
| STANCE_HEAVY_LOCKON | 0.014730 | 0.038676 | 0.080 |
| STANCE_HEAVY_RUN | -0.000530 | 0.021863 | 0.065 |
| STANCE_HEAVY_SPRINT | -0.000649 | 0.021947 | 0.083 |
| STANCE_HEAVY_UNEQUIP | -0.201851 | -0.144113 | 83.698 |
| STANCE_HEAVY_WALK | -0.000908 | 0.021401 | 0.094 |

Idle/LockOn blade now nearly rests against shoulder (+.014730SAT, edge+.038676); Walk/Run/Sprint retain tiny
strict negative SAT (-.000908/-.000530/-.000649). Edge roll preserved, no big floating gap. Exact Guard OBB
still intersects RightUpperArm by.674–.685studs in carries. This is a real collision, not broad-capsule inflation.
Current carry wrist deviation46–47deg still exceeds32. No grip changes or clearance waivers.

### Actual visible swaps

- STANCE_HEAVY_EQUIP: blade/hilt capsule -0.894783/-0.894783; matrix turn179.721279deg; worst[0.366667, 'RightUpperArm'].
- STANCE_HEAVY_UNEQUIP: blade/hilt capsule -0.895469/-0.895469; matrix turn179.940846deg; worst[1.23333, 'RightUpperArm'].
- HEAVY_CARRY_TRANSITIONS: blade/hilt capsule -0.772960/-0.772960; matrix turn13.446313deg; worst[0.5666666666666667, 'head'].
- STANCE_HEAVY_EQUIP exact visible OBB minima: Handle -0.339650@0.366667 RightLowerArm holstered=True; Guard -0.691102@1.36667 RightUpperArm holstered=False; Blade -0.207047@0.666667 RightUpperArm holstered=False. Sampled swap0.4: fixed palm/seat gap0.040000studs.
- STANCE_HEAVY_UNEQUIP exact visible OBB minima: Handle -0.338937@1.23333 RightLowerArm holstered=True; Guard -0.685426@0.133333 RightUpperArm holstered=False; Blade -0.201851@0.233333 RightUpperArm holstered=False. Sampled swap1.2: fixed palm/seat gap0.040000studs.

Swap contact mismatch.04stud is NOT accepted: holster_key computed against rest root, but body helper's hip_t
remainsY=-.04 at swaps. Future authorized correction must align keyed body/seat in world space; no fix applied
in this frozen pass. Visible179deg matrix-turn reports a symmetric half-roll when converting held to holstered
seat (geometry is half-turn symmetric); raw held turns remain under19deg. All real visible blade/guard collisions
above remain failures. Raw held checker inference during invisible hand windows is separately limited.

### Strict clip_check — 0/7 pass

- STANCE_HEAVY_EQUIP: clear -0.49@6 (LeftShin); floor -3.21@5; edge 87deg; wrist dev 46; shoulder twist 119; twist step 134.
- STANCE_HEAVY_IDLE: clear -0.32@3 (LeftForearm); edge 33deg; wrist dev 46; stance drives LeftFoot, LeftLowerLeg, LeftUpperLeg, LowerTorso, RightFoot, RightLowerLeg, RightUpperLeg.
- STANCE_HEAVY_LOCKON: edge 33deg; wrist dev 46.
- STANCE_HEAVY_RUN: clear -0.32@17 (LeftForearm); edge 33deg; wrist dev 47.
- STANCE_HEAVY_SPRINT: clear -0.32@7 (LeftForearm); edge 33deg; wrist dev 46.
- STANCE_HEAVY_UNEQUIP: clear -0.49@42 (LeftShin); floor -3.21@43; lgap 4.91; edge 87deg; wrist dev 47; twist 163; shoulder twist 119; twist step 134.
- STANCE_HEAVY_WALK: clear -0.32@25 (LeftForearm); edge 33deg; wrist dev 47.

### Actual motion inspection and delivery

Worker viewed chronological front/side/rear contact filmstrip and16 sampled frames of actual lifecycle GIF.
Visual verdict: high hilt and outward arc are present, but reaching/return arm still folds sharply around the
shoulder/back; guard embeds into arm. Natural OVER THE SHOULDER goal remains unfulfilled. No success claimed.
Chronological closeup and actual carry edge contact image are preserved with clips.

- [greatsword_shoulder_pass02.mp4](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_pass02.mp4)
- [greatsword_shoulder_endpoints_pass02.mp4](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_endpoints_pass02.mp4)
- [greatsword_shoulder_endpoints_pass02_slow2x.mp4](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_endpoints_pass02_slow2x.mp4)
- [greatsword_shoulder_gait_pass02.mp4](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_gait_pass02.mp4)
- [greatsword_shoulder_gait_pass02_slow2x.mp4](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_gait_pass02_slow2x.mp4)
- [greatsword_shoulder_contact_pass02.png](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_contact_pass02.png)
- [greatsword_shoulder_carry_contact_pass02.png](C:/Dev/luckbound/.claude/worktrees/luckbound-combat-weapon-foundation-b80071/docs/design/combat_motion/previews/motion/greatsword_shoulder_carry_contact_pass02.png)

Matching GIFs and all seven XMLs archived under greatsword/02_combined_shoulder with source/content snapshots,
consumed setup, source consistency, complete diagnostics/preflight evidence and SHA256 manifest. Pre-build,
current-source and consumed clips match; module SHA unchanged. All review outputs use absolute original-tree
paths; normal token needed for Blender and rendering Temp access. Export scratch-only install SameFileError
occurred after seven outputs; no production assets written by worker. Lead owns draft installation, combined
checks/index/handoff/commit. No Git lifecycle, shared tools/runtime/tests or other class changes by worker.

### Cleanup recommendation

Keep prior00/01/02 archives and old production until Studio/owner acceptance. Scratch
build/greatsword_shoulder_combined and generated .blend1 are disposable only after useful evidence is committed.
No automatic removal. Next Claude pass should address actual guard collision, hip-offset seat mismatch and
empty-hand reach/return rotation branch before another bake; do not reset prior failed count.
