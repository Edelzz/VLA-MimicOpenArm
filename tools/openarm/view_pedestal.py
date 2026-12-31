"""OpenArm V2 Pedestal, position control, simulation only."""

import argparse
import csv
import math
import sys
import time
from pathlib import Path
from queue import SimpleQueue

import mujoco

if __package__:
    from .interfaces import HandCommand, HandInput, RobotSample
    from .retargeting import synthetic_config
else:
    from interfaces import HandCommand, HandInput, RobotSample
    from retargeting import synthetic_config

XML = Path(sys.prefix) / "share/openarm_mujoco/v2/pedestal/pedestal.xml"


def reset_home(model, data):
    mujoco.mj_resetDataKeyframe(model, data, model.key("home").id)
    mujoco.mj_forward(model, data)


TABLE_Z = 0.28
HALF_EDGE = 0.03
CUBE_START = [0.32, -0.16, TABLE_Z + HALF_EDGE + 0.06]
GOAL = [0.32, -0.32, TABLE_Z]


def tabletop_model():
    """Extend the packaged Pedestal scene in memory, preserving its home pose."""
    spec = mujoco.MjSpec.from_file(str(XML))
    box = mujoco.mjtGeom.mjGEOM_BOX
    table = spec.worldbody.add_body(name="table", pos=[0.35, -0.22, TABLE_Z - 0.02])
    table.add_geom(name="table_top", type=box, size=[0.19, 0.21, 0.02],
                   rgba=[0.74, 0.72, 0.65, 1])
    leg = (TABLE_Z - 0.04) / 2
    for x in (-0.16, 0.16):
        for y in (-0.18, 0.18):
            table.add_geom(type=box, pos=[x, y, -leg - 0.02], size=[0.014, 0.014, leg],
                           rgba=[0.20, 0.26, 0.32, 1])
    # A site is visual only. Offset its top slightly to avoid z-fighting.
    spec.worldbody.add_site(name="goal", type=box, pos=GOAL, size=[0.06, 0.06, 0.0005],
                            rgba=[0.02, 0.72, 0.43, 0.85])
    cube = spec.worldbody.add_body(name="cube", pos=CUBE_START)
    cube.add_freejoint(name="cube_free")
    cube.add_geom(name="cube_box", type=box, size=[HALF_EDGE]*3, mass=0.1,
                  rgba=[1, 0.27, 0.035, 1])
    # The appended free joint adds XYZ and a unit quaternion (w, x, y, z).
    home = next(key for key in spec.keys if key.name == "home")
    home.qpos = [*home.qpos, *CUBE_START, 1, 0, 0, 0]
    return spec.compile()


def scene_camera(cam):
    cam.lookat[:] = [0.23, -0.16, 0.40]
    cam.azimuth, cam.elevation, cam.distance = 137, -28, 1.32


def run_scene(model, data, show):
    import numpy as np

    print("World (m) | table Z:", TABLE_Z, "| cube:", np.round(CUBE_START, 6), "| goal:", GOAL)
    if not show:
        z = []
        for i in range(100):
            mujoco.mj_step(model, data, nstep=round(0.01 / model.opt.timestep))
            pos = data.joint("cube_free").qpos[:3]
            z.append(pos[2])
            if i in (4, 9, 19, 49, 99):
                print(f"t={data.time:.2f}s cube XYZ (m)={pos.round(7)}")
        spread = np.ptp(z[-20:])
        np.testing.assert_allclose(pos, [*CUBE_START[:2], TABLE_Z + HALF_EDGE],
                                   atol=0.001, rtol=0)
        np.testing.assert_array_equal(data.ctrl, model.key("home").ctrl)
        if not (z[0] > z[9] > z[-1] and spread < 0.0001):
            raise RuntimeError("Cube did not settle")
        print(f"PASS drop, final 0.2 s Z range={spread*1000:.6f} mm")
        return

    import mujoco.viewer as viewer
    keys = SimpleQueue()
    print("Viewer | 0: reset home and replay drop | O: open | C: close", flush=True)
    with viewer.launch_passive(model, data, key_callback=keys.put,
                               show_left_ui=False, show_right_ui=False) as window:
        with window.lock():
            scene_camera(window.cam)
        while window.is_running():
            start = time.monotonic()
            while not keys.empty():
                key = keys.get()
                if key == ord("0"):
                    reset_home(model, data)
                elif key in (ord("O"), ord("C")):
                    data.actuator("right_finger1_ctrl").ctrl[0] = grip_target(model, int(key == ord("O")))
            mujoco.mj_step(model, data, nstep=10)
            sync_controls(window)
            time.sleep(max(0., 10 * model.opt.timestep - (time.monotonic() - start)))


def load_home(*, tabletop=False):
    model = tabletop_model() if tabletop else mujoco.MjModel.from_xml_path(str(XML))
    data = mujoco.MjData(model)
    reset_home(model, data)
    home = model.key("home").id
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
    reset_home(model, data)
    for field in ("qpos", "ctrl", "qvel", "time"):
        np.testing.assert_array_equal(getattr(data, field), getattr(home, field))
    print("PASS home: qpos, ctrl, qvel, time")


def check_j1(model, data):
    joint = model.joint("openarm_right_joint1")
    actuator = model.actuator("right_joint1_ctrl")
    if (actuator.trntype[0] != mujoco.mjtTrn.mjTRN_JOINT
            or actuator.trnid[0] != joint.id):
        raise ValueError("Unexpected J1 transmission")
    q = joint.qposadr[0]
    u = actuator.id
    low, high = actuator.ctrlrange
    print(f"{joint.name}: id={joint.id}, qpos[{q}]")
    print(f"{actuator.name}: id={u}, ctrl[{u}], range=[{low:g}, {high:g}] rad "
          f"([{math.degrees(low):.2f}, {math.degrees(high):.2f}] deg)")

    def angle(value):
        return f"{value:+.7f} rad ({math.degrees(value):+.5f} deg)"

    initial = data.qpos[q]
    target = min(high, max(low, data.ctrl[u] + math.radians(5)))
    data.ctrl[u] = target
    for steps in (0, 10, 40, 50, 150, 250, 500):
        if steps:
            mujoco.mj_step(model, data, nstep=steps)
        measured = data.qpos[q]
        print(f"{data.time:.3f}s  target={angle(target)}  "
              f"qpos={angle(measured)}  error={angle(target - measured)}")

    expected = model.key("home").ctrl.copy()
    expected[u] = target
    if not (data.ctrl == expected).all():
        raise RuntimeError("Unexpected actuator command")
    if not abs(target - measured) < abs(target - initial):
        raise RuntimeError("J1 did not approach its target")


def grip_target(model, grip):
    """Convert normalized opening to a right finger position target in radians."""
    if not 0 <= grip <= 1:
        raise ValueError("grip must be in [0, 1]")
    low, high = model.actuator("right_finger1_ctrl").ctrlrange
    opened, closed = model.joint("openarm_right_finger_joint1").range
    return min(high, max(low, closed + grip * (opened - closed)))


def finger_gap_mm(model, data, endpoints=None):
    inner = model.geom("finger_inner_right_collision_00").id
    outer = model.geom("finger_outer_right_collision_00").id
    return 1000 * mujoco.mj_geomDistance(model, data, inner, outer, 1.0, endpoints)


def check_contacts(model, data):
    """Check every physics step during settling and unloaded opening at home."""
    import numpy as np

    reset_home(model, data)
    table = model.body("table").id
    top = model.geom("table_top").id
    cube = model.geom("cube_box").id
    side = 2 * model.geom_size[cube, 0]
    unexpected = set()
    samples = []
    steps = round(1 / model.opt.timestep)
    expected = model.key("home").ctrl.copy()
    for phase in ("settle", "open"):
        if phase == "open":
            expected[model.actuator("right_finger1_ctrl").id] = grip_target(model, 1.)
            data.ctrl[:] = expected
        for i in range(steps):
            mujoco.mj_step(model, data)
            mujoco.mj_forward(model, data)
            support = []
            for contact in data.contact:
                a, b = contact.geom
                if model.geom_bodyid[b] == table:
                    a, b = b, a
                if model.geom_bodyid[a] != table:
                    continue
                if a == top and b == cube:
                    support.append(contact.dist)
                else:
                    unexpected.add((model.body(model.geom_bodyid[b]).name, model.geom(b).name))
            if phase == "open" or i >= steps * 0.8:
                if not support:
                    raise AssertionError(f"Cube lost table support at t={data.time}")
                samples.append(data.joint("cube_free").qpos.copy())
        np.testing.assert_array_equal(data.ctrl, expected)
        print(f"{phase} t={data.time:.3f}s | cube XYZ (m)={samples[-1][:3].round(7)} "
              f"| support points={len(support)} | min dist={min(support)*1000:.4f} mm "
              f"| fingertip gap={finger_gap_mm(model, data):.3f} mm")

    samples = np.asarray(samples)
    np.testing.assert_allclose(samples[:, :3] - [*CUBE_START[:2], TABLE_Z + side/2],
                               0, atol=0.001)
    np.testing.assert_allclose(samples[:, 3:], np.broadcast_to([1, 0, 0, 0], samples[:, 3:].shape),
                               atol=1e-4)
    endpoints = np.empty(6)
    gap = finger_gap_mm(model, data, endpoints)
    print("Closest fingertip points, world (m):", endpoints.reshape(2, 3).round(6))
    print(f"Cube side={side*1000:.1f} mm | spare width={gap-side*1000:.3f} mm")
    print(f"Cube XYZ peak-to-peak (mm): {np.ptp(samples[:, :3], axis=0)*1000}")
    print(f"Unexpected table contacts over {2*steps} steps: {unexpected or 'none'}")
    if unexpected or not gap > side * 1000:
        raise AssertionError("Check table contacts or fingertip clearance")
    print("PASS stable cube, unloaded opening and table contacts at home")


