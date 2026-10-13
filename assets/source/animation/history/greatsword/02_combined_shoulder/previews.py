from pathlib import Path
import sys, json, numpy as np, shutil, xml.etree.ElementTree as E
sys.path.insert(0,'tools')
import preview_render as P, preview_motion as M, r15_body as B, combat_rig as R, rig_diag as D, grip_table as T
P.VIEWS['rear']=((0.,0.,-1.),(0.,1.,0.)); R.configure('FIXTURE_HEAVY'); out=Path('build/greatsword_shoulder_combined'); pd=out/'preview_clips';pd.mkdir(exist_ok=True)
G=T.GRIPS[('FIXTURE_HEAVY','TWO')];geom=D.geometry('FIXTURE_HEAVY',G)
h=json.loads((out/'holster.json').read_text())
seatR=B.rx(h['rotation'][0])@B.ry(h['rotation'][1])@B.rz(h['rotation'][2])
def sample(data,t):
 i=min(range(len(data)),key=lambda i:abs(data[i][0]-t));return data[i][1]
def mix(a,b,u):
 return {x:(B.mat_of(B.slerp(B.quat_of(a.get(x,(np.eye(3),np.zeros(3)))[0]),B.quat_of(b.get(x,(np.eye(3),np.zeros(3)))[0]),u)), a.get(x,(np.eye(3),np.zeros(3)))[1]*(1-u)+b.get(x,(np.eye(3),np.zeros(3)))[1]*u) for x in set(a)|set(b)}
def write(name,frames):
 template=E.parse(out/'clips/STANCE_HEAVY_IDLE.rbxmx'); seq=template.getroot().find('Item');base=seq.find('Item')
 for k in list(seq.findall('Item')):seq.remove(k)
 seq.find('Properties/string').text=name
 for i,p in enumerate(frames):
  k=E.fromstring(E.tostring(base));k.find('Properties/float').text=str(i/30)
  for n in k.iter('Item'):
   props=n.find('Properties')
   if props is None:continue
   sn=props.find('string');cf=props.find('CoordinateFrame')
   if cf is None:continue
   rot,t=p.get(sn.text,(np.eye(3),np.zeros(3)))
   for j,v in enumerate(t):cf.find('XYZ'[j]).text=str(float(v))
   for a in range(3):
    for b in range(3):cf.find('R%d%d'%(a,b)).text=str(float(rot[a,b]))
   props.find('float').text='1'
  seq.append(k)
 template.write(pd/(name+'.rbxmx'),encoding='utf-8')
cache={s:P.parse_clip(out/f'clips/STANCE_HEAVY_{s}.rbxmx')[2] for s in ['WALK','RUN','SPRINT']}
gaits={s:P.parse_clip(Path('assets/rbxm/animations')/(name+'.rbxmx'))[2] for s,name in [('WALK','WalkForward'),('RUN','RunForward'),('SPRINT','Sprint')]}
phase={'WALK':.195,'RUN':.375,'SPRINT':.412}
period={'WALK':1.2,'RUN':.68,'SPRINT':.53}
def compose(s,t):
 d=cache[s];gd=gaits[s];u=t/period[s]%1
 p=dict(sample(gd,((u+phase[s])%1)*gd[-1][0]));p.update(sample(d,u*d[-1][0]));return p
for s in cache:write('HEAVY_'+s+'_GAIT',[compose(s,i/30) for i in range(round(2*period[s]*30)+1)])
frames=[]
for i in range(151):
 t=i/30
 if t<1.5:p=compose('WALK',t)
 elif t<1.85:p=mix(compose('WALK',t),compose('RUN',t),(t-1.5)/.35)
 elif t<3:p=compose('RUN',t)
 elif t<3.35:p=mix(compose('RUN',t),compose('SPRINT',t),(t-3)/.35)
 else:p=compose('SPRINT',t)
 frames.append(p)
write('HEAVY_CARRY_TRANSITIONS',frames)
for s in ['IDLE','EQUIP','UNEQUIP']:shutil.copyfile(out/f'clips/STANCE_HEAVY_{s}.rbxmx',pd/f'STANCE_HEAVY_{s}.rbxmx')
lock=P.parse_clip(out/'clips/STANCE_HEAVY_LOCKON.rbxmx')[2]
lockframes=[]
for i in range(37):
    base=dict(sample(gaits['WALK'],((i/30/1.2+.195)%1)*gaits['WALK'][-1][0]));base.update(sample(lock,i/30%2));lockframes.append(base)
