"""Greatsword stance keys; right-shoulder family and owner-reviewed attack gate."""


def register(core):
    pose, twohand_clip, carry2h = core.pose, core.twohand_clip, core.carry2h
    grip = core.GRIP_TWO
    prefix = "STANCE_HEAVY_"
    # Shoulder rest (frame study 9:08): both hands at the sternum, blade up-back over the right shoulder at ~38 deg, close by the head (owner 2026-10-13),
    # chest turned 25 deg right so the left hand reaches the hilt. Seat searched against the exact part blocks
    # (crossguard included): the blade rests on the torso top (blade +0.17 from the head box).
    # Owner 2026-10-13 (two hands): an ANGLED rest with both hands on the hilt; on R15 a straight-back blade puts the
    # hilt beyond the off hand's reach. Searched against the true head box, torso and both reaches (12 / 20 deg turns).
    gp = (0.3, 1.65, -1.2)
    _d = core.np.array((1.0, 0.0, 1.3))
    _d[1] = core.np.tan(core.np.radians(58)) * core.np.hypot(_d[0], _d[2])
    blade = core.unit(_d)
    _side = core.unit(core.np.cross(blade, (0.0, 1.0, 0.0)))
    _up = core.unit(core.np.cross(_side, blade))
    edge = core.unit(core.np.cos(core.np.radians(30)) * _up + core.np.sin(core.np.radians(30)) * _side)  # searched roll  # searched roll; an edge onto, the flat against the shoulder
    feet = {"L": (-0.62, core.REST_FEET["L"][1], -0.25), "R": (0.62, core.REST_FEET["R"][1], 0.2)}
    # No sheathe (owner 2026-10-13: a greatsword cannot realistically be sheathed): Holster.Style DISSOLVE, the
    # weapon evaporates from the carry. Timings match Content/Weapons/Greatsword.luau's Holster.
    holster = dict(sheathe_swap=0.6, draw_swap=0.35, length=1.0)

    def body(t, pitch=-1.5, yaw=-20, lhand=(-1.5, 0, 0)):
        return pose(t, (0, 0, 0), (yaw, pitch, 0), (0, -0.04, 0), lhand, head=(-yaw, -pitch, 0))

    def key(t, **extra):
        return dict(t=t, grip=gp, blade=blade, edge=edge, free=True, exact=True, **extra)

    def idle():
        w = [key(0), dict(key(1), grip=(gp[0], gp[1] - 0.015, gp[2])), key(2)]  # a breath; was a stale seat by the head
        b = [body(0), body(1, -2), body(2)]
        c = twohand_clip(prefix+"IDLE", 2, w, b, loop=True, feet=core.feet_track(2,(0,1,0),[],start=feet), left_offsets=[LEFT] * (2 * core.FPS + 1))
        return c

    # Owner 2026-10-13: the idle's 25 deg chest turn read as a lean over running legs; moving carries turn 10.
    MOVE_YAW = -12  # the run's lean was the gait pelvis (now leveled); 12 lets the off hand reach the hilt

    LEFT = -0.15  # the off hand just under the main hand (the grip's -0.75 was out of reach at this seat)

    def carry(slot, length, pitch, sway, twist):
        c = carry2h(prefix+slot, length, gp, blade, edge, pitch, sway, lift=0.01, torso_yaw=MOVE_YAW, twist=twist, idle=prefix+"IDLE")
        for b in c["body"]:
            b["head"] = (-b["torso"][0], -b["torso"][1], 0)
        c["hands"] = core.two_hands(c["weapon"], grip, left_offsets=[LEFT] * len(c["weapon"]))
        return c

    # sway: the blade's small fore-aft lag with the steps (owner 2026-10-13: a hint of inertia, minimal).
    def walk(): return carry("WALK", 1.2, -1.5, 0.05, 0.6)
    def run(): return carry("RUN", 0.68, -2, 0.07, 0.8)
    def sprint(): return carry("SPRINT", 0.53, -2.5, 0.08, 0.9)
    def lockon():
        c=idle()
        c["name"]=prefix+"LOCKON"
        c["mask"]="carry"
        c.pop("feet",None)
        return c

    def lifecycle(draw):
        return core.dissolve_clip(prefix + ("EQUIP" if draw else "UNEQUIP"), draw, key(0), body(0), grip, prefix + "IDLE",
                                  length=holster["length"], held_until=holster["draw_swap"] if draw else holster["sheathe_swap"])

    def equip():return lifecycle(True)
    def unequip():return lifecycle(False)

    # One-handed (owner 2026-10-13): the same shoulder rest (frame study, one-handed set 0:21), the right hand alone
    # a little out from the chest, the left arm free. Same grip on the hilt as two hands (Content AltGrips.ONE).
    one = core.WEAPON_GRIP
    # Owner 2026-10-13: the blade straight back over the shoulder (not out to the side), its edge resting on it, the
    # wrist further right.
    gp1 = (1.05, 1.75, -1.25)
    _d1 = core.np.array((0.08, 0.0, 1.3))
    _d1[1] = core.np.tan(core.np.radians(38)) * core.np.hypot(_d1[0], _d1[2])
    blade1 = core.unit(_d1)
    _s1 = core.unit(core.np.cross(blade1, (0.0, 1.0, 0.0)))
    edge1 = -core.unit(core.np.cross(_s1, blade1))  # an edge straight down onto the shoulder
    p1 = "STANCE_HEAVY1H_"
    lhand1 = (-1.6, 0.2, -0.1)

    # The free arm's hand by gait: hanging at rest, the elbow bending up with the pace (owner 2026-10-13: it ran with
    # the arm straight); Elden Ring pumps it near 90 deg in the run.
    OFF_HAND = {"WALK": (-1.55, 0.35, -0.2), "RUN": (-1.45, 0.75, -0.45), "SPRINT": (-1.4, 0.85, -0.5)}

    def carry1(slot, length, pitch, swing, sway):
        c = core.carry(p1 + slot, length, gp1, tuple(blade1), tuple(edge1), pitch, swing, sway, lhand=OFF_HAND.get(slot, lhand1), torso_yaw=-5, twist=2 if swing else 0, bind_grip=True, weapon_grip=one)
        c["idle"] = p1 + "IDLE"
        if slot in OFF_HAND:
            c["mask"] = "carry_main"
        for b in c["body"]:
            b["head"] = (-b["torso"][0], -b["torso"][1], 0)
        return c

    def idle1():
        c = carry1("IDLE", 2.0, -1, 0, 0)
        c["mask"] = "full"
        c["feet"] = core.feet_track(2, (0, 1, 0), [], start=feet)
        c.pop("idle", None)
        return c

    def lockon1():
        c = carry1("LOCKON", 2.0, -1, 0, 0)
        return c

    def life1(draw):
        k = dict(t=0, grip=gp1, blade=tuple(blade1), edge=tuple(edge1), free=True, exact=True)
        b = pose(0, (0, 0, 0), (-5, -1, 0), (0, 0, 0), lhand1, head=(5, 1, 0))
        c = core.dissolve_clip(p1 + ("EQUIP" if draw else "UNEQUIP"), draw, k, b, one, p1 + "IDLE",
                               length=holster["length"], held_until=holster["draw_swap"] if draw else holster["sheathe_swap"], two=False)
        c["binding"] = core.rig_binding(one)
        return c

    # First attack gate: study links 1-3 (slam, broad sweep, slam).
    # The fourth spin-slam is omitted to retain the approved three-link TWO count.
    def attack_pose(t, hips=(0, 0, 0), torso=(0, 0, 0), drop=0, shift=(0, 0)):
        return pose(t, hips, torso, (shift[0], drop, shift[1]), (0, 0, 0),
                    head=(-(hips[0] + torso[0]), -(hips[1] + torso[1]), 0))

    def attack_key(t, palm, direction, edge_hint=None, **extra):
        return dict(t=t, grip=palm, blade=direction, edge=edge_hint, free=True, **extra)

    def attack_clip(name, length, w, b, step, foot_keys, start_feet, left_track=None, **extra):
        c = twohand_clip(name, length, w, b, idle=prefix + "IDLE",
                         locked=core.strike_frames(w, length),
                         feet=core.feet_track(length, step, foot_keys, start=start_feet), **extra)
        # Optional held offhand slide is attack content; every join remains the reviewed seat.
        offsets=[LEFT] * len(c["weapon"])
        if left_track:
            for i in range(len(offsets)):
                t=i / core.FPS
                for (ta,va),(tb,vb) in zip(left_track,left_track[1:]):
                    if ta <= t <= tb:
                        u=(t-ta)/(tb-ta)
                        offsets[i]=va*(1-u)+vb*u
                        break
        c["hands"] = core.two_hands(c["weapon"], grip, left_offsets=offsets)
        c["left_offsets"]=offsets
        c["exact_join"] = True
        c["arm_continuity"] = True
        # Compound yaw/pitch must be inverted as a rotation, not by negating angle sums.
        # Dense authored neck keys keep the head level between body keyframes. Entry/exit preserve the reviewed pose.
        ks=c["body"]
        dense=[]
        for f in range(round(length * core.FPS) + 1):
            t=f / core.FPS
            a,b=ks[0],ks[-1]
            for aa,bb in zip(ks,ks[1:]):
                if aa["t"] <= t <= bb["t"]:
                    a,b=aa,bb
                    break
            u=0 if b["t"] == a["t"] else min(1,max(0,(t-a["t"])/(b["t"]-a["t"])))
            q=dict(t=t)
            for k in ["hips","torso","hip_t","lhand","head"]:
                q[k]=tuple(float(x) for x in core.np.array(a[k])*(1-u)+core.np.array(b[k])*u)
            if f not in [0,round(length * core.FPS)]:
                h,rt=q["hips"],q["torso"]
                rh=core.B.ry(h[0]) @ core.B.rx(h[1]) @ core.B.rz(h[2])
                rw=core.B.ry(rt[0]) @ core.B.rx(rt[1]) @ core.B.rz(rt[2])
                inv=(rh @ rw).T
                q["head"]=(float(core.np.degrees(core.np.arctan2(inv[0,2],inv[2,2]))),
                           float(core.np.degrees(core.np.arcsin(core.np.clip(-inv[1,2],-1,1)))),
                           float(core.np.degrees(core.np.arctan2(inv[1,0],inv[1,1]))))
            dense.append(q)
        c["body"]=dense
        return c

    def attack_idle_endpoint():
        # Attacks meet the reviewed FK hand, not the older unsolved control target.
        frames=core.B.fk(core.baked_pose(core.os.path.join(core.ROOT,"assets","rbxm","animations","STANCE_HEAVY_IDLE.rbxmx")))
        palm=core.grip_fk.grip_point(frames,"Right")
        rotation=frames["RightHand"][0] @ core.R_REL
        return dict(t=0.0,grip=tuple(float(x) for x in palm),r=rotation,
                    blade=tuple(rotation[:,1]),edge=tuple(rotation[:,0]),free=True)

    def return_keys(start_t, length, endpoint=None):
        # Explicit right-side lift; the long blade never takes a shortcut through the head.
        w0, b0, _ = core.chain_start(idle, 0)
        w0 = endpoint if endpoint is not None else w0
        return [attack_key(start_t, (.65, .85, -.9), (.5, .3, -.82)),
                dict(attack_key((start_t + length) / 2, (.75, 1.35, -1.05), (.55, .83, .08)),
                     r=core.nearest_sign(core.weapon_frame((.55,.83,.08),edge),w0["r"])),
                dict(w0, t=length-.16),dict(w0, t=length)], [attack_pose(start_t, (0, -5, 0), (-15, -12, 0), -.25),
                                        dict(b0,t=length-.16),dict(b0, t=length)]

    def heavy_l1():
        name, length = "STANCE_ATK_HEAVY_L1", 59 / 30
        _, b0, f0 = core.chain_start(idle, 0)
        w0 = attack_idle_endpoint()
        w = [w0,dict(w0,t=1 / 30),dict(w0,t=2 / 30),
             attack_key(.16, (.7, 1.75, -.65), (.4, .9, .15)),
             attack_key(.4, (.65, 1.7, -.95), (0, .995, .1)),
             attack_key(.43, (.65, 1.7, -.95), (0, .995, .1)),
             attack_key(.6, (.45, .4, -1.85), (.6, -.35, -.7193747), seg="strike", decel=.35,
                        via=[dict(grip=(.75, 1.45, -1.6), blade=(.487, .65, -.584), free=True),
                             dict(grip=(.8, 1.15, -2.0), blade=(.64, .05, -.767), free=True)]),
             attack_key(.66, (.45, .4, -1.85), (.6, -.35, -.7193747), seg="out"),
             attack_key(31 / 30, (.45, .4, -1.85), (.6, -.35, -.7193747))]
        b = [b0,dict(b0,t=1 / 30),dict(b0,t=2 / 30), attack_pose(.16, (-10, 2, 0), (-20, 3, 0), -.15),
             attack_pose(.4, (-5, 0, 0), (-10, -2, 0), -.2),
             attack_pose(.43, (-3, -2, 0), (0, -4, 0), -.35),
             attack_pose(.5, (0, -5, 0), (12, -5, 0), -.7, (0, 0)),
             attack_pose(.6, (0, -5, 0), (12, -5, 0), -.7, (0, 0)),
             attack_pose(.66, (0, -5, 0), (12, -5, 0), -.7, (0, 0)),
             attack_pose(31 / 30, (0, -5, 0), (12, -5, 0), -.7, (0, 0))]
        wr, br = return_keys(1.35, length, w0)
        wr[0]=attack_key(1.35,(.4,1.2,-1.5),(.4,.85,-.34))
        wr[1]=dict(wr[1],grip=(.4,1.1,-1.15))
        br[0]=attack_pose(1.35,(0,0,0),(-10,-5,0),-.1,(0,-.15))
        w += wr;b += br
        step=(.30,.23,1.15);d=step[2]
        fk=[("L",.27,.53,(-.82,-1.85),.3),
            ("L",1.2,1.6,(feet["L"][0],-d+feet["L"][2]),.22),
            ("R",1.45,1.70,(feet["R"][0],-d+feet["R"][2]),.15)]
        c=attack_clip(name,length,w,b,step,fk,f0,
                      left_track=[(0,LEFT),(.35,LEFT),(13/30,-.4),(.5,-.9),(1.05,-.9),(1.35,-.4),(1.65,LEFT),(length,LEFT)])
        # Blade broadface is local XY; normal Z must remain perpendicular to the cutting plane.
        # Compile the load/downstroke into one vertical plane yawed about 40 degrees and keep its right-hand roll literal, not +/-15 degrees.
        for i in range(9,34):
            rw,palm=c["weapon"][i]
            heading=core.unit((.6,0,-.7193747))
            y=float(rw[1,1]);h=core.np.sqrt(max(0,1-y*y))
            axis=heading*h+core.np.array((0,y,0))
            palm=core.np.array(palm)
            if i==9:palm[2]-=.12
            c["weapon"][i]=(core.weapon_frame(axis,heading*y-core.np.array((0,h,0))),palm)
        c["fixed"]=",".join(str(i) for i in sorted({len(c["weapon"])-1,*range(0,34)}))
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
        # Finish on the zero-roll held family before straightening the nearly locked elbow.
        for i,theta in [(54,21),(55,14),(56,7)]:
            k=c["body"][i];h,rt=k["hips"],k["torso"]
            rh=core.B.ry(h[0]) @ core.B.rx(h[1]) @ core.B.rz(h[2])
            torso=core.B.ry(rt[0]) @ core.B.rx(rt[1]) @ core.B.rz(rt[2])
            fr=core.B.fk({"LowerTorso":(rh,core.np.array(k["hip_t"])),"UpperTorso":(torso,core.np.zeros(3))})
            hand=endpoint_r @ core.R_REL.T
            wrist=endpoint_p-hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
            wrist += core.np.array((.05,0,-.02)) * ((57-i) / 3)
            shoulder=fr["RightUpperArm"][1]
            distance=core.np.sqrt(dx*dx+uy*uy+fore*fore+2*uy*fore*core.np.cos(core.np.radians(theta)))
            wrist=shoulder+core.unit(wrist-shoulder)*distance
            c["weapon"][i]=(endpoint_r.copy(),wrist+hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"]))
        # Spread the remaining load turn over six frames; preserve the proved first six samples.
        start_r,start_p=c["weapon"][6];target_r,target_p=c["weapon"][12]
        target_hand=target_r @ core.R_REL.T
        target_w=target_p-target_hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
        target_d=core.np.linalg.norm(target_w-core.shoulder_at(c["body"],12/core.FPS))
        target_theta=core.np.arccos(core.np.clip((target_d*target_d-dx*dx-uy*uy-fore*fore)/(2*uy*fore),-1,1))
        start_w=start_p-(start_r @ core.R_REL.T) @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
        va=start_w-core.shoulder_at(c["body"],6/core.FPS)
        vb=target_w-core.shoulder_at(c["body"],12/core.FPS)
        angle_a=core.np.arctan2(va[1],va[0]);angle_b=core.np.arctan2(vb[1],vb[0])
        # Deliberately take the upper 199-degree arc: the shorter lower route folds under the shoulder.
        while angle_b < angle_a:angle_b+=2*core.np.pi
        for i in range(7,12):
            u=(i-6)/6
            rw=core.quat_slerp(start_r,target_r,u)
            hand=rw @ core.R_REL.T
            palm=start_p*(1-u)+target_p*u
            # Small forward clearance over the guard/head crossing, before radial reach conditioning.
            palm[2]-={9:.02,10:.04,11:.02}.get(i,0)
            gfw=hand @ core.np.array(core.B.BODY_EXACT["grip_from_wrist"])
            wrist=palm-gfw;shoulder=core.shoulder_at(c["body"],i/core.FPS)
            theta=core.np.radians(72)*(1-u)+target_theta*u
            distance=core.np.sqrt(dx*dx+uy*uy+fore*fore+2*uy*fore*core.np.cos(theta))
            radial=distance*distance-(wrist[2]-shoulder[2])**2
            if radial < 0:
                raise ValueError(f"Greatsword L1 load frame{i}: depth exceeds conditioned wrist reach")
            angle=angle_a*(1-u)+angle_b*u
            wrist[:2]=shoulder[:2]+core.np.array((core.np.cos(angle),core.np.sin(angle)))*core.np.sqrt(radial)
            c["weapon"][i]=(rw,wrist+gfw)
        for i,dz in [(10,.08),(11,.12),(12,.12)]:
            rw,palm=c["weapon"][i]
            palm=core.np.array(palm);palm[2]-=dz
            c["weapon"][i]=(rw,palm)
        # Compile the weighted cut explicitly: segment-control lag must not flatten contact.
        heading=core.unit((.6,0,-.7193747))
        for i in range(13,32):
            u=min(1,(i-13)/5)
            degrees=[75,45,15,-15,-40,-45][min(5,i-13)]
            ang=core.np.radians(degrees)
            axis=heading*core.np.cos(ang)+core.np.array((0,core.np.sin(ang),0))
            rw=core.weapon_frame(axis,heading*core.np.sin(ang)-core.np.array((0,core.np.cos(ang),0)))
            palm=core.np.array([(.65,1.7,-1.4),(.65,1.65,-1.68),(.6,1.05,-1.9),(.55,.8,-1.95),(.5,.5,-1.85),(.45,.4,-1.85)][min(5,i-13)])
            c["weapon"][i]=(rw,palm)
        for i in range(34,39):
            rw,palm=c["weapon"][i]
            palm=core.np.array(palm);palm[2]-=.04*(1-abs(i-36)/3)
            c["weapon"][i]=(rw,palm)
        # Restore the rest's axial orientation during recovery instead of a 180-degree sign jump.
        ra=c["weapon"][34][0]
        flip=core.nearest_sign(ra,c["weapon"][33][0])
        if core.np.max(core.np.abs(flip-ra)) > .1:
            for i in range(34,54):
                rw,palm=c["weapon"][i]
                c["weapon"][i]=(rw @ core.B.ry(180*(53-i)/19),palm)
        # Stage the diagnosed Left wrist bend before the load changes its feasible radius.
        for i in range(3,7):
            u=(i-2)/4
            c["left_offsets"][i]=LEFT*(1-u)-.526024513*u
        for i in range(7,14):
            u=(i-7)/7
            c["left_offsets"][i]=-.280542580*(1-u)-.15059727656805072*u
        # Analytic actual-roll wrist-radius roots avoid the near-straight Left elbows at14 and17.
        for i,seat in [(14,-.15059727656805072),(15,-.43642825535590035),
                       (16,-.6708690266481752),(17,-.8685932407605756),(18,-.9)]:
            c["left_offsets"][i]=seat
        c["support_grip"]={"min":-.9,"max":LEFT,"preferred":LEFT}
        c["hands"]=core.two_hands(c["weapon"],grip,left_offsets=c["left_offsets"])
        return c

    def heavy_l2():
        name, length = "STANCE_ATK_HEAVY_L2", 62 / 30
        w0,b0,f0=core.chain_start(heavy_l1,31 / 30)
        w=[w0,dict(w0,t=.08),attack_key(.16,(.7,.3,-.85),(.65,-.3,-.7)),
           attack_key(.2,(.95,.55,-.65),(.85,-.1,.52)),
           attack_key(.34,(.95,.75,-.75),(.98,-.1,.15)),
           attack_key(.84,(.0,.75,-.95),(-.9,-.1,.43),seg="strike",decel=.38,
                      via=[dict(grip=(.7,.75,-1.05),blade=(.5,-.1,-.86),free=True),
                           dict(grip=(.25,.75,-1.2),blade=(0,-.1,-.995),free=True),
                           dict(grip=(-.1,.75,-1.05),blade=(-.95,-.1,-.28),free=True)]),
           attack_key(.93,(.0,.75,-.95),(-.9,-.1,.43),seg="out"),
           attack_key(35 / 30,(.0,.75,-.95),(-.9,-.1,.43))]
        b=[b0,dict(b0,t=.08),attack_pose(.2,(-10,-8,0),(-20,-12,0),-.5),
           attack_pose(.34,(-12,-8,0),(-20,-12,0),-.5),
           attack_pose(.52,(0,-10,0),(-5,-18,0),-.6,(0,-.1)),
           attack_pose(.7,(-5,-8,0),(-15,-12,0),-.5),
           attack_pose(.84,(0,-7,0),(-15,-12,0),-.5),
           attack_pose(.93,(0,-7,0),(-15,-12,0),-.5),
           attack_pose(35 / 30,(0,-7,0),(-15,-12,0),-.5)]
        # Recover through the same forward/right safe lift as L1, not a head-crossing shortcut.
        wr,br=return_keys(1.35,length);w+=wr;b+=br
        step=(.30,.22,1.0);d=step[2]
        fk=[("R",.18,.5,(1.0,-1.05),.27),
            ("L",1.35,1.7,(feet["L"][0],-d+feet["L"][2]),.2),
            ("R",1.6,1.82,(feet["R"][0],-d+feet["R"][2]),.16)]
        return attack_clip(name,length,w,b,step,fk,f0,left_track=[(0,LEFT),(35/30,LEFT),(1.3,.1),(1.75,.1),(length-.16,LEFT),(length,LEFT)],chain_from=("STANCE_ATK_HEAVY_L1",31 / 30))

    def heavy_l3():
        name,length="STANCE_ATK_HEAVY_L3",1.7
        w0,b0,f0=core.chain_start(heavy_l2,35 / 30)
        w=[w0,dict(w0,t=.06),attack_key(.13,(-.1,1.1,-1.1),(-.6,.6,-.53)),attack_key(.2,(-.5,1.35,-1.25),(-.55,.83,.08)),
           attack_key(.25,(-.5,1.35,-1.25),(-.55,.83,.08)),
           attack_key(.43,(.4,.2,-1.85),(-.08,-.42,-.904),seg="strike",decel=.35,
                      via=[dict(grip=(-.25,1.05,-1.4),blade=(-.35,.65,-.67),free=True),
                           dict(grip=(.3,.85,-1.15),blade=(.05,.05,-.995),free=True)]),
           attack_key(.5,(.4,.2,-1.85),(-.08,-.42,-.904),seg="out"),
           attack_key(.93,(.4,.2,-1.85),(-.08,-.42,-.904))]
        b=[b0,dict(b0,t=.06),attack_pose(.13,(-5,0,0),(-10,2,0),-.15,(0,-.4)),attack_pose(.2,(10,2,0),(15,4,0),-.12,(0,-.45)),
           attack_pose(.25,(10,2,0),(15,4,0),-.12,(0,-.45)),
           attack_pose(.40,(0,-12,0),(-12,-22,0),-.6,(0,-.12)),
           attack_pose(.43,(0,-12,0),(-12,-22,0),-.6,(0,-.12)),
           attack_pose(.5,(0,-12,0),(-12,-22,0),-.62,(0,-.12)),
           attack_pose(.93,(0,-12,0),(-12,-22,0),-.62,(0,-.12))]
        wr,br=return_keys(1.15,length);w+=wr;b+=br
        step=(.14,.21,1.1);d=step[2]
        fk=[("L",.08,.35,(-.85,-1.85),.28),
            ("L",1.0,1.36,(feet["L"][0],-d+feet["L"][2]),.22),
            ("R",1.20,1.45,(feet["R"][0],-d+feet["R"][2]),.15)]
        return attack_clip(name,length,w,b,step,fk,f0,chain_from=("STANCE_ATK_HEAVY_L2",35 / 30))

    return [idle, walk, run, sprint, lockon, equip, unequip,
            # The free arm swings properly (owner 2026-10-13: too little off-hand motion one-handed).
            idle1, lambda: carry1("WALK", 1.2, -1.5, 0.6, 0.06), lambda: carry1("RUN", 0.68, -2, 0.7, 0.08),
            lambda: carry1("SPRINT", 0.53, -3, 0.55, 0.09), lockon1, lambda: life1(True), lambda: life1(False)] + [heavy_l1, heavy_l2, heavy_l3]
