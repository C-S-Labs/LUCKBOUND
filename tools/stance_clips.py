"""Weapon STANCE fixture clips for tools/gen_player_anims.py (build spec 7.9).

Imported by the generator; not run on its own. These are UPPER-BODY-ONLY clips
(arms and torso): the legs and root are never written, so the shared
locomotion keeps running underneath. Each clip carries a `mask` naming the
parts it drives; the exporter writes every other part at Weight 0.

Four carries over the SAME gait (fixture quality, readable silhouettes):
  ONEHAND  sword-like: relaxed low guard, free left arm
  HEAVY    greatsword-like: two-handed, blade over the shoulder, weighty
  POLEARM  spear-like: two hands on a level shaft, tip forward
  CASTER   staff-like: staff planted, left hand free

Names are the stance PreviewKeys in Content/Animations/Stances/Fixtures.luau
and the attack PreviewKeys in Content/Weapons/Fixtures.luau. The right hand is
the weapon hand. Axes (R15): +X on an upper arm swings it forward, +X on a lower
arm bends the elbow, -X on UpperTorso bends forward, +Y on UpperTorso turns left,
a right arm moves outward with +Z and a left arm with -Z.
"""

from __future__ import annotations

import math

MASK = (
    "UpperTorso",
    "RightUpperArm",
    "RightLowerArm",
    "LeftUpperArm",
    "LeftLowerArm",
)


def pose(r, l, t=(0, 0, 0)):
    """r / l = (up, yaw, out, elbow) in degrees for the right / left arm;
    t = (rx, ry, rz) for the upper torso. `out` is OUTWARD for both arms."""
    ru, ry, ro, re = r
    lu, ly, lo, le = l
    return {
        "RightUpperArm": (ru, ry, ro),
        "RightLowerArm": (re,),
        "LeftUpperArm": (lu, ly, -lo),
        "LeftLowerArm": (le,),
        "UpperTorso": tuple(t),
    }


def _add(base, **deltas):
    """A copy of `base` with per-part additive deltas (tuples)."""
    out = {k: tuple(v) for k, v in base.items()}
    for part, d in deltas.items():
        cur = list(out[part]) + [0.0] * 3
        for i, v in enumerate(d):
            cur[i] += v
        out[part] = tuple(cur[:3] if part.endswith("UpperArm") or part == "UpperTorso" else cur[:1])
    return out


def loop(base, l_swing=0.0, r_bob=0.0, twist=0.0, bob=0.0, both=0.0):
    """A seamless cycle around `base`: the free (left) arm counter-swings, the
    torso twists and bobs; `both` bobs BOTH arms together (a two-handed carry).
    Key 0 equals the last key, and equals `base` exactly."""
    keys = []
    for i in range(5):
        u = i / 4
        s = math.sin(2 * math.pi * u)
        c = math.cos(4 * math.pi * u) - 1  # 0 at the seam, dips twice a cycle
        p = _add(
            base,
            LeftUpperArm=(l_swing * s + both * c,),
            RightUpperArm=(r_bob * c + both * c,),
            UpperTorso=(bob * c, twist * s),
        )
        keys.append({"t": u, "pose": p})
    keys[-1]["pose"] = keys[0]["pose"]
    return keys


def seq(*pairs):
    """Keys from (t, pose) pairs."""
    return [{"t": t, "pose": p} for t, p in pairs]


# === the four carries =========================================================

