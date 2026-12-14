# IT5440 – Research Log
**Đề tài 5 · Chương 13:** LLM cho hiểu mã nguồn và phân tích chương trình  
**Hướng:** 5TT – Triển khai và đánh giá truy hồi dẫn hướng bởi call graph cho hỏi–đáp mã nguồn tại công ty Z (repo HAFT-Trucking)  
**Bài báo trung tâm:** P4 – Code Comprehensor (Ericsson, arXiv 2610.30016)  
**Cập nhật lần cuối:** 2026-11-16

> **Thay đổi 2026-11-11 → 11-16:** chuyển từ 5KH sang 5TT. Graphify là *công cụ*, không còn là corpus.
> Thực nghiệm mới nằm ở `../experiment/` (xem `experiment/README.md`, kết quả ở `experiment/results/REPORT.md`).
> Các mục 5KH bên dưới giữ lại làm lịch sử; `research/` cũ chỉ còn là bản chạy thử trên corpus Graphify.
>
> **RQ mới:**
> - RQ1: Trên repo công ty Z, Graphify (B2) so với RAG vector (B1) khác nhau thế nào về bằng chứng/độ đúng, theo loại câu hỏi?
> - RQ2: Seed vector + mở rộng theo độ gần trên call graph (B3) có tốt hơn từng cách riêng lẻ khi cùng ngân sách token?
> - RQ3: Dev công ty Z dùng công cụ thì thời gian, độ đúng, mức hài lòng thay đổi ra sao so với cách làm hiện tại?
>
> **Nhật ký 5TT**
> - 11-15: snapshot HAFT-Trucking commit `7ffab7d` (151 file .py/.ts/.tsx, ~27k dòng, bỏ test/docs); dựng graph Graphify 1682 node / 5343 cạnh (7 s, không LLM).
> - 11-15: viết pipeline `experiment/` (B0 BM25, B1 RAG chunk, B1f dense theo hàm, B2 Graphify, B3 hybrid), cùng ngân sách 3000 token, chạy cục bộ; 21 test pytest.
> - 11-15: bộ câu hỏi pilot 32 câu (locate/behavior/trace/impact × 8), đáp án vàng lấy từ đọc + grep mã, chưa được dev công ty duyệt.
> - 11-15: kết quả truy hồi pilot: sym_recall B0 0.50, B1 0.53, B1f 0.73, B2 0.54, **B3 0.78** (B3 > B1 p=0.0003; B3 > B1f p=0.04).
> - 11-16: sinh câu trả lời (qwen2.5-coder:3b), LLM-judge tham khảo (llama3.1:8b), bảng chấm mù cho người.

---

## Mục tiêu nghiên cứu

So sánh hai hướng tiếp cận hiểu mã nguồn ở quy mô kho lớn:

| Hướng | Công cụ | Đặc điểm |
|---|---|---|
| **Graph-based** | Graphify | Tree-sitter AST → knowledge graph, không dùng embedding |
| **RAG vector** | mxbai-embed-large + FAISS | Embedding toàn bộ file → retrieval theo cosine similarity |

**Research Questions:**
- RQ1: Graph retrieval có duy trì semantic recall tốt hơn RAG vector khi mã nằm sâu trong ngữ cảnh dài?
- RQ2: Tài liệu phân cấp từ call graph có cải thiện faithfulness câu trả lời?
- RQ3: Community detection ảnh hưởng như thế nào đến độ chính xác hỏi–đáp?

---

## Nhật ký công việc

