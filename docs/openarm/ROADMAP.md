# Lịch 4 tuần · kế hoạch, chưa phải kết quả

Nguyễn Văn Nhất tự thực hiện cả hai bước trong mỗi ngày theo thứ tự dưới đây. Kiểm tra minh chứng trước khi chuyển mốc. Xem [tiến độ thực tế](STATUS.md) và cập nhật [báo cáo nghiên cứu](REPORT.md) theo chủ đề.

## Tuần 1

### Ngày 01 · Đọc LeRobot
1. Tạo môi trường Python riêng. Mở một episode mẫu, liệt kê camera, FPS, task và timestamp.
2. Đọc state và action cùng frame. Xác định thứ tự khớp, gripper và khác biệt giữa Cell và Pedestal.
- Minh chứng — Giải thích ảnh, thời gian, state và action của frame 131 trong episode 0 và lưu bảng ánh xạ trường dữ liệu.

### Ngày 02 · Chọn phương pháp
1. Khảo sát MediaPipe + depth và AprilTag trên mu bàn tay. Nêu yêu cầu hiệu chuẩn và nguy cơ che khuất.
2. So sánh điều khiển trực tiếp, bắt chước theo vật và học qua sửa lỗi. Tạo HandCommand giả lập.
- Minh chứng — Chốt hệ trục, đơn vị, cách đo trễ và ví dụ lệnh hợp lệ, mất tay.

### Ngày 03 · Dựng môi trường
1. Đọc RGB từ webcam laptop và đo FPS. D415 và căn depth theo ảnh màu là hướng mở rộng khi có thiết bị.
2. Nạp OpenArm 2.0 Pedestal trong MuJoCo. Liệt kê joint, actuator và giới hạn. Đặt tay trái ở home.
- Minh chứng — Trình diễn ảnh webcam. Reset cảnh và xác nhận đúng tay phải.

### Ngày 04 · Kiểm tra đầu vào
1. Dùng MediaPipe trên webcam RGB, hiển thị 21 landmark, tâm lòng bàn tay (u, v) theo pixel và trạng thái mất tay. XYZ theo mét cần hiệu chuẩn riêng.
2. Dùng phím thay đổi nhỏ mục tiêu từng khớp phải. Thử mở, đóng kẹp và ghi vị trí thực.
- Minh chứng — Log một đoạn chuyển động và xác nhận đúng chiều điều khiển.

### Ngày 05 · Chốt thiết kế
1. Ước lượng vị trí AprilTag bằng kích thước thật và thông số camera. Thử che marker rồi đưa lại.
2. Tính vị trí tâm kẹp bằng động học thuận. Nhận chuỗi lệnh giả và kiểm tra lệnh quá hạn.
- Minh chứng — Nộp khảo sát 2–3 trang, kế hoạch, lựa chọn có lý do và giao diện giữa các mô-đun.

## Tuần 2

### Ngày 06 · Hiệu chuẩn
1. Đánh dấu các điểm chuẩn trên bàn, xác định gốc và chiều trục. Dành riêng điểm kiểm tra.
2. Ánh xạ dịch chuyển từ tư thế trung tính sang vùng với tới. Cố định hướng gắp từ trên xuống.
- Minh chứng — Dịch tay lần lượt theo ba trục và đối chiếu dấu, tỉ lệ, sai số.

### Ngày 07 · Điều khiển XYZ
1. So sánh tín hiệu thô và One Euro Filter khi đứng yên, di chuyển chậm và nhanh.
2. Giải động học nghịch bằng Jacobian có giảm chấn. Giới hạn bước, xử lý ngoài tầm với.
- Minh chứng — Vẽ hoặc ghi XYZ đích và thực. Mất tín hiệu thì giữ mục tiêu, không tự nhả kẹp.

### Ngày 08 · So sánh tracking
1. Thử hai cách trên cùng đường đi, cùng điểm chuẩn và cùng số lần lặp. Bù lệch marker tới điểm đại diện tay.
2. Dựng bàn, hộp cạnh 6 cm và vùng đích. Kiểm tra độ mở kẹp, va chạm và vùng với tới.
- Minh chứng — Bảng sai số, rung, mất dấu và độ trễ cho từng cách. Chọn cách thử chính.

### Ngày 09 · Thử gắp độc lập
1. Chuẩn hóa khoảng cách ngón cái–trỏ theo kích thước bàn tay. Dùng hai ngưỡng đóng và mở để tránh rung lệnh.
2. Viết kịch bản tiếp cận, hạ, kẹp, nâng, chuyển, thả và rút. Kiểm tra tiếp xúc thật trong mô phỏng.
- Minh chứng — Có log đóng mở và kết quả gắp bằng kịch bản. Tách lỗi vật lý khỏi lỗi camera.

