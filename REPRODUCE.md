# REPRODUCE

Gói tái lập thực nghiệm. Xem [`INSTALL.md`](INSTALL.md) để cài đặt trước. Mọi lệnh chạy trong
`Code/experiment/`.

## Thành phần

| Thành phần | Vị trí |
|---|---|
| Dataset (câu hỏi, đáp án vàng) | `Code/experiment/data/questions.json` (corpus HAFC thật không công khai — xem Data Availability trong `Paper/LaTeX/main.tex` §9); ví dụ công khai ở `Code/experiment/examples/oss-demo/` |
| Giao thức thực nghiệm (cấu hình, tham số) | `Code/experiment/README.md`, `Code/experiment/docs/giao-thuc-phan-tich.md` (nội bộ) |
| Baselines + B3 đề xuất (B0, B1, B1f, B2, B3) | `Code/experiment/graphify_adapter.py`, `Code/experiment/retrievers.py` |
| Raw results (các lượt chạy) | `Code/experiment/runs/<run_id>/` (`retrieval.jsonl`, `answers.jsonl`, `judge.jsonl`, `manifest.json`) |
| Evaluation scripts | `Code/experiment/analysis.py`, `Code/experiment/report.py` |
| Statistical analysis | `Code/experiment/analysis.py` (Wilcoxon, bootstrap, Holm, Cohen's weighted kappa) |
| Tables and figures | `Code/experiment/report.py` → `REPORT.md`; `Code/experiment/make_claude_report.py` |
| Reproduction guide | Tệp này + `Code/experiment/reproduce.py` |

## 1. Chạy lại một ví dụ thực nghiệm nhỏ để kiểm tra môi trường

```bash
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --offline --check
```

Không cần corpus HAFC, không cần Ollama hay Claude. Kỳ vọng: `CHECK PASS`. Chi tiết: `USAGE.md`
kịch bản 1.

## 2. Tính lại các chỉ số và tái tạo bảng kết quả chính từ dữ liệu đã lưu

Lượt chính đã đóng băng: `runs/2026-12-05-80q-qwen3-claude/`.

```bash
python reproduce.py                              # mặc định: runs/2026-12-05-80q-qwen3-claude
python reproduce.py runs/2026-12-15-regen-isolated
```

`reproduce.py` sao chép thư mục lượt chạy sang một thư mục tạm và chạy mọi bước trên bản sao đó
(không bao giờ ghi đè dữ liệu đã đóng băng), rồi kiểm 4 nhóm:

> **Giới hạn công khai (23/12/2026, xem `Code/experiment/ERRATA.md` mục E11):** `answers.jsonl`
> và các phiếu chấm (`grader_*.csv`, `grading_sheet.csv`, `sufficiency/reviewer_*.csv`) của mọi
> lượt chứa trích đoạn mã nguồn HAFC nguyên văn (tên hàm/lớp, logic, thông điệp lỗi trong câu trả
> lời) nên đã bị gỡ khỏi repo công khai và khỏi lịch sử Git. Ba mục kiểm bên dưới (**kappa**,
> **report**, **linkcheck**) tự **SKIP** vì thiếu các tệp này trên repo công khai; bản riêng (có
> `answers.jsonl`/phiếu chấm thật) được nhóm giữ ngoài repo để tự kiểm nội bộ. Các số đã công bố
> trong `REPORT.md`/bài báo không đổi — đây là giới hạn của bản *công khai*, không phải bằng
> chứng là số liệu sai.

1. **kappa** — tính lại Cohen's kappa có trọng số từ `grader_*_result.csv` + `grading_key.json`,
   so với `grading_report.json` đã lưu.
2. **report** — dựng lại `REPORT.md` từ dữ liệu thô, so từng mục với `REPORT.md` đã lưu.
3. **linkcheck** — cần corpus + đồ thị đã ghim (`config.CORPUS_DIR`/`GRAPH_PATH`); dựng lại từng
   ngữ cảnh từ id đơn vị đã đóng gói, so hash với `linkage.jsonl` đã lưu. **SKIP** (có in lý do)
   khi không có corpus HAFC thật — đúng thiết kế, vì corpus không nằm trong bản public.
4. **human** — khi lượt không có `grading_key.json` (ví dụ lượt chấm lại bằng `regrade.py`): tính
   lại kappa và các bảng RQ1/RQ2 từ `human_scores.csv`, so với `human_report.json` đã lưu.

In PASS/FAIL/SKIP cho từng mục; mã thoát khác 0 nếu có FAIL. Kết quả kỳ vọng trên lượt chính:
toàn bộ PASS trừ mục `linkcheck` (SKIP do thiếu corpus thật trong bản public).

**Đối với các phép tính tất định** (symbol recall, kappa, các bảng trong `REPORT.md`): kết quả
tái tạo phải khớp số liệu đã công bố trong giới hạn làm tròn — `reproduce.py` tự kiểm điều này.

**Đối với kết quả có tính ngẫu nhiên** (câu trả lời và chấm điểm qua Claude): không tái sinh
giống hệt từng chữ được (nhiệt độ/seed không điều khiển được qua CLI Claude — xem
`Code/experiment/ERRATA.md` mục E4); mức biến thiên và phương pháp tổng hợp được mô tả trong
`Paper/LaTeX/main.tex` §5.3 và §6.1 (bootstrap 2.000 lần lặp, kiểm định Wilcoxon ghép cặp).

## 3. Thực hiện lại toàn bộ thực nghiệm (khi có đủ dữ liệu, thời gian và tài nguyên)

Yêu cầu: corpus HAFC thật (không công khai — chỉ nhóm và giảng viên có quyền truy cập theo giấy
phép HAFC, xem `Industrial_Evaluation/Confirmation/`), Ollama với `qwen3-embedding:0.6b`, và tùy
chọn Claude Code CLI nếu muốn tái lập đúng nhánh sinh/chấm câu trả lời bằng Claude.

```bash
graphify update --root $EXP_CORPUS_DIR                         # dựng lại đồ thị gọi hàm
python run.py retrieve --config B0,B1,B1f,B2,B3                # truy hồi 5 cấu hình
python run.py answer --claude --model <model>                  # sinh câu trả lời (hoặc bỏ --claude để chạy cục bộ)
python run.py judge --claude --model <model>                   # chấm tham chiếu
python analysis.py                                              # bảng kết quả, kiểm định thống kê
```

Không có corpus thật, dùng `examples/oss-demo/` để chạy cùng pipeline ở quy mô nhỏ (xem mục 1).

## Bảng đối chiếu kết luận chính

| Kết luận | Bảng/hình | Dữ liệu nguồn | Lệnh hoặc tệp kiểm chứng | Trạng thái |
|---|---|---|---|---|
| RQ1: đơn vị hàm/lớp cải thiện symbol recall +0,140 (qwen3) | `Paper/LaTeX/main.tex` Table 2, §6.4 | `runs/2026-12-05-80q-qwen3-claude/retrieval.jsonl` | `python reproduce.py` (mục report) | Đã kiểm chứng |
| RQ2: B3 − B1f = +0,050 symbol recall (qwen3), chưa vững qua phân tích theo cụm | `Paper/LaTeX/main.tex` Table 3 | như trên | `python reproduce.py`; `analysis.py` | Đã kiểm chứng, kết luận là "chưa đủ bằng chứng" (không phải kết quả âm bị giấu) |
| RQ2 ở tầng câu trả lời: B3 − B1f không phân biệt được (cả hai lượt) | `Paper/LaTeX/main.tex` Table 6, §6.7 | `runs/2026-12-05-80q-qwen3-claude/`, `runs/2026-12-15-regen-isolated/` | `python reproduce.py runs/<lượt>` (mục human/kappa) | Đã kiểm chứng |
| RQ3: giảm 77 giây/nhiệm vụ, chưa có ý nghĩa thống kê (n=6) | `Paper/LaTeX/main.tex` Table 7 | `runs/2026-11-30-80q-mxbai-human-grading-final/user_study.csv` | `analysis.py` (phần user study) | Đã kiểm chứng; kết quả thăm dò, không phải kết luận hiệu quả đã xác lập |
| 11 dòng câu trả lời bị gán nhầm câu hỏi ở lượt chính | `Code/experiment/ERRATA.md` mục E2 | `runs/2026-12-05-80q-qwen3-claude/answers.jsonl` | đọc tay + `grounding.py` | Đã kiểm chứng và sửa (lượt mới `2026-12-15-regen-isolated`) |

## Phân biệt mức độ bằng chứng

- **Đã kiểm chứng:** tính lại được từ dữ liệu thô bằng script trong repo, khớp số đã công bố.
- **Kết quả thăm dò:** cỡ mẫu nhỏ hoặc chưa qua hiệu chỉnh nhiều so sánh (ví dụ RQ3, n=6; phép
  chấm bằng chứng đủ, n=24) — không dùng làm kết luận chính, chỉ nêu làm tín hiệu.
- **Chưa tái lập được:** mốc thời gian "giao phiếu trắng" của hai lượt chấm mù cũ (xem
  `Code/experiment/ERRATA.md` mục E10) — không có hồ sơ gốc, không suy ra được từ dữ liệu hiện
  có; chỉ người chấm mù mới trả lời được.
- **Nội dung nghiên cứu dự kiến:** bộ câu hỏi độc lập với bộ phát triển; khảo sát hiện trạng mở
  rộng bằng phỏng vấn trực tiếp — liệt kê ở Future Work (`Paper/LaTeX/main.tex` §11).

Minh chứng cần hạn chế truy cập (corpus HAFC thật, phiếu chấm mù đã điền, khóa chấm mù) được ghi
rõ lý do bảo mật và lưu riêng — xem `Industrial_Evaluation/README.md` và `Paper/LaTeX/main.tex`
§9 (Data Availability).
