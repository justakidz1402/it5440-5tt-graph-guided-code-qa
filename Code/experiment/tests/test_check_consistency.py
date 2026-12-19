"""PK10: the consistency checker, on synthetic documents only (nothing from runs/ or HAFC)."""
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_consistency as CC  # noqa: E402

CONVENTION = "ngày 23/11 trên văn bản không phải ngày ký thực tế"

# rule id -> (text that must be flagged, text that must pass)
CASES = {
    "wording-nhinh": ("B3 nhỉnh hơn B1f.", "B3 thấp hơn B1f."),
    "wording-slightly-ahead": ("B3 is slightly ahead.", "B3 is not ahead."),
    "wording-toward-b3": ("a trend toward B3", "a trend away from B3"),
    "wording-flips": ("the order flips with the embedder", "the order is stable"),
    "wording-doi-chieu": ("thứ tự đổi chiều theo mô hình", "thứ tự giữ nguyên"),
    "wording-khai-bao-truoc": ("giả thuyết được khai báo trước", "giả thuyết khai báo sau khi chạy"),
    "wording-re-nhat": ("B3 là cấu hình rẻ nhất", "B3 tốn thêm thời gian"),
    "wording-cong-ty-haft": ("công ty HAFT cho phép", "công ty HAFC cho phép; mã HAFT-Trucking"),
    "wording-local-only": ("hệ thống chạy hoàn toàn cục bộ", "hệ thống chạy cục bộ, riêng lượt Claude gửi ra ngoài"),
    "wording-heading-26pct": ("## Giảm thời gian −26%", "Thời gian giảm −26% (độ nhạy, p 0,125)"),
    "wording-rq2-duong": ("| RQ2 | B1f−B1 | Dương |", "| RQ2 | B1f−B1 | Không đạt ý nghĩa |"),
    "wording-graphify-kem": ("Graphify kém hơn B3", "B2 kém hơn B3"),
    "wording-thu-hang-chuoi": ("Thứ hạng là B1f > B3 > B1 > B0 > B2.",
                               "Điểm B1f 1,725; B3 1,656; B1 1,563, khoảng tin cậy chồng nhau."),
    "wording-thu-hang-nguoi-cham": ("Thứ hạng theo người chấm của B1f và B3 như sau.",
                                    "Điểm theo người chấm của B1f và B3 nêu ở Bảng 6.15."),
    "wording-ung-ho-yeu": ("RQ2. Giả thuyết ban đầu mới được ủng hộ yếu.",
                           "RQ2. Giả thuyết ban đầu chưa được chấp nhận theo điều kiện bác bỏ."),
    "wording-cung-thu-hang-diem": ("Tỉ lệ nêu tên symbol vàng có cùng thứ hạng với điểm của người chấm.",
                                   "Tỉ lệ nêu tên symbol vàng dao động từ 0,832 (B2) đến 0,914 (B1f); không dùng để xếp hạng."),
    "wording-chua-co-luot-sinh-lai": ("Hiện chưa có lượt sinh lại câu trả lời.",
                                      "Lượt sinh lại đã chạy ngày 15/12/2026, chờ chấm lại của người."),
    "wording-co-dinh-truoc-khi-chay": ("Tham số được cố định trước khi chạy là α = 0,5.",
                                       "Tham số B3 không đổi kể từ manifest pilot 15/11; phép so sánh khai báo sau khi chạy."),
    "wording-phu-thuoc-nhung": ("Lợi ích nhỏ, phụ thuộc mô hình nhúng.",
                                "Chưa kiểm định tương tác với mô hình nhúng; dữ liệu chưa đủ."),
    "wording-khong-ghi-de": ("Lượt đóng băng lưu trong thư mục riêng và không ghi đè.",
                             "Lượt đóng băng không ghi đè, trừ ghi chú khai báo sau trong manifest.json."),
    "wording-chi-chay-truy-hoi-mxbai": ("mxbai-embed-large chỉ chạy ở bước truy hồi.",
                                        "mxbai-embed-large chạy cả truy hồi, trả lời và chấm mù ở lượt 28/11."),
    "wording-advantages-b3": ("B3 still shows small advantages over B1f.",
                              "B3 shows only exploratory differences from B1f."),
    "wording-dinh-chinh-manifest": ("Tệp manifest lượt 30/11 ghi nhầm qwen3, đính chính ngày 08/12.",
                                    "Manifest lượt 30/11 ghi nhầm qwen3; ghi chú đính chính nằm trong tệp, giá trị không đổi."),
    "wording-cong-ty-z": ("Dev công ty Z duyệt bộ câu.", "Dev công ty HAFC duyệt bộ câu."),
    "date-23-11-signing": ("Giấy xác nhận do HAFC ký ngày 23/11.", "Lượt chạy 23/11 dùng bộ câu cũ."),
    "date-sign-11-12": ("Phiếu phân công ký 11/12.", "Phiếu ghi tay 11/12; ngày ký thực tế chưa rõ."),
    "date-duyet-30-11": ("HAFC duyệt 30/11.", "Duyệt 30/11 (nhóm khai báo, không có văn bản HAFC)."),
    "version-claude-model-name": ("Mô hình claude-opus-5.5 sinh câu trả lời.",
                                  "Mô hình claude-opus-5.5 (nhóm khai báo, không phải ID gọi CLI)."),
    "date-xac-nhan-14-12-model": ("Nhóm xác nhận ngày 14/12 mô hình sinh câu trả lời.",
                                  "Mô hình do nhóm khai báo ngày 14/12, sau khi chạy."),
    "date-moc-09-26": ("Giấy mã nguồn lập sau 14/12 09:26.", "Giấy lập sau mốc 11/12 21:53."),
    "quy-uoc-venv-ngoai-repo": ("chạy ../.venv/Scripts/python run.py", "chạy .venv/Scripts/python run.py"),
    "quy-uoc-da-sua-loi-goi-co-lap": ("Lời gọi cô lập đã sửa.",
                                      "Lời gọi cô lập đã sửa nhưng chưa kiểm chứng bằng probe thật."),
    "quy-uoc-an-danh": ("Nhật ký pilot ẩn danh, ghi mã U1 và vai trò.",
                        "Nhật ký pilot mã hóa (U1, vai trò), không phải ẩn danh."),
    "quy-uoc-ma-p-pilot": ("Nhật ký pilot dùng mã P1 cho từng người.", "Nhật ký pilot dùng mã U1 cho từng người."),
    "num-kappa": ("κ = 0,9136 giữa hai người chấm", "κ = 0,9326 giữa hai người chấm"),
    "wording-regrade-pending-stale": ("Lượt sinh lại (điểm của người chấm lại đang chờ): B3 − B1f = +0,038.",
                                      "Lượt sinh lại (hai người chấm lại, κ 0,727): B3 − B1f = +0,038."),
    "num-human-mean": ("điểm người TB của B1f là 1,752", "điểm người TB của B1f là 1.725"),
    "num-b3-b1f-diff": ("điểm người B3 − B1f = −0,096", "điểm người B3 − B1f = −0,069"),
    "num-misassigned-count": ("có 9 dòng sai gán", "có 11 dòng sai gán"),
    "num-judge-changed-stale": ("Trên 389 dòng, 89 dòng đổi điểm judge (81 giảm, 8 tăng).",
                                "Trên 389 dòng, 86 dòng đổi điểm judge (79 giảm, 7 tăng)."),
    "num-calls-15-12-stale": ("Ngày 15/12/2026 nhóm gửi 400 + 400 lời gọi claude -p.",
                              "Ngày 15/12/2026 nhóm gửi 801 lời gọi claude -p (400 + 400 + 1 chấm lại)."),
    "wording-khong-nhac-khao-sat": ("Giấy mã nguồn không có nội dung riêng về khảo sát hay buổi đo RQ3.",
                                    "Mục 4 cho phép cán bộ HAFC tham gia khảo sát và chấm điểm, nêu 6 người chấm mù; không nêu riêng buổi đo RQ3."),
    "wording-thu-tu-rq3-suy-ra": ("Mã | Nhiệm vụ | Điều kiện | Thứ tự | Giây | Hoàn thành",
                                  "Mã | Nhiệm vụ | Điều kiện | Giây | Hoàn thành"),
    "wording-khong-khac-dung-n6": ("Sáu người dùng: điểm đúng không khác nhau (1,42 và 1,25).",
                                   "Điểm đúng 1,42 so với 1,25 (p = 0,78); n = 6 nên chưa kết luận được."),
}


