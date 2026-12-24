# Đính chính cho các lượt thực nghiệm đã đóng băng

Các thư mục `runs/<lượt>/` là dữ liệu đã đóng băng: `reproduce.py` dựng lại
`REPORT.md`, κ và chuỗi hash bằng chứng từ chính các tệp trong đó, nên chỉ cần
sửa một byte là kiểm chứng FAIL. Thông tin biết thêm sau khi đóng băng được ghi
ở tệp này, **không** ghi vào tệp trong `runs/*`.

**Quy định:**

1. Không sửa, thêm hay xoá tệp trong `runs/<lượt>/` sau khi lượt đó đã đóng băng.
   **Ngoại lệ đã xảy ra, ghi để không ai hiểu nhầm là "chưa từng sửa":** `manifest.json` của
   lượt 05/12 được sửa một lần sau đóng băng, ở commit `8ea835c` (15/12/2026): thêm tên mô
   hình khai báo sau và ghi chú khai báo (E1). Tệp `manifest.json` của lượt 30/11 cũng có một
   khoá ghi chú `correction_2026_12_08` nằm trong chính tệp (E5). Dữ liệu đo, câu trả lời,
   điểm chấm trong các lượt không bị sửa.
2. Mọi đính chính ghi vào tệp này: ngày ghi, lượt và tệp liên quan, nội dung, nguồn
   hoặc người xác nhận, lý do.
3. Trước mỗi lần push, chạy `python reproduce.py` (mặc định lượt 05/12) và chỉ push
   khi kết quả là 0 FAIL. Không chạy `python linkcheck.py runs/<lượt>` trên lượt đã
   đóng băng, vì lệnh này ghi đè `linkage_report.json`; `reproduce.py` chạy trên bản sao.

---

## E1. Lượt `runs/2026-12-05-80q-qwen3-claude`: phiên bản mô hình Claude (khai báo sau)

- **Ngày ghi:** 15/12/2026 (cập nhật vòng 3, quyết định Q9 = B).
- **Tệp liên quan:** `runs/2026-12-05-80q-qwen3-claude/manifest.json`, khoá
  `models_used.answer` và `models_used.judge`.
- **Nội dung lúc đóng băng:** phiên bản mô hình **không được ghi lại** lúc chạy;
  `answers.jsonl` và `judge.jsonl` chỉ ghi `"claude"`. Bản `manifest.json` ở commit
  `aa192a1` (11/12) không có tên model.
- **Khai báo sau của nhóm:**

  | Vai trò | Mô hình theo nhóm khai báo (không phải ID gọi CLI) | Cách chạy |
  |---|---|---|
  | Sinh câu trả lời | `claude-sonnet-5` | subagent Claude Code qua `claude_bridge.py` |
  | Giám khảo LLM (mù cấu hình) | `claude-opus-5.5` | subagent Claude Code qua `claude_bridge.py` |

- **Nguồn và ngày:** nhóm khai báo ngày **14/12/2026**, sau khi chạy lượt 05/12. Chứng
  cứ: bản nộp cho thầy `7ed615d` (14/12/2026 17:33) đã có tên model và chữ "confirmed by
  team 2026-12-14" trong `manifest.json` (commit `7ed615d` **có trong repo riêng của nhóm,
  không có trong repo public**; kiểm bằng `git cat-file -t 7ed615d` ở từng repo ngày 15/12/2026,
  vòng 4). Commit `8ea835c` (15/12/2026) ghi lại khai báo
  này vào manifest của repo riêng. Tên mô hình là **tên do nhóm khai báo, không phải ID
  gọi CLI** và không kiểm chứng được từ dữ liệu của lượt; khi trích dẫn, ghi "theo nhóm
  khai báo sau khi chạy". Các lượt sau dùng `model_reported` do CLI trả về.
- **Quyết định về tệp (Q9 = B, 15/12/2026):** `manifest.json` được **giữ nguyên như bản
  thầy đã xem** (bản nộp `7ed615d`, trùng bản HEAD của repo riêng; coordinator đã khôi
  phục tệp về bản HEAD sau khi một lần thử trả về bản `aa192a1`). Lý do: thầy đã đọc bản
  có tên model; làm biến mất nội dung đó khỏi tệp "đóng băng" còn gây nghi ngờ hơn là
  ghi rõ.
  - Hệ quả đã biết: `REPORT.md` dựng lại từ manifest HEAD khác tiêu đề của
    `REPORT.md` đã đóng băng (dòng `- Models used:` của `REPORT.md` được dựng từ
    `manifest["models_used"]`), và hash `manifest.json` trong `linkage_report.json` không
    còn trùng tệp hiện tại; `reproduce.py` trước khi sửa báo `11 PASS, 1 FAIL` (mục
    `report: (header)`) trên manifest này (R2 vòng 2, kiểm lại bằng bản sao).
  - **Nguyên nhân hash lệch (đã tính lại ngày 15/12/2026, vòng 4):** `linkage_report.json`
    ghi `manifest.json` = `ec033468c5e82731` (sha256, 16 ký tự đầu, tính trên đúng các byte
    của tệp theo hàm `file_hash` của `linkcheck.py`). Giá trị này bằng hash của bản
    `manifest.json` ở commit `aa192a1` (11/12, chưa có tên mô hình) **khi kết thúc dòng là
    CRLF**: bản `aa192a1` trong git (LF) cho `3c80a4951dc6d971`, đổi sang CRLF cho
    `ec033468c5e82731`. Bản hiện tại (HEAD `8ea835c`, trùng byte với bản nộp `7ed615d`) cho
    `a1c2126e54fa99e4` (LF) hoặc `2b22b93cc8debb15` (cây làm việc Windows). Vậy hash cũ là
    của bản manifest **trước** khai báo tên mô hình, được tính trên máy Windows có kết thúc
    dòng CRLF; hash lệch vì nội dung tệp đã đổi (thêm tên mô hình), không phải vì tệp bị sai.
    Cách kiểm lại: tính `hashlib.sha256(bytes).hexdigest()[:16]` của `git show <commit>:<đường dẫn>`
    (đổi CRLF khi cần). Hai nguyên nhân khác (đổi tay không ghi lại, hoặc bản không có trong
    git) không phát hiện được từ ba bản này; đây là kết luận về ba bản đã tính, không phải về mọi bản có thể có.
  - Cách xử lý: `reproduce.py` **chỉ bỏ phần `answer:` và `judge:` của dòng `- Models used:`**
    trong `REPORT.md` (tên mô hình khai báo sau) khi so `REPORT.md`; phần `embedding:` của
    dòng đó, dòng `- Ollama digests:` và mọi dòng, bảng khác vẫn được so (sửa `corpus_commit`,
    tham số hay tên embedding đều phải FAIL). Gói sửa mã: PK14 rồi
    CODE-B vòng 4 (`reproduce.py`, `tests/test_reproduce_manifest.py`). Kiểm ngày 15/12/2026
    (bản sao manifest HEAD): `python reproduce.py` cho **12 PASS, 0 FAIL, 0 SKIP**.
    (Mô tả vòng 3 "bỏ qua các trường manifest" là chưa chính xác và đã được thay bằng đoạn này.)
  - "Giữ nguyên" nghĩa là: không tiếp tục sửa sau bản thầy đã xem. Không có nghĩa tệp chưa
    bao giờ đổi sau đóng băng: tệp đã đổi một lần ở `8ea835c` (xem quy định 1).
  - Dòng này là khai báo, không phải dữ liệu đo.