class ArmKeys:
    """Only the physics thread consumes keyboard events and changes controls."""

    def __init__(self, model):
        self.model = model
        self.keys = SimpleQueue()
        self.selected = 1
        self.targets = model.key("home").ctrl.copy()
        self.report_at = None

        self.gripper = model.actuator("right_finger1_ctrl").id
        self.grip_report_at = None

    def report_grip(self, data):
        q1 = data.joint("openarm_right_finger_joint1").qpos[0]
        q2 = data.joint("openarm_right_finger_joint2").qpos[0]
        mujoco.mj_forward(self.model, data)
        print(f"t={data.time:.3f}s right_finger1_ctrl={self.targets[self.gripper]:+.6f} rad "
              f"qpos=({q1:+.6f}, {q2:+.6f}) rad gap={finger_gap_mm(self.model, data):.3f} mm",
              flush=True)

    def update(self, data):
        while not self.keys.empty():
            key = self.keys.get()
            if ord("1") <= key <= ord("7"):
                self.selected = key - ord("0")
                self.report_at = None
            elif key == ord("0"):
                reset_home(self.model, data)
                self.targets[:] = data.ctrl
                self.report_at = None
                self.grip_report_at = None
                print("Reset home", flush=True)
                self.report_grip(data)
            elif key in (ord("O"), ord("C")):
                grip = 1 if key == ord("O") else 0
                self.targets[self.gripper] = grip_target(self.model, grip)
                self.grip_report_at = data.time + 1.0
                print(f"grip={grip}", flush=True)
                self.report_grip(data)
                continue
            elif key in (ord("="), ord("-")):
                motor = self.model.actuator(f"right_joint{self.selected}_ctrl")
                low, high = motor.ctrlrange
                delta = math.radians(2 if key == ord("=") else -2)
                u = motor.id
                self.targets[u] = min(high, max(low, self.targets[u] + delta))
                self.report_at = data.time + 0.5
            else:
                continue
            self.report(data)

        # Keep all uncommanded actuators, including the left arm, at home.
        data.ctrl[:] = self.targets
        if self.grip_report_at is not None and data.time >= self.grip_report_at - 1e-10:
            self.report_grip(data)
            self.grip_report_at = None
        if self.report_at is not None and data.time >= self.report_at:
            self.report(data)
            self.report_at = None

    def report(self, data):
        j = self.selected
        u = self.model.actuator(f"right_joint{j}_ctrl").id
        q = data.joint(f"openarm_right_joint{j}").qpos[0]
        print(f"t={data.time:.3f}s J{j}  ctrl={math.degrees(self.targets[u]):+.2f}°  "
              f"qpos={math.degrees(q):+.2f}°", flush=True)


def verify_reset(arm, data):
    import numpy as np

    arm.keys.put(ord("0"))
    arm.update(data)
    home = arm.model.key("home")
    for field in ("qpos", "ctrl", "qvel", "time"):
        np.testing.assert_array_equal(getattr(data, field), getattr(home, field))


def check_grip(model, data, rows=None):
    import numpy as np

    arm = ArmKeys(model)
    home = model.key("home")
    for key, grip in (("O", 1), ("C", 0), ("O", 1)):
        arm.keys.put(ord(key))
        arm.update(data)
        expected = home.ctrl.copy()
        expected[arm.gripper] = -0.7854 * grip
        np.testing.assert_allclose(data.ctrl, expected, atol=1e-6)
        mujoco.mj_step(model, data, nstep=round(1 / model.opt.timestep))
        arm.update(data)
        gap = finger_gap_mm(model, data)
        if not (gap > 100 if grip else abs(gap) < 1):
            raise RuntimeError(f"Unexpected gap after {key}: {gap} mm")

        if rows is not None:
            for finger in (1, 2):
                name = f"openarm_right_finger_joint{finger}"
                rows.append(("gripper", key, data.time, name, data.ctrl[arm.gripper],
                             data.joint(name).qpos[0], gap))

    verify_reset(arm, data)
    print("PASS right gripper: open, close, reopen, reset")


def check_controls(model, data):
    """Exercise the Viewer key handler with independent trials from home."""
    import numpy as np

    arm = ArmKeys(model)
    home = model.key("home")
    rows = []
    for j in range(1, 8):
        name = f"openarm_right_joint{j}"
        u = model.actuator(f"right_joint{j}_ctrl").id
        for key, sign in (("=", 1), ("-", -1)):
            initial = data.joint(name).qpos[0]
            arm.keys.put(ord(str(j)))
            arm.keys.put(ord(key))
            arm.update(data)
            expected = home.ctrl.copy()
            expected[u] += math.radians(2 * sign)
            np.testing.assert_allclose(data.ctrl, expected, rtol=0, atol=1e-12)
            for seconds in (0.1, 0.4):
                mujoco.mj_step(model, data, nstep=round(seconds / model.opt.timestep))
                measured = data.joint(name).qpos[0]
                rows.append((f"J{j}{key}", key, data.time, name, data.ctrl[u], measured, None))
            if not sign * (measured - initial) > 0:
                raise RuntimeError(f"{name} moved in the wrong direction for {key}")
            verify_reset(arm, data)

    check_grip(model, data, rows)
    path = Path(__file__).resolve().parents[2] / "results/day04/controls.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("trial", "key", "sim_time_s", "joint", "target_rad", "qpos_rad", "gap_mm"))
        for trial, key, t, name, target, q, gap in rows:
            writer.writerow((trial, key, f"{t:.3f}", name, f"{target:.8f}", f"{q:.8f}",
                             "" if gap is None else f"{gap:.3f}"))
    print(f"PASS J1-J7 +/-2 deg, gripper and resets: {path}")


def check_jacobian(model, data):
    """Compare the linear position prediction at home with FK on scratch data."""
    import numpy as np

    site = model.site("right_ee_control_point").id
    joints = [model.joint(f"openarm_right_joint{i}") for i in range(1, 8)]
    dofs = [int(j.dofadr[0]) for j in joints]
    origin = data.site_xpos[site].copy()
    full = np.zeros((3, model.nv))
    mujoco.mj_jacSite(model, data, full, None, site)
    jac = full[:, dofs]
    print("Home / Day 06 marker frame: world XYZ (m)", origin.round(7))
    print(f"J1-J7 DoF columns: {dofs} | {full.shape} -> {jac.shape}")
    print("Position Jacobian (m/rad), rows X Y Z:")
    for axis, row in zip("XYZ", jac):
        print(axis, " ".join(f"{v:+.6f}" for v in row))

    scratch = mujoco.MjData(model)

    def fk_offset(joint, radians):
        scratch.qpos[:] = data.qpos
        scratch.joint(joint.name).qpos[0] += radians
        mujoco.mj_forward(model, scratch)
        return scratch.site_xpos[site].copy() - origin

    # Central differences independently validate the order and sign of all columns.
    eps = 1e-5
    for i, joint in enumerate(joints):
        slope = (fk_offset(joint, eps) - fk_offset(joint, -eps)) / (2 * eps)
        np.testing.assert_allclose(jac[:, i], slope, atol=1e-8, rtol=0)

    dq = np.zeros(7)
    dq[0] = math.radians(0.5)
    predicted = jac @ dq
    actual = fk_offset(joints[0], dq[0])
    error_mm = np.linalg.norm(actual - predicted) * 1000
    print(f"J1 +0.5 deg ({dq[0]:.8f} rad), scratch FK only")
    print("J @ dq (mm):", (predicted * 1000).round(6))
    print("FK delta (mm):", (actual * 1000).round(6))
    print("FK XYZ (m):", (origin + actual).round(7))
    print(f"Linearization error: {error_mm:.6f} mm")
    for field in ("qpos", "qvel", "ctrl", "time"):
        np.testing.assert_array_equal(getattr(data, field), getattr(model.key("home"), field))
    print("PASS 7/7 Jacobian columns, simulation unchanged at home")


def check_fk(model, data):
    """Compare the named control site and fingertip geom origins in world metres."""
    import numpy as np

    site = "right_ee_control_point"
    tips = ("finger_inner_right_collision_00", "finger_outer_right_collision_00")
    joints = [f"openarm_right_joint{i}" for i in range(1, 8)]

    def sample(label):
        # Refresh derived world coordinates after integration, without advancing time.
        mujoco.mj_forward(model, data)
        xyz = data.site(site).xpos.copy()
        midpoint = (data.geom(tips[0]).xpos + data.geom(tips[1]).xpos) / 2
        q = np.array([data.joint(name).qpos[0] for name in joints])
        print(f"{label} t={data.time:.3f}s  J1={math.degrees(q[0]):+.5f} deg")
        print("  qpos J1-J7 (rad):", q.round(7))
        print("  site (m):", xyz.round(7), " tip midpoint (m):", midpoint.round(7))
        return xyz, midpoint

    print(f"World XYZ (m): {site}, id={model.site(site).id}")
    start, tip = sample("home")
    print("home tip minus site (m):", (tip - start).round(7))
    steps = round(0.5 / model.opt.timestep)
    mujoco.mj_step(model, data, nstep=steps)
    baseline, _ = sample("unchanged control")

    reset_home(model, data)
    np.testing.assert_allclose(data.site(site).xpos, start, atol=1e-10, rtol=0)
    arm = ArmKeys(model)
    arm.keys.put(ord("1"))
    arm.keys.put(ord("="))
    arm.update(data)
    expected = model.key("home").ctrl.copy()
    expected[model.actuator("right_joint1_ctrl").id] += math.radians(2)
    np.testing.assert_allclose(data.ctrl, expected, atol=1e-12, rtol=0)
    mujoco.mj_step(model, data, nstep=steps)
    end, end_tip = sample("J1 target +2 deg")
    for label, delta in (("site vs home", end - start), ("site vs baseline", end - baseline),
                         ("tip midpoint vs home", end_tip - tip)):
        print(f"{label}: delta XYZ (m)={delta.round(7)}, norm={np.linalg.norm(delta)*1000:.3f} mm")


def hand_config(home):
    config = synthetic_config()
    config["gripper_reference_m"] = home
    # Test-only clearance for the 8 cm lift, not a measured reach limit.
    config["workspace_max_m"][2] = home[2] + 0.10
    return config


def check_stream(model, data):
    """Exercise the Vision input contract without driving the arm."""
    import numpy as np

    reset_home(model, data)
    mujoco.mj_step(model, data, nstep=round(1 / model.opt.timestep))
    mujoco.mj_forward(model, data)
    reference = pick_points(data)["1"][1]
    stream = HandInput(initial_grip=.65, max_age_s=.2, min_confidence=.7,
                       scale=.5, **hand_config(reference))
    anchor = (.04, -.02, .54)
    # Expected world displacements are independent of the configured matrix.
    cases = [
        ("anchor", anchor, 1., (0, 0, 0)),
        ("+X", (.08, -.02, .54), .65, (0, -20, 0)),
        ("-X", (.00, -.02, .54), .65, (0, 20, 0)),
        ("+Y", (.04, .02, .54), .65, (0, 0, -20)),
        ("-Y", (.04, -.06, .54), .65, (0, 0, 20)),
        ("+Z", (.04, -.02, .58), .65, (20, 0, 0)),
        ("-Z", (.04, -.02, .50), .65, (-20, 0, 0)),
        ("open", anchor, 1., (0, 0, 0)),
        ("close", anchor, 0., (0, 0, 0)),
    ]
    print("synthetic | t_capture monotonic s | camera -> world m | scale=0.5")
    for label, xyz, grip, delta_mm in cases:
        time.sleep(.03)
        cmd = HandCommand(time.monotonic(), xyz, grip, True, .91, "synthetic")
        target = stream.update(cmd, now_s=time.monotonic())
        if stream.holding or stream.last_time != cmd.t_capture or target.limited_axes:
            raise AssertionError(f"{label}: held, dropped or clipped")
        expected_grip = .65 if label == "anchor" else grip
        np.testing.assert_allclose(target.xyz_robot_m, reference + np.array(delta_mm)/1000,
                                   atol=1e-9, rtol=0)
        np.testing.assert_allclose(target.grip, expected_grip)
        angle = grip_target(model, target.grip)
        np.testing.assert_allclose(angle, -.7854 * expected_grip, atol=1e-6)
        print(f"{label} {cmd} -> XYZ={target.xyz_robot_m.round(6)} "
              f"grip={target.grip} preview={angle:.6f} rad")
    np.testing.assert_array_equal(data.ctrl, model.key("home").ctrl)
    print(f"PASS {len(cases)} synthetic commands | no IK | controls at home")


