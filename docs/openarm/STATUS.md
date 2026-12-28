# Tiến độ cá nhân · Nguyễn Văn Nhất · 28/12/2026

**Day 03 · Hoàn thành 4/4 bước mô phỏng** · Dùng lại Python 3.12.3 trong `.venv`. Cài lại bằng `.venv/bin/python -m pip install mujoco==4.2.0 openarm-mujoco==3.1.0`. Đã import cả hai gói và xác nhận phiên bản. `.venv/bin/python -m pip check` không báo lỗi.

- `.venv/bin/python tools/openarm/view_pedestal.py --headless` nạp `.venv/share/openarm_mujoco/v2/pedestal/pedestal.xml` (position.xml), khởi tạo home ID 0, chạy 100 bước × 0,001 s = 0,1 s.
- `.venv/bin/python tools/openarm/view_pedestal.py` đã khởi chạy ngoài sandbox vì sandbox không mở được :0. Render riêng thành công RGB 320×240. Nhất xác nhận thấy robot hai tay. Viewer thoát mã 0. MuJoCo cảnh báo prefix rỗng khi lưu model, chưa xuất XML.
- `.venv/bin/python tools/openarm/view_pedestal.py --check-home` đạt. Tay phải qpos 9–17, ctrl 8–15, hai ngón dùng chung một actuator qua ràng buộc joint. Reset bằng API khôi phục qpos, ctrl, qvel và time của cả model đúng keyframe home. Đã chạy lại cả hai chế độ kiểm thử và 8/8 unit test hiện có đều đạt. Xem [bảng giới hạn](REPORT.md#kiểm-chứng-openarm-v2-pedestal).
- Đã chọn ba kết quả cho Git gồm CSV thống kê Cell, hình retargeting giả lập và [ảnh home](../../results/day03/pedestal-home.png) render bằng MuJoCo EGL 960×720. Dataset và cache vẫn ở máy.
- Day 04 dự kiến kiểm tra chuyển động từng khớp và chiều đóng mở kẹp. Chưa chạy. D415 ngoài phạm vi mô phỏng này.

**Day 02 hoàn thành 6/6 bước** · [Phương pháp và kết quả](REPORT.md#2-lựa-chọn-phương-pháp-thu-trình-diễn) · [Giao diện và ví dụ hai chiều](CONTRACT.md)

- Chọn Live Shadowing với XYZ tương đối, hướng gắp cố định và chụm ngón. MediaPipe + depth và AprilTag cần được so sánh bằng phép đo thực tế.
- Chạy `.venv/bin/python tools/openarm/retargeting.py` và `.venv/bin/python -m unittest discover -s tests -v`. Đã chạy lại, đạt 8/8. Hình `results/day02/retargeting-3d.png` có 25/81 mẫu bị giới hạn X. Lệnh tạo hình nằm trong phụ lục báo cáo.
- Ma trận, vùng làm việc và ngưỡng 0,2 s, 0,7 chỉ dùng để thử. Chưa đo D415, chạy MuJoCo, IK hoặc thu demo chính thức. A/B là vai trò mô-đun trong dự án cá nhân.
- Kiểm tra RGB/depth, căn ảnh, đo FPS và pixel thiếu độ sâu của D415 được hoãn theo phạm vi Day 03 chỉ mô phỏng.

**Day 01 hoàn thành 6/6 bước** · Đọc và đối chiếu episode 0 của OpenArm Cell trên CPU. Xem [báo cáo và bảng ánh xạ](REPORT.md), [hướng dẫn tiếng Việt](../../README.md) hoặc [English](../../README.en.md).

- Step 6 đã thử tải từ cache trống và chạy lại ngoại tuyến với môi trường hiện có. Đã giới hạn thời gian tải sau một lần video bị treo. Ba ảnh, CSV và HTML tạo lại trùng từng byte với bản lưu.
- Từ gốc repo, chạy `.venv/bin/python tools/openarm/day01.py --episode 0 --offline` rồi `OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py`. Cả 263 frame khớp chỉ số, task, state và action. Chênh lệch timestamp tối đa 0,445 µs. Chỉ giải mã camera ceiling.
- Chạy `.venv/bin/python tools/openarm/analyze_episode.py` và `.venv/bin/python tools/openarm/visualize_episode.py`. Mở `results/day01/episode-0.html`. Kẹp phải có độ lệch tuyệt đối lớn nhất 0,32586 ở frame 190.
- Giới hạn còn lại gồm đơn vị và chiều kẹp, bốn camera khác và cài đặt lại trên máy mới. Chưa chạy D415, Pedestal hoặc IK. Chưa có lượt mimic chính thức.
