"""OpenArm V2 Pedestal, position control, simulation only."""

import argparse
import sys
import time
from pathlib import Path

import mujoco

XML = Path(sys.prefix) / "share/openarm_mujoco/v2/pedestal/pedestal.xml"


def load_home():
    model = mujoco.MjModel.from_xml_path(str(XML))
    data = mujoco.MjData(model)
    home = model.key("home").id
    mujoco.mj_resetDataKeyframe(model, data, home)
    mujoco.mj_forward(model, data)
    print(f"{XML}\nhome={home}, timestep={model.opt.timestep:g} s", flush=True)
    return model, data


def check_home(model, data):
    import numpy as np

    for suffix in [*(f"joint{i}" for i in range(1, 8)), "finger_joint1", "finger_joint2"]:
        joint = model.joint("openarm_right_" + suffix)
        print(joint.name, joint.id, "qpos", joint.qposadr[0], joint.range)
        for name in (model.actuator(i).name for i in range(model.nu)):
            actuator = model.actuator(name)
            if (actuator.trntype[0] == mujoco.mjtTrn.mjTRN_JOINT
                    and actuator.trnid[0] == joint.id):
                print("  ", name, "ctrl", actuator.id, actuator.ctrlrange)

    home = model.key("home")
    # Change only simulated memory, without stepping or driving the arm.
    data.joint("openarm_right_joint1").qpos[0] += 0.1
    data.actuator("right_joint1_ctrl").ctrl[0] -= 0.1
    data.qvel[:] = 0.01
    data.time = 1.0
    mujoco.mj_resetDataKeyframe(model, data, home.id)
    mujoco.mj_forward(model, data)
    for field in ("qpos", "ctrl", "qvel", "time"):
        np.testing.assert_array_equal(getattr(data, field), getattr(home, field))
    print("PASS home: qpos, ctrl, qvel, time")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true", help="Run 100 physics steps without a window")
    parser.add_argument("--check-home", action="store_true", help="Inspect right arm and verify reset")
    args = parser.parse_args()
    model, data = load_home()
    if args.check_home:
        check_home(model, data)
        return
    if args.headless:
        mujoco.mj_step(model, data, nstep=100)
        print(f"100 steps, simulation time={data.time:g} s")
        return

    import mujoco.viewer as viewer

    with viewer.launch_passive(model, data) as window:
        while window.is_running():
            start = time.monotonic()
            mujoco.mj_step(model, data)
            window.sync()
            time.sleep(max(0, model.opt.timestep - (time.monotonic() - start)))


if __name__ == "__main__":
    main()
