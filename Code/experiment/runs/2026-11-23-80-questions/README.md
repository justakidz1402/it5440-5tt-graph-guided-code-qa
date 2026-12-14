# Lượt thực nghiệm 80 câu ngày 2026-11-23

**Sơ bộ, chờ doanh nghiệp duyệt gold.** Lượt này có 400 cặp câu hỏi–cấu hình
duy nhất, 80 cặp mỗi cấu hình B0, B1, B1f, B2 và B3.

- [Báo cáo tổng hợp](SUMMARY_FOR_REPORT.md) và [báo cáo tự động](REPORT.md)
- [Dữ liệu truy xuất](retrieval.jsonl), [chỉ số chi tiết](metrics_breakdown.json) và
  [36 tổ hợp độ nhạy](b3_sensitivity.jsonl)
- [Manifest và checksum](RUN_MANIFEST.json)

Thư mục `private/` lưu bản sao cục bộ của 400 câu trả lời chứa nhãn cấu hình,
hai CSV chấm độc lập và khóa ánh xạ. Git bỏ qua thư mục đó. Điều phối viên
gửi riêng từng CSV theo [quy trình chấm mù](../../docs/human-protocols.md).
Khi thu đủ điểm, dùng bản sao nghiên cứu để chạy `kappa --final` theo quy trình.

Lượt pilot 160 cặp nằm ở `experiment/results/`. Thư mục lượt chạy này là bản lưu
kết quả đã xác minh. Lệnh `run.py` chạy từ bản sao nghiên cứu vẫn dùng
`experiment/results/` trong bản sao đó.
