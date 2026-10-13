from pathlib import Path
exec(Path('build/greatsword_shoulder_combined/previews.py').read_text().split("preview=Path(")[0])
from PIL import Image,ImageDraw
cols=8;tilew=220;tileh=660;canvas=Image.new('RGB',(cols*tilew,2*tileh),'white')
for row,name in enumerate(['STANCE_HEAVY_EQUIP','STANCE_HEAVY_UNEQUIP']):
 data=P.parse_clip(out/'clips'/(name+'.rbxmx'))[2]
 times=[0,.2,.32,.4,.6,.86,1.15,1.6] if row==0 else [0,.36,.65,.9,1.14,1.2,1.4,1.6]
 for col,t in enumerate(times):
  holstered=(row==0 and t<h['draw_swap']) or (row==1 and t>=h['sheathe_swap']);pose=P.frame_pose(data,t)[0];path=out/f'contact_{row}_{col}.png'
  origRF([(name+f' {t:.2f}s',pose)],'FIXTURE_HEAVY',G,str(path),views=('front','side','rear'),title='Actual pass02 shoulder arc',half=2.7,focus='hand',panel=2.2,dpi=100)
  im=Image.open(path).convert('RGB');im=im.resize((tilew,tileh));canvas.paste(im,(col*tilew,row*tileh))
canvas.save(out/'chronological_shoulder_review.png')
preview=Path('docs/design/combat_motion/previews/motion');import shutil
shutil.copy2(out/'chronological_shoulder_review.png',preview/'greatsword_shoulder_contact_pass02.png');shutil.copy2(out/'carry_contact_closeup.png',preview/'greatsword_shoulder_carry_contact_pass02.png')
# Chronological frames from the actual rendered lifecycle GIF, verifying generated media itself.
im=Image.open(preview/'greatsword_shoulder_endpoints_pass02.gif');canvas=Image.new('RGB',(8*220,2*660),'white')
for k in range(16):
 im.seek(round((im.n_frames-1)*k/15));tile=im.convert('RGB');tile.thumbnail((220,660));canvas.paste(tile,((k%8)*220,(k//8)*660))
canvas.save(out/'gif_chronological_review.png')
