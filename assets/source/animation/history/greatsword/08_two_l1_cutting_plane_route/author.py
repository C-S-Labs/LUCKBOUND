from pathlib import Path
p=Path('tools/rig_clips/greatsword.py');s=p.read_text(encoding='utf-8');a=s.index('    def heavy_l1():');b=s.index('    def heavy_l2():',a);q=s[a:b]
q=q.replace('(.85, 1.65, -.5), (.55, .83, .08)','(.4, 1.7, -1.15), (0, .995, .1)')
q=q.replace('(.4, .3, -1.25), (-.08, -.42, -.904)','(.4, .95, -1.95), (0, -.5, -.8660254)')
q=q.replace('grip=(.7, 1.15, -.9), blade=(.45, .65, -.61)','grip=(.4, 1.4, -1.65), blade=(0, .65, -.76)').replace('grip=(.5, .65, -1.2), blade=(.05, .05, -.995)','grip=(.4, 1.1, -1.9), blade=(0, .05, -.99875)')
q=q.replace('(-15, 3, 0), (-20, 4, 0), -.22','(-10, 3, 0), (-15, 4, 0), -.1')
for old in ['-.58','-.6','-.62']:
 q=q.replace('(0, -12, 0), (-12, -22, 0), '+old+', (0, -.12)','(0, -5, 0), (0, -5, 0), -.35, (0, -.35)')
q=q.replace('wr, br = return_keys(1.35, length, w0);w += wr;b += br','''wr, br = return_keys(1.35, length, w0)
        wr[0]=attack_key(1.35,(.25,1.05,-1.3),(0,.2,-.98))
        br[0]=attack_pose(1.35,(0,0,0),(-5,-5,0),-.15,(0,-.1))
        w += wr;b += br''')
q=q.replace('c=attack_clip(name,length,w,b,step,fk,f0)','''c=attack_clip(name,length,w,b,step,fk,f0,
                      left_track=[(0,LEFT),(.3,LEFT),(.5,-.4),(1.2,-.4),(1.65,LEFT),(length,LEFT)])
        # Blade broadface is local XY; normal Z must remain perpendicular to the cutting plane.
        # Compile the loaded/downstroke into YZ and keep its right-hand roll literal, not +/-15 degrees.
        for i in range(9,22):
            rw,palm=c["weapon"][i]
            axis=core.unit((0,rw[1,1],rw[2,1]))
            palm=core.np.array(palm);palm[0]=.4
            c["weapon"][i]=(core.weapon_frame(axis,(0,axis[2],-axis[1])),palm)
        c["fixed"]=",".join(str(i) for i in sorted({0,len(c["weapon"])-1,*range(9,22)}))''')
s=s[:a]+q+s[b:];p.write_text(s,encoding='utf-8')
