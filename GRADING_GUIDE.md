# GRADING_GUIDE

Tài liệu giải thích cách hai người chấm độc lập (G1, G2) đọc và cho điểm các câu trả lời trong
thực nghiệm. Đây là tài liệu **mô tả quy trình đã thực hiện**, không phải hướng dẫn chấm điểm
hay tiêu chí trừ điểm cho bài nộp học phần IT5440.

## Người chấm nhận được gì

Mỗi người chấm nhận một tệp CSV riêng (`grader_1.csv` / `grader_2.csv`), gồm các cột:

| Cột | Ý nghĩa |
|---|---|
| `row` | Mã dòng ẩn danh (không phải số thứ tự câu hỏi thật) |
| `question_id` | Mã câu hỏi (không nói cấu hình nào đã trả lời — chấm mù theo cấu hình) |
| `question` | Nội dung câu hỏi |
| `reference_answer` | Đáp án tham chiếu do nhóm soạn trước |
| `system_answer` | Câu trả lời do hệ thống sinh ra, cần chấm |
| `score` | Cột để người chấm điền (0, 1 hoặc 2) |
| `note` | Ghi chú tự do, không bắt buộc |

Mỗi người chấm nhận **thứ tự dòng xáo trộn khác nhau** và không biết dòng nào thuộc cấu hình
nào (B0/B1/B1f/B2/B3) — khoá ánh xạ (`grading_key.json`) chỉ người điều phối nhóm giữ, dùng để
ghép lại điểm sau khi cả hai người chấm xong. Đây là chấm mù một phía: người chấm không bị ảnh
hưởng bởi biết trước cấu hình nào là phương pháp đề xuất của nhóm.

## Ý nghĩa 3 mức điểm

- **2 — Đúng:** câu trả lời nêu đúng các sự kiện quan trọng và gọi đúng tên hàm/lớp/tệp liên
  quan so với đáp án tham chiếu.
- **1 — Đúng một phần:** câu trả lời đúng một phần hoặc thiếu các chi tiết quan trọng so với đáp
  án tham chiếu.
- **0 — Sai:** câu trả lời sai, hoặc nói thông tin không có trong ngữ cảnh trong khi thực ra có.

Người chấm chỉ dựa vào `question` và `reference_answer` để phán đoán, không được xem mã nguồn
HAFC thật (bảo mật) — điều này đồng thời có nghĩa là người chấm không thể tự kiểm tra `system_answer`
có bịa tên hàm/tệp không tồn tại hay không; việc đó do công cụ tự động (`linkcheck.py`,
`grounding.py`) đảm nhiệm riêng, không thuộc phạm vi chấm tay.

## Vì sao có hai người chấm, không phải một

Hai điểm số độc lập cho cùng một câu trả lời cho phép tính độ đồng thuận giữa hai người chấm
(hệ số kappa có trọng số, xem `Code/experiment/analysis.py` và `Code/experiment/ERRATA.md`), để
biết điểm số có ổn định giữa người chấm khác nhau hay phụ thuộc nhiều vào cảm tính một người.
Kappa thấp ở một lượt chấm không có nghĩa câu trả lời sai, mà có nghĩa cần đọc lại thủ công —
xem các mục E trong `Code/experiment/ERRATA.md` ghi lại từng trường hợp như vậy.

## Quy trình chấm lại mù (khi cần chấm lại một lượt)

Khi một lượt chạy cần chấm lại (ví dụ sau khi sửa lỗi gán nhầm câu trả lời), nhóm dùng
`Code/experiment/regrade.py` để tạo phiếu chấm lại mới theo đúng quy tắc chấm mù ở trên; phiếu
cũ và phiếu mới đều được giữ nguyên trong thư mục lượt chạy tương ứng (`runs/<run-id>/`), không
ghi đè lên nhau — xem quy tắc "lượt chạy đã đóng băng" trong `Code/experiment/ERRATA.md`.
