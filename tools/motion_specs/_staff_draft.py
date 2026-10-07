"""DRAFT, NOT LOADED (the leading underscore keeps gen_player_anims from solving it): the staff clips that do not yet
pass the checker (CAST_H1 and the whole melee moveset). Copy a block back into staff.py once it passes. See
docs/design/combat_motion/STAFF_AUTHORING_NOTES.md."""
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


def caster_run():
    out = []
    for i, (dy, ty, sw) in enumerate([(0.0, 3, 30), (0.08, 0, 0), (0.0, -3, -30), (0.08, 0, 0), (0.0, 3, 30)]):
        out.append(
            K(0.1875 * i, [1.3, 0.45 + dy, -0.1], [168, 24], body=dict(torso_yaw=-2 + ty, torso_pitch=6),
              left_free=[sw, 0, 10, 40])
        )
    return out


def caster_sprint():
    out = []
    for i, (dy, ty, sw) in enumerate([(0.0, 3, 48), (0.08, 0, 0), (0.0, -3, -48), (0.08, 0, 0), (0.0, 3, 48)]):
        out.append(
            K(0.15 * i, [1.35, 0.4 + dy, 0.0], [172, 16], body=dict(torso_yaw=-2 + ty, torso_pitch=12),
              left_free=[sw, 0, 10, 60])
        )
    return out


def caster_lockon():
    base = dict(hilt=[0.95, 1.15, -1.0], blade=[-10, 62], roll=AUTO, left_hand=True, left_u=1.0,
                body=dict(torso_yaw=-8, torso_pitch=3))
    b = dict(base, hilt=[0.95, 1.2, -1.0], body=dict(torso_yaw=-8, torso_pitch=4))
    return [dict(base, sec=0.0), dict(b, sec=1.0), dict(base, sec=2.0)]


def caster_equip():
    return [
        K(0.0, [1.15, 1.9, 0.55], [140, 70], body=dict(torso_yaw=-10, torso_pitch=-2), left_free=[20, 0, 20, 40]),
        K(0.33, [1.3, 1.2, -0.7], [35, 72], ease="accelerate", body=dict(torso_yaw=-8, torso_pitch=2), left_free=[16, 0, 14, 30]),
        dict(C_IDLE, sec=0.6, ease="recover"),
    ]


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


def _gait(base, n, length, dy=0.04, dz=0.1, dyaw=3):
    out = []
    for i in range(n + 1):
        k = dict(base, sec=length * i / n)
        k["hilt"] = [base["hilt"][0], base["hilt"][1] + dy * (i % 2), base["hilt"][2] + (dz if i == 1 else -dz if i == 3 else 0.0)]
        b = dict(base["body"])
        b["torso_yaw"] = b.get("torso_yaw", 0) + (dyaw if i == 1 else -dyaw if i == 3 else 0)
        k["body"] = b
        out.append(k)
    out[-1] = dict(out[0], sec=length)
    return out


def melee_walk():
    return _gait(dict(M_IDLE, hilt=[0.7, 0.95, -0.9], blade=[-55, 30]), 4, 1.1)


def melee_run():
    return _gait(dict(M_IDLE, hilt=[0.8, 0.7, -0.7], blade=[-62, 14], body=dict(torso_yaw=-22, torso_pitch=6)), 4, 0.75, 0.06)


def melee_sprint():
    return _gait(dict(M_IDLE, hilt=[0.9, 0.55, -0.5], blade=[-70, 6], body=dict(torso_yaw=-16, torso_pitch=12)), 4, 0.6, 0.06)


def melee_lockon():
    a = dict(M_IDLE, hilt=[0.7, 1.15, -0.95], blade=[-45, 52])
    b = dict(a, hilt=[0.7, 1.19, -0.95])
    return [dict(a, sec=0.0), dict(b, sec=0.9), dict(a, sec=1.8)]


