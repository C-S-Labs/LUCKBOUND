"""The R15 body model: ONE source of truth for the motion solver, the clip checker and the preview.

CHARACTER SPACE (same axes as the animation generator's root space): x = the character's RIGHT, y up,
z BACK (forward is -z), origin = the rest position of the Root joint (the LowerTorso joint, which is the
bottom of the LowerTorso). The HumanoidRootPart stays put during a clip; a LowerTorso pose translation
moves the whole body relative to it.

JOINT OFFSETS are exact, read (read-only) from a live R15 rig in Studio on 2026-10-06 (Motor6D C0/C1 are
the RigAttachments; a child's joint sits at parentAttachment, its part centre at jointPoint - childAttachment):

    LowerTorso   Root joint = origin; part centre 0.2 above it (size 2 x 0.4 x 1)
    UpperTorso   Waist joint (0, 0.4, 0) in LowerTorso; part centre 0.8 above it (size 2 x 1.6 x 1)
    Head         Neck (0, 1.6, 0) in UpperTorso; centre 0.5 above it
    Shoulders    (+-1.0, 1.363, 0) in UpperTorso (right = +x); the upper arm part hangs 0.5 OUTBOARD of
                 the joint (centre (+-0.5, -0.394) from it)
    Elbow        (+-0.5, -0.728) from the shoulder joint; forearm centre 0.259 below the elbow
    Wrist        0.760 below the elbow; hand centre 0.125 below the wrist (hand size 1 x 0.3 x 1)
    Hips         (+-0.5, 0, 0) in LowerTorso; thigh centre 0.421 below the hip
    Knee         0.822 below the hip; shin centre 0.379 below the knee
    Ankle        0.926 below the knee; foot centre 0.102 below the ankle (foot size 1 x 0.3 x 1)
    Floor        2.0 below the origin (leg straight: 0.822 + 0.926 + 0.252 = 2.0; HipHeight 2).

RightGripAttachment is the documented (0, -0.158, 0) in the hand part (the live rig reads -0.15), so the
grip point is 0.283 below the wrist joint.

AGAINST THE GENERATOR'S OLD APPROXIMATIONS (tools/gen_player_anims.py JOINTS): the old arm was 1.1 + 1.0 studs
(real 0.728 + 0.76: the real arm reaches 1.57 straight and cannot straighten fully: the elbow sits 0.5 outboard), the waist 0.5 up (real 0.4), shoulders 1.3
above the waist (real 1.363), legs 1.25 + 1.25 + 0.2 (real 0.822 + 0.926 + 0.252), floor at -2.8 (real
-2.0). Those old numbers are kept for the old callers; BODY_LEGACY reproduces them for the equivalence test.

COLLISION PRIMITIVES are deliberately a little tighter than the part boxes (R15 meshes are rounded):
torso and pelvis boxes, a head sphere, capsules for thighs, shins, upper arms and forearms.
"""

from __future__ import annotations

import math

import numpy as np

FLOOR_Y = -2.0
STAND_ANKLE_Y = -1.748
UPPER_ARM = 0.728
FOREARM = 0.76
THIGH = 0.822
SHIN = 0.926
GRIP_FROM_WRIST = (0.0, -0.283, 0.0)
# The arm part hangs 0.5 outboard of its shoulder joint (UpperArm RigAttachments: shoulder (-+0.5, 0.394),
# elbow (0, -0.334)), so the elbow joint is (+-0.5, -0.728) from the shoulder joint, not straight below it.
ARM_OFFSET_X = 0.5

PARENT = {
    "LowerTorso": None,
    "UpperTorso": "LowerTorso",
    "Head": "UpperTorso",
    "RightUpperArm": "UpperTorso",
    "RightLowerArm": "RightUpperArm",
    "RightHand": "RightLowerArm",
    "LeftUpperArm": "UpperTorso",
    "LeftLowerArm": "LeftUpperArm",
    "LeftHand": "LeftLowerArm",
    "RightUpperLeg": "LowerTorso",
    "RightLowerLeg": "RightUpperLeg",
    "RightFoot": "RightLowerLeg",
    "LeftUpperLeg": "LowerTorso",
    "LeftLowerLeg": "LeftUpperLeg",
    "LeftFoot": "LeftLowerLeg",
}
ORDER = list(PARENT)  # parents before children

