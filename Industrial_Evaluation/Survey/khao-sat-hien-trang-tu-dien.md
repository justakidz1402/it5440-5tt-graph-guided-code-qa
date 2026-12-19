# Phiếu khảo sát hiện trạng (bản tự điền) — lập trình viên HAFC (việc P0-2a)

> **Cập nhật 18/12/2026: ĐÃ THỰC HIỆN.** 3 người (S1, S2, S3) đã tự điền và ký
> phiếu giấy ngày 14–15/12/2026, đại diện kỹ thuật HAFC (Nguyễn Văn Tuấn) xác
> nhận đã nhận đủ phiếu ngày 17/12/2026. Bản quét:
> `report/Paper/17-12-2026/phieu-khao-sat-hien-trang-3-nguoi.pdf` (12 trang,
> 4 trang/người). Câu trả lời thật chép lại ở mục "## Kết quả đã thu thập"
> bên dưới; mẫu trống giữ nguyên phía trên để đối chiếu. Bảng tổng hợp D1–D5
> đã điền ở `khao-sat-hien-trang.md`.
>
> **Vì sao dùng phiếu tự điền thay vì phỏng vấn trực tiếp 20–25 phút/người
> như thiết kế ban đầu:** đến giữa tháng 12 nhóm không còn đủ thời gian để
> xếp lịch phỏng vấn trực tiếp với đủ cả 3 người (lịch làm việc của HAFC bận,
> hạn nộp tiểu luận là 19/12/2026), nên chuyển sang phương án B đã dự phòng
> sẵn trong `phuong-an-rq3.md`: gửi phiếu tự điền để mỗi người điền trong
> ~8–10 phút, không cần người phỏng vấn ngồi cùng. Đây là đánh đổi có chủ
> đích giữa thời gian và độ sâu (ít câu mở hơn phỏng vấn thật), không phải
> do quên lên lịch.

> **Trạng thái mẫu gốc (lịch sử, 15/12/2026): CHƯA THỰC HIỆN.** Tài liệu này chỉ là biểu mẫu để gửi trước
> cho người tham gia tự điền (phương án B dự phòng trong `phuong-an-rq3.md`
> khi không đủ thời gian phỏng vấn trực tiếp 20–25 phút/người). Mọi ô kết quả
> để trống cho tới khi có người trả lời thật. **Không** điền câu trả lời giả
> định, không dùng AI sinh câu trả lời thay người được khảo sát. Khi chưa có
> phiếu trả lời, báo cáo ghi §3/§D là "chưa thu thập".
>
> So với bản phỏng vấn (`khao-sat-hien-trang.md`), bản này thay phần lớn câu
> hỏi mở bằng thang điểm 1–5 để một người tự điền trong ~8–10 phút, không cần
> người phỏng vấn ngồi cùng. Giữ lại tối thiểu 2 câu mở (B2, B3) vì đây là
> bằng chứng định tính duy nhất làm mốc so sánh cho RQ3 — bỏ hẳn sẽ làm phiếu
> chỉ còn số, không giải thích được "vì sao".

- Đối tượng: 3–5 lập trình viên/kỹ sư đang làm với repo HAFT-Trucking.
- Hình thức: gửi file này (hoặc bản Google Form/Excel chuyển từ bảng dưới) cho
  người tham gia tự điền, không cần đặt lịch chung.
- Mã hóa (bút danh): chỉ ghi mã **S1, S2, …** (khác mã P1–P6 của user study). Bảng nối
  mã ↔ tên do điều phối viên giữ riêng, không đưa vào repo.

---

## A. Lời đồng ý tham gia (đọc trước khi điền)

> "Nhóm học viên đề tài 5TT (IT5440, ĐHBK Hà Nội) muốn tìm hiểu cách anh/chị
> hiện đang đọc và tìm hiểu mã nguồn HAFT-Trucking. Câu trả lời được ghi theo mã (bút danh, không ghi tên), chỉ dùng cho báo cáo học thuật trong phạm vi HAFC cho phép. Anh/chị có
> thể bỏ qua bất kỳ câu nào. Điền xong gửi lại file cho điều phối viên."

**Mã người tham gia:** S__  ☐ Tôi đồng ý tham gia  **Ngày điền:** ___

---

## B1. Hồ sơ

| Mục | Trả lời |
|---|---|
| Vai trò | ☐ Backend ☐ Frontend ☐ Fullstack ☐ QA ☐ Trưởng nhóm ☐ Khác: ___ |
| Số năm kinh nghiệm lập trình | ☐ <1 ☐ 1–3 ☐ 3–5 ☐ >5 |
| Thời gian làm với HAFT-Trucking | ☐ <3 tháng ☐ 3–12 tháng ☐ >1 năm |
| Mức độ dùng trợ lý AI cho mã (Copilot, ChatGPT, Claude…) | ☐ Không bao giờ ☐ Hiếm khi ☐ Thỉnh thoảng ☐ Thường xuyên ☐ Hằng ngày |

