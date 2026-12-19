# Lượt sinh lại 15/12/2026 (`2026-12-15-regen-isolated`)

**Trạng thái: đã đóng băng ngày 16/12/2026 (nhóm đồng ý), đã có điểm người.** **Cập nhật 16/12/2026:** hai người chấm mù đã chấm lại 424 dòng (400 mới + 24 mồi; nhận phiếu 16/12/2026; κ có trọng số 0,727). Điểm người TB: B0 1,369; B1 1,431; B1f 1,613; B2 1,113; B3 1,650. B1f − B1 = +0,181 [0,088; 0,288], p-Holm 0,002; B3 − B1f = +0,038 [−0,050; 0,113], p-Holm 0,189: chưa phân biệt được. Nhóm đọc toàn văn 40 dòng cờ ngày 16/12: 0 sai gán, 0 rò. Nguồn: `human_report.json` (tính từ `human_scores.csv`; `python reproduce.py runs/2026-12-15-regen-isolated` tính lại và so khớp) và `regrade_report.json` (thư mục khóa riêng: κ trên cả 424 dòng, dòng mồi, trước/sau). Lượt này đổi ba yếu tố cùng lúc nên được báo cạnh lượt 05/12, không thay lượt 05/12.

## Mục đích

Lượt 05/12 (`2026-12-05-80q-qwen3-claude`) có 11 dòng sai gán (câu trả lời của một câu hỏi lưu nhầm dưới khóa của câu khác) và 4 + 2 dòng rò ngữ cảnh (11 dòng sai gán do giảng viên và nhóm nêu; các dòng rò mang nhãn "agent đọc tay 15/12, chờ nhóm xác nhận", xem `docs/report/danh-sach-dong-nghi-van.md`). Lượt này sinh lại cả 400 câu trả lời và 400 điểm judge bằng luồng mới (mỗi prompt một lời gọi `claude -p` riêng, khóa `(câu hỏi, cấu hình)` do mã đặt, không do model) để có số liệu không mang các lỗi đó. Lượt 05/12 không bị sửa; nó vẫn là lượt đóng băng đã nộp.

## Nguồn

Sao chép nguyên văn từ lượt 05/12: `questions.json`, `retrieval.jsonl` (ngữ cảnh truy hồi, các id đơn vị đóng gói; không truy hồi lại, không gọi embedding), `manifest.json` (đã sửa: `run_id`, `derived_from`, `models_used`, `human_grading`, bỏ `user_study`, thêm `regen_created_utc`, `python_regen`, `platform_regen`, `frozen: false`; sửa ngày 15/12: `created_utc` = `regen_created_utc` (giá trị chép từ lượt 05/12 chuyển vào `derived_from.source_created_utc`), `params.ROOT` = `<redacted>` (là đường dẫn máy cá nhân ở lượt 05/12), `python` = 3.12.16). Không sao chép: câu trả lời, judge, phiếu chấm, `linkage*`, `sufficiency*`.

## Khác biệt so với lượt 05/12 (ba yếu tố đổi cùng lúc)

1. **Giao thức**: nhóm tác nhân con (05/12) thành một lời gọi `claude -p` riêng cho mỗi dòng, khóa `(câu hỏi, cấu hình)` do mã đặt.
2. **Phiên bản model**: lượt 05/12 khai `sonnet-5` (trả lời) và `opus-5.5` (judge, ghi `claude-judge`, phiên bản không ghi lúc chạy); lượt này khai `claude-sonnet-5-5` và `claude-opus-5-5`. Tên model đổi nhãn giữa hai lượt; không chứng minh được hai nhãn là cùng một phiên bản.
3. **Sửa 11 dòng sai gán** của lượt 05/12.

Ba yếu tố đổi cùng lúc nên chênh lệch điểm judge giữa hai lượt **không** quy được cho riêng một yếu tố nào.

## Giao thức

