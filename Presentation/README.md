# Bản cuối là `BaoCaoBaoVeCuoiKy_v2` (thay bản 14/12); các file BaoCaoDot* là tiến độ cũ

`BaoCaoDot2.pdf`, `BaoCaoDot3.pdf`, `BaoCaoDot4.pdf` là slide đã trình bày tại
các mốc tiến độ trước đó (giữ lại làm bằng chứng đã báo cáo). Số liệu trong đó
gắn với lượt chạy tại thời điểm trình bày, có thể đã bị lượt chạy sau thay thế
— ví dụ `BaoCaoDot4.pdf` dùng kappa/điểm chấm mù của lượt `2026-11-30`
(`mxbai-embed-large`), trong khi lượt chính của báo cáo cuối là
`2026-12-05-80q-qwen3-claude` với kappa và điểm khác (xem Bảng 6.13–6.14 của
`Paper/Bao_cao_IT5440_5TT_Truy_hoi_dan_huong_boi_do_thi_goi_ham.docx`).

**Số liệu dùng để chấm phải lấy theo `Paper/...docx`** (đã ghi rõ ở phần đầu
báo cáo: "Số liệu chính lấy từ lượt chạy 2026-12-05-80q-qwen3-claude"), không
phải theo các slide tiến độ ở đây.

`BaoCaoBaoVeCuoiKy.pdf` là slide báo cáo/bảo vệ cuối bản 14/12/2026 (bản đã nộp, giữ nguyên làm minh chứng).
Bản này còn một số câu, biểu đồ và nhãn mà báo cáo Word nay đã bỏ hoặc sửa. **`BaoCaoBaoVeCuoiKy_v2.pptx` (và `BaoCaoBaoVeCuoiKy_v2.pdf` xuất từ nó) là slide thay thế
bản 14/12**, khớp với `Paper/Bao_cao_IT5440_5TT_...docx` bản sửa. Chỗ khác giữa hai bản được liệt kê ở `experiment/ERRATA.md`, mục **E7**
(trích câu cũ và câu thay). Không dùng các file `BaoCaoDot*.pdf` để lấy số liệu.

**Giấy cho phép dùng mã nguồn (slide 17, thẻ 4).** Mục 4 của giấy cho phép cán bộ HAFC tham gia khảo sát và chấm điểm do nhóm tổ chức, trong đó nêu 6 người chấm điểm câu trả lời theo phương pháp chấm mù (01/11/2026 đến 31/12/2026); mục 4 không nêu riêng buổi đo thời gian RQ3. Mục 5: đại diện kỹ thuật của HAFC đã rà soát và thống nhất bộ 80 câu và đáp án. Hiệu lực đến hết 31/12/2026. Bản quét lập ngày 14/12/2026; ngày 23/11 trên văn bản không phải ngày ký thực tế.

**Chưa nộp `BaoCaoBaoVeCuoiKy_v2.pdf` khi còn ô `{{khóa}}`.** Bản PDF v2 đã xuất **chưa điền**: slide 11, 13 và 17 còn ô `{{khóa}}` chờ lượt sinh lại
(`experiment/runs/2026-12-15-regen-isolated/`, xem ERRATA E8) và điểm chấm lại của người. Chỉ nộp khi (1) ô đã được điền bằng `build_slides.py --values …`,
(2) `python experiment/check_consistency.py --tokens` trên `.pptx` và `.pdf` trả về rỗng, và (3) PDF đã được xuất lại sau khi điền. Bản 14/12
giữ nguyên, không xóa.
