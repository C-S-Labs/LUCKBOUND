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
TWIST_TOL = 3.0
TWIST_STEP_MAX = 75.0  # degrees per frame: no twist sweeps the long way round between two frames
EDGE_LEAD_MEAN = 30.0  # degrees: cutting-point velocity vs the leading edge axis, mean over the fast Active frames
EDGE_LEAD_MAX = 45.0
EDGE_LEAD_SPEED = 0.35  # frames faster than this fraction of the Active peak count
GRIP_IN_HAND_MAX = 0.35  # studs: the weapon grip point (Grip.Offset) to the right hand centre
WRIST_FLEX_MAX = 75.0  # degrees: hand vs forearm, flexion/extension (only enforced with wrist_limits / --wrist-limits)
WRIST_DEV_MAX = 35.0  # degrees: radial/ulnar deviation
WRIST_TOL = 1.5
SWORD_CLASSES = ("SWORD", "GREATSWORD")


def wrist_flex_dev(r):
    """(flex, dev) degrees of a Hand pose rotation r = Ry(twist) Rz(flex) Rx(dev) (the forearm twist, if any, sits on
    the LowerArm joint of a clip baked with forearm_twist, and on the Hand otherwise: it is split off either way)."""
    f = math.degrees(math.asin(max(-1.0, min(1.0, r[1][0]))))
    d = math.degrees(math.atan2(-r[1][2], r[1][1]))
    return f, d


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


def attack_stance(aid):
    """The stance key of an attack id. An attack the old fitter never had (a new move of an existing family, such as
    SWEEP2H_L3) takes the stance of its siblings (same id prefix before the last underscore)."""
    import stance_specs as specs

    if aid in specs.ATTACK_DEFS:
        return specs.ATTACK_DEFS[aid][0]
    prefix = aid.rsplit("_", 1)[0]
    for other, d in specs.ATTACK_DEFS.items():
        if other.rsplit("_", 1)[0] == prefix:
            return d[0]
    raise KeyError(aid)


def identify(name):
    """(weapon, grip id, attack id or None) for a STANCE_* clip name."""
    if name.startswith("STANCE_ATK_"):
        aid = name[len("STANCE_ATK_") :]
        stance = attack_stance(aid)
        return (*STANCE_GRIP[stance], aid)
    stance = name.split("_")[1]
    return (*STANCE_GRIP[stance], None)


