# Phiếu khảo sát hiện trạng — lập trình viên HAFC (việc P0-2a)

> **Trạng thái: CHƯA THỰC HIỆN — đang xin HAFC xếp lịch/ký xác nhận.**
> Tài liệu này chỉ là biểu mẫu. Mọi ô kết quả để trống cho tới khi phỏng vấn
> thật diễn ra. **Không** điền câu trả lời giả định, không dùng AI sinh câu
> trả lời thay người được phỏng vấn. Khi chưa có biên bản, báo cáo ghi §3 là
> "chưa thu thập".

- Đối tượng: 3–5 lập trình viên/kỹ sư đang làm với repo HAFT-Trucking.
- Hình thức: phỏng vấn bán cấu trúc 20–25 phút/người, trực tiếp hoặc trực tuyến;
  một người hỏi, một người ghi chép.
- Câu hỏi lõi: 5 câu gợi ý của giảng viên (bản đánh giá 07/12, Kịch bản 2),
  bổ sung từ `docs/human-protocols.md` §1.
- Ẩn danh: chỉ ghi mã **S1, S2, …** (S = survey; khác mã P1–P6 của user study
  30/11). Bảng nối mã ↔ tên do điều phối viên giữ riêng, không đưa vào repo.
- Nếu một người vừa được khảo sát vừa tham gia pilot, ghi cả hai mã ở bảng nối
  riêng để phân tích, **không** ghi tên vào tệp kết quả.

---

## A. Lời đồng ý tham gia (đọc trước khi hỏi)

> "Nhóm học viên đề tài 5TT (IT5440, ĐHBK Hà Nội) muốn tìm hiểu cách anh/chị
> hiện đang đọc và tìm hiểu mã nguồn HAFT-Trucking. Câu trả lời được ghi ẩn
> danh, chỉ dùng cho báo cáo học thuật trong phạm vi HAFC cho phép. Anh/chị có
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

**Ngày lập:** ___  **Người lập:** ___  **Người rà soát (nhóm):** ___
**Số người đã phỏng vấn:** ___ / dự kiến 3–5  **Hình thức:** ___
**Tệp ghi chép gốc lưu tại (không đưa vào repo nếu có thông tin cá nhân):** ___

### D1. Hồ sơ người tham gia

| Mã | Vai trò | Kinh nghiệm | Thời gian với repo | Mô-đun quen nhất (≥4) | Dùng AI |
|---|---|---|---|---|---|
| S1 | | | | | |
| S2 | | | | | |
| S3 | | | | | |
| S4 | | | | | |
| S5 | | | | | |

### D2. Mốc thời gian AS-IS (trung vị / khoảng, theo câu trả lời)

| Loại việc | Trung vị (phút) | Min–max | Số người trả lời |
|---|---|---|---|
| Locate | | | |
| Behavior | | | |
| Trace | | | |
| Impact | | | |

> Đây là **ước lượng tự khai**, không phải số đo; chỉ dùng làm bối cảnh, không
> so sánh thống kê với số đo pilot.

### D3. Phát hiện chính

| Chủ đề | Phát hiện (ghi kèm mã S nguồn) | Số người nêu |
|---|---|---|
| Công cụ đang dùng | | |
| Khó khăn lớn nhất | | |
| Lỗi/bỏ sót điển hình | | |
| Chính sách AI của HAFC | | |
| Bằng chứng cần để tin | | |

### D4. Hệ quả cho thiết kế áp dụng (gắn vào `quy-trinh-ap-dung-as-is-to-be.md`)

| Phát hiện | Điều chỉnh quy trình TO-BE / công cụ |
|---|---|
| | |

### D5. Xác nhận biên bản

| Vai trò | Họ tên | Ký | Ngày |
|---|---|---|---|
| Người lập (nhóm 5TT) | ___ | | ___ |
| Đại diện kỹ thuật HAFC (xác nhận buổi khảo sát đã diễn ra) | ___ | | ___ |
