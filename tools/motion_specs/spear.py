"""FIXTURE_THRUST (the spear): carries and the four attacks, authored for tools/motion_solver.py.

Docs: docs/design/combat_motion/SPEAR_AUTHORING_NOTES.md (research: SPEAR_STAFF.md).

Hand roles: the RIGHT fist is the REAR hand (weapon-local y = -2.6, 1.9 studs from the butt), the LEFT is the LEAD
hand that slides along the shaft (key field left_u = the weapon-local y it holds). Keys are authored with
`P(...)`: rear fist position, tip position and the lead hand's world anchor (left_u is derived by projecting the
anchor on the shaft), so "the shaft slides through a fixed lead hand" is simply a fixed anchor.

Character space: x right, y up, z BACK (forward is -z), origin = root joint (floor at y = -2), studs.
The spear is thrown from a profile (fencer) body: the upper body is yawed to the right (torso_yaw negative), so
the left shoulder is forward and the shaft passes right of the body centreline.
"""

import math

GY = -2.6  # Grip.Offset.Y: the weapon-local point in the rear fist
TIPLEN = 9.1  # rear fist to the tip (the tip is at local y = 6.5)
BUTTLEN = 1.9  # rear fist to the butt

R0 = [1.1, 1.2, 0.3]
T0 = [-0.16, 2.15, -8.66]
L0 = [0.78, 1.44, -1.97]
TORSO = -58.0
FEET0 = dict(feet_L=[-0.5, -0.3], feet_R=[0.5, 0.3], foot_L_lift=0.06, foot_R_lift=0.06, foot_L_yaw=0, foot_R_yaw=0)


def _aim(h, t):
    d = [t[i] - h[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d))
    d = [v / n for v in d]
    return [math.degrees(math.atan2(d[0], -d[2])), math.degrees(math.asin(d[1]))], d


def _tipv(rear, az, pitch, length=TIPLEN):
    a, p = math.radians(az), math.radians(pitch)
    return [rear[0] + length * math.sin(a) * math.cos(p), rear[1] + length * math.sin(p), rear[2] - length * math.cos(a) * math.cos(p)]


def P(sec, rear=R0, tip=T0, lead=L0, left=True, roll=0.0, body=None, slide=0.0, **kw):
    """One key. `rear` = the rear fist; `lead` = world anchor of the lead hand (projected on the shaft);
    left=False releases it. slide = how far the rear fist has slid FORWARD along the shaft from the grip
    point (Grip.Offset); the solver hilt is the grip point, which then sits `slide` behind the fist."""
    blade, d = _aim(rear, tip)
    hilt = [rear[i] - slide * d[i] for i in range(3)]
    k = dict(sec=sec, hilt=hilt, blade=blade, roll=roll)
    if left is not None:  # None: leave the left-hand weight to a left_w key field (a partial release / re-grip)
        k["left_hand"] = left
    if left is not False and lead is not None:
        k["left_u"] = GY + sum((lead[i] - hilt[i]) * d[i] for i in range(3))
    b = dict(torso_yaw=TORSO, torso_pitch=4)
    b.update(body or {})
    k["body"] = b
    k.update(kw)
    return k


def butt(rear, tip):
    """Butt position for a rear fist and tip (documentation helper)."""
    _, d = _aim(rear, tip)
    return [rear[i] - BUTTLEN * d[i] for i in range(3)]


IDLE = dict(P(0.0, body=dict(**FEET0, pelvis_y=0.0)))
IDLE.pop("sec")

# ----------------------------------------------------------------------------------------------------------
# carries (upper body only; mask "carry"): the idle is the exact start/end pose of every attack


def _breath(sec, dy, pitch):
    r = [R0[0], R0[1] + dy, R0[2]]
    t = [T0[0], T0[1] + 2.5 * dy, T0[2]]
    return P(sec, rear=r, tip=t, lead=[L0[0], L0[1] + dy, L0[2]], body=dict(torso_pitch=pitch), left_free=[10, 0, 10, 28])


