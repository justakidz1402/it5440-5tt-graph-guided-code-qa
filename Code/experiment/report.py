"""Aggregate results into the tables used in the report (Markdown).

    python report.py                      # -> results/REPORT.md
    python report.py runs/<run_id>        # rebuild a frozen run's REPORT.md in place
    (equivalently: EXP_RESULTS_DIR=runs/<run_id> python report.py)
"""
from __future__ import annotations

import json
from collections import defaultdict
from statistics import mean

import config as C
import metrics as M
from run import (ANSWERS, GRADING_REPORT, JUDGE, MANIFEST, RETRIEVAL, SENSITIVITY,
                  USER_STUDY, USER_STUDY_REPORT, load_questions, read_jsonl)

ORDER = ["B0", "B1", "B1f", "B2", "B3"]
NAMES = {"B0": "BM25 (chunks)", "B1": "Dense RAG (chunks)", "B1f": "Dense (symbols)",
         "B2": "Graphify (keyword+BFS)", "B3": "Hybrid: dense seeds + graph proximity"}
TYPES = ["locate", "behavior", "trace", "impact"]
METRICS = ["sym_recall", "all_found", "file_recall", "ctx_precision", "mrr", "hit@1", "hit@5"]


def _fmt(x: float) -> str:
    return f"{x:.3f}"


