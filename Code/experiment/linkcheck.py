"""Evidence-linkage check for one run: question -> retrieval -> context -> prompt
-> answer -> judge -> blind grading sheets, joined by content hashes.

    python linkcheck.py                       # check results/
    python linkcheck.py runs/<run_id> --write # refused without --write: it overwrites the reports

Writes <dir>/linkage.jsonl (one row per question/config pair, every hash) and
<dir>/linkage_report.json, and exits non-zero if any link is broken:

- retrieval, answers, judge and grading key must each cover the full
  question x config grid exactly once;
- every packed unit id must still resolve in the pinned corpus, so the
  context (and therefore the prompt) can be rebuilt byte for byte;
- every row of each returned grading sheet must carry the same question,
  reference answer and system answer as questions.json / answers.jsonl for
  the (question, config) pair its private row code maps to.

Hashes are sha256 (first 16 hex chars) of the exact UTF-8 text. The prompt is
rebuilt with run.ANSWER_PROMPT. Answer rows written by run.py answer /
claude_bridge.py import-answers also carry context_hash / prompt_hash taken at
generation time, and judge rows carry answer_hash; when present they must equal
the rebuilt hashes (older rows without them are still accepted). Without them
the check proves the stored files are mutually consistent, not when each was
produced.

Hashes cannot show that an answer was written from its own context, so the
report also carries a "grounding" section (grounding.py): answers whose code
identifiers are clearly better covered by another config's or another
question's context are listed as warnings. They do not make the check fail.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import config as C
import grounding as G
import retrievers as R
import units as U
from run import ANSWER_PROMPT, _units_by_uid, expected_pairs, read_jsonl, text_hash


# Answer-grading rubric the sheets were scored against (0/1/2, docs/human-protocols.md §2).
RUBRIC_VERSION = "human-protocols.md §2 (0/1/2)"


def h(text: str) -> str:
    return text_hash(text)


def file_hash(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else None


def _norm(text: str) -> str:
    """git autocrlf (or a spreadsheet editor) turns LF into CRLF inside CSV cells;
    compare content, not line endings."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def _by_pair(rows: list[dict], name: str, errors: list[str]) -> dict:
    out = {}
    for r in rows:
        pair = (r["id"], r["config"])
        if pair in out:
            errors.append(f"{name}: duplicate pair {pair}")
        out[pair] = r
    return out


def _sheet_path(d: Path, n: int) -> Path | None:
    """Prefer the returned copy (grader_N_result.csv) over the sheet sent out."""
    for name in (f"grader_{n}_result.csv", f"grader_{n}.csv"):
        if (d / name).exists():
            return d / name
    return None