def check_hand(model, data, *, references_only=False, axes=False):
    """Verify synthetic camera commands at the home site, without IK or stepping."""
    import numpy as np

    site = data.site("right_ee_control_point")
    home = site.xpos.copy()
    config = hand_config(home)
    print("SYNTHETIC | world XYZ (m) | no IK | home site:", home.round(7))
    if references_only or axes:
        # Use a non-default origin to verify the first sample replaces the placeholder.
        anchor = HandCommand(1.00, (0.04, -0.02, 0.54), 0., True, 0.91, "synthetic")
        if axes:
            # Independent expected directions. Only 16 mm clearance toward world -X.
            cases = (("X", 80, "Y", [0, -80, 0]),
                     ("Y", 80, "Z", [0, 0, -80]),
                     ("Z", 10, "X", [10, 0, 0]))
            for scale in (0.5, 1.0):
                stream = HandInput(initial_grip=0., max_age_s=0.2, min_confidence=0.7,
                                   scale=scale, **config)
                first = stream.update(anchor, now_s=1.01)
                np.testing.assert_array_equal(first.xyz_robot_m, home)
                print(f"scale={scale} | camera delta (mm) -> world delta (mm) | target XYZ (m)")
                for i, (axis, step, direction, expected) in enumerate(cases):
                    for n, sign in enumerate((1, -1)):
                        delta = np.zeros(3)
                        delta[i] = sign * step
                        xyz = tuple(np.asarray(anchor.xyz_camera_m) + delta / 1000)
                        t = anchor.t_capture + (2*i + n + 1) * 0.05
                        cmd = HandCommand(t, xyz, 0., True, 0.91, "synthetic")
                        target = stream.update(cmd, now_s=t + 0.01)
                        if stream.holding or target.limited_axes:
                            raise AssertionError(f"Held or clipped on camera {axis}")
                        measured = (target.xyz_robot_m - home) * 1000
                        np.testing.assert_allclose(measured, sign * scale * np.array(expected),
                                                   atol=1e-9, rtol=0)
                        print(f"  {axis} {sign*step:+d} -> {direction} "
                              f"{measured['XYZ'.index(direction)]:+.1f} | {target.xyz_robot_m.round(7)}")
            np.testing.assert_array_equal(data.ctrl, model.key("home").ctrl)
            print("PASS 12/12 synthetic axis checks | camera error: not measured")
            return

        stream = HandInput(initial_grip=0., max_age_s=0.2, min_confidence=0.7,
                           scale=0.5, **config)
        first = stream.update(anchor, now_s=1.01)
        if stream.holding:
            raise AssertionError("Reference was rejected")
        hand0 = stream.mapping["hand_reference_m"].copy()
        np.testing.assert_array_equal(hand0, anchor.xyz_camera_m)
        np.testing.assert_array_equal(first.xyz_robot_m, home)
        stationary = HandCommand(1.05, anchor.xyz_camera_m, 0., True, 0.91, "synthetic")
        target = stream.update(stationary, now_s=1.06)
        if stream.holding or stream.last_time != stationary.t_capture or target.limited_axes:
            raise AssertionError("Stationary sample was rejected or clipped")
        np.testing.assert_array_equal(target.xyz_robot_m, home)
        np.testing.assert_array_equal(data.ctrl, model.key("home").ctrl)
        print("Hand reference XYZ camera (m):", hand0)
        print("Hand delta XYZ camera (m):", stationary.xyz_camera_m - hand0)
        print("Target XYZ world (m):", target.xyz_robot_m.round(7))
        print("PASS stationary target at FK home, scale=0.5")
        return

    reference = HandCommand(1.00, (0., 0., 0.50), 0., True, 1., "synthetic")
    lifted = HandCommand(1.05, (0., -0.08, 0.50), 0.8, True, 1., "synthetic")
    lost = HandCommand(1.10, None, None, False, 0., "synthetic")
    stale = HandCommand(1.10, (0., 0.05, 0.50), 0., True, 1., "synthetic")

    for scale, dz in ((0.5, 0.04), (1.0, 0.08)):
        expected = home + [0., 0., dz]
        for reason, invalid, now in (("lost", lost, 1.11), ("stale", stale, 1.40)):
            # Start fresh so neither failure case can mask the other.
            stream = HandInput(initial_grip=0., max_age_s=0.2, min_confidence=0.7,
                               scale=scale, **config)
            first = stream.update(reference, now_s=1.01)
            np.testing.assert_array_equal(first.xyz_robot_m, home)
            target = stream.update(lifted, now_s=1.06)
            np.testing.assert_allclose(target.xyz_robot_m, expected, rtol=0, atol=1e-10)
            if target.limited_axes or target.grip != lifted.grip or stream.holding:
                raise AssertionError("Invalid lift target")
            if reason == "lost":
                mujoco.mj_forward(model, data)
                print(f"scale={scale} grip={target.grip}")
                print("  Retargeting target XYZ (m):", target.xyz_robot_m.round(7))
                print("  MuJoCo measured XYZ (m):   ", site.xpos.round(7))
                print(f"  Target lift above home: {(target.xyz_robot_m[2] - home[2])*100:.1f} cm")
            last_xyz = target.xyz_robot_m.copy()
            held = stream.update(invalid, now_s=now)
            np.testing.assert_array_equal(held.xyz_robot_m, last_xyz)
            if not stream.holding or held.grip != lifted.grip:
                raise AssertionError(f"Failed to hold on {reason}")
            # A fresh sample after a dropout sets a new reference without jumping.
            fresh = HandCommand(now + 0.01, (0.03, 0.02, 0.50), 0., True, 1., "synthetic")
            resumed = stream.update(fresh, now_s=now + 0.02)
            np.testing.assert_array_equal(resumed.xyz_robot_m, last_xyz)
            if stream.holding or resumed.grip != lifted.grip:
                raise AssertionError(f"Failed to re-anchor after {reason}")
            print(f"  PASS {reason}: held XYZ and grip={held.grip}, re-anchored")
    for field in ("ctrl", "qpos", "qvel", "time"):
        np.testing.assert_array_equal(getattr(data, field), getattr(model.key("home"), field))
    np.testing.assert_array_equal(site.xpos, home)
    print("PASS MuJoCo remains at home")


def marker_cases(model, data):
    """Replay a synthetic stream once, then inspect its snapshots in any order."""
    import numpy as np

    home = data.site("right_ee_control_point").xpos.copy()
    stream = HandInput(initial_grip=0., max_age_s=0.2, min_confidence=0.7,
                       scale=1., **hand_config(home))
    # Vertical offsets in cm from the same hand reference as --check-references.
    cases = []
    for i, (label, lift, expected) in enumerate([
        ("Reference", 0, 0), ("Stationary", 0, 0), ("Lift", 8, 8),
        ("Beyond Z limit", 15, 10), ("Lost tracking", None, 10),
        ("Re-anchor", 0, 10), ("Lower", -5, 5)
    ]):
        t = 1 + i * 0.05
        valid = lift is not None
        xyz = (0.04, -0.02 - lift / 100, 0.54) if valid else None
        grip = (0.8 if i in (2, 3, 6) else 0.) if valid else None
        cmd = HandCommand(t, xyz, grip, valid, float(valid), "synthetic")
        target = stream.update(cmd, now_s=t + 0.01)
        np.testing.assert_allclose(target.xyz_robot_m, home + [0, 0, expected / 100],
                                   atol=1e-10, rtol=0)
        if stream.holding != (not valid) or target.grip != (0. if i < 2 else 0.8):
            raise AssertionError(label)
        if i == 3 and target.limited_axes != ("Z",):
            raise AssertionError("Missing Z clamp")
        print(f"{i+1} {label}: target XYZ (m)={target.xyz_robot_m.round(6)} grip={target.grip}")
        cases.append((label, target.xyz_robot_m.copy()))
    np.testing.assert_array_equal(data.ctrl, model.key("home").ctrl)
    print("FK XYZ world (m):", home.round(6), "| synthetic scale=1 | no IK", flush=True)
    return home, cases


def draw_marker(scene, home, target):
    import numpy as np

    def geom(pos, radius, rgba):
        g = scene.geoms[scene.ngeom]
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_SPHERE, np.full(3, radius),
                           pos, np.eye(3).ravel(), np.array(rgba, dtype=np.float32))
        scene.ngeom += 1
        return g

    # Ring in world XZ to keep the site visible through its surrounding housing.
    for a, b in zip(range(0, 360, 10), range(10, 361, 10)):
        ends = [home + 0.052 * np.array([math.cos(math.radians(t)), 0.,
                                         math.sin(math.radians(t))]) for t in (a, b)]
        g = geom(home, 0.002, [0, 0.92, 1, 1])
        mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, 0.002, *ends)
    orange = [1, 0.35, 0.02, 1]
    geom(target, 0.012, orange)
    arrow = geom(target, 0.004, orange)
    mujoco.mjv_connector(arrow, mujoco.mjtGeom.mjGEOM_ARROW, 0.004,
                         target + [0, 0, 0.085], target)


def sync_controls(window):
    """Reserve numeric shortcuts for our controls in interactive modes."""
    window.sync()
    # Viewer can also toggle geom groups with number keys. Restore the
    # Pedestal floor (0), visuals (2) and hidden collision meshes (3).
    with window.lock():
        groups = window.opt.geomgroup
        if tuple(groups[:4]) == (1, 1, 1, 0):
            return
        groups[:4] = (1, 1, 1, 0)
    window.sync()


