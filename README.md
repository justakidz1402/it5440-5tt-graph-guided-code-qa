# IT5440 – Đề tài 5TT: Truy hồi mã nguồn dẫn hướng bởi đồ thị gọi hàm cho hỏi–đáp về mã doanh nghiệp

Tiểu luận chuyên đề IT5440 (Nguyên lý và kỹ thuật phân tích chương trình), nhóm 5TT.
Bài báo trung tâm: _Code Comprehensor_ (Ericsson, arXiv 2610.30016). Nhóm hiện thực hướng
"future work" của bài: dùng độ gần trên call graph (call graph proximity) để dẫn hướng truy hồi
ngữ cảnh cho hệ hỏi–đáp mã nguồn, không huấn luyện lại mô hình.

Thiết kế ban đầu chạy hoàn toàn cục bộ qua Ollama (mô hình trả lời
`qwen2.5-coder:3b`), nhưng mô hình 3B cho câu trả lời quá yếu để phân biệt
các cấu hình, nên lượt chính dùng để báo cáo đổi sang Claude: **truy hồi
(nhúng, đồ thị, xếp hạng) vẫn chạy cục bộ**; Claude Sonnet sinh câu trả lời
và Claude Opus chấm tham chiếu, nên ngữ cảnh mã đã đóng gói rời khỏi máy ở
bước đó (có sự đồng ý của công ty đối tác, xem mục "Dữ liệu doanh nghiệp"
bên dưới). Chi tiết: `Code/experiment/docs/data-provenance.md` (không công
khai, xem mục "Dữ liệu doanh nghiệp") và mục 1.1/6.1 của
`Paper/Bao_cao_IT5440_5TT_...docx`.

## Cấu trúc repo

```
Reference/              Tài liệu tham khảo (TLTK) nhóm đã nghiên cứu, sử dụng (references.bib)
Research/               Đề xuất nghiên cứu tiếp theo (Research_Blueprint.md)
Code/
  experiment/           Khung thực nghiệm: 5 cấu hình truy hồi B0–B3, chấm điểm, phân tích thống kê
  graphify/             Công cụ build call graph / dẫn hướng truy hồi dùng trong B2, B3
Paper/                  Báo cáo tiểu luận (tiếng Việt), bản thảo paper tiếng Anh (paper-en.docx)
  LaTeX/                Bản LaTeX arXiv-ready của paper tiếng Anh (main.tex, references.bib)
Presentation/           Slide báo cáo (BaoCaoBaoVeCuoiKy.pdf là bản cuối, khớp Paper/)
Industrial_Evaluation/  Khảo sát, AS-IS/TO-BE, pilot, đánh giá hiệu quả, xác nhận doanh nghiệp
INSTALL.md              Cài đặt môi trường (venv, Graphify, Ollama/Claude)
USAGE.md                Chạy thử nhanh (3 kịch bản, kèm kết quả mong đợi)
REPRODUCE.md            Tái lập số liệu/bảng kết quả chính từ các lượt chạy đã lưu
REVIEW_RESPONSE.md      Bảng đối chiếu góp ý của giảng viên (lần 1, lần 2) với hành động đã làm
CONTRIBUTIONS.md        Đóng góp từng thành viên nhóm
AI_USAGE.md             Vai trò và giới hạn của AI (Claude) trong nghiên cứu và trong việc viết repo
```

## Thiết kế thực nghiệm

| Mã  | Cấu hình                                                                                                    | Đơn vị bằng chứng       |
| --- | ----------------------------------------------------------------------------------------------------------- | ----------------------- |
| B0  | BM25 (tách định danh snake/camel)                                                                           | chunk 40 dòng, chồng 10 |
| B1  | RAG vector (qwen3-embedding ở lượt chính; mxbai-embed-large để đối chiếu)                                   | chunk 40 dòng           |
| B1f | Vector trên đơn vị hàm/lớp (ablation)                                                                       | hàm/lớp                 |
| B2  | Graphify nguyên bản: seed từ khóa + BFS                                                                     | hàm/lớp                 |
| B3  | **Đề xuất**: 5 seed vector → mở rộng 2 bước trên call graph → điểm = α·cos + (1−α)·max_seed(cos_seed·γ^hop) | hàm/lớp                 |

Mọi cấu hình dùng cùng corpus ghim commit, cùng ngân sách 3000 token ngữ cảnh, cùng mô hình trả lời
(Claude Sonnet ở lượt chính 05/12; thiết kế gốc dùng `qwen2.5-coder:3b` cục bộ qua Ollama).
Tham số B3 cố định trước, không tinh chỉnh trên bộ câu hỏi.

Chi tiết đầy đủ: [Code/experiment/README.md](Code/experiment/README.md).

## Dữ liệu doanh nghiệp (không công khai)

Corpus thực nghiệm là mã nguồn một ứng dụng thật của công ty đối tác (HAFT-Trucking) - **không**
nằm trong repo này. Quy trình liên quan tới con người (khảo sát, chấm mù, user study) theo
`Code/experiment/docs/human-protocols.md` (giữ private).

## Bắt đầu nhanh

- Cài đặt: [`INSTALL.md`](INSTALL.md)
- Chạy thử: [`USAGE.md`](USAGE.md)
- Tái lập kết quả: [`REPRODUCE.md`](REPRODUCE.md)
- Bài báo tiếng Anh (LaTeX): [`Paper/LaTeX/main.tex`](Paper/LaTeX/main.tex) ([hướng dẫn biên dịch](Paper/LaTeX/README.md))
- Triển khai thực tế tại doanh nghiệp: [`Industrial_Evaluation/`](Industrial_Evaluation/README.md)
- Đề xuất nghiên cứu tiếp theo: [`Research/Research_Blueprint.md`](Research/Research_Blueprint.md)
- Phản hồi góp ý giảng viên: [`REVIEW_RESPONSE.md`](REVIEW_RESPONSE.md)

## Giấy phép

Mã nguồn thực nghiệm và báo cáo thuộc nhóm 5TT, phục vụ mục đích học thuật IT5440.
`Code/graphify/` là công cụ mã nguồn mở bên thứ ba, giữ giấy phép riêng (xem `Code/graphify/LICENSE`).
