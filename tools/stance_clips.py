"""Weapon STANCE fixture clips for tools/gen_player_anims.py (build spec 7.9).

Imported by the generator; not run on its own. These are UPPER-BODY-ONLY clips
(arms and torso): the legs and root are never written, so the shared
locomotion keeps running underneath. Each clip carries a `mask` naming the
parts it drives; the exporter writes every other part at Weight 0.

Six carries over the SAME gait (fixture quality, readable silhouettes):
  ONEHAND    sword, one hand: the arm hangs relaxed at the side, blade up and forward
  SWORD2H    the same sword, two hands on the hilt
  HEAVY      greatsword: two-handed, blade over the shoulder, weighty
  POLEARM    spear: hip carry, tip up and forward; two-handed when running
  CASTER     staff: planted upright beside the body; two-handed cradle running
  CASTMELEE  the same staff as a two-handed quarterstaff

THE POSES ARE FITTED, NOT TYPED: tools/stance_specs.py states what each key must
achieve (weapon direction, tip or orb position, hand position, floor clearance) and
tools/stance_fit.py solves the arm angles with the REAL grip transform
(tools/grip_fk.py) into tools/stance_poses.py. This file only assembles clips.

Names are the stance PreviewKeys in Content/Animations/Stances/Fixtures.luau
and the attack PreviewKeys in Content/Weapons/Fixtures.luau. The right hand is
the weapon hand. Axes (R15): +X on an upper arm swings it forward, +X on a lower
arm bends the elbow, -X on UpperTorso bends forward, +Y on UpperTorso turns left,
a right arm moves outward with +Z and a left arm with -Z.
"""

from __future__ import annotations

import math

from grip_table import check_clip_names, check_table
from stance_poses import POSES
from stance_specs import ATTACK_DEFS, CARRY_ALIAS, phase_times, pose

MASK = (
    "UpperTorso",
    "RightUpperArm",
    "RightLowerArm",
    "LeftUpperArm",
    "LeftLowerArm",
)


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


# === carries ==================================================================


def base(stance, gait):
    """The (right, left, torso) pose of a stance's gait, as a clip pose dict."""
    gait = CARRY_ALIAS.get((stance, gait), gait)
    r, l, t = POSES[f"{stance}.{gait}"]
    return pose(r, l, t)


def carry_clips(prefix, lengths, motion):
    """The six carry clips of one stance. `motion` = per-gait loop arguments."""
    n = lengths
    b = {g: base(prefix, g) for g in ("idle", "walk", "run", "sprint", "lockon")}
    equip_from, equip_mid = base(prefix, "equip_from"), base(prefix, "equip_mid")
    return {
        f"STANCE_{prefix}_IDLE": (loop(b["idle"], **motion["idle"]), n["idle"], True),
        f"STANCE_{prefix}_WALK": (loop(b["walk"], **motion["walk"]), n["walk"], True),
        f"STANCE_{prefix}_RUN": (loop(b["run"], **motion["run"]), n["run"], True),
        f"STANCE_{prefix}_SPRINT": (loop(b["sprint"], **motion["sprint"]), n["sprint"], True),
        f"STANCE_{prefix}_LOCKON": (loop(b["lockon"], **motion["lockon"]), n["lockon"], True),
        # An equip starts from a floor-safe pose and ends exactly on the stance idle.
        f"STANCE_{prefix}_EQUIP": (
            seq((0.0, equip_from), (0.55, equip_mid), (1.0, b["idle"])),
            n["equip"],
            False,
        ),
    }


SPEEDS = {"idle": 1.6, "walk": 1.0, "run": 0.7, "sprint": 0.55, "lockon": 1.6, "equip": 0.5}
HEAVY_SPEEDS = {"idle": 2.0, "walk": 1.2, "run": 0.85, "sprint": 0.65, "lockon": 2.0, "equip": 0.8}

