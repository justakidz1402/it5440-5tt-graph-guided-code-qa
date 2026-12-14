"""Let Claude (via Claude Code subagents) replace the Ollama answer and judge models.

The prompts are the same ANSWER_PROMPT / JUDGE_PROMPT used by run.py; only the
model that fills them changes. Batch files are exchanged through a work
directory outside results/, and the final rows land in the usual
results/answers.jsonl and results/judge.jsonl so report.py works unchanged.

    python claude_bridge.py export-answers WORKDIR [N_BATCHES]
    python claude_bridge.py import-answers WORKDIR MODEL_NAME
    python claude_bridge.py export-judge   WORKDIR [N_BATCHES]   # blinded: no config labels
    python claude_bridge.py import-judge   WORKDIR MODEL_NAME

Answer batch  in : WORKDIR/answer_XX.json  [{"key": "Q|CFG", "prompt": ...}]
Answer batch out: WORKDIR/answer_XX.out.json {"Q|CFG": "answer text", ...}
Judge batch   in : WORKDIR/judge_XX.json   [{"code": "r_..", "prompt": ...}]
Judge batch  out: WORKDIR/judge_XX.out.json  {"r_..": 0|1|2, ...}
"""
from __future__ import annotations

import json
import random
import secrets
import sys
from pathlib import Path

import units as U
from run import (ANSWER_PROMPT, ANSWERS, JUDGE, JUDGE_PROMPT, RETRIEVAL, _units_by_uid,
                 expected_pairs, load_questions, read_jsonl, text_hash)


def _batches(items: list, n: int) -> list[list]:
    size = -(-len(items) // n)
    return [items[i:i + size] for i in range(0, len(items), size)]


def _read_outputs(work: Path, prefix: str) -> dict:
    merged: dict = {}
    for path in sorted(work.glob(f"{prefix}_*.out.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{path.name}: expected a JSON object")
        dup = merged.keys() & data.keys()
        if dup:
            raise ValueError(f"{path.name}: duplicate keys {sorted(dup)[:5]}")
        merged.update(data)
    return merged


def export_answers(work: Path, n: int) -> None:
    qs = {q["id"]: q for q in load_questions()}
    rows = read_jsonl(RETRIEVAL)
    if {(r["id"], r["config"]) for r in rows} != expected_pairs(qs):
        raise ValueError("retrieval.jsonl must cover every question/config pair; run retrieve first")
    lookup = _units_by_uid()
    items = []
    for r in rows:
        context = U.render_context([lookup[u] for u in r["packed"]])
        items.append({"key": f"{r['id']}|{r['config']}", "context_hash": text_hash(context),
                      "prompt": ANSWER_PROMPT.format(context=context, question=qs[r["id"]]["question"])})
    work.mkdir(parents=True, exist_ok=True)
    for i, batch in enumerate(_batches(items, n), 1):
        (work / f"answer_{i:02d}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    print(f"[export-answers] {len(items)} prompts in {min(n, len(items))} batches -> {work}")


def import_answers(work: Path, model: str) -> None:
    qs = {q["id"]: q for q in load_questions()}
    prompts, context_hashes = {}, {}
    for path in sorted(work.glob("answer_[0-9][0-9].json")):
        for it in json.loads(path.read_text(encoding="utf-8")):
            prompts[it["key"]] = it["prompt"]
            context_hashes[it["key"]] = it.get("context_hash")
    out = _read_outputs(work, "answer")
    if out.keys() != prompts.keys():
        missing, extra = prompts.keys() - out.keys(), out.keys() - prompts.keys()
        raise ValueError(f"answers missing {sorted(missing)[:10]} ({len(missing)}), extra {sorted(extra)[:5]}")
    rows = []
    for key in sorted(prompts):
        text = out[key]
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"empty answer for {key}")
        qid, cfg = key.split("|")
        rows.append({"id": qid, "config": cfg, "model": model, "answer": text.strip(),
                     "prompt_tokens": U.estimate_tokens(prompts[key]),
                     "output_tokens": U.estimate_tokens(text), "gen_s": None,
                     "token_counts": "estimated (4 chars/token)",
                     # hashes of exactly what was sent (context hash taken at export time)
                     **({"context_hash": context_hashes[key]} if context_hashes.get(key) else {}),
                     "prompt_hash": text_hash(prompts[key])})
    if {(r["id"], r["config"]) for r in rows} != expected_pairs(qs):
        raise ValueError("answers do not cover the full question/config grid")
    ANSWERS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"[import-answers] {len(rows)} rows -> {ANSWERS}")


def export_judge(work: Path, n: int) -> None:
    qs = {q["id"]: q for q in load_questions()}
    answers = read_jsonl(ANSWERS)
    key, items = {}, []
    for a in answers:
        code = "r_" + secrets.token_hex(8)
        key[code] = {"id": a["id"], "config": a["config"], "answer_hash": text_hash(a["answer"].strip())}
        q = qs[a["id"]]
        items.append({"code": code, "prompt": JUDGE_PROMPT.format(
            question=q["question"], reference=q["answer"], candidate=a["answer"])})
    random.SystemRandom().shuffle(items)
    work.mkdir(parents=True, exist_ok=True)
    (work / "judge_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    for i, batch in enumerate(_batches(items, n), 1):
        (work / f"judge_{i:02d}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    print(f"[export-judge] {len(items)} blinded rows in {min(n, len(items))} batches -> {work}")


def import_judge(work: Path, model: str) -> None:
    key = json.loads((work / "judge_key.json").read_text(encoding="utf-8"))
    out = _read_outputs(work, "judge")
    if out.keys() != key.keys():
        raise ValueError(f"judge scores missing {len(key.keys() - out.keys())}, extra {len(out.keys() - key.keys())}")
    rows = []
    for code, score in out.items():
        if score not in (0, 1, 2):
            raise ValueError(f"{code}: score must be 0, 1 or 2, got {score!r}")
        rows.append({**key[code], "judge_model": model, "score": score, "raw": str(score)})
    rows.sort(key=lambda r: (r["id"], r["config"]))
    JUDGE.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"[import-judge] {len(rows)} rows -> {JUDGE}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    cmd, work = args[0], Path(args[1])
    if cmd == "export-answers":
        export_answers(work, int(args[2]) if len(args) > 2 else 20)
    elif cmd == "import-answers":
        import_answers(work, args[2])
    elif cmd == "export-judge":
        export_judge(work, int(args[2]) if len(args) > 2 else 8)
    elif cmd == "import-judge":
        import_judge(work, args[2])
    else:
        sys.exit(__doc__)
