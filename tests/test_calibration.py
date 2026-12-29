"""Synthetic tests for webcam intrinsics without reading webcam images."""
import unittest

import cv2
import numpy as np

from tools.openarm.vision import BoardCalibration


class CalibrationTest(unittest.TestCase):
    def test_duplicate_and_missing_views(self):
        grid = (np.indices((5, 8)).sum(axis=0) % 2 * 255).astype(np.uint8)
        board = cv2.resize(np.pad(grid, 1, constant_values=255), (500, 350),
                           interpolation=cv2.INTER_NEAREST)
        capture = BoardCalibration()
        for i in range(3):
            capture.update(cv2.cvtColor(board, cv2.COLOR_GRAY2BGR), float(i))
        self.assertEqual(len(capture.views), 1)
        with self.assertRaises(RuntimeError):
            capture.fit()

    def test_holdout(self):
        capture = BoardCalibration()
        capture.size = (640, 480)
        K = np.array([[600., 0., 320.], [0., 605., 240.], [0., 0., 1.]])
        obj = np.array([[x,y,0] for y in range(4) for x in range(7)], np.float32)
        for i in range(20):
            r = np.array([.3*np.sin(i), .4*np.cos(i), .12*np.sin(2*i)])
            t = np.array([-6. + (i%4)*2, -4. + (i//4)*1.2, 18. + i%3])
            pts, _ = cv2.projectPoints(obj, r, t, K, None)
            capture.views.append(pts)
        result = capture.fit()
        np.testing.assert_allclose(result["K"], K, atol=.01)
        self.assertLess(result["test_rms_px"], .001)
        capture.views[4][0] += 40
        with self.assertRaises(RuntimeError):
            capture.fit()