CARRY_IDLE = dict(
    id="STANCE_POLEARM_IDLE", check=dict(two=True), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=2.0, loop=True,
    lag=dict(torso=0.0, arm=0.04, hilt=0.06, weapon=0.1),
    keys=[_breath(0.0, 0.0, 4.0), _breath(1.0, 0.04, 5.5), _breath(2.0, 0.0, 4.0)],
)

# WALK: guard held in the same clear profile as idle; the tip sways and the lead hand counter-bobs.
WALKT = -58.0


def _walk(sec, sway, bob, ty):
    r = [R0[0] + 0.03 * sway, R0[1] + 0.04 * bob, R0[2]]
    t = [T0[0] + 0.25 * sway, T0[1] + 0.05 * bob, T0[2]]
    return P(sec, rear=r, tip=t, lead=[L0[0] + 0.05 * sway, L0[1] - 0.06 * bob, L0[2]], body=dict(torso_yaw=ty, torso_pitch=3))


CARRY_WALK = dict(
    id="STANCE_POLEARM_WALK", check=dict(two=True), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=1.0, loop=True,
    lag=dict(torso=0.0, arm=0.04, hilt=0.06, weapon=0.1),
    keys=[_walk(0.0, 0, 0, WALKT), _walk(0.25, 1, 1, WALKT - 2), _walk(0.5, 0, 0, WALKT), _walk(0.75, -1, 1, WALKT + 2), _walk(1.0, 0, 0, WALKT)],
)

# RUN / SPRINT: the spear LOW AND BACK, tip trailing behind and down (never below the floor); only the right
# hand holds it, the left arm swings free. The shaft lies outside the body on the right.
RUN_R = [1.3, 0.6, 0.1]


def _run(sec, bob, ty, rear, tip, swing, pitch):
    r = [rear[0], rear[1] + 0.08 * bob, rear[2] + 0.1 * bob]
    return P(sec, rear=r, tip=tip, left=False, body=dict(torso_yaw=ty, torso_pitch=pitch), left_free=[10 + swing, 0, 10, 28 + 8 * abs(swing) / 30])


def _runloop(i, length, rear, tip, ty0, ty1, swing, pitch):
    out = []
    for j, (f, b, ty, sw) in enumerate([(0.0, 0, ty0, 0), (0.25, 1, 0.5 * (ty0 + ty1), swing), (0.5, 0, ty1, 0), (0.75, 1, 0.5 * (ty0 + ty1), -swing), (1.0, 0, ty0, 0)]):
        out.append(_run(f * length, b, ty, rear, tip, sw, pitch))
    return out


CARRY_RUN = dict(
    id="STANCE_POLEARM_RUN", check=dict(two=False), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=0.7, loop=True,
    lag=dict(torso=0.0, arm=0.03, hilt=0.05, weapon=0.07),
    keys=_runloop(0, 0.7, RUN_R, _tipv(RUN_R, -6, -6), -14, -6, 28, 8),
)
CARRY_SPRINT = dict(
    id="STANCE_POLEARM_SPRINT", check=dict(two=False), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=0.55, loop=True,
    lag=dict(torso=0.0, arm=0.03, hilt=0.05, weapon=0.07),
    keys=_runloop(0, 0.55, [1.4, 0.5, 0.25], _tipv([1.4, 0.5, 0.25], -4, -12), -6, 2, 38, 16),
)

# LOCKON: a levelled guard, tip aimed at the threat a little higher and more square than the idle.
CARRY_LOCKON = dict(
    id="STANCE_POLEARM_LOCKON", check=dict(two=True), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=2.0, loop=True,
    lag=dict(torso=0.0, arm=0.04, hilt=0.06, weapon=0.1),
    keys=[P(t, rear=[1.1, 1.25 + dy, 0.35], tip=[-0.05, 2.0 + 2 * dy, -8.7], lead=[0.76, 1.46 + dy, -1.95], body=dict(torso_yaw=-54, torso_pitch=p), left_free=[10, 0, 10, 28])
          for t, dy, p in ((0.0, 0.0, 5), (1.0, 0.035, 6.5), (2.0, 0.0, 5))],
)

