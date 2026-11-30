"""
Evaluation pipeline for IT5440 research.

Measures 3 metrics for both Graphify (graph-based) and RAG (vector-based):

  1. keyword_recall@k  — % ground-truth keywords found in top-k retrieved items
  2. answer_faithfulness — LLM-as-judge: does the answer match ground truth? (0/1/2)
  3. retrieval_hit@k    — ground-truth source file appears in top-k retrieved items

Usage:
  # Run evaluation for both systems on all 50 QA pairs
  python eval_pipeline.py run

  # Print summary table from saved results
  python eval_pipeline.py summary

  # Compare two result files side-by-side
  python eval_pipeline.py compare rag_results.json graphify_results.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

OLLAMA_URL    = "http://127.0.0.1:11434"
JUDGE_MODEL   = "qwen2.5-coder:3b"   # LLM-as-judge

QA_PATH            = Path(__file__).parent / "qa_dataset.json"
RAG_RESULTS_PATH   = Path(__file__).parent / "rag_results.json"
GRAPHIFY_RESULTS_PATH = Path(__file__).parent / "graphify_results.json"
EVAL_REPORT_PATH   = Path(__file__).parent / "eval_report.json"

TOP_K_LIST = [1, 3, 5]  # recall@1, recall@3, recall@5


# ── LLM-as-judge ─────────────────────────────────────────────────────────────

JUDGE_PROMPT = """You are an evaluation judge. Compare the SYSTEM ANSWER to the GROUND TRUTH ANSWER for the given question.

Question: {question}

Ground Truth Answer:
{ground_truth}

System Answer:
{system_answer}

Score the system answer on a scale 0-2:
  2 = Correct and complete (covers the key facts in the ground truth)
  1 = Partially correct (some key facts present but missing important details)
  0 = Incorrect or missing (key facts absent or contradicted)

