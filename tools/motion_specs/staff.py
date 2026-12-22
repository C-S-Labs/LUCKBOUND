"""FIXTURE_CAST (the staff): every carry and attack clip, authored for the motion solver.

Two grips of one weapon (the data shape is generic: any moveset may hold melee SWEEP deliveries and PROJECTILE casts):

  ONE  caster grip   stance FIXTURE_CASTER        carry prefix CASTER     CAST_L1 (planted cast), CAST_H1 (ground-stamp cast)
  TWO  melee grip    stance FIXTURE_CASTER_MELEE  carry prefix CASTMELEE  CAST_S1 (lead-end slant) -> CAST_S2 (opposite-end
                     return) -> CAST_S3 (windmill finisher), CAST_SH (grip-shift smash)

Character space: x right, y up, z BACK (forward is -z), origin = the pelvis (Root joint), floor at y = -2.0. `hilt` is the
point in the RIGHT fist (the weapon is welded to it); `blade` is the direction from the butt toward the orb; the shaft is a
round staff, so `roll` is free: roll="auto" lets the solver pick the roll that eases the wrists (flex/extension +-75,
deviation +-35). On the melee grip the left hand slides along the shaft (`left_u`, weapon-local y of the left fist).
Numbers are from docs/design/combat_motion/SPEAR_STAFF.md and TIMING_TRANSITIONS_FEEL.md.
"""

AUTO = "auto"


def K(sec, hilt, blade, **kw):
    k = dict(sec=sec, hilt=list(hilt), blade=list(blade), roll=AUTO)
    k.update(kw)
    return k


# =========================================================================================================
# CASTER GRIP (ONE): the staff is planted upright beside the body, orb up
# =========================================================================================================

C_IDLE = dict(
    hilt=[1.3, 0.62, -0.35],
    blade=[0, 86],
    roll=AUTO,
    body=dict(torso_yaw=-4, torso_pitch=1),
    left_free=[8, 0, 12, 18],
)


def caster_idle():
    a = dict(C_IDLE)
    b = dict(C_IDLE)
    b["hilt"] = [1.3, 0.65, -0.35]
    b["body"] = dict(torso_yaw=-4, torso_pitch=2)
    b["left_free"] = [10, 0, 12, 20]
    return [dict(a, sec=0.0), dict(b, sec=1.0), dict(a, sec=2.0)]


def caster_walk():
    out = []
    for i, (dz, pit, yaw, sw) in enumerate([(0.0, 74, 2, 16), (0.12, 72, 4, 0), (0.0, 74, 2, -16), (-0.12, 76, 0, 0), (0.0, 74, 2, 16)]):
        out.append(
            K(0.275 * i, [1.3, 0.55 + 0.05 * (i % 2), -0.35 + dz], [yaw, pit],
              body=dict(torso_yaw=-4 + (3 if i in (1,) else -3 if i == 3 else 0), torso_pitch=2),
              left_free=[sw, 0, 12, 20])
        )
    return out


# =========================================================================================================
# MELEE GRIP (TWO): both hands on the shaft, a quarterstaff
# =========================================================================================================

M_IDLE = dict(
    hilt=[0.7, 1.0, -0.9],
    blade=[-55, 35],
    roll=AUTO,
    left_hand=True,
    left_u=1.8,
    body=dict(torso_yaw=-30, torso_pitch=2),
)


def melee_idle():
    a = dict(M_IDLE)
    b = dict(M_IDLE, hilt=[0.7, 1.04, -0.9], body=dict(torso_yaw=-30, torso_pitch=3))
    return [dict(a, sec=0.0), dict(b, sec=0.9), dict(a, sec=1.8)]


SPECS = []
LAG = dict(hip=0.0, torso=0.035, arm=0.06, hilt=0.08, weapon=0.1)
REST = dict(pelvis_y=0.0, feet_L=[-0.5, 0.0], feet_R=[0.5, 0.0], foot_L_yaw=0, foot_R_yaw=0)


