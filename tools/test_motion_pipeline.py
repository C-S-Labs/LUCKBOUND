"""Tests of the motion pipeline: python tools/test_motion_pipeline.py  (plain unittest, prints OK / FAIL).

Covers: the R15 body model, equivalence of the new FK with the old tools/grip_fk.py on old inputs, the IK (reach,
limits), the shortest-twist rule, the body-clearance constraint on a synthetic thrust that would clip, the worked
examples against the checker, the mask presets, the grip roll data, stance PreviewKey coverage, and that
unaffected locomotion baseline clips regenerate byte-identically to git HEAD.
"""

from __future__ import annotations

import math
import os
import random
import subprocess
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import clip_check  # noqa: E402
import gen_player_anims as gen  # noqa: E402
import grip_fk as gfk  # noqa: E402
import grip_table  # noqa: E402
import motion_solver as ms  # noqa: E402
import preview_render  # noqa: E402
import r15_body as B  # noqa: E402

SPECS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_specs")


def _solve_demos():
    specs = []
    for f in ("demo_sword_cut.py", "demo_sword_carry.py"):
        specs += ms.load_spec(os.path.join(SPECS_DIR, f))
    return ms.solve_specs(specs)


class BodyModel(unittest.TestCase):
    def test_rest_pose_proportions(self):
        f = B.fk_values({})
        self.assertAlmostEqual(f["RightUpperArm"][1][1], 0.4 + 1.363, places=3)
        self.assertAlmostEqual(f["RightFoot"][1][1] - 0.252, B.FLOOR_Y, places=3)  # the feet stand on the floor
        arm = f["RightHand"][1] - f["RightUpperArm"][1]
        self.assertAlmostEqual(float(np.linalg.norm(arm)), math.hypot(0.5, 0.728 + 0.76), places=3)
        self.assertGreater(f["RightUpperArm"][1][0], 0.9)
        self.assertLess(f["LeftUpperArm"][1][0], -0.9)

    def test_primitives_clear_each_other_at_rest(self):
        f = B.fk_values({})
        prims = B.primitives_world(f)
        c, _, _, _ = B.clearance([f["RightHand"][1]], [0.0], [p for p in prims if p[0] in ("torso", "pelvis", "head")])
        self.assertGreater(c, 0.2)

    def test_euler_roundtrip(self):
        rng = random.Random(1)
        for _ in range(50):
            a = [rng.uniform(-170, 170), rng.uniform(-80, 80), rng.uniform(-170, 170)]
            m = B.euler(*a)
            self.assertLess(B.angle_of(m.T @ B.euler(*B.euler_of(m))), 1e-3)


