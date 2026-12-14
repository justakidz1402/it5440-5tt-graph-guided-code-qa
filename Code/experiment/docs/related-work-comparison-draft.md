# So sánh công trình liên quan (bản nháp) — B1f/B3 với RepoHyper, GraphCoder, cAST, RepoGraph, Code Comprehensor

*Bản nháp ngày 2026-12-07, **đã kiểm chứng toàn văn ngày 2026-12-08** (xem mục 0), phục vụ mục P0-4b trong `ke-hoach-dat-A-2026-12-07.md` (Chương 2 mới + sửa câu khoảng
trống ở §1.2). Đã đưa vào `bao-cao-cuoi/bao-cao-cuoi.md` §1.2 và Chương 2.*


## 0. Kiểm chứng toàn văn (2026-12-08)

Sáu bài đã được đọc toàn văn từ HTML arXiv (tự trích văn bản, không qua công cụ tóm tắt). Chưa đọc được hình
(Fig. 1 LARGER, Fig. 3 RepoHyper) và bản PDF ACL của cAST (đã đọc bản arXiv v2).

| Khẳng định trong bản nháp | Kết quả |
|---|---|
| RepoHyper Bảng 4/§6.3 có biến thể không huấn luyện | **Đúng, có sắc thái**: chú thích Bảng 4 ghi "re-rank inside extracted sub-graph using cosine similarity". Chỉ dòng (2) kNN + Exhausted Search là hoàn toàn không huấn luyện (Acc@3 Easy/Hard 62,35/42,88, so với kNN 60,15/40,74). Pattern Search khai phá mẫu từ tập train. §3.3 ghi xếp lại bằng khoảng cách embedding "underperformed" |
| RepoGraph 2 bước 26,00 vs 27,33 | **Đúng**, nhưng 27,33 nằm ở Bảng 1, không phải Bảng 4. 1 bước làm phẳng = 29,67; 2 bước tóm tắt = 28,67 |
| cAST +4,3 Recall@5, +2,67 Pass@1 | **Đúng**, nhưng là mức tốt nhất. Recall tăng 1,8–4,3 tùy retriever |
| GraphCoder γ=0,1, h=5, l=20 | **Đúng**. Phụ lục Fig. 9: γ tối ưu thay đổi theo tác vụ (0,5 với API-level Java) |

Hai bài 2026 gần nhất (đã đọc toàn văn):

| Công trình | Nhiệm vụ | Đồ thị | Seed / mở rộng | Huấn luyện | Đơn vị | Dữ liệu | Chỉ số | Khác B1f/B3 |
|---|---|---|---|---|---|---|---|---|
| **Chinthareddy 2026** (arXiv 2601.08773) | Hỏi–đáp NL về kiến trúc/truy vết mã | Có hướng, nút = kiểu Java (mức lớp), cạnh injects/extends/implements, **không có calls** (Phụ lục C.1, Bảng 13) | top-10 chunk vector (1000 ký tự) → lấy lớp → mở successor/predecessor (thực tế 1 bước, Listing 2); **không xếp hạng**, ghép rồi cắt (Alg. 1) | Không | Chunk ký tự + trích đoạn file lân cận | 3 repo Java mã nguồn mở, mỗi repo 15 câu, tổng 45 câu (§7) | Đúng/Một phần/Sai do người chấm, **không mù, 1 người** (§11.1) | Gần nhất về nhiệm vụ. Không có ablation giữ nguyên đơn vị. Trên ThingsBoard, đồ thị **hòa** baseline vector (14/14), tức giá trị đồ thị phụ thuộc bộ câu hỏi |
| **LARGER** (Hu et al. 2026, arXiv 2605.16352) | Định vị file/symbol cho coding agent; thêm Codebase QA | Đa đồ thị có kiểu (thư mục/file/lớp/hàm; contains, imports, invokes, inheritance…), cạnh có độ tin cậy ω, cụm Leiden (Phụ lục E) | Neo = kết quả **grep** của agent (không dùng embedding), lân cận K bước, lọc ω ≥ 0,5, top-10 (Eq. 11–13) | Không (bản "Tuned" chọn tham số theo oracle) | File | LocBench, MuLocBench (Python), SWE-Atlas QA: 124 câu NL trên 11 repo mã nguồn mở Py/Go/TS/C | Acc@k, Recall@k; QA chấm bằng **LLM-judge** | Seed từ vựng thay vì embedding. Đơn vị file. Ablation chỉ bật/tắt đồ thị (MuLocBench), không chạy trên QA |

