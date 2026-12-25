# Bàn giao · 25/12/2026 · Nguyễn Văn Nhất (B)

**Day 01 hoàn thành** trên Ubuntu 24.04.5, CPU, Python 3.12.3. Đã chạy preflight, import NumPy 2.2.6 và PyArrow 20.0.0, đọc Parquet LeRobot v3.0 và giải mã MP4 bằng FFmpeg 6.1.1. [Cài đặt, nguồn, bảng ánh xạ và kết quả](DAY01.md).

- Chạy lại từ cache bằng `.venv/bin/python tools/openarm/day01.py --episode 0 --offline`. Hai lần cho log giống nhau.
- Cell, Pick up the cube., 30 FPS. Episode 0 đủ 263 frame, chỉ số liên tục, timestamp tăng, state/action hữu hạn, mỗi vector 16 kênh. Đã xem ảnh ceiling 0, 131, 262. Log và ảnh cục bộ trong `results/day01/`, ngoài Git.
- Mạng sandbox chặn DNS. Đã tải trực tiếp bằng curl được cấp quyền và cài wheel đã đối chiếu SHA-256. Đã thử công cụ với cache, chưa thử tải từ cache trống bằng chính công cụ.
- Đơn vị và chiều kẹp chưa được metadata xác nhận. Mẫu VR tham khảo, chưa có lượt mimic của nhóm. Chưa chạy Pedestal, IK, D415 hoặc robot thật.
- Mốc sau là Day 02, trao đổi với A về hệ trục, đơn vị, độ mở kẹp, hạn tín hiệu và cách đo trễ.