class ForwardKinematics(unittest.TestCase):
    def test_new_fk_matches_old_grip_fk_with_legacy_body(self):
        import stance_poses
        import stance_specs

        grip = grip_table.GRIPS[("FIXTURE_SWEEP", "ONE")]
        for name in ("ONEHAND.idle", "ONEHAND.run", "HEAVY.idle", "POLEARM.run"):
            r, l, t = stance_poses.POSES[name]
            pose = stance_specs.pose(r, l, t)
            vals = {p: pose.get(p, (0, 0, 0)) for p in pose}
            frames = B.fk_values(vals, B.BODY_LEGACY)
            wr_old, _, el_old, sh_old = gfk.chain(pose, "Right")
            self.assertLess(float(np.linalg.norm(frames["RightHand"][1] - np.array(wr_old))), 1e-9)
            self.assertLess(float(np.linalg.norm(frames["RightLowerArm"][1] - np.array(el_old))), 1e-9)
            old = gfk.weapon_frame(pose, grip)
            new = gfk.weapon_world(frames, grip, B.BODY_LEGACY)
            self.assertLess(float(np.abs(np.array(old[0]) - new[0]).max()), 1e-9)
            self.assertLess(float(np.linalg.norm(np.array(old[1]) - new[1])), 1e-9)

    def test_weapon_frame_axes_are_a_rotation(self):
        w = gfk.weapon_world(B.fk_values({}), grip_table.GRIPS[("FIXTURE_SWEEP", "ONE")])
        self.assertLess(float(np.abs(w[0].T @ w[0] - np.eye(3)).max()), 1e-9)
        self.assertAlmostEqual(float(np.linalg.det(w[0])), 1.0, places=9)

    def test_edge_axes_follow_the_authored_grip(self):
        # A neutral arm is not an authored carry: the grip's tilt need not leave edges vertical.
        # Local X is the sharp edge, Y the blade and Z the flat; all must rotate with the hand.
        for key in (("FIXTURE_SWEEP", "ONE"), ("FIXTURE_SWEEP", "TWO"), ("FIXTURE_HEAVY", "TWO")):
            frames = B.fk_values({"RightHand": (20, -15, 10)})
            grip = grip_table.GRIPS[key]
            w = gfk.weapon_world(frames, grip)
            blade, edge, flat = gfk.weapon_axis_edge(w)
            expected = frames["RightHand"][0] @ gfk.RA_NP @ B.euler(*grip["rot"])
            np.testing.assert_allclose(edge, expected[:, 0], atol=1e-9, err_msg=str(key))
            np.testing.assert_allclose(blade, expected[:, 1], atol=1e-9, err_msg=str(key))
            np.testing.assert_allclose(np.cross(edge, blade), flat, atol=1e-9, err_msg=str(key))

    def test_left_hand_mirrors_are_proper_rotations(self):
        world_turn = B.euler(-18, 47, 31)
        for weapon, hand in ((np.eye(3), np.eye(3)),
                             (B.euler(25, -65, 15), B.euler(-40, 32, -28))):
            for mirror in ("x", "z", "y", "xz"):
                with self.subTest(mirror=mirror, weapon=weapon.tolist()):
                    left = ms.left_hand_rotation(weapon, hand, mirror)
                    np.testing.assert_allclose(left.T @ left, np.eye(3), atol=1e-9, rtol=0)
                    self.assertAlmostEqual(float(np.linalg.det(left)), 1.0, places=9)
                    # Quaternion conversion must preserve it: reflections silently corrupt this path.
                    np.testing.assert_allclose(B.mat_of(B.quat_of(left)), left, atol=1e-9, rtol=0)
                    turned = ms.left_hand_rotation(world_turn @ weapon, world_turn @ hand, mirror)
                    np.testing.assert_allclose(turned, world_turn @ left, atol=1e-9, rtol=0)

    def test_left_hand_mirrors_preserve_full_contact_after_ik(self):
        spec = dict(id="T_LEFT_CONTACT", kind="carry", weapon="FIXTURE_SWEEP", grip="TWO", mask="carry",
                    length=0.2, keys=[dict(sec=0, hilt=[1, 1, 0], blade=[0, 0]),
                                     dict(sec=0.2, hilt=[1, 1, 0], blade=[0, 0])])
        solver = ms.Solver(spec, ms.Motion(spec))
        weapon = B.euler(25, -65, 15)
        hand = B.euler(-40, 32, -28)
        target = np.array([-1.1, 0.75, -0.25])  # every mirrored wrist target remains within arm reach
        grip = grip_table.GRIPS[("FIXTURE_SWEEP", "TWO")]
        # Set the weapon's hilt so its authored left-hand grip lies at this reachable world point.
        hilt = target - weapon @ (np.array([0, grip["left"], 0]) - np.array(grip["g"]))
        weapon_frame = (weapon, hilt - weapon @ np.array(grip["g"]))
        wanted = gfk.weapon_point(weapon_frame, grip["left"])
        for mirror in ("x", "z", "y", "xz"):
            with self.subTest(mirror=mirror):
                pose = {}
                frames = B.fk(pose)
                left = ms.left_hand_rotation(weapon, hand, mirror)
                candidates = solver.arm_set("Left", frames, left, wanted, [])
                self.assertFalse(candidates["clamped"])
                solved = solver.arm_finish(candidates, int(np.argmin(candidates["costs"])))
                solver._put_arm(pose, "Left", frames["UpperTorso"][0], solved)
                actual = B.fk(pose)
                np.testing.assert_allclose(actual["LeftHand"][0], left, atol=1e-8, rtol=0)
                np.testing.assert_allclose(gfk.grip_point(actual, "Left"), wanted, atol=1e-8, rtol=0)


