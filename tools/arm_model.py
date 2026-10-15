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

import copy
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


def arm_candidates(side, frames, prims, w=None, rh=None, phis=None, *, strict_reach=False, score_clearance=True):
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
        if score_clearance:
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


def _joint_transition(previous, current, *, limit=25.0, peak_only=False, arrays=None):
    """Score the rotations actually exported, rather than coordinates in a moving swivel basis."""
    qa = np.asarray([c["local_quats"] for c in previous]) if arrays is None else arrays[0]
    qb = np.asarray([c["local_quats"] for c in current]) if arrays is None else arrays[1]
    cost = np.zeros((len(previous), len(current)))
    peak = np.zeros_like(cost)
    for joint in range(3):
        dot = qa[:, joint] @ qb[:, joint].T if arrays is None else np.einsum("ik,jk->ij", qa[:, joint], qb[:, joint], optimize=False)
        dots = np.clip(np.abs(dot), 0.0, 1.0)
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


SUPPORT_MAX_CANDIDATES = 6912
SUPPORT_TRANSITION_CHUNK = 256
SUPPORT_REFINE_ROUNDS = 6


def support_hands(hands, grip_offset, bounds):
    """Copy hand controls and attach an explicit physical supporting-hand interval in weapon-root space."""
    if not isinstance(bounds, dict) or not all(k in bounds for k in ("min", "max")):
        raise ValueError("support_grip requires explicit min and max physical hilt coordinates")
    if not hands or not all(all(k in h for k in ("R", "Right", "Left")) for h in hands):
        raise ValueError("support_grip requires nonempty two-handed R/Right/Left controls")
    out = []
    for h in hands:
        r = np.asarray(h["R"], float)
        origin = np.asarray(h["Right"], float) - r @ np.asarray(grip_offset, float)
        axis = r[:, 1]
        preferred = bounds.get("preferred", float((np.asarray(h["Left"]) - origin) @ axis))
        out.append(dict(copy.deepcopy(h), LeftGrip=dict(origin=origin.tolist(), axis=axis.tolist(),
                                        min=bounds["min"], max=bounds["max"], preferred=preferred)))
    return out


def support_spec(meta):
    """Validate a declared world-space hilt line; reject ignored or ambiguous metadata."""
    if not isinstance(meta, dict) or not all(k in meta for k in ("origin", "axis", "min", "max", "preferred")):
        raise ValueError("LeftGrip requires origin, axis, min, max and preferred")
    origin, axis = (np.asarray(meta[k], float) for k in ("origin", "axis"))
    lo, hi, preferred = (float(meta[k]) for k in ("min", "max", "preferred"))
    if origin.shape != (3,) or axis.shape != (3,) or not np.isfinite([*origin, *axis, lo, hi, preferred]).all():
        raise ValueError("LeftGrip requires finite origin/axis vectors and min/max/preferred")
    if abs(float(np.linalg.norm(axis)) - 1.0) > 1e-5:
        raise ValueError("LeftGrip axis must be a unit vector")
    if lo > hi or preferred < lo - REACH_TOL or preferred > hi + REACH_TOL:
        raise ValueError("LeftGrip min/max must contain preferred on the physical hilt")
    return dict(origin=origin, axis=unit(axis), min=lo, max=hi, preferred=min(hi, max(lo, preferred)))


def support_seats(spec, shoulder, rh, *, fine=False):
    """Analytic wrist-reachable hilt intervals and a bounded, deterministic elbow/seat sample set."""
    axis = spec["axis"]
    d = spec["origin"] - rh @ np.asarray(B.BODY_EXACT["grip_from_wrist"], float) - shoulder
    center = -float(axis @ d)
    perpendicular2 = max(0.0, float(d @ d) - center * center)
    dummy = {"LeftUpperArm": (np.eye(3), shoulder)}
    _, low, high = wrist_reach("Left", dummy, shoulder)
    if perpendicular2 > high * high:
        return []
    radius = math.sqrt(max(0.0, high * high - perpendicular2))
    intervals = [(max(spec["min"], center - radius), min(spec["max"], center + radius))]
    if perpendicular2 < low * low:
        inner = math.sqrt(low * low - perpendicular2)
        intervals = [(a, min(b, center - inner)) for a, b in intervals] + [(max(a, center + inner), b) for a, b in intervals]
    intervals = [(a, b) for a, b in intervals if a <= b + 1e-10]
    values = []
    for a, b in intervals:
        values.extend((a, b, (a + b) / 2, min(b, max(a, spec["preferred"]))))
    off = B.BODY_EXACT["offset"]
    dx, uy, fore = off["LeftLowerArm"][0], -off["LeftLowerArm"][1], -off["LeftHand"][1]
    for bend in (range(5 if fine > 1 else 10, 150, 5 if fine > 1 else 10) if fine else (20.0, 40.0, 60.0, 85.0, 110.0, 140.0)):
        reach2 = dx * dx + uy * uy + fore * fore + 2 * uy * fore * math.cos(math.radians(bend))
        if reach2 < perpendicular2:
            continue
        delta = math.sqrt(max(0.0, reach2 - perpendicular2))
        for seat in (center - delta, center + delta):
            if any(a - 1e-8 <= seat <= b + 1e-8 for a, b in intervals):
                values.append(min(spec["max"], max(spec["min"], seat)))
    return sorted({round(v, 9) for v in values})


