"""Anatomical arm model for keyframed clips: keeps each hand exactly where (and how) it was authored and chooses
the rest of the arm the way a human arm can do it.

Per frame and arm, the wrist position W and hand rotation R_h are fixed (they come from the rig's weapon / hand
controls). The elbow is a HINGE (flexion about the upper arm's X axis, 0..150 degrees, never hyperextended); the
forearm twists about its own axis (pronation, about +-85 degrees from the rest palm-in pose); the shoulder can turn
the upper arm about its own axis (about +-90). For a given W the flexion is fixed by the distance shoulder -> wrist,
and the only free choice is the SWIVEL of the elbow round the shoulder-wrist line. Every swivel candidate gets a
cost (wrist bend, pronation, shoulder twist, arm-into-body clearance) and one dynamic-programming pass picks the
smoothest low-cost swivel path. The pronation is taken by the forearm, so the wrist only bends (flex / deviation).

Used by tools/mocap_retarget.py (`--rig r15`). The R15 geometry is r15_body.py's exact rig."""

import math

import numpy as np

import r15_body as B

FLEX_MAX = 150.0
PRONATION_SOFT, PRONATION_MAX = 60.0, 85.0
SHOULDER_SOFT, SHOULDER_MAX = 60.0, 88.0
WRIST_FLEX_SOFT, WRIST_FLEX_MAX = 45.0, 70.0
WRIST_DEV_SOFT, WRIST_DEV_MAX = 20.0, 32.0
# Upper-arm elevation (degrees from hanging, 90 = horizontal), measured against the TORSO's down axis (the shoulder
# joint's frame: a world-down measure misses arms raised over a torso pitched into a lunge). R15 has no clavicle, so an
# arm raised far above the shoulder deforms it (owner, 2026-10-09). Free below ELEV_SOFT, a gentle cost up to
# ELEV_MAX, strong above it. The hand stays where it was keyed: only the elbow swivel can trade elevation away.
ELEV_SOFT, ELEV_MAX = 95.0, 110.0
ELEV_W_SOFT, ELEV_W_HARD = 1.0, 40.0  # cost per (10 degrees over the limit)^2
CLEAR_MARGIN = 0.12  # studs between an arm capsule and the torso / pelvis / head
SWIVEL_STEP = 5.0  # degrees
SMOOTH = 0.6
# After the dynamic-programming pass picks a swivel and a hand roll per frame (on a 5 / 15 degree grid), both are
# low-pass filtered over neighbouring frames and the arm is rebuilt at the exact filtered values, so near-equal
# neighbouring choices no longer make the arms pop frame to frame (owner: the two-hand clips looked choppy).
SMOOTH_SIGMA_FRAMES = 1.5  # cost per (10 degrees of swivel change per frame)^2
BODY_PRIMS = ("torso", "pelvis", "head")


def unit(v):
    return v / np.linalg.norm(v)


def axis_angle(axis, deg):
    return B.axis_angle(unit(axis), deg)


def shortest_arc(a, b):
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.999999:
        perp = np.cross(a, [1.0, 0.0, 0.0])
        if np.linalg.norm(perp) < 1e-6:
            perp = np.cross(a, [0.0, 0.0, 1.0])
        return B.axis_angle(unit(perp), 180.0)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1.0 + c)


def twist_y(r):
    q = B.quat_of(r)
    t = math.degrees(2.0 * math.atan2(q[2], q[0]))
    return ((t + 180.0) % 360.0) - 180.0


def swing_angles(r):
    """(flexion, deviation) degrees of a hand rotation relative to its forearm, as tools/clip_check.py measures
    them (Ry(twist) Rz(flexion) Rx(deviation): the palm faces +-X, so flexion turns about Z)."""
    flex = math.degrees(math.asin(max(-1.0, min(1.0, r[1][0]))))
    dev = math.degrees(math.atan2(-r[1][2], r[1][1]))
    return flex, dev


def over(v, soft, hard, w_soft=1.0, w_hard=40.0):
    a = abs(v)
    return w_soft * (a / max(soft, 1e-6)) ** 2 * 0.25 + w_hard * (max(0.0, a - hard) / 10.0) ** 2


