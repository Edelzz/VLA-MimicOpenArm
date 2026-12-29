"""Local RGB or aligned D415 preview. No frame storage or robot connection."""
import argparse
from contextlib import contextmanager, nullcontext
from pathlib import Path
import sys
import subprocess
import time

# Keep the Vision wheels isolated from the simulation environment.
if __name__ == "__main__" and "--hands" in sys.argv:
    sys.path.insert(0, str(Path(sys.prefix) / "vision"))

import cv2
import numpy as np


@contextmanager
def camera(source, index=0):
    """Yield a reader returning BGR, aligned depth in metres and host arrival time."""
    if source == "webcam":
        cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        try:
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open /dev/video{index}")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            def read():
                ok, image = cap.read()
                stamp = time.monotonic()
                if not ok:
                    raise RuntimeError("Webcam stopped delivering frames")
                return image, None, stamp

            yield read
        finally:
            cap.release()
        return

    import pyrealsense2 as rs
    device = next((d for d in rs.context().query_devices()
                   if "D415" in d.get_info(rs.camera_info.name)), None)
    if device is None:
        raise RuntimeError("D415 not detected. Check USB and device permissions.")
    cfg = rs.config()
    cfg.enable_device(device.get_info(rs.camera_info.serial_number))
    cfg.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    cfg.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
    align = rs.align(rs.stream.color)
    pipe = rs.pipeline()
    profile = pipe.start(cfg)
    try:
        scale = profile.get_device().first_depth_sensor().get_depth_scale()

        def read():
            frames = pipe.wait_for_frames(5000)
            stamp = time.monotonic()
            aligned = align.process(frames)
            color, depth = aligned.get_color_frame(), aligned.get_depth_frame()
            if not color or not depth:
                raise RuntimeError("Incomplete D415 frame pair")
            return (np.asanyarray(color.get_data()).copy(),
                    np.asanyarray(depth.get_data()).astype(np.float32) * scale, stamp)

        yield read
    finally:
        pipe.stop()


