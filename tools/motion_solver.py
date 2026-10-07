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

    @staticmethod
    def _defaults(spec):
        """BODY_DEFAULTS with the left hand's weapon-local hold point set to the grip's `left` (optional key
        field `left_u` slides it along the shaft: a visible re-grip)."""
        d = dict(BODY_DEFAULTS)
        g = dict(GRIPS.get((spec["weapon"], spec.get("grip", "ONE")), {}))
        g.update(spec.get("grip_override", {}))
        d["left_u"] = float(g.get("left") or 0.0)
        return d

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


def wrist_decomp(r):
    """(twist about the forearm axis, flexion/extension about X, deviation about Z) degrees of a hand rotation."""
    q = B.quat_of(r)
    tw = ((math.degrees(2.0 * math.atan2(q[2], q[0])) + 180.0) % 360.0) - 180.0
    qs = B.quat_of(r @ B.axis_angle(np.array([0.0, 1.0, 0.0]), -tw))
    ang = 2.0 * math.acos(max(-1.0, min(1.0, qs[0])))
    ang = ang if ang <= math.pi else ang - 2.0 * math.pi
    n = math.sqrt(max(1e-12, 1.0 - qs[0] * qs[0]))
    return tw, math.degrees(ang * qs[1] / n), math.degrees(ang * qs[3] / n)