ONE = {
    "idle": pose((28, 0, 14, 36), (10, 0, 10, 22), (-3, 4, 0)),
    "walk": pose((28, 0, 14, 36), (10, 0, 10, 22), (-3, 4, 0)),
    "run": pose((30, 0, 12, 40), (10, 0, 10, 28), (-6, 4, 0)),
    "sprint": pose((-55, 0, 12, 10), (0, 0, 10, 70), (-14, 0, 0)),
    "lockon": pose((58, -10, 10, 85), (50, 0, 28, 70), (-6, -10, 0)),
}
HEAVY = {
    # Two hands on one grip, the blade leaning up and back over the shoulder.
    "idle": pose((85, 30, -20, 30), (110, 0, -40, 30), (5, 10, 0)),
    "walk": pose((85, 30, -20, 30), (110, 0, -40, 30), (6, 10, 0)),
    "run": pose((60, 30, -40, 55), (60, 0, -40, 130), (8, 6, 0)),
    "sprint": pose((60, 0, -40, 55), (85, -30, -20, 130), (-12, 6, 0)),
    "lockon": pose((10, 30, -40, 80), (60, -30, 0, 55), (-7, -4, 0)),
}
POLE = {
    # Two hands on a shaft: level and forward, tip leading.
    "idle": pose((10, 30, -40, 30), (35, 30, 0, 30), (-4, -8, 0)),
    "walk": pose((10, 30, -40, 30), (35, 30, 0, 30), (-5, -8, 0)),
    "run": pose((10, 30, -40, 130), (60, 30, -20, 30), (-9, -6, 0)),
    "sprint": pose((60, 30, -40, 130), (85, -30, 0, 30), (-16, -4, 0)),
    "lockon": pose((10, 30, -40, 130), (85, 30, 0, 30), (-6, -14, 0)),
}
CAST = {
    # Idle / walk: one hand on the staff, the other free. Run / sprint: both hands.
    "idle": pose((12, 0, 16, 38), (6, 0, 10, 16), (0, 0, 0)),
    "walk": pose((30, -10, 12, 62), (8, 0, 10, 20), (-2, 0, 0)),
    "run": pose((35, 30, -20, 55), (60, -30, 0, 55), (-6, 0, 0)),
    "sprint": pose((35, 30, -20, 30), (35, -30, 0, 80), (-12, 0, 0)),
    "lockon": pose((78, 0, 10, 38), (74, 12, 28, 10), (-4, -8, 0)),
}


def carry_clips(prefix, bases, equip_from, equip_mid, lengths, motion):
    """The six carry clips of one stance. `motion` = per-gait loop arguments."""
    n = lengths
    clips = {
        f"STANCE_{prefix}_IDLE": (loop(bases["idle"], **motion["idle"]), n["idle"], True),
        f"STANCE_{prefix}_WALK": (loop(bases["walk"], **motion["walk"]), n["walk"], True),
        f"STANCE_{prefix}_RUN": (loop(bases["run"], **motion["run"]), n["run"], True),
        f"STANCE_{prefix}_SPRINT": (loop(bases["sprint"], **motion["sprint"]), n["sprint"], True),
        f"STANCE_{prefix}_LOCKON": (loop(bases["lockon"], **motion["lockon"]), n["lockon"], True),
        f"STANCE_{prefix}_EQUIP": (
            seq((0.0, equip_from), (0.55, equip_mid), (1.0, bases["idle"])),
            n["equip"],
            False,
        ),
    }
    return clips