# EQUIP: a bring-up from the carried-low pose: the spear rises on the right side, the tip comes up and forward, the lead
# hand joins the shaft at 0.3 s; ends exactly on the idle.
CARRY_EQUIP = dict(
    id="STANCE_POLEARM_EQUIP", end_pose_from="STANCE_POLEARM_IDLE", check=dict(two=True), kind="carry", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="carry", length=0.6,
    idle=IDLE,
    lag=dict(torso=0.0, arm=0.02, hilt=0.03, weapon=0.05),
    keys=[
        P(0.0, rear=RUN_R, tip=_tipv(RUN_R, -6, -6), left=False, body=dict(torso_yaw=-14, torso_pitch=8), left_free=[10, 0, 10, 28]),
        P(0.2, ease="accelerate", rear=[1.3, 0.95, 0.2], tip=_tipv([1.3, 0.95, 0.2], -4, 18), left=False, body=dict(torso_yaw=-36, torso_pitch=6), left_free=[30, 0, 14, 40]),
        P(0.30, ease="follow", rear=[1.15, 1.2, 0.3], tip=[0.0, 2.9, -8.5], lead=[0.78, 1.44, -1.97], left=True, body=dict(torso_yaw=-52, torso_pitch=5), left_free=[30, 0, 14, 40]),
        dict(sec=0.6, ref="idle", ease="recover"),
    ],
)

# ----------------------------------------------------------------------------------------------------------
# attacks (full body; pelvis travel in the clip <= 1 stud, real travel is the Movement Step)

LAG = dict(hip=0.0, torso=0.03, arm=0.05, hilt=0.06, weapon=0.08)


def B(hip, tor, pitch=4, fwd=0.0, py=0.0, **feet):
    d = dict(hip_yaw=hip, torso_yaw=tor, torso_pitch=pitch, lunge=[0, fwd], pelvis_y=py)
    d.update(dict(feet_L=[-0.5, -0.3], feet_R=[0.5, 0.3], foot_L_lift=0.06, foot_R_lift=0.06, foot_L_yaw=0, foot_R_yaw=0))
    for k, v in feet.items():
        if k == "lx":
            d["feet_L"][0] = v
        elif k == "lz":
            d["feet_L"][1] = v
        elif k == "rx":
            d["feet_R"][0] = v
        elif k == "rz":
            d["feet_R"][1] = v
        elif k == "ll":
            d["foot_L_lift"] = v
        elif k == "rl":
            d["foot_R_lift"] = v
        elif k == "lyaw":
            d["foot_L_yaw"] = v
        elif k == "ryaw":
            d["foot_R_yaw"] = v
    return d


def tipof(rear, az, pitch, length=TIPLEN):
    a, p = math.radians(az), math.radians(pitch)
    return [rear[0] + length * math.sin(a) * math.cos(p), rear[1] + length * math.sin(p), rear[2] - length * math.cos(a) * math.cos(p)]


def Q(sec, rear, az, pitch, gap, body, **kw):
    """A sweep key: shaft yaw az / pitch, the lead hand `gap` studs along the shaft from the rear fist."""
    tip = tipof(rear, az, pitch)
    _, d = _aim(rear, tip)
    lead = [rear[i] + gap * d[i] for i in range(3)]
    return P(sec, rear=rear, tip=tip, lead=lead, body=body, **kw)