# Rules limited by `applies_to` are tested on a file inside their group.
RULE_FILE = {"wording-regrade-pending-stale": "report/Paper/x.md"}


def _run(tmp_path, text, name="docs/report/x.md", **kw):
    f = tmp_path / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return CC.run_check([f], root=tmp_path, **kw)  # scan only this file, so calls can share tmp_path


def _ids(res):
    return [x.rule for x in res["findings"]]


def test_every_rule_has_a_test_case():
    cfg = CC.load_rules()
    assert {r["id"] for r in cfg["rules"]} == set(CASES)


@pytest.mark.parametrize("rule_id", sorted(CASES))
def test_rule_flags_bad_and_passes_good(tmp_path, rule_id):
    bad, good = CASES[rule_id]
    name = RULE_FILE.get(rule_id, "docs/report/x.md")
    assert rule_id in _ids(_run(tmp_path, bad + "\n", name=name))
    assert rule_id not in _ids(_run(tmp_path, good + "\n", name=name))


def test_date_convention_may_sit_on_a_neighbouring_line(tmp_path):
    txt = f"Giấy xác nhận ghi ngày 23/11.\n\n> {CONVENTION}\n"
    assert "date-23-11-signing" not in _ids(_run(tmp_path, txt))


@pytest.mark.parametrize("sep", [",", "."])
def test_numbers_accept_comma_and_dot(tmp_path, sep):
    txt = f"κ = 0{sep}9326; điểm người B1f 1{sep}725; B3 − B1f = −0{sep}069; bỏ 7 dòng: +0{sep}089\n"
    assert _run(tmp_path, txt)["findings"] == []


def test_b3_b1f_diff_uses_absolute_value_and_both_signs(tmp_path):
    assert _run(tmp_path, "B3 − B1f = +0,089\n")["findings"] == []
    assert _run(tmp_path, "B3-B1f = -0.069\n")["findings"] == []


