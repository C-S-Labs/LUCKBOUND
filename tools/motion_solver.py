"""Data-driven motion solver: weapon motion in, baked full-body R15 clip out (docs/design/combat_motion/PIPELINE.md).

    python tools/motion_solver.py tools/motion_specs/demo_sword_cut.py --out <dir>   # bake a spec to a scratch dir
    python tools/motion_solver.py --demo --out <dir>                                  # all worked examples

A SPEC describes WHAT THE WEAPON DOES (hilt position, blade direction, edge roll, in character space) and what
the body does around it (hip / torso rotation, lunge, feet). The solver bakes every frame at 30 fps:

  1. sample every channel at its own (lead-adjusted) time: Catmull-Rom for positions and body angles, slerp
     for the weapon rotation, a per-segment ease curve on the local parameter;
  2. body chain: pelvis (rotation + translation), torso, head, legs by two-bone IK to the feet;
  3. weapon: hand frame = weapon frame * grip^-1; wrist target from the grip; right arm by analytic two-bone IK
     with the elbow swung round the shoulder-wrist axis (the pole search: outward bias, continuity, wrist
     comfort, body clearance); shoulder 3 DOF (Euler with the shortest twist, continuous in time); wrist 3 DOF;
  4. left hand: contact IK on two-handed grips, blended with a relaxed free pose;
  5. CLEARANCE iteration: weapon samples must clear the body primitives by (weapon radius + grip_fk.CLEARANCE_MARGIN)
     outside a HAND_ZONE sphere around each grip point, and the floor; the weapon is pushed out along the
     body's surface normal (smoothed over time) until it does, or the reach limit stops it (reported).

Axes of the output (generator axes): +X on an upper arm swings it forward; +X on a lower arm bends the elbow;
-X on a lower leg bends the knee; right arm outward = +Z, left arm outward = -Z; UpperTorso -X bends forward,
+Y turns left.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gen_player_anims as gen  # noqa: E402
import grip_fk as gfk  # noqa: E402
import r15_body as B  # noqa: E402
from grip_table import GRIPS, parse_combo  # noqa: E402

# === thresholds / constants ===================================================
REACH = 0.98  # fraction of the straight-arm reach the solver will use
FOREARM_MARGIN = 0.05
FLOOR_MARGIN = 0.1  # the weapon stays this far above the floor
PELVIS_BUDGET = 1.0  # studs of pelvis translation inside a clip
WRIST_SWING = 50.0  # the pole search prefers solutions whose wrist bends less than about this (degrees)
WRIST_TWIST = 70.0  # ... and whose hand twists less than about this about the forearm axis
PELVIS_DROP_MAX = 0.5  # the most the pelvis sinks to keep a foot on the floor
PUSH_CAP = 0.6  # the clearance iteration never moves the hilt more than this from the authored target
CLEARANCE_PASSES = 8
PHI_STEP = 10.0  # degrees, coarse pole search (legs)
CAND_STEP = 6.0  # degrees between elbow candidates on the circle (arms)
W_TRANSITION = 8.0  # cost per stud^2 the elbow travels between frames
W_WRIST_STEP = 1.5  # cost per (30 degrees of wrist change between frames)^2
LEFT_FREE_DEFAULT = (10.0, 0.0, 10.0, 22.0)  # relaxed left arm (up, yaw, out, elbow), as stance_specs.REST_LEFT
WINDOW_K = 6.0
WRIST_FLEX_MAX = 75.0  # degrees, flexion/extension (the elbow takes axial twist)
WRIST_DEV_MAX = 35.0  # degrees, radial/ulnar deviation
FOREARM_TWIST_MAX = 80.0  # degrees, forearm pronation/supination (the LowerArm twist)
SHOULDER_TWIST_MAX = 90.0  # degrees, upper-arm axial rotation
TWIST_STEP_W = 12.0  # Viterbi cost per (25 degrees of twist change between frames)^2
JOINT_STEP_W = 8.0  # cost per (30 degrees of baked local joint motion)^2
AXIAL_STEP_MAX = 45.0  # wrapped axial step allowed between baked frames
AXIAL_STEP_W = 1000.0  # penalise paths that exceed the wrapped axial step limit
BLEND_STEP_MAX = 60.0  # transition fitting target, below the strict baked 75-degree limit
LEFT_PATH_KEEP = 4  # retain several elbow branches per shaft orientation, rather than one representative
LEFT_CONTACT_MAX = 0.15  # safe held-contact search target; failed reach remains reported

EASES = {
    "linear": lambda u: u,
    "anticipate": lambda u: u * u * (3 - 2 * u),  # slow in, slow out (the wind-up)
    "accelerate": lambda u: u**2.0,
    "strike": lambda u: u**3.0,  # still gaining speed at the key
    "follow": lambda u: 1 - (1 - u) ** 2.5,  # decelerates into the key
    "recover": lambda u: u * u * (3 - 2 * u),
}

BODY_DEFAULTS = {
    "hip_yaw": 0.0,
    "hip_pitch": 0.0,
    "hip_roll": 0.0,
    "torso_yaw": 0.0,
    "torso_pitch": 0.0,
    "torso_roll": 0.0,
    "head_yaw": 0.0,
    "lunge_x": 0.0,
    "lunge_z": 0.0,  # + forward
    "pelvis_y": -0.12,
    "foot_L_x": -0.55,
    "foot_L_z": 0.0,
    "foot_L_lift": 0.0,
    "foot_L_yaw": 8.0,
    "foot_R_x": 0.55,
    "foot_R_z": 0.0,
    "foot_R_lift": 0.0,
    "foot_R_yaw": -8.0,
    "left_w": 0.0,
    "lf0": LEFT_FREE_DEFAULT[0],
    "lf1": LEFT_FREE_DEFAULT[1],
    "lf2": LEFT_FREE_DEFAULT[2],
    "lf3": LEFT_FREE_DEFAULT[3],
    "left_u": 0.0,  # weapon-local y the LEFT hand holds; the spec's grip["left"] unless a key slides it (set in Motion._defaults)
}
SCALAR_NAMES = list(BODY_DEFAULTS)
GROUP_OF = {n: "hip" for n in SCALAR_NAMES}
for _n in ("torso_yaw", "torso_pitch", "torso_roll", "head_yaw"):
    GROUP_OF[_n] = "torso"
for _n in ("left_w", "lf0", "lf1", "lf2", "lf3", "left_u"):
    GROUP_OF[_n] = "arm"


# === weapon orientation =======================================================


def dir_from(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])


def weapon_rotation(blade, roll, edge=None, prefer=None):
    """Weapon frame matrix: Y = blade axis, X = EDGE axis, Z = flat normal. roll 0 puts the edge axis
    horizontal (to the character's right for a forward blade); +roll turns it about the blade axis, so 90
    puts the edges at the head and the feet. `blade` = (yaw, pitch) degrees or a vector."""
    a = dir_from(*blade) if len(blade) == 2 else B.norm(np.array(blade, float))
    if edge is not None:  # the edge axis along `edge` (its component across the blade); sign nearest `prefer`
        ev = np.array(edge, float)
        ev = B.norm(ev - np.dot(ev, a) * a)
        if prefer is not None and np.dot(ev, prefer) < 0:
            ev = -ev
        return np.stack([ev, a, np.cross(ev, a)], axis=1)
    ref = np.array([0.0, 1.0, 0.0]) if abs(a[1]) < 0.98 else np.array([0.0, 0.0, -1.0])
    e0 = B.norm(np.cross(a, ref))
    e = B.axis_angle(a, roll) @ e0
    z = np.cross(e, a)
    return np.stack([e, a, z], axis=1)


# === spec =====================================================================


def key_time(k, length):
    if "sec" in k:
        return k["sec"] / length
    return float(k["t"])


class Motion:
    """A spec's parametric motion: state_at(u) with per-chain-level lead and per-segment ease curves."""

    def __init__(self, spec, previous=None):
        self.spec = spec
        self.length = spec["length"]
        self.loop = bool(spec.get("loop", False))
        grip = dict(GRIPS[(spec["weapon"], spec.get("grip", "ONE"))])
        grip.update(spec.get("grip_override", {}))
        self.left_default = float(grip["left"]) if grip.get("left") is not None else 0.0
        self.keys = self._keys(spec)
        lag = spec.get("lag", {})
        top = max([lag.get(k, 0.0) for k in ("hip", "torso", "arm", "hilt", "weapon")] + [0.0])
        # The weapon (the last link of the chain) sits on the keyed timeline; each earlier link runs AHEAD of it.
        self.lead = {k: (top - lag.get(k, 0.0)) / self.length for k in ("hip", "torso", "arm", "hilt", "weapon")}
        self.prev_hint = None
        if previous is not None:  # momentum inheritance: first key = the previous attack's state at TransitionAt
            at = spec["chain_from"]["at"] / previous.length
            self.keys[0] = previous.key_of_state(previous.state_at(at))
            self.keys[0]["t"] = 0.0
            self.prev_hint = previous.state_at(max(0.0, at - spec["chain_from"].get("hint_sec", 0.05) / previous.length))

    def _keys(self, spec):
        keys = []
        idle = spec.get("idle")
        for k in spec["keys"]:
            kk = dict(k)
            if k.get("ref") == "idle":
                kk = dict(idle)
                kk.update({x: v for x, v in k.items() if x != "ref"})
                kk["_ref"] = True
            keys.append(kk)
        keys.sort(key=lambda k: key_time(k, self.length))
        out = []
        defaults = dict(BODY_DEFAULTS, left_u=self.left_default)
        carry = dict(defaults)
        for k in keys:
            body = dict(k.get("body", {}))
            if k.get("_ref"):
                carry = dict(defaults)  # a return to the idle resets the whole body
            for n in ("left_w", "lf0", "lf1", "lf2", "lf3", "left_u"):
                if n in k:
                    body[n] = k[n]
            if "left_hand" in k:
                body["left_w"] = 1.0 if k["left_hand"] else 0.0
            if "left_free" in k:
                for i, v in enumerate(k["left_free"]):
                    body[f"lf{i}"] = v
            if "lunge" in body:
                body["lunge_x"], body["lunge_z"] = body.pop("lunge")
            for foot in ("L", "R"):
                if f"feet_{foot}" in body:
                    x, z = body.pop(f"feet_{foot}")[:2]
                    body[f"foot_{foot}_x"], body[f"foot_{foot}_z"] = x, z
            carry.update(body)
            roll = k.get("roll", 0.0)
            auto_roll = roll == "auto"  # a round shaft: the roll is free, chosen by auto_rolls() to ease the wrists
            if auto_roll:
                roll = 0.0
            blade = k.get("blade", k.get("dir"))
            prefer = out[-1]["edge_axis"] if out else None
            lead = k.get("edge") == "lead"
            out.append(
                dict(
                    t=key_time(k, self.length),
                    phase=k.get("phase", ""),
                    ease=k.get("ease", "linear"),
                    hilt=np.array(k["hilt"], float),
                    q=B.quat_of(wr := weapon_rotation(blade, roll, None if lead else k.get("edge"), prefer)),
                    lead=lead,
                    auto_roll=auto_roll and not lead,
                    blade=blade,
                    edge_axis=wr[:, 0].copy(),
                    s=dict(carry),
                )
            )
        if not out or abs(out[0]["t"]) > 1e-9:
            raise ValueError(f"{spec['id']}: the first key must be at t=0")
        # edge = "lead": the cutting edge leads, i.e. the edge axis follows the blade's motion across the blade
        for i, k in enumerate(out):
            if not k["lead"]:
                continue
            a, b = out[max(i - 1, 0)], out[min(i + 1, len(out) - 1)]
            mid = lambda kk: kk["hilt"] + 3.0 * B.mat_of(kk["q"])[:, 1]  # noqa: E731
            v = mid(b) - mid(a)
            prefer = out[i - 1]["edge_axis"] if i > 0 else None
            wr = weapon_rotation(k["blade"], 0.0, v, prefer)
            k["q"], k["edge_axis"] = B.quat_of(wr), wr[:, 0].copy()
        return out

    def key_of_state(self, st):
        return dict(t=0.0, phase="chain", ease="linear", hilt=st["hilt"].copy(), q=st["q"].copy(), s=dict(st["s"]),
                    edge_axis=B.mat_of(st["q"])[:, 0].copy())

    def _time(self, u, group):
        if self.loop:
            return (u + self.lead[group]) % 1.0
        win = min(1.0, WINDOW_K * u * (1 - u))
        return min(1.0, max(0.0, u + self.lead[group] * win))

    def _channel(self, u, getter, rotation=False):
        keys = self.keys
        n = len(keys)
        times = [k["t"] for k in keys]
        if u <= times[0]:
            return getter(keys[0])
        if u >= times[-1]:
            return getter(keys[-1])
        i = max(j for j in range(n - 1) if times[j] <= u)
        local = (u - times[i]) / (times[i + 1] - times[i])
        local = EASES[keys[i + 1]["ease"]](local)
        if rotation:
            return B.slerp(getter(keys[i]), getter(keys[i + 1]), local)

        def at(j):
            if self.loop:
                return getter(keys[(j) % (n - 1)])
            return getter(keys[min(max(j, 0), n - 1)])

        p0 = at(i - 1)
        if i == 0 and self.prev_hint is not None and not self.loop:
            p0 = getter(self.prev_hint)
        p1, p2, p3 = at(i), at(i + 1), at(i + 2)
        if np.ndim(p1) == 0:
            return gen.catmull_rom(p0, p1, p2, p3, local)
        return np.array([gen.catmull_rom(p0[c], p1[c], p2[c], p3[c], local) for c in range(len(p1))])

    def state_at(self, u):
        st = {}
        st["hilt"] = self._channel(self._time(u, "hilt"), lambda k: k["hilt"])
        st["q"] = self._channel(self._time(u, "weapon"), lambda k: k["q"], rotation=True)
        s = {}
        for name in SCALAR_NAMES:
            group = GROUP_OF[name]
            s[name] = float(self._channel(self._time(u, group), lambda k, n=name: k["s"][n]))
        st["s"] = s
        return st


def wrist_ytz(r):
    """(twist, flex, dev) degrees with r == Ry(twist) * Rz(flex) * Rx(dev): the hand rotation relative to the
    forearm as a forearm twist plus the two anatomical wrist hinges (flexion/extension about Z, radial/ulnar
    deviation about X). flex in [-90, 90]."""
    f = math.degrees(math.asin(max(-1.0, min(1.0, r[1][0]))))
    d = math.degrees(math.atan2(-r[1][2], r[1][1]))
    t = math.degrees(math.atan2(-r[2][0], r[0][0]))
    return t, f, d


def shoulder_twist(r):
    """Axial (internal/external) rotation of the upper arm about its own axis, degrees, for an upper-arm rotation r
    relative to the torso (swing-twist about Y). Undefined when the arm points straight up (the swing is 180
    degrees), so it reads 0 within 25 degrees of vertical."""
    axis = r @ np.array([0.0, -1.0, 0.0])
    if axis[1] > math.cos(math.radians(25.0)):
        return 0.0
    return wrist_swing_twist(r)[1]


def wrist_swing_twist(r):
    """(swing, twist) degrees of a hand rotation relative to its forearm: twist about the forearm axis (Y),
    swing = the remaining bend."""
    q = B.quat_of(r)
    w, y = q[0], q[2]
    twist = math.degrees(2.0 * math.atan2(y, w))
    twist = ((twist + 180.0) % 360.0) - 180.0
    n = math.hypot(w, y)
    swing = math.degrees(2.0 * math.acos(min(1.0, max(0.0, n))))
    return swing, twist


# === inverse kinematics ======================================================


def two_bone(s, w, v1, l2, hinge, pole, ctx, candidates=False):
    """Analytic two-bone IK with a bone-1 vector OFFSET from the joint axis (the R15 arm).

    s = root joint position, w = target of the end joint, v1 = the first bone's vector in its own joint frame
    (arm: (+-0.5, -0.728, 0); leg: (0, -0.822, 0)), l2 = second bone length, hinge = +1 (elbow: +X bends it
    forward) or -1 (knee: -X bends it). Returns dict(R (first bone's world rotation), theta (hinge angle, deg),
    elbow, wrist, clamped) with the elbow swung round the s-w axis to minimise the pole search cost in ctx."""
    a, b = float(v1[0]), float(v1[1])
    lb = -b  # positive: how far "down" the first bone reaches
    dmax = math.sqrt(a * a + b * b + l2 * l2 + 2 * lb * l2) * REACH
    dmin = math.sqrt(max(a * a + b * b + l2 * l2 + 2 * lb * l2 * math.cos(math.radians(150)), 0.01))
    d = np.asarray(w, float) - s
    dist = float(np.linalg.norm(d))
    clamped = dist > dmax or dist < dmin
    dist_c = min(max(dist, dmin), dmax)
    dhat = d / dist if dist > 1e-9 else np.array([0.0, -1.0, 0.0])
    wrist = s + dhat * dist_c
    cos_t = (dist_c * dist_c - a * a - b * b - l2 * l2) / (2 * lb * l2)
    theta = math.degrees(math.acos(max(-1.0, min(1.0, cos_t))))
    v2 = B.rx(hinge * theta) @ np.array([0.0, -l2, 0.0])
    c_loc = np.array([a, b, 0.0]) + v2
    r0 = B.rot_between(c_loc, dhat)

    def build(phi):
        ru = B.axis_angle(dhat, phi) @ r0
        return ru, s + ru @ np.array([a, b, 0.0])

    if candidates:  # every elbow position on the circle, for the whole-clip (Viterbi) choice
        cands = []
        for i in range(int(360 / CAND_STEP)):
            phi = -180.0 + i * CAND_STEP
            ru, e = build(phi)
            cands.append((ctx(ru, e, theta, wrist, phi), phi, ru, e))
        return dict(theta=theta, wrist=wrist, clamped=clamped, dist=dist, cands=cands, dmin=dmin, dmax=dmax)
    best = None
    for phi in [-180.0 + i * PHI_STEP for i in range(int(360 / PHI_STEP))]:
        ru, e = build(phi)
        cost = ctx(ru, e, theta, wrist, phi)
        if best is None or cost < best[0]:
            best = (cost, phi, ru, e)
    centre = best[1]
    for i in range(-4, 5):
        phi = centre + i * (PHI_STEP / 4)
        ru, e = build(phi)
        cost = ctx(ru, e, theta, wrist, phi)
        if cost < best[0]:
            best = (cost, phi, ru, e)
    _, phi, ru, e = best
    return dict(R=ru, theta=theta, elbow=e, wrist=wrist, clamped=clamped, phi=phi, dist=dist)


# === the solver ===============================================================


def left_hand_rotation(rw, rhand, mirror="x"):
    """Reflect both coordinate frames, so the result remains a proper rotation.

    x/z/y name weapon reflection planes. xz is a half turn in weapon space;
    paired with a half turn in hand space it also preserves handedness.
    """
    weapon_mirrors = {
        "x": np.diag([-1.0, 1.0, 1.0]),
        "z": np.diag([1.0, 1.0, -1.0]),
        "y": np.diag([1.0, -1.0, 1.0]),
        "xz": np.diag([-1.0, 1.0, -1.0]),
    }
    if mirror not in weapon_mirrors:
        raise ValueError(f"unsupported left mirror: {mirror}")
    hand_mirror = weapon_mirrors["xz"] if mirror == "xz" else weapon_mirrors["x"]
    return rw @ (hand_mirror @ (rhand.T @ rw) @ weapon_mirrors[mirror]).T


def clearance_values(points, radii, prims, zones=()):
    """Distance-only batch equivalent of B.clearance for the bounded refit objective."""
    points = np.asarray(points, float)
    best = np.full(points.shape[:-1], math.inf)
    for prim in prims:
        if prim[1] == "box":
            q = np.abs((points - prim[2]) @ prim[3]) - prim[4]
            dist = np.linalg.norm(np.maximum(q, 0.0), axis=-1) + np.minimum(np.max(q, axis=-1), 0.0)
        elif prim[1] == "sphere":
            dist = np.linalg.norm(points - prim[2], axis=-1) - prim[3]
        else:
            ab = prim[3] - prim[2]
            t = np.clip(((points - prim[2]) * ab).sum(-1) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
            dist = np.linalg.norm(points - (prim[2] + t[..., None] * ab), axis=-1) - prim[4]
        best = np.minimum(best, dist - radii)
    for centre, radius in zones:
        best = np.where(np.linalg.norm(points - centre, axis=-1) < radius, math.inf, best)
    return best


class Solver:
    def __init__(self, spec, motion):
        self.spec = spec
        self.motion = motion
        self.weapon = spec["weapon"]
        gid = spec.get("grip", "ONE")
        self.grip = dict(GRIPS[(self.weapon, gid)])
        self.grip.update(spec.get("grip_override", {}))
        self.mask = spec.get("mask", "carry" if spec.get("kind") == "carry" else "full")
        self.full = self.mask == "full" or (isinstance(self.mask, (list, tuple)) and "LowerTorso" in self.mask)
        self.two = self.grip.get("left") is not None and spec.get("two_handed", True)
        self.rg = B.euler(*self.grip["rot"])
        # The hand rotation relative to the forearm is split into axial twist
        # (written on the LowerArm joint: pronation/supination belongs to the elbow and shoulder) and the two wrist
        # hinges (flex/extension +-WRIST_FLEX_MAX, radial/ulnar +-WRIST_DEV_MAX), which the elbow search keeps in range.
        # wrist_primary: the WRIST carries the blade rotation (up to its limits) and the arm only brings the hand along:
        # the elbow search stops preferring a straight wrist, the elbow may travel less and the wrist more between frames.
        self.wrist_primary = bool(spec.get("wrist_primary", True))
        self.wrist_limits = dict(flex=WRIST_FLEX_MAX, dev=WRIST_DEV_MAX, twist=FOREARM_TWIST_MAX, shoulder=SHOULDER_TWIST_MAX)
        self.wrist_limits.update(spec.get("wrist_limits", {}))
        self.w_trans = W_TRANSITION * (3.0 if self.wrist_primary else 1.0)
        self.w_wstep = W_WRIST_STEP * (0.1 if self.wrist_primary else 1.0)
        continuity = float(spec.get("arm_continuity", 1.0))
        self.w_trans *= continuity
        self.w_wstep *= continuity
        self.body = B.BODY_EXACT
        self.prev = {}
        self.left_psi = None
        self.report = dict(reach_clamped=0, left_gap_max=0.0, wrist_max=0.0, clearance_min=math.inf, floor_min=math.inf,
                           pelvis_max=0.0, clamped_frames=[])

    # ---- body ----
    def body_pose(self, s):
        full = self.full
        fwd = s["lunge_z"]
        pose = {}
        py = s["pelvis_y"] if full else 0.0
        px = s["lunge_x"] if full else 0.0
        pz = -fwd if full else 0.0
        mag = math.hypot(px, pz)
        if mag > PELVIS_BUDGET:
            px, pz = px * PELVIS_BUDGET / mag, pz * PELVIS_BUDGET / mag
        pose["LowerTorso"] = (B.euler(-s["hip_pitch"], s["hip_yaw"], s["hip_roll"]) if full else np.eye(3), np.array([px, py, pz]))
        pose["UpperTorso"] = (B.euler(-s["torso_pitch"], s["torso_yaw"], s["torso_roll"]), np.zeros(3))
        if full:
            hy = -0.6 * (s["hip_yaw"] + s["torso_yaw"]) + s["head_yaw"]
            hp = 0.5 * (s["hip_pitch"] + s["torso_pitch"])
            pose["Head"] = (B.euler(hp, hy, 0.0), np.zeros(3))
        return pose

    def solve_legs(self, s, pose):
        """Legs by IK to the feet; lowers the pelvis (inside the travel budget) when a foot cannot reach."""
        if not self.full:
            return
        for _ in range(4):
            frames = B.fk(pose, self.body)
            worst = 0.0
            for side in ("L", "R"):
                name = "Left" if side == "L" else "Right"
                tgt = self._foot_target(s, side)
                hip = frames[f"{name}UpperLeg"][1]
                dist = float(np.linalg.norm(tgt - hip))
                worst = max(worst, dist - (B.THIGH + B.SHIN) * REACH)
            if worst <= 1e-4:
                break
            t = pose["LowerTorso"][1].copy()
            t[1] = max(t[1] - worst - 0.01, -PELVIS_DROP_MAX)
            pose["LowerTorso"] = (pose["LowerTorso"][0], t)
        frames = B.fk(pose, self.body)
        for side in ("L", "R"):
            name = "Left" if side == "L" else "Right"
            tgt = self._foot_target(s, side)
            hip = frames[f"{name}UpperLeg"][1]
            res = two_bone(hip, tgt, np.array([0.0, -B.THIGH, 0.0]), B.SHIN, -1, None,
                           self._leg_ctx(frames, name, s))
            r_ul = frames["LowerTorso"][0].T @ res["R"]
            pose[f"{name}UpperLeg"] = (r_ul, np.zeros(3))
            pose[f"{name}LowerLeg"] = (B.rx(-res["theta"]), np.zeros(3))
            r_ll = res["R"] @ B.rx(-res["theta"])
            lift = s[f"foot_{side}_lift"]
            yaw = s[f"foot_{side}_yaw"]
            pitch = -min(35.0, lift * 70.0)
            r_foot = B.ry(yaw) @ B.rx(pitch)
            pose[f"{name}Foot"] = (r_ll.T @ r_foot, np.zeros(3))

    def _foot_target(self, s, side):
        return np.array([s[f"foot_{side}_x"], B.STAND_ANKLE_Y + s[f"foot_{side}_lift"], s[f"foot_{side}_z"]])

    @staticmethod
    def _leg_ctx(frames, name, s):
        fwd = frames["LowerTorso"][0] @ np.array([0.0, 0.0, -1.0])

        def ctx(ru, knee, theta, wrist, phi):
            # the knee points forward (and slightly out): minimise the angle to forward
            v = knee - frames[f"{name}UpperLeg"][1]
            v = v - np.dot(v, B.norm(wrist - frames[f"{name}UpperLeg"][1])) * B.norm(wrist - frames[f"{name}UpperLeg"][1])
            pole = fwd + np.array([0.15 if name == "Right" else -0.15, 0.0, 0.0])
            return 1.0 - float(np.dot(B.norm(v), B.norm(pole)))

        return ctx

    # ---- arms ----
    def _arm_ctx(self, frames, side, hand_world, prims):
        sg = 1.0 if side == "Right" else -1.0
        ut = frames["UpperTorso"][0]
        p0 = ut @ np.array([sg * 1.0, -0.55, 0.35])
        shoulder = frames[f"{side}UpperArm"][1]
        wp = self.wrist_primary
        limits = self.wrist_limits
        wlw = float(self.spec.get("wrist_limit_weight", 25.0))
        aw = float(self.spec.get("arm_clear_weight", 1.0))  # optional: scale the forearm / upper-arm clearance cost
        skip = {f"{side}UpperArm", f"{side}Forearm", f"{'Left' if side == 'Right' else 'Right'}UpperArm",
                f"{'Left' if side == 'Right' else 'Right'}Forearm"}

        def ctx(ru, elbow, theta, wrist, phi):
            axis = B.norm(wrist - shoulder)
            e_perp = (elbow - shoulder) - np.dot(elbow - shoulder, axis) * axis
            p_perp = p0 - np.dot(p0, axis) * axis
            bias = 0.5 * (1.0 - float(np.dot(B.norm(e_perp), B.norm(p_perp)))) if np.linalg.norm(p_perp) > 1e-6 else 0.0
            cost = 1.0 * bias
            rl = ru @ B.rx(theta)
            tw, fl, dv = wrist_ytz(rl.T @ hand_world)
            if self.wrist_primary:
                cost += 0.08 * (fl / 55.0) ** 2 + 0.08 * (dv / 25.0) ** 2 + 0.2 * (tw / 110.0) ** 2
            else:
                cost += (fl / 55.0) ** 2 + (dv / 25.0) ** 2 + 0.4 * (tw / 110.0) ** 2
            cost += wlw * (max(0.0, abs(fl) - (limits["flex"] - 5.0)) / 10.0) ** 2
            cost += wlw * (max(0.0, abs(dv) - (limits["dev"] - 3.0)) / 10.0) ** 2
            cost += wlw * (max(0.0, abs(tw) - (limits["twist"] - 12.0)) / 10.0) ** 2
            cost += wlw * (max(0.0, abs(shoulder_twist(ut.T @ ru)) - (limits["shoulder"] - 15.0)) / 10.0) ** 2
            # forearm and elbow against the torso, pelvis, head, legs
            pts = B.segment_points(elbow, wrist, 0.4)
            c, _, _, _ = B.clearance(pts, [0.32] * len(pts), prims, skip=skip, zones=[(wrist, 0.4)])
            if c < FOREARM_MARGIN:
                cost += aw * ((400.0 if wp else 40.0) * (FOREARM_MARGIN - c) ** 2 + 2.0)
            ua = B.segment_points(shoulder, elbow, 0.45)
            c2, _, _, _ = B.clearance(ua, [0.38] * len(ua), prims, skip=skip, zones=[(shoulder, 0.75)])
            if c2 < 0.0:
                cost += aw * (40.0 * c2 * c2 + 1.0)
            self._fc.append(min(c, c2 + 0.05))
            return cost

        return ctx

    def arm_set(self, side, frames, hand_world, grip_world, prims):
        """All elbow candidates of one arm for one frame (the clip-wide choice happens in solve())."""
        wrist_t = grip_world - hand_world @ np.array(self.body["grip_from_wrist"], float)
        shoulder = frames[f"{side}UpperArm"][1]
        v1 = np.array(self.body["offset"][f"{side}LowerArm"], float)
        self._fc = []
        ctx = self._arm_ctx(frames, side, hand_world, prims)
        res = two_bone(shoulder, wrist_t, v1, B.FOREARM, +1, None, ctx, candidates=True)
        res["fc"] = np.array(self._fc)
        res["hand_world"] = hand_world
        res["elbows"] = np.array([c[3] for c in res["cands"]])
        res["costs"] = np.array([c[0] for c in res["cands"]])
        rl_t = B.rx(res["theta"])
        res["wquats"] = np.array([B.quat_of((c[2] @ rl_t).T @ hand_world) for c in res["cands"]])
        ut = frames["UpperTorso"][0]
        res["twists"] = np.array([[wrist_ytz((c[2] @ rl_t).T @ hand_world)[0], shoulder_twist(ut.T @ c[2])] for c in res["cands"]])
        angles = np.array([wrist_ytz((c[2] @ rl_t).T @ hand_world) for c in res["cands"]])
        limits = self.wrist_limits
        res["feasible"] = ((np.abs(angles[:, 0]) <= limits["twist"])
                           & (np.abs(angles[:, 1]) <= limits["flex"])
                           & (np.abs(angles[:, 2]) <= limits["dev"])
                           & (np.abs(res["twists"][:, 1]) <= limits["shoulder"]))
        res["joint_quats"] = np.array([
            [B.quat_of(ut.T @ c[2]),
             B.quat_of(rl_t @ B.ry(tw)),
             B.quat_of(B.rz(fl) @ B.rx(dv))]
            for c in res["cands"]
            for tw, fl, dv in [wrist_ytz((c[2] @ rl_t).T @ hand_world)]
        ])
        return res

    @staticmethod
    def arm_finish(aset, index):
        cost, phi, ru, e = aset["cands"][index]
        rl = ru @ B.rx(aset["theta"])
        res = dict(R=ru, theta=aset["theta"], elbow=e, wrist=aset["wrist"], clamped=aset["clamped"], dist=aset["dist"], phi=phi)
        res["hand_local"] = rl.T @ aset["hand_world"]
        res["wrist_swing"], res["wrist_twist"] = wrist_swing_twist(res["hand_local"])
        res["wrist_angle"] = res["wrist_swing"]
        res["fore_twist"], res["flex"], res["dev"] = wrist_ytz(res["hand_local"])
        # Axial pronation/supination goes on LowerArm; Hand keeps the two wrist hinges.
        res["hand_local"] = B.rz(res["flex"]) @ B.rx(res["dev"])
        return res

    def pick_psis(self, states, rolls=(-150.0, -120.0, -90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0), tilts=(0.0, -25.0, 25.0)):
        """Spec flag left_free_roll: the lead hand holds a ROUND shaft, so its roll about the shaft is free and it may grip at
        a slight tilt (+-25 degrees about the shaft's X or Z axis). Per frame the cheapest left arm (smallest wrist bend /
        twist, clear forearm), chosen over the whole clip by a dynamic program with a continuity cost so the grip does not
        flip between frames. Returns [(roll, axis, tilt)] per frame."""
        cands = [(r, 0, 0.0) for r in rolls] + [(r, ax, t) for r in rolls for ax in (0, 2) for t in tilts if t]
        n = len(states)
        static = []
        for st in states:
            if float(st["s"]["left_w"]) < 0.5 or not self.two:
                static.append(None)
                continue
            static.append([float(self.prepare(st, np.zeros(3), psi=c, only_left=True)["left"]["costs"].min()) for c in cands]
                          )

        def vec(c):
            return np.array([c[0], tilt_of(c, 0), tilt_of(c, 2)])

        def tilt_of(c, axis):
            return c[2] if (c[2] and c[1] == axis) else 0.0

        vecs = np.array([vec(c) for c in cands])
        delta = vecs[:, None, :] - vecs[None, :, :]
        # Shaft roll is periodic: 180 -> -150 is a 30-degree turn, not 330.
        delta[..., 0] = (delta[..., 0] + 180.0) % 360.0 - 180.0
        d = (delta / np.array([45.0, 25.0, 25.0])) ** 2
        trans = 1.5 * d.sum(-1)
        total = np.zeros(len(cands))
        back = []
        for i in range(n):
            cost = np.array(static[i]) if static[i] is not None else np.zeros(len(cands))
            if i == 0:
                total = cost
                continue
            tot = total[:, None] + trans
            arg = tot.argmin(axis=0)
            total = tot[arg, np.arange(len(cands))] + cost
            back.append(arg)
        idx = [int(total.argmin())]
        for arg in reversed(back):
            idx.append(int(arg[idx[-1]]))
        idx.reverse()
        return [cands[k] if static[i] is not None else (0.0, 0, 0.0) for i, k in enumerate(idx)]

    @staticmethod
    def left_path_candidates(aset):
        """Shortlist only after anatomical and arm-clearance filtering.

        If that pool is empty, retain explicit best-effort anatomical candidates (or
        all candidates when anatomy is impossible). Actual blended FK safety is still
        checked afterwards; absence of a safe retained node is not a global proof.
        """
        anatomical = np.flatnonzero(aset["feasible"])
        safe = np.flatnonzero(aset["feasible"] & (aset["fc"] >= 0.0))
        pool = safe if len(safe) else anatomical if len(anatomical) else np.arange(len(aset["costs"]))
        return pool[np.argsort(aset["costs"][pool])[:LEFT_PATH_KEEP]]

    def pick_left_path(self, states, offsets, preps, right_indices, anchors, loop=False):
        """Joint shaft-orientation/elbow search on the FINAL welded hilt and blade geometry.

        The earlier psi search only seeds wrist refitting. Its cheapest elbow can differ from
        the subsequent clip-wide elbow choice, and refitting changes the rotations again.
        Keep both choices in this DP, score the emitted joints, and never buy continuity by
        accepting an unsafe candidate when a safe one exists. Layers without a safe retained node keep honest
        best-effort candidates and are recorded; the shortlist is not a global proof.
        """
        rolls = (-150.0, -120.0, -90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0)
        psis = [(r, 0, 0.0) for r in rolls] + [(r, ax, tilt) for r in rolls for ax in (0, 2) for tilt in (-25.0, 25.0)]
        layers = []
        fallback = []
        for i, st in enumerate(states):
            nodes = []
            choices = psis if self.two and st["s"]["left_w"] > 0 else [(0.0, 0, 0.0)]
            for psi in choices:
                prep = self.prepare(st, offsets[i], psi=psi, only_left=True)
                prep["right"] = preps[i]["right"]
                aset = prep["left"]
                if aset is None:
                    indices = [0]
                else:
                    indices = self.left_path_candidates(aset)
                for j in indices:
                    res = self.assemble(prep, right_indices[i], int(j))
                    frames, weapon, clear, _, floor, _, _ = self.evaluate(res["pose"], res["left_w"])
                    fore = self.last_forearm
                    held = self.two and st["s"]["left_w"] >= 0.999
                    gap = (float(np.linalg.norm(gfk.grip_point(frames, "Left") -
                           gfk.weapon_point(weapon, float(st["s"]["left_u"])))) if held else 0.0)
                    feasible = aset is None or bool(aset["feasible"][j])
                    safe = (feasible and clear >= 0.0 and fore >= 0.0 and floor >= FLOOR_MARGIN
                            and (not held or (res["left_w"] >= 0.999 and gap <= LEFT_CONTACT_MAX)))
                    pose = res["pose"]
                    quats = np.array([B.quat_of(pose[f"Left{part}"][0]) for part in ("UpperArm", "LowerArm", "Hand")])
                    elbow = frames["LeftLowerArm"][1]
                    nodes.append(dict(prep=prep, index=int(j), psi=psi, quats=quats, elbow=elbow,
                                      cost=float(aset["costs"][j]) if aset is not None else 0.0, safe=safe))
            safe_nodes = [node for node in nodes if node["safe"]]
            if not safe_nodes:
                fallback.append(i)
            layers.append(safe_nodes or nodes)
        indices = left_joint_path(layers, anchors, loop, self.w_trans)
        self.report["left_path_no_safe_retained_frames"] = fallback
        selected = [layers[i][j] for i, j in enumerate(indices)]
        self.left_psi = [node["psi"] for node in selected]
        for st, psi in zip(states, self.left_psi):
            st["left_psi"] = psi
        return [node["prep"] for node in selected], [node["index"] for node in selected]

    def prepare(self, st, hilt_offset, idx=None, psi=None, only_left=False):
        """Everything of a frame that does not depend on the clip-wide elbow choice."""
        s = st["s"]
        if psi is None:
            psi = self.left_psi[idx] if (self.left_psi is not None and idx is not None) else (0.0, 0, 0.0)
        pose = self.body_pose(s)
        self.solve_legs(s, pose)
        frames = B.fk(pose, self.body)
        prims = B.primitives_world(frames)
        arm_prims = [p for p in prims if p[0] in ("torso", "pelvis", "head", "RightThigh", "LeftThigh")]
        rw = B.mat_of(st["q"])
        hilt = st["hilt"] + hilt_offset
        rhand = rw @ self.rg.T @ gfk.RA_NP.T
        prep = dict(s=s, pose=pose, frames=frames, ut_r=frames["UpperTorso"][0])
        prep["right"] = None if only_left else self.arm_set("Right", frames, rhand, hilt, arm_prims)
        # The weapon is welded to the reachable right wrist, even when the requested hilt is clamped.
        if prep["right"] is not None:
            right_wrist = prep["right"]["wrist"]
        else:
            # Psi search needs only reach geometry, not a second expensive right-arm clearance search.
            right_wrist = two_bone(frames["RightUpperArm"][1],
                                   hilt - rhand @ np.array(self.body["grip_from_wrist"], float),
                                   np.array(self.body["offset"]["RightLowerArm"], float), B.FOREARM,
                                   +1, None, lambda *args: 0.0, candidates=True)["wrist"]
        contact_hilt = right_wrist + rhand @ np.array(self.body["grip_from_wrist"], float)
        left_w = float(np.clip(s["left_w"], 0.0, 1.0)) if self.two else 0.0
        prep["left"], prep["gap"], prep["left_w"] = None, 0.0, left_w
        if left_w > 0:
            rl_hand = left_hand_rotation(rw, rhand, self.spec.get("left_mirror", "x"))
            if psi != (0.0, 0, 0.0):
                roll, axis, tilt = psi
                if tilt:
                    rl_hand = B.axis_angle(rw[:, axis], tilt) @ rl_hand
                if roll:
                    rl_hand = B.axis_angle(rw[:, 1], roll) @ rl_hand
            # the point on the blade axis at weapon-local y = left (the grip point is at local g)
            target = contact_hilt + rw @ (np.array([0.0, float(s.get("left_u", self.grip["left"])), 0.0]) - np.array(self.grip["g"], float))
            lset = self.arm_set("Left", frames, rl_hand, target, arm_prims)
            wr = target - rl_hand @ np.array(self.body["grip_from_wrist"], float)
            prep["gap"] = float(np.linalg.norm(lset["wrist"] - wr))
            prep["left_w"] = left_w * float(np.clip(1.0 - (prep["gap"] - 0.2) / 0.5, 0.0, 1.0))  # relax if unreachable
            prep["left"] = lset
            # Continuity must score the rotations actually emitted after release/contact blending.
            local_quats = []
            feasible = []
            for ci in range(len(lset["cands"])):
                lp = {}
                contact = self.arm_finish(lset, ci)
                self._put_left(lp, prep["ut_r"], self._free_arm(s), contact, prep["left_w"])
                local_quats.append([B.quat_of(lp[f"Left{part}"][0]) for part in ("UpperArm", "LowerArm", "Hand")])
                hand_twist, flex, dev = wrist_ytz(lp["LeftHand"][0])
                twist = (wrist_swing_twist(lp["LeftLowerArm"][0])[1] + hand_twist + 180.0) % 360.0 - 180.0
                shoulder = shoulder_twist(lp["LeftUpperArm"][0])
                limits = self.wrist_limits
                feasible.append(abs(flex) <= limits["flex"] and abs(dev) <= limits["dev"]
                                and abs(twist) <= limits["twist"] and abs(shoulder) <= limits["shoulder"])
            lset["joint_quats"] = np.array(local_quats)
            lset["feasible"] = np.array(feasible)
        return prep

    def assemble(self, prep, r_index, l_index):
        pose = prep["pose"]
        right = self.arm_finish(prep["right"], r_index)
        right["sh_twist"] = shoulder_twist(prep["ut_r"].T @ right["R"])
        self._put_arm(pose, "Right", prep["ut_r"], right)
        contact = self.arm_finish(prep["left"], l_index) if prep["left"] is not None else None
        self._put_left(pose, prep["ut_r"], self._free_arm(prep["s"]), contact, prep["left_w"])
        return dict(pose=pose, right=right, gap=prep["gap"], left_w=prep["left_w"])

    def _free_arm(self, s):
        up, yaw, outw, elbow = (s["lf0"], s["lf1"], s["lf2"], s["lf3"])
        return dict(ua=B.euler(up, yaw, -outw), theta=elbow, hand=np.eye(3))

    @staticmethod
    def _put_arm(pose, side, ut_r, res):
        pose[f"{side}UpperArm"] = (ut_r.T @ res["R"], np.zeros(3))
        pose[f"{side}LowerArm"] = (B.rx(res["theta"]) @ B.ry(res.get("fore_twist", 0.0)), np.zeros(3))
        pose[f"{side}Hand"] = (res["hand_local"], np.zeros(3))

    def _put_left(self, pose, ut_r, free, contact, w):
        if contact is None or w <= 1e-6:
            pose["LeftUpperArm"] = (free["ua"], np.zeros(3))
            pose["LeftLowerArm"] = (B.rx(free["theta"]), np.zeros(3))
            pose["LeftHand"] = (np.eye(3), np.zeros(3))
            return
        ua_c = ut_r.T @ contact["R"]
        q = B.slerp(B.quat_of(free["ua"]), B.quat_of(ua_c), w)
        pose["LeftUpperArm"] = (B.mat_of(q), np.zeros(3))
        pose["LeftLowerArm"] = (B.rx((1 - w) * free["theta"] + w * contact["theta"]) @ B.ry(w * contact.get("fore_twist", 0.0)), np.zeros(3))
        qh = B.slerp(B.quat_of(np.eye(3)), B.quat_of(contact["hand_local"]), w)
        pose["LeftHand"] = (B.mat_of(qh), np.zeros(3))

    # ---- wrist refit (spec field refit=True) ----
    def prepare_body(self, st):
        """The hilt-independent part of prepare(): body pose, frames and the arm clearance primitives."""
        s = st["s"]
        pose = self.body_pose(s)
        self.solve_legs(s, pose)
        frames = B.fk(pose, self.body)
        prims = B.primitives_world(frames)
        arm_prims = [p for p in prims if p[0] in ("torso", "pelvis", "head", "RightThigh", "LeftThigh")]
        return frames, arm_prims

    def wrist_excess(self, st, body, offset):
        """How far the best elbow choice of one frame is outside the wrist limits (0 = inside, with an 8 degree margin)
        plus the reach violation; the hilt is moved by `offset`."""
        frames, arm_prims = body
        rw = B.mat_of(st["q"])
        rhand = rw @ self.rg.T @ gfk.RA_NP.T
        hilt = st["hilt"] + offset
        limits = self.wrist_limits

        def excess(side, hand, target):
            shoulder = frames[f"{side}UpperArm"][1]
            wrist = target - hand @ np.array(self.body["grip_from_wrist"])
            v1 = np.array(self.body["offset"][f"{side}LowerArm"])
            aset = two_bone(shoulder, wrist, v1, B.FOREARM, +1, None, lambda *args: 0.0, candidates=True)
            ru = np.array([c[2] for c in aset["cands"]])
            elbows = np.array([c[3] for c in aset["cands"]])
            relative = np.swapaxes(ru @ B.rx(aset["theta"]), -1, -2) @ hand
            tw = np.degrees(np.arctan2(-relative[:, 2, 0], relative[:, 0, 0]))
            fl = np.degrees(np.arcsin(np.clip(relative[:, 1, 0], -1.0, 1.0)))
            dv = np.degrees(np.arctan2(-relative[:, 1, 2], relative[:, 1, 1]))
            sh = np.array([shoulder_twist(frames["UpperTorso"][0].T @ r) for r in ru])
            e = (np.maximum(0.0, np.abs(fl) - (limits["flex"] - 8.0)) / 10.0) ** 2
            e += (np.maximum(0.0, np.abs(dv) - (limits["dev"] - 8.0)) / 10.0) ** 2
            e += (np.maximum(0.0, np.abs(tw) - (limits["twist"] - 12.0)) / 10.0) ** 2
            e += (np.maximum(0.0, np.abs(sh) - (limits["shoulder"] - 15.0)) / 10.0) ** 2
            # Segment sample counts match the scalar candidate objective exactly.
            nf = max(1, int(math.ceil(B.FOREARM / 0.4)))
            nu = max(1, int(math.ceil(float(np.linalg.norm(v1)) / 0.45)))
            fore = elbows[:, None, :] + np.linspace(0, 1, nf + 1)[None, :, None] * (aset["wrist"] - elbows)[:, None, :]
            upper = shoulder + np.linspace(0, 1, nu + 1)[None, :, None] * (elbows - shoulder)[:, None, :]
            fc = clearance_values(fore, 0.32, arm_prims, [(aset["wrist"], 0.4)]).min(-1)
            uc = clearance_values(upper, 0.38, arm_prims, [(shoulder, 0.75)]).min(-1)
            e += (np.maximum(0.0, 0.07 - np.minimum(fc, uc + 0.05)) / 0.05) ** 2
            d = aset["dist"]
            return (float(e.min()) + (max(0.0, d - aset["dmax"]) / 0.08) ** 2
                    + (max(0.0, aset["dmin"] - d) / 0.08) ** 2, aset["wrist"])

        best, wrist = excess("Right", rhand, hilt)
        baked_hilt = wrist + rhand @ np.array(self.body["grip_from_wrist"])
        if self.two and st["s"]["left_w"] > 0:
            left = left_hand_rotation(rw, rhand, self.spec.get("left_mirror", "x"))
            psi = st.get("left_psi", (0.0, 0, 0.0))
            roll, axis, tilt = psi
            left = B.axis_angle(rw[:, axis], tilt) @ left
            left = B.axis_angle(rw[:, 1], roll) @ left
            target = baked_hilt + rw @ (np.array([0.0, st["s"]["left_u"], 0.0]) - np.array(self.grip["g"]))
            best += st["s"]["left_w"] * excess("Left", left, target)[0]
        # The welded weapon follows the actual clamped wrist, rather than the requested hilt.
        origin = baked_hilt - rw @ np.array(self.grip["g"])
        points, radii = gfk.weapon_samples((rw, origin), self.grip, self.weapon)
        zones = [(baked_hilt, gfk.HAND_ZONE)]
        if self.two and st["s"]["left_w"] > 0:
            zones.append((target, gfk.HAND_ZONE))
        clearance = float(clearance_values(points, np.array(radii) + gfk.CLEARANCE_MARGIN, arm_prims, zones).min())
        best += (max(0.0, 0.03 - clearance) / 0.05) ** 2
        floor = min(float(p[1]) - r - B.FLOOR_Y for p, r in zip(points, radii))
        best += 100.0 * (max(0.0, FLOOR_MARGIN - floor) / 0.05) ** 2
        return best

    def refit_frame(self, st, body, start, limit, roll_max, rng):
        """Random local search over (hilt offset, edge roll offset) for one frame; returns (offset, roll)."""

        def rolled(r):
            if abs(r) < 1e-9:
                return st
            q = dict(st)
            q["q"] = B.quat_of(B.mat_of(st["q"]) @ B.ry(r))
            return q

        def j(x):
            return 100.0 * self.wrist_excess(rolled(x[3]), body, x[:3]) + 0.5 * float(np.dot(x[:3], x[:3])) + 0.0004 * x[3] ** 2

        x = np.array(start, float)
        cur = j(x)
        if self.wrist_excess(rolled(x[3]), body, x[:3]) < 0.02:
            return x[:3], float(x[3])
        sig = np.array([0.25, 0.25, 0.25, 25.0 if roll_max > 0 else 0.0])
        for it in range(160):
            cand = x + rng.normal(0, 1, 4) * sig
            cand[3] = max(-roll_max, min(roll_max, cand[3]))
            if float(np.linalg.norm(cand[:3])) > limit:
                continue
            v = j(cand)
            if v < cur:
                cur, x = v, cand
            if it in (50, 100):
                sig = sig * 0.5
            if cur < 2.0 and it > 60:
                break
        return x[:3], float(x[3])

    def refit(self, states, limit):
        """Hilt offsets and edge-roll offsets (smooth in time) that bring the arm of every frame inside the wrist limits:
        where the authored hilt makes the wrist bend too far (or the arm over-reach) the hilt moves, and inside the
        spec's refit_roll ranges [(t0, t1, max degrees)] the edge roll may turn about the blade axis; the blade
        direction is never changed. Returns the hilt offsets and rewrites states[i]['q'] for the roll."""
        bodies = [self.prepare_body(st) for st in states]
        n = len(states)
        offs = [np.zeros(3) for _ in range(n)]
        rolls = np.zeros(n)
        self._rf = None
        ranges = self.spec.get("refit_roll", [])
        rng = np.random.default_rng(7)
        base_q = [st["q"].copy() for st in states]

        def roll_max(i):
            t = i / max(1, n - 1) * self.spec["length"]
            return max([m for a, b, m in ranges if a <= t <= b] + [0.0])

        def apply(i):
            states[i]["q"] = B.quat_of(B.mat_of(base_q[i]) @ B.ry(rolls[i])) if abs(rolls[i]) > 1e-9 else base_q[i]

        for rnd in range(5):
            changed = False
            for i, st in enumerate(states):
                apply(i)
                if self.wrist_excess(st, bodies[i], offs[i]) >= 0.02:
                    o, r = self.refit_frame(dict(st, q=base_q[i]), bodies[i],
                                            np.concatenate([offs[i], [rolls[i]]]), limit, roll_max(i), rng)
                    offs[i], rolls[i] = o, r
                    changed = True
            if not changed:
                break
            if rnd < 3:  # the last rounds only repair the frames the smoothing broke
                offs = _spread(offs)
                rolls = np.array([0.25 * rolls[max(i - 1, 0)] + 0.5 * rolls[i] + 0.25 * rolls[min(i + 1, n - 1)] for i in range(n)])
                rolls = np.array([np.clip(r, -roll_max(i), roll_max(i)) for i, r in enumerate(rolls)])
        for i in range(n):
            apply(i)
        self._rf = dict(bodies=bodies, base_q=base_q, rolls=rolls, rng=rng, roll_max=roll_max, limit=limit)
        return offs

    def refit_repair(self, states, offsets):
        """After the clearance pass moved the hilts: refit the frames whose wrist went out of range again."""
        rf = self._rf
        if rf is None:
            return
        for i, st in enumerate(states):
            if self.wrist_excess(st, rf["bodies"][i], offsets[i]) >= 0.02:
                base = dict(st, q=rf["base_q"][i])
                o, r = self.refit_frame(base, rf["bodies"][i], np.concatenate([offsets[i], [rf["rolls"][i]]]), rf["limit"],
                                        rf["roll_max"](i), rf["rng"])
                offsets[i] = o
                rf["rolls"][i] = r
                st["q"] = B.quat_of(B.mat_of(rf["base_q"][i]) @ B.ry(r)) if abs(r) > 1e-9 else rf["base_q"][i]

    # ---- diagnostics ----
    def weapon_world(self, frames):
        return gfk.weapon_world(frames, self.grip, self.body)

    def evaluate(self, pose, left_w=1.0):
        """(frames, weapon frame, min clearance, normal at the worst point, floor margin, index, primitive)."""
        frames = B.fk(pose, self.body)
        # A partially blended regrip still has a free forearm. Match the baked checker:
        # only an actually attached support hand permits the held-shaft exclusion.
        rep = gfk.clearance_report(frames, self.weapon, self.grip, self.two and left_w >= 0.999, self.body)
        self.last_forearm = rep["forearm"]
        name, idx, normal = rep["worst"]
        return frames, rep["W"], rep["weapon"], normal, rep["floor"], idx, name


def euler_values(pose, prev):
    """Pose matrices to generator values {part: (rx, ry, rz, tx, ty, tz)}, continuous with `prev`."""
    out = {}
    for part, (r, t) in pose.items():
        p = prev.get(part)
        e = B.euler_of(r, p[:3] if p else None)
        out[part] = tuple(float(v) for v in e) + tuple(float(v) for v in t)
    return out


AUTO_ROLL_STEP = 15  # degrees between the roll candidates of a key with roll="auto"
AUTO_ROLL_W = 0.5  # cost per (40 degrees of twist)^2 between neighbouring keys' weapon rotations


def auto_rolls(motion, solver):
    """roll="auto" keys: a round shaft (staff) looks the same at every roll, so the roll is chosen per key to give the
    wrists the least work (the arm cost of the best elbow position, including spec["wrist_limits"]), with a penalty
    for turning the weapon about its own axis between neighbouring keys (a dynamic-programming pass over the keys)."""
    keys = motion.keys
    if not any(k.get("auto_roll") for k in keys):
        return
    rolls = list(range(-180, 180, AUTO_ROLL_STEP))
    layers = []
    for k in keys:
        if not k.get("auto_roll"):
            layers.append([(k["q"], 0.0, None)])
            continue
        row = []
        for r in rolls:
            wr = weapon_rotation(k["blade"], float(r))
            q = B.quat_of(wr)
            prep = solver.prepare(dict(hilt=k["hilt"], q=q, s=k["s"]), np.zeros(3))
            c = float(prep["right"]["costs"].min())
            if prep["left"] is not None:
                c += prep["left_w"] * float(prep["left"]["costs"].min())
            row.append((q, c, wr))
        layers.append(row)
    best = [[c for (_, c, _) in layers[0]]]
    back = []
    for i in range(1, len(layers)):
        cur, prv = layers[i], layers[i - 1]
        row, arg = [], []
        for (q, c, _) in cur:
            m = B.mat_of(q)
            tot = []
            for j, (qp, _, _) in enumerate(prv):
                twist = wrist_swing_twist(B.mat_of(qp).T @ m)[1]
                tot.append(best[-1][j] + AUTO_ROLL_W * (twist / 40.0) ** 2)
            j = int(np.argmin(tot))
            row.append(tot[j] + c)
            arg.append(j)
        best.append(row)
        back.append(arg)
    idx = [int(np.argmin(best[-1]))]
    for arg in reversed(back):
        idx.append(arg[idx[-1]])
    idx.reverse()
    for k, row, j in zip(keys, layers, idx):
        if k.get("auto_roll"):
            q, _, wr = row[j]
            k["q"], k["edge_axis"] = q, wr[:, 0].copy()


def solve(spec, previous=None, length=None):
    """Bakes a spec. Returns (clip dict for gen_player_anims, report dict, frame data list)."""
    motion = Motion(spec, previous)
    solver = Solver(spec, motion)
    auto_rolls(motion, solver)
    n = max(2, round(motion.length * gen.FPS) + 1)
    us = [f / (n - 1) for f in range(n)]
    states = [motion.state_at(u) for u in us]
    offsets = [np.zeros(3) for _ in range(n)]
    if spec.get("left_free_roll"):
        solver.left_psi = solver.pick_psis(states)
        for st, psi in zip(states, solver.left_psi):
            st["left_psi"] = psi
    cap = float(spec.get("push_cap", PUSH_CAP))
    refit_enabled = spec.get("refit", True)
    if refit_enabled:
        offsets = solver.refit(states, cap)
    results = None
    # The final iteration only assembles/evaluates: every reported pose uses the last offsets.
    for sweep in range(CLEARANCE_PASSES + 1):
        preps = [solver.prepare(st, offsets[i], idx=i) for i, st in enumerate(states)]
        ridx = viterbi([p["right"] for p in preps], motion.loop, solver.w_trans, solver.w_wstep)
        k = len(preps[0]["right"]["cands"])
        lsets = []
        for prep in preps:
            if prep["left"] is not None:
                lsets.append(prep["left"])
                continue
            free = solver._free_arm(prep["s"])
            jq = np.array([B.quat_of(free["ua"]), B.quat_of(B.rx(free["theta"])), B.quat_of(np.eye(3))])
            elbow = prep["frames"]["LeftUpperArm"][1] + prep["ut_r"] @ free["ua"] @ np.array(solver.body["offset"]["LeftLowerArm"])
            lsets.append(dict(elbows=np.tile(elbow, (k, 1)), costs=np.zeros(k),
                              wquats=np.tile(np.array([1.0, 0, 0, 0]), (k, 1)),
                              joint_quats=np.tile(jq, (k, 1, 1))))
        lidx = viterbi(lsets, motion.loop, solver.w_trans, solver.w_wstep) if any(p["left"] is not None for p in preps) else [0] * n
        results = []
        need = []
        for i, prep in enumerate(preps):
            res = solver.assemble(prep, ridx[i], lidx[i])
            frames, w, c, normal, floor, idx, name = solver.evaluate(res["pose"], res["left_w"])
            res.update(clear=c, floor=floor, frames=frames, w=w, worst=name, forearm=solver.last_forearm)
            push = np.zeros(3)
            if c < 0.01:
                push = normal * (-c + 0.03)
            if floor < FLOOR_MARGIN:
                push = push + np.array([0.0, FLOOR_MARGIN - floor + 0.01, 0.0])
            need.append(push)
            results.append(res)
        if all(float(np.linalg.norm(p)) < 1e-6 for p in need):
            break
        if sweep == CLEARANCE_PASSES:
            break
        sm = _spread(need)
        offsets = [o + d for o, d in zip(offsets, sm)]
        offsets = [o if float(np.linalg.norm(o)) <= cap else o * (cap / float(np.linalg.norm(o))) for o in offsets]
        if refit_enabled:
            solver.refit_repair(states, offsets)
    if spec.get("left_free_roll"):
        anchors = (results[0]["pose"], results[-1]["pose"])
        preps, lidx = solver.pick_left_path(states, offsets, preps, ridx, anchors, motion.loop)
        results = []
        for i, prep in enumerate(preps):
            res = solver.assemble(prep, ridx[i], lidx[i])
            frames, w, c, _, floor, _, name = solver.evaluate(res["pose"], res["left_w"])
            res.update(clear=c, floor=floor, frames=frames, w=w, worst=name, forearm=solver.last_forearm)
            results.append(res)
    # euler pass with continuity
    prev = {}
    keys = []
    rep = dict(solver.report)
    rep.update(frames=n, forearm_min=math.inf, twist_max=0.0, clearance_min=math.inf, floor_min=math.inf, wrist_max=0.0, left_gap_max=0.0,
               reach_clamped=0, pelvis_max=0.0, clearance_worst=("", -1), hilt_push_max=0.0, flex_max=0.0, dev_max=0.0, ftwist_max=0.0, stwist_max=0.0)
    for i, res in enumerate(results):
        vals = euler_values(res["pose"], prev)
        prev = vals
        keys.append({"t": us[i], "pose": vals})
        rep["clearance_min"] = min(rep["clearance_min"], res["clear"])
        if res["clear"] == rep["clearance_min"]:
            rep["clearance_worst"] = (res["worst"], i)
        rep["floor_min"] = min(rep["floor_min"], res["floor"])
        rep["forearm_min"] = min(rep["forearm_min"], res["forearm"])
        rep["twist_max"] = max(rep["twist_max"], abs(res["right"]["wrist_twist"]))
        rep["wrist_max"] = max(rep["wrist_max"], res["right"]["wrist_angle"])
        rep["flex_max"] = max(rep.get("flex_max", 0.0), abs(res["right"]["flex"]))
        rep["dev_max"] = max(rep.get("dev_max", 0.0), abs(res["right"]["dev"]))
        rep["ftwist_max"] = max(rep.get("ftwist_max", 0.0), abs(res["right"]["fore_twist"]))
        rep["stwist_max"] = max(rep.get("stwist_max", 0.0), abs(res["right"]["sh_twist"]))
        rep["left_gap_max"] = max(rep["left_gap_max"], res["gap"])
        rep["reach_clamped"] += int(res["right"]["clamped"])
        t = res["pose"]["LowerTorso"][1]
        rep["pelvis_max"] = max(rep["pelvis_max"], float(np.linalg.norm(t)))
        rep["hilt_push_max"] = max(rep["hilt_push_max"], float(np.linalg.norm(offsets[i])))
    tl = spec.get("timeline")
    if tl:  # how much of the blade rotation over the Active window the wrist and the forearm carry (degrees)
        lo, hi = round(tl[0] * gen.FPS), min(n - 1, round((tl[0] + tl[1]) * gen.FPS))
        r0, r1 = results[lo]["right"], results[hi]["right"]
        w0, w1 = results[lo]["w"][0], results[hi]["w"][0]
        rep["active_blade_turn"] = B.angle_of(w0.T @ w1)
        rep["active_wrist_turn"] = B.angle_of(r0["hand_local"].T @ r1["hand_local"])
        f0 = results[lo]["frames"]["RightLowerArm"][0]
        f1 = results[hi]["frames"]["RightLowerArm"][0]
        rep["active_forearm_turn"] = B.angle_of(f0.T @ f1)
    if motion.loop:
        keys[-1]["pose"] = keys[0]["pose"]
    clip = dict(keys=keys, length=motion.length, loop=motion.loop, mask=solver.mask)
    if spec.get("chain_from"):
        clip["free_root"] = True
    return clip, rep, results


def left_joint_path(layers, anchors=None, loop=False, w_trans=W_TRANSITION):
    """DP over coupled (shaft psi, elbow) nodes, using actual emitted local joint rotations.

    Safety is a feasibility constraint, not a price that continuity may outbid. A layer with
    no safe node remains available as a diagnosed fallback. Anchors preserve the existing
    feasible boundary poses; this search does not replace transition fitting.
    """
    original = layers
    layers = [[node for node in layer if node["safe"]] or list(layer) for layer in layers]
    loop = loop and len(layers) > 1
    seq = layers[:-1] * 2 if loop else layers
    scale = w_trans / W_TRANSITION

    def joint_cost(a, b):
        cost = np.zeros((len(a), len(b)))
        for joint in range(3):
            qa = np.array([node["quats"][joint] for node in a])
            qb = np.array([node["quats"][joint] for node in b])
            angle = np.degrees(2.0 * np.arccos(np.abs(qa @ qb.T).clip(0.0, 1.0)))
            cost += scale * JOINT_STEP_W * (angle / 30.0) ** 2
            cost += AXIAL_STEP_W * (np.maximum(0.0, angle - BLEND_STEP_MAX) / 10.0) ** 2
        return cost

    def anchor_node(pose):
        return dict(quats=np.array([B.quat_of(pose[f"Left{part}"][0]) for part in ("UpperArm", "LowerArm", "Hand")]))

    def psi_vector(node):
        roll, axis, tilt = node["psi"]
        return (roll, tilt if axis == 0 else 0.0, tilt if axis == 2 else 0.0)

    total = np.array([node["cost"] for node in seq[0]], dtype=float)
    if anchors is not None and not loop:
        total += joint_cost([anchor_node(anchors[0])], seq[0])[0]
    back = []
    for i in range(1, len(seq)):
        a, b = seq[i - 1], seq[i]
        trans = joint_cost(a, b)
        ea = np.array([node["elbow"] for node in a])
        eb = np.array([node["elbow"] for node in b])
        trans += w_trans * ((ea[:, None] - eb[None, :]) ** 2).sum(-1)
        delta = np.array([psi_vector(node) for node in a])[:, None] - np.array([psi_vector(node) for node in b])[None, :]
        delta[..., 0] = (delta[..., 0] + 180.0) % 360.0 - 180.0
        trans += 1.5 * ((delta / np.array([45.0, 25.0, 25.0])) ** 2).sum(-1)
        candidates = total[:, None] + trans
        arg = candidates.argmin(axis=0)
        total = candidates[arg, np.arange(len(b))] + np.array([node["cost"] for node in b])
        back.append(arg)
    if anchors is not None and not loop:
        total += joint_cost(seq[-1], [anchor_node(anchors[1])])[:, 0]
    path = [int(total.argmin())]
    for arg in reversed(back):
        path.append(int(arg[path[-1]]))
    path.reverse()
    if loop:
        path = path[len(layers) - 1:]
        # Safe-layer widths can differ at the seam: an index from frame zero is
        # not necessarily an index in the last layer. Match its actual rotation.
        seam = joint_cost(layers[-1], [layers[0][path[0]]])[:, 0]
        path.append(int(seam.argmin()))
    # Return indices in the caller's original layers, including layers with unsafe nodes.
    return [next(j for j, node in enumerate(layer) if node is seq_node)
            for layer, seq_node in zip(original, [layers[i][j] for i, j in enumerate(path)])]


def viterbi(sets, loop=False, w_trans=W_TRANSITION, w_wstep=W_WRIST_STEP):
    """The elbow candidate index of every frame that minimises the summed static cost plus the elbow's travel
    between frames (W_TRANSITION per stud^2): a globally consistent arm path, so a twist takes the short way and
    a pose cannot be trapped on the wrong branch. A loop is solved over two periods and the second is kept."""
    seq = list(sets[:-1]) * 2 if loop else list(sets)
    n = len(seq)
    def static_cost(layer):
        costs = layer["costs"].copy()
        feasible = layer.get("feasible")
        if feasible is not None and np.any(feasible):
            costs[~feasible] = np.inf
        return costs

    cost = static_cost(seq[0])
    back = []
    for i in range(1, n):
        d = ((seq[i - 1]["elbows"][:, None, :] - seq[i]["elbows"][None, :, :]) ** 2).sum(-1) * w_trans
        dq = np.abs(seq[i - 1]["wquats"] @ seq[i]["wquats"].T).clip(0.0, 1.0)
        d = d + w_wstep * (np.degrees(2.0 * np.arccos(dq)) / 30.0) ** 2
        if "joint_quats" in seq[i] and "joint_quats" in seq[i - 1]:
            for joint in range(3):
                a = seq[i - 1]["joint_quats"][:, joint, :]
                b = seq[i]["joint_quats"][:, joint, :]
                dot = np.abs(a @ b.T).clip(0.0, 1.0)
                angle = np.degrees(2.0 * np.arccos(dot))
                d += JOINT_STEP_W * (w_trans / W_TRANSITION) * (angle / 30.0) ** 2
        if "twists" in seq[i] and "twists" in seq[i - 1]:
            dtw = (seq[i - 1]["twists"][:, None, :] - seq[i]["twists"][None, :, :] + 180.0) % 360.0 - 180.0
            scale = w_trans / W_TRANSITION
            d = d + scale * TWIST_STEP_W * ((dtw / 25.0) ** 2).sum(-1)
            d += scale * AXIAL_STEP_W * ((np.maximum(0.0, np.abs(dtw) - AXIAL_STEP_MAX) / 10.0) ** 2).sum(-1)
        tot = cost[:, None] + d
        arg = tot.argmin(axis=0)
        cost = tot[arg, np.arange(tot.shape[1])] + static_cost(seq[i])
        back.append(arg)
    idx = [int(cost.argmin())]
    for arg in reversed(back):
        idx.append(int(arg[idx[-1]]))
    idx.reverse()
    if loop:
        half = len(sets) - 1
        idx = idx[half:]
        idx.append(idx[0])
    return idx


def _spread(need):
    """Smooth the per-frame pushes over time without losing the peaks (max filter, then a light blur)."""
    n = len(need)
    held = []
    for i in range(n):
        window = need[max(0, i - 2) : i + 3]
        held.append(max(window, key=lambda v: float(np.linalg.norm(v))).copy())
    blurred = [0.25 * held[max(i - 1, 0)] + 0.5 * held[i] + 0.25 * held[min(i + 1, n - 1)] for i in range(n)]
    return [b if float(np.linalg.norm(b)) >= 0.7 * float(np.linalg.norm(h)) else h for b, h in zip(blurred, held)]


# === command line =============================================================


def load_spec(path):
    ns = {}
    with open(path, encoding="utf-8") as f:
        exec(compile(f.read(), path, "exec"), ns)
    return ns["SPECS"] if "SPECS" in ns else [ns["SPEC"]]


def _pose_step_max(keys):
    return max([B.angle_of(B.euler(*a["pose"][p][:3]).T @ B.euler(*b["pose"][p][:3]))
                for a, b in zip(keys, keys[1:]) for p in a["pose"] if p in b["pose"]] + [0.0])


def blend_to_pose(clip, target_pose, frames=4, max_frames=None):
    """Eases the last `frames` frames of a clip onto `target_pose` ({part: values}) so it ends EXACTLY there
    (a transition meets the loop it leads into). Joint rotations are slerped, translations lerped."""
    keys = clip["keys"]
    n = len(keys)
    limit = min(n - 1, max_frames if max_frames is not None else n - 1)
    frames = min(frames, limit)
    source = [dict(k, pose=dict(k["pose"])) for k in keys]
    prev = keys[n - frames - 1]["pose"] if n > frames else {}
    for j in range(frames + 1):
        i = n - 1 - frames + j
        if i < 0:
            continue
        w = j / frames
        w = w * w * (3 - 2 * w)
        pose = {}
        for part, v in keys[i]["pose"].items():
            tv = target_pose.get(part, v)
            qa = B.quat_of(B.euler(*v[:3]))
            qb = B.quat_of(B.euler(*tv[:3]))
            r = B.mat_of(B.slerp(qa, qb, w))
            e = B.euler_of(r, prev.get(part, v)[:3] if prev else None)
            pose[part] = tuple(float(x) for x in e) + tuple(float((1 - w) * a + w * b) for a, b in zip(v[3:6], tv[3:6]))
        keys[i]["pose"] = pose
        prev = pose
    if _pose_step_max(keys[max(0, n - frames - 2):]) > BLEND_STEP_MAX and frames < limit:
        clip["keys"] = source
        return blend_to_pose(clip, target_pose, frames + 1, limit)
    return clip


def blend_from_pose(clip, start_pose, frames=3, max_frames=None):
    """Makes a chained attack's FIRST frame exactly `start_pose` (the previous attack's frame at its
    TransitionAt) and eases the next few frames from it onto the solved motion."""
    keys = clip["keys"]
    limit = min(len(keys) - 1, max_frames if max_frames is not None else len(keys) - 1)
    frames = min(frames, limit)
    source = [dict(k, pose=dict(k["pose"])) for k in keys]
    prev = start_pose
    for i in range(0, frames + 1):
        w = 1.0 - i / frames
        w = w * w * (3 - 2 * w)
        pose = {}
        for part, v in keys[i]["pose"].items():
            tv = start_pose.get(part, v)
            r = B.mat_of(B.slerp(B.quat_of(B.euler(*v[:3])), B.quat_of(B.euler(*tv[:3])), w))
            e = B.euler_of(r, prev.get(part, v)[:3])
            pose[part] = tuple(float(x) for x in e) + tuple(float((1 - w) * a + w * b) for a, b in zip(v[3:6], tv[3:6]))
        keys[i]["pose"] = pose
        prev = pose
    if _pose_step_max(keys[:frames + 2]) > BLEND_STEP_MAX and frames < limit:
        clip["keys"] = source
        return blend_from_pose(clip, start_pose, frames + 1, limit)
    return clip


def solve_specs(specs):
    """Solves a list of specs in order (chain_from resolves against earlier ones). {id: (clip, report)}."""
    done = {}
    motions = {}
    out = {}
    for spec in specs:
        prev = motions.get(spec["chain_from"]["spec"]) if spec.get("chain_from") else None
        clip, rep, _ = solve(spec, prev)
        timeline = spec.get("timeline") if spec.get("kind") == "attack" else None
        entry_frames = max(1, round(timeline[0] * gen.FPS)) if timeline else None
        recovery_frames = max(1, round(timeline[2] * gen.FPS)) if timeline else None
        if spec.get("chain_from"):
            pclip = out[spec["chain_from"]["spec"]][0]
            at = spec["chain_from"]["at"] / pclip["length"]
            j = min(range(len(pclip["keys"])), key=lambda k: abs(pclip["keys"][k]["t"] - at))
            blend_from_pose(clip, pclip["keys"][j]["pose"], max_frames=entry_frames)
        if spec.get("start_pose_from"):  # an entry attack starts exactly on the stance idle pose (a carry clip)
            blend_from_pose(clip, out[spec["start_pose_from"]][0]["keys"][0]["pose"], max_frames=entry_frames)
        if spec.get("end_pose_from"):
            target = out[spec["end_pose_from"]][0]["keys"][0]["pose"]
            if spec.get("end_pose_parts") == "upper":  # optional: meet only the upper body (the legs / pelvis belong to the gait)
                target = {k: v for k, v in target.items() if k in ("UpperTorso", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand")}
            blend_to_pose(clip, target, max_frames=recovery_frames)
        motions[spec["id"]] = Motion(spec, prev)
        out[spec["id"]] = (clip, rep)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out_dir = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(gen.ROOT, "scratch_clips")
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [a for a in argv if a.endswith(".py")]
    if "--demo" in argv:
        d = os.path.join(here, "motion_specs")
        paths = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".py") and f.startswith("demo_")]
    specs = []
    for p in paths:
        specs.extend(load_spec(p))
    solved = solve_specs(specs)
    gen.write_clips({k: v[0] for k, v in solved.items()}, out_dir)
    for k, (clip, rep) in solved.items():
        print(f"{k}: frames={rep['frames']} clearance_min={rep['clearance_min']:.3f} floor_min={rep['floor_min']:.2f} "
              f"forearm_min={rep['forearm_min']:.2f} wrist_swing={rep['wrist_max']:.0f} twist={rep['twist_max']:.0f} left_gap={rep['left_gap_max']:.2f} clamped={rep['reach_clamped']} "
              f"pelvis={rep['pelvis_max']:.2f} push={rep['hilt_push_max']:.2f} flex={rep['flex_max']:.0f} dev={rep['dev_max']:.0f} ftwist={rep['ftwist_max']:.0f}")
    print(f"wrote {len(solved)} clips to {out_dir}")


if __name__ == "__main__":
    main()
