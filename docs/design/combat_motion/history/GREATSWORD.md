# Greatsword — iteration log

**Owner direction (2026-12-22, after trying the fixture in Studio; not started):** KEEP how the weapon is held (the held position, `STANCE_HEAVY_*`; which
of idle, walk and lock-on is not yet specified). Everything else may be majorly reworked, attacks included.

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


## Attack initial 01 — 2026-10-13 — TWO lights diagnostic baseline

Owner authorized first attack gate only: L1–L3. Study links1–3 retained (slam→right-to-left sweep→slam),
fourth360deg spin-slam omitted because it repeats the slam and TWO count is3. Reviewed stance dictionaries,
weapon content, production blend and all14 stance XMLs protected unchanged. Draft blend lives in
build/greatsword_attacks/greatsword_lights.blend. Source uses the accepted LEFT=-.15, not stale grip-table-.75.
Source chain_start and chain_from read predecessor1.1/1.2 authored seconds; every single clip recovers to idle.
Initial bake is a failed baseline, not a correction round. Attack correction count0; prior stance fail history retained.

### Initial baked metrics

| Clip | Baked seconds | Arm step deg | Elevation deg | Reach R/L studs | Offhand gap studs | Weapon turn deg | True head OBB studs | Head tilt deg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| STANCE_ATK_HEAVY_L1 | 1.811930 | 90.754 | 108.688 | 1.758335/1.659481 | 0.066380 | 32.100 | -0.318764 | 3.181 |
| STANCE_ATK_HEAVY_L2 | 1.905650 | 45.129 | 103.315 | 1.680854/1.685211 | 0.063919 | 32.274 | -0.251779 | 16.065 |
| STANCE_ATK_HEAVY_L3 | 1.593250 | 90.593 | 103.784 | 1.756494/1.668276 | 0.299720 | 39.781 | -0.334021 | 13.753 |

All blade turns and reaches pass; untwisted thigh yaw<.000001deg. All arm-step/elevation/offhand-contact,
actual true-head clearance and level-head bars fail. Full exact part OBB intersections and capsule results
in metrics.json. Headbox is actual1x1x1, not the undersized primitive. Initial motion was personally inspected
in full long-blade GIF frame samples and close front/side contact sheet: heavy lunge/hold reads, but head tilt,
head-crossing weapon path and arm branches remain clearly unacceptable.

### Timing and joins

Candidate front-axis contact samples: L1 .536869, L2 .501488, L3 .331928s. Tip-speed peaks .503315/.501488/.331928.
Contact-to-contact including proposed actual transition times: L1→L2 .995547s (snappy study target.872–.956),
L2→L3 .955089s (study~.937). L2 long strike segment includes follow-through, not just damage window.
These are sampled path candidates; no enemy-hit acceptance claimed. Draft moveset_proposal.json supplies
ClipSeconds, suggested windows/combos/steps/delivery values for lead integration ONLY; current content untouched.

Exporter resamples source59/62/52frames into55/58/49baked nodes. Chain must compare at authored_t/1.067,
NOT source frame index. Correct interpolated playback joins: L2 max2.930622deg/.003022stud translation;
L3 max10.681353deg/.002007stud. Original metrics.json source-index _joins are retained ONLY as superseded
measurement evidence; joins_playback_time.json is authoritative for playback comparisons. Full-body/feet
entry/end includes protected idle explicitly: L1 entry8.507805deg/end10.354358deg, endL2 8.785872/endL3 10.477527.
Exact source/body/feet keys do not certify exact baked joins. Lead froze rekey/rebake and dispatched shared
join diagnosis; no stance/XML edits or speculative correction. Initial wrists/pronation also fail (export.log).

clip_check CLI requires explicit --idle for new HEAVY prefix; raw default metadata still uses provisional
moveset windows and grip-table offhand-.75, reports false.6stud seat mismatch and missing local transition
reference. Those are checker limitations; custom measured offhand gaps above use actual accepted-.15 and
remain failures. 0/3 raw checker pass; full logs preserved. Lead owns shared naming/metadata/data/tool integration.

### Review and cleanup

Initial labelled GIF, MP4, slow2x and contact sheet: greatsword_2h_lights_initial01.* under previews/motion.
Archive03_two_lights_initial preserves all3XMLs, authored source, draft blend, consumed setup, protected hashes,
anchors, raw diagnostics, exact geometry/head/joins/cadence samples and preview scripts. No production installation.
Keep reviewed stances and initial baseline evidence through owner acceptance. Scratch is disposable only after
archive and useful reports are committed; no deletions. Next step awaits lead join-tool handoff, then at most
scoped correction rounds before first-set owner gate; no further attack sets authorized.


## TWO lights correction1 — 2026-10-13 — failed physical pass

No production installation. Original reviewed stance content/assets/blend unchanged. Initial baseline archive03 remains retained. Correction count1 failed; second round requires lead authorization. Source tools/rig_clips/greatsword.py attacks only; draft build/greatsword_attacks/correction1/greatsword_lights.blend. All three consumed setups and baked XMLs preserved. Exact join and arm_continuity opt-in only on new attacks. No tool changes by this worker.

Study first3 of4 lights preserved; fourth spin-slam omitted. Edge-led downward strokes retain long8.2 blade, ~24.9deg downward terminal axis versus reference40–60deg; flatter floor-safe finishing axis with deep lunge. This is not anatomy acceptance. Sharpened localX edge versus projected actual cutting-point travel measured by existing clip_check over complete fast-contact windows L1 .405–.565,L2 .405–.590,L3 .265–.405: mean/max8.236/11.978,8.907/15.658,18.611/25.394deg, pass30/45 thresholds. Windows include peak speeds, no favorable-angle trimming. Full checker failures retained in failure_details.json including stale content azimuth/reference warnings.

