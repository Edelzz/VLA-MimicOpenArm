# OpenArm Camera Mimic — Điều khiển robot mô phỏng và thu thập dữ liệu học bắt chước

**Báo cáo nghiên cứu đang cập nhật** · Người thực hiện độc lập · Nguyễn Văn Nhất

## Tóm tắt

Nghiên cứu đặt câu hỏi liệu có thể thu trình diễn gắp–đặt cho OpenArm bằng camera quan sát bàn tay người mà không cần tay máy dẫn hay không. Trong mười ngày đầu, tác giả kiểm tra ba điều kiện để thực hiện thí nghiệm này. Thứ nhất, bộ ghi phải phân biệt trạng thái quan sát với lệnh điều khiển. Thứ hai, tay máy phải gắp được vật bằng tiếp xúc trong mô phỏng. Thứ ba, luồng lệnh phải điều khiển được tay máy và cho phép truy xuất ảnh tương ứng với từng trạng thái.

Trên một lượt OpenArm Cell gồm 263 mẫu, PyArrow và LeRobot SDK cho kết quả trùng khớp ở cả 16 kênh trạng thái và 16 kênh hành động. Trên OpenArm 2.0 V2 Pedestal trong MuJoCo, kịch bản gắp hộp cạnh 60 mm đạt cả hai lượt kiểm tra ở cùng một bố trí. Trong phép thử riêng với chuyển động tay giả lập, hệ thống ghi và đọc lại 105 mẫu đồng bộ. Thời gian trung vị từ quan sát đến khi ảnh sẵn sàng là 44,28 ms. Kết quả xác nhận các thành phần mô phỏng hoạt động cùng nhau. Khả năng điều khiển bằng tay người vẫn cần được đo từ đầu đến cuối với webcam RGB.

## 1. Đặt vấn đề và phạm vi

Khi robot đang khép kẹp quanh một vật, ảnh có thể cho thấy hai ngón vẫn đang di chuyển dù bộ điều khiển đã nhận lệnh đóng. Nếu dùng vị trí hiện tại làm nhãn cho lệnh điều khiển, mô hình có thể học cách giữ nguyên tư thế. Câu hỏi đầu tiên là làm thế nào ghép đúng ảnh, trạng thái và hành động của cùng một lượt thao tác.

Hệ thống điều khiển tay phải và kẹp của OpenArm 2.0 Pedestal trong MuJoCo, giữ tay trái ở tư thế ban đầu. Mục tiêu là 10 lượt gắp–đặt thành công với vị trí hộp và đích thay đổi. Dữ liệu tham khảo dưới đây không được tính vào kết quả của dự án.

### Câu hỏi nghiên cứu và cách kiểm chứng

| Câu hỏi | Bằng chứng được sử dụng | Phạm vi suy luận |
|---|---|---|
| Ảnh, trạng thái và lệnh có thể ghép đúng thời điểm không? | Đối chiếu hai bộ đọc Cell và mở lại bản ghi Pedestal theo bước vật lý | Kiểm tra cấu trúc và đồng bộ trong mô phỏng |
| Sai số IK nhỏ có đủ để gắp vật không? | So sánh nghiệm FK, vị trí sau vật lý, hướng kẹp và tiếp xúc | Đánh giá khả năng tiếp cận và giữ hộp trong cảnh đã chọn |
| Tín hiệu bàn tay có thể thay thế tay máy dẫn không? | Thử tín hiệu giả lập trước khi đo trên người | Chưa đủ dữ liệu để kết luận về người điều khiển |

Đơn vị đánh giá thành công là một lượt từ lúc reset đến hết khoảng kiểm tra sau khi nhả. Một lượt có nhiều mẫu theo thời gian. Vì vậy 105 mẫu ghi liên tiếp không tương ứng với 105 lần gắp. Phạm vi hiện tại chỉ gồm MuJoCo, không điều khiển động cơ thật và chưa huấn luyện mô hình VLA.

## 2. Lựa chọn phương pháp thu trình diễn

### 2.1. Tiêu chí và ba hướng tiếp cận

Câu hỏi thực nghiệm là liệu một người có thể dùng webcam RGB điều khiển kẹp phải của OpenArm 2.0 Pedestal để gắp hộp trong MuJoCo, đồng thời thu được lệnh robot có thể phát lại. Không dùng tay máy dẫn (*leader arm*). Ba hướng dưới đây được so sánh theo nguồn tạo lệnh, thiết bị, khả năng chạy trên CPU và giá trị của dữ liệu thu được. Mức khả thi là đánh giá kỹ thuật cho bốn tuần, chưa có phép đo bám tay người bằng webcam trên Pedestal.

| Hướng | Đầu vào → đầu ra | Lợi thế | Chi phí và rủi ro | Khả thi |
|---|---|---|---|---|
| A · Live Shadowing, bám tay trực tiếp | Vị trí tay và độ chụm ngón theo thời gian → mục tiêu kẹp → lệnh khớp sau giới hạn | Người thao tác nhìn cảnh mô phỏng và tự sửa chuyển động. Có thể ghi lệnh ngay cả khi chưa có mô hình học. | Cần RGB-D, hiệu chuẩn, phản hồi hình ảnh và điều khiển đủ nhanh. Rung và mất dấu truyền sang mục tiêu kẹp. | Cao nhất nếu giới hạn ở XYZ, hướng gắp cố định và một kẹp. |
| B · Manipulation Imitation, bắt chước thao tác theo vật | Video người di chuyển vật hoặc demo robot có thông tin vật → quỹ đạo thích nghi với bố trí mới, hoặc chính sách học trong mô phỏng | Có thể giữ quan hệ kẹp–hộp khi vị trí hộp thay đổi. | Video người không cung cấp trực tiếp lệnh OpenArm. Cần ước lượng tư thế vật, xác định điểm gắp, xử lý che khuất và kiểm tra tiếp xúc. | Trung bình cho phân tích hộp đã biết trong MuJoCo, thấp cho tự động hóa từ video người. |
| C · Online Learning, học tương tác qua sửa lỗi | Chính sách hiện có chạy trong mô phỏng → người hướng dẫn gán hành động cho trạng thái đã gặp → cập nhật chính sách | Thu được ví dụ phục hồi ở nơi robot hay đi sai. | Cần chính sách ban đầu, công cụ gán nhãn và nhiều vòng huấn luyện, đánh giá. Lượt có trợ giúp phải được tách riêng. | Thấp cho mục tiêu thu ban đầu. Có thể ghi pha lỗi ngay để nghiên cứu sau. |

Ví dụ khi hộp dịch sang phải, ở A người điều khiển tự dịch tay theo hình ảnh. Ở B thuật toán chuyển đoạn tiếp cận theo vị trí mới của hộp. Ở C nếu chính sách vẫn đưa kẹp về vị trí cũ, người hướng dẫn cung cấp hành động sửa tại chính trạng thái lệch đó. Trong DAgger, việc cập nhật có thể diễn ra sau mỗi đợt thu. Điều khiển trực tiếp bằng tay chưa đồng nghĩa với học trực tuyến.

### 2.2. Bằng chứng từ bảy công trình

**Điều khiển và ghi trình diễn**

