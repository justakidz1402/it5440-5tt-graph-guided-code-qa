"""Open-source demo of the evidence-retrieval pipeline (no company corpus, no Claude).

    python examples/oss-demo/run_demo.py                 # B0+B2, plus B1/B1f/B3 if Ollama has the embedding
    python examples/oss-demo/run_demo.py --offline       # only B0 and B2 (no Ollama needed)
    python examples/oss-demo/run_demo.py --check         # also compare with expected_retrieval_summary.json
    python examples/oss-demo/run_demo.py --update-expected   # (maintainers) rewrite the expected file

Runs, from experiment/, with EXP_CORPUS_DIR / EXP_QUESTIONS_PATH / EXP_RESULTS_DIR pointed at this folder:
    goldtools.py check  ->  run.py retrieve --configs ...  ->  report.py
then writes retrieval_summary.json (latency left out: it is machine-dependent).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from statistics import mean

DEMO = Path(__file__).resolve().parent
EXPERIMENT = DEMO.parents[1]
EXPECTED = DEMO / "expected_retrieval_summary.json"
OFFLINE = ["B0", "B2"]
DENSE = ["B1", "B1f", "B3"]
METRICS = ["sym_recall", "all_found", "file_recall", "ctx_precision", "mrr", "hit@1", "hit@3", "hit@5",
           "ctx_tokens", "n_units"]
TOL = 1e-3


def demo_env(results_dir: Path) -> dict:
    env = dict(os.environ)
    env.update({"EXP_CORPUS_DIR": str(DEMO / "corpus"),
                "EXP_QUESTIONS_PATH": str(DEMO / "questions.json"),
                "EXP_RESULTS_DIR": str(results_dir),
                "EXP_CACHE_DIR": str(results_dir / "cache"),   # keep demo embeddings out of experiment/cache
                "PYTHONUTF8": "1"})
    return env


def embedding_available(env: dict) -> bool:
    """True when Ollama answers and has the configured embedding model."""
    import requests
    host = env.get("OLLAMA_HOST", "http://127.0.0.1:11434")
    model = env.get("EXP_EMBED_MODEL", "qwen3-embedding:0.6b")
    if env.get("EXP_EMBED_BACKEND", "ollama") != "ollama":
        return False
    try:
        tags = requests.get(f"{host}/api/tags", timeout=3).json().get("models", [])
    except Exception:
        return False
    return any(m.get("name") in (model, f"{model}:latest") for m in tags)


def _py(args: list[str], env: dict) -> None:
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=EXPERIMENT, env=env, check=True)


def summarise(retrieval: Path) -> dict:
    rows = [json.loads(line) for line in retrieval.read_text(encoding="utf-8").splitlines() if line.strip()]
    out = {}
    for cfg in dict.fromkeys(r["config"] for r in rows):
        rs = [r for r in rows if r["config"] == cfg]
        out[cfg] = {"mean": {m: round(mean(r[m] for r in rs), 4) for m in METRICS},
                    "sym_recall_by_question": {r["id"]: r["sym_recall"] for r in rs}}
    return out


PACK_TOL = {"ctx_tokens": 0.005, "n_units": 1.0}   # ctx_tokens: relative (0.5%); n_units: absolute


def compare(actual: dict, expected: dict, configs: list[str]) -> list[str]:
    diffs = []
    for cfg in configs:
        if cfg not in expected:
            diffs.append(f"{cfg}: no expected values")
            continue
        for sect in ("mean", "sym_recall_by_question"):
            for k, v in expected[cfg][sect].items():
                a = actual.get(cfg, {}).get(sect, {}).get(k)
                # Packing size can shift by one unit at the token-budget edge when the local
                # embedding server's arithmetic differs slightly (seen with Ollama 0.40.22: B1f/B3
                # ctx_tokens 2955 vs 2951, recall metrics identical). Quality metrics stay exact.
                tol = PACK_TOL.get(k, TOL) if sect == "mean" else TOL
                tol = tol * abs(v) if k == "ctx_tokens" else tol
                if a is None or abs(a - v) > tol:
                    diffs.append(f"{cfg} {sect}.{k}: got {a}, expected {v}")
    return diffs


def run(configs: list[str], results_dir: Path) -> dict:
    env = demo_env(results_dir)
    _py(["goldtools.py", "check"], env)
    _py(["run.py", "retrieve", "--configs", ",".join(configs)], env)
    _py(["report.py"], env)
    summary = summarise(results_dir / "retrieval.jsonl")
    (results_dir / "retrieval_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="only B0 and B2 (no Ollama)")
    ap.add_argument("--check", action="store_true", help="compare with expected_retrieval_summary.json")
    ap.add_argument("--update-expected", action="store_true")
    ap.add_argument("--out", type=Path, default=Path(os.getenv("EXP_RESULTS_DIR", DEMO / "out")))
    a = ap.parse_args()
    results_dir = a.out.resolve()
    configs = list(OFFLINE)
    if not a.offline:
        if embedding_available(demo_env(results_dir)):
            configs += DENSE
        else:
            print("[demo] Ollama/embedding not reachable: running B0 and B2 only")
    summary = run(configs, results_dir)
    print(f"[demo] results in {results_dir}")
    for cfg, s in summary.items():
        print(f"[demo] {cfg}: sym_recall={s['mean']['sym_recall']:.3f} all_found={s['mean']['all_found']:.3f} "
              f"mrr={s['mean']['mrr']:.3f}")
    if a.update_expected:
        old = json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}
        merged = {c: summary.get(c, old.get(c)) for c in OFFLINE + DENSE if c in summary or c in old}
        EXPECTED.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        print(f"[demo] wrote {EXPECTED.name}")
    if a.check:
        diffs = compare(summary, json.loads(EXPECTED.read_text(encoding="utf-8")), configs)
        print("[demo] CHECK " + ("PASS" if not diffs else "FAIL\n  " + "\n  ".join(diffs)))
        return 1 if diffs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
