# Phiếu khảo sát hiện trạng — lập trình viên HAFC (việc P0-2a)

> **Cập nhật 18/12/2026: ĐÃ THỰC HIỆN, dùng phương án B (tự điền) thay vì
> phỏng vấn trực tiếp.** 3 người (S1, S2, S3) tự điền phiếu giấy
> `khao-sat-hien-trang-tu-dien.md`/`.docx` ngày 14–15/12/2026; đại diện kỹ
> thuật HAFC (Nguyễn Văn Tuấn) xác nhận đã nhận đủ phiếu ngày 17/12/2026. Bản
> quét: `report/Paper/17-12-2026/phieu-khao-sat-hien-trang-3-nguoi.pdf`.
> Mục B dưới đây vẫn là biểu mẫu phỏng vấn gốc (không dùng); câu trả lời thật
> ở `khao-sat-hien-trang-tu-dien.md` mục "Kết quả đã thu thập". Mục D bên
> dưới đã điền tổng hợp từ 3 phiếu đó.
>
> **Lý do đổi sang phiếu tự điền:** đến giữa tháng 12 nhóm không còn đủ thời
> gian để xếp lịch phỏng vấn trực tiếp với đủ cả 3 người (lịch HAFC bận, hạn
> nộp 19/12/2026), nên dùng phương án B dự phòng (phiếu tự điền, ~8–10
> phút/người, không cần người phỏng vấn ngồi cùng) thay cho phỏng vấn trực
> tiếp 20–25 phút/người như thiết kế ban đầu.
>
> **Trạng thái mẫu gốc (lịch sử, trước 14/12/2026): CHƯA THỰC HIỆN.**
> Tài liệu này chỉ là biểu mẫu. Mọi ô kết quả để trống cho tới khi phỏng vấn
> thật diễn ra. **Không** điền câu trả lời giả định, không dùng AI sinh câu
> trả lời thay người được phỏng vấn. Khi chưa có biên bản, báo cáo ghi §3 là
> "chưa thu thập".

- Đối tượng: 3–5 lập trình viên/kỹ sư đang làm với repo HAFT-Trucking.
- Hình thức: phỏng vấn bán cấu trúc 20–25 phút/người, trực tiếp hoặc trực tuyến;
  một người hỏi, một người ghi chép.
- Câu hỏi lõi: 5 câu gợi ý của giảng viên (bản đánh giá 07/12, Kịch bản 2),
  bổ sung từ `docs/human-protocols.md` §1.
- Mã hóa (bút danh): chỉ ghi mã **S1, S2, …** (S = survey; khác mã P1–P6 của user study
  30/11). Bảng nối mã ↔ tên do điều phối viên giữ riêng, không đưa vào repo.
- Nếu một người vừa được khảo sát vừa tham gia pilot, ghi cả hai mã ở bảng nối
  riêng để phân tích, **không** ghi tên vào tệp kết quả.

---

## A. Lời đồng ý tham gia (đọc trước khi hỏi)

> "Nhóm học viên đề tài 5TT (IT5440, ĐHBK Hà Nội) muốn tìm hiểu cách anh/chị
> hiện đang đọc và tìm hiểu mã nguồn HAFT-Trucking. Câu trả lời được ghi theo mã (bút danh, không ghi tên), chỉ dùng cho báo cáo học thuật trong phạm vi HAFC cho phép. Anh/chị có
> thể bỏ qua bất kỳ câu nào hoặc dừng bất cứ lúc nào. Không ghi âm nếu anh/chị
> không đồng ý."

| Mã | Đồng ý tham gia | Đồng ý ghi âm | Ngày/giờ | Người phỏng vấn | Người ghi |
|---|---|---|---|---|---|
| S1 | ☐ Có ☐ Không | ☐ Có ☐ Không | ___ | ___ | ___ |
| S2 | ☐ Có ☐ Không | ☐ Có ☐ Không | ___ | ___ | ___ |
| S3 | ☐ Có ☐ Không | ☐ Có ☐ Không | ___ | ___ | ___ |
| S4 | ☐ Có ☐ Không | ☐ Có ☐ Không | ___ | ___ | ___ |
| S5 | ☐ Có ☐ Không | ☐ Có ☐ Không | ___ | ___ | ___ |

---

## B. Phiếu phỏng vấn (mỗi người một phiếu)

**Mã người tham gia:** S__  **Ngày:** ___  **Thời lượng thực tế:** ___ phút

### B1. Hồ sơ (câu gợi ý 1 của giảng viên)

