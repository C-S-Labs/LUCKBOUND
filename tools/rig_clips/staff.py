"""Staff stance pass02: centered diagonal back seat and over-shoulder lifecycle."""
from functools import partial


def register(core):
    gp1, gp2 = core.WEAPON_GRIP, core.GRIP_TWO
    feet = {"L": (-0.60, core.REST_FEET["L"][1], -0.18), "R": (0.60, core.REST_FEET["R"][1], 0.16)}
    holster = dict(part="LowerTorso", position=(0, 1.25, 0.95), rotation=(0, 180, -20), draw_swap=0.50, sheathe_swap=1.50)
    duration = 2.0

    def stance(prefix, two, slot):
        name = "STANCE_" + prefix + "_" + slot
        grip = gp2 if two else gp1
        point = (0.15, 1.05, -1.30) if two else (2.05, 0.90, -0.90)
        direction = (-0.35, 0.93, 0.07) if two else (0.20, 0.975, -0.10)
        length = {"IDLE": 2.0, "WALK": 1.2, "RUN": 0.68, "SPRINT": 0.53, "LOCKON": 2.0}[slot]
        sway = {"IDLE": 0, "WALK": 0.06, "RUN": 0.07, "SPRINT": 0.08, "LOCKON": 0}[slot]
        pitch = {"IDLE": 0, "WALK": 0, "RUN": -2, "SPRINT": -3, "LOCKON": 0}[slot]
        if two:
            c = core.carry2h(name, length, point, direction, (1,0,0), pitch, sway, lift=0.02, torso_yaw=0, twist=1 if sway else 0, weapon_grip=grip)
        else:
            c = core.carry(name, length, point, direction, (1,0,0), pitch, sway*2, sway, lhand=(-1.60,0.40,-0.15),torso_yaw=0,twist=1 if sway else 0, bind_grip=True,weapon_grip=grip)
            # Exact upright shaft keys: do not apply a sword hammer hold to the long caster shaft.
            w = [dict(t=t, grip=(point[0],point[1]+dy,point[2]+z),blade=direction,edge=(1,0,0),free=True,exact=True) for t,z,dy in ((0,-sway,.02),(length/4,0,0),(length/2,sway,.02),(3*length/4,0,0),(length,-sway,.02))]
            c["weapon"] = core.weapon_track(w,length)
        if slot == "IDLE":
            c["mask"] = "full"
            c["feet"] = core.feet_track(length,(0,1,0),[],start=feet)
        return c

    def transition(prefix,two,draw):
        grip = gp2 if two else gp1
        idle = stance(prefix,two,"IDLE")
        r,g = idle["weapon"][0]
        guard = dict(t=duration,grip=tuple(g),blade=tuple(r[:,1]),edge=tuple(r[:,0]),free=True,exact=True)
        seat = core.holster_key(.50,grip,holster=holster)
        rest = core.rest_key(0,grip)
        rest["grip"] = tuple(core.np.array(rest["grip"])+(0,.15,0))
        # Reach the centered seat, lift behind the right shoulder, then bring the shaft forward above it.
        # The shaft moves with the fixed palm seat throughout; no regrip or side-arm sweep.
        route = [rest, dict(seat,t=.35), seat,
            dict(seat,t=.75,grip=(1.10,1.25,.95)),
            dict(seat,t=1.0,grip=(1.45,2.15,.95)),
            dict(t=1.20,grip=(1.75,2.25,.30),blade=(.04,.999,-.02),edge=(1,0,0),free=True,exact=True),
            dict(t=1.45,grip=(1.85,1.65,-.90),blade=(.20,.975,-.10),edge=(1,0,0),free=True,exact=True),
            dict(guard,t=1.80),guard]
        left_end = idle["hands"][0]["Left"] if two else (-1.60,.40,-.15)
        left_rest = (-1.60,.40,-.15)
        body = [core.pose(t,(0,0,0),(0,0,0),(0,0,0),tuple(core.np.array(left_rest)+(core.np.array(left_end)-left_rest)*min(1,max(0,(t-1.45)/.35)))) for t in (0,.35,.50,.75,1.0,1.20,1.45,1.80,duration)]
        if not draw:
            route = [dict(k,t=duration-k["t"]) for k in reversed(route)]
            body = [dict(k,t=duration-k["t"]) for k in reversed(body)]
        c = core.holster_clip("STANCE_"+prefix+("_EQUIP" if draw else "_UNEQUIP"),duration,route,body,grip=grip,anchor="end" if draw else "start")
        c["idle"] = idle["name"]
        c["arm_continuity"] = True
        # Pin both grip modes to authored wrist orientation; offhand joins only after the shaft is forward.
        times = [k["t"] for k in body]
        c["hands"] = [dict(R=r.tolist(),Right=list(p),Left=[float(core.np.interp(i/core.FPS,times,[k["lhand"][j] for k in body])) for j in range(3)]) for i,(r,p) in enumerate(c["weapon"])]
        return c

    clips=[]
    for prefix,two in (("CASTER",False),("CASTMELEE",True)):
        clips.extend(partial(stance,prefix,two,slot) for slot in ("IDLE","WALK","RUN","SPRINT","LOCKON"))
        clips.extend((partial(transition,prefix,two,True),partial(transition,prefix,two,False)))
    return clips
