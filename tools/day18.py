"""Offline verification and LeRobot export for the ten Day 16 webcam trials."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

if __package__:
    from .openarm import convert_episode as converter
else:
    from openarm import convert_episode as converter

RESULTS = Path(__file__).resolve().parents[1] / "results"
OUT = RESULTS / "day18"
SOURCE = RESULTS / "day16/scale07/official"
REPO = "local/openarm-webcam-scale07"


def read(path):
    return json.loads(path.read_text())


def check(folder, rerun):
    log = OUT / "logs" / (folder.name + ".log")
    if rerun:
        with log.open("w") as f:
            subprocess.run([sys.executable, "-u", str(Path(__file__).parent / "openarm/replay_episode.py"),
                            str(folder)], stdout=f, stderr=subprocess.STDOUT, check=True)
    trace = log.read_text()
    if "PASS openarm-dataset-validate" not in trace or "PASS reset:" not in trace:
        raise ValueError("Validation or reset did not pass")
    info = read(folder / "0.json")
    replay = read(RESULTS / "day14" / folder.name / "replay.json")
    if not (f"Saved {RESULTS / 'day14' / folder.name}" in trace
            and replay["trial_id"] == info["trial_id"] == folder.name
            and replay["episode_id"] == info["episode_id"] == "0"
            and info["official"] and not info["pilot"] and info["motion_scale"] == .7
            and info["success"] and replay["original_success"] and replay["replay_success"]
            and replay["steps"] == info["final_step"]
            and replay["original_score"] == replay["replay_score"] == info["score"]
            and replay["cube_error_mm"] == replay["lift_error_mm"] == 0
            and replay["qpos_match"] and replay["qvel_match"]):
        raise ValueError("Source or replay mismatch")
    return info, replay


def export(rerun):
    entries = []
    for folder in sorted(SOURCE.glob("trial-s07-*")):
        row = dict(trial_id=folder.name, episode_id="0", validator=False, replay=False,
                   converted=False, readback=False)
        entries.append(row)
        try:
            row["source_success"] = read(folder / "attempt.json")["success"]
            info, replay = check(folder, rerun)
            row.update(validator=True, replay=True, source_success=info["success"],
                       seed=info["scene_seed"], lift_mm=info["score"]["max_lift_mm"],
                       lift_error_mm=replay["lift_error_mm"], cube_error_mm=replay["cube_error_mm"],
                       final_cube_m=info["final_cube_xyz"])
            dest = OUT / "parts" / folder.name
            converter.convert(folder, dest / "lerobot")
            row.update(converted=True, frames=read(dest / "conversion.json")["frames"])
        except Exception as exc:
            log = OUT / "logs" / (folder.name + ".log")
            row["validator"] = log.exists() and "PASS openarm-dataset-validate" in log.read_text()
            row["error"] = repr(exc)
            print("FAILED", folder.name, repr(exc), flush=True)
        (OUT / "checks.json").write_text(json.dumps(entries, indent=2))
    if len(entries) != 10 or not all(e["converted"] for e in entries):
        raise RuntimeError("Incomplete batch, see checks.json")
    return entries


def verify(root, entries):
    import pyarrow.parquet as pq
    from PIL import Image
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    ds = LeRobotDataset(REPO, root=root, download_videos=False, return_uint8=True)
    if (ds.num_episodes != len(entries) or ds.fps != 10 or ds.meta.info.codebase_version != "v3.0"
            or len(ds) != sum(e["frames"] for e in entries)):
        raise ValueError("Unexpected aggregate metadata")
    for name in converter.KEYS:
        if list(ds.meta.features[name]["names"]) != converter.CHANNELS:
            raise ValueError(f"Unexpected channel order: {name}")
    offset = 0
    for index, entry in enumerate(entries):
        folder = SOURCE / entry["trial_id"]
        info = read(folder / "0.json")
        base = folder / "dataset/episodes" / entry["episode_id"]
        obs, act = [pq.read_table(base / kind / "arms/right/state.parquet") for kind in ("obs", "action")]
        values = [np.asarray(tbl[col].to_pylist(), dtype=np.float32)
                  for tbl, col in [(obs, "qpos"), (obs, "qvel"), (act, "qpos")]]
        images = sorted((base / "cameras/scene").glob("*.jpeg"))
        with np.load(folder / "0.npz", allow_pickle=False) as log:
            steps = log["rgb_step"]
        if not (len(images) == len(steps) == entry["frames"]+1 and steps[-1] == len(act) == len(obs)-1):
            raise ValueError(f"Unexpected terminal step in {folder}")
        for i, step in enumerate(steps[:-1]):
            row = ds[offset+i]
            if (row["episode_index"].item() != index or row["frame_index"].item() != i
                    or row["index"].item() != offset+i or row["sim_step"].item() != step
                    or row["timestamp"].item() != float(np.float32(step*info["dt_s"]))
                    or row["task"] != info["prompt"]):
                raise ValueError(f"Timeline or task mismatch in {folder}, frame {i}")
            for name, array in zip(converter.KEYS, values, strict=True):
                np.testing.assert_array_equal(row[name].numpy(), array[step])
            rgb = row[converter.CAM].numpy().transpose(1, 2, 0)
            if np.issubdtype(rgb.dtype, np.floating):
                rgb = np.rint(rgb*255).astype(np.uint8)
            with Image.open(images[i]) as original:
                np.testing.assert_array_equal(rgb, np.asarray(original.convert("RGB")))
        entry.update(lerobot_episode_index=index, first_index=offset, readback=True)
        offset += entry["frames"]
        print("PASS readback", index, folder.name, entry["frames"], flush=True)
    print("Verified", ds.num_episodes, "episodes", len(ds), "frames at", ds.fps, "FPS")


def merge(entries):
    from lerobot.datasets.aggregate import aggregate_datasets

    dest = OUT / "lerobot"
    if dest.exists():
        verify(dest, entries)
    else:
        with TemporaryDirectory(dir=OUT) as tmp:
            staging = Path(tmp)/"lerobot"
            aggregate_datasets(repo_ids=["local/"+e["trial_id"] for e in entries],
                               roots=[OUT/"parts"/e["trial_id"]/"lerobot" for e in entries],
                               aggr_repo_id=REPO, aggr_root=staging, concatenate_data=False)
            verify(staging, entries)
            staging.rename(dest)
    (OUT/"checks.json").write_text(json.dumps(entries, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--readback", action="store_true", help="Recheck all frames in the merged dataset")
    mode.add_argument("--merge", action="store_true", help="Resume after individual exports passed")
    mode.add_argument("--replay", action="store_true", help="Regenerate replay logs before export")
    args = parser.parse_args()
    (OUT / "logs").mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as cache:
        os.environ.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", HF_DATASETS_CACHE=cache)
        if args.readback or args.merge:
            entries = read(OUT / "checks.json")
            if (len(entries) != 10 or not all(e["converted"] and e["validator"] and e["replay"]
                                            for e in entries)):
                raise RuntimeError("Ten verified exports are required")
            if args.readback:
                verify(OUT / "lerobot", entries)
            else:
                merge(entries)
        else:
            merge(export(args.replay))


if __name__ == "__main__":
    main()