| Mục | Giá trị |
|---|---|
| Lệnh | `claude_bridge.py answer … claude-sonnet-5-5 --workers 4`, `import-answers`, `judge … claude-opus-5-5 --workers 4`, `import-judge` (đặt `EXP_RESULTS_DIR` và `EXP_QUESTIONS_PATH` về thư mục này; thư mục làm việc: `work/`) |
| CLI | Claude Code 2.1.334 (`claude_run_meta.json`) |
| Cờ cô lập | `--tools` rỗng, `--strict-mcp-config`, `--disable-slash-commands`, `--setting-sources` rỗng, `--no-session-persistence`, system prompt cố định, thư mục làm việc rỗng mới cho mỗi lời gọi |
| `--bare` | **không bật** (không có `ANTHROPIC_API_KEY`); `bare_setting` thật ghi trong `claude_run_meta.json` |
| Model khai báo | trả lời `claude-sonnet-5-5`; judge `claude-opus-5-5` |
| Model báo về (`model_reported`) | mọi dòng báo đúng tên đã khai; 397/400 dòng trả lời và 336/400 dòng judge còn kèm `claude-haiku-5-5`, là model phụ trợ của CLI (không coi là model khác) |
| Temperature, seed | không đặt được qua CLI; `TEMPERATURE`/`SEED` trong manifest không áp dụng cho lượt này |
| Prompt | giữ `run.ANSWER_PROMPT`, `run.JUDGE_PROMPT`; judge mù (mã `r_…`, thứ tự ngẫu nhiên, không nhãn cấu hình) |
| Số lời gọi | 400 trả lời + 400 judge + 1 chấm lại H01/B2 (18:55) = 801; nhật ký (`work/answer.log`, `work/judge.log`) chỉ có dòng tiến độ, không có cảnh báo lỗi hay gửi lại |
| Thời gian (UTC, đồng hồ máy) | trả lời 10:51:44Z → 11:05:10Z (13 phút 26 giây); judge 11:05:19Z → 11:10:31Z (5 phút 12 giây) |

**Giới hạn của cô lập (`probe` 15/12).** Tên thư mục `…-regen-isolated` chỉ là nhãn lúc dựng, **không** khẳng định đã cô lập hoàn toàn. Probe báo `isolated_cleanly=False` vì model từ chối chép lại ngữ cảnh, nên không chứng minh được bằng mẫu thử; ngữ cảnh đầu vào đo được khoảng 1.013 + 4 token, nhỏ hơn nhiều so với kích thước các tệp `CLAUDE.md`, bộ nhớ và skill, nên nhiều khả năng các tệp đó không được nạp. Đây là bằng chứng gián tiếp, **không** phải bằng chứng cô lập hoàn toàn (con số này cũng chưa có đối chứng nền: chưa gọi một lời gọi `ok` cùng cờ để đo token nền của CLI). Probe chạy lúc 17:29 (giờ máy), **trước** khi `claude_cli.py` có dạng cuối (17:46); `claude_run_meta.json` ghi cờ thật của lượt chạy, probe thì chỉ là bằng chứng gián tiếp về cấu hình sớm hơn. Không đặt được seed. Mã HAFC được gửi tới Claude trong lần gọi 15/12 (801 lời gọi: 400 trả lời + 400 judge lúc 17:51–18:10 giờ máy và 1 lời judge lại H01/B2 lúc 18:55, sau khi bản quét giấy mã nguồn lập ngày 14/12); **cập nhật 19/12/2026:** HAFC đã xác nhận lần gửi này (mục B8 của thư đính chính đã ký, `report/Paper/17-12-2026/thu-dinh-chinh-va-xac-nhan.pdf`) — "Đồng ý trước khi dùng", hình thức lời nói, ngày đồng ý 11/12/2026. Câu trả lời sinh từ mã HAFC gửi tới Claude trong hạn **31/12/2026** của Giấy mã nguồn.

## Kiểm tra liên kết và đọc tay

- `linkcheck.py … --write` (chỉ trên thư mục này): 400/400 cặp liên kết đúng băm (`ok`); phép kiểm cũ `grounding.check`: 0/400 cờ; phép `question_alignment`: **40/400 cờ** (6 cờ `idents_missing`, 34 cờ `other_question`, theo `linkage_report.json`). Phép này dương tính giả nhiều (xem `grounding.py`).
- Đọc tay: 40 dòng bị cờ được nhóm đọc toàn văn và xác nhận ngày 16/12/2026: 40/40 không vấn đề (0 sai gán, 0 rò); nhãn từng dòng ở `doc-40-dong.md` và `read_by_hand.json` (6 dòng cờ `idents_missing`: L16/B0, L16/B1, L16/B1f, L16/B2, L16/B3, T11/B3). Thêm 40 dòng không cờ chọn ngẫu nhiên (seed 20261215, tập 360 dòng không cờ), chỉ đọc phần đầu, và kiểm bằng chương trình trên cả 400 dòng với đường dẫn `src/…`, `web/…` không có trong ngữ cảnh của chính dòng (6 dòng; đều là tên tệp nêu như phần "thiếu gì" hoặc phỏng đoán có "probably"). 320 dòng không cờ còn lại chưa được đọc toàn văn; 30 cờ cũ ngoài 11 ca của lượt 05/12 vẫn chưa được ai đọc.

## Số liệu judge tự động (thăm dò; điểm người ở đầu tệp)

Xem `before_after_judge.json` (judge 05/12 ghi `claude-judge`, phiên bản không ghi lúc chạy).

