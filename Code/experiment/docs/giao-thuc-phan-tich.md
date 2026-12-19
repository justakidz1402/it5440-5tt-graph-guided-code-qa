# Giao thức phân tích và kết quả thống kê — 2026-12-08 (việc P0-4f)

> **Về ngày của tài liệu (ghi 15/12/2026):** ngày 08/12 do nhóm ghi; lịch sử git của repo chỉ bắt đầu từ 11/12, nên ngày này không kiểm chứng được từ git. Tệp này khai báo phép so sánh chính **và cả điều kiện bác bỏ (mục 1)** sau khi đã có dữ liệu của các lượt chạy, vì vậy đây là khai báo hậu nghiệm, không phải đăng ký trước.

Chạy lại: `cd experiment && python analysis.py`. Lệnh ghi kết quả vào `runs/<run_id>/analysis.json` và
`results/analysis_summary.json`.

## 1. Khai báo (đọc trước khi đọc số)

- **Thời điểm khai báo.** Giao thức này viết **sau** khi đã có các lượt chạy, nên đây là khai báo hậu nghiệm
  về phép so sánh nào là chính. Tham số B3 (α = γ = 0,5, 5 seed, 2 bước) không đổi từ manifest pilot ngày 15/11 (manifest pilot 15/11, 28/11 và 05/12
  cùng ghi `B3_ALPHA` và `B3_GAMMA` = 0,5); chưa chứng minh được là đã cố định trước dữ liệu của lượt chính. Mọi phân tích khác (biến thể caller-boost, độ nhạy 144 tổ hợp, tách theo loại câu) là **thăm
  dò**.
- **Đơn vị phân tích.** Mỗi câu hỏi là một đơn vị, n = 80. Mọi phép so sánh đều ghép cặp theo câu.
- **Họ xác nhận** (Holm, α = 0,05), chỉ số `sym_recall`:
  - H1 (RQ1, đơn vị bằng chứng): B1f − B1.
  - H2 (RQ2, giá trị đồ thị, **phép so sánh chính**): B3 − B1f.
- **Họ thứ cấp** (Holm): cùng hai phép so sánh trên, nhưng đo trên **độ đúng câu trả lời**, lấy trung bình hai
  người chấm mù, thang 0–2.
- **Thăm dò.** Gồm 10 cặp cấu hình, tách theo loại câu, LLM-judge và độ nhạy. Các mục này có báo p-Holm để
  tham khảo, nhưng **không** dùng làm kết luận.
- **Hiệu ứng.** Chênh lệch trung bình ghép cặp, kèm CI 95% bootstrap ghép cặp (10.000 lần lấy mẫu lại theo câu,
  seed 42). Phép kiểm định là Wilcoxon signed-rank hai phía. Không suy kết luận từ việc hai CI trung bình có
  chồng lên nhau hay không.
- **Điều kiện bác bỏ.** H2 không được chấp nhận nếu p-Holm ≥ 0,05, **hoặc** nếu CI của chênh lệch chứa 0.
- **Phép đã áp dụng cho kết luận RQ2 (ghi 15/12/2026, vòng 5).** Quy tắc trên **không nói rõ dùng CI nào**; bootstrap theo cụm (mục "Giới hạn đã biết") được thêm sau khi đã thấy dữ liệu. Đọc đúng chữ của quy tắc ở phép xác nhận theo câu với `qwen3-embedding:0.6b`: B3 − B1f = +0,050, CI 95% [0,011; 0,091], p-Holm 0,026, tức **vượt ngưỡng**. Giả thuyết không vượt ngưỡng ở ba phép khác: CI theo cụm của chính lượt đó [−0,024; 0,085] chứa 0; `mxbai-embed-large` p-Holm 0,27; tầng câu trả lời −0,069 [−0,219; 0,075], p-Holm 0,27. Vì quy tắc được khai báo sau khi có dữ liệu, nhóm chọn **cách đọc bảo thủ**: RQ2 chưa được chấp nhận; dữ liệu chưa đủ để nói đồ thị có hay không có lợi. Đây là lựa chọn của nhóm, không phải suy ra máy móc từ quy tắc.
- **Giới hạn đã biết.** Nhiều câu dùng chung symbol vàng nên các câu không hoàn toàn độc lập. `analysis.py` bổ sung
  bootstrap theo cụm: gom các câu dùng chung symbol thành 23 cụm, rồi lấy mẫu lại theo cụm (khóa `cluster_bootstrap`).

