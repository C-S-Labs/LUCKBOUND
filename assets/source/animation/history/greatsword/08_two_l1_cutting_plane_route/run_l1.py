import sys
sys.path.insert(0,'tools')
import combat_rig as R
original=R.configure
def configure(*args,**kwargs):
 original(*args,**kwargs)
 R.CLIPS=[fn for fn in R.CLIPS if fn()['name'] in ['STANCE_HEAVY_IDLE','STANCE_ATK_HEAVY_L1']]
R.configure=configure
R.main()