Reply with ONLY a single digit: 0, 1, or 2."""


def judge_answer(question: str, ground_truth: str, system_answer: str) -> int:
    """Ask the LLM judge to score a system answer. Returns 0, 1, or 2."""
    prompt = JUDGE_PROMPT.format(
        question=question,
        ground_truth=ground_truth,
        system_answer=system_answer,
    )
    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": JUDGE_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "0").strip()
        for ch in raw:
            if ch in "012":
                return int(ch)
    except Exception:
        pass
    return 0


# ── Metrics ───────────────────────────────────────────────────────────────────

def keyword_recall_at_k(keywords: list[str], retrieved_texts: list[str], k: int) -> float:
    """% of keywords found in the top-k retrieved texts."""
    if not keywords:
        return 0.0
    combined = " ".join(retrieved_texts[:k]).lower()
    hits = sum(1 for kw in keywords if kw.lower() in combined)
    return hits / len(keywords)


def source_hit_at_k(ground_truth_source: str, retrieved_files: list[str], k: int) -> int:
    """1 if the ground-truth source file appears in top-k retrieved files."""
    gt_base = Path(ground_truth_source).name.lower()
    for f in retrieved_files[:k]:
        if gt_base in Path(f).name.lower():
            return 1
    return 0


# ── Per-result scoring ────────────────────────────────────────────────────────

def score_result(qa_item: dict, result_item: dict) -> dict:
    """Compute all metrics for one QA pair."""
    question     = qa_item["question"]
    ground_truth = qa_item["answer"]
    keywords     = qa_item.get("keywords", [])
    gt_source    = qa_item.get("source", "")

    system_answer   = result_item.get("rag_answer", result_item.get("graphify_answer", ""))
    retrieved_texts = result_item.get("retrieved_texts", [])
    retrieved_files = result_item.get("retrieved_files", [])

    scores: dict = {
        "id": qa_item["id"],
        "level": qa_item["level"],
    }

    # keyword_recall@k
    for k in TOP_K_LIST:
        scores[f"kw_recall@{k}"] = round(
            keyword_recall_at_k(keywords, retrieved_texts, k), 3
        )

    # source_hit@k
    for k in TOP_K_LIST:
        scores[f"src_hit@{k}"] = source_hit_at_k(gt_source, retrieved_files, k)

    # faithfulness (LLM-as-judge)
    if system_answer:
        scores["faithfulness"] = judge_answer(question, ground_truth, system_answer)
    else:
        scores["faithfulness"] = 0

    return scores


# ── Aggregate ─────────────────────────────────────────────────────────────────

def aggregate(scored: list[dict], system_name: str) -> dict:
    """Compute mean metrics per level and overall."""
    levels = ["L1", "L2", "L3", "ALL"]
    agg: dict = {"system": system_name, "by_level": {}}

    for lvl in levels:
        subset = scored if lvl == "ALL" else [s for s in scored if s["level"] == lvl]
        if not subset:
            continue
        n = len(subset)
        entry: dict = {"n": n}
        for metric in [f"kw_recall@{k}" for k in TOP_K_LIST] + \
                      [f"src_hit@{k}" for k in TOP_K_LIST] + \
                      ["faithfulness"]:
            vals = [s[metric] for s in subset if metric in s]
            entry[metric] = round(sum(vals) / len(vals), 3) if vals else None
        agg["by_level"][lvl] = entry

    return agg


# ── Run ───────────────────────────────────────────────────────────────────────

def run_eval(results_path: Path, system_name: str) -> list[dict]:
    """Score all results in results_path using the QA ground truth."""
    qa_data = json.loads(QA_PATH.read_text(encoding="utf-8"))
    qa_map  = {q["id"]: q for q in qa_data["questions"]}

    results_data = json.loads(results_path.read_text(encoding="utf-8"))
    results      = results_data["results"]

    scored = []
    total  = len(results)
    for i, r in enumerate(results, 1):
        qid = r.get("id")
        if qid not in qa_map or "error" in r:
            continue
        print(f"[eval:{system_name}] {i}/{total}  {qid} ...", end=" ", flush=True)
        t0 = time.time()
        s = score_result(qa_map[qid], r)
        scored.append(s)
        print(f"faith={s['faithfulness']}  kw@5={s['kw_recall@5']:.2f}  ({time.time()-t0:.1f}s)")

    return scored


# ── Summary table ─────────────────────────────────────────────────────────────

def print_summary(agg: dict) -> None:
    sys_name = agg["system"]
    print(f"\n{'='*60}")
    print(f"  {sys_name}")
    print(f"{'='*60}")
    header = f"{'Level':<6} {'n':>4} {'kw@1':>6} {'kw@3':>6} {'kw@5':>6} " \
             f"{'src@1':>6} {'src@3':>6} {'src@5':>6} {'faith':>6}"
    print(header)
    print("-" * 60)
    for lvl in ["L1", "L2", "L3", "ALL"]:
        d = agg["by_level"].get(lvl)
        if not d:
            continue
        row = (
            f"{lvl:<6} {d['n']:>4} "
            f"{d.get('kw_recall@1', 0):>6.3f} "
            f"{d.get('kw_recall@3', 0):>6.3f} "
            f"{d.get('kw_recall@5', 0):>6.3f} "
            f"{d.get('src_hit@1', 0):>6.3f} "
            f"{d.get('src_hit@3', 0):>6.3f} "
            f"{d.get('src_hit@5', 0):>6.3f} "
            f"{d.get('faithfulness', 0):>6.3f}"
        )
        print(row)


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"

    if cmd == "run":
        report = {}
        for path, name in [
            (RAG_RESULTS_PATH,      "RAG-vector"),
            (GRAPHIFY_RESULTS_PATH, "Graphify-graph"),
        ]:
            if not path.exists():
                print(f"[skip] {path.name} not found — run the system first")
                continue
            scored = run_eval(path, name)
            agg    = aggregate(scored, name)
            report[name] = {"scores": scored, "aggregate": agg}
            print_summary(agg)

        EVAL_REPORT_PATH.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\nFull report saved → {EVAL_REPORT_PATH.name}")

    elif cmd == "summary":
        if not EVAL_REPORT_PATH.exists():
            print("No report found. Run: python eval_pipeline.py run")
            sys.exit(1)
        report = json.loads(EVAL_REPORT_PATH.read_text(encoding="utf-8"))
        for name, data in report.items():
            print_summary(data["aggregate"])

    elif cmd == "compare":
        if len(sys.argv) < 4:
            print("Usage: python eval_pipeline.py compare <rag_results.json> <graphify_results.json>")
            sys.exit(1)
        for path, name in [(Path(sys.argv[2]), "System-A"), (Path(sys.argv[3]), "System-B")]:
            scored = run_eval(path, name)
            print_summary(aggregate(scored, name))

    else:
        print(__doc__)