def wrist_flex_dev_twist(r):
    """(flex, deviation, twist) degrees of a hand rotation relative to its forearm: twist about the forearm axis (Y),
    flexion/extension about the hand's Z axis (the palm faces +-X), radial/ulnar deviation about X (the thumb side is -Z).
    Additive helper for the optional spec field `wrist_limits`; wrist_swing_twist is unchanged."""
    q = B.quat_of(r)
    w, y = q[0], q[2]
    twist = math.degrees(2.0 * math.atan2(y, w))
    twist = ((twist + 180.0) % 360.0) - 180.0
    qs = B.quat_of(r @ B.ry(-twist))
    ang = math.degrees(2.0 * math.acos(min(1.0, max(-1.0, qs[0]))))
    if ang > 180.0:
        ang -= 360.0
    s = math.sqrt(max(1e-12, 1.0 - qs[0] ** 2))
    return ang * qs[3] / s, ang * qs[1] / s, twist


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
        return dict(theta=theta, wrist=wrist, clamped=clamped, dist=dist, cands=cands)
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
        wp = self.spec.get("wrist_primary")  # optional spec flag: dict(swing=75, twist=80) (degrees) or True
        if wp is True:
            wp = dict(swing=75.0, twist=80.0)
        limits = self.spec.get("wrist_limits")  # optional dict(flex, dev, twist): excess penalty (greatsword)
        wlw = float(self.spec.get("wrist_limit_weight", 6.0))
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
            swing, twist = wrist_swing_twist(rl.T @ hand_world)
            if wp:  # wrist_primary: the wrist is an actuator up to human limits; the arm keeps its natural shape
                cost += (swing / 90.0) ** 2 + (twist / 90.0) ** 2
                _, fl_, dv_ = wrist_decomp(rl.T @ hand_world)
                cost += 25.0 * (max(abs(fl_) - wp["swing"], 0.0) / 10.0) ** 2 + 25.0 * (max(abs(dv_) - wp.get("dev", 35.0), 0.0) / 10.0) ** 2
                cost += 25.0 * (max(abs(twist) - wp["twist"], 0.0) / 15.0) ** 2
                q_sh = B.quat_of(ut.T @ ru)  # shoulder axial rotation (twist about the upper arm axis) shares the load
                sh = abs(((math.degrees(2.0 * math.atan2(q_sh[2], q_sh[0])) + 180.0) % 360.0) - 180.0)
                cost += (sh / 90.0) ** 2 + 25.0 * (max(sh - wp.get("shoulder", 90.0), 0.0) / 15.0) ** 2
            else:
                cost += (swing / WRIST_SWING) ** 2 + (twist / WRIST_TWIST) ** 2
            if limits:  # optional human wrist range: penalise the excess (flex, deviation, twist degrees)
                fl, dv, tw2 = wrist_flex_dev_twist(rl.T @ hand_world)
                over = (max(0.0, abs(fl) - limits.get("flex", 180.0)) + max(0.0, abs(dv) - limits.get("dev", 180.0))
                        + max(0.0, abs(tw2) - limits.get("twist", 180.0)))
                cost += wlw * (over / 10.0) ** 2
            # forearm and elbow against the torso, pelvis, head, legs
            pts = B.segment_points(elbow, wrist, 0.4)
            c, _, _, _ = B.clearance(pts, [0.32] * len(pts), prims, skip=skip, zones=[(wrist, 0.4)])
            if c < FOREARM_MARGIN:
                cost += aw * ((400.0 if wp else 40.0) * (FOREARM_MARGIN - c) ** 2 + 2.0)
            ua = B.segment_points(shoulder, elbow, 0.45)
            c2, _, _, _ = B.clearance(ua, [0.38] * len(ua), prims, skip=skip, zones=[(shoulder, 0.75)])
            if c2 < 0.0:
                cost += aw * (40.0 * c2 * c2 + 1.0)
            return cost

        return ctx

    def arm_set(self, side, frames, hand_world, grip_world, prims):
        """All elbow candidates of one arm for one frame (the clip-wide choice happens in solve())."""
        wrist_t = grip_world - hand_world @ np.array(self.body["grip_from_wrist"], float)
        shoulder = frames[f"{side}UpperArm"][1]
        v1 = np.array(self.body["offset"][f"{side}LowerArm"], float)
        ctx = self._arm_ctx(frames, side, hand_world, prims)
        res = two_bone(shoulder, wrist_t, v1, B.FOREARM, +1, None, ctx, candidates=True)
        res["hand_world"] = hand_world
        res["elbows"] = np.array([c[3] for c in res["cands"]])
        res["costs"] = np.array([c[0] for c in res["cands"]])
        rl_t = B.rx(res["theta"])
        res["wquats"] = np.array([B.quat_of((c[2] @ rl_t).T @ hand_world) for c in res["cands"]])
        return res

    @staticmethod
    def arm_finish(aset, index):
        cost, phi, ru, e = aset["cands"][index]
        rl = ru @ B.rx(aset["theta"])
        res = dict(R=ru, theta=aset["theta"], elbow=e, wrist=aset["wrist"], clamped=aset["clamped"], dist=aset["dist"], phi=phi)
        res["hand_local"] = rl.T @ aset["hand_world"]
        res["wrist_swing"], res["wrist_twist"] = wrist_swing_twist(res["hand_local"])
        res["wrist_angle"] = res["wrist_swing"]
        res["wrist_flex"], res["wrist_dev"], _ = wrist_flex_dev_twist(res["hand_local"])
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
        d = ((vecs[:, None, :] - vecs[None, :, :]) / np.array([45.0, 25.0, 25.0])) ** 2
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
        left_w = float(np.clip(s["left_w"], 0.0, 1.0)) if self.two else 0.0
        prep["left"], prep["gap"], prep["left_w"] = None, 0.0, left_w
        if left_w > 0:
            m = np.diag([-1.0, 1.0, 1.0])  # the left hand is the right hand mirrored across the hand's own x
            # Optional spec field `left_mirror`: the plane the WEAPON is mirrored across for the left hand. "x" (default, as
            # always) puts the left forearm on the opposite edge side of the right one; "z" keeps both forearms on the same
            # side (right for a grip whose edge axis is vertical: both forearms come from above).
            mw = {"z": np.diag([1.0, 1.0, -1.0]), "xz": np.diag([-1.0, 1.0, -1.0]), "y": np.eye(3)}.get(self.spec.get("left_mirror"), m)
            q_rel = rhand.T @ rw
            rl_hand = rw @ (m @ q_rel @ mw).T
            if psi != (0.0, 0, 0.0):
                roll, axis, tilt = psi
                if tilt:
                    rl_hand = B.axis_angle(rw[:, axis], tilt) @ rl_hand
                if roll:
                    rl_hand = B.axis_angle(rw[:, 1], roll) @ rl_hand
            # the point on the blade axis at weapon-local y = left (the grip point is at local g)
            target = hilt + rw @ (np.array([0.0, float(s.get("left_u", self.grip["left"])), 0.0]) - np.array(self.grip["g"], float))
            lset = self.arm_set("Left", frames, rl_hand, target, arm_prims)
            wr = target - rl_hand @ np.array(self.body["grip_from_wrist"], float)
            prep["gap"] = float(np.linalg.norm(lset["wrist"] - wr))
            prep["left_w"] = left_w * float(np.clip(1.0 - (prep["gap"] - 0.2) / 0.5, 0.0, 1.0))  # relax if unreachable
            prep["left"] = lset
        return prep

    def assemble(self, prep, r_index, l_index):
        pose = prep["pose"]
        right = self.arm_finish(prep["right"], r_index)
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
        pose[f"{side}LowerArm"] = (B.rx(res["theta"]), np.zeros(3))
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
        pose["LeftLowerArm"] = (B.rx((1 - w) * free["theta"] + w * contact["theta"]), np.zeros(3))
        qh = B.slerp(B.quat_of(np.eye(3)), B.quat_of(contact["hand_local"]), w)
        pose["LeftHand"] = (B.mat_of(qh), np.zeros(3))

    # ---- diagnostics ----
    def weapon_world(self, frames):
        return gfk.weapon_world(frames, self.grip, self.body)

    def evaluate(self, pose):
        """(frames, weapon frame, min clearance, normal at the worst point, floor margin, index, primitive)."""
        frames = B.fk(pose, self.body)
        rep = gfk.clearance_report(frames, self.weapon, self.grip, self.two, self.body)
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


