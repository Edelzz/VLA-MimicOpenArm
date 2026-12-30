"""Convert a right-only scripted trial locally and verify every LeRobot v3 frame."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

CAM = "observation.images.scene"
KEYS = ("observation.state", "observation.velocity", "action")
CHANNELS = [f"joint{i}" for i in range(1,8)] + ["gripper"]
REPO = "local/openarm-pedestal-right"


def convert(folder, output):
    import openarm_dataset
    from PIL import Image, ImageDraw, ImageFont
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    if __package__:
        from .record_episode import validate_episode
    else:
        from record_episode import validate_episode

    info, q, v, _, _ = validate_episode(folder)
    dataset = openarm_dataset.Dataset(folder/"dataset")
    episode, = dataset.meta.episodes
    action = dataset.load_action(episode)["arms/right/qpos"].values
    images = list(dataset.load_camera("scene",episode).frames())
    with np.load(folder/"0.npz", allow_pickle=False) as log:
        steps = log["rgb_step"][:-1]
    period = info["dt_s"] * info["camera"]["stride"]
    fps = round(1/period)
    if not np.isclose(fps*period,1) or not len(steps):
        raise ValueError("Expected a nonempty uniform integer-FPS stream")
    arrays = dict(zip(KEYS,(q,v,action),strict=True))
    features = {k: dict(dtype="float32",shape=(8,),names=CHANNELS) for k in KEYS}
    features[CAM] = dict(dtype="image",shape=(180,320,3),names=["height","width","channels"])
    features["sim_step"] = dict(dtype="int64",shape=(1,),names=["step"])
    if not output.exists():
        output.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            staging = Path(temp)/"lerobot"
            writer = LeRobotDataset.create(REPO,fps,root=staging,robot_type="openarm_pedestal_right",
                                            features=features,use_videos=False)
            try:
                for i,k in enumerate(steps):
                    frame = {name:values[k].copy() for name,values in arrays.items()}
                    frame.update({CAM:images[i].load(),"task":info["prompt"],"sim_step":np.array([k])})
                    writer.add_frame(frame)
                writer.save_episode(parallel_encoding=False)
            finally:
                writer.finalize()
            staging.rename(output)

    ds = LeRobotDataset(REPO,root=output,download_videos=False,return_uint8=True)
    meta = ds.meta.info
    if (meta.codebase_version != "v3.0" or ds.num_episodes != 1
            or ds.fps != fps or len(ds) != len(steps)):
        raise ValueError("Unexpected LeRobot version, count or FPS")
    for name, expected in features.items():
        field = meta.features[name]
        if (tuple(field["shape"]) != expected["shape"] or field["names"] != expected["names"]
                or field["dtype"] != expected["dtype"]):
            raise ValueError(f"Feature mismatch: {name}")
    print(meta.codebase_version, ds.num_episodes, "episode,", len(ds), "frames,", ds.fps, "FPS")
    print(CHANNELS, info["prompt"])
    checks = []
    preview = Image.new("RGB", (1000, 488), "#122536")
    draw = ImageDraw.Draw(preview)
    font = ImageFont.truetype("DejaVuSans.ttf", 15)
    draw.text((10,8), "OpenArm Dataset    /    Ảnh gốc từ MuJoCo", font=font, fill="#76efde")
    draw.text((10,225), "LeRobot v3.0    /    Ảnh đọc lại qua SDK", font=font, fill="#76efde")
    for i,k in enumerate(steps):
        row = ds[i]
        # Compare at the storage precision of LeRobot timestamps, including after 32 s.
        expected_time = float(np.float32(k * info["dt_s"]))
        if (row["task"] != info["prompt"] or int(row["sim_step"].item()) != k
                or row["frame_index"].item() != i or row["episode_index"].item() != 0
                or row["timestamp"].item() != expected_time):
            raise ValueError(f"Task or timeline mismatch at frame {i}")
        for name, values in arrays.items():
            np.testing.assert_array_equal(row[name].numpy(),values[k])
        rgb = row[CAM].numpy().transpose(1,2,0)
        # Embedded images can be returned as float CHW in [0,1] even with return_uint8.
        if np.issubdtype(rgb.dtype, np.floating):
            if not (0 <= rgb.min() and rgb.max() <= 1):
                raise ValueError(f"Invalid RGB range at {i}")
            rgb = np.rint(rgb*255).astype(np.uint8)
        original = images[i].load()
        np.testing.assert_array_equal(rgb,original)
        if i in (0,len(steps)//2,len(steps)-1):
            check = dict(frame=i,step=int(k),time_s=round(row["timestamp"].item(),6),
                         grip_rad=float(q[k,-1]),ctrl_rad=float(action[k,-1]))
            x = 10 + 330*len(checks)
            preview.paste(Image.fromarray(original), (x,34))
            preview.paste(Image.fromarray(rgb), (x,251))
            draw.text((x,439), f"Frame {i}   •   step {k}   •   {k*info['dt_s']:.1f} s", font=font)
            draw.text((x,462), f"Kẹp (rad)   qpos {q[k,-1]:.5f}   ctrl {action[k,-1]:.5f}", font=font)
            print(check)
            checks.append(check)
    preview.save(output.parent/"comparison.png")
    summary = dict(trial=folder.name,episode_id=episode["id"],source_success=episode["success"],
                   task=info["prompt"],fps=fps,frames=len(ds),channels=CHANNELS,
                   terminal_obs_only=info["final_step"],exact_match=list(arrays)+[CAM],examples=checks)
    (output.parent/"conversion.json").write_text(json.dumps(summary,indent=2))
    print("PASS all frames: state, velocity, action, RGB, task and sim_step",output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial",type=Path)
    trial = parser.parse_args().trial.resolve()
    out = Path(__file__).resolve().parents[2]/"results/day14"/trial.name/"lerobot"
    with TemporaryDirectory() as cache:
        os.environ.update(HF_HUB_OFFLINE="1",HF_DATASETS_OFFLINE="1",HF_DATASETS_CACHE=cache)
        convert(trial,out)