All6 entry/end/chain fullbody+feet exact joins: translation0, normalized rotation <=.00010824deg, raw serialized matrix difference1–2e-6. Raw unnormalized trace angles~.05–.067deg are nonorthogonal XML decimal-rounding artifacts, not actual animation discontinuity. Chain timestamps predecessor31/30 and35/30 authored, exported /1.067. Exact joins do not guarantee their neighboring frames pass.

| Clip | Seconds | Arm step | Weapon turn | Elevation | Reach R/L | Offhand gap | True head SAT | Head tilt |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|STANCE_ATK_HEAVY_L1|1.843170|24.772150|33.168006|98.070704|1.648815/1.683531|0.481720|-0.003506|0.524956|
|STANCE_ATK_HEAVY_L2|1.936890|62.089154|51.674789|126.259191|1.671834/1.753737|0.085492|-0.059178|0.524956|
|STANCE_ATK_HEAVY_L3|1.593250|33.743127|37.016659|102.671446|1.747689/1.748254|0.208841|-0.003506|0.524956|

All reaches<=1.82 and leg yaw<=.0000231deg pass. Initial before: step90.754/45.129/90.593; gap.06638/.06392/.2997; head−.318764/−.251779/−.334021; tilt3.181/16.065/13.753. Correction1 L1 continuity/headcounter improves, but new wrist clamps worsen contact.

Worst gap mechanical diagnosis, exact chosen solved hand orientation: L1frame12/.374883 Right targetwrist2.051479 >mechanicalmax1.569759, right palm error.481719, Lefttarget1.335120 and error<1e-6. L2frame25/.781006 Lefttarget1.655252 and gap.085493. L3frame2/.0624805 Lefttarget1.778600 and gap.208841. Mechanical max derives actual offset vector plus fully extended forearm. Shoulder-to-palm1.82 is necessary, insufficient. Bring hands nearer/adjust torso instead of changing grip/arm lengths.
L2step62.089frame1/.0312402: LeftUpperArm62.089/LeftLowerArm56.874 hard endpoint-to-next solver branch. L3step33.743frame9/.281162 LeftLowerArm. L1step24.772frame12/.374883 passes. L2weaponturn51.675frame5/.156201 fails. L2Rightgraph fallback minimum25.389; L3Leftgraph fallback minimum27.584; L1bothfeasible. Feasible graphs still fail anatomy.

Inherited protected idle: Rightwristdev66.7739deg, flex39.38595, forearm53.00996, shoulder32.73774; Leftdev18.61965,flex28.76832,forearm6.32217,shoulder56.64298. New interior maxima and exacttimes in failure_details.json. L1Rightdev179.944frame11/.343643, forearm175.129frame17/.531084,flex74.443frame4/.124961; L2Leftdev137/shoulder174 and L3Rightshoulder141/new wristbranch remain real new failures, not inherited.
Protected idle/head-return OBB−.003506 and leveltilt.524956 retained; L2NEWhead−.059178frame45/1.40581, needs correction. Headcounterrotation is effectively level between protected endpoint holds.

Actual part OBB collisions (not conservative capsule-only): L1Handle−.770827 RightLowerArm .499844, real handle through forearm beyond hand seat; L2Handle−.827715 UpperTorso .437363, Guard−.733672/Blade−.420033 LeftUpperArm .718525; L3Handle−.735643 LeftLowerArm and Guard−.797001/Blade−.553040 LeftUpperArm .0624805. These are unacceptable. Protected baseline Guard−.312081/Blade−.061859 RightLowerArm0 remains separate. SAT negatives prove intersection; positive values are separating-axis lower bounds, not Euclidean clearance. Raw conservative blade/hilt scores retained separately in metrics.json; no blanketwaiver.

Personally viewed chronological actual GIF frames and detailed front/side contact sheets: heavy downstroke and lunge read, edge-first stroke pass; cramped winding arms, L2wrap, L3lift collide visibly. Full longblade framing retained. Distinct greatsword_2h_lights_correction01.gif/.mp4/_slow2x.mp4/_contact.png in docs/design/combat_motion/previews/motion. Initial media retained.

Contact path candidates .499844/.499844/.343643; peak tip times .468604/.499844/.343643. Chain cadence1.033333/1.067+.499844−.499844=.968447s L1→L2 vs study.872–.956;1.166667/1.067+.343643−.499844=.937209 L2→L3 vs~.937. L1→L2 slightly slow; measured candidates, no enemy contact acceptance claimed. Baked ClipSeconds1.843174/1.936895/1.593253. Final moveset proposal must await second correction/owner acceptance. No shared content edited.

Cleanup: preserve archive03 baseline, archive04 failed round1, reviewed production blend/XML/stances, initial+round1 previews until owner review and tests prove replacement safe. Scratch can be removed later only after useful sources/evidence committed; nothing deleted. Lead owns shared docs/index/test/data/install/commit. Worker remains frozen until lead direction.


## TWO lights correction2 — 2026-10-14 — strict export failed; owner stop

Correction2 was the final authorized physical correction. STOP: tools/arm_model.py strict opt-in guard refused L1 Right anchored continuity. Literal arm anchor frames[0,59], minimum peak36.017491deg >25deg/frame. Export session48147 exited1. No attack XMLs produced; L2/L3 arm solver never reached. No guards disabled, no retries, no source edits after failed export, no third physical correction. Attack failed count2; initial baseline remains separate from corrections. Parent owns owner review decision.

The guard addresses prior real wrist clamping and hardjoin neighbor discontinuities: source legal per-frame wrist rolls alone cannot certify a connected feasible path. Final preflight explicitly used actual hand orientations for roll candidates and exact elbow mechanical bounds (max1.569759stud), not shoulder-to-palm1.82 alone. Source all3 clips had at least one reachable wrist candidate everyframe. Source weapon turn maxima43.525810/44.823832/43.825999deg. Authored true-head OBB minima+.030164/+.029661/+.028425 studs are only unrolled source geometry, not actual solved-roll proof or robust free-roll clearance. No claim they pass final geometry. Blend built; Blender action dumps preserved; arm retarget/export aborted before producing usable clips.

