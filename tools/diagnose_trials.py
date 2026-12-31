"""Day 17: audit logged hand events and optionally trace contacts during action replay."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

if __package__:
    from .openarm import replay_episode as replay
else:
    from openarm import replay_episode as replay

ROOT = Path(__file__).resolve().parents[1] / "results"
OUT = ROOT / "day17"


class Trace(replay.PickScore):
    def __init__(self, dt):
        super().__init__(dt)
        self.rows = []

    def observe(self, model, data, step):
        super().observe(model, data, step)
        if step % 10 == 0 or step == self.release_step or step == self.end:
            _, fingers = replay.sim.cube_contacts(model, data)
            self.rows.append([step, len(fingers), *replay.sim.box_clearances(model, data),
                              *data.body("cube").xpos, *replay.sim.jaw_center(data)])


def trace(folder, info):
    # Use the existing validator, actuator schedule and scorer. Only add observations.
    observer = Trace(info["dt_s"])
    observer.end = info["final_step"]
    with patch.object(replay, "PickScore", return_value=observer):
        replay.replay(folder)
    report = json.loads((ROOT / "day14" / folder.name / "replay.json").read_text())
    if not (report["original_score"] == report["replay_score"] == info["score"]
            and report["qpos_match"] and report["qvel_match"]
            and report["cube_error_mm"] == report["lift_error_mm"] == 0):
        raise ValueError(f"Replay mismatch in {folder.name}")
    OUT.mkdir(exist_ok=True)
    np.save(OUT / (folder.name + ".npy"), observer.rows)


def inventory():
    """Read-only reconciliation. Missing files do not erase an official attempt."""
    from collections import Counter
    import pyarrow.parquet as pq
    import yaml

    issues = []
    for sub in ("official", "scale07/official"):
        counts = Counter()
        for folder in sorted((ROOT / "day16" / sub).glob("trial-*")):
            try:
                entry = json.loads((folder / "attempt.json").read_text())
                if not entry["official"]:
                    continue
                counts["attempts"] += 1
                counts["success"] += entry["success"] is True
                eid = str(entry["episode_id"])
                info = json.loads((folder / f"{eid}.json").read_text())
                dataset = folder / "dataset"
                episode, = yaml.safe_load((dataset / "metadata.yaml").read_text())["episodes"]
                path = dataset / "episodes" / eid
                if not (entry["trial_id"] == info["trial_id"] == folder.name
                        and episode["id"] == info["episode_id"] == eid
                        and entry["scene_seed"] == info["scene_seed"]
                        and entry["success"] == info["success"] == episode["success"]
                        and entry["status"] == "saved" and info["official"] and not info["pilot"]
                        and entry["method"] == info["method"]):
                    raise ValueError("Inconsistent journal or episode metadata")
                obs, act = (pq.read_metadata(path / kind / "arms/right/state.parquet").num_rows
                            for kind in ("obs", "action"))
                rgb = sum(f.stat().st_size > 0 for f in (path / "cameras/scene").glob("*.jpeg"))
                with np.load(folder / f"{eid}.npz", allow_pickle=False) as log:
                    if not (act == info["final_step"] == len(log["ctrl64"]) == obs-1
                            and rgb == info["images"] == len(log["rgb_step"]) > 0):
                        raise ValueError("Inconsistent state, action or image counts")
                events = info["hand_events"]
                xs = [e[5] for e in events]
                print(folder.name, eid, info["method"], info.get("input_mode", "unmarked"),
                      "key events", len(info.get("depth_events", [])), "X range", min(xs), max(xs),
                      "success", info["success"], "obs/action/rgb", obs, act, rgb)
                counts.update(saved=1, obs=obs, action=act, rgb=rgb, hand_events=len(events))
            except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
                issues.append(f"{folder.name}: {exc}")
        print(sub, dict(counts))
    if issues:
        raise SystemExit("\n".join(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, help="Validate, replay and trace one trial folder")
    parser.add_argument("--inventory", action="store_true", help="Compare official journals to files on disk")
    args = parser.parse_args()
    if args.inventory:
        inventory()
        return
    if args.replay:
        trace(args.replay, json.loads((args.replay / "0.json").read_text()))
        return
    for sub in ("official", "scale07/official"):
        totals = np.zeros(4, dtype=int)
        for folder in sorted((ROOT / "day16" / sub).glob("trial-*")):
            info = json.loads((folder / "0.json").read_text())
            if not info["official"] or info["pilot"]:
                continue
            events = info["hand_events"]
            count = np.array([len(events), sum(not e[3] for e in events),
                              sum(e[2]=="LIMIT" for e in events), sum(e[2]=="IK_FAIL" for e in events)])
            totals += count
            print(folder.name, info["failure_reason"] or "PASS", "events/invalid/limit/IK", count)
            path = OUT / (folder.name + ".npy")
            if path.exists():
                rows = np.load(path, allow_pickle=False)
                if rows[-1, 0] != info["final_step"]:
                    raise ValueError(f"Trace length mismatch in {folder.name}")
                # Columns: step, finger count, bottom, margin, cube XYZ, jaw XYZ (metres).
                release = info["score"]["release_step"]
                if release is not None:
                    row = rows[rows[:, 0] == release][0]
                    print("  release Y error (mm)", round(1000*(row[5]-info["goal_xyz"][1]), 2))
                changes = np.flatnonzero(np.diff(rows[:, 1] > 0))+1
                print("  contact toggles (sampled steps)", rows[changes, 0].astype(int),
                      "final fingers", int(rows[-1, 1]))
        print(sub, "total", totals)


if __name__ == "__main__":
    main()