## 2. Kết quả — tầng truy hồi (`sym_recall`)

| Lượt (model nhúng) | RQ1: B1f − B1 [CI 95%] | thắng/hòa/thua | p-Holm | RQ2: B3 − B1f [CI 95%] | thắng/hòa/thua | p-Holm |
|---|---|---|---|---|---|---|
| **05/12 – lượt chính** (`qwen3-embedding:0.6b`) | **+0,140** [0,086; 0,200] | 24/55/1 | < 0,001 | **+0,050** [0,011; 0,091] | 19/56/5 | **0,026** |
| 30/11 (`mxbai-embed-large`) | +0,195 [0,135; 0,261] | 35/44/1 | < 0,001 | +0,010 [−0,029; 0,043] | 9/66/5 | 0,27 |
| 23/11 & 25/11 — 80 câu, gold nháp `pilot-0.1` (`mxbai-embed-large`; hai lượt cùng `retrieval.jsonl`) | +0,210 [0,144; 0,280] | 34/44/2 | < 0,001 | +0,008 [−0,033; 0,042] | 8/68/4 | 0,61 |
| Pilot 32 câu (15–16/11, gold nháp `pilot-0.1`, `mxbai-embed-large`; `results/retrieval.jsonl` ở commit `23904b9`) | +0,200 [0,106; 0,301] | 15/16/1 | 0,002 | +0,050 [0,009; 0,097] | 6/25/1 | 0,041 |

`manifest.json` của lượt 30/11 ghi sai model nhúng là `qwen3-embedding:0.6b`, vì tệp này được sinh lại sau khi đổi model. Số liệu trong `retrieval.jsonl` của lượt này trùng khớp với lượt 28/11 (mxbai). `analysis.py` ghi đúng model là mxbai.

Lượt 28/11 dùng **cùng** tệp retrieval với lượt 30/11 (mxbai), nên chỉ đếm là một lượt.

Hai dòng gold nháp tính lại 08/12 bằng `analysis.by_config(..., 'sym_recall')` + `analysis.family` (Holm trên 2 phép so sánh), n = 80 và n = 32 câu. Bản trước ghi "Pilot 32 câu (23/11) +0,05, p 0,04" là **sai ngày và sai lượt**: con số +0,05 đến từ pilot 32 câu 15–16/11; lượt 80 câu 23/11 (cùng gold nháp, cùng mxbai) cho RQ2 chỉ +0,008, CI chứa 0. Cả hai dùng gold chưa duyệt nên chỉ để tham khảo.

**Đọc kết quả.**

- **RQ1 vững.** Ở cả hai model nhúng, B1f > B1 với CI nằm xa 0, kể cả sau hiệu chỉnh.
- **RQ2: ước lượng dương nhưng không nhất quán giữa các phép.** Với model nhúng của lượt chính, phép xác nhận theo câu
  đạt sau Holm. Với `mxbai-embed-large` thì không đạt (CI chứa 0). Hai ước lượng khác nhau về độ lớn (+0,050 và +0,010)
  nhưng **chưa kiểm định sự khác nhau giữa hai model nhúng** (chưa có phép kiểm tương tác), nên chưa kết luận lợi ích
  phụ thuộc model nhúng.
- **Bootstrap theo cụm** (23 cụm câu dùng chung symbol). Ở lượt chính, RQ1 cho [0,065; 0,205] và vẫn vững. RQ2 cho
  [−0,024; 0,085], **chứa 0**. Khi tính đến việc các câu phụ thuộc nhau, RQ2 không còn vượt ngưỡng. Phép này không
  nằm trong định nghĩa của điều kiện bác bỏ ở §1; cách nhóm kết luận từ các phép ở §1 (phần "Phép đã áp dụng").