| Mục | Trả lời |
|---|---|
| Vai trò (backend / frontend / fullstack / QA / trưởng nhóm / khác) | |
| Số năm kinh nghiệm lập trình | ☐ <1 ☐ 1–3 ☐ 3–5 ☐ >5 |
| Thời gian làm với HAFT-Trucking | ☐ <3 tháng ☐ 3–12 tháng ☐ >1 năm |
| Đã từng dùng trợ lý AI cho mã (Copilot, ChatGPT, Claude…)? | ☐ Không ☐ Thỉnh thoảng ☐ Hằng ngày |

**Mức quen mô-đun** (1 = chưa đọc bao giờ, 3 = đã đọc, 5 = đã viết/sửa nhiều):

| Mô-đun | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `auth` / `iam` / `roles` (đăng nhập, phân quyền) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `eupfin` (tích hợp nhà cung cấp GPS, backfill) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `operations` (worker, ProviderGate, điều phối) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `mail` (outbox email) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `dashboard` / `live` / `map_api` | ☐ | ☐ | ☐ | ☐ | ☐ |
| `api` (middleware, errors, dependencies) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `web/` (frontend TypeScript) | ☐ | ☐ | ☐ | ☐ | ☐ |

### B2. Lần gần nhất đọc mã chưa quen (câu gợi ý 2)

> "Kể lại lần gần nhất anh/chị phải tìm hiểu một phần mã chưa quen."

| Mục | Trả lời |
|---|---|
| Nhiệm vụ là gì (sửa lỗi / thêm tính năng / review / hỗ trợ vận hành / khác)? | |
| Khi nào (ước lượng)? | |
| Các bước đã làm (theo thứ tự) | |
| Công cụ đã dùng: ☐ Go to definition ☐ Find usages ☐ grep/tìm toàn repo ☐ đọc docs ☐ git log/blame ☐ debug/chạy thử ☐ hỏi đồng nghiệp ☐ trợ lý AI: ___ ☐ khác: ___ | |
| Mất bao lâu đến khi "hiểu đủ để làm"? | ___ phút |
| Phải hỏi ai? Mấy lần? | |

**Ước lượng thời gian điển hình** (để làm mốc AS-IS):

| Loại việc | Thời gian thường mất | Ghi chú |
|---|---|---|
| (a) Locate — tìm nơi xử lý một chức năng | ___ phút | |
| (b) Behavior — hiểu hàm làm gì trong một tình huống | ___ phút | |
| (c) Trace — lần luồng từ API xuống DB/nhà cung cấp | ___ phút | |
| (d) Impact — liệt kê nơi bị ảnh hưởng khi sửa hàm dùng chung | ___ phút | |

### B3. Lỗi và bỏ sót thường gặp (câu gợi ý 3)

| Mục | Trả lời |
|---|---|
| Loại lỗi/bỏ sót hay gặp khi truy vết luồng | |
| Loại lỗi/bỏ sót hay gặp khi đánh giá ảnh hưởng thay đổi | |
| Một ví dụ cụ thể (không cần nêu mã bí mật) | |
| Thường phát hiện ở đâu: ☐ tự thấy ☐ review ☐ test ☐ staging ☐ production | |

### B4. Chính sách dùng mô hình/dịch vụ AI (câu gợi ý 4)

| Mục | Trả lời |
|---|---|
| HAFC có quy định bằng văn bản về đưa mã lên dịch vụ AI bên ngoài? ☐ Có ☐ Không ☐ Không rõ | |
| Dịch vụ được phép: ☐ không dịch vụ nào ☐ chỉ mô hình chạy cục bộ ☐ dịch vụ có hợp đồng/doanh nghiệp: ___ ☐ khác: ___ | |
| Ai có quyền cho phép (vai trò)? | |
| Điều kiện để chấp nhận đầu ra AI vào công việc (review, test, ghi nguồn…) | |

### B5. Cần thấy gì để tin câu trả lời (câu gợi ý 5)

| Yêu cầu bằng chứng | Bắt buộc | Nên có | Không cần |
|---|---|---|---|
| Đường dẫn tệp + số dòng | ☐ | ☐ | ☐ |
| Đoạn mã nguyên văn được trích | ☐ | ☐ | ☐ |
| Tên hàm/lớp và chuỗi gọi (ai gọi ai) | ☐ | ☐ | ☐ |
| Công cụ nói rõ phần **thiếu/chưa chắc** | ☐ | ☐ | ☐ |
| Commit/phiên bản mã mà câu trả lời dựa vào | ☐ | ☐ | ☐ |
| Mở thẳng được vị trí trong IDE | ☐ | ☐ | ☐ |

Ý kiến thêm: ___

### B6. Nhu cầu (câu mở)

