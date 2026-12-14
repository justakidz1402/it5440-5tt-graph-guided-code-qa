# Lượt 2026-11-25 (80 câu, gold nháp, `mxbai-embed-large`, trả lời bằng qwen2.5-coder) — lịch sử

- `retrieval.jsonl` có 80 câu × 5 cấu hình, dùng gold nháp `pilot-0.1` (trước đợt rà soát ngày 28/11), embedding
  `mxbai-embed-large`. Retrieval giống hệt lượt 23/11.
- **`manifest.json` và `REPORT.md` trong thư mục này đã cũ**: chúng mô tả pilot 32 câu ngày 15/11, không khớp
  `retrieval.jsonl`. Không trích số từ hai tệp đó.
- Số đã tính lại từ `retrieval.jsonl` (`analysis.py`): RQ1 B1f − B1 = +0,210 [0,144; 0,280]; RQ2 B3 − B1f = +0,008
  [−0,033; 0,042], p = 0,61. Xem `docs/giao-thuc-phan-tich.md` §2.
- Chỉ dùng để đối chiếu (gold chưa duyệt). Không dùng cho kết luận.
