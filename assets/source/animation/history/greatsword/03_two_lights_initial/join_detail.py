from pathlib import Path
import sys,json
sys.path.insert(0,'tools');import preview_render as P,clip_check as C,numpy as np
out=Path('build/greatsword_attacks');cache={i:P.parse_clip(out/f'clips/STANCE_ATK_HEAVY_L{i}.rbxmx')[2] for i in [1,2,3]};idle=P.parse_clip('assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx')[2][0][1];rows={}
for label,a,b in [('idle_entry',cache[1][0][1],idle),('idle_end',cache[1][-1][1],idle),('L2_chain',cache[2][0][1],cache[1][33][1]),('L3_chain',cache[3][0][1],cache[2][36][1])]:
 rows[label]={n:dict(deg=C.joint_angle(a[n][0],b[n][0]),dt=float(np.linalg.norm(a[n][1]-b[n][1]))) for n in a if n in b}
(out/'join_per_joint.json').write_text(json.dumps(rows,indent=2));print({label:sorted(row.items(),key=lambda kv:kv[1]['deg'],reverse=True)[:3] for label,row in rows.items()})
