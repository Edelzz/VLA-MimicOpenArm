"""Synthetic camera tests, no hardware or personal images."""
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from tools.openarm.vision import PalmTag


class PalmTagTest(unittest.TestCase):
    def marker(self, marker_id=0):
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        image = np.full((480, 640), 255, np.uint8)
        image[160:240, 320:400] = cv2.aruco.generateImageMarker(dictionary, marker_id, 80)
        return image

    def test_loss_and_recovery(self):
        tag = PalmTag()
        image = self.marker()
        _, uv, xyz = tag.detect(image)
        np.testing.assert_allclose(uv, [359.5, 199.5], atol=.5)
        self.assertIsNone(xyz)
        hidden = image.copy()
        hidden[160:200] = 255
        self.assertIsNone(tag.detect(hidden))
        self.assertIsNone(tag.detect(self.marker(1)))
        np.testing.assert_allclose(tag.detect(image)[1], uv)

    def test_synthetic_pose(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.npz"
            np.savez(path, K=[[800, 0, 319.5], [0, 800, 239.5], [0, 0, 1]],
                     dist=np.zeros(5), image_size=[640, 480])
            tag = PalmTag(path, 40.)
        _, _, xyz = tag.detect(self.marker())
        # 40 mm at 400 mm projects to 80 px with a focal length of 800 px.
        np.testing.assert_allclose(xyz, [.02, -.02, .4], atol=.002)
        with self.assertRaises(ValueError):
            tag.detect(self.marker()[:240])

    def test_relative_units_and_directions(self):
        from tools.openarm.vision import AxisProbe
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "camera.npz"
            np.savez(path, K=[[800, 0, 319.5], [0, 800, 239.5], [0, 0, 1]],
                     dist=np.zeros(5), image_size=[640, 480])
            tag = PalmTag(path, relative=True)
            with self.assertRaises(ValueError):
                PalmTag(path, 40., relative=True)
        corners, center, xyz = tag.detect(self.marker())
        np.testing.assert_allclose(xyz, [.5, -.5, 10], atol=.05)
        probe = AxisProbe()
        np.testing.assert_allclose(probe.mapping @ [1,2,3], [1.5,-.5,-1])
        frame = np.zeros((480,640,3), np.uint8)
        for i, (_, axis, sign) in enumerate(probe.steps):
            point = xyz.copy()
            point[axis] += sign
            for dt in (0, 3, 3.2, 3.4, 3.8, 4):
                probe.update(frame, (corners, center, point), i*5 + dt)
        self.assertEqual(probe.passed, 6)

    def test_pair_static(self):
        from tools.openarm.vision import PairProbe
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "camera.npz"
            np.savez(path, K=[[800,0,319.5],[0,800,239.5],[0,0,1]],
                     dist=np.zeros(5), image_size=[640,480])
            pair = PairProbe(PalmTag(path, 40.))
        image = np.full((480,640), 255, np.uint8)
        image[155:235,280:360] = cv2.aruco.generateImageMarker(dictionary,0,80)
        self.assertIsNone(pair.measure(image.copy()))
        image[255:315,290:350] = cv2.aruco.generateImageMarker(dictionary,1,60)
        for i in range(13):
            frame = image.copy()
            if i == 5:
                frame.fill(255)
            pair.update(frame, float(i))
        self.assertTrue(pair.done)
        self.assertEqual((len(pair.rows),pair.frames), (10,11))
        row = pair.rows[0]
        self.assertAlmostEqual(row[8], .75, delta=.01)
        self.assertAlmostEqual(np.linalg.norm(row[:3]-row[3:6]), 45., delta=1.)
