"""Record webcam rehearsals or official attempts on Ubuntu. One locked batch at a time."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

import mujoco
import numpy as np

if __package__:
    from .openarm import collection as c, record_episode as rec
else:
    from openarm import collection as c, record_episode as rec

BASE = c.LOG.parent / "official"
sim = rec.sim


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def counts(rows):
    n = len(rows)
    wins = sum(row["success"] is True for row in rows)
    stop = wins >= c.TARGET or (n >= 20 and 10*wins < 3*n)
    return n, wins, None if stop else 16001+n


def history():
    rows = []
    for path in sorted(BASE.glob("trial-*/attempt.json")):
        row = json.loads(path.read_text())
        if (row["scene_seed"] != 16001+len(rows) or not row["official"]
                or row.get("motion_scale") != c.SCALE):
            raise RuntimeError(f"Unexpected journal order at {path}")
        if row["status"] == "started":
            row.update(status="interrupted", failure_reason="INTERRUPTED", success=False,
                       notes="Interrupted before finalizing. Check partial episode files.")
            save(path, row)
        rows.append(row)
    return rows


def config():
    log = json.loads(c.LOG.read_text())
    cfg = log["candidate"]
    pinch = json.loads((c.ROOT/"results/day09/pinch.json").read_text())
    for name, digest in log["code_sha256"].items():
        if hashlib.sha256((c.ROOT/"tools/openarm"/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Pilot code changed: {name}")
    if (cfg["keyboard_step_m"] != sim.DEPTH_STEP_M or cfg["scale"] != c.SCALE or cfg["target_successes"] != c.TARGET
            or cfg["method"] != "mediapipe_plane" or any(cfg[k] != pinch[k] for k in ("close","reopen"))
            or cfg["intrinsics_sha256"] != hashlib.sha256((c.ROOT/"results/day06/webcam0.npz").read_bytes()).hexdigest()
            or log["mujoco"] != mujoco.__version__ or log["openarm_mujoco"] != c.version("openarm-mujoco")):
        raise RuntimeError("Configuration differs from pilot")
    return log


class WebcamEpisode(rec.Episode):
    def begin(self, data):
        super().begin(data)
        row = self.entry
        self.info.update(official=row["official"], pilot=not row["official"], scene_seed=row["scene_seed"],
                         commit=row["commit"], phase=row["phase"], motion_scale=row["motion_scale"],
                         input_mode=row["input_mode"], keyboard_step_m=sim.DEPTH_STEP_M,
                         depth_events=[])
        for key in ("cube", "goal"):
            np.testing.assert_allclose(self.info[key+"_xyz"], row["layout"][key], atol=1e-10, rtol=0)

    def advance(self, data, control, phase):
        super().advance(data, control, phase)
        if len(self.actions) == round(1/self.dt):
            np.testing.assert_allclose(self.score_data.body("cube").xpos,
                                       self.entry["layout"]["settled"], atol=.0002, rtol=0)


def attempt(seed, log, *, rehearsal=False):
    from mujoco import viewer
    model, data = sim.load_home(tabletop=True)
    layout = log["layouts_world_m"][seed-16001]
    if c.layout(seed) != {k: layout[k] for k in ("seed","cube","goal")}:
        raise RuntimeError("Unexpected layout")
    folder = BASE / f"trial-s07-{seed}"
    if rehearsal:
        folder = c.ROOT / "results/day20" / f"rehearsal-{time.time_ns()}"
    journal = folder/"attempt.json"
    row = dict(trial_id=folder.name, episode_id="0", scene_seed=seed, layout=layout, motion_scale=c.SCALE,
               operator=log["operator"], method="mediapipe_plane", input_mode="webcam_keyboard",
               phase="rehearsal" if rehearsal else "official", official=not rehearsal,
               commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=c.ROOT,text=True).strip(),
               preflight_sha256=hashlib.sha256(c.LOG.read_bytes()).hexdigest(),
               launcher_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               started_ns=time.time_ns(), status="started", success=False, failure_reason=None,
               valid=None, replay_ok=None, latency_ms=None, error_mm=None, notes="",
               path=str(folder.relative_to(c.ROOT)/"dataset/episodes/0"))
    folder.mkdir(parents=True)
    save(journal, row)
    print("START", folder.name, "cube", layout["cube"], "goal", layout["goal"], flush=True)
    try:
        c.reset(model, data, seed)
        with mujoco.Renderer(model, height=180, width=320) as renderer:
            trial = WebcamEpisode(model, renderer, folder, scenario="webcam_neutral")
            trial.entry = row
            before = set(threading.enumerate())
            trial.depth_keys = sim.DepthKeys()
            print("Focus MuJoCo: Up/Down = +/-5 mm world X while tracking", flush=True)
            window = viewer.launch_passive(model, trial.render_data, key_callback=trial.depth_keys,
                                           show_left_ui=False, show_right_ui=False)
            threads = set(threading.enumerate()) - before
            trial.window = window
            failure = None
            try:
                with window.lock():
                    sim.scene_camera(window.cam)
                    window.cam.distance = .92
                start = time.monotonic()
                sim.run_webcam(model, data, window, trial=trial)
                pause = not window.is_running() or (trial.score.reason() and time.monotonic()-start < 63)
            except BaseException as exc:
                failure = repr(exc)
                raise
            finally:
                window.close()
                for thread in threads:
                    thread.join(timeout=3)
                if hasattr(trial, "info"):
                    trial.finish(data, failure)
        info = trial.info
        events = info["hand_events"]
        applied = [(k,t) for k,t,state,*_ in events if state in ("TRACK","LIMIT")]
        latency = [(trial.actions[k][0]-t)*1000 for k,t in applied]
        row.update(status="saved", success=info["success"], failure_reason=info["failure_reason"],
                   score=info["score"], holds=sum(e[2]=="HOLD" for e in events),
                   latency_ms=float(np.median(latency)) if latency else None,
                   error_mm=float(np.linalg.norm(np.subtract(info["final_cube_xyz"][:2],layout["goal"][:2]))*1000))
        return pause
    except BaseException as exc:
        row.update(status="error", success=False, failure_reason="TRIAL_ERROR", notes=repr(exc),
                   missing=[f for f in ("0.json","0.npz","dataset/metadata.yaml",
                            "dataset/episodes/0/obs/arms/right/state.parquet",
                            "dataset/episodes/0/action/arms/right/state.parquet") if not (folder/f).exists()])
        raise
    finally:
        row["ended_ns"] = time.time_ns()
        save(journal, row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, choices=range(1,6), default=1)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true")
    mode.add_argument("--rehearsal", action="store_true", help="One unofficial webcam + keyboard trial at seed 16001")
    args = parser.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        log = config()
        if args.rehearsal:
            if args.count != 1:
                parser.error("--rehearsal records exactly one trial")
            attempt(16001, log, rehearsal=True)
            return
        for i in range(args.count):
            n, wins, seed = counts(history())
            print(f"Scale {c.SCALE} | attempts {n} | successes {wins}/{c.TARGET} | next {seed}", flush=True)
            if args.status or seed is None:
                return
            if i:
                time.sleep(5)
            if attempt(seed, log):
                break
        print("Attempts, successes, next seed", counts(history()))


if __name__ == "__main__":
    main()