ROLL_STEP = 15.0
# Owner (2026-10-09): the wrist must not wander. The roll about the blade stays within 30 degrees of the authored hold,
# or of the same hold with the other edge leading (a half turn), never anything in between.
ROLLS = (0.0, 30.0, 330.0, 150.0, 180.0, 210.0)
ROLL_SMOOTH = 3.0  # cost per (15 degrees of roll change per frame)^2: the hold changes only when it must
ANCHOR_W = 20.0  # cost per (10 degrees of arm difference from an anchor pose)^2  # cost per (30 degrees of roll change per frame)^2
LOCK_TOL = 0.0  # in a locked (edge-leading) frame only the authored roll or its half turn are allowed


REACH_TOL = 1e-5  # six-decimal saved matrix/pose tolerance, not a permissible hand-contact gap


def wrist_reach(side, frames, wrist):
    """Requested distance and exact shoulder-to-wrist bounds for the R15 elbow hinge."""
    offset = np.asarray(B.BODY_EXACT["offset"][side + "LowerArm"], float)
    dx, uy = offset[0], -offset[1]
    fore = -float(B.BODY_EXACT["offset"][side + "Hand"][1])
    lo = math.sqrt(dx * dx + uy * uy + fore * fore + 2.0 * uy * fore * math.cos(math.radians(FLEX_MAX)))
    hi = math.sqrt(dx * dx + (uy + fore) ** 2)
    distance = float(np.linalg.norm(np.asarray(wrist) - frames[side + "UpperArm"][1]))
    return distance, lo, hi


def anchor_candidate(side, frames, reference, *, hands=None, rel=None):
    """Literal reference FK state for the hard DP constraint; goal residual is reported, never hidden."""
    ua, la, ha = (np.asarray(reference[k], float) for k in ("UpperArm", "LowerArm", "Hand"))
    for matrix in (ua, la, ha):
        if not np.allclose(matrix.T @ matrix, np.eye(3), atol=2e-5) or abs(float(np.linalg.det(matrix)) - 1.0) > 2e-5:
            raise ValueError(f"{side} anchor has invalid rigid joint rotation")
    rt = frames["UpperTorso"][0]
    ru, rf, rh = rt @ ua, rt @ ua @ la, rt @ ua @ la @ ha
    shoulder = frames[side + "UpperArm"][1]
    offset = np.asarray(B.BODY_EXACT["offset"][side + "LowerArm"], float)
    fore_offset = np.asarray(B.BODY_EXACT["offset"][side + "Hand"], float)
    wrist = shoulder + ru @ offset + rf @ fore_offset
    distance, lo, hi = wrist_reach(side, frames, wrist)
    if distance < lo - REACH_TOL or distance > hi + REACH_TOL:
        raise ValueError(f"{side} anchor FK wrist reach {distance:.6f} outside [{lo:.6f}, {hi:.6f}]")
    dx, uy, fore = offset[0], -offset[1], -fore_offset[1]
    cosine = (distance * distance - dx * dx - uy * uy - fore * fore) / (2.0 * uy * fore)
    th = math.degrees(math.acos(max(-1.0, min(1.0, cosine))))
    palm = wrist + rh @ np.asarray(B.BODY_EXACT["grip_from_wrist"], float)
    if hands is not None:
        target = np.asarray(hands[side], float)
        delta = np.asarray(hands["R"], float).T @ rh @ rel
        psi = math.degrees(math.atan2(delta[0, 2], delta[0, 0]))
    else:
        rotation, position = frames[side + "Hand"]
        target = position + rotation @ np.asarray(B.BODY_EXACT["grip_from_wrist"], float)
        psi = 0.0
    fl, dv = swing_angles(ha)
    # No choice exists at this frame: zero constraint cost, with actual anatomical statistics rather than a clone.
    return dict(phi=0.0, psi=psi, ru=ru, rf=rf, rh=rh, cost=0.0,
                p=twist_y(la), sh=twist_y(ua), fl=fl, dv=dv, th=th,
                reach=distance - hi, anchor_target_residual=float(np.linalg.norm(palm - target)),
                local_quats=[B.quat_of(r) for r in (ua, la, ha)])


