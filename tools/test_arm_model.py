import sys,json,subprocess,types,copy,time,math,argparse,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'tools'))
parser=argparse.ArgumentParser(description='Contact, bounds, anchor and opt-in arm-planner mechanism checks')
parser.add_argument('--baseline', help='Optional Git ref for exact legacy default-output comparison')
args=parser.parse_args()
import arm_model as A,r15_body as B,mocap_retarget as M,preview_render as P,grip_fk as G
from grip_table import GRIPS
out=ROOT/'build/attack_join_diag/support_planner';out.mkdir(parents=True,exist_ok=True)
old=types.ModuleType('old_arm_model')
if args.baseline:exec(subprocess.check_output(['git','show',args.baseline+':tools/arm_model.py'],text=True),old.__dict__)
def dumps(x):return json.dumps(x,sort_keys=True)
def values(p):
 return {k:(*B.euler_of(r),*t) for k,(r,t) in p.items()}
report={'baseline':args.baseline}
for name,key in [('STANCE_ATK_SWEEP_L1',('FIXTURE_SWEEP','ONE')),('STANCE_HEAVY_IDLE',('FIXTURE_HEAVY','TWO'))]:
 if not args.baseline:continue
 frames=P.parse_clip(Path('assets/rbxm/animations')/(name+'.rbxmx'))[2];ps=[values(p) for _,p,_ in frames[:3]]
 rel=G.RA_NP@B.euler(*GRIPS[key]['rot']);w={'r_rel':rel,'locked':set(),'fixed':True}
 x=old.solve(ps,weapon=w);y=A.solve(ps,weapon=w);assert dumps(x)==dumps(y);report[name+'_default_exact']=True
# The mechanism fixture uses tracked reviewed idle only; it does not depend on scratch exports.
idle=P.parse_clip('assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx')[2][0][1]
ps=[values(idle)];fr=B.fk(idle);grip=GRIPS['FIXTURE_HEAVY','TWO'];rel=G.RA_NP@B.euler(*grip['rot'])
rotation=fr['RightHand'][0]@rel;palm=G.grip_point(fr,'Right');root=palm-rotation@np.array(grip['g'])
hands=[{'R':rotation.tolist(),'Right':palm.tolist(),'Left':(root+rotation[:,1]*-.15).tolist()}]
ref={side:{k:idle[side+k][0].tolist() for k in ('UpperArm','LowerArm','Hand')} for side in ('Right','Left')}
c={'grip':grip}
original=copy.deepcopy(hands[:1]*3);controls=A.support_hands(original,c['grip']['g'],{'min':-.9,'max':-.15});assert original==hands[:1]*3
w={'r_rel':rel,'locked':set(),'fixed':True,'rel':{'Right':rel,'Left':rel@B.ry(180)},'hands':controls,'anchors':{0:ref,2:ref}}
start=time.perf_counter();result=A.solve([ps[0]]*3,weapon=w,joint_continuity=True);report['synthetic_seconds']=time.perf_counter()-start
po,stats,arms=result;sg=stats['Left']['support_grip'];assert all(-.9-1e-5<=s['seat']<=-.15+1e-5 for s in sg);assert sg[1]['contact_residual']<1e-5
actual=B.fk(B.pose_mats(po[1]));actual_palm=actual['LeftHand'][1]+actual['LeftHand'][0]@np.array(B.BODY_EXACT['grip_from_wrist']);actual_error=float(np.linalg.norm(actual_palm-np.array(sg[1]['target'])));assert actual_error<1e-5
report['returned_pose_contact_error']=actual_error
report['nonarm_pose_values_exact']=all(po[i][k]==ps[0][k] for i in range(3) for k in ps[0] if 'Arm' not in k and 'Hand' not in k);assert report['nonarm_pose_values_exact']
report['literal_anchor_matrix_error']=max(float(np.max(np.abs(np.array(arms[i][side][k])-np.array(ref[side][k])))) for i in (0,2) for side in ('Right','Left') for k in ('UpperArm','LowerArm','Hand'));assert report['literal_anchor_matrix_error']<2e-6
report['synthetic_contact_and_anchors']=sg;report['synthetic_candidate_counts']=stats['Left']['candidate_counts'];report['input_unchanged']=controls==A.support_hands(original,c['grip']['g'],{'min':-.9,'max':-.15})
assert report['input_unchanged']
errors={}
for label,meta in [('axis',{'origin':[0,0,0],'axis':[0,0,0],'min':-1,'max':0,'preferred':-.5}),('bounds',{'origin':[0,0,0],'axis':[0,1,0],'min':0,'max':-1,'preferred':-.5}),('finite',{'origin':[float('nan'),0,0],'axis':[0,1,0],'min':-1,'max':0,'preferred':-.5})]:
 try:A.support_spec(meta)
 except ValueError as e:errors[label]=str(e)
 assert label in errors
for label,func in [('no_continuity',lambda:A.solve([ps[0]]*3,weapon=w)),('frame_count',lambda:A.solve([ps[0]],weapon=w,joint_continuity=True)),('partial_metadata',lambda:A.solve([ps[0]]*3,weapon=dict(w,hands=[controls[0],original[1],controls[2]]),joint_continuity=True))]:
 try:func()
 except ValueError as e:errors[label]=str(e)
 assert label in errors
spec=A.support_spec(dict(origin=[100,100,100],axis=[0,1,0],min=-1,max=0,preferred=-.5));assert A.support_seats(spec,np.zeros(3),np.eye(3))==[];errors['unreachable_hilt']='empty reachable interval'
# Two different valid elbow swivels retain exact same palm target but must respect the selected edge limit.
f=B.fk(B.pose_mats(ps[0])); mid=sg[1]; rh=B.fk(B.pose_mats(po[1]))['LeftHand'][0]
wrist=np.array(mid['target'])-rh@np.array(B.BODY_EXACT['grip_from_wrist'])
cs=A.arm_candidates('Left',f,B.primitives_world(f),wrist,rh,phis=[0.,10.,35.],strict_reach=True)
for candidate in cs:
 candidate['seat']=mid['seat'];candidate['psi']=0.;candidate['local_quats']=[B.quat_of(x) for x in (f['UpperTorso'][0].T@candidate['ru'],candidate['ru'].T@candidate['rf'],candidate['rf'].T@candidate['rh'])]
assert A.support_dp([[cs[0]],[cs[1]]],23)==[0,0]
assert A.support_dp([[cs[0]],[cs[2]]],23) is None
report['physical_same_contact_hard_limit']=A.support_dp([[cs[0]],[cs[2]]],23,minimax=True)
scored=A.arm_candidates('Left',f,B.primitives_world(f),wrist,rh,phis=[0.,10.,35.],strict_reach=True)
batch=A.arm_candidates('Left',f,B.primitives_world(f),wrist,rh,phis=[0.,10.,35.],strict_reach=True,score_clearance=False)
A.support_clearance_costs(batch,f,B.primitives_world(f));delta=max(abs(x['cost']-y['cost']) for x,y in zip(scored,batch));assert delta<1e-8
report['batch_clearance_cost_error']=delta
errors['missing_fields']=None
try:A.support_spec({})
except ValueError as e:errors['missing_fields']=str(e)
assert errors['missing_fields']
report['negative_probes']=errors
(out/'mechanism_proof.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