- [Open-TeleVision](https://arxiv.org/html/2407.01512v1) dùng kính VR để theo dõi đầu, cổ tay và bàn tay, chuyển các tư thế thành mục tiêu khớp robot và trả hình ảnh lập thể từ ZED Mini. Phản hồi thị giác giúp người vận hành tự điều chỉnh. Với một D415, đề xuất chỉ dùng chuyển động bàn tay tương đối và xem MuJoCo trên màn hình. Khả thi hơn việc tái tạo hệ thống VR, nhưng thiếu phản hồi lập thể và chưa chứng minh học từ 1–5 demo.
- [ARMimic](https://arxiv.org/html/2509.22914v1) dùng kính XR như Quest 3 và camera cố định để thu thao tác của người, suy ra tư thế đầu công tác rồi hiển thị robot ảo chồng lên cảnh. Lợi ích là phát hiện tư thế khó với tới và nguy cơ va chạm ngay khi thu. D415 đơn lẻ không thay thế toàn bộ hệ XR. Có thể áp dụng riêng phản hồi về vùng với tới trong MuJoCo. Dữ liệu dễ thu hơn chưa chứng minh khả năng học từ vài mẫu.

**Chuyển thao tác và tạo thêm dữ liệu**

- [DITTO](https://arxiv.org/abs/2403.15203) nhận một video RGB-D, tách vật đang thao tác khỏi các vật tham chiếu, ước lượng chuyển động tương đối rồi tìm lại vật trong cảnh mới để biến đổi quỹ đạo. [Thử nghiệm gốc](https://arxiv.org/pdf/2403.15203) dùng Franka Panda. D415 phù hợp về loại tín hiệu, nhưng phải giải quyết phân đoạn, nhận dạng lại, lựa chọn điểm gắp và khả năng với tới của OpenArm. Đây là hướng trực tiếp để thử một demo với bố trí mới. Với vật có hình dạng mới, cần kiểm tra lại điểm gắp.
- [Human2Sim2Robot](https://arxiv.org/html/2504.12609v1) dùng một video RGB-D, mô hình 3D của vật và cảnh, quỹ đạo vật làm cơ sở tính thưởng và tư thế tay trước thao tác để định hướng khám phá. Hệ thống huấn luyện chính sách bằng học tăng cường trong Isaac Gym. Cách này xử lý khác biệt hình thể giữa người và robot nhưng cần dựng cảnh, ước lượng tư thế và nhiều lượt mô phỏng. Một video không có nghĩa là chỉ một lần luyện tập. Chi phí tái tạo toàn bộ hệ thống vượt phạm vi CPU bốn tuần. Có thể tham khảo cách đánh giá theo chuyển động vật.
- [MimicGen](https://proceedings.mlr.press/v229/mandlekar23a.html) xuất phát từ demo robot, [chia thành các pha gắn với từng vật](https://mimicgen.github.io/docs/modules/overview.html), biến đổi đoạn chuyển động theo tư thế vật mới rồi thực thi để tạo demo bổ sung. MuJoCo có thể cung cấp tư thế hộp và đích, nhưng cần bộ điều khiển tương thích, tín hiệu kết thúc pha và kiểm tra thành công. Phù hợp để mở rộng vài demo nguồn cho các bố trí khác nhau sau khi có dữ liệu tốt. Mẫu sinh tự động không được cộng vào 20 lượt chính thức.

**Học chính sách từ dữ liệu**

- [DAgger](https://proceedings.mlr.press/v15/ross11a.html) lặp lại việc chạy chính sách, lấy nhãn hành động chuyên gia ở các trạng thái được thăm, gộp dữ liệu rồi huấn luyện lại. Thuật toán không đòi một loại camera hay leader cụ thể. Có thể dùng trình mô phỏng và giao diện D415 làm nguồn nhãn nếu căn đúng thời điểm. Ưu điểm là xử lý sai lệch tích lũy. Chi phí là thêm nhãn và vòng học. Khi đánh giá với 1–5 demo ban đầu, phải báo riêng số lần truy vấn chuyên gia.
- [ACT / ALOHA](https://arxiv.org/pdf/2304.13705) phân biệt hệ thu ALOHA dùng tay dẫn và tay theo với ACT, thuật toán dự đoán một chuỗi lệnh khớp từ ảnh và trạng thái. Dự đoán theo đoạn giúp giảm số quyết định nối tiếp. Có thể lưu chuỗi lệnh OpenArm để thử ACT sau này mà không sao chép phần cứng ALOHA. [Thử nghiệm của tác giả](https://tonyzhaozh.github.io/aloha/) dùng 50 demo mỗi nhiệm vụ trong các lượt trình diễn được nêu. Chưa có cơ sở suy ra hiệu quả với 1–5 demo trên CPU. ACT là học bắt chước từ dữ liệu đã thu, không tự cung cấp nhãn sửa lỗi như DAgger.

### 2.3. Đề xuất cho OpenArm và webcam RGB

Chọn **Live Shadowing** làm phương án chính. Webcam laptop là nguồn ảnh chính. Phương án RGB-D với D415 dành cho nghiên cứu sau. Dịch chuyển so với tư thế trung tính và tín hiệu chụm ngón tạo mục tiêu XYZ và độ mở kẹp. Cố định hướng gắp từ trên xuống để giảm số biến phải theo dõi. Người thao tác nhìn cảnh MuJoCo và tự căn kẹp. Tay trái giữ ở home. Dùng cảnh điều khiển vị trí của [OpenArm V2 Pedestal](https://github.com/enactic/openarm_mujoco) sau khi kiểm tra model đã cài. Chỉ ghi ảnh quan sát từ MuJoCo và lệnh thực tế sau giới hạn làm dữ liệu học. Không tự hút kẹp vào hộp hoặc dịch vật để tạo thành công.

| Phương án thử | Cách lấy vị trí tay | Điều kiện và lỗi cần đo |
|---|---|---|
| MediaPipe trên webcam RGB | Tính tâm lòng bàn tay trong ảnh từ cổ tay và bốn gốc ngón. | Đơn vị pixel. Cần hiệu chuẩn và kiểm chứng riêng trước khi suy ra chuyển động theo mét. |
| [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) + depth (mở rộng) | Dùng các điểm mốc trên ảnh màu để xác định điểm đại diện lòng bàn tay. Căn ảnh độ sâu với ảnh màu, lấy trung vị độ sâu hợp lệ rồi [chuyển pixel và độ sâu thành XYZ](https://dev.realsenseai.com/docs/projection-in-intel-realsense-sdk-20) bằng thông số nội tại tương ứng. | Không gắn vật lên tay. Dễ sai khi ngón che nhau, vùng đo chứa nền hoặc thiếu độ sâu. Không dùng trực tiếp tọa độ tương đối của bàn tay như tọa độ camera. |
| [AprilTag](https://github.com/AprilRobotics/apriltag) trên mu bàn tay | Ước lượng vị trí và hướng thẻ bằng kích thước cạnh đo đúng quy ước và nội tại camera. Xoay phần bù từ tâm thẻ đến điểm đại diện tay theo hướng thẻ trước khi cộng vào vị trí. | Phải cố định và hiệu chuẩn thẻ. Nghiêng tay hoặc khuất góc thẻ có thể gây mất dấu. Một thẻ không đo được độ chụm ngón. |

Đề xuất thử MediaPipe trước để dùng chung các điểm mốc cho vị trí và chụm ngón. Khi so sánh, chỉ thay nguồn XYZ, giữ cùng cách nhận chụm ngón, đường đi và số lần lặp. Tách lỗi mất XYZ khỏi lỗi nhận chụm. Dùng các điểm chuẩn độc lập với điểm hiệu chuẩn. Báo sai số 3D và độ rung lúc đứng yên bằng mm, tỷ lệ mất dấu, độ trễ từ khi nhận ảnh đến khi áp lệnh bằng ms trên cùng đồng hồ đơn điệu. So sánh trung vị và phân vị 95. Khi mất dấu, giữ mục tiêu và kẹp rồi lấy lại mốc khi nối lại. Chưa chọn tracker thắng khi chưa đo trên máy thực tế.

**Định hướng 1–5 demo.** Lưu tư thế ban đầu của hộp, đích, mốc chuyển pha và kết quả theo mã lượt. Sau này dùng 1, 3 và 5 demo nguồn để thử chuyển quỹ đạo theo vật. Đánh giá riêng bố trí mới của cùng hộp và vật mới khác hình dạng. Giữ tập đánh giá độc lập, báo số demo người, mẫu sinh và lần sửa riêng. Chưa có kết quả học ít mẫu trên OpenArm trong dự án này.

### 2.4. Kiểm chứng ánh xạ chuyển động

Dự án chọn Live Shadowing để thu lệnh trực tiếp. Người thao tác sẽ nhìn cảnh MuJoCo và điều chỉnh tay. Hai phương pháp theo dõi cần được so sánh trên cùng đường đi. Với mục tiêu dài hạn 1–5 demo, cần lưu thêm tư thế hộp, vùng đích và mốc thao tác để thử chuyển quỹ đạo sang bố trí mới.

Prototype NumPy tính mục tiêu kẹp theo công thức

$$
p_{\mathrm{target}}=\operatorname{clip}\big(p_{\mathrm{grip},0}+sR(p_{\mathrm{hand}}-p_{\mathrm{hand},0}),\ l,\ u\big).
$$

Hai mốc là vị trí kẹp ban đầu và vị trí tay trung tính. Phép xoay $R$ đổi hệ trục, $s$ điều chỉnh tỷ lệ và $l,u$ giới hạn từng trục. Trong ví dụ giả lập, $(X_R,Y_R,Z_R)=(Z_C,-X_C,-Y_C)$ cho vector dịch chuyển. Mốc tay là (0, 0, 0,50) m và mốc kẹp là (0,40, 0, 0,30) m. Giới hạn XYZ lần lượt là 0,20–0,60 m, −0,25–0,25 m và 0,10–0,50 m. Đây là cấu hình minh họa, chưa có hiệu chuẩn D415 hay đo vùng với tới của Pedestal.

**Kết quả kiểm thử trên CPU**

| Kiểm thử | Kết quả |
|---|---|
| Đứng yên, nâng/hạ, trái/phải, tới/lui | 4/4 đạt. Mỗi hướng thay đổi đúng trục và dấu. |
| Tỷ lệ 0,5 và 1,0 | 1/1 đạt. Với tay tại (0,04, −0,02, 0,54) m, mục tiêu lần lượt là (0,42, −0,02, 0,31) m và (0,44, −0,04, 0,32) m. |
| Kẹp và giới hạn | 2/2 đạt. Giữ đúng lệnh 0 đóng, 1 mở và giới hạn cả ba trục ở hai biên. |
| Mất dấu, lấy lại mốc và hết hạn | 1/1 đạt. Giữ mục tiêu và độ mở, tiếp tục từ mốc mới. |

Quỹ đạo giả lập gồm 81 mẫu với tỷ lệ 0,5. Trong đoạn C–D, tay ra xa camera 0,50 m. Mục tiêu X tăng từ 0,40 m đến giới hạn 0,60 m. Năm mẫu cuối đoạn này và 20 mẫu tiếp theo ở D–E bị giới hạn X. Tổng cộng 25/81 mẫu. Hai đồ thị dùng thang đo riêng.

![Quỹ đạo tay giả lập và mục tiêu kẹp sau ánh xạ](../../results/day02/retargeting-3d.png)

Kết quả xác nhận phép tính mục tiêu và xử lý tín hiệu giả lập. Để đánh giá chuyển động vật lý cần đo vị trí đầu kẹp từ mô phỏng, đối chiếu với mục tiêu và kiểm tra tiếp xúc. Giao diện giữa Vision, Robotics và bộ ghi được mô tả trong [quy ước kỹ thuật](CONTRACT.md).

## 3. Khảo sát dữ liệu mẫu

### 3.1. Nguồn dữ liệu

Bộ dữ liệu [OpenArm 2 Cell của Enactic](https://huggingface.co/datasets/enactic/openarm-2-cell-pick_up_cube_mujoco-lerobot) trên nhánh `main`, giấy phép Apache-2.0, gồm 30 lượt thao tác (*episode*) với 5.405 mẫu (*frame*). Nhiệm vụ là “Pick up the cube”. Bản [LeRobot v3.0](https://huggingface.co/docs/lerobot/lerobot-dataset-v3) lưu dữ liệu số trong bảng Parquet và hình ảnh trong video MP4.

### 3.2. Quy trình kiểm tra

Công cụ [đọc dữ liệu](../../tools/openarm/day01.py) chọn `episode_index = 0`, đối chiếu chiều dài và thứ tự `frame_index` với metadata, rồi kiểm tra `timestamp` và các vector số. Để tìm ảnh trong video dùng chung cho nhiều lượt, công cụ cộng thời điểm bắt đầu lượt trong video với thời gian tương đối của mẫu. Ba ảnh đầu, giữa và cuối được dùng để đối chiếu với kênh kẹp.

### 3.3. Biểu diễn trạng thái và hành động

Mỗi tay có bảy bậc tự do (*degrees of freedom*, DoF) và một kênh kẹp riêng. Trường `observation.state` mô tả vị trí quan sát được, còn `action` biểu diễn vị trí mục tiêu.

**Bảng 1. Thứ tự kênh theo** `meta/info.json`

Hai trường đều có kiểu `float32[16]` và được đọc trên cùng một hàng. Chỉ số bắt đầu từ 0.

| Chỉ số | Tên theo thứ tự | Ý nghĩa |
|---|---|---|
| 0–6 | right_joint1.pos … right_joint7.pos | Vị trí 7 khớp tay phải |
| 7 | right_gripper.pos | Vị trí kẹp phải |
| 8–14 | left_joint1.pos … left_joint7.pos | Vị trí 7 khớp tay trái |
| 15 | left_gripper.pos | Vị trí kẹp trái |

## 4. Kết quả trên OpenArm Cell

Episode 0 có 263 mẫu liên tiếp ở 30 FPS. Thời gian tăng nghiêm ngặt. Các trường thời gian, trạng thái và hành động đều có giá trị hữu hạn. Năm camera gồm ceiling, wrist_left, wrist_right (960 × 600) và head_left, head_right (1280 × 720). Chỉ giải mã ceiling. Số liệu làm tròn theo giá trị gốc.

**Bảng 2. Trạng thái và mục tiêu của kẹp phải tại ba thời điểm**

| Frame | Thời gian (s) | State kẹp phải | Action kẹp phải | Ảnh ceiling |
|---:|---:|---:|---:|---|
| 0 | 0,0000 | −0,78536 | −0,78500 | Hộp trên bàn |
| 131 | 4,3667 | −0,20997 | 0,00063 | Hộp giữa hai ngón kẹp |
| 262 | 8,7333 | −0,78556 | −0,78500 | Hộp trong khay |

Ở frame 131, khớp 1 phải có state 0,30510 và action 0,33481. Chênh lệch mục tiêu trừ vị trí hiện tại là 0,02971 theo đơn vị gốc.

### Đối chiếu LeRobot SDK với PyArrow và FFmpeg

LeRobot 0.7.1 kiểm tra sự hiện diện của từng video đã khai báo. Vì chỉ có video `ceiling`, công cụ tạo thư mục tạm với bản `info.json` chỉ liệt kê camera này và liên kết tới các bảng và video gốc. Metadata gốc vẫn khai báo năm camera. Bốn video còn lại chưa được kiểm tra.

Trên cả 263 mẫu của episode 0, LeRobot và PyArrow cho cùng chỉ số, nhiệm vụ và giá trị của cả hai vector 16 phần tử. Timestamp trong Parquet có kiểu `float64`, còn SDK trả về `float32`. Sai lệch tuyệt đối lớn nhất là 0,445 µs, dưới ngưỡng kiểm tra 1 µs. Đây là sai khác giữa hai cách đọc dữ liệu, không phải phép đo độ trễ điều khiển.

TorchCodec giải mã đủ 263 ảnh thành tensor `float32` có kích thước [3, 600, 960] theo thứ tự kênh màu, chiều cao, chiều rộng. Tại frame 0, 131 và 262, sai số tuyệt đối trung bình (MAE) so với PNG của FFmpeg là 0,00000 ở độ chính xác hiển thị, trên thang RGB 0–255. Ngưỡng kiểm tra cho ba ảnh là 1 mức màu.

### Chuyển động tay phải và kẹp

Trong lượt `episode_index = 0`, chỉ số `frame_index` chạy từ 0 đến 262. Khoảng thời gian trung vị giữa hai mẫu là 33,333 ms. Từ mẫu đầu đến mẫu cuối có 262 khoảng, tương ứng 8,733 s. Trường `task_index = 0` liên kết mỗi hàng với nhiệm vụ “Pick up the cube” trong `meta/tasks.parquet`.

Các kênh khớp biểu diễn cấu hình robot trong không gian khớp (*joint space*). Để biết tọa độ XYZ của đầu kẹp trong không gian Descartes (*Cartesian space*), cần mô hình hình học và phép động học thuận. Biên độ của một khớp không cho biết đầu kẹp đã đi bao xa.

**Bảng 3. Thống kê 263 frame theo đơn vị gốc của từng kênh**

Biên độ là giá trị state lớn nhất trừ giá trị nhỏ nhất trong lượt. MAE là trung bình của |action − state| tại cùng frame. P95 là phân vị 95 của độ lệch tuyệt đối này.

| Kênh phải | Biên độ | MAE | P95 | Lệch lớn nhất | Frame đỉnh |
|---|---:|---:|---:|---:|---:|
| Khớp 1 | 1,01924 | 0,02240 | 0,03350 | 0,03684 | 139 |
| Khớp 2 | 0,63670 | 0,00862 | 0,01898 | 0,02313 | 209 |
| Khớp 3 | 0,99373 | 0,00918 | 0,02844 | 0,04259 | 209 |
| Khớp 4 | 1,10737 | 0,01966 | 0,05135 | 0,06922 | 202 |
| Khớp 5 | 0,71484 | 0,01994 | 0,06316 | 0,08448 | 205 |
| Khớp 6 | 0,74869 | 0,02095 | 0,07329 | 0,11990 | 221 |
| Khớp 7 | 0,57116 | 0,00976 | 0,02676 | 0,03428 | 223 |
| Kẹp | 0,61716 | 0,08139 | 0,24262 | 0,32586 | 190 |

Khớp 4 có biên độ lớn nhất trong bảy khớp phải. Khớp 6 có độ lệch tức thời lớn nhất ở frame 221. Các thống kê chỉ mô tả lượt này, chưa xác định giới hạn cơ khí.

Lệnh kẹp tăng mạnh nhất từ frame 95 sang 96 (+0,06641). Ảnh frame 131 cho thấy hộp giữa hai ngón. Lệnh giảm mạnh nhất từ frame 185 sang 186 (−0,10329). Tại frame 190, mục tiêu đã về −0,78977 trong khi vị trí quan sát là −0,46391. Đến frame 262, hai giá trị lại gần nhau và ảnh cho thấy hộp trong khay. Các mốc này mô tả biến thiên tín hiệu, chưa xác nhận thời điểm tiếp xúc hoặc nhả vật.

### Đối chiếu hình ảnh với chuỗi chuyển động

Trình xem ngoại tuyến ghép 263 ảnh camera ceiling với thời gian của 263 hàng Parquet. Mỗi ảnh đều nằm trong dung sai 0,1 ms giữa thời điểm trình chiếu của video và thời điểm mẫu cộng mốc đầu episode. Đây là kiểm tra đồng bộ dữ liệu đã ghi. Ảnh xem trước được thu nhỏ còn 640 × 400 và nén WebP. Phép kiểm tra sai số ảnh ở trên vẫn dùng ảnh gốc.

Đường liền xanh biểu diễn vị trí quan sát, nét đứt cam biểu diễn mục tiêu. Đường tím biểu diễn độ lệch tuyệt đối. Tại frame 131, lệnh kẹp đã gần 0 nhưng state vẫn gần −0,21. Đến frame 190, mục tiêu thấp hơn state. Đường tím chỉ thể hiện độ lớn nên cần đọc cả hai đường vị trí để xác định chiều chênh lệch.

## 5. Từ dữ liệu Cell đến điều khiển Pedestal

### Từ một frame đến một mẫu học bắt chước

Với nhiệm vụ “Pick up the cube”, chọn `episode_index = 0` và `frame_index = 131`. Ở giây 4,3667, ảnh `ceiling` cho thấy hộp giữa hai ngón kẹp. Cùng hàng dữ liệu đó, `observation.state[7]` là −0,20997 và `action[7]` là 0,00063. Tính từ số gốc trước khi làm tròn, mục tiêu cao hơn vị trí quan sát 0,21061.

Trong bài toán học bắt chước hành vi (*behavior cloning*) một bước, đầu vào có thể gồm ảnh, trạng thái khớp và mô tả nhiệm vụ. Nhãn cần dự đoán là lệnh của người điều khiển. Nếu lấy trạng thái hiện tại làm nhãn, một mô hình chỉ sao chép vị trí đầu vào cũng có thể đạt sai số thấp mà chưa học cách di chuyển. MAE ở Bảng 3 đo chênh lệch mục tiêu và trạng thái của robot. Muốn đánh giá mô hình, cần so sánh hành động dự đoán với nhãn đã ghi.

### Giới hạn của phép đo

Một mẫu đơn lẻ chưa đủ để suy ra độ trễ, lực kẹp hoặc lỗi động học nghịch. Ba ảnh cũng chưa chứng minh vật đã nằm ổn định trong đích suốt hai giây theo tiêu chí dự kiến. Chưa thể suy rộng kết quả của một lượt cho cả 30 lượt hoặc đánh giá khả năng làm theo ngôn ngữ từ một nhiệm vụ duy nhất.

Mẫu Cell ghi hai tay điều khiển qua VR. Dự án dùng Pedestal, chỉ điều khiển tay phải và kẹp, giữ tay trái ở home. Phải đối chiếu tên, hệ trục, giới hạn và đơn vị trên model Pedestal trước khi ánh xạ. Metadata mẫu chưa xác định đơn vị từng kênh hay chiều mở kẹp. Không coi kênh 7 là grip chuẩn hóa 0–1 và không phát trực tiếp action Cell lên Pedestal.

### Kiến trúc điều khiển và luồng dữ liệu

Đầu vào và đầu ra hình ảnh có hai vai trò khác nhau. Webcam quan sát tay người. Việc tạo lệnh từ ảnh còn cần hiệu chuẩn. Ảnh RGB dùng trong mẫu học do MuJoCo kết xuất từ cảnh robot. Việc tách hai luồng cho phép thử bộ điều khiển ngay cả khi chưa có ảnh từ người thao tác.

```mermaid
flowchart TD
    H["Mẫu tay giả lập"] --> C["HandCommand"]
    V["Webcam + MediaPipe · tọa độ ảnh"] -.-> C
    C --> T["HandInput · kiểm tra mẫu và ánh xạ tọa độ"]
    T --> K["Đích trung điểm má kẹp và độ mở"]
    B["Kịch bản đối chứng"] --> K
    K --> I["IK có ràng buộc hướng và lệnh kẹp"]
    I --> M["Position actuator trong MuJoCo"]
    M --> F["Trạng thái khớp và FK"]
    F --> I
    F --> S["RobotSample"]
    M --> S
    R["RGB MuJoCo cùng bước vật lý"] --> S
```

Hai nguồn điều khiển được thử riêng. Kịch bản biết vị trí hộp và đích, nên dùng để kiểm tra cơ học. Trong phép thử bám tay, chương trình đưa kẹp tới mốc phía trên hộp rồi nhận độ dịch chuyển tương đối. Các lệnh sau đó đến từ chuỗi giả lập. Phép thử này chưa đánh giá việc người dùng tự tìm và căn kẹp vào vật.

### Kiểm chứng OpenArm V2 Pedestal

![Pedestal tại keyframe home trong MuJoCo](../../results/day03/pedestal-home.png)

Model `v2/pedestal/pedestal.xml` của [Enactic](https://github.com/enactic/openarm_mujoco) dùng bộ điều khiển vị trí trong `position.xml`. Viewer hiển thị robot hai tay. Phép thử độc lập chạy 100 bước vật lý với bước thời gian 1 ms, tương ứng 0,1 s mô phỏng. Thời gian này không đo tốc độ hiển thị.

Bảng dưới lấy trực tiếp từ model đã nạp. Chỉ số bắt đầu từ 0. Tên joint có tiền tố `openarm_right_`. Với các khớp quay này, `qpos` là góc hiện tại và `ctrl` là đầu vào của bộ điều khiển vị trí. Khi viết code, tra tên rồi lấy địa chỉ `qposadr` và ID actuator.

| Joint | qpos | Giới hạn khớp (rad) | Actuator | ctrl | Giới hạn lệnh (rad) |
|---|---:|---|---|---:|---|
| `joint1` | 9 | [-1.3963, 3.4907] | `right_joint1_ctrl` | 8 | [-1.39626, 3.49066] |
| `joint2` | 10 | [-0.17453, 3.3161] | `right_joint2_ctrl` | 9 | [-0.174533, 3.31613] |
| `joint3` | 11 | [-1.5708, 1.5708] | `right_joint3_ctrl` | 10 | [-1.5708, 1.5708] |
| `joint4` | 12 | [0, 2.4435] | `right_joint4_ctrl` | 11 | [0, 2.44346] |
| `joint5` | 13 | [-1.5708, 1.5708] | `right_joint5_ctrl` | 12 | [-1.5708, 1.5708] |
| `joint6` | 14 | [-0.7854, 0.7854] | `right_joint6_ctrl` | 13 | [-0.785398, 0.785398] |
| `joint7` | 15 | [-1.5708, 1.5708] | `right_joint7_ctrl` | 14 | [-1.5708, 1.5708] |
| `finger_joint1` | 16 | [-0.7854, 0] | `right_finger1_ctrl` | 15 | [-0.7854, 0.4] |
| `finger_joint2` | 17 | [-0.7854, 0] | Qua ràng buộc | — | — |

Hai ngón phải có hai góc riêng và một actuator. Ràng buộc *equality* liên kết góc hai ngón theo tỷ lệ 1:1 quanh vị trí tham chiếu. Cả robot có 18 phần tử `qpos` và 16 phần tử `ctrl`. Đặc biệt, giới hạn trên của lệnh kẹp là 0,4 rad trong khi giới hạn trên của khớp là 0 rad. Vì vậy không thể suy ra độ mở thực từ lệnh. Phép đo khe hở dưới đây kiểm tra chiều đóng mở.

Để kiểm tra reset, script thay đổi góc và lệnh khớp phải thứ nhất, vận tốc và thời gian trong bộ nhớ. Sau `mj_resetDataKeyframe` và `mj_forward`, toàn bộ `qpos`, `qvel`, `ctrl` và thời gian khớp chính xác với keyframe `home` (ID 0), bao gồm tay trái. Phép thử chỉ xác nhận trạng thái ngay sau reset. Khả năng giữ tư thế dưới tác động của trọng lực cần kiểm tra riêng.

### Đáp ứng của khớp J1 tay phải

Từ cùng keyframe `home`, lệnh +5° cho `right_joint1_ctrl` đưa góc đo của `openarm_right_joint1` từ 0° lên 4,81902° sau 0,1 s, về 3,34139° sau 0,25 s và đạt 3,79259° sau 1 s. Sai số có dấu bằng góc mục tiêu trừ góc đo, còn +1,20741° sau 1 s. Tái hiện bằng `.venv/bin/python tools/openarm/view_pedestal.py --check-j1`.

Trong lượt đối chứng riêng giữ mọi lệnh ở home, J1 đo được −1,08009° sau 1 s. Hai lượt chênh nhau khoảng 4,87° tại cùng thời điểm. Điều này cho thấy cần phân biệt góc ngay sau reset với góc khi hệ đã chịu tải. Phép đo chưa tách riêng ảnh hưởng của trọng lực, tiếp xúc và ma sát.

### Điều khiển từng khớp phải

Nhất đã thử bàn phím trong Viewer trên Ubuntu. Để so sánh hai chiều trong cùng điều kiện, chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-controls`. Mỗi lượt bắt đầu từ home, đưa sự kiện phím qua cùng bộ xử lý của Viewer và chỉ thay đổi một lệnh tay phải. [Log mô phỏng](../../results/day04/controls.csv) lưu góc theo radian tại 0,1 và 0,5 s. Thời gian tính lại từ 0 sau mỗi reset. Sáu dòng kẹp ghi riêng hai ngón dùng chung một mục tiêu actuator.

| Khớp | Mục tiêu tăng (°) | Đo sau 0,5 s (°) | Mục tiêu giảm (°) | Đo sau 0,5 s (°) |
|---|---:|---:|---:|---:|
| J1 | 2 | 0,940 | −2 | −2,922 |
| J2 | 2 | 1,952 | −2 | −1,936 |
| J3 | 2 | 2,013 | −2 | −2,013 |
| J4 | 92 | 90,706 | 88 | 86,692 |
| J5 | 2 | 1,833 | −2 | −2,011 |
| J6 | 2 | 2,937 | −2 | −0,952 |
| J7 | 2 | 1,915 | −2 | −1,924 |

Cả 14 lượt có góc đo tăng hoặc giảm đúng chiều lệnh so với home. J4 bắt đầu ở gần 90°, các khớp còn lại ở 0°. Chiều được xác định theo trục khớp của model. Hướng quan sát trên màn hình phụ thuộc góc camera. Các đoạn tay gắn sau khớp có thể cùng di chuyển dù lệnh riêng của chúng giữ nguyên.

### Độ mở kẹp phải trong mô phỏng

Lệnh `.venv/bin/python tools/openarm/view_pedestal.py --check-grip` mô phỏng các phím O, C, O, 0. Sau mỗi lệnh mở hoặc đóng, chạy 1 s rồi đo khoảng cách có dấu giữa hai hình va chạm `finger_inner_right_collision_00` và `finger_outer_right_collision_00` bằng `mj_geomDistance`.

| Lệnh | ctrl (rad) | qpos ngón 1 / ngón 2 (rad) | Khe hở (mm) |
|---|---:|---:|---:|
| Mở | −0,785400 | −0,784602 / −0,784597 | 139,099 |
| Đóng | 0 | −0,000505 / −0,000510 | 0,102 |

Mở lại cho cùng khe hở đến ba chữ số thập phân. Reset khôi phục đúng góc, vận tốc, lệnh và thời gian của home. Phép thử không tải này chưa đánh giá lực giữ hay khả năng gắp vật.

### Động học thuận của kẹp phải

Sau khi gọi `mj_forward`, đọc `data.site("right_ee_control_point").xpos` theo hệ world của MuJoCo, đơn vị mét. Tại home, trung điểm hai gốc hình va chạm `finger_inner_right_collision_00` và `finger_outer_right_collision_00` là (0,3798022 | -0,1525004 | 0,4762878) m. Điểm đại diện đầu ngón này nằm xa hơn site khoảng 163,8 mm theo X world ở tư thế home. Không dùng độ lệch world cố định khi cổ tay đổi hướng. Trung điểm này chỉ là ước lượng hình học, chưa xác định điểm tiếp xúc với vật.

| Điều kiện | J1 đo (độ) | X site (m) | Y site (m) | Z site (m) |
|---|---:|---:|---:|---:|
| Home ngay sau reset | 0 | 0,2160000 | -0,1525000 | 0,4769999 |
| Giữ lệnh home sau 0,5 s | -1,08227 | 0,2116502 | -0,1525013 | 0,4678779 |
| Lệnh J1 +2° sau 0,5 s | 0,94022 | 0,2196057 | -0,1524985 | 0,4756599 |

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-fk`. Hai lượt xuất phát từ cùng home. Chỉ lệnh J1 khác nhau. Góc thực của các khớp còn lại vẫn có thể thay đổi. Với lệnh +2°, độ dịch chuyển so với home là 3,847 mm tại site và 6,162 mm tại trung điểm đầu ngón. Khoảng cách giữa hai vị trí site sau cùng thời lượng là 11,129 mm.

### Kiểm tra HandCommand tại mốc home của Pedestal

Lệnh `.venv/bin/python tools/openarm/view_pedestal.py --check-hand` dùng lại HandInput và phép xoay minh họa. Mẫu tham chiếu đặt tay cách camera 0,50 m. Mẫu kế tiếp giảm Y camera 0,08 m, tương ứng tăng Z world. Từ site home (0,216 | -0,1525 | 0,477) m, đích Z đạt 0,517 m với tỷ lệ 0,5 và 0,557 m với tỷ lệ 1. X và Y giữ nguyên. Trần Z riêng của phép thử là 0,577 m để tránh cắt biên ở 0,50 m. Chưa đo vùng với tới.

Hai tình huống được thử độc lập ở mỗi tỷ lệ. Mẫu mất dấu và mẫu cũ 0,30 s vượt ngưỡng 0,20 s đều giữ XYZ và lệnh kẹp chuẩn hóa 0,8. Khi nhận lại mẫu hợp lệ ở vị trí tay khác, hệ thống đặt lại mốc và giữ cả XYZ lẫn lệnh kẹp. Phép thử không gửi lệnh tới actuator. Vị trí, vận tốc, lệnh và thời gian mô phỏng đều khớp home.

| Tỷ lệ | XYZ mục tiêu world (m) | XYZ site đo trong MuJoCo (m) | Độ nâng yêu cầu |
|---|---|---|---:|
| 0,5 | (0,2160 / -0,1525 / 0,5170) | (0,2160 / -0,1525 / 0,4770) | 4 cm |
| 1,0 | (0,2160 / -0,1525 / 0,5570) | (0,2160 / -0,1525 / 0,4770) | 8 cm |

Độ nâng trên là thay đổi của mục tiêu so với home. Phép thử này dừng trước bước giải IK nên chỉ kiểm tra đích tính toán. Sai số sau khi áp lệnh được đánh giá riêng ở phần điều khiển.

### Kiểm tra hai mốc của phép ánh xạ tương đối

Chạy `.venv/bin/python tools/openarm/view_pedestal.py --check-references`. Mẫu HandCommand giả lập đầu tiên có điểm tin cậy 0,91 và tuổi 10 ms. Tọa độ camera (0,04 | -0,02 | 0,54) m thay thế mốc mặc định. Mẫu thứ hai sau 50 ms giữ nguyên tọa độ. Với tỷ lệ 0,5, độ dịch chuyển bằng 0 và đích trùng site home trong world (0,216 | -0,1525 | 0,4769999) m. Thử nghiệm xác nhận cách lấy mốc. Khi độ dịch chuyển bằng 0, mọi phép xoay đều cho cùng kết quả nên chưa thể kết luận về chiều trục hay độ chính xác camera.

### Đối chiếu chiều và tỷ lệ theo từng trục

Với lệnh `.venv/bin/python tools/openarm/view_pedestal.py --check-axes`, cả 12 đích giả lập khớp công thức thử Δworld = s (ΔZ, −ΔX, −ΔY) theo thứ tự XYZ camera đầu vào. Thử X và Y hai chiều 80 mm, Z hai chiều 10 mm vì site home chỉ cách cận dưới X 16 mm. Không trục nào bị cắt biên. Nâng tay 80 mm đưa Z đích từ 477 mm đến 517 mm hoặc 557 mm ở tỷ lệ 0,5 hoặc 1. Chưa đo sai số D415 trên điểm chuẩn độc lập. Phép thử chỉ tính mục tiêu, không điều khiển robot.

### Hiển thị đích và xử lý mất dấu

Viewer hiển thị bảy mẫu tính trước với tỷ lệ 1. X và Y giữ ở 0,216 và −0,1525 m. Z của site FK cố định 0,477 m. Đích đứng yên ở 0,477 m, tăng tới 0,557 m khi tay nâng 8 cm và bị chặn ở 0,577 m khi tay nâng 15 cm. Mất dấu và lấy lại mốc đều giữ Z 0,577 m cùng grip 0,8. Khi tay hạ 5 cm từ mốc mới, Z đích còn 0,527 m. Hướng tiếp cận dự kiến là (0, 0, −1) trong world. Góc xoay quanh trục này chưa chốt. Đây là minh họa hướng, chưa xoay tay máy hay giải IK.

Nhất đã kiểm tra Viewer trên Ubuntu. Phép thử với phím 4 yêu cầu Z = 627 mm và cho đích 577 mm. Chênh lệch 50 mm do cắt biên theo cấu hình. Khi kết nối Vision, cần dùng các điểm kiểm tra độc lập với tập hiệu chuẩn để đo sai số camera theo mm. [Bảng đối chiếu sáu hướng và lệnh chạy lại](STATUS.md).

### Jacobian vị trí của site phải tại home

Dùng `mj_jacSite` cho `right_ee_control_point` trong hệ world của marker. Tra `dofadr` theo tên J1–J7 lấy cột 9–15 từ ma trận 3 × 18. Cả bảy cột khớp với đạo hàm xấp xỉ bằng sai phân trung tâm FK ở ±0,00001 rad, dung sai tuyệt đối 10⁻⁸ m/rad.

Với J1 tăng 0,5° trên MjData riêng, JΔq dự đoán (1,919863 | 0 | 1,884956) mm. FK cho (1,911614 | 0 | 1,893309) mm. Độ lớn chênh lệch 0,011740 mm phản ánh xấp xỉ tuyến tính tại home. Chưa chạy vật lý hay giải IK trong phép thử. Tái hiện bằng `.venv/bin/python tools/openarm/view_pedestal.py --check-jacobian`.

### IK vị trí cho đích nâng 30 mm

Damped Least Squares dùng λ = 0,02, giới hạn mỗi khớp 2° mỗi vòng, tối đa 100 vòng và ngưỡng 0,5 mm. Nghiệm thử trong MjData riêng, giới hạn theo cả joint và actuator. Mũi tên Day 06 chỉ minh họa hướng tiếp cận. Hướng thực của kẹp được phép thay đổi.

Đích world (0,216 | −0,1525 | 0,507) m. Sau 4 vòng, sai số FK 0,0735 mm. Đặt J1 tới 0,5294° và J4 tới 97,4378° qua actuator vị trí, giữ các lệnh khác tại home. Sai số XYZ đo sau 0,1 / 0,5 / 1 s lần lượt 2,873 / 9,441 / 9,445 mm. Vị trí cuối (0,2129632 | −0,1524914 | 0,4980567) m. Ngưỡng hội tụ áp dụng cho nghiệm động học. Chưa xác định riêng nguyên nhân sai lệch khi chạy vật lý.

### So sánh ba đích IK trong MuJoCo

[Log kiểm chứng](../../results/day07/ik.csv) ghi tọa độ world theo mét và khoảng cách Euclidean theo mm. Mỗi ca reset home rồi chạy vật lý 1 giây. Tại home, sai số động học ban đầu bằng 0 nhưng khoảng cách sau 1 giây là 10,090 mm. Với lệnh nâng 30 mm, Z cuối đạt 498,057 mm, cao hơn 21,057 mm so với home lúc reset và cao hơn 30,165 mm so với lượt giữ home ở cùng thời điểm. Sai số XYZ tuyệt đối so với đích vẫn là 9,445 mm.

Đích cao hơn home 1,5 m bị từ chối sau 100 vòng. Phần dư 889,4022 mm thuộc cấu hình thử cuối cùng, không được đưa vào actuator. Robot giữ lệnh home nên cách đích bị từ chối 1.509,114 mm sau 1 giây. Một lần thử bổ sung với lệnh nâng đã được đặt cũng xác nhận ctrl không đổi. Kiểm thử này xác nhận cơ chế giữ lệnh, chưa đánh giá tránh va chạm.

### Cảnh thử gắp–đặt trên Pedestal

Cảnh mở rộng bằng MjSpec trong bộ nhớ. Bàn cố định có mặt 0,38 × 0,42 m ở Z = 0,28 m. Hộp tự do 0,1 kg có nửa kích thước 0,03 m trên ba trục. Vùng đích 0,12 × 0,12 m là site trực quan. Khối lượng và bố trí là cấu hình thử. Khi giữ các lệnh robot tại home, tâm hộp rơi từ Z = 0,37 m xuống 0,3098922 m sau 1 s. Trong 0,2 s cuối, biên độ Z dưới 0,1 mm với chu kỳ lấy mẫu 10 ms. Chưa đánh giá khả năng gắp.

### Kiểm tra tiếp xúc ở tư thế ban đầu

Sau reset, giữ lệnh home một giây rồi chỉ mở kẹp phải trong một giây. Đọc contact ở từng bước 1 ms. Từ 0,8 s tới 2 s, hộp duy trì tiếp xúc mặt bàn. Tại 1 s và 2 s có 4 điểm tựa, khoảng cách có dấu nhỏ nhất −0,1078 mm. Không có contact robot–bàn. Khoảng cách ngắn nhất giữa hai geom đầu ngón mở là 139,099 mm, dư tổng cộng 79,099 mm so với hộp 60 mm. Đây là độ mở không tải. Cần kiểm tra riêng khi tay tiếp cận hộp.

### Tầm với của trung điểm hai má kẹp

Thử độc lập từ home với kẹp mở hết tại tâm hộp (0,32 | −0,16 | 0,31) m cho nghiệm XYZ nhưng ngón trong chạm bàn và đế kẹp chạm hộp. Giữ bố trí bàn và hộp, đổi grip thành 0,65 và nâng điểm thử tại hộp lên 20 mm. Mỗi lượt mở kẹp 1 s, nội suy lệnh tay phải 0,75 s rồi giữ 0,75 s. Dùng Jacobian tại trung điểm hai geom đầu ngón với góc ngón cố định khi giải. Sai số sau vật lý đo lại bằng trung điểm thực. Độ nghiêng đo từ trục −Z của site tới −Z world.

| Điểm XYZ world (m) | Vòng | FK (mm) | Sau vật lý (mm) | Độ nghiêng |
|---|---:|---:|---:|---:|
| 0,32 / −0,16 / 0,41 | 6 | 0,062 | 15,002 | 76,20° |
| 0,32 / −0,16 / 0,33 | 7 | 0,299 | 16,297 | 60,37° |
| 0,32 / −0,32 / 0,41 | 9 | 0,070 | 17,990 | 74,89° |

Không ghi nhận robot chạm bàn hay hộp trong ba lượt đã chỉnh. Hai ngón phải tiếp xúc nhau ở bước đầu khi bắt đầu mở. Tại hộp, khe hở 93,28 mm. IK chỉ giới hạn vị trí nên chưa đảm bảo hướng gắp hoặc lực giữ.

[CSV kiểm tra tầm với](../../results/day08/reach.csv) lưu từng điểm từ lệnh `.venv/bin/python tools/openarm/view_pedestal.py --check-reach`. Các cột contact bằng 0 khi không ghi nhận tiếp xúc của robot với vật tương ứng trong lượt. Tại điểm sát hộp, trung điểm ngón thấp hơn đích 13,22 mm và lệch theo X khoảng −9,52 mm. Góc nghiêng 60,37° cho thấy cần đánh giá hướng và độ sâu trước khi đóng kẹp. Ba lượt độc lập chưa chứng minh có quỹ đạo liên tục không va chạm.

## 6. Thực nghiệm tích hợp và phân tích sai số

### Gắp–đặt bằng kịch bản và kiểm tra sau khi nhả

Trong phép thử chỉ ràng buộc XYZ ở gần hộp, nghiệm IK có phần dư 0,299 mm nhưng trung điểm má kẹp sau vật lý lệch 16,297 mm và trục tiếp cận nghiêng 60,37° so với phương thẳng đứng hướng xuống. Một điểm trong không gian cho phép nhiều hướng cổ tay. Vì vậy, chỉ giảm phần dư vị trí không bảo đảm hai má kẹp nằm đúng hai bên hộp.

Sau khi điều chỉnh, phép thử độc lập tại tâm hộp cho sai số 0,439 mm, góc nghiêng 0,05° và khe hở với bàn 23,00 mm. Độ cao đích, ràng buộc hướng và bù trọng lực đều thay đổi giữa hai cấu hình. Chưa thể tách riêng đóng góp của từng yếu tố.

Bổ sung ràng buộc hướng xuống với yaw +90° và bù trọng lực tĩnh cho position actuator. Chín pha nối tiếp dùng nội suy lệnh khớp. Hộp chuyển động tự do nhờ tiếp xúc và ma sát. Cả hai lượt chấm từ reset (headless và Viewer) đạt trên cùng một bố trí. Đáy hộp cách bàn 114,282 mm cuối pha nâng, vượt mốc 50 mm.

Để xét cả hộp khi xoay, lấy trị tuyệt đối từng phần tử ma trận quay nhân với vector nửa kích thước hộp. Kết quả là nửa độ rộng theo từng trục world. Trừ phần này khỏi khoảng cách từ tâm tới biên gần nhất cho khoảng dư nhỏ nhất 28,580 mm. Trong 2 giây sau khi rút tay, kiểm tra mỗi 1 ms rằng hộp chỉ chạm bàn, nằm trọn trong đích và lệch tối đa 1 mm, 1° so với tư thế đầu khoảng đo. Đây là baseline vật lý cho bố trí cố định. Chưa đánh giá khả năng thích ứng với vị trí mới hay hiệu quả mimic.

Khi điều khiển liên tục, bộ điều khiển chờ sai số vị trí dưới 3 mm trong 0,1 s sau nội suy. Pha đóng yêu cầu cả hai má tiếp xúc với hộp trong 0,3 s. Trong phép thử lỗi giữ kẹp mở, hệ thống dừng tại pha đóng sau 1,50 s. Điều này giúp phân biệt lỗi tiếp xúc với lỗi đưa tay đến đích.

| Thời điểm trong lượt | Quan sát | Ý nghĩa |
|---|---|---|
| 4,39 s | Hai má tiếp xúc, khe 59,48 mm | Đã kẹp quanh hộp, cần kiểm tra tiếp khi nâng |
| 5,68 s | Đáy hộp cách bàn 114,282 mm | Vượt tiêu chí nâng ít nhất 50 mm |
| 7,37 s | Đáy hộp cách bàn 114,373 mm | Hộp vẫn được giữ khi chuyển tới đích |
| 9,53 s | Không còn tiếp xúc giữa má kẹp và hộp | Đã nhả vật |
| 10,62–12,62 s | Hộp chỉ tiếp xúc với bàn, cách biên đích gần nhất 28,580 mm | Đạt điều kiện nằm trọn trong đích và ổn định |

### Phân biệt nâng vật với thả rơi khi khởi tạo

Trong cảnh Pedestal, đáy hộp ở cao độ 60 mm so với bàn ngay khi reset dù hai má chưa chạm vật. Sau 50 ms, vận tốc thẳng đứng là −0,4905 m/s. Sau 1 s hộp tựa bàn, độ lấn hình học 0,1078 mm. Vì vậy phép chấm cần đợi lần tựa bàn đầu tiên rồi mới xét độ nâng tối thiểu 50 mm khi có tiếp xúc hai má. Độ cao cực đại tính từ reset có thể dẫn tới kết luận sai.

Với tâm lệch 20 mm dọc X của vùng đích rộng 120 mm, hộp cạnh 60 mm còn dư 10 mm khi thẳng. Khi quay 45° quanh Z, nửa bề rộng hình chiếu tăng từ 30 lên 42,426 mm và mép vượt 2,426 mm. Phép tính bằng ma trận quay trùng với phép chiếu trực tiếp tám đỉnh. Hai góc quay này là ví dụ hình học, chưa phải lượt gắp vật lý.

### Theo dõi kết quả trong lúc ghi

Bộ chấm quan sát trạng thái sau từng bước vật lý. Trong khi tay di chuyển, MuJoCo tính lại hình học và tiếp xúc trên bản sao tư thế để tránh dùng tiếp xúc của bước trước. Bộ chấm dựa vào trạng thái hộp và các bề mặt tiếp xúc, độc lập với tên pha của kịch bản. Một lần nhả có thể xảy ra khi vật còn ở trên không. Đồng hồ ổn định chỉ chạy khi hộp nằm trọn trong đích và chỉ tiếp xúc mặt bàn.

Ở phép thử logic với dữ liệu tổng hợp, kết quả chuyển sang đạt sau đúng 2.000 khoảng thời gian 1 ms. Khi tâm dịch 1,1 mm hoặc hướng thay đổi 1,1° so với đầu cửa sổ, thời gian liên tục về 0. Vượt biên 0,1 mm cũng hủy cửa sổ. Kiểm tra ghi nhãn một bước không render ảnh xác nhận kết thúc không lỗi vẫn có thể cho nhãn thất bại. Phép thử này chưa đánh giá khả năng phân loại các lượt gắp hoàn chỉnh.

### Đối chiếu nhãn tự động với ảnh của bốn kịch bản

Trên cùng bố trí, tôi dùng actuator tay phải để thay đổi cách thao tác. Bộ chấm chỉ nhận trạng thái vật lý. Kết quả đọc lại qua SDK và ảnh ở các thời điểm chính khớp kỳ vọng cho cả bốn ca. Mã lượt đầy đủ nằm trong STATUS.md.

| Tình huống | Nâng tối đa khi kẹp (mm) | Ổn định hợp lệ (s) | Kết quả |
|---|---:|---:|---|
| Gắp và nhả đúng đích | 114,382 | 3,544 | Thành công |
| Đẩy bằng một má mở | 0 | 0 | Chưa nâng đủ |
| Nhả ngay trên vị trí ban đầu | 114,326 | 0 | Ngoài đích |
| Giữ trên vùng đích | 114,424 | 0 | Chưa nhả |

Hai ảnh cuối của ca gắp đúng và ca đẩy đều cho thấy hộp trong đích. Ca đẩy có khoảng dư 26,754 mm nhưng thiếu mốc nâng nên đồng hồ ổn định hợp lệ chưa bắt đầu. Ở ca giữ, tâm hộp vẫn cao 424,516 mm theo world dù hình chiếu nằm trọn trong đích. Kiểm tra riêng XY hoặc ảnh cuối sẽ bỏ qua các khác biệt này. Ở lượt chuẩn, cửa sổ liên tục cuối bắt đầu từ bước 9076 và kết thúc ở bước 12620, gồm cả thời gian rút tay.

Hai lần chuẩn bị đường đẩy trước đó không hội tụ IK và được lưu riêng. Tổng cộng có sáu bản ghi, một thành công và năm thất bại. Bốn tình huống có chủ đích kiểm tra logic chấm, chưa cho phép ước lượng tỷ lệ thành công khi người điều khiển bằng camera.

### Đáp ứng với luồng HandCommand giả lập

Mẫu đầu đặt mốc tay tại (0,04 | −0,02 | 0,54) m và giữ độ mở 0,65. Từ đích ban đầu (0,32 | −0,16 | 0,409892) m, tay giả lần lượt đi sang phải, lên trên rồi ra xa camera, mỗi đoạn 80 mm. Với tỷ lệ 0,5, đích dịch lần lượt −40 mm theo Y, +40 mm theo Z và +40 mm theo X của hệ world. Sai số FK sau mỗi đoạn là 0,32, 0,86 và 0,38 mm. Đây là sai số tại ba điểm cuối, chưa phản ánh sai số cực đại dọc quỹ đạo hay sai số đo bàn tay.

Trong 305 mẫu nhận được, 299 mẫu tạo lệnh mới, ba mẫu đặt hoặc đặt lại mốc và ba mẫu kiểm tra mất dấu, quá hạn 250 ms hoặc IK không hội tụ. Cả ba ca lỗi đều giữ đích cùng lệnh kẹp trước đó. Khi thử đóng và mở trong không khí, khe đo được lần lượt là 0,05 và 138,36 mm.

| Điều kiện chạy | Mẫu nhận/s | Bước vật lý/s | Tỷ số thời gian mô phỏng/thực | Nhận đến áp lệnh, trung vị / p95 (ms) |
|---|---:|---:|---:|---:|
| Không mở cửa sổ | 29,14 | 1.000,0 | 1,000 | 3,045 / 3,796 |
| Có Viewer | 29,09 | 998,3 | 0,998 | 3,426 / 5,466 |

Chuỗi có khoảng ngắt chủ động để thử mất tín hiệu. Độ trễ trên đo từ lúc phần mềm nhận mẫu đến khi ghi lệnh mới vào `ctrl`. Phép đo chưa bao gồm thu ảnh, suy luận landmark hay chuyển động cơ học sau lệnh. Các lượt trên chạy riêng với lượt ghi RGB.

### Đồng bộ trạng thái, lệnh và ảnh mô phỏng

Với HandCommand giả lập, mỗi 100 bước vật lý ghi một RobotSample. Trạng thái được đọc trước khi ghi ctrl, ảnh được render trước bước vật lý kế tiếp. Đã đọc lại 105 mẫu, ba chuỗi thời gian tăng và đúng thứ tự kênh. Ở bước 8200, góc kẹp đo được −0,17568 rad, vận tốc +0,67635 rad/s và lệnh −0,06443 rad. Ảnh RGB[52] thể hiện kẹp đang đóng. Khoảng cách giữa hai góc phản ánh chuyển động đang diễn ra.

Ở 320×180, tắt bóng đổ giảm p95 từ quan sát đến hoàn tất RGB từ 143,54 xuống 52,18 ms trong hai lượt thử EGL. Tốc độ trung bình đạt thời gian thực nhưng từng lần render vẫn có thể kéo dài hơn chu kỳ phát lệnh 33,3 ms. Chưa đo trễ camera thực.

### Từ mẫu rời đến dữ liệu theo bước vật lý

Hai bản ghi thử 105 và 60 mẫu bắt đầu lần lượt ở bước 3.000 và 14.237. Khoảng cách lớn nhất giữa hai mẫu là 100 và 15.195 bước. Vì mỗi bước dài 1 ms, các mẫu này không chứa đủ lịch sử điều khiển từ reset. Thiết kế tiếp theo giữ lệnh từng bước và gắn ảnh với chỉ số bước độc lập với tốc độ render.

Thử ghi rồi đọc trong bộ nhớ với PyArrow 21.0.0 cho cả 165 mẫu cho thấy sai lệch tuyệt đối lớn nhất khi chuyển float64 sang float32 dưới 6 × 10⁻⁸ rad cho qpos và action, dưới 1,6 × 10⁻⁷ rad/s cho qvel. Phép thử chỉ kiểm tra ba vector. Metadata, timestamp Unix và ảnh JPEG của một episode đầy đủ còn cần kiểm chứng riêng.

### Ghi trọn lượt gắp–đặt từ reset

Bộ ghi sử dụng kịch bản chín pha trên Pedestal và kiểm tra ổn định thêm 2 s. Mỗi lần áp lệnh đưa hệ từ trạng thái k sang k + 1. Vì vậy sau 12.620 bước 1 ms có 12.621 trạng thái, gồm cả trạng thái ban đầu và cuối. Bộ ghi tạo 127 ảnh từ bước 0 đến 12.600 cách nhau 100 bước và một ảnh cuối ở bước 12.620. Ảnh lấy từ bản sao trạng thái MuJoCo nhằm tránh ảnh hưởng đến động lực học.

Trong lượt scripted-1798602226259828520, đáy hộp cao hơn bàn 114,282 mm cuối pha nâng và 114,373 mm cuối pha vận chuyển. Hộp được nhả hoàn toàn, nằm trong đích với khoảng dư 28,580 mm và đạt tiêu chí ổn định. Đây là một lượt thử bộ ghi bằng kịch bản. Kết quả đọc lại bằng OpenArm Dataset 0.4.0 khớp số đếm khi ghi.

### Đối chiếu ảnh và lệnh theo bước vật lý

Bộ đọc kiểm tra thứ tự J1–J7 rồi kẹp trong ba bảng dữ liệu logic, đối chiếu timestamp Unix với đồng hồ monotonic đã lưu và giải mã 128 ảnh RGB 320 × 180. Tại mỗi bước có ảnh và lệnh, thời điểm hoàn tất ảnh nằm sau khi ghi lệnh và trước khi đọc trạng thái bước kế tiếp. Sai lệch tuyệt đối lớn nhất giữa action trong Parquet và bản float64 là 5,96 × 10⁻⁸ rad. Sau khi đổi bản gốc sang float32, mọi giá trị khớp.

| Ảnh | Bước | Thời gian mô phỏng (s) | Kẹp đo (rad) | Lệnh (rad) | Quan sát |
|---|---:|---:|---:|---:|---|
| 0 | 0 | 0,000 | 0,000000 | −0,000006 | Bắt đầu mở sau reset |
| 64 | 6400 | 6,400 | −0,321499 | 0,000000 | Đang vận chuyển hộp |
| 127 | 12620 | 12,620 | −0,507220 | Không có | Hộp trong đích, tay đã rút |

Trong pha đóng, từ bước 3700 đến 3800, lệnh thay đổi từ −0,456433 lên −0,329339 rad, trong khi góc đo tăng từ −0,496588 lên −0,441475 rad. Kẹp đang tiến về mục tiêu. Khi giữ hộp ở bước 6400, vật cản hai má tiếp tục khép. Chênh lệch lúc này phù hợp với tiếp xúc đã ghi nhận trong pha vận chuyển. Đọc lại xác nhận cấu trúc và thời gian của bản ghi, chưa chứng minh khả năng tái hiện quỹ đạo bằng action.

### Kiểm tra dữ liệu trước khi phát lại bằng lệnh

Hai lượt kịch bản scripted-1798602226259828520 và scripted-1798604216740595712 cùng có ID 0 trong hai bộ dữ liệu riêng. Cả hai qua validator OpenArm Dataset 0.4.0. Kiểm tra bổ sung đối chiếu thứ tự kênh, timestamp, 128 ảnh, góc và vận tốc khởi tạo, cấu hình cảnh cùng toàn bộ 260 giá trị trạng thái tích phân với model Pedestal 3.1.0 trên MuJoCo 4.2.0. Lệnh float64 và chuỗi quan sát khớp giữa hai lần ghi. Chọn lượt thứ hai do có mốc tiếp xúc và kết quả chấm tự động.

Bản ghi đủ lệnh tại từng bước 1 ms. Quỹ đạo XYZ trung điểm hai má và góc ngón thứ hai không được lưu trực tiếp. Có thể dùng FK của site trên bảy góc khớp quan sát làm tham chiếu riêng. Kết quả kiểm tra định dạng và reset chưa chứng minh chuyển động sẽ lặp lại khi phát lệnh.

### Phát lại bằng lệnh actuator trên Pedestal

Tôi khôi phục 260 giá trị mjSTATE_INTEGRATION, kiểm tra scene và giữ nguyên lệnh tay trái tại home. Với mỗi khoảng 1 ms, MuJoCo nhận một vector ctrl64 gồm bảy góc tay phải và lệnh kẹp. Không chạy lại IK. Mô phỏng tự tính lực và tiếp xúc. Bộ chấm PickScore đọc trạng thái mới ở từng bước, độc lập với nhãn gốc.

| Đại lượng | Gốc | Replay |
|---|---:|---:|
| Bước nâng đủ 50 mm | 4.962 | 4.962 |
| Bước nhả | 8.960 | 8.960 |
| Độ nâng cực đại (mm) | 114,382076 | 114,382076 |
| Thời gian ổn định (s) | 3,544 | 3,544 |
| Khoảng dư biên đích (mm) | 28,579971 | 28,579971 |
| Tâm hộp cuối XYZ (m) | 0,318875 / −0,319057 / 0,309892 | 0,318875 / −0,319057 / 0,309892 |
| Nhãn | Đạt | Đạt |

Trên 12.621 trạng thái, qpos và qvel tay phải khớp hoàn toàn khi quy về float32 như Parquet. Đường tham chiếu được tính FK riêng từ qpos đã lưu cho site right_ee_control_point. So với site trong replay, sai số RMS là 0,00001120 mm, lớn nhất 0,00002729 mm ở bước 4.994. Độ lệch nhỏ phù hợp với giới hạn biểu diễn của float32. Kết quả chỉ áp dụng cho một episode kịch bản, cùng phiên bản vật lý và lệnh float64 trong tệp phụ. Tua qpos chỉ tái dựng tư thế đã biết, không kiểm tra được liệu lực tiếp xúc có giữ được hộp khi áp lại lệnh hay không.

### Chuyển dữ liệu tay phải sang LeRobot v3.0

Công cụ dòng lệnh OpenArm Dataset 0.4.0 yêu cầu thêm arms/left/qpos, trong khi chỉ có dữ liệu tay phải. Tôi dùng LeRobotDataset.create trong SDK 0.7.1 để ghi trực tiếp các kênh quan sát và hành động của tay phải. Cả observation.state, observation.velocity và action đều có 8 phần tử float32 theo thứ tự joint1 đến joint7 rồi gripper. Câu lệnh nhiệm vụ được giữ nguyên từ metadata của OpenArm.

Mỗi ảnh có lệnh được ghép với trạng thái và action tại đúng sim_step. Với bước vật lý 1 ms và khoảng ảnh 100 bước, thời gian tương đối giữa hai frame là 0,1 s. Chọn các bước 0, 100, …, 12.600. Ảnh kết thúc ở bước 12.620 không đi kèm lệnh mới nên chỉ giữ trong bản gốc. Bản LeRobot phục vụ lấy mẫu ở 10 Hz. Replay vật lý vẫn dùng đủ 12.620 lệnh gốc.

| Frame | Bước | Thời gian (s) | Kẹp đo (rad) | Action (rad) |
|---|---:|---:|---:|---:|
| 0 | 0 | 0,0 | 0,000000 | −0,000006 |
| 63 | 6300 | 6,3 | −0,321497 | 0,000000 |
| 126 | 12600 | 12,6 | −0,507220 | −0,510510 |

SDK đọc lại đủ 127 frame của một episode. Các vector khớp chính xác với Parquet nguồn tại các bước được chọn. Ảnh observation.images.scene được nhúng trực tiếp. Sau khi chuyển tensor CHW về HWC và làm tròn thang 0–1 về uint8, toàn bộ ảnh trùng từng pixel với JPEG nguồn đã giải mã. Đã kiểm tra task và thời gian cho cả 127 frame. Phép thử chưa đánh giá huấn luyện hay khả năng tổng quát hóa.

### Phân tích lại bản ghi 105 mẫu

Bản ghi dùng bước vật lý 1 ms. Mẫu đầu ở bước 3000 sau khi cảnh ổn định và kẹp tới mốc. Mẫu cuối ở bước 13400. Khoảng cách giữa hai mẫu liên tiếp đúng 100 bước, tương ứng 10 Hz trong thời gian mô phỏng. Mỗi hàng chứa tám kênh theo thứ tự J1–J7 phải rồi khớp kẹp thứ nhất. Tệp lưu cả tên khớp và actuator để đối chiếu với model.

| Mẫu RGB | Bước vật lý | Góc kẹp đo được (rad) | Lệnh kẹp (rad) | Diễn giải |
|---:|---:|---:|---:|---|
| 0 | 3000 | −0,50722 | −0,51051 | Giữ độ mở ban đầu |
| 52 | 8200 | −0,17568 | −0,06443 | Kẹp đang đóng |
| 104 | 13400 | −0,78088 | −0,78540 | Kẹp gần giới hạn mở |

Trên toàn đoạn, căn trung bình bình phương của chênh lệch giữa lệnh và góc đo được ở kẹp là 0,04882 rad, giá trị tuyệt đối lớn nhất là 0,18980 rad. Hai đại lượng mô tả chênh lệch tức thời khi hệ thống đang chuyển động. Không thể diễn giải chúng thành sai số của cảm biến vì lệnh mới chưa có thời gian tác động tại thời điểm quan sát.

Để kiểm tra khả năng ghi liên tục, tác giả tính khoảng thời gian từ `t_obs` đến `t_rgb` trên từng hàng bằng đồng hồ monotonic của máy. Ở lượt tắt bóng đổ, khoảng này từ 39,64 đến 127,21 ms, trung vị 44,28 ms. Cả 105 lần đều dài hơn chu kỳ 33,33 ms của nguồn lệnh danh định 30 Hz. Trong khi đó khoảng cách giữa hai lần đọc trạng thái liên tiếp trên đồng hồ máy dao động từ 66,13 đến 134,20 ms.

Sự khác biệt trên giải thích vì sao tốc độ mô phỏng trung bình có thể đạt thời gian thực nhưng nhịp nhận dữ liệu vẫn không đều. Nguồn giả lập phát theo bước mô phỏng, còn camera thật có thể phát khung hình khi bộ ghi vẫn đang xử lý ảnh trước. Cần đo số khung bị bỏ qua và tuổi lệnh khi tích hợp camera. Bản ghi 10 Hz cũng không chứa mọi lần thay đổi lệnh ở 30 Hz, nên chưa đủ để tái hiện chính xác toàn bộ chuỗi điều khiển.

## 7. Kiểm tra đầu vào camera và thiết kế thực nghiệm thị giác

### Thử nghiệm ảnh màu trên webcam laptop

Trong khi chưa có D415, tác giả dùng [công cụ xem camera](../../tools/openarm/vision.py) để kiểm tra đường nhận ảnh màu trên Ubuntu. Sau khi bỏ năm khung khởi động, chương trình nhận 486 khung 640 × 480 trong 20,035 giây. Tốc độ trung bình tính trên 485 khoảng liên tiếp giữa các lần nhận là **24,21 FPS** khi có hiển thị trực tiếp bằng ffplay. Chương trình chỉ lưu số liệu thời gian trong bộ nhớ, không ghi ảnh ra đĩa.

Ô 80 × 80 pixel giữa ảnh là vùng kiểm tra thủ công. Với ma trận độ sâu giả lập, công cụ đếm đúng 3.200/6.400 pixel bằng 0. Kết quả này chỉ xác minh phép đếm. Webcam chưa cung cấp độ sâu theo mét và chưa có bộ xác định vùng tay tự động.

### Theo dõi bàn tay trên ảnh RGB

MediaPipe Hand Landmarker chạy trên CPU ở chế độ video, theo dõi tối đa một bàn tay. Trên ảnh gốc chưa lật, gốc tọa độ ở góc trên trái, u tăng sang phải và v tăng xuống dưới. Điểm đại diện là trung bình cộng của năm điểm gồm cổ tay (0) và gốc các ngón trỏ, giữa, áp út, út (5, 9, 13, 17). Cách chọn này tránh dùng đầu ngón đang cử động để xác định tâm. Khi không có bộ 21 điểm hợp lệ, chương trình báo NO HAND và không vẽ lại kết quả cũ.

Lượt chạy trực tiếp 640 × 480 nhận 1.131 khung trong 40,008 s, tương ứng 28,24 FPS. Có 772 khung trả về 21 điểm và 359 khung không có kết quả. Không có nhãn xác định khung nào thực sự có tay nên các số đếm này không đo độ chính xác hoặc tỷ lệ mất dấu. Không lưu ảnh. Tọa độ pixel chưa thể dùng trực tiếp cho trường xyz_camera_m của HandCommand.

### Định vị AprilTag bằng webcam đơn

Bộ nhận diện tìm đúng một thẻ thuộc họ 36h11, ID 0. Giao điểm hai đường chéo tứ giác cho tâm chiếu trên ảnh. Nếu thẻ biến mất hoặc có nhiều thẻ cùng ID, chương trình bỏ kết quả của frame đó. Tâm thẻ nằm trên mu bàn tay và có thể lệch tâm lòng bàn tay mà MediaPipe ước lượng. Việc so sánh hai nguồn cần bù độ lệch này.

Để ước lượng vị trí 3D, bộ giải IPPE Square trong OpenCV dùng bốn góc, kích thước cạnh ngoài viền đen, ma trận nội tại và hệ số méo của webcam. Trục X hướng phải, Y hướng xuống, Z hướng ra xa camera. Cần đo cạnh trên vật thật, kể cả khi trình chiếu thẻ trên điện thoại. Nếu chưa có hiệu chuẩn, chương trình chỉ hiển thị pixel.

Trong phép thử ảnh tổng hợp, cạnh 40 mm đặt vuông góc trục nhìn ở độ sâu 400 mm với tiêu cự 800 px cho cạnh chiếu 80 px. Tâm kỳ vọng (20 | −20 | 400) mm, nghiệm đo từ ảnh giả lập (20,043 | −20,043 | 400,854) mm. Kiểm thử cũng xác nhận từ chối ID 1, báo mất khi che nửa thẻ và nhận lại khi bỏ che. Sai số này chỉ phản ánh trường hợp tổng hợp, chưa đo độ chính xác webcam.

Lượt webcam 640 × 480 nhận 1.170 frame trong 45,006 s (25,97 FPS), không có frame nào trả về ID 0. Người dùng xác nhận khung nhận diện bám đúng mã trên điện thoại. Lượt thứ hai ở cùng độ phân giải nhận 1.753 khung trong 60,016 s (29,19 FPS). Bộ nhận diện trả về ID 0 trên 1.345 khung, vắng mặt trên 408 khung. Có 5 lần chuyển từ có sang mất dấu và 4 lần nhận lại sau đó. Lượt đo kết thúc ở trạng thái không thấy thẻ. Không có nhãn về thời gian thẻ thực sự hiện diện nên không thể dùng tỷ lệ khung có ID làm độ chính xác nhận diện.

### Hiệu chuẩn nội tại và kiểm tra hướng bằng AprilTag

Webcam 640 × 480 quan sát bảng 8 × 5 ô vuông, mỗi ảnh có 28 góc trong. Trong 20 góc nhìn, cứ năm ảnh dành riêng ảnh thứ năm để kiểm tra. Trên bốn ảnh này, chương trình chỉ ước lượng tư thế bảng, giữ nguyên nội tại từ 16 ảnh huấn luyện. Lần đầu với ảnh chụp lại màn hình, tỷ số tiêu cự 0,769 nằm ngoài khoảng thử 0,8–1,25. Lần dùng ảnh gốc đạt fx = 652,954, fy = 650,821, cx = 311,596, cy = 254,201 px. RMS chiếu lại trên tập ước lượng là 0,1639 px và trên tập kiểm tra là 0,1054 px (p95 0,1961 px). Đây là sai số chiếu ảnh, chưa phải sai số vị trí trên bàn.

Vì chưa đo cạnh thẻ, tác giả quy ước một cạnh ngoài viền đen bằng một đơn vị. Mỗi hướng giữ bốn giây, lấy trung vị giây cuối trừ mốc giữa. Điều kiện kiểm tra là thành phần được yêu cầu đúng dấu và lớn hơn 0,1 cạnh theo chiều yêu cầu. Phép ánh xạ thử là Δrobot = 0,5 (ΔZ, −ΔX, −ΔY). Không gửi lệnh đến actuator.

| Hướng trên ảnh | Δcamera theo trục yêu cầu | Δrobot tương ứng | Lượt |
|---|---:|---:|---|
| Phải | X +2,777 | Y −1,388 | Đo lại |
| Trái | X −1,572 | Y +0,786 | Đo lại |
| Lên | Y −1,712 | Z +0,856 | Đầu |
| Xuống | Y +1,068 | Z −0,534 | Đầu |
| Xa | Z +0,926 | X +0,463 | Đầu |
| Gần | Z −2,516 | X −1,258 | Đầu |

Lượt đầu đạt 4/6. Khi yêu cầu sang phải, X thay đổi −0,073 cạnh. Khi yêu cầu sang trái, X thay đổi +0,193 cạnh và Z thay đổi +1,468 cạnh. Đo riêng hai chiều ngang với mốc mới và vạch hướng dẫn cho kết quả 2/2. Chưa có một lượt duy nhất đạt cả sáu chiều. Phép thử không đánh giá độ chính xác tuyệt đối, nhiễu chéo trục hay hiệu chuẩn ngoại tại camera–robot.

### Độ ổn định của cặp AprilTag trên cùng màn hình

Hai thẻ ID 0 và 1 có cạnh lần lượt 800 và 600 pixel trên ảnh rộng 1.000 pixel. Khoảng cách tâm thiết kế là 900 pixel. Khi ảnh vừa chiều rộng iPhone 12 Pro Max, giả định cạnh lớn 56,97 mm cho khoảng cách tâm danh nghĩa 64,091 mm. Lượt đầu không hoàn tất. Sau khi cho phép bắt đầu khi ít nhất 80% khung trong 2 giây có đủ cặp, hệ thống đo 10 giây ở 30 FPS. Có 299/301 khung đủ cặp, thiếu 0,66%. Các thống kê vị trí chỉ dùng khung đủ cặp.

| ID | XYZ trung bình (mm) | Độ lệch chuẩn mẫu X, Y, Z (mm) | RMS chiếu lại (px) |
|---|---|---|---:|
| 0 | −44,296 / −20,561 / 229,544 | 0,621 / 0,207 / 1,413 | 0,270 |
| 1 | −43,105 / 43,833 / 224,654 | 0,218 / 0,189 / 0,914 | 0,236 |

Trung vị tỷ lệ cạnh chiếu là 0,7787 so với tỷ lệ thiết kế 0,75. Phối cảnh có thể thay đổi tỷ lệ này. Trung vị khoảng cách tâm 3D là 64,594 mm. Trung vị độ lệch tuyệt đối so với danh nghĩa là 0,502 mm. Do cùng dùng kích thước màn hình giả định cho cả ước lượng lẫn tham chiếu, phép thử không xác nhận sai số tuyệt đối theo mm. Độ rung quan sát bao gồm cả chuyển động điện thoại nếu có.

### Đánh giá One Euro Filter trên AprilTag

[One Euro Filter](https://gery.casiez.net/1euro/) điều chỉnh tần số cắt theo vận tốc ước lượng. Trong [bản thử](../../tools/openarm/hand_filter.py), vận tốc thô trên mỗi trục bằng hiệu vị trí (m) chia cho khoảng thời gian thực giữa hai frame (s). Lọc vận tốc ở 1 Hz rồi đặt tần số cắt vị trí bằng 1 Hz cộng 15 lần độ lớn vận tốc đã lọc theo từng trục. Mẫu đầu sau mất dấu hoặc khoảng ngắt trên 0,2 s khởi tạo lại bộ lọc. Đây là cấu hình thử trên ID 0, chưa dùng cho HandCommand.

Mỗi lượt đo cùng một luồng XYZ trước và sau lọc. Bỏ hai giây đầu của pha giữ yên, sau đó đo RMS khoảng cách đến tâm trung bình riêng của từng chuỗi trong 5 giây. Hai pha chuyển động dùng vạch hướng dẫn hình sin có chu kỳ 6 s và 2,5 s. Độ trễ là hiệu thời điểm vượt cùng một mốc X theo cùng chiều, nội suy tuyến tính giữa hai frame. Mốc X là trung bình của phân vị 10 và 90 của X thô theo pha. Loại các cặp cách nhau trên 0,5 s hoặc bị ngắt tracking. Đây là độ trễ do lọc, chưa bao gồm độ trễ camera hay robot.

| Lượt | Biên độ vạch mỗi bên | RMS giữ yên thô → lọc (mm) | Chậm, frame hợp lệ | Trễ chậm trung vị | Nhanh, frame hợp lệ | Trễ nhanh trung vị |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 18% bề ngang | 27,233 → 26,946 | 335/360 | 76,3 ms (4 cặp) | 196/300 | Chưa đo được |
| 2 | 18% | 1,270 → 1,246 | 305/360 | 71,3 ms (4 cặp) | 113/300 | Chưa đo được |
| 3 | 9% | 2,927 → 2,666 | 336/360 | 88,6 ms (4 cặp) | 254/299 | 72,6 ms (2 cặp) |

Lượt 1 có độ lệch chuẩn X thô 24,898 mm nên khó tách chuyển động điện thoại khỏi nhiễu. Lượt 2 có 149/149 frame giữ yên hợp lệ. Độ lệch chuẩn trên X, Y, Z lần lượt giảm từ 0,563, 0,223, 1,122 xuống 0,526, 0,210, 1,115 mm. Các giá trị theo mm phụ thuộc vào kích thước thẻ ước tính. Lượt 3 giảm RMS khoảng 8,9%, nhưng chỉ có hai cặp đo trễ nhanh. Giảm biên độ cũng làm giảm tốc độ vạch. Cần thử lặp với cùng quỹ đạo trước khi kết luận về tham số tối ưu.

### So sánh bám vạch bằng webcam RGB

Dùng cùng webcam 640 × 480, OpenCV 5.1.0 và tín hiệu chưa lọc. Người thực hiện lần lượt điều khiển tâm lòng bàn tay bằng tay trống và tâm thẻ ID 0 bằng điện thoại. Mỗi phương pháp có hai chu kỳ, mỗi chu kỳ giữ 5 s (bỏ 1,5 s đầu), di chuyển chậm 8 s và nhanh 6 s. Vạch chạy ngang theo hình sin với biên độ 57,6 px, chu kỳ 4 s rồi 2 s. Hai lần quay riêng dùng cùng quỹ đạo hướng dẫn. Không lưu hình ảnh.

| Chỉ số | MediaPipe | AprilTag |
|---|---:|---:|
| FPS toàn phiên | 29,98 | 30,00 |
| Frame có kết quả trong khoảng chấm | 1.050/1.050 | 967/1.050 |
| Tỷ lệ thiếu kết quả | 0% | 7,90% |
| Thời gian từ nhận frame đến có kết quả, trung vị / p95 (ms) | 12,97 / 19,22 | 5,26 / 6,38 |
| Sai lệch ngang tuyệt đối trung bình với vạch (px) | 64,61 | 44,50 |
| RMS vị trí 2D quanh trung bình lúc giữ, lượt 1 / 2 (px) | 1,29 / 16,24 | 75,00 / 10,66 |
| Frame hợp lệ khi chậm | 479/479 | 480/480 |
| Frame hợp lệ khi nhanh | 360/360 | 327/360 |

Thời gian xử lý tính trên cả frame không có kết quả, không gồm thời gian phơi sáng, hiển thị hay áp lệnh robot. Sai lệch ngang và RMS chỉ tính khi có điểm. Sai lệch bám vạch gồm phản ứng của người, chuyển động thiết bị và độ trễ hiển thị. Đặc biệt, AprilTag thiếu 50/105 frame ở lần giữ đầu, còn MediaPipe lệch vạch trung bình 98 px ở lần giữ thứ hai. Vì vậy RMS này không thể tách riêng nhiễu cảm biến. Không có nhãn độc lập về sự hiện diện nên thiếu kết quả không đồng nghĩa với lỗi nhận diện.

Ưu tiên MediaPipe cho thử nghiệm chụm ngón vì có cả đầu ngón cái lẫn ngón trỏ và duy trì kết quả trong hai chu kỳ. AprilTag cho thời gian xử lý ngắn hơn và được giữ làm đối chứng hình học. Hai nguồn đo trên hai vật khác nhau, chưa có thẻ gắn cố định trên mu tay để bù lệch đến tâm lòng bàn tay. Chưa kết luận về sai số XYZ hoặc tỷ lệ gắp thành công.

Các phép thử dưới đây là đề xuất để hoàn tất nhánh Vision của [kế hoạch mười ngày đầu](ROADMAP.md). Chưa có kết quả đo trên D415. Mục đích là xác định sai số xuất hiện ở camera, ở ánh xạ tọa độ hay ở bộ điều khiển.

### 7.1. Phương án mở rộng khi có camera RGB-D

Khi kiểm tra nguồn, RealSense SDK nhận 0 thiết bị. Webcam Sonix ở 640×480 có thông số nội tại từ hiệu chuẩn trước đó (fx, fy) = (652,95, 650,82) px và (cx, cy) = (311,60, 254,20) px. MediaPipe nhận đủ 21 điểm trên 869/900 frame (96,56%) và xuất được cả hai trạng thái kẹp. Tỷ lệ này mô tả số frame có phát hiện, chưa đo độ chính xác cử chỉ. Z = 0,5 m là giả định của phép chiếu. Chín mẫu giả lập kiểm tra giao diện XYZ và kẹp độc lập với webcam.

Kiểm thử với nội tại giả lập fx = fy = 500 px, tâm ảnh (320, 240) và depth trung vị 0,5 m cho XYZ (0,04, −0,02, 0,50) m tại pixel (360, 220). Dịch lên 80 px cho Y giảm 0,08 m. Một pixel nhiễu 4 m tại tâm không làm đổi trung vị. Khi chỉ còn 12/25 pixel hợp lệ, mẫu bị loại. Phép thử dùng RealSense SDK với dữ liệu tạo sẵn, chưa đo sai số thiết bị.

Trong lượt webcam riêng, 874/885 frame có landmark nhưng chỉ 605 mẫu hợp lệ, gồm 7 lần đặt mốc và 598 cập nhật. Có 11 frame mất tay và 269 frame có landmark nhưng không qua điều kiện đầu vào. Cần đếm riêng lý do loại trước khi điều chỉnh ngưỡng.

Căn ảnh độ sâu theo ảnh màu và ghi rõ độ phân giải, thông số nội tại, đơn vị depth, FPS quan sát được và tỷ lệ pixel thiếu độ sâu trong vùng tay. Với MediaPipe, chọn trước một định nghĩa tâm lòng bàn tay dùng nhất quán giữa các lượt. Lấy trung vị độ sâu hợp lệ quanh điểm đó và loại mẫu nếu vùng đo không đủ dữ liệu. Với AprilTag, đo kích thước thẻ và phần lệch từ tâm thẻ đến cùng điểm đại diện. Khi xoay cổ tay, phải xoay cả vector lệch này. Nếu bỏ qua, hai phương pháp có thể cho kết quả khác nhau ngay cả khi cùng đo đúng vị trí riêng của chúng.

Đặt các điểm chuẩn trên bàn và đo thêm ở nhiều độ cao. Dùng một tập để xác định phép đổi hệ trục và một tập riêng để đánh giá. Báo khoảng cách Euclid giữa vị trí ước lượng và vị trí chuẩn bằng mm trước khi nhân tỷ lệ điều khiển. Khi đánh giá robot, đối chiếu FK với đích đã nhân tỷ lệ. Cách tách này tránh quy sai số do chủ đích thu nhỏ chuyển động cho camera.

### 7.2. So sánh bộ theo dõi và bộ lọc

Cho hai bộ theo dõi xử lý cùng chuỗi ảnh đã được phép sử dụng. Giữ nguyên đường đi, số lần lặp, điểm kiểm tra và tín hiệu chụm ngón. Đánh giá riêng các đoạn đứng yên, chuyển động chậm, nhanh, bị che khuất và xuất hiện lại. So sánh tín hiệu thô với One Euro Filter trên cùng chuỗi XYZ. Chọn cấu hình trên tập hiệu chỉnh rồi mới đánh giá trên tập kiểm tra.

| Đại lượng | Cách tính đề xuất | Câu hỏi cần trả lời |
|---|---|---|
| Sai số 3D (mm) | Trung vị và p95 khoảng cách tới điểm chuẩn độc lập | Tâm tay có được định vị đúng không? |
| Độ rung (mm) | Căn trung bình bình phương khoảng cách tới vị trí trung bình khi đứng yên | Bộ lọc làm giảm rung bao nhiêu? |
| Tỷ lệ mất dấu | Số frame không có XYZ hợp lệ chia cho tổng frame nhận được | Phương pháp nào dễ bị che khuất hơn? |
| Trễ khi chuyển động (ms) | So thời điểm tín hiệu thô và đã lọc đi qua cùng mốc trên cùng chiều chuyển động | Mức giảm rung phải đánh đổi bao nhiêu độ trễ? |
| Tuổi lệnh (ms) | Hiệu giữa thời điểm áp lệnh và lúc nhận đúng frame nguồn trên cùng đồng hồ | Khi ghi RGB, lệnh có bị trễ quá ngưỡng không? |

Khi báo cáo sai số, cần công bố cả số mẫu hợp lệ và tổng số mẫu. Nếu chỉ xét những frame dễ nhận dạng, một phương pháp mất dấu thường xuyên vẫn có thể cho sai số trung vị thấp.

### 7.3. Nhận diện chụm ngón và khôi phục sau mất dấu

[Bộ nhận diện](../../tools/openarm/pinch.py) chia khoảng cách hai đầu ngón cái và trỏ (4–8) cho khoảng cách hai gốc ngón trỏ và út (5–17) trong ảnh. Bỏ mẫu nếu mất tay hoặc bề rộng dưới 25 px tại độ phân giải 640 × 480. Tỷ số giảm ảnh hưởng của khoảng cách tới camera nhưng vẫn nhạy với tư thế xoay tay.

Lượt đầu thiếu mẫu khi giới hạn thời gian cố định. Lượt sau chờ đủ 60 mẫu hợp lệ mỗi tư thế sau 2 giây chuẩn bị. Trung vị khi mở là 1,4981 và khi chụm là 0,2540. Chia ba khoảng từ phân vị 95 của nhóm chụm đến phân vị 5 của nhóm mở. Đóng khi tỷ số ≤ 0,5107, mở khi ≥ 0,7503. Trong vùng giữa, duy trì trạng thái trước. Nếu mất dấu, kết quả trả về không hợp lệ và bộ nhớ trạng thái không đổi.

Ba chu kỳ độc lập với tập hiệu chỉnh gồm sáu pha dài 3 giây, bỏ giây đầu mỗi pha để người dùng phản ứng. Cả 360 frame được chấm đều hợp lệ. Có 176/180 frame mở và 180/180 frame chụm khớp yêu cầu trên màn hình. Lần mở đầu chuyển trạng thái tại giây 1,17, tạo bốn frame lệch. Không quan sát đảo lệnh lặp lại khi giữ ở năm pha còn lại. Tỷ lệ khớp 98,89% phản ánh một lượt làm theo hướng dẫn, chưa có nhãn độc lập về thời điểm ngón tay thực sự chạm nhau. Thử nghiệm chỉ xuất tín hiệu grip.

**Kiểm tra tiếp theo.** Thử giữ cổ tay đứng yên trong khi chụm và mở ngón, sau đó lặp lại khi di chuyển. Đếm riêng lần đóng nhầm, mở nhầm, mất tín hiệu ngón và dịch chuyển ngoài ý muốn của tâm tay. Khi che tay rồi đưa lại, kiểm tra đích và độ mở ngay trước mất dấu và ở mẫu hợp lệ đầu tiên sau phục hồi. Không suy ra độ chính xác nhận diện ngón từ kết quả đóng mở bằng lệnh giả lập.

### 7.4. Từ webcam tới đích điều khiển hai trục

Nguồn [mediapipe_plane](../../tools/openarm/webcam_input.py) dùng nội tại webcam để chiếu tâm bàn tay lên mặt phẳng Z = 0,5 m quy ước. Sau lọc và ánh xạ với tỷ lệ 0,5, trong một lượt 45,010 s, X đích giữ 0,320 m, Y từ −0,1926 đến −0,1000 m và Z từ 0,3536 đến 0,4500 m. Đây là đích tính toán, chưa phải vị trí đo từ FK.

Trong 1.347 frame, có 999 lần cập nhật đích, 11 lần đặt mốc và 337 lần giữ. Chỉ 110 frame không có landmark. Các điều kiện hợp lệ bổ sung được mô tả trong [giao diện](CONTRACT.md). Có 233/999 cập nhật bị cắt biên, nên cần theo dõi ảnh hưởng của giới hạn khi ghép IK. Không dùng dữ liệu này để suy ra độ sâu tay thật.

### 7.5. Điều khiển tay phải bằng webcam trong MuJoCo

Trong 60 s, bộ điều khiển lấy mẫu mới nhất từ webcam ở 24,98 Hz. MuJoCo chạy 1.000 bước mỗi giây với bước thời gian 1 ms. Trong 1.499 mẫu, 28 mẫu đặt mốc, 654 mẫu giữ đích và 817 mẫu áp lệnh qua IK và position actuator. Trong số lệnh đã áp, 97 lệnh chạm giới hạn vùng điều khiển. Không ghi nhận lỗi hội tụ IK trong lượt này. Thử nghiệm riêng dùng lỗi IK giả lập để kiểm tra giữ lệnh.

| Đại lượng | Trung vị | Phân vị 95% |
|---|---:|---:|
| Từ lúc bộ điều khiển lấy mẫu đến ghi ctrl | 4,70 ms | 7,07 ms |
| Từ lúc đọc frame đến ghi ctrl | 41,65 ms | 57,88 ms |
| Khoảng cách giữa đích và tâm kẹp FK | 0,82 mm | 6,58 mm |

Hai phép đo thời gian dùng cùng đồng hồ monotonic trên laptop, chưa bao gồm thời gian từ lúc cảm biến phơi sáng đến lúc đọc frame hoặc thời gian cơ cấu đáp ứng. Sai số FK lấy theo nhịp hiển thị, gồm cả lúc giữ đích. X đích cố định 320 mm nhưng X đo được từ 304,87 đến 327,91 mm. Ràng buộc đích chỉ tác động lên lệnh, còn vị trí thực phụ thuộc chuyển động các khớp trong mô phỏng. Sai số này không đánh giá độ chính xác định vị tay bằng webcam.

Có 612 lệnh đóng và 205 lệnh mở. Khe kẹp đo được từ xấp xỉ 0 đến 138,63 mm. Các số đếm bao gồm lệnh lặp lại cùng trạng thái. Lượt này kiểm tra phản hồi hai trục và kẹp, chưa đánh giá gắp vật hay ghi RobotSample từ webcam.

Khi quan sát trực tiếp trong MuJoCo, người điều khiển xác nhận tay phải nâng theo chuyển động bàn tay, kẹp đóng khi chụm ngón và mở khi tách ngón. Khi bàn tay ra khỏi khung hình webcam, đầu kẹp giữ vị trí theo quan sát.

Trong lần kiểm tra lại 60 s với webcam, 433 mẫu giữ đích và 19 mẫu đặt mốc đều giữ nguyên lệnh actuator. Lần nâng lớn nhất chưa cắt biên đạt 157,78 mm trên mặt phẳng ảo và 78,89 mm ở đích. Kết quả xác nhận tỷ lệ 0,5, chưa cho biết quãng đường thực của bàn tay. Sai số FK trung vị và phân vị 95% lần lượt là 0,92 và 5,39 mm. Độ trễ từ đọc frame đến ghi ctrl tương ứng là 42,04 và 59,45 ms.

Để kiểm tra riêng luồng RGB-D, thử nghiệm tạo landmark và depth giả lập ở 10 Hz. Tại Z camera 0,5 m và fy = 500 px, nâng 40 pixel tương ứng 40 mm. Z đích tăng từ 409,89 lên 429,89 mm, FK đo 430,30 mm. Khe kẹp khi mở vượt 130 mm và khi đóng dưới 1 mm. Khi mất depth, bộ điều khiển giữ lệnh, sau đó đặt mốc lại ở mẫu hợp lệ đầu tiên. Thử nghiệm dùng cùng ánh xạ hai trục với webcam, chưa đánh giá điều khiển theo độ sâu.

### 7.6. Đồng bộ trạng thái, lệnh và ảnh khi điều khiển bằng webcam

Trong 42,540 s, hệ thống nhận 1.066 mẫu gồm 886 lần giữ đích, 19 lần đặt mốc và 161 lần áp lệnh. Khi vừa ghi vừa hiển thị, tốc độ vật lý đạt 999,8 Hz và hệ số thời gian thực xấp xỉ 1. Bộ ghi lấy 60 lần áp lệnh cách nhau ít nhất 100 bước vật lý, gồm 41 lệnh mở và 19 lệnh đóng. Webcam chỉ cung cấp tín hiệu điều khiển.

Bộ ghi đọc qpos và qvel trước khi ghi action vào ctrl. MuJoCo render RGB trước khi tiến thêm bước vật lý. Cả 60 mẫu có thứ tự kênh J1–J7 rồi kẹp, sim_step và từng timestamp tăng nghiêm ngặt, t_obs ≤ t_action ≤ t_rgb. Phân vị 95% từ quan sát đến hoàn tất RGB là 28,69 ms.

| Ảnh MuJoCo | sim_step | J1 đo / lệnh (rad) | Kẹp đo / lệnh (rad) |
|---|---:|---:|---:|
| RGB[0] | 14237 | 0,88475 / 0,91852 | −0,50722 / 0 |
| RGB[30] | 24666 | 0,96933 / 1,00863 | 0 / 0 |
| RGB[59] | 45510 | 0,86203 / 0,88492 | −0,13498 / 0 |

Ở ảnh cuối, lệnh đóng đã được gửi trong khi kẹp vẫn còn mở một phần. Ảnh mô tả trạng thái lúc ra lệnh. Khoảng cách thời gian mô phỏng giữa các mẫu có trung vị 133 ms và lớn nhất 15,195 s giữa mẫu 33 và 34. Bộ ghi bỏ qua các lần giữ đích và đặt mốc. Bản ghi đủ để kiểm tra đồng bộ trong từng mẫu nhưng thiếu các lệnh trung gian để tái hiện đầy đủ quỹ đạo. Đây là lượt kiểm thử, không tính vào số demo thành công.

### Kiểm tra điều khiển trước khi thu thử

Trong 60,002 s với webcam Sonix, 725 mẫu không cắt biên khớp ánh xạ ΔY = −0,5 ΔX tay và ΔZ = −0,5 ΔY tay trên mặt phẳng ảo. X đích giữ 0,320 m. Có 137 lần giới hạn đích và 37 lần đặt mốc. Cả 612 mẫu không hợp lệ đều giữ đích và lệnh. Vì thao tác thử có chủ đích đưa tay ra khỏi ảnh, tỷ lệ 612/1.511 không đo riêng lỗi tracker. Trung vị từ đọc ảnh đến ghi lệnh là 37,57 ms và p95 là 56,03 ms. Khe mở tối đa đo được 138,58 mm.

Tâm hộp và đích cách nhau 160 mm theo Y. Với tiêu cự ngang 652,95 px, mặt phẳng giả định Z = 0,5 m và tỷ lệ 0,5, dịch đích 160 mm cần khoảng 418 px theo chiều ngang ảnh đã khử méo nếu dùng một mốc. Hạ 100 mm cần khoảng 260 px theo chiều dọc. Cần để đủ khoảng trống từ mốc tay đến biên ảnh khi thử gắp. Các số liệu trên chưa chứng minh gắp thành công.

### Ghi liên tục từ reset với webcam RGB

Lượt thử `webcam-1798615911729720201` dùng 3 giây mô phỏng đầu để mở kẹp và tự động đưa tay phải đến phía trên hộp. Từ bước 3000, webcam điều khiển trên mặt phẳng YZ. Bộ ghi giữ cả lệnh ở các bước giữa hai mẫu tay, kể cả lúc mất dấu. Trong 1.021 mẫu có 407 HOLD, 10 ANCHOR, 521 TRACK và 83 LIMIT. Tốc độ nhận 22,76 Hz, vật lý thực hiện 718 bước mỗi giây thực khi vừa ghi vừa hiển thị. Mỗi bước vẫn tương ứng 1 ms mô phỏng. Độ trễ trung vị từ đọc ảnh tới áp lệnh là 51,29 ms.

Ảnh ở 3,0 / 30,0 / 32,9 / 35,214 s cho thấy hộp trên bàn, trong kẹp, trước khi nhả và sau khi kẹp mở. Bộ chấm ghi đáy hộp vượt 50 mm lúc 29,726 s, tối đa 58,996 mm. Hai má hết tiếp xúc lúc 33,013 s. Sau 11 lần đặt lại bộ đếm, hộp ổn định từ 33,214 đến 35,214 s với dung sai 1 mm và 1°. Tâm cuối (0,313771 / −0,297242 / 0,309892) m. Mép gần nhất còn cách biên trong 5,607 mm. Đây là lượt thử có hỗ trợ tiếp cận, chưa tính vào demo chính thức.

Validator 0.4.0 chấp nhận episode 0 của lượt webcam trên. Replay 35.214 action từ reset tái hiện thành công cùng thời điểm nâng, nhả và ổn định. Sai lệch tâm hộp cuối và độ nâng đều 0 mm. Sai số RMS tại site điều khiển là 0,00001244 mm. LeRobot giữ một mẫu mỗi 100 bước, đủ 353 cặp ảnh và lệnh ở 10 Hz. Ảnh cuối bước 35.214 chỉ có trạng thái nên giữ ở bản gốc. Toàn bộ 353 frame đọc lại khớp. Ở bước 32.100, float32 lưu 32,1 s thành 32,099998474 s. Kiểm tra theo độ chính xác lưu trữ và đối chiếu riêng bước nguyên giúp phân biệt làm tròn với lệch frame.

### Chuẩn bị thu có thay đổi bố trí

Đợt thu mới đặt mục tiêu 10 demo thành công với Motion Scale 0,7. Thống kê bắt đầu lại từ seed 16001, tách biệt với đợt 0,5 và các pilot. Mọi lần thử chính thức trong đợt mới đều tính vào mẫu số. Dừng khi đủ 10 thành công hoặc tỷ lệ tích lũy dưới 30% từ lần thứ 20. Tám vị trí Y của hộp từ −145 đến −180 mm và tám vị trí Y của đích từ −290 đến −325 mm được ghép theo hoán vị vòng, bước 5 mm. X cùng bằng 320 mm. Mỗi lượt thay cả hai vị trí nhưng không khảo sát độ biến thiên theo X.

Mỗi seed được đối chiếu sau reset và sau 1 s vật lý. Sáu nghiệm IK hướng xuống gồm điểm trung tính cố định (320, −235, 410) mm, tiếp cận, kẹp, nâng, trên đích và thả. Sai số lớn nhất 0,3654 mm trên 384 nghiệm. Phép thử IK chưa xác nhận va chạm dọc quỹ đạo. Đợt thu sử dụng webcam RGB laptop. Trên mặt phẳng ảo, tay điều khiển Y, Z và độ mở kẹp. X cố định nên không đánh giá được điều khiển theo chiều sâu. Lượt Day 15 tự căn trên hộp được tách khỏi đợt thu này.

### So sánh Motion Scale trên cùng bố trí

Bảng ghi kết quả theo bộ chấm MuJoCo và độ nâng tối đa của đáy hộp. Mỗi seed xác định một cặp vị trí hộp và đích. Mỗi ô đã đo đại diện cho một lần thử. Các pilot không tham gia so sánh.

| Seed | Scale 0,5 | Nâng (mm) | Scale 0,7 | Nâng (mm) |
|---|---|---:|---|---:|
| 16001 | Nâng chưa đủ | 0,00 | Đạt | 93,51 |
| 16002 | Đạt | 75,58 | Đạt | 85,30 |
| 16003 | Nâng chưa đủ | 46,60 | Đạt | 90,46 |
| 16004 | Đạt | 71,88 | Đạt | 92,27 |
| 16005 | Chưa nhả | 101,17 | Đạt | 113,51 |
| 16006 | Ngoài đích | 62,09 | Đạt | 112,25 |
| 16007 | Ngoài đích | 63,79 | Đạt | 101,14 |
| 16008 | Đạt | 82,05 | Đạt | 102,48 |
| 16009 | Chưa nhả | 76,48 | Đạt | 112,09 |

Trên chín bố trí chung (16001–16009), scale 0,5 đạt 3/9 (33,3%) và scale 0,7 đạt 9/9 (100%). Đã đối chiếu tọa độ ban đầu của hộp và đích ở từng cặp. Seed 16010 chỉ chạy ở scale 0,7, nâng 131,06 mm và đạt tiêu chí. Tính cả lượt này, đợt 0,7 đạt 10/10 theo bộ chấm MuJoCo. Đợt 0,7 diễn ra sau đợt 0,5 nên người điều khiển đã có thêm kinh nghiệm. Với một lượt mỗi bố trí ở mỗi mức, chưa thể tách ảnh hưởng của luyện tập khỏi ảnh hưởng của scale.

### Kiểm chứng dữ liệu và replay bằng action

| Motion Scale | Validator đạt | Replay khớp bản gốc | Gắp–đặt thành công khi replay |
|---|---:|---:|---:|
| 0,5 | 9/9 | 9/9 | 3/9 |
| 0,7 | 10/10 | 10/10 | 10/10 |

Ở scale 0,5, MuJoCo phát lại 352.747 action và tái hiện đúng ba lần thành công cùng sáu lần thất bại. Hai lần nâng chưa đủ, hai lần chưa nhả và hai lần đặt ngoài đích. Mã lỗi và các mốc chấm đều khớp. Sai lệch tâm cuối và độ nâng tối đa đều bằng 0 mm. Sai số RMS của site là 0,00001165 mm, lớn nhất 0,00003712 mm. Một episode ghi lại lần gắp hỏng vẫn có thể hợp lệ và tái hiện chính xác.

#### Chi tiết 10 demo ở scale 0,7

Cả 10 episode đều qua openarm-dataset-validate 0.4.0. Sau khi khôi phục 260 giá trị trạng thái đầu của từng lượt, MuJoCo tính lại chuyển động từ 321.669 lệnh ctrl64 với bước 1 ms. Bản ghi có thêm một trạng thái cuối mỗi episode, tổng cộng 321.679 trạng thái và 3.232 ảnh RGB. Cả 10 lần replay đạt tiêu chí gắp–đặt, khớp thời điểm nâng, nhả và ổn định. Độ nâng tối đa trung bình là 103,41 mm. Sai lệch độ nâng và tâm hộp cuối so với bản gốc đều bằng 0 mm ở từng lượt.

Trên toàn bộ các bước, sai số RMS của site điều khiển tay phải so với FK từ góc khớp đã lưu là 0,00001095 mm, lớn nhất 0,00003512 mm. Các số này đo khả năng tái hiện trong cùng cấu hình MuJoCo. Chúng không đo độ chính xác webcam hay khả năng thực hiện trên robot thật.

#### Bàn giao dữ liệu LeRobot

Mỗi thư mục gốc có một episode mang ID 0. Dùng cặp trial_id và episode_id để tra ngược từ chỉ số LeRobot. Trong hệ world của MuJoCo, X của tâm hộp và tâm đích đều bằng 320 mm. Bảng ghi Y sau khi hộp nằm yên trên bàn, độ nâng tối đa của đáy hộp và số frame đã đọc lại.

| trial_id / episode_id | Y hộp (mm) | Y đích (mm) | Nâng (mm) | Gốc | Validator | Replay | LeRobot (index) | Frame | Lỗi |
|---|---:|---:|---:|---|---|---|---|---:|---|
| trial-s07-16001 / 0 | -145 | -290 | 93.51 | Đạt | Đạt | Đạt | Đọc đạt (0) | 311 | Không |
| trial-s07-16002 / 0 | -150 | -295 | 85.30 | Đạt | Đạt | Đạt | Đọc đạt (1) | 354 | Không |
| trial-s07-16003 / 0 | -155 | -300 | 90.46 | Đạt | Đạt | Đạt | Đọc đạt (2) | 343 | Không |
| trial-s07-16004 / 0 | -160 | -305 | 92.27 | Đạt | Đạt | Đạt | Đọc đạt (3) | 342 | Không |
| trial-s07-16005 / 0 | -165 | -310 | 113.51 | Đạt | Đạt | Đạt | Đọc đạt (4) | 323 | Không |
| trial-s07-16006 / 0 | -170 | -315 | 112.25 | Đạt | Đạt | Đạt | Đọc đạt (5) | 359 | Không |
| trial-s07-16007 / 0 | -175 | -320 | 101.14 | Đạt | Đạt | Đạt | Đọc đạt (6) | 312 | Không |
| trial-s07-16008 / 0 | -180 | -325 | 102.48 | Đạt | Đạt | Đạt | Đọc đạt (7) | 239 | Không |
| trial-s07-16009 / 0 | -145 | -295 | 112.09 | Đạt | Đạt | Đạt | Đọc đạt (8) | 362 | Không |
| trial-s07-16010 / 0 | -150 | -300 | 131.06 | Đạt | Đạt | Đạt | Đọc đạt (9) | 277 | Không |

Đợt chính đạt 10/10 lượt (100%) và đủ 10/10 demo bàn giao. LeRobot lưu 3.222 frame ở 10 FPS. Mỗi episode bỏ một ảnh cuối do thiếu action cùng bước. Đã đối chiếu từng frame với RGB MuJoCo, trạng thái, vận tốc, lệnh, thời gian mô phỏng và task gốc. Replay dùng action ở tần số vật lý của bản OpenArm gốc. Kết quả replay chưa chứng minh rằng dùng riêng action 10 Hz sẽ tái hiện được tiếp xúc.

### Phân tích sáu lượt hỏng ở scale 0,5

Day 17 chạy lại validator và replay bằng action cho sáu lượt hỏng và một lượt đạt đối chứng ở scale 0,7 (16006). Cả bảy lượt đều hợp lệ và tái hiện đúng nhãn, mốc chấm, qpos và qvel ở độ chính xác lưu trữ. Sai lệch độ nâng tối đa và vị trí cuối của hộp bằng 0 mm. Bộ chấm chạy mỗi 1 ms. Dấu vết bổ sung lấy mẫu mỗi 10 ms, tại mốc nhả và bước cuối. Thời gian dưới đây tính theo đồng hồ mô phỏng.

| Seed | Pha | Bằng chứng quan sát được |
|---|---|---|
| 16001 | Tiếp cận | Không chạm hộp trong 48.209 bước. Tâm kẹp thấp nhất sau chuẩn bị khoảng 370,7 mm, cao hơn tâm hộp khoảng 61 mm. |
| 16003 | Nâng | Hai má đã chạm hộp. Độ nâng tối đa 46,60 mm, thiếu 3,40 mm. Hình chiếu cuối nằm trong đích nhưng kẹp vẫn tiếp xúc. |
| 16005 | Nhả | Không có lệnh mở được áp sau khi nâng. Mẫu cuối là HOLD, grip = 0. Cả hai má còn chạm hộp. |
| 16006 | Đặt | Lúc nhả, tâm hộp lệch +26,36 mm theo Y và mép hộp đã vượt biên 2,6 mm. Sau khi ổn định, mép vượt 4,80 mm. |
| 16007 | Vận chuyển và nhả | Tại 38,845 s, tâm hộp còn lệch +82,55 mm theo Y. Mép hộp cuối cùng vượt biên 53,30 mm. |
| 16009 | Nhả rồi kẹp lại | Lệnh mở ở 37,206 s. Mẫu 37,210 s không còn tiếp xúc. Lệnh đóng ở 39,106 s, mẫu 39,210 s có tiếp xúc trở lại. Kết thúc với hai má chạm hộp. |

Nhãn NOT_RELEASED mô tả trạng thái chấm cuối. Tiếp xúc lại xóa mốc nhả, nên cùng nhãn này bao gồm cả 16005 và 16009. Tương tự, LIFT_INSUFFICIENT có thể bắt nguồn từ pha tiếp cận hoặc nâng.

**Chất lượng tín hiệu trên cùng chín bố trí.** Ở scale 0,5 có 2.447/11.022 mẫu không hợp lệ (22,20%). Ở scale 0,7 có 550/9.420 mẫu (5,84%). Đây là tỷ lệ trên số sự kiện HandCommand đã ghi, không phải tỷ lệ thời gian mất landmark. Mẫu có thể bị loại vì nhiều lý do, gồm cả chưa xác định được pinch. Không có ảnh tay gốc để xác nhận người điều khiển có chụm ngón sai hay không.

Cả 16 sự kiện IK_FAIL đều thuộc seed 16006 ở scale 0,5, từ 20,542 đến 21,262 s. Hộp đạt độ nâng yêu cầu ở 33,232 s. Khi nhả, tâm kẹp ở Y khoảng −330,4 mm nhưng tâm hộp ở −288,6 mm. Cùng seed ở scale 0,7, tâm hộp chỉ lệch +1,91 mm so với đích theo Y lúc nhả, dư biên cuối 25,77 mm. Chênh lệch giữa tâm kẹp và tâm hộp đáng theo dõi khi đặt. Chưa đủ dữ liệu để kết luận hộp trượt hay IK gây lỗi. Không có thao tác tiến/lùi bằng bàn phím trong hai đợt này.

### Kiểm tra điều khiển tiến và lùi

Trong 10 lượt đầu ở scale 0,7, X đích luôn bằng 320 mm. Day 17 chỉ thử điều chỉnh X bằng bàn phím trong mô phỏng, không thu thêm demo. Phép thử giả lập trên MuJoCo cho thấy sau khi mở kẹp lại, giữ nguyên lệnh khớp trong 0,5 s cho sai lệch Z khoảng 18,2 mm. Khi cập nhật IK ở 20 Hz trong 0,75 s, đích (320, −242, 424) mm cho tâm kẹp (319,92, −242,16, 424,46) mm. Hai khoảng quan sát khác nhau. Kết quả này kiểm tra vòng điều khiển trong mô phỏng, chưa đánh giá thao tác người dùng với bàn phím.

## 8. Kết luận và giới hạn

Webcam RGB và mặt phẳng điều khiển YZ đã cho phép thu đủ 10 demo gắp–đặt thành công ở scale 0,7 trong MuJoCo. Kết quả giới hạn ở một người điều khiển, cùng vật và các bố trí có X cố định. Sáu lượt hỏng ở scale 0,5 cho thấy cần kiểm tra tiếp xúc và độ nâng trong suốt quỹ đạo trước khi đánh giá vị trí cuối. Chưa đánh giá hiệu quả điều khiển bằng bàn phím với người dùng, mô hình học bắt chước hoặc robot thật. [Quy ước kỹ thuật](CONTRACT.md) quy định cách ghi nhận các lượt thử chính thức.

## Phụ lục A. Môi trường và cách tái hiện

Môi trường thử nghiệm gồm MuJoCo 4.2.0, openarm-mujoco 3.1.0, Ubuntu 24.04.5 x86_64, Intel Core i5-1240P, Python 3.12.3, FFmpeg 6.1.1, NumPy 2.2.6, PyArrow 21.0.0, LeRobot 0.7.1, PyTorch 2.9.1+cpu, torchvision 0.24.1+cpu, TorchCodec 0.9.1 và datasets 5.0.1. PyArrow được nâng từ 20 lên 21 để đáp ứng nhóm phụ thuộc `lerobot[dataset]`. Tham khảo [cách thiết lập](../../README.md) và [tệp phụ thuộc CPU](../../tools/openarm/requirements-day01.txt).

Từ thư mục gốc của repo, chạy các lệnh sau với môi trường đã cài đặt. Nếu chưa có dữ liệu, bỏ `--offline` ở lần đọc đầu tiên để tải các tệp cần thiết. Bộ đọc giả định một lượt nằm trọn trong một tệp Parquet và giới hạn tải 32 MB mỗi tệp dữ liệu.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python -m pip check
.venv/bin/python tools/openarm/preflight.py --lerobot-cpu
.venv/bin/python tools/openarm/day01.py --episode 0 --offline
OMP_NUM_THREADS=2 .venv/bin/python tools/openarm/check_episode.py
.venv/bin/python tools/openarm/analyze_episode.py
.venv/bin/python tools/openarm/visualize_episode.py
```

| Kiểm tra | Kết quả quan sát |
|---|---|
| [Môi trường](../../tools/openarm/preflight.py) | Không phát hiện xung đột. Nạp được bộ đọc và giải mã, phép tính CPU đạt. |
| [Đọc Parquet](../../tools/openarm/day01.py) | 263 hàng, ảnh PNG tại frame 0, 131 và 262. |
| [Đối chiếu SDK](../../tools/openarm/check_episode.py) | 263 cặp vector khớp chính xác. Sai lệch thời gian tối đa 0,445 µs. |
| [Phân tích](../../tools/openarm/analyze_episode.py) | [episode-0-stats.csv](../../results/day01/episode-0-stats.csv) có 16 kênh. Tám hàng tay phải khớp Bảng 3. |
| [Trực quan hóa](../../tools/openarm/visualize_episode.py) | `episode-0.html` chứa 263 ảnh và tám kênh tay phải. |

Kiểm tra lần đầu từ thư mục trống đã tải thành công khoảng 17 MiB. Sau một lần tải video bị treo, công cụ được bổ sung giới hạn thời gian kết nối và tải. Trong lần kiểm tra tiếp theo, video, bảng dữ liệu chuyển động, ba ảnh và log trùng với bản lưu. Bộ dữ liệu trên nhánh `main` có thể thay đổi theo thời gian.

Lần chạy ngoại tuyến trong thư mục tạm chỉ dùng bản sao metadata, Parquet, video và `tree.json` làm đầu vào. Ba ảnh PNG, CSV và HTML tạo lại trùng từng byte với các tệp đã lưu trong `results/day01/`. Phép kiểm tra này dùng lại môi trường Python hiện có. Chưa thử cài lại từ đầu trên máy khác.


### Tái hiện phép ánh xạ và hình 3D

Dùng môi trường CPU hiện có với NumPy 2.2.6 và Matplotlib 3.10.8. Chạy từ gốc repo.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/retargeting.py
.venv/bin/python -m unittest discover -s tests -v
MPLCONFIGDIR=results/matplotlib .venv/bin/python tools/openarm/plot_retargeting.py
```

### Tái hiện điều khiển và đọc lại bản ghi

Các lệnh dưới đây sử dụng môi trường đã cài đặt theo [README](../../README.md). Lệnh cuối cần bản ghi cục bộ. Nếu chưa có tệp, chạy lệnh tạo bản ghi bên dưới trước khi đọc.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python tools/openarm/view_pedestal.py --check-waypoints
.venv/bin/python tools/openarm/view_pedestal.py --check-pick
.venv/bin/python tools/openarm/view_pedestal.py --check-stream
.venv/bin/python tools/openarm/view_pedestal.py --check-mimic
.venv/bin/python tools/openarm/view_pedestal.py --inspect-mimic
```

Lệnh sau **ghi đè** bản thử `results/day10/synthetic.npy`. Thời gian xử lý phụ thuộc tải máy, vì vậy các phân vị có thể thay đổi giữa các lượt.

```bash
cd ~/Projects/VLA-MimicOpenArm
MUJOCO_GL=egl .venv/bin/python tools/openarm/view_pedestal.py --record-mimic
```

Để tính lại các chỉ số ở mục 6 trên bản ghi đang có, chạy đoạn sau mà không cần tạo lượt mới.

```bash
cd ~/Projects/VLA-MimicOpenArm
.venv/bin/python - <<'PYTHON'
import numpy as np
a = np.load("results/day10/synthetic.npy", allow_pickle=False)
gap = a["action"][:, 7] - a["qpos"][:, 7]
delay = 1000 * (a["t_rgb"] - a["t_obs"])
print("Grip RMS, max (rad)", np.sqrt(np.mean(gap**2)), np.abs(gap).max())
print("Observation to RGB (ms)", np.percentile(delay, [0, 50, 95, 100]))
print("Over 1/30 s", np.count_nonzero(delay > 1000/30), len(a))
print("Observation interval (ms)", np.percentile(1000*np.diff(a["t_obs"]), [0, 100]))
PYTHON
```
