"""Experiment runner.

    python run.py retrieve            # all configs x all questions -> results/retrieval.jsonl
    python run.py answer [--configs B1,B3]   # LLM answers from packed context (resumable)
    python run.py judge               # reference LLM judge (NOT ground truth)
    python run.py sheet               # blinded CSV for the two human graders
    python run.py kappa               # Cohen's kappa + per-config mean from the filled grading sheet
    python run.py userstudy           # RQ3 analysis from results/user_study.csv
    python run.py sensitivity         # B3 alpha/gamma/seeds grid (reported, never tuned on)
    python run.py manifest            # run manifest (P3 reporting protocol)
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import random
import secrets
import sys
import time
from datetime import datetime, timezone
from statistics import mean

import requests

import config as C
import metrics as M
import retrievers as R
import units as U

RETRIEVAL = C.RESULTS_DIR / "retrieval.jsonl"
ANSWERS = C.RESULTS_DIR / "answers.jsonl"
JUDGE = C.RESULTS_DIR / "judge.jsonl"
SHEET = C.RESULTS_DIR / "grading_sheet.csv"
GRADER_1 = C.RESULTS_DIR / "grader_1.csv"
GRADER_2 = C.RESULTS_DIR / "grader_2.csv"
SHEET_KEY = C.RESULTS_DIR / "grading_key.json"
GRADING_REPORT = C.RESULTS_DIR / "grading_report.json"
USER_STUDY = C.RESULTS_DIR / "user_study.csv"
USER_STUDY_REPORT = C.RESULTS_DIR / "user_study_report.json"
SENSITIVITY = C.RESULTS_DIR / "b3_sensitivity.jsonl"
MANIFEST = C.RESULTS_DIR / "manifest.json"


def load_questions() -> list[dict]:
    return json.loads(C.QUESTIONS_PATH.read_text(encoding="utf-8"))["questions"]


def _write_jsonl(path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def text_hash(text: str) -> str:
    """sha256 of the exact UTF-8 text, first 16 hex chars (same as linkcheck.h)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def read_jsonl(path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def retrieve_one(cfg: str, question: str) -> tuple[list[U.Unit], list[U.Unit], float]:
    R.query_vector.cache_clear()       # latency must include embedding the query
    t0 = time.perf_counter()
    ranked = R.CONFIGS[cfg](question)
    latency = time.perf_counter() - t0
    return ranked, U.pack(ranked), latency


def cmd_retrieve(configs: list[str]) -> list[dict]:
    rows = []
    qs = load_questions()
    for cfg in configs:
        R.CONFIGS[cfg](qs[0]["question"])          # warm caches so latency is per-query
        for q in qs:
            ranked, packed, latency = retrieve_one(cfg, q["question"])
            m = M.evidence_metrics(ranked, packed, q["gold_symbols"])
            rows.append({"id": q["id"], "type": q["type"], "lexical": q["lexical"], "config": cfg,
                         **{k: round(v, 4) if isinstance(v, float) else v for k, v in m.items()},
                         "latency_s": round(latency, 4),
                         "packed": [u.uid for u in packed]})
        print(f"[retrieve] {cfg}: mean sym_recall="
              f"{sum(r['sym_recall'] for r in rows if r['config'] == cfg) / len(qs):.3f}")
    _write_jsonl(RETRIEVAL, rows)
    return rows


# ── answering ────────────────────────────────────────────────────────────────

ANSWER_PROMPT = """You are helping a developer understand a codebase.
Answer the question using ONLY the code context below. Name the exact functions/classes
(and files) involved. If the context is not sufficient, say what is missing.

Context:
{context}

Question: {question}

Answer:"""


def generate(prompt: str, model: str = C.CHAT_MODEL, num_predict: int = 400) -> tuple[str, dict]:
    options = {"temperature": C.TEMPERATURE, "seed": C.SEED, "num_ctx": C.NUM_CTX,
               "num_predict": num_predict}
    r = requests.post(f"{C.OLLAMA_URL}/api/generate", json={
        "model": model, "prompt": prompt, "stream": False, "options": options}, timeout=900)
    r.raise_for_status()
    body = r.json()
    answer = body.get("response", "").strip()
    if not answer:
        raise ValueError("Ollama returned an empty answer")
    return answer, {
        "prompt_tokens": body.get("prompt_eval_count"), "output_tokens": body.get("eval_count"),
        "gen_s": round((body.get("total_duration") or 0) / 1e9, 2)}


def _units_by_uid() -> dict[str, U.Unit]:
    d = {u.uid: u for u in U.chunk_units()}
    d.update(U.symbol_index())
    return d


def cmd_answer(configs: list[str]) -> None:
    qs = {q["id"]: q for q in load_questions()}
    done = {(r["id"], r["config"]) for r in read_jsonl(ANSWERS)}
    lookup = _units_by_uid()
    todo = [r for r in read_jsonl(RETRIEVAL) if r["config"] in configs and (r["id"], r["config"]) not in done]
    ANSWERS.parent.mkdir(parents=True, exist_ok=True)
    with ANSWERS.open("a", encoding="utf-8") as f:
        for i, r in enumerate(todo, 1):
            q = qs[r["id"]]
            context = U.render_context([lookup[u] for u in r["packed"]])
            prompt = ANSWER_PROMPT.format(context=context, question=q["question"])
            text, stats = generate(prompt)
            # hashes recorded at generation time; linkcheck.py re-derives and compares them
            row = {"id": r["id"], "config": r["config"], "model": C.CHAT_MODEL, "answer": text, **stats,
                   "context_hash": text_hash(context), "prompt_hash": text_hash(prompt)}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[answer] {i}/{len(todo)} {r['id']} {r['config']} ({stats['gen_s']}s)")


# ── reference judge + human grading sheet ────────────────────────────────────

JUDGE_PROMPT = """You grade answers about a codebase against a reference answer written by engineers.

Question: {question}
Reference answer: {reference}
Candidate answer: {candidate}

Score 2 if the candidate states the key facts and names the right functions,
1 if it is partially correct or misses important parts, 0 if it is wrong or says the information is missing.
Reply with a single digit (0, 1 or 2)."""


def cmd_judge() -> None:
    qs = {q["id"]: q for q in load_questions()}
    done = {(r["id"], r["config"]) for r in read_jsonl(JUDGE)}
    todo = [a for a in read_jsonl(ANSWERS) if (a["id"], a["config"]) not in done]
    with JUDGE.open("a", encoding="utf-8") as f:
        for i, a in enumerate(todo, 1):
            q = qs[a["id"]]
            raw, _ = generate(JUDGE_PROMPT.format(question=q["question"], reference=q["answer"],
                                                  candidate=a["answer"]), model=C.JUDGE_MODEL, num_predict=5)
            score = next((int(c) for c in raw if c in "012"), None)
            f.write(json.dumps({"id": a["id"], "config": a["config"], "judge_model": C.JUDGE_MODEL,
                                "score": score, "raw": raw,
                                "answer_hash": text_hash(a["answer"].strip())}) + "\n")
            f.flush()
            print(f"[judge] {i}/{len(todo)} {a['id']} {a['config']} -> {score}")


def expected_pairs(questions: dict) -> set[tuple[str, str]]:
    return {(qid, cfg) for qid in questions for cfg in R.CONFIGS}


def cmd_sheet() -> None:
    """Create separate blinded copies after verifying all answers are present."""
    paths = (GRADER_1, GRADER_2, SHEET_KEY)
    if any(path.exists() for path in (*paths, SHEET, GRADING_REPORT)):
        raise ValueError("grading files already exist; preserve them and use a fresh run directory")
    qs = {q["id"]: q for q in load_questions()}
    answers = read_jsonl(ANSWERS)
    pairs = {(a["id"], a["config"]) for a in answers}
    if len(pairs) != len(answers):
        raise ValueError("duplicate question/config pair in answers")
    if not pairs or pairs != expected_pairs(qs):
        raise ValueError("answers must cover every question/config pair")
    if any(not isinstance(a["answer"], str) or not a["answer"].strip() for a in answers):
        raise ValueError("answers contain empty or invalid text")
    key, rows = {}, []
    for a in answers:
        code = "r_" + secrets.token_hex(16)
        while code in key:
            code = "r_" + secrets.token_hex(16)
        q = qs[a["id"]]
        key[code] = {"id": a["id"], "config": a["config"]}
        rows.append((code, a["id"], q["question"], q["answer"], a["answer"], "", ""))
    SHEET_KEY.parent.mkdir(parents=True, exist_ok=True)
    for path in (GRADER_1, GRADER_2):
        random.SystemRandom().shuffle(rows)
        with path.open("x", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["row", "question_id", "question", "reference_answer",
                             "system_answer", "score", "note"])
            writer.writerows(rows)
    with SHEET_KEY.open("x", encoding="utf-8") as handle:
        json.dump(key, handle, indent=2)
    print(f"[sheet] {len(rows)} rows per grader; {SHEET_KEY.name} is for the coordinator")


def unique_json_keys(items: list[tuple]) -> dict:
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate key entry: {key}")
        result[key] = value
    return result


def read_grades(path, key: dict, score_columns: tuple[str, ...]) -> dict:
    grades = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns) or not {"row", "question_id", *score_columns}.issubset(columns):
            raise ValueError(f"{path.name}: invalid CSV headers")
        for row in reader:
            where = f"{path.name}:{reader.line_num}"
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{where}: malformed CSV row")
            code = row["row"]
            if code in grades:
                raise ValueError(f"{where}: duplicate row {code}")
            if code not in key:
                raise ValueError(f"{where}: unknown row {code}")
            if row["question_id"] != key[code]["id"]:
                raise ValueError(f"{where}: question_id does not match key for row {code}")
            scores = tuple(row[col].strip() for col in score_columns)
            if any(value not in ("", "0", "1", "2") for value in scores):
                raise ValueError(f"{where}: invalid score; use 0, 1, 2 or a blank")
            grades[code] = tuple(int(value) if value else None for value in scores)
    if missing := key.keys() - grades.keys():
        raise ValueError(f"{path.name}: missing {len(missing)} expected row(s)")
    return grades