- **Việc cho các lượt sau:** ghi tên và phiên bản mô hình ngay lúc import câu trả lời
  hoặc điểm giám khảo (`model_reported`), không bổ sung sau (kế hoạch, mục 1.10).

---

## E2. Lượt `runs/2026-12-05-80q-qwen3-claude` và lượt 28/11, 30/11: dòng sai gán và rò ngữ cảnh (đính chính chờ kết luận)

- **Ngày ghi:** 15/12/2026.
- **Tệp liên quan:** `answers.jsonl`, `results/*`, `retrieval.jsonl` của các lượt nêu dưới đây (đều giữ nguyên, không sửa).
- **Nguồn:** quét bằng bộ quét định danh của nhóm ngày 15/12/2026 (nay là `grounding.py` và `linkcheck.py`), sau đó đọc tay từng dòng; chi tiết từng dòng ở `docs/report/danh-sach-dong-nghi-van.md` (nội bộ).
- **Trạng thái (cập nhật 15/12/2026, vòng 5): lượt sinh lại đã chạy, chờ chấm lại của người.** Lượt `runs/2026-12-15-regen-isolated/` đã sinh 400 câu trả lời và 400 điểm judge ngày 15/12/2026 (mục E8); lượt này **chưa đóng băng** và chưa có điểm người. Đính chính này chỉ ghi các dòng đã xác định ở lượt 05/12 và lượt 28/11, 30/11; **không** rút ra hệ quả cho so sánh giữa các cấu hình (B3 so với B1f), vì chưa có điểm người của lượt mới.

**Lượt 05/12: 11 dòng câu trả lời thuộc câu hỏi khác (sai gán khoá).** Cả 11 dòng đều được hai người chấm cho 0/0:
H06/B3, H07/B3, I13/B3, I14/B3, I15/B3, T18/B3, T19/B3, T20/B3, L13/B0, L14/B0, L15/B0.
Trong đó 10 dòng thầy đã nêu; T18/B3 do nhóm phát hiện thêm khi đọc tay (câu trả lời mô tả nội dung câu T19). Có 7 dòng thuộc cấu hình B3 theo danh sách của thầy, cộng T18/B3 là 8 dòng B3.
I14/B3 và I15/B3 không bị kiểm tra grounding bằng định danh bắt được (ngữ cảnh chồng nhau trong mô-đun `roles`).

**Lượt 05/12: 4 dòng rò ngữ cảnh mức P0**, trả lời đúng câu hỏi nhưng dùng mã chỉ có trong ngữ cảnh của cấu hình khác: H08/B0, H08/B2, L15/B2, T10/B0.
**2 dòng mức P1**: I04/B1, I04/B2. Đã đọc tay ngày 15/12/2026, nghiêng về rò (I04/B2 có câu tự thừa nhận dùng "other prompts"). Nhãn: **agent đọc tay 15/12, chờ nhóm xác nhận** (không phải xác nhận của HAFC; quyết định Q-d1 vòng 5: không xác nhận thay nhóm). Nguyên nhân rò chưa được xác lập; các giả thuyết chỉ là giả thuyết.

> **Ô xác nhận của nhóm (chờ nhóm điền, một câu có ngày):** "Nhóm 5TT đã đọc và xác nhận các dòng sai gán, rò và nghi rò nêu trong mục này, ngày ……/……/2026, người xác nhận: ……………." Chưa điền thì nhãn "agent đọc tay 15/12, chờ nhóm xác nhận" giữ nguyên ở mọi tài liệu.

**Lượt 28/11 và 30/11** (dùng chung `answers.jsonl`): 2 dòng sai gán, tráo nhau: H05/B2 và H06/B2 (câu trả lời của H05 nằm ở H06 và ngược lại). Đọc tay ngày 15/12/2026: H11/B0 trả lời đúng câu hỏi của nó, nghiêng về rò cấu hình mức nhẹ (P1; nhãn: agent đọc tay 15/12, chờ nhóm xác nhận) và H15/B2 nhiều khả năng là dương tính giả (P2); hai dòng này không tính là sai gán.

**Giới hạn của việc phát hiện:** bộ quét theo định danh không bắt hết (đã biết bỏ sót I14/B3, I15/B3) và có dương tính giả đã biết (I17/B1, T09/B0, L07/B0). Danh sách này là cận dưới của lỗi, không phải bảo đảm đầy đủ.

**Đã làm và việc tiếp theo (cập nhật 15/12/2026):** đã sinh lại bằng luồng mới (mỗi prompt một lời gọi `claude -p`, có cờ giảm nạp ngữ cảnh) vào lượt `2026-12-15-regen-isolated` (xem E8). Lệnh `probe` đã chạy thật ngày 15/12/2026 nhưng cho `isolated_cleanly=False`, nên mức cô lập **chưa kiểm chứng đầy đủ**. Việc còn lại: hai người chấm chấm lại mù. Khi có điểm người, bổ sung mục này (không sửa lùi). Ở lượt mới, agent đọc tay 40 dòng cờ và 40 dòng không cờ (chỉ đọc đầu/cuối câu trả lời) và không thấy dòng sai gán hay rò; nhãn là **"agent đọc tay 15/12, chờ nhóm xác nhận"**, chưa phải kết luận của nhóm hay của HAFC.

---

## E3. `manifest.json` của lượt đóng băng chứa đường dẫn máy cá nhân

- **Ngày ghi:** 15/12/2026.
- **Tệp liên quan:** `runs/*/manifest.json`, khoá `params.ROOT`: là đường dẫn tuyệt đối trên máy của người chạy, không phải đường dẫn trong repo.
- **Nội dung:** giá trị này được giữ nguyên vì tệp đã đóng băng (sửa sẽ làm `reproduce.py` FAIL).
- **Quyết định về bản public:** chờ người dùng (Q6); chưa làm gì ở bản public.

---

## E4. Phần Claude của các lượt chạy qua CLI: nhiệt độ và seed không điều khiển được

- **Ngày ghi:** 15/12/2026.
- **Tệp liên quan:** `runs/*/manifest.json`, khoá `params` (`TEMPERATURE`, `SEED`).
- **Nội dung:** `TEMPERATURE=0,0` và `SEED=42` trong manifest áp dụng cho phần mô hình cục bộ (Ollama). Với phần Claude chạy qua `claude -p`, CLI không cho đặt nhiệt độ hay seed, nên hai giá trị này **không** mô tả cách sinh câu trả lời và chấm của Claude; kết quả Claude không bảo đảm lặp lại được từng chữ.
- **Việc cho các lượt sau:** ghi cờ CLI, phiên bản CLI và `model_reported` vào `claude_run_meta.json`; không in lại `TEMPERATURE`/`SEED` như thể áp dụng cho Claude.

---

## E5. Lượt `runs/2026-11-30-80q-mxbai-human-grading-final`: `params` ghi nhầm tên mô hình (khai báo sau)

- **Ngày ghi:** 15/12/2026.
- **Tệp liên quan:** `runs/2026-11-30-80q-mxbai-human-grading-final/manifest.json`, khoá `params`
  (`EMBED_MODEL`, `CHAT_MODEL`, `JUDGE_MODEL`) và khoá ghi chú `correction_2026_12_08`.
