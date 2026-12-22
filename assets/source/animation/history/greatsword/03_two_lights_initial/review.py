from pathlib import Path
import sys,json,math,numpy as np
from PIL import Image
sys.path.insert(0,'tools');import preview_render as P,grip_table as T,grip_fk as G,r15_body as B
out=Path('build/greatsword_attacks');preview=Path('docs/design/combat_motion/previews/motion');canvas=Image.new('RGB',(1540,1320),'white');samples=[[0,.375,.503,.537,1.03,1.55,1.81193],[0,.30,.501,.80,1.125,1.57,1.90565],[0,.18,.332,.50,.875,1.28,1.59325]]
for i in [1,2,3]:
 data=P.parse_clip(out/f'clips/STANCE_ATK_HEAVY_L{i}.rbxmx')[2];path=out/f'L{i}_contact_sheet.png';P.render_frames([(f'L{i} {t:.3f}s',P.frame_pose(data,t)[0]) for t in samples[i-1]],'FIXTURE_HEAVY',T.GRIPS['FIXTURE_HEAVY','TWO'],str(path),views=('front','side'),title=f'GREATSWORD TWO L{i}: initial failed draft',half=4.8,panel=2.2,dpi=100);im=Image.open(path).convert('RGB').resize((1540,440));canvas.paste(im,(0,(i-1)*440))
canvas.save(preview/'greatsword_2h_lights_initial01_contact.png')
gif=Image.open(preview/'greatsword_2h_lights_initial01.gif');canvas=Image.new('RGB',(1320,990),'white')
for k in range(18):
 gif.seek(round((gif.n_frames-1)*k/17));tile=gif.convert('RGB').resize((220,330));canvas.paste(tile,((k%6)*220,(k//6)*330))
canvas.save(out/'gif_chronological_review.png')
rows={};times=[(.47,.10,.30,.23,1.15,1.1,.82),(.435,.135,.30,.22,1.0,1.2,.90),(.265,.10,.14,.21,1.1,None,None)]
for i,(start,active,ss,sd,dist,ct,co) in enumerate(times,1):
 data=P.parse_clip(out/f'clips/STANCE_ATK_HEAVY_L{i}.rbxmx')[2];duration=data[-1][0];gp=dict(T.GRIPS['FIXTURE_HEAVY','TWO']);angles=[];reach=[]
 for t in [start,start+active]:
  fr=B.fk(P.frame_pose(data,t)[0]);r,p=G.weapon_world(fr,gp);tip=p+r@np.array((0,7.3,0));angles.append(G.azimuth(tip));reach.append(float(np.linalg.norm(tip[[0,2]])))
 rows[f'HEAVY_L{i}']=dict(ClipSeconds=duration,Timeline=dict(StartupSeconds=start,ActiveSeconds=active,RecoverySeconds=duration-start-active),Combo=dict(OpenAt=co,TransitionAt=ct/1.067) if ct else None,Movement=dict(SpeedMultiplier=0,Face=True,StepStartAt=ss/1.067,StepSeconds=sd/1.067,StepSpeed=dist/sd*1.067),Delivery=dict(Kind='SWEEP',Reach=9.5,Height=6.5 if i<3 else 7,StartAngle=angles[0],EndAngle=angles[1],BladeWidthDegrees=40 if i<3 else 30),MeasuredActiveTipReachXZ=reach,Notes='DRAFT ONLY: measured baked window proposal; fails join/anatomy/clearance, do not treat as accepted. Existing stamina/damage can be retained; split TWO/ONE movesets.')
(out/'moveset_proposal.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
