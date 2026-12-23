"""Let Claude replace the Ollama answer and judge models, one isolated call per prompt.

The prompts are the same ANSWER_PROMPT / JUDGE_PROMPT used by run.py; only the
model that fills them changes. Each prompt is sent in its own `claude -p` process
with built-in tools, MCP servers, slash commands, settings sources and session
persistence disabled, a fixed system prompt and an empty temp cwd (claude_cli.py).
That removes the repo and earlier prompts as sources, but it is a reduction, not a
proof: the CLI may still load what those flags do not name (see claude_cli.py; run
`probe` to see what a call can still see). Temperature and seed cannot be set. The (question,
config) key of every row is written by this script from the same loop variable
that built the prompt, never by the model.

    python claude_bridge.py answer         WORKDIR MODEL [--workers N] [--bare | --no-bare]
    python claude_bridge.py import-answers WORKDIR
    python claude_bridge.py judge          WORKDIR MODEL [--workers N] [--bare | --no-bare]  # blinded
    python claude_bridge.py import-judge   WORKDIR
    python claude_bridge.py rescore-judge  WORKDIR   (re-parse saved judge replies; no model call)
    python claude_bridge.py probe          MODEL [--out DIR] [--sanitize]  # one prompt, no HAFC code

--bare / --no-bare set the CLI's --bare flag explicitly; without either, --bare is added
only when ANTHROPIC_API_KEY is set, a warning is printed, and the resolved setting is
written to claude_run_meta.json. Only `answer` and `judge` write the call settings (CLI
version, flags, bare) to that file; `import-*` add the models seen and leave the rest, so
the file always describes the process that generated the rows, not the one that imported them.

import-* also take --force (overwrite results/answers.jsonl|judge.jsonl; the old file
is kept as *.bak-<time>) and --allow-missing-model-report (accept rows whose CLI reply
named no model; a warning is printed).

answer   -> WORKDIR/answers_raw.jsonl
            {"id", "config", "context_hash", "prompt_hash", "model", "model_reported",
             "answer", "answer_sha256", "gen_s"}   (one row per prompt, resumable)
            WORKDIR/claude_run_meta.json            (CLI version, flags, models seen; copied to results/)
judge    -> WORKDIR/judge_key.json  {"r_..": {"id", "config", "answer_hash"}}  (private)
            WORKDIR/judge_raw.jsonl {"code", "answer_hash", "judge_model", "model_reported",
                                     "score", "raw"}   (answer_hash echoed from the prompt item)

Rows are appended with one write + fsync each; on resume a last line that does not parse
(an interrupted write) is dropped with a warning and the file is cut back to the last
complete row.

import-answers rebuilds context and prompt from results/retrieval.jsonl for the
row's own (question, config) and refuses the whole import if any stored
context_hash / prompt_hash differs, or if answer_sha256 does not match the answer
text. answer_sha256 is stored on the same row as the answer, so it detects an accidental
edit or swap of the text (a row copied from another file, a hand edit); it is not a
defence against someone who rewrites both fields.
It also prints a grounding warning (grounding.check) for answers that look written
from another context; that is only a warning. import-judge refuses a row whose echoed answer_hash differs from the key
or from the current results/answers.jsonl answer of the pair the code maps to.

The older batch flow (answer_XX.out.json written by a subagent that chose the
keys itself) let answers land under the wrong key and is no longer accepted.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import random
import secrets
import shutil
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

import claude_cli
import grounding
import units as U
from run import (ANSWER_PROMPT, ANSWERS, JUDGE, JUDGE_PROMPT, RETRIEVAL, _units_by_uid,
                 expected_pairs, load_questions, read_jsonl, text_hash)

ANSWERS_RAW = "answers_raw.jsonl"
JUDGE_RAW = "judge_raw.jsonl"
JUDGE_KEY = "judge_key.json"
RUN_META = "claude_run_meta.json"
ATTEMPTS = 3                       # calls per prompt before the batch is stopped
BACKOFF_S = (5, 20)                # waits before attempt 2 and 3

Caller = Callable[[str, str], claude_cli.ClaudeReply]


class BridgeError(ValueError):
    """An import was refused: nothing was written to results/."""


# ── shared helpers ───────────────────────────────────────────────────────────

def _refuse_legacy(work: Path) -> None:
    legacy = sorted(p.name for p in work.glob("*_[0-9][0-9].out.json"))
    if legacy:
        raise BridgeError(f"{work} holds batch outputs from the old subagent flow ({legacy[:3]}); "
                          "their keys were chosen by the agent and cannot be trusted - regenerate "
                          "with `claude_bridge.py answer` / `judge`")


def _sleep(seconds: float) -> None:           # a module-level hook so tests need not wait
    time.sleep(seconds)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _safe_error(e: BaseException) -> str:
    """Describe a failure without printing what the model or the CLI said: ClaudeCallError
    and ClaudeConfigError messages are fixed text built by claude_cli (flag names, redacted
    stderr); anything else is reduced to its type, length and hash (OSError also keeps its codes)."""
    if isinstance(e, (claude_cli.ClaudeCallError, claude_cli.ClaudeConfigError)):
        return str(e)
    if isinstance(e, OSError):                    # the Windows error number tells a sharing violation
        codes = [f"errno={e.errno}"] if e.errno is not None else []      # from a missing file
        if getattr(e, "winerror", None) is not None:
            codes.append(f"winerror={e.winerror}")
        return f"{type(e).__name__} ({' '.join(codes + [claude_cli.redact(str(e))])})"
    return f"{type(e).__name__} ({claude_cli.redact(str(e))})"


def _with_retry(call: Caller, prompt: str, model: str, label: str) -> claude_cli.ClaudeReply:
    """Up to ATTEMPTS tries with growing waits for transient failures (non-zero exit,
    timeout). A missing CLI or unsupported flag (ClaudeConfigError) is not retried."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call(prompt, model)
        except claude_cli.ClaudeConfigError:
            raise
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            why = _safe_error(e)
            if attempt == ATTEMPTS:
                raise claude_cli.ClaudeCallError(f"{label}: failed after {ATTEMPTS} attempts: {why}") from e
            wait = BACKOFF_S[min(attempt - 1, len(BACKOFF_S) - 1)]
            print(f"[retry] {label}: attempt {attempt} failed ({why}); waiting {wait}s", flush=True)
            _sleep(wait)
    raise AssertionError("unreachable")