**Hệ quả cho câu khoảng trống.** Các vế "không huấn luyện + hỏi–đáp NL + mở rộng đồ thị" (Chinthareddy) và
"hỏi–đáp NL có TypeScript" (SWE-Atlas QA trong LARGER) đều đã có người làm. Câu khoảng trống ở mục 3 được thu hẹp
lại thành bản dưới đây (đã dùng trong `bao-cao-cuoi.md` §1.2):

> Các công trình gần nhất đã cho thấy mở rộng đồ thị không huấn luyện có ích cho hỏi–đáp ngôn ngữ tự nhiên về
> mã: Chinthareddy (2026) trên ba repo Java mã nguồn mở, 45 câu, một người chấm; LARGER (Hu et al., 2026) trên
> SWE-Atlas QA, dùng LLM-judge. Tuy nhiên, trong phạm vi đã khảo sát, chúng tôi chưa thấy đánh giá nào đáp ứng
> đồng thời hai điều kiện. (i) Có ablation **giữ nguyên model nhúng và đơn vị hàm/lớp, chỉ bỏ đồ thị**, để tách
> đóng góp của độ chi tiết đơn vị khỏi giá trị của đồ thị. Ở hai bài trên, đơn vị cố định là chunk hoặc file,
> nên không tách được. (ii) Thực hiện trên một repo Python/TypeScript **nội bộ** của doanh nghiệp, với câu hỏi
> do lập trình viên công ty duyệt và **chấm mù bởi hai người**. Đóng góp chỉ giới hạn ở tổ hợp đánh giá này.
> Các thành phần phương pháp (seed embedding, mở rộng k bước, trọng số suy giảm theo số bước) đều đã có trong
> công trình trước.

Chưa đọc (ghi rõ phạm vi): RANGER (2509.25257), SWE-QA (2509.14635), CoReQA (2501.03447).

**Nguồn đã đọc và mức độ tin cậy (đọc trước khi dùng):**

| Công trình | Nguồn đã đọc | Ghi chú |
|---|---|---|
| Code Comprehensor | PDF cục bộ `DetaiTieuluan20261.5440/Detai5.Chapter13/2610.30016v2.pdf`, trích toàn văn bằng `pdftotext` | Đọc trực tiếp toàn bộ văn bản (§I–§VIII + tài liệu tham khảo). Bảng số bị vỡ bố cục khi trích, số trong bảng cần đối chiếu lại với PDF. |
| RepoHyper | arXiv abs + HTML v4 (`arxiv.org/html/2403.06095v4`) | Đọc qua công cụ WebFetch: công cụ này **tóm tắt** trang bằng một mô hình nhỏ, không trả nguyên văn. Số mục và số liệu cần đối chiếu PDF trước khi đưa vào báo cáo cuối. |
| GraphCoder | arXiv abs + HTML v2 (`arxiv.org/html/2406.07003v2`) | Như trên (WebFetch, dạng tóm tắt). |
| cAST | Trang ACL Anthology (thông tin xuất bản, tóm tắt) + arXiv HTML v2 (`arxiv.org/html/2506.15655v2`) cho phương pháp/đánh giá | Số mục (§) lấy theo bản arXiv v2, **chưa đối chiếu** với bản PDF trên ACL Anthology (số trang 8106–8116). |
| RepoGraph | arXiv abs + HTML v2 (`arxiv.org/html/2410.14684v2`) | Như trên (WebFetch, dạng tóm tắt). |

Không có nguồn nào bị lỗi tải. Tuy vậy, với bốn bài lấy qua WebFetch, mọi con số/số mục dưới đây là “theo bản tóm
tắt của công cụ đọc web” và phải kiểm lại trên PDF gốc trước khi nộp.

Ký hiệu cấu hình của nhóm (để đọc bảng):
- **B1** — dense RAG trên chunk cố định 40 dòng.
- **B1f** — dense RAG, cùng model nhúng, nhưng đơn vị = một symbol (hàm/lớp).
- **B3** — nhúng 1190 đơn vị symbol, lấy top-5 theo cosine làm seed, BFS 2 bước trên đồ thị quan hệ mã **vô hướng**
  (cạnh `calls`, `indirect_call`, `inherits`, `method`, `references`, `uses`, do Graphify/tree-sitter dựng), điểm =
  0,5·cosine + 0,5·max_seed(sim_seed · 0,5^hops), xếp vào ngân sách ~3000 token. Không huấn luyện.
- Bối cảnh: hỏi–đáp ngôn ngữ tự nhiên trên một repo công ty (Python/TypeScript, 151 tệp, ~27k LOC), 80 câu (locate /
  behavior / trace / impact), chỉ số symbol recall…, câu trả lời do Claude sinh, chấm mù bởi người.