**Mức quen mô-đun** (1 = chưa đọc bao giờ, 5 = đã viết/sửa nhiều):

| Mô-đun | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `auth` / `iam` / `roles` (đăng nhập, phân quyền) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `eupfin` (tích hợp nhà cung cấp GPS, backfill) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `operations` (worker, ProviderGate, điều phối) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `mail` (outbox email) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `dashboard` / `live` / `map_api` | ☐ | ☐ | ☐ | ☐ | ☐ |
| `api` (middleware, errors, dependencies) | ☐ | ☐ | ☐ | ☐ | ☐ |
| `web/` (frontend TypeScript) | ☐ | ☐ | ☐ | ☐ | ☐ |

---

## B2. Lần gần nhất đọc mã chưa quen (câu mở — giữ lại để có ví dụ thật)

> "Kể ngắn gọn lần gần nhất anh/chị phải tìm hiểu một phần mã chưa quen."

| Mục | Trả lời |
|---|---|
| Nhiệm vụ là gì (sửa lỗi / thêm tính năng / review / hỗ trợ vận hành / khác)? | |
| Mất bao lâu đến khi "hiểu đủ để làm"? | ___ phút |
| Phải hỏi đồng nghiệp mấy lần? | ___ lần |

**Mức độ khó khăn khi đó** (1 = rất dễ, 5 = rất khó):
☐1 ☐2 ☐3 ☐4 ☐5

**Công cụ đã dùng khi đó — mức độ thường xuyên dùng mỗi loại** (1 = không bao giờ, 5 = luôn luôn):

| Công cụ | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| IDE "Go to definition" / "Find usages" | ☐ | ☐ | ☐ | ☐ | ☐ |
| grep / tìm toàn repo | ☐ | ☐ | ☐ | ☐ | ☐ |
| Đọc tài liệu/docs nội bộ | ☐ | ☐ | ☐ | ☐ | ☐ |
| git log / blame | ☐ | ☐ | ☐ | ☐ | ☐ |
| Debug / chạy thử | ☐ | ☐ | ☐ | ☐ | ☐ |
| Hỏi đồng nghiệp | ☐ | ☐ | ☐ | ☐ | ☐ |
| Trợ lý AI (ChatGPT/Copilot/Claude…) | ☐ | ☐ | ☐ | ☐ | ☐ |

**Thời gian điển hình cho mỗi loại việc** (chọn khoảng, không cần số chính xác):

| Loại việc | <5p | 5–15p | 15–30p | 30–60p | >60p |
|---|---|---|---|---|---|
| (a) Locate — tìm nơi xử lý một chức năng | ☐ | ☐ | ☐ | ☐ | ☐ |
| (b) Behavior — hiểu hàm làm gì trong một tình huống | ☐ | ☐ | ☐ | ☐ | ☐ |
| (c) Trace — lần luồng từ API xuống DB/nhà cung cấp | ☐ | ☐ | ☐ | ☐ | ☐ |
| (d) Impact — liệt kê nơi bị ảnh hưởng khi sửa hàm dùng chung | ☐ | ☐ | ☐ | ☐ | ☐ |

---

## B3. Lỗi và bỏ sót thường gặp

**Mức độ thường gặp của mỗi loại lỗi** (1 = chưa từng gặp, 5 = rất thường gặp):

| Loại lỗi/bỏ sót | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Bỏ sót khi truy vết luồng (thiếu bước xử lý trung gian) | ☐ | ☐ | ☐ | ☐ | ☐ |
| Bỏ sót khi đánh giá ảnh hưởng thay đổi (quên nơi gọi) | ☐ | ☐ | ☐ | ☐ | ☐ |
| Hiểu sai hành vi hàm trong một tình huống cụ thể | ☐ | ☐ | ☐ | ☐ | ☐ |
| Dùng nhầm phiên bản/chỗ xử lý tương tự nhau | ☐ | ☐ | ☐ | ☐ | ☐ |

**Thường phát hiện ở đâu** (chọn tất cả phù hợp): ☐ tự thấy ☐ review ☐ test ☐ staging ☐ production

**Một ví dụ cụ thể** (không cần nêu mã bí mật, câu mở — giữ lại vì thang điểm
không thay thế được ví dụ thật): ___

---

## B4. Chính sách dùng mô hình/dịch vụ AI

| Mục | Trả lời |
|---|---|
| HAFC có quy định bằng văn bản về đưa mã lên dịch vụ AI bên ngoài? | ☐ Có ☐ Không ☐ Không rõ |
| Dịch vụ được phép | ☐ Không dịch vụ nào ☐ Chỉ mô hình chạy cục bộ ☐ Dịch vụ có hợp đồng/doanh nghiệp: ___ ☐ Khác: ___ |
| Ai có quyền cho phép (vai trò)? | |

