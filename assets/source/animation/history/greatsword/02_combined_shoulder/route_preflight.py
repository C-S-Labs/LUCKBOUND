from pathlib import Path
exec(Path('build/greatsword_shoulder_combined/preflight.py').read_text().split('rows=[]')[0])
rows={}
for fn in R.CLIPS:
 c=fn()
 if not c.get('arm_continuity'):continue
 samples=[]
 for i,h in enumerate(c['hands']):
  t=i/R.FPS;ks=c['body'];a,b=ks[0],ks[-1]
  for aa,bb in zip(ks,ks[1:]):
   if aa['t']<=t<=bb['t']:a,b=aa,bb;break
  u=(t-a['t'])/(b['t']-a['t']) if b['t']!=a['t'] else 0;tor=np.array(a['torso'])*(1-u)+np.array(b['torso'])*u
  cand,cs=candidates(h['Right'],np.array(h['R']),yaw=tor[0],pitch=tor[1]);feasible=[z for z in cs if z['elev']<=95 and z['reach_abs']<=1.82 and abs(z['fl'])<=70 and abs(z['dv'])<=32 and abs(z['p'])<=85 and abs(z['sh'])<=88]
  samples.append(dict(t=t,grip=h['Right'],feasible_count=len(feasible),**{k:float(cand[k]) for k in ['elev','reach_abs','fl','dv','p','sh','cost']}))
 rows[c['name']]=samples
(out/'route_preflight.json').write_text(json.dumps(rows,indent=2))
for n,r in rows.items():print(n,'infeasible targets',sum(x['feasible_count']==0 for x in r),'max best elevation',max(x['elev'] for x in r),'maxreach',max(x['reach_abs'] for x in r))