---

## 1. Bảng so sánh

| Công trình | Nhiệm vụ | Biểu diễn đồ thị (mức, loại cạnh) | Cơ chế truy hồi / xếp hạng | Có huấn luyện không | Đơn vị truy hồi | Dữ liệu / benchmark | Chỉ số | Khác biệt với B1f/B3 |
|---|---|---|---|---|---|---|---|---|
| **RepoHyper** (Phan et al., 2024) | Code completion mức repository (truy hồi ngữ cảnh + sinh tiếp mã) (§4.1) | Repo-level Semantic Graph (RSG): nút = hàm/method, lớp, và một nút “script” cho phần còn lại của mỗi tệp; 5 loại quan hệ: Import, Invoke, Ownership, Encapsulate, Class Hierarchy, mỗi loại có cặp chiều thuận/nghịch (§3.1) | Search: mã chưa hoàn chỉnh được nhúng (UniXCoder/CodeT5+), kNN lấy K=3 nút neo; Expand: BFS độ sâu D (cấu hình báo cáo D=4, tối đa M=1000 nút), “Exhausted” hoặc “Pattern Search” (chỉ đi theo mẫu đường đi khai phá từ tập huấn luyện); Refine: link prediction bằng GraphSAGE (§3.2–3.3, §4.3) | **Có**: GraphSAGE + đầu tuyến tính huấn luyện trên nhãn ngữ cảnh vàng của RepoBench-R (§3.3, §4.3); Pattern Search cũng dựa vào dữ liệu huấn luyện | Nút RSG (hàm/lớp/script); số nút đưa vào prompt chọn động theo giới hạn ngữ cảnh (§3) | RepoBench-R, RepoBench-P (Python), XF-F/XF-R (§4.1) | acc@k (truy hồi), EM, CodeBLEU (sinh) (§4.2) | Gần B3 nhất về khung “seed nhúng → BFS trên đồ thị mức symbol”. Khác: truy vấn là **mã dở dang** chứ không phải câu hỏi NL; xếp hạng bằng **mô hình học** (GNN); nhiệm vụ completion. Ablation Bảng 4 (§6.3) đã có biến thể không huấn luyện (kNN + mở rộng + xếp lại bằng cosine) ⇒ B3 **không** phải lần đầu thử seed-nhúng + BFS không huấn luyện |
| **GraphCoder** (Liu et al., 2024) | Code completion mức dòng và mức API (§5.1) | Code Context Graph (CCG): đa đồ thị có hướng **mức câu lệnh**, cạnh control-flow, control-dependence, data-dependence (§3.1) | Truy vấn = lát cắt CCG h bước quanh câu lệnh cần sinh (h=5, tối đa l=20 câu lệnh) (§4.3, §5.4.1); thô: độ tương tự chuỗi (bag-of-words Jaccard trong cấu hình chính); tinh: xếp lại bằng khoảng cách sửa đồ thị con có trọng số suy giảm theo khoảng cách γ^h (γ=0,1) (§4.3, §5.4.1) | **Không** (theo mô tả; LLM dùng như hộp đen, §4.4) | Cửa sổ dòng mã quanh một câu lệnh (khóa = lát cắt CCG của câu lệnh) (§4.2, §4.4) | RepoEval-Updated: 20 repo (10 Python, 10 Java), 8000 tác vụ (§5.1) | Code match (EM, edit similarity), identifier match (EM, F1) (§5.2) | Đồ thị dùng để **đo tương tự cấu trúc** giữa ngữ cảnh truy vấn và ứng viên, không phải để mở rộng từ seed sang mã liên quan. Đồ thị mức câu lệnh, trong tệp; B3 dùng đồ thị mức symbol, liên tệp. Ý tưởng chung: trọng số suy giảm theo khoảng cách (γ^h ↔ 0,5^hops) |
| **cAST** (Zhang et al., 2025) | RAG cho sinh mã: completion (RepoEval, CrossCodeEval) và sửa issue (SWE-bench Lite) (§3.1) | **Không có đồ thị**; dùng AST (tree-sitter) để cắt chunk, không mô hình hóa phụ thuộc giữa chunk (§2; mục Limitations) | Retriever dense có sẵn (BGE, GIST, Codesage…) trên chunk AST; chunking: tách nút lớn đệ quy, gộp nút anh em nhỏ, giới hạn theo số ký tự không phải khoảng trắng (2000) (§2, §4, Alg. 1) | **Không** | Chunk theo AST: một hàm vừa ngân sách thì nằm trọn một chunk; hàm quá lớn bị tách; nút anh em nhỏ bị gộp (§2) | RepoEval, CrossCodeEval, SWE-bench Lite; Python, Java, C#, TypeScript (§3.1, §A.6) | nDCG/Precision/Recall@5; Pass@1/@8; EM, ES, identifier match (§3.1) | Liên quan trực tiếp đến bước **B1 → B1f** (chunk dòng → đơn vị cú pháp), không liên quan đến lớp đồ thị của B3. B1f dùng đúng một symbol/đơn vị (không tách–gộp theo ngân sách ký tự); cAST không đo hỏi–đáp NL |
| **RepoGraph** (Ouyang et al., ICLR 2025) | Kỹ nghệ phần mềm AI: giải issue (SWE-bench Lite), thêm completion (CrossCodeEval) (§4.1, §5.3) | Nút **mức dòng mã**, phân loại “def” / “ref”; cạnh invoke (def→ref) và contain (def→thành phần bên trong); lọc bỏ lời gọi built-in/thư viện chuẩn/thư viện ngoài (§3.1) | Từ khóa tìm kiếm = hàm/lớp then chốt do framework/agent chọn (một từ khóa mỗi lần); lấy ego-graph k bước (k=1, 2) rồi làm phẳng hoặc cho LLM tóm tắt, chèn vào prompt hoặc làm action của agent (§3.2, §5.2) | **Không** (module cắm vào lúc suy luận, LLM có sẵn) | Đồ thị con k bước quanh một thực thể (dòng def/ref của hàm/lớp lân cận) | SWE-bench Lite; CrossCodeEval (tập Python, 2665 mẫu); chỉ Python (§4.1, §5.3, App. E) | Resolve rate, patch apply rate, chi phí; độ chính xác định vị tệp/hàm/dòng; EM/ES/F1 (§4.1, §5.1, §5.3) | Seed **không** chọn bằng embedding mà bằng tên do LLM/framework chỉ định; không có xếp hạng kết hợp điểm ngữ nghĩa với khoảng cách; nhiệm vụ là sửa issue. Ablation §5.2 (Bảng 4): 2 bước làm phẳng đạt 26,00, **kém hơn** baseline Agentless 27,33 (baseline ở **Bảng 1**); 1 bước làm phẳng 29,67 — cần nhắc khi biện luận chọn 2 bước cho B3 |
| **Code Comprehensor** (Roychowdhury et al., 2026) — bài neo | Hiểu repository: truy hồi text↔code và hỏi–đáp qua Master Agent (§I-A, §III, §V-A) | CodeGraph: nút = tệp, method (và lớp với ngôn ngữ hướng đối tượng); cạnh “invokes”, duyệt BFS/DFS theo cả hai chiều qua API (§IV-A) | CodeContrast (dual-encoder kiểu CLIP, InfoNCE đa dương) truy hồi text→code; Master Agent (MCP) sau đó gọi CodeGraph agent lấy “hierarchy” của các method đã truy hồi và CodeScribe agent lấy tài liệu (§III, §IV-E). Hướng tương lai: dùng CodeGraph làm thêm một modality để truy hồi “theo độ gần của nút trong đồ thị chứ không chỉ truy hồi ngữ nghĩa” (§VIII) | **Có**: huấn luyện CodeContrast (4×A100, ~24 giờ); sinh tài liệu CodeScribe bằng LLM (OpenCV ~48 giờ, ~3.200 USD; Repo-A ~8 ngày, “a few thousand USD”) (§V-D) | Method (chữ ký + đoạn mã giới hạn) (§IV-E.1) | OpenCV (~1,2M LOC C/C++) và Repo-A độc quyền (>5M LOC C) (§V-B) | Top-K accuracy, Recall@K cả hai chiều (§IV-E.5); RAGAS Answer Correctness, Faithfulness cho Master Agent (§V-A, §V-F) | B3 hiện thực một **phiên bản không huấn luyện** của ý tưởng §VIII (độ gần trên đồ thị tham gia xếp hạng). Khác: không có tài liệu sinh bởi LLM, không có encoder huấn luyện; Python/TypeScript thay vì C/C++; repo nhỏ hơn nhiều (~27k LOC so với 1,2M–5M LOC); đánh giá bằng câu hỏi dev thật + chấm mù thay vì câu hỏi tổng hợp + RAGAS |

