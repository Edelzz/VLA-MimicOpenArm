"""Local RGB or aligned D415 preview. No frame storage or robot connection."""
import argparse
from contextlib import contextmanager, nullcontext
from pathlib import Path
import sys
import subprocess
import time

# Keep the Vision wheels isolated from the simulation environment.
if __name__ == "__main__" and ("--hands" in sys.argv or "--compare" in sys.argv or "--pinch" in sys.argv or "--commands" in sys.argv):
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

        read.intrinsics = profile.get_stream(rs.stream.color).as_video_stream_profile().get_intrinsics()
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

    def __init__(self, calibration=None, edge_mm=None, *, relative=False):
        if relative and (calibration is None or edge_mm is not None):
            raise ValueError("Relative mode requires intrinsics and no metric size")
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
                    or (not relative and (edge_mm is None or not np.isfinite(edge_mm) or edge_mm <= 0))):
                raise ValueError("Invalid calibration or black border length")
            self.square = np.array([[-1,1,0], [1,1,0], [1,-1,0], [-1,-1,0]]) * (.5 if relative else edge_mm/2000.)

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


def draw_tag(image, result, unit="m"):
    text = "NO TAG  |  36h11 ID 0"
    if result is not None:
        corners, uv, xyz = result
        cv2.polylines(image, [np.rint(corners).astype(np.int32)], True, (0,220,120), 2)
        cv2.drawMarker(image, tuple(np.rint(uv).astype(int)), (255,255,0), cv2.MARKER_CROSS, 18, 2)
        text = f"ID 0  ({uv[0]:.0f}, {uv[1]:.0f}) px"
        if xyz is not None:
            text += f"  XYZ({unit}) " + " ".join(f"{v:.3f}" for v in xyz)
    cv2.rectangle(image, (0,0), (image.shape[1]-1,36), (32,28,20), -1)
    cv2.putText(image, text, (10,25), cv2.FONT_HERSHEY_SIMPLEX, .58, (255,255,255), 2)


class BoardCalibration:
    """Use unit squares for intrinsics. Never infer metric scene scale."""
    pattern = (7, 4)
    required = 20

    def __init__(self):
        self.views = []
        self.previous = None
        self.last = -1.
        self.size = None

    def update(self, image, stamp):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        self.size = gray.shape[::-1]
        found, corners = cv2.findChessboardCornersSB(gray, self.pattern)
        status = "Show all 8 x 5 squares"
        if found:
            pts = corners.reshape(-1, 2)
            if pts[0, 0] > pts[-1, 0]:
                corners = corners[::-1].copy()
                pts = corners.reshape(-1, 2)
            status = "Hold still"
            if np.min(pts) < 8 or np.min(np.array(self.size)-pts) < 8:
                status = "Move away from edge"
            elif np.linalg.norm(pts[0]-pts[6]) < 95:
                status = "Move closer"
            elif any(np.linalg.norm(view-corners, axis=2).mean() < 22 for view in self.views):
                status = "Move or tilt phone"
            elif (self.previous is not None and stamp-self.last > .65 and
                  np.linalg.norm(self.previous-corners, axis=2).mean() < 4):
                self.views.append(corners.copy())
                self.last = stamp
                status = "Accepted"
                print(f"Board {len(self.views)}/{self.required}", flush=True)
            cv2.drawChessboardCorners(image, self.pattern, corners, True)
        self.previous = corners if found else None
        text = f"{len(self.views)}/{self.required}  {status}"
        cv2.rectangle(image, (0,0), (image.shape[1]-1,36), (32,28,20), -1)
        cv2.putText(image, text, (10,25), cv2.FONT_HERSHEY_SIMPLEX, .65, (255,255,255), 2)

    def fit(self):
        if len(self.views) < self.required:
            raise RuntimeError(f"Only {len(self.views)} views. No calibration saved.")
        obj = np.zeros((np.prod(self.pattern), 3), np.float32)
        obj[:, :2] = np.mgrid[:7,:4].T.reshape(-1,2)
        train = [v for i,v in enumerate(self.views) if i % 5 != 4]
        test = self.views[4::5]
        rms, K, dist, _, _ = cv2.calibrateCamera(
            [obj]*len(train), train, self.size, None, None, flags=cv2.CALIB_FIX_K3)
        residuals = []
        for view in test:
            ok, r, t = cv2.solvePnP(obj, view, K, dist)
            if not ok:
                raise RuntimeError("Held-out board pose failed")
            projected, _ = cv2.projectPoints(obj, r, t, K, dist)
            residuals.extend(np.linalg.norm(projected-view, axis=2).ravel())
        error = np.sqrt(np.mean(np.square(residuals)))
        print(f"train={len(train)} RMS={rms:.4f}px test={len(test)} RMS={error:.4f}px "
              f"p95={np.percentile(residuals,95):.4f}px")
        print("K", K, "dist", dist.ravel(), flush=True)
        w,h = self.size
        centers = np.array([v.mean(axis=(0,1)) for v in train])
        spread = np.ptp(centers, axis=0)
        if not (np.isfinite(dist).all() and 0 < K[0,2] < w and 0 < K[1,2] < h and
                .25*w < K[0,0] < 3*w and .8 < K[0,0]/K[1,1] < 1.25 and
                rms < 1. and error < 1. and spread[0] > .25*w and spread[1] > .2*h):
            raise RuntimeError("Quality check failed. Vary tilt, distance and image coverage.")
        return dict(K=K, dist=dist, image_size=self.size, train_rms_px=rms, test_rms_px=error)