def melee_equip():
    return [
        K(0.0, [1.1, 1.9, 0.5], [150, 60], left_hand=True, left_u=-1.5, body=dict(torso_yaw=-15, torso_pitch=-2)),
        K(0.33, [0.9, 1.4, -0.6], [-20, 60], ease="accelerate", left_hand=True, left_u=0.6, body=dict(torso_yaw=-25, torso_pitch=2)),
        dict(M_IDLE, sec=0.6, ease="recover"),
    ]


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
carry("STANCE_CASTER_RUN", "ONE", 0.75, caster_run())
carry("STANCE_CASTER_SPRINT", "ONE", 0.6, caster_sprint())
carry("STANCE_CASTER_LOCKON", "ONE", 2.0, caster_lockon())
carry("STANCE_CASTER_EQUIP", "ONE", 0.6, caster_equip(), loop=False)
carry("STANCE_CASTMELEE_IDLE", "TWO", 1.8, melee_idle())
carry("STANCE_CASTMELEE_WALK", "TWO", 1.1, melee_walk())
carry("STANCE_CASTMELEE_RUN", "TWO", 0.75, melee_run())
carry("STANCE_CASTMELEE_SPRINT", "TWO", 0.6, melee_sprint())
carry("STANCE_CASTMELEE_LOCKON", "TWO", 1.8, melee_lockon())
carry("STANCE_CASTMELEE_EQUIP", "TWO", 0.6, melee_equip(), loop=False)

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
], CI)

# --- CAST_H1: ground-stamp heavy cast. S .66 A .06 R .60. The butt stamps the ground in front at 0.66 s.
attack("STANCE_ATK_CAST_H1", "ONE", (0.66, 0.06, 0.60), [
    dict(sec=0.0, ref="idle", phase="rest"),
    K(0.2, [0.72, 2.59, -0.55], [13, 124], ease="anticipate", phase="anticipation", left_hand=True, left_u=-1.52,
      body=B_(hip_yaw=-6, torso_yaw=-10, torso_pitch=-6, pelvis_y=-0.3, lunge=[0, -0.1])),
    K(0.4, [2.15, 2.35, 1.23], [-14, 69], ease="anticipate", phase="charge", left_hand=True, left_u=-0.88,
      body=B_(hip_yaw=-10, torso_yaw=-14, torso_pitch=-8, pelvis_y=-0.34, lunge=[0, -0.12], feet_L=[-0.55, 0.05], feet_R=[0.55, 0.15])),
    K(0.54, [0.46, 1.45, -1.66], [39, 102], ease="accelerate", phase="acceleration", left_hand=True, left_u=-0.39,
      body=B_(hip_yaw=0, torso_yaw=4, torso_pitch=8, pelvis_y=-0.3, lunge=[0, 0.1], feet_L=[-0.58, -0.25], feet_R=[0.55, 0.12])),
    K(0.66, [1.39, 0.68, -1.54], [17, 130], ease="strike", phase="stamp", left_hand=True, left_u=0.87,
      body=B_(hip_yaw=6, torso_yaw=10, torso_pitch=14, pelvis_y=-0.4, lunge=[0, 0.25], feet_L=[-0.6, -0.4], feet_R=[0.55, 0.1])),
    K(0.72, [0.42, 0.64, -1.5], [13, 90], ease="follow", phase="stamp_end", left_hand=True, left_u=0.17,
      body=B_(hip_yaw=6, torso_yaw=10, torso_pitch=14, pelvis_y=-0.4, lunge=[0, 0.25], feet_L=[-0.6, -0.4], feet_R=[0.55, 0.1])),
    K(0.95, [1.14, 0.79, -1.16], [-1, 87], ease="recover", phase="recovery", left_hand=False,
      body=B_(hip_yaw=3, torso_yaw=5, torso_pitch=6, pelvis_y=-0.2, lunge=[0, 0.12]), left_free=[10, 0, 14, 25]),
    dict(sec=1.32, ref="idle", phase="rest", ease="recover"),
], CI)

