# Quy trình phần có con người tham gia (công ty Z)

> **Tài liệu lịch sử (ghi chú 15/12/2026, cập nhật 19/12/2026):** đây là quy trình viết từ giai đoạn đầu và **không phản ánh đúng thực tế đã làm**. "Công ty Z" là tên cũ của HAFC. "Ẩn danh" ở dưới thực chất là **mã hóa bằng bút danh** (P1, P2…), không phải ẩn danh. Phần Claude sinh câu trả lời và chấm có gửi mã đã truy hồi ra ngoài (trong phạm vi và hạn 31/12/2026 của giấy cho phép dùng mã), không "chạy cục bộ" như thiết kế gốc. **Cập nhật 19/12/2026:** khảo sát hiện trạng và pilot tại HAFC nay **đã thực hiện** — khảo sát bằng phiếu tự điền (3 người S1–S3, không phải phỏng vấn 20 phút như tệp này mô tả, xác nhận HAFC 17/12/2026, xem `docs/doanh-nghiep/khao-sat-hien-trang.md`); pilot thăm dò 16–17/12/2026 (24 lượt, biên bản hiệu quả ký 17/12/2026, xem `docs/hafc/_chay-that/`). Quy trình phỏng vấn 20 phút/người ở mục 1 dưới đây vẫn chỉ là **mẫu gốc không dùng**, không phải quy trình đã chạy — lý do đổi sang phiếu tự điền là đến giữa tháng 12 nhóm không còn đủ thời gian xếp lịch phỏng vấn trực tiếp với đủ cả 3 người (lịch HAFC bận, hạn nộp 19/12/2026), không phải vì bỏ quên bước này. Số liệu và kết quả lấy ở báo cáo cuối và `ERRATA.md`, không lấy ở đây.

Ba hoạt động: (1) khảo sát hiện trạng, (2) chấm câu trả lời, (3) user study cho RQ3.
Mọi dữ liệu cá nhân được ẩn danh (P1, P2, …); không ghi tên vào file kết quả.

---

## 1. Phỏng vấn khảo sát hiện trạng (20 phút/người, 3–5 dev)

Mục tiêu: mô tả cách dev công ty Z đang tìm hiểu mã, làm mốc so sánh cho RQ3.

1. Vai trò, số năm kinh nghiệm, thời gian làm với repo HAFT-Trucking?
2. Lần gần nhất bạn phải tìm hiểu một phần mã mình chưa quen: đó là việc gì, bạn làm những bước nào?
3. Bạn dùng công cụ gì (IDE "Go to definition"/"Find usages", grep, đọc docs, hỏi đồng nghiệp, ChatGPT/Copilot…)?
4. Ước lượng thời gian cho: (a) tìm nơi xử lý một chức năng; (b) hiểu luồng từ API xuống DB;
   (c) đánh giá ảnh hưởng khi sửa một hàm dùng chung.
5. Khó khăn lớn nhất? Lỗi nào từng xảy ra do hiểu sai mã/không thấy hết chỗ bị ảnh hưởng?
6. Chính sách công ty về đưa mã lên dịch vụ AI bên ngoài?
7. Nếu có công cụ hỏi–đáp về mã chạy cục bộ, bạn muốn nó trả lời loại câu hỏi nào? Điều kiện để bạn tin câu trả lời?

Ghi chép theo mẫu: `Px | vai trò | kinh nghiệm | công cụ | thời gian (a/b/c) | khó khăn | mong muốn`.

---

## 2. Hướng dẫn chấm câu trả lời (2 người chấm độc lập)

Điều phối viên chạy `python run.py sheet` khi đã xác minh đủ 400 câu trả lời.
Gửi riêng `results/grader_1.csv` cho người chấm 1 và `results/grader_2.csv` cho người chấm 2.
Hai tệp dùng mã dòng ngẫu nhiên và thứ tự xáo riêng. Điều phối viên giữ riêng `grading_key.json`.
Mỗi người chỉ sửa cột `score` và `note` trong tệp của mình rồi gửi lại riêng cho điều phối viên.

| Điểm | Tiêu chí |
|---|---|
| **2** | Đúng các ý chính của đáp án tham chiếu **và** nêu đúng tên hàm/lớp chính; không có khẳng định sai quan trọng |
| **1** | Đúng một phần: thiếu ý quan trọng, hoặc nêu được hàm nhưng giải thích sai một chi tiết phụ |
| **0** | Sai, bịa hàm không tồn tại, hoặc trả lời "không đủ ngữ cảnh" |

Quy tắc: chấm từng dòng độc lập, không bàn với người kia trước khi xong; được mở mã nguồn để kiểm tra;
ghi lý do ngắn ở cột `note` khi cho 0 hoặc 1. Không xóa dòng, sửa mã dòng hay đổi mã câu hỏi.