- **Nội dung:** `params.EMBED_MODEL` trong tệp ghi `qwen3-embedding:0.6b`, trong khi lượt này
  dùng `mxbai-embed-large` (theo `models_used.embedding` trong cùng tệp và `analysis.json`;
  `retrieval.jsonl` trùng lượt 28/11 dùng mxbai). `params.CHAT_MODEL` (`qwen2.5-coder:3b`) và
  `params.JUDGE_MODEL` (`llama3.1:8b`) cũng không phải mô hình đã dùng (câu trả lời do Claude Sonnet,
  judge do Claude Opus, theo `models_used`). Giá trị trong `params` **không đổi** (tệp đóng băng).
  Nhóm chỉ thêm một khoá ghi chú trong chính tệp, `correction_2026_12_08`, đề ngày 08/12/2026
  (ngày do nhóm ghi). Đó là **ghi chú thêm, không phải sửa giá trị**: khi đọc, dùng
  `models_used`, không dùng `params.*MODEL`.
- **Mốc thời gian liên quan:** `created_utc` của manifest này là `2026-12-05T04:26:17+00:00`: đó là
  thời điểm lập manifest thư mục 30/11 (sinh lại ngày 05/12), không phải lúc sinh câu trả lời của lượt 30/11.
- **Nguồn:** `analysis.json` (lượt 05/12) cho `embed_model` của lượt chính; `manifest.json` của lượt 30/11.
- **Dòng này là đính chính về nhãn mô hình, không phải dữ liệu đo.**

---

## E6. Bảng 6.15 của báo cáo Word bản nộp: sáu khoảng tin cậy sai (hai lỗi chép, bốn lệch nhỏ)

- **Ngày ghi:** 15/12/2026.
- **Tệp liên quan:** `report/Paper/Bao_cao_IT5440_5TT_Truy_hoi_dan_huong_boi_do_thi_goi_ham.docx`, Bảng 6.15
  (bản nộp thầy chấm lần 2, `7ed615d`); số đúng ở `runs/2026-12-05-80q-qwen3-claude/analysis.json`, khoá `secondary_answer_human`.
- **Nội dung:** bản nộp ghi B3 − B1f = −0,069 với CI `[−0,219; 0,069]` và B1f − B1 với CI
  `[0,025; 0,312]`. Số trong `analysis.json` là `[−0,2188; 0,075]` và `[0,0187; 0,3125]`. Cùng báo cáo, ở đoạn văn khác, đã ghi 0,075 (theo rà soát vòng 3). Đây là **lỗi chép**, không phải
  số đo khác. Hai hàng chính (B3 − B1f, B1f − B1) khớp `analysis.json` sau khi sửa.
- **Bốn hàng thăm dò, khoảng tin cậy lệch nhỏ (bổ sung vòng 5, theo R1 vòng 4):** tính lại bằng
  `analysis.paired_ci` (seed 42), chênh, thắng/hòa/thua và p của cả bảy hàng đều khớp; riêng khoảng tin cậy của bốn hàng thăm dò lệch tối đa 0,007:

  | Hàng (thăm dò) | CI trong bản nộp | CI tính lại |
  |---|---|---|
  | B3 − B0 | [−0,050; 0,419] | [−0,056; 0,419] |
  | B3 − B1 | [−0,094; 0,269] | [−0,094; 0,275] |
  | B3 − B2 | [0,125; 0,525] | [0,119; 0,531] |
  | B1f − B2 | [0,219; 0,569] | [0,219; 0,575] |

  Nguyên nhân của chênh lệch chưa xác định (có thể do seed hoặc cách bootstrap của script đã sinh các số trong bản nộp). Giá trị "tính lại" **tái lập được** bằng `analysis.paired_ci` (seed 42) trên `analysis.human_scores`, nên bản báo cáo sửa (vòng 5) đã **tái lập bốn khoảng tin cậy thăm dò và thay trong báo cáo ngày 15/12/2026** theo giá trị tính lại ở bảng trên (cột "CI tính lại" thay cột "CI trong bản nộp"); ba hàng còn lại của bảng (B3 − B1f, B1f − B1, B1f − B0) khớp sẵn. Các hàng này là thăm dò, không dùng làm kết luận.
- **Xử lý:** bản báo cáo sửa lại (vòng 4 cho hai hàng chính, vòng 5 cho bốn hàng thăm dò) ghi theo `analysis.json` và tính lại bằng `analysis.paired_ci`; phiên bản đã nộp giữ nguyên làm minh chứng.
- **Đối chiếu:** `python -c "import json;a=json.load(open('runs/2026-12-05-80q-qwen3-claude/analysis.json',encoding='utf-8'))['secondary_answer_human'];print(a['RQ1']['ci95'],a['RQ2']['ci95'])"`
  (chạy trong `experiment/`).

---

## E7. Slide `BaoCaoBaoVeCuoiKy.pdf` (bản 14/12/2026) được thay bằng `BaoCaoBaoVeCuoiKy_v2`

- **Ngày ghi:** 15/12/2026 (vòng 5).
- **Tệp liên quan:** `report/Presentation/BaoCaoBaoVeCuoiKy.pdf` (bản nộp 14/12/2026, giữ nguyên làm minh chứng, không sửa); bản thay thế `report/Presentation/BaoCaoBaoVeCuoiKy_v2.pptx` và `…_v2.pdf` (20 slide, dựng ngày 15/12/2026).
- **Nội dung:** bản 14/12 còn một số câu, nhãn và biểu đồ mà báo cáo Word sửa lại đã bỏ hoặc đổi. Các điểm chính (chi tiết từng dòng ở nhật ký gói SLIDE vòng 4):
  - "khai báo trước khi chạy" (phép so sánh chính và điều kiện bác bỏ) → đúng là khai báo ngày 08/12/2026, sau khi có dữ liệu (ngày do nhóm ghi, không kiểm chứng được từ git);
  - tiêu đề và tóm tắt dùng "giảm ~26%" cho RQ3 → "−77 s (p = 0,0625), n = 6, kèm ba điều kiện" (số liệu thăm dò, không phải bằng chứng hiệu quả);
  - "cải thiện lớn nhất, rẻ nhất" → "cải thiện vững nhất ở tầng truy hồi; chi phí lập chỉ mục chưa đo (B3 và B1f tốn tính toán gần như nhau)" (slide 18 bản v2; chi phí chưa đo nên không nói "rẻ nhất");
  - biểu đồ xếp thứ tự B1f > B3 > B1 > B0 > B2 và tiêu đề "ưu thế truy hồi chưa thành câu trả lời đúng hơn có ý nghĩa" → đủ cột theo thứ tự cố định, nhãn lượt 05/12 (có 11 dòng sai gán, 8 dòng B3), "chưa phân biệt được B3 và B1f";
  - "155/160 bị chấm 2/2" ghi **sai nguồn**: số này là judge cục bộ `llama3.1:8b` ở pilot 32 câu ngày 16/11 (`docs/tien-do-2026-11-16.md`), không phải lượt 80 câu; bản v2 viết lại đúng phạm vi;
  - các câu về κ vượt ngưỡng 0,6, "0,856 B3, cao nhất", "ủng hộ yếu" đã bỏ; thêm slide "Giới hạn đã phát hiện" (11 sai gán, 4 rò, 2 nghi rò; nhãn "agent đọc tay 15/12, chờ nhóm xác nhận").