---

## B5. Cần thấy gì để tin câu trả lời của công cụ

**Mức độ cần thiết** (1 = không cần, 5 = bắt buộc phải có):

| Yêu cầu bằng chứng | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Đường dẫn tệp + số dòng | ☐ | ☐ | ☐ | ☐ | ☐ |
| Đoạn mã nguyên văn được trích | ☐ | ☐ | ☐ | ☐ | ☐ |
| Tên hàm/lớp và chuỗi gọi (ai gọi ai) | ☐ | ☐ | ☐ | ☐ | ☐ |
| Công cụ nói rõ phần thiếu/chưa chắc | ☐ | ☐ | ☐ | ☐ | ☐ |
| Commit/phiên bản mã mà câu trả lời dựa vào | ☐ | ☐ | ☐ | ☐ | ☐ |
| Mở thẳng được vị trí trong IDE | ☐ | ☐ | ☐ | ☐ | ☐ |

---

## B6. Mức độ hài lòng tổng quát và nhu cầu

**Mức độ hài lòng với cách tìm hiểu mã hiện tại** (1 = rất không hài lòng, 5 = rất hài lòng):
☐1 ☐2 ☐3 ☐4 ☐5

**Mức độ sẵn sàng tin dùng một trợ lý AI nội bộ nếu có** (1 = hoàn toàn không, 5 = rất sẵn sàng):
☐1 ☐2 ☐3 ☐4 ☐5

**Loại câu hỏi muốn công cụ trả lời nhất** (chọn tất cả phù hợp):
☐ locate ☐ behavior ☐ trace ☐ impact ☐ khác: ___

**Một câu hỏi thật gần đây muốn hỏi công cụ** (câu mở, dùng cho bộ câu hỏi xác
nhận độc lập P1-1): ___

---

## C. Dành cho điều phối viên — tổng hợp sau khi nhận đủ phiếu

Dùng đúng bảng D1–D5 trong `khao-sat-hien-trang.md`; chỉ khác nguồn dữ liệu là
phiếu tự điền thay vì biên bản phỏng vấn trực tiếp. Với các câu đã chuyển sang
thang 1–5, báo cáo trung vị/khoảng thay vì liệt kê mô tả.

### D5. Xác nhận phiếu

| Vai trò | Họ tên | Ký | Ngày |
|---|---|---|---|
| Người lập (nhóm 5TT) | ___ | | ___ |
| Đại diện kỹ thuật HAFC (xác nhận đã gửi/nhận đủ phiếu) | ___ | | ___ |

---

## Kết quả đã thu thập (thật, chép lại từ bản quét 17/12/2026)

> Nguồn: `report/Paper/17-12-2026/phieu-khao-sat-hien-trang-3-nguoi.pdf`. Mỗi
> người ký một phiếu riêng (4 trang); trang cuối mỗi phiếu có bảng D5 xác
> nhận, chữ ký "Nguyễn Văn Tuấn" (đại diện kỹ thuật HAFC) và "Nguyễn Xuân
> Hoàng" (người lập, nhóm 5TT). Chép nguyên văn ô đã tick/viết tay; không suy
> diễn thêm.

### S1 — đồng ý tham gia, ký 14/12/2026 (xác nhận HAFC 17/12/2026)

**B1.** Vai trò: QA. Kinh nghiệm: 1–3 năm. Thời gian với HAFT-Trucking: >1 năm.
Dùng trợ lý AI cho mã: hằng ngày.
Mức quen mô-đun (1–5): auth 2; eupfin 4; operations 4; mail 3; dashboard 4;
api 2; web 3.

**B2.** Nhiệm vụ gần nhất: "hỗ trợ vận hành". Hiểu đủ để làm: 15 phút. Hỏi
đồng nghiệp: 1 lần. Khó khăn: 2/5. Công cụ (tần suất 1–5): IDE go-to-def 2;
grep 4; đọc docs 3; git log/blame 1; debug 2; hỏi đồng nghiệp 5; trợ lý AI 3.
Thời gian điển hình: locate <5p; behavior 15–30p; trace >60p; impact 30–60p.

**B3.** Mức độ thường gặp (1–5): bỏ sót truy vết luồng 2; bỏ sót đánh giá ảnh
hưởng 3; hiểu sai hành vi 1; dùng nhầm phiên bản 4. Thường phát hiện ở: test.
Ví dụ cụ thể: để trống.

**B4.** HAFC có quy định bằng văn bản: Không. Dịch vụ được phép: khác — "miễn
có hiệu quả" (nguyên văn tay viết). Ai có quyền cho phép: Tổng giám đốc.

