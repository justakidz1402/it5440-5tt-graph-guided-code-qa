"""Tests for the HAFC pilot support: JSONL log, ratings, summary/export, the local web
page and the incremental embedding index. No Ollama, no Claude, no HAFT code needed:
retrieval, LLM and embeddings are replaced by fakes.

Run: python -m pytest -q tests/test_pilot.py
"""
from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config as C  # noqa: E402
import pilot as P  # noqa: E402
import units as U  # noqa: E402

SECRET = "SECRET_CODE_LINE = 42  # must never reach the log"


def _unit(i: int, text: str | None = None, file: str = "src/m.py") -> U.Unit:
    return U.Unit(uid=f"n{i}", file=file, start=10 * i + 1, end=10 * i + 5,
                  text=text if text is not None else f"def f{i}():\n    {SECRET}",
                  kind="symbol", key=f"{file}::f{i}")


def _fake_retrieve(question):
    return [_unit(1), _unit(2)]


def _fake_generate(prompt):
    assert SECRET in prompt            # the LLM does see the code ...
    return "f1 calls f2.", "fake-llm"


def _ask(tmp_path, **kw):
    kw.setdefault("log_path", tmp_path / "log.jsonl")
    return P.answer_question("Who calls f2?", "B3", user="U1", retrieve=_fake_retrieve,
                             generate_fn=_fake_generate, **kw)


# ── participant code ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("ok", ["U1", "u7", " U12 "])
def test_check_user_accepts_anonymous_codes(ok):
    assert P.check_user(ok) == ok.strip().upper()


@pytest.mark.parametrize("bad", ["Nguyen Van A", "a@b.com", "U", "U1234", "1", "P" + "1", "P" + "12"])
def test_check_user_rejects_names_and_emails(bad):
    with pytest.raises(ValueError):
        P.check_user(bad)


def test_unset_user_is_explicit():
    assert P.check_user(None) == P.UNSET_USER == P.check_user("U?")


# ── turn log ─────────────────────────────────────────────────────────────────

def test_turn_is_logged_with_locations_but_no_code(tmp_path):
    res = _ask(tmp_path)
    raw = (tmp_path / "log.jsonl").read_text(encoding="utf-8")
    assert SECRET not in raw and "def f1" not in raw     # ... but the log never does
    (rec,) = P.read_log(tmp_path / "log.jsonl")
    assert rec["event"] == "turn" and rec["turn_id"] == res["turn_id"]
    assert rec["user"] == "U1" and rec["config"] == "B3" and rec["model"] == "fake-llm"
    assert rec["question"] == "Who calls f2?"
    assert rec["evidence"] == [{"file": "src/m.py", "start": 11, "end": 15, "symbol": "f1"},
                               {"file": "src/m.py", "start": 21, "end": 25, "symbol": "f2"}]
    assert "answer" not in rec and rec["answer_chars"] == len("f1 calls f2.")
    assert len(rec["answer_sha256"]) == 64
    assert rec["total_s"] == pytest.approx(rec["retrieval_s"] + rec["answer_s"], abs=0.002)
    assert rec["ts"][:4].isdigit() and "T" in rec["ts"]
    assert res["answer"] == "f1 calls f2."


def test_answer_text_is_logged_only_on_request(tmp_path):
    _ask(tmp_path, log_answer=True)
    (rec,) = P.read_log(tmp_path / "log.jsonl")
    assert rec["answer"] == "f1 calls f2."


def test_no_log_writes_nothing(tmp_path):
    _ask(tmp_path, log_path=None)
    assert not list(tmp_path.iterdir())


def test_llm_failure_is_logged_then_raised(tmp_path):
    def boom(prompt):
        raise ConnectionError("ollama down")
    with pytest.raises(RuntimeError, match="ollama down"):
        P.answer_question("q", "B3", user="U2", retrieve=_fake_retrieve, generate_fn=boom,
                          log_path=tmp_path / "log.jsonl")
    (rec,) = P.read_log(tmp_path / "log.jsonl")
    assert "ConnectionError" in rec["error"] and rec["answer_chars"] == 0


