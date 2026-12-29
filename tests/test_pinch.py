import unittest
import numpy as np

from tools.openarm.pinch import Pinch, pinch_ratio


class PinchTest(unittest.TestCase):
    def test_scale(self):
        p = np.zeros((21,2))
        p[5,0], p[8,1] = 100, 50
        for scale in (.5, 1, 2):
            self.assertEqual(pinch_ratio(scale*p+20), .5)
        self.assertIsNone(pinch_ratio(p*.1))
        self.assertIsNone(pinch_ratio(None))

    def test_hysteresis(self):
        detector = Pinch(.3, .6)
        self.assertEqual([detector.update(r) for r in (.5,.6,.45,.3,None,.5,.6)],
                         [None,1,1,0,None,0,1])

    def test_separation(self):
        detector = Pinch.calibrate([1.]*30,[.1]*30)
        self.assertAlmostEqual(detector.close, .4)
        self.assertAlmostEqual(detector.reopen, .7)
        with self.assertRaises(RuntimeError):
            Pinch.calibrate([.5]*30,[.45]*30)

    def test_guided_trial_waits_for_valid_samples(self):
        from tools.openarm.pinch import PinchTrial
        trial = PinchTrial()
        frame = np.zeros((480,640,3), np.uint8)
        p = np.zeros((21,2))
        p[5,0] = 100
        for i in range(1000):
            t = i/30
            if trial.phase < 2:
                opened = trial.phase == 0
            else:
                opened = int((t-trial.start)//3)%2 == 0
            p[8,0] = 100 if opened else 10
            trial.update(frame, None if 65 < i < 100 else p, t)
            if trial.done:
                break
        self.assertTrue(trial.done)
        self.assertEqual(list(map(len,trial.samples)),[60,60])
        np.testing.assert_equal(trial.scores[:,2],trial.scores[:,0])
