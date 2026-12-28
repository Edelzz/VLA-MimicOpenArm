# VLA-MimicOpenArm

**Tiếng Việt** · [English](README.en.md)

**OpenArm Camera Mimic** là dự án nghiên cứu cá nhân của Nguyễn Văn Nhất về cách dùng chuyển động bàn tay để điều khiển robot mô phỏng và thu dữ liệu cho học bắt chước (*Imitation Learning*).

Mục tiêu là dùng camera Intel RealSense D415 quan sát người thao tác, sau đó cho tay phải và kẹp của OpenArm 2.0 Pedestal gắp và đặt hộp trong MuJoCo. Tay trái giữ ở tư thế ban đầu. Dữ liệu thu được sẽ phục vụ nghiên cứu mô hình kết hợp hình ảnh, ngôn ngữ và hành động (*Vision-Language-Action*, VLA).

> **Hiện có thể chạy** công cụ khảo sát dữ liệu LeRobot trên CPU, không cần D415 hay GPU NVIDIA. Hệ thống điều khiển Pedestal và thu dữ liệu từ camera vẫn đang trong kế hoạch. Dự án chỉ mô phỏng, không kết nối CAN, khởi chạy driver hay gửi lệnh tới robot thật.

[Tiến độ](docs/openarm/STATUS.md) · [Kế hoạch 4 tuần](docs/openarm/ROADMAP.md) · [Báo cáo nghiên cứu](docs/openarm/REPORT.md) · [Quy ước kỹ thuật](docs/openarm/CONTRACT.md)

![OpenArm V2 Pedestal ở tư thế home trong MuJoCo](results/day03/pedestal-home.png)

[Thống kê 16 kênh của episode 0 trên Cell (CSV)](results/day01/episode-0-stats.csv) · [Ánh xạ chuyển động tay giả lập (3D)](results/day02/retargeting-3d.png)

## Chạy thử với dữ liệu mẫu

Các lệnh bên dưới chạy từ thư mục gốc của repo. Môi trường đã kiểm tra là Ubuntu 24.04 x86_64, Python 3.12.3 và FFmpeg 6.1.1. [Tệp phụ thuộc](tools/openarm/requirements-day01.txt) chọn sẵn các gói PyTorch CPU cho CPython 3.12 trên Linux x86_64.

### 1. Chuẩn bị môi trường

Trên máy mới, cài các công cụ hệ thống còn thiếu và tạo môi trường Python riêng. Nếu đã có `.venv` với đủ thư viện, chuyển sang bước 2.

```bash
sudo apt install python3.12-venv curl ffmpeg
python3.12 -m venv .venv
.venv/bin/python -m pip install -r tools/openarm/requirements-day01.txt
```

### 2. Kiểm tra thư viện

```bash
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
.venv/bin/python tools/openarm/day01.py --episode 0
```

Khi đã có đủ tệp trong `results/day01/`, có thể chạy lại ngoại tuyến.

```bash
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Đã kiểm chứng cả lần tải đầu từ cache trống và lần đọc ngoại tuyến. Nếu gặp `FileNotFoundError`, kiểm tra đường dẫn tệp bị thiếu và chạy lại khi có mạng, bỏ cờ `--offline`. Công cụ hiện hỗ trợ mẫu có toàn bộ episode trong một tệp Parquet và giới hạn tải 32 MB mỗi tệp.

### 4. Đối chiếu với LeRobot SDK

Sau khi tạo ba ảnh PNG ở bước 3, chạy [công cụ đối chiếu](tools/openarm/check_episode.py) ngoại tuyến. Công cụ chỉ khai báo camera `ceiling` trong bản metadata tạm. Kết quả mong đợi là `PASS: 263 frames` sau khi so sánh chỉ số, nhiệm vụ, thời gian, state, action và ba ảnh.

```bash
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
```

## Đọc kết quả

[Phân tích episode 0](tools/openarm/analyze_episode.py) từ cache Parquet để tính biên độ vị trí và độ lệch giữa mục tiêu và trạng thái thực cho 16 kênh. Kết quả được lưu tại `results/day01/episode-0-stats.csv`.

```bash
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
.venv/bin/python tools/openarm/visualize_episode.py
```

Nếu terminal đang ở thư mục home, hãy chuyển vào repo trước. Ví dụ trên máy phát triển của dự án, chạy `cd ~/Projects/VLA-MimicOpenArm`. Sau khi tạo dashboard, dùng `firefox "$PWD/results/day01/episode-0.html"` từ thư mục gốc.

**Tự kiểm tra** · Chọn frame 131 và kênh kẹp phải. Ảnh cho thấy hộp giữa hai ngón kẹp. Giá trị quan sát là −0,20997, mục tiêu là 0,00063. Dashboard tính độ lệch 0,21061 từ số gốc rồi mới làm tròn. Đây là chênh lệch vị trí trong một mẫu, chưa cho biết lực kẹp hay độ trễ.

## Kiến trúc dự kiến

```mermaid
flowchart TD
    D["D415 · RGB và độ sâu"] --> T["Theo dõi bàn tay và nhận diện chụm ngón"]
    T -->|HandCommand| M["Ánh xạ tọa độ và giới hạn vùng với tới"]
    M --> K["Động học nghịch · Tính góc khớp"]
    K --> S["MuJoCo · OpenArm 2.0 Pedestal"]
    S -->|RobotSample| R["Ghi ảnh mô phỏng, trạng thái, lệnh và thời gian"]
    R --> O["OpenArm Dataset"]
    O --> V["Kiểm tra định dạng và chuyển sang LeRobot"]
    O --> P["Phát lại lệnh trong MuJoCo và so sánh kết quả"]
```

D415 cung cấp tín hiệu điều khiển từ người thao tác. Ảnh quan sát của robot sẽ được tạo trong MuJoCo. [Quy ước kỹ thuật](docs/openarm/CONTRACT.md) mô tả hai giao diện dữ liệu, cách xử lý mất dấu và cách đồng bộ thời gian.

## Tiêu chí đánh giá

- Thu 20 lượt gắp–đặt thành công bằng chuyển động tay người, thay đổi vị trí hộp và vùng đích. Ghi cả lần hỏng và nguyên nhân.
- Từ lượt chính thức thứ 20, tính lại tỷ lệ thành công tích lũy sau mỗi lượt. Dừng thu ngay nếu tỷ lệ dưới 30%. Không tính chạy thử, kịch bản tự động, lượt có hỗ trợ hoặc phát lại vào thành tích.
- Kiểm tra dữ liệu gốc bằng validator của [OpenArm Dataset](https://github.com/enactic/openarm_dataset), chuyển sang LeRobot và đọc lại. Kiểm tra khả năng tái hiện bằng cách khôi phục trạng thái đầu rồi áp lại lệnh theo từng bước vật lý.

Chỉ ghi hình người đã đồng ý. Giữ dữ liệu, ảnh riêng tư, token và kết quả chạy ngoài Git.

## Nguồn tham khảo

- [OpenArm MuJoCo](https://github.com/enactic/openarm_mujoco) cung cấp mô hình robot chính thức dự kiến sử dụng.
- [LeRobot Dataset v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) mô tả cấu trúc metadata, bảng dữ liệu và video.
- [OpenArm 2 Cell](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) là nguồn dữ liệu mẫu của Enactic, theo giấy phép Apache-2.0.
