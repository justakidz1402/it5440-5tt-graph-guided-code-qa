# Thực nghiệm IT5440 – Đề tài 5TT

Truy hồi mã nguồn dẫn hướng bởi đồ thị quan hệ mã (vô hướng, gồm call graph) cho hỏi–đáp về mã doanh nghiệp (HAFT-Trucking, công ty HAFC).
Bài báo trung tâm: *Code Comprehensor* (Ericsson, arXiv 2610.30016). Nhóm hiện thực hướng
"future work" của bài: dùng độ gần trên đồ thị quan hệ mã (quan hệ trong `config.B3_RELATIONS`) để dẫn hướng truy hồi (B3), không huấn luyện mô hình.

## Thiết kế

| Mã | Cấu hình | Đơn vị bằng chứng |
|---|---|---|
| B0 | BM25 (tách định danh snake/camel) | chunk 40 dòng, chồng 10 |
| B1 | RAG vector (embedding của lượt, xem bảng dưới) | chunk 40 dòng |
| B1f | Vector trên đơn vị hàm/lớp (ablation: chỉ đổi độ chi tiết) | hàm/lớp |
| B2 | Graphify nguyên bản: seed từ khóa + BFS + thứ tự file-first | hàm/lớp |
| B3 | **Đề xuất**: 5 seed vector → mở rộng 2 bước trên đồ thị quan hệ mã vô hướng (Graphify `_bfs`, `B3_RELATIONS`) → điểm = α·cos + (1−α)·max_seed(cos_seed·γ^hop) | hàm/lớp |

Mọi cấu hình: cùng corpus ghim commit `7ffab7da…` (`corpus/COMMIT`), cùng ngân sách **3000 token** ngữ cảnh
(ước lượng 4 ký tự/token), cùng prompt `run.ANSWER_PROMPT`. Tham số B3 (α=0.5, γ=0.5, 5 seed, 2 bước) cố định
trước, **không tinh chỉnh** trên bộ câu hỏi; độ nhạy (`run.py sensitivity`) là phân tích thăm dò.

**Metric bằng chứng** (`metrics.py`): một đơn vị "bao phủ" một symbol vàng khi cùng file và chứa dòng đầu của
symbol. `sym_recall`, `all_found`, `file_recall`, `ctx_precision`, `mrr`, `hit@k`, token, độ trễ; Wilcoxon
theo cặp, bootstrap CI 95%.

**Câu trả lời.** Hai người chấm độc lập, thang 0/1/2, phiếu mù riêng; ghép theo mã dòng ngẫu nhiên, Cohen's
Kappa trọng số tuyến tính. LLM-judge chỉ là tín hiệu tham khảo. Quy trình người tham gia (khảo sát, chấm mù,
user study RQ3): [`docs/human-protocols.md`](docs/human-protocols.md). Nguồn gốc từng tệp (máy/AI/người):
[`docs/data-provenance.md`](docs/data-provenance.md).

## Lượt chính và mô hình thực tế từng lượt

**Lượt chính:** [`runs/2026-12-05-80q-qwen3-claude/`](runs/2026-12-05-80q-qwen3-claude/README.md) — bất biến,
mọi số liệu báo cáo lấy từ đây; κ = 0,9326 (400/400 cặp).

| Lượt (`runs/`) | Câu | Embedding (B1/B1f/B3) | Trả lời | LLM-judge | Người chấm |
|---|---|---|---|---|---|
| `2026-12-05-80q-qwen3-claude` (**chính**) | 80 | `qwen3-embedding:0.6b` (Ollama) | Claude qua `claude_bridge.py` (tệp chỉ ghi "claude", **phiên bản không ghi lại**) | Claude, chấm mù | 2 người, κ 0,9326 |
| `2026-11-30-80q-mxbai-human-grading-final` | 80 | `mxbai-embed-large` | Claude Sonnet | Claude Opus | 2 người, κ 0,8846; user study RQ3 |
| `2026-11-28-80q-claude` | 80 | `mxbai-embed-large-v1` (sentence-transformers) | Claude Sonnet | Claude Opus | — |
| `2026-11-25-80q-qwen` | 80 (`REPORT.md`/`manifest.json` trong thư mục **cũ**, ghi 32 câu, tạo 15/11) | `mxbai-embed-large` | `qwen2.5-coder:3b` (Ollama, cục bộ) | `llama3.1:8b` | — |
| `2026-11-23-80-questions` | 80 | `mxbai-embed-large` | — (chỉ retrieval) | — | — |

