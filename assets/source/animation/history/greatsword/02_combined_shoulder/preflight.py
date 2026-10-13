from pathlib import Path
import sys,json,math,itertools,numpy as np
sys.path.insert(0,'tools');import combat_rig as R,r15_body as B,arm_model as A,grip_fk as G
R.configure('FIXTURE_HEAVY');out=Path('build/greatsword_shoulder_combined');gfw=np.array(B.BODY_EXACT['grip_from_wrist'])
def candidates(gp,rw,side='Right',yaw=0,pitch=0):
 rt=B.ry(yaw)@B.rx(pitch);pose={'UpperTorso':(rt,np.zeros(3))};fr=B.fk(pose);rel=R.R_REL if side=='Right' else R.R_REL@B.ry(180)
 rh=rw@rel.T;w=np.array(gp)-rh@gfw
 cs=A.arm_candidates(side,fr,B.primitives_world(fr),w,rh)
 for c in cs:
  c['elev']=math.degrees(math.acos(np.clip(-(rt.T@c['ru']@np.array((0,-1,0)))[1],-1,1)));c['reach_abs']=float(np.linalg.norm(w-fr[side+'UpperArm'][1]))
 cs.sort(key=lambda c:c['cost']);return cs[0],cs
rows=[]
for gp,bl in itertools.product(itertools.product([.55,.75,.95],[1.95,2.1,2.25],[-.95,-1.15]),[(.25,.55,.79),(.4,.55,.73),(.55,.55,.63)]):
 y=R.unit(bl);down=np.array((0.,-1.,0.));edge=R.unit(down-(down@y)*y);rw=R.weapon_frame(y,edge,grip=gp)
 root=np.array(gp)-rw@np.array(R.GRIP_TWO['g']);left=root+rw@np.array((0,R.GRIP_TWO['left'],0));rr,cs=candidates(gp,rw,yaw=-20,pitch=-1.5);ll,cs=candidates(left,rw,'Left',-20,-1.5)
 def slim(c):return {k:float(c[k]) for k in ('elev','reach_abs','fl','dv','p','sh','cost','phi')}
 rows.append(dict(gp=gp,blade=bl,R=slim(rr),L=slim(ll),cost=rr['cost']+ll['cost']))
rows.sort(key=lambda c:c['cost']);(out/'carry_preflight.json').write_text(json.dumps(rows,indent=2));print('best carry',json.dumps(rows[:3],indent=2))
seats=[]
for gp,bl,roll in itertools.product([(1.15,2.35,.55),(1.25,2.25,.65),(1.05,2.5,.65)],[(.4,-.35,.85),(.55,-.35,.76),(.2,-.35,.91)],range(0,360,30)):
 rw=R.weapon_frame(R.unit(bl),(1,0,0))@B.ry(roll);rr,cs=candidates(gp,rw)
 seats.append(dict(gp=gp,blade=bl,roll=roll,r=rw.tolist(),**{k:float(rr[k]) for k in ('elev','reach_abs','fl','dv','p','sh','cost','phi')}))
seats.sort(key=lambda c:c['cost']);(out/'seat_preflight.json').write_text(json.dumps(seats,indent=2));print('best seat',json.dumps(seats[:3],indent=2))
