"""Tests for sufficiency.py (evidence-sufficiency review sheets, P0-4g)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config as C  # noqa: E402
import sufficiency as S  # noqa: E402
import units as U  # noqa: E402

TYPES = ("locate", "behavior", "trace", "impact")


# ── gold point splitting ─────────────────────────────────────────────────────

def test_split_points_keeps_dotted_names_and_parentheses_whole():
    ans = "core/security.py hash_token: hmac.new(pepper, raw, sha256).hexdigest()."
    assert S.split_points(ans) == [ans]
    assert S.split_points("A runs first (see x. y; z). Then B; finally C.") == [
        "A runs first (see x. y; z).", "Then B", "finally C."]
    assert S.split_points("Uses e.g. a cache. Done.") == ["Uses e.g. a cache.", "Done."]


def test_split_points_splits_chain_hops_only_for_trace():
    ans = "router.login -> _login_with_rate_limit (IP -> block) -> AuthService.login."
    assert S.split_points(ans) == [ans]
    assert S.split_points(ans, chain=True) == [
        "router.login", "→ _login_with_rate_limit (IP -> block)", "→ AuthService.login."]


def test_format_points_numbers_from_one():
    assert S.format_points(["a", "b"]) == "1. a\n2. b"


# ── sample design ────────────────────────────────────────────────────────────

def _questions(n_per_type=3):
    qs = []
    for t in TYPES:
        for i in range(1, n_per_type + 1):
            qid = f"{t[0].upper()}{i:02d}"
            ans = "A -> B -> C." if t == "trace" else f"{qid} does x; it then does y."
            qs.append({"id": qid, "type": t, "question": f"Question {qid}?", "answer": ans,
                       "gold_symbols": []})
    return qs


def test_sample_is_stratified_and_seeded():
    qs = _questions(10)
    a, b = S.sample_questions(qs, per_type=6), S.sample_questions(qs, per_type=6)
    assert a == b and len(a) == 24 and len(set(a)) == 24
    types = {q["id"]: q["type"] for q in qs}
    assert all(sum(types[x] == t for x in a) == 6 for t in TYPES)
    assert S.sample_questions(qs, per_type=6, seed=7) != a


def test_overlap_is_twenty_percent_of_questions_spread_over_types():
    qs = _questions(10)
    by_id = {q["id"]: q for q in qs}
    sample = S.sample_questions(qs, per_type=6)
    ov = S.overlap_questions(sample, by_id)
    assert len(ov) == 5 and set(ov) <= set(sample)
    assert len({by_id[q]["type"] for q in ov}) == 4


def test_mcnemar_exact_values():
    assert S.mcnemar_exact(0, 0) == 1.0
    assert S.mcnemar_exact(1, 1) == 1.0
    assert S.mcnemar_exact(0, 6) == pytest.approx(2 / 64)
    assert S.mcnemar_exact(2, 8) == pytest.approx(2 * (1 + 10 + 45) / 1024)


def test_rule_label():
    assert S.rule_label([2, 2]) == "đủ"
    assert S.rule_label([0, 0]) == "thiếu"
    assert S.rule_label([2, 0]) == "một phần"
    assert S.rule_label([1]) == "một phần"


# ── sheet + score on a fake run ──────────────────────────────────────────────

@pytest.fixture
def suff_run(tmp_path):
    """Two questions per type, B1f/B3 retrieval rows packing one real symbol unit."""
    if not C.CORPUS_DIR.exists():
        pytest.skip("HAFC corpus not present (proprietary, not shipped)")
    uid = U.symbol_units()[0].uid
    qs = _questions(2)
    (tmp_path / "questions.json").write_text(json.dumps({"questions": qs}), encoding="utf-8")
    rows = []
    for q in qs:
        for cfg in ("B1", "B1f", "B3"):
            rows.append({"id": q["id"], "type": q["type"], "config": cfg, "packed": [uid],
                         "sym_recall": 1.0 if cfg == "B3" or q["type"] == "locate" else 0.5})
    (tmp_path / "retrieval.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    S.cmd_sheet(tmp_path, per_type=2)
    return tmp_path


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def _write(path, columns, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def _fill(run, n, fn):
    """Copy reviewer_n.csv to reviewer_n_result.csv, filling each row with fn(key_row, row)."""
    out = run / "sufficiency"
    key = json.loads((out / S.KEY_NAME).read_text(encoding="utf-8"))["rows"]
    cols, rows = _read(out / f"reviewer_{n}.csv")
    for r in rows:
        r.update(fn(key[r["row"]], r))
    _write(out / f"reviewer_{n}_result.csv", cols, rows)


def test_sheet_is_blind_and_covers_sample(suff_run):
    out = suff_run / "sufficiency"
    key = json.loads((out / S.KEY_NAME).read_text(encoding="utf-8"))
    assert len(key["rows"]) == 16 and key["meta"]["configs"] == ["B1f", "B3"]
    assert {(v["id"], v["config"]) for v in key["rows"].values()} == {
        (q, c) for q in key["meta"]["questions"] for c in ("B1f", "B3")}
    cols, rows1 = _read(out / "reviewer_1.csv")
    assert cols == S.COLUMNS and "config" not in cols
    assert {r["row"] for r in rows1} == set(key["rows"])
    assert all(r["point_scores"] == r["label"] == "" for r in rows1)
    assert all(r["context"].startswith("# ") for r in rows1)
    trace = next(r for r in rows1 if r["question_id"].startswith("T"))
    assert trace["n_points"] == "3" and trace["gold_points"].startswith("1. A\n2. → B")
    _, rows2 = _read(out / "reviewer_2.csv")
    assert len(rows2) == 4 and {key["rows"][r["row"]]["id"] for r in rows2} == set(key["meta"]["overlap_questions"])
    assert (out / "reviewer_1_contexts.md").exists()
    with pytest.raises(ValueError, match="already has"):
        S.cmd_sheet(suff_run, per_type=2)


def test_sheet_requires_primary_pair(tmp_path, suff_run):
    with pytest.raises(ValueError, match="primary"):
        S.cmd_sheet(suff_run / "nowhere", configs=("B1", "B3"))


def test_score_computes_paired_difference_recall_agreement_and_kappa(suff_run):
    def grade(k, r):
        s = "2" if k["config"] == "B3" else "0"
        return {"point_scores": ",".join([s] * k["n_points"]), "label": ""}
    _fill(suff_run, 1, grade)
    _fill(suff_run, 2, grade)
    rep = S.cmd_score(suff_run)
    assert rep["status"] == "final" and rep["n_graded"] == 16
    assert rep["per_config"]["B3"]["prop_sufficient"] == 1.0
    assert rep["per_config"]["B1f"]["prop_sufficient"] == 0.0
    p = rep["paired"]["B3-B1f"]
    assert p["primary"] and p["diff_prop_sufficient"] == 1.0
    assert p["discordant"] == {"B3_only_sufficient": 8, "B1f_only_sufficient": 0}
    assert p["mcnemar_exact_p"] == pytest.approx(2 / 256, abs=1e-4)
    vr = rep["vs_sym_recall"]
    # locate B1f rows have sym_recall=1 but were judged insufficient
    assert vr["recall1_not_sufficient"] == 2 and vr["recall_lt1_but_sufficient"] == 0
    assert rep["agreement_overlap"]["n_rows"] == 4
    assert rep["agreement_overlap"]["label_kappa_linear"] == 1.0
    assert (suff_run / "sufficiency" / S.REPORT_NAME).exists()


def test_score_partial_and_label_override(suff_run):
    def grade(k, r):
        if k["config"] != "B3":
            return {}
        return {"point_scores": " ".join(["2"] * k["n_points"]), "label": "một phần", "note": "ctx contradicts"}
    _fill(suff_run, 1, grade)
    rep = S.cmd_score(suff_run)
    assert rep["status"] == "partial" and rep["n_graded"] == 8
    assert len(rep["label_overrides"]) == 8
    assert rep["per_config"]["B3"]["labels"]["một phần"] == 8
    assert rep["agreement_overlap"] is None


@pytest.mark.parametrize("update, error", [
    ({"point_scores": "2"}, "expected"),
    ({"point_scores": "2,3"}, "0/1/2"),
    ({"point_scores": "", "label": "đủ"}, "without point_scores"),
    ({"label": "ok"}, "label must be"),
    ({"row": "s_unknown"}, "unknown row"),
    ({"question_id": "ZZZ"}, "question_id"),
])
def test_score_rejects_bad_rows(suff_run, update, error):
    def grade(k, r):
        return {"point_scores": ",".join(["1"] * k["n_points"]), "label": "một phần"}
    _fill(suff_run, 1, grade)
    path = suff_run / "sufficiency" / "reviewer_1_result.csv"
    cols, rows = _read(path)
    rows[0].update(update)
    _write(path, cols, rows)
    with pytest.raises(ValueError, match=error):
        S.cmd_score(suff_run)
