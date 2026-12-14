"""Helpers for writing and validating gold answers.

    python goldtools.py where src/a.py:120 src/b.py:88   # line -> enclosing symbol key
    python goldtools.py check                            # every gold key exists in the corpus

Gold symbols are resolved from source lines found by reading/grepping the code,
never from the Graphify graph's edges, so the gold set is not biased toward B2/B3.
"""
from __future__ import annotations

import json
import sys

import config as C
import units as U


def enclosing(rel: str, line: int) -> str | None:
    """Innermost symbol whose span contains `line` (uncapped ast spans for Python)."""
    if rel.endswith(".py"):
        hits = [(end - start, q) for start, (end, q) in U._py_spans(rel).items() if start <= line <= end]
        if hits:
            key = f"{rel}::{min(hits)[1]}"
            return key if key in U.symbol_keys() else f"{key} (NOT A GRAPH SYMBOL)"
    best = None
    for u in U.symbol_units():
        if u.file == rel and u.start <= line <= u.end:
            if best is None or (u.end - u.start) < (best.end - best.start):
                best = u
    return best.key if best else None


def check(path=C.QUESTIONS_PATH) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    keys = U.symbol_keys()
    problems = []
    ids = set()
    for q in data["questions"]:
        if q["id"] in ids:
            problems.append(f"{q['id']}: duplicate id")
        ids.add(q["id"])
        if q["type"] not in {"locate", "behavior", "trace", "impact"}:
            problems.append(f"{q['id']}: bad type {q['type']}")
        if not q.get("gold_symbols"):
            problems.append(f"{q['id']}: no gold symbols")
        for k in q.get("gold_symbols", []):
            if k not in keys:
                problems.append(f"{q['id']}: unknown symbol {k}")
        for f in q.get("gold_files", []):
            if not (C.CORPUS_DIR / f).exists():
                problems.append(f"{q['id']}: unknown file {f}")
    return problems


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "where":
        for arg in sys.argv[2:]:
            rel, line = arg.rsplit(":", 1)
            print(f"{arg}\t{enclosing(rel, int(line))}")
    elif cmd == "check":
        problems = check()
        print("\n".join(problems) if problems else "OK: all gold symbols resolve")
        sys.exit(1 if problems else 0)
    else:
        print(__doc__)