def test_history_group_is_exempt(tmp_path):
    res = _run(tmp_path, "Hệ thống chạy hoàn toàn cục bộ, B3 nhỉnh hơn.\n",
               name="report/Presentation/BaoCaoDot9.md", use_default_ignore=False)
    assert res["findings"] == []
    res = _run(tmp_path, "Hệ thống chạy hoàn toàn cục bộ.\n", name="docs/report/y.md")
    assert "wording-local-only" in _ids(res)


def test_default_ignore_skips_frozen_evidence(tmp_path):
    (tmp_path / "experiment/runs/r1").mkdir(parents=True)
    (tmp_path / "experiment/runs/r1/notes.md").write_text("B3 nhỉnh hơn\n", encoding="utf-8")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["files"] == 0 and res["findings"] == []
    res = CC.run_check([tmp_path], root=tmp_path, use_default_ignore=False)
    assert res["files"] == 1 and "wording-nhinh" in _ids(res)


def _rules_file(tmp_path, exemptions):
    cfg = CC.load_rules()
    cfg["exemptions"] = exemptions
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    return p


def test_exemption_by_id_category_and_wildcard(tmp_path):
    text = "B3 nhỉnh hơn; ngày duyệt 30/11.\n"
    for sel, still in (("wording-nhinh", {"date-duyet-30-11"}),
                       ("category:dien-dat-vuot-bang-chung", {"date-duyet-30-11"}),
                       ("*", set())):
        rules = _rules_file(tmp_path, [{"path": "docs/report/x.md", "rules": [sel], "reason": "test"}])
        assert set(_ids(_run(tmp_path, text, rules_path=rules))) == still


def test_exemption_needs_a_reason(tmp_path):
    rules = _rules_file(tmp_path, [{"path": "docs/**", "rules": ["*"], "reason": "  "}])
    with pytest.raises(CC.ConfigError):
        CC.load_rules(rules)
    assert CC.main(["--rules", str(rules), "--root", str(tmp_path), str(tmp_path)]) == 2


def test_exemption_applies_only_to_matching_path(tmp_path):
    rules = _rules_file(tmp_path, [{"path": "docs/report/other.md", "rules": ["*"], "reason": "test"}])
    assert "wording-nhinh" in _ids(_run(tmp_path, "nhỉnh\n", rules_path=rules))


def test_inline_ignore_same_and_previous_line_and_needs_reason(tmp_path):
    same = "B3 nhỉnh hơn <!-- consistency-ignore: wording-nhinh -- trích lỗi cũ -->\n"
    assert _run(tmp_path, same)["findings"] == []
    prev = "<!-- consistency-ignore: * -- trích lỗi cũ -->\nB3 nhỉnh hơn\n"
    assert _run(tmp_path, prev)["findings"] == []
    bare = "B3 nhỉnh hơn <!-- consistency-ignore: wording-nhinh -->\n"
    ids = _ids(_run(tmp_path, bare))
    assert "ignore-without-reason" in ids and "wording-nhinh" in ids


def _make_docx(path: Path, paragraphs, table_rows=(), heading_first=False):
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

    def p(t, style=None):
        ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{ppr}<w:r><w:t>{t}</w:t></w:r></w:p>"

    body = "".join(p(t, "Heading1" if heading_first and i == 0 else None) for i, t in enumerate(paragraphs))
    for row in table_rows:
        body += "<w:tbl><w:tr>" + "".join(f"<w:tc>{p(c)}</w:tc>" for c in row) + "</w:tr></w:tbl>"
    xml = f'<?xml version="1.0" encoding="UTF-8"?><w:document {ns}><w:body>{body}</w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)


def test_docx_paragraphs_tables_and_headings(tmp_path):
    f = tmp_path / "report/Paper/draft.docx"
    f.parent.mkdir(parents=True)
    _make_docx(f, ["Giảm thời gian −26%", "B3 nhỉnh hơn B1f."], [["RQ2", "B1f−B1", "Dương"]], heading_first=True)
    res = CC.run_check([tmp_path], root=tmp_path)
    got = {(x.rule, x.line) for x in res["findings"]}
    assert ("wording-heading-26pct", 1) in got       # heading paragraph recognised
    assert ("wording-nhinh", 2) in got               # paragraph number as line
    assert ("wording-rq2-duong", 3) in got           # table row joined with ' | '
    assert all(x.path == "report/Paper/draft.docx" for x in res["findings"])


def test_non_heading_26pct_in_docx_is_not_flagged(tmp_path):
    f = tmp_path / "docs/report/a.docx"
    f.parent.mkdir(parents=True)
    _make_docx(f, ["Giảm thời gian −26%"])
    assert _run(tmp_path, "x\n")["findings"] == []


def test_corrupt_docx_is_warned_not_crashed(tmp_path):
    f = tmp_path / "docs/report/bad.docx"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"not a zip")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["findings"] == [] and any("bad.docx" in w for w in res["warnings"])


def test_pdf_without_library_is_skipped_with_warning(tmp_path, monkeypatch):
    monkeypatch.setattr(CC, "_pdf_text", lambda p: None)
    f = tmp_path / "docs/report/a.pdf"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"%PDF-1.4")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["findings"] == [] and any("no PDF library" in w for w in res["warnings"])


