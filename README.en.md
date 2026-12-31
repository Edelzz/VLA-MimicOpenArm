# VLA-MimicOpenArm

[Tiếng Việt](README.md) · **English**

**OpenArm Camera Mimic** is an independent research project by Nguyễn Văn Nhất. An operator uses a laptop webcam to guide the right arm of an OpenArm 2.0 V2 Pedestal through a pick-and-place task in MuJoCo. The system records simulated images, joint states, and control commands for imitation learning.

**[Experimental report · 4-page PDF in Vietnamese](docs/openarm/VLA-MimicOpenArm.pdf)**

## Hand control demo

Pinch your thumb and index finger to close the gripper, raise your hand to lift the cube, then release the pinch over the green target. The left panel shows 21 hand landmarks tracked by MediaPipe. The right panel shows how the simulated arm responds during the same take.

[![Hand landmarks synchronized with OpenArm picking up and placing a cube in MuJoCo](docs/openarm/demo.gif)](results/demo/VLA-MimicOpenArm.mp4)

**[Open the full demo](results/demo/VLA-MimicOpenArm.mp4)** · [Download MP4](https://raw.githubusercontent.com/Edelzz/VLA-MimicOpenArm/main/results/demo/VLA-MimicOpenArm.mp4) · 2 min 30 sec · Full HD · Vietnamese captions · No audio

The preview runs at 2.5× speed. In the full video, jump to **00:24** for hand control, **01:08** for action replay, or **01:36** to compare two motion scales on the same layout.

Across nine matching layouts, the operator succeeded in **3/9 attempts at scale 0.5** and **9/9 at scale 0.7**. The 0.7 trials came second, so practice may also have contributed. [See the per-layout results in Vietnamese](docs/openarm/REPORT.md#so-sánh-motion-scale-trên-cùng-bố-trí).

> **Simulation only.** The project does not connect to CAN, start motor drivers, or send commands to physical hardware.

Project documents in Vietnamese · [Status](docs/openarm/STATUS.md) · [Four-week roadmap](docs/openarm/ROADMAP.md) · [Research report](docs/openarm/REPORT.md) · [Interface specifications](docs/openarm/CONTRACT.md)

![OpenArm V2 Pedestal at home in MuJoCo](results/day03/pedestal-home.png)

[Cell episode 0 statistics for 16 channels (CSV)](results/day01/episode-0-stats.csv) · [3D retargeting with synthetic hand motion](results/day02/retargeting-3d.png)

## Run OpenArm in MuJoCo

The examples use the development machine’s checkout path. Adjust it to match your local copy. If you already have the Day 03–10 environment, skip to the demos.

### First install on Ubuntu 24.04

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install python3.12-venv libgl1 libegl1 ffmpeg fonts-dejavu-core
python3.12 -m venv .venv
.venv/bin/python -m pip install mujoco==4.2.0 openarm-mujoco==3.1.0 numpy==2.2.6 pillow==13.0.0 pyarrow==21.0.0 openarm-dataset==0.4.0
.venv/bin/python -m pip check
```

### Viewer demos

Choose one command at a time. Close the window and rerun the command to start over.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/view_pedestal.py --pick
```

Replace `--pick` with a mode from the [simulation script](tools/openarm/view_pedestal.py).

| Viewer | Headless | What to look for |
|---|---|---|
| `--pick` | `--check-pick` | The right arm moves a 6 cm cube to the green zone, releases it and retreats. Allow 2 seconds for the stability check. |
| `--mimic` | `--check-mimic` | Synthetic hand motion drives the arm. The orange arrow marks the target and the cyan ring marks the jaw midpoint. |
| `--waypoints` | `--check-waypoints` | Keys 1–5 test individual open-gripper poses. Press 0 to reset. |

**Results on one fixed layout.** The script passed both scored runs. The cube cleared the table by 114.28 mm at the end of the lift. After release the entire cube was inside the goal with 28.58 mm to spare at the nearest edge. These trials are excluded from the 10 hand-guided demonstrations.

### Record and inspect synthetic data

The recording command replaces the local test file `results/day10/synthetic.npy`. To inspect an existing recording, enter the repo and run only the last two commands.

```bash
cd ~/Projects/VLA-MimicOpenArm
MUJOCO_GL=egl .venv/bin/python tools/openarm/view_pedestal.py --record-mimic
.venv/bin/python tools/openarm/view_pedestal.py --inspect-mimic
xdg-open results/day10/preview.png
```

The reference run produced **105 samples at 10 Hz of simulation time**. Each [RobotSample](tools/openarm/interfaces.py) pairs a 320 × 180 RGB image with `qpos`, `qvel` and `action` at the same `sim_step`. The eight channels are right J1–J7 followed by the gripper. At sample 52 the measured gripper angle was −0.17568 rad and the command was −0.06443 rad. The gripper was closing.

### Webcam and 21 hand landmarks

With the project environment and FFmpeg installed, run the setup below once. The model stays local under `results/models`.

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install ffmpeg curl
.venv/bin/python -m pip install matplotlib certifi opencv-python-headless==4.14.0.94
.venv/bin/python -m pip install --target .venv/vision --no-deps mediapipe==1.5.0 opencv-contrib-python==5.1.0.95 flatbuffers==25.12.19 absl-py sounddevice cffi pycparser
mkdir -p results/models
curl -fLsS https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task -o results/models/hand_landmarker.task
```

Press Q to quit. The cyan cross marks the palm center in pixels. Frames stay in memory. No robot commands are sent.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/vision.py --source webcam --hands --seconds 40
```

To track AprilTag 36h11 ID 0 in pixels, run

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/vision.py --source webcam --tag --seconds 60
```

### Quick checks

```bash
cd ~/Projects/VLA-MimicOpenArm
# Two synthetic RGB-D tests require the SDK. No RealSense device is needed.
.venv/bin/python -m pip install opencv-python-headless==4.14.0.94 pyrealsense2==2.59.2.11152
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tools/openarm/view_pedestal.py --check-stream
.venv/bin/python tools/openarm/view_pedestal.py --check-pick
```

Look for `OK`, `PASS 9 synthetic commands` and `PASS scripted baseline`. If the Viewer fails to open, use these commands to test physics separately. RGB recording still requires working EGL support.

## Record and replay one episode

Ubuntu 24.04 x86_64, Python 3.12.3, CPU. Position-controlled model `.venv/share/openarm_mujoco/v2/pedestal/pedestal.xml` (OpenArm 2.0 V2 Pedestal). Run from the repository root in one Bash session after setup above. Git excludes private episodes. Generate a scripted trial without a webcam. RGB rendering requires working EGL.

```bash
OMP_NUM_THREADS=1 MUJOCO_GL=egl .venv/bin/python tools/openarm/record_episode.py --scenario baseline &&
  T=$(ls -dt results/day13/scripted-baseline-* | head -1)
echo "$T"
```

Check the printed path against the successful recording log. If you already have the report data, uncomment the line below to select that trial instead of recording. Preserve the folder name, including `dataset/`, `0.json` and `0.npz`.

```bash
# T=results/day16/scale07/official/trial-s07-16001
```

With either value of `T`, validate the format and reset, then replay actions at 1 kHz. Append `--viewer` to the replay command on a desktop.

```bash
.venv/bin/python tools/openarm/record_episode.py --validate "$T"
.venv/bin/python tools/openarm/replay_episode.py "$T"
```

### LeRobot 0.7.1 · CPU

```bash
.venv/bin/python -m pip install --timeout 120 -r tools/openarm/requirements-day01.txt
.venv/bin/python -m pip check
OMP_NUM_THREADS=1 .venv/bin/python tools/openarm/convert_episode.py "$T"
```

The last command creates or reopens `results/day14/<trial_id>/lerobot/` with the SDK, checks every frame against the source and writes `comparison.png` alongside it. Trial 16001 at scale 0.7 yields `PASS reset`, `cube_error_mm = lift_error_mm = 0`, `311 frames, 10 FPS`, `PASS all frames`. With the original trials, checks.json and merged Day 18 export available, check all ten episodes with `OMP_NUM_THREADS=1 .venv/bin/python tools/day18.py --readback`.

### Test the webcam on Ubuntu

Install the webcam dependencies above. Show an 8 × 5 square checkerboard from different angles, then follow the open/pinch prompts. Skip calibration if this camera already has valid settings.

```bash
.venv/bin/python tools/openarm/vision.py --source webcam --calibrate --seconds 120
.venv/bin/python tools/openarm/vision.py --source webcam --pinch --seconds 90
.venv/bin/python tools/openarm/record_episode.py --webcam-neutral
```

The pilot uses `results/day06/webcam0.npz` and `results/day09/pinch.json`. Start with an open hand. Move horizontally and vertically for Y/Z, pinch to close, separate to open. Q exits from the webcam window. Only the official collector `tools/collect.py` accepts ↑/↓ in the viewer to change X by ±5 mm per press. It depends on the Day 17 personal configuration. The pilot keeps X fixed like the ten original demos.

### Webcam and keyboard rehearsal on the configured laptop

Focus MuJoCo and press ↑ then ↓ during TRACK. Target X should go from 320 to 325 and back to 320 mm. Press Q in the webcam window to finish. Rerun to reset seed 16001. Each trial is saved under `results/day20/rehearsal-*/` outside the official count. Requires `results/day16/scale07/preflight-day17.json` and matching calibration.

```bash
.venv/bin/python tools/collect.py --rehearsal
```

## Architecture

```mermaid
flowchart TD
    H["Synthetic hand motion"] -->|HandCommand| M
    D["RGB webcam"] --> T["Track the hand and detect pinching"]
    T -->|HandCommand| M["Map coordinates and enforce workspace limits"]
    M --> K["Inverse kinematics · Compute joint angles"]
    K --> S["MuJoCo · OpenArm 2.0 Pedestal"]
    S -->|RobotSample| R["Record simulated images, states, actions, and timestamps"]
    R --> O["OpenArm Dataset"]
    O --> V["Validate the format and convert to LeRobot"]
    O --> P["Replay actions in MuJoCo and compare outcomes"]
```

The webcam tracks the hand. MuJoCo renders the robot RGB observations. [Contract](docs/openarm/CONTRACT.md) · [Results](docs/openarm/REPORT.md)

## Optional · Explore the OpenArm Cell LeRobot dataset

Run all commands from the repository root. The tested environment uses Ubuntu 24.04 x86_64, Python 3.12.3, and FFmpeg 6.1.1. The [requirements file](tools/openarm/requirements-day01.txt) selects CPU builds of PyTorch for CPython 3.12 on Linux x86_64.

### 1. Set up the environment

Reuse the `.venv` created in the MuJoCo section. If your existing `.venv` already has the dependencies, skip to step 2.

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install curl ffmpeg
.venv/bin/python -m pip install -r tools/openarm/requirements-day01.txt
```

### 2. Check the libraries

```bash
cd ~/Projects/VLA-MimicOpenArm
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
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/day01.py --episode 0
```

Once the files are in `results/day01/`, run the same inspection offline.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Both a first download into an empty cache and an offline run have been verified. If you get a `FileNotFoundError`, check the missing path and rerun online without `--offline`. The script expects each episode to fit in one Parquet file and limits downloads to 32 MB per file.

### 4. Cross-check with the LeRobot SDK

After generating the three PNG files in step 3, run the [offline check](tools/openarm/check_episode.py). It lists only the `ceiling` camera in a temporary metadata copy. Expect `PASS: 263 frames` after comparing indices, task, timestamps, state, action, and three images.

```bash
cd ~/Projects/VLA-MimicOpenArm
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
```

## Interpret the results

[Analyze episode 0](tools/openarm/analyze_episode.py) from the cached Parquet files to measure position ranges and target-to-state differences for all 16 channels. The script writes `results/day01/episode-0-stats.csv`.

```bash
cd ~/Projects/VLA-MimicOpenArm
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
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/visualize_episode.py
```

If your terminal starts in your home directory, first switch to the repository root. On the development machine the command is `cd ~/Projects/VLA-MimicOpenArm`. After building the dashboard, run `firefox "$PWD/results/day01/episode-0.html"` from that directory.

**Quick check** · Select frame 131 and the right gripper. The image shows the cube between the fingers. The observed position is −0.20997 and the target is 0.00063. The dashboard computes the difference before rounding, giving 0.21061. This measures a position difference within one sample. It cannot establish grip force or latency.

## Evaluation criteria

- Collect 10 successful hand-guided pick-and-place demonstrations at motion scale 0.7 while varying the cube and target positions. Log every failure and its cause.
- Starting with official trial 20, recalculate the cumulative success rate after each trial. Stop collection immediately if it falls below 30%. Exclude practice runs, scripted runs, assisted demonstrations, and replays from the score.
- Validate the original recordings with the [OpenArm Dataset](https://github.com/enactic/openarm_dataset) validator, convert them to LeRobot, and read them back. Test reproducibility by restoring the initial state and applying the recorded actions at each physics step.

Record people only with their consent. Keep datasets, private images, tokens, and run outputs out of Git.

## References

- [OpenArm MuJoCo](https://github.com/enactic/openarm_mujoco) provides the official model used in the simulation.
- [LeRobot Dataset v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) describes the metadata, table, and video formats.
- [OpenArm 2 Cell](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) is the sample dataset from Enactic, licensed under Apache-2.0.

### Key components and licenses

- Apache-2.0 · [MuJoCo](https://github.com/google-deepmind/mujoco), [OpenArm V2 Pedestal](https://github.com/enactic/openarm_mujoco), [OpenArm Dataset](https://github.com/enactic/openarm_dataset), [LeRobot](https://github.com/huggingface/lerobot), [Apache Arrow](https://arrow.apache.org/), [OpenCV](https://github.com/opencv/opencv), [RealSense SDK](https://github.com/realsenseai/librealsense), [MediaPipe](https://github.com/google-ai-edge/mediapipe).
- BSD-3-Clause · [PyTorch](https://github.com/pytorch/pytorch), [NumPy](https://github.com/numpy/numpy). MIT-CMU · [Pillow](https://github.com/python-pillow/Pillow).
- [Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) · Download the weights separately under the provider’s terms. The Cell dataset license covers the reference data only. Personal demos are excluded from Git.