class AxisProbe:
    """Guided sign checks in tag widths. No metric commands or robot control."""

    steps = (("CENTER", 0, 0), ("RIGHT", 0, 1), ("LEFT", 0, -1),
             ("UP", 1, -1), ("DOWN", 1, 1), ("AWAY", 2, 1), ("NEAR", 2, -1))

    def __init__(self):
        if __package__:
            from .retargeting import synthetic_config
        else:
            from retargeting import synthetic_config
        self.mapping = .5 * np.array(synthetic_config()["rotation"])
        self.stage = self.passed = 0
        self.center_u = None
        self.since = None
        self.anchor = None
        self.samples = []

    def update(self, image, result, stamp):
        label, axis, sign = self.steps[self.stage]
        if result is None:
            self.since = None
            self.samples.clear()
            return
        if self.since is None:
            self.since = stamp
        if self.center_u is None:
            self.center_u = int(result[1][0])
        if axis == 0:
            goal_u = int(np.clip(self.center_u + sign*image.shape[1]*.16, 70, image.shape[1]-70))
            cv2.line(image, (goal_u, 145), (goal_u, image.shape[0]-1), (255,0,255), 3)
        elapsed = stamp - self.since
        position = result[2]
        message = f"{label} + HOLD   {max(0, 4-elapsed):.1f}s"
        if self.anchor is not None:
            delta = position - self.anchor
            for y, name, vec in [(103, "Camera", delta), (130, "Robot x0.5", self.mapping @ delta)]:
                text = name + "  " + "  ".join(f"{v:+.2f}" for v in vec)
                cv2.putText(image, text, (10,y), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,220,255), 2)
        cv2.putText(image, message, (10,69), cv2.FONT_HERSHEY_SIMPLEX, .85, (0,255,100), 2)
        if elapsed >= 3:
            self.samples.append(position)
        if elapsed < 4 or len(self.samples) < 5:
            return
        median = np.median(self.samples, axis=0)
        if self.anchor is None:
            self.anchor = median
            self.center_u = int(result[1][0])
            print("CENTER tag widths", median.round(3), flush=True)
        else:
            movement = median - self.anchor
            good = sign*movement[axis] > .1
            self.passed += int(good)
            print(label, "OK" if good else "CHECK", "camera", movement.round(3),
                  "robot", (self.mapping @ movement).round(3), flush=True)
        self.stage += 1
        self.since = None
        self.samples.clear()


