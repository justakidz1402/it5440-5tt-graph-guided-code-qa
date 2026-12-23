# Ghi chú cho người chấm

**Quy ước ngày:** các văn bản đã ký ghi ngày 23/11/2026, nhưng bản quét được lập ngày 14/12/2026
(`7ed615d`); ngày 23/11 trên văn bản **không phải ngày ký thực tế**. Ngày nhóm ghi (ví dụ 08/12) là
lời nhóm, không phải dấu thời gian kiểm chứng được từ git (lịch sử git bắt đầu từ 11/12).

Ba tệp sau bổ sung cho báo cáo trong thư mục này, ký/xác nhận ngoài file Word:

- `Phieu_xac_nhan_phan_cong_5TT.pdf` (tài liệu ghi ngày 11/12/2026; ngày do tài liệu ghi) — 7/7 thành viên nhóm M1 ký
  xác nhận vai trò chính, khớp Phụ lục B của báo cáo. Giải quyết việc "phân
  công còn cần thành viên xác nhận" nêu trong Phụ lục B. Tệp phiếu được lập ngày 14/12/2026 (khoảng 13:35) và bản PDF
  tạo khoảng 14:26 cùng ngày; **ngày ký thực tế chưa rõ** (nhóm chưa xác nhận ngày ký tay).

Hai tệp sau là văn bản xác nhận của HAFC (Công ty CP Giao nhận Vận tải Hải An),
ký và đóng dấu:

- `Giấy xác nhận tham gia.pdf` (ghi 23/11/2026, không phải ngày ký thực tế; bản quét lập ngày 14/12/2026; xem quy ước ngày ở đầu tệp) — thực chất là
  giấy cho phép dùng mã nguồn: cho dùng mã nguồn
  HAFT-Trucking phục vụ đề tài; cho phép gửi đoạn mã tới dịch vụ AI bên ngoài
  (Claude/Codex/ChatGPT); **mục 4** cho phép cán bộ HAFC tham gia khảo sát và chấm điểm do nhóm tổ chức, trong đó nêu 6 người chấm điểm câu trả lời theo phương pháp chấm mù (01/11/2026 đến 31/12/2026); **mục 4 không nêu riêng buổi đo thời gian RQ3**; **mục 5**: đại diện kỹ thuật của HAFC đã rà soát và thống nhất bộ 80 câu và đáp án;
  hiệu lực đến hết 31/12/2026. Giấy không nêu số người khảo sát ngoài 6 người chấm;
  HAFC được đề nghị xác nhận phạm vi đó bằng thư đính chính (chờ HAFC). Dữ liệu người chấm được mã hóa bằng bút danh, không phải ẩn danh.
- `Xác nhận 80 câu hỏi.pdf` (bản quét lập ngày 14/12/2026) — đại diện kỹ thuật và đại diện công ty HAFC xác
  nhận đã rà soát, thống nhất bộ 80 câu hỏi và đáp án tham chiếu (kèm phụ lục
  đối chiếu từng câu).

Báo cáo Word (`Bao_cao_IT5440_5TT_...docx`) không chèn ảnh scan có chữ ký/con
dấu vào nội dung; hai tệp trên là bản gốc để đối chiếu khi cần.

`paper-en.docx` là bản thảo paper tiếng Anh (~12 trang, có Threats to Validity,
Data Availability, AI-use), dịch/rút gọn từ báo cáo tiếng Việt, số liệu khớp
lượt chính 05/12 (có 11 dòng sai gán, xem `experiment/ERRATA.md` E2) và kết quả sufficiency grading.
Lượt sinh lại đã chạy ngày 15/12/2026 (`experiment/runs/2026-12-15-regen-isolated/`; xem `experiment/ERRATA.md` E8, E9). Hai người chấm lại xong và lượt đóng băng ngày 16/12/2026; các ô `{{khóa}}` đã điền.

## `17-12-2026/`: pilot thật và văn bản ký kèm theo

Năm tệp, tất cả đã ký/điền, bản quét trong thư mục này:

- `ke-hoach-lich-pilot-17-18-12.pdf` — kế hoạch lịch pilot 16–17/12/2026 đã ký; chọn ô từng
  dòng lịch, cấu hình mặc định B1f (B3 chỉ dùng khi nhóm bật bằng cờ và ghi vào nhật ký).
- `giay-dong-y-tham-gia-pilot-2-nguoi.pdf` — giấy đồng ý tham gia pilot đã ký của hai người
  dùng thử U1 và U2; cả hai đồng ý dùng cả hai chế độ trả lời (cục bộ và Claude).
- `phieu-khao-sat-hien-trang-3-nguoi.pdf` — phiếu khảo sát hiện trạng (as-is) đã có 3 người
  trả lời (mã S…), mục A/B/C do người trả lời điền.
- `bien-ban-hieu-qua.pdf` — **biên bản hiệu quả đã ký 17/12/2026**, điền từ pilot thật
  16–17/12/2026 (24 lượt, 2 người dùng, cấu hình B1f, 87,5% đúng, 210 phút tiết kiệm tổng,
  median 25,1 s); số liệu khớp `docs/hafc/_chay-that/tom-tat-chay-that.json` và
  `nhat-ky/pilot-chay-that.jsonl`. Ô "Mô hình trả lời thực tế" ghi tay "Claude Sonnet 5"; ô
  "Tệp nhật ký / SHA-256" để trống trên bản ký (xem `docs/hafc/_chay-that/README.md` để biết
  SHA-256 thật tính từ tệp log).
- `thu-dinh-chinh-va-xac-nhan.pdf` — thư đính chính và xác nhận bổ sung đã ký: Phần A xác
  nhận ngày ký thật của hai giấy 23/11/2026 (Giấy 80 câu, Giấy mã nguồn — đều ngày thực tế
  23/11/2026); Phần B HAFC xác nhận từng lần gửi mã nguồn HAFT-Trucking (commit `7ffab7d`)
  tới dịch vụ ngoài, B1–B9; Phần C xác nhận phạm vi rà soát 80 câu, chấm mù và buổi đo RQ3
  ngày 30/11/2026 (24 lượt, khớp `user_study.csv`); không gia hạn thời hạn gửi mã (hết hạn
  31/12/2026). Ký bởi đại diện kỹ thuật HAFC, Tổng Giám đốc HAFC (đóng dấu) và đại diện
  nhóm M1.