Source changes only L1-L3 attack functions: nearer L1 loaded right palm/body following coil; nearer terminal grips retaining weighted deep-lunge edge-led downstroke; safer outer-front L2 wrap and common forward/right recovery; lower outside-left L3 lift with forward trunk follow, protected pose joins unchanged. L2 recovery offhand slides from accepted−.15 after authored1.166667 to+.10 at1.3–1.75, returns−.15 by1.906667; full Handle range−.9..+.9. Both palms remain source-held, but .25stud hand separation needs visual inspection of final solved fists and is NOT accepted anatomy. No attack slide in reviewed stances/content. L2 wrap shaft orientation flattened to an outer front arc, less behind-body sweep than reference270deg; this source accommodation is also subject to owner review.

Source uses exact_join=True and arm_continuity=True, no strict-guard bypass. Chains remain L1 predecessor31/30 and L2 predecessor35/30 authored, selected exact retained keys. Re-export timings intended /1.067; no final baked ClipSeconds/Timeline/Combo/Step/Delivery proposal because this set cannot be installed. Reviewed blade8.2 retained. No production asset installation, stance refinement, shared content/test/index/tool/runtime edits by worker, Git commit/push/PR/publish.

All16 protected hashes unchanged: weapon content, production blend,14 production stanceXMLs. All14 stance source dictionaries equal captured reviewed baseline; attack-only source hash matches consumed setup. Archive manifest records exact source/blend/consumed data/dumps/build+export logs/preflight scripts/results. Do not confuse native Blender IK action dumps with post-guard usable animation clips.

Fresh actual baked correction2 GIF/MP4/slow2x/contactsheet could not be produced: strict guard produced no XMLs. Creating them through a disabled guard or substitute export would conceal the failure. Latest real exported preview is explicitly FAILED correction1: docs/design/combat_motion/previews/motion/greatsword_2h_lights_correction01.gif/.mp4/_slow2x.mp4/_contact.png, personally inspected and archived04. Initial baseline media and all raw measurements retained03. Correction1 measurable misses remain outstanding: offhand gaps.481720/.085492/.208841, armsteps24.772/62.089/33.743, blade/head/body collision/anatomy misses in archive04 REVIEW/failure_details; correction2 has no baked numbers to assert improvement. Existing edge-first correction1 evidence8.236/11.978,8.907/15.658,18.611/25.394deg passes but does not certify correction2 stroke.

Cleanup recommendation: retain reviewed production stances/blend/content, archive03 initial,04 correction1,05 final failed attempt, initial+correction1 actual media until owner direction and eventual Studio/test acceptance. Scratch can be removed only once useful source/evidence is committed and no longer needed. Nothing deleted. Next work requires explicit owner verdict because two physical correction rounds failed.


## Renewed L1 route3 — 2026-10-14 — actual held entry; guarded export failed

Owner explicitly renewed route work after the two earlier failed physical corrections. Their lifetime history remains retained; route3 is an additional failed physical attempt, not a reset. Initial bake remains separate. Source frozen after this one L1-only guarded export; no blind rerun or next rekey. Session81719 exit1; no jobs remain.

Foundation diagnosis of archive05: global bottleneck ONLY source0→1, minimum36.017491deg. Catmull target overshot(.27165,1.64291,−1.23898) while duplicate sparse0/.06 controls appeared held. Reviewed Right elbow~.09deg; hypothetical zero-roll first wrist1.61837 exceeded exact mechanicalmax1.569759. Production idle actual Rightpalm(.313123630,1.657636931,−1.153821012) differs .048611 from authored(.3,1.65,−1.2), weaponmatrix already matches~6e−7. Owner stances protected unchanged.

Route3 edits only L1 plus attack-local endpoint helper/optional helper parameter: derive weaponrotation and Rightpalm from immutable productionidle XML; useactualentry/returngoal. Compile exact weapon andBODY held samples0/1/2 (same hips/torso/hip_t/head, exactGP/W) after Catmull, and final3heldsamples. Entryframes3/4/5/6 use explicit cosine-law wrist shortening for elbowflex18/36/54/72deg, leaving interior strike/impact and body/feet choreography unchanged. Rebuild hands from actualweapon targets; accepted offhand−.15 unchanged. Known endpoint offhand mismatch~.04861 is inherited and separately reportable, not a claim of zero gap. L2/L3 source functions untouched, no whole-chain retarget.

Build succeeded. Scratch host wrapper selects L1 plus immutable idle anchor action for native build; no tool files changed. Export --only L1 used exact_join=True, arm_continuity=True, reviewed strict wrist bounds/literalanchors. Guard raised:
Right anchored continuity has no <=25-degree/frame path; anchor frames[0,59]; minimum peak25.815099deg.
Thus graph improved from36.017491 but still FAILED. Precise remaining edge is not inferred from exception; request focused diagnosis before any next direct source fix. No constraint disabled. No exportedXML, usable baked arm solution, freshactualGIF/MP4/slow2x/contactsheet or data proposal. Latest real actualmedia remains FAILED correction1 archive04, never relabelled as route3.

Source-only preflight: at least one reachable legal wrist candidate eachframe, weaponturnmax43.543636deg. First3BODY+GP/W literal equality proof retained in protection_verification. Unrolled source trueheadmin−.002072 atauthored1.8 nearidleapproach; exactsourceendpoint−.001505. These are inherited-endpoint-family geometry limits, not solved-roll clearance acceptance. No baked head/armOBB/contact/reach/actual30Hzstep/edgeleading numbers exist for this route; guard stopped before output. Required actualqualitychecks remain pending.

