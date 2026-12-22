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

    # === 2H light chain (GREATSWORD_FRAME_STUDY section 2): slam -> sweep with a wrap -> slam from the wrap =========
    # Rewritten 2026-10-15 (Claude) in the sword's construction: clean keys, the default arm solve, measured checks.
    # Archives 03-12 hold the failed per-frame-conditioned routes. Edges LEAD: every cutting key takes its edge in
    # the swing plane (edge_in(blade, n): n is the plane's normal, its sign picks the leading edge), never the flat.
    np = core.np

    def edge_in(blade, n):
        return tuple(float(x) for x in core.unit(np.cross(core.unit(np.array(blade, float)), np.array(n, float))))

    # Seats searched in their own body poses against the exact part boxes, the true head box, both reaches and the
    # floor (2026-10-15): the 1.8-stud handle overhangs the right hand by 1.25, so the low hold sits right of centre
    # with the blade angled forward-left (the study's right-high to centre-low diagonal) and the pommel clears the
    # torso beside it.
    PEAK_PALM, PEAK_BLADE = (0.7, 1.95, -0.3), (0.3, 0.95, 0.45)
    SLAM = tuple(float(x) for x in core.unit(np.cross(core.unit(np.array((-0.55, -0.3, -1.0))), core.unit(np.array(PEAK_BLADE)))))
    SWEEP = (0.0, -1.0, 0.0)  # horizontal right -> left sweep: plane normal = down

    def cut(t, palm, blade, n, **extra):
        return dict(t=t, grip=palm, blade=blade, edge=edge_in(blade, n), free=True, **extra)

    # The low hold (study "L1 end"): wide lunge, hands at the hips, blade ~20 deg below horizontal so the 8.2-stud
    # blade's tip just reaches the floor (it may not go through it).
    HOLD_PALM, HOLD_BLADE = (1.0, 0.45, -1.95), (-0.55, -0.3, -1.0)
    CONTACT_PALM, CONTACT_BLADE = (0.6, 1.15, -1.85), (-0.3, 0.35, -0.88)

    def hold_body(t):
        return attack_pose(t, (-10, -10, 0), (-20, -30, 0), -0.65, (0, -0.1))

    def slam_into_hold(t_peak, t_contact, t_hold, peak_palm, peak_blade):
        over = (0.0, 0.8, -0.6)
        return [cut(t_peak, peak_palm, peak_blade, SLAM),
                cut(t_contact, CONTACT_PALM, CONTACT_BLADE, SLAM, seg="strike", decel=0.35,
                    via=[dict(grip=(0.85, 1.85, -1.25), blade=over, edge=edge_in(over, SLAM), free=True)]),
                cut((t_contact + t_hold) / 2, (0.8, 0.75, -1.9), (-0.45, 0.0, -0.9), SLAM, seg="out"),
                cut(t_hold, HOLD_PALM, HOLD_BLADE, SLAM)]

    def rest_roll(t, palm, blade):
        """A recovery key whose roll follows the idle's edge: arriving with the idle's roll family, the arms do not
        unwind half a turn in the last frames (the continuity solve found ~220 deg of arm travel there otherwise)."""
        w0 = attack_idle_endpoint()  # the BAKED idle's solved hand: what the exact join pins
        r = core.nearest_sign(core.weapon_frame(blade, tuple(np.array(w0["r"])[:, 0])), w0["r"])
        return dict(t=t, grip=palm, blade=tuple(r[:, 1]), edge=tuple(r[:, 0]), r=r, free=True)

    def recover(t_from, length):
        """Hold low, then swing the blade up the right side and lay it back on the shoulder (study: 0.6-0.9 s)."""
        _, b0, _ = core.chain_start(idle, 0)
        w0 = attack_idle_endpoint()
        w = [dict(t=t_from + 0.15, grip=(0.75, 0.6, -1.75), blade=(-0.15, 0.15, -0.98), edge=None, free=True),
             rest_roll(t_from + 0.32, (0.65, 1.05, -1.55), (0.3, 0.75, -0.6)),
             rest_roll(t_from + 0.62, (0.65, 1.5, -1.35), (0.5, 0.85, 0.15)),
             dict(w0, t=length)]
        b = [attack_pose(t_from + 0.32, (-6, -6, 0), (-16, -14, 0), -0.4, (0, -0.08)), dict(b0, t=length)]
        return w, b

    def light_clip(name, length, w, b, step, fk, f0, **extra):
        c = attack_clip(name, length, w, b, step, fk, f0, **extra)
        c["support_grip"] = {"min": -0.9, "max": LEFT, "preferred": LEFT}  # the off hand may slide down the grip
        c["ease_joins"] = 6  # ease into the exact baked joins instead of snapping onto them
        return c

    def heavy_l1():
        """Blade off the shoulder, round behind the head and up to vertical over the right shoulder (weight back, chest
        coiled right), then driven straight down the centre line into a wide lunge; hold, then back onto the shoulder."""
        name, length = "STANCE_ATK_HEAVY_L1", 2.3
        _, b0, f0 = core.chain_start(idle, 0)
        w0 = attack_idle_endpoint()
        back = (0.15, 0.25, 0.96)
        w = [w0,
             dict(t=0.16, grip=(0.6, 2.0, -0.7), blade=back, edge=edge_in(back, SLAM), free=True),
             *slam_into_hold(0.36, 0.64, 0.8, PEAK_PALM, PEAK_BLADE),
             dict(t=31 / 30, grip=HOLD_PALM, blade=HOLD_BLADE, edge=edge_in(HOLD_BLADE, SLAM), free=True)]
        b = [b0, attack_pose(0.16, (-8, 0, 0), (-25, 4, 0), -0.05),
             attack_pose(0.36, (-10, 2, 0), (-25, 6, 0), -0.08),
             attack_pose(0.5, (-8, -4, 0), (-22, -10, 0), -0.3),
             attack_pose(0.64, (-8, -8, 0), (-20, -22, 0), -0.5, (0, -0.08)),
             hold_body(0.8), hold_body(31 / 30)]
        wr, br = recover(31 / 30, length)
        step = (0.36, 0.26, 1.15); d = step[2]
        fk = [("L", 0.36, 0.64, (-0.85, -1.9), 0.3),
              ("L", 1.5, 1.8, (feet["L"][0], -d + feet["L"][2]), 0.22),
              ("R", 1.7, 1.95, (feet["R"][0], -d + feet["R"][2]), 0.15)]
        return light_clip(name, length, w + wr, b + br, step, fk, f0)

    def heavy_l2():
        """From the L1 hold the blade is dragged back low along the right side (chest coiled right), then a waist-high
        sweep right to left that carries on round behind the LEFT hip; hold, then up and back onto the shoulder."""
        name, length = "STANCE_ATK_HEAVY_L2", 2.65
        w0, b0, f0 = core.chain_start(heavy_l1, 31 / 30)
        right = (0.98, 0.04, -0.15)
        wrap = (-0.85, -0.12, -0.5)  # forward-left: on R15 a wrap past the left hip crosses the arms
        w = [w0,
             cut(0.2, (0.75, 0.4, -1.6), (-0.1, -0.05, -0.99), SWEEP),
             cut(0.36, (0.95, 0.38, -1.1), (0.7, -0.03, -0.7), SWEEP),
             cut(0.56, (0.95, 0.35, -0.45), (0.55, 0.0, 0.83), SWEEP),
             cut(0.8, (0.2, 0.5, -1.55), (0.05, 0.08, -0.99), SWEEP, seg="strike", decel=0.38,
                 via=[dict(grip=(0.95, 0.45, -0.95), blade=right, edge=edge_in(right, SWEEP), free=True)]),
             cut(0.92, (-0.25, 0.45, -1.6), (-0.7, 0.0, -0.72), SWEEP, seg="out"),
             cut(1.06, (-0.45, 0.5, -1.3), wrap, SWEEP),
             dict(t=37 / 30, grip=(-0.45, 0.5, -1.3), blade=wrap, edge=edge_in(wrap, SWEEP), free=True)]
        b = [b0, attack_pose(0.2, (-12, -10, 0), (-22, -20, 0), -0.6),
             attack_pose(0.36, (-20, -9, 0), (-35, -16, 0), -0.58),
             attack_pose(0.56, (-22, -8, 0), (-40, -12, 0), -0.55),
             attack_pose(0.8, (0, -8, 0), (0, -12, 0), -0.5, (0, -0.1)),
             attack_pose(0.92, (5, -8, 0), (10, -12, 0), -0.5, (0, -0.1)),
             attack_pose(1.06, (5, -8, 0), (10, -14, 0), -0.5, (0, -0.1)),
             attack_pose(37 / 30, (5, -8, 0), (10, -14, 0), -0.5, (0, -0.1))]
        _, b0i, _ = core.chain_start(idle, 0)
        w0i = attack_idle_endpoint()
        wr = [rest_roll(1.4, (-0.2, 0.75, -1.55), (-0.5, 0.5, -0.7)), rest_roll(1.55, (0.05, 1.05, -1.55), (0.05, 0.85, -0.52)),
              rest_roll(1.95, (0.55, 1.45, -1.4), (0.45, 0.85, 0.2)),
              dict(w0i, t=length)]
        br = [attack_pose(1.55, (8, -5, 0), (5, -10, 0), -0.35), attack_pose(1.95, (-6, -2, 0), (-16, -4, 0), -0.15), dict(b0i, t=length)]
        step = (0.56, 0.24, 1.0); d = step[2]
        fk = [("R", 0.56, 0.8, (0.95, -1.0), 0.25),
              ("L", 1.95, 2.25, (feet["L"][0], -d + feet["L"][2]), 0.2),
              ("R", 2.15, 2.4, (feet["R"][0], -d + feet["R"][2]), 0.16)]
        return light_clip(name, length, w + wr, b + br, step, fk, f0, chain_from=("STANCE_ATK_HEAVY_L1", 31 / 30))

    def heavy_l3():
        """From the left-hip wrap the blade rises up the left side and over the top to vertical (no reversal: a loop),
        then the L1 slam into the same hold; hold, then back onto the shoulder."""
        name, length = "STANCE_ATK_HEAVY_L3", 2.55
        w0, b0, f0 = core.chain_start(heavy_l2, 37 / 30)
        w = [w0,
             cut(0.2, (-0.05, 1.1, -1.6), (-0.5, 0.72, -0.48), SLAM),
             cut(0.38, (-0.15, 1.85, -1.15), (-0.25, 0.95, 0.1), SLAM),
             cut(0.48, (0.3, 2.0, -0.8), (0.05, 0.97, 0.25), SLAM),
             *slam_into_hold(0.58, 0.9, 1.04, PEAK_PALM, PEAK_BLADE),
             dict(t=38 / 30, grip=HOLD_PALM, blade=HOLD_BLADE, edge=edge_in(HOLD_BLADE, SLAM), free=True)]
        b = [b0, attack_pose(0.2, (-2, -8, 0), (-6, -12, 0), -0.45),
             attack_pose(0.38, (0, 0, 0), (-5, 4, 0), -0.15),
             attack_pose(0.58, (-10, 2, 0), (-25, 6, 0), -0.1),
             attack_pose(0.72, (-8, -4, 0), (-22, -10, 0), -0.3),
             attack_pose(0.9, (-8, -8, 0), (-20, -22, 0), -0.5, (0, -0.08)),
             hold_body(1.04), hold_body(38 / 30)]
        wr, br = recover(38 / 30, length)
        step = (0.58, 0.26, 1.1); d = step[2]
        fk = [("L", 0.58, 0.9, (-0.85, -1.9), 0.28),
              ("L", 1.75, 2.05, (feet["L"][0], -d + feet["L"][2]), 0.22),
              ("R", 1.95, 2.2, (feet["R"][0], -d + feet["R"][2]), 0.15)]
        return light_clip(name, length, w + wr, b + br, step, fk, f0, chain_from=("STANCE_ATK_HEAVY_L2", 37 / 30))

    return [idle, walk, run, sprint, lockon, equip, unequip,
            # The free arm swings properly (owner 2026-10-13: too little off-hand motion one-handed).
            idle1, lambda: carry1("WALK", 1.2, -1.5, 0.6, 0.06), lambda: carry1("RUN", 0.68, -2, 0.7, 0.08),
            lambda: carry1("SPRINT", 0.53, -3, 0.55, 0.09), lockon1, lambda: life1(True), lambda: life1(False)] + [heavy_l1, heavy_l2, heavy_l3]
