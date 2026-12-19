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

> **Quy ước dùng từ.** Dữ liệu người chấm/người tham gia được **mã hóa bằng mã (bút danh)**, không gọi là "ẩn danh": hai người chấm mù nằm trong 6 người làm RQ3 và nhóm biết họ là ai. Hai chỗ dưới đây đặt trong dấu ngoặc kép là trích nguyên văn giấy xác nhận của HAFC (giấy dùng chữ "ẩn danh"), không phải cách dùng của nhóm.

> **Vì sao git log gốc (trước `aa192a1`, 11/12) không gửi được.** Mọi dòng dưới đây đánh dấu
> **[N]** ở một commit "nay không còn trong repo": lịch sử git trước `aa192a1` chứa commit của
> kho mã **HAFT-Trucking** (tài sản của HAFC) được nhóm lưu trực tiếp trong quá trình làm việc;
> giấy xác nhận tham gia của HAFC yêu cầu mã nguồn và các phiên làm việc liên quan phải giữ ẩn
> danh/không công bố ngoài phạm vi đề tài. Vì git log không tách được "chỉ ngày giờ commit" khỏi
> nội dung cây làm việc tại thời điểm đó (diff, blob) mà không viết lại lịch sử, nhóm đã **xóa bỏ
> lịch sử git trước 11/12/2026** thay vì cố lọc, để không lưu lại bản sao mã nguồn HAFC ở dạng có
> thể phục hồi. Hệ quả: không có cách cung cấp "git log" làm bằng chứng dấu thời gian cho các mốc
> trước 11/12 (gồm cả hai lượt chấm mù 05/12 và 30/11); bằng chứng thay thế cho các mốc này là
> `manifest.json` (`created_utc`), ngày nhóm khai báo (ghi rõ là khai báo, không phải git log) và
> các văn bản HAFC đã ký. Mốc **sau** 11/12/2026 (ví dụ lượt sinh lại 15/12, `ERRATA.md` E8/E9)
> có git log đầy đủ trong repo hiện tại vì không còn chứa mã nguồn HAFC trong cây làm việc đã commit.

## 1. Lượt chính `runs/2026-12-05-80q-qwen3-claude/`