All16 immutable hashes unchanged: weaponcontent, productionblend,14stanceXML; all14stance source dictionaries equal reviewed baseline. Source hash matches consumedsetup. Archive06 preserves source/setup/native Blender action dumps/blend/preflight/build+exportlogs/protectedhash snapshots/manifest. Draft build/greatsword_attacks/route3_actual_guard/greatsword_l1.blend. Never confuse native action dumps with usable guarded attack clips.

Cleanup: retain archives03/04/05/06 and initial/correction1 actualmedia plus reviewedproductionstanceassets pending eventual accepted replacement and Studio/tests. Scratch can be removed later after useful evidence committed; nothing deleted. Lead owns shared docs/tests/index/localcommit and next route decision. No production install, content/runtime/sharedtool edit, Git push/PR/merge/publish by worker.


## Renewed L1 route4 — 2026-10-14 — guarded export connects; actual quality fails; owner stop

**Guarded export succeeds; actual quality fails. Owner stop.** This is the second failed correction in the renewed window (route3 export failure, route4 quality failure). The earlier two failed physical corrections remain recorded. No route5, L2/L3 connection, further rekey/build/export, installation or shared data integration is authorized. Session12613 exited0; no jobs remain.

## Source and protection

Foundation localized route3's Right arm bottleneck to source56→57, authored1.866667→1.9s: upper arm22.628234°, lower arm25.815099°, hand23.141196°. The wrist jumped from1.5341825 to1.56975928stud, roll345→0, elbow25.814826→0°, palm shift.0402404stud. The guard was never relaxed.

Route4 changes only L1 weapon samples54–56. It uses the actual held zero-roll matrix, wrist distances corresponding to elbow21/14/7°, and a tapered(.05,0,−.02) wrist-direction bias to keep the blade outside the head during the bend. All body/feet samples, weapon samples0–53, and final three held samples57–59 are unchanged. source_scope_proof.json records these comparisons. L2/L3 functions and the successful entry/interior strike are unchanged.

All16 protected hashes remain unchanged (weapon content, production blend,14 stance XMLs). All14 stance source dictionaries match the reviewed baseline; source hash matches the consumed setup. No tools, runtime, content or reviewed stance edits.

## Guarded bake and joins

The strict exact_join/arm_continuity export produced60 retained nodes,1.84317s. Both arm graphs are feasible, without fallback. Right anchor target residual6.06312e−7stud; Left inherited endpoint residual.0486119019stud. Full-pose entry/end joins have normalized rotation error≤.00008253°, translation0, matrix difference1e−6. Graph feasibility does not establish physical quality.

## Actual quality

| Metric | Actual result | Verdict |
|---|---|---|
| Normalized retained-node arm step |24.999989546° RightUpperArm at.0624805s|Within25°|
| Quaternion-interpolated30Hz arm step |25.244104029° RightLowerArm at.1333333333s|FAIL25°|
| Upper-arm elevation |112.165053565° at.937207s, sustained contact hold|FAIL95°|
| Left shoulder twist |120.285301410° at1.18713s|Separate twist failure; not elevation|
| Reach R/L |1.597061/1.696135stud|Within1.82|
| Offhand gap |.048613304stud at accepted endpoint|Within.05; inherited, not zero|
| Weapon turn |34.575838°|Within45°|
| Leg yaw |≤6.955e−7°|Pass|
| Head tilt |.524956° at accepted endpoint|Inherited|
| True head OBB separation |−.001505860stud at0|Inherited endpoint touch|
| Edge-leading Active mean/max |15.606460/23.311903° over.405–.565s|Pass30/45°|

The authoritative30Hz script interpolates normalized local-joint quaternions with slerp and translations linearly, matching core.baked_pose. The earlier28.876080° report used preview_render.frame_pose, which chooses the nearest retained node and may skip one; it is superseded and is not a runtime interpolation result. Raw retained trace25.000033° is a matrix-rounding artifact; the normalized value above is authoritative. Corrected actual30hz_steps.json and quality_summary.json are preserved.

Other actual anatomy maxima: Right wrist flex72.1063° at.562324s, deviation80.7174° at.0624805s, forearm twist101.3715° at.937207s, shoulder twist95.02645° at.562324s. Left wrist flex45.3677° at1.59325s, deviation40.6833° at1.15589s, forearm twist73.6191° at1.18713s. New values are distinct from accepted idle Right deviation66.7739°. Full named/frame/time evidence is in failure_details.json.

The full fast-contact Active window includes the tip-speed peak; it was not narrowed to favorable edge angles. Tip speed peaks at.468604s (140.960020stud/s at the7.3stud axis point); path contact candidate.499844s. The weighted downward slam and deep lunge read visually. Retained8.2stud length uses a terminal axis about24.9° downward versus the study's40–60°; this does not excuse collisions.

## Real collisions and visual review

- Handle OBB−1.050794671stud against UpperTorso at.593565s is a real handle-through-chest intersection beyond the held-hand zone, partly occluded by the fists.
- Guard−.470104193 and Blade−.255567227 against RightLowerArm at.0624805s are new, deeper intersections. Accepted first-pose baseline is Guard−.312080568/Blade−.061858852; baseline Handle−.378817524. Arm shape changes despite constant opening palm/body targets.
- These are exact box intersections, not merely conservative capsule warnings. Raw conservative blade/hilt minimum−.804347 and checker floor−.92/forearm−.75/torso−.77 are retained separately with that approximation caveat.
- Raw checker transition-reference and old azimuth warnings come from provisional metadata; exact normalized join evidence is authoritative.

Personally inspected full chronological GIF samples with the complete blade framed and the front/side contact sheet at0,.06248,.593565 and the exit near1.78s. Cramped arms and chest placement remain unacceptable. Media is labelled FAILED quality:
`docs/design/combat_motion/previews/motion/greatsword_2h_L1_route04.gif`, `.mp4`, `_slow2x.mp4`, `_contact.png`.

