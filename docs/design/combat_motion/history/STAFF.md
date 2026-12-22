# Staff fixture rig history

**Owner direction (2026-12-22, after trying the fixture in Studio; not started):** the cast fixture needs major work. Some of the positioning is good; ask
which before replacing a carry.

Rules and every owner verdict: see SWORD_ONEHAND.md. Retain current 7.5-stud fixture length and existing fixed shaft seats; head-up caster and upright melee were first-pass targets. No mid-clip regrips.

| Pass | Commit | Change | Verdict | Owner notes | Lesson |
|---|---|---|---|---|---|
| 00 | local draft, lead pending | 14 stance-only clips; diagonal back seat; gait overlays and slow2x transitions | PENDING OWNER; correction gate reached | No owner verdict yet; not installed | Long shaft/forearm and mixed-grip bind require review before correction |
| 01 | local draft, lead pending | Reviewed grip-binding tool fix, reach-safe upright carries, shared 1.4s lifecycle, composed gait previews | REJECTED seat/lifecycle; correction failed | Owner: right-side back seat and side sheathe make no sense; centered diagonal back and over-shoulder path required | Fixed palm seats constrain arm roll and visible clearance; reach alone is insufficient |
| 02 | local draft, lead pending | Centered-back diagonal seat, over-shoulder lifecycle, exact2s/.5/1.5 timing | PENDING OWNER; measured failed; frozen | Owner-directed correction after3 prior failed corrections; pass02 adds failure4 | Fixed palm contact can pass while elbow/forearm branch flips fail anatomy |
| 03 | lead local save pending | Higher-seat preflight plus SAME-KEY continuity-mode lifecycle export | STOP: anatomy/clearance fail; no new pose keys | Owner: finish current iteration and hand off to Claude | Exact contact and95deg shoulders do not guarantee shaft/arm clearance; retain failure count4 |

Archive: assets/source/animation/history/staff/00_stance_draft/ (baked XML, MP4/GIF, full diagnostic JSON and handoff.json with absolute preview paths).

## Stop evidence

Caster carries: shaft clearance -0.054 to -0.077 studs; sprint hilt -0.003. Visible caster draw/sheathe shaft -0.567, hilt -0.541 at right upper arm; max arm step30.6deg, shoulder42.4deg, reach1.844.

Melee carries: sprint shaft -0.024, hilt -0.030; visible draw/sheathe shaft -0.591, hilt -0.586 at right thigh; max arm step69.3deg, shoulder87.9deg, reach1.848. Composed melee sprint shaft/hilt -0.316/-0.317, blended gait -0.239/-0.247. All actual frame results and clip_check misses are preserved; draft fails acceptance.

Current fixed-seat contact: idle/lock/run/sprint max gap0.0000024studs, walk0.09895. clip_check idle1.30 derives solver-era metadata rather than current fixed seat. Other wrist/floor/forearm misses remain real reported failures. Fullbody idle/lockon intentionally drive stable legs like the sword.

## Tool concern, read-only

combat_rig_blender.py110-114 binds Weapon/IK_Hand.R using global default-grip r_rel/g. Clip action loop210-235 never reads per-clip grip; combat_rig.setup supplies default ONE, while export retarget uses clip TWO. Staff grip X rotations differ55deg; baked TWO draw/sheathe shaft departs by55.0001deg despite near-vertical keys. Direct authored/baked comparison confirms all10 carries/idle/lock clips agree within0.085deg; the two-hand hands override compensates there. Only custom holster transitions lack that override. Targeted mechanism repair is needed before future correction. No core edit by worker.

## Leftover cleanup

Keep old solver-era staff XML, source, ownership and stance references until owner Studio and eventual CI accept a replacement. Current pass is failed draft evidence; no production assets were deleted or installed. Disposable build/staff logs/scripts can be removed after review, retaining archived diagnosis.

## Pass01 resumed stop

Owner renewed usage and authorized one resumed correction after the two prior failed corrections. Tool-only baseline was measured first; archived under01_stance_resume/tool_only. Per-clip binding removes the prior55degree holster axis mismatch. Current 7.5stud geometry and fixed seats remain; longer variants remain content-driven. The upright melee hand order departs from ER because the existing fixed seats take precedence. No mid-clip regrip.

