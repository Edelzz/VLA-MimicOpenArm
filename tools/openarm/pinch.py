"""Calibrate a webcam pinch from image landmarks. No camera frames are stored."""
import json
from pathlib import Path

import numpy as np


def pinch_ratio(points):
    if points is None:
        return None
    p = np.asarray(points, dtype=float)
    if p.shape != (21, 2) or not np.isfinite(p).all():
        return None
    width = np.linalg.norm(p[5] - p[17])
    if width < 25:  # pixels at 640x480, avoid division by a foreshortened palm
        return None
    return float(np.linalg.norm(p[4] - p[8]) / width)


class Pinch:
    def __init__(self, close, reopen):
        if not 0 <= close < reopen < np.inf:
            raise ValueError("Invalid pinch thresholds")
        self.close, self.reopen = close, reopen
        self.grip = None

    @classmethod
    def calibrate(cls, opened, closed):
        if min(len(opened), len(closed)) < 20:
            raise RuntimeError("Insufficient valid samples for calibration")
        low = float(np.percentile(closed, 95))
        high = float(np.percentile(opened, 5))
        if not high - low >= .15:
            raise RuntimeError("Gestures overlap. Repeat with palm facing camera.")
        return cls(low + (high-low)/3, high - (high-low)/3)

    def update(self, ratio):
        if ratio is None or not np.isfinite(ratio) or ratio < 0:
            return None  # invalid input, retain previous state internally
        if ratio <= self.close:
            self.grip = 0.
        elif ratio >= self.reopen:
            self.grip = 1.
        return self.grip


class PinchTrial:
    """Two calibration phases, then three separate open/close cycles."""
    def __init__(self):
        self.start = self.detector = None
        self.phase = 0
        self.samples = [[], []]
        self.scores = np.zeros((6, 4), dtype=int)  # total, valid, matching, flips
        self.done = False
        self.events = []

    def update(self, image, points, stamp):
        import cv2
        ratio = pinch_ratio(points)
        if self.start is None:
            if ratio is None:
                return
            self.start = stamp
        t = stamp-self.start
        if self.phase < 2:
            i = self.phase
            prompt = ("OPEN", "PINCH")[i]
            if t >= 2 and ratio is not None:
                self.samples[i].append(ratio)
            title = f"CAL {i+1}/2   {prompt}   {len(self.samples[i])}/60"
            state = "CALIBRATING"
            if len(self.samples[i]) >= 60:
                self.phase += 1
                self.start = stamp
        else:
            if t >= 18:
                self.done = True
                return
            if self.detector is None:
                self.detector = Pinch.calibrate(*self.samples)
                print("Calibration medians OPEN/PINCH", [round(float(np.median(a)),4) for a in self.samples],
                      f"close={self.detector.close:.4f} reopen={self.detector.reopen:.4f}", flush=True)
            i = int(t//3)
            age = t%3
            expected = 1-i%2
            prompt = "OPEN" if expected else "PINCH"
            title = f"TEST {i+1}/6    {prompt}    {3-age:.1f}s"
            previous = self.detector.grip
            grip = self.detector.update(ratio)
            state = "INVALID / HOLD" if grip is None else f"grip={int(grip)}"
            changed = grip is not None and grip != previous
            if changed:
                self.events.append((round(t,2),int(grip)))
                print(f"t={t:.2f}s {prompt} ratio={ratio:.3f} grip={int(grip)}",flush=True)
            if age >= 1:
                self.scores[i] += [1, grip is not None, grip == expected, changed]
        text = f"ratio={ratio:.3f}" if ratio is not None else "NO VALID PALM"
        cv2.rectangle(image,(0,36),(image.shape[1]-1,106),(30,25,20),-1)
        cv2.putText(image,title,(10,65),cv2.FONT_HERSHEY_SIMPLEX,.74,(0,230,255),2)
        cv2.putText(image,f"{text}    {state}",(10,95),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),2)
        if ratio is not None:
            a,b = np.rint(points[[4,8]]).astype(int)
            cv2.line(image,tuple(a),tuple(b),(0,220,255),3)

    def report(self):
        if not self.done or self.detector is None:
            raise RuntimeError("Incomplete pinch trial")
        print("Rows OPEN/PINCH x3: total, valid, matches, transitions after 1s")
        print(self.scores)
        print("Totals", self.scores.sum(axis=0))
        if any(valid < 20 or matches < .9 * valid for _, valid, matches, _ in self.scores):
            raise RuntimeError("Inconclusive trial. Thresholds not saved.")
        path = Path(__file__).resolve().parents[2] / "results/day09/pinch.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(close=self.detector.close, reopen=self.detector.reopen,
                                        phases=self.scores.tolist(), events=self.events), indent=2))
        print("Saved thresholds and aggregate log:",path)
