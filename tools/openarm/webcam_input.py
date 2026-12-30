"""Project webcam landmarks onto a virtual plane for two-axis simulation input."""
import json
from pathlib import Path
import time

import cv2
import numpy as np

if __package__:
    from .hand_filter import OneEuro
    from .interfaces import HandCommand, HandInput
    from .pinch import Pinch, pinch_ratio
    from .retargeting import synthetic_config
else:
    from hand_filter import OneEuro
    from interfaces import HandCommand, HandInput
    from pinch import Pinch, pinch_ratio
    from retargeting import synthetic_config


def valid_ratio(points, size):
    ratio = pinch_ratio(points)
    if ratio is not None:
        selected = points[[0, 4, 5, 8, 9, 13, 17]]
        if (selected < 0).any() or (selected >= size).any():
            return None
    return ratio


class RGBDInput:
    """Use aligned metric depth and the color camera projection only."""
    def __init__(self, thresholds, intrinsics, *, synthetic=False):
        import pyrealsense2 as rs
        self.rs = rs
        self.intrinsics = intrinsics
        self.size = (intrinsics.width, intrinsics.height)
        self.source = "synthetic" if synthetic else "mediapipe_d415"
        cfg = json.loads(Path(thresholds).read_text())
        self.pinch = Pinch(cfg["close"], cfg["reopen"])
        self.filter = OneEuro()

    def command(self, points, stamp, depth_m):
        ratio = valid_ratio(points, self.size)
        if ratio is not None and depth_m is not None and depth_m.shape == self.size[::-1]:
            uv = points[[0, 5, 9, 13, 17]].mean(axis=0)
            u, v = np.rint(uv).astype(int)
            roi = depth_m[max(0,v-2):v+3, max(0,u-2):u+3]
            valid = roi[np.isfinite(roi) & (roi > 0)]
            if valid.size >= 13:
                xyz = self.rs.rs2_deproject_pixel_to_point(
                    self.intrinsics, uv.tolist(), float(np.median(valid)))
                grip = self.pinch.update(ratio)
                if grip is not None:
                    filtered = self.filter.update(xyz, stamp)
                    return HandCommand(stamp, tuple(filtered.tolist()), grip, True, 1., self.source)
        self.filter.update(None, stamp)
        return HandCommand(stamp, None, None, False, 0., self.source)


class WebcamInput:
    source = "mediapipe_plane"

    def __init__(self, calibration, thresholds):
        with np.load(calibration, allow_pickle=False) as data:
            self.K = data["K"].astype(float)
            self.dist = data["dist"].astype(float)
            self.size = tuple(data["image_size"])
        cfg = json.loads(Path(thresholds).read_text())
        self.pinch = Pinch(cfg["close"], cfg["reopen"])
        self.filter = OneEuro()

    def command(self, points, stamp, size):
        if tuple(size) != self.size:
            raise ValueError("Webcam size differs from calibration")
        ratio = valid_ratio(points, size)
        grip = self.pinch.update(ratio)
        if grip is None:
            self.filter.update(None, stamp)
            return HandCommand(stamp, None, None, False, 0., self.source)
        uv = points[[0, 5, 9, 13, 17]].mean(axis=0).astype(float)
        ray = cv2.undistortPoints(uv.reshape(1, 1, 2), self.K, self.dist).ravel()
        xyz = self.filter.update(np.r_[ray, 1.] * .5, stamp)
        return HandCommand(stamp, tuple(xyz.tolist()), grip, True, 1., self.source)


def planar_stream(reference):
    cfg = synthetic_config()
    cfg.update(gripper_reference_m=reference, workspace_min_m=[.31, -.33, .31],
               workspace_max_m=[.33, -.10, .45])
    return HandInput(initial_grip=.65, max_age_s=.2, min_confidence=.7, scale=.5, **cfg)


class CommandPreview:
    def __init__(self, index):
        root = Path(__file__).resolve().parents[2] / "results"
        self.input = WebcamInput(root/f"day06/webcam{index}.npz", root/"day09/pinch.json")
        self.stream = planar_stream([.32, -.16, .409892])
        self.anchors = self.holds = self.clips = 0
        self.positions = []
        self.grips = set()
        self.logged = -1.
        self.invalid = 0

    def update(self, image, points, stamp):
        cmd = self.input.command(points, stamp, image.shape[1::-1])
        self.invalid += int(not cmd.valid)
        before = self.stream.target
        target = self.stream.update(cmd, time.monotonic())
        if self.stream.holding:
            self.holds += 1
            state = "HOLD"
        elif target is before:
            self.anchors += 1
            state = "ANCHOR"
        else:
            self.positions.append(target.xyz_robot_m)
            self.grips.add(target.grip)
            self.clips += bool(target.limited_axes)
            state = "LIMIT" if target.limited_axes else "TRACK"
        if state in ("HOLD", "ANCHOR") and target is not before:
            raise AssertionError("Unexpected target change")
        xyz = " ".join(f"{v:.3f}" for v in target.xyz_robot_m)
        if stamp-self.logged >= 1 or state == "ANCHOR":
            print(f"{cmd} -> {state} world(m)={xyz} grip={target.grip}", flush=True)
            self.logged = stamp
        cv2.rectangle(image, (0,36), (image.shape[1]-1,99), (32,28,20), -1)
        cv2.putText(image, f"{state}  target(m) {xyz}  grip={target.grip:g}",
                    (8,60), cv2.FONT_HERSHEY_SIMPLEX,.56,(0,225,255),2)
        cv2.putText(image,f"Virtual Z=0.5m | valid={cmd.valid} | grip={cmd.grip}",
                    (8,89),cv2.FONT_HERSHEY_SIMPLEX,.56,(255,255,255),1)

    def report(self):
        print(f"invalid={self.invalid} anchors={self.anchors} hold={self.holds} updates={len(self.positions)} "
              f"clipped={self.clips} grips={sorted(self.grips)}")
        if self.positions:
            print("Target range XYZ (m)",np.min(self.positions,0),np.max(self.positions,0))
        else:
            raise RuntimeError("No valid target updates")
