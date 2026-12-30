"""Record a scripted or webcam-controlled MuJoCo trial."""
import argparse
import json
import time
from importlib.metadata import version
from pathlib import Path

import mujoco
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import yaml
from PIL import Image

if __package__:
    from . import view_pedestal as sim, collection
else:
    import view_pedestal as sim
    import collection

ROOT = Path(__file__).resolve().parents[2] / "results/day13"
PROMPT = "Pick up the orange cube with the right gripper and place it inside the green target."
STRIDE = 100


class PickScore:
    """One trial. Step numbers count elapsed physics intervals, not video frames."""
    def __init__(self, dt):
        self.dt = dt
        self.last_step = -1
        self.support_step = self.lift_step = self.release_step = None
        self.stable_start = None
        self.max_lift = self.stable_s = 0.
        self.resets = 0
        self.margin = None
        self.table_only = False

    def update(self, step, position, rotation, bottom, margin, supported, table_only, fingers):
        if step != self.last_step + 1:
            raise ValueError("Scoring requires consecutive physics steps")
        self.last_step = step
        self.margin = float(margin)
        self.table_only = table_only
        if self.support_step is None:
            if supported:
                self.support_step = step
            return
        if fingers == 2 and not supported:
            self.max_lift = max(self.max_lift, float(bottom))
            if self.lift_step is None and bottom >= sim.LIFT_M:
                self.lift_step = step
        if self.lift_step is None:
            return
        if fingers:
            self.release_step = None
        elif self.release_step is None:
            self.release_step = step
        eligible = self.release_step is not None and table_only and margin >= 0
        if self.stable_start is not None:
            delta = self.rotation.T @ rotation
            degrees = np.degrees(np.arccos(np.clip((delta.trace()-1)/2, -1, 1)))
            if (not eligible or np.linalg.norm(position-self.position) > sim.REST_DRIFT_M
                    or degrees > sim.REST_ANGLE_DEG):
                self.resets += 1
                self.stable_start = None
                self.stable_s = 0.
        if eligible:
            if self.stable_start is None:
                self.stable_start = step
                self.position, self.rotation = position.copy(), rotation.copy()
            self.stable_s = (step-self.stable_start)*self.dt

    def observe(self, model, data, step):
        bottom, margin = sim.box_clearances(model, data)
        contacts, fingers = sim.cube_contacts(model, data)
        top = model.geom("table_top").id
        cube = data.body("cube")
        self.update(step, cube.xpos, cube.xmat.reshape(3,3), bottom, margin,
                    top in contacts, contacts == {top}, len(fingers))

    def reason(self):
        if self.lift_step is None:
            return "LIFT_INSUFFICIENT"
        if self.release_step is None:
            return "NOT_RELEASED"
        if self.margin < 0:
            return "OUTSIDE_GOAL"
        if not self.table_only:
            return "NOT_TABLE_ONLY"
        if self.stable_s < sim.REST_S:
            return "NOT_STABLE"
        return None

    def summary(self):
        return dict(support_step=self.support_step, lift_step=self.lift_step,
                    release_step=self.release_step, stable_start=self.stable_start,
                    max_lift_mm=self.max_lift*1000, stable_s=self.stable_s,
                    resets=self.resets, final_margin_mm=self.margin*1000,
                    final_step=self.last_step, reason=self.reason(),
                    thresholds=dict(lift_m=sim.LIFT_M, rest_s=sim.REST_S,
                                    drift_m=sim.REST_DRIFT_M, rotation_deg=sim.REST_ANGLE_DEG))