- **Trạng thái (15/12/2026):** bản v2 có ô `{{khóa}}` ở slide 11, 13, 17 chờ lượt sinh lại và chấm lại (E8). Bản PDF v2 đã xuất **chưa điền** nên **không nộp** trước khi `check_consistency.py --tokens` rỗng và PDF được xuất lại. Bản 14/12 giữ nguyên, không xóa.
- **Cập nhật 16/12/2026:** sau khi lượt sinh lại có điểm người và đóng băng (E9), `BaoCaoBaoVeCuoiKy_v2.pptx`/`.pdf` đã được điền số và xuất lại; `check_consistency.py --tokens` trên tệp này = 0 token chưa điền (cùng đợt với báo cáo Word và `paper-en.docx`, xem `docs/report/TONG-KET-VA-VIEC-CAN-LAM.md`). Không còn ô `{{khóa}}` trống; bản v2 đã có thể nộp.
- **Cập nhật 23/12/2026:** `BaoCaoBaoVeCuoiKy_v2.pptx` vẫn ghi ở slide 16, 17, 19 rằng khảo sát hiện trạng và pilot tại HAFC "chưa thực hiện" — câu này lập từ trước 15/12, trước khi khảo sát (3 người tự điền, HAFC xác nhận 17/12) và pilot (16–17/12, biên bản đã ký) hoàn thành. `BaoCaoBaoVeCuoiKy_v3.pptx` sửa ba câu này cho khớp hồ sơ hiện có (xem `Presentation/README.md`); `_v3.pdf` đã được xuất bằng PowerPoint thật (máy sửa `.pptx` không có LibreOffice/PowerPoint để tự xuất).
- **Dòng này là đính chính về nội dung slide, không phải dữ liệu đo.**

---

## E8. Lượt `runs/2026-12-15-regen-isolated`: sinh lại 400 câu trả lời (chưa đóng băng, chờ chấm lại)

- **Ngày ghi:** 15/12/2026 (vòng 5).
- **Tệp liên quan:** `runs/2026-12-15-regen-isolated/` (README của lượt mô tả đầy đủ giao thức và giới hạn).
- **Trạng thái:** **chưa đóng băng** (`frozen: false`); chưa có điểm của người, nên **không có kết luận** về B3 so với B1f hay về RQ2 từ lượt này. Lượt 05/12 không bị sửa và vẫn là lượt đã nộp.
- **Nội dung:**
  - Sinh lại 400 câu trả lời (Claude Sonnet, `claude-sonnet-5-5`) và 400 điểm judge (Claude Opus, `claude-opus-5-5`) bằng luồng mới: mỗi dòng một lời gọi `claude -p`, thư mục làm việc rỗng, khóa `(câu hỏi, cấu hình)` do mã đặt. `retrieval.jsonl` và `questions.json` sao nguyên văn từ lượt 05/12 (không truy hồi lại).
  - **Lần gửi mã nguồn HAFC ra dịch vụ ngoài ngày 15/12/2026:** 801 lời gọi: 800 (400 trả lời + 400 judge) khoảng 17:51–18:10 giờ máy (10:51:44Z → 11:10:31Z) và 1 lời judge lại H01/B2 lúc 18:55 (11:55:32Z), sau khi bản quét giấy mã nguồn được lập (14/12/2026) và **trong hạn 31/12/2026** ghi ở giấy. Đã ghi vào thư đính chính gửi HAFC (`docs/hafc/`) để HAFC xác nhận; chưa có xác nhận.
  - **Khác lượt 05/12 ở ba yếu tố cùng lúc**, không tách được hiệu ứng riêng: (1) giao thức (một lời gọi mỗi dòng, thư mục làm việc rỗng, không `--bare`); (2) phiên bản mô hình (khai báo sau 05/12 là `claude-sonnet-5` / `claude-opus-5.5`, lượt này là ID do CLI báo `claude-sonnet-5-5` / `claude-opus-5-5`, kèm `claude-haiku-5-5` phụ trợ của CLI); (3) 11 dòng sai gán của lượt 05/12 đã được sinh lại. Trên 389 dòng còn lại, 86 dòng đổi điểm judge (79 giảm, 7 tăng; số sau khi sửa 3 điểm judge ở mục (a) dưới đây), nên khác biệt giao thức tự nó làm đổi điểm judge.
  - **Mức cô lập chưa kiểm chứng đầy đủ:** `probe` ngày 15/12/2026 cho `isolated_cleanly=False`; `--bare` không bật (không có khóa API); không đặt được seed hay nhiệt độ qua CLI. Tên thư mục chứa "isolated" chỉ là **nhãn dựng**, không phải khẳng định đã cô lập hoàn toàn; không đổi tên vì tên đã nằm trong mã và hash. Probe chạy lúc 17:29, **trước** bản cuối của `claude_cli.py` (17:46); số token ngữ cảnh đầu vào đo được (khoảng 1.013 + 4) là bằng chứng gián tiếp.
  - **Đọc tay:** agent đọc 40 dòng bị cờ `question_alignment` và 40 dòng không cờ (chỉ đầu/cuối câu trả lời; không đọc toàn văn): không thấy sai gán hay rò. Nhãn: **agent đọc tay 15/12, chờ nhóm xác nhận**. Chưa kết luận về số dòng sai gán và rò của lượt này cho đến khi nhóm đọc toàn văn các dòng cờ và xác nhận.
  - **Sửa sau khi dựng (vòng 5):** (a) `claude_bridge._parse_score` từng lấy chữ số đầu tiên trong đoạn lập luận của judge nên sai 3/400 điểm (H18/B0, H19/B0, I06/B1); nay chỉ nhận chữ số ở dòng cuối và ba điểm được nhập lại từ bản thô đã lưu; (b) `manifest.json` của lượt này từng chép `created_utc` của lượt 05/12 và đường dẫn máy cá nhân ở `params.ROOT`; nay `created_utc` là thời điểm lập lượt này (giá trị cũ ở `derived_from.source_created_utc`) và `ROOT` được che; (c) lời judge của H01/B2 không có chữ số điểm nên được judge lại bằng **một lời gọi `claude -p` thêm** (`claude-opus-5-5`, 11:55:32Z → 11:55:36Z ngày 15/12/2026), ra 1, bằng điểm cũ; dòng cũ lưu ở `work/judge_rows_replaced.jsonl`. Như vậy lần gửi mã ngày 15/12 tổng cộng là 801 lời gọi. Chi tiết và số liệu mới ở README của lượt.
