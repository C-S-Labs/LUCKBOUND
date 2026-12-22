from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'tools');import preview_render as P,clip_check as C
out=Path('build/greatsword_attacks/route8_left_condition_guard');data=P.parse_clip(out/'clips/STANCE_ATK_HEAVY_L1.rbxmx')[2]
def orth(r):u,s,v=np.linalg.svd(r);return u@v
steps=[dict(frame=i,t=b[0],deg=C.joint_angle(orth(a[1][n][0]),orth(b[1][n][0])),joint=n) for i,(a,b) in enumerate(zip(data,data[1:]),1) for n in a[1]]
s=dict(normalized_retained_node_max=max(steps,key=lambda x:x['deg']),actual30hz_max=max(json.loads((out/'actual30hz_steps.json').read_text()),key=lambda x:x['joint'][0]));(out/'quality_summary.json').write_text(json.dumps(s,indent=2));print(s)
