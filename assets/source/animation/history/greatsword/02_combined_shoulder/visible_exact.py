from pathlib import Path
import json,sys,numpy as np
exec(Path('build/greatsword_shoulder_combined/previews.py').read_text().split("preview=Path(")[0])
exec(Path('build/greatsword_shoulder_combined/geometry.py').read_text().split('rows={}')[0])
rows={}
for name in ['STANCE_HEAVY_EQUIP','STANCE_HEAVY_UNEQUIP']:
 samples=[]
 for t,p,_ in P.parse_clip(out/'clips'/(name+'.rbxmx'))[2]:
  fr=B.fk(p);holstered=(name.endswith('EQUIP') and not name.endswith('UNEQUIP') and t<h['draw_swap']) or (name.endswith('UNEQUIP') and t>=h['sheathe_swap']);rw,root=faces(fr,'FIXTURE_HEAVY',T.GRIPS['FIXTURE_HEAVY','TWO'])[1]
  gaps={}
  for part in parts:
   best=(1e9,'')
   for body in B.PART_BOX:
    if body in ['LeftHand','RightHand']:continue
    ca,ra,sa=B.part_box_world(fr,body);gap=sat(root+rw@np.array(part['offset']),rw,part['size'],ca,ra,sa)
    if gap<best[0]:best=(gap,body)
   gaps[part['name']]=best
  swap=h['draw_swap'] if name.endswith('EQUIP') and not name.endswith('UNEQUIP') else h['sheathe_swap'];seatRbody,seatP=fr[h['part']];seatroot=seatP+seatRbody@(np.array(B.PART_BOX[h['part']][1])+np.array(h['position']));seatpalm=seatroot+seatRbody@seatR@np.array(T.GRIPS['FIXTURE_HEAVY','TWO']['g'])
  samples.append(dict(t=t,holstered=holstered,parts=gaps,seat_palm_gap=float(np.linalg.norm(D.G.grip_point(fr,'Right')-seatpalm))))
 rows[name]=dict(samples=samples,minima={part:min((x['parts'][part][0],x['parts'][part][1],x['t'],x['holstered']) for x in samples) for part in gaps},swap_contact=min(samples,key=lambda x:abs(x['t']-swap)))
(out/'visible_exact_geometry.json').write_text(json.dumps(rows,indent=2));print(json.dumps({n:{k:v for k,v in r.items() if k!='samples'} for n,r in rows.items()},indent=2))
