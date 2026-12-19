"""Key-swap guards for claude_bridge.py and the grounding warning in linkcheck.py.

No real Claude call is made: claude_cli.call is replaced by a mock. Questions,
contexts and answers are synthetic.

    python -m pytest -q tests/test_bridge_grounding.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import claude_bridge as B  # noqa: E402
import claude_cli  # noqa: E402
import grounding as G  # noqa: E402
import run  # noqa: E402
import units as U  # noqa: E402

QIDS = ("X01", "X02")
CONFIGS = list(run.R.CONFIGS)


def _ident(qid: str, cfg: str) -> str:
    return f"handler_{qid.lower()}_{cfg.lower()}"


def _unit(qid: str, cfg: str) -> U.Unit:
    name = _ident(qid, cfg)
    text = f"def {name}(payload):\n    return helper_{name}(payload)\n"
    return U.Unit(uid=f"u_{qid}_{cfg}", file=f"src/{qid}.py", start=1, end=2, text=text, kind="chunk")


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    """A synthetic 2-question run: every (question, config) has its own one-unit context."""
    results = tmp_path / "results"
    results.mkdir()
    questions = [{"id": q, "question": f"What does {q} do?", "answer": f"Reference for {q}"} for q in QIDS]
    units = {f"u_{q}_{c}": _unit(q, c) for q in QIDS for c in CONFIGS}
    _write_jsonl(results / "retrieval.jsonl",
                 [{"id": q, "config": c, "packed": [f"u_{q}_{c}"]} for q in QIDS for c in CONFIGS])
    monkeypatch.setattr(B, "load_questions", lambda: questions)
    monkeypatch.setattr(B, "_units_by_uid", lambda: units)
    monkeypatch.setattr(B, "RETRIEVAL", results / "retrieval.jsonl")
    monkeypatch.setattr(B, "ANSWERS", results / "answers.jsonl")
    monkeypatch.setattr(B, "JUDGE", results / "judge.jsonl")
    monkeypatch.setattr(B, "_sleep", lambda s: None)                 # no real waiting in retries
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "9.9.9 (test)")
    return tmp_path / "work"


def mock_answerer(calls: list):
    """Answers from the prompt it is given: names the handler that appears in it."""
    def call(prompt: str, model: str) -> claude_cli.ClaudeReply:
        calls.append(prompt)
        name = next(t for t in prompt.split() if t.startswith("handler_")).split("(")[0]
        return claude_cli.ClaudeReply(f"`{name}` calls `helper_{name}` with `payload`.", [model])
    return call


def raw_rows(work: Path, name: str = B.ANSWERS_RAW) -> list[dict]:
    return run.read_jsonl(work / name)


# ── answers: one isolated call per prompt, key written by code ───────────────

def test_answer_makes_one_call_per_prompt_and_imports(bridge):
    calls = []
    B.answer(bridge, "claude-test-model", call=mock_answerer(calls))
    assert len(calls) == len(QIDS) * len(CONFIGS)
    rows = B.import_answers(bridge)
    assert len(rows) == len(QIDS) * len(CONFIGS)
    for r in rows:
        assert r["model"] == "claude-test-model" and r["context_hash"] and r["prompt_hash"]
        assert _ident(r["id"], r["config"]) in r["answer"]   # each answer came from its own prompt


def test_answer_requires_model_name(bridge):
    with pytest.raises(ValueError, match="model name is required"):
        B.answer(bridge, "  ", call=mock_answerer([]))


def test_answer_resumes_without_resending(bridge):
    calls = []
    B.answer(bridge, "m", call=mock_answerer(calls))
    B.answer(bridge, "m", call=mock_answerer(calls))
    assert len(calls) == len(QIDS) * len(CONFIGS)


def test_import_rejects_swapped_keys(bridge):
    """The 05/12 failure: an answer stored under another (question, config) key."""
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    a, b = rows[0], rows[len(CONFIGS)]                       # X01/<cfg0> and X02/<cfg0>
    (a["id"], a["config"]), (b["id"], b["config"]) = (b["id"], b["config"]), (a["id"], a["config"])
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match="context_hash .* != context of this key"):
        B.import_answers(bridge)
    assert not B.ANSWERS.exists()                            # nothing written


def test_import_rejects_swap_between_configs_of_same_question(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    rows[0]["config"], rows[1]["config"] = rows[1]["config"], rows[0]["config"]
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match="context_hash"):
        B.import_answers(bridge)


@pytest.mark.parametrize("field,value,error", [
    ("context_hash", "0000000000000000", "context_hash"),
    ("prompt_hash", "0000000000000000", "prompt_hash"),
    ("context_hash", None, "context_hash"),
    ("model", "", "model name missing"),
    ("answer", "  ", "empty answer"),
])
def test_import_rejects_bad_hash_or_missing_fields(bridge, field, value, error):
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    rows[2][field] = value
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match=error):
        B.import_answers(bridge)


def test_import_rejects_missing_duplicate_and_mixed_models(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    _write_jsonl(bridge / B.ANSWERS_RAW, rows[1:])
    with pytest.raises(B.BridgeError, match="have no answer"):
        B.import_answers(bridge)
    _write_jsonl(bridge / B.ANSWERS_RAW, rows + [rows[0]])
    with pytest.raises(B.BridgeError, match="duplicate row"):
        B.import_answers(bridge)
    rows[3]["model"] = "other-model"
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match="more than one model"):
        B.import_answers(bridge)


def test_legacy_subagent_batch_output_is_refused(bridge):
    bridge.mkdir(parents=True)
    (bridge / "answer_01.out.json").write_text(json.dumps({"X01|B0": "text"}), encoding="utf-8")
    with pytest.raises(B.BridgeError, match="old subagent flow"):
        B.import_answers(bridge)
    with pytest.raises(B.BridgeError, match="old subagent flow"):
        B.answer(bridge, "m", call=mock_answerer([]))


def test_cli_command_is_isolated_and_names_the_model():
    cmd = claude_cli.command("claude-x", exe="claude")
    for flag in ("-p", "--no-session-persistence", "--strict-mcp-config"):
        assert flag in cmd
    assert cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--model") + 1] == "claude-x"


def test_cli_parse_reads_result_and_reported_model():
    reply = claude_cli.parse(json.dumps({"is_error": False, "result": " 2 ",
                                         "modelUsage": {"claude-x-1": {}}}))
    assert reply == claude_cli.ClaudeReply("2", ["claude-x-1"])
    with pytest.raises(RuntimeError):
        claude_cli.parse(json.dumps({"is_error": True, "result": "boom"}))
    with pytest.raises(RuntimeError):
        claude_cli.parse("not json")


# ── answer text bound to its hash; model report; retry; resume; overwrite ───

def test_import_rejects_answer_content_swapped_with_hashes_kept(bridge):
    """Swap only the `answer` text of two rows: context_hash/prompt_hash still match
    their own keys, so only answer_sha256 can catch it."""
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    rows[0]["answer"], rows[1]["answer"] = rows[1]["answer"], rows[0]["answer"]
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match="answer_sha256"):
        B.import_answers(bridge)
    assert not B.ANSWERS.exists()


def test_answer_rows_carry_full_sha256(bridge):
    import hashlib
    B.answer(bridge, "m", call=mock_answerer([]))
    for r in raw_rows(bridge):
        assert r["answer_sha256"] == hashlib.sha256(r["answer"].encode("utf-8")).hexdigest()


def test_import_answers_requires_model_reported(bridge, capsys):
    def call(prompt, model):
        return claude_cli.ClaudeReply(mock_answerer([])(prompt, model).text, None)
    B.answer(bridge, "m", call=call)
    with pytest.raises(B.BridgeError, match="no model_reported"):
        B.import_answers(bridge)
    assert not B.ANSWERS.exists()
    rows = B.import_answers(bridge, allow_missing_model_report=True)
    assert len(rows) == len(QIDS) * len(CONFIGS)
    assert "--allow-missing-model-report" in capsys.readouterr().out


def test_import_judge_requires_model_reported(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["model_reported"] = None
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError, match="no model_reported"):
        B.import_judge(work)
    assert len(B.import_judge(work, allow_missing_model_report=True)) == len(rows)


def test_transient_failures_are_retried(bridge):
    state = {"n": 0}
    inner = mock_answerer([])

    def flaky(prompt, model):
        state["n"] += 1
        if state["n"] <= 2:
            raise RuntimeError("claude -p failed (1): overloaded")
        return inner(prompt, model)
    B.answer(bridge, "m", call=flaky)
    assert len(raw_rows(bridge)) == len(QIDS) * len(CONFIGS)
    assert state["n"] == len(QIDS) * len(CONFIGS) + 2


def test_timeout_is_retried_then_batch_stops_naming_the_pair(bridge):
    calls = []

    def always_times_out(prompt, model):
        calls.append(1)
        raise subprocess.TimeoutExpired("claude", 1)
    with pytest.raises(B.BridgeError, match=r"X01/B0 failed.*after 3 attempts"):
        B.answer(bridge, "m", call=always_times_out)
    assert len(calls) == B.ATTEMPTS                    # stopped at the first failing item


def test_failure_with_workers_cancels_queued_calls(bridge):
    calls = []

    def fails(prompt, model):
        calls.append(1)
        raise RuntimeError("down")
    with pytest.raises(B.BridgeError, match="failed"):
        B.answer(bridge, "m", workers=2, call=fails)
    assert len(calls) < len(QIDS) * len(CONFIGS) * B.ATTEMPTS     # queued items never started


def test_config_error_is_not_retried(bridge):
    calls = []

    def no_cli(prompt, model):
        calls.append(1)
        raise claude_cli.ClaudeConfigError("flag missing")
    with pytest.raises(B.BridgeError, match="flag missing"):
        B.answer(bridge, "m", call=no_cli)
    assert len(calls) == 1


def test_resume_refuses_rows_from_a_different_prompt(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    rows = raw_rows(bridge)
    rows[0]["prompt_hash"] = "0000000000000000"          # same context, other prompt text
    _write_jsonl(bridge / B.ANSWERS_RAW, rows)
    with pytest.raises(B.BridgeError, match="different prompt"):
        B.answer(bridge, "m", call=mock_answerer([]))


def test_import_refuses_to_overwrite_results_without_force(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    B.import_answers(bridge)
    before = B.ANSWERS.read_text(encoding="utf-8")
    with pytest.raises(B.BridgeError, match="already exists"):
        B.import_answers(bridge)
    assert B.ANSWERS.read_text(encoding="utf-8") == before
    B.import_answers(bridge, force=True)
    assert list(B.ANSWERS.parent.glob("answers.jsonl.bak-*"))      # old file kept


def test_import_judge_refuses_to_overwrite_without_force(judged):
    work, _ = judged
    B.import_judge(work)
    with pytest.raises(B.BridgeError, match="already exists"):
        B.import_judge(work)
    B.import_judge(work, force=True)
    assert list(B.JUDGE.parent.glob("judge.jsonl.bak-*"))


def test_run_meta_is_written_and_copied_to_results(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    B.import_answers(bridge)
    meta = json.loads((B.ANSWERS.parent / B.RUN_META).read_text(encoding="utf-8"))
    ph = meta["phases"]["answer"]
    assert meta["cli_version"] == "9.9.9 (test)"
    assert "--disable-slash-commands" in ph["flags"] and "--setting-sources" in ph["flags"]
    assert ph["model_reported_seen"] == ["m"]
    assert "temperature and seed" in meta["note"]


def test_import_answers_prints_grounding_warning(bridge, capsys):
    """An answer that quotes another config's identifiers is flagged (warning only)."""
    def call(prompt, model):
        name = next(t for t in prompt.split() if t.startswith("handler_")).split("(")[0]
        if name == "handler_x01_b0":                       # answers from X01/B1's context instead
            name = "handler_x01_b1"
        return claude_cli.ClaudeReply(f"`{name}` calls `helper_{name}` with `payload`.", [model])
    B.answer(bridge, "m", call=call)
    rows = B.import_answers(bridge)
    assert len(rows) == len(QIDS) * len(CONFIGS)           # imported: a warning, not a refusal
    assert "X01/B0" in capsys.readouterr().out


