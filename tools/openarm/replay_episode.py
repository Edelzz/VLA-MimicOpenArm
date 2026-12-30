"""Replay recorded right-arm actuator commands in the validated Pedestal scene."""
import argparse
import json
import threading
import time
from pathlib import Path

import mujoco
import numpy as np

if __package__:
    from .record_episode import PickScore, sim, validate_episode
else:
    from record_episode import PickScore, sim, validate_episode


def replay(folder, show=False):
    info, q, v, model, channels = validate_episode(folder)
    original = info.get("score")
    if not original:
        raise ValueError("Select a trial with a Day 13 score")
    with np.load(folder/"0.npz", allow_pickle=False) as log:
        actions = log["ctrl64"]
    if actions.dtype != np.float64 or actions.shape != (len(q)-1, 8):
        raise ValueError("Expected one float64 command per physics interval")

    live, reference, observed = (mujoco.MjData(model) for _ in range(3))
    spec = mujoco.mjtState.mjSTATE_INTEGRATION
    state = np.asarray(info["initial_state"], dtype=np.float64)
    mujoco.mj_setState(model, live, state, spec)
    restored = np.empty_like(state)
    mujoco.mj_getState(model, live, restored, spec)
    np.testing.assert_array_equal(restored, state)
    sim.reset_home(model, reference)
    dt = model.opt.timestep
    left = np.setdiff1d(np.arange(model.nu), channels.ids)
    home = live.ctrl[left].copy()
    scorer = PickScore(dt)
    site = model.site("right_ee_control_point").id
    rest = next((k for k, phase in info["phases"] if phase == "rest"), len(actions))
    xyz = np.empty((len(q), 2, 3))
    measured_q = np.empty_like(q, dtype=float)
    measured_v = np.empty_like(v, dtype=float)
    window = None
    if show:
        import glfw
        from mujoco import viewer
        # Initialize and release the GLFW backend on the main thread.
        if not glfw.init():
            raise RuntimeError("GLFW unavailable, rerun without --viewer")
        display = mujoco.MjData(model)
        before = set(threading.enumerate())
        window = viewer.launch_passive(model, display, show_left_ui=False, show_right_ui=False)
        threads = set(threading.enumerate()) - before
        with window.lock():
            sim.scene_camera(window.cam)
            window.cam.distance = .92
    try:
        start = time.monotonic()
        for k in range(len(q)):
            if k:
                live.ctrl[channels.ids] = actions[k-1]
                mujoco.mj_step(model, live)
                # Match the original controller's forward calls and solver warm starts.
                if k % 10 == 0 or k > rest:
                    mujoco.mj_forward(model, live)
            if round(live.time/dt) != k or not np.array_equal(live.ctrl[left], home):
                raise RuntimeError(f"Clock or left arm mismatch at {k}")
            measured_q[k] = live.qpos[channels.q]
            measured_v[k] = live.qvel[channels.v]
            # Reference FK and contact queries never write to live.qpos.
            reference.qpos[channels.q] = q[k]
            mujoco.mj_fwdPosition(model, reference)
            observed.qpos[:] = live.qpos
            observed.time = live.time
            mujoco.mj_fwdPosition(model, observed)
            scorer.observe(model, observed, k)
            xyz[k] = reference.site_xpos[site], observed.site_xpos[site]
            if window and window.is_running() and (k % 25 == 0 or k == len(actions)):
                display.qpos[:] = live.qpos
                display.qvel[:] = live.qvel
                display.ctrl[:] = live.ctrl
                display.time = live.time
                mujoco.mj_forward(model, display)
                window.sync()
                time.sleep(max(0., start+live.time-time.monotonic()))
    finally:
        if window:
            window.close()
            for thread in threads:
                thread.join(timeout=3)
            if not any(thread.is_alive() for thread in threads):
                glfw.terminate()

    error = np.linalg.norm(xyz[:,0]-xyz[:,1], axis=1)*1000
    final = observed.body("cube").xpos.copy()
    score = scorer.summary()
    report = dict(trial_id=info["trial_id"], episode_id=info["episode_id"], steps=len(actions),
                  dt_s=dt, site="right_ee_control_point", original_score=original, replay_score=score,
                  original_success=info["success"], replay_success=scorer.reason() is None,
                  original_cube_m=info["final_cube_xyz"], replay_cube_m=final.tolist(),
                  cube_error_mm=float(np.linalg.norm(final-info["final_cube_xyz"])*1000),
                  lift_error_mm=abs(score["max_lift_mm"]-original["max_lift_mm"]),
                  site_rms_mm=float(np.sqrt(np.mean(error**2))), site_max_mm=float(error.max()),
                  qpos_match=bool(np.array_equal(measured_q.astype(np.float32), q)),
                  qvel_match=bool(np.array_equal(measured_v.astype(np.float32), v)))
    out = Path(__file__).resolve().parents[2]/"results/day14"/folder.name
    out.mkdir(parents=True, exist_ok=True)
    (out/"replay.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    np.savetxt(out/"trajectory.csv", np.column_stack((np.arange(len(q)), xyz.reshape(-1,6), error)),
               delimiter=",", header="step,ref_x_m,ref_y_m,ref_z_m,replay_x_m,replay_y_m,replay_z_m,error_mm",
               comments="", fmt=["%d"]+["%.12g"]*7)
    print(json.dumps(report, indent=2))
    print("Saved", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("--viewer", action="store_true")
    args = parser.parse_args()
    replay(args.trial, args.viewer)