CLIPS_RAW = {}
CLIPS_RAW.update(
    carry_clips(
        "ONEHAND",
        ONE,
        pose((-20, 0, 16, 20), (10, 0, 10, 22), (-2, 6, 0)),
        pose((85, 0, 10, 105), (20, 0, 14, 40), (-6, -6, 0)),
        {"idle": 1.6, "walk": 1.0, "run": 0.7, "sprint": 0.55, "lockon": 1.6, "equip": 0.5},
        {
            "idle": {"bob": 1.2, "l_swing": 2},
            "walk": {"l_swing": 22, "twist": 3, "bob": 1.5},
            "run": {"l_swing": 38, "twist": 6, "bob": 2.5, "r_bob": 4},
            "sprint": {"l_swing": 55, "twist": 8, "bob": 3, "r_bob": 3},
            "lockon": {"bob": 1.2, "l_swing": 3},
        },
    )
)
CLIPS_RAW.update(
    carry_clips(
        "HEAVY",
        HEAVY,
        pose((20, 0, 10, 30), (20, 0, 10, 30), (-8, 0, 0)),
        pose((95, -15, 8, 110), (88, 20, 10, 106), (4, 4, 0)),
        {"idle": 2.0, "walk": 1.2, "run": 0.85, "sprint": 0.65, "lockon": 2.0, "equip": 0.8},
        {
            "idle": {"bob": 2.0, "both": 2},
            "walk": {"twist": 4, "bob": 3, "both": 5},
            "run": {"twist": 5, "bob": 4, "both": 6},
            "sprint": {"twist": 4, "bob": 3, "both": 5},
            "lockon": {"bob": 1.5, "both": 2},
        },
    )
)
CLIPS_RAW.update(
    carry_clips(
        "POLEARM",
        POLE,
        pose((-10, 0, 14, 20), (-5, 0, 10, 20), (-2, 0, 0)),
        pose((60, 0, 10, 70), (66, 20, 16, 60), (-8, -10, 0)),
        {"idle": 1.8, "walk": 1.0, "run": 0.7, "sprint": 0.55, "lockon": 1.8, "equip": 0.5},
        {
            "idle": {"bob": 1.2, "both": 1.5},
            "walk": {"twist": 3, "bob": 1.5, "both": 3},
            "run": {"twist": 4, "bob": 2.5, "both": 4},
            "sprint": {"twist": 3, "bob": 2.5, "both": 3},
            "lockon": {"bob": 1.0, "both": 1.5},
        },
    )
)
CLIPS_RAW.update(
    carry_clips(
        "CASTER",
        CAST,
        pose((20, 0, 20, 30), (6, 0, 10, 16), (0, 4, 0)),
        pose((120, 0, 10, 45), (10, 0, 12, 20), (-6, 0, 0)),
        {"idle": 2.0, "walk": 1.1, "run": 0.75, "sprint": 0.6, "lockon": 2.0, "equip": 0.6},
        {
            "idle": {"bob": 1.5, "l_swing": 2},
            "walk": {"l_swing": 16, "twist": 2, "bob": 1.5},
            "run": {"twist": 4, "bob": 2.5, "both": 3},
            "sprint": {"twist": 3, "bob": 2.5, "both": 3},
            "lockon": {"bob": 1.2, "l_swing": 3},
        },
    )
)

# === attacks (one-shots; each starts and ends in its stance idle) =============

I1, IH, IP, IC = ONE["idle"], HEAVY["idle"], POLE["idle"], CAST["idle"]

