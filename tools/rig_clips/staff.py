"""Staff stances (caster one-handed, melee two-handed) and a DISSOLVE holster (no back seat, owner 2026-10-13)."""
from functools import partial


def register(core):
    gp1, gp2 = core.WEAPON_GRIP, core.GRIP_TWO
    feet = {"L": (-0.60, core.REST_FEET["L"][1], -0.18), "R": (0.60, core.REST_FEET["R"][1], 0.16)}
    holster = dict(sheathe_swap=0.6, draw_swap=0.35, length=1.0)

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

    def transition(prefix, two, draw):
        # Owner 2026-10-13: no back seat; the staff evaporates (Holster.Style DISSOLVE, Content/Weapons/Staff.luau).
        grip = gp2 if two else gp1
        idle = stance(prefix, two, "IDLE")
        r, g = idle["weapon"][0]
        key = dict(t=0, grip=tuple(g), blade=tuple(r[:, 1]), edge=tuple(r[:, 0]), free=True, exact=True)
        b0 = idle["body"][0]
        return core.dissolve_clip("STANCE_" + prefix + ("_EQUIP" if draw else "_UNEQUIP"), draw, key, b0, grip, idle["name"],
                                  length=holster["length"], held_until=holster["draw_swap"] if draw else holster["sheathe_swap"], two=two)

    clips=[]
    for prefix,two in (("CASTER",False),("CASTMELEE",True)):
        clips.extend(partial(stance,prefix,two,slot) for slot in ("IDLE","WALK","RUN","SPRINT","LOCKON"))
        clips.extend((partial(transition,prefix,two,True),partial(transition,prefix,two,False)))
    return clips
