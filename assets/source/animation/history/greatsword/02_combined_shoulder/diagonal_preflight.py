from pathlib import Path
exec(Path('build/greatsword_shoulder_combined/preflight.py').read_text().split('rows=[]')[0])
rows=[]
for gp,bl,roll in itertools.product([(1.25,2.25,.7),(1.25,2.3,.65),(1.4,2.3,.65)],[(-.65,-.65,.3),(-.7,-.6,.35),(-.75,-.55,.3)],range(0,360,15)):
 rw=R.weapon_frame(R.unit(bl),(1,0,0))@B.ry(roll);c,cs=candidates(gp,rw)
 cs=[c for c in cs if c['elev']<=95 and c['reach_abs']<=1.82 and abs(c['fl'])<=70 and abs(c['dv'])<=32 and abs(c['p'])<=85 and abs(c['sh'])<=88]
 if cs:
  c=min(cs,key=lambda c:c['cost']);rows.append(dict(gp=gp,blade=bl,roll=roll,r=rw.tolist(),**{k:float(c[k]) for k in ('elev','reach_abs','fl','dv','p','sh','cost','phi')}))
rows.sort(key=lambda c:c['cost']);(out/'seat_back_diagonal_preflight.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[:2],indent=2))
