from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'tools');import combat_rig as R,r15_body as B,arm_model as A,clip_check as C
R.configure('FIXTURE_HEAVY');out=Path('build/greatsword_attacks/route8_left_condition_guard');rows={}
for fn in R.CLIPS[-3:-2]:
 c=fn();ss=[]
 for i,h in enumerate(c['hands']):
  k=c['body'][i];hips,tor=k['hips'],k['torso'];rh=B.ry(hips[0])@B.rx(hips[1])@B.rz(hips[2]);rt=B.ry(tor[0])@B.rx(tor[1])@B.rz(tor[2]);fr=B.fk({'LowerTorso':(rh,np.array(k['hip_t'])),'UpperTorso':(rt,np.zeros(3))});rw=np.array(h['R']);q={}
  for side in ['Right','Left']:
   rel=R.R_REL if side=='Right' else R.R_REL@B.ry(180);values=[]
   for psi in ([0] if side=="Right" and i in {int(x) for x in c.get("fixed","").split(",") if x} else range(0,360,15)):
    if side=='Right' and i in c['locked'] and min(abs(((psi-z+180)%360)-180) for z in [0,180])>15:continue
    hand=rw@B.ry(psi)@rel.T;w=np.array(h[side])-hand@np.array(B.BODY_EXACT['grip_from_wrist']);v,lo,hi=A.wrist_reach(side,fr,w);values.append((v,psi,lo<=v<=hi))
   q[side]=dict(min=min(v[0] for v in values),max=max(v[0] for v in values),legal=[v[1] for v in values if v[2]])
  ss.append(dict(frame=i,t=i/30,wrists=q,turn=C.joint_angle(c['weapon'][i-1][0],c['weapon'][i][0]) if i else 0))
 rows[c['name']]=ss
 print(c['name'],'unreachable',[(s['frame'],s['t'],side,round(s['wrists'][side]['min'],5),round(s['wrists'][side]['max'],5)) for s in ss for side in ['Right','Left'] if not s['wrists'][side]['legal']],'turn',max(s['turn'] for s in ss))
(out/'wrist_preflight.json').write_text(json.dumps(rows,indent=2))
