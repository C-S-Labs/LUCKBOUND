from pathlib import Path
p=Path('tools/rig_clips/greatsword.py');s=p.read_text(encoding='utf-8');needle='        c["hands"]=core.two_hands(c["weapon"],grip,left_offsets=c["left_offsets"])';a=s.index(needle);s=s[:a]+'''        # Finish on the zero-roll held family before straightening the nearly locked elbow.
        for i,theta in [(54,21),(55,14),(56,7)]:
            k=c["body"][i];h,rt=k["hips"],k["torso"]
            rh=core.B.ry(h[0]) @ core.B.rx(h[1]) @ core.B.rz(h[2])
            torso=core.B.ry(rt[0]) @ core.B.rx(rt[1]) @ core.B.rz(rt[2])
            fr=core.B.fk({"LowerTorso":(rh,core.np.array(k["hip_t"])),"UpperTorso":(torso,core.np.zeros(3))})
            hand=endpoint_r @ core.R_REL.T
            wrist=endpoint_p-hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
            shoulder=fr["RightUpperArm"][1]
            distance=core.np.sqrt(dx*dx+uy*uy+fore*fore+2*uy*fore*core.np.cos(core.np.radians(theta)))
            wrist=shoulder+core.unit(wrist-shoulder)*distance
            c["weapon"][i]=(endpoint_r.copy(),wrist+hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"]))
''' +s[a:];p.write_text(s,encoding='utf-8')