def _returned(sent: "Path") -> "Path":
    result = sent.with_name(sent.stem + "_result" + sent.suffix)
    return result if result.exists() else sent


def cmd_kappa(require_final: bool = False) -> dict:
    """Merge by private row ID and validate independent or legacy grades."""
    if not SHEET_KEY.exists():
        raise ValueError("missing grading key; run sheet first")
    key = json.loads(SHEET_KEY.read_text(encoding="utf-8"), object_pairs_hook=unique_json_keys)
    if not isinstance(key, dict) or not key:
        raise ValueError("grading key must be a nonempty mapping")
    questions = {q["id"]: q for q in load_questions()}
    pairs = set()
    for code, item in key.items():
        if (not code or not isinstance(item, dict) or not isinstance(item.get("id"), str)
                or item["id"] not in questions or not isinstance(item.get("config"), str)
                or item["config"] not in R.CONFIGS):
            raise ValueError(f"invalid grading key entry: {code}")
        pair = item["id"], item["config"]
        if pair in pairs:
            raise ValueError(f"duplicate question/config pair in grading key: {pair}")
        pairs.add(pair)

    full_scope = pairs == expected_pairs(questions)
    # grader_N.csv is the blank sheet that was sent; the returned copy is
    # grader_N_result.csv. Read the returned copy when it exists.
    g1, g2 = (_returned(p) for p in (GRADER_1, GRADER_2))
    if g1.exists() or g2.exists():
        if SHEET.exists():
            raise ValueError("both legacy and independent sheets exist; select one dataset")
        if not full_scope:
            raise ValueError("grading key does not cover the full question/config grid")
        scores_1 = read_grades(g1, key, ("score",)) if g1.exists() else {}
        scores_2 = read_grades(g2, key, ("score",)) if g2.exists() else {}
        grades = {code: (scores_1.get(code, (None,))[0], scores_2.get(code, (None,))[0]) for code in key}
    elif SHEET.exists():
        grades = read_grades(SHEET, key, ("grader_1 (0/1/2)", "grader_2 (0/1/2)"))
    else:
        raise ValueError("missing grading sheets")

    paired = [(code, a, b) for code, (a, b) in grades.items() if a is not None and b is not None]
    complete = len(paired) == len(key)
    if require_final and (not complete or not full_scope):
        raise ValueError("incomplete grades or benchmark coverage; final report requires the entire grid")
    g1 = [a for _, a, _ in paired]
    g2 = [b for _, _, b in paired]
    kappa = M.cohen_kappa(g1, g2)
    counts = M.agreement_counts(g1, g2)
    agreement = sum(counts[i][i] for i in range(3)) / len(paired) if paired else None
    by_config: dict[str, list[float]] = {}
    if complete and full_scope:
        for code, a, b in paired:
            by_config.setdefault(key[code]["config"], []).append((a + b) / 2)
    report = {
        "schema_version": 2,
        "status": "final" if complete and full_scope else "partial",
        "scope": "full_benchmark" if full_scope else "legacy_subset",
        "n_graded": len(paired),
        "n_total": len(key),
        "coverage": {"grader_1": sum(a is not None for a, _ in grades.values()),
                     "grader_2": sum(b is not None for _, b in grades.values()),
                     "paired": len(paired), "total": len(key)},
        "kappa": round(kappa, 4) if kappa is not None else None,
        "kappa_status": "defined" if kappa is not None else "undefined",
        "kappa_reason": None if kappa is not None else (
            "zero_expected_disagreement" if paired else "no_paired_ratings"),
        "kappa_weights": "linear",
        "observed_agreement": round(agreement, 4) if agreement is not None else None,
        "confusion_matrix": counts,
        "by_config": {c: {"mean": round(mean(v), 4), "n": len(v)} for c, v in by_config.items()},
    }
    GRADING_REPORT.parent.mkdir(parents=True, exist_ok=True)
    GRADING_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[kappa] {report['status']}: {len(paired)}/{len(key)} paired, kappa={report['kappa']}")
    if complete and full_scope and kappa is not None and kappa < 0.6:
        print("[kappa] kappa < 0.6; review the rubric and re-grade 20% per docs/human-protocols.md")
    return report