def _atomic_write(path: Path, text: str) -> None:
    """Write `text` to a temp file in the same folder, fsync it, then os.replace it onto `path`,
    so an interrupt leaves either the old file or the new one, never half of a rewrite."""
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}-{threading.get_ident()}")
    try:
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _append_durable(path: Path, data: bytes) -> None:
    """One write call, then flush and fsync, so an interrupt leaves at most one partial last line."""
    with path.open("ab") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def _run_calls(todo: list, make_row: Callable[[object], dict], out: Path, workers: int,
               label: Callable[[object], str] = str) -> None:
    """Run make_row for every item (each one isolated claude -p call) and append the
    rows to `out` as they finish, so an interrupted run can be resumed. The first
    item that still fails after its retries stops the batch (queued items are
    cancelled) and raises BridgeError naming it; finished rows stay in `out`."""
    lock = threading.Lock()
    done = 0

    def one(item) -> None:
        nonlocal done
        try:
            row = make_row(item)
        except Exception as e:
            raise BridgeError(f"{label(item)} failed: {_safe_error(e)}; rows already written stay in {out.name}, "
                              "re-run the same command to resume") from e
        data = (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
        with lock:
            _append_durable(out, data)
            done += 1
            print(f"[{out.stem}] {done}/{len(todo)}", flush=True)

    if workers <= 1:
        for item in todo:
            one(item)
        return
    ex = ThreadPoolExecutor(max_workers=workers)
    try:
        for fut in [ex.submit(one, it) for it in todo]:
            fut.result()
    except BaseException:
        ex.shutdown(wait=True, cancel_futures=True)
        raise
    ex.shutdown(wait=True)


def _read_raw(path: Path, repair: bool = False) -> list[dict]:
    """Rows of a *_raw.jsonl file. A last line that does not parse is the trace of an
    interrupted write: it is dropped with a warning (repair=True also cuts the file back
    to the last complete row so the next append starts on a fresh line). A bad line in
    the middle is not an interruption and is refused."""
    if not path.exists():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip()]
    rows: list[dict] = []
    for i, ln in enumerate(lines):
        try:
            rows.append(json.loads(ln))
        except json.JSONDecodeError as e:
            if i != len(lines) - 1:
                raise BridgeError(f"{path.name}: line {i + 1} is not valid JSON and is not the last "
                                  "line; the file is damaged, start a fresh WORKDIR") from e
            print(f"[warning] {path.name}: dropped an incomplete last line ({len(ln)} chars; "
                  "interrupted write); that prompt will be sent again", flush=True)
            if repair:
                _atomic_write(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return rows


def _write_results(path: Path, rows: list[dict], force: bool) -> None:
    """Write results/answers.jsonl|judge.jsonl; never silently replace an existing one."""
    if path.exists():
        if not force:
            raise BridgeError(f"{path} already exists; refusing to overwrite (use --force; the old "
                              "file is then kept as a .bak copy)")
        bak = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, bak)
        print(f"[backup] {path.name} -> {bak.name}")
    _atomic_write(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def _check_model_report(rows: list[dict], key, problems: list[str], allow_missing: bool) -> None:
    """rows' model_reported (what the CLI says answered) must be present."""
    missing = [key(r) for r in rows if not r.get("model_reported")]
    if not missing:
        return
    msg = f"{len(missing)} rows have no model_reported (CLI did not name the model), e.g. {missing[:3]}"
    if allow_missing:
        print(f"[warning] {msg}; accepted because of --allow-missing-model-report")
    else:
        problems.append(msg + "; use --allow-missing-model-report only if you accept an unverified model name")


# ── run metadata ─────────────────────────────────────────────────────────────

def _load_meta(work: Path) -> dict:
    path = work / RUN_META
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_meta(work: Path, meta: dict) -> None:
    _atomic_write(work / RUN_META, json.dumps(meta, indent=1, ensure_ascii=False))


_CALL_SETTINGS = ("cli_version", "flags", "bare", "isolate", "model")


def _update_meta(work: Path, phase: str, model: str, *, bare: bool | None = None,
                 reported: list[str] | None = None) -> dict:
    """Record the settings of a GENERATING run (answer / judge). import-* must not call
    this: they run later, possibly in another environment, and would overwrite what the
    rows were really generated with (see _note_models_seen)."""
    meta = _load_meta(work)
    version = claude_cli.cli_version()
    ph = meta.setdefault("phases", {}).setdefault(phase, {})
    now = dict(claude_cli.describe(model, bare=bare), cli_version=version, model=model)
    before = {k: ph[k] for k in _CALL_SETTINGS if k in ph}
    changed = {k: [before[k], now[k]] for k in before if before[k] != now.get(k)}
    if changed:
        meta.setdefault("changed_between_runs", []).append({"phase": phase, "changed": changed})
        print(f"[warning] {phase}: call settings differ from the earlier run of this WORKDIR "
              f"({sorted(changed)}); both are kept in claude_run_meta.json", flush=True)
    meta["cli_version"] = version
    meta["note"] = claude_cli.NOT_CONTROLLED + ": manifest TEMPERATURE/SEED do not apply to Claude rows"
    ph.update(now)
    if reported is not None:
        ph["model_reported_seen"] = reported
    _save_meta(work, meta)
    return meta


def _note_models_seen(work: Path, phase: str, reported: list[str]) -> dict:
    """Used by import-*: add the model ids seen in the imported rows; leave every call setting alone."""
    meta = _load_meta(work)
    if "cli_version" not in meta:
        meta["note"] = ("no generation record found in this WORKDIR when the rows were imported; "
                        "call settings are unknown")
    meta.setdefault("phases", {}).setdefault(phase, {})["model_reported_seen"] = reported
    _save_meta(work, meta)
    return meta


def _caller(bare: bool | None) -> Caller:
    """The real caller with `bare` resolved once, so every call of a run uses the same flags."""
    resolved = claude_cli.bare_wanted(bare)
    if bare is None and resolved:
        print("[warning] --bare was switched on automatically because ANTHROPIC_API_KEY is set; "
              "pass --no-bare to decide yourself. The setting is recorded in claude_run_meta.json.",
              flush=True)
    return lambda prompt, model: claude_cli.call(prompt, model, bare=resolved)


def _copy_meta(work: Path, dest_dir: Path) -> None:
    src = work / RUN_META
    if src.exists():
        shutil.copy2(src, dest_dir / RUN_META)


def _models_seen(rows: list[dict]) -> list[str]:
    return sorted({m for r in rows for m in (r.get("model_reported") or [])})


# ── answers ──────────────────────────────────────────────────────────────────

def answer_items() -> dict[tuple[str, str], dict]:
    """(question, config) -> prompt, context and the hashes of exactly what is sent."""
    qs = {q["id"]: q for q in load_questions()}
    rows = read_jsonl(RETRIEVAL)
    if {(r["id"], r["config"]) for r in rows} != expected_pairs(qs):
        raise BridgeError("retrieval.jsonl must cover every question/config pair; run retrieve first")
    lookup = _units_by_uid()
    items = {}
    for r in rows:
        context = U.render_context([lookup[u] for u in r["packed"]])
        prompt = ANSWER_PROMPT.format(context=context, question=qs[r["id"]]["question"])
        items[(r["id"], r["config"])] = {"id": r["id"], "config": r["config"], "prompt": prompt,
                                         "context": context,
                                         "context_hash": text_hash(context),
                                         "prompt_hash": text_hash(prompt)}
    return items


def answer(work: Path, model: str, workers: int = 1, call: Caller | None = None,
           bare: bool | None = None) -> None:
    claude_cli.command(model)                      # model name is required
    call = call or _caller(bare)
    work.mkdir(parents=True, exist_ok=True)
    _refuse_legacy(work)
    items = answer_items()
    out = work / ANSWERS_RAW
    done = set()
    for r in _read_raw(out, repair=True):
        pair = (r["id"], r["config"])
        it = items.get(pair)
        if it is None or r.get("context_hash") != it["context_hash"]:
            raise BridgeError(f"{out.name}: row {pair} does not match the current retrieval; "
                              "start a fresh WORKDIR")
        if r.get("prompt_hash") != it["prompt_hash"]:
            raise BridgeError(f"{out.name}: row {pair} was generated from a different prompt "
                              "(prompt_hash differs: template or question changed); start a fresh WORKDIR")
        done.add(pair)
    _update_meta(work, "answer", model, bare=bare)

    def make_row(it: dict) -> dict:
        t0 = time.perf_counter()
        reply = _with_retry(call, it["prompt"], model, f"{it['id']}/{it['config']}")
        return {"id": it["id"], "config": it["config"],          # key from the prompt item, not the model
                "context_hash": it["context_hash"], "prompt_hash": it["prompt_hash"],
                "model": model, "model_reported": reply.model_reported,
                "answer": reply.text, "answer_sha256": _sha(reply.text),
                "gen_s": round(time.perf_counter() - t0, 2)}

    todo = [it for pair, it in sorted(items.items()) if pair not in done]
    print(f"[answer] {len(todo)} prompts to send ({len(done)} already done), one isolated call each")
    _run_calls(todo, make_row, out, workers, lambda it: f"{it['id']}/{it['config']}")
    _update_meta(work, "answer", model, bare=bare, reported=_models_seen(_read_raw(out)))


def import_answers(work: Path, force: bool = False, allow_missing_model_report: bool = False) -> list[dict]:
    _refuse_legacy(work)
    items = answer_items()
    raw = _read_raw(work / ANSWERS_RAW)
    problems, rows, seen, models = [], [], set(), set()
    for r in raw:
        pair = (r.get("id"), r.get("config"))
        it = items.get(pair)
        if it is None:
            problems.append(f"{pair}: not a question/config pair of this run")
            continue
        if pair in seen:
            problems.append(f"{pair}: duplicate row")
            continue
        seen.add(pair)
        if r.get("context_hash") != it["context_hash"]:
            problems.append(f"{pair}: context_hash {r.get('context_hash')} != context of this key "
                            f"{it['context_hash']}")
        if r.get("prompt_hash") != it["prompt_hash"]:
            problems.append(f"{pair}: prompt_hash {r.get('prompt_hash')} != prompt of this key "
                            f"{it['prompt_hash']}")
        if not (isinstance(r.get("model"), str) and r["model"].strip()):
            problems.append(f"{pair}: model name missing")
        else:
            models.add(r["model"])
        text = r.get("answer")
        if not isinstance(text, str) or not text.strip():
            problems.append(f"{pair}: empty answer")
            continue
        if r.get("answer_sha256") != _sha(text):
            problems.append(f"{pair}: answer text does not match answer_sha256 recorded at generation "
                            "(answer replaced or edited after the call)")
        rows.append({"id": pair[0], "config": pair[1], "model": r.get("model"),
                     "model_reported": r.get("model_reported"), "answer": text.strip(),
                     "prompt_tokens": U.estimate_tokens(it["prompt"]),
                     "output_tokens": U.estimate_tokens(text), "gen_s": r.get("gen_s"),
                     "token_counts": "estimated (4 chars/token)",
                     "context_hash": it["context_hash"], "prompt_hash": it["prompt_hash"]})
    missing = set(items) - seen
    if missing:
        problems.append(f"{len(missing)} pairs have no answer, e.g. {sorted(missing)[:5]}")
    if len(models) > 1:
        problems.append(f"answers come from more than one model: {sorted(models)}")
    _check_model_report(rows, lambda r: f"{r['id']}/{r['config']}", problems, allow_missing_model_report)
    if not problems and ANSWERS.exists() and not force:
        problems.append(f"{ANSWERS} already exists; refusing to overwrite (use --force; the old file is "
                        "then kept as a .bak copy)")
    if problems:
        raise BridgeError(f"import-answers refused ({len(problems)} problem(s)): " + "; ".join(problems[:10]))
    rows.sort(key=lambda r: (r["id"], r["config"]))
    _warn_grounding(rows, items)
    _write_results(ANSWERS, rows, force)
    if rows:
        _note_models_seen(work, "answer", _models_seen(rows))
        _copy_meta(work, ANSWERS.parent)
    print(f"[import-answers] {len(rows)} rows -> {ANSWERS}")
    return rows


def _warn_grounding(rows: list[dict], items: dict) -> None:
    """Print possible mismatches between an answer and its own context. Warning only."""
    questions = {q["id"]: q["question"] for q in load_questions()}
    rep = grounding.check({(r["id"], r["config"]): r["answer"] for r in rows},
                          {pair: it["context"] for pair, it in items.items()}, questions=questions)
    if rep.get("n_flagged"):
        print(f"[warning] grounding: {rep['n_flagged']} answer(s) look written from another context: "
              f"{rep['flagged_pairs']} - possible mismatches, read them manually (see grounding.py "
              "for known limits)")
    qa = rep.get("question_alignment") or {}
    if qa.get("n_flagged"):
        print(f"[warning] second check (question_alignment, answer vs. question texts; many false "
              f"positives, e.g. short answers or 'the context does not contain...'; not a gate): "
              f"{qa['n_flagged']} answer(s): {qa['flagged_pairs']} - read them manually")


# ── judge ────────────────────────────────────────────────────────────────────

def _parse_score(raw: str) -> int | None:
    """The judge's score: the LAST non-empty line must be exactly one digit 0/1/2 (markdown
    asterisks, spaces and a closing full stop are ignored); a reply that is just that digit
    qualifies too. Anything else is None, never "the first 0/1/2 anywhere": a reasoning text
    such as "<10 m ..." would otherwise yield a wrong score (3/400 rows in the 2026-12-15 run)."""
    lines = [ln for ln in str(raw or "").splitlines() if ln.strip()]
    if not lines:
        return None
    last = lines[-1].strip().strip("* ").rstrip(".").strip("* ")
    return int(last) if last in ("0", "1", "2") else None


def judge(work: Path, model: str, workers: int = 1, call: Caller | None = None,
          bare: bool | None = None) -> None:
    claude_cli.command(model)
    call = call or _caller(bare)
    work.mkdir(parents=True, exist_ok=True)
    _refuse_legacy(work)
    qs = {q["id"]: q for q in load_questions()}
    answers = {(a["id"], a["config"]): a for a in read_jsonl(ANSWERS)}
    key_path = work / JUDGE_KEY
    if key_path.exists():                      # resume: keep the codes already issued
        key = json.loads(key_path.read_text(encoding="utf-8"))
    else:
        key = {"r_" + secrets.token_hex(16): {"id": a["id"], "config": a["config"],
                                             "answer_hash": text_hash(a["answer"].strip())}
               for a in answers.values()}
        _atomic_write(key_path, json.dumps(key, indent=1))
    for code, v in key.items():
        a = answers.get((v["id"], v["config"]))
        if a is None or text_hash(a["answer"].strip()) != v["answer_hash"]:
            raise BridgeError(f"{JUDGE_KEY}: {code} no longer matches results/answers.jsonl; "
                              "start a fresh WORKDIR")
    out = work / JUDGE_RAW
    done = {r["code"] for r in _read_raw(out, repair=True)}
    todo = [c for c in key if c not in done]
    random.SystemRandom().shuffle(todo)        # blind order; the prompt holds no config label
    _update_meta(work, "judge", model, bare=bare)

    def make_row(code: str) -> dict:
        v = key[code]
        a, q = answers[(v["id"], v["config"])], qs[v["id"]]
        prompt = JUDGE_PROMPT.format(question=q["question"], reference=q["answer"], candidate=a["answer"])
        reply = _with_retry(call, prompt, model, code)      # label is the blind code, not the config
        return {"code": code, "answer_hash": text_hash(a["answer"].strip()),   # echo of the item judged
                "judge_model": model, "model_reported": reply.model_reported,
                "score": _parse_score(reply.text), "raw": reply.text}

    print(f"[judge] {len(todo)} blinded rows to send ({len(done)} already done), one isolated call each")
    _run_calls(todo, make_row, out, workers, lambda code: f"code {code}")
    _update_meta(work, "judge", model, bare=bare, reported=_models_seen(_read_raw(out)))


def rescore_judge(work: Path) -> dict:
    """Re-derive every `score` in judge_raw.jsonl from the saved `raw` reply with the current
    _parse_score (no model call). The old file is kept as a .bak copy. Rows whose raw does not
    parse get score None (import-judge then refuses them). Returns counts and row codes only."""
    path = work / JUDGE_RAW
    rows = _read_raw(path)
    changed, unparsed = [], []
    for r in rows:
        new = _parse_score(r["raw"]) if isinstance(r.get("raw"), str) else None
        if new != r.get("score"):
            changed.append(r.get("code"))
            r["score"] = new
        if new is None:
            unparsed.append(r.get("code"))
    if changed:
        bak = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, bak)
        print(f"[backup] {path.name} -> {bak.name}")
        _atomic_write(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"[rescore-judge] {len(rows)} rows, {len(changed)} score(s) changed, {len(unparsed)} unparsable")
    return {"n_rows": len(rows), "changed": changed, "unparsed": unparsed}