Archive07 preserves source, blend, actual XML, setup, anchors, solved arms, native action dumps, metrics, corrected30Hz evidence, scripts, media, protected hashes and SHA manifest. This is actual exported L1 only, unlike unexportable archives05/06. No installable moveset proposal is supplied because L1 fails quality.

## Cleanup and next gate

Retain reviewed production assets, archives03–07 and initial/correction1/route4 media until owner direction and eventual Studio/test acceptance. Remove superseded scratch only after useful evidence is committed and replacement is accepted. Nothing was deleted. Lead owns shared docs/tests/index/local commit and the required owner stop. Worker performed no Git lifecycle or publication.


## Renewed L1 route5 — 2026-10-14 — common cutting plane; guarded export failed

**One guarded export failed. No actual clip or new actual media.** Owner explicitly renewed authoring after route4. Prior lifetime four failures remain recorded; this is the first failed export in the new renewed window. Source is frozen for focused diagnosis before the remaining authorized correction. No automatic rerun, disabled guard, production installation, L2/L3 bake, shared tools/runtime/content edits or Git lifecycle.

## Why this route changed

Owner saw a paddle despite the earlier passing loose edge checker. Foundation measured route4 at source.4/baked.374883:78.34° off edge,97.94% projected motion along the blade's face normal, just before the old Active window. During the downstroke, actual errors were20.29/23.31/11.42/12.72/14.97/14.92° as Right roll settled at+15°. Numeric30/45° acceptance did not establish a convincing slice. Content Blade size(.9,6.2,.2) confirms broadfaceXY, thickness normalZ, actual sharp edges±X. No blind90° asset rotation or geometry change was applied.

Route4 also had real Handle/UpperTorso penetration−1.050795stud and sustained112.165° elevation; Left shoulder twist120.285° was a separate metric. Target changes therefore concern actual hilt clearance and arm routing as well as slicing.

## Final source choreography

L1 remains a weighted overhead downstroke with the study's timing and exact reviewed full-pose endpoints. The load/strike/hold uses a common vertical plane yawed about40°: shaft lies in that plane, local bladeX is the perpendicular cutting direction in it, localZ is its normal. Fixed Right roll atframes0–33 and59 prevents the old±15° deviation and opening held-neighbor weapon roll. Early plane alignment is spread over sourceframes7/8 instead of snapping70°. Source plane rotation is restored through recovery over20 frames, removing the180° sign jump.

Peak Right palm(.65,1.7,−.95). Contact/hold(.8,1.05,−2.1), shaft approximately(.6,−.35,−.7194); torso yaw20°, combined pitch−10°, drop−.2. These raised, forward/right hands and the long diagonal cutting lever are an explicit retained-fixture proportion tradeoff, not a claim to reproduce the study's knee-level finish. The torso follows the hilt without folding the Left elbow behind the chest. Source terminal angle is about20.5° down versus the reference40–60°.

Left palm slides on the real Handle from reviewed−.15 toward pommel−.9 only during the attack, then returns to−.15 before idle. Maximum separation from Right+.35 is1.25stud, versus reviewed.5stud. Sourceframes14–16 project a smooth desired palm route onto the hilt to avoid a wrist reach spike while the shaft rotates. Hilt seat range remains legal[−.9,.9]; actual fist overlap/anatomy remains unverified because export failed.

Recovery keeps the hilt forward until the blade tips upward, using a centered lift near(.4,1.2,−1.5), then the right-side approach near(.4,1.1,−1.15). Existing actual-idle endpoint alignment and conditioned final samples are preserved. Reviewed stances, content and production assets are unchanged.

## Cheap source preflight

Direct source corrections were driven by named offending keys, not a parameter grid. Earlier failed preflight snapshots are prefixed preflight01/02/03; they are superseded by final unprefixed JSON.

- Every interior Right fixed-zero-roll wrist and Left legal-roll wrist has a reachable target inside the exact mechanical bounds (max1.569759217stud). Exact held samples0/1/2/59 differ from that bound by about2e−7stud, within the reviewed guard tolerance.
- Source weapon turn maximum38.195051°, below45°.
- True1x1x1 head OBB minimum−.001505394stud is the documented accepted endpoint touch; new load/hold/recovery source head intersections were removed.
- All three weapon parts against UpperTorso source OBBs have minimum+.085352681stud across the route. Earlier source Handle penetrations−.6773 in recovery and−.413 in hold were corrected rather than baked knowingly.
- These are source wrist/body bounds, not solved-arm anatomy, full-body collision or actual slicing acceptance. A feasible per-frame target does not prove a connected arm route.

## Build/export result

The native L1 draft plus immutable idle anchor action built successfully through tools/run_blender.py. The one guarded retarget/export exited1 in7.84s:

`Right anchored continuity has no <=25-degree/frame path; anchor frames[0,59]; minimum peak36.223607 degrees`.

Consumed c.fixed is0,1,...,33,59; exact_join=True; arm_continuity=True; roll_mode free outside fixed frames; --only STANCE_ATK_HEAVY_L1. The strict guard correctly refused output. No source edits or second export followed this failure. No solved arms, final XML, actual30Hz/edge-leading numbers, final contact proof or new actual GIF/MP4 exists. Do not use a bypassed or source-only render as the missing actual evidence. Latest actual exported media remains FAILED route4 archive07.

Focused next diagnosis must use this route's exact fixed flags, per-frame hands/Left offsets, native dump and anchors, not an older hardcoded graph setup. Exact consumed paths in this archive and build/greatsword_attacks/route5_cutting_plane include rig_setup.json, STANCE_ATK_HEAVY_L1.json/.hands.json/.anchors.json, STANCE_HEAVY_IDLE.arms.json and export.log. The scratch run_l1.py filters the registry to L1+idle without editing shared tools.

## Protection, evidence and cleanup