- Loại câu hỏi muốn công cụ trả lời nhất: ☐ locate ☐ behavior ☐ trace ☐ impact ☐ khác: ___
- Một câu hỏi thật gần đây mà anh/chị muốn hỏi công cụ (dùng cho bộ câu hỏi xác
  nhận độc lập P1-1, tách khỏi 80 câu): ___

---

## C. Bảng nhiệm vụ điển hình (tổng hợp từ B2, B3, B6)

| # | Nhiệm vụ thực (mô tả ngắn) | Loại (L/H/T/I) | Mô-đun | Tần suất (☐ tuần ☐ tháng ☐ hiếm) | Thời gian AS-IS | Nguồn (mã S) |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

---

## D. Biên bản tổng hợp khảo sát (điền SAU khi phỏng vấn)

**Ngày lập:** 17/12/2026 (S1, S3) và 16/12/2026 (S2) ghi trên phiếu; đại diện
kỹ thuật HAFC xác nhận nhận đủ 3 phiếu ngày 17/12/2026.
**Người lập:** Nguyễn Xuân Hoàng (nhóm 5TT).
**Người rà soát (nhóm):** chưa ghi tên cụ thể — xem commit log nhóm 5TT.
**Số người đã phỏng vấn:** 3 / dự kiến 3–5.
**Hình thức:** tự điền phiếu giấy (`khao-sat-hien-trang-tu-dien.md`/`.docx`,
phương án B dự phòng ở `phuong-an-rq3.md`), không phải phỏng vấn trực tiếp
theo mẫu B ở mục B phía trên của tệp này.
**Tệp ghi chép gốc lưu tại:** `report/Paper/17-12-2026/phieu-khao-sat-hien-trang-3-nguoi.pdf`
(12 trang, bản quét có chữ ký và dấu HAFC); câu trả lời chép lại nguyên văn ở
`khao-sat-hien-trang-tu-dien.md` mục "Kết quả đã thu thập".

### D1. Hồ sơ người tham gia

| Mã | Vai trò | Kinh nghiệm | Thời gian với repo | Mô-đun quen nhất (≥4) | Dùng AI |
|---|---|---|---|---|---|
| S1 | QA | 1–3 năm | >1 năm | eupfin, operations, dashboard (=4) | Hằng ngày |
| S2 | Trưởng nhóm | >5 năm | >1 năm | cả 7 mô-đun (=5) | Hằng ngày |
| S3 | Fullstack | <1 năm | <3 tháng | web (=4) | Thường xuyên |

> Không ghi "đã từng chấm mù/tham gia buổi đo 30/11" vì mẫu tự điền
> (`khao-sat-hien-trang-tu-dien.md`) không có câu này; chỉ phiếu
> `docs/hafc/phieu-khao-sat-as-is.docx` (chưa dùng) có câu đó.

### D2. Mốc thời gian AS-IS (khoảng đã chọn, theo câu trả lời)

> Phiếu tự điền chỉ cho chọn **khoảng** (ví dụ "<5p", "15–30p"), không hỏi số
> phút chính xác, nên không tính được trung vị bằng phút như bảng mẫu gốc.
> Ghi lại nguyên khoảng mỗi người chọn.

| Loại việc | S1 | S2 | S3 | Số người trả lời |
|---|---|---|---|---|
| Locate | <5p | <5p | 15–30p | 3 |
| Behavior | 15–30p | 5–15p | 30–60p | 3 |
| Trace | >60p | 5–15p | 30–60p | 3 |
| Impact | 30–60p | >60p | >60p | 3 |

> Đây là **ước lượng tự khai**, không phải số đo; chỉ dùng làm bối cảnh, không
> so sánh thống kê với số đo pilot.

### D3. Phát hiện chính

| Chủ đề | Phát hiện (ghi kèm mã S nguồn) | Số người nêu |
|---|---|---|
| Công cụ đang dùng | Cả 3 người đều dùng "hỏi đồng nghiệp" ở mức cao (S1=5, S2=2, S3=5) và trợ lý AI ở mức trung bình-cao (S1=3, S2=5, S3=4) khi gặp mã chưa quen | 3 |
| Khó khăn lớn nhất | Người càng ít kinh nghiệm với repo (S3, <3 tháng) báo khó khăn cao nhất (4/5), mất 45 phút và phải hỏi 3 lần; người lâu năm (S1, S2, >1 năm) chỉ mất 10–15 phút, hỏi 1 lần, khó khăn 2–3/5 | 3 |
| Lỗi/bỏ sót điển hình | S3 báo "bỏ sót đánh giá ảnh hưởng" thường gặp nhất (5/5); S1 và S2 báo "dùng nhầm phiên bản/chỗ xử lý tương tự" và "hiểu sai hành vi" ở mức trung bình (3–4/5); phát hiện lỗi chủ yếu ở review/test/production, không phải tự thấy trước | 3 |
| Chính sách AI của HAFC | Cả 3 đều ghi HAFC **không có quy định bằng văn bản**; "dịch vụ được phép" đều ghi tay ở ô Khác (S1 "miễn có hiệu quả", S2 "tất cả", S3 "không rõ") — không ai tick các ô có sẵn (không dịch vụ nào / chỉ mô hình cục bộ / dịch vụ có hợp đồng); cả 3 đều ghi "Tổng giám đốc" là người có quyền cho phép | 3 |
| Bằng chứng cần để tin | Cả 3 đều cho điểm cao nhất (5/5) cho "mở thẳng được vị trí trong IDE" và "công cụ nói rõ phần thiếu/chưa chắc"; điểm cho "đường dẫn tệp + số dòng" và "commit/phiên bản" khác nhau nhiều theo kinh nghiệm (S1, S2 thấp 1–2; S3 cao 4–5) | 3 |

