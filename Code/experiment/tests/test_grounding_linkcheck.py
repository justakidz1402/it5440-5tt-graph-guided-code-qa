"""PK3: grounding `known_limits` and the linkcheck guard for frozen runs."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import grounding as G
import linkcheck


def _stub_report():
    g = G.check({}, {})
    return {"run_id": "stub", "pairs": 0, "ok": True, "n_errors": 0, "errors": [],
            "sheets_checked": {}, "grounding": g}


def test_grounding_report_carries_known_limits_and_keeps_keys():
    rep = G.check({}, {})
    for key in ("method", "thresholds", "answers_checked", "n_flagged", "flagged_pairs",
                "cross_config", "cross_question", "note"):
        assert key in rep
    assert rep["known_limits"] == G.KNOWN_LIMITS
    assert "I14/B3" in rep["known_limits"] and "I17/B1" in rep["known_limits"]
    assert "after the suspicious rows" in rep["known_limits"]


def test_grounding_stays_a_warning():
    ctx = {("Q1", "B0"): "alpha_one beta_two gamma_three", ("Q1", "B1"): "delta_four eps_five zeta_six"}
    ans = {("Q1", "B0"): "`delta_four` `eps_five` `zeta_six`"}
    rep = G.check(ans, ctx)
    assert rep["flagged_pairs"] == ["Q1/B0"] and "ok" not in rep


def test_linkcheck_refuses_run_directory_without_write(tmp_path, monkeypatch, capsys):
    run = tmp_path / "runs" / "2026-12-05-x"
    run.mkdir(parents=True)
    called = []
    monkeypatch.setattr(linkcheck, "check", lambda d: called.append(d) or _stub_report())
    assert linkcheck.main([str(run)]) == 2
    assert called == []
    assert "reproduce.py" in capsys.readouterr().err


def test_linkcheck_writes_under_runs_with_write_flag(tmp_path, monkeypatch, capsys):
    run = tmp_path / "runs" / "2026-12-05-x"
    run.mkdir(parents=True)
    called = []
    monkeypatch.setattr(linkcheck, "check", lambda d: called.append(d) or _stub_report())
    assert linkcheck.main([str(run), "--write"]) == 0
    assert called == [run]
    out = capsys.readouterr().out
    assert "possible mismatches, read manually" in out and "grounding limits" in out


def test_linkcheck_outside_runs_needs_no_flag(tmp_path, monkeypatch):
    d = tmp_path / "scratch"
    d.mkdir()
    monkeypatch.setattr(linkcheck, "check", lambda d: _stub_report())
    assert linkcheck.main([str(d)]) == 0


# ---- PK3' (round 3): question_alignment and is_under_runs -------------------------

QS = {
    "Q1": "If `RoleRepository.list_audit_events` pagination changes, which service method is affected?",
    "Q2": "If `RoleService._unique_permission_keys` dedupes keys differently, which methods are affected?",
    "Q3": "Trace how the backend live sampler notices a database change and delivers it to an SSE connection.",
    "Q4": "Explain how the CSRF origin middleware rejects a cross site request before the handler runs.",
}


def test_alignment_quiet_when_answers_match_their_question():
    ans = {("Q1", "B3"): "`RoleRepository.list_audit_events` validates pagination; the service method list_events is affected.",
           ("Q2", "B3"): "`_unique_permission_keys` dedupes keys; set_permissions and update_role are affected.",
           ("Q3", "B3"): "The backend live sampler polls the database change counter and pushes it to each SSE connection.",
           ("Q4", "B3"): "The CSRF origin middleware compares the origin header and rejects the cross site request."}
    qa = G.question_alignment(ans, QS)
    assert qa["flagged_pairs"] == [] and qa["answers_checked"] == 4


def test_alignment_catches_swapped_answer_even_when_contexts_overlap():
    # Q1 holds Q2's answer; both contexts are identical, so the own-context test cannot see it.
    shared = "RoleRepository RoleService list_audit_events _unique_permission_keys set_permissions"
    ans = {("Q1", "B3"): "`_unique_permission_keys` dedupes keys; set_permissions and update_role are affected.",
           ("Q2", "B3"): "`_unique_permission_keys` dedupes keys; set_permissions and update_role are affected."}
    ctx = {("Q1", "B3"): shared, ("Q2", "B3"): shared}
    rep = G.check(ans, ctx, questions=QS)
    assert rep["flagged_pairs"] == []                       # old check: blind
    qa = rep["question_alignment"]
    assert qa["flagged_pairs"] == ["Q1/B3"]
    assert qa["idents_missing"][0]["pair"] == "Q1/B3"


def test_alignment_other_question_rule_without_identifiers():
    ans = {("Q3", "B3"): "The CSRF origin middleware rejects the cross site request before the handler runs."}
    qa = G.question_alignment(ans, QS)
    assert qa["flagged_pairs"] == ["Q3/B3"]
    assert qa["other_question"][0]["closest_other_question"] == "Q4"


def test_alignment_keeps_old_keys_and_is_optional():
    rep = G.check({}, {})
    assert rep["question_alignment"]["note"] == "no question texts supplied"
    rep2 = G.check({}, {}, questions=QS)
    assert rep2["question_alignment"]["answers_checked"] == 0
    for key in ("flagged_pairs", "n_flagged", "answers_checked", "cross_config", "cross_question"):
        assert key in rep2
    assert "question_alignment" in rep2["known_limits"]


@pytest.mark.skipif(sys.platform != "win32", reason="uses Windows drive-letter paths")
def test_is_under_runs_ignores_parent_folders_named_runs():
    ci = Path(r"C:\ci\runs\repo\experiment\out")
    assert linkcheck.is_under_runs(ci) is False
    assert linkcheck.is_under_runs(Path(r"C:\ci\runs\repo\experiment\runs\x")) is True
    assert linkcheck.is_under_runs(Path(r"C:\ci\runs\repo\experiment\runs")) is True


def test_is_under_runs_inside_this_checkout_and_unrelated_paths(tmp_path):
    assert linkcheck.is_under_runs(linkcheck.EXPERIMENT_DIR / "runs" / "2026-12-05-80q-qwen3-claude") is True
    assert linkcheck.is_under_runs(linkcheck.EXPERIMENT_DIR / "results") is False
    assert linkcheck.is_under_runs(tmp_path / "runs" / "a") is True       # no `experiment` folder: conservative
    assert linkcheck.is_under_runs(tmp_path / "scratch") is False


# ---- round 4 (N3-24, N3-09/N3-28) ----------------------------------------------------

def test_is_under_runs_is_case_insensitive(tmp_path):
    assert linkcheck.is_under_runs(linkcheck.EXPERIMENT_DIR / "Runs" / "2026-12-05-x") is True
    assert linkcheck.is_under_runs(linkcheck.EXPERIMENT_DIR / "RUNS") is True
    assert linkcheck.is_under_runs(tmp_path / "Runs" / "a") is True
    assert linkcheck.is_under_runs(linkcheck.EXPERIMENT_DIR / "results") is False


def test_known_limits_carry_question_alignment_counts_and_not_a_gate():
    text = G.KNOWN_LIMITS
    for needle in ("41/400", "42/400", "56/400", "gate", "false positives"):
        assert needle in text, needle
    assert "question_alignment" in G.__doc__ and "41 flagged" in G.__doc__


def test_question_alignment_keys_are_unchanged_for_the_bridge():
    out = G.check({}, {}, questions={"Q": "Explain `load_users` here."})
    assert {"n_flagged", "flagged_pairs", "idents_missing", "other_question", "thresholds"} <= set(out["question_alignment"])
