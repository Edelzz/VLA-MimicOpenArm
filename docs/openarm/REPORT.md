# OpenArm Camera Mimic — Điều khiển robot mô phỏng và thu thập dữ liệu học bắt chước

**Báo cáo nghiên cứu đang cập nhật** · Người thực hiện độc lập · Nguyễn Văn Nhất

## Tóm tắt

Dự án khảo sát cách ghép ảnh, trạng thái và lệnh điều khiển để thu dữ liệu học bắt chước cho OpenArm 2.0 Pedestal trong MuJoCo. Trên 263 mẫu của một lượt gắp hộp trong bộ dữ liệu tham khảo OpenArm Cell, LeRobot SDK và PyArrow trả về cùng giá trị cho 16 kênh trạng thái và 16 kênh hành động. Tại mẫu 131, vị trí kẹp phải lệch 0,21061 so với mục tiêu theo đơn vị gốc. Kết quả này cho thấy cần lưu riêng quan sát và lệnh khi thiết kế bộ ghi. Chưa thử điều khiển Pedestal bằng D415.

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

### Đối chiếu LeRobot SDK với PyArrow và FFmpeg

LeRobot 0.7.1 kiểm tra sự hiện diện của từng video đã khai báo. Vì chỉ có video `ceiling`, công cụ tạo thư mục tạm với bản `info.json` chỉ liệt kê camera này và liên kết tới các bảng và video gốc. Metadata gốc vẫn khai báo năm camera. Bốn video còn lại chưa được kiểm tra.

Trên cả 263 mẫu của episode 0, LeRobot và PyArrow cho cùng chỉ số, nhiệm vụ và giá trị của cả hai vector 16 phần tử. Timestamp trong Parquet có kiểu `float64`, còn SDK trả về `float32`. Sai lệch tuyệt đối lớn nhất là 0,445 µs, dưới ngưỡng kiểm tra 1 µs. Đây là sai khác giữa hai cách đọc dữ liệu, không phải phép đo độ trễ điều khiển.

TorchCodec giải mã đủ 263 ảnh thành tensor `float32` có kích thước [3, 600, 960] theo thứ tự kênh màu, chiều cao, chiều rộng. Tại frame 0, 131 và 262, sai số tuyệt đối trung bình (MAE) so với PNG của FFmpeg là 0,00000 ở độ chính xác hiển thị, trên thang RGB 0–255. Ngưỡng kiểm tra cho ba ảnh là 1 mức màu.

### Chuyển động tay phải và kẹp

Trong lượt `episode_index = 0`, chỉ số `frame_index` chạy từ 0 đến 262. Khoảng thời gian trung vị giữa hai mẫu là 33,333 ms. Từ mẫu đầu đến mẫu cuối có 262 khoảng, tương ứng 8,733 s. Trường `task_index = 0` liên kết mỗi hàng với nhiệm vụ “Pick up the cube” trong `meta/tasks.parquet`.

Các kênh khớp biểu diễn cấu hình robot trong không gian khớp (*joint space*). Để biết tọa độ XYZ của đầu kẹp trong không gian Descartes (*Cartesian space*), cần mô hình hình học và phép động học thuận. Biên độ của một khớp không cho biết đầu kẹp đã đi bao xa.

**Bảng 3. Thống kê 263 frame theo đơn vị gốc của từng kênh**

Biên độ là giá trị state lớn nhất trừ giá trị nhỏ nhất trong lượt. MAE là trung bình của |action − state| tại cùng frame. P95 là phân vị 95 của độ lệch tuyệt đối này.

| Kênh phải | Biên độ | MAE | P95 | Lệch lớn nhất | Frame đỉnh |
|---|---:|---:|---:|---:|---:|
| Khớp 1 | 1,01924 | 0,02240 | 0,03350 | 0,03684 | 139 |
| Khớp 2 | 0,63670 | 0,00862 | 0,01898 | 0,02313 | 209 |
| Khớp 3 | 0,99373 | 0,00918 | 0,02844 | 0,04259 | 209 |
| Khớp 4 | 1,10737 | 0,01966 | 0,05135 | 0,06922 | 202 |
| Khớp 5 | 0,71484 | 0,01994 | 0,06316 | 0,08448 | 205 |
| Khớp 6 | 0,74869 | 0,02095 | 0,07329 | 0,11990 | 221 |
| Khớp 7 | 0,57116 | 0,00976 | 0,02676 | 0,03428 | 223 |
| Kẹp | 0,61716 | 0,08139 | 0,24262 | 0,32586 | 190 |