Caster ONE now explicitly binds its grip; both stances preserve head-up carries and LockOn uses the carry mask. Draw/sheathe use the same LowerTorso seat, position(.9,1,.9), rotation(0,180,-28), with corrected actual part-center(.9,1.2,.9). A longer outside-right path and gradual offhand approach reduce reach to<=1.758studs. This resumed pass still fails acceptance; source and blend are frozen, no attacks or production install.

Archive: assets/source/animation/history/staff/01_stance_resume/. It contains14 baked stanceXMLs, composed gait/blendXMLs, four MP4/GIF/slow2x sets, full raw and visible diagnostics, exact missed-frame times, authored setup, consumed setup, source/content snapshots, blend proof and handoff.json with SHA256 hashes. Authored setup equals the consumed setup. Source/blend maximum matrix error5.36e-7 and position error3.58e-7stud prove this frozen source matches the blend.

Visible shaft/hilt minima: caster draw-.48091/-.49556 at.233333 RightForearm, sheathe-.48044/-.49439 at1.16667 RightForearm; melee draw-.46377/-.42927 at.633333 RightUpperArm, sheathe-.46332/-.42894 at.766667 RightUpperArm. These combine actual seat visibility and held windows; they are real visible collisions. Raw wholeclip FK reports different minima because it assumes held weapon in holstered windows; both measurements are archived.

Caster carries shaft-.008; melee carries hilt-.008. Composed melee walk shaft/hilt-.119/-.119, sprint-.089/-.090. Arm steps caster draw63.0975deg at.433333, sheathe56.6806 at1.0; melee draw51.6655 at.7, sheathe51.8977 at.733333. Caster shoulder96.5deg also exceeds95. Fixed seats and constrained arm solutions produce abrupt arm/roll changes; these remain measured failures.

Full weapon rotation reaches58.24/54.90deg caster draw/sheathe,40.24/40.26 melee. Longitudinal shaft-axis turn is12.19/13.50 caster and18.78/18.75 melee, which passes the45degree directional bar; axial roll explains the larger full-rotation value. Current authored/baked longitudinal-axis agreement is<=.09225deg. Caster actual swap palm residual is.12953draw/.12879sheathe studs; melee swap residual<=1.08e-6stud. Caster contact still fails.

Draw/sheathe XML duration and readiness1.4s, exact content swaps.35/1.05. The30fps export brackets draw at.333333/.366667 and sheathe1.03333/1.06667; previews first show held at.366667 and seated at1.06667. Runtime retains exact content seconds between samples. Run is baked.666667 and sprint.533333; no attack-speed scaling applies to these carry-mask lifecycle clips.

Actual melee left fixed-seat gap idle/lock.00283947stud, walk.02110694, run/sprint<=3e-6; the clip_check idle1.30 proxy remains invalid for current GRIPS. Clip_check passes4/14 (caster LockOn/walk/run/sprint); idle stable full-body leg flags are expected. Real forearm, wrist, twist, floor and clearance misses remain in diagnostics.json and are not waived. Raw head is0deg idle/lock/holsters,2deg run and3deg sprint; composed gait reaches15.167deg tilt/15.175deg facing because the preview omits runtime neck counterlean. Studio must review that behavior.

Previews under docs/design/combat_motion/previews/motion/: staff_stance_caster_pass01, staff_gaits_caster_pass01, staff_stance_melee_pass01, staff_gaits_melee_pass01, each.gif/.mp4/_slow2x.mp4. Chronological contact sheet is archived as chronological_review.jpg. Lead sanity checks:1555 Luau tests pass; Staff.luau StyLua, class Python compile and diff check pass. Owner stance verdict pending; stop before further correction or attacks.

Cleanup: retain archive00, archive01 and current production assets until owner Studio and authorized replacement checks accept a later pass. Disposable build/staff_resume scripts/logs and Blender backup can be removed after review; retain archived source, diagnostics and media. No production deletions.

## Pass02 owner-directed shoulder stop

Owner rejected pass01: "looks like it sits on the right side of the back"; wanted "down the center of the back at an angle" and "over the shoulder" instead of the side. One new correction authorized after3 prior failures; this measured failed pass adds failure4, without resetting the gate. Frozen pending owner; no attacks, tool edits, production installation or further keys.

