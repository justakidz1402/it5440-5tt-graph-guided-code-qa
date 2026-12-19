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
(ước lượng 4 ký tự/token), cùng prompt `run.ANSWER_PROMPT`. Tham số B3 (α=0.5, γ=0.5, 5 seed, 2 bước) không đổi
từ manifest pilot 15/11 (ba manifest 15/11, 28/11, 05/12 cùng giá trị) và **không tinh chỉnh** trên bộ câu hỏi;
chưa có bằng chứng độc lập rằng giá trị này được chốt trước dữ liệu của lượt chính. Độ nhạy (`run.py sensitivity`)
là phân tích thăm dò.

**Metric bằng chứng** (`metrics.py`): một đơn vị "bao phủ" một symbol vàng khi cùng file và chứa dòng đầu của
symbol. `sym_recall`, `all_found`, `file_recall`, `ctx_precision`, `mrr`, `hit@k`, token, độ trễ; Wilcoxon
theo cặp, bootstrap CI 95%.

**Câu trả lời.** Hai người chấm độc lập, thang 0/1/2, phiếu mù riêng; ghép theo mã dòng ngẫu nhiên, Cohen's
Kappa trọng số tuyến tính. LLM-judge chỉ là tín hiệu tham khảo. Quy trình người tham gia (khảo sát, chấm mù,
user study RQ3): [`docs/human-protocols.md`](docs/human-protocols.md). Lượt sinh lại 15/12/2026 (hai người chấm lại xong và đóng băng ngày 16/12/2026) có README riêng: [`runs/2026-12-15-regen-isolated/README.md`](runs/2026-12-15-regen-isolated/README.md); đính chính ở [`ERRATA.md`](ERRATA.md) (E8). Nguồn gốc từng tệp (máy/AI/người):
[`docs/data-provenance.md`](docs/data-provenance.md).

## Lượt chính và mô hình thực tế từng lượt

**Lượt chính:** [`runs/2026-12-05-80q-qwen3-claude/`](runs/2026-12-05-80q-qwen3-claude/README.md) — bất biến,
mọi số liệu báo cáo lấy từ đây; κ = 0,9326 (400/400 cặp).

| Lượt (`runs/`) | Câu | Embedding (B1/B1f/B3) | Trả lời | LLM-judge | Người chấm |
|---|---|---|---|---|---|
| `2026-12-05-80q-qwen3-claude` (**chính**) | 80 | `qwen3-embedding:0.6b` (Ollama) | Claude qua `claude_bridge.py` (tệp chỉ ghi "claude"; **phiên bản không ghi lúc chạy**, nhóm khai báo sau ngày 14/12/2026, xem dưới) | Claude, chấm mù | 2 người, κ 0,9326 |
| `2026-11-30-80q-mxbai-human-grading-final` | 80 | `mxbai-embed-large` | Claude Sonnet | Claude Opus | 2 người, κ 0,8846; user study RQ3 |
| `2026-11-28-80q-claude` | 80 | `mxbai-embed-large-v1` (sentence-transformers) | Claude Sonnet | Claude Opus | — |
| `2026-11-25-80q-qwen` | 80 (`REPORT.md`/`manifest.json` trong thư mục **cũ**, ghi 32 câu, tạo 15/11) | `mxbai-embed-large` | `qwen2.5-coder:3b` (Ollama, cục bộ) | `llama3.1:8b` | — |
| `2026-11-23-80-questions` | 80 | `mxbai-embed-large` | — (chỉ retrieval) | — | — |

