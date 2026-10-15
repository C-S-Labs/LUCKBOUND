from pathlib import Path
import sys,json
sys.path.insert(0,'tools');import combat_rig as R
R.configure('FIXTURE_HEAVY');Path('build/greatsword_attacks/route6_load_guard/prior_l1_setup.json').write_text(json.dumps(R.setup()['clips'][-3]))
p=Path('tools/rig_clips/greatsword.py');s=p.read_text(encoding='utf-8');a=s.index('        # The reviewed elbow is almost straight.');b=s.index('        # Finish on the zero-roll',a)
s=s[:a]+'''        # Coordinate gradual elbow bend with the full load-plane turn, not two late roll steps.
        off=core.B.BODY_EXACT["offset"]
        dx,uy=off["RightLowerArm"][0],-off["RightLowerArm"][1]
        fore=-off["RightHand"][1]
        target_r,target_p=c["weapon"][12]
        def entry_frame(i):
            k=c["body"][i];h,rt=k["hips"],k["torso"]
            rh=core.B.ry(h[0]) @ core.B.rx(h[1]) @ core.B.rz(h[2])
            torso=core.B.ry(rt[0]) @ core.B.rx(rt[1]) @ core.B.rz(rt[2])
            return core.B.fk({"LowerTorso":(rh,core.np.array(k["hip_t"])),"UpperTorso":(torso,core.np.zeros(3))})
        target_hand=target_r @ core.R_REL.T
        target_w=target_p-target_hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
        target_d=core.np.linalg.norm(target_w-entry_frame(12)["RightUpperArm"][1])
        target_theta=core.np.arccos(core.np.clip((target_d*target_d-dx*dx-uy*uy-fore*fore)/(2*uy*fore),-1,1))
        for i in range(3,12):
            u=(i-2)/10
            rw=core.quat_slerp(endpoint_r,target_r,u)
            hand=rw @ core.R_REL.T
            palm=endpoint_p*(1-u)+target_p*u
            # Hold depth first, then move monotonically into the loaded palm's depth.
            palm[2]=endpoint_p[2]+(target_p[2]-endpoint_p[2])*max(0,(u-.5)/.5)
            gfw=hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
            wrist=palm-gfw;shoulder=entry_frame(i)["RightUpperArm"][1]
            distance=core.np.sqrt(dx*dx+uy*uy+fore*fore+2*uy*fore*core.np.cos(target_theta*u))
            radial=distance*distance-(wrist[2]-shoulder[2])**2
            if radial < 0:
                raise ValueError("Greatsword L1 load depth exceeds conditioned wrist reach")
            wrist[:2]=shoulder[:2]+core.unit(wrist[:2]-shoulder[:2])*core.np.sqrt(radial)
            c["weapon"][i]=(rw,wrist+gfw)
''' +s[b:]
a=s.index('        # Reach the cutting-plane hold through two intermediate frames');b=s.index('        # Restore the rest',a);s=s[:a]+s[b:];p.write_text(s,encoding='utf-8')
