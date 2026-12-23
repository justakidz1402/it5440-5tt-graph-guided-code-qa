# Evaluation — Hiệu quả đo được

Văn bản gốc (bản quét có chữ ký, giữ nguyên tại `Paper/17-12-2026/`):

- [`../../Paper/17-12-2026/bien-ban-hieu-qua.pdf`](../../Paper/17-12-2026/bien-ban-hieu-qua.pdf)
  — biên bản hiệu quả đã ký 17/12/2026, điền từ pilot thật 16–17/12/2026.

## Số liệu chính (từ pilot thật, đã ký)

- 24 lượt hỏi–đáp, 2 người dùng, cấu hình B1f.
- **87,5% câu trả lời được đánh giá đúng** (tự đánh giá của 2 người dùng trên biên bản ký giấy;
  **chưa đối chiếu với nhật ký JSONL thô** của buổi pilot — xem hạn chế bên dưới).
- **210 phút tiết kiệm tổng, tự báo cáo của người dùng** (ước lượng chủ quan trên biên bản, không
  đo bằng đồng hồ) — đây là con số khác với độ trễ công cụ đo được bên dưới, không được cộng gộp
  hay dùng thay cho nó.
- Độ trễ truy hồi đo được (không phải tự báo cáo): **trung vị khoảng 25,1 giây/lượt**.
- Mô hình trả lời thực tế: Claude Sonnet 5 (ghi tay trên biên bản).

Các con số tự báo cáo (87,5%, 210 phút) **chưa được coi là kết quả hiệu quả đã xác lập** của
pilot ở bất kỳ phần tóm tắt/kết luận nào trong tài liệu này hay trong `Paper/LaTeX/main.tex`;
chúng chỉ là tín hiệu thăm dò, như nói rõ ở phần Kết luận bên dưới.

## Phương pháp đo hiệu quả, chi phí và hạn chế

Phương pháp đo đầy đủ (chỉ số, cách ghép cặp, kiểm định thống kê) nằm trong bài báo khoa học —
xem `Paper/LaTeX/main.tex`, mục **Section 6.8 (RQ3: exploratory user study)** và
**Section 8 (Threats to Validity)**:

- Đây là một buổi đo thăm dò, không phải thử nghiệm đã kiểm soát đầy đủ: điều kiện có/không công
  cụ gắn theo nhiệm vụ (nhiễu với độ khó nhiệm vụ), cỡ mẫu nhỏ (n = 6 cho RQ3, n = 2 cho pilot
  16–17/12), và một số người tham gia trùng với người chấm mù.
- Thời gian giảm trung bình 77 giây/nhiệm vụ ở buổi đo RQ3 (p = 0,0625, chưa có ý nghĩa thống kê
  ở n = 6); độ đúng không khác biệt có ý nghĩa.
- Chi phí: độ trễ truy hồi trung vị khoảng 0,1 giây; dựng đồ thị khoảng 7 giây; chi phí gọi mô
  hình Claude chưa đo đầy đủ bằng tiền, chỉ đo bằng số lượt gọi (xem `Code/experiment/ERRATA.md`).

**Kết luận về hiệu quả không vượt quá mức độ bằng chứng này:** đây là tín hiệu thăm dò tích cực,
chưa phải bằng chứng đã xác lập về năng suất hay chất lượng tăng, và chưa có đợt dùng thử kéo
dài trên công việc thật (xem `Industrial_Evaluation/README.md`).