**Sửa lỗi tách điểm (15/12).** `claude_bridge._parse_score` ban đầu lấy chữ số 0/1/2 đầu tiên trong lời judge; lời lập luận có "<10 m…" làm 3/400 điểm sai (H18/B0 lưu 1, đúng 2; H19/B0 lưu 0, đúng 1; I06/B1 lưu 2, đúng 0). Mã đã sửa (chỉ nhận chữ số ở dòng cuối); 3 điểm được tính lại từ lời judge đã lưu, không gọi lại model; một lời judge (H01/B2) không có chữ số điểm ở cuối nên judge lại bằng một lời gọi `claude -p` (cùng model `claude-opus-5-5`), ra điểm 1, bằng điểm cũ. Bản trước khi sửa: `work/judge_raw.jsonl.bak-*`, `judge.jsonl.bak-*`; lời judge bị thay: `work/judge_rows_replaced.jsonl`. Các số dưới đây là **sau khi sửa**; số in trong các bản trước (B0 1,325; B1 1,400; B1f − B1 +0,225; 99/400 dòng đổi) là số trước khi sửa.

- Điểm judge trung bình theo cấu hình, 05/12 → 15/12: B0 1,500 → 1,350; B1 1,650 → 1,375; B1f 1,750 → 1,625; B2 1,3125 → 1,100; B3 1,6375 → 1,5875. 96/400 dòng đổi điểm judge.
- 11 dòng sai gán cũ: tổng điểm judge 1 → 19 (tối đa 22).
- 389 dòng còn lại: 86 dòng đổi điểm (79 giảm, 7 tăng). Vậy khác biệt giao thức và phiên bản model (xem "Khác biệt…") tự nó làm đổi điểm judge; hiệu ứng "sửa lỗi sai gán" và hiệu ứng "đổi giao thức/model" **chưa tách riêng được** bằng dữ liệu này.
- `analysis.json` (chạy `analysis.analyse` trên thư mục này, không đo token): judge B1f − B1 +0,250 [0,1375; 0,375], p Holm 0,0004; B3 − B1f −0,0375 [−0,125; 0,0375], p Holm 0,3657. Đây là judge tự động, thăm dò; không kết luận về B3 so với B1f.
- Trong `before_after_judge.json`, hiệu B3 − B1f trên 389 dòng (khối `without_11_misassigned`) được tính lại thành +0,0556 (05/12) và −0,0417 (15/12); bản trước ghi +0,0417 và −0,0556, lệch so với các giá trị trung bình cùng tệp (1,8056 − 1,75; 1,5833 − 1,625).

## Việc đã xong (16/12/2026)

- Nhóm đọc toàn văn 40 dòng cờ, `read_confirmed_by_group: true`.
- Hai người chấm mù chấm lại 424 dòng; `regrade.py score` cho `regrade_report.json` (thư mục khóa riêng); `regrade.py export` ghi `human_scores.csv` (400 dòng mới, đã bỏ mã mù, không có câu trả lời) và `human_report.json` vào thư mục này.
- `fill_placeholders.py` đã điền số vào báo cáo, paper, slide.
- Đóng băng: `manifest.json` `frozen: true`. Từ đây không sửa tệp trong thư mục này; đính chính ghi vào `ERRATA.md`.

## Tệp

`answers.jsonl` (có `context_hash`, `prompt_hash`; băm câu trả lời tên `answer_sha256` nằm ở `work/answers_raw.jsonl`, còn `answer_hash` nằm ở `linkage.jsonl`, nơi nối câu hỏi, ngữ cảnh, câu trả lời và điểm judge), `judge.jsonl` (kết quả đã nhập; `.bak-*` là bản trước khi sửa tách điểm), `linkage.jsonl`, `linkage_report.json`, `analysis.json`, `before_after_judge.json`, `read_by_hand.json`, `fill_inputs.json`, `claude_run_meta.json`, `read_by_hand_todo.md` (mã 40 dòng cờ), `doc-40-dong.md` (nhãn 40 dòng cờ), `human_scores.csv` và `human_report.json` (điểm người đã bỏ mã mù và thống kê tính từ đó), `regrade/` (phiếu trắng và nhật ký gửi/nhận; `grader_1.csv` = người chấm G1, `grader_2.csv` = G2, **không** trùng nhãn R1/R2 của lượt 05/12; phiếu ở đây là phiếu trắng, phiếu đã chấm nằm ở thư mục khóa riêng), `work/` (`answers_raw.jsonl`, `judge_raw.jsonl`, `judge_key.json` là bảng mã mù của judge, nhật ký, mốc giờ).

## Phạm vi đưa vào bản public

Không đưa `work/` (có `judge_key.json`, `answers_raw.jsonl`, `judge_raw.jsonl*`, `judge_rows_replaced.jsonl`) và `regrade/*.csv` vào bản public; không đưa khóa phiếu mù/seed (ở ngoài repo). Lời trả lời và ngữ cảnh chứa mã HAFC phải gỡ theo quy tắc Q6 trước khi công bố. `answers.jsonl` (có mã HAFC nguyên văn) không vào bản public; `reproduce.py` cho lượt này chỉ chạy ở repo riêng của nhóm.