class PairProbe:
    """Static ID 0/1 test. All lengths depend on the assumed display scale."""
    def __init__(self, tag):
        self.tag = tag
        self.start = None
        self.warmup = []
        self.counts = np.zeros(2, dtype=int)
        self.frames = 0
        self.rows = []
        self.done = False

    def measure(self, image):
        tag = self.tag
        if image.shape[1::-1] != tag.size:
            raise ValueError("Camera resolution differs from calibration")
        corners, ids, _ = tag.detector.detectMarkers(image)
        self.present = [ids is not None and np.count_nonzero(ids == i) == 1 for i in (0,1)]
        self.counts += self.present
        poses, errors, sides = [], [], []
        for marker, scale in enumerate((1., .75)):
            matches = [] if ids is None else np.flatnonzero(ids.ravel() == marker)
            if len(matches) != 1:
                return None
            pts = corners[matches[0]].reshape(4,2).astype(float)
            square = tag.square * scale
            ok, r, t = cv2.solvePnP(square, pts, tag.K, tag.dist,
                                    flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if not ok or not np.isfinite(t).all() or t[2,0] <= 0:
                return None
            projected, _ = cv2.projectPoints(square, r, t, tag.K, tag.dist)
            errors.append(np.sqrt(np.mean(np.sum((projected.reshape(4,2)-pts)**2, axis=1))))
            poses.append(t.ravel()*1000)
            sides.append(np.linalg.norm(pts-np.roll(pts,1,axis=0), axis=1).mean())
            cv2.polylines(image, [np.rint(pts).astype(np.int32)], True, (0,255,0), 2)
        return np.r_[poses[0], poses[1], errors, sides[1]/sides[0]]

    def update(self, image, stamp):
        row = self.measure(image)
        text = "  ".join(f"ID{i}: {'OK' if visible else 'missing'}" for i,visible in enumerate(self.present))
        if self.start is None:
            self.warmup.append((stamp, row is not None))
            while len(self.warmup) > 1 and self.warmup[1][0] <= stamp - 2:
                self.warmup.pop(0)
            fraction = np.mean([ok for _,ok in self.warmup])
            text += f"  ready {fraction:.0%}"
            if stamp-self.warmup[0][0] >= 2 and fraction >= .8 and row is not None:
                self.start = stamp
                print("Paired measurement started", flush=True)
        if self.start is not None:
            self.frames += 1
            if row is not None:
                self.rows.append(row)
            elapsed = stamp - self.start
            self.done = elapsed >= 10
            text = f"Hold still {max(0,10-elapsed):.1f}s  OK {len(self.rows)}/{self.frames}"
            if self.done:
                self.elapsed = elapsed
        cv2.rectangle(image,(0,0),(image.shape[1]-1,36),(32,28,20),-1)
        cv2.putText(image,text,(10,25),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),2)

    def report(self):
        print("Full preview ID0/ID1 counts", self.counts)
        if not self.done or len(self.rows) < 2:
            raise RuntimeError("Incomplete paired measurement")
        a = np.array(self.rows)
        print(f"paired={len(a)}/{self.frames} missing={1-len(a)/self.frames:.2%} "
              f"fps={(self.frames-1)/self.elapsed:.2f}")
        for i in range(2):
            xyz = a[:,3*i:3*i+3]
            print(f"ID{i} XYZ mean mm={xyz.mean(0).round(3)} std mm={xyz.std(0,ddof=1).round(3)} "
                  f"reprojection RMS={np.sqrt(np.mean(a[:,6+i]**2)):.3f}px")
        # Centers are 900 display pixels apart, large marker spans 800.
        expected = self.tag.square[1,0]*2000 * 900/800
        distances = np.linalg.norm(a[:,:3]-a[:,3:6], axis=1)
        print(f"projected side ratio median={np.median(a[:,8]):.4f} nominal=0.75 "
              f"center distance median={np.median(distances):.3f}mm nominal={expected:.3f}mm "
              f"median absolute deviation from nominal={np.median(abs(distances-expected)):.3f}mm")