def test_pdf_text_is_checked_when_library_present(tmp_path, monkeypatch):
    monkeypatch.setattr(CC, "_pdf_text", lambda p: "dòng một\nB3 nhỉnh hơn\n")
    f = tmp_path / "docs/report/a.pdf"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"%PDF-1.4")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert [(x.rule, x.line) for x in res["findings"]] == [("wording-nhinh", 2)]


def test_pdf_page_title_is_a_heading_and_empty_pdf_is_warned(tmp_path, monkeypatch):
    f = tmp_path / "report/Presentation/a.pdf"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(CC, "_pdf_text", lambda p: "Tổng quan\nthời gian giảm 26%\x0cRQ3: giảm ~26% nhưng n = 6\nnội dung\n")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert [(x.rule, x.line) for x in res["findings"]] == [("wording-heading-26pct", 3)]
    monkeypatch.setattr(CC, "_pdf_text", lambda p: "\x0c \x0c")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["findings"] == [] and any("no text layer" in w for w in res["warnings"])


@pytest.mark.parametrize("name", ["claude-opus-5-5", "claude-sonnet-5", "claude-fable-5-2", "claude-haiku-5.5"])
def test_dashed_model_names_need_a_declaration_label(tmp_path, name):
    assert "version-claude-model-name" in _ids(_run(tmp_path, f"Mô hình {name} sinh câu trả lời.\n"))
    assert "version-claude-model-name" not in _ids(
        _run(tmp_path, f"Mô hình {name} (nhóm khai báo, không phải ID gọi CLI).\n", name="docs/report/y.md"))


def test_duyet_30_11_accepts_nhom_ghi_label(tmp_path):
    text = '30/11/2026 (nhóm ghi "duyệt 30/11"; chưa có nguồn riêng)\n'
    assert "date-duyet-30-11" not in _ids(_run(tmp_path, text))
    assert "date-duyet-30-11" in _ids(_run(tmp_path, "HAFC duyệt 30/11.\n", name="docs/report/z.md"))


def test_teacher_assessment_docx_is_exempt_with_default_rules(tmp_path):
    f = tmp_path / "docs/report/DanhGia_Nhom5TT_GraphGuided_CodeQA_Lan2.docx"
    f.parent.mkdir(parents=True)
    _make_docx(f, ["Giấy xác nhận ký ngày 23/11.", "B3 nhỉnh hơn B1f; chạy hoàn toàn cục bộ."])
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["files"] == 1 and res["findings"] == []
    other = tmp_path / "docs/report/KhongPhaiDanhGia.docx"
    _make_docx(other, ["B3 nhỉnh hơn B1f."])
    assert "wording-nhinh" in _ids(CC.run_check([tmp_path], root=tmp_path))


def test_requires_needs_the_context_nearby(tmp_path):
    assert "quy-uoc-an-danh" not in _ids(_run(tmp_path, "Khảo sát ẩn danh, tự nguyện.\n"))
    assert "quy-uoc-an-danh" in _ids(_run(tmp_path, "Mã S1 ghi vai trò\nrất ẩn danh.\n", name="docs/report/w.md"))
    assert "quy-uoc-ma-p-pilot" not in _ids(
        _run(tmp_path, "Pilot khác RQ3: P1–P6 là người chấm, mã P1 chỉ của RQ3.\n", name="docs/report/v.md"))


def test_cli_exit_codes_and_output(tmp_path, capsys):
    clean = tmp_path / "docs/report/clean.md"
    clean.parent.mkdir(parents=True)
    clean.write_text("Không có gì lệch.\n", encoding="utf-8")
    assert CC.main(["--root", str(tmp_path), str(clean)]) == 0
    dirty = tmp_path / "docs/report/dirty.md"
    dirty.write_text("a\nB3 nhỉnh hơn\n", encoding="utf-8")
    assert CC.main(["--root", str(tmp_path), str(dirty)]) == 1
    out = capsys.readouterr().out
    assert "docs/report/dirty.md:2:wording-nhinh" in out


def test_cli_json_and_list_rules(tmp_path, capsys):
    f = tmp_path / "docs/a.md"
    f.parent.mkdir(parents=True)
    f.write_text("B3 nhỉnh hơn\n", encoding="utf-8")
    assert CC.main(["--root", str(tmp_path), "--json", str(f)]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["findings"][0]["rule"] == "wording-nhinh" and data["findings"][0]["line"] == 1
    assert CC.main(["--list-rules"]) == 0
    assert "num-kappa" in capsys.readouterr().out


def test_checker_does_not_modify_scanned_files(tmp_path):
    f = tmp_path / "docs/report/x.md"
    f.parent.mkdir(parents=True)
    f.write_text("B3 nhỉnh hơn\n", encoding="utf-8")
    before = (f.read_bytes(), f.stat().st_mtime_ns)
    CC.run_check([tmp_path], root=tmp_path)
    assert (f.read_bytes(), f.stat().st_mtime_ns) == before


def test_bad_config_is_exit_2(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"rules": [{"id": "a", "category": "c", "explain": "e", "pattern": "x"},
                                       {"id": "a", "category": "c", "explain": "e", "pattern": "y"}]}))
    assert CC.main(["--rules", str(p), str(tmp_path)]) == 2


# --------------------------------------------------------------------------- vòng 4 (N3-21)