# ── isolation flags and probe ────────────────────────────────────────────────

def test_cli_command_carries_isolation_flags(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    cmd = claude_cli.command("claude-x", exe="claude")
    for flag in ("--disable-slash-commands", "--setting-sources", "--system-prompt"):
        assert flag in cmd
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert "--bare" not in cmd                                # needs an API key
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    assert "--bare" in claude_cli.command("claude-x")
    assert "--bare" not in claude_cli.command("claude-x", bare=False)
    assert "--disable-slash-commands" not in claude_cli.command("claude-x", isolate=False)


def test_unsupported_isolation_flag_is_an_error_not_skipped(monkeypatch):
    claude_cli.help_text.cache_clear()
    monkeypatch.setattr(claude_cli, "help_text",
                        lambda exe: "--tools --no-session-persistence --strict-mcp-config --system-prompt "
                                    "--output-format --model")      # no --disable-slash-commands
    with pytest.raises(claude_cli.ClaudeConfigError, match="disable-slash-commands"):
        claude_cli.check_flags(claude_cli.command("m", bare=False), "claude")
    monkeypatch.setattr(claude_cli, "help_text",
                        lambda exe: " ".join(claude_cli.ISOLATION_FLAGS + claude_cli.BASE_FLAGS))
    claude_cli.check_flags(claude_cli.command("m", bare=False), "claude")


def test_call_runs_in_an_empty_temp_cwd(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cwd"] = kw.get("cwd")
        seen["empty"] = not any(Path(kw["cwd"]).iterdir()) if kw.get("cwd") else None
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "ok"}), stderr="")
    monkeypatch.setattr(claude_cli.shutil, "which", lambda n: "claude")
    monkeypatch.setattr(claude_cli, "help_text", lambda exe: " ".join(claude_cli.ISOLATION_FLAGS
                                                                     + claude_cli.BASE_FLAGS + ("--bare",)))
    monkeypatch.setattr(claude_cli.subprocess, "run", fake_run)
    assert claude_cli.call("p", "m").text == "ok"
    assert seen["cwd"] and seen["empty"] is True
    assert not Path(seen["cwd"]).exists()                      # removed afterwards