---

## 2. Phân tích từng công trình

### 2.1 RepoHyper (arXiv 2403.06095)
B3 kế thừa gần như nguyên khung “Search-then-Expand” của RepoHyper: nhúng truy vấn, lấy một số nhỏ nút neo bằng kNN
(RepoHyper K=3, B3 top-5), rồi mở rộng bằng BFS trên đồ thị mà nút là hàm/lớp và cạnh gồm gọi hàm, kế thừa, sở hữu
(§3.1–3.2). Quan trọng: ablation Bảng 4 (§6.3) đã có các biến thể **không dùng link predictor**, trong đó ứng viên
trong đồ thị con được “xếp lại bằng cosine giữa truy vấn và nút” — tức là một phương án không huấn luyện gần với B3 đã
được đo; vì vậy nhóm **không được** tuyên bố seed-nhúng + BFS không huấn luyện là ý tưởng mới. Khác biệt thật sự:
(i) truy vấn của RepoHyper là đoạn mã dở dang (§3.2), của nhóm là câu hỏi ngôn ngữ tự nhiên của dev; (ii) điểm của B3
trộn cosine với độ gần có suy giảm theo số bước từ seed, còn RepoHyper xếp lại bằng cosine thuần (ablation) hoặc
GraphSAGE đã huấn luyện (§3.3); (iii) RepoHyper chỉ đánh giá Python trên RepoBench với acc@k/EM/CodeBLEU (§4), không
có điều kiện đối chứng tách “đơn vị symbol không đồ thị” như B1f.