def cmd_userstudy() -> dict:
    """Paired tool-vs-no_tool comparison (by participant) from the RQ3 user study CSV."""
    if not USER_STUDY.exists():
        print(f"[userstudy] missing {USER_STUDY.name}; see docs/human-protocols.md section 3")
        return {}
    with USER_STUDY.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        try:
            r["seconds"] = float(r["seconds"])
            r["completed"] = r["completed"].strip() in ("1", "true", "True", "yes")
            r["score"] = int(r["score"])
        except ValueError as e:
            raise ValueError(f"[userstudy] bad row participant={r['participant']} "
                             f"task={r['task']} condition={r['condition']}: {e}") from e

    by_participant: dict[str, dict[str, list[dict]]] = {}
    for r in rows:
        by_participant.setdefault(r["participant"], {"tool": [], "no_tool": []})[r["condition"]].append(r)
    paired_seconds_tool, paired_seconds_notool, paired_score_tool, paired_score_notool = [], [], [], []
    for conds in by_participant.values():
        if conds["tool"] and conds["no_tool"]:
            paired_seconds_tool.append(mean(x["seconds"] for x in conds["tool"]))
            paired_seconds_notool.append(mean(x["seconds"] for x in conds["no_tool"]))
            paired_score_tool.append(mean(x["score"] for x in conds["tool"]))
            paired_score_notool.append(mean(x["score"] for x in conds["no_tool"]))

    by_task: dict[str, dict[str, list[dict]]] = {}
    for r in rows:
        by_task.setdefault(r["task"], {"tool": [], "no_tool": []})[r["condition"]].append(r)
    task_summary = {
        t: {cond: ({"mean_seconds": round(mean(x["seconds"] for x in rs), 4),
                    "mean_score": round(mean(x["score"] for x in rs), 4)} if rs else None)
            for cond, rs in conds.items()}
        for t, conds in by_task.items()
    }

    n4_by_cond = {cond: [r for r in rows if r["task"] == "N4" and r["condition"] == cond]
                  for cond in ("tool", "no_tool")}

    def _wilcoxon_p(a: list[float], b: list[float]) -> float | None:
        return round(M.wilcoxon(a, b), 4) if a else None

    report = {
        "n_participants": len(by_participant),
        "n_rows": len(rows),
        "paired_n": len(paired_seconds_tool),
        "seconds": {"tool_mean": round(mean(paired_seconds_tool), 4) if paired_seconds_tool else None,
                    "no_tool_mean": round(mean(paired_seconds_notool), 4) if paired_seconds_notool else None,
                    "wilcoxon_p": _wilcoxon_p(paired_seconds_tool, paired_seconds_notool)},
        "score": {"tool_mean": round(mean(paired_score_tool), 4) if paired_score_tool else None,
                  "no_tool_mean": round(mean(paired_score_notool), 4) if paired_score_notool else None,
                  "wilcoxon_p": _wilcoxon_p(paired_score_tool, paired_score_notool)},
        "completion_rate": {cond: round(mean(float(r["completed"]) for r in rows if r["condition"] == cond), 4)
                             for cond in ("tool", "no_tool") if any(r["condition"] == cond for r in rows)},
        "n4_precision_recall": {cond: {"precision": round(mean(float(r["n4_precision"]) for r in rs), 4),
                                        "recall": round(mean(float(r["n4_recall"]) for r in rs), 4)}
                                 for cond, rs in n4_by_cond.items() if rs},
        "by_task": task_summary,
    }
    USER_STUDY_REPORT.parent.mkdir(parents=True, exist_ok=True)
    USER_STUDY_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[userstudy] {report['n_participants']} participants, {report['paired_n']} paired; "
          f"seconds tool={report['seconds']['tool_mean']} vs no_tool={report['seconds']['no_tool_mean']} "
          f"(p={report['seconds']['wilcoxon_p']})")
    return report