| Tệp | Loại | Tạo bởi / khi nào | Bằng chứng hiện có | Bằng chứng còn thiếu |
|---|---|---|---|---|
| `questions.json` (gold v1.0) | AI soạn + NGƯỜI duyệt | 32 câu pilot soạn ≤ 15/11 (manifest pilot 15/11 23:56), chấm thử 16/11 (việc soạn có dùng Claude hay dịch vụ ngoài không: **[?]** chưa có hồ sơ); Claude Code rà soát lại 28/11 (`meta.revision_2026_11_28`); ghi duyệt bởi lập trình viên của HAFC ngày 2026-11-30 (câu `APPROVED … 2026-11-30` trong `meta` của tệp) **[N]** (nhóm xác nhận; không có hồ sơ riêng của mốc 30/11) | Commit `3bc0d4c` (28/11), `525857d` (30/11), cả hai **[N]** (commit nay không còn trong repo; lịch sử gộp từ `aa192a1` ngày 11/12); **`Paper/Xác nhận 80 câu hỏi.pdf`** — đại diện kỹ thuật + TGĐ HAFC ký xác nhận đã rà soát, thống nhất đúng 80 câu + đáp án tham chiếu (kèm phụ lục đối chiếu từng câu) | — |
| `retrieval.jsonl` | MÁY | `run.py retrieve`, `qwen3-embedding:0.6b` | Chạy lại được; `linkcheck.py` dựng lại 400/400 ngữ cảnh | — |
| `answers.jsonl` | AI | `claude-sonnet-5` (theo nhóm khai báo, không phải ID gọi CLI) qua subagent Claude Code (`claude_bridge.py`), 05/12 | Commit `c2daba4` **[N]** (commit nay không còn trong repo; lịch sử gộp từ `aa192a1` ngày 11/12); mốc kiểm chứng được: `manifest.json` `created_utc` 05/12/2026 04:40Z (lúc lập manifest, không phải lúc sinh câu trả lời). Nhóm khai báo phiên bản ngày 14/12/2026 (có trong bản nộp `7ed615d`), sau khi chạy; commit `8ea835c` (15/12) ghi vào `manifest.json`. `answers.jsonl` chỉ ghi `"claude"`; xem `ERRATA.md` E1 | — |
| `judge.jsonl` | AI | `claude-opus-5.5` (theo nhóm khai báo, không phải ID gọi CLI), chấm mù (`claude_bridge.py`) | Commit `c2daba4` **[N]** (commit nay không còn trong repo; lịch sử gộp từ `aa192a1` ngày 11/12); nhóm khai báo phiên bản ngày 14/12/2026 (bản nộp `7ed615d`), sau khi chạy, ghi vào `manifest.json` ở commit `8ea835c` (15/12); `judge.jsonl` chỉ ghi `"claude"`; khớp với Paper §6.6 ("Claude Opus (tham chiếu)") | — |
| `grader_1/2.csv` (phiếu trắng) | MÁY | `run.py sheet`; **dựng lại 07/12** từ bản trả về vì bản gốc bị ghi đè | Nội dung khớp `answers.jsonl` 400/400 (`linkcheck.py`) | Bản gốc đã gửi (email/tệp đính kèm) nếu còn |
| `grader_1/2_result.csv` | NGƯỜI (theo nhóm khai báo) | 2 trong 6 người chấm HAFC được nêu trong `Paper/Giấy xác nhận tham gia.pdf` (thực chất là giấy cho phép dùng mã nguồn; mục 4 cho phép cán bộ HAFC tham gia khảo sát và chấm điểm do nhóm tổ chức, trong đó nêu 6 người chấm điểm câu trả lời theo phương pháp chấm mù, 01/11/2026 đến 31/12/2026; mục 5: đại diện kỹ thuật của HAFC đã rà soát và thống nhất bộ 80 câu và đáp án; hiệu lực đến hết 31/12/2026) | Commit `40868ab` **[N]** (commit nay không còn trong repo; lịch sử gộp từ `aa192a1` ngày 11/12; lý do xóa lịch sử xem ghi chú ở đầu tệp này); κ = 0,9326 chạy lại được; cột ghi chú có nội dung ở 122/400 dòng (người 1) và 127/400 dòng (người 2); giấy xác nhận do TGĐ HAFC ký; bản quét lập ngày 14/12/2026, ngày 23/11 trên văn bản không phải ngày ký thực tế | **Không có** và **sẽ không bổ sung** hồ sơ gốc từng người chấm (email/thời điểm cá nhân, git log thời điểm gửi/nhận phiếu) — việc mã hóa người chấm theo giấy xác nhận, và việc xóa lịch sử git chứa mã HAFC theo yêu cầu ẩn danh, cùng loại trừ việc giữ vết đó; xác nhận cấp tổ chức là bằng chứng thay thế đã chốt |
| `grading_report.json` | MÁY | `run.py kappa --final` | Chạy lại ra đúng κ = 0,9326 (07/12) | — |
| `b3_sensitivity.jsonl` | MÁY | `run.py sensitivity` — phân tích **thăm dò**, không dùng để chọn tham số | Chạy lại được | — |
| `sufficiency/reviewer_1_result.csv`, `reviewer_2_result.csv` | NGƯỜI (2 thành viên nhóm Đức reviewer 1, Hiếu reviewer 2) | Chấm tay "bằng chứng đủ" (P0-4g) theo `rubric-bang-chung-du.md`, độc lập, nộp chậm nhất 14/12 16:37 (commit `8583363`) | **Đã chấm** (48/48 dòng); `sufficiency.py score` chạy lại ra `sufficiency_report.json`: κ nhãn (10 dòng overlap) = 0,6154, κ theo ý = 0,6316 — vượt ngưỡng ≥ 0,6 nhưng chỉ trên 10 dòng; chưa kết luận về độ tin cậy của phép chấm | — |

