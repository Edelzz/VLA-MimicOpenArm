# Giao diện Vision, Robotics và bộ ghi

Các kiểu Python nằm trong [interfaces.py](../../tools/openarm/interfaces.py). A và B dưới đây chỉ vai trò giao tiếp. Nguyễn Văn Nhất hiện phụ trách cả hai mô-đun.

## A · Vision → B · Robotics

`HandCommand` dùng các trường sau.

| Trường | Kiểu | Quy ước |
|---|---|---|
| t_capture | float | Giây trên đồng hồ monotonic của máy tại lúc nhận frame |
| xyz_camera_m | tuple 3 float hoặc None | Điểm đại diện tay, mét, X phải, Y xuống, Z ra xa camera |
| grip | float hoặc None | 0 đóng, 1 mở, nội suy trong khoảng này |
| valid | bool | Đủ dữ liệu vị trí và chụm ngón |
| confidence | float | Điểm tin cậy 0–1 theo tracker, cần hiệu chỉnh riêng |
| tracker | str | Tên nguồn, ví dụ mediapipe, apriltag hoặc synthetic |

Hai mẫu giả lập liên tiếp, mỗi dòng là một đối tượng JSON. Khi đọc JSON, đổi mảng XYZ thành tuple.

```jsonl
{"t_capture":12.35,"xyz_camera_m":[0.04,-0.02,0.54],"grip":0.8,"valid":true,"confidence":0.91,"tracker":"synthetic"}
{"t_capture":12.38,"xyz_camera_m":null,"grip":null,"valid":false,"confidence":0.0,"tracker":"synthetic"}
```

Khởi tạo `HandInput` với cấu hình retargeting, độ mở ban đầu, `max_age_s` và `min_confidence`. Gọi `update(command, now_s)` mỗi tick, truyền None khi thiếu frame. Dùng `time.monotonic()` cho cả hai mốc. Lọc mẫu trùng hoặc đến muộn. Khi mất dấu, quá hạn, thiếu dữ liệu, điểm thấp hoặc giá trị sai, giữ mục tiêu và kẹp. Mẫu hợp lệ đầu tiên lúc bắt đầu, nối lại hoặc đổi tracker đặt mốc tay tại vị trí hiện tại và mốc robot tại mục tiêu đang giữ. Từ mẫu tiếp theo mới cập nhật XYZ và grip. Ngưỡng 0,2 s và 0,7 là cấu hình thử nghiệm, chưa được tối ưu.

### Webcam RGB trên mặt phẳng ảo

Từ Day 16, nguồn thu chính là webcam RGB laptop với `mediapipe_plane`. Không yêu cầu D415. Ở mỗi seed, kẹp mở và đi đến cùng điểm trung tính (0,320 / −0,235 / 0,410) m trong hệ world trước khi nhận lệnh tay. Pha chuẩn bị không dùng tọa độ hộp hay đích để căn chỉnh. Chỉ tính các lượt chính thức do người điều khiển tự tiếp cận, gắp, chuyển và thả. Loại lượt pilot, tự căn chỉnh, kịch bản, giả lập tín hiệu và replay khỏi thống kê chính thức.

Nguồn `mediapipe_plane` dùng tâm 5 landmark 0, 5, 9, 13, 17 đã chiếu qua nội tại webcam sau khi khử méo. Giao điểm của tia nhìn với mặt phẳng Z = 0,5 m là tọa độ điều khiển quy ước, không phải độ sâu đo được. One Euro Filter xử lý XYZ, sau đó ánh xạ với scale của đợt thu (0,5 hoặc 0,7). Trong Day 16, X robot cố định, Y robot ngược X ảnh và Z robot ngược Y ảnh. Webcam điều khiển hai trục trong mô phỏng.

Từ Day 17, tiếp tục đợt 0,7 với `input_mode=webcam_keyboard`. Phím ↑/↓ trong viewer MuJoCo thay đổi X world ±5 mm mỗi sự kiện, giới hạn 310–330 mm. X bắt đầu ở 320 mm. Mỗi lần nhận mẫu tay, cộng các bước phím còn hạn 0,2 s. Khi mất dấu, đặt lại mốc, mẫu quá hạn hoặc IK lỗi, bỏ bước phím và giữ lệnh hợp lệ gần nhất. Không đổi schema HandCommand. Trong 0.json, `depth_events` lưu [sim_step, số bước yêu cầu có dấu, trạng thái xử lý, X mục tiêu sau xử lý (m)] khi số bước khác 0. Phân biệt các lượt X cố định Day 16 với các lượt có bàn phím khi phân tích.