# ── sensitivity + manifest ───────────────────────────────────────────────────

def cmd_sensitivity() -> None:
    rows = []
    qs = load_questions()
    types = ("locate", "behavior", "trace", "impact")
    for alpha in (0.3, 0.5, 0.7, 1.0):
        for gamma in (0.3, 0.5, 0.7):
            for seeds in (3, 5, 8):
                for hops in (2, 3):
                    for impact_caller_boost in (False, True):
                        vals = []
                        by_type: dict[str, list[float]] = {t: [] for t in types}
                        for q in qs:
                            ranked = R.b3_hybrid(q["question"], alpha=alpha, gamma=gamma,
                                                  seeds=seeds, hops=hops,
                                                  impact_caller_boost=impact_caller_boost)
                            recall = M.evidence_metrics(ranked, U.pack(ranked), q["gold_symbols"])["sym_recall"]
                            vals.append(recall)
                            by_type[q["type"]].append(recall)
                        row = {"alpha": alpha, "gamma": gamma, "seeds": seeds, "hops": hops,
                               "impact_caller_boost": impact_caller_boost,
                               "sym_recall": round(sum(vals) / len(vals), 4)}
                        for t in types:
                            row[f"sym_recall_{t}"] = round(sum(by_type[t]) / len(by_type[t]), 4) if by_type[t] else None
                        rows.append(row)
                        print(rows[-1])
    _write_jsonl(SENSITIVITY, rows)