def marker_viewer(model, data, home, cases):
    import mujoco.viewer as viewer

    keys = SimpleQueue()
    keys.put(ord("3"))
    print("Viewer | 1–7: xem mẫu | xanh: FK | cam: đích | mũi tên: -Z world", flush=True)
    with viewer.launch_passive(model, data, key_callback=keys.put,
                               show_left_ui=False, show_right_ui=False) as window:
        with window.lock():
            window.cam.lookat[:] = home + [0.04, 0, 0.05]
            window.cam.azimuth, window.cam.elevation, window.cam.distance = 90, -18, 0.68
        while window.is_running():
            while not keys.empty():
                i = keys.get() - ord("1")
                if 0 <= i < len(cases):
                    label, xyz = cases[i]
                    with window.lock():
                        window.user_scn.ngeom = 0
                        draw_marker(window.user_scn, home, xyz)
                    print(f"{i+1} {label} | target={xyz.round(6)} | FK={home.round(6)} m", flush=True)
            sync_controls(window)
            time.sleep(1/60)


def jaw_center(data):
    return (data.geom("finger_inner_right_collision_00").xpos
            + data.geom("finger_outer_right_collision_00").xpos) / 2


def solve_xyz(model, data, target, *, jaws=False, top_down=False, max_steps=100, tolerance=0.0005, damping=0.02):
    """DLS with optional top-down jaw orientation in world metres. Never change the live simulation."""
    import numpy as np

    site = model.site("right_ee_control_point").id
    joints = [model.joint(f"openarm_right_joint{i}") for i in range(1, 8)]
    motors = [model.actuator(f"right_joint{i}_ctrl") for i in range(1, 8)]
    q = [j.qposadr[0] for j in joints]
    dofs = [j.dofadr[0] for j in joints]
    ids = [a.id for a in motors]
    low = np.maximum(model.jnt_range[[j.id for j in joints], 0], model.actuator_ctrlrange[ids, 0])
    high = np.minimum(model.jnt_range[[j.id for j in joints], 1], model.actuator_ctrlrange[ids, 1])
    trial = mujoco.MjData(model)
    trial.qpos[:] = data.qpos
    trial.qpos[q] = np.clip(trial.qpos[q], low, high)
    full = np.empty((3, model.nv))
    angular = np.empty_like(full) if top_down else None
    if top_down:
        if not jaws:
            raise ValueError("Top-down probes use the jaw midpoint")
        # Local -Z down, fingers along world X (yaw +90 degrees).
        desired = np.array([1., 0., 0., 1.]) / math.sqrt(2)
        current, rotation = np.empty(4), np.empty(3)
        weight = .15  # metres per radian
    for step in range(max_steps + 1):
        mujoco.mj_forward(model, trial)
        point = jaw_center(trial) if jaws else trial.site_xpos[site]
        error = target - point
        distance = np.linalg.norm(error)
        if top_down:
            mujoco.mju_mat2Quat(current, trial.site_xmat[site])
            mujoco.mju_subQuat(rotation, desired, current)
            # Quaternion difference is local, angular Jacobian is world-aligned.
            world_rotation = trial.site_xmat[site].reshape(3, 3) @ rotation
            error = np.concatenate((error, weight * world_rotation))
        if distance <= tolerance and (not top_down or np.linalg.norm(rotation) < .002):
            command = data.ctrl.copy()
            command[ids] = trial.qpos[q]
            if top_down:
                # Static gravity offset for the Pedestal position servos.
                command[ids] += trial.qfrc_bias[dofs] / model.actuator_gainprm[ids, 0]
                command[ids] = np.clip(command[ids], low, high)
            return command, step, distance
        if step == max_steps or not np.isfinite(distance):
            break
        if jaws:
            # Finger angles are fixed during IK, so the midpoint is rigid in the hand frame.
            mujoco.mj_jac(model, trial, full, angular, point, model.site_bodyid[site])
        else:
            mujoco.mj_jacSite(model, trial, full, None, site)
        jac = full[:, dofs]
        if top_down:
            jac = np.vstack((jac, weight * angular[:, dofs]))
        dq = jac.T @ np.linalg.solve(jac @ jac.T + damping**2 * np.eye(len(error)), error)
        dq *= math.radians(2) / max(math.radians(2), np.max(np.abs(dq)))
        trial.qpos[q] = np.clip(trial.qpos[q] + dq, low, high)
    return None, step, distance


def run_ik(model, data, show, lift_only=False):
    import numpy as np

    site = data.site("right_ee_control_point")
    home = site.xpos.copy()
    targets = {"home": home, "lift": home + [0, 0, .03], "far": home + [0, 0, 1.5]}
    right = [model.actuator(f"right_joint{i}_ctrl").id for i in range(1, 8)]
    fixed = np.delete(np.arange(model.nu), right)

    def display(window, target):
        with window.lock():
            window.user_scn.ngeom = 0
            draw_marker(window.user_scn, site.xpos, target)
        sync_controls(window)

    def attempt(name, window=None):
        target = targets[name]
        previous = data.ctrl.copy()
        command, steps, error = solve_xyz(model, data, target)
        ok = command is not None
        print(f"{name}: target world (m) {target.round(7)}, iterations={steps}, "
              f"FK residual={error*1000:.4f} mm")
        if ok:
            np.testing.assert_array_equal(command[fixed], model.key("home").ctrl[fixed])
            data.ctrl[:] = command
            print("Right targets (deg):", np.degrees(command[right]).round(4))
        else:
            print("IK FAILED: keeping last valid controls", flush=True)
        applied = command if ok else previous
        start = time.monotonic()
        for i in range(100):
            mujoco.mj_step(model, data, nstep=round(.01 / model.opt.timestep))
            mujoco.mj_forward(model, data)
            if i in (9, 49, 99):
                gap = np.linalg.norm(target - site.xpos)
                print(f"t={data.time:.3f}s FK measured (m) {site.xpos.round(7)}, "
                      f"error={gap*1000:.3f} mm", flush=True)
            if window is not None:
                if not window.is_running():
                    return
                display(window, target)
                time.sleep(max(0., start + (i+1)*.01 - time.monotonic()))
        np.testing.assert_array_equal(data.ctrl, applied)
        if not ok:
            print("PASS previous controls unchanged", flush=True)
        return [name, int(ok), steps, *target, error*1000, *site.xpos, gap*1000]

    if not show:
        if lift_only:
            attempt("lift")
            return
        rows = []
        for name in targets:
            reset_home(model, data)
            row = attempt(name)
            if row[1] != (name != "far") or not np.isfinite(row[2:]).all():
                raise AssertionError(name)
            rows.append(row)
        # Also test rejection with a non-home command already active.
        reset_home(model, data)
        valid, _, _ = solve_xyz(model, data, targets["lift"])
        data.ctrl[:] = valid
        if attempt("far")[1]:
            raise AssertionError("Far target accepted")
        path = Path(__file__).resolve().parents[2] / "results/day07/ik.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["case", "converged", "iterations", "target_x_m", "target_y_m",
                             "target_z_m", "fk_residual_mm", "actual_x_m", "actual_y_m",
                             "actual_z_m", "distance_after_1s_mm"])
            writer.writerows(rows)
        print("PASS 3 cases + hold after valid lift:", path)
        return

    import mujoco.viewer as viewer
    keys = SimpleQueue()
    print("0 reset | 1 lift | 2 home | 3 far (hold current command)", flush=True)
    with viewer.launch_passive(model, data, key_callback=keys.put,
                               show_left_ui=False, show_right_ui=False) as window:
        def focus(far):
            with window.lock():
                window.cam.lookat[:] = home + [0.035, 0., .7 if far else .03]
                window.cam.azimuth, window.cam.elevation = 90, -15
                window.cam.distance = 2.7 if far else .52

        focus(False)
        display(window, targets["lift"])
        while window.is_running():
            if not keys.empty():
                key = keys.get()
                if ord("0") <= key <= ord("3"):
                    focus(key == ord("3"))
                    if key != ord("3"):
                        reset_home(model, data)
                    if key == ord("0"):
                        display(window, home)
                    else:
                        attempt({"1": "lift", "2": "home", "3": "far"}[chr(key)], window)
            else:
                sync_controls(window)
                time.sleep(1/60)


def pick_points(data):
    import numpy as np

    cube = data.body("cube").xpos.copy()
    goal = data.site("goal").xpos.copy()
    print("Settled cube / goal (world m):", cube, goal)
    return {
        "1": ("approach", cube + [0, 0, .10]),
        "2": ("grasp", cube),
        "3": ("lift_height", cube + [0, 0, .110]),
        "4": ("above_goal", np.array([*goal[:2], cube[2] + .110])),
        "5": ("release", goal + [0, 0, HALF_EDGE + .005]),
    }


LIFT_M = .05
REST_S = 2.
REST_DRIFT_M = .001
REST_ANGLE_DEG = 1.


def projected_margin(offset, rotation, half_size, goal_half_size):
    """Signed minimum edge margin in goal coordinates, including box tilt."""
    import numpy as np

    extent = np.abs(rotation[:2]) @ half_size
    return (goal_half_size[:2] - np.abs(offset[:2]) - extent).min()


def box_clearances(model, data):
    """Lowest corner above the horizontal table and margin in the goal plane."""
    import numpy as np

    box, top, goal = data.geom("cube_box"), data.geom("table_top"), data.site("goal")
    half = model.geom(box.id).size
    rotation = box.xmat.reshape(3, 3)
    height = box.xpos[2] - np.abs(rotation[2]) @ half
    surface = top.xpos[2] + model.geom(top.id).size[2]
    local = goal.xmat.reshape(3, 3).T
    margin = projected_margin(local @ (box.xpos-goal.xpos), local @ rotation,
                              half, model.site(goal.id).size)
    return height - surface, margin


def cube_contacts(model, data):
    """Return the geom IDs touching the cube and the right fingers involved."""
    cube = model.geom("cube_box").id
    fingers = {model.body(f"openarm_right_ee_{side}_finger").id for side in ("inner","outer")}
    neighbors = set()
    for contact in data.contact:
        a, b = contact.geom
        if a == cube or b == cube:
            neighbors.add(int(b if a == cube else a))
    return neighbors, {int(model.geom_bodyid[i]) for i in neighbors} & fingers


