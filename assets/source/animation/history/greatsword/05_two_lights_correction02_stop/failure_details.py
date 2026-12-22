from pathlib import Path
import json,sys,math,numpy as np
sys.path.insert(0,'tools');import preview_render as P,r15_body as B,clip_check as C,grip_fk as G
out=Path('build/greatsword_attacks/correction2');m=json.loads((out/'metrics.json').read_text());setup=json.loads((out/'rig_setup.json').read_text());result={}
def ortho(r):u,s,v=np.linalg.svd(r);return u@v
def angle(a,b):return C.joint_angle(ortho(a),ortho(b))
def anatomy(p):
 r={}
 for side in ['Right','Left']:
  tw,fl,dv=C._wrist_angles(p[side+'Hand'][0]);tf=((C._twist_about_y(p[side+'LowerArm'][0])+tw+180)%360)-180;sh=C._twist_about_y(p[side+'UpperArm'][0]);r[side]=dict(flex=abs(fl),dev=abs(dv),forearm=abs(tf),shoulder=abs(sh))
 return r
idle=P.parse_clip('assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx')[2][0][1];result['protected_idle_anatomy']=anatomy(idle)
for name,r in m.items():
 if name.startswith('_'):continue
 data=P.parse_clip(out/'clips'/f'{name}.rbxmx')[2];clip=next(x for x in setup['clips'] if x['name']==name);rr={}
 for k in ['armstep','turn','elev','lgap','headtilt']:
  ix=max(range(len(r['samples'])),key=lambda i:r['samples'][i][k]);rr[k]=dict(frame=ix,t=r['samples'][ix]['t'],value=r['samples'][ix][k])
 ix=min(range(len(r['samples'])),key=lambda i:r['samples'][i]['headSAT']);rr['headSAT']=dict(frame=ix,t=r['samples'][ix]['t'],value=r['samples'][ix]['headSAT'])
 rr['interior_headSAT']=min(x['headSAT'] for x in r['samples'][1:-1]);rr['anatomy_maxima']={}
 for side in ['Right','Left']:
  rr['anatomy_maxima'][side]={k:max((dict(value=anatomy(p)[side][k],frame=i,t=t) for i,(t,p,_) in enumerate(data)),key=lambda x:x['value']) for k in ['flex','dev','forearm','shoulder']}
 ix=rr['lgap']['frame'];t,p,_=data[ix];f=B.fk(p);target=clip['hands'][ix];targets={}
 for side in ['Right','Left']:
  # actual solved hand roll determines wrist offset, not a hypothetical keyed roll.
  rh=f[side+'Hand'][0];w=np.array(target[side])-rh@np.array(setup['grip_from_wrist']);off=B.BODY_EXACT['offset'];d=np.array(off[side+'LowerArm']);fore=-off[side+'Hand'][1];maxlen=np.linalg.norm(d+np.array((0,-fore,0)))
  targets[side]=dict(target_wrist_distance=float(np.linalg.norm(w-f[side+'UpperArm'][1])),mechanical_max=float(maxlen),palm_error=float(np.linalg.norm(G.grip_point(f,side)-target[side])))
 rr['worst_gap_wrist_targets']=targets
 rr['step_joint_detail']=sorted([dict(joint=n,deg=angle(data[rr['armstep']['frame']-1][1][n][0],data[rr['armstep']['frame']][1][n][0])) for n in data[0][1]],key=lambda x:-x['deg'])[:4]
 # Damage windows contain the entire fast contact stroke, not just favorable orientation samples.
 lo,hi={'STANCE_ATK_HEAVY_L1':(.405,.565),'STANCE_ATK_HEAVY_L2':(.405,.59),'STANCE_ATK_HEAVY_L3':(.265,.405)}[name]
 C.GRIPS[('FIXTURE_HEAVY','TWO')]['left']=-.15
 try:
  ck=C.check_clip(out/'clips'/f'{name}.rbxmx',weapon='FIXTURE_HEAVY',grip='TWO',two=True,timeline=(lo,hi-lo,data[-1][0]-hi),kind='SWEEP',idle='assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx',edge_first=True)
  rr['checker']=ck
 except Exception as e:rr['checker_error']=repr(e)
 result[name]=rr
cache={n:P.parse_clip(out/'clips'/f'{n}.rbxmx')[2] for n in m if not n.startswith('_')}
def join(a,b):return dict(deg=max(angle(a[n][0],b[n][0]) for n in a if n in b),matrix=max(float(np.max(np.abs(a[n][0]-b[n][0]))) for n in a if n in b))
result['normalized_joins']={'entry':join(cache['STANCE_ATK_HEAVY_L1'][0][1],idle)}
for i in [1,2,3]:result['normalized_joins'][f'end{i}']=join(cache[f'STANCE_ATK_HEAVY_L{i}'][-1][1],idle)
for i,t in [(2,31/30),(3,35/30)]:result['normalized_joins'][f'chain{i}']=join(cache[f'STANCE_ATK_HEAVY_L{i}'][0][1],P.frame_pose(cache[f'STANCE_ATK_HEAVY_L{i-1}'],t/1.067)[0])
(out/'failure_details.json').write_text(json.dumps(result,indent=2,default=str));print(json.dumps(result,indent=2,default=str))