Với nguồn này, `confidence` là cờ chất lượng nhị phân (1 khi đủ điều kiện, 0 khi thiếu), không phải xác suất do MediaPipe trả về. Từ chối mẫu khi mất tay, điểm cần thiết ra ngoài ảnh, bề rộng lòng bàn tay dưới 25 px hoặc chưa xác định trạng thái chụm. Bản thử dùng tuổi tối đa 0,2 s và ngưỡng chất lượng 0,7. Mẫu đầu sau mất dấu đặt lại mốc và giữ kẹp. Dấu thời gian lấy từ đồng hồ monotonic ngay khi đọc frame xong.

### RGB-D căn theo ảnh màu

Nguồn `mediapipe_d415` dùng cùng tâm tay, kiểm tra landmark và confidence nhị phân như webcam. Tại tâm làm tròn đến pixel, lấy trung vị cửa sổ 5×5 nếu có ít nhất 13 giá trị hữu hạn dương theo mét. Dùng nội tại ảnh màu và RealSense SDK để chuyển pixel tâm cùng độ sâu sang XYZ, sau đó lọc One Euro. Thiếu depth, sai kích thước hoặc mất tay trả `valid=False`, `confidence=0`, XYZ và grip bằng `None`. Không thay depth thiếu bằng Z ảo. Thử nghiệm với nội tại và depth tạo sẵn dùng `tracker="synthetic"`. Chưa kiểm chứng trên D415 thật.

## B · Robotics → A · Bộ ghi

`RobotSample` chứa bản sao dữ liệu tại bước vật lý `sim_step` (int từ 0) của lượt `episode_id` (str). Ba vector NumPy float64 có 8 phần tử theo thứ tự khớp phải 1–7 rồi kẹp. Ghi tên và đơn vị thực theo model trong cấu hình lượt.

| Trường | Kiểu | Quy ước |
|---|---|---|
| qpos | ndarray (8,) | Vị trí quan sát, radian cho khớp |
| qvel | ndarray (8,) | Vận tốc, radian/giây cho khớp |
| action | ndarray (8,) | Mục tiêu vị trí đã áp dụng sau giới hạn, radian cho khớp |
| rgb | ndarray uint8 (H,W,3) | Ảnh RGB từ MuJoCo của trạng thái tại sim_step |
| t_obs, t_action, t_rgb | float | Giây monotonic khi đọc trạng thái, áp lệnh và render ảnh |

Đọc trạng thái trước khi áp lệnh. Gắn ảnh với bước vật lý đã dùng để render. Độ trễ từ nhận ảnh đến áp lệnh là `t_action - t_capture` của đúng mẫu đã dùng. Giữ timestamp thiết bị và thời gian mô phỏng riêng. Giữ lệnh tay trái ở home.

Trên V2 Pedestal (openarm-mujoco 3.1.0), `right_finger1_ctrl` nhận lệnh vị trí trong [−0,7854, 0,4] rad. Dùng `ctrl = −0,7854 × grip` rad cho chuyển động không tải, từ 0 rad (đóng) tới −0,7854 rad (mở). Nội suy theo góc, không giả định khe hở tuyến tính theo lệnh.
- Metadata phụ gồm seed, trạng thái đầu đủ để reset, phiên bản model, cấu hình điều khiển, timestep, pose vật và đích, mã phương pháp, lý do lỗi. Không chèn tùy tiện vào schema chuẩn. Ánh xạ bằng episode_id.

### Ví dụ tích hợp hai chiều

Trong ví dụ giả lập, Vision gửi mẫu hợp lệ ở 12,35 s. Nếu đây là mẫu đầu tiên, Robotics lấy mốc và giữ kẹp. Mẫu mất dấu ở 12,38 s tiếp tục giữ mục tiêu. Khi tay trở lại, mẫu đầu đặt lại mốc. Mẫu tiếp theo mới tạo lệnh chuyển động.

Bộ ghi có thể nhận mẫu thử sau từ Robotics. Các vector bằng 0 và ảnh 2 × 3 chỉ dùng để kiểm tra kiểu và kích thước.