**B5.** Mức cần thiết (1–5): đường dẫn+số dòng 1; đoạn mã nguyên văn 2;
tên hàm/chuỗi gọi 3; công cụ nói rõ phần chưa chắc 5; commit/phiên bản 1;
mở thẳng trong IDE 5.

**B6.** Hài lòng với cách hiện tại: 3/5. Sẵn sàng tin dùng trợ lý AI nội bộ:
5/5. Loại câu hỏi muốn nhất: impact. Câu hỏi mở: để trống.

### S2 — đồng ý tham gia, ký 15/12/2026 (xác nhận HAFC 17/12/2026)

**B1.** Vai trò: Trưởng nhóm. Kinh nghiệm: >5 năm. Thời gian với
HAFT-Trucking: >1 năm. Dùng trợ lý AI cho mã: hằng ngày.
Mức quen mô-đun (1–5): tất cả 7 mô-đun đều tick mức 5.

**B2.** Nhiệm vụ gần nhất: "review". Hiểu đủ để làm: 10 phút. Hỏi đồng
nghiệp: 1 lần. Khó khăn: 3/5. Công cụ (tần suất 1–5): IDE go-to-def 1;
grep 1; đọc docs 5; git log/blame 3; debug 5; hỏi đồng nghiệp 2; trợ lý AI 5.
Thời gian điển hình: locate <5p; behavior 5–15p; trace 5–15p; impact >60p.

**B3.** Mức độ thường gặp (1–5): bỏ sót truy vết luồng 2; bỏ sót đánh giá ảnh
hưởng 1; hiểu sai hành vi 3; dùng nhầm phiên bản 3. Thường phát hiện ở:
review, test, production. Ví dụ cụ thể: để trống.

**B4.** HAFC có quy định bằng văn bản: Không. Dịch vụ được phép: khác — "tất
cả" (nguyên văn tay viết). Ai có quyền cho phép: Tổng giám đốc.

**B5.** Mức cần thiết (1–5): đường dẫn+số dòng 2; đoạn mã nguyên văn 4;
tên hàm/chuỗi gọi 4; công cụ nói rõ phần chưa chắc 5; commit/phiên bản 1;
mở thẳng trong IDE 5.

**B6.** Hài lòng với cách hiện tại: 5/5. Sẵn sàng tin dùng trợ lý AI nội bộ:
5/5. Loại câu hỏi muốn nhất: impact. Câu hỏi mở: để trống.

### S3 — đồng ý tham gia, ký 15/12/2026 (xác nhận HAFC 17/12/2026)

**B1.** Vai trò: Fullstack. Kinh nghiệm: <1 năm. Thời gian với
HAFT-Trucking: <3 tháng. Dùng trợ lý AI cho mã: thường xuyên.
Mức quen mô-đun (1–5): auth 2; eupfin 1; operations 1; mail 1; dashboard 2;
api 1; web 4.

**B2.** Nhiệm vụ gần nhất: "sửa lỗi". Hiểu đủ để làm: 45 phút. Hỏi đồng
nghiệp: 3 lần. Khó khăn: 4/5. Công cụ (tần suất 1–5): IDE go-to-def 4;
grep 4; đọc docs 3; git log/blame 3; debug 5; hỏi đồng nghiệp 5; trợ lý AI 4.
Thời gian điển hình: locate 15–30p; behavior 30–60p; trace 30–60p;
impact >60p.

**B3.** Mức độ thường gặp (1–5): bỏ sót truy vết luồng 4; bỏ sót đánh giá ảnh
hưởng 5; hiểu sai hành vi 4; dùng nhầm phiên bản 4. Thường phát hiện ở:
review, production. Ví dụ cụ thể: để trống.

**B4.** HAFC có quy định bằng văn bản: Không. Dịch vụ được phép: khác —
"không rõ" (nguyên văn tay viết). Ai có quyền cho phép: Tổng giám đốc.

**B5.** Mức cần thiết (1–5): đường dẫn+số dòng 5; đoạn mã nguyên văn 5;
tên hàm/chuỗi gọi 4; công cụ nói rõ phần chưa chắc 5; commit/phiên bản 4;
mở thẳng trong IDE 5.

**B6.** Hài lòng với cách hiện tại: 5/5. Sẵn sàng tin dùng trợ lý AI nội bộ:
5/5. Loại câu hỏi muốn nhất: behavior, trace, impact. Câu hỏi mở: để trống.

### Xác nhận phiếu (D5, chữ ký giấy — cả 3 phiếu)

| Vai trò | Họ tên | Ngày (S1 / S2 / S3) |
|---|---|---|
| Người lập (nhóm 5TT) | Nguyễn Xuân Hoàng | 17/12 / 16/12 / 17/12/2026 |
| Đại diện kỹ thuật HAFC | Nguyễn Văn Tuấn | 17/12 / 17/12 / 17/12/2026 |
