# Tiến độ cá nhân · Nguyễn Văn Nhất · 31/12/2026

## Day 20 · Hoàn thành 3/3 · Hồ sơ bàn giao cục bộ

Đối chiếu inventory với PDF và checks.json. Hai đợt đạt 3/9 và 10/10, tổng 13/19 (68,42%). Đủ 10/10 demo bàn giao, 3.222 frame. Đã chạy headless các lệnh README kiểm tra home, gripper, gắp và ghi baseline mới (12.620 action, 128 ảnh), ngoài thống kê chính thức. 35/35 test đạt. Ubuntu nhận video0 và video1.

Dự phòng `trial-s07-16001` (episode 0). Đã chạy validator, reset 260 giá trị, replay thành công, độ nâng và tâm cuối lệch 0 mm, LeRobot khớp 311 frame. Khi trình bày ghi rõ đây là phát lại action từ lượt webcam X cố định. Lệnh có cửa sổ ở mục Day 19.

Lệnh mới `.venv/bin/python tools/collect.py --rehearsal` dùng cấu hình cá nhân Day 17, scale 0,7, seed 16001, tối đa 60 s, thư mục riêng `results/day20/rehearsal-*/`. Đã kiểm tra reset, cờ pilot và phím giả lập.

Đã chạy webcam và replay với viewer cho `T=results/day20/rehearsal-1798702554207109988`. 501 mẫu TRACK, không có sự kiện ↑/↓ nên chưa xác minh phím trực tiếp. Lượt thử đạt, nằm ngoài 19 lượt chính thức. Đã chạy `OMP_NUM_THREADS=1 .venv/bin/python tools/openarm/convert_episode.py "$T"` và `.venv/bin/python tools/openarm/replay_episode.py "$T" --viewer`. Validator đạt, 294 frame LeRobot ở 10 FPS khớp nguồn, nhãn trong conversion.json. Replay 29.357 action cho độ nâng 85,01 mm, ổn định 2 s, lệch tâm cuối và độ nâng 0 mm. Kết quả ở `results/day14/rehearsal-1798702554207109988/`. Nhất đã xác nhận thấy chuyển động replay trong Viewer. Chưa bấm giờ toàn bài nói 10 phút.

### Hồ sơ và phạm vi kiểm chứng

