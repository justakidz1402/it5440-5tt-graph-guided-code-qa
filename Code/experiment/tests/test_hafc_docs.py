"""Tests for the HAFC document set (docs/hafc/_build): the .docx files are print-ready, hold no
internal notes, no e-mail or phone number, leave every signing date and signature blank,
and fill_bien_ban.py fills only what the (synthetic, test-only) pilot log supports.

Run: python -m pytest -q tests/test_hafc_docs.py
"""
from __future__ import annotations

import importlib.util
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

docx = pytest.importorskip("docx")

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "docs" / "hafc" / "_build"
if not BUILD.is_dir():  # public bundle ships only blank templates, not the build scripts
    pytest.skip("docs/hafc/_build not present", allow_module_level=True)
sys.path.insert(0, str(ROOT / "experiment"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, BUILD / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


BD = _load("build_docx")
FB = _load("fill_bien_ban")

EXPECTED = ["thu-dinh-chinh-va-xac-nhan", "bien-ban-hieu-qua", "phieu-khao-sat-as-is",
            "giay-dong-y-tham-gia-pilot", "phieu-phan-cong-cham-lai",
            "ke-hoach-lich-pilot-17-18-12", "huong-dan-ky-va-gui"]
PILOT_TOKENS = ["{{pilot.n_users}}", "{{pilot.n_questions}}", "{{pilot.share_correct}}",
                "{{pilot.share_misleading}}", "{{pilot.saved_minutes_total}}", "{{pilot.median_total_s}}"]


SIGNED = ["thu-dinh-chinh-va-xac-nhan", "bien-ban-hieu-qua", "phieu-khao-sat-as-is",
          "giay-dong-y-tham-gia-pilot", "phieu-phan-cong-cham-lai", "ke-hoach-lich-pilot-17-18-12"]
TEAM = "Nhóm 5TT - IT5440"


def _text(path: Path) -> str:
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                parts.extend(p.text for p in c.paragraphs)
    for s in d.sections:
        parts.extend(p.text for p in s.footer.paragraphs)
    return "\n".join(parts)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("hafc")
    assert BD.main(["--out", str(out)]) == 0
    return out


def test_all_files_built_and_reopen(built):
    for n in EXPECTED:
        assert len(_text(built / f"{n}.docx")) > 500, n


def test_no_internal_notes_emails_phones(built):
    bad = [r"<!--", r"NHÁP", r"KHỐI NỘI BỘ", r"xoá khối", r"xóa khối này", r"[\w.+-]+@[\w-]+\.[\w.]+",
           r"(?<!\d)0\d{9,10}(?!\d)"]
    for n in EXPECTED:
        t = _text(built / f"{n}.docx")
        for pat in bad:
            assert not re.search(pat, t), (n, pat)


def test_no_filled_signing_date_and_blank_signatures(built):
    for n in ("thu-dinh-chinh-va-xac-nhan", "bien-ban-hieu-qua", "ke-hoach-lich-pilot-17-18-12"):
        t = _text(built / f"{n}.docx")
        assert t.count(BD.SIGN_DATE) == 3, n
        assert "Hà Nội, ngày …… tháng …… năm 2026" in t, n
        assert not re.search(r"Ngày ký[^\n]*\d{1,2}\s*/\s*\d{1,2}\s*/\s*2026", t), n
        for role in ("ĐẠI DIỆN KỸ THUẬT HAFC", "ĐẠI DIỆN CÔNG TY HAFC", "ĐẠI DIỆN NHÓM 5TT"):
            assert role in t, (n, role)


def test_date_convention_and_facts(built):
    t = _text(built / "thu-dinh-chinh-va-xac-nhan.docx")
    assert "bản quét của hai giấy được lập ngày 14/12/2026" in t
    assert "không phải ngày ký thực tế" in t
    assert "31/12/2026" in t
    assert "Claude Sonnet 5" in t
    assert "đây là bản HAFC đã xem khi ký" not in t
    # lower bounds from file metadata are shown as reference only, never as a signing date
    assert "Cận dưới theo metadata (tham khảo, không phải ngày ký)" in t
    assert "07/12/2026 15:24" in t and "11/12/2026 21:53" in t


def _signing_date_values(path: Path) -> list[str]:
    """Text of every signing-date cell: the part after 'Ngày ký …:' in a cell, the other cells of a row
    labelled 'Ngày ký', and the 'Ngày ký' column of a table."""
    d = docx.Document(path)
    vals: list[str] = []
    for t in d.tables:
        header = [c.text for c in t.rows[0].cells]
        col = [i for i, h in enumerate(header) if "Ngày ký" in h]
        for row in t.rows:
            texts = [c.text for c in row.cells]
            if texts[0].strip().startswith("Ngày ký"):
                vals.extend(texts[1:] if len(texts) > 1 else [texts[0].split(":", 1)[-1]])
            else:
                vals.extend(x.split(":", 1)[-1] for x in texts if "Ngày ký" in x)
            if row is not t.rows[0]:
                vals.extend(texts[i] for i in col)
    return vals


def test_signing_date_cells_blank_in_all_six_signed_files(built):
    """In all six signable files the 'Ngày ký' cells hold only dots, slashes and the printed year 2026."""
    for n in SIGNED:
        vals = _signing_date_values(built / f"{n}.docx")
        assert vals, n
        for v in vals:
            assert not re.search(r"\d", v.replace("2026", "")), (n, v)


def test_core_properties_are_team_and_current(built):
    for n in EXPECTED:
        cp = docx.Document(built / f"{n}.docx").core_properties
        assert cp.author == TEAM and cp.last_modified_by == TEAM, n
        assert cp.created.year >= 2026 and cp.modified.year >= 2026, n
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        assert cp.modified.replace(tzinfo=None) <= now + timedelta(minutes=1), n          # never a future date


def test_regeneration_row_and_corrected_rows(built):
    t = _text(built / "thu-dinh-chinh-va-xac-nhan.docx")
    assert "B8" in t and "B9" in t
    assert "Lượt sinh lại" in t and "15/12/2026" in t and "17:51–18:10" in t
    assert "trước 15/11/2026 23:56" in t and "khoảng 15–16/11" not in t
    assert "chấm thử 16/11" in t
    assert "7ffab7d" in t
    assert "C3e1" in t and "C3e2" in t
    assert "mục 4" in t.lower() and "không nêu riêng buổi đo thời gian RQ3" in t
    assert "nêu 6 người chấm điểm" in t and "tối đa 6" not in t
    assert "không có nội dung riêng về khảo sát" not in t
    assert "do nhóm xác nhận thay" not in t and "quyết hộ" not in t


def test_rq3_log_table_matches_csv_and_leaves_reasons_blank(built):
    import csv
    rows = list(csv.DictReader(BD.RQ3_CSV.open(encoding="utf-8", newline="")))
    assert len(rows) == 24
    d = docx.Document(built / "thu-dinh-chinh-va-xac-nhan.docx")
    tab = [t for t in d.tables if t.rows[0].cells[0].text == "Mã" and "Lý do chưa xong" in [c.text for c in t.rows[0].cells]]
    assert len(tab) == 1 and len(tab[0].rows) == 25
    assert "Thứ tự" not in [c.text for c in tab[0].rows[0].cells]     # user_study.csv has no order column
    not_done = 0
    for r, row in zip(rows, tab[0].rows[1:]):
        c = [x.text for x in row.cells]
        assert c[0] == r["participant"] and c[1] == r["task"] and c[3] == r["seconds"]
        if r["completed"] == "0":
            not_done += 1
            assert c[4].startswith("0")
        assert c[5] == ""                           # the reason is never filled in for anyone
        assert c[6].startswith("☐")
    assert not_done == 5


def test_rq3_wording_and_signing_order(built):
    t = _text(built / "thu-dinh-chinh-va-xac-nhan.docx")
    assert "nhóm điền từ bản ghi gốc" not in t and "không do nhóm suy đoán" not in t
    assert "không ghi thứ tự thực hiện" in t
    assert "ký cùng buổi với kế hoạch lịch pilot (tệp 6)" in t and "ký riêng sau pilot" in t
    assert "ký cùng buổi với biên bản" not in t
    g = _text(built / "huong-dan-ky-va-gui.docx")
    assert "ký trong cùng một buổi" in g and "ký riêng sau pilot" in g
    assert "cùng buổi với văn bản 1" not in g.replace("không cùng buổi với văn bản 1", "")
    b8 = [r for tb in docx.Document(built / "thu-dinh-chinh-va-xac-nhan.docx").tables for r in tb.rows
          if r.cells[0].text == "B8" and len(r.cells) == 4][0]
    for opt in ("Đồng ý trước khi dùng", "Chấp thuận sau", "Không đồng ý", "Không biết"):
        assert opt in b8.cells[3].text
    assert "tên mô hình theo khai báo của nhóm" in t


def test_pilot_plan_prep_day_and_3b(built):
    t = _text(built / "ke-hoach-lich-pilot-17-18-12.docx")
    assert "Không cần HAFC ký; nhóm tự làm" in t and "mô hình cục bộ 3B" in t
    assert t.count("Pilot dùng chế độ cục bộ") == 1


def test_regrade_sheet_has_424_rows(tmp_path):
    BD.main(["--out", str(tmp_path), "--only", "phieu-phan-cong", "--rows", "424", "--decoys", "24"])
    t = _text(tmp_path / "phieu-phan-cong-cham-lai.docx")
    assert "424" in t and "{{" not in t


def test_committed_regrade_sheet_has_no_tokens():
    """The sheet kept in docs/hafc must be the 424-row build (check_consistency --tokens prints nothing)."""
    f = ROOT / "docs" / "hafc" / "phieu-phan-cong-cham-lai.docx"
    if not f.exists():
        pytest.skip("regrade sheet not built")
    t = _text(f)
    assert "{{regrade" not in t and "424" in t


def test_old_md_sources_marked_obsolete():
    for n in ("thu-dinh-chinh.md", "bien-ban-hieu-qua-mau.md", "phieu-khao-sat-as-is.md"):
        f = ROOT / "docs" / "hafc" / n
        if f.exists():
            assert f.read_text(encoding="utf-8").startswith("> **LỖI THỜI từ 15/12/2026"), n


def test_bien_ban_has_regen_row_not_in_pilot(built):
    t = _text(built / "bien-ban-hieu-qua.docx")
    assert "Lượt sinh lại ngày 15/12/2026 (không phải pilot)" in t


def test_pilot_plan_wording(built):
    t = _text(built / "ke-hoach-lich-pilot-17-18-12.docx")
    assert "thăm dò ngắn" in t and "23/12/2026" in t and "chế độ cục bộ mặc định" in t
    assert "số tạm" not in t and "nếu HAFC đồng ý" in t
    g = _text(built / "giay-dong-y-tham-gia-pilot.docx")
    assert "chờ HAFC xác nhận" in g and "và HAFC xác nhận" not in g


def test_survey_sections_numbered_a_to_d(built):
    t = _text(built / "phieu-khao-sat-as-is.docx")
    for h in ("A. Đồng ý", "B. Số đo", "C. Câu mở", "D. Dành cho điều phối viên"):
        assert h in t, h
    assert "E. Dành cho" not in t
    assert "mục D" in _text(built / "huong-dan-ky-va-gui.docx")


def test_guide_has_token_gate(built):
    t = _text(built / "huong-dan-ky-va-gui.docx")
    assert "check_consistency.py --tokens" in t and "phải rỗng" in t


def test_measured_cells_are_tokens(built):
    t = _text(built / "bien-ban-hieu-qua.docx")
    for tok in PILOT_TOKENS:
        assert tok in t, tok
    r = _text(built / "phieu-phan-cong-cham-lai.docx")
    assert "{{regrade.n_rows}}" in r
    assert not re.search(r"seed|khóa chấm|judge_key", r, re.I)


def test_regrade_numbers_from_arguments(tmp_path):
    BD.main(["--out", str(tmp_path), "--only", "phieu-phan-cong", "--rows", "420", "--decoys", "20"])
    t = _text(tmp_path / "phieu-phan-cong-cham-lai.docx")
    assert "420" in t and "{{regrade" not in t
    assert "dòng mồi" not in t and "thầy" not in t        # the grader is not told how many rows repeat


def test_regrade_sheet_without_decoy_token(built):
    t = _text(built / "phieu-phan-cong-cham-lai.docx")
    assert "{{regrade.n_rows}}" in t and "{{regrade.n_decoys}}" not in t
    assert "kiểm chứng lại kết quả sau khi sửa lỗi gán nhãn" in t


def test_neutral_wording(built):
    t = "\n".join(_text(built / f"{n}.docx") for n in EXPECTED)
    assert "ẩn danh" not in t.replace("không phải ẩn danh", "")
    assert not re.search(r"B1f\s*>\s*B3|nhỉnh|đổi chiều|giảm\s*26", t)


# ── fill_bien_ban.py on a synthetic log (test data only; never stored in docs/hafc) ──────────
def _synthetic_log(d: Path, with_minutes=True):
    import pilot as PL
    d.mkdir(parents=True, exist_ok=True)
    log = d / "pilot.jsonl"
    rows = [("dung", "co"), ("dung", "khong"), ("sai", "khong_ro"), ("dung_mot_phan", "co")]
    for i, (corr, saved) in enumerate(rows):
        t = PL.make_turn(question="q", config="B1f", llm="local", model="m", evidence=[], retrieval_s=1.0,
                         answer_s=3.0, answer="a", user="U1" if i < 2 else "U2")
        PL.append_record(t, log)
        PL.append_record(PL.make_rating(t["turn_id"], user=t["user"], correctness=corr, saved_time=saved,
                                        saved_minutes=10 if (with_minutes and saved == "co") else None), log)
    return d


def test_fill_from_synthetic_log(built, tmp_path):
    logs = _synthetic_log(tmp_path / "logs")
    out = tmp_path / "filled.docx"
    assert FB.main([str(logs), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out)]) == 0
    t = _text(out)
    assert "{{pilot.n_questions}}" not in t and "{{pilot.n_users}}" not in t
    assert "50.0% (2/4)" in t            # share_correct: 2 of 4 rated
    assert "20.0 phút" in t              # two 'co' answers x 10 minutes
    assert "{{pilot.date_range}}" not in t


def test_fill_keeps_tokens_without_data(built, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    out = tmp_path / "f.docx"
    assert FB.main([str(empty), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out), "--allow-partial"]) == 0
    t = _text(out)
    assert "{{pilot.n_questions}}" in t and "{{pilot.share_correct}}" in t
    assert _text(built / "bien-ban-hieu-qua.docx").count("{{pilot.") == t.count("{{pilot.")


def test_fill_no_minutes_keeps_minutes_token(built, tmp_path):
    logs = _synthetic_log(tmp_path / "logs2", with_minutes=False)
    out = tmp_path / "g.docx"
    assert FB.main([str(logs), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out)]) == 1   # token left
    t = _text(out)
    assert "{{pilot.saved_minutes_total}}" in t       # never estimated
    assert "{{pilot.n_questions}}" not in t


