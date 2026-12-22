from pathlib import Path
import sys,json,math,numpy as np
sys.path.insert(0,'tools');import preview_render as P,r15_body as B,rig_diag as D,clip_check as C,grip_table as T,grip_fk as G
out=Path('build/greatsword_attacks/correction2');grip=dict(T.GRIPS['FIXTURE_HEAVY','TWO'],left=-.15);geom=D.geometry('FIXTURE_HEAVY',grip);parts=T.parse_models()['FIXTURE_HEAVY']['parts'];rows={};cache={};setup=json.loads((out/'rig_setup.json').read_text());clips={c['name']:c for c in setup['clips']}
def sat(ca,ra,sa,cb,rb,sb):
 best=-1e9;dist=cb-ca
 for a in [*ra.T,*rb.T]+[np.cross(a,b) for a in ra.T for b in rb.T]:
  n=np.linalg.norm(a)
  if n<1e-7:continue
  a=a/n;best=max(best,float(abs(dist@a)-np.abs(ra.T@a)@(np.array(sa)/2)-np.abs(rb.T@a)@(np.array(sb)/2)))
 return best
for path in sorted((out/'clips').glob('*.rbxmx')):
 data=P.parse_clip(path)[2];cache[path.stem]=data;ss=[];prev=None;pt=None;pr=None
 for t,p,_ in data:
  fr=B.fk(p);rw,gp,root=D.weapon_axis(fr,grip);tip=root+rw@np.array((0,7.3,0));step=max(C.joint_angle(prev[x][0],p[x][0]) for x in D.ARMS) if prev else 0;turn=C.joint_angle(pr,rw) if pr is not None else 0
  elev=[];reach=[]
  for side in ['Right','Left']:
   ua=p[side+'UpperArm'][0];elev.append(math.degrees(math.acos(np.clip(-(ua@np.array((0,-1,0)))[1],-1,1))));reach.append(float(np.linalg.norm(G.grip_point(fr,side)-fr[side+'UpperArm'][1])))
  seat=clips[path.stem]['left_offsets'][len(ss)];trueleft=root+rw@np.array((0,seat,0));lgap=float(np.linalg.norm(G.grip_point(fr,'Left')-trueleft));hr,hp,hs=B.part_box_world(fr,'Head');headclear=min(sat(root+rw@np.array(q['offset']),rw,q['size'],hr,hp,hs) for q in parts)
  exact={}
  for q in parts:
   best=(1e9,'')
   for body in B.PART_BOX:
    if body.endswith('Hand'):continue
    ca,ra,sa=B.part_box_world(fr,body);v=sat(root+rw@np.array(q['offset']),rw,q['size'],ca,ra,sa)
    if v<best[0]:best=(v,body)
   exact[q['name']]=best
  tilt=math.degrees(math.acos(np.clip(fr['Head'][0][:,1]@np.array((0,1,0)),-1,1)));headforward=fr['Head'][0]@np.array((0,0,-1));yaw=math.degrees(math.atan2(headforward[0],-headforward[2]));legyaw=max(abs(math.degrees(math.atan2(p[side+'UpperLeg'][0][0,2],p[side+'UpperLeg'][0][2,2]))) for side in ['Left','Right'])
  ss.append(dict(t=t,armstep=step,turn=turn,elev=max(elev),reachR=reach[0],reachL=reach[1],lgap=lgap,headSAT=headclear,headtilt=tilt,headyaw=yaw,legyaw=legyaw,tip=tip.tolist(),axis=rw[:,1].tolist(),edge=rw[:,0].tolist(),speed=float(np.linalg.norm(tip-pt)/(t-data[len(ss)-1][0])) if pt is not None else 0,exact=exact,rawblade=D._clearance(fr,grip,geom)[0],rawhilt=D._clearance(fr,grip,geom,hilt=True)[0]))
  prev=p;pt=tip;pr=rw
 bounds=(.38,.6) if path.stem.endswith('L1') else ((.31,.79) if path.stem.endswith('L2') else (.23,.41))
 contact=min([x for x in ss if bounds[0]<=x['t']<=bounds[1]],key=lambda x:abs(x['axis'][0])+max(0,abs(x['axis'][1])-.05)*.8+max(0,x['axis'][2]+.85)*10)
 peak=max([x for x in ss if bounds[0]<=x['t']<=bounds[1]],key=lambda x:x['speed'])
 rows[path.stem]=dict(samples=ss,contact=contact,peak=peak,maxima={k:max(x[k] for x in ss) for k in ['armstep','turn','elev','reachR','reachL','lgap','headtilt','legyaw']},minima={k:min(x[k] for x in ss) for k in ['headSAT','rawblade','rawhilt']},exact_minima={q['name']:min((x['exact'][q['name']][0],x['exact'][q['name']][1],x['t']) for x in ss) for q in parts})
idle=P.parse_clip('assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx')[2][0][1]
def join(a,b):
 return dict(max_joint_deg=max(C.joint_angle(a[n][0],b[n][0]) for n in a if n in b),max_translation=max(float(np.linalg.norm(a[n][1]-b[n][1])) for n in a if n in b),legs_deg=max(C.joint_angle(a[n][0],b[n][0]) for n in a if 'Leg' in n or 'Foot' in n),max_matrix_diff=max(float(np.max(np.abs(a[n][0]-b[n][0]))) for n in a if n in b))
joins={'L1_idle_entry':join(cache['STANCE_ATK_HEAVY_L1'][0][1],idle)}
for i in [1,2,3]:joins[f'L{i}_idle_end']=join(cache[f'STANCE_ATK_HEAVY_L{i}'][-1][1],idle)
for i,t in [(2,31/30),(3,35/30)]:
 prev=cache[f'STANCE_ATK_HEAVY_L{i-1}'];expected=P.frame_pose(prev,t/1.067)[0];joins[f'L{i}_chain']=join(cache[f'STANCE_ATK_HEAVY_L{i}'][0][1],expected)
rows['_joins']=joins;(out/'metrics.json').write_text(json.dumps(rows,indent=2))
print(json.dumps({n: {k:v for k,v in r.items() if k not in ['samples','contact','peak']} | {'contact':r['contact']['t'],'peak_t':r['peak']['t'],'peak_speed':r['peak']['speed']} for n,r in rows.items() if n!='_joins'},indent=2));print('joins',json.dumps(joins,indent=2))