All16 protected hashes and all14 reviewed stance source dictionaries remain unchanged. Source hash matches the consumed setup. Archive08 preserves final source/blend/setup/native dumps/anchors/logs, named failed preflights, final source bounds, authoring scripts, protected snapshots and SHA manifest. Prepared post-export measurement scripts were not run because there is no XML.

Keep archives03–08, reviewed production assets and initial/correction1/route4 actual media until owner direction and eventual Studio/test acceptance. Remove superseded scratch only after useful evidence is committed and replacement is accepted. Nothing was deleted. Lead owns shared docs/tests/index/local commit and the next bounded correction decision. No jobs remain.


## Renewed L1 route6 — 2026-10-14 — load transition; second-window failure stop

**FAILED guarded export; required owner stop. No final XML or new actual media.** Owner explicitly reset usage and authorized resuming the saved partial route6. This is the second failed correction in the current renewed window, after route5. Earlier four lifetime failed posed rounds remain recorded; the two current failures are additional, not a reset. No further rekey, build, probe, export or diagnosis followed this failure.

## Scoped source change

Only compiled weapon samples7–11 differ from route5. Body, feet, fixed flags, Left offsets, weapon0–6 and13 onward match exactly (source_scope_proof.json). The remaining ~76-degree load alignment is distributed from6 to12. Palm depth decreases monotonically: −.647142,−.697619,−.748095,−.818571,−.889047,−.919524,−.95. Exact reviewed endpoint and gradual initial/final elbow conditioning remain unchanged. The XY wrist direction deliberately uses the upper199-degree arc (−19.22 to179.75 degrees); the lower shortcut had folded under the shoulder. This choice was a source route candidate, not a claimed successful solved-arm path.

The last small source correction moves samples9/10/11 forward by.02/.04/.02 before conditioning exact Right wrist radial reach, clearing the new Guard/head touch−.011866 at10. No stance or protected data changed. Source-only preflights do not certify anatomy or actual slicing.

## Cheap source bounds

- Interior Right fixed-zero-roll and Left legal-roll wrist candidates are inside the exact mechanical bounds. Reviewed held0/1/2/59 are only about2e−7stud above the raw maximum1.569759217, within the existing reviewed guard tolerance.
- Source maximum weapon turn31.514794deg, below45deg.
- True head1x1x1 OBB minimum−.001505394stud remains only the inherited reviewed endpoint contact. New load source Guard/head miss was cleared.
- Real Handle/Guard/Blade versus UpperTorso source OBB minimum+.085352681stud.
- Left slide remains attack-only down to−.9 on the real Handle,1.25stud palm separation versus reviewed.5; actual grasp/clearance is unverified because no solved clip exists.

## One build/export

Scratch native L1+idle build succeeded through tools/run_blender.py. Exactly one strict L1 export was attempted, with exact_join=True, arm_continuity=True, fixed Right roll0 atframes0–33 and59, strike locks13–18. The solver completed the Right graph and then refused Left:

`Left anchored continuity has no <=25-degree/frame path; anchor frames [0,59]; minimum peak33.540917 degrees`.

Right graph completion does not establish Right anatomy or actual30Hz continuity acceptance. No final XML or solved arms was produced, so actual30Hz joint steps, head/arm/weapon OBBs, offhand contact, sustained elevation/twist, visible slicing and edge-leading numbers cannot be claimed for route6. No GIF/MP4/contact proof is fabricated from native or unsolved source data. Prepared measurement/render scripts were not run.

Latest actual exported media is still FAILED route4: docs/design/combat_motion/previews/motion/greatsword_2h_L1_route04.gif/.mp4/_slow2x.mp4/_contact.png, archived07. Its unresolved actual failures remain: faithful runtime30Hz RightLowerArm25.244104deg, sustained Left elevation112.165deg, Left shoulder twist120.285deg, Handle/UpperTorso−1.050795stud, new held-neighbor arm collisions, and owner-visible paddle during load despite the loose Active checker. These are older actual measurements, not route6 results.

## Protection and evidence

protection_proof.json verifies all16 protected class files, all42 stance XML hashes and all14 reviewed stance dictionaries unchanged. Current L1 setup equals the exact consumed setup. Archive includes frozen class source, draft blend/native dumps, hands/anchors, exact consumed flags, source preflights/scope proof, build/export logs, baseline snapshots and SHA manifest. author.py is the interrupted earlier authoring script and is not a replay recipe for final source; authored_keys.py and consumed rig_setup.json are authoritative. The .dump.json files are native Blender action data, not final animation exports.

Cleanup: retain archives03–09, reviewed production assets and initial/correction1/route4 actual media until owner direction and eventual Studio/test acceptance of a replacement. Remove superseded scratch only after useful evidence is committed and no longer needed. Nothing was deleted or installed. No jobs remain. Lead owns shared docs/checks/local commit and required owner stop; worker performed no Git lifecycle, shared-tool/runtime/content edits or publication.


## Renewed L1 route6 â€” 2026-10-14 â€” load transition; second-window failure stop

**FAILED strict export. No XML or new actual media.** Owner renewed with "Yes, continue". Earlier failures remain recorded; this is first failed export in the new window. Source frozen after one build/export, no retry or bypass.

## Source and preflight

Only Left offsets/derived targets changed. Weapon, body, feet, fixed/locked flags exactly equal route6. The projected palm patch14-16 was replaced by gradual real-hilt slide: frame6 -.15,14 -.30,15 -.48,16 -.66,17 -.84,18 -.87,19 -.9, then unchanged recovery/endpoints. Largest new seat step .18stud vs prior .287/.248. All seats legal[-.9,-.15] within1e-12 floating tolerance. Endpoint -.15 unchanged.

Initial linear6-17 track failed Left wrist reach at12/13/14: minimum1.59113/1.64264/1.70561 vs max1.569759217. Analytic reach corridor required14>=-.30568,15<=-.33024,16<=-.56656,17<=-.83153,18<=-.85554. Therefore universal .06-.08 seat steps cannot fit unchanged route. Corrected bounded track follows corridor and delays full-.9 until19; smaller seat deltas do not prove joint continuity.