### 2.2 GraphCoder (arXiv 2406.07003)
Thứ B3 chia sẻ với GraphCoder chủ yếu là nguyên tắc **trọng số suy giảm theo khoảng cách trên đồ thị**: GraphCoder
nhân chi phí sửa với γ^h(v, ỹ) (γ=0,1) (§4.3, §5.4.1), B3 nhân độ tương tự seed với 0,5^hops; cả hai đều không huấn
luyện (§4.4). Ngoài điểm đó, cách dùng đồ thị khác hẳn: GraphCoder dựng đồ thị **mức câu lệnh** (control flow,
control/data dependence, §3.1) để so sánh *hình dạng ngữ cảnh* của vị trí cần sinh với các đoạn mã tương tự trong
repo, còn B3 dùng đồ thị **mức symbol, liên tệp** để kéo thêm mã *có quan hệ* (gọi/bị gọi/kế thừa) với seed. Đơn vị
truy hồi của GraphCoder là cửa sổ dòng quanh câu lệnh (§4.2), nhiệm vụ là completion trên RepoEval-Updated (Python,
Java, §5.1) với EM/ES/identifier match (§5.2) — không có hỏi–đáp. Nên trích GraphCoder như ví dụ cho “đồ thị dùng
làm thước đo tương tự”, đối lập với “đồ thị dùng để mở rộng” của B3.

### 2.3 cAST (Findings of EMNLP 2025)
cAST là bằng chứng ngoài gần nhất cho bước **B1 → B1f** của nhóm: bài cho thấy chunk theo AST (giữ trọn đơn vị cú
pháp khi vừa ngân sách) tốt hơn chunk cố định theo dòng, ví dụ Recall@5 tới +4,3 điểm trên RepoEval (khoảng +1,8 đến +4,3 tùy retriever) và Pass@1 tới +2,67 trên
SWE-bench (đây là mức **tốt nhất**, không phải trung bình; Abstract, Bảng 1). Như vậy kết quả “phần lớn lợi ích đến từ đơn vị hàm/lớp” của nhóm **khớp hướng** với
cAST, và nên viết là “phù hợp với cAST” thay vì phát hiện mới. Khác biệt: cAST tách–gộp theo ngân sách 2000 ký tự
không phải khoảng trắng nên một chunk có thể là nửa hàm hoặc nhiều nút anh em gộp lại (§2, §4), còn B1f lấy đúng
một symbol; cAST không dùng quan hệ giữa chunk (mục Limitations) và không đánh giá hỏi–đáp NL (§3.1). cAST có
TypeScript trong CrossCodeEval (§A.6) nên không thể nói “chưa ai đánh giá trên TypeScript”.

