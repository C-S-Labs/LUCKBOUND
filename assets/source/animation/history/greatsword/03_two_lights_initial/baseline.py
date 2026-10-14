from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'tools');import combat_rig as R,preview_render as P
out=Path('build/greatsword_attacks');R.configure('FIXTURE_HEAVY');setup=R.setup();(out/'protected_stance_setup.json').write_text(json.dumps(setup,indent=2));paths=['tools/rig_clips/greatsword.py','src/shared/Content/Weapons/Greatsword.luau','assets/source/animation/combat_rig_greatsword.blend']
paths += ['assets/rbxm/animations/'+c['name']+'.rbxmx' for c in setup['clips']]
(out/'protected_hashes.json').write_text(json.dumps({n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in paths},indent=2))
data=P.parse_clip('assets/rbxm/animations/STANCE_HEAVY_IDLE.rbxmx')[2];arms=[dict({side:{part:p[side+part][0].tolist() for part in ['UpperArm','LowerArm','Hand']} for side in ['Right','Left']},psi=0.0) for _,p,_ in data];(out/'STANCE_HEAVY_IDLE.arms.json').write_text(json.dumps(arms));print('protected',len(paths),'anchor frames',len(arms))
