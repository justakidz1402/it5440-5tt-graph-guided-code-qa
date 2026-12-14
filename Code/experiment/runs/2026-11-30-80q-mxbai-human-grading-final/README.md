# Lượt thực nghiệm 80 câu v1.0, embedding mxbai-embed-large (2026-11-30)

Archived before `results/` was regenerated against the `qwen3-embedding:0.6b`
retrieval (2026-12-05). This is the coherent, final snapshot that the committed
reports/slides describe: gold v1.0 (APPROVED), 400 Claude answers over
`mxbai-embed-large` retrieval context, Claude-judge scores, and the
two-grader blind grading with Cohen's Kappa = 0.8846 (người chấm theo nhóm
khai báo, chưa xác minh hồ sơ gốc — xem `../../docs/data-provenance.md`).

> **Đính chính 2026-12-08.**
> - `manifest.json` ghi `EMBED_MODEL = qwen3-embedding:0.6b`, nhưng lượt này
>   dùng `mxbai-embed-large` (`retrieval.jsonl` trùng với lượt 28/11).
>   Manifest đã bị sinh lại sau khi đổi model nhúng; đừng dùng nó làm hồ sơ
>   model của lượt này.
> - `REPORT.md` cũng bị sinh lại từ một retrieval khác: `python reproduce.py
>   runs/2026-11-30-80q-mxbai-human-grading-final` cho **6 PASS, 8 FAIL** —
>   phần đầu và 6 bảng retrieval/kiểm định của `REPORT.md` không khớp
>   `retrieval.jsonl` cùng thư mục (kappa, câu trả lời, chấm mù, RQ3, linkcheck
>   vẫn khớp). Mọi số retrieval của lượt này phải tính lại từ `retrieval.jsonl`
>   (`analysis.py`), không lấy từ `REPORT.md`.

- `retrieval.jsonl`: copied from `../2026-11-28-80q-claude/retrieval.jsonl`
  (same mxbai-embed-large retrieval the answers below were generated against;
  `results/retrieval.jsonl` itself was already overwritten by the
  qwen3-embedding:0.6b rerun on 2026-11-30, commit `80cc3d3`).
- `answers.jsonl`, `judge.jsonl`: Claude answers + Claude-judge scores, unchanged
  since 2026-11-28.
- `grader_1.csv`/`grader_1_result.csv`, `grader_2.csv`/`grader_2_result.csv`,
  `grading_key.json`, `grading_report.json`: the human blind grading (theo nhóm
  khai báo, chưa xác minh hồ sơ gốc)
  (400/400 rows, Kappa 0.8846) — see `../../docs/blind-grading-final-report-2026-11-30.md`.
- `user_study.csv`/`user_study_report.json`: RQ3 (6 dev, 24 runs). The session
  used `ask.py` with live B3 retrieval on `mxbai-embed-large`, so RQ3 belongs to
  this run (it is NOT independent of the embedding model; corrected 2026-12-07).
- `manifest.json`, `REPORT.md`, `b3_sensitivity.jsonl`, `questions.json`: as they
  stood when this run was finalized.

Why keep this: the human grading above is tied to these specific answer texts.
Regenerating answers against a different retrieval (qwen3-embedding:0.6b)
produces different answer texts that a new blind-grading round must cover —
it does not retroactively invalidate this result, but it also cannot be merged
with it. See `../../docs/remaining-work-2026-11-30.md` and the follow-up rerun
under a later `runs/` entry.