Shared centered seat LowerTorso position(0,1.25,.95), rotation(0,180,-20), actual center(0,1.45,.95). Both fixed grip modes share2.0s clips/readiness and exact sampled swaps.5/1.5. Hand lifts behind and above right shoulder, then moves forward; offhand joins afterward. Existing carries and casts untouched. Holstered rest shaft/hilt+.2035/+.2379; actual visible floor minimum+.18387. Exact sheathe swap still collides with reaching arm: caster shaft/hilt-.2764/-.2802; melee-.2686/-.2743. Caster draw swap shaft-.0302, hilt+.0828; melee+.0858/+.1307. Palm swap residual<=1.4e-6stud both modes.

Visible lifecycle minima shaft/hilt: caster draw-.41830/-.43578 at1.3s RightUpperArm; sheathe-.53077/-.51540 at.7s RightUpperArm. Melee draw-.35454 at1.23333 and hilt-.35267 at1.2; sheathe-.36744/-.36211 at.8s RightUpperArm. Raw wholeclip held-proxy results are archived separately, including invisible windows; visible floor passes despite negative raw checker floor in those windows.

Caster armstep143.174deg at.833333draw and151.257 at1.16667sheathe; shoulder167.9/133.5deg. Melee50.992deg at.333333draw and47.778 at.666667sheathe; shoulder102.4deg. Reach<=1.758 overall (lifecycle caster1.745/melee1.707). Longitudinal shaft turn12.42caster/19.55melee passes45bar; full rotation35.53 includes axial roll. Strict checker still reports real wrist flex82/85, dev149-150caster/62melee, forearm twist177/167caster and133/132melee, shoulder twist126/121caster and179melee; forearm penetration remains. Old idle leftgap proxy alone remains invalid; no real misses waived.

Read-only arm_branch_probe.json: caster draw.8→.833333 authored rotation.00028deg, shaft axis.00014deg and palm translation.1638stud; baked lowerarm143.17/localhand138.01deg while world wrist.061deg. Sheathe1.13333→1.16667 authored rotation.344/axis.321deg and translation.2092stud; lowerarm151.26/localhand146.08 while world wrist.339deg. The constrained anatomy redistributes arm rotation discontinuously while maintaining wrist target. This proves this path's failure; it does not prove universal impossibility or a System change requirement. No additional correction attempted.

Unchanged carry/gait misses remain caster shaft-.008, melee hilt-.008, composed melee walk-.119 and sprint-.090. Lifecycle head0deg; composed gait head limits/preview neck-counterlean omission remain as pass01. Melee target residual elsewhere peaks.09804stud, recorded in export_contract.json.

Archive assets/source/animation/history/staff/02_over_shoulder/ contains14XMLs, composedXMLs, rear/side GIF+MP4+slow2x for each grip, chronological rear-seat/apex contact sheet, every visible frame, all rig_diag/clip_check results and read-only branch probe, source/content snapshots and hashes. Current normalized setup equals pre-build capture and build-consumed data. Source/blend error<=5.36e-7matrix/5.91e-7stud. Preview stems staff_shoulder_caster_pass02 and staff_shoulder_melee_pass02. Lead1555tests, scoped StyLua/Python/diff checks pass. Content snapshot/hash follows lead formatter normalization.

Cleanup: keep prior archives00/01 and current production assets pending owner Studio and eventual accepted replacement checks. Archive02 is failed evidence. Scratch scripts/logs and Blender backup removable after review, retaining archive evidence; nothing deleted.

## Pass03 bounded preflight and same-key continuity-mode export

Owner asks all fixtures over the shoulder, rejects unnatural arms behind the back, then directs finishing the current bounded iteration and handing off to Claude. Shared continuity mode is reviewed and frozen. No new weapon/body/feet keys, content or blend were authored. After the preflight stop, lead requested only the reviewed arm_continuity=True lifecycle flag and four same-key exports from the matched pass02 blend. Worker did not install XMLs. Lifetime failed corrections remain4; this preflight-only stop does not reset or add an authored correction.

Best sampled shared physical root(.5,2.1,.95), diagonal head-down tilt125, authored axialroll80, torsoyaw-20. Prospective content position(.5,1.9,.95), rotation(-77.852128,-34.392745,96.932550). ONE palm(1.23724,2.61622,.95) shoulder92.8338/reach1.0891, exact contact, shaft-.008226 RightForearm, hilt+.004014. TWO palm(.90958,2.38679,.95) shoulder92.8236/reach.87158, exact contact, shaft+.019048/hilt+.006433. Both have wrist/pronation/twist candidates within limits; exact geometry still fails ONE shaft bar.

