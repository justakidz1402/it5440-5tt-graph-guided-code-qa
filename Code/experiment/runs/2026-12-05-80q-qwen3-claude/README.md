# Lượt chính (main run): 80 câu v1.0, retrieval qwen3-embedding:0.6b, trả lời/chấm Claude — 2026-12-05

`run_id = 2026-12-05-80q-qwen3-claude`. Đây là lượt nhóm chọn làm **lượt chính**
cho báo cáo cuối và bài báo (đánh giá của giảng viên 07/12, Kịch bản 3: "chọn
lượt chính, tạo run_id, không ghi đè nhiều lượt trong cùng results/").
Thư mục này **bất biến**: không sửa tệp ở đây; lượt chạy mới phải có thư mục
`runs/<run_id>/` riêng.

## Thành phần

| Tệp | Nội dung | Nguồn gốc |
|---|---|---|
| `questions.json` | Gold v1.0, 80 câu | Bản tại thời điểm đóng băng |
| `retrieval.jsonl` | 400 cặp câu × cấu hình, `packed` = id đơn vị đưa vào ngữ cảnh | `run.py retrieve`, `qwen3-embedding:0.6b` |
| `answers.jsonl` | 400 câu trả lời | Claude qua subagent Claude Code (`claude_bridge.py`); **phiên bản model không được ghi lại** |
| `judge.jsonl` | 400 điểm LLM-judge (chấm mù, không thấy cấu hình) | Claude (`claude_bridge.py`); phiên bản không ghi lại. Chỉ tham khảo |
| `grader_1.csv`, `grader_2.csv` | Phiếu trắng đã gửi người chấm | **Dựng lại 2026-12-07** từ bản trả về bằng cách xóa cột `score`/`note`; bản gửi gốc bị ghi đè ngày 05/12 |
| `grader_1_result.csv`, `grader_2_result.csv` | Phiếu người chấm trả về | Chấm mù lượt 2 — theo nhóm khai báo, chưa xác minh hồ sơ gốc (cần hồ sơ gốc, xem `docs/data-provenance.md`) |
| `grading_key.json` | Mã dòng ngẫu nhiên → (câu, cấu hình) | `run.py sheet` |
| `grading_report.json` | κ = 0,9326 (trọng số tuyến tính), 400/400 cặp | `run.py kappa --final` |
| `linkage.jsonl`, `linkage_report.json` | Hash từng cặp: câu hỏi, đồ thị, ngữ cảnh, prompt, câu trả lời, mã dòng, điểm | `linkcheck.py` |
| `manifest.json`, `REPORT.md`, `b3_sensitivity.jsonl` | Cấu hình, báo cáo tự động, phân tích độ nhạy (thăm dò) | `run.py manifest`, `report.py`, `run.py sensitivity` |

**Không thuộc lượt này:** nghiên cứu người dùng RQ3 (`results/user_study.csv`)
được làm ngày 30/11 trên retrieval `mxbai-embed-large`, nằm ở
`../2026-11-30-80q-mxbai-human-grading-final/`.

## Kiểm tra liên kết bằng chứng

```
cd experiment
python linkcheck.py runs/2026-12-05-80q-qwen3-claude
```

Kết quả ngày 2026-12-07: **400/400 cặp OK**. Mọi ngữ cảnh dựng lại được từ
corpus đã ghim. Hai phiếu người chấm khớp `answers.jsonl` từng dòng; 44 dòng
mỗi phiếu chỉ khác ký tự xuống dòng (CRLF do git autocrlf). Ngữ cảnh lượt này
khác lượt 30/11 ở 240/400 cặp (toàn bộ B1, B1f, B3), nên điểm của hai lượt
**không được ghép** với nhau.

Phép kiểm tra chứng minh các tệp nhất quán với nhau; nó **không** chứng minh
thời điểm hay người tạo ra từng tệp — phần đó cần hồ sơ gốc.
