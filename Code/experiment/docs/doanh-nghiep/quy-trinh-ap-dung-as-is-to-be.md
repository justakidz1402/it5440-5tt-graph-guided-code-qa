# Quy trình áp dụng công cụ hỏi–đáp mã tại HAFC: AS-IS / TO-BE (việc P0-2b)

Phạm vi: quy trình **công việc của người** khi dùng công cụ (`ask.py`, cấu hình
B3) để tìm hiểu mã HAFT-Trucking — khác với pipeline kỹ thuật 6 bước của
Chương 5 (truy hồi → đóng gói → trả lời). Khung 6 khâu TO-BE lấy theo đề xuất
của giảng viên (bản đánh giá 07/12, Kịch bản 2, "Quy trình áp dụng đề nghị").

Ký hiệu: **[GĐ]** = giả định, cần khảo sát xác nhận (xem
`khao-sat-hien-trang.md`); **[RP]** = có căn cứ trong repo.

---

## 1. AS-IS — cách dev hiện tìm hiểu mã chưa quen

| # | Bước | Người | Công cụ | Đầu ra | Căn cứ |
|---|---|---|---|---|---|
| 1 | Nhận việc (ticket/lỗi/yêu cầu) liên quan phần mã chưa quen | Dev | Hệ thống quản lý việc | Mô tả việc | [GĐ] |
| 2 | Tìm điểm vào: tên API, màn hình, thông báo lỗi | Dev | grep / tìm toàn repo, IDE | Vài tệp ứng viên | [GĐ] |
| 3 | Lần theo lời gọi | Dev | Go to definition, Find usages | Hiểu luồng (trong đầu, không ghi) | [GĐ] |
| 4 | Hỏi người đã viết mã khi bế tắc | Dev, đồng nghiệp | Chat/trực tiếp | Giải thích miệng | [GĐ] |
| 5 | (Tùy người) hỏi trợ lý AI, dán đoạn mã thủ công | Dev | ChatGPT/Copilot/… | Câu trả lời không kèm vị trí mã | [GĐ] — chính sách AI chưa rõ |
| 6 | Sửa mã, review, test | Dev, reviewer | IDE, CI | Commit | [GĐ] |

Điểm yếu cần khảo sát xác nhận **[GĐ]**: không có bước ghi lại kết quả tìm
hiểu; phụ thuộc người nắm mã; đánh giá ảnh hưởng (impact) dựa vào Find usages
nên dễ sót lời gọi gián tiếp; không đo được thời gian.

Số liệu hiện có liên quan **[RP]**: user study 30/11 (nhánh "không công cụ" =
IDE + grep) — thời gian TB 300,7 s/nhiệm vụ, 5/12 lượt ghi `completed=0`
(định nghĩa `completed` đang chờ giải trình). Đây là dữ liệu thăm dò, chưa dùng
làm mốc AS-IS chính thức.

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
| Claude | `python ask.py --claude "…"` | **Có** — prompt chứa đoạn mã truy hồi được gửi tới Anthropic qua `claude -p` | **Chỉ khi** HAFC đồng ý bằng văn bản (`mau-bien-ban-xac-nhan-HAFC.md` mục 2); đặt `EXP_CLAUDE_MODEL` để ghi đúng phiên bản model |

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
| Cấu hình | B3 | `--config` |
| Nhánh / mô hình trả lời | ☐ cục bộ: ___ ☐ Claude: ___ | `EXP_CHAT_MODEL` / `EXP_CLAUDE_MODEL` |
| Văn bản đồng ý Claude (nếu dùng) | số/ngày: ___ | |

> Lưu ý kỹ thuật: `ask.py` hiện **không tự ghi** run_id, graph hash hay câu trả
> lời ra tệp — phải ghi tay theo bảng trên và lưu nguyên văn đầu ra terminal
> (ví dụ `python ask.py … | tee logs/T-01_S1.txt`).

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