ONE representative transit keys have anatomical/contact candidates, but shaft minima-.0082 to-.0135 remain. TWO pull target(1.25,2.4,1.05) has shoulder94.1335 and exact palm yet shaft/hilt-.060628/-.048908. No tested complete route meets strict acceptance. This sampled preflight is not proof of universal impossibility; no blind class bake follows it.

Next specific tests for Claude: raise empty hand first to front/up(1.7,2.3,-.45), then reach the high seat; omit colliding TWO pull and test continuous extraction toward(1.85,2.35,1.10); test held front/up(2.15,2.0,-.35) with shaft(-.12,.99,0), torsoyaw0. These new interpolations are suggestions, not validated keys. Investigate constant ONE distal-forearm -.008226 outside contact exclusion against actual mesh/Studio evidence without waiving strict result. Do not regrip or change frozen shared tools silently.

Archive03_combined_shoulder contains all candidate metrics, exact failed targets, preflight-only rear/side contact sheet, unchanged source/content snapshots, current source/blend hashes and installed XML comparison. Prospective pose candidates are preflight-only. Applied same-key tool outputs have unique staff_continuity_caster_pass03 and staff_continuity_melee_pass03 GIF/MP4/slow2x previews; old pass02 previews remain preserved. Cleanup: retain all prior archives and installed/source assets for Claude and owner review; scratch preflight scripts/logs may be removed after preserving this evidence.

### Applied flag-only lifecycle export and final misses

Only lifecycle output arm_continuity=True was added. Removing those four flags makes normalized setup identical to before; all existing blend weapon controls match current source within5.36e-7matrix/5.91e-7stud. Four scratch XMLs are under build/staff_shoulder_combined/tool_rebake/clips and archived in03_combined_shoulder/same_key_tool_rebake. Lead owns installation. Content timings remain2.0s with exact sampled swaps.5/1.5. Swap palms<=9.4e-7stud; caster fullclip palm residual<=1.39e-6, melee residual elsewhere.09804/.09761 from fixed-target geometry. Longitudinal shaft turn12.42caster/19.55melee passes45bar; lifecycle head0deg.

Caster all-arm step24.97838draw at1.3s /24.94752sheathe at.533333 passes25. Shoulder165.64/164.07 still fails95; reach1.74507 passes1.82. Melee right graph passes25, LEFT graph is explicitly infeasible: sampled minimum peaks27.428877draw/26.773784sheathe. Reported soft diagnostic fallback gives overall maxima32.45696 at1.46667draw /32.02483 at.566667sheathe. Melee shoulder167.2/166.9 fails; reach1.707 passes. This does not claim successful anatomy.

Actual visible shaft/hilt minima: caster draw-.332104/-.329555 at.4s RightForearm, sheathe-.331660/-.329165 at1.6; melee draw-.331335/-.321281 at.4, sheathe-.330439/-.320339 at1.6. Actual visible floor+.183867 passes. Raw wholeclip shaft/hilt-.703/-.627caster and-.542/-.451melee include invisible held-proxy windows and are retained separately. Strict clip_check fails all four: real forearm penetration, caster wristflex84/dev73–76/forearmtwist177–178/shouldertwist166; melee flex86/dev87/twist174–176/shouldertwist161–165. Caster draw scalar twist-step100 is retained alongside actual quaternion joint-step24.98; no physiological-limit miss waived.

Worker viewed actual chronological rear/side output sheet: low-seat/back-arm pose still looks wrong. This pass applies tool continuity only; higher head-down seat preflight was not implemented. Melee offhand tracks remain constrained by old per-frame weapon orientation while joining/leaving; Claude must inspect that separately from right-hand seat anatomy. No further search/refinement/bake after final same-key export.

Automatic approval review blocked the initial melee preview because usage was exhausted; that action was not executed. Owner authorized usage resume, and only interrupted media/archive finishing resumed. Archive contains current source/content snapshots, four outputs/diagnostics, both chronological actual and prospective preflight sheets, flags/control proof, fallback reports and hashes. Lifetime failed pose corrections remains4. Keep pass02 originals and all archives until a later accepted replacement passes Studio checks; scratch mode dumps/logs removable after review with archived evidence retained.

Lead final verification: four current same-key mode XMLs installed byte-exact against scratch outputs;1556 tests pass and current Studio frame counts verified. All six GIF/MP4/slow2x artifacts complete. No missing media or ongoing job. Quality acceptance remains failed, Claude handoff ready.
