# Day 01 · Đọc dữ liệu Cell cho phần B

[Nguồn Enactic](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) · main · Apache-2.0. Dùng trực tiếp Parquet và MP4 của [LeRobot v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3). Cần Python 3.12, curl và FFmpeg. Không cần Torch, CUDA hay SDK điều khiển.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.2.6 pyarrow==20.0.0
.venv/bin/python tools/openarm/day01.py --repo_id enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot --episode 0
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Chạy từ gốc repo. Lần đầu tải vào results/day01, sau đó ưu tiên bản cục bộ. Công cụ dành cho cấu trúc mẫu này với một shard dữ liệu chứa trọn episode, camera ceiling và giới hạn 32 MB mỗi tệp tải theo danh mục. Chế độ offline cần đủ tệp kể cả tree.json.

## Bảng ánh xạ từ meta/info.json

Cả observation.state và action là vector float32[16]. Đọc hai cột cùng hàng. Chỉ số bắt đầu từ 0.

| Chỉ số | Tên theo thứ tự | Ý nghĩa |
|---|---|---|
| 0–6 | right_joint1.pos … right_joint7.pos | Vị trí 7 khớp tay phải |
| 7 | right_gripper.pos | Vị trí kẹp phải |
| 8–14 | left_joint1.pos … left_joint7.pos | Vị trí 7 khớp tay trái |
| 15 | left_gripper.pos | Vị trí kẹp trái |

Mỗi tay có 7 bậc tự do (DoF), tức 7 biến khớp để thay đổi tư thế. Kênh kẹp được lưu riêng. Trong mô phỏng, state mô tả vị trí quan sát được, action là mục tiêu điều khiển. Giống khi đặt target cho một khớp vật lý trong Unreal, khớp cần thời gian để đi tới đích. Chênh lệch cùng frame chưa đủ để kết luận độ trễ hay lỗi IK.

Mẫu Cell ghi hai tay điều khiển qua VR. Dự án dùng Pedestal, chỉ điều khiển tay phải và kẹp, giữ tay trái ở home. Phải đối chiếu tên, hệ trục, giới hạn và đơn vị trên model Pedestal trước khi ánh xạ. Metadata mẫu chưa xác định đơn vị từng kênh hay chiều mở kẹp. Không coi kênh 7 là grip chuẩn hóa 0–1 và không phát trực tiếp action Cell lên Pedestal.

## Episode 0 · Pick up the cube.

30 FPS, 263 hàng liên tiếp, timestamp tăng, không có NaN hay vô cực trong timestamp, state và action. Năm camera gồm ceiling, wrist_left, wrist_right (960 × 600) và head_left, head_right (1280 × 720). Chỉ giải mã ceiling. Số liệu làm tròn theo giá trị gốc.

| Frame | Thời gian (s) | State kẹp phải | Action kẹp phải | Ảnh ceiling |
|---:|---:|---:|---:|---|
| 0 | 0,0000 | −0,78536 | −0,78500 | Hộp trên bàn |
| 131 | 4,3667 | −0,20997 | 0,00063 | Hộp giữa hai ngón kẹp |
| 262 | 8,7333 | −0,78556 | −0,78500 | Hộp trong khay |

Ở frame 131, khớp 1 phải có state 0,30510 và action 0,33481. Chênh lệch mục tiêu trừ vị trí hiện tại là 0,02971 theo đơn vị gốc. Ba ảnh không chứng minh điều kiện ổn định 2 giây của dự án.
