from pathlib import Path
import sys
sys.path.insert(0,'tools');import preview_motion as M,preview_render as P
base=P.render_frames
P.render_frames=lambda *a,**k:base(*a,**dict(k,half=8.5))
o=Path('build/greatsword_attacks/route4_exit_guard');M.main(['greatsword_2h_L1_route04','STANCE_ATK_HEAVY_L1','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str((o/'clips').resolve()),'--out-dir',str(Path('docs/design/combat_motion/previews/motion').resolve()),'--slow','2','--title','GREATSWORD TWO L1 route4: FAILED quality draft (guarded export connects)'])
