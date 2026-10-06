"""Real grip forward kinematics for the weapon stance clips (build spec 7.9).

The game welds a weapon's root part W to the right hand as

    W = A * R * T(-g)

A = hand * RightGripAttachment (hand-local (0,-0.158,0), rotation (-90,0,0): the
attachment's +Y is the hand's -Z (the THUMB side), +Z the hand's +Y (toward the
elbow), X the hand's X), R = CFrame.Angles(Grip.Rotation), g = Grip.Offset (the
weapon-local point that sits in the fist). This module computes that transform
from a pose of tools/stance_clips.py, in the generator's root space (x right,
y up, z BACK; forward is -z), so clips are fitted and drawn from the true grip
rather than a rule of thumb.

GRIPS below MUST equal the Grip data in src/shared/Content/Weapons/Fixtures.luau;
`check_table()` parses that file and fails on any drift (the generator calls it).
"""

from __future__ import annotations

import math

import gen_player_anims as gen

ROOT = gen.ROOT

# Floor in the generator frame (pelvis = 0): about 2.8 studs below the pelvis.
FLOOR = -2.8
MIN_CLEAR = 0.1

# Hand part centre sits ~0.2 below the wrist joint; the attachment 0.158 lower.
HAND_TO_GRIP = (0.0, -0.36, 0.0)
# Rows: columns are the attachment's X, Y, Z axes in hand coordinates.
RA = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]

from grip_table import GRIPS, STANCE_GRIP, check_table  # noqa: E402,F401


def grip_for(prefix):
    return GRIPS[STANCE_GRIP[prefix]]


# === the body ================================================================


def _full(values):
    return {p: tuple(list(values.get(p, ())) + [0.0] * (3 - len(values.get(p, ())))) for p in gen.PARTS}


def chain(pose, side):
    """(wrist position, hand rotation) of one side, in root space, for a
    stance pose dict (stance_clips.pose output)."""
    ident = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    ut = pose.get("UpperTorso", (0, 0, 0))
    ut = tuple(list(ut) + [0.0] * (3 - len(ut)))
    r_ut = gen.euler_xyz(*ut)
    p_ut = [0.0, 0.5, 0.0]
    sh = gen.JOINTS[f"{side}UpperArm"]
    p_sh = [p_ut[i] + v for i, v in enumerate(gen.matvec(r_ut, sh))]
    ua = pose[f"{side}UpperArm"]
    r_ua = gen.matmul(r_ut, gen.euler_xyz(*ua))
    p_el = [p_sh[i] + v for i, v in enumerate(gen.matvec(r_ua, gen.JOINTS[f"{side}LowerArm"]))]
    la = pose[f"{side}LowerArm"]
    r_la = gen.matmul(r_ua, gen.euler_xyz(la[0], 0, 0))
    p_wr = [p_el[i] + v for i, v in enumerate(gen.matvec(r_la, gen.JOINTS[f"{side}Hand"]))]
    return p_wr, r_la, p_el, p_sh


def palm(pose, side):
    """The grip point of a hand (right: where the attachment is)."""
    wr, rot, _, _ = chain(pose, side)
    d = gen.matvec(rot, HAND_TO_GRIP)
    return [wr[i] + d[i] for i in range(3)], rot


def weapon_frame(pose, grip):
    """(origin of the weapon-local point g... no: the transform) as (rot, pos) so
    that a weapon-local point p is at pos + rot * p (root space)."""
    gp, rh = palm(pose, "Right")
    r = gen.euler_xyz(*grip["rot"])
    rot = gen.matmul(gen.matmul(rh, RA), r)
    g = grip["g"]
    off = gen.matvec(rot, g)
    return rot, [gp[i] - off[i] for i in range(3)]


def wpoint(frame, y):
    rot, pos = frame
    v = gen.matvec(rot, (0.0, y, 0.0))
    return [pos[i] + v[i] for i in range(3)]


def axis(frame):
    return gen.matvec(frame[0], (0.0, 1.0, 0.0))


def tip_butt(pose, grip):
    f = weapon_frame(pose, grip)
    return wpoint(f, grip["hi"]), wpoint(f, grip["lo"]), f


def left_gap(pose, grip):
    """Distance from the left palm to the weapon's axis point it should hold,
    and the right-left grip separation."""
    f = weapon_frame(pose, grip)
    lp, _ = palm(pose, "Left")
    target = wpoint(f, grip["left"])
    return math.dist(lp, target), f


def azimuth(p):
    """Degrees from forward (-z), positive toward the character's RIGHT (+x)."""
    return math.degrees(math.atan2(p[0], -p[2]))


def dir_from(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p))


def to_values(pose):
    """A stance pose dict as full per-part values (for lowest-point checks)."""
    return {p: tuple(list(pose.get(p, (0, 0, 0))) + [0.0] * (6 - len(pose.get(p, (0, 0, 0))))) for p in gen.PARTS}


def lowest_weapon(pose, grip):
    tip, butt, _ = tip_butt(pose, grip)
    return min(tip[1], butt[1])