L1 = dict(
    id="STANCE_ATK_THRUST_L1", start_pose_from="STANCE_POLEARM_IDLE", end_pose_from="STANCE_POLEARM_IDLE", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="full", length=0.74,
    timeline=(0.20, 0.14, 0.40), lag=LAG, idle=IDLE,
    keys=[
        dict(sec=0.0, ref="idle", phase="rest"),
        # coil: rear knee flexes, pelvis turns right and back, right shoulder back, the shaft slides back through the
        # lead hand, the tip dips
        P(0.07, phase="anticipation", ease="anticipate", rear=[1.15, 1.1, 0.7], tip=[-0.25, 2.0, -8.2], lead=L0,
          body=B(-14, -58, 6, fwd=-0.1, py=-0.22, rz=0.4, rl=0.0)),
        # drive: rear foot pushes, pelvis advances and unwinds, the rear hand runs along the flank, the left foot slides
        P(0.20, phase="strike_start", ease="accelerate", rear=[1.05, 1.2, -0.3], tip=[-0.2, 2.1, -9.0], lead=[0.7, 1.43, -2.1],
          body=B(-24, -38, 9, fwd=0.3, py=-0.2, lz=-0.7, rz=0.4, rl=0.12, ll=0.1)),
        P(0.27, phase="contact", ease="strike", rear=[0.95, 1.25, -1.0], tip=[-0.3, 2.2, -9.7], lead=[0.6, 1.45, -2.35],
          body=B(-30, -30, 12, fwd=0.45, py=-0.2, lz=-1.0, rz=0.45, rl=0.15, ll=0.0, ryaw=-15)),
        P(0.31, phase="contact_hold", rear=[0.95, 1.25, -1.05], tip=[-0.3, 2.2, -9.75], lead=[0.6, 1.45, -2.4],
          body=B(-30, -30, 12, fwd=0.47, py=-0.2, lz=-1.0, rz=0.45, rl=0.15, ll=0.0, ryaw=-15)),
        # pluck back, landing in the coil that loads the Sweeping Beat (the shoulder goes back, the tip rises right)
        P(0.44, phase="follow_through", ease="follow", rear=[1.15, 1.15, 0.6], tip=[0.2, 2.3, -8.4], lead=[0.78, 1.42, -2.0],
          body=B(-18, -52, 6, fwd=0.3, py=-0.2, lz=-0.9, rz=0.4, rl=0.1)),
        P(0.60, phase="recovery", ease="recover", rear=[1.12, 1.2, 0.35], tip=[-0.1, 2.15, -8.6], lead=L0,
          body=B(-6, -58, 5, fwd=0.1, py=-0.08, lz=-0.5, rz=0.3, rl=0.06)),
        dict(sec=0.74, ref="idle", phase="rest", ease="recover"),
    ],
)

def SH(sec, az, pitch, lead, gap, body, **kw):
    """A shuttle key: the lead fist pivots at `lead`; the rear fist (always at the grip point, 1.9 from the butt) is `gap`
    studs from it toward the butt. az / pitch = the TIP direction."""
    a, p = math.radians(az), math.radians(pitch)
    d = [math.sin(a) * math.cos(p), math.sin(p), -math.cos(a) * math.cos(p)]
    rear = [lead[i] - gap * d[i] for i in range(3)]
    tip = [rear[i] + 10.0 * d[i] for i in range(3)]
    return P(sec, rear=rear, tip=tip, lead=lead, body=body, **kw)


def SB(sec, az, pitch, lead, gap, cum, py=-0.25, fwd=0.0, **kw):
    """A beat key: the lead fist PIVOTS at `lead`, the rear fist is `gap` behind it on the shaft (it swings right as the tip
    goes left); `cum` = cumulative waist yaw (hip takes 45 percent)."""
    hip = 0.45 * cum
    feet = {k: v for k, v in kw.items() if k in ("lx", "lz", "rx", "rz", "ll", "rl", "lyaw", "ryaw")}
    rest = {k: v for k, v in kw.items() if k not in feet}
    return SH(sec, az, pitch, lead, gap, B(hip, cum - hip, 6, fwd=fwd, py=py, **feet), **rest)


