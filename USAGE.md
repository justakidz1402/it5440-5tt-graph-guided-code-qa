# USAGE / Quick Start

Xem [`INSTALL.md`](INSTALL.md) trước. Mọi lệnh chạy trong `Code/experiment/`.

## Định dạng dữ liệu đầu vào

- **Mã nguồn cần truy hồi:** một thư mục repo Python/TypeScript (biến `EXP_CORPUS_DIR`).
- **Câu hỏi:** JSON dạng `{"questions": [{"id": "...", "question": "...", "answer": "...", "gold_symbols": [...]}]}` — xem `data/questions.json` hoặc `examples/oss-demo/questions.json` làm mẫu.
- **Đồ thị gọi hàm:** JSON do Graphify sinh (`graphify update`), ví dụ `graphify-out/graph.json`.

## Kịch bản 1 — Chạy đầu-cuối không cần mã HAFC, không cần Ollama (nhanh nhất, ~10 giây)

Dùng ví dụ mã nguồn mở đi kèm (`examples/oss-demo/`, 15 tệp, 8 câu hỏi).

```bash
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --offline --check
```

- **Đầu vào:** `examples/oss-demo/corpus/` (15 file Python) + `examples/oss-demo/questions.json`
  (8 câu: 2 locate, 2 behavior, 2 trace, 2 impact).
- **Đầu ra:** `examples/oss-demo/out/retrieval.jsonl`, `REPORT.md`, `retrieval_summary.json`.
- **Kết quả mong đợi:** dòng cuối in `CHECK PASS` (so khớp `expected_retrieval_summary.json`,
  sai số cho phép 0,001). Chỉ chạy B0 (BM25) và B2 (Graphify) vì không có Ollama.
- **Tiêu chí hoạt động đúng:** in `CHECK PASS`, không có traceback.

## Kịch bản 2 — Thêm B1/B1f/B3 (cần Ollama + embedding cục bộ)

```bash
ollama pull qwen3-embedding:0.6b
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --check
```

- Giống kịch bản 1 nhưng chạy đủ cả 5 cấu hình B0–B3.
- **Trường hợp biên:** không có Ollama chạy → script tự phát hiện và chỉ chạy B0/B2 (không lỗi),
  in cảnh báo rõ ràng thay vì crash.

## Kịch bản 3 — Hỏi–đáp tương tác trên một repo thật (công cụ `ask.py`, dùng trong pilot HAFC)

```bash
# Chạy cục bộ (không gửi mã ra ngoài), cấu hình mặc định B1f:
EXP_CORPUS_DIR=/path/to/your/repo .venv/Scripts/python ask.py "How are provider requests throttled?"

# Chỉ định cấu hình khác:
EXP_CORPUS_DIR=/path/to/your/repo .venv/Scripts/python ask.py --config B3 "What calls EmailOutboxWorker?"

# Chế độ tương tác (hỏi liên tục, xin đánh giá sau mỗi câu trả lời):
EXP_CORPUS_DIR=/path/to/your/repo .venv/Scripts/python ask.py
```

- **Đầu ra:** vị trí bằng chứng (tệp + số dòng) được in **trước** câu trả lời, để người dùng tự
  kiểm tra trong IDE trước khi tin câu trả lời.
- **Trường hợp công cụ không xử lý được:** hỏi về mã không có trong `EXP_CORPUS_DIR`, hoặc hỏi
  khi chưa dựng đồ thị (thiếu `graphify-out/graph.json`) cho B2/B3 — công cụ báo lỗi rõ ràng,
  không trả lời sai mà không cảnh báo.
- **Dùng Claude thay vì Ollama** (gửi mã ra ngoài — chỉ khi được phép, xem
  `Industrial_Evaluation/Confirmation/`):

  ```bash
  EXP_CLAUDE_MODEL=claude-sonnet-5 .venv/Scripts/python ask.py --claude --model claude-sonnet-5 "..."
  ```

## Đọc và giải thích kết quả

- `REPORT.md` của mỗi lượt (`runs/<run_id>/REPORT.md`): bảng symbol recall, điểm người chấm,
  kappa, theo từng cấu hình B0–B3 — xem chú giải chỉ số ở `Code/experiment/README.md`.
- `retrieval_summary.json` / `analysis.json`: số liệu máy đọc được, dùng cho
  `reproduce.py`/`check_consistency.py`.
- Chỉ số chính: **symbol recall** (có bao nhiêu hàm/lớp "vàng" nằm trong ngữ cảnh đã truy hồi),
  **điểm người chấm 0/1/2** (đúng đến đâu), **kappa** (độ đồng thuận hai người chấm).

## Tiêu chí xác định công cụ đã hoạt động đúng

1. `pytest` (xem `INSTALL.md`) toàn bộ PASS (trừ SKIP do thiếu Ollama).
2. Kịch bản 1 in `CHECK PASS`.
3. `ask.py` trả lời kèm vị trí bằng chứng (tệp:dòng) trước câu trả lời, không crash với câu hỏi
   hợp lệ trong phạm vi corpus đã trỏ tới.

Xem [`REPRODUCE.md`](REPRODUCE.md) để tái lập các bảng kết quả chính của bài báo.
