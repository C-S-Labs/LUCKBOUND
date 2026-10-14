from pathlib import Path
import json,hashlib,shutil
out=Path('build/greatsword_attacks');archive=Path('assets/source/animation/history/greatsword/03_two_lights_initial');archive.mkdir(parents=True,exist_ok=True);p=Path('docs/design/combat_motion/history/GREATSWORD.md');s=p.read_text(encoding='utf-8');m=json.loads((out/'metrics.json').read_text());s+='''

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
'''
for n,r in m.items():
 if n=='_joins':continue
 x=r['maxima'];s+=f"| {n} | {r['samples'][-1]['t']:.6f} | {x['armstep']:.3f} | {x['elev']:.3f} | {x['reachR']:.6f}/{x['reachL']:.6f} | {x['lgap']:.6f} | {x['turn']:.3f} | {r['minima']['headSAT']:.6f} | {x['headtilt']:.3f} |\n"
s+='''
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
'''
p.write_text(s,encoding='utf-8')
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.json','.log','.txt','.py','.png','.blend']:shutil.copy2(f,archive/f.name)
for f in (out/'clips').glob('*.rbxmx'):shutil.copy2(f,archive/f.name)
shutil.copy2('tools/rig_clips/greatsword.py',archive/'authored_keys.py')
for f in Path('docs/design/combat_motion/previews/motion').glob('greatsword_2h_lights_initial01*'):shutil.copy2(f,archive/f.name)
a=json.loads((out/'protected_hashes.json').read_text());protected={n:hashlib.sha256(Path(n).read_bytes()).hexdigest()==v for n,v in a.items() if n!='tools/rig_clips/greatsword.py'};(archive/'protection_verification.json').write_text(json.dumps(protected,indent=2));print('protected files',len(protected),'unchanged',all(protected.values()))
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(archive.iterdir()) if f.name!='manifest.json' and f.is_file()};(archive/'manifest.json').write_text(json.dumps(man,indent=2));print('archive',len(man)+1,'files')