write('STANCE_HEAVY_LOCKON',lockframes)
visible={};orig=P.weapon_faces;origRF=P.render_frames;holstered=False

def faces(fr,weapon,grip):
 if not holstered:return orig(fr,weapon,grip)
 rr,rp=fr[h['part']];r=rr@seatR;root=rp+rr@(np.array(B.PART_BOX[h['part']][1])+np.array(h['position']));w=(r,root);f=[]
 for part in T.parse_models()[weapon]['parts']:
  centre=root+r@np.array(part['offset']);color=P.COLORS.get(part['color'],(.7,.7,.7));f+=P._box_faces(centre,r,part['size'],{'x':color,'y':color,'z':color})
 return f,w

def rf(poses,*args,**kw):
 global holstered
 label=poses[-1][0];t=float(label.rsplit(' ',1)[-1][:-1]);holstered=('HEAVY_EQUIP' in label and t<h['draw_swap']) or ('HEAVY_UNEQUIP' in label and t>=h['sheathe_swap'])
 return origRF(poses,*args,half=7,**kw)
P.weapon_faces=faces;P.render_frames=rf
# Actual visible blade/hilt throughout swap windows, and blended gait carries.
for name in ['STANCE_HEAVY_EQUIP','STANCE_HEAVY_UNEQUIP','HEAVY_CARRY_TRANSITIONS']:
 data=P.parse_clip(pd/(name+'.rbxmx'))[2];row={'clearance':1e9,'hilt':1e9,'turn':0.};pr=None
 for t,p,_ in data:
  fr=B.fk(p);holstered=(name.endswith('EQUIP') and not name.endswith('UNEQUIP') and t<h['draw_swap']) or (name.endswith('UNEQUIP') and t>=h['sheathe_swap'])
  r,root=faces(fr,'FIXTURE_HEAVY',G)[1];prims=B.primitives_world(fr)
  if pr is not None:row['turn']=max(row['turn'],D.CC.joint_angle(pr,r))
  pr=r
  for field in ['clearance','hilt']:
   best=1e9;bn=''
   for part in geom['hilt' if field=='hilt' else 'profile']:
    for y in np.linspace(part['lo'],part['hi'],max(2,round((part['hi']-part['lo'])/.3)+1)):
     pt=root+r@np.array((part['offset'][0],y,part['offset'][2]));radius=part['radius'];skip=[]
     if not holstered:
      for side in ['Right','Left']:
       if np.linalg.norm(pt-D.G.grip_point(fr,side))<D.G.HAND_ZONE+radius:skip.extend([side+'Hand',side+'Forearm'])
     c=B.clearance([pt],[radius],prims,skip=tuple(skip))
     if c[0]<best:best=c[0];bn=c[2]
   if best<row[field]:row[field]=float(best);row[field+'_at']=[t,bn]
 visible[name]=row
(out/'visible_diagnostics.json').write_text(json.dumps(visible,indent=2));print(json.dumps(visible,indent=2))
preview=Path('docs/design/combat_motion/previews/motion').resolve()
M.main(['greatsword_shoulder_pass02','STANCE_HEAVY_IDLE','HEAVY_WALK_GAIT','HEAVY_RUN_GAIT','HEAVY_SPRINT_GAIT','STANCE_HEAVY_LOCKON','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str(pd),'--out-dir',str(preview),'--title','GREATSWORD pass02: edge down above shoulder'])
M.main(['greatsword_shoulder_endpoints_pass02','STANCE_HEAVY_EQUIP','STANCE_HEAVY_UNEQUIP','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str(pd),'--out-dir',str(preview),'--slow','2','--title','GREATSWORD pass02 over-shoulder route'])
M.main(['greatsword_shoulder_gait_pass02','HEAVY_CARRY_TRANSITIONS','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str(pd),'--out-dir',str(preview),'--slow','2','--title','GREATSWORD pass02: walk to run to sprint'])