### ✅ [2026-11-10] Clone & khảo sát repo Graphify
**Đã làm:** Clone `https://github.com/Graphify-Labs/graphify` về  
`D:\project_thac_si\nguyen-ly-ky-thuat-ptich-chuong-trinh\graphify\`  
**Mục đích:** Dùng làm corpus thực nghiệm và công cụ graph-based retrieval chính  
**Kết quả:** 15 module chính, ~40 ngôn ngữ được hỗ trợ qua tree-sitter AST

---

### ✅ [2026-11-10] Đọc đề cương IT5440 → xác định đề tài
**Đã làm:** Convert `IT5440-NguyenlyvaKythuatPTCT.2026.pdf` → `IT5440-NguyenlyvaKythuatPTCT.2026.md`  
**Mục đích:** Nắm rõ nội dung Chương 13, ánh xạ 4 bài báo vào tính năng Graphify  
**Kết quả:** Graphify ánh xạ trực tiếp vào Paper 4 (Code Comprehensor – Ericsson), Paper 2 (Semantic Recall)

---

### ✅ [2026-11-10] Cài đặt Ollama portable
**Đã làm:**  
- Download `ollama-windows-amd64.zip` v0.40.16 → giải nén vào `graphify/ollama/`  
- Pull model `qwen2.5-coder:3b` (1.9 GB) – chat/code understanding  
- Pull model `mxbai-embed-large` (669 MB) – embedding cho RAG baseline  
- Tạo `start-ollama.bat` (khởi động server, dùng `%~dp0` portable)  
- Tạo `pull-models.bat` (tự check server + pull models, không hardcode path)  

**Mục đích:**  
- `qwen2.5-coder:3b` → LLM backend cho Graphify extract docs + Q&A  
- `mxbai-embed-large` → tạo embedding vector cho baseline RAG  

**Cách dùng:**
```
Lần đầu:  pull-models.bat   (tải ~2.6 GB, 1 lần duy nhất)
Hàng ngày: start-ollama.bat  (bật server)
API:       http://127.0.0.1:11434
```

---

## Việc đang làm

### ✅ [2026-11-10] Task 1 – Tạo Test set QA
**Đã làm:** Tạo `research/qa_dataset.json` — 50 câu hỏi ground-truth từ kho mã Graphify  
**Mục đích:** Dữ liệu đánh giá cho cả 3 hệ: Graphify graph retrieval, RAG vector, baseline grep.  
Mỗi câu có: `id`, `level`, `question`, `answer` (ground truth), `source` (file/dòng), `keywords`  

**Phân bổ:**
- L1 – 15 câu: fact lookup (hàm X trả về gì, file nào chứa Y, giá trị hằng số Z)
- L2 – 20 câu: reasoning (tại sao làm vậy, luồng gọi từ A đến B, cơ chế hoạt động)
- L3 – 15 câu: semantic/architecture (so sánh graph vs RAG, thiết kế hệ thống, tradeoff)

**Nguồn ground truth:** đọc trực tiếp từ `build.py`, `cluster.py`, `analyze.py`, `detect.py`,
`extract.py`, `serve.py`, `report.py`, `benchmark.py`, `ARCHITECTURE.md`, `README.md`, `BENCHMARKS.md`

---

### ✅ [2026-11-10] Task 2 – Baseline RAG vector
**Đã làm:** Tạo `research/rag_baseline.py` — pipeline RAG vector hoàn chỉnh  
**Mục đích:** Hệ so sánh với Graphify graph retrieval; dùng embedding thay vì đồ thị cấu trúc  

**Thiết kế:**
- Chunk: 60 dòng / chunk, overlap 10 dòng → giữ ngữ cảnh liên tục
- Embed: `mxbai-embed-large` via Ollama API → vector 1024 chiều
- Index: FAISS `IndexFlatIP` (cosine sau L2-normalize) — exact search, không xấp xỉ
- Retrieve: top-5 chunks theo cosine similarity
- Answer: `qwen2.5-coder:3b` đọc context + trả lời
- Metric đo nhanh: `keyword_recall` = % keyword ground-truth xuất hiện trong chunks được retrieve

**Corpus:** toàn bộ `.py` và `.md` trong `graphify/` (trừ tests, __pycache__, ollama, research)

**Cách chạy:**
```bash
# Bước 1: build index (chạy 1 lần, tốn ~30-60 phút do embed từng chunk)
python research/rag_baseline.py build

# Bước 2: đánh giá toàn bộ 50 câu → lưu vào rag_results.json
python research/rag_baseline.py eval

# Hỏi đơn lẻ
python research/rag_baseline.py ask "What does cluster() return?"
```

### ✅ [2026-11-10] Task 3 – Pipeline đo semantic recall / faithfulness
**Đã làm:** Tạo `research/eval_pipeline.py` — framework đo đầy đủ 3 metric  
**Mục đích:** Đánh giá khách quan Graphify vs RAG vector trên cùng 50 câu QA  

**Ba metric được đo:**

| Metric | Mô tả | Cách tính |
|---|---|---|
| `keyword_recall@k` | % keyword ground-truth xuất hiện trong top-k retrieved | count(kw in retrieved) / total_kw |
| `source_hit@k` | File nguồn ground-truth có trong top-k retrieved không | 0 hoặc 1 |
| `faithfulness` | Câu trả lời có đúng với ground truth không | LLM-as-judge: 0/1/2 |

**Báo cáo kết quả:** theo từng level (L1/L2/L3) và tổng thể (ALL)

**Cách chạy:**
```bash
# Sau khi có rag_results.json và graphify_results.json
python research/eval_pipeline.py run

# In bảng tóm tắt
python research/eval_pipeline.py summary

# So sánh 2 file kết quả bất kỳ
python research/eval_pipeline.py compare rag_results.json graphify_results.json
```

---

## Cấu trúc thư mục
```
graphify/
├── ollama/                       ← Ollama portable (v0.40.16)
│   ├── ollama.exe
│   ├── models/                   ← qwen2.5-coder:3b (1.9GB), mxbai-embed-large (669MB)
│   ├── start-ollama.bat          ← bật server hàng ngày
│   └── pull-models.bat           ← cài lần đầu (tự check server)
├── research/                     ← code thực nghiệm
│   ├── qa_dataset.json           ✅ 50 câu QA ground-truth (L1×15, L2×20, L3×15)
│   ├── rag_baseline.py           ✅ RAG vector pipeline (FAISS + mxbai + qwen)
│   ├── eval_pipeline.py          ✅ Đo kw_recall@k, src_hit@k, faithfulness
│   ├── rag_index.faiss           ← (sinh ra sau khi chạy build)
│   ├── rag_chunks.json           ← (sinh ra sau khi chạy build)
│   ├── rag_results.json          ← (sinh ra sau khi chạy eval)
│   ├── graphify_results.json     ← (cần tạo: chạy Graphify rồi format lại)
│   └── eval_report.json          ← (sinh ra sau khi chạy eval_pipeline.py run)
├── IT5440-NguyenlyvaKythuatPTCT.2026.md
└── RESEARCH_LOG.md               ← file này
```

## Bước tiếp theo
```
1. Bật Ollama: start-ollama.bat
2. Build RAG index: python research/rag_baseline.py build  (~30-60 phút)
3. Chạy RAG eval:  python research/rag_baseline.py eval
4. Cài graphify CLI + chạy graphify extract . --backend ollama
5. Viết graphify_query_runner.py để lấy kết quả Graphify → graphify_results.json
6. So sánh: python research/eval_pipeline.py run
```
