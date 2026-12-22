from pathlib import Path
import json,hashlib,shutil,sys
out=Path('build/greatsword_attacks/route4_exit_guard');a=Path('assets/source/animation/history/greatsword/07_two_l1_exit_guard_route');a.mkdir(parents=True,exist_ok=True)
h=json.loads(Path('build/greatsword_attacks/protected_hashes.json').read_text());proof={n:hashlib.sha256(Path(n).read_bytes()).hexdigest()==v for n,v in h.items() if n!='tools/rig_clips/greatsword.py'}
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');old=json.loads(Path('build/greatsword_attacks/protected_stance_setup.json').read_text());proof['stance_dictionaries_14_equal']=json.loads(json.dumps(R.setup()))['clips'][:14]==old['clips'];proof['consumed_source_hash_matches']=hashlib.sha256(Path('tools/rig_clips/greatsword.py').read_bytes()).hexdigest()==(out/'source_hash_before_build.txt').read_text();(out/'protection_verification.json').write_text(json.dumps(proof,indent=2))
report='''# Renewed route4 — L1 exit conditioning — 2026-10-14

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
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8');p=Path('docs/design/combat_motion/history/GREATSWORD.md');p.write_text(p.read_text(encoding='utf-8')+'\n\n## Renewed L1 route4 — 2026-10-14 — guarded export connects; actual quality fails; owner stop\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.json','.log','.txt','.py','.png','.blend','.md']:shutil.copy2(f,a/f.name)
for f in (out/'clips').glob('*.rbxmx'):shutil.copy2(f,a/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',a/'authored_keys.py')
for n in ['protected_hashes.json','protected_stance_setup.json']:shutil.copy2(Path('build/greatsword_attacks')/n,a/n)
for f in Path('docs/design/combat_motion/previews/motion').glob('greatsword_2h_L1_route04*'):shutil.copy2(f,a/f.name)
for f in a.glob('*.py'):f.write_text(f.read_text(encoding='utf-8').rstrip()+'\n',encoding='utf-8')
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in a.iterdir() if f.is_file() and f.name!='manifest.json'};(a/'manifest.json').write_text(json.dumps(man,indent=2));print('archivefiles',len(man)+1,'allprotected',all(proof.values()));print(json.dumps({n:man[n]['sha256'] for n in ['authored_keys.py','rig_setup.json','greatsword_l1.blend','STANCE_ATK_HEAVY_L1.rbxmx','export.log']},indent=2))