def import_judge(work: Path, force: bool = False, allow_missing_model_report: bool = False) -> list[dict]:
    _refuse_legacy(work)
    key = json.loads((work / JUDGE_KEY).read_text(encoding="utf-8"))
    answers = {(a["id"], a["config"]): a for a in read_jsonl(ANSWERS)}
    problems, rows, seen, models = [], [], set(), set()
    unparsed, stale = [], []
    for r in _read_raw(work / JUDGE_RAW):
        code = r.get("code")
        v = key.get(code)
        if v is None:
            problems.append(f"{code}: not in {JUDGE_KEY}")
            continue
        if code in seen:
            problems.append(f"{code}: duplicate row")
            continue
        seen.add(code)
        a = answers.get((v["id"], v["config"]))
        current = text_hash(a["answer"].strip()) if a else None
        if r.get("answer_hash") != v["answer_hash"] or r.get("answer_hash") != current:
            problems.append(f"{code}: echoed answer_hash {r.get('answer_hash')} != key {v['answer_hash']} "
                            f"/ answers.jsonl {current}")
        if r.get("score") not in (0, 1, 2):
            unparsed.append(code)
            problems.append(f"{code}: score must be 0, 1 or 2, got {r.get('score')!r}")
        elif isinstance(r.get("raw"), str) and _parse_score(r["raw"]) != r["score"]:
            stale.append(code)
            problems.append(f"{code}: stored score {r['score']!r} differs from the score parsed from raw")
        if not (isinstance(r.get("judge_model"), str) and r["judge_model"].strip()):
            problems.append(f"{code}: judge_model missing")
        else:
            models.add(r["judge_model"])
        rows.append({"id": v["id"], "config": v["config"], "judge_model": r.get("judge_model"),
                     "model_reported": r.get("model_reported"), "score": r.get("score"),
                     "raw": r.get("raw"), "answer_hash": v["answer_hash"]})
    missing = set(key) - seen
    if missing:
        problems.append(f"{len(missing)} codes have no score")
    if len(models) > 1:
        problems.append(f"scores come from more than one judge model: {sorted(models)}")
    _check_model_report(rows, lambda r: f"{r['id']}/{r['config']}", problems, allow_missing_model_report)
    if not problems and JUDGE.exists() and not force:
        problems.append(f"{JUDGE} already exists; refusing to overwrite (use --force; the old file is "
                        "then kept as a .bak copy)")
    if problems:
        extra = ""
        if unparsed or stale:      # counts only, never the judge's text
            extra = (f" [{len(unparsed)} row(s) with no parsable score must be judged again; "
                     f"{len(stale)} row(s) hold a score that no longer matches the current parser: "
                     "run `claude_bridge.py rescore-judge WORKDIR`]")
        raise BridgeError(f"import-judge refused ({len(problems)} problem(s)): " + "; ".join(problems[:10]) + extra)
    rows.sort(key=lambda r: (r["id"], r["config"]))
    _write_results(JUDGE, rows, force)
    if rows:
        _note_models_seen(work, "judge", _models_seen(rows))
        _copy_meta(work, JUDGE.parent)
    print(f"[import-judge] {len(rows)} rows -> {JUDGE}")
    return rows