def test_log_path_from_environment(tmp_path, monkeypatch):
    import importlib
    monkeypatch.setenv("EXP_PILOT_LOG", str(tmp_path / "x" / "p.jsonl"))
    try:
        assert importlib.reload(P).LOG_PATH == (tmp_path / "x" / "p.jsonl").resolve()
    finally:
        monkeypatch.delenv("EXP_PILOT_LOG")
        importlib.reload(P)


# ── ratings, summary, export ─────────────────────────────────────────────────

def test_rating_validation():
    tid = "0123456789ab"
    with pytest.raises(ValueError):
        P.make_rating(tid, user="U1", useful=3)
    with pytest.raises(ValueError):
        P.make_rating(tid, user="U1", correctness="maybe")
    with pytest.raises(ValueError):
        P.make_rating(tid, user="U1", saved_time="yes")
    with pytest.raises(ValueError):
        P.make_rating(tid, user="U1", saved_minutes=-1)
    with pytest.raises(ValueError):
        P.make_rating("../etc", user="U1", useful=1)


def test_summary_and_export(tmp_path):
    log = tmp_path / "log.jsonl"
    t1, t2, t3 = (_ask(tmp_path)["turn_id"] for _ in range(3))
    P.rate_turn(t1, user="U1", log_path=log, useful=2, correctness="dung", saved_time="co", saved_minutes=10)
    P.rate_turn(t2, user="U1", log_path=log, useful=0, correctness="gay_hieu_lam", note="sai hàm")
    P.rate_turn(t2, user="U1", log_path=log, saved_time="khong")       # later line adds a field
    s = P.summarize(P.read_log(log))
    assert s["turns"] == 3 and s["errors"] == 0 and s["users"] == ["U1"]
    assert s["rated_correctness"] == 2                                  # t3 not rated
    assert s["share_correct"] == 0.5 and s["share_misleading"] == 0.5
    assert s["mean_useful_0_2"] == 1.0 and s["saved_time_yes"] == 1
    assert s["rated_saved_time"] == 2 and s["share_saved_time_yes"] == 0.5      # t1 "co", t2 "khong"
    assert s["saved_minutes_total"] == 10.0 and s["saved_minutes_reported_by"] == 1
    assert s["wrong_or_misleading_turn_ids"] == [t2]

    out = tmp_path / "out.jsonl"
    assert P.export(log, out, drop_questions=True) == 3
    rows = {r["turn_id"]: r for r in map(json.loads, out.read_text(encoding="utf-8").splitlines())}
    assert rows[t2]["correctness"] == "gay_hieu_lam" and rows[t2]["saved_time"] == "khong"
    assert "note" not in rows[t2] and rows[t1]["question"] == ""      # --drop-questions drops notes too
    assert "useful" not in rows[t3]


def test_corrupt_log_line_is_reported(tmp_path):
    log = tmp_path / "log.jsonl"
    log.write_text('{"event": "turn"\n', encoding="utf-8")
    with pytest.raises(ValueError, match=":1:"):
        P.read_log(log)


# ── ask.py CLI ───────────────────────────────────────────────────────────────

def test_ask_cli_logs_with_user_code(tmp_path, monkeypatch, capsys):
    import ask
    real = P.answer_question
    monkeypatch.setattr(P, "answer_question", lambda q, cfg, **kw: real(
        q, cfg, retrieve=_fake_retrieve, generate_fn=_fake_generate, **kw))
    log = tmp_path / "log.jsonl"
    ask.main(["--user", "u3", "--log", str(log), "--config", "B1f", "Who", "calls", "f2?"])
    (rec,) = P.read_log(log)
    assert rec["user"] == "U3" and rec["config"] == "B1f" and rec["question"] == "Who calls f2?"
    out = capsys.readouterr().out
    assert "src/m.py:11-15  f1" in out and "f1 calls f2." in out


def test_ask_cli_rejects_a_name_as_user(tmp_path):
    import ask
    with pytest.raises(SystemExit):
        ask.main(["--user", "Anh", "--log", str(tmp_path / "l.jsonl"), "q"])