Khớp 4 có biên độ lớn nhất trong bảy khớp phải. Khớp 6 có độ lệch tức thời lớn nhất ở frame 221. Các thống kê chỉ mô tả lượt này, chưa xác định giới hạn cơ khí.

Lệnh kẹp tăng mạnh nhất từ frame 95 sang 96 (+0,06641). Ảnh frame 131 cho thấy hộp giữa hai ngón. Lệnh giảm mạnh nhất từ frame 185 sang 186 (−0,10329). Tại frame 190, mục tiêu đã về −0,78977 trong khi vị trí quan sát là −0,46391. Đến frame 262, hai giá trị lại gần nhau và ảnh cho thấy hộp trong khay. Các mốc này mô tả biến thiên tín hiệu, chưa xác nhận thời điểm tiếp xúc hoặc nhả vật.

### Đối chiếu hình ảnh với chuỗi chuyển động

Trình xem ngoại tuyến ghép 263 ảnh camera ceiling với thời gian của 263 hàng Parquet. Mỗi ảnh đều nằm trong dung sai 0,1 ms giữa thời điểm trình chiếu của video và thời điểm mẫu cộng mốc đầu episode. Đây là kiểm tra đồng bộ dữ liệu đã ghi. Ảnh xem trước được thu nhỏ còn 640 × 400 và nén WebP. Phép kiểm tra sai số ảnh ở trên vẫn dùng ảnh gốc.

Đường liền xanh biểu diễn vị trí quan sát, nét đứt cam biểu diễn mục tiêu. Đường tím biểu diễn độ lệch tuyệt đối. Tại frame 131, lệnh kẹp đã gần 0 nhưng state vẫn gần −0,21. Đến frame 190, mục tiêu thấp hơn state. Đường tím chỉ thể hiện độ lớn nên cần đọc cả hai đường vị trí để xác định chiều chênh lệch.

## 4. Thảo luận và giới hạn

### Từ một frame đến một mẫu học bắt chước

Với nhiệm vụ “Pick up the cube”, chọn `episode_index = 0` và `frame_index = 131`. Ở giây 4,3667, ảnh `ceiling` cho thấy hộp giữa hai ngón kẹp. Cùng hàng dữ liệu đó, `observation.state[7]` là −0,20997 và `action[7]` là 0,00063. Tính từ số gốc trước khi làm tròn, mục tiêu cao hơn vị trí quan sát 0,21061.

Trong bài toán học bắt chước hành vi (*behavior cloning*) một bước, đầu vào có thể gồm ảnh, trạng thái khớp và mô tả nhiệm vụ. Nhãn cần dự đoán là lệnh của người điều khiển. Nếu lấy trạng thái hiện tại làm nhãn, một mô hình chỉ sao chép vị trí đầu vào cũng có thể đạt sai số thấp mà chưa học cách di chuyển. MAE ở Bảng 3 đo chênh lệch mục tiêu và trạng thái của robot. Muốn đánh giá mô hình, cần so sánh hành động dự đoán với nhãn đã ghi.

### Giới hạn của phép đo

Một mẫu đơn lẻ chưa đủ để suy ra độ trễ, lực kẹp hoặc lỗi động học nghịch. Ba ảnh cũng chưa chứng minh vật đã nằm ổn định trong đích suốt hai giây theo tiêu chí dự kiến. Chưa thể suy rộng kết quả của một lượt cho cả 30 lượt hoặc đánh giá khả năng làm theo ngôn ngữ từ một nhiệm vụ duy nhất.

