from pathlib import Path
exec(Path('build/greatsword_shoulder_combined/preflight.py').read_text().split('rows=[]')[0])
def sat(ca,ra,sa,cb,rb,sb):
 axes=[*ra.T,*rb.T]+[np.cross(a,b) for a in ra.T for b in rb.T];d=cb-ca;best=-1e9
 for a in axes:
  n=np.linalg.norm(a)
  if n<1e-7:continue
  a=a/n;best=max(best,float(abs(d@a)-np.abs(ra.T@a)@(np.array(sa)/2)-np.abs(rb.T@a)@(np.array(sb)/2)))
 return best
rows=[]
bl=R.unit((.55,.55,.63));down=np.array((0.,-1.,0.));edge=R.unit(down-(down@bl)*bl)
for gp in itertools.product([.4,.46,.55],[2.18,2.22,2.26,2.3],[-1.0,-1.06,-1.12]):
 rw=R.weapon_frame(bl,edge,grip=gp);c,cs=candidates(gp,rw,yaw=-20,pitch=-1.5);rt=B.ry(-20)@B.rx(-1.5)
 pp={'UpperTorso':(rt,np.array((0,-.04,0))),'RightUpperArm':(rt.T@c['ru'],np.zeros(3)),'RightLowerArm':(c['ru'].T@c['rf'],np.zeros(3)),'RightHand':(c['rf'].T@c['rh'],np.zeros(3))};fr=B.fk(pp);ca,ra,sa=B.part_box_world(fr,'RightUpperArm');root=np.array(gp)-rw@np.array(R.GRIP_TWO['g']);gap=sat(root+rw@np.array((0,4.2,0)),rw,(.9,6.2,.2),ca,ra,sa)
 rows.append(dict(gp=gp,sat=gap,cost=c['cost'],elev=c['elev'],wrist=c['dv']))
rows.sort(key=lambda r:abs(r['sat']-.025));print('near contact',json.dumps(rows[:5],indent=2));(out/'carry_contact_preflight.json').write_text(json.dumps(rows,indent=2))
seats=[]
for gp,bl,roll in itertools.product([(1.3,2.2,.5),(1.35,2.25,.55),(1.25,2.25,.4)],[(.4,-.35,.85),(.2,-.35,.91)],range(90,181,15)):
 rw=R.weapon_frame(R.unit(bl),(1,0,0))@B.ry(roll);c,cs=candidates(gp,rw)
 cs=[c for c in cs if c['elev']<=95 and c['reach_abs']<=1.82 and abs(c['fl'])<=70 and abs(c['dv'])<=32 and abs(c['p'])<=85 and abs(c['sh'])<=88]
 if cs:
  c=min(cs,key=lambda c:c['cost']);seats.append(dict(gp=gp,blade=bl,roll=roll,r=rw.tolist(),**{k:float(c[k]) for k in ('elev','reach_abs','fl','dv','p','sh','cost','phi')}))
seats.sort(key=lambda c:c['cost']);(out/'seat_feasible_preflight.json').write_text(json.dumps(seats,indent=2));print('feasible seat',json.dumps(seats[:2],indent=2))
