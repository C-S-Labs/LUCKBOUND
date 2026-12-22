from pathlib import Path
import json,hashlib,shutil
out=Path('build/greatsword_attacks/correction1');m=json.loads((out/'metrics.json').read_text());d=json.loads((out/'failure_details.json').read_text());a=Path('assets/source/animation/history/greatsword/04_two_lights_correction01');a.mkdir(parents=True,exist_ok=True)
h=json.loads(Path('build/greatsword_attacks/protected_hashes.json').read_text());proof={n:hashlib.sha256(Path(n).read_bytes()).hexdigest()==v for n,v in h.items() if n!='tools/rig_clips/greatsword.py'};(out/'protection_verification.json').write_text(json.dumps(proof,indent=2));print('protected',proof)
report='''# TWO lights correction1 — FAILED physical pass, 2026-10-13

No production installation. Original reviewed stance content/assets/blend unchanged. Initial baseline archive03 remains retained. Correction count1 failed; second round requires lead authorization. Source tools/rig_clips/greatsword.py attacks only; draft build/greatsword_attacks/correction1/greatsword_lights.blend. All three consumed setups and baked XMLs preserved. Exact join and arm_continuity opt-in only on new attacks. No tool changes by this worker.

Study first3 of4 lights preserved; fourth spin-slam omitted. Edge-led downward strokes retain long8.2 blade, ~24.9deg downward terminal axis versus reference40–60deg; flatter floor-safe finishing axis with deep lunge. This is not anatomy acceptance. Sharpened localX edge versus projected actual cutting-point travel measured by existing clip_check over complete fast-contact windows L1 .405–.565,L2 .405–.590,L3 .265–.405: mean/max8.236/11.978,8.907/15.658,18.611/25.394deg, pass30/45 thresholds. Windows include peak speeds, no favorable-angle trimming. Full checker failures retained in failure_details.json including stale content azimuth/reference warnings.

All6 entry/end/chain fullbody+feet exact joins: translation0, normalized rotation <=.00010824deg, raw serialized matrix difference1–2e-6. Raw unnormalized trace angles~.05–.067deg are nonorthogonal XML decimal-rounding artifacts, not actual animation discontinuity. Chain timestamps predecessor31/30 and35/30 authored, exported /1.067. Exact joins do not guarantee their neighboring frames pass.

'''
report+='| Clip | Seconds | Arm step | Weapon turn | Elevation | Reach R/L | Offhand gap | True head SAT | Head tilt |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n'
for n,r in m.items():
 if n.startswith('_'):continue
 x=r['maxima'];report+=f"|{n}|{r['samples'][-1]['t']:.6f}|{x['armstep']:.6f}|{x['turn']:.6f}|{x['elev']:.6f}|{x['reachR']:.6f}/{x['reachL']:.6f}|{x['lgap']:.6f}|{r['minima']['headSAT']:.6f}|{x['headtilt']:.6f}|\n"
report+='''
All reaches<=1.82 and leg yaw<=.0000231deg pass. Initial before: step90.754/45.129/90.593; gap.06638/.06392/.2997; head−.318764/−.251779/−.334021; tilt3.181/16.065/13.753. Correction1 L1 continuity/headcounter improves, but new wrist clamps worsen contact.

Worst gap mechanical diagnosis, exact chosen solved hand orientation: L1frame12/.374883 Right targetwrist2.051479 >mechanicalmax1.569759, right palm error.481719, Lefttarget1.335120 and error<1e-6. L2frame25/.781006 Lefttarget1.655252 and gap.085493. L3frame2/.0624805 Lefttarget1.778600 and gap.208841. Mechanical max derives actual offset vector plus fully extended forearm. Shoulder-to-palm1.82 is necessary, insufficient. Bring hands nearer/adjust torso instead of changing grip/arm lengths.
L2step62.089frame1/.0312402: LeftUpperArm62.089/LeftLowerArm56.874 hard endpoint-to-next solver branch. L3step33.743frame9/.281162 LeftLowerArm. L1step24.772frame12/.374883 passes. L2weaponturn51.675frame5/.156201 fails. L2Rightgraph fallback minimum25.389; L3Leftgraph fallback minimum27.584; L1bothfeasible. Feasible graphs still fail anatomy.

Inherited protected idle: Rightwristdev66.7739deg, flex39.38595, forearm53.00996, shoulder32.73774; Leftdev18.61965,flex28.76832,forearm6.32217,shoulder56.64298. New interior maxima and exacttimes in failure_details.json. L1Rightdev179.944frame11/.343643, forearm175.129frame17/.531084,flex74.443frame4/.124961; L2Leftdev137/shoulder174 and L3Rightshoulder141/new wristbranch remain real new failures, not inherited.
Protected idle/head-return OBB−.003506 and leveltilt.524956 retained; L2NEWhead−.059178frame45/1.40581, needs correction. Headcounterrotation is effectively level between protected endpoint holds.

Actual part OBB collisions (not conservative capsule-only): L1Handle−.770827 RightLowerArm .499844, real handle through forearm beyond hand seat; L2Handle−.827715 UpperTorso .437363, Guard−.733672/Blade−.420033 LeftUpperArm .718525; L3Handle−.735643 LeftLowerArm and Guard−.797001/Blade−.553040 LeftUpperArm .0624805. These are unacceptable. Protected baseline Guard−.312081/Blade−.061859 RightLowerArm0 remains separate. SAT negatives prove intersection; positive values are separating-axis lower bounds, not Euclidean clearance. Raw conservative blade/hilt scores retained separately in metrics.json; no blanketwaiver.

Personally viewed chronological actual GIF frames and detailed front/side contact sheets: heavy downstroke and lunge read, edge-first stroke pass; cramped winding arms, L2wrap, L3lift collide visibly. Full longblade framing retained. Distinct greatsword_2h_lights_correction01.gif/.mp4/_slow2x.mp4/_contact.png in docs/design/combat_motion/previews/motion. Initial media retained.

Contact path candidates .499844/.499844/.343643; peak tip times .468604/.499844/.343643. Chain cadence1.033333/1.067+.499844−.499844=.968447s L1→L2 vs study.872–.956;1.166667/1.067+.343643−.499844=.937209 L2→L3 vs~.937. L1→L2 slightly slow; measured candidates, no enemy contact acceptance claimed. Baked ClipSeconds1.843174/1.936895/1.593253. Final moveset proposal must await second correction/owner acceptance. No shared content edited.

Cleanup: preserve archive03 baseline, archive04 failed round1, reviewed production blend/XML/stances, initial+round1 previews until owner review and tests prove replacement safe. Scratch can be removed later only after useful sources/evidence committed; nothing deleted. Lead owns shared docs/index/test/data/install/commit. Worker remains frozen until lead direction.
'''
(out/'REVIEW.md').write_text(report,encoding='utf-8')
p=Path('docs/design/combat_motion/history/GREATSWORD.md');p.write_text(p.read_text(encoding='utf-8')+'\n\n## TWO lights correction1 — 2026-10-13 — failed physical pass\n\n'+report.split('\n\n',1)[1],encoding='utf-8')
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.json','.log','.txt','.py','.png','.blend','.md']:shutil.copy2(f,a/f.name)
for f in (out/'clips').glob('*.rbxmx'):shutil.copy2(f,a/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',a/'authored_keys.py')
for f in Path('docs/design/combat_motion/previews/motion').glob('greatsword_2h_lights_correction01*'):shutil.copy2(f,a/f.name)
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in a.iterdir() if f.is_file() and f.name!='manifest.json'};(a/'manifest.json').write_text(json.dumps(man,indent=2));print('archive files',len(man)+1)