def solve(spec, previous=None, length=None):
    """Bakes a spec. Returns (clip dict for gen_player_anims, report dict, frame data list)."""
    motion = Motion(spec, previous)
    solver = Solver(spec, motion)
    n = max(2, round(motion.length * gen.FPS) + 1)
    us = [f / (n - 1) for f in range(n)]
    states = [motion.state_at(u) for u in us]
    offsets = [np.zeros(3) for _ in range(n)]
    if spec.get("left_free_roll"):
        solver.left_psi = solver.pick_psis(states)
    results = None
    for sweep in range(CLEARANCE_PASSES):
        preps = [solver.prepare(st, offsets[i], idx=i) for i, st in enumerate(states)]
        cont = float(spec.get("arm_continuity", 1.0))  # optional: scales the Viterbi elbow / wrist travel penalties
        ridx = viterbi([p["right"] for p in preps], motion.loop, cont)
        k = len(preps[0]["right"]["cands"])
        dummy = dict(elbows=np.zeros((k, 3)), costs=np.zeros(k), wquats=np.tile(np.array([1.0, 0, 0, 0]), (k, 1)))
        lsets = [p["left"] if p["left"] is not None else dummy for p in preps]
        lidx = viterbi(lsets, motion.loop, cont) if any(p["left"] is not None for p in preps) else [0] * n
        results = []
        need = []
        for i, prep in enumerate(preps):
            res = solver.assemble(prep, ridx[i], lidx[i])
            frames, w, c, normal, floor, idx, name = solver.evaluate(res["pose"])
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
        sm = _spread(need)
        offsets = [o + d for o, d in zip(offsets, sm)]
        offsets = [o if float(np.linalg.norm(o)) <= PUSH_CAP else o * (PUSH_CAP / float(np.linalg.norm(o))) for o in offsets]
    # euler pass with continuity
    prev = {}
    keys = []
    rep = dict(solver.report)
    rep.update(frames=n, forearm_min=math.inf, twist_max=0.0, clearance_min=math.inf, floor_min=math.inf, wrist_max=0.0, left_gap_max=0.0,
               reach_clamped=0, pelvis_max=0.0, clearance_worst=("", -1), hilt_push_max=0.0, wrist_flex_max=0.0, wrist_dev_max=0.0)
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
        rep["wrist_flex_max"] = max(rep["wrist_flex_max"], abs(res["right"]["wrist_flex"]))
        rep["wrist_dev_max"] = max(rep["wrist_dev_max"], abs(res["right"]["wrist_dev"]))
        rep["left_gap_max"] = max(rep["left_gap_max"], res["gap"])
        rep["reach_clamped"] += int(res["right"]["clamped"])
        t = res["pose"]["LowerTorso"][1]
        rep["pelvis_max"] = max(rep["pelvis_max"], float(np.linalg.norm(t)))
        rep["hilt_push_max"] = max(rep["hilt_push_max"], float(np.linalg.norm(offsets[i])))
    if motion.loop:
        keys[-1]["pose"] = keys[0]["pose"]
    clip = dict(keys=keys, length=motion.length, loop=motion.loop, mask=solver.mask)
    if spec.get("chain_from"):
        clip["free_root"] = True
    return clip, rep, results


