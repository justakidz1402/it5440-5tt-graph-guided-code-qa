# Quy trình áp dụng công cụ hỏi–đáp mã tại HAFC: AS-IS / TO-BE (việc P0-2b)

Phạm vi: quy trình **công việc của người** khi dùng công cụ (`ask.py`, cấu hình
B3) để tìm hiểu mã HAFT-Trucking — khác với pipeline kỹ thuật 6 bước của
Chương 5 (truy hồi → đóng gói → trả lời). Khung 6 khâu TO-BE lấy theo đề xuất
của giảng viên (bản đánh giá 07/12, Kịch bản 2, "Quy trình áp dụng đề nghị").

Ký hiệu: **[GĐ]** = giả định, cần khảo sát xác nhận (xem
`khao-sat-hien-trang.md`); **[RP]** = có căn cứ trong repo; **[KS]** = có căn
cứ trong khảo sát hiện trạng 3 người (S1–S3), thực hiện 14–17/12/2026, xem
`khao-sat-hien-trang-tu-dien.md` mục "Kết quả đã thu thập" và
`khao-sat-hien-trang.md` mục D.

**Cập nhật 18/12/2026:** khảo sát hiện trạng đã có kết quả thật (3/3–5 người
dự kiến). Bảng dưới đây đổi nhãn theo mức xác nhận; **[GĐ]** còn lại là phần
khảo sát không hỏi tới, không phải phần đã hỏi mà chưa có câu trả lời.

---

## 1. AS-IS — cách dev hiện tìm hiểu mã chưa quen

| # | Bước | Người | Công cụ | Đầu ra | Căn cứ |
|---|---|---|---|---|---|
| 1 | Nhận việc (ticket/lỗi/yêu cầu) liên quan phần mã chưa quen | Dev | Hệ thống quản lý việc | Mô tả việc | [GĐ] — khảo sát chỉ hỏi loại nhiệm vụ (B2), không hỏi có qua hệ thống ticket hay không; biết được nhiệm vụ gần nhất của S1/S2/S3 lần lượt là "hỗ trợ vận hành"/"review"/"sửa lỗi" [KS] |
| 2 | Tìm điểm vào: tên API, màn hình, thông báo lỗi | Dev | grep / tìm toàn repo, IDE | Vài tệp ứng viên | [KS] — tần suất dùng (thang 1–5) khác nhau rõ theo người: grep S1=4, S2=1, S3=4; IDE go-to-def S1=2, S2=1, S3=4. **Không đồng nhất như giả định ban đầu**: người kinh nghiệm nhất (S2, trưởng nhóm, >5 năm) dùng grep/IDE ít nhất, thiên về đọc docs (5) và debug (5) |
| 3 | Lần theo lời gọi | Dev | Go to definition, Find usages | Hiểu luồng (trong đầu, không ghi) | [KS] một phần — cùng số liệu IDE go-to-def ở dòng 2; khảo sát không hỏi riêng "Find usages"; "hiểu luồng không ghi lại" vẫn là [GĐ] (không có câu hỏi về việc có ghi chép hay không) |
| 4 | Hỏi người đã viết mã khi bế tắc | Dev, đồng nghiệp | Chat/trực tiếp | Giải thích miệng | [KS] — "hỏi đồng nghiệp" (tần suất 1–5): S1=5, S2=2, S3=5; số lần hỏi ở nhiệm vụ gần nhất: S1=1, S2=1, S3=3. Xác nhận là hành vi có thật nhưng mức phụ thuộc khác nhau theo người, không đồng đều |
| 5 | (Tùy người) hỏi trợ lý AI, dán đoạn mã thủ công | Dev | ChatGPT/Copilot/… | Câu trả lời không kèm vị trí mã | [KS] **xác nhận mạnh** — cả 3 người dùng trợ lý AI "hằng ngày"/"hằng ngày"/"thường xuyên" (B1); mục B4 xác nhận đúng giả định "chính sách AI chưa rõ": cả 3 đều ghi HAFC **không có quy định bằng văn bản**, "dịch vụ được phép" đều ghi tay tự do (không ai tick ô có sẵn), cả 3 đều ghi "Tổng giám đốc" là người có quyền cho phép |
| 6 | Sửa mã, review, test | Dev, reviewer | IDE, CI | Commit | [KS] một phần — B3 xác nhận lỗi/bỏ sót "thường phát hiện ở" review/test/production (S1: test; S2: review+test+production; S3: review+production), **không phải tự thấy trước khi sửa mã** — khớp giả định ban đầu rằng bước review/test là nơi bắt lỗi chính, không phải bước tự kiểm |

