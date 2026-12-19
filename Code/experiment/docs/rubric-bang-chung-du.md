# Rubric "bằng chứng đủ" (P0-4g)

**Mục đích.** Chỉ số chính hiện nay, `sym_recall`, coi một đơn vị là "phủ" một symbol
gold khi nó nằm cùng tệp và chứa **dòng đầu** của symbol (`metrics.py`). Thầy đã nhận
xét rằng chỉ số này không cho biết ngữ cảnh có thực sự **đủ để trả lời** hay không: một
đơn vị có thể chứa dòng `def` nhưng bị cắt trước phần logic cần thiết. Vì vậy
`sym_recall` được giữ lại làm **chỉ số phụ**. Trên một mẫu con, người duyệt sẽ đánh giá
xem **riêng ngữ cảnh** (không xét câu trả lời của mô hình) có chứa đủ mã để chứng minh
từng ý của đáp án gold hay không.

Công cụ dùng là `experiment/sufficiency.py`. Lượt áp dụng là lượt chính
`runs/2026-12-05-80q-qwen3-claude/`.

---

## 1. Đơn vị chấm

- **Ý gold** là một khẳng định nguyên tử của đáp án tham chiếu (`answer` trong
  `questions.json`). Script tách sẵn đáp án ở dấu kết câu (`.`, `!`, `?` theo sau là
  khoảng trắng), ở dấu `;` nằm ngoài ngoặc, và với câu **trace** thì tách thêm ở từng bước
  `->` của chuỗi gọi. Các ý được đánh số `1. … 2. …` trong cột `gold_points`, còn số ý nằm ở
  cột `n_points`.
  Người duyệt **không tách lại và không gộp ý**. Nếu một ý chứa nhiều sự kiện, chấm theo
  quy tắc D4 bên dưới.
- **Ngữ cảnh** là đúng chuỗi đã đưa vào prompt trả lời, dựng lại byte-by-byte từ
  `retrieval.jsonl`/`packed` bằng `units.render_context`, giống `linkcheck.py`. Mỗi khối
  bắt đầu bằng `# <tệp> L<đầu>-<cuối>`.

## 2. Thang điểm mỗi ý

| Điểm | Nghĩa | Khi nào cho |
|---|---|---|
| **2 = đủ** | Ngữ cảnh chứa đoạn mã mà chỉ cần đọc nó là kiểm chứng được toàn bộ ý | Thấy dòng mã thực hiện hành vi, hoặc thấy định nghĩa hay giá trị được nêu |
| **1 = một phần** | Ngữ cảnh chỉ chứng minh được một phần của ý, hoặc chỉ gợi ý mà chưa kiểm chứng được | Thấy hàm nhưng phần thân liên quan bị cắt; thấy lời gọi `foo()` nhưng không thấy thân `foo` khi ý nói về việc `foo` làm gì; danh sách mới có một số mục |
| **0 = không** | Không có mã nào trong ngữ cảnh hỗ trợ ý | Hàm hoặc tệp không xuất hiện; chỉ có tên trùng ở chỗ khác; chỉ có chú thích hoặc tài liệu |

## 3. Quy tắc quyết định

- **D1 — Chỉ xét ngữ cảnh.** Không dùng trí nhớ về repo, không mở mã nguồn ngoài, không
  xem câu trả lời của mô hình. Câu hỏi đặt ra là: *"một dev chỉ có trong tay đoạn ngữ cảnh
  này thì có tự kiểm chứng được ý này không?"*
- **D2 — Phải thấy mã thực hiện.** Tên hàm trong header, chữ ký hàm hay kiểu trả về chỉ
  chứng minh *hàm tồn tại và ở đâu*, không chứng minh hàm *làm gì*. Ý dạng "vị trí"
  (tệp + tên hàm) được 2 khi thấy dòng định nghĩa. Ý mô tả hành vi thì phải thấy các dòng
  thực hiện hành vi đó.
