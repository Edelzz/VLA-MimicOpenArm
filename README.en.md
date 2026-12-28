# VLA-MimicOpenArm

[Tiếng Việt](README.md) · **English**

**OpenArm Camera Mimic** is an independent research project by Nguyễn Văn Nhất. It explores how hand movements can guide a simulated robot and provide demonstrations for imitation learning.

The goal is to track an operator’s hand with an Intel RealSense D415 and use the right arm and gripper of an OpenArm 2.0 Pedestal to pick up and place a cube in MuJoCo. The left arm stays at its home position. The demonstrations will support future research on vision-language-action (VLA) models.

> **Available now** · Explore a LeRobot dataset on CPU without a D415 or an NVIDIA GPU. Pedestal control and live camera capture are planned. This project is simulation-only. Do not connect to CAN, launch hardware drivers, or send commands to a physical robot.

Project documents in Vietnamese · [Status](docs/openarm/STATUS.md) · [Four-week roadmap](docs/openarm/ROADMAP.md) · [Research report](docs/openarm/REPORT.md) · [Interface specifications](docs/openarm/CONTRACT.md)

![OpenArm V2 Pedestal at home in MuJoCo](results/day03/pedestal-home.png)

[Cell episode 0 statistics for 16 channels (CSV)](results/day01/episode-0-stats.csv) · [3D retargeting with synthetic hand motion](results/day02/retargeting-3d.png)

## Run the sample

Run all commands from the repository root. The tested environment uses Ubuntu 24.04 x86_64, Python 3.12.3, and FFmpeg 6.1.1. The [requirements file](tools/openarm/requirements-day01.txt) selects CPU builds of PyTorch for CPython 3.12 on Linux x86_64.

### 1. Set up the environment

On a new machine, install the system tools and create a Python virtual environment. If your existing `.venv` already has the dependencies, skip to step 2.

```bash
sudo apt install python3.12-venv curl ffmpeg
python3.12 -m venv .venv
.venv/bin/python -m pip install -r tools/openarm/requirements-day01.txt
```

### 2. Check the libraries

```bash
.venv/bin/python -m pip check
.venv/bin/python tools/openarm/preflight.py --lerobot-cpu
```

The last two lines confirm that the dataset reader and video decoder loaded and that PyTorch passed a CPU calculation test.

```text
Imports OK: LeRobotDataset VideoDecoder
CPU tensor test passed, torch.version.cuda = None
```

### 3. Inspect a pick-up episode

The [inspection script](tools/openarm/day01.py) reads Parquet tables with PyArrow and extracts images with FFmpeg. The first run needs internet access to fetch metadata, tables, and the overhead camera video (`ceiling`) from [Enactic’s OpenArm 2 Cell dataset](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot).

```bash
.venv/bin/python tools/openarm/day01.py --episode 0
```

Once the files are in `results/day01/`, run the same inspection offline.

```bash
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Both a first download into an empty cache and an offline run have been verified. If you get a `FileNotFoundError`, check the missing path and rerun online without `--offline`. The script expects each episode to fit in one Parquet file and limits downloads to 32 MB per file.

### 4. Cross-check with the LeRobot SDK

After generating the three PNG files in step 3, run the [offline check](tools/openarm/check_episode.py). It lists only the `ceiling` camera in a temporary metadata copy. Expect `PASS: 263 frames` after comparing indices, task, timestamps, state, action, and three images.

```bash
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
```

## Interpret the results

[Analyze episode 0](tools/openarm/analyze_episode.py) from the cached Parquet files to measure position ranges and target-to-state differences for all 16 channels. The script writes `results/day01/episode-0-stats.csv`.

```bash
.venv/bin/python tools/openarm/analyze_episode.py
```

Episode 0 of *Pick up the cube* contains **263 frames at 30 FPS**. The terminal shows the dataset fields and values at three points in the episode. Compare those values with the images in `results/day01/`.

| Frame | Time | Output image | Observation |
|---:|---:|---|---|
| 0 | 0.000 s | `episode-0-frame-0.png` | Cube on the table |
| 131 | 4.367 s | `episode-0-frame-131.png` | Cube between the gripper fingers |
| 262 | 8.733 s | `episode-0-frame-262.png` | Cube in the tray |

Each row contains two 16-element vectors. `observation.state` records observed positions and `action` records target positions. In both vectors, indices 0–6 represent the seven right-arm joints, 7 the right gripper, 8–14 the seven left-arm joints, and 15 the left gripper.

At frame 131, the right gripper’s observed position is −0.20997 and its target is 0.00063 in the original units. This difference illustrates why the recorder must store both values separately. See the [analysis and limitations](docs/openarm/REPORT.md) for details.

The Cell demonstrations use VR teleoperation and serve as a reference for the data format. Before mapping any Cell commands to the Pedestal simulation, verify the coordinate frames, units, joint limits, and gripper opening direction.

## Explore movement over time

After caching the files in step 3, build the [dashboard](tools/openarm/visualize_episode.py) and open `results/day01/episode-0.html` in a browser. Drag the timeline or click a plot to compare the camera preview with state (teal), action (dashed orange), and absolute difference (purple). Select the right gripper and jump to its peak difference at frame 190. The offline interface is in Vietnamese.

```bash
.venv/bin/python tools/openarm/visualize_episode.py
```

If your terminal starts in your home directory, first switch to the repository root. On the development machine the command is `cd ~/Projects/VLA-MimicOpenArm`. After building the dashboard, run `firefox "$PWD/results/day01/episode-0.html"` from that directory.

**Quick check** · Select frame 131 and the right gripper. The image shows the cube between the fingers. The observed position is −0.20997 and the target is 0.00063. The dashboard computes the difference before rounding, giving 0.21061. This measures a position difference within one sample. It cannot establish grip force or latency.

## Planned architecture

```mermaid
flowchart TD
    D["D415 · RGB and depth"] --> T["Track the hand and detect pinching"]
    T -->|HandCommand| M["Map coordinates and enforce workspace limits"]
    M --> K["Inverse kinematics · Compute joint angles"]
    K --> S["MuJoCo · OpenArm 2.0 Pedestal"]
    S -->|RobotSample| R["Record simulated images, states, actions, and timestamps"]
    R --> O["OpenArm Dataset"]
    O --> V["Validate the format and convert to LeRobot"]
    O --> P["Replay actions in MuJoCo and compare outcomes"]
```

The D415 will capture the operator’s control signals. MuJoCo will render the robot’s visual observations. The [interface specifications](docs/openarm/CONTRACT.md) describe both messages, how to handle tracking loss, and how to synchronize timestamps.

## Evaluation criteria

- Collect 20 successful hand-guided pick-and-place demonstrations while varying the cube and target positions. Log every failure and its cause.
- Starting with official trial 20, recalculate the cumulative success rate after each trial. Stop collection immediately if it falls below 30%. Exclude practice runs, scripted runs, assisted demonstrations, and replays from the score.
- Validate the original recordings with the [OpenArm Dataset](https://github.com/enactic/openarm_dataset) validator, convert them to LeRobot, and read them back. Test reproducibility by restoring the initial state and applying the recorded actions at each physics step.

Record people only with their consent. Keep datasets, private images, tokens, and run outputs out of Git.

## References

- [OpenArm MuJoCo](https://github.com/enactic/openarm_mujoco) provides the official robot model planned for this project.
- [LeRobot Dataset v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) describes the metadata, table, and video formats.
- [OpenArm 2 Cell](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) is the sample dataset from Enactic, licensed under Apache-2.0.
