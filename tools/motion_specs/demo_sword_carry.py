"""WORKED EXAMPLE 2: one-hand sword RUN carry with the blade BEHIND the player, and the idle-to-run transition.

RUN: the hilt rides near the right hip, the blade trails behind and slightly down, the edges point at the head and
the feet (roll 90). The torso twists and the hilt bobs with the stride; the free left arm counter-swings. A
carry clip is UPPER-BODY ONLY (mask "carry": the legs belong to the gait), so no leg or pelvis channel exists.

IDLE_TO_RUN: from the stance idle (blade up and forward) to the run carry. The blade does NOT swing through the
body: a routing key swings it OUT to the right first, and the arm twist is solved continuously (shortest way).
A demonstration of the pipeline, not final content. Character space: x right, y up, z BACK, origin = pelvis.
"""

IDLE = dict(hilt=[1.15, 0.65, -0.8], blade=[10, 40], roll=90, body=dict())

RUN0 = dict(
    hilt=[1.25, 0.55, 0.15],
    blade=[178, -14],  # trails behind (yaw 180 = straight back), slightly down
    roll=90,
    body=dict(torso_yaw=0, torso_pitch=2),
    left_free=[10, 0, 10, 28],
)


def _k(sec, hilt_dz=0.0, hilt_dy=0.0, yaw=0.0, swing=0.0, lift=0.0):
    k = dict(RUN0)
    k["sec"] = sec
    k["hilt"] = [RUN0["hilt"][0], RUN0["hilt"][1] + hilt_dy, RUN0["hilt"][2] + hilt_dz]
    k["body"] = dict(torso_yaw=yaw, torso_pitch=2)
    k["left_free"] = [10 + swing, 0, 10, 28 + lift]
    return k


SPECS = [
    dict(
        id="DEMO_SWORD_RUN",
        kind="carry",
        weapon="FIXTURE_SWEEP",
        grip="ONE",
        mask="carry",
        length=0.7,
        loop=True,
        lag=dict(torso=0.0, arm=0.03, hilt=0.05, weapon=0.07),
        keys=[
            _k(0.0, 0.0, 0.0, 0, 0, 0),
            _k(0.175, 0.2, 0.07, 5, 34, 10),
            _k(0.35, 0.0, 0.0, 0, 0, 0),
            _k(0.525, 0.2, 0.07, -5, -34, 10),
            _k(0.7, 0.0, 0.0, 0, 0, 0),
        ],
    ),
    dict(
        id="DEMO_SWORD_IDLE_TO_RUN",
        kind="carry",
        weapon="FIXTURE_SWEEP",
        grip="ONE",
        mask="carry",
        length=0.5,
        end_pose_from="DEMO_SWORD_RUN",  # the last frames ease onto the run loop's first frame exactly
        idle=IDLE,
        lag=dict(torso=0.0, arm=0.02, hilt=0.03, weapon=0.04),
        keys=[
            dict(sec=0.0, ref="idle"),
            # route the blade OUT to the right and up, clear of the head and the body
            dict(sec=0.14, ease="anticipate", hilt=[1.35, 0.95, -0.35], blade=[95, 25], roll=90,
                 body=dict(torso_yaw=-6, torso_pitch=0)),
            # pass through "pointing out and back"
            dict(sec=0.3, ease="accelerate", hilt=[1.35, 0.7, -0.1], blade=[150, 0], roll=90,
                 body=dict(torso_yaw=-3, torso_pitch=2)),
            dict(sec=0.5, ease="follow", **{k: v for k, v in RUN0.items()}),
        ],
    ),
]
