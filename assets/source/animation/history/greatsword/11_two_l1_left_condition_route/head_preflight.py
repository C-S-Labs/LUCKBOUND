from pathlib import Path
import json,sys,numpy as np
sys.path.insert(0,'tools');import combat_rig as R,r15_body as B,grip_table as T
# Reuse measured SAT function only; no motion solving or source mutation.
text=Path('build/greatsword_attacks/metrics.py').read_text();exec(text[text.index('def sat('):text.index('for path in sorted')])
R.configure('FIXTURE_HEAVY');parts=T.parse_models()['FIXTURE_HEAVY']['parts'];rows={}
for fn in R.CLIPS[-3:-2]:
 c=fn();ss=[]
 for i,(rw,gp) in enumerate(c['weapon']):
  k=c['body'][i];h,tor=k['hips'],k['torso'];rh=B.ry(h[0])@B.rx(h[1])@B.rz(h[2]);rt=B.ry(tor[0])@B.rx(tor[1])@B.rz(tor[2]);neck=B.ry(k['head'][0])@B.rx(k['head'][1])@B.rz(k['head'][2]);fr=B.fk({'LowerTorso':(rh,np.array(k['hip_t'])),'UpperTorso':(rt,np.zeros(3)),'Head':(neck,np.zeros(3))});root=gp-rw@np.array(R.GRIP_TWO['g']);hr,hp,hs=B.part_box_world(fr,'Head');vals={q['name']:sat(root+rw@np.array(q['offset']),rw,q['size'],hr,hp,hs) for q in parts};ss.append(dict(t=i/30,head=vals))
 rows[c['name']]=dict(samples=ss,minHead=min(min(x['head'].values()) for x in ss))
Path('build/greatsword_attacks/route8_left_condition_guard/head_target_preflight.json').write_text(json.dumps(rows,indent=2));print({n:r['minHead'] for n,r in rows.items()})