# Joint offset of each part from its parent's joint, in the parent's joint frame.
BODY_EXACT = {
    "offset": {
        "LowerTorso": (0.0, 0.0, 0.0),
        "UpperTorso": (0.0, 0.4, 0.0),
        "Head": (0.0, 1.6, 0.0),
        "RightUpperArm": (1.0, 1.363, 0.0),
        "LeftUpperArm": (-1.0, 1.363, 0.0),
        "RightLowerArm": (ARM_OFFSET_X, -UPPER_ARM, 0.0),
        "LeftLowerArm": (-ARM_OFFSET_X, -UPPER_ARM, 0.0),
        "RightHand": (0.0, -FOREARM, 0.0),
        "LeftHand": (0.0, -FOREARM, 0.0),
        "RightUpperLeg": (0.5, 0.0, 0.0),
        "LeftUpperLeg": (-0.5, 0.0, 0.0),
        "RightLowerLeg": (0.0, -THIGH, 0.0),
        "LeftLowerLeg": (0.0, -THIGH, 0.0),
        "RightFoot": (0.0, -SHIN, 0.0),
        "LeftFoot": (0.0, -SHIN, 0.0),
    },
    "grip_from_wrist": GRIP_FROM_WRIST,
}


def _legacy():
    import gen_player_anims as gen

    off = {p: tuple(float(v) for v in gen.JOINTS[p]) for p in ORDER}
    return {"offset": off, "grip_from_wrist": (0.0, -0.36, 0.0)}


class _Lazy(dict):
    """BODY_LEGACY is built on first use (it imports the generator)."""

    def _load(self):
        if not self:
            self.update(_legacy())

    def __getitem__(self, k):
        self._load()
        return dict.__getitem__(self, k)

    def get(self, k, d=None):
        self._load()
        return dict.get(self, k, d)


BODY_LEGACY = _Lazy()

# Part boxes for drawing: part -> (size, centre in the part's own JOINT frame).
PART_BOX = {
    "LowerTorso": ((2.0, 0.4, 1.0), (0.0, 0.2, 0.0)),
    "UpperTorso": ((2.0, 1.6, 1.0), (0.0, 0.8, 0.0)),
    "Head": ((1.0, 1.0, 1.0), (0.0, 0.5, 0.0)),
    "RightUpperArm": ((1.0, 1.169, 1.0), (ARM_OFFSET_X, -0.394, 0.0)),
    "LeftUpperArm": ((1.0, 1.169, 1.0), (-ARM_OFFSET_X, -0.394, 0.0)),
    "RightLowerArm": ((1.0, 1.052, 1.0), (0.0, -0.259, 0.0)),
    "LeftLowerArm": ((1.0, 1.052, 1.0), (0.0, -0.259, 0.0)),
    "RightHand": ((1.0, 0.3, 1.0), (0.0, -0.125, 0.0)),
    "LeftHand": ((1.0, 0.3, 1.0), (0.0, -0.125, 0.0)),
    "RightUpperLeg": ((1.0, 1.217, 1.0), (0.0, -0.421, 0.0)),
    "LeftUpperLeg": ((1.0, 1.217, 1.0), (0.0, -0.421, 0.0)),
    "RightLowerLeg": ((1.0, 1.193, 1.0), (0.0, -0.379, 0.0)),
    "LeftLowerLeg": ((1.0, 1.193, 1.0), (0.0, -0.379, 0.0)),
    "RightFoot": ((1.0, 0.3, 1.0), (0.0, -0.102, 0.0)),
    "LeftFoot": ((1.0, 0.3, 1.0), (0.0, -0.102, 0.0)),
}

