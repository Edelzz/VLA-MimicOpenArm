"""Verify OpenArm Cell episode 0 with LeRobot and the local Day 01 cache."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow.parquet as pq
from PIL import Image

from day01 import CAM, DEFAULT

CACHE = Path("results/day01").resolve()


def check(root):
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    info = json.loads((CACHE / "meta/info.json").read_text())
    features = info["features"]
    cameras = [k for k, v in features.items() if v["dtype"] == "video"]
    print(DEFAULT, info["codebase_version"], info["total_episodes"], "episodes,",
          info["total_frames"], "frames,", info["fps"], "fps")
    print("Source cameras:", cameras)
    if CAM not in cameras or info["codebase_version"] != "v3.0":
        raise ValueError("Expected LeRobot v3.0 with a ceiling camera")

    # The SDK requires every listed camera. Filter only the temporary info.json.
    for key in cameras:
        if key != CAM:
            del features[key]
    (root / "meta").mkdir()
    (root / "meta/info.json").write_text(json.dumps(info))
    for name in ("meta/tasks.parquet", "meta/episodes", "data", f"videos/{CAM}"):
        dest = root / name
        dest.parent.mkdir(exist_ok=True)
        dest.symlink_to((CACHE / name).resolve(strict=True))

    episode = LeRobotDataset(DEFAULT, root=root, episodes=[0], video_backend="torchcodec")
    table = pq.read_table(CACHE / "data", filters=[("episode_index", "=", 0)])
    if not len(table) or len(episode) != len(table):
        raise ValueError(f"Frame count mismatch: SDK={len(episode)}, Parquet={len(table)}")
    tasks = {row["task_index"]: row["task"]
             for row in pq.read_table(CACHE / "meta/tasks.parquet").to_pylist()}
    h, w, c = features[CAM]["shape"]
    max_dt = 0.0
    for i, row in enumerate(table.to_pylist()):
        sample = episode[i]
        for key in ("index", "episode_index", "frame_index", "task_index"):
            if sample[key].item() != row[key]:
                raise ValueError(f"Frame {i}: {key} mismatch")
        if sample["task"] != tasks[row["task_index"]]:
            raise ValueError(f"Frame {i}: task mismatch")
        dt = abs(sample["timestamp"].item() - row["timestamp"])
        if not dt <= 1e-6:
            raise ValueError(f"Frame {i}: timestamp mismatch ({dt} s)")
        max_dt = max(max_dt, dt)
        for key in ("observation.state", "action"):
            vector = sample[key].numpy()
            if vector.shape != (16,) or not np.isfinite(vector).all():
                raise ValueError(f"Frame {i}: invalid {key}")
            np.testing.assert_array_equal(vector, row[key], err_msg=f"Frame {i}: {key}")
        image = sample[CAM]
        if tuple(image.shape) != (c, h, w):
            raise ValueError(f"Frame {i}: unexpected camera shape {image.shape}")
        if i in (0, len(table) // 2, len(table) - 1):
            # Compare a few independently decoded FFmpeg snapshots in 8-bit RGB.
            with Image.open(CACHE / f"episode-0-frame-{i}.png") as reference:
                rgb = np.asarray(reference.convert("RGB"))
            decoded = image.permute(1, 2, 0).numpy() * 255
            mae = np.abs(decoded - rgb).mean()
            if not mae <= 1.0:
                raise ValueError(f"Frame {i}: RGB mean absolute error {mae}")
            print(f"Frame {i}: {row['timestamp']:.6f} s, {sample['task']}",
                  CAM, tuple(image.shape), image.dtype, "state/action", vector.dtype,
                  "timestamp", sample["timestamp"].dtype, f"RGB MAE={mae:.5f}")
    print(f"PASS: {len(table)} frames, exact vectors and indices, max |dt|={max_dt:.3g} s")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        # Configure the SDK before importing it. Keep generated Arrow files temporary.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["HF_DATASETS_OFFLINE"] = "1"
        os.environ["HF_DATASETS_CACHE"] = str(Path(directory) / "cache")
        check(Path(directory))