- **Điểm judge lệch do lỗi tách điểm: số trước khi sửa.** Trước khi sửa 3 điểm judge, các số của lượt này là: 89 dòng đổi điểm trong 389 dòng còn lại (81 giảm, 8 tăng); 99/400 dòng đổi điểm; B0 1,325; B1 1,400; B1f − B1 +0,225. Sau khi sửa: 86 (79 giảm, 7 tăng); 96/400; B0 1,350; B1 1,375; B1f − B1 +0,250. Số sau khi sửa là số hiện hành; số trước chỉ còn ở lịch sử.
- **Phạm vi của bản sửa tách điểm:** lỗi tách điểm chỉ được sửa ở đường `claude_bridge.py` (`_parse_score`). `run.py:171` (`cmd_judge`, đường chạy cục bộ cũ) vẫn giữ luật cũ (chữ số 0/1/2 đầu tiên trong lời judge) vì lượt 05/12 sinh từ đường đó và không đổi.
- **Kiểm lại lượt 05/12 (đọc, 15/12/2026, vòng 6):** chạy luật cũ (chữ số 0/1/2 đầu tiên) và `_parse_score` mới trên trường `raw` của cả 400 dòng `runs/2026-12-05-80q-qwen3-claude/judge.jsonl`: 400/400 dòng có `raw` (mỗi `raw` là một chữ số duy nhất), **0 dòng lệch** giữa hai luật, và điểm lưu khớp luật cũ ở cả 400 dòng. Vậy lỗi 3/400 của lượt 15/12 không có ở lượt 05/12; `analysis.json` và lượt đóng băng không đổi. (Phép kiểm chỉ đọc; không ghi vào thư mục lượt 05/12.)
- **Số lời gọi:** 801 ở mọi nơi (400 trả lời + 400 chấm tham chiếu + 1 chấm lại H01/B2 lúc 18:55); các bản ghi cũ ghi 800 hoặc "400 + 400" là thiếu một lời gọi.
- **`answers.jsonl` và `reproduce.py`:** `answers.jsonl` của lượt này (có mã HAFC nguyên văn) không vào bản public; `reproduce.py` cho lượt này chỉ chạy ở repo riêng của nhóm.
- **Tệp khóa bổ sung:** `runs/2026-12-05-80q-qwen3-claude/sufficiency/sufficiency_key.json` bổ sung ngày 15/12/2026, chép từ bản đã công khai ở commit `7ed615d` (ở đó nằm dưới `Code/experiment/…`); đã so SHA-1: trùng từng byte (10.936 byte).
- **Bản public:** `work/` (`answers_raw.jsonl`, `judge_raw.jsonl`, `judge_key.json`) và `regrade/*.csv` (phiếu chấm trắng có câu trả lời sinh từ mã HAFC) **không đưa vào bản public**; khóa mù và seed của phiếu chấm lại nằm ngoài repo.
- **Dòng này ghi sự kiện và giới hạn, không phải dữ liệu đo.** Khi có điểm người, bổ sung mục này và E2 (không sửa lùi).

---

## Việc đang chờ

- **Tệp `sufficiency_key.json`:** theo quyết định ngày 15/12/2026 (Q5), tệp được theo dõi trong git. Dòng ignore tương ứng trong `.gitignore` do gói PK5 (vòng 2) bỏ; gói đó cũng thêm `pilot_logs/` và `cache/unit_emb_*.npz` vào `.gitignore`. Khi commit, nhớ `git add` tệp này (hiện là tệp chưa theo dõi). Lý do: hai người chấm đã nộp phiếu nên khoá không còn cần giấu; bản nộp thầy đã có tệp này; `sufficiency.py` và `reproduce.py` cần tệp này để chạy trên bản clone.
- Đã quyết (15/12/2026): Q1 = A (sinh lại 400 dòng), Q8 (`probe` đã chạy), Q-b6 (bản public chỉ đưa mẫu trống). Về nhãn đọc tay: **Q-d1 (vòng 5) không xác nhận thay nhóm**; mọi kết luận đọc tay giữ nhãn "agent đọc tay 15/12, chờ nhóm xác nhận" đến khi nhóm điền ô xác nhận ở E2.
- Đã làm: lượt sinh lại 15/12/2026 (E8; chưa đóng băng).
- Chưa xong (trạng thái 15/12/2026, xem E9 cho bản cập nhật): chấm lại của hai người chấm (khi có điểm mới, bổ sung E2 và E8, không sửa lùi), khảo sát hiện trạng, pilot, văn bản HAFC ký.
- **Cập nhật 19/12/2026:** mọi mục "chưa xong" ở trên đã xong — chấm lại xong và đóng băng 16/12/2026 (E9); khảo sát hiện trạng (3 người, tự điền) và pilot thăm dò (16–17/12/2026, biên bản ký) xong, văn bản HAFC ký (thư đính chính, kế hoạch pilot, giấy đồng ý, phiếu khảo sát) xong 17/12/2026 — xem `docs/report/su-that-chuan.md` mục 7c và `docs/report/TONG-KET-VA-VIEC-CAN-LAM.md`.

## E9. Cập nhật 16/12/2026: lượt sinh lại đã có điểm người

Các mục E2, E7, E8 ghi "chờ chấm lại" là trạng thái ngày 15/12 và giữ nguyên. **Cập nhật 16/12/2026:** hai người chấm mù đã chấm lại 424 dòng (400 mới + 24 mồi; nhận phiếu 16/12/2026; κ có trọng số 0,727). Điểm người TB: B0 1,369; B1 1,431; B1f 1,613; B2 1,113; B3 1,650. B1f − B1 = +0,181 [0,088; 0,288], p-Holm 0,002; B3 − B1f = +0,038 [−0,050; 0,113], p-Holm 0,189: chưa phân biệt được. Nhóm đọc toàn văn 40 dòng cờ ngày 16/12: 0 sai gán, 0 rò. Nguồn: `runs/2026-12-15-regen-isolated/human_report.json` (tính từ `human_scores.csv`, `reproduce.py` tính lại được) và `regrade_report.json` (thư mục khóa riêng). Lượt này đổi ba yếu tố cùng lúc nên được báo cạnh lượt 05/12, không thay lượt 05/12.

- **Đóng băng 16/12/2026** (nhóm đồng ý): `manifest.json` `frozen: true`, `human_grading.status: final`. Các câu "chưa đóng băng" ở E8 là trạng thái ngày 15/12.
- **40 dòng cờ:** nhóm đọc toàn văn và xác nhận 16/12/2026 (0 sai gán, 0 rò; `doc-40-dong.md`). Nhãn "agent đọc tay 15/12, chờ nhóm xác nhận" ở E2 và E8 cho 40 dòng này hết hiệu lực. Nhãn đó vẫn áp cho các dòng rò của lượt 05/12 và 28/11 cho đến khi nhóm điền ô xác nhận ở E2.

---

## E10. `regrade/grading_log.jsonl` của lượt 15/12: mốc giao/nhận phiếu chấm lại

