from pathlib import Path
import sys,json
sys.path.insert(0,'tools');import preview_render as P
from PIL import Image,ImageDraw
out=Path('build/greatsword_attacks/route8_left_condition_guard');P.render_clip(out/'clips/STANCE_ATK_HEAVY_L1.rbxmx','FIXTURE_HEAVY','TWO','docs/design/combat_motion/previews/motion/greatsword_2h_L1_route08_contact.png',times=[0,.0624805,.593565,1.7666667],views=('front','side'),half=3.7,panel=2.6,dpi=110,title='GREATSWORD TWO L1 route6 FAILED: held baseline / roll / torso intersection / exit')
g=Image.open('docs/design/combat_motion/previews/motion/greatsword_2h_L1_route08.gif');frames=[]
for i in range(0,g.n_frames,max(1,g.n_frames//8)):
 g.seek(i);im=g.convert('RGB');im.thumbnail((400,560));frames.append(im.copy())
s=Image.new('RGB',(400*4,590*((len(frames)+3)//4)),'white')
for i,im in enumerate(frames):s.paste(im,(i%4*400,i//4*590));ImageDraw.Draw(s).text((i%4*400+5,i//4*590+565),f'chronological {i}',fill='black')
s.save(out/'chronological_review.png')
m=json.loads((out/'metrics.json').read_text())['STANCE_ATK_HEAVY_L1'];print('baseline',m['samples'][0]['exact']);print('held2',m['samples'][2]['exact']);print('duration',m['samples'][-1]['t']);print('peak',m['peak']['t'],m['peak']['speed'],'contact',m['contact']['t'])
