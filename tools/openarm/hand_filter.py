"""One Euro filtering of camera-frame XYZ in metres, and paired measurements."""
import numpy as np


class OneEuro:
    """Independent adaptive cutoff per axis. Reset on loss or long gaps."""

    def __init__(self, minimum_hz=1.0, beta=15., derivative_hz=1.):
        if not (minimum_hz > 0 and beta >= 0 and derivative_hz > 0):
            raise ValueError("Invalid filter parameters")
        self.minimum_hz = minimum_hz
        self.beta = beta
        self.derivative_hz = derivative_hz
        self.last = None

    def update(self, xyz, stamp):
        if xyz is None:
            self.last = None
            return None
        x = np.asarray(xyz, dtype=float)
        if x.shape != (3,) or not np.isfinite(x).all() or not np.isfinite(stamp):
            raise ValueError("Expected finite XYZ and timestamp")
        if self.last is None or stamp-self.last > .2:
            self.value = x.copy()
            self.velocity = np.zeros(3)
        else:
            dt = stamp-self.last
            if dt <= 0:
                raise ValueError("Timestamps must increase")

            def alpha(hz):
                return 1 / (1 + 1/(2*np.pi*hz*dt))

            self.velocity += alpha(self.derivative_hz)*((x-self.raw)/dt-self.velocity)
            cutoff = self.minimum_hz + self.beta*np.abs(self.velocity)
            self.value += alpha(cutoff)*(x-self.value)
        self.raw = x.copy()
        self.last = stamp
        return self.value.copy()


def crossing_lags(rows):
    """Match same-direction X crossings within 0.5 s, skipping tracking gaps."""
    center = np.mean(np.percentile(rows[:,1], [10, 90]))
    if np.ptp(rows[:,1]) < .01:
        return []
    lags = []
    pending = None
    for a,b in zip(rows, rows[1:]):
        dt = b[0]-a[0]
        if dt > .2 or a[7] != b[7]:
            pending = None
            continue
        for col in (1,4):
            if (a[col] < center) == (b[col] < center):
                continue
            sign = np.sign(b[col]-a[col])
            t = a[0]+dt*(center-a[col])/(b[col]-a[col])
            if col == 1:
                pending = (t,sign)
            elif pending and sign == pending[1] and 0 <= t-pending[0] <= .5:
                lags.append(1000*(t-pending[0]))
                pending = None
    return lags


class FilterTrial:
    phases = (("HOLD", 7., 0.), ("SLOW", 12., 6.), ("FAST", 10., 2.5))

    def __init__(self, amplitude=.18):
        self.amplitude = amplitude
        self.filter = OneEuro()
        self.start = None
        self.segment = 0
        self.done = False
        self.rows = {name: [] for name, _, _ in self.phases}
        self.counts = dict.fromkeys(self.rows, 0)

    def update(self, image, result, stamp, tag):
        import cv2
        xyz = result[2] if result is not None else None
        smooth = self.filter.update(xyz, stamp)
        if self.start is None:
            if xyz is None:
                return
            self.start = stamp
        elapsed = stamp-self.start
        for name, duration, period in self.phases:
            if elapsed < duration:
                break
            elapsed -= duration
        else:
            self.done = True
            return
        if name != "HOLD" or elapsed >= 2:
            self.counts[name] += 1
            if xyz is None:
                self.segment += 1
            else:
                self.rows[name].append([stamp, *xyz, *smooth, self.segment])
        h,w = image.shape[:2]
        shift = self.amplitude*np.sin(2*np.pi*elapsed/period) if period else 0
        x = int(w*(.5+shift))
        cv2.line(image,(x,85),(x,h-1),(255,0,255),2)
        cv2.putText(image,f"{name}  {duration-elapsed:.1f}s   Follow purple line",
                    (10,67),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,230,255),2)
        if smooth is not None:
            uv,_ = cv2.projectPoints(smooth.reshape(1,3),np.zeros(3),np.zeros(3),tag.K,tag.dist)
            cv2.circle(image,tuple(np.rint(uv.ravel()).astype(int)),10,(0,180,255),2)

    def report(self):
        if not self.done:
            raise RuntimeError("Trial incomplete")
        for name, samples in self.rows.items():
            print(f"{name} valid={len(samples)}/{self.counts[name]}")
            if len(samples) < 3:
                print("Insufficient samples")
                continue
            rows = np.asarray(samples)
            if name == "HOLD":
                std = rows[:,1:7].std(axis=0,ddof=1)*1000
                print("STD XYZ mm raw",std[:3].round(3),"filtered",std[3:].round(3))
                rms = np.linalg.norm(std.reshape(2,3),axis=1)*np.sqrt((len(rows)-1)/len(rows))
                print("3D jitter RMS mm", rms.round(3))
            else:
                lag = crossing_lags(rows)
                print("X span mm",round(np.ptp(rows[:,1])*1000,2),"crossings",len(lag),
                      "lag ms",np.round(lag,1),"median",round(float(np.median(lag)),1) if lag else "N/A")