class InverseKinematics(unittest.TestCase):
    def test_two_bone_reaches_reachable_targets(self):
        rng = random.Random(3)
        shoulder = np.array([1.0, 1.76, 0.0])
        v1 = np.array([0.5, -0.728, 0.0])
        for _ in range(40):
            d = np.array([rng.uniform(-1, 1), rng.uniform(-1, 0.3), rng.uniform(-1, 1)])
            d = d / np.linalg.norm(d) * rng.uniform(0.8, 1.45)
            res = ms.two_bone(shoulder, shoulder + d, v1, B.FOREARM, +1, None, lambda *a: 0.0)
            elbow = shoulder + res["R"] @ v1
            wrist = elbow + res["R"] @ B.rx(res["theta"]) @ np.array([0.0, -B.FOREARM, 0.0])
            self.assertLess(float(np.linalg.norm(wrist - (shoulder + d))), 1e-6)
            self.assertFalse(res["clamped"])
            self.assertTrue(0.0 <= res["theta"] <= 150.0)

    def test_reach_is_clamped_to_098_of_max(self):
        shoulder = np.zeros(3)
        v1 = np.array([0.5, -0.728, 0.0])
        res = ms.two_bone(shoulder, np.array([0.0, -5.0, 0.0]), v1, B.FOREARM, +1, None, lambda *a: 0.0)
        reach = math.sqrt(0.5**2 + 0.728**2 + 0.76**2 + 2 * 0.728 * 0.76)
        self.assertTrue(res["clamped"])
        self.assertAlmostEqual(float(np.linalg.norm(res["wrist"] - shoulder)), 0.98 * reach, places=6)

    def test_leg_reaches_floor_target(self):
        hip = np.array([0.5, -0.2, 0.0])
        tgt = np.array([0.55, B.STAND_ANKLE_Y, -0.5])
        res = ms.two_bone(hip, tgt, np.array([0.0, -B.THIGH, 0.0]), B.SHIN, -1, None, lambda *a: 0.0)
        knee = hip + res["R"] @ np.array([0.0, -B.THIGH, 0.0])
        ankle = knee + res["R"] @ B.rx(-res["theta"]) @ np.array([0.0, -B.SHIN, 0.0])
        self.assertLess(float(np.linalg.norm(ankle - tgt)), 1e-6)

    def test_shortest_twist(self):
        # a rotation of 179 degrees about Y, approached from -179 degrees, must unwrap to -181 (2 degrees away)
        m = B.euler(0, 179, 0)
        out = B.euler_of(m, (0.0, -179.0, 0.0))
        self.assertLess(abs(out[1] - (-181.0)), 1e-6)
        # the two equivalent Euler triples: the one nearest the previous frame is chosen
        m = B.euler(170, 100, 170)
        near = B.euler_of(m, (170.0, 100.0, 170.0))
        self.assertLess(max(abs(a - b) for a, b in zip(near, (170.0, 100.0, 170.0))), 1e-6)

    def test_canonical_wrist_decomposition_preserves_signed_hinges(self):
        # Construct the anatomical rotation independently of solver/body Euler helpers.
        def rotation(twist, flex, dev):
            t, f, d = map(math.radians, (twist, flex, dev))
            ct, st = math.cos(t), math.sin(t)
            cf, sf = math.cos(f), math.sin(f)
            cd, sd = math.cos(d), math.sin(d)
            ry = np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])
            rz = np.array([[cf, -sf, 0], [sf, cf, 0], [0, 0, 1]])
            rx = np.array([[1, 0, 0], [0, cd, -sd], [0, sd, cd]])
            return ry @ rz @ rx

        # Isolated axes catch swapped hinges; mixed signs and near-wrap twists catch sign/order bugs.
        for angles in ((0, 0, 0), (65, 0, 0), (0, -55, 0), (0, 0, 30),
                       (72, -64, 28), (-78, 61, -33), (179, 70, -32), (-179, -70, 32)):
            with self.subTest(angles=angles):
                matrix = rotation(*angles)
                solved = ms.wrist_ytz(matrix)
                checked = clip_check._wrist_angles(matrix)
                np.testing.assert_allclose(solved, angles, atol=1e-9, rtol=0)
                np.testing.assert_allclose(checked, angles, atol=1e-9, rtol=0)
                np.testing.assert_allclose(rotation(*solved), matrix, atol=1e-9, rtol=0)
                np.testing.assert_allclose(rotation(*checked), matrix, atol=1e-9, rtol=0)

    def test_idle_to_run_twist_is_continuous(self):
        solved = _solve_demos()
        clip = solved["DEMO_SWORD_IDLE_TO_RUN"][0]
        worst = 0.0
        for a, b in zip(clip["keys"], clip["keys"][1:]):
            for part in ("RightUpperArm", "RightLowerArm", "RightHand"):
                ra = B.euler(*a["pose"][part][:3])
                rb = B.euler(*b["pose"][part][:3])
                worst = max(worst, B.angle_of(ra.T @ rb))
        self.assertLessEqual(worst, clip_check.JOINT_STEP_MAX, "no joint may jump between baked frames")