Điểm của các lượt **không được ghép** với nhau (ngữ cảnh khác nhau). `CHAT_MODEL`/`JUDGE_MODEL` trong
`config.py` (`qwen2.5-coder:3b`/`llama3.1:8b`) là mặc định cho nhánh Ollama, **không** sinh ra lượt chính.

### Mã công ty có rời máy không

| Bước | Chạy ở đâu | Mã HAFC rời máy? |
|---|---|---|
| Dựng graph (Graphify), embedding, retrieval, metric, sheet, kappa, linkcheck, report | Cục bộ (Ollama `127.0.0.1:11434`) | Không |
| Trả lời + judge bằng Claude (`claude_bridge.py`, `ask.py --claude`) — **nhánh của lượt chính** | Anthropic | **Có**: prompt chứa mã đã truy hồi. Cần văn bản HAFC đồng ý (P0-2d) |
| Trả lời + judge bằng Ollama (`run.py answer`/`judge`) — phương án thay thế | Cục bộ | Không |

## Dữ liệu có trong gói và cái gì kiểm tra lại được

- **Corpus** (`corpus/code`, 151 tệp `.py/.ts/.tsx` của HAFT-Trucking) là **mã độc quyền của HAFC**; chỉ có
  trong repo nội bộ, không nằm trong gói công khai. Graph nằm trong corpus:
  `corpus/code/graphify-out/graph.json` (`config.GRAPH_PATH`). (Tệp `experiment/graphify-out/graph.json` là
  đồ thị của chính mã thực nghiệm, không phải corpus.) Nếu nhận corpus riêng, đặt
  `EXP_CORPUS_DIR=<thư mục corpus>`; graph phải ở `<thư mục corpus>/graphify-out/graph.json`.
- **Có trong gói:** mã thực nghiệm, `data/questions.json`, toàn bộ `runs/<run_id>/` (retrieval, câu trả lời,
  judge, phiếu chấm, khóa, báo cáo, hash liên kết), giao thức và tài liệu trong `docs/`.
- **Không cần corpus, không cần Ollama/Claude:** tính lại κ từ phiếu chấm, dựng lại toàn bộ bảng của
  `REPORT.md` từ các tệp `.jsonl` (`reproduce.py`).
- **Cần corpus:** `linkcheck.py` (dựng lại 400 ngữ cảnh/prompt, so hash), chạy lại retrieval.
- **Cần thêm Ollama/Claude:** sinh lại câu trả lời/judge; Claude không tất định nên chỉ tái lập được quy
  trình, không tái lập từng chữ.

## Cài đặt

```bash
cd experiment
python -m venv ../.venv
../.venv/Scripts/python -m pip install -r requirements.txt
../.venv/Scripts/python -m pip install -e ../graphify      # Graphify cục bộ, commit 5eedffa (v0.9.105)
../.venv/Scripts/python -m pytest -q tests                  # không cần Ollama/Claude
```

(Linux/macOS: `../.venv/bin/python`.) Graphify chỉ cần cho B2/B3 và dựng graph; `reproduce.py` không cần.

## Kiểm tra nhanh một lượt đã đóng băng (người ngoài chạy được)

```bash
../.venv/Scripts/python reproduce.py                                   # mặc định lượt chính
../.venv/Scripts/python reproduce.py runs/2026-11-30-80q-mxbai-human-grading-final
```

