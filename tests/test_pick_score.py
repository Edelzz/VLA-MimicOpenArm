"""Day 13 unit checks. Synthetic measurements only, no physical pick trial."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import numpy as np
import yaml

from tools.openarm.record_episode import Episode, PickScore, sim


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.score = PickScore(.001)

    def feed(self, *, x=0., angle=0., margin=.01, fingers=0, table=True, height=0.):
        a = np.deg2rad(angle)
        c, s = np.cos(a), np.sin(a)
        self.score.update(self.score.last_step+1, np.array([x,0.,0.]),
                          np.array([[c,-s,0],[s,c,0],[0,0,1]]), height, margin,
                          table, table and not fingers, fingers)

    def start_window(self):
        self.feed(height=.06, table=False)
        self.assertEqual(self.score.max_lift, 0.)
        self.feed()
        self.feed(height=.05, fingers=2, table=False)
        self.feed(margin=0.)

    def test_continuous_duration_and_restarts(self):
        self.start_window()
        for _ in range(1999):
            self.feed()
        self.assertEqual(self.score.reason(), "NOT_STABLE")
        self.feed()
        self.assertIsNone(self.score.reason())
        self.feed(x=.0011)
        self.assertEqual(self.score.stable_s, 0.)
        self.feed(x=.0011, angle=1.1)
        self.assertEqual(self.score.resets, 2)
        self.feed(margin=-.0001)
        self.assertEqual(self.score.resets, 3)
        self.assertIsNone(self.score.stable_start)
        self.feed()
        self.assertEqual(self.score.stable_s, 0.)
        self.feed(fingers=1)
        self.assertIsNone(self.score.release_step)
        self.assertIsNone(self.score.stable_start)

    def test_no_skipped_steps(self):
        with self.assertRaises(ValueError):
            self.score.update(2, np.zeros(3), np.eye(3), 0., 0., True, True, 0)

    def test_metadata_from_score(self):
        # Temporary serializer fixture, not a recorded attempt. No renderer or IK.
        model, data = sim.load_home(tabletop=True)
        with tempfile.TemporaryDirectory() as temp:
            for aborted in (False, True):
                sim.reset_home(model, data)
                folder = Path(temp)/str(aborted)
                trial = Episode(model, None, folder)
                trial.begin(data)
                self.assertIsNone(trial.score.lift_step)
                trial.image = Mock()
                trial.apply(data, data.ctrl.copy(), "open")
                sim.mujoco.mj_step(model, data)
                trial.after_step(data)
                trial.finish(data, "synthetic interruption" if aborted else None)
                info = json.loads((folder/"0.json").read_text())
                ep, = yaml.safe_load((folder/"dataset/metadata.yaml").read_text())["episodes"]
                self.assertEqual(ep["id"], info["episode_id"])
                self.assertFalse(ep["success"])
                self.assertFalse(info["success"])
                self.assertEqual(info["failure_reason"], "LIFT_INSUFFICIENT")
                self.assertEqual(info["score"]["final_step"], 1)
                self.assertEqual(bool(info["controller_error"]), aborted)
