# IT5440 – Đề tài 5TT: Truy hồi mã nguồn dẫn hướng bởi đồ thị gọi hàm cho hỏi–đáp về mã doanh nghiệp

Tiểu luận chuyên đề IT5440 (Nguyên lý và kỹ thuật phân tích chương trình), nhóm 5TT.
Bài báo trung tâm: _Code Comprehensor_ (Ericsson, arXiv 2610.30016). Nhóm hiện thực hướng
"future work" của bài: dùng độ gần trên call graph (call graph proximity) để dẫn hướng truy hồi
ngữ cảnh cho hệ hỏi–đáp mã nguồn, không huấn luyện lại mô hình, chạy hoàn toàn cục bộ qua Ollama.

## Cấu trúc repo

```
Reference/     Tài liệu tham khảo (TLTK) nhóm đã nghiên cứu, sử dụng
Code/
  experiment/   Khung thực nghiệm: 5 cấu hình truy hồi B0–B3, chấm điểm, phân tích thống kê
  graphify/     Công cụ build call graph / dẫn hướng truy hồi dùng trong B2, B3
Paper/          Báo cáo tiểu luận
Presentation/   Slide trình bày qua các đợt báo cáo
```

## Thiết kế thực nghiệm

| Mã  | Cấu hình                                                                                                    | Đơn vị bằng chứng       |
| --- | ----------------------------------------------------------------------------------------------------------- | ----------------------- |
| B0  | BM25 (tách định danh snake/camel)                                                                           | chunk 40 dòng, chồng 10 |
| B1  | RAG vector (mxbai-embed-large)                                                                              | chunk 40 dòng           |
| B1f | Vector trên đơn vị hàm/lớp (ablation)                                                                       | hàm/lớp                 |
| B2  | Graphify nguyên bản: seed từ khóa + BFS                                                                     | hàm/lớp                 |
| B3  | **Đề xuất**: 5 seed vector → mở rộng 2 bước trên call graph → điểm = α·cos + (1−α)·max_seed(cos_seed·γ^hop) | hàm/lớp                 |

Mọi cấu hình dùng cùng corpus ghim commit, cùng ngân sách 3000 token ngữ cảnh, cùng mô hình trả lời
`qwen2.5-coder:3b` (temperature 0, seed 42), chạy cục bộ (mã nguồn doanh nghiệp không rời máy).
Tham số B3 cố định trước, không tinh chỉnh trên bộ câu hỏi.

Chi tiết đầy đủ: [Code/experiment/README.md](Code/experiment/README.md).

## Dữ liệu doanh nghiệp (không công khai)

Corpus thực nghiệm là mã nguồn một ứng dụng thật của công ty đối tác (HAFT-Trucking) - **không**
nằm trong repo này. Quy trình liên quan tới con người (khảo sát, chấm mù, user study) theo
`Code/experiment/docs/human-protocols.md` (giữ private).

## Giấy phép

Mã nguồn thực nghiệm và báo cáo thuộc nhóm 5TT, phục vụ mục đích học thuật IT5440.
`Code/graphify/` là công cụ mã nguồn mở bên thứ ba, giữ giấy phép riêng (xem `Code/graphify/LICENSE`).
