"""Inspect OpenArm LeRobot v3, one data shard and one ceiling video."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

DEFAULT = "enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot"
CAM = "observation.images.ceiling"


def inspect(repo, episode, offline):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo) or episode < 0:
        raise ValueError("Expected owner/name and nonnegative episode")
    root = Path("results/day01")
    if repo != DEFAULT:
        root = root / repo.replace("/", "--")
    sizes = {}

    def fetch(name):
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(name)
        if path.exists() and path.stat().st_size == sizes.get(name, path.stat().st_size):
            return path
        if offline:
            raise FileNotFoundError(path)
        if name == "tree.json":
            url = f"https://huggingface.co/api/datasets/{repo}/tree/main?recursive=true"
        else:
            if not 0 < sizes[name] <= 32_000_000:
                raise ValueError(f"File exceeds download limit: {name}")
            url = f"https://huggingface.co/datasets/{repo}/resolve/main/{name}"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        subprocess.run([
            "curl", "-fsSL", "--connect-timeout", "15", "--speed-limit", "1",
            "--speed-time", "30", "--max-time", "300", "--retry", "2", url, "-o", tmp,
        ], check=True)
        if name in sizes and tmp.stat().st_size != sizes[name]:
            raise ValueError(name)
        tmp.replace(path)
        return path

    sizes.update({f["path"]: f["size"] for f in json.loads(fetch("tree.json").read_text())
                  if f["type"] == "file"})
    info = json.loads(fetch("meta/info.json").read_text())
    if info["codebase_version"] != "v3.0" or episode >= info["total_episodes"]:
        raise ValueError("Expected v3.0 and an existing episode")
    print(repo, episode, info["codebase_version"], info["fps"], "fps")
    for key, feature in info["features"].items():
        print(key, feature["dtype"], feature["shape"], feature.get("names"))
    print(pq.read_table(fetch("meta/tasks.parquet")).to_pylist())
    for name in sorted(sizes):
        if name.startswith("meta/episodes/") and name.endswith(".parquet"):
            rows = pq.read_table(fetch(name), filters=[("episode_index", "=", episode)])
            if len(rows):
                meta = rows.slice(0, 1).to_pylist()[0]
                break
    else:
        raise ValueError("Missing episode metadata")

    def shard(prefix, pattern):
        return fetch(pattern.format(chunk_index=meta[prefix + "/chunk_index"],
                                    file_index=meta[prefix + "/file_index"], video_key=CAM))

    data = pq.read_table(shard("data", info["data_path"]),
                         filters=[("episode_index", "=", episode)])
    n = len(data)
    t = np.array(data["timestamp"])
    if (not n or n != meta["length"] or not np.array_equal(data["frame_index"], np.arange(n))
            or not np.array_equal(data["index"], np.arange(meta["dataset_from_index"],
                                                           meta["dataset_to_index"]))
            or not np.isfinite(t).all() or not (np.diff(t) > 0).all()):
        raise ValueError("Invalid length, indices or timestamps")
    for key in ("observation.state", "action"):
        x = np.array(data[key].to_pylist())
        if x.shape != (n, 16) or not np.isfinite(x).all():
            raise ValueError(key)
    print(n, "frames", meta["tasks"])
    picks = [0, n // 2, n - 1]
    for i in picks:
        print(data.slice(i, 1).to_pylist()[0])
    prefix = "videos/" + CAM
    video = shard(prefix, info["video_path"])
    for i in picks:
        seconds = meta[prefix + "/from_timestamp"] + t[i]
        out = root / f"episode-{episode}-frame-{i}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(seconds),
                        "-i", video, "-frames:v", "1", "-abort_on", "empty_output", out],
                       check=True)
        print(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo_id", dest="repo", default=DEFAULT)
    parser.add_argument("--episode", type=int, default=0)
    parser.add_argument("--offline", action="store_true")
    inspect(**vars(parser.parse_args()))
