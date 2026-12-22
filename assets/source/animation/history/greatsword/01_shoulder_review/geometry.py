from pathlib import Path
import sys,json,math,numpy as np
sys.path.insert(0,'tools');import rig_diag as D, r15_body as B,grip_table as T,preview_render as P,grip_fk as G
out=Path('build/greatsword_shoulder');grip=T.GRIPS[('FIXTURE_HEAVY','TWO')];parts=T.parse_models()['FIXTURE_HEAVY']['parts'];blade=next(p for p in parts if p['name']=='Blade')
def sat(ca,ra,sa,cb,rb,sb):
 axes=[*ra.T,*rb.T]+[np.cross(a,b) for a in ra.T for b in rb.T];dist=cb-ca;best=-1e9
 for a in axes:
  n=np.linalg.norm(a)
  if n<1e-7:continue
  a=a/n;gap=abs(dist@a)-np.abs(ra.T@a)@(np.array(sa)/2)-np.abs(rb.T@a)@(np.array(sb)/2);best=max(best,float(gap))
 return best

def measure(p):
 fr=B.fk(p);rw,gp,root=D.weapon_axis(fr,grip);cb= root+rw@np.array(blade['offset']);ca,ra,sa=B.part_box_world(fr,'RightUpperArm')
 sd=sat(cb,rw,blade['size'],ca,ra,sa)
 down=np.array((0.,-1.,0.));proj=down-rw[:,1]*(down@rw[:,1]);proj/=np.linalg.norm(proj);edge=rw[:,0] if rw[1,0]<0 else -rw[:,0]
 error=math.degrees(math.acos(np.clip(edge@proj,-1,1)))
 lo=blade['offset'][1]-blade['size'][1]/2;hi=blade['offset'][1]+blade['size'][1]/2
 pts=[root+rw[:,1]*y+edge*blade['size'][0]/2 for y in np.linspace(lo,hi,621)]
 vals=[B.signed_distance(x,('shoulder','box',ca,ra,np.array(sa)/2))[0] for x in pts];i=int(np.argmin(vals))
 allboxes={}
 for part in parts:
  cp=root+rw@np.array(part['offset']);worst=(1e9,'')
  for body in B.PART_BOX:
   if body in ['LeftHand','RightHand']:continue
   cc,rr,ss=B.part_box_world(fr,body);gap=sat(cp,rw,part['size'],cc,rr,ss)
   if gap<worst[0]:worst=(gap,body)
  allboxes[part['name']]=worst
 return dict(shoulder_blade_sat_gap=sd,lower_edge_gap=float(vals[i]),lower_edge_point=[float(x) for x in pts[i]],edge_down_error_deg=error,all_part_sat=allboxes,left_seat_gap=G.left_gap((rw,root),grip,fr) if False else float(np.linalg.norm(root+rw@np.array((0,grip['left'],0))-G.grip_point(fr,'Left'))))
rows={}
for path in sorted((out/'clips').glob('*.rbxmx')):
 data=P.parse_clip(path)[2];samples=[dict(t=t,**measure(p)) for t,p,_ in data];rows[path.stem]=dict(min_shoulder_blade_sat=min(x['shoulder_blade_sat_gap'] for x in samples),min_lower_edge_gap=min(x['lower_edge_gap'] for x in samples),max_edge_down_error=max(x['edge_down_error_deg'] for x in samples),max_left_seat_gap=max(x['left_seat_gap'] for x in samples),samples=samples)
(out/'shoulder_geometry.json').write_text(json.dumps(rows,indent=2))
print(json.dumps({n:{k:v for k,v in r.items() if k!='samples'} for n,r in rows.items()},indent=2))
# Side/front contact closeup, old owner frame versus new matching frame.
old=P.parse_clip('assets/source/animation/history/greatsword/00_stance_draft/STANCE_HEAVY_LOCKON.rbxmx')[2];new=P.parse_clip(out/'clips/STANCE_HEAVY_LOCKON.rbxmx')[2]
P.render_frames([('PASS00 owner frame 1.37s',P.frame_pose(old,1.37)[0]),('PASS01 edge-down 1.37s',P.frame_pose(new,1.37)[0])],'FIXTURE_HEAVY',grip,str(out/'shoulder_before_after.png'),views=('front','side','iso'),title='Actual baked shoulder: edge orientation and offset',focus='hand',panel=3,dpi=120)
