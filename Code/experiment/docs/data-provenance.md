# Bảng nguồn gốc dữ liệu — lập 2026-12-07 (việc P0-1b)

Mục đích: trả lời nhận xét số 1 của giảng viên ("làm rõ nguồn gốc con người và
AI"). Mỗi tệp dữ liệu được xếp vào **một** loại, kèm cách tạo và bằng chứng
hiện có. Cột "Bằng chứng còn thiếu" là việc nhóm phải bổ sung **trước khi**
dùng số liệu trong báo cáo cuối. Bảng chỉ ghi những gì kiểm tra được trong
repo; chỗ nào chưa có hồ sơ thì ghi "chưa có", không suy đoán.

Loại dữ liệu:

- **MÁY** — sinh tự động bằng mã trong repo, tái tạo được.
- **AI** — do một mô hình ngôn ngữ (Claude) tạo ra.
- **NGƯỜI** — do người thật (dev HAFC, người chấm) tạo ra.
- **MINH HỌA** — dữ liệu dựng ra để minh họa, **không** dùng làm kết quả.

## 1. Lượt chính `runs/2026-12-05-80q-qwen3-claude/`

| Tệp | Loại | Tạo bởi / khi nào | Bằng chứng hiện có | Bằng chứng còn thiếu |
|---|---|---|---|---|
| `questions.json` (gold v1.0) | AI soạn + NGƯỜI duyệt | Câu hỏi soạn 16/11; Claude Code rà soát lại 28/11 (`meta.revision_2026_11_28`); ghi "APPROVED … by company Z developers on 2026-11-30" | Commit `3bc0d4c` (28/11), `525857d` (30/11); **`Paper/Xác nhận 80 câu hỏi.pdf`** — đại diện kỹ thuật + TGĐ HAFC ký xác nhận đã rà soát, thống nhất đúng 80 câu + đáp án tham chiếu (kèm phụ lục đối chiếu từng câu) | — |
| `retrieval.jsonl` | MÁY | `run.py retrieve`, `qwen3-embedding:0.6b` | Chạy lại được; `linkcheck.py` dựng lại 400/400 ngữ cảnh | — |
| `answers.jsonl` | AI | `claude-sonnet-5` qua subagent Claude Code (`claude_bridge.py`), 05/12 | Commit `c2daba4` (05/12 11:43); phiên bản xác nhận bởi nhóm 14/12 (tệp gốc chỉ ghi `"claude"`) | — |
| `judge.jsonl` | AI | `claude-opus-5.5`, chấm mù (`claude_bridge.py`) | Commit `c2daba4`; phiên bản xác nhận bởi nhóm 14/12 (tệp gốc chỉ ghi `"claude"`); khớp với Paper §6.6 ("Claude Opus (tham chiếu)") | — |
| `grader_1/2.csv` (phiếu trắng) | MÁY | `run.py sheet`; **dựng lại 07/12** từ bản trả về vì bản gốc bị ghi đè | Nội dung khớp `answers.jsonl` 400/400 (`linkcheck.py`) | Bản gốc đã gửi (email/tệp đính kèm) nếu còn |
| `grader_1/2_result.csv` | NGƯỜI (theo nhóm khai báo) | 2 trong 6 người chấm HAFC được xác nhận trong `Paper/Giấy xác nhận tham gia.pdf` (mục 2: "6 người chấm điểm câu trả lời theo phương pháp chấm mù, 01/11–31/12/2026, ẩn danh, tự nguyện") | Commit `40868ab` (05/12 13:18); κ = 0,9326 chạy lại được; cột ghi chú có nội dung ở 122/400 dòng (người 1) và 127/400 dòng (người 2); giấy xác nhận ký 23/11 bởi TGĐ HAFC | **Không có** và **sẽ không bổ sung** hồ sơ gốc từng người chấm (email/thời điểm cá nhân) — việc ẩn danh theo giấy xác nhận loại trừ việc giữ vết đó; xác nhận cấp tổ chức là bằng chứng thay thế đã chốt |
| `grading_report.json` | MÁY | `run.py kappa --final` | Chạy lại ra đúng κ = 0,9326 (07/12) | — |
| `b3_sensitivity.jsonl` | MÁY | `run.py sensitivity` — phân tích **thăm dò**, không dùng để chọn tham số | Chạy lại được | — |
| `sufficiency/reviewer_1_result.csv`, `reviewer_2_result.csv` | NGƯỜI (2 thành viên nhóm Đức reviewer 1, Hiếu reviewer 2) | Chấm tay "bằng chứng đủ" (P0-4g) theo `rubric-bang-chung-du.md`, độc lập, nộp 14/12 | **Đã chấm** (48/48 dòng); `sufficiency.py score` chạy lại ra `sufficiency_report.json`: κ nhãn (10 dòng overlap) = 0,6154, κ theo ý = 0,6316 — đạt ngưỡng ≥ 0,6, không cần họp rà lại | — |

## 2. Lượt 30/11 `runs/2026-11-30-80q-mxbai-human-grading-final/` (giữ làm đối chiếu)

| Tệp | Loại | Ghi chú | Bằng chứng còn thiếu |
|---|---|---|---|
| `answers.jsonl` / `judge.jsonl` | AI | Claude Sonnet / Claude Opus (ghi trong tệp), 28/11 | — |
| `grader_*_result.csv` (κ = 0,8846) | NGƯỜI (theo nhóm khai báo) | Commit `525857d` (30/11); `linkcheck.py` OK 400/400 | Hồ sơ gốc như lượt chính |
| `user_study.csv` (RQ3, 6 dev, 24 lượt) | NGƯỜI (theo nhóm khai báo) | Buổi đo dùng `ask.py` trên retrieval `mxbai-embed-large`. Việc tham gia khảo sát (RQ3) của 6 cán bộ HAFC được xác nhận chung trong `Paper/Giấy xác nhận tham gia.pdf` mục 2 ("được phép tham gia **khảo sát** và chấm điểm… ẩn danh, tự nguyện"), cùng khung xác nhận với chấm mù. **Thiết kế bị nhiễu:** điều kiện gắn chặt với nhiệm vụ theo nhóm (A: công cụ ở N1/N3; B: công cụ ở N2/N4), không ghi thứ tự thực hiện → chỉ là kết quả **thăm dò** | Giấy xác nhận cho phép **việc tham gia có xảy ra**, không thay cho **nhật ký buổi đo**: ngày, vai trò/kinh nghiệm từng người, phân nhóm/thứ tự, bản ghi thời gian, câu trả lời gốc. **Giải trình** `completed=0` ở 5 lượt có thời gian < 10 phút (3 lượt điểm 2) vẫn còn mở |

> **Phát hiện 08/12 (manifest).** `manifest.json` của lượt 30/11 ghi `EMBED_MODEL = qwen3-embedding:0.6b`, nhưng `retrieval.jsonl` lại khớp với lượt mxbai 28/11. Vậy manifest đã bị sinh lại sau khi đổi model.
>
> **Phát hiện 08/12 (`reproduce.py`).** Trong lượt 30/11, 6 bảng retrieval và phần đầu của `REPORT.md` **không khớp** với `retrieval.jsonl` lưu cùng thư mục. Nhiều khả năng `REPORT.md` được sinh lại sau khi đổi model nhúng. Kappa, câu trả lời và phiếu chấm vẫn khớp. Vì vậy mọi số của lượt này phải tính lại từ `retrieval.jsonl` (`analysis.py`), không lấy từ `REPORT.md`.

## 3. Dữ liệu THẬT — dùng làm kết quả

| Tệp | Nội dung | Trạng thái |
|---|---|---|
| `HAFT_BaoCao_2_Case_80_Cau/` (98/160 và 45/160) | Điểm người chấm trên câu trả lời của 2 nhân viên công ty HAFT (một phụ trách frontend từ đầu, một mới tiếp nhận) cho cùng 80 câu — không phải câu trả lời hệ thống B0–B3 | **Không dùng** để đánh giá B0–B3 hay tính κ (khớp mục 4.5 Paper) |
| `HAFT_BaoCao_Claude_80_Cau/` | Báo cáo tổng hợp do Claude viết | Chỉ là tài liệu làm việc |

## 4. Điều kiện xử lý dữ liệu doanh nghiệp

| Nhánh | Mã HAFC có rời máy không | Cần |
|---|---|---|
| Retrieval, embedding (Ollama) | Không | — |
| Trả lời + judge bằng Claude (lượt 28/11, 05/12) | **Có** — ngữ cảnh chứa mã nguồn được gửi tới Claude | Văn bản HAFC đồng ý (gộp vào biên bản xác nhận, việc P0-2d) |
| `ask.py --claude` (dùng thử với dev) | **Có** | Như trên |

Mọi tài liệu còn ghi "chạy hoàn toàn cục bộ" (slide đợt 2, đợt 3) chỉ đúng với
thiết kế ban đầu; báo cáo cuối phải nêu đúng điều kiện của từng nhánh.

## 5. Việc của nhóm (chủ sở hữu điền)

- [x] Hồ sơ duyệt gold v1.0 — `Paper/Xác nhận 80 câu hỏi.pdf` (HAFC, 23/11/2026)
- [x] Xác nhận chấm mù + tham gia khảo sát RQ3 (ở mức tổ chức; không có hồ sơ gốc từng người do ẩn danh theo thiết kế) — `Paper/Giấy xác nhận tham gia.pdf` mục 2
- [ ] Nhật ký buổi đo RQ3 (ngày, phân nhóm/thứ tự, bản ghi thời gian) + giải trình `completed` — **đang xin HAFC ký xác nhận bổ sung**, chưa có bản ký
- [x] Phiên bản model Claude cho answer/judge 05/12 — trả lời `claude-sonnet-5`, chấm `claude-opus-5.5`, xác nhận bởi nhóm 14/12/2026
- [x] Văn bản HAFC đồng ý cho gửi mã tới Claude — `Paper/Giấy xác nhận tham gia.pdf` mục 3 (hiệu lực đến 31/12/2026)
- [x] Xác nhận phân công 7 thành viên (Phụ lục B) — `Paper/Phieu_xac_nhan_phan_cong_5TT.pdf`, 7/7 chữ ký, 11/12/2026

Nếu một mục **không có** hồ sơ gốc, dữ liệu tương ứng phải được trình bày là
"chưa xác minh" hoặc thu thập lại, không được tiếp tục gọi là dữ liệu người thật.
