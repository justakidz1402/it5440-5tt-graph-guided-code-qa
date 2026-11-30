# Lượt thực nghiệm 80 câu ngày 2026-11-28 (Claude trả lời và chấm)

Sơ bộ, gold vẫn DRAFT chờ doanh nghiệp duyệt.

- Bộ câu hỏi `pilot-0.2` (bản sao ở `questions.json`): rà soát lại với mã nguồn, 35 giữ, 38 sửa, 7 thay.
- Retrieval: 400 lượt, embedding `mixedbread-ai/mxbai-embed-large-v1` chạy bằng sentence-transformers
  (`EXP_EMBED_BACKEND=sentence-transformers`), vector trùng bản Ollama (cosine = 1,0 trên mẫu kiểm tra).
- Trả lời: Claude Sonnet qua subagent của Claude Code, cùng `ANSWER_PROMPT`, chỉ dùng ngữ cảnh đã đóng gói 3.000 token.
  Không đo thời gian sinh; token là ước lượng 4 ký tự/token.
- Chấm: Claude Opus, chấm mù (xáo thứ tự, không thấy tên cấu hình), cùng `JUDGE_PROMPT`. Đây là LLM-judge,
  không phải người chấm; kappa và điểm người vẫn chờ.
- Độ nhạy B3: 144 tổ hợp (`b3_sensitivity.jsonl`).
- Báo cáo đọc được: `../../../HAFT_BaoCao_Claude_80_Cau/`. Kết quả qwen trước đó: `../2026-11-25-80q-qwen/`.

Cách chạy lại: `python run.py retrieve`, `python claude_bridge.py export-answers <dir>`, để Claude trả lời từng lô,
`import-answers`, `export-judge`, chấm, `import-judge`, `python report.py`, `python make_claude_report.py`.