## 2. Lượt 30/11 `runs/2026-11-30-80q-mxbai-human-grading-final/` (giữ làm đối chiếu)

| Tệp | Loại | Ghi chú | Bằng chứng còn thiếu |
|---|---|---|---|
| `answers.jsonl` / `judge.jsonl` | AI | Claude Sonnet / Claude Opus (ghi trong tệp), 28/11 | — |
| `grader_*_result.csv` (κ = 0,8846) | NGƯỜI (theo nhóm khai báo) | Commit `525857d` **[N]** (commit nay không còn trong repo; lịch sử gộp từ `aa192a1` ngày 11/12); `linkcheck.py` OK 400/400 | Hồ sơ gốc như lượt chính |
| `user_study.csv` (RQ3, 6 dev, 24 lượt) | NGƯỜI (theo nhóm khai báo) | Buổi đo dùng `ask.py` trên retrieval `mxbai-embed-large`. `Paper/Giấy xác nhận tham gia.pdf` (giấy cho phép dùng mã nguồn): Mục 4 của giấy cho phép cán bộ HAFC tham gia khảo sát và chấm điểm do nhóm tổ chức, trong đó nêu 6 người chấm điểm câu trả lời theo phương pháp chấm mù (01/11/2026 đến 31/12/2026); mục 4 không nêu riêng buổi đo thời gian RQ3. Mục 5: đại diện kỹ thuật của HAFC đã rà soát và thống nhất bộ 80 câu và đáp án. Hiệu lực đến hết 31/12/2026. Bản quét lập ngày 14/12/2026; ngày 23/11 trên văn bản không phải ngày ký thực tế. (giờ lập bản quét: 14/12/2026 12:01.) **Cập nhật 17/12/2026:** buổi đo RQ3 nay **có xác nhận bằng văn bản** — `Paper/17-12-2026/thu-dinh-chinh-va-xac-nhan.pdf`, Phần C4, HAFC xác nhận buổi đo đã diễn ra (24 lượt); cột "Lý do chưa xong" của 5 lượt `completed=0` vẫn để trống. **Thiết kế bị nhiễu:** điều kiện gắn chặt với nhiệm vụ theo nhóm (A: công cụ ở N1/N3; B: công cụ ở N2/N4), không ghi thứ tự thực hiện → chỉ là kết quả **thăm dò** | Giấy mã nguồn không nêu riêng buổi đo RQ3 và không thay cho **nhật ký buổi đo**: ngày, vai trò/kinh nghiệm từng người, phân nhóm/thứ tự, bản ghi thời gian, câu trả lời gốc. **Giải trình** `completed=0` ở 5 lượt có thời gian < 10 phút (3 lượt điểm 2) vẫn còn mở |

> **Phát hiện 08/12 (manifest).** `manifest.json` của lượt 30/11 ghi `EMBED_MODEL = qwen3-embedding:0.6b`, nhưng `retrieval.jsonl` lại khớp với lượt mxbai 28/11. Vậy manifest đã bị sinh lại sau khi đổi model.
>
> **Phát hiện 08/12 (`reproduce.py`).** Trong lượt 30/11, 6 bảng retrieval và phần đầu của `REPORT.md` **không khớp** với `retrieval.jsonl` lưu cùng thư mục. Nhiều khả năng `REPORT.md` được sinh lại sau khi đổi model nhúng. Kappa, câu trả lời và phiếu chấm vẫn khớp. Vì vậy mọi số của lượt này phải tính lại từ `retrieval.jsonl` (`analysis.py`), không lấy từ `REPORT.md`.

## 3. Dữ liệu THẬT — dùng làm kết quả

