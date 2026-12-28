"""In-process messages. All timestamps are seconds on the same monotonic clock."""
from dataclasses import dataclass
from math import isfinite

import numpy as np

if __package__:
    from .retargeting import finite_array, retarget
else:
    from retargeting import finite_array, retarget


@dataclass(frozen=True)
class HandCommand:
    t_capture: float
    xyz_camera_m: tuple[float, float, float] | None
    grip: float | None
    valid: bool
    confidence: float
    tracker: str


@dataclass(frozen=True)
class RobotSample:
    episode_id: str
    sim_step: int
    t_obs: float
    t_action: float
    t_rgb: float
    qpos: np.ndarray
    qvel: np.ndarray
    action: np.ndarray
    rgb: np.ndarray

    def __post_init__(self):
        if not self.episode_id or type(self.sim_step) is not int or self.sim_step < 0:
            raise ValueError("Invalid episode or step")
        if not all(map(isfinite, (self.t_obs, self.t_action, self.t_rgb))):
            raise ValueError("Invalid timestamp")
        if self.t_obs > self.t_action:
            raise ValueError("Observation must precede action")
        for name in ("qpos", "qvel", "action"):
            vector = finite_array(getattr(self, name), (8,), name).copy()
            vector.setflags(write=False)
            object.__setattr__(self, name, vector)
        if self.rgb.dtype != np.uint8 or self.rgb.ndim != 3 or self.rgb.shape[2] != 3 or not self.rgb.size:
            raise ValueError("Expected nonempty HWC uint8 RGB")
        image = self.rgb.copy()
        image.setflags(write=False)
        object.__setattr__(self, "rgb", image)


class HandInput:
    """One stream per episode. Poll with None on ticks without a new frame."""

    def __init__(self, *, initial_grip, max_age_s, min_confidence, **mapping):
        if not isfinite(max_age_s) or max_age_s <= 0 or not 0 <= min_confidence <= 1:
            raise ValueError("Invalid tracking thresholds")
        self.max_age_s = max_age_s
        self.min_confidence = min_confidence
        self.mapping = mapping
        self.target = retarget(mapping["hand_reference_m"], initial_grip, **mapping)
        self.last_time = None
        self.tracker = None
        self.holding = True

    def update(self, command: HandCommand | None, now_s: float):
        if not isfinite(now_s):
            raise ValueError("Invalid clock")
        if self.last_time is not None and now_s - self.last_time > self.max_age_s:
            self.holding = True
        if command is None:
            return self.target
        timestamp = command.t_capture
        if not isfinite(timestamp) or timestamp > now_s:
            self.holding = True
            return self.target
        if self.last_time is not None and timestamp <= self.last_time:
            return self.target
        self.last_time = timestamp
        if (now_s - timestamp > self.max_age_s or command.valid is not True
                or not self.min_confidence <= command.confidence <= 1
                or not command.tracker or command.xyz_camera_m is None or command.grip is None):
            self.holding = True
            return self.target
        try:
            hand = finite_array(command.xyz_camera_m, (3,), "xyz_camera_m")
            grip = float(finite_array(command.grip, (), "grip"))
            if not 0 <= grip <= 1:
                raise ValueError("Invalid grip")
        except (TypeError, ValueError):
            self.holding = True
            return self.target
        if self.holding or command.tracker != self.tracker:
            self.mapping.update(hand_reference_m=hand, gripper_reference_m=self.target.xyz_robot_m)
            self.tracker = command.tracker
            self.holding = False
        else:
            self.target = retarget(hand, grip, **self.mapping)
        return self.target