- **Ngày ghi:** 19/12/2026.
- **Tệp liên quan:** `runs/2026-12-15-regen-isolated/regrade/grading_log.jsonl`. Tệp này vẫn chỉ có hai dòng `"event": "template"` (lúc tạo phiếu trắng, 15/12/2026); **không thêm dòng `sent`/`received` nào vào đó**, vì `regrade.py log` tự chặn ghi vào bất cứ gì dưới `runs/` (hàm `_check_out`, không có cờ bỏ qua) — đúng quy định 1 của tệp này, áp dụng cho cả tệp nhật ký, không riêng dữ liệu đo.
- **Mốc "nhận" (ts_received): có bằng chứng ở mức ngày, không có giờ.** `README.md` của lượt (dòng 3) và `manifest.json` (khoá `human_grading.graded`) đều ghi "nhận phiếu 16/12/2026" / "16/12/2026, two blind graders, 424 rows" — đây là **lời nhóm khai báo**, không phải log độc lập lúc nhận thật, không có giờ, không nêu kênh gửi (thư điện tử, tin nhắn hay trực tiếp).
- **Mốc "gửi" (ts_sent): không có dấu vết nào.** Không có ngày, giờ hay kênh nào được ghi ở bất kỳ tệp nào trong lượt này cho việc giao phiếu trắng cho G1, G2. Khác với mốc nhận (còn có ngày do nhóm khai báo), mốc gửi hoàn toàn trống — không suy đoán.
- **Vì sao không tự ghi thêm vào `grading_log.jsonl`:** làm vậy phải sửa tệp trong `runs/<lượt>/` đã đóng băng, đi ngược quy định 1; và kể cả cho dòng "nhận", giá trị duy nhất có sẵn là ngày do nhóm tự khai (không phải log độc lập), nên ghi thêm vào đúng tệp này dễ bị đọc nhầm là bằng chứng độc lập về thời điểm, trong khi nó không phải vậy.
- **Kết luận:** mục "mốc giao phiếu trắng còn thiếu, không có hồ sơ gốc để khôi phục" ở `docs/report/TONG-KET-VA-VIEC-CAN-LAM.md` là đúng cho **mốc gửi**. Mốc **nhận** có ngày (không giờ) do nhóm khai báo, đã ghi ở README/manifest của lượt từ trước; không cần và không nên thêm lại vào `grading_log.jsonl`.
- **Việc còn lại, chỉ người thật làm được:** hỏi G1, G2 (qua đại diện kỹ thuật HAFC, ẩn danh) ngày/giờ/kênh thực tế đã nhận và gửi lại phiếu trắng 424 dòng; không có cách suy ra từ dữ liệu hiện có.

## E11. Gỡ trích đoạn mã HAFC khỏi `answers.jsonl`/phiếu chấm — xoá khỏi lịch sử Git (23/12/2026)

- **Ngày ghi:** 23/12/2026, theo góp ý `docs/report/GopY_Nhom5TT_GraphGuided_CodeQA.docx` mục 3.1.
- **Phát hiện:** kho vẫn công khai (`private: false` qua GitHub API). Tệp `answers.jsonl` của mọi lượt (câu trả lời do mô hình sinh, trích dẫn nguyên văn tên hàm/lớp, logic nghiệp vụ, thông điệp lỗi của HAFC, ví dụ `AuthService.refresh`, `AUTH_REFRESH_REUSED`) cùng các phiếu chấm `grader_*.csv`/`grader_*_result.csv`/`grading_sheet.csv` (cột `reference_answer`/`system_answer` chứa cùng loại trích đoạn) và phiếu đủ bằng chứng `sufficiency/reviewer_*.csv`, `reviewer_*_contexts.md` (cột `context` dán nguyên văn đoạn mã) đã nằm công khai trên GitHub từ thời điểm squash lịch sử (commit gốc), không phải lỗi mới của lượt 15/12. Một bản sao trùng của lượt 05/12 ở `Code/experiment/results/` (ngoài `runs/`) cũng dính cùng lỗi.
- **Việc đã làm:** dùng `git filter-repo --invert-paths` xoá 30 tệp này khỏi **mọi commit** (không chỉ HEAD) — danh sách đầy đủ trong `.gitignore` (mục mới, 23/12/2026) — rồi force-push. Bản riêng (không public) được chép ra ngoài kho, tại `it5440-5tt-PRIVATE-evidence/` cạnh thư mục kho, để nhóm vẫn dùng được cho việc chấm/kiểm tra nội bộ.
- **Ảnh hưởng tới tái lập (`reproduce.py`):** mục kiểm `report` của lượt nào thiếu `answers.jsonl` sẽ SKIP phần tính lại chỉ số `answer_mentions` (cần văn bản câu trả lời thật); các mục khác (kappa, linkcheck khi có corpus, human) không đọc văn bản câu trả lời nên không đổi. Đây là đánh đổi có chủ đích giữa khả năng tái lập 100% và nghĩa vụ bảo mật với HAFC, không phải lỗi phần mềm.
- **Chưa xử lý, cần nhóm quyết định tiếp (phạm vi rộng hơn góp ý của thầy, agent chủ động phát hiện thêm):** trường `answer` (đáp án vàng tham chiếu) trong chính `data/questions.json` và bản sao của nó trong mọi `runs/*/questions.json` cũng mô tả logic nghiệp vụ HAFC bằng lời (không phải mã nguyên văn nhưng diễn giải sát mã); và `retrieval.jsonl`/`linkage.jsonl` của mọi lượt có đường dẫn tệp thật kèm số dòng (`src/gps_density/...py#L121`, không có nội dung mã) tiết lộ cấu trúc thư mục nội bộ. Hai nhóm này **chưa bị xoá** vì là dữ liệu cốt lõi của chính nghiên cứu (bộ câu hỏi, chỉ số symbol recall) — xoá sẽ phá tính tái lập đã công bố trong `REPRODUCE.md`; cần nhóm quyết định giữ nguyên (và xin HAFC xác nhận công khai mức này được phép) hay ẩn trường `answer`/đường dẫn thật.
- **`public_scan.py`** (công cụ sẵn có trong repo, dùng để quét một "bản sao sắp công khai") không phát hiện loại rò rỉ này — nó chỉ bắt PII/secret/đường dẫn cá nhân, không bắt "văn xuôi trích mã nguồn thật trong câu trả lời". Ghi nhận đây là khoảng trống của công cụ, không phải bằng chứng là trước đó đã kiểm và sạch.

## E12. Kiểm thử tự bỏ qua khi thiếu mã HAFC; sửa `test_probe_records_the_argv_that_ran` ngoài Windows (23/12/2026)

- **Ngày ghi:** 23/12/2026, theo góp ý `docs/report/GopY_Nhom5TT_GraphGuided_CodeQA.docx` mục 5.1.
- **Phát hiện:** trên một máy clone công khai (không có `corpus/code/` — mã HAFC thật, không công khai), 19 kiểm thử trong `tests/test_pipeline.py` và `tests/test_sufficiency.py` không SKIP sạch mà báo **ERROR** (`FileNotFoundError` khi đọc `corpus/code/graphify-out/graph.json`), vì các fixture `linked_run`, `frozen_run`, `suff_run` dựng dữ liệu thật từ `U.symbol_units()`/`run.cmd_sheet()` trước khi test chạy, không có điểm kiểm tra sớm. Tương tự, 9 kiểm thử khác gọi thẳng `U.symbol_keys()`/`goldtools.check()`/`retrievers.b0_bm25`/`b2_graphify` với tên hàm thật của HAFC, không có corpus thì lỗi thay vì skip.
- **Việc đã làm:** thêm điều kiện skip sớm (`pytest.skip(...)` đầu fixture, hoặc `@pytest.mark.skipif(not C.CORPUS_DIR.exists() ...)` trên từng test) cho toàn bộ 28 test/fixture phụ thuộc corpus thật. Đã kiểm bằng cách ẩn tạm `corpus/code/` và chạy lại: từ "19 ERROR" xuống "445 passed, 37 skipped, 0 error"; phục hồi corpus thì về đúng như trước (445 passed, 7 skipped).
- **`claude_bridge.py::probe()`:** dòng cắt bớt đường dẫn cài đặt cục bộ khỏi `argv[0]` dùng `Path(argv[0]).name`, chỉ hiểu dấu `/` trên máy không phải Windows — một đường dẫn kiểu Windows (`C:\Users\...\claude.exe`, dùng trong `tests/test_bridge_grounding.py::test_probe_records_the_argv_that_ran`) sẽ không bị cắt đúng trên Linux CI, khiến assertion `argv[0] == "claude.exe"` và việc không để lộ tên người dùng cục bộ đều có thể sai trên nền khác Windows. Sửa bằng `re.split(r"[\\/]", argv[0])[-1]` để tách theo cả hai kiểu dấu phân cách, không phụ thuộc hệ điều hành đang chạy.