Tên model của lượt chính (`claude-sonnet-5` trả lời, `claude-opus-5.5` chấm) là **khai báo sau của nhóm** (14/12/2026, có trong bản nộp `7ed615d`; ghi vào `manifest.json` ở commit `8ea835c` ngày 15/12), không phải ID gọi CLI và không kiểm chứng được từ dữ liệu lượt; xem `ERRATA.md` E1.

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
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip install -e ../graphify      # Graphify cục bộ, commit 5eedffa (v0.9.105)
.venv/Scripts/python -m pytest -q tests                  # không cần Ollama/Claude
```

Bộ test có 3 test tự bỏ qua (skip) khi không có Ollama đang chạy cùng model nhúng
(`test_oss_demo.py`, hai test trong `test_pipeline.py`). Tệp mẫu `tests/fixtures/claude_real_probe.json` (đầu ra
`claude_bridge.py probe --sanitize` ngày 15/12/2026, `public_scan` 0 phát hiện) đã được chép vào repo, nên test dùng
tệp này chạy được mà không cần gọi Claude. Skip không phải lỗi; số test thay đổi khi
thêm test hoặc bật fixture, nên tài liệu này không ghi số cứng: chạy `pytest -q` để xem.

Môi trường ảo `.venv/` tạo ngay trong `experiment/` (đã nằm trong `.gitignore`); phiên bản thư viện lấy từ
`requirements.txt`. (Linux/macOS: `.venv/bin/python`.) Graphify chỉ cần cho B2/B3 và dựng graph;
`reproduce.py` không cần.

**Trước khi push, chạy `python reproduce.py` và chỉ push khi 0 FAIL.** Các đính chính biết thêm sau khi đóng
băng một lượt nằm ở [`ERRATA.md`](ERRATA.md), không nằm trong `runs/*`.

## Kiểm tra nhanh một lượt đã đóng băng (người ngoài chạy được)

```bash
.venv/Scripts/python reproduce.py                                   # mặc định lượt chính
.venv/Scripts/python reproduce.py runs/2026-11-30-80q-mxbai-human-grading-final
```

`reproduce.py` sao chép thư mục lượt sang thư mục tạm (không ghi gì vào `runs/`), rồi in PASS/FAIL/SKIP:

1. `kappa` — tính lại κ từ `grader_*_result.csv` + `grading_key.json`, so với `grading_report.json`;
2. `report: <mục>` — dựng lại `REPORT.md` bằng `report.py`, so từng mục với bản lưu (mục user study không được in
   khi thư mục lượt không có `user_study.csv`);
3. `linkcheck` — nếu có corpus: dựng lại 400 ngữ cảnh, kiểm tra chuỗi câu hỏi→ngữ cảnh→câu trả lời→phiếu chấm
   và so hash với `linkage.jsonl`; không có corpus thì SKIP kèm lý do.

**Phạm vi:** `reproduce.py` được viết và kiểm với lượt 05/12 trở về sau; kết quả 12 PASS dưới đây chỉ áp
dụng cho lượt chính. Lượt cũ hơn không bảo đảm 0 FAIL (xem bên dưới và README của từng lượt).

Kết quả 2026-12-08 trên lượt chính: **12 PASS, 0 FAIL, 0 SKIP** (κ = 0,9326; 400/400 cặp khớp hash).
Kiểm lại 15/12/2026 sau khi sửa `reproduce.py` (chạy trên bản sao, không ghi vào `runs/`): vẫn 12 PASS, 0 FAIL.
Lượt 30/11: κ, câu trả lời, chấm, user study, linkcheck PASS; các bảng retrieval FAIL vì `REPORT.md` lưu
được sinh từ retrieval khác `retrieval.jsonl` đã lưu trữ (xem README của lượt đó) — đúng loại lệch mà công
cụ cần phát hiện.

## Ví dụ mã nguồn mở chạy được (không cần corpus HAFC, không cần Claude)

[`examples/oss-demo/`](examples/oss-demo/README.md): corpus là bản sao mã thực nghiệm của nhóm (15 tệp `.py`)
kèm graph Graphify, 8 câu hỏi (2 mỗi loại) và kết quả mong đợi. B0/B2 chạy không cần Ollama; B1/B1f/B3 cần
Ollama với embedding đã cấu hình.

```bash
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --offline --check   # B0, B2 -> CHECK PASS
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --check             # + B1, B1f, B3 nếu có Ollama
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
PY=.venv/Scripts/python

# 0. Mô hình + graph [cục bộ]
ollama pull qwen3-embedding:0.6b
.venv/Scripts/graphify update corpus/code      # chỉ khi dựng lại graph (~7 s, không cần LLM)

# 1. Kiểm tra + retrieval [cục bộ]
$PY -m pytest -q tests && $PY goldtools.py check
$PY run.py manifest
$PY run.py retrieve                               # -> retrieval.jsonl (400 cặp)
$PY run.py sensitivity                            # -> b3_sensitivity.jsonl (thăm dò)

# 2a. Trả lời + judge bằng Claude [GỬI MÃ RA NGOÀI — cần HAFC đồng ý] (nhánh của lượt chính)
#    mỗi prompt một lời gọi `claude -p` riêng với các cờ giảm nạp ngữ cảnh (claude_cli.py; mức cô lập
#    chưa kiểm chứng đầy đủ; xem kết quả probe 15/12 bên dưới); khoá (câu hỏi, cấu hình) do mã ghi
$PY claude_bridge.py answer ../work/answers <tên-model-chính-xác>   # -> answers_raw.jsonl (chạy tiếp được)
$PY claude_bridge.py import-answers ../work/answers  # từ chối nếu context_hash/prompt_hash lệch khoá
$PY claude_bridge.py judge ../work/judge <tên-model-chính-xác>      # chấm mù: không có tên cấu hình
$PY claude_bridge.py import-judge ../work/judge      # từ chối nếu answer_hash lặp lại không khớp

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

**Luồng sinh bằng Claude.** Bản mã ngày 15/12/2026 của `claude_bridge.py` gọi mỗi prompt một lần qua `claude_cli.py`
(`claude -p`, có cờ giảm nạp ngữ cảnh: không công cụ, không MCP, không lưu phiên, cwd là thư mục tạm rỗng). Lượt 05/12
dùng luồng subagent cũ, nên các mô tả "subagent" ở trên và trong `runs/2026-12-05-*` là lịch sử, không mô tả mã hiện tại.
Luồng mới đã chạy một lượt sinh lại ngày 15/12/2026 (`runs/2026-12-15-regen-isolated/`, có điểm người và đóng băng ngày 16/12/2026; tên "isolated" chỉ là nhãn, mức cô lập chưa kiểm chứng đầy đủ); xem README riêng của lượt và `ERRATA.md` E8.

- **`--bare` / `--no-bare`** (cho `answer` và `judge`): `--bare` bỏ hook, bộ nhớ tự động và nạp `CLAUDE.md`, nhưng chỉ
  dùng được với `ANTHROPIC_API_KEY`. Không đặt cờ nào thì mã tự bật `--bare` khi có biến này (và in cảnh báo); đặt
  `--no-bare` để tự quyết. Giá trị thực dùng được ghi vào `claude_run_meta.json` (`bare`, `bare_setting`,
  `cli_version`, cờ); `import-*` chỉ thêm model đã thấy, không ghi đè phần này.
- **`probe MODEL [--out DIR] [--sanitize]`**: một lời gọi không có mã HAFC, hỏi mô hình xem nó còn thấy gì trong ngữ cảnh.
  Với `--out DIR`, `probe_report.json` và `probe_raw_stdout.json` là **PRIVATE** (có thể chứa văn bản bộ nhớ, đường dẫn,
  trạng thái git): không đưa vào repo hay bản công khai. Chỉ `claude_real_probe.json` (do `--sanitize` tạo, giá trị chữ đã
  che) được chép vào `tests/fixtures/`, và chỉ sau khi chạy `public_scan.py` trên tệp đó.
- **Kết quả probe thật 15/12/2026** (CLI 2.1.334, model khai báo `claude-sonnet-5-5`; `model_reported` gồm
  `claude-haiku-5-5`, là model phụ trợ của CLI, và `claude-sonnet-5-5`): `isolated_cleanly = False`, vì mô hình từ chối
  chép ngữ cảnh nên phép thử sentinel **không kết luận được**. Số token đầu vào khoảng 1.013 (cache) + 4, không phải hàng
  nghìn token như khi `CLAUDE.md`, bộ nhớ hay skill được nạp; từ đó suy ra các tệp này nhiều khả năng không được nạp.
  Đây là **suy luận từ số token, không phải bảo đảm**, nên chưa viết "đã cô lập hoàn toàn" ở đâu cả. Lần probe này chạy
  với `bare = false` (`bare_setting = auto (ANTHROPIC_API_KEY)`).
- **Phép kiểm thứ hai `question_alignment`** (`grounding.py`, chạy trong `linkcheck.py`): đối chiếu câu trả lời với *văn bản
  câu hỏi* để bắt ca khớp ngữ cảnh của câu hỏi khác mà phép cũ (theo ngữ cảnh) bỏ sót. Số cờ: 41/400 (lượt 05/12), 42/400
  (lượt 28/11), 56/400 (lượt 25/11). Giới hạn: phép này được thiết kế **sau khi đã biết** 11 ca sai gán; nhiều cờ là dương
  tính giả (câu trả lời ngắn, hoặc "ngữ cảnh không có…"); chưa có độ đặc hiệu ở các lượt khác; 30 cờ ngoài 11 ca của lượt
  05/12 chưa ai đọc tay. Vì vậy chỉ là cảnh báo, không dùng làm cổng chặn. `claude_bridge.py` in thêm cờ này dưới nhãn
  riêng "cảnh báo thứ hai".
- **Chấm lại** (`regrade.py sheet`): hạt giống ngẫu nhiên được lưu trong khóa mã mù; khóa và `--seed` **không công bố**
  và không đưa vào bản công khai.

Tên model Claude là tham số bắt buộc của `answer`/`judge` và được ghi vào từng dòng, kèm model mà CLI báo về (`model_reported`); lượt chính 05/12 không ghi lúc chạy (chỉ có khai báo sau của nhóm), xem `docs/data-provenance.md`. `linkcheck.py` ghi thêm mục `grounding` (phép cũ và `question_alignment`; chỉ cảnh báo) vào `linkage_report.json`.

## Cấu trúc

```
experiment/
  config.py         tham số (ghi vào manifest mỗi lần chạy); đường dẫn corpus/graph/results
  units.py          đơn vị hàm/lớp (từ graph + ast) và chunk; đóng gói theo ngân sách token
  retrievers.py     B0, B1, B1f, B2, B3
  metrics.py        metric bằng chứng, bootstrap, Wilcoxon, kappa
  goldtools.py      tra symbol theo dòng; kiểm tra đáp án vàng
  run.py            retrieve | answer | judge | sheet | kappa | userstudy | sensitivity | manifest
  claude_bridge.py  thay Ollama bằng Claude cho answer/judge (mỗi prompt một lời gọi claude -p cô lập)
  claude_cli.py     lời gọi claude -p dùng chung (cờ: không công cụ, không MCP, không lưu phiên; cô lập chưa kiểm chứng đầy đủ; xem probe 15/12)
  grounding.py      cảnh báo câu trả lời khớp ngữ cảnh cấu hình/câu hỏi khác hơn ngữ cảnh của chính nó
  ask.py            công cụ hỏi–đáp cho dev (dùng trong user study RQ3); --claude gửi mã ra ngoài;
                    tự ghi nhật ký pilot JSONL (--user U<n> = mã người dùng mã hóa (bút danh), --log, --no-log, --log-answer, --rate)
  pilot.py          lõi hỏi–đáp dùng chung + nhật ký pilot; summary / export / reindex (chỉ mục tăng dần)
  pilot_web.py      giao diện web cục bộ (127.0.0.1) cho pilot HAFC; xem docs/HUONG-DAN-HAFC.md
  linkcheck.py      kiểm tra liên kết bằng chứng bằng hash (không chạy trực tiếp trên lượt đóng băng: ghi đè linkage_report.json)
  regrade.py        dụng cụ chấm lại: tạo phiếu mù (có dòng mồi) và tính điểm; khóa mã mù lưu riêng, không đưa vào bản công khai
  check_consistency.py  máy dò số/ngày/câu lệch so với bộ số chuẩn (docs/report/su-that-chuan.md); đọc .md/.docx/.pdf
                    (PDF cần `pypdf`, tùy chọn); luật ở consistency_rules.json
  public_scan.py    máy quét trước khi làm bản công khai (khóa, email, đường dẫn, tệp nội bộ); chỉ báo, không ghi tệp
  fill_placeholders.py  điền số liệu thật vào token {{khóa}} của báo cáo/slide từ lượt sinh lại (không dùng cho docs/hafc)
  fill_schema.json  lược đồ khóa token cho fill_placeholders.py
  report.py         sinh REPORT.md
  reproduce.py      kiểm tra một lượt đã đóng băng: kappa, REPORT, linkcheck -> PASS/FAIL/SKIP
  requirements.txt  phiên bản thư viện đã ghim
  data/questions.json  80 câu (4 loại × 20), gold v1.0
  corpus/COMMIT     commit được ghim; corpus/code: bản chỉ-mã-nguồn + graphify-out/graph.json (nội bộ HAFC)
  cache/            embedding đã tính (tránh gọi lại Ollama cho tài liệu)
  runs/<run_id>/    lượt đã đóng băng, bất biến
  tests/            pytest
  docs/             giao thức người tham gia, nguồn gốc dữ liệu, kế hoạch, báo cáo
    HUONG-DAN-HAFC.md   hướng dẫn pilot cho người dùng HAFC (dùng pilot.py / pilot_web.py)
  ../docs/hafc/     mẫu văn bản gửi HAFC (thư đính chính, phiếu phân công, biên bản…) và bộ dựng; chờ HAFC ký
  ERRATA.md         đính chính sau khi đóng băng các lượt (không sửa runs/*)
```

## Thêm câu hỏi

1. Đọc/grep mã, ghi vị trí `file:dòng` của các hàm liên quan.
2. `python goldtools.py where src/gps_density/x.py:120 ...` để lấy khóa symbol.
3. Thêm vào `data/questions.json` (`id`, `type`, `lexical`, `question`, `answer`, `gold_symbols`).
4. `python goldtools.py check` và `pytest`.
5. **Không** lấy đáp án vàng từ cạnh của graph (tránh thiên vị B2/B3); dev HAFC duyệt rồi đóng băng phiên bản mới.