def test_ranking_chain_is_found_in_docx_after_xml_decoding(tmp_path):
    """The Word file stores '>' as '&gt;': the checker reads decoded text, so the chain is found."""
    f = tmp_path / "report/Paper/b.docx"
    f.parent.mkdir(parents=True)
    _make_docx(f, ["Thứ hạng theo người chấm là B1f &gt; B3 &gt; B1 &gt; B0 &gt; B2."])
    raw = zipfile.ZipFile(f).read("word/document.xml").decode("utf-8")
    assert "B1f > B3" not in raw and "B1f &gt; B3" in raw      # a raw-XML grep would find nothing
    got = {x.rule for x in CC.run_check([tmp_path], root=tmp_path)["findings"]}
    assert {"wording-thu-hang-chuoi", "wording-thu-hang-nguoi-cham"} <= got


@pytest.mark.parametrize("text", ["B1f ≥ B3 ≥ B1 ≥ B0", "B3 > B1f > B1", "B1f>B3>B1"])
def test_ranking_chain_variants(tmp_path, text):
    assert "wording-thu-hang-chuoi" in _ids(_run(tmp_path, text + "\n"))


def test_single_comparison_is_not_a_chain(tmp_path):
    assert "wording-thu-hang-chuoi" not in _ids(_run(tmp_path, "B3 > B1f ở 19 trong 80 câu (độ nhạy).\n"))


def test_khong_ghi_de_needs_frozen_context_and_accepts_exception(tmp_path):
    assert "wording-khong-ghi-de" not in _ids(_run(tmp_path, "Tệp cấu hình không ghi đè giá trị mặc định.\n"))
    assert "wording-khong-ghi-de" in _ids(_run(tmp_path, "The frozen run directory is never overwritten.\n", name="docs/report/e.md"))
    assert "wording-khong-ghi-de" not in _ids(
        _run(tmp_path, "The frozen run directory is never overwritten except for the note in manifest.json.\n", name="docs/report/f.md"))


def test_dinh_chinh_needs_manifest_nearby(tmp_path):
    assert "wording-dinh-chinh-manifest" not in _ids(_run(tmp_path, "Đã đính chính số liệu ở Bảng 6.15.\n"))
    assert "wording-dinh-chinh-manifest" in _ids(
        _run(tmp_path, "the manifest wrongly records qwen3, a mistake corrected on 2026-12-08\n", name="docs/report/g.md"))


def test_advantages_accepts_exploratory_and_negation(tmp_path):
    for ok in ("B3 shows exploratory advantages.", "B3 has no clear advantage over B1f.", "B3 không có lợi thế đo được."):
        assert "wording-advantages-b3" not in _ids(_run(tmp_path, ok + "\n", name="docs/report/h.md")), ok
    assert "wording-advantages-b3" not in _ids(_run(tmp_path, "The advantages of graph databases.\n", name="docs/report/i.md"))


def test_ung_ho_yeu_english_and_far_context(tmp_path):
    assert "wording-ung-ho-yeu" in _ids(_run(tmp_path, "The initial hypothesis is only weakly supported.\n"))
    assert "wording-ung-ho-yeu" not in _ids(_run(tmp_path, "Kết quả được ủng hộ yếu bởi người dùng.\n", name="docs/report/j.md"))


def test_an_danh_english_and_quoted_mention(tmp_path):
    assert "quy-uoc-an-danh" in _ids(_run(tmp_path, "Participant codes are in the anonymized data.\n"))
    assert "quy-uoc-an-danh" not in _ids(_run(tmp_path, "Mã S1 là mã hóa; không gọi là ẩn danh.\n", name="docs/report/k.md"))
    assert "quy-uoc-an-danh" not in _ids(_run(tmp_path, 'Mã S1: không viết "ẩn danh" trong báo cáo.\n', name="docs/report/l.md"))
    assert "quy-uoc-an-danh" not in _ids(_run(tmp_path, "The coded data are not fully anonymized.\n", name="docs/report/m.md"))


def test_superseded_group_is_exempt_from_cong_ty_z_but_not_other_rules(tmp_path):
    name = "experiment/docs/bao-cao-draft.md"
    res = _run(tmp_path, "Dev công ty Z; B3 nhỉnh hơn.\n", name=name)
    assert "wording-cong-ty-z" not in _ids(res) and "wording-nhinh" in _ids(res)
    assert "wording-cong-ty-z" in _ids(_run(tmp_path, "Dev công ty Z.\n", name="experiment/docs/other.md"))


# ---- .pptx

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _sp(text, title=False):
    ph = '<p:ph type="title"/>' if title else ""
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="s"/><p:cNvSpPr/><p:nvPr>{ph}</p:nvPr></p:nvSpPr>'
            f'<p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')


def _slide_xml(shapes):
    return f'<p:sld {NS}><p:cSld><p:spTree>{shapes}</p:spTree></p:cSld></p:sld>'