def _model_digest(name: str) -> str | None:
    try:
        tags = requests.get(f"{C.OLLAMA_URL}/api/tags", timeout=10).json()["models"]
        return next((m["digest"] for m in tags if m["name"] in (name, f"{name}:latest")), None)
    except Exception:
        return None


def cmd_manifest() -> dict:
    from importlib.metadata import version
    g = U.load_graph_json()
    man = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_commit": C.COMMIT_FILE.read_text().strip(),
        "corpus_files": len(U.iter_source_files()),
        "graph": {"nodes": len(g["nodes"]), "edges": len(g.get("links", [])),
                  "graphify_version": version("graphifyy")},
        "units": {"symbols": len(U.symbol_units()), "chunks": len(U.chunk_units())},
        "models": {m: _model_digest(m) for m in (C.EMBED_MODEL, C.CHAT_MODEL, C.JUDGE_MODEL)},
        # What actually produced the stored answers/judgements (the CHAT/JUDGE
        # params above are only the Ollama defaults; claude_bridge.py may replace them).
        "models_used": {
            "embedding": C.EMBED_MODEL,
            "answer": sorted({a.get("model") for a in read_jsonl(ANSWERS)} - {None}),
            "judge": sorted({j.get("judge_model") for j in read_jsonl(JUDGE)} - {None}),
        },
        "params": {k: (sorted(v) if isinstance(v, set) else v) for k, v in vars(C).items()
                   if k.isupper() and not k.endswith(("_DIR", "_PATH", "_FILE"))},
        "questions": len(load_questions()),
        "python": platform.python_version(), "platform": platform.platform(),
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(man, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(man, indent=2, default=str)[:1500])
    return man


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    configs = list(R.CONFIGS)
    if "--configs" in args:
        configs = args[args.index("--configs") + 1].split(",")
    if cmd == "retrieve":
        cmd_retrieve(configs)
    elif cmd == "answer":
        cmd_answer(configs)
    elif cmd == "judge":
        cmd_judge()
    elif cmd in ("sheet", "kappa"):
        try:
            if cmd == "sheet":
                cmd_sheet()
            else:
                cmd_kappa(require_final="--final" in args)
        except (ValueError, KeyError, csv.Error, OSError) as exc:
            sys.exit(f"[{cmd}] {exc}")
    elif cmd == "userstudy":
        cmd_userstudy()
    elif cmd == "sensitivity":
        cmd_sensitivity()
    elif cmd == "manifest":
        cmd_manifest()
    else:
        print(__doc__)
