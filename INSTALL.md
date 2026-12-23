# INSTALL

Hướng dẫn cài đặt cho công cụ `B3` (truy hồi dẫn hướng bởi đồ thị gọi hàm). Tất cả lệnh chạy
trong thư mục `Code/experiment/`, trừ khi ghi khác.

## 1. Yêu cầu hệ thống

- **Hệ điều hành:** đã chạy trên Windows 11 (chính) và xác nhận chạy được trên Python 3.11,
  3.12, 3.13; không phụ thuộc hệ điều hành cụ thể (chỉ dùng thư viện Python thuần + Ollama, nếu
  chạy cục bộ).
- **CPU/RAM:** không cần GPU. Đồ thị thực nghiệm (~1.700 node, ~5.300 cạnh) dựng trong ~7 giây
  trên máy thường. RAM khuyến nghị ≥ 8 GB khi dùng embedding cục bộ qua Ollama.
- **Dung lượng:** vài trăm MB cho venv + thư viện; model embedding cục bộ (nếu dùng Ollama)
  thêm ~0,5–1 GB mỗi model.
- **Python:** 3.11 hoặc 3.12 (ghim trong `requirements.txt`); 3.13 đã thử chạy được (16/12/2026)
  nhưng chưa ghim phiên bản thư viện chính thức cho 3.13.

## 2. Thư viện và thành phần phụ thuộc

```bash
git clone <repo-url>
cd it5440-5tt-graph-guided-code-qa/Code/experiment
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip install -e ../graphify   # Graphify (xây dựng call graph), bắt buộc cho B2/B3
```

- **Bắt buộc** (import trực tiếp): `numpy`, `requests`, `rank-bm25`, `scipy`, `networkx`, `pytest`.
- **Graphify** (`Code/graphify/`, gói `graphifyy`, lệnh `graphify`): công cụ mã nguồn mở bên thứ
  ba cài dạng editable từ `../graphify` (không cài từ PyPI); xem `Code/graphify/LICENSE`. Chỉ
  cần để dựng lại đồ thị (`graphify update`) và cho cấu hình B2/B3; `reproduce.py` và
  `linkcheck.py` không cần Graphify.
- **Tùy chọn** (chỉ khi đổi backend embedding hoặc dựng/kiểm tài liệu Word/PowerPoint/PDF): xem
  chú thích đầy đủ trong `Code/experiment/requirements.txt`.

## 3. Mô hình AI / biến môi trường

### Chạy hoàn toàn cục bộ (Ollama — khuyến nghị để thử nghiệm, không gửi mã ra ngoài)

```bash
ollama pull qwen3-embedding:0.6b   # embedding chính (lượt kết quả dùng model này)
# tùy chọn, để sinh câu trả lời cục bộ (chất lượng yếu hơn Claude — xem Paper/LaTeX/main.tex §5.3):
ollama pull qwen2.5-coder:3b
```

Biến môi trường chính (xem `Code/experiment/config.py` để biết đầy đủ):

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `EXP_CORPUS_DIR` | Thư mục mã nguồn cần truy hồi | `corpus/code` (không có trong bản public — dùng `examples/oss-demo/corpus` để thử) |
| `EXP_EMBED_MODEL` | Model embedding Ollama | `qwen3-embedding:0.6b` |
| `EXP_CHAT_MODEL` | Model sinh câu trả lời cục bộ | `qwen2.5-coder:3b` |
| `OLLAMA_HOST` | Địa chỉ Ollama server | `http://localhost:11434` |

### Chạy qua Claude (gửi mã ra ngoài máy — chỉ dùng khi có sự đồng ý của chủ sở hữu mã nguồn)

Cần cài [Claude Code CLI](https://claude.com/claude-code) và đăng nhập; không cần API key riêng
trong biến môi trường (CLI tự quản lý phiên đăng nhập). Dùng cờ `--claude` của `ask.py` (xem
`USAGE.md`); không có cờ này, công cụ không bao giờ gửi mã ra ngoài.

```text
EXP_CLAUDE_MODEL=<tên model CLI báo cáo, ví dụ claude-sonnet-5>   # bắt buộc khi dùng --claude
```

## 4. Kiểm tra cài đặt thành công

```bash
.venv/Scripts/python -m pytest -q
```

Kỳ vọng: nếu clone công khai (không có `corpus/code/` — mã nguồn HAFC thật, không công khai),
khoảng 37 test SKIP sạch (các test cần corpus thật) thay vì FAIL/ERROR, phần còn lại PASS; một số
SKIP khác nếu không có Ollama chạy (test liên quan embedding cục bộ). Có đủ corpus thật thì chỉ
còn 7 SKIP (do Ollama). Xem `Code/experiment/ERRATA.md` mục E12. Xem thêm `USAGE.md` để chạy một
kịch bản đầu-cuối thật.

## 5. Lỗi thường gặp

| Lỗi | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `ModuleNotFoundError: graphifyy` | Chưa cài Graphify dạng editable | `pip install -e ../graphify` |
| Test embedding bị SKIP | Không có Ollama chạy hoặc chưa `ollama pull` model | Bỏ qua nếu chỉ cần B0/B2, hoặc cài Ollama + pull model |
| `EXP_CLAUDE_MODEL` not set khi dùng `--claude` | Thiếu biến môi trường bắt buộc | Đặt `EXP_CLAUDE_MODEL` theo tên CLI báo cáo |
| `reproduce.py` báo SKIP ở bước `linkcheck` | Không có corpus HAFC thật (đúng thiết kế — xem `REPRODUCE.md`) | Dùng `examples/oss-demo/` để chạy đầu-cuối không cần corpus thật |
