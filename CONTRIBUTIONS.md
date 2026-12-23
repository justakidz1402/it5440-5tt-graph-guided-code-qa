# CONTRIBUTIONS

Nhóm 5TT, học phần IT5440 (Nguyên lý và kỹ thuật phân tích chương trình), 7 thành viên.
Xác nhận phân công: `Paper/14-12-2026/Phieu_xac_nhan_phan_cong_5TT.pdf` (7/7 chữ ký).

| Thành viên | Vai trò chính | Sản phẩm / mã nguồn liên quan |
|---|---|---|
| Nguyễn Xuân Hoàng | Xây dựng công cụ tính độ đồng thuận giữa hai người chấm (kappa); điều phối khảo sát hiện trạng | `Code/experiment/analysis.py` (kappa, bootstrap, kiểm định ghép cặp); `Industrial_Evaluation/Survey/` |
| Trịnh Công Vinh | Thiết kế phương pháp đo (RQ3): kịch bản nhiệm vụ, tiêu chí đo thời gian/độ đúng cho buổi đo người dùng | `Industrial_Evaluation/Survey/` (As-Is), thiết kế phương pháp RQ3 trong `Paper/LaTeX/main.tex` §6.8 |
| Nguyễn Đăng Anh Đức | Xây dựng công cụ phân tích khảo sát người dùng (RQ3): cặp đôi dữ liệu, tính thống kê | `Code/experiment/analysis.py` (hàm phân tích user study) |
| Trần Đình Anh | Nối các phần của dự án thành một quy trình chạy được; đưa mã lên repo chung | `Code/experiment/run.py`, `Code/experiment/make_claude_report.py`; thiết lập repo GitHub |
| Bùi Trung Hiếu | Dựng môi trường chạy, kiểm thử và kiểm tra chất lượng mã | `Code/experiment/tests/`, `Code/experiment/pytest.ini`, `Code/experiment/check_consistency.py` |
| Tạ Đức Tiến | Soạn câu hỏi và đáp án phần backend (80-question dataset) | `Code/experiment/data/questions.json` (phần backend: auth, iam, eupfin, operations) |
| Hoàng Ngọc Hải | Soạn câu hỏi phần frontend và thời gian thực; soát toàn bộ bộ 80 câu | `Code/experiment/data/questions.json` (phần frontend, live/map); rà soát bộ câu hỏi v1.0 |

## Công việc chung (không tách riêng theo cá nhân trong bảng trên)

- **Phương pháp B3 (truy hồi dẫn hướng bởi đồ thị gọi hàm):** thiết kế và cài đặt là công việc
  chung của nhóm, hiện thực trong `Code/experiment/graphify_adapter.py` và tích hợp với
  `Code/graphify/` (công cụ build call graph, mã nguồn mở bên thứ ba — xem
  `Code/graphify/LICENSE`).
- **Báo cáo, bài báo khoa học, bộ văn bản gửi HAFC, hồ sơ đính chính (ERRATA):** nhóm cùng viết
  và rà soát, có sự hỗ trợ của công cụ AI ở khâu soạn thảo và kiểm tra chéo số liệu — chi tiết
  phạm vi hỗ trợ của AI ở [`AI_USAGE.md`](AI_USAGE.md).
- **Khảo sát hiện trạng, pilot thật tại HAFC, xin xác nhận doanh nghiệp:** điều phối chung, chi
  tiết người thực hiện từng khâu ở `Industrial_Evaluation/Survey/khao-sat-hien-trang.md` (mục D,
  ghi tên người lập biên bản) và `Paper/17-12-2026/` (văn bản ký).
- **Dữ liệu và phân tích RQ3 (buổi đo người dùng P1–P6):** `Code/experiment/runs/2026-11-30-80q-mxbai-human-grading-final/`
  là công việc chung của Trịnh Công Vinh (thiết kế phương pháp đo) và Nguyễn Đăng Anh Đức (công
  cụ phân tích), không tách riêng phần nào do hai người cùng làm trên cùng một bộ dữ liệu.
- **`Code/experiment/claude_bridge.py`** (cầu nối gọi Claude CLI, ràng buộc hash ngữ cảnh/câu hỏi/
  câu trả lời) và **công cụ pilot** (`Code/experiment/ask.py` và kịch bản chạy pilot tại HAFC):
  công việc chung của nhóm, không gán riêng cho một thành viên.
- **Hai người chấm mù (G1, G2) cho các lượt chấm tay** (xem `Code/experiment/ERRATA.md`,
  `Industrial_Evaluation/Confirmation/`): là nhân sự thật của HAFC, ẩn danh theo yêu cầu bảo mật
  của HAFC (không phải thành viên nhóm 5TT) — xem giải trình ẩn danh ở
  `Industrial_Evaluation/Confirmation/README.md`.

## Nguồn chi tiết hơn (không công khai)

Mỗi thành viên có một báo cáo công việc cá nhân chi tiết hơn (bao gồm cả ghi chú ôn thi cá nhân,
không phải sản phẩm nộp) tại `docs/bao-cao-thanh-vien/` — thư mục này giữ ở máy làm việc của
nhóm, không đưa lên GitHub công khai.
