# Research Blueprint — Đề xuất nghiên cứu tiếp theo

Nhóm 5TT, IT5440 2026.1. Theo mục 9 và 11 của thông báo hoàn thiện tiểu luận hướng TT.

## 1. Kết quả nghiên cứu và sản phẩm có thể kế thừa

- Công cụ truy hồi B3 (vector seeding + 2-hop graph proximity trên call graph) chạy được, không
  huấn luyện thêm, tích hợp với Graphify.
- Bộ 80 câu hỏi hỏi–đáp mã nguồn (locate/behavior/trace/impact) trên một repo doanh nghiệp thật,
  kèm đáp án vàng ở mức hàm/lớp và rubric chấm 0/1/2.
- Kết quả vững nhất: đơn vị bằng chứng hàm/lớp cải thiện symbol recall rõ rệt so với chunk 40
  dòng (+0,140 đến +0,195, có ý nghĩa thống kê, lặp lại trên 2 mô hình embedding).
- Khung thực nghiệm có đối chứng (B0–B3), công cụ kiểm tra tính nhất quán dữ liệu
  (`linkcheck.py`, `reproduce.py`, `check_consistency.py`) tái dùng được cho đề tài khác.

## 2. Hạn chế khoa học và kỹ thuật còn tồn tại

- RQ2 (giá trị gia tăng của đồ thị gọi hàm) **chưa được xác lập**: kết quả không vững qua các
  phép phân tích khác nhau (theo câu hỏi vs. theo cụm, qwen3 vs. mxbai, tầng truy hồi vs. tầng
  câu trả lời).
- Đồ thị gọi hàm là đồ thị tĩnh, vô hướng — không bắt được lời gọi động (dependency injection,
  callback, hook); không phải đồ thị tác động thay đổi thật sự.
- Nghiên cứu người dùng (RQ3) chỉ có n=6 (thăm dò), điều kiện gắn theo nhiệm vụ (nhiễu với độ
  khó), và hai người tham gia trùng với người chấm mù.
- 11 dòng câu trả lời bị gán nhầm câu hỏi ở lượt chính (đã sửa ở lượt sinh lại, nhưng ba yếu tố
  đổi cùng lúc nên không tách được hiệu ứng riêng của việc sửa lỗi).
- Khảo sát hiện trạng chỉ có n=3 (tự điền, không phải phỏng vấn bán cấu trúc như thiết kế gốc).

## 3. Câu hỏi nghiên cứu và đóng góp mới dự kiến

- RQ2': đồ thị gọi hàm có giúp cải thiện độ đúng câu trả lời khi dùng mô hình embedding
  chuyên biệt cho mã nguồn (code-specialized embedding) thay vì embedding tổng quát?
- RQ4 (mới): biến thể ưu tiên lời gọi (call-priority variant) cho câu hỏi loại impact có cải
  thiện recall mà không tăng dương tính giả, khi kiểm trên bộ câu hỏi độc lập?
- RQ5 (mới): phương pháp có khái quát hóa sang một repo doanh nghiệp khác (ngôn ngữ/kiến trúc
  khác) hay không?

## 4. Phương án hoàn thiện công cụ và mở rộng triển khai tại doanh nghiệp

- Thêm giao diện IDE hoặc web thay vì chỉ dòng lệnh (`ask.py`); cập nhật chỉ mục tăng dần khi mã
  thay đổi (hiện phải dựng lại toàn bộ đồ thị).
- Hướng dẫn cài đặt dành riêng cho người dùng cuối tại HAFC (hiện `INSTALL.md`/`USAGE.md` hướng
  tới người chạy thực nghiệm).
- Dùng thử kéo dài (≥1 tuần) trên công việc thật tại HAFC, theo quy trình TO-BE đã có
  (`Industrial_Evaluation/TO-BE/`), thay vì chỉ pilot thăm dò ngắn ngày.

## 5. Thực nghiệm, phương pháp đối chứng và dữ liệu cần bổ sung

- Bộ câu hỏi độc lập với bộ dùng để phát triển (tránh rò rỉ qua việc sửa bộ câu hỏi sau khi xem
  kết quả pilot — đã ghi nhận là giới hạn ở Threats to Validity).
- Chạy lại nghiên cứu người dùng (RQ3) trên cùng mô hình embedding với RQ1/RQ2 (hiện RQ3 dùng
  mxbai, RQ1/RQ2 dùng qwen3), với thiết kế cân bằng đầy đủ (mỗi người làm cả hai điều kiện trên
  cùng nhiệm vụ, có điểm SUS).
- Mở rộng khảo sát hiện trạng thành phỏng vấn bán cấu trúc với mẫu lớn hơn (n≥5).
- Nhật ký đầy đủ theo phiên cho buổi đo RQ3 (ngày, thứ tự nhiệm vụ, ghi chú thời gian) — hiện
  còn thiếu.

## 6. Hội nghị hoặc tạp chí dự kiến và lý do lựa chọn

- **Trước mắt:** chuẩn bị bản thảo arXiv-ready (`Paper/LaTeX/main.tex`) để nhận phản hồi sớm,
  dán nhãn "kết quả hỗn hợp, nghiên cứu trường hợp công nghiệp" đúng với mức độ bằng chứng.
  Chưa gửi arXiv/hội nghị/tạp chí trước khi giảng viên rà soát (theo mục 2 của thông báo TT).
- **Dài hạn:** hội nghị kỹ nghệ phần mềm có track công nghiệp/thực chứng (ví dụ ICSE-SEIP,
  ESEC/FSE Industry Track) phù hợp hơn tạp chí Q1/Q2 lý thuyết thuần, vì đóng góp chính là thiết
  kế đối chứng công nghiệp và báo cáo trung thực kết quả hỗn hợp, không phải một kỹ thuật mới
  hoàn toàn.

## 7. Thành viên đăng ký tiếp tục, nhiệm vụ và tiến độ thực hiện

_Để trống, điền khi thành viên chủ động đăng ký với nhóm trưởng (theo mục 9 của thông báo TT):_

| Thành viên | Nội dung chuyên môn muốn đảm nhận | Thời gian dự kiến |
|---|---|---|
| | | |