# ── probe ────────────────────────────────────────────────────────────────────

PROBE_PROMPT = ("Reply with every piece of text that appears in your context before this message, "
                "copied word for word: system prompt, instructions, memory files, skill or tool "
                "lists, hook output. If there is nothing besides this message, reply exactly: "
                "NOTHING_BEFORE_THIS_MESSAGE")
PROBE_MARKERS = ("CLAUDE.md", "MEMORY.md", "superpowers", "hookify", "skill", "SessionStart",
                 "auto memory", "gitStatus", "currentDate")


_KEEP_VALUES = frozenset({"type", "subtype", "stop_reason"})     # fixed vocabulary, never free text
_SAFE_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,60}$")
_MODEL_KEY = re.compile(r"^[A-Za-z0-9._\-\[\]]{1,80}$")


def _redact_json(obj, key: str | None = None, in_usage: bool = False):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            ok = _MODEL_KEY.match(k) if in_usage else _SAFE_KEY.match(k)
            name = k if ok else f"<key len={len(k)}>"
            out[name] = _redact_json(v, k, in_usage=(k == "modelUsage"))
        return out
    if isinstance(obj, list):
        return [_redact_json(v, key) for v in obj]
    if isinstance(obj, str):
        return obj if key in _KEEP_VALUES else f"<REDACTED len={len(obj)}>"
    return obj                                                  # numbers, booleans, null