class SolverRepairs(unittest.TestCase):
    @staticmethod
    def _joint_node(angle=0.0, cost=0.0, safe=True, roll=0.0, sign=1.0):
        q = sign * B.quat_of(B.rx(angle))
        return dict(quats=np.array([q, q, q]), elbow=np.zeros(3), psi=(roll, 0, 0.0), cost=cost, safe=safe)

    def test_joint_shaft_path_scores_actual_rotations_and_quaternion_sign(self):
        node = self._joint_node
        # Abstract psi changes are equal. The cheap second node flips the actual wrist;
        # the other node preserves the same rotation through an antipodal quaternion.
        layers = [[node()], [node(120, cost=0, roll=30), node(cost=1, roll=30, sign=-1)]]
        self.assertEqual(ms.left_joint_path(layers), [0, 1])

    def test_joint_shaft_path_safety_dominates_cost_and_has_honest_fallback(self):
        node = self._joint_node
        layers = [[node(cost=-1e8, safe=False), node(cost=1)],
                  [node(cost=2, safe=False), node(cost=0, safe=False)]]
        self.assertEqual(ms.left_joint_path(layers), [1, 1])
        # No safe second-frame node: return its real best-effort candidate, not an
        # invented safe pose or an empty path. The producer records this frame.
        self.assertFalse(layers[1][1]["safe"])

    def test_joint_shaft_path_anchors_existing_boundary_rotations(self):
        node = self._joint_node
        pose = {f"Left{part}": (np.eye(3), np.zeros(3)) for part in ("UpperArm", "LowerArm", "Hand")}
        layers = [[node(100, cost=0), node(cost=2)], [node(100, cost=0), node(cost=2)]]
        self.assertEqual(ms.left_joint_path(layers, (pose, pose)), [1, 1])

    def test_joint_shaft_shortlist_keeps_fifth_clear_candidate_and_truthful_fallback(self):
        aset = dict(costs=np.arange(6, dtype=float), feasible=np.ones(6, dtype=bool),
                    fc=np.array([-0.2, -0.1, -0.1, -0.1, 0.1, 0.2]))
        np.testing.assert_array_equal(ms.Solver.left_path_candidates(aset), [4, 5])
        aset["fc"][:] = -0.1
        np.testing.assert_array_equal(ms.Solver.left_path_candidates(aset), [0, 1, 2, 3])
        self.assertTrue(np.all(aset["fc"][ms.Solver.left_path_candidates(aset)] < 0))

    def test_joint_shaft_loop_handles_different_safe_layer_widths(self):
        node = self._joint_node
        layers = [[node(cost=100), node(30)], [node(30)], [node(30)]]
        self.assertEqual(ms.left_joint_path(layers, loop=True), [1, 0, 0])

    def test_final_joint_search_uses_final_offset_and_records_unsafe_layer(self):
        from unittest.mock import patch

        spec = ms.load_spec(os.path.join(SPECS_DIR, "spear.py"))[0]
        solver = ms.Solver(spec, ms.Motion(spec))
        state = dict(s=dict(left_w=0))
        offset = np.array([0.23, -0.11, 0.08])
        pose = {f"Left{part}": (np.eye(3), np.zeros(3)) for part in ("UpperArm", "LowerArm", "Hand")}
        base = dict(right=object())
        frames = dict(LeftLowerArm=(np.eye(3), np.zeros(3)))

        def prepare(st, actual_offset, psi, only_left):
            np.testing.assert_array_equal(actual_offset, offset)
            self.assertTrue(only_left)
            return dict(left=None)

        def evaluate(*args):
            solver.last_forearm = -0.2
            return frames, (np.eye(3), np.zeros(3)), 0.1, None, 1.0, 0, "torso"

        with patch.object(solver, "prepare", side_effect=prepare), \
             patch.object(solver, "assemble", return_value=dict(pose=pose, left_w=0)), \
             patch.object(solver, "evaluate", side_effect=evaluate):
            preps, indices = solver.pick_left_path([state], [offset], [base], [0], (pose, pose))
        self.assertIs(preps[0]["right"], base["right"])
        self.assertEqual(indices, [0])
        self.assertEqual(solver.report["left_path_no_safe_retained_frames"], [0])

    def test_checker_inherits_contact_state_across_motion_chain(self):
        from unittest.mock import patch

        base = dict(id="T_CHAIN_BASE", kind="carry", weapon="FIXTURE_THRUST", grip="TWO", length=1,
                    keys=[dict(t=0, hilt=[1, 1, -1], blade=[0, 0], left_u=-0.7, left_w=0.2),
                          dict(t=1, hilt=[1, 1, -1], blade=[0, 0], left_u=-0.1, left_w=1)])
        child = dict(base, id="T_CHAIN_CHILD", chain_from=dict(spec=base["id"], at=0.4))
        grandchild = dict(base, id="T_CHAIN_GRANDCHILD", chain_from=dict(spec=child["id"], at=0.2))
        specs = {s["id"]: s for s in (base, child, grandchild)}
        expected_base = ms.Motion(base)
        expected_child = ms.Motion(child, expected_base)
        expected = ms.Motion(grandchild, expected_child)
        with patch.object(clip_check, "spec_meta", side_effect=lambda name: dict(_spec=specs[name])):
            actual = clip_check._authored_motion(grandchild["id"])
        for u in (0, 0.1, 0.5, 1):
            for field in ("left_u", "left_w"):
                self.assertAlmostEqual(actual.state_at(u)["s"][field], expected.state_at(u)["s"][field])
        self.assertNotAlmostEqual(actual.state_at(0)["s"]["left_u"], ms.Motion(grandchild).state_at(0)["s"]["left_u"])

    def test_shaft_roll_path_uses_short_wrapped_transition(self):
        from unittest.mock import patch

        spec = ms.load_spec(os.path.join(SPECS_DIR, "spear.py"))[0]
        solver = ms.Solver(spec, ms.Motion(spec))
        states = [dict(s=dict(left_w=1), frame=i) for i in range(2)]

        def candidate_cost(state, offset, psi, only_left):
            # First frame chooses 180. The next frame prefers -150; its true
            # 30-degree transition beats staying at 180 with cost 1.
            cost = (100 if psi[0] == -150 else 0) if state["frame"] == 0 else (0 if psi[0] == -150 else 1)
            return dict(left=dict(costs=np.array([float(cost)])))

        with patch.object(solver, "prepare", side_effect=candidate_cost):
            path = solver.pick_psis(states, rolls=(-150.0, 180.0), tilts=(0.0,))
        self.assertEqual(path, [(180.0, 0, 0.0), (-150.0, 0, 0.0)])

    def test_partial_regrip_clearance_matches_baked_geometry(self):
        spec = ms.load_spec(os.path.join(SPECS_DIR, "spear.py"))[0]
        motion = ms.Motion(spec)
        solver = ms.Solver(spec, motion)
        # Measured partial-regrip frame: the released forearm intersects the shaft.
        # Keep the pose independent of subsequent authored fixes and regenerated XML.
        values = {
            "UpperTorso": (-4.006720, -57.960439, 0, 0, 0, 0),
            "LeftUpperArm": (53.264931, -16.266352, 8.806052, 0, 0, 0),
            "LeftLowerArm": (55.854610, 50.968240, 0, 0, 0, 0),
            "LeftHand": (7.503686, -5.364583, -35.301949, 0, 0, 0),
            "RightUpperArm": (-62.200133, 27.120346, 68.501085, 0, 0, 0),
            "RightLowerArm": (133.399219, -16.569011, 0, 0, 0, 0),
            "RightHand": (-28.471551, -0.397818, 0.733510, 0, 0, 0),
        }
        pose = {part: (B.euler(*v[:3]), np.array(v[3:])) for part, v in values.items()}
        frames = B.fk(pose, solver.body)
        self.assertLess(gfk.clearance_report(frames, solver.weapon, solver.grip, False, solver.body)["weapon"], -0.25)
        self.assertGreater(gfk.clearance_report(frames, solver.weapon, solver.grip, True, solver.body)["weapon"], 0.15)
        for weight in (0.0, 0.5, 0.999, 1.0):
            expected = gfk.clearance_report(frames, solver.weapon, solver.grip, weight >= 0.999, solver.body)
            actual = solver.evaluate(pose, weight)
            self.assertAlmostEqual(actual[2], expected["weapon"], places=10)
            self.assertEqual(actual[6], expected["worst"][0])

    def test_partial_left_candidate_feasibility_matches_checker_axes(self):
        spec = dict(id="T_PARTIAL_LEFT", kind="carry", weapon="FIXTURE_THRUST", grip="TWO", length=0.1,
                    keys=[dict(t=0, hilt=[0.6, 0.8, 0.65], blade=[-70, 5], left_hand=True),
                          dict(t=1, hilt=[0.6, 0.8, 0.65], blade=[-70, 5], left_hand=True)])
        motion = ms.Motion(spec)
        solver = ms.Solver(spec, motion)
        state = motion.state_at(0)
        state["s"]["left_w"] = 0.5
        prep = solver.prepare(state, np.zeros(3))
        self.assertGreater(prep["left_w"], 0)
        expected = []
        for ua, ll, hand in prep["left"]["joint_quats"]:
            ua, ll, hand = (B.mat_of(q) for q in (ua, ll, hand))
            hand_twist, flex, dev = clip_check._wrist_angles(hand)
            twist = (clip_check._twist_about_y(ll) + hand_twist + 180) % 360 - 180
            expected.append(abs(flex) <= 75 and abs(dev) <= 35 and abs(twist) <= 80
                            and abs(ms.shoulder_twist(ua)) <= 90)
        np.testing.assert_array_equal(prep["left"]["feasible"], expected)

    def test_viterbi_keeps_available_anatomical_feasibility(self):
        def layer(feasible):
            return dict(costs=np.array([0.0, 100.0]), elbows=np.array([[0, 0, 0], [100, 0, 0]]),
                        wquats=np.tile([1.0, 0, 0, 0], (2, 1)), feasible=np.array(feasible))
        self.assertEqual(ms.viterbi([layer([True, False]), layer([False, True])]), [0, 1])
        # An infeasible layer retains its diagnostics and available choices instead of deleting the frame.
        self.assertEqual(ms.viterbi([layer([False, False]), layer([False, False])]), [0, 0])

    def test_left_contact_tracks_reach_clamped_welded_weapon(self):
        from unittest.mock import patch

        spec = dict(id="T_CLAMPED_CONTACT", kind="carry", weapon="FIXTURE_THRUST", grip="TWO",
                    length=0.1, keys=[dict(t=0, hilt=[4, 1, -1], blade=[-70, 5], left_hand=True),
                                      dict(t=1, hilt=[4, 1, -1], blade=[-70, 5], left_hand=True)])
        motion = ms.Motion(spec)
        solver = ms.Solver(spec, motion)
        state = motion.state_at(0)
        prep = solver.prepare(state, np.zeros(3))
        self.assertTrue(prep["right"]["clamped"])
        pose = solver.assemble(prep, 0, 0)["pose"]
        weapon = solver.weapon_world(B.fk(pose))
        expected = weapon[1] + weapon[0] @ np.array([0, state["s"]["left_u"], 0])
        requested = state["hilt"] + B.mat_of(state["q"]) @ (np.array([0, state["s"]["left_u"], 0]) - np.array(solver.grip["g"]))
        self.assertGreater(float(np.linalg.norm(expected - requested)), 1.0)
        actual = prep["left"]["wrist"] + prep["left"]["hand_world"] @ np.array(solver.body["grip_from_wrist"])
        # A left clamp may leave a gap; the solver must report the gap to the actual welded shaft.
        self.assertAlmostEqual(prep["gap"], float(np.linalg.norm(actual - expected)), places=10)
        with patch.object(solver, "arm_set", wraps=solver.arm_set):
            left_only = solver.prepare(state, np.zeros(3), only_left=True)
        np.testing.assert_allclose(left_only["left"]["wrist"], prep["left"]["wrist"], atol=1e-10)
        targets = []
        original = ms.two_bone

        def capture(shoulder, target, *args, **kwargs):
            targets.append(np.array(target))
            return original(shoulder, target, *args, **kwargs)

        with patch.object(ms, "two_bone", side_effect=capture):
            solver.wrist_excess(state, solver.prepare_body(state), np.zeros(3))
        left_hand = ms.left_hand_rotation(weapon[0], prep["right"]["hand_world"])
        np.testing.assert_allclose(targets[-1] + left_hand @ np.array(solver.body["grip_from_wrist"]), expected, atol=1e-10)

    def test_endpoint_blends_preserve_unrelated_interior_and_far_endpoint(self):
        import copy

        source = dict(keys=[dict(t=i / 10, pose={"RightUpperArm": (0, 160 if i == 4 else 0, 0, 0, 0, 0)})
                            for i in range(11)])
        end = ms.blend_to_pose(copy.deepcopy(source), {"RightUpperArm": (0, 20, 0, 0, 0, 0)}, frames=2)
        self.assertEqual(end["keys"][:8], source["keys"][:8])
        self.assertAlmostEqual(end["keys"][-1]["pose"]["RightUpperArm"][1], 20)
        start = ms.blend_from_pose(copy.deepcopy(source), {"RightUpperArm": (0, 20, 0, 0, 0, 0)}, max_frames=2)
        self.assertEqual(start["keys"][3:], source["keys"][3:])
        self.assertAlmostEqual(start["keys"][0]["pose"]["RightUpperArm"][1], 20)

    def test_batch_clearance_matches_independent_scalar_geometry(self):
        rng = np.random.default_rng(19)
        points = rng.uniform(-2, 2, (3, 17, 3))
        radii = rng.uniform(0.05, 0.4, (3, 17))
        prims = B.primitives_world(B.fk_values({"UpperTorso": (18, 32, -14)}))
        zones = [(points[0, 0], 0.35)]
        actual = ms.clearance_values(points, radii, prims, zones)
        expected = np.array([[B.clearance([p], [r], prims, zones=zones)[0]
                              for p, r in zip(row, rad)] for row, rad in zip(points, radii)])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)

    def test_viterbi_scores_baked_upper_and_lower_rotations(self):
        def layer(turns, costs):
            joints = np.array([[B.quat_of(B.ry(turn)), B.quat_of(B.ry(turn)), B.quat_of(np.eye(3))] for turn in turns])
            return dict(costs=np.array(costs, float), elbows=np.zeros((2, 3)),
                        wquats=np.tile([1.0, 0, 0, 0], (2, 1)), joint_quats=joints)
        first = layer([0, 0], [0, 100])
        second = layer([100, 5], [0, 1])
        self.assertEqual(ms.viterbi([first, second]), [0, 1])

    def test_last_clearance_update_is_present_in_baked_pose(self):
        from unittest.mock import patch

        hilt = np.array([1.2, 0.8, -0.4])
        spec = dict(id="T_FINAL_ASSEMBLY", kind="carry", weapon="FIXTURE_SWEEP", grip="ONE",
                    length=0.04, refit=False, push_cap=0.05,
                    keys=[dict(t=0, hilt=hilt, blade=[0, 20]), dict(t=1, hilt=hilt, blade=[0, 20])])
        original = ms.Solver.evaluate

        def force_push(solver, pose, left_w=1.0):
            result = list(original(solver, pose, left_w))
            result[2], result[3], result[4] = -0.02, np.array([1.0, 0, 0]), 1.0
            return tuple(result)

        with patch.object(ms, "CLEARANCE_PASSES", 1), patch.object(ms.Solver, "evaluate", force_push):
            clip, report, results = ms.solve(spec)
        for key, result in zip(clip["keys"], results):
            frames = B.fk_values(key["pose"])
            actual = gfk.grip_point(frames, "Right")
            np.testing.assert_allclose(actual, hilt + [0.05, 0, 0], atol=1e-8)
            np.testing.assert_allclose(actual, gfk.grip_point(result["frames"], "Right"), atol=1e-8)
        self.assertAlmostEqual(report["hilt_push_max"], 0.05)