# Collision primitives. ("box", part, centre, half) / ("capsule", part, a, b, radius) / ("sphere", part,
# centre, radius); points in the part's joint frame. `group` names which limb a primitive belongs to so a
# check can leave out the arm that holds the weapon.
PRIMS = [
    ("torso", "box", "UpperTorso", (0.0, 0.8, 0.0), (0.9, 0.8, 0.5)),
    ("pelvis", "box", "LowerTorso", (0.0, 0.2, 0.0), (0.85, 0.2, 0.5)),
    ("head", "sphere", "Head", (0.0, 0.5, 0.0), 0.6),
    ("RightThigh", "capsule", "RightUpperLeg", (0, 0, 0), (0, -THIGH, 0), 0.42),
    ("LeftThigh", "capsule", "LeftUpperLeg", (0, 0, 0), (0, -THIGH, 0), 0.42),
    ("RightShin", "capsule", "RightLowerLeg", (0, 0, 0), (0, -SHIN, 0), 0.36),
    ("LeftShin", "capsule", "LeftLowerLeg", (0, 0, 0), (0, -SHIN, 0), 0.36),
    ("RightUpperArm", "capsule", "RightUpperArm", (ARM_OFFSET_X, 0, 0), (ARM_OFFSET_X, -UPPER_ARM, 0), 0.4),
    ("LeftUpperArm", "capsule", "LeftUpperArm", (-ARM_OFFSET_X, 0, 0), (-ARM_OFFSET_X, -UPPER_ARM, 0), 0.4),
    ("RightForearm", "capsule", "RightLowerArm", (0, 0, 0), (0, -FOREARM, 0), 0.32),
    ("LeftForearm", "capsule", "LeftLowerArm", (0, 0, 0), (0, -FOREARM, 0), 0.32),
]


# === maths ====================================================================


def rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=float)


def ry(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=float)


def rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def euler(a, b, c):
    """Roblox CFrame.fromEulerAnglesXYZ (the generator's order): Rx * Ry * Rz, degrees."""
    return rx(a) @ ry(b) @ rz(c)


def euler_of(m, prev=None):
    """Degrees (a, b, c) with euler(a, b, c) == m. Of the two equivalent triples the one nearest `prev`
    (and unwrapped to within 180 of it) is returned: the SHORTEST signed twist, continuous in time."""
    b = math.asin(max(-1.0, min(1.0, m[0][2])))
    cb = math.cos(b)
    if abs(cb) > 1e-6:
        a = math.atan2(-m[1][2], m[2][2])
        c = math.atan2(-m[0][1], m[0][0])
    else:  # gimbal: put everything on a
        a = math.atan2(m[2][1], m[1][1])
        c = 0.0
    t1 = (math.degrees(a), math.degrees(b), math.degrees(c))
    t2 = (t1[0] + 180.0, 180.0 - t1[1], t1[2] + 180.0)
    if prev is None:
        cands = [t1, t2]
        cands = [tuple(((v + 180) % 360) - 180 for v in t) for t in cands]
        return min(cands, key=lambda t: abs(t[1]))
    best = None
    for t in (t1, t2):
        u = []
        for v, p in zip(t, prev):
            d = ((v - p + 180.0) % 360.0) - 180.0
            u.append(p + d)
        cost = sum(abs(x - p) for x, p in zip(u, prev))
        if best is None or cost < best[0]:
            best = (cost, tuple(u))
    return best[1]


def norm(v):
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def rot_between(a, b):
    """Shortest rotation matrix taking unit a to unit b."""
    a, b = norm(np.asarray(a, float)), norm(np.asarray(b, float))
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c < -1 + 1e-9:
        axis = norm(np.cross(a, [1.0, 0, 0] if abs(a[0]) < 0.9 else [0, 1.0, 0]))
        return axis_angle(axis, 180.0)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1.0 + c)


