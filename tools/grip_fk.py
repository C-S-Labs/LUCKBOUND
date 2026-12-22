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


# === exact-body forward kinematics (tools/r15_body.py) =========================
# The functions above keep the generator's OLD approximate body (the stance fitter and its
# probes use them unchanged). Everything below uses the exact R15 rig of r15_body and returns
# numpy frames; `body=r15_body.BODY_LEGACY` reproduces the old numbers (the equivalence test).

import numpy as np  # noqa: E402

import r15_body as body_model  # noqa: E402
from grip_table import parse_models  # noqa: E402

RA_NP = np.array(RA, float)
WEAPON_SAMPLE_STEP = 0.25
BLOCK_RADIUS_CAP = 0.3  # a blade, guard or head counts as at most this thick for clearance


def hand_frames(frames, side):
    """(wrist joint frame R, wrist position) of one hand from body_model.fk frames."""
    return frames[f"{side}Hand"]


def grip_point(frames, side, body=body_model.BODY_EXACT):
    r, p = frames[f"{side}Hand"]
    return p + r @ np.array(body["grip_from_wrist"], float)


def weapon_world(frames, grip, body=body_model.BODY_EXACT):
    """W = A * R * T(-g): returns (R, p) of the weapon root part. The weapon's +Y is the blade axis,
    local X the EDGE axis (a sword's sharp sides), local Z the FLAT normal."""
    rh, _ = frames["RightHand"]
    gp = grip_point(frames, "Right", body)
    rw = rh @ RA_NP @ body_model.euler(*grip["rot"])
    return rw, gp - rw @ np.array(grip["g"], float)


def weapon_point(w, y):
    return w[1] + w[0] @ np.array([0.0, y, 0.0])


def weapon_axis_edge(w):
    """(blade axis, edge axis, flat normal) unit vectors in character space."""
    return w[0][:, 1], w[0][:, 0], w[0][:, 2]


_PROFILE_CACHE = {}


def weapon_profile(weapon_id):
    """[(y0, y1, radius)] of the weapon along its axis, for clearance."""
    if weapon_id not in _PROFILE_CACHE:
        out = []
        for p in parse_models()[weapon_id]["parts"]:
            sx, sy, sz = p["size"]
            oy = p["offset"][1]
            r = sx / 2 if p["shape"] == "Ball" else min(BLOCK_RADIUS_CAP, max(sx, sz) / 2)
            out.append((oy - sy / 2, oy + sy / 2, r))
        _PROFILE_CACHE[weapon_id] = out
    return _PROFILE_CACHE[weapon_id]


def weapon_samples(w, grip, weapon_id, step=WEAPON_SAMPLE_STEP):
    """[(point, radius)] along the whole weapon (butt to tip), character space."""
    prof = weapon_profile(weapon_id)
    lo, hi = grip["lo"], grip["hi"]
    n = max(1, int(math.ceil((hi - lo) / step)))
    pts, rads = [], []
    for i in range(n + 1):
        y = lo + (hi - lo) * i / n
        r = max([pr for (a, b, pr) in prof if a - 1e-6 <= y <= b + 1e-6] or [0.1])
        pts.append(weapon_point(w, y))
        rads.append(r)
    return pts, rads


def left_contact(frames, grip, w, body=body_model.BODY_EXACT):
    """(left palm grip point, wanted point on the weapon axis, gap) for a two-handed grip, else None."""
    if grip.get("left") is None:
        return None
    lp = grip_point(frames, "Left", body)
    want = weapon_point(w, grip["left"])
    return lp, want, float(np.linalg.norm(lp - want))


def left_axis_gap(frames, grip, w, body=body_model.BODY_EXACT):
    """Distance from the left palm grip point to the weapon axis SEGMENT (butt to tip). A sliding grip (spear, staff:
    grip["left_slide"]) holds any point of the shaft, so the gap is measured to the axis, not to one point."""
    lp = grip_point(frames, "Left", body)
    a = w[0][:, 1]
    t = float(np.clip(np.dot(lp - w[1], a), grip["lo"], grip["hi"]))
    return float(np.linalg.norm(lp - (w[1] + a * t)))


def edge_vertical_error(w):
    """Degrees between the weapon's edge axis and the vertical (0 = edges point exactly at head and feet)."""
    e = w[0][:, 0]
    return math.degrees(math.acos(min(1.0, abs(float(e[1])))))


# === body clearance (shared by the solver and the checker) =====================

HAND_ZONE = 0.35  # studs round a grip point inside which the weapon is not checked against the body
CLEARANCE_MARGIN = 0.05  # air beyond the weapon radius
FOREARM_RADIUS = 0.32


def clearance_report(frames, weapon_id, grip, two_handed, body=body_model.BODY_EXACT):
    """Weapon and forearm clearance against the body primitives, for one set of FK frames.

    Returns dict(weapon=smallest (distance - radius - margin) over the weapon samples outside the hand zones,
    worst=(primitive name, sample index, outward normal), floor=lowest weapon point minus the floor (radius
    included), forearm=smallest forearm clearance, W=the weapon frame)."""
    w = weapon_world(frames, grip, body)
    pts, rads = weapon_samples(w, grip, weapon_id)
    prims = body_model.primitives_world(frames)
    zones = [(grip_point(frames, "Right", body), HAND_ZONE)]
    skip = {"RightUpperArm", "RightForearm"}
    if two_handed:
        zones.append((grip_point(frames, "Left", body), HAND_ZONE))
        skip |= {"LeftForearm"}
    c, idx, name, normal = body_model.clearance(pts, [r + CLEARANCE_MARGIN for r in rads], prims, skip=skip, zones=zones)
    floor = min(p[1] - r for p, r in zip(pts, rads)) - body_model.FLOOR_Y
    arms = {"LeftUpperArm", "RightUpperArm", "LeftForearm", "RightForearm"}
    fa = math.inf
    for side in ("Right", "Left"):
        e, wr = frames[f"{side}LowerArm"][1], frames[f"{side}Hand"][1]
        q = body_model.segment_points(e, wr, 0.2)
        fc, _, _, _ = body_model.clearance(q, [FOREARM_RADIUS] * len(q), prims, skip=arms, zones=[(wr, 0.4)])
        fa = min(fa, fc)
    return dict(weapon=c, worst=(name, idx, normal), floor=floor, forearm=fa, W=w, points=pts)
