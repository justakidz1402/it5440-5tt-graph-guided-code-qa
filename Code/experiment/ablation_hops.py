"""Exploratory ablation: B3 with hops=1 vs. the frozen hops=2 (all else fixed).

    python ablation_hops.py                                  # main run
    python ablation_hops.py runs/<run_id> [--json out.json]

Needs the pinned corpus/graph and the embedding model of the run (cached
symbol matrix in cache/, query vectors from Ollama). Recomputes B3 at hops=1
and hops=2 on the run's questions, checks that hops=2 reproduces the stored
B3 sym_recall per question, then reports paired contrasts (mean diff, 95%
paired bootstrap CI, Wilcoxon, wins/ties/losses) against hops=2 and B1f.
Not part of the primary analysis (declared 2026-12-08, after the data; see ERRATA): exploratory only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import analysis as A
import config as C
import metrics as M
import retrievers as R
import units as U
from run import read_jsonl

DEFAULT_RUN = C.ROOT / "runs" / "2026-12-05-80q-qwen3-claude"
TYPES = ("locate", "behavior", "trace", "impact")


def ablate(run_dir: Path) -> dict:
    questions = json.loads((run_dir / "questions.json").read_text(encoding="utf-8"))["questions"]
    stored = {(r["id"], r["config"]): r["sym_recall"] for r in read_jsonl(run_dir / "retrieval.jsonl")}
    vals: dict[str, dict[str, float]] = {"B3_h1": {}, "B3_h2": {}, "B1f": {}, "B3_stored": {}}
    for q in questions:
        for hops in (1, 2):
            ranked = R.b3_hybrid(q["question"], hops=hops)
            vals[f"B3_h{hops}"][q["id"]] = round(
                M.evidence_metrics(ranked, U.pack(ranked), q["gold_symbols"])["sym_recall"], 4)
        vals["B1f"][q["id"]] = stored[(q["id"], "B1f")]
        vals["B3_stored"][q["id"]] = stored[(q["id"], "B3")]
    mismatch = [i for i in vals["B3_h2"] if abs(vals["B3_h2"][i] - vals["B3_stored"][i]) > 1e-4]
    out = {"run": run_dir.name, "embed_model": C.EMBED_MODEL, "n": len(questions),
           "fixed": {"seeds": C.B3_SEEDS, "alpha": C.B3_ALPHA, "gamma": C.B3_GAMMA,
                     "pool": C.B3_DENSE_POOL},
           "hops2_reproduces_stored_B3": not mismatch, "hops2_mismatch_ids": mismatch,
           "mean": {k: round(sum(v.values()) / len(v), 4) for k, v in vals.items()},
           "contrasts": {"h1-h2": A.contrast(vals, "B3_h1", "B3_h2"),
                         "h1-B1f": A.contrast(vals, "B3_h1", "B1f"),
                         "h2-B1f": A.contrast(vals, "B3_h2", "B1f")},
           "by_type": {}}
    for t in TYPES:
        ids = {q["id"] for q in questions if q["type"] == t}
        out["by_type"][t] = {k: round(sum(v[i] for i in ids) / len(ids), 4)
                             for k, v in vals.items() if k != "B3_stored"}
    return out


def main(argv: list[str]) -> int:
    json_out = None
    if "--json" in argv:
        json_out = Path(argv[argv.index("--json") + 1])
        argv = argv[:argv.index("--json")] + argv[argv.index("--json") + 2:]
    run_dir = Path(argv[0]) if argv else DEFAULT_RUN
    if not run_dir.is_absolute() and not run_dir.exists():
        run_dir = C.ROOT / run_dir
    res = ablate(run_dir.resolve())
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if json_out:
        json_out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if res["hops2_reproduces_stored_B3"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