CARRIES = {
    "ONEHAND": (
        SPEEDS,
        {
            "idle": {"bob": 1.2, "l_swing": 2},
            "walk": {"l_swing": 22, "twist": 3, "bob": 1.5},
            "run": {"l_swing": 38, "twist": 6, "bob": 2.5},
            "sprint": {"l_swing": 55, "twist": 8, "bob": 3},
            "lockon": {"bob": 1.2, "l_swing": 3},
        },
    ),
    "SWORD2H": (
        {"idle": 1.8, "walk": 1.0, "run": 0.7, "sprint": 0.55, "lockon": 1.8, "equip": 0.6},
        {
            "idle": {"bob": 1.2, "both": 1.0},
            "walk": {"twist": 3, "bob": 1.5, "both": 2},
            "run": {"twist": 4, "bob": 2.5, "both": 3},
            "sprint": {"twist": 3, "bob": 2.5, "both": 2},
            "lockon": {"bob": 1.0, "both": 1.0},
        },
    ),
    "HEAVY": (
        HEAVY_SPEEDS,
        {
            "idle": {"bob": 2.0, "both": 1.5},
            "walk": {"twist": 4, "bob": 3, "both": 3},
            "run": {"twist": 5, "bob": 4, "both": 3},
            "sprint": {"twist": 4, "bob": 3, "both": 3},
            "lockon": {"bob": 1.5, "both": 1.5},
        },
    ),
    "POLEARM": (
        {"idle": 1.8, "walk": 1.0, "run": 0.7, "sprint": 0.55, "lockon": 1.8, "equip": 0.5},
        {
            "idle": {"bob": 1.2, "l_swing": 2},
            "walk": {"twist": 3, "bob": 1.5, "l_swing": 8},
            "run": {"twist": 4, "bob": 2.5, "both": 2},
            "sprint": {"twist": 3, "bob": 2.5, "both": 2},
            "lockon": {"bob": 1.0, "both": 1.0},
        },
    ),
    "CASTER": (
        {"idle": 2.0, "walk": 1.1, "run": 0.75, "sprint": 0.6, "lockon": 2.0, "equip": 0.6},
        {
            "idle": {"bob": 1.5, "l_swing": 2},
            "walk": {"l_swing": 16, "twist": 2, "bob": 1.5},
            "run": {"twist": 4, "bob": 2.5, "both": 2},
            "sprint": {"twist": 3, "bob": 2.5, "both": 2},
            "lockon": {"bob": 1.2, "both": 1.0},
        },
    ),
    "CASTMELEE": (
        {"idle": 1.8, "walk": 1.1, "run": 0.75, "sprint": 0.6, "lockon": 1.8, "equip": 0.6},
        {
            "idle": {"bob": 1.2, "both": 1.0},
            "walk": {"twist": 3, "bob": 1.5, "both": 2},
            "run": {"twist": 4, "bob": 2.5, "both": 2},
            "sprint": {"twist": 3, "bob": 2.5, "both": 2},
            "lockon": {"bob": 1.0, "both": 1.0},
        },
    ),
}

CLIPS_RAW = {}
for _prefix, (_lengths, _motion) in CARRIES.items():
    CLIPS_RAW.update(carry_clips(_prefix, _lengths, _motion))

# === attacks (one-shots; each starts and ends in its stance idle) =============
# Keys sit at the Timeline's moments (stance_specs.phase_times); the clip is exactly
# as long as the Timeline, so the Active window lands on the strike keys.

for _aid, (_stance, (_S, _A, _R), _two, _left, _phases) in ATTACK_DEFS.items():
    _idle = base(_stance, "idle")
    _times = phase_times(_S, _A, _R)
    _keys = [(0.0, _idle)]
    for _phase, _spec in _phases:
        r, l, t = POSES[f"{_aid}.{_phase}"]
        _keys.append((round(_times[_phase], 4), pose(r, l, t)))
    _keys.append((1.0, _idle))
    CLIPS_RAW[f"STANCE_ATK_{_aid}"] = (seq(*_keys), round(_S + _A + _R, 3), False)


def clips(overridden=frozenset()):
    """The generator's clip table entries: name -> clip dict (masked, ungrounded).

    `overridden` = clip names a tools/motion_specs spec now solves: they are not produced here (the old
    fit is retired clip by clip as the weapons are re-authored) and are exempt from the old drift checks;
    the generator checks the union of old and solved names against the game data's PreviewKeys."""
    remaining = {k: v for k, v in ATTACK_DEFS.items() if f"STANCE_ATK_{k}" not in overridden}
    check_table(remaining)  # the grip numbers the fits used must still equal the game data
    out = {}
    for name, (keys, length, is_loop) in CLIPS_RAW.items():
        if name in overridden:
            continue
        out[name] = {
            "keys": keys,
            "length": length,
            "loop": is_loop,
            "mask": MASK,
        }
    return out