L2 = dict(
    id="STANCE_ATK_THRUST_L2", end_pose_from="STANCE_POLEARM_IDLE", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="full", length=0.77,
    timeline=(0.17, 0.14, 0.46), lag=LAG, idle=IDLE,
    chain_from=dict(spec="STANCE_ATK_THRUST_L1", at=0.44),
    keys=[
        P(0.0, phase="coil", left_u=0.06852964163439051),
        # the beat: spine-driven, the pelvis leads, the torso and then the arms whip the shaft across the front
        SB(0.06, 2, -3, [0.8, 1.4, -2.0], 2.4, -62, phase="anticipation", ease="anticipate", rl=0.1, rz=0.5, lz=-0.5, fwd=-0.05),
        SB(0.17, -6, -2, [0.8, 1.43, -2.0], 1.9, -56, phase="strike_start", ease="accelerate", rl=0.1, rz=0.5, lz=-0.6, fwd=0.15, ryaw=-30),
        SB(0.22, -22, 0, [0.6, 1.42, -2.0], 1.8, -52, phase="contact", ease="accelerate", rl=0.1, rz=0.5, lz=-0.7, fwd=0.25, ryaw=-40),
        SB(0.29, -38, 2, [0.4, 1.42, -1.9], 1.7, -46, phase="contact_end", ease="accelerate", rl=0.05, rz=0.5, lz=-0.75, fwd=0.3, ryaw=-45),
        SB(0.40, -44, 3, [0.3, 1.42, -1.9], 1.7, -44, phase="follow_through", ease="follow", rz=0.45, lz=-0.7, fwd=0.3),
        SB(0.46, -35, 3, [0.4, 1.42, -1.9], 1.9, -48, phase="handoff", ease="recover", rz=0.4, lz=-0.6, fwd=0.2),
        P(0.62, phase="recovery", ease="recover", rear=R0, tip=T0, lead=L0,
          body=B(-6, -58, 5, fwd=0.1, py=-0.1, lz=-0.5, rz=0.3, rl=0.06)),
        dict(sec=0.77, ref="idle", phase="rest", ease="recover"),
    ],
)


# the butt strike: the lead (left) fist is the pivot, the shaft lies across the front of the chest and swings round it
# (tip back and low on the left, outside the left arm), the right fist drives the butt up and forward on the right.
L3 = dict(
    id="STANCE_ATK_THRUST_L3", wrist_primary=True, left_free_roll=True, end_pose_from="STANCE_POLEARM_IDLE", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", mask="full", length=0.76,
    timeline=(0.24, 0.16, 0.36), lag=LAG, idle=IDLE,
    check=dict(sweep_point="butt"),
    chain_from=dict(spec="STANCE_ATK_THRUST_L2", at=0.46),
    keys=[
        P(0.0, roll=-60, phase="shuttle", left_u=-0.6688545509505724),
        SB(0.10, -48, 8, [0.0, 1.3, -2.2], 1.6, -40, roll=-60, phase="anticipation", ease="anticipate", fwd=0.2, py=-0.3, lz=-0.6, rz=0.2, rl=0.0),
        SB(0.24, -56, -3, [-0.1, 1.4, -2.0], 1.3, -34, roll=-60, phase="strike_start", ease="accelerate", fwd=0.35, py=-0.3, lz=-0.6, rz=0.1, rl=0.0, ryaw=-20),
        SB(0.32, -62, -5, [-0.6, 1.35, -2.0], 1.2, -34, roll=-60, phase="contact", ease="strike", fwd=0.4, py=-0.3, lz=-0.6, rz=0.0, rl=0.0, ryaw=-20),
        SB(0.40, -64, -6, [-0.6, 1.35, -2.0], 1.2, -32, roll=-60, phase="contact_end", ease="follow", fwd=0.4, py=-0.3, lz=-0.6, rz=0.0, rl=0.0, ryaw=-20),
        SB(0.49, -50, -6, [0.0, 1.4, -2.2], 1.9, -44, roll=-60, phase="recovery", ease="recover", fwd=0.25, py=-0.2, lz=-0.5, rz=0.2, rl=0.0),
        P(0.60, roll=-60, phase="recovery", ease="recover", rear=[1.15, 1.2, 0.3], tip=[-1.0, 2.3, -8.4], lead=L0,
          body=B(-6, -52, 6, fwd=0.1, py=-0.12, lz=-0.5, rz=0.3, rl=0.05)),
        dict(sec=0.76, ref="idle", roll=-60, phase="rest", ease="recover"),
    ],
)