def preview(image, depth):
    h, w = image.shape[:2]
    x, y = w//2, h//2
    output = image.copy()
    missing = None
    if depth is not None:
        if depth.shape != (h, w):
            raise ValueError("Depth must be aligned to color")
        roi = depth[y-40:y+40, x-40:x+40]
        missing = np.count_nonzero(roi <= 0)
        heat = cv2.applyColorMap(np.clip(depth * 170, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        heat[depth <= 0] = 0
        cv2.rectangle(heat, (x-40, y-40), (x+39, y+39), (0, 255, 0), 2)
        output = np.hstack((output, heat))
    cv2.rectangle(output, (x-40, y-40), (x+39, y+39), (0, 255, 0), 2)
    return output, missing


@contextmanager
def hand_tracker():
    import mediapipe as mp

    model = Path(__file__).resolve().parents[2] / "results/models/hand_landmarker.task"
    if not model.is_file():
        raise RuntimeError(f"Missing MediaPipe model: {model}")
    vision = mp.tasks.vision
    options = vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model),
                                         delegate=mp.tasks.BaseOptions.Delegate.CPU),
        running_mode=vision.RunningMode.VIDEO, num_hands=1)
    with vision.HandLandmarker.create_from_options(options) as tracker:
        def detect(image, stamp):
            rgb = mp.Image(image_format=mp.ImageFormat.SRGB,
                           data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            result = tracker.detect_for_video(rgb, int(stamp*1000))
            if not result.hand_landmarks:
                return None
            points = np.array([(p.x, p.y) for p in result.hand_landmarks[0]])
            if points.shape != (21, 2) or not np.isfinite(points).all():
                return None
            return points * [image.shape[1], image.shape[0]]
        yield detect


def draw_hand(image, points):
    """Pixel coordinates on the unmirrored camera image, not metric XYZ."""
    text = "NO HAND"
    if points is not None:
        pixels = np.rint(points).astype(np.int32)
        for chain in ([0,1,2,3,4], [0,5,6,7,8], [5,9,10,11,12],
                      [9,13,14,15,16], [13,17,18,19,20], [17,0]):
            cv2.polylines(image, [pixels[chain]], False, (0, 225, 130), 2, cv2.LINE_AA)
        for i, xy in enumerate(pixels):
            cv2.circle(image, tuple(xy), 5 if i in (4, 8) else 3, (0, 160, 255), -1)
        u, v = np.rint(points[[0,5,9,13,17]].mean(axis=0)).astype(int)
        cv2.drawMarker(image, (u,v), (255,255,0), cv2.MARKER_CROSS, 24, 3)
        text = f"21 landmarks | palm ({u}, {v}) px"
    cv2.rectangle(image, (0,0), (image.shape[1]-1,36), (32,28,20), -1)
    cv2.putText(image, text, (10,25), cv2.FONT_HERSHEY_SIMPLEX, .62,
                (255,255,255) if points is not None else (70,100,255), 2)


class PalmTag:
    """Track one 36h11 ID 0 marker. No metric output without intrinsics and size."""

    def __init__(self, calibration=None, edge_mm=None):
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        params = cv2.aruco.DetectorParameters()
        params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.detector = cv2.aruco.ArucoDetector(dictionary, params)
        self.size = None
        if calibration is not None:
            with np.load(calibration, allow_pickle=False) as values:
                self.K = values["K"].astype(float)
                self.dist = values["dist"].astype(float).reshape(-1)
                self.size = tuple(values["image_size"])
            if (self.K.shape != (3, 3) or not np.isfinite(self.K).all()
                    or min(self.K[0, 0], self.K[1, 1]) <= 0
                    or self.dist.size not in (4, 5, 8, 12, 14) or not np.isfinite(self.dist).all()
                    or not np.isfinite(edge_mm) or edge_mm <= 0):
                raise ValueError("Invalid calibration or black border length")
            self.square = np.array([[-1,1,0], [1,1,0], [1,-1,0], [-1,-1,0]]) * (edge_mm/2000.)

    def detect(self, image):
        if self.size is not None and self.size != image.shape[1::-1]:
            raise ValueError("Camera resolution differs from calibration")
        corners, ids, _ = self.detector.detectMarkers(image)
        matches = [] if ids is None else np.flatnonzero(ids.ravel() == 0)
        if len(matches) != 1:
            return None
        pts = corners[matches[0]].reshape(4, 2).astype(float)
        # Intersect the diagonals to find the projected center under perspective.
        a, b, c, d = np.column_stack((pts, np.ones(4)))
        origin = np.cross(np.cross(a, c), np.cross(b, d))
        if abs(origin[2]) < 1e-9:
            return None
        uv = origin[:2] / origin[2]
        xyz = None
        if self.size is not None:
            ok, _, t = cv2.solvePnP(self.square, pts, self.K, self.dist,
                                    flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if not ok or not np.isfinite(t).all() or t[2, 0] <= 0:
                return None
            xyz = t.ravel()
        return pts, uv, xyz


def draw_tag(image, result):
    text = "NO TAG  |  36h11 ID 0"
    if result is not None:
        corners, uv, xyz = result
        cv2.polylines(image, [np.rint(corners).astype(np.int32)], True, (0,220,120), 2)
        cv2.drawMarker(image, tuple(np.rint(uv).astype(int)), (255,255,0), cv2.MARKER_CROSS, 18, 2)
        text = f"ID 0  ({uv[0]:.0f}, {uv[1]:.0f}) px"
        if xyz is not None:
            text += "  XYZ(m) " + " ".join(f"{v:.3f}" for v in xyz)
    cv2.rectangle(image, (0,0), (image.shape[1]-1,36), (32,28,20), -1)
    cv2.putText(image, text, (10,25), cv2.FONT_HERSHEY_SIMPLEX, .58, (255,255,255), 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["webcam", "d415"], required=True)
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--seconds", type=float, default=20.)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--tag", action="store_true", help="Detect AprilTag 36h11 ID 0")
    parser.add_argument("--calibration", type=Path, help="NPZ with K, dist, image_size (width,height)")
    parser.add_argument("--edge-mm", type=float, help="Measured outer black edge in mm")
    modes.add_argument("--hands", action="store_true", help="Draw 21 landmarks and palm center")
    args = parser.parse_args()
    if (args.calibration is None) != (args.edge_mm is None) or (args.calibration and not args.tag):
        parser.error("Use --tag with both --calibration and --edge-mm or neither")
    tag = PalmTag(args.calibration, args.edge_mm) if args.tag else None
    if (args.hands or args.tag) and args.source != "webcam":
        parser.error("Tracking requires --source webcam")
    if not 0 < args.seconds <= 300:
        parser.error("Use a duration in (0, 300] seconds")
    stamps, missing = [], []
    player = None
    detected = losses = recoveries = 0
    visible = False
    try:
        with (hand_tracker() if args.hands else nullcontext()) as detect, camera(args.source, args.index) as read:
            for _ in range(5):
                read()
            while True:
                image, depth, stamp = read()
                if tag is not None:
                    points = tag.detect(image)
                    output, count = image, None
                    draw_tag(output, points)
                elif detect is not None:
                    points = detect(image, stamp)
                    output, count = image, None
                    draw_hand(output, points)
                else:
                    output, count = preview(image, depth)
                if player is None:
                    h, w = output.shape[:2]
                    print(f"{args.source} color={image.shape[1]}x{h} depth={depth is not None} | Q to quit", flush=True)
                    player = subprocess.Popen(["ffplay", "-loglevel", "error", "-autoexit",
                        "-window_title", f"OpenArm | {args.source} | Q to quit", "-f", "rawvideo",
                        "-pixel_format", "bgr24", "-video_size", f"{w}x{h}", "-framerate", "60",
                        "-i", "pipe:0"], stdin=subprocess.PIPE)
                if player.poll() is not None:
                    break
                player.stdin.write(output.tobytes())
                stamps.append(stamp)
                if detect is not None or tag is not None:
                    found = points is not None
                    if visible and not found:
                        losses += 1
                    if not visible and found and detected:
                        recoveries += 1
                    visible = found
                    detected += int(found)
                if count is not None:
                    missing.append(count)
                if stamp-stamps[0] >= args.seconds:
                    break
    except BrokenPipeError:
        pass
    except RuntimeError as exc:
        parser.exit(1, f"{exc}\n")
    finally:
        if player is not None:
            try:
                player.stdin.close()
            except BrokenPipeError:
                pass
            player.wait()
    if len(stamps) < 2:
        parser.exit(1, "Insufficient frames for FPS")
    elapsed = stamps[-1]-stamps[0]
    print(f"source={args.source} frames={len(stamps)} duration={elapsed:.3f}s received={(len(stamps)-1)/elapsed:.2f} FPS")
    if tag is not None:
        print(f"ID0={detected} absent={len(stamps)-detected} losses={losses} recovered={recoveries}")
    if args.hands:
        print(f"21 landmarks={detected} no hand={len(stamps)-detected}")
    if missing:
        print(f"Center ROI 80x80 mean invalid={np.mean(missing):.1f}/6400 ({np.mean(missing)/64:.2f}%)")
    else:
        print("RGB only. Depth unavailable.")


if __name__ == "__main__":
    main()