def test_parse_accepts_event_list_with_result_object():
    events = [{"type": "system"}, {"type": "result", "is_error": False, "result": "7",
                                   "modelUsage": {"claude-x": {}}}]
    assert claude_cli.parse(json.dumps(events)) == claude_cli.ClaudeReply("7", ["claude-x"])
    with pytest.raises(RuntimeError):
        claude_cli.parse(json.dumps([{"type": "system"}]))


@pytest.mark.parametrize("path", sorted((Path(__file__).parent / "fixtures").glob("claude_real_*.json"))
                         or [pytest.param(None, marks=pytest.mark.skip(
                             reason="no real CLI output saved yet; probe writes one"))])
def test_parse_real_cli_output_fixture(path):
    reply = claude_cli.parse(path.read_text(encoding="utf-8"))
    assert reply.text and reply.model_reported


def test_probe_records_output_without_calling_claude(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "9.9.9 (test)")
    seen = {}

    def runner(prompt, model):
        seen["prompt"] = prompt
        return json.dumps({"is_error": False, "result": "NOTHING_BEFORE_THIS_MESSAGE",
                           "modelUsage": {"claude-x": {}}})
    rep = B.probe("claude-x", tmp_path / "out", runner=runner)
    assert rep["isolated_cleanly"] and rep["model_reported"] == ["claude-x"]
    assert rep["cli_version"] == "9.9.9 (test)" and "--disable-slash-commands" in rep["call"]["flags"]
    assert "HAFT" not in seen["prompt"] and "def " not in seen["prompt"]       # no code in the probe
    assert (tmp_path / "out" / "probe_raw_stdout.json").exists()
    leaky = B.probe("claude-x", None, runner=lambda p, m: json.dumps(
        {"result": "Contents of CLAUDE.md ...", "modelUsage": {"claude-x": {}}}))
    assert not leaky["isolated_cleanly"] and "CLAUDE.md" in leaky["markers_in_reply"]