## E13. Số liệu khảo sát hiện trạng: kiểm tra lại "trung vị 30 phút" bị góp ý nêu (23/12/2026)

- **Ngày ghi:** 23/12/2026, theo góp ý `docs/report/GopY_Nhom5TT_GraphGuided_CodeQA.docx` mục 2:
  "Biên bản ghi trung vị 30 phút tới khi hiểu đủ để làm; ba phiếu ghi 15, 10, 45 phút, trung vị
  15. Các số 5 giờ mỗi tuần, 4 lần mỗi tuần, 2 lần mỗi tháng không có câu hỏi tương ứng trong
  phiếu."
- **Đã kiểm tra lại toàn bộ:** `Industrial_Evaluation/Survey/khao-sat-hien-trang.md` mục D2/D3
  (bản hiện tại trong kho), `khao-sat-hien-trang-tu-dien.md` (chép nguyên văn từ phiếu ký), bản
  quét `Paper/17-12-2026/phieu-khao-sat-hien-trang-3-nguoi.pdf` (đọc trực tiếp cả 3 phiếu: S1 ghi
  15 phút/1 lần hỏi, S2 ghi 10 phút/1 lần, S3 ghi 45 phút/3 lần), và báo cáo Word
  `Paper/Bao_cao_IT5440_5TT_Truy_hoi_dan_huong_boi_do_thi_goi_ham.docx` — **không còn chỗ nào ghi
  "trung vị 30 phút" hay các số "5 giờ/tuần, 4 lần/tuần, 2 lần/tháng"** mà góp ý trích dẫn. Mục D2
  hiện tại đã đúng và đã tự ghi chú giới hạn: "Phiếu tự điền chỉ cho chọn khoảng…, nên không tính
  được trung vị bằng phút như bảng mẫu gốc"; mục D3 đã dùng đúng số từ phiếu (S3: 45 phút/3 lần;
  S1, S2: 10–15 phút/1 lần). Kết luận: mục này trong góp ý ứng với một bản nháp trước đó của gói
  nộp 20/12 đã được sửa đúng trước khi đọc được góp ý này; không cần sửa gì thêm.
- **Một lỗi khác tìm thấy khi kiểm tra chéo và đã sửa:** `Paper/Bao_cao_IT5440_5TT_Truy_hoi_dan_huong_boi_do_thi_goi_ham.docx` (báo cáo Word nộp 20/12) vẫn còn ghi ngày pilot là
  "17–18/12/2026" (đúng phải là 16–17/12/2026, theo biên bản chữ ký, đã sửa ở mọi tệp `.md`/`.tex`
  khác trong các đợt trước) — đã sửa trực tiếp trong XML của tệp `.docx` bằng kỹ thuật giải nén/
  sửa/đóng gói lại (`python scripts/merge_runs.py` + thay chuỗi + `zipfile` + `validate.py` của
  skill `docx`), kiểm tra `validate.py --original` báo "All validations PASSED!" trước khi ghi đè
  tệp gốc.

---

## E14. Ngày đo thật của buổi đo RQ3 là 25–27/11/2026 (không phải một ngày 30/11 duy nhất); nhật ký pilot gốc được công khai

- **Ngày ghi:** 23/12/2026, sau khi đọc trực tiếp `Paper/21-12-2026/Xác nhận buổi đo.pdf` (HAFC
  ký 21/12/2026) — văn bản mới do nhóm bổ sung.
- **Phát hiện:** toàn bộ kho (trước bản sửa này) ghi "buổi đo RQ3 diễn ra ngày 30/11/2026" như
  một ngày duy nhất (`main.tex` §7.8, §8; `Industrial_Evaluation/README.md`,
  `AS-IS`/`TO-BE/quy-trinh-as-is-to-be.md`; tên thư mục
  `Code/experiment/runs/2026-11-30-80q-mxbai-human-grading-final`). Phiếu xác nhận mới cho biết
  **ngày đo thật theo từng cặp người**: P1, P2 — 25/11/2026; P3, P4 — 26/11/2026; P5, P6 —
  27/11/2026 (người giám sát: Nguyễn Xuân Hoàng). 30/11/2026 là ngày nhóm **gộp dữ liệu 6 buổi đo
  vào một thư mục kết quả** (`runs/2026-11-30-...`), không phải ngày đo.
- **Đã sửa:** `Paper/LaTeX/main.tex` (§7.1 Setup, §7.8 RQ3, §8 Threats to Validity — giữ nguyên
  luận điểm quan trọng hơn là 2/6 người tham gia RQ3 trùng với 2 người chấm mù, chỉ sửa ngày);
  `Industrial_Evaluation/README.md`, `AS-IS/quy-trinh-as-is-to-be.md`,
  `TO-BE/quy-trinh-as-is-to-be.md`, `Code/experiment/docs/doanh-nghiep/quy-trinh-ap-dung-as-is-to-be.md`,
  `Industrial_Evaluation/Confirmation/README.md` (thêm dòng cho văn bản mới).
- **Không đổi tên thư mục `runs/2026-11-30-...`** vì đó là tên thư mục kết quả đã đóng băng/dùng
  trong `reproduce.py`, không phải tuyên bố về ngày đo; đã ghi chú rõ ý nghĩa tên thư mục ở các
  chỗ vừa sửa.
- **Việc còn lại:** định nghĩa `completed=0` ở 5/12 lượt của buổi đo RQ3 này — xem `REVIEW_RESPONSE.md`,
  vẫn cần người đã đo buổi đó xác nhận.

---

## E15. Công khai nhật ký pilot gốc (JSONL) + SHA-256; phát hiện và sửa ngày lệch giữa log và biên bản

- **Ngày ghi:** 23/12/2026.
- **Việc đã làm:** sao chép `docs/hafc/_chay-that/nhat-ky/pilot-chay-that.jsonl` (nội bộ, không
  công khai — thư mục gốc `docs/` nằm trong `.gitignore`) sang
  `Industrial_Evaluation/Pilot/pilot-nhat-ky-goc.jsonl` (công khai). Trước khi công khai: quét
  bằng `public_scan.py` (0 phát hiện) và đọc tay toàn bộ 24 câu hỏi — không có trích đoạn mã
  nguồn, chỉ có tên hàm/lớp đã công khai sẵn trong `Code/experiment/data/questions.json`
  (`SystemAdminBootstrapService`, `RoleRepository`, `permission_keys`, `LoginRateLimiter`...).
  SHA-256 lúc công khai lần đầu: `79f5dcaf1fde11800528142338e6233c0a5ec2ebcdad5658deebd884e82d9255`
  (xem bên dưới: SHA-256 này đổi sau khi sửa `ts`).
