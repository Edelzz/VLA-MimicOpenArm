import unittest

import numpy as np

from tools.openarm import collection as c


class PreflightTest(unittest.TestCase):
    def test_schedule(self):
        rows = [c.layout(i) for i in range(16001, 16065)]
        self.assertEqual(len({(r["cube"][1], r["goal"][1]) for r in rows}), 64)
        for a, b in zip(rows, rows[1:]):
            for key in ("cube", "goal"):
                self.assertNotEqual(a[key], b[key])
        with self.assertRaises(ValueError):
            c.layout(16065)

    def test_reset_and_neutral(self):
        m, d = c.sim.load_home(tabletop=True)
        poses = []
        for seed in (16001, 16064, 16001):
            c.reset(m, d, seed)
            poses.append(np.r_[d.qpos, d.site("goal").xpos])
            _, home, _, left = c.sim.prepare_mimic(m, d, neutral=np.array(c.NEUTRAL))
            np.testing.assert_array_equal(d.ctrl[left], home[left])
            self.assertLess(np.linalg.norm(c.sim.jaw_center(d)-c.NEUTRAL), .005)
        np.testing.assert_array_equal(poses[0], poses[2])
        self.assertFalse(np.array_equal(poses[0], poses[1]))


class OfficialTest(unittest.TestCase):
    def test_stop_conditions(self):
        from tools.collect import counts
        for n, wins, seed in [(0, 0, 16001), (19, 0, 16020), (20, 5, None),
                              (20, 6, 16021), (21, 6, None), (9, 9, 16010), (10, 10, None), (15, 10, None), (30, 9, 16031), (31, 9, None)]:
            rows = [dict(success=i < wins) for i in range(n)]
            self.assertEqual(counts(rows), (n, wins, seed))

    def test_interruption_counts_once(self):
        from tools import collect
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp, patch.object(collect, "BASE", Path(temp)):
            folder = Path(temp)/"trial-16001"
            folder.mkdir()
            collect.save(folder/"attempt.json", dict(scene_seed=16001, motion_scale=.7, official=True, status="started"))
            for _ in range(2):
                rows = collect.history()
                self.assertEqual(rows[0]["failure_reason"], "INTERRUPTED")
                self.assertEqual(collect.counts(rows), (1, 0, 16002))


class KeyboardTest(unittest.TestCase):
    def test_keyboard_with_hand_tracking(self):
        import glfw
        from unittest.mock import patch
        from tools.openarm.webcam_input import planar_stream
        sim = c.sim
        m, d = sim.load_home(tabletop=True)
        c.reset(m, d, 16011)
        ref, home, _, left = sim.prepare_mimic(m, d, neutral=np.array(c.NEUTRAL))
        stream = planar_stream(ref)
        stream.mapping['scale'] = c.SCALE
        keys = sim.DepthKeys()

        def step(t, key, expected, x, valid=True, grip=1):
            with patch.object(sim.time, 'monotonic', return_value=t+.01):
                if key:
                    keys(key)
                cmd = sim.HandCommand(t, (.01, -.02, .5) if t > 1 else (0., 0., .5),
                                      grip, valid, float(valid), "synthetic")
                old = d.ctrl.copy()
                state, applied = sim.apply_webcam(m, d, stream, cmd, t+.011, keys.consume(t+.011, .2))
            self.assertEqual(state, expected)
            self.assertAlmostEqual(stream.target.xyz_robot_m[0], x)
            if applied is None:
                np.testing.assert_array_equal(old, d.ctrl)
            sim.mujoco.mj_step(m, d, nstep=50 if t > 1.8 else 100)
            sim.mujoco.mj_forward(m, d)
            np.testing.assert_array_equal(home[left], d.ctrl[left])

        step(1., None, 'ANCHOR', .32)
        step(1.1, glfw.KEY_UP, 'TRACK', .325)
        np.testing.assert_allclose(stream.target.xyz_robot_m, [.325, -.242, .424])
        step(1.2, None, 'TRACK', .325)
        step(1.3, glfw.KEY_UP, 'TRACK', .33)
        step(1.4, glfw.KEY_UP, 'LIMIT', .33)
        step(1.5, glfw.KEY_DOWN, 'TRACK', .325, grip=0)
        self.assertEqual(stream.target.grip, 0)
        step(1.6, glfw.KEY_UP, 'HOLD', .325, valid=False)
        step(1.7, glfw.KEY_UP, 'ANCHOR', .325)
        step(1.8, glfw.KEY_DOWN, 'TRACK', .320)
        # Recompute IK as the fingers open, just as the live tracker does.
        for i in range(1, 16):
            step(1.8+i*.05, None, 'TRACK', .320)
        print('Hybrid target / FK mm', stream.target.xyz_robot_m*1000, sim.jaw_center(d)*1000)
        np.testing.assert_allclose(sim.jaw_center(d), stream.target.xyz_robot_m, atol=.005)
        with patch.object(sim.time, 'monotonic', return_value=2.6):
            keys(glfw.KEY_UP)
        self.assertEqual(keys.consume(2.85, .2), 0)
        with patch.object(sim, 'solve_xyz', return_value=(None, 100, 1.)):
            step(2.65, glfw.KEY_UP, 'IK_FAIL', .320)
        self.assertAlmostEqual(stream.mapping['gripper_reference_m'][0], .320)


class RehearsalTest(unittest.TestCase):
    def test_rehearsal_skips_official_history(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from tools import collect

        with TemporaryDirectory() as tmp, patch.object(collect, "BASE", Path(tmp)), \
                patch.object(collect, "config", return_value={}), \
                patch.object(collect, "history") as history, \
                patch.object(collect, "attempt") as attempt, \
                patch("sys.argv", ["collect.py", "--rehearsal"]):
            collect.main()
            attempt.assert_called_once_with(16001, {}, rehearsal=True)
            history.assert_not_called()