def carry(id_, grip, length, keys, loop=True, idle=None):
    s = dict(id=id_, kind="carry", weapon="FIXTURE_CAST", grip=grip, mask="carry", length=length, loop=loop,
             wrist_limits=dict(flex=75, dev=35, twist=80), lag=dict(torso=0.0, arm=0.03, hilt=0.05, weapon=0.07), keys=keys)
    if idle:
        s["idle"] = idle
    SPECS.append(s)
    return s


def attack(id_, grip, timeline, keys, idle, chain=None, **kw):
    s = dict(id=id_, kind="attack", weapon="FIXTURE_CAST", grip=grip, mask="full", length=round(sum(timeline), 3),
             timeline=tuple(timeline), wrist_limits=dict(flex=75, dev=35, twist=80), lag=LAG, idle=idle, keys=keys)
    if chain:
        s["chain_from"] = chain
    s.update(kw)
    SPECS.append(s)
    return s


def B_(**kw):
    d = dict(REST)
    d.update(kw)
    return d


def idle_of(base):
    d = dict(base)
    d["body"] = dict(base.get("body", {}), **REST)
    return d


carry("STANCE_CASTER_IDLE", "ONE", 2.0, caster_idle())
carry("STANCE_CASTER_WALK", "ONE", 1.1, caster_walk())
carry("STANCE_CASTMELEE_IDLE", "TWO", 1.8, melee_idle())

# =========================================================================================================
# ATTACKS
# =========================================================================================================
CI = idle_of(C_IDLE)
MI = idle_of(M_IDLE)

# --- CAST_L1: planted cast. S .30 A .04 R .40. Release (Active open) at 0.30 s: the head points at the aim.
attack("STANCE_ATK_CAST_L1", "ONE", (0.30, 0.04, 0.40), [
    dict(sec=0.0, ref="idle", phase="rest"),
    K(0.06, [1.3, 1.0, -0.15], [172, 76], ease="anticipate", phase="anticipation",
      body=B_(hip_yaw=-6, torso_yaw=-10, torso_pitch=-3, lunge=[0, -0.05], pelvis_y=-0.08), left_free=[25, 0, 18, 40]),
    K(0.15, [1.35, 1.25, -0.05], [176, 70], ease="anticipate", phase="anticipation",
      body=B_(hip_yaw=-12, torso_yaw=-20, torso_pitch=-4, lunge=[0, -0.1], pelvis_y=-0.14, feet_L=[-0.55, 0.05], feet_R=[0.55, 0.12]),
      left_free=[45, 0, 24, 55]),
    K(0.24, [1.2, 1.2, -0.7], [10, 55], ease="accelerate", phase="acceleration",
      body=B_(hip_yaw=0, torso_yaw=2, torso_pitch=2, lunge=[0, 0.1], pelvis_y=-0.18, feet_L=[-0.58, -0.2], feet_R=[0.55, 0.12]),
      left_free=[10, 0, 26, 40]),
    K(0.30, [1.1, 1.15, -1.25], [3, 26], ease="strike", phase="release",
      body=B_(hip_yaw=6, torso_yaw=16, torso_pitch=6, lunge=[0, 0.25], pelvis_y=-0.2, feet_L=[-0.6, -0.4], feet_R=[0.55, 0.1]),
      left_free=[-20, 0, 38, 12]),
    K(0.34, [1.1, 1.18, -1.3], [3, 28], ease="follow", phase="release_end",
      body=B_(hip_yaw=8, torso_yaw=18, torso_pitch=6, lunge=[0, 0.27], pelvis_y=-0.2, feet_L=[-0.6, -0.42], feet_R=[0.55, 0.1]),
      left_free=[-25, 0, 40, 10]),
    K(0.5, [1.2, 1.0, -1.0], [2, 50], ease="follow", phase="follow_through",
      body=B_(hip_yaw=5, torso_yaw=10, torso_pitch=4, lunge=[0, 0.18], pelvis_y=-0.14, feet_L=[-0.55, -0.3], feet_R=[0.55, 0.05]),
      left_free=[0, 0, 28, 20]),
    dict(sec=0.74, ref="idle", phase="rest", ease="recover"),
], CI, start_pose_from="STANCE_CASTER_IDLE", end_pose_from="STANCE_CASTER_IDLE")


# Not yet passing the checker (kept out so the old fitter clips stay in force): see tools/motion_specs/_staff_draft.py