### Ngày 10 · Ghép hệ thống
1. Phát HandCommand liên tục, nhận lệnh trong mô phỏng, chạy IK và xuất RobotSample.
2. Ghi thử ảnh MuJoCo, state, action và thời điểm. Đo tốc độ mô phỏng khi vừa render vừa ghi.
- Minh chứng — Demo trực tiếp robot đi theo tay. Mở lại đoạn đã ghi và chỉ ra một mẫu đồng bộ.

## Tuần 3

### Ngày 11 · Tinh chỉnh kẹp
1. Thử giữ tay đứng yên khi chụm ngón. Đếm đóng nhầm, mở nhầm và mất dấu.
2. Thử kẹp ở nhiều vị trí, theo dõi trượt và xuyên vật. Mỗi lần chỉ đổi một tham số vật lý.
- Minh chứng — Ghi cấu hình chọn và kết quả trước, sau. Không gắn cứng vật vào kẹp.

### Ngày 12 · Ghi một episode
1. Xuất trạng thái thực, lệnh đã áp dụng, ảnh và trạng thái đầu cảnh. Lưu timestep và cấu hình.
2. Tạo bộ ghi OpenArm Dataset. Gắn mã lần thử, prompt, camera và mốc bắt đầu, kết thúc.
- Minh chứng — Đọc lại một episode, kiểm tra số mẫu, timestamp tăng và đúng thứ tự khớp.

### Ngày 13 · Chấm kết quả
1. Tự động phát hiện nâng vật, thả đúng vùng và đứng yên. Thử cả đẩy hộp vào đích và rơi giữa đường.
2. Ghi success, lý do hỏng, phương pháp và điều kiện thử. Giữ nguyên các lần thất bại.
- Minh chứng — Đối chiếu nhãn tự động với video. Đẩy hộp vào đích không được tính là gắp.

### Ngày 14 · Kiểm tra dữ liệu
1. Chạy validator OpenArm, chuyển LeRobot v3.0. Đọc lại frame đầu, giữa và cuối để đối chiếu.
2. Khôi phục trạng thái đầu rồi phát lại action theo bước vật lý. So sánh vị trí cuối và kết quả gắp.
- Minh chứng — Lưu log validator, kết quả chuyển đổi và bảng so sánh lần gốc với replay.

### Ngày 15 · Chạy thử toàn bộ
1. Vận hành camera, kiểm tra chất lượng ảnh và độ lệch thời gian khi ghi liên tục.
2. Chạy cảnh bằng tay người, reset rồi replay. Tách lỗi tracking, bộ điều khiển, vật lý và bộ ghi.
- Minh chứng — Có một demo thành công được ghi, phát lại đúng và đọc được bằng LeRobot. Nếu chưa đạt, ưu tiên sửa trước khi thu chính thức.

## Tuần 4

### Ngày 16 · Bắt đầu thu
1. Chốt phương pháp, người thao tác và ngưỡng. Khóa phiên bản code, tạo danh sách seed và bố trí.
2. Kiểm tra từng lần reset và ghi các lượt theo thứ tự đã định, kể cả lần hỏng.
- Minh chứng — Thu đến 10 demo thành công ở scale 0,7. Nếu chưa đủ, áp dụng quy tắc dừng từ lượt 20.

### Ngày 17 · Quyết định tiếp tục
1. Tính tỷ lệ thành công và thống kê theo phương pháp, bố trí, mất tracking.
2. Kiểm tra replay và phân loại nguyên nhân theo pha tiếp cận, kẹp, nâng, thả.
- Minh chứng — Nếu dưới 30% sau ít nhất 20 lần thì dừng thu. Khi đủ 10 demo thành công, dừng thu và chuyển sang kiểm tra.

### Ngày 18 · Hoàn tất thí nghiệm
1. Nếu tiếp tục, thu các bố trí còn thiếu. Nếu dừng, phân tích lỗi theo độ sâu và che khuất.
2. Nếu tiếp tục, replay các demo. Nếu dừng, đối chiếu với kịch bản và log IK của cùng bố trí.
- Minh chứng — Bảng tổng hợp kết quả thực tế, số demo hợp lệ và số lỗi theo nhóm. Giữ cả dữ liệu xấu.

### Ngày 19 · Đóng gói
1. Validate toàn bộ, kiểm tra bản LeRobot, tổng hợp số liệu camera và viết phần dữ liệu.
2. Thử chạy từ README trong môi trường sạch. Viết phần mô phỏng, replay và giới hạn.
- Minh chứng — Tái hiện từ README trong môi trường sạch và ghi lại lệnh đã kiểm chứng. Chốt báo cáo tối đa 5 trang và danh mục giấy phép.

### Ngày 20 · Trình bày
1. Giới thiệu phương pháp, điều khiển bằng camera và mở dữ liệu một episode.
2. Trình diễn MuJoCo, replay, phân tích lỗi lớn nhất và đề xuất bước tiếp theo.
- Minh chứng — Demo 10 phút. Bàn giao Git, README, dữ liệu, log, báo cáo và giải trình nếu dừng sớm.