def test_ask_cli_interactive_rating(tmp_path, monkeypatch):
    import ask
    real = P.answer_question
    monkeypatch.setattr(P, "answer_question", lambda q, cfg, **kw: real(
        q, cfg, retrieve=_fake_retrieve, generate_fn=_fake_generate, **kw))
    answers = iter(["Who calls f2?", "m", "1", "c", "5", "thiếu caller", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    log = tmp_path / "log.jsonl"
    ask.main(["--user", "U4", "--log", str(log)])
    turn, rating = P.read_log(log)
    assert rating["event"] == "rating" and rating["turn_id"] == turn["turn_id"]
    assert (rating["correctness"], rating["useful"], rating["saved_time"], rating["saved_minutes"]) == \
        ("dung_mot_phan", 1, "co", 5.0)
    assert rating["note"] == "thiếu caller" and rating["user"] == "U4"


# ── local web page ───────────────────────────────────────────────────────────

@pytest.fixture
def web(tmp_path):
    import pilot_web as W
    log = tmp_path / "log.jsonl"
    fake = lambda q, cfg, **kw: P.answer_question(q, cfg, retrieve=_fake_retrieve,  # noqa: E731
                                                  generate_fn=_fake_generate, **kw)
    app = W.PilotApp("U5", log, answer_fn=fake)
    srv = W.make_server(app, port=0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}", log
    srv.shutdown()
    srv.server_close()


def _post(url, body, token=None, host=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    if token:
        req.add_header("X-Pilot-Token", token)
    if host:
        req.add_header("Host", host)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_web_page_ask_and_rate(web):
    app, base, log = web
    with urllib.request.urlopen(base + "/", timeout=10) as r:
        html = r.read().decode("utf-8")
    assert app.token in html and "U5" in html
    st, j = _post(base + "/api/ask", {"question": "Who calls f2?", "config": "B3"}, app.token)
    assert st == 200 and j["answer"] == "f1 calls f2." and j["evidence"][0]["symbol"] == "f1"
    st, r = _post(base + "/api/rate", {"turn_id": j["turn_id"], "useful": 2, "correctness": "dung",
                                       "saved_time": "co", "saved_minutes": 3, "note": ""}, app.token)
    assert st == 200
    turn, rating = P.read_log(log)
    assert turn["user"] == rating["user"] == "U5" and rating["useful"] == 2
    assert SECRET not in log.read_text(encoding="utf-8")


def test_web_rejects_missing_token_foreign_host_and_claude(web):
    app, base, log = web
    assert _post(base + "/api/ask", {"question": "q"})[0] == 403
    assert _post(base + "/api/ask", {"question": "q"}, app.token, host="evil.example")[0] == 403
    st, j = _post(base + "/api/ask", {"question": "q", "claude": True}, app.token)
    assert st == 403 and "allow-claude" in j["error"]
    assert _post(base + "/api/ask", {"question": "q", "config": "B9"}, app.token)[0] == 400
    assert _post(base + "/api/rate", {"turn_id": "0123456789ab", "useful": 7}, app.token)[0] == 400
    assert not log.exists()


# ── incremental index ────────────────────────────────────────────────────────

class FakeEmbed:
    """Deterministic 'embedding' of a text; records how many texts it was asked for."""

    def __init__(self):
        self.calls = 0

    def __call__(self, texts):
        import hashlib
        self.calls += len(texts)
        out = []
        for t in texts:
            seed = int.from_bytes(hashlib.sha256(t.encode()).digest()[:4], "little")
            v = np.random.default_rng(seed).normal(size=8).astype(np.float32)
            out.append(v / np.linalg.norm(v))
        return np.vstack(out)


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "CACHE_DIR", tmp_path / "cache")
    return tmp_path / "cache"


def test_incremental_index_embeds_only_changed_units(cache):
    emb = FakeEmbed()
    items = [_unit(i, f"def f{i}(): return {i}") for i in range(10)]
    st = P.update_index("symbols", items, embed_fn=emb)
    assert (st["embedded"], st["reused"], emb.calls) == (10, 0, 10)

    st = P.update_index("symbols", items, embed_fn=emb)              # nothing changed
    assert (st["embedded"], st["reused"], emb.calls) == (0, 10, 10)

    changed = list(items)
    changed[3] = _unit(3, "def f3(): return 'edited'")                 # one edit ...
    changed.append(_unit(10, "def f10(): pass"))                       # ... one new unit
    del changed[0]                                                     # ... one deleted
    st = P.update_index("symbols", changed, embed_fn=emb)
    assert (st["embedded"], st["reused"], st["dropped"], st["total"]) == (2, 8, 2, 10)
    assert emb.calls == 12

    mat = np.load(cache / st["matrix"])
    assert mat.shape == (10, 8)
    assert np.allclose(mat, FakeEmbed()([u.render() for u in changed]))   # same as a full rebuild


def test_incremental_matrix_is_what_retrievers_load(cache, monkeypatch):
    import retrievers as R
    items = tuple(_unit(i, f"def g{i}(): pass") for i in range(4))
    P.update_index("symbols", items, embed_fn=FakeEmbed())

    def no_embed(*a, **k):
        raise AssertionError("retrievers must reuse the matrix written by update_index")
    monkeypatch.setattr(R, "embed_texts", no_embed)
    mat = R._cached_matrix("symbols", items)                           # same file name, no re-embed
    assert mat.shape == (4, 8)
    assert P.matrix_cache_path("symbols", items).exists()


def test_incremental_index_bootstraps_from_full_cache(cache):
    items = [_unit(i, f"def h{i}(): pass") for i in range(5)]
    full = P.matrix_cache_path("symbols", items)
    full.parent.mkdir(parents=True)
    np.save(full, FakeEmbed()([u.render() for u in items]))            # the study's existing cache
    emb = FakeEmbed()
    st = P.update_index("symbols", items, embed_fn=emb)
    assert (st["embedded"], st["reused"], emb.calls) == (0, 5, 0)


def test_unit_hash_depends_on_model_and_text():
    a, b = _unit(1, "x"), _unit(1, "y")
    assert P.unit_hash(a, "m1") != P.unit_hash(b, "m1")
    assert P.unit_hash(a, "m1") != P.unit_hash(a, "m2")
    assert P.unit_hash(a, "m1") == P.unit_hash(_unit(1, "x"), "m1")


# ── PK2 additions: retrieval errors, unknown turn_id, notes, defaults ────────

def test_retrieval_failure_is_logged_then_raised(tmp_path):
    def broken(question):
        raise OSError("index missing")
    with pytest.raises(RuntimeError, match="index missing"):
        P.answer_question("q", "B1f", user="U2", retrieve=broken, generate_fn=_fake_generate,
                          log_path=tmp_path / "log.jsonl")
    (rec,) = P.read_log(tmp_path / "log.jsonl")
    assert rec["error"].startswith("OSError") and rec["evidence"] == [] and rec["answer_chars"] == 0


def test_error_log_keeps_type_length_hash_only(tmp_path):
    secret_msg = "model said: " + SECRET + " " + "x" * 1000
    def boom(prompt):
        raise RuntimeError(secret_msg)
    with pytest.raises(RuntimeError) as ei:
        P.answer_question("q", "B1f", user="U2", retrieve=_fake_retrieve, generate_fn=boom,
                          log_path=tmp_path / "log.jsonl")
    assert len(str(ei.value)) <= len("RuntimeError: ") + P.ERROR_CHARS     # local console, truncated
    (rec,) = P.read_log(tmp_path / "log.jsonl")
    assert rec["error"].startswith("RuntimeError (len=%d, sha=" % len(secret_msg))
    assert SECRET not in rec["error"] and "model said" not in rec["error"] and len(rec["error"]) < 60


def test_export_drop_questions_drops_error(tmp_path):
    log = tmp_path / "log.jsonl"
    def boom(prompt):
        raise RuntimeError("quoted code: def secret(): pass")
    with pytest.raises(RuntimeError):
        P.answer_question("q", "B1f", user="U2", retrieve=_fake_retrieve, generate_fn=boom, log_path=log)
    _ask(tmp_path)
    out = tmp_path / "e.jsonl"
    P.export(log, out)
    assert any("error" in json.loads(l) for l in out.read_text(encoding="utf-8").splitlines())
    P.export(log, out, drop_questions=True)
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert rows and all("error" not in r and r["question"] == "" for r in rows)


def test_saved_minutes_only_counted_with_saved_time_yes(tmp_path):
    log = tmp_path / "log.jsonl"
    t1, t2, t3, t4 = (_ask(tmp_path)["turn_id"] for _ in range(4))
    P.rate_turn(t1, user="U1", log_path=log, saved_time="co", saved_minutes=10)
    P.rate_turn(t2, user="U1", log_path=log, saved_time="khong", saved_minutes=30)
    P.rate_turn(t3, user="U1", log_path=log, saved_time="khong_ro", saved_minutes=20)
    P.rate_turn(t4, user="U1", log_path=log, saved_minutes=5)             # no saved_time answer
    s = P.summarize(P.read_log(log))
    assert s["saved_minutes_total"] == 10.0 and s["saved_minutes_reported_by"] == 1
    assert s["saved_time_yes"] == 1 and s["rated_saved_time"] == 3


def test_empty_rating_value_does_not_clear_earlier_rating(tmp_path):
    log = tmp_path / "log.jsonl"
    t = _ask(tmp_path)["turn_id"]
    P.rate_turn(t, user="U1", log_path=log, correctness="dung", note="ok")
    P.rate_turn(t, user="U1", log_path=log, correctness=None, note="")
    (row,) = P.joined_turns(P.read_log(log))
    assert row["correctness"] == "dung" and row["note"] == "ok"


def test_docs_and_docstrings_have_no_stale_text():
    root = Path(__file__).resolve().parents[1]
    for rel in ("pilot.py", "pilot_web.py", "ask.py", "docs/HUONG-DAN-HAFC.md"):
        text = (root / rel).read_text(encoding="utf-8")
        for bad in ("..\\" + ".venv", "../.venv", "pilot-P", "never code", "mọi công cụ của Claude bị tắt"):
            assert bad not in text, (rel, bad)


def test_rate_turn_rejects_unknown_turn_id(tmp_path):
    log = tmp_path / "log.jsonl"
    tid = _ask(tmp_path)["turn_id"]
    with pytest.raises(ValueError, match="không có trong nhật ký"):
        P.rate_turn("0123456789ab", user="U1", log_path=log, useful=1)
    with pytest.raises(ValueError):
        P.rate_turn("0123456789ab", user="U1", log_path=tmp_path / "missing.jsonl", useful=1)
    P.rate_turn(tid, user="U1", log_path=log, useful=1)
    assert len(P.read_log(log)) == 2


def test_export_drops_notes_without_dropping_questions(tmp_path):
    log = tmp_path / "log.jsonl"
    tid = _ask(tmp_path)["turn_id"]
    P.rate_turn(tid, user="U1", log_path=log, useful=1, note="chứa ghi chú riêng")
    out = tmp_path / "o.jsonl"
    P.export(log, out, drop_notes=True)
    (row,) = map(json.loads, out.read_text(encoding="utf-8").splitlines())
    assert "note" not in row and row["question"] == "Who calls f2?"
    P.export(log, out)
    (row,) = map(json.loads, out.read_text(encoding="utf-8").splitlines())
    assert row["note"] == "chứa ghi chú riêng"


def test_user_code_is_u_not_p():
    assert P.USER_RE.match("U9") and P.UNSET_USER == "U?"
    for bad in ("P" + "9", "P" + "?", "p" + "1"):
        with pytest.raises(ValueError):
            P.check_user(bad)


def test_default_config_is_b1f_and_b3_only_by_flag(web):
    import pilot_web as W
    assert P.DEFAULT_CONFIG == "B1f" and W.CONFIG_NAMES[0] == "B1f"
    app, base, log = web
    st, j = _post(base + "/api/ask", {"question": "q"}, app.token)
    assert st == 200 and j["config"] == "B1f"
    st, j = _post(base + "/api/ask", {"question": "q", "config": "B3"}, app.token)
    assert st == 200 and j["config"] == "B3"


def test_web_rate_unknown_turn_is_400(web):
    app, base, log = web
    assert _post(base + "/api/rate", {"turn_id": "0123456789ab", "useful": 1}, app.token)[0] == 400


def test_summarize_rated_saved_time_denominator(tmp_path):
    log = tmp_path / "log.jsonl"
    ids = [_ask(tmp_path)["turn_id"] for _ in range(4)]
    P.rate_turn(ids[0], user="U1", log_path=log, saved_time="co")
    P.rate_turn(ids[1], user="U1", log_path=log, saved_time="khong_ro")
    s = P.summarize(P.read_log(log))
    assert (s["rated_saved_time"], s["saved_time_yes"], s["share_saved_time_yes"]) == (2, 1, 0.5)


def test_index_write_is_atomic(cache, monkeypatch):
    import os as _os
    items = [_unit(i, f"def a{i}(): pass") for i in range(3)]
    P.update_index("symbols", items, embed_fn=FakeEmbed())
    assert not list(cache.glob("*.tmp"))
    good = {p.name: p.read_bytes() for p in cache.iterdir()}

    def die(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(_os, "replace", die)
    items2 = items + [_unit(9, "def new(): pass")]
    with pytest.raises(OSError):
        P.update_index("symbols", items2, embed_fn=FakeEmbed())
    for name, data in good.items():                      # existing files are untouched
        assert (cache / name).read_bytes() == data


def test_claude_generate_records_model_reported(monkeypatch):
    import ask
    import claude_cli
    monkeypatch.setattr(ask, "CLAUDE_MODEL", "declared-name")
    monkeypatch.setattr(claude_cli, "call", lambda prompt, model: claude_cli.ClaudeReply(
        text="ans", model_reported=["claude-x"]))
    assert P._claude_generate("p") == ("ans", "claude:claude-x")
    monkeypatch.setattr(claude_cli, "call", lambda prompt, model: claude_cli.ClaudeReply(
        text="ans", model_reported=None))
    assert "declared-name" in P._claude_generate("p")[1]


def test_claude_requires_model(monkeypatch):
    import ask
    monkeypatch.setattr(ask, "CLAUDE_MODEL", None)
    with pytest.raises(RuntimeError, match="EXP_CLAUDE_MODEL"):
        ask.generate_claude("p")
    with pytest.raises(SystemExit):
        ask.main(["--claude", "--no-log", "q"])


def test_ask_cli_survives_retrieval_error(tmp_path, monkeypatch, capsys):
    import ask
    real = P.answer_question

    def broken(q):
        raise OSError("no index")
    monkeypatch.setattr(P, "answer_question", lambda q, cfg, **kw: real(
        q, cfg, retrieve=broken, generate_fn=_fake_generate, **kw))
    answers = iter(["q1", "q2", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    ask.main(["--user", "U1", "--log", str(tmp_path / "l.jsonl")])
    assert len(P.read_log(tmp_path / "l.jsonl")) == 2 and "[lỗi]" in capsys.readouterr().out


def test_web_port_busy_message(monkeypatch):
    import socket
    import pilot_web as W
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    port = s.getsockname()[1]
    try:
        with pytest.raises(SystemExit, match="--port"):
            W.main(["--user", "U1", "--port", str(port), "--no-browser"])
    finally:
        s.close()


# ── round 4 (CODE-A): the web error body carries no message text ─────────────

def test_web_500_returns_type_length_hash_only(tmp_path):
    import pilot_web as W

    def boom(q, cfg, **kw):
        raise RuntimeError("model said: " + SECRET)
    app = W.PilotApp("U6", tmp_path / "log.jsonl", answer_fn=boom)
    srv = W.make_server(app, port=0)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        st, j = _post(f"http://127.0.0.1:{srv.server_address[1]}/api/ask", {"question": "q"}, app.token)
    finally:
        srv.shutdown()
        srv.server_close()
    assert st == 500
    assert j["error"].startswith("RuntimeError (len=") and "sha=" in j["error"]
    assert SECRET not in j["error"] and "model said" not in j["error"]
