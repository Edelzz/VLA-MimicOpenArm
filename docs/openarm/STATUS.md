# Tiến độ cá nhân · Nguyễn Văn Nhất · 28/12/2026

**Day 01 hoàn thành 6/6 bước** · Đọc và đối chiếu episode 0 của OpenArm Cell trên CPU. Xem [báo cáo và bảng ánh xạ](REPORT.md), [hướng dẫn tiếng Việt](../../README.md) hoặc [English](../../README.en.md).

- Step 6 đã thử tải từ cache trống và chạy lại ngoại tuyến với môi trường hiện có. Đã giới hạn thời gian tải sau một lần video bị treo. Ba ảnh, CSV và HTML tạo lại trùng từng byte với bản lưu.
- Từ gốc repo, chạy `.venv/bin/python tools/openarm/day01.py --episode 0 --offline` rồi `OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py`. Cả 263 frame khớp chỉ số, task, state và action. Chênh lệch timestamp tối đa 0,445 µs. Chỉ giải mã camera ceiling.
- Chạy `.venv/bin/python tools/openarm/analyze_episode.py` và `.venv/bin/python tools/openarm/visualize_episode.py`. Mở `results/day01/episode-0.html`. Kẹp phải có độ lệch tuyệt đối lớn nhất 0,32586 ở frame 190.
- Giới hạn còn lại gồm đơn vị và chiều kẹp, bốn camera khác và cài đặt lại trên máy mới. Chưa chạy D415, Pedestal hoặc IK. Chưa có lượt mimic chính thức.
- Mốc tiếp theo là Day 02 theo [kế hoạch](ROADMAP.md). Chờ Nhất yêu cầu trước khi triển khai. Đề xuất chuyển lịch cài MuJoCo chưa được áp dụng.
