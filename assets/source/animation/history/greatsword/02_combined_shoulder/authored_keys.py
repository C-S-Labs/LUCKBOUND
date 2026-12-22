"""Greatsword stance keys; right-shoulder family and owner-reviewed attack gate."""


def register(core):
    pose, twohand_clip, carry2h = core.pose, core.twohand_clip, core.carry2h
    grip = core.GRIP_TWO
    prefix = "STANCE_HEAVY_"
    # Fixed seats; long blade rises behind/right of the shoulder instead of trailing downward.
    gp = (0.46, 2.22, -1.0)
    blade = core.unit(core.np.array((0.55, 0.55, 0.63)))
    # Local X is the sharpened edge axis. Put an edge down toward the shoulder,
    # rather than the broad flat face; retain the same up/back direction family.
    down = core.np.array((0.0, -1.0, 0.0))
    edge = core.unit(down - core.np.dot(down, blade) * blade)
    feet = {"L": (-0.62, core.REST_FEET["L"][1], -0.25), "R": (0.62, core.REST_FEET["R"][1], 0.2)}
    holster = {'part': 'UpperTorso', 'position': (1.5186133678007416, 1.2969831363872106, 0.5425546528797034), 'rotation': (-137.85632070901406, -38.26096036552597, 77.80044320390473), 'draw_swap': 0.4, 'sheathe_swap': 1.2}

    def body(t, pitch=-1.5, yaw=-20, lhand=(-1.5, 0, 0)):
        return pose(t, (0, 0, 0), (yaw, pitch, 0), (0, -0.04, 0), lhand, head=(-yaw, -pitch, 0))

    def key(t, **extra):
        return dict(t=t, grip=gp, blade=blade, edge=edge, free=True, exact=True, **extra)

    def idle():
        w = [key(0), dict(key(1), grip=(0.46, 2.215, -1.0)), key(2)]
        b = [body(0), body(1, -2), body(2)]
        c = twohand_clip(prefix+"IDLE", 2, w, b, loop=True, feet=core.feet_track(2,(0,1,0),[],start=feet))
        return c

    def carry(slot, length, pitch, sway, twist):
        c = carry2h(prefix+slot, length, gp, blade, edge, pitch, sway, lift=0.01, torso_yaw=-20, twist=twist, idle=prefix+"IDLE")
        for b in c["body"]:
            b["head"] = (-b["torso"][0], -b["torso"][1], 0)
        return c

    def walk(): return carry("WALK", 1.2, -1.5, 0.02, 0.6)
    def run(): return carry("RUN", 0.68, -2, 0.025, 0.8)
    def sprint(): return carry("SPRINT", 0.53, -2.5, 0.03, 0.9)
    def lockon():
        c=idle()
        c["name"]=prefix+"LOCKON"
        c["mask"]="carry"
        c.pop("feet",None)
        return c

    def lifecycle(draw):
        length=1.6
        hk=core.holster_key(holster["draw_swap"] if draw else holster["sheathe_swap"],grip,holster=holster)
        # High seat, outward extraction above the right shoulder, then settle forward.
        # The sharpened edge turns continuously; fixed right-palm binding never regrips.
        lifted=dict(hk,t=.6,grip=(1.55,2.4,.85))
        turned=dict(t=.86,grip=(1.55,2.45,.25),blade=(.1,.1,.99),edge=hk["edge"],free=True,exact=True)
        front=dict(t=1.15,grip=(.95,2.42,-.68),blade=blade,edge=edge,free=True,exact=True)
        reach=dict(hk,t=.4)
        if draw:
            w=[core.rest_key(0,grip),dict(hk,t=.32),reach,dict(hk,t=.46),lifted,turned,front,key(length)]
            b=[core.rest_pose(0),body(.32,0,0),body(.46,0,0),body(.6,0,0),body(.86,-1,-5),body(1.15,-1,-15),body(length)]
            c=core.draw_clip(prefix+"EQUIP",key(length),body(length),length,grip,holster=holster,reach_torso={},weapon_keys=w,body_keys=b)
        else:
            w=[key(0),dict(front,t=.36),dict(turned,t=.65),dict(lifted,t=.9),dict(hk,t=1.14),dict(hk,t=1.2),dict(hk,t=1.28),core.rest_key(length,grip)]
            b=[body(0),body(.36,-1,-15),body(.65,-1,-5),body(.9,0,0),body(1.14,0,0),body(1.28,0,0),core.rest_pose(length)]
            c=core.sheathe_clip(prefix+"UNEQUIP",key(0),body(0),grip,holster=holster,reach_torso={},length=length,weapon_keys=w,body_keys=b)
        c["idle"]=prefix+"IDLE"
        c["arm_continuity"]=True
        target=core.two_hands(c["weapon"],grip)
        for i,h in enumerate(target):
            t=i/core.FPS
            weight=max(0,min(1,(t-1.15)/.45)) if draw else max(0,min(1,1-t/.45))
            u=weight*weight*(3-2*weight)
            h["Left"]=[float(v) for v in core.np.array((-1.5,0,0))*(1-u)+core.np.array(h["Left"])*u]
        c["hands"]=target
        return c

    def equip():return lifecycle(True)
    def unequip():return lifecycle(False)

    return [idle,walk,run,sprint,lockon,equip,unequip]