def test_fill_does_not_modify_input(built, tmp_path):
    src = built / "bien-ban-hieu-qua.docx"
    before = src.read_bytes()
    logs = _synthetic_log(tmp_path / "logs3")
    FB.main([str(logs), "--docx", str(src), "--out", str(tmp_path / "o.docx")])
    assert src.read_bytes() == before


def test_missing_logs_dir_is_usage_error(tmp_path):
    assert FB.main([str(tmp_path / "nope")]) == 2


def _extra_log(d: Path, *, with_unset=True, with_error=True, old_day=True):
    """Complete synthetic log of two users plus the kinds of turn that must NOT reach the signed report."""
    import pilot as PL
    _synthetic_log(d)
    log = d / "pilot.jsonl"
    if with_unset:                                  # the team's own trial turns (default user)
        t = PL.make_turn(question="q", config="B3", llm="local", model="m", evidence=[], retrieval_s=1.0,
                         answer_s=3.0, answer="a", user=PL.UNSET_USER)
        PL.append_record(t, log)
        PL.append_record(PL.make_rating(t["turn_id"], user=PL.UNSET_USER, correctness="dung", saved_time="co",
                                        saved_minutes=99), log)
    if with_error:
        PL.append_record(PL.make_turn(question="q", config="B1f", llm="local", model="m", evidence=[], retrieval_s=0.1,
                                      answer_s=0.0, answer="", user="U1", error="RuntimeError (len=1, sha=00000000)"), log)
    return d