- Tách theo loại câu ở lượt chính (thăm dò): RQ2 không có ý nghĩa ở loại nào khi tách riêng. Lợi ích tập trung
  ở *trace* (+0,081) và *impact* (+0,070); ở *locate* hai cấu hình như nhau (cùng 1,0).
- Ở lượt mxbai, chỉ *impact* có RQ2 dương (+0,076). Giá trị p = 0,042 là trước hiệu chỉnh; sau Holm trên 8 phép thử theo loại (4 loại × 2 phép so sánh), p = 0,21. Đây là điều kiện có lợi đáng
  kiểm tra tiếp, chưa phải kết luận.

## 3. Kết quả — tầng câu trả lời (trung bình 2 người chấm mù, 0–2)

| Lượt | RQ1: B1f − B1 [CI 95%] | p / p-Holm | RQ2: B3 − B1f [CI 95%] | p / p-Holm |
|---|---|---|---|---|
| 05/12 (κ = 0,9326) | +0,163 [0,019; 0,313] | 0,035 / 0,070 | −0,069 [−0,219; 0,075] | 0,27 / 0,27 |
| 30/11 (κ = 0,8846) | +0,031 [−0,094; 0,156] | 0,73 / 0,73 | +0,056 [−0,025; 0,131] | 0,085 / 0,17 |

Không phép so sánh nào ở tầng câu trả lời đạt ý nghĩa sau hiệu chỉnh. Chiều của RQ2 còn đổi dấu giữa hai lượt.
Vì vậy **lợi thế truy hồi của B3 không truyền được thành lợi thế câu trả lời đo được**. Một lý do có thể: Claude
trả lời tốt ngay cả khi ngữ cảnh thiếu một phần (hiệu ứng trần). Giả thuyết này cần rubric "bằng chứng đủ"
(P0-4g) để kiểm tra.

LLM-judge (thăm dò, lượt chính): RQ1 +0,10, p = 0,18; RQ2 −0,11, p = 0,10. Cả hai không có ý nghĩa và cùng chiều
với điểm người chấm.

## 4. Token thực và quy tắc cắt ngữ cảnh

**Quy tắc cắt (`units.pack`).** Duyệt các đơn vị theo thứ hạng.

1. Đơn vị nào không còn vừa ngân sách thì bị **bỏ qua**, rồi xét tiếp đơn vị nhỏ hơn phía sau.
2. Không cắt đơn vị giữa chừng.
3. Không đưa trùng các dòng đã có trong ngữ cảnh.

Chi phí mỗi đơn vị = ⌊ký tự/4⌋ + 2. Ngân sách là 3000 token *ước lượng*.

**Đo lại bằng tokenizer thật.** Toàn bộ 400 ngữ cảnh được dựng lại từ corpus ghim và đếm bằng hai tokenizer:
`o200k_base` (tiktoken) và tokenizer của Qwen2.5-Coder, là mô hình trả lời trong thiết kế gốc. Không đếm bằng
tokenizer của Claude, vì tokenizer này không công khai và muốn đếm phải gửi mã công ty qua API.

| Cấu hình | Ước lượng TB | o200k TB (max) | Qwen TB (max) | Thực/ước lượng | Ngữ cảnh > 3000 token thực |
|---|---:|---:|---:|---:|---:|
| B0 | 2956 | 2470 (2798) | 2488 (2801) | 0,84 | 0% |
| B1 | 2975 | 2625 (2938) | 2644 (2943) | 0,88–0,89 | 0% |
| B1f | 2991 | 2608 (2959) | 2649 (3001) | 0,87–0,89 | 1/80 (Qwen, vượt 1 token) |
| B2 | 2771 | 2379 (2894) | 2411 (2984) | 0,86–0,87 | 0% |
| B3 | 2991 | 2529 (2931) | 2558 (2992) | 0,85 | 0% |