H1 = dict(
    id="STANCE_ATK_THRUST_H1", start_pose_from="STANCE_POLEARM_IDLE", end_pose_from="STANCE_POLEARM_IDLE", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", wrist_primary=True, left_free_roll=True, mask="full", length=0.99,
    timeline=(0.40, 0.16, 0.43), lag=LAG, idle=IDLE,
    keys=[
        dict(sec=0.0, ref="idle", phase="rest"),
        # coil: weight on the rear leg, shoulders wound back, the tip rises: the tell
        P(0.14, phase="anticipation", ease="anticipate", rear=[1.2, 1.0, 0.9], tip=[0.0, 2.9, -7.9], lead=[0.6, 1.3, -2.0],
          body=B(-16, -56, 8, fwd=-0.15, py=-0.3, lz=0.0, rz=0.55, rl=0.0)),
        P(0.30, phase="fake_hold", rear=[1.2, 1.0, 0.95], tip=[0.0, 2.95, -7.8], lead=[0.45, 1.3, -2.1],
          body=B(-18, -56, 9, fwd=-0.17, py=-0.32, lz=-0.1, rz=0.55, rl=0.0, ll=0.1)),
        P(0.35, phase="release", left=None, left_w=0.35, rear=[1.2, 1.0, 0.6], tip=[0.0, 2.8, -8.2], lead=[0.4, 1.3, -2.2],
          body=B(-16, -48, 9, fwd=0.1, py=-0.3, lz=-0.1, rz=0.2, rl=0.05, ll=0.1), left_free=[50, 0, 35, 25]),
        # the lead hand releases and swings behind, the rear leg passes through, the right arm drives alone
        P(0.40, phase="strike_start", ease="accelerate", rear=[1.1, 1.15, -0.5], tip=[-0.1, 2.5, -9.2], left=False,
          body=B(-12, -30, 10, fwd=0.35, py=-0.28, lz=-0.1, rz=-0.5, rl=0.15), left_free=[50, 0, 35, 25]),
        P(0.48, phase="contact", ease="accelerate", rear=[1.0, 1.3, -1.6], tip=[-0.2, 2.35, -10.4], left=False,
          body=B(-4, -22, 12, fwd=0.8, py=-0.2, lz=-0.1, rz=-1.2, rl=0.0), left_free=[40, 0, 45, 25]),
        P(0.56, phase="contact_end", ease="follow", rear=[1.0, 1.3, -1.65], tip=[-0.2, 2.3, -10.5], left=False,
          body=B(-4, -22, 12, fwd=0.82, py=-0.2, lz=-0.1, rz=-1.2, rl=0.0), left_free=[40, 0, 45, 25]),
        # follow-through: the lead hand comes back and catches the shaft, then the rear foot steps back to the guard
        P(0.62, phase="regrip", left=True, rear=[1.05, 1.25, -1.1], tip=[-0.15, 2.1, -9.5], lead=[0.6, 1.4, -2.4],
          body=B(-8, -30, 10, fwd=0.7, py=-0.2, lz=-0.1, rz=-1.1, rl=0.0), left_free=[45, 0, 35, 25]),
        P(0.70, phase="follow_through", ease="follow", rear=[1.1, 1.2, -0.7], tip=[-0.1, 2.0, -9.0], lead=[0.6, 1.4, -2.3],
          body=B(-14, -42, 8, fwd=0.6, py=-0.2, lz=-0.1, rz=-1.0, rl=0.0), left_free=[40, 0, 30, 28]),
        P(0.85, phase="recovery", ease="recover", rear=R0, tip=T0, lead=L0, body=B(-4, -58, 5, fwd=0.2, py=-0.1, lz=-0.3, rz=0.0)),
        dict(sec=0.99, ref="idle", phase="rest", ease="recover"),
    ],
)

SPECS = [CARRY_IDLE, CARRY_WALK, CARRY_RUN, CARRY_SPRINT, CARRY_LOCKON, CARRY_EQUIP, L1, L2, L3, H1]
