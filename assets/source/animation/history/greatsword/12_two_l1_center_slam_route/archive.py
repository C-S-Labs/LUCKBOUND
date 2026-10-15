from pathlib import Path
import sys,json,hashlib,shutil
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');work=Path('build/greatsword_attacks/route9_center_slam');out=Path('assets/source/animation/history/greatsword/12_two_l1_center_slam_route');out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=json.loads(Path('build/greatsword_attacks/protected_hashes.json').read_text());protected={p:sha(p)==h for p,h in base.items() if p!='tools/rig_clips/greatsword.py'}
all42=json.loads(Path('build/attack_stance_baseline.json').read_text());proof42={p:sha(p)==h for p,h in all42.items()}
setup=json.loads(json.dumps(R.setup()));old=json.loads(Path('build/greatsword_attacks/protected_stance_setup.json').read_text());stanceproof=setup['clips'][:14]==old['clips'][:14]
consumed=json.loads((work/'rig_setup.json').read_text());c=next(x for x in setup['clips'] if x['name']=='STANCE_ATK_HEAVY_L1');cc=next(x for x in consumed['clips'] if x['name']==c['name']);print('same',c==cc,'stance',stanceproof,'protected',all(protected.values()),'42',len(proof42),all(proof42.values()))
proof=dict(protected16=protected,protected42=proof42,stance14Equal=stanceproof,sourceMatchesConsumedL1=c==cc,sourceSHA256=sha('tools/rig_clips/greatsword.py'))
(work/'protection_proof.json').write_text(json.dumps(proof,indent=2))
for f in work.iterdir():
 if f.is_file():shutil.copy2(f,out/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',out/'authored_keys.py')
shutil.copy2('build/greatsword_attacks/protected_hashes.json',out/'protected_hashes_baseline.json')
shutil.copy2('build/greatsword_attacks/protected_stance_setup.json',out/'protected_stance_setup.json')
report='''# Renewed route9 - L1 centered weighted slam - 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');history=Path('docs/design/combat_motion/history/GREATSWORD.md');history.write_text(history.read_text(encoding='utf-8')+'\n\n## Renewed L1 route6 â€” 2026-10-14 â€” load transition; second-window failure stop\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.glob('*.py'):f.write_text(f.read_text(encoding='utf-8').rstrip()+'\n',encoding='utf-8')
manifest={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(out.iterdir()) if f.is_file() and f.name!='manifest.json'};(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('ARCHIVE',out,'files',len(manifest)+1,'source',sha(out/'authored_keys.py'),'export',sha(out/'export.log'))
