"""Day 17 preflight only. No camera capture or official attempt counter."""
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
import subprocess

import mujoco
import numpy as np

if __package__:
    from . import view_pedestal as sim
else:
    import view_pedestal as sim

ROOT = Path(__file__).resolve().parents[2]
SCALE = 0.7
TARGET = 10
LOG = ROOT / "results/day16/scale07/preflight-day17.json"
NEUTRAL = (.32, -.235, .41)


def layout(seed):
    # Eight cyclic permutations cover all 8 x 8 combinations exactly once.
    if seed not in range(16001, 16065):
        raise ValueError("Unknown scene seed")
    block, i = divmod(seed - 16001, 8)
    j = (i + block) % 8
    return dict(seed=seed, cube=[.32, -(145 + 5*i)/1000, sim.CUBE_START[2]],
                goal=[.32, -(290 + 5*j)/1000, sim.TABLE_Z])


def reset(model, data, seed):
    row = layout(seed)
    adr = model.joint("cube_free").qposadr[0]
    model.key("home").qpos[adr:adr+3] = row["cube"]
    model.site("goal").pos[:] = row["goal"]
    sim.reset_home(model, data)
    for actual, key in [(data.body("cube").xpos, "cube"), (data.site("goal").xpos, "goal")]:
        np.testing.assert_allclose(actual, row[key], atol=1e-10, rtol=0)
    return row


def check():
    m, d = sim.load_home(tabletop=True)
    rows = []
    for seed in range(16001, 16065):
        row = reset(m, d, seed)
        d.ctrl[m.actuator("right_finger1_ctrl").id] = sim.grip_target(m, .65)
        mujoco.mj_step(m, d, nstep=round(1/m.opt.timestep))
        mujoco.mj_forward(m, d)
        cube = d.body("cube").xpos
        np.testing.assert_allclose(cube, [*row["cube"][:2], sim.TABLE_Z+sim.HALF_EDGE],
                                   atol=.0002, rtol=0)
        np.testing.assert_allclose(d.site("goal").xpos, row["goal"], atol=1e-10, rtol=0)
        residuals = {}
        for name, point in [("neutral", NEUTRAL), *sim.pick_points(d).values()]:
            ctrl, _, error = sim.solve_xyz(m, d, np.array(point), jaws=True, top_down=True)
            if ctrl is None:
                raise RuntimeError(f"IK failed {seed} {name}")
            residuals[name] = float(error*1000)
        rows.append(dict(**row, settled=cube.tolist(), ik_mm=residuals))
    pinch = json.loads((ROOT/"results/day09/pinch.json").read_text())
    log = dict(operator="Nguyễn Văn Nhất", phase="preflight", official=False,
               baseline_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
               code_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(Path(__file__).parent.glob("*.py"))},
               scene="V2 Pedestal tabletop", openarm_mujoco=version("openarm-mujoco"),
               mujoco=mujoco.__version__, dt_s=m.opt.timestep, neutral_m=NEUTRAL,
               candidate=dict(method="mediapipe_plane", verified=False, scale=SCALE, target_successes=TARGET,
                              rgb="640x480", virtual_depth_m=.5, keyboard_step_m=sim.DEPTH_STEP_M,
                              intrinsics_sha256=hashlib.sha256((ROOT/"results/day06/webcam0.npz").read_bytes()).hexdigest(), palm=[0,5,9,13,17],
                              filter="OneEuro", rotation=sim.synthetic_config()["rotation"],
                              measured_depth=False, workspace_m=[[.31,-.33,.31],[.33,-.10,.45]],
                              confidence=.7, max_age_s=.2,
                              close=pinch["close"], reopen=pinch["reopen"]),
               score=dict(lift_m=sim.LIFT_M, rest_s=sim.REST_S, drift_m=sim.REST_DRIFT_M,
                          rotation_deg=sim.REST_ANGLE_DEG, margin_min_m=0,
                          rule="table support then bilateral lift, release, table only inside goal"),
               layouts_world_m=rows)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and json.loads(LOG.read_text()) != json.loads(json.dumps(log)):
        raise RuntimeError("Preflight differs from saved configuration, review before replacing")
    if not LOG.exists():
        with LOG.open("x") as f:
            json.dump(log, f, ensure_ascii=False, indent=2)
    print("PASS resets", len(rows), "max IK mm", max(max(r["ik_mm"].values()) for r in rows), LOG)


if __name__ == "__main__":
    check()
