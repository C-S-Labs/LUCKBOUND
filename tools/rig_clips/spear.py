"""Spear stance keys: low guard, tip forward and up (frame study), and a DISSOLVE holster (no sheathe)."""
from functools import partial


def register(core):
    np = core.np
    grip = core.GRIP_TWO
    length = 2.0
    # Frame study guard: the rear (right) hand at the right hip, the front (left) hand by the sternum, the shaft rising
    # ~40 deg with the tip forward. The front hand sits 1.3 up the shaft from the rear (the grip's own spacing is for
    # thrusts); the chest is turned 30 deg right so it reaches. Owner 2026-10-13: no sheathe, the spear evaporates.
    point = (1.2, 0.95, -0.85)  # elbow bent, forearm level: the fist's own tilt raises the shaft (no flipped wrist)
    axis = core.unit(np.array((-0.45, 0.0, -0.9)))
    axis[1] = np.tan(np.radians(40)) * np.hypot(axis[0], axis[2])
    axis = core.unit(axis)
    side = core.unit(np.cross(axis, (0.0, 1.0, 0.0)))
    edge = tuple(float(x) for x in core.unit(np.cross(axis, side)))  # the head's flat faces sideways
    axis = tuple(float(x) for x in axis)
    front = grip["g"][1] + 1.0  # weapon-local y of the front hand
    yaw = -30
    feet = {"L": (-0.62, core.REST_FEET["L"][1], -0.28), "R": (0.62, core.REST_FEET["R"][1], 0.22)}
    holster = dict(sheathe_swap=0.6, draw_swap=0.35, length=1.0)

    def spaced(c):
        c["hands"] = core.two_hands(c["weapon"], grip, left_offsets=[front] * len(c["weapon"]))
        return c

    def idle():
        c = core.carry2h("STANCE_POLEARM_IDLE", length, point, axis, edge, -1.5, 0.015, lift=0.025, torso_yaw=yaw, twist=0.4)
        c["mask"] = "full"
        c["feet"] = core.feet_track(length, (0, 1, 0), [], start=feet)
        return spaced(c)

    def moving(name, seconds, pitch, sway, lift, twist):
        # Owner 2026-10-13: the chest turn read as a lean while running, and the head looked aside: moving carries turn
        # 10 deg, and the head undoes the chest exactly (eyes forward).
        c = core.carry2h(name, seconds, point, axis, edge, pitch, sway, lift=lift, torso_yaw=-8, twist=twist, idle="STANCE_POLEARM_IDLE")
        for b in c["body"]:
            b["head"] = (-b["torso"][0], -b["torso"][1], 0)
        return spaced(c)

    def lifecycle(draw):
        key = dict(t=0, grip=point, blade=axis, edge=edge, free=True, exact=True)
        body = core.pose(0, (0, 0, 0), (yaw, -1.5, 0), (0, 0, 0), (0, 0, 0))
        return core.dissolve_clip("STANCE_POLEARM_" + ("EQUIP" if draw else "UNEQUIP"), draw, key, body, grip, "STANCE_POLEARM_IDLE",
                                  length=holster["length"], held_until=holster["draw_swap"] if draw else holster["sheathe_swap"], left_offset=front)

    # One-handed (owner 2026-10-13): the right hand alone on the rear third, by the hip, the shaft forward and a little
    # up (tip low ahead), the left arm free. Same grip on the shaft as two hands (Content AltGrips.ONE).
    one = core.WEAPON_GRIP
    point1 = (1.15, 0.35, -0.55)
    axis1 = core.unit(np.array((0.05, 0.0, -1.0)))
    axis1[1] = np.tan(np.radians(-20))  # tip ahead and low: the fist's own tilt (owner 2026-10-13: the hand twitched)
    axis1 = core.unit(axis1)
    side1 = core.unit(np.cross(axis1, (0.0, 1.0, 0.0)))
    edge1 = tuple(float(x) for x in core.unit(np.cross(side1, axis1)))  # the same roll as two hands (no 180 flip on Z)
    axis1 = tuple(float(x) for x in axis1)
    lhand1 = (-1.6, 0.25, -0.15)

    OFF_HAND = {"WALK": (-1.55, 0.35, -0.2), "RUN": (-1.45, 0.75, -0.45), "SPRINT": (-1.4, 0.85, -0.5)}  # elbow bends with pace

    def carry1(slot, seconds, pitch, swing, sway):
        c = core.carry("STANCE_POLEARM1H_" + slot, seconds, point1, axis1, edge1, pitch, swing, sway, lhand=OFF_HAND.get(slot, lhand1), torso_yaw=-5, twist=2 if swing else 0, bind_grip=True, weapon_grip=one)
        c["idle"] = "STANCE_POLEARM1H_IDLE"
        if slot in OFF_HAND:
            c["mask"] = "carry_main"
        for b in c["body"]:
            b["head"] = (-b["torso"][0], -b["torso"][1], 0)
        return c

    def idle1():
        c = carry1("IDLE", length, -1, 0, 0)
        c["mask"] = "full"
        c["feet"] = core.feet_track(length, (0, 1, 0), [], start=feet)
        c.pop("idle", None)
        return c

    def life1(draw):
        k = dict(t=0, grip=point1, blade=axis1, edge=edge1, free=True, exact=True)
        b = core.pose(0, (0, 0, 0), (-5, -1, 0), (0, 0, 0), lhand1, head=(5, 1, 0))
        c = core.dissolve_clip("STANCE_POLEARM1H_" + ("EQUIP" if draw else "UNEQUIP"), draw, k, b, one, "STANCE_POLEARM1H_IDLE",
                               length=holster["length"], held_until=holster["draw_swap"] if draw else holster["sheathe_swap"], two=False)
        c["binding"] = core.rig_binding(one)
        return c

    one_handed = [idle1, partial(carry1, "WALK", 1.2, -2, 0.6, 0.04), partial(carry1, "RUN", 0.68, -4, 0.7, 0.05),
                  partial(carry1, "SPRINT", 0.53, -6, 0.55, 0.06), partial(carry1, "LOCKON", 2.0, -1, 0, 0), partial(life1, True), partial(life1, False)]

    return [idle,
            partial(moving, "STANCE_POLEARM_WALK", 1.2, -2, 0.07, 0.035, 2),
            partial(moving, "STANCE_POLEARM_RUN", 0.68, -6, 0.09, 0.04, 2),
            partial(moving, "STANCE_POLEARM_SPRINT", 0.53, -9, 0.10, 0.04, 2.5),
            partial(moving, "STANCE_POLEARM_LOCKON", 1.2, -2, 0.035, 0.025, 1), partial(lifecycle, True), partial(lifecycle, False)] + one_handed
