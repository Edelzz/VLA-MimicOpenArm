# Phiên đầu trong VS Code

Mở đúng thư mục gốc repo nhóm. Đặt AGENTS.md cạnh thư mục .git. Nếu đã có AGENTS.md, hợp nhất nội dung và giữ các quy tắc sẵn có. Kiểm tra AGENTS.override.md vì Codex ưu tiên file đó cùng cấp. Mở phiên Codex mới sau khi đặt hướng dẫn.

## Prompt cho B
Đọc AGENTS.md, docs/openarm/STATUS.md và mục Ngày 01 trong docs/openarm/START.md. Tôi là Nguyễn Văn Nhất, thành viên B. Kiểm tra repo, sau đó thực hiện Ngày 01 trên Ubuntu CPU. Tận dụng môi trường sẵn có. Chạy kiểm chứng bằng dữ liệu thật nếu có thể, cập nhật STATUS.md và báo kết quả cùng phần còn thiếu. Chỉ làm ngày 01, chưa triển khai IK hay kết nối phần cứng.

## Ngày 01 · Đọc một episode LeRobot
1. Xem git status, README, pyproject và lockfile. Có thể chạy python3 tools/openarm/preflight.py để xem hệ điều hành, dung lượng, công cụ và thư viện của interpreter hiện tại. Không suy ra gói thiếu ở toàn máy từ một interpreter.
2. Dùng môi trường riêng của repo hoặc tạo .venv phù hợp với ràng buộc Python. Cài bộ phụ thuộc tối thiểu để đọc LeRobot trên CPU theo tài liệu đúng phiên bản. Không nâng cấp hàng loạt. Xác minh bằng import, ghi lại phiên bản và lệnh.
3. Ưu tiên cache. Đọc metadata của enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot trước. Kiểm tra phiên bản định dạng, feature, shape, FPS, task và camera. Đây là dữ liệu Cell hai tay điều khiển VR, chỉ tham khảo cấu trúc. Không dùng làm thành tích nhóm, không phát thẳng lệnh Cell lên Pedestal.
4. Tìm hoặc viết công cụ nhỏ nhận repo_id, episode và chế độ offline. Chọn episode 0 nếu có, lấy frame đầu, giữa và cuối theo index thực. Giới hạn tải theo API hiện có, kiểm tra dung lượng shard video trước khi tải. Dùng một camera để xem trước. Nếu chưa tải được video, báo riêng việc đọc metadata, bảng và giải mã ảnh.
5. In timestamp, kích thước, tên trục và giá trị state/action ở cùng frame. Dựa trên metadata hoặc tài liệu nguồn để chỉ ra tay phải và gripper. Nếu thiếu nhãn, ghi chưa xác định. Kiểm tra thứ tự thời gian, độ dài và giá trị không hữu hạn. Lưu hình minh họa ba frame ở thư mục kết quả cục bộ, tránh đưa dữ liệu thô vào Git.
6. Nghiệm thu khi chạy lại được lệnh, đọc được một episode, xem được ảnh, giải thích state thực và action mục tiêu, có bảng ánh xạ đã xác minh hoặc chỉ rõ trường còn thiếu. Khi lỗi mạng, dùng cache hoặc fixture cục bộ để test logic, ghi rõ chưa kiểm chứng dataset thật. Không coi fixture là demo thành công.

## Prompt cho A
Tôi là thành viên A. Đọc AGENTS.md, CONTRACT.md và dòng ngày tương ứng trong ROADMAP.md. Dùng chung môi trường và công cụ đọc dữ liệu của nhóm nếu có. Ngày 01 hãy kiểm tra camera, FPS, timestamp, prompt của một episode mẫu, ghi kết quả để đối chiếu với B. Không thay đổi module điều khiển của B.

## Các phiên sau
Đọc trạng thái hiện tại, làm tiếp phần còn thiếu của B theo kế hoạch, chạy kiểm thử và ghi bàn giao. Không lặp lại bước đã kiểm chứng nếu đầu vào chưa đổi.

Nguồn: https://huggingface.co/docs/lerobot/installation · https://huggingface.co/docs/lerobot/lerobot-dataset-v3 · https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot
