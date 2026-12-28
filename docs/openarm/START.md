# Phiên đầu trong VS Code

Mở đúng thư mục gốc repo dự án. Đặt AGENTS.md cạnh thư mục .git. Nếu đã có AGENTS.md, hợp nhất nội dung và giữ các quy tắc sẵn có. Kiểm tra AGENTS.override.md vì Codex ưu tiên file đó cùng cấp. Mở phiên Codex mới sau khi đặt hướng dẫn.

## Bắt đầu phiên làm việc
Đọc AGENTS.md, docs/openarm/STATUS.md và mục Ngày 01 trong docs/openarm/START.md. Tôi là Nguyễn Văn Nhất, người duy nhất phụ trách dự án. Kiểm tra repo, sau đó thực hiện bước tôi yêu cầu trong Ngày 01 trên Ubuntu CPU. Tận dụng môi trường sẵn có. Chạy kiểm chứng bằng dữ liệu thật nếu có thể, cập nhật STATUS.md và báo kết quả cùng phần còn thiếu. Chỉ làm ngày 01, chưa triển khai IK hay kết nối phần cứng.

## Ngày 01 · Tiêu chí kỹ thuật khi đọc một episode LeRobot
1. Xem git status, README, pyproject và lockfile. Có thể chạy python3 tools/openarm/preflight.py để xem hệ điều hành, dung lượng, công cụ và thư viện của interpreter hiện tại. Không suy ra gói thiếu ở toàn máy từ một interpreter.
2. Dùng môi trường riêng của repo hoặc tạo .venv phù hợp với ràng buộc Python. Cài bộ phụ thuộc tối thiểu để đọc LeRobot trên CPU theo tài liệu đúng phiên bản. Không nâng cấp hàng loạt. Xác minh bằng import, ghi lại phiên bản và lệnh.
3. Ưu tiên cache. Đọc metadata của enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot trước. Kiểm tra phiên bản định dạng, feature, shape, FPS, task và camera. Đây là dữ liệu Cell hai tay điều khiển VR, chỉ tham khảo cấu trúc. Không dùng làm kết quả của dự án, không phát thẳng lệnh Cell lên Pedestal.
4. Tìm hoặc viết công cụ nhỏ nhận repo_id, episode và chế độ offline. Chọn episode 0 nếu có, lấy frame đầu, giữa và cuối theo index thực. Giới hạn tải theo API hiện có, kiểm tra dung lượng shard video trước khi tải. Dùng một camera để xem trước. Nếu chưa tải được video, báo riêng việc đọc metadata, bảng và giải mã ảnh.
5. In timestamp, kích thước, tên trục và giá trị state/action ở cùng frame. Dựa trên metadata hoặc tài liệu nguồn để chỉ ra tay phải và gripper. Nếu thiếu nhãn, ghi chưa xác định. Kiểm tra thứ tự thời gian, độ dài và giá trị không hữu hạn. Lưu hình minh họa ba frame ở thư mục kết quả cục bộ, tránh đưa dữ liệu thô vào Git.
6. Nghiệm thu khi chạy lại được lệnh, đọc được một episode, xem được ảnh, giải thích state thực và action mục tiêu, có bảng ánh xạ đã xác minh hoặc chỉ rõ trường còn thiếu. Khi lỗi mạng, dùng cache hoặc fixture cục bộ để test logic, ghi rõ chưa kiểm chứng dataset thật. Không coi fixture là demo thành công.

## Trình tự thực hành cá nhân

Nguyễn Văn Nhất phụ trách toàn bộ quy trình. Mỗi phiên chỉ thực hiện bước được yêu cầu, giải thích kết quả và dừng để Nhất xem lại.

1. Kiểm tra môi trường CPU, dependencies và Git.
2. Cài LeRobot trên CPU và xác minh phiên bản, import.
3. Đọc metadata và episode 0 bằng SDK, đối chiếu với công cụ PyArrow hiện có.
4. Phân tích ảnh, thời gian, nhiệm vụ, bảy khớp phải và kẹp trên cùng frame.
5. Đối chiếu ba ảnh với biểu đồ state, action và chuyển động kẹp.
6. Tổng hợp phương pháp, kết quả, giới hạn và cách tái hiện vào [báo cáo duy nhất](REPORT.md).

## Các phiên sau
Đọc trạng thái hiện tại, làm tiếp bước được yêu cầu theo kế hoạch, chạy kiểm thử và ghi bàn giao. Không lặp lại bước đã kiểm chứng nếu đầu vào chưa đổi.

Nguồn: https://huggingface.co/docs/lerobot/installation · https://huggingface.co/docs/lerobot/lerobot-dataset-v3 · https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot
