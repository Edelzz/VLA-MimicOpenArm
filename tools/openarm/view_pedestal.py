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
    from .interfaces import HandCommand, HandInput
    from .retargeting import synthetic_config
else:
    from interfaces import HandCommand, HandInput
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


def solve_xyz(model, data, target, *, jaws=False, max_steps=100, tolerance=0.0005, damping=0.02):
    """Position-only DLS in world metres. Never change the live simulation."""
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
    for step in range(max_steps + 1):
        mujoco.mj_forward(model, trial)
        point = jaw_center(trial) if jaws else trial.site_xpos[site]
        error = target - point
        distance = np.linalg.norm(error)
        if distance <= tolerance:
            command = data.ctrl.copy()
            command[ids] = trial.qpos[q]
            return command, step, distance
        if step == max_steps or not np.isfinite(distance):
            break
        if jaws:
            # Finger angles are fixed during IK, so the midpoint is rigid in the hand frame.
            mujoco.mj_jac(model, trial, full, None, point, model.site_bodyid[site])
        else:
            mujoco.mj_jacSite(model, trial, full, None, site)
        jac = full[:, dofs]
        dq = jac.T @ np.linalg.solve(jac @ jac.T + damping**2 * np.eye(3), error)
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


def run_reach(model, data, show):
    """Independent open-jaw reach probes, with no grasp or transport."""
    import numpy as np

    targets = {
        "1": ("above_cube", np.array([*CUBE_START[:2], TABLE_Z + .13])),
        "2": ("at_cube", np.array([*CUBE_START[:2], TABLE_Z + .05])),
        "3": ("above_goal", np.array([*GOAL[:2], TABLE_Z + .13])),
    }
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
        command, steps, residual = solve_xyz(model, data, target, jaws=True)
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
        # Keep the initial finger-to-finger contact separate from scene contacts.
        return [name, *target, steps, residual*1000, *center, error, *axis, tilt, gap,
                int(any("table" in pair for pair in hits)),
                int(any("cube" in pair for pair in hits))]

    if not show:
        rows = [probe(key) for key in targets]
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
    print("1 above cube | 2 at cube | 3 above goal | 0 reset", flush=True)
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
                elif ord("1") <= key <= ord("3"):
                    probe(chr(key), window)
            else:
                sync_controls(window)
                time.sleep(1/60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--reach", action="store_true", help="View three independent tabletop IK probes")
    modes.add_argument("--check-reach", action="store_true", help="Measure tabletop IK reach")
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
    modes.add_argument("--check-hand", action="store_true", help="Test synthetic hand input at home")
    modes.add_argument("--check-fk", action="store_true", help="Measure right gripper FK in world space")
    modes.add_argument("--check-controls", action="store_true", help="Test controls and save CSV")
    modes.add_argument("--check-grip", action="store_true", help="Test right gripper and reset")
    modes.add_argument("--keyboard", action="store_true", help="Control right J1-J7 in Viewer")
    modes.add_argument("--check-j1", action="store_true", help="Measure right J1 response from home")
    modes.add_argument("--headless", action="store_true", help="Run 100 physics steps without a window")
    modes.add_argument("--check-home", action="store_true", help="Inspect right arm and verify reset")
    args = parser.parse_args()
    tabletop = args.scene or args.check_scene or args.check_contacts or args.reach or args.check_reach
    model, data = load_home(tabletop=tabletop)
    if args.reach or args.check_reach:
        run_reach(model, data, args.reach)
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
