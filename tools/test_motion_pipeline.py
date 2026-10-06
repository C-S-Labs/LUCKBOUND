"""Tests of the motion pipeline: python tools/test_motion_pipeline.py  (plain unittest, prints OK / FAIL).

Covers: the R15 body model, equivalence of the new FK with the old tools/grip_fk.py on old inputs, the IK (reach,
limits), the shortest-twist rule, the body-clearance constraint on a synthetic thrust that would clip, the worked
examples against the checker, the mask presets, the grip roll data, and that the baseline clips regenerate
byte-identically to git HEAD.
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

    def test_edges_vertical_in_the_hanging_grip(self):
        # Rotation.Y 105 / 75 put the sword's edges at the head and the feet when the arm hangs.
        for key in (("FIXTURE_SWEEP", "ONE"), ("FIXTURE_SWEEP", "TWO"), ("FIXTURE_HEAVY", "TWO")):
            w = gfk.weapon_world(B.fk_values({}), grip_table.GRIPS[key])
            self.assertLess(gfk.edge_vertical_error(w), 30.0, key)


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

    def test_idle_to_run_twist_is_continuous(self):
        solved = _solve_demos()
        clip = solved["DEMO_SWORD_IDLE_TO_RUN"][0]
        worst = 0.0
        for a, b in zip(clip["keys"], clip["keys"][1:]):
            for part in ("RightUpperArm", "RightLowerArm", "RightHand"):
                worst = max(worst, max(abs(x - y) for x, y in zip(a["pose"][part][:3], b["pose"][part][:3])))
        self.assertLess(worst, 100.0, "no joint may jump between baked frames (the long way round)")


class Clearance(unittest.TestCase):
    def _thrust(self):
        # a spear held across the body: its butt end would pass through the torso
        return dict(
            id="T_CLIP", kind="attack", weapon="FIXTURE_THRUST", grip="TWO", mask="full", length=0.4,
            keys=[
                dict(sec=0.0, hilt=[0.55, 1.0, -0.3], blade=[-25, 5], roll=0, left_hand=True),
                dict(sec=0.2, hilt=[0.5, 1.0, -0.5], blade=[-20, 5], roll=0, left_hand=True),
                dict(sec=0.4, hilt=[0.55, 1.0, -0.3], blade=[-25, 5], roll=0, left_hand=True),
            ],
        )

    def test_unconstrained_thrust_clips_and_the_solver_fixes_it(self):
        old = ms.CLEARANCE_PASSES
        try:
            ms.CLEARANCE_PASSES = 1
            _, rep_raw, _ = ms.solve(self._thrust())
        finally:
            ms.CLEARANCE_PASSES = old
        self.assertLess(rep_raw["clearance_min"], -0.05, "the synthetic thrust must clip when left alone")
        _, rep, _ = ms.solve(self._thrust())
        self.assertGreater(rep["clearance_min"], rep_raw["clearance_min"] + 0.1)
        self.assertGreater(rep["clearance_min"], -0.15)

    def test_floor_is_kept(self):
        spec = self._thrust()
        for k in spec["keys"]:
            k["blade"] = [0, -20]  # tip driven towards the floor
        _, rep, _ = ms.solve(spec)
        self.assertGreaterEqual(rep["floor_min"], ms.FLOOR_MARGIN - 0.02)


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
        self.assertEqual(grips[("FIXTURE_SWEEP", "ONE")]["rot"][1], 105)
        self.assertEqual(grips[("FIXTURE_SWEEP", "TWO")]["rot"][1], 75)
        self.assertEqual(grips[("FIXTURE_HEAVY", "TWO")]["rot"][1], 75)
        self.assertEqual(grips[("FIXTURE_THRUST", "TWO")]["rot"][1], 0)
        grip_table.check_table()  # raises SystemExit on drift from Fixtures.luau

    def test_clips_regenerate_identically_to_git_head(self):
        """The 20 baseline clips and the 53 STANCE_* clips still bake exactly as committed."""
        root = gen.ROOT
        checked = 0
        for name, clip in gen.CLIPS.items():
            rel = f"assets/rbxm/animations/{name}.rbxmx"
            try:
                head = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, check=True).stdout
            except (subprocess.CalledProcessError, FileNotFoundError):
                self.skipTest("git HEAD not available")
            self.assertEqual(gen.build(name, clip).replace("\r\n", "\n"), head.decode("utf-8").replace("\r\n", "\n"), name)
            checked += 1
        self.assertEqual(checked, 20 + 53)


if __name__ == "__main__":
    unittest.main(verbosity=1)