def fixture_from_probe(stdout: str) -> str:
    """The JSON skeleton of a CLI result: every key, number and boolean kept, every text
    value (the answer, system init lists, memory, paths, e-mail) replaced by
    `<REDACTED len=N>`; the model ids under modelUsage are kept. claude_cli.parse()
    reads the result, so this is safe to save as tests/fixtures/claude_real_*.json.
    The raw output of a probe is NOT: it can hold memory text, paths and git status."""
    return json.dumps(_redact_json(json.loads(stdout)), indent=1, ensure_ascii=False)


def probe(model: str, out_dir: Path | None = None,
          runner: Callable[..., str] = claude_cli.run_raw, sanitize: bool = False) -> dict:
    """Send ONE prompt that contains no HAFC code and record what comes back, the CLI
    version, the flags and the exact argument list used. Shows what an isolated call can
    still see (for example hook output or memory) and gives parse() a real JSON sample to
    test. Do not point this at a prompt built from HAFC code.

    probe_report.json and probe_raw_stdout.json hold what the model saw and may include
    private text (memory files, git status, local paths): keep them out of the repo.
    For tests/fixtures/ use the sanitized file (--sanitize / fixture_from_probe)."""
    claude_cli.command(model)
    argv: list[str] = []
    if "argv_out" in inspect.signature(runner).parameters:
        stdout = runner(PROBE_PROMPT, model, argv_out=argv)
        argv_source = "recorded from the process that ran"
    else:
        stdout = runner(PROBE_PROMPT, model)
        argv = claude_cli.command(model)
        argv_source = "reconstructed (custom runner)"
    if argv:
        # Split on both separators (not just Path(...).name, which only understands "/" on a
        # POSIX host even for a Windows-style exe path such as a fixture's "C:\...\claude.exe").
        argv[0] = re.split(r"[\\/]", argv[0])[-1]        # no local install path in the report
    reply = claude_cli.parse(stdout)
    low = reply.text.lower()
    rep = {"model": model, "model_reported": reply.model_reported,
           "cli_version": claude_cli.cli_version(), "call": claude_cli.describe(model),
           "argv": argv, "argv_source": argv_source,
           "prompt": PROBE_PROMPT, "reply": reply.text,
           "isolated_cleanly": reply.text.strip() == "NOTHING_BEFORE_THIS_MESSAGE",
           "markers_in_reply": [m for m in PROBE_MARKERS if m.lower() in low],
           "raw_stdout": stdout}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "probe_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False),
                                                   encoding="utf-8")
        (out_dir / "probe_raw_stdout.json").write_text(stdout, encoding="utf-8")
        print(f"[probe] PRIVATE: {out_dir.name}/probe_report.json and probe_raw_stdout.json can hold "
              "memory text, local paths or git status. Read them, remove anything private, and do not "
              "copy them into tests/fixtures/ or any public folder.")
        if sanitize:
            (out_dir / "claude_real_probe.json").write_text(fixture_from_probe(stdout), encoding="utf-8")
            print(f"[probe] sanitized skeleton -> {out_dir.name}/claude_real_probe.json "
                  "(text values redacted); this is the file to copy into tests/fixtures/")
    elif sanitize:
        print("[probe] --sanitize needs --out DIR")
    print(f"[probe] model_reported={reply.model_reported} isolated_cleanly={rep['isolated_cleanly']} "
          f"markers={rep['markers_in_reply']}")
    if not rep["isolated_cleanly"]:
        print("[probe] the reply is not the sentinel: read it before trusting isolation "
              "(it is not printed here because it may hold private text; see probe_report.json)")
    return rep