Final interior Right/Left wrist preflight passes. Reviewed0/1/2/59 exceed raw maximum only~2e-7 within unchanged guard tolerance. Weapon turn31.514794deg. True Head OBB min-.001505394stud inherited endpoint contact only. All real weapon parts/UpperTorso source OBB min+.085352681stud. Source Left palms lie on actual Handle; solved grasp/arm clearance/anatomy unverified.

## One strict export

Native L1+idle build through required launcher succeeded. Exact_join=True, arm_continuity=True, fixedRight0..33,59 and locks13..18 unchanged. Right graph completed; Left failed:

`Left anchored continuity has no <=25-degree/frame path; anchor frames [0,59]; minimum peak38.564664 degrees`.

This is worse than route6 33.540917, not accepted improvement. No XML/solved arms, actual30Hz/edge/contact/OBB/anatomy numbers or new actual GIF/MP4 exist. Prepared metric/render scripts were not run. Native dumps are not final animation clips. No post-failure keys/export/probes.

Latest actual media still FAILED route4: docs/design/combat_motion/previews/motion/greatsword_2h_L1_route04.gif/.mp4/_slow2x.mp4/_contact.png, archive07. Older actual failures remain faithful30Hz25.244104deg, sustained Left elevation112.165deg, Left shoulder twist120.285deg, Handle/UpperTorso-1.050795stud, held-neighbor collisions and owner-visible paddle in load. These are older actual metrics, not route7 results.

## Preservation and cleanup

Protection proof verifies16 protected files,42 stanceXML and14 stance dictionaries unchanged, currentL1 equals consumedsetup. Scope proof verifies exact weapon/body/feet/fixed/locked and changedLeftframes. Archive preserves source/blend/native dumps/hands/anchors/setup/preflight/proofs/logs/baselines and SHA manifest. No jobs remain. No tools/runtime/content/shared docs/Git/publication by worker.

Keep archives03-10, reviewed production assets and previous actual media until owner direction and accepted replacement/Studio/tests. Remove superseded scratch only once useful evidence committed and no longer needed. Nothing deleted or installed. Lead owns docs/checks/localcommit and next route decision.


## Renewed L1 route6 â€” 2026-10-14 â€” load transition; second-window failure stop

**FAILED strict export; required second-failure owner stop.** Owner renewed routes after route6; route7 was first failure, this is second. Earlier lifetime failures retained. No source, build, export, probing or correction after this failed guarded attempt. No XML/new actual media.

## Focused diagnosis and source

Foundation replay of exact route7 graph found6(phi140,psi315),seat-.15,wrist1.41275056,elbow54.773deg to7(phi155,psi15),seat-.16875,wrist1.53147326,elbow26.785deg: large bend and60-degree hand-roll change. Frame7 selected-roll minimum1.5295829 cannot preserve frame6's shorter wrist distance. Conditional analytic roots6seat-.526024513 atreach1.45 and7seat-.280542580 atreach1.53 supplied a targeted earlier conditioning route, not continuity proof.

At14/17 route7 bends were near5deg. Constant1.45-1.52 was impossible at14; closest selected-roll wrist1.524086 occurred outside legal hilt. Foundation constant1.54 compromise legal roots14-.150597276568,15-.436428255356,16-.670869026648,17-.868593240761 were used instead. Different solved roll selection could change those distances; no claim of actual elbows exactly23deg was made.

Source Left track stages from reviewed-.15 at2 toward-.526024513 at6 across3-6;7-.280542580 eases toward14-.150597276568 through8-13;14-17 exact compromise roots above;18-.9. Recovery and exact reviewed endpointseat-.15 unchanged. All seats remain inside real Handle[-.9,-.15]. All weapon matrices/palms, body, feet, fixed/locked flags exactly equal route7; only Left offsets/derived Left targets changed. source_scope_proof.json enumerates changedframes3-18. No tools/runtime/content/stance changes.

## Source bounds and single export

Interior Right fixed-zero and Left legal-roll wrist preflight passes. Reviewed held0/1/2/59 exceed raw max1.569759217 only~2e-7 within unchanged guard tolerance. Source weapon turn31.514794deg; true head OBB min-.001505394stud remains inherited reviewed endpoint touch. Real weaponpart/UpperTorso OBB minimum+.085352681stud. These source checks are not actual solved grasp/anatomy/clearance acceptance.

Build succeeded through tools/run_blender.py. ONE strict L1 export consumed exact_join=True,arm_continuity=True,Rightfixed0..33,59,locks13..18,unchanged literalanchors0/59. Right graph completed; Left refused:

`Left anchored continuity has no <=25-degree/frame path; anchor frames [0,59]; minimum peak32.508080 degrees`.

This improves route7's38.564664deg but fails25deg. No final XML/solved arms; no actual30Hz, edge/wholevisibleload, contact, realOBB, elevation/twist or new actual GIF/MP4/contact proof can be reported for route8. No prepared measurement/render scripts were run. Native dumps are not final animation exports. No guard relaxed and no second export attempted.

Latest actual media remains explicitly FAILED route4: docs/design/combat_motion/previews/motion/greatsword_2h_L1_route04.gif/.mp4/_slow2x.mp4/_contact.png, archive07. Older actual failures remain runtime30Hz25.244104deg, sustained Left elevation112.165deg, Left shoulder twist120.285deg, realHandle/UpperTorso-1.050795stud, held-neighbor arm intersections and owner-visible paddle in load. These are older actual metrics, not route8 results.

## Preservation and cleanup

Protection proof confirms16 protected classfiles,42 stanceXML and14 reviewed stance dictionaries unchanged; currentL1 source equals exact consumedsetup. Scope proof confirms allweapon/body/feet/fixed/locked unchanged. Archive includes frozen source, draftblend/native dumps/hands/anchors/setup, sourcepreflights/proofs, logs/baselines and SHA manifest. No production install, Git lifecycle, publication or shared docs/tools/runtime/content edit byworker. No jobs remain.