def arm_candidates(side, frames, prims, w=None, rh=None, phis=None, *, strict_reach=False):
    off = B.BODY_EXACT["offset"]
    d_u = np.array(off[f"{side}LowerArm"], float)
    fore = -float(off[f"{side}Hand"][1])
    rt, _ = frames["UpperTorso"]
    s = frames[f"{side}UpperArm"][1]
    w = frames[f"{side}Hand"][1] if w is None else w
    rh = frames[f"{side}Hand"][0] if rh is None else rh
    up_len = float(np.linalg.norm(d_u))
    sw = w - s
    L = float(np.linalg.norm(sw))
    if strict_reach:
        _, lo, hi = wrist_reach(side, frames, w)
        if L < lo - REACH_TOL or L > hi + REACH_TOL:
            return []
    # |d_u + Rx(th)(0,-F,0)|^2 = dx^2 + (uy + F cos th)^2 + (F sin th)^2 with uy = -d_u.y
    dx, uy = d_u[0], -d_u[1]
    c = (L * L - dx * dx - uy * uy - fore * fore) / (2.0 * uy * fore)
    th = math.degrees(math.acos(max(math.cos(math.radians(FLEX_MAX)), min(1.0, c))))
    v = d_u + B.rx(th) @ np.array([0.0, -fore, 0.0])
    a0 = shortest_arc(v, sw)
    n = unit(sw)
    out = []
    for phi in phis if phis is not None else (-180.0 + k * SWIVEL_STEP for k in range(int(360 / SWIVEL_STEP))):
        ru = axis_angle(n, phi) @ a0
        rf0 = ru @ B.rx(th)
        p = twist_y(rf0.T @ rh)
        rf = rf0 @ B.ry(p)
        r_w = rf.T @ rh  # residual hand twist (the Ry of the clip_check decomposition) also goes to the forearm
        p2 = math.degrees(math.atan2(-r_w[2][0], r_w[0][0]))
        rf = rf @ B.ry(p2)
        p += p2
        fl, dv = swing_angles(rf.T @ rh)
        sh = twist_y(rt.T @ ru)
        cost = over(fl, WRIST_FLEX_SOFT, WRIST_FLEX_MAX) + over(dv, WRIST_DEV_SOFT, WRIST_DEV_MAX)
        cost += over(p, PRONATION_SOFT, PRONATION_MAX) + over(sh, SHOULDER_SOFT, SHOULDER_MAX)
        elev = math.degrees(math.acos(max(-1.0, min(1.0, -float((rt.T @ ru @ np.array([0.0, -1.0, 0.0]))[1])))))
        cost += ELEV_W_SOFT * (max(0.0, elev - ELEV_SOFT) / 10.0) ** 2 + ELEV_W_HARD * (max(0.0, elev - ELEV_MAX) / 10.0) ** 2
        e = s + ru @ d_u
        mid_u = s + ru @ np.array([d_u[0], d_u[1] * 0.5, 0.0])
        for pt, rad in ((e, 0.36), (mid_u, 0.4), (e + rf @ np.array([0.0, -fore * 0.5, 0.0]), 0.32)):
            for prim in prims:
                if prim[0] in BODY_PRIMS:
                    d, _ = B.signed_distance(pt, prim)
                    gap = d - rad
                    if gap < CLEAR_MARGIN:
                        cost += 30.0 * ((CLEAR_MARGIN - gap) / 0.1) ** 2
        out.append(dict(phi=phi, ru=ru, rf=rf, rh=rh, cost=cost, p=p, sh=sh, fl=fl, dv=dv, th=th, reach=L - up_len - fore))
    return out