def _rels_xml(items):
    body = "".join(f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{tgt}"/>' for i, t, tgt in items)
    return f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{body}</Relationships>'


def _make_pptx(path: Path, slides, notes=None, order=None, charts=None):
    """slides: list of shape-xml strings (slide1.xml...); notes: {slide_index: text}; order: display order
    as 1-based file numbers (default 1..n); charts: {slide_index: chart xml}."""
    notes, charts = notes or {}, charts or {}
    order = order or list(range(1, len(slides) + 1))
    with zipfile.ZipFile(path, "w") as z:
        ids = "".join(f'<p:sldId id="{256 + k}" r:id="rId{k}"/>' for k in order)
        z.writestr("ppt/presentation.xml", f'<p:presentation {NS}><p:sldIdLst>{ids}</p:sldIdLst></p:presentation>')
        z.writestr("ppt/_rels/presentation.xml.rels",
                   _rels_xml([(f"rId{k}", "slide", f"slides/slide{k}.xml") for k in order]))
        for k, shapes in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{k}.xml", _slide_xml(shapes))
            rels = []
            if k in notes:
                rels.append(("rId9", "notesSlide", f"../notesSlides/notesSlide{k}.xml"))
                z.writestr(f"ppt/notesSlides/notesSlide{k}.xml",
                           f'<p:notes {NS}><p:cSld><p:spTree>{_sp(notes[k])}</p:spTree></p:cSld></p:notes>')
            if k in charts:
                rels.append(("rId8", "chart", f"../charts/chart{k}.xml"))
                z.writestr(f"ppt/charts/chart{k}.xml", charts[k])
            if rels:
                z.writestr(f"ppt/slides/_rels/slide{k}.xml.rels", _rels_xml(rels))


def test_pptx_text_titles_tables_notes_and_charts(tmp_path):
    table = ('<p:graphicFrame><a:graphic><a:graphicData><a:tbl><a:tr>'
             '<a:tc><a:txBody><a:p><a:r><a:t>RQ2</a:t></a:r></a:p></a:txBody></a:tc>'
             '<a:tc><a:txBody><a:p><a:r><a:t>Dương</a:t></a:r></a:p></a:txBody></a:tc>'
             '</a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame>')
    chart = f'<c:chartSpace {NS}><c:chart><c:title><c:tx><c:rich><a:p><a:r><a:t>Thứ hạng B1f &gt; B3 &gt; B1</a:t></a:r></a:p></c:rich></c:tx></c:title></c:chart></c:chartSpace>'
    f = tmp_path / "report/Presentation/slides.pptx"
    f.parent.mkdir(parents=True)
    _make_pptx(f, [_sp("Giảm thời gian −26%", title=True) + _sp("B3 nhỉnh hơn B1f."),
                   table, _sp("nội dung")], notes={3: "Nói là khai báo trước."}, charts={3: chart})
    lines = CC.extract_pptx(f)
    assert lines[0] == "--- slide 1 ---" and lines[1].startswith("# Giảm")
    assert "RQ2 | Dương" in lines and any(x.startswith("[notes] Nói") for x in lines)
    got = {(x.rule, x.line) for x in CC.run_check([tmp_path], root=tmp_path)["findings"]}
    rules = {r for r, _ in got}
    assert {"wording-heading-26pct", "wording-nhinh", "wording-rq2-duong",
            "wording-khai-bao-truoc", "wording-thu-hang-chuoi"} <= rules


def test_pptx_slide_order_follows_presentation_xml_and_missing_notes_ok(tmp_path):
    f = tmp_path / "docs/report/s.pptx"
    f.parent.mkdir(parents=True)
    _make_pptx(f, [_sp("một"), _sp("hai")], order=[2, 1])
    assert CC.extract_pptx(f) == ["--- slide 1 ---", "# hai", "--- slide 2 ---", "# một"]


def test_pptx_warns_about_pictures_and_reads_alt_text(tmp_path):
    pic = ('<p:pic><p:nvPicPr><p:cNvPr id="4" name="img" descr="biểu đồ thứ hạng B3 nhỉnh hơn"/></p:nvPicPr></p:pic>')
    f = tmp_path / "docs/report/p.pptx"
    f.parent.mkdir(parents=True)
    _make_pptx(f, [_sp("a"), _sp("b") + pic])
    res = CC.run_check([tmp_path], root=tmp_path)
    assert any("slide(s) 2" in w and "not scanned" in w for w in res["warnings"])
    assert "wording-nhinh" in _ids(res)


def test_corrupt_pptx_is_warned_not_crashed(tmp_path):
    f = tmp_path / "docs/report/bad.pptx"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"not a zip")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["findings"] == [] and any("bad.pptx" in w for w in res["warnings"])


def test_pptx_without_slide_list_falls_back_to_file_numbering(tmp_path):
    f = tmp_path / "docs/report/n.pptx"
    f.parent.mkdir(parents=True)
    with zipfile.ZipFile(f, "w") as z:
        for k in (10, 2):
            z.writestr(f"ppt/slides/slide{k}.xml", _slide_xml(_sp(f"s{k}")))
    assert CC.extract_pptx(f) == ["--- slide 1 ---", "# s2", "--- slide 2 ---", "# s10"]


# ---- code_scan and tokens

def test_python_files_are_scanned_only_when_listed_in_code_scan(tmp_path):
    for name in ("experiment/analysis.py", "experiment/other.py", "experiment/tests/test_x.py"):
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('"""Pre-declared statistical analysis."""\n', encoding="utf-8")
    cfg = CC.load_rules()
    assert "experiment/analysis.py" in cfg["code_scan"]
    res = CC.run_check([tmp_path], root=tmp_path)
    assert {x.path for x in res["findings"]} == {"experiment/analysis.py"}
    assert _ids(res) == ["wording-khai-bao-truoc"]