Điểm yếu, nay có căn cứ khảo sát **[KS]** (trừ câu ghi chú riêng):
- Không có bước ghi lại kết quả tìm hiểu — vẫn **[GĐ]**, khảo sát không hỏi câu này.
- Phụ thuộc người nắm mã — **[KS]**: "hỏi đồng nghiệp" là công cụ có tần suất cao nhất hoặc ngang AI ở 2/3 người (S1, S3); S2 ít hỏi đồng nghiệp hơn nhưng phụ thuộc đọc docs/debug/AI ở mức tối đa (5/5).
- Đánh giá ảnh hưởng (impact) dễ sót — **[KS]**: mục B3 "bỏ sót đánh giá ảnh hưởng" được S3 chấm cao nhất (5/5, người ít kinh nghiệm với repo nhất, <3 tháng); S1, S2 chấm thấp hơn (3, 1). Thời gian làm nhiệm vụ loại impact cũng dài nhất trong 4 loại ở cả 3 người (S1 30–60p, S2 và S3 >60p) — khớp giả định impact là khâu tốn thời gian và dễ sót nhất.
- Không đo được thời gian — **[KS]** một phần: phiếu tự điền chỉ cho chọn **khoảng** thời gian (không phải số phút chính xác), nên xác nhận đúng giả định "không có số đo chính xác AS-IS", nhưng đã có khoảng ước lượng tự khai (xem bảng D2 ở `khao-sat-hien-trang.md`), không còn là "hoàn toàn không có dữ liệu".

Số liệu hiện có liên quan:
- **[KS]** Khảo sát hiện trạng 3 người (14–17/12/2026, xác nhận HAFC 17/12/2026): mức khó khăn tự chấm khi gặp mã chưa quen tỷ lệ nghịch với thời gian làm việc với repo — S3 (<3 tháng) khó khăn 4/5, mất 45 phút, hỏi 3 lần; S1/S2 (>1 năm) khó khăn 2–3/5, mất 10–15 phút, hỏi 1 lần. Đây là **số tự khai** (self-report), không phải số đo, và cỡ mẫu 3 người không đại diện thống kê.
- **[RP]** user study (từng cặp người dùng đo ngày 25–27/11/2026, dữ liệu gộp vào thư mục kết quả ngày 30/11/2026 — xem `Industrial_Evaluation/Confirmation/README.md`; nhánh "không công cụ" = IDE + grep) — thời gian TB 300,7 s/nhiệm vụ, 5/12 lượt ghi `completed=0` dù thời gian ngắn (203–341s, dưới mốc 600s) — nhóm xác nhận (khai báo, không có log `reason` lúc đo để kiểm chứng độc lập) đây là các lượt dev tự tuyên bố bỏ cuộc trước khi hết giờ, dù 3/5 lượt vẫn có câu trả lời được chấm đúng. Đây là dữ liệu thăm dò, chưa dùng làm mốc AS-IS chính thức.

**Giới hạn khi gộp hai nguồn:** khảo sát (tự khai, theo khoảng) và user study (đo, theo giây) dùng đơn vị và cách thu khác nhau, không cộng gộp hay quy đổi trực tiếp; chỉ dùng cùng nhau để mô tả bối cảnh định tính.

---

## 2. TO-BE — 6 khâu áp dụng

```mermaid
flowchart TD
    A[1. Chọn nhiệm vụ<br/>ĐD dự án + nhóm] --> B[2. Đóng băng mã và chỉ mục<br/>commit, run_id, graph hash]
    B --> K{Nhánh trả lời?}
    K -- "Ollama cục bộ<br/>(mã không rời máy)" --> C[3. Hỏi + nhận bằng chứng<br/>Dev dùng ask.py]
    K -- "Claude (--claude)<br/>mã rời máy" --> P{HAFC đã đồng ý<br/>bằng văn bản?}
    P -- Chưa --> X[Dừng: chỉ dùng nhánh cục bộ]
    X --> C
    P -- Rồi --> C
    C --> D[4. Kiểm trong IDE<br/>Dev + người duyệt]
    D -- "Sai/thiếu" --> E
    D -- "Đúng" --> E[5. Ghi kết quả<br/>Điều phối viên - phiếu mỗi lượt]
    E --> F{Hết nhiệm vụ<br/>của đợt?}
    F -- Chưa --> C
    F -- Rồi --> G[6. Tổng kết pilot<br/>ĐD HAFC - phiếu tổng kết + ký]
```

### 2.1. Đầu vào / đầu ra từng khâu

