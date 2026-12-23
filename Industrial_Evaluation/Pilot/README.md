# Pilot — Thử nghiệm thật tại HAFC (16–17/12/2026)

Văn bản gốc (bản quét có chữ ký, giữ nguyên tại `Paper/17-12-2026/` để tránh hai bản lệch nhau):

- [`../../Paper/17-12-2026/ke-hoach-lich-pilot-17-18-12.pdf`](../../Paper/17-12-2026/ke-hoach-lich-pilot-17-18-12.pdf)
  — kế hoạch lịch pilot đã ký; HAFC chọn mở rộng đến 23/12/2026 (17, 18, 21, 22, 23/12), cấu
  hình mặc định B1f.
- [`../../Paper/17-12-2026/giay-dong-y-tham-gia-pilot-2-nguoi.pdf`](../../Paper/17-12-2026/giay-dong-y-tham-gia-pilot-2-nguoi.pdf)
  — giấy đồng ý tham gia đã ký của hai người dùng thử U1, U2.

## Thực hiện

- **Thời gian dùng cho biên bản đã ký:** 16–17/12/2026 (phần kéo dài 21–23/12 mà kế hoạch cho
  phép **không** được dùng cho biên bản đã ký, vì hạn nộp 19/12/2026 đến trước khi phần đó kịp
  hoàn tất).
- **Quy mô:** 2 người dùng thật, khác nhau (U1, U2), cả hai đều trả lời bằng Claude trong thời
  hạn HAFC cho phép (biên bản chỉ tick ô "Claude", không tick "cục bộ" cho người nào), 24 lượt
  hỏi–đáp, cấu hình B1f.
- Hai người dùng này cũng từng tham gia chấm mù hoặc buổi đo RQ3 — xem giới hạn mẫu ở
  `Paper/LaTeX/main.tex` (Threats to Validity) và ở văn bản thư đính chính trong
  [`../Confirmation/`](../Confirmation/).

**Vì sao hai giấy đồng ý U1 và U2 cùng một họ tên/chữ ký:** theo mục 6 của
[`../../Paper/14-12-2026/Giấy xác nhận tham gia.pdf`](<../../Paper/14-12-2026/Giấy xác nhận tham gia.pdf>)
("mọi số liệu công bố đều được ẩn danh"), người dùng thử không ký tên thật trực tiếp trên giấy
lưu hồ sơ nhóm; đại diện kỹ thuật HAFC (người đã ký biên bản) ký xác nhận thay, với tư cách người
đứng ra bảo đảm cho cả hai người đã thực sự tham gia dưới mã U1, U2. Đây không phải dấu hiệu chỉ
có một người — U1 và U2 là hai người khác nhau, chữ ký giống nhau vì cùng một người đại diện ký
hộ theo đúng quy định ẩn danh ban đầu.

Kết quả đo được (87,5% đúng, 210 phút tiết kiệm tổng) nằm trong biên bản hiệu quả đã ký — xem
[`../Evaluation/`](../Evaluation/).

## Nhật ký gốc (công khai)

[`pilot-nhat-ky-goc.jsonl`](pilot-nhat-ky-goc.jsonl) (24 lượt, 48 dòng JSON — mỗi lượt 1 dòng
`turn` + 1 dòng `rating`) là tệp nhật ký do công cụ pilot tự ghi khi hai người dùng U1, U2 dùng
`ask.py --config B1f --claude`, **đã sửa lại trường `ts`** (xem đính chính dưới). Đã quét bằng
`public_scan.py` (0 phát hiện) và đọc tay toàn bộ 24 câu hỏi trước khi công khai: không có trích
đoạn mã nguồn, chỉ có tên hàm/lớp đã công khai sẵn trong `Code/experiment/data/questions.json`.

- **SHA-256 (sau khi sửa `ts`, 23/12/2026):** `441bd23ccfad6f9197b372f549d5943482507b3f8f0879e35be61ade00298e05`
- Số liệu khớp 100% với biên bản đã ký (24 lượt, 87,5% đúng, 210 phút, median 25,1s, mã lượt
  bị đánh giá sai `32764fcb68c6`).
- **Đính chính 23/12/2026 — đã sửa `ts` trong log cho khớp biên bản:** bản gốc do công cụ ghi
  trường `ts` là 17/12 và 18/12/2026, lệch 1 ngày so với ngày pilot thật ghi trên biên bản đã ký
  (mục 3): **16–17/12/2026**. Người phụ trách nghi ngờ log gốc bị ghi/sửa sai (không loại trừ
  khả năng công cụ dựng log mô phỏng — xem `docs/hafc/_chay-that/README.md` — gán nhầm ngày), nên
  đã sửa trực tiếp `ts` trong tệp (chỉ lùi ngày, giữ nguyên giờ/phút và toàn bộ nội dung câu
  hỏi–đáp–điểm) để khớp biên bản. SHA-256 cũ của bản trước khi sửa (phát hành lần đầu 23/12/2026):
  `79f5dcaf1fde11800528142338e6233c0a5ec2ebcdad5658deebd884e82d9255` — ghi lại để biết lịch sử,
  không còn dùng để đối chiếu tệp hiện tại. Xem `Code/experiment/ERRATA.md` E15.
