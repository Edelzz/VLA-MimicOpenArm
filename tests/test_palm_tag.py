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