### 2.4 RepoGraph (ICLR 2025, arXiv 2410.14684)
B3 chia sẻ với RepoGraph ý tưởng **lấy lân cận k bước quanh một thực thể mã** rồi đưa vào ngữ cảnh LLM, không huấn
luyện (§3.2). Khác biệt: (i) seed của RepoGraph là tên hàm/lớp do framework hoặc agent chọn (một từ khóa mỗi lần),
còn B3 chọn seed bằng embedding câu hỏi; (ii) RepoGraph đưa cả đồ thị con (làm phẳng hoặc tóm tắt), không xếp hạng
từng nút theo điểm kết hợp ngữ nghĩa–khoảng cách và không có ngân sách token cố định như B3; (iii) đồ thị mức dòng
def/ref với cạnh invoke/contain (§3.1), chỉ Python (App. E); (iv) nhiệm vụ là giải issue SWE-bench Lite và completion
CrossCodeEval (§4, §5.3). Ablation §5.2 (Bảng 4) cho thấy 2 bước làm phẳng (26,00) còn kém baseline Agentless (27,33, Bảng 1), trong khi
1 bước đạt 29,67 — đây là bằng chứng đối lập cần dẫn khi giải thích vì sao B3 vẫn dùng 2 bước (B3 có xếp hạng + ngân sách
nên nút xa bị lọc; nhưng nhóm chưa chạy ablation 1 bước vs 2 bước — nếu chưa có thì phải ghi là hạn chế).

### 2.5 Code Comprehensor (arXiv 2610.30016, bài neo)
Bài neo đã có call graph (CodeGraph, tree-sitter + NetworkX, duyệt BFS/DFS hai chiều, §IV-A) và Master Agent **đã**
gọi CodeGraph agent để lấy “hierarchy” của các method sau khi CodeContrast truy hồi (§III); vì vậy không nên viết
“truy hồi của Code Comprehensor hoàn toàn không dùng đồ thị” — chính xác hơn là *bước xếp hạng/truy hồi* thuần ngữ
nghĩa, còn đồ thị dùng để mở rộng/giải thích sau đó, và tác giả nêu việc để độ gần trên đồ thị dẫn hướng truy hồi là
hướng tương lai (§VIII). B3 kế thừa: call graph từ tree-sitter, đơn vị method, ý tưởng §VIII. B3 khác: không huấn
luyện encoder (CodeContrast cần 4×A100 ~24 giờ) và không sinh tài liệu bằng LLM (OpenCV ~3.200 USD) (§V-D); dữ liệu
Python/TypeScript ~27k LOC thay vì C/C++ 1,2M–5M LOC (§V-B), đúng chỗ bài tự nhận là hạn chế ngoại suy (§VII, §VIII);
đánh giá bằng câu hỏi do dev duyệt + chấm mù người thay vì câu hỏi tổng hợp + RAGAS (§V-A). Bài cũng tự nhận thiếu
ablation tách thành phần (§VII, Conclusion Validity) — B1f là ablation kiểu đó cho bối cảnh của nhóm. Lưu ý quy mô:
repo của nhóm nhỏ hơn ~40–180 lần, nên không thể nói B3 “thay thế” Code Comprehensor ở quy mô lớn.

*Lưu ý phụ:* `bao-cao-draft.md` §2 ghi “Top-1 text→code Repo-A tăng từ 67.5% (D2) lên 76.2% (D3)”. Văn bản §VI ghi
67,6% và Bảng I (theo bản trích) cho 67,46 → 76,18; nên kiểm lại và thống nhất một số khi sửa báo cáo.

---

## 3. Đề xuất viết lại câu khoảng trống (§1.2)

> Các công trình truy hồi theo đồ thị mã trước đây chủ yếu phục vụ sinh mã: RepoHyper và GraphCoder cho code
> completion, RepoGraph cho giải issue trên SWE-bench, cAST cho chunking trong RAG sinh mã; đơn vị, đồ thị và chỉ số
> của chúng (EM, Pass@1, resolve rate) gắn với nhiệm vụ sinh mã trên repo mã nguồn mở. Trong đó, kết hợp “seed bằng
> embedding + mở rộng BFS trên đồ thị mức hàm/lớp” đã xuất hiện ở RepoHyper (kể cả biến thể không huấn luyện trong
> ablation), và lợi ích của đơn vị cú pháp so với chunk dòng đã được cAST chỉ ra. Code Comprehensor hướng tới hỏi–đáp
> trên repo doanh nghiệp nhưng dựa vào encoder huấn luyện và tài liệu do LLM sinh, đánh giá trên C/C++, và để ngỏ
> việc dùng độ gần trên đồ thị cho truy hồi (§VIII).
>
> Đóng góp của đề tài vì vậy được giới hạn ở: một cấu hình **không huấn luyện** ghép các thành phần đã biết (seed
> embedding, mở rộng 2 bước trên đồ thị quan hệ mã, điểm trộn cosine với độ gần suy giảm theo số bước, ngân sách token
> cố định), được đánh giá cho **hỏi–đáp ngôn ngữ tự nhiên** trên một repo **Python/TypeScript công nghiệp**, với
> **ablation có đối chứng** — B1f giữ nguyên model nhúng và đơn vị symbol nhưng bỏ đồ thị — để tách ảnh hưởng của độ
> chi tiết đơn vị khỏi giá trị của đồ thị, cùng bộ câu hỏi do dev công ty duyệt và chấm mù bởi người. Trong phạm vi
> các công trình đã khảo sát (xem nhật ký tìm kiếm ở mục 4), chúng tôi chưa thấy đánh giá nào có đồng thời các điều
> kiện này; nhận định này không mở rộng ra ngoài phạm vi đã khảo sát.

