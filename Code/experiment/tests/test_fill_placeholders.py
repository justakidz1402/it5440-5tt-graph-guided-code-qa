"""Tests for fill_placeholders.py. Synthetic data only; nothing under runs/ is read or written."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import fill_placeholders as F  # noqa: E402

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


# ── synthetic inputs ─────────────────────────────────────────────────────────

def _analysis(a2="B3", b2="B1f"):
    return {
        "human_mean_per_config": {"B0": 1.4, "B1": 1.5625, "B1f": 1.7, "B2": 1.3, "B3": 1.6562},
        "secondary_answer_human": {
            "RQ1": {"a": "B1f", "b": "B1", "diff": 0.1375, "ci95": [0.0187, 0.3125], "p_holm": 0.0696},
            "RQ2": {"a": a2, "b": b2, "diff": -0.0688, "ci95": [-0.2188, 0.075], "p_holm": 0.2672},
        },
    }


def _regrade_report(status="final", paired=30, n_rows=30):
    return {"status": status, "n_rows": n_rows, "n_paired_all_graders": paired,
            "kappa_between_graders": {"new_rows": {"kappa": 0.85123, "n": 6},
                                      "decoy_rows": {"n": 24, "kappa": 0.9}},
            "decoy_kappa_new_vs_old": {"G1_vs_old_grader_1": {"kappa": 0.71},
                                       "G1_vs_old_grader_2": {"kappa": 0.8},
                                       "G2_vs_old_grader_1": {"kappa": 0.75},
                                       "G2_vs_old_grader_2": {"kappa": 0.7}},
            "by_config_before_after": {c: {"after_mean": 1.0 + i / 10} for i, c in enumerate(["B0", "B1", "B1f", "B2", "B3"])}}


def _write(p: Path, doc) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


def make_run(tmp_path: Path, name="2026-12-15-regen-test", analysis=True, report="final", extra=None,
             key_meta=True) -> Path:
    run = tmp_path / name
    run.mkdir()
    if analysis:
        _write(run / "analysis.json", _analysis())
    rg = run / "regrade"
    if report == "final":
        _write(rg / "regrade_report.json", _regrade_report())
    elif report == "partial":
        _write(rg / "regrade_report.json", _regrade_report("partial", paired=20))
    if key_meta:
        _write(rg / "regrade_key.json", {"meta": {"n_new": 400, "n_decoys": 24, "seed": 123}, "rows": {"r_x": {"id": "Q1"}}})
    if extra is not None:
        _write(run / "fill_inputs.json", extra)
    return run


def make_docx(path: Path, body_runs: list[list[str]], footer: str = "") -> Path:
    """A minimal .docx: each inner list = the runs of one paragraph."""
    paras = "".join(
        "<w:p>" + "".join(f"<w:r><w:t>{t}</w:t></w:r>" for t in runs) + "</w:p>" for runs in body_runs)
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W}"><w:body>{paras}</w:body></w:document>')
    ftr = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="{W}"><w:p><w:r><w:t>{footer}</w:t></w:r></w:p></w:ftr>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", doc)
        z.writestr("word/footer1.xml", ftr)
        z.writestr("word/media/keep.bin", b"\x00\x01binary")
    return path


def make_pptx(path: Path, runs: list[str]) -> Path:
    r = "".join(f"<a:r><a:t>{t}</a:t></a:r>" for t in runs)
    sl = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
          f'xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:txBody><a:p>{r}</a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("ppt/slides/slide1.xml", sl)
    return path


def doc_text(path: Path, member="word/document.xml") -> str:
    import re
    with zipfile.ZipFile(path) as z:
        xml = z.read(member).decode("utf-8")
    paras = re.findall(r"<(?:w|a):p[ >].*?</(?:w|a):p>", xml, flags=re.S)
    return "\n".join("".join(re.findall(r"<(?:w|a):t[^>]*>(.*?)</(?:w|a):t>", p)) for p in paras)


def cli(*args) -> int:
    return F.run_cli([str(a) for a in args])


# ── formatting ───────────────────────────────────────────────────────────────

def test_format_rounds_half_up_with_comma_and_unicode_minus():
    assert F.format_value(1.5625, "dec3", "vi") == "1,563"
    assert F.format_value(1.6562, "dec3", "vi") == "1,656"
    assert F.format_value(-0.0688, "dec3", "vi") == "−0,069"
    assert F.format_value(-0.0688, "dec3", "en") == "−0.069"
    assert F.format_value(-0.0004, "dec3", "vi") == "0,000"          # no "minus zero"
    assert F.format_value(0.9326, "dec4", "vi") == "0,9326"
    assert F.format_value(0.955, "pct1", "vi") == "95,5%"
    assert F.format_value(400.0, "int", "vi") == "400"
    assert F.format_value(400.5, "int", "vi") is None
    assert F.format_value(float("nan"), "dec3", "vi") is None
    assert F.format_value(True, "int", "vi") is None
    assert F.format_value("  ", "text", "vi") is None


def test_range_format_gives_min_max_or_single_value():
    assert F.format_value([0.71, 0.8, 0.75, 0.7], "range4", "vi") == "0,7000–0,8000"
    assert F.format_value([0.5, 0.5], "range4", "vi") == "0,5000"


def test_get_path_wildcard_and_list_index():
    d = {"a": {"x": {"k": 1}, "y": {"k": 3}}, "ci": [5, 6]}
    assert F.get_path(d, "a.*.k") == [1, 3]
    assert F.get_path(d, "ci.1") == 6
    assert F.get_path(d, "a.z.k") is F.MISSING


def test_schema_covers_appendix_a_keys():
    schema = json.loads(F.DEFAULT_SCHEMA.read_text(encoding="utf-8"))
    need = {"regrade.n_rows", "regrade.n_decoys", "regen.misassigned", "regen.leak_read", "regen.kappa_linear",
            "regen.kappa_decoy", "regen.judge_agree", "regen.table_note", "regen.protocol_vs_fix",
            "regen.summary_b3_b1f"}
    need |= {f"regen.score.{c}" for c in ("B0", "B1", "B1f", "B2", "B3")}
    need |= {f"regen.diff.{p}.{f}" for p in ("b3_b1f", "b1f_b1") for f in ("est", "ci_lo", "ci_hi", "p_holm")}
    assert need <= set(schema["keys"])
    assert not [k for k in schema["keys"] if k.startswith("pilot.")]      # docs/hafc/_build/fill_bien_ban.py owns them
    assert "pilot" not in schema["sources"]
    for k, spec in schema["keys"].items():
        assert sum(x in spec for x in ("group", "alternatives", "summary")) == 1, k
        if "group" in spec:
            assert spec["group"] in schema["groups"]


# ── md filling ───────────────────────────────────────────────────────────────

def test_fill_markdown_copy_keeps_missing_tokens_and_original(tmp_path):
    run = make_run(tmp_path, extra={"misassigned": 0, "leak_read": 1, "read_confirmed_by_group": True})
    md = tmp_path / "note.md"
    original = ("B3 − B1f = {{regen.diff.b3_b1f.est}} [{{regen.diff.b3_b1f.ci_lo}}; {{regen.diff.b3_b1f.ci_hi}}], "
                "p Holm {{regen.diff.b3_b1f.p_holm}}; B1f = {{regen.score.B1f}}; sai gán {{regen.misassigned}}; "
                "chờ {{regen.judge_agree}}; lạ {{regen.nope}}\n")
    md.write_text(original, encoding="utf-8")
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, md) == 0
    text = (out / "note.md").read_text(encoding="utf-8")
    assert text == ("B3 − B1f = −0,069 [−0,219; 0,075], p Holm 0,267; B1f = 1,700; sai gán 0; "
                    "chờ {{regen.judge_agree}}; lạ {{regen.nope}}\n")
    assert md.read_text(encoding="utf-8") == original                  # source untouched
    log = json.loads((out / "fill_log.json").read_text(encoding="utf-8"))
    assert "regen.judge_agree" in log["missing"] and log["unknown_tokens"] == ["regen.nope"]
    assert log["filled"]["regen.misassigned"]["source"] == "extra"
    assert str(tmp_path) not in json.dumps(log)                        # no absolute path in the log
    assert "seed" not in json.dumps(log)


def test_default_is_dry_run_and_writes_nothing(tmp_path, capsys):
    run = make_run(tmp_path)
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, md) == 0
    assert md.read_text(encoding="utf-8") == "{{regen.score.B1}}"
    assert not list(tmp_path.glob("fill_log.json"))
    assert "dry run" in capsys.readouterr().out


def test_regrade_counts_come_from_key_meta_without_printing_key(tmp_path, capsys):
    run = make_run(tmp_path)
    md = tmp_path / "n.md"
    md.write_text("{{regrade.n_rows}} / {{regrade.n_decoys}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "424 / 24"
    assert "123" not in capsys.readouterr().out and "r_x" not in json.dumps(
        json.loads((tmp_path / "o" / "fill_log.json").read_text(encoding="utf-8")))


def test_decoy_kappa_is_a_range_not_a_pick(tmp_path):
    run = make_run(tmp_path)
    md = tmp_path / "n.md"
    md.write_text("{{regen.kappa_decoy}} {{regen.kappa_linear}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "0,7000–0,8000 0,8512"


# ── docx / pptx ──────────────────────────────────────────────────────────────

def test_docx_token_split_over_runs_is_filled_and_other_parts_untouched(tmp_path):
    run = make_run(tmp_path)
    src = make_docx(tmp_path / "r.docx", [["Điểm B1f: {{reg", "en.score.", "B1f}} (80 câu)"], ["không đổi"]],
                    footer="κ {{regen.kappa_linear}}")
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, src) == 0
    dst = out / "r.docx"
    assert doc_text(dst) == "Điểm B1f: 1,700 (80 câu)\nkhông đổi"
    assert doc_text(dst, "word/footer1.xml") == "κ 0,8512"
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst) as b:
        assert a.namelist() == b.namelist()
        assert a.read("word/media/keep.bin") == b.read("word/media/keep.bin")
        assert a.read("[Content_Types].xml") == b.read("[Content_Types].xml")
    assert F.scan_tokens(dst) == {}


def test_docx_locale_en_uses_decimal_point(tmp_path):
    run = make_run(tmp_path)
    src = make_docx(tmp_path / "paper-en.docx", [["B3 − B1f = {{regen.diff.b3_b1f.est}}"]])
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, f"{src}:en") == 0
    assert doc_text(out / "paper-en.docx") == "B3 − B1f = −0.069"


def test_docx_opens_with_python_docx_after_fill(tmp_path):
    docx = pytest.importorskip("docx")
    run = make_run(tmp_path)
    d = docx.Document()
    d.add_paragraph("κ = {{regen.kappa_linear}}")
    d.save(tmp_path / "real.docx")
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, tmp_path / "real.docx") == 0
    assert [p.text for p in docx.Document(str(out / "real.docx")).paragraphs] == ["κ = 0,8512"]


def test_pptx_token_split_over_runs_is_filled(tmp_path):
    run = make_run(tmp_path)
    src = make_pptx(tmp_path / "s.pptx", ["Lượt mới: {{regen.sc", "ore.B3}}"])
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, src) == 0
    assert doc_text(out / "s.pptx", "ppt/slides/slide1.xml") == "Lượt mới: 1,656"


# ── refusals ─────────────────────────────────────────────────────────────────

def test_refuses_when_rows_are_ungraded_and_writes_nothing(tmp_path, capsys):
    run = make_run(tmp_path, report="partial")
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1f}}", encoding="utf-8")
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, md) == 2
    assert "ungraded" in capsys.readouterr().err
    assert not out.exists()


def test_refuses_when_grading_report_is_partial_even_if_regrade_is_final(tmp_path):
    run = make_run(tmp_path)
    _write(run / "grading_report.json", {"status": "partial", "coverage": {"paired": 10, "total": 400}, "kappa": 0.9})
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1f}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "out", md) == 2


def test_refuses_when_final_status_but_paired_below_total(tmp_path):
    run = make_run(tmp_path)
    _write(run / "regrade" / "regrade_report.json", _regrade_report("final", paired=29, n_rows=30))
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1f}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "out", md) == 2


def test_without_any_certificate_graded_keys_stay_tokens(tmp_path):
    run = make_run(tmp_path, report="none", extra={"misassigned": 0, "judge_agree": 0.9, "read_confirmed_by_group": True})
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1f}} {{regen.judge_agree}} {{regen.misassigned}} {{regrade.n_decoys}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "{{regen.score.B1f}} {{regen.judge_agree}} 0 24"


def test_frozen_0512_run_may_be_dry_run_but_never_written(tmp_path, capsys):
    run = make_run(tmp_path, name="2026-12-05-80q-qwen3-claude", report="none")
    _write(run / "grading_report.json", {"status": "final", "coverage": {"paired": 400, "total": 400}, "kappa": 0.9326})
    md = tmp_path / "n.md"
    md.write_text("{{regen.kappa_linear}}", encoding="utf-8")
    assert cli("--run", run, md) == 0
    assert "frozen 05/12" in capsys.readouterr().out
    assert cli("--run", run, "--out", tmp_path / "out", md) == 2
    assert cli("--run", run, "--in-place", "--yes", md) == 2
    assert md.read_text(encoding="utf-8") == "{{regen.kappa_linear}}" and not (tmp_path / "out").exists()


def test_in_place_needs_yes_and_then_works(tmp_path):
    run = make_run(tmp_path)
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, "--in-place", md) == 2
    assert md.read_text(encoding="utf-8") == "{{regen.score.B1}}"
    assert cli("--run", run, "--in-place", "--yes", "--log", tmp_path / "l.json", md) == 0
    assert md.read_text(encoding="utf-8") == "1,563"


def test_never_writes_under_a_runs_folder(tmp_path):
    run = make_run(tmp_path)
    inside = tmp_path / "runs" / "x"
    inside.mkdir(parents=True)
    md = inside / "n.md"
    md.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, "--in-place", "--yes", md) == 2
    assert md.read_text(encoding="utf-8") == "{{regen.score.B1}}"
    outside = tmp_path / "n2.md"
    outside.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, "--out", inside, outside) == 2


def test_swapped_contrast_labels_are_not_filled(tmp_path):
    run = make_run(tmp_path)
    _write(run / "analysis.json", _analysis(a2="B1f", b2="B3"))        # sign would be wrong
    _write(run / "regrade" / "regrade_report.json", {**_regrade_report(), "b3_minus_b1f": {"after": None}})
    md = tmp_path / "n.md"
    md.write_text("{{regen.diff.b3_b1f.est}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "{{regen.diff.b3_b1f.est}}"


def test_strict_fails_and_writes_nothing_when_a_token_remains(tmp_path):
    run = make_run(tmp_path)
    md = tmp_path / "n.md"
    md.write_text("{{regen.score.B1}} {{regen.judge_agree}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", "--strict", md) == 1
    assert not (tmp_path / "o").exists()


def test_misc_keys_come_from_fill_inputs_only(tmp_path):
    run = make_run(tmp_path, extra={"misc": {"flagged_pairs": "12 cờ"}})
    md = tmp_path / "n.md"
    md.write_text("{{regen.misc.flagged_pairs}} {{regen.misc.other}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "12 cờ {{regen.misc.other}}"


# ── pilot tokens are not FILL's job ──────────────────────────────────────────

def test_pilot_tokens_stay_tokens_and_are_reported(tmp_path, capsys):
    run = make_run(tmp_path)
    md = tmp_path / "b.md"
    md.write_text("{{pilot.n_users}} {{pilot.n_questions}} {{pilot.saved_minutes_total}} {{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "b.md").read_text(encoding="utf-8") == (
        "{{pilot.n_users}} {{pilot.n_questions}} {{pilot.saved_minutes_total}} 1,563")
    assert "fill_bien_ban.py" in capsys.readouterr().out
    log = json.loads((tmp_path / "o" / "fill_log.json").read_text(encoding="utf-8"))
    assert {"pilot.n_users", "pilot.n_questions", "pilot.saved_minutes_total"} <= set(log["unknown_tokens"])


def test_refuses_any_target_under_docs_hafc(tmp_path, capsys):
    run = make_run(tmp_path)
    d = tmp_path / "docs" / "hafc"
    d.mkdir(parents=True)
    md = d / "bb.md"
    md.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, md) == 2                                  # even a dry run
    assert "docs/hafc" in capsys.readouterr().err
    assert cli("--run", run, "--out", tmp_path / "out", md) == 2
    assert cli("--run", run, "--in-place", "--yes", md) == 2
    assert md.read_text(encoding="utf-8") == "{{regen.score.B1}}" and not (tmp_path / "out").exists()
    other = tmp_path / "n.md"
    other.write_text("{{regen.score.B1}}", encoding="utf-8")
    assert cli("--run", run, "--out", d, other) == 2                   # output folder counts too
    assert cli("--run", run, "--out", tmp_path / "ok", other) == 0     # a neighbour folder is fine


# ── English files never get Vietnamese text ──────────────────────────────────

VI_LETTERS = "àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ"
_NOTES = {"table_note": "Lượt sinh lại 15/12/2026: chú thích ngắn.", "protocol_vs_fix": "Đây là câu tiếng Việt.",
          "misc": {"table_note_en": "Short neutral caption.", "protocol_vs_fix_en": "English sentence.",
                   "flagged": "12 cờ", "flagged_en": "12 flags", "only_vi": "chỉ có bản Việt"}}


def _has_vi(text: str) -> bool:
    return any(ch in VI_LETTERS for ch in text.lower())


def test_en_target_takes_the_en_twin_and_has_no_vietnamese(tmp_path):
    run = make_run(tmp_path, extra=_NOTES)
    md = tmp_path / "e.md"
    md.write_text("{{regen.table_note}} | {{regen.protocol_vs_fix}} | {{regen.misc.flagged}}", encoding="utf-8")
    vi_md = tmp_path / "v.md"
    vi_md.write_text(md.read_text(encoding="utf-8"), encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", f"{md}:en", vi_md) == 0
    en = (tmp_path / "o" / "e.md").read_text(encoding="utf-8")
    assert en == "Short neutral caption. | English sentence. | 12 flags"
    assert not _has_vi(en)
    assert (tmp_path / "o" / "v.md").read_text(encoding="utf-8") == (
        "Lượt sinh lại 15/12/2026: chú thích ngắn. | Đây là câu tiếng Việt. | 12 cờ")


def test_en_target_keeps_the_token_when_the_en_twin_is_missing(tmp_path):
    run = make_run(tmp_path, extra={"table_note": "Chú thích tiếng Việt.", "protocol_vs_fix": "Câu Việt.",
                                    "misc": {"only_vi": "chỉ có bản Việt"}})
    md = tmp_path / "e.md"
    md.write_text("{{regen.table_note}} {{regen.protocol_vs_fix}} {{regen.misc.only_vi}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", f"{md}:en") == 0
    out = (tmp_path / "o" / "e.md").read_text(encoding="utf-8")
    assert out == "{{regen.table_note}} {{regen.protocol_vs_fix}} {{regen.misc.only_vi}}"
    assert not _has_vi(out)


def test_en_docx_with_text_keys_has_no_vietnamese_letters(tmp_path):
    run = make_run(tmp_path, extra=_NOTES)
    src = make_docx(tmp_path / "paper-en.docx", [["Note: {{regen.table_note}}"], ["{{regen.summary_b3_b1f}}"]])
    assert cli("--run", run, "--out", tmp_path / "o", f"{src}:en") == 0
    txt = doc_text(tmp_path / "o" / "paper-en.docx")
    assert not _has_vi(txt), txt
    assert "Short neutral caption." in txt and "not distinguishable" in txt


# ── regen.summary_b3_b1f ─────────────────────────────────────────────────────

def _summary(tmp_path, analysis=None, locale="vi", name="s"):
    run = make_run(tmp_path, name=f"2026-12-15-regen-{name}")
    if analysis is not None:
        _write(run / "analysis.json", analysis)
    md = tmp_path / f"{name}.md"
    md.write_text("B3 − B1f = {{regen.summary_b3_b1f}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / f"o{name}", f"{md}:{locale}") == 0
    return (tmp_path / f"o{name}" / md.name).read_text(encoding="utf-8")


def test_summary_when_ci_contains_zero_says_not_distinguishable(tmp_path):
    assert _summary(tmp_path, locale="vi", name="a") == (
        "B3 − B1f = −0,069 (khoảng tin cậy 95% từ −0,219 đến 0,075; p-Holm 0,267): chưa phân biệt được")
    assert _summary(tmp_path, locale="en", name="b") == (
        "B3 − B1f = −0.069 (95% CI −0.219 to 0.075; Holm p = 0.267): not distinguishable")


def test_summary_when_ci_excludes_zero_gives_numbers_and_no_direction(tmp_path):
    a = _analysis()
    a["secondary_answer_human"]["RQ2"].update(diff=0.1, ci95=[0.02, 0.18], p_holm=0.0004)
    for loc, name in (("vi", "c"), ("en", "d")):
        out = _summary(tmp_path, analysis=a, locale=loc, name=name)
        low = out.lower()
        assert "0,100" in out or "0.100" in out
        assert "< 0,001" in out or "< 0.001" in out
        assert "chưa phân biệt được" not in out and "not distinguishable" not in out
        assert "do nhóm viết" in out or "written by the team" in out
        for banned in ("tốt hơn", "better", "outperform", "cao hơn", "higher", "superior", "improve"):
            assert banned not in low
    # the sentence must not depend on the sign either
    a["secondary_answer_human"]["RQ2"].update(diff=-0.1, ci95=[-0.18, -0.02])
    out = _summary(tmp_path, analysis=a, locale="vi", name="e")
    assert "−0,100" in out and "tệ hơn" not in out and "kém" not in out


def test_summary_without_p_omits_it_and_with_swapped_labels_stays_token(tmp_path):
    a = _analysis()
    del a["secondary_answer_human"]["RQ2"]["p_holm"]
    assert "p-Holm" not in _summary(tmp_path, analysis=a, name="f")
    assert _summary(tmp_path, analysis=_analysis(a2="B1f", b2="B3"), name="g") == "B3 − B1f = {{regen.summary_b3_b1f}}"


def test_summary_needs_graded_rows(tmp_path):
    run = make_run(tmp_path, report="none")
    md = tmp_path / "n.md"
    md.write_text("{{regen.summary_b3_b1f}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "{{regen.summary_b3_b1f}}"


# ── hand-reading gate ────────────────────────────────────────────────────────

@pytest.mark.parametrize("extra", [
    {"misassigned": 0, "leak_read": 0},                                          # flag absent
    {"misassigned": 0, "leak_read": 0, "read_confirmed_by_group": False},
    {"misassigned": 0, "leak_read": 0, "read_confirmed_by_group": "true"},       # not the boolean True
])
def test_misassigned_and_leak_read_stay_tokens_without_group_confirmation(tmp_path, extra):
    run = make_run(tmp_path, extra=extra)
    md = tmp_path / "n.md"
    md.write_text("{{regen.misassigned}} / {{regen.leak_read}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "{{regen.misassigned}} / {{regen.leak_read}}"
    log = json.loads((tmp_path / "o" / "fill_log.json").read_text(encoding="utf-8"))
    assert "read_confirmed_by_group" in log["missing"]["regen.misassigned"]


def test_misassigned_and_leak_read_filled_once_group_confirmed(tmp_path):
    run = make_run(tmp_path, extra={"misassigned": 0, "leak_read": 4, "read_confirmed_by_group": True})
    md = tmp_path / "n.md"
    md.write_text("{{regen.misassigned}} / {{regen.leak_read}}", encoding="utf-8")
    assert cli("--run", run, "--out", tmp_path / "o", md) == 0
    assert (tmp_path / "o" / "n.md").read_text(encoding="utf-8") == "0 / 4"



# ── --pending (fallback copies "chờ chấm lại của người") ─────────────────────

import re as _re  # noqa: E402

PENDING_VI = "chờ chấm lại của người (chưa có số)"
_VI_LETTERS = _re.compile(r"[ăâđêôơưáàảãạéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ]", _re.I)


def _pending_inputs(tmp_path):
    run = make_run(tmp_path, report="none", extra={"frozen": False})
    bc = make_docx(tmp_path / "bc.docx", [["B3 − B1f = {{regen.summary_b3_b1f}}"], ["Ghi chú: {{regen.table_note}}"]],
                   footer="{{regen.table_note}}")
    en = make_docx(tmp_path / "en.docx", [["diff {{regen.diff.b3_b1f.est}} [{{regen.diff.b3_b1f.ci_lo}}, {{regen.diff.b3_b1f.ci_hi}}]"],
                                          ["{{regen.score.B3}} {{regen.protocol_vs_fix}}"]])
    pp = make_pptx(tmp_path / "s.pptx", ["B1f − B1 = {{regen.diff.b1f_b1.est}} (p {{regen.diff.b1f_b1.p_holm}})"])
    return run, bc, en, pp


def test_pending_leaves_no_token_in_docx_pptx_and_scan_is_empty(tmp_path):
    run, bc, en, pp = _pending_inputs(tmp_path)
    out = tmp_path / "out"
    assert cli("--pending", "--run", run, "--out", out, bc, f"{en}:en", pp) == 0
    for n in ("bc.docx", "en.docx", "s.pptx"):
        assert F.scan_tokens(out / n) == {}
    assert "{{" not in doc_text(out / "bc.docx") and "{{" not in doc_text(out / "s.pptx", "ppt/slides/slide1.xml")
    t = doc_text(out / "bc.docx")
    assert f"B3 − B1f = {PENDING_VI}" in t
    assert "số liệu lượt sinh lại 15/12/2026, chờ chấm lại của người" in t
    assert F.scan_tokens(out / "bc.docx") == {}
    assert not any(c.isdigit() for c in doc_text(out / "en.docx"))  # no figure appears


def test_pending_english_target_has_no_vietnamese_letters(tmp_path):
    run, _bc, en, _pp = _pending_inputs(tmp_path)
    out = tmp_path / "out"
    assert cli("--pending", "--run", run, "--out", out, f"{en}:en") == 0
    t = doc_text(out / "en.docx")
    assert "pending re-grading by human graders (no figure yet)" in t
    assert not _VI_LETTERS.search(t)


def test_pending_refuses_in_place_and_without_out_and_writes_nothing(tmp_path, capsys):
    run, bc, _en, _pp = _pending_inputs(tmp_path)
    before = bc.read_bytes()
    assert cli("--pending", "--run", run, "--in-place", "--yes", bc) == 2
    assert cli("--pending", "--run", run, bc) == 2
    assert bc.read_bytes() == before
    assert "REFUSED" in capsys.readouterr().err


def test_pending_refuses_frozen_run_by_name_and_by_manifest(tmp_path):
    run, bc, _en, _pp = _pending_inputs(tmp_path)
    old = tmp_path / "2026-12-05-old"
    old.mkdir()
    assert cli("--pending", "--run", old, "--out", tmp_path / "o1", bc) == 2
    (run / "manifest.json").write_text(json.dumps({"run_id": "2026-12-15-x", "frozen": True}), encoding="utf-8")
    assert cli("--pending", "--run", run, "--out", tmp_path / "o2", bc) == 2
    assert not (tmp_path / "o1").exists() and not (tmp_path / "o2").exists()


def test_pending_refuses_docs_hafc_and_runs_folder(tmp_path):
    run, bc, _en, _pp = _pending_inputs(tmp_path)
    assert cli("--pending", "--run", run, "--out", tmp_path / "docs" / "hafc" / "o", bc) == 2
    assert cli("--pending", "--run", run, "--out", tmp_path / "runs" / "o", bc) == 2


def test_pending_exits_1_and_writes_nothing_when_other_token_remains(tmp_path, capsys):
    run = make_run(tmp_path, report="none")
    d = make_docx(tmp_path / "x.docx", [["{{regen.table_note}} {{pilot.n}} {{foo.bar}}"]])
    out = tmp_path / "out"
    assert cli("--pending", "--run", run, "--out", out, d) == 1
    assert not out.exists()


def test_pending_does_not_need_graded_rows_and_log_says_pending(tmp_path):
    run, bc, _en, _pp = _pending_inputs(tmp_path)   # no regrade report at all
    out = tmp_path / "out"
    assert cli("--pending", "--run", run, "--out", out, bc) == 0
    log = json.loads((out / "fill_log.json").read_text(encoding="utf-8"))
    assert log["mode"] == "pending" and log["tokens_left"] == {}
    assert set(log["filled"]) == {"regen.summary_b3_b1f", "regen.table_note"}


def test_normal_mode_unchanged_by_pending_flag_absent(tmp_path):
    run = make_run(tmp_path)
    d = make_docx(tmp_path / "x.docx", [["{{regen.score.B3}}"]])
    out = tmp_path / "out"
    assert cli("--run", run, "--out", out, d) == 0
    assert doc_text(out / "x.docx") == "1,656" or "1," in doc_text(out / "x.docx")
    assert "chờ" not in doc_text(out / "x.docx")
