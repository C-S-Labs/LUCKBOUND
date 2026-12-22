from pathlib import Path
import sys,json,hashlib,shutil
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');work=Path('build/greatsword_attacks/route7_left_slide_guard');out=Path('assets/source/animation/history/greatsword/10_two_l1_left_slide_route');out.mkdir(parents=True,exist_ok=True)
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
report='''# Renewed route7 - L1 Left-only slide - 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');history=Path('docs/design/combat_motion/history/GREATSWORD.md');history.write_text(history.read_text(encoding='utf-8')+'\n\n## Renewed L1 route6 â€” 2026-10-14 â€” load transition; second-window failure stop\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.glob('*.py'):f.write_text(f.read_text().rstrip()+'\n')
manifest={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(out.iterdir()) if f.is_file() and f.name!='manifest.json'};(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('ARCHIVE',out,'files',len(manifest)+1,'source',sha(out/'authored_keys.py'),'export',sha(out/'export.log'))