Keep archives03-11, reviewed production assets and all old actualmedia pending owner direction and eventual accepted replacement/Studio/tests. Remove superseded scratch only once useful evidence is committed and no longer needed. Nothing deleted. Lead owns shared docs/checks/localcommit and required owner stop.


## Renewed L1 route9 (archive12) — 2026-10-15 — centred lowered slam; strict Right continuity failure

**FAILED strict Right continuity export; no XML/new actual media.** Owner explicitly waived repeated two-failure pause and authorized continued bounded routes with approved coupled support-grip tool639708b. This attempt permits L1 weapon/body/feet changes while reviewed stances/content/productionblend remain protected. No guards relaxed.

## Choreography

Contact moves from far-right raised(.8,1.05,-2.1), torsoyaw20/drop-.2 toward centered lower(.45,.4,-1.85), torsoyaw12/drop-.7, hipsyaw0. Squarer zero-yaw first candidate passed wrists but pommel collided with head/torso; source corrections use a forward arc and modest12yaw to preserve Right reach. This is a compromise vs the reference, not a claim of final quality. Feet/timing and reviewed endpoints remain unchanged.

Explicit compiled frames13..18 use shaft angles75,45,15,-15,-40,-45deg in the same vertical cutting plane, then hold-45 through31. This fixes weapon_track's lagged contact axis. Actual compiled palms13..18 are(.65,1.7,-.95),(.65,1.65,-1.48),(.6,1.05,-1.9),(.55,.8,-1.95),(.5,.5,-1.85),(.45,.4,-1.85). Small recovery34..38 forward offset clears Handle/torso. Blade localX is actual cuttingedge, XY broadface and Z thicknessnormal; no geometry rotation. No actual slicing claim before solved clip.

New support_grip={min:-.9,max:-.15,preferred:LEFT}, arm_continuity=True; old Left offsets are preferences only. Chosen physical LeftGrip metadata must drive actual contacts, not preferred targets. No Left results exist because Right solve failed first.

## Source checks

All interior fixed Right and at least one preferred Left-roll wrist reachable inside mechanicalmax1.569759217. Exact reviewed0/1/2/59 tolerance~2e-7 unchanged. Source fullweapon Head min-.001505394 inherited endpoint only; fullweapon UpperTorso min+.014184500stud. Maxsourceweaponturn30deg. First candidate wholehilt head-.186460/torso-.414682 were corrected before build; these are earlier source misses, not actual clip values. Source bounds do not establish solved arm/anatomy/slicing quality. Eight-stud45deg tip floor depth remains unmeasured without exported clip.

## Single build/export

Native L1+idle build succeeded through launcher. ONE strict export with exact_join=True,arm_continuity=True,unchanged fixed0..33,59/locks13..18 failed before support solve:

`Right anchored continuity has no <=25-degree/frame path; anchor frames [0,59]; minimum peak34.929817 degrees`.

No support_diagnostic is attached on the non-support Right exception. No actualXML/solvedarms, Left chosen seat/contact, runtime30Hz, actualOBBs/anatomy/edgeleading or new actual GIF/MP4 exists. Native action dumps are not final exports. Exact consumed source/dump/hands/anchors retained for focused edge diagnosis, with no blind retry.

Latest actual media remains FAILED route4 docs/design/combat_motion/previews/motion/greatsword_2h_L1_route04.gif/.mp4/_slow2x.mp4/_contact.png (archive07). Older actual misses remain runtime30Hz25.244104deg, sustained Left elevation112.165deg, Left twist120.285deg, Handle/torso-1.050795stud and load paddle. These are old measurements, not route9 results.

## Preservation and cleanup

All16 protected files,42 stanceXML and14 reviewed stance dictionaries unchanged; currentL1 equals consumedsetup. Archive preserves source/blend/native dumps/controls/anchors/preflight/proof/logs/baselines/manifest. No tools/runtime/content/shared docs/Git/publication byworker. No jobs remain. Lead owns next focused diagnosis and shared integration.

Keep archives03-12 and old actualmedia until eventual accepted replacement and Studio/tests. Remove superseded scratch only after useful evidence committed and no longer needed. Nothing deleted or installed.


## Route10 (Claude) — 2026-10-15 — L1-L3 clean keys; strict solve passes; owner Studio gate

Clean study keys (no per-frame conditioning); seats searched in their body poses; edges in the swing plane; recovery
keys in the baked idle hand's roll; `ease_joins` 6. Strict continuity solve (25 deg/frame source, support grip
[-0.9, -0.15]) passes for all three. Measured on the installed clips (tools/attack_metrics.py):

| Clip | 30 Hz step | Elev | Weapon turn | Worst clearance | Head box | Floor |
|---|---|---|---|---|---|---|
| L1 | 27.8 | 98.1 | 40.8 | -0.33 handle / right upper arm (hold) | -0.20 at 0.16 s (leaving the shoulder) | +0.28 |
| L2 | 24.9 | 97.6 | 31.8 | -0.50 handle / torso at 0.31 s (drag-back) | +0.01 | +0.24 |
| L3 | 25.0 | 98.7 | 31.3 | -0.50 handle / torso at 0.06 s (L2's end, inherited) | -0.19 at 0.50 s | +0.24 |

The 30 Hz step over 25 in L1 comes from the 1.067 attack speed-up. For scale, the owner-accepted sword attacks measure
38-60 deg steps, 106-137 elevation and -0.27..-0.43 handle clearance by the same script. Deviations from the study
forced by R15 reach: L2 ends forward-left instead of wrapping past the left hip; chest turns are modest.
Media: previews/motion/greatsword_2h_lights_route10.gif / .mp4.