```python
import numpy as np
from tools.openarm.interfaces import RobotSample

sample = RobotSample(
    episode_id="synthetic", sim_step=0,
    t_obs=12.40, t_rgb=12.43, t_action=12.42,
    qpos=np.zeros(8), qvel=np.zeros(8), action=np.zeros(8),
    rgb=np.zeros((2, 3, 3), dtype=np.uint8),
)
```

Khi tích hợp, lưu liên kết giữa lệnh được áp dụng và mẫu tay nguồn theo mã lượt và bước vật lý. Nếu lệnh ở 12,42 s dùng mẫu tay nhận lúc 12,40 s thì độ trễ là 20 ms. Với lệnh giữ do mất dấu, đánh dấu trạng thái giữ riêng. Cần xác nhận điểm đại diện bàn tay, ngưỡng tin cậy từng tracker, thời hạn mẫu, tên và đơn vị kênh kẹp trước khi ghi chính thức.

### Ánh xạ RobotSample sang OpenArm Dataset 0.4.0

Quy ước cho bộ ghi MuJoCo, đối chiếu [gói 0.4.0](https://pypi.org/project/openarm-dataset/0.4.0/). Dùng metadata.yaml ở gốc. Mỗi đường dẫn dưới đây thuộc episodes/<id>/ với ID số. Giữ nguyên RobotSample trong bộ nhớ.

| Dữ liệu đích | Nguồn và thời điểm |
|---|---|
| obs/arms/right/state.parquet | timestamp từ t_obs, qpos và qvel đo trước lệnh |
| action/arms/right/state.parquet | timestamp từ t_action, cột qpos lấy từ action đã ghi vào ctrl sau IK, bù và giới hạn |
| cameras/scene/<timestamp>.jpeg | Ảnh RGB MuJoCo 320×180, tên file dùng t_rgb đổi sang Unix ns |

Mỗi vector lưu thành danh sách 8 float32 theo thứ tự J1–J7, finger1. Trong bộ nhớ dùng float64. Tra theo RIGHT_JOINTS, RIGHT_MOTORS và kiểm tra liên kết actuator với joint. Kênh cuối dùng rad hoặc rad/s của ngón 1. Không ghi grip chuẩn hóa thay góc, không tạo qtorque giả.

Bắt đầu tại sim_step 0 sau reset, trước mọi bước chuẩn bị. Tại bước k, sao chép qpos và qvel, đặt hoặc áp lại ctrl và chép lệnh thực, cập nhật FK trên bản sao và render nếu đến lịch ảnh, cuối cùng mới mj_step. Không tiến vật lý giữa quan sát và ảnh cùng bước. Ghi trạng thái và lệnh từng bước 1 ms kể cả khi giữ lệnh. Ghi ảnh mỗi 100 bước (10 Hz mô phỏng) và tại trạng thái cuối, không tạo action tương lai cho trạng thái kết thúc.

Parquet dùng timestamp[ns]. Lấy cặp mốc Unix và monotonic tại đầu lượt, đổi từng thời điểm bằng Unix₀ + (monotonic − monotonic₀) theo ns. Lưu riêng bảng liên kết theo episode_id, sim_step, thời gian mô phỏng và các mốc monotonic gốc ngoài schema chuẩn. Tần số theo thời gian mô phỏng có thể khác tốc độ máy khi render. Không ghép ảnh theo số dòng hoặc suy bước vật lý từ đồng hồ máy.

Trong mỗi thư mục lượt thử, dataset/ chứa dữ liệu chuẩn. Tệp 0.json lưu cấu hình, trạng thái mjSTATE_INTEGRATION sau reset, đồng hồ, các pha, kết quả và lý do lỗi của episode 0. Tệp 0.npz lưu sim_step và t_obs dài N+1, t_action và ctrl64 dài N, rgb_step và t_rgb theo ảnh. Tính thời gian mô phỏng bằng sim_step × dt_s. Mỗi lần chạy có trial_id riêng.

### Nhãn kết quả cho lượt ghi mới từ Day 13

Mỗi thư mục results/day13/scripted-<mã thời gian> có một episode "0". Dùng cặp trial_id và episode_id để phân biệt lượt. Trường success trong dataset/metadata.yaml và 0.json lấy cùng một kết quả. Tệp 0.json bổ sung failure_reason, controller_error và score. Kết quả vật lý trong score.reason tách riêng lỗi dừng kịch bản. Mã LIFT_INSUFFICIENT, NOT_RELEASED, OUTSIDE_GOAL, NOT_TABLE_ONLY và STABILITY_TIMEOUT lần lượt chỉ thiếu độ nâng, còn tiếp xúc má, vượt biên, thiếu điều kiện chỉ chạm mặt bàn và hết thời gian ổn định. TRIAL_ABORTED hoặc INCOMPLETE_SCORE ngăn ghi thành công nếu quá trình bị ngắt hoặc thiếu bước chấm.

Trong score, max_lift_mm đo từ mặt bàn khi hai má cùng tiếp xúc sau lần tựa bàn đầu tiên. stable_s là thời gian liên tục hiện tại, resets đếm cửa sổ bị hủy. support_step, lift_step, release_step và stable_start là chỉ số bước của các mốc, dùng null nếu chưa có. Tiếp xúc lại với má sẽ xóa mốc nhả. Sau rút tay, tiếp tục theo dõi tối thiểu 2 s và tối đa 4 s mô phỏng để cho phép lập lại cửa sổ. Lượt bị dừng sớm vẫn lưu dữ liệu đã thu và lỗi điều khiển.

## Kiểm thử và nghiên cứu
- Kịch bản → bàn phím → mimic. Hai cách tracking là MediaPipe + depth và AprilTag có hiệu chuẩn lệch tới cùng điểm bàn tay. Cố định cách nhận chụm ngón, đường đi và điều kiện. Ghi số lần, sai số 3D tại điểm chuẩn độc lập, độ rung, tỷ lệ mất dấu, độ trễ nhận frame tới áp lệnh, sai số IK và pha lỗi. Dùng mm, ms, trung vị và p95. Tách dữ liệu thử khỏi đợt chính thức.
- Với hộp cạnh 60 mm, chỉ công nhận nâng sau khi hộp từng tựa mặt bàn trong lượt hiện tại, sau đó cả hai má phải tiếp xúc hộp và điểm thấp nhất của hộp cách mặt bàn ít nhất 50 mm. Không tính độ cao thả rơi lúc reset.
- Sau nâng, kiểm tra nhả bằng việc hộp không còn tiếp xúc với kẹp. Trong 2 s mô phỏng liên tục, hộp chỉ được tiếp xúc với table_top, mọi mép chiếu nằm trong goal (khoảng dư nhỏ nhất ≥ 0), tâm lệch tối đa 1 mm và hướng quay lệch tối đa 1° so với đầu khoảng đo. Kiểm tra từng bước, vi phạm thì tính lại thời gian. Không teleport hay gắn cứng vật. Đổi vị trí hộp và đích. Test âm gồm đẩy vào đích, rơi sớm và chưa nhả kẹp.
- Nhật ký mỗi lần gồm trial_id, phase, operator, method, scene_seed, layout, commit, success, failure_reason, error_mm, latency_ms, valid, replay_ok, episode_id, notes. Ghi cả thất bại hợp lệ. Dừng nếu n >= 20 và 10 * successes < 3 * n. Test 5/20 dừng, 6/20 tiếp tục, 6/21 dừng. Kiểm tra sau từng lượt từ lượt 20. Đợt mới dùng Motion Scale 0,7 và tính riêng từ seed 16001. Dừng thu khi đủ 10 demo thành công, kể cả khi chưa đến lượt 20. Giữ riêng đợt đối chiếu 0,5.
- Kiểm tra bằng openarm-dataset-validate, chuyển LeRobot và đọc lại. Khôi phục trạng thái đầu, áp lại action theo bước vật lý và so sánh quỹ đạo, kết quả, sai khác vị trí cuối. Phát video hoặc đặt trực tiếp qpos không chứng minh replay. Ghi rõ số demo đã kiểm tra và số replay thành công.
- Khảo sát A live shadowing, B bắt chước theo vật, C học từ sửa lỗi. A, B, C là mã phương pháp nghiên cứu. Mỗi tuần báo cáo chạy thật 30 phút. Nếu vướng quá một ngày, ghi cách tái hiện và nêu rõ hỗ trợ cần thiết trong STATUS.md. Nộp khảo sát 2–3 trang tuần 1, repo có README, nguồn và giấy phép, dataset, báo cáo cuối tối đa 5 trang và demo 10 phút. Trả lời độ chính xác camera, dữ liệu cần ghi, nguyên nhân lỗi lớn nhất và lựa chọn tiếp theo.
- Nguồn: https://github.com/enactic/openarm_mujoco · https://github.com/enactic/openarm_dataset · https://docs.openarm.dev/dataset/