def test_tokens_lists_placeholders_and_exit_code(tmp_path, capsys):
    f = tmp_path / "docs/report/t.md"
    f.parent.mkdir(parents=True)
    f.write_text("κ giữa hai người: {{regen.kappa_linear}}.\nCòn {chờ lượt mới} và {regenerated run: B3}.\nxong\n", encoding="utf-8")
    toks = CC.find_tokens([f], root=tmp_path)
    assert [(l, t) for _, l, t in toks] == [(1, "{{regen.kappa_linear}}"), (2, "{chờ lượt mới}"),
                                            (2, "{regenerated run: B3}")]
    assert CC.main(["--root", str(tmp_path), "--tokens", str(f)]) == 1
    assert "docs/report/t.md:1:token: {{regen.kappa_linear}}" in capsys.readouterr().out
    g = tmp_path / "docs/report/clean.md"
    g.write_text("không còn ô chờ\n", encoding="utf-8")
    assert CC.main(["--root", str(tmp_path), "--tokens", str(g)]) == 0


def test_tokens_are_not_deviations(tmp_path):
    assert _run(tmp_path, "κ = {{regen.kappa_linear}}; B1f {{regen.score.B1f}}\n")["findings"] == []


def test_default_paths_include_skill_folder_and_root_readme(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / ".claude/skills/s").mkdir(parents=True)
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    got = {p.relative_to(tmp_path).as_posix() for p in CC.default_paths(tmp_path)}
    assert got == {"docs", ".claude/skills", "README.md"}


def test_pptx_background_and_logo_pictures_are_not_warned_but_chart_sized_ones_are(tmp_path):
    def pic(cx, cy, alt):
        return (f'<p:pic><p:nvPicPr><p:cNvPr id="4" name="i" descr="{alt}"/></p:nvPicPr>'
                f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm></p:spPr></p:pic>')
    f = tmp_path / "docs/report/q.pptx"
    f.parent.mkdir(parents=True)
    _make_pptx(f, [_sp("a") + pic(9144000, 5143500, "content_bg.png") + pic(400000, 200000, "logo.png"),
                   _sp("b") + pic(5000000, 3000000, "chart")])
    warnings: list[str] = []
    # the helper writes no slide size, so rewrite presentation.xml with one (as PowerPoint does)
    g = tmp_path / "docs/report/q2.pptx"
    with zipfile.ZipFile(f) as zin, zipfile.ZipFile(g, "w") as zout:
        for item in zin.namelist():
            data = zin.read(item)
            if item == "ppt/presentation.xml":
                data = data.replace(b"</p:presentation>", b'<p:sldSz cx="9144000" cy="5143500"/></p:presentation>')
            zout.writestr(item, data)
    lines = CC.extract_pptx(g, warnings)
    assert len(warnings) == 1 and "slide(s) 2" in warnings[0] and "1," not in warnings[0].split("slide(s)")[1]
    assert "[alt] chart" in lines and not any("content_bg" in x or "logo.png" in x for x in lines)


# --------------------------------------------------------------------------- vòng 5 (CHECK5)

def test_new_wording_rules_english_variants_and_unless_clauses(tmp_path):
    flagged = ["The team states the parameters were fixed before the first run.",
               "RQ2 shows the call graph adds a small, embedding-dependent benefit.",
               "Answers will be regenerated once the probe passes."]
    for t in flagged:
        assert _ids(_run(tmp_path, t + "\n")), t
    ok = ["The parameters are unchanged since the 15 November pilot manifest.",
          "The benefit is embedding-dependent only in the sense that the interaction was not tested.",
          "The 400 answers were regenerated on 2026-12-15.",
          "Hai mô hình nhúng để xem kết luận có phụ thuộc mô hình nhúng hay không."]
    for t in ok:
        assert _ids(_run(tmp_path, t + "\n")) == [], t


def test_every_exemption_has_a_reason_and_names_existing_rules():
    cfg = CC.load_rules()
    ids = {r["id"] for r in cfg["rules"]}
    cats = {r["category"] for r in cfg["rules"]}
    assert cfg["exemptions"]
    for e in cfg["exemptions"]:
        assert e["reason"].strip(), e["path"]
        for sel in e["rules"]:
            assert sel == "*" or sel in ids or (sel.startswith("category:") and sel[9:] in cats), (e["path"], sel)


def test_historical_documents_are_exempt_with_reasons_only_for_their_rules(tmp_path):
    for name, text, rule in (
            ("experiment/docs/human-protocols.md", "Dev công ty Z.", "wording-cong-ty-z"),
            ("experiment/docs/ke-hoach-dat-A-2026-12-07.md", "Chạy hoàn toàn cục bộ.", "wording-local-only"),
            ("experiment/docs/final-conclusions-2026-12-05.md", "thứ tự đổi chiều", "wording-doi-chieu"),
            ("experiment/docs/bao-cao-draft.md", "thứ tự đổi chiều", "wording-doi-chieu"),
            ("experiment/docs/tien-do-2026-11-16.md", "Chạy hoàn toàn cục bộ.", "wording-local-only")):
        assert rule not in _ids(_run(tmp_path, text + "\n", name=name)), name
        assert rule in _ids(_run(tmp_path, text + "\n", name="docs/report/x.md")), name
    # the exemption is per rule: another rule still fires in a historical document
    res = _run(tmp_path, "B3 nhỉnh hơn.\n", name="experiment/docs/bao-cao-draft.md")
    assert "wording-nhinh" in _ids(res)


PDF_EXEMPT = "report/Presentation/BaoCaoBaoVeCuoiKy.pdf"


def _fake_pdf_check(tmp_path, monkeypatch, errata):
    monkeypatch.setattr(CC, "_pdf_text", lambda path: "khai báo trước khi chạy3\n")
    if errata is not None:
        (tmp_path / "experiment").mkdir(exist_ok=True)
        (tmp_path / "experiment/ERRATA.md").write_text(errata, encoding="utf-8")
    f = tmp_path / PDF_EXEMPT
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"%PDF-1.4")
    return CC.run_check([f], root=tmp_path)


