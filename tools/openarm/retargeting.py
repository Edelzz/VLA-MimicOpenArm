"""Relative hand motion in metres to a bounded gripper target in robot space."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Target:
    xyz_robot_m: np.ndarray
    grip: float
    limited_axes: tuple[str, ...]


def finite_array(value, shape, name):
    array = np.asarray(value, dtype=float)
    if array.shape != shape or not np.isfinite(array).all():
        raise ValueError(f"{name}: expected finite values with shape {shape}")
    return array


def retarget(xyz_camera_m, grip, *, hand_reference_m, gripper_reference_m,
             rotation, scale, workspace_min_m, workspace_max_m):
    """Map one valid hand sample. Grip is normalized from closed (0) to open (1)."""
    hand = finite_array(xyz_camera_m, (3,), "xyz_camera_m")
    origin = finite_array(hand_reference_m, (3,), "hand_reference_m")
    home = finite_array(gripper_reference_m, (3,), "gripper_reference_m")
    lower = finite_array(workspace_min_m, (3,), "workspace_min_m")
    upper = finite_array(workspace_max_m, (3,), "workspace_max_m")
    if np.any(lower >= upper) or np.any((home < lower) | (home > upper)):
        raise ValueError("Expected ordered workspace bounds containing the gripper reference")

    matrix = finite_array(rotation, (3, 3), "rotation")
    if not (np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-6, rtol=0)
            and np.isclose(np.linalg.det(matrix), 1.0, atol=1e-6, rtol=0)):
        raise ValueError("Expected a proper rotation from camera to robot")
    scale = float(finite_array(scale, (), "scale"))
    grip = float(finite_array(grip, (), "grip"))
    if scale <= 0 or not 0 <= grip <= 1:
        raise ValueError("Expected positive scale and grip in [0, 1]")

    displacement = matrix @ (hand - origin)
    requested = home + scale * displacement
    bounded = np.clip(requested, lower, upper)
    limited = tuple(axis for axis, changed in zip("XYZ", requested != bounded) if changed)
    return Target(bounded, grip, limited)


def synthetic_config():
    # Illustrative values only. Replace with calibration and verified robot bounds.
    return dict(
        hand_reference_m=[0, 0, 0.50],
        gripper_reference_m=[0.40, 0, 0.30],
        rotation=[[0, 0, 1], [-1, 0, 0], [0, -1, 0]],
        workspace_min_m=[0.20, -0.25, 0.10],
        workspace_max_m=[0.60, 0.25, 0.50],
    )


def synthetic_demo():
    config = synthetic_config()
    samples = [
        ([0, 0, 0.50], 1.0),
        ([0.04, -0.02, 0.54], 0.8),
        ([0.04, -0.02, 0.54], 0.0),
        ([0, 0, 1.00], 0.0),
    ]
    print("SYNTHETIC | camera XYZ (m) -> robot XYZ (m) | grip | limited axes")
    for scale in (0.5, 1.0):
        print(f"scale = {scale}")
        for xyz, grip in samples:
            target = retarget(xyz, grip, scale=scale, **config)
            print(xyz, "->", target.xyz_robot_m.round(5), target.grip, target.limited_axes)


if __name__ == "__main__":
    synthetic_demo()