def prune_support(row, *, fine=False):
    """Keep anatomical cost and seat diversity across roll/swivel bins; finite search is not a completeness proof."""
    buckets = {}
    for c in row:
        key = (round(c["psi"] / (ROLL_STEP / 2 if fine > 1 else ROLL_STEP)), int((c["phi"] + 180.0) // (5.0 if fine else 10.0)),
               min(1 if fine > 1 else 2, int(c["seat_fraction"] * (2 if fine > 1 else 3))))
        old = buckets.get(key)
        if old is None or c["cost"] < old["cost"]:
            buckets[key] = c
    selected = [buckets[k] for k in sorted(buckets)]
    if len(selected) > SUPPORT_MAX_CANDIDATES:
        raise ValueError("Supporting-hand candidate budget exceeded")
    return selected


def support_clearance_costs(row, frames, prims):
    """Batch the same three arm clearance samples used by arm_candidates, only for the opt-in search."""
    if not row:
        return
    off = np.asarray(B.BODY_EXACT["offset"]["LeftLowerArm"], float)
    fore = -B.BODY_EXACT["offset"]["LeftHand"][1]
    ru, rf = np.asarray([c["ru"] for c in row]), np.asarray([c["rf"] for c in row])
    shoulder = frames["LeftUpperArm"][1]
    elbows = shoulder + ru @ off
    points = np.stack((elbows, shoulder + ru @ np.array([off[0], off[1] * .5, 0.0]),
                       elbows + rf @ np.array([0.0, -fore * .5, 0.0])), axis=1)
    radii = np.array([.36, .4, .32])
    costs = np.zeros(len(row))
    for prim in prims:
        if prim[0] not in BODY_PRIMS:
            continue
        if prim[1] == "box":
            local = (points - prim[2]) @ prim[3]
            q = np.abs(local) - prim[4]
            distances = np.linalg.norm(np.maximum(q, 0.0), axis=2) + np.minimum(np.max(q, axis=2), 0.0)
        elif prim[1] == "sphere":
            distances = np.linalg.norm(points - prim[2], axis=2) - prim[3]
        else:
            distances = np.asarray([[B.signed_distance(point, prim)[0] for point in ps] for ps in points])
        costs += np.sum(30.0 * (np.maximum(0.0, CLEAR_MARGIN - (distances - radii)) / .1) ** 2, axis=1)
    for c, cost in zip(row, costs):
        c["cost"] += float(cost)


def support_row(frames, prims, controls, rel, spec, *, fine=False, seeds=()):
    if controls.get("LeftWeight", 1.0) != 1.0:
        raise ValueError("LeftGrip requires full supporting-hand contact (LeftWeight=1)")
    row = []
    roll_step = ROLL_STEP / 2 if fine > 1 else ROLL_STEP
    for psi in (k * roll_step for k in range(int(360 / roll_step))):
        rh = np.asarray(controls["R"]) @ B.ry(psi) @ rel.T
        seats = support_seats(spec, frames["LeftUpperArm"][1], rh, fine=fine)
        seats = sorted(set(seats + [s for s in seeds if spec["min"] <= s <= spec["max"]]))
        for seat in seats:
            target = spec["origin"] + spec["axis"] * seat
            wrist = target - rh @ np.asarray(B.BODY_EXACT["grip_from_wrist"])
            for c in arm_candidates("Left", frames, prims, wrist, rh, strict_reach=True, score_clearance=False):
                c.update(seat=seat, psi=psi, target_palm=target,
                         seat_fraction=(seat - spec["min"]) / max(1e-12, spec["max"] - spec["min"]))
                c["cost"] += .5 * ((seat - spec["preferred"]) / .3) ** 2
                row.append(c)
    support_clearance_costs(row, frames, prims)
    return prune_support(row, fine=fine)


def support_dp(cands, limit, *, minimax=False):
    """Exact DP over the retained finite graph, streaming transition blocks to bound memory."""
    acc = np.asarray([0.0 if minimax else c["cost"] for c in cands[0]])
    back = []
    reachable = np.isfinite(acc)
    first_disconnect = None
    quats = [np.asarray([c["local_quats"] for c in row]) for row in cands]
    seats = [np.asarray([c["seat"] for c in row]) for row in cands]
    for i in range(1, len(cands)):
        previous, current = cands[i - 1], cands[i]
        next_acc = np.full(len(current), np.inf)
        next_reachable = np.zeros(len(current), dtype=bool)
        parent = np.zeros(len(current), dtype=int)
        for j in range(0, len(current), SUPPORT_TRANSITION_CHUNK):
            block = current[j:j + SUPPORT_TRANSITION_CHUNK]
            edges = _joint_transition(previous, block, limit=limit, peak_only=minimax,
                                      arrays=(quats[i - 1], quats[i][j:j + len(block)]))
            if minimax:
                next_reachable[j:j + len(block)] = np.any(reachable[:, None] & (edges <= limit + 1e-8), axis=0)
            else:
                edges += 2.0 * ((seats[i - 1][:, None] - seats[i][j:j + len(block)][None, :]) / .1) ** 2
            total = np.maximum(acc[:, None], edges) if minimax else acc[:, None] + edges
            indices = np.argmin(total, axis=0)
            values = total[indices, np.arange(len(block))]
            if not minimax:
                values += np.asarray([c["cost"] for c in block])
            next_acc[j:j + len(block)] = values
            parent[j:j + len(block)] = indices
        acc = next_acc
        back.append(parent)
        if minimax:
            reachable = next_reachable
            if not reachable.any() and first_disconnect is None:
                first_disconnect = [i - 1, i]
        if not np.isfinite(acc).any():
            return None
    idx = [int(np.argmin(acc))]
    for parent in reversed(back):
        idx.append(int(parent[idx[-1]]))
    path = list(reversed(idx))
    if minimax:
        peaks = [float(_joint_transition([cands[i-1][path[i-1]]], [cands[i][path[i]]], peak_only=True)[0, 0]) for i in range(1, len(path))]
        edge = int(np.argmax(peaks)) + 1 if peaks else 0
        return dict(minimum_peak=float(np.min(acc)), path=path, first_disconnect=first_disconnect,
                    bottleneck=[max(0, edge - 1), edge], peaks=peaks)
    return path


def joint_diagnostic_state(side, candidate, frames, authored_goal=None):
    """FK evidence for a failed finite joint graph; never an exported fallback pose."""
    c = candidate
    shoulder = frames[side + "UpperArm"][1]
    elbow = shoulder + c["ru"] @ np.asarray(B.BODY_EXACT["offset"][side + "LowerArm"])
    wrist = elbow + c["rf"] @ np.asarray(B.BODY_EXACT["offset"][side + "Hand"])
    palm = wrist + c["rh"] @ np.asarray(B.BODY_EXACT["grip_from_wrist"])
    local = (frames["UpperTorso"][0].T @ c["ru"], c["ru"].T @ c["rf"], c["rf"].T @ c["rh"])
    result = dict(shoulder=shoulder.tolist(), actual_elbow=elbow.tolist(), actual_wrist=wrist.tolist(),
                  actual_palm=palm.tolist(), wrist_reach=wrist_reach(side, frames, wrist)[0],
                  local_matrices={k: r.tolist() for k, r in zip(("UpperArm", "LowerArm", "Hand"), local)},
                  phi=float(c["phi"]), psi=float(c["psi"]), elbow_flexion=float(c["th"]),
                  anatomy={k: float(c[k]) for k in ("p", "sh", "fl", "dv")},
                  anchor="anchor_target_residual" in c)
    if authored_goal is not None:
        goal = np.asarray(authored_goal)
        target_wrist = goal - c["rh"] @ np.asarray(B.BODY_EXACT["grip_from_wrist"])
        result.update(authored_goal=goal.tolist(), target_wrist=target_wrist.tolist(),
                      target_wrist_reach=wrist_reach(side, frames, target_wrist)[0],
                      authored_goal_residual=float(np.linalg.norm(palm - goal)))
    return result


def support_state(candidate, frames, spec, authored_goal):
    """Auditable physical target and FK result; anchors retain and label inherited contact residuals."""
    c = candidate
    wrist = frames["LeftUpperArm"][1] + c["ru"] @ np.asarray(B.BODY_EXACT["offset"]["LeftLowerArm"]) + c["rf"] @ np.asarray(B.BODY_EXACT["offset"]["LeftHand"])
    palm = wrist + c["rh"] @ np.asarray(B.BODY_EXACT["grip_from_wrist"])
    elevation = math.degrees(math.acos(np.clip(-float((frames["UpperTorso"][0].T @ c["ru"] @ np.array([0., -1., 0.]))[1]), -1., 1.)))
    return dict(seat=float(c["seat"]), preferred=spec["preferred"],
                target=c["target_palm"].tolist(), actual_palm=palm.tolist(), actual_wrist=wrist.tolist(),
                shoulder=frames["LeftUpperArm"][1].tolist(), wrist_reach=wrist_reach("Left", frames, wrist)[0],
                elbow_flexion=c["th"], shoulder_elevation=elevation,
                anatomy={k: float(c[k]) for k in ("p", "sh", "fl", "dv")},
                contact_residual=float(np.linalg.norm(palm - c["target_palm"])),
                authored_goal_residual=float(np.linalg.norm(palm - np.asarray(authored_goal))),
                anchor="anchor_target_residual" in c, psi=c["psi"], phi=c["phi"],
                origin=spec["origin"].tolist(), axis=spec["axis"].tolist(), min=spec["min"], max=spec["max"])


def solve(poses, loop=False, weapon=None, *, joint_continuity=False, joint_step_limit=25.0):
    """poses: [{part: (rx, ry, rz, tx, ty, tz)}] (the retarget output) -> the same with both arms re-chosen.

    joint_continuity opts into actual local-joint transitions with a 25-degree edge limit and no scalar filtering.
    Anchored graph conflicts raise with frame/peak diagnostics; unanchored conflicts retain the diagnostic fallback.

    weapon = dict(r_rel=3x3, locked=set of frame indices) makes the right hand's ROLL about the blade axis a free
    choice too: a symmetric blade looks the same rolled, so the hand may hold it whichever way is most natural,
    except in `locked` frames (the strike), where only the authored roll or its half turn keep an edge leading."""
    raw_hands = (weapon or {}).get("hands")
    coupled = bool(raw_hands and any("LeftGrip" in h for h in raw_hands))
    if raw_hands is not None and len(raw_hands) != len(poses):
        raise ValueError("Hand frame count must equal pose frame count")
    if coupled and (not joint_continuity or not all("LeftGrip" in h and "Left" in h for h in raw_hands)):
        raise ValueError("LeftGrip requires joint_continuity and metadata/Left targets on every frame")
    limit = float(joint_step_limit)
    if not math.isfinite(limit) or limit <= 0:
        raise ValueError("joint_step_limit must be finite and positive")
    if not joint_continuity and limit != 25.0:
        raise ValueError("joint_step_limit requires joint_continuity")
    # Inputs are read only. The supporting line follows the Right pose actually solved, including anchor residuals.
    support_specs, support_controls, support_chosen = [], [], []
    right_chosen = None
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
        support = coupled and side == "Left"
        if support:
            for i, h in enumerate(raw_hands):
                spec = support_spec(h["LeftGrip"])
                source_r = np.asarray(h["R"], float)
                rc = right_chosen[i]
                actual_r = rc["rh"] @ np.asarray(weapon["rel"]["Right"])
                wrist = frames[i]["RightUpperArm"][1] + rc["ru"] @ np.asarray(B.BODY_EXACT["offset"]["RightLowerArm"]) + rc["rf"] @ np.asarray(B.BODY_EXACT["offset"]["RightHand"])
                actual_palm = wrist + rc["rh"] @ gfw
                spec["origin"] = actual_palm + actual_r @ source_r.T @ (spec["origin"] - np.asarray(h["Right"]))
                spec["axis"] = unit(actual_r @ source_r.T @ spec["axis"])
                support_specs.append(spec)
                support_controls.append(dict(h, R=actual_r.tolist(), Left=(spec["origin"] + spec["axis"] * spec["preferred"]).tolist()))
        cands = []
        reach_attempts = []
        for i, (f, pr) in enumerate(zip(frames, prims)):
            row = []
            attempts = []
            if support:
                cands.append(support_row(f, pr, support_controls[i], np.asarray(weapon["rel"]["Left"]), support_specs[i]))
                reach_attempts.append([])
                continue

            def candidates(w=None, rh=None):
                if joint_continuity:
                    attempts.append(wrist_reach(side, f, f[side + "Hand"][1] if w is None else w)[0])
                return arm_candidates(side, f, pr, w, rh, strict_reach=joint_continuity)

            rh0, w0 = f[f"{side}Hand"]
            if two:  # the hand on the hilt: weapon rotation, this hand's grip point and its hold
                h = support_controls[i] if support else hands[i]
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
                                                    hands=(support_controls[i] if support else hands[i]) if two else None,
                                                    rel=np.asarray(weapon["rel"][side], float) if two else None)]
                    except ValueError as exc:
                        raise ValueError(f"Frame {i}: {exc}") from exc
                    if support:
                        c = cands[i][0]
                        spec = support_specs[i]
                        wrist = frames[i]["LeftUpperArm"][1] + c["ru"] @ np.asarray(B.BODY_EXACT["offset"]["LeftLowerArm"]) + c["rf"] @ np.asarray(B.BODY_EXACT["offset"]["LeftHand"])
                        palm = wrist + c["rh"] @ gfw
                        projected = float((palm - spec["origin"]) @ spec["axis"])
                        if projected < spec["min"] - REACH_TOL or projected > spec["max"] + REACH_TOL:
                            raise ValueError(f"Frame {i} Left anchor projected seat {projected:.6f} outside physical hilt bounds")
                        c.update(seat=min(spec["max"], max(spec["min"], projected)), target_palm=spec["origin"] + spec["axis"] * projected,
                                 source_anchor_goal_residual=float(np.linalg.norm(palm - np.asarray(hands[i]["Left"]))))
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
            trans = lambda i: _joint_transition(cands[i - 1], cands[i], limit=limit)
        idx = support_dp(cands, limit) if support else _dp(cands, trans)
        continuity_peak = None
        refinement_history = []
        support_diagnostic = None
        if support and idx is None:
            anchors_for_side = {i for i, ref in anchors.items() if ref.get(side)}
            refined = {}
            for round_index in range(SUPPORT_REFINE_ROUNDS):
                diagnostic = support_dp(cands, limit, minimax=True)
                centers = set(diagnostic["bottleneck"] + (diagnostic["first_disconnect"] or []))
                frames_to_refine = sorted({j for i in centers for j in (i-1, i, i+1)
                                           if 0 <= j < len(cands) and j not in anchors_for_side and refined.get(j, 0) < 2})
                refinement_history.append(dict(round=round_index, minimum_peak=diagnostic["minimum_peak"],
                                               first_disconnect=diagnostic["first_disconnect"], bottleneck=diagnostic["bottleneck"],
                                               frames=frames_to_refine))
                if not frames_to_refine:
                    support_diagnostic = diagnostic
                    break
                print(f"support planner: refine {frames_to_refine}; retained peak {diagnostic['minimum_peak']:.6f}", flush=True)
                for i in frames_to_refine:
                    seeds = [cands[j][diagnostic["path"][j]]["seat"] for j in (max(0, i-1), i, min(len(cands)-1, i+1))]
                    row = support_row(frames[i], prims[i], support_controls[i], np.asarray(weapon["rel"]["Left"]), support_specs[i], fine=refined.get(i, 0) + 1, seeds=seeds)
                    rt = frames[i]["UpperTorso"][0]
                    for candidate in row:
                        candidate["local_quats"] = [B.quat_of(r) for r in (rt.T @ candidate["ru"], candidate["ru"].T @ candidate["rf"], candidate["rf"].T @ candidate["rh"])]
                    cands[i] = row
                for i in frames_to_refine:
                    refined[i] = refined.get(i, 0) + 1
                idx = support_dp(cands, limit)
                if idx is not None:
                    break
        if joint_continuity and idx is None:
            # The key targets can require more rotation than the limit. Report that graph conflict explicitly.
            if support:
                support_diagnostic = support_diagnostic or support_dp(cands, limit, minimax=True)
                continuity_peak = support_diagnostic["minimum_peak"]
            else:
                best_peak = np.asarray([0.0 if np.isfinite(c["cost"]) else np.inf for c in cands[0]])
                reachable = np.isfinite(best_peak)
                back, first_disconnect = [], None
                for i in range(1, len(cands)):
                    edges = _joint_transition(cands[i - 1], cands[i], peak_only=True)
                    total = np.maximum(best_peak[:, None], edges)
                    back.append(np.argmin(total, axis=0))
                    best_peak = np.min(total, axis=0)
                    legal = np.asarray([np.isfinite(c["cost"]) for c in cands[i]])
                    best_peak[~legal] = np.inf
                    reachable = np.any(reachable[:, None] & (edges <= limit + 1e-8), axis=0) & legal
                    if first_disconnect is None and not reachable.any():
                        first_disconnect = [i - 1, i]
                continuity_peak = float(np.min(best_peak))
                diagnostic_path = [int(np.argmin(best_peak))]
                for parent in reversed(back):
                    diagnostic_path.append(int(parent[diagnostic_path[-1]]))
                diagnostic_path.reverse()
                diagnostic_states, diagnostic_steps = [], []
                for i, j in enumerate(diagnostic_path):
                    c = cands[i][j]
                    goal = hands[i][side] if two else None
                    state = joint_diagnostic_state(side, c, frames[i], goal)
                    state["frame"] = i
                    if i:
                        previous = cands[i-1][diagnostic_path[i-1]]
                        angles = [float(np.degrees(2*np.arccos(np.clip(abs(a @ b), 0., 1.))))
                                  for a, b in zip(previous["local_quats"], c["local_quats"])]
                        state["joint_steps"] = dict(zip(("UpperArm", "LowerArm", "Hand"), angles))
                        diagnostic_steps.append(max(angles))
                    diagnostic_states.append(state)
                peak_frame = int(np.argmax(diagnostic_steps)) + 1 if diagnostic_steps else 0
                joint_diagnostic = dict(side=side, minimum_peak=continuity_peak, first_disconnect=first_disconnect,
                                        bottleneck=[max(0, peak_frame - 1), peak_frame], path=diagnostic_path,
                                        candidate_counts=[len(row) for row in cands], states=diagnostic_states,
                                        diagnostic_only=True)
            if any(ref.get(side) for ref in anchors.values()):
                anchor_frames = sorted(i for i, ref in anchors.items() if ref.get(side))
                failure = ValueError(f"{side} anchored continuity has no <={limit:g}-degree/frame path; anchor frames {anchor_frames}; minimum peak {continuity_peak:.6f} degrees" + (" in retained supporting-hand candidate graph (not a physical impossibility proof)" if support else ""))
                if support:
                    failure.support_diagnostic = dict(support_diagnostic, refinement_history=refinement_history,
                                                      candidate_counts=[len(row) for row in cands],
                                                      states=[support_state(cands[i][j], frames[i], support_specs[i], hands[i]["Left"]) for i, j in enumerate(support_diagnostic["path"])])
                else:
                    failure.joint_diagnostic = joint_diagnostic
                raise failure
            if support:
                raise ValueError(f"Left supporting-hand graph has no <={limit:g}-degree/frame path; minimum retained peak {continuity_peak:.6f}")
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
            right_chosen = chosen
        for i, c in enumerate(chosen):
            rt = frames[i]["UpperTorso"][0]
            mats[i][f"{side}UpperArm"] = (rt.T @ c["ru"], mats[i][f"{side}UpperArm"][1])
            mats[i][f"{side}LowerArm"] = (c["ru"].T @ c["rf"], mats[i][f"{side}LowerArm"][1])
            mats[i][f"{side}Hand"] = (c["rf"].T @ c["rh"], mats[i][f"{side}Hand"][1])
            for key in worst:
                worst[key] = max(worst[key], abs(c[key]))
        report[side] = {k: round(v) for k, v in worst.items()}
        if support:
            for i, c in enumerate(chosen):
                support_chosen.append(support_state(c, frames[i], support_specs[i], hands[i]["Left"]))
            report[side]["support_grip"] = support_chosen
            report[side]["candidate_counts"] = [len(row) for row in cands]
            report[side]["candidate_cap"] = SUPPORT_MAX_CANDIDATES
            report[side]["refinement_history"] = refinement_history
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
    if coupled:
        for arm, selected in zip(arms, support_chosen):
            arm["LeftGrip"] = selected
    return out, report, arms
