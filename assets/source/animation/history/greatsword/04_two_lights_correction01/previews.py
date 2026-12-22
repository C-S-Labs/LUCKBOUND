from pathlib import Path
import sys
sys.path.insert(0,'tools');import preview_motion as M,preview_render as P
base=P.render_frames
P.render_frames=lambda *a,**k:base(*a,**dict(k,half=8.5))
o=Path('build/greatsword_attacks/correction1');M.main(['greatsword_2h_lights_correction01','STANCE_ATK_HEAVY_L1','STANCE_ATK_HEAVY_L2','STANCE_ATK_HEAVY_L3','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str((o/'clips').resolve()),'--out-dir',str(Path('docs/design/combat_motion/previews/motion').resolve()),'--slow','2','--title','GREATSWORD TWO correction1 L1-L3: FAILED anatomy/contact draft'])
