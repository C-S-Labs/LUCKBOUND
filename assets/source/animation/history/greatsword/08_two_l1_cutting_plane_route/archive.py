from pathlib import Path
import json,hashlib,shutil,sys
out=Path('build/greatsword_attacks/route5_cutting_plane');a=Path('assets/source/animation/history/greatsword/08_two_l1_cutting_plane_route');a.mkdir(parents=True,exist_ok=True)
h=json.loads(Path('build/greatsword_attacks/protected_hashes.json').read_text());proof={n:hashlib.sha256(Path(n).read_bytes()).hexdigest()==v for n,v in h.items() if n!='tools/rig_clips/greatsword.py'}
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');old=json.loads(Path('build/greatsword_attacks/protected_stance_setup.json').read_text());proof['stance_dictionaries_14_equal']=json.loads(json.dumps(R.setup()))['clips'][:14]==old['clips'];proof['consumed_source_hash_matches']=hashlib.sha256(Path('tools/rig_clips/greatsword.py').read_bytes()).hexdigest()==(out/'source_hash_before_build.txt').read_text();(out/'protection_verification.json').write_text(json.dumps(proof,indent=2))
report='''# Renewed route5 — L1 cutting-plane choreography — 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');p=Path('docs/design/combat_motion/history/GREATSWORD.md');p.write_text(p.read_text(encoding='utf-8')+'\n\n## Renewed L1 route5 — 2026-10-14 — common cutting plane; guarded export failed\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
skip={'metrics.py','failure_details.py','actual30hz.py','quality_summary.py','render_contacts.py'}
for f in out.iterdir():
 if f.is_file() and f.name not in skip and f.suffix in ['.json','.log','.txt','.py','.png','.blend','.md']:shutil.copy2(f,a/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',a/'authored_keys.py')
for n in ['protected_hashes.json','protected_stance_setup.json']:shutil.copy2(Path('build/greatsword_attacks')/n,a/n)
for f in a.glob('*.py'):f.write_text(f.read_text(encoding='utf-8').rstrip()+'\n',encoding='utf-8')
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in a.iterdir() if f.is_file() and f.name!='manifest.json'};(a/'manifest.json').write_text(json.dumps(man,indent=2));print('archive files',len(man)+1,'protectedall',all(proof.values()));print('source',man['authored_keys.py']['sha256']);print('exportlog',man['export.log']['sha256'])