CLIPS_RAW["STANCE_ATK_SWEEP_L1"] = (
    seq(
        (0.0, I1),
        (0.27, pose((72, 0, 40, 72), (30, -10, 18, 40), (-4, -42, 0))),
        (0.50, pose((80, 0, -16, 24), (14, 0, 12, 24), (-7, 50, 0))),
        (0.75, pose((46, 10, 4, 60), (10, 0, 10, 24), (-2, 18, 0))),
        (1.0, I1),
    ),
    0.6,
    False,
)
CLIPS_RAW["STANCE_ATK_SWEEP_L2"] = (
    seq(
        (0.0, I1),
        (0.22, pose((74, 0, -12, 40), (20, 0, 12, 30), (-4, 46, 0))),
        (0.44, pose((78, 0, 38, 30), (14, 0, 12, 24), (-7, -44, 0))),
        (0.72, pose((44, 0, 18, 62), (10, 0, 10, 24), (-2, -16, 0))),
        (1.0, I1),
    ),
    0.64,
    False,
)
CLIPS_RAW["STANCE_ATK_SWEEP_H1"] = (
    seq(
        (0.0, I1),
        (0.17, pose((150, 0, 12, 70), (60, -10, 20, 50), (6, -8, 0))),
        (0.33, pose((165, 0, 8, 60), (70, -10, 20, 50), (10, -4, 0))),
        (0.52, pose((72, 0, 4, 16), (30, 0, 14, 40), (-30, 8, 0))),
        (0.75, pose((42, 0, 8, 40), (20, 0, 12, 30), (-18, 6, 0))),
        (1.0, I1),
    ),
    0.84,
    False,
)
CLIPS_RAW["STANCE_ATK_HEAVY_L1"] = (
    seq(
        (0.0, IH),
        (0.20, pose((90, 0, -20, 10), (150, -30, -40, 10), (2, 0, 0))),
        (0.37, pose((60, 0, -20, 10), (120, -30, -40, 10), (10, 0, 0))),
        (0.50, pose((0, 30, -40, 40), (30, 0, -20, 10), (-42, 0, 0))),
        (0.72, pose((120, 30, -40, 40), (120, -30, -40, 130), (-34, 0, 0))),
        (1.0, IH),
    ),
    1.5,
    False,
)
CLIPS_RAW["STANCE_ATK_HEAVY_H1"] = (
    seq(
        (0.0, IH),
        (0.25, pose((90, 30, -40, 40), (90, 0, -40, 10), (4, -42, 0))),
        (0.43, pose((0, 30, -40, 40), (30, 0, -40, 10), (6, -78, 0))),
        (0.55, pose((0, 30, -40, 70), (30, 30, -40, 10), (-10, 82, 0))),
        (0.78, pose((60, -30, 0, 40), (90, 0, -40, 10), (0, 46, 0))),
        (1.0, IH),
    ),
    2.1,
    False,
)
CLIPS_RAW["STANCE_ATK_THRUST_L1"] = (
    seq(
        (0.0, IP),
        # Draw back: both hands pulled in at the hip, the shaft behind the lead hand.
        (0.27, pose((0, 30, -40, 10), (0, 30, -20, 70), (-2, -20, 0))),
        # Drive: the lead hand shoots out, the rear hand stays at the hip as the guide.
        (0.42, pose((15, 30, -40, 60), (68, -30, -20, 8), (-14, 12, 0))),
        (0.60, pose((15, 30, -40, 60), (66, -30, -20, 10), (-13, 11, 0))),
        (0.85, pose((0, 30, -40, 10), (30, 30, -20, 10), (-5, -4, 0))),
        (1.0, IP),
    ),
    0.8,
    False,
)
CLIPS_RAW["STANCE_ATK_THRUST_L2"] = (
    seq(
        (0.0, IP),
        (0.25, pose((0, 30, -40, 10), (30, -30, 0, 10), (0, -22, 0))),
        (0.40, pose((12, 30, -40, 60), (52, -30, -20, 8), (-18, 14, 0))),
        (0.58, pose((12, 30, -40, 60), (50, -30, -20, 10), (-17, 13, 0))),
        (0.85, pose((0, 30, -40, 10), (30, 30, -20, 10), (-5, -4, 0))),
        (1.0, IP),
    ),
    0.8,
    False,
)
CLIPS_RAW["STANCE_ATK_CAST_L1"] = (
    seq(
        (0.0, IC),
        (0.20, pose((100, 0, 12, 50), (14, 0, 14, 24), (-2, -4, 0))),
        (0.38, pose((86, 0, 8, 16), (62, 0, 26, 10), (-6, -10, 0))),
        (0.46, pose((80, 0, 8, 12), (66, 0, 26, 8), (-14, 0, 0))),
        (0.70, pose((60, 0, 10, 30), (40, 0, 20, 20), (-6, -4, 0))),
        (1.0, IC),
    ),
    0.93,
    False,
)
CLIPS_RAW["STANCE_ATK_CAST_H1"] = (
    seq(
        (0.0, IC),
        (0.25, pose((60, 0, -40, 10), (60, 0, -40, 100), (4, 0, 0))),
        (0.43, pose((60, 30, -40, 130), (150, 0, -40, 10), (10, 0, 0))),
        (0.50, pose((150, 30, -40, 130), (150, -30, -40, 40), (-30, 0, 0))),
        (0.75, pose((30, 0, -20, 10), (90, -30, -40, 10), (-16, 0, 0))),
        (1.0, IC),
    ),
    1.4,
    False,
)


def clips():
    """The generator's clip table entries: name -> clip dict (masked, ungrounded)."""
    out = {}
    for name, (keys, length, is_loop) in CLIPS_RAW.items():
        out[name] = {
            "keys": keys,
            "length": length,
            "loop": is_loop,
            "mask": MASK,
        }
    return out
