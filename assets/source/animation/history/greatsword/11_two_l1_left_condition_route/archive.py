from pathlib import Path
import sys,json,hashlib,shutil
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');work=Path('build/greatsword_attacks/route8_left_condition_guard');out=Path('assets/source/animation/history/greatsword/11_two_l1_left_condition_route');out.mkdir(parents=True,exist_ok=True)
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
report='''# Renewed route8 - L1 Left wrist conditioning - 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');history=Path('docs/design/combat_motion/history/GREATSWORD.md');history.write_text(history.read_text(encoding='utf-8')+'\n\n## Renewed L1 route6 â€” 2026-10-14 â€” load transition; second-window failure stop\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.glob('*.py'):f.write_text(f.read_text(encoding='utf-8').rstrip()+'\n',encoding='utf-8')
manifest={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(out.iterdir()) if f.is_file() and f.name!='manifest.json'};(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('ARCHIVE',out,'files',len(manifest)+1,'source',sha(out/'authored_keys.py'),'export',sha(out/'export.log'))