def viterbi(sets, loop=False, cont=1.0):
    """The elbow candidate index of every frame that minimises the summed static cost plus the elbow's travel
    between frames (W_TRANSITION per stud^2): a globally consistent arm path, so a twist takes the short way and
    a pose cannot be trapped on the wrong branch. A loop is solved over two periods and the second is kept."""
    seq = list(sets[:-1]) * 2 if loop else list(sets)
    n = len(seq)
    cost = seq[0]["costs"].copy()
    back = []
    for i in range(1, n):
        d = ((seq[i - 1]["elbows"][:, None, :] - seq[i]["elbows"][None, :, :]) ** 2).sum(-1) * (W_TRANSITION * cont)
        dq = np.abs(seq[i - 1]["wquats"] @ seq[i]["wquats"].T).clip(0.0, 1.0)
        d = d + (W_WRIST_STEP * cont) * (np.degrees(2.0 * np.arccos(dq)) / 30.0) ** 2
        tot = cost[:, None] + d
        arg = tot.argmin(axis=0)
        cost = tot[arg, np.arange(tot.shape[1])] + seq[i]["costs"]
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


def blend_to_pose(clip, target_pose, frames=4):
    """Eases the last `frames` frames of a clip onto `target_pose` ({part: values}) so it ends EXACTLY there
    (a transition meets the loop it leads into). Joint rotations are slerped, translations lerped."""
    keys = clip["keys"]
    n = len(keys)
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
    return clip


def blend_from_pose(clip, start_pose, frames=3):
    """Makes a chained attack's FIRST frame exactly `start_pose` (the previous attack's frame at its
    TransitionAt) and eases the next few frames from it onto the solved motion."""
    keys = clip["keys"]
    prev = start_pose
    for i in range(0, frames + 1):
        w = 1.0 - i / (frames + 1)
        w = w * w * (3 - 2 * w)
        pose = {}
        for part, v in keys[i]["pose"].items():
            tv = start_pose.get(part, v)
            r = B.mat_of(B.slerp(B.quat_of(B.euler(*v[:3])), B.quat_of(B.euler(*tv[:3])), w))
            e = B.euler_of(r, prev.get(part, v)[:3])
            pose[part] = tuple(float(x) for x in e) + tuple(float((1 - w) * a + w * b) for a, b in zip(v[3:6], tv[3:6]))
        keys[i]["pose"] = pose
        prev = pose
    return clip


def solve_specs(specs):
    """Solves a list of specs in order (chain_from resolves against earlier ones). {id: (clip, report)}."""
    done = {}
    motions = {}
    out = {}
    for spec in specs:
        prev = motions.get(spec["chain_from"]["spec"]) if spec.get("chain_from") else None
        clip, rep, _ = solve(spec, prev)
        if spec.get("chain_from"):
            pclip = out[spec["chain_from"]["spec"]][0]
            at = spec["chain_from"]["at"] / pclip["length"]
            j = min(range(len(pclip["keys"])), key=lambda k: abs(pclip["keys"][k]["t"] - at))
            blend_from_pose(clip, pclip["keys"][j]["pose"])
        if spec.get("start_pose_from"):  # an entry attack begins exactly on the stance idle's first frame
            blend_from_pose(clip, out[spec["start_pose_from"]][0]["keys"][0]["pose"])
        if spec.get("end_pose_from"):
            target = out[spec["end_pose_from"]][0]["keys"][0]["pose"]
            if spec.get("end_pose_parts") == "upper":  # optional: meet only the upper body (the legs / pelvis belong to the gait)
                target = {k: v for k, v in target.items() if k in ("UpperTorso", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand")}
            blend_to_pose(clip, target)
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
              f"pelvis={rep['pelvis_max']:.2f} push={rep['hilt_push_max']:.2f}")
    print(f"wrote {len(solved)} clips to {out_dir}")


if __name__ == "__main__":
    main()