`reproduce.py` sao chép thư mục lượt sang thư mục tạm (không ghi gì vào `runs/`), rồi in PASS/FAIL/SKIP:

1. `kappa` — tính lại κ từ `grader_*_result.csv` + `grading_key.json`, so với `grading_report.json`;
2. `report: <mục>` — dựng lại `REPORT.md` bằng `report.py`, so từng mục với bản lưu (mục user study không được in
   khi thư mục lượt không có `user_study.csv`);
3. `linkcheck` — nếu có corpus: dựng lại 400 ngữ cảnh, kiểm tra chuỗi câu hỏi→ngữ cảnh→câu trả lời→phiếu chấm
   và so hash với `linkage.jsonl`; không có corpus thì SKIP kèm lý do.

Kết quả 2026-12-08 trên lượt chính: **12 PASS, 0 FAIL, 0 SKIP** (κ = 0,9326; 400/400 cặp khớp hash).
Lượt 30/11: κ, câu trả lời, chấm, user study, linkcheck PASS; các bảng retrieval FAIL vì `REPORT.md` lưu
được sinh từ retrieval khác `retrieval.jsonl` đã lưu trữ (xem README của lượt đó) — đúng loại lệch mà công
cụ cần phát hiện.

## Ví dụ mã nguồn mở chạy được (không cần corpus HAFC, không cần Claude)

[`examples/oss-demo/`](examples/oss-demo/README.md): corpus là bản sao mã thực nghiệm của nhóm (15 tệp `.py`)
kèm graph Graphify, 8 câu hỏi (2 mỗi loại) và kết quả mong đợi. B0/B2 chạy không cần Ollama; B1/B1f/B3 cần
Ollama với embedding đã cấu hình.

```bash
../.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --offline --check   # B0, B2 -> CHECK PASS
../.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --check             # + B1, B1f, B3 nếu có Ollama
```

Biến môi trường dùng thêm: `EXP_QUESTIONS_PATH` (mặc định `data/questions.json`), `EXP_CACHE_DIR` (mặc định
`cache/`). Kiểm thử: `tests/test_oss_demo.py`.

## Chạy lại toàn bộ (cần corpus)

Lệnh chạy trong `experiment/`. Đặt `EXP_RESULTS_DIR` để ghi vào thư mục mới, **không** ghi đè `results/`.

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `EXP_RESULTS_DIR` | `results/` | Nơi ghi mọi tệp của lượt |
| `EXP_CORPUS_DIR` | `corpus/code` | Corpus ghim commit (graph ở `graphify-out/graph.json` bên trong) |
| `EXP_EMBED_MODEL` / `EXP_EMBED_BACKEND` | `qwen3-embedding:0.6b` / `ollama` | Embedding của lượt chính |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Ollama cục bộ |
| `EXP_CHAT_MODEL` / `EXP_JUDGE_MODEL` | `qwen2.5-coder:3b` / `llama3.1:8b` | Chỉ cho nhánh Ollama |

