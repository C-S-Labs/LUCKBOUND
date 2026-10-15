from pathlib import Path
import sys,json,hashlib,shutil
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');work=Path('build/greatsword_attacks/route6_load_guard');out=Path('assets/source/animation/history/greatsword/09_two_l1_load_guard_route');out.mkdir(parents=True,exist_ok=True)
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
report='''# Renewed route6 — L1 load continuity — 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');history=Path('docs/design/combat_motion/history/GREATSWORD.md');history.write_text(history.read_text(encoding='utf-8')+'\n\n## Renewed L1 route6 — 2026-10-14 — load transition; second-window failure stop\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.glob('*.py'):f.write_text(f.read_text().rstrip()+'\n')
manifest={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(out.iterdir()) if f.is_file() and f.name!='manifest.json'};(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('ARCHIVE',out,'files',len(manifest)+1,'source',sha(out/'authored_keys.py'),'export',sha(out/'export.log'))
