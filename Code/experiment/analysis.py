"""Post-hoc declared statistical analysis and real-token measurement (plan item P0-4f).

The comparison, the rejection rule and the analysis plan were declared by the team on 2026-12-08, after the
runs and with the data available (docs/giao-thuc-phan-tich.md; the date is the team's own record, git has
no timestamp before 2026-12-11). B3 parameters (alpha, gamma) are equal in the pilot manifests since 2026-11-15; that does not prove they were fixed before the main-run data.

    python analysis.py                                   # main run + the two earlier runs
    python analysis.py runs/2026-12-05-80q-qwen3-claude  # one run only

Analysis protocol (docs/giao-thuc-phan-tich.md). Caveat: the protocol is
written after the runs exist, so it is a post-hoc declaration of which
comparison is primary; the B3 parameters themselves were fixed before any run.

- Unit of analysis: the question (n = 80); every comparison is paired.
- Confirmatory family (Holm, alpha = 0.05), retrieval metric sym_recall:
    H1 (RQ1, evidence unit): B1f - B1
    H2 (RQ2, graph value, PRIMARY): B3 - B1f
- Secondary family (Holm): the same two contrasts on answer correctness
  (mean of the two blind human graders, 0-2 scale).
- Everything else (other pairs, per-type splits, LLM-judge, sensitivity) is
  exploratory: reported with Holm over all 10 pairs for reference only.
- Effect = mean paired difference with a 95% paired bootstrap CI (10 000
  resamples of questions, seed 42); test = two-sided Wilcoxon signed-rank.
- Robustness to question dependence ("cluster_bootstrap"): questions that
  share any gold symbol are put in one cluster (connected components), and
  the RQ1/RQ2 retrieval CIs are recomputed by resampling whole clusters.

Token measurement: every packed context is rebuilt from the pinned corpus and
counted with two real BPE tokenizers (o200k_base via tiktoken, and the
Qwen2.5-Coder tokenizer). Claude's own tokenizer is not public and counting
through the API would send company code out, so it is not used.

Writes <run>/analysis.json for each run and results/analysis_summary.json.
"""
from __future__ import annotations

import csv
import json
import random
import sys
import urllib.request
from itertools import combinations
from pathlib import Path
from statistics import mean, median

import config as C
import metrics as M
import units as U
from run import ANSWER_PROMPT, _units_by_uid, read_jsonl

CONFIGS = ["B0", "B1", "B1f", "B2", "B3"]
CONFIRMATORY = [("RQ1", "B1f", "B1"), ("RQ2", "B3", "B1f")]
DEFAULT_RUNS = ["runs/2026-12-05-80q-qwen3-claude",
                "runs/2026-11-30-80q-mxbai-human-grading-final",
                "runs/2026-11-28-80q-claude"]
# The 2026-11-30 manifest was regenerated after the switch to qwen3-embedding and
# therefore names the wrong model; its retrieval.jsonl is byte-identical in metrics
# to the 2026-11-28 mxbai run. Record the model that actually produced the file.
EMBED_OVERRIDE = {"2026-11-30-80q-mxbai-human-grading-final": "mxbai-embed-large (manifest says qwen3; see data-provenance.md)"}
QWEN_TOKENIZER = Path("cache/tokenizers/qwen2.5-coder.json")
QWEN_URL = "https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct/resolve/main/tokenizer.json"


# ── statistics ───────────────────────────────────────────────────────────────

def paired_ci(diffs: list[float], iters: int = 10_000, seed: int = 42) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(mean(rng.choices(diffs, k=n)) for _ in range(iters))
    return round(means[int(0.025 * iters)], 4), round(means[int(0.975 * iters) - 1], 4)


