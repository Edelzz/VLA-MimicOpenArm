# OpenArm Camera Mimic | Hướng dẫn cho Codex

## Trước khi sửa
- Trao đổi bằng tiếng Việt. Giữ thuật ngữ tiếng Anh với giải nghĩa ngắn khi cần. Người dùng là Nguyễn Văn Nhất, người duy nhất triển khai dự án, có nền tảng Unreal Engine và đang học Robotics.
- Mỗi phiên đọc docs/openarm/STATUS.md, kiểm tra git status --short và hướng dẫn cục bộ trong thư mục sắp sửa. Chỉ tra mục ngày tương ứng trong docs/openarm/ROADMAP.md. Đọc docs/openarm/CONTRACT.md khi xử lý giao tiếp, dữ liệu hoặc đánh giá. Lệnh cụ thể của người dùng quyết định phạm vi phiên.
- Kiểm tra cấu trúc, README, môi trường và lockfile hiện có. Tái sử dụng module, test và kết quả đã có. Giữ nguyên các thay đổi có sẵn ngoài phạm vi yêu cầu. Nếu repo đã có cấu trúc riêng, ánh xạ nhiệm vụ vào đó. Không tạo thêm project con hay bản sao mã upstream.
- Triển khai từng bước theo yêu cầu của Nhất. Giải thích nguyên lý trước khi làm, báo kết quả và chờ yêu cầu tiếp tục sau mỗi bước. Nếu mô-đun đầu vào chưa có, dùng dữ liệu giả được đánh dấu rõ. Ghi thay đổi giao diện giữa các mô-đun vào CONTRACT.md. Chỉ sửa phần liên quan yêu cầu.
- Cuối phiên chạy kiểm thử phù hợp. Nếu có tiến triển, cập nhật STATUS.md ngắn gọn bằng kết quả thật, lệnh tái hiện, trở ngại và bước kế tiếp. Phân biệt đã chạy, chưa chạy, thiếu thiết bị. Báo file đổi và cách kiểm chứng. Không ghi thành công dựa trên kế hoạch. Duy trì một báo cáo theo chủ đề trong docs/openarm/REPORT.md. Không tự commit, push hay đăng dữ liệu.

## Phạm vi bắt buộc
- Nguyễn Văn Nhất thực hiện độc lập, kế hoạch 4 tuần. D415 quan sát tay người, OpenArm 2.0 hai tay gắn trụ Pedestal chỉ dùng tay phải và gripper trong MuJoCo. Không có leader arm. Dùng model chính thức enactic/openarm_mujoco, kiểm tra đường dẫn V2 Pedestal và tên joint theo phiên bản cài đặt. Ưu tiên điều khiển vị trí. Giữ tay trái ở home.
- CHỈ MÔ PHỎNG. Không bật động cơ, nối CAN, khởi chạy driver hay gửi lệnh tới robot thật. Chỉ ghi hình người đã đồng ý. Không đăng hình người, token, dataset hoặc file riêng tư lên Git/Hub. Dùng ảnh MuJoCo cho observation của robot.
- Đích là 20 demo gắp–đặt thành công có thay đổi vị trí hộp và đích. Lưu tất cả lần hỏng kèm lý do. Từ lần thử chính thức thứ 20 trở đi, dừng thu ngay nếu tỷ lệ tích lũy dưới 30%. Khi đó phân tích và báo số thực tế. Không tính chạy thử, script, replay hoặc demo có hỗ trợ vào kết quả mimic thuần.
- Bản gốc theo openarm-dataset, qua validator, replay bằng action và chuyển được sang LeRobot. Bắt đầu bằng đọc dataset LeRobot mẫu. Mục tiêu dài hạn học vật mới từ 1–5 demo nằm ngoài nghiệm thu bốn tuần.
- Nhất phụ trách D415, hai phương pháp tracking, hiệu chuẩn camera, pinch, ghi dataset, validate và convert. Nhất cũng đảm nhiệm ánh xạ tọa độ, IK, điều khiển, cảnh, sensor mô phỏng, chấm điểm, replay và README. Nhất tự tích hợp hệ thống, thu dữ liệu, phân tích và viết báo cáo.
- Laptop Ubuntu 24.04, i5-1240P, RAM 16 GB, Intel Iris Xe. Ưu tiên CPU, Python trong môi trường riêng, không cài CUDA. Tách vật lý khỏi render, đo hiệu năng trước khi tăng độ phân giải. Không cần D415 cho ngày 01.
