"""Tests for public_scan.py with synthetic folders only (nothing from the real repo).

Run: python -m pytest -q tests/test_public_scan.py
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import public_scan as ps  # noqa: E402


AT = "@"  # e-mail / key literals are assembled at run time so this file itself stays clean


def _mail(local: str, domain: str = "gmail.com") -> str:
    return local + AT + domain


PEM = "-----BEGIN RSA " + "PRIVATE KEY" + "-----"


def _put(root: Path, rel: str, text: str = "x\n") -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _kinds(root: Path, **kw):
    findings, _ = ps.scan_tree(root, **kw)
    return {(f.path, f.line, f.kind) for f in findings}


def test_clean_tree_has_no_findings(tmp_path):
    _put(tmp_path, "README.md", "# demo\nContact: " + _mail("noreply", "anthropic.com") + " or " + _mail("me", "example.com") + "\n")
    _put(tmp_path, "Code/experiment/run.py", "print('hi')\n")
    assert _kinds(tmp_path) == set()
    assert ps.main([str(tmp_path)]) == 0


def test_forbidden_paths(tmp_path):
    _put(tmp_path, "HAFT-Trucking/a.cs")
    _put(tmp_path, "Code/experiment/corpus/x.py")
    _put(tmp_path, "docs/note.md")
    _put(tmp_path, "Code/graphify/docs/ok.md")  # a nested docs/ is legitimate
    _put(tmp_path, ".claude/skills/s/SKILL.md")
    _put(tmp_path, "HAFT_BaoCao_2_Case_80_Cau/report.txt")
    paths = {p for p, _, kind in _kinds(tmp_path) if kind == "forbidden-path"}
    assert {"HAFT-Trucking/", "Code/experiment/corpus/", "docs/", ".claude/",
            "HAFT_BaoCao_2_Case_80_Cau/"} <= paths
    assert "Code/graphify/docs/" not in paths


def test_empty_forbidden_dir_is_reported(tmp_path):
    (tmp_path / "docs" / "superpowers").mkdir(parents=True)
    k = _kinds(tmp_path)
    assert ("docs/", 0, "forbidden-path") in k
    assert ("docs/superpowers/", 0, "forbidden-path") not in k  # only the topmost folder is reported


def test_text_mention_of_forbidden_name(tmp_path):
    _put(tmp_path, "notes.md", "ok\nnguồn: thư mục HAFT_BaoCao_2_Case_80_Cau/ (không public)\n")
    assert ("notes.md", 2, "forbidden-name") in _kinds(tmp_path)


def test_email_and_phone(tmp_path):
    _put(tmp_path, "a.txt", "ok\nmail: " + _mail("someone.real") + "\ncall 0912 345 678 now\n+84 912345678\n")
    k = _kinds(tmp_path)
    assert ("a.txt", 2, "email") in k
    assert ("a.txt", 3, "phone") in k
    assert ("a.txt", 4, "phone") in k


def test_numbers_and_hashes_are_not_phones(tmp_path):
    _put(tmp_path, "a.json", '{"t": 0.9326, "r": 0.57517625, "ts": 1700000000000, "h": "0b8604eab12", "d": "0123456789"}\n')
    assert not [f for f in _kinds(tmp_path) if f[2] == "phone"]


def test_personal_paths_including_json_escaped(tmp_path):
    _put(tmp_path, "m.json", '{\n  "ROOT": "D:\\\\HUST\\\\2026\\\\IT5440\\\\Code_BTL\\\\experiment"\n}\n')
    _put(tmp_path, "n.md", "see C:\\Users\\someone\\code\\x\nand /home/bob/work/\n")
    k = _kinds(tmp_path)
    assert ("m.json", 2, "personal-path") in k
    assert ("n.md", 1, "personal-path") in k
    assert ("n.md", 2, "personal-path") in k


def test_secrets(tmp_path):
    _put(tmp_path, "c.py", "a = 1\nKEY = 'sk-ant-" + "A" * 24 + "'\n")
    _put(tmp_path, "d.py", "pass" + 'word = "' + "hunter2" * 2 + '"\n')
    _put(tmp_path, "e.txt", PEM + "\n")
    _put(tmp_path, ".env", "A=1\n")
    k = _kinds(tmp_path)
    assert ("c.py", 2, "secret") in k
    assert ("d.py", 1, "secret") in k
    assert ("e.txt", 1, "secret") in k
    assert (".env", 0, "secret") in k


def test_needs_decision_files(tmp_path):
    _put(tmp_path, "Code/experiment/runs/r/sufficiency/sufficiency_key.json", "{}\n")
    _put(tmp_path, "Code/experiment/examples/oss-demo/corpus/claude_bridge.py")
    _put(tmp_path, "Code/experiment/examples/oss-demo/corpus/linkcheck.py")
    _put(tmp_path, "Code/experiment/claude_bridge.py")  # the real one is not in the list
    got = {p for p, _, kind in _kinds(tmp_path) if kind == "needs-decision"}
    assert got == {"Code/experiment/runs/r/sufficiency/sufficiency_key.json",
                   "Code/experiment/examples/oss-demo/corpus/claude_bridge.py",
                   "Code/experiment/examples/oss-demo/corpus/linkcheck.py"}


def test_person_names_vs_codes(tmp_path):
    rows = [{"user": "U3", "q": "x"}, {"user": "Nguyen Van A", "q": "y"}, {"user": "U?", "q": "z"},
            {"meta": {"name": "Tran B"}}]
    _put(tmp_path, "pilot_logs/pilot.jsonl", "\n".join(json.dumps(r) for r in rows) + "\n")
    _put(tmp_path, "phieu-khao-sat.md", "Họ tên: ……\nHọ tên: Le Thi C\nTên: \n")
    k = {(p, n) for p, n, kind in _kinds(tmp_path) if kind == "person-name"}
    assert k == {("pilot_logs/pilot.jsonl", 2), ("pilot_logs/pilot.jsonl", 4), ("phieu-khao-sat.md", 2)}


def test_output_never_contains_values(tmp_path, capsys):
    secret = "sk-ant-" + "Z" * 30
    _put(tmp_path, "c.py", f"K = '{secret}'\nmail = '" + _mail("leak.person") + "'\n")
    rc = ps.main([str(tmp_path)])
    cap = capsys.readouterr()
    assert rc == 1
    assert "c.py:1:secret" in cap.out and "c.py:2:email" in cap.out
    assert secret not in cap.out + cap.err and "leak.person" not in cap.out + cap.err
    ps.main([str(tmp_path), "--json"])
    assert secret not in capsys.readouterr().out


def test_exclude_and_skip_dirs(tmp_path):
    _put(tmp_path, "keep/a.txt", _mail("x") + "\n")
    _put(tmp_path, "skip/b.txt", _mail("y") + "\n")
    _put(tmp_path, ".git/config", _mail("z") + "\n")
    got = {p for p, _, _ in _kinds(tmp_path, excludes=["skip/*"])}
    assert got == {"keep/a.txt"}


def test_docx_text_is_scanned(tmp_path):
    p = tmp_path / "f.docx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml",
                   "<w:document><w:p><w:t>hello</w:t></w:p><w:p><w:t>" + _mail("a.b") + "</w:t></w:p></w:document>")
    assert ("f.docx", 2, "email") in _kinds(tmp_path)


def test_binary_and_large_files_skipped(tmp_path):
    (tmp_path / "b.bin").write_bytes(b"\0\1x" + _mail("x").encode())
    _put(tmp_path, "big.txt", (_mail("x") + "\n") * 10)
    findings, stats = ps.scan_tree(tmp_path, max_bytes=20)
    assert findings == [] and stats["skipped_binary_or_large"] == 2


def test_does_not_write_anything(tmp_path):
    _put(tmp_path, "a.txt", _mail("x") + "\n")
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    ps.main([str(tmp_path)])
    assert sorted(str(p) for p in tmp_path.rglob("*")) == before


def test_usage_error_for_missing_dir(tmp_path):
    assert ps.main([str(tmp_path / "nope")]) == 2


def test_this_test_file_has_no_literal_key_or_email():
    findings, _ = ps.scan_tree(Path(__file__).parent, excludes=["fixtures/*"])
    mine = [f for f in findings if f.path == Path(__file__).name and f.kind in {"secret", "email"}]
    assert mine == []


def test_fixture_review_flags_unsanitised_model_text(tmp_path):
    raw = {"type": "result", "is_error": False, "result": "Here is the answer about the code"}
    _put(tmp_path, "tests/fixtures/claude_real_a.json", json.dumps(raw) + "\n")
    _put(tmp_path, "tests/fixtures/claude_real_b.json", json.dumps({"memory": "abcde", "cwd": "rel"}) + "\n")
    _put(tmp_path, "tests/fixtures/claude_real_c.json", json.dumps({"note": "y" * 120}) + "\n")
    k = {(p, kind) for p, _, kind in _kinds(tmp_path)}
    assert ("tests/fixtures/claude_real_a.json", "fixture-review") in k
    assert ("tests/fixtures/claude_real_b.json", "fixture-review") in k
    assert ("tests/fixtures/claude_real_c.json", "fixture-review") in k


def test_fixture_review_accepts_sanitised_fixture(tmp_path):
    clean = {"type": "result", "is_error": False, "result": "<REDACTED len=38>",
             "memory": "<REDACTED len=5>", "modelUsage": {"m": {"inputTokens": 3}}}
    _put(tmp_path, "tests/fixtures/claude_real_ok.json", json.dumps(clean) + "\n")
    assert not [f for f in _kinds(tmp_path) if f[2] == "fixture-review"]


def test_fixture_review_only_under_tests_fixtures(tmp_path):
    _put(tmp_path, "other/data.json", json.dumps({"result": "long model answer here"}) + "\n")
    assert not [f for f in _kinds(tmp_path) if f[2] == "fixture-review"]


def test_fixture_review_does_not_print_value(tmp_path, capsys):
    _put(tmp_path, "tests/fixtures/f.json", json.dumps({"result": "SECRETMODELTEXT answer"}) + "\n")
    assert ps.main([str(tmp_path)]) == 1
    cap = capsys.readouterr()
    assert "tests/fixtures/f.json:1:fixture-review" in cap.out
    assert "SECRETMODELTEXT" not in cap.out + cap.err


def _office(path: Path, core_xml, body: str = "<w:document/>") -> None:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", body)
        if core_xml is not None:
            z.writestr("docProps/core.xml", core_xml)


def test_docx_author_metadata_is_flagged_without_value(tmp_path, capsys):
    core = ("<cp:coreProperties><dc:creator>Jane Q Author</dc:creator>"
            "<cp:lastModifiedBy>Someone Else</cp:lastModifiedBy></cp:coreProperties>")
    _office(tmp_path / "a.docx", core)
    _office(tmp_path / "b.pptx", core)
    k = _kinds(tmp_path)
    assert ("a.docx", 0, "docx-author") in k and ("b.pptx", 0, "docx-author") in k
    ps.main([str(tmp_path)])
    cap = capsys.readouterr()
    assert "Jane" not in cap.out + cap.err and "Someone" not in cap.out + cap.err


def test_docx_author_ignores_empty_generic_or_missing_core(tmp_path):
    _office(tmp_path / "empty.docx", "<cp:coreProperties><dc:creator></dc:creator></cp:coreProperties>")
    _office(tmp_path / "gen.docx", "<cp:coreProperties><dc:creator>python-docx</dc:creator></cp:coreProperties>")
    _office(tmp_path / "none.xlsx", None)
    assert not [f for f in _kinds(tmp_path) if f[2] == "docx-author"]


def test_pdf_is_counted_and_help_says_check_by_hand(tmp_path, capsys):
    (tmp_path / "s.pdf").write_bytes(b"%PDF-1.4 " + _mail("x").encode())
    findings, stats = ps.scan_tree(tmp_path)
    assert stats["pdf_unchecked"] == 1
    ps.main([str(tmp_path)])
    assert "1 PDF to check by hand" in capsys.readouterr().err
    try:
        ps.main(["--help"])
    except SystemExit:
        pass
    assert "by hand" in capsys.readouterr().out


def test_author_scan_writes_nothing(tmp_path):
    _office(tmp_path / "a.docx", "<cp:coreProperties><dc:creator>Zed</dc:creator></cp:coreProperties>")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    ps.main([str(tmp_path)])
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


# --------------------------------------------------------------------------- vòng 4 (N3-29)

BS = chr(92)


def _win(drive: str, *parts: str, esc: bool = False) -> str:
    """A Windows path built at run time (backslashes doubled when ``esc``, as inside JSON)."""
    sep = BS * 2 if esc else BS
    return drive + sep + sep.join(parts)


def test_tracked_personal_path_files_are_still_reported(tmp_path):
    """experiment/results/manifest.json (ROOT) and experiment/graphify-out/.graphify_root stay findings."""
    _put(tmp_path, "experiment/results/manifest.json",
         '{\n  "id": "x",\n  "ROOT": "' + _win("D:", "HUST", "2026", "experiment", esc=True) + '"\n}\n')
    _put(tmp_path, "experiment/graphify-out/.graphify_root", _win("D:", "HUST", "2026", "experiment") + "\n")
    k = _kinds(tmp_path)
    assert ("experiment/results/manifest.json", 3, "personal-path") in k
    assert ("experiment/graphify-out/.graphify_root", 1, "personal-path") in k


def test_example_drive_paths_in_usage_text_are_not_personal(tmp_path):
    _put(tmp_path, "experiment/pilot_web.py", '"""python pilot_web.py --log D:/pilot/u3.jsonl"""\n')
    _put(tmp_path, "experiment/linkcheck.py", "# e.g. " + _win("C:", "ci", "runs", "repo", esc=True) + " is not a leak\n")
    _put(tmp_path, "experiment/leak.py", "# path " + _win("D:", "HUST", "x") + " and " + _win("C:", "Users", "someone", "y") + "\n")
    k = {(p, kind) for p, _, kind in _kinds(tmp_path)}
    assert ("experiment/pilot_web.py", "personal-path") not in k
    assert ("experiment/linkcheck.py", "personal-path") not in k
    assert ("experiment/leak.py", "personal-path") in k


def test_example_root_only_excuses_the_first_folder(tmp_path):
    _put(tmp_path, "a.md", "D:/pilot/u3.jsonl and also " + _win("C:", "Users", "someone", "x") + " on one line\n")
    assert ("a.md", 1, "personal-path") in _kinds(tmp_path)


SAMPLES = 'FORBIDDEN = "HAFT_BaoCao_2_Case"\nPATH = "' + _win("D:", "HUST", "x") + '"\nPHONE = "0912 345 678"\n'


def test_scanner_and_its_test_file_keep_sample_strings_by_default(tmp_path):
    _put(tmp_path, "experiment/public_scan.py", SAMPLES)
    _put(tmp_path, "experiment/tests/test_public_scan.py", SAMPLES)
    _put(tmp_path, "experiment/other.py", SAMPLES)
    k = {(p, kind) for p, _, kind in _kinds(tmp_path)}
    for name in ("experiment/public_scan.py", "experiment/tests/test_public_scan.py"):
        assert not [x for x in k if x[0] == name]
    assert {("experiment/other.py", "forbidden-name"), ("experiment/other.py", "personal-path"),
            ("experiment/other.py", "phone")} <= k


def test_scan_self_flag_and_other_kinds_still_reported_in_scanner_file(tmp_path):
    _put(tmp_path, "experiment/public_scan.py", SAMPLES + "key = 'sk-ant-" + "Q" * 24 + "'\nm = '" + _mail("real.person") + "'\n")
    k = {kind for _, _, kind in _kinds(tmp_path)}
    assert {"secret", "email"} <= k and not ({"forbidden-name", "personal-path", "phone"} & k)
    findings, _ = ps.scan_tree(tmp_path, scan_self=True)
    assert {"forbidden-name", "personal-path", "phone"} <= {f.kind for f in findings}
    assert ps.main([str(tmp_path), "--scan-self"]) == 1


def test_real_scanner_files_are_clean_of_sample_findings():
    here = Path(__file__).resolve().parents[1]
    findings, _ = ps.scan_tree(here, excludes=["corpus/*", "runs/*", "results/*", "graphify-out/*", "examples/*", ".venv/*"])
    mine = [f for f in findings if f.path in {"public_scan.py", "tests/test_public_scan.py"}]
    assert mine == []


def test_pptx_text_and_author_are_scanned(tmp_path):
    p = tmp_path / "s.pptx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("ppt/slides/slide1.xml",
                   "<p:sld><a:p><a:t>liên hệ " + _mail("someone.real") + "</a:t></a:p></p:sld>")
        z.writestr("docProps/core.xml", "<cp:coreProperties><dc:creator>Jane Q</dc:creator></cp:coreProperties>")
    k = _kinds(tmp_path)
    assert ("s.pptx", 0, "docx-author") in k and any(f[0] == "s.pptx" and f[2] == "email" for f in k)


def test_escape_after_a_one_letter_word_is_not_a_drive_path(tmp_path):
    """`"if x in a:\n"` in source code looked like a drive path `a:\n`."""
    _put(tmp_path, "t.py", 'src = "if \'--help\' in a:' + BS + 'n"\nother = "k:' + BS + 't"\n')
    assert not [f for f in _kinds(tmp_path) if f[2] == "personal-path"]
    _put(tmp_path, "real.py", "p = '" + _win("D:", "temp2", "x") + "'\nq = '" + _win("E:", "tool", "y") + "'\n")
    assert ("real.py", 2, "personal-path") in _kinds(tmp_path)


def test_lowercase_config_names_are_not_person_names(tmp_path):
    _put(tmp_path, "cfg.json", '{"name": "history", "paths": ["a/**"]}\n{"name": "Nguyen Van A"}\n')
    k = {(p, n) for p, n, kind in _kinds(tmp_path) if kind == "person-name"}
    assert k == {("cfg.json", 2)}


def test_agreed_author_and_word_default_are_not_docx_author_findings(tmp_path):
    core = ("<cp:coreProperties><dc:creator>Nhóm 5TT - IT5440</dc:creator>"
            "<cp:lastModifiedBy>Un-named</cp:lastModifiedBy></cp:coreProperties>")
    _office(tmp_path / "ok.docx", core)
    _office(tmp_path / "bad.docx", core.replace("Un-named", "Some Student 20250000X"))
    k = {p for p, _, kind in _kinds(tmp_path) if kind == "docx-author"}
    assert k == {"bad.docx"}


# --------------------------------------------------------------------------- vòng 5 (CHECK5)

def _dates(created: str, modified: str) -> str:
    return ("<cp:coreProperties><dc:creator>Nhóm 5TT - IT5440</dc:creator>"
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{modified}</dcterms:modified>'
            "</cp:coreProperties>")


def test_docx_date_anomaly_flags_template_year_and_future(tmp_path, capsys):
    _office(tmp_path / "old.docx", _dates("2013-12-23T00:00:00Z", "2026-12-15T10:00:00Z"))
    _office(tmp_path / "old_mod.pptx", _dates("2026-12-15T10:00:00Z", "2013-01-27T00:00:00Z"))
    _office(tmp_path / "future.docx", _dates("2026-12-15T10:00:00Z", "2999-01-01T00:00:00Z"))
    _office(tmp_path / "ok.docx", _dates("2026-12-14T09:00:00Z", "2026-12-15T10:00:00Z"))
    k = {p for p, n, kind in _kinds(tmp_path) if kind == "docx-date-anomaly"}
    assert k == {"old.docx", "old_mod.pptx", "future.docx"}
    assert all(n == 0 for _, n, kind in _kinds(tmp_path) if kind == "docx-date-anomaly")
    ps.main([str(tmp_path)])
    assert "2013" not in capsys.readouterr().out  # the value is not printed


def test_docx_date_anomaly_ignores_missing_core_or_dates_and_bad_dates_are_flagged(tmp_path):
    _office(tmp_path / "none.docx", None)
    _office(tmp_path / "nodate.docx", "<cp:coreProperties><dc:creator>python-docx</dc:creator></cp:coreProperties>")
    _office(tmp_path / "bad.docx", _dates("2026-13-45T00:00:00Z", "2026-12-15T10:00:00Z"))
    k = {p for p, _, kind in _kinds(tmp_path) if kind == "docx-date-anomaly"}
    assert k == {"bad.docx"}


def test_docx_date_anomaly_uses_given_today(tmp_path):
    from datetime import date
    _office(tmp_path / "a.docx", _dates("2026-12-15T10:00:00Z", "2026-12-15T10:00:00Z"))
    assert ps.docx_date_finding(tmp_path / "a.docx", "a.docx", today=date(2026, 12, 16)) is None
    assert ps.docx_date_finding(tmp_path / "a.docx", "a.docx", today=date(2026, 12, 14)) is not None


def test_decorator_after_json_escaped_newline_is_not_an_email(tmp_path):
    deco = AT + "app.exception_handler(SQLAlchemyError)"
    (tmp_path / "answers.jsonl").write_text('{"answer": "```python' + BS + "n" + deco + '"}\n', encoding="utf-8")
    (tmp_path / "doc.md").write_text(f"Liên hệ {_mail('someone')}.\n", encoding="utf-8")
    k = _kinds(tmp_path)
    assert ("answers.jsonl", 1, "email") not in k
    assert ("doc.md", 1, "email") in k


def test_playwright_scratch_folder_is_not_scanned(tmp_path):
    _put(tmp_path, ".playwright-mcp/console.log", f"{_mail('x')}\n")
    _put(tmp_path, "keep/console.log", f"{_mail('x')}\n")
    assert {p for p, _, _ in _kinds(tmp_path)} == {"keep/console.log"}
