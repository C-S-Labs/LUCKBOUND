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

    return [idle, walk, run, sprint, lockon, equip, unequip,
            # The free arm swings properly (owner 2026-10-13: too little off-hand motion one-handed).
            idle1, lambda: carry1("WALK", 1.2, -1.5, 0.6, 0.06), lambda: carry1("RUN", 0.68, -2, 0.7, 0.08),
            lambda: carry1("SPRINT", 0.53, -3, 0.55, 0.09), lockon1, lambda: life1(True), lambda: life1(False)]