def check(d: Path) -> dict:
    errors: list[str] = []
    q_path = d / "questions.json" if (d / "questions.json").exists() else C.QUESTIONS_PATH
    q_doc = json.loads(q_path.read_text(encoding="utf-8"))
    qs = {q["id"]: q for q in q_doc["questions"]}
    reference_version = q_doc.get("meta", {}).get("version")
    grid = expected_pairs(qs)
    manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8")) if (d / "manifest.json").exists() else {}
    run_id = manifest.get("run_id") or d.name

    retrieval = _by_pair(read_jsonl(d / "retrieval.jsonl"), "retrieval", errors)
    answers = _by_pair(read_jsonl(d / "answers.jsonl"), "answers", errors)
    judge = _by_pair(read_jsonl(d / "judge.jsonl"), "judge", errors)
    for name, rows in (("retrieval", retrieval), ("answers", answers), ("judge", judge)):
        if set(rows) != grid:
            errors.append(f"{name}: covers {len(set(rows) & grid)}/{len(grid)} pairs, "
                          f"{len(set(rows) - grid)} unexpected")

    key_path = d / "grading_key.json"
    key = json.loads(key_path.read_text(encoding="utf-8")) if key_path.exists() else {}
    code_of = {(v["id"], v["config"]): c for c, v in key.items()}
    if key and set(code_of) != grid:
        errors.append(f"grading_key: covers {len(set(code_of) & grid)}/{len(grid)} pairs")

    sheets: dict[int, dict] = {}
    crlf: dict[str, int] = {}   # rows equal only after newline normalisation (git autocrlf / editors)
    for n in (1, 2):
        path = _sheet_path(d, n)
        if path is None:
            continue
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = {r["row"]: r for r in csv.DictReader(f)}
        sheets[n] = {"file": path.name, "rows": rows}
        for code, row in rows.items():
            item = key.get(code)
            if item is None:
                errors.append(f"{path.name}: row {code} not in grading key")
                continue
            pair = (item["id"], item["config"])
            q, a = qs.get(pair[0]), answers.get(pair)
            if row["question_id"] != pair[0]:
                errors.append(f"{path.name}: {code} question_id {row['question_id']} != key {pair[0]}")
            if q and (_norm(row["question"]) != _norm(q["question"])
                      or _norm(row["reference_answer"]) != _norm(q["answer"])):
                errors.append(f"{path.name}: {code} question/reference text differs from questions.json")
            if a:
                if _norm(row["system_answer"]) != _norm(a["answer"]):
                    errors.append(f"{path.name}: {code} system_answer differs from answers.jsonl {pair}")
                elif row["system_answer"].strip() != a["answer"].strip():
                    crlf[path.name] = crlf.get(path.name, 0) + 1
        if key and set(rows) != set(key):
            errors.append(f"{path.name}: {len(set(key) - set(rows))} key rows missing, "
                          f"{len(set(rows) - set(key))} extra")

    lookup = _units_by_uid()
    graph_hash = file_hash(C.GRAPH_PATH)
    linkage = []
    contexts: dict[tuple[str, str], str] = {}   # for the grounding check
    gen_checked = {"context_hash": 0, "prompt_hash": 0, "answer_hash": 0}

    def verify_stored(where: str, field: str, stored, rebuilt: str) -> None:
        if stored is None:
            return          # older rows: hash not recorded at generation time
        gen_checked[field] += 1
        if stored != rebuilt:
            errors.append(f"{where}: stored {field} {stored} != rebuilt {rebuilt}")

    for qid, cfg in sorted(grid):
        q, r, a, j = qs[qid], retrieval.get((qid, cfg)), answers.get((qid, cfg)), judge.get((qid, cfg))
        row = {"run_id": run_id, "question_id": qid, "config": cfg,
               "corpus_commit": manifest.get("corpus_commit"),
               "question_hash": h(json.dumps(q, ensure_ascii=False, sort_keys=True)),
               "reference_version": reference_version, "rubric_version": RUBRIC_VERSION,
               "graph_hash": graph_hash, "embed_model": manifest.get("models_used", {}).get("embedding") or manifest.get("params", {}).get("EMBED_MODEL")}
        if r:
            missing = [u for u in r["packed"] if u not in lookup]
            if missing:
                errors.append(f"retrieval {qid}/{cfg}: {len(missing)} packed ids not in corpus")
            else:
                context = U.render_context([lookup[u] for u in r["packed"]])
                contexts[(qid, cfg)] = context
                prompt = ANSWER_PROMPT.format(context=context, question=q["question"])
                row.update(packed_ids=r["packed"], context_hash=h(context),
                           context_tokens_est=U.estimate_tokens(context), prompt_hash=h(prompt))
                if a:
                    verify_stored(f"answers {qid}/{cfg}", "context_hash", a.get("context_hash"), row["context_hash"])
                    verify_stored(f"answers {qid}/{cfg}", "prompt_hash", a.get("prompt_hash"), row["prompt_hash"])
        if a:
            row.update(answer_model=a.get("model"), answer_hash=h(a["answer"].strip()))
        if j:
            row.update(judge_model=j.get("judge_model"), judge_score=j.get("score"))
            if a:
                verify_stored(f"judge {qid}/{cfg}", "answer_hash", j.get("answer_hash"), row["answer_hash"])
        code = code_of.get((qid, cfg))
        if code:
            row["grade_code"] = code
            for n, s in sheets.items():
                g = s["rows"].get(code)
                row[f"grader_{n}_score"] = int(g["score"]) if g and g["score"].strip() else None
        linkage.append(row)

    # Warning only (never an error, never changes a score): does each answer name the
    # code of its own context, or that of another config / question? See grounding.py.
    grounding = G.check({p: a["answer"] for p, a in answers.items()}, contexts,
                        questions={qid: q["question"] for qid, q in qs.items()})

    out = d / "linkage.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in linkage), encoding="utf-8")
    report = {
        "run_id": run_id, "pairs": len(grid), "ok": not errors, "n_errors": len(errors),
        "errors": errors[:50],
        "files": {name: file_hash(d / name) for name in (
            "retrieval.jsonl", "answers.jsonl", "judge.jsonl", "grading_key.json",
            "grader_1.csv", "grader_2.csv", "grader_1_result.csv", "grader_2_result.csv",
            "manifest.json")} | {"questions.json": file_hash(q_path), "graph.json": graph_hash},
        "sheets_checked": {n: s["file"] for n, s in sheets.items()},
        "sheet_rows_crlf_only": crlf,
        "generation_hashes_checked": gen_checked,
        "grounding": grounding,
        "configs": list(R.CONFIGS),
    }
    (d / "linkage_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


EXPERIMENT_DIR = Path(__file__).resolve().parent


def is_under_runs(d: Path) -> bool:
    """True when d lies inside a frozen-run tree: a component named 'runs' below
    `experiment/`. Parent folders of the checkout (e.g. C:\\ci\\runs\\repo\\experiment) do
    not count. A path outside this checkout is judged below its last `experiment`
    folder if it has one, else on all its components (conservative)."""
    p = Path(d).resolve()
    try:
        parts = p.relative_to(EXPERIMENT_DIR).parts
    except ValueError:
        names = list(p.parts)
        idx = max((i for i, n in enumerate(names) if n.lower() == "experiment"), default=-1)
        parts = tuple(names[idx + 1:]) if idx >= 0 else tuple(names)
    return any(part.lower() == "runs" for part in parts)   # Windows paths ignore case: `Runs` counts


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    write = "--write" in args
    args = [a for a in args if a != "--write"]
    target = Path(args[0]) if args else C.RESULTS_DIR
    if is_under_runs(target) and not write:
        print(f"[linkcheck] refused: {target} is under runs/ and this command overwrites "
              "linkage.jsonl and linkage_report.json there. Frozen runs must not change; use "
              "`python reproduce.py` (it checks a copy). Pass --write only for a run you are building.",
              file=sys.stderr)
        return 2
    rep = check(target)
    print(f"[linkcheck] {rep['run_id']}: {rep['pairs']} pairs, "
          f"{'OK' if rep['ok'] else str(rep['n_errors']) + ' broken link(s)'}; sheets {rep['sheets_checked']}")
    for e in rep["errors"][:15]:
        print("  -", e)
    g = rep["grounding"]
    print(f"[linkcheck] grounding: {g['n_flagged']} of {g['answers_checked']} answers show possible "
          f"mismatches, read manually (warning only): {', '.join(g['flagged_pairs'][:20])}")
    qa = g.get("question_alignment", {})
    if "flagged_pairs" in qa:
        print(f"[linkcheck] question alignment (answer vs question text, warning only): "
              f"{qa['n_flagged']} of {qa['answers_checked']} flagged: {', '.join(qa['flagged_pairs'][:20])}")
    print(f"[linkcheck] grounding limits: {g['known_limits']}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
