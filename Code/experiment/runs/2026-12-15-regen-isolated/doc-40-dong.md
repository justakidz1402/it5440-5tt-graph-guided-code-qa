# Kết quả đọc 40 dòng nghi vấn (lượt 15/12) — nhóm xác nhận 16/12/2026

Phương pháp: với mỗi dòng bị cờ `question_alignment`, đối chiếu (1) câu hỏi, (2) toàn văn câu trả lời, (3) tên hàm/lớp của đáp án tham chiếu có trong câu trả lời không, (4) cả hai điểm của người chấm mù. Phép kiểm cũ `grounding.check` (định danh trong câu trả lời so với ngữ cảnh của chính dòng đó) gắn cờ **0/400** dòng. Nhóm đọc toàn văn 40 dòng và xác nhận ngày 16/12/2026.

Kết luận: **0 dòng sai gán, 0 dòng rò ngữ cảnh, 40 dòng không vấn đề** (cờ là dương tính giả: các câu hỏi cùng chủ đề dùng chung tên hàm, câu L16 không nêu định danh riêng trong câu hỏi).

| # | Mã dòng | Cờ | Nhãn | Ghi chú |
|---|---|---|---|---|
| 1 | H03/B0 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 2 | H03/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 3 | H05/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 4 | H05/B2 | other_question | không vấn đề | Nói rõ phần giãn cách chỉ thấy một phần; đúng chủ đề. |
| 5 | H05/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 6 | H08/B0 | other_question | không vấn đề | Trả lời "ngữ cảnh không có kiểm tra CSRF phía backend"; đúng chủ đề, không bịa. Cả hai người chấm cho 0. |
| 7 | H08/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 8 | H10/B0 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 9 | H10/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 10 | H11/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 11 | H12/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 12 | H12/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 13 | H16/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 14 | H19/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 15 | I09/B2 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 16 | L11/B1 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 17 | L12/B0 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 18 | L12/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 19 | L12/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 20 | L15/B0 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 21 | L15/B1 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 22 | L16/B0 | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 23 | L16/B1 | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 24 | L16/B1f | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 25 | L16/B2 | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 26 | L16/B3 | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 27 | L20/B2 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 28 | T02/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 29 | T02/B2 | other_question | không vấn đề | Nói rõ phần lấy/lưu điểm GPS bị cắt; đúng chủ đề. |
| 30 | T02/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 31 | T04/B1 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 32 | T04/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 33 | T09/B1f | other_question | không vấn đề | Nói rõ "ngữ cảnh thiếu đoạn giữa"; đúng chủ đề. |
| 34 | T11/B3 | idents_missing | không vấn đề | Câu trả lời đúng chủ đề; câu hỏi không nêu tên định danh riêng nên cờ là dương tính giả. |
| 35 | T16/B0 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 36 | T16/B3 | other_question | không vấn đề | Nói rõ ngữ cảnh không nối handler với SQLAlchemyError; đúng chủ đề. |
| 37 | T19/B1 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 38 | T19/B1f | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 39 | T19/B2 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
| 40 | T19/B3 | other_question | không vấn đề | Câu trả lời đúng chủ đề câu hỏi; nêu hàm/lớp của đáp án. |