class TrackingTrial:
    """Compare unfiltered 2D observations against an identical visual cue."""
    phases = (("HOLD", 5., 0.), ("SLOW", 8., 4.), ("FAST", 6., 2.))

    def __init__(self, source):
        self.source = source
        self.start = self.ready = self.size = None
        self.done = False
        self.data = {}

    def update(self, image, point, stamp, ms):
        h, w = image.shape[:2]
        if self.size is None:
            self.size = (w, h)
        if self.size != (640,480):
            raise RuntimeError("Comparison requires 640x480")
        if self.start is None:
            if point is None or abs(point[0]-w/2) > 45:
                self.ready = None
            elif self.ready is None:
                self.ready = stamp
            elif stamp-self.ready >= 1:
                self.start = stamp
        x = w/2
        title = "Align cyan + with purple line"
        if self.start is not None:
            elapsed = stamp-self.start
            cycle = sum(duration for _,duration,_ in self.phases)
            rep = int(elapsed/cycle)+1
            if rep > 2:
                self.done = True
                return
            t = elapsed % cycle
            for phase, duration, period in self.phases:
                if t < duration:
                    break
                t -= duration
            if period:
                x += .09*w*np.sin(2*np.pi*t/period)
            title = f"{self.source}  {rep}/2  {phase}  {duration-t:.1f}s"
            if phase != "HOLD" or t >= 1.5:
                uv = (np.nan,np.nan) if point is None else point
                self.data.setdefault((rep,phase),[]).append((stamp,*uv,x,ms))
        cv2.line(image,(round(x),85),(round(x),h-1),(255,0,255),2)
        if point is not None:
            cv2.drawMarker(image, tuple(np.rint(point).astype(int)), (255,255,0),
                           cv2.MARKER_CROSS, 22, 3)
        cv2.putText(image,title,(10,68),cv2.FONT_HERSHEY_SIMPLEX,.75,(0,230,255),2)

    def report(self):
        if not self.done or len(self.data) != 6:
            raise RuntimeError("Incomplete comparison. Align target and repeat.")
        for key, samples in list(self.data.items()) + [("ALL",sum(self.data.values(),[]))]:
            a = np.array(samples)
            valid = a[np.isfinite(a[:,1])]
            median,p95 = np.percentile(a[:,4],[50,95])
            print(f"{self.source} {key} valid={len(valid)}/{len(a)} "
                  f"missing={100*(1-len(valid)/len(a)):.2f}% "
                  f"ms={median:.2f}/{p95:.2f}",end=" ")
            if len(valid)<2:
                print("insufficient")
                continue
            if key != "ALL" and key[1]=="HOLD":
                jitter = np.linalg.norm(valid[:,1:3].std(axis=0))
                print(f"jitter={jitter:.2f}px",end=" ")
            print(f"X_MAE={np.mean(abs(valid[:,1]-valid[:,3])):.2f}px")


def open_preview(source, w, h):
    return subprocess.Popen(["ffplay", "-loglevel", "error", "-autoexit",
        "-window_title", f"OpenArm | {source} | Q to quit", "-f", "rawvideo",
        "-pixel_format", "bgr24", "-video_size", f"{w}x{h}", "-framerate", "60",
        "-i", "pipe:0"], stdin=subprocess.PIPE)