### D4. Hệ quả cho thiết kế áp dụng (gắn vào `quy-trinh-ap-dung-as-is-to-be.md`)

> **Cập nhật 18/12/2026:** đã điền, đối chiếu với mục 1 (AS-IS) của
> `quy-trinh-ap-dung-as-is-to-be.md`, nơi các dòng tương ứng đã đổi nhãn
> **[GĐ] → [KS]**. Đây là diễn giải của nhóm từ số liệu D3, không phải kết
> luận của HAFC.

| Phát hiện | Điều chỉnh quy trình TO-BE / công cụ |
|---|---|
| Công cụ đang dùng: "hỏi đồng nghiệp" và trợ lý AI đều ở mức cao, nhưng công cụ grep/IDE dùng rất khác nhau theo người (S2 ít dùng nhất dù lâu năm nhất) | Khâu 3 (Hỏi + nhận bằng chứng) của TO-BE không nên giả định dev đã tự tra cứu bằng IDE/grep trước; công cụ cần hữu ích kể cả cho người quen "hỏi đồng nghiệp/đọc docs" hơn là tự dò mã |
| Khó khăn lớn nhất rơi vào người ít thời gian với repo (S3, <3 tháng) | Chọn người cho pilot/dùng thử tiếp theo nên có ít nhất một người mới (<3 tháng) để đo đúng nhóm hưởng lợi nhiều nhất, không chỉ chọn người lâu năm cho dễ đo |
| Lỗi/bỏ sót điển hình: "bỏ sót đánh giá ảnh hưởng" là lỗi nặng nhất với người mới; lỗi chủ yếu phát hiện ở review/test/production, không tự thấy trước | Khâu 4 (Kiểm trong IDE) của TO-BE nên ưu tiên đối chiếu Find usages cho nhiệm vụ loại Impact; KPI "Bỏ sót (impact)" ở mục 3 nên tách riêng theo mức quen repo của người làm, không gộp chung |
| Chính sách AI của HAFC: không có quy định bằng văn bản, "dịch vụ được phép" ghi tay tùy người, tất cả đều ghi Tổng giám đốc có quyền cho phép | Khâu 2 (Đóng băng mã/chỉ mục) và cột "Văn bản đồng ý Claude" ở mục 2.3 cần giữ nguyên yêu cầu xin xác nhận bằng văn bản cấp Tổng giám đốc trước mỗi đợt dùng nhánh Claude — không dựa vào lời nói miệng của từng dev, vì chính dev cũng không biết chính sách rõ ràng |
| Bằng chứng cần để tin: cả 3 đều ưu tiên cao nhất "mở thẳng vị trí trong IDE" và "công cụ nói rõ phần thiếu/chưa chắc"; "đường dẫn tệp + dòng" và "commit/phiên bản" chỉ người mới (S3) coi là bắt buộc | Khâu 3 của TO-BE (đã có "`ask.py` in `tệp:dòng` **trước** câu trả lời") khớp đúng nhu cầu ưu tiên cao nhất; nên bổ sung công cụ tự nêu rõ phần ngữ cảnh còn thiếu/chưa chắc (hiện công cụ không tự làm việc này) trước khi coi khâu 3 là đã đáp ứng đủ nhu cầu khảo sát |

### D5. Xác nhận biên bản

| Vai trò | Họ tên | Ký | Ngày |
|---|---|---|---|
| Người lập (nhóm 5TT) | Nguyễn Xuân Hoàng | (bản giấy, xem PDF) | 17/12/2026 (16/12/2026 trên phiếu S2) |
| Đại diện kỹ thuật HAFC (xác nhận buổi khảo sát đã diễn ra) | Nguyễn Văn Tuấn | (bản giấy, xem PDF) | 17/12/2026 |