class Episode:
    def __init__(self, model, renderer, folder, window=None, scenario="baseline"):
        self.scenario = scenario
        self.neutral = np.array(collection.NEUTRAL) if scenario == "webcam_neutral" else None
        self.model = model
        self.window = window
        self.marker = None
        self.render_data = mujoco.MjData(model)
        self.folder = folder
        self.base = folder / "dataset/episodes/0"
        self.images = self.base / "cameras/scene"
        self.images.mkdir(parents=True)
        self.writer = sim.SampleWriter(model, renderer, None, "0")
        self.states, self.actions, self.frames, self.phases = [], [], [], []
        self.dt = model.opt.timestep

    def begin(self, data):
        m = self.model
        self.score = PickScore(self.dt)
        self.score.observe(m, data, 0)
        self.score_data = mujoco.MjData(m)
        spec = mujoco.mjtState.mjSTATE_INTEGRATION
        integration = np.empty(mujoco.mj_stateSize(m, spec))
        mujoco.mj_getState(m, data, integration, spec)
        cam = self.writer.camera
        self.info = dict(
            episode_id="0", trial_id=self.folder.name, method="scripted", official=False, scenario=self.scenario,
            prompt=PROMPT, scene_seed=None, model=str(sim.XML), mujoco=mujoco.__version__,
            openarm_mujoco=version("openarm-mujoco"), dt_s=self.dt,
            gravity=m.opt.gravity.tolist(), solver=int(m.opt.solver),
            joints=sim.RIGHT_JOINTS, actuators=sim.RIGHT_MOTORS,
            units=["rad", "rad/s", "rad"], state_spec=int(spec),
            initial_state=integration.tolist(), initial_qpos=data.qpos.tolist(),
            initial_qvel=data.qvel.tolist(), initial_ctrl=data.ctrl.tolist(),
            goal_xyz=data.site("goal").xpos.tolist(), goal_half_size=m.site("goal").size.tolist(),
            cube_xyz=data.body("cube").xpos.tolist(), cube_quat=data.body("cube").xquat.tolist(),
            cube_mass_kg=float(m.body("cube").mass[0]),
            table_xyz=data.geom("table_top").xpos.tolist(),
            camera=dict(lookat=cam.lookat.tolist(), distance=cam.distance,
                        azimuth=cam.azimuth, elevation=cam.elevation, stride=STRIDE),
            controller=dict(mode="position", top_down=True, gravity_offset=True,
                            gains=m.actuator_gainprm[self.writer.ids,0].tolist(),
                            limits=m.actuator_ctrlrange[self.writer.ids].tolist()))
        if self.scenario in ("webcam", "webcam_neutral"):
            self.info.update(method="mediapipe_plane", pilot=True, assisted_phases=["open", "approach"],
                             hand_columns=["sim_step","t_capture_monotonic_s","status","valid","target_grip",
                                           "target_x_m","target_y_m","target_z_m"], hand_events=[],
                             finger_contact_steps=[0, 0, 0])
        if self.neutral is not None:
            self.info.update(scene_seed=16001,
                             assisted_phases=[], setup_phases=["open","neutral"], neutral_m=self.neutral.tolist())
        for name in ("cube_box", "table_top"):
            geom = m.geom(name)
            self.info[name] = dict(half_size=geom.size.tolist(), friction=geom.friction.tolist())
        self.start = time.monotonic()
        self.epoch = time.time_ns()
        self.info.update(monotonic_start_s=self.start, unix_start_ns=self.epoch)

    def ns(self, stamp):
        return self.epoch + round((stamp-self.start)*1e9)

    def image(self, data, step, applied=None):
        # Forward on a copy, so rendering cannot change solver warm starts or contacts.
        d = self.render_data
        d.time = data.time
        d.qpos[:] = data.qpos
        d.qvel[:] = data.qvel
        d.ctrl[:] = data.ctrl
        mujoco.mj_forward(self.model, d)
        if applied is not None:
            sample = self.writer.sample(self.model, d, applied)
            rgb, stamp = sample.rgb, sample.t_rgb
        else:
            renderer = self.writer.renderer
            renderer.update_scene(d, camera=self.writer.camera)
            renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = False
            rgb = renderer.render()
            stamp = time.monotonic()
        Image.fromarray(rgb).save(self.images / f"{self.ns(stamp)}.jpeg", quality=95)
        self.frames.append((step, stamp))
        if self.window is not None and self.window.is_running():
            if self.marker is not None:
                with self.window.lock():
                    self.window.user_scn.ngeom = 0
                    sim.draw_marker(self.window.user_scn, sim.jaw_center(d), self.marker)
            self.window.sync()
            time.sleep(max(0., self.start + data.time - time.monotonic()))

    def apply(self, data, control, phase):
        step = len(self.actions)
        if round(data.time/self.dt) != step:
            raise RuntimeError("Missing physics step")
        w = self.writer
        limits = self.model.actuator_ctrlrange[w.ids]
        if not np.isfinite(control).all() or np.any(control[w.ids] < limits[:,0]) or np.any(control[w.ids] > limits[:,1]):
            raise ValueError(f"Invalid controls at step {step}")
        if not self.phases or self.phases[-1][1] != phase:
            self.phases.append((step, phase))
        w.observe(data, step)
        data.ctrl[:] = control
        stamp = time.monotonic()
        self.states.append(w.obs)
        self.actions.append((stamp, data.ctrl[w.ids]))
        if step % STRIDE == 0:
            self.image(data, step, stamp)

    def after_step(self, data):
        # mj_step leaves contacts at the pre-integration pose. Recompute on
        # a separate state to avoid modifying the controller's solver state.
        d = self.score_data
        d.qpos[:] = data.qpos
        d.time = data.time
        mujoco.mj_fwdPosition(self.model, d)
        self.score.observe(self.model, d, round(data.time/self.dt))

    def advance(self, data, control, phase):
        self.apply(data, control, phase)
        mujoco.mj_step(self.model, data)
        if len(self.actions) % 10 == 0:
            mujoco.mj_forward(self.model, data)
        self.after_step(data)
        _, fingers = sim.cube_contacts(self.model, self.score_data)
        self.info["finger_contact_steps"][len(fingers)] += 1

    def wait_for_rest(self, data):
        # Preserve the Day 09 observation window after retreat, with extra
        # time to start a fresh window if the cube moves again.
        for i in range(1, int(np.ceil(2*sim.REST_S/self.dt))+1):
            self.apply(data, data.ctrl.copy(), "rest")
            mujoco.mj_step(self.model, data)
            mujoco.mj_forward(self.model, data)
            self.score.observe(self.model, data, round(data.time/self.dt))
            if i*self.dt >= sim.REST_S and self.score.reason() is None:
                break

    def finish(self, data, failure):
        step = round(data.time/self.dt)
        # A stop between apply() and mj_step leaves an unconsumed control.
        if failure and len(self.actions) == step + 1:
            self.actions.pop()
        if step == len(self.states):
            self.writer.observe(data, step)
            self.states.append(self.writer.obs)
        if not self.frames or self.frames[-1][0] != step:
            self.image(data, step)
        score = self.score.summary()
        reason = score["reason"]
        if failure:
            reason = reason or "TRIAL_ABORTED"
        elif score["final_step"] != step:
            reason = "INCOMPLETE_SCORE"
        elif reason == "NOT_STABLE":
            reason = "STABILITY_TIMEOUT"
        success = reason is None
        mujoco.mj_forward(self.model, data)
        self.info.update(success=success, failure_reason=reason, controller_error=failure, score=score,
                         phases=self.phases, final_step=step, final_time_s=data.time,
                         unix_end_ns=self.ns(time.monotonic()), images=len(self.frames),
                         final_cube_xyz=data.body("cube").xpos.tolist())
        (self.folder/"0.json").write_text(json.dumps(self.info, indent=2, allow_nan=False))
        obs = [row[1] for row in self.states]
        act = [row[0] for row in self.actions]
        np.savez_compressed(self.folder/"0.npz", sim_step=np.arange(len(obs)),
                            t_obs=obs, t_action=act, rgb_step=[x[0] for x in self.frames],
                            t_rgb=[x[1] for x in self.frames],
                            ctrl64=np.asarray([x[1] for x in self.actions]).reshape(-1,8))

        def write(kind, stamps, **vectors):
            path = self.base / kind / "arms/right/state.parquet"
            path.parent.mkdir(parents=True)
            cols = {"timestamp": pa.array([self.ns(t) for t in stamps], type=pa.timestamp("ns"))}
            for key, values in vectors.items():
                cols[key] = pa.array(values, type=pa.list_(pa.float32()))
            pq.write_table(pa.table(cols), path)

        write("obs", obs, qpos=[x[2] for x in self.states], qvel=[x[3] for x in self.states])
        write("action", act, qpos=[x[1] for x in self.actions])
        hz = 1/self.dt
        meta = dict(version="0.4.0", location="MuJoCo", operator="Nguyễn Văn Nhất",
                    operation_type="teleop" if self.scenario in ("webcam", "webcam_neutral") else "scripted", tasks=[dict(prompt=PROMPT)],
                    episodes=[dict(id="0", task_index=0, success=success)],
                    equipment=dict(id="OpenArmPedestal", version="2.0",
                                   embodiments=dict(arms=dict(id="OpenArm", version="2.0")),
                                   perceptions=dict(cameras=dict(scene=dict(width=320,height=180)))),
                    frequencies=dict(obs=dict(arms=dict(right=hz)), action=dict(arms=dict(right=hz)),
                                     cameras=dict(scene=hz/STRIDE)))
        (self.folder/"dataset/metadata.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
        print("Score", score)
        print(f"{self.folder} success={success} reason={reason} "
              f"obs={len(obs)} actions={len(act)} RGB={len(self.frames)} sim={data.time:.3f}s")


def inspect_episode(folder, *, save_preview=True):
    """Read a Day 12 scripted trial without starting physics or changing the dataset."""
    import openarm_dataset
    from PIL import ImageDraw, ImageFont

    def require(ok, reason):
        if not ok:
            raise ValueError(reason)

    info = json.loads((folder/"0.json").read_text())
    with np.load(folder/"0.npz", allow_pickle=False) as file:
        log = dict(file)
    dataset = openarm_dataset.Dataset(folder/"dataset")
    ep, = dataset.meta.episodes
    require(dataset.meta.version == "0.4.0" and ep["id"] == info["episode_id"] == "0"
            and ep["success"] == info["success"]
            and dataset.meta.tasks[ep["task_index"]]["prompt"] == info["prompt"], "Metadata mismatch")
    require(info["joints"] == sim.RIGHT_JOINTS and info["actuators"] == sim.RIGHT_MOTORS,
            "Incorrect right arm mapping")
    n = info["final_step"]
    dt = info["dt_s"]
    require(n > 0 and np.isclose(n*dt, info["final_time_s"]), "Unexpected duration")
    np.testing.assert_array_equal(log["sim_step"], np.arange(n+1))
    steps = log["rgb_step"]
    np.testing.assert_array_equal(steps, np.r_[0:n:info["camera"]["stride"], n])
    obs = dataset.load_obs(ep)
    q, v = obs["arms/right/qpos"], obs["arms/right/qvel"]
    a = dataset.load_action(ep)["arms/right/qpos"]
    channels = [f"joint{i}" for i in range(1,8)] + ["gripper"]

    def unix(stamps):
        require(np.isfinite(stamps).all() and (np.diff(stamps)>0).all(), "Bad monotonic time")
        return info["unix_start_ns"] + np.rint((stamps-info["monotonic_start_s"])*1e9).astype("int64")

    to, ta, tr = [unix(log[k]) for k in ("t_obs", "t_action", "t_rgb")]
    for name, df, times, rows in (("qpos",q,to,n+1), ("qvel",v,to,n+1), ("ctrl",a,ta,n)):
        require(df.shape == (rows,8) and list(df.columns) == channels, f"{name} channels")
        require(df.values.dtype == np.float32 and np.isfinite(df.values).all(), f"{name} values")
        require(df.index.dtype == np.dtype("datetime64[ns]") and (np.diff(df.index.asi8)>0).all(),
                f"{name} timestamps")
        np.testing.assert_array_equal(df.index.asi8, times)
    np.testing.assert_array_equal(a.values, log["ctrl64"].astype("float32"))
    limits = np.asarray(info["controller"]["limits"])
    require(((limits[:,0] <= log["ctrl64"]) & (log["ctrl64"] <= limits[:,1])).all(), "Ctrl limits")
    require(((to[:-1] <= ta) & (ta < to[1:])).all(), "Observation/action order")
    require((ta[steps[:-1]] <= tr[:-1]).all() and (tr[:-1] < to[steps[:-1]+1]).all()
            and to[-1] <= tr[-1] <= info["unix_end_ns"], "Frame outside physics step")
    frames = list(dataset.load_camera("scene",ep).frames())
    require(len(frames) == len(steps) == len(tr) == info["images"], "Image count")
    np.testing.assert_array_equal([int(f.path.stem) for f in frames], tr)
    selected = (0, len(frames)//2, len(frames)-1)
    canvas = Image.new("RGB",(1020,556),"#102236")
    draw = ImageDraw.Draw(canvas)
    white, cyan, orange = "#f0f5ff", "#53e3c2", "#ffae62"
    def label(x,y,text,color=white,size=15):
        draw.text((x,y),text,font=ImageFont.truetype("DejaVuSans.ttf",size),fill=color)

    label(14,10,"OpenArm   /   Episode 0     •     MuJoCo     /     "+info["method"],cyan,19)
    for i, frame in enumerate(frames):
        with frame.open_image() as image:
            require(image.mode == "RGB" and image.size == (320,180)
                    and np.ptp(np.asarray(image)) > 0, f"Invalid RGB {i}")
            if i not in selected:
                continue
            k = steps[i]
            x = 10+340*selected.index(i)
            canvas.paste(image,(x,46))
            label(x,237,f"RGB {i}   /   step {k}   /   {k*dt:.3f} s")
            label(x,262,f"Gripper qpos   {q.iloc[k,-1]:.5f} rad",cyan)
            label(x,284,f"Action              {a.iloc[k,-1]:.5f} rad" if k<n else "Kết thúc • không có lệnh mới",orange)
            print(f"RGB[{i}] step={k} sim={k*dt:.3f}s Unix ns obs/action/rgb:",
                  to[k], ta[k] if k<n else None, tr[i])
            print("qpos",q.values[k].round(6),"qvel",v.values[k].round(6),
                  "action",a.values[k].round(6) if k<n else None)
    close = next((k for k,phase in info["phases"] if phase=="close"),None)
    if close is not None and close+1<n:
        end = min(n-1,close+round(.6/dt))
        label(15,320,"Pha đóng kẹp   /   Góc (rad)")
        label(590,320,"qpos đo được",cyan)
        label(784,320,"action đã áp dụng",orange)
        for val in (0,-.2,-.4,-.6):
            y = 357-240*val
            label(14,y-8,f"{val:.1f}",size=13)
            draw.line((66,y,983,y),fill="#36536a")
        for df,color in ((a,orange),(q,cyan)):
            draw.line([(66+917*(k-close)/(end-close),357-240*float(df.iloc[k,-1]))
                       for k in range(close,end+1)],fill=color,width=3)
        for k in np.linspace(close,end,7,dtype=int):
            label(47+917*(k-close)/(end-close),514,f"{k*dt:.2f} s",size=13)
        for k in range(close,min(end,close+round(.25/dt))+1,round(.1/dt)):
            print(f"step={k} gripper qpos={q.iloc[k,-1]:.6f} ctrl={a.iloc[k,-1]:.6f}")
    if save_preview:
        canvas.save(folder/"preview.png")
    print(f"PASS {folder.name} state={q.shape} action={a.shape} RGB={len(frames)}x180x320x3",
          "max ctrl quantization (rad)", np.max(np.abs(a.values-log["ctrl64"])))
    return info, q, v


def validate_episode(folder):
    """Check the OpenArm files and the reset data, without advancing physics."""
    import subprocess
    import sys

    cli = Path(sys.prefix)/"bin/openarm-dataset-validate"
    subprocess.run([str(cli), str(folder/"dataset")], check=True)
    print(f"PASS openarm-dataset-validate {version('openarm-dataset')} {folder}")
    info, q, v = inspect_episode(folder, save_preview=False)
    model, data = sim.load_home(tabletop=True)
    if info.get("scene_seed") is not None:
        collection.reset(model, data, info["scene_seed"])
    channels = sim.SampleWriter(model, None, None)
    spec = mujoco.mjtState.mjSTATE_INTEGRATION
    initial = np.empty(mujoco.mj_stateSize(model, spec))
    mujoco.mj_getState(model, data, initial, spec)
    controller = info["controller"]
    if (info["trial_id"] != folder.name or info["state_spec"] != int(spec)
            or info["mujoco"] != mujoco.__version__
            or info["openarm_mujoco"] != version("openarm-mujoco")
            or Path(info["model"]).parts[-3:] != sim.XML.parts[-3:]
            or controller["mode"] != "position"):
        raise ValueError("Trial, model or controller mismatch")
    fields = dict(initial_state=initial, initial_qpos=data.qpos, initial_qvel=data.qvel,
                  initial_ctrl=data.ctrl, gravity=model.opt.gravity, solver=int(model.opt.solver),
                  dt_s=model.opt.timestep, cube_xyz=data.body("cube").xpos,
                  cube_quat=data.body("cube").xquat, cube_mass_kg=model.body("cube").mass[0],
                  table_xyz=data.geom("table_top").xpos, goal_xyz=data.site("goal").xpos,
                  goal_half_size=model.site("goal").size)
    for name, value in fields.items():
        np.testing.assert_array_equal(value, info[name], err_msg=name)
    for name in ("cube_box", "table_top"):
        geom = model.geom(name)
        np.testing.assert_array_equal(geom.size, info[name]["half_size"])
        np.testing.assert_array_equal(geom.friction, info[name]["friction"])
    np.testing.assert_array_equal(model.actuator_gainprm[channels.ids,0], controller["gains"])
    np.testing.assert_array_equal(model.actuator_ctrlrange[channels.ids], controller["limits"])
    np.testing.assert_array_equal(q.values[0], data.qpos[channels.q].astype("float32"))
    np.testing.assert_array_equal(v.values[0], data.qvel[channels.v].astype("float32"))
    if type(info["success"]) is not bool or info["success"] != (info["failure_reason"] is None):
        raise ValueError("Invalid success label")
    score = info.get("score")
    if score and info["success"]:
        if not (score["reason"] is None and info["controller_error"] is None
                and score["final_step"] == info["final_step"]
                and 0 <= score["support_step"] < score["lift_step"] < score["release_step"]
                <= score["stable_start"] <= score["final_step"]
                and score["max_lift_mm"] >= sim.LIFT_M*1000 and score["final_margin_mm"] >= 0
                and score["stable_s"] >= sim.REST_S
                and np.isclose(score["stable_s"], (score["final_step"]-score["stable_start"])*info["dt_s"])):
            raise ValueError("Inconsistent success evidence")
    print(f"PASS reset: {initial.size} state values, dt={model.opt.timestep}s, "
          f"episode={info['episode_id']} method={info['method']} success={info['success']}")
    print("Recorded score:", score if score else "no per-event scoring in this trial")
    return info, q.values, v.values, model, channels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--webcam-neutral", action="store_true", help="Day 16 fixed-start webcam pilot, seed 16001")
    mode.add_argument("--webcam", action="store_true", help="Day 15 pilot with live viewer")
    mode.add_argument("--viewer", action="store_true")
    mode.add_argument("--validate", type=Path, metavar="TRIAL", help="Validate dataset and reset without replay")
    mode.add_argument("--inspect", type=Path, metavar="TRIAL", help="Check an existing trial folder")
    parser.add_argument("--scenario", choices=("baseline", "push", "drop", "hold"), default="baseline")
    args = parser.parse_args()
    if args.validate is not None:
        validate_episode(args.validate)
        return
    if args.inspect is not None:
        inspect_episode(args.inspect)
        return
    model, data = sim.load_home(tabletop=True)
    folder = ROOT / f"scripted-{args.scenario}-{time.time_ns()}"
    if args.webcam or args.webcam_neutral:
        if args.scenario != "baseline":
            parser.error("Scripted failure scenarios cannot use --webcam")
        folder = ROOT.parent / "day15" / f"webcam-{time.time_ns()}"
        args.scenario = "webcam"
        if args.webcam_neutral:
            collection.reset(model, data, 16001)
            folder = ROOT.parent / "day16" / f"pilot-webcam-{time.time_ns()}"
            args.scenario = "webcam_neutral"
    with mujoco.Renderer(model, height=180, width=320) as renderer:
        trial = Episode(model, renderer, folder, scenario=args.scenario)
        if args.viewer or args.webcam or args.webcam_neutral:
            from mujoco import viewer
            import threading
            before = set(threading.enumerate())
            trial.window = viewer.launch_passive(model, trial.render_data, show_left_ui=False, show_right_ui=False)
            threads = set(threading.enumerate()) - before
            with trial.window.lock():
                sim.scene_camera(trial.window.cam)
                trial.window.cam.distance = .92
        failure = None
        try:
            if args.webcam or args.webcam_neutral:
                sim.run_webcam(model, data, trial.window, trial=trial)
            else:
                sim.run_pick(model, data, recorder=trial, scenario=args.scenario)
        except (Exception, KeyboardInterrupt) as exc:
            failure = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            if trial.window is not None:
                trial.window.close()
                for thread in threads:
                    thread.join(timeout=3)
            if hasattr(trial, "info"):
                trial.finish(data, failure)


if __name__ == "__main__":
    main()
