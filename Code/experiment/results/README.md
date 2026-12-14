# results/ — thư mục làm việc, KHÔNG phải nguồn số liệu

Mọi lệnh `run.py` mặc định ghi vào đây, nên nội dung thư mục này có thể trộn lẫn nhiều lượt chạy. Ví dụ:
`REPORT.md` ghi model cũ (qwen2.5/llama) và có mục RQ3 của buổi 30/11.

**Số liệu cho báo cáo chỉ lấy từ các lượt đã đóng băng trong `runs/`.** Lượt chính là
`runs/2026-12-05-80q-qwen3-claude/`. Kiểm tra một lượt bằng `python reproduce.py runs/<run_id>`.
