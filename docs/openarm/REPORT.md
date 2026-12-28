# OpenArm Camera Mimic — Điều khiển robot mô phỏng và thu thập dữ liệu học bắt chước

**Báo cáo nghiên cứu đang cập nhật** · Người thực hiện độc lập · Nguyễn Văn Nhất

## Tóm tắt

Dự án nghiên cứu cách chuyển chuyển động bàn tay quan sát bằng camera D415 thành thao tác gắp và đặt trong MuJoCo. Để thiết kế bộ ghi dữ liệu cho học bắt chước (*Imitation Learning*), nghiên cứu trước hết khảo sát cách bộ dữ liệu OpenArm Cell biểu diễn trạng thái và lệnh điều khiển. Kết quả trên một lượt thao tác xác định được thứ tự 16 kênh và cho thấy vị trí kẹp quan sát được có thể khác đáng kể với mục tiêu tại cùng thời điểm. Đơn vị và chiều mở kẹp trên Pedestal vẫn cần kiểm chứng.

## 1. Đặt vấn đề và phạm vi

Khi robot đang khép kẹp quanh một vật, ảnh có thể cho thấy hai ngón vẫn đang di chuyển dù bộ điều khiển đã nhận lệnh đóng. Nếu dùng vị trí hiện tại làm nhãn cho lệnh điều khiển, mô hình có thể học cách giữ nguyên tư thế. Câu hỏi đầu tiên là làm thế nào ghép đúng ảnh, trạng thái và hành động của cùng một lượt thao tác.

Hệ thống dự kiến điều khiển tay phải và kẹp của OpenArm 2.0 Pedestal trong MuJoCo, giữ tay trái ở tư thế ban đầu. Mục tiêu là 20 lượt gắp–đặt thành công với vị trí hộp và đích thay đổi. Dữ liệu tham khảo dưới đây không được tính vào kết quả của dự án.

## 2. Dữ liệu và phương pháp

### 2.1. Nguồn dữ liệu

Bộ dữ liệu [OpenArm 2 Cell của Enactic](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) trên nhánh `main`, giấy phép Apache-2.0, gồm 30 lượt thao tác (*episode*) với 5.405 mẫu (*frame*). Nhiệm vụ là “Pick up the cube”. Bản [LeRobot v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) lưu dữ liệu số trong bảng Parquet và hình ảnh trong video MP4.

### 2.2. Quy trình kiểm tra

Công cụ [đọc dữ liệu](../../tools/openarm/day01.py) chọn `episode_index = 0`, đối chiếu chiều dài và thứ tự `frame_index` với metadata, rồi kiểm tra `timestamp` và các vector số. Để tìm ảnh trong video dùng chung cho nhiều lượt, công cụ cộng thời điểm bắt đầu lượt trong video với thời gian tương đối của mẫu. Ba ảnh đầu, giữa và cuối được dùng để đối chiếu với kênh kẹp.

### 2.3. Biểu diễn trạng thái và hành động

Mỗi tay có bảy bậc tự do (*degrees of freedom*, DoF) và một kênh kẹp riêng. Trường `observation.state` mô tả vị trí quan sát được, còn `action` biểu diễn vị trí mục tiêu.

**Bảng 1. Thứ tự kênh theo** `meta/info.json`

Hai trường đều có kiểu `float32[16]` và được đọc trên cùng một hàng. Chỉ số bắt đầu từ 0.

| Chỉ số | Tên theo thứ tự | Ý nghĩa |
|---|---|---|
| 0–6 | right_joint1.pos … right_joint7.pos | Vị trí 7 khớp tay phải |
| 7 | right_gripper.pos | Vị trí kẹp phải |
| 8–14 | left_joint1.pos … left_joint7.pos | Vị trí 7 khớp tay trái |
| 15 | left_gripper.pos | Vị trí kẹp trái |

## 3. Kết quả thực nghiệm

