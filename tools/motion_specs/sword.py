"""FIXTURE_SWEEP (the sword): every carry and attack clip of both grips, authored as motion specs.

Round 3 (docs/design/combat_motion/SWORD_AUTHORING_NOTES.md).  Character space: x right, y up, z BACK (forward is
-z), origin = the pelvis, studs.  Yaw + turns left.  Format: docs/design/combat_motion/PIPELINE.md.

Every spec turns on forearm_twist (the elbow takes the forearm twist, the wrist keeps flexion +-75 / deviation +-35)
and refit (the solver moves the hilt, never the blade direction, where an authored key would exceed those limits).
The hilt / blade / roll numbers of the attack keys were fitted with a search against the exact body (wrist, reach and
weapon clearance), then rounded here.
"""

W = "FIXTURE_SWEEP"
ONE, TWO = "ONE", "TWO"

# The attack rest body: standing, pelvis at carry height, knees soft (a foot lift of 0.04 is what lets the legs reach
# without sinking the pelvis), feet shoulder-width.  An attack first and last key are this body.
REST = dict(pelvis_y=0.0, foot_L_lift=0.04, foot_R_lift=0.04, feet_L=[-0.55, 0.0], feet_R=[0.55, 0.0])
LAG = dict(hip=0.0, torso=0.02, arm=0.03, hilt=0.04, weapon=0.05)
CLAG = dict(torso=0.0, arm=0.03, hilt=0.04, weapon=0.05)

# ---- stance idles (the pose every entry attack starts and ends in) ------------------------------------------------
IDLE1 = dict(hilt=[1.23, 0.39, -0.47], blade=[6, 18], roll=98, body=dict(**REST), left_free=[10, 0, 10, 22])
IDLE2 = dict(hilt=[-0.1, 2.08, -1.3], blade=[-19, 77], roll=118, body=dict(**REST), left_hand=True)


def carry(cid, grip, length, keys, loop=True, **extra):
    spec = dict(id=cid, kind="carry", weapon=W, grip=grip, mask="carry", forearm_twist=True, refit=True, push_cap=0.35,
                length=length, loop=loop, lag=CLAG, keys=keys)
    spec.update(extra)
    return spec