- **D3 — Hằng số và giá trị.** Nếu ý nêu giá trị cụ thể (ví dụ `(5, 30)` giây, `3600`)
  thì phải thấy định nghĩa hoặc literal. Tên hằng tự mô tả (ví dụ `VIETNAM_TZ` cho "giờ
  Việt Nam") được coi là đủ cho ý định tính, nhưng không đủ cho một con số.
- **D4 — Ý có nhiều sự kiện hoặc danh sách.** Cho 2 khi mọi thành phần đều được kiểm
  chứng, 1 khi ít nhất một thành phần được kiểm chứng nhưng chưa phải tất cả, 0 khi không
  thành phần nào được kiểm chứng. Với danh sách hàm bị ảnh hưởng (câu **impact**), mỗi mục
  được tính là kiểm chứng khi thấy **lời gọi** tới hàm bị sửa nằm trong thân hàm đó. Nếu
  cho 1, ghi tỷ lệ vào `note` (ví dụ `I: 5/9 caller`).
- **D5 — Bước của chuỗi (trace).** Bước `→ B` được 2 khi thấy **lời gọi tới B** ở bước
  trước **và** thấy B, ở mức cần cho phần mô tả trong ngoặc nếu có. Thấy B nhưng không thấy
  ai gọi nó thì cho 1.
- **D6 — Mã đúng tên nhưng sai chỗ.** Hàm cùng tên ở tệp hoặc lớp khác thì không tính.
  Ví dụ `ReconciliationWorker._schedule_retry` không chứng minh được hành vi của
  `BackfillWorker.run`.
- **D7 — Ngữ cảnh mâu thuẫn với gold.** Nếu mã trong ngữ cảnh cho thấy ý gold sai, cho 0
  và ghi `note: GOLD?`. Điều phối viên sẽ chuyển trường hợp này sang quy trình rà gold,
  không sửa điểm.
- **D8 — Không suy diễn từ độ dài.** Ngữ cảnh dài hay nhiều tệp không làm điểm cao hơn.
  Chấm từng ý độc lập.

### Nhãn cấp câu (cột `label`)

| Nhãn | Quy tắc mặc định (script tự tính `rule` từ `point_scores`) |
|---|---|
| **đủ** | Mọi ý = 2 |
| **một phần** | Có ít nhất một ý ≥ 1 nhưng chưa phải mọi ý = 2 |
| **thiếu** | Mọi ý = 0 |

Người duyệt có thể để trống cột `label`, khi đó script dùng nhãn theo quy tắc. Nếu điền
nhãn khác với quy tắc (*override*, ví dụ thấy toàn bộ ý = 2 nhưng mã bị cắt ở giữa một
nhánh làm đổi nghĩa) thì **bắt buộc** ghi lý do ở `note`. Báo cáo sẽ liệt kê mọi override
(`label_overrides`). Phân tích chính dùng nhãn người duyệt, nếu để trống thì dùng nhãn
theo quy tắc.

### Cách điền

- `point_scores`: dãy số 0/1/2 theo đúng thứ tự ý, phân tách bằng dấu phẩy hoặc khoảng
  trắng, ví dụ `2,1,0`. Số lượng phải bằng `n_points`, nếu không script sẽ báo lỗi.
- `label`: `đủ` / `một phần` / `thiếu`, hoặc để trống. Script cũng nhận `du`, `mot phan`,
  `thieu`.
- `note`: bắt buộc khi có ý < 2 hoặc khi override. Ghi ngắn: ý nào thiếu, thiếu dòng nào.
- Không xóa dòng, không sửa `row` hay `question_id`, không sửa `context`.

---

## 4. Ba ví dụ mẫu (lượt chính, **không** thuộc mẫu chấm)

Ba ví dụ được lấy từ những câu không nằm trong 24 câu được chọn, để tránh neo điểm. Điểm
ở đây do người soạn rubric chấm, dùng làm chuẩn tập huấn.

### Ví dụ A — **đủ** (L02, B3, `sym_recall` = 1)

Câu hỏi: *Which function splits a requested date range into daily windows in Vietnam
local time?*

| # | Ý gold | Điểm | Lý do |
|---|---|---|---|
| 1 | eupfin/windows.py build_daily_windows: one DailyWindow per day from midnight to next midnight in Asia/Ho_Chi_Minh | 2 | Ngữ cảnh có `# src/gps_density/eupfin/windows.py L17-32` với toàn bộ thân hàm: `datetime.combine(current, time.min, VIETNAM_TZ)` … `datetime.combine(following, time.min, VIETNAM_TZ)`. Dòng `VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")` (dòng 8) **không** có trong ngữ cảnh, nhưng tên hằng tự mô tả nên đủ cho ý định tính (D3) |
| 2 | raises if from_date > to_date. | 2 | `if from_date > to_date: raise ValueError(...)` |

→ `point_scores = 2,2`, nhãn **đủ**.

### Ví dụ B — `sym_recall` = 1 nhưng chỉ **một phần** (H19, B1f)

Câu hỏi: *In the eupfin backfill worker…, what happens to a job whose history request
fails with a transient (retryable) provider error?* Gold symbol:
`BackfillWorker.run` (L51–122).

Ngữ cảnh chứa đơn vị lớp `# src/gps_density/eupfin/worker.py L29-108` (`BackfillWorker`,
bị cắt ở trần 80 dòng `UNIT_MAX_LINES`). Đơn vị này chứa dòng đầu của `run` (L51), nên
`sym_recall` = 1. Tuy nhiên đơn vị dừng ở `repository.fail_job(claimed.id, str(error),
self._now())` (L108), nên thiếu `failed_jobs += 1` và toàn bộ nhánh
`except JobEupfinError` (L109–112). Đơn vị riêng của `run` không được đóng gói.

| # | Ý gold (rút gọn) | Điểm | Lý do |
|---|---|---|---|
| 1 | catches RetryableEupfinError, attempt_index = attempts_in_run − 1 (attempts_in_run is incremented on claim) | 1 | Thấy L98–99. Phần "incremented on claim" nằm trong `claim_next_job`, không có trong ngữ cảnh |
| 2 | If attempt_index < len(RETRY_DELAYS_SECONDS) = (5, 30), schedule_retry … now + 5 s / 30 s | 1 | Thấy `schedule_retry(…, self._now() + timedelta(seconds=retry_delay))`, nhưng không thấy định nghĩa `RETRY_DELAYS_SECONDS`, nên không kiểm chứng được giá trị 5/30 (D3) |
| 3 | otherwise it calls fail_job and counts the job as failed | 1 | Thấy `fail_job` nhưng dòng đếm bị cắt (D4) |
| 4 | When no job can be claimed but a retry is pending, sleeps until earliest_retry_at | 2 | L62–68 |
| 5 | JobEupfinError fails the job immediately and FatalEupfinError is re-raised | 1 | Thấy `except FatalEupfinError: raise`. Nhánh JobEupfinError bị cắt. Lớp `JobEupfinError` (api.py L43–44) có trong ngữ cảnh nhưng không chứng minh được cách xử lý (D2) |

→ `point_scores = 1,1,1,2,1`, nhãn **một phần**. Đây là đúng loại trường hợp thầy nêu:
`sym_recall` = 1 nhưng ngữ cảnh chưa đủ.

### Ví dụ C — chunk cắt ngang hàm: **một phần** (L20, B1)

Câu hỏi: *Which function assembles a role's full detail - its permissions and how many
users have it - from the database?* Gold symbol: `RoleRepository._role_detail` (L384–418).

Chunk `# src/gps_density/roles/repository.py L361-400` chứa
`def _role_detail(cls, session: Session, role: Role) -> RoleDetail:` cùng truy vấn
permission `.order_by(Permission.sort_order, Permission.key)`, rồi dừng ở
`user_count = session.scalar(select(func.count()).select_from(UserRole).where(UserRole.role_id == role.id)`.
Chunk kế tiếp được đóng gói bắt đầu từ L421, nên phần ghép `cls._role_summary(...)` và
`return RoleDetail(...)` (L401–418) không có.

| # | Ý gold | Điểm | Lý do |
|---|---|---|---|
| 1 | roles/repository.py RoleRepository._role_detail: loads the role's permissions ordered by sort_order, counts its users, and combines them with a RoleSummary into a RoleDetail. | 1 | Vị trí, truy vấn permission và truy vấn đếm user đều thấy được. Bước "combines with a RoleSummary into a RoleDetail" thì không thấy; chú thích kiểu `-> RoleDetail` không đủ (D2, D4) |

→ `point_scores = 1`, nhãn **một phần**, trong khi `sym_recall` = 1.

---

## 5. Thiết kế mẫu (chốt trước khi chấm bằng chứng đủ)

- **Câu hỏi:** lấy mẫu phân tầng 6 câu cho mỗi loại (locate / behavior / trace / impact),
  tổng cộng 24 câu. Dùng `random.Random(42)` lần lượt trên danh sách id đã sắp xếp của
  từng loại (`sufficiency.sample_questions`). Mẫu thu được trên lượt chính:
  - locate: L01, L03, L04, L08, L09, L17
  - behavior: H01, H02, H03, H04, H14, H18
  - trace: T01, T03, T07, T08, T09, T17
  - impact: I07, I08, I10, I14, I15, I18
- **Cấu hình:** B1f và B3, tức phép so sánh chính (RQ2: B1f → B3). Mẫu và cấu hình được chốt trước khi chấm
  bằng chứng đủ; còn việc chọn B3 − B1f làm phép so sánh chính do nhóm khai báo ngày 08/12/2026 **sau khi đã có dữ liệu**
  (ngày do nhóm ghi; xem `giao-thuc-phan-tich.md`), nên đây là khai báo hậu nghiệm.
  24 × 2 = **48 ngữ cảnh**, tổng cộng 56 ý gold cho mỗi cấu hình. Có thể thêm B1 làm cấu
  hình thứ ba bằng `--configs B1f,B3,B1`, khi đó phân tích B3−B1 là **thăm dò**. Lưu ý:
  B1 dùng chunk 40 dòng nên người duyệt nhận ra được, còn B1f và B3 đều dùng đơn vị symbol
  nên header có cùng dạng.
- **Chồng lấp để đo đồng thuận:** ⌈20% × 24⌉ = 5 câu nguyên vẹn (cả hai cấu hình), trải đều
  các loại, chọn bằng hạt giống 43: H02, I08, L09, L17, T17, tức 10 ngữ cảnh.
- Trên lượt chính, `sym_recall` = 1 ở 14/24 câu với B1f và 18/24 câu với B3.

## 6. Quy trình mù

1. Điều phối viên chạy
   `python sufficiency.py sheet runs/2026-12-05-80q-qwen3-claude`. Lệnh tạo thư mục
   `sufficiency/` với các tệp sau:
   - `reviewer_1.csv`: 48 dòng. Người duyệt 1 chấm toàn bộ và là **người duyệt chính**.
   - `reviewer_2.csv`: 10 dòng chồng lấp, xáo theo thứ tự riêng.
   - `reviewer_N_contexts.md`: cùng nội dung với CSV, dạng dễ đọc. Chỉ điền điểm vào CSV.
   - `sufficiency_key.json`: **khóa riêng**, ánh xạ mã dòng sang (câu, cấu hình,
     `sym_recall`, hash ngữ cảnh). Không gửi tệp này cho người duyệt.
   Lệnh không ghi đè nếu các tệp trên đã tồn tại.
2. Mã dòng là chuỗi ngẫu nhiên `s_…` (`secrets`) và thứ tự dòng được xáo bằng
   `SystemRandom`. Phiếu **không** có cột cấu hình, `sym_recall` hay câu trả lời của mô hình.
3. Hai người duyệt làm việc độc lập, không trao đổi cho tới khi nộp. Người duyệt không
   phải là người đã viết gold của chính câu đó, nếu sắp xếp được. Trước khi chấm, đọc mục
   4 và làm thử ví dụ A–C.
4. Người duyệt nộp lại `reviewer_N_result.csv`. Điều phối viên đặt tệp vào cùng thư mục,
   giữ nguyên bản trắng.
5. Chạy `python sufficiency.py score runs/2026-12-05-80q-qwen3-claude`. Lệnh ghi ra
   `sufficiency/sufficiency_report.json`.
6. Nếu κ nhãn < 0,6: giữ nguyên điểm ban đầu, hai người họp rà các dòng lệch, sửa rubric
   (ghi lại phiên bản), rồi chấm lại phần chồng lấp. Báo cáo cả κ trước và sau.

## 7. Kế hoạch phân tích (chốt trước khi chấm bằng chứng đủ)

Đơn vị phân tích là cặp (câu, cấu hình). Nhãn được lấy theo người duyệt 1.

1. **Tỷ lệ đủ theo cấu hình** (`per_config`): tỷ lệ nhãn *đủ* kèm CI 95% bootstrap
   (2000 lần lặp, hạt giống 42), tỷ lệ "ít nhất một phần", điểm ý trung bình
   (Σ điểm / (2 × số ý)), phân bố nhãn, và tách theo loại câu.
2. **Phép so sánh chính B3 − B1f** (`paired["B3-B1f"]`), ghép cặp theo câu:
   - chênh lệch tỷ lệ *đủ* và **McNemar chính xác** hai phía trên các cặp lệch
     (B3 đủ mà B1f không, và ngược lại);
   - chênh lệch điểm ý trung bình kèm CI 95% bootstrap và **Wilcoxon** ký-hạng (hai phía);
   - Wilcoxon trên nhãn thứ bậc (thiếu = 0, một phần = 1, đủ = 2) làm phân tích phụ.
   Với n = 24 câu, phép thử chỉ phát hiện được khác biệt lớn. Báo cáo phải nêu chênh lệch
   và CI, không chỉ p. B3 − B1 (nếu có) là phân tích thăm dò.
3. **Đối chiếu với `sym_recall`** (`vs_sym_recall`): bảng chéo giữa `sym_recall` = 1 / < 1
   và nhãn; số và tỷ lệ trường hợp **`sym_recall` = 1 nhưng không đủ** (chỉ báo chính của
   phần này); số trường hợp `sym_recall` < 1 nhưng vẫn đủ; tỷ lệ đồng thuận nhị phân; danh
   sách các cặp lệch để trích ví dụ cho báo cáo.
4. **Độ tin cậy** (`agreement_overlap`): trên 10 ngữ cảnh chồng lấp, báo đồng thuận chính
   xác của nhãn, Cohen's κ trọng số tuyến tính cho nhãn và cho từng ý, cùng bảng chéo 3×3.
5. Override nhãn được liệt kê (`label_overrides`). Phân tích độ nhạy dùng nhãn theo quy
   tắc thay cho nhãn người duyệt, chỉ báo cáo khi có override.

**Diễn giải:** nhãn *đủ* nghĩa là *ngữ cảnh chứa bằng chứng*, không có nghĩa là mô hình
đã dùng bằng chứng đó. Mối liên hệ giữa nhãn và điểm chấm câu trả lời
(`grader_N_result.csv`) chỉ được phân tích như **thăm dò**.

## 8. Giới hạn

- Mẫu con nhỏ (24 câu); kết quả bổ sung chứ không thay `sym_recall` trên toàn bộ 80 câu.
- Người duyệt nhìn được header tệp/dòng. Với B1f và B3 thì header không phân biệt được
  cấu hình, nhưng với B1 thì lộ (do dùng chunk).
- Cách tách ý tự động có thể gộp nhiều sự kiện vào một ý (danh sách impact). D4 xử lý
  trường hợp này bằng điểm 1, và ghi tỷ lệ vào `note`.