| Khâu | Đầu vào | Việc | Đầu ra (kiểm tra được) |
|---|---|---|---|
| 1. Chọn nhiệm vụ | Bảng nhiệm vụ điển hình (khảo sát §C); bộ N1–N4 | Chọn nhiệm vụ thật, ghi mức khó, **tiêu chí hoàn thành ghi trước** | Danh sách nhiệm vụ có mã (T-01…), loại L/H/T/I, đáp án/tiêu chí |
| 2. Đóng băng | Repo HAFT-Trucking; `experiment/` | Ghim commit `7ffab7d`; ghi run_id tham chiếu, embedding, graph hash, mô hình trả lời | Dòng "cấu hình phiên" (mục 2.3) |
| 3. Hỏi + bằng chứng | Câu hỏi của dev | Chạy `ask.py`; công cụ in danh sách `tệp:dòng` **trước** câu trả lời | Câu trả lời + đơn vị bằng chứng (lưu nguyên văn) |
| 4. Kiểm trong IDE | Câu trả lời + tệp:dòng | Mở vị trí, xác minh hàm/luồng; với impact đối chiếu Find usages; với thay đổi mã chạy test phù hợp | Kết luận Đúng / Đúng một phần / Sai / Không kiểm được + lý do |
| 5. Ghi kết quả | Kết quả khâu 3–4 | Điền phiếu mỗi lượt (mục 4) | Phiếu đủ cột, có dấu thời gian |
| 6. Tổng kết | Toàn bộ phiếu | Tính KPI, liệt kê ca thất bại, chi phí, phạm vi dùng tiếp | Phiếu tổng kết pilot (mục 5) có chữ ký HAFC |

### 2.2. Vai trò (RACI)

R = thực hiện, A = chịu trách nhiệm cuối, C = tham vấn, I = được báo.

| Khâu | Dev HAFC | Người duyệt HAFC | Đại diện HAFC | Người phụ trách công cụ (nhóm) | Điều phối viên (nhóm) |
|---|---|---|---|---|---|
| 1. Chọn nhiệm vụ | C | C | **A** | I | R |
| 2. Đóng băng mã/chỉ mục | I | I | C (quyền dùng mã) | **R/A** | I |
| 3. Hỏi + nhận bằng chứng | **R/A** | I | I | C (hỗ trợ kỹ thuật) | I |
| 4. Kiểm trong IDE | R | **A** | I | I | I |
| 5. Ghi kết quả | C | C | I | I | **R/A** |
| 6. Tổng kết pilot | C | C | **A** (ký) | C | R |

Người duyệt HAFC là người quyết định câu trả lời "đúng" khi dev không chắc —
không phải thành viên nhóm 5TT.

### 2.3. Kiểm soát dữ liệu rời máy

| Nhánh | Lệnh | Mã HAFC có gửi ra ngoài? | Điều kiện dùng |
|---|---|---|---|
| Cục bộ (Ollama) | `python ask.py "…"` | Không — embedding và trả lời chạy trên máy | Không cần thêm đồng ý ngoài phạm vi dùng mã hiện có |
| Claude | `python ask.py --claude "…"` | **Có** — prompt chứa đoạn mã truy hồi được gửi tới Anthropic qua `claude -p` | **Chỉ khi** HAFC đồng ý bằng văn bản (`mau-bien-ban-xac-nhan-HAFC.md` mục 2); đặt `EXP_CLAUDE_MODEL` (bắt buộc với `--claude`) để ghi đúng phiên bản model; mức cô lập của `claude -p` chưa kiểm chứng, không coi là bảo đảm riêng tư |

Quy tắc: điều phối viên kiểm tra văn bản đồng ý **trước** buổi; nếu chưa có thì
cả buổi chỉ dùng nhánh cục bộ và ghi rõ vào phiếu.

**Dòng cấu hình phiên** (điền một lần mỗi buổi, khâu 2):

| Trường | Giá trị | Cách lấy |
|---|---|---|
| Ngày/giờ | ___ | |
| Commit corpus | `7ffab7d…` | `experiment/corpus/COMMIT` |
| Commit công cụ (`experiment/`) | ___ | `git log -1 --format=%h` |
| run_id tham chiếu | `2026-12-05-80q-qwen3-claude` / ___ | lượt chính |
| Embedding | `qwen3-embedding:0.6b` / ___ | `EXP_EMBED_MODEL` |
| Graph hash | ___ (lượt chính: `fadf82debc9673d4`) | `python -c "import linkcheck, config as C; print(linkcheck.file_hash(C.GRAPH_PATH))"` |
| Cấu hình | B1f (pilot thật tại HAFC dùng cấu hình này, xem `Industrial_Evaluation/Pilot/README.md`; B3 chỉ là ví dụ mẫu) | `--config` |
| Nhánh / mô hình trả lời | ☐ cục bộ: ___ ☐ Claude: ___ | `EXP_CHAT_MODEL` / `EXP_CLAUDE_MODEL` |
| Văn bản đồng ý Claude (nếu dùng) | số/ngày: ___ | |