def webcam_worker(latest, stop, errors, status):
    """Single producer, newest frame only. No webcam images leave this thread."""
    if __package__:
        from .webcam_input import WebcamInput
    else:
        from webcam_input import WebcamInput

    root = Path(__file__).resolve().parents[2] / "results"
    player = None
    try:
        source = WebcamInput(root/"day06/webcam0.npz", root/"day09/pinch.json")
        with hand_tracker() as detect, camera("webcam") as read:
            player = open_preview("webcam mimic",640,480)
            while not stop.is_set() and player.poll() is None:
                image, _, stamp = read()
                points = detect(image, stamp)
                latest.append(source.command(points, stamp, image.shape[1::-1]))
                draw_hand(image, points)
                cv2.putText(image,status[0],(12,67),cv2.FONT_HERSHEY_SIMPLEX,.65,(0,220,255),2)
                player.stdin.write(image.tobytes())
    except BrokenPipeError:
        pass
    except Exception as exc:
        errors.append(exc)
    finally:
        stop.set()
        if player is not None:
            player.terminate()
            player.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["webcam", "d415"], required=True)
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--seconds", type=float, default=20.)
    modes = parser.add_mutually_exclusive_group()
    parser.add_argument("--short-sweep", action="store_true", help="Reduce filter test motion to 9% per side")
    modes.add_argument("--commands", action="store_true", help="Preview HandCommand from webcam or D415")
    modes.add_argument("--pinch", action="store_true", help="Calibrate and test pinch gestures")
    modes.add_argument("--compare", choices=("hand","tag"), help="Two guided 2D tracking trials")
    modes.add_argument("--filter-test", action="store_true", help="Compare raw and filtered ID 0")
    modes.add_argument("--tag-pair", action="store_true", help="Static two-tag scale check")
    modes.add_argument("--calibrate", action="store_true", help="Calibrate from 8 x 5 checkerboard")
    modes.add_argument("--tag-axes", action="store_true", help="Check relative XYZ in tag widths")
    modes.add_argument("--tag", action="store_true", help="Detect AprilTag 36h11 ID 0")
    modes.add_argument("--tag-horizontal", action="store_true", help="Repeat horizontal checks only")
    parser.add_argument("--calibration", type=Path, help="NPZ with K, dist, image_size (width,height)")
    parser.add_argument("--edge-mm", type=float, help="Measured outer black edge in mm")
    modes.add_argument("--hands", action="store_true", help="Draw 21 landmarks and palm center")
    args = parser.parse_args()
    preview_commands = None
    if args.commands:
        if __package__:
            from .webcam_input import CommandPreview, RGBDInput
        else:
            from webcam_input import CommandPreview, RGBDInput
        if args.source == "webcam":
            preview_commands = CommandPreview(args.index)
        args.hands = True
    pinch = None
    if args.pinch:
        if args.seconds < 30:
            parser.error("Use --seconds 60 or longer for the pinch trial")
        if __package__:
            from .pinch import PinchTrial
        else:
            from pinch import PinchTrial
        pinch = PinchTrial()
        args.hands = True
    compare = TrackingTrial(args.compare) if args.compare else None
    if compare:
        if args.seconds < 40:
            parser.error("Use --seconds 90 to allow both repetitions")
        args.hands = args.compare == "hand"
        args.tag = args.compare == "tag"
    if args.short_sweep and not args.filter_test:
        parser.error("--short-sweep requires --filter-test")
    if args.filter_test and args.seconds < 30:
        parser.error("Use --seconds 60 or longer for a 29 s trial")
    if (args.calibration is None) != (args.edge_mm is None) or (args.calibration and (not args.tag or compare)):
        parser.error("Use --tag with both --calibration and --edge-mm or neither")
    probe = AxisProbe() if args.tag_axes or args.tag_horizontal else None
    if args.tag_horizontal:
        probe.steps = probe.steps[:3]
    tag = PalmTag(args.calibration, args.edge_mm) if args.tag else None
    pair = None
    trial = None
    if probe or args.tag_pair or args.filter_test:
        path = Path(__file__).resolve().parents[2] / f"results/day06/webcam{args.index}.npz"
        if not path.is_file():
            parser.error("Run --calibrate first")
        if args.filter_test:
            if __package__:
                from .hand_filter import FilterTrial
            else:
                from hand_filter import FilterTrial
            trial = FilterTrial(amplitude=.09 if args.short_sweep else .18)
            tag = PalmTag(path, 56.97)
        elif args.tag_pair:
            pair = PairProbe(PalmTag(path, 56.97))
        else:
            tag = PalmTag(path, relative=True)
    board = BoardCalibration() if args.calibrate else None
    if (args.hands or tag or pair or args.calibrate) and args.source != "webcam" and not args.commands:
        parser.error("Tracking requires --source webcam")
    if not 0 < args.seconds <= 300:
        parser.error("Use a duration in (0, 300] seconds")
    stamps, missing = [], []
    player = None
    detected = losses = recoveries = 0
    visible = False
    try:
        with (hand_tracker() if args.hands else nullcontext()) as detect, camera(args.source, args.index) as read:
            rgbd = None
            if args.commands and args.source == "d415":
                thresholds = Path(__file__).resolve().parents[2] / "results/day09/pinch.json"
                rgbd = RGBDInput(thresholds, read.intrinsics)
            for _ in range(5):
                read()
            while True:
                image, depth, stamp = read()
                if compare:
                    if tag:
                        points = tag.detect(image)
                        point = points[1] if points is not None else None
                    else:
                        points = detect(image, stamp)
                        point = points[[0,5,9,13,17]].mean(axis=0) if points is not None else None
                    ms = (time.monotonic()-stamp)*1000
                    output, count = image, None
                    if tag:
                        draw_tag(output, points)
                    else:
                        draw_hand(output, points)
                    compare.update(output, point, stamp, ms)
                elif pair is not None:
                    pair.update(image, stamp)
                    output, count = image, None
                elif board is not None:
                    board.update(image, stamp)
                    output, count = image, None
                elif tag is not None:
                    points = tag.detect(image)
                    output, count = image, None
                    draw_tag(output, points, "edge" if probe else "m")
                    if trial:
                        trial.update(output, points, stamp, tag)
                    if probe:
                        probe.update(output, points, stamp)
                elif detect is not None:
                    points = detect(image, stamp)
                    output, count = image, None
                    draw_hand(output, points)
                    if rgbd is not None:
                        cmd = rgbd.command(points, stamp, depth)
                        xyz = np.round(cmd.xyz_camera_m, 3) if cmd.valid else "missing"
                        cv2.putText(output, f"XYZ(m) {xyz} grip={cmd.grip} valid={cmd.valid}",
                                    (8,60), cv2.FONT_HERSHEY_SIMPLEX, .54, (0,225,255), 2)
                        if len(stamps) % 30 == 0:
                            print(cmd, flush=True)
                    if preview_commands:
                        preview_commands.update(output, points, stamp)
                    if pinch:
                        pinch.update(output, points, stamp)
                else:
                    output, count = preview(image, depth)
                if player is None:
                    h, w = output.shape[:2]
                    print(f"{args.source} color={image.shape[1]}x{h} depth={depth is not None} | Q to quit", flush=True)
                    player = open_preview(args.source,w,h)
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
                if pinch and pinch.done:
                    break
                if compare and compare.done:
                    break
                if trial and trial.done:
                    break
                if pair and pair.done:
                    break
                if probe and probe.stage == len(probe.steps):
                    break
                if board is not None and len(board.views) >= board.required:
                    break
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
    if preview_commands:
        preview_commands.report()
    if pinch:
        try:
            pinch.report()
        except RuntimeError as exc:
            parser.exit(1, str(exc))
    if compare:
        if not compare.done:
            parser.exit(1, "Incomplete comparison. Align target and repeat.\n")
        compare.report()
        return
    if trial:
        if not trial.done:
            parser.exit(1, "Incomplete filter trial\n")
        trial.report()
    if pair:
        try:
            pair.report()
        except RuntimeError as exc:
            parser.exit(1, str(exc))
        return
    if board is not None:
        try:
            params = board.fit()
        except RuntimeError as exc:
            parser.exit(1, f"{exc}\n")
        path = Path(__file__).resolve().parents[2] / f"results/day06/webcam{args.index}.npz"
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, **params)
        print("Saved intrinsics only:", path)
        return
    if tag is not None:
        print(f"ID0={detected} absent={len(stamps)-detected} losses={losses} recovered={recoveries}")
    if probe:
        print(f"Signs: {probe.passed}/{len(probe.steps)-1} passed, {max(0,probe.stage-1)} attempted, units=tag widths")
    if args.hands:
        print(f"21 landmarks={detected} no hand={len(stamps)-detected}")
    if missing:
        print(f"Center ROI 80x80 mean invalid={np.mean(missing):.1f}/6400 ({np.mean(missing)/64:.2f}%)")
    elif args.source == "webcam":
        print("RGB only. Depth unavailable.")


if __name__ == "__main__":
    main()