# ── judge: answer_hash echoed and checked ────────────────────────────────────

@pytest.fixture
def judged(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    B.import_answers(bridge)
    prompts = []

    def judge_call(prompt: str, model: str) -> claude_cli.ClaudeReply:
        prompts.append(prompt)
        return claude_cli.ClaudeReply("2", [model])
    B.judge(bridge, "judge-model", call=judge_call)
    return bridge, prompts


def test_judge_is_blind_and_imports(judged):
    work, prompts = judged
    assert len(prompts) == len(QIDS) * len(CONFIGS)
    assert not any(f"config {c}" in p or f"[{c}]" in p for p in prompts for c in CONFIGS)
    rows = B.import_judge(work)
    assert {r["score"] for r in rows} == {2} and all(r["answer_hash"] for r in rows)


def test_import_judge_rejects_wrong_echoed_hash(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["answer_hash"] = "0000000000000000"
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError, match="echoed answer_hash"):
        B.import_judge(work)


def test_import_judge_rejects_swapped_codes(judged):
    """A score filed under another row's code: the echoed hash belongs to the other answer."""
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["code"], rows[1]["code"] = rows[1]["code"], rows[0]["code"]
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError, match="echoed answer_hash"):
        B.import_judge(work)


def test_import_judge_rejects_answers_changed_after_judging(judged):
    work, _ = judged
    rows = run.read_jsonl(B.ANSWERS)
    rows[0]["answer"] = "a different answer"
    _write_jsonl(B.ANSWERS, rows)
    with pytest.raises(B.BridgeError, match="echoed answer_hash"):
        B.import_judge(work)


def test_import_judge_rejects_unparsed_score(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["score"] = None
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError, match="score must be 0, 1 or 2"):
        B.import_judge(work)


# ── judge: score parsing (only the last line counts) ─────────────────────────

@pytest.mark.parametrize("raw, expected", [
    ("2", 2), (" 1\n", 1), ("0.", 0),
    ("The answer names fewer than <10 m of the call path and 2 helpers.\n\n1", 1),
    ("Reasoning: it lists 0 of 2 callers.\n\n**2**", 2),
    ("Reasoning with digits 2 and 1.\n**0.**\n\n", 0),
    ("Short reasoning 1 and 2.", None),             # no digit-only last line
    ("2 because it names the right functions", None),
    ("The score is 2", None),
    ("1\nbut see the note about 2 callers", None),   # first line is a digit, last is not
    ("", None), ("   \n", None), ("3", None), ("12", None),
])
def test_parse_score_needs_a_digit_only_last_line(raw, expected):
    assert B._parse_score(raw) == expected


def test_parse_score_mutation_guard_first_digit_would_differ():
    """The old rule (first 0/1/2 anywhere) gives 1 here; the answer on the last line is 2."""
    raw = "The candidate misses 1 of the 3 callers but names the key path.\n\n2"
    assert next((int(c) for c in raw if c in "012"), None) == 1       # old rule: wrong
    assert B._parse_score(raw) == 2


def test_import_judge_refuses_unparsed_and_reports_counts_not_text(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["raw"] = "private reasoning text SECRET-MARK with 2 callers"
    rows[0]["score"] = B._parse_score(rows[0]["raw"])
    assert rows[0]["score"] is None
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError) as e:
        B.import_judge(work)
    msg = str(e.value)
    assert "1 row(s) with no parsable score" in msg and "SECRET-MARK" not in msg


