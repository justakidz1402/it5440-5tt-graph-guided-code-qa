# Thực nghiệm IT5440 – Đề tài 5TT

Truy hồi mã nguồn dẫn hướng bởi call graph cho hỏi–đáp về mã doanh nghiệp.
Bài báo trung tâm: *Code Comprehensor* (Ericsson, arXiv 2610.30016). Nhóm hiện thực hướng
"future work" của bài: dùng độ gần trên call graph để dẫn hướng truy hồi (B3), không huấn luyện mô hình.

## Thiết kế

| Mã | Cấu hình | Đơn vị bằng chứng |
|---|---|---|
| B0 | BM25 (tách định danh snake/camel) | chunk 40 dòng, chồng 10 |
| B1 | RAG vector (mxbai-embed-large) | chunk 40 dòng |
| B1f | Vector trên đơn vị hàm/lớp (ablation: chỉ đổi độ chi tiết) | hàm/lớp |
| B2 | Graphify nguyên bản: seed từ khóa + BFS + thứ tự file-first | hàm/lớp |
| B3 | **Đề xuất**: 5 seed vector → mở rộng 2 bước trên call graph (Graphify `_bfs`) → điểm = α·cos + (1−α)·max_seed(cos_seed·γ^hop) | hàm/lớp |

Mọi cấu hình: cùng corpus ghim commit, cùng ngân sách **3000 token** ngữ cảnh, cùng bộ ước lượng token,
cùng mô hình trả lời `qwen2.5-coder:3b` (temperature 0, seed 42, num_ctx 8192), chạy **cục bộ** qua Ollama
(mã công ty không rời máy). Tham số B3 (α=0.5, γ=0.5, 5 seed, 2 bước) cố định trước, **không tinh chỉnh**
trên bộ câu hỏi; độ nhạy chỉ được báo cáo.

**Metric bằng chứng** (`metrics.py`): một đơn vị "bao phủ" một symbol vàng khi cùng file và chứa dòng đầu của symbol.
`sym_recall` (tỉ lệ symbol vàng có trong ngữ cảnh), `all_found`, `file_recall`, `ctx_precision` (tỉ lệ token liên quan),
`mrr`, `hit@k`, token, độ trễ. Kiểm định Wilcoxon theo cặp, khoảng tin cậy bootstrap 95%.

**Câu trả lời.** Hai người chấm độc lập theo thang 0/1/2 trên hai CSV riêng. Công cụ ghép điểm
theo mã dòng ngẫu nhiên và tính Cohen’s Kappa trọng số tuyến tính. LLM-judge (`llama3.1:8b`) chỉ là
tín hiệu tham khảo. Xem [quy trình chấm mù](docs/human-protocols.md) và
[đặc tả thiết kế v2](../docs/superpowers/specs/2026-11-24-blind-grading-v2-design.md).

## Cấu trúc

```
experiment/
  config.py        tham số (ghi vào manifest mỗi lần chạy)
  units.py         đơn vị hàm/lớp (từ graph + ast) và chunk; đóng gói theo ngân sách token
  retrievers.py    B0, B1, B1f, B2, B3
  metrics.py       metric bằng chứng, bootstrap, Wilcoxon, kappa
  goldtools.py     tra symbol theo dòng; kiểm tra đáp án vàng
  run.py           retrieve | answer | judge | sheet | kappa | sensitivity | manifest
  report.py        sinh results/REPORT.md
  data/questions.json   80 câu gốc (4 loại × 20), gold ở trạng thái DRAFT
  corpus/COMMIT    commit được ghim; corpus/code là bản chỉ-mã-nguồn (không test, không docs)
  tests/           pytest
  docs/            hướng dẫn khảo sát, user study, chấm điểm
```

## Chạy lại từ đầu

Chạy trong thư mục `experiment/` của bản sao nghiên cứu cô lập, với `results/` mới và
`cache/` riêng. Bản sao cần có corpus và graph đã ghim cùng bộ câu hỏi gốc. Giữ kết quả
pilot và các bảng chấm đã phát. Chỉ gọi Ollama cục bộ qua `http://127.0.0.1:11434`.
Gold DRAFT cần doanh nghiệp duyệt trước khi dùng để kết luận chính thức.

```bash
# 1. Môi trường (một lần)
python -m venv ../.venv && ../.venv/Scripts/python -m pip install -e ../graphify faiss-cpu rank-bm25 scipy pytest
ollama pull mxbai-embed-large && ollama pull qwen2.5-coder:3b && ollama pull llama3.1:8b

# 2. Corpus ghim commit (đã làm; làm lại khi đổi commit)
git -C ../HAFT-Trucking archive <commit> | tar -x -C corpus/haft
#    sao chép src/, web/src/, gps_density/ (.py .ts .tsx, bỏ test) vào corpus/code
../.venv/Scripts/graphify update corpus/code      # dựng graph, không cần LLM, ~7 s

# 3. Kiểm thử + chạy
../.venv/Scripts/python -m pytest -q tests
../.venv/Scripts/python goldtools.py check
../.venv/Scripts/python run.py manifest
../.venv/Scripts/python run.py retrieve
../.venv/Scripts/python run.py answer          # có thể dừng và chạy tiếp
../.venv/Scripts/python run.py judge
../.venv/Scripts/python run.py sheet           # khi đã xác minh đủ 400 câu trả lời
../.venv/Scripts/python run.py sensitivity
../.venv/Scripts/python report.py              # -> results/REPORT.md
```

## Chấm mù và ghép điểm

Xem [lượt thực nghiệm đã xác minh trên 80 câu](runs/2026-11-23-80-questions/README.md).

- Điều phối viên gửi riêng `results/grader_1.csv` và `results/grader_2.csv`. Mỗi người chỉ
  sửa cột `score` và `note`. Điều phối viên giữ riêng `results/grading_key.json`.
- Khi thu đủ hai bảng, chạy `python run.py kappa --final`. Báo cáo
  `results/grading_report.json` ghi độ bao phủ, đồng thuận quan sát, ma trận 3×3 và Kappa.
  Dùng `python run.py kappa` để kiểm tra độ bao phủ trong lúc thu điểm.
- Chỉ đưa mã, kiểm thử và tài liệu tái sử dụng vào commit. Giữ corpus sao chép, câu trả lời,
  các CSV, khóa ánh xạ, mô hình và bản sao lưu của lượt chạy trong bản sao cô lập.

## Thêm câu hỏi

1. Đọc/grep mã, ghi vị trí `file:dòng` của các hàm liên quan.
2. `python goldtools.py where src/gps_density/x.py:120 ...` để lấy khóa symbol.
3. Thêm vào `data/questions.json` (`id`, `type`, `lexical`, `question`, `answer`, `gold_symbols`).
4. `python goldtools.py check` và `pytest`.
5. **Không** lấy đáp án vàng từ cạnh của graph (tránh thiên vị B2/B3); dev công ty Z duyệt rồi đóng băng v1.0.