# --- CAST_S1: lead-end slant. S .34 A .10 R .40. A bat-like falling blow: the head drops from high right to low left.
attack("STANCE_ATK_CAST_S1", "TWO", (0.34, 0.10, 0.40), [
    dict(sec=0.0, ref="idle", phase="rest"),
    K(0.1, [0.94, 1.95, -0.29], [-14, 43], ease="anticipate", phase="anticipation", left_hand=True, left_u=0.88,
      body=B_(hip_yaw=-24, torso_yaw=-45, torso_pitch=-2, lunge=[0, -0.1], pelvis_y=-0.15, feet_L=[-0.55, 0.05], feet_R=[0.55, 0.12])),
    K(0.22, [1.09, 2.23, 0.68], [26, 46], ease="anticipate", phase="anticipation", left_hand=True, left_u=0.41,
      body=B_(hip_yaw=-34, torso_yaw=-60, torso_pitch=-4, lunge=[0, -0.15], pelvis_y=-0.2, feet_L=[-0.55, 0.05], feet_R=[0.55, 0.15])),
    K(0.34, [0.9, 1.45, -1.03], [-47, 38], ease="strike", phase="strike_start", left_hand=True, left_u=0.21,
      body=B_(hip_yaw=2, torso_yaw=-4, torso_pitch=6, lunge=[0, 0.25], pelvis_y=-0.28, feet_L=[-0.6, -0.4], feet_R=[0.55, 0.1])),
    K(0.44, [1, 0.52, -1.55], [-75, -3], ease="strike", phase="strike", left_hand=True, left_u=0.46,
      body=B_(hip_yaw=20, torso_yaw=34, torso_pitch=10, lunge=[0, 0.4], pelvis_y=-0.34, feet_L=[-0.6, -0.55], feet_R=[0.55, 0.1])),
    K(0.58, [0.11, 0.63, -0.96], [-84, -8], ease="follow", phase="follow_through", left_free=[-10, 0, 30, 30], left_hand=False, left_u=1.79,
      body=B_(hip_yaw=26, torso_yaw=46, torso_pitch=8, lunge=[0, 0.42], pelvis_y=-0.34, feet_L=[-0.6, -0.55], feet_R=[0.55, 0.1])),
    K(0.72, [0.63, 0.99, -1.19], [-73, 6], ease="recover", phase="recovery", left_hand=True, left_u=2.15,
      body=B_(hip_yaw=8, torso_yaw=-10, torso_pitch=4, lunge=[0, 0.2], pelvis_y=-0.2)),
    dict(sec=0.84, ref="idle", phase="rest", ease="recover"),
], MI)

# --- CAST_S2: opposite-end return, launched from S1's finish. S .26 A .10 R .38. The butt comes over and down.
attack("STANCE_ATK_CAST_S2", "TWO", (0.26, 0.10, 0.38), [
    dict(sec=0.0, phase="loaded", hilt=[0.2, 0.9, -1.0], blade=[-85, -40], roll=AUTO, left_hand=True, left_u=1.8),
    K(0.09, [1.09, 1.73, 0.18], [-132, -32], ease="anticipate", phase="anticipation", left_hand=True, left_u=2.14,
      body=B_(hip_yaw=20, torso_yaw=36, torso_pitch=0, lunge=[0, 0.3], pelvis_y=-0.3)),
    K(0.26, [1.3, 1.84, -1.19], [-163, 25], ease="strike", phase="strike_start", left_hand=True, left_u=0.59,
      body=B_(hip_yaw=-12, torso_yaw=-30, torso_pitch=8, lunge=[0, 0.3], pelvis_y=-0.3, feet_L=[-0.6, -0.5], feet_R=[0.55, 0.1])),
    K(0.36, [0.96, 1.46, -0.95], [167, 57], ease="strike", phase="strike", left_hand=True, left_u=0.45,
      body=B_(hip_yaw=-24, torso_yaw=-48, torso_pitch=10, lunge=[0, 0.35], pelvis_y=-0.34, feet_L=[-0.6, -0.55], feet_R=[0.55, 0.1])),
    K(0.5, [1.26, 1.14, -0.58], [163, 120], ease="follow", phase="follow_through", left_hand=True, left_u=1.34,
      body=B_(hip_yaw=-30, torso_yaw=-56, torso_pitch=6, lunge=[0, 0.35], pelvis_y=-0.3)),
    K(0.62, [1.05, 1.69, -1.1], [130, 68], ease="recover", phase="recovery", left_hand=True, left_u=0,
      body=B_(hip_yaw=-12, torso_yaw=-40, torso_pitch=4, lunge=[0, 0.2], pelvis_y=-0.2)),
    dict(sec=0.74, ref="idle", phase="rest", ease="recover"),
], MI, chain=dict(spec="STANCE_ATK_CAST_S1", at=0.58))