def holm(pvalues: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values."""
    order = sorted(pvalues, key=pvalues.get)
    m, running, out = len(order), 0.0, {}
    for i, k in enumerate(order):
        running = max(running, min(1.0, (m - i) * pvalues[k]))
        out[k] = round(running, 4)
    return out


def contrast(values: dict[str, dict[str, float]], a: str, b: str) -> dict:
    ids = sorted(set(values[a]) & set(values[b]))
    xa, xb = [values[a][i] for i in ids], [values[b][i] for i in ids]
    diffs = [x - y for x, y in zip(xa, xb)]
    return {"a": a, "b": b, "n": len(ids), "mean_a": round(mean(xa), 4), "mean_b": round(mean(xb), 4),
            "diff": round(mean(diffs), 4), "ci95": paired_ci(diffs),
            "wins": sum(d > 0 for d in diffs), "ties": sum(d == 0 for d in diffs),
            "losses": sum(d < 0 for d in diffs), "p": round(M.wilcoxon(xa, xb), 4)}


def gold_clusters(questions: dict[str, dict]) -> list[list[str]]:
    """Connected components of questions linked by a shared gold symbol (union-find)."""
    parent = {q: q for q in questions}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    owner: dict[str, str] = {}
    for qid in sorted(questions):
        for sym in questions[qid].get("gold_symbols", []):
            if sym in owner:
                parent[find(qid)] = find(owner[sym])
            else:
                owner[sym] = qid
    groups: dict[str, list[str]] = {}
    for qid in sorted(questions):
        groups.setdefault(find(qid), []).append(qid)
    return sorted(groups.values())


def cluster_ci(diff_by_id: dict[str, float], clusters: list[list[str]],
               iters: int = 10_000, seed: int = 42) -> tuple[float, float]:
    """95% CI of the mean paired difference, resampling whole clusters
    (the mean is taken over all questions in the drawn clusters)."""
    sums = [(sum(diff_by_id[i] for i in c if i in diff_by_id), sum(i in diff_by_id for i in c))
            for c in clusters]
    sums = [t for t in sums if t[1]]
    rng = random.Random(seed)
    means = []
    for _ in range(iters):
        draw = rng.choices(sums, k=len(sums))
        means.append(sum(t for t, _ in draw) / sum(n for _, n in draw))
    means.sort()
    return round(means[int(0.025 * iters)], 4), round(means[int(0.975 * iters) - 1], 4)


def cluster_bootstrap(values: dict[str, dict[str, float]], questions: dict[str, dict],
                      pairs: list[tuple[str, str, str]]) -> dict:
    clusters = gold_clusters(questions)
    out = {"definition": "connected components of questions sharing any gold symbol; "
                         "10 000 cluster resamples, seed 42",
           "n_clusters": len(clusters), "n_questions": len(questions),
           "largest_cluster": max(map(len, clusters)) if clusters else 0,
           "singletons": sum(len(c) == 1 for c in clusters)}
    for name, a, b in pairs:
        ids = sorted(set(values[a]) & set(values[b]))
        diffs = {i: values[a][i] - values[b][i] for i in ids}
        out[name] = {"a": a, "b": b, "diff": round(mean(diffs.values()), 4),
                     "ci95_question": paired_ci(list(diffs.values())),
                     "ci95_cluster": cluster_ci(diffs, clusters)}
    return out


def family(values, pairs: list[tuple[str, str, str]]) -> dict:
    rows = {name: contrast(values, a, b) for name, a, b in pairs}
    adj = holm({k: r["p"] for k, r in rows.items()})
    for k, r in rows.items():
        r["p_holm"] = adj[k]
        r["significant_holm"] = adj[k] < 0.05
    return rows


# ── data ─────────────────────────────────────────────────────────────────────

def by_config(rows: list[dict], field: str) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {c: {} for c in CONFIGS}
    for r in rows:
        if r.get(field) is not None and r["config"] in out:
            out[r["config"]][r["id"]] = float(r[field])
    return out


def human_scores(d: Path) -> dict[str, dict[str, float]] | None:
    key_path = d / "grading_key.json"
    sheets = [d / f"grader_{n}_result.csv" for n in (1, 2)]
    if not key_path.exists() or not all(s.exists() for s in sheets):
        return None
    key = json.loads(key_path.read_text(encoding="utf-8"))
    per: dict[str, list[float]] = {}
    for s in sheets:
        with s.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row["score"].strip() != "":
                    per.setdefault(row["row"], []).append(float(row["score"]))
    out: dict[str, dict[str, float]] = {c: {} for c in CONFIGS}
    for code, scores in per.items():
        if len(scores) == 2 and code in key:
            out[key[code]["config"]][key[code]["id"]] = mean(scores)
    return out


def tokenizers():
    import tiktoken
    from tokenizers import Tokenizer
    if not QWEN_TOKENIZER.exists():
        QWEN_TOKENIZER.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(QWEN_URL, QWEN_TOKENIZER)   # public vocabulary file only
    o200k = tiktoken.get_encoding("o200k_base")
    qwen = Tokenizer.from_file(str(QWEN_TOKENIZER))
    return {"o200k_base": lambda t: len(o200k.encode(t, disallowed_special=())),
            "qwen2.5-coder": lambda t: len(qwen.encode(t).ids)}


def token_stats(retrieval: list[dict], questions: dict, toks) -> dict:
    lookup = _units_by_uid()
    out = {}
    for cfg in CONFIGS:
        rows = [r for r in retrieval if r["config"] == cfg]
        est, real = [], {k: [] for k in toks}
        prompt_real = {k: [] for k in toks}
        for r in rows:
            context = U.render_context([lookup[u] for u in r["packed"]])
            prompt = ANSWER_PROMPT.format(context=context, question=questions[r["id"]]["question"])
            est.append(U.estimate_tokens(context))
            for k, f in toks.items():
                real[k].append(f(context))
                prompt_real[k].append(f(prompt))
        stats = {"estimated_mean": round(mean(est), 1)}
        for k in toks:
            v = real[k]
            stats[k] = {"mean": round(mean(v), 1), "median": median(v), "min": min(v), "max": max(v),
                        "ratio_real_to_estimate": round(sum(v) / sum(est), 3),
                        "over_budget_share": round(sum(x > C.TOKEN_BUDGET for x in v) / len(v), 3),
                        "prompt_mean": round(mean(prompt_real[k]), 1)}
        out[cfg] = stats
    return out


def analyse(d: Path, toks) -> dict:
    q_path = d / "questions.json" if (d / "questions.json").exists() else C.QUESTIONS_PATH
    questions = {q["id"]: q for q in json.loads(q_path.read_text(encoding="utf-8"))["questions"]}
    retrieval = read_jsonl(d / "retrieval.jsonl")
    manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    recall = by_config(retrieval, "sym_recall")
    judge = by_config(read_jsonl(d / "judge.jsonl"), "score") if (d / "judge.jsonl").exists() else None
    human = human_scores(d)
    result = {"run": d.name,
              "embed_model": EMBED_OVERRIDE.get(d.name, manifest.get("params", {}).get("EMBED_MODEL")),
              "n_questions": len(questions),
              "confirmatory_retrieval": family(recall, CONFIRMATORY),
              "exploratory_retrieval_all_pairs": family(
                  recall, [(f"{a}-{b}", a, b) for a, b in combinations(CONFIGS, 2)])}
    result["cluster_bootstrap"] = cluster_bootstrap(recall, questions, CONFIRMATORY)
    if human:
        result["secondary_answer_human"] = family(human, CONFIRMATORY)
        result["human_mean_per_config"] = {c: round(mean(v.values()), 4) for c, v in human.items()}
    if judge:
        result["exploratory_answer_judge"] = family(judge, CONFIRMATORY)
    # Per-type splits: Holm over all 8 tests (4 types x 2 contrasts), exploratory.
    by_type: dict[str, dict] = {}
    for t in ("locate", "behavior", "trace", "impact"):
        ids = {i for i, q in questions.items() if q["type"] == t}
        sub = {c: {i: v for i, v in recall[c].items() if i in ids} for c in CONFIGS}
        by_type[t] = {name: contrast(sub, a, b) for name, a, b in CONFIRMATORY}
    adj = holm({f"{t}/{k}": r["p"] for t, rows in by_type.items() for k, r in rows.items()})
    for t, rows in by_type.items():
        for k, r in rows.items():
            r["p_holm"] = adj[f"{t}/{k}"]
            r["significant_holm"] = adj[f"{t}/{k}"] < 0.05
    result["exploratory_retrieval_by_type"] = by_type
    if toks:
        result["tokens"] = token_stats(retrieval, questions, toks)
    return result


def main(argv: list[str]) -> int:
    runs = [Path(a) for a in argv] or [Path(r) for r in DEFAULT_RUNS]
    try:
        toks = tokenizers()
    except Exception as exc:   # offline: still produce the statistics
        print(f"tokenizers unavailable ({exc}); skipping token measurement")
        toks = None
    summary = {}
    for d in runs:
        res = analyse(d, toks)
        (d / "analysis.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        h2 = res["confirmatory_retrieval"]["RQ2"]
        h1 = res["confirmatory_retrieval"]["RQ1"]
        cb = res["cluster_bootstrap"]
        summary[d.name] = {"embed_model": res["embed_model"], "RQ1_B1f-B1": h1, "RQ2_B3-B1f": h2,
                           "cluster_bootstrap": {"n_clusters": cb["n_clusters"],
                                                 "RQ1_ci95_cluster": cb["RQ1"]["ci95_cluster"],
                                                 "RQ2_ci95_cluster": cb["RQ2"]["ci95_cluster"]},
                           "answer_human": res.get("secondary_answer_human")}
        print(f"{d.name}: RQ1 {h1['diff']:+.3f} {h1['ci95']} p_holm={h1['p_holm']} | "
              f"RQ2 {h2['diff']:+.3f} {h2['ci95']} p_holm={h2['p_holm']} | "
              f"cluster CI ({cb['n_clusters']} clusters): RQ1 {cb['RQ1']['ci95_cluster']} "
              f"RQ2 {cb['RQ2']['ci95_cluster']}")
    out = Path("results/analysis_summary.json")
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