Mẫu Cell ghi hai tay điều khiển qua VR. Dự án dùng Pedestal, chỉ điều khiển tay phải và kẹp, giữ tay trái ở home. Phải đối chiếu tên, hệ trục, giới hạn và đơn vị trên model Pedestal trước khi ánh xạ. Metadata mẫu chưa xác định đơn vị từng kênh hay chiều mở kẹp. Không coi kênh 7 là grip chuẩn hóa 0–1 và không phát trực tiếp action Cell lên Pedestal.

## 5. Kết luận

Bảy khớp phải và kẹp phải tương ứng với chỉ số 0–7 trong mẫu Cell. Khi xây dựng bộ ghi cho Pedestal, cần gắn mỗi mẫu với mã lượt, bước vật lý, ảnh MuJoCo, trạng thái quan sát và lệnh thực sự áp dụng sau giới hạn. Ghi riêng thời điểm quan sát, áp lệnh và kết xuất ảnh để kiểm tra đồng bộ. Lưu trạng thái ban đầu cùng cấu hình mô phỏng để sau này có thể phát lại bằng lệnh. Xem [quy ước dữ liệu dự kiến](CONTRACT.md).

## Phụ lục A. Môi trường và cách tái hiện

Môi trường nghiệm thu gồm Ubuntu 24.04.5 x86_64, Intel Core i5-1240P, Python 3.12.3, FFmpeg 6.1.1, NumPy 2.2.6, PyArrow 21.0.0, LeRobot 0.7.1, PyTorch 2.9.1+cpu, torchvision 0.24.1+cpu, TorchCodec 0.9.1 và datasets 5.0.1. PyArrow được nâng từ 20 lên 21 để đáp ứng nhóm phụ thuộc `lerobot[dataset]`. Tham khảo [cách thiết lập](../../README.md) và [tệp phụ thuộc CPU](../../tools/openarm/requirements-day01.txt).

Từ thư mục gốc của repo, chạy các lệnh sau với môi trường đã cài đặt. Nếu chưa có dữ liệu, bỏ `--offline` ở lần đọc đầu tiên để tải các tệp cần thiết. Bộ đọc giả định một lượt nằm trọn trong một tệp Parquet và giới hạn tải 32 MB mỗi tệp dữ liệu.

```bash
.venv/bin/python -m pip check
.venv/bin/python tools/openarm/preflight.py --lerobot-cpu
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
.venv/bin/python tools/openarm/analyze_episode.py
.venv/bin/python tools/openarm/visualize_episode.py
```

| Kiểm tra | Kết quả quan sát |
|---|---|
| [Môi trường](../../tools/openarm/preflight.py) | Không phát hiện xung đột. Nạp được bộ đọc và giải mã, phép tính CPU đạt. |
| [Đọc Parquet](../../tools/openarm/day01.py) | 263 hàng, ảnh PNG tại frame 0, 131 và 262. |
| [Đối chiếu SDK](../../tools/openarm/check_episode.py) | 263 cặp vector khớp chính xác. Sai lệch thời gian tối đa 0,445 µs. |
| [Phân tích](../../tools/openarm/analyze_episode.py) | `episode-0-stats.csv` có 16 kênh. Tám hàng tay phải khớp Bảng 3. |
| [Trực quan hóa](../../tools/openarm/visualize_episode.py) | `episode-0.html` chứa 263 ảnh và tám kênh tay phải. |

Kiểm tra lần đầu từ thư mục trống đã tải thành công khoảng 17 MiB. Sau một lần tải video bị treo, công cụ được bổ sung giới hạn thời gian kết nối và tải. Trong lần kiểm tra tiếp theo, video, bảng dữ liệu chuyển động, ba ảnh và log trùng với bản lưu. Bộ dữ liệu trên nhánh `main` có thể thay đổi theo thời gian.

Lần chạy ngoại tuyến trong thư mục tạm chỉ dùng bản sao metadata, Parquet, video và `tree.json` làm đầu vào. Ba ảnh PNG, CSV và HTML tạo lại trùng từng byte với các tệp đã lưu trong `results/day01/`. Phép kiểm tra này dùng lại môi trường Python hiện có. Chưa thử cài lại từ đầu trên máy khác.
