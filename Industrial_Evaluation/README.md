# Industrial Evaluation — HAFC (HAFT-Trucking)

Hồ sơ triển khai và xác nhận của doanh nghiệp đối tác (HAFC — Hai An Freight Transport JSC),
theo mục 5 của thông báo hoàn thiện tiểu luận IT5440 hướng TT (`Reference/IT5440_Thong_bao_TT.pdf`).

Đây là **tập con đã chọn lọc** từ hồ sơ nội bộ của nhóm — không phải toàn bộ tài liệu làm việc
(ghi chú thô, bản nháp, khóa chấm mù, mã nguồn HAFC thật không được công khai theo giấy phép đã
ký). Các văn bản gốc, bản quét có chữ ký và con dấu nằm ở `Paper/14-12-2026/` và
`Paper/17-12-2026/` (không sao chép lại ở đây để tránh hai bản lệch nhau); mỗi thư mục con dưới
đây trỏ thẳng tới văn bản tương ứng.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| [`Survey/`](Survey/) | Khảo sát hiện trạng (3 lập trình viên HAFC, tự điền phiếu, 14–17/12/2026) |
| [`AS-IS/`](AS-IS/) | Quy trình hiện tại (trước khi dùng công cụ) |
| [`TO-BE/`](TO-BE/) | Quy trình đề xuất sau khi ứng dụng công cụ (cùng tài liệu nguồn với AS-IS) |
| [`Pilot/`](Pilot/) | Kế hoạch và giấy đồng ý pilot thật tại HAFC (16–17/12/2026) |
| [`Evaluation/`](Evaluation/) | Kết quả đo hiệu quả (biên bản đã ký + số liệu thực nghiệm liên quan) |
| [`Confirmation/`](Confirmation/) | Văn bản xác nhận của HAFC (cho phép dùng mã nguồn, duyệt 80 câu hỏi, đính chính) |

## Mức độ triển khai đã đạt (theo đúng phân loại mục 5.1 của thông báo)

- **Thử nghiệm trên mã nguồn của doanh nghiệp:** có — corpus HAFT-Trucking thật, 80 câu hỏi,
  5 cấu hình truy hồi (xem `Paper/Bao_cao_IT5440_5TT_...docx` và `Paper/LaTeX/main.tex`).
- **Thực nghiệm có kịch bản trong môi trường doanh nghiệp:** có — buổi đo RQ3 (từng cặp người dùng đo ngày 25–27/11/2026, gộp dữ liệu vào thư mục kết quả ngày 30/11/2026 — xem `Confirmation/README.md`; 6
  lập trình viên) và pilot thật (16–17/12/2026, 2 người dùng, 24 lượt).
- **Thử nghiệm có sự tham gia của người sử dụng thực tế:** có — xem `Pilot/` và `Evaluation/`.
- **Triển khai tích hợp vào quy trình đang vận hành:** **chưa** — mới là pilot thăm dò ngắn
  ngày (16–17/12/2026), chưa có một đợt dùng thử kéo dài trên công việc thật. Xem giới hạn ở
  `Paper/LaTeX/main.tex` (Section 8, Threats to Validity) và kết luận ở `Evaluation/README.md`.

Kết luận về hiệu quả ứng dụng trong báo cáo và bài báo được viết tương ứng với mức độ triển khai
này — không khẳng định vượt quá bằng chứng đã thu thập.