def check_criteria(model, data):
    """Probe free fall and settling. Rotated examples are geometry only."""
    import numpy as np

    reset_home(model, data)
    cube = data.body("cube")
    top = model.geom("table_top").id
    print("cube_box, table_top, goal IDs:", model.geom("cube_box").id, top, model.site("goal").id)
    speed = np.empty(6)
    for t in (0., .05, 1.):
        steps = round((t-data.time)/model.opt.timestep)
        if steps:
            mujoco.mj_step(model, data, nstep=steps)
        mujoco.mj_forward(model, data)
        mujoco.mj_objectVelocity(model, data, mujoco.mjtObj.mjOBJ_BODY, cube.id, speed, 0)
        bottom, margin = box_clearances(model, data)
        touching, fingers = cube_contacts(model, data)
        print(f"t={data.time:.3f}s xyz(m)={cube.xpos.round(7)} quat(wxyz)={cube.xquat.round(6)} "
              f"v(m/s)={speed[3:].round(6)} omega(rad/s)={speed[:3].round(6)} "
              f"bottom={bottom*1000:.4f}mm margin={margin*1000:.3f}mm "
              f"table_only={touching == {top}} fingers={len(fingers)}")
        if fingers or (t == 1. and (touching != {top} or margin >= 0)):
            raise AssertionError("Unexpected reset contacts or layout")
    half = model.geom("cube_box").size
    goal_half = model.site("goal").size
    for deg in (0,45):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        rotation = np.array([[c,-s,0],[s,c,0],[0,0,1]])
        offset = np.array([.020,0,0])
        margin = projected_margin(offset, rotation, half, goal_half)
        corners = np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])
        edges = (corners * half) @ rotation.T + offset
        np.testing.assert_allclose(margin, (goal_half[:2]-np.abs(edges[:,:2])).min(), atol=1e-12)
        print(f"Geometry only: offset=20mm yaw={deg}deg margin={1000*margin:.3f}mm")
    print(f"PASS geometry | lift >= {LIFT_M*1000:g}mm with both fingers after support | "
          f"table only, inside for {REST_S:g}s within {REST_DRIFT_M*1000:g}mm / {REST_ANGLE_DEG:g}deg")


def verify_rest(model, data, window):
    """Require continuous support, release, containment and bounded pose drift."""
    import numpy as np

    cube = data.body("cube")
    table = model.body("table").id
    pos, rot = cube.xpos.copy(), cube.xmat.reshape(3, 3).copy()
    dt = model.opt.timestep
    start = time.monotonic()
    margin_min, drift_max, angle_max = math.inf, 0., 0.
    for i in range(math.ceil(REST_S / dt) + 1):
        if i:
            mujoco.mj_step(model, data)
            mujoco.mj_forward(model, data)
        neighbors = set()
        for contact in data.contact:
            pair = set(model.geom_bodyid[contact.geom])
            if cube.id in pair:
                neighbors.update(pair - {cube.id})
        _, margin = box_clearances(model, data)
        drift = np.linalg.norm(cube.xpos - pos)
        delta = rot.T @ cube.xmat.reshape(3, 3)
        angle = math.degrees(math.acos(np.clip((delta.trace()-1)/2, -1, 1)))
        if neighbors != {table} or margin < 0 or drift > REST_DRIFT_M or angle > REST_ANGLE_DEG:
            raise RuntimeError(f"rest at {i*dt:.3f}s: contacts={neighbors}, margin={margin*1000:.3f}mm "
                               f"drift={drift*1000:.4f}mm rotation={angle:.4f}deg")
        margin_min = min(margin_min, margin)
        drift_max = max(drift_max, drift)
        angle_max = max(angle_max, angle)
        if window is not None and i % 20 == 0:
            if not window.is_running():
                print("rest interrupted, no score")
                return
            window.sync()
            time.sleep(max(0., start + i*dt - time.monotonic()))
    print(f"PASS scripted baseline: rest={i*dt:.3f}s final={cube.xpos.round(7)}m "
          f"margin={margin_min*1000:.3f}mm drift={drift_max*1000:.6f}mm "
          f"rotation={angle_max:.6f}deg", flush=True)


def run_pick(model, data, window=None, recorder=None, *, scenario="baseline"):
    """One uninterrupted actuator-driven trial, with no object state edits."""
    import numpy as np

    reset_home(model, data)
    if recorder is not None:
        recorder.begin(data)
    home = data.ctrl.copy()
    ids = [model.actuator(f"right_joint{i}_ctrl").id for i in range(1, 8)]
    finger = model.actuator("right_finger1_ctrl").id
    left = [i for i in range(model.nu) if i not in ids + [finger]]
    cube = data.body("cube")
    table = model.body("table").id
    fingers = {model.body(f"openarm_right_ee_{side}_finger").id for side in ("inner", "outer")}
    dt = model.opt.timestep
    start = time.monotonic()
    phases = [
        ("open", None, .65, .5),
        ("approach", "1", None, 1.5),
        ("descend", "2", None, 1.0),
        ("close", None, 0., .5),
        ("lift", "3", None, 1.2),
        ("transport", "4", None, 1.6),
        ("lower", "5", None, 1.2),
        ("release", None, .65, .5),
        ("retreat", "4", None, 1.0),
    ]
    if scenario == "drop":
        # Open over the original position immediately after lift.
        phases = phases[:5] + [phases[7]]
    elif scenario == "hold":
        phases = phases[:6]
    elif scenario == "push":
        # Only the outer finger touches the rear face. Keep the jaws open.
        phases = phases[:1] + [("approach", "1", None, 1.5), ("align", "above", None, 1.), ("descend", "behind", None, 1.)]
        phases += [("push", f"slide{i}", None, .35) for i in range(1, 9)]
        phases += [("withdraw", "back", None, .6), ("retreat", "up", None, 1.)]
    elif scenario != "baseline":
        raise ValueError(scenario)
    for phase, key, grip, duration in phases:
        initial = data.ctrl.copy()
        target = None
        if key:
            target = points[key][1]
            cmd, iterations, residual = solve_xyz(model, data, target, jaws=True, top_down=True)
            if cmd is None:
                raise RuntimeError(f"{phase}: IK failed after {iterations}, error={residual*1000:.2f} mm")
        else:
            cmd = initial.copy()
            cmd[finger] = grip_target(model, grip)
        timeout = duration + 1.
        ready_ticks = 0
        for tick in range(1, round(timeout / dt) + 1):
            elapsed = tick * dt
            u = min(1., elapsed / duration)
            control = initial + u*u*(3-2*u)*(cmd-initial)
            control[left] = home[left]
            if recorder is None:
                data.ctrl[:] = control
            else:
                recorder.apply(data, control, phase)
            mujoco.mj_step(model, data)
            if recorder is not None:
                recorder.after_step(data)
            touching = set()
            for contact in data.contact:
                bodies = set(model.geom_bodyid[contact.geom])
                if table in bodies and cube.id not in bodies:
                    raise RuntimeError(f"{phase}: robot-table contact at t={data.time:.3f}")
                if cube.id in bodies:
                    touching.update(bodies & fingers)
            if phase in ("lift", "transport", "lower") and touching != fingers:
                raise RuntimeError(f"{phase}: lost grip at {data.time:.3f}s")
            if tick % 10:
                continue
            mujoco.mj_forward(model, data)
            center = jaw_center(data)
            if window is not None:
                if not window.is_running():
                    return
                with window.lock():
                    window.user_scn.ngeom = 0
                    if target is not None:
                        draw_marker(window.user_scn, center, target)
                sync_controls(window)
                time.sleep(max(0., start + data.time - time.monotonic()))
            gap = finger_gap_mm(model, data)
            if key:
                err = np.linalg.norm(target - center)*1000
                ok = err < 3.
                detail = f"error={err:.2f}mm"
            else:
                ok = len(touching) == 2 if phase == "close" else gap > 85 and not touching
                detail = f"grip={grip}"
            ready_ticks = ready_ticks + 10 if u == 1 and ok else 0
            log = (f"t={data.time:.2f} {phase} {detail} gap={gap:.2f}mm "
                   f"contacts={len(touching)} cube={cube.xpos.round(5)}")
            if ready_ticks * dt >= (.10 if key else .30):
                print(log, flush=True)
                break
        else:
            raise RuntimeError(f"Timeout after {timeout:.2f}s: {log}")
        if phase == "open":
            origin = cube.xpos.copy()
            points = pick_points(data)
            if scenario == "push":
                start_push = origin + [-.053, .080, -.01]
                end_push = start_push.copy()
                end_push[1] = data.site("goal").xpos[1] + .058
                points["above"] = ("align", start_push + [0,0,.055])
                points["behind"] = ("descend", start_push)
                for i, pt in enumerate(np.linspace(start_push, end_push, 9)[1:], 1):
                    points[f"slide{i}"] = ("push", pt)
                points["back"] = ("withdraw", end_push + [0,.04,0])
                points["up"] = ("retreat", end_push + [0,.04,.11])
        if phase in ("lift", "transport"):
            rise = cube.xpos[2] - origin[2]
            bottom, _ = box_clearances(model, data)
            print(f"Cube rise={rise*1000:.2f}mm bottom above table={bottom*1000:.3f}mm")
            if bottom < LIFT_M or len(touching) != 2:
                raise RuntimeError(f"{phase}: cube not held")

    if recorder is None:
        verify_rest(model, data, window)
    else:
        recorder.wait_for_rest(data)


