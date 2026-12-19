# Paper/LaTeX

Bản LaTeX của bài báo tiếng Anh, chuyển đổi trung thực từ `Paper/paper-en.docx` (không đổi số
liệu/kết luận). Dùng cho mục tiêu arXiv-ready theo thông báo hoàn thiện tiểu luận hướng TT.

## Biên dịch

**Overleaf (khuyến nghị, không cần cài gì):** tạo project mới → upload `main.tex` và
`references.bib` → Recompile. Dùng engine mặc định (pdfLaTeX).

**Cục bộ** (cần bản phân phối TeX, ví dụ TeX Live hoặc MiKTeX):

```bash
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

## Còn thiếu / cần nhóm bổ sung tay

- **Hình kiến trúc pipeline** (mục 3 của bài báo): tệp `main.tex` để một placeholder
  `\todofig{...}` thay vì chèn ảnh thật, vì các ảnh ở `Presentation/figures/` hiện chưa được xác
  minh khớp đúng hình/chú thích với bản docx gốc. Tìm dòng `\todofig` trong `main.tex`, thay
  bằng `\includegraphics` trỏ tới hình đã xác minh, rồi xoá định nghĩa `\todofig` nếu không còn
  dùng.
- Nội dung số liệu, bảng, trích dẫn đã chuyển đủ 1:1 từ `paper-en.docx`; không cần đối chiếu lại
  trừ khi `paper-en.docx` được sửa sau thời điểm chuyển đổi này (19/12/2026) — khi đó cần chuyển
  lại các phần đã đổi, không chỉ phần mới.