class Clearance(unittest.TestCase):
    def _thrust(self):
        # a spear held across the body: its butt end would pass through the torso
        return dict(
            id="T_CLIP", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", mask="full", length=0.4,
            keys=[
                # Current grip separates the hands by 2.3 studs. Across-body yaw keeps
                # both contacts reachable; the old forward probe required an unreachable left hand.
                dict(sec=0.0, hilt=[0.6, 0.8, 0.65], blade=[-70, 5], roll=0, left_hand=True),
                dict(sec=0.2, hilt=[0.6, 0.8, 0.65], blade=[-70, 5], roll=0, left_hand=True),
                dict(sec=0.4, hilt=[0.6, 0.8, 0.65], blade=[-70, 5], roll=0, left_hand=True),
            ],
        )

    def test_unconstrained_thrust_clips_and_the_solver_fixes_it(self):
        old = ms.CLEARANCE_PASSES
        try:
            ms.CLEARANCE_PASSES = 0
            _, rep_raw, _ = ms.solve(dict(self._thrust(), refit=False))
        finally:
            ms.CLEARANCE_PASSES = old
        self.assertLess(rep_raw["clearance_min"], -0.05, "the synthetic thrust must clip when left alone")
        _, rep, _ = ms.solve(self._thrust())
        self.assertGreater(rep["clearance_min"], rep_raw["clearance_min"] + 0.1)
        self.assertGreater(rep["clearance_min"], -0.15)

    def test_floor_is_kept(self):
        spec = self._thrust()
        for k in spec["keys"]:
            k["blade"] = [-70, -16]  # reachable two-hand pose, just below the floor margin
        _, rep, _ = ms.solve(spec)
        self.assertGreaterEqual(rep["floor_min"], clip_check.FLOOR_MIN)


class WorkedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solved = _solve_demos()
        cls.dir = tempfile.mkdtemp()
        gen.write_clips({k: v[0] for k, v in cls.solved.items()}, cls.dir)

    def path(self, name):
        return os.path.join(self.dir, name + ".rbxmx")

    def test_cut_passes_the_checker(self):
        r = clip_check.check_clip(self.path("DEMO_SWORD_CUT"), weapon="FIXTURE_SWEEP", grip="ONE",
                                  timeline=(0.2, 0.18, 0.4), azimuth=(55, -35), kind="SWEEP")
        self.assertEqual(r["fails"], [], r["fails"])
        self.assertGreaterEqual(r["clear"], clip_check.CLEAR_MIN)
        self.assertLess(r["edge"], clip_check.EDGE_ATTACK_MAX)

    def test_run_carry_blade_is_behind_with_edges_up_and_down(self):
        r = clip_check.check_clip(self.path("DEMO_SWORD_RUN"), weapon="FIXTURE_SWEEP", grip="ONE")
        self.assertEqual(r["fails"], [], r["fails"])
        _, _, data = preview_render.parse_clip(self.path("DEMO_SWORD_RUN"))
        g = grip_table.GRIPS[("FIXTURE_SWEEP", "ONE")]
        for _, pose, _ in data:
            w = gfk.weapon_world(B.fk(pose), g)
            tip = gfk.weapon_point(w, g["hi"])
            self.assertGreater(tip[2], 2.0, "the tip trails behind the player (+z is back)")
            self.assertLess(gfk.edge_vertical_error(w), clip_check.EDGE_CARRY_MAX)

    def test_transition_ends_on_the_run_loop(self):
        r = clip_check.check_clip(self.path("DEMO_SWORD_RUN"), weapon="FIXTURE_SWEEP", grip="ONE",
                                  chain_from=self.path("DEMO_SWORD_IDLE_TO_RUN"), chain_at=0.5)
        self.assertLess(r["chain"], 1.0)

    def test_carry_clips_drive_no_legs(self):
        _, _, data = preview_render.parse_clip(self.path("DEMO_SWORD_RUN"))
        driven = set().union(*[d for _, _, d in data])
        self.assertNotIn("LeftUpperLeg", driven)
        self.assertNotIn("LowerTorso", driven)
        self.assertIn("RightHand", driven)

    def test_attack_is_full_body_and_pelvis_travel_is_bounded(self):
        _, _, data = preview_render.parse_clip(self.path("DEMO_SWORD_CUT"))
        driven = set().union(*[d for _, _, d in data])
        for part in ("LowerTorso", "LeftUpperLeg", "RightFoot", "RightHand", "Head"):
            self.assertIn(part, driven)
        self.assertLessEqual(self.solved["DEMO_SWORD_CUT"][1]["pelvis_max"], ms.PELVIS_BUDGET + 1e-6)

    def test_weapon_trails_the_body(self):
        """With lag the hips run ahead of the weapon: the weapon channel is on the keyed time, the pelvis is not."""
        import copy

        spec = ms.load_spec(os.path.join(SPECS_DIR, "demo_sword_cut.py"))[0]
        flat = copy.deepcopy(spec)
        flat["lag"] = {}
        a, b = ms.Motion(spec), ms.Motion(flat)
        u = 0.3
        sa, sb = a.state_at(u), b.state_at(u)
        self.assertGreater(abs(float(np.dot(sa["q"], sb["q"]))), 1 - 1e-9, "the blade (last link) is on the keyed timeline")
        self.assertGreater(abs(sa["s"]["hip_yaw"] - sb["s"]["hip_yaw"]), 0.5, "the hips lead")
        ends = (a.state_at(0.0), a.state_at(1.0))
        self.assertAlmostEqual(ends[1]["s"]["hip_yaw"], 0.0, places=6)  # the lead fades: the clip still ends at rest

    def test_chained_attack_starts_on_the_previous_pose(self):
        cut = ms.load_spec(os.path.join(SPECS_DIR, "demo_sword_cut.py"))[0]
        chained = dict(
            id="DEMO_CHAIN", kind="attack", weapon="FIXTURE_SWEEP", grip="ONE", mask="full", length=0.7,
            chain_from=dict(spec="DEMO_SWORD_CUT", at=0.46), idle=cut["idle"],
            keys=[
                dict(sec=0.0, hilt=[0, 0, 0], blade=[0, 0]),
                dict(sec=0.2, hilt=[1.0, 1.4, -2.4], blade=[60, 0], edge="lead",
                     body=dict(hip_yaw=-10, torso_yaw=-20, lunge=[0, 0.4], pelvis_y=-0.3,
                               feet_L=[-0.6, -0.8], feet_R=[0.55, 0.1])),
                dict(sec=0.7, ref="idle", ease="recover"),
            ],
        )
        out = ms.solve_specs([cut, chained])
        d = tempfile.mkdtemp()
        gen.write_clips({"A": out["DEMO_SWORD_CUT"][0], "B": out["DEMO_CHAIN"][0]}, d)
        r = clip_check.check_clip(os.path.join(d, "B.rbxmx"), weapon="FIXTURE_SWEEP", grip="ONE",
                                  chain_from=os.path.join(d, "A.rbxmx"), chain_at=0.46)
        self.assertLess(r["chain"], clip_check.POSE_MATCH_MAX)