def run_reach(model, data, show, *, waypoints=False):
    """Independent open-jaw reach probes, with no grasp or transport."""
    import numpy as np

    targets = {
        "1": ("above_cube", np.array([*CUBE_START[:2], TABLE_Z + .13])),
        "2": ("at_cube", np.array([*CUBE_START[:2], TABLE_Z + .05])),
        "3": ("above_goal", np.array([*GOAL[:2], TABLE_Z + .13])),
    }
    if waypoints:
        reset_home(model, data)
        mujoco.mj_step(model, data, nstep=round(1 / model.opt.timestep))
        mujoco.mj_forward(model, data)
        targets = pick_points(data)
        pads = [i for i in range(model.ngeom)
                if model.geom(i).name.startswith("finger_")
                and "_right_collision_" in model.geom(i).name]
        table = model.geom("table_top").id
    site = data.site("right_ee_control_point")
    bodies = [model.body(i).name for i in range(model.nbody)]
    motors = [model.actuator(f"right_joint{i}_ctrl").id for i in range(1, 8)]
    grip_id = model.actuator("right_finger1_ctrl").id

    def probe(key, window=None):
        name, target = targets[key]
        reset_home(model, data)
        data.ctrl[grip_id] = grip_target(model, .65)
        hits = {}

        def advance(seconds, command=None):
            count = round(seconds / model.opt.timestep)
            start = time.monotonic()
            initial = data.ctrl.copy()
            for i in range(count):
                if command is not None:
                    fraction = min(1., i * model.opt.timestep / .75)
                    data.ctrl[motors] = initial[motors] + fraction * (command[motors] - initial[motors])
                mujoco.mj_step(model, data)
                for contact in data.contact:
                    a, b = sorted(bodies[model.geom_bodyid[g]] for g in contact.geom)
                    if a.startswith("openarm_left_ee_") and b.startswith("openarm_left_ee_"):
                        continue
                    if a.startswith("openarm_") or b.startswith("openarm_"):
                        hits[(a, b)] = round(data.time, 4)
                if window is not None and (i+1) % 10 == 0:
                    if not window.is_running():
                        return False
                    mujoco.mj_forward(model, data)
                    with window.lock():
                        window.user_scn.ngeom = 0
                        draw_marker(window.user_scn, jaw_center(data), target)
                    sync_controls(window)
                    time.sleep(max(0., start + (i+1)*model.opt.timestep - time.monotonic()))
            mujoco.mj_forward(model, data)
            return True

        if not advance(1.):
            return
        if waypoints and key in ("2", "5"):
            # Approach low probes from above to avoid sweeping through the cube.
            via = targets["1" if key == "2" else "4"][1]
            pre, _, _ = solve_xyz(model, data, via, jaws=True, top_down=True)
            if pre is None:
                raise RuntimeError("Approach IK failed")
            if not advance(1.5, pre):
                return
        command, steps, residual = solve_xyz(model, data, target, jaws=True, top_down=waypoints)
        print(f"{name} target (m)={target} iterations={steps} IK={1000*residual:.3f} mm")
        if command is None:
            raise RuntimeError(f"Cannot reach {name}, previous controls retained")
        if not advance(1.5, command):
            return
        np.testing.assert_allclose(data.ctrl, command, rtol=0, atol=1e-12)
        center = jaw_center(data)
        axis = -site.xmat.reshape(3, 3)[:, 2]
        tilt = math.degrees(math.acos(np.clip(-axis[2], -1., 1.)))
        error = np.linalg.norm(target - center) * 1000
        gap = finger_gap_mm(model, data)
        print(f"jaw midpoint={center.round(6)} site={site.xpos.round(6)} m error={error:.3f} mm")
        print(f"approach={axis.round(4)} tilt from down={tilt:.2f} deg "
              f"gap={gap:.2f} mm contacts (last time s)={hits}", flush=True)
        if waypoints:
            clearance = min(mujoco.mj_geomDistance(model, data, g, table, 1., None)
                            for g in pads) * 1000
            print(f"Final finger-table clearance={clearance:.2f} mm", flush=True)
        # Keep the initial finger-to-finger contact separate from scene contacts.
        return [name, *target, steps, residual*1000, *center, error, *axis, tilt, gap,
                int(any("table" in pair for pair in hits)),
                int(any("cube" in pair for pair in hits))]

    if not show:
        rows = [probe(key) for key in targets]
        if waypoints:
            return
        path = Path(__file__).resolve().parents[2] / "results/day08/reach.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["case", "target_x_m", "target_y_m", "target_z_m", "iterations",
                             "fk_residual_mm", "jaw_x_m", "jaw_y_m", "jaw_z_m", "error_mm",
                             "axis_x", "axis_y", "axis_z", "tilt_deg", "gap_mm",
                             "robot_table_contact", "robot_cube_contact"])
            writer.writerows(rows)
        print("Reach log:", path)
        return
    import mujoco.viewer as viewer
    keys = SimpleQueue()
    print("1 approach | 2 grasp | 3 lift height | 4 above goal | 5 release | 0 reset"
          if waypoints else "1 above cube | 2 at cube | 3 above goal | 0 reset", flush=True)
    with viewer.launch_passive(model, data, key_callback=keys.put,
                               show_left_ui=False, show_right_ui=False) as window:
        with window.lock():
            scene_camera(window.cam)
            window.cam.distance = .92
        keys.put(ord("1"))
        while window.is_running():
            if not keys.empty():
                key = keys.get()
                if key == ord("0"):
                    reset_home(model, data)
                    mujoco.mj_step(model, data, nstep=round(1/model.opt.timestep))
                    mujoco.mj_forward(model, data)
                    with window.lock():
                        window.user_scn.ngeom = 0
                elif chr(key) in targets:
                    probe(chr(key), window)
            else:
                sync_controls(window)
                time.sleep(1/60)


def synthetic_motion():
    """30 Hz camera frames. None represents a tick with no new frame."""
    import numpy as np

    origin = np.array([.04, -.02, .54])
    previous = np.zeros(3)
    opening = .65
    for label, offset, grip in [
        ("right", [.08, 0, 0], .65),
        ("up", [.08, -.08, 0], .65),
        ("away", [.08, -.08, .08], .65),
        ("close", [.08, -.08, .08], 0.),
        ("open", [.08, -.08, .08], 1.),
        ("return", [0, 0, 0], 1.),
    ]:
        for frame in range(45):
            u = min(1., frame / 27)
            u = u*u*(3-2*u)
            xyz = origin + previous + u*(np.array(offset)-previous)
            yield label, tuple(xyz.tolist()), float(opening + u*(grip-opening)), frame == 44
        previous, opening = np.array(offset), grip
    yield "lost", None, None, True
    yield "reanchor", tuple(origin.tolist()), 0., True
    # Let a delayed frame age past 200 ms without making it a duplicate.
    for _ in range(9):
        yield "gap", None, None, False
    yield "stale", (.12, -.02, .54), 0., True
    yield "reanchor", tuple(origin.tolist()), 0., True
    yield "unreachable", (-.78, -.22, 1.10), 0., True
    for i in range(30):
        yield "resume", (.04, -.02, .54), 1., i == 29


SAMPLE_PATH = Path(__file__).resolve().parents[2] / "results/day10/synthetic.npy"
RIGHT_JOINTS = [f"openarm_right_joint{i}" for i in range(1, 8)] + ["openarm_right_finger_joint1"]
RIGHT_MOTORS = [f"right_joint{i}_ctrl" for i in range(1, 8)] + ["right_finger1_ctrl"]


WEBCAM_PATH = SAMPLE_PATH.with_name("webcam.npy")


class SampleWriter:
    """Local smoke-test file. Each row is one RobotSample plus channel metadata."""
    def __init__(self, model, renderer, rows, episode_id="synthetic-0"):
        self.episode_id = episode_id
        import numpy as np

        joints = [model.joint(name) for name in RIGHT_JOINTS]
        self.q = [j.qposadr[0] for j in joints]
        self.v = [j.dofadr[0] for j in joints]
        self.ids = [model.actuator(name).id for name in RIGHT_MOTORS]
        np.testing.assert_array_equal(model.actuator_trnid[self.ids, 0], [j.id for j in joints])
        self.renderer = renderer
        self.camera = mujoco.MjvCamera()
        scene_camera(self.camera)
        self.camera.distance = .92
        self.rows = rows
        self.count = 0

    def observe(self, data, step):
        self.obs = (step, time.monotonic(), data.qpos[self.q], data.qvel[self.v])

    def sample(self, model, data, t_action):
        import numpy as np

        step, t_obs, qpos, qvel = self.obs
        action = data.ctrl[self.ids]
        limits = model.actuator_ctrlrange[self.ids]
        if np.any(action < limits[:, 0]) or np.any(action > limits[:, 1]):
            raise ValueError("Command outside ctrlrange")
        self.renderer.update_scene(data, camera=self.camera)
        self.renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = False
        rgb = self.renderer.render()
        sample = RobotSample(self.episode_id, step, t_obs, t_action, time.monotonic(),
                             qpos, qvel, action, rgb)
        if round(data.time / model.opt.timestep) != step:
            raise RuntimeError("Physics advanced between observation and RGB")
        return sample

    def capture(self, model, data, t_action):
        sample = self.sample(model, data, t_action)
        row = self.rows[self.count]
        for name, value in vars(sample).items():
            row[name] = value
        row["joint_names"], row["actuator_names"] = RIGHT_JOINTS, RIGHT_MOTORS
        row["dt_s"], row["units"] = model.opt.timestep, "rad,rad/s,rad"
        self.count += 1


