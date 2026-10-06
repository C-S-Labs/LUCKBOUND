"""WORKED EXAMPLE 1: one-hand sword diagonal down-cut (the shape of SWEEP_L3: S 0.20, A 0.18, R 0.40).

The hilt rises over the right shoulder with the tip behind the head (wind-up), the hips lead, then a diagonal cut
from high right (Active starts at azimuth +55) to low left in front (Active ends at -35), a follow-through and a
recovery to the stance idle. The weapon trails the body: hips lead the torso, the torso leads the hand, the hand
leads the blade (lag block). A demonstration of the pipeline, not final content.

Character space: x right, y up, z BACK (forward is -z), origin = the pelvis (Root joint), studs.
"""

SPEC = dict(
    id="DEMO_SWORD_CUT",
    kind="attack",
    weapon="FIXTURE_SWEEP",
    grip="ONE",
    mask="full",
    length=0.78,
    timeline=(0.20, 0.18, 0.40),  # S, A, R: the Active window is 0.20 .. 0.38 s
    # Seconds each chain level trails the first: the weapon (last link) is on the keyed timeline.
    lag=dict(hip=0.0, torso=0.03, arm=0.05, hilt=0.07, weapon=0.09),
    idle=dict(
        hilt=[1.15, 0.65, -0.8],
        blade=[10, 40],
        roll=90,  # edges point at the head and the feet
        body=dict(),
    ),
    keys=[
        dict(sec=0.0, ref="idle", phase="rest"),
        dict(
            sec=0.06,
            phase="raise",
            ease="anticipate",
            hilt=[1.2, 1.9, -0.45],
            blade=[75, 62],  # up and out to the right, clear of the head
            roll=150,  # the R15 grip holds the blade out of the thumb side: this roll keeps the wrist straightest
            body=dict(hip_yaw=-8, torso_yaw=-10, torso_pitch=-2, lunge=[0, -0.05], pelvis_y=-0.16),
            left_free=[25, 0, 18, 40],
        ),
        dict(
            sec=0.11,
            phase="anticipation",
            ease="anticipate",
            hilt=[0.95, 2.55, 0.35],
            blade=[-0.2, 0.32, 0.92],  # back, slightly left of the head, slightly up: the tip is behind the head
            roll=150,
            body=dict(hip_yaw=-20, torso_yaw=-26, torso_pitch=-6, lunge=[0, -0.1], pelvis_y=-0.2,
                      feet_L=[-0.55, 0.05], foot_L_lift=0.1, feet_R=[0.55, 0.1]),
            left_free=[40, 0, 22, 55],
        ),
        dict(
            sec=0.20,
            phase="strike_start",
            ease="accelerate",
            hilt=[1.1, 2.2, -1.16],
            blade=[58, 32],
            edge="lead",
            body=dict(hip_yaw=-4, torso_yaw=-8, torso_pitch=2, lunge=[0, 0.2], pelvis_y=-0.3,
                      feet_L=[-0.6, -0.5], foot_L_lift=0.1, feet_R=[0.55, 0.2]),
            left_free=[10, 0, 20, 40],
        ),
        dict(
            sec=0.29,
            phase="strike",
            ease="accelerate",
            hilt=[0.5, 1.04, -2.6],
            blade=[5, -5],
            edge="lead",
            body=dict(hip_yaw=12, torso_yaw=22, torso_pitch=10, lunge=[0, 0.5], pelvis_y=-0.4,
                      feet_L=[-0.6, -0.85], foot_L_lift=0.0, feet_R=[0.55, 0.15]),
            left_free=[-25, 0, 25, 30],
        ),
        dict(
            sec=0.38,
            phase="contact_end",
            ease="follow",
            hilt=[-0.43, 0.6, -2.7],
            blade=[-48, -20],
            edge="lead",
            body=dict(hip_yaw=22, torso_yaw=38, torso_pitch=14, lunge=[0, 0.6], pelvis_y=-0.42,
                      feet_L=[-0.6, -0.9], feet_R=[0.55, 0.15]),
        ),
        dict(
            sec=0.46,
            phase="follow_through",
            ease="follow",
            hilt=[-0.67, 0.66, -2.7],
            blade=[-80, -25],
            edge="lead",
            body=dict(hip_yaw=28, torso_yaw=44, torso_pitch=12, lunge=[0, 0.62], pelvis_y=-0.42),
            left_free=[-10, 0, 20, 35],
        ),
        dict(
            sec=0.62,
            phase="recovery",
            ease="recover",
            hilt=[0.9, 0.6, -1.2],
            blade=[-10, 30],
            roll=90,
            body=dict(hip_yaw=10, torso_yaw=16, torso_pitch=4, lunge=[0, 0.3], pelvis_y=-0.25,
                      feet_L=[-0.55, -0.4], feet_R=[0.55, 0.15]),
            left_free=[10, 0, 12, 25],
        ),
        dict(sec=0.78, ref="idle", phase="rest", ease="recover"),
    ],
)

