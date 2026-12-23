# REVIEW_RESPONSE

Bảng giải trình từng nhận xét của giảng viên (PGS.TS. Huỳnh Quyết Thắng), đối chiếu hai đợt đánh
giá (`docs/report/DanhGia_Nhom5TT_GraphGuided_CodeQA.docx`, 07/12/2026, điểm trung bình 6,5/10
và `..._Lan2.docx`, 14/12/2026, điểm trung bình 7,2/10 — hai tệp này nằm ở `docs/report/`, không
công khai; bản tóm tắt dưới đây là công khai). Nguồn chi tiết từng dòng:
`Code/experiment/ERRATA.md`, `docs/report/su-that-chuan.md`,
`docs/report/TONG-KET-VA-VIEC-CAN-LAM.md` (ba tệp nội bộ, không công khai).

| Nhận xét | Nội dung đã xử lý | Minh chứng hoặc commit | Trạng thái |
|---|---|---|---|
| (L1) Thiếu công trình gần về đồ thị và chia mã theo cấu trúc (RepoHYPER, GraphCoder, cAST, RepoGraph); câu "chưa có đánh giá nào" quá rộng | Đọc và so sánh 4 công trình theo nhiệm vụ/đồ thị/huấn luyện/đơn vị truy hồi/dữ liệu; thu hẹp phát biểu khoảng trống | `Paper/LaTeX/main.tex` §1.2, §2.5 (bảng so sánh); `docs/report/related-work-comparison-draft.md` (nội bộ) | **Xong** |
| (L1) Thiếu bảng từ khóa và nhật ký tìm kiếm | Lập bảng từ khóa theo nhóm (nhiệm vụ/biểu diễn/truy hồi/bằng chứng/triển khai) và nhật ký nguồn | Phụ lục C của báo cáo Word (nội bộ); cần bổ sung 2–3 truy vấn tự đặt — xem mục "Còn chờ người thật" | **Phần lớn xong, còn 1 việc chờ người** |
| (L2) RQ chưa thống nhất giữa báo cáo/slide/README | Thống nhất 3 RQ theo thứ tự: đơn vị bằng chứng → giá trị đồ thị → hiệu quả công việc | `README.md` (gốc), `Paper/LaTeX/main.tex` §1.3 | **Xong** |
| (L2) Chưa có khảo sát hiện trạng tại doanh nghiệp | Khảo sát 3 lập trình viên HAFC (tự điền phiếu, 14–17/12/2026), xác nhận nhận đủ phiếu | `Industrial_Evaluation/Survey/` | **Xong** (n=3, nhỏ hơn dự kiến 3–5 — ghi rõ là giới hạn) |
| (L2) Bộ điểm 98/160, 45/160 mâu thuẫn giữa báo cáo Word và slide | Giải trình: đây là điểm 2 nhân viên HAFT tự trả lời 80 câu làm mốc con người, không dùng để đánh giá B0–B3 | `Paper/LaTeX/main.tex` §4 (cuối mục Industrial Setting) | **Xong** |
| (L2) Thiếu triết lý khoa học, ma trận đóng góp | Viết 5 nguyên tắc (triết lý khoa học) + bảng đóng góp C1–C4 | `Paper/LaTeX/main.tex` §1.4, §1.5 | **Xong** |
| (L2) Thiếu docs/human-protocols.md, lệch đường dẫn đồ thị, xung đột bảng chấm | Bổ sung giao thức; sửa README giải thích đường dẫn; chọn một bộ bảng chấm | `Code/experiment/docs/human-protocols.md` (nội bộ); `Code/experiment/README.md` | **Xong** |
| (L2) Cần run_id và hash liên kết giữa câu hỏi–ngữ cảnh–câu trả lời–điểm chấm | Công cụ `linkcheck.py` hash và từ chối ghép khi lệch; mỗi lượt có thư mục bất biến | `Code/experiment/linkcheck.py`; `Code/experiment/runs/<lượt>/linkage_report.json` | **Xong** |
| (L2) Chưa có bản thảo công bố (paper) | Viết bản thảo tiếng Anh ~12 trang, đủ 11 mục theo chuẩn arXiv | `Paper/LaTeX/main.tex` + `Paper/LaTeX/references.bib` | **Xong** |
| (L2-mới) 10 câu trả lời bị gán nhầm câu hỏi (lỗi khâu ghép khóa `claude_bridge.py`), đổi dấu kết luận RQ2 | Sửa cầu nối (mỗi lời gọi một câu hỏi, băm ngữ cảnh/prompt), sinh lại 400 câu trả lời + chấm mù lại bởi 2 người | `Code/experiment/claude_bridge.py`, `Code/experiment/grounding.py`; lượt mới `Code/experiment/runs/2026-12-15-regen-isolated/` (đóng băng 16/12/2026, κ=0,727) | **Xong** |
| (L2-mới) Ngày ký giấy xác nhận 80 câu hỏi (23/11) không khớp nội dung phụ lục (28/11) | HAFC xác nhận ngày ký thật qua thư đính chính | `Industrial_Evaluation/Confirmation/` (thư đính chính, ngày ký thật: 28/11/2026) | **Xong** |
| (L2-mới) Hồ sơ hai lượt chấm mù thiếu dấu thời gian gửi/nhận, phiếu trắng gốc bị ghi đè | Rà lại: mốc "nhận" có ngày (16/12/2026) do nhóm khai báo; mốc "gửi" không có dấu vết nào | `Code/experiment/ERRATA.md` mục E10 | **Không khôi phục được** — chỉ người chấm mù trả lời được, không có cách suy ra từ dữ liệu hiện có |
| Khảo sát hiện trạng bằng phỏng vấn trực tiếp chưa diễn ra (nêu ở cả 2 đợt) | Đổi sang phương án B (phiếu tự điền) vì không còn đủ thời gian xếp lịch phỏng vấn trực tiếp trước hạn nộp | `Industrial_Evaluation/Survey/README.md` | **Xong theo phương án thay thế**, có ghi rõ giới hạn (n=3, tự điền thay phỏng vấn) |
| RQ3 (nghiên cứu người dùng) dùng mô hình nhúng khác (mxbai) với RQ1/RQ2 (qwen3); hai người chấm mù trùng với người tham gia RQ3 | Nêu rõ là giới hạn, không gộp kết luận; loại trừ mọi cặp có thể là người chấm mù khi phân tích độ nhạy | `Paper/LaTeX/main.tex` §6.8, §8 (Threats to Validity) | **Đã nêu minh bạch, không khắc phục được do không còn lịch đo lại** |
| Chưa có bộ câu hỏi độc lập với bộ dùng để phát triển | Chưa làm | — | **Chưa** (liệt kê ở Future Work, `Paper/LaTeX/main.tex` §11) |
| Đường dẫn báo cáo tiểu luận và slide | | `Paper/Bao_cao_IT5440_5TT_Truy_hoi_dan_huong_boi_do_thi_goi_ham.docx`; `Presentation/BaoCaoBaoVeCuoiKy_v3.pptx` (chưa có `_v3.pdf`, xem dòng trên) | |
| Đường dẫn bảng giải trình và đề xuất nghiên cứu | | Tệp này; `Research/Research_Blueprint.md` | |
| (Góp ý 20/12) Kho công khai lộ trích đoạn mã HAFC qua `answers.jsonl`/phiếu chấm | Xoá 30 tệp khỏi toàn bộ lịch sử Git (`git filter-repo`), thêm `.gitignore`, giữ bản riêng ngoài kho | `Code/experiment/ERRATA.md` mục E11; `.gitignore` | **Xong** (còn 2 việc nhỏ hơn cần nhóm quyết định, xem E11) |
| (Góp ý 20/12) Hai giấy đồng ý U1/U2 cùng họ tên, chữ ký giống đại diện kỹ thuật ký biên bản | Giải thích: theo mục 6 "Giấy xác nhận tham gia" (ẩn danh bắt buộc), đại diện kỹ thuật HAFC ký thay cho cả hai người dùng thử thật (U1 ≠ U2), không phải chỉ có một người | `Industrial_Evaluation/Pilot/README.md`, `Industrial_Evaluation/Confirmation/README.md` | **Xong** |
| (Góp ý 20/12) main.tex dùng `\citep` thiếu `natbib`; ngày pilot ghi sai 17–18/12 (đúng là 16–17/12); tác giả ghi "Group 5TT" thay vì tên thật; lỗi cú pháp BibTeX "Lastname, others" | Thêm `\usepackage{natbib}`; sửa ngày ở `main.tex` và mọi tài liệu khác; ghi đủ 7 tên tác giả; sửa cú pháp BibTeX, bổ sung tên đầy đủ 3 bài báo | `Paper/LaTeX/main.tex`, `Paper/LaTeX/references.bib` | **Xong** |
| (Góp ý 20/12) 87,5%/210 phút của pilot bị dùng như kết quả hiệu quả đã xác lập, lẫn với độ trễ đo được | Ghi rõ là tự báo cáo, chưa đối chiếu nhật ký; tách số phút tự báo cáo khỏi độ trễ trung vị 25,1s đo được | `Industrial_Evaluation/Evaluation/README.md`, `Paper/LaTeX/main.tex` §8 | **Xong** |
| (Góp ý 20/12) Kiểm thử lỗi (không skip sạch) khi thiếu mã HAFC; `test_probe_records_the_argv_that_ran` phụ thuộc Windows | Thêm điều kiện skip cho 28 kiểm thử phụ thuộc corpus thật; sửa `claude_bridge.py::probe()` tách đường dẫn theo cả `\` và `/` | `Code/experiment/tests/test_pipeline.py`, `test_sufficiency.py`, `claude_bridge.py`; `Code/experiment/ERRATA.md` mục E12 | **Xong** |
| (Góp ý 20/12) `CONTRIBUTIONS.md` không có ai đứng tên B3, `claude_bridge.py`, công cụ pilot, hai người chấm mù; phần RQ3 ghi trùng giữa 2 thành viên | Gộp các hạng mục không tách riêng được vào "Công việc chung"; sửa đường dẫn RQ3 của Trịnh Công Vinh (trước trỏ nhầm sang thư mục Pilot) | `CONTRIBUTIONS.md` | **Xong** |
| (Góp ý 20/12) `GRADING_GUIDE.md` được nhắc tới nhưng không tồn tại trong repo | Viết mới: tài liệu giải thích quy trình chấm mù hai người (không phải hướng dẫn trừ điểm) | `GRADING_GUIDE.md` | **Xong** |
| (Góp ý 20/12) Bài báo 20 trang cần rút còn 10–12 trang, tóm tắt ~200 từ, vẽ hình pipeline thay `\todofig{}`, chuyển bảng lượt 05/12 sang phụ lục | Đã làm: tóm tắt ~280 từ, hình pipeline TikZ, bảng chính đổi sang lượt 15/12 + phụ lục; cắt câu chữ ở Related Work/Threats/Conclusion. Số trang thật chưa đo được (không có pdflatex ở đây) | `Paper/LaTeX/main.tex` | **Phần lớn xong, chưa đo được số trang thật** |
| (Góp ý 20/12) Biên bản khảo sát ghi "trung vị 30 phút" trong khi 3 phiếu ghi 15/10/45 phút | Kiểm tra lại toàn bộ: không còn chỗ nào trong kho (kể cả báo cáo Word) ghi số sai này; mục D2/D3 hiện tại đã đúng theo phiếu ký. Tiện thể phát hiện và sửa báo cáo Word còn ghi sai ngày pilot 17–18/12 | `Code/experiment/ERRATA.md` mục E13 | **Xong (đã đúng sẵn, chỉ cần xác nhận lại)** |
| (Góp ý 20/12) Mâu thuẫn "Hạn chế: Không có" với 4,2%/8,3% sai trong biên bản 17/12 | Cần HAFC ký bản đính chính riêng, không tự làm được | — | **Chưa** — cần người thật (HAFC) |
| (Góp ý 20/12) Slide còn 9 ô `{{khóa}}` (slide 11, 13, 17) và slide 16/17/19 ghi khảo sát/pilot tại HAFC "chưa thực hiện" dù đã xong | Ô `{{khóa}}` đã được `fill_placeholders.py` điền từ bản v2 (xác nhận lại bằng `slide_text.py`, không còn `{{` nào); viết lại 3 câu ở slide 16/17/19 cho khớp khảo sát (3 người, HAFC xác nhận 17/12) và pilot (16–17/12, biên bản đã ký) đã hoàn thành | `Presentation/BaoCaoBaoVeCuoiKy_v3.pptx`; `Code/experiment/ERRATA.md` mục E7 (cập nhật 23/12) | **Phần lớn xong — chưa xuất được `_v3.pdf`** (máy sửa không có LibreOffice/PowerPoint) |

## Việc còn chờ người thật (không thể máy hoàn tất)

- 2–3 truy vấn tìm tài liệu do chính nhóm tự chạy (Phụ lục C, tiêu chí 1).
- Mốc thời gian "giao phiếu trắng" của hai lượt chấm mù cũ — chỉ người chấm mù (G1, G2) trả lời
  được qua đại diện kỹ thuật HAFC.
- Tên dịch vụ AI khác ngoài Claude mà HAFC có dùng (mục B9 của thư đính chính) — HAFC đã trả lời
  nhưng từ chối nêu tên vì lý do bảo mật nội bộ; coi là đã khép, không phải việc còn thiếu.
- Quyết định có ẩn trường `answer` (đáp án vàng) trong `data/questions.json` và đường dẫn tệp
  thật trong `retrieval.jsonl`/`linkage.jsonl` hay không (xem `Code/experiment/ERRATA.md` E11) —
  quyết định phạm vi công khai, chỉ nhóm mới quyết được.
