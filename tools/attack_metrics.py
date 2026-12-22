"""Cheap per-clip attack metrics: python tools/attack_metrics.py DIR WEAPON GRIP LEFT CLIP... (LEFT = off-hand weapon-local y, or none).
Worst joint step, shoulder elevation, weapon turn, exact part-box clearance, true head-box gap, floor, off-hand gap."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, r15_body as B, grip_table, rig_diag as D, grip_fk as G, part_clearance as seat, clip_check as CC
d, w, gid, left = sys.argv[1:5]; grip = grip_table.GRIPS[(w, gid)]
ARMS = ("RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand")
for name in sys.argv[5:]:
    data = D.load(name, d)
    step = elev = 0; prev = None; clr = (9, 0, ""); head = (9, 0); floor = 9; off = 0; turn = 0; prw = None
    for t, pose, _ in data:
        fr = B.fk(pose)
        if prev: step = max(step, max(CC.joint_angle(prev[p][0], pose[p][0]) for p in ARMS))
        prev = pose
        for s in ("Right", "Left"):
            ua = pose[s + "UpperArm"][0]
            elev = max(elev, math.degrees(math.acos(max(-1, min(1, -(ua @ np.array([0, -1.0, 0]))[1])))))
        rw, gp, root = D.weapon_axis(fr, grip)
        if prw is not None: turn = max(turn, CC.joint_angle(prw, rw))
        prw = rw
        prims = B.primitives_world(fr); hr, hp = fr["Head"]; hc = hp + hr @ np.array((0, 0.5, 0))
        palms = [G.grip_point(fr, s) for s in ("Right", "Left")]
        for p, rad, part in seat.samples(w, gid, gp, rw):
            floor = min(floor, p[1] - rad + 2.0)
            q = np.abs(hr.T @ (p - hc)) - 0.5; hd = np.linalg.norm(np.maximum(q, 0)) + min(q.max(), 0) - rad
            if hd < head[0]: head = (hd, t)
            skip = tuple(s + k for s, pm in zip(("Right", "Left"), palms) if np.linalg.norm(p - pm) < G.HAND_ZONE + 0.3 for k in ("Hand", "Forearm")) + ("head",)
            c = B.clearance([p], [rad], prims, skip=skip)
            if c[0] < clr[0]: clr = (c[0], t, f"{part}/{c[2]}")
        if left != "none":
            off = max(off, np.linalg.norm(G.grip_point(fr, "Left") - (root + rw @ np.array((0, float(left), 0)))))
    print(f"{name:24s} step {step:5.1f} elev {elev:5.1f} turn {turn:5.1f} clear {clr[0]:+.2f}@{clr[1]:.2f} {clr[2]:22s} head {head[0]:+.2f}@{head[1]:.2f} floor {floor:+.2f} offhand {off:.2f}")