```bash
export EXP_RESULTS_DIR=$PWD/results-rerun        # PowerShell: $env:EXP_RESULTS_DIR="$PWD\results-rerun"
PY=../.venv/Scripts/python

# 0. Mô hình + graph [cục bộ]
ollama pull qwen3-embedding:0.6b
../.venv/Scripts/graphify update corpus/code      # chỉ khi dựng lại graph (~7 s, không cần LLM)

# 1. Kiểm tra + retrieval [cục bộ]
$PY -m pytest -q tests && $PY goldtools.py check
$PY run.py manifest
$PY run.py retrieve                               # -> retrieval.jsonl (400 cặp)
$PY run.py sensitivity                            # -> b3_sensitivity.jsonl (thăm dò)

# 2a. Trả lời + judge bằng Claude [GỬI MÃ RA NGOÀI — cần HAFC đồng ý] (nhánh của lượt chính)
$PY claude_bridge.py export-answers ../work/answers 20
#    mỗi lô answer_XX.json do một subagent Claude Code trả lời, chỉ dựa vào prompt,
#    ghi answer_XX.out.json dạng {"Q|CFG": "câu trả lời"}
$PY claude_bridge.py import-answers ../work/answers <tên-model-chính-xác>
$PY claude_bridge.py export-judge ../work/judge 8 #    chấm mù: không có tên cấu hình
#    subagent ghi judge_XX.out.json dạng {"r_..": 0|1|2}
$PY claude_bridge.py import-judge ../work/judge <tên-model-chính-xác>

# 2b. Hoặc thay 2a bằng Ollama [cục bộ]
ollama pull qwen2.5-coder:3b && ollama pull llama3.1:8b
$PY run.py answer && $PY run.py judge

# 3. Chấm mù của người [cục bộ + người chấm], xem docs/human-protocols.md §2
$PY run.py sheet                                  # grader_1.csv, grader_2.csv, grading_key.json
#    gửi riêng từng phiếu; lưu bản trả về thành grader_N_result.csv (không ghi đè bản gửi)
$PY run.py kappa --final                          # -> grading_report.json

# 4. Báo cáo + đóng băng [cục bộ]
$PY report.py                                     # -> REPORT.md
#    tạo runs/<run_id>/: chép mọi tệp của EXP_RESULTS_DIR + data/questions.json, thêm run_id vào manifest
$PY linkcheck.py runs/<run_id>                    # -> linkage.jsonl, linkage_report.json
$PY reproduce.py runs/<run_id>
```

Ghi **tên + phiên bản model Claude** khi `import-*` (lượt chính không ghi, xem `docs/data-provenance.md`).

## Cấu trúc

```
experiment/
  config.py         tham số (ghi vào manifest mỗi lần chạy); đường dẫn corpus/graph/results
  units.py          đơn vị hàm/lớp (từ graph + ast) và chunk; đóng gói theo ngân sách token
  retrievers.py     B0, B1, B1f, B2, B3
  metrics.py        metric bằng chứng, bootstrap, Wilcoxon, kappa
  goldtools.py      tra symbol theo dòng; kiểm tra đáp án vàng
  run.py            retrieve | answer | judge | sheet | kappa | userstudy | sensitivity | manifest
  claude_bridge.py  thay Ollama bằng Claude (subagent Claude Code) cho answer/judge
  ask.py            công cụ hỏi–đáp cho dev (dùng trong user study RQ3); --claude gửi mã ra ngoài
  linkcheck.py      kiểm tra liên kết bằng chứng bằng hash
  report.py         sinh REPORT.md
  reproduce.py      kiểm tra một lượt đã đóng băng: kappa, REPORT, linkcheck -> PASS/FAIL/SKIP
  requirements.txt  phiên bản thư viện đã ghim
  data/questions.json  80 câu (4 loại × 20), gold v1.0
  corpus/COMMIT     commit được ghim; corpus/code: bản chỉ-mã-nguồn + graphify-out/graph.json (nội bộ HAFC)
  cache/            embedding đã tính (tránh gọi lại Ollama cho tài liệu)
  runs/<run_id>/    lượt đã đóng băng, bất biến
  tests/            pytest
  docs/             giao thức người tham gia, nguồn gốc dữ liệu, kế hoạch, báo cáo
```

## Thêm câu hỏi

1. Đọc/grep mã, ghi vị trí `file:dòng` của các hàm liên quan.
2. `python goldtools.py where src/gps_density/x.py:120 ...` để lấy khóa symbol.
3. Thêm vào `data/questions.json` (`id`, `type`, `lexical`, `question`, `answer`, `gold_symbols`).
4. `python goldtools.py check` và `pytest`.
5. **Không** lấy đáp án vàng từ cạnh của graph (tránh thiên vị B2/B3); dev HAFC duyệt rồi đóng băng phiên bản mới.
