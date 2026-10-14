from pathlib import Path
import sys,json,numpy as np,math
sys.path.insert(0,'tools');import combat_rig as R,r15_body as B,clip_check as C
R.configure('FIXTURE_HEAVY');out=Path('build/greatsword_attacks');rows={}
for fn in R.CLIPS[-3:]:
 c=fn();samples=[]
 for i,h in enumerate(c['hands']):
  t=i/R.FPS;ks=c['body'];a,b=ks[0],ks[-1]
  for aa,bb in zip(ks,ks[1:]):
   if aa['t']<=t<=bb['t']:a,b=aa,bb;break
  u=(t-a['t'])/(b['t']-a['t']) if b['t']!=a['t'] else 0
  blend=lambda k:np.array(a[k])*(1-u)+np.array(b[k])*u
  hips,tor,hip=blend('hips'),blend('torso'),blend('hip_t');rh=B.ry(hips[0])@B.rx(hips[1])@B.rz(hips[2]);rt=B.ry(tor[0])@B.rx(tor[1])@B.rz(tor[2]);fr=B.fk({'LowerTorso':(rh,hip),'UpperTorso':(rt,np.zeros(3))})
  samples.append(dict(t=t,reachR=float(np.linalg.norm(np.array(h['Right'])-fr['RightUpperArm'][1])),reachL=float(np.linalg.norm(np.array(h['Left'])-fr['LeftUpperArm'][1])),turn=C.joint_angle(c['weapon'][i-1][0],c['weapon'][i][0]) if i else 0))
 rows[c['name']]=samples
(out/'target_preflight.json').write_text(json.dumps(rows,indent=2))
for n,r in rows.items():print(n,'reach R/L',max(x['reachR'] for x in r),max(x['reachL'] for x in r),'turn',max(x['turn'] for x in r))