*Ghi chú khi dùng:* tìm kiếm hôm nay đã thấy ít nhất hai công trình 2026 rất gần (Chinthareddy 2026, arXiv 2601.08773:
đồ thị từ AST + duyệt hai chiều cho câu hỏi kiến trúc/truy vết trên repo Java; Hu et al. 2026, arXiv 2605.16352
LARGER: neo từ vựng + mở rộng đồ thị cục bộ, có benchmark Codebase QA). Mới chỉ đọc tóm tắt — **phải đọc toàn văn
trước khi giữ câu “chưa thấy đánh giá nào có đồng thời các điều kiện này”**, và nên thêm hai bài này vào bảng ở mục 1.

---

## 4. Từ khóa và nhật ký tìm kiếm

### 4.1 Bảng từ khóa

| Nhóm khái niệm | Từ khóa tiếng Anh | Ghi chú |
|---|---|---|
| Nhiệm vụ | repository-level code question answering; codebase QA; code comprehension; repository understanding | Phân biệt với code completion / issue resolution |
| Truy hồi theo đồ thị | graph-based retrieval; code graph RAG; call graph expansion; ego-graph; k-hop neighborhood; semantic graph | |
| Seed + mở rộng | seed nodes; anchor nodes; search-expand; graph expansion from embedding seeds; lexical anchoring | |
| Đơn vị truy hồi | chunking; AST-based chunking; function-level retrieval; symbol-level retrieval | Cho bước B1 → B1f |
| Không huấn luyện | training-free; zero-shot retrieval; off-the-shelf embedding | |
| Đánh giá | symbol recall; localization accuracy; blind human evaluation; ablation | |
| Bối cảnh | industrial codebase; proprietary repository; enterprise; Python TypeScript | |

### 4.2 Nhật ký tìm kiếm (2026-12-07)

| Ngày | Nguồn | Chuỗi truy vấn / URL | Số kết quả | Chọn / loại + lý do |
|---|---|---|---|---|
| 2026-12-07 | Thư mục cục bộ `Detai5.Chapter13/` | Glob `**/*` | 4 PDF | Chọn `2610.30016v2.pdf` (bài neo theo đề bài). 3 PDF khác (2312.15223, 2505.13353, 2608.21107) không thuộc phạm vi nhiệm vụ này, không đọc |
| 2026-12-07 | arXiv | `arxiv.org/abs/2403.06095` + `arxiv.org/html/2403.06095v4` (2 lần đọc) | 1 bài | Chọn — RepoHyper, yêu cầu của GV |
| 2026-12-07 | arXiv | `arxiv.org/abs/2406.07003` + `arxiv.org/html/2406.07003v2` | 1 bài | Chọn — GraphCoder, yêu cầu của GV |
| 2026-12-07 | arXiv | `arxiv.org/abs/2410.14684` + `arxiv.org/html/2410.14684v2` | 1 bài | Chọn — RepoGraph, yêu cầu của GV |
| 2026-12-07 | ACL Anthology | `aclanthology.org/2025.findings-emnlp.430/` | 1 bài | Chọn — cAST (thông tin xuất bản + tóm tắt) |
| 2026-12-07 | arXiv | `arxiv.org/abs/2506.15655` + `arxiv.org/html/2506.15655v2` | 1 bài | Chọn — bản arXiv của cAST, dùng để đọc phương pháp/đánh giá |
| 2026-12-07 | Web search (công cụ WebSearch) | `repository-level code question answering graph retrieval call graph expansion embedding seeds` | 10 liên kết | Chọn để đọc tóm tắt: arXiv 2601.08773 (Graph-RAG từ AST vs KG do LLM trích, câu hỏi kiến trúc trên repo Java), arXiv 2605.16352 (LARGER). Ghi nhận, chưa đọc: RANGER (2509.25257), khảo sát RAG cho sinh mã mức repo (2510.04905), 2505.16901. Trùng: RepoHyper |
| 2026-12-07 | arXiv | `arxiv.org/abs/2601.08773` | 1 bài | Chọn làm ứng viên bổ sung — rất gần (đồ thị từ AST, duyệt hai chiều, câu hỏi truy vết). Mới đọc tóm tắt |
| 2026-12-07 | arXiv | `arxiv.org/abs/2605.16352` | 1 bài | Chọn làm ứng viên bổ sung — rất gần (neo + mở rộng đồ thị cục bộ, có SWE-Atlas Codebase QA). Mới đọc tóm tắt |
| 2026-12-07 | Web search (công cụ WebSearch) | `repository-level code QA benchmark questions LLM codebase understanding` | 10 liên kết | Ghi nhận benchmark QA mức repo, chưa đọc: SWE-QA (2509.14635), CoReQA (2501.03447), 2603.16124, 2603.26567, RepoProbe (2608.04783), một bài Findings ACL 2026 (2026.findings-acl.402). Dùng để định vị bộ 80 câu; không phải phương pháp truy hồi nên chưa đưa vào bảng mục 1 |

