"""Pilot support for HAFC (plan A.2): one Q&A core, a JSONL pilot log, export/summary,
and an incremental embedding index.

The CLI (ask.py) and the local web page (pilot_web.py) both call `answer_question`, so
both log the same way.

Log format: one JSON object per line, append-only, UTF-8. There are two kinds of line:
  {"event": "turn",   "turn_id", "ts", "user", "question", "config", "llm", "model",
   "evidence": [{"file","start","end","symbol"}], "retrieval_s", "answer_s", "total_s",
   "answer_chars", "answer_sha256", ["answer"], ["error"]}
  {"event": "rating", "turn_id", "ts", "user", "useful" (0-2), "correctness",
   "saved_time", "saved_minutes", "note"}
A rating is a separate line, so a turn is written as soon as the answer exists and the
rating can come later (or never). The log never stores code in `evidence` (file path,
line range and symbol name only). The answer text, which may quote code, is stored only
when the caller asks for it (--log-answer); otherwise only its length and hash are kept. `question`, `note` and `error` are stored as
typed and CAN contain code if the user pasted it (export --drop-questions also drops `note`;
re-read an export before sending it). `error` is only the exception type, the message length
and an 8-character hash of the message (never the message itself, which can quote model
output or code); `export --drop-questions` also drops `error`. The exception raised to the
caller still carries the first ERROR_CHARS characters, for the local console only.

    python pilot.py summary [--log PATH]               # indicators for plan A.3
    python pilot.py export --out pilot-U3.jsonl [--log PATH] [--drop-questions]
    python pilot.py reindex [--graph] [--names symbols chunks]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import config as C

LOG_PATH = Path(os.getenv("EXP_PILOT_LOG", C.ROOT / "pilot_logs" / "pilot.jsonl")).resolve()
USER_RE = re.compile(r"^U\d{1,3}$")          # pseudonymous participant code only: U1, U2, ... (P1-P6 = RQ3 users)
UNSET_USER = "U?"                            # not set; kept visible in the summary
DEFAULT_CONFIG = "B1f"                       # pilot default; B3 only by explicit --config B3
ERROR_CHARS = 200                            # the exception raised to the caller keeps this many characters (not logged)
CORRECTNESS = ("dung", "dung_mot_phan", "sai", "gay_hieu_lam", "chua_kiem")
SAVED_TIME = ("co", "khong", "khong_ro")


# ── participant code ─────────────────────────────────────────────────────────

def check_user(user: str | None) -> str:
    """Return a pseudonymous code U<n>; reject anything else (names, e-mails)."""
    if not user or user.strip() == UNSET_USER:
        return UNSET_USER
    user = user.strip().upper()
    if not USER_RE.match(user):
        raise ValueError(f"mã người dùng phải có dạng U1, U2, ... (nhận được {user!r}); "
                         "không dùng tên hay email")
    return user


def default_user() -> str:
    return check_user(os.getenv("EXP_PILOT_USER"))


# ── log I/O ──────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def append_record(record: dict, path: Path | str = LOG_PATH) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_log(path: Path | str = LOG_PATH) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{n}: dòng nhật ký hỏng ({e})") from e
    return out


def error_label(e: BaseException) -> str:
    """What the log keeps of an error: type, message length and 8-char hash; never the message."""
    msg = str(e)
    return f"{type(e).__name__} (len={len(msg)}, sha={hashlib.sha256(msg.encode('utf-8')).hexdigest()[:8]})"


def evidence_entry(u) -> dict:
    """Location of one evidence unit, without its text."""
    symbol = u.key.split("::")[-1] if getattr(u, "key", "") else ""
    return {"file": u.file, "start": u.start, "end": u.end, "symbol": symbol}


def make_turn(*, question: str, config: str, llm: str, model: str, evidence: list[dict],
              retrieval_s: float, answer_s: float, answer: str, user: str,
              log_answer: bool = False, error: str | None = None) -> dict:
    rec = {
        "event": "turn", "turn_id": uuid.uuid4().hex[:12], "ts": _now(), "user": user,
        "question": question, "config": config, "llm": llm, "model": model,
        "evidence": evidence, "retrieval_s": round(retrieval_s, 3),
        "answer_s": round(answer_s, 3), "total_s": round(retrieval_s + answer_s, 3),
        "answer_chars": len(answer),
        "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest() if answer else "",
    }
    if log_answer:
        rec["answer"] = answer
    if error:
        rec["error"] = error
    return rec


def make_rating(turn_id: str, *, user: str, useful: int | None = None,
                correctness: str | None = None, saved_time: str | None = None,
                saved_minutes: float | None = None, note: str = "") -> dict:
    if useful is not None and useful not in (0, 1, 2):
        raise ValueError("useful phải là 0, 1 hoặc 2")
    if correctness is not None and correctness not in CORRECTNESS:
        raise ValueError(f"correctness phải thuộc {CORRECTNESS}")
    if saved_time is not None and saved_time not in SAVED_TIME:
        raise ValueError(f"saved_time phải thuộc {SAVED_TIME}")
    if saved_minutes is not None and not (0 <= float(saved_minutes) <= 480):
        raise ValueError("saved_minutes phải trong khoảng 0–480")
    if not re.fullmatch(r"[0-9a-f]{12}", turn_id or ""):
        raise ValueError("turn_id không hợp lệ")
    return {"event": "rating", "turn_id": turn_id, "ts": _now(), "user": user,
            "useful": useful, "correctness": correctness, "saved_time": saved_time,
            "saved_minutes": None if saved_minutes is None else float(saved_minutes),
            "note": (note or "").strip()[:2000]}


# ── the shared Q&A core ──────────────────────────────────────────────────────

def answer_question(question: str, config: str = DEFAULT_CONFIG, *, use_claude: bool = False,
                    user: str = UNSET_USER, log_path: Path | str | None = LOG_PATH,
                    log_answer: bool = False,
                    retrieve: Callable | None = None,
                    generate_fn: Callable[[str], tuple[str, str]] | None = None) -> dict:
    """Retrieve, answer, log one turn. Returns the turn record plus the answer text and the
    packed units (keys `answer`, `units`, `context_tokens`), which are not all logged.

    `retrieve` (question -> ranked units) and `generate_fn` (prompt -> (answer, model)) are
    injectable for tests; by default they are the study's retriever and LLM. Each call is
    one independent prompt (no conversation state is carried between questions).
    """
    import units as U
    from run import ANSWER_PROMPT

    question = question.strip()
    if not question:
        raise ValueError("câu hỏi rỗng")
    if retrieve is None:
        import retrievers as R
        if config not in R.CONFIGS:
            raise ValueError(f"cấu hình không có: {config!r}; chọn một trong {', '.join(R.CONFIGS)}")
        retrieve = R.CONFIGS[config]
    if generate_fn is None:
        generate_fn = _claude_generate if use_claude else _ollama_generate

    t0 = t1 = time.perf_counter()
    answer, model, error, packed = "", "", None, []
    try:                                         # retrieval and LLM failures are both logged
        packed = U.pack(retrieve(question))
        t1 = time.perf_counter()
        prompt = ANSWER_PROMPT.format(context=U.render_context(packed), question=question)
        answer, model = generate_fn(prompt)
    except Exception as e:                       # logged, then re-raised to the caller
        error = error_label(e)
        shown = f"{type(e).__name__}: {str(e)[:ERROR_CHARS]}"
    t2 = time.perf_counter()
    rec = make_turn(question=question, config=config, llm="claude" if use_claude else "ollama",
                    model=model, evidence=[evidence_entry(u) for u in packed],
                    retrieval_s=t1 - t0, answer_s=t2 - t1, answer=answer, user=user,
                    log_answer=log_answer, error=error)
    if log_path is not None:
        append_record(rec, log_path)
    if error:
        raise RuntimeError(shown)
    return {**rec, "answer": answer, "units": packed,
            "context_tokens": sum(U.estimate_tokens(u.render()) for u in packed)}


def _ollama_generate(prompt: str) -> tuple[str, str]:
    from run import generate
    return generate(prompt)[0], C.CHAT_MODEL


def _claude_generate(prompt: str) -> tuple[str, str]:
    """Answer with Claude; the model recorded is what the CLI reported (`model_reported`),
    with the declared name only as a fallback that says it was not reported."""
    import ask
    reply = ask.generate_claude_reply(prompt)
    if reply.model_reported:
        return reply.text, "claude:" + "+".join(reply.model_reported)
    return reply.text, f"claude:{ask.require_claude_model()} (CLI không báo model_reported)"


def rate_turn(turn_id: str, *, user: str = UNSET_USER, log_path: Path | str = LOG_PATH,
              **fields) -> dict:
    rec = make_rating(turn_id, user=user, **fields)
    if not any(r.get("event") == "turn" and r.get("turn_id") == turn_id for r in read_log(log_path)):
        raise ValueError(f"turn_id {turn_id!r} không có trong nhật ký {log_path}")
    append_record(rec, log_path)
    return rec


# ── export and summary ───────────────────────────────────────────────────────

def joined_turns(records: list[dict]) -> list[dict]:
    """Each turn with its ratings merged in (a later rating line overrides an earlier one).
    Only non-empty values override: a rating cannot be cleared by sending an empty value."""
    turns = {r["turn_id"]: dict(r) for r in records if r.get("event") == "turn"}
    for r in records:
        if r.get("event") == "rating" and r.get("turn_id") in turns:
            t = turns[r["turn_id"]]
            for k in ("useful", "correctness", "saved_time", "saved_minutes", "note"):
                if r.get(k) not in (None, ""):
                    t[k] = r[k]
            t["rated_ts"] = r["ts"]
    return sorted(turns.values(), key=lambda t: t["ts"])


def export(log_path: Path | str, out: Path | str, drop_questions: bool = False,
           drop_answers: bool = True, drop_notes: bool = False) -> int:
    """`drop_questions` also drops `note` (free text typed next to the question) and `error`."""
    rows = joined_turns(read_log(log_path))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for t in rows:
            t = dict(t)
            if drop_questions:
                t["question"] = ""
            if drop_questions or drop_notes:
                t.pop("note", None)
                t.pop("error", None)
            if drop_answers:
                t.pop("answer", None)
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    return len(rows)


def summarize(records: list[dict]) -> dict:
    """Indicators of plan A.3, counted from the log only (nothing estimated or filled in).
    Shares are over turns whose correctness was rated (not 'chua_kiem');
    the saved-time share is over `rated_saved_time` (turns with any saved_time answer,
    including 'khong_ro'). Every denominator is returned next to its count."""
    turns = joined_turns(records)
    ok = [t for t in turns if not t.get("error")]
    rated = [t for t in ok if t.get("correctness") not in (None, "chua_kiem")]

    def share(pred, pool):
        return None if not pool else round(sum(1 for t in pool if pred(t)) / len(pool), 3)

    rated_saved = [t for t in ok if t.get("saved_time") in SAVED_TIME]
    # minutes only count where the participant said time was saved ("co"); minutes given with
    # "khong" / "khong_ro" or without an answer are ignored, so the total matches the yes-count
    mins = [t["saved_minutes"] for t in rated_saved
            if t["saved_time"] == "co" and t.get("saved_minutes") is not None]
    useful = [t["useful"] for t in ok if t.get("useful") is not None]
    return {
        "turns": len(turns), "errors": len(turns) - len(ok),
        "users": sorted({t["user"] for t in turns}),
        "days": sorted({t["ts"][:10] for t in turns}),
        "by_config": {c: sum(1 for t in ok if t["config"] == c) for c in sorted({t["config"] for t in ok})},
        "rated_correctness": len(rated),
        "share_correct": share(lambda t: t["correctness"] == "dung", rated),
        "share_partly_correct": share(lambda t: t["correctness"] == "dung_mot_phan", rated),
        "share_wrong": share(lambda t: t["correctness"] == "sai", rated),
        "share_misleading": share(lambda t: t["correctness"] == "gay_hieu_lam", rated),
        "rated_useful": len(useful),
        "mean_useful_0_2": round(sum(useful) / len(useful), 3) if useful else None,
        "rated_saved_time": len(rated_saved),
        "saved_time_yes": sum(1 for t in rated_saved if t["saved_time"] == "co"),
        "share_saved_time_yes": share(lambda t: t["saved_time"] == "co", rated_saved),
        "saved_minutes_total": round(sum(mins), 1) if mins else None,
        "saved_minutes_reported_by": len(mins),
        "median_total_s": _median([t["total_s"] for t in ok]),
        "wrong_or_misleading_turn_ids": [t["turn_id"] for t in rated
                                         if t["correctness"] in ("sai", "gay_hieu_lam")],
    }


def _median(xs: list[float]):
    if not xs:
        return None
    xs = sorted(xs)
    m = len(xs) // 2
    return round(xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2, 2)


# ── incremental index ────────────────────────────────────────────────────────
# The study caches one embedding matrix per unit set, keyed by a digest of *all* units
# (retrievers._cached_matrix), so one edited file re-embeds everything. For the pilot we
# keep a per-unit store keyed by sha256(model + unit text): after a code change only new
# or changed units are embedded, then the full matrix is written to the exact path
# retrievers._cached_matrix reads, so the retrieval code itself is unchanged.

def unit_hash(u, model: str | None = None) -> str:
    return hashlib.sha256(((model or C.EMBED_MODEL) + "\x00" + u.render()).encode("utf-8")).hexdigest()


def matrix_cache_path(name: str, items, model: str | None = None) -> Path:
    """Same file name as retrievers._cached_matrix (kept equal by a test)."""
    model = model or C.EMBED_MODEL
    digest = hashlib.sha256(("\x00".join(u.render() for u in items) + model).encode()).hexdigest()[:16]
    return C.CACHE_DIR / f"emb_{name}_{digest}.npy"


def _store_path(name: str, model: str | None = None) -> Path:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", model or C.EMBED_MODEL)
    return C.CACHE_DIR / f"unit_emb_{name}_{slug}.npz"


def _atomic_write(path: Path, writer: Callable) -> None:
    """Write via `<path>.tmp` then os.replace, so an interrupted run never leaves a torn file."""
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("wb") as f:
        writer(f)
    os.replace(tmp, path)


def update_index(name: str, items, embed_fn: Callable | None = None, batch: int = 32) -> dict:
    """Bring the embedding matrix of `items` up to date, embedding only units whose hash is
    not yet stored. Returns counts: total, reused, embedded, dropped (stale store entries).

    `embed_fn(texts) -> normalised vectors` defaults to retrievers.embed_texts.
    """
    import numpy as np
    if embed_fn is None:
        from retrievers import embed_texts as embed_fn
    items = tuple(items)
    store = _store_path(name)
    known: dict[str, np.ndarray] = {}
    if store.exists():
        with np.load(store, allow_pickle=False) as z:
            known = {h: v for h, v in zip(z["hashes"].tolist(), z["vecs"])}
    hashes = [unit_hash(u) for u in items]
    full = matrix_cache_path(name, items)
    if not known and full.exists():               # bootstrap from the study's full-matrix cache
        mat = np.load(full)
        if mat.shape[0] == len(items):
            known = dict(zip(hashes, mat))
    missing = sorted({h for h in hashes if h not in known})
    if missing:
        text_of = {h: u.render() for h, u in zip(hashes, items)}
        texts = [text_of[h] for h in missing]
        vecs = np.vstack([np.asarray(embed_fn(texts[i:i + batch]), dtype=np.float32)
                          for i in range(0, len(texts), batch)])
        known.update(zip(missing, vecs))
    live = set(hashes)
    dropped = sum(1 for h in known if h not in live)
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    keep = sorted(live)
    if keep:
        _atomic_write(store, lambda f: np.savez(f, hashes=np.array(keep),
                                                vecs=np.vstack([known[h] for h in keep]).astype(np.float32)))
        _atomic_write(full, lambda f: np.save(f, np.vstack([known[h] for h in hashes]).astype(np.float32)))
    missing_set = set(missing)
    return {"name": name, "total": len(items),
            "reused": sum(1 for h in hashes if h not in missing_set),
            "embedded": len(missing), "dropped": dropped, "matrix": full.name}


def clear_caches() -> None:
    """Forget every in-process cache that depends on the corpus, graph or embeddings."""
    import retrievers as R
    import units as U
    for f in (U.file_lines, U._py_spans, U.load_graph_json, U.symbol_units, U.symbol_index,
              U.symbol_keys, U.chunk_units, R.graph, R._relation_view, R._relation_digraph,
              R.symbol_matrix, R.chunk_matrix, R._bm25):
        f.cache_clear()


def rebuild_graph() -> float:
    """`graphify update <corpus>` (no LLM; about 7 s on the HAFT-Trucking snapshot)."""
    exe = Path(sys.executable).with_name("graphify.exe" if os.name == "nt" else "graphify")
    cmd = [str(exe) if exe.exists() else "graphify", "update", str(C.CORPUS_DIR)]
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True)
    return time.perf_counter() - t0


def reindex(names=("symbols",), graph: bool = False, embed_fn: Callable | None = None) -> list[dict]:
    import units as U
    if graph:
        print(f"graph rebuilt in {rebuild_graph():.1f}s")
    clear_caches()
    sets = {"symbols": U.symbol_units, "chunks": U.chunk_units}
    out = [update_index(n, sets[n](), embed_fn=embed_fn) for n in names]
    clear_caches()
    return out


# ── CLI ──────────────────────────────────────────────────────────────────────

def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary", help="các chỉ tiêu A.3 từ nhật ký")
    s.add_argument("--log", default=str(LOG_PATH))
    e = sub.add_parser("export", help="xuất nhật ký (lượt + đánh giá gộp) để gửi nhóm")
    e.add_argument("--log", default=str(LOG_PATH))
    e.add_argument("--out", required=True)
    e.add_argument("--drop-questions", action="store_true", help="bỏ nội dung câu hỏi và ghi chú")
    e.add_argument("--drop-notes", action="store_true", help="chỉ bỏ ghi chú")
    e.add_argument("--keep-answers", action="store_true", help="giữ câu trả lời (nếu đã ghi)")
    r = sub.add_parser("reindex", help="cập nhật chỉ mục tăng dần sau khi mã thay đổi")
    r.add_argument("--graph", action="store_true", help="dựng lại graph trước (graphify update)")
    r.add_argument("--names", nargs="+", default=["symbols"], choices=["symbols", "chunks"])
    a = ap.parse_args(argv)
    if a.cmd == "summary":
        print(json.dumps(summarize(read_log(a.log)), ensure_ascii=False, indent=2))
    elif a.cmd == "export":
        n = export(a.log, a.out, drop_questions=a.drop_questions, drop_answers=not a.keep_answers,
                   drop_notes=a.drop_notes)
        print(f"đã xuất {n} lượt -> {a.out}")
        print("LƯU Ý: câu hỏi, ghi chú và lỗi do người dùng gõ có thể chứa mã nếu đã dán vào; "
              "đọc lại tệp xuất trước khi gửi.")
    else:
        for st in reindex(tuple(a.names), graph=a.graph):
            print(json.dumps(st, ensure_ascii=False))


if __name__ == "__main__":
    main()
