from pathlib import Path
p=Path('build/greatsword_shoulder/archive.py');s=p.read_text().replace('before_matches_current=normal(before)==normal(setup)','before_matches_current_clips=normal(before["clips"])==normal(setup["clips"]),full_setup_differing_keys=[k for k in before if normal(before[k])!=normal(setup[k])]');p.write_text(s)
# Reuse exact geometry functions without rerunning old frames or making keys.
prefix=Path('build/greatsword_shoulder/geometry.py').read_text().split('rows={}')[0];exec(prefix)
rows={}
for p in sorted((out/'preview_clips').glob('HEAVY_*GAIT.rbxmx'))+[out/'preview_clips/HEAVY_CARRY_TRANSITIONS.rbxmx',out/'preview_clips/STANCE_HEAVY_LOCKON.rbxmx']:
 if not p.exists():continue
 samples=[dict(t=t,**measure(pose)) for t,pose,_ in P.parse_clip(p)[2]]
 rows[p.stem]=dict(min_shoulder_blade_sat=min(x['shoulder_blade_sat_gap'] for x in samples),min_lower_edge_gap=min(x['lower_edge_gap'] for x in samples),max_edge_down_error=max(x['edge_down_error_deg'] for x in samples),max_left_seat_gap=max(x['left_seat_gap'] for x in samples),samples=samples)
(out/'composed_geometry.json').write_text(json.dumps(rows,indent=2));print(json.dumps({n:{k:v for k,v in r.items() if k!='samples'} for n,r in rows.items()},indent=2))