def test_unset_user_and_error_turns_not_in_signed_numbers(built, tmp_path):
    logs = _extra_log(tmp_path / "l")
    out = tmp_path / "o.docx"
    assert FB.main([str(logs), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out)]) == 0
    t = _text(out)
    assert "50.0% (2/4)" in t and "20.0 phút" in t           # unchanged by the U? turn (99 min, correct)
    recs, dropped = FB.select_records(FB.load_records(logs))
    assert dropped["unset_user"] == 1
    vals = FB.token_values(recs)
    assert vals["pilot.n_questions"] == "4" and vals["pilot.n_users"] == "2"      # no U?, the error turn not a question
    full = FB.token_values(FB.load_records(logs))
    assert full["pilot.n_questions"] == "5"                    # U? turn would have entered the count (the old bug)
    kept, dropped2 = FB.select_records(FB.load_records(logs), include_unset_user=True)
    assert dropped2["unset_user"] == 0 and FB.token_values(kept)["pilot.n_questions"] == "5"


def test_since_drops_early_turns(built, tmp_path):
    logs = _extra_log(tmp_path / "l2", with_unset=False, with_error=False)
    recs = FB.load_records(logs)
    day = sorted({r["ts"][:10] for r in recs if r.get("event") == "turn"})[0]
    kept, dropped = FB.select_records(recs, since="9999-01-01")
    assert dropped["before_since"] == 4 and not [r for r in kept if r.get("event") == "turn"]
    kept, dropped = FB.select_records(recs, since=day)
    assert dropped["before_since"] == 0
    assert FB.main([str(logs), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(tmp_path / "x.docx"),
                    "--since", "2026-13"]) == 2


