from pathlib import Path
import sys,json
sys.path.insert(0,'tools');import preview_render as P
from PIL import Image,ImageOps,ImageDraw
out=Path('build/greatsword_attacks/correction1');ims=[]
for n,ts in [(1,[.374883,.499844]),(2,[.0312402,.718525,1.40581]),(3,[.0624805,.281162,.343643])]:
 f=out/f'L{n}_failure_contact.png';P.render_clip(out/'clips'/f'STANCE_ATK_HEAVY_L{n}.rbxmx','FIXTURE_HEAVY','TWO',f,times=ts,views=('front','side'),half=3.7,panel=2.6,dpi=110,title=f'L{n} correction1 FAILED: actual shoulder/arm/head geometry');ims.append(Image.open(f).convert('RGB'))
w=max(i.width for i in ims);h=sum(i.height for i in ims);sheet=Image.new('RGB',(w,h),'white');y=0
for im in ims:sheet.paste(im,(0,y));y+=im.height
sheet.save('docs/design/combat_motion/previews/motion/greatsword_2h_lights_correction01_contact.png')
g=Image.open('docs/design/combat_motion/previews/motion/greatsword_2h_lights_correction01.gif');frames=[]
for i in range(0,g.n_frames,max(1,g.n_frames//15)):
 g.seek(i);im=g.convert('RGB');im.thumbnail((420,320));frames.append(im.copy())
s=Image.new('RGB',(420*3,350*((len(frames)+2)//3)),'white')
for i,im in enumerate(frames):s.paste(im,(i%3*420,i//3*350));ImageDraw.Draw(s).text((i%3*420+5,i//3*350+320),f'chronological {i}',fill='black')
s.save(out/'chronological_review.png')
