# Ví dụ mã nguồn mở chạy được (oss-demo)

Ví dụ nhỏ để người ngoài chạy **toàn bộ pipeline truy hồi bằng chứng** (graph → đơn vị → retrieval → metric →
`REPORT.md`) **không cần corpus HAFC và không cần Claude**. Đây chỉ là ví dụ minh họa quy trình; số liệu
ở đây **không** phải kết quả của nghiên cứu (8 câu, corpus nhỏ, đáp án vàng chưa qua dev duyệt).

| Tệp | Nội dung |
|---|---|
| `corpus/` | Bản sao 15 tệp `experiment/*.py` (mã của chính nhóm, chụp ngày 2026-12-08) + `graphify-out/graph.json` (257 node, 628 cạnh) |
| `questions.json` | 8 câu (2 locate, 2 behavior, 2 trace, 2 impact), cùng định dạng `data/questions.json`; `gold_symbols` lấy bằng đọc/grep mã + `goldtools.py where`, **không** lấy từ cạnh graph |
| (ghi chú) | Comment trong `corpus/` là bản chụp ngày 2026-12-08 và còn cách nói về thời điểm khai báo giả thuyết mà `ERRATA.md` đã đính chính (là khai báo hậu nghiệm); **không sửa ở đây** để giữ nguyên `ctx_tokens` và `expected_*` |
| `run_demo.py` | Đặt `EXP_CORPUS_DIR`, `EXP_QUESTIONS_PATH`, `EXP_RESULTS_DIR`, `EXP_CACHE_DIR` rồi chạy `goldtools.py check` → `run.py retrieve` → `report.py`, ghi `retrieval_summary.json` |
| `expected_retrieval_summary.json` | Kết quả mong đợi (trung bình metric + `sym_recall` từng câu, mỗi cấu hình) |
| `expected_REPORT.md` | `REPORT.md` mong đợi (cột latency phụ thuộc máy, không so) |

## Chạy

Cài đặt như `experiment/README.md` (venv + `requirements.txt` + Graphify). Chạy trong `experiment/`:

```bash
# Không cần Ollama: chỉ B0 (BM25) và B2 (Graphify)
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --offline --check

# Có Ollama + embedding qwen3-embedding:0.6b: thêm B1, B1f, B3
ollama pull qwen3-embedding:0.6b
.venv/Scripts/python -X utf8 examples/oss-demo/run_demo.py --check

# Kiểm thử tự động (B1/B1f/B3 tự SKIP khi không có Ollama)
.venv/Scripts/python -m pytest -q tests/test_oss_demo.py
```

Không có `--offline` thì script tự kiểm tra Ollama (`OLLAMA_HOST`) có model `EXP_EMBED_MODEL`; không có thì chỉ
chạy B0/B2. Kết quả ghi vào `examples/oss-demo/out/` (hoặc `--out <thư mục>`), gồm `retrieval.jsonl`,
`REPORT.md`, `retrieval_summary.json`, `cache/` (embedding). `--check` in `CHECK PASS` khi mọi số khớp
`expected_retrieval_summary.json` (sai số 0,001).

Chạy tay từng bước (tương đương, PowerShell):

```powershell
$env:EXP_CORPUS_DIR="$PWD\examples\oss-demo\corpus"
$env:EXP_QUESTIONS_PATH="$PWD\examples\oss-demo\questions.json"
$env:EXP_RESULTS_DIR="$PWD\examples\oss-demo\out"
$env:EXP_CACHE_DIR="$PWD\examples\oss-demo\out\cache"
.venv\Scripts\python -X utf8 goldtools.py check
.venv\Scripts\python -X utf8 run.py retrieve --configs B0,B2      # thêm ,B1,B1f,B3 nếu có Ollama
.venv\Scripts\python -X utf8 report.py
```

Dựng lại graph (không cần LLM, vài giây): `cd examples/oss-demo/corpus; ..\..\..\.venv\Scripts\graphify update .`
— phải chạy **trong** thư mục corpus để `source_file` trong graph là đường dẫn tương đối (`units.py`, …).

## Kết quả mong đợi (2026-12-08, graphify 0.9.105, `qwen3-embedding:0.6b` qua Ollama)

| Cấu hình | sym_recall | all_found | file_recall | ctx_precision | MRR | hit@1 | hit@5 |
|---|---|---|---|---|---|---|---|
| B0 BM25 (chunk) | 0.827 | 0.625 | 0.865 | 0.204 | 0.692 | 0.500 | 1.000 |
| B1 Dense (chunk) | 0.827 | 0.625 | 0.865 | 0.198 | 0.917 | 0.875 | 1.000 |
| B1f Dense (hàm/lớp) | 0.873 | 0.625 | 0.896 | 0.105 | 0.812 | 0.750 | 1.000 |
| B2 Graphify | 0.681 | 0.500 | 0.865 | 0.128 | 0.493 | 0.375 | 0.625 |
| B3 Hybrid | 0.894 | 0.750 | 0.938 | 0.108 | 0.812 | 0.750 | 1.000 |

B0 và B2 tất định (không phụ thuộc mô hình). B1/B1f/B3 phụ thuộc embedding: đổi model/backend
(`EXP_EMBED_MODEL`, `EXP_EMBED_BACKEND`) hoặc phiên bản Ollama khác có thể làm lệch số, khi đó `--check` báo FAIL
cho các cấu hình dense — đó là khác biệt môi trường, không phải lỗi pipeline.

Với 8 câu, khoảng tin cậy rất rộng (ví dụ B0: [0.63, 0.97]); không rút ra kết luận so sánh từ ví dụ này.
