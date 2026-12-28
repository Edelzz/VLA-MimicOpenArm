# Quy ước kỹ thuật dự kiến · Nguyễn Văn Nhất kiểm chứng vào ngày 02

## Giao tiếp
- Theo dõi bàn tay → điều khiển robot qua `HandCommand`. Ví dụ giả lập để test hợp đồng, không dùng như lệnh thật.
```json
{"t_capture":12.35,"xyz_camera_m":[0.04,-0.02,0.54],"grip":0.8,"valid":true,"confidence":0.91,"tracker":"synthetic"}
```
- Tọa độ camera theo mét. Chốt trục x phải, y xuống, z ra xa camera. Nếu SDK khác, mô-đun camera chuẩn hóa. Mô-đun này cung cấp hiệu chuẩn và mốc trung tính. Bộ ánh xạ chuyển đổi đúng một lần sang hệ mô phỏng. So sánh dịch chuyển bàn tay với mốc, xoay theo hệ trục, nhân tỉ lệ, cộng vị trí đầu kẹp trung tính và giới hạn vùng với tới. Kiểm tra từng trục. Không tự giả định camera thật và bàn ảo cùng gốc.
- Grip 0 đóng, 1 mở. Bộ điều khiển kẹp ánh xạ sang giới hạn actuator thực của model. Kiểm tra tay trái giữ home. Bỏ mẫu sai thứ tự, mất dấu, quá hạn hoặc không hữu hạn. Giữ mục tiêu gần nhất, giữ kẹp và lấy lại mốc khi nối lại.
- Mô phỏng → bộ ghi dữ liệu qua `RobotSample` gồm episode_id, t_obs, t_action, sim_step, qpos, qvel, action, rgb, t_rgb. Mô-đun mô phỏng cung cấp tên và đơn vị kênh, 7 khớp phải theo radian và kênh kẹp theo model. Ghi lệnh đã áp dụng sau giới hạn. Gắn ảnh với thời điểm render thật. Không lấy timestamp thiết bị trừ trực tiếp cho đồng hồ máy. Dùng cùng mốc monotonic cho độ trễ, chuyển sang timestamp lưu trữ theo schema đã cài.
- Metadata phụ gồm seed, trạng thái đầu đủ để reset, phiên bản model, cấu hình điều khiển, timestep, pose vật và đích, mã phương pháp, lý do lỗi. Không chèn tùy tiện vào schema chuẩn. Ánh xạ bằng episode_id.

## Kiểm thử và nghiên cứu
- Kịch bản → bàn phím → mimic. Hai cách tracking là MediaPipe + depth và AprilTag có hiệu chuẩn lệch tới cùng điểm bàn tay. Cố định cách nhận chụm ngón, đường đi và điều kiện. Ghi số lần, sai số 3D tại điểm chuẩn độc lập, độ rung, tỷ lệ mất dấu, độ trễ nhận frame tới áp lệnh, sai số IK và pha lỗi. Dùng mm, ms, trung vị và p95. Tách dữ liệu thử khỏi đợt chính thức.
- Đề xuất hộp cạnh 6 cm, đáy nâng ít nhất 5 cm, thả hoàn toàn trong đích và ổn định 2 giây. Chốt dung sai trước đợt thu. Không teleport hay gắn cứng vật. Đổi vị trí hộp và đích. Test âm gồm đẩy vào đích, rơi sớm và chưa nhả kẹp.
- Nhật ký mỗi lần gồm trial_id, phase, operator, method, scene_seed, layout, commit, success, failure_reason, error_mm, latency_ms, valid, replay_ok, episode_id, notes. Ghi cả thất bại hợp lệ. Dừng nếu n >= 20 và 10 * successes < 3 * n. Test 5/20 dừng, 6/20 tiếp tục, 6/21 dừng. Kiểm tra sau từng lượt từ lượt 20. Khi đủ 20 thành công, xác minh chất lượng và báo số đã đạt từng bước.
- Kiểm tra bằng openarm-dataset-validate, chuyển LeRobot và đọc lại. Khôi phục trạng thái đầu, áp lại action theo bước vật lý và so sánh quỹ đạo, kết quả, sai khác vị trí cuối. Phát video hoặc đặt trực tiếp qpos không chứng minh replay. Ghi rõ số demo đã kiểm tra và số replay thành công.
- Khảo sát A live shadowing, B bắt chước theo vật, C học từ sửa lỗi. A, B, C là mã phương pháp nghiên cứu. Mỗi tuần báo cáo chạy thật 30 phút. Nếu vướng quá một ngày, ghi cách tái hiện và nêu rõ hỗ trợ cần thiết trong STATUS.md. Nộp khảo sát 2–3 trang tuần 1, repo có README, nguồn và giấy phép, dataset, báo cáo cuối tối đa 5 trang và demo 10 phút. Trả lời độ chính xác camera, dữ liệu cần ghi, nguyên nhân lỗi lớn nhất và lựa chọn tiếp theo.
- Nguồn: https://github.com/enactic/openarm_mujoco · https://github.com/enactic/openarm_dataset · https://docs.openarm.dev/dataset/