Mẫu cho các lượt tìm sau:

| Ngày | Nguồn | Chuỗi truy vấn / URL | Số kết quả | Chọn / loại + lý do |
|---|---|---|---|---|
| YYYY-MM-DD | (Google Scholar / arXiv / ACL Anthology / Semantic Scholar…) | | | |

Đã làm 08/12: đọc toàn văn 2601.08773 và 2605.16352 (mục 0). Chưa làm: Google Scholar “cited by” của RepoHyper và
RepoGraph; Semantic Scholar với `training-free graph retrieval code question answering`.

---

## 5. Tài liệu tham khảo

1. Huy N. Phan, Hoang N. Phan, Tien N. Nguyen, Nghi D. Q. Bui. *RepoHyper: Search-Expand-Refine on Semantic Graphs
   for Repository-Level Code Completion.* arXiv preprint arXiv:2403.06095 (v4, 14/08/2024), 2024.
   https://arxiv.org/abs/2403.06095 — trang arXiv không ghi hội nghị/tạp chí; chưa xác minh bản công bố chính thức.
2. Wei Liu, Ailun Yu, Daoguang Zan, Bo Shen, Wei Zhang, Haiyan Zhao, Zhi Jin, Qianxiang Wang. *GraphCoder: Enhancing
   Repository-Level Code Completion via Code Context Graph-based Retrieval and Language Model.* arXiv preprint
   arXiv:2406.07003 (v2, 13/09/2024), 2024. https://arxiv.org/abs/2406.07003 — trang arXiv không ghi hội nghị; nếu
   trích bản hội nghị phải xác minh riêng.
3. Yilin Zhang, Xinran Zhao, Zora Zhiruo Wang, Chenyang Yang, Jiayi Wei, Tongshuang Wu. *cAST: Enhancing Code
   Retrieval-Augmented Generation with Structural Chunking via Abstract Syntax Tree.* In Findings of the Association
   for Computational Linguistics: EMNLP 2025, pp. 8106–8116, Suzhou, China, 2025. DOI 10.18653/v1/2025.findings-emnlp.430.
   https://aclanthology.org/2025.findings-emnlp.430/ (bản arXiv: arXiv:2506.15655v2).
4. Siru Ouyang, Wenhao Yu, Kaixin Ma, Zilin Xiao, Zhihan Zhang, Mengzhao Jia, Jiawei Han, Hongming Zhang, Dong Yu.
   *RepoGraph: Enhancing AI Software Engineering with Repository-level Code Graph.* International Conference on
   Learning Representations (ICLR), 2025 (theo ghi chú “Accepted to ICLR 2025” trên arXiv). arXiv:2410.14684.
   https://arxiv.org/abs/2410.14684
5. Sujoy Roychowdhury, Joseph H. R. Isaac, Jiangning Gao, Martin Klitte, Diarmuid Corcoran (Ericsson R&D). *Code
   Comprehensor: Hierarchical Documentation and Cross-Modal Retrieval for Large Repositories.* arXiv preprint
   arXiv:2610.30016v2 [cs.SE], 22/10/2026. https://arxiv.org/abs/2610.30016 (bản đọc: PDF cục bộ).

Ứng viên bổ sung (mới đọc tóm tắt, chưa đưa vào bảng):

6. Manideep Reddy Chinthareddy. *Reliable Graph-RAG for Codebases: AST-Derived Graphs vs LLM-Extracted Knowledge
   Graphs.* arXiv preprint arXiv:2601.08773, 2026. https://arxiv.org/abs/2601.08773
7. Yuntong Hu, Tongli Su, Liang Zhao, Bowen Zhu, Hasibul Haque. *LARGER: Lexically Anchored Repository Graph
   Exploration and Retrieval.* arXiv preprint arXiv:2605.16352, 2026. https://arxiv.org/abs/2605.16352