def test_superseded_pdf_exemption_needs_errata_e7(tmp_path, monkeypatch):
    cfg = CC.load_rules()
    ex = [e for e in cfg["exemptions"] if e["path"] == PDF_EXEMPT]
    assert len(ex) == 1 and ex[0]["requires_file_text"] == {"file": "experiment/ERRATA.md", "contains": "E7"}
    # no ERRATA, or one without E7: the PDF is still checked
    assert "wording-khai-bao-truoc" in _ids(_fake_pdf_check(tmp_path, monkeypatch, None))
    assert "wording-khai-bao-truoc" in _ids(_fake_pdf_check(tmp_path, monkeypatch, "## E1\n## E6\n"))
    # once ERRATA records E7 the exemption applies
    assert _fake_pdf_check(tmp_path, monkeypatch, "## E7 slide thay thế\n")["findings"] == []


def test_bad_requires_file_text_is_a_config_error(tmp_path):
    rules = _rules_file(tmp_path, [{"path": "docs/**", "rules": ["*"], "reason": "x", "requires_file_text": {"file": "a"}}])
    with pytest.raises(CC.ConfigError):
        CC.load_rules(rules)


@pytest.mark.parametrize("bad", [
    "The letter lets up to six HAFC staff act as graders.",
    "Section 4 says nothing about the RQ3 user study.",
    "Mục 4 cho phép tối đa 6 người chấm.",
    "Giấy không có dòng nào về khảo sát.",
    "Cột lý do (nhóm điền từ bản ghi gốc).",
    "Correctness showed no detectable change (1.42 vs. 1.25).",
    "with no detectable change in answer correctness.",
])
def test_round6_wording_variants_are_flagged(tmp_path, bad):
    assert _ids(_run(tmp_path, bad + "\n")), bad


def test_stale_judge_numbers_allowed_with_before_label_and_other_counts(tmp_path):
    assert _ids(_run(tmp_path, "86 dòng đổi (trước khi sửa 3 điểm judge: 89/81/8).\n")) == []
    assert "num-judge-changed-stale" in _ids(_run(tmp_path, "Tổng 99/400 dòng đổi điểm.\n"))
    assert "num-judge-changed-stale" in _ids(_run(tmp_path, "Chênh B1f 1,325 và +0,225.\n"))
    assert _ids(_run(tmp_path, "Chạy 400 + 400 dòng ngày 05/12.\n")) == []  # not the 15/12 run


def test_unfrozen_run_readme_and_fill_inputs_are_scanned_but_frozen_ones_are_not(tmp_path):
    for name, frozen in (("r-open", False), ("r-closed", True)):
        d = tmp_path / "experiment/runs" / name
        d.mkdir(parents=True)
        (d / "manifest.json").write_text(json.dumps({"frozen": frozen}), encoding="utf-8")
        (d / "README.md").write_text("Ngày 15/12/2026: 400 + 400 lời gọi.\n", encoding="utf-8")
        (d / "fill_inputs.json").write_text('{"note": "89 dòng đổi"}\n', encoding="utf-8")
        (d / "answers.jsonl").write_text("89 dòng đổi\n", encoding="utf-8")
    res = CC.run_check([tmp_path], root=tmp_path)
    assert res["files"] == 2
    assert {(f.path, f.rule) for f in res["findings"]} == {
        ("experiment/runs/r-open/README.md", "num-calls-15-12-stale"),
        ("experiment/runs/r-open/fill_inputs.json", "num-judge-changed-stale")}


def test_run_without_manifest_or_with_broken_manifest_stays_ignored(tmp_path):
    d = tmp_path / "experiment/runs/r1"
    d.mkdir(parents=True)
    (d / "README.md").write_text("89 dòng đổi\n", encoding="utf-8")
    assert CC.run_check([tmp_path], root=tmp_path)["files"] == 0
    (d / "manifest.json").write_text("{not json", encoding="utf-8")
    assert CC.run_check([tmp_path], root=tmp_path)["files"] == 0


def test_other_json_files_are_never_scanned(tmp_path):
    (tmp_path / "docs/report").mkdir(parents=True)
    (tmp_path / "docs/report/data.json").write_text('{"x": "89 dòng đổi"}', encoding="utf-8")
    assert CC.run_check([tmp_path], root=tmp_path)["files"] == 0