| Tệp | Nội dung | Trạng thái |
|---|---|---|
| Thư mục báo cáo chấm 80 câu của nhân viên HAFC (nội bộ, không đưa vào bản public; 98/160 và 45/160) | Điểm người chấm trên câu trả lời của 2 nhân viên của HAFC (công ty; HAFT-Trucking là tên hệ thống) (một phụ trách frontend từ đầu, một mới tiếp nhận) cho cùng 80 câu — không phải câu trả lời hệ thống B0–B3 | **Không dùng** để đánh giá B0–B3 hay tính κ (khớp mục 4.5 Paper) |
| Thư mục báo cáo tổng hợp do Claude viết (nội bộ, không đưa vào bản public) | Chỉ là tài liệu làm việc |

## 4. Điều kiện xử lý dữ liệu doanh nghiệp

| Nhánh | Mã HAFC có rời máy không | Cần |
|---|---|---|
| Retrieval, embedding (Ollama) | Không | — |
| Trả lời + judge bằng Claude (lượt 28/11, 05/12) | **Có** — ngữ cảnh chứa mã nguồn được gửi tới Claude | Văn bản HAFC đồng ý (gộp vào biên bản xác nhận, việc P0-2d) |
| `ask.py --claude` (dùng thử với dev) | **Có** | Như trên |

Mọi tài liệu còn mô tả cả hệ thống là không gửi mã ra ngoài (slide đợt 2, đợt 3) chỉ đúng với
thiết kế ban đầu; báo cáo cuối phải nêu đúng điều kiện của từng nhánh.

## 5. Việc của nhóm (chủ sở hữu điền)

- [x] Hồ sơ duyệt gold v1.0 — `Paper/Xác nhận 80 câu hỏi.pdf` (HAFC; bản quét lập ngày 14/12/2026; ngày 23/11 trên văn bản không phải ngày ký thực tế)
- [x] Giấy cho phép dùng mã nguồn và chấm mù (mục 4 nêu khảo sát và chấm điểm, 6 người chấm mù, nhưng **không** nêu riêng buổi đo thời gian RQ3; không có hồ sơ gốc từng người do mã hóa theo thiết kế) — `Paper/Giấy xác nhận tham gia.pdf`
- [x] Xác nhận buổi đo RQ3 đã diễn ra (24 lượt, khớp `user_study.csv`) — `Paper/17-12-2026/thu-dinh-chinh-va-xac-nhan.pdf`, Phần C4, ký 17/12/2026. **Còn mở:** cột "Lý do chưa xong" cho 5 lượt `completed=0` vẫn để trống trên văn bản (HAFC hoặc người tham gia chưa điền); văn bản không thay cho nhật ký gốc (phân nhóm/thứ tự, bản ghi thời gian cá nhân)
- [x] Phiên bản model Claude cho answer/judge 05/12 — trả lời `claude-sonnet-5`, chấm `claude-opus-5.5`; **nhóm khai báo ngày 14/12/2026** (bản nộp `7ed615d`), sau khi chạy; ghi vào `manifest.json` ở commit `8ea835c` (15/12/2026). Là tên nhóm khai báo, không phải ID gọi CLI, không kiểm chứng được từ dữ liệu lượt
- [x] Văn bản HAFC đồng ý cho gửi mã tới Claude — `Paper/Giấy xác nhận tham gia.pdf` mục 3 (hiệu lực đến 31/12/2026)
- [x] Xác nhận phân công 7 thành viên (Phụ lục B) — `Paper/Phieu_xac_nhan_phan_cong_5TT.pdf`, 7/7 chữ ký; phiếu ghi tay 11/12/2026; tệp Word lập 14/12/2026 13:35, PDF 14:26; ngày ký thực tế **[?]**

Nếu một mục **không có** hồ sơ gốc, dữ liệu tương ứng phải được trình bày là
"chưa xác minh" hoặc thu thập lại, không được tiếp tục gọi là dữ liệu người thật.