def cyc(base, length, n, bob, sway, swing, pitch=0.0, dz=0.0, left=(10, 0, 10, 22), two=False):
    """A loop of 2*n half-cycles around `base` (hilt/blade/roll): the hilt bobs by `bob` on the footfalls, the torso
    sways +-sway degrees, the free left arm swings by +-swing (a two-handed carry has no free arm)."""
    keys = []
    for i in range(2 * n + 1):
        phase = i % 2  # 0 = passing, 1 = footfall
        side = 0.0 if phase == 0 else (1.0 if (i // 2) % 2 == 0 else -1.0)
        h = list(base["hilt"])
        h[1] -= bob * phase
        h[2] += dz * side
        k = dict(sec=round(length * i / (2 * n), 4), hilt=h, blade=list(base["blade"]), roll=base["roll"],
                 body=dict(torso_yaw=sway * side, torso_pitch=pitch + 0.8 * phase))
        if two:
            k["left_hand"] = True
        else:
            sw = swing * (1.0 if i % 4 == 1 else -1.0 if i % 4 == 3 else 0.0)
            k["left_free"] = [left[0] + sw, 0, left[2], left[3] + 4 * phase]
        keys.append(k)
    keys[-1] = dict(keys[0], sec=length)
    return keys


# ---- ONE-HAND carries ---------------------------------------------------------------------------------------------
W1 = dict(hilt=[1.23, 0.39, -0.47], blade=[6, 18], roll=98)  # walk shares the idle pose
LOCK1 = dict(hilt=[1.25, 0.52, -0.62], blade=[3, 24], roll=96)
RUN1 = dict(hilt=[1.65, 0.4, 0.5], blade=[172, -10], roll=100)
SPR1 = dict(hilt=[1.75, 0.5, 0.25], blade=[182, -5], roll=98)

# ---- TWO-HAND carries ---------------------------------------------------------------------------------------------
W2 = dict(hilt=[-0.1, 2.08, -1.3], blade=[-19, 77], roll=118)
LOCK2 = dict(hilt=[-0.1, 2.0, -1.4], blade=[-15, 72], roll=118)
RUN2 = dict(hilt=[0.0, 1.95, -1.1], blade=[-5, 70], roll=118)
SPR2 = dict(hilt=[0.1, 1.9, -1.0], blade=[0, 65], roll=118)

SPECS = [
    carry("STANCE_ONEHAND_IDLE", ONE, 1.6, [
        dict(sec=0.0, hilt=[1.23, 0.39, -0.47], blade=[6, 18], roll=98, body=dict(torso_pitch=0.0), left_free=[10, 0, 10, 22]),
        dict(sec=0.8, hilt=[1.23, 0.43, -0.47], blade=[6, 19], roll=98, body=dict(torso_pitch=0.8), left_free=[11, 0, 10, 23]),
        dict(sec=1.6, hilt=[1.23, 0.39, -0.47], blade=[6, 18], roll=98, body=dict(torso_pitch=0.0), left_free=[10, 0, 10, 22]),
    ]),
    carry("STANCE_ONEHAND_WALK", ONE, 1.0, cyc(W1, 1.0, 2, 0.03, 3, 22, dz=0.05)),
    carry("STANCE_ONEHAND_LOCKON", ONE, 1.6, cyc(LOCK1, 1.6, 1, 0.025, 0, 0, dz=0.0)),
    carry("STANCE_ONEHAND_RUN", ONE, 0.7, cyc(RUN1, 0.7, 2, 0.06, 5, 34, pitch=3, dz=0.08)),
    carry("STANCE_ONEHAND_SPRINT", ONE, 0.55, cyc(SPR1, 0.55, 2, 0.07, 6, 50, pitch=9, dz=0.1)),
    carry("STANCE_ONEHAND_EQUIP", ONE, 0.5, [
        dict(sec=0.0, hilt=[1.65, 0.4, 0.5], blade=[172, -10], roll=100, left_free=[10, 0, 10, 22]),
        dict(sec=0.17, ease="anticipate", hilt=[1.6, 0.8, 0.0], blade=[110, 10], roll=100, left_free=[15, 0, 14, 30]),
        dict(sec=0.34, ease="follow", hilt=[1.3, 0.55, -0.55], blade=[25, 30], roll=95, left_free=[10, 0, 10, 22]),
        dict(sec=0.5, ease="recover", hilt=[1.23, 0.39, -0.47], blade=[6, 18], roll=98, left_free=[10, 0, 10, 22]),
    ], loop=False, end_pose_from="STANCE_ONEHAND_IDLE"),

    # ---- SWEEP_L1: diagonal down-cut, high right to low left (Zornhau) --------------------------------------------
    dict(
        id="STANCE_ATK_SWEEP_L1", kind="attack", weapon=W, grip=ONE, mask="full", start_pose_from="STANCE_ONEHAND_IDLE", forearm_twist=True, wrist_primary=True, refit=True,
        push_cap=0.35, length=0.60, timeline=(0.17, 0.13, 0.30), end_pose_from="STANCE_ONEHAND_IDLE", lag=LAG, idle=IDLE1,
        keys=[
            dict(sec=0.0, ref="idle", phase="rest"),
            dict(sec=0.09, phase="anticipation", ease="follow", hilt=[1.94, 1.88, 0.10], blade=[157, 60], roll=111,
                 body=dict(hip_yaw=-14, torso_yaw=-26, torso_pitch=-4, lunge=[0.0, -0.1], pelvis_y=-0.08,
                           feet_L=[-0.55, 0.05], feet_R=[0.55, 0.1], foot_R_lift=0.0), left_free=[35, 0, 20, 45]),
            dict(sec=0.17, phase="strike_start", ease="accelerate", hilt=[1.81, 2.93, -0.81], blade=[53, 34], roll=161,
                 body=dict(hip_yaw=-2, torso_yaw=-8, torso_pitch=4, lunge=[0.0, 0.2], pelvis_y=-0.2,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.45], foot_R_lift=0.0), left_free=[15, 0, 22, 35]),
            dict(sec=0.235, phase="contact", ease="strike", hilt=[0.79, 2.58, -2.21], blade=[7, -36], roll=164,
                 body=dict(hip_yaw=10, torso_yaw=16, torso_pitch=10, lunge=[0.0, 0.4], pelvis_y=-0.3,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.7], foot_R_lift=0.0), left_free=[-20, 0, 25, 30]),
            dict(sec=0.30, phase="contact_end", ease="follow", hilt=[-0.61, 1.73, -2.52], blade=[-60, -34], roll=207,
                 body=dict(hip_yaw=20, torso_yaw=30, torso_pitch=14, lunge=[0.0, 0.5], pelvis_y=-0.34,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.8], foot_R_lift=0.0), left_free=[-10, 0, 20, 30]),
            dict(sec=0.38, phase="follow_through", ease="follow", hilt=[0.55, 2.03, -2.54], blade=[-98, -24], roll=205,
                 body=dict(hip_yaw=24, torso_yaw=36, torso_pitch=12, lunge=[0.0, 0.5], pelvis_y=-0.32)),
            dict(sec=0.43, phase="recovery", ease="recover", hilt=[-0.41, 1.84, -2.43], blade=[-34, -1], roll=149,
                 body=dict(hip_yaw=16, torso_yaw=24, torso_pitch=8, lunge=[0.0, 0.4], pelvis_y=-0.25)),
            dict(sec=0.48, phase="recovery", ease="recover", hilt=[1.01, 0.87, -1.50], blade=[-8, 28], roll=142,
                 body=dict(hip_yaw=10, torso_yaw=14, torso_pitch=5, lunge=[0.0, 0.25], pelvis_y=-0.15, feet_R=[0.55, -0.4])),
            dict(sec=0.60, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ---- SWEEP_L2: rising return cut from L1 low-left finish to high right (Unterhau) -----------------------------
    dict(
        id="STANCE_ATK_SWEEP_L2", kind="attack", weapon=W, grip=ONE, mask="full", forearm_twist=True, wrist_primary=True, refit=True,
        push_cap=0.35, length=0.61, timeline=(0.13, 0.15, 0.33), chain_from=dict(spec="STANCE_ATK_SWEEP_L1", at=0.40),
        end_pose_from="STANCE_ONEHAND_IDLE", lag=LAG, idle=IDLE1,
        keys=[
            dict(sec=0.0, phase="inherited", hilt=[1.0, 1.0, -1.0], blade=[0, 0], roll=0),
            dict(sec=0.05, phase="cross_load", ease="follow", hilt=[0.10, -0.08, -1.72], blade=[-82, 4], roll=123,
                 body=dict(hip_yaw=26, torso_yaw=38, torso_pitch=12, lunge=[0.0, 0.5], pelvis_y=-0.34, feet_R=[0.55, -0.8],
                           foot_R_lift=0.0)),
            dict(sec=0.13, phase="strike_start", ease="accelerate", hilt=[-0.28, 1.68, -2.57], blade=[-44, -16], roll=182,
                 body=dict(hip_yaw=14, torso_yaw=18, torso_pitch=8, lunge=[0.0, 0.5], pelvis_y=-0.3, feet_R=[0.55, -0.8],
                           foot_R_lift=0.0)),
            dict(sec=0.205, phase="contact", ease="strike", hilt=[1.24, 2.02, -2.09], blade=[12, 9], roll=175,
                 body=dict(hip_yaw=-4, torso_yaw=-4, torso_pitch=4, lunge=[0.0, 0.5], pelvis_y=-0.3, feet_L=[-0.6, -0.1],
                           feet_R=[0.55, -0.8], foot_R_lift=0.0), left_free=[-15, 0, 22, 30]),
            dict(sec=0.28, phase="contact_end", ease="follow", hilt=[1.49, 2.47, -1.04], blade=[61, 35], roll=171,
                 body=dict(hip_yaw=-14, torso_yaw=-24, torso_pitch=0, lunge=[0.0, 0.45], pelvis_y=-0.25, feet_L=[-0.6, -0.1],
                           feet_R=[0.55, -0.8]), left_free=[20, 0, 24, 35]),
            dict(sec=0.38, phase="follow_through", ease="follow", hilt=[1.15, 2.19, -0.98], blade=[68, 65], roll=159,
                 body=dict(hip_yaw=-18, torso_yaw=-30, torso_pitch=-4, lunge=[0.0, 0.4], pelvis_y=-0.2)),
            dict(sec=0.50, phase="recovery", ease="recover", hilt=[1.46, 0.72, -0.91], blade=[15, 31], roll=123,
                 body=dict(hip_yaw=-6, torso_yaw=-10, torso_pitch=2, lunge=[0.0, 0.2], pelvis_y=-0.1, feet_R=[0.55, -0.3])),
            dict(sec=0.61, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ---- SWEEP_L3: committed finisher, a lunging thrust from the high-right guard -------------------------------------
    dict(
        id="STANCE_ATK_SWEEP_L3", kind="attack", weapon=W, grip=ONE, mask="full", forearm_twist=True, wrist_primary=True, refit=True,
        push_cap=0.35, length=0.78, timeline=(0.22, 0.16, 0.40), chain_from=dict(spec="STANCE_ATK_SWEEP_L2", at=0.38),
        end_pose_from="STANCE_ONEHAND_IDLE", lag=LAG, idle=IDLE1,
        keys=[
            dict(sec=0.0, phase="inherited", hilt=[1.0, 1.0, -1.0], blade=[0, 0], roll=0),
            dict(sec=0.09, phase="draw", ease="follow", hilt=[1.40, 1.70, -0.20], blade=[0, -4], roll=30,
                 body=dict(hip_yaw=-10, torso_yaw=-18, torso_pitch=-3, lunge=[0.0, -0.1], pelvis_y=-0.15,
                           feet_L=[-0.55, 0.1], feet_R=[0.55, 0.0], foot_R_lift=0.0), left_free=[30, 0, 22, 40]),
            dict(sec=0.22, phase="strike_start", ease="accelerate", hilt=[1.48, 1.79, -0.75], blade=[0, -4], roll=13,
                 body=dict(hip_yaw=-2, torso_yaw=-4, torso_pitch=8, lunge=[0.0, 0.25], pelvis_y=-0.28,
                           feet_L=[-0.6, 0.15], feet_R=[0.55, -0.7], foot_R_lift=0.0), left_free=[-5, 0, 24, 32]),
            dict(sec=0.30, phase="contact", ease="strike", hilt=[1.44, 1.65, -1.78], blade=[0, -4], roll=4,
                 body=dict(hip_yaw=8, torso_yaw=10, torso_pitch=16, lunge=[0.0, 0.55], pelvis_y=-0.38,
                           feet_L=[-0.6, 0.2], feet_R=[0.55, -0.95], foot_R_lift=0.0), left_free=[-25, 0, 26, 28]),
            dict(sec=0.38, phase="contact_end", ease="follow", hilt=[1.47, 1.69, -2.10], blade=[0, -4], roll=-4,
                 body=dict(hip_yaw=10, torso_yaw=12, torso_pitch=18, lunge=[0.0, 0.6], pelvis_y=-0.4)),
            dict(sec=0.54, phase="follow_through", ease="follow", hilt=[1.20, 1.70, -1.80], blade=[-3, -10], roll=30,
                 body=dict(hip_yaw=8, torso_yaw=10, torso_pitch=16, lunge=[0.0, 0.55], pelvis_y=-0.38)),
            dict(sec=0.66, phase="recovery", ease="recover", hilt=[2.12, 0.91, -0.81], blade=[12, 20], roll=24,
                 body=dict(hip_yaw=3, torso_yaw=5, torso_pitch=6, lunge=[0.0, 0.25], pelvis_y=-0.15, feet_R=[0.55, -0.4])),
            dict(sec=0.78, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ---- SWEEP_H1: lunging overhead chop ----------------------------------------------------------------------------
    dict(
        id="STANCE_ATK_SWEEP_H1", kind="attack", weapon=W, grip=ONE, mask="full", start_pose_from="STANCE_ONEHAND_IDLE", forearm_twist=True, wrist_primary=True, refit=True,
        push_cap=0.35, length=0.90, timeline=(0.30, 0.18, 0.42), end_pose_from="STANCE_ONEHAND_IDLE", lag=LAG, idle=IDLE1,
        keys=[
            dict(sec=0.0, ref="idle", phase="rest"),
            dict(sec=0.12, phase="raise", ease="follow", hilt=[1.60, 2.39, -0.42], blade=[169, 40], roll=127,
                 body=dict(hip_yaw=-8, torso_yaw=-10, torso_pitch=-8, lunge=[0.0, -0.15], pelvis_y=-0.12,
                           feet_L=[-0.55, 0.1], feet_R=[0.55, 0.0], foot_R_lift=0.0), left_free=[35, 0, 22, 45]),
            dict(sec=0.25, phase="apex", ease="anticipate", hilt=[1.42, 3.06, 0.24], blade=[177, 81], roll=120,
                 body=dict(hip_yaw=-6, torso_yaw=-8, torso_pitch=-14, lunge=[0.0, -0.2], pelvis_y=-0.2,
                           feet_L=[-0.55, 0.15], feet_R=[0.55, 0.05], foot_R_lift=0.0), left_free=[50, 0, 25, 55]),
            dict(sec=0.30, phase="strike_start", ease="accelerate", hilt=[0.90, 2.84, -1.24], blade=[9, 50], roll=107,
                 body=dict(hip_yaw=0, torso_yaw=0, torso_pitch=0, lunge=[0.0, 0.1], pelvis_y=-0.25,
                           feet_L=[-0.6, 0.15], feet_R=[0.55, -0.4], foot_R_lift=0.0), left_free=[20, 0, 24, 40]),
            dict(sec=0.39, phase="contact", ease="strike", hilt=[0.72, 1.98, -2.73], blade=[9, 19], roll=110,
                 body=dict(hip_yaw=4, torso_yaw=6, torso_pitch=24, lunge=[0.0, 0.5], pelvis_y=-0.4,
                           feet_L=[-0.6, 0.2], feet_R=[0.55, -0.9], foot_R_lift=0.0), left_free=[-20, 0, 26, 30]),
            dict(sec=0.48, phase="contact_end", ease="follow", hilt=[1.26, 1.35, -2.81], blade=[10, 30], roll=74,
                 body=dict(hip_yaw=4, torso_yaw=6, torso_pitch=32, lunge=[0.0, 0.6], pelvis_y=-0.45)),
            dict(sec=0.62, phase="follow_through", ease="follow", hilt=[1.16, 0.76, -2.38], blade=[-2, -2], roll=74,
                 body=dict(hip_yaw=3, torso_yaw=4, torso_pitch=28, lunge=[0.0, 0.6], pelvis_y=-0.42)),
            dict(sec=0.78, phase="recovery", ease="recover", hilt=[1.44, 0.91, -0.97], blade=[3, 26], roll=74,
                 body=dict(hip_yaw=1, torso_yaw=2, torso_pitch=10, lunge=[0.0, 0.25], pelvis_y=-0.15, feet_R=[0.55, -0.4])),
            dict(sec=0.90, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ======================= TWO-HAND GRIP ================================================================================
    carry("STANCE_SWORD2H_IDLE", TWO, 1.8, [
        dict(sec=0.0, hilt=[-0.1, 2.08, -1.3], blade=[-19, 77], roll=118, left_hand=True, body=dict(torso_pitch=0.0)),
        dict(sec=0.9, hilt=[-0.1, 2.12, -1.3], blade=[-19, 78], roll=118, left_hand=True, body=dict(torso_pitch=0.8)),
        dict(sec=1.8, hilt=[-0.1, 2.08, -1.3], blade=[-19, 77], roll=118, left_hand=True, body=dict(torso_pitch=0.0)),
    ]),
    carry("STANCE_SWORD2H_WALK", TWO, 1.1, cyc(W2, 1.1, 2, 0.03, 3, 0, dz=0.05, two=True)),
    carry("STANCE_SWORD2H_LOCKON", TWO, 1.8, cyc(LOCK2, 1.8, 1, 0.025, 0, 0, two=True)),
    carry("STANCE_SWORD2H_RUN", TWO, 0.75, cyc(RUN2, 0.75, 2, 0.06, 4, 0, pitch=4, dz=0.06, two=True)),
    carry("STANCE_SWORD2H_SPRINT", TWO, 0.6, cyc(SPR2, 0.6, 2, 0.07, 4, 0, pitch=10, dz=0.08, two=True)),
    carry("STANCE_SWORD2H_EQUIP", TWO, 0.55, [
        dict(sec=0.0, hilt=[0.0, 1.95, -1.1], blade=[-5, 70], roll=118, left_hand=True),
        dict(sec=0.2, ease="anticipate", hilt=[-0.05, 2.0, -1.2], blade=[-12, 74], roll=118, left_hand=True),
        dict(sec=0.55, ease="recover", hilt=[-0.1, 2.08, -1.3], blade=[-19, 77], roll=118, left_hand=True),
    ], loop=False, end_pose_from="STANCE_SWORD2H_IDLE"),

    # ---- SWEEP2H_L1: two-handed diagonal down-cut, slower and wider ------------------------------------------------
    dict(
        id="STANCE_ATK_SWEEP2H_L1", kind="attack", weapon=W, grip=TWO, mask="full", start_pose_from="STANCE_SWORD2H_IDLE",
        forearm_twist=True, wrist_primary=True, refit=True, push_cap=0.35, length=0.78, timeline=(0.22, 0.16, 0.40),
        end_pose_from="STANCE_SWORD2H_IDLE", lag=LAG, idle=IDLE2,
        keys=[
            dict(sec=0.0, ref="idle", phase="rest"),
            dict(sec=0.11, phase="anticipation", ease="follow", hilt=[0.84, 2.49, -0.38], blade=[162, 70], roll=-42, left_hand=True,
                 body=dict(hip_yaw=-14, torso_yaw=-26, torso_pitch=-4, lunge=[0.0, -0.1], pelvis_y=-0.1,
                           feet_L=[-0.55, 0.05], feet_R=[0.55, 0.1], foot_R_lift=0.0)),
            dict(sec=0.22, phase="strike_start", ease="accelerate", hilt=[0.20, 2.30, -1.30], blade=[40, 35], roll=-10, left_hand=True,
                 body=dict(hip_yaw=-2, torso_yaw=-6, torso_pitch=4, lunge=[0.0, 0.25], pelvis_y=-0.25,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.5], foot_R_lift=0.0)),
            dict(sec=0.30, phase="contact", ease="strike", hilt=[-0.25, 2.00, -1.30], blade=[10, -5], roll=10, left_hand=True,
                 body=dict(hip_yaw=8, torso_yaw=14, torso_pitch=12, lunge=[0.0, 0.5], pelvis_y=-0.35,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.8], foot_R_lift=0.0)),
            dict(sec=0.38, phase="contact_end", ease="follow", hilt=[0.94, 1.49, -0.63], blade=[62, -37], roll=46, left_hand=True,
                 body=dict(hip_yaw=14, torso_yaw=24, torso_pitch=16, lunge=[0.0, 0.6], pelvis_y=-0.4,
                           feet_L=[-0.6, 0.0], feet_R=[0.55, -0.9], foot_R_lift=0.0)),
            dict(sec=0.46, phase="follow_through", ease="follow", hilt=[-0.60, 1.75, -1.15], blade=[-45, -10], roll=35, left_hand=True,
                 body=dict(hip_yaw=16, torso_yaw=28, torso_pitch=14, lunge=[0.0, 0.6], pelvis_y=-0.38)),
            dict(sec=0.60, phase="recovery", ease="recover", hilt=[-0.20, 1.80, -1.30], blade=[-10, 60], roll=-30, left_hand=True,
                 body=dict(hip_yaw=6, torso_yaw=10, torso_pitch=6, lunge=[0.0, 0.3], pelvis_y=-0.18, feet_R=[0.55, -0.4])),
            dict(sec=0.78, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ---- SWEEP2H_L2: two-handed rising cut, low left to high right ----------------------------------------------------
    dict(
        id="STANCE_ATK_SWEEP2H_L2", kind="attack", weapon=W, grip=TWO, mask="full", forearm_twist=True, wrist_primary=True, refit=True,
        push_cap=0.35, length=0.80, timeline=(0.20, 0.16, 0.44), chain_from=dict(spec="STANCE_ATK_SWEEP2H_L1", at=0.54),
        end_pose_from="STANCE_SWORD2H_IDLE", lag=LAG, idle=IDLE2,
        keys=[
            dict(sec=0.0, phase="inherited", hilt=[1.0, 1.0, -1.0], blade=[0, 0], roll=0),
            dict(sec=0.07, phase="cross_load", ease="follow", hilt=[-1.00, 1.30, -0.90], blade=[-55, -20], roll=205, left_hand=True,
                 body=dict(hip_yaw=34, torso_yaw=50, torso_pitch=14, lunge=[0.0, 0.6], pelvis_y=-0.4, feet_R=[0.55, -0.9],
                           foot_R_lift=0.0)),
            dict(sec=0.20, phase="strike_start", ease="accelerate", hilt=[-0.90, 1.40, -1.00], blade=[-40, -10], roll=195, left_hand=True,
                 body=dict(hip_yaw=16, torso_yaw=24, torso_pitch=10, lunge=[0.0, 0.6], pelvis_y=-0.38, feet_R=[0.55, -0.9],
                           foot_R_lift=0.0)),
            dict(sec=0.28, phase="contact", ease="strike", hilt=[0.00, 1.50, -1.30], blade=[5, 15], roll=190, left_hand=True,
                 body=dict(hip_yaw=-6, torso_yaw=-8, torso_pitch=4, lunge=[0.0, 0.6], pelvis_y=-0.35, feet_L=[-0.6, -0.1],
                           feet_R=[0.55, -0.9], foot_R_lift=0.0)),
            dict(sec=0.36, phase="contact_end", ease="follow", hilt=[0.70, 1.90, -1.00], blade=[40, 38], roll=190, left_hand=True,
                 body=dict(hip_yaw=-18, torso_yaw=-30, torso_pitch=0, lunge=[0.0, 0.5], pelvis_y=-0.3, feet_L=[-0.6, -0.1],
                           feet_R=[0.55, -0.9])),
            dict(sec=0.48, phase="follow_through", ease="follow", hilt=[0.90, 2.10, -0.80], blade=[25, 55], roll=190, left_hand=True,
                 body=dict(hip_yaw=-20, torso_yaw=-34, torso_pitch=-4, lunge=[0.0, 0.4], pelvis_y=-0.25)),
            dict(sec=0.64, phase="recovery", ease="recover", hilt=[0.41, 2.13, -1.49], blade=[36, 67], roll=160, left_hand=True,
                 body=dict(hip_yaw=-6, torso_yaw=-10, torso_pitch=3, lunge=[0.0, 0.2], pelvis_y=-0.1, feet_R=[0.55, -0.3])),
            dict(sec=0.80, ref="idle", phase="rest", ease="recover"),
        ],
    ),

    # ---- SWEEP2H_H1: wide horizontal cut (Zwerchhau), right to left ----------------------------------------------------
    dict(
        id="STANCE_ATK_SWEEP2H_H1", kind="attack", weapon=W, grip=TWO, mask="full", start_pose_from="STANCE_SWORD2H_IDLE",
        forearm_twist=True, wrist_primary=True, refit=True, push_cap=0.35, length=1.02, timeline=(0.34, 0.20, 0.48),
        end_pose_from="STANCE_SWORD2H_IDLE", lag=LAG, idle=IDLE2,
        keys=[
            dict(sec=0.0, ref="idle", phase="rest"),
            dict(sec=0.16, phase="load", ease="follow", hilt=[1.00, 1.50, -0.50], blade=[120, 5], roll=20, left_hand=True,
                 body=dict(hip_yaw=-34, torso_yaw=-48, torso_pitch=2, lunge=[0.0, -0.15], pelvis_y=-0.2,
                           feet_L=[-0.55, 0.1], feet_R=[0.6, 0.05], foot_R_lift=0.0)),
            dict(sec=0.30, phase="apex", ease="anticipate", hilt=[1.20, 1.50, -0.40], blade=[135, 0], roll=20, left_hand=True,
                 body=dict(hip_yaw=-46, torso_yaw=-66, torso_pitch=2, lunge=[0.0, -0.2], pelvis_y=-0.25,
                           feet_L=[-0.55, 0.15], feet_R=[0.6, 0.1], foot_R_lift=0.0)),
            dict(sec=0.34, phase="strike_start", ease="accelerate", hilt=[1.00, 1.50, -0.60], blade=[95, 0], roll=20, left_hand=True,
                 body=dict(hip_yaw=-24, torso_yaw=-36, torso_pitch=4, lunge=[0.0, 0.05], pelvis_y=-0.28,
                           feet_L=[-0.6, 0.1], feet_R=[0.6, -0.3], foot_R_lift=0.0)),
            dict(sec=0.44, phase="contact", ease="strike", hilt=[0.00, 1.50, -1.30], blade=[0, 0], roll=20, left_hand=True,
                 body=dict(hip_yaw=0, torso_yaw=0, torso_pitch=6, lunge=[0.0, 0.4], pelvis_y=-0.32,
                           feet_L=[-0.6, 0.0], feet_R=[0.6, -0.7], foot_R_lift=0.0)),
            dict(sec=0.54, phase="contact_end", ease="follow", hilt=[-1.10, 1.50, -0.65], blade=[-80, 0], roll=20, left_hand=True,
                 body=dict(hip_yaw=40, torso_yaw=60, torso_pitch=8, lunge=[0.0, 0.55], pelvis_y=-0.35,
                           feet_L=[-0.6, -0.1], feet_R=[0.6, -0.8], foot_R_lift=0.0)),
            dict(sec=0.68, phase="follow_through", ease="follow", hilt=[-1.20, 1.40, -0.50], blade=[-100, -5], roll=20, left_hand=True,
                 body=dict(hip_yaw=48, torso_yaw=70, torso_pitch=8, lunge=[0.0, 0.55], pelvis_y=-0.32)),
            dict(sec=0.84, phase="recovery", ease="recover", hilt=[0.00, 1.80, -1.25], blade=[-10, 60], roll=150, left_hand=True,
                 body=dict(hip_yaw=16, torso_yaw=24, torso_pitch=4, lunge=[0.0, 0.25], pelvis_y=-0.12, feet_R=[0.6, -0.3])),
            dict(sec=1.02, ref="idle", phase="rest", ease="recover"),
        ],
    ),
]


def _free_roll(spec):
    """The edge roll may turn (the solver refit) outside the Active window to keep the wrist and the arm twist inside
    their limits (the wind-up and the recovery have no edge to keep); inside Active it stays within 35 degrees of the
    authored edge-leading roll. A chained attack keeps its first 0.05 s exactly (it starts on the previous pose)."""
    s, a, r = spec["timeline"]
    start = 0.06 if spec.get("chain_from") else 0.03
    return [(start, s, 120), (s, s + a, 35), (s + a, s + a + r - 0.1, 120)]


for _spec in SPECS:
    if _spec["grip"] == TWO:  # the refit only knows the right arm; the left hand needs the fitted keys as they are
        _spec["refit"] = False
        _spec["push_cap"] = 0.12
    if "timeline" in _spec and _spec["grip"] == ONE:
        _spec["refit_roll"] = _free_roll(_spec)
