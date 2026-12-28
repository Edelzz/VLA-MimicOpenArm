"""Analyze the cached OpenArm Cell episode 0 without downloading video."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("results/day01")
RIGHT = [f"right_joint{i}.pos" for i in range(1, 8)] + ["right_gripper.pos"]
KEYS = ("observation.state", "action")


def summarize(state, action, names):
    """All differences are same-frame differences in source units."""
    if state.shape != action.shape or state.shape != (len(state), len(names)) or not len(state):
        raise ValueError("Expected matching nonempty frame-by-channel matrices")
    if not np.isfinite(state).all() or not np.isfinite(action).all():
        raise ValueError("Non-finite state or action")
    gap = np.abs(action - state)
    return pd.DataFrame({
        "state_min": state.min(axis=0), "state_max": state.max(axis=0),
        "state_span": np.ptp(state, axis=0),
        "action_min": action.min(axis=0), "action_max": action.max(axis=0),
        "mae": gap.mean(axis=0), "p95_abs_gap": np.percentile(gap, 95, axis=0),
        "max_abs_gap": gap.max(axis=0), "peak_frame": gap.argmax(axis=0),
    }, index=pd.Index(names, name="channel"))


def load_episode():
    info = json.loads((ROOT / "meta/info.json").read_text())
    features = info["features"]
    names = features[KEYS[0]]["names"]
    if not names or len(set(names)) != 16 or len(names) != 16 or names != features[KEYS[1]]["names"]:
        raise ValueError("Expected identical labels for all 16 state/action channels")
    episode = [("episode_index", "=", 0)]
    meta = pq.read_table(ROOT / "meta/episodes", filters=episode).to_pylist()[0]
    data = pq.read_table(ROOT / "data", filters=episode)
    t = np.asarray(data["timestamp"])
    if (len(t) < 2 or len(t) != meta["length"] or not np.isfinite(t).all()
            or not np.all(np.diff(t) > 0)
            or not np.array_equal(data["frame_index"], np.arange(len(t)))):
        raise ValueError("Invalid episode length, frame order or timestamps")
    tasks = {r["task_index"]: r["task"] for r in pq.read_table(ROOT / "meta/tasks.parquet").to_pylist()}
    task_ids = np.unique(data["task_index"])
    state, action = (np.asarray(data[k].to_pylist(), dtype=np.float64) for k in KEYS)
    return info, meta, t, {int(k): tasks[k] for k in task_ids}, names, state, action


def main():
    info, _, t, tasks, names, state, action = load_episode()
    stats = summarize(state, action, names)
    right = RIGHT
    print(f"Episode 0 | {len(t)} frames | {info['fps']} fps | {t[-1]-t[0]:.6f} s")
    print("Tasks:", tasks)
    print(f"Median frame interval: {np.median(np.diff(t))*1000:.6f} ms")
    print(stats.loc[right].round(5).to_string())

    g = names.index(right[-1])
    # Signed changes identify transitions without assuming a physical opening direction.
    steps = np.diff(action[:, g])
    events = [0, steps.argmax()+1, len(t)//2, steps.argmin()+1,
              np.abs(action[:, g]-state[:, g]).argmax(), len(t)-1]
    print("frame  seconds   gripper_state  gripper_action  action_step")
    for i in sorted(set(events)):
        change = f"{steps[i-1]:+.6f}" if i else "—"
        print(f"{i:5}  {t[i]:7.4f}   {state[i,g]:13.6f}  {action[i,g]:14.6f}  {change}")
    out = ROOT / "episode-0-stats.csv"
    stats.to_csv(out)
    print(out)


if __name__ == "__main__":
    main()
