from pathlib import Path
p=Path('tools/rig_clips/greatsword.py');s=p.read_text();point=s.index('    return [idle, walk, run, sprint, lockon, equip, unequip,')
block='''    # First attack gate: study links 1–3 (slam, 270-degree sweep, slam).
    # The fourth spin-slam is omitted to retain the approved three-link TWO count.
    def attack_pose(t, hips=(0, 0, 0), torso=(0, 0, 0), drop=0, shift=(0, 0)):
        return pose(t, hips, torso, (shift[0], drop, shift[1]), (0, 0, 0),
                    head=(-(hips[0] + torso[0]), -(hips[1] + torso[1]), 0))

    def attack_key(t, palm, direction, edge_hint=None, **extra):
        return dict(t=t, grip=palm, blade=direction, edge=edge_hint, free=True, **extra)

    def attack_clip(name, length, w, b, step, foot_keys, start_feet, **extra):
        c = twohand_clip(name, length, w, b, idle=prefix + "IDLE",
                         locked=core.strike_frames(w, length),
                         feet=core.feet_track(length, step, foot_keys, start=start_feet), **extra)
        # The reviewed angled rest seats the off hand directly below the main hand.
        c["hands"] = core.two_hands(c["weapon"], grip, left_offsets=[LEFT] * len(c["weapon"]))
        return c

    def return_keys(start_t, length):
        # Explicit right-side lift; the long blade never takes a shortcut through the head.
        w0, b0, _ = core.chain_start(idle, 0)
        return [attack_key(start_t, (.65, .65, -1.25), (.5, .3, -.82)),
                attack_key((start_t + length) / 2, (.65, 1.35, -1.0), (.55, .75, .35)),
                dict(w0, t=length)], [attack_pose(start_t, (0, -5, 0), (-15, -12, 0), -.25),
                                        dict(b0, t=length)]

    def heavy_l1():
        name, length = "STANCE_ATK_HEAVY_L1", 1.95
        w0, b0, f0 = core.chain_start(idle, 0)
        w = [w0,
             attack_key(.16, (.5, 1.85, -.95), (.4, .9, .15)),
             attack_key(.4, (.65, 1.95, -.85), (.45, .89, .04)),
             attack_key(.43, (.65, 1.95, -.85), (.45, .89, .04)),
             attack_key(.6, (.05, -.25, -1.65), (.02, -.32, -.95), seg="strike", decel=.35,
                        via=[dict(grip=(.55, 1.5, -1.2), blade=(.35, .65, -.67), free=True),
                             dict(grip=(.15, .45, -1.65), blade=(.08, .05, -.995), free=True)]),
             attack_key(.66, (.05, -.28, -1.65), (.02, -.32, -.95), seg="out"),
             attack_key(1.1, (.05, -.28, -1.65), (.02, -.32, -.95))]
        b = [b0, attack_pose(.16, (-10, 2, 0), (-20, 3, 0), -.15),
             attack_pose(.4, (-15, 3, 0), (-20, 4, 0), -.22),
             attack_pose(.43, (-15, 3, 0), (-20, 4, 0), -.22),
             attack_pose(.53, (0, -12, 0), (-4, -25, 0), -.58, (0, -.12)),
             attack_pose(.6, (0, -12, 0), (-4, -25, 0), -.6, (0, -.12)),
             attack_pose(.66, (0, -12, 0), (-4, -25, 0), -.62, (0, -.12)),
             attack_pose(1.1, (0, -12, 0), (-4, -25, 0), -.62, (0, -.12))]
        wr, br = return_keys(1.35, length);w += wr;b += br
        step=(.30,.23,1.15);d=step[2]
        fk=[("L",.27,.53,(-.82,-1.85),.3),
            ("L",1.2,1.6,(feet["L"][0],-d+feet["L"][2]),.22),
            ("R",1.5,1.84,(feet["R"][0],-d+feet["R"][2]),.15)]
        return attack_clip(name,length,w,b,step,fk,f0)

    def heavy_l2():
        name, length = "STANCE_ATK_HEAVY_L2", 2.05
        w0,b0,f0=core.chain_start(heavy_l1,1.1)
        w=[w0,
           attack_key(.2,(1.05,.1,-.65),(.85,-.1,.52)),
           attack_key(.34,(1.15,.15,-.5),(.98,-.1,.15)),
           attack_key(.84,(-1.0,.25,.05),(-.65,-.1,.75),seg="strike",decel=.38,
                      via=[dict(grip=(.85,.3,-1.35),blade=(.5,-.1,-.86),free=True),
                           dict(grip=(.1,.3,-1.7),blade=(0,-.1,-.995),free=True),
                           dict(grip=(-.85,.3,-1.2),blade=(-.95,-.1,-.28),free=True)]),
           attack_key(.93,(-1.0,.25,.05),(-.65,-.1,.75),seg="out"),
           attack_key(1.2,(-1.0,.25,.05),(-.65,-.1,.75))]
        b=[b0,attack_pose(.2,(-15,-10,0),(-30,-16,0),-.6),
           attack_pose(.34,(-20,-8,0),(-35,-15,0),-.57),
           attack_pose(.52,(0,-10,0),(-5,-18,0),-.6,(0,-.1)),
           attack_pose(.7,(18,-8,0),(30,-14,0),-.55),
           attack_pose(.84,(22,-7,0),(35,-12,0),-.5),
           attack_pose(.93,(22,-7,0),(35,-12,0),-.5),
           attack_pose(1.2,(22,-7,0),(35,-12,0),-.5)]
        # Lift outside the left shoulder, carry over the top, then settle to the right rest.
        w += [attack_key(1.45,(-.75,1.1,-.55),(-.6,.7,.35)),
              attack_key(1.72,(.2,1.6,-1.2),(.15,.98,.1)),dict(core.chain_start(idle,0)[0],t=length)]
        b += [attack_pose(1.45,(10,-3,0),(15,-5,0),-.22),dict(core.chain_start(idle,0)[1],t=length)]
        step=(.30,.22,1.0);d=step[2]
        fk=[("R",.18,.5,(1.0,-1.05),.27),
            ("L",1.35,1.7,(feet["L"][0],-d+feet["L"][2]),.2),
            ("R",1.65,1.98,(feet["R"][0],-d+feet["R"][2]),.16)]
        return attack_clip(name,length,w,b,step,fk,f0,chain_from=("STANCE_ATK_HEAVY_L1",1.1))

    def heavy_l3():
        name,length="STANCE_ATK_HEAVY_L3",1.7
        w0,b0,f0=core.chain_start(heavy_l2,1.2)
        w=[w0,attack_key(.2,(-.75,1.85,-.9),(-.45,.89,.04)),
           attack_key(.25,(-.75,1.85,-.9),(-.45,.89,.04)),
           attack_key(.43,(.05,-.25,-1.65),(.02,-.32,-.95),seg="strike",decel=.35,
                      via=[dict(grip=(-.5,1.4,-1.25),blade=(-.3,.65,-.7),free=True),
                           dict(grip=(-.1,.4,-1.65),blade=(-.05,.05,-.995),free=True)]),
           attack_key(.5,(.05,-.28,-1.65),(.02,-.32,-.95),seg="out"),
           attack_key(.93,(.05,-.28,-1.65),(.02,-.32,-.95))]
        b=[b0,attack_pose(.2,(12,2,0),(20,4,0),-.22),
           attack_pose(.25,(12,2,0),(20,4,0),-.22),
           attack_pose(.35,(0,-12,0),(-4,-25,0),-.6,(0,-.12)),
           attack_pose(.43,(0,-12,0),(-4,-25,0),-.6,(0,-.12)),
           attack_pose(.5,(0,-12,0),(-4,-25,0),-.62,(0,-.12)),
           attack_pose(.93,(0,-12,0),(-4,-25,0),-.62,(0,-.12))]
        wr,br=return_keys(1.15,length);w+=wr;b+=br
        step=(.14,.21,1.1);d=step[2]
        fk=[("L",.08,.35,(-.85,-1.85),.28),
            ("L",1.0,1.36,(feet["L"][0],-d+feet["L"][2]),.22),
            ("R",1.28,1.62,(feet["R"][0],-d+feet["R"][2]),.15)]
        return attack_clip(name,length,w,b,step,fk,f0,chain_from=("STANCE_ATK_HEAVY_L2",1.2))

'''
s=s[:point]+block+s[point:];s=s.rstrip()+'\n';pos=s.rindex('lambda: life1(False)]');s=s[:pos]+s[pos:].replace('lambda: life1(False)]','lambda: life1(False)] + [heavy_l1, heavy_l2, heavy_l3]',1);p.write_text(s,encoding='utf-8')
