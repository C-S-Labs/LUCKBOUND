from pathlib import Path
p=Path('tools/rig_clips/greatsword.py');s=p.read_text(encoding='utf-8')
s=s.replace('    def return_keys(start_t, length):','''    def attack_idle_endpoint():
        # Attacks meet the reviewed FK hand, not the older unsolved control target.
        frames=core.B.fk(core.baked_pose(core.os.path.join(core.ROOT,"assets","rbxm","animations","STANCE_HEAVY_IDLE.rbxmx")))
        palm=core.grip_fk.grip_point(frames,"Right")
        rotation=frames["RightHand"][0] @ core.R_REL
        return dict(t=0.0,grip=tuple(float(x) for x in palm),r=rotation,
                    blade=tuple(rotation[:,1]),edge=tuple(rotation[:,0]),free=True)

    def return_keys(start_t, length, endpoint=None):''')
s=s.replace('        w0, b0, _ = core.chain_start(idle, 0)\n        return [','        w0, b0, _ = core.chain_start(idle, 0)\n        w0 = endpoint if endpoint is not None else w0\n        return [')
s=s.replace('        w0, b0, f0 = core.chain_start(idle, 0)\n        w = [w0,dict(w0,t=.06),','        _, b0, f0 = core.chain_start(idle, 0)\n        w0 = attack_idle_endpoint()\n        w = [w0,dict(w0,t=1 / 30),dict(w0,t=2 / 30),')
s=s.replace('b = [b0,dict(b0,t=.06), attack_pose(.16,','b = [b0,dict(b0,t=1 / 30),dict(b0,t=2 / 30), attack_pose(.16,')
s=s.replace('wr, br = return_keys(1.35, length);w += wr;b += br','wr, br = return_keys(1.35, length, w0);w += wr;b += br')
a=s.index('        return attack_clip(name,length,w,b,step,fk,f0)');s=s[:a]+'''        c=attack_clip(name,length,w,b,step,fk,f0)
        endpoint_r=core.np.asarray(w0["r"],float)
        endpoint_p=core.np.asarray(w0["grip"],float)
        # Compile literal held samples after Catmull: equal sparse keys alone overshoot.
        for i in [0,1,2,len(c["weapon"])-3,len(c["weapon"])-2,len(c["weapon"])-1]:
            c["weapon"][i]=(endpoint_r.copy(),endpoint_p.copy())
            c["body"][i]=dict(b0,t=i / core.FPS)
        # The reviewed elbow is almost straight. Grow its flexion gradually before the loaded key.
        off=core.B.BODY_EXACT["offset"]
        dx,uy=off["RightLowerArm"][0],-off["RightLowerArm"][1]
        fore=-off["RightHand"][1]
        for i,theta in [(3,18),(4,36),(5,54),(6,72)]:
            k=c["body"][i];h,rt=k["hips"],k["torso"]
            rh=core.B.ry(h[0]) @ core.B.rx(h[1]) @ core.B.rz(h[2])
            torso=core.B.ry(rt[0]) @ core.B.rx(rt[1]) @ core.B.rz(rt[2])
            fr=core.B.fk({"LowerTorso":(rh,core.np.array(k["hip_t"])),"UpperTorso":(torso,core.np.zeros(3))})
            rw,palm=c["weapon"][i];hand=rw @ core.R_REL.T
            wrist=palm-hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
            shoulder=fr["RightUpperArm"][1]
            distance=core.np.sqrt(dx*dx+uy*uy+fore*fore+2*uy*fore*core.np.cos(core.np.radians(theta)))
            wrist=shoulder+core.unit(wrist-shoulder)*distance
            c["weapon"][i]=(rw,wrist+hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"]))
        c["hands"]=core.two_hands(c["weapon"],grip,left_offsets=c["left_offsets"])
        return c
''' +s[a+len('        return attack_clip(name,length,w,b,step,fk,f0)\n'):];p.write_text(s,encoding='utf-8')