def _by(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[key(r)].append(r)
    return out


def table_overall(rows) -> list[str]:
    by_cfg = _by(rows, lambda r: r["config"])
    lines = ["| Config | " + " | ".join(METRICS) + " | sym_recall 95% CI | tokens | latency (s) |",
             "|---" * (len(METRICS) + 4) + "|"]
    for c in ORDER:
        rs = by_cfg.get(c)
        if not rs:
            continue
        vals = [_fmt(mean(r[m] for r in rs)) for m in METRICS]
        lo, hi = M.bootstrap_ci([r["sym_recall"] for r in rs])
        lines.append(f"| **{c}** {NAMES[c]} | " + " | ".join(vals) +
                     f" | [{lo:.2f}, {hi:.2f}] | {mean(r['ctx_tokens'] for r in rs):.0f} | "
                     f"{mean(r['latency_s'] for r in rs):.3f} |")
    return lines


def table_split(rows, metric: str, groups: list, key, label) -> list[str]:
    by = _by(rows, lambda r: (r["config"], key(r)))
    lines = [f"| Config | " + " | ".join(f"{label(g)} (n={sum(1 for r in rows if r['config'] == 'B0' and key(r) == g)})"
                                       for g in groups) + " |", "|---" * (len(groups) + 1) + "|"]
    for c in ORDER:
        if not any(r["config"] == c for r in rows):
            continue
        cells = [_fmt(mean(r[metric] for r in by[(c, g)])) if by.get((c, g)) else "-" for g in groups]
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    return lines


def table_tests(rows, metric: str, against: str = "B3") -> list[str]:
    by = {(r["config"], r["id"]): r[metric] for r in rows}
    ids = sorted({r["id"] for r in rows})
    if (against, ids[0]) not in by:      # partial run, e.g. the offline demo (B0/B2 only)
        return [f"_{against} is not in this run._"]
    lines = [f"| {against} vs | mean diff | wins / ties / losses | Wilcoxon p |", "|---|---|---|---|"]
    for c in ORDER:
        if c == against or (c, ids[0]) not in by:
            continue
        a = [by[(against, i)] for i in ids]
        b = [by[(c, i)] for i in ids]
        d = [x - y for x, y in zip(a, b)]
        wins, ties = sum(x > 0 for x in d), sum(x == 0 for x in d)
        lines.append(f"| {c} | {mean(d):+.3f} | {wins} / {ties} / {len(d) - wins - ties} | {M.wilcoxon(a, b):.4f} |")
    return lines


def table_answers() -> list[str]:
    ans = read_jsonl(ANSWERS)
    if not ans:
        return ["_No answers generated yet._"]
    judge = {(j["id"], j["config"]): j["score"] for j in read_jsonl(JUDGE)}
    gold = {q["id"]: q["gold_symbols"] for q in load_questions()}
    by = _by(ans, lambda a: a["config"])
    lines = ["| Config | n | gold names mentioned | judge mean (0-2, reference only) | prompt tokens | output tokens | gen time (s) |",
             "|---|---|---|---|---|---|---|"]
    for c in ORDER:
        rs = by.get(c)
        if not rs:
            continue
        scores = [judge.get((a["id"], c)) for a in rs]
        scores = [s for s in scores if s is not None]
        js = f"{mean(scores):.2f} (n={len(scores)})" if scores else "-"
        mention = mean(M.answer_mentions(a["answer"], gold[a["id"]]) for a in rs)
        times = [a["gen_s"] for a in rs if a.get("gen_s") is not None]
        gen = f"{mean(times):.1f}" if times else "-"
        lines.append(f"| {c} | {len(rs)} | {mention:.3f} | {js} | {mean(a['prompt_tokens'] or 0 for a in rs):.0f} | "
                     f"{mean(a['output_tokens'] or 0 for a in rs):.0f} | {gen} |")
    return lines


def table_grading() -> list[str]:
    if not GRADING_REPORT.exists():
        return []
    g = json.loads(GRADING_REPORT.read_text(encoding="utf-8"))
    lines = ["## Blind grading (answer correctness)", "",
             f"- Graded {g['n_graded']}/{g['n_total']} rows; Cohen's kappa (weighted): "
             f"{g['kappa'] if g['kappa'] is not None else 'n/a'}", "",
             "| Config | mean (0-2) | n |", "|---|---|---|"]
    for c in ORDER:
        v = g["by_config"].get(c)
        if v:
            lines.append(f"| {c} | {v['mean']} | {v['n']} |")
    return lines + [""]


def table_user_study() -> list[str]:
    if not USER_STUDY_REPORT.exists():
        return []
    s = json.loads(USER_STUDY_REPORT.read_text(encoding="utf-8"))
    lines = ["## User study (RQ3)", "",
             f"- {s['n_participants']} participants, {s['n_rows']} rows, "
             f"{s['paired_n']} paired on both conditions", "",
             "| Metric | tool | no_tool | Wilcoxon p |", "|---|---|---|---|",
             f"| seconds | {s['seconds']['tool_mean']} | {s['seconds']['no_tool_mean']} | "
             f"{s['seconds']['wilcoxon_p']} |",
             f"| score (0-2) | {s['score']['tool_mean']} | {s['score']['no_tool_mean']} | "
             f"{s['score']['wilcoxon_p']} |",
             "", "| Condition | completion rate |", "|---|---|"]
    for cond, rate in s["completion_rate"].items():
        lines.append(f"| {cond} | {rate} |")
    if s["n4_precision_recall"]:
        lines += ["", "| N4 condition | precision | recall |", "|---|---|---|"]
        for cond, pr in s["n4_precision_recall"].items():
            lines.append(f"| {cond} | {pr['precision']} | {pr['recall']} |")
    return lines + [""]


def _models_line(man: dict) -> list[str]:
    """Prefer what actually produced the run (manifest "models_used") over the
    configured Ollama defaults in "models"/"params", which may be stale."""
    used = man.get("models_used")
    if isinstance(used, dict) and any(used.get(k) for k in ("embedding", "answer", "judge")):
        def fmt(v):
            return ", ".join(map(str, v)) if isinstance(v, list) else str(v or "-")
        lines = ["- Models used: " + "; ".join(f"{k}: {fmt(used.get(k))}"
                                               for k in ("embedding", "answer", "judge"))]
        digests = [f"{k} ({v[:12]})" for k, v in man.get("models", {}).items() if v]
        if digests:
            lines.append("- Ollama digests: " + ", ".join(digests))
        return lines
    models = ", ".join(f"{k} ({(v or '')[:12]})" for k, v in man["models"].items())
    return [f"- Models: {models}"]


def main() -> None:
    rows = read_jsonl(RETRIEVAL)
    man = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    out = ["# Experiment results (auto-generated by report.py)", ""]
    metadata = json.loads(C.QUESTIONS_PATH.read_text(encoding="utf-8")).get("meta", {})
    if str(metadata.get("status", "")).startswith("DRAFT"):
        out += ["> **Provisional / awaiting company validation.** The gold answers are DRAFT.",
                ""]
    if man:
        out += [f"- Corpus commit: `{man['corpus_commit']}`; files: {man['corpus_files']}; "
                f"graph: {man['graph']['nodes']} nodes / {man['graph']['edges']} edges "
                f"(graphify {man['graph']['graphify_version']})",
                f"- Units: {man['units']['symbols']} symbols, {man['units']['chunks']} chunks; questions: {man['questions']}",
                *_models_line(man),
                f"- Token budget per answer: {man['params']['TOKEN_BUDGET']}; created {man['created_utc']}", ""]
    out += ["## Retrieval / evidence quality (all questions)", ""] + table_overall(rows) + [""]
    out += ["## Symbol recall by question type", ""] + table_split(rows, "sym_recall", TYPES, lambda r: r["type"], str) + [""]
    out += ["## All gold symbols found, by question type", ""] + table_split(rows, "all_found", TYPES, lambda r: r["type"], str) + [""]
    out += ["## Symbol recall: lexical vs. descriptive questions", ""] + \
        table_split(rows, "sym_recall", [True, False], lambda r: r["lexical"],
                    lambda g: "names identifier" if g else "describes behaviour") + [""]
    out += ["## Paired tests on symbol recall (per question)", ""] + table_tests(rows, "sym_recall") + [""]
    out += ["## Paired tests: B2 vs. the others (reference, exploratory)", ""] + table_tests(rows, "sym_recall", against="B2") + [""]
    sens = read_jsonl(SENSITIVITY)
    if sens:
        out += ["## B3 sensitivity (not used for tuning)", "",
                "| alpha | gamma | seeds | hops | caller_boost | sym_recall | locate | behavior | trace | impact |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for s in sens:
            type_cells = " | ".join(
                f"{s[f'sym_recall_{t}']:.3f}" if s.get(f"sym_recall_{t}") is not None else "-"
                for t in TYPES
            )
            out.append(f"| {s['alpha']} | {s['gamma']} | {s['seeds']} | {s['hops']} | "
                        f"{s.get('impact_caller_boost', False)} | "
                        f"{s['sym_recall']:.3f} | {type_cells} |")
        out.append("")
    out += ["## Answers (LLM judge is a reference signal, not ground truth)", ""] + table_answers() + [""]
    out += table_grading() or ["## Blind grading (answer correctness)", "",
                              "_Pending independent human scores._", ""]
    # RQ3 belongs to a run only when its participant data is in the run directory.
    if USER_STUDY_REPORT.exists():
        out += table_user_study()
    elif USER_STUDY.exists():
        out += ["## User study (RQ3)", "", "_user_study.csv present; run `python run.py userstudy`._", ""]
    path = C.RESULTS_DIR / "REPORT.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    import sys
    from pathlib import Path
    if len(sys.argv) > 1:
        import report as _report    # the importable module (not __main__) is the one repointed
        import reproduce
        target = Path(sys.argv[1])
        if not target.is_absolute() and not target.exists():
            target = C.ROOT / target
        with reproduce.pointed_at(target.resolve()):
            _report.main()
    else:
        main()
