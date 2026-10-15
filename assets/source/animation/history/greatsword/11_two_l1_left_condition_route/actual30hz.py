from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'tools');import preview_render as P,clip_check as C,r15_body as B
out=Path('build/greatsword_attacks/route8_left_condition_guard');data=P.parse_clip(out/'clips/STANCE_ATK_HEAVY_L1.rbxmx')[2]
def orth(r):u,s,v=np.linalg.svd(r);return u@v
def pose_at(t):
 right=next((i for i,row in enumerate(data) if row[0]>=t),len(data)-1)
 if right==0:return data[0][1]
 ta,a,_=data[right-1];tb,b,_=data[right];u=(t-ta)/(tb-ta)
 return {n:(B.mat_of(B.slerp(B.quat_of(orth(a[n][0])),B.quat_of(orth(b[n][0])),u)),a[n][1]*(1-u)+b[n][1]*u) for n in a}
ss=[];prev=None
for t in list(np.arange(0,data[-1][0],1/30))+[data[-1][0]]:
 p=pose_at(t)
 if prev is not None:ss.append(dict(t=float(t),joint=max((C.joint_angle(orth(prev[n][0]),orth(p[n][0])),n) for n in p)))
 prev=p
(out/'actual30hz_steps.json').write_text(json.dumps(ss,indent=2));print('actual30Hzmax',max(ss,key=lambda x:x['joint'][0]))