- **Phát hiện khi đối chiếu:** biên bản hiệu quả đã ký (`bien-ban-hieu-qua.pdf`, mục 3) ghi "Thời
  gian pilot: 16/12/2026 đến 17/12/2026" (đọc trực tiếp, chữ viết tay rõ), nhưng trường `ts` bên
  trong chính log này ghi mốc thời gian ngày 17/12 và 18/12/2026 — lệch 1 ngày so với biên bản.
  Nội dung số liệu (24 lượt, 87,5%, 210 phút, median 25,1s, mã lượt lỗi `32764fcb68c6`) khớp 100%
  với biên bản; chỉ riêng nhãn ngày trong log bị lệch.
- **Nhóm xác nhận (23/12/2026): log sai, ngày thật là 16–17/12/2026** (theo biên bản đã ký).
  Nghi ngờ log gốc bị ghi/sửa sai — có thể là mốc thời gian còn sót lại từ lúc tệp này được dựng
  từ khung mô phỏng (`_mo-phong`/`_build`), hoặc bị chỉnh sửa sai lệch sau đó — không loại trừ
  khả năng nào, không có bằng chứng pháp y để phân biệt. **Đã sửa trực tiếp** trường `ts` trong
  cả hai bản log (`docs/hafc/_chay-that/nhat-ky/pilot-chay-that.jsonl` và bản công khai
  `Industrial_Evaluation/Pilot/pilot-nhat-ky-goc.jsonl`): 17/12→16/12, 18/12→17/12, chỉ đổi ngày,
  giữ nguyên giờ/phút và toàn bộ nội dung câu hỏi–đáp–điểm; đồng thời sửa `days` trong
  `tom-tat-chay-that.json`. SHA-256 sau khi sửa:
  `441bd23ccfad6f9197b372f549d5943482507b3f8f0879e35be61ade00298e05` (SHA-256 trước khi sửa, ghi
  lại để biết lịch sử: `79f5dcaf1fde11800528142338e6233c0a5ec2ebcdad5658deebd884e82d9255`). Xem
  `docs/hafc/_chay-that/README.md` (nội bộ) và `Industrial_Evaluation/Pilot/README.md` (công khai).

---

## E16. Định nghĩa `completed=0` ở 5/12 lượt user study (nhánh không công cụ)

- **Ngày ghi:** 23/12/2026.
- **Định nghĩa theo giao thức** (`Code/experiment/docs/doanh-nghiep/phuong-an-rq3.md` mục 3):
  `completed = 1` nếu dev nộp đáp án trước 600 giây (10 phút); `completed = 0` nếu (a) hết 600
  giây chưa nộp, hoặc (b) dev tự tuyên bố bỏ cuộc (`reason = gave_up`). Theo giao thức, không thể
  có `completed=0` với thời gian < 600s trừ khi `reason = gave_up`.
- **Dữ liệu thật thiếu cột `reason`:** `user_study.csv` của buổi đo 25–27/11/2026 chỉ có 10 cột
  (`participant,group,task,condition,seconds,completed,score,n4_precision,n4_recall,notes`),
  không có `reason` — không tự kiểm chứng được từ dữ liệu tại sao 5 lượt "không công cụ" (203–341
  giây, dưới xa mốc 600s) bị gắn `completed=0`, trong khi 3/5 lượt vẫn được chấm điểm 2/2.
- **Nhóm xác nhận (23/12/2026):** cả 5 lượt là dev tự tuyên bố bỏ cuộc trước khi hết giờ — khớp
  với nhánh (b) của giao thức — dù vẫn kịp ghi một câu trả lời (đôi khi đoán đúng) được chấm điểm.
  **Đây là lời nhóm khai báo lại sau khi xem định nghĩa giao thức, không phải log độc lập ghi
  tại thời điểm đo** (không có cột `reason` trong log gốc để đối chiếu).
- **Đã sửa:** `Code/experiment/docs/doanh-nghiep/phuong-an-rq3.md`,
  `Code/experiment/docs/user-study-rq3-report-2026-11-30.md`,
  `Industrial_Evaluation/AS-IS/quy-trinh-as-is-to-be.md`,
  `Industrial_Evaluation/TO-BE/quy-trinh-as-is-to-be.md`,
  `Code/experiment/docs/doanh-nghiep/quy-trinh-ap-dung-as-is-to-be.md`, `Paper/LaTeX/main.tex`
  (Data Availability) — tất cả đều ghi rõ đây là khai báo của nhóm, không phải bằng chứng độc lập.

## E17. Lọt lại 3 tệp đáng lẽ không công khai (`judge_key.json`, `judge_raw.jsonl` và bản `.bak`) ở lượt `2026-12-15-regen-isolated` (23/12/2026)

- **Ngày ghi:** 23/12/2026, theo góp ý `docs/report/GopY_Nhom5TT_GraphGuided_CodeQA.docx` mục 3.1
  (kiểm tra lại cam kết "các tệp này không công khai" đã nêu ở E11 dòng 208).
- **Phát hiện:** lượt `Code/experiment/runs/2026-12-15-regen-isolated/` (dựng sau đợt xoá lịch sử
  Git lần đầu 23/12) tạo lại `work/judge_key.json` và `work/judge_raw.jsonl` — đúng hai tên tệp
  dòng 208 của ERRATA.md cam kết "không đưa vào bản public" — nhưng mẫu `.gitignore` thêm ở đợt
  xoá đầu không liệt kê hai tên này (chỉ có `answers_raw.jsonl`, `judge_rows_replaced.jsonl`...),
  nên `git add -A` của lượt mới đã thêm nhầm cả hai vào kho công khai. `judge_raw.jsonl` có
  trường `raw` chứa lý giải của LLM chấm điểm, trong đó nêu tên hàm/lớp thật của HAFT-Trucking
  (`_valid_request_id`, `RequestContextMiddleware.dispatch`, `EupfinRepository`...) — cùng loại
  rủi ro với lượt bị xoá ở E11, dù `public_scan.py` quét không báo lỗi (công cụ chỉ bắt email/bí
  mật/đường dẫn cá nhân, không biết cam kết riêng của dự án).
- **Đã làm:** thêm `Code/experiment/runs/*/work/judge_raw.jsonl`,
  `Code/experiment/runs/*/work/judge_raw.jsonl.bak-*`,
  `Code/experiment/runs/*/work/judge_key.json` vào `.gitignore`; gỡ cả ba tệp khỏi tracking hiện
  tại (`git rm --cached`), commit và đã đẩy lên GitHub.
- **Đã xoá khỏi lịch sử Git (24/12/2026):** người dùng xác nhận chạy lại lệnh
  `git filter-repo --path .../work/judge_key.json --path .../work/judge_raw.jsonl --path
  .../work/judge_raw.jsonl.bak-20261215-185511 --invert-paths --force`, rồi `git push --force
  origin main`. Xác minh sau khi chạy: `git log --oneline --all -- .../work/judge_key.json
  .../work/judge_raw.jsonl` trả về 0 dòng (không commit nào trong lịch sử còn chứa hai tệp này);
  `git ls-files | grep -E "judge_key|judge_raw"` cũng rỗng. **Mọi hash commit của kho public đã
  đổi** do viết lại lịch sử (ví dụ commit "Ignore it5440-5tt-chatbot-data.zip..." đổi từ `3794cb6`
  thành `19e6f8e`); các hash commit được trích dẫn trong tài liệu của nhóm thuộc **kho riêng**
  (`7ed615d`, `8ea835c`, `aa192a1`...), không phải kho public, nên không bị ảnh hưởng. Việc này
  đóng mục E17.