Điều phối viên đặt hai tệp đã nhận lại dưới đúng tên trong `results/` và chạy
`python run.py kappa --final`. Lệnh ghép theo mã dòng, kiểm tra đầy đủ hai điểm trên
toàn bộ lưới, và xuất `grading_report.json` schema 2. Dùng `python run.py kappa` để
xem coverage khi còn điểm trống hoặc còn thiếu một tệp. Chế độ này cũng đọc
`grading_sheet.csv` kiểu cũ nếu thư mục chỉ chứa bộ bảng cũ. Báo cáo ghi tỷ lệ
đồng thuận chính xác, bảng chéo 3×3 và Cohen’s Kappa trọng số tuyến tính.
Nếu Kappa dưới 0,6, giữ bản điểm ban đầu, rà soát rubric và chấm lại 20% theo protocol.
Nếu Kappa không xác định, báo cáo ghi nguyên nhân. Trạng thái `final` trong JSON
chỉ xác nhận đủ dữ liệu chấm, còn kết luận nghiên cứu vẫn chờ công ty duyệt gold.

---

## 3. User study RQ3 (≥ 6 dev, ~60 phút/người)

**Câu hỏi**: Công cụ (B3, trả lời bằng Claude; thiết kế gốc dùng qwen2.5-coder chạy cục bộ, nay đã đổi) có giúp dev hoàn thành việc tìm hiểu mã nhanh hơn và đúng hơn không?

**Thiết kế trong-đối-tượng, cân bằng thứ tự**: mỗi người làm 4 nhiệm vụ, 2 có công cụ, 2 không
(chỉ IDE + grep). Hai nhóm A/B đảo vai trò để mỗi nhiệm vụ được làm ở cả hai điều kiện.

| Nhiệm vụ | Loại | Nội dung (repo HAFT-Trucking) | Đáp án dùng để chấm |
|---|---|---|---|
| N1 | locate | Tìm nơi tính độ trễ retry khi gửi email thất bại và công thức | `email_backoff_seconds` (30·2^(n−1), trần 3600 s, ±20%) |
| N2 | behavior | Điều gì xảy ra khi refresh token cũ bị dùng lại? | Thu hồi cả họ phiên, audit `auth.refresh.reuse`, lỗi 401 `AUTH_REFRESH_REUSED` |
| N3 | trace | Liệt kê chuỗi hàm khi nhà cung cấp GPS trả 429 cho tới lúc các request sau bị trì hoãn | `_request_result` → `_apply_rate_limit_cooldown` → `apply_provider_cooldown` → `ProviderGate._reserve_request` |
| N4 | impact | Nếu `build_daily_windows` đổi sang múi giờ UTC, liệt kê các hàm bị ảnh hưởng | 13 hàm gọi (xem I02 trong `data/questions.json`) |

| Người | N1 | N2 | N3 | N4 |
|---|---|---|---|---|
| Nhóm A (P1,P3,P5…) | Công cụ | Không | Công cụ | Không |
| Nhóm B (P2,P4,P6…) | Không | Công cụ | Không | Công cụ |

Nếu dev đã từng sửa đúng phần mã của nhiệm vụ, ghi lại để phân tích riêng.

**Quy trình mỗi buổi**: 5' giới thiệu + đồng ý tham gia → 5' làm quen công cụ trên một câu ví dụ khác →
4 nhiệm vụ, tối đa 10' mỗi nhiệm vụ (bấm giờ; hết giờ ghi "không hoàn thành") → phiếu SUS (10 câu) →
3' phỏng vấn mở (tin tưởng? câu trả lời sai nào gây hại?).

**Đo**: thời gian hoàn thành; độ đúng (0/1/2 theo đáp án); với N4 thêm precision/recall của danh sách hàm;
điểm SUS; số lần dev phải kiểm tra lại mã vì nghi ngờ câu trả lời.

**Phân tích**: so sánh có/không công cụ theo từng nhiệm vụ (Wilcoxon cho thời gian, đếm đúng/sai);
báo cáo cỡ mẫu nhỏ là mối đe dọa đến tính hợp lệ; trích dẫn ý kiến định tính.

Mẫu ghi dữ liệu (`results/user_study.csv`):
`participant,group,task,condition,seconds,completed,score,n4_precision,n4_recall,notes`.
Cột `condition` chỉ nhận hai giá trị chính xác `tool` hoặc `no_tool` (script phân tích gộp
nhóm theo chuỗi này). Sau khi có dữ liệu: chạy `python run.py userstudy`
(ghi `results/user_study_report.json`).