> Lưu ý kỹ thuật: `ask.py` tự ghi nhật ký pilot dạng JSONL (mặc định `pilot_logs/`;
> tắt bằng `--no-log`). Nhật ký ghi mã người dùng `U<n>` (`--user`), cấu hình, thời
> gian và độ dài + hash câu trả lời; chỉ ghi nguyên văn câu trả lời khi có
> `--log-answer`. Nhật ký **không ghi run_id hay graph hash**: hai mục này vẫn ghi
> tay theo bảng trên. Câu hỏi và ghi chú do người dùng gõ được ghi nguyên văn nên có
> thể chứa mã nếu người dùng dán vào. Chi tiết: `experiment/docs/HUONG-DAN-HAFC.md`.

---

## 3. KPI đo hiệu quả triển khai

| KPI | Định nghĩa | Nguồn | Ghi chú |
|---|---|---|---|
| Thời gian định vị (time-to-locate) | Từ lúc đọc đề đến lúc dev nêu được tệp + hàm đúng lần đầu (giây) | Cột thời gian phiếu mỗi lượt | So với ước lượng AS-IS (khảo sát) và nhánh không công cụ nếu có |
| Tỷ lệ trả lời được xác minh đúng | Số lượt "Đúng" ở khâu 4 / tổng lượt có công cụ | Cột kiểm IDE | Tách theo loại L/H/T/I |
| Tỷ lệ bỏ dở | Số lượt dev **tự dừng** hoặc **hết giờ** mà chưa có đáp án / tổng lượt | Cột trạng thái | Định nghĩa trước buổi, không suy từ thời gian |
| Điểm tin cậy | Dev tự chấm 1–5 "tôi tin câu trả lời này đủ để làm việc" | Phiếu mỗi lượt | Đối chiếu với kết quả kiểm IDE (tin nhưng sai = ca nguy hiểm) |
| Bỏ sót (impact) | Precision/recall danh sách hàm bị ảnh hưởng so với đáp án | Phiếu + đáp án | Chỉ cho nhiệm vụ loại I |
| Ca có hại | Số lượt câu trả lời sai mà dev **không** phát hiện ở khâu 4 | Người duyệt | Báo cáo từng ca |
| Chi phí | Thời gian chạy công cụ/lượt; số lượt gửi Claude | Đầu ra `ask.py` (dòng `(…s, model …)`) | |

---

## 4. Phiếu ghi nhận mỗi lượt hỏi (khâu 5)

Mỗi dòng = một lượt hỏi. Một nhiệm vụ có thể có nhiều lượt hỏi.

| Mã nhiệm vụ | Người (S/P) | Lượt | Câu hỏi (nguyên văn) | run_id / graph hash | Nhánh (cục bộ/Claude) | Đơn vị bằng chứng trả về (tệp:dòng) | Kiểm IDE (Đúng / Một phần / Sai / Không kiểm được) | Bắt đầu (hh:mm:ss) | Kết thúc (hh:mm:ss) | Tin cậy 1–5 | Trạng thái (hoàn thành / bỏ dở / hết giờ) | Tệp log | Ghi chú (thiếu gì, sai chỗ nào) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T-01 | | 1 | | | | | | | | | | | |
| | | | | | | | | | | | | | |
| | | | | | | | | | | | | | |

Quy tắc ghi: không sửa ô sau khi lượt kết thúc; sai sót bổ sung bằng dòng
ghi chú mới có ngày. Lưu bản trắng và bản đã điền thành hai tệp riêng.

---

## 5. Phiếu tổng kết pilot (khâu 6)

**Đợt pilot:** ___ **Ngày:** ___ **Địa điểm:** ___
**Cấu hình phiên:** (đính kèm bảng mục 2.3) **Số người:** ___ **Số nhiệm vụ / lượt hỏi:** ___ / ___

| KPI | Có công cụ | Không công cụ (nếu có) | Ghi chú |
|---|---|---|---|
| Thời gian định vị trung vị (s) | | | |
| % xác minh đúng | | | |
| % bỏ dở | | | |
| Tin cậy trung bình (1–5) | | | |
| Impact precision / recall | | | |
| Số ca có hại | | | |

**Ca thất bại tiêu biểu** (mã nhiệm vụ, câu hỏi, lỗi, nguyên nhân dự đoán):
___

**Chi phí / điều kiện vận hành** (máy, thời gian cài đặt, dữ liệu gửi ra ngoài):
___

**Phạm vi đề xuất sử dụng tiếp** (☐ dừng ☐ dùng thử nội bộ cho loại câu ___ ☐
chỉ nhánh cục bộ ☐ khác): ___

**Giới hạn** (cỡ mẫu, mức quen mã, nhiệm vụ không đại diện…): ___

| Vai trò | Họ tên | Ký | Ngày |
|---|---|---|---|
| Điều phối viên (nhóm 5TT) | ___ | | ___ |
| Người duyệt kỹ thuật HAFC | ___ | | ___ |
| Đại diện HAFC | ___ | | ___ |
