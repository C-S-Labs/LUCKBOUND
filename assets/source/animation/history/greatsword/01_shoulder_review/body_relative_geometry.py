from pathlib import Path
import json,hashlib,shutil
exec(Path('build/greatsword_shoulder/geometry.py').read_text().split('rows={}')[0].replace('down=np.array((0.,-1.,0.))','down=fr["UpperTorso"][0]@np.array((0.,-1.,0.))'))
p=out/'composed_geometry.json';data=json.loads(p.read_text())
for name,r in data.items():
 frames=P.parse_clip(out/'preview_clips'/(name+'.rbxmx'))[2]
 for row,(_,pose,_) in zip(r['samples'],frames):row['body_relative_edge_down_error_deg']=measure(pose)['edge_down_error_deg']
 r['max_body_relative_edge_down_error']=max(x['body_relative_edge_down_error_deg'] for x in r['samples'])
p.write_text(json.dumps(data,indent=2))
print(json.dumps({n:r['max_body_relative_edge_down_error'] for n,r in data.items()},indent=2))
archive=Path('assets/source/animation/history/greatsword/01_shoulder_review');shutil.copy2(p,archive/p.name)
consistency=json.loads((out/'source_consistency.json').read_text());print(consistency)
# List precise changed tracked/untracked artifacts is returned by git status separately.
man={f.name:dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(archive.iterdir()) if f.is_file() and f.name!='manifest.json'}
(archive/'manifest.json').write_text(json.dumps(man,indent=2))
