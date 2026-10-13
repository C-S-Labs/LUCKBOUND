"""Automated checker over BAKED animation clips (docs/design/combat_motion/PIPELINE.md).

    python tools/clip_check.py assets/rbxm/animations/STANCE_*.rbxmx          # a compact table, exit 1 on failure
    python tools/clip_check.py clip.rbxmx --weapon FIXTURE_SWEEP --grip ONE [--two] [--timeline 0.2,0.18,0.4]
                               [--azimuth 55,-35] [--idle IDLE.rbxmx] [--chain-from PREV.rbxmx --at 0.42]

The clip is parsed from its .rbxmx (what the game plays) and the weapon from Content/Weapons/Fixtures.luau,
then every baked frame is run through the exact R15 forward kinematics (tools/r15_body.py, tools/grip_fk.py):

  clear   weapon vs body primitives, studs of air beyond (weapon radius + 0.05), outside the 0.35 hand zones
  fore    forearms vs body primitives (forearm radius 0.32)
  floor   lowest weapon point above the floor (radius included)
  edge    carry clips: worst angle between the sword's edge axis and the vertical (0 = edges at head and feet);
          attacks: mean angle between the edge axis and the blade's motion across the blade, over Active
  lgap    two-handed: worst distance between the left palm and the weapon axis point it should hold
  pelv    largest pelvis translation (studs)
  idle    angle of the worst joint between the first/last pose and the stance idle (attacks start and end there)
  chain   (chained attacks) first pose vs the previous attack's pose at its TransitionAt
  az      SWEEP: weapon tip azimuth at Active start / end, measured vs the content StartAngle / EndAngle
  reach   THRUST: farthest tip distance during Active vs the content Reach

Thresholds are the constants below. Exit status 1 if any FAIL.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import grip_fk as gfk  # noqa: E402
import r15_body as B  # noqa: E402
from grip_table import GRIPS, STANCE_GRIP, parse_attacks, parse_combo, parse_models  # noqa: E402
from preview_render import parse_clip  # noqa: E402

# === thresholds ===============================================================
CLEAR_MIN = -0.01  # weapon (studs beyond radius + 0.05) may not be less than this
FOREARM_MIN = -0.01
FLOOR_MIN = 0.05  # the weapon stays at least this far above the floor
EDGE_CARRY_MAX = 25.0  # degrees, carry clips of swords
EDGE_ATTACK_MAX = 45.0  # degrees, mean over Active
LEFT_GAP_MAX = 0.30
PELVIS_MAX = 1.0
POSE_MATCH_MAX = 2.0  # degrees per joint
SWEEP_AZ_TOL = 25.0  # degrees
REACH_WARN_FRACTION = 0.6
FOREARM_TWIST_MAX = 80.0  # degrees: LowerArm axial twist (pronation/supination)
SHOULDER_TWIST_MAX = 90.0  # degrees: upper-arm axial rotation
TWIST_TOL = 2.0
TWIST_STEP_MAX = 75.0  # degrees per frame: no twist sweeps the long way round between two frames
EDGE_LEAD_MEAN = 30.0  # degrees: cutting-point velocity vs the leading edge axis, mean over the fast Active frames
EDGE_LEAD_MAX = 45.0
EDGE_LEAD_SPEED = 0.35  # frames faster than this fraction of the Active peak count
GRIP_IN_HAND_MAX = 0.35  # studs: the weapon grip point (Grip.Offset) to the right hand centre
WRIST_FLEX_MAX = 75.0  # degrees: hand vs forearm, flexion/extension (only enforced with wrist_limits / --wrist-limits)
WRIST_DEV_MAX = 35.0  # degrees: radial/ulnar deviation
WRIST_TOL = 1.5
SWORD_CLASSES = ("SWORD", "GREATSWORD")
JOINT_STEP_MAX = 75.0  # degrees per baked frame


def spec_meta(name):
    """The optional `check` dict of the motion spec that owns this clip (tools/motion_specs/*.py, by id):
    two=False/True (is the left hand on the weapon), lgap_skip=(t0, t1) seconds (the left hand is released)."""
    directory = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_specs")
    if not os.path.isdir(directory):
        return {}
    for fn in sorted(os.listdir(directory)):
        if not fn.endswith(".py") or fn.startswith(("demo_", "_")):
            continue
        ns = {}
        with open(os.path.join(directory, fn), encoding="utf-8") as fh:
            exec(compile(fh.read(), fn, "exec"), ns)
        for sp in ns["SPECS"] if "SPECS" in ns else [ns["SPEC"]]:
            if sp["id"] == name:
                return dict(sp.get("check", {}), _spec=sp)
    return {}


def _authored_motion(name, seen=()):
    """Resolve the same inherited contact state used by the chained solver."""
    if name in seen:
        raise ValueError(f"cyclic motion chain: {name}")
    spec = spec_meta(name).get("_spec")
    if spec is None:
        return None
    from motion_solver import Motion
    previous = None
    if spec.get("chain_from"):
        previous = _authored_motion(spec["chain_from"]["spec"], seen + (name,))
        if previous is None:
            raise ValueError(f"missing authored chain source for {name}")
    return Motion(spec, previous)


def _twist_about_y(r):
    q = B.quat_of(r)
    t = math.degrees(2.0 * math.atan2(q[2], q[0]))
    return ((t + 180.0) % 360.0) - 180.0


def _wrist_angles(r):
    """Exact Ry(twist) Rz(flexion) Rx(deviation), shared with motion_solver.wrist_ytz."""
    flex = math.degrees(math.asin(max(-1.0, min(1.0, r[1][0]))))
    dev = math.degrees(math.atan2(-r[1][2], r[1][1]))
    twist = math.degrees(math.atan2(-r[2][0], r[0][0]))
    return twist, flex, dev


def pose_at(frames, i):
    return frames[i][1]


def joint_angle(a, b):
    return B.angle_of(a.T @ b)


def two_handed_of(name, weapon_grip):
    """Is the left hand on the weapon in this stance clip? (from the fitter's key table)"""
    try:
        import stance_specs as specs
    except Exception:  # pragma: no cover
        return GRIPS[weapon_grip]["left"] is not None
    parts = name.split("_")
    if name.startswith("STANCE_ATK_"):
        aid = name[len("STANCE_ATK_") :]
        d = specs.ATTACK_DEFS.get(aid)
        return bool(d[2]) if d else GRIPS[weapon_grip]["left"] is not None
    if name.startswith("STANCE_") and len(parts) >= 3:
        stance, slot = parts[1], parts[2].lower()
        slot = {"lockon": "lockon", "equip": "equip_mid"}.get(slot, slot)
        slot = specs.CARRY_ALIAS.get((stance, slot), slot)
        for entry in specs.CARRY_DEFS.get(stance, []):
            if entry[0] == slot:
                return bool(entry[2])
    return GRIPS[weapon_grip]["left"] is not None


def stance_of_attack(aid):
    """The stance key (PreviewKey prefix) of an attack: the old fitter table, else the weapon file that declares the attack."""
    import re

    import stance_specs as specs
    from grip_table import open_weapons

    if aid in specs.ATTACK_DEFS:
        return specs.ATTACK_DEFS[aid][0]
    with open_weapons() as f:
        text = f.read()
    for block in re.split(r'\n\t\{\n\t\tId = "', text)[1:]:
        if f'Id = "{aid}"' in block:
            wid = block.split('"', 1)[0]
            gid = re.search(r'GripId\s*=\s*"(\w+)"', block)
            for key, wg in STANCE_GRIP.items():
                if wg == (wid, gid.group(1) if gid else "ONE"):
                    return key
    raise KeyError(aid)


def identify(name):
    """(weapon, grip id, attack id or None) for a STANCE_* clip name."""
    if name.startswith("STANCE_ATK_"):
        aid = name[len("STANCE_ATK_") :]
        stance = stance_of_attack(aid)
        return (*STANCE_GRIP[stance], aid)
    stance = name.split("_")[1]
    return (*STANCE_GRIP[stance], None)


def check_clip(path, weapon=None, grip=None, two=None, timeline=None, azimuth=None, kind=None, reach=None,
               idle=None, chain_from=None, chain_at=None, sample_step=1, wrist_limits=False, idle_end_only=False, edge_first=False, twist_limits=False, left_slide=False, strike_end=None):
    name, loop, data = parse_clip(path)
    aid = None
    if weapon is None:
        weapon, grip, aid = identify(name)
    elif name.startswith("STANCE_ATK_"):
        aid = name[len("STANCE_ATK_") :]
    model = parse_models()[weapon]
    parts = model["parts"]
    # Grip rotations/hand seats come from GRIPS; geometric extents follow the current content model.
    g = dict(GRIPS[(weapon, grip)], lo=min(p["offset"][1] - p["size"][1] / 2 for p in parts),
             hi=max(p["offset"][1] + p["size"][1] / 2 for p in parts))
    cls = model["cls"]
    attacks = parse_attacks()
    att = attacks.get(aid) if aid else None
    if att:
        timeline = timeline or (att["Startup"], att["Active"], att["Recovery"])
        kind = kind or att["Kind"]
        if azimuth is None and att["StartAngle"] is not None:
            azimuth = (att["StartAngle"], att["EndAngle"])
        reach = reach or att["Reach"]
    meta = spec_meta(name)
    authored_motion = _authored_motion(name) if meta.get("_spec") else None

    def hands_on(t):
        if meta.get("lgap_skip") and meta["lgap_skip"][0] <= t <= meta["lgap_skip"][1]:
            return False
        if authored_motion is not None:
            return authored_motion.state_at(t / authored_motion.length)["s"]["left_w"] >= 0.999
        return True
    if two is None:
        two = meta.get("two", two_handed_of(name, (weapon, grip)) and g["left"] is not None)
    res = dict(name=name, weapon=weapon, grip=grip, frames=len(data), fails=[], warns=[])
    times = [d[0] for d in data]

    clear_min, clear_frame, clear_prim = math.inf, -1, ""
    fore_min, fore_frame = math.inf, -1
    floor_min, floor_frame = math.inf, -1
    gap_max = 0.0
    pelvis = 0.0
    edge_vals, bad_frames = [], []
    wmats, frames_fk = [], []
    for i, (t, pose, driven) in enumerate(data):
        fr = B.fk(pose)
        frames_fk.append(fr)
        rep = gfk.clearance_report(fr, weapon, g, two and hands_on(t))
        wmats.append(rep["W"])
        if rep["weapon"] < clear_min:
            clear_min, clear_frame, clear_prim = rep["weapon"], i, rep["worst"][0]
        if rep["forearm"] < fore_min:
            fore_min, fore_frame = rep["forearm"], i
        if rep["floor"] < floor_min:
            floor_min, floor_frame = rep["floor"], i
        if rep["weapon"] < CLEAR_MIN or rep["forearm"] < FOREARM_MIN:
            bad_frames.append(i)
        if two and hands_on(t):
            if authored_motion is not None:
                state = authored_motion.state_at(t / authored_motion.length)
                hold = state["s"]["left_u"]
                target = gfk.weapon_point(rep["W"], hold)
                gap_max = max(gap_max, float(np.linalg.norm(gfk.grip_point(fr, "Left") - target)))
            elif g.get("left_slide") or left_slide:
                gap_max = max(gap_max, gfk.left_axis_gap(fr, g, rep["W"]))
            else:
                gap_max = max(gap_max, gfk.left_contact(fr, g, rep["W"])[2])
        pelvis = max(pelvis, float(np.linalg.norm(fr["LowerTorso"][1])))
        edge_vals.append(gfk.edge_vertical_error(rep["W"]))
    res.update(clear=clear_min, clear_frame=clear_frame, clear_prim=clear_prim, fore=fore_min, fore_frame=fore_frame,
               floor=floor_min, floor_frame=floor_frame, lgap=gap_max if two else None, pelv=pelvis,
               bad_frames=len(bad_frames), bad_list=bad_frames)
    if clear_min < CLEAR_MIN:
        res["fails"].append(f"clear {clear_min:.2f}@{clear_frame} ({clear_prim})")
    if fore_min < FOREARM_MIN:
        res["fails"].append(f"fore {fore_min:.2f}@{fore_frame}")
    if floor_min < FLOOR_MIN:
        res["fails"].append(f"floor {floor_min:.2f}@{floor_frame}")
    if two and gap_max > LEFT_GAP_MAX:
        res["fails"].append(f"lgap {gap_max:.2f}")
    if pelvis > PELVIS_MAX:
        res["fails"].append(f"pelv {pelvis:.2f}")
    # the sharp edge is the driver: over the fast Active frames the cutting point moves along the leading edge
    res["edge_lead"] = None
    if (edge_first or meta.get("edge_first")) and timeline and cls in SWORD_CLASSES:
        lo, hi = _active_window(times, timeline)
        pts = [wm[0] @ np.array([0.0, g["hi"] - 0.8, 0.0]) + wm[1] for wm in wmats]
        vel = {i: pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)] for i in range(max(lo - 1, 0), min(hi + 1, len(pts) - 1) + 1)}
        speeds = {i: float(np.linalg.norm(v)) for i, v in vel.items() if lo <= i <= hi}
        peak = max(speeds.values()) if speeds else 0.0
        angs = []
        for i, sp in speeds.items():
            if sp < EDGE_LEAD_SPEED * peak or sp < 1e-6:
                continue
            e_, a_, v_ = wmats[i][0][:, 0], wmats[i][0][:, 1], vel[i]
            if kind == "THRUST":
                angs.append(math.degrees(math.acos(min(1.0, abs(float(np.dot(B.norm(v_), a_)))))))
            else:
                vp = v_ - np.dot(v_, a_) * a_
                if np.linalg.norm(vp) < 1e-6:
                    continue
                angs.append(math.degrees(math.acos(min(1.0, abs(float(np.dot(B.norm(vp), e_)))))))
        if angs:
            res["edge_lead"] = (float(np.mean(angs)), float(max(angs)))
            if res["edge_lead"][0] > EDGE_LEAD_MEAN or res["edge_lead"][1] > EDGE_LEAD_MAX:
                what = "axis" if kind == "THRUST" else "edge"
                res["fails"].append(f"{what}-first {res['edge_lead'][0]:.0f}/{res['edge_lead'][1]:.0f}deg")
    grip_far = 0.0
    for fr_, wm_ in zip(frames_fk, wmats):
        centre_, _r, _s = B.part_box_world(fr_, "RightHand")
        gp_ = wm_[0] @ np.array(g["g"], float) + wm_[1]
        grip_far = max(grip_far, float(np.linalg.norm(gp_ - centre_)))
    res["grip"] = grip_far
    if grip_far > GRIP_IN_HAND_MAX:
        res["fails"].append(f"grip {grip_far:.2f} from the hand centre")
    # edge
    res["edge"] = None
    if cls in SWORD_CLASSES:
        if aid is None and timeline is None:
            res["edge"] = max(edge_vals)
            if res["edge"] > EDGE_CARRY_MAX:
                res["fails"].append(f"edge {res['edge']:.0f}deg")
        else:
            lo, hi = _active_window(times, timeline)
            errs = []
            for i in range(max(lo, 1), min(hi, len(data) - 2) + 1):
                p0 = wmats[i - 1][0] @ np.array([0, 3.0, 0]) + wmats[i - 1][1]
                p1 = wmats[i + 1][0] @ np.array([0, 3.0, 0]) + wmats[i + 1][1]
                v = p1 - p0
                a = wmats[i][0][:, 1]
                v = v - np.dot(v, a) * a
                if np.linalg.norm(v) < 1e-6:
                    continue
                e = wmats[i][0][:, 0]
                cosang = abs(float(np.dot(e, B.norm(v))))
                errs.append(math.degrees(math.acos(min(1.0, cosang))))
            res["edge"] = float(np.mean(errs)) if errs else None
            if res["edge"] is not None and res["edge"] > EDGE_ATTACK_MAX:
                res["fails"].append(f"edge {res['edge']:.0f}deg")

    # Resolve authored entry, chain and recovery targets independently.
    authored = meta.get("_spec", {})

    def reference(clip_id):
        ref_path = os.path.join(os.path.dirname(path), clip_id + ".rbxmx")
        if not os.path.exists(ref_path):
            res["fails"].append(f"missing transition reference {clip_id}")
            return None
        return ref_path

    end_id = authored.get("end_pose_from")
    start_id = authored.get("start_pose_from")
    chain = authored.get("chain_from")
    if end_id:
        idle = reference(end_id)
        idle_end_only = True
    elif chain:
        idle_end_only = True
    res["idle"] = None
    if idle:
        _, _, idata = parse_clip(idle)
        ip = idata[0][1]
        res["idle"] = _pose_diff(data[-1][1], ip) if idle_end_only else max(_pose_diff(data[0][1], ip), _pose_diff(data[-1][1], ip))
        if res["idle"] > POSE_MATCH_MAX:
            res["fails"].append(f"idle {res['idle']:.1f}deg")
    res["start"] = None
    if start_id:
        start_path = reference(start_id)
        if start_path:
            _, _, start_data = parse_clip(start_path)
            res["start"] = _pose_diff(data[0][1], start_data[0][1])
            if res["start"] > POSE_MATCH_MAX:
                res["fails"].append(f"start {res['start']:.1f}deg")
    if chain and chain_from is None:
        chain_from = reference(chain["spec"])
        chain_at = chain["at"]
    res["chain"] = None
    if chain_from:
        _, _, pdata = parse_clip(chain_from)
        j = min(range(len(pdata)), key=lambda k: abs(pdata[k][0] - chain_at))
        res["chain"] = _pose_diff(data[0][1], pdata[j][1])
        if res["chain"] > POSE_MATCH_MAX:
            res["fails"].append(f"chain {res['chain']:.1f}deg")

    # sweep azimuth and thrust reach
    res["az"], res["reach"] = None, None
    if timeline:
        s, a, r = timeline
        lo, hi = _active_window(times, timeline)
        if kind == "SWEEP" and azimuth is not None:
            tips = [wmats[k][0] @ np.array([0, g["lo"] if (strike_end or meta.get("sweep_point")) == "butt" else g["hi"], 0]) + wmats[k][1] for k in (lo, hi)]
            meas = [gfk.azimuth(tp) for tp in tips]
            res["az"] = (azimuth, tuple(meas))
            for want, got, tag in zip(azimuth, meas, ("start", "end")):
                if abs(want - got) > SWEEP_AZ_TOL:
                    res["fails"].append(f"az {tag} {got:.0f} vs {want:.0f}")
        if kind == "THRUST":
            far = max(math.hypot(*(wmats[k][0] @ np.array([0, g["hi"], 0]) + wmats[k][1])[[0, 2]]) for k in range(lo, hi + 1))
            res["reach"] = (reach, far)
            if reach and far < REACH_WARN_FRACTION * reach:
                res["warns"].append(f"reach {far:.1f} of {reach}")
    # human limits, joint continuity, grip in hand, edge-first cuts (owner rules, round 3)
    res.update(wrist_flex=0.0, wrist_dev=0.0, forearm_twist=0.0, shoulder_twist=0.0, joint_step=0.0, grip_r=0.0, edge_first=None)
    prev_pose = None
    prev_twists = {}
    twist_step = 0.0
    for i, (t, pose, driven) in enumerate(data):
        for side in ("Right", "Left"):
            if side == "Left" and (not two or not hands_on(t)):
                continue
            hr = pose.get(f"{side}Hand")
            if hr is not None:
                tw, fl, dv = _wrist_angles(hr[0])
                lower = pose.get(f"{side}LowerArm")
                lower_twist = _twist_about_y(lower[0]) if lower is not None else 0.0
                tf = ((lower_twist + tw + 180.0) % 360.0) - 180.0
                res["forearm_twist"] = max(res["forearm_twist"], abs(tf))
                key = f"{side}forearm"
                if key in prev_twists:
                    twist_step = max(twist_step, abs(((tf - prev_twists[key] + 180.0) % 360.0) - 180.0))
                prev_twists[key] = tf
                res["wrist_flex"] = max(res["wrist_flex"], abs(fl))
                res["wrist_dev"] = max(res["wrist_dev"], abs(dv))
            ua = pose.get(f"{side}UpperArm")
            if ua is not None:
                axis = ua[0] @ np.array([0.0, -1.0, 0.0])
                sh = 0.0 if axis[1] > math.cos(math.radians(25.0)) else _twist_about_y(ua[0])
                res["shoulder_twist"] = max(res["shoulder_twist"], abs(sh))
                key = f"{side}shoulder"
                if key in prev_twists:
                    twist_step = max(twist_step, abs(((sh - prev_twists[key] + 180.0) % 360.0) - 180.0))
                prev_twists[key] = sh
        if prev_pose is not None:
            for part, (r, _) in pose.items():
                if part in prev_pose:
                    res["joint_step"] = max(res["joint_step"], joint_angle(prev_pose[part][0], r))
        prev_pose = pose
        res["grip_r"] = max(res["grip_r"], float(np.linalg.norm(gfk.grip_point(frames_fk[i], "Right") - (wmats[i][0] @ np.array(g["g"], float) + wmats[i][1]))))
    res["wrist"] = (res["wrist_flex"], res["wrist_dev"])
    res["twist"] = (res["forearm_twist"], res["shoulder_twist"], twist_step)
    limits_on = name.startswith("STANCE_") or bool(meta.get("human_limits"))  # the DEMO_* worked examples predate the owner limits
    if (limits_on or wrist_limits) and res["wrist_flex"] > WRIST_FLEX_MAX + WRIST_TOL:
        res["fails"].append(f"wrist flex {res['wrist_flex']:.0f}")
    if (limits_on or wrist_limits) and res["wrist_dev"] > WRIST_DEV_MAX + WRIST_TOL:
        res["fails"].append(f"wrist dev {res['wrist_dev']:.0f}")
    if (limits_on or twist_limits) and res["forearm_twist"] > FOREARM_TWIST_MAX + TWIST_TOL:
        res["fails"].append(f"twist {res['forearm_twist']:.0f}")
    if (limits_on or twist_limits) and res["shoulder_twist"] > SHOULDER_TWIST_MAX + TWIST_TOL:
        res["fails"].append(f"shoulder twist {res['shoulder_twist']:.0f}")
    if (limits_on or twist_limits) and res["joint_step"] > JOINT_STEP_MAX:
        res["fails"].append(f"joint step {res['joint_step']:.0f}")
    if (limits_on or twist_limits) and twist_step > TWIST_STEP_MAX:
        res["fails"].append(f"twist step {twist_step:.0f}")
    if res["grip_r"] > GRIP_IN_HAND_MAX:
        res["fails"].append(f"grip {res['grip_r']:.2f}")
    res["edge_first"] = res["edge_lead"]
    carry = name.startswith("STANCE_") and not name.startswith("STANCE_ATK_")
    if carry:
        forbidden = {"LowerTorso", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"}
        driven_parts = set().union(*(set(driven) for _, _, driven in data))
        bad_driven = driven_parts & forbidden
        if bad_driven:
            res["fails"].append("stance drives " + ", ".join(sorted(bad_driven)))
    res["behind"] = None
    if carry and name.endswith("_SPRINT") and cls in SWORD_CLASSES:
        behind = min(float(w[0][2, 1]) for w in wmats)
        res["behind"] = behind
        if behind <= 0.0:
            res["fails"].append("sprint blade does not trail behind")

    res["ok"] = not res["fails"]
    return res


def _active_window(times, timeline):
    s, a, r = timeline
    lo = min(range(len(times)), key=lambda k: abs(times[k] - s))
    hi = min(range(len(times)), key=lambda k: abs(times[k] - (s + a)))
    return lo, hi


def _pose_diff(pa, pb):
    """Worst joint angle between two poses. Parts driven by only ONE of the clips are skipped when `pa` or `pb` is a
    carry (upper-body mask) next to a full-body attack: an attack's legs/pelvis have no carry counterpart."""
    worst = 0.0
    for part in set(pa) | set(pb):
        if (part in pa) != (part in pb):
            continue
        worst = max(worst, joint_angle(pa[part][0], pb[part][0]))
    return worst


def fmt_table(results):
    head = f"{'clip':30s} {'frm':>3} {'bad':>3} {'clear':>6} {'fore':>6} {'floor':>6} {'edge':>5} {'lgap':>5} {'pelv':>5} {'idle':>5}  az / reach / notes"
    lines = [head, "-" * len(head)]
    for r in results:
        def f(v, spec):
            return format(v, spec) if v is not None else "-"

        az = ""
        if r["az"]:
            (a0, a1), (m0, m1) = r["az"]
            az = f"az cfg {a0:.0f}/{a1:.0f} meas {m0:.0f}/{m1:.0f}"
        if r["reach"]:
            az = f"reach cfg {r['reach'][0]} meas {r['reach'][1]:.1f}"
        if r.get("wrist"):
            az += f" wrist {r['wrist'][0]:.0f}/{r['wrist'][1]:.0f} grip {r.get('grip', 0):.2f}"
            if r.get("twist"):
                az += f" twist {r['twist'][0]:.0f}/{r['twist'][1]:.0f}/{r['twist'][2]:.0f}"
            if r.get("edge_lead"):
                az += f" lead {r['edge_lead'][0]:.0f}/{r['edge_lead'][1]:.0f}"
        notes = ("FAIL " + "; ".join(r["fails"])) if r["fails"] else "ok"
        if r["warns"]:
            notes += " WARN " + "; ".join(r["warns"])
        lines.append(
            f"{r['name']:30s} {r['frames']:3d} {r['bad_frames']:3d} {r['clear']:6.2f} {r['fore']:6.2f} {r['floor']:6.2f} "
            f"{f(r['edge'], '5.0f'):>5} {f(r['lgap'], '5.2f'):>5} {r['pelv']:5.2f} {f(r['idle'], '5.1f'):>5}  {az}  {notes}"
        )
    return "\n".join(lines)


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--weapon")
    ap.add_argument("--grip")
    ap.add_argument("--two", action="store_true")
    ap.add_argument("--strike-end", default=None, choices=("tip", "butt"), help="SWEEP azimuth is measured at this end of the weapon")
    ap.add_argument("--left-slide", action="store_true", help="the left hand may slide along the shaft (gap to the nearest shaft point)")
    ap.add_argument("--timeline")
    ap.add_argument("--azimuth")
    ap.add_argument("--kind")
    ap.add_argument("--idle")
    ap.add_argument("--chain-from")
    ap.add_argument("--at", type=float)
    ap.add_argument("--strict", action="store_true", help="enforce anatomical wrist and twist limits, joint continuity, hand contact and cutting edge direction")
    ap.add_argument("--edge-first", action="store_true", help="assert the cutting point moves along the leading edge (or the blade axis for a THRUST)")
    ap.add_argument("--twist-limits", action="store_true", help="assert forearm twist <= 80, shoulder twist <= 90, no long-way step")
    ap.add_argument("--wrist-limits", action="store_true", help="fail clips whose wrist exceeds flex 75 / deviation 35")
    a = ap.parse_args(argv)
    import glob

    paths = []
    for pattern in a.clips:
        matches = sorted(glob.glob(pattern))
        if not matches:
            ap.error(f"no clips match: {pattern}")
        paths.extend(matches)
    paths = list(dict.fromkeys(paths))
    results = []
    for path in paths:
        stance = os.path.basename(path).startswith("STANCE_")
        idle = a.idle
        if idle is None and stance:
            nm = os.path.basename(path)[:-6]
            if nm.startswith("STANCE_ATK_"):
                import stance_specs as specs

                p = os.path.join(os.path.dirname(path), f"STANCE_{stance_of_attack(nm[11:])}_IDLE.rbxmx")
            else:
                p = os.path.join(os.path.dirname(path), f"STANCE_{nm.split('_')[1]}_IDLE.rbxmx")
            if nm.startswith("STANCE_ATK_") and os.path.exists(p):
                idle = p
        results.append(
            check_clip(
                path,
                weapon=a.weapon,
                grip=a.grip,
                two=True if a.two else None,
                timeline=tuple(float(x) for x in a.timeline.split(",")) if a.timeline else None,
                azimuth=tuple(float(x) for x in a.azimuth.split(",")) if a.azimuth else None,
                kind=a.kind,
                idle=idle,
                chain_from=a.chain_from,
                chain_at=a.at,
                wrist_limits=a.strict or a.wrist_limits,
                edge_first=a.strict or a.edge_first,
                twist_limits=a.strict or a.twist_limits,
                left_slide=a.left_slide,
                strike_end=a.strike_end,
            )
        )
    print(fmt_table(results))
    failed = [r for r in results if not r["ok"]]
    print(f"\n{len(results) - len(failed)}/{len(results)} clips pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
