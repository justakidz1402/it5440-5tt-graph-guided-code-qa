"""Build the human-readable report folder (CSV, XLSX, MD, DOCX, PDF) for the
Claude-answered 80-question run, in the same layout as the group's earlier report folders.

    python make_claude_report.py OUT_DIR
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import metrics as M
from run import ANSWERS, JUDGE, MANIFEST, RETRIEVAL, load_questions, read_jsonl

CFGS = ["B0", "B1", "B1f", "B2", "B3"]
NAMES = {"B0": "BM25 theo chunk", "B1": "RAG vector theo chunk", "B1f": "Vector theo hàm/lớp",
         "B2": "Graphify gốc (từ khóa + BFS)", "B3": "Đề xuất: seed vector + mở rộng call graph"}
TYPES = ["locate", "behavior", "trace", "impact"]
AREAS = [("web/src/", "Frontend / React"), ("/live/", "SSE / live update"), ("/roles/", "IAM / roles"),
         ("/iam/", "IAM / roles"), ("/auth/", "Auth / account"), ("/accounts/", "Auth / account"),
         ("/core/security", "Auth / account"), ("/api/", "API / middleware"), ("/mail/", "Email / worker"),
         ("/dashboard/", "Dashboard backend"), ("/map_api/", "Map / dẫn xuất GPS"),
         ("/segments", "Map / dẫn xuất GPS"), ("/eupfin/", "GPS / worker / provider"),
         ("/operations/", "GPS / worker / provider")]


def area_of(q: dict) -> str:
    votes = Counter()
    for g in q["gold_symbols"]:
        path = "/" + g.split("::")[0]
        votes[next((a for pat, a in AREAS if pat in path), "Khác")] += 1
    return votes.most_common(1)[0][0]


def collect() -> dict:
    qs = load_questions()
    ret = {(r["id"], r["config"]): r for r in read_jsonl(RETRIEVAL)}
    ans = {(a["id"], a["config"]): a for a in read_jsonl(ANSWERS)}
    jud = {(j["id"], j["config"]): j["score"] for j in read_jsonl(JUDGE)}
    man = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    for q in qs:
        q["area"] = area_of(q)
    return {"qs": qs, "ret": ret, "ans": ans, "jud": jud, "man": man,
            "model": next(iter(ans.values()))["model"] if ans else "?",
            "judge_model": next(iter(read_jsonl(JUDGE)), {}).get("judge_model", "?")}


def summary(d: dict) -> dict:
    qs, ret, jud, ans = d["qs"], d["ret"], d["jud"], d["ans"]
    ids = [q["id"] for q in qs]
    s = {"overall": {}, "by_type": defaultdict(dict), "by_area": defaultdict(dict), "tests": {}}
    for c in CFGS:
        rec = [ret[(i, c)]["sym_recall"] for i in ids]
        sc = [jud[(i, c)] for i in ids if jud.get((i, c)) is not None]
        lo, hi = M.bootstrap_ci(rec)
        s["overall"][c] = {"sym_recall": mean(rec), "ci": (lo, hi), "hit5": mean(ret[(i, c)]["hit@5"] for i in ids),
                           "judge_sum": sum(sc), "judge_n": len(sc), "judge_mean": mean(sc) if sc else None,
                           "n2": sum(x == 2 for x in sc), "n1": sum(x == 1 for x in sc), "n0": sum(x == 0 for x in sc),
                           "mention": mean(M.answer_mentions(ans[(q["id"], c)]["answer"], q["gold_symbols"]) for q in qs)}
        for t in TYPES:
            sub = [q["id"] for q in qs if q["type"] == t]
            s["by_type"][t][c] = {"sym_recall": mean(ret[(i, c)]["sym_recall"] for i in sub),
                                  "judge_sum": sum(jud.get((i, c)) or 0 for i in sub), "max": 2 * len(sub)}
        for a in sorted({q["area"] for q in qs}):
            sub = [q["id"] for q in qs if q["area"] == a]
            s["by_area"][a][c] = {"n": len(sub), "judge_sum": sum(jud.get((i, c)) or 0 for i in sub),
                                  "sym_recall": mean(ret[(i, c)]["sym_recall"] for i in sub)}
    for c in CFGS[:-1]:
        for metric in ("sym_recall", "judge"):
            if metric == "sym_recall":
                a = [ret[(i, "B3")]["sym_recall"] for i in ids]; b = [ret[(i, c)]["sym_recall"] for i in ids]
            else:
                pairs = [(jud.get((i, "B3")), jud.get((i, c))) for i in ids]
                pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
                a, b = [x for x, _ in pairs], [y for _, y in pairs]
            diff = [x - y for x, y in zip(a, b)]
            s["tests"][(c, metric)] = {"diff": mean(diff), "w": sum(x > 0 for x in diff),
                                       "t": sum(x == 0 for x in diff), "l": sum(x < 0 for x in diff),
                                       "p": M.wilcoxon(a, b)}
    return s


def f3(x): return f"{x:.3f}".replace(".", ",")
def pct(x): return f"{100 * x:.1f}%".replace(".", ",")
def pv(p): return f"{p:.2g}".replace(".", ",")


def write_csv(d, out: Path) -> None:
    with (out / "DOI_CHIEU_80_CAU_5_CAU_HINH.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Nhóm", "Mảng mã nguồn", "Câu hỏi", "Đáp án tham chiếu", "Gold symbols"]
                   + [f"sym_recall {c}" for c in CFGS] + [f"Điểm chấm {c}" for c in CFGS]
                   + [f"Câu trả lời {c}" for c in CFGS])
        for q in d["qs"]:
            k = lambda c: (q["id"], c)
            w.writerow([q["id"], q["type"], q["area"], q["question"], q["answer"], "; ".join(q["gold_symbols"])]
                       + [d["ret"][k(c)]["sym_recall"] for c in CFGS] + [d["jud"].get(k(c)) for c in CFGS]
                       + [d["ans"][k(c)]["answer"] for c in CFGS])


def markdown(d, s) -> str:
    ov, man = s["overall"], d["man"]
    L = [f"# BÁO CÁO KẾT QUẢ 80 CÂU HỎI – HAFT-TRUCKING (CLAUDE TRẢ LỜI VÀ CHẤM)", "",
         f"**Ngày lập:** 28/11/2026  ",
         f"**Phạm vi:** bộ 80 câu gốc đã rà soát (bản `{json.loads(Path('data/questions.json').read_text(encoding='utf-8'))['meta']['version']}`), 5 cấu hình truy hồi B0–B3, 400 câu trả lời  ",
         f"**Mô hình trả lời:** {d['model']} (Claude Code subagent) · **Mô hình chấm:** {d['judge_model']} (chấm mù, không thấy tên cấu hình)  ",
         f"**Embedding:** mxbai-embed-large qua sentence-transformers (cho vector trùng với bản Ollama, cosine = 1,0)", "",
         "> **Lưu ý nguồn số liệu:** điểm 0/1/2 trong báo cáo này do **LLM (Claude) chấm**, không phải người chấm. "
         "Đây là tín hiệu tham khảo; kết luận chính thức về độ đúng vẫn cần 2 người chấm mù và Cohen's kappa theo `docs/human-protocols.md`. "
         "Đáp án vàng vẫn ở trạng thái DRAFT, chưa được doanh nghiệp duyệt. Mã nguồn HAFT được gửi tới Claude trong lượt chạy này, "
         "khác với thiết kế ban đầu chạy hoàn toàn cục bộ.", "",
         "## 1. Thay đổi so với lượt trước", "",
         "- Bộ câu hỏi được rà soát lại với mã nguồn: 35 câu giữ nguyên, 38 câu sửa (đáp án, gold, cách hỏi, cờ lexical), 7 câu thay bằng câu ở mảng ít được hỏi (operations, eupfin, map_api, accounts).",
         "- Mô hình trả lời đổi từ `qwen2.5-coder:3b` (Ollama) sang Claude; mô hình chấm đổi từ `llama3.1:8b` sang Claude. Prompt giữ nguyên.",
         "- Kết quả qwen cũ được lưu ở `experiment/runs/2026-11-25-80q-qwen/`.", "",
         "## 2. Truy hồi (retrieval)", "",
         "| Cấu hình | Ý tưởng | sym_recall | CI 95% | hit@5 |", "|---|---|---:|---|---:|"]
    for c in CFGS:
        o = ov[c]
        L.append(f"| {c} | {NAMES[c]} | {f3(o['sym_recall'])} | [{f3(o['ci'][0])}; {f3(o['ci'][1])}] | {f3(o['hit5'])} |")
    L += ["", "| So sánh ghép cặp (80 câu) | Chênh sym_recall | Thắng/hòa/thua | Wilcoxon p |", "|---|---:|---:|---:|"]
    for c in CFGS[:-1]:
        t = s["tests"][(c, "sym_recall")]
        L.append(f"| B3 − {c} | {t['diff']:+.3f} | {t['w']}/{t['t']}/{t['l']} | {pv(t['p'])} |".replace(".", ","))
    L += ["", "## 3. Điểm câu trả lời (Claude chấm, thang 0–2)", "",
          "| Cấu hình | Tổng điểm /160 | Tỷ lệ | Số câu 2đ | 1đ | 0đ | Nêu đúng tên hàm vàng |", "|---|---:|---:|---:|---:|---:|---:|"]
    for c in CFGS:
        o = ov[c]
        L.append(f"| {c} | {o['judge_sum']}/{2 * o['judge_n']} | {pct(o['judge_sum'] / (2 * o['judge_n']))} | {o['n2']} | {o['n1']} | {o['n0']} | {f3(o['mention'])} |")
    L += ["", "| So sánh ghép cặp | Chênh điểm TB | Thắng/hòa/thua | Wilcoxon p |", "|---|---:|---:|---:|"]
    for c in CFGS[:-1]:
        t = s["tests"][(c, "judge")]
        L.append(f"| B3 − {c} | {t['diff']:+.3f} | {t['w']}/{t['t']}/{t['l']} | {pv(t['p'])} |".replace(".", ","))
    L += ["", "## 4. Theo loại câu hỏi (20 câu/loại)", "",
          "| Loại | " + " | ".join(f"{c} recall" for c in CFGS) + " | " + " | ".join(f"{c} điểm/40" for c in CFGS) + " |",
          "|---" * (1 + 2 * len(CFGS)) + "|"]
    for t in TYPES:
        row = s["by_type"][t]
        L.append(f"| {t} | " + " | ".join(f3(row[c]["sym_recall"]) for c in CFGS) + " | "
                 + " | ".join(str(row[c]["judge_sum"]) for c in CFGS) + " |")
    L += ["", "## 5. Theo mảng mã nguồn", "", "| Mảng | Số câu | " + " | ".join(f"{c} điểm" for c in CFGS) + " |",
          "|---|---:" + "|---:" * len(CFGS) + "|"]
    for a, row in sorted(s["by_area"].items(), key=lambda kv: -next(iter(kv[1].values()))["n"]):
        n = next(iter(row.values()))["n"]
        L.append(f"| {a} | {n} | " + " | ".join(f"{row[c]['judge_sum']}/{2 * n}" for c in CFGS) + " |")
    L += ["", "## 6. Giới hạn diễn giải", "",
          "- Điểm do LLM chấm; cùng họ mô hình với mô hình trả lời nên có thể thiên lệch. Không thay thế chấm mù của con người.",
          "- Mô hình trả lời mạnh hơn nhiều so với qwen 3B, nên điểm câu trả lời không so trực tiếp được với lượt cũ; số retrieval thì so được.",
          "- Không đo được thời gian sinh câu trả lời; số token là ước lượng 4 ký tự/token.",
          "- Bộ câu hỏi đã rà soát nhưng gold vẫn DRAFT; tham số B3 giữ nguyên (α = γ = 0,5; 5 seed; 2 bước), không tinh chỉnh.", "",
          "## Phụ lục", "", "- `DOI_CHIEU_80_CAU_5_CAU_HINH.csv`: từng câu với sym_recall, điểm và câu trả lời của 5 cấu hình.",
          "- `HAFT_80_CAU_CLAUDE_BANG_DIEM.xlsx`: bảng tổng hợp, đối chiếu 80 câu và câu trả lời từng cấu hình.",
          "- Dữ liệu gốc: `experiment/results/` (retrieval.jsonl, answers.jsonl, judge.jsonl, b3_sensitivity.jsonl, REPORT.md)."]
    return "\n".join(L) + "\n"


def write_xlsx(d, s, out: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    head = Font(bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="1F4E78")
    wrap = Alignment(wrap_text=True, vertical="top")

    def table(ws, rows, widths):
        for r in rows:
            ws.append(r)
        for cell in ws[1]:
            cell.font, cell.fill = head, fill
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = wrap
        ws.freeze_panes = "A2"

    ws = wb.active; ws.title = "Tổng hợp"
    rows = [["Cấu hình", "Ý tưởng", "sym_recall", "hit@5", "Tổng điểm", "Tối đa", "Tỷ lệ", "Câu 2đ", "Câu 1đ", "Câu 0đ"]]
    for c in CFGS:
        o = s["overall"][c]
        rows.append([c, NAMES[c], round(o["sym_recall"], 3), round(o["hit5"], 3), o["judge_sum"], 2 * o["judge_n"],
                     round(o["judge_sum"] / (2 * o["judge_n"]), 3), o["n2"], o["n1"], o["n0"]])
    table(ws, rows, [10, 38, 12, 10, 12, 10, 10, 9, 9, 9])
    ws2 = wb.create_sheet("Đối chiếu 80 câu")
    rows = [["ID", "Nhóm", "Mảng", "Câu hỏi", "Đáp án tham chiếu"] + [f"recall {c}" for c in CFGS] + [f"điểm {c}" for c in CFGS]]
    for q in d["qs"]:
        rows.append([q["id"], q["type"], q["area"], q["question"], q["answer"]]
                    + [d["ret"][(q["id"], c)]["sym_recall"] for c in CFGS] + [d["jud"].get((q["id"], c)) for c in CFGS])
    table(ws2, rows, [7, 10, 20, 50, 60] + [10] * 10)
    for c in CFGS:
        w = wb.create_sheet(f"Trả lời {c}")
        rows = [["ID", "Câu hỏi", "Câu trả lời", "sym_recall", "Điểm"]]
        for q in d["qs"]:
            rows.append([q["id"], q["question"], d["ans"][(q["id"], c)]["answer"],
                         d["ret"][(q["id"], c)]["sym_recall"], d["jud"].get((q["id"], c))])
        table(w, rows, [7, 50, 90, 11, 8])
    wb.save(out / "HAFT_80_CAU_CLAUDE_BANG_DIEM.xlsx")


def write_docx(md: str, out: Path) -> Path:
    import docx
    from docx.shared import Pt
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(12)
    lines = md.splitlines(); i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("# "):
            doc.add_heading(ln[2:], 0)
        elif ln.startswith("## "):
            doc.add_heading(ln[3:], 1)
        elif ln.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append([c.strip() for c in lines[i].strip("|").split("|")]); i += 1
            block = [r for r in block if not set("".join(r)) <= set("-: ")]
            t = doc.add_table(rows=len(block), cols=len(block[0])); t.style = "Table Grid"
            for r, row in enumerate(block):
                for cidx, val in enumerate(row):
                    t.cell(r, cidx).text = val.replace("`", "")
                    if r == 0:
                        for run in t.cell(r, cidx).paragraphs[0].runs:
                            run.bold = True
            continue
        elif ln.strip():
            text = ln.lstrip("> ").replace("**", "").replace("`", "")
            if text.startswith("- "):
                doc.add_paragraph(text[2:], style="List Bullet")
            else:
                doc.add_paragraph(text)
        i += 1
    path = out / "HAFT_BAO_CAO_CLAUDE_80_CAU.docx"
    doc.save(path)
    return path


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    d = collect(); s = summary(d)
    md = markdown(d, s)
    (out / "BAO_CAO_KET_QUA_CLAUDE_80_CAU.md").write_text(md, encoding="utf-8")
    write_csv(d, out); write_xlsx(d, s, out)
    docx_path = write_docx(md, out)
    try:
        from docx2pdf import convert
        convert(str(docx_path), str(out / "HAFT_BAO_CAO_CLAUDE_80_CAU.pdf"))
    except Exception as exc:          # Word not available: keep the DOCX
        print(f"[report] PDF skipped: {exc}")
    print(f"[report] wrote {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("../claude_80_report"))