def test_import_judge_refuses_score_stale_against_current_parser(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["raw"] = "it misses <10 callers\n\n1"
    rows[0]["score"] = 2          # a score the old first-digit rule would not have produced here
    _write_jsonl(work / B.JUDGE_RAW, rows)
    with pytest.raises(B.BridgeError, match="differs from the score parsed from raw"):
        B.import_judge(work)


def test_rescore_judge_fixes_stale_scores_from_raw_and_keeps_backup(judged):
    work, _ = judged
    rows = raw_rows(work, B.JUDGE_RAW)
    rows[0]["raw"] = "it misses <10 callers\n\n1"
    rows[0]["score"] = 0
    _write_jsonl(work / B.JUDGE_RAW, rows)
    rep = B.rescore_judge(work)
    assert rep["changed"] == [rows[0]["code"]] and rep["unparsed"] == []
    assert raw_rows(work, B.JUDGE_RAW)[0]["score"] == 1
    assert list(work.glob(B.JUDGE_RAW + ".bak-*"))
    assert B.rescore_judge(work)["changed"] == []          # second run: nothing to do


# ── grounding check ──────────────────────────────────────────────────────────

CTX = {
    ("Q1", "B0"): "def load_config(path): return parse_yaml(path)",
    ("Q1", "B1"): "def send_invoice(order_id): invoice_store.save(order_id); notify_customer(order_id)",
    ("Q2", "B0"): "def rotate_tokens(user_id): token_cache.clear(user_id); issue_token(user_id)",
    ("Q2", "B1"): "def rotate_tokens(user_id): token_cache.clear(user_id)",
}


def test_grounding_flags_answer_written_from_another_configs_context():
    answers = {("Q1", "B0"): "`send_invoice` saves via `invoice_store` and calls `notify_customer`.",
               ("Q1", "B1"): "`send_invoice` saves via `invoice_store` and calls `notify_customer`."}
    rep = G.check(answers, CTX)
    assert rep["flagged_pairs"] == ["Q1/B0"]
    flag = rep["cross_config"][0]
    assert flag["best_other"] == "Q1/B1" and flag["own"] == 0.0 and flag["other"] == 1.0


def test_grounding_flags_answer_belonging_to_another_question():
    answers = {("Q1", "B0"): "`rotate_tokens` clears `token_cache` then calls `issue_token`."}
    rep = G.check(answers, CTX)
    assert [f["best_other"] for f in rep["cross_question"]] == ["Q2/B0"]


def test_grounding_does_not_flag_grounded_or_short_answers():
    answers = {("Q1", "B0"): "`load_config` reads the file with `parse_yaml` (`path` argument).",
               ("Q2", "B1"): "Context is not sufficient; `issue_token` is not shown."}
    rep = G.check(answers, CTX)
    assert rep["n_flagged"] == 0
    assert rep["answers_checked"] == 1                # the 1-identifier answer is skipped


def test_linkcheck_reports_grounding_warning_without_failing(tmp_path, monkeypatch):
    import linkcheck
    units = {f"u_{q}_{c}": _unit(q, c) for q in QIDS for c in CONFIGS}
    monkeypatch.setattr(linkcheck, "_units_by_uid", lambda: units)
    d = tmp_path / "run"
    d.mkdir()
    qs = [{"id": q, "question": f"What does {q} do?", "answer": "ref"} for q in QIDS]
    (d / "questions.json").write_text(json.dumps({"meta": {"version": "t"}, "questions": qs}), encoding="utf-8")
    _write_jsonl(d / "retrieval.jsonl", [{"id": q, "config": c, "packed": [f"u_{q}_{c}"]}
                                         for q in QIDS for c in CONFIGS])
    swapped = (QIDS[0], CONFIGS[0])
    source = (QIDS[0], CONFIGS[1])                    # answer text taken from another config's context

    def text(q, c):
        q, c = source if (q, c) == swapped else (q, c)
        n = _ident(q, c)
        return f"`{n}` calls `helper_{n}` with `payload`."
    answers = [{"id": q, "config": c, "answer": text(q, c)} for q in QIDS for c in CONFIGS]
    _write_jsonl(d / "answers.jsonl", answers)
    _write_jsonl(d / "judge.jsonl", [{"id": q, "config": c, "score": 1} for q in QIDS for c in CONFIGS])
    rep = linkcheck.check(d)
    assert rep["ok"], rep["errors"]                   # a warning, not a broken link
    g = json.loads((d / "linkage_report.json").read_text(encoding="utf-8"))["grounding"]
    assert g["flagged_pairs"] == [f"{swapped[0]}/{swapped[1]}"]
    assert g["cross_config"][0]["best_other"] == f"{source[0]}/{source[1]}"


# ── PK1': isolation record, safe errors, interrupted writes, probe fixtures ──

def test_import_does_not_overwrite_generation_settings(bridge, monkeypatch):
    """claude_run_meta.json must describe the process that generated the rows, not the
    environment in which import ran (other CLI version, ANTHROPIC_API_KEY set later)."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    B.answer(bridge, "m", call=mock_answerer([]), bare=False)
    before = json.loads((bridge / B.RUN_META).read_text(encoding="utf-8"))["phases"]["answer"]
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")                       # different environment at import
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "0.0.1 (importer)")
    B.import_answers(bridge)
    for name in (bridge / B.RUN_META, B.ANSWERS.parent / B.RUN_META):
        meta = json.loads(name.read_text(encoding="utf-8"))
        ph = meta["phases"]["answer"]
        assert meta["cli_version"] == "9.9.9 (test)" and ph["cli_version"] == "9.9.9 (test)"
        assert ph["bare"] is False and ph["flags"] == before["flags"]
        assert ph["model_reported_seen"] == ["m"]


def test_import_judge_keeps_judge_settings(judged, monkeypatch):
    work, _ = judged
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "0.0.1 (importer)")
    B.import_judge(work)
    meta = json.loads((work / B.RUN_META).read_text(encoding="utf-8"))
    assert meta["phases"]["judge"]["cli_version"] == "9.9.9 (test)"
    assert meta["cli_version"] == "9.9.9 (test)"


def test_bare_is_explicit_and_recorded(bridge, monkeypatch, capsys):
    seen = []

    def fake_call(prompt, model, *, isolate=True, bare=None):
        seen.append(bare)
        return mock_answerer([])(prompt, model)
    monkeypatch.setattr(claude_cli, "call", fake_call)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    B.answer(bridge, "m", bare=False)                          # --no-bare wins over the API key
    assert set(seen) == {False}
    ph = json.loads((bridge / B.RUN_META).read_text(encoding="utf-8"))["phases"]["answer"]
    assert ph["bare"] is False and ph["bare_setting"] == "off"
    assert "switched on automatically" not in capsys.readouterr().out
    seen.clear()
    B.answer(bridge / "auto", "m")                              # automatic: on, with a warning
    assert set(seen) == {True}
    assert "switched on automatically" in capsys.readouterr().out
    ph = json.loads((bridge / "auto" / B.RUN_META).read_text(encoding="utf-8"))["phases"]["answer"]
    assert ph["bare"] is True and ph["bare_setting"].startswith("auto")


def test_changed_settings_between_resumed_runs_are_flagged(bridge, monkeypatch, capsys):
    B.answer(bridge, "m", call=mock_answerer([]), bare=False)
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "9.9.10 (test)")
    B.answer(bridge, "m", call=mock_answerer([]), bare=False)
    meta = json.loads((bridge / B.RUN_META).read_text(encoding="utf-8"))
    assert meta["changed_between_runs"][0]["changed"]["cli_version"] == ["9.9.9 (test)", "9.9.10 (test)"]
    assert "differ from the earlier run" in capsys.readouterr().out


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe wrapper behaviour")
def test_empty_arguments_survive_a_cmd_wrapper(tmp_path, monkeypatch, capsys):
    """claude.cmd is a fake that writes its argv: --tools "" and --setting-sources ""
    must arrive as empty arguments and must not swallow the flag after them."""
    script = tmp_path / "fake_claude.py"
    script.write_text(
        "import json, os, sys\n"
        "a = sys.argv[1:]\n"
        "if '--help' in a:\n"
        f"    print({' '.join(claude_cli.ISOLATION_FLAGS + claude_cli.BASE_FLAGS)!r}); sys.exit(0)\n"
        "json.dump(a, open(os.environ['FAKE_ARGV_OUT'], 'w'))\n"
        "sys.stdin.read()\n"
        "print(json.dumps({'is_error': False, 'result': 'ok', 'modelUsage': {'m': {}}}))\n",
        encoding="utf-8")
    (tmp_path / "claude.cmd").write_text(f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    out = tmp_path / "argv.json"
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("FAKE_ARGV_OUT", str(out))
    claude_cli.help_text.cache_clear()
    try:
        argv: list[str] = []
        assert claude_cli.run_raw("p", "m", bare=False, argv_out=argv)
    finally:
        claude_cli.help_text.cache_clear()
    got = json.loads(out.read_text(encoding="utf-8"))
    assert got == argv[1:]
    assert got[got.index("--tools") + 1] == "" and got[got.index("--tools") + 2] == "--no-session-persistence"
    assert got[got.index("--setting-sources") + 1] == "" and got[got.index("--setting-sources") + 2] == "--system-prompt"
    assert ".cmd/.bat wrapper" in capsys.readouterr().err


def test_probe_records_the_argv_that_ran(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "9.9.9 (test)")

    def runner(prompt, model, argv_out=None):
        argv_out[:] = claude_cli.command(model, exe=r"C:\Users\someone\bin\claude.exe", bare=False)
        return json.dumps({"is_error": False, "result": "NOTHING_BEFORE_THIS_MESSAGE",
                           "modelUsage": {"claude-x": {}}})
    rep = B.probe("claude-x", tmp_path / "out", runner=runner)
    assert rep["argv"][0] == "claude.exe" and rep["argv_source"].startswith("recorded")
    assert rep["argv"][rep["argv"].index("--tools") + 1] == ""
    saved = json.loads((tmp_path / "out" / "probe_report.json").read_text(encoding="utf-8"))
    assert saved["argv"] == rep["argv"] and "someone" not in json.dumps(saved["argv"])


PRIVATE = {"type": "result", "subtype": "success", "is_error": False,
           "result": "NOTHING (memory: C:\\Users\\someone\\notes.md, mail someone@example.com)",
           "session_id": "11111111-2222", "total_cost_usd": 0.012, "duration_ms": 900,
           "modelUsage": {"claude-x-1": {"inputTokens": 12, "outputTokens": 3}},
           "extra": {"C:\\Users\\someone\\proj": "gitStatus: M secret.py"}}


def test_fixture_from_probe_keeps_structure_and_drops_text():
    raw = json.dumps(PRIVATE)
    fx = B.fixture_from_probe(raw)
    for leak in ("someone", "example.com", "notes.md", "secret.py", "11111111", "gitStatus"):
        assert leak not in fx
    d = json.loads(fx)
    assert d["total_cost_usd"] == 0.012 and d["is_error"] is False and d["subtype"] == "success"
    assert d["result"].startswith("<REDACTED len=")
    reply = claude_cli.parse(fx)                                  # still usable as a parse() fixture
    assert reply.model_reported == ["claude-x-1"] and reply.text


def test_probe_sanitize_writes_fixture_and_warns(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(claude_cli, "cli_version", lambda exe=None: "9.9.9 (test)")
    B.probe("claude-x", tmp_path / "o", runner=lambda p, m: json.dumps(PRIVATE), sanitize=True)
    fx = (tmp_path / "o" / "claude_real_probe.json").read_text(encoding="utf-8")
    assert "someone" not in fx and "example.com" not in fx
    out = capsys.readouterr().out
    assert "PRIVATE" in out and "someone" not in out              # the reply itself is not echoed


def test_parse_and_retry_messages_do_not_contain_model_text(bridge, capsys):
    secret = "def secret_company_function(): return 42"
    for stdout in (secret, json.dumps({"is_error": True, "subtype": "x", "result": secret}),
                   json.dumps({"is_error": False, "result": "  "})):
        with pytest.raises(RuntimeError) as ei:
            claude_cli.parse(stdout)
        assert "secret_company_function" not in str(ei.value)
    assert "sha256=" in str(pytest.raises(RuntimeError, claude_cli.parse, secret).value)

    def leaky(prompt, model):
        raise RuntimeError(f"upstream said: {secret}")
    with pytest.raises(B.BridgeError) as ei:
        B.answer(bridge, "m", call=leaky)
    assert "secret_company_function" not in str(ei.value) and "secret_company_function" not in capsys.readouterr().out
    assert "RuntimeError" in str(ei.value)


def test_nonzero_exit_hides_stderr_but_keeps_hints(monkeypatch):
    monkeypatch.setattr(claude_cli.shutil, "which", lambda n: "claude")
    monkeypatch.setattr(claude_cli, "help_text", lambda exe: " ".join(claude_cli.ISOLATION_FLAGS
                                                                     + claude_cli.BASE_FLAGS))
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(
        cmd, 1, stdout="", stderr="429 rate limit while reading my_private_file.py"))
    with pytest.raises(claude_cli.ClaudeCallError) as ei:
        claude_cli.run_raw("p", "m", bare=False)
    assert "my_private_file" not in str(ei.value) and "rate limit" in str(ei.value)


def test_resume_drops_an_interrupted_last_line(bridge, capsys):
    B.answer(bridge, "m", call=mock_answerer([]))
    path = bridge / B.ANSWERS_RAW
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n" + lines[-1][:40], encoding="utf-8")     # cut mid-row
    calls = []
    B.answer(bridge, "m", call=mock_answerer(calls))
    assert len(calls) == 1                                        # only the cut row is sent again
    assert "incomplete last line" in capsys.readouterr().out
    assert len(raw_rows(bridge)) == len(QIDS) * len(CONFIGS)
    assert all(ln.startswith("{") and ln.endswith("}") for ln in path.read_text(encoding="utf-8").splitlines())


def test_a_damaged_middle_line_is_refused_not_dropped(bridge):
    B.answer(bridge, "m", call=mock_answerer([]))
    path = bridge / B.ANSWERS_RAW
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1][:30]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(B.BridgeError, match="not the last line"):
        B.answer(bridge, "m", call=mock_answerer([]))


def test_rows_are_written_with_one_write_and_fsync(bridge, monkeypatch):
    synced, atomic = [], []
    real, real_atomic = os.fsync, B._atomic_write
    monkeypatch.setattr(B.os, "fsync", lambda fd: (synced.append(fd), real(fd))[1])
    monkeypatch.setattr(B, "_atomic_write", lambda p, t: (atomic.append(p), real_atomic(p, t))[1])
    B.answer(bridge, "m", call=mock_answerer([]))
    assert len(synced) - len(atomic) == len(QIDS) * len(CONFIGS)       # one fsync per row, apart from the meta rewrites


def test_blind_codes_have_128_bits(judged):
    work, _ = judged
    key = json.loads((work / B.JUDGE_KEY).read_text(encoding="utf-8"))
    assert all(len(c) == 2 + 32 for c in key)


def test_cli_rejects_bad_worker_count_and_unknown_flag(capsys):
    for argv in (["answer", "w", "m", "--workers", "abc"], ["answer", "w", "m", "--workers", "0"],
                 ["probe", "m", "--nope"], []):
        with pytest.raises(SystemExit) as ei:
            B.main(argv)
        assert ei.value.code == 2
    a = B.build_parser().parse_args(["judge", "w", "m", "--workers", "3", "--no-bare"])
    assert a.workers == 3 and a.bare is False
    assert B.build_parser().parse_args(["answer", "w", "m"]).bare is None


# ── round 4 (CODE-A): atomic writes, safe errors, early config errors ────────

def test_interrupted_batch_keeps_finished_rows_and_resumes_the_rest(bridge):
    """The 4th call fails for good: the 3 rows written before it survive and only the rest is re-sent."""
    inner, state = mock_answerer([]), {"n": 0}

    def dies_on_fourth(prompt, model):
        state["n"] += 1
        if state["n"] >= 4:
            raise RuntimeError("down")
        return inner(prompt, model)
    with pytest.raises(B.BridgeError, match="failed"):
        B.answer(bridge, "m", call=dies_on_fourth)
    assert len(raw_rows(bridge)) == 3
    calls = []
    B.answer(bridge, "m", call=mock_answerer(calls))
    assert len(calls) == len(QIDS) * len(CONFIGS) - 3
    assert len(raw_rows(bridge)) == len(QIDS) * len(CONFIGS)


def test_repair_of_a_cut_file_is_atomic(bridge, monkeypatch):
    """If the process dies while the file is being cut back, the old file is still there whole."""
    B.answer(bridge, "m", call=mock_answerer([]))
    path = bridge / B.ANSWERS_RAW
    lines = path.read_text(encoding="utf-8").splitlines()
    cut = "\n".join(lines[:-1]) + "\n" + lines[-1][:40]
    path.write_text(cut, encoding="utf-8")

    def die(src, dst):
        raise OSError(13, "simulated crash during replace")
    monkeypatch.setattr(B.os, "replace", die)
    with pytest.raises(OSError):
        B._read_raw(path, repair=True)
    assert path.read_text(encoding="utf-8") == cut                       # untouched
    assert [p.name for p in bridge.iterdir() if ".tmp-" in p.name] == []  # no temp file left behind


def test_results_and_judge_key_are_written_atomically(judged, monkeypatch):
    work, _ = judged
    key_path = work / B.JUDGE_KEY
    before = key_path.read_text(encoding="utf-8")

    def die(src, dst):
        raise OSError(32, "simulated crash during replace")
    monkeypatch.setattr(B.os, "replace", die)
    with pytest.raises(OSError):
        B._atomic_write(key_path, "{}")
    assert key_path.read_text(encoding="utf-8") == before
    with pytest.raises(OSError):                                         # results/answers.jsonl, forced
        B._write_results(B.ANSWERS, [{"id": "X01", "config": "B0", "answer": "new"}], force=True)
    assert "new" not in B.ANSWERS.read_text(encoding="utf-8")
    assert not [p for p in B.ANSWERS.parent.iterdir() if ".tmp-" in p.name]


def test_failure_message_in_the_batch_error_hides_what_the_cli_said(bridge, capsys):
    secret = "def secret_company_function(): return 42"

    def leaky(prompt, model):
        raise ValueError(f"cannot parse: {secret}")           # not a RuntimeError: skips the retry wrapper
    with pytest.raises(B.BridgeError) as ei:
        B.answer(bridge, "m", call=leaky)
    assert "secret_company_function" not in str(ei.value) and "ValueError" in str(ei.value)
    assert "sha256=" in str(ei.value)


def test_safe_error_keeps_the_os_error_code_without_the_text():
    e = OSError(13, "denied for my_private_file.py")
    e.winerror = 32                                           # set by hand so this runs on every OS
    msg = B._safe_error(e)
    assert "errno=13" in msg and "winerror=32" in msg and "sha256=" in msg
    assert "my_private_file" not in msg and "denied" not in msg
    assert "winerror" not in B._safe_error(OSError(2, "x"))   # an OSError without one reports errno only


def test_bare_without_api_key_fails_before_any_process_starts(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(claude_cli.shutil, "which", lambda n: "claude")
    ran = []
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda *a, **k: ran.append(1))
    with pytest.raises(claude_cli.ClaudeConfigError, match="ANTHROPIC_API_KEY"):
        claude_cli.run_raw("p", "m", bare=True)
    assert ran == []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")             # with a key the same request is accepted
    monkeypatch.setattr(claude_cli, "help_text", lambda exe: " ".join(
        claude_cli.ISOLATION_FLAGS + claude_cli.BASE_FLAGS + ("--bare",)))
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(
        cmd, 0, stdout=json.dumps({"result": "ok"}), stderr=""))
    assert claude_cli.call("p", "m", bare=True).text == "ok"


@pytest.mark.parametrize("stderr", ["error: unknown option '--setting-sources'",
                                    "Error: Unrecognized argument --tools"])
def test_a_rejected_flag_is_a_config_error_and_is_not_retried(bridge, monkeypatch, stderr):
    monkeypatch.setattr(claude_cli.shutil, "which", lambda n: "claude")
    monkeypatch.setattr(claude_cli, "help_text", lambda exe: " ".join(claude_cli.ISOLATION_FLAGS
                                                                     + claude_cli.BASE_FLAGS))
    ran = []
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda cmd, **kw: (ran.append(1),
                        subprocess.CompletedProcess(cmd, 1, stdout="", stderr=stderr))[1])
    with pytest.raises(B.BridgeError):
        B.answer(bridge, "m", call=lambda p, m: claude_cli.call(p, m, bare=False))
    assert len(ran) == 1                                      # not 3 attempts
    with pytest.raises(claude_cli.ClaudeConfigError):
        claude_cli.run_raw("p", "m", bare=False)
    # a transient failure still goes through the retry wrapper and keeps only the fixed hint
    monkeypatch.setattr(claude_cli.subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(
        cmd, 1, stdout="", stderr="429 rate limit"))
    with pytest.raises(claude_cli.ClaudeCallError) as ei:
        claude_cli.run_raw("p", "m", bare=False)
    assert not isinstance(ei.value, claude_cli.ClaudeConfigError) and "rate limit" in str(ei.value)


def test_import_answers_prints_the_second_warning_under_its_own_label(bridge, monkeypatch, capsys):
    B.answer(bridge, "m", call=mock_answerer([]))
    seen = {}
    real = G.check

    def fake_check(answers, contexts, **kw):
        seen["questions"] = kw.get("questions")
        rep = real(answers, contexts, **kw)
        rep["question_alignment"] = {"run": True, "n_flagged": 1, "flagged_pairs": ["X02/B3"]}
        return rep
    monkeypatch.setattr(G, "check", fake_check)
    B.import_answers(bridge)
    out = capsys.readouterr().out
    assert seen["questions"] == {q: f"What does {q} do?" for q in QIDS}
    assert "second check" in out and "question_alignment" in out and "X02/B3" in out
    assert "false positives" in out and "not a gate" in out
    assert "look written from another context" not in out       # the first check found nothing here
