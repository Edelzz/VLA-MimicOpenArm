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
                              (20, 6, 16021), (21, 6, None), (9, 9, 16010), (10, 10, None), (30, 9, 16031), (31, 9, None)]:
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