Episode 0 có 263 mẫu liên tiếp ở 30 FPS. Thời gian tăng nghiêm ngặt. Các trường thời gian, trạng thái và hành động đều có giá trị hữu hạn. Năm camera gồm ceiling, wrist_left, wrist_right (960 × 600) và head_left, head_right (1280 × 720). Chỉ giải mã ceiling. Số liệu làm tròn theo giá trị gốc.

**Bảng 2. Trạng thái và mục tiêu của kẹp phải tại ba thời điểm**

| Frame | Thời gian (s) | State kẹp phải | Action kẹp phải | Ảnh ceiling |
|---:|---:|---:|---:|---|
| 0 | 0,0000 | −0,78536 | −0,78500 | Hộp trên bàn |
| 131 | 4,3667 | −0,20997 | 0,00063 | Hộp giữa hai ngón kẹp |
| 262 | 8,7333 | −0,78556 | −0,78500 | Hộp trong khay |

Ở frame 131, khớp 1 phải có state 0,30510 và action 0,33481. Chênh lệch mục tiêu trừ vị trí hiện tại là 0,02971 theo đơn vị gốc.

## 4. Thảo luận và giới hạn

Ở mẫu 131, chênh lệch giữa mục tiêu và vị trí kẹp là 0,21060 theo đơn vị gốc. Một mẫu đơn lẻ chưa đủ để suy ra độ trễ hoặc lỗi động học nghịch. Ba ảnh cũng chưa chứng minh vật đã nằm ổn định trong đích suốt hai giây theo tiêu chí dự kiến.

Mẫu Cell ghi hai tay điều khiển qua VR. Dự án dùng Pedestal, chỉ điều khiển tay phải và kẹp, giữ tay trái ở home. Phải đối chiếu tên, hệ trục, giới hạn và đơn vị trên model Pedestal trước khi ánh xạ. Metadata mẫu chưa xác định đơn vị từng kênh hay chiều mở kẹp. Không coi kênh 7 là grip chuẩn hóa 0–1 và không phát trực tiếp action Cell lên Pedestal.

## 5. Kết luận

Có thể nhận diện bảy khớp phải và kẹp phải từ nhãn dữ liệu Cell. Với bộ ghi của dự án, cần lưu riêng trạng thái quan sát, lệnh thực sự áp dụng sau giới hạn và thời điểm của từng tín hiệu. Khả năng tái hiện chuyển động bằng các lệnh này trên Pedestal chưa được đánh giá.

## Phụ lục A. Môi trường và cách tái hiện

Thử nghiệm trên Ubuntu 24.04.5, Intel Core i5-1240P, Python 3.12.3, NumPy 2.2.6, PyArrow 20.0.0 và FFmpeg 6.1.1. Công cụ đọc trực tiếp Parquet và MP4 trên CPU. Chưa cài SDK LeRobot. Kiểm tra môi trường bằng pip không phát hiện xung đột. Phép thử ghi và đọc lại Parquet trong RAM bảo toàn tám số `float32` giả lập.

Từ gốc repo, nếu đã có môi trường và dữ liệu cục bộ, chạy lệnh đã kiểm chứng sau. Hai lần chạy trước cho log giống nhau.

```bash
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
```

Khi thiết lập trên máy mới, cần có Python 3.12, curl và FFmpeg. Các phiên bản thư viện được ghi trong [tệp phụ thuộc](../../tools/openarm/requirements-day01.txt).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/openarm/requirements-day01.txt
.venv/bin/python tools/openarm/day01.py --repo_id enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot --episode 0
```

Trong lần thử ban đầu, do hạn chế DNS, người thực hiện đã tải tệp bằng curl với quyền truy cập mạng và kiểm tra SHA-256 của các gói cài đặt. Chưa kiểm chứng chức năng tự tải của công cụ khi cache trống. Công cụ giả định mỗi lượt nằm trọn trong một tệp Parquet và giới hạn mỗi tệp tải theo danh mục ở 32 MB. Chế độ offline cần đủ dữ liệu trong `results/day01/`, gồm cả `tree.json`. Log và ảnh được lưu cục bộ ngoài Git.