def test_exit_1_while_tokens_remain_and_file_still_written(built, tmp_path):
    empty = tmp_path / "e"
    empty.mkdir()
    out = tmp_path / "p.docx"
    assert FB.main([str(empty), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out)]) == 1
    assert out.exists() and "{{pilot.n_questions}}" in _text(out)
    full = tmp_path / "full"
    _synthetic_log(full)
    out2 = tmp_path / "q.docx"
    assert FB.main([str(full), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out2)]) == 0
    assert "{{pilot." not in _text(out2)


def test_filled_report_passes_token_check(built, tmp_path):
    """The gate named in the guide: check_consistency.py --tokens on the filled file prints nothing."""
    CC = _load_cc()
    full = tmp_path / "full"
    _synthetic_log(full)
    out = tmp_path / "ok.docx"
    assert FB.main([str(full), "--docx", str(built / "bien-ban-hieu-qua.docx"), "--out", str(out)]) == 0
    assert CC.find_tokens([out], root=tmp_path) == []
    assert CC.find_tokens([built / "bien-ban-hieu-qua.docx"], root=tmp_path) != []     # the blank template still has them


def _load_cc():
    spec = importlib.util.spec_from_file_location("check_consistency_t", ROOT / "experiment" / "check_consistency.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["check_consistency_t"] = m
    spec.loader.exec_module(m)
    return m