def check_clip(path, weapon=None, grip=None, two=None, timeline=None, azimuth=None, kind=None, reach=None,
               idle=None, chain_from=None, chain_at=None, sample_step=1, wrist_limits=False, idle_end_only=False, edge_first=False, twist_limits=False):
    name, loop, data = parse_clip(path)
    aid = None
    if weapon is None:
        weapon, grip, aid = identify(name)
    elif name.startswith("STANCE_ATK_"):
        aid = name[len("STANCE_ATK_") :]
    g = GRIPS[(weapon, grip)]
    cls = parse_models()[weapon]["cls"]
    attacks = parse_attacks()
    att = attacks.get(aid) if aid else None
    if att:
        timeline = timeline or (att["Startup"], att["Active"], att["Recovery"])
        kind = kind or att["Kind"]
        if azimuth is None and att["StartAngle"] is not None:
            azimuth = (att["StartAngle"], att["EndAngle"])
        reach = reach or att["Reach"]
    if two is None:
        two = two_handed_of(name, (weapon, grip)) and g["left"] is not None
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
        rep = gfk.clearance_report(fr, weapon, g, two)
        wmats.append(rep["W"])
        if rep["weapon"] < clear_min:
            clear_min, clear_frame, clear_prim = rep["weapon"], i, rep["worst"][0]
        if rep["forearm"] < fore_min:
            fore_min, fore_frame = rep["forearm"], i
        if rep["floor"] < floor_min:
            floor_min, floor_frame = rep["floor"], i
        if rep["weapon"] < CLEAR_MIN or rep["forearm"] < FOREARM_MIN:
            bad_frames.append(i)
        if two:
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
    # axial twist of both arms: forearm (LowerArm Ry) and shoulder (UpperArm about its own axis), and their frame steps
    tw = dict(fore=0.0, sh=0.0, step=0.0)
    prev_t = {}
    for _t, pose, _d in data:
        for side in ("Right", "Left"):
            if f"{side}LowerArm" in pose:
                r_la = pose[f"{side}LowerArm"][0]
                q_la = B.quat_of(r_la)  # twist about the forearm own Y axis (swing-twist), robust for blended poses
                tf = ((math.degrees(2.0 * math.atan2(q_la[2], q_la[0])) + 180.0) % 360.0) - 180.0
                r_ua = pose[f"{side}UpperArm"][0]
                if (r_ua @ np.array([0.0, -1.0, 0.0]))[1] > math.cos(math.radians(25.0)):
                    ts = 0.0  # the arm points straight up: its axial rotation is undefined there
                else:
                    q_ua = B.quat_of(r_ua)
                    ts = ((math.degrees(2.0 * math.atan2(q_ua[2], q_ua[0])) + 180.0) % 360.0) - 180.0
                tw["fore"], tw["sh"] = max(tw["fore"], abs(tf)), max(tw["sh"], abs(ts))
                for nm, v in ((f"{side}f", tf), (f"{side}s", ts)):
                    if nm in prev_t:
                        tw["step"] = max(tw["step"], abs(((v - prev_t[nm] + 180.0) % 360.0) - 180.0))
                    prev_t[nm] = v
    res["twist"] = (tw["fore"], tw["sh"], tw["step"])
    if twist_limits and (tw["fore"] > FOREARM_TWIST_MAX + TWIST_TOL or tw["sh"] > SHOULDER_TWIST_MAX + TWIST_TOL
                         or tw["step"] > TWIST_STEP_MAX):
        res["fails"].append(f"twist forearm {tw['fore']:.0f} shoulder {tw['sh']:.0f} step {tw['step']:.0f}")
    # the sharp edge is the driver: over the fast Active frames the cutting point moves along the leading edge
    res["edge_lead"] = None
    if edge_first and timeline and cls in SWORD_CLASSES:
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
    flex_m, dev_m = 0.0, 0.0
    for _t, pose, _d in data:
        if "RightHand" in pose:
            fl, dv = wrist_flex_dev(pose["RightHand"][0])
            flex_m, dev_m = max(flex_m, abs(fl)), max(dev_m, abs(dv))
    res["wrist"] = (flex_m, dev_m)
    if wrist_limits and (flex_m > WRIST_FLEX_MAX + WRIST_TOL or dev_m > WRIST_DEV_MAX + WRIST_TOL):
        res["fails"].append(f"wrist {flex_m:.0f}/{dev_m:.0f}")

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

    # first / last pose vs the stance idle, and chain continuity
    res["idle"] = None
    if idle:
        _, _, idata = parse_clip(idle)
        ip = idata[0][1]
        res["idle"] = _pose_diff(data[-1][1], ip) if idle_end_only else max(_pose_diff(data[0][1], ip), _pose_diff(data[-1][1], ip))
        if res["idle"] > POSE_MATCH_MAX:
            res["fails"].append(f"idle {res['idle']:.1f}deg")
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
            tips = [wmats[k][0] @ np.array([0, g["hi"], 0]) + wmats[k][1] for k in (lo, hi)]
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
    res["ok"] = not res["fails"]
    return res


def _active_window(times, timeline):
    s, a, r = timeline
    lo = min(range(len(times)), key=lambda k: abs(times[k] - s))
    hi = min(range(len(times)), key=lambda k: abs(times[k] - (s + a)))
    return lo, hi


def _pose_diff(pa, pb):
    worst = 0.0
    # A part only one clip drives is not compared: a full-body attack against the upper-body carry idle (the legs
    # belong to the gait there) or against a carry that never touches them. When both drive the same parts nothing changes.
    for part in set(pa) & set(pb):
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
    ap.add_argument("--timeline")
    ap.add_argument("--azimuth")
    ap.add_argument("--kind")
    ap.add_argument("--idle")
    ap.add_argument("--chain-from")
    ap.add_argument("--at", type=float)
    ap.add_argument("--edge-first", action="store_true", help="assert the cutting point moves along the leading edge (or the blade axis for a THRUST)")
    ap.add_argument("--twist-limits", action="store_true", help="assert forearm twist <= 80, shoulder twist <= 90, no long-way step")
    ap.add_argument("--wrist-limits", action="store_true", help="fail clips whose wrist exceeds flex 75 / deviation 35")
    a = ap.parse_args(argv)
    results = []
    for path in a.clips:
        stance = os.path.basename(path).startswith("STANCE_")
        idle = a.idle
        if idle is None and stance:
            nm = os.path.basename(path)[:-6]
            if nm.startswith("STANCE_ATK_"):
                p = os.path.join(os.path.dirname(path), f"STANCE_{attack_stance(nm[11:])}_IDLE.rbxmx")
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
                wrist_limits=a.wrist_limits,
                edge_first=a.edge_first,
                twist_limits=a.twist_limits,
            )
        )
    print(fmt_table(results))
    failed = [r for r in results if not r["ok"]]
    print(f"\n{len(results) - len(failed)}/{len(results)} clips pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