(Lượt chính. Prompt đầy đủ dài thêm khoảng 70 token.)

**Hệ quả.**

1. Bộ ước lượng 4 ký tự/token **đánh giá cao** số token thực khoảng 12–16%. Ngân sách thực tế vì vậy khoảng
   2.400–2.650 token, chứ không phải 3.000.
2. Chênh lệch giữa các cấu hình nhỏ: B1f và B3 khác nhau khoảng 80–90 token thực. Riêng B2 dùng ít hơn khoảng
   230–270 token vì đóng gói được ít đơn vị hơn. So sánh B3–B1f vì thế không bị lệch về lượng ngữ cảnh. Thực tế
   B3 còn dùng **ít** token thực hơn B1f.
3. Hầu như không ngữ cảnh nào vượt 3.000 token thực, nên không có chuyện mô hình trả lời bị cắt ngữ cảnh.

## 4b. Quy tắc báo cáo hai lượt (khai báo ngày 15/12/2026, trước khi nhận điểm chấm lại của người)

Quy tắc này được ghi ngày 15/12/2026, **trước khi có bất kỳ điểm người nào của lượt sinh lại** (`runs/2026-12-15-regen-isolated/`; chưa có tệp điểm chấm lại). Ngày do nhóm ghi; lịch sử git không kiểm chứng được thời điểm này, nên đây vẫn là khai báo của nhóm, không phải đăng ký trước độc lập.

1. **Lượt 05/12 (`2026-12-05-80q-qwen3-claude`) là lượt chính** của báo cáo. Lượt này đã đóng băng và không bị đổi.
2. **Lượt 15/12 là lặp lại/độ nhạy:** sinh lại 400 câu trả lời bằng luồng mới và (theo nhóm) phiên bản mô hình khác; nó khác lượt 05/12 ở ba yếu tố cùng lúc (giao thức, phiên bản mô hình, 11 dòng sai gán đã sinh lại), nên không dùng để thay lượt chính.
3. **Báo cả hai lượt, bất kể chiều của kết quả** (cùng phép so sánh, cùng cách tính CI, cùng bảng).
4. **Không đổi lượt chính theo kết quả** của lượt 15/12: kể cả khi lượt 15/12 cho chiều khác, hoặc cho p nhỏ hơn, lượt 05/12 vẫn là lượt chính; lượt 15/12 chỉ được mô tả là lặp lại/độ nhạy, và chênh lệch giữa hai lượt được báo như độ nhạy với giao thức và phiên bản mô hình.
5. Nếu hai lượt cho kết luận khác nhau, báo cáo ghi rõ là khác, không chọn một lượt.

## 5. Câu chữ dùng trong báo cáo

> Trong ngân sách cố định, chuyển từ chunk dòng sang đơn vị hàm/lớp (RQ1) tăng symbol recall +0,14
> [0,09; 0,20] (lượt chính) và +0,19 [0,13; 0,26] (lượt mxbai), có ý nghĩa sau hiệu chỉnh Holm ở cả hai.
> Giữ nguyên đơn vị và model nhúng, thêm độ gần đồ thị (RQ2, phép so sánh chính) tăng +0,05 [0,01; 0,09],
> p-Holm = 0,026 với `qwen3-embedding:0.6b`, nhưng chỉ +0,01 [−0,03; 0,04], p-Holm = 0,27 với
> `mxbai-embed-large`. Ở tầng câu trả lời (2 người chấm mù), không chênh lệch nào đạt ý nghĩa sau hiệu chỉnh,
> và chiều B3–B1f đổi dấu giữa hai lượt. Khi lấy mẫu lại theo cụm câu dùng chung symbol, CI của RQ2 ở lượt chính
> là [−0,024; 0,085], chứa 0. Phép xác nhận theo câu vượt ngưỡng đã khai báo ở lượt chính nhưng ba phép khác thì không;
> nhóm chọn cách đọc bảo thủ: RQ2 chưa được chấp nhận, và dữ liệu chưa đủ để nói đồ thị có hay không có lợi.