def inspect_samples(path=SAMPLE_PATH):
    import numpy as np

    rows = np.load(path, mmap_mode="r", allow_pickle=False)
    live = path == WEBCAM_PATH
    if len(rows) < 3 or not np.all(rows["episode_id"] == ("mediapipe_plane-0" if live else "synthetic-0")):
        raise ValueError("Insufficient samples or unexpected source")
    for field in ("sim_step", "t_obs", "t_action", "t_rgb"):
        if not np.all(np.diff(rows[field]) > 0):
            raise ValueError(f"Non-increasing {field}")
    if not np.all((rows["t_obs"] <= rows["t_action"]) & (rows["t_action"] <= rows["t_rgb"])):
        raise ValueError("Invalid timestamp order")
    if not (np.all(rows["joint_names"] == RIGHT_JOINTS) and
            np.all(rows["actuator_names"] == RIGHT_MOTORS)):
        raise ValueError("Channel order mismatch")
    intervals = np.diff(rows["sim_step"]) * rows["dt_s"][0]
    if live:
        if np.any(intervals < .1):
            raise ValueError("Webcam samples too close")
        print("sim intervals (s) min/median/max", np.percentile(intervals, [0,50,100]))
    else:
        np.testing.assert_allclose(intervals, .1)
    for i, row in enumerate(rows):
        sample = RobotSample(str(row["episode_id"]), int(row["sim_step"]), row["t_obs"],
                             row["t_action"], row["t_rgb"], row["qpos"], row["qvel"],
                             row["action"], row["rgb"])
        if not np.ptp(sample.rgb):
            raise ValueError(f"Blank RGB at row {i}")
        if i in (0, len(rows)//2, len(rows)-1):
            print(f"rgb[{i}] step={sample.sim_step} obs/action/rgb (s) "
                  f"{sample.t_obs:.6f}/{sample.t_action:.6f}/{sample.t_rgb:.6f}")
            for name in ("qpos", "qvel", "action"):
                print(name, row[name].round(5))
    from PIL import Image, ImageDraw
    preview = Image.new("RGB", (960, 224), "#172637")
    draw = ImageDraw.Draw(preview)
    for column, i in enumerate((0, len(rows)//2, len(rows)-1)):
        x = column * 320
        preview.paste(Image.fromarray(rows["rgb"][i]), (x, 0))
        draw.text((x+8, 184), f"RGB[{i}]   sim_step {rows['sim_step'][i]}")
        draw.text((x+8, 201), f"Grip (rad)   qpos {rows['qpos'][i,-1]:.5f}   action {rows['action'][i,-1]:.5f}")
    preview.save(path.with_name("webcam-preview.png" if live else "preview.png"))
    print(f"PASS {len(rows)} samples {rows['rgb'].shape} "
          f"RGB delay p95={np.percentile(rows['t_rgb']-rows['t_obs'],95)*1000:.2f}ms")


def record_samples(model, data, window=None):
    import numpy as np

    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    dtype = [("episode_id", "U24"), ("sim_step", "i8"), ("dt_s", "f8"),
             ("joint_names", "U32", 8), ("actuator_names", "U32", 8), ("units", "U16"),
             *[(key, "f8") for key in ("t_obs", "t_action", "t_rgb")],
             *[(key, "f8", 8) for key in ("qpos", "qvel", "action")],
             ("rgb", "u1", (180, 320, 3))]
    count = sum(i % 3 == 0 for i, _ in enumerate(synthetic_motion()))
    path = SAMPLE_PATH
    if window is not None:
        path, count = WEBCAM_PATH, 60
    temp = path.with_suffix(".partial.npy")
    rows = np.lib.format.open_memmap(temp, mode="w+", dtype=dtype, shape=(count,))
    with mujoco.Renderer(model, height=180, width=320) as renderer:
        writer = SampleWriter(model, renderer, rows, "mediapipe_plane-0" if window is not None else "synthetic-0")
        renderer.update_scene(data, camera=writer.camera)
        renderer.render()  # warm up before measuring
        if window is None:
            run_mimic(model, data, writer=writer)
        else:
            run_webcam(model, data, window, writer)
        if writer.count != count:
            raise RuntimeError("Incomplete sample stream")
    rows.flush()
    temp.replace(path)
    inspect_samples(path)


def prepare_mimic(model, data, trial=None, neutral=None):
    reset_home(model, data)
    dt = model.opt.timestep
    home = data.ctrl.copy()
    finger = model.actuator("right_finger1_ctrl").id
    left = [i for i in range(model.nu) if model.actuator(i).name.startswith("left_")]
    opening = home.copy()
    opening[finger] = grip_target(model, .65)
    if trial is None:
        data.ctrl[:] = opening
        mujoco.mj_step(model, data, nstep=round(1/dt))
    else:
        trial.begin(data)
        for _ in range(round(1/dt)):
            trial.advance(data, opening, "open")
    mujoco.mj_forward(model, data)
    ref = pick_points(data)["1"][1] if neutral is None else neutral
    approach, _, _ = solve_xyz(model, data, ref, jaws=True, top_down=True)
    if approach is None:
        raise RuntimeError("Approach IK failed")
    initial = data.ctrl.copy()
    for i in range(round(2/dt)):
        u = min(1., i*dt/1.5)
        control = initial + u*u*(3-2*u)*(approach-initial)
        if trial is None:
            data.ctrl[:] = control
            mujoco.mj_step(model, data)
        else:
            trial.advance(data, control, "approach" if neutral is None else "neutral")
    mujoco.mj_forward(model, data)
    return ref, home, finger, left


DEPTH_STEP_M = .005


class DepthKeys:
    """Viewer callback queues input. Only the simulation thread changes X."""
    def __init__(self):
        self.events = SimpleQueue()

    def __call__(self, key):
        import glfw
        if key in (glfw.KEY_UP, glfw.KEY_DOWN):
            self.events.put((time.monotonic(), 1 if key == glfw.KEY_UP else -1))

    def consume(self, now, age):
        steps = 0
        while not self.events.empty():
            timestamp, direction = self.events.get()
            if 0 <= now - timestamp <= age:
                steps += direction
        return steps


def apply_webcam(model, data, stream, cmd, arrival, depth_steps=0):
    """Commit position and grip together only after a fresh, converged solve."""
    previous = stream.target
    target = stream.update(cmd, arrival)
    if target is previous:
        return ("HOLD" if stream.holding else "ANCHOR"), None
    if depth_steps:
        from dataclasses import replace
        mapping = stream.mapping
        xyz = target.xyz_robot_m.copy()
        requested = previous.xyz_robot_m[0] + depth_steps * DEPTH_STEP_M
        xyz[0] = min(mapping["workspace_max_m"][0], max(mapping["workspace_min_m"][0], requested))
        limited = target.limited_axes + (("X",) if xyz[0] != requested else ())
        target = replace(target, xyz_robot_m=xyz, limited_axes=limited)
    control, _, _ = solve_xyz(model, data, target.xyz_robot_m, jaws=True, top_down=True)
    if control is None or time.monotonic() - cmd.t_capture > stream.max_age_s:
        stream.target = previous
        stream.holding = True
        return ("IK_FAIL" if control is None else "STALE"), None
    control[model.actuator("right_finger1_ctrl").id] = grip_target(model, target.grip)
    if depth_steps:
        # Commit the new X reference only after IK succeeds, keeping Y/Z anchored.
        mapping["gripper_reference_m"] = [xyz[0], *mapping["gripper_reference_m"][1:]]
        stream.target = target
    data.ctrl[:] = control
    return ("LIMIT" if target.limited_axes else "TRACK"), time.monotonic()


def run_webcam(model, data, window, writer=None, *, trial=None):
    import threading
    from collections import Counter, deque
    import numpy as np

    sys.path.insert(0, str(Path(sys.prefix) / "vision"))
    if __package__:
        from .webcam_input import planar_stream
        from .vision import webcam_worker
    else:
        from webcam_input import planar_stream
        from vision import webcam_worker

    neutral = trial.neutral if trial is not None else None
    ref, home, _, left = prepare_mimic(model, data, trial, neutral)
    stream = planar_stream(ref)
    depth_keys = getattr(trial, "depth_keys", None)
    if trial is not None and "motion_scale" in trial.info:
        stream.mapping["scale"] = trial.info["motion_scale"]
    latest = deque(maxlen=1)
    stop = threading.Event()
    errors = []
    status = ["WAIT"]
    worker = threading.Thread(target=webcam_worker, args=(latest, stop, errors, status), daemon=True)
    stats = Counter()
    timings, measured = [], []
    motion = []
    start = None
    tick = 0
    dt = model.opt.timestep
    next_sample = 0
    worker.start()
    try:
        while window.is_running() and not stop.is_set():
            now = time.monotonic()
            if start is None:
                if not latest:
                    window.sync()
                    time.sleep(.02)
                    continue
                start = next_render = now
            if now-start >= 60:
                break
            if trial is not None and int((now-start)/dt) <= tick:
                time.sleep(.0005)
                continue
            old = data.ctrl.copy()
            if latest:
                cmd = latest.pop()
                arrival = time.monotonic()
                record = writer is not None and tick >= next_sample
                if record:
                    mujoco.mj_forward(model, data)
                    writer.observe(data, round(data.time / dt))
                previous = stream.target
                previous_ctrl = data.ctrl.copy()
                steps = depth_keys.consume(arrival, stream.max_age_s) if depth_keys else 0
                state, applied = apply_webcam(model, data, stream, cmd, arrival, steps)
                if steps:
                    trial.info["depth_events"].append([len(trial.actions), steps, state,
                                                       float(stream.target.xyz_robot_m[0])])
                if trial is not None:
                    trial.info["hand_events"].append([len(trial.actions), float(cmd.t_capture),
                        state, bool(cmd.valid), float(stream.target.grip), *map(float, stream.target.xyz_robot_m)])
                if applied is None:
                    if stream.target is not previous or not np.array_equal(data.ctrl, previous_ctrl):
                        raise RuntimeError("Target or actuator changed during hold/reanchor")
                elif state == "TRACK":
                    hand = np.subtract(cmd.xyz_camera_m, stream.mapping["hand_reference_m"])
                    delta = np.subtract(stream.target.xyz_robot_m, stream.mapping["gripper_reference_m"])
                    motion.append([hand[0], hand[1], *delta])
                if not cmd.valid:
                    stats["invalid"] += 1
                stats[state] += 1
                if applied is not None:
                    if record:
                        writer.capture(model, data, applied)
                        next_sample = tick + math.ceil(.1 / dt)
                    timings.append((applied-arrival, applied-cmd.t_capture))
                    stats[f"grip{int(stream.target.grip)}"] += 1
            else:
                stream.update(None, now)
                if stream.holding:
                    state = "HOLD"
            goal = stream.target.xyz_robot_m
            status[0] = f"{state}  grip={stream.target.grip:g}  Y={goal[1]:.3f} Z={goal[2]:.3f}"
            if depth_keys:
                status[0] = f"{state} G{stream.target.grip:g} XYZ mm " + " ".join(f"{v*1000:.0f}" for v in goal)
            data.ctrl[left] = home[left]
            due = min(20, int((time.monotonic()-start)/dt)-tick)
            if trial is not None:
                control = data.ctrl.copy()
                data.ctrl[:] = old
                trial.marker = goal
                for _ in range(due):
                    trial.advance(data, control, "webcam")
                    tick += 1
                    if trial.score.reason() is None:
                        break
                if now >= next_render:
                    d = trial.score_data
                    actual = jaw_center(d)
                    measured.append([*actual, finger_gap_mm(model, d), np.linalg.norm(goal-actual)*1000])
                    next_render = now + .04
                if trial.score.reason() is None:
                    break
                continue
            if due > 0:
                mujoco.mj_step(model, data, nstep=due)
                tick += due
            if now >= next_render:
                mujoco.mj_forward(model, data)
                actual = jaw_center(data)
                measured.append([*actual, finger_gap_mm(model, data), np.linalg.norm(goal-actual)*1000])
                with window.lock():
                    window.user_scn.ngeom = 0
                    draw_marker(window.user_scn, actual, goal)
                # Only send state to Viewer. Ignore GUI changes to commanded actuators.
                keep = data.ctrl.copy()
                window.sync()
                data.ctrl[:] = keep
                next_render = now + .04
            if writer is not None and writer.count == len(writer.rows):
                break
            if due <= 0:
                time.sleep(.0005)
    finally:
        end = time.monotonic()
        stop.set()
        worker.join(timeout=4)
    if errors:
        raise RuntimeError("Webcam failed") from errors[0]
    if not timings or not measured:
        raise RuntimeError("No valid commands applied")
    elapsed = end-start
    received = sum(stats[k] for k in ("TRACK","LIMIT","HOLD","ANCHOR","STALE","IK_FAIL"))
    print("mediapipe_plane", dict(stats))
    if motion:
        xy = np.array(motion)*1000
        expected = np.column_stack((np.zeros(len(xy)), -xy[:, :2]*stream.mapping["scale"]))
        np.testing.assert_allclose(xy[:, 2:], expected, atol=1e-8)
        print("PASS unclipped [virtual dX dY | target dX dY dZ] mm, min/max:")
        print(np.round([xy.min(axis=0), xy.max(axis=0)], 2))
    print(f"wall={elapsed:.3f}s rx={received/elapsed:.2f}Hz physics={tick/elapsed:.1f}Hz RTF={tick*dt/elapsed:.3f}")
    print("ms [receiver, frame read] -> ctrl median/p95", np.percentile(timings,[50,95],axis=0)*1000)
    print("FK xyz(m), gap(mm) min/max", np.min(measured,0)[:4], np.max(measured,0)[:4])
    print("Sampled FK error mm median/p95", np.percentile(np.array(measured)[:,4],[50,95]))


def run_mimic(model, data, window=None, writer=None):
    """Synthetic receiver test. Physics uses fixed dt, rendering skips late frames."""
    import numpy as np

    dt = model.opt.timestep
    ref, home, finger, left = prepare_mimic(model, data)
    stream = HandInput(initial_grip=.65, max_age_s=.2, min_confidence=.7,
                       scale=.5, **hand_config(ref))
    latencies = []
    received = 0
    tick = 0
    print("synthetic | 30 Hz scheduled | receiver -> ctrl | monotonic", flush=True)
    start = next_render = time.monotonic()
    for index, (label, xyz, grip, report) in enumerate(synthetic_motion()):
        before = data.ctrl.copy()
        held = stream.target
        cmd = None
        if label != "gap":
            captured = time.monotonic() - (.25 if label == "stale" else 0.)
            cmd = HandCommand(captured, xyz, grip, xyz is not None,
                              .91 if xyz is not None else 0., "synthetic")
            received += 1
        arrival = time.monotonic()
        record = writer is not None and index % 3 == 0
        if record:
            writer.observe(data, round(data.time / dt))
        target = stream.update(cmd, arrival)
        reason = "no update"
        if target is not held:
            control, _, _ = solve_xyz(model, data, target.xyz_robot_m, jaws=True, top_down=True)
            if control is None:
                stream.target = held
                reason = "IK failed"
            else:
                control[finger] = grip_target(model, target.grip)
                data.ctrl[:] = control
                applied = time.monotonic()
                latencies.append((applied-arrival)*1000)
                reason = "applied"
        if label in ("lost", "stale", "reanchor", "gap", "unreachable"):
            np.testing.assert_array_equal(data.ctrl, before)
            if stream.target is not held or (label == "unreachable" and reason != "IK failed"):
                raise AssertionError(f"{label}: incorrect hold")
            if label in ("lost", "stale") and not stream.holding:
                raise AssertionError(f"{label}: missing hold")
        elif index and reason != "applied":
            raise RuntimeError(f"{label}: {reason}")
        np.testing.assert_array_equal(data.ctrl[left], home[left])
        if record:
            # Held commands remain active. Timestamp their explicit reapplication.
            if reason != "applied":
                data.ctrl[:] = before
                applied = time.monotonic()
            writer.capture(model, data, applied)
        goal = stream.target.xyz_robot_m
        # Schedule input on simulation time, never change dt to match the viewer.
        while tick < round((index+1)/(30*dt)):
            mujoco.mj_step(model, data)
            tick += 1
            stream.update(None, time.monotonic())
            now = time.monotonic()
            if window is not None and now >= next_render:
                if not window.is_running():
                    return
                mujoco.mj_forward(model, data)
                with window.lock():
                    window.user_scn.ngeom = 0
                    draw_marker(window.user_scn, jaw_center(data), goal)
                window.sync()
                next_render = now + 1/25
            delay = start + tick*dt - time.monotonic()
            if delay > .001:
                time.sleep(delay)
        mujoco.mj_forward(model, data)
        if report:
            measured = jaw_center(data)
            gap = finger_gap_mm(model, data)
            error = np.linalg.norm(measured-goal)*1000
            print(f"{label} {reason} target={goal.round(4)} FK={measured.round(4)} "
                  f"error={error:.2f}mm gap={gap:.2f}mm", flush=True)
            if error > 5 or (label == "close" and gap > 5) or (label == "open" and gap < 125):
                raise AssertionError(f"{label}: physical tracking failed")
    elapsed = time.monotonic()-start
    median, p95 = np.percentile(latencies, [50, 95])
    print(f"PASS synthetic received={received} applied={len(latencies)} wall={elapsed:.3f}s "
          f"rx={received/elapsed:.2f}Hz physics={tick/elapsed:.1f}Hz RTF={tick*dt/elapsed:.3f} "
          f"receiver->ctrl median={median:.3f}ms p95={p95:.3f}ms", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--record-webcam", action="store_true", help="Record 60 applied commands with MuJoCo RGB")
    modes.add_argument("--inspect-webcam", action="store_true", help="Check webcam-driven RobotSample rows")
    modes.add_argument("--record-mimic", action="store_true", help="Record synthetic samples at 10 Hz")
    modes.add_argument("--inspect-mimic", action="store_true", help="Read local RobotSample rows")
    modes.add_argument("--webcam", action="store_true", help="Live two-axis webcam control, 60 seconds")
    modes.add_argument("--mimic", action="store_true", help="View synthetic HandCommand tracking")
    modes.add_argument("--check-mimic", action="store_true", help="Check synthetic hand tracking")
    modes.add_argument("--pick", action="store_true", help="Watch scripted pick and place")
    modes.add_argument("--check-pick", action="store_true", help="Run scripted phases headless")
    modes.add_argument("--waypoints", action="store_true", help="View open top-down poses")
    modes.add_argument("--check-waypoints", action="store_true", help="Measure open top-down poses")
    modes.add_argument("--reach", action="store_true", help="View three independent tabletop IK probes")
    modes.add_argument("--check-reach", action="store_true", help="Measure tabletop IK reach")
    modes.add_argument("--check-criteria", action="store_true", help="Inspect cube pose, contacts and edge margins")
    modes.add_argument("--check-contacts", action="store_true", help="Check cube support and open gap")
    modes.add_argument("--scene", action="store_true", help="View tabletop, cube and goal")
    modes.add_argument("--check-scene", action="store_true", help="Check free fall and settling")
    modes.add_argument("--check-ik", action="store_true", help="Validate three IK cases and save CSV")
    modes.add_argument("--ik-lift", action="store_true", help="Replay the 3 cm lift in Viewer")
    modes.add_argument("--check-lift", action="store_true", help="Measure 3 cm lift without Viewer")
    modes.add_argument("--check-jacobian", action="store_true", help="Compare right site Jacobian with FK")
    modes.add_argument("--markers", action="store_true", help="Inspect synthetic FK and target markers")
    modes.add_argument("--check-markers", action="store_true", help="Test marker samples without Viewer")
    modes.add_argument("--check-axes", action="store_true", help="Check synthetic XYZ axis mapping")
    modes.add_argument("--check-references", action="store_true", help="Check hand and FK origins")
    modes.add_argument("--check-stream", action="store_true", help="Validate synthetic Vision input")
    modes.add_argument("--check-hand", action="store_true", help="Test synthetic hand input at home")
    modes.add_argument("--check-fk", action="store_true", help="Measure right gripper FK in world space")
    modes.add_argument("--check-controls", action="store_true", help="Test controls and save CSV")
    modes.add_argument("--check-grip", action="store_true", help="Test right gripper and reset")
    modes.add_argument("--keyboard", action="store_true", help="Control right J1-J7 in Viewer")
    modes.add_argument("--check-j1", action="store_true", help="Measure right J1 response from home")
    modes.add_argument("--headless", action="store_true", help="Run 100 physics steps without a window")
    modes.add_argument("--check-home", action="store_true", help="Inspect right arm and verify reset")
    args = parser.parse_args()
    tabletop = args.check_criteria or args.scene or args.check_scene or args.check_contacts or args.reach or args.check_reach
    waypoints = args.waypoints or args.check_waypoints
    pick = args.pick or args.check_pick
    if args.inspect_mimic or args.inspect_webcam:
        inspect_samples(WEBCAM_PATH if args.inspect_webcam else SAMPLE_PATH)
        return
    args.webcam = args.webcam or args.record_webcam
    mimic = args.webcam or args.mimic or args.check_mimic or args.record_mimic
    model, data = load_home(tabletop=tabletop or waypoints or pick or args.check_stream or mimic)
    if args.record_mimic:
        record_samples(model, data)
        return
    if args.check_stream:
        check_stream(model, data)
        return
    run_trial = run_mimic if mimic else run_pick
    if args.check_pick or args.check_mimic:
        run_trial(model, data)
        return
    if args.pick or args.mimic or args.webcam:
        import mujoco.viewer as viewer
        import threading
        before = set(threading.enumerate())
        with viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False) as window:
            with window.lock():
                scene_camera(window.cam)
                window.cam.distance = .92
            if args.webcam:
                # close() only requests shutdown. Let the render thread release
                # GLFW before interpreter teardown, even on camera failure.
                render_threads = set(threading.enumerate()) - before
                try:
                    if args.record_webcam:
                        record_samples(model, data, window)
                    else:
                        run_webcam(model, data, window)
                finally:
                    window.close()
                    for thread in render_threads:
                        thread.join(timeout=3)
                return
            run_trial(model, data, window)
            while window.is_running():
                window.sync()
                time.sleep(1/60)
        return
    if waypoints:
        run_reach(model, data, args.waypoints, waypoints=True)
        return
    if args.reach or args.check_reach:
        run_reach(model, data, args.reach)
        return
    if args.check_criteria:
        check_criteria(model, data)
        return
    if args.check_contacts:
        check_contacts(model, data)
        return
    if tabletop:
        run_scene(model, data, args.scene)
        return
    if args.ik_lift or args.check_lift or args.check_ik:
        run_ik(model, data, args.ik_lift, args.check_lift)
        return
    if args.check_jacobian:
        check_jacobian(model, data)
        return
    if args.markers or args.check_markers:
        home, cases = marker_cases(model, data)
        if args.markers:
            marker_viewer(model, data, home, cases)
        return
    if args.check_hand or args.check_references or args.check_axes:
        check_hand(model, data, references_only=args.check_references, axes=args.check_axes)
        return
    if args.check_fk:
        check_fk(model, data)
        return
    if args.check_controls:
        check_controls(model, data)
        return
    if args.check_grip:
        check_grip(model, data)
        return
    if args.check_j1:
        check_j1(model, data)
        return
    if args.check_home:
        check_home(model, data)
        return
    if args.headless:
        mujoco.mj_step(model, data, nstep=100)
        print(f"100 steps, simulation time={data.time:g} s")
        return

    import mujoco.viewer as viewer

    arm = ArmKeys(model) if args.keyboard else None
    if arm:
        print("Viewer | 1–7 chọn J1–J7 (mặc định J1) | = tăng 2° | - giảm 2° | O mở | C đóng | 0 reset home",
              flush=True)
    callback = arm.keys.put if arm else None
    with viewer.launch_passive(model, data, key_callback=callback) as window:
        while window.is_running():
            start = time.monotonic()
            if arm:
                arm.update(data)
            mujoco.mj_step(model, data)
            if arm:
                sync_controls(window)
            else:
                window.sync()
            time.sleep(max(0, model.opt.timestep - (time.monotonic() - start)))


if __name__ == "__main__":
    main()