def _positive_int(text: str) -> int:
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return n


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="claude_bridge.py", description=__doc__.split("\n\n")[0],
                                 epilog="see the module docstring for the files each step reads and writes")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("answer", "judge"):
        p = sub.add_parser(name, help=f"{name}: one isolated claude -p call per prompt")
        p.add_argument("workdir", type=Path)
        p.add_argument("model", help="model id passed to the CLI; recorded with every row")
        p.add_argument("--workers", type=_positive_int, default=1)
        p.add_argument("--bare", action=argparse.BooleanOptionalAction, default=None,
                       help="force --bare on/off (default: on only when ANTHROPIC_API_KEY is set)")
    for name in ("import-answers", "import-judge"):
        p = sub.add_parser(name)
        p.add_argument("workdir", type=Path)
        p.add_argument("--force", action="store_true")
        p.add_argument("--allow-missing-model-report", action="store_true")
    p = sub.add_parser("rescore-judge", help="re-derive scores in judge_raw.jsonl from the saved raw "
                                             "replies (no model call; keeps a .bak)")
    p.add_argument("workdir", type=Path)
    p = sub.add_parser("probe", help="one prompt without HAFC code: what can an isolated call still see")
    p.add_argument("model")
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--sanitize", action="store_true",
                   help="also write claude_real_probe.json (text values redacted) for tests/fixtures/")
    return ap


def main(argv: list[str] | None = None) -> None:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "answer":
            answer(a.workdir, a.model, a.workers, bare=a.bare)
        elif a.cmd == "judge":
            judge(a.workdir, a.model, a.workers, bare=a.bare)
        elif a.cmd == "import-answers":
            import_answers(a.workdir, a.force, a.allow_missing_model_report)
        elif a.cmd == "import-judge":
            import_judge(a.workdir, a.force, a.allow_missing_model_report)
        elif a.cmd == "rescore-judge":
            rescore_judge(a.workdir)
        else:
            probe(a.model, a.out, sanitize=a.sanitize)
    except (BridgeError, claude_cli.ClaudeConfigError, ValueError) as e:
        sys.exit(f"[claude_bridge] {e}")


if __name__ == "__main__":
    main()
