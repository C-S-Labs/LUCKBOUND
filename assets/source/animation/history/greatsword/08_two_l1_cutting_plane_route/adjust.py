from pathlib import Path
import shutil
out=Path('build/greatsword_attacks/route5_cutting_plane')
for n in ['wrist_preflight.json','head_target_preflight.json']:shutil.copy2(out/n,out/('preflight01_'+n))
shutil.copy2('tools/rig_clips/greatsword.py',out/'preflight01_source.py')
p=Path('tools/rig_clips/greatsword.py');s=p.read_text(encoding='utf-8');a=s.index('    def heavy_l1():');b=s.index('    def heavy_l2():',a);q=s[a:b]
q=q.replace('(.4, 1.7, -1.15)','(.2, 1.7, -1.05)').replace('(.4, .95, -1.95), (0, -.5, -.8660254)','(.2, .75, -2.0), (0, -.4, -.9165151)').replace('grip=(.4, 1.4, -1.65)','grip=(.2, 1.4, -1.65)').replace('grip=(.4, 1.1, -1.9)','grip=(.2, 1.05, -1.9)').replace('palm[0]=.4','palm[0]=.2')
q=q.replace('(.5,-.4),(1.2,-.4)','(.5,-.25),(1.2,-.25)')
q=q.replace('wr[0]=attack_key(1.35,(.25,1.05,-1.3),(0,.2,-.98))','''wr[0]=attack_key(1.35,(.1,1.05,-1.3),(0,.2,-.98))
        wr[1]=dict(wr[1],grip=(.4,1.35,-1.05))''')
needle='        c["hands"]=core.two_hands(c["weapon"],grip,left_offsets=c["left_offsets"])';q=q.replace(needle,'''        # Reach the cutting-plane hold through two intermediate frames, avoiding an abrupt roll.
        for i in [7,8]:
            u=(i-6) / 3
            r=core.quat_slerp(c["weapon"][6][0],c["weapon"][9][0],u)
            palm=c["weapon"][6][1]*(1-u)+c["weapon"][9][1]*u
            c["weapon"][i]=(r,palm)
''' +needle)
s=s[:a]+q+s[b:];p.write_text(s,encoding='utf-8')