# --- CAST_S3: windmill finisher, one honest SWEEP. S .34 A .22 R .62.
attack("STANCE_ATK_CAST_S3", "TWO", (0.34, 0.22, 0.62), [
    dict(sec=0.0, phase="loaded", hilt=[0.8, 1.2, -1.2], blade=[150, 40], roll=AUTO, left_hand=True, left_u=1.8),
    K(0.2, [0.54, 2, -1.77], [97, -12], ease="anticipate", phase="anticipation", left_hand=True, left_u=-0.36,
      body=B_(hip_yaw=-30, torso_yaw=-70, torso_pitch=2, lunge=[0, -0.1], pelvis_y=-0.25)),
    K(0.34, [-0.21, 0.88, -0.99], [89, 14], ease="accelerate", phase="strike_start", left_hand=True, left_u=-0.06,
      body=B_(hip_yaw=-45, torso_yaw=-80, torso_pitch=2, lunge=[0, 0.0], pelvis_y=-0.28, feet_L=[-0.6, -0.3], feet_R=[0.55, 0.15])),
    K(0.45, [1.04, 0.95, -0.21], [25, -26], ease="strike", phase="strike", left_hand=True, left_u=-0.6,
      body=B_(hip_yaw=10, torso_yaw=10, torso_pitch=3, lunge=[0, 0.3], pelvis_y=-0.3, feet_L=[-0.6, -0.5], feet_R=[0.55, 0.2])),
    K(0.56, [0.7, 1.09, -1.11], [-121, -2], ease="follow", phase="strike_end", left_hand=True, left_u=0.42,
      body=B_(hip_yaw=50, torso_yaw=70, torso_pitch=3, lunge=[0, 0.35], pelvis_y=-0.3, feet_L=[-0.6, -0.5], feet_R=[0.55, 0.2])),
    K(0.78, [1.28, 2.09, -1.97], [-191, 22], ease="follow", phase="follow_through", left_hand=True, left_u=0.79,
      body=B_(hip_yaw=60, torso_yaw=95, torso_pitch=4, lunge=[0, 0.3], pelvis_y=-0.25)),
    K(1.0, [0.6, 1.0, -0.9], [-100, 30], ease="recover", phase="recovery", left_hand=True, left_u=1.4,
      body=B_(hip_yaw=20, torso_yaw=20, torso_pitch=3, lunge=[0, 0.15], pelvis_y=-0.15)),
    dict(sec=1.18, ref="idle", phase="rest", ease="recover"),
], MI, chain=dict(spec="STANCE_ATK_CAST_S2", at=0.50))

# --- CAST_SH: grip-shift smash. S .58 A .10 R .70. The left hand chokes down to the right hand (visible re-grip).
attack("STANCE_ATK_CAST_SH", "TWO", (0.58, 0.10, 0.70), [
    dict(sec=0.0, ref="idle", phase="rest"),
    K(0.18, [0.74, 1.52, -0.76], [-37, 51], ease="anticipate", phase="grip_change", left_hand=True, left_u=0.91,
      body=B_(hip_yaw=-10, torso_yaw=-30, torso_pitch=0, pelvis_y=-0.2)),
    K(0.32, [1.02, 2.35, -0.02], [69, 99], ease="anticipate", phase="anticipation", left_hand=True, left_u=-0.18,
      body=B_(hip_yaw=-24, torso_yaw=-45, torso_pitch=-4, pelvis_y=-0.3, lunge=[0, -0.1], feet_L=[-0.55, 0.05], feet_R=[0.55, 0.15])),
    K(0.45, [0.83, 2.5, 0.18], [85, 103], ease="anticipate", phase="anticipation", left_hand=True, left_u=-0.14,
      body=B_(hip_yaw=-28, torso_yaw=-50, torso_pitch=-6, pelvis_y=-0.34, lunge=[0, -0.15])),
    K(0.58, [1.46, 1.47, -0.81], [-29, -19], ease="strike", phase="strike_start", left_hand=True, left_u=0.34,
      body=B_(hip_yaw=8, torso_yaw=14, torso_pitch=16, pelvis_y=-0.42, lunge=[0, 0.4], feet_L=[-0.6, -0.6], feet_R=[0.55, 0.1])),
    K(0.68, [0.94, 1.31, -0.56], [21, -25], ease="follow", phase="impact", left_hand=True, left_u=0.21,
      body=B_(hip_yaw=8, torso_yaw=14, torso_pitch=16, pelvis_y=-0.46, lunge=[0, 0.42], feet_L=[-0.6, -0.6], feet_R=[0.55, 0.1])),
    K(1.0, [0.8, 1.1, -0.9], [-40, 25], ease="recover", phase="recovery", left_hand=True, left_u=1.0,
      body=B_(hip_yaw=-4, torso_yaw=-20, torso_pitch=6, pelvis_y=-0.25, lunge=[0, 0.2])),
    K(1.2, [0.93, 1.13, -0.78], [-54, 36], ease="recover", phase="regrip", left_hand=True, left_u=2.2,
      body=B_(torso_yaw=-30, torso_pitch=2, pelvis_y=-0.1)),
    dict(sec=1.38, ref="idle", phase="rest", ease="recover"),
], MI)