def axis_angle(axis, deg):
    axis = norm(np.asarray(axis, float))
    a = math.radians(deg)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def quat_of(m):
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s]
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = [(m[2][1] - m[1][2]) / s, 0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s]
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = [(m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s]
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = [(m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def mat_of(q):
    w, x, y, z = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def slerp(qa, qb, t):
    d = float(np.dot(qa, qb))
    if d < 0:
        qb, d = -qb, -d
    if d > 0.9995:
        q = qa + t * (qb - qa)
        return q / np.linalg.norm(q)
    th = math.acos(d)
    s = math.sin(th)
    return (math.sin((1 - t) * th) * qa + math.sin(t * th) * qb) / s


def angle_of(m):
    """Rotation angle of a rotation matrix, degrees."""
    c = (m[0][0] + m[1][1] + m[2][2] - 1.0) / 2.0
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


# === forward kinematics =======================================================


def pose_mats(values):
    """{part: (R, t)} from generator-style values {part: (rx, ry, rz[, tx, ty, tz])}."""
    out = {}
    for part, v in values.items():
        v = list(v) + [0.0] * (6 - len(v))
        out[part] = (euler(v[0], v[1], v[2]), np.array(v[3:6], float))
    return out


def fk(pose, body=BODY_EXACT):
    """Joint frames {part: (R, p)} in character space. `pose` maps part -> (R 3x3, t 3) (missing = identity).
    A part's joint frame = parent joint frame * T(offset + t) * R; the LowerTorso has no offset and its t is
    the pelvis translation (relative to the HumanoidRootPart)."""
    off = body["offset"]
    out = {}
    for part in ORDER:
        r, t = pose.get(part, (None, None))
        r = np.eye(3) if r is None else np.asarray(r, float)
        t = np.zeros(3) if t is None else np.asarray(t, float)
        o = np.array(off[part], float)
        par = PARENT[part]
        if par is None:
            out[part] = (r, o + t)
        else:
            pr, pp = out[par]
            out[part] = (pr @ r, pp + pr @ (o + t))
    return out


def fk_values(values, body=BODY_EXACT):
    return fk(pose_mats(values), body)


def local(frames, part, point):
    """A point given in a part's joint frame, in character space."""
    r, p = frames[part]
    return p + r @ np.asarray(point, float)


def part_box_world(frames, part):
    """(centre, R, size) of a part's box in character space."""
    size, centre = PART_BOX[part]
    r, p = frames[part]
    return p + r @ np.array(centre), r, np.array(size)


# === collision ================================================================


def _sd_box(pt, c, r, half):
    q = r.T @ (pt - c)
    d = np.abs(q) - half
    out = np.maximum(d, 0.0)
    dist = float(np.linalg.norm(out)) + min(max(d[0], max(d[1], d[2])), 0.0)
    # outward normal (world)
    if float(np.linalg.norm(out)) > 1e-9:
        n_local = np.sign(q) * out
    else:
        i = int(np.argmax(d))
        n_local = np.zeros(3)
        n_local[i] = 1.0 if q[i] >= 0 else -1.0
    return dist, r @ norm(n_local)


def _sd_capsule(pt, a, b, rad):
    ab = b - a
    t = float(np.clip(np.dot(pt - a, ab) / max(np.dot(ab, ab), 1e-12), 0.0, 1.0))
    c = a + t * ab
    v = pt - c
    d = float(np.linalg.norm(v))
    return d - rad, (v / d if d > 1e-9 else np.array([1.0, 0, 0]))


def primitives_world(frames):
    """[(name, kind, data...)] in character space: ('box', c, R, half) / ('capsule', a, b, rad) / ('sphere', c, rad)."""
    out = []
    for prim in PRIMS:
        name, kind, part = prim[0], prim[1], prim[2]
        r, p = frames[part]
        if kind == "box":
            out.append((name, "box", p + r @ np.array(prim[3]), r, np.array(prim[4])))
        elif kind == "sphere":
            out.append((name, "sphere", p + r @ np.array(prim[3]), prim[4]))
        else:
            out.append((name, "capsule", p + r @ np.array(prim[3], float), p + r @ np.array(prim[4], float), prim[5]))
    return out


def signed_distance(pt, prim):
    """(distance to the primitive's surface (negative inside), outward unit normal)."""
    kind = prim[1]
    if kind == "box":
        return _sd_box(pt, prim[2], prim[3], prim[4])
    if kind == "sphere":
        v = pt - prim[2]
        d = float(np.linalg.norm(v))
        return d - prim[3], (v / d if d > 1e-9 else np.array([1.0, 0, 0]))
    return _sd_capsule(pt, prim[2], prim[3], prim[4])


def clearance(points, radii, prims, skip=(), zones=()):
    """Smallest (distance - radius) from sample points to the body primitives not named in `skip`.
    `zones` = [(centre, radius)]: a point inside a zone is ignored (the hand holding the weapon).
    Returns (value, index of the point, primitive name, outward normal)."""
    best = (math.inf, -1, "", np.zeros(3))
    for i, (pt, rad) in enumerate(zip(points, radii)):
        if any(float(np.linalg.norm(pt - zc)) < zr for zc, zr in zones):
            continue
        for prim in prims:
            if prim[0] in skip:
                continue
            d, n = signed_distance(pt, prim)
            if d - rad < best[0]:
                best = (d - rad, i, prim[0], n)
    return best


def segment_points(a, b, step=0.25):
    n = max(1, int(math.ceil(float(np.linalg.norm(b - a)) / step)))
    return [a + (b - a) * (i / n) for i in range(n + 1)]