def _smooth_deg(values, sigma, loop):
    """Gaussian low-pass of an angle sequence (degrees), unwrapped first so +179 / -179 neighbours average sensibly."""
    v = np.degrees(np.unwrap(np.radians(np.asarray(values, float))))
    n = len(v)
    if n < 3 or sigma <= 0:
        return v
    r = int(math.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    if loop:
        ext = np.concatenate([v[-r - 1 : -1] - (v[-1] - v[0]), v, v[1 : r + 1] + (v[-1] - v[0])])
    else:
        ext = np.concatenate([np.full(r, v[0]), v, np.full(r, v[-1])])
    return np.convolve(ext, k, mode="valid")


def _dp(cands, trans):
    n = len(cands)
    acc = np.array([c["cost"] for c in cands[0]])
    back = []
    for i in range(1, n):
        tot = acc[:, None] + (trans(i) if callable(trans) else trans)
        j = np.argmin(tot, axis=0)
        back.append(j)
        acc = tot[j, np.arange(len(cands[i]))] + np.array([c["cost"] for c in cands[i]])
        if not np.isfinite(acc).any():
            return None
    idx = [int(np.argmin(acc))]
    for j in reversed(back):
        idx.append(int(j[idx[-1]]))
    idx.reverse()
    return idx


def _joint_transition(previous, current, *, limit=25.0, peak_only=False):
    """Score the rotations actually exported, rather than coordinates in a moving swivel basis."""
    qa = np.asarray([c["local_quats"] for c in previous])
    qb = np.asarray([c["local_quats"] for c in current])
    cost = np.zeros((len(previous), len(current)))
    peak = np.zeros_like(cost)
    for joint in range(3):
        dots = np.clip(np.abs(qa[:, joint] @ qb[:, joint].T), 0.0, 1.0)
        degrees = np.degrees(2.0 * np.arccos(dots))
        peak = np.maximum(peak, degrees)
        cost += SMOOTH * (degrees / 10.0) ** 2
        cost += 400.0 * (np.maximum(0.0, degrees - 25.0) / 10.0) ** 2
    if peak_only:
        return peak
    if limit is not None:
        cost[peak > limit + 1e-8] = np.inf
    psia = np.asarray([c["psi"] for c in previous])
    psib = np.asarray([c["psi"] for c in current])
    dpsi = (psia[:, None] - psib[None, :] + 180.0) % 360.0 - 180.0
    return cost + ROLL_SMOOTH * (dpsi / 15.0) ** 2


def solve(poses, loop=False, weapon=None, *, joint_continuity=False):
    """poses: [{part: (rx, ry, rz, tx, ty, tz)}] (the retarget output) -> the same with both arms re-chosen.

    joint_continuity opts into actual local-joint transitions with a 25-degree edge limit and no scalar filtering.
    Anchored graph conflicts raise with frame/peak diagnostics; unanchored conflicts retain the diagnostic fallback.

    weapon = dict(r_rel=3x3, locked=set of frame indices) makes the right hand's ROLL about the blade axis a free
    choice too: a symmetric blade looks the same rolled, so the hand may hold it whichever way is most natural,
    except in `locked` frames (the strike), where only the authored roll or its half turn keep an edge leading."""
    mats = [B.pose_mats(p) for p in poses]
    frames = [B.fk(m) for m in mats]
    prims = [B.primitives_world(f) for f in frames]
    report = {}
    psis_out = [0.0] * len(poses)
    gfw = np.array(B.BODY_EXACT["grip_from_wrist"], float)
    for side in ("Right", "Left"):
        hands = (weapon or {}).get("hands")  # two-handed: both hands come from the weapon's pose, not the rig
        two = hands is not None and side in hands[0]
        rolls = [0.0]
        if two and side == "Left":
            rolls = [k * ROLL_STEP for k in range(int(360 / ROLL_STEP))]
        elif side == "Right" and weapon is not None:
            rolls = [k * ROLL_STEP for k in range(int(360 / ROLL_STEP))] if weapon.get("roll_mode") == "free" else list(ROLLS)
        cands = []
        reach_attempts = []
        for i, (f, pr) in enumerate(zip(frames, prims)):
            row = []
            attempts = []

            def candidates(w=None, rh=None):
                if joint_continuity:
                    attempts.append(wrist_reach(side, f, f[side + "Hand"][1] if w is None else w)[0])
                return arm_candidates(side, f, pr, w, rh, strict_reach=joint_continuity)

            rh0, w0 = f[f"{side}Hand"]
            if two:  # the hand on the hilt: weapon rotation, this hand's grip point and its hold
                h = hands[i]
                r_w = np.asarray(h["R"], float)
                rel = np.asarray(weapon["rel"][side], float)
                rh0 = r_w @ rel.T
                w0 = np.asarray(h[side], float) - rh0 @ gfw
            for psi in rolls:
                # A fixed right hold has only one legal roll; omit duplicate illegal candidates in opt-in mode.
                if joint_continuity and side == "Right" and weapon is not None and psi and (weapon.get("fixed") is True or i in weapon.get("fixed", ())):
                    continue
                if two:
                    locked_here = side == "Right" and (i in weapon["locked"]) and min(abs(((psi - c0 + 180.0) % 360.0) - 180.0) for c0 in (0.0, 180.0)) > 15.0
                    fixed = weapon.get("fixed") is True or i in weapon.get("fixed", ())
                    rh = r_w @ B.ry(psi) @ rel.T
                    if side == "Left" and h.get("LeftWeight", 1.0) < 1.0:  # easing off / onto the hilt: the hold eases in from the body's own hand (else the free wrist stays wrung round the grip)
                        rh = B.mat_of(B.slerp(B.quat_of(f["LeftHand"][0]), B.quat_of(rh), h["LeftWeight"]))
                    cs = candidates(np.asarray(h[side], float) - rh @ gfw, rh)
                    if locked_here or (fixed and psi and side == "Right"):  # the left hold has no keyed roll: free, held steady by ROLL_SMOOTH and the anchors
                        for c in cs:
                            c["cost"] = np.inf if joint_continuity else 1e9
                    for c in cs:
                        c["psi"] = psi
                    row.extend(cs)
                    continue
                if psi:
                    fixed = weapon.get("fixed") is True or i in weapon.get("fixed", ())
                    if fixed or (i in weapon["locked"] and min(abs(((psi - c0 + 180.0) % 360.0) - 180.0) for c0 in (0.0, 180.0)) > 15.0):  # strike: an edge leads, within 15 degrees
                        bad = candidates()
                        for c in bad:
                            c["cost"] = np.inf if joint_continuity else 1e9
                            c["psi"] = psi
                        row.extend(bad)
                        continue
                    r_rel = np.asarray(weapon["r_rel"], float)
                    grip = w0 + rh0 @ gfw
                    rh = rh0 @ r_rel @ B.ry(psi) @ r_rel.T
                    w = grip - rh @ gfw
                    cs = candidates(w, rh)
                else:
                    cs = candidates()
                for c in cs:
                    c["psi"] = psi
                row.extend(cs)
            cands.append(row)
            reach_attempts.append(attempts)
        anchors = (weapon or {}).get("anchors", {})
        for i, ref in anchors.items():  # meet a given arm pose here (the idle, or a chained predecessor's frame)
            if 0 <= i < len(cands) and ref.get(side):
                rt = frames[i]["UpperTorso"][0]
                ua, la, ha = (np.asarray(ref[side][k], float) for k in ("UpperArm", "LowerArm", "Hand"))
                if joint_continuity:
                    try:
                        cands[i] = [anchor_candidate(side, frames[i], ref[side],
                                                    hands=hands[i] if two else None,
                                                    rel=np.asarray(weapon["rel"][side], float) if two else None)]
                    except ValueError as exc:
                        raise ValueError(f"Frame {i}: {exc}") from exc
                    continue
                for c in cands[i]:
                    d = B.angle_of(ua.T @ (rt.T @ c["ru"])) + B.angle_of(la.T @ (c["ru"].T @ c["rf"])) + B.angle_of(ha.T @ (c["rf"].T @ c["rh"]))
                    c["cost"] += ANCHOR_W * (d / 10.0) ** 2
        if joint_continuity:
            for i, row in enumerate(cands):
                if not any(np.isfinite(c["cost"]) for c in row):
                    _, lo, hi = wrist_reach(side, frames[i], frames[i][side + "Hand"][1])
                    attempted = reach_attempts[i]
                    span = f"{min(attempted):.6f}..{max(attempted):.6f}" if attempted else "no legal hold"
                    raise ValueError(f"Frame {i} {side}: no reachable legal wrist target; attempted {span}, bounds [{lo:.6f}, {hi:.6f}]")
        phis = np.array([c["phi"] for c in cands[0]])
        psis = np.array([c["psi"] for c in cands[0]])
        dphi = (phis[:, None] - phis[None, :] + 180.0) % 360.0 - 180.0
        dpsi = (psis[:, None] - psis[None, :] + 180.0) % 360.0 - 180.0
        trans = SMOOTH * (dphi / 10.0) ** 2 + ROLL_SMOOTH * (dpsi / 15.0) ** 2 + 400.0 * (np.maximum(0.0, np.abs(dpsi) - 15.0) / 15.0) ** 2
        if joint_continuity:
            for i, row in enumerate(cands):
                rt = frames[i]["UpperTorso"][0]
                for c in row:
                    c["local_quats"] = [B.quat_of(r) for r in (rt.T @ c["ru"], c["ru"].T @ c["rf"], c["rf"].T @ c["rh"])]
            trans = lambda i: _joint_transition(cands[i - 1], cands[i])
        idx = _dp(cands, trans)
        continuity_peak = None
        if joint_continuity and idx is None:
            # The key targets can require more rotation than the limit. Report that graph conflict explicitly.
            best_peak = np.asarray([0.0 if np.isfinite(c["cost"]) else np.inf for c in cands[0]])
            for i in range(1, len(cands)):
                edges = _joint_transition(cands[i - 1], cands[i], peak_only=True)
                best_peak = np.min(np.maximum(best_peak[:, None], edges), axis=0)
                best_peak[[not np.isfinite(c["cost"]) for c in cands[i]]] = np.inf
            continuity_peak = float(np.min(best_peak))
            if any(ref.get(side) for ref in anchors.values()):
                anchor_frames = sorted(i for i, ref in anchors.items() if ref.get(side))
                raise ValueError(f"{side} anchored continuity has no <=25-degree/frame path; anchor frames {anchor_frames}; minimum peak {continuity_peak:.6f} degrees")
            idx = _dp(cands, lambda i: _joint_transition(cands[i - 1], cands[i], limit=None))
        if joint_continuity:
            # Scalar swivel filtering can cross a pronation/decomposition branch. Keep the validated DP candidates.
            chosen = [cands[i][ci] for i, ci in enumerate(idx)]
        else:
            # smooth the chosen swivel and roll, then rebuild each arm at the filtered values
            phi_s = _smooth_deg([cands[i][ci]["phi"] for i, ci in enumerate(idx)], SMOOTH_SIGMA_FRAMES, loop)
            psi_s = _smooth_deg([cands[i][ci]["psi"] for i, ci in enumerate(idx)], SMOOTH_SIGMA_FRAMES, loop)
            chosen = []
            for i, ci in enumerate(idx):
                f, pr = frames[i], prims[i]
                psi = float(psi_s[i])
                fixed = weapon is not None and (weapon.get("fixed") is True or i in weapon.get("fixed", ()))
                if fixed and not (two and side == "Left"):
                    psi = 0.0
                if side == "Right" and weapon is not None and i in weapon.get("locked", ()):  # strike: keep an edge leading
                    near = min((0.0, 180.0, 360.0, -180.0), key=lambda c0: abs(((psi - c0 + 180.0) % 360.0) - 180.0))
                    d = ((psi - near + 180.0) % 360.0) - 180.0
                    psi = near + max(-15.0, min(15.0, d))
                rh0, w0 = f[f"{side}Hand"]
                if two:
                    h = hands[i]
                    r_w = np.asarray(h["R"], float)
                    rel = np.asarray(weapon["rel"][side], float)
                    rh = r_w @ B.ry(psi) @ rel.T
                    if side == "Left" and h.get("LeftWeight", 1.0) < 1.0:  # easing off / onto the hilt: the hold eases in from the body's own hand (else the free wrist stays wrung round the grip)
                        rh = B.mat_of(B.slerp(B.quat_of(f["LeftHand"][0]), B.quat_of(rh), h["LeftWeight"]))
                    w = np.asarray(h[side], float) - rh @ gfw
                elif side == "Right" and weapon is not None and len(rolls) > 1:
                    r_rel = np.asarray(weapon["r_rel"], float)
                    grip = w0 + rh0 @ gfw
                    rh = rh0 @ r_rel @ B.ry(psi) @ r_rel.T
                    w = grip - rh @ gfw
                else:
                    rh, w, psi = rh0, w0, 0.0
                c = arm_candidates(side, f, pr, w, rh, phis=[float(phi_s[i])])[0]
                c["psi"] = psi
                chosen.append(c)
        worst = dict(p=0.0, sh=0.0, fl=0.0, dv=0.0)
        if side == "Right":
            psis_out = [c["psi"] for c in chosen]
        for i, c in enumerate(chosen):
            rt = frames[i]["UpperTorso"][0]
            mats[i][f"{side}UpperArm"] = (rt.T @ c["ru"], mats[i][f"{side}UpperArm"][1])
            mats[i][f"{side}LowerArm"] = (c["ru"].T @ c["rf"], mats[i][f"{side}LowerArm"][1])
            mats[i][f"{side}Hand"] = (c["rf"].T @ c["rh"], mats[i][f"{side}Hand"][1])
            for key in worst:
                worst[key] = max(worst[key], abs(c[key]))
        report[side] = {k: round(v) for k, v in worst.items()}
        if joint_continuity:
            report[side]["continuity_limit_feasible"] = continuity_peak is None
            report[side]["anchor_target_residuals"] = {str(i): row[0]["anchor_target_residual"] for i, row in enumerate(cands) if len(row) == 1 and "anchor_target_residual" in row[0]}
            if continuity_peak is not None:
                report[side]["minimum_peak_joint_step"] = continuity_peak
    out, prev = [], {}
    for p, m in zip(poses, mats):
        q = dict(p)
        for part in ("RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand"):
            e = B.euler_of(m[part][0], prev.get(part))
            prev[part] = e
            q[part] = (e[0], e[1], e[2]) + tuple(p[part][3:6])
        out.append(q)
    arms = [dict({side: {k: m[f"{side}{k}"][0].tolist() for k in ("UpperArm", "LowerArm", "Hand")} for side in ("Right", "Left")}, psi=psi) for m, psi in zip(mats, psis_out)]
    return out, report, arms
