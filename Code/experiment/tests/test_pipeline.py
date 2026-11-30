"""Tests for the evaluation pipeline (run: ../.venv/Scripts/python -m pytest -q tests)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config as C  # noqa: E402
import goldtools  # noqa: E402
import metrics as M  # noqa: E402
import units as U  # noqa: E402


def _unit(file="a.py", start=1, end=10, text="x\n" * 10, kind="chunk", uid=None):
    return U.Unit(uid=uid or f"{file}#{start}", file=file, start=start, end=end, text=text, kind=kind)


# ── units ────────────────────────────────────────────────────────────────────

def test_symbol_keys_are_unique_and_point_into_corpus():
    keys = U.symbol_keys()
    assert len(keys) == len(U.symbol_units()), "every symbol key must be unique"
    for u in U.symbol_units()[:200]:
        assert (C.CORPUS_DIR / u.file).exists()
        assert 1 <= u.start <= u.end
        assert u.end - u.start < C.UNIT_MAX_LINES


def test_python_span_is_exact_for_known_function():
    u = U.symbol_keys()["src/gps_density/eupfin/windows.py::build_daily_windows"][0]
    assert u.text.lstrip().startswith("def build_daily_windows")
    assert "return tuple(windows)" in u.text


def test_nested_def_inside_if_block_is_qualified():
    assert "src/gps_density/auth/router.py::create_auth_router.activate_account" in U.symbol_keys()


def test_chunks_cover_whole_files_without_gaps():
    by_file = {}
    for c in U.chunk_units():
        by_file.setdefault(c.file, []).append(c)
    for f, cs in list(by_file.items())[:30]:
        cs.sort(key=lambda c: c.start)
        assert cs[0].start == 1
        for a, b in zip(cs, cs[1:]):
            assert b.start <= a.end + 1, f"gap in {f}"
        assert cs[-1].end == len(U.file_lines(f))


def test_corpus_excludes_tests_and_graph_output():
    for p in U.iter_source_files():
        rel = p.relative_to(C.CORPUS_DIR).as_posix()
        assert "graphify-out" not in rel
        assert "/tests/" not in rel and ".test." not in rel


# ── packing ──────────────────────────────────────────────────────────────────

def test_pack_respects_budget_and_rank_order():
    units = [_unit(start=i * 100 + 1, end=i * 100 + 10, text="y" * 400) for i in range(10)]
    packed = U.pack(units, budget=350)
    total = sum(U.estimate_tokens(u.render()) + 2 for u in packed)
    assert total <= 350
    assert packed == units[: len(packed)]


def test_pack_skips_fully_duplicated_lines():
    a = _unit(start=1, end=40)
    b = _unit(start=5, end=20, uid="dup")
    assert U.pack([a, b], budget=10_000) == [a]


def test_pack_skips_oversized_unit_but_keeps_later_small_one():
    big = _unit(start=1, end=10, text="z" * 10_000)
    small = _unit(start=20, end=21, text="ok")
    assert U.pack([big, small], budget=100) == [small]


# ── metrics ──────────────────────────────────────────────────────────────────

def test_evidence_metrics_perfect_and_empty():
    gold = ["src/gps_density/eupfin/windows.py::build_daily_windows"]
    u = U.symbol_keys()[gold[0]][0]
    perfect = M.evidence_metrics([u], [u], gold)
    assert perfect["sym_recall"] == 1.0 and perfect["hit@1"] == 1.0 and perfect["mrr"] == 1.0
    assert perfect["ctx_precision"] == 1.0
    empty = M.evidence_metrics([], [], gold)
    assert empty["sym_recall"] == 0.0 and empty["mrr"] == 0.0 and empty["ctx_precision"] == 0.0


def test_chunk_covers_symbol_by_first_line():
    gold = ["src/gps_density/eupfin/windows.py::build_daily_windows"]
    g = U.symbol_keys()[gold[0]][0]
    inside = _unit(file=g.file, start=g.start - 2, end=g.start + 1)
    outside = _unit(file=g.file, start=g.start + 1, end=g.end)
    assert M.evidence_metrics([inside], [inside], gold)["sym_recall"] == 1.0
    assert M.evidence_metrics([outside], [outside], gold)["sym_recall"] == 0.0


def test_mrr_uses_first_relevant_rank():
    gold = ["src/gps_density/eupfin/windows.py::build_daily_windows"]
    g = U.symbol_keys()[gold[0]][0]
    noise = _unit(file="other.py", start=1, end=5)
    m = M.evidence_metrics([noise, noise, g], [g], gold)
    assert m["mrr"] == pytest.approx(1 / 3)
    assert m["hit@1"] == 0.0 and m["hit@3"] == 1.0


def test_answer_mentions_counts_bare_names():
    gold = ["src/a.py::Foo.bar_baz", "src/b.py::qux"]
    assert M.answer_mentions("It calls `bar_baz()` then Qux.", gold) == 1.0
    assert M.answer_mentions("Not found in context", gold) == 0.0


def test_kappa_values():
    assert M.cohen_kappa([0, 1, 2, 2], [0, 1, 2, 2]) == pytest.approx(1.0)
    assert M.cohen_kappa([0, 2, 0, 2], [2, 0, 2, 0]) < 0


def test_wilcoxon_identical_is_one():
    assert M.wilcoxon([1, 0, 1], [1, 0, 1]) == 1.0


def test_bootstrap_ci_brackets_mean():
    lo, hi = M.bootstrap_ci([0, 1, 1, 0, 1, 1, 1, 0])
    assert lo <= 5 / 8 <= hi


# ── dataset ──────────────────────────────────────────────────────────────────

def test_dataset_is_valid_json_with_resolvable_gold():
    data = json.loads(C.QUESTIONS_PATH.read_text(encoding="utf-8"))
    assert data["questions"]
    assert goldtools.check() == []


def test_dataset_balanced_over_types():
    from collections import Counter
    qs = json.loads(C.QUESTIONS_PATH.read_text(encoding="utf-8"))["questions"]
    counts = Counter(q["type"] for q in qs)
    assert set(counts) == {"locate", "behavior", "trace", "impact"}
    assert max(counts.values()) - min(counts.values()) <= 2


# ── retrievers (offline parts) ──────────────────────────────────────────────

def test_code_tokens_split_identifiers():
    import retrievers as R
    toks = R.code_tokens("build_daily_windows LoginRateLimiter")
    for t in ("build", "daily", "windows", "login", "rate", "limiter", "build_daily_windows"):
        assert t in toks


def test_bm25_finds_named_function():
    import retrievers as R
    ranked = R.b0_bm25("build_daily_windows")
    assert any(u.file.endswith("eupfin/windows.py") for u in ranked[:3])


def test_b2_graphify_finds_named_symbol():
    import retrievers as R
    ranked = R.b2_graphify("where is build_daily_windows defined")
    assert ranked and any(u.key.endswith("::build_daily_windows") for u in ranked[:5])


# ── runner outputs ───────────────────────────────────────────────────────────

def test_generation_records_fixed_options_and_rejects_empty_answer(monkeypatch):
    import run

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": "  ", "eval_count": 2}

    def post(url, *, json, timeout):
        assert url == "http://127.0.0.1:11434/api/generate"
        assert json["options"] == {"temperature": 0.0, "seed": 42, "num_ctx": 8192,
                                   "num_predict": 400}
        return Response()

    monkeypatch.setattr(C, "OLLAMA_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(run.requests, "post", post)
    with pytest.raises(ValueError, match="empty answer"):
        run.generate("Example prompt")


@pytest.fixture
def blind_run(tmp_path, monkeypatch):
    import run
    for name, fname in {
        "ANSWERS": "answers.jsonl", "SHEET": "legacy.csv",
        "SHEET_KEY": "key.json", "GRADING_REPORT": "report.json",
        "GRADER_1": "grader_1.csv", "GRADER_2": "grader_2.csv",
    }.items():
        monkeypatch.setattr(run, name, tmp_path / fname, raising=False)
    monkeypatch.setattr(run, "load_questions", lambda: [
        {"id": q, "question": "Example question?", "answer": "Example reference"}
        for q in ("X01", "X02")
    ])
    run._write_jsonl(run.ANSWERS, [
        {"id": q, "config": c, "answer": "Example answer"}
        for q in ("X01", "X02") for c in run.R.CONFIGS
    ])
    return run


def edit_sheet(path, mutate):
    import csv
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns, rows = reader.fieldnames, list(reader)
    mutate(rows)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_grading_sheet_is_blind(blind_run):
    run = blind_run
    run.cmd_sheet()
    key = json.loads(run.SHEET_KEY.read_text(encoding="utf-8"))
    for path in (run.GRADER_1, run.GRADER_2):
        text = path.read_text(encoding="utf-8-sig")
        assert all(c not in text for c in run.R.CONFIGS)
        assert {line.split(",")[0] for line in text.splitlines()[1:]} == set(key)
        assert "score,note" in text
    assert all(len(code) >= 32 for code in key)
    for path in (run.GRADER_1, run.GRADER_2):
        edit_sheet(path, lambda rows: [r.update(score="2") for r in rows])
    with pytest.raises(ValueError, match="already exist"):
        run.cmd_sheet()
    report = run.cmd_kappa(require_final=True)
    assert report["status"] == "final"
    assert report["n_graded"] == 10
    assert report["kappa"] is None
    assert report["kappa_reason"] == "zero_expected_disagreement"
    assert report["observed_agreement"] == 1.0
    assert report["confusion_matrix"][2][2] == 10


def test_kappa_merges_shuffled_grades_and_computes_config_means(blind_run):
    run = blind_run
    run.cmd_sheet()
    key = json.loads(run.SHEET_KEY.read_text(encoding="utf-8"))
    for path in (run.GRADER_1, run.GRADER_2):
        edit_sheet(path, lambda rows: [
            row.update(score="2" if key[row["row"]]["config"] == "B0" else "1")
            for row in rows
        ])
    edit_sheet(run.GRADER_2, lambda rows: rows.reverse())
    report = run.cmd_kappa(require_final=True)
    assert report["kappa"] == 1.0
    assert report["by_config"]["B0"] == {"mean": 2.0, "n": 2}
    assert report["by_config"]["B3"] == {"mean": 1.0, "n": 2}


@pytest.mark.parametrize(("field", "value", "error"), [
    ("score", "-1", "invalid score"), ("score", "3", "invalid score"),
    ("score", "abc", "invalid score"), ("score", "2.0", "invalid score"),
    ("row", "unknown", "unknown row"), ("question_id", "bad", "question_id"),
])
def test_kappa_rejects_invalid_fields(blind_run, field, value, error):
    run = blind_run
    run.cmd_sheet()
    edit_sheet(run.GRADER_2, lambda rows: rows[0].update({field: value}))
    with pytest.raises(ValueError, match=error):
        run.cmd_kappa()


@pytest.mark.parametrize(("mutate", "error"), [
    (lambda rows: rows.append(rows[0]), "duplicate row"),
    (lambda rows: rows.pop(), "missing .* row"),
])
def test_kappa_rejects_duplicate_and_missing_rows(blind_run, mutate, error):
    run = blind_run
    run.cmd_sheet()
    edit_sheet(run.GRADER_1, mutate)
    with pytest.raises(ValueError, match=error):
        run.cmd_kappa()


def test_kappa_rejects_missing_key_and_duplicate_pairs(blind_run):
    run = blind_run
    run.cmd_sheet()
    key = json.loads(run.SHEET_KEY.read_text(encoding="utf-8"))
    run.SHEET_KEY.unlink()
    with pytest.raises(ValueError, match="missing grading key"):
        run.cmd_kappa()
    key["duplicate"] = next(iter(key.values()))
    run.SHEET_KEY.write_text(json.dumps(key), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate question"):
        run.cmd_kappa()


def test_kappa_partial_only_reports_coverage(blind_run):
    run = blind_run
    run.cmd_sheet()
    edit_sheet(run.GRADER_1, lambda rows: [r.update(score="1") for r in rows])
    report = run.cmd_kappa()
    assert report["status"] == "partial"
    assert report["coverage"] == {"grader_1": 10, "grader_2": 0, "paired": 0, "total": 10}
    assert report["by_config"] == {}
    with pytest.raises(ValueError, match="incomplete grades"):
        run.cmd_kappa(require_final=True)


def test_kappa_matches_hand_calculated_linear_weights():
    # Observed disagreement = 1/8; expected disagreement = 7/16.
    assert M.cohen_kappa([0, 1, 2, 2], [0, 2, 2, 2]) == pytest.approx(5 / 7)
    assert M.cohen_kappa([], []) is None
    assert M.cohen_kappa([0, 2], [1]) is None
    assert M.cohen_kappa([2, 2], [2, 2]) is None


def test_sensitivity_sweeps_hops_and_breaks_down_by_type(tmp_path, monkeypatch):
    import run
    monkeypatch.setattr(C, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(run, "SENSITIVITY", tmp_path / "b3_sensitivity.jsonl")
    monkeypatch.setattr(run, "load_questions", lambda: [
        {"id": "L1", "type": "locate", "question": "q", "gold_symbols": ["g"]},
        {"id": "I1", "type": "impact", "question": "q", "gold_symbols": ["g"]},
    ])
    monkeypatch.setattr(run.R, "b3_hybrid",
                         lambda question, alpha, gamma, seeds, hops, impact_caller_boost: [hops])
    monkeypatch.setattr(run.U, "pack", lambda ranked: ranked)
    monkeypatch.setattr(run.M, "evidence_metrics",
                         lambda ranked, packed, gold_symbols: {"sym_recall": float(ranked[0])})

    run.cmd_sensitivity()

    rows = run.read_jsonl(run.SENSITIVITY)
    assert len(rows) == 4 * 3 * 3 * 2 * 2      # alpha x gamma x seeds x hops x impact_caller_boost
    assert {r["hops"] for r in rows} == {2, 3}

    row = next(r for r in rows if r["alpha"] == 0.3 and r["gamma"] == 0.3
               and r["seeds"] == 3 and r["hops"] == 2 and r["impact_caller_boost"] is False)
    assert row["sym_recall"] == 2.0
    assert row["sym_recall_locate"] == 2.0
    assert row["sym_recall_impact"] == 2.0
    assert row["sym_recall_behavior"] is None
    assert row["sym_recall_trace"] is None


def test_sensitivity_sweeps_impact_caller_boost(tmp_path, monkeypatch):
    import run
    monkeypatch.setattr(C, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(run, "SENSITIVITY", tmp_path / "b3_sensitivity.jsonl")
    monkeypatch.setattr(run, "load_questions", lambda: [
        {"id": "I1", "type": "impact", "question": "q", "gold_symbols": ["g"]},
    ])
    monkeypatch.setattr(run.R, "b3_hybrid",
                         lambda question, alpha, gamma, seeds, hops, impact_caller_boost: [impact_caller_boost])
    monkeypatch.setattr(run.U, "pack", lambda ranked: ranked)
    monkeypatch.setattr(run.M, "evidence_metrics",
                         lambda ranked, packed, gold_symbols: {"sym_recall": 1.0 if ranked[0] else 0.0})

    run.cmd_sensitivity()

    rows = run.read_jsonl(run.SENSITIVITY)
    assert len(rows) == 4 * 3 * 3 * 2 * 2   # alpha x gamma x seeds x hops x impact_caller_boost
    assert {r["impact_caller_boost"] for r in rows} == {False, True}

    off = next(r for r in rows if r["alpha"] == 0.3 and r["gamma"] == 0.3
               and r["seeds"] == 3 and r["hops"] == 2 and r["impact_caller_boost"] is False)
    on = next(r for r in rows if r["alpha"] == 0.3 and r["gamma"] == 0.3
              and r["seeds"] == 3 and r["hops"] == 2 and r["impact_caller_boost"] is True)
    assert off["sym_recall_impact"] == 0.0
    assert on["sym_recall_impact"] == 1.0


def test_kappa_computes_overall_and_per_config(tmp_path, monkeypatch):
    import run
    monkeypatch.setattr(run, "GRADER_1", tmp_path / "grader_1.csv")
    monkeypatch.setattr(run, "GRADER_2", tmp_path / "grader_2.csv")
    sheet = tmp_path / "sheet.csv"
    sheet.write_text(
        "row,question_id,question,reference_answer,system_answer,"
        "grader_1 (0/1/2),grader_2 (0/1/2),note\n"
        "r1,L01,q,ref,sys,2,2,\n"
        "r2,L02,q,ref,sys,0,2,\n"
        "r3,T01,q,ref,sys,0,0,\n"
        "r4,T02,q,ref,sys,2,0,\n",
        encoding="utf-8",
    )
    key = {"r1": {"id": "L01", "config": "B0"}, "r2": {"id": "L02", "config": "B0"},
           "r3": {"id": "T01", "config": "B3"}, "r4": {"id": "T02", "config": "B3"}}
    (tmp_path / "key.json").write_text(json.dumps(key), encoding="utf-8")
    report_path = tmp_path / "grading_report.json"
    monkeypatch.setattr(run, "SHEET", sheet)
    monkeypatch.setattr(run, "SHEET_KEY", tmp_path / "key.json")
    monkeypatch.setattr(run, "GRADING_REPORT", report_path)

    report = run.cmd_kappa()

    assert report["n_graded"] == 4 and report["n_total"] == 4
    assert report["scope"] == "legacy_subset"
    assert report["by_config"] == {}
    expected_kappa = round(M.cohen_kappa([2, 0, 0, 2], [2, 2, 0, 0]), 4)
    assert report["kappa"] == expected_kappa
    assert report["kappa"] < 0.6
    assert json.loads(report_path.read_text(encoding="utf-8")) == report


def test_kappa_skips_rows_missing_either_grader(tmp_path, monkeypatch):
    import run
    monkeypatch.setattr(run, "GRADER_1", tmp_path / "grader_1.csv")
    monkeypatch.setattr(run, "GRADER_2", tmp_path / "grader_2.csv")
    sheet = tmp_path / "sheet.csv"
    sheet.write_text(
        "row,question_id,question,reference_answer,system_answer,"
        "grader_1 (0/1/2),grader_2 (0/1/2),note\n"
        "r1,L01,q,ref,sys,2,2,\n"
        "r2,L02,q,ref,sys,,1,\n",
        encoding="utf-8",
    )
    key = {"r1": {"id": "L01", "config": "B0"}, "r2": {"id": "L02", "config": "B0"}}
    (tmp_path / "key.json").write_text(json.dumps(key), encoding="utf-8")
    monkeypatch.setattr(run, "SHEET", sheet)
    monkeypatch.setattr(run, "SHEET_KEY", tmp_path / "key.json")
    monkeypatch.setattr(run, "GRADING_REPORT", tmp_path / "grading_report.json")

    report = run.cmd_kappa()

    assert report["n_graded"] == 1 and report["n_total"] == 2
    assert report["status"] == "partial"
    assert report["by_config"] == {}


def test_userstudy_pairs_by_participant(tmp_path, monkeypatch):
    import run
    csv_path = tmp_path / "user_study.csv"
    csv_path.write_text(
        "participant,group,task,condition,seconds,completed,score,n4_precision,n4_recall,notes\n"
        "P1,A,N1,tool,100,1,2,,,\n"
        "P1,A,N2,no_tool,150,1,1,,,\n"
        "P2,B,N3,tool,120,1,2,,,\n"
        "P2,B,N4,no_tool,140,1,1,0.5,0.6,\n"
        "P3,A,N1,tool,90,1,2,,,\n"
        "P3,A,N2,no_tool,200,0,0,,,\n",
        encoding="utf-8",
    )
    report_path = tmp_path / "user_study_report.json"
    monkeypatch.setattr(run, "USER_STUDY", csv_path)
    monkeypatch.setattr(run, "USER_STUDY_REPORT", report_path)

    report = run.cmd_userstudy()

    assert report["n_participants"] == 3 and report["n_rows"] == 6 and report["paired_n"] == 3
    assert report["seconds"]["tool_mean"] == pytest.approx(103.33, abs=0.01)
    assert report["seconds"]["no_tool_mean"] == pytest.approx(163.33, abs=0.01)
    expected_p = round(M.wilcoxon([100, 120, 90], [150, 140, 200]), 4)
    assert report["seconds"]["wilcoxon_p"] == expected_p
    assert report["score"]["tool_mean"] == 2.0
    assert report["score"]["no_tool_mean"] == pytest.approx(0.667, abs=0.01)
    assert report["completion_rate"]["tool"] == 1.0
    assert report["completion_rate"]["no_tool"] == pytest.approx(0.667, abs=0.01)
    assert report["n4_precision_recall"] == {"no_tool": {"precision": 0.5, "recall": 0.6}}
    assert report["by_task"]["N1"]["tool"] == {"mean_seconds": 95.0, "mean_score": 2.0}
    assert report["by_task"]["N1"]["no_tool"] is None
    assert report["by_task"]["N2"]["no_tool"] == {"mean_seconds": 175.0, "mean_score": 0.5}
    assert report["by_task"]["N4"]["no_tool"] == {"mean_seconds": 140.0, "mean_score": 1.0}
    assert json.loads(report_path.read_text(encoding="utf-8")) == report


def test_userstudy_missing_file_returns_empty(tmp_path, monkeypatch):
    import run
    monkeypatch.setattr(run, "USER_STUDY", tmp_path / "missing.csv")
    assert run.cmd_userstudy() == {}


@pytest.fixture
def report_run(tmp_path, monkeypatch):
    import report
    import run
    monkeypatch.setattr(C, "RESULTS_DIR", tmp_path)
    for name in ("ANSWERS", "GRADING_REPORT", "JUDGE", "MANIFEST", "RETRIEVAL",
                 "SENSITIVITY", "USER_STUDY_REPORT"):
        monkeypatch.setattr(report, name, tmp_path / getattr(report, name).name)
    run._write_jsonl(report.RETRIEVAL, [{
        "id": "X01", "config": cfg, "type": "locate", "lexical": True,
        **dict.fromkeys(report.METRICS, 1.0), "ctx_tokens": 100, "latency_s": 0.1,
    } for cfg in report.ORDER])
    return report


def test_report_runs_on_existing_results(report_run):
    report_run.main()
    assert (C.RESULTS_DIR / "REPORT.md").read_text(encoding="utf-8").startswith("# Experiment results")


def test_report_includes_grading_and_userstudy_sections_when_present(report_run):
    report = report_run
    grading = {"n_graded": 2, "n_total": 2, "kappa": 0.8,
               "by_config": {"B0": {"mean": 1.5, "n": 1}, "B3": {"mean": 2.0, "n": 1}}}
    (C.RESULTS_DIR / "grading_report.json").write_text(json.dumps(grading), encoding="utf-8")
    userstudy = {"n_participants": 2, "n_rows": 4, "paired_n": 2,
                 "seconds": {"tool_mean": 100.0, "no_tool_mean": 150.0, "wilcoxon_p": 0.5},
                 "score": {"tool_mean": 2.0, "no_tool_mean": 1.0, "wilcoxon_p": 0.5},
                 "completion_rate": {"tool": 1.0, "no_tool": 0.5},
                 "n4_precision_recall": {}, "by_task": {}}
    (C.RESULTS_DIR / "user_study_report.json").write_text(json.dumps(userstudy), encoding="utf-8")
    report.main()
    text = (C.RESULTS_DIR / "REPORT.md").read_text(encoding="utf-8")
    assert "## Blind grading (answer correctness)" in text
    assert "## User study (RQ3)" in text
    assert "0.8" in text and "150.0" in text


def test_report_sensitivity_table_shows_hops_and_type_breakdown(report_run):
    import run
    report = report_run
    run._write_jsonl(report.SENSITIVITY, [
        {"alpha": 0.3, "gamma": 0.3, "seeds": 3, "hops": 2, "sym_recall": 0.5,
         "sym_recall_locate": 0.6, "sym_recall_behavior": 0.5,
         "sym_recall_trace": 0.4, "sym_recall_impact": None},
    ])
    report.main()
    text = (C.RESULTS_DIR / "REPORT.md").read_text(encoding="utf-8")
    assert ("| alpha | gamma | seeds | hops | caller_boost | sym_recall | "
            "locate | behavior | trace | impact |") in text
    assert "| 0.3 | 0.3 | 3 | 2 | False | 0.500 | 0.600 | 0.500 | 0.400 | - |" in text


def test_report_sensitivity_table_shows_impact_caller_boost_column(report_run):
    import run
    report = report_run
    run._write_jsonl(report.SENSITIVITY, [
        {"alpha": 0.3, "gamma": 0.3, "seeds": 3, "hops": 2, "impact_caller_boost": True,
         "sym_recall": 0.5, "sym_recall_locate": 0.6, "sym_recall_behavior": 0.5,
         "sym_recall_trace": 0.4, "sym_recall_impact": None},
    ])
    report.main()
    text = (C.RESULTS_DIR / "REPORT.md").read_text(encoding="utf-8")
    assert ("| alpha | gamma | seeds | hops | caller_boost | sym_recall | "
            "locate | behavior | trace | impact |") in text
    assert "| 0.3 | 0.3 | 3 | 2 | True | 0.500 | 0.600 | 0.500 | 0.400 | - |" in text


def test_is_impact_intent_matches_impact_questions_only():
    import retrievers as R
    impact_questions = [
        "If the signature of hash_token changes, which functions must be updated?",
        "Which code is affected if build_daily_windows starts returning UTC day windows instead of Vietnam-time windows?",
        "If open_provider_circuit is removed from the operations repository, which error-handling code breaks?",
        "If `permission_keys()` starts returning a different set of keys, which two dependency-construction functions validate a requested key against it?",
    ]
    non_impact_questions = [
        "Where is the Retry-After header parsed?",
        "How is the login rate limit enforced?",
        "Walk through what happens when a driver submits a GPS ping.",
        "Where is the full catalog of permission keys exposed, that dependency functions validate against?",
        "Is LoginRateLimiter.consume unaffected by this change?",
    ]
    assert all(R._is_impact_intent(q) for q in impact_questions)
    assert not any(R._is_impact_intent(q) for q in non_impact_questions)


def test_caller_hops_follows_predecessors_only():
    import networkx as nx
    import retrievers as R
    # C -> B -> A -> X   (C calls B, B calls A, A calls X)
    D = nx.DiGraph()
    D.add_edge("C", "B")
    D.add_edge("B", "A")
    D.add_edge("A", "X")

    dist = R._caller_hops(D, ["A"])
    assert dist == {"A": 0, "B": 1, "C": 2}   # callers of A, and their callers
    assert "X" not in dist                     # X is a callee of A, not a caller

    limited = R._caller_hops(D, ["A"], within={"A", "B"})
    assert limited == {"A": 0, "B": 1}          # C excluded: outside `within`


def test_b3_hybrid_caller_boost_raises_impact_question_score_without_changing_others(monkeypatch):
    import numpy as np
    import networkx as nx
    import retrievers as R
    import units as U

    # Graph: C -> B -> A (callers of A), A -> X (callee of A). All edges use
    # a relation in C.B3_RELATIONS so both _relation_view and
    # _relation_digraph pick them up.
    nodes = ["A", "B", "C", "X"]
    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_edge("B", "A", relation="calls")
    g.add_edge("C", "B", relation="calls")
    g.add_edge("A", "X", relation="calls")

    units = tuple(
        U.Unit(uid=n, file="f.py", start=1, end=1, text=n, kind="symbol", key=f"f.py::{n}")
        for n in nodes
    )
    index = {u.uid: u for u in units}
    # A is the strongest seed match; B/C/X tied as weaker, equidistant (by
    # similarity) candidates so the only thing that can separate B from X
    # is the graph-proximity term.
    sims = {"A": 1.0, "B": 0.5, "C": 0.5, "X": 0.5}
    matrix = np.array([[sims[n]] for n in nodes], dtype=np.float32)  # 1-D "embedding"

    monkeypatch.setattr(R, "graph", lambda: g)
    monkeypatch.setattr(R, "symbol_matrix", lambda: matrix)
    monkeypatch.setattr(R, "query_vector", lambda q: np.array([1.0], dtype=np.float32))
    monkeypatch.setattr(U, "symbol_units", lambda: units)
    monkeypatch.setattr(U, "symbol_index", lambda: index)
    R._relation_view.cache_clear()
    R._relation_digraph.cache_clear()

    try:
        def prox_of(node_uid, question, impact_caller_boost):
            ranked = R.b3_hybrid(question, seeds=1, hops=2, alpha=0.0, gamma=0.5,
                                  pool=1, impact_caller_boost=impact_caller_boost)
            order = [u.uid for u in ranked]
            return order.index(node_uid)   # lower index = higher score = ranked first

        impact_q = "If A changes, which callers break?"
        behavior_q = "How does A behave when called?"

        # Baseline (boost off): B and C (callers) and X (callee) are all 1/2 hops
        # from seed A under the undirected view -- B and X are both 1-hop, so
        # the undirected _hops() distance alone cannot tell them apart; ranking
        # among equal-distance nodes falls back to uid order (B < X alphabetically).
        off_rank_B = prox_of("B", impact_q, impact_caller_boost=False)
        off_rank_X = prox_of("X", impact_q, impact_caller_boost=False)
        assert off_rank_B == off_rank_X - 1          # B ranks just before X, by uid tie-break only

        # With the boost on AND an impact-phrased question, B (a 1-hop caller)
        # gets its decay hop reduced from 1 to 0, strictly increasing its score
        # above X's unchanged score -- B must now rank ahead of X by score, not
        # merely by uid tie-break.
        on_rank_B = prox_of("B", impact_q, impact_caller_boost=True)
        on_rank_X = prox_of("X", impact_q, impact_caller_boost=True)
        assert on_rank_B < on_rank_X

        # A non-impact-phrased question must be unaffected even with the flag on.
        behavior_rank_B = prox_of("B", behavior_q, impact_caller_boost=True)
        behavior_rank_X = prox_of("X", behavior_q, impact_caller_boost=True)
        assert behavior_rank_B == behavior_rank_X - 1   # same as the boost-off baseline
    finally:
        R._relation_view.cache_clear()
        R._relation_digraph.cache_clear()


def _embeddings_ready() -> bool:
    return any(C.CACHE_DIR.glob("emb_symbols_*.npy")) and any(C.CACHE_DIR.glob("emb_chunks_*.npy"))


@pytest.mark.skipif(not _embeddings_ready(), reason="embeddings not built yet")
def test_dense_and_hybrid_return_ranked_units():
    import retrievers as R
    q = "Where is the Retry-After header parsed?"
    for f in (R.b1_dense_chunks, R.b1f_dense_symbols, R.b3_hybrid):
        ranked = f(q)
        assert len(ranked) >= 10
        assert len({u.uid for u in ranked}) == len(ranked)


@pytest.mark.skipif(not _embeddings_ready(), reason="embeddings not built yet")
def test_b3_with_alpha_one_and_no_hops_equals_dense_symbols_prefix():
    import retrievers as R
    q = "How is the login rate limit enforced?"
    a = [u.uid for u in R.b3_hybrid(q, alpha=1.0, hops=0)[:10]]
    b = [u.uid for u in R.b1f_dense_symbols(q)[:10]]
    assert a == b
