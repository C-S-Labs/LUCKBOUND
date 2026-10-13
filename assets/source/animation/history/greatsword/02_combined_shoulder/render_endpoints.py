from pathlib import Path
exec(Path('build/greatsword_shoulder_combined/previews.py').read_text().split("preview=Path(")[0])
preview=Path('docs/design/combat_motion/previews/motion').resolve()
M.main(['greatsword_shoulder_endpoints_pass02','STANCE_HEAVY_EQUIP','STANCE_HEAVY_UNEQUIP','--weapon','FIXTURE_HEAVY','--grip','TWO','--dir',str(pd),'--out-dir',str(preview),'--slow','2','--views','front,side,rear','--title','GREATSWORD pass02: failed over-shoulder draft'])