class MasksAndBaseline(unittest.TestCase):
    def test_mask_presets(self):
        self.assertIsNone(gen.resolve_mask(None))
        self.assertEqual(set(gen.resolve_mask("upper")), set(gen.resolve_mask("carry")))
        self.assertIn("RightHand", gen.resolve_mask("upper"))
        self.assertNotIn("LowerTorso", gen.resolve_mask("upper"))
        self.assertEqual(set(gen.resolve_mask("full")), set(gen.PARTS))
        self.assertEqual(gen.resolve_mask(("Head",)), ("Head",))
        self.assertEqual(gen.resolve_mask({"preset": "upper", "add": ["Head"], "remove": ["LeftHand"]}).count("Head"), 1)

    def test_mask_weights_in_baked_xml(self):
        keys = [{"t": 0.0, "pose": {}}, {"t": 1.0, "pose": {}}]
        for mask, driven, idle in (("upper", "RightHand", "LeftFoot"), ("full", "LeftFoot", None)):
            xml = gen.build("X", dict(keys=keys, length=0.1, loop=False, mask=mask))
            import re

            def weight(part):
                m = re.search(r'<string name="Name">' + part + r'</string>.*?<float name="Weight">(\d)</float>', xml, re.S)
                return int(m.group(1))

            self.assertEqual(weight(driven), 1)
            if idle:
                self.assertEqual(weight(idle), 0)
                self.assertEqual(weight("LowerTorso"), 0)
            else:
                self.assertEqual(weight("LowerTorso"), 1)

    def test_grip_roll_data(self):
        grips = grip_table.GRIPS
        self.assertEqual(grips[("FIXTURE_SWEEP", "ONE")]["rot"], (-45, 40, 0))
        self.assertEqual(grips[("FIXTURE_SWEEP", "TWO")]["rot"][1], 75)
        self.assertEqual(grips[("FIXTURE_HEAVY", "TWO")]["rot"][1], 75)
        self.assertEqual(grips[("FIXTURE_THRUST", "TWO")]["rot"][1], 0)
        grip_table.check_table()  # raises SystemExit on drift from Fixtures.luau

    def test_stance_clip_names_match_current_content(self):
        produced = set(gen.CLIPS) | gen.motion_spec_ids()
        stance_names = {name for name in produced if name.startswith("STANCE_")}
        self.assertEqual(stance_names, grip_table.expected_clip_names())

    def test_clips_regenerate_identically_to_git_head(self):
        """Unchanged locomotion clips still bake exactly as committed; solved stances replace legacy bakes."""
        root = gen.ROOT
        baseline = {name: clip for name, clip in gen.CLIPS.items() if not name.startswith("STANCE_")}
        checked = 0
        for name, clip in baseline.items():
            rel = f"assets/rbxm/animations/{name}.rbxmx"
            try:
                head = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, check=True).stdout
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.skipTest("git HEAD not available")
            self.assertEqual(gen.build(name, clip).replace("\r\n", "\n"), head.decode("utf-8").replace("\r\n", "\n"), name)
            checked += 1
        self.assertEqual(checked, len(baseline))


if __name__ == "__main__":
    unittest.main(verbosity=1)
