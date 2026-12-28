import unittest

import numpy as np

from tools.openarm.interfaces import HandCommand, HandInput
from tools.openarm.retargeting import retarget, synthetic_config


class RetargetingTest(unittest.TestCase):
    def setUp(self):
        self.config = synthetic_config()

    def check_position(self, hand, expected, scale=1):
        target = retarget(hand, 0.5, scale=scale, **self.config)
        np.testing.assert_allclose(target.xyz_robot_m, expected, atol=1e-12)
        self.assertEqual(target.limited_axes, ())

    def test_stationary(self):
        self.check_position([0, 0, .5], [.4, 0, .3])

    def test_up_down(self):
        self.check_position([0, -.1, .5], [.4, 0, .4])
        self.check_position([0, .1, .5], [.4, 0, .2])

    def test_left_right(self):
        self.check_position([-.1, 0, .5], [.4, .1, .3])
        self.check_position([.1, 0, .5], [.4, -.1, .3])

    def test_forward_back(self):
        self.check_position([0, 0, .6], [.5, 0, .3])
        self.check_position([0, 0, .4], [.3, 0, .3])

    def test_scale(self):
        hand = [.04, -.02, .54]
        self.check_position(hand, [.42, -.02, .31], .5)
        self.check_position(hand, [.44, -.04, .32], 1)

    def test_gripper(self):
        for grip in (0, 1):
            target = retarget([0, 0, .5], grip, scale=1, **self.config)
            self.assertEqual(target.grip, grip)

    def test_workspace(self):
        for hand, expected in [([1, 1, 0], [.2, -.25, .1]), ([-1, -1, 1], [.6, .25, .5])]:
            target = retarget(hand, 1, scale=1, **self.config)
            np.testing.assert_allclose(target.xyz_robot_m, expected)
            self.assertEqual(target.limited_axes, ("X", "Y", "Z"))

    def test_tracking_loss_and_recovery(self):
        stream = HandInput(initial_grip=1, max_age_s=.2, min_confidence=.7,
                           scale=1, **self.config)
        stream.update(HandCommand(1, (0, 0, .5), 1, True, .9, "synthetic"), 1)
        held = stream.update(HandCommand(1.1, (0, 0, .6), 0, True, .9, "synthetic"), 1.1)
        self.assertEqual(held.grip, 0)
        self.assertIs(stream.update(HandCommand(1.2, None, None, False, 0, "synthetic"), 1.2), held)
        self.assertTrue(stream.holding)
        self.assertIs(stream.update(HandCommand(1.3, (.2, 0, .7), 1, True, .9, "synthetic"), 1.3), held)
        resumed = stream.update(HandCommand(1.4, (.2, 0, .65), 1, True, .9, "synthetic"), 1.4)
        np.testing.assert_allclose(resumed.xyz_robot_m, [.45, 0, .3])
        self.assertEqual(resumed.grip, 1)
        self.assertIs(stream.update(None, 1.7), resumed)
        self.assertTrue(stream.holding)