[README tiếng Việt](../../README.md) · [English](../../README.en.md) · [PDF 4 trang](VLA-MimicOpenArm.pdf) · [Video 150 giây](../../results/demo/VLA-MimicOpenArm.mp4) · [Bảng bàn giao](REPORT.md#bàn-giao-dữ-liệu-lerobot). Hai README ghi nguồn và giấy phép thành phần chính. Repo chưa có LICENSE riêng cho mã dự án. Đã chạy lại 35/35 test. Day 19 đã thử trên venv riêng có dùng gói cục bộ, chưa xác nhận cài hoàn toàn từ Internet.

| Dữ liệu giữ trên máy | Đường dẫn từ gốc repo |
|---|---|
| OpenArm gốc, scale 0,7 và 0,5 | `results/day16/scale07/official/` và `results/day16/official/` |
| Theo từng trial_id, episode_id 0 | `attempt.json`, `0.json`, `0.npz`, `dataset/`, `verification.log` trong thư mục lượt |
| Validator 19/19, replay khớp 19/19, trong đó 13 lượt gắp đạt | `results/day14/<trial_id>/replay.json` và `trajectory.csv` cùng thư mục |
| 10 demo scale 0,7 | `results/day18/lerobot/`, `results/day18/checks.json`, `results/day18/logs/`, `results/day18/readback.log` |
| Lượt thử tách riêng | `results/day20/rehearsal-1798702554207109988/` |

Sáu lượt hỏng ở scale 0,5 đều được giữ lại. [Phân tích theo pha](REPORT.md#phân-tích-sáu-lượt-hỏng-ở-scale-05).

| Lý do | trial_id |
|---|---|
| Nâng chưa đủ | trial-16001, trial-16003 |
| Chưa nhả | trial-16005, trial-16009 |
| Ngoài vùng đích | trial-16006, trial-16007 |

**Lệnh trình diễn trên laptop đã cấu hình.** Chạy từng phần từ gốc repo. Lệnh đầu tạo lượt tổng duyệt mới. Các lệnh còn lại dùng episode dự phòng, có thể chạy độc lập khi webcam lỗi. Khi đó cần giới thiệu đây là replay của lượt đã thu.

```bash
.venv/bin/python tools/collect.py --rehearsal

T=results/day16/scale07/official/trial-s07-16001
.venv/bin/python tools/openarm/record_episode.py --validate "$T"
OMP_NUM_THREADS=1 .venv/bin/python tools/openarm/convert_episode.py "$T"
xdg-open results/day14/trial-s07-16001/comparison.png
.venv/bin/python tools/openarm/replay_episode.py "$T" --viewer
```

**Quyền riêng tư.** Git không theo dõi các thư mục dữ liệu trên. Kiểm tra 4 trang PDF, hai PNG, 88 khung GIF và mẫu 1 khung/giây của MP4 (150/3.000 khung, không có luồng âm thanh). Không thấy hình người thật trong các khung đã xem. Chưa kiểm từng khung MP4. Giữ dữ liệu hiệu chuẩn, tín hiệu bàn tay, episode và log cá nhân ngoài Git. Chưa gửi dữ liệu ra ngoài.

## Day 19 · Bước 3/3 · Báo cáo và kiểm tra khả năng tái hiện

Đối chiếu `.venv/bin/python tools/diagnose_trials.py --inventory`, từng `attempt.json`, `0.json`, `results/day14/<trial_id>/replay.json` và `results/day18/checks.json` với bảng Day 18. Mỗi lượt có episode_id 0. Tất cả 19 cặp mã và nhãn khớp.

| Đợt | Gắp đạt | Validator | Replay khớp gốc | Đọc LeRobot | Trễ (ms) | Lệch XY (mm) |
|---|---:|---:|---:|---:|---:|---:|
| trial-16001…16009, scale 0,5 | 3/9 | 9/9 | 9/9 | Chưa kiểm tra | 53,68 | 25,02 |
| trial-s07-16001…16010, scale 0,7 | 10/10 | 10/10 | 10/10 | 10/10 | 52,76 | 9,61 |

Trễ là trung vị của các trung vị từng lượt từ đọc ảnh đến áp action cho TRACK/LIMIT. Lệch XY là trung vị khoảng cách tâm hộp cuối tới tâm đích trên mọi lượt của từng đợt. Sai khác replay về độ nâng tối đa và tâm hộp cuối đều 0 mm. Chưa đo độ trễ từ lúc cảm biến phơi sáng hay sai số XYZ thực của tay.

Hai đợt chính thức đạt 13/19 (68,42%). Dừng khi đợt 0,7 đủ 10/10 demo bàn giao, trước mốc xét 20 lượt. Cấu hình hiện tại hỗ trợ webcam RGB tích hợp + bàn phím. Dữ liệu chính thức dùng webcam trên YZ, X cố định 0,320 m. Chưa có bằng chứng gắp bằng phím tiến/lùi.

[Báo cáo thực nghiệm](VLA-MimicOpenArm.pdf) gồm 4 trang A4. Mở bằng `xdg-open docs/openarm/VLA-MimicOpenArm.pdf`. Minh họa trial-s07-16001, frame 216 ở bước 21.600 và ca lỗi trial-16003. Đã kiểm tra số trang, bố cục và trích xuất chữ tiếng Việt.

Hai README đã có lệnh, phím và nguồn giấy phép. Từ bản mã Git `6f6c7d4` trong thư mục trống, dùng venv Python 3.12 riêng, pip check đạt, 34/34 unit test đạt sau khi bổ sung pyrealsense2 cho hai test giả lập. Đã chạy `--check-stream`, `--check-pick` và ghi baseline bằng EGL. Tải trực tuyến bị gián đoạn. Ba wheel PyTorch CPU tải lại khớp SHA256, các gói còn lại được đóng gói từ bản cục bộ có kiểm tra RECORD. Chưa xác nhận cài hoàn toàn từ Internet.

Chạy khối [ghi và phát lại trong README](../../README.md#ghi-và-phát-lại-một-episode). Bản ghi kịch bản mới và lượt webcam có sẵn `results/day16/scale07/official/trial-s07-16001` đều qua validator, replay thành công với sai lệch độ nâng và vị trí cuối 0 mm. LeRobot đọc khớp lần lượt 127 và 311 frame. Chọn lượt webcam này để demo, dùng `.venv/bin/python tools/openarm/replay_episode.py results/day16/scale07/official/trial-s07-16001 --viewer` trên Ubuntu có màn hình. Không đưa episode vào Git.

Day 20 cần chạy thử viewer và webcam trên desktop, xác minh phím X nếu có buổi thu riêng, kiểm tra lại cài đặt online và đóng gói bàn giao. Phiên này chỉ chạy headless, không thu người thật.

## Day 18 · Hoàn thành 3/3 · Đủ 10 demo bàn giao

Từ gốc repo chạy `.venv/bin/python tools/collect.py --status` và `.venv/bin/python tools/diagnose_trials.py --inventory`. Đợt chính scale 0,7 có 10 lượt, 10 thành công và 10 episode đã lưu tại `results/day16/scale07/official/`. Đã đối chiếu mã lượt, seed, nhãn, 321.679 state, 321.669 action và 3.232 ảnh. Đợt đối chiếu scale 0,5 có 9 lượt, 3 thành công và 9 episode tại `results/day16/official/`, giữ cả 6 lần hỏng. Dùng cặp trial_id và episode_id vì mỗi thư mục dùng ID 0.

Dừng vì đủ 10 lượt thành công trước mốc 20, không có seed tiếp theo. Bộ dữ liệu Day 16 dùng webcam RGB mediapipe_plane, X mục tiêu cố định 0,320 m trên cả 10.325 mẫu ở scale 0,7. Bàn phím điều khiển X chỉ được bổ sung Day 17. Không có lượt thu kết hợp được xác nhận. Nhất đã đồng ý kiểm tra bộ webcam RGB Day 16.

Chạy `OMP_NUM_THREADS=1 .venv/bin/python tools/day18.py --replay` để kiểm tra từ đầu hoặc dùng `--readback` để đọc lại bản gộp. Cả 10 lượt trial-s07-16001 đến trial-s07-16010 qua validator và replay bằng action từ reset. Nhãn gốc và replay đều thành công. Sai lệch lớn nhất của độ nâng và vị trí cuối hộp đều 0 mm. Kết quả kiểm tra lưu riêng tại `results/day18/checks.json`, giữ nguyên dữ liệu gốc.

Bản LeRobot tại `results/day18/lerobot/` có episode_index 0–9 theo thứ tự seed, 3.222 frame ở 10 FPS. Mỗi lượt bỏ một ảnh cuối vì bước kết thúc chỉ có observation, thiếu action tương ứng. Đã đối chiếu toàn bộ RGB MuJoCo 320×180, state, velocity, action, timestamp, sim_step, chỉ số frame và task với nguồn.

[Bảng bàn giao theo episode](REPORT.md#bàn-giao-dữ-liệu-lerobot) ghi 10/10 lượt chính thành công (100%), 10/10 demo sẵn sàng bàn giao cục bộ. Đợt đối chiếu đạt 3/9 (33,3%). Nếu gộp hai đợt có 13/19 lượt thành công (68,4%), chưa đến ngưỡng xét dừng. Day 19 cần trình bày 2 lần nâng thiếu, 2 lần chưa nhả và 2 lần ngoài đích ở scale 0,5. Một người điều khiển, X cố định và thứ tự thử hai scale có thể ảnh hưởng kết quả. Chưa thể quy toàn bộ chênh lệch cho scale. Replay dùng action gốc 1 kHz, bản LeRobot 10 Hz đã kiểm tra bằng đọc lại.

## Day 17 · Hoàn thành 3/3 · Dừng thu ở 10/10 demo

Đọc lại 10 lượt chính thức 16001–16010 ở scale 0,7. Cả 10 đạt, hợp lệ và replay đạt theo nhật ký Day 16. Đợt 0,5 giữ riêng 3/9. Giữ mục tiêu Day 16 là 10 demo thành công. Đã đủ 10/10, dừng thu, không có seed kế tiếp. Day 17 không thu thêm lượt nào. Nhật ký cấu hình mới `results/day16/scale07/preflight-day17.json` giữ nguyên 64 bố trí, điểm trung tính, ngưỡng pinch và tiêu chí chấm. Seed 16011 chỉ dùng để kiểm thử giả lập.

Chạy `.venv/bin/python tools/collect.py --status` và `.venv/bin/python -m unittest discover -s tests -p test_collection.py`. Đã kiểm tra 64 reset, 384 nghiệm IK, sai số tối đa 0,3654 mm. Cả 10.325 mẫu tay Day 16 của đợt 0,7 có X đích cố định 320 mm. Day 17 thêm ↑/↓ trong cửa sổ MuJoCo, ±5 mm trên X. Đã kiểm tra bằng lệnh giả lập và MuJoCo headless, chưa thử phím vật lý đồng thời với webcam.

**Bước 2.** Đã kiểm tra đường chạy `--count 3` trên nhật ký thật với hàm mở lượt được chặn trong phép thử. Bộ đếm trả `next None` trước khi gọi hàm này. Không mở webcam, không tạo episode, cả 10 nhật ký giữ nguyên từng byte. Năm kiểm thử trong test_collection.py đều đạt. Ca giả lập 5/20 dừng, 6/20 tiếp tục, 6/21 dừng. Quyết định thực tế là dừng vì đủ 10 demo, chưa tới mốc 20 lượt.

**Bước 3.** Không có episode mới. Đã chạy lại validator và action replay trên 6 lượt hỏng scale 0,5 (16001, 16003, 16005, 16006, 16007, 16009) và 16006 scale 0,7. Cả 7 hợp lệ và khớp kết quả gốc, gồm 1 thành công và 6 thất bại. [Phân tích từng pha](REPORT.md#phân-tích-sáu-lượt-hỏng-ở-scale-05). Dừng thu, không có seed tiếp theo. Không đổi tham số.

Chạy từ gốc repo để tạo lại dấu vết trong `results/day17/` và đọc thống kê. Replay dùng cấu hình gốc, không mở webcam.

```bash
for seed in 16001 16003 16005 16006 16007 16009; do
    .venv/bin/python tools/diagnose_trials.py --replay "results/day16/official/trial-$seed" || exit 1
done
.venv/bin/python tools/diagnose_trials.py --replay results/day16/scale07/official/trial-s07-16006
.venv/bin/python tools/diagnose_trials.py
```


## Video minh họa · 31/12/2026

README tiếng Việt và tiếng Anh có [ảnh động xem trước](demo.gif) trích từ giây 45–67 ở tốc độ 2,5× và liên kết đến bản MP4 đầy đủ.

Mở bằng `ffplay -autoexit -x 1280 -y 720 results/demo/VLA-MimicOpenArm.mp4`. Video H.264 1920 × 1080, 20 FPS, 150 s, phụ đề tiếng Việt, không âm thanh. Đã giải mã đủ 3.000 khung hình. Lượt riêng `take-1798683275001163891` dùng seed 16001, scale 0,7, nâng 85,14 mm. Chỉ lưu tọa độ bàn tay và dữ liệu mô phỏng. Cả 884 sự kiện đầu vào khớp timestamp với dữ liệu landmark. Video có replay seed 16010 và đối chiếu seed 16007. Không cộng lượt minh họa vào 19 lượt nghiên cứu. [Video demo](https://raw.githubusercontent.com/Edelzz/VLA-MimicOpenArm/main/results/demo/VLA-MimicOpenArm.mp4) là tệp duy nhất trong results/demo được đưa vào Git. Dữ liệu và file dựng chỉ lưu cục bộ.

## Day 16 · Hoàn thành 3/3 · Webcam RGB, Motion Scale 0,7

Mục tiêu mới 10 demo thành công. Đã mở bộ đếm riêng tại `results/day16/scale07/official/`. Đã thu đủ 10/10 demo thành công theo bộ chấm. Chương trình tự dừng sau seed 16010. Giữ nguyên 9 lượt scale 0,5 trong `results/day16/official/` (3 đạt, 6 hỏng) để [so sánh theo seed](REPORT.md#so-sánh-motion-scale-trên-cùng-bố-trí). Không cộng các lượt này hoặc pilot vào mục tiêu 10 demo ở scale 0,7. Giữ mọi lượt hỏng của đợt mới. Dừng khi đủ 10 thành công hoặc tỷ lệ dưới 30% từ lượt 20.

Từ gốc repo chạy `.venv/bin/python tools/collect.py --status` để xem, `.venv/bin/python tools/collect.py --count 3` đã dùng để thu 3 lượt mỗi đợt, sau đó dùng `--count 4` cho đợt cuối. Nhật ký cấu hình `results/day16/scale07/preflight.json`. Đã thử 64 reset, 384 phép IK, sai số lớn nhất 0,3654 mm và 33 test đạt. Đã dừng vì đủ 10 demo trước mốc 20 lượt. Không áp dụng quy tắc dừng dưới 30% ở lượt 10.

| Trial | Action | RGB | Nâng (mm) | Dư biên (mm) | Nhãn |
|---|---:|---:|---:|---:|---|
| trial-s07-16001 | 31.088 | 312 | 93,51 | 20,91 | Đạt |
| trial-s07-16002 | 35.308 | 355 | 85,30 | 13,56 | Đạt |
| trial-s07-16003 | 34.220 | 344 | 90,46 | 19,33 | Đạt |
| trial-s07-16004 | 34.133 | 343 | 92,27 | 12,45 | Đạt |
| trial-s07-16005 | 32.255 | 324 | 113,51 | 21,94 | Đạt |
| trial-s07-16006 | 35.871 | 360 | 112,25 | 25,77 | Đạt |
| trial-s07-16007 | 31.154 | 313 | 101,14 | 20,77 | Đạt |
| trial-s07-16008 | 23.858 | 240 | 102,48 | 9,60 | Đạt |
| trial-s07-16009 | 36.157 | 363 | 112,09 | 20,58 | Đạt |
| trial-s07-16010 | 27.625 | 278 | 131,06 | 13,23 | Đạt |

Cả mười episode 0 đều ổn định 2 giây mô phỏng. Đã đối chiếu ảnh cuối, scale 0,7, số ảnh và nhãn trong attempt.json, 0.json và metadata.yaml.

**Bước 3.** Đợt scale 0,7 có 10 lượt, 10 thành công, 10 qua openarm-dataset-validate 0.4.0 và 10 replay thành công. Đã ghi valid=true và replay_ok=true trong từng attempt.json. Mỗi lượt có verification.log. Báo cáo replay và quỹ đạo nằm ở `results/day14/<trial_id>/{replay.json,trajectory.csv}`. Lệnh dưới đây chạy lại validator và replay headless từ gốc repo.

```bash
for trial in results/day16/scale07/official/trial-s07-*; do
    .venv/bin/python tools/openarm/replay_episode.py "$trial" > "$trial/verification.log" 2>&1 || exit 1
done
```

Tổng 321.669 action, 321.679 state và 3.232 ảnh RGB. Cả 10 lượt khớp qpos, qvel ở độ chính xác float32 và toàn bộ mốc chấm. Tâm hộp cuối và độ nâng tối đa lệch 0 mm. Sai số quỹ đạo site RMS 0,00001095 mm, lớn nhất 0,00003512 mm. Chưa chuyển 10 episode này sang LeRobot.

**Đối chiếu scale 0,5.** Đã chạy lại vòng lặp trên với `results/day16/official/trial-16*`. Cả 9 lượt qua validator 0.4.0 và tái hiện đúng kết quả gốc trên tổng cộng 352.747 action. Trong attempt.json, valid và replay_ok đều true cho cả 9 lượt. replay_success chỉ true ở 16002, 16004, 16008. Sáu lỗi trùng bản gốc gồm LIFT_INSUFFICIENT (16001, 16003), NOT_RELEASED (16005, 16009), OUTSIDE_GOAL (16006, 16007). Khớp qpos, qvel ở float32, toàn bộ mốc chấm và sai lệch tâm cuối, độ nâng đều 0 mm. Sai số site RMS 0,00001165 mm, cực đại 0,00003712 mm. Không cộng các lượt này vào mục tiêu scale 0,7.

## Day 15 · Hoàn thành 3/3 · Ghi thử webcam, ngoài đợt chính thức

Từ gốc repo chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-scene`, sau đó thay cờ bằng `--check-mimic` và `--webcam`. Hai lần reset cho tâm hộp sau 1 s (0,32 / −0,16 / 0,30989224) m, đích (0,32 / −0,32 / 0,28) m. Giả lập đạt 305 mẫu, 299 lần áp lệnh. Không có D415. Webcam Sonix mediapipe_plane 60,002 s, 25,18 Hz, vật lý 1.000 Hz. 725 TRACK đúng dấu và scale, 137 LIMIT, 612 HOLD giữ nguyên đích và ctrl, 37 ANCHOR. 519 lệnh mở, 343 đóng. Sai số FK trung vị 1,096 mm, p95 6,337 mm. Chưa xác định tỷ lệ mất dấu ngoài ý muốn hoặc khả năng gắp liên tục. Nhất đã xác nhận viewer Bước 1.

Bước 2 chạy `.venv/bin/python tools/openarm/record_episode.py --webcam` từ gốc repo. Mỗi lần chạy tạo lượt mới. Giữ `results/day15/webcam-1798615911729720201`, episode 0, pilot ngoài đợt chính thức. Mở kẹp và tiếp cận tự động tới bước 3000, sau đó webcam RGB mediapipe_plane. 35.215 state, 35.214 action, 354 ảnh MuJoCo. PickScore success=true, nâng 58,996 mm, nhả bước 33013, ổn định 2 s, dư 5,607 mm. Ảnh mô phỏng phù hợp với diễn biến. RTF 0,718. Bước 3 đạt 1/1 lượt thử. Validator 0.4.0 đạt, reset khớp 260 giá trị. Replay headless 35.214 action, success=true, sai lệch tâm hộp cuối và độ nâng 0 mm, RMS site 0,00001244 mm. LeRobot v3.0 10 FPS khớp 353/353 frame, gồm RGB, state, velocity, action, task và bước. Đã sửa kiểm tra timestamp float32 ở frame 321. Kết quả trong `results/day14/webcam-1798615911729720201/` theo đường dẫn mặc định của công cụ Day 14, gồm replay.json, comparison.png và lerobot/. Trước thu chính thức cần tách lượt có hỗ trợ, kiểm tra mất dấu và tốc độ ghi. D415 chưa kiểm chứng.

```bash
T=results/day15/webcam-1798615911729720201
.venv/bin/python tools/openarm/record_episode.py --validate "$T"
.venv/bin/python tools/openarm/replay_episode.py "$T"
.venv/bin/python tools/openarm/convert_episode.py "$T"
```

## Day 14 · Hoàn thành 3/3 · Validator, replay và LeRobot

Từ gốc repo chạy `.venv/bin/python tools/openarm/record_episode.py --validate results/day13/scripted-1798604216740595712`. Lặp với `results/day12/scripted-1798602226259828520`. Log cục bộ trong results/day14/<trial_id>.log. Cả hai episode "0" dùng kịch bản, openarm-dataset-validate 0.4.0 trả mã 0. SDK đọc 12.621 trạng thái, 12.620 lệnh, 128 JPEG RGB 320×180. Thứ tự kênh, timestamp, nhãn và 260 giá trị reset khớp. Hai lượt trùng initial_state, qpos, qvel, ctrl64, lịch bước, bước ảnh và tâm hộp cuối.

Chọn lượt Day 13 vì có PickScore (success=true, nâng tối đa 114,382 mm, ổn định 3,544 s, dư 28,580 mm). Day 12 là lượt khác, thiếu mốc chấm chi tiết.

**Bước 2.** Chạy `.venv/bin/python tools/openarm/replay_episode.py results/day13/scripted-1798604216740595712`, thêm `--viewer` để xem. Đạt 1/1 episode kịch bản. Sau 12.620 lệnh ctrl64, tâm hộp cuối và độ nâng tối đa lệch 0 mm, ổn định 3,544 s, nhãn true. Đối chiếu 12.621 điểm site FK có RMS 0,00001120 mm, cực đại 0,00002729 mm. Xem results/day14/scripted-1798604216740595712/{replay.json,trajectory.csv}. Hai lượt viewer treo sau khi lưu, đã dừng tiến trình. Lượt chẩn đoán sau cùng tự thoát mã 0, chưa xác định nguyên nhân. Headless tự thoát bình thường.

**Bước 3.** Chạy `.venv/bin/python tools/openarm/convert_episode.py results/day13/scripted-1798604216740595712` từ gốc repo. CLI openarm-dataset-convert 0.4.0 yêu cầu arms/left/qpos nên dùng LeRobotDataset.create của LeRobot 0.7.1. Thư mục results/day14/scripted-1798604216740595712/lerobot chứa 1 episode v3.0, 10 FPS. Nếu đã có, lệnh đọc lại và kiểm tra, không ghi đè dataset. 127/127 frame khớp qpos, qvel, action, RGB, task và bước gốc. Không dùng ảnh cuối bước 12620 vì thiếu action kế tiếp. Ảnh đối chiếu comparison.png và conversion.json ở cạnh thư mục lerobot, log results/day14/conversion.log. 29/29 unit test hiện có đạt. Đây là một lượt kịch bản, chưa tính vào demo người điều khiển.

## Day 13 · Bước 3/3 · Đã đối chiếu nhãn với ảnh MuJoCo

Chạy từ gốc repo `.venv/bin/python tools/openarm/view_pedestal.py --check-criteria` và `--check-contacts`. Sau reset đáy hộp cách bàn 60 mm, sau 50 ms còn 47,4923 mm, vận tốc Z −0,4905 m/s. Tại 1 s chỉ chạm bàn, đáy −0,1078 mm, chưa chạm kẹp. Không tính rơi tự do là nâng. Kiểm tra hình học độc lập với tám đỉnh ở độ lệch tâm 20 mm cho dư 10 mm khi yaw 0° và vượt 2,426 mm khi yaw 45°. Đã ghi dung sai trong CONTRACT.md. 26/26 test hiện có đạt.

**Bước 2.** PickScore mới khởi tạo khi reset. Recorder chấm từng bước, ghi success vào metadata.yaml và lưu chẩn đoán theo mã lượt trong 0.json, giữ cả lượt hỏng tại results/day13/. Chạy `.venv/bin/python -m unittest discover -s tests -p test_pick_score.py -v`. Ba kiểm thử đạt. Dữ liệu tổng hợp cho thấy 1.999 khoảng 1 ms chưa đủ, 2.000 khoảng đạt. Dịch 1,1 mm, xoay 1,1° hoặc vượt biên 0,1 mm đều hủy cửa sổ. Kiểm thử ghi tạm một bước MuJoCo không render xác nhận cùng nhãn thất bại trong YAML và JSON. Episode cũ thiếu lịch sử tiếp xúc, giữ nguyên nhãn.
**Bước 3.** Chạy từ gốc repo `.venv/bin/python tools/openarm/record_episode.py --viewer --scenario baseline`, thay baseline bằng push, drop hoặc hold. Đọc lại bằng `.venv/bin/python tools/openarm/record_episode.py --inspect results/day13/<trial_id>`. Mỗi thư mục có episode_id "0". Ảnh đối chiếu cục bộ results/day13/comparison.png. Tất cả đều chạy vật lý bằng actuator tay phải, không sửa trạng thái hộp.

| trial_id | Nâng hợp lệ tối đa (mm) | Ổn định hợp lệ (s) | Dư biên cuối (mm) | Nhãn |
|---|---:|---:|---:|---|
| scripted-1798604216740595712 | 114,382 | 3,544 | 28,580 | true |
| scripted-push-1798604323573103851 | 0 | 0 | 26,754 | false · LIFT_INSUFFICIENT |
| scripted-drop-1798604270607155493 | 114,326 | 0 | −132,534 | false · OUTSIDE_GOAL |
| scripted-hold-1798604302165657928 | 114,424 | 0 | 29,387 | false · NOT_RELEASED |

Đã giữ hai lượt đẩy dừng vì IK trước khi chạm hộp, cùng nhãn LIFT_INSUFFICIENT. scripted-push-1798604256177793014 lỗi descend 7,34 mm, scripted-push-1798604287690539535 lỗi align 12,26 mm. Đã đổi má đẩy và thêm điểm tiếp cận trung gian. Cả sáu lượt đọc lại được, bốn ca hoàn chỉnh đúng nhãn dự kiến. Không tính vào demo mimic. Không chấm lại bản ghi Day 12 cũ.

## Day 12 · Bước 3/3 · Đã ghi và đọc lại một episode

Đã đối chiếu schema openarm-dataset 0.4.0 từ mã nguồn PyPI với RobotSample và SampleWriter. Ở bước 1 gói chưa cài trong .venv. Đã kiểm tra trên V2 Pedestal, qpos/qvel 9–16, ctrl 8–15 theo thứ tự J1–J7 rồi finger1. Xem CONTRACT.md cho ánh xạ và đồng hồ. Chạy từ gốc repo `.venv/bin/python tools/openarm/view_pedestal.py --inspect-mimic` và thay cờ bằng `--inspect-webcam`. Hai bản thử cũ đạt 105/105 và 60/60 nhưng bắt đầu ở bước 3000 và 14237. Đã thử chuyển ba vector sang Parquet float32 trong RAM với PyArrow 21.0.0.

**Bước 2.** Đã cài `.venv/bin/python -m pip install openarm-dataset==0.4.0`, pip check đạt. Từ gốc repo chạy `.venv/bin/python tools/openarm/record_episode.py --viewer`. Mỗi lần tạo thư mục riêng. Bản ghi `results/day12/scripted-1798602226259828520/dataset`, episode 0, tệp phụ 0.json và 0.npz ở thư mục cha. Nguồn kịch bản Day 09, không tính demo chính thức. Bộ ghi báo 12,620 s từ reset, 12.621 trạng thái, 12.620 lệnh, 128 JPEG. Đạt 1/1, đáy hộp nâng 114,282 mm, dư biên đích 28,580 mm, ổn định 2 s. Không có lượt hỏng. 26 test hiện có đạt.

**Bước 3.** Từ gốc repo chạy `.venv/bin/python tools/openarm/record_episode.py --inspect results/day12/scripted-1798602226259828520`. Xem `preview.png` tại thư mục lượt thử. SDK 0.4.0 đọc đủ qpos, qvel (12.621 × 8), action (12.620 × 8), 128 ảnh RGB 320 × 180. Kênh J1–J7 rồi kẹp, timestamp tăng nghiêm ngặt trong từng luồng và khớp log bước. Đã xem RGB 0/64/127 tại bước 0/6400/12620. Bước 3800 đo −0,441475 rad khi lệnh kẹp là −0,329339 rad. Không thấy lỗi đồng bộ. Cảnh báo MuJoCo về prefix rỗng khi dựng cảnh vẫn còn. Chưa chạy CLI validator, replay hoặc chuyển LeRobot. Đây là lần thử kịch bản, không tính vào demo mimic.

## Day 11 · Kiểm tra nguồn HandCommand · Bước 3/3

Theo phạm vi Nhất chọn, ưu tiên kiểm tra nguồn RGB-D. Ubuntu 24.04.5, Python 3.12.3. `lsusb` chỉ thấy webcam Sonix trong nhóm camera. `PYTHONPATH=.venv/vision .venv/bin/python -c 'import pyrealsense2 as rs; print(len(rs.context().query_devices()))'` trả 0. Chưa tìm thấy bản ghi RGB-D phù hợp trong dự án, Downloads và Videos. Chưa đo được alignment, timestamp cặp màu–depth, đơn vị depth hoặc nội tại D415.

Từ gốc repo chạy `.venv/bin/python tools/openarm/vision.py --source webcam --commands --seconds 30`. Nguồn mediapipe_plane, 900 frame trong 30,006 s, 29,96 FPS, 869 frame có 21 landmark, 31 không thấy tay. Có cả grip 0 và 1, 708 cập nhật, 22 cắt biên, 6 đặt mốc, 186 giữ. Không lưu ảnh. `.venv/bin/python tools/openarm/view_pedestal.py --check-stream` đạt 9/9 mẫu synthetic, không chạy IK.

**Bước 2.** Chạy lại cùng lệnh webcam với hiển thị valid và grip. 885 frame trong 30,004 s, 29,46 FPS, 874 frame có landmark, 280 mẫu invalid/HOLD, 7 đặt mốc, 598 cập nhật với cả hai lệnh kẹp. Chưa tách nguyên nhân 269 mẫu có landmark nhưng không hợp lệ. Không lưu ảnh. `.venv/bin/python -m unittest discover -s tests` đạt 25/25 gồm XYZ và mất depth giả lập. Nhánh `.venv/bin/python tools/openarm/vision.py --source d415 --commands --seconds 30` chưa thử trên phần cứng.

**Bước 3.** Từ gốc repo chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-mimic` (305 mẫu giả lập, áp 299, đạt) và `.venv/bin/python tools/openarm/view_pedestal.py --webcam`. Trong 60 s, nguồn mediapipe_plane đạt 24,32 Hz, vật lý 1.000 Hz. 1.007 lệnh áp dụng gồm 730 mở, 277 đóng, 141 lần cắt biên. 433 HOLD và 19 ANCHOR giữ nguyên đích và ctrl. Nâng trên mặt phẳng ảo 157,78 mm cho đích nâng 78,89 mm. Khe kẹp xấp xỉ 0–138,56 mm. Nhất đã xác nhận trên viewer rằng tay phải nâng theo tay người, kẹp đóng mở đúng cử chỉ và đầu kẹp giữ vị trí khi tay ra khỏi khung hình.

`.venv/bin/python -m unittest discover -s tests` đạt 26/26. Test RGB-D giả lập qua SDK → HandCommand → IK → actuator xác nhận giữ lệnh khi thiếu depth, đặt lại mốc và giữ lệnh trái ở home. Chưa có D415, chưa kiểm tra độ sâu thực. Không ghi episode.

## Day 10 · Webcam 3/3 bước, giả lập 3/3 bước

### Webcam · Bước 1 · HandCommand hai trục và kẹp

Từ gốc repo chạy `.venv/bin/python tools/openarm/vision.py --source webcam --commands --seconds 45`. Dùng webcam0.npz Day 06 và pinch.json Day 09. Đã chạy 45,010 s, 1.347 frame, 29,90 FPS, 999 cập nhật, 11 đặt mốc, 337 giữ đích, 233 cập nhật bị giới hạn. Grip có cả 0 và 1. X robot cố định 0,320 m. Bước này chỉ tính đích. 23/23 unit test và 9/9 mẫu giả lập đạt.

### Webcam · Bước 2 · Điều khiển MuJoCo

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --webcam` từ gốc repo. Trong 60 s xử lý 1.499 mẫu mediapipe_plane ở 24,98 Hz, vật lý 1.000 Hz, RTF 1,000. Có 817 lần áp lệnh (97 cắt biên), 654 HOLD và 28 ANCHOR. Xem sai số và độ trễ ở mục 7.5 của REPORT. 24/24 test đạt, gồm IK lỗi giả lập. Baseline --check-pick và --check-mimic đạt. Lượt webcam bị treo khi thoát sau khi in số liệu. Đã thêm chờ luồng render, thử đóng viewer Pedestal thành công không bật webcam. Bước 3 đã xác nhận cả hai cửa sổ tự đóng. Không lưu ảnh webcam.

### Webcam · Bước 3 · Ghi và đọc lại RobotSample

Chạy từ gốc repo `.venv/bin/python tools/openarm/view_pedestal.py --record-webcam` rồi `.venv/bin/python tools/openarm/view_pedestal.py --inspect-webcam`. Lượt mediapipe_plane 42,540 s đạt 25,06 Hz đầu vào, vật lý 999,8 Hz, RTF 1,000. Đọc lại 60/60 mẫu đạt kiểm tra timestamp, thứ tự J1–J7 và kẹp, RGB MuJoCo 320×180. File cục bộ `results/day10/webcam.npy` và `webcam-preview.png` được thay khi chạy lại. Đã xem ảnh 0, 30, 59. Khoảng cách mẫu lớn nhất 15,195 s, xem REPORT mục 7.6. Chưa thu demo chính thức. Tuần 3 cần xử lý khoảng mất dấu trước khi dùng cho replay.

**Đối chiếu phạm vi mười ngày đầu.** [Báo cáo, mục 6–8](REPORT.md#6-thực-nghiệm-tích-hợp-và-phân-tích-sai-số) tách kết quả mô phỏng khỏi nhánh Vision chưa hoàn tất. Chạy lại phép tính ở phụ lục A trên bản ghi cũ cho trung vị từ quan sát đến hoàn tất RGB 44,28 ms, 105/105 mẫu vượt 33,33 ms. Nguồn chính hiện là webcam RGB. D415 là hướng mở rộng. Xem kết quả nhận diện ở Day 04.

### Bước 1 · Giao diện Vision → Robotics

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-stream`. Chưa tìm thấy mẫu thật từ A. Đạt 9/9 mẫu synthetic qua HandInput, timestamp monotonic (s), valid=True, confidence=0,91. Mốc camera (0,04 / −0,02 / 0,54) m, đích tham chiếu trên hộp (0,32 / −0,16 / 0,409892) m, giữ grip 0,65 ở mẫu đầu. Với scale 0,5, dịch ±40 mm theo X/Y/Z camera cho ∓20 mm Y, ∓20 mm Z, ±20 mm X world. Mở/đóng quy đổi −0,7854/0 rad. Cấu hình thử chưa hiệu chuẩn. Ctrl giữ home. Ở bước này chỉ kiểm tra đầu vào.

### Bước 2 · Theo tay giả lập trong MuJoCo

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --mimic` hoặc thay bằng `--check-mimic`. Đã chạy cả hai, Nhất đã xác nhận Viewer. Vòng xanh là trung điểm má kẹp, mũi tên cam là đích. Mỗi lượt nhận 305 mẫu synthetic, 299 lần áp ctrl, 3 lần đặt mốc, 3 ca giữ lệnh (mất dấu, trễ 250 ms, IK không hội tụ). Lệnh tay trái giữ home. Sai số cuối các động tác phải/lên/ra xa là 0,32/0,86/0,38 mm. Khe đóng/mở 0,05/138,36 mm.

| Chế độ | Nhận (Hz) | Vật lý (Hz) | RTF | Nhận → ctrl trung vị / p95 (ms) |
|---|---:|---:|---:|---:|
| Headless | 29,14 | 1000,0 | 1,000 | 3,045 / 3,796 |
| Viewer | 29,09 | 998,3 | 0,998 | 3,426 / 5,466 |

Phát 30 Hz theo thời gian mô phỏng có khoảng ngắt thử lỗi, bước vật lý 1 ms, Viewer tối đa 25 Hz. Đo bằng monotonic từ lúc nhận tới khi ghi ctrl cho mẫu được áp dụng, chưa gồm camera hoặc phản ứng cơ học. Baseline Day 09 và 8/8 unit test vẫn đạt. Lượt này chưa ghi RGB.

### Bước 3 · Ghi và đọc lại RobotSample

```bash
cd ~/Projects/VLA-MimicOpenArm
MUJOCO_GL=egl .venv/bin/python tools/openarm/view_pedestal.py --record-mimic
.venv/bin/python tools/openarm/view_pedestal.py --inspect-mimic
xdg-open results/day10/preview.png
```

Ghi lại sẽ thay file thử cục bộ `results/day10/synthetic.npy`. Đã đọc lại 105/105 mẫu synthetic, từ step 3000 đến 13400, cách 100 bước (10 Hz mô phỏng). Kênh J1–J7 phải rồi finger_joint1, qpos/action rad, qvel rad/s, RGB uint8 320×180. Từng chuỗi timestamp tăng, t_obs ≤ t_action ≤ t_rgb. Không bước vật lý giữa quan sát và render. Với lệnh giữ, t_action là lúc áp lại ctrl. Đã mở preview, chờ Nhất xác nhận.

| Ảnh | sim_step | qpos kẹp (rad) | action kẹp (rad) |
|---|---:|---:|---:|
| 0 | 3000 | −0,50722 | −0,51051 |
| 52 | 8200 | −0,17568 | −0,06443 |
| 104 | 13400 | −0,78088 | −0,78540 |

Hai lượt render EGL và ghi vào file ánh xạ bộ nhớ. Có bóng đổ RTF 0,698, t_rgb − t_obs p95 143,54 ms. Tắt bóng đổ RTF 1,000, vật lý 1000 Hz trung bình, nhận 29,14 Hz, p95 52,18 ms. Không tính chuẩn bị, flush cuối hay mở lại. Render đồng bộ có thể gây trễ từng mẫu. Chưa đo với camera thật, chưa ghi đồng thời Viewer. File thử không dùng làm demo mimic chính thức. Dataset, replay và chuyển LeRobot thuộc tuần 3.

## Day 09 · Hoàn thành 3/3 bước · Baseline gắp–đặt bằng kịch bản

**Vision bổ sung · Pinch Detection.** Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --pinch --seconds 90` từ gốc repo. Lượt đầu thiếu mẫu. Lượt sau thu đủ 60 mẫu mở và 60 mẫu chụm, ngưỡng đóng 0,5107 và mở 0,7503. Ba chu kỳ kiểm tra ở 29,96 FPS, 356/360 frame chấm khớp hướng dẫn. Bốn frame lệch ở lần mở đầu. Đã đọc lại `results/day09/pinch.json` (ngưỡng, thống kê và log đổi lệnh cục bộ). Không lưu ảnh. Baseline `--check-pick` vẫn đạt. Chưa ghép lệnh webcam vào MuJoCo.

### Bước 1 · Kiểm tra từng tư thế với kẹp mở

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-waypoints` hoặc thay bằng `--waypoints` để xem phím 1–5, 0 reset. Nhất đã xác nhận cả 5 điểm trong Viewer. Tâm hộp sau reset (0,32 / −0,16 / 0,309892), đích (0,32 / −0,32 / 0,28) m world. Giữ lệnh trái ở home.

| Phím và điểm | Z mục tiêu (m) | Sai số sau vật lý (mm) | Lệch hướng xuống (°) | Hở má–bàn cuối (mm) |
|---|---:|---:|---:|---:|
| 1 Trên hộp | 0,409892 | 0,361 | 0,17 | 123,04 |
| 2 Tâm hộp | 0,309892 | 0,439 | 0,05 | 23,00 |
| 3 Cao độ nâng | 0,419892 | 0,397 | 0,17 | 133,06 |
| 4 Trên đích | 0,419892 | 0,327 | 0,09 | 132,76 |
| 5 Thả | 0,315000 | 0,296 | 0,00 | 28,26 |

IK thêm ràng buộc hướng xuống, yaw +90°, bù trọng lực tĩnh qua actuator. Grip 0,65 cho khe 92,98 mm. Không ghi nhận robot chạm bàn hoặc hộp. Từng điểm reset riêng trước khi chạy chuỗi ở Bước 2.

### Bước 2 · Chạy kịch bản gắp–đặt

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-pick` hoặc thay bằng `--pick` để mở Viewer. Nhất đã xác nhận chuỗi trong Viewer.

- Hai lượt headless và một lượt Viewer hoàn tất chín pha. Các lượt phát triển này chưa được chấm đủ tiêu chí.
- Khi cố tình giữ kẹp mở, chương trình báo timeout ở pha close sau 1,50 s đúng dự kiến.

### Bước 3 · Kiểm chứng kết quả

- Đạt 2/2 lượt chấm từ reset (1 headless, 1 Viewer) trên cùng bố trí. Không có pha thất bại.
- Đáy hộp cách bàn 114,282 mm cuối lift và 114,373 mm cuối transport. Hai má tiếp xúc suốt lift, transport và lower. Kết thúc retreat lúc 10,62 s. Tâm cuối world (0,3188746 / −0,3190568 / 0,3098922) m. Khoảng dư trong đích 28,580 mm. Trong 2 s tiếp theo hộp chỉ chạm bàn, trôi < 0,000001 mm và xoay tối đa 0,000005° so với đầu cửa sổ (dung sai thử 1 mm, 1°).

### Kết luận và vấn đề còn lại

Kịch bản đạt tiêu chí trên bố trí đã thử. Các lượt này không tính vào demo mimic. 8/8 unit test hiện có đạt. Còn cảnh báo prefix XML khi biên dịch cảnh. Chưa thử thay đổi bố trí. Phần ghép camera và luồng ghi thuộc Day 10.

**Day 08 · Hoàn thành 4/4 bước dựng cảnh và kiểm tra tầm với trong MuJoCo** · [Log ba điểm](../../results/day08/reach.csv) · [Phân tích và lần thử gặp va chạm](REPORT.md#tầm-với-của-trung-điểm-hai-má-kẹp)

**Vision bổ sung · So sánh tracking 2D.** Từ gốc repo chạy `.venv/bin/python tools/openarm/vision.py --source webcam --compare hand --seconds 90` rồi thay `hand` bằng `tag`. Hai lượt mỗi phương pháp, webcam 640 × 480. MediaPipe 1.050/1.050 frame hợp lệ, trung vị/p95 xử lý 12,97/19,22 ms. AprilTag 967/1.050, 5,26/6,38 ms. Chọn MediaPipe thử chụm ngón, giữ AprilTag làm đối chứng. [Chi tiết và giới hạn](REPORT.md#so-sánh-bám-vạch-bằng-webcam-rgb). Chưa bù lệch thẻ gắn tay hay đo sai số 3D độc lập. 18/18 kiểm thử đạt.

Từ thư mục gốc, chạy từng lệnh. Nhất đã xem các điểm trong Viewer. Dùng `--scene` để thả lại hộp (0), mở (O), đóng (C). Trong `--reach`, 0 reset, 1 trên hộp, 2 tại hộp, 3 trên đích. Mỗi điểm bắt đầu từ home.

```bash
.venv/bin/python tools/openarm/view_pedestal.py --scene
.venv/bin/python tools/openarm/view_pedestal.py --reach
.venv/bin/python tools/openarm/view_pedestal.py --check-scene
.venv/bin/python tools/openarm/view_pedestal.py --check-contacts
.venv/bin/python tools/openarm/view_pedestal.py --check-reach
```

- XYZ world (m) của tâm mặt bàn (0,35 | −0,22 | 0,28), tâm hộp lúc thả (0,32 | −0,16 | 0,37), tâm đích (0,32 | −0,32 | 0,28). Hộp cạnh 60 mm, khối lượng 100 g. Sau 1 s, Z tâm hộp 0,3098922 m, 4 điểm tựa. Kẹp mở hết tại home đạt 139,099 mm. Không có contact robot–bàn trong 2.000 bước thử tại home.
- Thử mở hết và nhắm tâm hộp Z = 0,310 m gây chạm bàn và đế kẹp chạm hộp. Chuyển sang grip 0,65, nâng điểm tại hộp 20 mm. Cả ba lượt đã chỉnh đều không có contact robot–bàn hay robot–hộp. Đã chạy lại ba lệnh headless, `--check-lift` và 8/8 unit test hiện có. `--check-reach` tạo lại CSV.

| Điểm XYZ world (m) | FK (mm) | Sau vật lý (mm) | Lệch hướng xuống | Khe kẹp (mm) |
|---|---:|---:|---:|---:|
| Trên hộp (0,32 / −0,16 / 0,41) | 0,062 | 15,002 | 76,20° | 93,43 |
| Tại hộp (0,32 / −0,16 / 0,33) | 0,299 | 16,297 | 60,37° | 93,28 |
| Trên đích (0,32 / −0,32 / 0,41) | 0,070 | 17,990 | 74,89° | 93,41 |

Còn cảnh báo prefix XML và sai số khi chịu tải. IK chỉ điều khiển XYZ. Cần kiểm tra hướng tiếp cận và độ sâu bằng Viewer trước khi thử đóng kẹp lên vật. Chưa thực hiện chuỗi gắp–đặt, chưa so sánh tracking D415.

**Day 07 · Hoàn thành 3/3 bước thử IK vị trí** · [Log XYZ world và sai số](../../results/day07/ik.csv). Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-ik` từ gốc dự án. Mỗi ca CSV bắt đầu từ home. X đích 0,216 m và Y đích −0,1525 m.

**Vision bổ sung · One Euro Filter.** Webcam 640 × 480, AprilTag ID 0, cạnh giả định 56,97 mm. Chạy từ gốc repo với `.venv/bin/python tools/openarm/vision.py --source webcam --filter-test --seconds 90`. Thêm `--short-sweep` cho lượt 3. Tốc độ 30 FPS. Ba lượt có RMS 3D khi giữ (mm ước tính) thô → lọc lần lượt 27,233 → 26,946, 1,270 → 1,246 và 2,927 → 2,666. Hai lượt đầu thiếu cặp qua mốc nhanh. Lượt ngắn có trễ trung vị 88,6 ms chậm (4 cặp), 72,6 ms nhanh (2 cặp), pha nhanh nhận 254/299 frame. Chưa chốt tham số, chưa áp dụng vào điều khiển robot. Xem [phân tích](REPORT.md#đánh-giá-one-euro-filter-trên-apriltag).
- Đã khôi phục nhóm hiển thị mặc định 0–3 khi dùng phím số trong Viewer. Render EGL với camera cố định khớp ảnh gốc sau khi giả lập đổi nhóm. Nhất đã kiểm tra xong các phím trên bản sửa.

| Ca | Z đích (m) | Vòng | Sai lệch FK (mm) | Khoảng cách sau 1 s (mm) |
|---|---:|---:|---:|---:|
| Home | 0,477 | 0 | 0 | 10,090 |
| Nâng 3 cm | 0,507 | 4 | 0,0735 | 9,445 |
| Ngoài tầm | 1,977 | 100 | 889,4022 (lần thử cuối) | 1.509,114 (giữ home) |

Ca ngoài tầm báo lỗi và không áp nghiệm. Thử riêng với lệnh nâng hợp lệ cũng giữ nguyên ctrl. Lệnh tay trái và kẹp ở home. Viewer đã mở bằng `.venv/bin/python tools/openarm/view_pedestal.py --ik-lift`. 0 reset, 1 nâng từ home, 2 chạy vật lý ở home, 3 thử xa từ trạng thái hiện hành. Cam là đích, tâm vòng xanh là FK. Chưa ràng buộc hướng hay xử lý sai số khi chịu tải. Cảnh báo prefix XML cũ vẫn xuất hiện.

**Bước 2** · `.venv/bin/python tools/openarm/view_pedestal.py --check-lift` và `--ik-lift` (Viewer, 1 chạy lại từ home, 0 reset). Đích Z +30 mm, IK vị trí đạt sau 4 vòng với sai số FK 0,0735 mm. Sau 1 s vật lý, Z tăng 21,057 mm và sai số XYZ còn 9,445 mm. Thử giới hạn 1 vòng giữ nguyên lệnh hợp lệ trước đó. Chưa ràng buộc hướng.

**Bước 1** · `.venv/bin/python tools/openarm/view_pedestal.py --check-jacobian` đạt 7/7 cột J1–J7 (DoF 9–15) qua sai phân trung tâm tại home. Site và marker dùng XYZ world (m). Tăng J1 0,5° trên bản sao FK cho sai lệch tuyến tính hóa 0,011740 mm. Trạng thái chính và lệnh hai tay vẫn ở home.

**Day 06 · Hoàn thành 4/4 bước mô phỏng** · Ubuntu 24.04.5 LTS. Nhất đã kiểm tra Viewer. [Phân tích phép ánh xạ](REPORT.md#đối-chiếu-chiều-và-tỷ-lệ-theo-từng-trục) · [HandCommand](CONTRACT.md)

**Vision bổ sung · Hiệu chuẩn nội tại webcam.** Đã chuẩn bị `results/day06/board.png` (8 × 5 ô, 28 góc trong). Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --calibrate --seconds 120` từ gốc repo. Thu 20 góc nhìn, dùng 16 để ước lượng và 4 để kiểm tra sai số chiếu lại theo pixel. 12/12 kiểm thử đạt trên dữ liệu thử. Lượt thử bằng ảnh chụp lại màn hình đạt 20/20 góc nhìn trong 63,310 s (28,64 FPS). RMS 16 góc hiệu chuẩn 0,3310 px, 4 góc kiểm tra 0,3966 px, p95 0,8042 px. Không đạt kiểm tra chất lượng vì ít nhất tỷ số fx/fy = 1290,21/1677,79 ≈ 0,769 ngoài khoảng thử (0,8 đến 1,25). Không lưu NPZ, chưa đo mm. Lượt 2 dùng bảng gốc, đạt 20/20 góc trong 27,005 s (29,59 FPS). RMS hiệu chuẩn 0,1639 px, kiểm tra 0,1054 px, p95 0,1961 px. Đã đọc lại thông số nội tại 640 × 480 từ `results/day06/webcam0.npz`. Chưa kiểm chứng XYZ theo mm hoặc ánh xạ camera sang robot.

**AprilTag tương đối.** Từ gốc repo chạy `.venv/bin/python tools/openarm/vision.py --source webcam --tag-axes --seconds 120`. Lượt đầu 29,10 FPS đạt 4/6 chiều (lên, xuống, xa, gần). Dùng `--tag-horizontal --seconds 75` thay hai tùy chọn cuối để đo lại với vạch tím, 30,00 FPS đạt 2/2 chiều ngang. 13/13 unit test đạt. Chỉ kiểm tra dấu theo đơn vị cạnh thẻ, chưa đo sai số mm trên bàn, chưa gửi lệnh robot.

**XYZ ước lượng trên iPhone 12 Pro Max.** Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --tag --calibration results/day06/webcam0.npz --edge-mm 56.97 --seconds 60`. Cạnh thẻ 56,97 mm giả định ảnh gốc vừa chiều rộng màn hình dọc. 1.652/1.801 frame có ID 0, 30 FPS, 15 lần mất và 15 lần nhận lại. Không lưu ảnh hay chuỗi XYZ. Nhất đã xác nhận chiều Z. Chưa đo sai số tại điểm chuẩn độc lập.

**Đo cặp thẻ.** Mở `results/day06/tag-pair.png` vừa chiều rộng màn hình dọc. Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --tag-pair --seconds 60`. Lượt 90 s đầu không đủ dữ liệu. Sau khi đổi điều kiện khởi động thành ≥80% frame đủ cặp trong 2 s, lượt đo 10 s đạt 299/301 frame đủ cặp, 30 FPS. Khoảng cách tâm trung vị 64,594 mm so với 64,091 mm danh nghĩa. Độ lệch chuẩn Z của ID 0/1 là 1,413/0,914 mm. Đây là kiểm tra nhất quán nội bộ, chưa xác nhận độ chính xác tuyệt đối.

Từ thư mục gốc, chạy từng lệnh. Trong Viewer, phím 1–7 xem lại các mẫu, mặc định là mẫu 3.

```bash
.venv/bin/python tools/openarm/view_pedestal.py --check-references
.venv/bin/python tools/openarm/view_pedestal.py --check-axes
.venv/bin/python tools/openarm/view_pedestal.py --check-markers
.venv/bin/python tools/openarm/view_pedestal.py --markers
.venv/bin/python -m unittest discover -s tests
```

Mốc tay giả lập trong hệ camera (0,04 | −0,02 | 0,54) m. Mốc robot là site phải `right_ee_control_point` tại home trong MuJoCo world (0,216 | −0,1525 | 0,477) m, cách trung điểm đầu ngón khoảng 163,8 mm. Tay đứng yên sau 50 ms giữ đích tại home.

**Độ dịch chuyển từ mốc, đơn vị mm** · Đạt 12/12 phép thử. Không mẫu nào bị cắt biên trong bảng này.

| Tay giả lập | Δ camera | Δ đích world, scale 0,5 | Δ đích world, scale 1 |
|---|---|---|---|
| Sang phải | X +80 | Y −40 | Y −80 |
| Sang trái | X −80 | Y +40 | Y +80 |
| Hạ | Y +80 | Z −40 | Z −80 |
| Nâng | Y −80 | Z +40 | Z +80 |
| Ra xa | Z +10 | X +5 | X +10 |
| Lại gần | Z −10 | X −5 | X −10 |

- Marker đạt 7/7 mẫu, đã render EGL. Phím 1–7 cho Z đích lần lượt 477, 477, 557, 577, 577, 577, 527 mm. Mẫu 4 yêu cầu 627 mm và bị chặn ở 577 mm. Mẫu 5–6 giữ nguyên đích và grip 0,8 khi mất dấu rồi lấy lại mốc. Tâm vòng xanh là FK, chấm cam là đích. FK giữ ở 477 mm. Mũi tên (0, 0, −1) chỉ hướng tiếp cận từ trên xuống, chưa chốt góc xoay quanh hướng này.
- Chạy lại `--check-hand`, `--check-fk` và 8/8 unit test đều đạt. Cảnh báo prefix rỗng của XML không cản trở. Chưa chạy IK hay xác minh khả năng với tới.
- Cần xác nhận với Vision (A) điểm đại diện tay, bù lệch AprilTag, trục camera X phải/Y xuống/Z xa, đơn vị mét, phép xoay sang world và tỷ lệ thao tác. Thống nhất grip 0 đóng/1 mở, thời gian monotonic theo giây, valid và confidence. Tuổi tối đa 0,2 s và ngưỡng 0,7 chỉ dùng thử. Chưa có điểm chuẩn độc lập, sai số D415 theo mm chưa đo. Trước khi điều khiển cần xác nhận TCP và vùng làm việc.

**Day 05 · Hoàn thành 3/3 bước mô phỏng** · Ubuntu 24.04.5 LTS, chạy headless. [Giao tiếp Vision](CONTRACT.md) · [Số liệu FK](REPORT.md#động-học-thuận-của-kẹp-phải)

**Vision bổ sung · AprilTag 36h11 ID 0.** Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --tag --seconds 45`. Thẻ cục bộ trong `results/day05/tag36h11-id0.pdf` (cạnh viền đen thiết kế 40 mm) và PNG cùng tên. Webcam 640 × 480, 1.170 frame trong 45,006 s, 25,97 FPS, 0 frame có ID 0. Chưa xác nhận thẻ đã nằm trong ảnh. Lượt thứ hai với `--seconds 60` nhận ID 0 trong 1.345/1.753 frame (60,016 s, 29,19 FPS), 5 lần mất dấu và 4 lần nhận lại. Nhất xác nhận khung bám đúng mã trên điện thoại. Cuối lượt không thấy thẻ. Chưa hiệu chuẩn, chỉ dùng pixel. 10/10 test đạt, gồm nhận lại thẻ và ước lượng XYZ trên ảnh giả lập.

Từ thư mục gốc, chạy lần lượt:

```bash
.venv/bin/python tools/openarm/view_pedestal.py --check-home
.venv/bin/python tools/openarm/view_pedestal.py --check-fk
.venv/bin/python tools/openarm/view_pedestal.py --check-hand
.venv/bin/python -m unittest discover -s tests -v
```

- Reset đạt. Site `right_ee_control_point` tại home có XYZ world (0,2160 | -0,1525 | 0,4770) m, cách trung điểm hai geom đầu ngón 163,8 mm. Sau 0,5 s với lệnh J1 +2°, đo +0,94022°. Site dịch 3,847 mm so với home và cách lượt giữ lệnh 11,129 mm.
- Tay giả nâng 8 cm cho Z mục tiêu 0,517 m và 0,557 m ở tỷ lệ 0,5 và 1. X, Y giữ nguyên. Z đo luôn 0,477 m vì chưa có IK. Kiểm tra riêng mất dấu và mẫu cũ 0,30 s ở cả hai tỷ lệ đều giữ XYZ và grip 0,8. Mẫu hợp lệ đầu tiên đặt lại mốc, không làm nhảy đích. Đạt 8/8 unit test hiện có.
- Cần xác nhận với Vision (vai trò A) điểm đại diện tay chung cho MediaPipe và AprilTag, XYZ camera theo mét (X phải, Y xuống, Z xa), phép đổi sang world, grip 0 đóng/1 mở, cùng đồng hồ monotonic tính bằng giây cho t_capture và now_s. Khi mất dấu gửi valid=false, XYZ và grip là None. Cần đo lại ngưỡng tuổi 0,20 s và confidence 0,7 cho từng tracker.
- Ma trận thử và trần Z home + 0,10 m chưa được hiệu chuẩn. Chưa đo D415, thử che AprilTag hay xác nhận vùng với tới. Cảnh báo prefix XML cũ không cản trở kiểm thử. Cần xác định TCP trước khi dùng IK.

**Day 04 · Hoàn thành 4/4 bước điều khiển mô phỏng** · [Log 34 mẫu](../../results/day04/controls.csv) · [Phương pháp và kết quả](REPORT.md#điều-khiển-từng-khớp-phải)

**Vision bổ sung · Webcam RGB và MediaPipe.** Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --hands --seconds 40` từ gốc repo. MediaPipe 1.5.0 CPU, OpenCV Contrib 5.1.0 trong .venv/vision. Đã đo 1.131 frame trong 40,008 s, 28,24 FPS, 772 frame có 21 điểm và 359 frame NO HAND. Không lưu ảnh. Kiểm thử ảnh trống và tâm giả lập (200, 200) px đạt. Chờ Nhất xác nhận hiển thị. Chưa có XYZ theo mét, chưa phát HandCommand. Phần AprilTag được ghi ở Day 05.

- Chạy từ gốc dự án với `.venv/bin/python tools/openarm/view_pedestal.py --keyboard`. Nhất xác nhận các phím hoạt động trên Ubuntu. Viewer thoát mã 0.

| Phím | Tác dụng |
|---|---|
| 1–7 | Chọn J1–J7 tay phải |
| `=` / `-` | Tăng / giảm mục tiêu 2° trong giới hạn actuator |
| O / C | Mở / đóng kẹp phải |
| 0 | Reset toàn robot về home |

- Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-controls` để tái tạo CSV. Kiểm thử headless qua bộ xử lý phím đạt 14/14 lượt đúng dấu thay đổi qpos sau 0,5 s. Các lệnh còn lại giữ giá trị home. Kẹp mở → đóng → mở đạt 139,099 → 0,102 → 139,099 mm. Cả 15 lần reset khôi phục đúng qpos, ctrl, qvel và thời gian.
- Các chế độ `--check-home`, `--headless`, `--check-j1`, `--check-grip` đều chạy thành công. `.venv/bin/python -m unittest discover -s tests` đạt 8/8 kiểm thử có sẵn.
- Cảnh báo prefix rỗng của XML vẫn xuất hiện khi nạp. Chưa thấy lỗi chặn mô phỏng. Góc đo có thể lệch mục tiêu dưới tải. Chưa thử gắp vật, D415, FK hoặc nhận HandCommand. Chờ yêu cầu Day 05.

**Day 03 · Hoàn thành 4/4 bước mô phỏng** · Dùng lại Python 3.12.3 trong `.venv`. Cài lại bằng `.venv/bin/python -m pip install mujoco==4.2.0 openarm-mujoco==3.1.0`. Đã import cả hai gói và xác nhận phiên bản. `.venv/bin/python -m pip check` không báo lỗi.

- `.venv/bin/python tools/openarm/view_pedestal.py --headless` nạp `.venv/share/openarm_mujoco/v2/pedestal/pedestal.xml` (position.xml), khởi tạo home ID 0, chạy 100 bước × 0,001 s = 0,1 s.
- `.venv/bin/python tools/openarm/view_pedestal.py` đã khởi chạy ngoài sandbox vì sandbox không mở được :0. Render riêng thành công RGB 320×240. Nhất xác nhận thấy robot hai tay. Viewer thoát mã 0. MuJoCo cảnh báo prefix rỗng khi lưu model, chưa xuất XML.
- `.venv/bin/python tools/openarm/view_pedestal.py --check-home` đạt. Tay phải qpos 9–17, ctrl 8–15, hai ngón dùng chung một actuator qua ràng buộc joint. Reset bằng API khôi phục qpos, ctrl, qvel và time của cả model đúng keyframe home. Đã chạy lại cả hai chế độ kiểm thử và 8/8 unit test hiện có đều đạt. Xem [bảng giới hạn](REPORT.md#kiểm-chứng-openarm-v2-pedestal).
- Đã chọn ba kết quả cho Git gồm CSV thống kê Cell, hình retargeting giả lập và [ảnh home](../../results/day03/pedestal-home.png) render bằng MuJoCo EGL 960×720. Dataset và cache vẫn ở máy.

**Day 02 hoàn thành 6/6 bước** · [Phương pháp và kết quả](REPORT.md#2-lựa-chọn-phương-pháp-thu-trình-diễn) · [Giao diện và ví dụ hai chiều](CONTRACT.md)

- Chọn Live Shadowing với XYZ tương đối, hướng gắp cố định và chụm ngón. MediaPipe + depth và AprilTag cần được so sánh bằng phép đo thực tế.
- Chạy `.venv/bin/python tools/openarm/retargeting.py` và `.venv/bin/python -m unittest discover -s tests -v`. Đã chạy lại, đạt 8/8. Hình `results/day02/retargeting-3d.png` có 25/81 mẫu bị giới hạn X. Lệnh tạo hình nằm trong phụ lục báo cáo.
- Ma trận, vùng làm việc và ngưỡng 0,2 s, 0,7 chỉ dùng để thử. Chưa đo D415, chạy MuJoCo, IK hoặc thu demo chính thức. A/B là vai trò mô-đun trong dự án cá nhân.
- **Vision bổ sung · Webcam RGB.** Chạy `.venv/bin/python tools/openarm/vision.py --source webcam --seconds 20` từ gốc repo (OpenCV headless và ffplay). Nhận 486 frame 640 × 480 trong 20,035 s, 24,21 FPS sau 5 frame khởi động. Chỉ hiển thị, không lưu hình. Nhất đã xác nhận cửa sổ hiển thị bình thường.
- Đã cài `pyrealsense2==2.59.2.11152` trong .venv. USB và SDK không thấy D415. Khi có thiết bị dùng `--source d415`. Chưa xác minh căn depth theo RGB hoặc độ sâu tại tay. Thử mảng giả có 3.200 pixel thiếu trong ô 80 × 80 cho kết quả đúng 50%.

**Day 01 hoàn thành 6/6 bước** · Đọc và đối chiếu episode 0 của OpenArm Cell trên CPU. Xem [báo cáo và bảng ánh xạ](REPORT.md), [hướng dẫn tiếng Việt](../../README.md) hoặc [English](../../README.en.md).

- Step 6 đã thử tải từ cache trống và chạy lại ngoại tuyến với môi trường hiện có. Đã giới hạn thời gian tải sau một lần video bị treo. Ba ảnh, CSV và HTML tạo lại trùng từng byte với bản lưu.
- Từ gốc repo, chạy `.venv/bin/python tools/openarm/day01.py --episode 0 --offline` rồi `OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py`. Cả 263 frame khớp chỉ số, task, state và action. Chênh lệch timestamp tối đa 0,445 µs. Chỉ giải mã camera ceiling.
- Chạy `.venv/bin/python tools/openarm/analyze_episode.py` và `.venv/bin/python tools/openarm/visualize_episode.py`. Mở `results/day01/episode-0.html`. Kẹp phải có độ lệch tuyệt đối lớn nhất 0,32586 ở frame 190.
- Giới hạn còn lại gồm đơn vị và chiều kẹp, bốn camera khác và cài đặt lại trên máy mới. Chưa chạy D415, Pedestal hoặc IK. Chưa có lượt mimic chính thức.
