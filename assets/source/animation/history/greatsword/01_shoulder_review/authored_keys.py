"""Greatsword stance keys; right-shoulder family and owner-reviewed attack gate."""


def register(core):
    pose, twohand_clip, carry2h = core.pose, core.twohand_clip, core.carry2h
    grip = core.GRIP_TWO
    prefix = "STANCE_HEAVY_"
    # Fixed seats; long blade rises behind/right of the shoulder instead of trailing downward.
    gp = (0.55, 2.03, -1.0)
    blade = core.unit(core.np.array((0.55, 0.55, 0.63)))
    # Local X is the sharpened edge axis. Put an edge down toward the shoulder,
    # rather than the broad flat face; retain the same up/back direction family.
    down = core.np.array((0.0, -1.0, 0.0))
    edge = core.unit(down - core.np.dot(down, blade) * blade)
    feet = {"L": (-0.62, core.REST_FEET["L"][1], -0.25), "R": (0.62, core.REST_FEET["R"][1], 0.2)}
    holster = dict(part="LowerTorso", position=(1.557682614815052, 0.5576826148150519, 0.7797091769699686), rotation=(33.852887879007866, -21.514552764995383, -36.20178216600416), draw_swap=0.3, sheathe_swap=0.75)

    def body(t, pitch=-1.5, yaw=-20, lhand=(-1.5, 0, 0)):
        return pose(t, (0, 0, 0), (yaw, pitch, 0), (0, -0.04, 0), lhand, head=(-yaw, -pitch, 0))

    def key(t, **extra):
        return dict(t=t, grip=gp, blade=blade, edge=edge, free=True, exact=True, **extra)

    def idle():
        w = [key(0), dict(key(1), grip=(0.55, 2.02, -1.0)), key(2)]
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

    def equip():
        name_is_draw=True
        length=1.05
        hk=core.holster_key(0.3,grip,holster=holster)
        rest=core.rest_key(0,grip)
        w=[rest, dict(hk,t=0.24),hk,
           dict(t=0.5,grip=(1.7,1.1,0.55),blade=blade,edge=edge,free=True,exact=True),
           dict(t=0.74,grip=(1.15,1.4,-0.45),blade=blade,edge=edge,free=True,exact=True),key(length)]
        b=[core.rest_pose(0),body(0.24,0,0),body(0.3,0,0),body(0.5,-3,-12),body(0.74,-3,-20),body(length)]
        c=core.draw_clip(prefix+"EQUIP",key(length),body(length),length,grip,holster=holster,reach_torso={},weapon_keys=w,body_keys=b)
        c["idle"]=prefix+"IDLE"
        target=core.two_hands(c["weapon"],grip)
        for i,h in enumerate(target):
            t=i/core.FPS
            weight=max(0,min(1,(t-0.65)/0.4)) if name_is_draw else max(0,min(1,1-t/0.4))
            u=weight*weight*(3-2*weight)
            h["Left"]=[float(v) for v in core.np.array((-1.5,0,0))*(1-u)+core.np.array(h["Left"])*u]
        c["hands"]=target
        return c

    def unequip():
        name_is_draw=False
        length=1.1
        hk=core.holster_key(0.75,grip,holster=holster)
        w=[key(0),dict(t=0.3,grip=(1.15,1.4,-0.45),blade=blade,edge=edge,free=True,exact=True),
           dict(t=0.55,grip=(1.7,1.1,0.55),blade=blade,edge=edge,free=True,exact=True),
           hk,dict(hk,t=0.81),core.rest_key(length,grip)]
        b=[body(0),body(0.3,-3,-20),body(0.55,-3,-12),body(0.75,0,0),body(0.81,0,0),core.rest_pose(length)]
        c=core.sheathe_clip(prefix+"UNEQUIP",key(0),body(0),grip,holster=holster,reach_torso={},length=length,weapon_keys=w,body_keys=b)
        c["idle"]=prefix+"IDLE"
        target=core.two_hands(c["weapon"],grip)
        for i,h in enumerate(target):
            t=i/core.FPS
            weight=max(0,min(1,(t-0.65)/0.4)) if name_is_draw else max(0,min(1,1-t/0.4))
            u=weight*weight*(3-2*weight)
            h["Left"]=[float(v) for v in core.np.array((-1.5,0,0))*(1-u)+core.np.array(h["Left"])*u]
        c["hands"]=target
        return c

    return [idle,walk,run,sprint,lockon,equip,unequip]
