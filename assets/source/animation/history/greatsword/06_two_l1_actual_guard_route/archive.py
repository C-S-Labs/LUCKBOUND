from pathlib import Path
import json,hashlib,shutil
out=Path('build/greatsword_attacks/route3_actual_guard');a=Path('assets/source/animation/history/greatsword/06_two_l1_actual_guard_route');a.mkdir(parents=True,exist_ok=True)
h=json.loads(Path('build/greatsword_attacks/protected_hashes.json').read_text());proof={n:hashlib.sha256(Path(n).read_bytes()).hexdigest()==v for n,v in h.items() if n!='tools/rig_clips/greatsword.py'}
import sys
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');c=R.CLIPS[-3]();old=json.loads(Path('build/greatsword_attacks/protected_stance_setup.json').read_text());proof['stance_dictionaries_14_equal']=json.loads(json.dumps(R.setup()))['clips'][:14]==old['clips'];proof['consumed_source_hash_matches']=hashlib.sha256(Path('tools/rig_clips/greatsword.py').read_bytes()).hexdigest()==(out/'source_hash_before_build.txt').read_text();proof['first3_weapon_constant']=all((c['weapon'][i][0]==c['weapon'][0][0]).all() and (c['weapon'][i][1]==c['weapon'][0][1]).all() for i in range(3));proof['first3_body_constant']=all({k:v for k,v in c['body'][i].items() if k!='t'}=={k:v for k,v in c['body'][0].items() if k!='t'} for i in range(3));(out/'protection_verification.json').write_text(json.dumps(proof,indent=2))
report='''# Renewed route3 — L1 actual held entry — 2026-10-14 — export failed

Owner explicitly renewed route work after the two earlier failed physical corrections. Their lifetime history remains retained; route3 is an additional failed physical attempt, not a reset. Initial bake remains separate. Source frozen after this one L1-only guarded export; no blind rerun or next rekey. Session81719 exit1; no jobs remain.

Foundation diagnosis of archive05: global bottleneck ONLY source0→1, minimum36.017491deg. Catmull target overshot(.27165,1.64291,−1.23898) while duplicate sparse0/.06 controls appeared held. Reviewed Right elbow~.09deg; hypothetical zero-roll first wrist1.61837 exceeded exact mechanicalmax1.569759. Production idle actual Rightpalm(.313123630,1.657636931,−1.153821012) differs .048611 from authored(.3,1.65,−1.2), weaponmatrix already matches~6e−7. Owner stances protected unchanged.

Route3 edits only L1 plus attack-local endpoint helper/optional helper parameter: derive weaponrotation and Rightpalm from immutable productionidle XML; useactualentry/returngoal. Compile exact weapon andBODY held samples0/1/2 (same hips/torso/hip_t/head, exactGP/W) after Catmull, and final3heldsamples. Entryframes3/4/5/6 use explicit cosine-law wrist shortening for elbowflex18/36/54/72deg, leaving interior strike/impact and body/feet choreography unchanged. Rebuild hands from actualweapon targets; accepted offhand−.15 unchanged. Known endpoint offhand mismatch~.04861 is inherited and separately reportable, not a claim of zero gap. L2/L3 source functions untouched, no whole-chain retarget.

Build succeeded. Scratch host wrapper selects L1 plus immutable idle anchor action for native build; no tool files changed. Export --only L1 used exact_join=True, arm_continuity=True, reviewed strict wrist bounds/literalanchors. Guard raised:
Right anchored continuity has no <=25-degree/frame path; anchor frames[0,59]; minimum peak25.815099deg.
Thus graph improved from36.017491 but still FAILED. Precise remaining edge is not inferred from exception; request focused diagnosis before any next direct source fix. No constraint disabled. No exportedXML, usable baked arm solution, freshactualGIF/MP4/slow2x/contactsheet or data proposal. Latest real actualmedia remains FAILED correction1 archive04, never relabelled as route3.

Source-only preflight: at least one reachable legal wrist candidate eachframe, weaponturnmax43.543636deg. First3BODY+GP/W literal equality proof retained in protection_verification. Unrolled source trueheadmin−.002072 atauthored1.8 nearidleapproach; exactsourceendpoint−.001505. These are inherited-endpoint-family geometry limits, not solved-roll clearance acceptance. No baked head/armOBB/contact/reach/actual30Hzstep/edgeleading numbers exist for this route; guard stopped before output. Required actualqualitychecks remain pending.

All16 immutable hashes unchanged: weaponcontent, productionblend,14stanceXML; all14stance source dictionaries equal reviewed baseline. Source hash matches consumedsetup. Archive06 preserves source/setup/native Blender action dumps/blend/preflight/build+exportlogs/protectedhash snapshots/manifest. Draft build/greatsword_attacks/route3_actual_guard/greatsword_l1.blend. Never confuse native action dumps with usable guarded attack clips.

Cleanup: retain archives03/04/05/06 and initial/correction1 actualmedia plus reviewedproductionstanceassets pending eventual accepted replacement and Studio/tests. Scratch can be removed later after useful evidence committed; nothing deleted. Lead owns shared docs/tests/index/localcommit and next route decision. No production install, content/runtime/sharedtool edit, Git push/PR/merge/publish by worker.
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');p=Path('docs/design/combat_motion/history/GREATSWORD.md');p.write_text(p.read_text(encoding='utf-8')+'\n\n## Renewed L1 route3 — 2026-10-14 — actual held entry; guarded export failed\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.json','.log','.txt','.py','.png','.blend','.md']:shutil.copy2(f,a/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',a/'authored_keys.py')
for n in ['protected_hashes.json','protected_stance_setup.json']:shutil.copy2(Path('build/greatsword_attacks')/n,a/n)
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in a.iterdir() if f.is_file() and f.name!='manifest.json'};(a/'manifest.json').write_text(json.dumps(man,indent=2));print('archive files',len(man)+1,'protectedall',all(proof.values()));print('source',man['authored_keys.py']['sha256']);print('exportlog',man['export.log']['sha256'])
