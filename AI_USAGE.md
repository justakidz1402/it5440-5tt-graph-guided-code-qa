# AI_USAGE

Công cụ AI chính đã dùng: **Claude** (Anthropic), qua Claude Code (dòng lệnh/subagent) và qua
API/CLI (`claude -p`). Khai báo theo hai vai trò tách biệt, không gộp chung.

## 1. Claude là đối tượng nghiên cứu (research subject)

Đây là **chính phương pháp đang được đánh giá**, không phải công cụ hỗ trợ viết — khai báo để
minh bạch, không phải "AI hỗ trợ":

- **Sinh câu trả lời:** Claude Sonnet sinh 400 câu trả lời cho 80 câu hỏi × 5 cấu hình (lượt
  chính `2026-12-05-80q-qwen3-claude`), nhận ngữ cảnh đã đóng gói từ bước truy hồi (chạy cục
  bộ, không dùng AI).
- **Chấm điểm tham chiếu (LLM-judge):** Claude Opus chấm 400 câu trả lời theo cùng rubric, ẩn
  tên cấu hình — chỉ dùng làm **tín hiệu tham khảo**, không thay cho điểm người (xem
  `Paper/LaTeX/main.tex`, mục Section 6.7).
- Tên mô hình do nhóm khai báo sau khi chạy (không phải ID CLI trả về) đối với lượt chính; các
  lượt sau (từ 15/12/2026) ghi `model_reported` ngay lúc nhập — xem `Code/experiment/ERRATA.md`
  mục E1.
- **Phạm vi gửi mã nguồn ra ngoài:** chỉ nhánh dùng Claude để sinh/chấm câu trả lời gửi đoạn mã
  HAFT-Trucking đã đóng gói ra ngoài máy cục bộ; **bước truy hồi (embedding, đồ thị, xếp hạng)
  luôn chạy cục bộ**. Có sự đồng ý bằng văn bản của HAFC — xem
  `Industrial_Evaluation/Confirmation/`.

## 2. Claude là công cụ hỗ trợ viết mã và tài liệu (writing/engineering aid)

Claude Code subagent được dùng để:

- Soạn và sửa mã (các script trong `Code/experiment/`: phân tích thống kê, kiểm tra nhất quán,
  cầu nối gọi `claude -p`, bộ kiểm thử).
- Soát bộ 80 câu hỏi đối chiếu với mã nguồn (kể cả đọc mã HAFC từ giữa tháng 11, theo lời khai
  của nhóm).
- Soạn thảo và chỉnh sửa báo cáo tiểu luận, bài báo tiếng Anh (`Paper/LaTeX/main.tex`), slide, và
  các văn bản gửi HAFC (`docs/hafc/` — nội bộ).
- Dựng gói tái lập thực nghiệm (`REPRODUCE.md`, `Code/experiment/reproduce.py`) và công cụ kiểm
  tra tính nhất quán số liệu (`Code/experiment/check_consistency.py`).

**Mọi số liệu nêu trong báo cáo, bài báo và tài liệu được đối chiếu lại với dữ liệu thô của
nhóm** (xem `Code/experiment/ERRATA.md` và các script `reproduce.py`/`check_consistency.py`).
Bằng chứng đúng đắn chính (điểm câu trả lời) luôn đến từ **hai người chấm độc lập**, không phải
từ công cụ AI đang được đánh giá — xem `Paper/LaTeX/main.tex`, mục "Use of AI Tools".

## 3. Cách thành viên kiểm tra và xác nhận kết quả

- Mỗi thay đổi do AI thực hiện trên mã nguồn đều chạy qua bộ kiểm thử (`pytest`,
  `Code/experiment/tests/`) trước khi coi là hoàn tất.
- Script `reproduce.py` tính lại độc lập các con số chính (kappa, symbol recall, chênh lệch
  ghép cặp) từ dữ liệu thô lưu trong `Code/experiment/runs/`, để phát hiện sai lệch giữa báo cáo
  và dữ liệu — xem `Code/experiment/REPRODUCE.md`.
- `Code/experiment/check_consistency.py` quét chữ/số giữa báo cáo, bài báo, slide để bắt số liệu
  trôi (không khớp nhau) giữa các tài liệu.
- Mọi phát hiện lỗi hoặc điểm chưa chắc chắn (kể cả lỗi do chính quy trình dùng AI gây ra, ví dụ
  11 dòng câu trả lời bị gán nhầm câu hỏi ở lượt chính) được ghi công khai vào
  `Code/experiment/ERRATA.md`, không sửa âm thầm.
- Mỗi thành viên nhóm chịu trách nhiệm giải trình được phần việc của mình, kể cả phần có AI hỗ
  trợ — xem phân công ở [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

## 4. Giới hạn đã biết của việc dùng Claude qua `claude -p`

- Phiên bản mô hình, nhiệt độ (temperature) và seed không điều khiển được qua CLI đối với nhánh
  Claude; không bảo đảm lặp lại được từng chữ (xem `Code/experiment/ERRATA.md` mục E4).
- Mức cô lập ngữ cảnh giữa các lời gọi `claude -p` liên tiếp (lượt sinh lại 15/12/2026) **chưa
  được kiểm chứng đầy đủ** — một phép thử dò (probe) không xác nhận được cô lập hoàn toàn; xem
  `Code/experiment/runs/2026-12-15-regen-isolated/README.md`.
