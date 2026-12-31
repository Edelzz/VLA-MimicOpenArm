# VLA-MimicOpenArm

**Tiếng Việt** · [English](README.en.md)

**OpenArm Camera Mimic** là dự án nghiên cứu cá nhân của Nguyễn Văn Nhất. Người điều khiển dùng webcam laptop để dẫn tay phải của OpenArm 2.0 V2 Pedestal gắp và đặt hộp trong MuJoCo. Dự án ghi lại hình ảnh mô phỏng, trạng thái khớp và lệnh điều khiển để tạo dữ liệu cho học bắt chước (*Imitation Learning*).

**[Báo cáo thực nghiệm · PDF 4 trang](docs/openarm/VLA-MimicOpenArm.pdf)**

## Demo điều khiển bằng bàn tay

Chụm ngón cái và ngón trỏ để đóng kẹp, nâng tay để nhấc hộp rồi mở ngón để thả vào vùng xanh. Bên trái là 21 điểm bàn tay do MediaPipe theo dõi. Bên phải là phản hồi của robot trong cùng lượt quay.

[![Sơ đồ bàn tay đồng bộ với OpenArm gắp và đặt hộp trong MuJoCo](docs/openarm/demo.gif)](results/demo/VLA-MimicOpenArm.mp4)

**[Mở video đầy đủ](results/demo/VLA-MimicOpenArm.mp4)** · [Tải MP4](https://raw.githubusercontent.com/Edelzz/VLA-MimicOpenArm/main/results/demo/VLA-MimicOpenArm.mp4) · 2 phút 30 giây · Full HD · Phụ đề tiếng Việt · Không âm thanh

Đoạn xem trước chạy nhanh 2,5 lần. Trong video đầy đủ, xem **00:24** để theo dõi thao tác tay, **01:08** để xem robot phát lại lệnh và **01:36** để so sánh hai mức Motion Scale trên cùng bố trí.

Trên 9 bố trí chung, người điều khiển gắp–đặt thành công **3/9 lượt ở scale 0,5** và **9/9 lượt ở scale 0,7**. Đợt 0,7 diễn ra sau nên kinh nghiệm luyện tập cũng có thể ảnh hưởng đến kết quả. [Xem bảng so sánh theo từng bố trí](docs/openarm/REPORT.md#so-sánh-motion-scale-trên-cùng-bố-trí).

> **Chỉ mô phỏng.** Dự án không kết nối CAN, khởi chạy driver động cơ hoặc gửi lệnh tới robot thật.

[Tiến độ](docs/openarm/STATUS.md) · [Kế hoạch 4 tuần](docs/openarm/ROADMAP.md) · [Báo cáo nghiên cứu](docs/openarm/REPORT.md) · [Quy ước kỹ thuật](docs/openarm/CONTRACT.md)

![OpenArm V2 Pedestal ở tư thế home trong MuJoCo](results/day03/pedestal-home.png)

[Thống kê 16 kênh của episode 0 trên Cell (CSV)](results/day01/episode-0-stats.csv) · [Ánh xạ chuyển động tay giả lập (3D)](results/day02/retargeting-3d.png)

## Chạy OpenArm trong MuJoCo

Các ví dụ dùng đường dẫn trên máy phát triển. Thay bằng đường dẫn repo của bạn nếu khác. Nếu đã có môi trường Day 03–10, bắt đầu ngay ở phần chạy thử.

### Cài đặt lần đầu trên Ubuntu 24.04

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install python3.12-venv libgl1 libegl1 ffmpeg fonts-dejavu-core
python3.12 -m venv .venv
.venv/bin/python -m pip install mujoco==4.2.0 openarm-mujoco==3.1.0 numpy==2.2.6 pillow==13.0.0 pyarrow==21.0.0 openarm-dataset==0.4.0
.venv/bin/python -m pip check
```

### Chạy thử trong Viewer

Chọn một lệnh mỗi lần. Đóng cửa sổ rồi chạy lại để xem từ đầu.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/view_pedestal.py --pick
```

Thay `--pick` bằng chế độ cần xem trong [script mô phỏng](tools/openarm/view_pedestal.py).

| Viewer | Chạy không mở cửa sổ | Quan sát |
|---|---|---|
| `--pick` | `--check-pick` | Tay phải gắp hộp 6 cm, chuyển đến vùng xanh, nhả và rút tay. Chờ 2 giây để chấm độ ổn định. |
| `--mimic` | `--check-mimic` | Tay đi theo tín hiệu giả lập. Mũi tên cam chỉ đích, vòng xanh đánh dấu trung điểm hai má kẹp. |
| `--waypoints` | `--check-waypoints` | Phím 1–5 thử riêng từng tư thế với kẹp mở. Phím 0 đặt lại cảnh. |

**Kết quả trên một bố trí cố định.** Kịch bản đạt 2/2 lượt chấm. Cuối pha nâng, đáy hộp cách bàn 114,28 mm. Sau khi nhả, hộp nằm trọn trong đích, cách biên gần nhất 28,58 mm. Hai lượt này không tính vào 10 demo do người điều khiển.

### Ghi và kiểm tra một đoạn dữ liệu giả lập

Lệnh đầu ghi đè file thử cục bộ `results/day10/synthetic.npy`. Để chỉ xem bản đã ghi, chạy hai lệnh cuối sau khi vào repo.

```bash
cd ~/Projects/VLA-MimicOpenArm
MUJOCO_GL=egl .venv/bin/python tools/openarm/view_pedestal.py --record-mimic
.venv/bin/python tools/openarm/view_pedestal.py --inspect-mimic
xdg-open results/day10/preview.png
```

Lượt thử tạo **105 mẫu ở 10 Hz mô phỏng**. Mỗi [RobotSample](tools/openarm/interfaces.py) ghép ảnh RGB 320 × 180 với `qpos`, `qvel` và `action` tại cùng `sim_step`. Tám kênh lần lượt là J1–J7 tay phải và kẹp. Tại mẫu 52, góc kẹp đo được là −0,17568 rad trong khi lệnh là −0,06443 rad. Ảnh cho thấy kẹp đang đóng.

### Webcam và 21 điểm mốc bàn tay

Sau khi chuẩn bị môi trường dự án và FFmpeg, chạy phần cài đặt dưới đây một lần. Model nằm cục bộ trong `results/models`.

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install ffmpeg curl
.venv/bin/python -m pip install matplotlib certifi opencv-python-headless==4.14.0.94
.venv/bin/python -m pip install --target .venv/vision --no-deps mediapipe==1.5.0 opencv-contrib-python==5.1.0.95 flatbuffers==25.12.19 absl-py sounddevice cffi pycparser
mkdir -p results/models
curl -fLsS https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task -o results/models/hand_landmarker.task
```

Nhấn Q để thoát. Dấu cộng xanh nhạt là tâm bàn tay theo pixel. Ảnh chỉ xử lý trong bộ nhớ. Chương trình chưa gửi lệnh robot.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/vision.py --source webcam --hands --seconds 40
```

Để theo dõi AprilTag 36h11 ID 0 theo pixel, chạy

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/vision.py --source webcam --tag --seconds 60
```

### Kiểm tra nhanh

```bash
cd ~/Projects/VLA-MimicOpenArm
# Hai test RGB-D giả lập cần SDK, không cần camera RealSense.
.venv/bin/python -m pip install opencv-python-headless==4.14.0.94 pyrealsense2==2.59.2.11152
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tools/openarm/view_pedestal.py --check-stream
.venv/bin/python tools/openarm/view_pedestal.py --check-pick
```

Kết quả mong đợi gồm `OK`, `PASS 9 synthetic commands` và `PASS scripted baseline`. Nếu Viewer không mở, dùng các lệnh trên để kiểm tra vật lý riêng. Ghi RGB vẫn cần EGL hoạt động.

## Ghi và phát lại một episode

Ubuntu 24.04 x86_64, Python 3.12.3, CPU. Model điều khiển vị trí `.venv/share/openarm_mujoco/v2/pedestal/pedestal.xml` (OpenArm 2.0 V2 Pedestal). Chạy từ gốc repo trong cùng một Bash sau khi cài môi trường ở trên. Bản Git không chứa episode riêng tư. Tạo một lượt bằng kịch bản, không cần webcam. EGL cần hoạt động để ghi ảnh.

```bash
OMP_NUM_THREADS=1 MUJOCO_GL=egl .venv/bin/python tools/openarm/record_episode.py --scenario baseline &&
  T=$(ls -dt results/day13/scripted-baseline-* | head -1)
echo "$T"
```

Đối chiếu đường dẫn vừa in với log ghi thành công. Nếu đã có dữ liệu của báo cáo, bỏ dấu # ở dòng dưới để chọn lượt đã có thay vì ghi mới. Giữ nguyên tên thư mục, gồm `dataset/`, `0.json` và `0.npz`.

```bash
# T=results/day16/scale07/official/trial-s07-16001
```

Với một trong hai giá trị `T`, kiểm tra định dạng, reset và replay bằng action ở 1 kHz. Thêm `--viewer` vào cuối lệnh replay để quan sát trên desktop.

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

Lệnh cuối tạo hoặc mở lại `results/day14/<trial_id>/lerobot/` bằng SDK, so từng frame với bản gốc và xuất `comparison.png` bên cạnh thư mục. Lượt 16001 ở scale 0,7 cho `PASS reset`, `cube_error_mm = lift_error_mm = 0`, `311 frames, 10 FPS`, `PASS all frames`. Nếu đã có đủ dữ liệu nguồn, checks.json và bản gộp Day 18, kiểm tra lại 10 episode bằng `OMP_NUM_THREADS=1 .venv/bin/python tools/day18.py --readback`.

### Thử webcam trên Ubuntu

Cài phần webcam phía trên. Dùng bảng caro 8 × 5 ô ở nhiều góc, sau đó làm theo hướng dẫn mở và chụm ngón. Chỉ hiệu chuẩn trên máy mới, giữ bản hiệu chuẩn đang dùng nếu đã có.

```bash
.venv/bin/python tools/openarm/vision.py --source webcam --calibrate --seconds 120
.venv/bin/python tools/openarm/vision.py --source webcam --pinch --seconds 90
.venv/bin/python tools/openarm/record_episode.py --webcam-neutral
```

Lượt thử dùng `results/day06/webcam0.npz` và `results/day09/pinch.json`. Đặt mốc khi mở tay. Di tay ngang và lên/xuống để đổi Y/Z, chụm để đóng, tách để mở. Q tại cửa sổ webcam kết thúc. Chỉ bộ thu chính thức `tools/collect.py` nhận ↑/↓ trong viewer để thay đổi X ±5 mm mỗi lần. Bộ thu này gắn với cấu hình cá nhân Day 17. Lượt thử trên giữ X cố định như 10 demo gốc.

### Tổng duyệt webcam + bàn phím trên máy đã cấu hình

Trên máy có cấu hình Day 17, chọn cửa sổ MuJoCo và thử ↑ rồi ↓ khi TRACK. X mục tiêu đi từ 320 tới 325 rồi về 320 mm. Q trong cửa sổ webcam kết thúc. Chạy lại lệnh để reset seed 16001. Mỗi lượt lưu riêng trong `results/day20/rehearsal-*/`, không cộng vào đợt chính thức. Cần `results/day16/scale07/preflight-day17.json` và hiệu chuẩn tương ứng.

```bash
.venv/bin/python tools/collect.py --rehearsal
```

## Kiến trúc

```mermaid
flowchart TD
    H["Tín hiệu tay giả lập"] -->|HandCommand| M
    D["Webcam RGB"] --> T["Theo dõi bàn tay và nhận diện chụm ngón"]
    T -->|HandCommand| M["Ánh xạ tọa độ và giới hạn vùng với tới"]
    M --> K["Động học nghịch · Tính góc khớp"]
    K --> S["MuJoCo · OpenArm 2.0 Pedestal"]
    S -->|RobotSample| R["Ghi ảnh mô phỏng, trạng thái, lệnh và thời gian"]
    R --> O["OpenArm Dataset"]
    O --> V["Kiểm tra định dạng và chuyển sang LeRobot"]
    O --> P["Phát lại lệnh trong MuJoCo và so sánh kết quả"]
```

Webcam quan sát tay người. MuJoCo tạo ảnh RGB của robot. [Contract](docs/openarm/CONTRACT.md) · [Results](docs/openarm/REPORT.md)

## Tùy chọn · Khảo sát dữ liệu LeRobot trên OpenArm Cell

Các lệnh bên dưới chạy từ thư mục gốc của repo. Môi trường đã kiểm tra là Ubuntu 24.04 x86_64, Python 3.12.3 và FFmpeg 6.1.1. [Tệp phụ thuộc](tools/openarm/requirements-day01.txt) chọn sẵn các gói PyTorch CPU cho CPython 3.12 trên Linux x86_64.

### 1. Chuẩn bị môi trường

Dùng lại `.venv` đã tạo ở phần MuJoCo. Nếu đã có `.venv` với đủ thư viện, chuyển sang bước 2.

```bash
cd ~/Projects/VLA-MimicOpenArm
sudo apt install curl ffmpeg
.venv/bin/python -m pip install -r tools/openarm/requirements-day01.txt
```

### 2. Kiểm tra thư viện

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python -m pip check
.venv/bin/python tools/openarm/preflight.py --lerobot-cpu
```

Khi thành công, hai dòng cuối xác nhận lớp đọc dữ liệu và bộ giải mã video đã nạp được, đồng thời PyTorch đã tính đúng trên CPU.

```text
Imports OK: LeRobotDataset VideoDecoder
CPU tensor test passed, torch.version.cuda = None
```

### 3. Xem một lượt gắp hộp

[Công cụ khảo sát](tools/openarm/day01.py) đọc trực tiếp bảng Parquet bằng PyArrow và trích ảnh bằng FFmpeg. Lần đầu cần Internet để lấy metadata, các bảng và video camera trên cao (`ceiling`) từ [bộ dữ liệu OpenArm 2 Cell của Enactic](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot).

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/day01.py --episode 0
```

Khi đã có đủ tệp trong `results/day01/`, có thể chạy lại ngoại tuyến.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Đã kiểm chứng cả lần tải đầu từ cache trống và lần đọc ngoại tuyến. Nếu gặp `FileNotFoundError`, kiểm tra đường dẫn tệp bị thiếu và chạy lại khi có mạng, bỏ cờ `--offline`. Công cụ hiện hỗ trợ mẫu có toàn bộ episode trong một tệp Parquet và giới hạn tải 32 MB mỗi tệp.

### 4. Đối chiếu với LeRobot SDK

Sau khi tạo ba ảnh PNG ở bước 3, chạy [công cụ đối chiếu](tools/openarm/check_episode.py) ngoại tuyến. Công cụ chỉ khai báo camera `ceiling` trong bản metadata tạm. Kết quả mong đợi là `PASS: 263 frames` sau khi so sánh chỉ số, nhiệm vụ, thời gian, state, action và ba ảnh.

```bash
cd ~/Projects/VLA-MimicOpenArm
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
```

## Đọc kết quả

[Phân tích episode 0](tools/openarm/analyze_episode.py) từ cache Parquet để tính biên độ vị trí và độ lệch giữa mục tiêu và trạng thái thực cho 16 kênh. Kết quả được lưu tại `results/day01/episode-0-stats.csv`.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/analyze_episode.py
```

Với nhiệm vụ *Pick up the cube*, episode 0 gồm **263 frame ở 30 FPS**. Terminal hiển thị các trường dữ liệu và giá trị tại ba thời điểm. Mở các ảnh sau trong `results/day01/` để đối chiếu.

| Frame | Thời gian | Ảnh xuất ra | Quan sát |
|---:|---:|---|---|
| 0 | 0,000 s | `episode-0-frame-0.png` | Hộp trên bàn |
| 131 | 4,367 s | `episode-0-frame-131.png` | Hộp giữa hai ngón kẹp |
| 262 | 8,733 s | `episode-0-frame-262.png` | Hộp trong khay |

Mỗi hàng có hai vector 16 phần tử. `observation.state` ghi vị trí quan sát được, còn `action` ghi vị trí mục tiêu. Trong cả hai vector, chỉ số 0–6 là bảy khớp phải, 7 là kẹp phải, 8–14 là bảy khớp trái và 15 là kẹp trái.

Ví dụ, tại frame 131, kẹp phải có vị trí quan sát −0,20997 và mục tiêu 0,00063 theo đơn vị gốc. Chênh lệch này cho thấy vì sao bộ ghi cần lưu riêng cả hai giá trị. Xem [phân tích và giới hạn](docs/openarm/REPORT.md) để biết thêm chi tiết.

Mẫu Cell được điều khiển bằng VR và chỉ dùng để khảo sát định dạng. Không áp trực tiếp lệnh Cell lên Pedestal khi chưa xác minh hệ trục, đơn vị, giới hạn khớp và chiều mở kẹp.

## Xem chuyển động theo thời gian

Sau khi có cache ở bước 3, tạo [dashboard](tools/openarm/visualize_episode.py) rồi mở `results/day01/episode-0.html` trong trình duyệt. Kéo thanh thời gian hoặc bấm biểu đồ để đối chiếu ảnh camera với state (xanh), action (cam nét đứt) và độ lệch tuyệt đối (tím). Chọn kẹp phải và bấm nút đến đỉnh lệch để xem frame 190.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/visualize_episode.py
```

Nếu terminal đang ở thư mục home, hãy chuyển vào repo trước. Ví dụ trên máy phát triển của dự án, chạy `cd ~/Projects/VLA-MimicOpenArm`. Sau khi tạo dashboard, dùng `firefox "$PWD/results/day01/episode-0.html"` từ thư mục gốc.

**Tự kiểm tra** · Chọn frame 131 và kênh kẹp phải. Ảnh cho thấy hộp giữa hai ngón kẹp. Giá trị quan sát là −0,20997, mục tiêu là 0,00063. Dashboard tính độ lệch 0,21061 từ số gốc rồi mới làm tròn. Đây là chênh lệch vị trí trong một mẫu, chưa cho biết lực kẹp hay độ trễ.

## Tiêu chí đánh giá

- Thu 10 lượt gắp–đặt thành công với Motion Scale 0,7 bằng chuyển động tay người, thay đổi vị trí hộp và vùng đích. Ghi cả lần hỏng và nguyên nhân.
- Từ lượt chính thức thứ 20, tính lại tỷ lệ thành công tích lũy sau mỗi lượt. Dừng thu ngay nếu tỷ lệ dưới 30%. Không tính chạy thử, kịch bản tự động, lượt có hỗ trợ hoặc phát lại vào thành tích.
- Kiểm tra dữ liệu gốc bằng validator của [OpenArm Dataset](https://github.com/enactic/openarm_dataset), chuyển sang LeRobot và đọc lại. Kiểm tra khả năng tái hiện bằng cách khôi phục trạng thái đầu rồi áp lại lệnh theo từng bước vật lý.

Chỉ ghi hình người đã đồng ý. Giữ dữ liệu, ảnh riêng tư, token và kết quả chạy ngoài Git.

## Nguồn tham khảo

- [OpenArm MuJoCo](https://github.com/enactic/openarm_mujoco) cung cấp mô hình robot chính thức dùng trong mô phỏng.
- [LeRobot Dataset v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) mô tả cấu trúc metadata, bảng dữ liệu và video.
- [OpenArm 2 Cell](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) là nguồn dữ liệu mẫu của Enactic, theo giấy phép Apache-2.0.

### Nguồn và giấy phép thành phần chính

- Apache-2.0 · [MuJoCo](https://github.com/google-deepmind/mujoco), [OpenArm V2 Pedestal](https://github.com/enactic/openarm_mujoco), [OpenArm Dataset](https://github.com/enactic/openarm_dataset), [LeRobot](https://github.com/huggingface/lerobot), [Apache Arrow](https://arrow.apache.org/), [OpenCV](https://github.com/opencv/opencv), [RealSense SDK](https://github.com/realsenseai/librealsense), [MediaPipe](https://github.com/google-ai-edge/mediapipe).
- BSD-3-Clause · [PyTorch](https://github.com/pytorch/pytorch), [NumPy](https://github.com/numpy/numpy). MIT-CMU · [Pillow](https://github.com/python-pillow/Pillow).
- [Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) · Tải trọng số riêng theo điều khoản của nhà cung cấp. Giấy phép dữ liệu Cell chỉ áp dụng cho bộ tham khảo, không cấp quyền phân phối các demo cá nhân.
